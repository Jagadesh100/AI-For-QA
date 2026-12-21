# findings.md - Research, Discoveries, Constraints

> [Verified] = confirmed in a source during an earlier session in this workspace. [Unverified] = must be proven live in the Link phase. No Jira/Groq call has been made for this project yet.

## Jira Cloud REST API v3
- Fetch story: `GET {base}/rest/api/3/issue/{KEY}?fields=summary,description,issuetype,priority,status,labels,components,issuelinks,subtasks,parent,comment,attachment` [Verified]
- Auth check: `GET {base}/rest/api/3/myself` [Verified]
- Auth: Basic `email:API_TOKEN` [Verified]
- `description` is Atlassian Document Format (ADF JSON), not text; convert with our own walker [Verified shape]
- Use `/rest/api/3/search/jql` (not the removed `/search`) if search is ever needed [Verified]
- Errors: 401 bad token, 403 no permission, 404 missing or hidden, 429 rate limit (`Retry-After`)

```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" -H "Accept: application/json" \
  "$JIRA_BASE_URL/rest/api/3/issue/SCRUM-1?fields=summary,description,issuetype,priority,status"
```

## Groq (LLM)
- Base `https://api.groq.com/openai/v1`; `GET /models` lists models; `POST /chat/completions` [Verified]
- Model id `openai/gpt-oss-120b` [Verified]; `response_format: {"type":"json_object"}` supported [Verified]
- Key from console.groq.com; sent as Bearer token

## Test case structure (from `.github/skills/test-case-generator/SKILL.md`, read-only, with user permission 2026-12-21)
- Role: QA engineer, enterprise-grade, strictly from the supplied context; ask instead of guessing; never fabricate AC or expected results.
- Rules per case: unique ID `TC-<KEY>-NNN`; title starts "Verify"; preconditions; numbered steps each with an expected result; test data or `NA`; link to the story; actual result and execution status fields; independently executable; reusable for regression.
- Tags: `@JIRA-<KEY>`, `@Priority_P0..P3` (P0 Critical, P1 High, P2 Medium, P3 Low), exactly one of `@Positive|@Negative|@Edge`.
- Output: simple template and full template (see skill `references/template/`), then a `Testcase Summary` table (feature implemented, counts of Positive/Negative/Edge, total; counts must sum to total).
- Guardrails: no credentials or PII in output; never hard-code expected data values; draft for QA review.
- Template fields seen: full = Test Case Information (ID, project, module, story ID, scenario, title, objective, type, priority, environment, automation status, execution status, created/reviewed by, last updated), Preconditions, Test Data (parameter/value/notes), Steps (No./Action/Expected/Actual/Status), Postconditions, Execution Summary, Review Checklist. Simple = ID, title, module, priority, preconditions, test data, steps table, overall result table.
- Inconsistency noticed in the skill: step 5 names the same output file `<JIRA-ID>_Test_Cases.md` for both templates. This project will let the user choose the template instead.

## Constraints
- User instruction: use only the `Test_Case_Creator` folder.
- Secrets live in `.env` here, entered via the Settings page; never returned to the browser.
- Story content may be thin; code must report gaps instead of guessing.

## Open questions
See `task_plan.md` section 4.
