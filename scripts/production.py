#!/usr/bin/env python3
"""Resumable Stage 0-6 pipeline orchestrator enforcing approval gates."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_yaml  # noqa: E402


def run_step(script_name: str, args: list[str]) -> None:
    cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / script_name)] + args
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Humans, Apparently resumable production orchestrator.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--status", action="store_true", help="Print current stage and gate status.")
    parser.add_argument("--apply-seg07-revision", action="store_true", help="Apply proposed Segment 07 20,000 vs ~2,000 revision after approval.")
    parser.add_argument("--run-up-to-stage", type=int, default=1, choices=[0, 1, 2, 3, 4, 5])
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    ep_cfg = load_yaml(ep_path / "episode.yaml")

    if args.apply_seg07_revision:
        from src.config_loader import load_json, save_json
        rev = load_json(ep_path / "review" / "proposed_segment_07_revision.json")
        seg_data = load_json(ep_path / "narration_segments.json")
        for seg in seg_data["segments"]:
            if seg["segment_id"] == "seg_07":
                seg["text"] = rev["proposed_revised_text"]
                seg["humor_beats"] = ["Even in antiquity, human real estate descriptions appear to have rounded generously."]
        save_json(ep_path / "narration_segments.json", seg_data)
        nar_md = (ep_path / "narration.md").read_text(encoding="utf-8")
        nar_md = nar_md.replace(rev["current_approved_text"], rev["proposed_revised_text"])
        (ep_path / "narration.md").write_text(nar_md, encoding="utf-8")
        rev["status"] = "applied_approved"
        save_json(ep_path / "review" / "proposed_segment_07_revision.json", rev)
        print("[production] Applied approved Segment 07 revision to narration.md and narration_segments.json.")
        return 0

    if args.status:
        print(json.dumps({"episode": args.episode, "status": ep_cfg["status"], "approvals": ep_cfg["approvals"]}, indent=2))
        return 0

    # Stage 0
    run_step("bootstrap.py", [])
    run_step("doctor.py", ["--smoke-test"])
    run_step("generate_audio.py", ["--mode", "dry-run", "--episode", args.episode])

    if args.run_up_to_stage >= 1:
        run_step("generate_audio.py", ["--mode", "audition", "--episode", args.episode])
        run_step("render_scene.py", ["--episode", args.episode, "--mode", "audition-stills"])
        run_step("generate_thumbnails.py", ["--episode", args.episode])
        run_step("generate_subtitles.py", ["--episode", args.episode])
        run_step("generate_metadata.py", ["--episode", args.episode])
        run_step("run_qa.py", ["--episode", args.episode, "--stage", "1"])
        run_step("build_review.py", ["--episode", args.episode])

    if args.run_up_to_stage >= 2:
        if not ep_cfg["approvals"].get("stage_1_voice_and_lookdev", False):
            print("[production] Paused at Stage 1 Approval Gate (stage_1_voice_and_lookdev=false).")
            return 0
        run_step("generate_audio.py", ["--mode", "generate-all", "--episode", args.episode])
        run_step("generate_subtitles.py", ["--episode", args.episode])
        run_step("generate_metadata.py", ["--episode", args.episode])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
