# findings.md - Research, Discoveries, Constraints

> Status legend: **[Verified]** = confirmed from a source during this session. **[Unverified]** = from general knowledge, must be proven with a live call in the Link phase.
> No live Jira call has been made yet (no credentials supplied to this folder).

## 1. What we need from Jira
For a given issue key we need the data a tester would read before planning:

| Need | Jira field | Notes |
|---|---|---|
| ID | `key` | e.g. `SCRUM-1` |
| Title | `fields.summary` | plain string |
| Type / priority / status | `fields.issuetype.name`, `fields.priority.name`, `fields.status.name` | |
| Description | `fields.description` | **ADF JSON** in API v3 (see 4) |
| Acceptance criteria | inside `description`, or a custom field `customfield_XXXXX` | **[Unverified]** - ask in Discovery |
| Labels / components / fix version | `fields.labels`, `fields.components[].name`, `fields.fixVersions[].name` | |
| Linked issues | `fields.issuelinks[]` | dependencies, "blocks", "relates to" |
| Sub-tasks / parent | `fields.subtasks[]`, `fields.parent` | |
| Comments | `fields.comment.comments[]` | often hold clarifications |
| Attachments | `fields.attachment[]` | PRD / mock-up links; content download is optional |

## 2. Endpoints
Base: `https://<your-domain>.atlassian.net` (Jira Cloud).

| Purpose | Request | Status |
|---|---|---|
| Auth check | `GET /rest/api/3/myself` | [Unverified] |
| Fetch one issue | `GET /rest/api/3/issue/{issueIdOrKey}` | [Verified] endpoint and `fields`/`expand` params exist |
| Discover field names/IDs | `GET /rest/api/3/field` | [Unverified] - needed to locate the AC custom field |
| Search by JQL | `POST /rest/api/3/search/jql` | [Verified] current endpoint; the older `/rest/api/3/search` is marked "being removed" - do not use |
| Comments (if truncated) | `GET /rest/api/3/issue/{key}/comment` | [Unverified] |

Sources: Atlassian Jira Cloud REST v3 reference; secondary summaries found via web search (Airbyte "Jira API GET Issue" guide, apilibrary.dev "Jira API Guide").

## 3. Authentication
- Jira Cloud: **Basic auth = `email:API_TOKEN`**, base64-encoded. The token replaces the password. [Verified]
- API token is created at https://id.atlassian.com/manage-profile/security/api-tokens [Unverified URL - confirm at setup]
- Jira Server/Data Center uses a Personal Access Token as `Bearer` instead. Only relevant if Discovery Q1 says Server/DC.
- Secrets live in env vars: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`. Never in code, logs or output.

## 4. Key constraint: description is ADF, not text
API v3 returns `description` as **Atlassian Document Format** (nested JSON: `doc -> paragraph/bulletList/orderedList/heading/codeBlock/table -> text`).
Two options:
1. `expand=renderedFields` -> HTML copy in `renderedFields.description` (then strip HTML). Simple, but needs an HTML parser. [Verified param exists]
2. Walk the ADF tree ourselves in a deterministic `adf_to_text` tool. More control, preserves list/heading structure, no HTML parsing. **Preferred.**

## 5. Requests we will use

Set variables (PowerShell):
```powershell
$env:JIRA_BASE_URL = "https://your-domain.atlassian.net"
$env:JIRA_EMAIL    = "you@example.com"
$env:JIRA_API_TOKEN = "<token>"   # never commit
```

**5.1 Auth check**
```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_BASE_URL/rest/api/3/myself"
```

**5.2 Fetch one issue (trimmed fields)**
```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  -H "Accept: application/json" \
  "$JIRA_BASE_URL/rest/api/3/issue/SCRUM-1?fields=summary,description,issuetype,priority,status,labels,components,fixVersions,issuelinks,subtasks,parent,comment,attachment&expand=renderedFields"
