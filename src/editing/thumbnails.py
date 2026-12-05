"""V3 documentary thumbnail compositor with daylight-vs-subterranean contrast, cinema vignette, and 160x90 test output."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from src.config_loader import PROJECT_ROOT, load_yaml


def _grade_documentary_thumbnail(img: Image.Image) -> Image.Image:
    """Apply cinematic documentary grading: crisp sunlit highlights, subtle warm chamber glow, and gentle edge vignette."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    # Lift midtones while preserving deep shadow contrast in solid bedrock
    graded = np.clip(arr ** 0.88, 0.0, 1.0)
    base = Image.fromarray((graded * 255.0).astype(np.uint8), mode="RGB")

    # Subtle localized warm glow extracted from bright amber subterranean chambers (y > 28% of frame)
    warm_mask = np.maximum(0.0, (arr[:, :, 0] - 0.42) * 1.8) * np.maximum(0.0, (arr[:, :, 0] - arr[:, :, 2]) * 1.6)
    yy = np.linspace(0.0, 1.0, h)[:, None]
    sub_mask = np.clip((yy - 0.25) / 0.15, 0.0, 1.0)
    glow_rgb = np.zeros_like(arr)
    glow_rgb[:, :, 0] = warm_mask * sub_mask * 0.24
    glow_rgb[:, :, 1] = warm_mask * sub_mask * 0.14
    glow_rgb[:, :, 2] = warm_mask * sub_mask * 0.04
    glow_img = Image.fromarray((np.clip(glow_rgb, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB").filter(
        ImageFilter.GaussianBlur(radius=14)
    )

    arr_out = np.asarray(base, dtype=np.float32) / 255.0 + np.asarray(glow_img, dtype=np.float32) / 255.0

    # Gentle cinema lens edge vignette (keeps center network vivid!)
    xx = np.linspace(-1.0, 1.0, w)[None, :]
    yy_v = np.linspace(-1.0, 1.0, h)[:, None]
    r2 = (xx * 0.82) ** 2 + (yy_v * 0.88) ** 2
    vignette = np.clip(1.0 - 0.22 * (r2 ** 1.35), 0.72, 1.0)[:, :, None]
    arr_out = np.clip(arr_out * vignette, 0.0, 1.0)

    out = Image.fromarray((arr_out * 255.0).astype(np.uint8), mode="RGB")
    out = ImageEnhance.Contrast(out).enhance(1.15)
    out = ImageEnhance.Color(out).enhance(1.10)
    out = ImageEnhance.Sharpness(out).enhance(1.18)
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
    img = _grade_documentary_thumbnail(img)

    dst_clean_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst_clean_jpg, "JPEG", quality=94)

    rgba = img.convert("RGBA")
    grad = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(510, 720):
        t = (y - 510) / 210.0
        alpha = int(196 * (t ** 1.32))
        gdraw.line([(0, y), (1280, y)], fill=(15, 18, 22, alpha))

    comp = Image.alpha_composite(rgba, grad)
    draw = ImageDraw.Draw(comp)
    font_path = Path(fonts["sans_bold"])
    if not font_path.is_absolute():
        font_path = PROJECT_ROOT / font_path
    font = ImageFont.truetype(str(font_path), size=78) if font_path.exists() else ImageFont.load_default()

    x, y = 56, 598
    # Soft outer shadow halo + crisp dark stroke + warm ivory headline + Lamplight Amber rule
    for dx, dy in ((0, 5), (4, 4), (-3, 3), (0, -2)):
        draw.text((x + dx, y + dy), headline, font=font, fill=(8, 10, 12, 240))
    draw.text((x, y), headline, font=font, fill=(250, 243, 230, 255))
    draw.rectangle([56, 578, 248, 586], fill=(216, 160, 92, 255))

    final_rgb = comp.convert("RGB")
    dst_with_text_jpg.parent.mkdir(parents=True, exist_ok=True)
    final_rgb.save(dst_with_text_jpg, "JPEG", quality=94)

    # Also save 160x90 mobile-micro readability verification thumbnail alongside exports
    micro_path = dst_with_text_jpg.with_name(f"{dst_with_text_jpg.stem}_160x90.jpg")
    final_rgb.resize((160, 90), Image.Resampling.LANCZOS).save(micro_path, "JPEG", quality=95)
