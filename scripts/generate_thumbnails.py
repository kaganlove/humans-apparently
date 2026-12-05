#!/usr/bin/env python3
"""Generate 1280x720 thumbnail candidates A, B, and C (prioritizing Candidate A edge-to-edge cutaway)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir  # noqa: E402
from src.editing.thumbnails import render_thumbnail_pair  # noqa: E402
from src.rendering.runner import run_blender_script  # noqa: E402


def render_hero_cutaway_thumbnail_raw(out_raw_png: Path, force: bool = False) -> None:
    """Render dedicated edge-to-edge 1280x720 framing of Candidate A (surface village vs glowing subterranean labyrinth)."""
    if out_raw_png.exists() and not force:
        return
    out_raw_png.parent.mkdir(parents=True, exist_ok=True)
    expr = (
        f"import bpy, bmesh, sys; sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
        f"from src.config_loader import load_yaml; "
        f"from src.environments.derinkuyu import build_audition_still_02_cutaway, configure_render_engine; "
        f"cfg = load_yaml('config/render.yaml')['profiles']['thumbnail']; "
        f"build_audition_still_02_cutaway(bpy, bmesh, thumbnail_framing=True); "
        f"configure_render_engine(bpy, cfg); "
        f"bpy.context.scene.render.filepath = {str(out_raw_png)!r}; "
        f"bpy.ops.render.render(write_still=True)"
    )
    run_blender_script(expr, is_file=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 1280x720 thumbnail candidates from rendered Blender scenes.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    previews = ep_path / "previews"
    exports = ep_path / "exports"

    # Render dedicated zoomed edge-to-edge Candidate A cutaway so subterranean architecture is unmistakable on mobile!
    thumb_a_raw = previews / "thumb_a_cutaway_raw.png"
    render_hero_cutaway_thumbnail_raw(thumb_a_raw, force=args.force)

    mapping = [
        (thumb_a_raw, "thumbnail_a.jpg", "thumbnail_a_clean.jpg", "AN ENTIRE CITY BELOW", None),
        (previews / "still_03_raw.png", "thumbnail_b.jpg", "thumbnail_b_clean.jpg", "WHY GO UNDERGROUND?", (0.04, 0.03, 0.96, 0.95)),
        (previews / "still_01_raw.png", "thumbnail_c.jpg", "thumbnail_c_clean.jpg", "BENEATH THE STREETS", (0.03, 0.04, 0.97, 0.96)),
    ]
    for raw_p, txt_name, cln_name, headline, crop_box in mapping:
        if not raw_p.exists():
            raise SystemExit(f"Missing raw Blender render {raw_p}; run render_scene.py --mode audition-stills first.")
        render_thumbnail_pair(raw_p, exports / txt_name, exports / cln_name, headline, crop_box_norm=crop_box)
        print(f"[generate_thumbnails] Wrote {txt_name} & {cln_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
