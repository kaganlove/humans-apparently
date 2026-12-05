#!/usr/bin/env python3
"""Benchmark all 3 representative Derinkuyu scene types across OptiX/CUDA/CPU and report average & worst-case projections."""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402

REPRESENTATIVE_SCENES = [
    ("scene_01_chamber", "build_audition_still_01_chamber", "still_01"),
    ("scene_02_cutaway", "build_audition_still_02_cutaway", "still_02"),
    ("scene_03_stone_door", "build_audition_still_03_stone_door", "still_03"),
]


def discover_blender_binary() -> str:
    """Discover existing Blender 3.6–4.4+ installation across Windows, Linux, and macOS."""
    explicit = os.environ.get("BLENDER_BIN", "").strip().strip('"')
    if explicit and Path(explicit).exists():
        return str(Path(explicit))
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    candidates = [
        *sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"), reverse=True),
        *sorted(glob.glob(os.path.expandvars("%LOCALAPPDATA%/Programs/Blender Foundation/Blender */blender.exe")), reverse=True),
        "/snap/bin/blender",
        *sorted(glob.glob("/opt/blender*/blender"), reverse=True),
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for c in candidates:
        if Path(c).exists():
            return str(Path(c))
    raise FileNotFoundError(
        "No Blender binary found on PATH or standard Windows/Linux paths. "
        "Set $env:BLENDER_BIN = 'C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe'"
    )


def probe_nvidia_smi() -> List[Dict[str, str]]:
    smi = shutil.which("nvidia-smi")
    if not smi and platform.system() == "Windows":
        win_smi = Path("C:/Windows/System32/nvidia-smi.exe")
        if win_smi.exists():
            smi = str(win_smi)
    if not smi:
        return []
    try:
        out = subprocess.check_output(
            [smi, "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=10,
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
        "import bpy, json, sys",
        "s = bpy.context.scene",
        "engines = [i.identifier for i in s.render.bl_rna.properties['engine'].enum_items]",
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
        "print('PROBE_JSON:' + json.dumps({'blender_version': bpy.app.version_string, 'python_version': sys.version.split()[0], 'engines': engines, 'backends': backends, 'denoisers': denoisers}))",
    ])
    proc = subprocess.run([blender_bin, "-b", "-noaudio", "--python-expr", expr], capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith("PROBE_JSON:"):
            return json.loads(line.split("PROBE_JSON:", 1)[1])
    return {"blender_version": "unknown", "engines": [], "backends": {}, "denoisers": []}


def benchmark_scene(
    blender_bin: str,
    scene_id: str,
    builder_fn: str,
    backend: str,
    samples: int,
    res_x: int = 1920,
    res_y: int = 1080,
    engine: str = "CYCLES",
) -> Dict[str, Any]:
    out_png = PROJECT_ROOT / "logs" / f"bench_{scene_id}_{engine.lower()}_{backend.lower()}.png"
    out_png.unlink(missing_ok=True)
    use_xvfb = (
        "EEVEE" in engine
        and platform.system() == "Linux"
        and not os.environ.get("DISPLAY")
        and bool(shutil.which("xvfb-run"))
    )

    expr = "\n".join([
        "import bpy, bmesh, sys, time, json",
        f"sys.path.insert(0, {str(PROJECT_ROOT)!r})",
        f"from src.environments.derinkuyu import {builder_fn}",
        f"{builder_fn}(bpy, bmesh)",
        "s = bpy.context.scene",
        "avail_engines = [i.identifier for i in s.render.bl_rna.properties['engine'].enum_items]",
        f"req_engine = {engine!r}",
        "if req_engine == 'BLENDER_EEVEE' and 'BLENDER_EEVEE' not in avail_engines and 'BLENDER_EEVEE_NEXT' in avail_engines:",
        "    req_engine = 'BLENDER_EEVEE_NEXT'",
        "s.render.engine = req_engine",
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
        "            d.use = (d.type == backend)",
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
        "    if hasattr(s.eevee, 'taa_render_samples'):",
        f"        s.eevee.taa_render_samples = {samples}",
        "    if hasattr(s.eevee, 'use_bloom'):",
        "        s.eevee.use_bloom = False",
        f"s.render.filepath = {str(out_png)!r}",
        "t0 = time.perf_counter()",
        "bpy.ops.render.render(write_still=True)",
        "dt = round(time.perf_counter() - t0, 3)",
        "print('BENCH_RESULT:' + json.dumps({'render_only_sec': dt, 'engine_used': s.render.engine}))",
    ])
    cmd = (["xvfb-run", "-a"] if use_xvfb else []) + [blender_bin, "-b", "-noaudio", "--python-expr", expr]
    t_wall = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    wall_sec = round(time.perf_counter() - t_wall, 3)
    render_sec = wall_sec
    engine_used = engine
    for line in proc.stdout.splitlines():
        if line.startswith("BENCH_RESULT:"):
            payload = json.loads(line.split("BENCH_RESULT:", 1)[1])
            render_sec = payload["render_only_sec"]
            engine_used = payload["engine_used"]
    return {
        "scene_id": scene_id,
        "passed": proc.returncode == 0 and out_png.exists(),
        "engine": engine_used,
        "backend": backend,
        "resolution": f"{res_x}x{res_y}",
        "samples": samples,
        "render_frame_sec": render_sec,
        "process_wall_sec": wall_sec,
    }


def project_episode_durations(
    avg_frame_sec: float,
    worst_frame_sec: float,
    shot_list: Dict[str, Any],
    estimated_runtime_sec: float = 320.0,
) -> Dict[str, Any]:
    fps = int(shot_list.get("fps", 30))
    total_frames = int(round(estimated_runtime_sec * fps))
    shots = shot_list.get("shots", [])
    total_prov = sum(float(s["duration_sec"]) for s in shots) or 1.0
    static_prov = sum(float(s["duration_sec"]) for s in shots if s.get("camera") in ("static_explanatory", "sectional_static"))
    static_ratio = static_prov / total_prov
    active_3d_frames = int(round(total_frames * (1.0 - static_ratio))) + sum(
        1 for s in shots if s.get("camera") in ("static_explanatory", "sectional_static")
    )
    # Comparable 12-minute (720s @ 30fps = 21,600 frames) documentary projection using identical static/active shot ratio
    twelve_min_total_frames = 720 * fps
    twelve_min_active_3d_frames = int(round(twelve_min_total_frames * (1.0 - static_ratio))) + 18

    return {
        "assumed_episode_runtime_sec": estimated_runtime_sec,
        "fps": fps,
        "total_episode_frames": total_frames,
        "smart_3d_rendered_frames": active_3d_frames,
        "static_hold_reused_frames": total_frames - active_3d_frames,
        "average_frame_sec": round(avg_frame_sec, 3),
        "worst_case_frame_sec": round(worst_frame_sec, 3),
        "projected_hours_average_smart_3d": round((active_3d_frames * avg_frame_sec) / 3600.0, 2),
        "projected_minutes_average_smart_3d": round((active_3d_frames * avg_frame_sec) / 60.0, 1),
        "projected_hours_worst_case_smart_3d": round((active_3d_frames * worst_frame_sec) / 3600.0, 2),
        "projected_hours_average_all_frames": round((total_frames * avg_frame_sec) / 3600.0, 2),
        "projected_hours_worst_case_all_frames": round((total_frames * worst_frame_sec) / 3600.0, 2),
        "comparable_12min_documentary": {
            "runtime_sec": 720,
            "total_frames": twelve_min_total_frames,
            "smart_3d_rendered_frames": twelve_min_active_3d_frames,
            "projected_hours_average_smart_3d": round((twelve_min_active_3d_frames * avg_frame_sec) / 3600.0, 2),
            "projected_minutes_average_smart_3d": round((twelve_min_active_3d_frames * avg_frame_sec) / 60.0, 1),
            "projected_hours_worst_case_smart_3d": round((twelve_min_active_3d_frames * worst_frame_sec) / 3600.0, 2),
        },
    }


def load_cached_stage1_cpu_times(ep_path: Path) -> Dict[str, float]:
    """Pull already-measured Stage 1 1080p CPU render times for all 3 scenes to avoid redundant cloud CPU burns."""
    times: Dict[str, float] = {}
    pm_path = ep_path / "review" / "production_metrics.json"
    if pm_path.exists():
        pm = load_json(pm_path)
        for ev in pm.get("events", []):
            for st in ev.get("stills", []):
                if not st.get("cached") and st.get("elapsed_sec", 0) > 0:
                    times[st["id"]] = float(st["elapsed_sec"])
    return times


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark all 3 Derinkuyu representative scene types and project Episode 001 render times.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--force-cpu-rerender", action="store_true")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    shot_list = load_json(ep_path / "shot_list.json")
    blender_bin = discover_blender_binary()
    nvidia_gpus = probe_nvidia_smi()
    probe = probe_blender_compute_devices(blender_bin)
    backends = probe.get("backends", {})

    preferred_backend = "OPTIX" if "OPTIX" in backends else ("CUDA" if "CUDA" in backends else "CPU")
    host_tag = "local_nvidia_gpu_desktop" if preferred_backend in ("OPTIX", "CUDA") else "cloud_vm_cpu_fallback"

    scene_results: List[Dict[str, Any]] = []
    if preferred_backend in ("OPTIX", "CUDA"):
        for scene_id, builder_fn, _ in REPRESENTATIVE_SCENES:
            scene_results.append(
                benchmark_scene(blender_bin, scene_id, builder_fn, preferred_backend, samples=64, res_x=1920, res_y=1080, engine="CYCLES")
            )
    else:
        cached_cpu = {} if args.force_cpu_rerender else load_cached_stage1_cpu_times(ep_path)
        for scene_id, builder_fn, still_key in REPRESENTATIVE_SCENES:
            if still_key in cached_cpu:
                scene_results.append({
                    "scene_id": scene_id,
                    "passed": True,
                    "engine": "CYCLES",
                    "backend": "CPU",
                    "resolution": "1920x1080",
                    "samples": 9,
                    "render_frame_sec": cached_cpu[still_key],
                    "note": f"Measured during Stage 1 ({still_key}); preserved without redundant CPU regeneration.",
                })
            else:
                scene_results.append(
                    benchmark_scene(blender_bin, scene_id, builder_fn, "CPU", samples=9, res_x=1920, res_y=1080, engine="CYCLES")
                )

    valid_times = [r["render_frame_sec"] for r in scene_results if r.get("passed")]
    avg_sec = statistics.mean(valid_times) if valid_times else 0.0
    worst_sec = max(valid_times) if valid_times else 0.0
    worst_scene = max(scene_results, key=lambda x: x.get("render_frame_sec", 0.0))["scene_id"] if scene_results else "none"
    summary_proj = project_episode_durations(avg_sec, worst_sec, shot_list)
    summary_proj["worst_case_scene_id"] = worst_scene

    report_path = ep_path / "review" / "gpu_benchmark_report.json"
    existing = load_json(report_path) if report_path.exists() else {"episode_id": args.episode, "environments": {}}
    env_key = f"{host_tag}_{socket.gethostname()}"
    # Clean older duplicate cloud fallback key if present
    existing["environments"] = {
        k: v for k, v in existing.get("environments", {}).items()
        if not (host_tag == "cloud_vm_cpu_fallback" and k.startswith("cloud_vm_cpu_fallback"))
    }
    existing["environments"][env_key] = {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "role": host_tag,
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu_threads": os.cpu_count(),
        "blender_binary": blender_bin,
        "blender_version": probe.get("blender_version"),
        "blender_python_version": probe.get("python_version"),
        "nvidia_smi_gpus": nvidia_gpus,
        "cycles_gpu_backends": backends,
        "preferred_backend_tested": preferred_backend,
        "available_denoisers": probe.get("denoisers", []),
        "scene_benchmarks": scene_results,
        "episode_projection": summary_proj,
    }
    save_json(report_path, existing)
    save_json(PROJECT_ROOT / "review_portal" / "gpu-benchmark.json", existing)
    print(json.dumps(existing["environments"][env_key], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
