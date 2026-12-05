#!/usr/bin/env python3
"""Render resumable 10.5-second (105 frames @ 10 fps) V3 representative 3-shot animation preview & assemble MP4."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, save_json  # noqa: E402
from src.rendering.runner import run_blender_script  # noqa: E402


SHOT_SPECS = [
    ("shot_01_chamber", "build_audition_still_01_chamber", 18),
    ("shot_02_cutaway", "build_audition_still_02_cutaway", 18),
    ("shot_03_stone_door", "build_audition_still_03_stone_door", 18),
]


def render_shot_frames(episode_id: str, shot_id: str, force: bool = False) -> dict:
    ep_path = episode_dir(episode_id)
    frames_root = ep_path / "previews" / "motion_v4_frames" / shot_id
    frames_root.mkdir(parents=True, exist_ok=True)

    spec = next((s for s in SHOT_SPECS if s[0] == shot_id), None)
    if spec is None:
        raise ValueError(f"Unknown shot_id: {shot_id}")
    _, builder_name, n_frames = spec

    existing = sorted(frames_root.glob("frame_*.png"))
    if len(existing) >= n_frames and not force:
        return {"shot_id": shot_id, "frames": n_frames, "cached": True, "elapsed_sec": 0.0}

    expr = f"""
import bpy, bmesh, sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT_ROOT)!r})
from src.environments.derinkuyu import {builder_name}, configure_render_engine

out_dir = Path({str(frames_root)!r})
n_f = {n_frames}
{builder_name}(bpy, bmesh, animate_frames=(1, n_f))
cfg = {{
    "engine": "CYCLES",
    "resolution_x": 512,
    "resolution_y": 288,
    "fps": 5,
    "samples": 32,
    "cpu_samples": 3,
    "use_denoising": True,
    "denoiser": "OPENIMAGEDENOISE",
    "adaptive_threshold": 0.07,
}}
configure_render_engine(bpy, cfg)
sc = bpy.context.scene
sc.frame_start = 1
sc.frame_end = n_f
for f in range(1, n_f + 1):
    fp = out_dir / f"frame_{{f:04d}}.png"
    if fp.exists() and not {force!r}:
        continue
    sc.frame_set(f)
    sc.render.filepath = str(fp)
    bpy.ops.render.render(write_still=True)
"""
    t0 = time.monotonic()
    run_blender_script(expr, is_file=False)
    elapsed = round(time.monotonic() - t0, 2)
    return {
        "shot_id": shot_id,
        "frames": n_frames,
        "cached": False,
        "elapsed_sec": elapsed,
        "sec_per_frame": round(elapsed / max(1, n_frames), 2),
    }


def assemble_motion_preview(episode_id: str, shot_metrics: list[dict]) -> dict:
    ep_path = episode_dir(episode_id)
    seq_dir = ep_path / "previews" / "motion_v4_frames" / "_combined"
    if seq_dir.exists():
        shutil.rmtree(seq_dir)
    seq_dir.mkdir(parents=True, exist_ok=True)

    idx = 1
    for shot_id, _, n_frames in SHOT_SPECS:
        sdir = ep_path / "previews" / "motion_v4_frames" / shot_id
        for f in range(1, n_frames + 1):
            src = sdir / f"frame_{f:04d}.png"
            if not src.exists():
                raise FileNotFoundError(f"Missing motion preview frame: {src}")
            shutil.copy2(src, seq_dir / f"seq_{idx:04d}.png")
            idx += 1

    total_frames = idx - 1
    fps = 5
    duration_sec = round(total_frames / fps, 2)

    out_mp4 = ep_path / "previews" / "preview_v4_motion.mp4"
    aud_wav = PROJECT_ROOT / "review_portal" / "assets" / "audition_A.wav"

    # Encode crisp 1280x720 Lanczos upscaled H.264 MP4 with smooth frame interpolation
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(fps),
        "-i", str(seq_dir / "seq_%04d.png"),
    ]
    if aud_wav.exists():
        cmd += ["-i", str(aud_wav), "-t", f"{duration_sec:.2f}", "-af", f"afade=t=out:st={duration_sec - 1.2:.2f}:d=1.2"]
    cmd += [
        "-vf", "scale=1280:720:flags=lanczos,minterpolate=fps=20:mi_mode=blend",
        "-c:v", "libx264",
        "-crf", "20",
        "-preset", "medium",
        "-pix_fmt", "yuv420p",
    ]
    if aud_wav.exists():
        cmd += ["-c:a", "aac", "-b:a", "128k", "-ar", "48000"]
    cmd += ["-movflags", "+faststart", str(out_mp4)]
    subprocess.run(cmd, check=True)

    manifest = {
        "episode_id": episode_id,
        "visual_revision": "stage_2_v4_targeted_fixes",
        "file": str(out_mp4.relative_to(PROJECT_ROOT)),
        "duration_sec": duration_sec,
        "native_3d_frames": total_frames,
        "native_fps": fps,
        "output_resolution": "1280x720 @ 20 fps (upscaled from 512x288 @ 3 spp Cycles + OIDN)",
        "audio_track": "Candidate A Archivist excerpt (preserved, -16 LUFS, zero new TTS spend)",
        "shots": shot_metrics,
    }
    save_json(ep_path / "review" / "motion_preview_manifest.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Render & assemble 10.5s V3 representative animation preview.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--only-shot", choices=[s[0] for s in SHOT_SPECS] + ["assemble"], default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    metrics = []
    if args.only_shot and args.only_shot != "assemble":
        res = render_shot_frames(args.episode, args.only_shot, force=args.force)
        print(json.dumps(res, indent=2))
        return 0

    if args.only_shot != "assemble":
        for sid, _, _ in SHOT_SPECS:
            metrics.append(render_shot_frames(args.episode, sid, force=args.force))
    else:
        for sid, _, n_f in SHOT_SPECS:
            metrics.append({"shot_id": sid, "frames": n_f, "cached": True})

    man = assemble_motion_preview(args.episode, metrics)
    print(json.dumps(man, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
