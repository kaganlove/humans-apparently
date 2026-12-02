"""Audio conversion, loudness measurement, two-pass -16 LUFS normalization, and quiet room tone."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List

import numpy as np


def probe_audio_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def convert_to_working_wav(src_path: Path, dst_wav: Path, sample_rate: int = 48000) -> Path:
    """Convert raw TTS output into consistent 48 kHz 16-bit stereo PCM WAV for frame-accurate editing."""
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_path),
        "-ar", str(sample_rate),
        "-ac", "2",
        "-c:a", "pcm_s16le",
        str(dst_wav),
    ]
    subprocess.run(cmd, check=True)
    return dst_wav


def measure_loudness(audio_path: Path) -> Dict[str, float]:
    """Measure integrated LUFS, true peak dBTP, and LRA using FFmpeg loudnorm filter."""
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats",
        "-i", str(audio_path),
        "-af", "loudnorm=I=-16:TP=-1.0:LRA=7:print_format=json",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    match = re.search(r"\{\s*\"input_i\".*?\}", proc.stderr, re.S)
    if not match:
        raise RuntimeError(f"Unable to parse loudnorm JSON output for {audio_path}")
    data = json.loads(match.group(0))
    return {
        "input_i_lufs": float(data["input_i"]),
        "input_tp_dbtp": float(data["input_tp"]),
        "input_lra": float(data["input_lra"]),
        "input_thresh": float(data["input_thresh"]),
        "target_offset": float(data["target_offset"]),
    }


def normalize_to_broadcast_wav(
    src_path: Path,
    dst_path: Path,
    target_i: float = -16.0,
    target_tp: float = -1.2,
    target_lra: float = 7.0,
    sample_rate: int = 48000,
) -> Dict[str, Any]:
    """Two-pass EBU R128 loudness normalization ensuring bedtime/driving listening comfort."""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    pass1 = measure_loudness(src_path)
    if not np.isfinite(pass1["input_i_lufs"]) or pass1["input_i_lufs"] < -70.0:
        convert_to_working_wav(src_path, dst_path, sample_rate=sample_rate)
        return {"normalized": False, "reason": "near_silent_input", "metrics": pass1}

    af = (
        f"highpass=f=65,lowpass=f=15500,"
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
        f"measured_I={pass1['input_i_lufs']}:"
        f"measured_TP={pass1['input_tp_dbtp']}:"
        f"measured_LRA={pass1['input_lra']}:"
        f"measured_thresh={pass1['input_thresh']}:"
        f"offset={pass1['target_offset']}:linear=true"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_path),
        "-af", af,
        "-ar", str(sample_rate),
        "-ac", "2",
        "-c:a", "pcm_s16le",
        str(dst_path),
    ]
    subprocess.run(cmd, check=True)
    pass2 = measure_loudness(dst_path)
    return {"normalized": True, "pre": pass1, "post": pass2, "duration_sec": probe_audio_duration(dst_path)}


def generate_subterranean_room_tone(
    dst_wav: Path,
    duration_sec: float,
    sample_rate: int = 48000,
    seed: int = 42,
) -> Path:
    """Synthesize a calm, subtle, first-party subterranean air & stone room ambience (-42 dBFS)."""
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    n_samples = max(int(duration_sec * sample_rate), sample_rate)
    rng = np.random.default_rng(seed)
    white_l = rng.standard_normal(n_samples).astype(np.float32)
    white_r = rng.standard_normal(n_samples).astype(np.float32)

    # Gentle leaky integrator -> warm low-mid air movement without heavy sub-bass rumble
    def shape_air(x: np.ndarray) -> np.ndarray:
        out = np.zeros_like(x)
        state = 0.0
        alpha = 0.025
        for i in range(len(x)):
            state = (1.0 - alpha) * state + alpha * x[i]
            out[i] = state
        # Remove sub-bass drift via moving average subtraction (~90 Hz high-pass feel)
        win = 512
        kernel = np.ones(win, dtype=np.float32) / win
        drift = np.convolve(out, kernel, mode="same")
        band = out - drift
        peak = np.max(np.abs(band)) + 1e-8
        return (band / peak) * 0.008  # ~ -42 dBFS quiet ambient bed

    # Vectorized fast filter for longer durations
    t = np.linspace(0.0, duration_sec, n_samples, dtype=np.float32)
    breath_env = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.07 * t)
    kernel_lp = np.exp(-np.linspace(0, 5.0, 240, dtype=np.float32))
    kernel_lp /= np.sum(kernel_lp)
    kernel_hp = np.ones(480, dtype=np.float32) / 480.0

    def fast_air(w: np.ndarray) -> np.ndarray:
        lp = np.convolve(w, kernel_lp, mode="same")
        bp = lp - np.convolve(lp, kernel_hp, mode="same")
        bp = bp / (np.max(np.abs(bp)) + 1e-8)
        return bp * 0.0075 * breath_env

    left = fast_air(white_l)
    right = fast_air(white_r)
    fade_len = min(sample_rate * 2, n_samples // 6)
    if fade_len > 0:
        fade = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        left[:fade_len] *= fade
        right[:fade_len] *= fade
        left[-fade_len:] *= fade[::-1]
        right[-fade_len:] *= fade[::-1]

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(dst_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return dst_wav


def concat_segments_with_pauses(
    segment_wavs: List[Path],
    dst_master_wav: Path,
    inter_segment_pause_sec: float = 0.65,
    sample_rate: int = 48000,
) -> Dict[str, Any]:
    """Assemble per-segment WAV files with natural room-tone pauses and normalize to -16 LUFS."""
    dst_master_wav.parent.mkdir(parents=True, exist_ok=True)
    pause_samples = int(inter_segment_pause_sec * sample_rate)
    pause_bytes = np.zeros((pause_samples, 2), dtype=np.int16).tobytes()

    raw_concat = dst_master_wav.with_name(dst_master_wav.stem + "_pre_norm.wav")
    offsets = []
    cursor = 0.0
    with wave.open(str(raw_concat), "wb") as out_wf:
        out_wf.setnchannels(2)
        out_wf.setsampwidth(2)
        out_wf.setframerate(sample_rate)
        for idx, seg_path in enumerate(segment_wavs):
            with wave.open(str(seg_path), "rb") as in_wf:
                frames = in_wf.readframes(in_wf.getnframes())
                dur = in_wf.getnframes() / float(sample_rate)
            offsets.append({"index": idx, "start_sec": round(cursor, 3), "duration_sec": round(dur, 3), "end_sec": round(cursor + dur, 3)})
            out_wf.writeframes(frames)
            cursor += dur
            if idx < len(segment_wavs) - 1:
                out_wf.writeframes(pause_bytes)
                cursor += inter_segment_pause_sec

    norm_info = normalize_to_broadcast_wav(raw_concat, dst_master_wav, sample_rate=sample_rate)
    raw_concat.unlink(missing_ok=True)
    return {"segments_timing": offsets, "total_duration_sec": round(cursor, 3), "loudness": norm_info}
