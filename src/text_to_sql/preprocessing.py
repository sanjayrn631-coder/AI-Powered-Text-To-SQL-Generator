"""Turn the user's schema text into a checked structure.

Accepted formats:
    users(id INTEGER, name TEXT)
    CREATE TABLE users (id INTEGER, name TEXT);
"""

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class SchemaError(ValueError):
    """The supplied schema cannot be understood."""


@dataclass(frozen=True)
class ParsedSchema:
    tables: dict[str, dict[str, str]]  # table -> {column: type}
    foreign_keys: tuple[str, ...] = ()

    def to_prompt(self) -> str:
        """Rebuilt from parsed names, so comments and extra text never reach the LLM."""
        lines = [
            f"{table}({', '.join(f'{c} {t}' for c, t in columns.items())})"
            for table, columns in self.tables.items()
        ]
        lines += [f"Foreign key: {key}" for key in self.foreign_keys]
        return "\n".join(lines)


def normalise_question(question: str) -> str:
    return " ".join(question.split())


def _split_compact(text: str) -> list[str]:
    """Split 'a(x), b(y)' into blocks, respecting nested brackets such as VARCHAR(20)."""
    blocks, depth, start = [], 0, 0
    for index, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise SchemaError("The schema has an unmatched ')'.")
            if depth == 0:
                blocks.append(text[start : index + 1].strip(" \t\r\n;,"))
                start = index + 1
    if depth or text[start:].strip(" \t\r\n;,") or not blocks:
        raise SchemaError("Use the format: table(column TYPE, column TYPE)")
    return blocks


def _check_name(name: str) -> str:
    if not NAME.fullmatch(name) or name.lower().startswith("sqlite_"):
        raise SchemaError(f"Unsupported table or column name: {name[:40]!r}")
    return name


def _statements(text: str) -> list:
    try:
        if re.search(r"\bcreate\s+table\b", text, re.IGNORECASE):
            parsed = sqlglot.parse(text, read="sqlite")
            return [s for s in parsed if s and not isinstance(s, exp.Semicolon)]
        return [
            sqlglot.parse_one(f"CREATE TABLE {block}", read="sqlite")
            for block in _split_compact(text)
        ]
    except sqlglot.errors.SqlglotError as error:
        raise SchemaError("The schema could not be parsed.") from error


def parse_schema(text: str) -> ParsedSchema:
    tables: dict[str, dict[str, str]] = {}
    foreign_keys: list[str] = []

    for statement in _statements(text):
        body = statement.this if isinstance(statement, exp.Create) else None
        if not isinstance(body, exp.Schema) or statement.args.get("kind") != "TABLE":
            raise SchemaError("The schema may only contain table definitions.")
        if body.this.db or body.this.catalog:
            raise SchemaError("Database prefixes such as main.users are not supported.")

        table = _check_name(body.this.name)
        if table.lower() in {t.lower() for t in tables}:
            raise SchemaError(f"Table {table} is defined twice.")

        columns: dict[str, str] = {}
        for item in body.expressions:
            if isinstance(item, (exp.ColumnDef, exp.Identifier)):
                column = _check_name(item.name)
                if column.lower() in {c.lower() for c in columns}:
                    raise SchemaError(f"Column {table}.{column} is defined twice.")
                kind = item.args.get("kind")
                columns[column] = kind.sql(dialect="sqlite") if kind else "TEXT"
                for reference in item.find_all(exp.Reference):
                    foreign_keys.append(_link(table, [column], reference))
            else:
                for key in item.find_all(exp.ForeignKey):
                    names = [_check_name(c.name) for c in key.expressions]
                    foreign_keys.append(_link(table, names, key.args["reference"]))
        if not columns:
            raise SchemaError(f"Table {table} has no columns.")
        tables[table] = columns

    if not tables:
        raise SchemaError("No tables were found in the schema.")
    return ParsedSchema(tables, tuple(foreign_keys))


def _link(table: str, columns: list[str], reference: exp.Reference) -> str:
    target = reference.this
    if isinstance(target, exp.Schema):
        other = _check_name(target.this.name)
        other_columns = [_check_name(c.name) for c in target.expressions]
    else:
        other, other_columns = _check_name(target.name), []
    return f"{table}({', '.join(columns)}) -> {other}({', '.join(other_columns)})"
