from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.gallery.models import Gallery


class GalleryGuest(BaseModel):
    """Verified guest phone for a gallery (OTP unlock + notify opt-in)."""

    __tablename__ = "gallery_guests"
    __table_args__ = (
        UniqueConstraint("gallery_id", "phone_e164", name="uq_gallery_guest_phone"),
    )

    gallery_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("galleries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    phone_e164: Mapped[str] = mapped_column(String(20), nullable=False)
    notify_opt_in: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    gallery: Mapped[Gallery] = relationship("Gallery", back_populates="guests")
