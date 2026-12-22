# Plan: Screenshot to Bug Reporter (n8n)

## Problem
Manual bug reporting is slow and inconsistent. Input: UI screenshot + error logs. Output: a Jira Bug with Steps to Reproduce.

## Confirmed choices
- Two triggers: upload form (browser) and webhook (multipart POST)
- Bug is created immediately, labelled `ai-drafted`, for review in Jira
- Optional tester notes, environment, page URL
- Logs as pasted text or `.log`/`.txt` file
- Screenshot and log attached to the bug
- Jira project "My Scrum Space" (10000), issue type Bug (10006), existing Jira credential
- No duplicate check

## Output file
`08_Screenshot_To_Bug_Reporter_AI-Agent.json` (in this folder)

## Model
Groq `qwen/qwen3.8-27b` (vision, JSON schema mode). It is a preview model, so the model ID sits in one easy-to-change place.

## Flow
```
Form Trigger ─┐
              ├─> Prepare Input ─> Groq Vision ─> Parse Draft ─> Is it a bug? ─no─> Reply
Webhook ──────┘                                                      │yes
                                     Create Jira Bug ─> Attach screenshot ─> Attach log ─> Reply
```
"Reply" is a form completion page or a webhook JSON response, depending on the trigger.

## Design decisions
- **HTTP Request to Groq instead of the OpenAI Vision node** (the guide's suggestion): only Groq is available, and this allows `reasoning_effort: none` and a JSON schema. Uses n8n's Groq credential, so no key in the file.
- **Structured output** = Groq JSON schema + a validating Code node (the Structured Output Parser node only attaches to LangChain nodes).
- **Prepare Input**: accepts PNG/JPG/WEBP with a size cap; keeps the tail of long logs; masks passwords, tokens and emails in log and notes text before it reaches Groq or Jira.
- **No invented steps**: steps come from tester notes where given; otherwise marked "Inferred - please verify".
- **No bug found** (no visible defect, no error, no notes): nothing is created, and the user is told why.
- **Priority not set**: suggested severity is written in the description; workflow 06 handles triage.
- **Attachment failure** does not lose the bug: the reply reports it.
- **Webhook uses Header Auth** so strangers cannot create bugs.
- Sticky notes in the same Trigger / Action / Result style, with setup steps and a sample curl.

## Jira description layout
Environment, Steps to Reproduce, Expected Result, Actual Result, Visual Details, Error Log Excerpt, Missing Information, AI-drafted footer.

## Todos
1. `verify-node-schemas`: check node types, versions and parameters against n8n source
2. `build-workflow`: create the JSON
3. `validate-workflow`: JSON parse, connection check, run Code node logic with sample inputs
4. `handoff`: setup and test steps

## Notes
- Screenshots go to Groq as-is and cannot be masked. Avoid real customer data.
- A live run needs your n8n instance, Groq key and Jira; it is not covered by local validation.
