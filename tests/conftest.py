import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from text_to_sql.preprocessing import parse_schema

SCHEMA_TEXT = "users(id INTEGER, name TEXT, age INTEGER, city TEXT)"


class FakeGemini:
    """Answers each chain by looking at its system prompt."""

    def __init__(self, sql="SELECT name FROM users WHERE age > 25",
                 intent="retrieval", clarify=False, reason="ok",
                 error=None, raw=None):
        self.calls = []
        self.sql, self.intent, self.clarify = sql, intent, clarify
        self.reason, self.error, self.raw = reason, error, raw
        self.runnable = RunnableLambda(self._reply)

    def _reply(self, prompt):
        system = prompt.to_messages()[0].content
        self.calls.append(prompt.to_string())
        if self.error:
            raise self.error
        if self.raw is not None:
            return AIMessage(content=self.raw)
        if system.startswith("Identify the tables"):
            data = {"tables": ["users"]}
        elif system.startswith("Identify the columns"):
            data = {"columns": ["users.name"]}
        elif system.startswith("Extract the conditions"):
            data = {"conditions": []}
        elif system.startswith("Classify"):
            data = {"intent": self.intent, "needs_clarification": self.clarify,
                    "reason": self.reason}
        else:
            data = {"sql_query": self.sql, "explanation": "Lists names.",
                    "tables_used": ["invented"], "conditions_applied": ["invented"]}
        # Recent Gemini models return a list of content blocks, so mimic that.
        return AIMessage(content=[{"type": "text", "text": json.dumps(data)}])


@pytest.fixture
def schema():
    return parse_schema(SCHEMA_TEXT)
