from __future__ import annotations

import logging
import threading

from app.core.config import get_settings
from app.providers.face_insightface import InsightFaceEmbedder
from app.providers.factory import get_face_embedder

logger = logging.getLogger("eventlens.face.warmup")

_lock = threading.Lock()
_warmed = False
_warmup_error: str | None = None


def face_engine_warmed() -> bool:
    return _warmed


def face_warmup_error() -> str | None:
    return _warmup_error


def warm_face_embedder(*, force: bool = False) -> bool:
    """Load InsightFace into memory once per process. Safe to call repeatedly."""
    global _warmed, _warmup_error

    settings = get_settings()
    provider = settings.FACE_DETECTION_PROVIDER.lower().strip()
    if provider not in {"insightface", "on"}:
        _warmed = True
        _warmup_error = None
        return True

    with _lock:
        if _warmed and not force:
            return _warmup_error is None
        try:
            embedder = get_face_embedder()
            if isinstance(embedder, InsightFaceEmbedder):
                logger.info("warming InsightFace buffalo_l (det_size=%s)", settings.FACE_DET_SIZE)
                embedder._get_app()  # noqa: SLF001 — intentional warmup
            _warmed = True
            _warmup_error = None
            logger.info("face engine warm")
            return True
        except Exception as exc:
            _warmed = True
            _warmup_error = str(exc)
            logger.exception("face engine warmup failed")
            return False


def start_background_warmup() -> None:
    """Fire-and-forget warmup so API can accept health checks during load."""
    settings = get_settings()
    if not settings.FACE_WARMUP_ON_STARTUP:
        return
    provider = settings.FACE_DETECTION_PROVIDER.lower().strip()
    if provider not in {"insightface", "on"}:
        return
    thread = threading.Thread(
        target=warm_face_embedder,
        name="face-warmup",
        daemon=True,
    )
    thread.start()
