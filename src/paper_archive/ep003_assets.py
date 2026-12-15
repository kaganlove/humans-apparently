"""Archive Entry 003 — The Great Stink (1858): Victorian London Visual World & Character Library.

Implements the approved Paper Archive visual identity with a mid-Victorian illustrated newspaper and
storybook aesthetic (1854–1875 London):
- Historically accurate summer 1858 Palace of Westminster (Clock Tower upper spire still in timber
  construction scaffolding without operational modern clock face; completed post-1859 only in 1875 scenes).
- Six articulated Victorian characters (`CHAR_01`..`CHAR_06` + period supporting variants) rasterized
  directly from vector SVG at target pixel height (`585 px` medium, `685 px` medium-close, `1080 px` close-up).
- 18 rich 3-plane Victorian environments (`2240x1260` overscan plates) with zero cartoon green stink clouds
  or graphic sewage imagery.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from .palette import hex_to_rgb, hex_to_rgba, load_archive_font, svg_shared_defs
from .textures import (
    _paper_grain_field,
    add_cutout_bevel_and_shadow,
    apply_paper_stock_grain,
    build_vignette_mask,
    svg_to_rgba,
)

EP003_PALETTE: Dict[str, str] = {
    "parchment": "#E6D8BA",
    "parchment_light": "#F3E9D2",
    "parchment_dark": "#CFC09E",
    "victorian_brick": "#925F49",
    "brick_deep": "#6E4433",
    "deep_river_teal": "#354E4C",
    "teal_light": "#4F6B68",
    "polluted_thames": "#5E563D",
    "exposed_mudbank": "#4A422F",
    "industrial_charcoal": "#343431",
    "ink": "#252422",
    "brass": "#B69A61",
    "muted_olive": "#777D60",
    "warm_lamplight": "#D5AC69",
    "archive_red": "#A34E3B",
    "skin_light": "#E7CBB0",
    "skin_weathered": "#DAB594",
    "linen_white": "#F5EFE0",
}


def _q(val: float, step: float = 2.0) -> float:
    return round(round(val / step) * step, 2)


@lru_cache(maxsize=1)
def _master_ep003_grain() -> np.ndarray:
    return _paper_grain_field(2300, 2000, seed=303, laid_lines=True)


def _fast_sprite_grain(img: Image.Image, strength: float = 10.0, seed: int = 303) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    arr = np.array(rgba, dtype=np.float32)
    g_master = _master_ep003_grain()
    ox = (seed * 37) % max(1, g_master.shape[1] - w)
    oy = (seed * 53) % max(1, g_master.shape[0] - h)
    grain = g_master[oy : oy + h, ox : ox + w]
    alpha_mask = (arr[:, :, 3:4] > 10).astype(np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + grain[:, :, None] * strength * alpha_mask, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@lru_cache(maxsize=4)
def ep003_frame_chrome(width: int = 1920, height: int = 1080) -> Image.Image:
    """Subtle Victorian archival vignette & fine ink double-border overlay."""
    vig = build_vignette_mask(width, height, strength=0.28, tint_hex="#1D1C1A")
    draw = ImageDraw.Draw(vig)
    ink = hex_to_rgba(EP003_PALETTE["ink"], 165)
    brass = hex_to_rgba(EP003_PALETTE["brass"], 115)
    draw.rectangle([18, 18, width - 19, height - 19], outline=ink, width=2)
    draw.rectangle([25, 25, width - 26, height - 26], outline=brass, width=1)
    return vig


def draw_minimal_label(
    canvas: Image.Image,
    text: str,
    pos: Tuple[int, int] = (72, 64),
    accent_hex: str = "#354E4C",
    font_size: int = 30,
) -> None:
    """Draw restrained museum/date plate (e.g., '1858', '1854 · SOHO', '1875')."""
    draw = ImageDraw.Draw(canvas, "RGBA")
    font = load_archive_font("mono_medium", font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = pos
    pad_x, pad_y = 20, 11
    draw.rounded_rectangle(
        [x + 4, y + 5, x + tw + pad_x * 2 + 4, y + th + pad_y * 2 + 5],
        radius=5,
        fill=(24, 23, 21, 78),
    )
    draw.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=5,
        fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 242),
        outline=hex_to_rgba(EP003_PALETTE["ink"], 235),
        width=2,
    )
    draw.rectangle(
        [x, y, x + 8, y + th + pad_y * 2],
        fill=hex_to_rgba(accent_hex, 245),
    )
    draw.text((x + pad_x + 4, y + pad_y - 2), text, font=font, fill=hex_to_rgba(EP003_PALETTE["ink"], 248))


# ===========================================================================
# VICTORIAN CHARACTER LIBRARY (CHAR_01 .. CHAR_06 + PERIOD VARIANTS)
# ===========================================================================
@lru_cache(maxsize=760)
def _render_victorian_human_cached(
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
    view_angle: str,
    shrug_q: float,
    top_hat: bool,
) -> Image.Image:
    """Native-resolution vector 1850s Victorian Paper Archive human rig."""
    ink = EP003_PALETTE["ink"]
    W, H = 330, 475

    # Default Victorian garment parameters
    is_skirt = False
    whiskers = "none"
    spectacles = False
    rolled_sleeves = False
    weathered = False
    vest_style = "victorian_waistcoat"
    cravat_col: Optional[str] = "#7F3B30"
    hat_kind = "parted_victorian"

    if role == "mp_gentleman":
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#2E3130"
        vest_col = "#C8AE75"
        trouser_col = "#3E403E"
        whiskers = "dundreary"
        hat_kind = "top_hat" if top_hat else "parted_grey_temples"
        weathered = True
    elif role == "london_resident":
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#6B7257"
        vest_col = "#E8DCC2"
        vest_style = "shawl_apron"
        trouser_col = "#7C5240"
        is_skirt = True
        cravat_col = None
        hat_kind = "victorian_bonnet_cap"
    elif role == "attendant":
        skin = EP003_PALETTE["skin_light"]
        torso_col = EP003_PALETTE["deep_river_teal"]
        vest_col = EP003_PALETTE["brass"]
        vest_style = "livery_buttons"
        trouser_col = "#283332"
        cravat_col = "#E6D8BA"
        hat_kind = "parted_victorian"
        weathered = True
    elif role == "bazalgette":
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#3A3D3B"
        vest_col = "#56534A"
        trouser_col = "#2E302F"
        whiskers = "bazalgette_sideburns"
        cravat_col = "#263B3D"
        hat_kind = "top_hat" if top_hat else "receding_victorian"
        weathered = True
    elif role == "john_snow":
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#2B2E32"
        vest_col = "#3C4045"
        trouser_col = "#24272A"
        whiskers = "short_sideburns"
        cravat_col = "#1F2224"
        hat_kind = "parted_dark"
    elif role in ("construction_worker", "night_soil_worker"):
        skin = EP003_PALETTE["skin_weathered"]
        torso_col = "#EAE0C8" if role == "construction_worker" else "#5D5346"
        vest_col = "#7E5D44" if role == "construction_worker" else "#443D34"
        vest_style = "navvy_vest"
        trouser_col = "#645949"
        cravat_col = "#A34E3B" if role == "construction_worker" else None
        hat_kind = "flat_cap"
        rolled_sleeves = role == "construction_worker"
        weathered = True
    elif role == "medical_official":
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#3D3B37"
        vest_col = "#9C8B68"
        trouser_col = "#2F2E2B"
        spectacles = True
        whiskers = "dundreary"
        hat_kind = "parted_grey_temples"
        weathered = True
    else:  # wealthy_traveler / mp_colleague / inspector
        skin = EP003_PALETTE["skin_light"]
        torso_col = "#464A48"
        vest_col = "#B69A61"
        trouser_col = "#323534"
        whiskers = "mustache"
        hat_kind = "top_hat" if top_hat else "parted_victorian"

    wt_shift = 4.0 * math.sin(walk_q) if (not seated and walk_q != 0.0) else 0.0
    bob_y = 3.2 * abs(math.sin(walk_q)) if (not seated and walk_q != 0.0) else 0.0
    hip_x, hip_y = 156.0 + wt_shift, (298.0 if seated else 280.0 + bob_y)
    sw = 19.0 * math.sin(walk_q) if not seated else 0.0

    # Legs / Victorian Skirt / Parliamentary Carved Chair
    if is_skirt:
        legs_svg = f"""
        <ellipse cx="156" cy="438" rx="58" ry="9" fill="#1C1B19" fill-opacity="0.24"/>
        <path d="M 124 272 Q 104 345, 98 416 L 212 416 Q 204 345, 184 272 Z" fill="{trouser_col}" stroke="{ink}" stroke-width="3.0"/>
        <path d="M 132 276 L 142 406 L 194 406 L 180 276 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.4"/>
        <line x1="120" y1="292" x2="112" y2="414" stroke="{ink}" stroke-opacity="0.32" stroke-width="2.0"/>
        <rect x="128" y="416" width="24" height="20" rx="4" fill="#32251B" stroke="{ink}" stroke-width="2.4"/>
        <rect x="164" y="416" width="24" height="20" rx="4" fill="#32251B" stroke="{ink}" stroke-width="2.4"/>
        """
    elif seated:
        legs_svg = f"""
        <ellipse cx="160" cy="436" rx="64" ry="9" fill="#1C1B19" fill-opacity="0.22"/>
        <rect x="102" y="188" width="14" height="244" rx="3" fill="#4D3420" stroke="{ink}" stroke-width="2.6"/>
        <rect x="100" y="182" width="18" height="10" rx="2" fill="#B69A61" stroke="{ink}" stroke-width="2.0"/>
        <rect x="102" y="306" width="90" height="15" rx="2" fill="#354E4C" stroke="{ink}" stroke-width="2.6"/>
        <rect x="174" y="321" width="12" height="110" fill="#4D3420" stroke="{ink}" stroke-width="2.4"/>
        <path d="M 142 294 L 208 299 L 210 418" fill="none" stroke="{ink}" stroke-width="27" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 142 294 L 208 299 L 210 418" fill="none" stroke="{trouser_col}" stroke-width="21" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="197" y="414" width="36" height="17" rx="5" fill="#251F1A" stroke="{ink}" stroke-width="2.5"/>
        """
    else:
        lx1, lx2 = 144.0 - sw, 170.0 + sw
        k1x, k1y = (148.0 + lx1) * 0.5 + 3.0, 346.0 - max(0.0, -math.cos(walk_q)) * 8.0
        k2x, k2y = (162.0 + lx2) * 0.5 + 4.0, 348.0 - max(0.0, math.cos(walk_q)) * 8.0
        legs_svg = f"""
        <ellipse cx="158" cy="438" rx="56" ry="9" fill="#1C1B19" fill-opacity="0.24"/>
        <path d="M 148 {hip_y:.1f} Q {k1x:.1f} {k1y:.1f}, {lx1:.1f} 418" fill="none" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <path d="M 148 {hip_y:.1f} Q {k1x:.1f} {k1y:.1f}, {lx1:.1f} 418" fill="none" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <path d="M {lx1-11:.1f} 414 L {lx1+22:.1f} 414 Q {lx1+28:.1f} 422, {lx1+25:.1f} 432 L {lx1-11:.1f} 432 Z" fill="#2A211A" stroke="{ink}" stroke-width="2.5"/>
        <path d="M 162 {hip_y:.1f} Q {k2x:.1f} {k2y:.1f}, {lx2:.1f} 420" fill="none" stroke="{ink}" stroke-width="26" stroke-linecap="round"/>
        <path d="M 162 {hip_y:.1f} Q {k2x:.1f} {k2y:.1f}, {lx2:.1f} 420" fill="none" stroke="{trouser_col}" stroke-width="20" stroke-linecap="round"/>
        <path d="M {lx2-11:.1f} 416 L {lx2+24:.1f} 416 Q {lx2+30:.1f} 424, {lx2+27:.1f} 434 L {lx2-11:.1f} 434 Z" fill="#33271E" stroke="{ink}" stroke-width="2.5"/>
        """

    # Victorian frock coat tails / waistcoat / shawl / livery details
    coat_tail_svg = ""
    if vest_style == "victorian_waistcoat":
        coat_tail_svg = f'<path d="M -30 -4 L -36 42 L -8 42 L -4 -2 Z" fill="{torso_col}" stroke="{ink}" stroke-width="2.6"/>'
        crav = f'<polygon points="-4,-88 5,-88 8,-54 1,-46 -6,-54" fill="{cravat_col}" stroke="{ink}" stroke-width="1.5"/>' if cravat_col else ""
        torso_detail = f"""
        <polygon points="-17,-93 17,-93 12,-6 0,2 -10,-6" fill="{vest_col}" stroke="{ink}" stroke-width="2.0"/>
        <polygon points="-14,-96 0,-82 -19,-84" fill="#F5EFE0" stroke="{ink}" stroke-width="1.7"/>
        <polygon points="14,-96 2,-82 19,-84" fill="#F5EFE0" stroke="{ink}" stroke-width="1.7"/>
        {crav}
        <path d="M -17 -92 L -26 -54 L -11 -26 M 17 -92 L 26 -54 L 13 -26" fill="none" stroke="{ink}" stroke-width="2.3"/>
        <circle cx="2" cy="-32" r="2.2" fill="{ink}"/><circle cx="2" cy="-20" r="2.2" fill="{ink}"/><circle cx="2" cy="-8" r="2.2" fill="{ink}"/>
        """
    elif vest_style == "livery_buttons":
        coat_tail_svg = f'<path d="M -29 -4 L -34 36 L -8 36 L -4 -2 Z" fill="{torso_col}" stroke="{ink}" stroke-width="2.5"/>'
        torso_detail = f"""
        <rect x="-12" y="-96" width="24" height="9" rx="2" fill="#F5EFE0" stroke="{ink}" stroke-width="1.7"/>
        <line x1="2" y1="-86" x2="2" y2="0" stroke="{ink}" stroke-width="2.0"/>
        <circle cx="-7" cy="-72" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        <circle cx="11" cy="-72" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        <circle cx="-7" cy="-52" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        <circle cx="11" cy="-52" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        <circle cx="-7" cy="-32" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        <circle cx="11" cy="-32" r="3.0" fill="{vest_col}" stroke="{ink}" stroke-width="1.3"/>
        """
    elif vest_style == "shawl_apron":
        torso_detail = f"""
        <path d="M -31 -88 Q 2 -52, 31 -88 L 24 -46 Q 2 -28, -24 -46 Z" fill="#D5C4A1" stroke="{ink}" stroke-width="2.2"/>
        <rect x="-26" y="-12" width="54" height="14" fill="{vest_col}" stroke="{ink}" stroke-width="2.0"/>
        """
    else:  # navvy_vest
        kerchief = f'<polygon points="-12,-93 12,-93 3,-70 -5,-74" fill="{cravat_col}" stroke="{ink}" stroke-width="1.6"/>' if cravat_col else ""
        torso_detail = f"""
        <path d="M -29 -89 L -8 -89 L -6 0 L -28 0 Z M 10 -89 L 29 -89 L 28 0 L 8 0 Z" fill="{vest_col}" stroke="{ink}" stroke-width="2.2"/>
        {kerchief}
        """

    # Hat / Victorian Hairstyle
    if hat_kind == "top_hat":
        hat_svg = f"""
        <ellipse cx="2" cy="-21" rx="37" ry="6.8" fill="#232423" stroke="{ink}" stroke-width="2.5"/>
        <path d="M -21 -21 L -24 -74 Q 2 -80, 26 -74 L 23 -21 Z" fill="#2D2F2E" stroke="{ink}" stroke-width="2.6"/>
        <rect x="-21" y="-30" width="44" height="7" fill="#191A19" stroke="{ink}" stroke-width="1.5"/>
        """
    elif hat_kind == "victorian_bonnet_cap":
        hat_svg = f"""
        <circle cx="-26" cy="-12" r="12" fill="#4A3828" stroke="{ink}" stroke-width="2.3"/>
        <path d="M -26 -14 C -28 -44, 18 -46, 23 -21 C 10 -31, -12 -30, -26 -14 Z" fill="#F2E8D2" stroke="{ink}" stroke-width="2.3"/>
        <path d="M -18 -20 C -12 -36, 14 -36, 23 -20" fill="none" stroke="#A34E3B" stroke-width="2.0"/>
        """
    elif hat_kind == "flat_cap":
        hat_svg = f"""
        <path d="M -27 -21 Q -25 -43, 16 -39 L 37 -21 Z" fill="#5A5040" stroke="{ink}" stroke-width="2.5"/>
        <path d="M 12 -21 L 39 -18 L 22 -15 Z" fill="#3D362B" stroke="{ink}" stroke-width="2.0"/>
        """
    elif hat_kind == "receding_victorian":
        hat_svg = f"""
        <path d="M -26 -8 C -30 -36, -6 -44, 10 -38 C -4 -33, -15 -22, -22 -6 Z" fill="#3D352D" stroke="{ink}" stroke-width="2.2"/>
        """
    elif hat_kind == "parted_grey_temples":
        hat_svg = f"""
        <path d="M -25 -13 C -28 -44, 20 -45, 25 -20 C 13 -31, -10 -31, -25 -13 Z" fill="#54524D" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -24 -12 C -26 -24, -18 -28, -13 -18" fill="#8D8980" stroke="{ink}" stroke-width="1.6"/>
        """
    else:
        hat_svg = f"""
        <path d="M -25 -14 C -27 -43, 21 -45, 25 -20 C 14 -31, -10 -31, -25 -14 Z" fill="#383028" stroke="{ink}" stroke-width="2.4"/>
        """

    # Victorian Whiskers / Sideburns
    whisker_svg = ""
    if whiskers == "dundreary":
        whisker_svg = (
            f'<path d="M -16 -6 Q -22 10, -12 20 Q -4 14, -7 2 Z" fill="#5A5650" stroke="{ink}" stroke-width="1.9"/>'
            f'<path d="M 2 9 Q 12 5, 21 10" fill="none" stroke="#5A5650" stroke-width="3.2" stroke-linecap="round"/>'
        )
    elif whiskers == "bazalgette_sideburns":
        whisker_svg = (
            f'<path d="M -17 -8 Q -23 12, -9 22 Q 0 18, -4 4 Z" fill="#3D352D" stroke="{ink}" stroke-width="2.0"/>'
            f'<path d="M 2 8.5 Q 12 5, 21 9.5" fill="none" stroke="#3D352D" stroke-width="3.4" stroke-linecap="round"/>'
        )
    elif whiskers == "short_sideburns":
        whisker_svg = f'<path d="M -16 -9 L -12 7 L -7 5 L -10 -9 Z" fill="#332B24" stroke="{ink}" stroke-width="1.6"/>'
    elif whiskers == "mustache":
        whisker_svg = f'<path d="M 2 8.5 Q 11 4.5, 20 9" fill="none" stroke="#3B3126" stroke-width="3.4" stroke-linecap="round"/>'

    # Facial Expressions (dry British understatement)
    b_near_y, b_near_rot = -12.0, 0.0
    b_far_y, b_far_rot = -12.2, 0.0
    mouth_d = "M 3 13.5 L 17 13.5"
    sweat_svg = ""
    if expr in ("disgusted_restrained", "recoiling"):
        b_near_y, b_near_rot = -13.2, 12.0
        b_far_y, b_far_rot = -13.4, -11.0
        mouth_d = "M 3 15.5 Q 10 11.2, 17 15.5"
    elif expr == "overheated":
        b_near_y, b_near_rot = -13.8, -12.0
        b_far_y, b_far_rot = -13.6, 11.0
        mouth_d = "M 4 15 Q 10 12.5, 16 15"
        sweat_svg = f'<path d="M -10 -12 Q -13 -5, -10 -3 Q -7 -5, -10 -12 Z" fill="#8FB3B0" stroke="{ink}" stroke-width="1.2"/>'
    elif expr in ("career_crisis", "exhausted"):
        b_near_y, b_near_rot = -10.8, -7.0
        b_far_y, b_far_rot = -11.0, 6.0
        mouth_d = "M 2 14.2 L 18 14.0"
    elif expr in ("perplexed", "unimpressed_accustomed"):
        b_near_y, b_near_rot = -15.2, -15.0
        b_far_y, b_far_rot = -11.4, 5.0
        mouth_d = "M 4 13.8 L 16 12.8"
    elif expr in ("relieved", "pleased_progress"):
        b_near_y, b_near_rot = -13.0, -4.0
        b_far_y, b_far_rot = -13.0, 4.0
        mouth_d = "M 3 12.5 Q 10 17.2, 17 12.5"
    elif expr == "concerned":
        b_near_y, b_near_rot = -13.5, -12.0
        b_far_y, b_far_rot = -13.5, 10.0
        mouth_d = "M 3 15 Q 10 12, 17 15"

    lid_h = max(0.0, min(7.5, blink_q))
    if expr in ("career_crisis", "exhausted", "unimpressed_accustomed"):
        lid_h = max(lid_h, 2.6)

    crease_svg = (
        f'<path d="M -5 5 Q -2 9, -4 13 M -2 -17 L 7 -17" fill="none" stroke="{ink}" stroke-opacity="0.30" stroke-width="1.3" stroke-linecap="round"/>'
        if weathered
        else ""
    )

    if view_angle == "three_quarter":
        spec_svg = (
            f'<circle cx="4" cy="-3" r="7.4" fill="none" stroke="{ink}" stroke-width="1.9"/>'
            f'<circle cx="19" cy="-3.2" r="6.5" fill="none" stroke="{ink}" stroke-width="1.8"/>'
            f'<line x1="11.4" y1="-3.5" x2="12.6" y2="-3.5" stroke="{ink}" stroke-width="1.8"/>'
            if spectacles
            else ""
        )
        face_svg = f"""
        <g transform="translate(3, -128) rotate({head_q:.1f})">
          <ellipse cx="0" cy="0" rx="24" ry="26" fill="{skin}" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="-20" cy="2" r="5.5" fill="{skin}" stroke="{ink}" stroke-width="2.1"/>
          <circle cx="18.5" cy="-3.2" r="3.6" fill="#FFFFFF" stroke="{ink}" stroke-width="1.6"/>
          <circle cx="{18.8 + pupil_q*0.85:.1f}" cy="-3.0" r="1.9" fill="{ink}"/>
          <rect x="14" y="-8" width="9.5" height="{1.6 + lid_h*0.9:.1f}" fill="{skin}"/>
          <g transform="translate(18.5, {b_far_y:.1f}) rotate({b_far_rot:.1f})">
            <line x1="-5.2" y1="0" x2="5.2" y2="0" stroke="#332A22" stroke-width="3.0" stroke-linecap="round"/>
          </g>
          <circle cx="4" cy="-3" r="4.3" fill="#FFFFFF" stroke="{ink}" stroke-width="1.7"/>
          <circle cx="{4.6 + pupil_q:.1f}" cy="-2.8" r="2.2" fill="{ink}"/>
          <circle cx="{3.8 + pupil_q*0.5:.1f}" cy="-3.8" r="0.8" fill="#FFFFFF"/>
          <rect x="-1.5" y="-8.5" width="11" height="{1.8 + lid_h:.1f}" fill="{skin}"/>
          <g transform="translate(4, {b_near_y:.1f}) rotate({b_near_rot:.1f})">
            <line x1="-6.8" y1="0" x2="6.8" y2="0" stroke="#332A22" stroke-width="3.4" stroke-linecap="round"/>
          </g>
          <path d="M 12 -6 L 18.5 3.5 L 11 6.5" fill="{skin}" stroke="{ink}" stroke-width="2.3" stroke-linejoin="round"/>
          {crease_svg}
          {whisker_svg}
          {spec_svg}
          {sweat_svg}
          <path d="{mouth_d}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
          {hat_svg}
        </g>"""
    else:
        face_svg = f"""
        <g transform="translate(3, -128) rotate({head_q:.1f})">
          <ellipse cx="0" cy="0" rx="23" ry="25" fill="{skin}" stroke="{ink}" stroke-width="2.8"/>
          <path d="M 21 -4 L 29 3 L 21 7" fill="{skin}" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
          <circle cx="-18" cy="2" r="5" fill="{skin}" stroke="{ink}" stroke-width="2.0"/>
          <circle cx="11" cy="-3" r="4.1" fill="#FFFFFF" stroke="{ink}" stroke-width="1.6"/>
          <circle cx="{11.5 + pupil_q:.1f}" cy="-2.8" r="2.1" fill="{ink}"/>
          <rect x="6" y="-8" width="11" height="{1.8 + lid_h:.1f}" fill="{skin}"/>
          <g transform="translate(11, {b_near_y:.1f}) rotate({b_near_rot:.1f})">
            <line x1="-7" y1="0" x2="7" y2="0" stroke="#332A22" stroke-width="3.4" stroke-linecap="round"/>
          </g>
          {crease_svg}
          {whisker_svg}
          {sweat_svg}
          <path d="{mouth_d}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>
          {hat_svg}
        </g>"""

    # Articulated Front Arm Kinematics (supports raised handkerchief-to-nose pose!)
    sh_x, sh_y = 6.0, -79.0 - shrug_q
    if prop == "handkerchief_nose":
        elb_x, elb_y = 34.0, -68.0 - shrug_q * 0.5
        hand_x, hand_y = 21.0, -116.0 + arm_q * 0.15
    else:
        upper_rad = math.radians(arm_q * 0.65)
        fore_rad = math.radians(arm_q * 1.12 + 12.0)
        elb_x = sh_x + 33.0 * math.sin(upper_rad)
        elb_y = sh_y + 33.0 * math.cos(upper_rad)
        hand_x = elb_x + 35.0 * math.sin(fore_rad)
        hand_y = elb_y + 35.0 * math.cos(fore_rad)

    sleeve_col = skin if rolled_sleeves else torso_col
    cuff_svg = (
        f'<line x1="{elb_x-6:.1f}" y1="{elb_y-2:.1f}" x2="{elb_x+6:.1f}" y2="{elb_y+2:.1f}" stroke="{ink}" stroke-width="3.2"/>'
        if rolled_sleeves
        else ""
    )

    if prop in ("parliament_papers", "case_ledger", "rolled_plans", "curtain_bundle_small", "curtain_bundle_huge"):
        ba_x, ba_y = hand_x + 14.0, hand_y + 4.0
    else:
        ba_x, ba_y = -14.0 - sw * 0.65, -14.0

    # Victorian Props
    prop_svg = ""
    if prop in ("handkerchief_nose", "handkerchief_low"):
        prop_svg = f"""
        <g transform="translate({hand_x+2:.1f}, {hand_y+2:.1f})">
          <path d="M -11 -9 L 12 -12 L 18 14 Q 4 22, -13 18 Z" fill="#F8F4EA" stroke="{ink}" stroke-width="2.2"/>
          <path d="M -4 -4 L 4 12 M 5 -5 L 10 10" stroke="#CFC6B2" stroke-width="1.5"/>
        </g>"""
    elif prop == "parliament_papers":
        prop_svg = f"""
        <g transform="translate({hand_x+13:.1f}, {hand_y-10:.1f}) rotate(-8)">
          <rect x="-20" y="-25" width="42" height="50" rx="2" fill="#F4EBDA" stroke="{ink}" stroke-width="2.4"/>
          <rect x="-20" y="-6" width="42" height="6" fill="#354E4C" stroke="{ink}" stroke-width="1.5"/>
          <line x1="-13" y1="-16" x2="15" y2="-16" stroke="{ink}" stroke-width="2.2"/>
          <line x1="-13" y1="7" x2="15" y2="7" stroke="{ink}" stroke-width="1.8"/>
          <line x1="-13" y1="14" x2="11" y2="14" stroke="{ink}" stroke-width="1.8"/>
        </g>"""
    elif prop == "water_glass":
        prop_svg = f"""
        <g transform="translate({hand_x+7:.1f}, {hand_y-8:.1f})">
          <polygon points="-10,-14 10,-14 8,14 -8,14" fill="#DCE8E6" fill-opacity="0.82" stroke="{ink}" stroke-width="2.2"/>
          <polygon points="-8,-3 8,-3 7,12 -7,12" fill="#8AA9A5" fill-opacity="0.72"/>
        </g>"""
    elif prop == "shopping_basket":
        prop_svg = f"""
        <g transform="translate({hand_x+4:.1f}, {hand_y+18:.1f})">
          <path d="M -18 -14 Q 0 -34, 18 -14" fill="none" stroke="{ink}" stroke-width="3.0"/>
          <polygon points="-24,-14 24,-14 19,16 -19,16" fill="#B5925B" stroke="{ink}" stroke-width="2.5"/>
          <line x1="-21" y1="-4" x2="21" y2="-4" stroke="{ink}" stroke-width="1.6"/>
          <line x1="-19" y1="6" x2="19" y2="6" stroke="{ink}" stroke-width="1.6"/>
        </g>"""
    elif prop == "water_pail":
        prop_svg = f"""
        <g transform="translate({hand_x:.1f}, {hand_y+22:.1f})">
          <path d="M -16 -16 Q 0 -33, 16 -16" fill="none" stroke="{ink}" stroke-width="2.6"/>
          <polygon points="-18,-16 18,-16 14,16 -14,16" fill="#6F7775" stroke="{ink}" stroke-width="2.5"/>
          <ellipse cx="0" cy="-14" rx="16" ry="3.5" fill="#4D6865" stroke="{ink}" stroke-width="1.6"/>
        </g>"""
    elif prop == "curtain_bundle_small":
        prop_svg = f"""
        <g transform="translate({hand_x+16:.1f}, {hand_y-8:.1f})">
          <path d="M -26 -22 Q 0 -30, 28 -20 L 32 24 Q 2 30, -28 22 Z" fill="#777D60" stroke="{ink}" stroke-width="2.6"/>
          <path d="M -16 -18 Q -8 4, -14 20 M 6 -20 Q 12 4, 8 22" fill="none" stroke="{ink}" stroke-width="1.9"/>
          <ellipse cx="8" cy="-10" rx="12" ry="6" fill="#EDE7D8" fill-opacity="0.65"/>
        </g>"""
    elif prop == "curtain_bundle_huge":
        prop_svg = f"""
        <g transform="translate({hand_x+20:.1f}, {hand_y-22:.1f})">
          <path d="M -44 -46 Q 2 -60, 48 -42 L 52 36 Q 4 46, -46 34 Z" fill="#777D60" stroke="{ink}" stroke-width="2.8"/>
          <path d="M -38 -24 Q 4 -34, 44 -20" fill="none" stroke="{ink}" stroke-width="2.3"/>
          <path d="M -40 4 Q 4 -6, 46 6" fill="none" stroke="{ink}" stroke-width="2.3"/>
          <ellipse cx="-8" cy="-32" rx="18" ry="8" fill="#F2ECE0" fill-opacity="0.72"/>
          <rect x="16" y="-2" width="24" height="32" rx="4" fill="#D8CEB8" stroke="{ink}" stroke-width="2.2"/>
          <rect x="19" y="8" width="18" height="10" fill="#A34E3B"/>
        </g>"""
    elif prop == "rolled_plans":
        prop_svg = f"""
        <g transform="translate({hand_x+14:.1f}, {hand_y-6:.1f}) rotate(-22)">
          <rect x="-28" y="-8" width="58" height="16" rx="6" fill="#E8DEC6" stroke="{ink}" stroke-width="2.4"/>
          <ellipse cx="28" cy="0" rx="4.5" ry="8" fill="#354E4C" stroke="{ink}" stroke-width="2.0"/>
          <rect x="-4" y="-8.5" width="6" height="17" fill="#A34E3B"/>
        </g>"""
    elif prop == "drafting_compass":
        prop_svg = f"""
        <g transform="translate({hand_x+7:.1f}, {hand_y+2:.1f}) rotate(18)">
          <circle cx="0" cy="-16" r="4" fill="#B69A61" stroke="{ink}" stroke-width="1.8"/>
          <line x1="-1" y1="-12" x2="-9" y2="16" stroke="#B69A61" stroke-width="3.6" stroke-linecap="round"/>
          <line x1="1" y1="-12" x2="9" y2="16" stroke="#B69A61" stroke-width="3.6" stroke-linecap="round"/>
        </g>"""
    elif prop == "case_ledger":
        prop_svg = f"""
        <g transform="translate({hand_x+12:.1f}, {hand_y-8:.1f}) rotate(-8)">
          <path d="M -25 -20 L 0 -15 L 25 -22 L 25 18 L 0 23 L -25 18 Z" fill="#F4EBDA" stroke="{ink}" stroke-width="2.4"/>
          <path d="M -27 -18 L -25 20 L 0 25 L 27 20 L 27 -20" fill="none" stroke="#354E4C" stroke-width="3.5"/>
          <line x1="0" y1="-15" x2="0" y2="23" stroke="{ink}" stroke-width="1.9"/>
          <line x1="-18" y1="-7" x2="-5" y2="-5" stroke="{ink}" stroke-width="1.8"/>
          <line x1="-18" y1="1" x2="-5" y2="3" stroke="#A34E3B" stroke-width="1.8"/>
          <line x1="6" y1="-7" x2="19" y2="-9" stroke="{ink}" stroke-width="1.8"/>
          <line x1="6" y1="1" x2="18" y2="-1" stroke="#A34E3B" stroke-width="1.8"/>
        </g>"""
    elif prop == "brick_trowel":
        prop_svg = f"""
        <g transform="translate({hand_x+8:.1f}, {hand_y-2:.1f}) rotate(-18)">
          <rect x="-4" y="-6" width="12" height="7" rx="2" fill="#6E4433" stroke="{ink}" stroke-width="1.8"/>
          <polygon points="8,-3 34,-12 22,8" fill="#8C9290" stroke="{ink}" stroke-width="2.2"/>
        </g>"""
    elif prop == "oil_lantern":
        prop_svg = f"""
        <g transform="translate({hand_x+4:.1f}, {hand_y+18:.1f})">
          <circle cx="0" cy="4" r="24" fill="#D5AC69" fill-opacity="0.34"/>
          <path d="M -9 -16 Q 0 -26, 9 -16" fill="none" stroke="{ink}" stroke-width="2.4"/>
          <rect x="-11" y="-14" width="22" height="6" rx="2" fill="#B69A61" stroke="{ink}" stroke-width="2.0"/>
          <rect x="-9" y="-8" width="18" height="20" fill="#F2CF88" stroke="{ink}" stroke-width="2.2"/>
          <rect x="-12" y="12" width="24" height="6" rx="2" fill="#B69A61" stroke="{ink}" stroke-width="2.0"/>
        </g>"""
    elif prop == "suitcase":
        prop_svg = f"""
        <g transform="translate({hand_x+2:.1f}, {hand_y+27:.1f})">
          <path d="M -11 -26 Q 0 -37, 11 -26" fill="none" stroke="{ink}" stroke-width="3.2"/>
          <rect x="-30" y="-24" width="60" height="40" rx="4" fill="#6E472C" stroke="{ink}" stroke-width="2.7"/>
          <line x1="-17" y1="-24" x2="-17" y2="16" stroke="#472C19" stroke-width="3.2"/>
          <line x1="17" y1="-24" x2="17" y2="16" stroke="#472C19" stroke-width="3.2"/>
          <rect x="-19" y="-6" width="5" height="6" fill="#B69A61"/>
          <rect x="14" y="-6" width="5" height="6" fill="#B69A61"/>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      {svg_shared_defs("cutout")}
      {legs_svg}
      <g transform="translate({hip_x:.1f}, {hip_y:.1f}) rotate({lean_q:.1f})">
        {coat_tail_svg}
        <path d="M -10 {-79-shrug_q:.1f} Q -16 -46, {ba_x:.1f} {ba_y:.1f}" fill="none" stroke="{ink}" stroke-width="19" stroke-linecap="round"/>
        <path d="M -10 {-79-shrug_q:.1f} Q -16 -46, {ba_x:.1f} {ba_y:.1f}" fill="none" stroke="{sleeve_col}" stroke-width="14" stroke-linecap="round"/>
        <circle cx="{ba_x:.1f}" cy="{ba_y:.1f}" r="6.8" fill="{skin}" stroke="{ink}" stroke-width="2.1"/>

        <path d="M -31 {-89-shrug_q*0.6:.1f} C -31 {-97-shrug_q*0.6:.1f}, 31 {-97-shrug_q*0.6:.1f}, 31 {-89-shrug_q*0.6:.1f} L 29 2 L -29 2 Z"
              fill="{torso_col}" stroke="{ink}" stroke-width="3.0" stroke-linejoin="round"/>
        <path d="M -29 -87 L 27 -87 L 25 0 L -27 0 Z" fill="url(#woven_cloth)" opacity="0.48"/>
        {torso_detail}

        <rect x="-8" y="-108" width="18" height="19" rx="4" fill="{skin}" stroke="{ink}" stroke-width="2.4"/>
        {face_svg}

        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{ink}" stroke-width="21" stroke-linecap="round"/>
        <path d="M {sh_x:.1f} {sh_y:.1f} L {elb_x:.1f} {elb_y:.1f}" stroke="{torso_col}" stroke-width="15.5" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{ink}" stroke-width="18.5" stroke-linecap="round"/>
        <path d="M {elb_x:.1f} {elb_y:.1f} L {hand_x:.1f} {hand_y:.1f}" stroke="{sleeve_col}" stroke-width="13.5" stroke-linecap="round"/>
        {cuff_svg}
        <circle cx="{hand_x:.1f}" cy="{hand_y:.1f}" r="8.0" fill="{skin}" stroke="{ink}" stroke-width="2.3"/>
        <circle cx="{hand_x+4.5:.1f}" cy="{hand_y-2.5:.1f}" r="3.4" fill="{skin}" stroke="{ink}" stroke-width="1.8"/>
        {prop_svg}
      </g>
    </svg>"""

    out_h = max(36, int(height_px))
    out_w = max(28, int(round(W * (out_h / float(H)))))
    rgba = svg_to_rgba(svg, out_w, out_h)
    if facing < 0:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = _fast_sprite_grain(rgba, strength=9.8, seed=410 + hash(role) % 97)
    b_px = 3 if out_h >= 650 else 2
    return add_cutout_bevel_and_shadow(rgba, bevel_px=b_px, shadow_offset=(6, 8), shadow_blur=5.0, shadow_opacity=0.38)


def render_ep003_human(
    role: str = "mp_gentleman",
    height_px: int = 585,
    facing: int = 1,
    walk_phase: float = 0.0,
    torso_lean: float = 0.0,
    head_tilt: float = 0.0,
    arm_pose: float = 18.0,
    expr: str = "dignified",
    pupil_dx: float = 0.0,
    blink: float = 0.0,
    prop: str = "none",
    seated: bool = False,
    view_angle: str = "three_quarter",
    shrug: float = 0.0,
    top_hat: bool = False,
) -> Image.Image:
    """Quantized wrapper around `_render_victorian_human_cached` for high LRU hit rates."""
    return _render_victorian_human_cached(
        role=role,
        height_px=int(round(height_px / 4.0) * 4),
        facing=1 if facing >= 0 else -1,
        walk_q=_q(walk_phase, 0.25),
        lean_q=_q(torso_lean, 1.5),
        head_q=_q(head_tilt, 1.5),
        arm_q=_q(arm_pose, 3.0),
        expr=expr,
        pupil_q=_q(pupil_dx, 0.5),
        blink_q=_q(blink, 1.5),
        prop=prop,
        seated=bool(seated),
        view_angle=view_angle,
        shrug_q=_q(shrug, 1.5),
        top_hat=bool(top_hat),
    )


# ===========================================================================
# BESPOKE HERO CLOSE-UP PROPS (CALENDAR, SOHO MAP, THAMES LEDGER)
# ===========================================================================
@lru_cache(maxsize=48)
def render_eighteen_day_calendar(day_num: int = 18, width_px: int = 620, stamped: bool = False) -> Image.Image:
    """Illustrated Victorian Westminster desk calendar flipping through Days 1..18."""
    ink = EP003_PALETTE["ink"]
    W, H = 620, 520
    day_clamped = max(1, min(18, int(day_num)))
    stamp_svg = (
        f'<g transform="translate(310, 395) rotate(-8)">'
        f'<rect x="-155" y="-32" width="310" height="64" rx="6" fill="none" stroke="#A34E3B" stroke-width="6"/>'
        f'<text x="0" y="10" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="30" fill="#A34E3B">LAW · 18 DAYS</text>'
        f'</g>'
        if stamped
        else ""
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <rect x="36" y="42" width="548" height="442" rx="14" fill="#354E4C" stroke="{ink}" stroke-width="4.5"/>
      <rect x="64" y="92" width="492" height="364" rx="8" fill="#F3E9D2" stroke="{ink}" stroke-width="3.6"/>
      <rect x="64" y="92" width="492" height="72" rx="8" fill="#925F49" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="170" cy="72" r="18" fill="#B69A61" stroke="{ink}" stroke-width="3"/>
      <circle cx="450" cy="72" r="18" fill="#B69A61" stroke="{ink}" stroke-width="3"/>
      <text x="310" y="140" text-anchor="middle" font-family="IBM Plex Sans, sans-serif" font-weight="700" font-size="32" fill="#F3E9D2">SUMMER 1858 · DAY</text>
      <text x="310" y="318" text-anchor="middle" font-family="IBM Plex Sans, sans-serif" font-weight="700" font-size="168" fill="{ink}">{day_clamped}</text>
      {stamp_svg}
    </svg>"""
    out_h = int(round(H * (width_px / float(W))))
    rgba = _fast_sprite_grain(svg_to_rgba(svg, width_px, out_h), strength=9.5, seed=501 + day_clamped)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=3, shadow_offset=(8, 10), shadow_blur=6.0, shadow_opacity=0.40)


