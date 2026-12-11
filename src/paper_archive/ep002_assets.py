"""Archive Entry 002 — The Great Emu War of 1932 (V2 Storybook Visual World & Vector Character Library).

V2 Upgrades (Permanent Channel Defaults):
- Direct native CairoSVG vector rasterization at full target pixel height (`height_px` up to 1400 px) — zero
  low-resolution raster magnification in medium shots or close-ups.
- Expressive `three_quarter` and `profile` head/torso rigs for humans and `EMU_01`, supporting independent
  eyebrow raises, eye tracking, blinks, shoulder breathing, weight shifts, bent elbows, two-arm gestures,
  and object interactions.
- Dedicated vector detail rigs (`render_emu_legs_closeup`, `wheat_in_beak` close-up munching, hand/stamp/book
  interactions) for sharp visual comedy payoffs.
- Rich multi-layered Australian Wheatbelt storybook environments (3-tier wheat fields, gnarled multi-branched
  eucalyptus gums, distant ranges & windmills, weathered farmhouses & tools, furnished settler kitchen,
  bookshelf-lined 1932 government office with inkwells & blotters, detailed Campion railway station, and
  geared 1932 rotary newspaper printing press).
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, Tuple

from PIL import Image, ImageDraw

from .palette import hex_to_rgb, load_archive_font, svg_shared_defs
from .textures import (
    add_cutout_bevel_and_shadow,
    apply_paper_stock_grain,
    build_vignette_mask,
    svg_to_rgba,
)

# Episode 002 Official Palette (Part 3 specification + harmonic storybook shading)
EP002_PALETTE: Dict[str, str] = {
    "wheat_gold": "#C5A15A",
    "wheat_bright": "#DAB973",
    "wheat_deep": "#9C7B3B",
    "wheat_umber": "#755A27",
    "australian_earth": "#B66D49",
    "earth_deep": "#8A4D31",
    "earth_light": "#CE8A67",
    "dry_eucalyptus": "#78846A",
    "eucalyptus_deep": "#535E48",
    "eucalyptus_pale": "#9DA78F",
    "dusty_olive": "#77734E",
    "olive_deep": "#565337",
    "olive_light": "#96916A",
    "emu_plumage": "#62594D",
    "emu_dark": "#453E35",
    "emu_light": "#807566",
    "emu_neck": "#3A3733",
    "parchment": "#E6D8BA",
    "parchment_sky": "#EFE4CC",
    "parchment_card": "#F4EBDA",
    "parchment_shadow": "#C7B593",
    "archive_teal": "#263B3D",
    "teal_mid": "#3B5B5E",
    "teal_pale": "#87A4A6",
    "charcoal": "#30302E",
    "ink": "#1D1D1B",
    "skin_weathered": "#D4AE8A",
    "skin_light": "#DFBE9E",
    "khaki_tunic": "#8B815C",
    "khaki_dark": "#696042",
    "shirt_cream": "#EAE0CA",
    "trouser_slate": "#4B4E4B",
    "leather_brown": "#6A442B",
    "stamp_crimson": "#8E3829",
}


def _q(val: float, step: float = 2.0) -> float:
    """Quantize continuous pose parameters for high hit-rate @lru_cache sprite reuse."""
    return round(round(val / step) * step, 2)


@lru_cache(maxsize=1)
def _master_ep002_grain() -> "np.ndarray":
    from .textures import _paper_grain_field
    return _paper_grain_field(2400, 2000, seed=202, laid_lines=True)


def _fast_sprite_grain(img: Image.Image, strength: float = 10.5, seed: int = 202) -> Image.Image:
    """Apply tactile cotton-rag paper grain in O(1) via deterministic slice of master 2400x2000 field."""
    import numpy as np
    arr = np.asarray(img, dtype=np.float32).copy()
    h, w, _ = arr.shape
    mg = _master_ep002_grain()
    if h <= mg.shape[0] and w <= mg.shape[1]:
        ox = (seed * 37) % max(1, mg.shape[1] - w)
        oy = (seed * 53) % max(1, mg.shape[0] - h)
        grain = mg[oy : oy + h, ox : ox + w, None]
    else:
        return apply_paper_stock_grain(img, strength=strength, seed=seed)
    mask = (arr[:, :, 3:4] > 4.0).astype(np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + grain * strength * mask, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@lru_cache(maxsize=8)
def ep002_frame_chrome(width: int = 1920, height: int = 1080) -> Image.Image:
    """Subtle archival paper deckle border & gentle shadowbox vignette (zero persistent text headers)."""
    vig = build_vignette_mask(width, height, strength=0.30, tint_hex="#1D1D1B").copy()
    d = ImageDraw.Draw(vig, "RGBA")
    ink = hex_to_rgb(EP002_PALETTE["charcoal"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    d.rectangle([0, 0, width - 1, height - 1], outline=(*parch, 155), width=6)
    d.rectangle([7, 7, width - 8, height - 8], outline=(*ink, 115), width=2)
    return vig


def draw_minimal_label(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int],
    text: str,
    bg_hex: str = "#263B3D",
    fg_hex: str = "#F4EBDA",
    font_size: int = 24,
) -> None:
    """Render a compact, mobile-readable archival location/date tag (used sparingly)."""
    font = load_archive_font("mono_medium", font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = xy
    pad_x, pad_y = 18, 10
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    bg = hex_to_rgb(bg_hex)
    fg = hex_to_rgb(fg_hex)
    draw.rounded_rectangle(
        [x + 4, y + 5, x + tw + pad_x * 2 + 4, y + th + pad_y * 2 + 5],
        radius=5,
        fill=(24, 24, 22, 105),
    )
    draw.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=5,
        fill=(*bg, 244),
        outline=(*ink, 255),
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - 2), text, fill=(*fg, 255), font=font)


# ===========================================================================
# CHARACTER E — EMU_01, FLOCK VARIANTS, LEGS DETAIL, STRIPED CHICKS & RABBITS
# ===========================================================================
@lru_cache(maxsize=640)
def _render_emu_cached(
    height_px: int,
    facing: int,
    is_emu01: bool,
    pose_mode: str,  # "stand" | "walk" | "run" | "peck" | "alert"
    stride_q: float,
    head_tilt_q: float,
    pupil_q: float,
    blink_q: float,
    plumage_variant: int,
    view_angle: str,  # "profile" | "three_quarter"
    wheat_in_beak: bool,
) -> Image.Image:
    """Render a native-resolution vector Paper Archive cutout emu (`Dromaius novaehollandiae`)."""
    ink = EP002_PALETTE["ink"]
    plum_main = ["#62594D", "#6B6153", "#585045"][plumage_variant % 3]
    plum_dark = ["#453E35", "#4D453B", "#3D372F"][plumage_variant % 3]
    plum_hi = ["#867A6A", "#908372", "#7A6F60"][plumage_variant % 3]
    neck_col = EP002_PALETTE["emu_neck"]
    leg_col = "#544C42"

    W, H = 430, 470
    ph = stride_q

    if pose_mode == "run":
        body_y = 246 + 9.0 * math.sin(ph * 2.0)
        body_rot = 8.5 + 2.0 * math.cos(ph * 2.0)
        a1 = 46.0 * math.sin(ph)
        k1 = 38.0 * max(0.0, -math.cos(ph))
        a2 = -46.0 * math.sin(ph)
        k2 = 38.0 * max(0.0, math.cos(ph))
        hx, hy = 320.0 + 7.0 * math.cos(ph * 2.0), 146.0 + 7.0 * math.sin(ph * 2.0)
    elif pose_mode == "walk":
        body_y = 249 + 5.0 * abs(math.sin(ph))
        body_rot = 2.5 + 1.2 * math.sin(ph)
        a1 = 24.0 * math.sin(ph)
        k1 = 20.0 * max(0.0, -math.cos(ph))
        a2 = -24.0 * math.sin(ph)
        k2 = 20.0 * max(0.0, math.cos(ph))
        # Natural avian head-bob counterbalancing stride
        hx, hy = 280.0 + 8.0 * math.sin(ph), 96.0 + 3.0 * math.cos(ph * 2.0)
    elif pose_mode == "peck":
        dip = 0.5 - 0.5 * math.cos(ph)
        body_y = 252.0
        body_rot = 11.0 * dip
        a1, k1, a2, k2 = 6.0, 3.0, -7.0, 4.0
        hx = 280.0 + 52.0 * dip
        hy = 98.0 + 238.0 * dip
    elif pose_mode == "alert":
        body_y = 246.0
        body_rot = -3.0
        a1, k1, a2, k2 = 5.0, 2.0, -6.0, 2.0
        hx, hy = 268.0, 74.0
    else:  # "stand"
        body_y = 250.0
        body_rot = 0.0
        a1, k1, a2, k2 = 5.0, 2.0, -6.0, 3.0
        hx, hy = 274.0, 92.0

    def _leg_svg(hip_x: float, hip_y: float, thigh_deg: float, shin_deg: float, tint: str) -> str:
        t_rad = math.radians(thigh_deg)
        kx = hip_x + 74.0 * math.sin(t_rad)
        ky = hip_y + 74.0 * math.cos(t_rad)
        s_rad = math.radians(thigh_deg - 16.0 - shin_deg * 0.75)
        ax = kx + 76.0 * math.sin(s_rad)
        ay = min(434.0, ky + 76.0 * math.cos(s_rad))
        fx = ax + 14.0
        fy = min(440.0, ay + 12.0)
        toe_lift = -4.0 if shin_deg > 12.0 else 0.0
        return f"""
        <g stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
          <path d="M {hip_x-15:.1f} {hip_y:.1f} Q {(hip_x+kx)/2 - 13:.1f} {(hip_y+ky)/2:.1f}, {kx:.1f} {ky:.1f}"
                stroke="{plum_dark}" stroke-width="20" fill="none"/>
          <path d="M {hip_x:.1f} {hip_y:.1f} L {kx:.1f} {ky:.1f}" stroke="{tint}" stroke-width="10.5"/>
          <line x1="{kx:.1f}" y1="{ky:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" stroke="{ink}" stroke-width="11.5"/>
          <line x1="{kx:.1f}" y1="{ky:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" stroke="{tint}" stroke-width="8.0"/>
          <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{fx:.1f}" y2="{fy:.1f}" stroke="{ink}" stroke-width="10.5"/>
          <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{fx:.1f}" y2="{fy:.1f}" stroke="{tint}" stroke-width="7.0"/>
          <!-- Three clawed forward-facing toes -->
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+29:.1f}" y2="{fy+toe_lift:.1f}" stroke="{tint}" stroke-width="5.8"/>
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+23:.1f}" y2="{fy-6+toe_lift:.1f}" stroke="{tint}" stroke-width="4.6"/>
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+21:.1f}" y2="{fy+5+toe_lift:.1f}" stroke="{tint}" stroke-width="4.6"/>
        </g>"""

    back_leg = _leg_svg(178.0, body_y + 38.0, a2, k2, "#433C33")
    front_leg = _leg_svg(196.0, body_y + 40.0, a1, k1, leg_col)

    nx0, ny0 = 238.0, body_y - 18.0
    ctrl1_x, ctrl1_y = nx0 + 38.0, ny0 - 26.0
    ctrl2_x, ctrl2_y = hx - 22.0, (ny0 + hy) * 0.52

    if is_emu01:
        tuft_svg = f"""
        <path d="M -7 -18 Q -16 -37, -26 -33 Q -15 -25, -11 -15" fill="{plum_dark}" stroke="{ink}" stroke-width="2.2"/>
        <path d="M 1 -19 Q -3 -41, -12 -43 Q -4 -30, -3 -17" fill="{plum_main}" stroke="{ink}" stroke-width="2.2"/>
        <path d="M 7 -17 Q 13 -31, 20 -28" fill="none" stroke="{ink}" stroke-width="2.1" stroke-linecap="round"/>
        """
    else:
        tuft_svg = f"""<path d="M -4 -17 Q -8 -26, -12 -24" fill="none" stroke="{ink}" stroke-width="2.0"/>"""

    lid_h = max(0.0, min(11.0, blink_q))

    wheat_sprig_svg = ""
    if wheat_in_beak:
        wheat_sprig_svg = f"""
        <g transform="translate(34, 2) rotate(14)">
          <path d="M -6 0 Q 22 -4, 52 10" fill="none" stroke="#8C6B2E" stroke-width="2.8" stroke-linecap="round"/>
          <ellipse cx="28" cy="-1" rx="9" ry="4.5" transform="rotate(8 28 -1)" fill="#DAB973" stroke="{ink}" stroke-width="1.6"/>
          <ellipse cx="41" cy="4" rx="9" ry="4.5" transform="rotate(14 41 4)" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>
          <ellipse cx="18" cy="-2" rx="7" ry="3.8" fill="#DAB973" stroke="{ink}" stroke-width="1.5"/>
          <line x1="48" y1="6" x2="66" y2="14" stroke="{ink}" stroke-width="1.3"/>
        </g>"""

    if view_angle == "three_quarter":
        head_svg = f"""
        <g transform="translate({hx:.1f}, {hy:.1f}) rotate({head_tilt_q:.1f})">
          {tuft_svg}
          <ellipse cx="0" cy="0" rx="22" ry="18" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
          <!-- Far eye (three-quarter gaze!) -->
          <circle cx="15" cy="-3.5" r="5.2" fill="#D89B3C" stroke="{ink}" stroke-width="1.7"/>
          <circle cx="{15.4 + pupil_q*0.8:.1f}" cy="-3.3" r="2.3" fill="{ink}"/>
          <rect x="9.5" y="-10" width="12" height="{3.4 + lid_h*0.9:.1f}" rx="1.2" fill="{neck_col}"/>
          <line x1="10" y1="{-6.4 + lid_h*0.9:.1f}" x2="21" y2="{-5.4 + lid_h*0.8:.1f}" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>
          <!-- Foreshortened three-quarter ratite beak -->
          <path d="M 6 -3 L 36 2 L 6 8 Q 2 3, 6 -3 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          <line x1="8" y1="2.8" x2="34" y2="2.4" stroke="{ink}" stroke-width="1.6"/>
          {wheat_sprig_svg}
          <!-- Near eye with intense unimpressed brow ridge -->
          <circle cx="-3" cy="-3" r="6.6" fill="#D89B3C" stroke="{ink}" stroke-width="1.9"/>
          <circle cx="{-2.2 + pupil_q:.1f}" cy="-2.8" r="2.9" fill="{ink}"/>
          <circle cx="{-3.6 + pupil_q*0.5:.1f}" cy="-4.3" r="1.2" fill="#F6EFE0"/>
          <rect x="-11" y="-10.5" width="16.5" height="{3.8 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
          <line x1="-11" y1="{-6.6 + lid_h:.1f}" x2="6" y2="{-5.2 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.6" stroke-linecap="round"/>
        </g>"""
    else:
        head_svg = f"""
        <g transform="translate({hx:.1f}, {hy:.1f}) rotate({head_tilt_q:.1f})">
          {tuft_svg}
          <ellipse cx="0" cy="0" rx="21" ry="16.5" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
          <path d="M 16 -5.5 L 46 0.5 L 16 4.5 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.3" stroke-linejoin="round"/>
          <path d="M 16 3.0 L 43 3.5 L 16 7.5 Z" fill="#22201E" stroke="{ink}" stroke-width="2.1" stroke-linejoin="round"/>
          {wheat_sprig_svg}
          <circle cx="5" cy="-3" r="6.4" fill="#D89B3C" stroke="{ink}" stroke-width="1.8"/>
          <circle cx="{5.5 + pupil_q:.1f}" cy="-2.8" r="2.8" fill="{ink}"/>
          <circle cx="{4.2 + pupil_q*0.5:.1f}" cy="-4.2" r="1.1" fill="#F6EFE0"/>
          <rect x="-2.5" y="-10.2" width="15.5" height="{3.7 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
          <line x1="-2.5" y1="{-6.4 + lid_h:.1f}" x2="14" y2="{-5.2 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.5" stroke-linecap="round"/>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <!-- Subtle grounded foot contact shadow -->
      <ellipse cx="194" cy="442" rx="68" ry="10" fill="#1D1D1B" fill-opacity="0.22"/>
      {back_leg}

      <!-- Long dark feathered S-neck with pale blue-grey bare skin mottling -->
      <path d="M {nx0:.1f} {ny0:.1f} C {ctrl1_x:.1f} {ctrl1_y:.1f}, {ctrl2_x:.1f} {ctrl2_y:.1f}, {hx:.1f} {hy:.1f}"
            fill="none" stroke="{ink}" stroke-width="28" stroke-linecap="round"/>
      <path d="M {nx0:.1f} {ny0:.1f} C {ctrl1_x:.1f} {ctrl1_y:.1f}, {ctrl2_x:.1f} {ctrl2_y:.1f}, {hx:.1f} {hy:.1f}"
            fill="none" stroke="{neck_col}" stroke-width="22" stroke-linecap="round"/>
      <path d="M {nx0+10:.1f} {ny0-18:.1f} C {ctrl1_x+2:.1f} {ctrl1_y-12:.1f}, {ctrl2_x+2:.1f} {ctrl2_y:.1f}, {hx-2:.1f} {hy+14:.1f}"
            fill="none" stroke="#758586" stroke-width="6.0" stroke-opacity="0.58" stroke-linecap="round"/>
      <!-- Shaggy ruff at base of neck -->
      <path d="M {nx0-12:.1f} {ny0+8:.1f} Q {nx0+8:.1f} {ny0-6:.1f}, {nx0+18:.1f} {ny0+14:.1f}"
            fill="{plum_dark}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Shaggy multi-tiered gray-brown body -->
      <g transform="translate(177, {body_y:.1f}) rotate({body_rot:.1f})">
        <path d="M -98 -6 Q -132 24, -124 62 Q -100 48, -86 62 Q -68 46, -54 56 Z"
              fill="{plum_dark}" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M -94 4 C -98 -56, -22 -76, 40 -54 C 80 -38, 88 6, 64 38 C 34 62, -58 60, -94 22 Z"
              fill="{plum_main}" stroke="{ink}" stroke-width="3.2"/>
        <path d="M -88 4 C -92 -50, -20 -70, 38 -50 C 74 -34, 80 4, 58 32"
              fill="url(#hatch30)" opacity="0.46"/>
        <!-- Rich overlapping shaggy feather tiers -->
        <path d="M -68 -34 Q -38 -16, -58 16 M -36 -48 Q -6 -24, -26 16 M 0 -46 Q 28 -22, 8 18 M 28 -36 Q 52 -16, 36 18"
              fill="none" stroke="{plum_dark}" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M -50 -20 Q -22 -2, -40 28 M -14 -28 Q 12 -6, -4 26 M 18 -22 Q 40 -4, 24 24"
              fill="none" stroke="{plum_hi}" stroke-width="2.5" stroke-linecap="round"/>
        <path d="M -76 18 Q -58 42, -70 54 M -42 26 Q -26 48, -36 58 M -8 28 Q 8 48, 0 58"
              fill="none" stroke="{plum_dark}" stroke-width="2.6" stroke-linecap="round"/>
        <!-- Small vestigial wing -->
        <path d="M -10 -12 Q 24 -6, 16 19 Q -4 15, -14 2 Z"
              fill="{plum_dark}" stroke="{ink}" stroke-width="2.4"/>
      </g>

      {front_leg}
      {head_svg}
    </svg>"""

    # Direct native vector rasterization at target height_px (zero low-res magnification!)
    out_h = max(32, int(height_px))
    out_w = max(28, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = _fast_sprite_grain(rgba, strength=10.5, seed=202 + plumage_variant)
    b_px = 3 if out_h >= 650 else 2
    return add_cutout_bevel_and_shadow(rgba, bevel_px=b_px, shadow_offset=(6, 8), shadow_blur=5.0, shadow_opacity=0.38)


def render_emu(
    height_px: int = 380,
    facing: int = 1,
    is_emu01: bool = True,
    pose_mode: str = "stand",
    stride_phase: float = 0.0,
    head_tilt: float = 0.0,
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
    plumage_variant: int = 0,
    view_angle: str = "profile",
    wheat_in_beak: bool = False,
) -> Image.Image:
    wrapped_phase = (stride_phase % (2.0 * math.pi)) if pose_mode in ("walk", "run", "peck") else 0.0
    return _render_emu_cached(
        int(height_px),
        1 if facing >= 0 else -1,
        bool(is_emu01),
        pose_mode,
        _q(wrapped_phase, 0.3927),
        _q(head_tilt, 2.0),
        _q(max(-2.5, min(2.5, pupil_dx)), 0.5),
        _q(max(0.0, min(10.0, lid_drop)), 1.0),
        int(plumage_variant) % 3,
        view_angle if view_angle in ("profile", "three_quarter") else "profile",
        bool(wheat_in_beak),
    )


@lru_cache(maxsize=160)
def render_emu_wheat_head(
    height_px: int = 240,
    facing: int = 1,
    is_emu01: bool = True,
    head_tilt: float = 0.0,
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
    view_angle: str = "three_quarter",
    wheat_in_beak: bool = False,
) -> Image.Image:
    """Native-resolution vector emu neck & head emerging from golden bearded wheat."""
    ink = EP002_PALETTE["ink"]
    neck_col = EP002_PALETTE["emu_neck"]
    plum_dark = EP002_PALETTE["emu_dark"]
    plum_main = EP002_PALETTE["emu_plumage"]
    W, H = 210, 260
    tuft = (
        f'<path d="M -7 -18 Q -16 -37, -26 -33 Q -15 -25, -10 -15" fill="{plum_dark}" stroke="{ink}" stroke-width="2.2"/>'
        f'<path d="M 1 -19 Q -3 -41, -12 -43 Q -4 -29, -3 -17" fill="{plum_main}" stroke="{ink}" stroke-width="2.2"/>'
        f'<path d="M 7 -17 Q 13 -30, 19 -28" fill="none" stroke="{ink}" stroke-width="2.0" stroke-linecap="round"/>'
        if is_emu01
        else f'<path d="M -4 -17 Q -8 -26, -13 -24" fill="none" stroke="{ink}" stroke-width="2.0"/>'
    )
    lid_h = max(0.0, min(10.0, _q(lid_drop, 1.0)))
    pq = _q(max(-2.5, min(2.5, pupil_dx)), 0.5)
    tq = _q(head_tilt, 2.0)
    sprig = (
        f'<g transform="translate(32, 3) rotate(12)">'
        f'<path d="M -4 0 Q 24 -4, 54 10" fill="none" stroke="#8C6B2E" stroke-width="2.8"/>'
        f'<ellipse cx="28" cy="0" rx="9" ry="4.5" fill="#DAB973" stroke="{ink}" stroke-width="1.6"/>'
        f'<ellipse cx="42" cy="5" rx="9" ry="4.5" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>'
        f'</g>'
        if wheat_in_beak
        else ""
    )
    if view_angle == "three_quarter":
        head_g = f"""
        <g transform="translate(102, 72) rotate({tq:.1f})">
          {tuft}
          <ellipse cx="0" cy="0" rx="23" ry="18.5" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="16" cy="-3.5" r="5.4" fill="#D89B3C" stroke="{ink}" stroke-width="1.7"/>
          <circle cx="{16.3 + pq*0.8:.1f}" cy="-3.3" r="2.4" fill="{ink}"/>
          <rect x="10" y="-10" width="12.5" height="{3.4 + lid_h*0.9:.1f}" rx="1.2" fill="{neck_col}"/>
          <line x1="10.5" y1="{-6.4 + lid_h*0.9:.1f}" x2="22" y2="{-5.4 + lid_h*0.8:.1f}" stroke="{ink}" stroke-width="2.2"/>
          <path d="M 6 -3 L 38 2 L 6 8.5 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          {sprig}
          <circle cx="-3" cy="-3" r="6.8" fill="#D89B3C" stroke="{ink}" stroke-width="1.9"/>
          <circle cx="{-2.2 + pq:.1f}" cy="-2.8" r="3.0" fill="{ink}"/>
          <circle cx="{-3.6 + pq*0.5:.1f}" cy="-4.3" r="1.2" fill="#F6EFE0"/>
          <rect x="-11.5" y="-10.8" width="17" height="{3.9 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
          <line x1="-11.5" y1="{-6.7 + lid_h:.1f}" x2="6" y2="{-5.3 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.6" stroke-linecap="round"/>
        </g>"""
    else:
        head_g = f"""
        <g transform="translate(102, 72) rotate({tq:.1f})">
          {tuft}
          <ellipse cx="0" cy="0" rx="22" ry="17" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
          <path d="M 17 -5 L 49 1 L 17 7 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          {sprig}
          <circle cx="5" cy="-3" r="6.6" fill="#D89B3C" stroke="{ink}" stroke-width="1.8"/>
          <circle cx="{5.5 + pq:.1f}" cy="-2.8" r="2.9" fill="{ink}"/>
          <rect x="-3" y="-10.5" width="16" height="{3.8 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
          <line x1="-3" y1="{-6.6 + lid_h:.1f}" x2="14" y2="{-5.4 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.5" stroke-linecap="round"/>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <path d="M 88 242 C 85 186, 94 132, 100 76" fill="none" stroke="{ink}" stroke-width="32" stroke-linecap="round"/>
      <path d="M 88 242 C 85 186, 94 132, 100 76" fill="none" stroke="{neck_col}" stroke-width="26" stroke-linecap="round"/>
      <path d="M 93 218 C 91 174, 98 130, 102 92" fill="none" stroke="#758586" stroke-width="6" stroke-opacity="0.55" stroke-linecap="round"/>
      {head_g}
      <!-- Foreground golden bearded wheat clump masking neck emergence -->
      <path d="M 24 252 Q 92 222, 158 252 Z" fill="#C5A15A" stroke="{ink}" stroke-width="2.3"/>
      <line x1="48" y1="250" x2="38" y2="202" stroke="#85672E" stroke-width="2.8"/>
      <ellipse cx="37" cy="195" rx="5.5" ry="14" transform="rotate(-10 37 195)" fill="#DAB973" stroke="{ink}" stroke-width="1.6"/>
      <line x1="74" y1="250" x2="72" y2="196" stroke="#85672E" stroke-width="2.8"/>
      <ellipse cx="72" cy="188" rx="5.5" ry="14" fill="#DAB973" stroke="{ink}" stroke-width="1.6"/>
      <line x1="102" y1="250" x2="106" y2="199" stroke="#85672E" stroke-width="2.8"/>
      <ellipse cx="107" cy="192" rx="5.5" ry="14" transform="rotate(8 107 192)" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>
      <line x1="128" y1="250" x2="138" y2="204" stroke="#85672E" stroke-width="2.8"/>
      <ellipse cx="139" cy="197" rx="5.5" ry="13" transform="rotate(14 139 197)" fill="#DAB973" stroke="{ink}" stroke-width="1.6"/>
    </svg>"""
    out_h = max(32, int(height_px))
    out_w = max(24, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = _fast_sprite_grain(rgba, strength=10.0, seed=219)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=2, shadow_offset=(5, 7), shadow_blur=4.5, shadow_opacity=0.36)


@lru_cache(maxsize=96)
def render_emu_closeup_portrait(
    height_px: int = 800,
    facing: int = -1,
    is_emu01: bool = True,
    wheat_in_beak: bool = True,
    head_tilt: float = 0.0,
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
) -> Image.Image:
    """High-detail vector 3/4 head-and-neck close-up portrait of EMU_01 (fills 60-75% of 1080p frame)."""
    ink = EP002_PALETTE["ink"]
    W, H = 560, 720
    tq = _q(head_tilt, 1.5)
    pq = _q(max(-2.5, min(2.5, pupil_dx)), 0.5)
    lid_h = max(0.0, min(28.0, _q(lid_drop, 1.0) * 2.8))

    tuft_svg = (
        f'<path d="M 18 -72 Q 52 -152, 92 -138 Q 54 -105, 36 -66" fill="#322D28" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M -8 -78 Q 14 -172, 52 -178 Q 18 -122, 12 -72" fill="#5A5146" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M -32 -70 Q -52 -132, -84 -120 Q -48 -96, -24 -64" fill="#453E35" stroke="{ink}" stroke-width="5.0"/>'
        if is_emu01
        else f'<path d="M 12 -72 Q 32 -118, 56 -108" fill="none" stroke="{ink}" stroke-width="5.0"/>'
    )
    sprig_svg = (
        f'<g transform="translate(-148, 22) rotate(-14)">'
        f'<path d="M 35 -4 Q -45 -8, -118 28" fill="none" stroke="#8C6A2D" stroke-width="7.5" stroke-linecap="round"/>'
        f'<ellipse cx="-48" cy="2" rx="22" ry="11" transform="rotate(-12 -48 2)" fill="#F0CE7D" stroke="{ink}" stroke-width="3.6"/>'
        f'<ellipse cx="-82" cy="14" rx="22" ry="11" transform="rotate(-18 -82 14)" fill="#DAB973" stroke="{ink}" stroke-width="3.6"/>'
        f'<ellipse cx="-20" cy="-2" rx="18" ry="9.5" fill="#F0CE7D" stroke="{ink}" stroke-width="3.4"/>'
        f'<line x1="-102" y1="21" x2="-142" y2="38" stroke="{ink}" stroke-width="2.8"/>'
        f'<line x1="-96" y1="12" x2="-136" y2="22" stroke="{ink}" stroke-width="2.5"/>'
        f'</g>'
        if wheat_in_beak
        else ""
    )

    # Canonical SVG faces LEFT (facing == -1); flipped horizontally when facing == +1
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <!-- Thick shaggy feathered neck & chest curving up from lower frame -->
      <path d="M 455 740 C 425 560, 380 415, 340 250" fill="none" stroke="{ink}" stroke-width="148" stroke-linecap="round"/>
      <path d="M 455 740 C 425 560, 380 415, 340 250" fill="none" stroke="#423C35" stroke-width="132" stroke-linecap="round"/>
      <path d="M 470 740 C 445 585, 405 455, 365 305" fill="none" stroke="#62594D" stroke-width="88" stroke-linecap="round"/>
      <path d="M 385 570 C 365 465, 345 370, 325 285" fill="none" stroke="#7B8C8D" stroke-width="26" stroke-opacity="0.58" stroke-linecap="round"/>
      <path d="M 355 375 Q 395 420, 370 475 M 385 455 Q 435 505, 405 565 M 415 545 Q 470 605, 435 675 M 315 440 Q 285 495, 315 545"
            fill="none" stroke="#2B2723" stroke-width="6.5" stroke-linecap="round"/>
      <path d="M 372 415 Q 412 458, 392 512 M 405 505 Q 452 552, 428 612"
            fill="none" stroke="#8A7E6E" stroke-width="4.5" stroke-linecap="round"/>

      <!-- Large Dramatic 3/4 Emu Head -->
      <g transform="translate(310, 225) rotate({-3.0 + tq:.1f})">
        {tuft_svg}
        <ellipse cx="0" cy="0" rx="102" ry="82" fill="#36332F" stroke="{ink}" stroke-width="7.0"/>
        <ellipse cx="8" cy="6" rx="88" ry="68" fill="url(#hatch30)" opacity="0.36"/>

        <!-- Far Eye -->
        <circle cx="-74" cy="-14" r="23" fill="#E3A339" stroke="{ink}" stroke-width="5.0"/>
        <circle cx="{-78 + pq*2.2:.1f}" cy="-13" r="10.5" fill="{ink}"/>
        <circle cx="{-82 + pq*1.2:.1f}" cy="-19" r="4.2" fill="#FAF3E3"/>
        <rect x="-100" y="-44" width="52" height="{14.0 + lid_h*0.85:.1f}" rx="3" fill="#36332F"/>
        <line x1="-100" y1="{-32 + lid_h*0.85:.1f}" x2="-50" y2="{-22 + lid_h*0.75:.1f}" stroke="{ink}" stroke-width="6.2" stroke-linecap="round"/>

        {sprig_svg}

        <!-- Strong Sculpted 3/4 Ratite Beak -->
        <path d="M -38 -12 L -186 10 L -38 24 Q -22 8, -38 -12 Z" fill="#272523" stroke="{ink}" stroke-width="6.5" stroke-linejoin="round"/>
        <path d="M -38 20 L -174 18 L -38 38 Z" fill="#1E1C1A" stroke="{ink}" stroke-width="5.8" stroke-linejoin="round"/>
        <line x1="-42" y1="15" x2="-178" y2="14" stroke="{ink}" stroke-width="4.2"/>
        <ellipse cx="-95" cy="4" rx="8" ry="3.2" fill="{ink}"/>

        <!-- Near Eye: Piercing Unimpressed Amber-Gold Gaze + Heavy Brow Ridge -->
        <circle cx="14" cy="-14" r="30" fill="#E9A83B" stroke="{ink}" stroke-width="5.8"/>
        <circle cx="14" cy="-14" r="23" fill="none" stroke="#B8761E" stroke-width="4.0"/>
        <circle cx="{6 + pq*3.0:.1f}" cy="-13" r="13.5" fill="{ink}"/>
        <circle cx="{0 + pq*1.5:.1f}" cy="-21" r="5.5" fill="#FFF8EA"/>
        <circle cx="{13 + pq*1.5:.1f}" cy="-7" r="2.6" fill="#FFF8EA"/>
        <rect x="-26" y="-48" width="76" height="{20.0 + lid_h:.1f}" rx="4" fill="#36332F"/>
        <line x1="-26" y1="{-27 + lid_h:.1f}" x2="49" y2="{-17 + lid_h*0.88:.1f}" stroke="{ink}" stroke-width="7.6" stroke-linecap="round"/>
      </g>
    </svg>"""
    out_h = max(120, int(height_px))
    out_w = max(96, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing > 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = _fast_sprite_grain(rgba, strength=11.0, seed=277)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=4, shadow_offset=(-8 if facing < 0 else 8, 10), shadow_blur=7.0, shadow_opacity=0.45)


