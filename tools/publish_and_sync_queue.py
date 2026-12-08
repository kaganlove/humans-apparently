#!/usr/bin/env python3
"""On-Time Queue Publisher, Dual-Stack OAuth2 Listener (IPv4 + IPv6 :8889) & Quota-Rollover Engine
for *Humans, Apparently* (`@HumansApparently`).

Implements the proven ChaosEngine queue architecture in total isolation (`data/humans_apparently.db`
and `data/youtube_token.json`):
- `--verify`: Confirms all `APPROVED_QUEUED_FOR_UPLOAD` and `STAGED_AWAITING_OWNER_APPROVAL` rows have
  valid master MP4s and `renders/packages/<CODE>_package.json` manifests on disk.
- `--auth-url`: Prints PKCE OAuth URL (`http://localhost:8889/`) for mobile full-Chrome or remote auth.
- `--auth-and-run`: Starts dual-stack IPv4 (`127.0.0.1:8889`) + IPv6 (`[::1]:8889`) HTTP callback listeners,
  exchanges code, verifies channel == `Humans, Apparently` (blocking Vector Crash `UCrTBf1fGTLcK3pEQtM7Et1A`),
  and immediately runs the queue processor.
- `--exchange-code "<redirect_url_or_code>"`: Exchanges a pasted `http://localhost:8889/?state=...&code=...` URL.
- `--run`: Idempotent queue processor handling past-due immediate publish, `<15 min` `invalidPublishAt` fallback,
  native `private + publishAt` server-side scheduling, initial `unlisted` review uploads, and graceful
  `uploadLimitExceeded` (400) / `quotaExceeded` (403) rollover for Windows Task Scheduler.
"""
from __future__ import annotations

import argparse
import json
import socket
import sqlite3
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import (  # noqa: E402
    DATA_DIR,
    PROJECT_ROOT,
    REDIRECT_URI,
    TOKEN_PATH,
    YouTubeUploader,
    create_pkce_authorization_url,
    ensure_isolated_client_secret,
    exchange_authorization_code,
)

DB_PATH = DATA_DIR / "humans_apparently.db"
PACKAGES_DIR = PROJECT_ROOT / "renders" / "packages"
OAUTH_PORT = 8889

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS publishing_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_code VARCHAR(32) NOT NULL,
    platform VARCHAR(32) NOT NULL DEFAULT 'YOUTUBE_SHORTS',
    target_publish_time DATETIME NOT NULL,
    status VARCHAR(32) NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    external_video_id VARCHAR(128),
    published_at DATETIME,
    error_log TEXT,
    created_at DATETIME NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pub_sched_status_time ON publishing_schedules(status, target_publish_time);
