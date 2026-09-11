from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.photo.schemas import PhotoOut


class FaceMatchOut(BaseModel):
    photo_id: UUID
    score: float
    face_index: int | None = None


class FindMeResponse(BaseModel):
    photos: list[PhotoOut]
    matches: list[FaceMatchOut] = Field(default_factory=list)


class GuestOtpRequestIn(BaseModel):
    phone: str = Field(min_length=8, max_length=32)
    notify_opt_in: bool = True


class GuestOtpRequestOut(BaseModel):
    phone_e164: str
    expires_in_seconds: int
    message: str = "If this gallery is available, a code was sent."


class GuestOtpVerifyIn(BaseModel):
    phone: str = Field(min_length=8, max_length=32)
    code: str = Field(min_length=4, max_length=8)


class GuestOtpVerifyOut(BaseModel):
    guest_session_token: str
    phone_e164: str
    expires_in_seconds: int


class GuestZipDownloadIn(BaseModel):
    # Cap aligns with FACE_MATCH_LIMIT (default 50) so a full find-me set can download.
    photo_ids: list[UUID] = Field(min_length=1, max_length=50)
