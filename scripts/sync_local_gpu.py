#!/usr/bin/env python3
"""Zero-bloat local NVIDIA GPU desktop runner reusing existing Blender/FFmpeg infrastructure."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ensure_lightweight_venv() -> Path:
    """Create minimal .venv for PyYAML/Pillow if needed without touching system Blender or sibling repos."""
    venv_dir = ROOT / ".venv"
    py = venv_dir / ("Scripts/python.exe" if sys.platform.startswith("win") else "bin/python")
    if not py.exists():
        print("[local_gpu] Creating isolated lightweight .venv (PyYAML, Pillow, numpy, python-dotenv)...")
        subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
        subprocess.run([str(py), "-m", "pip", "install", "-q", "PyYAML", "Pillow", "numpy", "python-dotenv"], check=True)
    return py


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute GPU benchmark or resumable Blender rendering on local NVIDIA desktop.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--action", default="benchmark", choices=["benchmark", "audition-stills", "animatic", "final"])
    parser.add_argument("--push", action="store_true", help="Commit & push updated benchmark/portal telemetry back to origin.")
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        print("WARNING: ffmpeg not found on PATH; spatial denoise or MP4 assembly requires ffmpeg.", file=sys.stderr)

    py = ensure_lightweight_venv()
    if args.action == "benchmark":
        subprocess.run([str(py), str(ROOT / "scripts" / "benchmark_gpu.py"), "--episode", args.episode], cwd=str(ROOT), check=True)
        subprocess.run([str(py), str(ROOT / "scripts" / "build_review.py"), "--episode", args.episode], cwd=str(ROOT), check=True)
    else:
        subprocess.run([str(py), str(ROOT / "scripts" / "render_scene.py"), "--episode", args.episode, "--mode", args.action], cwd=str(ROOT), check=True)
        subprocess.run([str(py), str(ROOT / "scripts" / "build_review.py"), "--episode", args.episode], cwd=str(ROOT), check=True)

    if args.push:
        subprocess.run(["git", "add", f"episodes/{args.episode}/review/", "review_portal/"], cwd=str(ROOT), check=True)
        subprocess.run(["git", "commit", "-m", f"Record local NVIDIA GPU {args.action} telemetry for {args.episode}"], cwd=str(ROOT), check=False)
        subprocess.run(["git", "push"], cwd=str(ROOT), check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
