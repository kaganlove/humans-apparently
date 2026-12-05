#!/usr/bin/env python3
"""Environment diagnostic & smoke test (Python, Blender Cycles/Eevee, GPU, FFmpeg, Git, Disk)."""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, load_env, save_json  # noqa: E402
from src.rendering.runner import discover_blender_binary  # noqa: E402


def cmd_first_line(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=15)
        return out.strip().splitlines()[0] if out.strip() else "ok"
    except Exception as exc:
        return f"ERROR: {exc}"


def run_blender_smoke_test(blender_bin: str) -> dict:
    out_png = PROJECT_ROOT / "logs" / "smoke_test_cycles.png"
    out_png.unlink(missing_ok=True)
    expr = (
        "import bpy, sys; "
        f"sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
        "from src.config_loader import load_yaml; "
        "from src.environments.derinkuyu import build_audition_still_01_chamber, configure_render_engine; "
        "import bmesh, json; "
        "cfg = load_yaml('config/render.yaml')['profiles']['smoke_test']; "
        "build_audition_still_01_chamber(bpy, bmesh); "
        "hw = configure_render_engine(bpy, cfg); "
        f"bpy.context.scene.render.filepath = {str(out_png)!r}; "
        "bpy.ops.render.render(write_still=True); "
        "print('SMOKE_HW_JSON:' + json.dumps(hw))"
    )
    t0 = time.monotonic()
    proc = subprocess.run([blender_bin, "-b", "-noaudio", "--python-expr", expr], capture_output=True, text=True)
    elapsed = round(time.monotonic() - t0, 2)
    hw = {}
    for line in proc.stdout.splitlines():
        if line.startswith("SMOKE_HW_JSON:"):
            hw = json.loads(line.split("SMOKE_HW_JSON:", 1)[1])
    ok = proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 1000
    return {
        "passed": ok,
        "elapsed_sec": elapsed,
        "output_file": str(out_png.relative_to(PROJECT_ROOT)) if out_png.exists() else None,
        "output_bytes": out_png.stat().st_size if out_png.exists() else 0,
        "hardware": hw,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect environment and optionally run a tiny Blender smoke test.")
    parser.add_argument("--smoke-test", action="store_true", help="Render a 160x90 4-sample Cycles smoke frame.")
    args = parser.parse_args()

    load_env()
    usage = shutil.disk_usage(PROJECT_ROOT)
    try:
        blender_bin = discover_blender_binary()
    except FileNotFoundError:
        blender_bin = "blender"
    report = {
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "cpu_count": subprocess.check_output(["nproc"], text=True).strip(),
        "disk_free_gb": round(usage.free / (1024 ** 3), 2),
        "disk_total_gb": round(usage.total / (1024 ** 3), 2),
        "binaries": {
            "blender": cmd_first_line([blender_bin, "--version"]),
            "blender_path": blender_bin,
            "ffmpeg": cmd_first_line(["ffmpeg", "-version"]),
            "ffprobe": cmd_first_line(["ffprobe", "-version"]),
            "git": cmd_first_line(["git", "--version"]),
            "xvfb_run": shutil.which("xvfb-run") or "missing",
        },
        "elevenlabs_key_present": bool(__import__("os").environ.get("ELEVENLABS_API_KEY", "").strip()),
    }
    if args.smoke_test:
        report["blender_smoke_test"] = run_blender_smoke_test(blender_bin)

    save_json(PROJECT_ROOT / "logs" / "doctor_report.json", report)
    health_txt = "OK" if (not args.smoke_test or report["blender_smoke_test"]["passed"]) else "FAIL"
    (PROJECT_ROOT / "review_portal" / "health.txt").write_text(f"{health_txt}\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if health_txt == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
