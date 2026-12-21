# task_plan.md - Test Case Creator from a Jira Story Key

> Status: **BUILT AND UNIT-TESTED. LIVE JIRA/GROQ RUN PENDING** (needs the user's credentials entered in Settings).

## 1. North Star
User opens a web page, enters a Jira story key, the story is fetched from Jira's API, and Groq (`openai/gpt-oss-120b`) returns test cases built only from that story, in the structure defined by the test-case-generator skill. Cases are reviewed on screen, then saved/downloaded as Markdown.

## 2. Thinking
- Pipeline: `key -> Jira fetch -> normalise -> Groq -> validate (repair once) -> finalise -> review on screen -> save Markdown`.
- Deterministic code everywhere except the LLM call; LLM output is untrusted until validated.
- Never invent requirements: unknowns become questions/assumptions.
- Folder rule: only `Test_Case_Creator`. One read-only exception, granted by the user: `.github/skills/test-case-generator` (SKILL.md + 2 templates). Its `.env` was not read.

## 3. Phases
### B - Blueprint - DONE
- [x] Read `BLAST.md`; create memory files; schemas in `LLM.md`
- [x] Discovery: structure = skill; outputs = on-screen, Markdown and Excel; credentials via Settings page; Markdown template simple/full user-selectable (default simple); review before saving
- [x] GitHub research: only two small n8n workflows (Jira -> Groq -> test cases); reference only, nothing reused
- [x] Blueprint approved by user

### L - Link - BUILT, LIVE CHECK PENDING
- [x] Settings page writing `.env`; Test connection for Jira and Groq (unit-tested with mocked HTTP)
- [ ] Live: Jira `/myself` and a real story fetch (needs credentials)
- [ ] Live: Groq `/models` lists `openai/gpt-oss-120b` (needs key)

### A - Architect - DONE
- [x] `architecture/` SOPs 01-05 first
- [x] Tools: env_store, jira_client, groq_client, adf_to_text, normalise_story, build_prompt, validate_cases, finalise_cases, render_md, write_output, pipeline
- [x] 29 unit tests passing (fixture + mocked HTTP)

### S - Stylize - DONE (feedback pending)
- [x] Generate tab is the default; story card, filters, case cards, simple/full template, Markdown preview, Save + download
- [ ] User feedback on the UI

### T - Trigger - DONE
- [x] `python app.py` (http://127.0.0.1:5058) and `python run.py <KEY>`; README

## 4. Success criteria
- [ ] Real key in the UI shows the fetched story and generated cases (live, pending credentials)
- [x] Every case has a source; unknowns become questions/assumptions (validator-enforced)
- [x] Secrets never reach the browser (tested)
- [x] Unit tests pass

## 5. Not built / decisions
- Excel export added later at user request; `openpyxl` was already installed.
- Write-back to Jira, bulk mode: not built.
