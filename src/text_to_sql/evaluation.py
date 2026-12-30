
"""Deterministic evaluation of SQL validation and safety."""

from text_to_sql.preprocessing import parse_schema
from text_to_sql.validator import validate_sql


def evaluate_sql_cases(cases: list[dict]) -> dict:
    """Compare SQL validator decisions against expected outcomes."""

    if not cases:
        raise ValueError("Evaluation dataset cannot be empty.")

    results = []

    for case in cases:
        schema = parse_schema(case["schema"])
        checked = validate_sql(case["sql"], schema)

        expected = case["expected_valid"]
        actual = checked.valid

        results.append({
            "id": case["id"],
            "expected_valid": expected,
            "actual_valid": actual,
            "passed": expected == actual,
            "reason": checked.reason,
        })

    total = len(results)
    passed = sum(item["passed"] for item in results)

    true_accepts = sum(
        item["expected_valid"] and item["actual_valid"]
        for item in results
    )
    true_rejections = sum(
        not item["expected_valid"] and not item["actual_valid"]
        for item in results
    )
    false_accepts = sum(
        not item["expected_valid"] and item["actual_valid"]
        for item in results
    )
    false_rejections = sum(
        item["expected_valid"] and not item["actual_valid"]
        for item in results
    )

    return {
        "total_cases": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy_percent": round(passed / total * 100, 2),
        "true_accepts": true_accepts,
        "true_rejections": true_rejections,
        "false_accepts": false_accepts,
        "false_rejections": false_rejections,
        "results": results,
    }
