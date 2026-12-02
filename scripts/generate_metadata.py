#!/usr/bin/env python3
"""Generate YouTube publication metadata JSON with automatic chapter timestamps."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402


def fmt_chapter_ts(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate youtube_metadata.json and timeline.json.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    meta_tpl = load_json(ep_path / "metadata.json")
    seg_data = load_json(ep_path / "narration_segments.json")
    segments = seg_data["segments"]

    narration_manifest = ep_path / "exports" / "narration_manifest.json"
    measured = narration_manifest.exists()
    timings = (
        load_json(narration_manifest)["segment_timings"]
        if measured
        else [
            {"start_sec": s["provisional_start_sec"], "duration_sec": s["provisional_duration_sec"]}
            for s in segments
        ]
    )

    chapters = []
    chapter_lines = []
    for i, (seg, t) in enumerate(zip(segments, timings)):
        ts = "00:00" if i == 0 else fmt_chapter_ts(float(t["start_sec"]))
        chapters.append({"timestamp": ts, "title": seg["chapter_title"], "segment_id": seg["segment_id"]})
        chapter_lines.append(f"{ts} {seg['chapter_title']}")

    sources_lines = [f"{s['label']}:\n{s['url']}" for s in meta_tpl["validated_public_sources"]]
    full_description = (
        f"{meta_tpl['description_intro']}\n\n"
        f"HISTORICAL SOURCES AND FURTHER READING\n\n"
        + "\n\n".join(sources_lines)
        + "\n\nCHAPTERS\n\n"
        + "\n".join(chapter_lines)
        + "\n\n"
        + " ".join(meta_tpl["hashtags"])
    )

    yt_payload = {
        "episode_id": args.episode,
        "publish_authorized": False,
        "timing_basis": "measured_audio" if measured else "provisional_script_estimate",
        "primary_title": meta_tpl["primary_title"],
        "alternative_titles": meta_tpl["alternative_titles"],
        "description": full_description,
        "tags": meta_tpl["tags"],
        "chapters": chapters,
        "language": meta_tpl["language"],
        "thumbnails": meta_tpl["thumbnails"],
    }
    save_json(ep_path / "exports" / "youtube_metadata.json", yt_payload)

    timeline = {
        "episode_id": args.episode,
        "timing_basis": yt_payload["timing_basis"],
        "chapters": chapters,
    }
    save_json(ep_path / "exports" / "timeline.json", timeline)
    save_json(PROJECT_ROOT / "review_portal" / "timeline.json", timeline)
    print(json.dumps({"youtube_metadata": "exports/youtube_metadata.json", "chapters": len(chapters)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
