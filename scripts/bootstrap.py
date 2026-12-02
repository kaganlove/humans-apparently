#!/usr/bin/env python3
"""Bootstrap directory layout and verify non-destructive local project setup."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT  # noqa: E402

REQUIRED_DIRS = [
    "config",
    "docs",
    "scripts",
    "src/audio",
    "src/animation",
    "src/assets",
    "src/environments",
    "src/cameras",
    "src/lighting",
    "src/graphics",
    "src/rendering",
    "src/editing",
    "src/quality",
    "assets/shared",
    "assets/characters",
    "assets/materials",
    "assets/sounds",
    "assets/fonts",
    "assets/licenses",
    "cache/audio",
    "cache/geometry",
    "cache/renders",
    "episodes/ep001_derinkuyu/scene_files",
    "episodes/ep001_derinkuyu/previews",
    "episodes/ep001_derinkuyu/renders",
    "episodes/ep001_derinkuyu/audio",
    "episodes/ep001_derinkuyu/exports",
    "episodes/ep001_derinkuyu/review",
    "logs",
    "review_portal",
]


def main() -> int:
    created = 0
    for rel in REQUIRED_DIRS:
        p = PROJECT_ROOT / rel
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created += 1
    print(f"[bootstrap] Verified {len(REQUIRED_DIRS)} directories ({created} newly created) in {PROJECT_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
