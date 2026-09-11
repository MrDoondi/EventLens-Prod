from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth.dependencies import rate_limit
from app.db.session import get_db
from app.events.schemas import EventOut
from app.gallery.schemas import GalleryOut
from app.photo.schemas import PhotoOut
from app.public.schemas import (
    FindMeResponse,
    GuestOtpRequestIn,
    GuestOtpRequestOut,
    GuestOtpVerifyIn,
    GuestOtpVerifyOut,
    GuestZipDownloadIn,
)
from app.public.service import GUEST_SESSION_HEADER, PublicService

router = APIRouter(prefix="/public", tags=["public"])

find_me_limit = rate_limit(scope="find_me", limit=10, window_seconds=60)
otp_request_limit = rate_limit(scope="guest_otp_send", limit=5, window_seconds=60)
otp_verify_limit = rate_limit(scope="guest_otp_verify", limit=10, window_seconds=60)
zip_download_limit = rate_limit(scope="guest_zip", limit=5, window_seconds=60)
hd_zip_download_limit = rate_limit(scope="guest_hd_zip", limit=3, window_seconds=60)


def _guest_token(
    x_guest_session: str | None = Header(default=None, alias=GUEST_SESSION_HEADER),
) -> str | None:
    return x_guest_session


@router.get("/events/{event_id}", response_model=EventOut)
def get_public_event(event_id: UUID, db: Session = Depends(get_db)) -> EventOut:
    return PublicService(db).get_event(event_id)


@router.get("/events/{event_id}/galleries", response_model=list[GalleryOut])
def list_public_galleries(
    event_id: UUID,
    db: Session = Depends(get_db),
) -> list[GalleryOut]:
    return PublicService(db).list_galleries(event_id)


@router.get("/galleries/{gallery_id}", response_model=GalleryOut)
def get_public_gallery(
    gallery_id: UUID,
    db: Session = Depends(get_db),
    guest_token: str | None = Depends(_guest_token),
) -> GalleryOut:
    return PublicService(db).get_gallery(gallery_id, guest_token)


@router.get("/galleries/{gallery_id}/photos", response_model=list[PhotoOut])
def list_public_photos(
    gallery_id: UUID,
    db: Session = Depends(get_db),
    guest_token: str | None = Depends(_guest_token),
) -> list[PhotoOut]:
    return PublicService(db).list_photos(gallery_id, guest_token)


@router.post(
    "/galleries/{gallery_id}/otp/request",
    response_model=GuestOtpRequestOut,
    dependencies=[Depends(otp_request_limit)],
)
def request_guest_otp(
    gallery_id: UUID,
    body: GuestOtpRequestIn,
    db: Session = Depends(get_db),
) -> GuestOtpRequestOut:
    result = PublicService(db).request_otp(
        gallery_id,
        phone=body.phone,
        notify_opt_in=body.notify_opt_in,
    )
    return GuestOtpRequestOut.model_validate(result)


@router.post(
    "/galleries/{gallery_id}/otp/verify",
    response_model=GuestOtpVerifyOut,
    dependencies=[Depends(otp_verify_limit)],
)
def verify_guest_otp(
    gallery_id: UUID,
    body: GuestOtpVerifyIn,
    db: Session = Depends(get_db),
) -> GuestOtpVerifyOut:
    result = PublicService(db).verify_otp(
        gallery_id,
        phone=body.phone,
        code=body.code,
    )
    return GuestOtpVerifyOut.model_validate(result)


@router.post(
    "/galleries/{gallery_id}/find-me",
    response_model=FindMeResponse,
    dependencies=[Depends(find_me_limit)],
)
async def find_me(
    gallery_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    guest_token: str | None = Depends(_guest_token),
) -> FindMeResponse:
    result = await PublicService(db).find_me(gallery_id, file, guest_token)
    return FindMeResponse.model_validate(result)


@router.post(
    "/galleries/{gallery_id}/download-zip",
    dependencies=[Depends(zip_download_limit)],
)
def download_gallery_zip(
    gallery_id: UUID,
    body: GuestZipDownloadIn,
    db: Session = Depends(get_db),
    guest_token: str | None = Depends(_guest_token),
) -> Response:
    data, filename = PublicService(db).build_photos_zip(
        gallery_id,
        body.photo_ids,
        guest_token,
    )
    return Response(
        content=data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/galleries/{gallery_id}/download-hd-zip",
    dependencies=[Depends(hd_zip_download_limit)],
)
def download_gallery_hd_zip(
    gallery_id: UUID,
    body: GuestZipDownloadIn,
    db: Session = Depends(get_db),
    guest_token: str | None = Depends(_guest_token),
) -> Response:
    data, filename = PublicService(db).build_hd_photos_zip(
        gallery_id,
        body.photo_ids,
        guest_token,
    )
    return Response(
        content=data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
