# progress.md - What was done, errors, tests, results

> Rule: append an entry at least every 10-30 minutes of active work (and at every phase change). Never rewrite history; add new entries at the bottom.
> Each entry: **Done / Errors / Tests / Result / Next**.

## Entry template
```
### YYYY-MM-DD HH:MM (IST) - <phase> - <short title>
- Done:
- Errors:
- Tests:
- Result:
- Next:
```

---

### 2026-12-21 14:59 (IST) - Protocol 0 - Initialization
- Done:
  - Read `BLAST.md` and `Prompt_used_Protocol_0.md` in this folder.
  - Identified Protocol 0 requirements: create `task_plan.md`, `findings.md`, `progress.md`, `llm.md`; halt before `tools/`.
  - Restricted all work to `Test_Plan_Creator_BLAST` as requested.
- Errors: none.
- Tests: n/a (documentation phase).
- Result: Requirements understood.
- Next: research Jira API.

### 2026-12-21 15:00 (IST) - Protocol 0 - Jira research
- Done:
  - Web search confirmed: `GET /rest/api/3/issue/{key}` with `fields` and `expand` params; Basic auth with email + API token for Jira Cloud; the old `/rest/api/3/search` is being removed in favour of `/rest/api/3/search/jql`.
  - Identified that `description` is ADF JSON and chose a deterministic ADF walker over HTML stripping.
- Errors: none. No live Jira call attempted (no credentials and none should be read from outside this folder).
- Tests: none yet. All endpoints marked [Unverified] in `findings.md` until the Link phase.
- Result: Research captured in `findings.md`, including curl, PowerShell and Python request samples.
- Next: write the four memory files.

### 2026-12-21 15:02 (IST) - Protocol 0 - Project memory created
- Done:
  - Created `task_plan.md` (phases B/L/A/S/T, checklists, success criteria, 10 Discovery Questions, halt gate, risks).
  - Created `findings.md` (fields needed, endpoints, auth, ADF constraint, requests, error handling).
  - Created `progress.md` (this file).
  - Created `LLM.md` (Project Constitution: schemas, behavioural rules, architectural invariants).
- Errors: none.
- Tests: none (no code exists by design).
- Result: Protocol 0 step 1 (Initialize Project Memory) complete.
- Next: **HALT.** Awaiting answers to Discovery Questions and approval of the Blueprint and schema. No scripts in `tools/` until then.

### 2026-12-21 15:04 (IST) - Protocol 0 - Approval and scope correction
- Done:
  - User replied "approved"; recorded in `task_plan.md`.
  - Started BLAST Phase 1 work (GitHub research, Discovery form) by mistake; user said "don't implement phase 1". Stopped and removed the Phase 1 additions from `findings.md` and `task_plan.md`.
- Errors: scope overreach (Phase 1 started without being asked). Fixed by reverting.
- Tests: none.
- Result: Work is limited to Protocol 0. No `tools/` scripts exist.
- Next: wait for the user's next instruction.

---

### 2026-12-21 15:08 (IST) - Phase 1 Blueprint - Discovery, schema, research
- Done:
  - Ran GitHub research: 3 similar Jira-to-test-plan repos found (TypeScript/JavaScript); no Python ADF converter found. Logged in `findings.md` section 8.
  - Asked the 5 BLAST Discovery Questions; answers logged in `findings.md` section 9.
  - Confirmed Data-First rule: schemas already in `LLM.md` (sections 2.1-2.3); payload is Markdown in `output/`.
- Errors: an earlier Discovery form attempt (15:04) was interrupted; re-asked successfully.
- Tests: none.
- Result: Phase 1 complete. Gaps: Jira base URL not provided; LLM provider/model not provided; acceptance-criteria location not stated; template defaults to the draft in `LLM.md`. Integrations answer was "yes" for keys but with blanks, so I did not treat any credential as verified.
- Next: Phase 2 (Link) needs Jira base URL and credentials in `.env`, plus the LLM provider. No `tools/` scripts written yet.

---

