#!/usr/bin/env python3
"""Run automated deterministic QA checks for a given production stage."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.quality.validator import run_episode_qa  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute deterministic QA validation.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--stage", type=int, default=1)
    args = parser.parse_args()

    report = run_episode_qa(args.episode, stage=args.stage)
    print(json.dumps(report, indent=2))
    return 1 if report["publication_blocked"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
