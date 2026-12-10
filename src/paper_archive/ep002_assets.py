"""Archive Entry 002 — The Great Emu War of 1932: Reusable Paper Archive Visual World & Character Library.

Implements Part 3 & Part 5 artistic standards:
- Episode-specific Australian Wheatbelt Paper Archive palette blended with core channel parchment/teal/charcoal.
- Character A (`farmer` + `farmer_partner`): middle-aged weathered settler, broad-brimmed hat, rolled sleeves,
  suspenders, boots, tired posture, expressive brows, recurring farm account book prop.
- Character B (`major_meredith`): upright military bearing, neatly maintained 1932 Australian service tunic,
  clipboard/notebook, controlled composure.
- Character C (`junior_soldier`): younger adult, slightly awkward posture, 1932 uniform & slouch hat,
  expressive brows, frequent sideways glances.
- Character D (`gov_official` + supporting `editor`, `colleague`, `mp_speaker`, `cinematographer`, `citizen`):
  1930s three-piece suit, round spectacles, tidy desk/stamps/papers.
- Character E (`EMU_01` + flock variants + striped chicks + `rabbit` silhouettes): recognizably accurate
  `Dromaius novaehollandiae` anatomy (shaggy #62594D plumage, small vestigial wings, long legs with three
  forward-facing toes, long neck, small dark head, slightly asymmetrical crown feather tuft on `EMU_01`,
  and restrained unimpressed eye/blink rig). Zero anthropomorphism, zero clothing/hands/uniforms.
- Layered reusable textured Paper Archive environment plates for all 10 narrative segments.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, Tuple

from PIL import Image, ImageDraw

from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .textures import (
    add_cutout_bevel_and_shadow,
    apply_paper_stock_grain,
    build_vignette_mask,
    svg_to_rgba,
)

# Episode 002 Official Palette (Part 3 specification + harmonic shading)
EP002_PALETTE: Dict[str, str] = {
    "wheat_gold": "#C5A15A",
    "wheat_bright": "#DAB973",
    "wheat_deep": "#9C7B3B",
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


@lru_cache(maxsize=8)
def ep002_frame_chrome(width: int = 1920, height: int = 1080) -> Image.Image:
    """Subtle archival paper deckle border & gentle shadowbox vignette (zero persistent text headers)."""
    vig = build_vignette_mask(width, height, strength=0.28, tint_hex="#1D1D1B").copy()
    d = ImageDraw.Draw(vig, "RGBA")
    ink = hex_to_rgb(EP002_PALETTE["charcoal"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    d.rectangle([0, 0, width - 1, height - 1], outline=(*parch, 150), width=6)
    d.rectangle([7, 7, width - 8, height - 8], outline=(*ink, 105), width=2)
    return vig


def draw_minimal_label(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int],
    text: str,
    bg_hex: str = "#263B3D",
    fg_hex: str = "#F4EBDA",
    font_size: int = 24,
) -> None:
    """Render a compact, mobile-readable archival location/date tag (used sparingly on <=12 shots)."""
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
        fill=(24, 24, 22, 95),
    )
    draw.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=5,
        fill=(*bg, 242),
        outline=(*ink, 255),
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - 2), text, fill=(*fg, 255), font=font)


# ===========================================================================
# CHARACTER E — EMU_01, FLOCK VARIANTS, STRIPED CHICKS & RABBITS
# ===========================================================================
@lru_cache(maxsize=600)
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
) -> Image.Image:
    """Render a crisp Paper Archive cutout emu (`Dromaius novaehollandiae`) with accurate anatomy."""
    ink = EP002_PALETTE["ink"]
    plum_main = ["#62594D", "#6B6153", "#585045"][plumage_variant % 3]
    plum_dark = ["#453E35", "#4D453B", "#3D372F"][plumage_variant % 3]
    plum_hi = ["#807566", "#8A7E6E", "#756B5D"][plumage_variant % 3]
    neck_col = EP002_PALETTE["emu_neck"]
    leg_col = "#544C42"

    # Base SVG coordinate box: 420 x 460, ground at y = 432, body center around (185, 245)
    W, H = 420, 460
    ph = stride_q

    if pose_mode == "run":
        body_y = 242 + 8.0 * math.sin(ph * 2.0)
        body_rot = 8.0
        a1 = 44.0 * math.sin(ph)
        k1 = 36.0 * max(0.0, -math.cos(ph))
        a2 = -44.0 * math.sin(ph)
        k2 = 36.0 * max(0.0, math.cos(ph))
        hx, hy = 315.0, 145.0 + 5.0 * math.sin(ph * 2.0)
    elif pose_mode == "walk":
        body_y = 245 + 4.0 * abs(math.sin(ph))
        body_rot = 2.0
        a1 = 22.0 * math.sin(ph)
        k1 = 18.0 * max(0.0, -math.cos(ph))
        a2 = -22.0 * math.sin(ph)
        k2 = 18.0 * max(0.0, math.cos(ph))
        hx, hy = 278.0 + 5.0 * math.sin(ph), 96.0
    elif pose_mode == "peck":
        # Smoothly bend long neck down into wheat/grass
        dip = 0.5 - 0.5 * math.cos(ph)
        body_y = 248.0
        body_rot = 10.0 * dip
        a1, k1, a2, k2 = 5.0, 3.0, -6.0, 4.0
        hx = 278.0 + 48.0 * dip
        hy = 98.0 + 235.0 * dip
    elif pose_mode == "alert":
        body_y = 242.0
        body_rot = -3.0
        a1, k1, a2, k2 = 4.0, 2.0, -5.0, 2.0
        hx, hy = 266.0, 74.0
    else:  # "stand"
        body_y = 246.0
        body_rot = 0.0
        a1, k1, a2, k2 = 5.0, 2.0, -6.0, 3.0
        hx, hy = 272.0, 92.0

    def _leg_svg(hip_x: float, hip_y: float, thigh_deg: float, shin_deg: float, tint: str) -> str:
        t_rad = math.radians(thigh_deg)
        kx = hip_x + 74.0 * math.sin(t_rad)
        ky = hip_y + 74.0 * math.cos(t_rad)
        # Bird tarsometatarsus angles backward slightly at ankle ("reverse knee"), then forward to 3 toes
        s_rad = math.radians(thigh_deg - 16.0 - shin_deg * 0.75)
        ax = kx + 76.0 * math.sin(s_rad)
        ay = min(428.0, ky + 76.0 * math.cos(s_rad))
        fx = ax + 14.0
        fy = min(432.0, ay + 12.0)
        return f"""
        <g stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
          <!-- Feathered upper drumstick -->
          <path d="M {hip_x-14:.1f} {hip_y:.1f} Q {(hip_x+kx)/2 - 12:.1f} {(hip_y+ky)/2:.1f}, {kx:.1f} {ky:.1f}"
                stroke="{plum_dark}" stroke-width="18" fill="none"/>
          <path d="M {hip_x:.1f} {hip_y:.1f} L {kx:.1f} {ky:.1f}" stroke="{tint}" stroke-width="10"/>
          <!-- Long powerful lower leg -->
          <line x1="{kx:.1f}" y1="{ky:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" stroke="{tint}" stroke-width="8.5"/>
          <line x1="{ax:.1f}" y1="{ay:.1f}" x2="{fx:.1f}" y2="{fy:.1f}" stroke="{tint}" stroke-width="7.5"/>
          <!-- Three forward-facing toes! -->
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+28:.1f}" y2="{fy:.1f}" stroke="{tint}" stroke-width="5.5"/>
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+22:.1f}" y2="{fy-6:.1f}" stroke="{tint}" stroke-width="4.5"/>
          <line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx+20:.1f}" y2="{fy+5:.1f}" stroke="{tint}" stroke-width="4.5"/>
        </g>"""

    back_leg = _leg_svg(176.0, body_y + 38.0, a2, k2, "#433C33")
    front_leg = _leg_svg(194.0, body_y + 40.0, a1, k1, leg_col)

    # Neck S-curve from chest (236, body_y - 18) to head (hx, hy)
    nx0, ny0 = 236.0, body_y - 18.0
    ctrl1_x, ctrl1_y = nx0 + 36.0, ny0 - 24.0
    ctrl2_x, ctrl2_y = hx - 22.0, (ny0 + hy) * 0.52

    # Asymmetrical crown tuft exclusively for recurring EMU_01
    tuft_svg = ""
    if is_emu01:
        tuft_svg = f"""
        <path d="M -6 -17 Q -14 -34, -23 -31 Q -14 -24, -10 -15" fill="{plum_dark}" stroke="{ink}" stroke-width="2.1"/>
        <path d="M 1 -18 Q -3 -38, -11 -40 Q -4 -28, -3 -17" fill="{plum_main}" stroke="{ink}" stroke-width="2.1"/>
        <path d="M 6 -16 Q 11 -29, 18 -27" fill="none" stroke="{ink}" stroke-width="2.0" stroke-linecap="round"/>
        """
    else:
        tuft_svg = f"""<path d="M -4 -17 Q -8 -25, -12 -24" fill="none" stroke="{ink}" stroke-width="2.0"/>"""

    lid_h = max(0.0, min(11.0, blink_q))

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      {back_leg}

      <!-- Long dark feathered S-neck -->
      <path d="M {nx0:.1f} {ny0:.1f} C {ctrl1_x:.1f} {ctrl1_y:.1f}, {ctrl2_x:.1f} {ctrl2_y:.1f}, {hx:.1f} {hy:.1f}"
            fill="none" stroke="{ink}" stroke-width="27" stroke-linecap="round"/>
      <path d="M {nx0:.1f} {ny0:.1f} C {ctrl1_x:.1f} {ctrl1_y:.1f}, {ctrl2_x:.1f} {ctrl2_y:.1f}, {hx:.1f} {hy:.1f}"
            fill="none" stroke="{neck_col}" stroke-width="21" stroke-linecap="round"/>
      <!-- Subtle pale blue-grey bare neck skin patch typical of Dromaius -->
      <path d="M {nx0+10:.1f} {ny0-18:.1f} C {ctrl1_x+2:.1f} {ctrl1_y-12:.1f}, {ctrl2_x+2:.1f} {ctrl2_y:.1f}, {hx-2:.1f} {hy+14:.1f}"
            fill="none" stroke="#6E7B7C" stroke-width="5.5" stroke-opacity="0.55" stroke-linecap="round"/>

      <!-- Shaggy layered gray-brown body -->
      <g transform="translate(175, {body_y:.1f}) rotate({body_rot:.1f})">
        <!-- Drooping shaggy tail plumes -->
        <path d="M -98 -6 Q -128 24, -122 58 Q -98 46, -86 58 Q -68 44, -56 52 Z"
              fill="{plum_dark}" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>
        <!-- Main body oval -->
        <path d="M -92 4 C -96 -54, -22 -74, 38 -52 C 78 -36, 86 6, 62 36 C 32 60, -58 58, -92 22 Z"
              fill="{plum_main}" stroke="{ink}" stroke-width="3.2"/>
        <path d="M -86 4 C -90 -48, -20 -68, 36 -48 C 72 -32, 78 4, 56 30"
              fill="url(#hatch30)" opacity="0.45"/>
        <!-- Layered shaggy paper feather tiers & small vestigial wing -->
        <path d="M -62 -36 Q -32 -18, -52 12 M -26 -46 Q 4 -24, -18 14 M 12 -42 Q 38 -20, 18 16"
              fill="none" stroke="{plum_dark}" stroke-width="3.0" stroke-linecap="round"/>
        <path d="M -44 -22 Q -18 -4, -34 24 M -6 -28 Q 18 -8, 2 22"
              fill="none" stroke="{plum_hi}" stroke-width="2.4" stroke-linecap="round"/>
        <!-- Small vestigial wing tucked on flank -->
        <path d="M -10 -12 Q 22 -6, 14 18 Q -4 14, -14 2 Z"
              fill="{plum_dark}" stroke="{ink}" stroke-width="2.3"/>
      </g>

      {front_leg}

      <!-- Small dark head, beak & unimpressed eye -->
      <g transform="translate({hx:.1f}, {hy:.1f}) rotate({head_tilt_q:.1f})">
        {tuft_svg}
        <ellipse cx="0" cy="0" rx="20" ry="16" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
        <!-- Straight dark ratite beak -->
        <path d="M 16 -5 L 45 1 L 16 7 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
        <line x1="17" y1="1.5" x2="42" y2="1.5" stroke="{ink}" stroke-width="1.6"/>
        <!-- Amber-ochre eye + pupil + restrained unimpressed flat brow lid -->
        <circle cx="5" cy="-3" r="6.2" fill="#D89B3C" stroke="{ink}" stroke-width="1.8"/>
        <circle cx="{5.5 + pupil_q:.1f}" cy="-2.8" r="2.7" fill="{ink}"/>
        <circle cx="{4.2 + pupil_q*0.5:.1f}" cy="-4.2" r="1.0" fill="#F6EFE0"/>
        <!-- Heavy unimpressed upper eyelid / brow ridge -->
        <rect x="-2" y="-10" width="15" height="{3.6 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
        <line x1="-2" y1="{-6.4 + lid_h:.1f}" x2="14" y2="{-5.2 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
      </g>
    </svg>"""

    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    scale = height_px / float(H)
    out_w = max(24, int(round(W * scale)))
    rgba = rgba.resize((out_w, height_px), Image.Resampling.LANCZOS)
    rgba = _fast_sprite_grain(rgba, strength=11.0, seed=202 + plumage_variant)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=2, shadow_offset=(6, 8), shadow_blur=5.0, shadow_opacity=0.38)


