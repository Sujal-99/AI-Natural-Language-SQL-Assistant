import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_app_db
from app.core.security import get_current_user
from app.models.app_models import AuditLog, DataSource, QueryFeedback, QueryHistory, User
from app.schemas.common import AnalyticsQueryRequest, FeedbackRequest, ok
from app.services.ai.llm_adapter import llm_service
from app.services.query_execution.executor import (
    execute_readonly_query,
    infer_chart_metadata,
    summarize_results,
)
from app.services.schema.schema_service import get_allowed_table_names, get_live_schema_metadata
from app.services.sql_validation.validator import SQLValidationError, validate_and_normalize_sql


router = APIRouter(tags=["Analytics"])


@router.get("/data-sources")
def list_data_sources(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    sources = db.query(DataSource).filter(DataSource.is_active.is_(True)).order_by(DataSource.id).all()
    items = [
        {
            "id": ds.id,
            "name": ds.name,
            "description": ds.description,
            "db_type": ds.db_type,
            "database_name": ds.database_name,
            "allowed_table_count": len(get_allowed_table_names(db, ds.id)),
        }
        for ds in sources
    ]
    return ok({"items": items})


@router.get("/data-sources/{data_source_id}/schema")
def get_data_source_schema(
    data_source_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    ds = db.query(DataSource).filter(DataSource.id == data_source_id, DataSource.is_active.is_(True)).first()
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATA_SOURCE_NOT_FOUND", "message": "Data source not found or inactive."},
        )
    schema_map = get_live_schema_metadata(db, ds, only_allowed=True)
    return ok({"data_source_id": ds.id, "tables": schema_map})


@router.get("/analytics/summary")
def get_dashboard_summary(
    data_source_id: int = Query(default=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    ds = db.query(DataSource).filter(DataSource.id == data_source_id, DataSource.is_active.is_(True)).first()
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATA_SOURCE_NOT_FOUND", "message": "Data source not found or inactive."},
        )

    allowed_tables = get_allowed_table_names(db, ds.id)
    schema_metadata = get_live_schema_metadata(db, ds, only_allowed=True)
    dialect = "postgres" if ds.db_type == "postgresql" else "sqlite"

    total_revenue = 0.0
    total_units_sold = 0
    total_products = 0
    top_product_name = "—"
    top_product_revenue = 0.0

    if {"sales", "products"}.issubset(allowed_tables):
        totals_sql = validate_and_normalize_sql(
            "SELECT ROUND(COALESCE(SUM(s.amount), 0), 2) AS total_revenue, "
            "COALESCE(SUM(s.quantity), 0) AS total_units_sold "
            "FROM sales AS s LIMIT 1",
            allowed_tables=allowed_tables,
            schema_metadata=schema_metadata,
            max_rows=1,
            dialect=dialect,
        )
        totals_res = execute_readonly_query(totals_sql.sql)
        if totals_res.rows:
            total_revenue = float(totals_res.rows[0].get("total_revenue") or 0)
            total_units_sold = int(totals_res.rows[0].get("total_units_sold") or 0)

        products_sql = validate_and_normalize_sql(
            "SELECT COUNT(p.id) AS total_products FROM products AS p LIMIT 1",
            allowed_tables=allowed_tables,
            schema_metadata=schema_metadata,
            max_rows=1,
            dialect=dialect,
        )
        products_res = execute_readonly_query(products_sql.sql)
        if products_res.rows:
            total_products = int(products_res.rows[0].get("total_products") or 0)

        top_sql = validate_and_normalize_sql(
            "SELECT p.product_name, ROUND(SUM(s.amount), 2) AS total_revenue "
            "FROM sales AS s JOIN products AS p ON p.id = s.product_id "
            "GROUP BY p.product_name ORDER BY total_revenue DESC LIMIT 1",
            allowed_tables=allowed_tables,
            schema_metadata=schema_metadata,
            max_rows=1,
            dialect=dialect,
        )
        top_res = execute_readonly_query(top_sql.sql)
        if top_res.rows:
            top_product_name = str(top_res.rows[0].get("product_name") or "—")
            top_product_revenue = float(top_res.rows[0].get("total_revenue") or 0)

    return ok({
        "data_source_id": ds.id,
        "total_revenue": total_revenue,
        "total_products": total_products,
        "total_units_sold": total_units_sold,
        "top_product_name": top_product_name,
        "top_product_revenue": top_product_revenue,
    })


@router.post("/analytics/query")
def run_analytics_query(
    payload: AnalyticsQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    ds = db.query(DataSource).filter(DataSource.id == payload.data_source_id, DataSource.is_active.is_(True)).first()
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATA_SOURCE_NOT_FOUND", "message": "Selected data source is unavailable."},
        )

    allowed_tables = get_allowed_table_names(db, ds.id)
    schema_metadata = get_live_schema_metadata(db, ds, only_allowed=True)
    dialect = "postgres" if ds.db_type == "postgresql" else "sqlite"

    # 1. Generate candidate SQL via AI adapter (never sending table rows)
    try:
        ai_res = llm_service.generate_sql(payload.question, schema_metadata, dialect=dialect)
    except Exception:
        history = QueryHistory(
            user_id=current_user.id,
            data_source_id=ds.id,
            question=payload.question,
            status="AI_ERROR",
            error_message="The AI service is temporarily unavailable. Please retry shortly.",
        )
        db.add(history)
        db.flush()
        db.add(
            AuditLog(
                actor_user_id=current_user.id,
                action="QUERY_AI_FAILED",
                resource_type="query_history",
                resource_id=str(history.id),
                metadata_json=json.dumps({"data_source_id": ds.id}),
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "AI_PROVIDER_UNAVAILABLE", "message": "AI provider is temporarily unavailable. Please retry."},
        )

    # 2. Clarification requested instead of guessing
    if ai_res.clarification_needed:
        history = QueryHistory(
            user_id=current_user.id,
            data_source_id=ds.id,
            question=payload.question,
            interpretation=ai_res.interpretation,
            answer_summary=ai_res.clarification_needed,
            status="CLARIFICATION_NEEDED",
        )
        db.add(history)
        db.flush()
        db.add(
            AuditLog(
                actor_user_id=current_user.id,
                action="QUERY_CLARIFICATION_NEEDED",
                resource_type="query_history",
                resource_id=str(history.id),
                metadata_json=json.dumps({"provider": ai_res.provider}),
            )
        )
        db.commit()
        return ok({
            "query_id": history.id,
            "status": "CLARIFICATION_NEEDED",
            "question": payload.question,
            "interpretation": ai_res.interpretation,
            "clarification_needed": ai_res.clarification_needed,
            "assumptions": ai_res.assumptions,
            "sql": "",
            "answer": ai_res.clarification_needed,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "duration_ms": 0,
            "chart": {"recommended": "table", "available": ["table"], "x_key": "", "y_key": ""},
        })

    # 3. Validate candidate SQL via SQLGlot parser & allow-list policy
    try:
        validated = validate_and_normalize_sql(
            raw_sql=ai_res.sql,
            allowed_tables=allowed_tables,
            schema_metadata=schema_metadata,
            max_rows=settings.MAX_QUERY_ROWS,
            dialect=dialect,
        )
    except SQLValidationError as val_err:
        history = QueryHistory(
            user_id=current_user.id,
            data_source_id=ds.id,
            question=payload.question,
            interpretation=ai_res.interpretation,
            generated_sql=ai_res.sql,
            status="VALIDATION_FAILED",
            error_message=val_err.message,
        )
        db.add(history)
        db.flush()
        db.add(
            AuditLog(
                actor_user_id=current_user.id,
                action="SQL_VALIDATION_BLOCKED",
                resource_type="query_history",
                resource_id=str(history.id),
                metadata_json=json.dumps({"code": val_err.code, "data_source_id": ds.id}),
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": val_err.code, "message": val_err.message},
        )

    # 4. Execute validated SQL on read-only analytics engine
    try:
        exec_res = execute_readonly_query(validated.sql)
    except Exception:
        history = QueryHistory(
            user_id=current_user.id,
            data_source_id=ds.id,
            question=payload.question,
            interpretation=ai_res.interpretation,
            generated_sql=validated.sql,
            status="EXECUTION_ERROR",
            error_message="Query execution failed or timed out. Try narrowing your question.",
        )
        db.add(history)
        db.flush()
        db.add(
            AuditLog(
                actor_user_id=current_user.id,
                action="QUERY_EXECUTION_ERROR",
                resource_type="query_history",
                resource_id=str(history.id),
                metadata_json=json.dumps({"data_source_id": ds.id}),
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "QUERY_EXECUTION_FAILED", "message": "Unable to execute query safely. Please refine your question."},
        )

    answer_text = summarize_results(payload.question, ai_res.interpretation, exec_res.columns, exec_res.rows)
    chart_meta = infer_chart_metadata(exec_res.columns, exec_res.rows, ai_res.chart_suggestion)

    preview_payload = {
        "columns": exec_res.columns,
        "rows": exec_res.rows[:50],
        "assumptions": ai_res.assumptions,
    }
    history = QueryHistory(
        user_id=current_user.id,
        data_source_id=ds.id,
        question=payload.question,
        interpretation=ai_res.interpretation,
        generated_sql=validated.sql,
        answer_summary=answer_text,
        status="SUCCESS",
        duration_ms=exec_res.duration_ms,
        row_count=exec_res.row_count,
        result_preview_json=json.dumps(preview_payload),
        chart_meta_json=json.dumps(chart_meta),
    )
    db.add(history)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action="QUERY_EXECUTED",
            resource_type="query_history",
            resource_id=str(history.id),
            metadata_json=json.dumps({
                "data_source_id": ds.id,
                "tables": validated.referenced_tables,
                "row_count": exec_res.row_count,
                "duration_ms": exec_res.duration_ms,
                "provider": ai_res.provider,
            }),
        )
    )
    db.commit()

    return ok({
        "query_id": history.id,
        "status": "SUCCESS",
        "question": payload.question,
        "interpretation": ai_res.interpretation,
        "assumptions": ai_res.assumptions,
        "clarification_needed": None,
        "sql": validated.sql,
        "answer": answer_text,
        "columns": exec_res.columns,
        "rows": exec_res.rows,
        "row_count": exec_res.row_count,
        "duration_ms": exec_res.duration_ms,
        "chart": chart_meta,
        "referenced_tables": validated.referenced_tables,
        "provider": ai_res.provider,
    })


@router.get("/analytics/history")
def list_history(
    scope: str = Query(default="mine"),
    status_filter: str = Query(default=""),
    search: str = Query(default=""),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    role_name = current_user.role.name if current_user.role else "business_user"
    query = db.query(QueryHistory).options(joinedload(QueryHistory.user), joinedload(QueryHistory.feedbacks))

    if scope == "team" and role_name in {"analyst", "admin"}:
        pass
    else:
        query = query.filter(QueryHistory.user_id == current_user.id)

    if status_filter:
        query = query.filter(QueryHistory.status == status_filter)
    if search:
        query = query.filter(QueryHistory.question.ilike(f"%{search.strip()}%"))

    records = query.order_by(QueryHistory.created_at.desc()).limit(limit).all()
    items = []
    for rec in records:
        items.append({
            "id": rec.id,
            "user_name": rec.user.name if rec.user else "",
            "user_email": rec.user.email if rec.user else "",
            "data_source_id": rec.data_source_id,
            "question": rec.question,
            "interpretation": rec.interpretation,
            "generated_sql": rec.generated_sql,
            "answer_summary": rec.answer_summary,
            "status": rec.status,
            "error_message": rec.error_message,
            "duration_ms": rec.duration_ms,
            "row_count": rec.row_count,
            "created_at": rec.created_at.isoformat(),
            "feedback_count": len(rec.feedbacks),
            "latest_feedback": rec.feedbacks[-1].rating if rec.feedbacks else None,
        })
    return ok({"items": items})


@router.get("/analytics/history/{query_id}")
def get_history_detail(
    query_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    rec = (
        db.query(QueryHistory)
        .options(joinedload(QueryHistory.user), joinedload(QueryHistory.feedbacks))
        .filter(QueryHistory.id == query_id)
        .first()
    )
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "HISTORY_NOT_FOUND", "message": "Query record not found."},
        )

    role_name = current_user.role.name if current_user.role else "business_user"
    if rec.user_id != current_user.id and role_name not in {"analyst", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You may only inspect your own query records."},
        )

    preview = json.loads(rec.result_preview_json or "{}")
    chart = json.loads(rec.chart_meta_json or "{}")
    return ok({
        "id": rec.id,
        "user_name": rec.user.name if rec.user else "",
        "data_source_id": rec.data_source_id,
        "question": rec.question,
        "interpretation": rec.interpretation,
        "generated_sql": rec.generated_sql,
        "answer_summary": rec.answer_summary,
        "status": rec.status,
        "error_message": rec.error_message,
        "duration_ms": rec.duration_ms,
        "row_count": rec.row_count,
        "columns": preview.get("columns", []),
        "rows": preview.get("rows", []),
        "assumptions": preview.get("assumptions", []),
        "chart": chart,
        "feedbacks": [
            {
                "id": fb.id,
                "rating": fb.rating,
                "comment": fb.comment,
                "created_at": fb.created_at.isoformat(),
            }
            for fb in rec.feedbacks
        ],
        "created_at": rec.created_at.isoformat(),
    })


@router.post("/analytics/feedback")
def submit_feedback(
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_app_db),
):
    rec = db.query(QueryHistory).filter(QueryHistory.id == payload.query_id).first()
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "QUERY_NOT_FOUND", "message": "Query record not found."},
        )

    role_name = current_user.role.name if current_user.role else "business_user"
    if rec.user_id != current_user.id and role_name not in {"analyst", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Cannot submit feedback for another user's query."},
        )

    fb = QueryFeedback(
        query_id=rec.id,
        user_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    db.add(fb)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action="FEEDBACK_SUBMITTED",
            resource_type="query_feedback",
            resource_id=str(fb.id),
            metadata_json=json.dumps({"query_id": rec.id, "rating": payload.rating}),
        )
    )
    db.commit()
    return ok({"id": fb.id, "query_id": rec.id, "rating": fb.rating, "comment": fb.comment})
