from text_to_sql.analysis import build_parallel_analysis

from conftest import SCHEMA_TEXT, FakeGemini


def test_four_analyses_run():
    fake = FakeGemini()
    result = build_parallel_analysis(fake.runnable).invoke(
        {"question": "Show names", "database_schema": SCHEMA_TEXT}
    )
    assert result["tables"].tables == ["users"]
    assert result["intent"].intent == "retrieval"
    assert len(fake.calls) == 4
