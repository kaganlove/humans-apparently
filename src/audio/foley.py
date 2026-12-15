"""First-party procedural environmental foley & subterranean atmosphere synthesizer (V7.1+).

All effects are synthesized deterministically in vectorized 48 kHz NumPy at subtle archival levels
(-27 to -42 dBFS) so narration remains crisp, relaxing, and foregrounded without distracting music or loud SFX.
"""
from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

SAMPLE_RATE = 48000


def _moving_avg(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return x
    pad_l = k // 2
    pad_r = k - 1 - pad_l
    padded = np.pad(x.astype(np.float64), (pad_l, pad_r), mode="constant")
    csum = np.empty(len(padded) + 1, dtype=np.float64)
    csum[0] = 0.0
    np.cumsum(padded, out=csum[1:])
    return ((csum[k:] - csum[:-k]) / float(k)).astype(np.float32)


def _bandpass_approx(x: np.ndarray, lp_k: int, hp_k: int) -> np.ndarray:
    """Fast zero-phase-like smooth bandpass using difference of moving averages."""
    low = _moving_avg(x, lp_k)
    very_low = _moving_avg(low, hp_k)
    return (low - very_low).astype(np.float32)


def synth_gentle_room_ambience(duration_sec: float, seed: int = 710) -> np.ndarray:
    """Warm, quiet subterranean limestone cavern air bed (~ -42 dBFS)."""
    n = max(SAMPLE_RATE, int(round(duration_sec * SAMPLE_RATE)))
    rng = np.random.default_rng(seed)
    w_l = rng.standard_normal(n).astype(np.float32)
    w_r = rng.standard_normal(n).astype(np.float32)
    air_l = _bandpass_approx(w_l, lp_k=140, hp_k=900) * 0.018
    air_r = _bandpass_approx(w_r, lp_k=145, hp_k=920) * 0.018
    return np.column_stack([air_l, air_r])


def synth_stone_door_roll(duration_sec: float = 3.8, seed: int = 711) -> np.ndarray:
    """Deep, tactile volcanic-tuff millstone rolling rumble + soft wooden crossbar latch settle."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(seed)

    # Low mineral friction (90-220 Hz) modulated by irregular stone rim grain
    noise = rng.standard_normal(n).astype(np.float32)
    grit = _bandpass_approx(noise, lp_k=110, hp_k=540)
    grain_mod = 0.65 + 0.35 * np.sin(2.0 * math.pi * 2.3 * t + 0.4 * np.sin(2.0 * math.pi * 0.7 * t))

    env = np.maximum(0.0, np.sin(np.clip(t / max(0.2, duration_sec - 0.35), 0.0, 1.0) * math.pi)) ** 0.75
    roll = grit * grain_mod * env * 0.085

    # Soft low stone settle thud + wooden bar clack at tail
    out = roll.copy()
    thud_idx = int(max(0, duration_sec - 0.38) * SAMPLE_RATE)
    thud_len = min(int(0.32 * SAMPLE_RATE), n - thud_idx)
    if thud_len > 64:
        tt = np.linspace(0.0, thud_len / SAMPLE_RATE, thud_len, dtype=np.float32)
        thud = np.sin(2.0 * math.pi * (78.0 - 28.0 * tt) * tt) * np.exp(-tt * 14.0) * 0.048
        clack = _bandpass_approx(rng.standard_normal(thud_len).astype(np.float32), lp_k=22, hp_k=110) * np.exp(-tt * 38.0) * 0.035
        out[thud_idx : thud_idx + thud_len] += thud + clack

    return np.column_stack([out * 1.02, np.roll(out, 18) * 0.96])


def synth_stone_footstep(seed: int = 712) -> np.ndarray:
    """Soft leather boot step on dusty carved tuff floor (~0.18s)."""
    n = int(0.18 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.18, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    heel = np.sin(2.0 * math.pi * 95.0 * t) * np.exp(-t * 42.0) * 0.022
    grit = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=14, hp_k=95) * np.exp(-t * 28.0) * 0.030
    mono = heel + grit
    return np.column_stack([mono, mono * 0.94])


def synth_stone_excavation_tap(seed: int = 713) -> np.ndarray:
    """Distant damped chisel/pickaxe tap into porous tuff + tiny pebble trickle (~0.34s)."""
    n = int(0.34 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.34, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    strike = (
        np.sin(2.0 * math.pi * 410.0 * t) * np.exp(-t * 55.0) * 0.020
        + _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=8, hp_k=45) * np.exp(-t * 36.0) * 0.028
    )
    # Tiny pebble crumbs 90ms..260ms
    pebbles = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=5, hp_k=24) * np.exp(-((t - 0.16) ** 2) / 0.004) * 0.012
    mono = strike + pebbles
    return np.column_stack([mono * 0.90, np.roll(mono, 24) * 1.05])


def synth_cloth_rustle(duration_sec: float = 0.28, seed: int = 714) -> np.ndarray:
    """Subtle wool cloak / garment movement on shrug or parcel set-down."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    band = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=6, hp_k=36)
    env = np.maximum(0.0, np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi))
    mono = band * env * 0.018
    return np.column_stack([mono, mono])


