from functools import lru_cache

from app.core.config import Settings, get_settings
from app.ports.email import EmailBackend
from app.ports.face_embedder import FaceEmbedder
from app.ports.rate_limit import RateLimiter
from app.ports.sms import SmsBackend
from app.ports.storage import StorageBackend
from app.ports.vector_store import VectorStore
from app.providers.email_console import ConsoleEmailBackend
from app.providers.face_hash import HashFaceEmbedder
from app.providers.face_insightface import InsightFaceEmbedder
from app.providers.face_null import NullFaceEmbedder
from app.providers.rate_limit_redis import RedisRateLimiter
from app.providers.sms_console import ConsoleSmsBackend, MemorySmsBackend
from app.providers.storage_s3 import S3StorageBackend
from app.providers.vector_qdrant import QdrantVectorStore

_KNOWN_OFF = frozenset({"off", "none", "null"})
_KNOWN_HASH = frozenset({"hash", "fake", "test"})
_KNOWN_INSIGHT = frozenset({"insightface", "on"})
_KNOWN_SMS_CONSOLE = frozenset({"console", "log", "dev"})
_KNOWN_SMS_MEMORY = frozenset({"memory", "test"})


def _build_face_embedder(settings: Settings) -> FaceEmbedder:
    provider = settings.FACE_DETECTION_PROVIDER.lower().strip()
    if provider in _KNOWN_OFF:
        return NullFaceEmbedder()
    if provider in _KNOWN_HASH:
        return HashFaceEmbedder()
    if provider in _KNOWN_INSIGHT:
        return InsightFaceEmbedder(det_size=settings.FACE_DET_SIZE)
    raise ValueError(
        f"Unknown FACE_DETECTION_PROVIDER={settings.FACE_DETECTION_PROVIDER!r}. "
        "Use off | hash | insightface."
    )


def _build_sms_backend(settings: Settings) -> SmsBackend:
    provider = settings.SMS_PROVIDER.lower().strip()
    if provider in _KNOWN_SMS_MEMORY:
        return MemorySmsBackend()
    if provider in _KNOWN_SMS_CONSOLE:
        return ConsoleSmsBackend()
    raise ValueError(
        f"Unknown SMS_PROVIDER={settings.SMS_PROVIDER!r}. Use console | memory."
    )


@lru_cache
def get_storage() -> StorageBackend:
    return S3StorageBackend(get_settings())


@lru_cache
def get_rate_limiter() -> RateLimiter:
    return RedisRateLimiter(get_settings().REDIS_URL)


@lru_cache
def get_email_backend() -> EmailBackend:
    return ConsoleEmailBackend()


@lru_cache
def get_sms_backend() -> SmsBackend:
    return _build_sms_backend(get_settings())


@lru_cache
def get_vector_store() -> VectorStore:
    return QdrantVectorStore(get_settings())


@lru_cache
def get_face_embedder() -> FaceEmbedder:
    return _build_face_embedder(get_settings())


def probe_face_provider() -> tuple[bool, str | None]:
    """Return (ok, error_message) for /meta/face without loading buffalo_l."""
    settings = get_settings()
    provider = settings.FACE_DETECTION_PROVIDER.lower().strip()
    if provider in _KNOWN_OFF | _KNOWN_HASH:
        return True, None
    if provider not in _KNOWN_INSIGHT:
        return False, f"Unknown FACE_DETECTION_PROVIDER={settings.FACE_DETECTION_PROVIDER!r}"
    try:
        import insightface  # noqa: F401
        import onnxruntime  # noqa: F401
    except Exception as exc:
        return False, str(exc)
    return True, None


def clear_provider_caches() -> None:
    get_storage.cache_clear()
    get_rate_limiter.cache_clear()
    get_email_backend.cache_clear()
    get_sms_backend.cache_clear()
    get_vector_store.cache_clear()
    get_face_embedder.cache_clear()


def build_providers(settings: Settings | None = None) -> dict[str, object]:
    """Factory helper for tests / wiring inspection."""
    s = settings or get_settings()
    return {
        "storage": S3StorageBackend(s),
        "rate_limiter": RedisRateLimiter(s.REDIS_URL),
        "email": ConsoleEmailBackend(),
        "sms": _build_sms_backend(s),
        "vector_store": QdrantVectorStore(s),
        "face_embedder": _build_face_embedder(s),
    }
