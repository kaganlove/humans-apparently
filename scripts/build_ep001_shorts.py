#!/usr/bin/env python3
"""Build 3 Intentional Vertical 1080x1920 @ 24 fps Promotional Shorts for Episode 001: Derinkuyu.

Preserves the Paper Archive visual aesthetic and approved V7.3 E6 narration (0 extra ElevenLabs credits),
uses purpose-built 9:16 vertical compositions (never a lazy blind center crop), renders minimal readable
Paper Archive mobile captions inside YouTube Shorts safe zones, and stages titles, descriptions, and
related-video links in `episodes/ep001_derinkuyu/publication/shorts/` (`publish_authorized: false`).
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import re
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.pacing import _synth_matched_room_fill  # noqa: E402
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402
from src.paper_archive.characters import (  # noqa: E402
    POSE_LIBRARY,
    CharacterPose,
    render_character_sprite,
    render_cutout_chicken,
    render_cutout_goat,
)
from src.paper_archive.ep001_scenes import (  # noqa: E402
    _build_seg01_descent_plate,
    _build_seg08_basement_plate,
    _build_seg08_reveal_plate,
    _calm_cam_curve,
)
from src.paper_archive.ep001_v72_scenes import _build_v72_basement_window_room  # noqa: E402
from src.paper_archive.palette import PALETTE, hex_to_rgb, load_archive_font  # noqa: E402
from src.paper_archive.scenes import cosine_ease  # noqa: E402
from src.paper_archive.scenes_v61 import build_v61_reception_layers, build_v61_threshold_layers  # noqa: E402
from src.paper_archive.textures import apply_paper_stock_grain  # noqa: E402

VW, VH = 1080, 1920
FPS = 24
SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS  # 2000


def _read_stereo_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        return arr.reshape(-1, 2)
    return np.column_stack([arr, arr])


def _write_stereo_48k(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(stereo, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.ravel().tobytes())


def _parse_srt(srt_path: Path) -> List[Dict[str, Any]]:
    txt = srt_path.read_text(encoding="utf-8")
    pat = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})")
    out: List[Dict[str, Any]] = []
    for blk in txt.strip().split("\n\n"):
        lines = blk.strip().splitlines()
        if len(lines) < 3:
            continue
        m = pat.search(lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        words = " ".join(lines[2:]).split()
        # Split long 14-word SRT cues into crisp 5-7 word mobile caption beats
        mid = len(words) // 2
        if len(words) > 8:
            c1, c2 = " ".join(words[:mid]), " ".join(words[mid:])
            tm = s + (e - s) * (len(c1) / float(max(1, len(c1) + len(c2))))
            out.append({"start": s, "end": tm - 0.02, "text": c1})
            out.append({"start": tm, "end": e, "text": c2})
        else:
            out.append({"start": s, "end": e, "text": " ".join(words)})
    return out


def _draw_vertical_archive_chrome_and_caption(
    canvas: Image.Image,
    eyebrow_tag: str,
    caption_txt: Optional[str],
    show_footer_cta: bool = False,
) -> Image.Image:
    """Apply subtle Paper Archive border, safe-zone header pill, and minimal high-contrast mobile caption."""
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])

    # Subtle outer archival double hairline border
    d.rectangle([18, 18, VW - 19, VH - 19], outline=(*ink, 190), width=4)
    d.rectangle([28, 28, VW - 29, VH - 29], outline=(*teal, 130), width=2)

    # Safe-zone top header badge (y = 142, clear of YouTube Shorts top status/search bar)
    f_tag = load_archive_font("mono_medium", 22)
    bb = d.textbbox((0, 0), eyebrow_tag, font=f_tag)
    tw = bb[2] - bb[0] + 38
    th = bb[3] - bb[1] + 22
    tx0 = (VW - tw) // 2
    ty0 = 142
    d.rounded_rectangle([tx0 + 3, ty0 + 4, tx0 + tw + 3, ty0 + th + 4], radius=7, fill=(14, 16, 18, 120))
    d.rounded_rectangle([tx0, ty0, tx0 + tw, ty0 + th], radius=7, fill=(*ivory, 238), outline=ink, width=3)
    d.text((tx0 + 19, ty0 + 9), eyebrow_tag, fill=teal, font=f_tag)

    # Minimal readable mobile caption card in lower-middle safe zone (y ~ 1435, clear of bottom Shorts UI & right icons!)
    if caption_txt:
        f_cap = load_archive_font("sans_bold", 37)
        words = caption_txt.split()
        lines: List[str] = []
        cur: List[str] = []
        for w in words:
            test = " ".join(cur + [w])
            if d.textbbox((0, 0), test, font=f_cap)[2] > 760 and cur:
                lines.append(" ".join(cur))
                cur = [w]
            else:
                cur.append(w)
        if cur:
            lines.append(" ".join(cur))

        line_h = 48
        max_lw = max(d.textbbox((0, 0), ln, font=f_cap)[2] for ln in lines)
        cw = min(880, max_lw + 56)
        ch = len(lines) * line_h + 32
        cx0 = (VW - cw) // 2
        cy0 = 1445 - ch // 2
        d.rounded_rectangle([cx0 + 5, cy0 + 6, cx0 + cw + 5, cy0 + ch + 6], radius=10, fill=(12, 14, 16, 150))
        d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=10, fill=(*ivory, 246), outline=ink, width=4)
        for li, ln in enumerate(lines):
            lw = d.textbbox((0, 0), ln, font=f_cap)[2]
            d.text((VW // 2 - lw // 2, cy0 + 14 + li * line_h), ln, fill=ink, font=f_cap)

    if show_footer_cta:
        cta = "FULL ENTRY 001 ON HUMANS, APPARENTLY"
        f_cta = load_archive_font("mono_medium", 21)
        cbb = d.textbbox((0, 0), cta, font=f_cta)
        ctw = cbb[2] - cbb[0] + 38
        cth = cbb[3] - cbb[1] + 20
        cx0 = (VW - ctw) // 2
        cy0 = 1545
        d.rounded_rectangle([cx0, cy0, cx0 + ctw, cy0 + cth], radius=6, fill=(*terra, 240), outline=ink, width=3)
        d.text((cx0 + 19, cy0 + 8), cta, fill=ivory, font=f_cta)

    return canvas.convert("RGB")


# ---------------------------------------------------------------------------
# INTENTIONAL 1080x1920 VERTICAL SCENE COMPOSERS FOR EACH SHORT
# ---------------------------------------------------------------------------
def _caption_at(cues: List[Dict[str, Any]], t: float) -> Optional[str]:
    for c in cues:
        if c["start"] <= t <= c["end"]:
            return c["text"]
    return None


def render_short01_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    """Short 01 (1080x1920): Full Multi-Tier Vertical Geological Cutaway -> Basement Shutters Facing Solid Rock!"""
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.2

    # Beat 1 & 2 (0 .. 72%): Tall 1080x1920 vertical cross-section revealing 4+ stacked levels simultaneously!
    if u < 0.72:
        u_sub = u / 0.72
        plate = _build_seg01_descent_plate()  # 2400 x 2160 native tall geological section!
        top_y = int(round(0 + (2160 - VH) * _calm_cam_curve(u_sub, hold_in=0.22, hold_out=0.14)))
        left_x = int(round(660 - 25 * cosine_ease(u_sub)))  # Centered on the central vertical shaft & twin cavern tiers!
        canvas = plate.crop((left_x, top_y, left_x + VW, top_y + VH)).copy()

        # Surface resident strolling above hidden caves
        if top_y < 240:
            vp = CharacterPose(
                outfit="villager_1963", expression="deadpan_neutral", hand_front="relaxed_hang",
                facing=1, hip_front=11.0 * math.sin(t * 3.4), hip_back=-11.0 * math.sin(t * 3.4),
            )
            vspr = render_character_sprite(vp, style_mode="cutout", height_px=175)
            canvas.alpha_composite(vspr, (int(780 + t * 20.0) - left_x, 682 - top_y - int(175 * 0.905)))

        # Populated subterranean tiers visible simultaneously in 9:16 vertical stack!
        canvas.alpha_composite(render_cutout_goat(facing=1, brace=0, height_px=130), (745 - left_x, 1010 - top_y - int(130 * 0.90)))
        kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=205)
        canvas.alpha_composite(kspr, (875 - left_x - int(t * 5.0), 1360 - top_y - int(205 * 0.905)))
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="parcel_hold", facing=-1, hip_front=8.0 * math.sin(t * 3.0))
        espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
        canvas.alpha_composite(espr, (int(1560 - t * 9.0) - left_x, 1730 - top_y - int(195 * 0.905)))

        return _draw_vertical_archive_chrome_and_caption(canvas, "ARCHIVE 001 · DERINKUYU (~85 m DEEP)", cap, cta)

    # Beat 3 (72% .. 100%): Vertical 1080x1920 Portrait Framing of the Basement Rock-Window Gag!
    u_win = (u - 0.72) / 0.28
    room = _build_v72_basement_window_room()  # 2400 x 1350
    # Compose tall 1080x1920 vertical cavern chamber with deep volcanic tuff overhead & below
    canvas = Image.new("RGBA", (VW, VH), (*hex_to_rgb(PALETTE["charcoal_deep"]), 255))
    canvas = apply_paper_stock_grain(canvas, strength=11.0, seed=7401, laid_lines=False)
    # Crop x=760..1840 (1080px wide centering Nikephoros @ 1085 and Rock Window @ 1350!) and place at y=285..1635
    crop_x = 745
    room_slice = room.crop((crop_x, 0, crop_x + VW, 1350)).copy()
    canvas.alpha_composite(room_slice, (0, 260))

    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    wsx = 1350 - crop_x
    wsy = 260 + 635
    half_w, half_h = 140, 145
    u_open = cosine_ease(min(1.0, max(0.0, (u_win - 0.10) / 0.25)))
    wood = hex_to_rgb(PALETTE["ochre_umber"])
    if u_open < 0.5:
        cov_w = int(round(half_w * (1.0 - 1.5 * u_open)))
        lx0, lx1 = wsx - half_w, wsx - half_w + max(20, cov_w)
        rx0, rx1 = wsx + half_w - max(20, cov_w), wsx + half_w
    else:
        out_w = int(round(56 * ((u_open - 0.5) * 2.0) + 18))
        lx0, lx1 = wsx - half_w - out_w, wsx - half_w
        rx0, rx1 = wsx + half_w, wsx + half_w + out_w
    d.rectangle([lx0, wsy - half_h, lx1, wsy + half_h], fill=wood, outline=ink, width=3)
    d.rectangle([rx0, wsy - half_h, rx1, wsy + half_h], fill=wood, outline=ink, width=3)
    for sy_slat in range(wsy - half_h + 24, wsy + half_h - 18, 26):
        d.line([(lx0 + 6, sy_slat), (lx1 - 6, sy_slat)], fill=ink, width=2)
        d.line([(rx0 + 6, sy_slat), (rx1 - 6, sy_slat)], fill=ink, width=2)

    side = cosine_ease(min(1.0, max(0.0, (u_win - 0.48) / 0.18)))
    kp = CharacterPose(
        outfit="keeper_terracotta",
        expression="weary_side_eye" if u_win >= 0.48 else "deadpan_neutral",
        hand_front="brace_push" if u_win < 0.35 else "relaxed_hang",
        prop_front="cup" if u_win >= 0.35 else "none",
        facing=1,
        pupil_dx=4.5 - 8.8 * side,
        lid_drop=6.5 if 0.48 <= u_win <= 0.53 else (3.4 if u_win > 0.53 else 0.5),
        brow_tilt=-6.0 * side,
    )
    kspr = render_character_sprite(kp, style_mode="cutout", height_px=450)
    canvas.alpha_composite(kspr, (1045 - crop_x - kspr.width // 2, 260 + 995 - int(450 * 0.905)))
    return _draw_vertical_archive_chrome_and_caption(canvas, "25 STORIES OF BASEMENT", cap, cta)


def render_short02_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    """Short 02 (1080x1920): Stacked Two-Tier Vertical Diorama (Intruders + Rolling Stone Door) -> Courier Parcel Gag!"""
    from src.paper_archive.ep001_v72_scenes import _delegate_to_v71_dc_scene

    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    canvas = Image.new("RGBA", (VW, VH), (*hex_to_rgb(PALETTE["charcoal_deep"]), 255))
    canvas = apply_paper_stock_grain(canvas, strength=11.0, seed=7402, laid_lines=False)
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])

    if u < 0.56:
        # Beat 1: Purpose-Built Stacked Two-Level Vertical Subterranean Diorama!
        # Upper Panel (y=235..735): Narrow Single-File Choke Corridor Cutaway (DC_02)
        u_sub = u / 0.56
        dc2 = _delegate_to_v71_dc_scene("DC_02", u_sub, max(2, int(total_frames * 0.56)))
        # Intentionally track the stooped single-file intruders & stone wheel (x=360..1620 -> 960x500)
        up_crop = dc2.crop((380, 320, 1580, 920)).resize((960, 480), Image.Resampling.LANCZOS)
        canvas.paste(up_crop, (60, 238))
        d.rectangle([60, 238, 1020, 718], outline=ink, width=4)
        d.rectangle([66, 244, 1014, 712], outline=teal, width=2)

        # Lower Panel (y=752..1342): Nikephoros Bracing & Rolling the Circular Stone Door Shut + Dropping Oak Bar (DC_01)
        dc1 = _delegate_to_v71_dc_scene("DC_01", u_sub, max(2, int(total_frames * 0.56)))
        # Dynamic horizontal camera pan tracking Nikephoros & the rolling millstone (x=490..1570)
        pan_x = int(round(520 - 95 * cosine_ease(u_sub)))
        lo_crop = dc1.crop((pan_x, 220, pan_x + 1040, 220 + 620)).resize((960, 572), Image.Resampling.LANCZOS)
        canvas.paste(lo_crop, (60, 754))
        d.rectangle([60, 754, 1020, 1326], outline=ink, width=4)
        return _draw_vertical_archive_chrome_and_caption(canvas, "ARCHIVE 001 · STONE BOLT-HOLE", cap, cta)

    # Beat 2 (56% .. 100%): Full Vertical Portrait Reframing on Courier, RECEPTION Plaque, Spy-Hole Slam & Parcel!
    u_gag = (u - 0.56) / 0.44
    dc3 = _delegate_to_v71_dc_scene("DC_03", u_gag, max(2, int(total_frames * 0.44)))
    # Frame courier + RECEPTION plaque + circular boulder + spy-hole cleanly in portrait stage (y=245..1335)
    gag_crop = dc3.crop((410, 80, 1490, 1080)).resize((960, 888), Image.Resampling.LANCZOS)
    canvas.paste(gag_crop, (60, 320))
    d.rectangle([60, 320, 1020, 1208], outline=ink, width=4)
    d.rectangle([68, 328, 1012, 1200], outline=teal, width=2)
    return _draw_vertical_archive_chrome_and_caption(canvas, "MEDIEVAL SECURITY VS. PARCELS", cap, cta)


def render_short03_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]]) -> Image.Image:
    """Short 03 (1080x1920): 1963 Basement Chicken Investigation (Explicitly Qualified as Unverified Folklore)!"""
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.2

    canvas = Image.new("RGBA", (VW, VH), (*hex_to_rgb(PALETTE["charcoal_deep"]), 255))
    canvas = apply_paper_stock_grain(canvas, strength=11.0, seed=7403, laid_lines=False)

    if u < 0.54:
        u_b = u / 0.54
        plate = _build_seg08_basement_plate()  # 2400 x 1350
        crop_x = int(round(720 + 95 * _calm_cam_curve(u_b, 0.14, 0.22)))
        canvas.alpha_composite(plate.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 240))

        confused = u_b >= 0.28
        vp = CharacterPose(
            outfit="villager_1963",
            expression="mild_disbelief" if confused else "deadpan_neutral",
            hand_front="lantern_grip", prop_front="trowel",
            facing=1, head_tilt=9.0 if confused else 2.0,
            sh_front=-38.0 + (18.0 * math.sin(t * 4.5) if not confused else 0.0),
            el_front=-42.0,
            brow_raise=4.5 if confused else 0.0,
            pupil_dx=5.0, pupil_dy=2.4,
        )
        vspr = render_character_sprite(vp, style_mode="cutout", height_px=475)
        canvas.alpha_composite(vspr, (1015 - crop_x - vspr.width // 2, 240 + 995 - int(475 * 0.905)))

        for h_idx, h_off in enumerate((0.08, 0.34)):
            if h_off <= u_b <= h_off + 0.48:
                hu = (u_b - h_off) / 0.48
                hwx = 1170.0 + 325.0 * hu
                hwy = 995.0 - 20.0 * abs(math.sin((t + h_idx * 0.4) * 6.0))
                hen = render_cutout_chicken(facing=1, stride=1 if int((t + h_idx) * 6) % 2 == 0 else -1, peck=0, height_px=126)
                if hwx > 1435.0:
                    fade = max(0.0, 1.0 - (hwx - 1435.0) / 60.0)
                    r, g, b, a = hen.split()
                    hen = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(p * fade))))
                canvas.alpha_composite(hen, (int(hwx) - crop_x - hen.width // 2, 240 + int(hwy) - int(hen.height * 0.88)))

        return _draw_vertical_archive_chrome_and_caption(canvas, "1963 · UNVERIFIED LOCAL FOLKLORE", cap, cta)

    # Beat 2 (54% .. 100%): Vertical Reveal Down the Ancient Staircase With Both Cutout Hens Perched Below!
    u_r = (u - 0.54) / 0.46
    plate = _build_seg08_reveal_plate()
    crop_x = int(round(460 + 130 * _calm_cam_curve(u_r, 0.14, 0.24)))
    canvas.alpha_composite(plate.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 240))

    vp = CharacterPose(
        outfit="villager_1963", expression="mild_disbelief", hand_front="lantern_grip", prop_front="lantern",
        facing=1, torso_lean=12.0 * cosine_ease(min(1.0, u_r / 0.45)), sh_front=-52.0, el_front=-28.0, brow_raise=4.5,
        pupil_dx=4.5 if u_r < 0.75 else -4.0,
    )
    vspr = render_character_sprite(vp, style_mode="cutout", height_px=465)
    canvas.alpha_composite(vspr, (645 - crop_x - vspr.width // 2, 240 + 995 - int(465 * 0.905)))

    for hi, (hx, hy) in enumerate([(1065, 1058), (1255, 1102)]):
        sx = hx - crop_x
        if -80 < sx < VW + 80:
            hen = render_cutout_chicken(facing=1 if hi == 0 else -1, stride=0, peck=1 if int(t * 2.5 + hi) % 3 == 0 else 0, height_px=124)
            canvas.alpha_composite(hen, (sx - hen.width // 2, 240 + hy - int(hen.height * 0.88)))

    return _draw_vertical_archive_chrome_and_caption(canvas, "1963 · UNVERIFIED LOCAL FOLKLORE", cap, cta)


_ACTIVE_SHORT_SPEC: Dict[str, Any] = {}


def _worker_short_frame(frame_idx: int) -> bytes:
    kind = _ACTIVE_SHORT_SPEC["short_id"]
    tot = _ACTIVE_SHORT_SPEC["total_frames"]
    cues = _ACTIVE_SHORT_SPEC["cues"]
    if kind == "short_01_underground_scale":
        return render_short01_frame(frame_idx, tot, cues).tobytes()
    if kind == "short_02_stone_door_parcel":
        return render_short02_frame(frame_idx, tot, cues).tobytes()
    return render_short03_frame(frame_idx, tot, cues).tobytes()


def _init_short_worker(spec: Dict[str, Any]) -> None:
    global _ACTIVE_SHORT_SPEC
    _ACTIVE_SHORT_SPEC = spec


def build_ep001_promotional_shorts(episode_id: str = "ep001_derinkuyu", preflight_only: bool = False, workers: int = 2) -> Dict[str, Any]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    shorts_dir = ep_path / "publication" / "shorts"
    shorts_dir.mkdir(parents=True, exist_ok=True)

    tl = load_json(rev_dir / "timeline_v7_3.json")
    smap = {s["segment_id"]: s for s in tl["segments"]}
    ep_audio = _read_stereo_48k(exp_dir / "audio_v7_3_episode_mix.wav")
    all_cues = _parse_srt(exp_dir / "subtitles_v7_3.srt")

    # 1. Prepare Short 01 Audio & Cues (Cold Open + 0.45s bridge + Seg 01 Body — skipping channel intro!)
    s1_cold = smap["seg_01_cold"]
    s1_body = smap["seg_01_body"]
    c_i0 = int(round(0.65 * SAMPLE_RATE))
    c_i1 = int(round((s1_cold["speech_end_sec"] + 0.35) * SAMPLE_RATE))
    b_i0 = int(round((s1_body["speech_start_sec"] - 0.12) * SAMPLE_RATE))
    b_i1 = int(round((s1_body["speech_end_sec"] + 0.95) * SAMPLE_RATE))
    bridge = np.column_stack([
        _synth_matched_room_fill(int(0.42 * SAMPLE_RATE), 0.00035, 7601),
        _synth_matched_room_fill(int(0.42 * SAMPLE_RATE), 0.00035, 7602),
    ])
    sh1_audio_raw = np.vstack([ep_audio[c_i0:c_i1], bridge, ep_audio[b_i0:b_i1]])
    sh1_frames = len(sh1_audio_raw) // SAMPLES_PER_FRAME
    sh1_audio = sh1_audio_raw[: sh1_frames * SAMPLES_PER_FRAME]

    t_cold_off = c_i0 / float(SAMPLE_RATE)
    t_body_shift = (len(ep_audio[c_i0:c_i1]) + len(bridge)) / float(SAMPLE_RATE) - (b_i0 / float(SAMPLE_RATE))
    sh1_cues: List[Dict[str, Any]] = []
    for c in all_cues:
        if c["end"] <= s1_cold["window_end_sec"]:
            sh1_cues.append({"start": max(0.0, c["start"] - t_cold_off), "end": c["end"] - t_cold_off, "text": c["text"]})
        elif s1_body["window_start_sec"] <= c["start"] <= s1_body["window_end_sec"]:
            sh1_cues.append({"start": c["start"] + t_body_shift, "end": c["end"] + t_body_shift, "text": c["text"]})

    # 2. Prepare Short 02 Audio & Cues (Seg 05 Stone Door & Parcel Delivery Joke)
    s5 = smap["seg_05"]
    s5_i0 = s5["start_frame"] * SAMPLES_PER_FRAME
    s5_i1 = s5["end_frame"] * SAMPLES_PER_FRAME
    sh2_audio = ep_audio[s5_i0:s5_i1]
    sh2_frames = s5["frame_count"]
    sh2_cues = [
        {"start": c["start"] - s5["window_start_sec"], "end": c["end"] - s5["window_start_sec"], "text": c["text"]}
        for c in all_cues if s5["window_start_sec"] - 0.1 <= c["start"] <= s5["window_end_sec"]
    ]

    # 3. Prepare Short 03 Audio & Cues (Seg 08 1963 Disappearing-Chickens Anecdote)
    s8 = smap["seg_08"]
    s8_i0 = s8["start_frame"] * SAMPLES_PER_FRAME
    s8_i1 = s8["end_frame"] * SAMPLES_PER_FRAME
    sh3_audio = ep_audio[s8_i0:s8_i1]
    sh3_frames = s8["frame_count"]
    sh3_cues = [
        {"start": c["start"] - s8["window_start_sec"], "end": c["end"] - s8["window_start_sec"], "text": c["text"]}
        for c in all_cues if s8["window_start_sec"] - 0.1 <= c["start"] <= s8["window_end_sec"]
    ]

    short_defs = [
        {
            "short_id": "short_01_underground_scale",
            "title": "Twenty-Five Stories of Basement (And Every Window Faces Rock)",
            "subject": "The extraordinary multi-level scale of Derinkuyu (~40–50 m floors, ~85 m well shaft)",
            "description": (
                "Beneath a quiet town in central Türkiye lies an underground refuge plunging roughly 85 meters "
                "at its deepest well shaft (with main visitor floors reaching 40–50 meters).\n\n"
                "Watch the full investigation — Archive Entry 001: Why Humans Built an Entire City Underground.\n\n"
                "Humanity remains under observation."
            ),
            "related_video_title": "Why Humans Built an Entire City Underground",
            "audio": sh1_audio,
            "total_frames": sh1_frames,
            "cues": sh1_cues,
        },
        {
            "short_id": "short_02_stone_door_parcel",
            "title": "Medieval Home Security vs. Expecting a Parcel",
            "subject": "Derinkuyu's single-file passages and rolling circular stone doors",
            "description": (
                "Derinkuyu's narrow bolt-holes forced intruders single-file toward circular stone wheels the size "
                "of dining tables that one defender could roll shut from the inside.\n\n"
                "Watch the full documentary — Archive Entry 001: Why Humans Built an Entire City Underground.\n\n"
                "Humanity remains under observation."
            ),
            "related_video_title": "Why Humans Built an Entire City Underground",
            "audio": sh2_audio,
            "total_frames": sh2_frames,
            "cues": sh2_cues,
        },
        {
            "short_id": "short_03_1963_chickens",
            "title": "The 1963 Disappearing-Chickens Rediscovery Story",
            "subject": "Qualified local folklore of how missing poultry led back into Derinkuyu in 1963",
            "description": (
                "Official records confirm Derinkuyu returned to wider modern notice in 1963. According to a popular "
                "(though archivally unverified) local story, it started with chickens vanishing through a basement wall.\n\n"
                "Watch the full documentary — Archive Entry 001: Why Humans Built an Entire City Underground.\n\n"
                "Humanity remains under observation."
            ),
            "related_video_title": "Why Humans Built an Entire City Underground",
            "audio": sh3_audio,
            "total_frames": sh3_frames,
            "cues": sh3_cues,
        },
    ]

    if preflight_only:
        for sd in short_defs:
            mid = int(sd["total_frames"] * 0.68)
            if sd["short_id"] == "short_01_underground_scale":
                im = render_short01_frame(int(sd["total_frames"] * 0.35), sd["total_frames"], sd["cues"])
                im2 = render_short01_frame(int(sd["total_frames"] * 0.85), sd["total_frames"], sd["cues"])
                im.save(shorts_dir / "preflight_short01_cutaway.jpg", "JPEG", quality=91)
                im2.save(shorts_dir / "preflight_short01_window.jpg", "JPEG", quality=91)
            elif sd["short_id"] == "short_02_stone_door_parcel":
                render_short02_frame(mid, sd["total_frames"], sd["cues"]).save(shorts_dir / "preflight_short02_parcel.jpg", "JPEG", quality=91)
            else:
                render_short03_frame(int(sd["total_frames"] * 0.32), sd["total_frames"], sd["cues"]).save(shorts_dir / "preflight_short03_chickens.jpg", "JPEG", quality=91)
        print("Saved vertical 1080x1920 preflight stills to", shorts_dir)
        return {}

    manifest_items: List[Dict[str, Any]] = []
    t_all0 = time.perf_counter()

    for sd in short_defs:
        sid = sd["short_id"]
        t0 = time.perf_counter()
        wav_p = shorts_dir / f"_{sid}.wav"
        mp4_p = shorts_dir / f"{sid}_1080x1920.mp4"
        poster_p = shorts_dir / f"{sid}_poster.jpg"
        _write_stereo_48k(wav_p, sd["audio"])

        worker_spec = {"short_id": sid, "total_frames": sd["total_frames"], "cues": sd["cues"]}
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{VW}x{VH}", "-r", str(FPS),
            "-i", "-",
            "-i", str(wav_p),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(mp4_p),
        ]
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        with mp.Pool(processes=workers, initializer=_init_short_worker, initargs=(worker_spec,)) as pool:
            for buf in pool.imap(_worker_short_frame, range(sd["total_frames"]), chunksize=10):
                proc.stdin.write(buf)
        proc.stdin.close()
        rc = proc.wait()
        wav_p.unlink(missing_ok=True)
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed on {sid} (exit {rc})")

        # Save representative vertical poster still
        _init_short_worker(worker_spec)
        Image.frombytes("RGB", (VW, VH), _worker_short_frame(int(sd["total_frames"] * 0.68))).save(poster_p, "JPEG", quality=91)
        wall = round(time.perf_counter() - t0, 2)
        dur_s = round(sd["total_frames"] / float(FPS), 2)
        sz_mb = round(mp4_p.stat().st_size / (1024 * 1024), 2)
        print(f"[{sid}] Rendered {sd['total_frames']} vertical 1080x1920 frames ({dur_s}s) in {wall}s ({sz_mb} MB)")

        manifest_items.append({
            "short_id": sid,
            "publish_authorized": False,
            "auto_publish_disabled": True,
            "resolution": "1080x1920",
            "aspect_ratio": "9:16",
            "fps": FPS,
            "duration_sec": dur_s,
            "frame_count": sd["total_frames"],
            "render_wall_sec": wall,
            "file_size_mb": sz_mb,
            "mp4_file": mp4_p.name,
            "poster_jpg": poster_p.name,
            "title": sd["title"],
            "subject": sd["subject"],
            "description": sd["description"],
            "related_video_recommendation": sd["related_video_title"],
            "elevenlabs_new_credits_consumed": 0,
        })

    manifest = {
        "episode_id": episode_id,
        "channel": "Humans, Apparently",
        "auto_publish_shorts": False,
        "reframing_method": "Intentional native 1080x1920 Paper Archive vertical composition (zero blind widescreen cropping)",
        "total_render_wall_sec": round(time.perf_counter() - t_all0, 2),
        "elevenlabs_credits_consumed": 0,
        "shorts": manifest_items,
    }
    save_json(shorts_dir / "shorts_manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    build_ep001_promotional_shorts(preflight_only=args.preflight, workers=args.workers)


if __name__ == "__main__":
    main()
