from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.dependencies import get_current_account
from app.core.exceptions import EventLensError
from app.db.session import get_db
from app.integrations.schemas import (
    DriveFolderOut,
    GoogleAuthorizeIn,
    GoogleAuthorizeOut,
    GoogleCallbackIn,
    GoogleCallbackOut,
    GoogleDriveImportIn,
    GoogleDriveImportOut,
    GoogleStatusOut,
)
from app.integrations.service import GoogleIntegrationService
from app.photo.drive_import import enqueue_google_drive_import
from app.photo.service import PhotoService

router = APIRouter(prefix="/integrations/google", tags=["integrations"])


@router.get("/status", response_model=GoogleStatusOut)
def google_status(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GoogleStatusOut:
    return GoogleStatusOut.model_validate(GoogleIntegrationService(db).status(account))


@router.post("/authorize", response_model=GoogleAuthorizeOut)
def google_authorize(
    body: GoogleAuthorizeIn,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GoogleAuthorizeOut:
    result = GoogleIntegrationService(db).start_authorize(account, return_to=body.return_to)
    return GoogleAuthorizeOut.model_validate(result)


@router.post("/callback", response_model=GoogleCallbackOut)
def google_callback(
    body: GoogleCallbackIn,
    db: Session = Depends(get_db),
) -> GoogleCallbackOut:
    # Auth is carried by signed OAuth state (account id), not Bearer — Google redirects the browser.
    result = GoogleIntegrationService(db).complete_oauth(code=body.code, state=body.state)
    return GoogleCallbackOut.model_validate(result)


@router.delete("/connection", status_code=204)
def google_disconnect(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> None:
    GoogleIntegrationService(db).disconnect(account)


@router.get("/folders", response_model=list[DriveFolderOut])
def google_folders(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> list[DriveFolderOut]:
    folders = GoogleIntegrationService(db).list_folders(account)
    return [DriveFolderOut.model_validate(f) for f in folders]


@router.post(
    "/galleries/{gallery_id}/import",
    response_model=GoogleDriveImportOut,
)
def import_drive_folder(
    gallery_id: UUID,
    body: GoogleDriveImportIn,
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GoogleDriveImportOut:
    PhotoService(db)._require_gallery(account, gallery_id)
    status = GoogleIntegrationService(db).status(account)
    if not status["connected"]:
        raise EventLensError(
            "Connect Google Drive in Settings first.",
            code="google_not_connected",
            status_code=400,
        )
    enqueue_google_drive_import(
        gallery_id=gallery_id,
        organization_id=account.organization_id,
        account_id=account.id,
        folder_id=body.folder_id,
        folder_name=body.folder_name,
    )
    return GoogleDriveImportOut(
        gallery_id=gallery_id,
        folder_id=body.folder_id,
        queued=True,
        message="Import started. Photos will appear as they process.",
    )
