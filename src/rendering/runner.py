"""Independent Blender background execution runner with progress logging and frame-skip resume."""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from src.config_loader import PROJECT_ROOT, save_json


def discover_blender_binary() -> str:
    """Discover Blender 3.6–4.4+ installation across Linux, Windows, and macOS."""
    explicit = os.environ.get("BLENDER_BIN", "").strip().strip('"')
    if explicit and Path(explicit).exists():
        return str(Path(explicit))
    # Prefer official Blender Foundation Linux bundle (includes Intel OpenImageDenoise) over stripped distro builds
    home = str(Path.home())
    candidates = [
        *sorted(glob.glob(f"{home}/.local/blender*/blender"), reverse=True),
        *sorted(glob.glob("/opt/blender*/blender"), reverse=True),
        *sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"), reverse=True),
        *sorted(glob.glob(os.path.expandvars("%LOCALAPPDATA%/Programs/Blender Foundation/Blender */blender.exe")), reverse=True),
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/snap/bin/blender",
    ]
    for c in candidates:
        if Path(c).exists():
            return str(Path(c))
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    raise FileNotFoundError(
        "No Blender binary found on PATH or ~/.local/blender*. "
        "Set BLENDER_BIN to a valid Blender 4.x executable."
    )


def run_blender_script(
    python_expr_or_file: str,
    extra_args: List[str] | None = None,
    use_xvfb: bool = False,
    is_file: bool = True,
) -> Dict[str, Any]:
    blender_bin = discover_blender_binary()
    cmd: List[str] = []
    if use_xvfb and shutil.which("xvfb-run"):
        cmd.extend(["xvfb-run", "-a"])
    cmd.extend([blender_bin, "-b", "-noaudio"])
    if is_file:
        cmd.extend(["--python", python_expr_or_file])
    else:
        cmd.extend(["--python-expr", python_expr_or_file])
    if extra_args:
        cmd.append("--")
        cmd.extend(extra_args)

    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
    elapsed = round(time.monotonic() - t0, 2)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Blender exited with code {proc.returncode} after {elapsed}s:\n"
            f"STDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1500:]}"
        )
    return {"elapsed_sec": elapsed, "stdout_tail": proc.stdout[-800:], "blender_binary": blender_bin}


def record_render_metric(episode_id: str, phase: str, details: Dict[str, Any]) -> None:
    metrics_path = PROJECT_ROOT / "episodes" / episode_id / "review" / "production_metrics.json"
    if metrics_path.exists():
        data = json.loads(metrics_path.read_text(encoding="utf-8"))
    else:
        data = {"episode_id": episode_id, "events": []}
    data.setdefault("events", []).append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase": phase,
            **details,
        }
    )
    save_json(metrics_path, data)
