# task_plan.md - Test Plan Creator from a Jira ID

> Protocol 0 artifact. Status: **BLUEPRINT DRAFT - AWAITING APPROVAL**
> Execution gate: nothing in `tools/` may be written until the three gate items in section 6 are ticked.

## 1. North Star (the one-sentence goal)
Given a Jira issue key (e.g. `SCRUM-1`), produce a review-ready **test plan** in Markdown that is built only from the data in that ticket, flags gaps/ambiguities instead of guessing, and is saved to disk for human review.

## 2. How I am thinking about it
- This is a **pipeline**, not a chat: `Jira ID -> fetch -> normalise -> analyse -> fill template -> validate -> save`.
- LLM reasoning is probabilistic, so everything around it must be deterministic. Fetching, parsing, schema validation and file writing are plain code. Only the "analyse gaps + draft plan sections" step uses the LLM.
- Rule: **never invent business logic.** If the ticket does not say it, the plan lists it under *Open Questions / Assumptions*, not under *Scope*.
- A human reviews the output. The plan is a draft until approved.

## 3. Phases (B.L.A.S.T.)

### B - Blueprint (current phase)
- [x] Read `BLAST.md` and confirm Protocol 0 requirements
- [x] Create `task_plan.md`, `findings.md`, `progress.md`, `LLM.md`
- [x] Research Jira Cloud REST API (auth, issue endpoint, fields, ADF) -> `findings.md`
- [x] Draft data schemas -> `LLM.md`
- [x] Research GitHub for helpful resources -> `findings.md` section 8
- [x] Get answers to the 5 BLAST Discovery Questions -> `findings.md` section 9 (partial: Jira URL, LLM provider, AC location still unknown)
- [x] Data-First: JSON schemas defined and Delivery Payload confirmed (Markdown in `output/`) -> `LLM.md`
- [x] Get explicit approval of this Blueprint

### L - Link (connectivity) - DONE
- [x] Create `.env.example` (placeholders only) and load real secrets from `.env` (git-ignored)
- [x] Verify auth: `GET /rest/api/3/myself` returns 200 (connected as the account owner)
- [x] Verify issue read: `GET /rest/api/3/issue/SCRUM-1` returns 200
- [x] Handle and log 401 / 403 / 404 / 429 distinctly (unit-tested)
- [x] Confirm the LLM provider is reachable: Groq `GET /models` lists `openai/gpt-oss-120b`
- [x] Settings screen with Test connection buttons for Jira and Groq, saving to `.env`

### A - Architect (A.N.T. 3 layers) - DONE
- [x] Layer 1 - `architecture/` SOPs 01-05 written before the code
- [x] Layer 2 - Navigation: `tools/pipeline.py` (fetch, normalise, prompt, LLM, validate, repair once, render, write)
- [x] Layer 3 - `tools/`: `env_store`, `jira_client`, `groq_client`, `adf_to_text`, `normalise_issue`, `build_prompt`, `validate_plan`, `render_plan`, `write_plan`
- [x] Unit tests for every tool using fixtures and mocked HTTP (42 passing)
- [x] Self-healing: validation errors are fed back to the model once; still failing => nothing is written

### S - Stylize (output) - DONE
- [x] Final template sections (see `LLM.md` section 3)
- [x] Output file: `output/<KEY>-test-plan.md`
- [x] Gaps/Ambiguities table before scope (tool-detected gaps deduplicated against model-raised ones)
- [x] "DRAFT - needs human review" banner on every plan
- [x] Local web UI (`ui/index.html`): Settings, Generate with live steps and preview, Plans list, Download

### T - Trigger (delivery) - DONE (core)
- [x] CLI entry point: `python run.py SCRUM-1` (also `--dry-run`, `--test-connections`)
- [x] Web app: `python app.py` then open http://127.0.0.1:5057
- [ ] Optional: bulk mode (`--jql`) - not built
- [ ] Optional: post plan back to Jira - not built (read-only by rule)
- [x] README with run instructions

## 4. Success criteria (definition of done)
- [x] `python run.py <KEY>` produces `output/<KEY>-test-plan.md` (verified live on SCRUM-1)
- [x] Every in-scope/traceability item carries a source; unknowns become Assumptions or Gaps (validated by code)
- [x] Missing/empty acceptance criteria produce an explicit gap entry, not a made-up one (SCRUM-1 has none; flagged)
- [ ] Same-ticket reruns give the same structure - not measured; model output text varies between runs (observed in two runs)
- [x] Secrets never appear in API responses, logs or output (tested); `.env` is git-ignored
- [x] Tool tests pass against fixtures; one live end-to-end run succeeds (CLI and UI)

## 5. Discovery Questions (must be answered before Link/Architect)
1. **Jira**: Jira Cloud or Server/Data Center? What is the base URL (`https://<site>.atlassian.net`)?
2. **Auth**: OK to use email + API token via env vars (`JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`)?
3. **Issue types**: Story only, or also Bug / Epic / Task? Should Epic children be included?
4. **Acceptance criteria**: Is it in the `description`, or a custom field (name / `customfield_XXXXX`)?
5. **Template**: Is there a mandatory test plan template to follow exactly? Where is it (path inside this folder)?
6. **LLM**: Which provider/model fills the plan (OpenAI, Azure OpenAI, Anthropic, local)? Is data allowed to leave the company?
7. **Language/runtime**: Python (my default) or Node.js?
8. **Output**: Markdown only, or also DOCX/PDF/Confluence?
9. **Extra context**: Should linked issues, comments and attachments (PRD, mock-ups) be used as input?
10. **Write-back**: Should the plan ever be posted back to Jira, or stay local only?

## 6. Halt gate (Protocol 0)
- [x] Discovery Questions answered (5 BLAST questions, 15:08 IST; open items listed in `findings.md` section 9)
- [x] Data Schema drafted in `LLM.md` (pending your review/approval)
- [x] This Blueprint approved by you (2026-12-21 15:03 IST, "approved")

Scope note: user re-enabled Phase 1 at 15:08 IST ("execute phase 1"). Phase 1 is complete. The Link phase needs the missing Jira base URL and credentials first.

## 7. Proposed folder layout (not created yet)
```
Test_Plan_Creator_BLAST/
  BLAST.md  task_plan.md  findings.md  progress.md  LLM.md
  architecture/   # Layer 1 SOPs (Markdown)
  tools/          # Layer 3 deterministic scripts
  tests/fixtures/ # saved Jira JSON for offline tests
  output/         # generated test plans
  .env.example    # placeholders only
  run.py          # Trigger entry point
```

## 8. Risks
| Risk | Mitigation |
|---|---|
| Jira description is ADF JSON, not text | Deterministic `adf_to_text` converter + tests |
| Acceptance criteria in a custom field | Config-driven field mapping, confirmed in Discovery |
| LLM hallucinates requirements | Strict prompt + schema validation + "Assumption" labelling + human review |
| Token leakage | Env vars only, `.gitignore`, redact in logs |
| Jira rate limits (429) | Honour `Retry-After`, bounded retries |
| Deprecated search endpoint | Use `/rest/api/3/search/jql`, not `/rest/api/3/search` |
