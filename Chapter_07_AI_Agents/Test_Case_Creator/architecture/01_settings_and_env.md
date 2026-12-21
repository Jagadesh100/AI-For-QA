# SOP 01 - Settings and .env
Goal: user enters Jira + Groq details in the Settings page, saved to `.env` in this folder, each verified with a Test connection button.
- Keys: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `GROQ_API_KEY`, `GROQ_MODEL` (default `openai/gpt-oss-120b`).
- Save updates only these keys, keeps other lines, writes atomically. A blank secret keeps the stored value.
- Validation: base URL must be `https://host`; email must contain `@`; no line breaks in values.
- The browser never receives a secret: only `is_set` and a masked last-4.
- Test Jira: `GET /rest/api/3/myself`. Test Groq: `GET /openai/v1/models` and the chosen model must be listed. Tests use unsaved form values when given.
- Edge cases: missing `.env`, blank secret, timeouts (reported, not raised).
