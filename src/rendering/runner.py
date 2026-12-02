"""Independent Blender background execution runner with progress logging and frame-skip resume."""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from src.config_loader import PROJECT_ROOT, load_yaml, save_json


def run_blender_script(
    python_expr_or_file: str,
    extra_args: List[str] | None = None,
    use_xvfb: bool = False,
    is_file: bool = True,
) -> Dict[str, Any]:
    cmd: List[str] = []
    if use_xvfb and shutil.which("xvfb-run"):
        cmd.extend(["xvfb-run", "-a"])
    cmd.extend(["blender", "-b", "-noaudio"])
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
            f"STDOUT:\n{proc.stdout[-1200:]}\nSTDERR:\n{proc.stderr[-1200:]}"
        )
    return {"elapsed_sec": elapsed, "stdout_tail": proc.stdout[-800:]}


def record_render_metric(episode_id: str, phase: str, details: Dict[str, Any]) -> None:
    metrics_path = PROJECT_ROOT / "episodes" / episode_id / "review" / "production_metrics.json"
    if metrics_path.exists():
        data = json.loads(metrics_path.read_text(encoding="utf-8"))
    else:
        data = {"episode_id": episode_id, "events": []}
    data["events"].append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase": phase,
            **details,
        }
    )
    save_json(metrics_path, data)
