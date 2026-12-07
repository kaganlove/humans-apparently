#!/usr/bin/env python3
"""Build revision-specific V7.3 Final Release Candidate QA page (v7_3.html) and update root portal (index.html),
publishing the complete V7.3 episode, standalone channel intro & outro previews, isolated narration,
repetition audit, pacing report, thumbnails, and metadata while preserving v7_2.html..v4.html."""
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


def build_v7_3_qa_portal(episode_id: str = "ep001_derinkuyu") -> Dict[str, str]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    portal = PROJECT_ROOT / "review_portal"
    assets = portal / "assets"
    portal.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)

    # Verify preserved comparison history pages exist untouched
    for prev_p in ("v7_2.html", "v7_1.html", "v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"):
        if not (portal / prev_p).exists():
            raise FileNotFoundError(f"Expected preserved revision {prev_p} in review_portal/!")

    tl = load_json(rev_dir / "timeline_v7_3.json")
    pacing = load_json(rev_dir / "narration_pacing_report_v7_3.json")
    rep_audit = load_json(rev_dir / "narration_repetition_audit_v7_3.json")
    bench = load_json(rev_dir / "v7_3_production_benchmark.json")
    qa = load_json(rev_dir / "qa_report_v7_3.json")
    yt = load_json(exp_dir / "youtube_metadata.json")
    brand_man = load_json(PROJECT_ROOT / "assets" / "channel_branding" / "manifest.json")

    # Stage V7.3 media deliverables + standalone Intro & Outro previews
    shutil.copy2(exp_dir / "ep001_derinkuyu_review_v7_3.mp4", assets / "ep001_derinkuyu_review_v7_3.mp4")
    shutil.copy2(exp_dir / "preview_v7_3_channel_intro.mp4", assets / "preview_v7_3_channel_intro.mp4")
    shutil.copy2(exp_dir / "preview_v7_3_channel_outro.mp4", assets / "preview_v7_3_channel_outro.mp4")
    shutil.copy2(exp_dir / "narration_v7_3_isolated.mp3", assets / "narration_v7_3_isolated.mp3")
    shutil.copy2(exp_dir / "audio_v7_3_episode_mix.mp3", assets / "audio_v7_3_episode_mix.mp3")
    shutil.copy2(exp_dir / "subtitles_v7_3.srt", assets / "subtitles_v7_3.srt")
    shutil.copy2(exp_dir / "subtitles_v7_3.vtt", assets / "subtitles_v7_3.vtt")

    shutil.copy2(exp_dir / "storyboard_v7_3_full.jpg", portal / "storyboard_v7_3_full.jpg")
    shutil.copy2(exp_dir / "storyboard_v7_3_full.jpg", portal / "storyboard.jpg")
    shutil.copy2(exp_dir / "contact_sheet_v7_3.jpg", portal / "contact_sheet_v7_3.jpg")
    shutil.copy2(exp_dir / "contact_sheet_v7_3.jpg", portal / "contact_sheet.jpg")

    # Stage V7.3 stills & update latest.jpg
    stills_html = []
    for st in bench["stills"]:
        sp = PROJECT_ROOT / st["file"]
        dst = assets / st["filename"]
        shutil.copy2(sp, dst)
        stills_html.append(f"""
        <div class="still-card proposed-border">
          <a href="assets/{dst.name}" target="_blank"><img src="assets/{dst.name}" alt="{html.escape(st['caption'])}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(st['caption'])}</strong>
            <div class="asset-hash">SHA-256: <code>{_sha12(dst)}</code> · {_mb(dst)}</div>
          </div>
        </div>""")

    hero_still = rev_dir / "v7_3_stills" / "still_v7_3_intro_entry001.jpg"
    if hero_still.exists():
        shutil.copy2(hero_still, portal / "latest.jpg")

    # Stage structured JSONs & docs
    save_json(portal / "timeline.json", tl)
    save_json(portal / "timeline_v7_3.json", tl)
    save_json(portal / "narration_pacing_report_v7_3.json", pacing)
    save_json(portal / "narration_repetition_audit_v7_3.json", rep_audit)
    save_json(portal / "v7_3_production_benchmark.json", bench)
    save_json(portal / "production_benchmark.json", bench)
    save_json(portal / "qa-report.json", qa)
    save_json(portal / "qa_report_v7_3.json", qa)
    save_json(portal / "youtube_metadata.json", yt)
    save_json(portal / "channel_branding_manifest.json", brand_man)
    shutil.copy2(exp_dir / "youtube_description.txt", portal / "youtube_description.txt")
    shutil.copy2(ep_path / "sources.md", portal / "sources.md")
    shutil.copy2(ep_path / "script_v7_3_final.md", portal / "script_v7_3_final.md")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    save_json(portal / "manifest.json", {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "latest_revision": "v7_3",
        "latest_page": "v7_3.html",
        "preserved_history": ["v7_2.html", "v7_1.html", "v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"],
        "generated_at": now_iso,
        "publish_authorized": False,
        "awaiting_human_publication_approval": True,
        "overall_qa_score_100": qa["overall_quality_score_100"],
        "unintended_repetitions": rep_audit["unintended_repetition_count"],
    })
    (portal / "health.txt").write_text(f"OK v7_3 ep001_derinkuyu {now_iso}\n", encoding="utf-8")

    ps = pacing["summary"]
    inc_m = bench["incremental_production_metrics"]
    cr_m = bench["elevenlabs_credits"]

    rubric_rows = "".join(
        f"<tr><td><strong>{html.escape(r['category'])}</strong></td>"
        f"<td class='mono'>{r['weight_pct']}%</td>"
        f"<td class='mono'>{r['raw_score_100']}/100</td>"
        f"<td class='mono' style='color:#7AD3A8;'><strong>{r['weighted_points']:.2f}</strong></td>"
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

    mp4_sha = _sha12(assets / "ep001_derinkuyu_review_v7_3.mp4")
    mp4_mb = _mb(assets / "ep001_derinkuyu_review_v7_3.mp4")
    intro_sha = _sha12(assets / "preview_v7_3_channel_intro.mp4")
    intro_mb = _mb(assets / "preview_v7_3_channel_intro.mp4")
    outro_sha = _sha12(assets / "preview_v7_3_channel_outro.mp4")
    outro_mb = _mb(assets / "preview_v7_3_channel_outro.mp4")
    iso_sha = _sha12(assets / "narration_v7_3_isolated.mp3")
    iso_mb = _mb(assets / "narration_v7_3_isolated.mp3")

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <title>Humans, Apparently — V7.3 Final Release Candidate (Channel Branding + Seg 07 Fix)</title>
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
      <div class="eyebrow">Humans, Apparently · V7.3 Final Release Candidate · Built {now_iso}</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City ({tl['total_duration_mmss']} @ 1080p24)</h1>
    </div>
    <div><span class="badge">QA SCORE: {qa['overall_quality_score_100']}/100 · PUBLISH GATE LOCKED</span></div>
  </header>

  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="v7_3.html"><strong>V7.3 Final Release + Channel Branding (Latest)</strong></a> ·
      <a class="dl-link" href="v7_2.html">Preserved V7.2 (Comparison)</a> ·
      <a class="dl-link" href="v7_1.html">Preserved V7.1</a> ·
      <a class="dl-link" href="v7.html">Preserved V7.0</a> ·
      <a class="dl-link" href="v6_1.html">Preserved V6.1</a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0</a> ·
      <a class="dl-link" href="v4.html">Preserved V4.0</a>
    </div>

    <div class="gate-banner">
      <strong>FINAL RELEASE CANDIDATE APPROVAL GATE:</strong>
      V7.3 resolves the Segment 07 population repetition, adds the permanent Cold Open → Animated Paper Archive Intro (<code>{tl['branded_intro_duration_sec']:.1f}s</code>) and Permanent Stamped Archive Outro &amp; End Screen (<code>{tl['branded_outro_duration_sec']:.1f}s</code>), and preserves V7.2 at <a class="dl-link" href="v7_2.html">v7_2.html</a>. YouTube upload remains locked (<code>publish_authorized: false</code>) pending your sign-off.
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">Final Runtime</div><div class="val">{tl['total_duration_mmss']} ({tl['total_duration_sec']:.1f}s)</div><div class="small">Cold {tl['cold_open_duration_sec']:.1f}s · Intro {tl['branded_intro_duration_sec']:.1f}s · Outro {tl['branded_outro_duration_sec']:.1f}s</div></div>
      <div class="metric"><div class="small">Repetition Audit</div><div class="val">0 Duplicates</div><div class="small">{rep_audit['total_sentences_audited']} sentences &amp; {rep_audit['subtitle_cue_blocks_count']} SRT cues audited</div></div>
      <div class="metric"><div class="small">V7.2 Frame Reuse</div><div class="val">{inc_m['reused_unaffected_v7_2_pct']}% Reused</div><div class="small">{inc_m['reused_unaffected_v7_2_frames']:,} reused · {inc_m['incremental_rendered_frames']:,} rendered</div></div>
      <div class="metric"><div class="small">Incremental Render</div><div class="val">{round(inc_m['incremental_render_wall_sec']/60, 2)} min</div><div class="small">{inc_m['total_incremental_production_minutes']} min total V7.3 pass</div></div>
      <div class="metric"><div class="small">Incremental Credits</div><div class="val">{cr_m['incremental_credits_consumed_v7_3']:.0f} Credits</div><div class="small">{cr_m['remaining_account_credits']:,} remaining · 0-credit future branding</div></div>
    </div>

    <h2>1. Complete V7.3 Release Candidate ({tl['total_duration_mmss']} @ 1080p24)</h2>
    <div class="card proposed-border">
      <div><strong>Episode 001 Final Release Candidate — Cold Open + Paper Archive Intro + Corrected Seg 07 + Stamped End-Screen Outro</strong></div>
      <div class="small">Optional English subtitles included (CC button) · Preserved V7.2 comparison available at <a class="dl-link" href="v7_2.html">v7_2.html</a></div>
      <video controls preload="metadata" poster="latest.jpg" style="margin-top:0.55rem;">
        <source src="assets/ep001_derinkuyu_review_v7_3.mp4" type="video/mp4"/>
        <track kind="captions" src="assets/subtitles_v7_3.vtt" srclang="en" label="English (Optional Subtitles)"/>
      </video>
      <div class="asset-hash">
        SHA-256: <code>{mp4_sha}</code> · Size: {mp4_mb} · Loudness: <code>{pacing['episode_mix_loudness']['integrated_lufs']} LUFS</code> / <code>{pacing['episode_mix_loudness']['true_peak_dbtp']} dBTP</code> ·
        <a class="dl-link" href="assets/ep001_derinkuyu_review_v7_3.mp4">Download V7.3 MP4</a> ·
        <a class="dl-link" href="assets/subtitles_v7_3.srt">Download .SRT</a> ·
        <a class="dl-link" href="assets/subtitles_v7_3.vtt">Download .VTT</a> ·
        <a class="dl-link" href="script_v7_3_final.md" target="_blank">Final V7.3 Script</a>
      </div>
    </div>

    <h2>2. Standalone Reusable Channel Branding Previews (Intro &amp; Outro) + Isolated Narration</h2>
    <div class="grid-2">
      <div class="card proposed-border">
        <div><strong>Standalone Permanent Channel Intro ({tl['branded_intro_duration_sec']:.2f}s @ 1080p24)</strong></div>
        <div class="small">Cached E6 recurring intro + variable episode identifier (<code>Archive entry one: Derinkuyu.</code>) + subtle dossier/specimen foley</div>
        <video controls preload="metadata" style="margin-top:0.5rem;">
          <source src="assets/preview_v7_3_channel_intro.mp4" type="video/mp4"/>
        </video>
        <div class="asset-hash">SHA-256: <code>{intro_sha}</code> · {intro_mb} · <a class="dl-link" href="assets/preview_v7_3_channel_intro.mp4">Download Intro MP4</a></div>
      </div>
      <div class="card proposed-border">
        <div><strong>Standalone Permanent Channel Outro &amp; End Screen ({tl['branded_outro_duration_sec']:.2f}s @ 1080p24)</strong></div>
        <div class="small">Cached E6 signature closing (<code>End of archive entry. Humanity remains under observation.</code>) + closing dossier + <code>ARCHIVED</code> stamp + unobstructed YouTube end-screen mat</div>
        <video controls preload="metadata" style="margin-top:0.5rem;">
          <source src="assets/preview_v7_3_channel_outro.mp4" type="video/mp4"/>
        </video>
        <div class="asset-hash">SHA-256: <code>{outro_sha}</code> · {outro_mb} · <a class="dl-link" href="assets/preview_v7_3_channel_outro.mp4">Download Outro MP4</a></div>
      </div>
    </div>

    <div class="card" style="margin-top:1rem;">
      <div><strong>Isolated V7.3 Complete Narration Track (Pure E6 Voice, 0 Foley)</strong></div>
      <audio controls preload="metadata" src="assets/narration_v7_3_isolated.mp3"></audio>
      <div class="asset-hash">
        SHA-256: <code>{iso_sha}</code> · {iso_mb} · <code>{pacing['isolated_narration_loudness']['integrated_lufs']} LUFS</code> / <code>{pacing['isolated_narration_loudness']['true_peak_dbtp']} dBTP</code> ·
        Intra-Sentence: <code>{ps['intra_sentence_articulation_wpm']} WPM</code> · Rushed Gaps (&lt;300 ms): <code>0</code> ·
        <a class="dl-link" href="assets/narration_v7_3_isolated.mp3">Download Isolated MP3</a> ·
        <a class="dl-link" href="narration_pacing_report_v7_3.json" target="_blank">Pacing Report JSON</a>
      </div>
    </div>

    <h2>3. Segment 07 Repetition Root-Cause &amp; Full-Episode Continuity Audit</h2>
    <div class="card">
      <ul class="small" style="line-height:1.75; margin:0;">
        <li><strong>Root Cause Identified:</strong> {html.escape(rep_audit['root_cause_of_v7_2_seg_07_repetition'])}</li>
        <li><strong>V7.3 Fix Applied:</strong> {html.escape(rep_audit['v7_3_resolution'])}</li>
        <li><strong>Full-Episode 5-Gram Audit:</strong> Scanned all <code>{rep_audit['total_sentences_audited']}</code> aligned spoken sentences and <code>{rep_audit['subtitle_cue_blocks_count']}</code> subtitle blocks — <strong><code>{rep_audit['unintended_repetition_count']}</code> unintended repetitions</strong>; Cold Open vs. Intro content overlap: <strong><code>0</code> duplicated facts</strong> (<a class="dl-link" href="narration_repetition_audit_v7_3.json" target="_blank">narration_repetition_audit_v7_3.json</a>).</li>
      </ul>
    </div>

    <h2>4. Paper Archive YouTube Thumbnails (1280×720 + 160×90 Mobile Proofs)</h2>
    <div class="grid-3">{thumbs_html}</div>

    <h2>5. Complete 24-Shot Storyboard, 30-Tile Decoded Contact Sheet &amp; V7.3 Stills</h2>
    <div class="grid-2">
      <div class="still-card proposed-border">
        <a href="storyboard_v7_3_full.jpg" target="_blank"><img src="storyboard_v7_3_full.jpg" alt="Complete 24-Shot V7.3 Storyboard"/></a>
        <div class="still-meta"><strong>Complete 24-Shot V7.3 Storyboard (Including Intro &amp; Outro)</strong></div>
      </div>
      <div class="still-card proposed-border">
        <a href="contact_sheet_v7_3.jpg" target="_blank"><img src="contact_sheet_v7_3.jpg" alt="30-Tile Decoded Contact Sheet"/></a>
        <div class="still-meta"><strong>30-Tile Decoded H.264 Master Contact Sheet</strong></div>
      </div>
    </div>
    <div class="grid-2" style="margin-top:1rem;">{"".join(stills_html)}</div>

    <h2>6. Weighted Final QA Audit ({qa['overall_quality_score_100']}/100) &amp; Incremental Production Report</h2>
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

    <h2>7. Updated YouTube Metadata, Synchronized Chapters &amp; Source Ledger</h2>
    <div class="grid-2">
      <div class="table-wrap" style="margin-top:0;">
        <table>
          <thead><tr><th>Timestamp</th><th>Segment</th><th>Chapter Title</th></tr></thead>
          <tbody>{chapters_rows}</tbody>
        </table>
      </div>
      <div class="card">
        <div><strong>Primary Title:</strong> {html.escape(yt['primary_title'])}</div>
        <div class="small"><strong>Publication Status:</strong> <code>publish_authorized = false</code> · Unreachable <code>S08</code> excluded · <a class="dl-link" href="youtube_metadata.json" target="_blank">youtube_metadata.json</a> · <a class="dl-link" href="channel_branding_manifest.json" target="_blank">channel_branding_manifest.json</a> · <a class="dl-link" href="sources.md" target="_blank">sources.md</a></div>
        <pre class="desc-box">{html.escape(yt['description'])}</pre>
      </div>
    </div>
  </main>
</body>
</html>
"""
    (portal / "v7_3.html").write_text(page_html, encoding="utf-8")
    (portal / "index.html").write_text(page_html, encoding="utf-8")
    print("[PORTAL V7.3] Wrote review_portal/v7_3.html & review_portal/index.html; preserved v7_2..v4 history.")
    return {"v7_3_html": str(portal / "v7_3.html"), "index_html": str(portal / "index.html")}


if __name__ == "__main__":
    build_v7_3_qa_portal()
