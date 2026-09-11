from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.account.models import Account
from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.exceptions import EventLensError, ForbiddenError, NotFoundError
from app.integrations.crypto import decrypt_secret, encrypt_secret
from app.integrations.google_drive import (
    build_authorize_url,
    exchange_code,
    fetch_user_email,
    google_oauth_configured,
    list_drive_folders,
    refresh_access_token,
)
from app.integrations.oauth_state import GoogleOAuthStateStore
from app.organization.models import Organization


class GoogleIntegrationService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._settings = get_settings()
        self._states = GoogleOAuthStateStore()

    def status(self, account: Account) -> dict:
        org = self._require_org(account)
        return {
            "configured": google_oauth_configured(),
            "connected": bool(org.google_refresh_token_enc),
            "email": org.google_account_email,
            "connected_at": org.google_connected_at,
        }

    def start_authorize(self, account: Account, *, return_to: str) -> dict:
        if not google_oauth_configured():
            from app.integrations.google_drive import GoogleOAuthNotConfiguredError

            raise GoogleOAuthNotConfiguredError()
        path = return_to.strip() or "/dashboard"
        if not path.startswith("/") or path.startswith("//"):
            path = "/dashboard"
        state = self._states.issue(
            account_id=account.id,
            organization_id=account.organization_id,
            return_to=path,
        )
        return {"authorize_url": build_authorize_url(state=state)}

    def complete_oauth(self, *, code: str, state: str) -> dict:
        consumed = self._states.consume(state)
        if consumed is None:
            raise EventLensError(
                "Google sign-in expired. Try connecting again.",
                code="invalid_oauth_state",
                status_code=400,
            )
        account_id, organization_id, return_to = consumed
        account = self._db.get(Account, account_id)
        if account is None or account.organization_id != organization_id:
            raise ForbiddenError("Not allowed")
        org = self._db.get(Organization, organization_id)
        if org is None:
            raise NotFoundError("Organization not found")

        tokens = exchange_code(code)
        if not tokens.refresh_token and not org.google_refresh_token_enc:
            raise EventLensError(
                "Google did not return a refresh token. Disconnect in Google Account "
                "permissions and try again with consent.",
                code="google_missing_refresh",
                status_code=400,
            )
        if tokens.refresh_token:
            org.google_refresh_token_enc = encrypt_secret(tokens.refresh_token)
        email = fetch_user_email(tokens.access_token)
        if email:
            org.google_account_email = email
        org.google_connected_at = datetime.now(timezone.utc)
        self._db.commit()
        audit_log(
            "organization.google_connected",
            actor_id=account.id,
            organization_id=org.id,
            resource_type="organization",
            resource_id=org.id,
            metadata={"email": org.google_account_email},
        )
        app_url = self._settings.NEXT_PUBLIC_APP_URL.rstrip("/")
        return {
            "redirect_url": f"{app_url}{return_to}",
            "email": org.google_account_email,
        }

    def disconnect(self, account: Account) -> None:
        org = self._require_org(account)
        org.google_refresh_token_enc = None
        org.google_account_email = None
        org.google_connected_at = None
        self._db.commit()
        audit_log(
            "organization.google_disconnected",
            actor_id=account.id,
            organization_id=org.id,
            resource_type="organization",
            resource_id=org.id,
        )

    def list_folders(self, account: Account) -> list[dict]:
        access = self._access_token_for(account)
        folders = list_drive_folders(access)
        return [
            {"id": f.id, "name": f.name, "path": f.path, "depth": f.depth} for f in folders
        ]

    def _access_token_for(self, account: Account) -> str:
        org = self._require_org(account)
        if not org.google_refresh_token_enc:
            raise EventLensError(
                "Connect Google Drive in Settings first.",
                code="google_not_connected",
                status_code=400,
            )
        refresh = decrypt_secret(org.google_refresh_token_enc)
        tokens = refresh_access_token(refresh)
        return tokens.access_token

    def refresh_token_plain(self, organization_id: UUID) -> str:
        org = self._db.get(Organization, organization_id)
        if org is None or not org.google_refresh_token_enc:
            raise EventLensError(
                "Connect Google Drive in Settings first.",
                code="google_not_connected",
                status_code=400,
            )
        return decrypt_secret(org.google_refresh_token_enc)

    def _require_org(self, account: Account) -> Organization:
        org = self._db.get(Organization, account.organization_id)
        if org is None:
            raise NotFoundError("Organization not found")
        return org
