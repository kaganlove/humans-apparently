#!/usr/bin/env python3
"""Build Episode 001 V7 Master Audio (Locked Candidate E2 @ 1.15x WSOLA + selective pause refinement),
exact 24-shot Paper Archive timeline, chapter timestamps, and acoustically aligned SRT/VTT subtitles."""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.mastering import (  # noqa: E402
    generate_subterranean_room_tone,
    measure_loudness,
    normalize_to_broadcast_wav,
    probe_audio_duration,
)
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402
from src.editing.subtitles import format_srt_timestamp, wrap_caption_lines  # noqa: E402

SAMPLE_RATE = 48000
FPS = 24
ATEMPO_FACTOR = 1.15


def _format_vtt_timestamp(seconds: float) -> str:
    return format_srt_timestamp(seconds).replace(",", ".")


def _format_youtube_chapter_ts(seconds: float) -> str:
    sec_i = max(0, int(round(seconds)))
    mm = sec_i // 60
    ss = sec_i % 60
    return f"{mm:02d}:{ss:02d}"


def _decode_to_mono_48k(src_audio: Path) -> np.ndarray:
    tmp_wav = src_audio.parent / "_tmp_decode_v5_48k.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_audio),
            "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
            str(tmp_wav),
        ],
        check=True,
    )
    with wave.open(str(tmp_wav), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    tmp_wav.unlink(missing_ok=True)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _write_mono_or_stereo_wav(path: Path, mono: np.ndarray, stereo: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mono, -0.99, 0.99) * 32767.0).astype(np.int16)
    if stereo:
        pcm = np.column_stack([pcm, pcm]).ravel()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2 if stereo else 1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr


def _detect_low_energy_gaps(mono: np.ndarray, min_gap_sec: float = 0.20, rms_thresh: float = 0.014) -> List[Tuple[float, float]]:
    """Detect low-RMS pause intervals inside a single segment buffer (48kHz mono)."""
    hop = int(SAMPLE_RATE * 0.010)  # 10ms resolution
    win = int(SAMPLE_RATE * 0.025)
    n = len(mono)
    quiet_flags: List[bool] = []
    for pos in range(0, max(1, n - win), hop):
        chunk = mono[pos : pos + win]
        rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))
        quiet_flags.append(rms < rms_thresh)

    gaps: List[Tuple[float, float]] = []
    in_gap = False
    g_start = 0
    for idx, is_q in enumerate(quiet_flags):
        if is_q and not in_gap:
            in_gap = True
            g_start = idx
        elif not is_q and in_gap:
            in_gap = False
            dur = (idx - g_start) * 0.010
            s_t = g_start * 0.010
            e_t = idx * 0.010
            if dur >= min_gap_sec and s_t > 0.18 and e_t < (n / SAMPLE_RATE - 0.18):
                gaps.append((s_t, e_t))
    return gaps


def _crossfade_concat(chunks: List[np.ndarray], xfade_sec: float = 0.018) -> np.ndarray:
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    xf = int(round(xfade_sec * SAMPLE_RATE))
    out = chunks[0].copy()
    for nxt in chunks[1:]:
        if len(out) > xf and len(nxt) > xf and xf > 4:
            t = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            w_out = 0.5 * (1.0 + np.cos(math.pi * t))
            w_in = 1.0 - w_out
            blend = out[-xf:] * w_out + nxt[:xf] * w_in
            out = np.concatenate([out[:-xf], blend, nxt[xf:]])
        else:
            out = np.concatenate([out, nxt])
    return out


def _apply_wsola_atempo(mono: np.ndarray, factor: float, scratch_dir: Path, tag: str) -> np.ndarray:
    src_w = scratch_dir / f"_in_{tag}.wav"
    dst_w = scratch_dir / f"_out_{tag}.wav"
    _write_mono_or_stereo_wav(src_w, mono, stereo=False)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_w),
            "-af", f"atempo={factor:.4f}",
            "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
            str(dst_w),
        ],
        check=True,
    )
    res = _read_wav_mono(dst_w)
    src_w.unlink(missing_ok=True)
    dst_w.unlink(missing_ok=True)
    return res