def synth_water_pour_or_drip(mode: str = "drip", duration_sec: float = 1.4, seed: int = 715) -> np.ndarray:
    """Gentle cistern water droplet or soft winery must trickle."""
    rng = np.random.default_rng(seed)
    if mode == "drip":
        n = int(0.24 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.24, n, dtype=np.float32)
        # Classic rising bubble pitch sweep (520 -> 980 Hz)
        freq = 520.0 + 1900.0 * np.clip(t, 0.0, 0.06)
        drop = np.sin(2.0 * math.pi * freq * t) * np.exp(-t * 34.0) * 0.020
        return np.column_stack([drop * 0.95, np.roll(drop, 32) * 0.88])

    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    trickle = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=9, hp_k=52)
    mod = 0.6 + 0.4 * np.sin(2.0 * math.pi * 6.5 * t + 0.8 * np.sin(2.0 * math.pi * 1.9 * t))
    env = np.maximum(0.0, np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi)) ** 0.6
    mono = trickle * mod * env * 0.024
    return np.column_stack([mono * 1.04, np.roll(mono, 14) * 0.94])


def synth_quiet_chicken_cluck(seed: int = 716) -> np.ndarray:
    """Restrained, naturalistic low-volume hen 'buk-buk' throat pulse (~0.30s, never cartoony)."""
    n = int(0.30 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.30, n, dtype=np.float32)
    # Two soft formant bursts around 340 Hz & 680 Hz
    env1 = np.exp(-((t - 0.055) ** 2) / 0.0006)
    env2 = np.exp(-((t - 0.175) ** 2) / 0.0009)
    f0 = 330.0 - 55.0 * t
    sig = (np.sin(2.0 * math.pi * f0 * t) + 0.55 * np.sin(2.0 * math.pi * f0 * 2.02 * t)) * (env1 + 0.8 * env2) * 0.019
    return np.column_stack([sig, sig * 0.95])


def synth_archive_folder_open(duration_sec: float = 0.52, seed: int = 731) -> np.ndarray:
    """Subtle heavy cardstock dossier cover lifting open + linen spine flex (~ -29 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    paper_sweep = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=7, hp_k=44)
    env = np.maximum(0.0, np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi)) ** 0.85
    spine_creak = np.sin(2.0 * math.pi * (145.0 - 30.0 * t) * t) * np.exp(-((t - 0.14) ** 2) / 0.004) * 0.011
    mono = paper_sweep * env * 0.022 + spine_creak
    return np.column_stack([mono * 1.03, np.roll(mono, 16) * 0.94])


def synth_archive_page_slide(duration_sec: float = 0.36, seed: int = 732) -> np.ndarray:
    """Quiet cotton-rag specimen plate sliding across archival desk (~ -32 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    friction = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=5, hp_k=30)
    env = np.exp(-((t - duration_sec * 0.45) ** 2) / 0.018)
    mono = friction * env * 0.016
    return np.column_stack([mono * 0.94, np.roll(mono, 20) * 1.04])


