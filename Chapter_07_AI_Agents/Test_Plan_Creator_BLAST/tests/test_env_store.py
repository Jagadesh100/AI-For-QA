import pytest

from tools import env_store


def test_save_preserves_other_lines_and_keeps_blank_secret(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# my note\nJIRA_BASE_URL=https://a.atlassian.net\nJIRA_API_TOKEN=secret1\nOTHER=keep\n", encoding="utf-8")
    env_store.save_env({"JIRA_BASE_URL": "https://b.atlassian.net/", "JIRA_API_TOKEN": "", "GROQ_API_KEY": "gsk_abcd1234"}, env)
    values = env_store.read_env(env)
    assert values["JIRA_BASE_URL"] == "https://b.atlassian.net"
    assert values["JIRA_API_TOKEN"] == "secret1"
    assert values["GROQ_API_KEY"] == "gsk_abcd1234"
    assert values["OTHER"] == "keep"
    assert "# my note" in env.read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", [
    {"JIRA_BASE_URL": "http://insecure.example.com"},
    {"JIRA_BASE_URL": "https://ok.atlassian.net\nEVIL=1"},
    {"JIRA_EMAIL": "not-an-email"},
    {"UNKNOWN_KEY": "x"},
])
def test_rejects_bad_settings(tmp_path, bad):
    with pytest.raises(env_store.SettingsError):
        env_store.save_env(bad, tmp_path / ".env")


def test_public_view_never_contains_secret(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GROQ_API_KEY=gsk_supersecretvalue9876\nJIRA_API_TOKEN=tok_abcdefgh1234\n", encoding="utf-8")
    view = env_store.public_view(env_store.get_config(env))
    blob = str(view)
    assert "supersecret" not in blob and "abcdefgh" not in blob
    assert view["GROQ_API_KEY"]["is_set"] and view["GROQ_API_KEY"]["masked"].endswith("9876")


def test_default_model(tmp_path):
    assert env_store.get_config(tmp_path / "missing.env")["GROQ_MODEL"] == "openai/gpt-oss-120b"
