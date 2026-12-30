"""Structured SQL generation."""

import json

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import Runnable, RunnableLambda

from text_to_sql import prompts
from text_to_sql.schemas import SQLResult


def prepare_sql_input(result: dict) -> dict:
    analysis = {
        key: value.model_dump()
        for key, value in result.items()
        if key not in ("original", "schema")
    }
    return {**result["original"], "analysis": json.dumps(analysis)}


def build_sql_chain(llm: Runnable) -> Runnable:
    parser = PydanticOutputParser(pydantic_object=SQLResult)
    prompt = prompts.sql_prompt().partial(
        format_instructions=parser.get_format_instructions()
    )
    return RunnableLambda(prepare_sql_input) | prompt | llm | parser
