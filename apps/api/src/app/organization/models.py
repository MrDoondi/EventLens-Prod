from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import SubscriptionPlan
from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.account.models import Account
    from app.events.models import Event


class Organization(BaseModel):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    subscription_plan: Mapped[SubscriptionPlan] = mapped_column(
        Enum(
            SubscriptionPlan,
            values_callable=lambda e: [i.value for i in e],
            name="subscription_plan",
        ),
        default=SubscriptionPlan.FREE,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    google_refresh_token_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    google_account_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    google_connected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    accounts: Mapped[list[Account]] = relationship(
        "Account",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    events: Mapped[list[Event]] = relationship(
        "Event",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
