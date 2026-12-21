"""Render finalised test cases to Markdown using the skill's simple or full template."""


def _c(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(_c(x) for x in r) + " |" for r in rows]
    return out


def _simple(c, story):
    L = [f"## {c['id']}: {c['title']}", "", "**Tags:** " + " ".join(c["tags"]), "", "### Test Case Details"]
    L += _table(["Field", "Value"], [
        ["Test Case ID", c["id"]], ["Test Case Title", c["title"]], ["Module", c["module"]],
        ["Priority", c["priority"]], ["Preconditions", "; ".join(f"{n}. {p}" for n, p in enumerate(c["preconditions"], 1))],
        ["Test Data", "; ".join(f"{d['parameter']}: {d['value']}" for d in c["test_data"])],
    ])
    L += ["", "### Test Steps and Results"]
    L += _table(["Step No.", "Test Step", "Expected Result", "Actual Result", "Status"],
                [[s["step"], s["action"], s["expected_result"], s["actual_result"] or "[Fill after execution]", s["status"]] for s in c["steps"]])
    L += ["", "### Overall Test Result"]
    L += _table(["Field", "Result"], [
        ["Overall Expected Result", c["overall_expected_result"]], ["Overall Actual Result", "[Fill after execution]"],
        ["Final Status", c["final_status"]], ["Defect ID", c["defect_id"]], ["Comments", ""]])
    return L


def _full(c, story):
    L = [f"## {c['id']}: {c['title']}", "", "**Tags:** " + " ".join(c["tags"]), "", "### 1. Test Case Information"]
    L += _table(["Field", "Details"], [
        ["Test Case ID", c["id"]], ["Module / Feature", c["module"]],
        ["Requirement / User Story ID", c["requirement_ref"]], ["Test Scenario", c["scenario"]],
        ["Test Case Title", c["title"]], ["Objective / Description", c["objective"]],
        ["Test Type", c["type"]], ["Priority", c["priority"]], ["Technique", c["technique"]],
        ["Source in story", c["source"]], ["Execution Status", c["execution_status"]],
        ["Created By", "AI draft (needs QA review)"], ["Reviewed By", ""]])
    L += ["", "### 2. Preconditions"] + [f"{n}. {_c(p)}" for n, p in enumerate(c["preconditions"], 1)]
    L += ["", "### 3. Test Data"]
    L += _table(["Parameter", "Value", "Notes"], [[d["parameter"], d["value"], d.get("notes", "")] for d in c["test_data"]])
    L += ["", "### 4. Test Steps and Results"]
    L += _table(["Step No.", "Action / Test Step", "Expected Result", "Actual Result", "Step Status"],
                [[s["step"], s["action"], s["expected_result"], s["actual_result"] or "[Complete during execution]", s["status"]] for s in c["steps"]])
    L += ["", "### 5. Postconditions / Cleanup"] + ([f"- {_c(p)}" for p in c.get("postconditions", [])] or ["- NA"])
    L += ["", "### 6. Execution Summary"]
    L += _table(["Field", "Value"], [
        ["Overall Expected Result", c["overall_expected_result"]], ["Overall Actual Result", "[Complete during execution]"],
        ["Final Status", c["final_status"]], ["Defect ID / Link", c["defect_id"]], ["Executed By", ""],
        ["Execution Date", ""], ["Evidence / Attachments", ""], ["Comments", ""]])
    return L


def render_markdown(result, story, template="simple"):
    if template not in ("simple", "full"):
        raise ValueError("template must be 'simple' or 'full'")
    fn = _full if template == "full" else _simple
    L = [f"# Test Cases: {story['key']} - {story['summary']}", "",
         "> **DRAFT - needs QA review.** Generated from the Jira story only. A human owns sign-off.", ""]
    for c in result["test_cases"]:
        L += fn(c, story)
        L.append("")
        L.append("---")
        L.append("")
    if result.get("questions"):
        L += ["## Open questions for the story owner"]
        L += _table(["Question", "Why it matters"], [[q["question"], q["why_it_matters"]] for q in result["questions"]]) + [""]
    if result.get("assumptions"):
        L += ["## Assumptions"]
        L += _table(["Assumption", "Reason"], [[a["assumption"], a["reason"]] for a in result["assumptions"]]) + [""]
    s = result["summary"]
    L += ["## Testcase Summary", ""]
    L += _table(["Field", "Summary"], [
        ["Fix done / Feature Implemented", result["feature_summary"]],
        ["Number of Positive cases", s["Positive"]], ["Number of Negative cases", s["Negative"]],
        ["Number of Edge cases", s["Edge"]], ["Total Number of Testcases", s["Total"]]])
    return "\n".join(L) + "\n"
