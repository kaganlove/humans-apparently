#!/usr/bin/env python3
"""Approval-Gated Episode 001 & Promotional Shorts Batch Slot Scheduler for *Humans, Apparently*.

Adapted from ChaosEngine's `schedule_viral03_sprint.py`:
1. Writes canonical per-item package JSONs in `renders/packages/<CODE>_package.json` (`EP001`, `EP001_S01`, `EP001_S02`, `EP001_S03`).
2. Populates isolated SQLite `data/humans_apparently.db` (`publishing_schedules`):
   - `EP001` (Approved V7.3 Documentary Master): queued as `APPROVED_QUEUED_FOR_UPLOAD` with
     `initial_privacy_override="unlisted"` so `--run` / `--auth-and-run` uploads it initially as `unlisted`
     with Thumbnail Option A, English `.srt`, and playlist `The Human Archive`.
   - `EP001_S01`, `EP001_S02`, `EP001_S03` (3 Vertical 1080x1920 Shorts): staged as
     `STAGED_AWAITING_OWNER_APPROVAL` by default (honoring "Do not automatically publish the Shorts");
     transitions to `APPROVED_QUEUED_FOR_UPLOAD` for native `publishAt` scheduling ONLY when `--approve-shorts`
     (and optionally `--execute-live`) is explicitly passed after owner approval.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.publish_and_sync_queue import DB_PATH, PACKAGES_DIR, get_db, process_queue  # noqa: E402


def build_ep001_packages_and_schedule(
    approve_shorts: bool = False,
    shorts_start_utc: str = "2026-12-09T17:00:00Z",
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    PACKAGES_DIR.mkdir(parents=True, exist_ok=True)
    pub_dir = ROOT / "episodes" / "ep001_derinkuyu" / "publication"
    pub_meta = json.loads((pub_dir / "publication_metadata.json").read_text(encoding="utf-8"))
    desc_txt = (pub_dir / "description.txt").read_text(encoding="utf-8")
    shorts_man = json.loads((pub_dir / "shorts" / "shorts_manifest.json").read_text(encoding="utf-8"))

    # 1. Main Documentary Package JSON (`renders/packages/EP001_package.json`)
    master_pub_p = pub_dir / "ep001_derinkuyu_master_1080p24.mp4"
    master_fallback_p = ROOT / "episodes" / "ep001_derinkuyu" / "exports" / "ep001_derinkuyu_master_v7_3_1080p24.mp4"
    master_rel = str((master_pub_p if master_pub_p.exists() else master_fallback_p).relative_to(ROOT))

    ep001_pkg = {
        "episode_code": "EP001",
        "platform": "YOUTUBE_LONGFORM",
        "title": pub_meta["title"],
        "description": desc_txt,
        "youtube_tags": pub_meta["tags"],
        "master_mp4_path": master_rel,
        "thumbnail_path": "episodes/ep001_derinkuyu/publication/thumbnail_ep001_derinkuyu.jpg",
        "subtitles_srt_path": "episodes/ep001_derinkuyu/publication/subtitles_en.srt",
        "playlist_title": pub_meta["playlist_title"],
        "duration_seconds": pub_meta["master_duration_sec"],
        "initial_privacy_override": "unlisted",
        "wait_for_hd": True,
    }
    (PACKAGES_DIR / "EP001_package.json").write_text(json.dumps(ep001_pkg, indent=2) + "\n", encoding="utf-8")

    # 2. 3 Vertical 1080x1920 Promotional Shorts Package JSONs (`EP001_S01..S03`)
    short_codes = ["EP001_S01", "EP001_S02", "EP001_S03"]
    short_pkgs: List[Dict[str, Any]] = []
    for code, sh in zip(short_codes, shorts_man["shorts"]):
        spkg = {
            "episode_code": code,
            "platform": "YOUTUBE_SHORTS",
            "title": sh["title"],
            "description": sh["description"],
            "youtube_tags": [
                "Derinkuyu",
                "underground city",
                "Cappadocia",
                "history shorts",
                "ancient engineering",
                "Humans Apparently",
            ],
            "master_mp4_path": f"episodes/ep001_derinkuyu/publication/shorts/{sh['mp4_file']}",
            "duration_seconds": sh["duration_sec"],
            "related_video_title": sh["related_video_recommendation"],
            "wait_for_hd": False,
        }
        (PACKAGES_DIR / f"{code}_package.json").write_text(json.dumps(spkg, indent=2) + "\n", encoding="utf-8")
        short_pkgs.append(spkg)

    # 3. Upsert into isolated SQLite `publishing_schedules`
    conn = get_db(db_path)
    now_z = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    base_short_dt = datetime.fromisoformat(shorts_start_utc.replace("Z", "+00:00"))
    schedule_plan = [
        {
            "episode_code": "EP001",
            "platform": "YOUTUBE_LONGFORM",
            "target_publish_time": now_z,
            "status": "APPROVED_QUEUED_FOR_UPLOAD",
            "meta": {
                "package_json_path": "renders/packages/EP001_package.json",
                "initial_privacy_override": "unlisted",
                "note": "Owner-approved V7.3 release candidate; upload initially as UNLISTED for final HD & End-Screen check.",
            },
        }
    ]
    for idx, spkg in enumerate(short_pkgs):
        slot_dt = (base_short_dt + timedelta(days=idx)).strftime("%Y-%m-%dT%H:%M:%SZ")
        schedule_plan.append({
            "episode_code": spkg["episode_code"],
            "platform": "YOUTUBE_SHORTS",
            "target_publish_time": slot_dt,
            "status": "APPROVED_QUEUED_FOR_UPLOAD" if approve_shorts else "STAGED_AWAITING_OWNER_APPROVAL",
            "meta": {
                "package_json_path": f"renders/packages/{spkg['episode_code']}_package.json",
                "related_video_title": spkg["related_video_title"],
            },
        })

    rows_summary: List[Dict[str, Any]] = []
    for item in schedule_plan:
        existing = conn.execute(
            "SELECT id, status, external_video_id FROM publishing_schedules WHERE episode_code = ?",
            (item["episode_code"],),
        ).fetchone()
        if existing and existing["external_video_id"]:
            rows_summary.append({
                "episode_code": item["episode_code"],
                "status": existing["status"],
                "external_video_id": existing["external_video_id"],
                "action": "preserved_already_uploaded",
            })
            continue
        if existing:
            conn.execute(
                """UPDATE publishing_schedules
                   SET platform = ?, target_publish_time = ?, status = ?, metadata_json = ?
                   WHERE id = ?""",
                (item["platform"], item["target_publish_time"], item["status"], json.dumps(item["meta"]), existing["id"]),
            )
            action = "updated"
        else:
            conn.execute(
                """INSERT INTO publishing_schedules
                   (episode_code, platform, target_publish_time, status, metadata_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (item["episode_code"], item["platform"], item["target_publish_time"], item["status"], json.dumps(item["meta"]), now_z),
            )
            action = "inserted"
        rows_summary.append({
            "episode_code": item["episode_code"],
            "platform": item["platform"],
            "target_publish_time": item["target_publish_time"],
            "status": item["status"],
            "action": action,
        })

    conn.commit()
    conn.close()
    db_disp = str(db_path.relative_to(ROOT)) if db_path.is_relative_to(ROOT) else str(db_path)
    return {"db_path": db_disp, "scheduled_rows": rows_summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage Episode 001 & Shorts packages into isolated SQLite queue")
    parser.add_argument("--approve-shorts", action="store_true", help="Transition EP001_S01..S03 to APPROVED_QUEUED_FOR_UPLOAD")
    parser.add_argument("--shorts-start-utc", default="2026-12-09T17:00:00Z", help="UTC ISO-8601 publishAt for Short 01")
    parser.add_argument("--execute-live", action="store_true", help="Immediately run queue uploader after staging")
    args = parser.parse_args()

    res = build_ep001_packages_and_schedule(approve_shorts=args.approve_shorts, shorts_start_utc=args.shorts_start_utc)
    print(json.dumps(res, indent=2))
    if args.execute_live:
        print(json.dumps(process_queue(), indent=2))


if __name__ == "__main__":
    main()