@lru_cache(maxsize=16)
def render_soho_spot_map_card(width_px: int = 860, highlight_pump: float = 1.0) -> Image.Image:
    """Restrained 1854 John Snow Soho Broad Street water-pump case cluster map."""
    ink = EP003_PALETTE["ink"]
    W, H = 860, 560
    r_ring = 28 + int(18 * max(0.0, min(1.0, highlight_pump)))
    bars = []
    # Cluster of black case-bars concentrated heavily around Broad Street pump (430, 290)
    for bx, by, bw, bh, rot in [
        (405, 255, 26, 8, 0), (405, 244, 22, 7, 0), (448, 256, 28, 8, 0),
        (385, 312, 24, 8, 0), (446, 312, 30, 8, 0), (446, 323, 22, 7, 0),
        (372, 274, 8, 26, 0), (476, 274, 8, 28, 0), (487, 276, 7, 20, 0),
        (320, 252, 16, 6, 0), (532, 312, 16, 6, 0), (416, 196, 7, 18, 0),
        (442, 368, 7, 18, 0), (260, 180, 12, 5, 12), (610, 395, 12, 5, -8),
    ]:
        bars.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" transform="rotate({rot} {bx} {by})" fill="#A34E3B"/>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <rect x="20" y="20" width="{W-40}" height="{H-40}" rx="8" fill="#F3E9D2" stroke="{ink}" stroke-width="4"/>
      <rect x="36" y="36" width="{W-72}" height="{H-72}" fill="none" stroke="#B69A61" stroke-width="2"/>
      <!-- Soho street grid -->
      <g stroke="#8B7E66" stroke-width="22" stroke-linecap="round">
        <line x1="95" y1="290" x2="765" y2="290"/>
        <line x1="430" y1="85" x2="430" y2="485"/>
        <line x1="215" y1="95" x2="255" y2="480"/>
        <line x1="635" y1="95" x2="600" y2="480"/>
        <line x1="110" y1="175" x2="745" y2="195"/>
        <line x1="115" y1="405" x2="750" y2="390"/>
      </g>
      <g stroke="#EFE5CE" stroke-width="15" stroke-linecap="round">
        <line x1="95" y1="290" x2="765" y2="290"/>
        <line x1="430" y1="85" x2="430" y2="485"/>
        <line x1="215" y1="95" x2="255" y2="480"/>
        <line x1="635" y1="95" x2="600" y2="480"/>
        <line x1="110" y1="175" x2="745" y2="195"/>
        <line x1="115" y1="405" x2="750" y2="390"/>
      </g>
      {"".join(bars)}
      <!-- Broad Street Pump Marker -->
      <circle cx="430" cy="290" r="{r_ring}" fill="#A34E3B" fill-opacity="0.16" stroke="#A34E3B" stroke-width="3.2" stroke-dasharray="8 5"/>
      <circle cx="430" cy="290" r="11" fill="#354E4C" stroke="{ink}" stroke-width="3"/>
      <text x="84" y="84" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="25" fill="{ink}">SOHO · 1854</text>
      <text x="458" y="283" font-family="IBM Plex Sans, sans-serif" font-weight="700" font-size="22" fill="#354E4C">BROAD ST. PUMP</text>
    </svg>"""
    out_h = int(round(H * (width_px / float(W))))
    rgba = _fast_sprite_grain(svg_to_rgba(svg, width_px, out_h), strength=9.0, seed=530)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=3, shadow_offset=(8, 10), shadow_blur=6.0, shadow_opacity=0.38)


@lru_cache(maxsize=16)
def render_east_london_1866_map(width_px: int = 860) -> Image.Image:
    """Restrained 1866 London sewer connectivity map (Seg 09B)."""
    ink = EP003_PALETTE["ink"]
    W, H = 860, 540
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <rect x="20" y="20" width="{W-40}" height="{H-40}" rx="8" fill="#F3E9D2" stroke="{ink}" stroke-width="4"/>
      <!-- Winding River Thames -->
      <path d="M 60 320 Q 210 265, 350 315 T 620 300 T 800 340" fill="none" stroke="#354E4C" stroke-width="38" stroke-linecap="round"/>
      <!-- Connected Western/Central Intercepting Sewers -->
      <g stroke="#777D60" stroke-width="8" fill="none" stroke-linecap="round">
        <path d="M 85 185 Q 280 180, 515 210"/>
        <path d="M 85 245 Q 290 238, 520 255"/>
        <path d="M 95 395 Q 310 385, 535 375"/>
      </g>
      <!-- Unconnected East London zone (1866) -->
      <ellipse cx="655" cy="215" rx="112" ry="74" fill="#A34E3B" fill-opacity="0.20" stroke="#A34E3B" stroke-width="3.5" stroke-dasharray="9 6"/>
      <text x="76" y="84" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="26" fill="{ink}">LONDON · 1866</text>
      <text x="655" y="222" text-anchor="middle" font-family="IBM Plex Sans, sans-serif" font-weight="700" font-size="24" fill="#A34E3B">EAST LONDON</text>
    </svg>"""
    out_h = int(round(H * (width_px / float(W))))
    rgba = _fast_sprite_grain(svg_to_rgba(svg, width_px, out_h), strength=9.0, seed=545)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=3, shadow_offset=(8, 10), shadow_blur=6.0, shadow_opacity=0.38)


