"""Read-only Jira Cloud client (GET only)."""
import re
import time

import requests

KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]+-\d+$")
TIMEOUT = 30


class JiraError(Exception):
    def __init__(self, kind, message, status=None):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.status = status


def validate_key(key):
    key = (key or "").strip().upper()
    if not KEY_RE.match(key):
        raise JiraError("bad_key", "Jira ID must look like SCRUM-1 (project key, dash, number).")
    return key


def _require(cfg):
    missing = [k for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN") if not cfg.get(k)]
    if missing:
        raise JiraError("not_configured", "Missing Jira settings: " + ", ".join(missing) + ". Add them in Settings.")


def _get(cfg, path, params=None, retries=3):
    _require(cfg)
    url = cfg["JIRA_BASE_URL"].rstrip("/") + path
    auth = (cfg["JIRA_EMAIL"], cfg["JIRA_API_TOKEN"])
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, auth=auth, params=params,
                                headers={"Accept": "application/json"}, timeout=TIMEOUT)
        except requests.exceptions.RequestException as exc:
            if attempt < retries:
                time.sleep(min(2 ** attempt, 5))
                continue
            raise JiraError("network", f"Could not reach Jira: {type(exc).__name__}") from None
        status = resp.status_code
        if status == 200:
            try:
                return resp.json()
            except ValueError:
                raise JiraError("bad_response", "Jira returned a non-JSON response.", status) from None
        if status == 401:
            raise JiraError("auth", "Jira rejected the email/API token (401).", status)
        if status == 403:
            raise JiraError("forbidden", "Jira says this account has no permission (403).", status)
        if status == 404:
            raise JiraError("not_found", "Not found (404): the issue does not exist or the account cannot see it.", status)
        if status in (429, 500, 502, 503, 504) and attempt < retries:
            wait = min(int(resp.headers.get("Retry-After", 2 ** attempt)), 10) if status == 429 else min(2 ** attempt, 5)
            time.sleep(wait)
            continue
        raise JiraError("http", f"Jira returned HTTP {status}.", status)


def test_connection(cfg):
    try:
        me = _get(cfg, "/rest/api/3/myself", retries=1)
    except JiraError as err:
        return {"ok": False, "kind": err.kind, "message": err.message}
    name = me.get("displayName") or me.get("emailAddress") or "unknown user"
    return {"ok": True, "message": f"Connected to Jira as {name}."}


def fetch_issue(key, cfg, fields):
    key = validate_key(key)
    return _get(cfg, f"/rest/api/3/issue/{key}", params={"fields": ",".join(fields)})
