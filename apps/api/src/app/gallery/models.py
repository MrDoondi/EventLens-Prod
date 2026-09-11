from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.events.models import Event
    from app.gallery.guest_models import GalleryGuest
    from app.photo.models import Photo


class Gallery(BaseModel):
    __tablename__ = "galleries"
    __table_args__ = (
        UniqueConstraint("event_id", "slug", name="uq_gallery_event_slug"),
    )

    event_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_image: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    require_guest_otp: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    watermark_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    guest_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    event: Mapped[Event] = relationship("Event", back_populates="galleries")
    photos: Mapped[list[Photo]] = relationship(
        "Photo",
        back_populates="gallery",
        cascade="all, delete-orphan",
    )
    guests: Mapped[list[GalleryGuest]] = relationship(
        "GalleryGuest",
        back_populates="gallery",
        cascade="all, delete-orphan",
    )
