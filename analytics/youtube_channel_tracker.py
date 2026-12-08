#!/usr/bin/env python3
"""Shorts Discovery & Long-Form Attribution Analytics Pipeline (`24h / 72h / 7d` Checkpoints)
for *Humans, Apparently* (`UCuqaAujB-Rg-5e9X5BhfEGQ`).

Tracks all required discovery & conversion KPIs without ever optimizing blindly for raw Shorts views:
1. Shorts KPIs:
   - `views`, `engaged_views`
   - `shown_in_feed`, `stayed_to_watch_pct`, `swiped_away_pct`
   - `average_view_duration_sec`, `average_percentage_viewed`
   - `subscribers_gained`, `subscribers_lost`, `net_subscribers`
2. Long-Form KPIs:
   - `impressions`, `impression_ctr_pct`
   - `average_view_duration_sec`, `first_30s_retention_pct`
   - `traffic_sources_json`, `shorts_attributed_views`, `shorts_attributed_pct`
   - `watch_hours`, `net_subscribers`
3. Checkpoint Reporting (`24h`, `72h`, `7d`) & Anti-Churn Guard:
   - Evaluates exact `24h`, `72h`, and `7d` (`168h`) windows for every published item.
   - Enforces `ANTI_CHURN_POLICY`: never delete or reupload underperforming content simply because initial views are low.
   - Combines YouTube Data API v3, YouTube Analytics API v2 (when `yt-analytics.readonly` is authorized and 24–48h data
     becomes available), and optional YouTube Studio CSV import (`--import-studio-csv`) for Studio-only Reach columns.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import DATA_DIR, OFFICIAL_CHANNEL_ID, TOKEN_PATH, YouTubeUploader  # noqa: E402
from tools.publish_and_sync_queue import DB_PATH, get_db  # noqa: E402

ANTI_CHURN_POLICY = (
    "STRICT_NO_DELETE_OR_REUPLOAD: Never delete or reupload underperforming Shorts or documentaries simply because "
    "initial views are low. Evaluate patterns across 24h, 72h, and 7d cohorts and iterate hooks/topics forward."
)

CHECKPOINT_WINDOWS_HOURS = [
    ("24h", 24.0),
    ("72h", 72.0),
    ("7d", 168.0),
]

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
    episode_code VARCHAR(32),
    content_format VARCHAR(32) NOT NULL DEFAULT 'LONGFORM',
    checkpoint_label VARCHAR(16) NOT NULL DEFAULT 'adhoc',
    title TEXT NOT NULL,
    privacy_status VARCHAR(32),
    view_count INTEGER NOT NULL DEFAULT 0,
    engaged_views INTEGER,
    shown_in_feed INTEGER,
    stayed_to_watch_pct REAL,
    swiped_away_pct REAL,
    impressions INTEGER,
    impression_ctr_pct REAL,
    average_view_duration_sec REAL,
    average_percentage_viewed REAL,
    first_30s_retention_pct REAL,
    watch_hours REAL,
    subscribers_gained INTEGER,
    subscribers_lost INTEGER,
    net_subscribers INTEGER,
    shorts_attributed_views INTEGER,
    shorts_attributed_pct REAL,
    traffic_sources_json TEXT DEFAULT '{}',
    like_count INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    data_source VARCHAR(64) NOT NULL DEFAULT 'youtube_data_api_v3',
    captured_at DATETIME NOT NULL
);
"""