@lru_cache(maxsize=1)
def _master_ep002_grain() -> "np.ndarray":
    import numpy as np
    from .textures import _paper_grain_field
    return _paper_grain_field(2400, 2000, seed=202, laid_lines=True)


def _fast_sprite_grain(img: Image.Image, strength: float = 11.0, seed: int = 202) -> Image.Image:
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


def render_emu(
    height_px: int = 320,
    facing: int = 1,
    is_emu01: bool = True,
    pose_mode: str = "stand",
    stride_phase: float = 0.0,
    head_tilt: float = 0.0,
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
    plumage_variant: int = 0,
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
    )


@lru_cache(maxsize=128)
def render_emu_wheat_head(
    height_px: int = 190,
    facing: int = 1,
    is_emu01: bool = True,
    head_tilt: float = 0.0,
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
) -> Image.Image:
    """Render an emu neck and head rising cleanly out of tall golden wheat (for Shots 01B, 01C & Thumbnails)."""
    ink = EP002_PALETTE["ink"]
    neck_col = EP002_PALETTE["emu_neck"]
    plum_dark = EP002_PALETTE["emu_dark"]
    plum_main = EP002_PALETTE["emu_plumage"]
    W, H = 180, 240
    tuft = (
        f'<path d="M -6 -17 Q -14 -35, -24 -32 Q -14 -24, -10 -15" fill="{plum_dark}" stroke="{ink}" stroke-width="2.2"/>'
        f'<path d="M 1 -18 Q -3 -39, -11 -41 Q -4 -28, -3 -17" fill="{plum_main}" stroke="{ink}" stroke-width="2.2"/>'
        if is_emu01
        else f'<path d="M -4 -17 Q -8 -26, -13 -24" fill="none" stroke="{ink}" stroke-width="2.0"/>'
    )
    lid_h = max(0.0, min(10.0, _q(lid_drop, 1.0)))
    pq = _q(max(-2.5, min(2.5, pupil_dx)), 0.5)
    tq = _q(head_tilt, 2.0)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <path d="M 76 226 C 74 175, 82 122, 88 68" fill="none" stroke="{ink}" stroke-width="30" stroke-linecap="round"/>
      <path d="M 76 226 C 74 175, 82 122, 88 68" fill="none" stroke="{neck_col}" stroke-width="24" stroke-linecap="round"/>
      <g transform="translate(90, 64) rotate({tq:.1f})">
        {tuft}
        <ellipse cx="0" cy="0" rx="22" ry="17" fill="{neck_col}" stroke="{ink}" stroke-width="2.8"/>
        <path d="M 17 -5 L 48 1 L 17 7 Z" fill="#2A2826" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
        <circle cx="5" cy="-3" r="6.6" fill="#D89B3C" stroke="{ink}" stroke-width="1.8"/>
        <circle cx="{5.5 + pq:.1f}" cy="-2.8" r="2.9" fill="{ink}"/>
        <rect x="-3" y="-10.5" width="16" height="{3.8 + lid_h:.1f}" rx="1.5" fill="{neck_col}"/>
        <line x1="-3" y1="{-6.6 + lid_h:.1f}" x2="14" y2="{-5.4 + lid_h*0.85:.1f}" stroke="{ink}" stroke-width="2.5" stroke-linecap="round"/>
      </g>
      <!-- Foreground golden wheat clump cleanly masking neck emergence inside crop -->
      <path d="M 28 236 Q 78 210, 128 236 Z" fill="#C5A15A" stroke="{ink}" stroke-width="2.2"/>
      <line x1="48" y1="234" x2="40" y2="196" stroke="#9C7B3B" stroke-width="2.6"/>
      <ellipse cx="39" cy="190" rx="5" ry="12" transform="rotate(-8 39 190)" fill="#DAB973" stroke="{ink}" stroke-width="1.5"/>
      <line x1="68" y1="234" x2="66" y2="190" stroke="#9C7B3B" stroke-width="2.6"/>
      <ellipse cx="66" cy="184" rx="5" ry="12" fill="#DAB973" stroke="{ink}" stroke-width="1.5"/>
      <line x1="88" y1="234" x2="92" y2="193" stroke="#9C7B3B" stroke-width="2.6"/>
      <ellipse cx="93" cy="187" rx="5" ry="12" transform="rotate(7 93 187)" fill="#DAB973" stroke="{ink}" stroke-width="1.5"/>
      <line x1="108" y1="234" x2="116" y2="198" stroke="#9C7B3B" stroke-width="2.6"/>
      <ellipse cx="117" cy="192" rx="5" ry="12" transform="rotate(12 117 192)" fill="#DAB973" stroke="{ink}" stroke-width="1.5"/>
    </svg>"""
    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    out_w = max(20, int(round(W * (height_px / float(H)))))
    rgba = rgba.resize((out_w, height_px), Image.Resampling.LANCZOS)
    rgba = _fast_sprite_grain(rgba, strength=10.0, seed=219)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=2, shadow_offset=(5, 7), shadow_blur=4.5, shadow_opacity=0.35)


@lru_cache(maxsize=96)
def _render_emu_chick_cached(height_px: int, facing: int, stride_q: float) -> Image.Image:
    """Render an accurate longitudinally striped cream-and-brown emu chick (Shot 10E)."""
    ink = EP002_PALETTE["ink"]
    W, H = 180, 190
    s1 = 12.0 * math.sin(stride_q)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <line x1="82" y1="122" x2="{78 - s1:.1f}" y2="176" stroke="#4D463D" stroke-width="5.5" stroke-linecap="round"/>
      <line x1="{78 - s1:.1f}" y1="176" x2="{92 - s1:.1f}" y2="176" stroke="{ink}" stroke-width="4.5" stroke-linecap="round"/>
      <line x1="94" y1="122" x2="{96 + s1:.1f}" y2="176" stroke="#5A5248" stroke-width="5.5" stroke-linecap="round"/>
      <line x1="{96 + s1:.1f}" y1="176" x2="{110 + s1:.1f}" y2="176" stroke="{ink}" stroke-width="4.5" stroke-linecap="round"/>
      <path d="M 98 102 Q 112 74, 114 52" fill="none" stroke="#DFD2B7" stroke-width="16" stroke-linecap="round"/>
      <path d="M 98 102 Q 112 74, 114 52" fill="none" stroke="{ink}" stroke-width="2.4" stroke-dasharray="18 200"/>
      <ellipse cx="82" cy="108" rx="34" ry="24" fill="#DFD2B7" stroke="{ink}" stroke-width="2.8"/>
      <!-- Characteristic longitudinal dark stripes of emu chicks -->
      <path d="M 54 102 Q 82 94, 110 102 M 52 110 Q 82 104, 108 111 M 58 118 Q 82 114, 104 118"
            fill="none" stroke="#4A4035" stroke-width="3.6" stroke-linecap="round"/>
      <circle cx="115" cy="48" r="12" fill="#DFD2B7" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 106 42 Q 115 39, 123 43" fill="none" stroke="#4A4035" stroke-width="2.8"/>
      <polygon points="125,46 140,49 125,52" fill="#302E2B" stroke="{ink}" stroke-width="2.0"/>
      <circle cx="118" cy="47" r="2.8" fill="{ink}"/>
    </svg>"""
    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    out_w = max(18, int(round(W * (height_px / float(H)))))
    rgba = rgba.resize((out_w, height_px), Image.Resampling.LANCZOS)
    return add_cutout_bevel_and_shadow(_fast_sprite_grain(rgba, strength=9.0, seed=225), bevel_px=1)


