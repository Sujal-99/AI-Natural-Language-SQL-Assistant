import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_app_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.app_models import AuditLog, Role, User
from app.schemas.common import LoginRequest, RegisterRequest, ok


router = APIRouter(tags=["Authentication"])


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role.name if user.role else "business_user",
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
    }


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_app_db)):
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == payload.email.lower())
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_DISABLED", "message": "Your account has been disabled by an administrator."},
        )

    role_name = user.role.name if user.role else "business_user"
    token = create_access_token(user.id, role_name, user.email)
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="USER_LOGIN",
            resource_type="user",
            resource_id=str(user.id),
            metadata_json=json.dumps({"role": role_name}),
        )
    )
    db.commit()
    return ok({"access_token": token, "token_type": "bearer", "user": _serialize_user(user)})


@router.post("/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_app_db)):
    email_lower = payload.email.lower()
    if db.query(User).filter(User.email == email_lower).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_EXISTS", "message": "An account with this email already exists."},
        )

    role = db.query(Role).filter(Role.name == "business_user").first()
    if not role:
        role = Role(name="business_user", description="Standard business user")
        db.add(role)
        db.flush()

    user = User(
        name=payload.name.strip(),
        email=email_lower,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="USER_REGISTERED",
            resource_type="user",
            resource_id=str(user.id),
            metadata_json=json.dumps({"role": "business_user"}),
        )
    )
    db.commit()
    db.refresh(user)
    user.role = role

    token = create_access_token(user.id, role.name, user.email)
    return ok({"access_token": token, "token_type": "bearer", "user": _serialize_user(user)})


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return ok(_serialize_user(current_user))
