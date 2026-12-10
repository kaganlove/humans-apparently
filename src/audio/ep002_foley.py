"""Episode 002 — Restrained First-Party Procedural Wheatbelt & Emu Sound Design (`src/audio/ep002_foley.py`).

Synthesizes subtle, naturalistic 48 kHz stereo atmospheric & foley cues (-28 to -44 dBFS) per Part 6:
- Wind moving through wheat & quiet rural insects
- Quiet Australian bush bird calls
- Footsteps on dry Western Australian earth
- Paper handling, pencil writing, and farm account-book closing
- Rural railway steam/wheel arrival ambience
- Newspaper printing press rhythm
- Wooden post & wire fence repair taps
- Biologically accurate low booming / drumming / grunting emu vocalizations (110–165 Hz resonant throat pouch; NEVER chicken clucks!)
- Shared archival dossier open/slide/close/stamp cues

Strictly excluded: gunfire, animal distress sounds, comedic explosions, meme sounds, laugh tracks, or dramatic music.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np

from src.audio.foley import (
    SAMPLE_RATE,
    _bandpass_approx,
    synth_archive_folder_close,
    synth_archive_folder_open,
    synth_archive_page_slide,
    synth_archive_stamp,
    synth_cloth_rustle,
)


def synth_wheatbelt_breeze_bed(duration_sec: float, seed: int = 2001) -> np.ndarray:
    """Gentle dry Wheatbelt breeze moving through golden stalks + subtle distant rural insect shimmer (~ -43 dBFS)."""
    n = max(SAMPLE_RATE, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, n / float(SAMPLE_RATE), n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(seed)
    w_l = rng.standard_normal(n).astype(np.float32)
    w_r = rng.standard_normal(n).astype(np.float32)
    swell = 0.68 + 0.32 * np.sin(2.0 * math.pi * 0.11 * t + 0.5 * np.sin(2.0 * math.pi * 0.037 * t))
    wind_l = _bandpass_approx(w_l, lp_k=95, hp_k=720) * swell * 0.015
    wind_r = _bandpass_approx(w_r, lp_k=102, hp_k=740) * swell * 0.015
    # Very quiet warm cicada/insect high band (-48 dBFS)
    ins_env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 0.08 * t + 1.2)
    ins = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=4, hp_k=14) * ins_env * 0.0032
    return np.column_stack([wind_l + ins, wind_r + ins * 0.92])


def synth_emu_low_drum_boom(mode: str = "double_drum", seed: int = 2010) -> np.ndarray:
    """
    Biologically accurate emu throat-sac drumming / low booming vocalization (~85–145 Hz resonant thump
    or soft 155 Hz grunt — zero chicken clucks!).
    """
    if mode == "grunt":
        n = int(0.34 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.34, n, dtype=np.float32)
        rng = np.random.default_rng(seed)
        env = np.exp(-((t - 0.11) ** 2) / 0.0045)
        f0 = 138.0 - 24.0 * t
        pulse = (
            np.sin(2.0 * math.pi * f0 * t)
            + 0.42 * np.sin(2.0 * math.pi * f0 * 1.98 * t)
            + _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=45, hp_k=220) * 0.35
        )
        sig = pulse * env * 0.020
        return np.column_stack([sig, np.roll(sig, 14) * 0.96])

    # Resonant hollow double-drum boom (~0.75s)
    n = int(0.76 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.76, n, dtype=np.float32)
    b1 = np.exp(-np.clip(t - 0.05, 0.0, 1.0) * 13.0) * (t >= 0.05) * np.sin(2.0 * math.pi * (104.0 - 16.0 * np.clip(t - 0.05, 0.0, 0.4)) * np.clip(t - 0.05, 0.0, 0.7))
    b2 = np.exp(-np.clip(t - 0.34, 0.0, 1.0) * 11.5) * (t >= 0.34) * np.sin(2.0 * math.pi * (96.0 - 14.0 * np.clip(t - 0.34, 0.0, 0.4)) * np.clip(t - 0.34, 0.0, 0.5))
    sig = (b1 * 0.85 + b2) * 0.026
    return np.column_stack([sig * 1.02, np.roll(sig, 18) * 0.95])


def synth_dry_earth_footstep(seed: int = 2011) -> np.ndarray:
    """Boot or heavy 3-toed stride on dry red sandy earth & wheat stubble (~0.20s)."""
    n = int(0.20 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.20, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    thump = np.sin(2.0 * math.pi * 84.0 * t) * np.exp(-t * 38.0) * 0.018
    crunch = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=9, hp_k=65) * np.exp(-t * 24.0) * 0.022
    mono = thump + crunch
    return np.column_stack([mono, mono * 0.94])


def synth_wheat_rustle(duration_sec: float = 1.2, seed: int = 2012) -> np.ndarray:
    """Dry golden wheat stalks brushing gently as farmer or emu moves through crop."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    stalks = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=5, hp_k=28)
    env = np.maximum(0.0, np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi)) ** 0.75
    mono = stalks * env * 0.016
    return np.column_stack([mono * 0.96, np.roll(mono, 22) * 1.03])


def synth_quiet_bush_bird(seed: int = 2013) -> np.ndarray:
    """Distant restrained Australian magpie/pipit two-note whistle (~0.42s, -36 dBFS)."""
    n = int(0.42 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.42, n, dtype=np.float32)
    e1 = np.exp(-((t - 0.09) ** 2) / 0.0014)
    e2 = np.exp(-((t - 0.24) ** 2) / 0.0018)
    sig = (np.sin(2.0 * math.pi * 1420.0 * t) * e1 + np.sin(2.0 * math.pi * 1180.0 * t) * e2) * 0.009
    return np.column_stack([sig * 0.85, np.roll(sig, 26) * 1.05])


