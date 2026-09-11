from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.dependencies import get_current_account, rate_limit
from app.db.session import get_db
from app.photo.schemas import PhotoOut
from app.photo.service import PhotoService

router = APIRouter(tags=["photos"])

upload_limit = rate_limit(scope="photo_upload", limit=60, window_seconds=60)


@router.get("/galleries/{gallery_id}/photos", response_model=list[PhotoOut])
def list_photos(
    gallery_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> list[PhotoOut]:
    return PhotoService(db).list_for_gallery(account, gallery_id)


@router.post(
    "/galleries/{gallery_id}/photos",
    response_model=PhotoOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(upload_limit)],
)
async def upload_photo(
    gallery_id: UUID,
    file: UploadFile = File(...),
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> PhotoOut:
    return await PhotoService(db).upload(account, gallery_id, file)


@router.get("/photos/{photo_id}", response_model=PhotoOut)
def get_photo(
    photo_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> PhotoOut:
    return PhotoService(db).get(account, photo_id)


@router.delete("/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_photo(
    photo_id: UUID,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> None:
    PhotoService(db).delete(account, photo_id)
