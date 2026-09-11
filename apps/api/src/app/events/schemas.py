from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import EventStatus, EventType


class EventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    slug: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    event_type: EventType = EventType.OTHER
    venue: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    timezone: str = "UTC"
    start_date: datetime
    end_date: datetime
    is_public: bool = False


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    event_type: EventType | None = None
    venue: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    timezone: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: EventStatus | None = None
    is_public: bool | None = None


class EventOut(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    slug: str
    description: str | None
    event_type: EventType
    venue: str | None
    city: str | None
    state: str | None
    country: str | None
    timezone: str
    start_date: datetime
    end_date: datetime
    cover_image: str | None
    status: EventStatus
    is_public: bool
    created_at: datetime

    model_config = {"from_attributes": True}
