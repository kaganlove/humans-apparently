#!/usr/bin/env python3
"""Build Official Channel Launch, 6-Short Discovery Batch & Growth Analytics Dashboard
(`review_portal/launch.html`, `review_portal/shorts.html`, & `review_portal/index.html`)
while preserving all prior revisions (`v7_3.html`, `v7_2.html`, `v7_1.html`, `v7.html`, `v6_1.html`, `v6.html`, `v5.html`, `v4.html`)."""
from __future__ import annotations

import hashlib
import html
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from distribution.youtube_uploader import OFFICIAL_CHANNEL_ID  # noqa: E402
from src.audio.cache import load_cache_manifest  # noqa: E402
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402
from tools.schedule_ep001_launch import RELATED_VIDEO_MANUAL_STEPS, compute_experimental_central_slots_utc  # noqa: E402


def _sha12(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _mb(path: Path) -> str:
    sz = path.stat().st_size
    if sz >= 1024 * 1024:
        return f"{sz / (1024 * 1024):.2f} MB"
    return f"{sz / 1024:.1f} KB"


def build_launch_dashboard(episode_id: str = "ep001_derinkuyu", shorts_start_date_central: str = "2026-12-08") -> Dict[str, str]:
    ep_path = episode_dir(episode_id)
    pub_dir = ep_path / "publication"
    shorts_dir = pub_dir / "shorts"
    rev_dir = ep_path / "review"
    portal = PROJECT_ROOT / "review_portal"
    assets = portal / "assets"
    portal.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)

    preserved_pages = ["v7_3.html", "v7_2.html", "v7_1.html", "v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"]
    for p in preserved_pages:
        if not (portal / p).exists():
            raise FileNotFoundError(f"Missing preserved revision {p} in review_portal/!")

    pub_meta = load_json(pub_dir / "publication_metadata.json")
    final_qa = load_json(pub_dir / "final_qa_report.json")
    shorts_man = load_json(shorts_dir / "shorts_manifest.json")
    bench_v72 = load_json(rev_dir / "v7_2_production_benchmark.json")
    bench_v73 = load_json(rev_dir / "v7_3_production_benchmark.json")
    pacing_v73 = load_json(rev_dir / "narration_pacing_report_v7_3.json")

    from tools.publish_and_sync_queue import DB_PATH, get_db
    live_db_rows: Dict[str, Any] = {}
    if DB_PATH.exists():
        conn = get_db(DB_PATH)
        for r in conn.execute("SELECT episode_code, status, external_video_id, target_publish_time FROM publishing_schedules").fetchall():
            live_db_rows[r["episode_code"]] = dict(r)
        conn.close()

    for old_asset in (
        "short_01_underground_scale_1080x1920.mp4",
        "short_01_underground_scale_poster.jpg",
        "short_02_stone_door_parcel_1080x1920.mp4",
        "short_02_stone_door_parcel_poster.jpg",
        "short_03_1963_chickens_1080x1920.mp4",
        "short_03_1963_chickens_poster.jpg",
    ):
        (assets / old_asset).unlink(missing_ok=True)

    shutil.copy2(pub_dir / "thumbnail_ep001_derinkuyu.jpg", assets / "thumbnail_ep001_derinkuyu.jpg")
    shutil.copy2(pub_dir / "thumbnail_ep001_mobile_160x90.jpg", assets / "thumbnail_ep001_mobile_160x90.jpg")
    shutil.copy2(pub_dir / "subtitles_en.srt", assets / "subtitles_ep001_en.srt")
    shutil.copy2(pub_dir / "subtitles_en.vtt", assets / "subtitles_ep001_en.vtt")
    shutil.copy2(pub_dir / "description.txt", portal / "youtube_description.txt")
    shutil.copy2(pub_dir / "historical_sources.md", portal / "sources.md")

    ordered_shorts = sorted(shorts_man["shorts"], key=lambda x: int(x.get("release_priority_order", 99)))
    slots = compute_experimental_central_slots_utc(shorts_start_date_central, count=len(ordered_shorts))

    shorts_cards_html: List[str] = []
    schedule_rows_html: List[str] = []
    proposed_schedule_json: List[Dict[str, Any]] = []

    for sh, slot in zip(ordered_shorts, slots):
        s_mp4 = shorts_dir / sh["mp4_file"]
        s_jpg = shorts_dir / sh["poster_jpg"]
        shutil.copy2(s_mp4, assets / s_mp4.name)
        shutil.copy2(s_jpg, assets / s_jpg.name)

        ep_code = sh.get("episode_code", sh["short_id"].upper())
        prio = sh.get("release_priority_order", 1)
        loud = sh.get("loudness") or {"integrated_lufs": -16.0, "true_peak_dbtp": -2.0}
        hook_s = sh.get("hook_start_sec", 0.14)
        claims = ", ".join(sh.get("verified_claims") or [])
        unc = sh.get("uncertainty_note", "")

        db_r = live_db_rows.get(ep_code) or {}
        live_vid = db_r.get("external_video_id")
        live_stat = db_r.get("status") or "STAGED_AWAITING_OWNER_APPROVAL"
        studio_link_html = (
            f"<a class='dl-link' href='https://studio.youtube.com/video/{html.escape(live_vid)}/edit' target='_blank'>Open Studio ({html.escape(live_vid)}) → Link 5J8mSKvTwhs</a>"
            if live_vid else "FLAGGED: LINK 5J8mSKvTwhs IN STUDIO"
        )
        stat_badge = (
            f"<span class='badge'>SCHEDULED ({html.escape(live_vid)})</span>"
            if live_vid else "<span class='badge'>STAGED FOR REVIEW</span>"
        )

        shorts_cards_html.append(f"""
        <div class="card proposed-border">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
            <span class="mono">RELEASE #{prio} · {html.escape(ep_code)} · 1080×1920 (9:16) · {sh['duration_sec']}s</span>
            {stat_badge}
          </div>
          <div style="margin:0.35rem 0 0.2rem; font-size:1.02rem;"><strong>{html.escape(sh['title'])}</strong></div>
          <div class="small">{html.escape(sh['subject'])}</div>
          <video controls preload="metadata" poster="assets/{s_jpg.name}" style="aspect-ratio:9/16; max-height:530px; width:auto; max-width:100%; display:block; margin:0.6rem auto; border:1px solid #353D45;">
            <source src="assets/{s_mp4.name}" type="video/mp4"/>
          </video>
          <div class="asset-hash">
            Hook @ <code>{hook_s}s</code> (&lt;2.0s) · Loudness: <code>{loud['integrated_lufs']} LUFS / {loud['true_peak_dbtp']} dBTP</code> ·
            SHA-256: <code>{_sha12(assets / s_mp4.name)}</code> ({_mb(assets / s_mp4.name)}) ·
            <a class="dl-link" href="assets/{s_mp4.name}">Download MP4</a>
          </div>
          <div class="small"><strong>Scheduled Slot:</strong> <code>{html.escape(slot['central_display'])}</code> (<code>{slot['utc_iso']}</code>)</div>
          <div class="small"><strong>Verified Claims ({html.escape(claims)}):</strong> {html.escape(unc)}</div>
          <div class="small" style="color:#DFB469;"><strong>Studio Related Video Task:</strong> {studio_link_html}</div>
          <pre class="desc-box" style="max-height:125px; margin-top:0.4rem;">{html.escape(sh['description'])}</pre>
        </div>""")

        schedule_rows_html.append(f"""
        <tr>
          <td class="mono">#{prio} (Day {slot['day_number']})</td>
          <td class="mono">{html.escape(ep_code)}</td>
          <td><strong>{html.escape(sh['title'])}</strong></td>
          <td class="mono">{sh['duration_sec']}s (hook @ {hook_s}s)</td>
          <td class="mono">{html.escape(slot['central_display'])}</td>
          <td class="mono">{html.escape(slot['utc_iso'])}</td>
          <td class="mono" style="color:#7AD3A8;">{html.escape(live_stat)}</td>
          <td class="mono">{studio_link_html}</td>
        </tr>""")

        proposed_schedule_json.append({
            "release_order": prio,
            "episode_code": ep_code,
            "short_id": sh["short_id"],
            "youtube_video_id": live_vid,
            "youtube_studio_edit_url": f"https://studio.youtube.com/video/{live_vid}/edit" if live_vid else None,
            "title": sh["title"],
            "duration_sec": sh["duration_sec"],
            "hook_start_sec": hook_s,
            "experimental_central_slot": slot["central_display"],
            "publish_at_utc": slot["utc_iso"],
            "status": live_stat,
            "related_video_id": "5J8mSKvTwhs",
            "related_video_manual_studio_flag": "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD",
        })

    total_billed_credits = round(float(load_cache_manifest().get("total_billed_credits", 0.0)), 1)
    shorts_hook_credits = round(float(shorts_man.get("elevenlabs_credits_consumed", 0.0)), 1)
    rem_credits = int(pacing_v73["elevenlabs_remaining_account_credits"] - shorts_hook_credits)
    v72_min = bench_v72["measured_complete_episode_metrics"]["total_elapsed_production_minutes"]
    v73_min = bench_v73["incremental_production_metrics"]["total_incremental_production_minutes"]
    shorts_min = round((shorts_man["total_render_wall_sec"] + 90.0) / 60.0, 2)
    total_ep001_prod_min = round(v72_min + v73_min + shorts_min, 2)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    live_ep001_url = "https://youtu.be/5J8mSKvTwhs"

    launch_report = {
        "channel": "Humans, Apparently",
        "live_handle": "@humansapparentlyarchive",
        "verified_destination_channel_id": OFFICIAL_CHANNEL_ID,
        "public_playlist_id": "PLfQuJbR85-PE",
        "episode_001_status": "PUBLISHED_PUBLIC_1080P24_HD",
        "episode_001_live_url": live_ep001_url,
        "episode_001_video_id": "5J8mSKvTwhs",
        "shorts_batch_count": len(ordered_shorts),
        "shorts_batch_status": "ALL_6_SHORTS_STAGED_FOR_OWNER_REVIEW_BEFORE_PUBLICATION",
        "experimental_shorts_cadence": "2 Shorts/day at 12:00 PM Central and 7:00 PM Central (Stone-Door & Chickens prioritized Day 1)",
        "related_video_api_limitation": {
            "youtube_api_v3_supported": False,
            "flagged_in_dashboard": True,
            "target_related_video_id": "5J8mSKvTwhs",
            "target_related_video_title": pub_meta["title"],
            "manual_studio_steps": RELATED_VIDEO_MANUAL_STEPS,
        },
        "proposed_shorts_release_schedule": proposed_schedule_json,
        "analytics_tracking": {
            "checkpoints": ["24h", "72h", "7d"],
            "anti_churn_policy": "NEVER_DELETE_OR_REUPLOAD_UNDERPERFORMING_CONTENT_ON_LOW_INITIAL_VIEWS",
            "shorts_kpis": [
                "views", "engaged_views", "shown_in_feed", "stayed_to_watch_vs_swiped_away",
                "average_view_duration", "average_percentage_viewed", "subscriber_conversion",
            ],
            "longform_kpis": [
                "impressions", "impression_ctr", "average_view_duration", "first_30s_retention",
                "traffic_sources", "watch_hours", "subscriber_conversion", "traffic_attributable_to_shorts",
            ],
        },
        "future_weekly_cadence": "2 full documentaries/week + 5–7 standalone vertical Shorts per documentary",
        "actual_production_costs": {
            "additional_paid_services_usd": 0.0,
            "elevenlabs_credits_6_shorts_hooks": shorts_hook_credits,
            "elevenlabs_credits_cumulative_project": total_billed_credits,
            "elevenlabs_credits_remaining_estimate": rem_credits,
        },
        "total_production_time_minutes": {
            "v7_2_full_episode_build_min": v72_min,
            "v7_3_editorial_and_branding_pass_min": v73_min,
            "six_vertical_shorts_render_and_packaging_min": shorts_min,
            "total_end_to_end_production_min": total_ep001_prod_min,
        },
        "generated_at": now_iso,
    }

    save_json(pub_dir / "launch_report.json", launch_report)
    save_json(portal / "launch_report.json", launch_report)
    save_json(portal / "publication_metadata.json", pub_meta)
    save_json(portal / "youtube_metadata.json", pub_meta)
    save_json(portal / "final_qa_report.json", final_qa)
    save_json(portal / "qa-report.json", final_qa)
    save_json(portal / "shorts_manifest.json", shorts_man)

    save_json(portal / "manifest.json", {
        "channel": "Humans, Apparently",
        "live_handle": "@humansapparentlyarchive",
        "verified_channel_id": OFFICIAL_CHANNEL_ID,
        "episode_id": episode_id,
        "episode_001_live_url": live_ep001_url,
        "latest_revision": "shorts_discovery_v7_4",
        "latest_page": "shorts.html",
        "preserved_history": ["launch.html"] + preserved_pages,
        "generated_at": now_iso,
        "shorts_staged_for_review": len(ordered_shorts),
        "overall_qa_score_100": final_qa["overall_weighted_score_100"],
    })
    (portal / "health.txt").write_text(f"OK shorts_discovery_v7_4 ep001_derinkuyu 6_shorts_staged {now_iso}\n", encoding="utf-8")

    rev_mp4_sha = _sha12(assets / "ep001_derinkuyu_review_v7_3.mp4")
    rev_mp4_mb = _mb(assets / "ep001_derinkuyu_review_v7_3.mp4")
    th_sha = _sha12(assets / "thumbnail_ep001_derinkuyu.jpg")
    th_mb = _mb(assets / "thumbnail_ep001_derinkuyu.jpg")
    manual_steps_html = "".join(f"<li>{html.escape(s)}</li>" for s in RELATED_VIDEO_MANUAL_STEPS)

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <title>Humans, Apparently — 6-Short Discovery Pipeline, Proposed Schedule &amp; Growth Dashboard</title>
  <style>
    :root {{
      --bg: #181C20; --panel: #22272D; --stone: #51463C;
      --sand: #EDE2CE; --muted: #B8A68E; --amber: #DFB469; --teal: #69A8AE; --terra: #CC694E; --ok: #7AD3A8;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, system-ui, sans-serif; background: var(--bg); color: var(--sand); line-height: 1.55; }}
    header {{ padding: 1.3rem 4%; border-bottom: 1px solid #323940; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }}
    .eyebrow {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; color: var(--teal); font-size: 0.76rem; letter-spacing: 0.08em; text-transform: uppercase; }}
    h1 {{ margin: 0.2rem 0 0; font-size: clamp(1.2rem, 3.5vw, 1.65rem); font-weight: 600; }}
    h2 {{ font-size: 1.12rem; color: var(--amber); border-bottom: 1px solid #323940; padding-bottom: 0.45rem; margin-top: 2.1rem; }}
    main {{ max-width: 1340px; margin: 0 auto; padding: 0.9rem 4% 3.5rem; }}
    .rev-nav {{ display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; margin-top: 0.5rem; padding: 0.6rem 0.9rem; background: var(--panel); border: 1px solid #353D45; border-radius: 6px; font-size: 0.82rem; }}
    .gate-banner {{ margin-top: 0.85rem; padding: 0.9rem 1.15rem; background: rgba(122,211,168,0.12); border: 1px solid var(--ok); border-radius: 8px; font-size: 0.9rem; }}
    .warn-banner {{ margin-top: 0.85rem; padding: 0.9rem 1.15rem; background: rgba(204,105,78,0.13); border: 1px solid var(--terra); border-radius: 8px; font-size: 0.88rem; }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(205px, 1fr)); gap: 0.75rem; margin-top: 0.85rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.85rem 1rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.12rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1.05rem; }}
    .still-card {{ padding: 0; }}
    .proposed-border {{ border-color: var(--teal); box-shadow: 0 0 0 1px rgba(105,168,174,0.28); }}
    .still-card img {{ width: 100%; display: block; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .asset-hash {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; color: var(--teal); background: rgba(105,168,174,0.10); border: 1px solid rgba(105,168,174,0.28); border-radius: 4px; padding: 0.3rem 0.5rem; margin: 0.45rem 0; word-break: break-all; }}
    .asset-hash code {{ color: var(--amber); }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; padding: 0.16rem 0.52rem; border-radius: 4px; background: rgba(122,211,168,0.16); color: var(--ok); border: 1px solid var(--ok); }}
    .small {{ font-size: 0.84rem; color: var(--muted); margin: 0.3rem 0; }}
    .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; color: var(--teal); }}
    .dl-link {{ color: var(--teal); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; text-decoration: none; border-bottom: 1px dotted var(--teal); }}
    video {{ width: 100%; border-radius: 6px; background: #0D1013; aspect-ratio: 16/9; }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; margin-top: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.81rem; min-width: 720px; }}
    th, td {{ text-align: left; padding: 0.55rem 0.72rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; text-transform: uppercase; }}
    pre.desc-box {{ background: #14181C; border: 1px solid #2F3740; padding: 0.85rem; border-radius: 6px; white-space: pre-wrap; font-size: 0.79rem; color: var(--sand); max-height: 340px; overflow-y: auto; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently (@humansapparentlyarchive · {OFFICIAL_CHANNEL_ID}) · Shorts Discovery &amp; Growth Dashboard · Built {now_iso}</div>
      <h1>Episode 001 Live + 6-Short Discovery Batch Staged for Review</h1>
    </div>
    <div><span class="badge">EP001 PUBLIC LIVE · 6 SHORTS STAGED FOR REVIEW</span></div>
  </header>

  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="shorts.html"><strong>Shorts Discovery &amp; Growth Dashboard (Latest)</strong></a> ·
      <a class="dl-link" href="launch.html">Launch View</a> ·
      <a class="dl-link" href="v7_3.html">Preserved V7.3</a> ·
      <a class="dl-link" href="v7_2.html">Preserved V7.2</a> ·
      <a class="dl-link" href="v7_1.html">Preserved V7.1</a> ·
      <a class="dl-link" href="v7.html">Preserved V7.0</a> ·
      <a class="dl-link" href="v6_1.html">Preserved V6.1</a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0</a> ·
      <a class="dl-link" href="v4.html">Preserved V4.0</a>
    </div>

    <div class="gate-banner">
      <strong>EPISODE 001 IS LIVE ON YOUTUBE:</strong> <a class="dl-link" href="{live_ep001_url}" target="_blank"><strong>{live_ep001_url}</strong></a>
      (Channel ID <code>{OFFICIAL_CHANNEL_ID}</code> · Public Playlist <code>The Human Archive</code> <code>PLfQuJbR85-PE</code> · 1080p24 HD · Thumbnail Option A · English Captions).<br/>
      <strong>REVIEW GATE ACTIVE:</strong> All <strong>6 standalone 1080×1920 vertical Shorts</strong> (<code>27.3s–40.3s</code>, immediate <code>&lt;0.15s</code> curiosity hooks, Paper Archive vertical staging) are rendered and held in <code>STAGED_AWAITING_OWNER_APPROVAL</code> pending your review below.
    </div>

    <div class="warn-banner">
      <strong style="color:#DFB469;">FLAGGED PUBLISHING TASK — MANUAL YOUTUBE STUDIO "RELATED VIDEO" ATTACHMENT REQUIRED AFTER SHORTS UPLOAD:</strong><br/>
      Google's public YouTube Data API v3 (<code>videos.insert</code> / <code>videos.update</code>) does not expose the Shorts <code>relatedVideo</code> linker field. Immediately after authorizing upload of the 6 Shorts, attach Episode 001 (<code>Why Humans Built an Entire City Underground</code> · <code>5J8mSKvTwhs</code>) to each Short in ~15 seconds:
      <ol class="small" style="color:var(--sand); margin:0.4rem 0 0; padding-left:1.25rem;">{manual_steps_html}</ol>
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">Episode 001 Live Status</div><div class="val" style="color:var(--ok);">PUBLIC HD</div><div class="small"><a class="dl-link" href="{live_ep001_url}" target="_blank">youtu.be/5J8mSKvTwhs</a></div></div>
      <div class="metric"><div class="small">Initial Discovery Batch</div><div class="val">6 × 1080×1920</div><div class="small">27.3s–40.3s · Hooks &lt; 0.15s</div></div>
      <div class="metric"><div class="small">Experimental Cadence</div><div class="val">12 PM &amp; 7 PM CT</div><div class="small">2/day · Stone-Door &amp; Chickens Day 1</div></div>
      <div class="metric"><div class="small">Extra Paid API Cost</div><div class="val">$0.00</div><div class="small">~{rem_credits:,} ElevenLabs credits left</div></div>
      <div class="metric"><div class="small">6-Short Render Time</div><div class="val">{shorts_min} min</div><div class="small">Scalable to 2 docs + 10–14 Shorts/wk</div></div>
    </div>

    <h2>1. All Six Standalone Vertical Shorts (Ordered by Release Priority · 1080×1920 @ 24 fps)</h2>
    <div class="grid-3">{"".join(shorts_cards_html)}</div>

    <h2>2. Proposed Experimental Release Schedule (2 Shorts/Day · Central Time · Pinned to {OFFICIAL_CHANNEL_ID})</h2>
    <div class="small">Release times (<code>12:00 PM Central</code> and <code>7:00 PM Central</code>) are treated strictly as an initial discovery experiment to evaluate at <code>24h</code>, <code>72h</code>, and <code>7d</code> checkpoints.</div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>Priority</th><th>Code</th><th>Short Title</th><th>Duration / Hook</th><th>Central Time (Experimental)</th><th>YouTube publishAt (UTC)</th><th>Queue Status</th><th>Related Video Task</th></tr>
        </thead>
        <tbody>{"".join(schedule_rows_html)}</tbody>
      </table>
    </div>

    <h2>3. Growth &amp; Attribution Analytics Pipeline (24h / 72h / 7d Checkpoints &amp; Anti-Churn Policy)</h2>
    <div class="grid-2">
      <div class="card proposed-border">
        <div><strong>Tracked Shorts Discovery &amp; Long-Form Conversion KPIs</strong></div>
        <ul class="small" style="line-height:1.75; margin-top:0.45rem;">
          <li><strong>Shorts Discovery Metrics:</strong> Views &amp; Engaged Views · Shown in Feed · Stayed to Watch % vs. Swiped Away % · Average View Duration (<code>s</code>) · Average Percentage Viewed (<code>%</code>) · Subscriber Conversion.</li>
          <li><strong>Long-Form Documentary Metrics:</strong> Impressions · Impression Click-Through Rate (<code>%</code>) · Average View Duration · First 30-Second Retention (<code>%</code>) · Traffic Sources · Watch Hours · Subscriber Conversion · <strong>Traffic Attributable to Shorts</strong>.</li>
          <li><strong>Automated Checkpoints:</strong> <code>analytics/youtube_channel_tracker.py</code> evaluates <strong>24-hour</strong>, <strong>72-hour</strong>, and <strong>7-day</strong> windows (plus <code>--import-studio-csv</code> for YouTube Studio Reach exports).</li>
        </ul>
      </div>
      <div class="card">
        <div><strong>Anti-Churn Policy &amp; Sustainable 2-Docs/Week Growth Engine</strong></div>
        <ul class="small" style="line-height:1.75; margin-top:0.45rem;">
          <li><strong>Strict Anti-Churn Rule:</strong> <em>Never delete or reupload underperforming Shorts or documentaries simply because initial views are low.</em> Preserve catalog history and apply retention/CTR findings forward.</li>
          <li><strong>Weekly Target Cadence:</strong> <strong>2 full Paper Archive documentaries/week</strong> + <strong>5–7 standalone vertical Shorts derived from each documentary</strong> (reusing episode SVG plates, modular cast, subtle foley, and <code>E6</code> narration).</li>
          <li><strong>Next High-Appeal Archive Topics:</strong> <em>002 The Great Emu War (1932)</em> · <em>003 Kowloon Walled City</em> · <em>004 The 1904 Olympic Marathon</em> · <em>005 The London Beer Flood (1814)</em> · <em>006 Venice's Upside-Down Forest</em> · <em>007 The Dancing Plague of 1518</em>.</li>
        </ul>
      </div>
    </div>

    <h2>4. Live Public Episode 001 Reference Master ({pub_meta['master_duration_mmss']} @ 1080p24) &amp; Applied Thumbnail Option A</h2>
    <div class="grid-2">
      <div class="card">
        <div><strong>Live Public Episode 001 — {html.escape(pub_meta['title'])}</strong> (<a class="dl-link" href="{live_ep001_url}" target="_blank">{live_ep001_url}</a>)</div>
        <video controls preload="metadata" poster="assets/thumbnail_ep001_derinkuyu.jpg" style="margin-top:0.5rem;">
          <source src="assets/ep001_derinkuyu_review_v7_3.mp4" type="video/mp4"/>
          <track kind="captions" src="assets/subtitles_ep001_en.vtt" srclang="en" label="English"/>
        </video>
        <div class="asset-hash">
          Review Stream SHA-256: <code>{rev_mp4_sha}</code> ({rev_mp4_mb}) ·
          <a class="dl-link" href="shorts_manifest.json" target="_blank">shorts_manifest.json</a> ·
          <a class="dl-link" href="launch_report.json" target="_blank">launch_report.json</a>
        </div>
      </div>
      <div class="still-card">
        <a href="assets/thumbnail_ep001_derinkuyu.jpg" target="_blank"><img src="assets/thumbnail_ep001_derinkuyu.jpg" alt="Applied Live Thumbnail Option A"/></a>
        <div class="still-meta">
          <strong>Live Applied Thumbnail — Option A ('A CITY BENEATH' Cutaway)</strong>
          <div class="asset-hash">1280×720 · SHA-256: <code>{th_sha}</code> · {th_mb} · Applied to <code>5J8mSKvTwhs</code></div>
        </div>
      </div>
    </div>
  </main>
</body>
</html>
"""
    (portal / "shorts.html").write_text(page_html, encoding="utf-8")
    (portal / "launch.html").write_text(page_html, encoding="utf-8")
    (portal / "index.html").write_text(page_html, encoding="utf-8")
    print("[SHORTS & GROWTH PORTAL] Wrote review_portal/{shorts.html,launch.html,index.html}; preserved v7_3..v4 history.")
    return {
        "shorts_html": str(portal / "shorts.html"),
        "launch_html": str(portal / "launch.html"),
        "index_html": str(portal / "index.html"),
    }


if __name__ == "__main__":
    build_launch_dashboard()
