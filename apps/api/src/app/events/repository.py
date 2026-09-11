from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events.models import Event


class EventRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_org(self, organization_id: UUID) -> list[Event]:
        return list(
            self._db.scalars(
                select(Event)
                .where(Event.organization_id == organization_id)
                .order_by(Event.created_at.desc())
            )
        )

    def get_for_org(self, event_id: UUID, organization_id: UUID) -> Event | None:
        return self._db.scalar(
            select(Event).where(
                Event.id == event_id,
                Event.organization_id == organization_id,
            )
        )

    def get_by_org_slug(self, organization_id: UUID, slug: str) -> Event | None:
        return self._db.scalar(
            select(Event).where(
                Event.organization_id == organization_id,
                Event.slug == slug,
            )
        )

    def add(self, event: Event) -> Event:
        self._db.add(event)
        self._db.flush()
        return event

    def delete(self, event: Event) -> None:
        self._db.delete(event)
        self._db.flush()
