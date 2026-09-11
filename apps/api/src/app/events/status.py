from __future__ import annotations

from typing import NoReturn

from app.core.enums import EventStatus
from app.events.models import Event
from app.gallery.models import Gallery


def initial_status(*, is_public: bool) -> EventStatus:
    return EventStatus.ACTIVE if is_public else EventStatus.DRAFT


def sync_status_with_public(event: Event) -> None:
    """Keep status aligned with guest visibility.

    Rules:
    - public on → active (including restoring from archived/completed)
    - public off while active → draft
    - completed / archived stay until publish or an explicit status change
    """
    if event.is_public:
        event.status = EventStatus.ACTIVE
    elif event.status == EventStatus.ACTIVE:
        event.status = EventStatus.DRAFT


def apply_explicit_status(event: Event, status: EventStatus) -> None:
    """Apply a studio status change and related visibility side effects."""
    if status is EventStatus.ACTIVE:
        event.status = EventStatus.ACTIVE
        event.is_public = True
        return
    if status is EventStatus.DRAFT:
        event.status = EventStatus.DRAFT
        event.is_public = False
        return
    if status is EventStatus.COMPLETED:
        event.status = EventStatus.COMPLETED
        return
    if status is EventStatus.ARCHIVED:
        event.status = EventStatus.ARCHIVED
        event.is_public = False
        return
    _assert_never(status)


def unpublish_galleries(galleries: list[Gallery]) -> None:
    for gallery in galleries:
        gallery.is_public = False


def _assert_never(value: object) -> NoReturn:
    raise AssertionError(f"Unhandled event status: {value!r}")
