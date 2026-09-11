from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.exceptions import EventLensError

logger = logging.getLogger("eventlens.google")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
GOOGLE_DRIVE_FILES_URL = "https://www.googleapis.com/drive/v3/files"
DRIVE_SCOPES = " ".join(
    [
        "openid",
        "email",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
)

IMAGE_MIME_PREFIXES = ("image/jpeg", "image/png", "image/webp", "image/jpg")
DRIVE_FOLDER_MIME = "application/vnd.google-apps.folder"
DRIVE_SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
# Root folder is depth 0; recurse into child folders up to this depth.
DRIVE_IMPORT_MAX_DEPTH = 3


@dataclass(frozen=True)
class GoogleTokens:
    access_token: str
    refresh_token: str | None
    expires_in: int | None = None


@dataclass(frozen=True)
class DriveFolder:
    id: str
    name: str
    path: str
    depth: int = 0


@dataclass(frozen=True)
class DriveFile:
    id: str
    name: str
    mime_type: str
    size: int | None


class GoogleOAuthNotConfiguredError(EventLensError):
    def __init__(self) -> None:
        super().__init__(
            "Google Drive is not configured on this server.",
            code="google_not_configured",
            status_code=503,
        )


class GoogleDriveError(EventLensError):
    def __init__(self, message: str = "Google Drive request failed.") -> None:
        super().__init__(message, code="google_drive_error", status_code=502)


def google_oauth_configured() -> bool:
    settings = get_settings()
    return settings.google_oauth_configured


def build_authorize_url(*, state: str) -> str:
    if not google_oauth_configured():
        raise GoogleOAuthNotConfiguredError()
    settings = get_settings()
    params = {
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": DRIVE_SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code(code: str) -> GoogleTokens:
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
                "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        raise GoogleDriveError("Could not reach Google to finish sign-in.") from exc
    if response.status_code >= 400:
        payload: dict[str, Any] = {}
        try:
            payload = response.json()
        except Exception:
            payload = {}
        google_error = str(payload.get("error") or "")
        google_desc = str(payload.get("error_description") or "")
        logger.warning(
            "google token exchange failed status=%s error=%s desc=%s redirect=%s",
            response.status_code,
            google_error,
            google_desc[:200],
            settings.GOOGLE_OAUTH_REDIRECT_URI,
        )
        if google_error == "invalid_client" or response.status_code == 401:
            raise EventLensError(
                "Google rejected the OAuth client. Re-copy Client ID and Client Secret "
                "from Google Cloud Console (Web application client) into .env, then "
                "restart api/web.",
                code="google_invalid_client",
                status_code=400,
            )
        if google_error == "redirect_uri_mismatch":
            raise EventLensError(
                f"Redirect URI mismatch. Add this exact URI in Google Console: "
                f"{settings.GOOGLE_OAUTH_REDIRECT_URI}",
                code="google_redirect_mismatch",
                status_code=400,
            )
        raise GoogleDriveError(
            google_desc or "Google sign-in failed. Try connecting again."
        )
    payload = response.json()
    access = payload.get("access_token")
    if not access:
        raise GoogleDriveError("Google did not return an access token.")
    return GoogleTokens(
        access_token=access,
        refresh_token=payload.get("refresh_token"),
        expires_in=payload.get("expires_in"),
    )


def refresh_access_token(refresh_token: str) -> GoogleTokens:
    if not google_oauth_configured():
        raise GoogleOAuthNotConfiguredError()
    settings = get_settings()
    try:
        response = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        raise GoogleDriveError("Could not refresh Google access.") from exc
    if response.status_code >= 400:
        raise GoogleDriveError("Google access expired. Reconnect Drive in settings.")
    payload = response.json()
    access = payload.get("access_token")
    if not access:
        raise GoogleDriveError("Google did not return an access token.")
    return GoogleTokens(
        access_token=access,
        refresh_token=refresh_token,
        expires_in=payload.get("expires_in"),
    )


def fetch_user_email(access_token: str) -> str | None:
    try:
        response = httpx.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20.0,
        )
    except httpx.HTTPError:
        return None
    if response.status_code >= 400:
        return None
    email = response.json().get("email")
    return str(email) if email else None


def _build_drive_folders(items: list[dict[str, Any]]) -> list[DriveFolder]:
    """Turn Drive folder rows (id, name, parents) into path-aware entries."""
    nodes: dict[str, tuple[str, str | None]] = {}
    for item in items:
        item_id = str(item.get("id") or "")
        if not item_id:
            continue
        name = str(item.get("name") or "Folder")
        parents = item.get("parents") or []
        parent_id = str(parents[0]) if parents else None
        nodes[item_id] = (name, parent_id)

    path_cache: dict[str, tuple[str, int]] = {}

    def resolve(folder_id: str) -> tuple[str, int]:
        cached = path_cache.get(folder_id)
        if cached is not None:
            return cached
        chain: list[str] = []
        seen: set[str] = set()
        current: str | None = folder_id
        while current and current not in seen:
            seen.add(current)
            node = nodes.get(current)
            if node is None:
                break
            name, parent_id = node
            chain.append(name)
            current = parent_id if parent_id in nodes else None
        chain.reverse()
        path = " / ".join(chain) if chain else (nodes.get(folder_id, ("Folder", None))[0])
        depth = max(0, len(chain) - 1)
        result = (path, depth)
        path_cache[folder_id] = result
        return result

    folders: list[DriveFolder] = []
    for folder_id, (name, _) in nodes.items():
        path, depth = resolve(folder_id)
        folders.append(DriveFolder(id=folder_id, name=name, path=path, depth=depth))
    folders.sort(key=lambda f: (f.path.casefold(), f.name.casefold(), f.id))
    return folders


def list_drive_folders(access_token: str, *, max_folders: int = 500) -> list[DriveFolder]:
    raw: list[dict[str, Any]] = []
    page_token: str | None = None
    query = (
        "mimeType = 'application/vnd.google-apps.folder' "
        "and trashed = false"
    )
    while len(raw) < max_folders:
        params: dict[str, Any] = {
            "q": query,
            "spaces": "drive",
            "fields": "nextPageToken, files(id, name, parents)",
            "pageSize": min(100, max_folders - len(raw)),
            "orderBy": "name",
        }
        if page_token:
            params["pageToken"] = page_token
        try:
            response = httpx.get(
                GOOGLE_DRIVE_FILES_URL,
                params=params,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=30.0,
            )
        except httpx.HTTPError as exc:
            raise GoogleDriveError("Could not list Drive folders.") from exc
        if response.status_code >= 400:
            raise GoogleDriveError("Could not list Drive folders.")
        payload = response.json()
        for item in payload.get("files") or []:
            raw.append(item)
            if len(raw) >= max_folders:
                break
        page_token = payload.get("nextPageToken")
        if not page_token:
            break
    return _build_drive_folders(raw)


def list_drive_images(
    access_token: str,
    folder_id: str,
    *,
    max_files: int = 0,
    max_depth: int = DRIVE_IMPORT_MAX_DEPTH,
) -> list[DriveFile]:
    """List image files in a folder, including nested folders up to max_depth.

    Depth 0 is the selected folder. Child folders are visited while depth < max_depth.
    Shortcuts are skipped. max_files<=0 means no artificial cap (quota still applies later).
    """
    files: list[DriveFile] = []
    limit = max_files if max_files > 0 else 100_000
    depth_cap = max(0, int(max_depth))
    queue: list[tuple[str, int]] = [(folder_id, 0)]
    seen_folders: set[str] = {folder_id}

    while queue and len(files) < limit:
        current_id, depth = queue.pop(0)
        page_token: str | None = None
        # Images + folders in one listing; filter client-side.
        query = f"'{current_id}' in parents and trashed = false"
        while len(files) < limit:
            params: dict[str, Any] = {
                "q": query,
                "spaces": "drive",
                "fields": "nextPageToken, files(id, name, mimeType, size)",
                "pageSize": 100,
            }
            if page_token:
                params["pageToken"] = page_token
            try:
                response = httpx.get(
                    GOOGLE_DRIVE_FILES_URL,
                    params=params,
                    headers={"Authorization": f"Bearer {access_token}"},
                    timeout=30.0,
                )
            except httpx.HTTPError as exc:
                raise GoogleDriveError("Could not list images in that folder.") from exc
            if response.status_code >= 400:
                raise GoogleDriveError("Could not list images in that folder.")
            payload = response.json()
            for item in payload.get("files") or []:
                mime = (item.get("mimeType") or "").lower()
                item_id = str(item.get("id") or "")
                if not item_id:
                    continue
                if mime == DRIVE_SHORTCUT_MIME:
                    continue
                if mime == DRIVE_FOLDER_MIME:
                    if depth < depth_cap and item_id not in seen_folders:
                        seen_folders.add(item_id)
                        queue.append((item_id, depth + 1))
                    continue
                if not any(
                    mime.startswith(prefix) or mime == prefix for prefix in IMAGE_MIME_PREFIXES
                ):
                    continue
                size_raw = item.get("size")
                files.append(
                    DriveFile(
                        id=item_id,
                        name=item.get("name") or f"{item_id}.jpg",
                        mime_type=mime or "image/jpeg",
                        size=int(size_raw) if size_raw is not None else None,
                    )
                )
                if len(files) >= limit:
                    break
            page_token = payload.get("nextPageToken")
            if not page_token or len(files) >= limit:
                break
    return files


def download_drive_file(access_token: str, file_id: str) -> bytes:
    try:
        response = httpx.get(
            f"{GOOGLE_DRIVE_FILES_URL}/{file_id}",
            params={"alt": "media"},
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=120.0,
        )
    except httpx.HTTPError as exc:
        raise GoogleDriveError("Could not download a Drive file.") from exc
    if response.status_code >= 400:
        raise GoogleDriveError("Could not download a Drive file.")
    return response.content
