# AI For QA

A learning-and-building workspace for applying AI to QA work: reusable prompts and skills, AI agents that turn Jira tickets into test plans and test cases, and a small React app for tracking job applications.

> Every AI-generated artifact in this repo is a **draft for human review**. Agents work only from the data they are given and never invent requirements.

## Quick navigation

| I want to... | Go to |
| --- | --- |
| Generate test cases from a Jira story | [Test_Case_Creator](Chapter_07_AI_Agents/Test_Case_Creator/README.md) |
| Generate a test plan from a Jira ticket | [Test_Plan_Creator_BLAST](Chapter_07_AI_Agents/Test_Plan_Creator_BLAST/README.md) |
| Run n8n Jira AI Agent workflows | [Chapter_08_n8n](Chapter_08_n8n/Agents) |
| Reuse the AI skills (test cases, test plans) | [.github/skills](.github/skills) |
| Reuse prompt templates | [chapter_02_Prompt_Eng](chapter_02_Prompt_Eng) |
| Run the job-application Kanban board | [chapter_05_JobTracker_AI](chapter_05_JobTracker_AI/README.md) |
| Apply the anti-hallucination rules to any prompt | [Anti-Hallucination.rules.md.md](Anti-Hallucination.rules.md.md) |
| Know what is not committed to Git | [Not tracked](#not-tracked-by-git) |

## Contents

1. [Repository map](#repository-map)
2. [Folder details](#folder-details)
3. [Running the projects](#running-the-projects)
4. [B.L.A.S.T. project layout](#blast-project-layout)
5. [Not tracked by Git](#not-tracked-by-git)
6. [Conventions for adding new work](#conventions-for-adding-new-work)
7. [Keeping this README up to date](#keeping-this-readme-up-to-date)

## Repository map

```text
AITester/
├── README.md                          <- you are here
├── .gitignore                         <- secrets, outputs, personal files, caches
├── Anti-Hallucination.rules.md.md     <- strict "facts only" rules for QA prompts
│
├── .github/
│   └── skills/                        <- reusable AI skills (SKILL.md based)
│       ├── Anti-Hallucination.rules.md.md
│       ├── test-case-generator/       <- Jira/story/image -> test cases
│       │   ├── SKILL.md
│       │   ├── image.png
│       │   └── references/template/   <- simple and full test case templates
│       └── test-plan-generator/       <- Jira ticket -> reviewable test plan
│           ├── SKILL.md
│           ├── assets/                <- sample PRD and logo
│           ├── references/            <- requirement checklist, plan template
│           └── scripts/fetch_jira.sh  <- fetches a Jira ticket via REST API
│
├── chapter_02_Prompt_Eng/             <- prompt engineering templates (RICE-POT)
│   ├── RICE_POT_Template.md
│   ├── RICE_POT_test-case-creation.md
│   └── RICE_POT_test-plan-creation.md
│
├── chapter_05_JobTracker_AI/          <- React + Vite Kanban job tracker
│   ├── src/ (App.jsx, components/, db.js, constants.js, index.css, main.jsx)
│   ├── index.html, vite.config.js
│   └── package.json, package-lock.json
│
├── Chapter_07_AI_Agents/              <- AI agents built with the B.L.A.S.T. method
│   ├── Test_Case_Creator/             <- Jira story key -> test cases (.md/.xlsx)
│   └── Test_Plan_Creator_BLAST/       <- Jira ID -> test plan (.md)
│
└── Chapter_08_n8n/                    <- n8n workflow exports for QA automation
    └── Agents/                        <- chat-triggered AI agent workflows for Jira
        ├── 01_Fetch_JIRA_Ticket_AI-Agent.json
        └── 02_Create_JIRA_Ticket_AI-Agent.json
```

## Folder details

### `.github/skills/` - AI skills
Instruction files that tell an AI assistant how to perform a QA task. Each skill is a folder with a `SKILL.md` (name, description, workflow) and optional `references/`, `assets/` and `scripts/`.

| Skill | Purpose | Key files |
| --- | --- | --- |
| `test-case-generator` | Writes positive, negative and edge test cases strictly from a Jira ticket, pasted text, screenshot, test plan or requirements file | `SKILL.md`, `references/template/testcase_template.md`, `references/template/testcase_simple_template.md` |
| `test-plan-generator` | Analyses a Jira ticket for gaps, fills the test plan template, then stops for human review | `SKILL.md`, `references/requirement-checklist.md`, `references/template/testplan_template.md`, `scripts/fetch_jira.sh` |

`scripts/fetch_jira.sh` needs the environment variables `JIRA_BASE_URL`, `JIRA_EMAIL` and `JIRA_TOKEN`.

### `Anti-Hallucination.rules.md.md`
A rules prompt that limits an AI to the facts you supply (PRD, API docs, logs, screenshots, test data), requires "Insufficient information to determine" when data is missing, and forces a fixed output format with a self-check. A copy sits in `.github/skills/` so skills can reference it.

### `chapter_02_Prompt_Eng/` - Prompt engineering
- `RICE_POT_Template.md` - blank Role / Instructions / Context / Expected / Parameters / Output / Task template.
- `RICE_POT_test-case-creation.md` - a complete prompt for skill-aligned test case generation, with Simple / Full output modes, traceability, tags, execution fields, a summary, and a human-review gate.
- `RICE_POT_test-plan-creation.md` - the template filled in for test plan creation, based on the `test-plan-generator` skill: gap-analysis checklist, output structure and human review gate.

### `chapter_05_JobTracker_AI/` - Job Tracker
A local-first Kanban board (React, Vite, Tailwind CSS, `idb`, `@dnd-kit/core`). No backend; data stays in the browser's IndexedDB. Features: drag-and-drop columns, add/edit/delete, search, light/dark mode, sort, JSON export and import. See its [README](chapter_05_JobTracker_AI/README.md).

### `Chapter_07_AI_Agents/` - AI agents

| Project | Input | Output | Local port |
| --- | --- | --- | --- |
| [Test_Case_Creator](Chapter_07_AI_Agents/Test_Case_Creator) | Jira story key | Test cases as Markdown (simple or full) and Excel (one row per case) | 5058 |
| [Test_Plan_Creator_BLAST](Chapter_07_AI_Agents/Test_Plan_Creator_BLAST) | Jira ID | Test plan in Markdown, labelled DRAFT | 5057 |

Both use Jira Cloud (read-only) to fetch the ticket and Groq with the `openai/gpt-oss-120b` model to write the draft. Each has a Flask web UI (Settings, Generate, saved results) and a CLI (`run.py`).

### `Chapter_08_n8n/` - n8n AI Agent workflows
Exported n8n workflow JSONs in [Agents/](Chapter_08_n8n/Agents) that pair a chat trigger, LangChain AI Agent, window-buffer memory, OpenAI Chat Model, and Jira Software tool nodes:

| Workflow | Purpose | File |
| --- | --- | --- |
| Fetch Jira Ticket AI Agent | Chat-triggered AI agent that fetches a Jira Software issue | [01_Fetch_JIRA_Ticket_AI-Agent.json](Chapter_08_n8n/Agents/01_Fetch_JIRA_Ticket_AI-Agent.json) |
| Create Jira Ticket AI Agent | Chat-triggered AI agent that creates a Jira Software issue | [02_Create_JIRA_Ticket_AI-Agent.json](Chapter_08_n8n/Agents/02_Create_JIRA_Ticket_AI-Agent.json) |

## Running the projects

### Test Case Creator and Test Plan Creator (Python)
Run these from inside the project folder.

```powershell
cd Chapter_07_AI_Agents\Test_Case_Creator        # or Test_Plan_Creator_BLAST
pip install -r requirements.txt
copy .env.example .env                           # then add your keys, or use the Settings tab
python app.py                                    # Case: http://127.0.0.1:5058, Plan: http://127.0.0.1:5057
python -m pytest -q                              # unit tests (mocked HTTP, no live calls)
```

In the app: **Settings** -> save Jira URL, email, API token and Groq key -> **Test connection**. Then **Generate** -> enter the Jira key -> press **Enter** or the Generate button.

Command line:

```powershell
python run.py --test-connections
python run.py SCRUM-1
python run.py SCRUM-1 --dry-run                  # no Groq call
```

### Job Tracker (Node)

```bash
cd chapter_05_JobTracker_AI
npm install
npm run dev                                      # http://localhost:5173
```

### n8n Workflows (`Chapter_08_n8n`)
1. Open your n8n instance and import a workflow JSON from [Chapter_08_n8n/Agents](Chapter_08_n8n/Agents).
2. Configure your OpenAI and Jira Software credentials in n8n.
3. Activate the workflow and send a prompt via the Chat trigger.

## B.L.A.S.T. project layout

The AI agent projects follow the same structure: **B**lueprint, **L**ink, **A**rchitect, **S**tylize, **T**rigger.

```text
<Project>/
├── README.md              how to run, usage, notes
├── BLAST.md               the method (protocol the project follows)
├── task_plan.md           phases, goals, checklists
├── findings.md            research, Jira API details, constraints
├── progress.md            dated log: what was done, errors, tests, results
├── LLM.md                 project constitution: schemas, rules, invariants
├── architecture/          Layer 1: numbered SOPs (update before changing code)
├── tools/                 Layer 3: small deterministic Python tools
├── ui/index.html          browser UI (Settings, Generate, results)
├── app.py, run.py         triggers: web app and command line
├── tests/                 unit tests and fixtures
├── config.json            non-secret settings
├── .env.example           the keys that are needed (no values)
├── .env                   your real keys (never committed)
├── output/                generated results (not committed)
└── .tmp/                  intermediate files (not committed)
```

Reading order for a new project: `README.md` -> `LLM.md` (schemas and rules) -> `architecture/` (how each step works) -> `tools/` (code) -> `progress.md` (history).

## Not tracked by Git

These are listed in [.gitignore](.gitignore) and will not appear after cloning:

| Item | Why |
| --- | --- |
| `.env`, `.env.*` (except `.env.example`), key files | Secrets: Jira token, Groq key |
| `output/`, `.tmp/` | Generated results and raw Jira data |
| Resume files, job-search documents, `*.docx`, `*.pdf` | Personal documents |
| Some local-only content folders | Personal material |
| `__pycache__/`, `.pytest_cache/`, `.venv/`, `node_modules/`, `dist/` | Rebuildable artifacts |
| `.vscode/`, `.idea/`, OS files | Editor and system files |

After cloning, create each project's `.env` from its `.env.example`.

## Conventions for adding new work

1. **Folder per chapter or topic:** `chapter_NN_Short_Name/`. Agent projects go under `Chapter_07_AI_Agents/<Project_Name>/`.
2. **Reusable AI skills** go in `.github/skills/<skill-name>/SKILL.md`, with `references/`, `assets/` and `scripts/` only when needed.
3. **Every project folder has a `README.md`** that covers what it does, how to run it, and notes.
4. **Agent projects use the [B.L.A.S.T. layout](#blast-project-layout).** Write the SOP in `architecture/` before changing code, and append to `progress.md` as work happens.
5. **Secrets only in `.env`.** Commit a `.env.example` with key names and placeholder values.
6. **Generated output goes in `output/`,** scratch files in `.tmp/`, both git-ignored.
7. **Add each new folder** to the [Quick navigation](#quick-navigation) table and the [Repository map](#repository-map).

## Keeping this README up to date

When a folder, skill or project is added, renamed or removed, update these sections in the same change, in this order:

1. **Quick navigation** - one row for the new entry point.
2. **Repository map** - the tree, with a one-line purpose for each new folder.
3. **Folder details** - a short description, and a table row if it is a skill or agent.
4. **Running the projects** - the commands, if it can be run.
5. **Not tracked by Git** - any new ignored item.

Keep descriptions factual and short, use relative links so they work on GitHub, and do not put secrets, personal data or real ticket content in this file.
