# SOP 01 - Settings and .env

**Goal:** let the user supply Jira and Groq credentials in a Settings screen, store them in `.env`, and prove they work with a **Test connection** button before any plan is generated.

## Inputs
`JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `GROQ_API_KEY`, `GROQ_MODEL` (default `openai/gpt-oss-120b`).

## Tool logic (`tools/env_store.py`)
1. Read `.env` in the project root; missing file = empty settings.
2. Save: update only the five known keys, keep all other lines/comments, write atomically (temp file + replace).
3. A blank secret in a save request means "keep the stored value".
4. Responses to the UI never contain a secret; they contain `is_set` and a masked tail (last 4 chars).

## Validation
- `JIRA_BASE_URL` must be `https://...`; trailing slash is stripped.
- `JIRA_EMAIL` must contain `@`.
- Values may not contain newlines (prevents injecting extra `.env` lines).
- `GROQ_MODEL` must be non-empty.

## Test connection
- **Jira:** `GET /rest/api/3/myself` with Basic auth. 200 = OK (show account display name). 401/403/other = distinct messages.
- **Groq:** `GET https://api.groq.com/openai/v1/models` with Bearer key. 200 and the selected model is listed = OK. 200 but model absent = "key valid, model not available". 401 = bad key.
- Test uses the form values if present (unsaved) and falls back to saved values.

## Edge cases
Missing `.env`; secret left blank; token pasted with surrounding spaces (trimmed); network timeout (reported, not crashed).
