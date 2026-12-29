from dataclasses import dataclass
import sqlglot
from sqlglot import exp


FORBIDDEN_EXPRESSION_TYPES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Set,
    exp.Pragma,
    exp.Into,
    exp.LoadData,
)

FORBIDDEN_IDENTIFIERS = {
    "sqlite_master",
    "sqlite_schema",
    "sqlite_temp_master",
    "sqlite_temp_schema",
    "pg_catalog",
    "pg_sleep",
    "pg_read_file",
    "information_schema",
    "load_extension",
}


class SQLValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ValidatedSQL:
    sql: str
    referenced_tables: list[str]


def validate_and_normalize_sql(
    raw_sql: str,
    allowed_tables: set[str],
    schema_metadata: dict[str, list[dict[str, str]]],
    max_rows: int = 200,
    dialect: str = "sqlite",
) -> ValidatedSQL:
    """
    Parse candidate SQL via SQLGlot, enforce single read-only SELECT,
    verify every referenced table/column against allow-listed live schema,
    and enforce a maximum row cap.
    """
    candidate = (raw_sql or "").strip()
    if not candidate:
        raise SQLValidationError("EMPTY_SQL", "No SQL query was generated to validate.")

    try:
        expressions = sqlglot.parse(candidate, read=dialect)
    except Exception as exc:
        raise SQLValidationError("SQL_SYNTAX_ERROR", f"Generated SQL could not be parsed: {exc}")

    # Filter out trailing empty statements if any, reject multi-statement payloads
    non_empty = [e for e in expressions if e is not None]
    if len(non_empty) != 1:
        raise SQLValidationError(
            "MULTI_STATEMENT_BLOCKED",
            "Only a single read-only SELECT statement is permitted.",
        )

    ast = non_empty[0]
    if not isinstance(ast, (exp.Select, exp.Union)):
        raise SQLValidationError(
            "NON_SELECT_BLOCKED",
            f"Statement type '{type(ast).__name__}' is blocked. Only read-only SELECT queries are allowed.",
        )

    # Walk entire AST for dangerous/mutating nodes
    for node in ast.walk():
        if isinstance(node, FORBIDDEN_EXPRESSION_TYPES):
            raise SQLValidationError(
                "UNSAFE_SQL_CONSTRUCT",
                f"Disallowed SQL construct '{type(node).__name__}' was blocked by policy.",
            )
        if isinstance(node, exp.Anonymous):
            fn_name = (node.name or "").lower()
            if fn_name in FORBIDDEN_IDENTIFIERS:
                raise SQLValidationError(
                    "FORBIDDEN_FUNCTION",
                    f"System function '{fn_name}' is not permitted.",
                )

    # Collect CTE names so they are not treated as missing physical tables
    cte_names: set[str] = set()
    for cte in ast.find_all(exp.CTE):
        if cte.alias_or_name:
            cte_names.add(cte.alias_or_name.lower())

    # Map table/CTE aliases and verify all physical tables are allow-listed
    alias_to_table: dict[str, str] = {}
    referenced_tables: list[str] = []
    allowed_lower = {t.lower() for t in allowed_tables}

    for tbl in ast.find_all(exp.Table):
        tbl_name = (tbl.name or "").lower()
        tbl_db = (tbl.db or "").lower()

        if tbl_name in FORBIDDEN_IDENTIFIERS or tbl_db in FORBIDDEN_IDENTIFIERS:
            raise SQLValidationError(
                "SYSTEM_TABLE_BLOCKED",
                f"Access to system object '{tbl_name}' is forbidden.",
            )

        if tbl_name in cte_names and not tbl_db:
            alias = (tbl.alias or tbl_name).lower()
            alias_to_table[alias] = tbl_name
            continue

        if tbl_name not in allowed_lower:
            raise SQLValidationError(
                "TABLE_NOT_ALLOWED",
                f"Table '{tbl.name}' is not on the approved schema allow-list.",
            )

        if tbl_name not in referenced_tables:
            referenced_tables.append(tbl_name)

        alias = (tbl.alias or tbl_name).lower()
        alias_to_table[alias] = tbl_name

    if not referenced_tables:
        raise SQLValidationError(
            "NO_ALLOWED_TABLES",
            "Query must reference at least one approved table.",
        )

    # Validate qualified columns against known schema columns
    known_columns_by_table: dict[str, set[str]] = {
        t.lower(): {c["name"].lower() for c in cols}
        for t, cols in schema_metadata.items()
    }
    all_referenced_columns: set[str] = set()
    for t in referenced_tables:
        all_referenced_columns.update(known_columns_by_table.get(t, set()))

    # Collect SELECT output aliases so ORDER BY / GROUP BY aliases are permitted
    select_aliases: set[str] = set()
    for alias_node in ast.find_all(exp.Alias):
        if alias_node.alias:
            select_aliases.add(alias_node.alias.lower())

    for col in ast.find_all(exp.Column):
        col_name = (col.name or "").lower()
        if not col_name or col_name == "*":
            continue
        col_tbl = (col.table or "").lower()
        if col_tbl:
            resolved = alias_to_table.get(col_tbl)
            if resolved and resolved in known_columns_by_table:
                if col_name not in known_columns_by_table[resolved]:
                    raise SQLValidationError(
                        "UNKNOWN_COLUMN",
                        f"Column '{col.name}' does not exist on table '{resolved}'.",
                    )
        else:
            # Allow SELECT aliases, CTE columns, or columns present on referenced tables
            if (
                col_name not in all_referenced_columns
                and col_name not in select_aliases
                and not cte_names
            ):
                raise SQLValidationError(
                    "UNKNOWN_COLUMN",
                    f"Column '{col.name}' was not found in the referenced allow-listed tables.",
                )

    # Enforce row limit on root query
    existing_limit = ast.args.get("limit")
    if existing_limit is None:
        ast = ast.limit(max_rows)
    elif isinstance(existing_limit, exp.Limit) and isinstance(existing_limit.expression, exp.Literal):
        try:
            requested = int(existing_limit.expression.this)
            if requested > max_rows or requested <= 0:
                ast = ast.limit(max_rows)
        except ValueError:
            ast = ast.limit(max_rows)

    normalized_sql = ast.sql(dialect=dialect)
    return ValidatedSQL(sql=normalized_sql, referenced_tables=referenced_tables)
