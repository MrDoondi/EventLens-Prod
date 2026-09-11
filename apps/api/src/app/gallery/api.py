from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.dependencies import get_current_account
from app.db.session import get_db
from app.gallery.schemas import FaceReindexOut, GalleryCreate, GalleryOut, GalleryUpdate
from app.gallery.service import GalleryService

router = APIRouter(tags=["galleries"])


@router.get("/events/{event_id}/galleries", response_model=list[GalleryOut])
def list_galleries(
    event_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> list[GalleryOut]:
    return GalleryService(db).list_for_event(account, event_id)


@router.post(
    "/events/{event_id}/galleries",
    response_model=GalleryOut,
    status_code=status.HTTP_201_CREATED,
)
def create_gallery(
    event_id: UUID,
    body: GalleryCreate,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GalleryOut:
    return GalleryService(db).create(account, event_id, body)


@router.get("/galleries/{gallery_id}", response_model=GalleryOut)
def get_gallery(
    gallery_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GalleryOut:
    return GalleryService(db).get(account, gallery_id)


@router.patch("/galleries/{gallery_id}", response_model=GalleryOut)
def update_gallery(
    gallery_id: UUID,
    body: GalleryUpdate,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GalleryOut:
    return GalleryService(db).update(account, gallery_id, body)


@router.post(
    "/galleries/{gallery_id}/faces/reindex",
    response_model=FaceReindexOut,
)
def reindex_gallery_faces(
    gallery_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> FaceReindexOut:
    return GalleryService(db).reindex_faces(account, gallery_id)


@router.delete("/galleries/{gallery_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_gallery(
    gallery_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> None:
    GalleryService(db).delete(account, gallery_id)
