from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.dependencies import get_current_account, rate_limit
from app.db.session import get_db
from app.organization.schemas import OrganizationOut
from app.organization.service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])

logo_limit = rate_limit(scope="org_logo", limit=20, window_seconds=60)


@router.get("/me", response_model=OrganizationOut)
def get_my_organization(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    return OrganizationService(db).get_mine(account)


@router.post(
    "/me/logo",
    response_model=OrganizationOut,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(logo_limit)],
)
async def upload_organization_logo(
    file: UploadFile = File(...),
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    return await OrganizationService(db).upload_logo(account, file)


@router.delete("/me/logo", response_model=OrganizationOut)
def delete_organization_logo(
    account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    return OrganizationService(db).remove_logo(account)
