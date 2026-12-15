"""Restrained Victorian London, Westminster & Brick Sewer Environmental Foley (Archive Entry 003).

Reuses validated channel foley (`src/audio/foley.py` & `src/audio/ep002_foley.py`) and adds subtle,
audio-only-friendly Victorian atmosphere (-28 to -42 dBFS). Strictly avoids loud flushing noises,
bodily effects, meme SFX, or intrusive music so narration stays relaxing and primary.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np

from src.audio.ep002_foley import synth_pencil_and_ledger
from src.audio.foley import (
    SAMPLE_RATE,
    _bandpass_approx,
    synth_archive_folder_close,
    synth_archive_folder_open,
    synth_archive_page_slide,
    synth_archive_stamp,
    synth_cloth_rustle,
    synth_gentle_room_ambience,
    synth_stone_excavation_tap,
    synth_stone_footstep,
    synth_water_pour_or_drip,
)


def synth_thames_water_bed(duration_sec: float, seed: int = 3001) -> np.ndarray:
    """Subtle Victorian riverside air & slow Thames water lap (~ -41 dBFS)."""
    n = max(SAMPLE_RATE, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, n / float(SAMPLE_RATE), n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(seed)
    air_l = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=125, hp_k=820)
    air_r = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=132, hp_k=850)
    lap = 0.72 + 0.28 * np.sin(2.0 * math.pi * 0.22 * t + 0.5 * np.sin(2.0 * math.pi * 0.07 * t))
    return np.column_stack([air_l * lap * 0.014, air_r * lap * 0.014]).astype(np.float32)


def synth_victorian_carriage_pass(duration_sec: float = 2.4, seed: int = 3010) -> np.ndarray:
    """Distant horse-drawn carriage wheels & soft clip-clop on London cobblestones (~ -33 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(seed)
    wheel = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=36, hp_k=210)
    env = np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi) ** 0.85
    mono = wheel * env * 0.016
    for step_t in np.arange(0.22, duration_sec - 0.2, 0.34):
        idx = int(step_t * SAMPLE_RATE)
        ln = min(int(0.09 * SAMPLE_RATE), n - idx)
        if ln > 32:
            tt = np.linspace(0.0, ln / float(SAMPLE_RATE), ln, dtype=np.float32)
            clop = np.sin(2.0 * math.pi * (420.0 if int(step_t * 10) % 2 == 0 else 360.0) * tt) * np.exp(-tt * 65.0) * 0.013
            mono[idx : idx + ln] += clop * float(env[idx])
    return np.column_stack([mono * 1.02, np.roll(mono, 20) * 0.95]).astype(np.float32)


def synth_casement_window_latch(mode: str = "open", seed: int = 3012) -> np.ndarray:
    """Crisp brass casement latch click + wooden window sash movement (~0.48s, ~ -30 dBFS)."""
    n = int(0.48 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.48, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    brass_click = np.sin(2.0 * math.pi * (780.0 if mode == "open" else 640.0) * t) * np.exp(-t * 85.0) * 0.018
    slide = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=10, hp_k=58) * np.exp(-((t - 0.22) ** 2) / 0.012) * 0.017
    thud_t = np.clip(t - 0.34, 0.0, 0.2)
    settle = np.sin(2.0 * math.pi * 118.0 * thud_t) * np.exp(-thud_t * 46.0) * (t >= 0.34) * (0.022 if mode == "close" else 0.012)
    mono = brass_click + slide + settle
    return np.column_stack([mono, np.roll(mono, 12) * 0.96]).astype(np.float32)


def synth_restrained_cistern_pull(seed: int = 3014) -> np.ndarray:
    """Gentle brass pull-chain clink + brief distant pipe water trickle (never loud or crude)."""
    n = int(1.15 * SAMPLE_RATE)
    t = np.linspace(0.0, 1.15, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    chain = np.sin(2.0 * math.pi * 1120.0 * t) * np.exp(-t * 58.0) * 0.014
    water = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=12, hp_k=70)
    w_env = np.exp(-((t - 0.52) ** 2) / 0.085)
    mono = chain + water * w_env * 0.017
    return np.column_stack([mono * 0.98, np.roll(mono, 16) * 0.94]).astype(np.float32)