def _measure_f0_hz(mono: np.ndarray) -> float:
    hop = int(SAMPLE_RATE * 0.025)
    win = int(SAMPLE_RATE * 0.045)
    min_lag = int(SAMPLE_RATE / 185.0)
    max_lag = int(SAMPLE_RATE / 65.0)
    ests: List[float] = []
    # Sample up to 2500 frames across track for fast deterministic pitch audit
    indices = range(0, max(1, len(mono) - win), max(hop, (len(mono) - win) // 2200))
    hann = np.hanning(win).astype(np.float32)
    for i in indices:
        fr = mono[i : i + win]
        rms = float(np.sqrt(np.mean(fr * fr) + 1e-12))
        if rms > 0.035:
            fz = (fr - fr.mean()) * hann
            corr = np.correlate(fz, fz, mode="full")[win - 1 :]
            if corr[0] > 1e-6:
                seg = corr[min_lag:max_lag]
                pk = int(np.argmax(seg)) + min_lag
                if corr[pk] / corr[0] > 0.45:
                    ests.append(SAMPLE_RATE / float(pk))
    return round(float(np.median(ests)), 1) if ests else 0.0


def _sculpt_segment_e2(
    seg_id: str,
    raw_seg: np.ndarray,
    scratch_dir: Path,
) -> Tuple[np.ndarray, List[Tuple[float, float]], Dict[str, Any]]:
    """
    Apply approved Candidate E2 recipe to a segment:
    1. Trim trimmable leading/trailing silence outside voiced speech.
    2. Identify internal pauses:
       - Preserve comedic setup/punchline pauses (final punchline setup gap + designated mid-segment joke holds)
         at a crisp deadpan ~0.64-0.78s in the output domain.
       - Tighten ordinary factual paragraph/sentence pauses (>0.22s) down to ~0.18s in output domain
         so Candidate E2 maintains ~145-150 WPM active speech without rushing syllables!
    3. Apply 48kHz pitch-preserving WSOLA atempo=1.15 ONLY to spoken phrase chunks, inserting clean natural
       room-tone breaths for comedic pauses so pauses never sound time-compressed.
    Returns (e2_mono, phrase_windows_in_seg_sec, stats).
    """
    # Trim leading/trailing quiet margins (> -32 dBFS above room tone)
    win = int(SAMPLE_RATE * 0.02)
    hop = int(SAMPLE_RATE * 0.01)
    voiced_pos = [
        p for p in range(0, max(1, len(raw_seg) - win), hop)
        if float(np.sqrt(np.mean(raw_seg[p : p + win] ** 2))) > 0.025
    ]
    if voiced_pos:
        s0 = max(0, voiced_pos[0] - int(0.05 * SAMPLE_RATE))
        e0 = min(len(raw_seg), voiced_pos[-1] + win + int(0.07 * SAMPLE_RATE))
        seg_trim = raw_seg[s0:e0]
    else:
        seg_trim = raw_seg

    gaps = _detect_low_energy_gaps(seg_trim, min_gap_sec=0.22, rms_thresh=0.026)

    # Identify which gap indices are COMEDIC / DRAMATIC holds vs ordinary sentence gaps:
    comedic_gap_indices: Dict[int, float] = {}
    substantial = [gi for gi, (ga, gb) in enumerate(gaps) if (gb - ga) >= 0.42]
    if substantial:
        comedic_gap_indices[substantial[-1]] = 0.68  # Deadpan beat right before closing line (output domain)

    dur_trim = len(seg_trim) / SAMPLE_RATE
    mid_targets: Dict[str, List[Tuple[float, float]]] = {
        "seg_01": [(0.20, 0.50)],                 # After "...between the bedroom and the sky."
        "seg_03": [(0.49, 0.68)],                 # After "The danger was generally other humans. A recurring complication."
        "seg_07": [(0.46, 0.70), (0.61, 0.68)],   # Before & after "A rather substantial rounding error..."
        "seg_08": [(0.81, 0.62)],                 # Before "For once, a chicken may have gone somewhere..."
        "seg_10": [(0.72, 0.75)],                 # Between "I find this genuinely impressive." and "Please do not tell them."
    }
    for rel_pos, hold_sec in mid_targets.get(seg_id, []):
        target_t = rel_pos * dur_trim
        best_gi = None
        best_dist = 999.0
        for gi, (ga, gb) in enumerate(gaps):
            mid_g = 0.5 * (ga + gb)
            if abs(mid_g - target_t) < best_dist and (gb - ga) >= 0.35:
                best_dist = abs(mid_g - target_t)
                best_gi = gi
        if best_gi is not None and best_dist < 5.5:
            comedic_gap_indices[best_gi] = hold_sec

    # Slice spoken phrases and sculpt gaps in 1.0x domain (pre-scaled by ATEMPO_FACTOR), then run ONE clean WSOLA pass per segment!
    sculpted_1x_pieces: List[np.ndarray] = []
    phrase_1x_bounds: List[Tuple[float, float]] = []
    cursor_s = 0.0
    xf_sec = 0.016
    xf_n = int(round(xf_sec * SAMPLE_RATE))
    running_1x_samples = 0

    for gi, (ga, gb) in enumerate(gaps):
        i_a = int(round(cursor_s * SAMPLE_RATE))
        i_b = int(round(ga * SAMPLE_RATE))
        if i_b - i_a > int(0.06 * SAMPLE_RATE):
            ph = seg_trim[i_a:i_b]
            p0 = running_1x_samples / SAMPLE_RATE
            sculpted_1x_pieces.append(ph)
            running_1x_samples += len(ph) - (xf_n if len(sculpted_1x_pieces) > 1 else 0)
            p1 = running_1x_samples / SAMPLE_RATE
            phrase_1x_bounds.append((p0, p1))

            raw_gap_slice = seg_trim[int(round(ga * SAMPLE_RATE)) : int(round(gb * SAMPLE_RATE))]
            if gi in comedic_gap_indices:
                want_1x_sec = comedic_gap_indices[gi] * ATEMPO_FACTOR
            else:
                orig_gap_d = gb - ga
                want_1x_sec = min(orig_gap_d, 0.125 if orig_gap_d > 0.42 else 0.105)
            want_n = max(int(0.08 * SAMPLE_RATE), int(round(want_1x_sec * SAMPLE_RATE)))
            if len(raw_gap_slice) >= want_n:
                g_arr = raw_gap_slice[:want_n] * 0.35
            else:
                g_arr = np.concatenate([raw_gap_slice * 0.35, np.zeros(want_n - len(raw_gap_slice), dtype=np.float32)])
            sculpted_1x_pieces.append(g_arr)
            running_1x_samples += len(g_arr) - xf_n
            cursor_s = gb

    tail_chunk = seg_trim[int(round(cursor_s * SAMPLE_RATE)) :]
    if len(tail_chunk) > int(0.05 * SAMPLE_RATE):
        p0 = running_1x_samples / SAMPLE_RATE
        sculpted_1x_pieces.append(tail_chunk)
        running_1x_samples += len(tail_chunk) - (xf_n if len(sculpted_1x_pieces) > 1 else 0)
        p1 = running_1x_samples / SAMPLE_RATE
        phrase_1x_bounds.append((p0, p1))

    seg_1x_sculpted = _crossfade_concat(sculpted_1x_pieces, xfade_sec=xf_sec)
    seg_e2 = _apply_wsola_atempo(seg_1x_sculpted, ATEMPO_FACTOR, scratch_dir, seg_id)
    scale_ratio = (len(seg_e2) / float(max(1, len(seg_1x_sculpted))))
    phrase_windows = [(round(a * scale_ratio, 3), round(b * scale_ratio, 3)) for a, b in phrase_1x_bounds]

    stats = {
        "raw_trimmed_duration_sec": round(dur_trim, 3),
        "e2_active_duration_sec": round(len(seg_e2) / SAMPLE_RATE, 3),
        "detected_gaps_count": len(gaps),
        "preserved_comedic_pauses_count": len(comedic_gap_indices),
        "tightened_ordinary_pauses_count": max(0, len(gaps) - len(comedic_gap_indices)),
    }
    return seg_e2, phrase_windows, stats


def _build_aligned_subtitles(
    segments_meta: List[Dict[str, Any]],
    seg_timings: List[Dict[str, Any]],
    dst_srt: Path,
    dst_vtt: Path,
) -> Dict[str, Any]:
    """Align paragraph/sentence captions directly to acoustic phrase windows inside each E2 segment."""
    srt_blocks: List[str] = []
    vtt_blocks: List[str] = ["WEBVTT\n"]
    cue_idx = 1

    for seg, st in zip(segments_meta, seg_timings):
        t0 = float(st["speech_start_sec"])
        t1 = float(st["speech_end_sec"])
        seg_dur = max(1.0, t1 - t0)

        # Split segment text into natural sentence cues (<= 2 lines of 42 chars)
        paragraphs = [p.strip() for p in seg["text"].split("\n\n") if p.strip()]
        sentences: List[str] = []
        for para in paragraphs:
            parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()]
            sentences.extend(parts)

        cues: List[str] = []
        for s in sentences:
            cues.extend(wrap_caption_lines(s, max_chars_per_line=44, max_lines=2))

        # Use acoustic phrase windows to anchor cumulative voiced progression!
        p_wins: List[Tuple[float, float]] = st["phrase_windows_rel_sec"]
        voiced_intervals = [(t0 + a, t0 + b) for a, b in p_wins if (b - a) > 0.12]
        total_voiced = sum(b - a for a, b in voiced_intervals) or seg_dur

        # Map cumulative character weight onto cumulative voiced speech time so captions pause across comedic silences!
        weights = [max(len(re.sub(r"\s+", " ", c)), 8) for c in cues]
        tot_w = float(sum(weights) or 1.0)

        def voiced_pos_to_abs_time(frac: float) -> float:
            target = max(0.0, min(1.0, frac)) * total_voiced
            acc = 0.0
            for va, vb in voiced_intervals:
                vd = vb - va
                if acc + vd >= target - 1e-6:
                    return va + max(0.0, target - acc)
                acc += vd
            return voiced_intervals[-1][1] if voiced_intervals else t1

        cum_w = 0.0
        prev_end = t0
        for ci, (cue_txt, w) in enumerate(zip(cues, weights)):
            f_start = cum_w / tot_w
            cum_w += w
            f_end = cum_w / tot_w

            c_start = max(prev_end + (0.04 if ci > 0 else 0.0), voiced_pos_to_abs_time(f_start + 0.002))
            c_end = t1 if ci == len(cues) - 1 else voiced_pos_to_abs_time(f_end - 0.002)
            # Keep comfortable minimum display time without bleeding past next cue
            c_end = max(c_start + 0.85, c_end)
            if ci == len(cues) - 1:
                c_end = min(t1 + 0.35, max(c_start + 1.0, t1 + 0.15))

            srt_blocks.append(
                f"{cue_idx}\n{format_srt_timestamp(c_start)} --> {format_srt_timestamp(c_end)}\n{cue_txt}\n"
            )
            vtt_blocks.append(
                f"{_format_vtt_timestamp(c_start)} --> {_format_vtt_timestamp(c_end)}\n{cue_txt}\n"
            )
            prev_end = c_end
            cue_idx += 1

    dst_srt.parent.mkdir(parents=True, exist_ok=True)
    dst_srt.write_text("\n".join(srt_blocks), encoding="utf-8")
    dst_vtt.write_text("\n".join(vtt_blocks), encoding="utf-8")
    return {"cue_count": cue_idx - 1, "srt_path": str(dst_srt), "vtt_path": str(dst_vtt)}


def _build_v7_shot_plan(seg_timings: List[Dict[str, Any]], total_duration_sec: float) -> List[Dict[str, Any]]:
    """
    Construct the 24-shot Paper Archive episode timeline aligned cleanly to the 10 E2 segment boundaries.
    Covers all 11 required compositions with wide, medium, close-up, and museum cutaway variety,
    zero repetitive background/action reuse, and calm camera speeds (un-accelerated despite faster speech!).
    """
    smap = {s["segment_id"]: s for s in seg_timings}

    def _split2(sid: str, ratio: float) -> Tuple[float, float, float]:
        w0 = float(smap[sid]["window_start_sec"])
        w1 = float(smap[sid]["window_end_sec"])
        # Snap cut cleanly to nearest frame boundary (1/24s)
        mid = round((w0 + (w1 - w0) * ratio) * FPS) / float(FPS)
        return round(w0, 4), round(mid, 4), round(w1, 4)

    def _split3(sid: str, r1: float, r2: float) -> Tuple[float, float, float, float]:
        w0 = float(smap[sid]["window_start_sec"])
        w1 = float(smap[sid]["window_end_sec"])
        m1 = round((w0 + (w1 - w0) * r1) * FPS) / float(FPS)
        m2 = round((w0 + (w1 - w0) * r2) * FPS) / float(FPS)
        return round(w0, 4), round(m1, 4), round(m2, 4), round(w1, 4)

    def _split4(sid: str, r1: float, r2: float, r3: float) -> Tuple[float, float, float, float, float]:
        w0 = float(smap[sid]["window_start_sec"])
        w1 = float(smap[sid]["window_end_sec"])
        m1 = round((w0 + (w1 - w0) * r1) * FPS) / float(FPS)
        m2 = round((w0 + (w1 - w0) * r2) * FPS) / float(FPS)
        m3 = round((w0 + (w1 - w0) * r3) * FPS) / float(FPS)
        return round(w0, 4), round(m1, 4), round(m2, 4), round(m3, 4), round(w1, 4)

    shots: List[Dict[str, Any]] = []

    # SEG 01 — Surface settlement -> subterranean descent -> ~85m 25-story comparison + lower-floor view gag (3 shots)
    t0, t1, t2, t3 = _split3("seg_01", 0.36, 0.71)
    shots += [
        {
            "shot_id": "01A", "segment_id": "seg_01", "composition": "wide_surface_to_subsurface_descent",
            "environment": "Sunlit Cappadocian fairy-chimney village & bedrock strata reveal",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "2.0s sunlit surface hold -> smooth vertical subterranean descent into lit upper caverns",
            "camera_px_per_sec": 14.5,
            "characters": ["villager_surface_stroll"],
            "visual_humour": "Warm sunlit bedroom window above ~40m of solid volcanic rock",
            "historical_annotations": ["DERINKUYU · CENTRAL ANATOLIA (NEVŞEHİR PROVINCE)"],
        },
        {
            "shot_id": "01B", "segment_id": "seg_01", "composition": "architectural_cutaway_diagram",
            "environment": "Museum vertical geological cross-section of multi-level chambers, stairs & deep well",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "1.6s hold -> gentle downward inspection pan -> 1.8s reading hold",
            "camera_px_per_sec": 9.2,
            "characters": ["keeper_terracotta"],
            "visual_humour": None,
            "historical_annotations": [
                "EXCAVATED VISITOR LEVELS: ~40–50 m DEPTH",
                "OFFICIAL MAX DEPTH: ~85 m (INCLUDES DEEP WELL SHAFT · S02/S05)",
            ],
        },
        {
            "shot_id": "01C", "segment_id": "seg_01", "composition": "scale_comparison_and_closeup_gag",
            "environment": "25-story modern building height comparison + Level B18 rock-wall shutter inset",
            "start_sec": t2, "end_sec": t3,
            "camera_motion": "Stationary museum comparison plate with subtle shutter swing",
            "camera_px_per_sec": 3.4,
            "characters": ["keeper_terracotta"],
            "visual_humour": "Lower-floor resident swings open wooden shutters to stare deadpan at solid uncut tuff rock",
            "historical_annotations": ["ILLUSTRATIVE SCALE: ~85 m ≈ 25-STORY BUILDING HEIGHT"],
        },
    ]

    # SEG 02 — Volcanic tuff excavation demonstration + disputed origins / missing building records (2 shots)
    t0, t1, t2 = _split2("seg_02", 0.52)
    shots += [
        {
            "shot_id": "02A", "segment_id": "seg_02", "composition": "medium_excavation_demonstration",
            "environment": "Carved volcanic tuff gallery under active hand-tool excavation",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.8s hold -> slow 5.8 px/s lateral dolly across masons -> 1.6s hold",
            "camera_px_per_sec": 5.8,
            "characters": ["mason_tunic", "provisioner_teal"],
            "visual_humour": None,
            "historical_annotations": [
                "VOLCANIC TUFF: CONSOLIDATED ASH — CARVABLE WITH HAND CHISELS & PICKS (S10/S11)"
            ],
        },
        {
            "shot_id": "02B", "segment_id": "seg_02", "composition": "stratigraphic_timeline_and_gag",
            "environment": "Museum chronological origins chart & ancient mason worktable",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Calm 4.2 px/s push toward blank construction ledger tablet",
            "camera_px_per_sec": 4.2,
            "characters": ["mason_tunic"],
            "visual_humour": "Mason inspects blank stone 'ARCHITECTURAL PERMITS & DATES' tablet, shrugs, drops it in rubble basket",
            "historical_annotations": [
                "EARLIEST EXCAVATION: UNCERTAIN (HITTITE / PHRYGIAN HYPOTHESES UNPROVEN)",
                "BYZANTINE ERA (5th–10th c. CE): DOCUMENTED EXPANSION & REFUGE USE (S02/S10)",
            ],
        },
    ]

    # SEG 03 — Retreat from surface danger with livestock + subterranean survival / O2 dependency (2 shots)
    t0, t1, t2 = _split2("seg_03", 0.50)
    shots += [
        {
            "shot_id": "03A", "segment_id": "seg_03", "composition": "wide_surface_retreat_stairway",
            "environment": "Dusk Cappadocian courtyard entrance descending into concealed stone stair",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.5s hold -> gentle diagonal follow down entry steps -> 2.0s hold",
            "camera_px_per_sec": 7.4,
            "characters": ["keeper_terracotta", "provisioner_teal", "cutout_goat"],
            "visual_humour": "Horizon dust cloud labeled 'OTHER HUMANS (RECURRING)' while stubborn cutout goat resists stairs",
            "historical_annotations": ["TEMPORARY SUBTERRANEAN REFUGE WITH SUPPLIES & LIVESTOCK (S02/S10)"],
        },
        {
            "shot_id": "03B", "segment_id": "seg_03", "composition": "chamber_needs_diagram",
            "environment": "Four-quadrant underground living & sleeping alcove cutaway with air flue",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Stationary architectural specimen plate + gentle airflow particles",
            "camera_px_per_sec": 3.0,
            "characters": ["courier_ochre_slate", "provisioner_teal"],
            "visual_humour": "Inhabitant glances upward at air duct stamped 'O2 SUPPLY (UNRESOLVED BIOLOGICAL DEPENDENCY)'",
            "historical_annotations": ["ESSENTIAL SYSTEMS: GRAIN STORAGE · WATER · SLEEPING ALCOVES · VENTILATION"],
        },
    ]

    # SEG 04 — ~55m ventilation/water shaft + surface-isolated anti-poisoning wells (2 shots)
    t0, t1, t2 = _split2("seg_04", 0.52)
    shots += [
        {
            "shot_id": "04A", "segment_id": "seg_04", "composition": "vertical_ventilation_shaft_cutaway",
            "environment": "Deep ~55m vertical ventilation & water well shaft piercing 7 rock strata",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.5s hold -> calm 11.0 px/s vertical follow down teal airflow column -> 1.5s hold",
            "camera_px_per_sec": 11.0,
            "characters": ["provisioner_teal"],
            "visual_humour": None,
            "historical_annotations": [
                "MAIN VENTILATION & WELL SHAFT: ~55 m DEPTH (TURKISH HERITAGE RECORDS · S02/S04/S05)"
            ],
        },
        {
            "shot_id": "04B", "segment_id": "seg_04", "composition": "split_well_security_comparison",
            "environment": "Split cutaway: sealed subterranean cistern well vs blocked surface access",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Stationary museum security diagram with subtle character micro-acting",
            "camera_px_per_sec": 3.2,
            "characters": ["courier_ochre_slate", "keeper_terracotta"],
            "visual_humour": "Baffled surface intruder holds 'QUESTIONABLE SURFACE HERBS' jar above solid rock with no well opening",
            "historical_annotations": [
                "LOWER WELLS ISOLATED FROM SURFACE TO PREVENT WATER CONTAMINATION (S04/S05)"
            ],
        },
    ]

    # SEG 05 — Approved V6.1 4-shot Stone-Door Engineering sequence (with historically verified labels!) (4 shots)
    t0, t1, t2, t3, t4 = _split4("seg_05", 0.185, 0.475, 0.725)
    shots += [
        {
            "shot_id": "05A", "segment_id": "seg_05", "composition": "wide_threshold_establishing",
            "environment": "5-plane Paper Archive subterranean threshold hall & open millstone slot",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.3s hold -> 6.0 px/s lateral drift -> hold",
            "camera_px_per_sec": 6.0,
            "characters": ["keeper_terracotta"],
            "visual_humour": None,
            "historical_annotations": [],
        },
        {
            "shot_id": "05B", "segment_id": "seg_05", "composition": "medium_stone_door_roll_action",
            "environment": "Close-medium threshold track with floor cleat, bronze lamp plinth & oak crossbar",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Gentle push-in tracking Keeper rolling circular stone disc into track",
            "camera_px_per_sec": 6.5,
            "characters": ["keeper_terracotta"],
            "visual_humour": "Keeper sets lamp safely on plinth before heaving massive stone disc shut & dropping oak bar",
            "historical_annotations": [],
        },
        {
            "shot_id": "05C", "segment_id": "seg_05", "composition": "defensive_corridor_cross_section",
            "environment": "Museum cross-section of single-file choke passage & interior-recessed stone disc",
            "start_sec": t2, "end_sec": t3,
            "camera_motion": "Stationary museum diagram with gentle 4.5 px/s inspection pan",
            "camera_px_per_sec": 4.5,
            "characters": ["stooped_raider", "keeper_terracotta"],
            "visual_humour": "Defender calmly sips tea behind recessed stone slab while intruder stoops single-file",
            "historical_annotations": [
                "SINGLE-PERSON CHOKE CORRIDOR (NARROW PASSAGE DOCUMENTED · S03 · ILLUSTRATIVE SECTION)",
                "CIRCULAR STONE DOOR (EST. SEVERAL HUNDRED kg · INNER PIVOT SLOT · S03/S10)",
            ],
        },
        {
            "shot_id": "05D", "segment_id": "seg_05", "composition": "closeup_reception_parcel_gag",
            "environment": "Outer sealed stone door face with crooked RECEPTION plaque & spy-hole",
            "start_sec": t3, "end_sec": t4,
            "camera_motion": "Calm push-in to stationary deadpan punchline hold",
            "camera_px_per_sec": 5.2,
            "characters": ["courier_ochre_slate"],
            "visual_humour": "Byzantine courier checks 'RECEPTION: KNOCK WITH ROCK', sets twine parcel on floor, side-eyes camera",
            "historical_annotations": ["ILLUSTRATIVE COMEDIC RECONSTRUCTION"],
        },
    ]

    # SEG 06 — Stables, provisions, cruciform church + subterranean winery priorities gag (2 shots)
    t0, t1, t2 = _split2("seg_06", 0.54)
    shots += [
        {
            "shot_id": "06A", "segment_id": "seg_06", "composition": "multi_tier_daily_life_cutaway",
            "environment": "Upper stables & storage jars above Level VII cruciform (cross-plan) church",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.6s hold -> calm vertical drift from stables to cruciform church -> 1.6s hold",
            "camera_px_per_sec": 8.4,
            "characters": ["provisioner_teal", "keeper_terracotta"],
            "visual_humour": None,
            "historical_annotations": [
                "UPPER LEVELS: LIVESTOCK STABLES & GRAIN STORAGE AMHPORAE (S02/S05)",
                "LOWER LEVEL: CRUCIFORM (CROSS-PLANNED) CHURCH CHAMBER (S02/S05)",
            ],
        },
        {
            "shot_id": "06B", "segment_id": "seg_06", "composition": "medium_winery_chamber_gag",
            "environment": "Carved rock grape-pressing vat (şırahane), terracotta amphorae & arched cellar",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Gentle 4.6 px/s lateral drift settling into stationary toast hold",
            "camera_px_per_sec": 4.6,
            "characters": ["provisioner_teal", "keeper_terracotta"],
            "visual_humour": "Beneath tons of volcanic rock, vintner pours pressed must while inhabitant raises goblet ('PRIORITIES: MAINTAINED')",
            "historical_annotations": ["DOCUMENTED WINE-PRESSING VATS & FERMENTATION AMPHORAE (S02/S05)"],
        },
    ]

    # SEG 07 — 20,000 vs ~2,000 Tanasi capacity diagram + cramped neighbors opinion gag (2 shots)
    t0, t1, t2 = _split2("seg_07", 0.56)
    shots += [
        {
            "shot_id": "07A", "segment_id": "seg_07", "composition": "population_comparison_diagram",
            "environment": "Museum statistical comparison plate: 20,000 Popular Claim vs ~2,000 Room-Count Estimate",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "Stationary high-legibility statistical plate (>10s reading hold before punchline)",
            "camera_px_per_sec": 2.2,
            "characters": ["keeper_terracotta"],
            "visual_humour": "Archival stamp: 'ROUNDING DISCREPANCY: ~18,000 HUMANS (STANDARD BROCHURE OPTIMISM)'",
            "historical_annotations": [
                "20,000 CAPACITY: POPULAR CLAIM — NO DOCUMENTED CALCULATION (TANASI · S10)",
                "~2,000 ESTIMATE: ROOM-COUNT METHOD (~4 m² AVG ROOMS · ACTUAL CAPACITY UNCERTAIN · S10)",
            ],
        },
        {
            "shot_id": "07B", "segment_id": "seg_07", "composition": "medium_cramped_neighbors_chamber",
            "environment": "Compact 4m² rock alcove with shared oil lamp, hourglass & two neighbors elbow-to-elbow",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Calm 4.0 px/s push-in to deadpan neighbor side-eye hold",
            "camera_px_per_sec": 4.0,
            "characters": ["keeper_terracotta", "courier_ochre_slate"],
            "visual_humour": "Two neighbors sit 30cm apart in tiny rock room; mutual weary side-eye deepens as hourglass trickles",
            "historical_annotations": ["TEMPORARY REFUGE USE · EXACT MAXIMUM STAY DURATION UNCERTAIN (S10)"],
        },
    ]

    # SEG 08 — 1963 home renovation & explicitly qualified disappearing-chickens anecdote (2 shots)
    t0, t1, t2 = _split2("seg_08", 0.52)
    shots += [
        {
            "shot_id": "08A", "segment_id": "seg_08", "composition": "medium_1963_basement_renovation",
            "environment": "1963 Anatolian stone house basement wall breach & dark rock crevasse",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "1.6s hold -> gentle 5.2 px/s pan following cutout hen into wall gap -> hold",
            "camera_px_per_sec": 5.2,
            "characters": ["villager_1963", "cutout_chicken"],
            "visual_humour": "Moustached 1963 villager holding plaster trowel watches white cutout hen calmly hop into dark wall crack",
            "historical_annotations": [
                "1963 REDISCOVERY CONFIRMED (S07) · 'DISAPPEARING CHICKENS' IS UNVERIFIED POPULAR FOLKLORE (S11)"
            ],
        },
        {
            "shot_id": "08B", "segment_id": "seg_08", "composition": "wide_hidden_staircase_reveal_and_gag",
            "environment": "Lantern beam piercing broken basement wall into vast carved subterranean stair network",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Slow reveal pull-back showing scale of chambers beyond basement wall",
            "camera_px_per_sec": 6.4,
            "characters": ["villager_1963", "cutout_chicken"],
            "visual_humour": "White cutout hen perches triumphantly on ancient step beside tiny 'ROAD: NOT REQUIRED' archival tag",
            "historical_annotations": [
                "ORAL ANECDOTE QUALIFICATION: POULTRY DETAILS ABSENT FROM OFFICIAL TURKISH RECORDS (S01–S07)"
            ],
        },
    ]

    # SEG 09 — 1960s visitor opening, ~10% accessible fraction map & modern tourists stooping (2 shots)
    t0, t1, t2 = _split2("seg_09", 0.48)
    shots += [
        {
            "shot_id": "09A", "segment_id": "seg_09", "composition": "visitor_access_fraction_cutaway",
            "environment": "Full underground network map highlighting lit ~10% visitor route vs ~90% unlit passages",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "Stationary museum map with progressive warm visitor-route illumination",
            "camera_px_per_sec": 3.5,
            "characters": ["tourist_modern"],
            "visual_humour": None,
            "historical_annotations": [
                "OPENED TO VISITORS IN THE 1960s (1965 S02/S05 · 1967 S07)",
                "ONLY A SMALL FRACTION (~10% PER S02/S04/S05) ACCESSIBLE TO VISITORS TODAY",
            ],
        },
        {
            "shot_id": "09B", "segment_id": "seg_09", "composition": "medium_modern_tourists_narrow_stairs",
            "environment": "LED-lit narrow subterranean staircase & stone door with modern crouching visitors",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Calm 5.0 px/s follow along steep low-ceilinged stair passage",
            "camera_px_per_sec": 5.0,
            "characters": ["tourist_modern", "villager_1963"],
            "visual_humour": "Tall modern visitor with backpack & camera stoops at 45 degrees beneath low rock lintel ('ERGONOMICS: BYZANTINE')",
            "historical_annotations": ["MODERN LIGHTING & HANDRAILS INSTALLED ALONG NARROW ORIGINAL PASSAGES"],
        },
    ]

    # SEG 10 — Anonymous builders wide pullback + reluctant Archivist sign-off card (3 shots -> total 24 shots!)
    t0, t1, t2, t3 = _split3("seg_10", 0.46, 0.76)
    shots += [
        {
            "shot_id": "10A", "segment_id": "seg_10", "composition": "wide_monumental_cross_section_pullback",
            "environment": "Grand Paper Archive master cutaway of Derinkuyu glowing quietly beneath evening Cappadocia",
            "start_sec": t0, "end_sec": t1,
            "camera_motion": "Serene 5.5 px/s pullback from deep chambers toward quiet twilight surface",
            "camera_px_per_sec": 5.5,
            "characters": ["mason_tunic", "keeper_terracotta"],
            "visual_humour": None,
            "historical_annotations": ["ANONYMOUS ANATOLIAN BUILDERS · ENDURING ROCK-CUT ENGINEERING"],
        },
        {
            "shot_id": "10B", "segment_id": "seg_10", "composition": "archivist_reluctant_appraisal_plate",
            "environment": "Twilight Cappadocian horizon above softly glowing subterranean shafts",
            "start_sec": t1, "end_sec": t2,
            "camera_motion": "Near-stationary twilight contemplation hold",
            "camera_px_per_sec": 2.0,
            "characters": [],
            "visual_humour": "Discreet wax-sealed dossier stamp: 'ASSESSMENT: GENUINELY IMPRESSIVE [DO NOT INFORM HUMANS]'",
            "historical_annotations": [],
        },
        {
            "shot_id": "10C", "segment_id": "seg_10", "composition": "archive_entry_end_card",
            "environment": "Warm cotton-rag Paper Archive specimen ledger end-plate",
            "start_sec": t2, "end_sec": round(total_duration_sec, 4),
            "camera_motion": "100% locked stationary end-of-entry hold",
            "camera_px_per_sec": 0.0,
            "characters": [],
            "visual_humour": "Filed under: 'ARCHIVE ENTRY 001 — HUMANS, APPARENTLY — END OF ENTRY'",
            "historical_annotations": [],
        },
    ]

    # Populate frame indices & exact durations
    total_frames = int(round(total_duration_sec * FPS))
    for i, sh in enumerate(shots):
        f0 = 0 if i == 0 else shots[i - 1]["end_frame"]
        f1 = total_frames if i == len(shots) - 1 else int(round(sh["end_sec"] * FPS))
        sh["start_frame"] = f0
        sh["end_frame"] = f1
        sh["frame_count"] = f1 - f0
        sh["start_sec"] = round(f0 / float(FPS), 4)
        sh["end_sec"] = round(f1 / float(FPS), 4)
        sh["duration_sec"] = round((f1 - f0) / float(FPS), 4)
    return shots


def build_v7_e2_master(episode_id: str = "ep001_derinkuyu") -> Dict[str, Any]:
    t0 = time.perf_counter()
    ep_path = episode_dir(episode_id)
    seg_meta = load_json(ep_path / "narration_segments.json")
    v5_tl = load_json(ep_path / "review" / "animatic_v5_timeline.json")
    v5_mp3 = ep_path / "exports" / "narration_v5_master.mp3"
    if not v5_mp3.exists():
        raise FileNotFoundError(f"Missing cached Candidate E master: {v5_mp3}")

    scratch = ep_path / "audio" / "_scratch_v7_e2"
    scratch.mkdir(parents=True, exist_ok=True)

    full_v5_mono = _decode_to_mono_48k(v5_mp3)
    f0_v5_hz = _measure_f0_hz(full_v5_mono)

    lead_in_sec = 1.00
    inter_seg_breath_sec = 1.35
    closing_tail_sec = 2.15

    assembled_chunks: List[np.ndarray] = [np.zeros(int(round(lead_in_sec * SAMPLE_RATE)), dtype=np.float32)]
    cursor_samples = len(assembled_chunks[0])
    seg_timings: List[Dict[str, Any]] = []

    for idx, (s_meta, s_v5) in enumerate(zip(seg_meta["segments"], v5_tl["segments"])):
        sid = s_meta["segment_id"]
        ws = float(s_v5["speech_start_sec"])
        we = float(s_v5["speech_end_sec"])
        raw_slice = full_v5_mono[int(round(ws * SAMPLE_RATE)) : int(round(we * SAMPLE_RATE))]

        seg_e2, phrase_wins, sc_stats = _sculpt_segment_e2(sid, raw_slice, scratch)
        post_sec = closing_tail_sec if idx == len(seg_meta["segments"]) - 1 else inter_seg_breath_sec
        post_zeros = np.zeros(int(round(post_sec * SAMPLE_RATE)), dtype=np.float32)

        win_start = 0.0 if idx == 0 else (cursor_samples / SAMPLE_RATE)
        sp_start = cursor_samples / SAMPLE_RATE
        sp_end = (cursor_samples + len(seg_e2)) / SAMPLE_RATE
        win_end = (cursor_samples + len(seg_e2) + len(post_zeros)) / SAMPLE_RATE

        assembled_chunks.append(seg_e2)
        assembled_chunks.append(post_zeros)
        cursor_samples += len(seg_e2) + len(post_zeros)

        wc = len(s_meta["text"].split())
        active_dur = max(0.5, sp_end - sp_start)
        seg_timings.append(
            {
                "index": idx,
                "segment_id": sid,
                "sequence_id": s_meta["sequence_id"],
                "chapter_title": s_meta["chapter_title"],
                "chapter_timestamp_mmss": _format_youtube_chapter_ts(0.0 if idx == 0 else win_start),
                "window_start_sec": round(win_start, 4),
                "speech_start_sec": round(sp_start, 4),
                "speech_end_sec": round(sp_end, 4),
                "window_end_sec": round(win_end, 4),
                "window_duration_sec": round(win_end - win_start, 4),
                "active_speech_duration_sec": round(active_dur, 4),
                "post_segment_breath_sec": post_sec,
                "word_count": wc,
                "active_speech_wpm": round(wc / (active_dur / 60.0), 1),
                "v5_original_speech_duration_sec": round(we - ws, 3),
                "phrase_windows_rel_sec": phrase_wins,
                "sculpt_stats": sc_stats,
                "humor_beats": s_meta.get("humor_beats", []),
            }
        )

    # Snap exact total sample length to an integer number of 24fps frames so audio & video match to < 1ms!
    voice_track = np.concatenate(assembled_chunks)
    exact_frames = int(round((len(voice_track) / SAMPLE_RATE) * FPS))
    exact_samples = exact_frames * (SAMPLE_RATE // FPS)  # 48000 / 24 = 2000 samples/frame exact!
    if len(voice_track) < exact_samples:
        voice_track = np.concatenate([voice_track, np.zeros(exact_samples - len(voice_track), dtype=np.float32)])
    else:
        voice_track = voice_track[:exact_samples]
    total_duration_sec = exact_samples / float(SAMPLE_RATE)
    seg_timings[-1]["window_end_sec"] = round(total_duration_sec, 4)
    seg_timings[-1]["window_duration_sec"] = round(total_duration_sec - seg_timings[-1]["window_start_sec"], 4)

    f0_e2_hz = _measure_f0_hz(voice_track)

    # Mix subtle subterranean room tone (-43 dBFS) and run two-pass EBU R128 loudnorm to -16.0 LUFS / TP <= -1.2 dBTP
    tmp_voice = scratch / "voice_e2_dry.wav"
    tmp_room = scratch / "room_tone.wav"
    tmp_mix = scratch / "voice_e2_mixed.wav"
    out_wav = ep_path / "exports" / "narration_e2_master.wav"
    out_wav_alias = ep_path / "exports" / "narration.wav"
    out_mp3 = ep_path / "exports" / "narration_e2_master.mp3"

    _write_mono_or_stereo_wav(tmp_voice, voice_track, stereo=True)
    generate_subterranean_room_tone(tmp_room, duration_sec=total_duration_sec, sample_rate=SAMPLE_RATE)

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_voice),
            "-i", str(tmp_room),
            "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.042[a];[v][a]amix=inputs=2:duration=first:dropout_transition=0[out]",
            "-map", "[out]", "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_mix),
        ],
        check=True,
    )

    norm_info = normalize_to_broadcast_wav(
        tmp_mix, out_wav, target_i=-16.0, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE
    )
    # Apply transparent oversampled true-peak ceiling so inter-sample peak is strictly < -1.2 dBTP
    tmp_tp = scratch / "voice_e2_tp_safe.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_wav),
            "-af", "aresample=192000,alimiter=limit=0.82:level=false:attack=5:release=50,aresample=48000",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_tp),
        ],
        check=True,
    )
    shutil.move(str(tmp_tp), str(out_wav))
    norm_info["post"] = measure_loudness(out_wav)
    shutil.copy2(out_wav, out_wav_alias)

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_mp3),
        ],
        check=True,
    )
    shutil.rmtree(scratch, ignore_errors=True)

    # Build aligned SRT + VTT subtitles
    srt_path = ep_path / "exports" / "subtitles.srt"
    vtt_path = ep_path / "exports" / "subtitles.vtt"
    sub_info = _build_aligned_subtitles(seg_meta["segments"], seg_timings, srt_path, vtt_path)

    # Build 24-shot Paper Archive timeline
    shots = _build_v7_shot_plan(seg_timings, total_duration_sec)
    for st in seg_timings:
        st["shot_ids"] = [sh["shot_id"] for sh in shots if sh["segment_id"] == st["segment_id"]]

    total_words = sum(s["word_count"] for s in seg_timings)
    total_active_speech_sec = sum(s["active_speech_duration_sec"] for s in seg_timings)
    episode_active_wpm = round(total_words / (total_active_speech_sec / 60.0), 1)
    episode_overall_wpm = round(total_words / (total_duration_sec / 60.0), 1)

    chapters = [
        {
            "timestamp": s["chapter_timestamp_mmss"],
            "start_sec": round(0.0 if s["index"] == 0 else s["window_start_sec"], 3),
            "segment_id": s["segment_id"],
            "title": s["chapter_title"],
        }
        for s in seg_timings
    ]

    elapsed_sec = round(time.perf_counter() - t0, 3)
    loud_post = norm_info["post"]

    timeline_payload = {
        "episode_id": episode_id,
        "title": seg_meta["title"],
        "visual_revision": "v7_full_episode_paper_archive",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "fps": FPS,
        "resolution": [1920, 1080],
        "optical_flow_interpolation": False,
        "total_frames": exact_frames,
        "total_duration_sec": round(total_duration_sec, 4),
        "total_duration_mmss": _format_youtube_chapter_ts(total_duration_sec),
        "approved_narrator": {
            "candidate_id": "E",
            "reference_variant": "E2",
            "persona_name": "The Disappointed Machine",
            "voice_id": "UBLHUGM5TXUP5zyPBpdS",
            "algorithm": "FFmpeg 48kHz WSOLA pitch-preserving atempo=1.15 + selective ordinary-gap trim + preserved comedic holds",
            "elevenlabs_new_credits_consumed": 0,
            "total_words": total_words,
            "active_speech_duration_sec": round(total_active_speech_sec, 3),
            "measured_active_speech_wpm": episode_active_wpm,
            "measured_overall_episode_wpm": episode_overall_wpm,
            "v5_baseline_median_f0_hz": f0_v5_hz,
            "v7_e2_median_f0_hz": f0_e2_hz,
            "f0_pitch_shift_hz": round(f0_e2_hz - f0_v5_hz, 2),
            "integrated_lufs": round(loud_post["input_i_lufs"], 2),
            "true_peak_dbtp": round(loud_post["input_tp_dbtp"], 2),
            "loudness_range_lra": round(loud_post["input_lra"], 2),
        },
        "audio_processing_elapsed_sec": elapsed_sec,
        "chapters": chapters,
        "subtitles": sub_info,
        "segments": [
            {k: v for k, v in s.items() if k != "phrase_windows_rel_sec"}
            for s in seg_timings
        ],
        "shots": shots,
    }

    save_json(ep_path / "exports" / "timeline.json", timeline_payload)
    save_json(ep_path / "review" / "timeline_v7.json", timeline_payload)
    save_json(ep_path / "exports" / "narration_e2_manifest.json", timeline_payload["approved_narrator"] | {
        "audio_processing_elapsed_sec": elapsed_sec,
        "wav_master": "episodes/ep001_derinkuyu/exports/narration_e2_master.wav",
        "mp3_master": "episodes/ep001_derinkuyu/exports/narration_e2_master.mp3",
        "chapters": chapters,
    })

    print(json.dumps({
        "total_duration_sec": timeline_payload["total_duration_sec"],
        "total_duration_mmss": timeline_payload["total_duration_mmss"],
        "total_frames": exact_frames,
        "shot_count": len(shots),
        "active_speech_wpm": episode_active_wpm,
        "overall_wpm": episode_overall_wpm,
        "f0_v5_hz": f0_v5_hz,
        "f0_e2_hz": f0_e2_hz,
        "integrated_lufs": timeline_payload["approved_narrator"]["integrated_lufs"],
        "true_peak_dbtp": timeline_payload["approved_narrator"]["true_peak_dbtp"],
        "subtitle_cues": sub_info["cue_count"],
        "elapsed_sec": elapsed_sec,
        "per_segment_wpm": [(s["segment_id"], s["active_speech_duration_sec"], s["active_speech_wpm"]) for s in seg_timings],
    }, indent=2))
    return timeline_payload


if __name__ == "__main__":
    build_v7_e2_master()
