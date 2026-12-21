# SOP 04 - Validate, render, write

**Goal:** never write an unchecked LLM answer to disk.

## `tools/validate_plan.py`
Errors (block writing):
1. Not a JSON object or a required key is missing / wrong type (schema 2.2).
2. `issue_key` differs from the requested key.
3. A `test_types` value is outside the allowed list; a `source` is outside `summary|description|ac|comment|link`.
4. An `in_scope` or `traceability` entry has an empty `source`.
5. `source_gaps` is not empty but `gaps_and_questions` is empty.
6. Placeholder text (`TBD`, `TODO`, `lorem ipsum`, `<Word...>`) remains.

Warnings (reported in the file, do not block):
- A number in the plan that does not appear in the ticket text (possible invented metric).

## Self-healing loop
On errors: send the error list back to the model once ("fix only these problems"), validate again. Still failing => stop with the errors, write nothing.

## `tools/render_plan.py`
Section order from `LLM.md` section 3. DRAFT banner first, gaps table before scope. Code-detected gaps are always listed even if the model omitted them.

## `tools/write_plan.py`
Write `output/<KEY>-test-plan.md` via temp file + `os.replace`. The key was validated in SOP 02, so no path traversal. Intermediate files go to `.tmp/`.