### 2026-12-21 ~15:15 (IST) - Phase 2 Link - Setup and handshake
- Done:
  - User copied the Jira `.env` into this folder (keys: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`). Inspected key names only, never printed values.
  - User chose Groq with `openai/gpt-oss-120b` and asked for a Settings step with a Test connection button.
  - Installed `flask` and `pytest` (`requests` was already present). Python 3.12.10.
  - Verified model id and endpoint via web search: `openai/gpt-oss-120b`, `https://api.groq.com/openai/v1`, `json_object` response format supported.
  - Wrote `.env.example`, `.gitignore`, `requirements.txt`, `config.json`, `tools/env_store.py`, `tools/jira_client.py`, `tools/groq_client.py`.
- Errors: `create` failed for the architecture files because the folder did not exist; created folders, re-created files.
- Tests: LIVE Jira `/myself` -> connected as the account owner. LIVE `GET SCRUM-1` -> "PRD Requirement", Story. Groq key not yet set at that point.
- Result: Jira Link verified. Groq Link pending the user's key.
- Next: Architect phase.

### 2026-12-21 ~15:20 (IST) - Phase 3 Architect - SOPs then tools
- Done:
  - Golden Rule followed: wrote `architecture/01..05` SOPs first, then `adf_to_text`, `normalise_issue`, `build_prompt`, `validate_plan`, `render_plan`, `write_plan`, `pipeline`, `run.py`, `app.py`.
  - Inspected real SCRUM-1 JSON shape: ADF with heading/paragraph/inlineCard/media nodes, 0 comments, 0 links, 1 attachment, priority Medium. Converter handles all of these.
- Errors: none at runtime.
- Tests: LIVE dry run on SCRUM-1 passed; correctly reported "no acceptance criteria found" (searched the text: the ticket has no such section).
- Result: pipeline works up to prompt construction against the real ticket.

### 2026-12-21 ~15:23 (IST) - Phase 3 Architect - Unit tests
- Done: wrote 41 tests (ADF, normalise, env store, clients with mocked HTTP, validator, renderer, pipeline incl. repair loop, Flask app security guards).
- Errors: 1 failing test. The validator error for a bad `source` did not say which value was wrong, which weakens the repair step.
- Fix: error message now includes the offending value.
- Tests: 41 passed, then 42 passed after adding the dedupe test below.

### 2026-12-21 ~15:25 (IST) - Phase 4 Stylize and live verification
- Done:
  - Built `ui/index.html` (Settings, Generate, Plans). Opened it in the browser: Jira auto-tested "Connected". Groq without a key showed "Failed - Missing Groq API key".
  - Fake-key check against the real Groq API returned "rejected the API key (401)", proving the Groq path works end to end. The fake key was not saved.
  - By then the user had saved their real Groq key through the Settings screen. `python run.py --test-connections`: Jira OK, Groq OK (model available).
  - LIVE `python run.py SCRUM-1`: fetch, normalise, Groq, validate, write all OK on the first attempt (no repair needed). Saved `output/SCRUM-1-test-plan.md`.
- Errors / findings:
  - The first plan listed "no acceptance criteria found" twice (tool-detected and model-raised). Fixed in `render_plan` (deduplicate), added a test.
  - Output review: all in-scope items trace to the description; no invented numbers (validator raised no warnings). Entry/exit criteria, environments and risks were left empty rather than invented, which is correct under the rules but means the plan is thin in those sections.
- Tests: 42 unit tests pass. LIVE UI run on SCRUM-1 through the browser succeeded (steps list, DRAFT banner, rendered tables, download button).
- Result: Phases 2-4 complete and verified. Plan wording differs between runs (two live runs), so only the structure is stable.
- Next: user review and feedback (BLAST Stylize step 3).

### 2026-12-21 ~15:35 (IST) - Stylize feedback - Generate as default tab
- Done: user asked for Generate to be the default tab (tab order unchanged). Made Generate active on load. Replaced the static hint with a live one: "Checking connections..." then "Jira and Groq are connected..." or which service is not connected and to open Settings.
- Errors: the earlier browser tab had closed; opened a fresh one.
- Tests: loaded the app in the browser; Generate tab shows first, Jira and Groq connected, Generate button enabled. Unit tests were not re-run (HTML-only change).
- Result: done. App stopped afterwards.

---

## Status board
| Item | State |
|---|---|
| Project memory files | Done |
| Discovery Questions | Done |
| Data schema | Done (implemented in tools/validate_plan.py) |
| Blueprint approved | Done (15:03) |
| Phase 1 Blueprint | Done |
| Phase 2 Link | Done (Jira + Groq verified live) |
| Phase 3 Architect | Done (42 tests passing) |
| Phase 4 Stylize | Done, awaiting user feedback |
| Not built | Bulk JQL mode, write-back to Jira |

## Error log
| Time | Phase | Error | Cause | Fix | Status |
|---|---|---|---|---|---|
| - | - | none so far | - | - | - |

### 2026-12-21 16:28 (IST) - Stylize feedback - Generate with Enter
- Done: updated the UI SOP, added Enter support to the Jira ID field, and updated the README.
- Errors: the first test run started from the workspace root and collected another project's tests, causing import conflicts; reran from this project directory.
- Tests: 42 project tests passed. Browser checks with mocked requests verified disabled and composition states, repeat Enter during generation, normalized Jira ID, and dry-run selection.
- Result: Enter uses the existing Generate action without bypassing its disabled state.
- Next: refresh the app page to load the updated interface.