```

**5.3 Same call in PowerShell (Windows-native)**
```powershell
$pair  = "$($env:JIRA_EMAIL):$($env:JIRA_API_TOKEN)"
$token = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes($pair))
Invoke-RestMethod -Uri "$($env:JIRA_BASE_URL)/rest/api/3/issue/SCRUM-1?expand=renderedFields" `
  -Headers @{ Authorization = "Basic $token"; Accept = "application/json" }
```

**5.4 Find the acceptance-criteria custom field**
```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" "$JIRA_BASE_URL/rest/api/3/field" \
  | python -c "import sys,json; [print(f['id'],f['name']) for f in json.load(sys.stdin) if 'accept' in f['name'].lower()]"
```

**5.5 Python equivalent used by `tools/fetch_issue`** (planned; not written - gated)
```python
import os, requests
r = requests.get(
    f"{os.environ['JIRA_BASE_URL']}/rest/api/3/issue/{key}",
    auth=(os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"]),
    headers={"Accept": "application/json"},
    params={"fields": FIELDS, "expand": "renderedFields"},
    timeout=30,
)
r.raise_for_status()
```

**5.6 JQL search (bulk mode, later)**
```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" -X POST \
  -H "Content-Type: application/json" -H "Accept: application/json" \
  "$JIRA_BASE_URL/rest/api/3/search/jql" \
  -d '{"jql":"project = SCRUM AND issuetype = Story","fields":["summary","status"],"maxResults":50}'
```

## 6. Expected error behaviour
| HTTP | Meaning | Our handling |
|---|---|---|
| 200 | OK | continue |
| 401 | Bad email/token | stop, tell user to check credentials; never retry |
| 403 | No permission on project/issue | stop, report |
| 404 | Key not found **or** no permission (Jira hides existence) | stop, report both possibilities |
| 429 | Rate limited | wait `Retry-After`, max 3 retries |
| 5xx | Jira outage | exponential backoff, max 3 retries |

## 7. Other findings
- Fetching with `fields=` keeps payloads small; without it Jira returns every field, including noisy custom fields.
- Jira site-specific custom field IDs differ per instance, so AC mapping must be **config**, not hard-coded.
- A ticket with thin/empty description must produce gap entries rather than a fabricated plan.
- This folder has no template or credentials yet; both come from Discovery answers.
- Constraint from user: work only inside `Test_Plan_Creator_BLAST`. Nothing outside it was read or modified.

## 8. GitHub research (BLAST Phase 1, step 3)
Searched 2026-12-21 via GitHub repository search. All results are young, tiny projects (0-1 stars): **reference only**, not dependencies. Not reviewed in depth; licences not checked.

| Repo | Why relevant | Use |
|---|---|---|
| bhaumikgohel/Intelligent-Test-Plan-Generator-Using-JIRA | Jira ticket + LLM + customisable templates (TypeScript) | Compare template/prompt approach |
| sachinpratap001/intelligent-test-plan-agent | Jira + LLM test plan agent (TypeScript) | Compare architecture |
| nitingawali148/ai-test-plan-generator | Plans, scenarios, cases from Jira (JavaScript) | Compare output sections |

- Search for a Python ADF-to-text converter returned nothing; a Node one (`larvit/adf-codec`, zero-dependency) exists from an earlier search but BLAST Phase 3 requires Python tools. Decision: write our own small, tested ADF walker.
- Jira MCP servers exist but add a dependency for what is one GET request; not planned.

## 9. Discovery answers (2026-12-21 15:08 IST)
| BLAST question | Answer |
|---|---|
| North Star | Enter a Jira ID, get a review-ready test plan in Markdown, built only from ticket data |
| Integrations | Jira Cloud. Keys: user answered "yes" but gave no base URL. LLM provider/model **not given** |
| Source of Truth | Jira ticket: description, acceptance criteria, comments, links |
| Delivery Payload | Markdown file in `output/` only |
| Behavioral Rules | Never invent requirements; flag gaps; label output DRAFT; read-only toward Jira |

Still unknown (needed for Link phase): Jira base URL, LLM provider/model and key, whether acceptance criteria is in the description or a custom field, any mandatory template (default: draft template in `LLM.md` section 3).

## 10. Open questions
See `task_plan.md` section 5 (Discovery Questions).
