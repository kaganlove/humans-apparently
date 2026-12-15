"""V7.3 — Reusable Permanent Channel Branding Infrastructure (Paper Archive Intro & Stamped End-Screen Outro).

Provides configurable, deterministic 1920x1080 @ 24 fps rendering and foley cue schedules for:
1. `render_archive_intro_frame`: Historical archive dossier opens on the archivist's desk, revealing
   episode-specific illustrated specimen plates, the `HUMANS, APPARENTLY` masthead, and `ARCHIVE ENTRY XXX: SUBJECT`,
   before transitioning seamlessly into the documentary body.
2. `render_archive_outro_frame`: Episode dossier folds shut on the left third, receives a restrained terracotta
   `ARCHIVED` stamp alongside the archive number and channel title, and holds an unobstructed YouTube end-screen mat.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter

from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .scenes import FPS, OUT_H, OUT_W, _style_frame_chrome, cosine_ease
from .textures import apply_paper_stock_grain, svg_to_rgba

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SHARED_BRANDING_DIR = PROJECT_ROOT / "assets" / "channel_branding"


@dataclass(frozen=True)
class ArchiveBrandingConfig:
    entry_number: int = 1
    entry_code: str = "001"
    entry_spoken_word: str = "one"
    episode_title: str = "The City Humans Built Beneath Their Own City"
    historical_subject: str = "Derinkuyu"
    artifact_id: str = "derinkuyu_stone_wheel"
    end_screen_layout: str = "standard_right_mat"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@lru_cache(maxsize=2)
def _build_archivist_desk_bg() -> Image.Image:
    """Dark engraved walnut & charcoal archival desk with warm radial brass-lamp illumination."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="#191D21"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#engraving_hatch)" opacity="0.26"/>
      <!-- Subtle archival drafting rule lines on desk mat -->
      <rect x="38" y="38" width="{OUT_W - 76}" height="{OUT_H - 76}" fill="none" stroke="#343B42" stroke-width="1.6"/>
      <line x1="38" y1="540" x2="1882" y2="540" stroke="#282E34" stroke-width="1.0" stroke-dasharray="8 8"/>
      <line x1="960" y1="38" x2="960" y2="1042" stroke="#282E34" stroke-width="1.0" stroke-dasharray="8 8"/>
      <!-- Warm desk-lamp pool -->
      <circle cx="960" cy="510" r="680" fill="url(#lamp_glow)" opacity="0.55"/>
    </svg>"""
    im = svg_to_rgba(svg, OUT_W, OUT_H)
    return apply_paper_stock_grain(im, strength=8.5, seed=7301, laid_lines=False)


@lru_cache(maxsize=8)
def _build_specimen_cards(artifact_id: str) -> Tuple[Image.Image, Image.Image]:
    """Render two episode-specific illustrated Paper Archive specimen plates with cream bevels."""
    ink = PALETTE["charcoal_ink"]
    teal = PALETTE["teal_deep"]
    terra = PALETTE["terracotta_base"]
    ochre = PALETTE["ochre_base"]

    if artifact_id == "derinkuyu_stone_wheel":
        svg_a = f"""<svg xmlns="http://www.w3.org/2000/svg" width="350" height="240" viewBox="0 0 350 240">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="342" height="232" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="322" height="178" fill="{PALETTE['parchment_warm']}" stroke="{teal}" stroke-width="1.6"/>
          <!-- Subterranean tunnel arch & rolling circular stone door -->
          <path d="M 48 182 V 86 C 48 48, 178 48, 178 86 V 182 Z" fill="{PALETTE['charcoal_deep']}" stroke="{ink}" stroke-width="2.6"/>
          <circle cx="152" cy="118" r="62" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>
          <circle cx="152" cy="118" r="46" fill="none" stroke="{ink}" stroke-width="1.4" stroke-dasharray="6 5"/>
          <circle cx="152" cy="118" r="11" fill="{PALETTE['charcoal_deep']}" stroke="{ink}" stroke-width="2.4"/>
          <!-- Cutaway stairs on right -->
          <path d="M 225 60 H 255 V 88 H 285 V 116 H 315 V 144 H 326 V 182 H 225 Z" fill="{teal}" opacity="0.82" stroke="{ink}" stroke-width="2.2"/>
          <line x1="14" y1="182" x2="336" y2="182" stroke="{ink}" stroke-width="2.6"/>
        </svg>"""
        cap_a = "PLATE I · STONE BOLT-HOLE"
    elif artifact_id == "emu_feather_and_ledger":
        svg_a = f"""<svg xmlns="http://www.w3.org/2000/svg" width="350" height="240" viewBox="0 0 350 240">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="342" height="232" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="322" height="178" fill="{PALETTE['parchment_warm']}" stroke="{teal}" stroke-width="1.6"/>
          <!-- Shaggy paired emu plume specimen + three-toed footprint -->
          <path d="M 68 168 Q 112 96, 178 46" fill="none" stroke="#62594D" stroke-width="4.2" stroke-linecap="round"/>
          {"".join(f'<path d="M {76 + k*9} {158 - k*10} Q {60 + k*8} {132 - k*9}, {84 + k*10} {116 - k*9}" fill="none" stroke="#62594D" stroke-width="2.2"/>' for k in range(10))}
          {"".join(f'<path d="M {78 + k*9} {156 - k*10} Q {102 + k*9} {154 - k*9}, {116 + k*9} {136 - k*9}" fill="none" stroke="#77734E" stroke-width="2.2"/>' for k in range(10))}
          <!-- Three forward-facing emu toes track -->
          <path d="M 255 154 L 230 96 M 255 154 L 258 84 M 255 154 L 288 98" fill="none" stroke="{ink}" stroke-width="6.5" stroke-linecap="round"/>
          <circle cx="255" cy="156" r="9" fill="{ink}"/>
        </svg>"""
        cap_a = "SPECIMEN · DROMAIUS PLUME"
        svg_b = f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="215" viewBox="0 0 320 215">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="312" height="207" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="292" height="154" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="1.5"/>
          <!-- Wheat stalk + farm account ledger + bent fence wire -->
          <rect x="46" y="44" width="112" height="106" rx="4" fill="#B66D49" stroke="{ink}" stroke-width="2.8"/>
          <line x1="62" y1="44" x2="62" y2="150" stroke="{ink}" stroke-width="2.4"/>
          <rect x="76" y="66" width="66" height="26" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="1.8"/>
          <path d="M 212 152 Q 226 96, 248 42" fill="none" stroke="#C5A15A" stroke-width="4.0" stroke-linecap="round"/>
          {"".join(f'<ellipse cx="{220 + j*4}" cy="{128 - j*13}" rx="9" ry="5" transform="rotate(-28 {220 + j*4} {128 - j*13})" fill="#C5A15A" stroke="{ink}" stroke-width="1.6"/>' for j in range(6))}
        </svg>"""
        cap_b = "CAMPION · WHEAT & LEDGER"
        im_a = apply_paper_stock_grain(svg_to_rgba(svg_a, 350, 240), strength=11.0, seed=7312, laid_lines=True)
        ImageDraw.Draw(im_a).text((22, 202), cap_a, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 16))
        im_b = apply_paper_stock_grain(svg_to_rgba(svg_b, 320, 215), strength=11.0, seed=7313, laid_lines=True)
        ImageDraw.Draw(im_b).text((22, 178), cap_b, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 15))
        return im_a, im_b
    elif artifact_id == "victorian_sewer_and_pump":
        svg_a = f"""<svg xmlns="http://www.w3.org/2000/svg" width="350" height="240" viewBox="0 0 350 240">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="342" height="232" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="322" height="178" fill="{PALETTE['parchment_warm']}" stroke="{teal}" stroke-width="1.6"/>
          <!-- Bazalgette egg-shaped Victorian brick tunnel arch & water channel -->
          <ellipse cx="175" cy="108" rx="64" ry="74" fill="#925F49" stroke="{ink}" stroke-width="3.0"/>
          <ellipse cx="175" cy="108" rx="44" ry="54" fill="#252422" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 136 132 Q 175 148, 214 132 L 204 158 L 146 158 Z" fill="#354E4C"/>
        </svg>"""
        cap_a = "PLATE I · BRICK INTERCEPTOR"
        svg_b = f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="215" viewBox="0 0 320 215">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="312" height="207" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="292" height="154" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="1.5"/>
          <!-- Cast-iron Victorian Broad Street pump & 18-day bill -->
          <rect x="74" y="46" width="24" height="106" rx="4" fill="#2E3231" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 74 86 L 52 86 L 48 98 M 98 68 Q 132 76, 138 124" fill="none" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>
          <rect x="178" y="54" width="96" height="96" rx="4" fill="#F3E9D2" stroke="{ink}" stroke-width="2.4"/>
          <rect x="178" y="88" width="96" height="14" fill="#354E4C"/>
        </svg>"""
        cap_b = "1858 · WESTMINSTER & SOHO"
        im_a = apply_paper_stock_grain(svg_to_rgba(svg_a, 350, 240), strength=11.0, seed=7322, laid_lines=True)
        ImageDraw.Draw(im_a).text((22, 202), cap_a, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 16))
        im_b = apply_paper_stock_grain(svg_to_rgba(svg_b, 320, 215), strength=11.0, seed=7323, laid_lines=True)
        ImageDraw.Draw(im_b).text((22, 178), cap_b, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 15))
        return im_a, im_b
    else:
        svg_a = f"""<svg xmlns="http://www.w3.org/2000/svg" width="350" height="240" viewBox="0 0 350 240">
          {svg_shared_defs("cutout")}
          <rect x="4" y="4" width="342" height="232" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <rect x="14" y="14" width="322" height="178" fill="{PALETTE['parchment_warm']}" stroke="{teal}" stroke-width="1.6"/>
          <circle cx="175" cy="103" r="56" fill="none" stroke="{ink}" stroke-width="2.8"/>
          <path d="M 175 47 V 159 M 119 103 H 231" stroke="{terra}" stroke-width="2.2"/>
        </svg>"""
        cap_a = "PLATE I · ARCHIVE SPECIMEN"

    svg_b = f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="215" viewBox="0 0 320 215">
      {svg_shared_defs("cutout")}
      <rect x="4" y="4" width="312" height="207" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="14" y="14" width="292" height="154" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="1.5"/>
      <!-- Terracotta Byzantine oil lamp + flame + iron pickaxe -->
      <ellipse cx="112" cy="122" rx="46" ry="24" fill="{terra}" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 152 118 L 178 110 L 166 132 Z" fill="{terra}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 66 116 C 48 104, 48 134, 68 128" fill="none" stroke="{ink}" stroke-width="3.0"/>
      <path d="M 176 106 C 170 86, 184 78, 182 98 C 188 90, 186 106, 176 106 Z" fill="{ochre}" stroke="{ink}" stroke-width="1.8"/>
      <!-- Iron stone-cutter pick -->
      <line x1="215" y1="148" x2="268" y2="54" stroke="{PALETTE['ochre_umber']}" stroke-width="6.5" stroke-linecap="round"/>
      <path d="M 226 62 Q 262 42, 290 76" fill="none" stroke="{PALETTE['charcoal_slate']}" stroke-width="7.0" stroke-linecap="round"/>
    </svg>"""
    cap_b = "PLATE II · TUFF & OIL LAMP"

    im_a = apply_paper_stock_grain(svg_to_rgba(svg_a, 350, 240), strength=11.0, seed=7310, laid_lines=True)
    da = ImageDraw.Draw(im_a)
    da.text((22, 202), cap_a, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 16))

    im_b = apply_paper_stock_grain(svg_to_rgba(svg_b, 320, 215), strength=11.0, seed=7311, laid_lines=True)
    db = ImageDraw.Draw(im_b)
    db.text((22, 178), cap_b, fill=hex_to_rgb(ink), font=load_archive_font("mono_medium", 15))
    return im_a, im_b


