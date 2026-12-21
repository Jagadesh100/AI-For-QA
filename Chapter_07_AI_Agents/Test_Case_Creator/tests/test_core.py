import copy
import json
from pathlib import Path

import pytest

from tools import (adf_to_text, build_prompt, env_store, finalise_cases, groq_client, jira_client,
                   normalise_story, pipeline, render_md, validate_cases, write_output)

FIXTURE = Path(__file__).parent / "fixtures" / "demo_issue.json"
CFG = {"JIRA_BASE_URL": "https://x.atlassian.net", "JIRA_EMAIL": "a@b.c", "JIRA_API_TOKEN": "t",
       "GROQ_API_KEY": "k", "GROQ_MODEL": "openai/gpt-oss-120b"}


def case(title, ctype="Positive", prio="P1", **over):
    c = {"title": title, "priority": prio, "type": ctype, "module": "Login", "scenario": "Sign in",
         "objective": "Prove the behaviour", "preconditions": ["User account exists"],
         "test_data": [{"parameter": "Email", "value": "NA", "notes": ""}],
         "steps": [{"action": "Open the login page", "expected_result": "Login form is shown"},
                   {"action": "Submit the form", "expected_result": "Outcome matches the story"}],
         "postconditions": ["Sign out"], "overall_expected_result": "Behaviour matches the story",
         "technique": "None", "source": "ac"}
    c.update(over)
    return c


GOOD = {"story_key": "DEMO-7", "feature_summary": "Email and password login",
        "test_cases": [case("Verify valid login opens the dashboard"),
                       case("Verify invalid password shows an error", "Negative", "P0"),
                       case("Verify empty password is rejected", "Edge", "P2")],
        "assumptions": [], "questions": [{"question": "Lockout rule?", "why_it_matters": "Affects negative tests"}]}


@pytest.fixture
def raw():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture
def story(raw):
    return normalise_story.normalise_story(raw, "https://x.atlassian.net")


# ---- normalise ----
def test_adf_and_ac(story):
    assert story["acceptance_criteria"] == ["Valid credentials open the dashboard", "Invalid password shows an error"]
    assert "https://app.example.com" in story["description_text"]
    assert story["source_gaps"] == [] and story["links"][0]["key"] == "DEMO-9"


def test_no_personal_data_leaves_normaliser(story):
    blob = json.dumps(story)
    assert "Private" not in blob and story["comments"][0]["label"] == "comment 1"


def test_gaps_when_empty(raw):
    raw["fields"]["description"] = None
    s = normalise_story.normalise_story(raw, "https://x.atlassian.net")
    assert set(s["source_gaps"]) == {"description is empty", "no acceptance criteria found"}


def test_adf_unknown_node_and_none():
    doc = {"type": "doc", "content": [{"type": "novel", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "kept"}]}]}]}
    assert adf_to_text.adf_to_text(doc) == "kept" and adf_to_text.adf_to_text(None) == ""


# ---- validate ----
def test_valid_passes(story):
    errors, warnings = validate_cases.validate_cases(GOOD, story, "DEMO-7")
    assert errors == [] and warnings == []


def test_rejects_bad_fields(story):
    d = copy.deepcopy(GOOD)
    d["test_cases"][0]["title"] = "Check login"
    d["test_cases"][1]["priority"] = "High"
    d["test_cases"][2]["steps"] = [{"action": "x", "expected_result": ""}]
    d["story_key"] = "OTHER-1"
    text = " ".join(validate_cases.validate_cases(d, story, "DEMO-7")[0])
    assert "Verify" in text and "'High'" in text and "steps[0]" in text and "story_key" in text


def test_rejects_dependent_case_and_placeholder(story):
    d = copy.deepcopy(GOOD)
    d["test_cases"][0]["preconditions"] = ["TC-DEMO-7-002 already ran"]
    d["test_cases"][1]["objective"] = "TBD"
    text = " ".join(validate_cases.validate_cases(d, story, "DEMO-7")[0])
    assert "independently executable" in text and "Placeholder" in text


