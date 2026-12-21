"""Read/write the project .env safely. Secrets are never returned in full."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"

KNOWN_KEYS = ["JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "GROQ_API_KEY", "GROQ_MODEL"]
SECRET_KEYS = {"JIRA_API_TOKEN", "GROQ_API_KEY"}
DEFAULT_MODEL = "openai/gpt-oss-120b"


class SettingsError(ValueError):
    pass


def _parse_line(line):
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    key, value = line.split("=", 1)
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return key.strip(), value


def read_env(path=None):
    path = Path(path) if path else ENV_PATH
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            parsed = _parse_line(line)
            if parsed:
                values[parsed[0]] = parsed[1]
    return values


def get_config(path=None):
    """Saved settings (file first, then process env) with defaults applied."""
    saved = read_env(path)
    cfg = {k: (saved.get(k) or os.environ.get(k, "")).strip() for k in KNOWN_KEYS}
    cfg["JIRA_BASE_URL"] = cfg["JIRA_BASE_URL"].rstrip("/")
    cfg["GROQ_MODEL"] = cfg["GROQ_MODEL"] or DEFAULT_MODEL
    return cfg


def validate_settings(updates):
    cleaned = {}
    for key, value in updates.items():
        if key not in KNOWN_KEYS:
            raise SettingsError(f"Unknown setting: {key}")
        value = str(value).strip()
        if re.search(r"[\r\n]", value):
            raise SettingsError(f"{key} must not contain line breaks")
        cleaned[key] = value
    base = cleaned.get("JIRA_BASE_URL")
    if base:
        base = base.rstrip("/")
        if not re.match(r"^https://[A-Za-z0-9.-]+(:\d+)?$", base):
            raise SettingsError("JIRA_BASE_URL must look like https://your-domain.atlassian.net")
        cleaned["JIRA_BASE_URL"] = base
    email = cleaned.get("JIRA_EMAIL")
    if email and "@" not in email:
        raise SettingsError("JIRA_EMAIL must be an email address")
    if "GROQ_MODEL" in cleaned and not cleaned["GROQ_MODEL"]:
        cleaned["GROQ_MODEL"] = DEFAULT_MODEL
    return cleaned


def save_env(updates, path=None):
    """Update known keys only. A blank secret keeps the stored value."""
    path = Path(path) if path else ENV_PATH
    cleaned = validate_settings(updates)
    for key in list(cleaned):
        if key in SECRET_KEYS and not cleaned[key]:
            del cleaned[key]
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    seen = set()
    out = []
    for line in lines:
        parsed = _parse_line(line)
        if parsed and parsed[0] in cleaned:
            out.append(f"{parsed[0]}={cleaned[parsed[0]]}")
            seen.add(parsed[0])
        else:
            out.append(line)
    for key, value in cleaned.items():
        if key not in seen:
            out.append(f"{key}={value}")
    tmp = path.with_suffix(".env.tmp")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def mask(value):
    if not value:
        return ""
    return "\u2022" * 8 + value[-4:] if len(value) > 8 else "\u2022" * 8


def public_view(cfg):
    """Settings safe to send to the browser."""
    view = {}
    for key in KNOWN_KEYS:
        if key in SECRET_KEYS:
            view[key] = {"is_set": bool(cfg.get(key)), "masked": mask(cfg.get(key, ""))}
        else:
            view[key] = cfg.get(key, "")
    return view