"""


def get_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def _parse_utc(iso_str: str) -> datetime:
    s = iso_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_utc_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_package_for_row(row: sqlite3.Row) -> Dict[str, Any]:
    code = row["episode_code"]
    meta_inline = json.loads(row["metadata_json"] or "{}")
    pkg_rel = meta_inline.get("package_json_path") or f"renders/packages/{code}_package.json"
    pkg_p = Path(pkg_rel) if Path(pkg_rel).is_absolute() else (PROJECT_ROOT / pkg_rel)
    if not pkg_p.exists():
        raise FileNotFoundError(f"Package JSON missing for {code}: {pkg_p}")
    pkg = json.loads(pkg_p.read_text(encoding="utf-8"))
    required_keys = ("episode_code", "title", "description", "youtube_tags", "master_mp4_path", "duration_seconds")
    missing = [k for k in required_keys if k not in pkg]
    if missing:
        raise ValueError(f"Package {pkg_p.name} missing required fields: {missing}")

    mp4_rel = pkg["master_mp4_path"]
    mp4_p = Path(mp4_rel) if Path(mp4_rel).is_absolute() else (PROJECT_ROOT / mp4_rel)
    if not mp4_p.exists():
        raise FileNotFoundError(f"Master MP4 missing on disk for {code}: {mp4_p}")
    pkg["_resolved_mp4_path"] = mp4_p
    pkg["_resolved_pkg_path"] = pkg_p
    pkg["_inline_meta"] = meta_inline
    return pkg


def verify_queue(db_path: Path = DB_PATH) -> Dict[str, Any]:
    conn = get_db(db_path)
    rows = conn.execute(
        "SELECT * FROM publishing_schedules WHERE status IN ('APPROVED_QUEUED_FOR_UPLOAD', 'STAGED_AWAITING_OWNER_APPROVAL') ORDER BY target_publish_time ASC"
    ).fetchall()

    verified_items: List[Dict[str, Any]] = []
    errors: List[str] = []
    for r in rows:
        try:
            pkg = resolve_package_for_row(r)
            mp4_p: Path = pkg["_resolved_mp4_path"]
            verified_items.append({
                "id": r["id"],
                "episode_code": r["episode_code"],
                "platform": r["platform"],
                "status": r["status"],
                "target_publish_time": r["target_publish_time"],
                "title": pkg["title"],
                "master_mp4": str(mp4_p.relative_to(PROJECT_ROOT)),
                "size_mb": round(mp4_p.stat().st_size / (1024 * 1024), 2),
                "duration_seconds": pkg["duration_seconds"],
            })
        except Exception as exc:
            errors.append(f"{r['episode_code']}: {exc}")

    cs_present = False
    try:
        ensure_isolated_client_secret()
        cs_present = True
    except FileNotFoundError:
        cs_present = False

    summary = {
        "verified": len(errors) == 0,
        "client_secret_present": cs_present,
        "isolated_token_present": TOKEN_PATH.exists(),
        "queue_rows_checked": len(rows),
        "approved_queued_count": sum(1 for x in verified_items if x["status"] == "APPROVED_QUEUED_FOR_UPLOAD"),
        "staged_awaiting_approval_count": sum(1 for x in verified_items if x["status"] == "STAGED_AWAITING_OWNER_APPROVAL"),
        "items": verified_items,
        "errors": errors,
    }
    conn.close()
    return summary


class HTTPServerV6(HTTPServer):
    address_family = socket.AF_INET6


def run_dual_stack_oauth_listener(timeout_sec: float = 300.0) -> Dict[str, Any]:
    """
    Listen simultaneously on both IPv4 (`127.0.0.1:8889`) and IPv6 (`[::1]:8889`) so Windows Chrome
    (which tries `[::1]` first) and IPv4 browsers both land cleanly, OR detect external `--exchange-code`
    updates to `data/youtube_token.json` mtime!
    """
    auth_info = create_pkce_authorization_url(REDIRECT_URI)
    print("\n=== HUMANS, APPARENTLY — ISOLATED YOUTUBE OAUTH2 AUTHORIZATION ===", flush=True)
    print("IMPORTANT: Select the 'Humans, Apparently' (@HumansApparently) Brand Account / Channel!", flush=True)
    print("NEVER select Vector Crash (@vectorcrashsims) or Math Mishaps.\n", flush=True)
    print(f"Open in full Chrome:\n{auth_info['authorization_url']}\n", flush=True)
    print(
        "• On this machine: click Allow and the dual-stack 127.0.0.1 / [::1]:8889 listener will catch it automatically.\n"
        "• On a mobile phone (5G): open in full Chrome, tap Allow, copy the full `http://localhost:8889/?state=...&code=...`\n"
        "  URL from the 'This site can't be reached' address bar, and run:\n"
        "  python tools/publish_and_sync_queue.py --exchange-code \"<PASTED_URL>\"\n",
        flush=True,
    )

    captured: Dict[str, Optional[str]] = {"full_path": None}
    done_evt = threading.Event()
    initial_mtime = TOKEN_PATH.stat().st_mtime if TOKEN_PATH.exists() else 0.0

    class _CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if "code=" in self.path:
                captured["full_path"] = f"http://localhost:{OAUTH_PORT}{self.path}"
                body = (
                    b"<html><body style='font-family:sans-serif;background:#181C20;color:#EDE2CE;padding:2rem;'>"
                    b"<h2>Humans, Apparently OAuth Code Received</h2>"
                    b"<p>Verifying destination channel isolation... You may close this tab.</p></body></html>"
                )
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                done_evt.set()
            else:
                self.send_response(204)
                self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    servers: List[HTTPServer] = []
    try:
        s4 = HTTPServer(("127.0.0.1", OAUTH_PORT), _CallbackHandler)
        servers.append(s4)
        threading.Thread(target=s4.serve_forever, daemon=True).start()
    except OSError as e:
        print(f"[WARN] IPv4 127.0.0.1:{OAUTH_PORT} bind warning: {e}", flush=True)

    try:
        s6 = HTTPServerV6(("::1", OAUTH_PORT), _CallbackHandler)
        servers.append(s6)
        threading.Thread(target=s6.serve_forever, daemon=True).start()
    except OSError:
        pass

    t0 = time.time()
    try:
        while time.time() - t0 < timeout_sec and not done_evt.is_set():
            if TOKEN_PATH.exists() and TOKEN_PATH.stat().st_mtime > initial_mtime:
                return YouTubeUploader(TOKEN_PATH).verify_channel()
            time.sleep(0.5)
    finally:
        for srv in servers:
            srv.shutdown()
            srv.server_close()

    if not captured["full_path"]:
        raise TimeoutError(f"Timed out after {timeout_sec:.0f}s waiting for OAuth callback on port {OAUTH_PORT}.")

    return exchange_authorization_code(captured["full_path"], redirect_uri=REDIRECT_URI, token_path=TOKEN_PATH)


def _extract_http_error_reason(exc: Exception) -> Tuple[int, str]:
    status = int(getattr(getattr(exc, "resp", None), "status", 0) or 0)
    content = getattr(exc, "content", b"")
    if isinstance(content, bytes):
        txt = content.decode("utf-8", errors="ignore")
    else:
        txt = str(content or exc)
    try:
        data = json.loads(txt)
        errs = ((data.get("error") or {}).get("errors")) or []
        if errs and errs[0].get("reason"):
            return status, str(errs[0]["reason"])
    except Exception:
        pass
    for known in ("uploadLimitExceeded", "quotaExceeded", "dailyLimitExceeded", "invalidPublishAt"):
        if known in txt:
            return status, known
    return status, txt[:180]


def process_queue(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Idempotent queue processor with native `publishAt`, `<15m` fallback, and quota/limit rollover."""
    from googleapiclient.errors import HttpError

    conn = get_db(db_path)
    now_utc = datetime.now(timezone.utc)
    now_iso = _format_utc_z(now_utc)

    # 1. Transition past SCHEDULED_ON_YOUTUBE rows (`target_publish_time <= now_utc`) -> PUBLISHED
    due_scheduled = conn.execute(
        "SELECT id, episode_code, target_publish_time FROM publishing_schedules WHERE status = 'SCHEDULED_ON_YOUTUBE'"
    ).fetchall()
    promoted_published = 0
    for r in due_scheduled:
        if _parse_utc(r["target_publish_time"]) <= now_utc:
            conn.execute(
                "UPDATE publishing_schedules SET status = 'PUBLISHED', published_at = ? WHERE id = ?",
                (r["target_publish_time"], r["id"]),
            )
            promoted_published += 1
    conn.commit()

    queued = conn.execute(
        "SELECT * FROM publishing_schedules WHERE status = 'APPROVED_QUEUED_FOR_UPLOAD' ORDER BY target_publish_time ASC"
    ).fetchall()

    if not queued:
        conn.close()
        return {
            "status": "IDLE_NO_APPROVED_ROWS_QUEUED",
            "auto_marked_published": promoted_published,
            "uploaded_count": 0,
        }

    uploader = YouTubeUploader(TOKEN_PATH)
    ch_info = uploader.verify_channel()

    uploaded_results: List[Dict[str, Any]] = []
    rolled_over_reason: Optional[str] = None

    for r in queued:
        row_id = r["id"]
        code = r["episode_code"]
        target_dt = _parse_utc(r["target_publish_time"])
        delta_sec = (target_dt - now_utc).total_seconds()
        pkg = resolve_package_for_row(r)
        inline_meta = pkg["_inline_meta"]

        thumb_p = (PROJECT_ROOT / pkg["thumbnail_path"]) if pkg.get("thumbnail_path") else None
        srt_p = (PROJECT_ROOT / pkg["subtitles_srt_path"]) if pkg.get("subtitles_srt_path") else None
        playlist_title = pkg.get("playlist_title")
        wait_hd = bool(pkg.get("wait_for_hd", r["platform"] == "YOUTUBE_LONGFORM"))
        privacy_override = inline_meta.get("initial_privacy_override") or pkg.get("initial_privacy_override")

        try:
            if privacy_override == "unlisted":
                # Episode 001 two-phase launch rule: upload initially as UNLISTED for final owner HD check!
                res = uploader.upload_video(
                    master_mp4_path=pkg["_resolved_mp4_path"],
                    title=pkg["title"],
                    description=pkg["description"],
                    tags=pkg["youtube_tags"],
                    privacy_status="unlisted",
                    publish_at_utc=None,
                    thumbnail_path=thumb_p,
                    subtitles_srt_path=srt_p,
                    playlist_title=playlist_title,
                    wait_for_hd=wait_hd,
                )
                new_status = "UNLISTED_AWAITING_PUBLIC_CONFIRMATION"
                pub_at_col = None
            elif delta_sec <= 60.0:
                # Past-due or <= 60s away -> publish immediately as PUBLIC
                res = uploader.upload_video(
                    master_mp4_path=pkg["_resolved_mp4_path"],
                    title=pkg["title"],
                    description=pkg["description"],
                    tags=pkg["youtube_tags"],
                    privacy_status="public",
                    publish_at_utc=None,
                    thumbnail_path=thumb_p,
                    subtitles_srt_path=srt_p,
                    playlist_title=playlist_title,
                    wait_for_hd=wait_hd,
                )
                new_status = "PUBLISHED"
                pub_at_col = _format_utc_z(datetime.now(timezone.utc))
            else:
                # Future slot -> Native server-side YouTube `private` + `publishAt`
                target_z = _format_utc_z(target_dt)
                try:
                    res = uploader.upload_video(
                        master_mp4_path=pkg["_resolved_mp4_path"],
                        title=pkg["title"],
                        description=pkg["description"],
                        tags=pkg["youtube_tags"],
                        privacy_status="private",
                        publish_at_utc=target_z,
                        thumbnail_path=thumb_p,
                        subtitles_srt_path=srt_p,
                        playlist_title=playlist_title,
                        wait_for_hd=wait_hd,
                    )
                    new_status = "SCHEDULED_ON_YOUTUBE"
                    pub_at_col = None
                except HttpError as he:
                    http_code, reason = _extract_http_error_reason(he)
                    if reason == "invalidPublishAt" and delta_sec < 900.0:
                        # Slot is < 15 min away: upload PRIVATE immediately and flip to PUBLIC at exact target_dt!
                        res = uploader.upload_video(
                            master_mp4_path=pkg["_resolved_mp4_path"],
                            title=pkg["title"],
                            description=pkg["description"],
                            tags=pkg["youtube_tags"],
                            privacy_status="private",
                            publish_at_utc=None,
                            thumbnail_path=thumb_p,
                            subtitles_srt_path=srt_p,
                            playlist_title=playlist_title,
                            wait_for_hd=False,
                        )
                        conn.execute(
                            "UPDATE publishing_schedules SET external_video_id = ?, error_log = NULL WHERE id = ?",
                            (res["video_id"], row_id),
                        )
                        conn.commit()
                        wait_rem = max(0.0, (target_dt - datetime.now(timezone.utc)).total_seconds())
                        if wait_rem > 0:
                            time.sleep(wait_rem)
                        uploader.set_video_privacy(res["video_id"], "public")
                        new_status = "PUBLISHED"
                        pub_at_col = _format_utc_z(datetime.now(timezone.utc))
                    else:
                        raise

            # Persist external_video_id IMMEDIATELY after each upload!
            conn.execute(
                """UPDATE publishing_schedules
                   SET status = ?, external_video_id = ?, published_at = ?, error_log = NULL
                   WHERE id = ?""",
                (new_status, res["video_id"], pub_at_col, row_id),
            )
            conn.commit()
            uploaded_results.append({"episode_code": code, "status": new_status, **res})
            now_utc = datetime.now(timezone.utc)

        except HttpError as he:
            http_code, reason = _extract_http_error_reason(he)
            if (http_code == 400 and reason == "uploadLimitExceeded") or (
                http_code == 403 and reason in ("quotaExceeded", "dailyLimitExceeded")
            ):
                # Graceful rollover! Leave remaining rows as APPROVED_QUEUED_FOR_UPLOAD for Task Scheduler
                note = f"{now_iso}: Deferred due to YouTube {reason} (HTTP {http_code}); queued for automatic Task Scheduler retry."
                conn.execute("UPDATE publishing_schedules SET error_log = ? WHERE id = ?", (note, row_id))
                conn.commit()
                rolled_over_reason = reason
                break
            conn.execute(
                "UPDATE publishing_schedules SET status = 'FAILED', error_log = ? WHERE id = ?",
                (f"HTTP {http_code} ({reason}): {str(he)[:300]}", row_id),
            )
            conn.commit()
        except Exception as exc:
            conn.execute(
                "UPDATE publishing_schedules SET status = 'FAILED', error_log = ? WHERE id = ?",
                (f"{type(exc).__name__}: {str(exc)[:300]}", row_id),
            )
            conn.commit()

    conn.close()
    return {
        "verified_channel": ch_info,
        "auto_marked_published": promoted_published,
        "uploaded_count": len(uploaded_results),
        "uploads": uploaded_results,
        "quota_or_limit_rollover": rolled_over_reason,
    }


