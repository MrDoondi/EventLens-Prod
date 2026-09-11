from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import SubscriptionPlan


class OrganizationOut(BaseModel):
    id: UUID
    name: str
    slug: str
    subscription_plan: SubscriptionPlan
    is_active: bool
    logo_url: str | None = None
    photos_used: int = Field(default=0, ge=0)
    photos_limit: int = Field(default=0, ge=0)
    storage_bytes_used: int = Field(default=0, ge=0)
    storage_bytes_limit: int = Field(default=0, ge=0)

    model_config = {"from_attributes": True}
