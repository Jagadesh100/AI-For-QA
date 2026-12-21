"""Validate an LLM-produced TestPlanDraft (schema 2.2). Never trust model output."""
import json
import re

SOURCES = {"summary", "description", "ac", "comment", "link"}
TEST_TYPES = {"functional", "negative", "boundary", "regression", "api", "ui", "security", "performance", "accessibility"}
OWNERS = {"BA", "Dev", "PO", "QA"}

STR_FIELDS = ["issue_key", "title", "objective", "test_approach"]
STR_LISTS = ["test_types", "environments", "test_data", "entry_criteria", "exit_criteria"]
OBJ_LISTS = {
    "in_scope": ["item", "source"],
    "out_of_scope": ["item", "source"],
    "risks": ["risk", "mitigation"],
    "assumptions": ["assumption", "reason"],
    "gaps_and_questions": ["gap", "why_it_matters", "suggested_owner"],
    "traceability": ["requirement", "source", "coverage_note"],
}
PLACEHOLDER = re.compile(r"\b(TBD|TODO|lorem ipsum)\b|<[A-Za-z][^<>\n]{0,40}>", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _numbers(text):
    return set(NUMBER.findall(text or ""))


def validate_plan(plan, issue, requested_key):
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return ["The plan is not a JSON object."], warnings

    for field in STR_FIELDS:
        if not isinstance(plan.get(field), str) or not plan[field].strip():
            errors.append(f"'{field}' must be a non-empty string.")
    for field in STR_LISTS:
        value = plan.get(field)
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            errors.append(f"'{field}' must be a list of strings.")
    for field, subkeys in OBJ_LISTS.items():
        value = plan.get(field)
        if not isinstance(value, list):
            errors.append(f"'{field}' must be a list of objects.")
            continue
        for i, entry in enumerate(value):
            if not isinstance(entry, dict):
                errors.append(f"'{field}[{i}]' must be an object.")
                continue
            for sub in subkeys:
                if not isinstance(entry.get(sub), str) or not entry[sub].strip():
                    errors.append(f"'{field}[{i}].{sub}' must be a non-empty string.")
            if "source" in subkeys and entry.get("source") and entry["source"] not in SOURCES:
                errors.append(f"'{field}[{i}].source' is '{entry['source']}' but must be one of {sorted(SOURCES)}.")
            if field == "gaps_and_questions" and entry.get("suggested_owner") and entry["suggested_owner"] not in OWNERS:
                errors.append(f"'gaps_and_questions[{i}].suggested_owner' must be one of {sorted(OWNERS)}.")

    if isinstance(plan.get("issue_key"), str) and plan["issue_key"].strip().upper() != requested_key.upper():
        errors.append(f"'issue_key' is '{plan['issue_key']}' but the requested ticket is '{requested_key}'.")
    if isinstance(plan.get("test_types"), list):
        for t in plan["test_types"]:
            if isinstance(t, str) and t not in TEST_TYPES:
                errors.append(f"test type '{t}' is not allowed; use only {sorted(TEST_TYPES)}.")
    if issue.get("source_gaps") and not plan.get("gaps_and_questions"):
        errors.append("The ticket has detected gaps (" + "; ".join(issue["source_gaps"]) + ") but 'gaps_and_questions' is empty.")

    blob = json.dumps(plan, ensure_ascii=False)
    found = PLACEHOLDER.search(blob)
    if found:
        errors.append(f"Placeholder text remains: '{found.group(0)}'.")

    issue_text = json.dumps(issue, ensure_ascii=False)
    invented = sorted(_numbers(blob) - _numbers(issue_text) - _numbers(requested_key))
    if invented:
        warnings.append("Numbers in the plan that are not in the ticket (check for invented metrics): " + ", ".join(invented[:10]))
    return errors, warnings
