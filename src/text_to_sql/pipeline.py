"""Workflow: guardrails -> cache -> schema -> parallel analysis -> validate."""

import logging

from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable, RunnableBranch, RunnableLambda

from text_to_sql.analysis import build_parallel_analysis
from text_to_sql.cache import RedisResponseCache
from text_to_sql.guardrails import check_input, redact
from text_to_sql.llm import get_llm
from text_to_sql.preprocessing import SchemaError, normalise_question, parse_schema
from text_to_sql.schemas import QueryResponse
from text_to_sql.sql_generator import build_sql_chain
from text_to_sql.validator import validate_sql
from text_to_sql.observability import get_langfuse_handler

logger = logging.getLogger(__name__)


class TextToSQLPipeline:
    def __init__(
        self,
        llm: Runnable | None = None,
        cache: RedisResponseCache | None = None,
    ):
        llm = llm if llm is not None else get_llm()
        self._cache = cache if cache is not None else RedisResponseCache.from_env()
        self._sql_chain = build_sql_chain(llm)

        router = RunnableBranch(
            (self._needs_clarification, RunnableLambda(self._clarify)),
            RunnableLambda(self._generate),
        )

        analyse = build_parallel_analysis(llm)
        self._workflow = RunnableLambda(
            lambda data: {
                **analyse.invoke(data["inputs"]),
                "schema": data["schema"],
            }
        ) | router

    @staticmethod
    def _needs_clarification(result: dict) -> bool:
        intent = result["intent"]
        return intent.needs_clarification or intent.intent not in (
            "retrieval", "aggregation"
        )

    @staticmethod
    def _clarify(result: dict) -> QueryResponse:
        intent = result["intent"]
        status = (
            "rejected"
            if intent.intent == "out_of_scope"
            else "clarification_required"
        )
        return QueryResponse(status=status, reason=redact(intent.reason))

    def _generate(self, result: dict) -> QueryResponse:
        output = self._sql_chain.invoke(result)
        checked = validate_sql(output.sql_query, result["schema"])

        if not checked.valid:
            return QueryResponse(
                status="validation_failed",
                reason=redact(checked.reason),
            )

        return QueryResponse(
            status="validated",
            sql_query=output.sql_query.strip(),
            explanation=redact(output.explanation),
            tables_used=checked.tables_used,
            conditions_applied=checked.conditions_applied,
        )

    def run(self, question: str, database_schema: str) -> QueryResponse:
        stopped = check_input(question, database_schema)
        if stopped:
            return stopped

        try:
            schema = parse_schema(database_schema)
        except SchemaError as error:
            return QueryResponse(status="rejected", reason=redact(str(error)))

        normalised_question = normalise_question(question)
        normalised_schema = schema.to_prompt()

        cache_key = self._cache.make_key(
            normalised_question,
            normalised_schema,
        )

        cached = self._cache.get(cache_key)
        if cached is not None:
            logger.info("Returning cached SQL response")
            return cached

        inputs = {
            "question": normalised_question,
            "database_schema": normalised_schema,
        }
        try:
            handler = get_langfuse_handler()

            trace_config = {
                "run_name": "text-to-sql-query",
            }

            if handler is not None:
                trace_config["callbacks"] = [handler]

            response = self._workflow.invoke(
                {"inputs": inputs, "schema": schema},
                config=trace_config,
            )
        except OutputParserException:
            logger.warning("Model output did not match the expected format")
            return QueryResponse(
                status="error",
                reason="The model returned an unreadable answer. Please try again.",
            )
        except Exception as error:
            logger.error("Model request failed: %s", type(error).__name__)
            return QueryResponse(
                status="error",
                reason="The Gemini request failed. Check your key, quota and connection.",
            )

        self._cache.set(cache_key, response)
        return response
