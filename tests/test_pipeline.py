import pytest

from text_to_sql.pipeline import TextToSQLPipeline

from conftest import SCHEMA_TEXT, FakeGemini

KEYS = {"status", "sql_query", "explanation", "tables_used", "conditions_applied", "reason"}


class NoCache:
    @staticmethod
    def make_key(question, schema):
        return "test-only-cache-key"

    @staticmethod
    def get(key):
        return None

    @staticmethod
    def set(key, response):
        pass


def run(fake, question="Show the names of users older than 25.", schema=SCHEMA_TEXT):
    return TextToSQLPipeline(fake.runnable, cache=NoCache()).run(question, schema)
def test_validated_response():
    result = run(FakeGemini())
    assert result.status == "validated"
    assert set(result.model_dump()) == KEYS
    # Taken from the SQL, not from what the model claimed.
    assert result.tables_used == ["users"]
    assert result.conditions_applied == ["WHERE age > 25"]


@pytest.mark.parametrize("intent, clarify, status", [
    ("ambiguous", True, "clarification_required"),
    ("missing_schema", False, "clarification_required"),
    ("modification", True, "clarification_required"),
    ("out_of_scope", True, "rejected"),
])
def test_routing(intent, clarify, status):
    fake = FakeGemini(intent=intent, clarify=clarify, reason="Please explain.")
    result = run(fake, question="Show the best users")
    assert result.status == status and result.sql_query is None
    assert len(fake.calls) == 4  # SQL generation was skipped


@pytest.mark.parametrize("sql", [
    "SELECT salary FROM users", "SELECT * FROM employees",
    "DROP TABLE users", "not sql at all",
])
def test_bad_model_sql_is_withheld(sql):
    result = run(FakeGemini(sql=sql))
    assert result.status == "validation_failed"
    assert result.sql_query is None and result.reason


def test_user_schema_is_used_for_validation():
    result = run(FakeGemini(sql="SELECT title FROM products"),
                 question="List titles", schema="products(title TEXT)")
    assert result.status == "validated"


@pytest.mark.parametrize("error", [TimeoutError(), RuntimeError("429 key=SECRET123")])
def test_gemini_failure(error):
    result = run(FakeGemini(error=error))
    assert result.status == "error"
    assert "SECRET123" not in result.reason


def test_unreadable_model_output():
    assert run(FakeGemini(raw="Sorry, no JSON")).status == "error"


@pytest.mark.parametrize("question, schema", [
    ("Delete all users", SCHEMA_TEXT), ("Show users", "not a schema"),
])
def test_blocked_requests_never_reach_gemini(question, schema):
    fake = FakeGemini()
    assert run(fake, question, schema).status != "validated"
    assert fake.calls == []
