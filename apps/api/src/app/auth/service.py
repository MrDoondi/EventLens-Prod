from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.google_oauth import (
    build_auth_authorize_url,
    exchange_auth_code,
    fetch_auth_profile,
)
from app.auth.google_state import GoogleAuthPendingStore, GoogleAuthStateStore
from app.auth.jwt import create_access_token, decode_access_token
from app.auth.refresh_store import RefreshTokenStore
from app.auth.repository import AccountRepository, OrganizationRepository
from app.auth.schemas import (
    GoogleAuthCompleteRequest,
    GoogleAuthNeedsStudioResponse,
    LoginRequest,
    MeResponse,
    RegisterRequest,
    TokenPairResponse,
)
from app.auth.security import hash_password, verify_password
from app.common.slug import slugify
from app.core.enums import AccountRole, SubscriptionPlan
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.integrations.google_drive import GoogleOAuthNotConfiguredError, google_oauth_configured
from app.organization.models import Organization
from app.organization.service import organization_to_out


class AuthService:
    def __init__(
        self,
        db: Session,
        refresh_store: RefreshTokenStore | None = None,
        google_state_store: GoogleAuthStateStore | None = None,
        google_pending_store: GoogleAuthPendingStore | None = None,
    ) -> None:
        self._db = db
        self._orgs = OrganizationRepository(db)
        self._accounts = AccountRepository(db)
        self._refresh = refresh_store or RefreshTokenStore()
        self._google_state = google_state_store or GoogleAuthStateStore()
        self._google_pending = google_pending_store or GoogleAuthPendingStore()

    def _unique_slug(self, name: str) -> str:
        base = slugify(name)
        candidate = base
        suffix = 2
        while self._orgs.get_by_slug(candidate) is not None:
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    def _token_pair(self, account: Account, organization: Organization) -> TokenPairResponse:
        access = create_access_token(
            account_id=account.id,
            organization_id=organization.id,
        )
        refresh = self._refresh.issue(account_id=account.id)
        return TokenPairResponse(
            access_token=access,
            refresh_token=refresh,
            account=account,  # type: ignore[arg-type]
            organization=organization_to_out(organization, db=self._db),
        )

    def register(self, data: RegisterRequest) -> TokenPairResponse:
        email = str(data.email).lower()
        if self._accounts.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists")

        organization = Organization(
            name=data.organization_name.strip(),
            slug=self._unique_slug(data.organization_name),
            subscription_plan=SubscriptionPlan.FREE,
            is_active=True,
        )
        self._orgs.add(organization)

        account = Account(
            organization_id=organization.id,
            full_name=data.full_name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            role=AccountRole.OWNER,
            is_active=True,
            is_verified=False,
        )
        self._accounts.add(account)
        self._db.commit()
        self._db.refresh(account)
        self._db.refresh(organization)
        return self._token_pair(account, organization)

    def login(self, data: LoginRequest) -> TokenPairResponse:
        email = str(data.email).lower()
        account = self._accounts.get_by_email(email)
        if (
            account is None
            or account.password_hash is None
            or not verify_password(data.password, account.password_hash)
        ):
            raise UnauthorizedError("Invalid email or password")
        if not account.is_active:
            raise UnauthorizedError("Account is inactive")

        organization = self._orgs.get_by_id(account.organization_id)
        if organization is None or not organization.is_active:
            raise UnauthorizedError("Organization is inactive")

        account.last_login = datetime.now(timezone.utc)
        self._db.commit()
        self._db.refresh(account)
        return self._token_pair(account, organization)

    def refresh(self, refresh_token: str) -> TokenPairResponse:
        account_id = self._refresh.resolve(refresh_token)
        if account_id is None:
            raise UnauthorizedError("Invalid or revoked refresh token")

        account = self._accounts.get_by_id(account_id)
        if account is None or not account.is_active:
            self._refresh.revoke(refresh_token)
            raise UnauthorizedError("Invalid refresh token")

        organization = self._orgs.get_by_id(account.organization_id)
        if organization is None or not organization.is_active:
            self._refresh.revoke(refresh_token)
            raise UnauthorizedError("Organization is inactive")

        new_refresh = self._refresh.rotate(old_token=refresh_token, account_id=account.id)
        access = create_access_token(
            account_id=account.id,
            organization_id=organization.id,
        )
        return TokenPairResponse(
            access_token=access,
            refresh_token=new_refresh,
            account=account,  # type: ignore[arg-type]
            organization=organization_to_out(organization, db=self._db),
        )

    def logout(self, refresh_token: str) -> None:
        self._refresh.revoke(refresh_token)

    def me(self, account: Account) -> MeResponse:
        organization = self._orgs.get_by_id(account.organization_id)
        if organization is None:
            raise NotFoundError("Organization not found")
        return MeResponse(
            account=account,  # type: ignore[arg-type]
            organization=organization_to_out(organization, db=self._db),
        )

    def google_status(self) -> dict[str, bool]:
        return {"configured": google_oauth_configured()}

    def google_start(self, *, return_to: str = "/dashboard") -> dict[str, object]:
        if not google_oauth_configured():
            raise GoogleOAuthNotConfiguredError()
        path = return_to.strip() or "/dashboard"
        if not path.startswith("/") or path.startswith("//"):
            path = "/dashboard"
        state = self._google_state.issue(return_to=path)
        return {
            "authorize_url": build_auth_authorize_url(state=state),
            "configured": True,
        }

    def google_callback(
        self, *, code: str, state: str
    ) -> TokenPairResponse | GoogleAuthNeedsStudioResponse:
        return_to = self._google_state.consume(state)
        if return_to is None:
            raise UnauthorizedError("Invalid or expired Google sign-in. Try again.")

        access = exchange_auth_code(code)
        profile = fetch_auth_profile(access)

        account = self._accounts.get_by_google_sub(profile.sub)
        if account is not None:
            return self._finish_google_login(account)

        by_email = self._accounts.get_by_email(profile.email)
        if by_email is not None:
            if by_email.google_sub and by_email.google_sub != profile.sub:
                raise ConflictError("This email is linked to a different Google account.")
            by_email.google_sub = profile.sub
            by_email.is_verified = True
            if profile.full_name and not by_email.full_name.strip():
                by_email.full_name = profile.full_name
            return self._finish_google_login(by_email)

        pending = self._google_pending.issue(
            google_sub=profile.sub,
            email=profile.email,
            full_name=profile.full_name,
        )
        return GoogleAuthNeedsStudioResponse(
            pending_token=pending,
            email=profile.email,  # type: ignore[arg-type]
            full_name=profile.full_name,
            return_to=return_to,
        )

    def google_complete(self, data: GoogleAuthCompleteRequest) -> TokenPairResponse:
        pending = self._google_pending.consume(data.pending_token)
        if pending is None:
            raise UnauthorizedError("Google signup expired. Start again with Google.")
        google_sub, email, full_name = pending

        if self._accounts.get_by_google_sub(google_sub) is not None:
            raise ConflictError("This Google account is already registered.")
        if self._accounts.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists")

        organization = Organization(
            name=data.organization_name.strip(),
            slug=self._unique_slug(data.organization_name),
            subscription_plan=SubscriptionPlan.FREE,
            is_active=True,
        )
        self._orgs.add(organization)

        account = Account(
            organization_id=organization.id,
            full_name=full_name.strip() or email.split("@")[0],
            email=email,
            password_hash=None,
            google_sub=google_sub,
            role=AccountRole.OWNER,
            is_active=True,
            is_verified=True,
        )
        self._accounts.add(account)
        self._db.commit()
        self._db.refresh(account)
        self._db.refresh(organization)
        account.last_login = datetime.now(timezone.utc)
        self._db.commit()
        self._db.refresh(account)
        return self._token_pair(account, organization)

    def _finish_google_login(self, account: Account) -> TokenPairResponse:
        if not account.is_active:
            raise UnauthorizedError("Account is inactive")
        organization = self._orgs.get_by_id(account.organization_id)
        if organization is None or not organization.is_active:
            raise UnauthorizedError("Organization is inactive")
        account.is_verified = True
        account.last_login = datetime.now(timezone.utc)
        self._db.commit()
        self._db.refresh(account)
        return self._token_pair(account, organization)

    def get_account_from_access_token(self, token: str) -> Account:
        payload = decode_access_token(token)
        account = self._accounts.get_by_id(UUID(payload["sub"]))
        if account is None or not account.is_active:
            raise UnauthorizedError("Account not found or inactive")
        return account