def promote_episode_public(episode_code: str = "EP001", db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Promote an `UNLISTED_AWAITING_PUBLIC_CONFIRMATION` upload (like Episode 001) to `PUBLIC` after owner review."""
    conn = get_db(db_path)
    row = conn.execute(
        "SELECT * FROM publishing_schedules WHERE episode_code = ? ORDER BY id DESC LIMIT 1",
        (episode_code,),
    ).fetchone()
    if not row or not row["external_video_id"]:
        conn.close()
        raise ValueError(f"No uploaded video_id found in publishing_schedules for {episode_code}.")

    uploader = YouTubeUploader(TOKEN_PATH)
    ch = uploader.verify_channel()
    vid = row["external_video_id"]
    uploader.set_video_privacy(vid, "public")
    now_z = _format_utc_z(datetime.now(timezone.utc))
    conn.execute(
        "UPDATE publishing_schedules SET status = 'PUBLISHED', published_at = ?, error_log = NULL WHERE id = ?",
        (now_z, row["id"]),
    )
    conn.commit()
    conn.close()
    return {
        "episode_code": episode_code,
        "video_id": vid,
        "video_url": f"https://youtu.be/{vid}",
        "privacy_status": "public",
        "published_at": now_z,
        "channel": ch,
    }


def apply_episode_thumbnail(episode_code: str, db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Re-apply custom thumbnail (e.g. after completing YouTube Studio Intermediate Features phone verification)."""
    from googleapiclient.http import MediaFileUpload

    conn = get_db(db_path)
    row = conn.execute(
        "SELECT id, episode_code, external_video_id, metadata_json FROM publishing_schedules WHERE episode_code = ?",
        (episode_code,),
    ).fetchone()
    if not row or not row["external_video_id"]:
        raise ValueError(f"No uploaded video found in queue for episode_code='{episode_code}'.")
    pkg = resolve_package_for_row(row)
    t_rel = pkg.get("thumbnail_path")
    if not t_rel:
        raise ValueError(f"No thumbnail_path configured in package for '{episode_code}'.")
    t_path = Path(t_rel) if Path(t_rel).is_absolute() else (PROJECT_ROOT / t_rel)
    uploader = YouTubeUploader()
    ch = uploader.verify_channel()
    yt = uploader.get_service()
    vid = str(row["external_video_id"])
    yt.thumbnails().set(
        videoId=vid,
        media_body=MediaFileUpload(str(t_path), mimetype="image/jpeg"),
    ).execute()
    conn.close()
    return {"episode_code": episode_code, "video_id": vid, "thumbnail_applied": True, "channel": ch}


def main() -> None:
    parser = argparse.ArgumentParser(description="Humans, Apparently — Isolated Queue Publisher & Dual-Stack OAuth2")
    parser.add_argument("--verify", action="store_true", help="Verify queued/staged packages & MP4s on disk")
    parser.add_argument("--auth-url", action="store_true", help="Print PKCE OAuth URL (http://localhost:8889/) for mobile/remote Chrome")
    parser.add_argument("--auth-and-run", action="store_true", help="Dual-stack IPv4+IPv6 :8889 OAuth listener -> channel verify -> queue sync")
    parser.add_argument("--exchange-code", type=str, help="Exchange pasted http://localhost:8889/?state=...&code=... URL from mobile Chrome")
    parser.add_argument("--run", action="store_true", help="Run idempotent queue processor (`APPROVED_QUEUED_FOR_UPLOAD`)")
    parser.add_argument("--run-after-exchange", action="store_true", help="Immediately run queue processor after --exchange-code")
    parser.add_argument("--apply-thumbnail", type=str, metavar="EPISODE_CODE", help="Apply custom thumbnail after Studio phone verification")
    parser.add_argument("--promote-public", type=str, metavar="EPISODE_CODE", help="Promote verified unlisted video (e.g. EP001) to PUBLIC")
    args = parser.parse_args()

    if args.verify:
        res = verify_queue()
        print(json.dumps(res, indent=2))
        if not res["verified"]:
            raise SystemExit(1)
        return

    if args.auth_url:
        info = create_pkce_authorization_url(REDIRECT_URI)
        print(json.dumps(info, indent=2))
        return

    if args.exchange_code:
        ch = exchange_authorization_code(args.exchange_code, redirect_uri=REDIRECT_URI, token_path=TOKEN_PATH)
        print(json.dumps({"oauth_exchanged": True, "verified_channel": ch}, indent=2))
        if args.run_after_exchange:
            print(json.dumps(process_queue(), indent=2))
        return

    if args.auth_and_run:
        ch = run_dual_stack_oauth_listener()
        print(json.dumps({"oauth_connected": True, "verified_channel": ch}, indent=2))
        print(json.dumps(process_queue(), indent=2))
        return

    if args.apply_thumbnail:
        print(json.dumps(apply_episode_thumbnail(args.apply_thumbnail), indent=2))
        return

    if args.promote_public:
        print(json.dumps(promote_episode_public(args.promote_public), indent=2))
        return

    if args.run:
        print(json.dumps(process_queue(), indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
