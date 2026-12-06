"""V6 — The Paper Archive: Multi-plane environments, museum cutaways, and 24fps keyframe compositor."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw

from .characters import POSE_LIBRARY, CharacterPose, lerp_pose, render_character_sprite
from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .textures import (
    add_cutout_bevel_and_shadow,
    apply_paper_stock_grain,
    apply_screenprint_misregistration,
    build_vignette_mask,
    svg_to_rgba,
)

PLATE_W, PLATE_H = 2400, 1350
OUT_W, OUT_H = 1920, 1080
FPS = 24
TOTAL_DURATION_SEC = 29.0
TOTAL_FRAMES = int(TOTAL_DURATION_SEC * FPS)  # 696 exact native frames


def cosine_ease(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def _style_tokens(style_mode: str) -> Dict[str, str]:
    ink = PALETTE["charcoal_ink"]
    if style_mode == "engraving":
        return {
            "bg_sky": PALETTE["parchment_ivory"],
            "far_cavern": PALETTE["parchment_light"],
            "mid_rock": PALETTE["parchment_ivory"],
            "mid_rock_dark": PALETTE["parchment_base"],
            "fg_rock": PALETTE["parchment_warm"],
            "floor": PALETTE["parchment_base"],
            "door_stone": PALETTE["parchment_ivory"],
            "shaft_fill": PALETTE["parchment_light"],
            "teal_accent": PALETTE["teal_mid"],
            "terra_accent": PALETTE["terracotta_base"],
            "ochre_accent": PALETTE["ochre_base"],
            "ink": ink,
            "stroke_w": "2.6",
        }
    if style_mode == "diorama":
        return {
            "bg_sky": "#0F2327",
            "far_cavern": PALETTE["terracotta_deep"],
            "mid_rock": PALETTE["teal_deep"],
            "mid_rock_dark": PALETTE["teal_abyss"],
            "fg_rock": "#161B20",
            "floor": PALETTE["charcoal_deep"],
            "door_stone": PALETTE["ochre_warm"],
            "shaft_fill": PALETTE["ochre_base"],
            "teal_accent": PALETTE["ochre_glow"],
            "terra_accent": PALETTE["terracotta_warm"],
            "ochre_accent": PALETTE["ochre_glow"],
            "ink": ink,
            "stroke_w": "3.5",
        }
    # Default: "cutout" (Direction A)
    return {
        "bg_sky": PALETTE["charcoal_deep"],
        "far_cavern": PALETTE["teal_deep"],
        "mid_rock": PALETTE["parchment_warm"],
        "mid_rock_dark": PALETTE["parchment_shadow"],
        "fg_rock": PALETTE["charcoal_slate"],
        "floor": PALETTE["parchment_dark"],
        "door_stone": PALETTE["parchment_light"],
        "shaft_fill": PALETTE["teal_mid"],
        "teal_accent": PALETTE["teal_mid"],
        "terra_accent": PALETTE["terracotta_base"],
        "ochre_accent": PALETTE["ochre_base"],
        "ink": ink,
        "stroke_w": "2.8",
    }


def _stylize_env_layer(
    rgba: Image.Image,
    style_mode: str,
    seed: int,
    cast_shadow: bool = True,
    shadow_offset: Tuple[int, int] = (10, 12),
) -> Image.Image:
    if style_mode == "cutout":
        out = apply_paper_stock_grain(rgba, strength=14.5, seed=seed, laid_lines=True)
        if cast_shadow:
            out = add_cutout_bevel_and_shadow(
                out,
                bevel_px=2,
                shadow_offset=shadow_offset,
                shadow_blur=7.5,
                shadow_opacity=0.48,
            )
        return out
    if style_mode == "engraving":
        return apply_paper_stock_grain(rgba, strength=10.5, seed=seed + 30, laid_lines=True)
    # diorama
    out = apply_paper_stock_grain(rgba, strength=11.5, seed=seed + 60, laid_lines=False)
    if cast_shadow:
        out = apply_screenprint_misregistration(out, offset_px=(3, -2), tint_hex=PALETTE["teal_verdigris"], opacity=0.24)
        out = add_cutout_bevel_and_shadow(
            out,
            bevel_px=1,
            shadow_offset=(13, 15),
            shadow_blur=9.5,
            shadow_opacity=0.56,
        )
    return out


# ---------------------------------------------------------------------------
# SHOT 1 ASSETS: Subterranean Threshold & Rolling the Circular Stone Door
# ---------------------------------------------------------------------------
@lru_cache(maxsize=12)
def build_shot1_layers(style_mode: str) -> Dict[str, Image.Image]:
    t = _style_tokens(style_mode)
    ink = t["ink"]
    sw = t["stroke_w"]
    is_eng = style_mode == "engraving"

    # Layer 0: Deep Cavern Backing + Distant Subterranean Arches & Storage Amphorae
    bg_pat = "url(#crosshatch_heavy)" if is_eng else ("url(#halftone_dark)" if style_mode == "diorama" else "url(#tuff_strata)")
    svg_bg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{t['bg_sky']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{bg_pat}" opacity="{0.65 if is_eng else 0.35}"/>
      <!-- Distant subterranean gallery arches visible through threshold -->
      <path d="M 760 995 L 760 620 C 760 470, 1220 470, 1220 620 L 1220 995 Z"
            fill="{t['far_cavern']}" stroke="{ink}" stroke-width="{sw}"/>
      <path d="M 760 995 L 760 620 C 760 470, 1220 470, 1220 620 L 1220 995 Z"
            fill="{'url(#crosshatch)' if is_eng else 'url(#hatch30)'}" opacity="0.58"/>
      <!-- Recessed steps & distant arched niche -->
      <path d="M 885 960 L 885 700 C 885 620, 1065 620, 1065 700 L 1065 960 Z"
            fill="{PALETTE['parchment_ivory'] if is_eng else PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="2.2"/>
      {f'<path d="M 885 960 L 885 700 C 885 620, 1065 620, 1065 700 L 1065 960 Z" fill="url(#crosshatch_heavy)"/>' if is_eng else ''}
      <circle cx="975" cy="740" r="95" fill="{'url(#ochre_wash)' if is_eng else 'url(#lamp_glow)'}" opacity="0.65"/>
      <!-- Carved stone steps receding into gallery -->
      <rect x="855" y="950" width="240" height="16" fill="{t['mid_rock_dark']}" stroke="{ink}" stroke-width="2"/>
      <rect x="875" y="932" width="200" height="18" fill="{t['mid_rock_dark']}" stroke="{ink}" stroke-width="2"/>
      <rect x="895" y="915" width="160" height="17" fill="{t['mid_rock_dark']}" stroke="{ink}" stroke-width="2"/>
    </svg>"""
    l0_bg = _stylize_env_layer(svg_to_rgba(svg_bg, PLATE_W, PLATE_H), style_mode, seed=11, cast_shadow=False)

    # Layer 1: Midground Carved Volcanic-Tuff Threshold Wall (with punched-out arched doorway at x=875..1165)
    wall_pat = "url(#hatch30)" if is_eng else "url(#tuff_strata)"
    amphora_col = PALETTE["parchment_warm"] if is_eng else PALETTE["terracotta_base"]
    svg_mid = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <!-- Main carved tuff wall with arched passage cutout via evenodd fill-rule -->
      <path fill-rule="evenodd"
            d="M 0 0 H {PLATE_W} V 1010 H 0 Z
               M 880 992 L 880 650 C 880 510, 1160 510, 1160 650 L 1160 992 Z"
            fill="{t['mid_rock']}" stroke="{ink}" stroke-width="{sw}"/>
      <path fill-rule="evenodd"
            d="M 0 0 H {PLATE_W} V 1010 H 0 Z
               M 880 992 L 880 650 C 880 510, 1160 510, 1160 650 L 1160 992 Z"
            fill="{wall_pat}" opacity="0.68"/>
      <!-- Chiselled arch voussoir stone blocks -->
      <path d="M 852 992 L 852 645 C 852 476, 1188 476, 1188 645 L 1188 992"
            fill="none" stroke="{ink}" stroke-width="3.2"/>
      <!-- Wall storage niche on right with wine/grain amphorae -->
      <path d="M 1640 820 L 1640 640 C 1640 575, 1830 575, 1830 640 L 1830 820 Z"
            fill="{t['mid_rock_dark']}" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 1640 820 L 1640 640 C 1640 575, 1830 575, 1830 640 L 1830 820 Z"
            fill="url(#crosshatch)" opacity="0.55"/>
      <!-- Two Cappadocian amphorae in niche -->
      <path d="M 1695 818 C 1672 785, 1674 735, 1694 716 L 1694 694 L 1716 694 L 1716 716 C 1736 735, 1738 785, 1715 818 Z"
            fill="{amphora_col}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 1768 818 C 1750 790, 1752 748, 1768 732 L 1768 714 L 1786 714 L 1786 732 C 1802 748, 1804 790, 1786 818 Z"
            fill="{PALETTE['ochre_base'] if not is_eng else PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Hanging iron bracket & bronze oil lamp at x=730, y=545 -->
      <path d="M 650 520 L 745 520 L 735 560" fill="none" stroke="{ink}" stroke-width="4.0" stroke-linecap="round"/>
      <circle cx="742" cy="575" r="145" fill="{'url(#ochre_wash)' if is_eng else 'url(#lamp_glow)'}"/>
      <path d="M 718 575 C 722 594, 756 594, 766 577 L 776 571 L 758 571 Z"
            fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.5"/>
      <path d="M 768 570 C 763 556, 770 546, 773 538 C 778 548, 780 559, 774 570 Z"
            fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="1.6"/>
      <!-- Carved stone floor slab & recessed rolling groove -->
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="{t['floor']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="{wall_pat}" opacity="0.52"/>
      <rect x="835" y="986" width="760" height="18" rx="4" fill="{PALETTE['charcoal_ink']}" opacity="{0.45 if is_eng else 0.78}"/>
    </svg>"""
    l1_mid = _stylize_env_layer(svg_to_rgba(svg_mid, PLATE_W, PLATE_H), style_mode, seed=12, cast_shadow=True, shadow_offset=(9, 11))

    # Rolling Circular Millstone Door Sprite (560x560 canvas, radius R = 236)
    door_size = 560
    svg_door = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{door_size}" height="{door_size}" viewBox="0 0 {door_size} {door_size}">
      {svg_shared_defs(style_mode)}
      <!-- Hand-hewn 16-sided polygonal-circular volcanic tuff millstone disc with central spy-hole -->
      <path fill-rule="evenodd"
            d="M 280 42
               C 348 40, 412 68, 454 114
               C 496 160, 520 218, 518 282
               C 516 348, 490 410, 444 452
               C 398 494, 340 518, 278 518
               C 212 518, 152 490, 108 444
               C 64 398, 42 340, 42 278
               C 42 214, 68 154, 114 110
               C 160 66, 216 44, 280 42 Z
               M 280 248 A 32 32 0 1 0 280 312 A 32 32 0 1 0 280 248 Z"
            fill="{t['door_stone']}" stroke="{ink}" stroke-width="3.6"/>
      <path fill-rule="evenodd"
            d="M 280 42
               C 348 40, 412 68, 454 114
               C 496 160, 520 218, 518 282
               C 516 348, 490 410, 444 452
               C 398 494, 340 518, 278 518
               C 212 518, 152 490, 108 444
               C 64 398, 42 340, 42 278
               C 42 214, 68 154, 114 110
               C 160 66, 216 44, 280 42 Z
               M 280 248 A 32 32 0 1 0 280 312 A 32 32 0 1 0 280 248 Z"
            fill="{'url(#hatch30)' if is_eng else 'url(#tuff_strata)'}" opacity="0.62"/>
      <!-- Radial dressed-stone chisel rings & mason marks (make rotation unmistakably visible!) -->
      <circle cx="280" cy="280" r="192" fill="none" stroke="{ink}" stroke-width="2.0" stroke-dasharray="22 14" opacity="0.65"/>
      <circle cx="280" cy="280" r="118" fill="none" stroke="{ink}" stroke-width="1.8" stroke-dasharray="14 18" opacity="0.55"/>
      <circle cx="280" cy="280" r="44" fill="none" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 280 56 L 280 96 M 498 280 L 458 280 M 280 504 L 280 464 M 62 280 L 102 280
               M 432 128 L 404 156 M 128 432 L 156 404 M 432 432 L 404 404 M 128 128 L 156 156"
            stroke="{ink}" stroke-width="2.8" stroke-linecap="round" opacity="0.72"/>
    </svg>"""
    door_spr = _stylize_env_layer(svg_to_rgba(svg_door, door_size, door_size), style_mode, seed=13, cast_shadow=True, shadow_offset=(8, 10))

    # Layer 4: Foreground Proscenium Cut-Rock Overhang & Side Pillars (high parallax depth!)
    fg_fill = PALETTE["parchment_warm"] if is_eng else t["fg_rock"]
    fg_pat = "url(#crosshatch_heavy)" if is_eng else "url(#tuff_strata)"
    svg_fg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <!-- Left rock pillar, top cavern ceiling arch & right rock pillar -->
      <path d="M 0 0 H {PLATE_W} V 1350 H 2120
               C 2090 1050, 2085 680, 2040 340
               C 1820 215, 1480 185, 1200 190
               C 900 185, 560 220, 345 355
               C 305 680, 295 1040, 265 1350 H 0 Z"
            fill="{fg_fill}" stroke="{ink}" stroke-width="3.6"/>
      <path d="M 0 0 H {PLATE_W} V 1350 H 2120
               C 2090 1050, 2085 680, 2040 340
               C 1820 215, 1480 185, 1200 190
               C 900 185, 560 220, 345 355
               C 305 680, 295 1040, 265 1350 H 0 Z"
            fill="{fg_pat}" opacity="{0.78 if is_eng else 0.45}"/>
    </svg>"""
    l4_fg = _stylize_env_layer(svg_to_rgba(svg_fg, PLATE_W, PLATE_H), style_mode, seed=14, cast_shadow=True, shadow_offset=(14, 16))

    return {"bg": l0_bg, "mid": l1_mid, "door": door_spr, "fg": l4_fg}


# ---------------------------------------------------------------------------
# SHOT 2 ASSETS: Museum-Exhibit Architectural Cutaway Explanation
# ---------------------------------------------------------------------------
@lru_cache(maxsize=12)
def build_shot2_layers(style_mode: str) -> Dict[str, Image.Image]:
    t = _style_tokens(style_mode)
    ink = t["ink"]
    is_eng = style_mode == "engraving"

    rock_outer = (
        PALETTE["parchment_ivory"]
        if is_eng
        else (PALETTE["parchment_base"] if style_mode == "cutout" else PALETTE["teal_deep"])
    )
    rock_strata_fill = PALETTE["parchment_light"] if is_eng else PALETTE["parchment_warm"]
    cavity_bg = (
        PALETTE["parchment_ivory"]
        if is_eng
        else (PALETTE["charcoal_deep"] if style_mode == "cutout" else "#12181D")
    )
    shaft_col = PALETTE["parchment_ivory"] if is_eng else (PALETTE["teal_mid"] if style_mode == "cutout" else PALETTE["terracotta_deep"])

    # Layer 0: Deep Excavated Cavities (Ventilation Shaft + Choke Tunnel + Defender Chamber)
    svg_cav = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{cavity_bg}"/>
      {f'<rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#crosshatch)" opacity="0.35"/>' if is_eng else ''}
      <!-- Vertical 55m Ventilation Shaft channel (x=360..515) tinted Verdigris Teal -->
      <rect x="355" y="120" width="165" height="1110" fill="{shaft_col}" opacity="{0.22 if is_eng else 0.72}"/>
      <!-- Warm oil-lamp glow inside spacious Defender's Chamber on right (x=1470..2040) -->
      <circle cx="1760" cy="760" r="290" fill="{'url(#ochre_wash)' if is_eng else 'url(#lamp_glow)'}" opacity="0.85"/>
    </svg>"""
    l0_cav = _stylize_env_layer(svg_to_rgba(svg_cav, PLATE_W, PLATE_H), style_mode, seed=21, cast_shadow=False)

    # Layer 1: Museum Cross-Section Earth & Volcanic Tuff Rock Cutaway Mass
    # Carved voids:
    #  1) Surface Cappadocian terrain & small stone house at y=160..240
    #  2) Vertical Ventilation Shaft: x=375..500, y=220..1210
    #  3) Upper Level I storage room: x=500..940, y=350..520
    #  4) Single-File Choke-Point Corridor (LOW CEILING 0.65m x 1.55m!): x=500..1385, y=790..955
    #  5) Recessed Stone-Door Slot: x=1385..1465, y=625..980
    #  6) Defender's Tall Chamber: x=1465..2030, y=580..955
    svg_cut = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <!-- Sky strip above surface -->
      <rect x="0" y="0" width="{PLATE_W}" height="235" fill="{PALETTE['parchment_ivory'] if is_eng else PALETTE['parchment_light']}"/>
      <!-- Surface Anatolian village silhouettes & volcanic cones -->
      <path d="M 180 235 L 270 155 L 355 235 Z M 1780 235 L 1890 140 L 2010 235 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.2"/>
      <rect x="640" y="180" width="95" height="55" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.4"/>
      <polygon points="632,180 688,150 743,180" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.2"/>
      <!-- Surface Wellhead Collar over 55m Shaft -->
      <rect x="362" y="198" width="152" height="37" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.8"/>

      <!-- Main Cross-Sectional Volcanic Tuff Cutaway Slab (evenodd punched rooms!) -->
      <path fill-rule="evenodd"
            d="M 0 235 H {PLATE_W} V {PLATE_H} H 0 Z
               M 378 235 H 498 V 1200 H 378 Z
               M 498 370 H 920 C 950 370, 965 400, 965 445 V 525 H 498 Z
               M 498 785 H 1392 V 955 H 498 Z
               M 1392 615 H 1468 V 982 H 1392 Z
               M 1468 585 C 1468 545, 2020 545, 2020 585 V 955 H 1468 Z"
            fill="{rock_outer}" stroke="{ink}" stroke-width="3.6"/>
      <path fill-rule="evenodd"
            d="M 0 235 H {PLATE_W} V {PLATE_H} H 0 Z
               M 378 235 H 498 V 1200 H 378 Z
               M 498 370 H 920 C 950 370, 965 400, 965 445 V 525 H 498 Z
               M 498 785 H 1392 V 955 H 498 Z
               M 1392 615 H 1468 V 982 H 1392 Z
               M 1468 585 C 1468 545, 2020 545, 2020 585 V 955 H 1468 Z"
            fill="{'url(#hatch30)' if is_eng else 'url(#tuff_strata)'}" opacity="0.72"/>

      <!-- Geological horizontal strata bands across rock mass -->
      <path d="M 80 610 Q 220 622, 378 608 M 965 460 Q 1350 445, 2280 468 M 498 1085 Q 1280 1105, 2280 1078"
            fill="none" stroke="{ink}" stroke-width="1.8" stroke-dasharray="14 8" opacity="0.48"/>

      <!-- Upper Level I Storage Amphorae & Grain Sacks -->
      <ellipse cx="620" cy="495" rx="24" ry="30" fill="{PALETTE['terracotta_base'] if not is_eng else rock_strata_fill}" stroke="{ink}" stroke-width="2.2"/>
      <ellipse cx="678" cy="498" rx="22" ry="27" fill="{PALETTE['ochre_base'] if not is_eng else rock_strata_fill}" stroke="{ink}" stroke-width="2.2"/>
      <ellipse cx="735" cy="495" rx="25" ry="30" fill="{PALETTE['terracotta_base'] if not is_eng else rock_strata_fill}" stroke="{ink}" stroke-width="2.2"/>

      <!-- Seated Ø 1.65m Circular Stone Door Cross-Section in Slot (x=1396..1464, y=628..976) -->
      <rect x="1402" y="632" width="56" height="344" rx="18"
            fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <!-- Central peephole channel through disc cross-section -->
      <rect x="1400" y="772" width="60" height="20" fill="{cavity_bg}" stroke="{ink}" stroke-width="2.0"/>
      <!-- Diagonal oak timber brace wedging stone door from defender's side -->
      <line x1="1458" y1="815" x2="1575" y2="952" stroke="{PALETTE['ochre_umber'] if not is_eng else ink}" stroke-width="10" stroke-linecap="round"/>
      <line x1="1458" y1="815" x2="1575" y2="952" stroke="{ink}" stroke-width="2.5" stroke-linecap="round"/>
    </svg>"""
    l1_cut = _stylize_env_layer(svg_to_rgba(svg_cut, PLATE_W, PLATE_H), style_mode, seed=22, cast_shadow=True, shadow_offset=(8, 10))

    # Stooped single-file intruder trio built from our full illustrated modular character rig!
    queue_spr = Image.new("RGBA", (650, 215), (0, 0, 0, 0))
    raider_outfits = ["provisioner_teal", "courier_ochre_slate", "keeper_terracotta"]
    for r_idx, r_outfit in enumerate(raider_outfits):
        r_pose = CharacterPose(
            **{
                **POSE_LIBRARY["stooped_raider"].__dict__,
                "outfit": r_outfit,
                "torso_lean": 46.0 + r_idx * 3.0,
            }
        )
        r_img = render_character_sprite(r_pose, style_mode=style_mode, height_px=235)
        queue_spr.alpha_composite(r_img, (25 + r_idx * 185, -18))

    return {"cav": l0_cav, "cut": l1_cut, "queue": queue_spr}


# ---------------------------------------------------------------------------
# SHOT 3 ASSETS: Outer Reception Corridor & "No Obvious Place to Leave a Parcel"
# ---------------------------------------------------------------------------
@lru_cache(maxsize=12)
def build_shot3_layers(style_mode: str) -> Dict[str, Image.Image]:
    t = _style_tokens(style_mode)
    ink = t["ink"]
    sw = t["stroke_w"]
    is_eng = style_mode == "engraving"
    wall_pat = "url(#hatch30)" if is_eng else "url(#tuff_strata)"

    # Layer 0/1: Outer Subterranean Approach Corridor Blocked by Sealed Massive Circular Stone Boulder
    plaque_bg = PALETTE["parchment_ivory"]
    svg_corridor = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs(style_mode)}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{t['mid_rock']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{wall_pat}" opacity="0.68"/>

      <!-- Recessed arched rock doorframe holding the sealed 500-kg Circular Millstone -->
      <path d="M 1110 990 L 1110 615 C 1110 420, 1690 420, 1690 615 L 1690 990 Z"
            fill="{PALETTE['charcoal_ink'] if not is_eng else PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="4.0"/>
      {f'<path d="M 1110 990 L 1110 615 C 1110 420, 1690 420, 1690 615 L 1690 990 Z" fill="url(#crosshatch_heavy)"/>' if is_eng else ''}

      <!-- Massive Sealed Circular Millstone Boulder filling doorway (cx=1400, cy=735, R=262) -->
      <circle cx="1400" cy="735" r="262" fill="{t['door_stone']}" stroke="{ink}" stroke-width="4.2"/>
      <circle cx="1400" cy="735" r="262" fill="{'url(#hatch30)' if is_eng else 'url(#tuff_strata)'}" opacity="0.62"/>
      <circle cx="1400" cy="735" r="210" fill="none" stroke="{ink}" stroke-width="2.2" stroke-dasharray="24 14" opacity="0.65"/>
      <circle cx="1400" cy="735" r="130" fill="none" stroke="{ink}" stroke-width="1.8" stroke-dasharray="14 18" opacity="0.52"/>
      <path d="M 1400 490 L 1400 532 M 1645 735 L 1603 735 M 1400 980 L 1400 938 M 1155 735 L 1197 735
               M 1572 563 L 1542 593 M 1228 907 L 1258 877 M 1572 907 L 1542 877 M 1228 563 L 1258 593"
            stroke="{ink}" stroke-width="2.8" stroke-linecap="round" opacity="0.68"/>
      <!-- Dark central 12cm spy-hole cavity at (1400, 720, r=36) -->
      <circle cx="1400" cy="720" r="46" fill="none" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="1400" cy="720" r="36" fill="#14171A" stroke="{ink}" stroke-width="3.4"/>

      <!-- Crooked 'RECEPTION' Plaque & Hanging Knocking-Pebble on String (Subtle Visual Joke!) -->
      <g transform="translate(955, 610) rotate(-3.5)">
        <line x1="78" y1="-32" x2="22" y2="0" stroke="{ink}" stroke-width="2.2"/>
        <line x1="78" y1="-32" x2="134" y2="0" stroke="{ink}" stroke-width="2.2"/>
        <circle cx="78" cy="-32" r="4.5" fill="{ink}"/>
        <rect x="0" y="0" width="156" height="68" rx="4" fill="{plaque_bg}" stroke="{ink}" stroke-width="2.8"/>
        <rect x="6" y="6" width="144" height="56" fill="none" stroke="{ink}" stroke-width="1.2"/>
        <!-- Tiny knocking pebble dangling from hemp string below plaque -->
        <line x1="78" y1="68" x2="78" y2="112" stroke="{ink}" stroke-width="2.0"/>
        <ellipse cx="78" cy="118" rx="9" ry="7" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.2"/>
      </g>

      <!-- Warm flickering wall sconce on left wall -->
      <circle cx="620" cy="545" r="155" fill="{'url(#ochre_wash)' if is_eng else 'url(#lamp_glow)'}"/>
      <path d="M 555 520 L 625 520 L 618 552" fill="none" stroke="{ink}" stroke-width="3.8"/>
      <path d="M 602 562 C 606 578, 634 578, 642 564 L 650 559 L 634 559 Z"
            fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 644 558 C 640 546, 646 537, 648 530 C 652 538, 654 548, 649 558 Z"
            fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="1.5"/>

      <!-- Stone Corridor Floor -->
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="{t['floor']}" stroke="{ink}" stroke-width="3.4"/>
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="{wall_pat}" opacity="0.52"/>
    </svg>"""
    l1_corr = _stylize_env_layer(svg_to_rgba(svg_corridor, PLATE_W, PLATE_H), style_mode, seed=31, cast_shadow=False)
    # Stamp crisp IBM Plex Mono text onto the crooked RECEPTION plaque
    draw_c = ImageDraw.Draw(l1_corr)
    f_plaque = load_archive_font("mono_medium", 18)
    f_sub = load_archive_font("mono_regular", 12)
    draw_c.text((974, 622), "RECEPTION", fill=hex_to_rgb(ink), font=f_plaque)
    draw_c.text((968, 646), "KNOCK WITH ROCK ->", fill=hex_to_rgb(PALETTE["terracotta_deep"]), font=f_sub)

    # Standalone Parcel Sprite (placed on floor once Courier sets it down at t >= 26.45s!)
    box_fill = PALETTE["parchment_warm"] if not is_eng else PALETTE["parchment_ivory"]
    svg_parcel = f"""<svg xmlns="http://www.w3.org/2000/svg" width="130" height="96" viewBox="0 0 130 96">
      {svg_shared_defs(style_mode)}
      <ellipse cx="65" cy="84" rx="48" ry="8" fill="#14171A" opacity="0.38"/>
      <rect x="22" y="20" width="86" height="62" rx="4" fill="{box_fill}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="22" y="20" width="86" height="62" rx="4" fill="url(#hatch_light)" opacity="0.42"/>
      <line x1="65" y1="20" x2="65" y2="82" stroke="{ink}" stroke-width="2.6"/>
      <line x1="22" y1="51" x2="108" y2="51" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 65 20 C 52 6, 44 14, 65 20 C 86 14, 78 6, 65 20" fill="none" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="65" cy="51" r="11" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.2"/>
    </svg>"""
    parcel_spr = _stylize_env_layer(svg_to_rgba(svg_parcel, 130, 96), style_mode, seed=32, cast_shadow=True, shadow_offset=(4, 5))

    # Reuse foreground proscenium from Shot 1 for cohesive subterranean framing
    fg_spr = build_shot1_layers(style_mode)["fg"]
    return {"corridor": l1_corr, "parcel": parcel_spr, "fg": fg_spr}


