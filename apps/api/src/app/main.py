"""EventLens Final API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

import redis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.admin.api import router as admin_router
from app.auth.api import router as auth_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestLoggingMiddleware
from app.db import models as _models  # noqa: F401 — register ORM mappers
from app.db.session import check_database
from app.events.api import router as events_router
from app.face.warmup import face_engine_warmed, face_warmup_error, start_background_warmup
from app.gallery.api import router as galleries_router
from app.integrations.api import router as integrations_router
from app.organization.api import router as organizations_router
from app.photo.api import router as photos_router
from app.public.api import router as public_router

settings = get_settings()
configure_logging(json_logs=settings.LOG_JSON)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    start_background_warmup()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="EventLens Final API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
app.add_middleware(RequestLoggingMiddleware)
register_exception_handlers(app)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(organizations_router)
app.include_router(events_router)
app.include_router(galleries_router)
app.include_router(photos_router)
app.include_router(integrations_router)
app.include_router(public_router)


def _check_redis() -> bool:
    try:
        client = redis.Redis.from_url(get_settings().REDIS_URL)
        return bool(client.ping())
    except Exception:
        return False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/meta/face")
def face_meta() -> dict[str, str | float | int | bool | None]:
    """Non-secret face pipeline status for dashboard / debugging."""
    from app.providers.factory import probe_face_provider

    live = get_settings()
    provider_ok, provider_error = probe_face_provider()
    warm_err = face_warmup_error()
    return {
        "provider": live.FACE_DETECTION_PROVIDER,
        "provider_ok": provider_ok and warm_err is None,
        "provider_error": warm_err or provider_error,
        "engine_warmed": face_engine_warmed(),
        "match_threshold": live.FACE_MATCH_SCORE_THRESHOLD,
        "match_limit": live.FACE_MATCH_LIMIT,
        "min_det_score": live.FACE_MIN_DET_SCORE,
        "det_size": live.FACE_DET_SIZE,
        "embedding_dimension": live.FACE_EMBEDDING_DIMENSION,
    }


@app.get("/ready")
def ready() -> JSONResponse:
    live = get_settings()
    db_ok = check_database()
    redis_ok = _check_redis()
    checks: dict[str, Any] = {
        "api": "ok",
        "database": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "error",
    }
    # Face warmup is best-effort; do not fail readiness while still loading.
    if live.FACE_DETECTION_PROVIDER.lower().strip() in {"insightface", "on"}:
        checks["face_engine"] = (
            "error"
            if face_warmup_error()
            else ("ok" if face_engine_warmed() else "warming")
        )
    status = "ready" if db_ok and redis_ok else "degraded"
    code = 200 if db_ok and redis_ok else 503
    return JSONResponse(
        status_code=code,
        content={"status": status, "checks": checks},
    )
