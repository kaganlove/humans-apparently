#!/usr/bin/env python3
"""Synthesize and master the three comparable 45-60s V7.1 Narrator Auditions (E2, E5, E6)
using identical V7.1 script text on Voice E (UBLHUGM5TXUP5zyPBpdS), measuring WPM, F0 pitch lock,
prosodic inflection range, LUFS, and exact ElevenLabs credit consumption."""
from __future__ import annotations

import json
import math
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

from src.audio.cache import load_cache_manifest  # noqa: E402
from src.audio.elevenlabs_client import ElevenLabsManager  # noqa: E402
from src.audio.mastering import measure_loudness, normalize_to_broadcast_wav  # noqa: E402
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402

SAMPLE_RATE = 48000
VOICE_E_ID = "UBLHUGM5TXUP5zyPBpdS"


def _read_mono_48k(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr


def _write_stereo_48k(wav_path: Path, mono: np.ndarray) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mono, -0.99, 0.99) * 32767.0).astype(np.int16)
    st = np.column_stack([pcm, pcm]).ravel()
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(st.tobytes())


def _detect_pauses(mono: np.ndarray, min_sec: float = 0.20, thresh: float = 0.015) -> List[Tuple[float, float]]:
    hop = int(0.010 * SAMPLE_RATE)
    win = int(0.025 * SAMPLE_RATE)
    flags = [
        float(np.sqrt(np.mean(mono[p : p + win] ** 2) + 1e-12)) < thresh
        for p in range(0, max(1, len(mono) - win), hop)
    ]
    gaps: List[Tuple[float, float]] = []
    in_g = False
    gs = 0
    for i, q in enumerate(flags):
        if q and not in_g:
            in_g = True
            gs = i
        elif not q and in_g:
            in_g = False
            s_t, e_t = gs * 0.010, i * 0.010
            if (e_t - s_t) >= min_sec and s_t > 0.15 and e_t < (len(mono) / SAMPLE_RATE - 0.15):
                gaps.append((s_t, e_t))
    return gaps


def _crossfade(pieces: List[np.ndarray], xf_sec: float = 0.016) -> np.ndarray:
    xf = int(round(xf_sec * SAMPLE_RATE))
    out = pieces[0].copy()
    for nxt in pieces[1:]:
        if len(out) > xf and len(nxt) > xf:
            t = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            w = 0.5 * (1.0 + np.cos(math.pi * t))
            out = np.concatenate([out[:-xf], out[-xf:] * w + nxt[:xf] * (1.0 - w), nxt[xf:]])
        else:
            out = np.concatenate([out, nxt])
    return out


def _measure_prosody_and_wpm(wav_path: Path, word_count: int) -> Dict[str, float]:
    mono = _read_mono_48k(wav_path)
    dur = len(mono) / float(SAMPLE_RATE)
    hop = int(0.020 * SAMPLE_RATE)
    win = int(0.045 * SAMPLE_RATE)
    min_lag = int(SAMPLE_RATE / 195.0)
    max_lag = int(SAMPLE_RATE / 62.0)
    hann = np.hanning(win).astype(np.float32)

    voiced_t: List[float] = []
    f0_hz: List[float] = []
    for i in range(0, max(1, len(mono) - win), hop):
        fr = mono[i : i + win]
        rms = float(np.sqrt(np.mean(fr * fr) + 1e-12))
        if rms > 0.010:
            voiced_t.append(i / float(SAMPLE_RATE))
        if rms > 0.030:
            fz = (fr - fr.mean()) * hann
            corr = np.correlate(fz, fz, mode="full")[win - 1 :]
            if corr[0] > 1e-6:
                seg = corr[min_lag:max_lag]
                pk = int(np.argmax(seg)) + min_lag
                if corr[pk] / corr[0] > 0.42:
                    f0_hz.append(SAMPLE_RATE / float(pk))

    sp_start = voiced_t[0] if voiced_t else 0.0
    sp_end = (voiced_t[-1] + 0.04) if voiced_t else dur
    active_sec = max(1.0, sp_end - sp_start)
    med_f0 = float(np.median(f0_hz)) if f0_hz else 85.0
    iqr_f0 = float(np.percentile(f0_hz, 85) - np.percentile(f0_hz, 15)) if len(f0_hz) >= 8 else 0.0
    semitone_span = 12.0 * math.log2(max(1.01, float(np.percentile(f0_hz, 90)) / max(50.0, float(np.percentile(f0_hz, 10))))) if len(f0_hz) >= 8 else 0.0

    return {
        "total_duration_sec": round(dur, 3),
        "active_speech_sec": round(active_sec, 3),
        "overall_wpm": round(word_count / (dur / 60.0), 1),
        "active_speech_wpm": round(word_count / (active_sec / 60.0), 1),
        "median_f0_hz": round(med_f0, 1),
        "f0_85_15_iqr_hz": round(iqr_f0, 1),
        "inflection_span_semitones": round(semitone_span, 2),
    }


