from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class GalleryCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    slug: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    sort_order: int = 0
    is_public: bool = False
    require_guest_otp: bool = False
    watermark_enabled: bool = True
    guest_expires_at: datetime | None = None


class GalleryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    sort_order: int | None = None
    is_public: bool | None = None
    require_guest_otp: bool | None = None
    watermark_enabled: bool | None = None
    # Explicit null clears expiry (exclude_unset keeps "omit" vs "clear" distinct).
    guest_expires_at: datetime | None = None


class GalleryOut(BaseModel):
    id: UUID
    event_id: UUID
    title: str
    slug: str
    description: str | None
    cover_image: str | None
    sort_order: int
    is_public: bool
    require_guest_otp: bool = False
    watermark_enabled: bool = True
    guest_expires_at: datetime | None = None
    event_is_public: bool = False
    guest_access_ready: bool = False
    guest_unlocked: bool = False
    organization_name: str | None = None
    organization_logo_url: str | None = None
    photos_ready: int = 0
    photos_indexed: int = 0
    faces_total: int = 0

    model_config = {"from_attributes": True}


class FaceReindexOut(BaseModel):
    gallery_id: UUID
    queued: int
    face_provider: str
    photos_ready: int = 0
    photos_indexed: int = 0
    faces_total: int = 0
