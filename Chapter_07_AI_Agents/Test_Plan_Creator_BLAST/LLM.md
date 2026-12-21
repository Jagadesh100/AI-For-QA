# LLM.md - Project Constitution (Test Plan Creator from Jira ID)

> Status: **DRAFT v0.1 - pending user approval.** Once approved, schema or rule changes require an entry in `progress.md` and a version bump here.
> (BLAST.md refers to this file as `llm.md`; same file.)

## 1. Architecture (A.N.T. 3 layers)

```
Jira ID --> [tools/fetch_issue] --> raw Jira JSON
        --> [tools/normalise_issue] --> NormalisedIssue (schema 2.1)
        --> [tools/build_prompt] + LLM --> TestPlanDraft (schema 2.2)
        --> [tools/validate_plan] --> pass / fail with reasons
        --> [tools/write_plan] --> output/<KEY>-test-plan.md
```

| Layer | Folder | Responsibility | Nature |
|---|---|---|---|
| 1 - Architecture | `architecture/` | SOPs in Markdown: what each step must do, inputs, outputs, edge cases | Documents, updated first |
| 2 - Navigation | `run.py` | Orchestrates order, retries, routes failures; contains no business logic | Thin glue |
| 3 - Tools | `tools/` | Small deterministic scripts, one job each, individually testable | Code |

**Where the LLM sits:** only in `generate_plan`. Everything before and after is deterministic code.

## 2. Data schemas (draft)

### 2.1 NormalisedIssue (output of fetch + normalise; input to the LLM)
```json
{
  "key": "SCRUM-1",
  "url": "https://<site>.atlassian.net/browse/SCRUM-1",
  "issue_type": "Story",
  "summary": "string",
  "status": "string",
  "priority": "string | null",
  "description_text": "string (ADF converted to plain text, structure preserved)",
  "acceptance_criteria": ["string"],
  "labels": ["string"],
  "components": ["string"],
  "fix_versions": ["string"],
  "parent": { "key": "string", "summary": "string" } ,
  "subtasks": [{ "key": "string", "summary": "string" }],
  "links": [{ "type": "blocks|relates to|...", "direction": "inward|outward", "key": "string", "summary": "string" }],
  "comments": [{ "author": "string", "created": "ISO-8601", "text": "string" }],
  "attachments": [{ "filename": "string", "mime_type": "string", "size": 0 }],
  "fetched_at": "ISO-8601",
  "source_gaps": ["e.g. 'description empty'", "'no acceptance criteria found'"]
}
```
Rules: missing data -> `null` or `[]`, never a guessed value. `source_gaps` is filled by code, not the LLM.

### 2.2 TestPlanDraft (LLM output; must validate before being written)
```json
{
  "issue_key": "SCRUM-1",
  "title": "string",
  "objective": "string",
  "in_scope": [{ "item": "string", "source": "summary|description|ac|comment|link" }],
  "out_of_scope": [{ "item": "string", "source": "string" }],
  "test_types": ["functional", "negative", "boundary", "regression", "api", "ui", "security", "performance", "accessibility"],
  "test_approach": "string",
  "environments": ["string"],
  "test_data": ["string"],
  "entry_criteria": ["string"],
  "exit_criteria": ["string"],
  "risks": [{ "risk": "string", "mitigation": "string" }],
  "assumptions": [{ "assumption": "string", "reason": "string" }],
  "gaps_and_questions": [{ "gap": "string", "why_it_matters": "string", "suggested_owner": "BA|Dev|PO|QA" }],
  "traceability": [{ "requirement": "string", "source": "string", "coverage_note": "string" }]
}
```
Rules: every `in_scope` and `traceability` item carries a `source`. Anything without a source belongs in `assumptions` or `gaps_and_questions`, never in scope.

### 2.3 Config (`config.json`, no secrets)
```json
{
  "acceptance_criteria_field": "description | customfield_XXXXX",
  "jira_fields": ["summary","description","issuetype","priority","status","labels","components","fixVersions","issuelinks","subtasks","parent","comment","attachment"],
  "template_path": "<set after Discovery Q5>",
  "output_dir": "output",
  "llm": { "provider": "<Discovery Q6>", "model": "<Discovery Q6>", "temperature": 0 }
}
```

