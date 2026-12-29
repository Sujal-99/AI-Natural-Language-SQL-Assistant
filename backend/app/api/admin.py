import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_app_db
from app.core.security import require_roles
from app.models.app_models import AllowedObject, AuditLog, DataSource, Role, User
from app.schemas.common import (
    AdminUserUpdateRequest,
    AllowedObjectUpdateRequest,
    DataSourceCreateRequest,
    ok,
)


router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/data-sources")
def admin_list_data_sources(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    sources = db.query(DataSource).options(joinedload(DataSource.allowed_objects)).order_by(DataSource.id).all()
    items = [
        {
            "id": ds.id,
            "name": ds.name,
            "description": ds.description,
            "db_type": ds.db_type,
            "host_ref": ds.host_ref,
            "database_name": ds.database_name,
            "is_active": ds.is_active,
            "created_at": ds.created_at.isoformat(),
            "allowed_objects": [
                {
                    "id": obj.id,
                    "data_source_id": obj.data_source_id,
                    "schema_name": obj.schema_name,
                    "table_name": obj.table_name,
                    "description": obj.description,
                    "is_allowed": obj.is_allowed,
                }
                for obj in ds.allowed_objects
            ],
        }
        for ds in sources
    ]
    return ok({"items": items})


@router.post("/data-sources")
def admin_upsert_data_source(
    payload: DataSourceCreateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    if payload.id:
        ds = db.query(DataSource).filter(DataSource.id == payload.id).first()
        if not ds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "DATA_SOURCE_NOT_FOUND", "message": "Data source not found."},
            )
        ds.name = payload.name
        ds.description = payload.description
        ds.db_type = payload.db_type
        ds.host_ref = payload.host_ref
        ds.database_name = payload.database_name
        ds.is_active = payload.is_active
        action = "DATA_SOURCE_UPDATED"
    else:
        ds = DataSource(
            name=payload.name,
            description=payload.description,
            db_type=payload.db_type,
            host_ref=payload.host_ref,
            database_name=payload.database_name,
            is_active=payload.is_active,
            created_by=admin_user.id,
        )
        db.add(ds)
        db.flush()
        action = "DATA_SOURCE_CREATED"

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            action=action,
            resource_type="data_source",
            resource_id=str(ds.id),
            metadata_json=json.dumps({"name": ds.name, "db_type": ds.db_type, "is_active": ds.is_active}),
        )
    )
    db.commit()
    db.refresh(ds)
    return ok({
        "id": ds.id,
        "name": ds.name,
        "description": ds.description,
        "db_type": ds.db_type,
        "host_ref": ds.host_ref,
        "database_name": ds.database_name,
        "is_active": ds.is_active,
    })


@router.get("/allowed-objects")
def admin_list_allowed_objects(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    objs = db.query(AllowedObject).order_by(AllowedObject.data_source_id, AllowedObject.table_name).all()
    return ok({
        "items": [
            {
                "id": o.id,
                "data_source_id": o.data_source_id,
                "schema_name": o.schema_name,
                "table_name": o.table_name,
                "description": o.description,
                "is_allowed": o.is_allowed,
            }
            for o in objs
        ]
    })


@router.put("/allowed-objects/{object_id}")
def admin_update_allowed_object(
    object_id: int,
    payload: AllowedObjectUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    obj = db.query(AllowedObject).filter(AllowedObject.id == object_id).first()
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ALLOWED_OBJECT_NOT_FOUND", "message": "Allow-list object not found."},
        )
    obj.is_allowed = payload.is_allowed
    if payload.description is not None:
        obj.description = payload.description

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            action="ALLOW_LIST_UPDATED",
            resource_type="allowed_object",
            resource_id=str(obj.id),
            metadata_json=json.dumps({"table_name": obj.table_name, "is_allowed": obj.is_allowed}),
        )
    )
    db.commit()
    db.refresh(obj)
    return ok({
        "id": obj.id,
        "data_source_id": obj.data_source_id,
        "schema_name": obj.schema_name,
        "table_name": obj.table_name,
        "description": obj.description,
        "is_allowed": obj.is_allowed,
    })


@router.get("/users")
def admin_list_users(
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    users = db.query(User).options(joinedload(User.role)).order_by(User.id).all()
    return ok({
        "items": [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "role": u.role.name if u.role else "business_user",
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    })


@router.put("/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "User not found."},
        )

    changes: dict = {}
    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role).first()
        if not role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_ROLE", "message": "Specified role does not exist."},
            )
        user.role_id = role.id
        user.role = role
        changes["role"] = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
        changes["is_active"] = payload.is_active

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            action="USER_UPDATED",
            resource_type="user",
            resource_id=str(user.id),
            metadata_json=json.dumps(changes),
        )
    )
    db.commit()
    db.refresh(user)
    return ok({
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role.name if user.role else "business_user",
        "is_active": user.is_active,
    })


@router.get("/audit-logs")
def admin_list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_app_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    users_by_id = {u.id: u.email for u in db.query(User).all()}
    return ok({
        "items": [
            {
                "id": log.id,
                "actor_user_id": log.actor_user_id,
                "actor_email": users_by_id.get(log.actor_user_id, "system"),
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "metadata": json.loads(log.metadata_json or "{}"),
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
    })
