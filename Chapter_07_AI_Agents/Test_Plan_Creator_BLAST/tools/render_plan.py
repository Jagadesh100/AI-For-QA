"""Render a validated TestPlanDraft to review-ready Markdown."""


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return out


def _bullets(items):
    return [f"- {_cell(i)}" for i in items] if items else ["- _None stated in the ticket._"]


def render_plan(plan, issue, model="", warnings=None, generated_at=""):
    L = []
    L.append(f"# Test Plan: {issue['key']} - {plan['title']}")
    L.append("")
    L.append("> **DRAFT - needs human review.** Generated from the Jira ticket only. Not approved.")
    L.append("")
    L.append("## 1. Ticket summary")
    L += _table(["Field", "Value"], [
        ["Key", f"[{issue['key']}]({issue['url']})" if issue.get("url") else issue["key"]],
        ["Type", issue.get("issue_type", "")],
        ["Status", issue.get("status", "")],
        ["Priority", issue.get("priority") or "not set"],
        ["Summary", issue.get("summary", "")],
    ])
    L.append("")
    L.append("## 2. Gaps and ambiguities")
    model_gaps = [g["gap"].lower() for g in plan["gaps_and_questions"]]
    gap_rows = [[g, "Detected by tool", "-", "-"] for g in issue.get("source_gaps", [])
                if not any(g.lower() in m for m in model_gaps)]
    gap_rows += [[g["gap"], "Raised by analysis", g["why_it_matters"], g["suggested_owner"]]
                 for g in plan["gaps_and_questions"]]
    if gap_rows:
        L += _table(["Gap / question", "Origin", "Why it matters", "Owner"], gap_rows)
    else:
        L.append("_No gaps detected._")
    L.append("")
    L.append("## 3. Objective")
    L.append(plan["objective"])
    L.append("")
    L.append("## 4. Scope")
    L.append("**In scope**")
    L += _table(["Item", "Source"], [[e["item"], e["source"]] for e in plan["in_scope"]]) if plan["in_scope"] else ["_None stated in the ticket._"]
    L.append("")
    L.append("**Out of scope**")
    L += _table(["Item", "Source"], [[e["item"], e["source"]] for e in plan["out_of_scope"]]) if plan["out_of_scope"] else ["_None stated in the ticket._"]
    L.append("")
    L.append("## 5. Test types and approach")
    L.append("**Test types:** " + (", ".join(plan["test_types"]) or "none selected"))
    L.append("")
    L.append(plan["test_approach"])
    L.append("")
    L.append("## 6. Environments and test data")
    L.append("**Environments**")
    L += _bullets(plan["environments"])
    L.append("")
    L.append("**Test data**")
    L += _bullets(plan["test_data"])
    L.append("")
    L.append("## 7. Entry and exit criteria")
    L.append("**Entry**")
    L += _bullets(plan["entry_criteria"])
    L.append("")
    L.append("**Exit**")
    L += _bullets(plan["exit_criteria"])
    L.append("")
    L.append("## 8. Risks and mitigations")
    L += _table(["Risk", "Mitigation"], [[r["risk"], r["mitigation"]] for r in plan["risks"]]) if plan["risks"] else ["_None stated._"]
    L.append("")
    L.append("## 9. Assumptions")
    L += _table(["Assumption", "Reason"], [[a["assumption"], a["reason"]] for a in plan["assumptions"]]) if plan["assumptions"] else ["_None._"]
    L.append("")
    L.append("## 10. Traceability")
    L += _table(["Requirement", "Source", "Coverage note"],
                [[t["requirement"], t["source"], t["coverage_note"]] for t in plan["traceability"]]) if plan["traceability"] else ["_None._"]
    L.append("")
    if warnings:
        L.append("## Validation warnings")
        L += [f"- {_cell(w)}" for w in warnings]
        L.append("")
    L.append("## Reviewer sign-off")
    L += _table(["Reviewer", "Decision", "Date", "Comments"], [["", "", "", ""]])
    L.append("")
    L.append(f"_Generated {generated_at} from {issue['key']} by model `{model}`. Review before use._")
    return "\n".join(L) + "\n"
