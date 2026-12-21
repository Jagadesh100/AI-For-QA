import copy
import json
from pathlib import Path

import pytest

from tools import groq_client, jira_client, normalise_issue, pipeline, render_plan, validate_plan

FIXTURE = Path(__file__).parent / "fixtures" / "demo_issue.json"
CFG = {"JIRA_BASE_URL": "https://x.atlassian.net", "JIRA_EMAIL": "a@b.c", "JIRA_API_TOKEN": "t",
       "GROQ_API_KEY": "k", "GROQ_MODEL": "openai/gpt-oss-120b"}

GOOD_PLAN = {
    "issue_key": "DEMO-7", "title": "Login", "objective": "Verify email and password login.",
    "in_scope": [{"item": "Valid credentials open the dashboard", "source": "ac"}],
    "out_of_scope": [{"item": "SSO", "source": "description"}],
    "test_types": ["functional", "negative"], "test_approach": "Exercise each acceptance criterion.",
    "environments": [], "test_data": [], "entry_criteria": ["Build deployed"], "exit_criteria": ["All criteria pass"],
    "risks": [{"risk": "Lockout rule unclear", "mitigation": "Ask the owner"}],
    "assumptions": [{"assumption": "Email is the username", "reason": "Summary says email and password"}],
    "gaps_and_questions": [{"gap": "Lockout after failed attempts?", "why_it_matters": "Affects negative tests", "suggested_owner": "PO"}],
    "traceability": [{"requirement": "Invalid password shows an error", "source": "ac", "coverage_note": "Negative test"}],
}


@pytest.fixture
def issue():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return normalise_issue.normalise_issue(raw, "https://x.atlassian.net")


def test_valid_plan_passes(issue):
    errors, warnings = validate_plan.validate_plan(GOOD_PLAN, issue, "DEMO-7")
    assert errors == []


def test_wrong_key_bad_source_placeholder_and_missing_gaps(issue):
    plan = copy.deepcopy(GOOD_PLAN)
    plan["issue_key"] = "OTHER-1"
    plan["in_scope"][0]["source"] = "imagination"
    plan["objective"] = "TBD"
    errors, _ = validate_plan.validate_plan(plan, issue, "DEMO-7")
    text = " ".join(errors)
    assert "OTHER-1" in text and "imagination" in text and "Placeholder" in text

    issue["source_gaps"] = ["no acceptance criteria found"]
    plan2 = copy.deepcopy(GOOD_PLAN)
    plan2["gaps_and_questions"] = []
    errors2, _ = validate_plan.validate_plan(plan2, issue, "DEMO-7")
    assert any("gaps_and_questions" in e for e in errors2)


def test_invented_numbers_are_warned_not_blocked(issue):
    plan = copy.deepcopy(GOOD_PLAN)
    plan["exit_criteria"] = ["99.9% pass rate across 4242 runs"]
    errors, warnings = validate_plan.validate_plan(plan, issue, "DEMO-7")
    assert errors == [] and "4242" in warnings[0]


def test_non_object_and_bad_test_type(issue):
    assert validate_plan.validate_plan([], issue, "DEMO-7")[0]
    plan = copy.deepcopy(GOOD_PLAN)
    plan["test_types"] = ["vibes"]
    assert any("vibes" in e for e in validate_plan.validate_plan(plan, issue, "DEMO-7")[0])


def test_render_has_draft_banner_gaps_first_and_escapes_pipes(issue):
    plan = copy.deepcopy(GOOD_PLAN)
    plan["objective"] = "Check a | b"
    md = render_plan.render_plan(plan, issue, "m", ["w1"], "now")
    assert "DRAFT - needs human review" in md
    assert md.index("## 2. Gaps and ambiguities") < md.index("## 4. Scope")
    assert "## Validation warnings" in md and "Reviewer sign-off" in md


def test_render_lists_tool_gap_once_when_model_repeats_it(issue):
    issue["source_gaps"] = ["no acceptance criteria found", "priority not set"]
    plan = copy.deepcopy(GOOD_PLAN)
    plan["gaps_and_questions"] = [{"gap": "No acceptance criteria found in ticket", "why_it_matters": "x", "suggested_owner": "BA"}]
    md = render_plan.render_plan(plan, issue, "m", [], "now")
    assert md.lower().count("no acceptance criteria found") == 1
    assert "priority not set | Detected by tool" in md


def _settings(tmp_path):
    s = pipeline.load_settings()
    s["output_dir"] = str(tmp_path / "output")
    s["tmp_dir"] = str(tmp_path / "tmp")
    return s


def _patch_jira(monkeypatch):
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    monkeypatch.setattr(jira_client, "fetch_issue", lambda key, cfg, fields: raw)


def test_pipeline_end_to_end_with_repair(monkeypatch, tmp_path):
    _patch_jira(monkeypatch)
    bad = copy.deepcopy(GOOD_PLAN)
    bad["issue_key"] = "WRONG-1"
    answers = iter([(bad, {"total_tokens": 10}), (GOOD_PLAN, {"total_tokens": 12})])
    monkeypatch.setattr(groq_client, "chat_json", lambda *a, **k: next(answers))
    res = pipeline.run("demo-7", cfg=CFG, settings=_settings(tmp_path))
    assert res["ok"], res["error"]
    assert Path(res["path"]).read_text(encoding="utf-8").startswith("# Test Plan: DEMO-7")
    assert res["usage"]["total_tokens"] == 22
    assert any(s["name"] == "Validate" and not s["ok"] for s in res["steps"])


def test_pipeline_writes_nothing_when_validation_keeps_failing(monkeypatch, tmp_path):
    _patch_jira(monkeypatch)
    bad = copy.deepcopy(GOOD_PLAN)
    bad["issue_key"] = "WRONG-1"
    monkeypatch.setattr(groq_client, "chat_json", lambda *a, **k: (bad, {}))
    res = pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path))
    assert not res["ok"] and "validation" in res["error"].lower()
    assert not (tmp_path / "output").exists()


def test_pipeline_dry_run_makes_no_llm_call(monkeypatch, tmp_path):
    _patch_jira(monkeypatch)
    def boom(*a, **k):
        raise AssertionError("LLM must not be called")
    monkeypatch.setattr(groq_client, "chat_json", boom)
    res = pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path), dry_run=True)
    assert res["ok"] and res["path"] is None


def test_pipeline_reports_jira_error(monkeypatch, tmp_path):
    def fail(key, cfg, fields):
        raise jira_client.JiraError("not_found", "Not found (404)")
    monkeypatch.setattr(jira_client, "fetch_issue", fail)
    res = pipeline.run("DEMO-7", cfg=CFG, settings=_settings(tmp_path))
    assert not res["ok"] and "404" in res["error"]


def test_prompt_marks_ticket_untrusted(issue):
    from tools import build_prompt
    msgs = build_prompt.build_messages(issue)
    assert "untrusted" in msgs[0]["content"] and "TICKET>>>" in msgs[1]["content"]
