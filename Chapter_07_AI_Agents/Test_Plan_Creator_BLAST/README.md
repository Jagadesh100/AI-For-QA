# Test Plan Creator (Jira ID -> Test Plan)

Built with the B.L.A.S.T. protocol. Enter a Jira ID, get a DRAFT test plan in Markdown, built only from the ticket data.

## Setup
```powershell
pip install -r requirements.txt
python app.py          # then open http://127.0.0.1:5057
```
1. Open **Settings**, enter Jira base URL, email, API token and your Groq API key, press **Save to .env**.
2. Press **Test connection** for Jira and for Groq. Both should show *Connected*.
3. Open **Generate**, type a Jira ID (e.g. `SCRUM-1`), then press **Enter** or **Generate plan**.

Plans are saved to `output/<KEY>-test-plan.md`.

## CLI
```powershell
python run.py --test-connections
python run.py SCRUM-1
python run.py SCRUM-1 --dry-run     # fetch + build prompt, no Groq call
```

## Tests
```powershell
python -m pytest -q
```
Unit tests use a fixture and mocked HTTP; they make no live calls.

## Layout
- `architecture/` SOPs (Layer 1) - update these before changing code
- `tools/` deterministic tools (Layer 3) and `pipeline.py` (Layer 2)
- `ui/index.html`, `app.py`, `run.py` - triggers
- `LLM.md` schemas, rules, invariants; `task_plan.md`, `findings.md`, `progress.md`

## Notes
- Read-only toward Jira. Secrets live only in `.env` (git-ignored) and are never shown in the UI after saving.
- Every plan is labelled DRAFT. Missing information becomes a gap or assumption, not a requirement.
- `.tmp/` holds intermediate files (raw ticket JSON, prompt, plan JSON) for debugging; it contains ticket data, so don't share it.
