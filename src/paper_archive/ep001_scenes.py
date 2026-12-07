"""V7 — Episode 001 Complete Documentary Renderer (The Paper Archive, 10 Segments / 24 Varied Shots @ 1080p24)."""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from .characters import (
    POSE_LIBRARY,
    CharacterPose,
    lerp_pose,
    render_character_sprite,
    render_cutout_chicken,
    render_cutout_goat,
)
from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .scenes import (
    FPS,
    OUT_H,
    OUT_W,
    PLATE_H,
    PLATE_W,
    _crop_parallax_layer,
    _style_frame_chrome,
    _stylize_env_layer,
    _world_to_screen,
    build_shot2_layers,
    cosine_ease,
)
from .scenes_v61 import (
    _draw_mobile_callout,
    build_v61_reception_layers,
    build_v61_threshold_layers,
)
from .textures import apply_paper_stock_grain, svg_to_rgba

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


@lru_cache(maxsize=1)
def load_ep001_timeline() -> Dict[str, Any]:
    v7_preserved = PROJECT_ROOT / "review_portal" / "timeline_v7.json"
    tl_path = v7_preserved if v7_preserved.exists() else (PROJECT_ROOT / "episodes" / "ep001_derinkuyu" / "exports" / "timeline.json")
    return json.loads(tl_path.read_text(encoding="utf-8"))


def _shot_for_frame(frame_idx: int) -> Dict[str, Any]:
    shots = load_ep001_timeline()["shots"]
    for sh in shots:
        if sh["start_frame"] <= frame_idx < sh["end_frame"]:
            return sh
    return shots[-1]


def _draw_top_banner(
    draw: ImageDraw.ImageDraw,
    title: str,
    subtitle: str,
    width_px: int = 920,
    x0: int = 48,
    y0: int = 36,
    accent_hex: str = PALETTE["teal_deep"],
) -> None:
    """High-contrast mobile-legible museum plate header (>=26px bold title, >=20px subtitle)."""
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    acc = hex_to_rgb(accent_hex)
    bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 246)
    draw.rounded_rectangle([x0 + 4, y0 + 5, x0 + width_px + 4, y0 + 92 + 5], radius=6, fill=(18, 21, 24, 105))
    draw.rounded_rectangle([x0, y0, x0 + width_px, y0 + 92], radius=6, fill=bg, outline=ink, width=3)
    draw.text((x0 + 20, y0 + 11), title, fill=ink, font=load_archive_font("sans_bold", 26))
    draw.text((x0 + 20, y0 + 50), subtitle, fill=acc, font=load_archive_font("sans_medium", 20))


def _draw_disclaimer_badge(
    draw: ImageDraw.ImageDraw,
    text: str,
    x0: int = 48,
    y0: int = 996,
    bg_hex: str = PALETTE["parchment_ivory"],
) -> None:
    """Subtle high-contrast historical qualification badge at bottom-left for comedic/folklore reconstructions."""
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])
    font = load_archive_font("mono_medium", 18)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    w = tw + 34
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + 44], radius=5, fill=(*hex_to_rgb(bg_hex), 240), outline=ink, width=2)
    draw.text((x0 + 17, y0 + 11), text, fill=terra, font=font)


def _place_grounded_character(
    canvas: Image.Image,
    pose: CharacterPose,
    wx: float,
    ground_wy: float,
    cam_x: float,
    cam_y: float,
    parallax: float = 0.90,
    zoom: float = 1.0,
    world_height_px: int = 460,
) -> Tuple[int, int]:
    """Composite character with boot soles locked deterministically onto `ground_wy`."""
    sx, sy, z = _world_to_screen(wx, ground_wy, cam_x, cam_y, parallax=parallax, zoom=zoom)
    spr_ref_h = 520 if world_height_px >= 400 else 380
    spr = render_character_sprite(pose, style_mode="cutout", height_px=spr_ref_h)
    ch_h = max(48, int(round(world_height_px * z)))
    ch_w = max(36, int(round(spr.width * (ch_h / float(spr_ref_h)))))
    resized = spr.resize((ch_w, ch_h), Image.Resampling.BILINEAR)
    # Boot soles sit at 0.905 of sprite height; horizontal pelvis center sits at 0.47 (facing +1) or 0.53 (facing -1)
    anchor_x = int(ch_w * (0.47 if pose.facing >= 0 else 0.53))
    anchor_y = int(ch_h * 0.905)
    canvas.alpha_composite(resized, (sx - anchor_x, sy - anchor_y))
    return sx, sy


def _calm_cam_curve(u_shot: float, hold_in: float = 0.16, hold_out: float = 0.18) -> float:
    """Stationary orientation hold -> cosine ease -> stationary reading/punchline hold."""
    if u_shot <= hold_in:
        return 0.0
    if u_shot >= 1.0 - hold_out:
        return 1.0
    return cosine_ease((u_shot - hold_in) / max(0.05, 1.0 - hold_in - hold_out))


