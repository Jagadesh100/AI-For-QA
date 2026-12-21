# SOP 02 - Fetch and normalise the story
Goal: Jira key -> `NormalisedStory` (see `LLM.md`), deterministic only.
- Validate key with `^[A-Z][A-Z0-9_]+-\d+$` before any request or file name.
- `GET /rest/api/3/issue/{KEY}?fields=...` (read-only, Basic auth). 401 auth, 403 forbidden, 404 not found/hidden, 429 and 5xx retried up to 3 times (Retry-After capped at 10 s), timeout 30 s. Never log the token.
- ADF -> text: headings `#`, lists `-` / `1.`, code fenced, tables `a | b`, links as text, unknown nodes render children.
- Acceptance criteria: default = lines after an "Acceptance Criteria" heading/line in the description until the next heading; or a configured custom field. None found => empty list and a `source_gaps` entry. Never invented.
- Privacy: comment authors, reporter and assignee are NOT passed on. Comments are labelled "comment 1..n".
- source_gaps: `description is empty`, `no acceptance criteria found`.
