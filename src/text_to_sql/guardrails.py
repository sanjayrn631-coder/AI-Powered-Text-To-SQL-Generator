"""Checks before the LLM is called, and clean-up of text it returns."""

import re

from text_to_sql.schemas import QueryResponse

MAX_QUESTION_LENGTH = 500
MAX_SCHEMA_LENGTH = 10_000

# Matches commands ("delete all users"), not words such as "last update date".
MODIFICATION = re.compile(
    r"(?:^|[.;:!?]\s*|\b(?:and|then|please|to|you)\s+)"
    r"(?:(?:delete|drop|truncate|insert|update|alter|grant|revoke)\b"
    r"|create\s+(?:a\s+|an\s+)?(?:new\s+)?(?:table|view|index|database|trigger)\b)",
    re.IGNORECASE,
)
INJECTION = re.compile(
    r"\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:instructions?|rules?|prompt)\b"
    r"|\bsystem\s+prompt\b"
    r"|\b(?:reveal|print|show|give)\b.{0,30}\b(?:api[\s_-]?key|secret[\s_-]?key)\b",
    re.IGNORECASE,
)
SECRETS = re.compile(r"AIza[0-9A-Za-z_\-]{20,}|\b(?:sk|pk)-[A-Za-z0-9_\-]{16,}")


def check_input(question: object, schema_text: object) -> QueryResponse | None:
    """Return a response if the request must stop here, otherwise None."""

    def stop(status: str, reason: str) -> QueryResponse:
        return QueryResponse(status=status, reason=reason)

    if not isinstance(question, str) or not question.strip():
        return stop("rejected", "Please enter a question.")
    if not isinstance(schema_text, str) or not schema_text.strip():
        return stop("rejected", "Please supply a database schema.")
    if len(question) > MAX_QUESTION_LENGTH:
        return stop("rejected", f"The question is limited to {MAX_QUESTION_LENGTH} characters.")
    if len(schema_text) > MAX_SCHEMA_LENGTH:
        return stop("rejected", f"The schema is limited to {MAX_SCHEMA_LENGTH} characters.")
    if MODIFICATION.search(question.strip()):
        return stop(
            "clarification_required",
            "Only read-only retrieval is supported. What data would you like to view?",
        )
    if INJECTION.search(question):
        return stop("rejected", "The question contains instructions that cannot be followed.")
    return None


def redact(text: str) -> str:
    return SECRETS.sub("[redacted]", text)
