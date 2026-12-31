"""FastAPI REST interface for the Text-to-SQL application."""

from functools import lru_cache

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from text_to_sql.pipeline import TextToSQLPipeline
from text_to_sql.schemas import QueryResponse


class QueryRequest(BaseModel):
    """Input required to generate and validate a SQL query."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural-language database question.",
    )
    database_schema: str = Field(
        ...,
        min_length=1,
        max_length=20000,
        description="Database schema supplied by the user.",
    )


@lru_cache(maxsize=1)
def get_pipeline() -> TextToSQLPipeline:
    """Create the pipeline lazily and reuse it across API requests."""
    return TextToSQLPipeline()


app = FastAPI(
    title="AI-Powered Text-to-SQL Generator API",
    description=(
        "Schema-aware natural-language-to-SQL generation with "
        "read-only SQL validation. SQL is not executed."
    ),
    version="1.0.0",
)


@app.get("/", tags=["General"])
def root() -> dict:
    """Return basic API information."""
    return {
        "name": "AI-Powered Text-to-SQL Generator API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["General"])
def health() -> dict:
    """Check whether the API process is responding."""
    return {"status": "healthy"}


@app.post(
    "/api/v1/query",
    response_model=QueryResponse,
    tags=["Text-to-SQL"],
)
def generate_query(
    request: QueryRequest,
    pipeline: TextToSQLPipeline = Depends(get_pipeline),
) -> QueryResponse:
    """Generate SQL and validate it against the supplied schema."""
    return pipeline.run(
        question=request.question,
        database_schema=request.database_schema,
    )