def _ensure_analytics_columns(conn: Any) -> None:
    conn.executescript(ANALYTICS_SCHEMA)
    existing_cols = {
        r[1] for r in conn.execute("PRAGMA table_info(video_analytics_snapshots)").fetchall()
    }
    needed_cols = [
        ("episode_code", "VARCHAR(32)"),
        ("content_format", "VARCHAR(32) DEFAULT 'LONGFORM'"),
        ("checkpoint_label", "VARCHAR(16) DEFAULT 'adhoc'"),
        ("engaged_views", "INTEGER"),
        ("shown_in_feed", "INTEGER"),
        ("stayed_to_watch_pct", "REAL"),
        ("swiped_away_pct", "REAL"),
        ("impressions", "INTEGER"),
        ("impression_ctr_pct", "REAL"),
        ("average_view_duration_sec", "REAL"),
        ("average_percentage_viewed", "REAL"),
        ("first_30s_retention_pct", "REAL"),
        ("watch_hours", "REAL"),
        ("subscribers_gained", "INTEGER"),
        ("subscribers_lost", "INTEGER"),
        ("net_subscribers", "INTEGER"),
        ("shorts_attributed_views", "INTEGER"),
        ("shorts_attributed_pct", "REAL"),
        ("traffic_sources_json", "TEXT DEFAULT '{}'"),
        ("data_source", "VARCHAR(64) DEFAULT 'youtube_data_api_v3'"),
    ]
    for col_name, col_def in needed_cols:
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE video_analytics_snapshots ADD COLUMN {col_name} {col_def}")
    conn.commit()


def _try_fetch_yt_analytics_v2(token_path: Path, video_id: str, is_short: bool) -> Dict[str, Any]:
    """Attempt YouTube Analytics API v2 report query if `yt-analytics.readonly` scope is active."""
    if not token_path.exists():
        return {"available": False, "reason": "no_token"}
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(str(token_path))
        yt_an = build("youtubeAnalytics", "v2", credentials=creds)
        end_d = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_d = (datetime.now(timezone.utc) - timedelta(days=90)).strftime("%Y-%m-%d")

        core = yt_an.reports().query(
            ids="channel==MINE",
            startDate=start_d,
            endDate=end_d,
            metrics="views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost",
            filters=f"video=={video_id}",
        ).execute()

        out: Dict[str, Any] = {"available": True}
        rows = core.get("rows") or []
        if rows:
            r = rows[0]
            mins = float(r[2] or 0.0)
            gained = int(r[5] or 0)
            lost = int(r[6] or 0)
            out.update({
                "engaged_views": int(r[1] or 0),
                "watch_hours": round(mins / 60.0, 4),
                "average_view_duration_sec": round(float(r[3] or 0.0), 2),
                "average_percentage_viewed": round(float(r[4] or 0.0), 2),
                "subscribers_gained": gained,
                "subscribers_lost": lost,
                "net_subscribers": gained - lost,
            })

        # Traffic source breakdown (attributing Shorts -> Long-form discovery!)
        ts_resp = yt_an.reports().query(
            ids="channel==MINE",
            startDate=start_d,
            endDate=end_d,
            metrics="views,estimatedMinutesWatched",
            dimensions="insightTrafficSourceType",
            filters=f"video=={video_id}",
        ).execute()
        traffic_map: Dict[str, Dict[str, float]] = {}
        total_ts_views = 0
        shorts_views = 0
        for tr in ts_resp.get("rows") or []:
            src = str(tr[0])
            v_cnt = int(tr[1] or 0)
            w_min = float(tr[2] or 0.0)
            traffic_map[src] = {"views": v_cnt, "watch_minutes": round(w_min, 2)}
            total_ts_views += v_cnt
            if "SHORT" in src.upper() or src.upper() in {"YT_SHORTS", "SHORTS", "SHORTS_CONTENT_LINKS"}:
                shorts_views += v_cnt
        out["traffic_sources"] = traffic_map
        out["shorts_attributed_views"] = shorts_views
        out["shorts_attributed_pct"] = round((100.0 * shorts_views / total_ts_views), 2) if total_ts_views > 0 else 0.0

        if not is_short:
            ret_resp = yt_an.reports().query(
                ids="channel==MINE",
                startDate=start_d,
                endDate=end_d,
                metrics="audienceWatchRatio",
                dimensions="elapsedVideoTimeRatio",
                filters=f"video=={video_id}",
            ).execute()
            # 30s of a ~323s video is elapsedVideoTimeRatio ~ 0.09..0.10
            best_ratio: Optional[float] = None
            for rr in ret_resp.get("rows") or []:
                if abs(float(rr[0]) - 0.10) <= 0.025:
                    best_ratio = round(float(rr[1]) * 100.0, 2)
                    break
            out["first_30s_retention_pct"] = best_ratio
        return out
    except Exception as exc:
        return {"available": False, "reason": str(exc)[:180]}


