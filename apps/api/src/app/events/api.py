from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.dependencies import get_current_account
from app.db.session import get_db
from app.events.schemas import EventCreate, EventOut, EventUpdate
from app.events.service import EventService

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_events(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> list[EventOut]:
    return EventService(db).list(account)


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreate,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> EventOut:
    return EventService(db).create(account, body)


@router.get("/{event_id}", response_model=EventOut)
def get_event(
    event_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> EventOut:
    return EventService(db).get(account, event_id)


@router.patch("/{event_id}", response_model=EventOut)
def update_event(
    event_id: UUID,
    body: EventUpdate,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> EventOut:
    return EventService(db).update(account, event_id, body)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> None:
    EventService(db).delete(account, event_id)
