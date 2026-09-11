from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont, ImageOps


def _open_rgb(data: bytes) -> Image.Image:
    """Open image, honor EXIF orientation, return RGB."""
    with Image.open(BytesIO(data)) as image:
        image = ImageOps.exif_transpose(image)
        return image.convert("RGB")


def make_web_image(data: bytes, *, max_edge: int = 3840) -> tuple[bytes, int, int]:
    """Large guest lightbox/display JPEG. Returns bytes + pixel size after resize."""
    image = _open_rgb(data)
    image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    width, height = image.size
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=92, optimize=True)
    return buffer.getvalue(), width, height


def apply_watermark(
    jpeg_bytes: bytes,
    *,
    logo_bytes: bytes | None = None,
    text: str | None = None,
) -> bytes:
    """Paste a small studio logo (or plain text fallback) in the bottom-right.

    No plates, shadows, or other chrome — photographers upload finished artwork.
    """
    with Image.open(BytesIO(jpeg_bytes)) as opened:
        base = ImageOps.exif_transpose(opened).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    short_edge = min(base.size)
    margin = max(16, short_edge // 40)

    if logo_bytes:
        with Image.open(BytesIO(logo_bytes)) as logo_opened:
            logo = ImageOps.exif_transpose(logo_opened).convert("RGBA")
        # ~12% of short edge — discreet, readable.
        target_w = max(48, int(short_edge * 0.12))
        ratio = target_w / max(logo.width, 1)
        target_h = max(24, int(logo.height * ratio))
        max_h = max(24, int(base.height * 0.10))
        if target_h > max_h:
            scale = max_h / target_h
            target_w = max(32, int(target_w * scale))
            target_h = max_h
        logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
        x = base.width - logo.width - margin
        y = base.height - logo.height - margin
        overlay.paste(logo, (x, y), logo)
    elif text:
        draw = ImageDraw.Draw(overlay)
        label = (text or "EventLens").strip()[:40]
        font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        scale = max(2, short_edge // 320)
        text_layer = Image.new("RGBA", (tw + 4, th + 4), (0, 0, 0, 0))
        text_draw = ImageDraw.Draw(text_layer)
        text_draw.text((2, 2), label, fill=(244, 240, 232, 210), font=font)
        text_layer = text_layer.resize(
            (max(1, (tw + 4) * scale), max(1, (th + 4) * scale)),
            Image.Resampling.NEAREST,
        )
        x = base.width - text_layer.width - margin
        y = base.height - text_layer.height - margin
        overlay.paste(text_layer, (x, y), text_layer)

    composed = Image.alpha_composite(base, overlay).convert("RGB")
    buffer = BytesIO()
    composed.save(buffer, format="JPEG", quality=92, optimize=True)
    return buffer.getvalue()
