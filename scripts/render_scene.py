#!/usr/bin/env python3
"""Render Stage 1 representative 1920x1080 Cycles+OIDN stills or resumable shot sequences."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_yaml, save_json  # noqa: E402
from src.editing.assembler import apply_archival_overlay, build_contact_sheet  # noqa: E402
from src.rendering.runner import record_render_metric, run_blender_script  # noqa: E402


def render_audition_stills(episode_id: str, force: bool = False, only_id: str | None = None) -> dict:
    ep_path = episode_dir(episode_id)
    previews_dir = ep_path / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)

    stills_spec = [
        {
            "id": "still_01",
            "builder": "build_audition_still_01_chamber",
            "raw_name": "still_01_raw.png",
            "final_name": "still_01_underground_chamber.png",
            "tag": "ARCHIVE ENTRY 001 // CHAMBERS",
            "label": "Excavated Volcanic Tuff Winery & Storage Cavern",
            "note": "CARVED IN-SITU PIERS, RECESSED LAMP NICHES & PITHOI — ILLUSTRATIVE RECONSTRUCTION",
            "scale_markers": None,
        },
        {
            "id": "still_02",
            "builder": "build_audition_still_02_cutaway",
            "raw_name": "still_02_raw.png",
            "final_name": "still_02_architectural_cutaway.png",
            "tag": "ARCHIVE ENTRY 001 // SECTION",
            "label": "Illustrative Subterranean Network & Well Depth",
            "note": "ILLUSTRATIVE RECONSTRUCTION — NOT AN EXACT ARCHAEOLOGICAL SURVEY",
            "scale_markers": [
                (0.00, "0 m — SURFACE VILLAGE"),
                (0.24, "~18 m — STABLES, WINERY & SCHOOL"),
                (0.53, "~45 m — OCCUPIED CHAMBERS & CHURCH"),
                (0.67, "~55 m — VENTILATION / WATER SHAFT"),
                (0.99, "~85 m — MAX WELL DEPTH (OFFICIAL EST.)"),
            ],
        },
        {
            "id": "still_03",
            "builder": "build_audition_still_03_stone_door",
            "raw_name": "still_03_raw.png",
            "final_name": "still_03_inhabitant_stone_door.png",
            "tag": "ARCHIVE ENTRY 001 // DEFENSE",
            "label": "Circular Rolling Stone Door & Single-File Chokepoint",
            "note": "ILLUSTRATIVE RECONSTRUCTION — DOOR MASS EST. ~200–500 kg (UNVERIFIED RANGE)",
            "scale_markers": None,
        },
    ]

    results = []
    t_total = time.monotonic()
    for spec in stills_spec:
        raw_path = previews_dir / spec["raw_name"]
        final_path = previews_dir / spec["final_name"]
        if only_id is not None and spec["id"] != only_id:
            if final_path.exists():
                results.append({"id": spec["id"], "file": str(final_path.relative_to(PROJECT_ROOT)), "cached": True, "elapsed_sec": 0.0})
            continue
        if final_path.exists() and not force:
            results.append({"id": spec["id"], "file": str(final_path.relative_to(PROJECT_ROOT)), "cached": True, "elapsed_sec": 0.0})
            continue

        expr = (
            f"import bpy, bmesh, json, sys; sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
            f"from src.config_loader import load_yaml; "
            f"from src.environments.derinkuyu import {spec['builder']}, configure_render_engine; "
            f"cfg = load_yaml('config/render.yaml')['profiles']['audition_still']; "
            f"{spec['builder']}(bpy, bmesh); "
            f"hw = configure_render_engine(bpy, cfg); "
            f"bpy.context.scene.render.filepath = {str(raw_path)!r}; "
            f"bpy.ops.render.render(write_still=True); "
            f"print('RENDER_HW:' + json.dumps(hw))"
        )
        run_info = run_blender_script(expr, is_file=False)
        hw_used = {}
        for ln in run_info["stdout_tail"].splitlines():
            if ln.startswith("RENDER_HW:"):
                hw_used = json.loads(ln.split("RENDER_HW:", 1)[1])

        # Only fall back to mild FFmpeg denoising if OIDN/OptiX was unavailable; OIDN output is already clean & sharp!
        if hw_used.get("denoiser_used", "NONE") == "NONE":
            denoised_raw = raw_path.with_name(raw_path.stem + "_clean.png")
            __import__("subprocess").run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(raw_path),
                    "-vf", "nlmeans=s=1.8:p=7:r=11",
                    str(denoised_raw),
                ],
                check=True,
            )
            denoised_raw.replace(raw_path)

        apply_archival_overlay(
            image_path=raw_path,
            dst_path=final_path,
            tag_code=spec["tag"],
            primary_label=spec["label"],
            secondary_note=spec["note"],
            scale_markers=spec["scale_markers"],
        )
        results.append(
            {
                "id": spec["id"],
                "file": str(final_path.relative_to(PROJECT_ROOT)),
                "cached": False,
                "elapsed_sec": run_info["elapsed_sec"],
                "hardware": hw_used,
            }
        )

    total_sec = round(time.monotonic() - t_total, 2)
    sheet_items = [
        (previews_dir / "still_01_underground_chamber.png", "01. Carved Volcanic Tuff Winery & Storage Cavern"),
        (previews_dir / "still_02_architectural_cutaway.png", "02. Museum Cutaway (~45m Chambers / ~55m Shaft / ~85m Well)"),
        (previews_dir / "still_03_inhabitant_stone_door.png", "03. Rigged Inhabitant & Rolling Stone Door (~200-500kg Est.)"),
    ]
    build_contact_sheet(sheet_items, ep_path / "exports" / "storyboard.jpg", cols=3)
    build_contact_sheet(sheet_items, PROJECT_ROOT / "review_portal" / "storyboard.jpg", cols=3)
    build_contact_sheet(sheet_items, PROJECT_ROOT / "review_portal" / "contact_sheet.jpg", cols=3)

    from PIL import Image
    Image.open(previews_dir / "still_02_architectural_cutaway.png").convert("RGB").save(
        PROJECT_ROOT / "review_portal" / "latest.jpg", "JPEG", quality=93
    )

    summary = {"episode_id": episode_id, "mode": "audition-stills", "total_elapsed_sec": total_sec, "stills": results}
    record_render_metric(episode_id, "stage_1_audition_stills_v3", summary)
    save_json(ep_path / "review" / "stills_manifest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Derinkuyu stills, animatic, or final frames.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--mode", required=True, choices=["audition-stills", "animatic", "final"])
    parser.add_argument("--only", default=None, choices=["still_01", "still_02", "still_03"])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ep_cfg = load_yaml(episode_dir(args.episode) / "episode.yaml")
    if args.mode == "animatic" and not ep_cfg.get("approvals", {}).get("stage_1_voice_and_lookdev", False):
        raise SystemExit("Blocked by Stage 1 Approval Gate: approve voice & visual look-dev before rendering animatic.")
    if args.mode == "final" and not ep_cfg.get("approvals", {}).get("stage_3_animatic", False):
        raise SystemExit("Blocked by Stage 3 Approval Gate: approve full animatic before final 1080p sequence render.")

    if args.mode == "audition-stills":
        out = render_audition_stills(args.episode, force=args.force, only_id=args.only)
        print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
