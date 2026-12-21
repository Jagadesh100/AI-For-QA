import pytest

from app import create_app
from tools import groq_client, jira_client


@pytest.fixture
def client(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GROQ_API_KEY=gsk_topsecret1234\nJIRA_API_TOKEN=jira_topsecret5678\nJIRA_EMAIL=a@b.c\nJIRA_BASE_URL=https://x.atlassian.net\n", encoding="utf-8")
    app = create_app(env_path=env, root=tmp_path)
    c = app.test_client()
    c.env_path = env
    return c


def test_settings_never_return_secrets(client):
    body = client.get("/api/settings").get_data(as_text=True)
    assert "topsecret" not in body and "1234" in body and '"is_set":true' in body.replace(" ", "")


def test_save_blank_secret_keeps_value_and_response_is_masked(client):
    res = client.post("/api/settings", json={"GROQ_API_KEY": "", "GROQ_MODEL": "openai/gpt-oss-120b"})
    assert res.get_json()["ok"] and "topsecret" not in res.get_data(as_text=True)
    assert "gsk_topsecret1234" in client.env_path.read_text(encoding="utf-8")


def test_save_rejects_http_url(client):
    assert client.post("/api/settings", json={"JIRA_BASE_URL": "http://x.com"}).status_code == 400


def test_host_and_content_type_guards(client):
    assert client.get("/api/settings", headers={"Host": "evil.example.com"}).status_code == 403
    assert client.post("/api/settings", data="x", content_type="text/plain").status_code == 415


def test_connection_buttons_use_form_values_without_saving(client, monkeypatch):
    seen = {}
    def fake(cfg):
        seen.update(cfg)
        return {"ok": True, "message": "Connected to Groq."}
    monkeypatch.setattr(groq_client, "test_connection", fake)
    res = client.post("/api/test/groq", json={"GROQ_API_KEY": "gsk_new_key_0000"})
    assert res.get_json()["ok"] and seen["GROQ_API_KEY"] == "gsk_new_key_0000"
    assert "gsk_new_key_0000" not in client.env_path.read_text(encoding="utf-8")


def test_jira_test_endpoint_and_bad_key(client, monkeypatch):
    monkeypatch.setattr(jira_client, "test_connection", lambda cfg: {"ok": False, "message": "Jira rejected the email/API token (401)."})
    assert client.post("/api/test/jira", json={}).get_json()["ok"] is False
    res = client.post("/api/generate", json={"key": "../../etc"})
    assert res.status_code == 400 and not res.get_json()["ok"]


def test_plan_endpoint_rejects_traversal_and_missing(client):
    assert client.get("/api/plans/..%2F..%2Fsecret").status_code in (400, 404)
    assert client.get("/api/plans/DEMO-1").status_code == 404
    assert client.get("/api/plans").get_json() == []


def test_index_serves_ui(client):
    assert b"Test Plan Creator" in client.get("/").data
