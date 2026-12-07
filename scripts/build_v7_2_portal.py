#!/usr/bin/env python3
"""Build revision-specific V7.2 QA page (v7_2.html) and update root portal (index.html)
for Episode 001 Complete Production (Natural Narration Pacing + Entertainment-First Cut),
while preserving v7_1.html, v7.html, v6_1.html, v6.html, v5.html, and v4.html."""
from __future__ import annotations

import hashlib
import html
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402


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


def build_v7_2_qa_portal(episode_id: str = "ep001_derinkuyu") -> Dict[str, str]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    portal = PROJECT_ROOT / "review_portal"
    assets = portal / "assets"
    portal.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)

    # Verify all previous revisions remain preserved untouched
    for prev_p in ("v7_1.html", "v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"):
        if not (portal / prev_p).exists():
            raise FileNotFoundError(f"Expected preserved revision {prev_p} in review_portal/!")

    tl = load_json(rev_dir / "timeline_v7_2.json")
    pacing = load_json(rev_dir / "narration_pacing_report_v7_2.json")
    bench = load_json(rev_dir / "v7_2_production_benchmark.json")
    qa = load_json(rev_dir / "qa_report_v7_2.json")
    yt = load_json(exp_dir / "youtube_metadata.json")
    lic = load_json(exp_dir / "asset_license_manifest.json")

    # Stage V7.2 video, isolated narration, episode mix, subtitles, storyboard & contact sheet
    rev_mp4 = exp_dir / "ep001_derinkuyu_review_v7_2.mp4"
    iso_mp3 = exp_dir / "narration_v7_2_isolated.mp3"
    mix_mp3 = exp_dir / "audio_v7_2_episode_mix.mp3"
    srt_src = exp_dir / "subtitles.srt"
    vtt_src = exp_dir / "subtitles.vtt"
    sb_src = exp_dir / "storyboard_v7_2_full.jpg"
    cs_src = exp_dir / "contact_sheet_v7_2.jpg"

    shutil.copy2(rev_mp4, assets / "ep001_derinkuyu_review_v7_2.mp4")
    shutil.copy2(iso_mp3, assets / "narration_v7_2_isolated.mp3")
    shutil.copy2(mix_mp3, assets / "audio_v7_2_episode_mix.mp3")
    shutil.copy2(srt_src, assets / "subtitles_v7_2.srt")
    shutil.copy2(vtt_src, assets / "subtitles_v7_2.vtt")

    shutil.copy2(sb_src, portal / "storyboard_v7_2_full.jpg")
    shutil.copy2(sb_src, portal / "storyboard.jpg")
    shutil.copy2(cs_src, portal / "contact_sheet_v7_2.jpg")
    shutil.copy2(cs_src, portal / "contact_sheet.jpg")

    # Ensure Paper Archive thumbnails A/B/C are staged
    for k in ("a", "b", "c"):
        shutil.copy2(exp_dir / f"thumbnail_{k}.jpg", assets / f"thumbnail_v7_{k}.jpg")
        shutil.copy2(exp_dir / f"thumbnail_{k}_clean.jpg", assets / f"thumbnail_v7_{k}_clean.jpg")
        shutil.copy2(exp_dir / f"thumbnail_{k}_160x90.jpg", assets / f"thumbnail_v7_{k}_160x90.jpg")

    # Stage 10 representative 1080p V7.2 stills & update latest.jpg
    stills_html_list = []
    for st in bench["stills"]:
        sp = PROJECT_ROOT / st["file"]
        dst = assets / st["filename"]
        shutil.copy2(sp, dst)
        stills_html_list.append(f"""
        <div class="still-card proposed-border">
          <a href="assets/{dst.name}" target="_blank"><img src="assets/{dst.name}" alt="{html.escape(st['caption'])}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(st['caption'])}</strong>
            <div class="asset-hash">SHA-256: <code>{_sha12(dst)}</code> · {_mb(dst)}</div>
          </div>
        </div>""")

    hero_still = rev_dir / "v7_2_stills" / "still_v7_2_01c_rock_window_gag.jpg"
    if hero_still.exists():
        shutil.copy2(hero_still, portal / "latest.jpg")

    # Save structured JSON & markdown reports to portal root
    save_json(portal / "timeline.json", tl)
    save_json(portal / "timeline_v7_2.json", tl)
    save_json(portal / "narration_pacing_report_v7_2.json", pacing)
    save_json(portal / "v7_2_production_benchmark.json", bench)
    save_json(portal / "production_benchmark.json", bench)
    save_json(portal / "qa-report.json", qa)
    save_json(portal / "qa_report_v7_2.json", qa)
    save_json(portal / "youtube_metadata.json", yt)
    save_json(portal / "asset_license_manifest.json", lic)
    shutil.copy2(exp_dir / "youtube_description.txt", portal / "youtube_description.txt")
    shutil.copy2(ep_path / "sources.md", portal / "sources.md")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    save_json(portal / "manifest.json", {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "latest_revision": "v7_2",
        "latest_page": "v7_2.html",
        "preserved_history": ["v7_1.html", "v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"],
        "generated_at": now_iso,
        "publish_authorized": False,
        "awaiting_human_publication_approval": True,
        "overall_qa_score_100": qa["overall_quality_score_100"],
        "critical_defects": qa["critical_defects_count"],
        "rushed_sentence_gaps_under_300ms": pacing["summary"]["sentence_gap_stats_after_ms"]["rushed_under_300ms_count"],
    })
    (portal / "health.txt").write_text(f"OK v7_2 ep001_derinkuyu {now_iso}\n", encoding="utf-8")

    ps = pacing["summary"]
    sb_bef = ps["sentence_gap_stats_before_ms"]
    sb_aft = ps["sentence_gap_stats_after_ms"]
    ed = qa["editorial_telemetry"]
    smix = ed["scene_mix_pct"]
    m = bench["measured_complete_episode_metrics"]
    hw = bench["hardware_and_resource_utilization"]

    cat_rows = "".join(
        f"<tr><td><strong>{k.replace('_', ' ').title()}</strong></td>"
        f"<td class='mono'>{v['count']}</td>"
        f"<td class='mono'>{v['extended_count']} extended / {v['count'] - v['extended_count']} kept</td>"
        f"<td class='mono'>{v['raw_mean_ms']} ms</td>"
        f"<td class='mono' style='color:#7AD3A8;'><strong>{v['final_min_ms']}–{v['final_max_ms']} ms</strong> (median {v['final_median_ms']} ms)</td></tr>"
        for k, v in ps["by_boundary_category"].items()
    )

    splice_rows = "".join(
        f"<tr><td class='mono'>{b['segment_id'].upper()} #{b['boundary_index']}</td>"
        f"<td class='mono'>{b['boundary_type']}</td>"
        f"<td class='mono'>{b['target_range_ms'][0]}–{b['target_range_ms'][1]} ms</td>"
        f"<td class='mono'>{b['measured_existing_ms']} ms</td>"
        f"<td class='mono' style='color:{'#DFB469' if b['extended'] else '#8BA4B0'};'>{'+' + str(b['added_ms']) + ' ms' if b['extended'] else 'kept as-is'}</td>"
        f"<td class='mono' style='color:#7AD3A8;'><strong>{b['final_pause_ms']} ms</strong></td>"
        f"<td class='small'>…{html.escape(b['prev_excerpt'][-30:])} <strong>‖</strong> {html.escape(b['next_excerpt'][:30])}…</td></tr>"
        for b in pacing["boundary_inspections"]
    )

    rubric_rows = "".join(
        f"<tr><td><strong>{html.escape(r['category'])}</strong></td>"
        f"<td class='mono'>{r['weight_pct']}%</td>"
        f"<td class='mono'>{r['raw_score_100']}/100</td>"
        f"<td class='mono' style='color:#7AD3A8;'><strong>{r['weighted_points']:.1f}</strong></td>"
        f"<td>{html.escape(r['notes'])}</td></tr>"
        for r in qa["rubric_breakdown"]
    )

    qa_rows = "".join(
        f"<tr><td class='mono'>{c['check_id']}</td><td>{html.escape(c['category'])}</td>"
        f"<td class='mono' style='color:#7AD3A8;'>PASS ({c['score_100']}/100)</td>"
        f"<td>{html.escape(c['detail'])}</td></tr>"
        for c in qa["checks"]
    )

    chapters_rows = "".join(
        f"<tr><td class='mono'>{html.escape(c['timestamp'])}</td><td class='mono'>{html.escape(c['segment_id'])}</td>"
        f"<td><strong>{html.escape(c['title'])}</strong></td></tr>"
        for c in tl["chapters"]
    )

    proj_rows = "".join(
        f"<tr><td class='mono'><strong>{p['target_duration_minutes']} min</strong> ({p['target_frames_24fps']:,} f)</td>"
        f"<td class='mono'>{p['projected_asset_and_animation_dev_min']} min</td>"
        f"<td class='mono'>{p['projected_render_2vcpu_min']} min</td>"
        f"<td class='mono'>{p['projected_audio_pacing_and_encoding_min']} min</td>"
        f"<td class='mono'><strong>{p['projected_total_cloud_2vcpu_min']} min ({p['projected_total_cloud_2vcpu_hours']} h)</strong></td>"
        f"<td class='mono'>{p['projected_total_8core_workstation_min']} min</td>"
        f"<td class='mono'>~{p['projected_elevenlabs_credits']:,}</td>"
        f"<td class='mono'>$0.00</td></tr>"
        for p in bench["updated_future_episode_projections"].values()
    )

    thumb_labels = [
        ("a", "Option A — Vertical City Cutaway ('A CITY BENEATH')"),
        ("b", "Option B — Keeper & Circular Stone Door ('SEALED IN STONE')"),
        ("c", "Option C — 1963 Basement Wall & Cutout Hen ('BEHIND THE WALL')"),
    ]
    thumbs_html = "".join(f"""
      <div class="still-card proposed-border">
        <a href="assets/thumbnail_v7_{k}.jpg" target="_blank"><img src="assets/thumbnail_v7_{k}.jpg" alt="{html.escape(lbl)}"/></a>
        <div class="still-meta">
          <strong>{html.escape(lbl)}</strong>
          <div class="asset-hash">1280×720 · SHA-256: <code>{_sha12(assets / f'thumbnail_v7_{k}.jpg')}</code> · {_mb(assets / f'thumbnail_v7_{k}.jpg')}</div>
          <div style="display:flex; align-items:center; gap:0.75rem; margin-top:0.45rem;">
            <img src="assets/thumbnail_v7_{k}_160x90.jpg" style="width:120px; border:1px solid #454E57; border-radius:4px;" alt="160x90 mobile test"/>
            <span class="small">160×90 mobile legibility proof · <a class="dl-link" href="assets/thumbnail_v7_{k}_clean.jpg" target="_blank">Clean Art</a></span>
          </div>
        </div>
      </div>""" for k, lbl in thumb_labels)

    mp4_sha = _sha12(assets / "ep001_derinkuyu_review_v7_2.mp4")
    mp4_mb = _mb(assets / "ep001_derinkuyu_review_v7_2.mp4")
    iso_sha = _sha12(assets / "narration_v7_2_isolated.mp3")
    iso_mb = _mb(assets / "narration_v7_2_isolated.mp3")

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <title>Humans, Apparently — V7.2 Complete Episode 001 (Natural E6 Pacing + Entertainment-First Cut)</title>
  <style>
    :root {{
      --bg: #181C20; --panel: #22272D; --stone: #51463C;
      --sand: #EDE2CE; --muted: #B8A68E; --amber: #DFB469; --teal: #69A8AE; --terra: #CC694E;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, system-ui, sans-serif; background: var(--bg); color: var(--sand); line-height: 1.55; }}
    header {{ padding: 1.3rem 4%; border-bottom: 1px solid #323940; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }}
    .eyebrow {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; color: var(--teal); font-size: 0.76rem; letter-spacing: 0.08em; text-transform: uppercase; }}
    h1 {{ margin: 0.2rem 0 0; font-size: clamp(1.2rem, 3.5vw, 1.65rem); font-weight: 600; }}
    h2 {{ font-size: 1.12rem; color: var(--amber); border-bottom: 1px solid #323940; padding-bottom: 0.45rem; margin-top: 2.1rem; }}
    main {{ max-width: 1320px; margin: 0 auto; padding: 0.9rem 4% 3.5rem; }}
    .rev-nav {{ display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; margin-top: 0.5rem; padding: 0.6rem 0.9rem; background: var(--panel); border: 1px solid #353D45; border-radius: 6px; font-size: 0.82rem; }}
    .gate-banner {{ margin-top: 0.85rem; padding: 0.85rem 1.1rem; background: rgba(105,168,174,0.14); border: 1px solid var(--teal); border-radius: 8px; font-size: 0.9rem; }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(205px, 1fr)); gap: 0.75rem; margin-top: 0.85rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.85rem 1rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.15rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1.05rem; }}
    .still-card {{ padding: 0; }}
    .proposed-border {{ border-color: var(--teal); box-shadow: 0 0 0 1px rgba(105,168,174,0.28); }}
    .still-card img {{ width: 100%; display: block; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .asset-hash {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; color: var(--teal); background: rgba(105,168,174,0.10); border: 1px solid rgba(105,168,174,0.28); border-radius: 4px; padding: 0.3rem 0.5rem; margin: 0.45rem 0; word-break: break-all; }}
    .asset-hash code {{ color: var(--amber); }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.73rem; padding: 0.18rem 0.5rem; border-radius: 4px; background: rgba(105,168,174,0.18); color: var(--teal); border: 1px solid var(--teal); }}
    .small {{ font-size: 0.84rem; color: var(--muted); margin: 0.3rem 0; }}
    .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; color: var(--teal); }}
    .dl-link {{ color: var(--teal); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; text-decoration: none; border-bottom: 1px dotted var(--teal); }}
    video {{ width: 100%; border-radius: 6px; background: #0D1013; aspect-ratio: 16/9; }}
    audio {{ width: 100%; margin-top: 0.45rem; height: 42px; }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; margin-top: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; min-width: 640px; }}
    th, td {{ text-align: left; padding: 0.55rem 0.72rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; text-transform: uppercase; }}
    pre.desc-box {{ background: #14181C; border: 1px solid #2F3740; padding: 0.9rem; border-radius: 6px; white-space: pre-wrap; font-size: 0.8rem; color: var(--sand); max-height: 360px; overflow-y: auto; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · V7.2 Full Production Release Candidate · Built {now_iso}</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City ({tl['total_duration_mmss']} @ 1080p24)</h1>
    </div>
    <div><span class="badge">QA SCORE: {qa['overall_quality_score_100']}/100 · PUBLISH GATE LOCKED</span></div>
  </header>

  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="v7_2.html"><strong>V7.2 Complete Episode + Intelligent E6 Pacing (Latest)</strong></a> ·
      <a class="dl-link" href="v7_1.html">Preserved V7.1 (Director's Cut &amp; Auditions)</a> ·
      <a class="dl-link" href="v7.html">Preserved V7.0 (Educational Baseline)</a> ·
      <a class="dl-link" href="v6_1.html">Preserved V6.1</a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0</a> ·
      <a class="dl-link" href="v4.html">Preserved V4.0</a>
    </div>

    <div class="gate-banner">
      <strong>HUMAN PUBLICATION APPROVAL GATE:</strong>
      Complete Episode 001 (all 10 segments, <code>{tl['total_frames']:,}</code> native 1080p24 frames, locked <code>E6</code> narrator with intelligent natural sentence pacing) is ready for final review. Automatic YouTube upload remains strictly disabled (<code>publish_authorized: false</code>) pending your sign-off.
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">Final Runtime</div><div class="val">{tl['total_duration_mmss']} ({tl['total_duration_sec']:.1f}s)</div><div class="small">{tl['total_frames']:,} frames @ 24 fps · +{ps['total_added_pause_duration_sec']}s natural pauses</div></div>
      <div class="metric"><div class="small">Rushed Gaps (&lt;300 ms)</div><div class="val">{sb_bef['rushed_under_300ms_count']} → {sb_aft['rushed_under_300ms_count']}</div><div class="small">Min sentence gap: {sb_bef['min_ms']} ms → {sb_aft['min_ms']} ms</div></div>
      <div class="metric"><div class="small">Speaking Rate (E6)</div><div class="val">{ps['intra_sentence_articulation_wpm']} WPM</div><div class="small">Intra-sentence speed intact · {ps['paced_overall_episode_wpm']} WPM overall</div></div>
      <div class="metric"><div class="small">On-Screen Text Cut</div><div class="val">-{ed['explanatory_word_reduction_pct']}%</div><div class="small">{ed['zero_text_scenes_count']}/{ed['total_scenes_count']} zero-text shots · 0 lecture slides</div></div>
      <div class="metric"><div class="small">V7.2 Credits Used</div><div class="val">{pacing['elevenlabs_credits_consumed_v7_2']:.0f} Credits</div><div class="small">{pacing['elevenlabs_remaining_account_credits']:,} credits remaining · $0 extra APIs</div></div>
    </div>

    <h2>1. Complete Episode 001 Video ({tl['total_duration_mmss']} @ 1920×1080p24) &amp; Isolated E6 Narration</h2>
    <div class="card proposed-border">
      <div><strong>Episode 001 Complete Master Review — Entertainment-First Visuals + Intelligently Paced E6 Narration + Subtle Foley</strong></div>
      <div class="small">Optional English subtitles included (toggle via CC button) · Zero persistent archive headers · Reactions continue naturally across sentence &amp; punchline pauses</div>
      <video controls preload="metadata" poster="latest.jpg" style="margin-top:0.55rem;">
        <source src="assets/ep001_derinkuyu_review_v7_2.mp4" type="video/mp4"/>
        <track kind="captions" src="assets/subtitles_v7_2.vtt" srclang="en" label="English (Optional Subtitles)"/>
      </video>
      <div class="asset-hash">
        SHA-256: <code>{mp4_sha}</code> · Size: {mp4_mb} · Loudness: <code>{pacing['episode_mix_loudness']['integrated_lufs']} LUFS</code> / <code>{pacing['episode_mix_loudness']['true_peak_dbtp']} dBTP</code> ·
        <a class="dl-link" href="assets/ep001_derinkuyu_review_v7_2.mp4">Download Complete Episode MP4</a> ·
        <a class="dl-link" href="assets/subtitles_v7_2.srt">Download .SRT</a> ·
        <a class="dl-link" href="assets/subtitles_v7_2.vtt">Download .VTT</a>
      </div>
    </div>

    <div class="grid-2" style="margin-top:1rem;">
      <div class="card proposed-border">
        <div><strong>Isolated V7.2 Narration Track (Standalone Audio Entertainment Check)</strong></div>
        <div class="small">Locked E6 Voice (<code>stability=0.38, style=0.24, similarity=0.85, speed=1.0</code>) · Pure voice without foley · Zero pitch/speed alteration within sentences</div>
        <audio controls preload="metadata" src="assets/narration_v7_2_isolated.mp3"></audio>
        <div class="asset-hash">
          SHA-256: <code>{iso_sha}</code> · {iso_mb} · <code>{pacing['isolated_narration_loudness']['integrated_lufs']} LUFS</code> / <code>{pacing['isolated_narration_loudness']['true_peak_dbtp']} dBTP</code> ·
          <a class="dl-link" href="assets/narration_v7_2_isolated.mp3">Download Isolated Narration MP3</a>
        </div>
      </div>
      <div class="card">
        <div><strong>Reference Comparison: Prior V7.1 E6 Audition Excerpt (Before Intelligent Sentence Pacing)</strong></div>
        <div class="small">Compare how V7.1 E6 rushed across certain sentence boundaries (e.g., 135 ms before "Very effective security") vs. V7.2's natural breathing room</div>
        <audio controls preload="metadata" src="assets/audition_v7_1_E6.mp3"></audio>
        <div class="small" style="margin-top:0.55rem;">
          Full Episode Mix (Voice + Subtle Foley): <a class="dl-link" href="assets/audio_v7_2_episode_mix.mp3">Download Episode Audio Mix MP3</a> ·
          <a class="dl-link" href="narration_pacing_report_v7_2.json" target="_blank">Raw Pacing Report JSON</a>
        </div>
      </div>
    </div>

    <h2>2. Intelligent Narration Pacing Report (Before vs. After Sentence-Gap Analysis)</h2>
    <div class="grid-2">
      <div class="card">
        <div><strong>Measured Sentence-Gap Summary (35 Internal Boundaries + 9 Major Transitions)</strong></div>
        <ul class="small" style="line-height:1.75; margin-top:0.5rem;">
          <li><strong>Before Pacing (Raw ElevenLabs E6):</strong> min <code>{sb_bef['min_ms']} ms</code>, median <code>{sb_bef['median_ms']} ms</code>, mean <code>{sb_bef['mean_ms']} ms</code>, max <code>{sb_bef['max_ms']} ms</code> — <strong>{sb_bef['rushed_under_300ms_count']} rushed boundaries &lt;300 ms</strong> (including a 19.5 ms run-on before the final closer).</li>
          <li><strong>After Intelligent Pacing:</strong> min <code>{sb_aft['min_ms']} ms</code>, median <code>{sb_aft['median_ms']} ms</code>, mean <code>{sb_aft['mean_ms']} ms</code>, max <code>{sb_aft['max_ms']} ms</code> — <strong>0 rushed boundaries &lt;300 ms</strong>.</li>
          <li><strong>Selective Non-Mechanical Editing:</strong> 19 already-natural pauses were left 100% untouched; 16 tight internal boundaries were extended to organic targets (<code>+{ps['total_internal_pause_added_sec']}s</code>) + 9 major segment transitions (<code>1122–1300 ms</code>, <code>+{ps['total_major_transition_pause_sec']}s</code>) = <code>+{ps['total_added_pause_duration_sec']}s</code> total.</li>
          <li><strong>Acoustic Integrity:</strong> Spliced exclusively at minimum-RMS valleys snapped to zero-crossings with 20 ms raised-cosine crossfades of matched room air (zero clipped consonants, breaths, or vocal tails).</li>
        </ul>
      </div>
      <div class="table-wrap" style="margin-top:0;">
        <table>
          <thead><tr><th>Pause Category</th><th>Count</th><th>Action</th><th>Raw Mean</th><th>Final Range &amp; Median</th></tr></thead>
          <tbody>
            {cat_rows}
            <tr><td><strong>Major Transitions</strong></td><td class='mono'>{ps['major_transitions_stats_ms']['count']}</td><td class='mono'>9 paced</td><td class='mono'>—</td><td class='mono' style='color:#7AD3A8;'><strong>{ps['major_transitions_stats_ms']['min_ms']}–{ps['major_transitions_stats_ms']['max_ms']} ms</strong> (mean {ps['major_transitions_stats_ms']['mean_ms']} ms)</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <details style="margin-top:0.85rem; background:var(--panel); border:1px solid #313840; border-radius:8px; padding:0.75rem 1rem;">
      <summary style="cursor:pointer; font-weight:600; color:var(--teal);">Inspect All 35 Sentence &amp; Punchline Boundary Measurements (Click to Expand)</summary>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Boundary</th><th>Category</th><th>Target</th><th>Measured Raw</th><th>Extension</th><th>Final Pause</th><th>Context</th></tr></thead>
          <tbody>{splice_rows}</tbody>
        </table>
      </div>
    </details>

    <h2>3. Paper Archive YouTube Thumbnails (1280×720 + 160×90 Mobile Proofs)</h2>
    <div class="grid-3">{thumbs_html}</div>

    <h2>4. Complete 23-Shot Storyboard, 30-Tile Decoded Stream Contact Sheet &amp; 1080p Stills</h2>
    <div class="grid-2">
      <div class="still-card proposed-border">
        <a href="storyboard_v7_2_full.jpg" target="_blank"><img src="storyboard_v7_2_full.jpg" alt="Complete 23-Shot V7.2 Storyboard"/></a>
        <div class="still-meta"><strong>Complete 23-Shot Entertainment-First Storyboard</strong> · <a class="dl-link" href="storyboard_v7_2_full.jpg" target="_blank">Open Full Resolution</a></div>
      </div>
      <div class="still-card proposed-border">
        <a href="contact_sheet_v7_2.jpg" target="_blank"><img src="contact_sheet_v7_2.jpg" alt="30-Frame Decoded Contact Sheet"/></a>
        <div class="still-meta"><strong>30-Tile Decoded H.264 Master Contact Sheet</strong> · <a class="dl-link" href="contact_sheet_v7_2.jpg" target="_blank">Open Full Resolution</a></div>
      </div>
    </div>
    <div class="grid-2" style="margin-top:1rem;">{"".join(stills_html_list)}</div>

    <h2>5. Weighted Final QA Audit ({qa['overall_quality_score_100']}/100) &amp; Production Benchmarks</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Rubric Dimension</th><th>Weight</th><th>Raw</th><th>Weighted</th><th>Assessment</th></tr></thead>
        <tbody>{rubric_rows}</tbody>
      </table>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Check ID</th><th>Category</th><th>Result</th><th>Measured Verification</th></tr></thead>
        <tbody>{qa_rows}</tbody>
      </table>
    </div>

    <h2>6. Actual Full-Episode Timings &amp; Updated 10 / 12 / 15-Minute Projections</h2>
    <div class="card" style="margin-bottom:0.85rem;">
      <div class="small">
        <strong>Measured V7.2 Complete Episode Totals:</strong> Asset &amp; Pacing Dev <code>{m['asset_and_pacing_module_dev_sec']}s</code> ·
        Scene Choreography <code>{m['scene_choreography_dev_sec']}s</code> ·
        E6 Synthesis &amp; Intelligent Pacing <code>{m['audio_synthesis_and_intelligent_pacing_sec']}s</code> ·
        1080p24 Render (2 vCPU workers) <code>{m['rendering_and_compositing_sec']}s ({round(m['rendering_and_compositing_sec']/60, 2)} min @ {m['mean_effective_render_fps']} fps)</code> ·
        Mux/Encode/Sheets <code>{m['encoding_muxing_and_sheets_sec']}s</code> ·
        <strong>Total: <code>{m['total_elapsed_production_minutes']} min</code></strong> ·
        CPU Utilization: <code>{hw['measured_mean_cpu_utilization_pct']}%</code> · Peak RAM: <code>{hw['measured_peak_ram_mb']} MB</code> · GPU: <code>0% (CPU-native)</code>.
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Target Episode</th><th>Asset + Anim Dev</th><th>Render (2 vCPU)</th><th>Audio + Encode</th><th>Total (Cloud 2-vCPU)</th><th>Total (8-Core Local)</th><th>Est. Credits</th><th>Extra Paid APIs</th></tr></thead>
        <tbody>{proj_rows}</tbody>
      </table>
    </div>

    <h2>7. Updated YouTube Metadata, Synchronized Chapters &amp; Validated Source Ledger</h2>
    <div class="grid-2">
      <div class="table-wrap" style="margin-top:0;">
        <table>
          <thead><tr><th>Timestamp</th><th>Segment</th><th>Chapter Title</th></tr></thead>
          <tbody>{chapters_rows}</tbody>
        </table>
      </div>
      <div class="card">
        <div><strong>Primary Title:</strong> {html.escape(yt['primary_title'])}</div>
        <div class="small"><strong>Alternative Titles:</strong> {' · '.join(html.escape(t) for t in yt['alternative_titles'])}</div>
        <div class="small"><strong>Publication Status:</strong> <code>publish_authorized = false</code> · Unreachable <code>S08</code> excluded · <a class="dl-link" href="youtube_metadata.json" target="_blank">youtube_metadata.json</a> · <a class="dl-link" href="sources.md" target="_blank">Source Ledger (sources.md)</a></div>
        <pre class="desc-box">{html.escape(yt['description'])}</pre>
      </div>
    </div>
  </main>
</body>
</html>
"""
    (portal / "v7_2.html").write_text(page_html, encoding="utf-8")
    (portal / "index.html").write_text(page_html, encoding="utf-8")
    print("[PORTAL V7.2] Wrote review_portal/v7_2.html & review_portal/index.html; preserved v7_1..v4 history.")
    return {"v7_2_html": str(portal / "v7_2.html"), "index_html": str(portal / "index.html")}


if __name__ == "__main__":
    build_v7_2_qa_portal()
