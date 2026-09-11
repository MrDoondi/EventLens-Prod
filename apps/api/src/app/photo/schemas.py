from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import PhotoStatus


class PhotoOut(BaseModel):
    id: UUID
    gallery_id: UUID
    uploaded_by: UUID | None
    filename: str
    original_filename: str
    mime_type: str
    file_size: int
    width: int | None
    height: int | None
    status: PhotoStatus
    created_at: datetime
    face_count: int | None = None
    faces_indexed_at: datetime | None = None
    url: str | None = None
    thumbnail_url: str | None = None

    model_config = {"from_attributes": True}


class PhotoUploadResult(BaseModel):
    photo: PhotoOut
    message: str = Field(default="Upload accepted")
