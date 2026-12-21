import json
import shutil
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import load_workbook

from app import create_app
from tools import groq_client, jira_client, pipeline

GOOD_DIR = Path(__file__).parent


@pytest.fixture
def client(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GROQ_API_KEY=gsk_topsecret1234\nJIRA_API_TOKEN=jira_topsecret5678\nJIRA_EMAIL=a@b.c\nJIRA_BASE_URL=https://x.atlassian.net\n", encoding="utf-8")
    shutil.copy(GOOD_DIR.parent / "config.json", tmp_path / "config.json")
    c = create_app(env_path=env, root=tmp_path).test_client()
    c.env_path, c.root = env, tmp_path
    return c


def test_settings_never_return_secrets(client):
    body = client.get("/api/settings").get_data(as_text=True)
    assert "topsecret" not in body and "1234" in body


def test_blank_secret_kept_and_http_rejected(client):
    res = client.post("/api/settings", json={"GROQ_API_KEY": ""})
    assert res.get_json()["ok"] and "gsk_topsecret1234" in client.env_path.read_text(encoding="utf-8")
    assert client.post("/api/settings", json={"JIRA_BASE_URL": "http://x.com"}).status_code == 400


def test_guards(client):
    assert client.get("/api/settings", headers={"Host": "evil.example.com"}).status_code == 403
    assert client.post("/api/settings", data="x", content_type="text/plain").status_code == 415


def test_connection_test_uses_form_values_without_saving(client, monkeypatch):
    seen = {}
    monkeypatch.setattr(groq_client, "test_connection", lambda cfg: (seen.update(cfg), {"ok": True, "message": "ok"})[1])
    assert client.post("/api/test/groq", json={"GROQ_API_KEY": "gsk_new_0000"}).get_json()["ok"]
    assert seen["GROQ_API_KEY"] == "gsk_new_0000" and "gsk_new_0000" not in client.env_path.read_text(encoding="utf-8")


def test_generate_bad_key(client):
    res = client.post("/api/generate", json={"key": "../../etc"})
    assert res.status_code == 400 and not res.get_json()["ok"]


def _seed(client):
    from tests.test_core import GOOD
    from tools import finalise_cases, normalise_story
    raw = json.loads((GOOD_DIR / "fixtures" / "demo_issue.json").read_text(encoding="utf-8"))
    tmp = client.root / ".tmp"
    tmp.mkdir(exist_ok=True)
    (tmp / "DEMO-7-story.json").write_text(json.dumps(normalise_story.normalise_story(raw, "https://x.atlassian.net")), encoding="utf-8")
    (tmp / "DEMO-7-cases.json").write_text(json.dumps(finalise_cases.finalise_cases(GOOD, "DEMO-7")), encoding="utf-8")


def test_render_save_download_flow(client):
    assert client.post("/api/render", json={"key": "DEMO-7", "template": "simple"}).status_code == 404
    _seed(client)
    res = client.post("/api/render", json={"key": "DEMO-7", "template": "full"}).get_json()
    assert res["ok"] and "### 6. Execution Summary" in res["markdown"]
    assert client.post("/api/render", json={"key": "DEMO-7", "template": "bogus"}).status_code == 400
    assert not (client.root / "output").exists()  # preview never writes
    saved = client.post("/api/save", json={"key": "DEMO-7", "template": "simple"}).get_json()
    assert saved["ok"] and saved["file"] == "DEMO-7_Test_Cases_simple.md"
    dl = client.get("/api/files/DEMO-7_Test_Cases_simple.md")
    assert dl.status_code == 200 and b"Testcase Summary" in dl.data
    assert client.get("/api/files/..%5C.env").status_code == 404
    assert client.get("/api/files/config.json").status_code == 404


def test_excel_save_download_and_contents(client):
    assert client.post("/api/save-excel", json={"key": "DEMO-7"}).status_code == 404
    assert client.post("/api/save-excel", json={"key": "../bad"}).status_code == 400
    _seed(client)
    cases_path = client.root / ".tmp" / "DEMO-7-cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    cases["test_cases"][0]["steps"][0]["action"] = '=HYPERLINK("https://example.com","click")'
    cases["test_cases"][0]["title"] = '=HYPERLINK("https://example.com","click")'
    cases["test_cases"][2]["steps"] = cases["test_cases"][2]["steps"][:1]
    cases_path.write_text(json.dumps(cases), encoding="utf-8")

    saved = client.post("/api/save-excel", json={"key": "DEMO-7"}).get_json()
    assert saved["ok"] and saved["file"] == "DEMO-7_Test_Cases.xlsx"
    response = client.get("/api/files/" + saved["file"])
    assert response.status_code == 200
    assert response.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    workbook = load_workbook(BytesIO(response.data))
    assert workbook.sheetnames == ["Test Cases", "Summary"]
    sheet = workbook["Test Cases"]
    columns = {cell.value: cell.column for cell in sheet[1]}
    assert sheet.max_row == 1 + len(cases["test_cases"])
    assert [sheet.cell(row, columns["Test Case ID"]).value for row in range(2, sheet.max_row + 1)] == [
        case["id"] for case in cases["test_cases"]
    ]
    steps = cases["test_cases"][0]["steps"]
    assert sheet.cell(2, columns["Step No."]).value == "1\n2"
    assert sheet.cell(2, columns["Expected Result"]).value == "\n".join(
        f"{step['step']}. {step['expected_result']}" for step in steps
    )
    assert sheet.cell(2, columns["Step Status"]).value == "1. Not Run\n2. Not Run"
    assert sheet.cell(2, columns["Actual Result"]).value == "1. \n2. "
    assert sheet.cell(4, columns["Action"]).value == "1. " + cases["test_cases"][2]["steps"][0]["action"]
    action = sheet.cell(2, columns["Action"])
    assert action.value == "\n".join(f"{step['step']}. {step['action']}" for step in steps)
    assert action.alignment.wrap_text and action.data_type == "s"
    title = sheet.cell(2, columns["Title"])
    assert title.value == cases["test_cases"][0]["title"] and title.data_type == "s"
    summary = {row[0].value: row[1].value for row in workbook["Summary"].iter_rows()}
    assert summary["Total Number of Testcases"] == 3
    assert summary["Number of Positive cases"] == 1
    assert summary["Lockout rule?"] == "Affects negative tests"
    assert client.get("/api/files/DEMO-7_Test_Cases_bad.xlsx").status_code == 404


def test_index_serves_ui_with_generate_default(client):
    html = client.get("/").get_data(as_text=True)
    assert "Test Case Creator" in html and 'data-tab="generate" class="active"' in html
