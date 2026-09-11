from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class GoogleStatusOut(BaseModel):
    configured: bool
    connected: bool
    email: str | None = None
    connected_at: datetime | None = None


class GoogleAuthorizeOut(BaseModel):
    authorize_url: str


class GoogleAuthorizeIn(BaseModel):
    return_to: str = "/dashboard"


class GoogleCallbackIn(BaseModel):
    code: str = Field(min_length=1)
    state: str = Field(min_length=1)


class GoogleCallbackOut(BaseModel):
    redirect_url: str
    email: str | None = None


class DriveFolderOut(BaseModel):
    id: str
    name: str
    path: str
    depth: int = 0


class GoogleDriveImportIn(BaseModel):
    folder_id: str = Field(min_length=1, max_length=128)
    folder_name: str | None = Field(default=None, max_length=255)


class GoogleDriveImportOut(BaseModel):
    gallery_id: UUID
    folder_id: str
    queued: bool
    message: str
