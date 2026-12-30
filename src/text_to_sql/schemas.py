"""Pydantic models for the LLM steps and the final response."""

from typing import Literal

from pydantic import BaseModel, Field


class TableAnalysis(BaseModel):
    tables: list[str]


class ColumnAnalysis(BaseModel):
    columns: list[str]


class ConditionAnalysis(BaseModel):
    conditions: list[str]


class IntentAnalysis(BaseModel):
    intent: Literal[
        "retrieval", "aggregation", "modification",
        "ambiguous", "missing_schema", "out_of_scope",
    ]
    needs_clarification: bool
    reason: str


class SQLResult(BaseModel):
    sql_query: str
    explanation: str
    tables_used: list[str]
    conditions_applied: list[str]


Status = Literal[
    "validated", "clarification_required", "validation_failed", "rejected", "error"
]


class QueryResponse(BaseModel):
    """Every request ends in this shape, whatever happened."""

    status: Status
    sql_query: str | None = None
    explanation: str | None = None
    tables_used: list[str] = Field(default_factory=list)
    conditions_applied: list[str] = Field(default_factory=list)
    reason: str | None = None