def _paste_with_soft_shadow(canvas: Image.Image, card: Image.Image, pos: Tuple[int, int], angle_deg: float = 0.0) -> None:
    rot = card.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True) if abs(angle_deg) > 0.05 else card
    alpha = rot.split()[3]
    sh = Image.new("RGBA", rot.size, (12, 14, 16, 0))
    sh.putalpha(alpha.point(lambda a: int(a * 0.42)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    canvas.alpha_composite(sh, (pos[0] + 6, pos[1] + 8))
    canvas.alpha_composite(rot, pos)


def _draw_wax_seal(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, label: str) -> None:
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    terra = hex_to_rgb(PALETTE["terracotta_base"])
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=terra, outline=ink, width=3)
    r_in = int(radius * 0.75)
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=ivory, width=2)
    f = load_archive_font("mono_medium", max(14, int(radius * 0.48)))
    bb = draw.textbbox((0, 0), label, font=f)
    draw.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 2), label, fill=ivory, font=f)


def render_archive_intro_frame(
    u: float,
    config: ArchiveBrandingConfig,
    transition_target_rgb: Optional[Image.Image] = None,
) -> Image.Image:
    """
    Render frame at normalized progress `u` in [0.0, 1.0] for the ~7-10s Reusable Paper Archive Intro:
    - 0.00..0.28: Heavy archival dossier opens smoothly around its left linen spine.
    - 0.16..0.55: `HUMANS, APPARENTLY` masthead & illustrated specimen plates slide cleanly onto the leaf.
    - 0.56..0.90: Episode-specific `ARCHIVE ENTRY XXX · SUBJECT` card settles into focus.
    - 0.88..1.00: Gentle camera drift & optional cross-dissolve into the documentary scene.
    """
    u = min(1.0, max(0.0, float(u)))
    canvas = _build_archivist_desk_bg().copy()
    d = ImageDraw.Draw(canvas, "RGBA")

    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])
    ochre_folder = hex_to_rgb("#C9AE82")
    folder_dark = hex_to_rgb("#9E8258")
    spine_col = hex_to_rgb("#5E2B20")
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    warm_leaf = hex_to_rgb(PALETTE["parchment_light"])

    # Dossier right-hand base board (x=470..1560, y=155..925) + top index tab
    fx0, fy0, fx1, fy1 = 470, 155, 1560, 925
    d.rounded_rectangle([fx0 + 8, fy0 + 10, fx1 + 12, fy1 + 14], radius=10, fill=(10, 12, 14, 135))
    d.rounded_rectangle([1270, fy0 - 34, 1525, fy0 + 18], radius=8, fill=ochre_folder, outline=ink, width=3)
    d.text((1302, fy0 - 24), f"ARCHIVE {config.entry_code}", fill=ink, font=load_archive_font("mono_medium", 20))
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=8, fill=ochre_folder, outline=ink, width=4)

    # Inside ivory archival leaf
    lx0, ly0, lx1, ly1 = fx0 + 34, fy0 + 32, fx1 - 34, fy1 - 32
    d.rectangle([lx0, ly0, lx1, ly1], fill=ivory, outline=ink, width=3)
    d.rectangle([lx0 + 10, ly0 + 10, lx1 - 10, ly1 - 10], outline=teal, width=1)

    # Masthead on inside upper leaf
    f_title = load_archive_font("sans_bold", 44)
    f_tag = load_archive_font("mono_medium", 17)
    d.text((lx0 + 38, ly0 + 32), "HUMANS, APPARENTLY", fill=ink, font=f_title)
    d.line([(lx0 + 38, ly0 + 92), (lx1 - 38, ly0 + 92)], fill=ink, width=3)
    d.text(
        (lx0 + 38, ly0 + 104),
        "ARCHIVE OF HUMAN HISTORY, INGENUITY & QUESTIONABLE DECISIONS",
        fill=teal,
        font=f_tag,
    )

    # Specimen plates sliding out onto the dossier leaf (u = 0.20 .. 0.62)
    card_a, card_b = _build_specimen_cards(config.artifact_id)
    u_ca = cosine_ease(min(1.0, max(0.0, (u - 0.18) / 0.26)))
    u_cb = cosine_ease(min(1.0, max(0.0, (u - 0.30) / 0.26)))
    if u_ca > 0.02:
        ax = int(round(lx0 + 52 + (1.0 - u_ca) * (-60)))
        ay = int(round(ly0 + 168 + (1.0 - u_ca) * 28))
        _paste_with_soft_shadow(canvas, card_a, (ax, ay), angle_deg=-2.6 * u_ca)
    if u_cb > 0.02:
        bx = int(round(lx0 + 445 + (1.0 - u_cb) * 65))
        by = int(round(ly0 + 178 + (1.0 - u_cb) * 32))
        _paste_with_soft_shadow(canvas, card_b, (bx, by), angle_deg=2.4 * u_cb)

    d = ImageDraw.Draw(canvas, "RGBA")

    # Episode-specific Subject Index Card ("Archive entry one: Derinkuyu.") rising at u = 0.54 .. 0.80
    u_id = cosine_ease(min(1.0, max(0.0, (u - 0.54) / 0.22)))
    if u_id > 0.01:
        cy_off = int(round((1.0 - u_id) * 36))
        alpha_id = int(round(255 * u_id))
        ix0, iy0, ix1, iy1 = lx0 + 48, ly1 - 210 + cy_off, lx1 - 48, ly1 - 38 + cy_off
        id_card = Image.new("RGBA", (ix1 - ix0, iy1 - iy0), (*warm_leaf, alpha_id))
        di = ImageDraw.Draw(id_card, "RGBA")
        di.rectangle([0, 0, ix1 - ix0 - 1, iy1 - iy0 - 1], outline=(*ink, alpha_id), width=3)
        di.rectangle([8, 8, ix1 - ix0 - 9, iy1 - iy0 - 9], outline=(*terra, alpha_id), width=2)
        di.text((28, 28 if not config.episode_title else 24), f"ARCHIVE ENTRY {config.entry_code}", fill=(*teal, alpha_id), font=load_archive_font("mono_medium", 22))
        di.text((28, 72 if not config.episode_title else 60), config.historical_subject.upper(), fill=(*ink, alpha_id), font=load_archive_font("sans_bold", 44))
        if config.episode_title:
            di.text((30, 120), config.episode_title, fill=(*terra, alpha_id), font=load_archive_font("sans_medium", 21))
        if u_id > 0.65:
            _draw_wax_seal(di, ix1 - ix0 - 78, (iy1 - iy0) // 2, 46, config.entry_code)
        canvas.alpha_composite(id_card, (ix0, iy0))
        d = ImageDraw.Draw(canvas, "RGBA")

    # Hinged front dossier cover opening around left linen spine (x = fx0 = 470) across u = 0.02 .. 0.30!
    u_open = cosine_ease(min(1.0, max(0.0, (u - 0.02) / 0.28)))
    full_w = fx1 - fx0
    # cos(theta) from +1.0 (closed over right board) -> -0.30 (folded open onto left desk)
    cos_th = 1.0 - 1.30 * u_open
    cov_x = int(round(fx0 + full_w * cos_th))
    if cos_th >= 0.0:
        # Outer front cover still partially covering the right leaf + subtle edge shadow
        sh_end = min(fx1, cov_x + 24)
        if sh_end > cov_x:
            d.rectangle([cov_x, fy0 + 8, sh_end, fy1 - 8], fill=(24, 26, 28, int(48 * (1.0 - u_open))))
        if cov_x > fx0 + 6:
            d.rounded_rectangle([fx0, fy0, cov_x, fy1], radius=6, fill=ochre_folder, outline=ink, width=4)
            if cos_th > 0.38:
                cx_m = fx0 + int((cov_x - fx0) * 0.52)
                _draw_wax_seal(d, cx_m, (fy0 + fy1) // 2, max(16, int(52 * cos_th)), "HA")
    else:
        # Inner front cover folded open onto the left side of the desk (cov_x .. fx0)
        d.rounded_rectangle([cov_x - 6, fy0 + 8, fx0, fy1 + 10], radius=6, fill=(10, 12, 14, 120))
        d.rounded_rectangle([cov_x, fy0, fx0, fy1], radius=6, fill=folder_dark, outline=ink, width=4)
        if fx0 - cov_x > 44:
            d.rectangle([cov_x + 16, fy0 + 28, fx0 - 14, fy1 - 28], fill=warm_leaf, outline=ink, width=2)

    # Terracotta-brown cloth binding spine strip along hinge x = fx0
    d.rectangle([fx0 - 12, fy0, fx0 + 14, fy1], fill=spine_col, outline=ink, width=3)

    # Gentle progressive push-in (1.00 -> 1.045) for calm archival motion
    zoom = 1.0 + 0.045 * cosine_ease(u)
    if zoom > 1.001:
        cw, ch = int(round(OUT_W / zoom)), int(round(OUT_H / zoom))
        x0 = (OUT_W - cw) // 2
        y0 = (OUT_H - ch) // 2
        canvas = canvas.crop((x0, y0, x0 + cw, y0 + ch)).resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)

    canvas.alpha_composite(_style_frame_chrome("cutout"))
    rgb = canvas.convert("RGB")

    # Seamless cross-dissolve into documentary body over final 12% of intro window
    if transition_target_rgb is not None and u >= 0.88:
        blend_u = cosine_ease((u - 0.88) / 0.12)
        rgb = Image.blend(rgb, transition_target_rgb.convert("RGB"), blend_u)
    return rgb


def render_archive_outro_frame(
    local_t: float,
    total_dur: float,
    config: ArchiveBrandingConfig,
) -> Image.Image:
    """
    Render frame at `local_t` seconds (within `total_dur` ~10-15s) for the Reusable Paper Archive Outro:
    - Left third (`x=84..748`): Episode dossier folds shut (`0.2..1.3s`), displays `HUMANS, APPARENTLY` and
      `ARCHIVE ENTRY XXX · SUBJECT`, and receives a restrained terracotta `ARCHIVED` stamp at `t=2.40s`.
    - Right two-thirds (`x=804..1836`): Unobstructed warm archival mounting board for YouTube End-Screen elements.
    """
    canvas = _build_archivist_desk_bg().copy()
    d = ImageDraw.Draw(canvas, "RGBA")

    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])
    ochre_folder = hex_to_rgb("#C9AE82")
    spine_col = hex_to_rgb("#5E2B20")
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    mat_col = hex_to_rgb(PALETTE["parchment_light"])

    # 1. Right Two-Thirds: Unobstructed YouTube End-Screen Mounting Mat (x=804..1836, y=104..976)
    mx0, my0, mx1, my1 = 804, 104, 1836, 976
    d.rounded_rectangle([mx0 + 8, my0 + 10, mx1 + 10, my1 + 12], radius=8, fill=(10, 12, 14, 125))
    mat = Image.new("RGBA", (mx1 - mx0, my1 - my0), (*mat_col, 255))
    mat = apply_paper_stock_grain(mat, strength=10.5, seed=7320, laid_lines=True)
    dm = ImageDraw.Draw(mat, "RGBA")
    dm.rectangle([0, 0, mx1 - mx0 - 1, my1 - my0 - 1], outline=ink, width=4)
    dm.rectangle([12, 12, mx1 - mx0 - 13, my1 - my0 - 13], outline=teal, width=2)

    # Subtle archival corner crop-marks framing unobstructed YouTube End Screen slots (zero clutter inside!)
    if config.end_screen_layout == "standard_right_mat":
        # Slot A: 16:9 Next Video Card Safe Zone (640x360 inside mat)
        vx0, vy0, vx1, vy1 = 196, 86, 836, 446
        # Slot B: Subscribe / Playlist Safe Zone below (640x240 inside mat)
        sx0, sy0, sx1, sy1 = 196, 520, 836, 760
        for bx0, by0, bx1, by1 in [(vx0, vy0, vx1, vy1), (sx0, sy0, sx1, sy1)]:
            for cx, cy, dx, dy in [(bx0, by0, 22, 22), (bx1, by0, -22, 22), (bx0, by1, 22, -22), (bx1, by1, -22, -22)]:
                dm.line([(cx, cy), (cx + dx, cy)], fill=(*teal, 145), width=2)
                dm.line([(cx, cy), (cx, cy + dy)], fill=(*teal, 145), width=2)
        dm.text((vx0, vy0 - 28), "RECOMMENDED ARCHIVE RECORD", fill=teal, font=load_archive_font("mono_medium", 16))
        dm.text((sx0, sy1 + 14), "CONTINUING OBSERVATION", fill=teal, font=load_archive_font("mono_medium", 16))

    canvas.alpha_composite(mat, (mx0, my0))
    d = ImageDraw.Draw(canvas, "RGBA")

    # 2. Left Third: Episode Dossier Closing + Restrained `ARCHIVED` Stamp (x=88..744, y=104..976)
    dx0, dy0, dx1, dy1 = 88, 104, 744, 976
    d.rounded_rectangle([dx0 + 8, dy0 + 10, dx1 + 10, dy1 + 12], radius=8, fill=(10, 12, 14, 135))
    d.rounded_rectangle([dx1 - 210, dy0 - 32, dx1 - 18, dy0 + 16], radius=7, fill=ochre_folder, outline=ink, width=3)
    d.text((dx1 - 190, dy0 - 23), f"ENTRY {config.entry_code}", fill=ink, font=load_archive_font("mono_medium", 18))
    d.rounded_rectangle([dx0, dy0, dx1, dy1], radius=8, fill=ivory, outline=ink, width=4)

    # Brief glimpse of specimen sheet before cover closes (t = 0.0 .. 1.25s)
    u_close = cosine_ease(min(1.0, max(0.0, (local_t - 0.15) / 1.10)))
    if u_close < 0.99:
        card_a, _ = _build_specimen_cards(config.artifact_id)
        canvas.alpha_composite(card_a, (dx0 + 145, dy0 + 250))
        d = ImageDraw.Draw(canvas, "RGBA")

    cov_w = int(round((dx1 - dx0) * (0.18 + 0.82 * u_close)))
    dossier_cov = Image.new("RGBA", (cov_w, dy1 - dy0), (*ochre_folder, 255))
    dossier_cov = apply_paper_stock_grain(dossier_cov, strength=12.0, seed=7325, laid_lines=True)
    dc = ImageDraw.Draw(dossier_cov, "RGBA")
    dc.rounded_rectangle([0, 0, cov_w - 1, dy1 - dy0 - 1], radius=8, outline=ink, width=4)

    if u_close > 0.72:
        t_alpha = int(round(255 * cosine_ease((u_close - 0.72) / 0.28)))
        dc.rectangle([28, 34, cov_w - 28, dy1 - dy0 - 34], outline=(*ink, t_alpha), width=2)
        dc.text((52, 68), "HUMANS, APPARENTLY", fill=(*ink, t_alpha), font=load_archive_font("sans_bold", 34))
        dc.line([(52, 118), (cov_w - 52, 118)], fill=(*ink, t_alpha), width=3)
        dc.text((52, 136), f"ARCHIVE ENTRY {config.entry_code}", fill=(*teal, t_alpha), font=load_archive_font("mono_medium", 23))
        subj_up = config.historical_subject.upper()
        f_subj = load_archive_font("sans_bold", 40)
        for cand_pt in (40, 36, 32, 28):
            f_try = load_archive_font("sans_bold", cand_pt)
            if dc.textbbox((0, 0), subj_up, font=f_try)[2] <= max(200, cov_w - 104):
                f_subj = f_try
                break
        dc.text((52, 174), subj_up, fill=(*ink, t_alpha), font=f_subj)
        if config.episode_title:
            dc.text((52, 232), config.episode_title, fill=(*ink, int(t_alpha * 0.85)), font=load_archive_font("sans_medium", 17))
        _draw_wax_seal(dc, cov_w // 2, 430, 54, config.entry_code)
        dc.text((52, dy1 - dy0 - 82), "HUMANITY REMAINS UNDER OBSERVATION", fill=(*teal, t_alpha), font=load_archive_font("mono_medium", 16))

    canvas.alpha_composite(dossier_cov, (dx0, dy0))
    d = ImageDraw.Draw(canvas, "RGBA")
    d.rectangle([dx0, dy0, dx0 + 22, dy1], fill=spine_col, outline=ink, width=3)

    # Restrained Terracotta `ARCHIVED` Stamp Appearing at t = 2.40s
    if local_t >= 2.35:
        u_st = cosine_ease(min(1.0, (local_t - 2.35) / 0.22))
        st_im = Image.new("RGBA", (340, 108), (0, 0, 0, 0))
        dst = ImageDraw.Draw(st_im, "RGBA")
        a_st = int(round(228 * u_st))
        dst.rounded_rectangle([4, 4, 335, 103], radius=6, outline=(*terra, a_st), width=5)
        dst.rounded_rectangle([13, 13, 326, 94], radius=4, outline=(*terra, a_st), width=2)
        f_st = load_archive_font("mono_medium", 40)
        bb = dst.textbbox((0, 0), "ARCHIVED", font=f_st)
        dst.text((170 - (bb[2] - bb[0]) // 2, 50 - (bb[3] - bb[1]) // 2 - 4), "ARCHIVED", fill=(*terra, a_st), font=f_st)
        st_rot = st_im.rotate(4.2, resample=Image.Resampling.BICUBIC, expand=True)
        canvas.alpha_composite(st_rot, (dx0 + 148, dy0 + 555))

    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")


def build_intro_foley_cues(start_sec: float, duration_sec: float) -> List[Tuple[float, str, Dict[str, Any]]]:
    """Subtle archival sound effects timed to `render_archive_intro_frame`."""
    return [
        (round(start_sec + duration_sec * 0.04, 2), "folder_open", {"dur": 0.54, "seed": 731, "gain": 0.92}),
        (round(start_sec + duration_sec * 0.22, 2), "page_slide", {"dur": 0.36, "seed": 732, "gain": 0.85}),
        (round(start_sec + duration_sec * 0.34, 2), "page_slide", {"dur": 0.34, "seed": 735, "gain": 0.80}),
    ]


def build_outro_foley_cues(start_sec: float) -> List[Tuple[float, str, Dict[str, Any]]]:
    """Subtle archival sound effects timed to `render_archive_outro_frame`."""
    return [
        (round(start_sec + 0.95, 2), "folder_close", {"dur": 0.46, "seed": 733, "gain": 0.92}),
        (round(start_sec + 2.38, 2), "archive_stamp", {"seed": 734, "gain": 0.90}),
    ]


def save_shared_branding_manifest(
    intro_wav_rel: str,
    outro_wav_rel: str,
    sfx_files: List[str],
) -> Path:
    SHARED_BRANDING_DIR.mkdir(parents=True, exist_ok=True)
    man_p = SHARED_BRANDING_DIR / "manifest.json"
    man = {
        "channel": "Humans, Apparently",
        "version": "v7_3_permanent_channel_branding",
        "narrator_reference": "E6 (UBLHUGM5TXUP5zyPBpdS · stability=0.38, style=0.24, similarity_boost=0.85, speed=1.0)",
        "reusable_code_module": "src/paper_archive/branding.py",
        "configurable_fields": [
            "entry_number",
            "entry_code",
            "entry_spoken_word",
            "episode_title",
            "historical_subject",
            "artifact_id",
            "end_screen_layout",
        ],
        "cached_permanent_narration": {
            "recurring_intro_text": "Welcome to Humans, Apparently. An archive of human history, ingenuity, and questionable decisions.",
            "recurring_intro_wav": intro_wav_rel,
            "recurring_outro_text": "End of archive entry. Humanity remains under observation.",
            "recurring_outro_wav": outro_wav_rel,
            "future_episode_credit_cost_for_recurring_lines": 0,
        },
        "cached_archival_sfx": sfx_files,
    }
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    return man_p
