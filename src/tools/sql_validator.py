"""SQL guardrails via sqlglot AST.

Three rules enforced before any query reaches BigQuery:
  1. SELECT-only — reject any DML/DDL/utility statement anywhere in the AST.
  2. Table allow-list — every referenced table must be in ``ALLOW_TABLES``.
  3. Row-limit gate — if the top-level SELECT has no ``LIMIT``, inject one.

The function never raises — it returns a triple ``(ok, fixed_sql, errors)``.
"""
from __future__ import annotations

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from src.config import ALLOW_TABLES, settings

# Any of these expression types in the parsed AST means the statement isn't a
# pure SELECT and must be rejected outright.
_FORBIDDEN_TYPES: tuple[type[exp.Expression], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.AlterColumn,
    exp.TruncateTable,
    exp.Command,  # catch-all for utility statements (CALL, GRANT, etc.)
)


@dataclass
class ValidationResult:
    ok: bool
    fixed_sql: str
    errors: list[str]

    def __iter__(self):  # let callers unpack like a tuple
        return iter((self.ok, self.fixed_sql, self.errors))


def validate_sql(
    sql: str,
    *,
    allow_tables: frozenset[str] = ALLOW_TABLES,
    max_rows: int | None = None,
) -> ValidationResult:
    """Validate a SQL string against the read-only allow-list policy."""
    max_rows = max_rows if max_rows is not None else settings.sql_default_row_limit
    errors: list[str] = []

    sql = sql.strip().rstrip(";").strip()
    if not sql:
        return ValidationResult(False, "", ["empty SQL"])

    try:
        # parse() returns a list (multi-statement); we require exactly one stmt
        statements = sqlglot.parse(sql, dialect="bigquery")
    except sqlglot.errors.ParseError as exc:
        return ValidationResult(False, sql, [f"parse error: {exc}"])

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        return ValidationResult(False, sql, [f"expected exactly 1 statement, got {len(statements)}"])

    tree = statements[0]

    # Rule 1: SELECT-only
    if not isinstance(tree, exp.Select):
        errors.append(f"only SELECT statements are allowed (got {type(tree).__name__})")
    for node in tree.walk():
        if isinstance(node, _FORBIDDEN_TYPES):
            errors.append(f"disallowed statement type in query: {type(node).__name__}")
            break

    # Rule 2: Table allow-list
    for table_node in tree.find_all(exp.Table):
        bare = (table_node.name or "").lower()
        if bare and bare not in {t.lower() for t in allow_tables}:
            errors.append(f"table '{bare}' not in allow-list {sorted(allow_tables)}")

    if errors:
        return ValidationResult(False, sql, errors)

    # Rule 3: row-limit injection (only if no LIMIT at top level)
    if tree.args.get("limit") is None:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))

    fixed = tree.sql(dialect="bigquery")
    return ValidationResult(True, fixed, [])


__all__ = ["validate_sql", "ValidationResult"]