def synth_archive_folder_close(duration_sec: float = 0.46, seed: int = 733) -> np.ndarray:
    """Warm damped cardstock dossier cover settling shut onto wooden desk (~ -28 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    air_whoosh = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=12, hp_k=68) * np.exp(-((t - 0.14) ** 2) / 0.008) * 0.018
    settle_thud = np.sin(2.0 * math.pi * (88.0 - 26.0 * np.clip(t - 0.18, 0.0, 0.25)) * np.clip(t - 0.18, 0.0, 0.28)) * np.exp(-np.clip(t - 0.18, 0.0, 1.0) * 26.0) * (t >= 0.18) * 0.030
    mono = air_whoosh + settle_thud
    return np.column_stack([mono, np.roll(mono, 12) * 0.96])


def synth_archive_stamp(seed: int = 734) -> np.ndarray:
    """Restrained wooden hand-stamp press ('ARCHIVED') + subtle ink release (~0.32s, ~ -27 dBFS)."""
    n = int(0.32 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.32, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    wood_press = np.sin(2.0 * math.pi * 112.0 * t) * np.exp(-t * 36.0) * 0.030
    crisp_contact = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=8, hp_k=48) * np.exp(-t * 48.0) * 0.025
    lift = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=6, hp_k=32) * np.exp(-((t - 0.18) ** 2) / 0.0008) * 0.009
    mono = wood_press + crisp_contact + lift
    return np.column_stack([mono * 1.02, mono * 0.96])


def mix_foley_cue_sheet(
    duration_sec: float,
    cues: List[Tuple[float, str, Dict]],
) -> Tuple[np.ndarray, List[Dict]]:
    """Build complete stereo 48kHz atmospheric + foley bed from timestamped event cues."""
    bed = synth_gentle_room_ambience(duration_sec)
    n_tot = len(bed)
    log: List[Dict] = []

    for t_sec, kind, params in cues:
        if kind == "stone_door_roll":
            clip = synth_stone_door_roll(duration_sec=float(params.get("dur", 3.8)), seed=int(params.get("seed", 711)))
        elif kind == "footstep":
            clip = synth_stone_footstep(seed=int(params.get("seed", 712)))
        elif kind == "excavation_tap":
            clip = synth_stone_excavation_tap(seed=int(params.get("seed", 713)))
        elif kind == "cloth":
            clip = synth_cloth_rustle(duration_sec=float(params.get("dur", 0.28)), seed=int(params.get("seed", 714)))
        elif kind == "water_drip":
            clip = synth_water_pour_or_drip("drip", seed=int(params.get("seed", 715)))
        elif kind == "water_pour":
            clip = synth_water_pour_or_drip("pour", duration_sec=float(params.get("dur", 1.8)), seed=int(params.get("seed", 715)))
        elif kind == "quiet_chicken":
            clip = synth_quiet_chicken_cluck(seed=int(params.get("seed", 716)))
        elif kind == "folder_open":
            clip = synth_archive_folder_open(duration_sec=float(params.get("dur", 0.52)), seed=int(params.get("seed", 731)))
        elif kind == "page_slide":
            clip = synth_archive_page_slide(duration_sec=float(params.get("dur", 0.36)), seed=int(params.get("seed", 732)))
        elif kind == "folder_close":
            clip = synth_archive_folder_close(duration_sec=float(params.get("dur", 0.46)), seed=int(params.get("seed", 733)))
        elif kind == "archive_stamp":
            clip = synth_archive_stamp(seed=int(params.get("seed", 734)))
        else:
            continue

        gain = float(params.get("gain", 1.0))
        i0 = max(0, int(round(t_sec * SAMPLE_RATE)))
        i1 = min(n_tot, i0 + len(clip))
        if i1 > i0:
            bed[i0:i1] += clip[: i1 - i0] * gain
            log.append({"time_sec": round(t_sec, 2), "foley_type": kind, "duration_sec": round((i1 - i0) / SAMPLE_RATE, 2)})

    return np.clip(bed, -0.35, 0.35), log


def write_stereo_wav(path: Path, stereo_samples: np.ndarray) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(stereo_samples, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.ravel().tobytes())
    return path