@lru_cache(maxsize=48)
def render_emu_legs_closeup(height_px: int = 980, step_q: float = 0.0) -> Image.Image:
    """Dedicated high-detail vector close-up of EMU_01's scaly legs & 3 clawed toes ('arrived with legs')."""
    ink = EP002_PALETTE["ink"]
    W, H = 680, 620
    sq = _q(step_q, 0.35)
    lift = max(0.0, math.sin(sq)) * 34.0
    fwd = math.sin(sq) * 58.0
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <!-- Upper shaggy plumage flank bleeding cleanly off the top edge of frame -->
      <path d="M 55 -45 L 605 -45 C 585 95, 495 128, 330 128 C 165 128, 80 92, 55 -45 Z" fill="#62594D" stroke="{ink}" stroke-width="4.2"/>
      <path d="M 125 6 Q 175 82, 160 124 M 235 12 Q 280 96, 262 136 M 355 14 Q 395 98, 378 138 M 470 10 Q 510 86, 490 124"
            fill="none" stroke="#453E35" stroke-width="6.0" stroke-linecap="round"/>

      <!-- Ground contact shadows -->
      <ellipse cx="265" cy="542" rx="105" ry="18" fill="#1D1D1B" fill-opacity="0.26"/>
      <ellipse cx="{415 + fwd:.1f}" cy="552" rx="{95 - lift*0.7:.1f}" ry="16" fill="#1D1D1B" fill-opacity="0.24"/>

      <!-- Planted back leg (left) -->
      <g stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 255 88 L 222 262 L 252 515" fill="none" stroke="{ink}" stroke-width="38"/>
        <path d="M 255 88 L 222 262 L 252 515" fill="none" stroke="#463F36" stroke-width="28"/>
        <!-- Three spread scaly forward toes -->
        <path d="M 252 515 L 358 532" stroke="{ink}" stroke-width="24"/>
        <path d="M 252 515 L 358 532" stroke="#463F36" stroke-width="16"/>
        <polygon points="356,526 382,535 355,539" fill="#1D1D1B"/>
        <path d="M 252 515 L 332 505" stroke="#463F36" stroke-width="13"/>
        <path d="M 252 515 L 325 552" stroke="#463F36" stroke-width="13"/>
      </g>

      <!-- Stepping front leg (right) with visible scaly scutes & flexing 3 toes -->
      <g stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 385 88 Q 370 165, 355 252" fill="none" stroke="#453E35" stroke-width="54"/>
        <path d="M 382 96 L 352 256 L {395 + fwd:.1f} {522 - lift:.1f}" fill="none" stroke="{ink}" stroke-width="40"/>
        <path d="M 382 96 L 352 256 L {395 + fwd:.1f} {522 - lift:.1f}" fill="none" stroke="#5A5146" stroke-width="30"/>
        <!-- Tarsal scute scale lines -->
        {''.join(f'<line x1="{356 + i*3 + fwd*i*0.07:.1f}" y1="{282 + i*22 - lift*i*0.08:.1f}" x2="{374 + i*3 + fwd*i*0.07:.1f}" y2="{280 + i*22 - lift*i*0.08:.1f}" stroke="{ink}" stroke-width="2.4"/>' for i in range(10))}
        <!-- Three powerful forward toes -->
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {486 + fwd:.1f} {512 - lift*0.6:.1f}" stroke="{ink}" stroke-width="22"/>
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {486 + fwd:.1f} {512 - lift*0.6:.1f}" stroke="#5A5146" stroke-width="14"/>
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {512 + fwd:.1f} {538 - lift*0.5:.1f}" stroke="{ink}" stroke-width="26"/>
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {512 + fwd:.1f} {538 - lift*0.5:.1f}" stroke="#5A5146" stroke-width="17"/>
        <polygon points="{510+fwd:.1f},{531-lift*0.5:.1f} {538+fwd:.1f},{541-lift*0.5:.1f} {508+fwd:.1f},{546-lift*0.5:.1f}" fill="#1D1D1B"/>
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {475 + fwd:.1f} {564 - lift*0.4:.1f}" stroke="{ink}" stroke-width="22"/>
        <path d="M {395 + fwd:.1f} {522 - lift:.1f} L {475 + fwd:.1f} {564 - lift*0.4:.1f}" stroke="#5A5146" stroke-width="14"/>
      </g>
    </svg>"""
    out_h = max(64, int(height_px))
    out_w = max(64, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    rgba = _fast_sprite_grain(rgba, strength=11.0, seed=221)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=3, shadow_offset=(7, 9), shadow_blur=5.5, shadow_opacity=0.40)


@lru_cache(maxsize=96)
def _render_emu_chick_cached(height_px: int, facing: int, stride_q: float) -> Image.Image:
    """Native-resolution vector longitudinally striped cream-and-brown emu chick."""
    ink = EP002_PALETTE["ink"]
    W, H = 180, 190
    s1 = 13.0 * math.sin(stride_q)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <ellipse cx="90" cy="178" rx="28" ry="6" fill="#1D1D1B" fill-opacity="0.22"/>
      <line x1="82" y1="122" x2="{78 - s1:.1f}" y2="176" stroke="#4D463D" stroke-width="6.0" stroke-linecap="round"/>
      <line x1="{78 - s1:.1f}" y1="176" x2="{93 - s1:.1f}" y2="176" stroke="{ink}" stroke-width="4.8" stroke-linecap="round"/>
      <line x1="94" y1="122" x2="{96 + s1:.1f}" y2="176" stroke="#5A5248" stroke-width="6.0" stroke-linecap="round"/>
      <line x1="{96 + s1:.1f}" y1="176" x2="{111 + s1:.1f}" y2="176" stroke="{ink}" stroke-width="4.8" stroke-linecap="round"/>
      <path d="M 98 102 Q 112 74, 114 52" fill="none" stroke="{ink}" stroke-width="20" stroke-linecap="round"/>
      <path d="M 98 102 Q 112 74, 114 52" fill="none" stroke="#DFD2B7" stroke-width="15" stroke-linecap="round"/>
      <ellipse cx="82" cy="108" rx="35" ry="25" fill="#DFD2B7" stroke="{ink}" stroke-width="2.8"/>
      <path d="M 54 101 Q 82 93, 110 101 M 52 110 Q 82 103, 108 111 M 58 119 Q 82 114, 104 119"
            fill="none" stroke="#4A4035" stroke-width="3.8" stroke-linecap="round"/>
      <circle cx="115" cy="48" r="13" fill="#DFD2B7" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 105 41 Q 115 38, 124 42" fill="none" stroke="#4A4035" stroke-width="3.0"/>
      <polygon points="126,45 142,49 126,53" fill="#302E2B" stroke="{ink}" stroke-width="2.0"/>
      <circle cx="118" cy="47" r="3.1" fill="{ink}"/>
      <circle cx="117" cy="46" r="1.0" fill="#F4EBDA"/>
    </svg>"""
    out_h = max(24, int(height_px))
    out_w = max(22, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return add_cutout_bevel_and_shadow(_fast_sprite_grain(rgba, strength=9.0, seed=225), bevel_px=2)


def render_emu_chick(height_px: int = 155, facing: int = 1, stride_q: float = 0.0) -> Image.Image:
    return _render_emu_chick_cached(int(height_px), 1 if facing >= 0 else -1, _q(stride_q % (2.0 * math.pi), 0.45))


@lru_cache(maxsize=64)
def render_rabbit(height_px: int = 135, facing: int = 1, pose: str = "pause", ear_tilt: float = 0.0) -> Image.Image:
    """Native-resolution vector Paper Archive wild rabbit cutout for Shots 03F, 03G & 03H."""
    ink = EP002_PALETTE["ink"]
    fur = "#8A7B67"
    fur_hi = "#B7A890"
    W, H = 175, 155
    et = _q(ear_tilt, 3.0)
    hop_y = -15.0 if pose == "hop" else 0.0
    body_rot = -12.0 if pose == "hop" else 0.0
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <ellipse cx="84" cy="134" rx="44" ry="8" fill="#1D1D1B" fill-opacity="0.22"/>
      <g transform="translate(84, {102 + hop_y:.1f}) rotate({body_rot:.1f})">
        <circle cx="-45" cy="8" r="11" fill="#EAE0CA" stroke="{ink}" stroke-width="2.4"/>
        <ellipse cx="-8" cy="4" rx="37" ry="24" fill="{fur}" stroke="{ink}" stroke-width="2.8"/>
        <path d="M -26 16 Q -8 25, 16 16" fill="none" stroke="{fur_hi}" stroke-width="4.5"/>
        <ellipse cx="-20" cy="16" rx="17" ry="14" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -31 29 L 1 29" stroke="{ink}" stroke-width="6.0" stroke-linecap="round"/>
        <line x1="16" y1="18" x2="{29 if pose=='hop' else 20}" y2="{24 if pose=='hop' else 30}" stroke="{fur}" stroke-width="7.0" stroke-linecap="round"/>
        <line x1="16" y1="18" x2="{29 if pose=='hop' else 20}" y2="{24 if pose=='hop' else 30}" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>
        <g transform="translate(27, -13)">
          <g transform="rotate({et:.1f})">
            <ellipse cx="-6" cy="-29" rx="6.5" ry="22" transform="rotate(-10)" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
            <ellipse cx="3" cy="-28" rx="6.0" ry="21" transform="rotate(8)" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
            <ellipse cx="3" cy="-28" rx="2.8" ry="14" transform="rotate(8)" fill="#C99E8E"/>
          </g>
          <ellipse cx="4" cy="0" rx="18" ry="14" fill="{fur}" stroke="{ink}" stroke-width="2.6"/>
          <circle cx="10" cy="-3" r="3.6" fill="{ink}"/>
          <circle cx="9.0" cy="-4.2" r="1.2" fill="#F4EBDA"/>
          <circle cx="21.5" cy="1" r="2.4" fill="#5A3F37"/>
          <line x1="16" y1="4" x2="29" y2="2" stroke="{ink}" stroke-width="1.2"/>
          <line x1="16" y1="6" x2="28" y2="8" stroke="{ink}" stroke-width="1.2"/>
        </g>
      </g>
    </svg>"""
    out_h = max(24, int(height_px))
    out_w = max(24, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return add_cutout_bevel_and_shadow(_fast_sprite_grain(rgba, strength=9.0, seed=233), bevel_px=2)


# ===========================================================================
# CHARACTERS A, B, C, D & SUPPORTING HUMAN RIG (PROFILE + THREE-QUARTER ACTING)
# ===========================================================================
@lru_cache(maxsize=720)
def _render_human_cached(
    role: str,
    height_px: int,
    facing: int,
    walk_q: float,
    lean_q: float,
    head_q: float,
    arm_q: float,
    expr: str,
    pupil_q: float,
    blink_q: float,
    prop: str,
    seated: bool,
    view_angle: str,  # "three_quarter" | "profile"
    shrug_q: float,
) -> Image.Image:
    """Native-resolution vector 1932 adult-editorial Paper Archive human character rig."""
    ink = EP002_PALETTE["ink"]
    W, H = 320, 470

    if role == "farmer":
        skin = EP002_PALETTE["skin_weathered"]
        torso_col = EP002_PALETTE["shirt_cream"]
        vest_col = None
        suspender_col = EP002_PALETTE["leather_brown"]
        trouser_col = "#565046"
        hat_kind = "broad_felt"
        spectacles = False
        mustache = False
        rolled_sleeves = True
        weathered = True
    elif role == "farmer_partner":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#7D8B74"
        vest_col = "#DFD3B9"
        suspender_col = None
        trouser_col = "#5E5449"
        hat_kind = "pinned_bun"
        spectacles = False
        mustache = False
        rolled_sleeves = True
        weathered = False
    elif role == "major_meredith":
        skin = EP002_PALETTE["skin_light"]
        torso_col = EP002_PALETTE["khaki_tunic"]
        vest_col = None
        suspender_col = "sam_browne"
        trouser_col = EP002_PALETTE["khaki_dark"]
        hat_kind = "officer_cap"
        spectacles = False
        mustache = True
        rolled_sleeves = False
        weathered = True
    elif role == "junior_soldier":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#958B65"
        vest_col = None
        suspender_col = "webbing"
        trouser_col = EP002_PALETTE["khaki_dark"]
        hat_kind = "slouch_hat"
        spectacles = False
        mustache = False
        rolled_sleeves = False
        weathered = False
    elif role in ("gov_official", "mp_speaker", "mp_listener", "colleague"):
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#364547" if role == "gov_official" else "#484945"
        vest_col = "#E8DEC6"
        suspender_col = None
        trouser_col = "#2B3031"
        hat_kind = "parted_hair"
        spectacles = role in ("gov_official", "colleague")
        mustache = role == "mp_speaker"
        rolled_sleeves = False
        weathered = False
    elif role == "editor":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#EAE0CA"
        vest_col = "#46423C"
        suspender_col = None
        trouser_col = "#373633"
        hat_kind = "parted_hair"
        spectacles = True
        mustache = False
        rolled_sleeves = True
        weathered = True
    elif role == "cinematographer":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#7E745E"
        vest_col = "#544D3E"
        suspender_col = None
        trouser_col = "#433F37"
        hat_kind = "flat_cap"
        spectacles = False
        mustache = False
        rolled_sleeves = True
        weathered = False
    else:
        skin = EP002_PALETTE["skin_weathered"]
        torso_col = "#697164"
        vest_col = None
        suspender_col = None
        trouser_col = "#41433F"
        hat_kind = "fedora"
        spectacles = False
        mustache = False
        rolled_sleeves = False
        weathered = True

    wt_shift = 4.0 * math.sin(walk_q) if (not seated and walk_q != 0.0) else 0.0
    bob_y = 3.5 * abs(math.sin(walk_q)) if (not seated and walk_q != 0.0) else 0.0
    hip_x, hip_y = 152.0 + wt_shift, (300.0 if seated else 280.0 + bob_y)
    sw = 20.0 * math.sin(walk_q) if not seated else 0.0

    # Ground contact shadow + Legs / Skirt / Chair
    if role == "farmer_partner":
        legs_svg = f"""
        <ellipse cx="152" cy="436" rx="52" ry="9" fill="#1D1D1B" fill-opacity="0.22"/>
        <path d="M 124 274 L 108 412 L 194 412 L 178 274 Z" fill="{trouser_col}" stroke="{ink}" stroke-width="3.0"/>
        <line x1="138" y1="286" x2="130" y2="410" stroke="{ink}" stroke-opacity="0.30" stroke-width="2.0"/>
        <line x1="164" y1="286" x2="170" y2="410" stroke="{ink}" stroke-opacity="0.30" stroke-width="2.0"/>
        <rect x="124" y="412" width="24" height="22" rx="4" fill="#3A2A1E" stroke="{ink}" stroke-width="2.4"/>
        <rect x="158" y="412" width="24" height="22" rx="4" fill="#3A2A1E" stroke="{ink}" stroke-width="2.4"/>
        """
    elif seated:
        legs_svg = f"""
        <ellipse cx="158" cy="434" rx="64" ry="9" fill="#1D1D1B" fill-opacity="0.22"/>
        <rect x="100" y="198" width="13" height="232" rx="3" fill="#5A3D25" stroke="{ink}" stroke-width="2.6"/>
        <rect x="100" y="308" width="88" height="14" rx="2" fill="#6D4B2F" stroke="{ink}" stroke-width="2.6"/>
        <rect x="170" y="322" width="12" height="108" fill="#5A3D25" stroke="{ink}" stroke-width="2.4"/>
        <path d="M 138 296 L 204 300 L 206 418" fill="none" stroke="{ink}" stroke-width="27" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 138 296 L 204 300 L 206 418" fill="none" stroke="{trouser_col}" stroke-width="21" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="193" y="414" width="36" height="17" rx="5" fill="#2E241C" stroke="{ink}" stroke-width="2.5"/>
        """
    else:
        lx1, lx2 = 140.0 - sw, 166.0 + sw
        k1x, k1y = (144.0 + lx1) * 0.5 + 3.0, 346.0 - max(0.0, -math.cos(walk_q)) * 8.0
        k2x, k2y = (158.0 + lx2) * 0.5 + 4.0, 348.0 - max(0.0, math.cos(walk_q)) * 8.0
        legs_svg = f"""
        <ellipse cx="154" cy="436" rx="56" ry="9" fill="#1D1D1B" fill-opacity="0.24"/>
        <!-- Back leg with knee bend -->
        <path d="M 144 {hip_y:.1f} Q {k1x:.1f} {k1y:.1f}, {lx1:.1f} 418" fill="none" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <path d="M 144 {hip_y:.1f} Q {k1x:.1f} {k1y:.1f}, {lx1:.1f} 418" fill="none" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <path d="M {lx1-11:.1f} 414 L {lx1+22:.1f} 414 Q {lx1+28:.1f} 422, {lx1+25:.1f} 432 L {lx1-11:.1f} 432 Z" fill="#34261B" stroke="{ink}" stroke-width="2.5"/>
        <!-- Front leg with knee bend & work boot heel -->
        <path d="M 158 {hip_y:.1f} Q {k2x:.1f} {k2y:.1f}, {lx2:.1f} 420" fill="none" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <path d="M 158 {hip_y:.1f} Q {k2x:.1f} {k2y:.1f}, {lx2:.1f} 420" fill="none" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <path d="M {lx2-11:.1f} 416 L {lx2+24:.1f} 416 Q {lx2+30:.1f} 424, {lx2+27:.1f} 434 L {lx2-11:.1f} 434 Z" fill="#3D2D20" stroke="{ink}" stroke-width="2.5"/>
        """

    # Torso details (collar, buttons, suspenders, Sam Browne belt, suit lapels, apron)
    torso_detail = ""
    if suspender_col == "sam_browne":
        torso_detail = f"""
        <polygon points="-11,-94 11,-94 4,-74 -4,-74" fill="#D5C7A6" stroke="{ink}" stroke-width="1.6"/>
        <line x1="0" y1="-74" x2="0" y2="-8" stroke="{ink}" stroke-width="1.8"/>
        <line x1="-26" y1="-89" x2="24" y2="0" stroke="#5B3922" stroke-width="7.8"/>
        <rect x="-33" y="-11" width="66" height="11" fill="#5B3922" stroke="{ink}" stroke-width="2.0"/>
        <rect x="2" y="-12" width="12" height="13" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>
        <rect x="-24" y="-66" width="17" height="19" rx="2" fill="{torso_col}" stroke="{ink}" stroke-width="1.9"/>
        <rect x="9" y="-66" width="17" height="19" rx="2" fill="{torso_col}" stroke="{ink}" stroke-width="1.9"/>
        """
    elif suspender_col == "webbing":
        torso_detail = f"""
        <polygon points="-10,-94 10,-94 3,-76 -3,-76" fill="#C9BE9C" stroke="{ink}" stroke-width="1.5"/>
        <line x1="-20" y1="-90" x2="-18" y2="-4" stroke="#766F52" stroke-width="6.5"/>
        <line x1="20" y1="-90" x2="18" y2="-4" stroke="#766F52" stroke-width="6.5"/>
        <rect x="-32" y="-10" width="64" height="10" fill="#766F52" stroke="{ink}" stroke-width="1.9"/>
        """
    elif suspender_col:
        torso_detail = f"""
        <!-- Open button-down work shirt collar & brass-buckled leather suspenders -->
        <polygon points="-12,-94 0,-78 -18,-82" fill="#DFD3B8" stroke="{ink}" stroke-width="1.8"/>
        <polygon points="12,-94 0,-78 18,-82" fill="#DFD3B8" stroke="{ink}" stroke-width="1.8"/>
        <line x1="2" y1="-78" x2="2" y2="-4" stroke="{ink}" stroke-opacity="0.45" stroke-width="1.6"/>
        <line x1="-19" y1="-90" x2="-17" y2="0" stroke="{suspender_col}" stroke-width="7.0"/>
        <line x1="19" y1="-90" x2="17" y2="0" stroke="{suspender_col}" stroke-width="7.0"/>
        <rect x="-22" y="-38" width="9" height="8" fill="#C5A15A" stroke="{ink}" stroke-width="1.5"/>
        <rect x="14" y="-38" width="9" height="8" fill="#C5A15A" stroke="{ink}" stroke-width="1.5"/>
        """
    elif vest_col and role in ("gov_official", "mp_speaker", "mp_listener", "colleague"):
        torso_detail = f"""
        <polygon points="-16,-93 16,-93 5,-32 -5,-32" fill="{vest_col}" stroke="{ink}" stroke-width="1.9"/>
        <path d="M -16 -92 L -24 -56 L -6 -38 M 16 -92 L 24 -56 L 6 -38" fill="none" stroke="{ink}" stroke-width="2.0"/>
        <polygon points="-2,-87 3,-87 6,-46 0,-39 -5,-46" fill="#7B3528" stroke="{ink}" stroke-width="1.5"/>
        """
    elif vest_col and role == "farmer_partner":
        torso_detail = f"""
        <path d="M -23 -60 L 25 -60 L 29 4 L -25 4 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.1"/>
        """
    elif vest_col and role == "editor":
        torso_detail = f"""
        <path d="M -29 -89 L 29 -89 L 31 -2 L -29 -2 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.2"/>
        <polygon points="-12,-91 12,-91 4,-50 -4,-50" fill="#EAE0CA" stroke="{ink}" stroke-width="1.5"/>
        <polygon points="-2,-86 2,-86 4,-54 0,-49 -4,-54" fill="#263B3D"/>
        """

    # Hat / Hair styling
    if hat_kind == "broad_felt":
        hat_svg = f"""
        <ellipse cx="3" cy="-23" rx="48" ry="9.5" fill="#6D583F" stroke="{ink}" stroke-width="2.6"/>
        <path d="M -25 -23 Q -23 -53, -4 -49 Q 6 -44, 15 -49 Q 28 -51, 27 -23 Z" fill="#7C6549" stroke="{ink}" stroke-width="2.6"/>
        <rect x="-24" y="-29" width="50" height="6.5" fill="#473624" stroke="{ink}" stroke-width="1.4"/>
        """
    elif hat_kind == "officer_cap":
        hat_svg = f"""
        <path d="M -25 -24 L 27 -24 L 33 -41 Q 2 -54, -29 -41 Z" fill="{EP002_PALETTE['khaki_tunic']}" stroke="{ink}" stroke-width="2.6"/>
        <rect x="-25" y="-30" width="51" height="7" fill="#5B3922" stroke="{ink}" stroke-width="1.8"/>
        <circle cx="14" cy="-35" r="4" fill="#C5A15A" stroke="{ink}" stroke-width="1.3"/>
        <path d="M 12 -23 L 39 -16 L 21 -15 Z" fill="#2A2118" stroke="{ink}" stroke-width="2.0"/>
        """
    elif hat_kind == "slouch_hat":
        hat_svg = f"""
        <ellipse cx="2" cy="-23" rx="44" ry="8.5" fill="#7D724D" stroke="{ink}" stroke-width="2.5"/>
        <path d="M -37 -23 Q -40 -50, -18 -43 L -16 -23 Z" fill="#6B6140" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -21 -23 Q -19 -50, 2 -48 Q 23 -49, 25 -23 Z" fill="#897E56" stroke="{ink}" stroke-width="2.5"/>
        <rect x="-20" y="-28" width="44" height="5" fill="#5A4A35"/>
        """
    elif hat_kind == "pinned_bun":
        hat_svg = f"""
        <circle cx="-27" cy="-14" r="13" fill="#4E3B2B" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -25 -16 C -25 -43, 23 -43, 25 -18 C 12 -29, -12 -29, -25 -16 Z" fill="#5B4634" stroke="{ink}" stroke-width="2.4"/>
        """
    elif hat_kind == "flat_cap":
        hat_svg = f"""
        <path d="M -27 -22 Q -25 -43, 17 -39 L 38 -22 Z" fill="#5C5343" stroke="{ink}" stroke-width="2.5"/>
        """
    elif hat_kind == "fedora":
        hat_svg = f"""
        <ellipse cx="2" cy="-23" rx="40" ry="7.5" fill="#4A4B46" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -22 -23 Q -19 -47, 2 -45 Q 21 -46, 23 -23 Z" fill="#595A54" stroke="{ink}" stroke-width="2.4"/>
        """
    else:
        hat_svg = f"""
        <path d="M -25 -15 C -27 -43, 21 -45, 25 -20 C 14 -31, -10 -31, -25 -15 Z" fill="#3B332B" stroke="{ink}" stroke-width="2.4"/>
        """

    # Expressive adult-editorial eyebrows & mouth
    b_near_y, b_near_rot = -12.0, 0.0
    b_far_y, b_far_rot = -12.2, 0.0
    mouth_d = "M 3 13 L 17 13"
    if expr == "concerned":
        b_near_y, b_near_rot = -13.5, -13.0
        b_far_y, b_far_rot = -13.5, 11.0
        mouth_d = "M 3 15 Q 10 11.5, 17 15"
    elif expr == "perplexed":
        # Classic asymmetrical sceptical eyebrow raise!
        b_near_y, b_near_rot = -15.5, -16.0
        b_far_y, b_far_rot = -11.5, 6.0
        mouth_d = "M 4 14 L 16 12.5"
    elif expr == "relieved":
        b_near_y, b_near_rot = -13.0, -4.0
        b_far_y, b_far_rot = -13.0, 4.0
        mouth_d = "M 3 12.5 Q 10 17, 17 12.5"
    elif expr == "composed":
        b_near_y, b_near_rot = -11.2, 3.0
        b_far_y, b_far_rot = -11.2, -3.0
        mouth_d = "M 4 13 L 17 13"
    elif expr == "exasperated":
        b_near_y, b_near_rot = -10.8, -9.0
        b_far_y, b_far_rot = -11.0, 8.0
        mouth_d = "M 2 14.5 L 18 13.5"

    lid_h = max(0.0, min(7.5, blink_q))
    crease_svg = (
        f'<path d="M -6 5 Q -3 9, -5 13 M -2 -17 L 7 -17" fill="none" stroke="{ink}" stroke-opacity="0.32" stroke-width="1.3" stroke-linecap="round"/>'
        if weathered
        else ""
    )

    if view_angle == "three_quarter":
        spec_svg = (
            f'<circle cx="4" cy="-3" r="7.5" fill="none" stroke="{ink}" stroke-width="2.0"/>'
            f'<circle cx="19" cy="-3.2" r="6.6" fill="none" stroke="{ink}" stroke-width="1.9"/>'
            f'<line x1="11.5" y1="-3.5" x2="12.5" y2="-3.5" stroke="{ink}" stroke-width="1.9"/>'
            f'<line x1="-14" y1="-3.5" x2="-3.5" y2="-3" stroke="{ink}" stroke-width="1.8"/>'
            if spectacles
            else ""
        )
        must_svg = (
            f'<path d="M 1 8.5 Q 11 4.5, 20 9" fill="none" stroke="#3B3126" stroke-width="3.6" stroke-linecap="round"/>'
            if mustache
            else ""
        )
        face_svg = f"""
        <g transform="translate(3, -128) rotate({head_q:.1f})">
          <ellipse cx="0" cy="0" rx="24" ry="26" fill="{skin}" stroke="{ink}" stroke-width="2.8"/>
          <!-- Ear with inner fold -->
          <circle cx="-20" cy="2" r="5.5" fill="{skin}" stroke="{ink}" stroke-width="2.1"/>
          <path d="M -21 0 Q -18 2, -20 4" fill="none" stroke="{ink}" stroke-width="1.3"/>
          <!-- Far eye (3/4 perspective) -->
          <circle cx="18.5" cy="-3.2" r="3.6" fill="#FFFFFF" stroke="{ink}" stroke-width="1.6"/>
          <circle cx="{18.8 + pupil_q*0.85:.1f}" cy="-3.0" r="1.9" fill="{ink}"/>
          <rect x="14" y="-8" width="9.5" height="{1.6 + lid_h*0.9:.1f}" fill="{skin}"/>
          <g transform="translate(18.5, {b_far_y:.1f}) rotate({b_far_rot:.1f})">
            <line x1="-5.2" y1="0" x2="5.2" y2="0" stroke="#362C23" stroke-width="3.1" stroke-linecap="round"/>
          </g>
          <!-- Near eye -->
          <circle cx="4" cy="-3" r="4.3" fill="#FFFFFF" stroke="{ink}" stroke-width="1.7"/>
          <circle cx="{4.6 + pupil_q:.1f}" cy="-2.8" r="2.2" fill="{ink}"/>
          <circle cx="{3.8 + pupil_q*0.5:.1f}" cy="-3.8" r="0.8" fill="#FFFFFF"/>
          <rect x="-1.5" y="-8.5" width="11" height="{1.8 + lid_h:.1f}" fill="{skin}"/>
          <g transform="translate(4, {b_near_y:.1f}) rotate({b_near_rot:.1f})">
            <line x1="-6.8" y1="0" x2="6.8" y2="0" stroke="#362C23" stroke-width="3.5" stroke-linecap="round"/>
          </g>
          <!-- Dimensional 3/4 nose bridge -->
          <path d="M 12 -6 L 18 3.5 L 11 6.5" fill="{skin}" stroke="{ink}" stroke-width="2.3" stroke-linejoin="round"/>
          {crease_svg}
          {spec_svg}
          {must_svg}
          <path d="{mouth_d}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
          {hat_svg}
        </g>"""
    else:
        spec_svg = (
            f'<circle cx="11" cy="-3" r="8.2" fill="none" stroke="{ink}" stroke-width="2.0"/>'
            f'<line x1="-4" y1="-4" x2="3" y2="-3" stroke="{ink}" stroke-width="1.8"/>'
            if spectacles
            else ""
        )
        must_svg = (
            f'<path d="M 6 8 Q 13 5, 20 9" fill="none" stroke="#3B3126" stroke-width="3.4" stroke-linecap="round"/>'
            if mustache
            else ""
        )
        face_svg = f"""
        <g transform="translate(3, -128) rotate({head_q:.1f})">
          <ellipse cx="0" cy="0" rx="23" ry="25" fill="{skin}" stroke="{ink}" stroke-width="2.8"/>
          <path d="M 21 -4 L 29 3 L 21 7" fill="{skin}" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          <circle cx="-18" cy="2" r="5" fill="{skin}" stroke="{ink}" stroke-width="2.0"/>
          <circle cx="11" cy="-3" r="4.1" fill="#FFFFFF" stroke="{ink}" stroke-width="1.6"/>
          <circle cx="{11.5 + pupil_q:.1f}" cy="-2.8" r="2.1" fill="{ink}"/>
          <rect x="6" y="-8" width="11" height="{1.8 + lid_h:.1f}" fill="{skin}"/>
          <g transform="translate(11, {b_near_y:.1f}) rotate({b_near_rot:.1f})">
            <line x1="-7" y1="0" x2="7" y2="0" stroke="#362C23" stroke-width="3.4" stroke-linecap="round"/>
          </g>
          {crease_svg}
          {spec_svg}
          {must_svg}
          <path d="{mouth_d}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
          {hat_svg}
        </g>"""

    # Articulated shoulder & natural bent-elbow front arm kinematics
    sh_x, sh_y = 6.0, -79.0 - shrug_q
    upper_rad = math.radians(arm_q * 0.65)
    fore_rad = math.radians(arm_q * 1.12 + 12.0)
    elb_x = sh_x + 33.0 * math.sin(upper_rad)
    elb_y = sh_y + 33.0 * math.cos(upper_rad)
    hand_x = elb_x + 35.0 * math.sin(fore_rad)
    hand_y = elb_y + 35.0 * math.cos(fore_rad)

    sleeve_col = skin if rolled_sleeves else torso_col
    upper_sleeve = torso_col
    cuff_svg = (
        f'<line x1="{elb_x-6:.1f}" y1="{elb_y-2:.1f}" x2="{elb_x+6:.1f}" y2="{elb_y+2:.1f}" stroke="{ink}" stroke-width="3.2"/>'
        if rolled_sleeves
        else ""
    )

    # Back arm counter-gesture (supports open books / clipboard / natural swing)
    if prop in ("account_book_open", "newspaper", "clipboard"):
        ba_x, ba_y = hand_x + 14.0, hand_y + 4.0
    else:
        ba_x, ba_y = -14.0 - sw * 0.65, -14.0

    prop_svg = ""
    if prop == "account_book_open":
        prop_svg = f"""
        <g transform="translate({hand_x+12:.1f}, {hand_y-8:.1f}) rotate(-8)">
          <path d="M -25 -20 L 0 -15 L 25 -22 L 25 18 L 0 23 L -25 18 Z" fill="#F4EBDA" stroke="{ink}" stroke-width="2.4"/>
          <path d="M -27 -18 L -25 20 L 0 25 L 27 20 L 27 -20" fill="none" stroke="#6A442B" stroke-width="3.5"/>
          <line x1="0" y1="-15" x2="0" y2="23" stroke="{ink}" stroke-width="1.9"/>
          <line x1="-18" y1="-8" x2="-4" y2="-6" stroke="#8E3829" stroke-width="2.0"/>
          <line x1="-18" y1="-1" x2="-5" y2="1" stroke="#8E3829" stroke-width="1.8"/>
          <line x1="-18" y1="6" x2="-6" y2="8" stroke="{ink}" stroke-width="1.6"/>
          <line x1="5" y1="-8" x2="19" y2="-10" stroke="{ink}" stroke-width="1.8"/>
          <line x1="5" y1="-1" x2="18" y2="-3" stroke="#8E3829" stroke-width="2.0"/>
          <line x1="5" y1="6" x2="17" y2="4" stroke="#8E3829" stroke-width="1.8"/>
        </g>"""
    elif prop == "account_book_closed":
        prop_svg = f"""
        <g transform="translate({hand_x+9:.1f}, {hand_y-4:.1f}) rotate(12)">
          <rect x="-15" y="-20" width="30" height="39" rx="3" fill="#6A442B" stroke="{ink}" stroke-width="2.5"/>
          <line x1="-11" y1="-20" x2="-11" y2="19" stroke="#3F2615" stroke-width="2.4"/>
          <rect x="-7" y="-12" width="18" height="9" fill="#E6D8BA" stroke="{ink}" stroke-width="1.5"/>
        </g>"""
    elif prop == "clipboard":
        prop_svg = f"""
        <g transform="translate({hand_x+11:.1f}, {hand_y-10:.1f}) rotate(-10)">
          <rect x="-17" y="-24" width="34" height="45" rx="3" fill="#7B5638" stroke="{ink}" stroke-width="2.5"/>
          <rect x="-13" y="-17" width="26" height="34" fill="#F4EBDA" stroke="{ink}" stroke-width="1.7"/>
          <rect x="-7" y="-26" width="14" height="7" rx="1.5" fill="#464A4B" stroke="{ink}" stroke-width="1.7"/>
          <line x1="-9" y1="-8" x2="9" y2="-8" stroke="{ink}" stroke-width="1.7"/>
          <line x1="-9" y1="-1" x2="7" y2="-1" stroke="{ink}" stroke-width="1.7"/>
          <line x1="-9" y1="6" x2="8" y2="6" stroke="#263B3D" stroke-width="1.6"/>
        </g>"""
    elif prop == "suitcase":
        prop_svg = f"""
        <g transform="translate({hand_x+2:.1f}, {hand_y+27:.1f})">
          <path d="M -11 -26 Q 0 -37, 11 -26" fill="none" stroke="{ink}" stroke-width="3.2"/>
          <rect x="-30" y="-24" width="60" height="40" rx="4" fill="#6E472C" stroke="{ink}" stroke-width="2.7"/>
          <line x1="-17" y1="-24" x2="-17" y2="16" stroke="#472C19" stroke-width="3.2"/>
          <line x1="17" y1="-24" x2="17" y2="16" stroke="#472C19" stroke-width="3.2"/>
          <rect x="-19" y="-6" width="5" height="6" fill="#C5A15A"/>
          <rect x="14" y="-6" width="5" height="6" fill="#C5A15A"/>
        </g>"""
    elif prop == "mallet":
        prop_svg = f"""
        <g transform="translate({hand_x+6:.1f}, {hand_y-6:.1f}) rotate(-28)">
          <line x1="0" y1="18" x2="0" y2="-34" stroke="#7A5536" stroke-width="6.5" stroke-linecap="round"/>
          <rect x="-16" y="-45" width="32" height="17" rx="3" fill="#4D4842" stroke="{ink}" stroke-width="2.5"/>
        </g>"""
    elif prop == "rubber_stamp":
        prop_svg = f"""
        <g transform="translate({hand_x+7:.1f}, {hand_y-2:.1f})">
          <rect x="-13" y="3" width="26" height="10" rx="2" fill="#3B3A37" stroke="{ink}" stroke-width="2.2"/>
          <rect x="-11" y="12" width="22" height="3" fill="#8E3829"/>
          <path d="M -5 3 L -2 -13 Q 0 -22, 2 -13 L 5 3 Z" fill="#8E3829" stroke="{ink}" stroke-width="2.1"/>
        </g>"""
    elif prop == "fountain_pen":
        prop_svg = f"""
        <g transform="translate({hand_x+6:.1f}, {hand_y-2:.1f}) rotate(32)">
          <line x1="-2" y1="-18" x2="4" y2="13" stroke="#222526" stroke-width="4.6" stroke-linecap="round"/>
          <polygon points="3,12 6.5,20 0.8,15" fill="#C5A15A" stroke="{ink}" stroke-width="0.9"/>
        </g>"""
    elif prop == "newspaper":
        prop_svg = f"""
        <g transform="translate({hand_x+15:.1f}, {hand_y-10:.1f}) rotate(-6)">
          <rect x="-22" y="-26" width="46" height="52" rx="2" fill="#F2E7D1" stroke="{ink}" stroke-width="2.4"/>
          <line x1="-16" y1="-18" x2="18" y2="-18" stroke="{ink}" stroke-width="3.4"/>
          <rect x="-16" y="-10" width="15" height="15" fill="#62594D" stroke="{ink}" stroke-width="1.5"/>
          <line x1="4" y1="-8" x2="18" y2="-8" stroke="{ink}" stroke-width="1.7"/>
          <line x1="4" y1="-2" x2="17" y2="-2" stroke="{ink}" stroke-width="1.7"/>
          <line x1="-16" y1="11" x2="18" y2="11" stroke="{ink}" stroke-width="1.7"/>
          <line x1="-16" y1="17" x2="15" y2="17" stroke="{ink}" stroke-width="1.6"/>
        </g>"""
    elif prop == "dinner_plate":
        prop_svg = f"""
        <g transform="translate({hand_x+15:.1f}, {hand_y-2:.1f})">
          <ellipse cx="0" cy="3" rx="26" ry="8" fill="#F4EBDA" stroke="{ink}" stroke-width="2.3"/>
          <path d="M -13 2 Q 0 -10, 13 2 Z" fill="#B66D49" stroke="{ink}" stroke-width="1.9"/>
          <path d="M -5 -12 Q -3 -20, -6 -26 M 4 -11 Q 6 -19, 3 -25" fill="none" stroke="#EFE4CC" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>
        </g>"""
    elif prop == "bucket":
        prop_svg = f"""
        <g transform="translate({hand_x:.1f}, {hand_y+23:.1f})">
          <path d="M -15 -16 Q 0 -32, 15 -16" fill="none" stroke="{ink}" stroke-width="2.5"/>
          <polygon points="-17,-16 17,-16 14,15 -14,15" fill="#7C8382" stroke="{ink}" stroke-width="2.5"/>
          <line x1="-15" y1="-4" x2="15" y2="-4" stroke="{ink}" stroke-opacity="0.45" stroke-width="1.8"/>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      {legs_svg}

      <g transform="translate({hip_x:.1f}, {hip_y:.1f}) rotate({lean_q:.1f})">
        <!-- Back arm -->
        <path d="M -10 {-79-shrug_q:.1f} Q -16 -46, {ba_x:.1f} {ba_y:.1f}" fill="none" stroke="{ink}" stroke-width="19" stroke-linecap="round"/>
        <path d="M -10 {-79-shrug_q:.1f} Q -16 -46, {ba_x:.1f} {ba_y:.1f}" fill="none" stroke="{sleeve_col}" stroke-width="14" stroke-linecap="round"/>
        <circle cx="{ba_x:.1f}" cy="{ba_y:.1f}" r="6.8" fill="{skin}" stroke="{ink}" stroke-width="2.1"/>

        <!-- Torso -->
        <path d="M -31 {-89-shrug_q*0.6:.1f} C -31 {-97-shrug_q*0.6:.1f}, 31 {-97-shrug_q*0.6:.1f}, 31 {-89-shrug_q*0.6:.1f} L 29 2 L -29 2 Z"
              fill="{torso_col}" stroke="{ink}" stroke-width="3.0" stroke-linejoin="round"/>
        <path d="M -29 -87 L 27 -87 L 25 0 L -27 0 Z" fill="url(#woven_cloth)" opacity="0.52"/>
        {torso_detail}

        <!-- Neck & Expressive Head -->
        <rect x="-8" y="-108" width="18" height="19" rx="4" fill="{skin}" stroke="{ink}" stroke-width="2.4"/>
        {face_svg}

        <!-- Front arm, forearm, cuff & thumb/hand -->
        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{ink}" stroke-width="21" stroke-linecap="round"/>
        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{upper_sleeve}" stroke-width="15.5" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{ink}" stroke-width="18.5" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{sleeve_col}" stroke-width="13.5" stroke-linecap="round"/>
        {cuff_svg}
        <circle cx="{hand_x:.1f}" cy="{hand_y:.1f}" r="8.0" fill="{skin}" stroke="{ink}" stroke-width="2.3"/>
        <circle cx="{hand_x+4.5:.1f}" cy="{hand_y-2.5:.1f}" r="3.4" fill="{skin}" stroke="{ink}" stroke-width="1.8"/>
        {prop_svg}
      </g>
    </svg>"""

    # Direct native vector rasterization at full target height_px!
    out_h = max(32, int(height_px))
    out_w = max(24, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = _fast_sprite_grain(rgba, strength=10.5, seed=310 + hash(role) % 97)
    b_px = 3 if out_h >= 650 else 2
    return add_cutout_bevel_and_shadow(rgba, bevel_px=b_px, shadow_offset=(6, 8), shadow_blur=5.0, shadow_opacity=0.38)


def render_ep002_human(
    role: str = "farmer",
    height_px: int = 560,
    facing: int = 1,
    walk_phase: float = 0.0,
    torso_lean: float = 0.0,
    head_tilt: float = 0.0,
    arm_angle: float = 24.0,
    expression: str = "neutral",
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
    prop: str = "none",
    seated: bool = False,
    view_angle: str = "three_quarter",
    shoulder_lift: float = 0.0,
) -> Image.Image:
    wrapped_walk = 0.0 if seated else (walk_phase % (2.0 * math.pi))
    return _render_human_cached(
        role,
        int(height_px),
        1 if facing >= 0 else -1,
        _q(wrapped_walk, 0.3927),
        _q(torso_lean, 2.0),
        _q(head_tilt, 2.0),
        _q(arm_angle, 5.0),
        expression,
        _q(max(-2.0, min(2.0, pupil_dx)), 0.5),
        _q(max(0.0, min(6.5, lid_drop)), 1.0),
        prop,
        bool(seated),
        view_angle if view_angle in ("three_quarter", "profile") else "three_quarter",
        _q(max(-3.0, min(5.0, shoulder_lift)), 1.5),
    )


# ===========================================================================
# REUSABLE SUPPORTING PROPS & COAT OF ARMS (NATIVE VECTOR RASTERIZATION)
# ===========================================================================
@lru_cache(maxsize=8)
def render_period_truck(width_px: int = 540, facing: int = 1) -> Image.Image:
    """1932 open-bed Australian rural utility truck cutout (zero graphic weapons)."""
    ink = EP002_PALETTE["ink"]
    W, H = 520, 260
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <ellipse cx="275" cy="232" rx="215" ry="15" fill="#1D1D1B" fill-opacity="0.24"/>
      <rect x="44" y="102" width="235" height="68" fill="#6F6748" stroke="{ink}" stroke-width="3.2"/>
      <line x1="44" y1="124" x2="279" y2="124" stroke="{ink}" stroke-width="2.2"/>
      <line x1="44" y1="146" x2="279" y2="146" stroke="{ink}" stroke-width="2.2"/>
      <rect x="74" y="70" width="78" height="32" fill="#8A6C48" stroke="{ink}" stroke-width="2.4"/>
      <line x1="74" y1="86" x2="152" y2="86" stroke="{ink}" stroke-width="1.8"/>
      <rect x="162" y="76" width="88" height="26" rx="8" fill="#9E9375" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 279 50 L 365 50 L 374 170 L 279 170 Z" fill="#5D583E" stroke="{ink}" stroke-width="3.2"/>
      <rect x="294" y="62" width="56" height="45" fill="#D8E0DC" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 374 104 L 470 110 L 470 170 L 374 170 Z" fill="#696347" stroke="{ink}" stroke-width="3.2"/>
      {''.join(f'<line x1="{lx}" y1="122" x2="{lx}" y2="156" stroke="{ink}" stroke-width="2.0"/>' for lx in range(392, 452, 10))}
      <rect x="470" y="112" width="13" height="56" fill="#3A3A38" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="484" cy="126" r="8" fill="#EFE4CC" stroke="{ink}" stroke-width="2.2"/>
      <path d="M 74 172 C 86 130, 168 130, 180 172" fill="none" stroke="{ink}" stroke-width="7.5"/>
      <path d="M 382 172 C 394 130, 476 130, 488 172" fill="none" stroke="{ink}" stroke-width="7.5"/>
      <circle cx="127" cy="186" r="44" fill="#2D2D2B" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="127" cy="186" r="24" fill="#7C7252" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="127" cy="186" r="8" fill="#3A3A38" stroke="{ink}" stroke-width="1.8"/>
      <circle cx="435" cy="186" r="44" fill="#2D2D2B" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="435" cy="186" r="24" fill="#7C7252" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="435" cy="186" r="8" fill="#3A3A38" stroke="{ink}" stroke-width="1.8"/>
    </svg>"""
    out_w = max(80, int(width_px))
    out_h = max(40, int(round(H * (out_w / float(W)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return add_cutout_bevel_and_shadow(_fast_sprite_grain(rgba, strength=11.0, seed=405))


@lru_cache(maxsize=4)
def render_australian_coat_of_arms(width_px: int = 760) -> Image.Image:
    """Illustrated Paper Archive rendition of the Commonwealth Coat of Arms (Kangaroo & Emu flanking shield)."""
    ink = EP002_PALETTE["ink"]
    W, H = 760, 540
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <circle cx="380" cy="275" r="196" fill="none" stroke="#C5A15A" stroke-width="24" stroke-dasharray="14 16" opacity="0.78"/>
      <circle cx="380" cy="275" r="176" fill="none" stroke="#78846A" stroke-width="11" stroke-dasharray="22 14" opacity="0.82"/>
      <circle cx="380" cy="84" r="27" fill="#DAB973" stroke="{ink}" stroke-width="2.8"/>
      <circle cx="380" cy="84" r="11" fill="#F4EBDA" stroke="{ink}" stroke-width="1.8"/>
      <path d="M 285 135 L 475 135 L 475 290 C 475 365, 380 412, 380 412 C 380 412, 285 365, 285 290 Z"
            fill="#F4EBDA" stroke="{ink}" stroke-width="4.2"/>
      <line x1="348" y1="135" x2="348" y2="386" stroke="{ink}" stroke-width="2.4"/>
      <line x1="412" y1="135" x2="412" y2="386" stroke="{ink}" stroke-width="2.4"/>
      <line x1="285" y1="255" x2="475" y2="255" stroke="{ink}" stroke-width="2.4"/>
      <rect x="294" y="146" width="46" height="98" fill="#263B3D" opacity="0.25"/>
      <rect x="356" y="146" width="48" height="98" fill="#8E3829" opacity="0.25"/>
      <rect x="420" y="264" width="46" height="86" fill="#C5A15A" opacity="0.35"/>
      <g transform="translate(198, 285)">
        <path d="M -88 115 Q -32 108, -14 55" fill="none" stroke="#9D5F3E" stroke-width="18" stroke-linecap="round"/>
        <path d="M -88 115 Q -32 108, -14 55" fill="none" stroke="{ink}" stroke-width="2.6"/>
        <ellipse cx="0" cy="24" rx="40" ry="62" transform="rotate(14)" fill="#A96846" stroke="{ink}" stroke-width="3.2"/>
        <path d="M 10 74 L 46 118 L 82 118" fill="none" stroke="#8F5436" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 18 -32 L 32 -92" stroke="#A96846" stroke-width="22" stroke-linecap="round"/>
        <ellipse cx="42" cy="-98" rx="22" ry="15" fill="#A96846" stroke="{ink}" stroke-width="2.8"/>
        <ellipse cx="26" cy="-122" rx="6" ry="18" transform="rotate(-14 26 -122)" fill="#A96846" stroke="{ink}" stroke-width="2.4"/>
        <ellipse cx="36" cy="-122" rx="6" ry="18" transform="rotate(8 36 -122)" fill="#A96846" stroke="{ink}" stroke-width="2.4"/>
        <circle cx="48" cy="-100" r="3" fill="{ink}"/>
        <path d="M 32 -12 L 76 -26" stroke="#A96846" stroke-width="11" stroke-linecap="round"/>
      </g>
      <g transform="translate(562, 278)">
        <line x1="-18" y1="54" x2="-46" y2="124" stroke="#544C42" stroke-width="9" stroke-linecap="round"/>
        <line x1="2" y1="54" x2="-12" y2="124" stroke="#544C42" stroke-width="9" stroke-linecap="round"/>
        <ellipse cx="10" cy="14" rx="54" ry="42" transform="rotate(-14)" fill="#62594D" stroke="{ink}" stroke-width="3.2"/>
        <path d="M -28 -14 C -44 -56, -42 -90, -34 -116" fill="none" stroke="#3A3733" stroke-width="20" stroke-linecap="round"/>
        <ellipse cx="-38" cy="-120" rx="19" ry="14" fill="#3A3733" stroke="{ink}" stroke-width="2.8"/>
        <polygon points="-54,-123 -78,-118 -54,-114" fill="#252422" stroke="{ink}" stroke-width="2.2"/>
        <circle cx="-44" cy="-122" r="3.2" fill="#D89B3C" stroke="{ink}" stroke-width="1.2"/>
      </g>
      <path d="M 190 448 Q 380 478, 570 448 L 555 486 Q 380 514, 205 486 Z"
            fill="#E6D8BA" stroke="{ink}" stroke-width="3.0"/>
    </svg>"""
    out_w = max(120, int(width_px))
    out_h = int(round(H * (out_w / float(W))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    d = ImageDraw.Draw(rgba, "RGBA")
    f_motto = load_archive_font("sans_bold", max(16, int(out_w * 0.033)))
    txt = "AUSTRALIA"
    bb = d.textbbox((0, 0), txt, font=f_motto)
    d.text(((out_w - (bb[2] - bb[0])) // 2, int(out_h * 0.865)), txt, fill=hex_to_rgb(ink), font=f_motto)
    return add_cutout_bevel_and_shadow(_fast_sprite_grain(rgba, strength=10.0, seed=418))


# ===========================================================================
# REUSABLE STORYBOOK ENVIRONMENT PLATES (2240 x 1260 — RICH LAYERED DETAIL)
# ===========================================================================
PLATE_W, PLATE_H = 2240, 1260


def _gnarled_eucalyptus_svg(cx: int, base_y: int, scale: float, ink: str, canopy_col: str, deep_col: str) -> str:
    """Multi-branched Australian ghost-gum / eucalyptus silhouette with layered canopy clusters."""
    return f"""
    <g transform="translate({cx}, {base_y}) scale({scale:.2f})">
      <path d="M -8 0 Q -6 -48, -14 -88 Q -24 -120, -48 -144" fill="none" stroke="#6E604F" stroke-width="12" stroke-linecap="round"/>
      <path d="M -8 0 Q -6 -48, -14 -88 Q -24 -120, -48 -144" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M -9 -64 Q 14 -98, 42 -134" fill="none" stroke="#7A6B58" stroke-width="9" stroke-linecap="round"/>
      <path d="M -9 -64 Q 14 -98, 42 -134" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>
      <path d="M -12 -82 Q -4 -118, 2 -152" fill="none" stroke="#6E604F" stroke-width="8" stroke-linecap="round"/>
      <ellipse cx="-52" cy="-152" rx="46" ry="26" fill="{deep_col}" stroke="{ink}" stroke-width="2.2"/>
      <ellipse cx="44" cy="-142" rx="48" ry="27" fill="{deep_col}" stroke="{ink}" stroke-width="2.2"/>
      <ellipse cx="-4" cy="-168" rx="58" ry="32" fill="{canopy_col}" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="-34" cy="-148" rx="38" ry="22" fill="{canopy_col}"/>
      <ellipse cx="32" cy="-146" rx="40" ry="22" fill="{canopy_col}"/>
    </g>"""


def _windmill_and_tank_svg(cx: int, base_y: int, scale: float, ink: str) -> str:
    """Classic 1930s Australian outback lattice windmill & corrugated tank silhouette."""
    spokes = "".join(
        f'<line x1="0" y1="-155" x2="{28*math.cos(a):.1f}" y2="{-155+28*math.sin(a):.1f}" stroke="{ink}" stroke-width="1.8"/>'
        for a in [i * math.pi / 4.0 for i in range(8)]
    )
    return f"""
    <g transform="translate({cx}, {base_y}) scale({scale:.2f})">
      <line x1="-22" y1="0" x2="-4" y2="-155" stroke="{ink}" stroke-width="2.8"/>
      <line x1="22" y1="0" x2="4" y2="-155" stroke="{ink}" stroke-width="2.8"/>
      <line x1="-16" y1="-48" x2="16" y2="-48" stroke="{ink}" stroke-width="2.0"/>
      <line x1="-11" y1="-98" x2="11" y2="-98" stroke="{ink}" stroke-width="2.0"/>
      <polygon points="4,-155 42,-168 42,-146" fill="#7D8684" stroke="{ink}" stroke-width="2.0"/>
      <circle cx="0" cy="-155" r="29" fill="none" stroke="{ink}" stroke-width="2.6"/>
      {spokes}
      <rect x="34" y="-44" width="52" height="44" rx="4" fill="#858E8C" stroke="{ink}" stroke-width="2.2"/>
      <line x1="34" y1="-29" x2="86" y2="-29" stroke="{ink}" stroke-width="1.4"/>
      <line x1="34" y1="-15" x2="86" y2="-15" stroke="{ink}" stroke-width="1.4"/>
    </g>"""


@lru_cache(maxsize=24)
def build_ep002_environment(kind: str) -> Image.Image:
    """Build richly illustrated Paper Archive 2240x1260 storybook environment plates for Episode 002 V2."""
    ink = EP002_PALETTE["ink"]
    p = EP002_PALETTE

    if kind in ("wheatfield_golden", "wheatfield_damaged", "wheatfield_fence_gap", "wheatfield_barrier_fence"):
        wheat_col = p["wheat_gold"] if kind != "wheatfield_damaged" else "#A98E54"
        # Tier 1 (distant crop rows) + Tier 2 (dense mid-ground bearded wheat) + Tier 3 (front paddock edge)
        stalk_rows = []
        # Back-row dense wheat heads
        for idx in range(20, PLATE_W, 24):
            hv = 44 + (idx * 13) % 28
            yb = 710 + (idx % 4) * 12
            ln = ((idx % 7) - 3) * 2
            stalk_rows.append(
                f'<line x1="{idx}" y1="{yb}" x2="{idx+ln}" y2="{yb-hv}" stroke="#8B6C32" stroke-width="2.0" stroke-opacity="0.75"/>'
                f'<ellipse cx="{idx+ln}" cy="{yb-hv-6}" rx="4" ry="11" fill="#CEA960" stroke="{ink}" stroke-width="1.0" stroke-opacity="0.72"/>'
            )
        # Mid-and-near dense bearded wheat stalks + leaves
        for idx in range(10, PLATE_W, 18):
            h_var = 68 + (idx * 19) % 48
            lean = 22 if (kind == "wheatfield_damaged" and 560 < idx < 1720 and idx % 36 == 0) else ((idx % 5) - 2) * 4
            y_base = 842 + (idx % 4) * 14
            if kind == "wheatfield_damaged" and 660 < idx < 1560 and idx % 2 == 0:
                stalk_rows.append(
                    f'<line x1="{idx}" y1="{y_base}" x2="{idx+46}" y2="{y_base-12}" stroke="{p["wheat_deep"]}" stroke-width="3.4" stroke-linecap="round"/>'
                    f'<ellipse cx="{idx+50}" cy="{y_base-14}" rx="11" ry="4.5" fill="#B89958" stroke="{ink}" stroke-width="1.2"/>'
                )
            else:
                tx, ty = idx + lean, y_base - h_var
                fill_ear = p["wheat_bright"] if idx % 36 == 0 else p["wheat_gold"]
                stalk_rows.append(
                    f'<path d="M {idx} {y_base} Q {idx+lean*0.4:.1f} {y_base-h_var*0.5:.1f}, {tx} {ty}" fill="none" stroke="{p["wheat_umber"]}" stroke-width="2.7"/>'
                    f'<path d="M {idx+lean*0.3:.1f} {y_base-26} Q {idx+lean*0.3+14:.1f} {y_base-42}, {idx+lean*0.3+22:.1f} {y_base-36}" fill="none" stroke="#9B7A3B" stroke-width="1.8"/>'
                    f'<ellipse cx="{tx}" cy="{ty-9}" rx="5.6" ry="15" transform="rotate({lean*0.4:.1f} {tx} {ty-9})" fill="{fill_ear}" stroke="{ink}" stroke-width="1.4"/>'
                    f'<line x1="{tx}" y1="{ty-24}" x2="{tx+lean*0.2:.1f}" y2="{ty-36}" stroke="{ink}" stroke-width="1.0" stroke-opacity="0.65"/>'
                )
        stalks_svg = "".join(stalk_rows)

        # Farm tools / wooden wheelbarrow / water trough detail in mid-ground margin
        props_svg = f"""
        <!-- Wooden farm wheelbarrow & leaning pitchfork at left headland -->
        <g transform="translate(235, 868)">
          <polygon points="-58,-28 24,-34 38,-6 -46,-4" fill="#6F5137" stroke="{ink}" stroke-width="2.6"/>
          <line x1="-78" y1="-24" x2="46" y2="-4" stroke="#4F3824" stroke-width="5" stroke-linecap="round"/>
          <line x1="-42" y1="-4" x2="-48" y2="18" stroke="#4F3824" stroke-width="4.5"/>
          <circle cx="46" cy="2" r="18" fill="none" stroke="{ink}" stroke-width="4.5"/>
          <circle cx="46" cy="2" r="5" fill="{ink}"/>
          <line x1="-88" y1="16" x2="-74" y2="-78" stroke="#6B4D32" stroke-width="4.2"/>
          <path d="M -82 -78 L -66 -78 M -82 -78 L -80 -98 M -74 -78 L -72 -98 M -66 -78 L -64 -98" fill="none" stroke="#3B3D3C" stroke-width="2.4"/>
        </g>"""

        fence_svg = ""
        if kind == "wheatfield_fence_gap":
            posts = []
            for px in [190, 440, 690, 965, 1285, 1545, 1805, 2055]:
                tilt = -16 if px == 965 else (14 if px == 1285 else ((px % 3) - 1) * 1.5)
                posts.append(
                    f'<g transform="translate({px}, 892) rotate({tilt})">'
                    f'<rect x="-11" y="-142" width="22" height="152" rx="2" fill="#6B533B" stroke="{ink}" stroke-width="2.8"/>'
                    f'<line x1="-4" y1="-136" x2="-4" y2="4" stroke="#4B3826" stroke-width="2.0"/>'
                    f'<circle cx="0" cy="-108" r="2.6" fill="{ink}"/><circle cx="0" cy="-68" r="2.6" fill="{ink}"/><circle cx="0" cy="-28" r="2.6" fill="{ink}"/>'
                    f'</g>'
                )
            # Strainer diagonal brace + broken coiled wires at center gap
            fence_svg = (
                "".join(posts)
                + f'<line x1="195" y1="765" x2="432" y2="885" stroke="#5A442F" stroke-width="9"/>'
                + f'<line x1="195" y1="765" x2="432" y2="885" stroke="{ink}" stroke-width="2.4"/>'
                + f'<path d="M 140 784 L 948 798 M 1304 796 L 2120 784" stroke="{ink}" stroke-width="2.8"/>'
                + f'<path d="M 140 824 L 954 835 M 1298 832 L 2120 824" stroke="{ink}" stroke-width="2.8"/>'
                + f'<path d="M 140 862 L 960 870 M 1292 868 L 2120 862" stroke="{ink}" stroke-width="2.6"/>'
                + f'<path d="M 948 798 C 995 855, 1025 896, 1068 888 C 1085 882, 1065 862, 1048 875" fill="none" stroke="{ink}" stroke-width="2.8"/>'
                + f'<path d="M 1304 796 C 1255 856, 1228 894, 1192 886 C 1175 880, 1196 862, 1212 874" fill="none" stroke="{ink}" stroke-width="2.8"/>'
            )
        elif kind == "wheatfield_barrier_fence":
            posts = [
                f'<g transform="translate({px}, 892)">'
                f'<rect x="-10" y="-188" width="20" height="196" rx="2" fill="#5D4630" stroke="{ink}" stroke-width="2.8"/>'
                f'<line x1="-3" y1="-182" x2="-3" y2="2" stroke="#42301F" stroke-width="2.0"/>'
                f'</g>'
                for px in range(150, 2160, 175)
            ]
            braces = (
                f'<line x1="155" y1="720" x2="320" y2="888" stroke="#523D29" stroke-width="9"/>'
                f'<line x1="155" y1="720" x2="320" y2="888" stroke="{ink}" stroke-width="2.4"/>'
            )
            wires = [
                f'<line x1="90" y1="{wy}" x2="2170" y2="{wy}" stroke="{ink}" stroke-width="2.5"/>'
                for wy in (726, 756, 786, 816, 846, 872)
            ]
            # Vertical wire-mesh droppers between posts
            droppers = [
                f'<line x1="{dx}" y1="726" x2="{dx}" y2="872" stroke="{ink}" stroke-opacity="0.55" stroke-width="1.6"/>'
                for dx in range(195, 2120, 44)
            ]
            fence_svg = "".join(wires) + "".join(droppers) + braces + "".join(posts)

        gums_svg = (
            _gnarled_eucalyptus_svg(310, 608, 1.05, ink, p["dry_eucalyptus"], p["eucalyptus_deep"])
            + _gnarled_eucalyptus_svg(825, 596, 0.72, ink, p["eucalyptus_pale"], p["dry_eucalyptus"])
            + _gnarled_eucalyptus_svg(1660, 602, 1.15, ink, p["dry_eucalyptus"], p["eucalyptus_deep"])
            + _gnarled_eucalyptus_svg(1985, 612, 0.82, ink, p["dusty_olive"], p["eucalyptus_deep"])
            + _windmill_and_tank_svg(1285, 594, 0.76, ink)
        )

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <!-- Warm Parchment Wheatbelt Sky & Soft Cloud Bands -->
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <circle cx="1735" cy="225" r="105" fill="#F8EED8" opacity="0.90"/>
          <path d="M 210 215 Q 295 178, 385 196 Q 455 174, 535 204 L 195 208 Z" fill="#F6ECDA" opacity="0.72"/>
          <path d="M 1190 165 Q 1275 134, 1365 152 Q 1435 138, 1495 162 L 1175 165 Z" fill="#F6ECDA" opacity="0.65"/>

          <!-- Far Blue-Sage Mountain Range -->
          <path d="M 0 545 Q 340 468, 720 518 T 1480 492 T 2240 528 L 2240 660 L 0 660 Z"
                fill="#B5BDA8" stroke="{ink}" stroke-width="2.0"/>
          <!-- Mid-Distant Eucalyptus Ridge with Copperplate Hatching -->
          <path d="M 0 588 Q 440 525, 920 568 T 1760 552 T 2240 582 L 2240 720 L 0 720 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 0 588 Q 440 525, 920 568 T 1760 552 T 2240 582 L 2240 645 L 0 645 Z"
                fill="url(#hatch30)" opacity="0.22"/>

          {gums_svg}

          <!-- Layered Golden Wheat Sea -->
          <path d="M 0 606 Q 620 584, 1240 602 T 2240 594 L 2240 902 L 0 902 Z"
                fill="{wheat_col}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="0" y="610" width="{PLATE_W}" height="285" fill="url(#hatch30)" opacity="0.20"/>
          <!-- Subtle ploughed crop contour lines -->
          <path d="M 0 658 Q 760 640, 2240 656 M 0 715 Q 760 698, 2240 714" fill="none" stroke="#9B7939" stroke-width="2.0" stroke-opacity="0.45"/>
          {stalks_svg}
          {props_svg}

          <!-- Foreground Textured Australian Red-Earth Track, Wheel Ruts, Tussocks & Pebbles -->
          <path d="M 0 882 Q 740 864, 1480 884 T 2240 874 L 2240 1260 L 0 1260 Z"
                fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="0" y="885" width="{PLATE_W}" height="375" fill="url(#tuff_strata)" opacity="0.32"/>
          <path d="M 0 972 Q 660 952, 1380 982 T 2240 964" fill="none" stroke="{p['earth_deep']}" stroke-width="16" opacity="0.42"/>
          <path d="M 0 1034 Q 660 1014, 1380 1044 T 2240 1026" fill="none" stroke="{p['earth_deep']}" stroke-width="16" opacity="0.38"/>
          {''.join(f'<ellipse cx="{sx}" cy="{925 + (sx*17)%260}" rx="{8 + sx%7}" ry="{4 + sx%4}" fill="#8A4D31" stroke="{ink}" stroke-width="1.3" opacity="0.65"/>' for sx in range(110, 2180, 145))}
          {fence_svg}
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=501 + hash(kind) % 41)

    if kind in ("farmhouse_active", "farmhouse_abandoned", "farmhouse_drought"):
        abandoned = kind == "farmhouse_abandoned"
        wall_col = "#C8B89A" if abandoned else "#E7DBC2"
        roof_col = "#7E5942" if abandoned else "#8F6B52"
        ground_col = "#A86C4A" if kind != "farmhouse_drought" else "#BD7C54"
        cloud_svg = (
            f'<path d="M 880 225 Q 945 170, 1025 192 Q 1095 158, 1175 198 Q 1235 208, 1222 250 L 865 250 Z" '
            f'fill="#F7EFE0" stroke="{ink}" stroke-width="2.6"/>'
            if kind == "farmhouse_drought"
            else ""
        )
        gate_rot = 17 if abandoned else 0
        planks = "".join(
            f'<line x1="2" y1="{wy}" x2="518" y2="{wy}" stroke="{ink}" stroke-opacity="0.28" stroke-width="1.8"/>'
            for wy in range(138, 352, 18)
        )
        roof_ribs = "".join(
            f'<line x1="{260 + (rx-260)*0.18:.1f}" y1="36" x2="{rx}" y2="120" stroke="{ink}" stroke-opacity="0.26" stroke-width="1.8"/>'
            for rx in range(-20, 560, 28)
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <circle cx="420" cy="215" r="92" fill="#F8EED8" opacity="0.85"/>
          {cloud_svg}
          <path d="M 0 565 Q 480 505, 1040 548 T 2240 532 L 2240 720 L 0 720 Z" fill="#B2BAA5" stroke="{ink}" stroke-width="2.0"/>
          <path d="M 0 620 Q 560 565, 1180 605 T 2240 590 L 2240 805 L 0 805 Z"
                fill="{p['dusty_olive'] if not abandoned else '#8A8366'}" stroke="{ink}" stroke-width="2.6"/>
          {_gnarled_eucalyptus_svg(260, 635, 1.15, ink, p['dry_eucalyptus'], p['eucalyptus_deep'])}
          {_gnarled_eucalyptus_svg(980, 618, 0.85, ink, p['eucalyptus_pale'], p['dry_eucalyptus'])}
          {_windmill_and_tank_svg(740, 622, 0.88, ink)}

          <!-- Period Australian Corrugated-Iron & Weatherboard Settler Farmhouse -->
          <g transform="translate(1190, 435)">
            <!-- Brick chimney -->
            <rect x="395" y="12" width="46" height="92" fill="#8E4A36" stroke="{ink}" stroke-width="2.8"/>
            <rect x="389" y="6" width="58" height="10" fill="#6E3726" stroke="{ink}" stroke-width="2.2"/>
            <polygon points="-45,120 260,28 565,120" fill="{roof_col}" stroke="{ink}" stroke-width="3.2"/>
            {roof_ribs}
            <rect x="0" y="120" width="520" height="245" fill="{wall_col}" stroke="{ink}" stroke-width="3.2"/>
            {planks}
            <!-- Shaded Verandah fascia, fretwork brackets & posts -->
            <rect x="-15" y="120" width="550" height="16" fill="#6B4E38" stroke="{ink}" stroke-width="2.4"/>
            {''.join(f'<line x1="{px}" y1="136" x2="{px}" y2="365" stroke="{ink}" stroke-width="6"/><path d="M {px-22} 136 Q {px} 158, {px+22} 136" fill="none" stroke="{ink}" stroke-width="2.4"/>' for px in (22, 180, 340, 498))}
            <!-- Panelled front door & timber steps -->
            <rect x="222" y="185" width="78" height="180" fill="#5A4330" stroke="{ink}" stroke-width="2.8"/>
            <rect x="234" y="200" width="54" height="66" fill="#483424" stroke="{ink}" stroke-width="1.8"/>
            <rect x="208" y="352" width="106" height="15" fill="#785B42" stroke="{ink}" stroke-width="2.4"/>
            <!-- Multi-pane sash windows -->
            <rect x="68" y="182" width="88" height="94" fill="{'#3A3A36' if abandoned else '#DFCA9B'}" stroke="{ink}" stroke-width="2.6"/>
            <line x1="112" y1="182" x2="112" y2="276" stroke="{ink}" stroke-width="2.2"/>
            <line x1="68" y1="229" x2="156" y2="229" stroke="{ink}" stroke-width="2.2"/>
            <rect x="368" y="182" width="88" height="94" fill="{'#3A3A36' if abandoned else '#DFCA9B'}" stroke="{ink}" stroke-width="2.6"/>
            <line x1="412" y1="182" x2="412" y2="276" stroke="{ink}" stroke-width="2.2"/>
            <line x1="368" y1="229" x2="456" y2="229" stroke="{ink}" stroke-width="2.2"/>
            <!-- Corrugated rainwater tank on timber stand with brass tap & bucket -->
            <rect x="545" y="178" width="118" height="145" rx="8" fill="#7D8684" stroke="{ink}" stroke-width="2.8"/>
            {''.join(f'<line x1="545" y1="{ty}" x2="663" y2="{ty}" stroke="{ink}" stroke-width="1.8"/>' for ty in range(202, 315, 22))}
            <rect x="538" y="323" width="132" height="42" fill="#5E4530" stroke="{ink}" stroke-width="2.6"/>
            <polygon points="522,345 542,345 538,366 526,366" fill="#687070" stroke="{ink}" stroke-width="2.0"/>
          </g>

          <!-- Red-earth farmyard, split-rail fence, gate, chopping block & plough wheel -->
          <path d="M 0 798 Q 820 780, 2240 804 L 2240 1260 L 0 1260 Z"
                fill="{ground_col}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="0" y="802" width="{PLATE_W}" height="458" fill="url(#tuff_strata)" opacity="0.28"/>
          <!-- Split-rail paddock fence leading up to timber farm gate -->
          <line x1="80" y1="760" x2="440" y2="762" stroke="#5E4631" stroke-width="8"/>
          <line x1="80" y1="796" x2="440" y2="798" stroke="#5E4631" stroke-width="8"/>
          {''.join(f'<rect x="{fx}" y="732" width="18" height="96" fill="#523C29" stroke="{ink}" stroke-width="2.4"/>' for fx in (110, 270, 430, 680))}
          <g transform="translate(448, 826) rotate({gate_rot})">
            <rect x="0" y="-96" width="225" height="96" fill="none" stroke="#5E4631" stroke-width="9"/>
            <rect x="0" y="-96" width="225" height="96" fill="none" stroke="{ink}" stroke-width="2.2"/>
            <line x1="0" y1="-48" x2="225" y2="-48" stroke="#5E4631" stroke-width="7"/>
            <line x1="0" y1="0" x2="225" y2="-96" stroke="#5E4631" stroke-width="7"/>
          </g>
          <!-- Chopping block, firewood & iron plough wheel -->
          <g transform="translate(955, 842)">
            <rect x="-26" y="-28" width="52" height="34" rx="3" fill="#6E5037" stroke="{ink}" stroke-width="2.4"/>
            <line x1="-8" y1="-28" x2="18" y2="-62" stroke="#5A3F29" stroke-width="4.5"/>
            <polygon points="12,-66 32,-56 24,-44 8,-56" fill="#464A4B" stroke="{ink}" stroke-width="2.0"/>
            <circle cx="88" cy="-12" r="26" fill="none" stroke="{ink}" stroke-width="4.5"/>
            <circle cx="88" cy="-12" r="6" fill="{ink}"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=512 + hash(kind) % 37)

    if kind == "kitchen_interior":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D6C5A5"/>
          <!-- Vertical & horizontal VJ timber planked settler walls + dado rail -->
          <g stroke="{ink}" stroke-opacity="0.20" stroke-width="2">
            {''.join(f'<line x1="0" y1="{y}" x2="{PLATE_W}" y2="{y}"/>' for y in range(110, 640, 62))}
            {''.join(f'<line x1="{x}" y1="640" x2="{x}" y2="885"/>' for x in range(60, PLATE_W, 56))}
          </g>
          <rect x="0" y="632" width="{PLATE_W}" height="18" fill="#8C6848" stroke="{ink}" stroke-width="2.6"/>

          <!-- Kitchen wall shelf with flour/tea tins, enamel mugs & cast-iron kettle -->
          <g transform="translate(310, 355)">
            <rect x="0" y="58" width="440" height="16" rx="2" fill="#6D4B2F" stroke="{ink}" stroke-width="2.8"/>
            <polygon points="36,74 54,74 36,112" fill="#5A3D25" stroke="{ink}" stroke-width="2.2"/>
            <polygon points="386,74 404,74 404,112" fill="#5A3D25" stroke="{ink}" stroke-width="2.2"/>
            <rect x="38" y="-12" width="54" height="70" rx="4" fill="#87A4A6" stroke="{ink}" stroke-width="2.4"/>
            <rect x="104" y="2" width="48" height="56" rx="4" fill="#C5A15A" stroke="{ink}" stroke-width="2.4"/>
            <rect x="164" y="12" width="42" height="46" rx="3" fill="#B66D49" stroke="{ink}" stroke-width="2.4"/>
            <rect x="236" y="24" width="34" height="34" rx="3" fill="#F4EBDA" stroke="{ink}" stroke-width="2.2"/>
            <rect x="282" y="24" width="34" height="34" rx="3" fill="#F4EBDA" stroke="{ink}" stroke-width="2.2"/>
            <ellipse cx="368" cy="36" rx="36" ry="24" fill="#323536" stroke="{ink}" stroke-width="2.6"/>
            <path d="M 344 20 Q 368 -8, 392 20" fill="none" stroke="{ink}" stroke-width="4.5"/>
          </g>

          <!-- Framed sepia photograph on wall & hanging hat peg -->
          <rect x="935" y="245" width="155" height="195" rx="4" fill="#5E4029" stroke="{ink}" stroke-width="3.0"/>
          <rect x="951" y="261" width="123" height="163" fill="#E6D8BA" stroke="{ink}" stroke-width="2.0"/>
          <circle cx="1012" cy="322" r="24" fill="#9A886D"/>
          <path d="M 976 410 Q 1012 355, 1048 410 Z" fill="#7D6D56"/>

          <!-- Evening casement window showing twilight Wheatbelt ridge & windmill -->
          <rect x="1390" y="220" width="360" height="340" fill="#2A4043" stroke="{ink}" stroke-width="5.5"/>
          <circle cx="1655" cy="285" r="22" fill="#EFE4CC" opacity="0.75"/>
          <path d="M 1396 460 Q 1520 432, 1744 456 L 1744 554 L 1396 554 Z" fill="#5D6448"/>
          <line x1="1570" y1="220" x2="1570" y2="560" stroke="{ink}" stroke-width="5"/>
          <line x1="1390" y1="390" x2="1750" y2="390" stroke="{ink}" stroke-width="5"/>
          <!-- Gingham fabric curtains framing window -->
          <path d="M 1372 208 L 1438 208 L 1418 575 L 1365 575 Z" fill="#B66D49" stroke="{ink}" stroke-width="2.6"/>
          <path d="M 1702 208 L 1768 208 L 1775 575 L 1722 575 Z" fill="#B66D49" stroke="{ink}" stroke-width="2.6"/>

          <!-- Warm kerosene lamp glow -->
          <circle cx="1065" cy="635" r="460" fill="url(#lamp_glow)"/>

          <!-- Timber floorboards, braided rug & Farmhouse Kitchen Table -->
          <rect x="0" y="885" width="{PLATE_W}" height="375" fill="#8C6848" stroke="{ink}" stroke-width="3.4"/>
          <ellipse cx="1080" cy="1015" rx="490" ry="62" fill="#78846A" stroke="{ink}" stroke-width="2.6" opacity="0.75"/>
          <ellipse cx="1080" cy="1015" rx="390" ry="42" fill="#B66D49" stroke="{ink}" stroke-width="2.0" opacity="0.72"/>
          <rect x="700" y="752" width="760" height="32" rx="4" fill="#6D4B2F" stroke="{ink}" stroke-width="3.4"/>
          <polygon points="880,752 1280,752 1260,815 900,815" fill="#EAE0CA" stroke="{ink}" stroke-width="2.2"/>
          <rect x="760" y="784" width="28" height="205" fill="#5A3D25" stroke="{ink}" stroke-width="2.8"/>
          <rect x="1370" y="784" width="28" height="205" fill="#5A3D25" stroke="{ink}" stroke-width="2.8"/>
          <!-- Brass kerosene lamp, enamel mug & teapot on table -->
          <rect x="1235" y="708" width="48" height="44" rx="7" fill="#C5A15A" stroke="{ink}" stroke-width="2.6"/>
          <path d="M 1244 708 Q 1259 638, 1274 708 Z" fill="#F9ECC3" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1145" y="718" width="32" height="34" rx="3" fill="#EAE0CA" stroke="{ink}" stroke-width="2.2"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=521)

    if kind == "gov_office":
        # Floor-to-ceiling bookshelves with bound volumes, framed map, filing cabinet, desk blotter, ink bottles & lamp
        books = []
        book_cols = ["#6E382A", "#263B3D", "#7C6438", "#4B5648", "#5A3E2B", "#8A6D3B"]
        for row_i, sy in enumerate((255, 365, 475, 585)):
            books.append(f'<rect x="765" y="{sy+74}" width="470" height="14" fill="#4A311E" stroke="{ink}" stroke-width="2.2"/>')
            bx = 780
            idx_b = row_i * 11
            while bx < 1205:
                bw = 22 + (idx_b * 7) % 16
                bh = 56 + (idx_b * 11) % 18
                col = book_cols[idx_b % len(book_cols)]
                books.append(
                    f'<rect x="{bx}" y="{sy + 74 - bh}" width="{bw}" height="{bh}" rx="1.5" fill="{col}" stroke="{ink}" stroke-width="1.8"/>'
                    f'<line x1="{bx+3}" y1="{sy + 86 - bh}" x2="{bx+bw-3}" y2="{sy + 86 - bh}" stroke="#DAB973" stroke-width="1.6"/>'
                )
                bx += bw + 3
                idx_b += 1
        books_svg = "".join(books)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#DFD1B5"/>
          <line x1="0" y1="165" x2="{PLATE_W}" y2="165" stroke="#8C775B" stroke-width="4"/>
          <!-- Wainscoting paneling -->
          <rect x="0" y="680" width="{PLATE_W}" height="230" fill="#B9A685" stroke="{ink}" stroke-width="3.0"/>
          {''.join(f'<rect x="{px}" y="704" width="150" height="176" fill="none" stroke="#9B8869" stroke-width="2.2"/>' for px in range(40, PLATE_W, 190))}

          <!-- Steel-green Archival Filing Cabinet -->
          <rect x="240" y="315" width="225" height="555" fill="#505C58" stroke="{ink}" stroke-width="3.2"/>
          {''.join(f'<rect x="258" y="{y}" width="189" height="92" fill="#5F6D68" stroke="{ink}" stroke-width="2.2"/><rect x="330" y="{y+22}" width="46" height="18" fill="#EFE4CC" stroke="{ink}" stroke-width="1.4"/><rect x="335" y="{y+52}" width="36" height="12" fill="#C5A15A"/>' for y in (340, 452, 564, 676))}

          <!-- Built-in Departmental Bookshelves with Bound Parliamentary Volumes -->
          <rect x="750" y="225" width="500" height="475" fill="#5C3E28" stroke="{ink}" stroke-width="3.6"/>
          <rect x="765" y="240" width="470" height="448" fill="#3E291A"/>
          {books_svg}

          <!-- Framed Wall Map of Australia -->
          <rect x="515" y="255" width="195" height="165" fill="#5E4029" stroke="{ink}" stroke-width="3.0"/>
          <rect x="529" y="269" width="167" height="137" fill="#EAE0CA" stroke="{ink}" stroke-width="1.8"/>
          <ellipse cx="612" cy="338" rx="52" ry="34" fill="#C5A15A" stroke="{ink}" stroke-width="1.8"/>

          <!-- Tall Venetian-blind office window & warm light shaft -->
          <rect x="1540" y="195" width="340" height="445" fill="#F2E7D0" stroke="{ink}" stroke-width="4.5"/>
          {''.join(f'<line x1="1548" y1="{y}" x2="1872" y2="{y}" stroke="#8D7D62" stroke-width="3.2"/>' for y in range(220, 628, 22))}
          <polygon points="1540,195 1880,640 1320,900 1050,900" fill="#F8EED8" opacity="0.18"/>

          <!-- Brass Coat Stand with Fedora -->
          <line x1="1975" y1="350" x2="1975" y2="900" stroke="#5A3E28" stroke-width="9"/>
          <path d="M 1930 900 Q 1975 865, 2020 900" fill="none" stroke="#5A3E28" stroke-width="8"/>
          <ellipse cx="1975" cy="348" rx="42" ry="9" fill="#4A4B46" stroke="{ink}" stroke-width="2.2"/>
          <path d="M 1952 348 Q 1955 322, 1975 324 Q 1995 322, 1998 348 Z" fill="#595A54" stroke="{ink}" stroke-width="2.2"/>

          <!-- Polished Timber Floor & Carved Mahogany Official Desk -->
          <rect x="0" y="900" width="{PLATE_W}" height="360" fill="#7D5E42" stroke="{ink}" stroke-width="3.4"/>
          <rect x="740" y="735" width="810" height="230" fill="#5E4029" stroke="{ink}" stroke-width="3.6"/>
          <rect x="780" y="768" width="330" height="165" fill="#4E3420" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1180" y="768" width="330" height="165" fill="#4E3420" stroke="{ink}" stroke-width="2.2"/>
          <rect x="720" y="712" width="850" height="26" rx="3" fill="#4A311E" stroke="{ink}" stroke-width="3.2"/>

          <!-- Period Desk Accessories: Green Leather Blotter, Glass Ink Bottle, Stamp Rack, Brass Banker's Lamp & Wire Trays -->
          <polygon points="880,712 1175,712 1155,704 898,704" fill="#2B483B" stroke="{ink}" stroke-width="2.0"/>
          <!-- Glass inkwell & dip pen -->
          <rect x="1195" y="680" width="34" height="32" rx="4" fill="#263B3D" stroke="{ink}" stroke-width="2.4"/>
          <rect x="1204" y="671" width="16" height="10" fill="#C5A15A" stroke="{ink}" stroke-width="1.8"/>
          <line x1="1215" y1="678" x2="1248" y2="628" stroke="#232321" stroke-width="3.8" stroke-linecap="round"/>
          <!-- Rubber stamp rack -->
          <line x1="1262" y1="712" x2="1262" y2="672" stroke="#4A311E" stroke-width="4"/>
          <line x1="1312" y1="712" x2="1312" y2="672" stroke="#4A311E" stroke-width="4"/>
          <line x1="1254" y1="676" x2="1320" y2="676" stroke="#C5A15A" stroke-width="4"/>
          <rect x="1270" y="676" width="12" height="22" rx="2" fill="#8E3829" stroke="{ink}" stroke-width="1.6"/>
          <rect x="1290" y="676" width="12" height="22" rx="2" fill="#3B3A37" stroke="{ink}" stroke-width="1.6"/>
          <!-- Brass banker's desk lamp with emerald shade -->
          <rect x="1395" y="698" width="58" height="14" rx="3" fill="#C5A15A" stroke="{ink}" stroke-width="2.2"/>
          <line x1="1424" y1="698" x2="1424" y2="618" stroke="#C5A15A" stroke-width="7"/>
          <path d="M 1378 624 Q 1424 584, 1470 624 Z" fill="#2F5A48" stroke="{ink}" stroke-width="2.6"/>
          <!-- Tiered correspondence tray -->
          <rect x="755" y="668" width="148" height="44" fill="#E6D8BA" stroke="{ink}" stroke-width="2.4"/>
          <line x1="765" y1="688" x2="892" y2="688" stroke="#8E3829" stroke-width="2.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=531)

    if kind == "wa_map_campion":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#CBD6D4"/>
          <rect x="110" y="85" width="2020" height="1090" fill="{p['parchment']}" stroke="{ink}" stroke-width="5"/>
          <rect x="132" y="107" width="1976" height="1046" fill="none" stroke="{p['archive_teal']}" stroke-width="2.4" stroke-dasharray="14 10"/>
          <!-- Subtle latitude / longitude grid -->
          {''.join(f'<line x1="{gx}" y1="110" x2="{gx}" y2="1150" stroke="{p["archive_teal"]}" stroke-opacity="0.16" stroke-width="1.5"/>' for gx in range(360, 2000, 220))}
          {''.join(f'<line x1="135" y1="{gy}" x2="2105" y2="{gy}" stroke="{p["archive_teal"]}" stroke-opacity="0.16" stroke-width="1.5"/>' for gy in range(260, 1080, 180))}
          <path d="M 520 430 L 660 315 L 860 280 L 985 330 L 1140 275 L 1285 345 L 1365 245 L 1450 380
                   L 1640 555 L 1665 765 L 1525 915 L 1355 895 L 1215 805 L 1015 785 L 790 855 L 575 845
                   L 510 685 L 475 545 Z"
                fill="#DFCFAF" stroke="{ink}" stroke-width="4.2" stroke-linejoin="round"/>
          <!-- Tasmania -->
          <path d="M 1465 965 L 1525 965 L 1505 1025 L 1472 1018 Z" fill="#DFCFAF" stroke="{ink}" stroke-width="3.2"/>
          <line x1="965" y1="322" x2="965" y2="795" stroke="{p['archive_teal']}" stroke-width="3.2" stroke-dasharray="12 10"/>
          <ellipse cx="685" cy="735" rx="118" ry="80" transform="rotate(-24 685 735)"
                   fill="{p['wheat_gold']}" fill-opacity="0.62" stroke="#8A6A2F" stroke-width="2.8"/>
          <circle cx="705" cy="728" r="14" fill="#8E3829" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="585" cy="768" r="8" fill="{ink}"/>
          <circle cx="1565" cy="835" r="10" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.4"/>
          <g transform="translate(340, 860)">
            <circle cx="0" cy="0" r="56" fill="none" stroke="{ink}" stroke-width="2.4"/>
            <polygon points="0,-68 13,0 0,68 -13,0" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.2"/>
            <polygon points="-68,0 0,-13 68,0 0,13" fill="{p['wheat_gold']}" stroke="{ink}" stroke-width="2.2"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.5, seed=541)

    if kind == "railway_platform":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <circle cx="1840" cy="210" r="95" fill="#F8EED8" opacity="0.88"/>
          <path d="M 0 565 Q 620 510, 1360 548 T 2240 532 L 2240 770 L 0 770 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.5"/>
          {_gnarled_eucalyptus_svg(1920, 562, 0.86, ink, p['dry_eucalyptus'], p['eucalyptus_deep'])}

          <!-- Telegraph poles & Semaphore railway signal post -->
          {''.join(f'<line x1="{tx}" y1="430" x2="{tx}" y2="770" stroke="#5A4532" stroke-width="6"/><line x1="{tx-22}" y1="450" x2="{tx+22}" y2="450" stroke="#5A4532" stroke-width="4"/>' for tx in (980, 1845, 2090))}
          <line x1="0" y1="450" x2="2240" y2="450" stroke="{ink}" stroke-opacity="0.35" stroke-width="1.5"/>
          <g transform="translate(1055, 770)">
            <rect x="-6" y="-385" width="12" height="385" fill="#EAE0CA" stroke="{ink}" stroke-width="2.4"/>
            <polygon points="0,-355 74,-375 78,-355 0,-340" fill="#8E3829" stroke="{ink}" stroke-width="2.4"/>
          </g>

          <!-- Detailed 1932 Steam Locomotive, Tender & Timber Passenger Carriage -->
          <g transform="translate(150, 488)">
            <rect x="0" y="62" width="455" height="198" rx="8" fill="#5D3E2B" stroke="{ink}" stroke-width="3.2"/>
            <rect x="-10" y="54" width="475" height="14" rx="4" fill="#3E2A1D" stroke="{ink}" stroke-width="2.4"/>
            {''.join(f'<rect x="{wx}" y="96" width="66" height="72" rx="3" fill="#E8DEC6" stroke="{ink}" stroke-width="2.4"/><line x1="{wx}" y1="118" x2="{wx+66}" y2="118" stroke="{ink}" stroke-width="1.6"/>' for wx in (36, 134, 232, 330))}
            <!-- Locomotive cab, riveted boiler, brass steam dome, funnel & cowcatcher -->
            <rect x="472" y="44" width="132" height="196" fill="#353B3C" stroke="{ink}" stroke-width="3.4"/>
            <rect x="494" y="68" width="54" height="58" rx="4" fill="#EAE0CA" stroke="{ink}" stroke-width="2.4"/>
            <rect x="604" y="90" width="245" height="148" rx="14" fill="#2A2E2F" stroke="{ink}" stroke-width="3.6"/>
            <line x1="665" y1="90" x2="665" y2="238" stroke="#C5A15A" stroke-width="3.5"/>
            <line x1="755" y1="90" x2="755" y2="238" stroke="#C5A15A" stroke-width="3.5"/>
            <path d="M 685 90 Q 710 52, 735 90 Z" fill="#C5A15A" stroke="{ink}" stroke-width="2.6"/>
            <rect x="785" y="18" width="40" height="74" fill="#242728" stroke="{ink}" stroke-width="3.0"/>
            <polygon points="778,18 832,18 825,30 785,30" fill="#3A3F40" stroke="{ink}" stroke-width="2.4"/>
            <polygon points="849,195 896,258 849,258" fill="#3A3F40" stroke="{ink}" stroke-width="2.8"/>
            <!-- Spoked driving wheels & steel coupling rod -->
            <circle cx="555" cy="256" r="44" fill="#464A4B" stroke="{ink}" stroke-width="3.4"/>
            <circle cx="665" cy="256" r="44" fill="#464A4B" stroke="{ink}" stroke-width="3.4"/>
            <circle cx="775" cy="256" r="44" fill="#464A4B" stroke="{ink}" stroke-width="3.4"/>
            <line x1="555" y1="256" x2="775" y2="256" stroke="#C8C2B4" stroke-width="8" stroke-linecap="round"/>
          </g>

          <!-- Rural Campion Weatherboard Station House, Verandah Awning, Milk Churns & Luggage Barrow -->
          <rect x="1155" y="445" width="560" height="325" fill="#DDD0B4" stroke="{ink}" stroke-width="3.2"/>
          {''.join(f'<line x1="1158" y1="{wy}" x2="1712" y2="{wy}" stroke="{ink}" stroke-opacity="0.24" stroke-width="2"/>' for wy in range(472, 765, 24))}
          <polygon points="1115,445 1435,360 1755,445" fill="#7E5C45" stroke="{ink}" stroke-width="3.4"/>
          <rect x="1225" y="540" width="98" height="120" fill="#C9B896" stroke="{ink}" stroke-width="2.8"/>
          <line x1="1274" y1="540" x2="1274" y2="660" stroke="{ink}" stroke-width="2.2"/>
          <line x1="1225" y1="600" x2="1323" y2="600" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1385" y="530" width="114" height="240" fill="#6A4D36" stroke="{ink}" stroke-width="3.0"/>
          <rect x="1552" y="540" width="98" height="120" fill="#C9B896" stroke="{ink}" stroke-width="2.8"/>
          <line x1="1601" y1="540" x2="1601" y2="660" stroke="{ink}" stroke-width="2.2"/>
          <line x1="1552" y1="600" x2="1650" y2="600" stroke="{ink}" stroke-width="2.2"/>
          <!-- Station signboard + wooden waiting bench + milk cans + baggage trolley -->
          <rect x="1310" y="468" width="250" height="44" rx="4" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.8"/>
          <line x1="1345" y1="490" x2="1525" y2="490" stroke="#F4EBDA" stroke-width="5" stroke-dasharray="22 10"/>
          <!-- Waiting bench -->
          <rect x="1205" y="715" width="145" height="14" fill="#6E4E35" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1212" y="685" width="130" height="14" fill="#6E4E35" stroke="{ink}" stroke-width="2.0"/>
          <line x1="1220" y1="729" x2="1220" y2="770" stroke="{ink}" stroke-width="4"/>
          <line x1="1335" y1="729" x2="1335" y2="770" stroke="{ink}" stroke-width="4"/>
          <!-- Galvanized milk cans & wooden supply crates on platform -->
          <rect x="1665" y="698" width="36" height="72" rx="5" fill="#858E8C" stroke="{ink}" stroke-width="2.4"/>
          <rect x="1708" y="706" width="34" height="64" rx="5" fill="#78817F" stroke="{ink}" stroke-width="2.4"/>
          <rect x="1765" y="695" width="84" height="58" fill="#8A6C48" stroke="{ink}" stroke-width="2.6"/>
          <line x1="1765" y1="695" x2="1849" y2="753" stroke="{ink}" stroke-width="2.0"/>
          <circle cx="1785" cy="762" r="14" fill="#3A3A38" stroke="{ink}" stroke-width="2.4"/>
          <circle cx="1832" cy="762" r="14" fill="#3A3A38" stroke="{ink}" stroke-width="2.4"/>

          <!-- Timber station platform deck, iron rail line & red-earth forecourt -->
          <rect x="0" y="770" width="{PLATE_W}" height="118" fill="#8C6A4A" stroke="{ink}" stroke-width="3.2"/>
          {''.join(f'<line x1="{sx}" y1="872" x2="{sx-14}" y2="896" stroke="#4D3926" stroke-width="8"/>' for sx in range(40, PLATE_W, 64))}
          <line x1="0" y1="878" x2="{PLATE_W}" y2="878" stroke="#3B3F40" stroke-width="4.5"/>
          <rect x="0" y="892" width="{PLATE_W}" height="368" fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.2"/>
          <rect x="0" y="896" width="{PLATE_W}" height="364" fill="url(#tuff_strata)" opacity="0.28"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=551)

    if kind == "scrubland_open":
        shrubs = "".join(
            f'<g transform="translate({bx}, {728 + (bx%4)*24})" fill="{p["dry_eucalyptus"]}" stroke="{ink}" stroke-width="2.2">'
            f'<ellipse cx="-26" cy="7" rx="30" ry="18"/><ellipse cx="22" cy="8" rx="28" ry="16"/><ellipse cx="0" cy="-5" rx="34" ry="22" fill="#859177"/>'
            f'</g>'
            for bx in range(140, 2160, 215)
        )
        gums = (
            _gnarled_eucalyptus_svg(285, 658, 0.96, ink, p["dry_eucalyptus"], p["eucalyptus_deep"])
            + _gnarled_eucalyptus_svg(1120, 645, 0.72, ink, p["eucalyptus_pale"], p["dry_eucalyptus"])
            + _gnarled_eucalyptus_svg(1840, 655, 1.08, ink, p["dry_eucalyptus"], p["eucalyptus_deep"])
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <circle cx="1680" cy="215" r="98" fill="#F8EED8" opacity="0.86"/>
          <path d="M 0 515 Q 460 458, 980 498 T 1880 482 T 2240 508 L 2240 660 L 0 660 Z"
                fill="#B5BDA8" stroke="{ink}" stroke-width="2.0"/>
          <path d="M 0 555 Q 520 502, 1140 538 T 2240 522 L 2240 700 L 0 700 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 0 658 Q 680 632, 1460 662 T 2240 644 L 2240 885 L 0 885 Z"
                fill="{p['dusty_olive']}" stroke="{ink}" stroke-width="2.8"/>
          {gums}
          {shrubs}
          <!-- Uneven red-earth outback plain, rutted track, dry log & stones -->
          <path d="M 0 852 Q 540 830, 1180 862 T 2240 842 L 2240 1260 L 0 1260 Z"
                fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="0" y="856" width="{PLATE_W}" height="404" fill="url(#tuff_strata)" opacity="0.32"/>
          <path d="M 0 962 Q 580 938, 1180 976 T 2240 952" fill="none" stroke="{p['earth_deep']}" stroke-width="16" opacity="0.52"/>
          <path d="M 0 1016 Q 580 992, 1180 1028 T 2240 1005" fill="none" stroke="{p['earth_deep']}" stroke-width="16" opacity="0.48"/>
          <!-- Ground pebbles & low spinifex tufts on red-earth plain -->
          {''.join(f'<ellipse cx="{sx}" cy="{935 + (sx*19)%240}" rx="{9 + sx%6}" ry="{4 + sx%3}" fill="#8A4D31" stroke="{ink}" stroke-width="1.3" opacity="0.62"/>' for sx in range(140, 2140, 175))}
          {''.join(f'<path d="M {gx} 912 L {gx-14} 882 M {gx} 912 L {gx+2} 876 M {gx} 912 L {gx+16} 884" stroke="#6E6B47" stroke-width="2.6" stroke-linecap="round"/>' for gx in (380, 1690, 1940))}
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=561)

    if kind in ("press_room", "city_newsstand", "parliament_chamber", "settlers_hall"):
        if kind == "press_room":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D8C9AC"/>
              <!-- Brick/plaster industrial pressroom backdrop & hanging enamel lamps -->
              <rect x="0" y="680" width="{PLATE_W}" height="210" fill="#B6A486" stroke="{ink}" stroke-width="2.8"/>
              {''.join(f'<line x1="{lx}" y1="0" x2="{lx}" y2="175" stroke="{ink}" stroke-width="4"/><polygon points="{lx-58},215 {lx+58},215 {lx+22},175 {lx-22},175" fill="#2B483B" stroke="{ink}" stroke-width="2.6"/><circle cx="{lx}" cy="220" r="14" fill="#F9ECC3"/>' for lx in (620, 1460))}

              <!-- Detailed 1932 Geared Rotary Newspaper Printing Press -->
              <rect x="220" y="245" width="980" height="635" rx="14" fill="#353C3E" stroke="{ink}" stroke-width="4.2"/>
              <rect x="255" y="280" width="910" height="565" rx="8" fill="#434B4E" stroke="{ink}" stroke-width="2.4"/>
              <!-- Paper rolls & meshed iron gears -->
              <circle cx="455" cy="455" r="132" fill="#E8DEC6" stroke="{ink}" stroke-width="3.6"/>
              <circle cx="455" cy="455" r="38" fill="#5A6264" stroke="{ink}" stroke-width="2.8"/>
              <circle cx="795" cy="455" r="120" fill="#E8DEC6" stroke="{ink}" stroke-width="3.6"/>
              <circle cx="795" cy="455" r="36" fill="#5A6264" stroke="{ink}" stroke-width="2.8"/>
              <circle cx="635" cy="655" r="78" fill="#596164" stroke="{ink}" stroke-width="3.4" stroke-dasharray="14 8"/>
              <circle cx="635" cy="655" r="26" fill="#C5A15A" stroke="{ink}" stroke-width="2.4"/>
              <circle cx="985" cy="585" r="64" fill="#596164" stroke="{ink}" stroke-width="3.2" stroke-dasharray="12 7"/>
              <!-- Continuous moving newsprint web & delivery rollers -->
              <path d="M 455 323 L 795 335 L 1045 585 L 1085 658 L 1715 658" fill="none" stroke="#F4EBDA" stroke-width="30"/>
              <path d="M 455 323 L 795 335 L 1045 585 L 1085 658 L 1715 658" fill="none" stroke="{ink}" stroke-width="2.8"/>
              <!-- Editor's proof table, spike file & ink cans -->
              <rect x="1220" y="660" width="610" height="220" fill="#5E4530" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1205" y="644" width="640" height="22" fill="#4A311E" stroke="{ink}" stroke-width="2.8"/>
              <line x1="1735" y1="644" x2="1735" y2="578" stroke="{ink}" stroke-width="3.2"/>
              <polygon points="1712,625 1758,618 1752,598 1716,605" fill="#F4EBDA" stroke="{ink}" stroke-width="1.8"/>
              <rect x="0" y="880" width="{PLATE_W}" height="380" fill="#6F563F" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        elif kind == "city_newsstand":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#E8DCC2"/>
              <rect x="140" y="160" width="670" height="710" fill="#D2C1A0" stroke="{ink}" stroke-width="3.4"/>
              {''.join(f'<rect x="{wx}" y="{wy}" width="110" height="150" rx="4" fill="#5E6B6B" stroke="{ink}" stroke-width="2.6"/>' for wx in (215, 405, 595) for wy in (245, 455))}
              <rect x="850" y="215" width="640" height="655" fill="#C4B291" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1530" y="180" width="570" height="690" fill="#D7C7A8" stroke="{ink}" stroke-width="3.4"/>
              {''.join(f'<rect x="{wx}" y="265" width="115" height="155" rx="4" fill="#5E6B6B" stroke="{ink}" stroke-width="2.6"/>' for wx in (1605, 1815))}
              <!-- Striped canvas newsagent awning, wooden newspaper rack & A-frame placard -->
              <polygon points="815,505 1525,505 1565,602 775,602" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="3.4"/>
              {''.join(f'<line x1="{sx}" y1="505" x2="{sx-8}" y2="602" stroke="#EFE4CC" stroke-width="16" stroke-opacity="0.45"/>' for sx in range(865, 1515, 72))}
              <rect x="885" y="625" width="225" height="245" fill="#F4EBDA" stroke="{ink}" stroke-width="3.4"/>
              <rect x="905" y="648" width="185" height="42" fill="#8E3829"/>
              <line x1="912" y1="718" x2="1082" y2="718" stroke="{ink}" stroke-width="5"/>
              <line x1="912" y1="748" x2="1068" y2="748" stroke="{ink}" stroke-width="4"/>
              <!-- Stacked broadsheets on counter -->
              <rect x="1165" y="725" width="310" height="145" fill="#5C402B" stroke="{ink}" stroke-width="3.0"/>
              {''.join(f'<rect x="{1185 + i*95}" y="688" width="82" height="37" fill="#F4EBDA" stroke="{ink}" stroke-width="2.2"/>' for i in range(3))}
              <!-- Heritage cast-iron streetlamp -->
              <line x1="465" y1="415" x2="465" y2="870" stroke="#2D3132" stroke-width="12"/>
              <polygon points="438,415 492,415 480,355 450,355" fill="#F8EED8" stroke="{ink}" stroke-width="3.0"/>
              <rect x="0" y="870" width="{PLATE_W}" height="390" fill="#8C8373" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        elif kind == "parliament_chamber":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D8CAAE"/>
              <rect x="130" y="165" width="1980" height="725" fill="#6E4E35" stroke="{ink}" stroke-width="4.0"/>
              <rect x="190" y="220" width="1860" height="610" fill="#7D5A3E" stroke="{ink}" stroke-width="2.6"/>
              {''.join(f'<rect x="{px}" y="255" width="160" height="295" fill="#6B4B32" stroke="{ink}" stroke-width="2.2"/>' for px in range(235, 1960, 215))}
              <!-- Speaker's canopy crest in center -->
              <rect x="1015" y="340" width="210" height="415" fill="#563B25" stroke="{ink}" stroke-width="3.2"/>
              <circle cx="1120" cy="405" r="36" fill="#C5A15A" stroke="{ink}" stroke-width="2.4"/>
              <!-- Tiered Parliamentary green leather benches -->
              <rect x="245" y="615" width="735" height="125" rx="10" fill="#355849" stroke="{ink}" stroke-width="3.2"/>
              <rect x="1260" y="615" width="735" height="125" rx="10" fill="#355849" stroke="{ink}" stroke-width="3.2"/>
              <rect x="205" y="750" width="775" height="140" rx="10" fill="#2B483B" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1260" y="750" width="775" height="140" rx="10" fill="#2B483B" stroke="{ink}" stroke-width="3.4"/>
              <!-- Central despatch table with ceremonial mace & Hansard volumes -->
              <rect x="945" y="748" width="350" height="162" fill="#4E3420" stroke="{ink}" stroke-width="3.6"/>
              <rect x="975" y="716" width="84" height="32" fill="#6B462B" stroke="{ink}" stroke-width="2.4"/>
              <rect x="1180" y="716" width="84" height="32" fill="#6B462B" stroke="{ink}" stroke-width="2.4"/>
              <line x1="1035" y1="734" x2="1205" y2="734" stroke="#DAB973" stroke-width="8" stroke-linecap="round"/>
              <rect x="0" y="890" width="{PLATE_W}" height="370" fill="#465D52" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        else:  # settlers_hall
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
              <path d="M 0 605 Q 720 572, 2240 602 L 2240 840 L 0 840 Z" fill="{p['dusty_olive']}" stroke="{ink}" stroke-width="2.6"/>
              {_gnarled_eucalyptus_svg(320, 625, 1.08, ink, p['dry_eucalyptus'], p['eucalyptus_deep'])}
              {_gnarled_eucalyptus_svg(1920, 628, 1.05, ink, p['dry_eucalyptus'], p['eucalyptus_deep'])}
              <polygon points="540,442 1120,275 1700,442" fill="#7B5A43" stroke="{ink}" stroke-width="3.4"/>
              <rect x="595" y="442" width="1050" height="398" fill="#E3D5B9" stroke="{ink}" stroke-width="3.4"/>
              {''.join(f'<line x1="598" y1="{wy}" x2="1642" y2="{wy}" stroke="{ink}" stroke-opacity="0.22" stroke-width="2"/>' for wy in range(470, 835, 26))}
              <rect x="1040" y="585" width="160" height="255" fill="#5A412C" stroke="{ink}" stroke-width="3.2"/>
              <rect x="695" y="535" width="150" height="135" fill="#C9BA9B" stroke="{ink}" stroke-width="2.8"/>
              <line x1="770" y1="535" x2="770" y2="670" stroke="{ink}" stroke-width="2.2"/>
              <rect x="1395" y="535" width="150" height="135" fill="#C9BA9B" stroke="{ink}" stroke-width="2.8"/>
              <line x1="1470" y1="535" x2="1470" y2="670" stroke="{ink}" stroke-width="2.2"/>
              <!-- Noticeboard outside hall -->
              <rect x="895" y="565" width="95" height="115" fill="#6E4E35" stroke="{ink}" stroke-width="2.6"/>
              <rect x="908" y="580" width="32" height="40" fill="#F4EBDA"/>
              <rect x="946" y="586" width="30" height="36" fill="#EAE0CA"/>
              <rect x="0" y="840" width="{PLATE_W}" height="420" fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
              <rect x="0" y="844" width="{PLATE_W}" height="416" fill="url(#tuff_strata)" opacity="0.28"/>
            </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=575 + hash(kind) % 29)

    if kind == "negotiating_table_metaphor":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#CFC0A3"/>
          <rect x="135" y="115" width="1970" height="1030" rx="18" fill="#E7DABF" stroke="{ink}" stroke-width="4.5" stroke-dasharray="18 12"/>
          <!-- Tall sepia diplomatic drapery & ticking wall clock -->
          <path d="M 210 135 L 350 135 L 315 880 L 195 880 Z" fill="#8B6F52" stroke="{ink}" stroke-width="2.8" opacity="0.72"/>
          <path d="M 1890 135 L 2030 135 L 2045 880 L 1925 880 Z" fill="#8B6F52" stroke="{ink}" stroke-width="2.8" opacity="0.72"/>
          <g transform="translate(1120, 340)">
            <circle cx="0" cy="0" r="68" fill="#F4EBDA" stroke="#5A3D25" stroke-width="10"/>
            <circle cx="0" cy="0" r="68" fill="none" stroke="{ink}" stroke-width="2.8"/>
            <line x1="0" y1="0" x2="0" y2="-42" stroke="{ink}" stroke-width="4" stroke-linecap="round"/>
            <line x1="0" y1="0" x2="28" y2="14" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>
          </g>
          <circle cx="1120" cy="585" r="470" fill="url(#lamp_glow)" opacity="0.72"/>
          <!-- High-backed empty diplomatic chair on right side -->
          <rect x="1485" y="545" width="128" height="295" rx="8" fill="#7D5A3C" fill-opacity="0.28" stroke="{ink}" stroke-width="6"/>
          <rect x="1420" y="728" width="190" height="24" rx="3" fill="#6B4A31" stroke="{ink}" stroke-width="3.2"/>
          <line x1="1442" y1="752" x2="1442" y2="922" stroke="#5A3D25" stroke-width="12"/>
          <line x1="1592" y1="752" x2="1592" y2="922" stroke="#5A3D25" stroke-width="12"/>
          <!-- Long formal treaty table -->
          <rect x="615" y="712" width="1010" height="34" rx="4" fill="#5D3E27" stroke="{ink}" stroke-width="3.6"/>
          <rect x="685" y="746" width="32" height="180" fill="#49301D" stroke="{ink}" stroke-width="3.0"/>
          <rect x="1520" y="746" width="32" height="180" fill="#49301D" stroke="{ink}" stroke-width="3.0"/>
          <!-- Untouched wax-sealed treaty sheet, inkwell & pen on empty right end -->
          <polygon points="1285,710 1445,710 1465,688 1305,688" fill="#F6EFE0" stroke="{ink}" stroke-width="2.4"/>
          <circle cx="1378" cy="699" r="8" fill="#8E3829"/>
          <rect x="1235" y="684" width="26" height="28" rx="4" fill="#263B3D" stroke="{ink}" stroke-width="2.2"/>
          <line x1="1248" y1="686" x2="1272" y2="646" stroke="{ink}" stroke-width="3.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.5, seed=588)

    # Default: bushland_nest (Shots 10C-10D)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
      <circle cx="1650" cy="215" r="95" fill="#F8EED8" opacity="0.85"/>
      <path d="M 0 560 Q 640 515, 1360 555 T 2240 540 L 2240 790 L 0 790 Z"
            fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
      {_gnarled_eucalyptus_svg(720, 610, 0.85, ink, p['dry_eucalyptus'], p['eucalyptus_deep'])}
      <!-- Foreground bushland ghost-gum trunks with peeling bark & canopies -->
      <rect x="275" y="180" width="64" height="675" fill="#9A8D7A" stroke="{ink}" stroke-width="3.2"/>
      <path d="M 295 310 Q 312 385, 288 455 M 322 490 Q 332 560, 315 620" fill="none" stroke="#6B5E4E" stroke-width="3.2"/>
      <ellipse cx="305" cy="185" rx="185" ry="115" fill="{p['dry_eucalyptus']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="1820" y="210" width="58" height="650" fill="#9A8D7A" stroke="{ink}" stroke-width="3.2"/>
      <ellipse cx="1845" cy="205" rx="170" ry="105" fill="{p['dry_eucalyptus']}" stroke="{ink}" stroke-width="3.0"/>
      <path d="M 0 795 Q 840 772, 2240 802 L 2240 1260 L 0 1260 Z"
            fill="#A37C55" stroke="{ink}" stroke-width="3.4"/>
      <rect x="0" y="798" width="{PLATE_W}" height="462" fill="url(#tuff_strata)" opacity="0.28"/>
      <!-- Dry grass tussocks & detailed bark-and-grass ground nest with textured dark emerald-teal emu eggs -->
      {''.join(f'<path d="M {gx} 855 L {gx-14} 815 M {gx} 855 L {gx+2} 808 M {gx} 855 L {gx+16} 818" stroke="#6D6A46" stroke-width="3.2" stroke-linecap="round"/>' for gx in (580, 760, 1480, 1665))}
      <ellipse cx="1140" cy="948" rx="162" ry="50" fill="#77734E" stroke="{ink}" stroke-width="3.2"/>
      <ellipse cx="1140" cy="946" rx="135" ry="36" fill="#5D593B" stroke="{ink}" stroke-width="2.0"/>
      <ellipse cx="1095" cy="934" rx="29" ry="38" transform="rotate(-18 1095 934)" fill="#2B4A3E" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="1148" cy="936" rx="29" ry="38" transform="rotate(12 1148 936)" fill="#243F35" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="1192" cy="940" rx="28" ry="36" transform="rotate(26 1192 940)" fill="#315345" stroke="{ink}" stroke-width="2.6"/>
    </svg>"""
    return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=599)