def synth_bricklaying_trowel(seed: int = 3016) -> np.ndarray:
    """Subtle mortar scrape & Victorian red-brick settle tap (~0.42s)."""
    n = int(0.42 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.42, n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    scrape = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=5, hp_k=28) * np.exp(-((t - 0.10) ** 2) / 0.004) * 0.016
    tap_t = np.clip(t - 0.24, 0.0, 0.2)
    tap = np.sin(2.0 * math.pi * 340.0 * tap_t) * np.exp(-tap_t * 62.0) * (t >= 0.24) * 0.020
    mono = scrape + tap
    return np.column_stack([mono * 1.03, np.roll(mono, 18) * 0.94]).astype(np.float32)


def synth_pumping_beam_engine(duration_sec: float = 2.6, seed: int = 3018) -> np.ndarray:
    """Warm, steady Victorian Crossness beam-engine mechanical pulse (~ -32 dBFS)."""
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(seed)
    steam = _bandpass_approx(rng.standard_normal(n).astype(np.float32), lp_k=26, hp_k=160)
    pulse = 0.5 + 0.5 * np.sin(2.0 * math.pi * 1.15 * t)
    env = np.sin(np.clip(t / duration_sec, 0.0, 1.0) * math.pi) ** 0.7
    low_beam = np.sin(2.0 * math.pi * 58.0 * t) * (pulse ** 2) * 0.016
    mono = (steam * pulse * 0.015 + low_beam) * env
    return np.column_stack([mono, np.roll(mono, 22) * 0.96]).astype(np.float32)


def mix_ep003_foley_cues(
    duration_sec: float,
    cues: List[Tuple[float, str, Dict[str, Any]]],
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    """Mix subtle Thames/Westminster room tone bed + timestamped Victorian foley cues."""
    bed = synth_thames_water_bed(duration_sec, seed=3001) + synth_gentle_room_ambience(duration_sec, seed=3002) * 0.35
    n_tot = len(bed)
    log: List[Dict[str, Any]] = []

    for t_sec, kind, params in cues:
        seed = int(params.get("seed", 3100))
        gain = float(params.get("gain", 0.85))
        dur = float(params.get("dur", 1.5))

        if kind == "carriage_pass":
            clip = synth_victorian_carriage_pass(duration_sec=dur, seed=seed)
        elif kind == "window_open":
            clip = synth_casement_window_latch(mode="open", seed=seed)
        elif kind == "window_close":
            clip = synth_casement_window_latch(mode="close", seed=seed)
        elif kind == "cistern_pull":
            clip = synth_restrained_cistern_pull(seed=seed)
        elif kind == "brick_trowel":
            clip = synth_bricklaying_trowel(seed=seed)
        elif kind == "excavation_tap":
            clip = synth_stone_excavation_tap(seed=seed)
        elif kind == "pumping_engine":
            clip = synth_pumping_beam_engine(duration_sec=dur, seed=seed)
        elif kind == "river_water":
            clip = synth_water_pour_or_drip(mode="trickle", duration_sec=dur, seed=seed)
        elif kind == "water_drip":
            clip = synth_water_pour_or_drip(mode="drip", seed=seed)
        elif kind == "cloth_handkerchief":
            clip = synth_cloth_rustle(duration_sec=0.32, seed=seed)
        elif kind == "paper_handle":
            clip = synth_archive_page_slide(duration_sec=0.38, seed=seed)
        elif kind == "ledger_write":
            clip = synth_pencil_and_ledger(mode="write", seed=seed)
        elif kind == "footstep_cobble":
            clip = synth_stone_footstep(seed=seed)
        elif kind == "folder_open":
            clip = synth_archive_folder_open(seed=seed)
        elif kind == "page_slide":
            clip = synth_archive_page_slide(seed=seed)
        elif kind == "folder_close":
            clip = synth_archive_folder_close(seed=seed)
        elif kind == "archive_stamp":
            clip = synth_archive_stamp(seed=seed)
        else:
            continue

        i0 = max(0, int(round(t_sec * SAMPLE_RATE)))
        if i0 >= n_tot:
            continue
        i1 = min(n_tot, i0 + len(clip))
        bed[i0:i1] += clip[: i1 - i0] * gain
        log.append({"time_sec": round(t_sec, 3), "kind": kind, "duration_sec": round((i1 - i0) / float(SAMPLE_RATE), 3)})

    return bed, log
