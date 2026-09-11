from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.exceptions import EventLensError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
EXTENSION_CONTENT_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def resolve_content_type(*, filename: str | None, content_type: str | None) -> str | None:
    normalized = (content_type or "").lower().strip()
    if normalized in ALLOWED_CONTENT_TYPES:
        return normalized
    extension = Path(filename or "").suffix.lower()
    return EXTENSION_CONTENT_TYPES.get(extension)


def validate_image_bytes(data: bytes, *, max_size: int, filename: str | None, content_type: str | None) -> str:
    if len(data) > max_size:
        raise EventLensError(
            f"Maximum upload size is {max_size // (1024 * 1024)} MB.",
            code="payload_too_large",
            status_code=413,
        )
    resolved = resolve_content_type(filename=filename, content_type=content_type)
    if resolved is None:
        raise EventLensError(
            "Only JPEG, PNG and WEBP images are allowed.",
            code="invalid_image_type",
            status_code=400,
        )
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
    except UnidentifiedImageError as exc:
        raise EventLensError("Invalid image.", code="invalid_image", status_code=400) from exc
    return resolved


def make_thumbnail(data: bytes, *, max_size: tuple[int, int] = (400, 400)) -> tuple[bytes, int, int]:
    with Image.open(BytesIO(data)) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        width, height = image.size
        image.thumbnail(max_size)
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=85, optimize=True)
        return buffer.getvalue(), width, height
