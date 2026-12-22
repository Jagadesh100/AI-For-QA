# n8n Workflow: Production Bug RCA Tracker

Build an n8n workflow from scratch that automatically records the RCA of every production bug from Jira into a Google Sheet.

## Goal

When a production bug is created or resolved in Jira, fetch its details, extract the RCA, and upsert a row in a Google Sheet whose columns match my RCA template. Then write the Sheet link back to the Jira ticket.

## Trigger

- Use a **Jira Trigger** node (webhook) on "issue created" and "issue updated".
- Filter to project `<PROJECT_KEY>`, `issueType = Bug`, and environment/label = `Production`.
- As a fallback, add a **Schedule Trigger** (every 15 min) that calls Jira Search with this JQL:

  ```sql
  project = <PROJECT_KEY> AND issuetype = Bug AND (labels = production OR environment = Production) AND labels != rca-logged AND updated >= -15m ORDER BY updated DESC
  ```

- Process a ticket only when the RCA field (`<RCA_CUSTOM_FIELD_ID>`) or an "RCA" comment is present, or when the status is Resolved/Done.

## Data Fetch (Jira node: Get Issue)

Fetch: key, summary, issuetype, severity/priority, environment, components, fixVersions, reporter, created, resolutiondate, description, comments, changelog, attachments, and the RCA custom field.

## AI Extraction (AI Agent or LLM node, temperature 0, structured JSON output)

Read the description, comments and RCA field, and return only this JSON. Use `""` for anything not found and never invent facts:

```text
{
 "ticket_id","title","issue_type","severity","priority","environment","module","release",
 "reported_by","reported_date","resolved_date","rca_prepared_by","rca_date","rca_status",
 "what_happened","expected_behavior","actual_behavior","steps_to_reproduce","reproducibility","evidence",
 "business_impact","users_affected","data_impact","downtime","sla_impact",
 "how_detected","detection_phase","phase_introduced","time_to_detect","time_to_resolve",
 "root_cause_category","direct_cause","root_cause_statement","why_qa_missed","contributing_factors",
 "why1","why2","why3","why4","why5",
 "fix_applied","pr_reference","fix_verified_by_date","regression_result",
 "corrective_action","preventive_action","test_cases_added","automation_added","process_improvement",
 "went_well","went_wrong","lessons_learned"
}
```

### Allowed Values

| Field | Allowed values |
|---|---|
| `root_cause_category` | Requirement Gap, Design, Coding Error, Config, Environment, Data, Third-party, Process, Test Gap, Human Error |
| `severity` | Blocker, Critical, Major, Minor, Trivial |
| `rca_status` | Draft, Under Review, Approved |

## Google Sheets Output (Google Sheets node, OAuth2 credential)

- **Spreadsheet:** `<RCA Tracker>` (ID: `<SPREADSHEET_ID>`).
- **Tab "RCA Report":** one row per ticket. Operation: "Append or Update Row" with `Ticket ID` as the matching column. Column headers, in this exact order:

  ```text
  Ticket ID, Title, Issue Type, Severity, Priority, Environment, Module, Release, Reported By, Reported Date, Resolved Date, RCA Prepared By, RCA Date, RCA Status, What Happened, Expected Behavior, Actual Behavior, Steps to Reproduce, Reproducibility, Evidence, Business Impact, Users Affected, Data Impact, Downtime, SLA Impact, How Detected, Detection Phase, Phase Introduced, Time to Detect, Time to Resolve, Root Cause Category, Direct Cause, Root Cause Statement, Why QA Missed It, Contributing Factors, Why 1, Why 2, Why 3, Why 4, Why 5, Fix Applied, PR Reference, Fix Verified By/Date, Regression Result, Corrective Action, Preventive Action, Test Cases Added, Automation Added, Process Improvement, Went Well, Went Wrong, Lessons Learned
  ```

- **Tab "Timeline":** append rows (Ticket ID, Date/Time, Event, Owner, Notes) built from the Jira changelog.
- **Tab "Action Items":** append one row per corrective/preventive action (Ticket ID, #, Action, Type, Owner, Due Date, Status, JIRA Link).
- Map columns explicitly by header name. Do not rely on auto-mapping.
- Build the row link as `https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit#gid=<GID>`.

## Write-Back

- Add a Jira comment: `RCA auto-generated and added to the RCA tracker: <sheet link>`.
- Add the label `rca-logged` to the ticket so it is not reprocessed.

## Reliability

- If the RCA content is empty or incomplete, set `rca_status = "Draft"` and notify `<Slack channel / email>` to ask the owner to complete it..
- Retry each Jira and Google Sheets call 3 times with backoff.
- Respect the Google Sheets API rate limit by using a short **Wait** node or batching.
- Use n8n credentials for Jira (API token) and Google OAuth2. Never hard-code secrets.

## Deliverable

Give me the importable workflow JSON, a node-by-node explanation, the credentials to configure, and a test plan using a sample ticket.