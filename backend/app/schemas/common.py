from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field


class ErrorDetail(BaseModel):
    code: str
    message: str


class ApiResponse(BaseModel):
    status: Literal["success", "error"] = "success"
    data: Any = None
    error: ErrorDetail | None = None


def ok(data: Any) -> dict[str, Any]:
    return {"status": "success", "data": data, "error": None}


def err(code: str, message: str) -> dict[str, Any]:
    return {"status": "error", "data": None, "error": {"code": code, "message": message}}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserProfile(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AnalyticsQueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    data_source_id: int = 1


class FeedbackRequest(BaseModel):
    query_id: int
    rating: Literal["helpful", "incorrect"]
    comment: str = Field(default="", max_length=1000)


class DataSourceCreateRequest(BaseModel):
    id: int | None = None
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)
    db_type: Literal["sqlite", "postgresql"] = "sqlite"
    host_ref: str = Field(default="env:ANALYTICS_DATABASE_URL", max_length=255)
    database_name: str = Field(min_length=1, max_length=120)
    is_active: bool = True


class AllowedObjectUpdateRequest(BaseModel):
    is_allowed: bool
    description: str | None = None


class AdminUserUpdateRequest(BaseModel):
    role: Literal["business_user", "analyst", "admin"] | None = None
    is_active: bool | None = None
