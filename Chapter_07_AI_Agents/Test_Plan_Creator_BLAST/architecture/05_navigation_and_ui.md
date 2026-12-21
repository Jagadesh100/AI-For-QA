# SOP 05 - Navigation layer, CLI and UI

## Navigation (`tools/pipeline.py`, Layer 2)
Order: `fetch -> normalise -> build_prompt -> llm -> validate (-> repair once) -> render -> write`.
Contains no business logic; each step is a tool call. Each step reports `ok/failed + message` so the UI can show progress. Raw, normalised and plan JSON are saved in `.tmp/`.
Dry run (`--dry-run`): stops after `build_prompt`, makes no Groq call.

## CLI (`run.py`)
`python run.py SCRUM-1` | `--dry-run` | `--test-connections`. Exit code 0 on success, 1 on failure with the reason printed.

## Local web app (`app.py`)
- Binds to `127.0.0.1` only; rejects requests whose `Host` is not localhost (DNS-rebinding defence); POST requires `Content-Type: application/json`.
- Pages: **Settings** (env + Groq key, Test connection buttons), **Generate** (Jira ID, progress, preview, download), **Plans** (saved files).
- On Generate, Enter in the Jira ID field activates the Generate button unless text composition is in progress; the button's disabled state still applies.
- API: `GET/POST /api/settings`, `POST /api/test/jira`, `POST /api/test/groq`, `POST /api/generate`, `GET /api/plans`, `GET /api/plans/<KEY>`.
- Secrets are never returned; settings responses carry `is_set` plus a masked tail.

## Stylize rules
Clean light UI, status chips (Not set / Connected / Failed), disabled Generate button until both connections have passed, plain-text errors with the cause, DRAFT label always visible on a plan.