# ---------------------------------------------------------------------------
# PARALLAX CAMERA & STYLE FINISHING HELPERS
# ---------------------------------------------------------------------------
def _crop_parallax_layer(
    plate: Image.Image,
    cam_x: float,
    cam_y: float,
    parallax: float,
    zoom: float = 1.0,
) -> Image.Image:
    """Sample a 1920x1080 window from a 2400x1350 plate with deterministic sub-pixel affine transform."""
    base_cx = PLATE_W * 0.5 + cam_x * parallax
    base_cy = PLATE_H * 0.5 + cam_y * parallax
    eff_zoom = 1.0 + (zoom - 1.0) * (0.45 + 0.55 * parallax)
    win_w = OUT_W / eff_zoom
    win_h = OUT_H / eff_zoom
    x0 = max(0.0, min(PLATE_W - win_w, base_cx - win_w * 0.5))
    y0 = max(0.0, min(PLATE_H - win_h, base_cy - win_h * 0.5))
    scale_x = win_w / OUT_W
    scale_y = win_h / OUT_H
    return plate.transform(
        (OUT_W, OUT_H),
        Image.Transform.AFFINE,
        (scale_x, 0.0, x0, 0.0, scale_y, y0),
        resample=Image.Resampling.BILINEAR,
    )


def _world_to_screen(
    wx: float,
    wy: float,
    cam_x: float,
    cam_y: float,
    parallax: float,
    zoom: float = 1.0,
) -> Tuple[int, int, float]:
    base_cx = PLATE_W * 0.5 + cam_x * parallax
    base_cy = PLATE_H * 0.5 + cam_y * parallax
    eff_zoom = 1.0 + (zoom - 1.0) * (0.45 + 0.55 * parallax)
    win_w = OUT_W / eff_zoom
    win_h = OUT_H / eff_zoom
    x0 = max(0.0, min(PLATE_W - win_w, base_cx - win_w * 0.5))
    y0 = max(0.0, min(PLATE_H - win_h, base_cy - win_h * 0.5))
    sx = int(round((wx - x0) * eff_zoom))
    sy = int(round((wy - y0) * eff_zoom))
    return sx, sy, eff_zoom


