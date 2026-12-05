#!/usr/bin/env python3
"""Detect GPU/OptiX/CUDA hardware, benchmark the representative Derinkuyu scene, and project full-episode render duration."""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402


def discover_blender_binary() -> str:
    """Reuse existing local Blender installations across Linux, Windows, and macOS without reinstalling."""
    explicit = os.environ.get("BLENDER_BIN", "").strip()
    if explicit and Path(explicit).exists():
        return explicit
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    candidates = [
        "/snap/bin/blender",
        *sorted(glob.glob("/opt/blender*/blender"), reverse=True),
        *sorted(glob.glob(str(Path.home() / "blender*/blender")), reverse=True),
        *sorted(glob.glob("C:/Program Files/Blender Foundation/Blender*/blender.exe"), reverse=True),
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    raise FileNotFoundError("No Blender binary found on PATH or standard install locations. Set BLENDER_BIN=/path/to/blender.")


def probe_nvidia_smi() -> List[Dict[str, str]]:
    smi = shutil.which("nvidia-smi")
    if not smi:
        return []
    try:
        out = subprocess.check_output(
            [smi, "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=8,
        )
        gpus = []
        for line in out.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 3:
                gpus.append({"name": parts[0], "driver_version": parts[1], "vram_mb": parts[2]})
        return gpus
    except Exception:
        return []


def probe_blender_compute_devices(blender_bin: str) -> Dict[str, Any]:
    expr = "\n".join([
        "import bpy, json",
        "s = bpy.context.scene",
        "s.render.engine = 'CYCLES'",
        "prefs = bpy.context.preferences.addons['cycles'].preferences",
        "backends = {}",
        "for b in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):",
        "    try:",
        "        prefs.compute_device_type = b",
        "        prefs.get_devices_for_type(b)",
        "        devs = [d.name for d in prefs.devices if d.type == b]",
        "        if devs:",
        "            backends[b] = devs",
        "    except Exception:",
        "        pass",
        "denoisers = [i.identifier for i in s.cycles.bl_rna.properties['denoiser'].enum_items]",
        "print('PROBE_JSON:' + json.dumps({'blender_version': bpy.app.version_string, 'backends': backends, 'denoisers': denoisers}))",
    ])
    proc = subprocess.run([blender_bin, "-b", "-noaudio", "--python-expr", expr], capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith("PROBE_JSON:"):
            return json.loads(line.split("PROBE_JSON:", 1)[1])
    return {"blender_version": "unknown", "backends": {}, "denoisers": []}


def run_single_frame_benchmark(
    blender_bin: str,
    backend: str,
    samples: int,
    res_x: int = 1920,
    res_y: int = 1080,
    engine: str = "CYCLES",
) -> Dict[str, Any]:
    out_png = PROJECT_ROOT / "logs" / f"bench_{engine.lower()}_{backend.lower()}.png"
    out_png.unlink(missing_ok=True)
    use_xvfb = engine == "BLENDER_EEVEE" and platform.system() == "Linux" and not os.environ.get("DISPLAY") and shutil.which("xvfb-run")

    expr = "\n".join([
        "import bpy, bmesh, sys, time, json",
        f"sys.path.insert(0, {str(PROJECT_ROOT)!r})",
        "from src.environments.derinkuyu import build_audition_still_01_chamber",
        "build_audition_still_01_chamber(bpy, bmesh)",
        "s = bpy.context.scene",
        f"s.render.engine = {engine!r}",
        f"s.render.resolution_x = {res_x}",
        f"s.render.resolution_y = {res_y}",
        "s.render.resolution_percentage = 100",
        "if s.render.engine == 'CYCLES':",
        f"    s.cycles.samples = {samples}",
        "    s.cycles.use_adaptive_sampling = True",
        "    s.cycles.adaptive_threshold = 0.025",
        "    s.cycles.max_bounces = 4",
        "    s.cycles.diffuse_bounces = 2",
        "    s.cycles.glossy_bounces = 2",
        f"    backend = {backend!r}",
        "    if backend != 'CPU':",
        "        prefs = bpy.context.preferences.addons['cycles'].preferences",
        "        prefs.compute_device_type = backend",
        "        prefs.get_devices_for_type(backend)",
        "        for d in prefs.devices:",
        "            d.use = (d.type in (backend, 'CPU'))",
        "        s.cycles.device = 'GPU'",
        "    else:",
        "        s.cycles.device = 'CPU'",
        "    dens = [i.identifier for i in s.cycles.bl_rna.properties['denoiser'].enum_items]",
        "    if 'OPTIX' in dens and backend == 'OPTIX':",
        "        s.cycles.use_denoising = True",
        "        s.cycles.denoiser = 'OPTIX'",
        "    elif 'OPENIMAGEDENOISE' in dens:",
        "        s.cycles.use_denoising = True",
        "        s.cycles.denoiser = 'OPENIMAGEDENOISE'",
        "else:",
        f"    s.eevee.taa_render_samples = {samples}",
        "    s.eevee.use_gtao = True",
        "    s.eevee.use_bloom = False",
        f"s.render.filepath = {str(out_png)!r}",
        "t0 = time.perf_counter()",
        "bpy.ops.render.render(write_still=True)",
        "dt = round(time.perf_counter() - t0, 3)",
        "print('BENCH_RESULT:' + json.dumps({'render_only_sec': dt}))",
    ])
    cmd = (["xvfb-run", "-a"] if use_xvfb else []) + [blender_bin, "-b", "-noaudio", "--python-expr", expr]
    t_wall = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    wall_sec = round(time.perf_counter() - t_wall, 3)
    render_sec = wall_sec
    for line in proc.stdout.splitlines():
        if line.startswith("BENCH_RESULT:"):
            render_sec = json.loads(line.split("BENCH_RESULT:", 1)[1])["render_only_sec"]
    return {
        "passed": proc.returncode == 0 and out_png.exists(),
        "engine": engine,
        "backend": backend,
        "resolution": f"{res_x}x{res_y}",
        "samples": samples,
        "render_frame_sec": render_sec,
        "process_wall_sec": wall_sec,
    }


def project_episode_durations(frame_sec: float, shot_list: Dict[str, Any], estimated_runtime_sec: float = 315.0) -> Dict[str, Any]:
    fps = int(shot_list.get("fps", 30))
    total_frames = int(round(estimated_runtime_sec * fps))
    shots = shot_list.get("shots", [])
    total_prov = sum(float(s["duration_sec"]) for s in shots) or 1.0
    static_prov = sum(float(s["duration_sec"]) for s in shots if s.get("camera") in ("static_explanatory", "sectional_static"))
    static_ratio = static_prov / total_prov
    # Static explanatory/card shots need only 1 path-traced master frame + fast 2D compositor hold/pan
    active_3d_frames = int(round(total_frames * (1.0 - static_ratio))) + sum(
        1 for s in shots if s.get("camera") in ("static_explanatory", "sectional_static")
    )
    naive_hours = round((total_frames * frame_sec) / 3600.0, 2)
    smart_hours = round((active_3d_frames * frame_sec) / 3600.0, 2)
    smart_minutes = round((active_3d_frames * frame_sec) / 60.0, 1)
    return {
        "assumed_episode_runtime_sec": estimated_runtime_sec,
        "fps": fps,
        "total_episode_frames": total_frames,
        "smart_3d_rendered_frames": active_3d_frames,
        "static_hold_reused_frames": total_frames - active_3d_frames,
        "naive_all_frames_hours": naive_hours,
        "smart_cached_3d_hours": smart_hours,
        "smart_cached_3d_minutes": smart_minutes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark local NVIDIA OptiX/CUDA or CPU rendering on Derinkuyu Still 01.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--force-cpu-rerender", action="store_true", help="Force re-rendering 1080p CPU frame even if Stage 1 measurement exists.")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    shot_list = load_json(ep_path / "shot_list.json")
    blender_bin = discover_blender_binary()
    nvidia_gpus = probe_nvidia_smi()
    probe = probe_blender_compute_devices(blender_bin)
    backends = probe.get("backends", {})

    host_tag = "local_gpu_desktop" if backends else "cloud_vm_cpu_fallback"
    measurements: List[Dict[str, Any]] = []

    if "OPTIX" in backends:
        measurements.append(run_single_frame_benchmark(blender_bin, "OPTIX", samples=64, res_x=1920, res_y=1080, engine="CYCLES"))
    if "CUDA" in backends:
        measurements.append(run_single_frame_benchmark(blender_bin, "CUDA", samples=64, res_x=1920, res_y=1080, engine="CYCLES"))
    if not backends:
        # Reuse existing Stage 1 measured 1920x1080 Cycles CPU timing unless forced, conserving VM CPU!
        stills_man = ep_path / "review" / "stills_manifest.json"
        reused = False
        if stills_man.exists() and not args.force_cpu_rerender:
            sm = load_json(stills_man)
            s1 = next((s for s in sm.get("stills", []) if s["id"] == "still_01" and s.get("elapsed_sec", 0) > 0), None)
            # Also check production_metrics.json events for measured still_01
            if not s1 and (ep_path / "review" / "production_metrics.json").exists():
                pm = load_json(ep_path / "review" / "production_metrics.json")
                for ev in reversed(pm.get("events", [])):
                    cand = next((x for x in ev.get("stills", []) if x["id"] == "still_01" and x.get("elapsed_sec", 0) > 0), None)
                    if cand:
                        s1 = cand
                        break
            if s1:
                measurements.append(
                    {
                        "passed": True,
                        "engine": "CYCLES",
                        "backend": "CPU",
                        "resolution": "1920x1080",
                        "samples": 9,
                        "render_frame_sec": float(s1["elapsed_sec"]),
                        "note": "Reused measured Stage 1 Still 01 timing (zero redundant regeneration).",
                    }
                )
                reused = True
        if not reused:
            measurements.append(run_single_frame_benchmark(blender_bin, "CPU", samples=9, res_x=1920, res_y=1080, engine="CYCLES"))

    # Always benchmark lightweight 960x540 Eevee animatic frame (~2-4s)
    measurements.append(run_single_frame_benchmark(blender_bin, "GPU" if backends else "CPU", samples=16, res_x=960, res_y=540, engine="BLENDER_EEVEE"))

    for m in measurements:
        if m["passed"]:
            m["full_episode_projection"] = project_episode_durations(m["render_frame_sec"], shot_list)

    report_path = ep_path / "review" / "gpu_benchmark_report.json"
    existing = load_json(report_path) if report_path.exists() else {"episode_id": args.episode, "environments": {}}
    env_key = f"{host_tag}_{platform.node()}"
    existing["environments"][env_key] = {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "role": host_tag,
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu_threads": os.cpu_count(),
        "blender_binary": blender_bin,
        "blender_version": probe.get("blender_version"),
        "nvidia_smi_gpus": nvidia_gpus,
        "cycles_gpu_backends": backends,
        "available_denoisers": probe.get("denoisers", []),
        "benchmarks": measurements,
    }
    save_json(report_path, existing)
    save_json(PROJECT_ROOT / "review_portal" / "gpu-benchmark.json", existing)
    print(json.dumps(existing["environments"][env_key], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
