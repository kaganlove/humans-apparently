"""Thumbnail compositor producing mobile-legible text and clean 1280x720 variants without excessive darkness."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from src.config_loader import PROJECT_ROOT, load_yaml


def _lift_thumbnail_tonality(img: Image.Image, gamma: float = 0.86, contrast: float = 1.12, color: float = 1.08) -> Image.Image:
    """Gently lift shadow/midtone clarity and crispness so subterranean geometry pops on mobile screens."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    # Smooth shadow-lifting gamma curve preserving highlight rolloff
    lifted = np.clip(arr ** gamma, 0.0, 1.0)
    out = Image.fromarray((lifted * 255.0).astype(np.uint8), mode="RGB")
    out = ImageEnhance.Contrast(out).enhance(contrast)
    out = ImageEnhance.Color(out).enhance(color)
    return out


def render_thumbnail_pair(
    raw_render_path: Path,
    dst_with_text_jpg: Path,
    dst_clean_jpg: Path,
    headline: str,
    crop_box_norm: tuple[float, float, float, float] | None = None,
) -> None:
    cfg = load_yaml("config/channel.yaml")
    fonts = cfg["typography"]["font_paths"]
    src = Image.open(raw_render_path).convert("RGB")
    if crop_box_norm is not None:
        sw, sh = src.size
        x0, y0, x1, y1 = crop_box_norm
        src = src.crop((int(sw * x0), int(sh * y0), int(sw * x1), int(sh * y1)))

    img = src.resize((1280, 720), Image.Resampling.LANCZOS)
    img = _lift_thumbnail_tonality(img)

    dst_clean_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst_clean_jpg, "JPEG", quality=94)

    rgba = img.convert("RGBA")
    # Restrained lower-left localized scrim so underground chambers remain bright & recognizable!
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(520, 720):
        t = (y - 520) / 200.0
        alpha = int(178 * (t ** 1.35))
        gdraw.line([(0, y), (1280, y)], fill=(20, 24, 28, alpha))

    comp = Image.alpha_composite(rgba, grad)
    draw = ImageDraw.Draw(comp)
    font_path = Path(fonts["sans_bold"])
    if not font_path.is_absolute():
        font_path = PROJECT_ROOT / font_path
    font = ImageFont.truetype(str(font_path), size=74) if font_path.exists() else ImageFont.load_default()

    x, y = 58, 602
    # Crisp multi-offset drop shadow + warm ivory headline + Lamplight Amber accent bar
    for dx, dy in ((0, 4), (3, 3), (-2, 2)):
        draw.text((x + dx, y + dy), headline, font=font, fill=(10, 12, 14, 235))
    draw.text((x, y), headline, font=font, fill=(248, 240, 226, 255))
    draw.rectangle([58, 584, 224, 591], fill=(216, 160, 92, 255))

    dst_with_text_jpg.parent.mkdir(parents=True, exist_ok=True)
    comp.convert("RGB").save(dst_with_text_jpg, "JPEG", quality=94)
