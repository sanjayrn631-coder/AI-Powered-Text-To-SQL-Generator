from text_to_sql.sql_generator import build_sql_chain
from text_to_sql.schemas import TableAnalysis

from conftest import SCHEMA_TEXT, FakeGemini


def test_sql_chain_sends_question_and_analysis():
    fake = FakeGemini()
    output = build_sql_chain(fake.runnable).invoke({
        "original": {"question": "Show names", "database_schema": SCHEMA_TEXT},
        "tables": TableAnalysis(tables=["users"]),
    })
    assert output.sql_query.startswith("SELECT")
    assert "Show names" in fake.calls[0] and '"tables"' in fake.calls[0]
