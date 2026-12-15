#!/usr/bin/env python3
"""Stage C & Stage D — Archive Entry 003 Visual Preflight & Checkpointed 1080p24 Master Renderer.

Usage:
  .venv/bin/python scripts/render_ep003_episode.py --preflight-only
  nice -n 10 .venv/bin/python scripts/render_ep003_episode.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.assets.asset_index import build_asset_index  # noqa: E402
from src.config_loader import PROJECT_ROOT, load_json  # noqa: E402
from src.paper_archive.ep003_assets import EP003_PALETTE  # noqa: E402
from src.paper_archive.ep003_scenes import load_ep003_timeline, render_ep003_frame  # noqa: E402
from src.production_pipeline import (  # noqa: E402
    render_segments_checkpointed,
    update_production_state,
    validate_timeline_manifest,
)

EPISODE_ID = "ep003_great_stink"
EP_DIR = PROJECT_ROOT / "episodes" / EPISODE_ID

KEY_24_SHOT_IDS = [
    "01A", "01B", "01C", "01D",
    "01E", "01G", "02A", "02E",
    "02H", "03B", "03D", "03H",
    "04E", "04F", "04G", "05F",
    "05I", "05J", "06B", "07A",
    "07H", "08E", "08F", "10G",
]

PREFLIGHT_SAMPLE_SHOTS = [
    "01B",  # Close-up MP handkerchief seated behind desk
    "01C",  # 1858 Westminster incomplete clock tower scaffolding & muddy Thames
    "03B",  # Victorian gentleman flushing mahogany-and-brass water closet
    "04F",  # 1854 John Snow & resident at Broad Street pump
    "05J",  # Attendant deadpan career-crisis close-up
    "06B",  # Attendant carrying huge mountain of lime-treated curtains
    "07H",  # Bricklayers inside arched Victorian brick sewer tunnel
    "08F",  # Ornate Crossness-inspired Victorian pumping cathedral
    "10G",  # Open-window final callback payoff
]


def run_visual_preflight() -> List[str]:
    """Render representative Victorian still frames + composite grid for rapid pre-render inspection."""
    from PIL import Image, ImageDraw
    from src.paper_archive.palette import hex_to_rgb, load_archive_font

    asset_idx = build_asset_index()
    load_ep003_timeline.cache_clear()
    tl = load_ep003_timeline()
    manifest_check = validate_timeline_manifest(tl)
    if not manifest_check["passed"]:
        raise RuntimeError(f"Progressive QA manifest check failed: {manifest_check['errors']}")

    pre_dir = EP_DIR / "renders" / "preflight"
    pre_dir.mkdir(parents=True, exist_ok=True)
    smap = {s["shot_id"]: s for s in tl["shots"]}

    saved_paths: List[str] = []
    thumbs = []
    for sid in PREFLIGHT_SAMPLE_SHOTS:
        sh = smap[sid]
        mid_f = min(sh["end_frame"] - 1, sh["start_frame"] + int(sh["frame_count"] * 0.55))
        im = render_ep003_frame(mid_f)
        out_p = pre_dir / f"preflight_{sid}.jpg"
        im.save(out_p, "JPEG", quality=92)
        saved_paths.append(str(out_p))
        thumbs.append((sid, sh["shot_scale"], im.resize((560, 315), Image.Resampling.LANCZOS)))

    # 3x3 rapid inspection grid so a single view_file inspects all 9 newly developed scene types!
    grid = Image.new("RGB", (560 * 3 + 64, 315 * 3 + 150), hex_to_rgb(EP003_PALETTE["parchment"]))
    d = ImageDraw.Draw(grid)
    f_lbl = load_archive_font("mono_medium", 18)
    for idx, (sid, sc, th) in enumerate(thumbs):
        r, c = divmod(idx, 3)
        x0 = 16 + c * (560 + 16)
        y0 = 16 + r * (315 + 42)
        grid.paste(th, (x0, y0))
        d.rectangle([x0, y0, x0 + 560, y0 + 315], outline=hex_to_rgb(EP003_PALETTE["ink"]), width=2)
        d.text((x0 + 4, y0 + 318), f"{sid} ({sc.upper()})", fill=hex_to_rgb(EP003_PALETTE["ink"]), font=f_lbl)
    grid_p = pre_dir / "preflight_9panel_grid.jpg"
    grid.save(grid_p, "JPEG", quality=92)
    saved_paths.append(str(grid_p))

    update_production_state(
        ep_dir=EP_DIR,
        episode_id=EPISODE_ID,
        current_stage="stage_c_visual_preflight_and_scenes",
        asset_manifest_status={
            "status": "validated",
            "indexed_packs": asset_idx["total_indexed_asset_packs"],
            "reused_packs": len(asset_idx["reused_in_ep003"]),
            "preflight_grid": str(grid_p.relative_to(PROJECT_ROOT)),
        },
        next_action="Inspect preflight_9panel_grid.jpg and launch full checkpointed 1080p24 render",
    )
    return saved_paths


def run_full_render(force: bool = False, max_segments: int | None = None) -> Dict[str, Any]:
    load_ep003_timeline.cache_clear()
    tl = load_json(EP_DIR / "timeline.json")
    update_production_state(
        ep_dir=EP_DIR,
        episode_id=EPISODE_ID,
        current_stage="stage_d_master_render_and_assembly",
        completed_stage="stage_c_visual_preflight_and_scenes",
        next_action="Render 1080p24 segments and assemble episode_master.mp4 + episode_review.mp4",
    )
    summary = render_segments_checkpointed(
        ep_dir=EP_DIR,
        timeline=tl,
        render_frame_fn=render_ep003_frame,
        scene_code_paths=[
            PROJECT_ROOT / "src" / "paper_archive" / "ep003_assets.py",
            PROJECT_ROOT / "src" / "paper_archive" / "ep003_scenes.py",
            PROJECT_ROOT / "src" / "paper_archive" / "cinematography.py",
            PROJECT_ROOT / "src" / "paper_archive" / "branding.py",
        ],
        storyboard_title="ARCHIVE ENTRY 003: THE GREAT STINK (1858) — 24-KEY-BEAT STORYBOARD",
        key_shot_ids=KEY_24_SHOT_IDS,
        parchment_hex=EP003_PALETTE["parchment"],
        ink_hex=EP003_PALETTE["ink"],
        accent_teal_hex=EP003_PALETTE["deep_river_teal"],
        accent_red_hex=EP003_PALETTE["archive_red"],
        force=force,
        max_segments_per_run=max_segments,
    )
    if summary.get("status") == "COMPLETED":
        update_production_state(
            ep_dir=EP_DIR,
            episode_id=EPISODE_ID,
            current_stage="stage_e_shorts_and_thumbnails",
            completed_stage="stage_d_master_render_and_assembly",
            scene_render_status={
                "status": "completed",
                "render_wall_sec": summary["render_wall_sec"],
                "reused_segments": summary["reused_segment_checkpoints"],
                "rendered_segments": summary["newly_rendered_segments"],
                "master_mp4_size_mb": summary["master_mp4_size_mb"],
            },
            next_action="Render 8 native vertical 1080x1920 Shorts and 3 mobile-verified 1280x720 thumbnails",
        )
    return summary


if __name__ == "__main__":
    import json as _json
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--max-segments", type=int, default=None)
    args = ap.parse_args()
    if args.preflight_only:
        print(_json.dumps({"preflight_files": run_visual_preflight()}, indent=2))
    else:
        print(_json.dumps(run_full_render(force=args.force, max_segments=args.max_segments), indent=2))
