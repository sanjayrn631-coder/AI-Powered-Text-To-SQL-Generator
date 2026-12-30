"""SQLGlot checks. This is the safety layer and never relies on the LLM."""

from dataclasses import dataclass, field

import sqlglot
from sqlglot import exp
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope

from text_to_sql.preprocessing import ParsedSchema

MAX_SQL_LENGTH = 5000

FORBIDDEN = (
    exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter,
    exp.Command, exp.Into, exp.Pragma, exp.Attach, exp.Detach,
)

# Allowlist: anything not listed (load_extension, randomblob, printf...) is rejected.
ALLOWED_FUNCTIONS = (
    exp.Count, exp.Sum, exp.Avg, exp.Min, exp.Max, exp.Coalesce, exp.Nullif,
    exp.Lower, exp.Upper, exp.Length, exp.Trim, exp.Substring, exp.StrPosition,
    exp.Replace, exp.Round, exp.Abs, exp.Cast, exp.Case, exp.If, exp.And, exp.Or,
    exp.Exists, exp.GroupConcat, exp.RowNumber, exp.Rank, exp.DenseRank,
    exp.Date, exp.TimeToStr, exp.TsOrDsToTimestamp,
    exp.CurrentDate, exp.CurrentTimestamp,
)
ALLOWED_ANONYMOUS = {"total", "date", "datetime", "time", "julianday"}


@dataclass
class ValidationResult:
    valid: bool
    reason: str | None = None
    tables_used: list[str] = field(default_factory=list)
    conditions_applied: list[str] = field(default_factory=list)


def _check_functions(query: exp.Expression) -> None:
    for node in query.find_all(exp.Func):
        if isinstance(node, exp.Anonymous):
            if node.name.lower() not in ALLOWED_ANONYMOUS:
                raise ValueError(f"Function is not allowed: {node.name}")
        elif not isinstance(node, ALLOWED_FUNCTIONS):
            raise ValueError(f"Function is not allowed: {node.sql_name()}")


def _check_tables(query: exp.Expression, known: dict[str, str]) -> list[str]:
    """Return the schema tables used. CTE names are allowed where they are in scope."""
    cte_names = {cte.alias.lower() for cte in query.find_all(exp.CTE)}
    used = set()
    for table in query.find_all(exp.Table):
        name = table.name.lower()
        if table.db or table.catalog:
            raise ValueError(f"Unknown table: {table.sql()}")
        if name not in known and name not in cte_names:
            raise ValueError(f"Unknown table: {table.name or table.sql()}")

    for scope in traverse_scope(query):
        for source in scope.sources.values():
            if isinstance(source, exp.Table):
                name = source.name.lower()
                if name not in known:
                    raise ValueError(f"Unknown table: {source.name}")
                used.add(known[name])
    return sorted(used)


def _conditions(query: exp.Expression) -> list[str]:
    """Read the clauses from the SQL itself, not from the LLM's description."""
    wanted = (exp.Join, exp.Where, exp.Group, exp.Having, exp.Order, exp.Limit)
    found = []
    for node in query.find_all(*wanted):
        if isinstance(node, exp.Join) and not node.args.get("on"):
            continue
        found.append(node.sql(dialect="sqlite").strip())
    return found


def validate_sql(sql: str, schema: ParsedSchema) -> ValidationResult:
    try:
        if not sql or not sql.strip():
            raise ValueError("The SQL query is empty.")
        if len(sql) > MAX_SQL_LENGTH:
            raise ValueError("The SQL query is too long.")

        statements = [
            s for s in sqlglot.parse(sql, read="sqlite")
            if s is not None and not isinstance(s, exp.Semicolon)
        ]
        if len(statements) != 1:
            raise ValueError("Exactly one query is allowed.")
        query = statements[0]

        if not isinstance(query, exp.Select):
            raise ValueError("Only SELECT queries are supported.")
        if any(isinstance(node, FORBIDDEN) for node in query.walk()):
            raise ValueError("Non-read-only operation detected.")
        if any(w.args.get("recursive") for w in query.find_all(exp.With)):
            raise ValueError("Recursive queries are not allowed.")
        _check_functions(query)

        known = {name.lower(): name for name in schema.tables}
        # SQLite treats a self-referencing CTE as recursive even without the
        # RECURSIVE keyword, so a CTE may not reuse a real table's name.
        if any(cte.alias.lower() in known for cte in query.find_all(exp.CTE)):
            raise ValueError("A temporary (CTE) name may not reuse a table name.")
        tables = _check_tables(query, known)
        conditions = _conditions(query)

        # SQLite ignores the case of names, so compare in lower case.
        lowered = query.copy()
        for identifier in lowered.find_all(exp.Identifier):
            identifier.set("this", identifier.this.lower())
        qualify(
            lowered,
            dialect="sqlite",
            schema={
                t.lower(): {c.lower(): kind for c, kind in columns.items()}
                for t, columns in schema.tables.items()
            },
            validate_qualify_columns=True,
        )
        return ValidationResult(True, None, tables, conditions)

    except ValueError as error:
        return ValidationResult(False, str(error))
    except sqlglot.errors.ParseError:
        return ValidationResult(False, "The SQL has a syntax error.")
    except sqlglot.errors.OptimizeError as error:
        return ValidationResult(False, f"Schema check failed: {error}")
    except Exception:
        # Fail closed: anything we cannot analyse is not approved.
        return ValidationResult(False, "The SQL could not be verified.")
