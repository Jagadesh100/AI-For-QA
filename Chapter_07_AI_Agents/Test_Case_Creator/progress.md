# progress.md - What was done, errors, tests, results

### 2026-12-21 15:40 (IST) - Protocol 0 - Initialization
- Done: read `BLAST.md`; folder had only `BLAST.md`, no `.env`; created `task_plan.md`, `findings.md`, `progress.md`, `LLM.md`.
- Errors: none. Result: halted before `tools/`.

### 2026-12-21 ~15:45 - Phase 1 - Discovery
- Done: user asked to use the test case structure from the skill file. It lives outside this folder, so I asked first; user allowed read-only access to `.github/skills/test-case-generator` (SKILL.md and 2 templates). The `.env` beside it was not read. Rewrote the schema in `LLM.md` to match (IDs `TC-<KEY>-NNN`, tags, P0-P3, Positive/Negative/Edge, per-step expected results, Testcase Summary).
- Findings: the skill names the same output file for both templates (inconsistency); solved by letting the user pick the template.
- Answers: outputs = on-screen + Markdown + Excel; credentials via Settings; template user-selectable (default simple); review before saving; Blueprint approved.
- GitHub research: two small n8n workflows only; nothing reusable.

### 2026-12-21 ~15:50 - Excel blocked
- Errors: `pip install openpyxl` was declined by the user. Did not retry or work around it. Asked; user chose "Skip Excel for now". Docs updated accordingly.

### 2026-12-21 ~15:55 - Phases 2-3 - Build
- Done: SOPs 01-05 first, then the tools, `app.py`, `run.py`, `ui/index.html`. Design notes: the LLM does not assign IDs/tags/step numbers (code does, so they cannot be wrong); reporter, assignee and comment authors are never sent to the LLM or stored (skill PII guardrail); preview never writes files, Save does; download endpoint accepts only names matching `<KEY>_Test_Cases_(simple|full).md`.
- Errors: none at runtime.
- Tests: 29 unit tests pass on the first run (normalise, validator, finaliser, both templates, summary counts, clients with mocked HTTP, env store, pipeline repair loop and fail-closed behaviour, app guards, render/save/download flow, path traversal).

### 2026-12-21 ~16:00 - Phase 4 - UI check
- Done: started the app on port 5058 and opened it in the browser. With no credentials the Generate tab is the default, shows "Jira and Groq not connected...", and Generate is disabled. API calls return clear "Missing ... settings" messages.
- Not done: no live Jira fetch or Groq call, because no credentials exist in this folder yet. The same Jira/Groq client code was proven live in the sibling Test Plan Creator project, but that is not proof for this folder.
- Next: user enters credentials in Settings, presses Test connection, then runs a real key; I will log the live result.

## Status board
| Item | State |
|---|---|
| Memory files | Done |
| Discovery / Blueprint | Done |
| Build + 29 unit tests | Done |
| UI renders | Verified |
| Live Jira + Groq run | Pending credentials |
| Excel | Implemented at user request |

### 2026-12-21 16:13 (IST) - Markdown preview
- Done: replaced the raw Markdown text box with a formatted, safe preview; changing templates refreshes an open preview.
- Errors: the first browser mock attempt timed out; verified using an in-page mock instead.
- Tests: browser checks covered both templates, tables, escaped pipes, lists, HTML-like text, and a network error; `pytest -q tests\test_app.py` passed (7 tests, 1 dependency warning).
- Result: preview errors are displayed and preview does not save files.

### 2026-12-21 16:16 (IST) - Excel export
- Done: added a separate Excel download with test-step and summary sheets; Markdown download remains available.
- Dependencies: `openpyxl` was already installed; added it to the requirements without installing anything.
- Tests: 30 existing and focused tests passed; the Excel workbook was reopened and checked, including formula-like input as text. The browser button was checked with a mocked response.
- Errors: the first restart used an incorrect folder path; corrected it and restarted successfully.
- Result: the app is running and the new Excel endpoint responds. Refresh the browser to load the updated interface.

### 2026-12-21 16:22 (IST) - Excel row layout
- Done: changed Excel to one row per test case, with numbered actions and corresponding step results in multiline cells.
- Tests: reproduced the duplicate-row issue, then verified the downloaded workbook and ran 30 tests successfully.
- Result: the app was restarted with the corrected exporter; existing Excel files are unchanged.

### 2026-12-21 16:26 (IST) - Generate with Enter
- Done: Enter in the Jira key field triggers the existing Generate action.
- Tests: browser checks with mocked requests verified disabled and composing states, repeated Enter, key normalization and dry-run selection.
- Result: the app serves the updated interface; refresh the page to use it.
