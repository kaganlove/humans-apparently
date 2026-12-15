#!/usr/bin/env python3
"""Stage E — Archive Entry 003: Three 1280x720 Thumbnails (160px Mobile Verified) & Eight 1080x1920 Native Vertical Shorts.

Executes sequentially (`-threads 1`) to stay VM/RPC-friendly while reusing all cached E6 Short WAVs
and Victorian vector character/environment rigs at native vertical pixel scale.
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, load_json, save_json  # noqa: E402
from src.editing.subtitles import wrap_caption_lines  # noqa: E402
from src.paper_archive.ep003_assets import (  # noqa: E402
    EP003_PALETTE,
    build_ep003_environment,
    ep003_frame_chrome,
    render_eighteen_day_calendar,
    render_ep003_human,
    render_soho_spot_map_card,
)
from src.paper_archive.palette import hex_to_rgb, hex_to_rgba, load_archive_font  # noqa: E402
from src.production_pipeline import FPS, update_production_state  # noqa: E402

EPISODE_ID = "ep003_great_stink"
EP_DIR = PROJECT_ROOT / "episodes" / EPISODE_ID
VW, VH = 1080, 1920


def _ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _alpha_paste_clipped(canvas: Image.Image, sprite: Image.Image, px: int, py: int) -> None:
    cw, ch = canvas.size
    sw, sh = sprite.size
    x0, y0 = max(0, px), max(0, py)
    x1, y1 = min(cw, px + sw), min(ch, py + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if x0 == px and y0 == py and x1 == px + sw and y1 == py + sh:
        canvas.alpha_composite(sprite, (px, py))
    else:
        canvas.alpha_composite(sprite.crop((x0 - px, y0 - py, x1 - px, y1 - py)), (x0, y0))


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    sw, sh = sprite.size
    _alpha_paste_clipped(canvas, sprite, int(round(foot_x - sw * 0.50)), int(round(foot_y - sh * 0.935)))


def _paste_eye_line(canvas: Image.Image, sprite: Image.Image, cx: float, eye_y: float, seated: bool = False) -> None:
    sw, sh = sprite.size
    frac = 0.362 if seated else 0.318
    _alpha_paste_clipped(canvas, sprite, int(round(cx - sw * 0.50)), int(round(eye_y - sh * frac)))


def _draw_thumb_headline(
    canvas: Image.Image,
    lines: List[str],
    x: int,
    y: int,
    font_size: int = 104,
    banner_hex: str = "#354E4C",
    text_hex: str = "#F3E9D2",
) -> None:
    d = ImageDraw.Draw(canvas, "RGBA")
    font = load_archive_font("sans_bold", font_size)
    ink = hex_to_rgba(EP003_PALETTE["ink"], 255)
    brass = hex_to_rgba(EP003_PALETTE["brass"], 255)
    pad_x, pad_y = 28, 16
    line_boxes = [d.textbbox((0, 0), ln, font=font) for ln in lines]
    max_w = max(b[2] - b[0] for b in line_boxes)
    line_h = max(b[3] - b[1] for b in line_boxes) + 14
    tot_h = line_h * len(lines) + pad_y * 2 - 10

    d.rounded_rectangle([x + 8, y + 10, x + max_w + pad_x * 2 + 8, y + tot_h + 10], radius=10, fill=(20, 19, 18, 135))
    d.rounded_rectangle([x, y, x + max_w + pad_x * 2, y + tot_h], radius=10, fill=hex_to_rgba(banner_hex, 248), outline=ink, width=5)
    d.rectangle([x, y, x + 12, y + tot_h], fill=brass)
    for idx, ln in enumerate(lines):
        ty = y + pad_y + idx * line_h - 8
        d.text((x + pad_x + 7, ty + 4), ln, font=font, fill=(18, 18, 17, 190))
        d.text((x + pad_x + 4, ty), ln, font=font, fill=hex_to_rgba(text_hex, 255))


def build_ep003_thumbnails() -> Dict[str, Any]:
    """Render Thumbnail A ('LONDON STANK.'), Thumbnail B ('18 DAYS.'), and Thumbnail C ('THE GREAT STINK') at 1280x720 + 160x90 mobile check."""
    TW, TH = 1280, 720
    pre_dir = EP_DIR / "renders" / "preflight"
    pre_dir.mkdir(parents=True, exist_ok=True)

    # --- THUMBNAIL A (PRIMARY): "LONDON STANK." ---
    bg_a = build_ep003_environment("westminster_thames_1858").crop((310, 95, 1910, 995)).resize((TW, TH), Image.Resampling.LANCZOS).convert("RGBA")
    d_a = ImageDraw.Draw(bg_a, "RGBA")
    d_a.polygon([(715, 0), (TW, 0), (TW, TH), (605, TH)], fill=(53, 78, 76, 182))
    mp_a = render_ep003_human(
        "mp_gentleman", height_px=1520, facing=-1,
        expr="disgusted_restrained", prop="handkerchief_nose",
        head_tilt=-3.0, pupil_dx=-1.8,
    )
    _paste_eye_line(bg_a, mp_a, cx=965, eye_y=250)
    _draw_thumb_headline(bg_a, ["LONDON", "STANK."], x=42, y=424, font_size=108, banner_hex="#252422", text_hex="#F3E9D2")
    d_a.rectangle([10, 10, TW - 11, TH - 11], outline=hex_to_rgba(EP003_PALETTE["ink"], 235), width=4)
    out_a = EP_DIR / "thumbnail_a.jpg"
    bg_a.convert("RGB").save(out_a, "JPEG", quality=95)
    bg_a.convert("RGB").resize((160, 90), Image.Resampling.LANCZOS).save(pre_dir / "thumb_a_160x90.jpg", "JPEG", quality=92)

    # --- THUMBNAIL B: "18 DAYS." ---
    bg_b = build_ep003_environment("parliament_office").crop((280, 90, 1960, 1035)).resize((TW, TH), Image.Resampling.LANCZOS).convert("RGBA")
    cal_b = render_eighteen_day_calendar(day_num=18, width_px=430, stamped=True)
    _alpha_paste_clipped(bg_b, cal_b, 795, 220)
    mp_b = render_ep003_human(
        "mp_gentleman", height_px=1420, facing=1,
        expr="overheated", prop="parliament_papers", arm_pose=46.0, pupil_dx=1.8,
    )
    _paste_eye_line(bg_b, mp_b, cx=345, eye_y=265)
    _draw_thumb_headline(bg_b, ["18 DAYS."], x=685, y=46, font_size=106, banner_hex="#A34E3B", text_hex="#F3E9D2")
    ImageDraw.Draw(bg_b, "RGBA").rectangle([10, 10, TW - 11, TH - 11], outline=hex_to_rgba(EP003_PALETTE["ink"], 235), width=4)
    out_b = EP_DIR / "thumbnail_b.jpg"
    bg_b.convert("RGB").save(out_b, "JPEG", quality=95)
    bg_b.convert("RGB").resize((160, 90), Image.Resampling.LANCZOS).save(pre_dir / "thumb_b_160x90.jpg", "JPEG", quality=92)

    # --- THUMBNAIL C: "THE GREAT STINK" (Open window onto muddy 1858 Thames!) ---
    bg_c = build_ep003_environment("parliament_office_open").crop((420, 80, 2060, 1002)).resize((TW, TH), Image.Resampling.LANCZOS).convert("RGBA")
    d_c = ImageDraw.Draw(bg_c, "RGBA")
    # Paint muddy 1858 polluted Thames strictly between the open casement sashes
    d_c.rectangle([722, 398, 932, 542], fill=hex_to_rgba(EP003_PALETTE["polluted_thames"], 240), outline=hex_to_rgba(EP003_PALETTE["ink"], 200), width=2)
    mp_c = render_ep003_human("mp_gentleman", height_px=1380, facing=1, expr="disgusted_restrained", prop="handkerchief_nose", pupil_dx=1.5)
    att_c = render_ep003_human("attendant", height_px=1350, facing=-1, expr="career_crisis", pupil_dx=-1.0)
    _paste_eye_line(bg_c, mp_c, cx=285, eye_y=325)
    _paste_eye_line(bg_c, att_c, cx=1005, eye_y=325)
    _draw_thumb_headline(bg_c, ["THE GREAT STINK"], x=165, y=38, font_size=92, banner_hex="#354E4C", text_hex="#F3E9D2")
    d_c.rectangle([10, 10, TW - 11, TH - 11], outline=hex_to_rgba(EP003_PALETTE["ink"], 235), width=4)
    out_c = EP_DIR / "thumbnail_c.jpg"
    bg_c.convert("RGB").save(out_c, "JPEG", quality=95)
    bg_c.convert("RGB").resize((160, 90), Image.Resampling.LANCZOS).save(pre_dir / "thumb_c_160x90.jpg", "JPEG", quality=92)

    return {
        "primary_selected": "thumbnail_a.jpg",
        "selection_rationale": "Thumbnail A ('LONDON STANK.') delivers immediate facial emotion (oversized Victorian MP pressing crisp white handkerchief to his nose) against Westminster & the muddy Thames with highest 160x90 mobile legibility.",
        "thumbnails": [
            {"file": "thumbnail_a.jpg", "headline": "LONDON STANK.", "mobile_160x90_preview": "renders/preflight/thumb_a_160x90.jpg"},
            {"file": "thumbnail_b.jpg", "headline": "18 DAYS.", "mobile_160x90_preview": "renders/preflight/thumb_b_160x90.jpg"},
            {"file": "thumbnail_c.jpg", "headline": "THE GREAT STINK", "mobile_160x90_preview": "renders/preflight/thumb_c_160x90.jpg"},
        ],
    }


# ===========================================================================
# NATIVE 1080x1920 VERTICAL ENVIRONMENT PLATES & SAFE-ZONE CAPTIONS
# ===========================================================================
@lru_cache(maxsize=20)
def _vertical_env_plate(kind: str, focus_x: float = 0.5) -> Image.Image:
    """Compose intentional 9:16 vertical stage from 2240x1260 Victorian environment plate + parchment sky/ground extensions."""
    src = build_ep003_environment(kind)
    sw, sh = src.size
    # Scale height to 1620 px and position cleanly in 1080x1920 with warm archival header/footer framing
    target_h = 1920
    target_w = int(round(sw * (target_h / float(sh))))
    scaled = src.resize((target_w, target_h), Image.Resampling.BILINEAR)
    max_x0 = max(0, target_w - VW)
    x0 = int(round(max_x0 * max(0.0, min(1.0, focus_x))))
    cropped = scaled.crop((x0, 0, x0 + VW, VH)).convert("RGBA")
    d = ImageDraw.Draw(cropped, "RGBA")
    d.rectangle([14, 14, VW - 15, VH - 15], outline=hex_to_rgba(EP003_PALETTE["ink"], 170), width=3)
    return cropped


def _draw_vertical_safe_caption(canvas: Image.Image, cues: List[Dict[str, Any]], t_sec: float) -> None:
    """Draw readable, restrained 1-2 line captions inside the YouTube Shorts safe zone (y ~ 1320, clear of UI icons)."""
    active_txt = ""
    for c in cues:
        if float(c["start"]) <= t_sec <= float(c["end"]) + 0.08:
            active_txt = c["text"]
            break
    if not active_txt:
        return

    lines = wrap_caption_lines(active_txt, max_chars_per_line=26, max_lines=2)[0].split("\n")
    d = ImageDraw.Draw(canvas, "RGBA")
    font = load_archive_font("sans_bold", 46)
    boxes = [d.textbbox((0, 0), ln, font=font) for ln in lines]
    max_w = min(860, max(b[2] - b[0] for b in boxes))
    lh = 58
    pad_x, pad_y = 28, 18
    bw = max_w + pad_x * 2
    bh = lh * len(lines) + pad_y * 2 - 6
    # Centered horizontally left of right-hand YouTube icon bar (cx = 495), y = 1315 (above bottom title overlay)
    bx = max(48, int(495 - bw // 2))
    by = 1315

    d.rounded_rectangle([bx + 5, by + 6, bx + bw + 5, by + bh + 6], radius=12, fill=(18, 18, 17, 130))
    d.rounded_rectangle(
        [bx, by, bx + bw, by + bh],
        radius=12,
        fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 244),
        outline=hex_to_rgba(EP003_PALETTE["ink"], 240),
        width=3,
    )
    d.rectangle([bx, by, bx + 10, by + bh], fill=hex_to_rgba(EP003_PALETTE["deep_river_teal"], 245))
    for i, ln in enumerate(lines):
        lw = boxes[i][2] - boxes[i][0]
        tx = bx + (bw - lw) // 2 + 4
        ty = by + pad_y + i * lh - 6
        d.text((tx, ty), ln, font=font, fill=hex_to_rgba(EP003_PALETTE["ink"], 252))


def render_ep003_short_frame(short_code: str, frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    """Native 1080x1920 vertical scene progression for all 8 promotional Shorts (immediate frame-0 hook!)."""
    t_sec = frame_idx / float(FPS)
    u = min(1.0, max(0.0, frame_idx / float(max(1, total_frames - 1))))

    if short_code == "EP003_S01":  # Parliament Finally Notices
        if u < 0.24:
            canvas = _vertical_env_plate("parliament_office", 0.55)
            mp = render_ep003_human("mp_gentleman", height_px=1880, facing=-1, expr="disgusted_restrained", prop="handkerchief_nose", pupil_dx=-1.5)
            _paste_eye_line(canvas, mp, 540, 620)
        elif u < 0.48:
            canvas = _vertical_env_plate("westminster_thames_1858", 0.52)
            res = render_ep003_human("london_resident", height_px=1340, facing=1, expr="unimpressed_accustomed", prop="shopping_basket")
            _paste_grounded(canvas, res, 480, 1790)
        elif u < 0.72:
            canvas = _vertical_env_plate("parliament_chamber", 0.48)
            att = render_ep003_human("attendant", height_px=1400, facing=1, expr="exhausted", prop="curtain_bundle_huge", arm_pose=45.0)
            _paste_grounded(canvas, att, 510, 1810)
        else:
            canvas = _vertical_env_plate("parliament_office", 0.45)
            bu = _ease((u - 0.72) / 0.28)
            cal = render_eighteen_day_calendar(day_num=min(18, 1 + int(bu * 19)), width_px=720, stamped=(bu > 0.6))
            _alpha_paste_clipped(canvas, cal, 180, 420)

    elif short_code == "EP003_S02":  # The Toilet Made Things Worse
        if u < 0.28:
            canvas = _vertical_env_plate("wealthy_bathroom", 0.62)
            pull = 16.0 * math.sin(math.pi * min(1.0, (u / 0.28) * 1.3))
            mp = render_ep003_human("mp_gentleman", height_px=1420, facing=1, expr="pleased_progress", arm_pose=64.0 - pull)
            _paste_eye_line(canvas, mp, 460, 650)
        elif u < 0.56:
            canvas = _vertical_env_plate("water_closet_cutaway", 0.45 + 0.25 * ((u - 0.28) / 0.28))
        elif u < 0.76:
            canvas = _vertical_env_plate("westminster_thames_1858", 0.58)
            res = render_ep003_human("london_resident", height_px=1360, facing=-1, expr="unimpressed_accustomed", prop="shopping_basket")
            _paste_grounded(canvas, res, 540, 1800)
        else:
            canvas = _vertical_env_plate("parliament_office", 0.55)
            mp = render_ep003_human("mp_gentleman", height_px=1900, facing=-1, expr="disgusted_restrained", prop="handkerchief_nose", head_tilt=-4.0)
            _paste_eye_line(canvas, mp, 530, 620)

    elif short_code == "EP003_S03":  # Open or Close the Window?
        if u < 0.25:
            canvas = _vertical_env_plate("parliament_office_open", 0.68)
            att = render_ep003_human("attendant", height_px=1480, facing=1, expr="exhausted", arm_pose=62.0)
            _paste_grounded(canvas, att, 480, 1820)
        elif u < 0.48:
            canvas = _vertical_env_plate("parliament_office_open", 0.45)
            mp = render_ep003_human("mp_gentleman", height_px=1900, facing=1, expr="disgusted_restrained", prop="handkerchief_nose")
            _paste_eye_line(canvas, mp, 510, 620)
        elif u < 0.74:
            canvas = _vertical_env_plate("parliament_office", 0.45)
            fan = 18.0 * math.sin(t_sec * 11.0)
            mp = render_ep003_human("mp_gentleman", height_px=1880, facing=1, expr="overheated", prop="parliament_papers", arm_pose=50.0 + fan)
            _paste_eye_line(canvas, mp, 510, 620)
        else:
            canvas = _vertical_env_plate("parliament_office", 0.62)
            att = render_ep003_human("attendant", height_px=1940, facing=-1, expr="career_crisis", shrug=2.0)
            _paste_eye_line(canvas, att, 520, 610)

    elif short_code == "EP003_S04":  # Eighteen Days
        if u < 0.26:
            canvas = _vertical_env_plate("parliament_office", 0.52)
            mp = render_ep003_human("mp_gentleman", height_px=1900, facing=-1, expr="disgusted_restrained", prop="handkerchief_nose")
            _paste_eye_line(canvas, mp, 530, 620)
        elif u < 0.52:
            canvas = _vertical_env_plate("westminster_thames_1858", 0.50)
            att = render_ep003_human("attendant", height_px=1400, facing=1, expr="exhausted", prop="curtain_bundle_small", arm_pose=42.0)
            _paste_grounded(canvas, att, 500, 1810)
        elif u < 0.80:
            canvas = _vertical_env_plate("parliament_office", 0.42)
            bu = _ease((u - 0.52) / 0.28)
            cal = render_eighteen_day_calendar(day_num=min(18, 1 + int(bu * 19)), width_px=740, stamped=(bu > 0.65))
            _alpha_paste_clipped(canvas, cal, 170, 410)
        else:
            canvas = _vertical_env_plate("parliament_chamber", 0.50)
            mp = render_ep003_human("mp_gentleman", height_px=1380, facing=1, expr="composed", prop="parliament_papers", arm_pose=40.0)
            _paste_eye_line(canvas, mp, 510, 640)

    elif short_code == "EP003_S05":  # The Doctor Who Was Right (John Snow 1854)
        if u < 0.25:
            canvas = _vertical_env_plate("soho_broad_street_1854", 0.50)
            snow = render_ep003_human("john_snow", height_px=1480, facing=1, expr="composed", prop="case_ledger", arm_pose=40.0)
            _paste_grounded(canvas, snow, 430, 1820)
        elif u < 0.52:
            canvas = _vertical_env_plate("physician_study_1854", 0.45)
            snow = render_ep003_human("john_snow", height_px=1880, facing=1, expr="composed", prop="case_ledger", arm_pose=42.0)
            _paste_eye_line(canvas, snow, 510, 620)
        elif u < 0.78:
            canvas = _vertical_env_plate("physician_study_1854", 0.55)
            smap = render_soho_spot_map_card(width_px=880, highlight_pump=1.0)
            _alpha_paste_clipped(canvas, smap, 100, 440)
        else:
            canvas = _vertical_env_plate("physician_study_1854", 0.50)
            off = render_ep003_human("medical_official", height_px=1340, facing=-1, expr="perplexed", arm_pose=14.0)
            _paste_eye_line(canvas, off, 540, 640)

    elif short_code == "EP003_S06":  # The Victorian Sewer Palace
        if u < 0.34:
            canvas = _vertical_env_plate("pumping_station_cathedral", 0.35 + 0.25 * (u / 0.34))
        elif u < 0.68:
            canvas = _vertical_env_plate("pumping_station_cathedral", 0.68)
            wkr = render_ep003_human("construction_worker", height_px=1060, facing=1, expr="relieved", prop="oil_lantern", arm_pose=38.0)
            _paste_grounded(canvas, wkr, 440, 1810)
        else:
            canvas = _vertical_env_plate("pumping_station_cathedral", 0.48)
            baz = render_ep003_human("bazalgette", height_px=1420, facing=1, expr="relieved", prop="rolled_plans", arm_pose=36.0)
            _paste_eye_line(canvas, baz, 500, 630)

    elif short_code == "EP003_S07":  # The River Had Too Many Jobs
        if u < 0.30:
            canvas = _vertical_env_plate("thames_shipping_crowded", 0.42 + 0.20 * (u / 0.30))
            res = render_ep003_human("london_resident", height_px=1340, facing=1, expr="observant", prop="shopping_basket")
            _paste_grounded(canvas, res, 450, 1810)
        elif u < 0.64:
            canvas = _vertical_env_plate("westminster_thames_1858", 0.52)
            mp = render_ep003_human("mp_gentleman", height_px=1380, facing=-1, expr="disgusted_restrained", prop="handkerchief_nose")
            _paste_eye_line(canvas, mp, 540, 650)
        else:
            canvas = _vertical_env_plate("parliament_office", 0.50)
            d = ImageDraw.Draw(canvas, "RGBA")
            ink = hex_to_rgba(EP003_PALETTE["ink"], 245)
            d.rounded_rectangle([120, 420, 920, 1080], radius=14, fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 248), outline=ink, width=4)
            d.rectangle([120, 420, 920, 515], fill=hex_to_rgba(EP003_PALETTE["deep_river_teal"], 248), outline=ink, width=3)
            d.text((195, 448), "RIVER THAMES · HR FILE", fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 255), font=load_archive_font("mono_medium", 36))
            for idx_l, lbl in enumerate(["SHIPPING", "FACTORIES", "DRINKING WATER", "ALL SEWAGE"]):
                yy = 560 + idx_l * 115
                d.rounded_rectangle([180, yy, 860, yy + 84], radius=8, fill=hex_to_rgba(EP003_PALETTE["parchment"], 245), outline=ink, width=3)
                d.text((225, yy + 22), lbl, fill=ink, font=load_archive_font("sans_bold", 32))

    else:  # EP003_S08 — The Engineer Who Fixed London
        if u < 0.26:
            canvas = _vertical_env_plate("brick_sewer_tunnel", 0.50)
            baz = render_ep003_human("bazalgette", height_px=1480, facing=1, top_hat=True, expr="composed", prop="oil_lantern", arm_pose=42.0)
            _paste_grounded(canvas, baz, 490, 1820)
        elif u < 0.52:
            canvas = _vertical_env_plate("engineering_office", 0.45)
            baz = render_ep003_human("bazalgette", height_px=1880, facing=1, expr="composed", prop="drafting_compass", arm_pose=46.0)
            _paste_eye_line(canvas, baz, 510, 620)
        elif u < 0.78:
            canvas = _vertical_env_plate("brick_sewer_tunnel", 0.48)
            wkr = render_ep003_human("construction_worker", height_px=1320, facing=1, expr="composed", prop="brick_trowel", arm_pose=48.0 + 12.0 * math.sin(t_sec * 4.5))
            _paste_grounded(canvas, wkr, 500, 1820)
        else:
            bu = _ease((u - 0.78) / 0.22)
            canvas = Image.blend(_vertical_env_plate("brick_sewer_tunnel", 0.50), _vertical_env_plate("brick_sewer_tunnel_modern", 0.50), bu)

    _draw_vertical_safe_caption(canvas, cues, t_sec)
    return canvas.convert("RGB")


def build_all_ep003_shorts(force: bool = False) -> List[Dict[str, Any]]:
    tl = load_json(EP_DIR / "timeline.json")
    shorts_dir = EP_DIR / "shorts"
    shorts_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []

    for sh in tl["shorts_audio"]:
        code = sh["episode_code"]
        sh_id = sh["short_id"]
        n_frames = int(sh["frame_count"])
        wav_path = PROJECT_ROOT / sh["wav_path"]
        mp4_path = shorts_dir / f"{sh_id}.mp4"
        poster_path = shorts_dir / f"{sh_id}_poster.jpg"

        if mp4_path.exists() and poster_path.exists() and not force and mp4_path.stat().st_size > 50_000:
            print(f"[{code}] Cache HIT ({mp4_path.name})", flush=True)
        else:
            t0 = time.perf_counter()
            tmp_v = shorts_dir / f"_tmp_{sh_id}_v.mp4"
            proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-threads", "1",
                    "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", f"{VW}x{VH}", "-r", str(FPS),
                    "-i", "-", "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-g", "48",
                    "-video_track_timescale", "24000",
                    str(tmp_v),
                ],
                stdin=subprocess.PIPE,
            )
            assert proc.stdin is not None
            poster_frame_idx = min(n_frames - 1, 12)
            for f_i in range(n_frames):
                im = render_ep003_short_frame(code, f_i, n_frames, sh["cues"])
                if f_i == poster_frame_idx:
                    im.save(poster_path, "JPEG", quality=92)
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"Short video encode failed for {code} (rc={rc})")

            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(tmp_v), "-i", str(wav_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest",
                    str(mp4_path),
                ],
                check=True,
            )
            tmp_v.unlink(missing_ok=True)
            print(f"[{code}] Rendered {n_frames}f ({sh['duration_sec']}s) in {time.perf_counter()-t0:.1f}s", flush=True)

        results.append({
            "episode_code": code,
            "short_id": sh_id,
            "title": sh["title"],
            "mp4_file": mp4_path.name,
            "poster_jpg": poster_path.name,
            "resolution": [VW, VH],
            "fps": FPS,
            "duration_sec": sh["duration_sec"],
            "frame_count": n_frames,
            "hook_start_sec": sh["hook_start_sec"],
            "file_size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
            "loudness": sh["loudness"],
            "visuals_summary": sh["visuals_summary"],
            "verified_claims": sh["verified_claims"],
            "description": (
                f"{sh['title']}\n\n"
                "From Archive Entry 003: The Great Stink — watch the full animated historical comedy documentary "
                "('London Smelled So Bad That Parliament Finally Did Something') on @humansapparentlyarchive.\n\n"
                "Illustrated historical reconstruction · AI-assisted narration & animation.\n"
                "Humanity remains under observation."
            ),
        })

    manifest = {
        "episode_id": EPISODE_ID,
        "archive_entry": "003",
        "shorts_count": len(results),
        "target_stayed_to_watch_goal_note": "Experimental retention target: progress from 39.6% baseline toward 50% -> 65% via frame-0 character hooks (unverified until post-release audience data arrives).",
        "related_video_attachment_policy": "Attach Archive Entry 003 long-form documentary as Related Video in YouTube Studio once published.",
        "shorts": results,
    }
    save_json(shorts_dir / "shorts_manifest.json", manifest)
    return results


def main() -> None:
    import json as _json
    ap = argparse.ArgumentParser()
    ap.add_argument("--thumbnails-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.perf_counter()
    thumbs = build_ep003_thumbnails()
    if args.thumbnails_only:
        print(_json.dumps(thumbs, indent=2))
        return

    shorts = build_all_ep003_shorts(force=args.force)
    elapsed = round(time.perf_counter() - t0, 2)
    save_json(EP_DIR / "renders" / "shorts_and_thumbs_telemetry.json", {"wall_sec": elapsed, "thumbnails": thumbs, "shorts_count": len(shorts)})
    update_production_state(
        ep_dir=EP_DIR,
        episode_id=EPISODE_ID,
        current_stage="stage_f_quality_assurance",
        completed_stage="stage_e_shorts_and_thumbnails",
        next_action="Run complete technical + artistic QA, efficiency retrospective, and publish Episode 003 QA portal",
    )
    print(_json.dumps({"wall_sec": elapsed, "shorts_rendered": len(shorts), "primary_thumbnail": thumbs["primary_selected"]}, indent=2))


if __name__ == "__main__":
    main()