def _pace_to_target_wpm(
    raw_wav: Path,
    dst_wav: Path,
    word_count: int,
    target_wpm: float,
    comedic_pause_sec: float,
    ordinary_pause_sec: float,
    scratch: Path,
    tag: str,
) -> Tuple[List[Tuple[float, float]], float]:
    """Sculpt ordinary vs comedic pauses and apply pitch-preserving 48kHz WSOLA atempo to hit ~145-150 WPM cleanly."""
    mono = _read_mono_48k(raw_wav)
    # Trim leading/trailing silence
    win = int(0.02 * SAMPLE_RATE)
    hop = int(0.01 * SAMPLE_RATE)
    v_idx = [p for p in range(0, max(1, len(mono) - win), hop) if float(np.sqrt(np.mean(mono[p : p + win] ** 2))) > 0.010]
    if v_idx:
        mono = mono[max(0, v_idx[0] - int(0.08 * SAMPLE_RATE)) : min(len(mono), v_idx[-1] + win + int(0.10 * SAMPLE_RATE))]

    gaps = _detect_pauses(mono, min_sec=0.20, thresh=0.014)
    dur_m = len(mono) / float(SAMPLE_RATE)

    # Comedic beat positions in our 3-paragraph V7.1 excerpt:
    # ~0.31 ('...roll it shut across the tunnel.' -> 'Very effective security, though hopeless if anyone was expecting a parcel.')
    # ~0.39 (Paragraph break after parcel joke)
    # ~0.61 ('...and someone still checked on the vintage.' / paragraph break)
    # ~0.88 ('...true capacity remains uncertain.' -> 'Either way, after week three...')
    comedic_targets = [0.27, 0.37, 0.58, 0.64, 0.86]
    comedic_gis = set()
    for rel in comedic_targets:
        best_i, best_d = None, 99.0
        for gi, (ga, gb) in enumerate(gaps):
            d = abs(0.5 * (ga + gb) - rel * dur_m)
            if d < best_d and (gb - ga) >= 0.25:
                best_i, best_d = gi, d
        if best_i is not None and best_d < 3.5:
            comedic_gis.add(best_i)

    pieces: List[np.ndarray] = []
    phrase_bounds_1x: List[Tuple[float, float]] = []
    cur_s = 0.0
    run_samples = 0
    xf_n = int(0.016 * SAMPLE_RATE)

    for gi, (ga, gb) in enumerate(gaps):
        ia, ib = int(round(cur_s * SAMPLE_RATE)), int(round(ga * SAMPLE_RATE))
        if ib - ia > int(0.06 * SAMPLE_RATE):
            ph = mono[ia:ib]
            p0 = run_samples / float(SAMPLE_RATE)
            pieces.append(ph)
            run_samples += len(ph) - (xf_n if len(pieces) > 1 else 0)
            p1 = run_samples / float(SAMPLE_RATE)
            phrase_bounds_1x.append((p0, p1))

            want_s = comedic_pause_sec if gi in comedic_gis else min(gb - ga, ordinary_pause_sec)
            g_arr = np.zeros(int(round(want_s * SAMPLE_RATE)), dtype=np.float32)
            pieces.append(g_arr)
            run_samples += len(g_arr) - xf_n
            cur_s = gb

    tail = mono[int(round(cur_s * SAMPLE_RATE)) :]
    if len(tail) > int(0.05 * SAMPLE_RATE):
        p0 = run_samples / float(SAMPLE_RATE)
        pieces.append(tail)
        run_samples += len(tail) - (xf_n if len(pieces) > 1 else 0)
        p1 = run_samples / float(SAMPLE_RATE)
        phrase_bounds_1x.append((p0, p1))

    sculpted = _crossfade(pieces, xf_sec=0.016)
    cur_dur = len(sculpted) / float(SAMPLE_RATE)
    target_dur = (word_count / target_wpm) * 60.0
    atempo = max(1.00, min(1.22, cur_dur / max(10.0, target_dur)))

    tmp_in = scratch / f"_sculpt_{tag}.wav"
    tmp_at = scratch / f"_atempo_{tag}.wav"
    _write_stereo_48k(tmp_in, sculpted)

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_in),
            "-af", f"atempo={atempo:.4f}",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_at),
        ],
        check=True,
    )

    normalize_to_broadcast_wav(tmp_at, dst_wav, target_i=-16.0, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE)
    # Apply transparent oversampled true-peak ceiling (< -1.2 dBTP)
    tmp_tp = scratch / f"_tp_{tag}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(dst_wav),
            "-af", "aresample=192000,alimiter=limit=0.82:level=false:attack=5:release=50,aresample=48000",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_tp),
        ],
        check=True,
    )
    shutil.move(str(tmp_tp), str(dst_wav))

    final_dur = len(_read_mono_48k(dst_wav)) / float(SAMPLE_RATE)
    scale = final_dur / max(0.1, cur_dur)
    phrase_bounds_out = [(round(a * scale, 3), round(b * scale, 3)) for a, b in phrase_bounds_1x]
    return phrase_bounds_out, round(atempo, 4)


