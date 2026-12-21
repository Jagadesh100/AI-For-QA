import json
from pathlib import Path

import pytest

from tools import adf_to_text, normalise_issue

FIXTURE = Path(__file__).parent / "fixtures" / "demo_issue.json"


@pytest.fixture
def raw():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_adf_structure():
    doc = {"type": "doc", "content": [
        {"type": "heading", "attrs": {"level": 2}, "content": [{"type": "text", "text": "Title"}]},
        {"type": "orderedList", "content": [
            {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "one"}]}]},
            {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "two"}]}]}]},
        {"type": "codeBlock", "content": [{"type": "text", "text": "x = 1"}]},
        {"type": "somethingNew", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "kept"}]}]},
    ]}
    text = adf_to_text.adf_to_text(doc)
    assert "## Title" in text and "1. one" in text and "2. two" in text
    assert "```\nx = 1\n```" in text
    assert "kept" in text


def test_adf_handles_none_and_string():
    assert adf_to_text.adf_to_text(None) == ""
    assert adf_to_text.adf_to_text("  plain  ") == "plain"


def test_normalise_extracts_ac_links_comments(raw):
    issue = normalise_issue.normalise_issue(raw, "https://x.atlassian.net/", max_comments=30)
    assert issue["key"] == "DEMO-7" and issue["url"] == "https://x.atlassian.net/browse/DEMO-7"
    assert issue["acceptance_criteria"] == ["Valid credentials open the dashboard", "Invalid password shows an error"]
    assert issue["links"][0]["key"] == "DEMO-9" and issue["links"][0]["type"] == "blocks"
    assert issue["comments"][0]["author"] == "Asha"
    assert issue["attachments"][0]["filename"] == "mockup.png"
    assert issue["source_gaps"] == []


def test_normalise_flags_gaps_and_never_invents(raw):
    raw["fields"]["description"] = None
    raw["fields"]["priority"] = None
    issue = normalise_issue.normalise_issue(raw, "https://x.atlassian.net")
    assert issue["acceptance_criteria"] == []
    assert set(issue["source_gaps"]) == {"description is empty", "no acceptance criteria found", "priority not set"}


def test_ac_from_custom_field(raw):
    raw["fields"]["customfield_10100"] = "- first\n- second"
    issue = normalise_issue.normalise_issue(raw, "https://x.atlassian.net", ac_field="customfield_10100")
    assert issue["acceptance_criteria"] == ["first", "second"]


def test_ac_stops_at_next_heading():
    text = "## Acceptance Criteria\n- a\n- b\n\n## Notes\n- not ac"
    assert normalise_issue.extract_acceptance_criteria(text) == ["a", "b"]