### 2.4 Secrets (env vars only)
`JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, plus the LLM provider key.

## 3. Output template (draft section order)
1. Banner: "DRAFT - needs human review"
2. Ticket summary (key, type, status, link)
3. Gaps and ambiguities (table, first so reviewers see them immediately)
4. Objective
5. Scope: in / out
6. Test types and approach
7. Environments and test data
8. Entry / exit criteria
9. Risks and mitigations
10. Assumptions
11. Traceability matrix
12. Reviewer sign-off block

To be replaced by the team's mandatory template if one exists (Discovery Q5).

## 4. Behavioural rules
1. **No guessing.** If the ticket does not state it, it goes to `gaps_and_questions` or `assumptions`.
2. **Traceable.** Every scope item cites the ticket section it came from.
3. **Gaps first.** Empty description, missing AC, vague words ("fast", "user-friendly", "etc.") and contradictions are always reported.
4. **Human gate.** Output is always labelled DRAFT. The tool never marks a plan "approved".
5. **Read-only toward Jira.** Only `GET` (and the read-only JQL `POST`). No writes unless the user explicitly asks.
6. **Deterministic first.** Anything that can be done by code (fetching, parsing, validating, writing) is not given to the LLM.
7. **Temperature 0** for plan generation; same input should yield the same structure.
8. **Fail loudly.** On 401/403/404 or schema-validation failure: stop, print the cause, write nothing partial.
9. **No fabricated metrics, dates, owners or environments.**
10. **Ask when unclear.** Missing inputs -> Discovery question, not an assumption.

## 5. Architectural invariants
1. No script in `tools/` before: Discovery answered, schema approved, Blueprint approved (BLAST Protocol 0).
2. Each tool does one thing, takes typed input, returns typed output, and has its own tests.
3. The LLM never calls Jira directly and never writes files directly.
4. LLM output is untrusted until it passes `validate_plan` (JSON schema + rule checks: sources present, no empty sections, key matches).
5. Secrets only via environment variables; never in code, config, fixtures, logs or output. Logs redact the token.
6. Tests run offline against saved fixtures in `tests/fixtures/`; live calls are limited to explicit smoke tests.
7. Use `POST /rest/api/3/search/jql`, never the removed `/rest/api/3/search`.
8. Self-healing loop: tool error -> read the trace -> fix the tool -> retest -> update the SOP in `architecture/` -> log it in `progress.md`.
9. Config over hard-coding for anything site-specific (custom field IDs, template path, model).
10. Output is written atomically (temp file then rename) to `output/<KEY>-test-plan.md`.

## 6. Validation checks for `validate_plan`
- JSON conforms to schema 2.2.
- `issue_key` equals the requested key.
- Each `in_scope` / `traceability` entry has a non-empty `source`.
- If `source_gaps` is non-empty, `gaps_and_questions` is non-empty.
- No placeholder text such as `TBD`, `lorem`, `<...>` left in the final Markdown.
- Word-level check: numbers in the plan that are absent from the ticket are reported as **warnings** in the output file, not blocking errors (LLM text legitimately contains numbers such as "2" in "2 seconds" from the ticket, but a hard block would also reject harmless counts).

## 6a. Implementation notes (as built)
- Runtime: Python 3.12 with `requests` and `flask`. LLM: Groq `openai/gpt-oss-120b`, temperature 0, JSON mode with fallback.
- Settings: `.env` keys `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `GROQ_API_KEY`, `GROQ_MODEL`. UI never receives secrets (only `is_set` + masked tail).
- Web app is localhost-only, rejects foreign `Host` headers and non-JSON POSTs.
- Acceptance criteria: default is "description" (section named "Acceptance Criteria"); `config.json` can name a custom field.

## 7. Discovery answers and open decisions
Answered (2026-12-21): North Star = Jira ID in, Markdown test plan out; source = Jira description, AC, comments, links; delivery = Markdown in `output/` only; rules = never invent requirements, flag gaps, DRAFT label, read-only toward Jira (all already in section 4). Tools are Python per BLAST Phase 3.

Still open: Jira base URL and credentials, LLM provider/model/key, acceptance-criteria location (description vs custom field), mandatory template (default: section 3), and whether linked-issue details are fetched or only listed.