def evaluate_reporting_checkpoints(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """Evaluate 24h, 72h, and 7d checkpoint readiness for every published Long-Form & Short item."""
    conn = get_db(db_path)
    _ensure_analytics_columns(conn)
    rows = conn.execute(
        """SELECT episode_code, platform, status, external_video_id, target_publish_time, published_at
           FROM publishing_schedules ORDER BY id ASC"""
    ).fetchall()
    now = datetime.now(timezone.utc)
    checkpoints: List[Dict[str, Any]] = []

    for r in rows:
        vid = r["external_video_id"]
        pub_str = r["published_at"] or (r["target_publish_time"] if r["status"] in ("PUBLISHED", "UPLOADED_NATIVE_SCHEDULED") else None)
        if not vid or not pub_str:
            checkpoints.append({
                "episode_code": r["episode_code"],
                "platform": r["platform"],
                "status": r["status"],
                "video_id": vid,
                "checkpoints": {label: "NOT_YET_PUBLISHED" for label, _ in CHECKPOINT_WINDOWS_HOURS},
            })
            continue

        s_clean = pub_str[:-1] + "+00:00" if pub_str.endswith("Z") else pub_str
        pub_dt = datetime.fromisoformat(s_clean).astimezone(timezone.utc)
        elapsed_h = (now - pub_dt).total_seconds() / 3600.0
        cp_map: Dict[str, Any] = {}
        for label, req_h in CHECKPOINT_WINDOWS_HOURS:
            due_dt = (pub_dt + timedelta(hours=req_h)).strftime("%Y-%m-%dT%H:%M:%SZ")
            captured = conn.execute(
                "SELECT id FROM video_analytics_snapshots WHERE video_id = ? AND checkpoint_label = ? LIMIT 1",
                (vid, label),
            ).fetchone()
            if captured:
                cp_map[label] = {"state": "CAPTURED", "due_at_utc": due_dt}
            elif elapsed_h >= req_h:
                cp_map[label] = {"state": "READY_TO_CAPTURE", "due_at_utc": due_dt}
            else:
                cp_map[label] = {
                    "state": "SCHEDULED_FUTURE_WINDOW",
                    "due_at_utc": due_dt,
                    "hours_remaining": round(req_h - elapsed_h, 1),
                }
        checkpoints.append({
            "episode_code": r["episode_code"],
            "platform": r["platform"],
            "status": r["status"],
            "video_id": vid,
            "published_at_utc": pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "hours_since_publish": round(elapsed_h, 2),
            "checkpoints": cp_map,
        })
    conn.close()
    return checkpoints


def import_studio_csv_metrics(csv_path: Path, db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Import YouTube Studio Table data.csv (Impressions, CTR %, Shown in feed, Stayed to watch %)."""
    conn = get_db(db_path)
    _ensure_analytics_columns(conn)
    now_z = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    imported = 0
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            vid = (row.get("Content") or row.get("Video ID") or "").strip()
            if not vid or vid.lower() == "total":
                continue
            title = (row.get("Video title") or vid).strip()
            views = int(float((row.get("Views") or "0").replace(",", "") or 0))
            engaged = int(float((row.get("Engaged views") or "0").replace(",", "") or 0)) if "Engaged views" in row else None
            shown = int(float((row.get("Shown in feed") or "0").replace(",", "") or 0)) if "Shown in feed" in row else None
            stayed = float(row.get("Stayed to watch (%)") or row.get("Viewed (vs. swiped away) (%)") or 0.0) or None
            swiped = round(100.0 - stayed, 2) if stayed is not None else None
            impr = int(float((row.get("Impressions") or "0").replace(",", "") or 0)) if "Impressions" in row else None
            ctr = float(row.get("Impressions click-through rate (%)") or 0.0) or None
            wh = float(row.get("Watch time (hours)") or 0.0) or None
            subs = int(float(row.get("Subscribers") or 0)) if "Subscribers" in row else None
            avp = float(row.get("Average percentage viewed (%)") or 0.0) or None

            conn.execute(
                """INSERT INTO video_analytics_snapshots
                   (video_id, content_format, checkpoint_label, title, view_count, engaged_views, shown_in_feed,
                    stayed_to_watch_pct, swiped_away_pct, impressions, impression_ctr_pct, average_percentage_viewed,
                    watch_hours, net_subscribers, data_source, captured_at)
                   VALUES (?, ?, 'studio_csv', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'youtube_studio_csv', ?)""",
                (
                    vid,
                    "SHORTS" if shown is not None else "LONGFORM",
                    title,
                    views,
                    engaged,
                    shown,
                    stayed,
                    swiped,
                    impr,
                    ctr,
                    avp,
                    wh,
                    subs,
                    now_z,
                ),
            )
            imported += 1
    conn.commit()
    conn.close()
    return {"imported_rows": imported, "captured_at": now_z}


def collect_channel_analytics(db_path: Path = DB_PATH) -> Dict[str, Any]:
    uploader = YouTubeUploader(TOKEN_PATH)
    ch = uploader.verify_channel()
    yt = uploader.get_service()
    now_z = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    conn = get_db(db_path)
    _ensure_analytics_columns(conn)
    conn.execute(
        "INSERT INTO channel_analytics_snapshots (channel_id, subscriber_count, view_count, video_count, captured_at) VALUES (?, ?, ?, ?, ?)",
        (ch["channel_id"], ch["subscriber_count"], ch["view_count"], ch["video_count"], now_z),
    )

    sched_rows = {
        r["external_video_id"]: r
        for r in conn.execute("SELECT episode_code, platform, external_video_id, published_at FROM publishing_schedules WHERE external_video_id IS NOT NULL").fetchall()
    }

    videos_summary: List[Dict[str, Any]] = []
    if ch.get("uploads_playlist_id"):
        try:
            pl_items = yt.playlistItems().list(
                part="contentDetails", playlistId=ch["uploads_playlist_id"], maxResults=50
            ).execute().get("items") or []
        except Exception:
            pl_items = []
        vids = [it["contentDetails"]["videoId"] for it in pl_items if (it.get("contentDetails") or {}).get("videoId")]
        if vids:
            v_resp = yt.videos().list(part="snippet,statistics,status,contentDetails", id=",".join(vids)).execute()
            for v in v_resp.get("items") or []:
                vid = str(v["id"])
                st = v.get("statistics") or {}
                priv = (v.get("status") or {}).get("privacyStatus")
                title = (v.get("snippet") or {}).get("title", "")
                vc = int(st.get("viewCount", 0) or 0)
                lc = int(st.get("likeCount", 0) or 0)
                cc = int(st.get("commentCount", 0) or 0)

                srow = sched_rows.get(vid)
                ep_code = srow["episode_code"] if srow else None
                is_short = bool(srow and srow["platform"] == "YOUTUBE_SHORTS")
                fmt = "SHORTS" if is_short else "LONGFORM"

                # Determine if a 24h / 72h / 7d checkpoint is ready to stamp
                cp_label = "adhoc"
                if srow and srow["published_at"]:
                    ps = srow["published_at"]
                    pdt = datetime.fromisoformat(ps[:-1] + "+00:00" if ps.endswith("Z") else ps).astimezone(timezone.utc)
                    hrs = (datetime.now(timezone.utc) - pdt).total_seconds() / 3600.0
                    for lbl, req_h in CHECKPOINT_WINDOWS_HOURS:
                        if hrs >= req_h:
                            already = conn.execute(
                                "SELECT id FROM video_analytics_snapshots WHERE video_id = ? AND checkpoint_label = ? LIMIT 1",
                                (vid, lbl),
                            ).fetchone()
                            if not already:
                                cp_label = lbl
                                break

                an2 = _try_fetch_yt_analytics_v2(TOKEN_PATH, vid, is_short=is_short)
                src_tag = "youtube_data_v3+analytics_v2" if an2.get("available") else "youtube_data_api_v3"

                conn.execute(
                    """INSERT INTO video_analytics_snapshots
                       (video_id, episode_code, content_format, checkpoint_label, title, privacy_status,
                        view_count, engaged_views, average_view_duration_sec, average_percentage_viewed,
                        first_30s_retention_pct, watch_hours, subscribers_gained, subscribers_lost, net_subscribers,
                        shorts_attributed_views, shorts_attributed_pct, traffic_sources_json,
                        like_count, comment_count, data_source, captured_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        vid,
                        ep_code,
                        fmt,
                        cp_label,
                        title,
                        priv,
                        vc,
                        an2.get("engaged_views"),
                        an2.get("average_view_duration_sec"),
                        an2.get("average_percentage_viewed"),
                        an2.get("first_30s_retention_pct"),
                        an2.get("watch_hours"),
                        an2.get("subscribers_gained"),
                        an2.get("subscribers_lost"),
                        an2.get("net_subscribers"),
                        an2.get("shorts_attributed_views"),
                        an2.get("shorts_attributed_pct"),
                        json.dumps(an2.get("traffic_sources") or {}),
                        lc,
                        cc,
                        src_tag,
                        now_z,
                    ),
                )
                videos_summary.append({
                    "video_id": vid,
                    "episode_code": ep_code,
                    "content_format": fmt,
                    "checkpoint_stamped": cp_label,
                    "title": title,
                    "privacy_status": priv,
                    "views": vc,
                    "engaged_views": an2.get("engaged_views"),
                    "watch_hours": an2.get("watch_hours"),
                    "average_view_duration_sec": an2.get("average_view_duration_sec"),
                    "average_percentage_viewed": an2.get("average_percentage_viewed"),
                    "first_30s_retention_pct": an2.get("first_30s_retention_pct"),
                    "net_subscribers": an2.get("net_subscribers"),
                    "shorts_attributed_views": an2.get("shorts_attributed_views"),
                    "likes": lc,
                    "comments": cc,
                    "analytics_v2_status": "connected" if an2.get("available") else f"pending_scope_or_48h_latency ({an2.get('reason', '')[:80]})",
                })

    conn.commit()
    conn.close()

    checkpoints = evaluate_reporting_checkpoints(db_path=db_path)
    snapshot = {
        "captured_at": now_z,
        "anti_churn_policy": ANTI_CHURN_POLICY,
        "pinned_channel_id": OFFICIAL_CHANNEL_ID,
        "channel": ch,
        "videos": videos_summary,
        "checkpoint_schedule_24h_72h_7d": checkpoints,
        "tracked_kpi_definitions": {
            "shorts": [
                "views",
                "engaged_views",
                "shown_in_feed",
                "stayed_to_watch_vs_swiped_away_pct",
                "average_view_duration_sec",
                "average_percentage_viewed",
                "subscriber_conversion",
            ],
            "longform": [
                "impressions",
                "impression_ctr_pct",
                "average_view_duration_sec",
                "first_30s_retention_pct",
                "traffic_sources",
                "watch_hours",
                "subscriber_conversion",
                "traffic_attributable_to_shorts",
            ],
        },
    }
    (DATA_DIR / "analytics_latest.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    return snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description="Humans, Apparently — Shorts & Long-Form Growth Analytics Tracker")
    parser.add_argument("--report-checkpoints", action="store_true", help="Print 24h / 72h / 7d checkpoint schedule status")
    parser.add_argument("--import-studio-csv", type=Path, help="Import YouTube Studio Table data.csv (Shown in feed, Impressions, CTR)")
    args = parser.parse_args()

    if args.import_studio_csv:
        print(json.dumps(import_studio_csv_metrics(args.import_studio_csv), indent=2))
        return
    if args.report_checkpoints:
        print(json.dumps({"anti_churn_policy": ANTI_CHURN_POLICY, "checkpoints": evaluate_reporting_checkpoints()}, indent=2))
        return
    print(json.dumps(collect_channel_analytics(), indent=2))


if __name__ == "__main__":
    main()
