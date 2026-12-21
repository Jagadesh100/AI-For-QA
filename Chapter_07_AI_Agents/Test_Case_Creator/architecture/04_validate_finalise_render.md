# SOP 04 - Validate, finalise, render, save
Validate (`tools/validate_cases.py`), errors block:
1. Not an object; `test_cases` empty or not a list; required string fields missing.
2. `title` not starting with "Verify"; `priority` not P0-P3; `type` not Positive/Negative/Edge; `source` not ac|description|summary|comment|link.
3. `preconditions` empty; `steps` empty or any step lacking action or expected_result.
4. Case depends on another (text mentions `TC-...-NNN` or "previous test").
5. Placeholder text (TBD, TODO, lorem ipsum, <Word...>).
6. `story_key` differs from the requested key; story has gaps but `questions` is empty.
Warnings (shown, not blocking): no Negative or no Edge case; duplicate titles.
Self-healing: send errors back to the model once; if still invalid, stop and save nothing.

Finalise (`tools/finalise_cases.py`): assign `TC-<KEY>-NNN`, tags `@JIRA-<KEY>`, `@Priority_Px`, `@Positive|@Negative|@Edge`, renumber steps, default test data to NA, set status fields to Not Run / Not Executed, compute summary counts (Positive + Negative + Edge = Total).

Render (`tools/render_md.py`): simple or full template from the skill, DRAFT banner, then a `Testcase Summary` table (Field | Summary) outside any code block. Save (`tools/write_output.py`) only on user action: `output/<KEY>_Test_Cases_<simple|full>.md`, atomic write.

Excel (`tools/render_excel.py`): export one row per test case, with numbered, newline-separated actions and matching expected results, actual results and statuses. Include a `Summary` sheet with counts, assumptions and questions. Store all user-provided strings as text, not formulas. Write `output/<KEY>_Test_Cases.xlsx` atomically only on user action.
