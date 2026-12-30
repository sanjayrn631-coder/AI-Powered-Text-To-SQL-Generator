"""The four analysis chains, run in parallel."""

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import Runnable, RunnableParallel, RunnablePassthrough

from text_to_sql import prompts
from text_to_sql.schemas import (
    ColumnAnalysis, ConditionAnalysis, IntentAnalysis, TableAnalysis,
)


def make_analysis_chain(llm: Runnable, instruction: str, output_schema) -> Runnable:
    parser = PydanticOutputParser(pydantic_object=output_schema)
    prompt = prompts.analysis_prompt(instruction).partial(
        format_instructions=parser.get_format_instructions()
    )
    return prompt | llm | parser


def build_parallel_analysis(llm: Runnable) -> RunnableParallel:
    return RunnableParallel(
        original=RunnablePassthrough(),
        tables=make_analysis_chain(llm, prompts.TABLE_INSTRUCTION, TableAnalysis),
        columns=make_analysis_chain(llm, prompts.COLUMN_INSTRUCTION, ColumnAnalysis),
        conditions=make_analysis_chain(llm, prompts.CONDITION_INSTRUCTION, ConditionAnalysis),
        intent=make_analysis_chain(llm, prompts.INTENT_INSTRUCTION, IntentAnalysis),
    )
