from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.account.models import Account
from app.auth.dependencies import (
    get_auth_service,
    get_current_account,
    rate_limit,
)
from app.auth.schemas import (
    GoogleAuthCallbackRequest,
    GoogleAuthCompleteRequest,
    GoogleAuthNeedsStudioResponse,
    GoogleAuthStartRequest,
    GoogleAuthStartResponse,
    GoogleAuthStatusResponse,
    LoginRequest,
    LogoutRequest,
    MeResponse,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

register_limit = rate_limit(scope="auth_register", limit=10, window_seconds=60)
login_limit = rate_limit(scope="auth_login", limit=10, window_seconds=60)
refresh_limit = rate_limit(scope="auth_refresh", limit=30, window_seconds=60)
google_start_limit = rate_limit(scope="auth_google_start", limit=20, window_seconds=60)
google_callback_limit = rate_limit(scope="auth_google_callback", limit=20, window_seconds=60)
google_complete_limit = rate_limit(scope="auth_google_complete", limit=10, window_seconds=60)


@router.post(
    "/register",
    response_model=TokenPairResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(register_limit)],
)
def register(
    body: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.register(body)


@router.post(
    "/login",
    response_model=TokenPairResponse,
    dependencies=[Depends(login_limit)],
)
def login(
    body: LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.login(body)


@router.get("/google/status", response_model=GoogleAuthStatusResponse)
def google_auth_status(
    service: AuthService = Depends(get_auth_service),
) -> GoogleAuthStatusResponse:
    return GoogleAuthStatusResponse.model_validate(service.google_status())


@router.post(
    "/google/start",
    response_model=GoogleAuthStartResponse,
    dependencies=[Depends(google_start_limit)],
)
def google_auth_start(
    body: GoogleAuthStartRequest,
    service: AuthService = Depends(get_auth_service),
) -> GoogleAuthStartResponse:
    return GoogleAuthStartResponse.model_validate(
        service.google_start(return_to=body.return_to)
    )


@router.post(
    "/google/callback",
    dependencies=[Depends(google_callback_limit)],
)
def google_auth_callback(
    body: GoogleAuthCallbackRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse | GoogleAuthNeedsStudioResponse:
    return service.google_callback(code=body.code, state=body.state)


@router.post(
    "/google/complete",
    response_model=TokenPairResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(google_complete_limit)],
)
def google_auth_complete(
    body: GoogleAuthCompleteRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.google_complete(body)


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    dependencies=[Depends(refresh_limit)],
)
def refresh(
    body: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.refresh(body.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    body: LogoutRequest,
    service: AuthService = Depends(get_auth_service),
) -> None:
    service.logout(body.refresh_token)


@router.get("/me", response_model=MeResponse)
def me(
    account: Account = Depends(get_current_account),
    service: AuthService = Depends(get_auth_service),
) -> MeResponse:
    return service.me(account)
