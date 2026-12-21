"""Add what the app (not the LLM) owns: IDs, tags, step numbers, status fields, summary counts."""


def finalise_cases(data, key):
    key = key.upper()
    out = []
    for i, c in enumerate(data["test_cases"], 1):
        case = dict(c)
        case["id"] = f"TC-{key}-{i:03d}"
        case["requirement_ref"] = key
        case["tags"] = [f"@JIRA-{key}", f"@Priority_{c['priority']}", f"@{c['type']}"]
        case["test_data"] = list(c.get("test_data") or []) or [{"parameter": "NA", "value": "NA", "notes": "No test data required"}]
        case["steps"] = [{"step": n, "action": s["action"], "expected_result": s["expected_result"],
                          "actual_result": "", "status": "Not Run"} for n, s in enumerate(c["steps"], 1)]
        case["execution_status"] = "Not Executed"
        case["final_status"] = "Not Run"
        case["defect_id"] = "N/A"
        out.append(case)
    counts = {t: sum(1 for c in out if c["type"] == t) for t in ("Positive", "Negative", "Edge")}
    return {
        "story_key": key,
        "feature_summary": data["feature_summary"],
        "test_cases": out,
        "assumptions": data.get("assumptions", []),
        "questions": data.get("questions", []),
        "summary": {**counts, "Total": len(out)},
    }
