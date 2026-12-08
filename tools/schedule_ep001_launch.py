#!/usr/bin/env python3
"""Approval-Gated Episode 001 & 6-Short Discovery Batch Slot Scheduler for *Humans, Apparently*.

Implements the channel's Shorts Discovery & Growth publishing strategy:
1. Writes canonical per-item package JSONs in `renders/packages/<CODE>_package.json`
   (`EP001`, `EP001_S01..EP001_S06`).
2. Schedules two Shorts per day at experimental Central Time windows (`12:00 PM Central` and `7:00 PM Central`,
   converted via `America/Chicago` timezone to exact ISO-8601 UTC `Z` timestamps for native YouTube `publishAt`).
3. Prioritizes the Stone-Door (`EP001_S02`) and Chicken (`EP001_S03`) Shorts in the initial Day 1 release batch:
   - Slot 1 (Day 1 · 12:00 PM Central): `EP001_S02` — *Ancient Home Security Was Brutal*
   - Slot 2 (Day 1 ·  7:00 PM Central): `EP001_S03` — *The Chickens That Allegedly Discovered a City*
   - Slot 3 (Day 2 · 12:00 PM Central): `EP001_S01` — *An Entire City Beneath Your Feet*
   - Slot 4 (Day 2 ·  7:00 PM Central): `EP001_S04` — *How Did Thousands Breathe Underground?*
   - Slot 5 (Day 3 · 12:00 PM Central): `EP001_S05` — *History's Most Generous Rounding Error*
   - Slot 6 (Day 3 ·  7:00 PM Central): `EP001_S06` — *Even Underground, Humans Needed Wine*
4. Keeps all 6 Shorts in `STAGED_AWAITING_OWNER_APPROVAL` until `--approve-shorts` is explicitly passed,
   pins destination channel ID `UCuqaAujB-Rg-5e9X5BhfEGQ`, and flags manual YouTube Studio Related Video linking
   (`Why Humans Built an Entire City Underground`, `5J8mSKvTwhs`) because YouTube Data API v3 does not expose `relatedVideo`.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import OFFICIAL_CHANNEL_ID  # noqa: E402
from tools.publish_and_sync_queue import DB_PATH, PACKAGES_DIR, get_db, process_queue  # noqa: E402

CENTRAL_TZ = ZoneInfo("America/Chicago")
EP001_VIDEO_ID = "5J8mSKvTwhs"
EP001_VIDEO_URL = f"https://youtu.be/{EP001_VIDEO_ID}"

RELATED_VIDEO_MANUAL_STEPS = [
    "1. Open YouTube Studio (https://studio.youtube.com) on channel 'Humans, Apparently' (@humansapparentlyarchive).",
    "2. Click Content -> Shorts -> click the uploaded/scheduled Short to open Video details.",
    "3. In the right-hand column under 'Related video', click the pencil icon.",
    "4. Select 'Why Humans Built an Entire City Underground' (ID: 5J8mSKvTwhs) and click Save.",
]


def compute_experimental_central_slots_utc(start_date_central: str = "2026-12-09", count: int = 6) -> List[Dict[str, str]]:
    """Generate 2 experimental slots/day at 12:00 PM Central and 7:00 PM Central in exact UTC Z format."""
    base_d = date.fromisoformat(start_date_central)
    daily_times = [(12, 0, "12:00 PM Central"), (19, 0, "7:00 PM Central")]
    slots: List[Dict[str, str]] = []
    idx = 0
    while len(slots) < count:
        day_offset = idx // 2
        hr, mn, label = daily_times[idx % 2]
        cur_d = base_d + timedelta(days=day_offset)
        local_dt = datetime.combine(cur_d, dtime(hr, mn), tzinfo=CENTRAL_TZ)
        utc_dt = local_dt.astimezone(timezone.utc)
        slots.append({
            "slot_number": str(idx + 1),
            "day_number": str(day_offset + 1),
            "central_display": f"{cur_d.isoformat()} {label} ({local_dt.tzname()})",
            "utc_iso": utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "is_experimental": "true",
        })
        idx += 1
    return slots


def build_ep001_packages_and_schedule(
    approve_shorts: bool = False,
    shorts_start_date_central: str = "2026-12-09",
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
        "expected_channel_id": OFFICIAL_CHANNEL_ID,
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

    # 2. Sort the 6 Shorts by `release_priority_order` (EP001_S02 Stone-Door #1, EP001_S03 Chickens #2, then S01, S04, S05, S06)
    ordered_shorts = sorted(
        shorts_man["shorts"],
        key=lambda x: int(x.get("release_priority_order", 99)),
    )
    slots = compute_experimental_central_slots_utc(
        start_date_central=shorts_start_date_central,
        count=len(ordered_shorts),
    )

    short_pkgs: List[Dict[str, Any]] = []
    for idx, (sh, slot) in enumerate(zip(ordered_shorts, slots)):
        code = sh.get("episode_code") or f"EP001_S0{idx + 1}"
        spkg = {
            "episode_code": code,
            "short_id": sh["short_id"],
            "release_priority_order": int(sh.get("release_priority_order", idx + 1)),
            "platform": "YOUTUBE_SHORTS",
            "expected_channel_id": OFFICIAL_CHANNEL_ID,
            "title": sh["title"],
            "description": sh["description"],
            "youtube_tags": [
                "Derinkuyu",
                "underground city",
                "Cappadocia",
                "history shorts",
                "ancient engineering",
                "historical comedy",
                "Humans Apparently",
            ],
            "master_mp4_path": f"episodes/ep001_derinkuyu/publication/shorts/{sh['mp4_file']}",
            "poster_jpg_path": f"episodes/ep001_derinkuyu/publication/shorts/{sh['poster_jpg']}",
            "duration_seconds": sh["duration_sec"],
            "hook_start_sec": sh.get("hook_start_sec", 0.14),
            "experimental_central_slot": slot["central_display"],
            "target_publish_time_utc": slot["utc_iso"],
            "related_video_id": EP001_VIDEO_ID,
            "related_video_title": pub_meta["title"],
            "related_video_url": EP001_VIDEO_URL,
            "related_video_api_supported": False,
            "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
            "related_video_manual_steps": RELATED_VIDEO_MANUAL_STEPS,
            "wait_for_hd": False,
        }
        (PACKAGES_DIR / f"{code}_package.json").write_text(json.dumps(spkg, indent=2) + "\n", encoding="utf-8")
        short_pkgs.append(spkg)

    # 3. Upsert into isolated SQLite `publishing_schedules`
    conn = get_db(db_path)
    now_z = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    schedule_plan: List[Dict[str, Any]] = [
        {
            "episode_code": "EP001",
            "platform": "YOUTUBE_LONGFORM",
            "target_publish_time": now_z,
            "status": "APPROVED_QUEUED_FOR_UPLOAD",
            "meta": {
                "package_json_path": "renders/packages/EP001_package.json",
                "expected_channel_id": OFFICIAL_CHANNEL_ID,
                "initial_privacy_override": "unlisted",
                "note": "Owner-approved V7.3 release candidate.",
            },
        }
    ]
    for spkg in short_pkgs:
        schedule_plan.append({
            "episode_code": spkg["episode_code"],
            "platform": "YOUTUBE_SHORTS",
            "target_publish_time": spkg["target_publish_time_utc"],
            "status": "APPROVED_QUEUED_FOR_UPLOAD" if approve_shorts else "STAGED_AWAITING_OWNER_APPROVAL",
            "meta": {
                "package_json_path": f"renders/packages/{spkg['episode_code']}_package.json",
                "release_priority_order": spkg["release_priority_order"],
                "experimental_central_slot": spkg["experimental_central_slot"],
                "expected_channel_id": OFFICIAL_CHANNEL_ID,
                "related_video_id": EP001_VIDEO_ID,
                "related_video_title": spkg["related_video_title"],
                "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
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
                "platform": item["platform"],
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
            "target_publish_time_utc": item["target_publish_time"],
            "experimental_central_slot": item["meta"].get("experimental_central_slot"),
            "status": item["status"],
            "related_video_studio_flag": item["meta"].get("related_video_manual_studio_flag"),
            "action": action,
        })

    conn.commit()
    conn.close()
    db_disp = str(db_path.relative_to(ROOT)) if db_path.is_relative_to(ROOT) else str(db_path)
    return {
        "db_path": db_disp,
        "pinned_channel_id": OFFICIAL_CHANNEL_ID,
        "related_longform_video": {"video_id": EP001_VIDEO_ID, "url": EP001_VIDEO_URL, "title": pub_meta["title"]},
        "scheduled_rows": rows_summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage Episode 001 & 6 Discovery Shorts into isolated SQLite queue")
    parser.add_argument("--approve-shorts", action="store_true", help="Transition EP001_S01..S06 to APPROVED_QUEUED_FOR_UPLOAD")
    parser.add_argument("--shorts-start-date-central", default="2026-12-09", help="YYYY-MM-DD Central date for Day 1 (12:00 PM & 7:00 PM Central)")
    parser.add_argument("--execute-live", action="store_true", help="Immediately run queue uploader after staging")
    args = parser.parse_args()

    res = build_ep001_packages_and_schedule(
        approve_shorts=args.approve_shorts,
        shorts_start_date_central=args.shorts_start_date_central,
    )
    print(json.dumps(res, indent=2))
    if args.execute_live:
        print(json.dumps(process_queue(), indent=2))


if __name__ == "__main__":
    main()