def render_emu_chick(height_px: int = 115, facing: int = 1, stride_q: float = 0.0) -> Image.Image:
    return _render_emu_chick_cached(int(height_px), 1 if facing >= 0 else -1, _q(stride_q % (2.0 * math.pi), 0.45))


@lru_cache(maxsize=64)
def render_rabbit(height_px: int = 92, facing: int = 1, pose: str = "pause", ear_tilt: float = 0.0) -> Image.Image:
    """Render an illustrated Paper Archive wild rabbit silhouette/cutout for Shots 03F & 03G."""
    ink = EP002_PALETTE["ink"]
    fur = "#8A7B67"
    fur_hi = "#B7A890"
    W, H = 170, 150
    et = _q(ear_tilt, 3.0)
    hop_y = -14.0 if pose == "hop" else 0.0
    body_rot = -12.0 if pose == "hop" else 0.0
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <g transform="translate(82, {98 + hop_y:.1f}) rotate({body_rot:.1f})">
        <circle cx="-44" cy="8" r="10" fill="#EAE0CA" stroke="{ink}" stroke-width="2.3"/>
        <ellipse cx="-8" cy="4" rx="36" ry="23" fill="{fur}" stroke="{ink}" stroke-width="2.8"/>
        <path d="M -26 16 Q -8 24, 16 16" fill="none" stroke="{fur_hi}" stroke-width="4.0"/>
        <!-- Hind haunch & foot -->
        <ellipse cx="-20" cy="16" rx="16" ry="13" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -30 28 L 0 28" stroke="{ink}" stroke-width="5.5" stroke-linecap="round"/>
        <!-- Forelegs -->
        <line x1="16" y1="18" x2="{28 if pose=='hop' else 20}" y2="{24 if pose=='hop' else 29}" stroke="{fur}" stroke-width="6.5" stroke-linecap="round"/>
        <line x1="16" y1="18" x2="{28 if pose=='hop' else 20}" y2="{24 if pose=='hop' else 29}" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>
        <!-- Head & alert ears -->
        <g transform="translate(26, -12)">
          <g transform="rotate({et:.1f})">
            <ellipse cx="-6" cy="-28" rx="6" ry="21" transform="rotate(-10)" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
            <ellipse cx="3" cy="-27" rx="5.5" ry="20" transform="rotate(8)" fill="{fur}" stroke="{ink}" stroke-width="2.4"/>
            <ellipse cx="3" cy="-27" rx="2.6" ry="13" transform="rotate(8)" fill="#C99E8E"/>
          </g>
          <ellipse cx="4" cy="0" rx="17" ry="13" fill="{fur}" stroke="{ink}" stroke-width="2.6"/>
          <circle cx="10" cy="-3" r="3.2" fill="{ink}"/>
          <circle cx="9.2" cy="-4" r="1.0" fill="#F4EBDA"/>
          <circle cx="21" cy="1" r="2.2" fill="#5A3F37"/>
        </g>
      </g>
    </svg>"""
    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    out_w = max(18, int(round(W * (height_px / float(H)))))
    rgba = rgba.resize((out_w, height_px), Image.Resampling.LANCZOS)
    return add_cutout_bevel_and_shadow(apply_paper_stock_grain(rgba, strength=9.0, seed=233), bevel_px=1)


# ===========================================================================
# CHARACTERS A, B, C, D & SUPPORTING HUMAN RIG
# ===========================================================================
@lru_cache(maxsize=640)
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
) -> Image.Image:
    """Articulated 1932 adult-editorial Paper Archive human character rig."""
    ink = EP002_PALETTE["ink"]
    W, H = 300, 460

    # Role wardrobe styling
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
    elif role == "farmer_partner":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#7D8B74"
        vest_col = "#DFD3B9"  # apron
        suspender_col = None
        trouser_col = "#5E5449"  # long work skirt
        hat_kind = "pinned_bun"
        spectacles = False
        mustache = False
        rolled_sleeves = True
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
    elif role == "editor":
        skin = EP002_PALETTE["skin_light"]
        torso_col = "#EAE0CA"
        vest_col = "#46423C"
        suspender_col = None
        trouser_col = "#373633"
        hat_kind = "visor_hair"
        spectacles = True
        mustache = False
        rolled_sleeves = True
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
    else:  # "citizen" / neighbor farmer
        skin = EP002_PALETTE["skin_weathered"]
        torso_col = "#697164"
        vest_col = None
        suspender_col = None
        trouser_col = "#41433F"
        hat_kind = "fedora"
        spectacles = False
        mustache = False
        rolled_sleeves = False

    hip_x, hip_y = 145.0, (295.0 if seated else 276.0)
    sw = 18.0 * math.sin(walk_q) if not seated else 0.0

    # Legs / Skirt
    if role == "farmer_partner":
        legs_svg = f"""
        <path d="M 118 270 L 104 408 L 184 408 L 170 270 Z" fill="{trouser_col}" stroke="{ink}" stroke-width="3.0"/>
        <rect x="118" y="408" width="22" height="22" rx="4" fill="#3A2A1E" stroke="{ink}" stroke-width="2.4"/>
        <rect x="150" y="408" width="22" height="22" rx="4" fill="#3A2A1E" stroke="{ink}" stroke-width="2.4"/>
        """
    elif seated:
        legs_svg = f"""
        <!-- Built-in wooden chair behind seated character -->
        <rect x="96" y="198" width="12" height="226" rx="3" fill="#5A3D25" stroke="{ink}" stroke-width="2.5"/>
        <rect x="96" y="304" width="84" height="13" rx="2" fill="#6D4B2F" stroke="{ink}" stroke-width="2.5"/>
        <rect x="164" y="317" width="11" height="107" fill="#5A3D25" stroke="{ink}" stroke-width="2.3"/>
        <path d="M 132 292 L 196 296 L 198 414" fill="none" stroke="{ink}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 132 292 L 196 296 L 198 414" fill="none" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="186" y="410" width="34" height="16" rx="5" fill="#2E241C" stroke="{ink}" stroke-width="2.4"/>
        """
    else:
        lx1, lx2 = 135.0 - sw, 158.0 + sw
        legs_svg = f"""
        <!-- Back leg -->
        <line x1="138" y1="{hip_y:.1f}" x2="{lx1:.1f}" y2="414" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <line x1="138" y1="{hip_y:.1f}" x2="{lx1:.1f}" y2="414" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <rect x="{lx1-10:.1f}" y="410" width="34" height="18" rx="5" fill="#34261B" stroke="{ink}" stroke-width="2.5"/>
        <!-- Front leg -->
        <line x1="152" y1="{hip_y:.1f}" x2="{lx2:.1f}" y2="416" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <line x1="152" y1="{hip_y:.1f}" x2="{lx2:.1f}" y2="416" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <rect x="{lx2-10:.1f}" y="412" width="35" height="18" rx="5" fill="#3D2D20" stroke="{ink}" stroke-width="2.5"/>
        """

    # Torso details (suspenders, Sam Browne officer belt, suit lapels, apron)
    torso_detail = ""
    if suspender_col == "sam_browne":
        torso_detail = f"""
        <line x1="-26" y1="-88" x2="24" y2="0" stroke="#5B3922" stroke-width="7.5"/>
        <rect x="-32" y="-10" width="64" height="11" fill="#5B3922" stroke="{ink}" stroke-width="2.0"/>
        <rect x="2" y="-11" width="11" height="13" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>
        <rect x="-22" y="-66" width="16" height="18" rx="2" fill="{torso_col}" stroke="{ink}" stroke-width="1.8"/>
        <rect x="8" y="-66" width="16" height="18" rx="2" fill="{torso_col}" stroke="{ink}" stroke-width="1.8"/>
        """
    elif suspender_col == "webbing":
        torso_detail = f"""
        <line x1="-20" y1="-90" x2="-18" y2="-4" stroke="#766F52" stroke-width="6"/>
        <line x1="20" y1="-90" x2="18" y2="-4" stroke="#766F52" stroke-width="6"/>
        <rect x="-31" y="-10" width="62" height="10" fill="#766F52" stroke="{ink}" stroke-width="1.8"/>
        """
    elif suspender_col:
        torso_detail = f"""
        <line x1="-18" y1="-90" x2="-16" y2="0" stroke="{suspender_col}" stroke-width="6.5"/>
        <line x1="18" y1="-90" x2="16" y2="0" stroke="{suspender_col}" stroke-width="6.5"/>
        <rect x="-20" y="-36" width="8" height="7" fill="#B5985A" stroke="{ink}" stroke-width="1.4"/>
        <rect x="12" y="-36" width="8" height="7" fill="#B5985A" stroke="{ink}" stroke-width="1.4"/>
        """
    elif vest_col and role in ("gov_official", "mp_speaker", "mp_listener", "colleague"):
        torso_detail = f"""
        <polygon points="-14,-92 14,-92 4,-34 -4,-34" fill="{vest_col}" stroke="{ink}" stroke-width="1.8"/>
        <polygon points="-2,-86 3,-86 5,-46 0,-40 -5,-46" fill="#7B3528" stroke="{ink}" stroke-width="1.4"/>
        """
    elif vest_col and role == "farmer_partner":
        torso_detail = f"""
        <path d="M -22 -58 L 24 -58 L 28 4 L -24 4 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.0"/>
        """
    elif vest_col and role == "editor":
        torso_detail = f"""
        <path d="M -28 -88 L 28 -88 L 30 -2 L -28 -2 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.2"/>
        <polygon points="-10,-90 10,-90 3,-52 -3,-52" fill="#EAE0CA"/>
        """

    # Hat / Hair styling
    if hat_kind == "broad_felt":
        hat_svg = f"""
        <ellipse cx="2" cy="-22" rx="46" ry="9" fill="#6D583F" stroke="{ink}" stroke-width="2.6"/>
        <path d="M -24 -22 Q -22 -52, -4 -48 Q 6 -44, 14 -48 Q 26 -50, 26 -22 Z" fill="#7C6549" stroke="{ink}" stroke-width="2.6"/>
        <rect x="-23" y="-28" width="48" height="6" fill="#473624"/>
        """
    elif hat_kind == "officer_cap":
        hat_svg = f"""
        <path d="M -24 -24 L 26 -24 L 32 -40 Q 2 -52, -28 -40 Z" fill="{EP002_PALETTE['khaki_tunic']}" stroke="{ink}" stroke-width="2.6"/>
        <rect x="-24" y="-29" width="49" height="7" fill="#5B3922" stroke="{ink}" stroke-width="1.8"/>
        <path d="M 14 -23 L 38 -16 L 22 -16 Z" fill="#2A2118" stroke="{ink}" stroke-width="2.0"/>
        """
    elif hat_kind == "slouch_hat":
        hat_svg = f"""
        <ellipse cx="2" cy="-22" rx="42" ry="8" fill="#7D724D" stroke="{ink}" stroke-width="2.5"/>
        <!-- Iconic turned-up Australian slouch brim side -->
        <path d="M -36 -22 Q -38 -48, -18 -42 L -16 -22 Z" fill="#6B6140" stroke="{ink}" stroke-width="2.3"/>
        <path d="M -20 -22 Q -18 -49, 2 -47 Q 22 -48, 24 -22 Z" fill="#897E56" stroke="{ink}" stroke-width="2.5"/>
        """
    elif hat_kind == "pinned_bun":
        hat_svg = f"""
        <circle cx="-26" cy="-14" r="12" fill="#4E3B2B" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -24 -16 C -24 -42, 22 -42, 24 -18 C 12 -28, -12 -28, -24 -16 Z" fill="#5B4634" stroke="{ink}" stroke-width="2.4"/>
        """
    elif hat_kind == "flat_cap":
        hat_svg = f"""
        <path d="M -26 -22 Q -24 -42, 16 -38 L 36 -22 Z" fill="#5C5343" stroke="{ink}" stroke-width="2.5"/>
        """
    elif hat_kind == "fedora":
        hat_svg = f"""
        <ellipse cx="2" cy="-22" rx="38" ry="7" fill="#4A4B46" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -21 -22 Q -18 -46, 2 -44 Q 20 -45, 22 -22 Z" fill="#595A54" stroke="{ink}" stroke-width="2.4"/>
        """
    else:  # neatly parted 1930s hair
        hat_svg = f"""
        <path d="M -24 -15 C -26 -42, 20 -44, 24 -20 C 14 -30, -10 -30, -24 -15 Z" fill="#3B332B" stroke="{ink}" stroke-width="2.4"/>
        """

    # Facial expressions (restrained adult editorial micro-acting)
    brow_y = -11.0
    brow_rot = 0.0
    mouth_d = "M 6 12 L 18 12"
    if expr == "concerned":
        brow_y, brow_rot = -13.0, -11.0
        mouth_d = "M 6 14 Q 12 11, 18 14"
    elif expr == "perplexed":
        brow_y, brow_rot = -14.0, -15.0
        mouth_d = "M 7 13 L 16 12"
    elif expr == "relieved":
        brow_y, brow_rot = -12.5, -4.0
        mouth_d = "M 6 12 Q 12 16, 18 12"
    elif expr == "composed":
        brow_y, brow_rot = -10.5, 3.0
        mouth_d = "M 6 12 L 18 12"
    elif expr == "exasperated":
        brow_y, brow_rot = -10.0, -7.0
        mouth_d = "M 5 14 L 18 13"

    spec_svg = ""
    if spectacles:
        spec_svg = f"""
        <circle cx="11" cy="-3" r="8.2" fill="none" stroke="{ink}" stroke-width="2.0"/>
        <line x1="-4" y1="-4" x2="3" y2="-3" stroke="{ink}" stroke-width="1.8"/>
        """
    must_svg = (
        f'<path d="M 6 8 Q 13 5, 20 9" fill="none" stroke="#3B3126" stroke-width="3.4" stroke-linecap="round"/>'
        if mustache
        else ""
    )
    lid_h = max(0.0, min(7.0, blink_q))

    # Front arm kinematics & props
    sh_x, sh_y = 6.0, -78.0
    ang_rad = math.radians(arm_q)
    hand_x = sh_x + 66.0 * math.sin(ang_rad)
    hand_y = sh_y + 66.0 * math.cos(ang_rad)
    elb_x = sh_x + 32.0 * math.sin(ang_rad - 0.24)
    elb_y = sh_y + 32.0 * math.cos(ang_rad - 0.24)

    sleeve_col = skin if rolled_sleeves else torso_col
    upper_sleeve = torso_col

    prop_svg = ""
    if prop == "account_book_open":
        prop_svg = f"""
        <g transform="translate({hand_x+10:.1f}, {hand_y-8:.1f}) rotate(-8)">
          <path d="M -22 -18 L 0 -14 L 22 -20 L 22 16 L 0 20 L -22 16 Z" fill="#F4EBDA" stroke="{ink}" stroke-width="2.2"/>
          <path d="M -24 -16 L -22 18 L 0 22 L 24 18 L 24 -18" fill="none" stroke="#6A442B" stroke-width="3.2"/>
          <line x1="0" y1="-14" x2="0" y2="20" stroke="{ink}" stroke-width="1.8"/>
          <line x1="-16" y1="-7" x2="-4" y2="-5" stroke="#8E3829" stroke-width="1.6"/>
          <line x1="4" y1="-7" x2="17" y2="-9" stroke="{ink}" stroke-width="1.6"/>
          <line x1="4" y1="0" x2="16" y2="-2" stroke="#8E3829" stroke-width="1.6"/>
        </g>"""
    elif prop == "account_book_closed":
        prop_svg = f"""
        <g transform="translate({hand_x+8:.1f}, {hand_y-4:.1f}) rotate(12)">
          <rect x="-14" y="-18" width="28" height="36" rx="3" fill="#6A442B" stroke="{ink}" stroke-width="2.4"/>
          <rect x="-9" y="-11" width="18" height="8" fill="#E6D8BA" stroke="{ink}" stroke-width="1.4"/>
        </g>"""
    elif prop == "clipboard":
        prop_svg = f"""
        <g transform="translate({hand_x+10:.1f}, {hand_y-10:.1f}) rotate(-10)">
          <rect x="-16" y="-22" width="32" height="42" rx="3" fill="#7B5638" stroke="{ink}" stroke-width="2.4"/>
          <rect x="-12" y="-16" width="24" height="32" fill="#F4EBDA" stroke="{ink}" stroke-width="1.6"/>
          <rect x="-6" y="-24" width="12" height="6" rx="1.5" fill="#464A4B" stroke="{ink}" stroke-width="1.6"/>
          <line x1="-8" y1="-7" x2="8" y2="-7" stroke="{ink}" stroke-width="1.6"/>
          <line x1="-8" y1="0" x2="6" y2="0" stroke="{ink}" stroke-width="1.6"/>
        </g>"""
    elif prop == "suitcase":
        prop_svg = f"""
        <g transform="translate({hand_x+2:.1f}, {hand_y+26:.1f})">
          <path d="M -10 -26 Q 0 -36, 10 -26" fill="none" stroke="{ink}" stroke-width="3.0"/>
          <rect x="-28" y="-24" width="56" height="38" rx="4" fill="#6E472C" stroke="{ink}" stroke-width="2.6"/>
          <line x1="-16" y1="-24" x2="-16" y2="14" stroke="#472C19" stroke-width="3.0"/>
          <line x1="16" y1="-24" x2="16" y2="14" stroke="#472C19" stroke-width="3.0"/>
        </g>"""
    elif prop == "mallet":
        prop_svg = f"""
        <g transform="translate({hand_x+6:.1f}, {hand_y-6:.1f}) rotate(-28)">
          <line x1="0" y1="16" x2="0" y2="-32" stroke="#7A5536" stroke-width="6" stroke-linecap="round"/>
          <rect x="-15" y="-42" width="30" height="16" rx="3" fill="#4D4842" stroke="{ink}" stroke-width="2.4"/>
        </g>"""
    elif prop == "rubber_stamp":
        prop_svg = f"""
        <g transform="translate({hand_x+6:.1f}, {hand_y-2:.1f})">
          <rect x="-11" y="2" width="22" height="9" rx="2" fill="#3B3A37" stroke="{ink}" stroke-width="2.0"/>
          <path d="M -4 2 L -2 -12 Q 0 -20, 2 -12 L 4 2 Z" fill="#8E3829" stroke="{ink}" stroke-width="2.0"/>
        </g>"""
    elif prop == "fountain_pen":
        prop_svg = f"""
        <g transform="translate({hand_x+6:.1f}, {hand_y-2:.1f}) rotate(32)">
          <line x1="-2" y1="-16" x2="4" y2="12" stroke="#222526" stroke-width="4.2" stroke-linecap="round"/>
          <polygon points="3,11 6,18 1,14" fill="#C5A15A"/>
        </g>"""
    elif prop == "newspaper":
        prop_svg = f"""
        <g transform="translate({hand_x+14:.1f}, {hand_y-10:.1f}) rotate(-6)">
          <rect x="-20" y="-24" width="42" height="48" rx="2" fill="#F2E7D1" stroke="{ink}" stroke-width="2.3"/>
          <line x1="-14" y1="-16" x2="16" y2="-16" stroke="{ink}" stroke-width="3.2"/>
          <rect x="-14" y="-9" width="14" height="14" fill="#7D7567" stroke="{ink}" stroke-width="1.4"/>
          <line x1="4" y1="-7" x2="16" y2="-7" stroke="{ink}" stroke-width="1.6"/>
          <line x1="4" y1="-1" x2="15" y2="-1" stroke="{ink}" stroke-width="1.6"/>
          <line x1="-14" y1="12" x2="16" y2="12" stroke="{ink}" stroke-width="1.6"/>
        </g>"""
    elif prop == "dinner_plate":
        prop_svg = f"""
        <g transform="translate({hand_x+14:.1f}, {hand_y-2:.1f})">
          <ellipse cx="0" cy="3" rx="24" ry="7" fill="#F4EBDA" stroke="{ink}" stroke-width="2.2"/>
          <path d="M -12 2 Q 0 -9, 12 2 Z" fill="#B66D49" stroke="{ink}" stroke-width="1.8"/>
        </g>"""
    elif prop == "bucket":
        prop_svg = f"""
        <g transform="translate({hand_x:.1f}, {hand_y+22:.1f})">
          <path d="M -14 -16 Q 0 -30, 14 -16" fill="none" stroke="{ink}" stroke-width="2.4"/>
          <polygon points="-16,-16 16,-16 13,14 -13,14" fill="#7C8382" stroke="{ink}" stroke-width="2.4"/>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      {legs_svg}

      <!-- Articulated Upper Body -->
      <g transform="translate({hip_x:.1f}, {hip_y:.1f}) rotate({lean_q:.1f})">
        <!-- Back arm -->
        <path d="M -8 -78 Q -18 -46, {-14 - sw*0.6:.1f} -14" fill="none" stroke="{ink}" stroke-width="19" stroke-linecap="round"/>
        <path d="M -8 -78 Q -18 -46, {-14 - sw*0.6:.1f} -14" fill="none" stroke="{torso_col}" stroke-width="14" stroke-linecap="round"/>

        <!-- Torso shape -->
        <path d="M -30 -88 C -30 -96, 30 -96, 30 -88 L 28 2 L -28 2 Z"
              fill="{torso_col}" stroke="{ink}" stroke-width="3.0" stroke-linejoin="round"/>
        <path d="M -28 -86 L 26 -86 L 24 0 L -26 0 Z" fill="url(#woven_cloth)" opacity="0.5"/>
        {torso_detail}

        <!-- Neck & Head -->
        <rect x="-8" y="-106" width="17" height="18" rx="4" fill="{skin}" stroke="{ink}" stroke-width="2.4"/>
        <g transform="translate(2, -126) rotate({head_q:.1f})">
          <ellipse cx="0" cy="0" rx="23" ry="25" fill="{skin}" stroke="{ink}" stroke-width="2.8"/>
          <!-- Prominent editorial nose & ear -->
          <path d="M 21 -4 L 29 3 L 21 7" fill="{skin}" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          <circle cx="-18" cy="2" r="5" fill="{skin}" stroke="{ink}" stroke-width="2.0"/>
          <!-- Eye + pupil + lid -->
          <circle cx="11" cy="-3" r="4.0" fill="#FFFFFF" stroke="{ink}" stroke-width="1.6"/>
          <circle cx="{11.5 + pupil_q:.1f}" cy="-2.8" r="2.1" fill="{ink}"/>
          <rect x="6" y="-8" width="11" height="{1.8 + lid_h:.1f}" fill="{skin}"/>
          <!-- Expressive eyebrow -->
          <g transform="translate(11, {brow_y:.1f}) rotate({brow_rot:.1f})">
            <line x1="-7" y1="0" x2="7" y2="0" stroke="#362C23" stroke-width="3.4" stroke-linecap="round"/>
          </g>
          {spec_svg}
          {must_svg}
          <path d="{mouth_d}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
          {hat_svg}
        </g>

        <!-- Front arm & hand -->
        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{ink}" stroke-width="20" stroke-linecap="round"/>
        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{upper_sleeve}" stroke-width="15" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{ink}" stroke-width="18" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{sleeve_col}" stroke-width="13" stroke-linecap="round"/>
        <circle cx="{hand_x:.1f}" cy="{hand_y:.1f}" r="7.5" fill="{skin}" stroke="{ink}" stroke-width="2.3"/>
        {prop_svg}
      </g>
    </svg>"""

    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    out_w = max(22, int(round(W * (height_px / float(H)))))
    rgba = rgba.resize((out_w, height_px), Image.Resampling.LANCZOS)
    rgba = _fast_sprite_grain(rgba, strength=10.5, seed=310 + hash(role) % 97)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=2, shadow_offset=(6, 8), shadow_blur=5.0, shadow_opacity=0.38)


def render_ep002_human(
    role: str = "farmer",
    height_px: int = 340,
    facing: int = 1,
    walk_phase: float = 0.0,
    torso_lean: float = 0.0,
    head_tilt: float = 0.0,
    arm_angle: float = 22.0,
    expression: str = "neutral",
    pupil_dx: float = 0.0,
    lid_drop: float = 0.0,
    prop: str = "none",
    seated: bool = False,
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
        _q(max(0.0, min(6.0, lid_drop)), 1.0),
        prop,
        bool(seated),
    )


# ===========================================================================
# REUSABLE SUPPORTING PROPS & COAT OF ARMS
# ===========================================================================
@lru_cache(maxsize=8)
def render_period_truck(width_px: int = 460, facing: int = 1) -> Image.Image:
    """1932 open-bed Australian rural utility truck silhouette/cutout (Shot 05F, zero graphic weapons)."""
    ink = EP002_PALETTE["ink"]
    W, H = 520, 260
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <!-- Timber cargo bed -->
      <rect x="44" y="102" width="235" height="68" fill="#6F6748" stroke="{ink}" stroke-width="3.2"/>
      <line x1="44" y1="124" x2="279" y2="124" stroke="{ink}" stroke-width="2.2"/>
      <line x1="44" y1="146" x2="279" y2="146" stroke="{ink}" stroke-width="2.2"/>
      <!-- Equipment crates & rolled canvas tarp -->
      <rect x="74" y="72" width="76" height="30" fill="#8A6C48" stroke="{ink}" stroke-width="2.4"/>
      <rect x="162" y="78" width="84" height="24" rx="8" fill="#9E9375" stroke="{ink}" stroke-width="2.4"/>
      <!-- 1932 upright cab & engine hood -->
      <path d="M 279 52 L 364 52 L 372 170 L 279 170 Z" fill="#5D583E" stroke="{ink}" stroke-width="3.2"/>
      <rect x="294" y="64" width="56" height="44" fill="#D8E0DC" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 372 106 L 468 112 L 468 170 L 372 170 Z" fill="#696347" stroke="{ink}" stroke-width="3.2"/>
      <rect x="468" y="114" width="12" height="54" fill="#3A3A38" stroke="{ink}" stroke-width="2.4"/>
      <!-- Mudguards & spoked wheels -->
      <path d="M 74 172 C 86 132, 168 132, 180 172" fill="none" stroke="{ink}" stroke-width="7"/>
      <path d="M 382 172 C 394 132, 476 132, 488 172" fill="none" stroke="{ink}" stroke-width="7"/>
      <circle cx="127" cy="186" r="44" fill="#2D2D2B" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="127" cy="186" r="24" fill="#7C7252" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="435" cy="186" r="44" fill="#2D2D2B" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="435" cy="186" r="24" fill="#7C7252" stroke="{ink}" stroke-width="2.4"/>
    </svg>"""
    rgba = svg_to_rgba(svg, W, H)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    out_h = max(32, int(round(H * (width_px / float(W)))))
    rgba = rgba.resize((width_px, out_h), Image.Resampling.LANCZOS)
    return add_cutout_bevel_and_shadow(apply_paper_stock_grain(rgba, strength=11.0, seed=405))