@lru_cache(maxsize=4)
def _style_frame_chrome(style_mode: str) -> Image.Image:
    """Build permanent style-specific outer border chrome (Copperplate margin for B, Wooden Shadowbox for C)."""
    chrome = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(chrome)
    ink = hex_to_rgb(PALETTE["charcoal_ink"])

    if style_mode == "engraving":
        # Classic antique copperplate print margin & plate inscription
        ivory = (*hex_to_rgb(PALETTE["parchment_ivory"]), 255)
        m = 28
        d.rectangle([0, 0, OUT_W, m], fill=ivory)
        d.rectangle([0, OUT_H - 40, OUT_W, OUT_H], fill=ivory)
        d.rectangle([0, 0, m, OUT_H], fill=ivory)
        d.rectangle([OUT_W - m, 0, OUT_W, OUT_H], fill=ivory)
        d.rectangle([m, m, OUT_W - m, OUT_H - 40], outline=ink, width=3)
        d.rectangle([m + 6, m + 6, OUT_W - m - 6, OUT_H - 46], outline=ink, width=1)
        f_plate = load_archive_font("mono_medium", 14)
        d.text(
            (m + 10, OUT_H - 30),
            "TABULA V  ·  DERINKUYU ARCHITECTURA SUBTERRANEA  ·  SELECTIVE COPPERPLATE EDITION",
            fill=ink,
            font=f_plate,
        )
        d.text((OUT_W - 295, OUT_H - 30), "HUMANS, APPARENTLY ARCHIVE", fill=hex_to_rgb(PALETTE["terracotta_deep"]), font=f_plate)
        chrome = Image.alpha_composite(build_vignette_mask(OUT_W, OUT_H, strength=0.18, tint_hex=PALETTE["parchment_dark"]), chrome)
    elif style_mode == "diorama":
        # Volumetric upper-left warm stage spotlight cone + physical shadowbox cabinet bezel
        spot = np.zeros((OUT_H, OUT_W, 4), dtype=np.uint8)
        yy = np.linspace(0.0, 1.0, OUT_H, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, OUT_W, dtype=np.float32)[None, :]
        # Diagonal stage light beam from (0.18, -0.1) toward (0.58, 0.85)
        beam_dist = np.abs((xx - 0.18) * 0.82 - (yy + 0.08) * 0.44)
        cone_w = 0.16 + yy * 0.34
        cone = np.clip(1.0 - (beam_dist / cone_w) ** 2, 0.0, 1.0) * (1.0 - yy * 0.42)
        ochre_rgb = hex_to_rgb(PALETTE["ochre_glow"])
        spot[:, :, 0] = ochre_rgb[0]
        spot[:, :, 1] = ochre_rgb[1]
        spot[:, :, 2] = ochre_rgb[2]
        spot[:, :, 3] = (cone * 42.0).astype(np.uint8)
        chrome = Image.alpha_composite(Image.fromarray(spot, mode="RGBA"), build_vignette_mask(OUT_W, OUT_H, strength=0.45, tint_hex="#0E1417"))
        d = ImageDraw.Draw(chrome)
        # Beveled dark charcoal miniature theater shadowbox frame + brass museum plaque
        bw = 22
        box_col = (*hex_to_rgb("#15191D"), 255)
        d.rectangle([0, 0, OUT_W, bw], fill=box_col)
        d.rectangle([0, OUT_H - bw - 8, OUT_W, OUT_H], fill=box_col)
        d.rectangle([0, 0, bw, OUT_H], fill=box_col)
        d.rectangle([OUT_W - bw, 0, OUT_W, OUT_H], fill=box_col)
        d.rectangle([bw, bw, OUT_W - bw, OUT_H - bw - 8], outline=hex_to_rgb(PALETTE["ochre_deep"]), width=2)
        # Brass diorama plaque at bottom center
        px0, px1 = OUT_W // 2 - 220, OUT_W // 2 + 220
        d.rectangle([px0, OUT_H - 32, px1, OUT_H - 4], fill=hex_to_rgb(PALETTE["ochre_base"]), outline=ink, width=2)
        f_brass = load_archive_font("mono_medium", 13)
        d.text((px0 + 26, OUT_H - 26), "DIORAMA CASE 05 · DERINKUYU DEFENSIVE THRESHOLD", fill=ink, font=f_brass)
    else:
        # Cutout (A): warm shadowbox vignette
        chrome = build_vignette_mask(OUT_W, OUT_H, strength=0.32, tint_hex="#15181B")

    return chrome