def build_v71_narrator_auditions(episode_id: str = "ep001_derinkuyu") -> Dict[str, Any]:
    t0 = time.perf_counter()
    ep_path = episode_dir(episode_id)
    script_v71 = load_json(ep_path / "narration_segments_v7_1.json")
    identical_text = script_v71["audition_excerpt_v7_1"]
    word_count = len(identical_text.split())

    mgr = ElevenLabsManager()
    acct_before = mgr.validate_account()
    cache_before = load_cache_manifest()
    credits_before = float(cache_before.get("total_billed_credits", 0.0))
    rem_credits = (acct_before.get("subscription") or {}).get("remaining_account_credits")

    out_dir = ep_path / "audio" / "v7_1_auditions"
    scratch = out_dir / "_scratch"
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)

    specs = [
        {
            "id": "E2",
            "label": "E2 — Approved V7 Baseline (1.15x Clinical Deadpan)",
            "recommended": False,
            "creative_intent": "Existing high-stability (0.94) emotionally flat reference baseline.",
            "settings": {
                "stability": 0.94,
                "similarity_boost": 0.84,
                "style": 0.00,
                "use_speaker_boost": False,
                "speed": 0.88,
            },
            "previous_text": None,
            "next_text": None,
            "target_wpm": 146.5,
            "comedic_pause_sec": 0.64,
            "ordinary_pause_sec": 0.16,
        },
        {
            "id": "E5",
            "label": "E5 — Conversational Inflection & Understated Amusement",
            "recommended": False,
            "creative_intent": "Same deep British Voice E, relaxed stability (0.50) + conversational context for natural upward/downward phrasing and dry warmth.",
            "settings": {
                "stability": 0.50,
                "similarity_boost": 0.84,
                "style": 0.14,
                "use_speaker_boost": True,
                "speed": 1.01,
            },
            "previous_text": (
                "Once you climb down into the tunnels, though, you stop thinking about geology "
                "and start picturing the ordinary people trying to live down here, which is quietly hilarious."
            ),
            "next_text": "You really cannot fault their commitment to comfort in the middle of an emergency.",
            "target_wpm": 147.5,
            "comedic_pause_sec": 0.68,
            "ordinary_pause_sec": 0.18,
        },
        {
            "id": "E6",
            "label": "E6 — Dry, Cynical, Curious & Crisp Comedic Timing (Recommended)",
            "recommended": True,
            "creative_intent": "Same deep British Voice E, expressive stability (0.38) + style (0.24) for intellectual curiosity, slight incredulity on 20,000 math, and sharp comedic landings.",
            "settings": {
                "stability": 0.38,
                "similarity_boost": 0.85,
                "style": 0.24,
                "use_speaker_boost": True,
                "speed": 1.00,
            },
            "previous_text": (
                "Pause for a second and appreciate both the sheer ingenuity of this trap "
                "and the wildly optimistic arithmetic people still repeat about it."
            ),
            "next_text": "Honestly, for an improvised species armed with hand picks, it is hard not to be impressed.",
            "target_wpm": 147.0,
            "comedic_pause_sec": 0.74,
            "ordinary_pause_sec": 0.17,
        },
    ]

    results: Dict[str, Any] = {}
    for sp in specs:
        cid = sp["id"]
        raw_wav = scratch / f"raw_{cid}.wav"
        fin_wav = out_dir / f"audition_v7_1_{cid}.wav"
        fin_mp3 = out_dir / f"audition_v7_1_{cid}.mp3"

        synth_entry = mgr.synthesize_segment(
            segment_id=f"v7_1_audition_{cid}",
            text=identical_text,
            voice_id=VOICE_E_ID,
            voice_settings_dict=sp["settings"],
            dst_wav_path=raw_wav,
            previous_text=sp["previous_text"],
            next_text=sp["next_text"],
            normalize_loudness=False,
            account_remaining_credits=rem_credits,
        )

        phrase_bounds, applied_atempo = _pace_to_target_wpm(
            raw_wav=raw_wav,
            dst_wav=fin_wav,
            word_count=word_count,
            target_wpm=sp["target_wpm"],
            comedic_pause_sec=sp["comedic_pause_sec"],
            ordinary_pause_sec=sp["ordinary_pause_sec"],
            scratch=scratch,
            tag=cid,
        )

        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(fin_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(fin_mp3)],
            check=True,
        )

        prosody = _measure_prosody_and_wpm(fin_wav, word_count)
        loud = measure_loudness(fin_wav)

        results[cid] = {
            "candidate_id": cid,
            "label": sp["label"],
            "recommended": sp["recommended"],
            "voice_id": VOICE_E_ID,
            "creative_intent": sp["creative_intent"],
            "elevenlabs_settings": sp["settings"],
            "contextual_conditioning_used": bool(sp["previous_text"]),
            "post_wsola_atempo": applied_atempo,
            "wav_file": str(fin_wav.relative_to(PROJECT_ROOT)),
            "mp3_file": str(fin_mp3.relative_to(PROJECT_ROOT)),
            "word_count": word_count,
            "characters": len(identical_text),
            **prosody,
            "integrated_lufs": round(loud["input_i_lufs"], 2),
            "true_peak_dbtp": round(loud["input_tp_dbtp"], 2),
            "cache_hit": bool(synth_entry.get("cache_hit", False)),
            "credits_billed_this_call": 0.0 if synth_entry.get("cache_hit") else float(synth_entry.get("estimated_credits", 0.0)),
            "phrase_windows_sec": phrase_bounds,
        }

    shutil.rmtree(scratch, ignore_errors=True)
    cache_after = load_cache_manifest()
    credits_after = float(cache_after.get("total_billed_credits", 0.0))
    acct_after = mgr.validate_account()

    manifest = {
        "episode_id": episode_id,
        "revision": "v7_1_narrator_refinement",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "voice_id_preserved": VOICE_E_ID,
        "identical_text_verified": True,
        "audition_text": identical_text,
        "word_count": word_count,
        "character_count": len(identical_text),
        "creative_targets": {
            "deep_vocal_register": "9/10",
            "boredom": "5/10",
            "cynicism": "8/10",
            "expressiveness": "5/10",
            "intellectual_curiosity": "8/10",
            "comedic_delivery": "9/10",
            "warmth": "4/10",
        },
        "recommended_audition": "E6",
        "elevenlabs_credits_consumed_v7_1": round(credits_after - credits_before, 1),
        "elevenlabs_remaining_account_credits": (acct_after.get("subscription") or {}).get("remaining_account_credits"),
        "processing_elapsed_sec": round(time.perf_counter() - t0, 3),
        "auditions": {k: {kk: vv for kk, vv in v.items() if kk != "phrase_windows_sec"} for k, v in results.items()},
        "e6_phrase_windows_sec": results["E6"]["phrase_windows_sec"],
    }
    save_json(ep_path / "review" / "v7_1_auditions_manifest.json", manifest)
    print(json.dumps({
        "credits_consumed": manifest["elevenlabs_credits_consumed_v7_1"],
        "remaining_account_credits": manifest["elevenlabs_remaining_account_credits"],
        "elapsed_sec": manifest["processing_elapsed_sec"],
        "summary": {
            k: {
                "dur_s": v["total_duration_sec"],
                "active_wpm": v["active_speech_wpm"],
                "median_f0_hz": v["median_f0_hz"],
                "inflection_semitones": v["inflection_span_semitones"],
                "lufs": v["integrated_lufs"],
                "tp_dbtp": v["true_peak_dbtp"],
            }
            for k, v in results.items()
        },
    }, indent=2))
    return manifest


if __name__ == "__main__":
    build_v71_narrator_auditions()
