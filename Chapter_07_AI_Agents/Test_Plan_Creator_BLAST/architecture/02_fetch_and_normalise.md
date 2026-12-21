# SOP 02 - Fetch and normalise a Jira issue

**Goal:** turn a Jira key into a `NormalisedIssue` (schema 2.1 in `LLM.md`) using only deterministic code.

## Tools
- `tools/jira_client.py` - `fetch_issue(key, cfg)`
- `tools/adf_to_text.py` - ADF JSON to plain text with structure
- `tools/normalise_issue.py` - raw JSON to schema 2.1

## Fetch rules
1. Validate the key against `^[A-Z][A-Z0-9_]+-\d+$` before any request (also protects file names).
2. `GET /rest/api/3/issue/{key}?fields=<config jira_fields>` with Basic auth. Read-only.
3. Errors: 401 `auth`, 403 `forbidden`, 404 `not_found` (could also be no permission), 429 wait `Retry-After` (max 10 s) and retry up to 3 times, 5xx retry with backoff up to 3 times, timeout 30 s.
4. Never log the token or the Authorization header.

## ADF conversion
- headings `# `, bullets `- `, ordered `1. `, nested lists indented, code in fences, quotes `> `, tables as `a | b`, mentions as `@name`, links as their text.
- Unknown node types: render their children, never crash.

## Acceptance criteria
- `acceptance_criteria_field = "description"` (default): find a line that starts with "Acceptance Criteria" (any case, optional `:` or heading marker) and collect the following list items / lines until the next heading.
- Otherwise the value is a custom field id; convert it (ADF or string) and split into list items.
- Nothing found => `acceptance_criteria = []` and a `source_gaps` entry. Never invented.

## source_gaps (code-detected)
`description is empty`, `no acceptance criteria found`, `priority not set`.

## Edge cases
Null description, description as a plain string, deleted linked issue, empty comments, 200 payload without `fields`.
