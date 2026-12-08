#!/usr/bin/env python3
"""Build Initial 6-Short Discovery & Channel Growth Batch (1080x1920 @ 24 fps) for Episode 001: Derinkuyu.

Creative & Editorial Standards:
1. Six standalone miniature *Humans, Apparently* episodes (20–45s each, immediate <2.0s curiosity hook):
   - EP001_S01 (`short_01_city_beneath_feet`): "An Entire City Beneath Your Feet"
   - EP001_S02 (`short_02_ancient_home_security`): "Ancient Home Security Was Brutal" [Priority Batch #1]
   - EP001_S03 (`short_03_chickens_discovered_city`): "The Chickens That Allegedly Discovered a City" [Priority Batch #2]
   - EP001_S04 (`short_04_breathe_underground`): "How Did Thousands Breathe Underground?"
   - EP001_S05 (`short_05_generous_rounding_error`): "History's Most Generous Rounding Error"
   - EP001_S06 (`short_06_underground_wine`): "Even Underground, Humans Needed Wine"
2. Native 1080x1920 (9:16) Paper Archive vertical compositions — never a blind widescreen center crop.
3. Reuses approved V7.3 E6 narration, subtle foley, characters, and SVG strata; synthesizes only five 1-sentence
   standalone E6 opening hooks (~531 chars total, cached permanently) so cold Shorts viewers get an immediate <2s hook
   with zero dangling pronouns.
4. All 6 Shorts staged in `episodes/ep001_derinkuyu/publication/shorts/` (`publish_authorized: false`) for owner review.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import re
import shutil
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

from src.audio.elevenlabs_client import ElevenLabsManager  # noqa: E402
from src.audio.mastering import measure_loudness, normalize_to_broadcast_wav  # noqa: E402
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
    _build_seg04_isolated_wells_plate,
    _build_seg04_shaft_plate,
    _build_seg06_winery_plate,
    _build_seg07_neighbors_plate,
    _build_seg08_basement_plate,
    _build_seg08_reveal_plate,
    _calm_cam_curve,
)
from src.paper_archive.ep001_v72_scenes import (  # noqa: E402
    _build_v72_basement_window_room,
    _build_v72_snug_refuge_chamber,
    _build_v72_stables_and_church_clean,
    _delegate_to_v71_dc_scene,
)
from src.paper_archive.palette import PALETTE, hex_to_rgb, load_archive_font  # noqa: E402
from src.paper_archive.scenes import cosine_ease  # noqa: E402
from src.paper_archive.textures import apply_paper_stock_grain  # noqa: E402

VW, VH = 1080, 1920
FPS = 24
SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS  # 2000

E6_VOICE_ID = "UBLHUGM5TXUP5zyPBpdS"
E6_SETTINGS = {
    "stability": 0.38,
    "similarity_boost": 0.85,
    "style": 0.24,
    "use_speaker_boost": True,
    "speed": 1.0,
}

EP001_PUBLIC_VIDEO_ID = "5J8mSKvTwhs"
EP001_PUBLIC_TITLE = "Why Humans Built an Entire City Underground"
EP001_PUBLIC_URL = f"https://youtu.be/{EP001_PUBLIC_VIDEO_ID}"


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


def _trim_stereo_silence(stereo: np.ndarray, thresh: float = 0.0035) -> Tuple[np.ndarray, float]:
    mono = np.abs(stereo).max(axis=1)
    idx = np.where(mono > thresh)[0]
    if len(idx) == 0:
        return stereo, 0.0
    pad_in = int(0.06 * SAMPLE_RATE)
    pad_out = int(0.08 * SAMPLE_RATE)
    i0 = max(0, int(idx[0]) - pad_in)
    i1 = min(len(stereo), int(idx[-1]) + pad_out)
    return stereo[i0:i1], i0 / float(SAMPLE_RATE)


def _master_short_audio(raw_stereo: np.ndarray, scratch_dir: Path, tag: str) -> Tuple[np.ndarray, Dict[str, float]]:
    scratch_dir.mkdir(parents=True, exist_ok=True)
    src_p = scratch_dir / f"_raw_{tag}.wav"
    dst_p = scratch_dir / f"_norm_{tag}.wav"
    tp_p = scratch_dir / f"_tp_{tag}.wav"
    _write_stereo_48k(src_p, raw_stereo)
    normalize_to_broadcast_wav(src_p, dst_p, target_i=-16.0, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(dst_p),
            "-af", "aresample=192000,alimiter=limit=0.82:level=false:attack=5:release=50,aresample=48000",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tp_p),
        ],
        check=True,
    )
    loud = measure_loudness(tp_p)
    mastered = _read_stereo_48k(tp_p)
    for p in (src_p, dst_p, tp_p):
        p.unlink(missing_ok=True)
    n_frames = len(mastered) // SAMPLES_PER_FRAME
    return mastered[: n_frames * SAMPLES_PER_FRAME], {
        "integrated_lufs": round(loud["input_i_lufs"], 2),
        "true_peak_dbtp": round(loud["input_tp_dbtp"], 2),
        "lra": round(loud["input_lra"], 2),
    }


def _synth_or_load_e6_hook(
    mgr: ElevenLabsManager,
    hook_id: str,
    text: str,
    next_text: str,
    hooks_dir: Path,
) -> Tuple[np.ndarray, List[Dict[str, Any]], float]:
    """Synthesize (or load from content-addressed cache) a 1-sentence E6 hook, loudness-matched to -16 LUFS."""
    hooks_dir.mkdir(parents=True, exist_ok=True)
    raw_wav = hooks_dir / f"{hook_id}_raw.wav"
    norm_wav = hooks_dir / f"{hook_id}_norm.wav"
    res = mgr.synthesize_segment_with_timestamps(
        segment_id=hook_id,
        text=text,
        voice_id=E6_VOICE_ID,
        voice_settings_dict=E6_SETTINGS,
        dst_wav_path=raw_wav,
        previous_text=None,
        next_text=next_text,
        account_remaining_credits=121624,
    )
    normalize_to_broadcast_wav(raw_wav, norm_wav, target_i=-16.1, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE)
    trimmed, _ = _trim_stereo_silence(_read_stereo_48k(norm_wav))
    dur = len(trimmed) / float(SAMPLE_RATE)

    words = text.split()
    cues: List[Dict[str, Any]] = []
    if len(words) > 8:
        mid = len(words) // 2
        c1, c2 = " ".join(words[:mid]), " ".join(words[mid:])
        tm = dur * (len(c1) / float(max(1, len(c1) + len(c2))))
        cues.append({"start": 0.04, "end": max(0.2, tm - 0.03), "text": c1})
        cues.append({"start": tm, "end": max(tm + 0.2, dur - 0.02), "text": c2})
    else:
        cues.append({"start": 0.04, "end": max(0.3, dur - 0.02), "text": text})

    billed = float(res.get("credits_used", 0.0) or 0.0)
    return trimmed, cues, billed


def _room_bridge(sec: float, seed_a: int, seed_b: int) -> np.ndarray:
    n = int(round(sec * SAMPLE_RATE))
    return np.column_stack([
        _synth_matched_room_fill(n, 0.00035, seed_a),
        _synth_matched_room_fill(n, 0.00035, seed_b),
    ])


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
        mid = len(words) // 2
        if len(words) > 8:
            c1, c2 = " ".join(words[:mid]), " ".join(words[mid:])
            tm = s + (e - s) * (len(c1) / float(max(1, len(c1) + len(c2))))
            out.append({"start": s, "end": tm - 0.02, "text": c1})
            out.append({"start": tm, "end": e, "text": c2})
        else:
            out.append({"start": s, "end": e, "text": " ".join(words)})
    return out


def _prepend_hook_to_slice(
    hook_audio: np.ndarray,
    hook_cues: List[Dict[str, Any]],
    pause_sec: float,
    body_audio: np.ndarray,
    body_cues: List[Dict[str, Any]],
    seed_base: int,
) -> Tuple[np.ndarray, List[Dict[str, Any]], float]:
    lead_in = _room_bridge(0.10, seed_base, seed_base + 1)
    bridge = _room_bridge(pause_sec, seed_base + 2, seed_base + 3)
    combined = np.vstack([lead_in, hook_audio, bridge, body_audio])
    t_hook_off = len(lead_in) / float(SAMPLE_RATE)
    t_body_off = (len(lead_in) + len(hook_audio) + len(bridge)) / float(SAMPLE_RATE)

    cues: List[Dict[str, Any]] = []
    for hc in hook_cues:
        cues.append({"start": hc["start"] + t_hook_off, "end": hc["end"] + t_hook_off, "text": hc["text"]})
    for bc in body_cues:
        if bc["end"] > 0.02:
            cues.append({"start": max(t_body_off, bc["start"] + t_body_off), "end": bc["end"] + t_body_off, "text": bc["text"]})
    return combined, cues, t_body_off


def _draw_vertical_archive_chrome_and_caption(
    canvas: Image.Image,
    eyebrow_tag: str,
    caption_txt: Optional[str],
    show_footer_cta: bool = False,
) -> Image.Image:
    """Apply Paper Archive double border, safe-zone eyebrow tag, and restrained high-contrast mobile caption."""
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])

    d.rectangle([18, 18, VW - 19, VH - 19], outline=(*ink, 190), width=4)
    d.rectangle([28, 28, VW - 29, VH - 29], outline=(*teal, 130), width=2)

    # Top safe-zone eyebrow badge (y=142, clear of Shorts top status/search UI)
    f_tag = load_archive_font("mono_medium", 21)
    bb = d.textbbox((0, 0), eyebrow_tag, font=f_tag)
    tw = bb[2] - bb[0] + 36
    th = bb[3] - bb[1] + 20
    tx0 = (VW - tw) // 2
    ty0 = 142
    d.rounded_rectangle([tx0 + 3, ty0 + 4, tx0 + tw + 3, ty0 + th + 4], radius=7, fill=(14, 16, 18, 120))
    d.rounded_rectangle([tx0, ty0, tx0 + tw, ty0 + th], radius=7, fill=(*ivory, 238), outline=ink, width=3)
    d.text((tx0 + 18, ty0 + 8), eyebrow_tag, fill=teal, font=f_tag)

    # Restrained mobile caption card in lower-middle safe zone (y ~ 1435, clear of Shorts bottom/right overlays)
    if caption_txt:
        f_cap = load_archive_font("sans_bold", 36)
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

        line_h = 46
        max_lw = max(d.textbbox((0, 0), ln, font=f_cap)[2] for ln in lines)
        cw = min(880, max_lw + 54)
        ch = len(lines) * line_h + 30
        cx0 = (VW - cw) // 2
        cy0 = 1440 - ch // 2
        d.rounded_rectangle([cx0 + 5, cy0 + 6, cx0 + cw + 5, cy0 + ch + 6], radius=10, fill=(12, 14, 16, 150))
        d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=10, fill=(*ivory, 246), outline=ink, width=4)
        for li, ln in enumerate(lines):
            lw = d.textbbox((0, 0), ln, font=f_cap)[2]
            d.text((VW // 2 - lw // 2, cy0 + 13 + li * line_h), ln, fill=ink, font=f_cap)

    if show_footer_cta:
        cta = "FULL ENTRY 001 · HUMANS, APPARENTLY"
        f_cta = load_archive_font("mono_medium", 20)
        cbb = d.textbbox((0, 0), cta, font=f_cta)
        ctw = cbb[2] - cbb[0] + 36
        cth = cbb[3] - cbb[1] + 18
        cx0 = (VW - ctw) // 2
        cy0 = 1545
        d.rounded_rectangle([cx0, cy0, cx0 + ctw, cy0 + cth], radius=6, fill=(*terra, 240), outline=ink, width=3)
        d.text((cx0 + 18, cy0 + 7), cta, fill=ivory, font=f_cta)

    return canvas.convert("RGB")


def _caption_at(cues: List[Dict[str, Any]], t: float) -> Optional[str]:
    for c in cues:
        if c["start"] <= t <= c["end"]:
            return c["text"]
    return None


def _new_vertical_rock_canvas(seed: int) -> Image.Image:
    canvas = Image.new("RGBA", (VW, VH), (*hex_to_rgb(PALETTE["charcoal_deep"]), 255))
    return apply_paper_stock_grain(canvas, strength=11.0, seed=seed, laid_lines=False)


# ===========================================================================
# 1. SHORT 01 — "An Entire City Beneath Your Feet" (Scale + Solid-Rock Window)
# ===========================================================================
def render_short01_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    if u < 0.72:
        u_sub = u / 0.72
        plate = _build_seg01_descent_plate()  # 2400 x 2160 native tall geological section
        top_y = int(round((2160 - VH) * _calm_cam_curve(u_sub, hold_in=0.20, hold_out=0.14)))
        left_x = int(round(660 - 25 * cosine_ease(u_sub)))
        canvas = plate.crop((left_x, top_y, left_x + VW, top_y + VH)).copy()

        if top_y < 240:
            vp = CharacterPose(
                outfit="villager_1963", expression="deadpan_neutral", hand_front="relaxed_hang",
                facing=1, hip_front=11.0 * math.sin(t * 3.4), hip_back=-11.0 * math.sin(t * 3.4),
            )
            vspr = render_character_sprite(vp, style_mode="cutout", height_px=175)
            canvas.alpha_composite(vspr, (int(780 + t * 20.0) - left_x, 682 - top_y - int(175 * 0.905)))

        canvas.alpha_composite(render_cutout_goat(facing=1, brace=0, height_px=130), (745 - left_x, 1010 - top_y - int(130 * 0.90)))
        kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=205)
        canvas.alpha_composite(kspr, (875 - left_x - int(t * 5.0), 1360 - top_y - int(205 * 0.905)))
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="parcel_hold", facing=-1, hip_front=8.0 * math.sin(t * 3.0))
        espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
        canvas.alpha_composite(espr, (int(1560 - t * 9.0) - left_x, 1730 - top_y - int(195 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "DERINKUYU · ~40–50 m FLOORS (~85 m WELL)", cap, cta)

    u_win = (u - 0.72) / 0.28
    room = _build_v72_basement_window_room()
    canvas = _new_vertical_rock_canvas(7401)
    crop_x = 745
    canvas.alpha_composite(room.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 260))

    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    wsx, wsy = 1350 - crop_x, 260 + 635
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


# ===========================================================================
# 2. SHORT 02 — "Ancient Home Security Was Brutal" (Priority Batch #1)
# ===========================================================================
def render_short02_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    canvas = _new_vertical_rock_canvas(7402)
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])

    if u < 0.62:
        # Stacked Two-Tier Vertical Diorama: Upper = Stooped Intruders Single-File; Lower = Nikephoros Rolling Stone Wheel
        u_sub = u / 0.62
        dc2 = _delegate_to_v71_dc_scene("DC_02", u_sub, max(2, int(total_frames * 0.62)))
        up_crop = dc2.crop((380, 320, 1580, 920)).resize((960, 480), Image.Resampling.LANCZOS)
        canvas.paste(up_crop, (60, 238))
        d.rectangle([60, 238, 1020, 718], outline=ink, width=4)
        d.rectangle([66, 244, 1014, 712], outline=teal, width=2)

        dc1 = _delegate_to_v71_dc_scene("DC_01", u_sub, max(2, int(total_frames * 0.62)))
        pan_x = int(round(520 - 95 * cosine_ease(u_sub)))
        lo_crop = dc1.crop((pan_x, 220, pan_x + 1040, 220 + 620)).resize((960, 572), Image.Resampling.LANCZOS)
        canvas.paste(lo_crop, (60, 754))
        d.rectangle([60, 754, 1020, 1326], outline=ink, width=4)
        return _draw_vertical_archive_chrome_and_caption(canvas, "DERINKUYU · ROLLING STONE DOORS", cap, cta)

    # Full Portrait Stage: Courier Knocking -> Spy-Hole Slam -> Setting Down Parcel -> Side-Eye!
    u_gag = (u - 0.62) / 0.38
    dc3 = _delegate_to_v71_dc_scene("DC_03", u_gag, max(2, int(total_frames * 0.38)))
    gag_crop = dc3.crop((410, 80, 1490, 1080)).resize((960, 888), Image.Resampling.LANCZOS)
    canvas.paste(gag_crop, (60, 320))
    d.rectangle([60, 320, 1020, 1208], outline=ink, width=4)
    d.rectangle([68, 328, 1012, 1200], outline=teal, width=2)
    return _draw_vertical_archive_chrome_and_caption(canvas, "ANCIENT SECURITY VS. PARCELS", cap, cta)


# ===========================================================================
# 3. SHORT 03 — "The Chickens That Allegedly Discovered a City" (Priority #2)
# ===========================================================================
def render_short03_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    # Beat 1 (Hook 0..body_split_u): Vertical cutaway contrasting quiet 1963 village house above forgotten caverns!
    if u < body_split_u:
        u_h = u / max(0.05, body_split_u)
        plate = _build_seg01_descent_plate()
        top_y = int(round(40 + 210 * cosine_ease(u_h)))
        left_x = 650
        canvas = plate.crop((left_x, top_y, left_x + VW, top_y + VH)).copy()
        # Two white hens strolling toward house basement on surface while glowing forgotten halls sit below!
        for hi in range(2):
            hen = render_cutout_chicken(facing=1, stride=1 if int((t + hi * 0.3) * 6) % 2 == 0 else -1, peck=0, height_px=96)
            canvas.alpha_composite(hen, (int(820 + hi * 95 + t * 28.0) - left_x, 682 - top_y - int(96 * 0.88)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "1963 · DERINKUYU REDISCOVERY", cap, cta)

    canvas = _new_vertical_rock_canvas(7403)
    u_body = (u - body_split_u) / max(0.05, 1.0 - body_split_u)

    if u_body < 0.54:
        u_b = u_body / 0.54
        plate = _build_seg08_basement_plate()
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

    u_r = (u_body - 0.54) / 0.46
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


# ===========================================================================
# 4. SHORT 04 — "How Did Thousands Breathe Underground?" (~55m Shaft + Wells)
# ===========================================================================
def render_short04_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    # Beat 1 (Hook 0..body_split_u): Snug chamber resident fanning himself anxiously for oxygen beneath ceiling duct!
    if u < body_split_u:
        canvas = _new_vertical_rock_canvas(7404)
        room = _build_v72_snug_refuge_chamber()  # 2400 x 1350 (ceiling flue at x=1420..1516)
        crop_x = 680
        canvas.alpha_composite(room.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 240))
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point", facing=-1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=430)
        canvas.alpha_composite(espr, (930 - crop_x - espr.width // 2, 240 + 995 - int(430 * 0.905)))

        fan = 15.0 * math.sin(t * 7.5)
        mp_pose = CharacterPose(
            outfit="mason_tunic", expression="stoic_exertion", hand_front="brace_push",
            facing=1, head_tilt=5.0, sh_front=-58.0 + fan, shoulder_shrug=3.5,
        )
        mspr = render_character_sprite(mp_pose, style_mode="cutout", height_px=455)
        canvas.alpha_composite(mspr, (1440 - crop_x - mspr.width // 2, 240 + 995 - int(455 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "DERINKUYU · SUBTERRANEAN AIR", cap, cta)

    u_body = (u - body_split_u) / max(0.05, 1.0 - body_split_u)

    # Beat 2 (0..0.46 of body): Native 1080x1920 Full-Height 5-Level ~55m Air & Water Shaft!
    if u_body < 0.46:
        u_sh = u_body / 0.46
        shaft = _build_seg04_shaft_plate()  # 1920 x 1960 native tall vertical plate!
        top_y = int(round(40 * cosine_ease(u_sh)))
        left_x = 420  # Centers shaft x=885..1035 cleanly at x=465..615 with side chambers flanking both sides!
        canvas = shaft.crop((left_x, top_y, left_x + VW, top_y + VH)).copy()
        d = ImageDraw.Draw(canvas, "RGBA")
        air_c = hex_to_rgb(PALETTE["parchment_ivory"])
        for ai in range(11):
            wy = 260 + int((ai * 140 + t * 95.0) % 1480)
            sy = wy - top_y
            if 190 < sy < VH - 140:
                cx_s = 960 - left_x
                d.line([(cx_s - 22, sy - 12), (cx_s, sy + 5), (cx_s + 22, sy - 12)], fill=air_c, width=4)

        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="cup", facing=-1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=185)
        canvas.alpha_composite(espr, (1085 - left_x, (420 + 2 * 265 + 135) - top_y - int(185 * 0.905)))
        kp = CharacterPose(outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="lantern", facing=1)
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=185)
        canvas.alpha_composite(kspr, (715 - left_x, (390 + 3 * 265 + 135) - top_y - int(185 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "~55 m AIR & WATER WELL SHAFT", cap, cta)

    # Beat 3 (0.46..1.00 of body): Vertical Over/Under Split-Earth Comedy — Baffled Raider Above vs Clean Well Toast Below!
    u_w = (u_body - 0.46) / 0.54
    canvas = _new_vertical_rock_canvas(7405)
    wells = _build_seg04_isolated_wells_plate()  # 1920 x 1080; right chamber & sealed well sit at x=1020..1690!
    crop_x = 815  # 815..1895 = 1080px wide centering sealed chamber x=1355 at screen x=540!
    well_col = wells.crop((crop_x, 0, crop_x + VW, 1080)).copy()

    # Paint sky parchment extension at top y=0..230 so the vertical frame feels completely native 9:16!
    d = ImageDraw.Draw(canvas, "RGBA")
    d.rectangle([0, 0, VW, 240], fill=(*hex_to_rgb(PALETTE["parchment_light"]), 255))
    canvas.alpha_composite(well_col, (0, 230))

    if u_w < 0.62:
        pace_x = (1220.0 - crop_x) + 165.0 * math.sin((u_w / 0.62) * math.pi)
        wlk = 12.0 * math.sin(t * 5.0)
        rp = CharacterPose(
            outfit="courier_ochre_slate", expression="stoic_exertion", hand_front="parcel_hold", prop_front="cup",
            facing=1 if u_w < 0.31 else -1, head_tilt=12.0, hip_front=wlk, hip_back=-wlk, pupil_dy=2.8,
        )
    else:
        pace_x = 1320.0 - crop_x
        shrug = 5.5 * cosine_ease(min(1.0, (u_w - 0.62) / 0.18))
        rp = CharacterPose(
            outfit="courier_ochre_slate", expression="mild_disbelief", hand_front="parcel_hold", prop_front="cup",
            facing=-1, head_tilt=8.0, shoulder_shrug=shrug, brow_raise=4.2, pupil_dx=-4.0,
        )
    rspr = render_character_sprite(rp, style_mode="cutout", height_px=275)
    canvas.alpha_composite(rspr, (int(pace_x), 230 + 425 - int(275 * 0.905)))

    sip = cosine_ease(min(1.0, max(0.0, (u_w - 0.36) / 0.30)))
    kp = CharacterPose(
        outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="cup",
        facing=-1, sh_front=-38.0 - 22.0 * sip, el_front=-58.0 - 12.0 * sip, brow_raise=3.0 * sip, pupil_dx=-3.8,
    )
    kspr = render_character_sprite(kp, style_mode="cutout", height_px=290)
    canvas.alpha_composite(kspr, (1475 - crop_x, 230 + 865 - int(290 * 0.905)))
    return _draw_vertical_archive_chrome_and_caption(canvas, "SURFACE-ISOLATED DEEP WELLS", cap, cta)


# ===========================================================================
# 5. SHORT 05 — "History's Most Generous Rounding Error" (20,000 vs ~2,000)
# ===========================================================================
def render_short05_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    # Beat 1 (Hook 0..body_split_u): Tall vertical multi-tier chamber cutaway
    if u < body_split_u:
        u_h = u / max(0.05, body_split_u)
        plate = _build_seg01_descent_plate()
        top_y = int(round(180 + 80 * cosine_ease(u_h)))
        left_x = 660
        canvas = plate.crop((left_x, top_y, left_x + VW, top_y + VH)).copy()
        kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=210)
        canvas.alpha_composite(kspr, (880 - left_x, 1360 - top_y - int(210 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "DERINKUYU · POPULATION AUDIT", cap, cta)

    u_body = (u - body_split_u) / max(0.05, 1.0 - body_split_u)
    canvas = _new_vertical_rock_canvas(7406)
    plate = _build_seg07_neighbors_plate()  # 2400 x 1350 centered at cx=1200
    crop_x = 660  # 660..1740 = 1080px wide centering 4m2 stone chamber!
    canvas.alpha_composite(plate.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 235))

    # Beat 2 (0..0.58 of body): Progressive 9-inhabitant + goat cramming ("20,000?") -> instant snap to 2 ("~2,000")!
    if u_body < 0.58:
        u_c = u_body / 0.58
        if u_c < 0.70:
            crowd_specs = [
                (0.00, "keeper_terracotta", 1, 1105.0, "mild_disbelief", "cup"),
                (0.00, "courier_ochre_slate", -1, 1295.0, "weary_side_eye", "none"),
                (0.10, "mason_tunic", 1, 955.0, "stoic_exertion", "pickaxe"),
                (0.15, "provisioner_teal", -1, 1445.0, "mild_disbelief", "goblet"),
                (0.24, "villager_1963", 1, 855.0, "weary_side_eye", "lantern"),
                (0.29, "tourist_modern", -1, 1545.0, "mild_disbelief", "none"),
                (0.38, "courier_ochre_slate", 1, 1025.0, "stoic_exertion", "parcel"),
                (0.43, "provisioner_teal", -1, 1375.0, "weary_side_eye", "none"),
                (0.48, "keeper_terracotta", 1, 1195.0, "mild_disbelief", "none"),
            ]
            for idx, (thresh, outfit, fac, wx, expr, prop) in enumerate(crowd_specs):
                if u_c >= thresh:
                    pop_in = cosine_ease(min(1.0, (u_c - thresh) / 0.07))
                    is_back = idx >= 6
                    wy = (955.0 if is_back else 995.0) + (1.0 - pop_in) * 26.0
                    cp = CharacterPose(
                        outfit=outfit, expression=expr,
                        hand_front="parcel_hold" if prop == "parcel" else "relaxed_hang",
                        prop_front=prop, facing=fac,
                        torso_lean=3.0 * math.sin(t * 3.0 + idx),
                        pupil_dx=-4.0 if idx % 2 == 0 else 4.0, brow_raise=3.5,
                    )
                    spr = render_character_sprite(cp, style_mode="cutout", height_px=400 if is_back else 440)
                    canvas.alpha_composite(spr, (int(wx) - crop_x - spr.width // 2, 235 + int(wy) - int(spr.height * 0.905)))
            if u_c >= 0.52:
                goat = render_cutout_goat(facing=1, brace=1, height_px=175)
                canvas.alpha_composite(goat, (815 - crop_x - goat.width // 2, 235 + 998 - int(175 * 0.90)))
            return _draw_vertical_archive_chrome_and_caption(canvas, "POPULAR CLAIM: 20,000 [UNVERIFIED]", cap, cta)

        # Snap to ~2,000 room-count estimate (Davide Tanasi [S10]): 2 relieved inhabitants!
        u_rel = cosine_ease(min(1.0, (u_c - 0.70) / 0.14))
        p_l = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang", prop_front="cup",
            facing=1, pelvis_y=20.0, shoulder_shrug=-3.0 * u_rel, pupil_dx=-3.5, brow_raise=2.0,
        )
        p_r = CharacterPose(
            outfit="courier_ochre_slate", expression="deadpan_neutral", hand_front="relaxed_hang",
            facing=-1, pelvis_y=20.0, shoulder_shrug=-3.0 * u_rel, pupil_dx=3.5,
        )
        sl = render_character_sprite(p_l, style_mode="cutout", height_px=445)
        sr = render_character_sprite(p_r, style_mode="cutout", height_px=445)
        canvas.alpha_composite(sl, (1010 - crop_x - sl.width // 2, 235 + 995 - int(445 * 0.905)))
        canvas.alpha_composite(sr, (1390 - crop_x - sr.width // 2, 235 + 995 - int(445 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "~2,000 ROOM ESTIMATE · UNCERTAIN", cap, cta)

    # Beat 3 (0.58..1.00 of body): Loud Chewing & Neighbor Inching Away across the stone room!
    u_n = (u_body - 0.58) / 0.42
    chew = 0.5 - 0.5 * math.cos(t * 6.8)
    p_chewer = CharacterPose(
        outfit="courier_ochre_slate", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="cup",
        facing=-1, pelvis_y=24.0, sh_front=-48.0 - 8.0 * chew, el_front=-64.0,
        head_tilt=-2.0 + 3.5 * chew, lid_drop=2.5, pupil_dx=2.0,
    )
    look_side = cosine_ease(min(1.0, max(0.0, (u_n - 0.22) / 0.16)))
    inch_away = cosine_ease(min(1.0, max(0.0, (u_n - 0.50) / 0.26)))
    blink = 6.8 if 0.44 <= u_n <= 0.49 else (1.5 + 3.0 * look_side)
    p_sufferer = CharacterPose(
        outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang",
        facing=1, pelvis_y=24.0, torso_lean=-6.0 * inch_away,
        pupil_dx=4.8 * look_side, lid_drop=blink, brow_tilt=-8.0 * look_side, brow_raise=2.5 * look_side,
    )
    ss = render_character_sprite(p_sufferer, style_mode="cutout", height_px=460)
    sc = render_character_sprite(p_chewer, style_mode="cutout", height_px=460)
    canvas.alpha_composite(ss, (int(1020 - 55.0 * inch_away) - crop_x - ss.width // 2, 235 + 995 - int(460 * 0.905)))
    canvas.alpha_composite(sc, (1385 - crop_x - sc.width // 2, 235 + 995 - int(460 * 0.905)))
    return _draw_vertical_archive_chrome_and_caption(canvas, "WEEK THREE UNDERGROUND", cap, cta)


# ===========================================================================
# 6. SHORT 06 — "Even Underground, Humans Needed Wine" (Stables/Church -> Winery)
# ===========================================================================
def render_short06_frame(frame_idx: int, total_frames: int, cues: List[Dict[str, Any]], body_split_u: float) -> Image.Image:
    t = frame_idx / float(FPS)
    dur = total_frames / float(FPS)
    u = frame_idx / float(max(1, total_frames - 1))
    cap = _caption_at(cues, t)
    cta = t >= dur - 3.0

    canvas = _new_vertical_rock_canvas(7407)
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])

    # Beat 1 (Hook 0..body_split_u): Nikephoros rolling giant circular stone door shut!
    if u < body_split_u:
        u_h = u / max(0.05, body_split_u)
        dc1 = _delegate_to_v71_dc_scene("DC_01", u_h, max(2, int(total_frames * body_split_u)))
        pan_x = int(round(510 - 90 * cosine_ease(u_h)))
        crop = dc1.crop((pan_x, 110, pan_x + 1020, 110 + 920)).resize((960, 866), Image.Resampling.LANCZOS)
        canvas.paste(crop, (60, 320))
        d.rectangle([60, 320, 1020, 1186], outline=ink, width=4)
        d.rectangle([68, 328, 1012, 1178], outline=teal, width=2)
        return _draw_vertical_archive_chrome_and_caption(canvas, "MEDIEVAL CAPPADOCIA · SIEGE REFUGE", cap, cta)

    u_body = (u - body_split_u) / max(0.05, 1.0 - body_split_u)

    # Beat 2 (0..0.42 of body): Vertical Two-Level Subterranean Slice (Upper Livestock Stable + Lower Cross-Shaped Church)!
    if u_body < 0.42:
        sc_plate = _build_v72_stables_and_church_clean()  # 1920 x 1080 centered at x=960
        crop_x = 420  # 420..1500 = 1080px wide centering both stable & cruciform church!
        sub = sc_plate.crop((crop_x, 0, crop_x + VW, 1080)).copy()
        canvas.alpha_composite(sub, (0, 250))
        goat = render_cutout_goat(facing=-1, brace=1 if int(t * 1.5) % 2 == 0 else 0, height_px=165)
        canvas.alpha_composite(goat, (595 - crop_x, 250 + 465 - int(165 * 0.90)))
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point", facing=1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=235)
        canvas.alpha_composite(espr, (1150 - crop_x, 250 + 465 - int(235 * 0.905)))
        kp = CharacterPose(outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="lantern", facing=1, hip_front=8.0 * math.sin(t * 2.8))
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=265)
        canvas.alpha_composite(kspr, (int(760 + t * 14.0) - crop_x, 250 + 995 - int(265 * 0.905)))
        return _draw_vertical_archive_chrome_and_caption(canvas, "STABLES, KITCHENS & CRUCIFORM CHURCH", cap, cta)

    # Beat 3 (0.42..1.00 of body): Native Vertical Rock-Cut Winery — Vintner + Goblet Swirl vs Exhausted Mason!
    u_w = (u_body - 0.42) / 0.58
    w_plate = _build_seg06_winery_plate()  # 2400 x 1350
    crop_x = int(round(390 + 65 * _calm_cam_curve(u_w, 0.14, 0.22)))  # Frames Eirene @ 585, Nikephoros @ 1215, Mason @ 1320!
    canvas.alpha_composite(w_plate.crop((crop_x, 0, crop_x + VW, 1350)).copy(), (0, 235))

    if 0.08 <= u_w <= 0.92:
        u_m = (u_w - 0.08) / 0.84
        if u_m < 0.38:
            m_wx = 1520.0 - 210.0 * (u_m / 0.38)
            st = 12.0 * math.sin(t * 4.5)
            mp_p = CharacterPose(
                outfit="mason_tunic", expression="stoic_exertion", hand_front="parcel_hold", prop_front="parcel",
                facing=-1, torso_lean=18.0, pelvis_y=12.0, hip_front=st, hip_back=-st,
            )
        elif u_m < 0.74:
            m_wx = 1310.0
            mp_p = CharacterPose(
                outfit="mason_tunic", expression="mild_disbelief", hand_front="parcel_hold", prop_front="parcel",
                facing=-1, torso_lean=6.0, head_tilt=-6.0, brow_raise=4.5, pupil_dx=4.5, shoulder_shrug=3.5,
            )
        else:
            m_wx = 1310.0 - 260.0 * ((u_m - 0.74) / 0.26)
            st = 12.0 * math.sin(t * 4.5)
            mp_p = CharacterPose(
                outfit="mason_tunic", expression="weary_side_eye", hand_front="parcel_hold", prop_front="parcel",
                facing=-1, torso_lean=18.0, pelvis_y=12.0, hip_front=st, hip_back=-st,
            )
        mspr = render_character_sprite(mp_p, style_mode="cutout", height_px=370)
        canvas.alpha_composite(mspr, (int(m_wx) - crop_x - mspr.width // 2, 235 + 978 - int(370 * 0.905)))

    press_bob = abs(math.sin(t * 3.2))
    ep = CharacterPose(
        outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point",
        facing=1, pelvis_y=8.0 * press_bob, torso_lean=6.0 * press_bob, sh_front=-42.0 - 12.0 * press_bob, brow_raise=2.5,
    )
    espr = render_character_sprite(ep, style_mode="cutout", height_px=445)
    canvas.alpha_composite(espr, (615 - crop_x - espr.width // 2, 235 + 995 - int(445 * 0.905)))

    toast = cosine_ease(min(1.0, max(0.0, (u_w - 0.28) / 0.28)))
    swirl = 6.0 * math.sin(t * 5.0) if 0.30 <= u_w <= 0.78 else 0.0
    kp = CharacterPose(
        outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="goblet",
        facing=-1, sh_front=-40.0 - 26.0 * toast, el_front=-56.0 - 14.0 * toast, wr_front=swirl,
        head_tilt=5.0 * toast, brow_raise=4.0 * toast, pupil_dx=3.5 if u_w < 0.65 else -3.8,
    )
    kspr = render_character_sprite(kp, style_mode="cutout", height_px=465)
    canvas.alpha_composite(kspr, (1135 - crop_x - kspr.width // 2, 235 + 995 - int(465 * 0.905)))
    return _draw_vertical_archive_chrome_and_caption(canvas, "ROCK-CUT WINERY UNDER SIEGE", cap, cta)


_ACTIVE_SHORT_SPEC: Dict[str, Any] = {}

RENDER_FN_MAP = {
    "short_01_city_beneath_feet": render_short01_frame,
    "short_02_ancient_home_security": render_short02_frame,
    "short_03_chickens_discovered_city": render_short03_frame,
    "short_04_breathe_underground": render_short04_frame,
    "short_05_generous_rounding_error": render_short05_frame,
    "short_06_underground_wine": render_short06_frame,
}


def _worker_short_frame(frame_idx: int) -> bytes:
    fn = RENDER_FN_MAP[_ACTIVE_SHORT_SPEC["short_id"]]
    return fn(
        frame_idx,
        _ACTIVE_SHORT_SPEC["total_frames"],
        _ACTIVE_SHORT_SPEC["cues"],
        _ACTIVE_SHORT_SPEC["body_split_u"],
    ).tobytes()


def _init_short_worker(spec: Dict[str, Any]) -> None:
    global _ACTIVE_SHORT_SPEC
    _ACTIVE_SHORT_SPEC = spec


def _audit_short_script_no_repetition(text: str) -> int:
    toks = re.findall(r"[a-z0-9']+", text.lower())
    seen = set()
    dups = 0
    for i in range(max(0, len(toks) - 4)):
        g = tuple(toks[i : i + 5])
        if g in seen:
            dups += 1
        seen.add(g)
    return dups


def build_ep001_promotional_shorts(
    episode_id: str = "ep001_derinkuyu",
    preflight_only: bool = False,
    workers: int = 2,
) -> Dict[str, Any]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    shorts_dir = ep_path / "publication" / "shorts"
    hooks_dir = ep_path / "audio" / "shorts_hooks_e6"
    scratch_dir = shorts_dir / "_scratch"
    shorts_dir.mkdir(parents=True, exist_ok=True)

    tl = load_json(rev_dir / "timeline_v7_3.json")
    smap = {s["segment_id"]: s for s in tl["segments"]}
    ep_audio = _read_stereo_48k(exp_dir / "audio_v7_3_episode_mix.wav")
    all_cues = _parse_srt(exp_dir / "subtitles_v7_3.srt")

    mgr = ElevenLabsManager()
    incremental_credits = 0.0

    # -----------------------------------------------------------------------
    # SHORT 1: "An Entire City Beneath Your Feet" (0 new credits, speech @ 0.14s)
    # -----------------------------------------------------------------------
    s1_cold = smap["seg_01_cold"]
    s1_body = smap["seg_01_body"]
    c_i0 = int(round(0.96 * SAMPLE_RATE))  # Speech starts @ 1.10s -> 0.14s immediate hook!
    c_i1 = int(round((s1_cold["speech_end_sec"] + 0.32) * SAMPLE_RATE))
    b_i0 = int(round((s1_body["speech_start_sec"] - 0.10) * SAMPLE_RATE))
    b_i1 = int(round((s1_body["speech_end_sec"] + 0.90) * SAMPLE_RATE))
    br1 = _room_bridge(0.42, 7601, 7602)
    sh1_raw = np.vstack([ep_audio[c_i0:c_i1], br1, ep_audio[b_i0:b_i1]])
    sh1_audio, sh1_loud = _master_short_audio(sh1_raw, scratch_dir, "s01")
    t_cold_off = c_i0 / float(SAMPLE_RATE)
    t_body_shift = (len(ep_audio[c_i0:c_i1]) + len(br1)) / float(SAMPLE_RATE) - (b_i0 / float(SAMPLE_RATE))
    sh1_cues: List[Dict[str, Any]] = []
    for c in all_cues:
        if c["end"] <= s1_cold["window_end_sec"]:
            sh1_cues.append({"start": max(0.0, c["start"] - t_cold_off), "end": c["end"] - t_cold_off, "text": c["text"]})
        elif s1_body["window_start_sec"] <= c["start"] <= s1_body["window_end_sec"]:
            sh1_cues.append({"start": c["start"] + t_body_shift, "end": c["end"] + t_body_shift, "text": c["text"]})

    # -----------------------------------------------------------------------
    # SHORT 2: "Ancient Home Security Was Brutal" (Priority Day 1, 12:00 PM Central)
    # -----------------------------------------------------------------------
    h2_txt = "In central Turkey, an entire underground city was engineered to stop invading armies cold."
    h2_aud, h2_cues, cr2 = _synth_or_load_e6_hook(mgr, "ep001_s02_hook_e6", h2_txt, "Suppose an army actually found the entrance.", hooks_dir)
    incremental_credits += cr2
    s5 = smap["seg_05"]
    s5_slice = ep_audio[s5["start_frame"] * SAMPLES_PER_FRAME : int(round((s5["speech_end_sec"] + 0.95) * SAMPLE_RATE))]
    s5_cues = [
        {"start": c["start"] - s5["window_start_sec"], "end": c["end"] - s5["window_start_sec"], "text": c["text"]}
        for c in all_cues if s5["window_start_sec"] - 0.1 <= c["start"] <= s5["window_end_sec"]
    ]
    sh2_raw, sh2_cues, sh2_split_t = _prepend_hook_to_slice(h2_aud, h2_cues, 0.46, s5_slice, s5_cues, 7610)
    sh2_audio, sh2_loud = _master_short_audio(sh2_raw, scratch_dir, "s02")

    # -----------------------------------------------------------------------
    # SHORT 3: "The Chickens That Allegedly Discovered a City" (Priority Day 1, 7:00 PM Central)
    # -----------------------------------------------------------------------
    h3_txt = "How do you lose an entire underground city beneath central Turkey, and find it again in nineteen sixty-three?"
    h3_aud, h3_cues, cr3 = _synth_or_load_e6_hook(
        mgr, "ep001_s03_hook_e6", h3_txt,
        "According to a popular local story, a homeowner knocking down a basement wall kept losing his chickens.", hooks_dir,
    )
    incremental_credits += cr3
    s8 = smap["seg_08"]
    s8_cut_sec = 234.92  # Clean 633ms silence boundary right before "According to a popular local story..."
    s8_slice = ep_audio[int(round(s8_cut_sec * SAMPLE_RATE)) : int(round((s8["speech_end_sec"] + 0.95) * SAMPLE_RATE))]
    s8_cues = [
        {"start": c["start"] - s8_cut_sec, "end": c["end"] - s8_cut_sec, "text": c["text"]}
        for c in all_cues if s8_cut_sec <= c["start"] <= s8["window_end_sec"]
    ]
    sh3_raw, sh3_cues, sh3_split_t = _prepend_hook_to_slice(h3_aud, h3_cues, 0.48, s8_slice, s8_cues, 7620)
    sh3_audio, sh3_loud = _master_short_audio(sh3_raw, scratch_dir, "s03")

    # -----------------------------------------------------------------------
    # SHORT 4: "How Did Thousands Breathe Underground?" (Day 2, 12:00 PM Central)
    # -----------------------------------------------------------------------
    h4_txt = "When entire communities hid dozens of meters underground in Derinkuyu, everyone faced one obvious problem: running out of air."
    h4_aud, h4_cues, cr4 = _synth_or_load_e6_hook(mgr, "ep001_s04_hook_e6", h4_txt, "So the builders cut vertical air shafts straight to the sky.", hooks_dir)
    incremental_credits += cr4
    s4 = smap["seg_04"]
    s4_slice = ep_audio[s4["start_frame"] * SAMPLES_PER_FRAME : int(round((s4["speech_end_sec"] + 0.95) * SAMPLE_RATE))]
    s4_cues = [
        {"start": c["start"] - s4["window_start_sec"], "end": c["end"] - s4["window_start_sec"], "text": c["text"]}
        for c in all_cues if s4["window_start_sec"] - 0.1 <= c["start"] <= s4["window_end_sec"]
    ]
    sh4_raw, sh4_cues, sh4_split_t = _prepend_hook_to_slice(h4_aud, h4_cues, 0.46, s4_slice, s4_cues, 7630)
    sh4_audio, sh4_loud = _master_short_audio(sh4_raw, scratch_dir, "s04")

    # -----------------------------------------------------------------------
    # SHORT 5: "History's Most Generous Rounding Error" (Day 2, 7:00 PM Central)
    # -----------------------------------------------------------------------
    h5_txt = "Beneath central Turkey lies Derinkuyu, an ancient underground city famous for one wildly inflated statistic."
    h5_aud, h5_cues, cr5 = _synth_or_load_e6_hook(mgr, "ep001_s05_hook_e6", h5_txt, "Popular accounts put the city's capacity at twenty thousand people.", hooks_dir)
    incremental_credits += cr5
    s7 = smap["seg_07"]
    s7_slice = ep_audio[s7["start_frame"] * SAMPLES_PER_FRAME : int(round((s7["speech_end_sec"] + 0.95) * SAMPLE_RATE))]
    s7_cues = [
        {"start": c["start"] - s7["window_start_sec"], "end": c["end"] - s7["window_start_sec"], "text": c["text"]}
        for c in all_cues if s7["window_start_sec"] - 0.1 <= c["start"] <= s7["window_end_sec"]
    ]
    sh5_raw, sh5_cues, sh5_split_t = _prepend_hook_to_slice(h5_aud, h5_cues, 0.46, s7_slice, s7_cues, 7640)
    sh5_audio, sh5_loud = _master_short_audio(sh5_raw, scratch_dir, "s05")

    # -----------------------------------------------------------------------
    # SHORT 6: "Even Underground, Humans Needed Wine" (Day 3, 12:00 PM Central)
    # -----------------------------------------------------------------------
    h6_txt = "When raiders attacked in medieval Cappadocia, families vanished behind giant stone doors into the underground city of Derinkuyu."
    h6_aud, h6_cues, cr6 = _synth_or_load_e6_hook(mgr, "ep001_s06_hook_e6", h6_txt, "Behind those doors, people kept livestock, stored grain, cooked meals.", hooks_dir)
    incremental_credits += cr6
    s6 = smap["seg_06"]
    s6_slice = ep_audio[s6["start_frame"] * SAMPLES_PER_FRAME : int(round((s6["speech_end_sec"] + 0.95) * SAMPLE_RATE))]
    s6_cues = [
        {"start": c["start"] - s6["window_start_sec"], "end": c["end"] - s6["window_start_sec"], "text": c["text"]}
        for c in all_cues if s6["window_start_sec"] - 0.1 <= c["start"] <= s6["window_end_sec"]
    ]
    sh6_raw, sh6_cues, sh6_split_t = _prepend_hook_to_slice(h6_aud, h6_cues, 0.46, s6_slice, s6_cues, 7650)
    sh6_audio, sh6_loud = _master_short_audio(sh6_raw, scratch_dir, "s06")

    shutil.rmtree(scratch_dir, ignore_errors=True)

    short_defs = [
        {
            "episode_code": "EP001_S01",
            "short_id": "short_01_city_beneath_feet",
            "release_priority_order": 3,
            "experimental_slot_label": "Day 2 · 12:00 PM Central (Experimental)",
            "title": "An Entire City Beneath Your Feet",
            "hook_start_sec": 0.14,
            "subject": "Derinkuyu's multi-level subterranean maze (~40–50 m main floors, ~85 m deepest well shaft) & solid-rock window gag",
            "verified_claims": ["CLM_01", "CLM_02", "CLM_03", "CLM_04", "CLM_05"],
            "uncertainty_note": "Distinguishes ~40–50 m main excavated visitor floors from ~85 m deepest well-shaft depth [S01, S02, S07].",
            "description": (
                "Beneath a quiet town in central Türkiye lies Derinkuyu—a multi-level subterranean refuge reaching "
                "40–50 meters across its main excavated floors and roughly 85 meters at its deepest well shaft.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh1_audio,
            "loudness": sh1_loud,
            "total_frames": len(sh1_audio) // SAMPLES_PER_FRAME,
            "body_split_u": 0.34,
            "cues": sh1_cues,
            "new_credits": 0.0,
        },
        {
            "episode_code": "EP001_S02",
            "short_id": "short_02_ancient_home_security",
            "release_priority_order": 1,
            "experimental_slot_label": "Day 1 · 12:00 PM Central (Priority Batch #1 · Experimental)",
            "title": "Ancient Home Security Was Brutal",
            "hook_start_sec": 0.12,
            "subject": "Single-file choke corridors, table-sized rolling stone wheels operable only from inside, and parcel delivery comedy",
            "verified_claims": ["CLM_12", "CLM_13"],
            "uncertainty_note": "Rolling circular millstone doors and narrow single-file passages attested across Cappadocian refuges [S01, S02, S05].",
            "description": (
                "Derinkuyu's narrow bolt-holes forced intruders single-file toward circular stone wheels the size of dining tables "
                "that a single defender could roll shut from the inside. Hopeless if anyone was expecting a parcel.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh2_audio,
            "loudness": sh2_loud,
            "total_frames": len(sh2_audio) // SAMPLES_PER_FRAME,
            "body_split_u": round(sh2_split_t / (len(sh2_audio) / float(SAMPLE_RATE)), 3),
            "cues": sh2_cues,
            "new_credits": cr2,
        },
        {
            "episode_code": "EP001_S03",
            "short_id": "short_03_chickens_discovered_city",
            "release_priority_order": 2,
            "experimental_slot_label": "Day 1 · 7:00 PM Central (Priority Batch #2 · Experimental)",
            "title": "The Chickens That Allegedly Discovered a City",
            "hook_start_sec": 0.12,
            "subject": "1963 modern rediscovery of Derinkuyu and the popular (archivally unverified) missing-chickens basement story",
            "verified_claims": ["CLM_17", "CLM_18", "CLM_19"],
            "uncertainty_note": "1963 modern notice is officially documented [S01, S02]; the missing-chickens basement story is explicitly qualified as unverified local folklore.",
            "description": (
                "Official records confirm Derinkuyu returned to wider modern notice in 1963. According to a popular—though "
                "archivally unverified—local story, it started with a homeowner losing chickens through a crack in his basement wall.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh3_audio,
            "loudness": sh3_loud,
            "total_frames": len(sh3_audio) // SAMPLES_PER_FRAME,
            "body_split_u": round(sh3_split_t / (len(sh3_audio) / float(SAMPLE_RATE)), 3),
            "cues": sh3_cues,
            "new_credits": cr3,
        },
        {
            "episode_code": "EP001_S04",
            "short_id": "short_04_breathe_underground",
            "release_priority_order": 4,
            "experimental_slot_label": "Day 2 · 7:00 PM Central (Experimental)",
            "title": "How Did Thousands Breathe Underground?",
            "hook_start_sec": 0.12,
            "subject": "Derinkuyu's ~55 m vertical ventilation/water shaft and surface-isolated deep wells preventing poisoning",
            "verified_claims": ["CLM_10", "CLM_11"],
            "uncertainty_note": "~55 m air/well shaft and surface-isolated lower wells documented by Turkish authorities and archaeological surveys [S01, S02, S05, S07].",
            "description": (
                "To survive dozens of meters below ground, Derinkuyu's builders carved vertical ventilation shafts—including a ~55-meter "
                "shaft doubling as a well—plus deeper wells that stopped short of the surface so raiders overhead couldn't poison the water.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh4_audio,
            "loudness": sh4_loud,
            "total_frames": len(sh4_audio) // SAMPLES_PER_FRAME,
            "body_split_u": round(sh4_split_t / (len(sh4_audio) / float(SAMPLE_RATE)), 3),
            "cues": sh4_cues,
            "new_credits": cr4,
        },
        {
            "episode_code": "EP001_S05",
            "short_id": "short_05_generous_rounding_error",
            "release_priority_order": 5,
            "experimental_slot_label": "Day 3 · 12:00 PM Central (Experimental)",
            "title": "History's Most Generous Rounding Error",
            "hook_start_sec": 0.12,
            "subject": "Popular 20,000 capacity claim vs. archaeologist Davide Tanasi's ~2,000 room-based estimate & cramped neighbor comedy",
            "verified_claims": ["CLM_15", "CLM_16"],
            "uncertainty_note": "Contrasts popular 20,000 claim against Prof. Davide Tanasi's [S10] ~2,000 room-count estimate while keeping true capacity and stay duration uncertain.",
            "description": (
                "Popular guidebooks claim 20,000 people lived inside Derinkuyu, whereas archaeologist Davide Tanasi notes room counts "
                "point closer to ~2,000 (while true capacity and stay duration remain uncertain). Either way, a rather generous rounding error.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh5_audio,
            "loudness": sh5_loud,
            "total_frames": len(sh5_audio) // SAMPLES_PER_FRAME,
            "body_split_u": round(sh5_split_t / (len(sh5_audio) / float(SAMPLE_RATE)), 3),
            "cues": sh5_cues,
            "new_credits": cr5,
        },
        {
            "episode_code": "EP001_S06",
            "short_id": "short_06_underground_wine",
            "release_priority_order": 6,
            "experimental_slot_label": "Day 3 · 7:00 PM Central (Experimental)",
            "title": "Even Underground, Humans Needed Wine",
            "hook_start_sec": 0.12,
            "subject": "Stables, kitchens, cross-shaped church, and full-scale rock-cut wine presses operating beneath solid rock under siege",
            "verified_claims": ["CLM_14"],
            "uncertainty_note": "Stables, storage jars, cruciform church, and rock-cut wine/oil presses attested inside Derinkuyu [S01, S02, S05].",
            "description": (
                "Behind giant rolling stone doors, Derinkuyu's residents carved livestock stables, grain stores, a cross-shaped church, "
                "and full-scale wine presses. Several floors of rock overhead, an army upstairs, and someone still checked on the vintage.\n\n"
                f"Watch the full documentary — Archive Entry 001: {EP001_PUBLIC_TITLE} ({EP001_PUBLIC_URL})\n\n"
                "Humanity remains under observation."
            ),
            "audio": sh6_audio,
            "loudness": sh6_loud,
            "total_frames": len(sh6_audio) // SAMPLES_PER_FRAME,
            "body_split_u": round(sh6_split_t / (len(sh6_audio) / float(SAMPLE_RATE)), 3),
            "cues": sh6_cues,
            "new_credits": cr6,
        },
    ]

    # Verify duration bounds (20–45s), <2.0s hook timing, and zero 5-gram repetition on every Short!
    for sd in short_defs:
        dur_s = round(sd["total_frames"] / float(FPS), 2)
        assert 20.0 <= dur_s <= 45.0, f"{sd['short_id']} duration {dur_s}s outside 20-45s target!"
        assert sd["hook_start_sec"] <= 2.0, f"{sd['short_id']} hook starts after 2.0s!"
        full_txt = " ".join(c["text"] for c in sd["cues"])
        dups = _audit_short_script_no_repetition(full_txt)
        assert dups == 0, f"{sd['short_id']} contains {dups} repeated 5-grams!"

    if preflight_only:
        out_stills = []
        for sd in short_defs:
            fn = RENDER_FN_MAP[sd["short_id"]]
            tot = sd["total_frames"]
            sp = sd["body_split_u"]
            for tag, frac in [("beatA", 0.30), ("beatB", 0.78)]:
                p = shorts_dir / f"preflight_{sd['episode_code']}_{tag}.jpg"
                fn(int(tot * frac), tot, sd["cues"], sp).save(p, "JPEG", quality=91)
                out_stills.append(p.name)
        print(json.dumps({
            "preflight_verified": True,
            "shorts_count": len(short_defs),
            "durations_sec": {sd["episode_code"]: round(sd["total_frames"] / float(FPS), 2) for sd in short_defs},
            "incremental_elevenlabs_credits": round(incremental_credits, 1),
            "stills": out_stills,
        }, indent=2))
        return {}

    # Remove superseded 3-short prototype filenames so directory stays cleanly 1:1 with the 6-Short batch
    for old_f in (
        "short_01_underground_scale_1080x1920.mp4",
        "short_01_underground_scale_poster.jpg",
        "short_02_stone_door_parcel_1080x1920.mp4",
        "short_02_stone_door_parcel_poster.jpg",
        "short_03_1963_chickens_1080x1920.mp4",
        "short_03_1963_chickens_poster.jpg",
    ):
        (shorts_dir / old_f).unlink(missing_ok=True)
    for pf in shorts_dir.glob("preflight_*.jpg"):
        pf.unlink(missing_ok=True)

    manifest_items: List[Dict[str, Any]] = []
    t_all0 = time.perf_counter()

    for sd in short_defs:
        sid = sd["short_id"]
        t0 = time.perf_counter()
        wav_p = shorts_dir / f"_{sid}.wav"
        mp4_p = shorts_dir / f"{sid}_1080x1920.mp4"
        poster_p = shorts_dir / f"{sid}_poster.jpg"

        if mp4_p.exists() and poster_p.exists() and not wav_p.exists() and mp4_p.stat().st_size > 200_000:
            wall = 0.0
            dur_s = round(sd["total_frames"] / float(FPS), 2)
            sz_mb = round(mp4_p.stat().st_size / (1024 * 1024), 2)
            print(f"[{sd['episode_code']} · {sid}] Reused verified 1080x1920 render ({dur_s}s, {sz_mb} MB)")
        else:
            _write_stereo_48k(wav_p, sd["audio"])
            worker_spec = {
                "short_id": sid,
                "total_frames": sd["total_frames"],
                "cues": sd["cues"],
                "body_split_u": sd["body_split_u"],
            }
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
                for buf in pool.imap(_worker_short_frame, range(sd["total_frames"]), chunksize=12):
                    proc.stdin.write(buf)
            proc.stdin.close()
            rc = proc.wait()
            wav_p.unlink(missing_ok=True)
            if rc != 0:
                raise RuntimeError(f"FFmpeg failed on {sid} (exit {rc})")

            _init_short_worker(worker_spec)
            Image.frombytes("RGB", (VW, VH), _worker_short_frame(int(sd["total_frames"] * 0.72))).save(poster_p, "JPEG", quality=91)
            wall = round(time.perf_counter() - t0, 2)
            dur_s = round(sd["total_frames"] / float(FPS), 2)
            sz_mb = round(mp4_p.stat().st_size / (1024 * 1024), 2)
            print(f"[{sd['episode_code']} · {sid}] Rendered {sd['total_frames']} vertical 1080x1920 frames ({dur_s}s) in {wall}s ({sz_mb} MB)")

        manifest_items.append({
            "episode_code": sd["episode_code"],
            "short_id": sid,
            "release_priority_order": sd["release_priority_order"],
            "experimental_slot_label": sd["experimental_slot_label"],
            "publish_authorized": False,
            "auto_publish_disabled": True,
            "resolution": "1080x1920",
            "aspect_ratio": "9:16",
            "fps": FPS,
            "duration_sec": dur_s,
            "hook_start_sec": sd["hook_start_sec"],
            "frame_count": sd["total_frames"],
            "render_wall_sec": wall,
            "file_size_mb": sz_mb,
            "loudness": sd["loudness"],
            "mp4_file": mp4_p.name,
            "poster_jpg": poster_p.name,
            "title": sd["title"],
            "subject": sd["subject"],
            "verified_claims": sd["verified_claims"],
            "uncertainty_note": sd["uncertainty_note"],
            "description": sd["description"],
            "related_video_id": EP001_PUBLIC_VIDEO_ID,
            "related_video_recommendation": EP001_PUBLIC_TITLE,
            "related_video_url": EP001_PUBLIC_URL,
            "related_video_api_supported": False,
            "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
            "elevenlabs_new_credits_consumed": round(sd["new_credits"], 1),
        })

    manifest = {
        "episode_id": episode_id,
        "parent_longform_video_id": EP001_PUBLIC_VIDEO_ID,
        "parent_longform_title": EP001_PUBLIC_TITLE,
        "parent_longform_url": EP001_PUBLIC_URL,
        "channel": "Humans, Apparently",
        "verified_destination_channel_id": "UCuqaAujB-Rg-5e9X5BhfEGQ",
        "auto_publish_shorts": False,
        "publishing_experiment": "2 Shorts/day at 12:00 PM Central and 7:00 PM Central (experimental initial discovery cadence; stone-door & chickens prioritized first)",
        "related_video_api_note": (
            "YouTube Data API v3 videos.insert/update does not expose the Shorts `relatedVideo` field. "
            "Every Short is flagged `ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD` with exact 4-click YouTube Studio linking steps."
        ),
        "reframing_method": "Intentional native 1080x1920 Paper Archive vertical composition (zero blind widescreen cropping)",
        "total_render_wall_sec": round(time.perf_counter() - t_all0, 2),
        "elevenlabs_credits_consumed": round(incremental_credits, 1),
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
