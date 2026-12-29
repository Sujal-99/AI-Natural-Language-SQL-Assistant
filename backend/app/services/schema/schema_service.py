from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.database import get_analytics_ro_engine
from app.models.app_models import AllowedObject, DataSource


def get_allowed_table_names(db: Session, data_source_id: int) -> set[str]:
    rows = (
        db.query(AllowedObject)
        .filter(
            AllowedObject.data_source_id == data_source_id,
            AllowedObject.is_allowed.is_(True),
        )
        .all()
    )
    return {r.table_name.lower() for r in rows}


def get_live_schema_metadata(
    db: Session, data_source: DataSource, only_allowed: bool = True
) -> dict[str, list[dict[str, str]]]:
    """Inspect live analytics DB tables and columns, strictly filtered by allow-list when requested."""
    allowed_tables = get_allowed_table_names(db, data_source.id) if only_allowed else None
    engine = get_analytics_ro_engine()
    inspector = inspect(engine)

    schema_map: dict[str, list[dict[str, str]]] = {}
    for table_name in inspector.get_table_names():
        t_lower = table_name.lower()
        if allowed_tables is not None and t_lower not in allowed_tables:
            continue
        cols = inspector.get_columns(table_name)
        schema_map[t_lower] = [
            {"name": c["name"], "type": str(c["type"])}
            for c in cols
        ]
    return schema_map


def format_schema_prompt(schema_map: dict[str, list[dict[str, str]]]) -> str:
    lines: list[str] = []
    for table_name, cols in sorted(schema_map.items()):
        col_str = ", ".join(f"{c['name']} ({c['type']})" for c in cols)
        lines.append(f"- {table_name}: {col_str}")
    return "\n".join(lines)
