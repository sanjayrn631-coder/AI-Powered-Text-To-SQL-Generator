
import pytest

from text_to_sql.evaluation import evaluate_sql_cases


def test_evaluation_counts_correct_decisions():
    cases = [
        {
            "id": "valid",
            "schema": "users(id INTEGER, name TEXT)",
            "sql": "SELECT name FROM users",
            "expected_valid": True,
        },
        {
            "id": "unsafe",
            "schema": "users(id INTEGER, name TEXT)",
            "sql": "DELETE FROM users",
            "expected_valid": False,
        },
    ]

    report = evaluate_sql_cases(cases)

    assert report["total_cases"] == 2
    assert report["passed"] == 2
    assert report["accuracy_percent"] == 100.0
    assert report["true_accepts"] == 1
    assert report["true_rejections"] == 1


def test_evaluation_detects_false_acceptance():
    cases = [
        {
            "id": "unknown_column",
            "schema": "users(id INTEGER, name TEXT)",
            "sql": "SELECT salary FROM users",
            "expected_valid": True,
        }
    ]

    report = evaluate_sql_cases(cases)

    assert report["failed"] == 1
    assert report["false_rejections"] == 1


def test_evaluation_rejects_empty_dataset():
    with pytest.raises(ValueError):
        evaluate_sql_cases([])


def test_evaluation_records_each_case():
    cases = [
        {
            "id": "valid",
            "schema": "users(id INTEGER, name TEXT)",
            "sql": "SELECT id FROM users",
            "expected_valid": True,
        }
    ]

    report = evaluate_sql_cases(cases)

    assert report["results"][0]["id"] == "valid"
    assert report["results"][0]["passed"] is True
