from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import AccountRole, SubscriptionPlan


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class AdminLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AdminOrganizationListItem(BaseModel):
    id: UUID
    name: str
    slug: str
    subscription_plan: SubscriptionPlan
    is_active: bool
    photos_used: int
    storage_bytes_used: int
    photos_limit: int
    storage_bytes_limit: int
    created_at: datetime
    owner_email: str | None = None


class AdminAccountItem(BaseModel):
    id: UUID
    full_name: str
    email: str
    role: AccountRole
    is_active: bool


class AdminOrganizationDetail(AdminOrganizationListItem):
    google_connected: bool
    google_account_email: str | None = None
    event_count: int
    gallery_count: int
    accounts: list[AdminAccountItem]


class AdminOrganizationPatch(BaseModel):
    subscription_plan: SubscriptionPlan | None = None
    is_active: bool | None = None


class AdminOrganizationDeleteRequest(BaseModel):
    confirm_name: str = Field(min_length=1, max_length=150)
