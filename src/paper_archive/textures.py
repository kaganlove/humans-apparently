"""Deterministic procedural paper fibers, cut-cardstock bevels, shadowbox cast shadows, and SVG rasterizer."""
from __future__ import annotations

import io
from functools import lru_cache
from typing import Tuple

import cairosvg
import numpy as np
from PIL import Image, ImageChops, ImageFilter

from .palette import PALETTE, hex_to_rgb


def svg_to_rgba(svg_text: str, width: int, height: int) -> Image.Image:
    """Rasterize an SVG string via CairoSVG to a crisp RGBA PIL Image."""
    png_bytes = cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), output_width=width, output_height=height)
    return Image.open(io.BytesIO(png_bytes)).convert("RGBA")


@lru_cache(maxsize=12)
def _paper_grain_field(width: int, height: int, seed: int = 101, laid_lines: bool = True) -> np.ndarray:
    """Generate a deterministic [-1, +1] float32 cotton-rag & laid-linen paper grain map."""
    rng = np.random.default_rng(seed)
    # Coarse pulp cloud (upsampled smoothly)
    cw, ch = max(16, width // 14), max(16, height // 14)
    coarse = Image.fromarray((rng.normal(0.5, 0.18, (ch, cw)).clip(0, 1) * 255).astype(np.uint8), mode="L")
    coarse_up = np.asarray(coarse.resize((width, height), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 - 0.5

    # Medium fiber weave
    mw, mh = max(32, width // 4), max(32, height // 4)
    med = Image.fromarray((rng.normal(0.5, 0.20, (mh, mw)).clip(0, 1) * 255).astype(np.uint8), mode="L")
    med_up = np.asarray(med.resize((width, height), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0 - 0.5

    # Fine cotton tooth
    fine = rng.normal(0.0, 0.14, (height, width)).astype(np.float32)

    field = coarse_up * 1.15 + med_up * 0.75 + fine * 0.45

    if laid_lines:
        # Subtle horizontal laid wire lines + faint vertical chain lines every 96 px
        y_idx = np.arange(height, dtype=np.float32)[:, None]
        x_idx = np.arange(width, dtype=np.float32)[None, :]
        laid = np.sin(y_idx * (2.0 * np.pi / 5.5)) * 0.055
        chain = (np.cos(x_idx * (2.0 * np.pi / 92.0)) ** 12) * 0.05
        field = field + laid - chain

    # Sparse organic rag flecks
    flecks = rng.random((height, width)) > 0.9975
    field[flecks] -= 0.42
    return np.clip(field, -1.0, 1.0)


def apply_paper_stock_grain(
    img: Image.Image,
    strength: float = 15.0,
    seed: int = 101,
    laid_lines: bool = True,
) -> Image.Image:
    """Bake tactile paper fiber texture onto all opaque/semi-opaque pixels of an RGBA layer."""
    arr = np.asarray(img, dtype=np.float32).copy()
    h, w, _ = arr.shape
    grain = _paper_grain_field(w, h, seed=seed, laid_lines=laid_lines)[:, :, None]
    mask = (arr[:, :, 3:4] > 4.0).astype(np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + grain * strength * mask, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def add_cutout_bevel_and_shadow(
    img: Image.Image,
    bevel_px: int = 2,
    bevel_color: Tuple[int, int, int] = (247, 239, 224),
    bevel_opacity: float = 0.62,
    shadow_offset: Tuple[int, int] = (8, 10),
    shadow_blur: float = 6.5,
    shadow_opacity: float = 0.44,
) -> Image.Image:
    """Add exposed cut-cardstock rim bevel on upper-left edges and soft cast shadow behind an RGBA cutout."""
    w, h = img.size
    alpha = img.getchannel("A")

    # 1. Soft shadowbox drop shadow behind the cutout
    sh_alpha = alpha.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    sh_alpha_arr = (np.asarray(sh_alpha, dtype=np.float32) * shadow_opacity).clip(0, 255).astype(np.uint8)
    shadow_layer = Image.new("RGBA", (w, h), (18, 20, 23, 0))
    sh_shifted = ImageChops.offset(Image.fromarray(sh_alpha_arr, mode="L"), shadow_offset[0], shadow_offset[1])
    # Clear wrapped edges from ImageChops.offset
    sh_np = np.asarray(sh_shifted).copy()
    dx, dy = shadow_offset
    if dx > 0:
        sh_np[:, :dx] = 0
    elif dx < 0:
        sh_np[:, dx:] = 0
    if dy > 0:
        sh_np[:dy, :] = 0
    elif dy < 0:
        sh_np[dy:, :] = 0
    shadow_layer.putalpha(Image.fromarray(sh_np, mode="L"))

    # 2. Upper-left exposed paper thickness bevel
    shifted_a = ImageChops.offset(alpha, bevel_px, bevel_px)
    sa_np = np.asarray(shifted_a, dtype=np.int16).copy()
    if bevel_px > 0:
        sa_np[:bevel_px, :] = 0
        sa_np[:, :bevel_px] = 0
    orig_a_np = np.asarray(alpha, dtype=np.int16)
    rim_np = np.clip(orig_a_np - sa_np, 0, 255).astype(np.float32) * bevel_opacity

    out = Image.alpha_composite(shadow_layer, img)
    if rim_np.max() > 2:
        rim_layer = Image.new("RGBA", (w, h), (*bevel_color, 0))
        rim_layer.putalpha(Image.fromarray(rim_np.astype(np.uint8), mode="L"))
        out = Image.alpha_composite(out, rim_layer)
    return out


def apply_screenprint_misregistration(
    img: Image.Image,
    offset_px: Tuple[int, int] = (3, -2),
    tint_hex: str = "#DFB469",
    opacity: float = 0.28,
) -> Image.Image:
    """Add subtle mid-century retro editorial screenprint rim offset for Direction C."""
    w, h = img.size
    alpha = img.getchannel("A")
    shifted = ImageChops.offset(alpha, offset_px[0], offset_px[1])
    s_np = np.asarray(shifted, dtype=np.int16).copy()
    dx, dy = offset_px
    if dx > 0:
        s_np[:, :dx] = 0
    elif dx < 0:
        s_np[:, dx:] = 0
    if dy > 0:
        s_np[:dy, :] = 0
    elif dy < 0:
        s_np[dy:, :] = 0
    orig_np = np.asarray(alpha, dtype=np.int16)
    misreg_a = (np.clip(s_np - orig_np, 0, 255).astype(np.float32) * opacity).astype(np.uint8)
    rim = Image.new("RGBA", (w, h), (*hex_to_rgb(tint_hex), 0))
    rim.putalpha(Image.fromarray(misreg_a, mode="L"))
    return Image.alpha_composite(rim, img)


@lru_cache(maxsize=6)
def build_vignette_mask(width: int, height: int, strength: float = 0.36, tint_hex: str = "#14171A") -> Image.Image:
    """Create a smooth cinematic paper-archive vignette overlay."""
    y = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    r2 = (x * 0.92) ** 2 + (y * 1.06) ** 2
    vig = np.clip((r2 - 0.36) / 1.05, 0.0, 1.0) ** 1.35
    alpha = (vig * 255.0 * strength).clip(0, 255).astype(np.uint8)
    r, g, b = hex_to_rgb(tint_hex)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = r
    rgba[:, :, 1] = g
    rgba[:, :, 2] = b
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, mode="RGBA")
