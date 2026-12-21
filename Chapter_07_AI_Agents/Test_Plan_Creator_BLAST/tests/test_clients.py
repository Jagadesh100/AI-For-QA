import pytest
import requests

from tools import groq_client, jira_client

CFG = {"JIRA_BASE_URL": "https://x.atlassian.net", "JIRA_EMAIL": "a@b.c", "JIRA_API_TOKEN": "tok",
       "GROQ_API_KEY": "gsk_x", "GROQ_MODEL": "openai/gpt-oss-120b"}


class Resp:
    def __init__(self, status=200, data=None, headers=None, text_ok=True):
        self.status_code, self._data, self.headers, self._ok = status, data if data is not None else {}, headers or {}, text_ok

    def json(self):
        if not self._ok:
            raise ValueError("no json")
        return self._data


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)


def test_jira_key_validation():
    assert jira_client.validate_key(" scrum-1 ") == "SCRUM-1"
    for bad in ["", "SCRUM", "../etc/passwd", "scrum-1/../x", "1-2"]:
        with pytest.raises(jira_client.JiraError):
            jira_client.validate_key(bad)


@pytest.mark.parametrize("status,kind", [(401, "auth"), (403, "forbidden"), (404, "not_found")])
def test_jira_error_mapping(monkeypatch, status, kind):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(status))
    with pytest.raises(jira_client.JiraError) as err:
        jira_client.fetch_issue("DEMO-1", CFG, ["summary"])
    assert err.value.kind == kind


def test_jira_retries_429_then_succeeds(monkeypatch):
    calls = iter([Resp(429, headers={"Retry-After": "1"}), Resp(200, {"key": "DEMO-1"})])
    monkeypatch.setattr(requests, "get", lambda *a, **k: next(calls))
    assert jira_client.fetch_issue("DEMO-1", CFG, ["summary"])["key"] == "DEMO-1"


def test_jira_test_connection_ok_and_missing(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, {"displayName": "Asha"}))
    assert jira_client.test_connection(CFG) == {"ok": True, "message": "Connected to Jira as Asha."}
    assert jira_client.test_connection({})["kind"] == "not_configured"


def test_jira_sends_get_only_with_basic_auth(monkeypatch):
    seen = {}
    def fake(url, auth=None, params=None, headers=None, timeout=None):
        seen.update(url=url, auth=auth)
        return Resp(200, {})
    monkeypatch.setattr(requests, "get", fake)
    jira_client.fetch_issue("DEMO-1", CFG, ["summary", "description"])
    assert seen["url"].endswith("/rest/api/3/issue/DEMO-1") and seen["auth"] == ("a@b.c", "tok")


def test_groq_connection_cases(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, {"data": [{"id": "openai/gpt-oss-120b"}]}))
    assert groq_client.test_connection(CFG)["ok"]
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, {"data": [{"id": "other"}]}))
    assert groq_client.test_connection(CFG)["kind"] == "model"
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(401))
    assert groq_client.test_connection(CFG)["kind"] == "auth"
    assert groq_client.test_connection({"GROQ_MODEL": "m"})["kind"] == "not_configured"


def test_groq_chat_parses_fenced_json_and_drops_format_on_400(monkeypatch):
    payloads = []
    answers = iter([Resp(400, {"error": {"message": "bad format"}}),
                    Resp(200, {"choices": [{"message": {"content": "```json\n{\"a\": 1}\n```"}}], "usage": {"total_tokens": 5}})])
    def fake(url, headers=None, json=None, timeout=None):
        payloads.append(dict(json))
        return next(answers)
    monkeypatch.setattr(requests, "post", fake)
    data, usage = groq_client.chat_json(CFG, [{"role": "user", "content": "x"}])
    assert data == {"a": 1} and usage["total_tokens"] == 5
    assert "response_format" in payloads[0] and "response_format" not in payloads[1]


def test_groq_empty_and_invalid_json(monkeypatch):
    for content in ["", "not json", "[1,2]"]:
        monkeypatch.setattr(requests, "post", lambda *a, c=content, **k: Resp(200, {"choices": [{"message": {"content": c}}]}))
        with pytest.raises(groq_client.LLMError):
            groq_client.chat_json(CFG, [])