def synth_pencil_and_ledger(mode: str = "close_book", seed: int = 2014) -> np.ndarray:
    """Account book cover quietly closing or fountain-pen/pencil scratch on paper."""
    rng = np.random.default_rng(seed)
    if mode == "pencil":
        n = int(0.55 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.55, n, dtype=np.float32)
        scr = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=4, hp_k=22)
        cadence = np.abs(np.sin(2.0 * math.pi * 4.5 * t)) * np.exp(-t * 2.2)
        mono = scr * cadence * 0.015
        return np.column_stack([mono, mono * 0.95])
    # Quiet account book closing
    return synth_archive_folder_close(duration_sec=0.38, seed=seed) * 0.78


def synth_rural_railway_arrival(duration_sec: float = 3.2, seed: int = 2015) -> np.ndarray:
    """Restrained 1932 rural platform steam chuff & iron wheel deceleration (~ -31 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    steam = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=14, hp_k=90)
    chuff_rate = 3.6 - 0.65 * t
    chuff = (0.45 + 0.55 * np.maximum(0.0, np.sin(2.0 * math.pi * chuff_rate * t))) * np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi)
    rail_low = np.sin(2.0 * math.pi * 68.0 * t) * 0.25
    mono = (steam * chuff + rail_low * chuff) * 0.020
    return np.column_stack([mono * 1.02, np.roll(mono, 20) * 0.95])


def synth_printing_press(duration_sec: float = 2.6, seed: int = 2016) -> np.ndarray:
    """Rhythmic 1930s newspaper roller clatter & paper feed (~ -32 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    pulse = (np.maximum(0.0, np.sin(2.0 * math.pi * 3.2 * t)) ** 6)
    mech = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=10, hp_k=55) * (0.35 + 0.65 * pulse)
    env = np.maximum(0.0, np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi)) ** 0.5
    mono = mech * env * 0.019
    return np.column_stack([mono * 0.97, np.roll(mono, 14) * 1.02])


def synth_fence_repair_tap(seed: int = 2017) -> np.ndarray:
    """Wooden mallet on jarrah fence post + taut wire twang (~0.40s)."""
    n = int(0.40 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.40, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    wood = np.sin(2.0 * math.pi * 168.0 * t) * np.exp(-t * 34.0) * 0.022
    wire = np.sin(2.0 * math.pi * (310.0 + 18.0 * np.exp(-t * 12.0)) * t) * np.exp(-t * 11.0) * 0.011
    grit = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=8, hp_k=40) * np.exp(-t * 45.0) * 0.016
    mono = wood + wire + grit
    return np.column_stack([mono, np.roll(mono, 12) * 0.95])


def mix_ep002_foley_cues(
    duration_sec: float,
    cues: List[Tuple[float, str, Dict[str, Any]]],
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    """Assemble full-episode stereo 48 kHz Wheatbelt ambience + subtle foley cues."""
    bed = synth_wheatbelt_breeze_bed(duration_sec)
    n_tot = len(bed)
    log: List[Dict[str, Any]] = []

    for t_sec, kind, params in cues:
        seed = int(params.get("seed", 2020))
        dur = float(params.get("dur", 1.2))
        if kind == "emu_boom":
            clip = synth_emu_low_drum_boom("double_drum", seed=seed)
        elif kind == "emu_grunt":
            clip = synth_emu_low_drum_boom("grunt", seed=seed)
        elif kind == "footstep_earth":
            clip = synth_dry_earth_footstep(seed=seed)
        elif kind == "wheat_rustle":
            clip = synth_wheat_rustle(duration_sec=dur, seed=seed)
        elif kind == "bush_bird":
            clip = synth_quiet_bush_bird(seed=seed)
        elif kind == "pencil":
            clip = synth_pencil_and_ledger("pencil", seed=seed)
        elif kind == "ledger_close":
            clip = synth_pencil_and_ledger("close_book", seed=seed)
        elif kind == "paper_handle":
            clip = synth_archive_page_slide(duration_sec=0.34, seed=seed)
        elif kind == "railway":
            clip = synth_rural_railway_arrival(duration_sec=dur, seed=seed)
        elif kind == "printing_press":
            clip = synth_printing_press(duration_sec=dur, seed=seed)
        elif kind == "fence_tap":
            clip = synth_fence_repair_tap(seed=seed)
        elif kind == "cloth":
            clip = synth_cloth_rustle(duration_sec=0.28, seed=seed)
        elif kind == "folder_open":
            clip = synth_archive_folder_open(duration_sec=float(params.get("dur", 0.52)), seed=seed)
        elif kind == "page_slide":
            clip = synth_archive_page_slide(duration_sec=float(params.get("dur", 0.36)), seed=seed)
        elif kind == "folder_close":
            clip = synth_archive_folder_close(duration_sec=float(params.get("dur", 0.46)), seed=seed)
        elif kind == "archive_stamp":
            clip = synth_archive_stamp(seed=seed)
        else:
            continue

        gain = float(params.get("gain", 1.0))
        i0 = max(0, int(round(t_sec * SAMPLE_RATE)))
        i1 = min(n_tot, i0 + len(clip))
        if i1 > i0:
            bed[i0:i1] += clip[: i1 - i0] * gain
            log.append({"time_sec": round(t_sec, 2), "foley_type": kind, "duration_sec": round((i1 - i0) / SAMPLE_RATE, 2)})

    return np.clip(bed, -0.32, 0.32), log