# ===========================================================================
# 18 VICTORIAN LONDON 3-PLANE ENVIRONMENTS (2240 x 1260 OVERSCAN PLATES)
# ===========================================================================
def _westminster_skyline_svg(completed_clock_tower: bool, ink: str) -> str:
    """Palace of Westminster Gothic silhouette; in 1858 the Clock Tower upper belfry/spire has timber scaffolding."""
    stone = "#A8946D"
    stone_shadow = "#877451"
    # Victoria Tower (left/south) + riverfront Gothic halls
    base = f"""
      <!-- Victoria Tower -->
      <rect x="290" y="210" width="136" height="370" fill="{stone}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="308" y="232" width="26" height="310" fill="{stone_shadow}" stroke="{ink}" stroke-width="1.8"/>
      <rect x="346" y="232" width="26" height="310" fill="{stone_shadow}" stroke="{ink}" stroke-width="1.8"/>
      <rect x="384" y="232" width="24" height="310" fill="{stone_shadow}" stroke="{ink}" stroke-width="1.8"/>
      <polygon points="290,210 304,168 318,210" fill="{stone}" stroke="{ink}" stroke-width="2.4"/>
      <polygon points="398,210 412,168 426,210" fill="{stone}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Riverfront Gothic Palace Facade -->
      <rect x="426" y="355" width="990" height="225" fill="{stone}" stroke="{ink}" stroke-width="3.2"/>
      <polygon points="865,355 905,245 945,355" fill="{stone_shadow}" stroke="{ink}" stroke-width="2.8"/>
    """
    lancets = "".join(
        f'<path d="M {x} 535 L {x} 405 Q {x+16} 382, {x+32} 405 L {x+32} 535 Z" fill="#4A463B" stroke="{ink}" stroke-width="1.8"/>'
        for x in range(456, 1390, 56)
    )
    if completed_clock_tower:
        tower = f"""
          <rect x="1416" y="180" width="104" height="400" fill="{stone}" stroke="{ink}" stroke-width="3.2"/>
          <rect x="1408" y="195" width="120" height="96" fill="#C4B087" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="1468" cy="243" r="32" fill="#F5EFE0" stroke="{ink}" stroke-width="2.6"/>
          <line x1="1468" y1="243" x2="1468" y2="220" stroke="{ink}" stroke-width="3.0"/>
          <line x1="1468" y1="243" x2="1486" y2="243" stroke="{ink}" stroke-width="2.6"/>
          <polygon points="1412,195 1468,88 1524,195" fill="#354E4C" stroke="{ink}" stroke-width="3.0"/>
        """
    else:
        # Summer 1858: Clock Tower masonry shaft built, upper belfry & roof wrapped in timber scaffolding (no working clock hands!)
        scaff = "".join(
            f'<line x1="1396" y1="{y}" x2="1540" y2="{y}" stroke="#5C442C" stroke-width="3.0"/>'
            for y in range(125, 295, 28)
        ) + "".join(
            f'<line x1="{x}" y1="112" x2="{x}" y2="298" stroke="#5C442C" stroke-width="3.2"/>'
            for x in (1402, 1434, 1468, 1502, 1534)
        )
        tower = f"""
          <rect x="1416" y="235" width="104" height="345" fill="{stone}" stroke="{ink}" stroke-width="3.2"/>
          <rect x="1412" y="198" width="112" height="78" fill="{stone_shadow}" stroke="{ink}" stroke-width="2.6"/>
          <circle cx="1468" cy="238" r="24" fill="#3E3B35" stroke="{ink}" stroke-width="2.2"/>
          <polygon points="1420,198 1468,128 1516,198" fill="#635B4C" stroke="{ink}" stroke-width="2.4"/>
          {scaff}
          <line x1="1402" y1="285" x2="1534" y2="140" stroke="#5C442C" stroke-width="2.4"/>
        """
    return base + lancets + tower


