"""Thumbnail typography compositor producing text and clean 1280x720 variants."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.config_loader import PROJECT_ROOT, load_yaml


def render_thumbnail_pair(
    raw_render_path: Path,
    dst_with_text_jpg: Path,
    dst_clean_jpg: Path,
    headline: str,
) -> None:
    cfg = load_yaml("config/channel.yaml")
    fonts = cfg["typography"]["font_paths"]
    img = Image.open(raw_render_path).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)

    dst_clean_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst_clean_jpg, "JPEG", quality=94)

    rgba = img.convert("RGBA")
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(440, 720):
        alpha = int(195 * ((y - 440) / 280.0) ** 1.3)
        gdraw.line([(0, y), (1280, y)], fill=(25, 29, 33, alpha))

    comp = Image.alpha_composite(rgba, grad)
    draw = ImageDraw.Draw(comp)
    font_path = Path(fonts["sans_bold"])
    if not font_path.is_absolute():
        font_path = PROJECT_ROOT / font_path
    font = ImageFont.truetype(str(font_path), size=68) if font_path.exists() else ImageFont.load_default()

    # Subtle shadow + crisp warm-sand headline legible at mobile thumbnail scale
    x, y = 68, 598
    draw.text((x + 3, y + 3), headline, font=font, fill=(12, 14, 16, 230))
    draw.text((x, y), headline, font=font, fill=(242, 233, 218, 255))
    draw.rectangle([68, 582, 208, 588], fill=(216, 160, 92, 255))

    dst_with_text_jpg.parent.mkdir(parents=True, exist_ok=True)
    comp.convert("RGB").save(dst_with_text_jpg, "JPEG", quality=94)
