import pytest
from pydantic import ValidationError

from app.core.config import clear_settings_cache, get_settings


@pytest.fixture(autouse=True)
def _clear_settings() -> None:
    clear_settings_cache()
    yield
    clear_settings_cache()


def _base_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/db")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET", "x" * 32)
    monkeypatch.setenv("STORAGE_ACCESS_KEY", "minio")
    monkeypatch.setenv("STORAGE_SECRET_KEY", "minioadmin")


def _production_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "prod-ready-jwt-secret-value-32ok!!")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.eventlens.example")
    monkeypatch.setenv("NEXT_PUBLIC_APP_URL", "https://app.eventlens.example")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "")


def test_settings_load_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    clear_settings_cache()
    settings = get_settings()
    assert settings.DATABASE_URL.startswith("postgresql")
    assert settings.STORAGE_BUCKET == "eventlens"


def test_settings_require_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/db")
    monkeypatch.setenv("STORAGE_ACCESS_KEY", "minio")
    monkeypatch.setenv("STORAGE_SECRET_KEY", "minioadmin")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setenv("JWT_SECRET", "short")
    clear_settings_cache()
    with pytest.raises(ValidationError):
        get_settings()


def test_production_rejects_change_me_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("JWT_SECRET", "change-me-phase0-dev-secret-min-32-chars!!")
    clear_settings_cache()
    with pytest.raises(ValidationError, match="change-me"):
        get_settings()


def test_production_rejects_repeated_char_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("JWT_SECRET", "x" * 32)
    clear_settings_cache()
    with pytest.raises(ValidationError, match="repeated single character"):
        get_settings()


def test_production_accepts_strong_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    clear_settings_cache()
    settings = get_settings()
    assert settings.is_production is True


def test_production_rejects_localhost_only_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000")
    clear_settings_cache()
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        get_settings()


def test_production_rejects_empty_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("CORS_ORIGINS", "  ,  ")
    clear_settings_cache()
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        get_settings()


def test_production_rejects_http_app_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("NEXT_PUBLIC_APP_URL", "http://app.eventlens.example")
    clear_settings_cache()
    with pytest.raises(ValidationError, match="NEXT_PUBLIC_APP_URL"):
        get_settings()


def test_production_rejects_localhost_app_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("NEXT_PUBLIC_APP_URL", "https://localhost:3000")
    clear_settings_cache()
    with pytest.raises(ValidationError, match="NEXT_PUBLIC_APP_URL"):
        get_settings()


def test_production_rejects_localhost_google_redirect_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "client.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "secret")
    monkeypatch.setenv(
        "GOOGLE_OAUTH_REDIRECT_URI",
        "http://localhost:3000/api/integrations/google/callback",
    )
    clear_settings_cache()
    with pytest.raises(ValidationError, match="GOOGLE_OAUTH_REDIRECT_URI"):
        get_settings()


def test_production_allows_google_with_https_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "client.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "secret")
    monkeypatch.setenv(
        "GOOGLE_OAUTH_REDIRECT_URI",
        "https://app.eventlens.example/api/integrations/google/callback",
    )
    monkeypatch.setenv(
        "GOOGLE_AUTH_REDIRECT_URI",
        "https://app.eventlens.example/api/auth/google/callback",
    )
    clear_settings_cache()
    settings = get_settings()
    assert settings.google_oauth_configured is True


def test_production_rejects_localhost_google_auth_redirect_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _production_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "client.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "secret")
    monkeypatch.setenv(
        "GOOGLE_OAUTH_REDIRECT_URI",
        "https://app.eventlens.example/api/integrations/google/callback",
    )
    monkeypatch.setenv(
        "GOOGLE_AUTH_REDIRECT_URI",
        "http://localhost:3000/api/auth/google/callback",
    )
    clear_settings_cache()
    with pytest.raises(ValidationError, match="GOOGLE_AUTH_REDIRECT_URI"):
        get_settings()


def test_domain_models_importable() -> None:
    from app.db import models

    assert models.Organization.__tablename__ == "organizations"
    assert models.Photo.__tablename__ == "photos"


def test_provider_factory_builds(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("QDRANT_URL", "http://localhost:6333")
    clear_settings_cache()
    from app.providers.factory import build_providers

    providers = build_providers()
    assert set(providers) == {
        "storage",
        "rate_limiter",
        "email",
        "sms",
        "vector_store",
        "face_embedder",
    }