@lru_cache(maxsize=22)
def build_ep003_environment(kind: str) -> Image.Image:
    """Build cached 2240x1260 multi-plane Victorian London storybook environment plates."""
    W, H = 2240, 1260
    ink = EP003_PALETTE["ink"]
    p_base = EP003_PALETTE["parchment"]
    p_light = EP003_PALETTE["parchment_light"]
    brick = EP003_PALETTE["victorian_brick"]
    brick_d = EP003_PALETTE["brick_deep"]
    teal = EP003_PALETTE["deep_river_teal"]
    brass = EP003_PALETTE["brass"]
    olive = EP003_PALETTE["muted_olive"]
    lamp = EP003_PALETTE["warm_lamplight"]

    if kind == "westminster_thames_1858":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          {svg_shared_defs("cutout")}
          <!-- Hot 1858 haze parchment sky -->
          <rect width="{W}" height="585" fill="{p_base}"/>
          <circle cx="1820" cy="180" r="95" fill="{lamp}" fill-opacity="0.52"/>
          <!-- Distant Southwark factory chimneys -->
          <g fill="#7C7362" stroke="{ink}" stroke-width="2.0" opacity="0.65">
            <rect x="80" y="380" width="190" height="200"/><rect x="135" y="280" width="24" height="100"/>
            <rect x="1690" y="395" width="240" height="185"/><rect x="1780" y="275" width="28" height="120"/>
            <rect x="1960" y="370" width="210" height="210"/>
          </g>
          {_westminster_skyline_svg(completed_clock_tower=False, ink=ink)}
          <!-- River terrace wall -->
          <rect x="250" y="575" width="1360" height="52" fill="#7D735F" stroke="{ink}" stroke-width="3.2"/>
          <!-- Low-tide polluted muddy brown-olive Thames & exposed mudbanks -->
          <rect x="0" y="625" width="{W}" height="635" fill="{EP003_PALETTE['polluted_thames']}" stroke="{ink}" stroke-width="3.0"/>
          <path d="M 0 626 Q 580 680, 1280 650 T {W} 685 L {W} 625 L 0 625 Z" fill="{EP003_PALETTE['exposed_mudbank']}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 0 920 Q 620 845, 1340 905 T {W} 875 L {W} {H} L 0 {H} Z" fill="{EP003_PALETTE['exposed_mudbank']}" stroke="{ink}" stroke-width="3.2"/>
          <!-- Stranded driftwood & moored coal barge (no graphic sewage) -->
          <polygon points="620,765 920,765 885,808 655,808" fill="#3B3228" stroke="{ink}" stroke-width="2.8"/>
          <line x1="210" y1="985" x2="340" y2="1005" stroke="#362D22" stroke-width="8" stroke-linecap="round"/>
          <line x1="1540" y1="965" x2="1675" y2="950" stroke="#362D22" stroke-width="7" stroke-linecap="round"/>
          <!-- Subtle heat-haze water ripples -->
          <g stroke="#3F3927" stroke-width="2.2" opacity="0.6">
            <line x1="180" y1="720" x2="460" y2="720"/><line x1="1080" y1="745" x2="1420" y2="745"/>
            <line x1="420" y1="835" x2="780" y2="835"/><line x1="1490" y1="820" x2="1860" y2="820"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=11.0, seed=601).convert("RGB")

    if kind in ("parliament_office", "parliament_office_open"):
        is_open = kind == "parliament_office_open"
        river_col = teal if is_open else EP003_PALETTE["polluted_thames"]
        sash_svg = (
            f'<polygon points="1240,155 1350,205 1350,745 1240,785" fill="#DCE8E6" fill-opacity="0.55" stroke="{ink}" stroke-width="4.0"/>'
            f'<polygon points="1780,155 1670,205 1670,745 1780,785" fill="#DCE8E6" fill-opacity="0.55" stroke="{ink}" stroke-width="4.0"/>'
            if is_open
            else f'<rect x="1240" y="155" width="270" height="630" fill="#CFC4A8" fill-opacity="0.45" stroke="{ink}" stroke-width="4.0"/>'
                 f'<rect x="1510" y="155" width="270" height="630" fill="#CFC4A8" fill-opacity="0.45" stroke="{ink}" stroke-width="4.0"/>'
                 f'<line x1="1240" y1="465" x2="1780" y2="465" stroke="{ink}" stroke-width="4.0"/>'
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          {svg_shared_defs("cutout")}
          <!-- Rich Gothic wainscot walls -->
          <rect width="{W}" height="910" fill="#6F5E48"/>
          <rect y="580" width="{W}" height="330" fill="#4E3824" stroke="{ink}" stroke-width="3.6"/>
          <rect y="910" width="{W}" height="350" fill="#3D2B1B" stroke="{ink}" stroke-width="3.6"/>
          <!-- Left Hansard Bookshelves -->
          <rect x="120" y="130" width="640" height="760" fill="#3B2818" stroke="{ink}" stroke-width="4.0"/>
          {"".join(f'<rect x="148" y="{y}" width="584" height="16" fill="#5A3E27" stroke="{ink}" stroke-width="2.2"/>' for y in range(265, 860, 145))}
          {"".join(f'<rect x="{x}" y="{y-108}" width="34" height="108" rx="2" fill="{("#925F49" if (x+y)%3==0 else ("#354E4C" if (x+y)%2==0 else "#8F7645"))}" stroke="{ink}" stroke-width="1.8"/>' for y in (265, 410, 555, 700) for x in range(160, 700, 40))}
          <!-- Tall Gothic Window overlooking Thames -->
          <rect x="1220" y="135" width="580" height="670" fill="{p_light}" stroke="{ink}" stroke-width="4.5"/>
          <rect x="1240" y="545" width="540" height="240" fill="{river_col}"/>
          <rect x="1310" y="420" width="180" height="125" fill="#8B7E68" opacity="0.7"/>
          <rect x="1360" y="320" width="22" height="100" fill="#6E6555" opacity="0.7"/>
          {sash_svg}
          <!-- Heavy chloride-of-lime treated olive curtains framing window -->
          <path d="M 1140 115 L 1275 115 Q 1245 480, 1285 835 L 1135 835 Z" fill="{olive}" stroke="{ink}" stroke-width="3.5"/>
          <path d="M 1745 115 L 1885 115 L 1890 835 L 1735 835 Q 1775 480, 1745 115 Z" fill="{olive}" stroke="{ink}" stroke-width="3.5"/>
          <rect x="1125" y="102" width="775" height="22" rx="6" fill="{brass}" stroke="{ink}" stroke-width="2.8"/>
          <!-- Brass wall gasolier sconce -->
          <circle cx="965" cy="310" r="46" fill="{lamp}" fill-opacity="0.40"/>
          <path d="M 965 365 L 965 315" stroke="{brass}" stroke-width="7"/>
          <ellipse cx="965" cy="300" rx="22" ry="26" fill="{p_light}" stroke="{ink}" stroke-width="2.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=602).convert("RGB")

    if kind == "parliament_chamber":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          {svg_shared_defs("cutout")}
          <rect width="{W}" height="890" fill="#5D4A35"/>
          <!-- Tall Gothic Lancet Windows with treated curtains -->
          {"".join(
              f'<rect x="{wx}" y="110" width="250" height="530" rx="120" fill="#D9CCA9" stroke="{ink}" stroke-width="4.0"/>'
              f'<rect x="{wx+15}" y="440" width="220" height="190" fill="{EP003_PALETTE["polluted_thames"]}" opacity="0.65"/>'
              f'<path d="M {wx-35} 100 L {wx+55} 100 Q {wx+35} 380, {wx+60} 655 L {wx-40} 655 Z" fill="{olive}" stroke="{ink}" stroke-width="3.2"/>'
              f'<path d="M {wx+195} 100 L {wx+285} 100 L {wx+290} 655 L {wx+190} 655 Q {wx+215} 380, {wx+195} 100 Z" fill="{olive}" stroke="{ink}" stroke-width="3.2"/>'
              for wx in (260, 980, 1680)
          )}
          <!-- Tiered House of Commons leather & carved oak benches -->
          <rect x="80" y="660" width="2080" height="120" fill="#46311F" stroke="{ink}" stroke-width="3.5"/>
          <rect x="100" y="725" width="2040" height="65" fill="{teal}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="40" y="790" width="2160" height="130" fill="#3B2818" stroke="{ink}" stroke-width="3.6"/>
          <rect x="60" y="855" width="2120" height="72" fill="{teal}" stroke="{ink}" stroke-width="3.2"/>
          <rect y="925" width="{W}" height="335" fill="#5B4837" stroke="{ink}" stroke-width="3.6"/>
          <!-- Brass Gasoliers -->
          <circle cx="680" cy="240" r="68" fill="{lamp}" fill-opacity="0.38"/>
          <line x1="680" y1="0" x2="680" y2="225" stroke="{brass}" stroke-width="8"/>
          <ellipse cx="680" cy="240" rx="58" ry="18" fill="{brass}" stroke="{ink}" stroke-width="2.8"/>
          <circle cx="1420" cy="240" r="68" fill="{lamp}" fill-opacity="0.38"/>
          <line x1="1420" y1="0" x2="1420" y2="225" stroke="{brass}" stroke-width="8"/>
          <ellipse cx="1420" cy="240" rx="58" ry="18" fill="{brass}" stroke="{ink}" stroke-width="2.8"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=603).convert("RGB")

    if kind in ("thames_riverbank_1858", "thames_shipping_crowded"):
        crowded = kind == "thames_shipping_crowded"
        ships = (
            f'<polygon points="340,650 760,650 715,725 385,725" fill="#3B332A" stroke="{ink}" stroke-width="3.2"/>'
            f'<rect x="515" y="535" width="32" height="115" fill="#2A2927" stroke="{ink}" stroke-width="2.6"/>'
            f'<circle cx="575" cy="675" r="46" fill="#7B573B" stroke="{ink}" stroke-width="3.0"/>'
            f'<polygon points="1050,680 1480,680 1435,745 1095,745" fill="#4B3C2E" stroke="{ink}" stroke-width="3.2"/>'
            f'<line x1="1240" y1="450" x2="1240" y2="680" stroke="{ink}" stroke-width="6"/>'
            f'<polygon points="1244,470 1370,585 1244,625" fill="#D2C2A0" stroke="{ink}" stroke-width="2.4"/>'
            f'<polygon points="1620,635 1960,635 1925,695 1655,695" fill="#383532" stroke="{ink}" stroke-width="3.0"/>'
            if crowded
            else f'<polygon points="940,695 1330,695 1290,750 980,750" fill="#3D342A" stroke="{ink}" stroke-width="3.0"/>'
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="565" fill="{p_base}"/>
          <!-- Distant London warehouses, dome & factory chimneys -->
          <g fill="#7D7260" stroke="{ink}" stroke-width="2.4">
            <rect x="90" y="355" width="320" height="210"/><rect x="190" y="230" width="32" height="125"/>
            <rect x="450" y="385" width="360" height="180"/><rect x="680" y="250" width="28" height="135"/>
            <path d="M 1020 385 Q 1120 245, 1220 385 Z" fill="#8B8272"/>
            <rect x="980" y="385" width="280" height="180"/>
            <rect x="1340" y="360" width="420" height="205"/><rect x="1560" y="220" width="34" height="140"/>
            <rect x="1810" y="340" width="340" height="225"/>
          </g>
          <!-- Muddy polluted Thames -->
          <rect x="0" y="565" width="{W}" height="385" fill="{EP003_PALETTE['polluted_thames']}" stroke="{ink}" stroke-width="3.2"/>
          {ships}
          <!-- Exposed low-tide muddy embankment & stone steps in foreground -->
          <path d="M 0 855 Q 680 805, 1460 865 T {W} 835 L {W} {H} L 0 {H} Z" fill="{EP003_PALETTE['exposed_mudbank']}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="0" y="940" width="980" height="320" fill="#7A705D" stroke="{ink}" stroke-width="3.6"/>
          <!-- Timber pilings -->
          <rect x="1020" y="810" width="28" height="180" fill="#3B2D20" stroke="{ink}" stroke-width="2.8"/>
          <rect x="1110" y="825" width="28" height="175" fill="#3B2D20" stroke="{ink}" stroke-width="2.8"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=11.0, seed=604 + int(crowded)).convert("RGB")

    if kind == "victorian_street":
        houses = "".join(
            f'<rect x="{hx}" y="{165 + (i%2)*28}" width="320" height="{695 - (i%2)*28}" fill="{(brick if i%2==0 else "#835440")}" stroke="{ink}" stroke-width="3.2"/>'
            f'<rect x="{hx+24}" y="245" width="76" height="125" fill="#3E4442" stroke="{ink}" stroke-width="2.4"/>'
            f'<rect x="{hx+132}" y="245" width="76" height="125" fill="#3E4442" stroke="{ink}" stroke-width="2.4"/>'
            f'<rect x="{hx+24}" y="435" width="76" height="135" fill="#464D4B" stroke="{ink}" stroke-width="2.4"/>'
            f'<rect x="{hx+132}" y="435" width="76" height="135" fill="#464D4B" stroke="{ink}" stroke-width="2.4"/>'
            f'<rect x="{hx+32}" y="660" width="94" height="200" fill="#3B2B1E" stroke="{ink}" stroke-width="2.8"/>'
            f'<rect x="{hx+160}" y="650" width="128" height="140" fill="{lamp}" fill-opacity="0.45" stroke="{ink}" stroke-width="2.6"/>'
            f'<rect x="{hx+70}" y="95" width="38" height="75" fill="{brick_d}" stroke="{ink}" stroke-width="2.4"/>'
            for i, hx in enumerate(range(60, 2100, 335))
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="860" fill="{p_base}"/>
          {houses}
          <!-- Cobblestone roadway & central drainage gutter -->
          <rect x="0" y="860" width="{W}" height="400" fill="#736B5C" stroke="{ink}" stroke-width="3.6"/>
          <path d="M 0 1015 L {W} 1035 L {W} 1075 L 0 1055 Z" fill="#514A38" stroke="{ink}" stroke-width="2.6"/>
          <!-- Distant horse-drawn dray silhouette -->
          <g transform="translate(1540, 815)" fill="#38342F" stroke="{ink}" stroke-width="2.4">
            <rect x="0" y="-55" width="150" height="55" rx="4"/>
            <circle cx="32" cy="12" r="28" fill="none" stroke-width="5"/>
            <circle cx="122" cy="12" r="28" fill="none" stroke-width="5"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=606).convert("RGB")

    if kind == "modest_household":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="890" fill="#C9BA9B"/>
          <rect y="640" width="{W}" height="250" fill="#8C7A5E" stroke="{ink}" stroke-width="3.0"/>
          <rect y="890" width="{W}" height="370" fill="#634B34" stroke="{ink}" stroke-width="3.6"/>
          <!-- Sash window onto Victorian brick street -->
          <rect x="260" y="165" width="440" height="510" fill="{p_light}" stroke="{ink}" stroke-width="4.0"/>
          <rect x="280" y="210" width="400" height="445" fill="{brick}" opacity="0.55"/>
          <line x1="260" y1="420" x2="700" y2="420" stroke="{ink}" stroke-width="5.0"/>
          <line x1="480" y1="165" x2="480" y2="675" stroke="{ink}" stroke-width="4.0"/>
          <!-- Brick hearth & iron kettle -->
          <rect x="1340" y="340" width="540" height="550" fill="{brick_d}" stroke="{ink}" stroke-width="3.8"/>
          <path d="M 1450 890 L 1450 560 Q 1610 490, 1770 560 L 1770 890 Z" fill="#2A2724" stroke="{ink}" stroke-width="3.4"/>
          <circle cx="1610" cy="790" r="46" fill="#3B3B38" stroke="{ink}" stroke-width="2.8"/>
          <!-- Simple wooden kitchen table & earthenware pitcher -->
          <rect x="780" y="730" width="480" height="24" fill="#6E4E32" stroke="{ink}" stroke-width="3.2"/>
          <rect x="820" y="754" width="22" height="230" fill="#593E27" stroke="{ink}" stroke-width="2.8"/>
          <rect x="1195" y="754" width="22" height="230" fill="#593E27" stroke="{ink}" stroke-width="2.8"/>
          <ellipse cx="980" cy="690" rx="34" ry="44" fill="#DFD4BC" stroke="{ink}" stroke-width="2.8"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=607).convert("RGB")

    if kind == "wealthy_bathroom":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="890" fill="#DFD2B5"/>
          <rect y="560" width="{W}" height="330" fill="#5C4028" stroke="{ink}" stroke-width="3.4"/>
          <rect y="890" width="{W}" height="370" fill="#C4B494" stroke="{ink}" stroke-width="3.6"/>
          <!-- Overhead mahogany & brass Victorian cistern + pull chain + mahogany WC seat -->
          <rect x="1220" y="135" width="320" height="135" rx="8" fill="#5A3921" stroke="{ink}" stroke-width="3.8"/>
          <rect x="1240" y="155" width="280" height="32" fill="{brass}" stroke="{ink}" stroke-width="2.2"/>
          <rect x="1364" y="270" width="32" height="395" fill="{brass}" stroke="{ink}" stroke-width="3.0"/>
          <!-- Pull chain & ceramic handle -->
          <line x1="1190" y1="220" x2="1190" y2="520" stroke="{ink}" stroke-width="3.5" stroke-dasharray="6 4"/>
          <rect x="1176" y="520" width="28" height="62" rx="10" fill="#F5EFE0" stroke="{ink}" stroke-width="2.8"/>
          <!-- Mahogany-boxed Victorian water closet -->
          <rect x="1190" y="665" width="360" height="245" rx="6" fill="#4F321C" stroke="{ink}" stroke-width="3.8"/>
          <ellipse cx="1370" cy="665" rx="145" ry="24" fill="#6B4528" stroke="{ink}" stroke-width="3.0"/>
          <ellipse cx="1370" cy="665" rx="85" ry="13" fill="#F5EFE0" stroke="{ink}" stroke-width="2.4"/>
          <!-- Washstand & framed print -->
          <rect x="340" y="210" width="260" height="290" fill="#F3E9D2" stroke="{ink}" stroke-width="3.4"/>
          <rect x="365" y="235" width="210" height="240" fill="{teal}" opacity="0.28" stroke="{ink}" stroke-width="2.0"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.0, seed=608).convert("RGB")

    if kind == "water_closet_cutaway":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="520" fill="{p_light}"/>
          <!-- Left: Spotless Victorian Townhouse cutaway -->
          <rect x="140" y="120" width="640" height="400" fill="#EFE4CC" stroke="{ink}" stroke-width="4.0"/>
          <rect x="140" y="90" width="640" height="34" fill="{brick}" stroke="{ink}" stroke-width="3.2"/>
          <rect x="360" y="170" width="140" height="58" fill="#5A3921" stroke="{ink}" stroke-width="2.8"/>
          <rect x="422" y="228" width="18" height="175" fill="{brass}" stroke="{ink}" stroke-width="2.4"/>
          <rect x="345" y="400" width="170" height="118" fill="#4F321C" stroke="{ink}" stroke-width="3.0"/>
          <!-- Right above ground: Westminster skyline & Thames -->
          {_westminster_skyline_svg(completed_clock_tower=False, ink=ink)}
          <!-- Underground Earth Strata & Brick Drain leading directly to Thames -->
          <rect x="0" y="520" width="1460" height="740" fill="#5E4D3B" stroke="{ink}" stroke-width="3.6"/>
          <rect x="1460" y="575" width="780" height="685" fill="{EP003_PALETTE['polluted_thames']}" stroke="{ink}" stroke-width="3.6"/>
          <!-- Drain conduit carrying waste directly from bathroom to river outfall -->
          <path d="M 430 520 L 430 760 Q 430 825, 510 825 L 1475 885" fill="none" stroke="{brick}" stroke-width="76" stroke-linecap="round"/>
          <path d="M 430 520 L 430 760 Q 430 825, 510 825 L 1475 885" fill="none" stroke="#463E2C" stroke-width="46" stroke-linecap="round"/>
          <!-- Brick outfall arch at river wall -->
          <path d="M 1435 945 L 1435 835 Q 1475 800, 1510 835 L 1510 945 Z" fill="{brick_d}" stroke="{ink}" stroke-width="3.5"/>
          <ellipse cx="1585" cy="915" rx="115" ry="34" fill="#4A422F" opacity="0.78"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=609).convert("RGB")

    if kind == "soho_broad_street_1854":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="855" fill="#D8CCB2"/>
          <!-- Subdued 1854 Soho brick buildings -->
          <rect x="90" y="150" width="640" height="705" fill="#7D5442" stroke="{ink}" stroke-width="3.4"/>
          <rect x="730" y="185" width="680" height="670" fill="#6C4B3D" stroke="{ink}" stroke-width="3.4"/>
          <rect x="1410" y="155" width="720" height="700" fill="#7A5645" stroke="{ink}" stroke-width="3.4"/>
          {"".join(f'<rect x="{wx}" y="{wy}" width="92" height="145" fill="#3B4140" stroke="{ink}" stroke-width="2.4"/>' for wy in (250, 465) for wx in (170, 350, 530, 820, 1020, 1220, 1510, 1710, 1910))}
          <rect x="310" y="625" width="220" height="38" fill="#EFE4CC" stroke="{ink}" stroke-width="2.4"/>
          <text x="420" y="652" text-anchor="middle" font-family="IBM Plex Sans, sans-serif" font-weight="700" font-size="24" fill="{ink}">BROAD ST.</text>
          <!-- Cobblestone pavement -->
          <rect x="0" y="855" width="{W}" height="405" fill="#686255" stroke="{ink}" stroke-width="3.6"/>
          <!-- Historic Broad Street Cast-Iron Public Water Pump -->
          <g transform="translate(1120, 895)">
            <rect x="-70" y="15" width="140" height="32" rx="4" fill="#8D8576" stroke="{ink}" stroke-width="3.0"/>
            <rect x="-26" y="-235" width="52" height="250" rx="8" fill="#2A2D2C" stroke="{ink}" stroke-width="3.4"/>
            <circle cx="0" cy="-250" r="28" fill="#2A2D2C" stroke="{ink}" stroke-width="3.2"/>
            <polygon points="-14,-278 14,-278 0,-312" fill="{brass}" stroke="{ink}" stroke-width="2.6"/>
            <!-- Spout & long curved pump handle -->
            <path d="M -26 -145 L -72 -145 L -78 -118" fill="none" stroke="#2A2D2C" stroke-width="16" stroke-linecap="round"/>
            <path d="M 24 -195 Q 92 -180, 112 -75" fill="none" stroke="{ink}" stroke-width="14" stroke-linecap="round"/>
            <circle cx="114" cy="-68" r="12" fill="{brass}" stroke="{ink}" stroke-width="2.4"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=610).convert("RGB")

    if kind == "physician_study_1854":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="890" fill="#51483C"/>
          <rect y="890" width="{W}" height="370" fill="#3A2B1D" stroke="{ink}" stroke-width="3.6"/>
          <!-- Pinned 1854 Soho map on study wall -->
          <rect x="1150" y="160" width="680" height="460" rx="6" fill="#F3E9D2" stroke="{ink}" stroke-width="4.0"/>
          <line x1="1210" y1="390" x2="1770" y2="390" stroke="#8C7E65" stroke-width="14"/>
          <line x1="1490" y1="205" x2="1490" y2="575" stroke="#8C7E65" stroke-width="14"/>
          <circle cx="1490" cy="390" r="34" fill="#A34E3B" fill-opacity="0.25" stroke="#A34E3B" stroke-width="3"/>
          <!-- Medical bookcases -->
          <rect x="140" y="140" width="580" height="750" fill="#362618" stroke="{ink}" stroke-width="3.8"/>
          {"".join(f'<rect x="165" y="{y}" width="530" height="15" fill="#523A24" stroke="{ink}" stroke-width="2.0"/>' for y in (290, 450, 610, 770))}
          <!-- Warm oil lamp glow on study desk -->
          <circle cx="960" cy="640" r="240" fill="{lamp}" fill-opacity="0.26"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=611).convert("RGB")

    if kind == "engineering_office":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="900" fill="#DFD3B8"/>
          <rect y="620" width="{W}" height="280" fill="#6A523B" stroke="{ink}" stroke-width="3.4"/>
          <rect y="900" width="{W}" height="360" fill="#4B3725" stroke="{ink}" stroke-width="3.6"/>
          <!-- Large framed Metropolitan Main Drainage wall elevation -->
          <rect x="220" y="130" width="920" height="430" fill="#354E4C" stroke="{ink}" stroke-width="4.2"/>
          <path d="M 270 365 Q 520 330, 760 365 T 1090 355" fill="none" stroke="#F3E9D2" stroke-width="14"/>
          <line x1="270" y1="255" x2="1090" y2="295" stroke="{brass}" stroke-width="6" stroke-dasharray="14 8"/>
          <line x1="270" y1="445" x2="1090" y2="475" stroke="{brass}" stroke-width="6" stroke-dasharray="14 8"/>
          <!-- Tall arched drafting office window -->
          <rect x="1360" y="125" width="520" height="495" fill="{p_light}" stroke="{ink}" stroke-width="4.0"/>
          <line x1="1620" y1="125" x2="1620" y2="620" stroke="{ink}" stroke-width="4.0"/>
          <line x1="1360" y1="370" x2="1880" y2="370" stroke="{ink}" stroke-width="4.0"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.0, seed=612).convert("RGB")

    if kind == "intercepting_sewer_cutaway":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="380" fill="{p_light}"/>
          <!-- London skyline above ground -->
          <g fill="{brick}" stroke="{ink}" stroke-width="2.6">
            <rect x="120" y="190" width="260" height="190"/><rect x="420" y="160" width="310" height="220"/>
            <rect x="780" y="205" width="290" height="175"/><rect x="1140" y="170" width="280" height="210"/>
          </g>
          <!-- Pumping station brick tower on eastern end -->
          <rect x="1660" y="140" width="340" height="240" fill="{brick_d}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="1910" y="45" width="52" height="335" fill="{brick}" stroke="{ink}" stroke-width="3.2"/>
          <!-- Underground London clay strata -->
          <rect x="0" y="380" width="{W}" height="880" fill="#594938" stroke="{ink}" stroke-width="4.0"/>
          <!-- Three eastward gravity-sloping brick intercepting sewers -->
          <g stroke-linecap="round">
            <line x1="120" y1="510" x2="1740" y2="600" stroke="{brick}" stroke-width="64"/>
            <line x1="120" y1="510" x2="1740" y2="600" stroke="{teal}" stroke-width="34"/>
            <line x1="120" y1="735" x2="1740" y2="835" stroke="{brick}" stroke-width="74"/>
            <line x1="120" y1="735" x2="1740" y2="835" stroke="{teal}" stroke-width="40"/>
            <line x1="120" y1="975" x2="1740" y2="1085" stroke="{brick}" stroke-width="84"/>
            <line x1="120" y1="975" x2="1740" y2="1085" stroke="{teal}" stroke-width="46"/>
            <!-- Vertical local drains intercepted BEFORE river -->
            <line x1="360" y1="380" x2="360" y2="748" stroke="{brick}" stroke-width="30"/>
            <line x1="890" y1="380" x2="890" y2="995" stroke="{brick}" stroke-width="30"/>
            <line x1="1360" y1="380" x2="1360" y2="1055" stroke="{brick}" stroke-width="30"/>
            <!-- Pumping lift shaft at eastern station -->
            <rect x="1710" y="560" width="160" height="560" rx="12" fill="#3B3A37" stroke="{ink}" stroke-width="4.0"/>
            <line x1="1870" y1="620" x2="2160" y2="645" stroke="{brick}" stroke-width="76"/>
            <line x1="1870" y1="620" x2="2160" y2="645" stroke="{teal}" stroke-width="42"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=613).convert("RGB")

    if kind == "street_excavation_1859":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="560" fill="{p_base}"/>
          <!-- Flanking Victorian brick buildings -->
          <rect x="60" y="130" width="580" height="430" fill="{brick}" stroke="{ink}" stroke-width="3.4"/>
          <rect x="1560" y="145" width="610" height="415" fill="#825340" stroke="{ink}" stroke-width="3.4"/>
          <!-- Timber tripod hoist -->
          <line x1="920" y1="560" x2="1110" y2="140" stroke="#5A3F26" stroke-width="18"/>
          <line x1="1300" y1="560" x2="1110" y2="140" stroke="#5A3F26" stroke-width="18"/>
          <line x1="1110" y1="140" x2="1110" y2="680" stroke="{ink}" stroke-width="4"/>
          <!-- Deep timber-shored street trench with massive brick sewer arch under construction -->
          <rect x="0" y="560" width="{W}" height="700" fill="#6D5A46" stroke="{ink}" stroke-width="3.8"/>
          <rect x="320" y="580" width="1600" height="620" fill="#46382B" stroke="{ink}" stroke-width="4.0"/>
          {"".join(f'<rect x="{tx}" y="580" width="28" height="620" fill="#6B4C30" stroke="{ink}" stroke-width="2.4"/>' for tx in range(360, 1900, 180))}
          <rect x="320" y="690" width="1600" height="26" fill="#7D5A3A" stroke="{ink}" stroke-width="2.8"/>
          <!-- Rising double-ring Victorian red-brick sewer arch -->
          <path d="M 680 1190 L 680 940 Q 1120 660, 1560 940 L 1560 1190 Z" fill="{brick}" stroke="{ink}" stroke-width="4.5"/>
          <path d="M 760 1190 L 760 965 Q 1120 745, 1480 965 L 1480 1190 Z" fill="#25221E" stroke="{ink}" stroke-width="4.0"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.8, seed=614).convert("RGB")

    if kind in ("brick_sewer_tunnel", "brick_sewer_tunnel_modern"):
        modern = kind == "brick_sewer_tunnel_modern"
        glow_col = "#CBE6E2" if modern else lamp
        rings = "".join(
            f'<ellipse cx="1120" cy="640" rx="{940 - i*135}" ry="{610 - i*86}" fill="none" stroke="{ink}" stroke-width="{4.2 - i*0.4:.1f}"/>'
            for i in range(6)
        )
        lamps = "".join(
            f'<circle cx="{lx}" cy="{320 + i*48}" r="{95 - i*18}" fill="{glow_col}" fill-opacity="0.34"/>'
            f'<rect x="{lx-12}" y="{305 + i*48}" width="24" height="32" rx="4" fill="{glow_col}" stroke="{ink}" stroke-width="2.2"/>'
            for i, lx in enumerate((560, 820, 990))
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="{H}" fill="{brick_d}"/>
          <ellipse cx="1120" cy="640" rx="920" ry="595" fill="{brick}" stroke="{ink}" stroke-width="4.5"/>
          {rings}
          <ellipse cx="1120" cy="650" rx="220" ry="155" fill="#1D1B18" stroke="{ink}" stroke-width="3.5"/>
          <!-- Flowing channel & dry brick inspection walkway ledge -->
          <path d="M 240 1260 L 920 765 L 1320 765 L 2000 1260 Z" fill="{teal}" stroke="{ink}" stroke-width="3.4"/>
          <polygon points="140,1260 490,1260 955,775 885,755" fill="#8D7D67" stroke="{ink}" stroke-width="3.2"/>
          {lamps}
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.8, seed=615 + int(modern)).convert("RGB")

    if kind == "pumping_station_cathedral":
        # Crossness-inspired ornate Victorian 'Cathedral of Sewage' interior
        arches = "".join(
            f'<path d="M {ax} 960 L {ax} 390 Q {ax+170} 210, {ax+340} 390 L {ax+340} 960" fill="none" stroke="{teal}" stroke-width="26"/>'
            f'<path d="M {ax} 960 L {ax} 390 Q {ax+170} 210, {ax+340} 390 L {ax+340} 960" fill="none" stroke="{brass}" stroke-width="8" stroke-dasharray="14 10"/>'
            f'<circle cx="{ax+170}" cy="245" r="36" fill="none" stroke="{EP003_PALETTE["archive_red"]}" stroke-width="7"/>'
            f'<rect x="{ax-18}" y="390" width="36" height="570" fill="{teal}" stroke="{ink}" stroke-width="3.2"/>'
            f'<rect x="{ax-26}" y="370" width="52" height="24" fill="{brass}" stroke="{ink}" stroke-width="2.4"/>'
            for ax in (180, 620, 1060, 1500)
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <!-- Polychrome Victorian brick hall -->
          <rect width="{W}" height="960" fill="#E8DCC2"/>
          {"".join(f'<rect y="{ry}" width="{W}" height="34" fill="{brick}" opacity="0.32"/>' for ry in range(120, 920, 110))}
          <rect y="960" width="{W}" height="300" fill="#5A5346" stroke="{ink}" stroke-width="4.0"/>
          {arches}
          <!-- Monumental Victorian Rocking Beam Engine & Flywheel -->
          <circle cx="1520" cy="720" r="240" fill="none" stroke="#2D3130" stroke-width="28"/>
          <circle cx="1520" cy="720" r="240" fill="none" stroke="{brass}" stroke-width="6"/>
          {"".join(f'<line x1="1520" y1="720" x2="{1520 + 235*math.cos(a):.1f}" y2="{720 + 235*math.sin(a):.1f}" stroke="#2D3130" stroke-width="12"/>' for a in [i*math.pi/4 for i in range(8)])}
          <circle cx="1520" cy="720" r="34" fill="{brass}" stroke="{ink}" stroke-width="3.4"/>
          <polygon points="880,350 1580,430 1565,485 865,405" fill="{EP003_PALETTE['archive_red']}" stroke="{ink}" stroke-width="3.8"/>
          <rect x="875" y="405" width="46" height="555" fill="#3A3E3D" stroke="{ink}" stroke-width="3.2"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.2, seed=617).convert("RGB")

    if kind == "embankment_layered_cutaway":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
          <rect width="{W}" height="470" fill="{p_light}"/>
          {_westminster_skyline_svg(completed_clock_tower=True, ink=ink)}
          <!-- Clean Thames on right & Granite Embankment Promenade on left -->
          <rect x="1480" y="520" width="760" height="740" fill="{teal}" stroke="{ink}" stroke-width="3.6"/>
          <rect x="0" y="470" width="1500" height="70" fill="#A59E90" stroke="{ink}" stroke-width="3.8"/>
          <!-- Dolphin cast-iron lampposts & plane trees above ground -->
          <rect x="340" y="250" width="16" height="220" fill="#2A2E2D" stroke="{ink}" stroke-width="2.4"/>
          <circle cx="348" cy="232" r="22" fill="{lamp}" stroke="{ink}" stroke-width="2.6"/>
          <circle cx="760" cy="310" r="95" fill="{olive}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="748" y="395" width="24" height="75" fill="#523C28" stroke="{ink}" stroke-width="2.4"/>
          <!-- Sub-surface engineered layers beneath pedestrian -->
          <rect x="0" y="540" width="1485" height="720" fill="#635443" stroke="{ink}" stroke-width="4.0"/>
          <!-- Layer 1: Utility pipe gallery -->
          <rect x="120" y="595" width="1220" height="115" rx="22" fill="#8B7D69" stroke="{ink}" stroke-width="3.4"/>
          <line x1="140" y1="655" x2="1320" y2="655" stroke="{brass}" stroke-width="18"/>
          <!-- Layer 2: Low-Level Brick Intercepting Sewer -->
          <ellipse cx="1160" cy="895" rx="145" ry="165" fill="{brick}" stroke="{ink}" stroke-width="4.0"/>
          <ellipse cx="1160" cy="895" rx="102" ry="122" fill="#22201D" stroke="{ink}" stroke-width="3.0"/>
          <path d="M 1068 945 Q 1160 975, 1252 945 L 1235 1010 L 1085 1010 Z" fill="{teal}"/>
          <!-- Layer 3: District Underground Railway brick arch tunnel -->
          <path d="M 210 1120 L 210 880 Q 540 710, 870 880 L 870 1120 Z" fill="{brick}" stroke="{ink}" stroke-width="4.2"/>
          <path d="M 260 1120 L 260 905 Q 540 765, 820 905 L 820 1120 Z" fill="#2A2825" stroke="{ink}" stroke-width="3.4"/>
          <rect x="360" y="955" width="360" height="135" rx="12" fill="#7D533E" stroke="{ink}" stroke-width="3.0"/>
          <circle cx="540" cy="1015" r="24" fill="{lamp}" stroke="{ink}" stroke-width="2.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.5, seed=618).convert("RGB")

    # Default: thames_embankment_1875 (completed granite Victoria Embankment & completed Westminster Clock Tower)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <rect width="{W}" height="560" fill="{p_light}"/>
      {_westminster_skyline_svg(completed_clock_tower=True, ink=ink)}
      <!-- Clean flowing deep-teal Thames -->
      <rect x="0" y="560" width="{W}" height="310" fill="{teal}" stroke="{ink}" stroke-width="3.2"/>
      <polygon points="780,655 1120,655 1085,705 815,705" fill="#4E3B2B" stroke="{ink}" stroke-width="2.8"/>
      <!-- Dressed granite Victoria Embankment wall, ornate dolphin lampposts & promenade -->
      <rect x="0" y="830" width="{W}" height="95" fill="#9E9789" stroke="{ink}" stroke-width="3.8"/>
      <rect x="0" y="925" width="{W}" height="335" fill="#BFB59E" stroke="{ink}" stroke-width="3.6"/>
      {"".join(
          f'<rect x="{lx}" y="610" width="18" height="225" fill="#2A2E2D" stroke="{ink}" stroke-width="2.6"/>'
          f'<circle cx="{lx+9}" cy="588" r="24" fill="{lamp}" stroke="{ink}" stroke-width="2.8"/>'
          for lx in (280, 880, 1480, 2020)
      )}
      {"".join(
          f'<rect x="{tx-12}" y="730" width="24" height="102" fill="#523C28" stroke="{ink}" stroke-width="2.4"/>'
          f'<circle cx="{tx}" cy="645" r="88" fill="{olive}" stroke="{ink}" stroke-width="3.0"/>'
          for tx in (580, 1180, 1760)
      )}
    </svg>"""
    return apply_paper_stock_grain(svg_to_rgba(svg, W, H), strength=10.2, seed=619).convert("RGB")