def test_gaps_require_questions_and_warn_missing_types(story):
    story["source_gaps"] = ["no acceptance criteria found"]
    d = copy.deepcopy(GOOD)
    d["questions"] = []
    d["test_cases"] = [case("Verify one")]
    errors, warnings = validate_cases.validate_cases(d, story, "DEMO-7")
    assert any("questions" in e for e in errors)
    assert "No Negative test cases were produced." in warnings and "No Edge test cases were produced." in warnings


# ---- finalise + render ----
def test_finalise_assigns_ids_tags_counts():
    r = finalise_cases.finalise_cases(copy.deepcopy(GOOD), "demo-7")
    ids = [c["id"] for c in r["test_cases"]]
    assert ids == ["TC-DEMO-7-001", "TC-DEMO-7-002", "TC-DEMO-7-003"]
    assert r["test_cases"][1]["tags"] == ["@JIRA-DEMO-7", "@Priority_P0", "@Negative"]
    assert r["summary"] == {"Positive": 1, "Negative": 1, "Edge": 1, "Total": 3}
    assert [s["step"] for s in r["test_cases"][0]["steps"]] == [1, 2]
    assert r["test_cases"][0]["steps"][0]["status"] == "Not Run" and r["test_cases"][0]["execution_status"] == "Not Executed"


def test_finalise_defaults_test_data_to_na():
    d = copy.deepcopy(GOOD)
    d["test_cases"][0]["test_data"] = []
    assert finalise_cases.finalise_cases(d, "DEMO-7")["test_cases"][0]["test_data"][0]["value"] == "NA"


@pytest.mark.parametrize("tpl", ["simple", "full"])
def test_render_templates_and_summary(story, tpl):
    r = finalise_cases.finalise_cases(copy.deepcopy(GOOD), "DEMO-7")
    md = render_md.render_markdown(r, story, tpl)
    assert "DRAFT - needs QA review" in md and "## TC-DEMO-7-001" not in md.split("Testcase Summary")[1]
    assert "## Testcase Summary" in md
    tail = md.split("## Testcase Summary")[1]
    assert "| Number of Positive cases | 1 |" in tail and "| Total Number of Testcases | 3 |" in tail
    assert ("### 6. Execution Summary" in md) == (tpl == "full")
    assert "```" not in tail


def test_render_escapes_pipes_and_rejects_bad_template(story):
    d = copy.deepcopy(GOOD)
    d["test_cases"][0]["title"] = "Verify a | b"
    r = finalise_cases.finalise_cases(d, "DEMO-7")
    assert "a \\| b" in render_md.render_markdown(r, story, "simple")
    with pytest.raises(ValueError):
        render_md.render_markdown(r, story, "other")


# ---- clients ----
class Resp:
    def __init__(self, status=200, data=None, headers=None):
        self.status_code, self._d, self.headers = status, data if data is not None else {}, headers or {}

    def json(self):
        return self._d


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)


def test_jira_key_and_errors(monkeypatch):
    for bad in ["", "SCRUM", "../x", "1-2"]:
        with pytest.raises(jira_client.JiraError):
            jira_client.validate_key(bad)
    import requests
    for status, kind in [(401, "auth"), (403, "forbidden"), (404, "not_found")]:
        monkeypatch.setattr(requests, "get", lambda *a, s=status, **k: Resp(s))
        with pytest.raises(jira_client.JiraError) as e:
            jira_client.fetch_issue("DEMO-1", CFG, ["summary"])
        assert e.value.kind == kind


def test_jira_429_retry_and_not_configured(monkeypatch):
    import requests
    calls = iter([Resp(429, headers={"Retry-After": "1"}), Resp(200, {"key": "DEMO-1"})])
    monkeypatch.setattr(requests, "get", lambda *a, **k: next(calls))
    assert jira_client.fetch_issue("DEMO-1", CFG, ["summary"])["key"] == "DEMO-1"
    assert jira_client.test_connection({})["kind"] == "not_configured"


def test_groq_connection_and_chat(monkeypatch):
    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, {"data": [{"id": "openai/gpt-oss-120b"}]}))
    assert groq_client.test_connection(CFG)["ok"]
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(401))
    assert groq_client.test_connection(CFG)["kind"] == "auth"
    sent = []
    answers = iter([Resp(400, {"error": {"message": "x"}}),
                    Resp(200, {"choices": [{"message": {"content": "```json\n{\"a\":1}\n```"}}], "usage": {"total_tokens": 3}})])
    monkeypatch.setattr(requests, "post", lambda url, headers=None, json=None, timeout=None: (sent.append(dict(json)), next(answers))[1])
    data, usage = groq_client.chat_json(CFG, [])
    assert data == {"a": 1} and "response_format" not in sent[1]


