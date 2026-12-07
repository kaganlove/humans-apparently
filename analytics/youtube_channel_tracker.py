#!/usr/bin/env python3
"""Live YouTube Channel & Video Analytics Collector for *Humans, Apparently* (`@HumansApparently`)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import DATA_DIR, TOKEN_PATH, YouTubeUploader  # noqa: E402
from tools.publish_and_sync_queue import DB_PATH, get_db  # noqa: E402

ANALYTICS_SCHEMA = """
CREATE TABLE IF NOT EXISTS channel_analytics_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id VARCHAR(64) NOT NULL,
    subscriber_count INTEGER NOT NULL,
    view_count INTEGER NOT NULL,
    video_count INTEGER NOT NULL,
    captured_at DATETIME NOT NULL
);
CREATE TABLE IF NOT EXISTS video_analytics_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id VARCHAR(64) NOT NULL,
    title TEXT NOT NULL,
    privacy_status VARCHAR(32),
    view_count INTEGER NOT NULL,
    like_count INTEGER NOT NULL,
    comment_count INTEGER NOT NULL,
    captured_at DATETIME NOT NULL
);
"""


def collect_channel_analytics() -> Dict[str, Any]:
    uploader = YouTubeUploader(TOKEN_PATH)
    ch = uploader.verify_channel()
    yt = uploader.get_service()
    now_z = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    conn = get_db(DB_PATH)
    conn.executescript(ANALYTICS_SCHEMA)
    conn.execute(
        "INSERT INTO channel_analytics_snapshots (channel_id, subscriber_count, view_count, video_count, captured_at) VALUES (?, ?, ?, ?, ?)",
        (ch["channel_id"], ch["subscriber_count"], ch["view_count"], ch["video_count"], now_z),
    )

    videos_summary: List[Dict[str, Any]] = []
    if ch.get("uploads_playlist_id"):
        pl_items = yt.playlistItems().list(
            part="contentDetails", playlistId=ch["uploads_playlist_id"], maxResults=50
        ).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in pl_items if (it.get("contentDetails") or {}).get("videoId")]
        if vids:
            v_resp = yt.videos().list(part="snippet,statistics,status", id=",".join(vids)).execute()
            for v in v_resp.get("items") or []:
                st = v.get("statistics") or {}
                priv = (v.get("status") or {}).get("privacyStatus")
                title = (v.get("snippet") or {}).get("title", "")
                vc = int(st.get("viewCount", 0) or 0)
                lc = int(st.get("likeCount", 0) or 0)
                cc = int(st.get("commentCount", 0) or 0)
                conn.execute(
                    "INSERT INTO video_analytics_snapshots (video_id, title, privacy_status, view_count, like_count, comment_count, captured_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (v["id"], title, priv, vc, lc, cc, now_z),
                )
                videos_summary.append({
                    "video_id": v["id"],
                    "title": title,
                    "privacy_status": priv,
                    "views": vc,
                    "likes": lc,
                    "comments": cc,
                })

    conn.commit()
    conn.close()
    snapshot = {"captured_at": now_z, "channel": ch, "videos": videos_summary}
    (DATA_DIR / "analytics_latest.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    return snapshot


if __name__ == "__main__":
    print(json.dumps(collect_channel_analytics(), indent=2))
