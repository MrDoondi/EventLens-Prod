from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.core.enums import AccountRole
from app.organization.schemas import OrganizationOut


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=150)
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class AccountOut(BaseModel):
    id: UUID
    organization_id: UUID
    full_name: str
    email: EmailStr
    role: AccountRole
    is_active: bool
    is_verified: bool
    last_login: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    account: AccountOut
    organization: OrganizationOut


class MeResponse(BaseModel):
    account: AccountOut
    organization: OrganizationOut


class GoogleAuthStartRequest(BaseModel):
    return_to: str = "/dashboard"


class GoogleAuthStartResponse(BaseModel):
    authorize_url: str
    configured: bool = True


class GoogleAuthStatusResponse(BaseModel):
    configured: bool


class GoogleAuthCallbackRequest(BaseModel):
    code: str = Field(min_length=1)
    state: str = Field(min_length=1)


class GoogleAuthNeedsStudioResponse(BaseModel):
    status: str = "needs_studio"
    pending_token: str
    email: EmailStr
    full_name: str
    return_to: str = "/dashboard"


class GoogleAuthCompleteRequest(BaseModel):
    pending_token: str = Field(min_length=20)
    organization_name: str = Field(min_length=2, max_length=150)
