"""Google OpenID helpers for studio signup/sign-in (not Drive)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.exceptions import EventLensError
from app.integrations.google_drive import (
    GOOGLE_AUTH_URL,
    GOOGLE_TOKEN_URL,
    GoogleOAuthNotConfiguredError,
    google_oauth_configured,
)

logger = logging.getLogger("eventlens.google_auth")

GOOGLE_OIDC_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
AUTH_SCOPES = "openid email profile"


@dataclass(frozen=True)
class GoogleAuthProfile:
    sub: str
    email: str
    full_name: str
    email_verified: bool


class GoogleAuthError(EventLensError):
    def __init__(self, message: str = "Google sign-in failed.") -> None:
        super().__init__(message, code="google_auth_error", status_code=502)


def build_auth_authorize_url(*, state: str) -> str:
    if not google_oauth_configured():
        raise GoogleOAuthNotConfiguredError()
    settings = get_settings()
    params = {
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_AUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": AUTH_SCOPES,
        "state": state,
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_auth_code(code: str) -> str:
    """Exchange auth code for access token (login scopes only)."""
    if not google_oauth_configured():
        raise GoogleOAuthNotConfiguredError()
    settings = get_settings()
    try:
        response = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_AUTH_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        raise GoogleAuthError("Could not reach Google to finish sign-in.") from exc
    if response.status_code >= 400:
        payload: dict[str, Any] = {}
        try:
            payload = response.json()
        except Exception:
            payload = {}
        google_error = str(payload.get("error") or "")
        google_desc = str(payload.get("error_description") or "")
        logger.warning(
            "google auth token exchange failed status=%s error=%s desc=%s redirect=%s",
            response.status_code,
            google_error,
            google_desc[:200],
            settings.GOOGLE_AUTH_REDIRECT_URI,
        )
        if google_error == "invalid_client" or response.status_code == 401:
            raise EventLensError(
                "Google rejected the OAuth client. Check Client ID and Secret.",
                code="google_invalid_client",
                status_code=400,
            )
        if google_error == "redirect_uri_mismatch":
            raise EventLensError(
                f"Redirect URI mismatch. Add this exact URI in Google Console: "
                f"{settings.GOOGLE_AUTH_REDIRECT_URI}",
                code="google_redirect_mismatch",
                status_code=400,
            )
        raise GoogleAuthError(google_desc or "Google sign-in failed. Try again.")
    access = response.json().get("access_token")
    if not access:
        raise GoogleAuthError("Google did not return an access token.")
    return str(access)


def fetch_auth_profile(access_token: str) -> GoogleAuthProfile:
    try:
        response = httpx.get(
            GOOGLE_OIDC_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20.0,
        )
    except httpx.HTTPError as exc:
        raise GoogleAuthError("Could not load your Google profile.") from exc
    if response.status_code >= 400:
        logger.warning(
            "google userinfo failed status=%s body=%s",
            response.status_code,
            (response.text or "")[:200],
        )
        raise GoogleAuthError("Could not load your Google profile.")
    payload = response.json()
    # OIDC returns `sub`; oauth2 v2 userinfo uses `id` — accept either.
    sub = str(payload.get("sub") or payload.get("id") or "").strip()
    email = str(payload.get("email") or "").strip().lower()
    if not sub or not email:
        raise GoogleAuthError("Google did not return a verified email.")
    full_name = str(payload.get("name") or "").strip() or email.split("@")[0]
    email_verified = bool(payload.get("email_verified", False))
    return GoogleAuthProfile(
        sub=sub,
        email=email,
        full_name=full_name[:150],
        email_verified=email_verified,
    )