@lru_cache(maxsize=4)
def render_australian_coat_of_arms(width_px: int = 640) -> Image.Image:
    """Illustrated Paper Archive rendition of the Commonwealth Coat of Arms (Kangaroo & Emu flanking shield, Shot 10F)."""
    ink = EP002_PALETTE["ink"]
    W, H = 760, 540
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      <!-- Golden Wattle wreath backdrop -->
      <circle cx="380" cy="275" r="195" fill="none" stroke="#C5A15A" stroke-width="22" stroke-dasharray="14 18" opacity="0.75"/>
      <circle cx="380" cy="275" r="175" fill="none" stroke="#78846A" stroke-width="10" stroke-dasharray="22 14" opacity="0.8"/>

      <!-- Seven-pointed Federation Star crest -->
      <circle cx="380" cy="84" r="26" fill="#DAB973" stroke="{ink}" stroke-width="2.8"/>
      <circle cx="380" cy="84" r="11" fill="#F4EBDA" stroke="{ink}" stroke-width="1.8"/>

      <!-- Six-part Commonwealth Escutcheon Shield -->
      <path d="M 285 135 L 475 135 L 475 290 C 475 365, 380 412, 380 412 C 380 412, 285 365, 285 290 Z"
            fill="#F4EBDA" stroke="{ink}" stroke-width="4.2"/>
      <line x1="348" y1="135" x2="348" y2="386" stroke="{ink}" stroke-width="2.4"/>
      <line x1="412" y1="135" x2="412" y2="386" stroke="{ink}" stroke-width="2.4"/>
      <line x1="285" y1="255" x2="475" y2="255" stroke="{ink}" stroke-width="2.4"/>
      <rect x="294" y="146" width="46" height="98" fill="#263B3D" opacity="0.22"/>
      <rect x="356" y="146" width="48" height="98" fill="#8E3829" opacity="0.22"/>
      <rect x="420" y="264" width="46" height="86" fill="#C5A15A" opacity="0.32"/>

      <!-- Left Supporter: Red Kangaroo facing inward -->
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

      <!-- Right Supporter: Australian Emu facing inward! -->
      <g transform="translate(562, 278)">
        <line x1="-18" y1="54" x2="-46" y2="124" stroke="#544C42" stroke-width="9" stroke-linecap="round"/>
        <line x1="2" y1="54" x2="-12" y2="124" stroke="#544C42" stroke-width="9" stroke-linecap="round"/>
        <ellipse cx="10" cy="14" rx="54" ry="42" transform="rotate(-14)" fill="#62594D" stroke="{ink}" stroke-width="3.2"/>
        <path d="M -28 -14 C -44 -56, -42 -90, -34 -116" fill="none" stroke="#3A3733" stroke-width="20" stroke-linecap="round"/>
        <ellipse cx="-38" cy="-120" rx="19" ry="14" fill="#3A3733" stroke="{ink}" stroke-width="2.8"/>
        <polygon points="-54,-123 -78,-118 -54,-114" fill="#252422" stroke="{ink}" stroke-width="2.2"/>
        <circle cx="-44" cy="-122" r="3.2" fill="#D89B3C" stroke="{ink}" stroke-width="1.2"/>
      </g>

      <!-- Bottom Scroll Ribbon -->
      <path d="M 190 448 Q 380 478, 570 448 L 555 486 Q 380 514, 205 486 Z"
            fill="#E6D8BA" stroke="{ink}" stroke-width="3.0"/>
    </svg>"""
    rgba = svg_to_rgba(svg, W, H)
    out_h = int(round(H * (width_px / float(W))))
    rgba = rgba.resize((width_px, out_h), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(rgba, "RGBA")
    f_motto = load_archive_font("sans_bold", max(16, int(width_px * 0.033)))
    txt = "AUSTRALIA"
    bb = d.textbbox((0, 0), txt, font=f_motto)
    d.text(((width_px - (bb[2] - bb[0])) // 2, int(out_h * 0.865)), txt, fill=hex_to_rgb(ink), font=f_motto)
    return add_cutout_bevel_and_shadow(apply_paper_stock_grain(rgba, strength=10.0, seed=418))


# ===========================================================================
# REUSABLE LAYERED ENVIRONMENT PLATES (2240 x 1260 FOR SMOOTH CAMERA DRIFT)
# ===========================================================================
PLATE_W, PLATE_H = 2240, 1260


@lru_cache(maxsize=24)
def build_ep002_environment(kind: str) -> Image.Image:
    """Build deterministic textured Paper Archive 2240x1260 environment plates for Episode 002."""
    ink = EP002_PALETTE["ink"]
    p = EP002_PALETTE

    if kind in ("wheatfield_golden", "wheatfield_damaged", "wheatfield_fence_gap", "wheatfield_barrier_fence"):
        wheat_col = p["wheat_gold"] if kind != "wheatfield_damaged" else "#A98E54"
        stalk_rows = []
        for idx in range(0, PLATE_W, 34):
            h_var = 54 + (idx * 17) % 36
            lean = 18 if (kind == "wheatfield_damaged" and 620 < idx < 1680 and idx % 68 == 0) else ((idx % 5) - 2) * 3
            y_base = 820 + (idx % 3) * 14
            if kind == "wheatfield_damaged" and 760 < idx < 1460 and idx % 3 == 0:
                # Flattened trampled wheat patch
                stalk_rows.append(
                    f'<line x1="{idx}" y1="{y_base}" x2="{idx+38}" y2="{y_base-10}" stroke="{p["wheat_deep"]}" stroke-width="3.2" stroke-linecap="round"/>'
                )
            else:
                stalk_rows.append(
                    f'<line x1="{idx}" y1="{y_base}" x2="{idx+lean}" y2="{y_base-h_var}" stroke="{p["wheat_deep"]}" stroke-width="2.6"/>'
                    f'<ellipse cx="{idx+lean}" cy="{y_base-h_var-8}" rx="5" ry="14" fill="{p["wheat_bright"]}" stroke="{ink}" stroke-width="1.3"/>'
                )
        stalks_svg = "".join(stalk_rows)

        fence_svg = ""
        if kind == "wheatfield_fence_gap":
            # Rural wire fence with a clear emu-pushed opening in center (x=1020..1260)!
            posts = []
            for px in [220, 480, 740, 1000, 1280, 1540, 1800, 2040]:
                tilt = -14 if px == 1000 else (12 if px == 1280 else 0)
                posts.append(
                    f'<g transform="translate({px}, 885) rotate({tilt})">'
                    f'<rect x="-9" y="-125" width="18" height="135" fill="#6B533B" stroke="{ink}" stroke-width="2.8"/>'
                    f'</g>'
                )
            fence_svg = (
                "".join(posts)
                + f'<path d="M 180 785 L 985 798 M 1295 796 L 2100 785" stroke="{ink}" stroke-width="2.6"/>'
                + f'<path d="M 180 825 L 990 835 M 1292 832 L 2100 825" stroke="{ink}" stroke-width="2.6"/>'
                + f'<path d="M 985 798 Q 1030 868, 1075 882 M 1295 796 Q 1245 865, 1210 882" fill="none" stroke="{ink}" stroke-width="2.4"/>'
            )
        elif kind == "wheatfield_barrier_fence":
            # Robust upgraded exclusion barrier fence stretching straight across horizon
            posts = [
                f'<rect x="{px-8}" y="715" width="16" height="175" fill="#5D4630" stroke="{ink}" stroke-width="2.8"/>'
                for px in range(160, 2140, 190)
            ]
            wires = [
                f'<line x1="100" y1="{wy}" x2="2160" y2="{wy}" stroke="{ink}" stroke-width="2.3"/>'
                for wy in (738, 768, 798, 828, 858)
            ]
            fence_svg = "".join(wires) + "".join(posts)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <!-- Warm Parchment Wheatbelt Sky -->
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <circle cx="1720" cy="245" r="95" fill="#F6EAD1" opacity="0.85"/>
          <!-- Distant Dry Eucalyptus Ridges -->
          <path d="M 0 585 Q 420 510, 880 560 T 1740 545 T 2240 575 L 2240 720 L 0 720 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
          <!-- Eucalyptus silhouettes along far fenceline -->
          <g fill="{p['dry_eucalyptus']}" stroke="{ink}" stroke-width="2.2">
            <circle cx="340" cy="535" r="46"/><circle cx="382" cy="548" r="34"/>
            <rect x="356" y="565" width="10" height="48" fill="#635647"/>
            <circle cx="1580" cy="525" r="54"/><circle cx="1632" cy="540" r="40"/>
            <rect x="1598" y="562" width="12" height="52" fill="#635647"/>
          </g>
          <!-- Midground Golden Wheat Sea -->
          <path d="M 0 605 Q 620 585, 1240 602 T 2240 595 L 2240 900 L 0 900 Z"
                fill="{wheat_col}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="0" y="610" width="{PLATE_W}" height="280" fill="url(#hatch30)" opacity="0.22"/>
          {stalks_svg}
          <!-- Foreground Red Australian Earth Track -->
          <path d="M 0 880 Q 740 862, 1480 882 T 2240 872 L 2240 1260 L 0 1260 Z"
                fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="0" y="885" width="{PLATE_W}" height="375" fill="url(#tuff_strata)" opacity="0.28"/>
          {fence_svg}
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=501 + hash(kind) % 41)

    if kind in ("farmhouse_active", "farmhouse_abandoned", "farmhouse_drought"):
        abandoned = kind == "farmhouse_abandoned"
        wall_col = "#C8B89A" if abandoned else "#E7DBC2"
        roof_col = "#7E5942" if abandoned else "#8F6B52"
        ground_col = "#A86C4A" if kind != "farmhouse_drought" else "#BD7C54"
        cloud_svg = (
            f'<path d="M 960 220 Q 1010 175, 1080 195 Q 1140 165, 1205 202 Q 1255 210, 1245 246 L 950 246 Z" '
            f'fill="#F7EFE0" stroke="{ink}" stroke-width="2.4"/>'
            if kind == "farmhouse_drought"
            else ""
        )
        gate_rot = 16 if abandoned else 0
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          {cloud_svg}
          <path d="M 0 620 Q 560 565, 1180 605 T 2240 590 L 2240 780 L 0 780 Z"
                fill="{p['dusty_olive'] if not abandoned else '#8A8366'}" stroke="{ink}" stroke-width="2.6"/>
          <!-- Period Australian Corrugated-Iron & Weatherboard Settler Farmhouse -->
          <g transform="translate(1240, 445)">
            <polygon points="-40,120 260,30 560,120" fill="{roof_col}" stroke="{ink}" stroke-width="3.2"/>
            <rect x="0" y="120" width="520" height="235" fill="{wall_col}" stroke="{ink}" stroke-width="3.2"/>
            <!-- Verandah posts -->
            <line x1="20" y1="120" x2="20" y2="355" stroke="{ink}" stroke-width="5"/>
            <line x1="180" y1="120" x2="180" y2="355" stroke="{ink}" stroke-width="5"/>
            <line x1="340" y1="120" x2="340" y2="355" stroke="{ink}" stroke-width="5"/>
            <line x1="500" y1="120" x2="500" y2="355" stroke="{ink}" stroke-width="5"/>
            <rect x="225" y="185" width="74" height="170" fill="#5A4330" stroke="{ink}" stroke-width="2.8"/>
            <rect x="70" y="185" width="84" height="88" fill="{'#3A3A36' if abandoned else '#D7C496'}" stroke="{ink}" stroke-width="2.6"/>
            <rect x="370" y="185" width="84" height="88" fill="{'#3A3A36' if abandoned else '#D7C496'}" stroke="{ink}" stroke-width="2.6"/>
            <!-- Corrugated rainwater tank beside verandah -->
            <rect x="535" y="195" width="110" height="160" rx="8" fill="#7D8684" stroke="{ink}" stroke-width="2.8"/>
            <line x1="535" y1="235" x2="645" y2="235" stroke="{ink}" stroke-width="1.8"/>
            <line x1="535" y1="275" x2="645" y2="275" stroke="{ink}" stroke-width="1.8"/>
            <line x1="535" y1="315" x2="645" y2="315" stroke="{ink}" stroke-width="1.8"/>
          </g>
          <!-- Red-earth yard & timber farm gate -->
          <path d="M 0 795 Q 820 778, 2240 802 L 2240 1260 L 0 1260 Z"
                fill="{ground_col}" stroke="{ink}" stroke-width="3.4"/>
          <g transform="translate(560, 825) rotate({gate_rot})">
            <rect x="0" y="-95" width="210" height="95" fill="none" stroke="#5E4631" stroke-width="8"/>
            <line x1="0" y1="-48" x2="210" y2="-48" stroke="#5E4631" stroke-width="6"/>
            <line x1="0" y1="0" x2="210" y2="-95" stroke="#5E4631" stroke-width="6"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=512 + hash(kind) % 37)

    if kind == "kitchen_interior":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D6C5A5"/>
          <!-- Timber planked settler kitchen walls -->
          <g stroke="{ink}" stroke-opacity="0.22" stroke-width="2">
            {''.join(f'<line x1="0" y1="{y}" x2="{PLATE_W}" y2="{y}"/>' for y in range(120, 880, 68))}
          </g>
          <!-- Evening window showing twilight Wheatbelt horizon -->
          <rect x="1380" y="250" width="320" height="310" fill="#324B4E" stroke="{ink}" stroke-width="5"/>
          <rect x="1394" y="455" width="292" height="92" fill="#77734E"/>
          <line x1="1540" y1="250" x2="1540" y2="560" stroke="{ink}" stroke-width="4"/>
          <line x1="1380" y1="405" x2="1700" y2="405" stroke="{ink}" stroke-width="4"/>
          <!-- Warm kerosene lamp glow -->
          <circle cx="1040" cy="640" r="420" fill="url(#lamp_glow)"/>
          <!-- Floorboards & Farmhouse Kitchen Table -->
          <rect x="0" y="885" width="{PLATE_W}" height="375" fill="#8C6848" stroke="{ink}" stroke-width="3.4"/>
          <rect x="740" y="755" width="680" height="28" rx="4" fill="#6D4B2F" stroke="{ink}" stroke-width="3.2"/>
          <rect x="790" y="783" width="26" height="195" fill="#5A3D25" stroke="{ink}" stroke-width="2.8"/>
          <rect x="1340" y="783" width="26" height="195" fill="#5A3D25" stroke="{ink}" stroke-width="2.8"/>
          <!-- Kerosene lamp on table -->
          <rect x="1220" y="715" width="44" height="40" rx="6" fill="#C5A15A" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 1228 715 Q 1242 655, 1256 715 Z" fill="#F6E5B8" stroke="{ink}" stroke-width="2.0"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=521)

    if kind == "gov_office":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#DFD1B5"/>
          <!-- Wainscoting & Archive Filing Cabinets -->
          <rect x="0" y="680" width="{PLATE_W}" height="240" fill="#B9A685" stroke="{ink}" stroke-width="3.0"/>
          <rect x="280" y="330" width="220" height="530" fill="#505C58" stroke="{ink}" stroke-width="3.2"/>
          {''.join(f'<rect x="298" y="{y}" width="184" height="86" fill="#5F6D68" stroke="{ink}" stroke-width="2.2"/><rect x="372" y="{y+34}" width="36" height="14" fill="#C5A15A"/>' for y in (355, 465, 575, 685))}
          <!-- Tall Venetian-blind office window -->
          <rect x="1540" y="210" width="320" height="430" fill="#EFE4CC" stroke="{ink}" stroke-width="4.5"/>
          {''.join(f'<line x1="1548" y1="{y}" x2="1852" y2="{y}" stroke="#8D7D62" stroke-width="3"/>' for y in range(235, 625, 24))}
          <!-- Polished Timber Floor & Official Desk -->
          <rect x="0" y="900" width="{PLATE_W}" height="360" fill="#7D5E42" stroke="{ink}" stroke-width="3.4"/>
          <rect x="760" y="735" width="760" height="225" fill="#5E4029" stroke="{ink}" stroke-width="3.6"/>
          <rect x="740" y="715" width="800" height="26" fill="#4A311E" stroke="{ink}" stroke-width="3.2"/>
          <!-- Neat paper trays & inkstand -->
          <rect x="810" y="675" width="150" height="40" fill="#E6D8BA" stroke="{ink}" stroke-width="2.4"/>
          <rect x="1320" y="660" width="155" height="55" fill="#D8C8A7" stroke="{ink}" stroke-width="2.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=531)

    if kind == "wa_map_campion":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <!-- Archival Cartographic Sea & Map Sheet -->
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#CBD6D4"/>
          <rect x="110" y="85" width="2020" height="1090" fill="{p['parchment']}" stroke="{ink}" stroke-width="5"/>
          <rect x="132" y="107" width="1976" height="1046" fill="none" stroke="{p['archive_teal']}" stroke-width="2.4" stroke-dasharray="14 10"/>
          <!-- Accurate Stylized Outline of Australia focusing on Western Australia & Campion Wheatbelt -->
          <path d="M 520 430 L 660 315 L 860 280 L 985 330 L 1140 275 L 1285 345 L 1365 245 L 1450 380
                   L 1640 555 L 1665 765 L 1525 915 L 1355 895 L 1215 805 L 1015 785 L 790 855 L 575 845
                   L 510 685 L 475 545 Z"
                fill="#DFCFAF" stroke="{ink}" stroke-width="4.2" stroke-linejoin="round"/>
          <!-- Western Australia border line (129°E) -->
          <line x1="965" y1="322" x2="965" y2="795" stroke="{p['archive_teal']}" stroke-width="3.2" stroke-dasharray="12 10"/>
          <!-- Wheatbelt Golden Agricultural Arc & Campion Marker -->
          <ellipse cx="685" cy="735" rx="115" ry="78" transform="rotate(-24 685 735)"
                   fill="{p['wheat_gold']}" fill-opacity="0.58" stroke="#8A6A2F" stroke-width="2.6"/>
          <circle cx="705" cy="728" r="13" fill="#8E3829" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="585" cy="768" r="7" fill="{ink}"/>
          <circle cx="1565" cy="835" r="9" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.4"/>
          <!-- Compass rose -->
          <g transform="translate(340, 860)">
            <circle cx="0" cy="0" r="54" fill="none" stroke="{ink}" stroke-width="2.2"/>
            <polygon points="0,-64 12,0 0,64 -12,0" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.0"/>
            <polygon points="-64,0 0,-12 64,0 0,12" fill="{p['wheat_gold']}" stroke="{ink}" stroke-width="2.0"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.5, seed=541)

    if kind == "railway_platform":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <!-- Far ridge where EMU_01 can silently observe -->
          <path d="M 0 565 Q 620 510, 1360 548 T 2240 532 L 2240 770 L 0 770 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.5"/>
          <!-- 1932 Steam Locomotive & Carriage sitting at rural siding -->
          <g transform="translate(180, 490)">
            <rect x="0" y="65" width="460" height="195" rx="8" fill="#5D3E2B" stroke="{ink}" stroke-width="3.2"/>
            {''.join(f'<rect x="{wx}" y="98" width="64" height="68" fill="#E8DEC6" stroke="{ink}" stroke-width="2.4"/>' for wx in (38, 134, 230, 326))}
            <!-- Locomotive boiler & funnel -->
            <rect x="475" y="92" width="290" height="145" rx="14" fill="#2E3233" stroke="{ink}" stroke-width="3.6"/>
            <rect x="468" y="46" width="125" height="192" fill="#393F40" stroke="{ink}" stroke-width="3.4"/>
            <rect x="705" y="24" width="38" height="72" fill="#2A2D2E" stroke="{ink}" stroke-width="3.0"/>
            <circle cx="555" cy="255" r="42" fill="#464A4B" stroke="{ink}" stroke-width="3.2"/>
            <circle cx="655" cy="255" r="42" fill="#464A4B" stroke="{ink}" stroke-width="3.2"/>
          </g>
          <!-- Rural Timber Station Platform & Weatherboard Shelter -->
          <rect x="1160" y="455" width="540" height="315" fill="#DDD0B4" stroke="{ink}" stroke-width="3.2"/>
          {''.join(f'<line x1="1162" y1="{wy}" x2="1698" y2="{wy}" stroke="{ink}" stroke-opacity="0.22" stroke-width="2"/>' for wy in range(490, 760, 32))}
          <rect x="1235" y="545" width="95" height="115" fill="#C9B896" stroke="{ink}" stroke-width="2.8"/>
          <line x1="1282" y1="545" x2="1282" y2="660" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1390" y="535" width="110" height="235" fill="#6A4D36" stroke="{ink}" stroke-width="3.0"/>
          <rect x="1555" y="545" width="95" height="115" fill="#C9B896" stroke="{ink}" stroke-width="2.8"/>
          <rect x="1315" y="476" width="230" height="40" rx="4" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="2.6"/>
          <line x1="1348" y1="496" x2="1512" y2="496" stroke="#F4EBDA" stroke-width="5" stroke-dasharray="22 10"/>
          <polygon points="1130,455 1430,375 1730,455" fill="#7E5C45" stroke="{ink}" stroke-width="3.2"/>
          <rect x="0" y="770" width="{PLATE_W}" height="125" fill="#8C6A4A" stroke="{ink}" stroke-width="3.2"/>
          <rect x="0" y="895" width="{PLATE_W}" height="365" fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.2"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=551)

    if kind == "scrubland_open":
        shrubs = "".join(
            f'<g transform="translate({bx}, {735 + (bx%3)*26})" fill="{p["dry_eucalyptus"]}" stroke="{ink}" stroke-width="2.2">'
            f'<ellipse cx="-22" cy="6" rx="26" ry="16"/><ellipse cx="20" cy="7" rx="25" ry="15"/><ellipse cx="0" cy="-4" rx="30" ry="20"/>'
            f'</g>'
            for bx in range(180, 2120, 275)
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
          <!-- Vast Western Australian semi-arid horizon layers -->
          <path d="M 0 535 Q 520 482, 1140 520 T 2240 505 L 2240 690 L 0 690 Z"
                fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 0 665 Q 680 638, 1460 668 T 2240 648 L 2240 885 L 0 885 Z"
                fill="{p['dusty_olive']}" stroke="{ink}" stroke-width="2.8"/>
          {shrubs}
          <!-- Uneven red-earth outback plain & rutted dirt track -->
          <path d="M 0 855 Q 540 832, 1180 865 T 2240 845 L 2240 1260 L 0 1260 Z"
                fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
          <path d="M 0 965 Q 580 942, 1180 978 T 2240 955" fill="none" stroke="{p['earth_deep']}" stroke-width="14" opacity="0.55"/>
          <path d="M 0 1015 Q 580 992, 1180 1028 T 2240 1005" fill="none" stroke="{p['earth_deep']}" stroke-width="14" opacity="0.55"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=561)

    if kind in ("press_room", "city_newsstand", "parliament_chamber", "settlers_hall"):
        if kind == "press_room":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D8C9AC"/>
              <!-- 1932 Rotary Newspaper Printing Press Rollers -->
              <rect x="260" y="250" width="940" height="630" rx="14" fill="#3B4244" stroke="{ink}" stroke-width="4.2"/>
              <circle cx="460" cy="460" r="125" fill="#E8DEC6" stroke="{ink}" stroke-width="3.6"/>
              <circle cx="460" cy="460" r="36" fill="#5A6264" stroke="{ink}" stroke-width="2.8"/>
              <circle cx="790" cy="460" r="115" fill="#E8DEC6" stroke="{ink}" stroke-width="3.6"/>
              <circle cx="790" cy="460" r="34" fill="#5A6264" stroke="{ink}" stroke-width="2.8"/>
              <!-- Moving paper web ribbon -->
              <path d="M 460 335 L 790 345 L 1060 660 L 1680 660" fill="none" stroke="#F4EBDA" stroke-width="28"/>
              <path d="M 460 335 L 790 345 L 1060 660 L 1680 660" fill="none" stroke="{ink}" stroke-width="2.8"/>
              <rect x="1220" y="660" width="540" height="220" fill="#5E4530" stroke="{ink}" stroke-width="3.4"/>
              <rect x="0" y="880" width="{PLATE_W}" height="380" fill="#6F563F" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        elif kind == "city_newsstand":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#E8DCC2"/>
              <!-- 1930s Australian sandstone street buildings & newsagent kiosk -->
              <rect x="160" y="180" width="660" height="690" fill="#D2C1A0" stroke="{ink}" stroke-width="3.4"/>
              <rect x="860" y="230" width="620" height="640" fill="#C4B291" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1520" y="195" width="560" height="675" fill="#D7C7A8" stroke="{ink}" stroke-width="3.4"/>
              <!-- Newsstand awning & headline placard -->
              <polygon points="830,520 1510,520 1545,605 795,605" fill="{p['archive_teal']}" stroke="{ink}" stroke-width="3.2"/>
              <rect x="910" y="625" width="210" height="245" fill="#F4EBDA" stroke="{ink}" stroke-width="3.2"/>
              <rect x="0" y="870" width="{PLATE_W}" height="390" fill="#8C8373" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        elif kind == "parliament_chamber":
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="#D8CAAE"/>
              <!-- Australian House of Representatives timber paneling & green leather benches -->
              <rect x="140" y="180" width="1960" height="690" fill="#6E4E35" stroke="{ink}" stroke-width="4.0"/>
              <rect x="200" y="235" width="1840" height="580" fill="#7D5A3E" stroke="{ink}" stroke-width="2.6"/>
              <!-- Tiered Parliamentary green benches -->
              <rect x="260" y="625" width="720" height="120" rx="10" fill="#355849" stroke="{ink}" stroke-width="3.2"/>
              <rect x="1260" y="625" width="720" height="120" rx="10" fill="#355849" stroke="{ink}" stroke-width="3.2"/>
              <rect x="220" y="755" width="760" height="135" rx="10" fill="#2B483B" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1260" y="755" width="760" height="135" rx="10" fill="#2B483B" stroke="{ink}" stroke-width="3.4"/>
              <!-- Central despatch table -->
              <rect x="960" y="755" width="320" height="155" fill="#4E3420" stroke="{ink}" stroke-width="3.6"/>
              <rect x="0" y="890" width="{PLATE_W}" height="370" fill="#465D52" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        else:  # settlers_hall
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
              {svg_shared_defs("cutout")}
              <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
              <path d="M 0 615 Q 720 580, 2240 610 L 2240 840 L 0 840 Z" fill="{p['dusty_olive']}" stroke="{ink}" stroke-width="2.6"/>
              <polygon points="560,445 1120,285 1680,445" fill="#7B5A43" stroke="{ink}" stroke-width="3.4"/>
              <rect x="610" y="445" width="1020" height="395" fill="#E3D5B9" stroke="{ink}" stroke-width="3.4"/>
              <rect x="1045" y="595" width="150" height="245" fill="#5A412C" stroke="{ink}" stroke-width="3.0"/>
              <rect x="705" y="540" width="145" height="130" fill="#C9BA9B" stroke="{ink}" stroke-width="2.8"/>
              <rect x="1390" y="540" width="145" height="130" fill="#C9BA9B" stroke="{ink}" stroke-width="2.8"/>
              <rect x="0" y="840" width="{PLATE_W}" height="420" fill="{p['australian_earth']}" stroke="{ink}" stroke-width="3.4"/>
            </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=13.5, seed=575 + hash(kind) % 29)

    if kind == "negotiating_table_metaphor":
        # Stylized sepia metaphorical vignette for Shots 08E-08G (empty opposite side of table!)
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
          {svg_shared_defs("cutout")}
          <rect width="{PLATE_W}" height="{PLATE_H}" fill="#CFC0A3"/>
          <rect x="150" y="130" width="1940" height="1000" rx="18" fill="#E7DABF" stroke="{ink}" stroke-width="4.5" stroke-dasharray="18 12"/>
          <circle cx="1120" cy="580" r="460" fill="url(#lamp_glow)" opacity="0.7"/>
          <!-- Empty wooden chair on right side (emus never attended!) -->
          <rect x="1485" y="585" width="115" height="265" rx="6" fill="none" stroke="{ink}" stroke-width="6"/>
          <rect x="1430" y="730" width="170" height="22" fill="#6B4A31" stroke="{ink}" stroke-width="3.0"/>
          <line x1="1450" y1="752" x2="1450" y2="915" stroke="#5A3D25" stroke-width="10"/>
          <line x1="1585" y1="752" x2="1585" y2="915" stroke="#5A3D25" stroke-width="10"/>
          <!-- Long formal treaty table -->
          <rect x="640" y="715" width="960" height="32" rx="4" fill="#5D3E27" stroke="{ink}" stroke-width="3.6"/>
          <rect x="705" y="747" width="30" height="175" fill="#49301D" stroke="{ink}" stroke-width="3.0"/>
          <rect x="1505" y="747" width="30" height="175" fill="#49301D" stroke="{ink}" stroke-width="3.0"/>
          <!-- Untouched treaty sheet & inkwell sitting on empty right end -->
          <polygon points="1290,712 1420,712 1440,694 1310,694" fill="#F6EFE0" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1245" y="690" width="22" height="24" rx="3" fill="#263B3D" stroke="{ink}" stroke-width="2.0"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.5, seed=588)

    # Default: bushland_nest (Shots 10C-10E)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{p['parchment_sky']}"/>
      <path d="M 0 560 Q 640 515, 1360 555 T 2240 540 L 2240 780 L 0 780 Z"
            fill="{p['eucalyptus_pale']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Bushland eucalyptus trunks & canopy -->
      <rect x="310" y="210" width="46" height="645" fill="#8B7E6B" stroke="{ink}" stroke-width="3.0"/>
      <circle cx="330" cy="210" r="145" fill="{p['dry_eucalyptus']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="1790" y="240" width="42" height="620" fill="#8B7E6B" stroke="{ink}" stroke-width="3.0"/>
      <circle cx="1810" cy="235" r="135" fill="{p['dry_eucalyptus']}" stroke="{ink}" stroke-width="2.8"/>
      <path d="M 0 795 Q 840 772, 2240 802 L 2240 1260 L 0 1260 Z"
            fill="#9F7A54" stroke="{ink}" stroke-width="3.4"/>
      <!-- Shallow grass-and-bark ground nest with dark-green emu eggs -->
      <ellipse cx="1140" cy="945" rx="145" ry="44" fill="#77734E" stroke="{ink}" stroke-width="3.0"/>
      <ellipse cx="1105" cy="934" rx="26" ry="34" transform="rotate(-18 1105 934)" fill="#2F4A3E" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="1152" cy="936" rx="26" ry="34" transform="rotate(14 1152 936)" fill="#294237" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="1188" cy="940" rx="25" ry="32" transform="rotate(28 1188 940)" fill="#324F42" stroke="{ink}" stroke-width="2.4"/>
    </svg>"""
    return apply_paper_stock_grain(svg_to_rgba(svg, PLATE_W, PLATE_H), strength=14.0, seed=599)
