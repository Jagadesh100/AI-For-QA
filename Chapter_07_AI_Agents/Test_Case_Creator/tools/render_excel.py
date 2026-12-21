"""Render reviewed test cases as an Excel workbook."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


def _append_text_row(sheet, values):
    sheet.append(values)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def render_excel(result, story):
    workbook = Workbook()
    cases_sheet = workbook.active
    cases_sheet.title = "Test Cases"
    headers = [
        "Test Case ID", "Jira ID", "Title", "Type", "Priority", "Tags",
        "Module", "Scenario", "Objective", "Preconditions", "Test Data",
        "Step No.", "Action", "Expected Result", "Actual Result", "Step Status",
        "Overall Expected Result", "Postconditions", "Technique", "Source",
        "Execution Status", "Final Status", "Defect ID",
    ]
    _append_text_row(cases_sheet, headers)
    for cell in cases_sheet[1]:
        cell.font = Font(bold=True)
    cases_sheet.freeze_panes = "A2"

    for case in result["test_cases"]:
        data = "\n".join(
            f"{item['parameter']}: {item['value']}"
            + (f" ({item['notes']})" if item.get("notes") else "")
            for item in case["test_data"]
        )
        steps = case["steps"]
        _append_text_row(cases_sheet, [
            case["id"], case["requirement_ref"], case["title"], case["type"],
            case["priority"], " ".join(case["tags"]), case["module"],
            case["scenario"], case["objective"], "\n".join(case["preconditions"]),
            data, "\n".join(str(step["step"]) for step in steps),
            "\n".join(f"{step['step']}. {step['action']}" for step in steps),
            "\n".join(f"{step['step']}. {step['expected_result']}" for step in steps),
            "\n".join(f"{step['step']}. {step['actual_result']}" for step in steps),
            "\n".join(f"{step['step']}. {step['status']}" for step in steps),
            case["overall_expected_result"], "\n".join(case["postconditions"]),
            case["technique"], case["source"], case["execution_status"],
            case["final_status"], case["defect_id"],
        ])

    cases_sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{cases_sheet.max_row}"
    for column in range(1, len(headers) + 1):
        cases_sheet.column_dimensions[get_column_letter(column)].width = 28

    summary = workbook.create_sheet("Summary")
    counts = result["summary"]
    for row in [
        ["Field", "Summary"],
        ["Status", "DRAFT - needs QA review"],
        ["Jira ID", story["key"]],
        ["Story", story["summary"]],
        ["Fix done / Feature Implemented", result["feature_summary"]],
        ["Number of Positive cases", counts["Positive"]],
        ["Number of Negative cases", counts["Negative"]],
        ["Number of Edge cases", counts["Edge"]],
        ["Total Number of Testcases", counts["Total"]],
    ]:
        _append_text_row(summary, row)
    if result["questions"]:
        _append_text_row(summary, ["Open questions", "Why it matters"])
        for question in result["questions"]:
            _append_text_row(summary, [question["question"], question["why_it_matters"]])
    if result["assumptions"]:
        _append_text_row(summary, ["Assumptions", "Reason"])
        for assumption in result["assumptions"]:
            _append_text_row(summary, [assumption["assumption"], assumption["reason"]])
    for cell in summary[1]:
        cell.font = Font(bold=True)
    summary.column_dimensions["A"].width = 34
    summary.column_dimensions["B"].width = 80

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
