#!/usr/bin/env python3
"""Assemble animatic or final master/review MP4 videos with quiet room ambience and -16 LUFS audio."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.mastering import generate_subterranean_room_tone, normalize_to_broadcast_wav, probe_audio_duration  # noqa: E402
from src.config_loader import episode_dir, load_yaml  # noqa: E402
from src.editing.assembler import assemble_mp4_from_frames_and_audio  # noqa: E402


def mix_narration_and_ambience(narration_wav: Path, mixed_wav: Path) -> Path:
    dur = probe_audio_duration(narration_wav)
    amb_wav = narration_wav.parent / "subterranean_ambience_temp.wav"
    generate_subterranean_room_tone(amb_wav, duration_sec=dur + 1.0)
    pre_mix = narration_wav.parent / "pre_norm_mix.wav"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(narration_wav),
        "-i", str(amb_wav),
        "-filter_complex", "[0:a]volume=1.0[narr];[1:a]volume=0.22[amb];[narr][amb]amix=inputs=2:duration=first:dropout_transition=2[out]",
        "-map", "[out]",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(pre_mix),
    ]
    subprocess.run(cmd, check=True)
    normalize_to_broadcast_wav(pre_mix, mixed_wav)
    amb_wav.unlink(missing_ok=True)
    pre_mix.unlink(missing_ok=True)
    return mixed_wav


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble rendered frames and mastered audio into MP4 exports.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--mode", required=True, choices=["animatic", "final"])
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    render_cfg = load_yaml("config/render.yaml")["encoding"]
    narr_wav = ep_path / "exports" / "narration.wav"
    if not narr_wav.exists():
        raise SystemExit("narration.wav not found. Complete Stage 2 narration generation first.")

    mixed_wav = ep_path / "audio" / "master_mix_48k.wav"
    mix_narration_and_ambience(narr_wav, mixed_wav)

    frames_dir = ep_path / "renders" / args.mode
    if not frames_dir.exists() or not list(frames_dir.glob("*.png")):
        raise SystemExit(f"No rendered PNG frames found in {frames_dir}.")

    if args.mode == "animatic":
        rev = render_cfg["review"]
        assemble_mp4_from_frames_and_audio(
            frames_dir, mixed_wav, ep_path / "exports" / "episode_review.mp4",
            fps=30, crf=rev["crf"], preset=rev["preset"], audio_bitrate=rev["audio_bitrate"],
        )
    else:
        mst = render_cfg["master"]
        rev = render_cfg["review"]
        assemble_mp4_from_frames_and_audio(
            frames_dir, mixed_wav, ep_path / "exports" / "episode_master.mp4",
            fps=30, crf=mst["crf"], preset=mst["preset"], audio_bitrate=mst["audio_bitrate"],
        )
        assemble_mp4_from_frames_and_audio(
            frames_dir, mixed_wav, ep_path / "exports" / "episode_review.mp4",
            fps=30, crf=rev["crf"], preset=rev["preset"], audio_bitrate=rev["audio_bitrate"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
