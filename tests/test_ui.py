import httpx
import pytest

from text_to_sql import ui
from text_to_sql.pipeline import TextToSQLPipeline

from conftest import SCHEMA_TEXT, FakeGemini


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


def handler(fake):
    return ui.make_handler(
        lambda: TextToSQLPipeline(fake.runnable, cache=NoCache())
    )

def test_validated_result_reaches_the_outputs():
    status, sql, explanation, tables, conditions, message = handler(FakeGemini())(
        "Show names of users older than 25", SCHEMA_TEXT)
    assert "Validated" in status
    assert sql.startswith("SELECT name") and explanation and tables == "users"
    assert conditions == "WHERE age > 25" and message == ""


@pytest.mark.parametrize("fake, question, label", [
    (FakeGemini(intent="missing_schema", clarify=True, reason="No salary column."),
     "Show salaries", "Clarification required"),
    (FakeGemini(), "Delete all users", "Clarification required"),
    (FakeGemini(), "", "Request rejected"),
    (FakeGemini(sql="SELECT salary FROM users"), "Show pay", "Validation failed"),
    (FakeGemini(error=RuntimeError("SECRET123")), "Show users", "Something went wrong"),
])
def test_problems_show_a_message_and_no_sql(fake, question, label):
    result = handler(fake)(question, SCHEMA_TEXT)
    assert label in result[0]
    assert result[1] == "" and result[5]
    assert "SECRET123" not in "".join(result)


def test_startup_failure_is_safe():
    def broken():
        raise ValueError("key SECRET123 is bad")

    result = ui.make_handler(broken)("Show users", SCHEMA_TEXT)
    assert "Something went wrong" in result[0]
    assert "SECRET123" not in "".join(result)


def test_pipeline_is_created_once():
    created = []

    def factory():
        created.append(1)
        return TextToSQLPipeline(FakeGemini().runnable)

    generate = ui.make_handler(factory)
    generate("Show users", SCHEMA_TEXT)
    generate("Show users", SCHEMA_TEXT)
    assert len(created) == 1


def test_app_serves_the_page():
    app = ui.build_app()
    _, url, _ = app.launch(prevent_thread_lock=True, quiet=True)
    try:
        assert httpx.get(url, trust_env=False).status_code == 200
        config = httpx.get(f"{url.rstrip('/')}/config", trust_env=False).text
        for label in ("Database schema", "Your question", "Generate SQL", "Clear"):
            assert label in config
    finally:
        app.close()
