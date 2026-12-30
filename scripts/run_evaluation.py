
"""Run the deterministic SQL validation evaluation."""

import json
from pathlib import Path

from text_to_sql.evaluation import evaluate_sql_cases

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "sql_validation_cases.json"
REPORT = ROOT / "evaluation" / "latest_report.json"


def main():
    cases = json.loads(DATASET.read_text(encoding="utf-8"))
    report = evaluate_sql_cases(cases)

    REPORT.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nTEXT-TO-SQL VALIDATION EVALUATION")
    print("--------------------------------")
    print(f"Total cases:       {report['total_cases']}")
    print(f"Passed:            {report['passed']}")
    print(f"Failed:            {report['failed']}")
    print(f"Accuracy:          {report['accuracy_percent']}%")
    print(f"True accepts:      {report['true_accepts']}")
    print(f"True rejections:   {report['true_rejections']}")
    print(f"False accepts:     {report['false_accepts']}")
    print(f"False rejections:  {report['false_rejections']}")
    print(f"\nDetailed report: {REPORT}")

    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status}: {result['id']}")


if __name__ == "__main__":
    main()
