import time
from dataclasses import dataclass
from typing import Any

from sqlalchemy import event, text

from app.core.config import settings
from app.core.database import get_analytics_ro_engine


@dataclass
class QueryExecutionResult:
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int
    duration_ms: int


def execute_readonly_query(sql: str) -> QueryExecutionResult:
    """
    Execute validated SELECT SQL on the analytics database with read-only connection,
    statement timeout, and strict row cap.
    """
    engine = get_analytics_ro_engine()
    is_sqlite = engine.url.drivername.startswith("sqlite")
    start_time = time.perf_counter()

    # Enforce SQLite query_only pragma & busy timeout on connect
    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_ro(dbapi_conn, _record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA query_only = ON;")
            cursor.execute(f"PRAGMA busy_timeout = {settings.QUERY_TIMEOUT_SECONDS * 1000};")
            cursor.close()

    with engine.connect() as conn:
        if not is_sqlite:
            conn.execute(text(f"SET LOCAL statement_timeout = {settings.QUERY_TIMEOUT_SECONDS * 1000}"))
            conn.execute(text("SET TRANSACTION READ ONLY"))

        result = conn.execute(text(sql))
        columns = list(result.keys())
        fetched = result.fetchmany(settings.MAX_QUERY_ROWS)

        rows: list[dict[str, Any]] = []
        for raw_row in fetched:
            row_dict = {}
            for idx, col in enumerate(columns):
                val = raw_row[idx]
                if isinstance(val, float):
                    val = round(val, 2)
                row_dict[col] = val
            rows.append(row_dict)

    duration_ms = int((time.perf_counter() - start_time) * 1000)
    return QueryExecutionResult(
        columns=columns,
        rows=rows,
        row_count=len(rows),
        duration_ms=duration_ms,
    )


def summarize_results(
    question: str,
    interpretation: str,
    columns: list[str],
    rows: list[dict[str, Any]],
) -> str:
    """
    Build a grounded natural-language summary strictly from returned query rows
    (never inventing values).
    """
    if not rows:
        return "No matching records were found for your question in the approved dataset."

    if len(rows) == 1 and len(columns) >= 2:
        pairs = ", ".join(f"{col.replace('_', ' ')}: {rows[0][col]}" for col in columns)
        return f"Result found — {pairs}."

    first = rows[0]
    label_col = columns[0]
    metric_col = columns[1] if len(columns) > 1 else columns[0]
    if len(columns) >= 2:
        return (
            f"Returned {len(rows)} rows. Leading {label_col.replace('_', ' ')} is "
            f"'{first[label_col]}' with {metric_col.replace('_', ' ')} = {first[metric_col]}."
        )
    return f"Returned {len(rows)} rows for: {interpretation or question}"


def infer_chart_metadata(
    columns: list[str],
    rows: list[dict[str, Any]],
    suggestion: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Ensure chart metadata strictly reflects real returned columns and never charts scalar-only rows as categories."""
    if not rows or len(columns) < 2:
        return {"recommended": "table", "available": ["table"], "x_key": "", "y_key": ""}

    # Respect explicit table-only scalar results (e.g., total revenue / transaction count)
    if suggestion and suggestion.get("type") == "table" and not suggestion.get("x_key"):
        return {"recommended": "table", "available": ["table"], "x_key": "", "y_key": ""}

    x_key = suggestion.get("x_key") if suggestion else ""
    y_key = suggestion.get("y_key") if suggestion else ""

    if x_key not in columns:
        non_numeric_cols = [
            c for c in columns
            if not isinstance(rows[0].get(c), (int, float))
        ]
        x_key = non_numeric_cols[0] if non_numeric_cols else ""

    if y_key not in columns:
        numeric_cols = [
            c for c in columns
            if c != x_key and isinstance(rows[0].get(c), (int, float))
        ]
        y_key = numeric_cols[0] if numeric_cols else ""

    if not x_key or not y_key or not isinstance(rows[0].get(y_key), (int, float)):
        return {"recommended": "table", "available": ["table"], "x_key": "", "y_key": ""}

    recommended = (suggestion or {}).get("type", "bar")
    if recommended not in {"bar", "line", "pie"}:
        recommended = "bar"

    return {
        "recommended": recommended,
        "available": ["bar", "line", "pie", "table"],
        "x_key": x_key,
        "y_key": y_key,
    }