# ===========================================================================
# SEGMENT 01 ASSETS — Surface Cappadocia, Descent & 85m / 25-Story Cutaway
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg01_descent_plate() -> Image.Image:
    """Tall 2400x2200 vertical Paper Archive plate: sunlit Cappadocian village above multi-tier glowing city."""
    ink = PALETTE["charcoal_ink"]
    w, h = 2400, 2200
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
      {svg_shared_defs("cutout")}
      <!-- Warm sunlit Cappadocian sky (y=0..680) -->
      <rect x="0" y="0" width="{w}" height="700" fill="{PALETTE['parchment_ivory']}"/>
      <circle cx="1820" cy="210" r="95" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.5" opacity="0.88"/>
      <!-- Distant Erciyes volcanic silhouette & ochre ridges -->
      <polygon points="0,620 420,390 790,540 1280,340 1760,520 2400,410 2400,700 0,700"
               fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Iconic Cappadocian fairy chimneys (peribacaları) -->
      <path d="M 340 650 L 368 410 L 408 410 L 438 650 Z" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <polygon points="348,415 388,368 428,415" fill="{PALETTE['terracotta_soft']}" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 1910 655 L 1940 435 L 1982 435 L 2016 655 Z" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <polygon points="1922,440 1961,392 2000,440" fill="{PALETTE['terracotta_soft']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- Surface Anatolian stone houses with sunlit bedroom windows (y=460..690) -->
      <rect x="760" y="495" width="320" height="190" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <polygon points="742,495 920,425 1098,495" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="820" y="545" width="64" height="72" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.6"/>
      <line x1="852" y1="545" x2="852" y2="617" stroke="{ink}" stroke-width="2.2"/>
      <rect x="945" y="575" width="62" height="110" rx="28" fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="2.8"/>

      <rect x="1140" y="520" width="390" height="165" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="1128" y="504" width="414" height="20" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6"/>
      <rect x="1210" y="562" width="58" height="64" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>
      <rect x="1395" y="562" width="58" height="64" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Anatolian Cypress silhouettes -->
      <path d="M 665 680 C 645 585, 655 495, 675 445 C 695 495, 705 585, 685 680 Z" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 1625 680 C 1608 595, 1616 515, 1634 470 C 1652 515, 1660 595, 1643 680 Z" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Surface Ground Horizon & Bedrock Transition Band (y=680..760) -->
      <rect x="0" y="680" width="{w}" height="65" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="3.5"/>
      <rect x="0" y="745" width="{w}" height="1455" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="745" width="{w}" height="1455" fill="url(#tuff_strata)" opacity="0.48"/>

      <!-- Stratified Volcanic Tuff Geological Bands -->
      <path d="M 0 980 Q 600 955, 1200 985 T 2400 970" fill="none" stroke="{PALETTE['parchment_dark']}" stroke-width="2.2" opacity="0.4"/>
      <path d="M 0 1320 Q 700 1350, 1300 1315 T 2400 1335" fill="none" stroke="{PALETTE['parchment_dark']}" stroke-width="2.2" opacity="0.4"/>
      <path d="M 0 1690 Q 650 1665, 1350 1700 T 2400 1680" fill="none" stroke="{PALETTE['parchment_dark']}" stroke-width="2.2" opacity="0.4"/>

      <!-- Vertical 55m Central Ventilation & Well Spine -->
      <rect x="1156" y="680" width="68" height="1380" fill="{PALETTE['teal_abyss']}" stroke="{ink}" stroke-width="3.0"/>
      <line x1="1190" y1="700" x2="1190" y2="2040" stroke="{PALETTE['teal_verdigris']}" stroke-width="2.4" stroke-dasharray="14 12"/>

      <!-- Subterranean Carved Chambers (4 Illuminated Tiers Revealed During Descent!) -->
      <!-- Tier 1 (y=830..1010): Stables & Entry Passage -->
      <path d="M 520 1010 V 880 C 520 825, 980 825, 980 880 V 1010 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="750" cy="920" r="130" fill="url(#lamp_glow)"/>
      <path d="M 1340 1010 V 885 C 1340 830, 1840 830, 1840 885 V 1010 Z" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="1590" cy="925" r="130" fill="url(#lamp_glow)"/>
      <!-- Connecting rock-cut stairways -->
      <polygon points="940,1010 995,1010 1130,1195 1075,1195" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.6"/>
      <polygon points="1410,1010 1465,1010 1310,1205 1255,1205" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- Tier 2 (y=1150..1360): Storage Vaults, Rolling Stone Door & Living Quarters -->
      <path d="M 440 1360 V 1210 C 440 1145, 1080 1145, 1080 1210 V 1360 Z" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="760" cy="1265" r="160" fill="url(#lamp_glow)"/>
      <!-- Amphorae row -->
      <ellipse cx="540" cy="1325" rx="22" ry="34" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="595" cy="1325" rx="22" ry="34" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="650" cy="1325" rx="22" ry="34" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Rolling stone disc at chamber entrance -->
      <circle cx="1035" cy="1295" r="62" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="1035" cy="1295" r="12" fill="{ink}"/>

      <path d="M 1270 1360 V 1215 C 1270 1150, 1920 1150, 1920 1215 V 1360 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="1595" cy="1265" r="165" fill="url(#lamp_glow)"/>
      <polygon points="820,1360 875,1360 1030,1565 975,1565" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.6"/>
      <polygon points="1560,1360 1615,1360 1445,1565 1390,1565" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- Tier 3 (y=1510..1730): Refectory & Winery -->
      <path d="M 560 1730 V 1580 C 560 1515, 1110 1515, 1110 1580 V 1730 Z" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="835" cy="1635" r="150" fill="url(#lamp_glow)"/>
      <path d="M 1260 1730 V 1580 C 1260 1515, 1810 1515, 1810 1580 V 1730 Z" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="1535" cy="1635" r="150" fill="url(#lamp_glow)"/>

      <!-- Tier 4 (y=1830..2050): Deep Cruciform Vaults & Cistern Base -->
      <path d="M 680 2040 V 1895 C 680 1830, 1090 1830, 1090 1895 V 2040 Z" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.2"/>
      <path d="M 1280 2040 V 1895 C 1280 1830, 1710 1830, 1710 1895 V 2040 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="1495" cy="1945" r="140" fill="url(#lamp_glow)"/>
      <ellipse cx="1190" cy="2055" rx="95" ry="28" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="3.0"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, w, h), "cutout", seed=101, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg01_scale_and_window_plate() -> Image.Image:
    """1920x1080 museum comparison plate: 25-Story Building vs ~85m Derinkuyu + Lower-Floor Shutter Inset."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['parchment_light']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#hatch_light)" opacity="0.26"/>

      <!-- Left Panel: Vertical Scale Comparison (x=70..1080, y=155..1015) -->
      <rect x="64" y="155" width="1010" height="865" rx="8" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- Ground Datum Line at y=245 -->
      <line x1="95" y1="245" x2="1040" y2="245" stroke="{PALETTE['terracotta_deep']}" stroke-width="3.5" stroke-dasharray="10 6"/>

      <!-- Left Column: Illustrative 25-Story Modern Building Inverted Below Datum for Direct Height Match (y=245..955 = 710px = ~85m) -->
      <rect x="195" y="245" width="230" height="710" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- 25 window stories (28px per story) -->
      {"".join(f'<line x1="195" y1="{245 + s * 28}" x2="425" y2="{245 + s * 28}" stroke="{ink}" stroke-width="1.3" opacity="0.55"/>' for s in range(1, 25))}
      {"".join(f'<rect x="{215 + c * 48}" y="{252 + s * 28}" width="30" height="14" fill="{PALETTE["teal_mid"]}" opacity="0.65"/>' for s in range(25) for c in range(4))}

      <!-- Center Depth Scale Ruler -->
      <line x1="515" y1="245" x2="515" y2="955" stroke="{ink}" stroke-width="3.0"/>
      {"".join(f'<line x1="503" y1="{245 + int(m * 710 / 85)}" x2="527" y2="{245 + int(m * 710 / 85)}" stroke="{ink}" stroke-width="2.6"/>' for m in [0, 20, 40, 50, 70, 85])}

      <!-- Right Column: Derinkuyu Stratified Rock Column (Excavated Floors 0..~50m + Deep Well Shaft to ~85m!) -->
      <rect x="605" y="245" width="415" height="710" fill="{PALETTE['charcoal_deep']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="605" y="245" width="415" height="710" fill="url(#tuff_strata)" opacity="0.45"/>
      <!-- Excavated 8 Visitor Levels occupy 0..~50m (y=245..662) -->
      {"".join(f'<rect x="{645 + (lv % 2) * 35}" y="{268 + lv * 48}" width="265" height="32" rx="8" fill="{PALETTE["parchment_warm"]}" stroke="{ink}" stroke-width="2.2"/>' for lv in range(8))}
      <!-- Deep 7th-Floor Well & Shaft extending all the way to ~85m (y=245..955) -->
      <rect x="935" y="245" width="38" height="710" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="2.5"/>
      <ellipse cx="954" cy="952" rx="44" ry="14" fill="{PALETTE['teal_verdigris']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- ~50m vs ~85m bracket divider -->
      <line x1="605" y1="662" x2="1020" y2="662" stroke="{PALETTE['ochre_glow']}" stroke-width="2.6" stroke-dasharray="8 6"/>

      <!-- Right Panel: Lower-Floor Window View Joke Inset (x=1115..1860, y=155..1015) -->
      <rect x="1115" y="155" width="745" height="865" rx="8" fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="3.5"/>
      <rect x="1115" y="155" width="745" height="865" rx="8" fill="url(#tuff_strata)" opacity="0.55"/>
      <!-- Cozy underground room interior -->
      <rect x="1155" y="235" width="665" height="680" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="1155" y="835" width="665" height="80" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.8"/>
      <!-- Carved window frame looking directly at solid dark volcanic rock! -->
      <rect x="1365" y="340" width="250" height="270" fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.0"/>
      <rect x="1375" y="350" width="230" height="250" fill="url(#tuff_strata)" opacity="0.85"/>
      <!-- Tiny geological pebble fissures in the solid rock 'view' -->
      <path d="M 1405 420 L 1485 435 M 1450 510 L 1565 495 M 1415 560 L 1510 572" stroke="{PALETTE['parchment_dark']}" stroke-width="2.6" opacity="0.55"/>
      <!-- Window sill flower pot with optimistic tiny sprout -->
      <polygon points="1470,610 1510,610 1503,582 1477,582" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.2"/>
      <path d="M 1490 582 Q 1498 564, 1508 572" fill="none" stroke="{PALETTE['teal_mid']}" stroke-width="2.8"/>
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=103, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    ink_rgb = hex_to_rgb(ink)
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    f_b22 = load_archive_font("sans_bold", 22)
    f_m18 = load_archive_font("mono_medium", 18)
    d.text((145, 178), "25-STORY BUILDING", fill=ink_rgb, font=f_b22)
    d.text((145, 208), "(~85 m Illustrative Scale)", fill=teal_rgb, font=f_m18)
    d.text((625, 178), "DERINKUYU PROFILE", fill=ink_rgb, font=f_b22)
    d.text((625, 208), " Chambers ~50 m | Well ~85 m", fill=terra_rgb, font=f_m18)
    for m in [0, 20, 40, 50, 70, 85]:
        yy = (218 if m == 0 else 234 + int(m * 710 / 85))
        d.text((442, yy), "0m" if m == 0 else f"-{m}m", fill=ink_rgb, font=f_m18)
    d.rounded_rectangle([622, 676, 918, 756], radius=5, fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=2)
    d.text((636, 686), "DEEP WELL SHAFT ONLY", fill=terra_rgb, font=f_m18)
    d.text((636, 714), "Extends to ~85 m (S02/S05)", fill=ink_rgb, font=f_m18)

    d.rounded_rectangle([1185, 175, 1795, 224], radius=5, fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=2)
    d.text((1205, 187), "LOWER-LEVEL SCENIC OUTLOOK [ILLUSTRATIVE]", fill=terra_rgb, font=f_m18)
    return plate


# ===========================================================================
# SEGMENT 02 ASSETS — Volcanic Tuff Excavation & Missing Records Timeline
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg02_excavation_layers() -> Dict[str, Image.Image]:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Carved Volcanic Tuff Gallery with Unfinished Rock Face on Right (x=1480..1950) -->
      <path d="M 280 995 V 510 C 280 350, 1560 350, 1620 560 L 1545 680 L 1585 810 L 1510 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.8"/>
      <path d="M 280 995 V 510 C 280 350, 1560 350, 1620 560 L 1545 680 L 1585 810 L 1510 995 Z"
            fill="url(#tuff_strata)" opacity="0.45"/>
      <!-- Diagonal hand-chisel tool marks along freshly carved rock face -->
      {"".join(f'<line x1="{1440 + (i % 3) * 28}" y1="{520 + i * 32}" x2="{1478 + (i % 3) * 28}" y2="{542 + i * 32}" stroke="{ink}" stroke-width="2.4" opacity="0.65"/>' for i in range(13))}
      <!-- Hanging bronze oil lamp -->
      <circle cx="980" cy="520" r="240" fill="url(#lamp_glow)"/>
      <line x1="980" y1="385" x2="980" y2="495" stroke="{ink}" stroke-width="3.0"/>
      <path d="M 956 495 C 960 515, 998 515, 1008 498 L 1018 492 L 998 492 Z" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Woven rubble baskets & carved tuff blocks -->
      <polygon points="1160,995 1275,995 1295,922 1140,922" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.8"/>
      <ellipse cx="1217" cy="920" rx="74" ry="18" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.4"/>
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return {"main": _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=201, cast_shadow=False)}


@lru_cache(maxsize=2)
def _build_seg02_timeline_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['parchment_base']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#hatch_light)" opacity="0.30"/>

      <!-- Left: Chronological Attribution Uncertainty Board -->
      <rect x="58" y="160" width="1140" height="845" rx="8" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.2"/>

      <!-- Band 1: Hittite / Phrygian Hypotheses (Dashed / Uncertain) -->
      <rect x="104" y="230" width="1048" height="215" rx="6" fill="{PALETTE['parchment_light']}" stroke="{PALETTE['terracotta_deep']}" stroke-width="3.0" stroke-dasharray="14 8"/>
      <!-- Band 2: Hellenistic / Roman Transitional Layers -->
      <rect x="104" y="475" width="1048" height="175" rx="6" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.6" stroke-dasharray="10 8"/>
      <!-- Band 3: Early Christian & Byzantine Period (Solid Documented Use) -->
      <rect x="104" y="680" width="1048" height="235" rx="6" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.4"/>

      <!-- Right: Mason's Empty 'Construction Records' Archive Pedestal & Rubble Basket -->
      <rect x="1238" y="160" width="624" height="845" rx="8" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="1238" y="885" width="624" height="120" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.8"/>
      <!-- Rubble wastebasket labeled 'UNFILED RECORDS' -->
      <polygon points="1645,885 1785,885 1805,785 1625,785" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="3.0"/>
      <line x1="1635" y1="820" x2="1795" y2="820" stroke="{ink}" stroke-width="2.0"/>
      <line x1="1640" y1="852" x2="1790" y2="852" stroke="{ink}" stroke-width="2.0"/>
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=202, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    ink_rgb = hex_to_rgb(ink)
    ivory_rgb = hex_to_rgb(PALETTE["parchment_ivory"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    f_h = load_archive_font("sans_bold", 25)
    f_b = load_archive_font("sans_medium", 21)
    f_m = load_archive_font("mono_medium", 19)

    d.text((132, 252), "1. BRONZE / IRON AGE HYPOTHESES (HITTITE · PHRYGIAN)", fill=terra_rgb, font=f_h)
    d.text((132, 294), "Status: UNPROVEN / CIRCUMSTANTIAL — Soft tuff carries no radiometric carve-date;", fill=ink_rgb, font=f_b)
    d.text((132, 326), "popular accounts cite linguistic & regional parallels without direct inscriptions (S07/S10).", fill=ink_rgb, font=f_b)
    d.text((132, 376), "[EVIDENCE LEVEL: POPULAR ATTRIBUTION · ORIGIN UNCERTAIN]", fill=terra_rgb, font=f_m)

    d.text((132, 498), "2. GRADUAL MULTI-GENERATIONAL EXPANSION", fill=ink_rgb, font=f_h)
    d.text((132, 540), "Status: PROBABLE — Earlier shallow rock-cut cellars progressively deepened & linked.", fill=ink_rgb, font=f_b)

    d.text((132, 704), "3. CHRISTIAN & BYZANTINE ERA (c. 5th–10th CENTURIES CE)", fill=hex_to_rgb(PALETTE["ochre_glow"]), font=f_h)
    d.text((132, 748), "Status: ARCHAEOLOGICALLY & ARCHITECTURALLY ATTESTED — Cruciform church,", fill=ivory_rgb, font=f_b)
    d.text((132, 780), "defensive stone doors, and refuge network expanded during frontier raids (S02/S05/S10).", fill=ivory_rgb, font=f_b)
    d.text((132, 835), "[EVIDENCE LEVEL: DOCUMENTED HISTORICAL PHASE]", fill=hex_to_rgb(PALETTE["teal_mist"]), font=f_m)

    d.text((1300, 192), "CONSTRUCTION LOGBOOK:", fill=ink_rgb, font=f_h)
    d.text((1300, 228), "0 SURVIVING PERMITS", fill=terra_rgb, font=f_m)
    return plate


# ===========================================================================
# SEGMENT 03 ASSETS — Retreat Down Concealed Stairs & Biological Needs Cutaway
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg03_retreat_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <!-- Dusk amber-terracotta horizon on upper left, underground staircase slicing diagonally down-right -->
      <rect width="{PLATE_W}" height="560" fill="{PALETTE['ochre_warm']}"/>
      <polygon points="0,560 540,420 1180,510 2400,460 2400,560" fill="{PALETTE['terracotta_soft']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Distant dust plume on horizon ('Other Humans') -->
      <circle cx="420" cy="435" r="38" fill="{PALETTE['parchment_warm']}" opacity="0.78"/>
      <circle cx="465" cy="425" r="48" fill="{PALETTE['parchment_light']}" opacity="0.75"/>
      <circle cx="515" cy="440" r="34" fill="{PALETTE['parchment_warm']}" opacity="0.72"/>

      <!-- Surface Courtyard Wall & Concealed Entry Hatch -->
      <rect x="680" y="370" width="520" height="190" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="890" y="425" width="135" height="135" rx="60" fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="3.4"/>

      <!-- Subterranean Bedrock & Diagonal Carved Staircase Tunnel -->
      <rect x="0" y="560" width="{PLATE_W}" height="790" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="560" width="{PLATE_W}" height="790" fill="url(#tuff_strata)" opacity="0.50"/>
      <polygon points="880,560 1160,560 1980,1080 1980,1190 1440,1190 880,740"
               fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.6"/>
      <!-- Carved stone steps -->
      {"".join(f'<polygon points="{920 + s * 64},{595 + s * 39} {1010 + s * 64},{595 + s * 39} {1010 + s * 64},{636 + s * 39} {920 + s * 64},{636 + s * 39}" fill="{PALETTE["parchment_dark"]}" stroke="{ink}" stroke-width="2.2"/>' for s in range(11))}
      <circle cx="1560" cy="950" r="220" fill="url(#lamp_glow)"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=301, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg03_needs_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#tuff_strata)" opacity="0.48"/>

      <!-- Central Vertical O2 Ventilation Duct Connecting Surface to Chambers -->
      <rect x="912" y="135" width="96" height="870" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.6"/>

      <!-- 4 Subterranean Requirement Chambers -->
      <!-- 1. Top-Left: Provisions & Grain -->
      <rect x="110" y="210" width="740" height="335" rx="18" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.4"/>
      <ellipse cx="260" cy="485" rx="34" ry="52" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="340" cy="485" rx="34" ry="52" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="445" cy="505" rx="54" ry="34" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- 2. Top-Right: Fresh Water Cistern -->
      <rect x="1070" y="210" width="740" height="335" rx="18" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.4"/>
      <rect x="1480" y="395" width="240" height="115" rx="8" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="1465" y="380" width="270" height="22" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- 3. Bottom-Left: Sleeping Alcoves & Stone Door Protection -->
      <rect x="110" y="615" width="740" height="365" rx="18" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.4"/>
      <rect x="180" y="865" width="260" height="45" rx="6" fill="{PALETTE['terracotta_soft']}" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="775" cy="845" r="78" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="775" cy="845" r="14" fill="{ink}"/>

      <!-- 4. Bottom-Right: Oxygen-Dependent Occupant Looking Up at Air Grille! -->
      <rect x="1070" y="615" width="740" height="365" rx="18" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- Side air grille duct entering from central shaft -->
      <rect x="1008" y="680" width="88" height="58" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="2.8"/>
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=302, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    ink_rgb = hex_to_rgb(ink)
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    f_h = load_archive_font("sans_bold", 24)
    f_s = load_archive_font("sans_medium", 20)
    d.text((142, 232), "I. FOOD & GRAIN STORAGE", fill=ink_rgb, font=f_h)
    d.text((142, 266), "Dry tuff chambers preserve grain & oil", fill=teal_rgb, font=f_s)
    d.text((1102, 232), "II. PROTECTED WATER SUPPLY", fill=ink_rgb, font=f_h)
    d.text((1102, 266), "Subterranean wells & rock cisterns", fill=teal_rgb, font=f_s)
    d.text((142, 638), "III. SHELTER & STONE DOORS", fill=ink_rgb, font=f_h)
    d.text((142, 672), "Carved sleeping niches & sealable halls", fill=teal_rgb, font=f_s)
    d.text((1102, 638), "IV. CONTINUOUS O2 VENTILATION", fill=terra_rgb, font=f_h)
    d.text((1102, 672), "Unresolved human biological dependency", fill=ink_rgb, font=f_s)
    return plate


# ===========================================================================
# SEGMENT 04 ASSETS — ~55m Ventilation/Water Shaft & Anti-Poisoning Wells
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg04_shaft_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    w, h = 1920, 1960
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
      {svg_shared_defs("cutout")}
      <rect width="{w}" height="240" fill="{PALETTE['parchment_ivory']}"/>
      <rect x="0" y="240" width="{w}" height="1720" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="240" width="{w}" height="1720" fill="url(#tuff_strata)" opacity="0.50"/>

      <!-- Surface Wellhead Curb -->
      <rect x="835" y="185" width="250" height="58" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>

      <!-- ~55m Central Vertical Ventilation + Water Well Shaft (x=885..1035, y=240..1780) -->
      <rect x="885" y="240" width="150" height="1540" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="4.0"/>
      <!-- Lateral air branches feeding side chambers at 5 levels -->
      {"".join(f'''
        <rect x="340" y="{390 + lv * 265}" width="545" height="135" rx="12" fill="{PALETTE["parchment_warm"]}" stroke="{ink}" stroke-width="3.0"/>
        <rect x="1035" y="{420 + lv * 265}" width="545" height="135" rx="12" fill="{PALETTE["parchment_light"]}" stroke="{ink}" stroke-width="3.0"/>
      ''' for lv in range(5))}
      <!-- Bottom Deep Aquifer Pool at ~55m -->
      <ellipse cx="960" cy="1785" rx="220" ry="48" fill="{PALETTE['teal_verdigris']}" stroke="{ink}" stroke-width="3.6"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, w, h), "cutout", seed=401, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg04_isolated_wells_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <!-- Sky & Surface Ground (y=0..440) -->
      <rect width="{OUT_W}" height="440" fill="{PALETTE['parchment_light']}"/>
      <rect x="0" y="425" width="{OUT_W}" height="32" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- Solid Impermeable Volcanic Rock Cap Sealing Lower Wells From Surface! -->
      <rect x="0" y="457" width="{OUT_W}" height="623" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="457" width="{OUT_W}" height="623" fill="url(#tuff_strata)" opacity="0.52"/>

      <!-- Left Side: Surface-Connected Well (Vulnerable to Surface Interference) -->
      <rect x="310" y="385" width="120" height="42" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="335" y="425" width="70" height="535" fill="{PALETTE['teal_abyss']}" stroke="{ink}" stroke-width="3.0"/>
      <line x1="320" y1="370" x2="420" y2="445" stroke="{PALETTE['terracotta_base']}" stroke-width="5.0"/>
      <line x1="420" y1="370" x2="320" y2="445" stroke="{PALETTE['terracotta_base']}" stroke-width="5.0"/>

      <!-- Right Side: Solid Unbroken Surface Bedrock Above Sealed Internal Subterranean Well! -->
      <path d="M 1020 865 V 635 C 1020 555, 1690 555, 1690 635 V 865 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.6"/>
      <circle cx="1355" cy="720" r="190" fill="url(#lamp_glow)"/>
      <!-- Internal Wellhead Inside Chamber (Zero Surface Opening!) -->
      <rect x="1295" y="795" width="130" height="70" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="1325" y="865" width="70" height="165" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="3.0"/>
      <ellipse cx="1360" cy="1032" rx="145" ry="26" fill="{PALETTE['teal_verdigris']}" stroke="{ink}" stroke-width="2.8"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=402, cast_shadow=False)


# ===========================================================================
# SEGMENT 06 ASSETS — Stables, Cruciform Church & Subterranean Winery
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg06_church_cutaway() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#tuff_strata)" opacity="0.50"/>

      <!-- Upper Level (y=165..495): Livestock Stables & Provision Jars Near Surface -->
      <path d="M 110 495 V 250 C 110 175, 1280 175, 1280 250 V 495 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- Carved stone manger & tethering rings -->
      <rect x="210" y="415" width="250" height="80" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.8"/>
      <circle cx="265" cy="365" r="10" fill="none" stroke="{ink}" stroke-width="3.0"/>
      <!-- Grain & oil storage jars -->
      <ellipse cx="920" cy="435" rx="34" ry="56" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="998" cy="435" rx="34" ry="56" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="1076" cy="435" rx="34" ry="56" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- Lower Level (y=575..995): Deep Cruciform (Cross-Planned) Rock-Cut Church (S02/S05) -->
      <path d="M 110 995 V 685 C 110 580, 520 580, 520 685 V 995 Z
               M 520 995 V 635 C 520 545, 920 545, 920 635 V 995 Z
               M 920 995 V 685 C 920 580, 1280 580, 1280 685 V 995 Z"
            fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.6"/>
      <circle cx="720" cy="760" r="230" fill="url(#lamp_glow)"/>
      <!-- Carved Apse Niche & Byzantine Cross Relief -->
      <path d="M 650 995 V 735 C 650 665, 790 665, 790 735 V 995 Z"
            fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <path d="M 720 710 V 790 M 686 744 H 754" stroke="{PALETTE['terracotta_deep']}" stroke-width="6.0" stroke-linecap="round"/>

      <!-- Right Panel: Museum Architectural Floor-Plan Diagram of the Cross-Shaped Church -->
      <rect x="1355" y="180" width="505" height="815" rx="8" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- Greek / Latin Cross Floor Plan -->
      <polygon points="1545,350 1675,350 1675,500 1805,500 1805,625 1675,625 1675,855 1545,855 1545,625 1415,625 1415,500 1545,500"
               fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="4.0"/>
      <path d="M 1565 350 C 1565 295, 1655 295, 1655 350" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="3.2"/>
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=601, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    ink_rgb = hex_to_rgb(ink)
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    f_h = load_archive_font("sans_bold", 23)
    f_m = load_archive_font("mono_medium", 18)
    d.text((1390, 206), "FLOOR PLAN · LEVEL VII", fill=ink_rgb, font=f_h)
    d.text((1390, 240), "Cruciform Church (S02/S05)", fill=terra_rgb, font=f_m)
    d.text((1390, 895), "Cross-shaped nave & transepts", fill=ink_rgb, font=f_m)
    d.text((1390, 924), "carved into deep volcanic tuff", fill=teal_rgb, font=f_m)
    return plate


@lru_cache(maxsize=2)
def _build_seg06_winery_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Warm Arched Subterranean Winery Vault (Şırahane) -->
      <path d="M 320 995 V 540 C 320 355, 2080 355, 2080 540 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.8"/>
      <circle cx="1180" cy="610" r="320" fill="url(#lamp_glow)"/>
      <!-- Carved Rock Grape-Pressing Basin & Spout Trickling Into Catching Vat -->
      <rect x="640" y="745" width="380" height="145" rx="6" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.2"/>
      <ellipse cx="760" cy="742" rx="85" ry="24" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Carved stone channel spout -->
      <rect x="1020" y="835" width="58" height="22" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.6"/>
      <!-- Ruby grape must stream -->
      <rect x="1068" y="855" width="12" height="72" rx="4" fill="{PALETTE['terracotta_deep']}"/>
      <!-- Recessed fermentation vat -->
      <rect x="1025" y="915" width="155" height="80" rx="6" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.0"/>
      <ellipse cx="1102" cy="924" rx="66" ry="14" fill="{PALETTE['terracotta_deep']}"/>

      <!-- Row of Sealed Terracotta Wine Amphorae in Wall Niche -->
      {"".join(f'<ellipse cx="{1540 + i * 86}" cy="920" rx="32" ry="68" fill="{PALETTE["terracotta_base"] if i % 2 == 0 else PALETTE["terracotta_deep"]}" stroke="{ink}" stroke-width="2.8"/>' for i in range(4))}
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=602, cast_shadow=False)


# ===========================================================================
# SEGMENT 07 ASSETS — 20,000 vs ~2,000 Capacity Plate & Cramped Neighbors
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg07_capacity_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['parchment_light']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#hatch_light)" opacity="0.28"/>

      <!-- Left Card: 20,000 Popular Claim -->
      <rect x="64" y="162" width="865" height="850" rx="8" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- 20x10 grid = 200 mini human icons (1 icon = 100 people -> 20,000) -->
      {"".join(
          f'<circle cx="{118 + c * 39}" cy="{355 + r * 46}" r="9" fill="{PALETTE["terracotta_base"]}"/>'
          f'<path d="M {107 + c * 39} {386 + r * 46} C {107 + c * 39} {368 + r * 46}, {129 + c * 39} {368 + r * 46}, {129 + c * 39} {386 + r * 46} Z" fill="{PALETTE["terracotta_base"]}"/>'
          for r in range(10) for c in range(20)
      )}

      <!-- Right Card: ~2,000 Room-Count Estimate (Tanasi / S10) -->
      <rect x="991" y="162" width="865" height="850" rx="8" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- Only 1 row of 20 icons (1 icon = 100 people -> ~2,000) + 9 empty dashed rows! -->
      {"".join(
          f'<circle cx="{1045 + c * 39}" cy="355" r="9" fill="{PALETTE["teal_deep"]}"/>'
          f'<path d="M {1034 + c * 39} 386 C {1034 + c * 39} 368, {1056 + c * 39} 368, {1056 + c * 39} 386 Z" fill="{PALETTE["teal_deep"]}"/>'
          for c in range(20)
      )}
      {"".join(
          f'<line x1="1035" y1="{375 + r * 46}" x2="1810" y2="{375 + r * 46}" stroke="{PALETTE["parchment_dark"]}" stroke-width="1.8" stroke-dasharray="6 10"/>'
          for r in range(1, 10)
      )}
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=701, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    ink_rgb = hex_to_rgb(ink)
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    f_big = load_archive_font("sans_bold", 46)
    f_sub = load_archive_font("sans_bold", 23)
    f_body = load_archive_font("sans_medium", 20)
    f_mono = load_archive_font("mono_medium", 18)

    d.text((104, 188), "20,000 PEOPLE", fill=terra_rgb, font=f_big)
    d.text((104, 248), "POPULAR CLAIM (UNVERIFIED)", fill=ink_rgb, font=f_sub)
    d.text((104, 282), "Frequently repeated in guidebooks; Prof. Davide Tanasi notes", fill=ink_rgb, font=f_body)
    d.text((104, 308), "no documented archaeological calculation supports it (S10).", fill=ink_rgb, font=f_body)
    d.text((104, 962), "SCALE: 1 SILHOUETTE = 100 OCCUPANTS (200 ICONS)", fill=terra_rgb, font=f_mono)

    d.text((1031, 188), "~2,000 PEOPLE", fill=teal_rgb, font=f_big)
    d.text((1031, 248), "ROOM-COUNT ESTIMATE (ACTUAL UNCERTAIN)", fill=ink_rgb, font=f_sub)
    d.text((1031, 282), "Based on counting carved ~4 m2 chambers across mapped sections;", fill=ink_rgb, font=f_body)
    d.text((1031, 308), "true maximum capacity & unexcavated extent remain uncertain (S10).", fill=ink_rgb, font=f_body)
    d.text((1031, 962), "SCALE: 1 SILHOUETTE = 100 OCCUPANTS (20 ICONS)", fill=teal_rgb, font=f_mono)
    return plate


@lru_cache(maxsize=2)
def _build_seg07_neighbors_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.58"/>
      <!-- Very Compact ~4 m² Carved Subterranean Alcove -->
      <path d="M 720 995 V 535 C 720 390, 1680 390, 1680 535 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="4.2"/>
      <circle cx="1200" cy="680" r="260" fill="url(#lamp_glow)"/>
      <!-- Tiny shared stone table & hourglass between the two cramped neighbors -->
      <rect x="1125" y="855" width="150" height="140" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.0"/>
      <polygon points="1180,805 1220,805 1205,830 1220,855 1180,855 1195,830"
               fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Tallies scratched on rock wall -->
      <path d="M 835 585 V 625 M 852 585 V 625 M 869 585 V 625 M 886 585 V 625 M 825 615 L 896 592"
            stroke="{ink}" stroke-width="2.8" stroke-linecap="round"/>
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=702, cast_shadow=False)


# ===========================================================================
# SEGMENT 08 ASSETS — 1963 Renovation & Qualified Disappearing-Chickens Story
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg08_basement_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_slate']}"/>
      <!-- 1963 Anatolian Stone Basement Interior (Whitewashed Plaster Over Rough Tuff Masonry) -->
      <rect x="340" y="310" width="1720" height="685" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.6"/>
      <rect x="340" y="310" width="1720" height="685" fill="url(#hatch_light)" opacity="0.28"/>
      <!-- Exposed stone courses where plaster was chipped away during renovation -->
      <rect x="1220" y="560" width="520" height="435" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.0"/>
      <!-- Dark mysterious breach / gap in basement wall leading into subterranean passage! -->
      <path d="M 1365 995 L 1385 735 L 1485 680 L 1595 755 L 1620 995 Z"
            fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.0"/>
      <!-- Subtle warm ancient draft & carved step glimpsed inside the crack -->
      <rect x="1425" y="945" width="135" height="24" fill="{PALETTE['parchment_warm']}" opacity="0.65"/>

      <!-- 1960s Renovation Props: Wooden Ladder & Whitewash Plaster Bucket -->
      <line x1="520" y1="360" x2="595" y2="995" stroke="{PALETTE['ochre_umber']}" stroke-width="8.0"/>
      <line x1="600" y1="360" x2="675" y2="995" stroke="{PALETTE['ochre_umber']}" stroke-width="8.0"/>
      {"".join(f'<line x1="{530 + r * 9}" y1="{430 + r * 75}" x2="{610 + r * 9}" y2="{430 + r * 75}" stroke="{PALETTE["ochre_base"]}" stroke-width="5.0"/>' for r in range(7))}
      <polygon points="880,995 965,995 980,910 865,910" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="2.8"/>
      <!-- Hanging vintage 1960s filament bulb -->
      <circle cx="1140" cy="485" r="240" fill="url(#lamp_glow)"/>
      <line x1="1140" y1="310" x2="1140" y2="465" stroke="{ink}" stroke-width="3.0"/>
      <circle cx="1140" cy="482" r="18" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>

      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=801, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg08_reveal_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.48"/>
      <!-- Left: Breached 1963 Basement Threshold | Center-Right: Vast Hidden Subterranean Staircase & Halls! -->
      <rect x="260" y="340" width="460" height="655" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.6"/>
      <!-- Warm lantern cone sweeping into ancient cavern -->
      <polygon points="720,660 2060,380 2060,1140 720,860" fill="{PALETTE['ochre_glow']}" opacity="0.22"/>
      <!-- Descending ancient carved stone stairs & multi-arch vista -->
      <path d="M 960 995 V 540 C 960 395, 1420 395, 1420 540 V 995 Z" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.2"/>
      <path d="M 1490 995 V 575 C 1490 440, 1940 440, 1940 575 V 995 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="1715" cy="750" r="190" fill="url(#lamp_glow)"/>
      {"".join(f'<rect x="{740 + s * 95}" y="{995 + s * 22}" width="115" height="32" fill="{PALETTE["parchment_base"]}" stroke="{ink}" stroke-width="2.6"/>' for s in range(6))}
      <!-- Tiny deadpan 'ROAD: NONE' marker post beside step 4 -->
      <line x1="1255" y1="985" x2="1255" y2="1062" stroke="{ink}" stroke-width="3.2"/>
      <rect x="1175" y="942" width="165" height="46" rx="4" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.6"/>
      <rect x="0" y="995" width="760" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    plate = _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=802, cast_shadow=False)
    d = ImageDraw.Draw(plate)
    d.text((1188, 955), "ROAD: NOT REQ.", fill=hex_to_rgb(PALETTE["terracotta_deep"]), font=load_archive_font("mono_medium", 17))
    return plate


# ===========================================================================
# SEGMENT 09 ASSETS — ~10% Accessible Map & Modern Tourists Stooping
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg09_access_map() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#tuff_strata)" opacity="0.55"/>

      <!-- Surface Visitor Ticket Pavilion (1960s Opening) -->
      <rect x="0" y="135" width="{OUT_W}" height="32" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="2.8"/>

      <!-- Vast ~90% Unlit / Inaccessible Subterranean Network (Muted Cavern Teal Silhouettes) -->
      {"".join(
          f'<rect x="{90 + c * 310}" y="{215 + r * 155}" width="235" height="82" rx="14" fill="{PALETTE["teal_abyss"]}" stroke="{PALETTE["teal_mid"]}" stroke-width="2.0" stroke-dasharray="8 6" opacity="0.72"/>'
          for r in range(5) for c in range(6)
          if not (c in (2, 3) and r in (0, 1))
      )}

      <!-- Illuminated ~10% Visitor-Accessible Zone (Warm Amber Glow & Handrail Route!) -->
      <rect x="685" y="195" width="550" height="310" rx="16" fill="{PALETTE['parchment_ivory']}" stroke="{PALETTE['ochre_glow']}" stroke-width="4.5"/>
      <circle cx="960" cy="350" r="240" fill="url(#lamp_glow)"/>
      <rect x="735" y="235" width="195" height="92" rx="10" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="985" y="235" width="205" height="92" rx="10" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="815" y="375" width="290" height="95" rx="10" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <polyline points="830,167 830,280 1085,280 960,422" fill="none" stroke="{PALETTE['terracotta_base']}" stroke-width="5.0" stroke-dasharray="10 6"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=901, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg09_modern_stairs_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.55"/>
      <!-- Low-Ceilinged Narrow Stone Corridor Opening Into Stone-Door Chamber -->
      <path d="M 380 995 V 685 L 1180 685 L 1180 505 C 1180 385, 1980 385, 1980 505 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="4.0"/>
      <!-- Low overhanging rock lintel forcing modern visitors to stoop! -->
      <rect x="380" y="645" width="805" height="48" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- Modern warm LED floor light strip & tubular steel visitor handrail -->
      <line x1="410" y1="985" x2="1940" y2="985" stroke="{PALETTE['ochre_glow']}" stroke-width="6.0"/>
      {"".join(f'<circle cx="{450 + i * 140}" cy="985" r="8" fill="{PALETTE["parchment_ivory"]}" stroke="{ink}" stroke-width="2.0"/>' for i in range(11))}
      <line x1="420" y1="845" x2="1160" y2="845" stroke="{PALETTE['teal_deep']}" stroke-width="5.0"/>
      <line x1="520" y1="845" x2="520" y2="995" stroke="{PALETTE['teal_deep']}" stroke-width="4.0"/>
      <line x1="840" y1="845" x2="840" y2="995" stroke="{PALETTE['teal_deep']}" stroke-width="4.0"/>
      <line x1="1140" y1="845" x2="1140" y2="995" stroke="{PALETTE['teal_deep']}" stroke-width="4.0"/>

      <!-- Preserved Ancient Circular Stone Door Displayed Beside Modern Walkway -->
      <circle cx="1660" cy="765" r="225" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="4.0"/>
      <circle cx="1660" cy="765" r="36" fill="{ink}"/>
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=902, cast_shadow=False)


# ===========================================================================
# SEGMENT 10 ASSETS — Twilight Cappadocian Horizon & Archive Sign-Off Plates
# ===========================================================================
@lru_cache(maxsize=2)
def _build_seg10_twilight_plate() -> Image.Image:
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <!-- Serene Deep Teal Twilight Sky Over Cappadocia -->
      <rect width="{OUT_W}" height="520" fill="{PALETTE['teal_deep']}"/>
      <circle cx="1540" cy="155" r="46" fill="{PALETTE['parchment_ivory']}" opacity="0.88"/>
      <!-- Quiet starlight pinpoints -->
      {"".join(f'<circle cx="{160 + (i * 217) % 1620}" cy="{65 + (i * 89) % 240}" r="{2 + (i % 2)}" fill="{PALETTE["parchment_ivory"]}" opacity="0.72"/>' for i in range(18))}
      <polygon points="0,510 380,350 760,465 1190,320 1620,455 1920,375 1920,525 0,525"
               fill="{PALETTE['teal_abyss']}" stroke="{ink}" stroke-width="2.6"/>
      <!-- Warm candlelit village windows & subterranean shafts glimmering peacefully below -->
      <rect x="740" y="425" width="180" height="95" fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="785" y="455" width="32" height="36" fill="{PALETTE['ochre_glow']}"/>
      <rect x="960" y="440" width="220" height="80" fill="{PALETTE['charcoal_stone']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="1025" y="462" width="32" height="34" fill="{PALETTE['ochre_glow']}"/>

      <rect x="0" y="520" width="{OUT_W}" height="560" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="520" width="{OUT_W}" height="560" fill="url(#tuff_strata)" opacity="0.50"/>
      <!-- Softly glowing silhouette of the enduring subterranean sanctuary below -->
      <rect x="936" y="520" width="48" height="490" fill="{PALETTE['teal_mid']}" opacity="0.55"/>
      <rect x="560" y="610" width="340" height="95" rx="18" fill="{PALETTE['ochre_base']}" opacity="0.45"/>
      <rect x="1020" y="640" width="360" height="95" rx="18" fill="{PALETTE['ochre_base']}" opacity="0.45"/>
      <rect x="640" y="795" width="640" height="120" rx="22" fill="{PALETTE['ochre_glow']}" opacity="0.38"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=1001, cast_shadow=False)


@lru_cache(maxsize=2)
def _build_seg10_end_card() -> Image.Image:
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_base"])
    card = Image.new("RGBA", (OUT_W, OUT_H), (*hex_to_rgb(PALETTE["parchment_ivory"]), 255))
    card = apply_paper_stock_grain(card, strength=13.0, seed=1002, laid_lines=True)
    d = ImageDraw.Draw(card)
    d.rectangle([48, 48, OUT_W - 48, OUT_H - 48], outline=ink_rgb, width=4)
    d.rectangle([60, 60, OUT_W - 60, OUT_H - 60], outline=teal_rgb, width=2)

    f_tag = load_archive_font("mono_medium", 22)
    f_h1 = load_archive_font("sans_bold", 54)
    f_h2 = load_archive_font("sans_medium", 28)
    f_foot = load_archive_font("mono_medium", 19)

    d.text((660, 275), "HUMANS, APPARENTLY  ·  THE PAPER ARCHIVE", fill=teal_rgb, font=f_tag)
    d.line([(520, 322), (1400, 322)], fill=ink_rgb, width=3)
    d.text((540, 385), "ARCHIVE ENTRY 001", fill=ink_rgb, font=f_h1)
    d.text((435, 468), "Derinkuyu — The City Beneath the City", fill=terra_rgb, font=f_h2)

    # Terracotta Wax Seal Emblem
    cx, cy = 960, 650
    d.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=terra_rgb, outline=ink_rgb, width=4)
    d.ellipse([cx - 48, cy - 48, cx + 48, cy + 48], outline=hex_to_rgb(PALETTE["parchment_ivory"]), width=2)
    d.text((cx - 26, cy - 16), "001", fill=hex_to_rgb(PALETTE["parchment_ivory"]), font=load_archive_font("mono_medium", 28))

    d.text((545, 795), "ARCHIVIST VERDICT: GENUINELY IMPRESSIVE (CONFIDENTIAL)", fill=ink_rgb, font=f_foot)
    d.text((775, 845), "END OF ARCHIVE ENTRY.", fill=teal_rgb, font=f_tag)
    return card


# ===========================================================================
# SEGMENT 05 ADAPTER — Dynamic Scaling of Approved V6.1 4-Shot Sequence
# ===========================================================================
def _render_seg05_shot(shot_id: str, u_shot: float, local_t: float) -> Image.Image:
    """Render approved V6.1 4-shot Defensive Engineering sequence with historically verified Shot 05C callouts."""
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
    card_bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 246)

    if shot_id == "05A":
        layers = build_v61_threshold_layers()
        u_cam = _calm_cam_curve(u_shot, 0.28, 0.16)
        cam_x = 34.0 - 18.0 * u_cam
        cam_y = 6.0 - 6.0 * u_cam
        zoom = 1.01 + 0.015 * u_cam
        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.24, zoom=zoom)
        canvas.alpha_composite(_crop_parallax_layer(layers["ribs"], cam_x, cam_y, parallax=0.56, zoom=zoom))
        canvas.alpha_composite(_crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.86, zoom=zoom))

        door_wx, door_wy = 1310.0, 762.0
        dsx, dsy, dz = _world_to_screen(door_wx, door_wy, cam_x, cam_y, parallax=0.90, zoom=zoom)
        dw, dh = int(round(layers["door"].width * dz)), int(round(layers["door"].height * dz))
        canvas.alpha_composite(layers["door"].resize((dw, dh), Image.Resampling.BILINEAR), (dsx - dw // 2, dsy - dh // 2))

        if u_shot >= 0.44:
            lsx, lsy, lz = _world_to_screen(1762.0, 838.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            lw = int(round(140 * lz))
            canvas.alpha_composite(layers["lamp"].resize((lw, lw), Image.Resampling.BILINEAR), (lsx - lw // 2, lsy - lw // 2))

        blink_amt = 6.5 if 0.16 <= u_shot <= 0.21 else None
        if u_shot < 0.28:
            bp = POSE_LIBRARY["idle_lantern"]
            pose = CharacterPose(**{**bp.__dict__, "lid_drop": blink_amt, "pupil_dx": 3.5})
            kwx = 1625.0
        elif u_shot < 0.44:
            u = (u_shot - 0.28) / 0.16
            sp = CharacterPose(**{**POSE_LIBRARY["idle_lantern"].__dict__, "facing": 1, "torso_lean": 14.0, "head_tilt": 8.0, "sh_front": -22.0, "el_front": -28.0})
            pose = lerp_pose(POSE_LIBRARY["idle_lantern"], sp, u)
            kwx = 1625.0 + 35.0 * cosine_ease(u)
        else:
            u = min(1.0, (u_shot - 0.44) / 0.48)
            st = CharacterPose(**{**POSE_LIBRARY["sealed_exhale"].__dict__, "head_tilt": -9.0, "pupil_dx": 5.0, "pupil_dy": -2.0, "brow_raise": 3.5})
            eb = CharacterPose(**{**POSE_LIBRARY["brace_boulder"].__dict__, "pupil_dx": 5.0, "pupil_dy": -1.0, "brow_raise": 1.5})
            pose = lerp_pose(st, eb, u)
            kwx = 1660.0 - (1660.0 - (door_wx + 238.0)) * cosine_ease(u)

        _place_grounded_character(canvas, pose, kwx, 992.0, cam_x, cam_y, parallax=0.92, zoom=zoom, world_height_px=500)
        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.42, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if shot_id == "05B":
        layers = build_v61_threshold_layers()
        u_cam = _calm_cam_curve(u_shot, 0.08, 0.18)
        cam_x = 135.0 - 95.0 * u_cam
        cam_y = 68.0 - 8.0 * u_cam
        zoom = 1.30 + 0.02 * u_cam

        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.24, zoom=zoom)
        canvas.alpha_composite(_crop_parallax_layer(layers["ribs"], cam_x, cam_y, parallax=0.56, zoom=zoom))
        canvas.alpha_composite(_crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.88, zoom=zoom))

        lsx, lsy, lz = _world_to_screen(1762.0, 838.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        lw = int(round(140 * lz))
        canvas.alpha_composite(layers["lamp"].resize((lw, lw), Image.Resampling.BILINEAR), (lsx - lw // 2, lsy - lw // 2))

        if u_shot < 0.06:
            u_roll = 0.0
        elif u_shot < 0.78:
            raw = (u_shot - 0.06) / 0.72
            ripple = 0.022 * math.sin(raw * 4.0 * math.pi) * (1.0 - raw)
            u_roll = max(0.0, min(1.0, cosine_ease(raw) + ripple))
        else:
            u_roll = 1.0

        door_wx = 1310.0 - 290.0 * u_roll
        rot_deg = (290.0 * u_roll / 238.0) * (180.0 / math.pi)
        door_rot = layers["door"].rotate(rot_deg, resample=Image.Resampling.BILINEAR)
        dsx, dsy, dz = _world_to_screen(door_wx, 762.0, cam_x, cam_y, parallax=0.90, zoom=zoom)
        dw, dh = int(round(door_rot.width * dz)), int(round(door_rot.height * dz))
        canvas.alpha_composite(door_rot.resize((dw, dh), Image.Resampling.BILINEAR), (dsx - dw // 2, dsy - dh // 2))

        if u_shot >= 0.76:
            u_bar = cosine_ease(min(1.0, (u_shot - 0.76) / 0.12))
            bar_rot = layers["bar"].rotate(-52.0 * (1.0 - u_bar), resample=Image.Resampling.BILINEAR, expand=True)
            bsx, bsy, bz = _world_to_screen(1045.0, 760.0, cam_x, cam_y, parallax=0.91, zoom=zoom)
            bw, bh = int(round(bar_rot.width * bz)), int(round(bar_rot.height * bz))
            canvas.alpha_composite(bar_rot.resize((bw, bh), Image.Resampling.BILINEAR), (bsx - bw // 2, bsy - bh // 2))

        if u_shot < 0.06:
            pose = lerp_pose(POSE_LIBRARY["brace_boulder"], POSE_LIBRARY["heave_roll_drive"], u_shot / 0.06)
            kwx = door_wx + 236.0
        elif u_shot < 0.78:
            phase = (((u_shot - 0.06) / 0.72) * 2.0) % 1.0
            cyc = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)
            p_rec = CharacterPose(**{**POSE_LIBRARY["heave_roll_recover"].__dict__, "shoulder_shrug": 2.0})
            p_drv = CharacterPose(**{**POSE_LIBRARY["heave_roll_drive"].__dict__, "shoulder_shrug": 5.5})
            pose = lerp_pose(p_rec, p_drv, cyc)
            kwx = door_wx + 234.0 + 4.0 * (1.0 - cyc)
        else:
            u_rel = min(1.0, (u_shot - 0.78) / 0.15)
            exhale_p = CharacterPose(**{**POSE_LIBRARY["sealed_exhale"].__dict__, "shoulder_shrug": -2.5 * cosine_ease(u_rel), "lid_drop": 2.5, "brow_tilt": -4.0, "pupil_dx": -3.5})
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], exhale_p, u_rel)
            kwx = door_wx + 238.0 + 26.0 * cosine_ease(u_rel)

        _place_grounded_character(canvas, pose, kwx, 992.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=500)
        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.35, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if shot_id == "05C":
        layers = build_shot2_layers("cutout")
        u_pan = _calm_cam_curve(u_shot, 0.20, 0.22)
        cam_x = -55.0 + 110.0 * u_pan
        cam_y = -6.0 + 12.0 * u_pan
        zoom = 1.03
        canvas = _crop_parallax_layer(layers["cav"], cam_x, cam_y, parallax=0.45, zoom=zoom)

        shuf = 10.0 * math.sin(local_t * 2.0) if u_shot < 0.75 else 0.0
        qsx, qsy, qz = _world_to_screen(740.0 + shuf, 760.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        qw, qh = int(round(650 * qz)), int(round(215 * qz))
        canvas.alpha_composite(layers["queue"].resize((qw, qh), Image.Resampling.BILINEAR), (qsx, qsy))

        sip_lift = 0.5 - 0.5 * math.cos(min(1.0, max(0.0, (u_shot - 0.42) / 0.35)) * math.pi)
        def_pose = CharacterPose(**{**POSE_LIBRARY["defender_cup"].__dict__, "el_front": -68.0 - 16.0 * sip_lift, "head_tilt": 2.0 + 4.0 * sip_lift, "brow_raise": 3.0 * sip_lift, "pupil_dx": -3.0})
        _place_grounded_character(canvas, def_pose, 1720.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom, world_height_px=335)

        canvas.alpha_composite(_crop_parallax_layer(layers["cut"], cam_x, cam_y, parallax=0.85, zoom=zoom))
        d_ov = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d_ov,
            "DEFENSIVE BOTTLENECK · ILLUSTRATIVE SECTION",
            "Narrow Single-Person Tunnel (S03)  ·  Interior-Recessed Stone Door (S03/S10)",
            width_px=930,
        )
        # Verified historical qualification on corridor & stone-door labels (Section 4 audit!)
        cx1, cy_top, _ = _world_to_screen(1015.0, 785.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        bx = max(160, cx1 - 290)
        by = max(148, cy_top - 146)
        _draw_mobile_callout(
            d_ov,
            (bx, by, bx + 575, by + 88),
            (cx1, cy_top - 2),
            "SINGLE-PERSON CHOKE CORRIDOR",
            "Documented narrow width (S03) · Illustrative section",
            terra_rgb,
        )
        if u_shot >= 0.36:
            sx2, sy2, _ = _world_to_screen(1430.0, 625.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            bx2 = min(OUT_W - 585, max(760, sx2 - 140))
            by2 = max(148, sy2 - 150)
            _draw_mobile_callout(
                d_ov,
                (bx2, by2, bx2 + 565, by2 + 88),
                (sx2, sy2),
                "CIRCULAR STONE DOOR (S03/S10)",
                "Est. several hundred kg [illustrative] · Inner slot",
                teal_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 05D — Close-up Reception Plaque & Parcel Gag (Explicitly marked illustrative comedic reconstruction!)
    layers = build_v61_reception_layers()
    u_push = _calm_cam_curve(u_shot, 0.14, 0.34)
    cam_x = -25.0 + 38.0 * u_push
    cam_y = 28.0 + 18.0 * u_push
    zoom = 1.18 + 0.08 * u_push
    canvas = _crop_parallax_layer(layers["corridor"], cam_x, cam_y, parallax=0.88, zoom=zoom)
    d_spy = ImageDraw.Draw(canvas, "RGBA")

    spy_open = cosine_ease(min(1.0, (u_shot - 0.12) / 0.14)) if u_shot >= 0.12 else 0.0
    if u_shot >= 0.72:
        spy_open *= 1.0 - 0.35 * cosine_ease(min(1.0, (u_shot - 0.72) / 0.14))
    if spy_open > 0.02:
        esx, esy, ez = _world_to_screen(1395.0, 720.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        erx, ery = max(3, int(19 * ez)), max(2, int(11 * ez * spy_open))
        d_spy.ellipse([esx - erx, esy - ery, esx + erx, esy + ery], fill=hex_to_rgb(PALETTE["parchment_ivory"]))
        gaze_shift = -4 if u_shot < 0.42 else 2
        pr = max(2, int(5.5 * ez))
        d_spy.ellipse([esx + gaze_shift - pr, esy - pr + 1, esx + gaze_shift + pr, esy + pr + 1], fill=ink_rgb)

    parcel_on_floor = u_shot >= 0.56
    if u_shot < 0.22:
        c_pose = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "head_tilt": -6.0, "pupil_dx": 4.8, "pupil_dy": -1.5, "brow_raise": 3.5})
        c_wx = 1045.0
    elif u_shot < 0.40:
        u_lk = cosine_ease((u_shot - 0.22) / 0.18)
        p_a = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "head_tilt": -6.0, "pupil_dx": 4.8})
        p_b = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "head_tilt": 9.0, "torso_lean": 6.0, "pupil_dx": 3.0, "pupil_dy": 2.8, "lid_drop": 2.5})
        c_pose = lerp_pose(p_a, p_b, u_lk)
        c_wx = 1045.0
    elif u_shot < 0.56:
        c_pose = lerp_pose(POSE_LIBRARY["courier_parcel_wait"], POSE_LIBRARY["courier_set_down"], (u_shot - 0.40) / 0.16)
        c_wx = 1045.0 + 16.0 * cosine_ease((u_shot - 0.40) / 0.16)
    elif u_shot < 0.72:
        c_pose = lerp_pose(POSE_LIBRARY["courier_set_down"], POSE_LIBRARY["courier_side_eye_empty"], (u_shot - 0.56) / 0.16)
        c_wx = 1061.0 - 16.0 * cosine_ease((u_shot - 0.56) / 0.16)
    else:
        u_sh = cosine_ease(min(1.0, (u_shot - 0.72) / 0.15))
        blink = 6.8 if 0.84 <= u_shot <= 0.88 else 3.8
        c_pose = CharacterPose(**{**POSE_LIBRARY["courier_side_eye_empty"].__dict__, "pupil_dx": -4.2, "lid_drop": blink, "brow_tilt": -6.0, "brow_raise": 2.0 * u_sh, "shoulder_shrug": 4.5 * math.sin(u_sh * math.pi)})
        c_wx = 1045.0

    _place_grounded_character(canvas, c_pose, c_wx, 990.0, cam_x, cam_y, parallax=0.92, zoom=zoom, world_height_px=495)
    if parcel_on_floor:
        psx, psy, pz = _world_to_screen(1208.0, 962.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
        pw, ph = int(round(136 * pz)), int(round(100 * pz))
        canvas.alpha_composite(layers["parcel"].resize((pw, ph), Image.Resampling.BILINEAR), (psx - pw // 2, psy - ph // 2))

    canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.35, zoom=zoom))
    _draw_disclaimer_badge(ImageDraw.Draw(canvas, "RGBA"), "ILLUSTRATIVE COMEDIC RECONSTRUCTION")
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")


# ===========================================================================
# MASTER EPISODE 001 FRAME DISPATCHER (ALL 24 SHOTS ACROSS 10 SEGMENTS)
# ===========================================================================
def render_ep001_frame(frame_idx: int) -> Image.Image:
    """Render exact native 1920x1080 @ 24fps frame for Episode 001: Derinkuyu."""
    sh = _shot_for_frame(frame_idx)
    sid = sh["shot_id"]
    f0 = sh["start_frame"]
    n_f = max(1, sh["frame_count"])
    local_f = frame_idx - f0
    local_t = local_f / float(FPS)
    u_shot = min(1.0, max(0.0, local_f / float(max(1, n_f - 1))))

    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])

    # -----------------------------------------------------------------------
    # SEGMENT 01: 01A (Surface -> Descent), 01B (Cutaway), 01C (25-Story + Gag)
    # -----------------------------------------------------------------------
    if sid == "01A":
        plate = _build_seg01_descent_plate()
        # Hold calmly on sunlit Cappadocian village for first 34% (~4.5s), then smooth vertical subterranean descent!
        u_desc = _calm_cam_curve(u_shot, hold_in=0.34, hold_out=0.14)
        top_y = int(round(20 + 960 * u_desc))
        left_x = int(round(240 - 30 * cosine_ease(u_shot)))
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()

        # Surface villager strolling calmly when surface is visible
        if top_y < 520:
            v_pose = CharacterPose(
                outfit="villager_1963", expression="deadpan_neutral", hand_front="relaxed_hang",
                facing=1, hip_front=10.0 * math.sin(local_t * 3.2), hip_back=-10.0 * math.sin(local_t * 3.2),
            )
            vspr = render_character_sprite(v_pose, style_mode="cutout", height_px=185)
            vx = int(520 + local_t * 22.0) - left_x
            vy = 682 - top_y - int(185 * 0.905)
            canvas.alpha_composite(vspr, (vx, vy))

        # Subterranean Keeper carrying lamp on Tier 2 during lower reveal
        if top_y > 380:
            k_pose = POSE_LIBRARY["idle_lantern"]
            kspr = render_character_sprite(k_pose, style_mode="cutout", height_px=210)
            kx = 860 - left_x - int(local_t * 6.0)
            ky = 1360 - top_y - int(210 * 0.905)
            if -220 < ky < OUT_H:
                canvas.alpha_composite(kspr, (kx, ky))

        d = ImageDraw.Draw(canvas, "RGBA")
        if u_shot >= 0.48:
            _draw_top_banner(
                d,
                "DERINKUYU · CENTRAL TURKEY (CAPPADOCIA)",
                "Multi-level subterranean complex carved beneath surface town (S01/S02)",
                width_px=890,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "01B":
        plate = _build_seg01_descent_plate()
        u_pan = _calm_cam_curve(u_shot, 0.18, 0.22)
        top_y = int(round(760 + 340 * u_pan))
        left_x = 220
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()

        # Keeper inspecting deep shaft at Tier 3
        kp = CharacterPose(outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="caliper_point", prop_front="calipers", facing=1)
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=205)
        ky = 1730 - top_y - int(205 * 0.905)
        if -200 < ky < OUT_H:
            canvas.alpha_composite(kspr, (760 - left_x, ky))

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "SUBTERRANEAN ARCHITECTURE · DEPTH PROFILE",
            "Chambers, staircases, wells & connecting passages in volcanic rock",
            width_px=910,
        )
        _draw_mobile_callout(
            d, (64, 785, 685, 875), (620, 610),
            "EXCAVATED VISITOR LEVELS: ~40–50 m",
            "8 interconnected floors open to inspection (S05/S07)",
            teal_rgb,
        )
        if u_shot >= 0.30:
            _draw_mobile_callout(
                d, (1185, 785, 1856, 875), (1190 - left_x, 910),
                "OFFICIAL MAX DEPTH: ~85 m",
                "Includes deep 7th-floor water well shaft (S02/S05)",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "01C":
        canvas = _build_seg01_scale_and_window_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Wooden shutters on lower-floor rock window swing open at u_shot=0.22..0.42!
        u_open = cosine_ease(min(1.0, max(0.0, (u_shot - 0.20) / 0.24)))
        sh_w = int(round(115 * (1.0 - 0.72 * u_open)))
        wood_rgb = hex_to_rgb(PALETTE["ochre_umber"])
        d.rectangle([1365 - sh_w + 12, 342, 1377, 608], fill=wood_rgb, outline=ink_rgb, width=3)
        d.rectangle([1603, 342, 1603 + sh_w - 12, 608], fill=wood_rgb, outline=ink_rgb, width=3)

        # Inhabitant standing beside window staring deadpan at solid rock, then turning side-eye to audience!
        gaze_dx = 4.5 if u_shot < 0.56 else -4.0
        lid = 6.5 if 0.68 <= u_shot <= 0.73 else 3.5
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang", prop_front="cup",
            facing=1, pupil_dx=gaze_dx, lid_drop=lid, brow_tilt=-5.0,
        )
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=390)
        canvas.alpha_composite(kspr, (1175, 835 - int(390 * 0.905)))

        _draw_top_banner(
            d,
            "DEPTH COMPARISON · ~85 m MAX EXTENT",
            "Comparable in vertical height to a 25-story modern building",
            width_px=880,
        )
        if u_shot >= 0.45:
            _draw_mobile_callout(
                d, (1205, 885, 1815, 975), (1490, 616),
                "SCENIC OUTLOOK: SOLID VOLCANIC ROCK",
                "Zero sunlight · Zero horizon · Consistent geology",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 02: 02A (Volcanic Tuff Excavation), 02B (Timeline & Missing Permit)
    # -----------------------------------------------------------------------
    if sid == "02A":
        plate = _build_seg02_excavation_layers()["main"]
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.18)
        cam_x = -40.0 + 75.0 * u_cam
        cam_y = 20.0
        zoom = 1.06
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Cyclical deterministic keyframed pickaxe swing striking directly onto sloped tuff rock face
        swing = 0.5 - 0.5 * math.cos(local_t * 3.4)
        mason_p = CharacterPose(
            outfit="mason_tunic", expression="stoic_exertion", hand_front="lantern_grip", prop_front="pickaxe",
            facing=1, pelvis_y=10.0 * swing, torso_lean=12.0 + 20.0 * swing, head_tilt=-4.0 + 8.0 * swing,
            sh_front=-112.0 + 52.0 * swing, el_front=-18.0 + 10.0 * swing, hip_front=-16.0, knee_front=20.0, hip_back=18.0,
        )
        _place_grounded_character(canvas, mason_p, 1445.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=470)

        # Basket carrier Eirene waiting calmly at left
        prov_p = CharacterPose(
            outfit="provisioner_teal", expression="deadpan_neutral", hand_front="parcel_hold",
            facing=1, head_tilt=2.0, pupil_dx=4.0, lid_drop=6.5 if 0.45 <= u_shot <= 0.49 else 0.5,
        )
        _place_grounded_character(canvas, prov_p, 845.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)

        # Falling tuff chips when pickaxe strikes rock face (swing > 0.78)
        d = ImageDraw.Draw(canvas, "RGBA")
        if swing > 0.72:
            imp_x, imp_y, _ = _world_to_screen(1555.0, 685.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            for ci in range(5):
                cx = imp_x - 12 + ci * 9
                cy = imp_y + int((swing - 0.70) * 140) + ci * 11
                d.rectangle([cx, cy, cx + 6, cy + 6], fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb)

        _draw_top_banner(
            d,
            "CAPPADOCIAN GEOLOGY · VOLCANIC TUFF EXCAVATION",
            "Consolidated volcanic ash soft enough to carve with simple hand tools (S10/S11)",
            width_px=985,
        )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "02B":
        canvas = _build_seg02_timeline_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Mason examines blank '?' construction record tablet, shrugs at u_shot >= 0.55, drops it in basket at u_shot >= 0.74!
        dropped = u_shot >= 0.74
        shrug = 6.0 * math.sin(min(1.0, max(0.0, (u_shot - 0.52) / 0.22)) * math.pi)
        mp = CharacterPose(
            outfit="mason_tunic",
            expression="weary_side_eye" if u_shot >= 0.52 else "mild_disbelief",
            hand_front="relaxed_hang" if dropped else "parcel_hold",
            prop_front="none" if dropped else "tablet",
            facing=1 if u_shot < 0.55 else -1,
            sh_front=12.0 if dropped else -42.0,
            el_front=-18.0 if dropped else -54.0,
            shoulder_shrug=shrug,
            pupil_dx=-3.8 if u_shot >= 0.55 else 4.0,
            brow_raise=3.5 if u_shot >= 0.52 else 1.0,
        )
        mspr = render_character_sprite(mp, style_mode="cutout", height_px=455)
        canvas.alpha_composite(mspr, (1335, 885 - int(455 * 0.905)))

        if dropped:
            # Blank '?' tablet sticking out of top of rubble basket!
            d.rounded_rectangle([1685, 742, 1742, 786], radius=4, fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=3)
            d.text((1706, 750), "?", fill=terra_rgb, font=load_archive_font("mono_medium", 24))

        _draw_top_banner(
            d,
            "CONSTRUCTION CHRONOLOGY · ATTRIBUTIONS & GAPS",
            "Earliest builders remain uncertain; Byzantine expansion documented (S02/S07/S10)",
            width_px=990,
        )
        _draw_disclaimer_badge(d, "ILLUSTRATIVE VISUAL GAG · NO WRITTEN BUILDER RECORDS SURVIVE", x0=1238, y0=945)
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 03: 03A (Surface Retreat + Goat), 03B (4 Needs + O2 Dependency)
    # -----------------------------------------------------------------------
    if sid == "03A":
        plate = _build_seg03_retreat_plate()
        u_cam = _calm_cam_curve(u_shot, 0.18, 0.20)
        cam_x = -80.0 + 140.0 * u_cam
        cam_y = -45.0 + 85.0 * u_cam
        zoom = 1.04
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Keeper descending stone stairs carrying supplies
        step_prog = min(1.0, u_shot * 1.15)
        kwx = 1080.0 + 260.0 * step_prog
        kwy = 695.0 + 160.0 * step_prog
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="parcel_hold", prop_front="parcel",
            facing=1, hip_front=14.0 * math.sin(local_t * 4.0), hip_back=-14.0 * math.sin(local_t * 4.0),
        )
        _place_grounded_character(canvas, kp, kwx, kwy, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=390)

        # Eirene & stubborn Paper Archive cutout goat bracing at top of stairs!
        ep = CharacterPose(outfit="provisioner_teal", expression="weary_side_eye", hand_front="brace_push", facing=-1, torso_lean=10.0)
        _place_grounded_character(canvas, ep, 905.0, 560.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=370)

        gsx, gsy, gz = _world_to_screen(695.0, 560.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        goat_spr = render_cutout_goat(facing=1, brace=1 if int(local_t * 2) % 2 == 0 else 0, height_px=max(80, int(185 * gz)))
        canvas.alpha_composite(goat_spr, (gsx - goat_spr.width // 2, gsy - int(goat_spr.height * 0.90)))

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "DEFENSIVE PURPOSE · TEMPORARY SUBTERRANEAN REFUGE",
            "Retreating underground with provisions & livestock when danger approached (S02/S10)",
            width_px=1030,
        )
        hx, hy, _ = _world_to_screen(435.0, 425.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        if 60 < hx < 820 and hy > 140:
            _draw_mobile_callout(
                d, (48, 148, 520, 236), (hx, hy),
                "APPROACHING: OTHER HUMANS",
                "A recurring historical complication",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "03B":
        canvas = _build_seg03_needs_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Animated teal O2 chevrons flowing down central shaft and into Quadrant IV!
        teal_v = hex_to_rgb(PALETTE["teal_verdigris"])
        for ai in range(6):
            ay = 175 + int((ai * 135 + local_t * 72.0) % 760)
            d.line([(942, ay - 10), (960, ay + 4), (978, ay - 10)], fill=teal_v, width=4)
        for bi in range(3):
            bx = 1020 + int((bi * 42 + local_t * 55.0) % 120)
            d.line([(bx - 8, 700), (bx + 4, 709), (bx - 8, 718)], fill=teal_v, width=4)

        # Inhabitant in Quadrant IV looking expectantly up at air duct
        cp = CharacterPose(
            outfit="courier_ochre_slate", expression="mild_disbelief", hand_front="caliper_point",
            facing=-1, head_tilt=-14.0, pupil_dx=4.5, pupil_dy=-2.5, brow_raise=3.5,
        )
        cspr = render_character_sprite(cp, style_mode="cutout", height_px=300)
        canvas.alpha_composite(cspr, (1245, 975 - int(300 * 0.905)))

        _draw_top_banner(
            d,
            "SUBTERRANEAN SURVIVAL REQUIREMENTS",
            "Food  ·  Water  ·  Sleeping Quarters  ·  Continuous Oxygen Supply",
            width_px=890,
        )
        if u_shot >= 0.44:
            _draw_mobile_callout(
                d, (1185, 855, 1825, 945), (1092, 715),
                "BIOLOGICAL OXYGEN DEPENDENCY",
                "Occupants insisted on continuing to breathe",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 04: 04A (~55m Ventilation/Well Shaft), 04B (Anti-Poisoning Wells)
    # -----------------------------------------------------------------------
    if sid == "04A":
        plate = _build_seg04_shaft_plate()
        u_pan = _calm_cam_curve(u_shot, 0.16, 0.20)
        top_y = int(round(40 + 820 * u_pan))
        canvas = plate.crop((0, top_y, OUT_W, top_y + OUT_H)).copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Descending fresh air arrows inside ~55m shaft
        air_c = hex_to_rgb(PALETTE["parchment_ivory"])
        for ai in range(9):
            wy = 260 + int((ai * 165 + local_t * 85.0) % 1480)
            sy = wy - top_y
            if 40 < sy < OUT_H - 40:
                d.line([(938, sy - 12), (960, sy + 4), (982, sy - 12)], fill=air_c, width=4)

        # Provisioner drawing water on Level 3 landing
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="cup", facing=-1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
        ey = (420 + 2 * 265 + 135) - top_y - int(195 * 0.905)
        if -180 < ey < OUT_H:
            canvas.alpha_composite(espr, (1085, ey))

        _draw_top_banner(
            d,
            "VENTILATION & WATER ENGINEERING · ~55 m SHAFT",
            "Dual-purpose vertical shaft supplying fresh air and well water (S02/S04/S05)",
            width_px=980,
        )
        _draw_mobile_callout(
            d, (1165, 815, 1845, 905), (1035, 760),
            "~55 m CENTRAL WELL & AIR SHAFT",
            "Documented by Turkish heritage authorities (S02/S05)",
            teal_rgb,
        )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "04B":
        canvas = _build_seg04_isolated_wells_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Surface figure standing baffled above unbroken solid rock holding 'SUSPICIOUS HERBS' jar
        shrug = 5.0 * math.sin(min(1.0, max(0.0, (u_shot - 0.45) / 0.35)) * math.pi)
        raider_p = CharacterPose(
            outfit="courier_ochre_slate", expression="mild_disbelief", hand_front="parcel_hold", prop_front="cup",
            facing=-1, head_tilt=12.0, pupil_dy=2.8, shoulder_shrug=shrug, brow_raise=3.5,
        )
        rspr = render_character_sprite(raider_p, style_mode="cutout", height_px=275)
        canvas.alpha_composite(rspr, (1320, 425 - int(275 * 0.905)))

        # Safe underground resident drawing clean water below
        kp = CharacterPose(outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="goblet", facing=-1, pupil_dx=-3.5)
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=285)
        canvas.alpha_composite(kspr, (1455, 865 - int(285 * 0.905)))

        _draw_top_banner(
            d,
            "WATER SECURITY · SURFACE-ISOLATED WELLS",
            "Certain lower wells had zero surface opening to prevent contamination (S04/S05)",
            width_px=1010,
        )
        _draw_mobile_callout(
            d, (64, 535, 655, 625), (370, 455),
            "SURFACE-OPEN WELL (VULNERABLE)",
            "Exposed to surface tampering during sieges",
            terra_rgb,
        )
        if u_shot >= 0.32:
            _draw_mobile_callout(
                d, (625, 225, 1285, 315), (1265, 425),
                "SOLID BEDROCK SEAL (NO OPENING)",
                "Above-ground visitors cannot reach lower water supply",
                teal_rgb,
            )
        _draw_disclaimer_badge(d, "ARCHITECTURAL PRINCIPLE DOCUMENTED (S04/S05) · SURFACE FIGURE ILLUSTRATIVE")
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 05: Approved V6.1 4-Shot Defensive Sequence (05A, 05B, 05C, 05D)
    # -----------------------------------------------------------------------
    if sid in ("05A", "05B", "05C", "05D"):
        return _render_seg05_shot(sid, u_shot, local_t)

    # -----------------------------------------------------------------------
    # SEGMENT 06: 06A (Stables + Cruciform Church), 06B (Winery & Priorities)
    # -----------------------------------------------------------------------
    if sid == "06A":
        canvas = _build_seg06_church_cutaway().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        # Goat at upper-level stable manger + Keeper in lower cruciform church
        goat = render_cutout_goat(facing=-1, brace=0, height_px=155)
        canvas.alpha_composite(goat, (465, 495 - int(155 * 0.90)))

        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="relaxed_hang", facing=-1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=235)
        canvas.alpha_composite(espr, (735, 495 - int(235 * 0.905)))

        kp = CharacterPose(outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="lantern", facing=1)
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=265)
        canvas.alpha_composite(kspr, (430, 995 - int(265 * 0.905)))

        _draw_top_banner(
            d,
            "SPECIALIZED CHAMBERS · DAILY & RELIGIOUS LIFE",
            "Upper livestock stables & storage vaults above deep cruciform church (S02/S05)",
            width_px=1005,
        )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "06B":
        plate = _build_seg06_winery_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.28)
        cam_x = -35.0 + 70.0 * u_cam
        cam_y = 18.0
        zoom = 1.06
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Vintner Eirene tending the grape-pressing basin
        ep = CharacterPose(
            outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point",
            facing=1, torso_lean=4.0 * math.sin(local_t * 2.2),
        )
        _place_grounded_character(canvas, ep, 560.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)

        # Keeper Nikephoros raising wine goblet in deadpan approval ("Priorities appear to have been maintained.")
        toast = cosine_ease(min(1.0, max(0.0, (u_shot - 0.36) / 0.28)))
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="goblet",
            facing=-1, sh_front=-40.0 - 26.0 * toast, el_front=-58.0 - 14.0 * toast,
            head_tilt=4.0 * toast, brow_raise=3.5 * toast, pupil_dx=-3.5,
        )
        _place_grounded_character(canvas, kp, 1345.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=470)

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "SUBTERRANEAN WINERY (SIRAHANE) · PROVISION PRODUCTION",
            "Carved grape-pressing vats, spouts & amphora storage documented inside Derinkuyu (S02/S05)",
            width_px=1075,
        )
        if u_shot >= 0.48:
            # Point UPWARD directly at the overhanging volcanic rock arch so Nikephoros is 100% clear!
            _draw_mobile_callout(
                d, (1175, 225, 1855, 315), (1515, 142),
                "OVERHEAD: THOUSANDS OF TONS OF ROCK",
                "Civilizational priority status: Wine press operational",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 07: 07A (20,000 vs ~2,000 Chart), 07B (Cramped Neighbors)
    # -----------------------------------------------------------------------
    if sid == "07A":
        canvas = _build_seg07_capacity_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "POPULATION CAPACITY · POPULAR CLAIM VS. ROOM SURVEY",
            "Actual capacity remains uncertain (Archaeological commentary: Prof. Davide Tanasi · S10)",
            width_px=1060,
        )
        if u_shot >= 0.62:
            d.rounded_rectangle([1035, 535, 1815, 665], radius=8, fill=hex_to_rgb(PALETTE["parchment_warm"]), outline=terra_rgb, width=4)
            d.text((1062, 554), "ROUNDING DISCREPANCY: ~18,000 HUMANS", fill=terra_rgb, font=load_archive_font("sans_bold", 26))
            d.text((1062, 598), "Substantial even by human real-estate standards.", fill=ink_rgb, font=load_archive_font("sans_medium", 21))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "07B":
        plate = _build_seg07_neighbors_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.30)
        cam_x = 0.0
        cam_y = 22.0 + 16.0 * u_cam
        zoom = 1.12 + 0.06 * u_cam
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.90, zoom=zoom)

        side_eye = cosine_ease(min(1.0, max(0.0, (u_shot - 0.45) / 0.25)))
        blink = 6.5 if 0.72 <= u_shot <= 0.76 else (2.5 + 1.8 * side_eye)

        p_left = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang", prop_front="cup",
            facing=1, pelvis_y=28.0, pupil_dx=4.0 - 8.2 * side_eye, lid_drop=blink, brow_tilt=-6.0 * side_eye,
        )
        p_right = CharacterPose(
            outfit="courier_ochre_slate", expression="weary_side_eye", hand_front="relaxed_hang",
            facing=-1, pelvis_y=28.0, pupil_dx=4.0 - 8.2 * side_eye, lid_drop=blink, brow_raise=3.0 * side_eye,
        )
        _place_grounded_character(canvas, p_left, 985.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=455)
        _place_grounded_character(canvas, p_right, 1415.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=455)

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "REFUGE DURATION · TEMPORARY SHELTER HYPOTHESIS",
            "Occupied during raids; exact maximum stay without resupply remains unclear (S10)",
            width_px=1015,
        )
        _draw_disclaimer_badge(d, "ILLUSTRATIVE ~4 m2 CHAMBER RECONSTRUCTION")
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 08: 08A (1963 Renovation & Qualified Chickens), 08B (Hidden Stairs)
    # -----------------------------------------------------------------------
    if sid == "08A":
        plate = _build_seg08_basement_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.24)
        cam_x = -45.0 + 85.0 * u_cam
        cam_y = 18.0
        zoom = 1.06
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        vp = CharacterPose(
            outfit="villager_1963",
            expression="mild_disbelief" if u_shot >= 0.35 else "deadpan_neutral",
            hand_front="lantern_grip", prop_front="trowel",
            facing=1, head_tilt=8.0 if u_shot >= 0.35 else 2.0,
            sh_front=-36.0, el_front=-42.0,
            brow_raise=4.0 if u_shot >= 0.35 else 0.0,
            pupil_dx=4.8, pupil_dy=2.2,
        )
        _place_grounded_character(canvas, vp, 1025.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=475)

        if u_shot < 0.74:
            hen_u = min(1.0, u_shot / 0.68)
            hen_wx = 1195.0 + 295.0 * hen_u
            hen_wy = 995.0 - 18.0 * abs(math.sin(local_t * 5.5)) * (1.0 if hen_u < 0.95 else 0.0)
            hsx, hsy, hz = _world_to_screen(hen_wx, hen_wy, cam_x, cam_y, parallax=0.88, zoom=zoom)
            stride = 1 if int(local_t * 6) % 2 == 0 else -1
            hen_spr = render_cutout_chicken(facing=1, stride=stride, peck=0, height_px=max(56, int(125 * hz)))
            if hen_wx > 1435.0:
                fade = max(0.0, 1.0 - (hen_wx - 1435.0) / 65.0)
                r, g, b, a = hen_spr.split()
                a = a.point(lambda p: int(p * fade))
                hen_spr = Image.merge("RGBA", (r, g, b, a))
            canvas.alpha_composite(hen_spr, (hsx - hen_spr.width // 2, hsy - int(hen_spr.height * 0.88)))

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "1963 REDISCOVERY · HOME RENOVATION ACCOUNT",
            "1963 rediscovery confirmed (S07) · 'Disappearing chickens' is unverified popular lore (S11)",
            width_px=1085,
            accent_hex=PALETTE["terracotta_deep"],
        )
        # Placed cleanly in upper-right wall space pointing down to dark crevasse (zero overlap on villager/hen!)
        bsx, bsy, _ = _world_to_screen(1485.0, 685.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        _draw_mobile_callout(
            d, (1115, 175, 1862, 265), (bsx, bsy),
            "SOURCE QUALIFICATION (ORAL FOLKLORE)",
            "Poultry detail absent from official Turkish records (S01–S07)",
            terra_rgb,
        )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "08B":
        plate = _build_seg08_reveal_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.26)
        cam_x = -65.0 + 115.0 * u_cam
        cam_y = 15.0
        zoom = 1.08 - 0.05 * u_cam
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        vp = CharacterPose(
            outfit="villager_1963", expression="mild_disbelief", hand_front="lantern_grip", prop_front="lantern",
            facing=1, torso_lean=8.0, sh_front=-48.0, el_front=-32.0, brow_raise=4.0,
        )
        _place_grounded_character(canvas, vp, 645.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)

        hsx, hsy, hz = _world_to_screen(1085.0, 1060.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        peck = 1 if (0.52 <= u_shot <= 0.60 or 0.78 <= u_shot <= 0.85) else 0
        hen_spr = render_cutout_chicken(facing=1, stride=0, peck=peck, height_px=max(56, int(125 * hz)))
        canvas.alpha_composite(hen_spr, (hsx - hen_spr.width // 2, hsy - int(hen_spr.height * 0.88)))

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "RENEWED MODERN ATTENTION · 1963 ONWARD",
            "Investigation revealed multi-level passages far larger than a basement cellar (S07/S11)",
            width_px=1045,
        )
        _draw_disclaimer_badge(d, "POPULAR ANECDOTE RECONSTRUCTION · POULTRY UNVERIFIED IN OFFICIAL ARCHIVES")
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 09: 09A (~10% Accessible Map), 09B (Modern Tourists Stooping)
    # -----------------------------------------------------------------------
    if sid == "09A":
        canvas = _build_seg09_access_map().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        tp = CharacterPose(outfit="tourist_modern", expression="deadpan_neutral", hand_front="caliper_point", facing=1)
        tspr = render_character_sprite(tp, style_mode="cutout", height_px=165)
        canvas.alpha_composite(tspr, (895, 470 - int(165 * 0.905)))

        _draw_top_banner(
            d,
            "DERINKUYU TODAY · VISITOR ACCESSIBILITY FRACTION",
            "Opened to visitors in the 1960s (1965 S02/S05 · 1967 S07)",
            width_px=920,
        )
        _draw_mobile_callout(
            d, (1185, 225, 1855, 315), (1235, 310),
            "VISITOR-ACCESSIBLE ZONE (~10%)",
            "Only a fraction is open to visitors today (S02/S04/S05)",
            terra_rgb,
        )
        if u_shot >= 0.35:
            _draw_mobile_callout(
                d, (64, 835, 775, 925), (520, 745),
                "UNOPENED SUBTERRANEAN NETWORK (~90%)",
                "Vast majority of passages remain closed or unexcavated",
                teal_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "09B":
        plate = _build_seg09_modern_stairs_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.24)
        cam_x = -60.0 + 115.0 * u_cam
        cam_y = 20.0
        zoom = 1.06
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        walk_w = math.sin(local_t * 3.4)
        stoop_p = CharacterPose(
            outfit="tourist_modern", expression="stoic_exertion", hand_front="brace_push",
            facing=1, pelvis_y=40.0, torso_lean=44.0, head_tilt=-22.0,
            hip_front=-32.0 + 10.0 * walk_w, knee_front=48.0, hip_back=18.0 - 10.0 * walk_w, knee_back=32.0,
            pupil_dx=4.5, brow_raise=2.5,
        )
        twx = 685.0 + 290.0 * u_shot
        _place_grounded_character(canvas, stoop_p, twx, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)

        v2 = CharacterPose(outfit="villager_1963", expression="deadpan_neutral", hand_front="caliper_point", facing=1, head_tilt=-8.0)
        _place_grounded_character(canvas, v2, 1365.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)

        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "MODERN EXPLORATION · ORIGINAL DEFENSIVE PROPORTIONS",
            "Modern lighting installed; steep stairs & low ceilings remain unchanged (S02/S07)",
            width_px=1030,
        )
        if u_shot >= 0.45:
            # Placed cleanly above the low rock lintel so stooping tourist is 100% clear!
            lx, ly, _ = _world_to_screen(780.0, 645.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            _draw_mobile_callout(
                d, (64, 255, 685, 345), (lx, ly),
                "ERGONOMIC RATING: DEFENSIVE",
                "Designed to hinder intruders, not comfort tourists",
                terra_rgb,
            )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEGMENT 10: 10A (Monumental Pullback), 10B (Confidential Verdict), 10C (End)
    # -----------------------------------------------------------------------
    if sid == "10A":
        plate = _build_seg01_descent_plate()
        u_pull = _calm_cam_curve(u_shot, 0.16, 0.20)
        top_y = int(round(980 - 460 * u_pull))
        left_x = 240
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()
        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_top_banner(
            d,
            "ENDURING ENGINEERING · ANONYMOUS ARCHITECTS",
            "Geology, ventilation, water security & defense solved with simple tools",
            width_px=965,
        )
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "10B":
        canvas = _build_seg10_twilight_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        if u_shot >= 0.25:
            # Discreet Archivist confidential dossier card ("I find this genuinely impressive. Please do not tell them.")
            d.rounded_rectangle([460, 225, 1460, 385], radius=8, fill=(*hex_to_rgb(PALETTE["parchment_ivory"]), 246), outline=ink_rgb, width=4)
            d.text((495, 248), "ARCHIVIST APPRAISAL: GENUINELY IMPRESSIVE", fill=teal_rgb, font=load_archive_font("sans_bold", 29))
            if u_shot >= 0.56:
                d.text((495, 306), "DIRECTIVE: PLEASE DO NOT TELL THEM.", fill=terra_rgb, font=load_archive_font("mono_medium", 24))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 10C — End of Archive Entry Specimen Card
    canvas = _build_seg10_end_card().copy()
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")
