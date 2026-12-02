#!/usr/bin/env python3
"""Generate 1280x720 thumbnail candidates A, B, and C (both text and clean variants)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir  # noqa: E402
from src.editing.thumbnails import render_thumbnail_pair  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 1280x720 thumbnail candidates from rendered Blender scenes.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    previews = ep_path / "previews"
    exports = ep_path / "exports"

    mapping = [
        ("still_02_raw.png", "thumbnail_a.jpg", "thumbnail_a_clean.jpg", "AN ENTIRE CITY BELOW"),
        ("still_03_raw.png", "thumbnail_b.jpg", "thumbnail_b_clean.jpg", "WHY GO UNDERGROUND?"),
        ("still_01_raw.png", "thumbnail_c.jpg", "thumbnail_c_clean.jpg", "BENEATH THE STREETS"),
    ]
    for raw_name, txt_name, cln_name, headline in mapping:
        raw_p = previews / raw_name
        if not raw_p.exists():
            raise SystemExit(f"Missing raw Blender render {raw_p}; run render_scene.py --mode audition-stills first.")
        render_thumbnail_pair(raw_p, exports / txt_name, exports / cln_name, headline)
        print(f"[generate_thumbnails] Wrote {txt_name} & {cln_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
