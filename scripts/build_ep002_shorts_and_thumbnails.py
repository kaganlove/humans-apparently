#!/usr/bin/env python3
"""Episode 002 V2 — Stage E: Three High-Polish 1280x720 Storybook Thumbnails (+ 160px Mobile Proofs)
& Eight Upgraded Native Vertical 1080x1920 @ 24 fps Promotional Shorts.

V2 Upgrades:
- Bespoke high-contrast editorial thumbnails featuring a massive vector `EMU_01` 3/4 face, readable 3/4
  human expressions, rich layered paper textures & foreground wheat sheaves, clear visual conflict, and
  oversized mobile-verified `THE EMUS WON?` lettering.
- All 8 vertical `1080x1920` Shorts upgraded to V2 medium/close-up character scales, 3/4 acting rigs,
  `render_emu_legs_closeup`, `wheat_in_beak` close-ups, and rich storybook environments.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import subprocess
import sys
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, load_json, save_json  # noqa: E402
from src.editing.subtitles import wrap_caption_lines  # noqa: E402
from src.paper_archive.cinematography import build_foreground_frame_overlay  # noqa: E402
from src.paper_archive.ep002_assets import (  # noqa: E402
    EP002_PALETTE,
    build_ep002_environment,
    draw_minimal_label,
    render_australian_coat_of_arms,
    render_emu,
    render_emu_chick,
    render_emu_closeup_portrait,
    render_emu_legs_closeup,
    render_emu_wheat_head,
    render_ep002_human,
    render_rabbit,
)
from src.paper_archive.palette import hex_to_rgb, load_archive_font  # noqa: E402
from src.paper_archive.textures import (  # noqa: E402
    build_vignette_mask,
)

EP_DIR = PROJECT_ROOT / "episodes" / "ep002_great_emu_war"
SHORTS_DIR = EP_DIR / "shorts"
VW, VH = 1080, 1920
FPS = 24


def _ease(u: float) -> float:
    uc = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * uc)


def _alpha_paste_clipped(canvas: Image.Image, sprite: Image.Image, px: int, py: int) -> None:
    cw, ch = canvas.size
    sw, sh = sprite.size
    x0 = max(0, px)
    y0 = max(0, py)
    x1 = min(cw, px + sw)
    y1 = min(ch, py + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if x0 == px and y0 == py and x1 == px + sw and y1 == py + sh:
        canvas.alpha_composite(sprite, (px, py))
    else:
        canvas.alpha_composite(sprite.crop((x0 - px, y0 - py, x1 - px, y1 - py)), (x0, y0))


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    sw, sh = sprite.size
    px = int(round(foot_x - sw * 0.50))
    py = int(round(foot_y - sh * 0.935))
    _alpha_paste_clipped(canvas, sprite, px, py)


def _paste_human_eye_line(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    eye_y: float,
    seated: bool = False,
) -> None:
    sw, sh = sprite.size
    eye_frac = 0.362 if seated else 0.318
    px = int(round(cx - sw * 0.50))
    py = int(round(eye_y - sh * eye_frac))
    _alpha_paste_clipped(canvas, sprite, px, py)


def _paste_emu_closeup(
    canvas: Image.Image,
    sprite: Image.Image,
    head_cx: float,
    eye_y: float,
) -> None:
    sw, sh = sprite.size
    px = int(round(head_cx - sw * 0.50))
    py = int(round(eye_y - sh * 0.305))
    _alpha_paste_clipped(canvas, sprite, px, py)


# ===========================================================================
# HIGH-POLISH BESPOKE THUMBNAIL ARTWORK HELPERS (REQUIREMENT 7)
# ===========================================================================
def _draw_bold_thumb_headline(
    d: ImageDraw.ImageDraw,
    lines: List[str],
    x: int,
    y: int,
    font_size: int = 98,
    box_bg_hex: str = "#162628",
    accent_hex: str = "#F2CE7E",
) -> None:
    font = load_archive_font("sans_bold", font_size)
    bg = hex_to_rgb(box_bg_hex)
    fg_main = hex_to_rgb("#FAF2E1")
    fg_acc = hex_to_rgb(accent_hex)
    ink = hex_to_rgb(EP002_PALETTE["ink"])

    cur_y = y
    for li, line in enumerate(lines):
        bb = d.textbbox((0, 0), line, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px, py = 26, 15
        # Deep shadowbox offset + double-bordered archival title placard
        d.rounded_rectangle([x + 9, cur_y + 10, x + tw + px * 2 + 9, cur_y + th + py * 2 + 10], radius=10, fill=(14, 15, 14, 205))
        d.rounded_rectangle([x, cur_y, x + tw + px * 2, cur_y + th + py * 2], radius=10, fill=(*bg, 252), outline=ink, width=5)
        d.rounded_rectangle([x + 5, cur_y + 5, x + tw + px * 2 - 5, cur_y + th + py * 2 - 5], radius=7, outline=(*fg_acc, 255), width=3)
        fill_col = fg_acc if li == len(lines) - 1 else fg_main
        d.text((x + px + 3, cur_y + py - bb[1] + 3), line, fill=(12, 14, 14, 220), font=font)
        d.text((x + px, cur_y + py - bb[1]), line, fill=fill_col, font=font)
        cur_y += th + py * 2 + 14


def build_ep002_thumbnails() -> Dict[str, Any]:
    W, H = 1280, 720
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    vig = build_vignette_mask(W, H, strength=0.32, tint_hex="#141513")
    fg_corners = build_foreground_frame_overlay("wheat_corners", width=W, height=H)

    emu_portrait = render_emu_closeup_portrait(
        height_px=755, facing=-1, is_emu01=True, wheat_in_beak=True, head_tilt=-1.5, pupil_dx=-0.5,
    )

    # -----------------------------------------------------------------------
    # 1. THUMBNAIL A (Primary Recommendation): "THE EMUS / WON?"
    #    - Massive bespoke 3/4 EMU_01 face with stolen golden wheat sprig on right!
    #    - Large unobstructed chest-up 3/4 Farmer face on lower-left staring in exasperated disbelief!
    #    - Rich golden Wheatbelt textures + corner wheat sheaves + high-contrast teal/gold placard!
    # -----------------------------------------------------------------------
    plate_a = build_ep002_environment("wheatfield_golden").crop((240, 260, 240 + 1680, 260 + 945)).resize((W, H), Image.Resampling.LANCZOS)
    ca = plate_a.convert("RGBA")
    # Background emu heads peeking out of mid-ground wheat
    for wx, wy, hh in [(625, 445, 155), (755, 432, 145)]:
        _paste_grounded(ca, render_emu_wheat_head(height_px=hh, facing=-1, is_emu01=False), wx, wy)

    # Large unobstructed 3/4 chest-up human face (Farmer clutching open red-ink account book, staring straight at EMU_01!)
    farmer_cu = render_ep002_human(
        "farmer", height_px=1060, facing=1, view_angle="three_quarter",
        expression="exasperated", head_tilt=-5.0, pupil_dx=2.2,
        prop="account_book_open", arm_angle=48.0,
    )
    _paste_human_eye_line(ca, farmer_cu, 365, eye_y=452)

    # Massive bespoke vector EMU_01 portrait dominating right half!
    _alpha_paste_clipped(ca, emu_portrait, 695, -4)

    # Subtle corner wheat sheaves framing outer edges without crossing either face!
    ca.alpha_composite(fg_corners)

    da = ImageDraw.Draw(ca, "RGBA")
    _draw_bold_thumb_headline(da, ["THE EMUS", "WON?"], x=36, y=30, font_size=92, box_bg_hex="#172A2C", accent_hex="#F4CF7B")
    ca.alpha_composite(vig)
    da = ImageDraw.Draw(ca, "RGBA")
    da.rectangle([0, 0, W - 1, H - 1], outline=ink, width=7)
    da.rectangle([7, 7, W - 8, H - 8], outline=(*hex_to_rgb(EP002_PALETTE["wheat_bright"]), 190), width=2)
    ta_path = EP_DIR / "thumbnail_a.jpg"
    ca.convert("RGB").save(ta_path, "JPEG", quality=95)

    # -----------------------------------------------------------------------
    # 2. THUMBNAIL B: "AUSTRALIA / VS BIRDS"
    #    - High-contrast split: Large 3/4 perplexed Major Meredith vs Giant EMU_01 portrait!
    # -----------------------------------------------------------------------
    cb = Image.new("RGBA", (W, H), (*hex_to_rgb("#1E3133"), 255))
    right_wheat = build_ep002_environment("wheatfield_golden").crop((880, 250, 880 + 1020, 250 + 960)).resize((740, H), Image.Resampling.LANCZOS)
    cb.paste(right_wheat, (540, 0))
    left_off = build_ep002_environment("gov_office").crop((680, 190, 680 + 760, 190 + 760)).resize((620, H), Image.Resampling.LANCZOS)
    cb.paste(left_off, (0, 0))
    db = ImageDraw.Draw(cb, "RGBA")
    db.line([(615, -10), (525, H + 10)], fill=ink, width=16)
    db.line([(615, -10), (525, H + 10)], fill=hex_to_rgb("#F2CE7E"), width=8)

    meredith_cu = render_ep002_human(
        "major_meredith", height_px=1040, facing=1, view_angle="three_quarter",
        expression="perplexed", pupil_dx=2.2, prop="clipboard", arm_angle=46.0,
    )
    _paste_human_eye_line(cb, meredith_cu, 295, eye_y=455)
    _alpha_paste_clipped(cb, emu_portrait, 700, 0)
    cb.alpha_composite(fg_corners)

    db = ImageDraw.Draw(cb, "RGBA")
    _draw_bold_thumb_headline(db, ["AUSTRALIA", "VS BIRDS"], x=34, y=30, font_size=76, box_bg_hex="#181917", accent_hex="#F4CF7B")
    cb.alpha_composite(vig)
    db = ImageDraw.Draw(cb, "RGBA")
    db.rectangle([0, 0, W - 1, H - 1], outline=ink, width=7)
    tb_path = EP_DIR / "thumbnail_b.jpg"
    cb.convert("RGB").save(tb_path, "JPEG", quality=95)

    # -----------------------------------------------------------------------
    # 3. THUMBNAIL C: Zero-text pure visual conflict (Close-up Farmer & Meredith vs Giant EMU_01!)
    # -----------------------------------------------------------------------
    plate_c = build_ep002_environment("wheatfield_golden").crop((220, 250, 220 + 1740, 250 + 980)).resize((W, H), Image.Resampling.LANCZOS)
    cc = plate_c.convert("RGBA")
    _paste_human_eye_line(cc, render_ep002_human("major_meredith", height_px=980, facing=1, view_angle="three_quarter", prop="clipboard", expression="composed", pupil_dx=2.0), 210, eye_y=360)
    _paste_human_eye_line(cc, render_ep002_human("farmer", height_px=1060, facing=1, view_angle="three_quarter", prop="account_book_open", expression="exasperated", pupil_dx=2.2), 495, eye_y=410)
    _alpha_paste_clipped(cc, emu_portrait, 705, -2)
    cc.alpha_composite(fg_corners)
    cc.alpha_composite(vig)
    dc = ImageDraw.Draw(cc, "RGBA")
    dc.rectangle([0, 0, W - 1, H - 1], outline=ink, width=7)
    tc_path = EP_DIR / "thumbnail_c.jpg"
    cc.convert("RGB").save(tc_path, "JPEG", quality=95)

    proof_dir = EP_DIR / "renders" / "thumb_proofs_160px"
    proof_dir.mkdir(parents=True, exist_ok=True)
    proofs = {}
    for key, src_p in [("a", ta_path), ("b", tb_path), ("c", tc_path)]:
        im_small = Image.open(src_p).resize((160, 90), Image.Resampling.LANCZOS)
        dst_p = proof_dir / f"thumb_{key}_160x90.jpg"
        im_small.save(dst_p, "JPEG", quality=92)
        proofs[f"proof_160px_{key}"] = str(dst_p.relative_to(PROJECT_ROOT))

    return {
        "thumbnail_a": str(ta_path.relative_to(PROJECT_ROOT)),
        "thumbnail_b": str(tb_path.relative_to(PROJECT_ROOT)),
        "thumbnail_c": str(tc_path.relative_to(PROJECT_ROOT)),
        "recommended_primary": "thumbnail_a.jpg",
        **proofs,
    }


# ===========================================================================
# EIGHT STANDALONE VERTICAL 1080x1920 @ 24 FPS PROMOTIONAL SHORTS (V2 UPGRADE)
# ===========================================================================
@lru_cache(maxsize=16)
def _vertical_env_plate(kind: str) -> Image.Image:
    """Recompose rich V2 2240x1260 storybook worlds into intentional vertical 1080x1920 9:16 stages."""
    src = build_ep002_environment(kind)
    scaled = src.resize((3413, 1920), Image.Resampling.LANCZOS)
    x_map = {
        "wheatfield_golden": 1120,
        "wheatfield_fence_gap": 1165,
        "wheatfield_barrier_fence": 1140,
        "wheatfield_damaged": 1100,
        "scrubland_open": 1150,
        "gov_office": 1060,
        "kitchen_interior": 1080,
        "railway_platform": 1220,
        "negotiating_table_metaphor": 1160,
        "bushland_nest": 1180,
        "wa_map_campion": 780,
    }
    x0 = x_map.get(kind, 1140)
    out = scaled.crop((x0, 0, x0 + VW, VH)).copy()
    vig = build_vignette_mask(VW, VH, strength=0.28, tint_hex="#1B1B19")
    out.alpha_composite(vig)
    d = ImageDraw.Draw(out, "RGBA")
    ink = hex_to_rgb(EP002_PALETTE["charcoal"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    d.rectangle([0, 0, VW - 1, VH - 1], outline=(*parch, 150), width=6)
    d.rectangle([7, 7, VW - 8, VH - 8], outline=(*ink, 110), width=2)
    return out


def _draw_vertical_caption(canvas: Image.Image, cues: List[Dict[str, Any]], t_sec: float) -> None:
    active = None
    for c in cues:
        if c["start"] <= t_sec <= c["end"] + 0.14:
            active = c["text"]
            break
    if not active:
        return

    d = ImageDraw.Draw(canvas, "RGBA")
    font = load_archive_font("sans_bold", 44)
    lines = "\n".join(wrap_caption_lines(active, max_chars_per_line=26, max_lines=3)).splitlines()[:3]
    line_bbs = [d.textbbox((0, 0), ln, font=font) for ln in lines]
    max_w = max(bb[2] - bb[0] for bb in line_bbs)
    line_h = 56
    tot_h = line_h * len(lines)
    pad_x, pad_y = 30, 20
    cx = (VW - 50) // 2
    bx0 = max(48, cx - (max_w + pad_x * 2) // 2)
    bx1 = min(VW - 96, bx0 + max_w + pad_x * 2)
    by0 = 1335
    by1 = by0 + tot_h + pad_y * 2

    d.rounded_rectangle([bx0 + 5, by0 + 6, bx1 + 5, by1 + 6], radius=12, fill=(18, 18, 16, 155))
    d.rounded_rectangle(
        [bx0, by0, bx1, by1],
        radius=12,
        fill=(*hex_to_rgb("#1B2424"), 242),
        outline=(*hex_to_rgb(EP002_PALETTE["wheat_bright"]), 250),
        width=3,
    )
    for idx, ln in enumerate(lines):
        bb = line_bbs[idx]
        lw = bb[2] - bb[0]
        tx = bx0 + ((bx1 - bx0) - lw) // 2
        ty = by0 + pad_y + idx * line_h - 4
        d.text((tx, ty), ln, fill=(248, 241, 226, 255), font=font)


def render_ep002_short_frame(short_code: str, frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    t = frame_idx / float(FPS)
    u = min(1.0, max(0.0, frame_idx / float(max(1, total_frames - 1))))

    if short_code == "EP002_S01":
        # Hook: Giant emu heads rising behind 3/4 farmer -> Meredith & perplexed Soldier -> Legs close-up + stride-off!
        if u < 0.34:
            su = u / 0.34
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            for wx, wy, hh, dly in [(720, 1025, 360, 0.0), (430, 995, 310, 0.14), (890, 1035, 330, 0.28)]:
                ru = _ease(min(1.0, max(0.0, (su - dly) / 0.30)))
                if ru > 0.01:
                    _paste_grounded(canvas, render_emu_wheat_head(height_px=hh, facing=-1, is_emu01=(wx == 720)), wx, wy + (1.0 - ru) * 190)
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1080, facing=1, view_angle="three_quarter", expression="concerned", prop="account_book_open", arm_angle=46.0), 320, eye_y=840)
        elif u < 0.64:
            su = (u - 0.34) / 0.30
            canvas = _vertical_env_plate("railway_platform").copy()
            _paste_grounded(canvas, render_ep002_human("junior_soldier", height_px=790, facing=1, view_angle="three_quarter", expression="perplexed", pupil_dx=1.8), 270 + 45 * _ease(su), 1460)
            _paste_grounded(canvas, render_ep002_human("major_meredith", height_px=820, facing=1, view_angle="three_quarter", prop="clipboard", expression="composed"), 665 + 45 * _ease(su), 1470)
        elif u < 0.80:
            su = (u - 0.64) / 0.16
            canvas = _vertical_env_plate("scrubland_open").copy()
            legs = render_emu_legs_closeup(height_px=1080, step_q=su * math.pi * 1.2)
            _alpha_paste_clipped(canvas, legs, 60 + int(90 * _ease(su)), -20)
        else:
            su = (u - 0.80) / 0.20
            canvas = _vertical_env_plate("scrubland_open").copy()
            emu = render_emu(height_px=740, facing=1, is_emu01=True, pose_mode="walk", stride_phase=t * 4.8)
            _paste_grounded(canvas, emu, 520 + 480 * _ease(su), 1325)
            _paste_human_eye_line(canvas, render_ep002_human("junior_soldier", height_px=1020, facing=1, view_angle="three_quarter", expression="perplexed", pupil_dx=2.0), 235, eye_y=860)

    elif short_code == "EP002_S02":
        # Hook: Close-up EMU_01 munching farmer's wheat -> Rabbits hopping through fence gap -> Exasperated farmer close-up + late rabbit!
        if u < 0.32:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1020, facing=1, view_angle="three_quarter", expression="exasperated" if u > 0.14 else "relieved"), 285, eye_y=835)
            if u > 0.08:
                _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=860, facing=-1, is_emu01=True, wheat_in_beak=True, head_tilt=5.0 * math.sin(t * 6.0)), 760, eye_y=740)
        elif u < 0.68:
            su = (u - 0.32) / 0.36
            canvas = _vertical_env_plate("wheatfield_fence_gap").copy()
            r1 = render_rabbit(height_px=245, facing=1, pose="hop" if su < 0.45 else "pause", ear_tilt=9.0 * math.sin(t * 5.0))
            _paste_grounded(canvas, r1, 210 + 540 * _ease(min(1.0, su / 0.55)), 1275)
            if su > 0.28:
                r2 = render_rabbit(height_px=225, facing=1, pose="hop")
                _paste_grounded(canvas, r2, 140 + 490 * _ease((su - 0.28) / 0.72), 1305)
        else:
            su = (u - 0.68) / 0.32
            canvas = _vertical_env_plate("wheatfield_fence_gap").copy()
            _paste_grounded(canvas, render_rabbit(height_px=245, facing=1, pose="hop" if su < 0.6 else "pause"), 550 + 380 * _ease(su), 1275)
            _paste_human_eye_line(
                canvas,
                render_ep002_human("farmer", height_px=1120, facing=1, view_angle="three_quarter", prop="account_book_closed" if su > 0.58 else "account_book_open", arm_angle=48.0, expression="exasperated", pupil_dx=2.0),
                365, eye_y=790,
            )

    elif short_code == "EP002_S03":
        # Hook: ~2m scale comparison -> 50 km/h · 31 mph sprint -> Legs close-up!
        if u < 0.32:
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=760, facing=1, view_angle="three_quarter", expression="perplexed", head_tilt=-6.0), 305, 1365)
            _paste_grounded(canvas, render_emu(height_px=815, facing=-1, is_emu01=True, pose_mode="alert", view_angle="three_quarter"), 775, 1365)
        elif u < 0.72:
            su = (u - 0.32) / 0.40
            canvas = _vertical_env_plate("scrubland_open").copy()
            emu = render_emu(height_px=720, facing=1, is_emu01=True, pose_mode="run", stride_phase=t * 11.8)
            _paste_grounded(canvas, emu, 140 + 840 * su, 1315)
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (64, 225), "50 km/h · 31 mph", font_size=36)
        else:
            su = (u - 0.72) / 0.28
            canvas = _vertical_env_plate("scrubland_open").copy()
            legs = render_emu_legs_closeup(height_px=1060, step_q=su * math.pi)
            _alpha_paste_clipped(canvas, legs, 80, -20)

    elif short_code == "EP002_S04":
        # Hook: Close-up farmer account book -> Official stamping dossier -> Smash-cut giant indifferent EMU_01!
        if u < 0.34:
            canvas = _vertical_env_plate("kitchen_interior").copy()
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1120, facing=1, seated=True, view_angle="three_quarter", prop="account_book_open", arm_angle=50.0, expression="concerned"), 490, eye_y=790, seated=True)
        elif u < 0.68:
            su = (u - 0.34) / 0.34
            canvas = _vertical_env_plate("gov_office").copy()
            press = 20.0 if 0.36 <= su <= 0.58 else 0.0
            _paste_human_eye_line(canvas, render_ep002_human("gov_official", height_px=1080, facing=1, seated=True, view_angle="three_quarter", prop="rubber_stamp", arm_angle=42.0 + press, expression="composed"), 455, eye_y=780, seated=True)
        else:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=960, facing=-1, is_emu01=True, wheat_in_beak=True, lid_drop=2.0), 560, eye_y=720)

    elif short_code == "EP002_S05":
        # Hook: Archive Entry 002 -> Official looking toward empty chair -> Close-up EMU_01!
        if u < 0.28:
            canvas = _vertical_env_plate("gov_office").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (155, 340), "ARCHIVE ENTRY 002", font_size=38)
            _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=880, facing=-1, is_emu01=True, wheat_in_beak=False), 560, eye_y=760)
        elif u < 0.70:
            canvas = _vertical_env_plate("negotiating_table_metaphor").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (64, 225), "IMAGINED METAPHOR", bg_hex=EP002_PALETTE["charcoal"], font_size=28)
            _paste_human_eye_line(canvas, render_ep002_human("gov_official", height_px=860, facing=1, seated=True, view_angle="three_quarter", prop="fountain_pen", arm_angle=48.0, expression="perplexed", pupil_dx=2.0), 310, eye_y=785, seated=True)
        else:
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=920, facing=1, is_emu01=True, wheat_in_beak=True, head_tilt=6.0 * math.sin(t * 3.8)), 520, eye_y=735)

    elif short_code == "EP002_S06":
        # Hook: 1934 · 1943 · 1948 stamped declined -> Close-up farmer driving fence post -> Tight fence standoff!
        if u < 0.36:
            canvas = _vertical_env_plate("gov_office").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (210, 320), "1934 · 1943 · 1948", bg_hex=EP002_PALETTE["charcoal"], font_size=34)
            _paste_human_eye_line(canvas, render_ep002_human("gov_official", height_px=1080, facing=1, seated=True, view_angle="three_quarter", prop="rubber_stamp", arm_angle=40.0 + 16.0 * abs(math.sin(t * 4.8))), 455, eye_y=780, seated=True)
        elif u < 0.68:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1080, facing=1, view_angle="three_quarter", torso_lean=11.0, prop="mallet", arm_angle=36.0 + 24.0 * abs(math.sin(t * 4.8))), 480, eye_y=790)
        else:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=820, facing=-1, is_emu01=True, wheat_in_beak=False, head_tilt=5.0), 780, eye_y=770)
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1020, facing=1, view_angle="three_quarter", prop="account_book_closed", expression="composed", pupil_dx=1.8), 295, eye_y=790)

    elif short_code == "EP002_S07":
        # Hook: Father emu incubating emerald eggs -> Close-up striped chicks with dad -> Close-up farmer side-eye!
        if u < 0.34:
            canvas = _vertical_env_plate("bushland_nest").copy()
            father = render_emu(height_px=720, facing=1, is_emu01=False, pose_mode="stand", view_angle="three_quarter", head_tilt=5.0)
            fw, fh = father.size
            seated_f = father.crop((0, 0, fw, int(fh * 0.72)))
            _alpha_paste_clipped(canvas, seated_f, int(530 - fw * 0.5), int(1255 - seated_f.height * 0.84))
        elif u < 0.74:
            su = (u - 0.34) / 0.40
            canvas = _vertical_env_plate("scrubland_open").copy()
            bx = 640 + 180 * su
            _paste_grounded(canvas, render_emu(height_px=760, facing=1, is_emu01=False, pose_mode="walk", view_angle="three_quarter", stride_phase=t * 3.0), bx, 1320)
            for ci, lag in enumerate([215, 375, 525]):
                _paste_grounded(canvas, render_emu_chick(height_px=240, facing=1, stride_q=t * 5.2 + ci), bx - lag, 1335)
        else:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_grounded(canvas, render_emu(height_px=480, facing=1, is_emu01=True, pose_mode="walk", stride_phase=t * 3.0), 795, 1185)
            _paste_human_eye_line(canvas, render_ep002_human("farmer", height_px=1080, facing=1, view_angle="three_quarter", expression="perplexed", pupil_dx=2.0, prop="account_book_closed"), 340, eye_y=810)

    else:  # EP002_S08
        # Hook: Commonwealth Coat of Arms -> Exasperated 3/4 official -> Dignified close-up portrait of EMU_01!
        if u < 0.36:
            canvas = _vertical_env_plate("wa_map_campion").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            d.rounded_rectangle([55, 395, 1025, 1215], radius=16, fill=(*hex_to_rgb(EP002_PALETTE["parchment_card"]), 248), outline=hex_to_rgb(EP002_PALETTE["ink"]), width=4)
            coa = render_australian_coat_of_arms(width_px=880)
            canvas.alpha_composite(coa, ((VW - coa.width) // 2, 495))
        elif u < 0.66:
            canvas = _vertical_env_plate("gov_office").copy()
            _paste_human_eye_line(canvas, render_ep002_human("gov_official", height_px=1120, facing=1, seated=True, view_angle="three_quarter", expression="exasperated", arm_angle=68.0), 485, eye_y=790, seated=True)
        else:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_emu_closeup(canvas, render_emu_closeup_portrait(height_px=960, facing=1, is_emu01=True, wheat_in_beak=True), 520, eye_y=735)

    _draw_vertical_caption(canvas, cues, t)
    return canvas.convert("RGB")


def _render_single_short_worker(args: Tuple[Dict[str, Any], bool]) -> Dict[str, Any]:
    sh, force = args
    code = sh["episode_code"]
    sid = sh["short_id"]
    n_frames = sh["frame_count"]
    wav_p = PROJECT_ROOT / sh["wav_path"]
    mp4_p = SHORTS_DIR / f"{sid}.mp4"
    poster_p = SHORTS_DIR / f"{sid}_poster.jpg"

    t0 = time.perf_counter()
    if mp4_p.exists() and poster_p.exists() and mp4_p.stat().st_size > 25_000 and not force:
        wall_s = 0.0
        print(f"[{code}] Reusing verified 1080x1920 Short ({mp4_p.name})", flush=True)
    else:
        tmp_v = SHORTS_DIR / f"_tmp_{sid}_v.mp4"
        tmp_v.unlink(missing_ok=True)
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-threads", "1",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{VW}x{VH}", "-r", str(FPS),
                "-i", "-",
                "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", "-g", "48",
                str(tmp_v),
            ],
            stdin=subprocess.PIPE,
        )
        assert proc.stdin is not None
        for f_idx in range(n_frames):
            proc.stdin.write(render_ep002_short_frame(code, f_idx, n_frames, sh["cues"]).tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg short video encode failed for {code}")

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(tmp_v), "-i", str(wav_p),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest",
                str(mp4_p),
            ],
            check=True,
        )
        tmp_v.unlink(missing_ok=True)

        mid_im = render_ep002_short_frame(code, int(n_frames * 0.38), n_frames, sh["cues"])
        mid_im.save(poster_p, "JPEG", quality=92)
        wall_s = round(time.perf_counter() - t0, 2)
        print(f"[{code}] Rendered V2 {n_frames} vertical frames ({sh['duration_sec']}s) in {wall_s}s", flush=True)

    desc = (
        f"{sh['title']}\n\n"
        f"From Archive Entry 002: The Great Emu War — watch the full animated historical comedy documentary "
        f"('Australia Went to War With Birds. It Didn't Go Well.') on @humansapparentlyarchive.\n\n"
        f"Illustrated historical reconstruction · AI-assisted narration & animation.\n"
        f"Humanity remains under observation."
    )
    return {
        "episode_code": code,
        "short_id": sid,
        "revision": "v2",
        "title": sh["title"],
        "description": desc,
        "mp4_path": str(mp4_p.relative_to(PROJECT_ROOT)),
        "poster_path": str(poster_p.relative_to(PROJECT_ROOT)),
        "wav_path": sh["wav_path"],
        "resolution": [VW, VH],
        "fps": FPS,
        "frame_count": n_frames,
        "duration_sec": sh["duration_sec"],
        "hook_start_sec": sh["hook_start_sec"],
        "word_count": sh["word_count"],
        "loudness": sh["loudness"],
        "verified_claims": sh["verified_claims"],
        "related_episode": "Archive Entry 002 — Australia Went to War With Birds. It Didn't Go Well.",
        "render_wall_sec": wall_s,
        "file_size_mb": round(mp4_p.stat().st_size / (1024 * 1024), 2),
    }


def build_all_ep002_shorts(workers: int = 2, force: bool = True) -> List[Dict[str, Any]]:
    tl = load_json(EP_DIR / "timeline.json")
    SHORTS_DIR.mkdir(parents=True, exist_ok=True)
    tasks = [(sh, force) for sh in tl["shorts_audio"]]
    with mp.Pool(processes=workers) as pool:
        records = list(pool.imap(_render_single_short_worker, tasks))

    manifest = {
        "episode_id": "ep002_great_emu_war",
        "revision": "v2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "shorts_count": len(records),
        "proposed_cadence": "2 Shorts/day at 7:00 PM Central and 9:00 PM Central starting day after Episode 002 release",
        "shorts": records,
    }
    save_json(SHORTS_DIR / "shorts_manifest.json", manifest)
    return records


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--thumbs-only", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--force", action="store_true", default=True)
    args = ap.parse_args()

    thumbs = build_ep002_thumbnails()
    if args.thumbs_only:
        print(json.dumps({"thumbnails": thumbs}, indent=2))
        return 0

    shorts = build_all_ep002_shorts(workers=args.workers, force=args.force)
    print(json.dumps({"thumbnails": thumbs, "shorts_rendered": len(shorts)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