def test_env_store(tmp_path):
    env = tmp_path / ".env"
    env.write_text("JIRA_API_TOKEN=secret1\nOTHER=keep\n", encoding="utf-8")
    env_store.save_env({"JIRA_API_TOKEN": "", "JIRA_BASE_URL": "https://b.atlassian.net/", "GROQ_API_KEY": "gsk_abcd1234"}, env)
    v = env_store.read_env(env)
    assert v["JIRA_API_TOKEN"] == "secret1" and v["JIRA_BASE_URL"] == "https://b.atlassian.net" and v["OTHER"] == "keep"
    for bad in [{"JIRA_BASE_URL": "http://x.com"}, {"JIRA_EMAIL": "nope"}, {"X": "1"}, {"GROQ_MODEL": "a\nB=1"}]:
        with pytest.raises(env_store.SettingsError):
            env_store.save_env(bad, env)
    assert "abcd1234" not in str(env_store.public_view(env_store.get_config(env)))


# ---- pipeline ----
def _settings(tmp_path):
    s = pipeline.load_settings()
    s["tmp_dir"] = str(tmp_path / "tmp")
    s["output_dir"] = str(tmp_path / "output")
    return s


def test_pipeline_repair_then_success_and_no_output_written(monkeypatch, tmp_path, raw):
    monkeypatch.setattr(jira_client, "fetch_issue", lambda *a, **k: raw)
    bad = copy.deepcopy(GOOD)
    bad["test_cases"][0]["title"] = "Check login"
    answers = iter([(bad, {"total_tokens": 5}), (GOOD, {"total_tokens": 7})])
    monkeypatch.setattr(groq_client, "chat_json", lambda *a, **k: next(answers))
    res = pipeline.run("demo-7", cfg=CFG, settings=_settings(tmp_path))
    assert res["ok"], res["error"]
    assert res["cases"]["summary"]["Total"] == 3 and res["usage"]["total_tokens"] == 12
    assert not (tmp_path / "output").exists()


def test_pipeline_fails_closed(monkeypatch, tmp_path, raw):
    monkeypatch.setattr(jira_client, "fetch_issue", lambda *a, **k: raw)
    bad = copy.deepcopy(GOOD)
    bad["story_key"] = "WRONG-1"
    monkeypatch.setattr(groq_client, "chat_json", lambda *a, **k: (bad, {}))
    res = pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path))
    assert not res["ok"] and "validation" in res["error"].lower() and res["cases"] is None


def test_pipeline_dry_run_and_jira_error(monkeypatch, tmp_path, raw):
    monkeypatch.setattr(jira_client, "fetch_issue", lambda *a, **k: raw)
    monkeypatch.setattr(groq_client, "chat_json", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no LLM")))
    assert pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path), dry_run=True)["ok"]

    def fail(*a, **k):
        raise jira_client.JiraError("not_found", "Not found (404)")
    monkeypatch.setattr(jira_client, "fetch_issue", fail)
    res = pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path))
    assert not res["ok"] and "404" in res["error"]


def test_prompt_rules(story):
    m = build_prompt.build_messages(story)
    assert "untrusted" in m[0]["content"] and "Never refer to another test case" in m[0]["content"]
    assert "STORY>>>" in m[1]["content"] and "https://x.atlassian" not in m[1]["content"]


def test_write_output_paths(tmp_path):
    p = write_output.write_output("DEMO-7", "simple", "# x", "output", tmp_path)
    assert p.name == "DEMO-7_Test_Cases_simple.md"
    assert write_output.safe_output_path("DEMO-7_Test_Cases_simple.md", "output", tmp_path) == p
    for bad in ["../x.md", "DEMO-7_Test_Cases_other.md", "..\\..\\.env", ".env"]:
        assert write_output.safe_output_path(bad, "output", tmp_path) is None
    with pytest.raises(Exception):
        write_output.write_output("../x", "simple", "x", "output", tmp_path)
