"""Pydantic schemas for request/response validation."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Auth Schemas ──────────────────────────────────────────────────────────────

class UserSignup(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    mfa_code: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class MFASetupResponse(BaseModel):
    secret: str
    qr_uri: str
    backup_codes: list[str]


class MFAEnableRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    id: UUID
    email: str
    username: str
    full_name: str | None
    role: str
    is_active: bool
    is_verified: bool
    mfa_enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    username: str | None = Field(default=None, min_length=3, max_length=100)


class RoleUpdate(BaseModel):
    role: str = Field(pattern=r"^(user|moderator|admin)$")


class AdminUserList(BaseModel):
    users: list[UserResponse]
    total: int


# ── Note Schemas ──────────────────────────────────────────────────────────────

class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(default="", max_length=10000)
    is_private: bool = True


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, max_length=10000)
    is_private: bool | None = None


class NoteResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    content: str
    is_private: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── File Schemas ──────────────────────────────────────────────────────────────

class FileResponse(BaseModel):
    id: UUID
    user_id: UUID
    filename: str
    original_filename: str
    mime_type: str
    size_bytes: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Audit Log Schemas ─────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: UUID
    user_id: UUID | None
    event_type: str
    event_category: str
    severity: str
    ip_address: str | None
    resource_type: str | None
    resource_id: str | None
    details: dict
    mode: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SecurityDashboardStats(BaseModel):
    total_events: int
    auth_failures_24h: int
    api_errors_24h: int
    security_alerts_24h: int
    events_by_severity: dict[str, int]
    recent_events: list[AuditLogResponse]


# ── RAG Schemas ───────────────────────────────────────────────────────────────

class RAGUploadResponse(BaseModel):
    document_id: UUID
    filename: str
    chunk_count: int
    message: str


class RAGQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    collection_name: str | None = None


class RAGQueryResponse(BaseModel):
    answer: str
    sources: list[str]
    mode: str


# ── Agent Schemas ─────────────────────────────────────────────────────────────

class AgentTaskRequest(BaseModel):
    task: str = Field(min_length=1, max_length=5000)
    context: str | None = Field(default=None, max_length=10000)


class AgentTaskResponse(BaseModel):
    task_id: UUID
    status: str
    result: dict | None = None
    steps: list[dict] | None = None


# ── Generic ───────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str
    detail: str | None = None

class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
    code: str | None = None
