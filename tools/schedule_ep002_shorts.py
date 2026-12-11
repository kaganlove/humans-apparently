"""Schedule Archive Entry 002 Shorts (Ep001 cadence: 7 PM & 9 PM Central, starting the evening after the episode).

Usage: .venv/bin/python tools/schedule_ep002_shorts.py <EP002_VIDEO_ID>
Rewrites EP002_S01..S08 packages with the live documentary link + related-video manual steps,
then sets their DB rows to APPROVED_QUEUED_FOR_UPLOAD at the slot times. Run the queue afterwards:
    .venv/bin/python tools/publish_and_sync_queue.py --run
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGES_DIR = PROJECT_ROOT / "renders" / "packages"
DB_PATH = PROJECT_ROOT / "data" / "humans_apparently.db"
EP_TITLE = "Australia Went to War With Birds. It Didn't Go Well."

# Dec 12–15 2026, 7:00 PM & 9:00 PM CST (UTC-6)
SLOTS = [
    ("2026-12-13T01:00:00Z", "2026-12-12 7:00 PM Central (CST)"),
    ("2026-12-13T03:00:00Z", "2026-12-12 9:00 PM Central (CST)"),
    ("2026-12-14T01:00:00Z", "2026-12-13 7:00 PM Central (CST)"),
    ("2026-12-14T03:00:00Z", "2026-12-13 9:00 PM Central (CST)"),
    ("2026-12-15T01:00:00Z", "2026-12-14 7:00 PM Central (CST)"),
    ("2026-12-15T03:00:00Z", "2026-12-14 9:00 PM Central (CST)"),
    ("2026-12-16T01:00:00Z", "2026-12-15 7:00 PM Central (CST)"),
    ("2026-12-16T03:00:00Z", "2026-12-15 9:00 PM Central (CST)"),
]


def main(video_id: str) -> None:
    url = f"https://youtu.be/{video_id}"
    conn = sqlite3.connect(DB_PATH)
    for i, (utc, central) in enumerate(SLOTS, start=1):
        code = f"EP002_S0{i}"
        p = PACKAGES_DIR / f"{code}_package.json"
        pkg = json.loads(p.read_text(encoding="utf-8"))
        pkg["description"] = (
            f"{pkg['title']}\n\n"
            f"Watch the full documentary — Archive Entry 002: {EP_TITLE} ({url})\n\n"
            "Illustrated historical reconstruction · AI-assisted narration & animation.\n"
            "Humanity remains under observation."
        )
        pkg.update({
            "release_priority_order": i,
            "experimental_central_slot": central,
            "target_publish_time_utc": utc,
            "related_video_id": video_id,
            "related_video_title": EP_TITLE,
            "related_video_url": url,
            "related_video_api_supported": False,
            "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
            "related_video_manual_steps": [
                "1. Open YouTube Studio (https://studio.youtube.com) on channel 'Humans, Apparently' (@humansapparentlyarchive).",
                "2. Click Content -> Shorts -> click the scheduled Short to open Video details.",
                "3. In the right-hand column under 'Related video', click the pencil icon.",
                f"4. Select '{EP_TITLE}' (ID: {video_id}) and click Save.",
            ],
            "wait_for_hd": False,
        })
        p.write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        meta = {
            "package_json_path": f"renders/packages/{code}_package.json",
            "title": pkg["title"],
            "revision": "v2",
            "release_priority_order": i,
            "experimental_central_slot": central,
            "expected_channel_id": pkg["expected_channel_id"],
            "related_video_id": video_id,
            "related_video_title": EP_TITLE,
            "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
        }
        conn.execute(
            "UPDATE publishing_schedules SET target_publish_time=?, status='APPROVED_QUEUED_FOR_UPLOAD', "
            "metadata_json=?, error_log=NULL WHERE episode_code=? AND status IN "
            "('STAGED_AWAITING_OWNER_APPROVAL','APPROVED_QUEUED_FOR_UPLOAD')",
            (utc, json.dumps(meta), code),
        )
        print(code, utc, central, pkg["title"])
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main(sys.argv[1])
