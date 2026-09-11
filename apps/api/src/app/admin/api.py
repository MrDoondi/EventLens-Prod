from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.admin.schemas import (
    AdminLoginRequest,
    AdminLoginResponse,
    AdminOrganizationDeleteRequest,
    AdminOrganizationDetail,
    AdminOrganizationListItem,
    AdminOrganizationPatch,
)
from app.admin.service import AdminService
from app.auth.dependencies import rate_limit, require_platform_admin
from app.db.session import get_db

router = APIRouter(prefix="/internal/admin", tags=["admin"])

login_limit = rate_limit(scope="admin_login", limit=10, window_seconds=60)
patch_limit = rate_limit(scope="admin_patch", limit=30, window_seconds=60)
delete_limit = rate_limit(scope="admin_delete", limit=10, window_seconds=60)


def get_admin_service(db: Session = Depends(get_db)) -> AdminService:
    return AdminService(db)


@router.post(
    "/login",
    response_model=AdminLoginResponse,
    dependencies=[Depends(login_limit)],
)
def admin_login(
    body: AdminLoginRequest,
    service: AdminService = Depends(get_admin_service),
) -> AdminLoginResponse:
    token = service.login(username=body.username, password=body.password)
    return AdminLoginResponse(access_token=token)


@router.get(
    "/organizations",
    response_model=list[AdminOrganizationListItem],
    dependencies=[Depends(require_platform_admin)],
)
def list_admin_organizations(
    q: str | None = Query(default=None, max_length=120),
    service: AdminService = Depends(get_admin_service),
) -> list[AdminOrganizationListItem]:
    return [service.to_list_item(org) for org in service.list_organizations(query=q)]


@router.get(
    "/organizations/{org_id}",
    response_model=AdminOrganizationDetail,
    dependencies=[Depends(require_platform_admin)],
)
def get_admin_organization(
    org_id: UUID,
    service: AdminService = Depends(get_admin_service),
) -> AdminOrganizationDetail:
    return service.to_detail(service.get_organization(org_id))


@router.patch(
    "/organizations/{org_id}",
    response_model=AdminOrganizationDetail,
    dependencies=[Depends(require_platform_admin), Depends(patch_limit)],
)
def patch_admin_organization(
    org_id: UUID,
    body: AdminOrganizationPatch,
    service: AdminService = Depends(get_admin_service),
) -> AdminOrganizationDetail:
    return service.to_detail(service.patch_organization(org_id, body))


@router.delete(
    "/organizations/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_platform_admin), Depends(delete_limit)],
)
def delete_admin_organization(
    org_id: UUID,
    body: AdminOrganizationDeleteRequest,
    service: AdminService = Depends(get_admin_service),
) -> None:
    service.delete_organization(org_id, confirm_name=body.confirm_name)
