#!/usr/bin/env python3
"""Generate SRT subtitles from measured or provisional narration segment timings."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json  # noqa: E402
from src.editing.subtitles import generate_srt_from_segments  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SRT subtitles from narration timings.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    seg_data = load_json(ep_path / "narration_segments.json")
    segments = seg_data["segments"]

    manifest_path = ep_path / "exports" / "narration_manifest.json"
    if manifest_path.exists():
        timings = load_json(manifest_path)["segment_timings"]
    else:
        timings = [
            {
                "index": i,
                "start_sec": s["provisional_start_sec"],
                "duration_sec": s["provisional_duration_sec"],
                "end_sec": s["provisional_start_sec"] + s["provisional_duration_sec"],
            }
            for i, s in enumerate(segments)
        ]

    dst = ep_path / "exports" / "subtitles.srt"
    generate_srt_from_segments(segments, timings, dst)
    print(f"[generate_subtitles] Wrote {dst.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
