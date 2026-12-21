"""Validate LLM-produced test cases. Model output is untrusted."""
import json
import re

SOURCES = {"ac", "description", "summary", "comment", "link"}
PRIORITIES = {"P0", "P1", "P2", "P3"}
TYPES = {"Positive", "Negative", "Edge"}
TECHNIQUES = {"Boundary Value", "Equivalence Partition", "Error Guessing", "State Transition", "None"}
CASE_STR = ["title", "module", "scenario", "objective", "overall_expected_result"]
PLACEHOLDER = re.compile(r"\b(TBD|TODO|lorem ipsum)\b|<[A-Za-z][^<>\n]{0,40}>", re.I)
DEPENDENCY = re.compile(r"\bTC-[A-Z0-9_]+-\d+\b|\bprevious (test|case)\b|\bprior test\b", re.I)


def _nonempty(v):
    return isinstance(v, str) and v.strip() != ""


def validate_cases(data, story, requested_key):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["The answer is not a JSON object."], warnings

    if not _nonempty(data.get("story_key")) or data["story_key"].strip().upper() != requested_key.upper():
        errors.append(f"'story_key' must be '{requested_key}'.")
    if not _nonempty(data.get("feature_summary")):
        errors.append("'feature_summary' must be a non-empty string.")
    for field, subs in (("assumptions", ["assumption", "reason"]), ("questions", ["question", "why_it_matters"])):
        value = data.get(field)
        if not isinstance(value, list):
            errors.append(f"'{field}' must be a list.")
            continue
        for i, entry in enumerate(value):
            if not isinstance(entry, dict) or not all(_nonempty(entry.get(s)) for s in subs):
                errors.append(f"'{field}[{i}]' needs non-empty {subs}.")

    cases = data.get("test_cases")
    if not isinstance(cases, list) or not cases:
        errors.append("'test_cases' must be a non-empty list.")
        cases = []
    seen_titles = set()
    for i, c in enumerate(cases):
        p = f"test_cases[{i}]"
        if not isinstance(c, dict):
            errors.append(f"{p} must be an object.")
            continue
        for f in CASE_STR:
            if not _nonempty(c.get(f)):
                errors.append(f"{p}.{f} must be a non-empty string.")
        if _nonempty(c.get("title")):
            if not c["title"].strip().lower().startswith("verify"):
                errors.append(f"{p}.title must start with 'Verify' (got '{c['title'][:40]}').")
            if c["title"].strip().lower() in seen_titles:
                warnings.append(f"Duplicate title: '{c['title'][:60]}'.")
            seen_titles.add(c["title"].strip().lower())
        if c.get("priority") not in PRIORITIES:
            errors.append(f"{p}.priority is '{c.get('priority')}' but must be one of {sorted(PRIORITIES)}.")
        if c.get("type") not in TYPES:
            errors.append(f"{p}.type is '{c.get('type')}' but must be one of {sorted(TYPES)}.")
        if c.get("source") not in SOURCES:
            errors.append(f"{p}.source is '{c.get('source')}' but must be one of {sorted(SOURCES)}.")
        if c.get("technique") not in TECHNIQUES:
            errors.append(f"{p}.technique is '{c.get('technique')}' but must be one of {sorted(TECHNIQUES)}.")
        pre = c.get("preconditions")
        if not isinstance(pre, list) or not pre or not all(_nonempty(x) for x in pre):
            errors.append(f"{p}.preconditions must be a non-empty list of strings.")
        post = c.get("postconditions")
        if not isinstance(post, list) or not all(isinstance(x, str) for x in post):
            errors.append(f"{p}.postconditions must be a list of strings.")
        td = c.get("test_data")
        if not isinstance(td, list) or not all(
                isinstance(x, dict) and all(_nonempty(x.get(k)) for k in ("parameter", "value")) for x in td):
            errors.append(f"{p}.test_data must be a list of {{parameter, value, notes}} (use value 'NA' when not applicable).")
        steps = c.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{p}.steps must be a non-empty list.")
        else:
            for j, s in enumerate(steps):
                if not isinstance(s, dict) or not _nonempty(s.get("action")) or not _nonempty(s.get("expected_result")):
                    errors.append(f"{p}.steps[{j}] needs a non-empty action and expected_result.")
        if DEPENDENCY.search(json.dumps(c, ensure_ascii=False)):
            errors.append(f"{p} depends on another test case; every case must be independently executable.")

    if story.get("source_gaps") and not data.get("questions"):
        errors.append("The story has detected gaps (" + "; ".join(story["source_gaps"]) + ") but 'questions' is empty.")
    blob = json.dumps(data, ensure_ascii=False)
    found = PLACEHOLDER.search(blob)
    if found:
        errors.append(f"Placeholder text remains: '{found.group(0)}'.")
    types = {c.get("type") for c in cases if isinstance(c, dict)}
    if cases and "Negative" not in types:
        warnings.append("No Negative test cases were produced.")
    if cases and "Edge" not in types:
        warnings.append("No Edge test cases were produced.")
    return errors, warnings
