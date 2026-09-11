from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.account.models import Account
from app.common.slug import slugify
from app.core.audit import audit_log
from app.core.enums import EventStatus
from app.core.exceptions import ConflictError, EventLensError, NotFoundError
from app.events.models import Event
from app.events.repository import EventRepository
from app.events.schemas import EventCreate, EventOut, EventUpdate
from app.events.status import (
    apply_explicit_status,
    initial_status,
    sync_status_with_public,
    unpublish_galleries,
)
from app.gallery.repository import GalleryRepository
from app.photo.cleanup import purge_photo_assets
from app.photo.repository import PhotoRepository


class EventService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = EventRepository(db)

    def list(self, account: Account) -> list[EventOut]:
        return [EventOut.model_validate(e) for e in self._repo.list_for_org(account.organization_id)]

    def get(self, account: Account, event_id: UUID) -> EventOut:
        event = self._require(account, event_id)
        return EventOut.model_validate(event)

    def create(self, account: Account, data: EventCreate) -> EventOut:
        if data.end_date < data.start_date:
            raise EventLensError("end_date must be on or after start_date", code="invalid_dates")
        slug = slugify(data.slug or data.title)
        if self._repo.get_by_org_slug(account.organization_id, slug):
            raise ConflictError("Event slug already exists in this organization")
        event = Event(
            organization_id=account.organization_id,
            title=data.title.strip(),
            slug=slug,
            description=data.description,
            event_type=data.event_type,
            venue=data.venue,
            city=data.city,
            state=data.state,
            country=data.country,
            timezone=data.timezone,
            start_date=data.start_date,
            end_date=data.end_date,
            status=initial_status(is_public=data.is_public),
            is_public=data.is_public,
        )
        self._repo.add(event)
        self._db.commit()
        self._db.refresh(event)
        audit_log(
            "event.created",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="event",
            resource_id=event.id,
        )
        return EventOut.model_validate(event)

    def update(self, account: Account, event_id: UUID, data: EventUpdate) -> EventOut:
        event = self._require(account, event_id)
        payload = data.model_dump(exclude_unset=True)
        requested_status = payload.pop("status", None)
        for key, value in payload.items():
            setattr(event, key, value)
        if event.end_date < event.start_date:
            raise EventLensError("end_date must be on or after start_date", code="invalid_dates")

        if requested_status is not None:
            apply_explicit_status(event, requested_status)
            if event.status == EventStatus.ARCHIVED:
                galleries = GalleryRepository(self._db).list_for_event(event.id)
                unpublish_galleries(galleries)
        elif "is_public" in payload:
            sync_status_with_public(event)

        self._db.commit()
        self._db.refresh(event)
        audit_log(
            "event.updated",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="event",
            resource_id=event.id,
            metadata={"status": event.status.value, "is_public": event.is_public},
        )
        return EventOut.model_validate(event)

    def delete(self, account: Account, event_id: UUID) -> None:
        event = self._require(account, event_id)
        galleries = GalleryRepository(self._db).list_for_event(event.id)
        photos = []
        for gallery in galleries:
            photos.extend(PhotoRepository(self._db).list_for_gallery(gallery.id))
        purge_photo_assets(photos)
        self._repo.delete(event)
        self._db.commit()
        audit_log(
            "event.deleted",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="event",
            resource_id=event_id,
        )

    def _require(self, account: Account, event_id: UUID) -> Event:
        event = self._repo.get_for_org(event_id, account.organization_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event
