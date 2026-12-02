#!/usr/bin/env python3
"""Save inspectable .blend scene files for Stage 1 hero scenes or episode shots."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir  # noqa: E402
from src.rendering.runner import run_blender_script  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and save reusable .blend files.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--scene", default="all-audition", choices=["chamber", "cutaway", "stone_door", "all-audition"])
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    targets = ["chamber", "cutaway", "stone_door"] if args.scene == "all-audition" else [args.scene]
    fn_map = {
        "chamber": "build_audition_still_01_chamber",
        "cutaway": "build_audition_still_02_cutaway",
        "stone_door": "build_audition_still_03_stone_door",
    }

    for sc in targets:
        blend_out = ep_path / "scene_files" / f"stage1_{sc}.blend"
        blend_out.parent.mkdir(parents=True, exist_ok=True)
        expr = (
            f"import bpy, bmesh, sys; sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
            f"from src.environments.derinkuyu import {fn_map[sc]}; "
            f"{fn_map[sc]}(bpy, bmesh); "
            f"bpy.ops.wm.save_as_mainfile(filepath={str(blend_out)!r})"
        )
        info = run_blender_script(expr, is_file=False)
        print(f"[build_scene] Saved {blend_out.relative_to(PROJECT_ROOT)} in {info['elapsed_sec']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