# ---------------------------------------------------------------------------
# FRAME-ACCURATE 24 FPS RENDERER ACROSS SHOTS 1, 2, AND 3
# ---------------------------------------------------------------------------
def render_v6_frame(frame_idx: int, style_mode: str = "cutout") -> Image.Image:
    """Deterministically render frame `frame_idx` (0..695) at native 1920x1080 @ 24 fps."""
    t_sec = frame_idx / float(FPS)

    # =======================================================================
    # SHOT 1 (0.00s .. 11.80s, Frames 0..282): Rolling the Circular Stone Door
    # =======================================================================
    if frame_idx < 283:
        layers = build_shot1_layers(style_mode)
        # Camera hold (0..2.0s) -> gentle cosine push/pan left as door rolls (2.0..10.2s) -> settle hold (10.2..11.8s)
        if t_sec < 2.0:
            u_cam = 0.0
        elif t_sec < 10.2:
            u_cam = cosine_ease((t_sec - 2.0) / 8.2)
        else:
            u_cam = 1.0

        cam_x = 55.0 - 95.0 * u_cam
        cam_y = 10.0 - 18.0 * u_cam
        zoom = 1.02 + (0.09 if style_mode == "diorama" else 0.06) * u_cam

        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.28, zoom=zoom)
        mid_view = _crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.82, zoom=zoom)
        canvas.alpha_composite(mid_view)

        # Rolling Stone Door kinematics: starts open at wx=1310, rolls smoothly to sealed wx=1020 during 5.35..10.35s
        if t_sec < 5.35:
            u_roll = 0.0
        elif t_sec < 10.35:
            # 3-heave articulated stone-rolling curve (convincing heavy mass inertia!)
            raw = (t_sec - 5.35) / 5.0
            heave_ripple = 0.025 * math.sin(raw * 3.0 * 2.0 * math.pi) * (1.0 - raw)
            u_roll = max(0.0, min(1.0, cosine_ease(raw) + heave_ripple))
        else:
            u_roll = 1.0

        door_wx = 1310.0 - 290.0 * u_roll
        door_wy = 762.0  # Radius 238 sits cleanly in floor groove at y=992!
        rot_deg = (290.0 * u_roll / 238.0) * (180.0 / math.pi)  # Counter-clockwise roll in PIL rotate(+deg)!

        door_rot = layers["door"].rotate(rot_deg, resample=Image.Resampling.BILINEAR)
        dsx, dsy, dzoom = _world_to_screen(door_wx, door_wy, cam_x, cam_y, parallax=0.88, zoom=zoom)
        dw = int(round(door_rot.width * dzoom))
        dh = int(round(door_rot.height * dzoom))
        door_scaled = door_rot.resize((dw, dh), Image.Resampling.BILINEAR)
        canvas.alpha_composite(door_scaled, (dsx - dw // 2, dsy - dh // 2))

        # Character Keyframe Animation: Keeper Nikephoros
        if t_sec < 2.1:
            pose = POSE_LIBRARY["idle_lantern"]
            keeper_wx = 1565.0
        elif t_sec < 4.5:
            u_step = (t_sec - 2.1) / 2.4
            pose = lerp_pose(POSE_LIBRARY["idle_lantern"], POSE_LIBRARY["brace_boulder"], u_step)
            keeper_wx = 1565.0 - (1565.0 - (door_wx + 225.0)) * cosine_ease(u_step)
        elif t_sec < 5.35:
            u_ant = (t_sec - 4.5) / 0.85
            pose = lerp_pose(POSE_LIBRARY["brace_boulder"], POSE_LIBRARY["heave_roll_drive"], u_ant * 0.65)
            keeper_wx = door_wx + 224.0
        elif t_sec < 10.35:
            # 3 rhythmic leg/shoulder drives synchronized with heavy boulder roll
            phase = ((t_sec - 5.35) / 5.0 * 3.0) % 1.0
            cyc = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], POSE_LIBRARY["heave_roll_drive"], cyc)
            keeper_wx = door_wx + 222.0
        else:
            u_rel = min(1.0, (t_sec - 10.35) / 0.9)
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], POSE_LIBRARY["sealed_exhale"], u_rel)
            keeper_wx = door_wx + 246.0 * cosine_ease(u_rel) + 222.0 * (1.0 - cosine_ease(u_rel))

        ksx, ksy, kzoom = _world_to_screen(keeper_wx, 992.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
        base_kspr = render_character_sprite(pose, style_mode=style_mode, height_px=520)
        char_h = int(round(500 * kzoom))
        char_w = int(round(base_kspr.width * (char_h / 520.0)))
        kspr = base_kspr.resize((char_w, char_h), Image.Resampling.BILINEAR)
        # Plant boots cleanly at ksy (90% of sprite height)
        canvas.alpha_composite(kspr, (ksx - int(kspr.width * 0.24), ksy - int(char_h * 0.90)))

        # Subtle chalk/stone dust motes rising from floor track during roll (5.4..10.6s)
        if 5.4 <= t_sec <= 10.8:
            d_mote = ImageDraw.Draw(canvas)
            mote_alpha = int(165 * math.sin(min(1.0, (t_sec - 5.4) / 5.4) * math.pi))
            mote_rgb = hex_to_rgb(PALETTE["parchment_light"] if style_mode != "engraving" else PALETTE["charcoal_stone"])
            for mi in range(7):
                mx = dsx - 60 + mi * 22 + int(8 * math.sin(t_sec * 3.0 + mi))
                my = dsy + int(210 * dzoom) - int(((t_sec * 28 + mi * 13) % 38))
                r_m = 3 + (mi % 3)
                d_mote.ellipse([mx - r_m, my - r_m, mx + r_m, my + r_m], fill=(*mote_rgb, mote_alpha))

        fg_view = _crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.42, zoom=zoom)
        canvas.alpha_composite(fg_view)
        canvas.alpha_composite(_style_frame_chrome(style_mode))
        return canvas.convert("RGB")

    # =======================================================================
    # SHOT 2 (11.80s .. 21.33s, Frames 283..511): Museum Architectural Cutaway
    # =======================================================================
    if frame_idx < 512:
        layers = build_shot2_layers(style_mode)
        local_t = t_sec - 11.80  # 0.0 .. 9.53s
        if local_t < 1.6:
            u_pan = 0.0
        elif local_t < 7.9:
            u_pan = cosine_ease((local_t - 1.6) / 6.3)
        else:
            u_pan = 1.0

        # Gentle museum-case lateral scan from Ventilation/Choke-Point (-115) toward Sealed Door & Defender (+115)
        cam_x = -115.0 + 230.0 * u_pan
        cam_y = -15.0 + 30.0 * u_pan
        zoom = 1.03 + (0.06 if style_mode == "diorama" else 0.03) * math.sin(u_pan * math.pi)

        canvas = _crop_parallax_layer(layers["cav"], cam_x, cam_y, parallax=0.45, zoom=zoom)

        # Animated descending O2 air-current chevrons inside the 55m Ventilation Shaft (wx=438, wy=280..1120)
        d_air = ImageDraw.Draw(canvas)
        air_col = hex_to_rgb(PALETTE["teal_verdigris"] if style_mode != "engraving" else PALETTE["teal_deep"])
        for ai in range(7):
            wy_a = 290.0 + ((ai * 125.0 + local_t * 72.0) % 830.0)
            asx, asy, az = _world_to_screen(438.0, wy_a, cam_x, cam_y, parallax=0.85, zoom=zoom)
            aw = int(20 * az)
            ah = int(11 * az)
            d_air.line([(asx - aw, asy - ah), (asx, asy), (asx + aw, asy - ah)], fill=(*air_col, 225), width=3)

        # Stooped single-file unwanted visitors jammed in the 0.65m bottleneck corridor!
        shuf = 12.0 * math.sin(local_t * 2.1) if local_t < 6.5 else 0.0
        qsx, qsy, qz = _world_to_screen(740.0 + shuf, 760.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        qw, qh = int(round(650 * qz)), int(round(215 * qz))
        canvas.alpha_composite(layers["queue"].resize((qw, qh), Image.Resampling.BILINEAR), (qsx, qsy))

        # Defender Nikephoros standing comfortably upright in the spacious right-hand chamber!
        def_pose = POSE_LIBRARY["defender_cup"]
        dsx, dsy, dz = _world_to_screen(1720.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        base_dspr = render_character_sprite(def_pose, style_mode=style_mode, height_px=350)
        dh_px = int(round(335 * dz))
        dw_px = int(round(base_dspr.width * (dh_px / 350.0)))
        dspr = base_dspr.resize((dw_px, dh_px), Image.Resampling.BILINEAR)
        canvas.alpha_composite(dspr, (dsx - dspr.width // 2, dsy - int(dh_px * 0.90)))

        # Composite Cutaway Rock Slab over cavity
        cut_view = _crop_parallax_layer(layers["cut"], cam_x, cam_y, parallax=0.85, zoom=zoom)
        canvas.alpha_composite(cut_view)

        # Deterministic Museum Specimen Labels & Architectural Callout Calipers
        d_ov = ImageDraw.Draw(canvas)
        f_tag = load_archive_font("mono_medium", 16)
        f_sub = load_archive_font("sans_regular", 15)
        ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
        card_bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 238)
        teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
        terra_rgb = hex_to_rgb(PALETTE["terracotta_base"])

        # Top-left museum exhibit specimen header
        d_ov.rectangle([56, 48, 690, 108], fill=card_bg, outline=ink_rgb, width=2)
        d_ov.text((74, 56), "ARCHITECTURAL SECTION · LEVELS I–III (DERINKUYU)", fill=ink_rgb, font=f_tag)
        d_ov.text((74, 80), "55 m Ventilation Shaft  ·  0.65 m Choke Corridor  ·  Ø 1.65 m Stone Disc", fill=teal_rgb, font=f_sub)

        # Callout 1 (appears at 12.2s): Single-file choke-point dimension caliper
        if local_t >= 0.45:
            cx1, cy_top, _ = _world_to_screen(1020.0, 785.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            _, cy_bot, _ = _world_to_screen(1020.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            d_ov.line([(cx1, cy_top), (cx1, cy_bot)], fill=teal_rgb, width=3)
            d_ov.line([(cx1 - 14, cy_top), (cx1 + 14, cy_top)], fill=teal_rgb, width=3)
            d_ov.line([(cx1 - 14, cy_bot), (cx1 + 14, cy_bot)], fill=teal_rgb, width=3)
            d_ov.line([(cx1, cy_top - 4), (cx1 - 35, cy_top - 58)], fill=ink_rgb, width=2)
            bx, by = max(60, cx1 - 220), max(125, cy_top - 118)
            d_ov.rectangle([bx, by, bx + 395, by + 58], fill=card_bg, outline=ink_rgb, width=2)
            d_ov.text((bx + 14, by + 8), "CHOKE-POINT PASSAGE · 0.65 m WIDE", fill=terra_rgb, font=f_tag)
            d_ov.text((bx + 14, by + 31), "Forces single-file stooping approach", fill=ink_rgb, font=f_sub)

        # Callout 2 (appears at 16.8s): Recessed Rolling Stone Door & Comfortable Defender Chamber
        if local_t >= 5.0:
            sx2, sy2, _ = _world_to_screen(1430.0, 625.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            bx2, by2 = min(OUT_W - 445, max(500, sx2 - 90)), max(125, sy2 - 120)
            d_ov.line([(sx2, sy2), (bx2 + 60, by2 + 58)], fill=ink_rgb, width=2)
            d_ov.rectangle([bx2, by2, bx2 + 390, by2 + 58], fill=card_bg, outline=ink_rgb, width=2)
            d_ov.text((bx2 + 14, by2 + 8), "RECESSED MILLSTONE SLOT (~500 kg)", fill=teal_rgb, font=f_tag)
            d_ov.text((bx2 + 14, by2 + 31), "Queue capacity: 1 unwanted visitor", fill=ink_rgb, font=f_sub)

        canvas.alpha_composite(_style_frame_chrome(style_mode))
        return canvas.convert("RGB")

    # =======================================================================
    # SHOT 3 (21.33s .. 29.00s, Frames 512..695): Reception & Parcel Gag
    # =======================================================================
    layers = build_shot3_layers(style_mode)
    local_t = t_sec - 21.33  # 0.0 .. 7.67s
    u_push = cosine_ease(min(1.0, max(0.0, (local_t - 0.8) / 5.4)))
    cam_x = -35.0 + 48.0 * u_push
    cam_y = -6.0 + 12.0 * u_push
    zoom = 1.03 + (0.07 if style_mode == "diorama" else 0.045) * u_push

    canvas = _crop_parallax_layer(layers["corridor"], cam_x, cam_y, parallax=0.86, zoom=zoom)

    # Peephole Eye-Slide & Wooden Shutter Slam inside (wx=1400, wy=720)!
    psx, psy, pz = _world_to_screen(1400.0, 720.0, cam_x, cam_y, parallax=0.86, zoom=zoom)
    pr = int(round(32 * pz))
    d_peep = ImageDraw.Draw(canvas)
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])

    if local_t < 3.15:
        # Nikephoros's two weary eyes peer out of the dark stone spy-hole, glance down at parcel, blink!
        eye_dx = -4 if local_t < 1.4 else (-7 if local_t < 2.4 else -2)
        eye_dy = 0 if local_t < 1.4 else (4 if local_t < 2.2 else 0)
        blink = 2.65 <= local_t <= 2.85
        for ex_off in (-11, 11):
            ex = psx + int(ex_off * pz)
            ey = psy + int(eye_dy * pz)
            if blink:
                d_peep.line([(ex - 7, ey), (ex + 7, ey)], fill=hex_to_rgb(PALETTE["parchment_light"]), width=3)
            else:
                d_peep.ellipse([ex - 8, ey - 6, ex + 8, ey + 6], fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=1)
                d_peep.ellipse([ex + eye_dx - 3, ey - 3, ex + eye_dx + 3, ey + 3], fill=ink_rgb)
    else:
        # At 24.48s (right inside Candidate E's deadpan pause!), circular wooden peephole shutter slides shut!
        u_shut = min(1.0, (local_t - 3.15) / 0.30)
        shutter_col = hex_to_rgb(PALETTE["ochre_umber"] if style_mode != "engraving" else PALETTE["parchment_dark"])
        hole_d = 2 * pr
        shut_img = Image.new("RGBA", (hole_d, hole_d), (20, 23, 26, 255))
        sd = ImageDraw.Draw(shut_img)
        shut_h = int(round(hole_d * u_shut))
        sd.rectangle([0, 0, hole_d, shut_h], fill=(*shutter_col, 255))
        sd.line([(0, shut_h), (hole_d, shut_h)], fill=(*ink_rgb, 255), width=2)
        sd.ellipse([pr - 4, max(2, shut_h - 12), pr + 4, max(10, shut_h - 4)], fill=(*ink_rgb, 255))
        mask = Image.new("L", (hole_d, hole_d), 0)
        ImageDraw.Draw(mask).ellipse([1, 1, hole_d - 2, hole_d - 2], fill=255)
        canvas.paste(shut_img, (psx - pr, psy - pr), mask)
        d_peep.ellipse([psx - pr, psy - pr, psx + pr, psy + pr], outline=ink_rgb, width=3)

    # Cappadocian Courier Character Animation:
    # 0.0..4.05s: Stands waiting with parcel ('A rather unconventional reception area.')
    # 4.05..5.15s: Bends down to set parcel neatly on floor ('There was also no obvious place...')
    # 5.15..6.20s: Rises empty-handed into deadpan side-eye ('...to leave a parcel.')
    # 6.20..7.67s: Deadpan stationary hold while tiny parcel sits in front of 500-kg stone!
    parcel_on_floor = False
    if local_t < 4.05:
        c_pose = POSE_LIBRARY["courier_parcel_wait"]
    elif local_t < 5.15:
        u_down = (local_t - 4.05) / 1.10
        c_pose = lerp_pose(POSE_LIBRARY["courier_parcel_wait"], POSE_LIBRARY["courier_set_down"], u_down)
    elif local_t < 6.20:
        parcel_on_floor = True
        u_up = (local_t - 5.15) / 1.05
        # Stand up empty-handed
        down_empty = CharacterPose(**{**POSE_LIBRARY["courier_set_down"].__dict__, "prop_front": "none", "hand_front": "relaxed_hang"})
        c_pose = lerp_pose(down_empty, POSE_LIBRARY["courier_side_eye_empty"], u_up)
    else:
        parcel_on_floor = True
        c_pose = POSE_LIBRARY["courier_side_eye_empty"]

    if parcel_on_floor:
        bx, by, bz = _world_to_screen(1035.0, 992.0, cam_x, cam_y, parallax=0.90, zoom=zoom)
        pw, ph = int(round(130 * bz)), int(round(96 * bz))
        canvas.alpha_composite(layers["parcel"].resize((pw, ph), Image.Resampling.BILINEAR), (bx - pw // 2, by - int(ph * 0.86)))

    csx, csy, cz = _world_to_screen(835.0, 992.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
    base_cspr = render_character_sprite(c_pose, style_mode=style_mode, height_px=520)
    ch_px = int(round(505 * cz))
    cw_px = int(round(base_cspr.width * (ch_px / 520.0)))
    cspr = base_cspr.resize((cw_px, ch_px), Image.Resampling.BILINEAR)
    canvas.alpha_composite(cspr, (csx - int(cspr.width * 0.46), csy - int(ch_px * 0.90)))

    fg_view = _crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.42, zoom=zoom)
    canvas.alpha_composite(fg_view)
    canvas.alpha_composite(_style_frame_chrome(style_mode))
    return canvas.convert("RGB")
