from functools import lru_cache
from typing import Self
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _is_localhost_http_origin(origin: str) -> bool:
    try:
        parsed = urlparse(origin)
    except Exception:
        return False
    if parsed.scheme != "http":
        return False
    host = (parsed.hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


def _is_localhost_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:
        return True
    host = (parsed.hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".localhost")


class Settings(BaseSettings):
    """Application settings. Required fields fail fast on missing env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "EventLens"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    JWT_SECRET: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Single platform operator (hidden /admin). Empty = admin login disabled.
    ADMIN_USERNAME: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_TOKEN_EXPIRE_HOURS: int = 8

    STORAGE_ENDPOINT_URL: str = "http://localhost:9000"
    STORAGE_ACCESS_KEY: str
    STORAGE_SECRET_KEY: str
    STORAGE_BUCKET: str = "eventlens"
    STORAGE_REGION: str = "us-east-1"
    STORAGE_USE_SSL: bool = False
    STORAGE_PUBLIC_ENDPOINT_URL: str | None = None

    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "face_embeddings"
    FACE_EMBEDDING_DIMENSION: int = 512
    FACE_DETECTION_PROVIDER: str = "off"
    FACE_MATCH_SCORE_THRESHOLD: float = 0.45
    FACE_MATCH_LIMIT: int = 50
    FACE_MIN_DET_SCORE: float = 0.50
    FACE_DET_SIZE: int = 640
    FACE_WARMUP_ON_STARTUP: bool = True

    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024
    MAX_LOGO_SIZE: int = 2 * 1024 * 1024
    SIGNED_URL_EXPIRES_SECONDS: int = 3600
    SQL_ECHO: bool = False
    # Comma-separated browser origins allowed to call the API directly.
    CORS_ORIGINS: str = "http://localhost:3000"
    LOG_JSON: bool = True

    # Guest phone OTP (console = log locally; memory for tests)
    # Production SMS (Twilio/Msg91) is deferred — keep console for local only.
    SMS_PROVIDER: str = "console"
    GUEST_OTP_TTL_SECONDS: int = 600
    GUEST_SESSION_TTL_SECONDS: int = 60 * 60 * 24 * 7
    GUEST_OTP_DEFAULT_REGION: str = "IN"

    # Google OAuth (same Web client for Drive + studio login). Empty = disabled.
    GOOGLE_OAUTH_CLIENT_ID: str = ""
    GOOGLE_OAUTH_CLIENT_SECRET: str = ""
    # Drive connect callback (Next BFF). Must match Google Cloud Console redirect URI.
    GOOGLE_OAUTH_REDIRECT_URI: str = "http://localhost:3000/api/integrations/google/callback"
    # Studio signup/sign-in callback (separate URI on the same client).
    GOOGLE_AUTH_REDIRECT_URI: str = "http://localhost:3000/api/auth/google/callback"
    NEXT_PUBLIC_APP_URL: str = "http://localhost:3000"
    GOOGLE_DRIVE_IMPORT_MAX_FILES: int = 0  # 0 = all images in folder (quota still applies)

    @field_validator(
        "GOOGLE_OAUTH_CLIENT_ID",
        "GOOGLE_OAUTH_CLIENT_SECRET",
        "GOOGLE_OAUTH_REDIRECT_URI",
        "GOOGLE_AUTH_REDIRECT_URI",
        "NEXT_PUBLIC_APP_URL",
        "CORS_ORIGINS",
        "ADMIN_USERNAME",
        "ADMIN_PASSWORD",
        mode="before",
    )
    @classmethod
    def _strip_string_env(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().strip('"').strip("'")
        return value

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() in {"production", "prod"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.GOOGLE_OAUTH_CLIENT_ID and self.GOOGLE_OAUTH_CLIENT_SECRET)

    @property
    def admin_configured(self) -> bool:
        return bool(self.ADMIN_USERNAME and self.ADMIN_PASSWORD)

    @model_validator(mode="after")
    def reject_placeholder_secrets_in_production(self) -> Self:
        if not self.is_production:
            return self
        secret = self.JWT_SECRET
        lowered = secret.lower()
        if "change-me" in lowered:
            raise ValueError(
                "JWT_SECRET must not contain placeholder 'change-me' when APP_ENV is production"
            )
        if len(set(secret)) == 1:
            raise ValueError(
                "JWT_SECRET must not be a repeated single character when APP_ENV is production"
            )

        origins = self.cors_origin_list
        if not origins:
            raise ValueError(
                "CORS_ORIGINS must list at least one HTTPS origin when APP_ENV is production"
            )
        if all(_is_localhost_http_origin(origin) for origin in origins):
            raise ValueError(
                "CORS_ORIGINS must not be only localhost when APP_ENV is production "
                "(set your real https:// app origin)"
            )

        app_url = self.NEXT_PUBLIC_APP_URL.strip()
        if not app_url.lower().startswith("https://"):
            raise ValueError(
                "NEXT_PUBLIC_APP_URL must be an https:// URL when APP_ENV is production"
            )
        if _is_localhost_url(app_url):
            raise ValueError(
                "NEXT_PUBLIC_APP_URL must not use localhost when APP_ENV is production"
            )

        if self.google_oauth_configured and _is_localhost_url(self.GOOGLE_OAUTH_REDIRECT_URI):
            raise ValueError(
                "GOOGLE_OAUTH_REDIRECT_URI must not use localhost when Google OAuth is "
                "configured and APP_ENV is production "
                "(use https://your-domain/api/integrations/google/callback)"
            )
        if self.google_oauth_configured and _is_localhost_url(self.GOOGLE_AUTH_REDIRECT_URI):
            raise ValueError(
                "GOOGLE_AUTH_REDIRECT_URI must not use localhost when Google OAuth is "
                "configured and APP_ENV is production "
                "(use https://your-domain/api/auth/google/callback)"
            )
        if self.ADMIN_USERNAME and len(self.ADMIN_PASSWORD) < 12:
            raise ValueError(
                "ADMIN_PASSWORD must be at least 12 characters when ADMIN_USERNAME is set "
                "and APP_ENV is production"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()
