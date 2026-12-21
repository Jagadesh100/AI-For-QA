# Standard QA Test Case Template

> Replace text in square brackets with project-specific details. Create a separate copy for each test case.

## 1. Test Case Information

| Field | Details |
|---|---|
| Test Case ID | TC_[MODULE]_001 |
| Project Name | [Project Name] |
| Module / Feature | [Module Name] |
| Requirement / User Story ID | [REQ-001 / STORY-001] |
| Test Scenario | [Scenario Description] |
| Test Case Title | Verify that [specific behavior] |
| Objective / Description | [What this test proves] |
| Test Type | [Functional / Regression / Smoke / Negative] |
| Priority | [High / Medium / Low] |
| Environment | [QA / UAT / Staging, browser, build] |
| Automation Status | [Manual / Automated / Planned] |
| Execution Status | Not Executed |
| Created By | [Name] |
| Reviewed By | [Name] |
| Last Updated | [YYYY-MM-DD] |

## 2. Preconditions

1. [Required system state]
2. [Required user/account state]
3. [Required setup or configuration]

## 3. Test Data

| Parameter | Value | Notes |
|---|---|---|
| [Input 1] | [Value] | [Notes] |
| [Input 2] | [Value] | [Notes] |

> Do not store real passwords or sensitive credentials in this document. Refer to secure test-data storage instead.

## 4. Test Steps and Results

| Step No. | Action / Test Step | Expected Result | Actual Result | Step Status |
|---|---|---|---|---|
| 1 | [Perform one specific action] | [Observable expected outcome] | [Complete during execution] | Not Run |
| 2 | [Perform next action] | [Observable expected outcome] | [Complete during execution] | Not Run |
| 3 | [Verify the final outcome] | [Observable expected outcome] | [Complete during execution] | Not Run |

## 5. Postconditions / Cleanup

- [Expected system state after test]
- [Reset or remove test data if needed]

## 6. Execution Summary

| Field | Value |
|---|---|
| Overall Expected Result | [Measurable pass criterion] |
| Overall Actual Result | [Complete during execution] |
| Final Status | [Not Run / Pass / Fail / Blocked / Skipped] |
| Defect ID / Link | [N/A or BUG-001] |
| Executed By | [Name] |
| Execution Date | [YYYY-MM-DD] |
| Build / Version | [Version] |
| Evidence / Attachments | [Screenshot or log link] |
| Comments | [Additional observations] |

## 7. Review Checklist

- [ ] Unique test case ID and clear title
- [ ] Linked requirement or user story
- [ ] Preconditions and test data identified
- [ ] Steps are ordered and reproducible
- [ ] Expected results are specific and verifiable
- [ ] Priority and environment recorded
- [ ] Execution results and evidence captured when run
- [ ] Cleanup or postconditions documented
