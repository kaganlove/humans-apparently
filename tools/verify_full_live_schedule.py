#!/usr/bin/env python3
"""Read-Only Live YouTube API Schedule Verifier for *Humans, Apparently*.

Cross-checks local SQLite `publishing_schedules` (`data/humans_apparently.db`) against live
`youtube.videos().list(part="snippet,status,processingDetails,contentDetails", id=...)` to verify
`privacyStatus`, `publishAt`, and `HD` processing directly on YouTube's servers.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import TOKEN_PATH, YouTubeUploader  # noqa: E402
from tools.publish_and_sync_queue import DB_PATH, get_db  # noqa: E402


def verify_live_schedule() -> Dict[str, Any]:
    conn = get_db(DB_PATH)
    rows = conn.execute("SELECT * FROM publishing_schedules ORDER BY target_publish_time ASC").fetchall()
    conn.close()

    if not TOKEN_PATH.exists():
        return {
            "live_api_connected": False,
            "message": "data/youtube_token.json not yet authorized; showing local SQLite schedule state only.",
            "local_rows": [dict(r) for r in rows],
        }

    uploader = YouTubeUploader(TOKEN_PATH)
    ch = uploader.verify_channel()
    yt = uploader.get_service()

    vid_ids = [r["external_video_id"] for r in rows if r["external_video_id"]]
    remote_by_id: Dict[str, Any] = {}
    if vid_ids:
        resp = yt.videos().list(
            part="snippet,status,processingDetails,contentDetails",
            id=",".join(vid_ids),
        ).execute()
        for it in resp.get("items") or []:
            remote_by_id[str(it["id"])] = it

    comparisons: List[Dict[str, Any]] = []
    for r in rows:
        vid = r["external_video_id"]
        rem = remote_by_id.get(vid) if vid else None
        comparisons.append({
            "episode_code": r["episode_code"],
            "platform": r["platform"],
            "local_status": r["status"],
            "target_publish_time": r["target_publish_time"],
            "external_video_id": vid,
            "youtube_found": rem is not None,
            "youtube_privacy_status": (rem.get("status") or {}).get("privacyStatus") if rem else None,
            "youtube_publish_at": (rem.get("status") or {}).get("publishAt") if rem else None,
            "youtube_definition": (rem.get("contentDetails") or {}).get("definition") if rem else None,
            "youtube_processing": (rem.get("processingDetails") or {}).get("processingStatus") if rem else None,
        })

    return {"live_api_connected": True, "verified_channel": ch, "schedule_verification": comparisons}


if __name__ == "__main__":
    print(json.dumps(verify_live_schedule(), indent=2))
