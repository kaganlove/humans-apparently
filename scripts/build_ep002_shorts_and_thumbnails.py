#!/usr/bin/env python3
"""Episode 002 — Stage E: Three 1280x720 Paper Archive Thumbnails (+ 160px Mobile Proofs)
& Eight Native Vertical 1080x1920 @ 24 fps Promotional Shorts (Resumable).

Produces:
- `episodes/ep002_great_emu_war/thumbnail_a.jpg` ("THE EMUS WON?" — primary recommendation)
- `episodes/ep002_great_emu_war/thumbnail_b.jpg` ("AUSTRALIA VS BIRDS")
- `episodes/ep002_great_emu_war/thumbnail_c.jpg` (Zero-text curiosity portrait of EMU_01)
- `episodes/ep002_great_emu_war/renders/thumb_proofs_160px/thumb_{a,b,c}_160x90.jpg`
- `episodes/ep002_great_emu_war/shorts/short_01..short_08.mp4` (`1080x1920 @ 24 fps`) + `*_poster.jpg`
- `episodes/ep002_great_emu_war/shorts/shorts_manifest.json`
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import shutil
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
from src.paper_archive.ep002_assets import (  # noqa: E402
    EP002_PALETTE,
    build_ep002_environment,
    draw_minimal_label,
    render_australian_coat_of_arms,
    render_emu,
    render_emu_chick,
    render_emu_wheat_head,
    render_ep002_human,
    render_rabbit,
)
from src.paper_archive.palette import hex_to_rgb, load_archive_font  # noqa: E402
from src.paper_archive.textures import apply_paper_stock_grain, build_vignette_mask  # noqa: E402

EP_DIR = PROJECT_ROOT / "episodes" / "ep002_great_emu_war"
SHORTS_DIR = EP_DIR / "shorts"
VW, VH = 1080, 1920
FPS = 24


def _ease(u: float) -> float:
    uc = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * uc)


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    sw, sh = sprite.size
    px = int(round(foot_x - sw * 0.50))
    py = int(round(foot_y - sh * 0.935))
    canvas.alpha_composite(sprite, (px, py))


# ===========================================================================
# PART 9 — THREE 1280x720 THUMBNAIL ALTERNATIVES + 160px MOBILE PROOFS
# ===========================================================================
def _draw_bold_thumb_headline(
    d: ImageDraw.ImageDraw,
    lines: List[str],
    x: int,
    y: int,
    font_size: int = 92,
    box_bg_hex: str = "#1D1D1B",
    accent_hex: str = "#DAB973",
) -> None:
    font = load_archive_font("sans_bold", font_size)
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    bg = hex_to_rgb(box_bg_hex)
    fg_main = hex_to_rgb("#F7EFE0")
    fg_acc = hex_to_rgb(accent_hex)

    cur_y = y
    for li, line in enumerate(lines):
        bb = d.textbbox((0, 0), line, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px, py = 24, 14
        # Crisp drop shadow + high-contrast archival placard
        d.rounded_rectangle([x + 7, cur_y + 8, x + tw + px * 2 + 7, cur_y + th + py * 2 + 8], radius=8, fill=(18, 18, 16, 175))
        d.rounded_rectangle([x, cur_y, x + tw + px * 2, cur_y + th + py * 2], radius=8, fill=(*bg, 248), outline=(*fg_acc, 255), width=4)
        fill_col = fg_acc if li == len(lines) - 1 else fg_main
        d.text((x + px, cur_y + py - bb[1]), line, fill=fill_col, font=font)
        cur_y += th + py * 2 + 14


def build_ep002_thumbnails() -> Dict[str, Any]:
    W, H = 1280, 720
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    vig = build_vignette_mask(W, H, strength=0.30, tint_hex="#181816")

    # 1. THUMBNAIL A (Primary Recommendation): "THE EMUS / WON?"
    plate_a = build_ep002_environment("wheatfield_golden").crop((260, 290, 260 + 1680, 290 + 945)).resize((W, H), Image.Resampling.LANCZOS)
    ca = plate_a.convert("RGBA")
    # Background emu heads inside golden crop
    for wx, wy, hh in [(545, 415, 145), (685, 398, 135)]:
        _paste_grounded(ca, render_emu_wheat_head(height_px=hh, facing=1, is_emu01=False), wx, wy)
    # Frustrated soldier on left mid-ground
    soldier = render_ep002_human("junior_soldier", height_px=470, facing=1, torso_lean=6.0, expression="perplexed", pupil_dx=2.0)
    _paste_grounded(ca, soldier, 315, 735)
    # Giant unimpressed close-up of EMU_01 dominating right half!
    emu_big = render_emu(height_px=840, facing=-1, is_emu01=True, pose_mode="alert", head_tilt=-3.0, lid_drop=2.0)
    ca.alpha_composite(emu_big, (625, -12))
    da = ImageDraw.Draw(ca, "RGBA")
    _draw_bold_thumb_headline(da, ["THE EMUS", "WON?"], x=46, y=44, font_size=96, box_bg_hex="#263B3D", accent_hex="#DAB973")
    ca.alpha_composite(vig)
    da.rectangle([0, 0, W - 1, H - 1], outline=ink, width=6)
    ta_path = EP_DIR / "thumbnail_a.jpg"
    ca.convert("RGB").save(ta_path, "JPEG", quality=94)

    # 2. THUMBNAIL B: "AUSTRALIA / VS BIRDS" (Warm/Cool split: Official with paperwork vs Emus in wheat)
    cb = Image.new("RGBA", (W, H), (*hex_to_rgb(EP002_PALETTE["archive_teal"]), 255))
    right_wheat = build_ep002_environment("wheatfield_golden").crop((920, 290, 920 + 960, 290 + 945)).resize((720, H), Image.Resampling.LANCZOS)
    cb.paste(right_wheat, (560, 0))
    db = ImageDraw.Draw(cb, "RGBA")
    # Diagonal archival divider line
    db.polygon([(0, 0), (610, 0), (520, H), (0, H)], fill=(*hex_to_rgb("#263B3D"), 255))
    db.line([(610, 0), (520, H)], fill=hex_to_rgb(EP002_PALETTE["wheat_gold"]), width=8)
    # Left: Wooden office chair + desk + bespectacled official behind towering report stack
    db.rectangle([125, 485, 145, 718], fill=hex_to_rgb("#5A3D25"), outline=ink, width=3)
    db.rectangle([130, 588, 250, 610], fill=hex_to_rgb("#6D4B2F"), outline=ink, width=3)
    off = render_ep002_human("gov_official", height_px=505, facing=1, seated=True, prop="rubber_stamp", arm_angle=44.0, expression="exasperated")
    _paste_grounded(cb, off, 210, 730)
    db = ImageDraw.Draw(cb, "RGBA")
    db.rectangle([275, 575, 535, 720], fill=hex_to_rgb("#5E4029"), outline=ink, width=3)
    db.rectangle([265, 558, 542, 578], fill=hex_to_rgb("#4A311E"), outline=ink, width=3)
    for i in range(9):
        y_st = 556 - i * 15
        off_x = ((i * 5) % 11) - 5
        db.rectangle([318 + off_x, y_st - 14, 495 + off_x, y_st], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink, width=2)
    # Right: Multiple emu heads embedded in wheat + foreground EMU_01
    for wx, wy, hh in [(710, 412, 150), (855, 396, 140), (1145, 414, 145)]:
        _paste_grounded(cb, render_emu_wheat_head(height_px=hh, facing=-1, is_emu01=False), wx, wy)
    emu_b = render_emu(height_px=740, facing=-1, is_emu01=True, pose_mode="stand", lid_drop=2.0)
    cb.alpha_composite(emu_b, (665, 38))
    _draw_bold_thumb_headline(db, ["AUSTRALIA", "VS BIRDS"], x=38, y=38, font_size=78, box_bg_hex="#1D1D1B", accent_hex="#DAB973")
    cb = apply_paper_stock_grain(cb, strength=9.0, seed=702)
    cb.alpha_composite(vig)
    db = ImageDraw.Draw(cb, "RGBA")
    db.rectangle([0, 0, W - 1, H - 1], outline=ink, width=6)
    tb_path = EP_DIR / "thumbnail_b.jpg"
    cb.convert("RGB").save(tb_path, "JPEG", quality=94)

    # 3. THUMBNAIL C: Zero-text pure visual curiosity (Giant EMU_01 foreground with full crown tuft visible, tiny humans behind)
    plate_c = build_ep002_environment("wheatfield_golden").crop((240, 260, 240 + 1760, 260 + 990)).resize((W, H), Image.Resampling.LANCZOS)
    cc = plate_c.convert("RGBA")
    _paste_grounded(cc, render_ep002_human("farmer", height_px=255, facing=1, prop="account_book_open", expression="perplexed"), 235, 560)
    _paste_grounded(cc, render_ep002_human("major_meredith", height_px=250, facing=1, prop="clipboard", expression="composed"), 375, 558)
    _paste_grounded(cc, render_ep002_human("junior_soldier", height_px=245, facing=-1, expression="perplexed"), 1065, 562)
    emu_c = render_emu(height_px=900, facing=-1, is_emu01=True, pose_mode="alert", head_tilt=3.0, lid_drop=2.5, pupil_dx=-1.0)
    cc.alpha_composite(emu_c, (385, -14))
    cc.alpha_composite(vig)
    dc = ImageDraw.Draw(cc, "RGBA")
    dc.rectangle([0, 0, W - 1, H - 1], outline=ink, width=6)
    tc_path = EP_DIR / "thumbnail_c.jpg"
    cc.convert("RGB").save(tc_path, "JPEG", quality=94)

    # Save 160x90 mobile legibility proofs!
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
# PART 8 — EIGHT STANDALONE VERTICAL 1080x1920 @ 24 FPS PROMOTIONAL SHORTS
# ===========================================================================
@lru_cache(maxsize=16)
def _vertical_env_plate(kind: str) -> Image.Image:
    """Recompose 2240x1260 Paper Archive worlds into intentional vertical 1080x1920 9:16 stages."""
    src = build_ep002_environment(kind)
    # Scale height to 1920 -> width becomes 3413, then crop rich vertical focal composition
    scaled = src.resize((3413, 1920), Image.Resampling.LANCZOS)
    x_map = {
        "wheatfield_golden": 1120,
        "wheatfield_fence_gap": 1165,
        "wheatfield_barrier_fence": 1140,
        "wheatfield_damaged": 1100,
        "scrubland_open": 1150,
        "gov_office": 1130,
        "kitchen_interior": 1080,
        "railway_platform": 1220,
        "negotiating_table_metaphor": 1160,
        "bushland_nest": 1180,
        "wa_map_campion": 780,
    }
    x0 = x_map.get(kind, 1140)
    out = scaled.crop((x0, 0, x0 + VW, VH)).copy()
    vig = build_vignette_mask(VW, VH, strength=0.26, tint_hex="#1B1B19")
    out.alpha_composite(vig)
    d = ImageDraw.Draw(out, "RGBA")
    ink = hex_to_rgb(EP002_PALETTE["charcoal"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    d.rectangle([0, 0, VW - 1, VH - 1], outline=(*parch, 145), width=6)
    d.rectangle([7, 7, VW - 8, VH - 8], outline=(*ink, 105), width=2)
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
    # Positioned cleanly above YouTube Shorts bottom title overlay (y=1315..1490) and clear of right action rail!
    cx = (VW - 50) // 2
    bx0 = max(48, cx - (max_w + pad_x * 2) // 2)
    bx1 = min(VW - 96, bx0 + max_w + pad_x * 2)
    by0 = 1330
    by1 = by0 + tot_h + pad_y * 2

    d.rounded_rectangle([bx0 + 5, by0 + 6, bx1 + 5, by1 + 6], radius=12, fill=(18, 18, 16, 145))
    d.rounded_rectangle(
        [bx0, by0, bx1, by1],
        radius=12,
        fill=(*hex_to_rgb("#1E2424"), 238),
        outline=(*hex_to_rgb(EP002_PALETTE["wheat_gold"]), 245),
        width=3,
    )
    for idx, ln in enumerate(lines):
        bb = line_bbs[idx]
        lw = bb[2] - bb[0]
        tx = bx0 + ((bx1 - bx0) - lw) // 2
        ty = by0 + pad_y + idx * line_h - 4
        d.text((tx, ty), ln, fill=(247, 239, 224, 255), font=font)


def render_ep002_short_frame(short_code: str, frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    t = frame_idx / float(FPS)
    u = min(1.0, max(0.0, frame_idx / float(max(1, total_frames - 1))))

    if short_code == "EP002_S01":
        # Hook: Emus rising in golden wheat -> Military arriving at Campion -> EMU_01 casually walks away on 3-toed legs
        if u < 0.34:
            su = u / 0.34
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            for wx, wy, hh, dly in [(680, 1015, 290, 0.0), (410, 995, 250, 0.16), (840, 1025, 265, 0.30)]:
                ru = _ease(min(1.0, max(0.0, (su - dly) / 0.32)))
                if ru > 0.01:
                    _paste_grounded(canvas, render_emu_wheat_head(height_px=hh, facing=-1, is_emu01=(wx == 680)), wx, wy + (1.0 - ru) * 180)
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=540, facing=1, expression="concerned"), 270, 1340)
        elif u < 0.64:
            su = (u - 0.34) / 0.30
            canvas = _vertical_env_plate("railway_platform").copy()
            _paste_grounded(canvas, render_ep002_human("major_meredith", height_px=560, facing=1, prop="clipboard", expression="composed"), 420 + 60 * _ease(su), 1320)
            _paste_grounded(canvas, render_ep002_human("junior_soldier", height_px=545, facing=1, expression="perplexed", pupil_dx=1.5), 210 + 60 * _ease(su), 1315)
        else:
            su = (u - 0.64) / 0.36
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_grounded(canvas, render_ep002_human("junior_soldier", height_px=520, facing=1, expression="perplexed"), 215, 1325)
            emu = render_emu(height_px=590, facing=1, is_emu01=True, pose_mode="walk", stride_phase=t * 4.5)
            _paste_grounded(canvas, emu, 450 + 520 * _ease(su), 1320)

    elif short_code == "EP002_S02":
        # Hook: Farmer admiring wheat -> EMU_01 eating -> Rabbits hopping through broken fence -> Farmer closes account book
        if u < 0.30:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=560, facing=1, expression="relieved"), 310, 1325)
            if u > 0.14:
                _paste_grounded(canvas, render_emu(height_px=540, facing=-1, is_emu01=True, pose_mode="peck", stride_phase=t * 3.4), 760, 1315)
        elif u < 0.72:
            su = (u - 0.30) / 0.42
            canvas = _vertical_env_plate("wheatfield_fence_gap").copy()
            r1 = render_rabbit(height_px=155, facing=1, pose="hop" if su < 0.45 else "pause", ear_tilt=8.0 * math.sin(t * 5.0))
            _paste_grounded(canvas, r1, 260 + 460 * _ease(min(1.0, su / 0.55)), 1310)
            if su > 0.32:
                r2 = render_rabbit(height_px=145, facing=1, pose="hop")
                _paste_grounded(canvas, r2, 190 + 410 * _ease((su - 0.32) / 0.68), 1330)
        else:
            su = (u - 0.72) / 0.28
            canvas = _vertical_env_plate("wheatfield_fence_gap").copy()
            _paste_grounded(
                canvas,
                render_ep002_human("farmer", height_px=590, facing=1, prop="account_book_closed" if su > 0.48 else "account_book_open", arm_angle=44.0, expression="exasperated"),
                480, 1335,
            )

    elif short_code == "EP002_S03":
        # Hook: Full-body ~2m scale profile -> 50 km/h · 31 mph badge & smooth sprint -> Farmer watching dust
        if u < 0.32:
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=560, facing=1, expression="perplexed"), 320, 1320)
            _paste_grounded(canvas, render_emu(height_px=600, facing=-1, is_emu01=True, pose_mode="stand"), 745, 1320)
        elif u < 0.74:
            su = (u - 0.32) / 0.42
            canvas = _vertical_env_plate("scrubland_open").copy()
            emu = render_emu(height_px=560, facing=1, is_emu01=True, pose_mode="run", stride_phase=t * 11.8)
            _paste_grounded(canvas, emu, 150 + 820 * su, 1305)
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (64, 225), "50 km/h · 31 mph", font_size=34)
        else:
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=575, facing=1, expression="exasperated", prop="account_book_closed"), 430, 1330)

    elif short_code == "EP002_S04":
        # Hook: Farmer's account book at kitchen table -> Official stamping approval -> Unimpressed EMU_01 eating
        if u < 0.35:
            canvas = _vertical_env_plate("kitchen_interior").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=590, facing=1, seated=True, prop="account_book_open", arm_angle=46.0, expression="concerned"), 455, 1310)
        elif u < 0.70:
            su = (u - 0.35) / 0.35
            canvas = _vertical_env_plate("gov_office").copy()
            press = 18.0 if 0.40 <= su <= 0.58 else 0.0
            _paste_grounded(canvas, render_ep002_human("gov_official", height_px=585, facing=1, seated=True, prop="rubber_stamp", arm_angle=38.0 + press, expression="composed"), 450, 1305)
        else:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_grounded(canvas, render_emu(height_px=640, facing=-1, is_emu01=True, pose_mode="peck" if u < 0.86 else "stand", stride_phase=t * 3.2), 540, 1320)

    elif short_code == "EP002_S05":
        # Hook: Archive folder -> Stylized empty negotiating table with waiting official -> EMU_01 pecking in open field
        if u < 0.30:
            canvas = _vertical_env_plate("gov_office").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (165, 620), "ARCHIVE ENTRY 002", font_size=38)
            _paste_grounded(canvas, render_emu(height_px=560, facing=-1, is_emu01=True, pose_mode="alert"), 540, 1310)
        elif u < 0.72:
            canvas = _vertical_env_plate("negotiating_table_metaphor").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (64, 225), "IMAGINED METAPHOR", bg_hex=EP002_PALETTE["charcoal"], font_size=28)
            _paste_grounded(canvas, render_ep002_human("gov_official", height_px=560, facing=1, seated=True, prop="fountain_pen", arm_angle=44.0, pupil_dx=1.8), 285, 1305)
        else:
            canvas = _vertical_env_plate("scrubland_open").copy()
            _paste_grounded(canvas, render_emu(height_px=620, facing=1, is_emu01=True, pose_mode="peck", stride_phase=t * 3.3), 540, 1315)

    elif short_code == "EP002_S06":
        # Hook: 1934 · 1943 · 1948 declined at desk -> Farmer building sturdy fence -> EMU_01 staring across fence
        if u < 0.36:
            canvas = _vertical_env_plate("gov_office").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (230, 560), "1934 · 1943 · 1948", bg_hex=EP002_PALETTE["charcoal"], font_size=34)
            _paste_grounded(canvas, render_ep002_human("gov_official", height_px=575, facing=1, seated=True, prop="rubber_stamp", arm_angle=38.0 + 14.0 * abs(math.sin(t * 4.5))), 450, 1305)
        elif u < 0.68:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=585, facing=1, torso_lean=12.0, prop="mallet", arm_angle=34.0 + 24.0 * abs(math.sin(t * 4.8))), 460, 1330)
        else:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_grounded(canvas, render_emu(height_px=490, facing=-1, is_emu01=True, pose_mode="stand", head_tilt=5.0), 740, 1185)
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=560, facing=1, prop="account_book_closed", expression="composed"), 290, 1335)

    elif short_code == "EP002_S07":
        # Hook: Father emu incubating dark-green eggs -> Striped chicks walking with dad -> Farmer side-eye by fence
        if u < 0.34:
            canvas = _vertical_env_plate("bushland_nest").copy()
            father = render_emu(height_px=520, facing=1, is_emu01=False, pose_mode="stand", head_tilt=5.0)
            fw, fh = father.size
            seated_f = father.crop((0, 0, fw, int(fh * 0.72)))
            canvas.alpha_composite(seated_f, (int(530 - fw * 0.5), int(1245 - seated_f.height * 0.86)))
        elif u < 0.74:
            su = (u - 0.34) / 0.40
            canvas = _vertical_env_plate("scrubland_open").copy()
            bx = 590 + 180 * su
            _paste_grounded(canvas, render_emu(height_px=560, facing=1, is_emu01=False, pose_mode="walk", stride_phase=t * 3.0), bx, 1300)
            for ci, lag in enumerate([190, 325, 455]):
                _paste_grounded(canvas, render_emu_chick(height_px=165, facing=1, stride_q=t * 5.0 + ci), bx - lag, 1315)
        else:
            canvas = _vertical_env_plate("wheatfield_barrier_fence").copy()
            _paste_grounded(canvas, render_emu(height_px=340, facing=1, is_emu01=True, pose_mode="walk", stride_phase=t * 3.0), 760, 1150)
            _paste_grounded(canvas, render_ep002_human("farmer", height_px=575, facing=1, expression="perplexed", pupil_dx=1.8, prop="account_book_closed"), 340, 1335)

    else:  # EP002_S08
        # Hook: Australian Coat of Arms -> Government report pile -> Dignified non-anthropomorphic EMU_01 in Wheatbelt
        if u < 0.36:
            canvas = _vertical_env_plate("wa_map_campion").copy()
            d = ImageDraw.Draw(canvas, "RGBA")
            d.rounded_rectangle([70, 420, 1010, 1190], radius=16, fill=(*hex_to_rgb(EP002_PALETTE["parchment_card"]), 246), outline=hex_to_rgb(EP002_PALETTE["ink"]), width=4)
            coa = render_australian_coat_of_arms(width_px=840)
            canvas.alpha_composite(coa, ((VW - coa.width) // 2, 515))
        elif u < 0.66:
            canvas = _vertical_env_plate("gov_office").copy()
            _paste_grounded(canvas, render_ep002_human("gov_official", height_px=580, facing=1, seated=True, expression="exasperated"), 440, 1305)
        else:
            canvas = _vertical_env_plate("wheatfield_golden").copy()
            _paste_grounded(canvas, render_emu(height_px=670, facing=1, is_emu01=True, pose_mode="alert"), 540, 1320)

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
        print(f"[{code}] Rendered {n_frames} vertical frames ({sh['duration_sec']}s) in {wall_s}s", flush=True)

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


def build_all_ep002_shorts(workers: int = 2, force: bool = False) -> List[Dict[str, Any]]:
    tl = load_json(EP_DIR / "timeline.json")
    SHORTS_DIR.mkdir(parents=True, exist_ok=True)
    tasks = [(sh, force) for sh in tl["shorts_audio"]]
    with mp.Pool(processes=workers) as pool:
        records = list(pool.imap(_render_single_short_worker, tasks))

    manifest = {
        "episode_id": "ep002_great_emu_war",
        "archive_entry": "002",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(records),
        "recommended_cadence": "2 Shorts per day over 4 days (7:00 PM Central & 9:00 PM Central) following Episode 002 public release",
        "related_video_action": "Attach Episode 002 ('Australia Went to War With Birds. It Didn't Go Well.') as Related Video in YouTube Studio",
        "shorts": records,
    }
    save_json(SHORTS_DIR / "shorts_manifest.json", manifest)
    return records


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--thumbnails-only", action="store_true")
    ap.add_argument("--shorts-only", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    out: Dict[str, Any] = {}
    if not args.shorts_only:
        out["thumbnails"] = build_ep002_thumbnails()
    if not args.thumbnails_only:
        out["shorts_count"] = len(build_all_ep002_shorts(workers=args.workers, force=args.force))
    print(json.dumps(out, indent=2))
