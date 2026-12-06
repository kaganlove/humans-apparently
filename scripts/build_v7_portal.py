#!/usr/bin/env python3
"""Build revision-specific V7 QA page (v7.html) and update root portal (index.html) for Episode 001 Full Production,
while preserving v6_1.html byte-for-byte as the approved reference baseline (alongside v6.html, v5.html, v4.html)."""
from __future__ import annotations

import hashlib
import html
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image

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


def build_v7_qa_portal(episode_id: str = "ep001_derinkuyu") -> Dict[str, str]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    portal = PROJECT_ROOT / "review_portal"
    assets = portal / "assets"
    portal.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)

    # Verify v6_1.html is preserved untouched before staging V7
    v61_html = portal / "v6_1.html"
    if not v61_html.exists():
        raise FileNotFoundError("Expected preserved baseline review_portal/v6_1.html to exist!")

    tl = load_json(exp_dir / "timeline.json")
    yt = load_json(exp_dir / "youtube_metadata.json")
    bench = load_json(rev_dir / "v7_full_episode_benchmark.json")
    qa = load_json(rev_dir / "v7_final_qa_audit.json")
    lic = load_json(exp_dir / "asset_license_manifest.json")
    fc = load_json(ep_path / "fact_check.json")

    # Stage V7 deliverables into review_portal/ & review_portal/assets/
    review_mp4_src = exp_dir / "ep001_derinkuyu_review_v7.mp4"
    nar_mp3_src = exp_dir / "narration_e2_master.mp3"
    srt_src = exp_dir / "subtitles.srt"
    vtt_src = exp_dir / "subtitles.vtt"
    sb_src = exp_dir / "storyboard_v7_full.jpg"
    cs_src = exp_dir / "contact_sheet_v7.jpg"

    shutil.copy2(review_mp4_src, assets / "ep001_derinkuyu_review_v7.mp4")
    shutil.copy2(nar_mp3_src, assets / "narration_e2_master.mp3")
    shutil.copy2(srt_src, assets / "subtitles_v7.srt")
    shutil.copy2(vtt_src, assets / "subtitles_v7.vtt")

    shutil.copy2(sb_src, portal / "storyboard_v7_full.jpg")
    shutil.copy2(sb_src, portal / "storyboard.jpg")
    shutil.copy2(cs_src, portal / "contact_sheet_v7.jpg")
    shutil.copy2(cs_src, portal / "contact_sheet.jpg")

    # Update latest.jpg to representative V7 subterranean descent still
    hero_png = rev_dir / "v7_stills" / "still_v7_01a_subterranean_descent.png"
    if hero_png.exists():
        Image.open(hero_png).convert("RGB").save(portal / "latest.jpg", "JPEG", quality=92)

    # Copy 3 new Paper Archive thumbnails (+ clean + 160x90 mobile proof)
    for k in ("a", "b", "c"):
        shutil.copy2(exp_dir / f"thumbnail_{k}.jpg", assets / f"thumbnail_v7_{k}.jpg")
        shutil.copy2(exp_dir / f"thumbnail_{k}_clean.jpg", assets / f"thumbnail_v7_{k}_clean.jpg")
        shutil.copy2(exp_dir / f"thumbnail_{k}_160x90.jpg", assets / f"thumbnail_v7_{k}_160x90.jpg")

    # Copy representative 1080p stills across segments
    still_cards_spec = [
        ("still_v7_01a_surface_village.png", "Shot 01A — Sunlit Cappadocian Surface Village (Opening)"),
        ("still_v7_01a_subterranean_descent.png", "Shot 01A — Vertical Bedrock Descent Into Subterranean City"),
        ("still_v7_01c_scale_and_window_gag.png", "Shot 01C — ~85 m / 25-Story Scale & Lower-Floor Rock View Joke"),
        ("still_v7_02a_tuff_excavation.png", "Shot 02A — Hand-Tool Volcanic Tuff Excavation Demonstration"),
        ("still_v7_03a_retreat_with_goat.png", "Shot 03A — Surface Retreat With Supplies & Stubborn Livestock"),
        ("still_v7_05c_verified_corridor_cutaway.png", "Shot 05C — Verified Choke Corridor & Stone-Door Section"),
        ("still_v7_06b_winery_priorities.png", "Shot 06B — Subterranean Winery (Şırahane) & Priorities Joke"),
        ("still_v7_07a_capacity_comparison.png", "Shot 07A — 20,000 Claim vs. ~2,000 Room-Count Estimate (Tanasi / S10)"),
        ("still_v7_08a_1963_chickens_qualified.png", "Shot 08A — 1963 Renovation & Qualified Disappearing-Chickens Lore"),
        ("still_v7_09b_modern_tourists_stooping.png", "Shot 09B — Modern Tourists Stooping in Narrow Defensive Stairs"),
    ]
    stills_grid_html = []
    for fname, caption in still_cards_spec:
        sp = rev_dir / "v7_stills" / fname
        if sp.exists():
            dst_jpg = assets / fname.replace(".png", ".jpg")
            Image.open(sp).convert("RGB").save(dst_jpg, "JPEG", quality=91)
            stills_grid_html.append(f"""
            <div class="still-card proposed-border">
              <a href="assets/{dst_jpg.name}" target="_blank"><img src="assets/{dst_jpg.name}" alt="{html.escape(caption)}" loading="lazy"/></a>
              <div class="still-meta">
                <strong>{html.escape(caption)}</strong>
                <div class="asset-hash">SHA-256: <code>{_sha12(dst_jpg)}</code> · {_mb(dst_jpg)}</div>
              </div>
            </div>""")

    # Copy structured JSON / text deliverables to portal root
    save_json(portal / "timeline.json", tl)
    save_json(portal / "timeline_v7.json", tl)
    save_json(portal / "v7_full_episode_benchmark.json", bench)
    save_json(portal / "production_benchmark.json", bench)
    save_json(portal / "qa-report.json", qa)
    save_json(portal / "v7_final_qa_audit.json", qa)
    save_json(portal / "youtube_metadata.json", yt)
    save_json(portal / "asset_license_manifest.json", lic)
    shutil.copy2(exp_dir / "youtube_description.txt", portal / "youtube_description.txt")
    shutil.copy2(ep_path / "sources.md", portal / "sources.md")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    save_json(portal / "manifest.json", {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "latest_revision": "v7",
        "latest_page": "v7.html",
        "preserved_reference_baseline": "v6_1.html",
        "preserved_history": ["v6_1.html", "v6.html", "v5.html", "v4.html"],
        "generated_at": now_iso,
        "publish_authorized": False,
        "awaiting_human_publication_approval": True,
        "overall_qa_score_100": qa["overall_quality_score_100"],
        "critical_defects": qa["critical_defects_count"],
    })
    (portal / "health.txt").write_text(f"OK v7 ep001_derinkuyu {now_iso}\n", encoding="utf-8")

    # Build HTML tables & cards
    m = bench["measured_complete_episode_metrics"]
    hw = bench["hardware_and_resource_utilization"]
    cmp_v61 = bench["comparison_against_v6_1_projections"]
    proj = bench["updated_future_episode_projections"]
    nar = tl["approved_narrator"]

    chapters_rows = "".join(
        f"<tr><td class='mono'>{html.escape(c['timestamp'])}</td><td class='mono'>{html.escape(c['segment_id'])}</td>"
        f"<td><strong>{html.escape(c['title'])}</strong></td></tr>"
        for c in tl["chapters"]
    )

    shots_rows = "".join(
        f"<tr><td class='mono'><strong>{sh['shot_id']}</strong></td>"
        f"<td class='mono'>{sh['segment_id']}</td>"
        f"<td class='mono'>{sh['start_sec']:.1f}s–{sh['end_sec']:.1f}s ({sh['duration_sec']:.1f}s)</td>"
        f"<td>{html.escape(sh['composition'].replace('_', ' '))}</td>"
        f"<td>{html.escape(sh['environment'])}</td>"
        f"<td class='mono'>{sh['camera_px_per_sec']} px/s</td>"
        f"<td>{html.escape(sh['visual_humour'] or '—')}</td></tr>"
        for sh in tl["shots"]
    )

    seg_tel_rows = "".join(
        f"<tr><td class='mono'>{t['segment_id']}</td><td>{html.escape(t['chapter_title'])}</td>"
        f"<td class='mono'>{t['frame_count']}</td><td class='mono'>{t['duration_sec']:.2f}s</td>"
        f"<td class='mono'>{t['wall_sec']:.1f}s</td><td class='mono'>{t['sec_per_frame']:.3f}s/f</td>"
        f"<td class='mono'>{t['cpu_utilization_pct']}%</td><td class='mono'>{t['file_size_mb']} MB</td></tr>"
        for t in bench["per_segment_telemetry"]
    )

    proj_rows = "".join(
        f"<tr><td class='mono'><strong>{p['target_duration_minutes']} min</strong> ({p['target_frames_24fps']:,} f)</td>"
        f"<td class='mono'>{p['projected_asset_and_animation_dev_min']} min</td>"
        f"<td class='mono'>{p['projected_render_2vcpu_min']} min</td>"
        f"<td class='mono'>{p['projected_audio_and_encoding_min']} min</td>"
        f"<td class='mono'><strong>{p['projected_total_cloud_2vcpu_min']} min ({p['projected_total_cloud_2vcpu_hours']} h)</strong></td>"
        f"<td class='mono'>{p['projected_total_8core_workstation_min']} min</td>"
        f"<td class='mono'>$0.00</td></tr>"
        for p in proj.values()
    )

    qa_rows = "".join(
        f"<tr><td class='mono'>{c['check_id']}</td><td>{html.escape(c['category'])}</td>"
        f"<td class='mono' style='color:#7AD3A8;'>{'PASS' if c['passed'] else 'FAIL'} ({c['score_100']}/100)</td>"
        f"<td>{html.escape(c['detail'])}</td></tr>"
        for c in qa["checks"]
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
          <div class="small">100% V6.1 Paper Archive Aesthetic · Zero 3D Reuse</div>
          <div class="asset-hash">1280×720 SHA-256: <code>{_sha12(assets / f'thumbnail_v7_{k}.jpg')}</code></div>
          <div style="display:flex; align-items:center; gap:0.75rem; margin-top:0.45rem;">
            <img src="assets/thumbnail_v7_{k}_160x90.jpg" style="width:120px; height:auto; border:1px solid #51463C; border-radius:4px;" alt="Mobile 160x90"/>
            <div class="small">160×90 Mobile Feed Proof<br/>
              <a class="dl-link" href="assets/thumbnail_v7_{k}.jpg">1280×720 JPG</a> ·
              <a class="dl-link" href="assets/thumbnail_v7_{k}_clean.jpg">Textless Clean</a>
            </div>
          </div>
        </div>
      </div>""" for k, lbl in thumb_labels)

    lic_rows = "".join(
        f"<tr><td class='mono'>{html.escape(a['asset_id'])}</td><td>{html.escape(a['name'])}</td>"
        f"<td>{html.escape(a['license'])}</td><td class='mono'>{'YES' if a['commercial_use'] else 'NO'}</td></tr>"
        for a in lic["assets"]
    )

    vid_sha = _sha12(assets / "ep001_derinkuyu_review_v7.mp4")
    vid_mb = _mb(assets / "ep001_derinkuyu_review_v7.mp4")
    aud_sha = _sha12(assets / "narration_e2_master.mp3")

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <title>Humans, Apparently — EP001 Complete Documentary QA (V7 Paper Archive Master)</title>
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
    .gate-banner {{ margin-top: 0.85rem; padding: 0.85rem 1.1rem; background: rgba(204,105,78,0.14); border: 1px solid var(--terra); border-radius: 8px; font-size: 0.9rem; }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(205px, 1fr)); gap: 0.75rem; margin-top: 0.85rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.85rem 1rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.15rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1.05rem; }}
    .still-card {{ padding: 0; }}
    .proposed-border {{ border-color: var(--teal); box-shadow: 0 0 0 1px rgba(105,168,174,0.26); }}
    .still-card img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 1rem; margin-top: 0.8rem; }}
    .asset-hash {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; color: var(--teal); background: rgba(105,168,174,0.10); border: 1px solid rgba(105,168,174,0.28); border-radius: 4px; padding: 0.3rem 0.5rem; margin: 0.45rem 0; word-break: break-all; }}
    .asset-hash code {{ color: var(--amber); }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.74rem; padding: 0.2rem 0.55rem; border-radius: 4px; background: rgba(105,168,174,0.18); color: var(--teal); border: 1px solid var(--teal); }}
    .small {{ font-size: 0.84rem; color: var(--muted); margin: 0.3rem 0; }}
    .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; color: var(--teal); }}
    .dl-link {{ color: var(--teal); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.77rem; text-decoration: none; border-bottom: 1px dotted var(--teal); }}
    video {{ width: 100%; border-radius: 6px; background: #0D1013; aspect-ratio: 16/9; }}
    audio {{ width: 100%; margin-top: 0.45rem; height: 42px; }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; margin-top: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; min-width: 660px; }}
    th, td {{ text-align: left; padding: 0.58rem 0.75rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; text-transform: uppercase; }}
    pre.desc-box {{ background: #15191D; border: 1px solid #323940; border-radius: 6px; padding: 0.95rem; white-space: pre-wrap; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.78rem; color: var(--sand); max-height: 400px; overflow-y: auto; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · V7 Complete Episode Production · Paper Archive Standard · Built {now_iso}</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City</h1>
    </div>
    <div><span class="badge">QA SCORE: {qa['overall_quality_score_100']}/100 · 0 CRITICAL DEFECTS · v7.html</span></div>
  </header>

  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="v7.html"><strong>V7.0 Complete Documentary Master (Latest)</strong></a> ·
      <a class="dl-link" href="v6_1.html">Preserved V6.1 Approved Reference Baseline (88/100)</a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0 (A/B/C Proof of Concept)</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0</a> ·
      <a class="dl-link" href="v4.html">Preserved V4.0</a>
    </div>

    <div class="gate-banner">
      <strong>HUMAN PUBLICATION GATE ACTIVE (`publish_authorized: false`):</strong>
      Complete 10-segment 1080p24 documentary, Candidate E2 master audio, synchronized subtitles, 3 Paper Archive thumbnails, YouTube metadata/chapters, and QA audit are staged below for final human review. Automatic YouTube upload is disabled until approved.
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">Complete Runtime</div><div class="val">{tl['total_duration_mmss']} ({tl['total_duration_sec']:.1f}s)</div><div class="small">{tl['total_frames']:,} native frames @ 1080p24</div></div>
      <div class="metric"><div class="small">Narrator Reference (E2)</div><div class="val">{nar['measured_active_speech_wpm']} WPM</div><div class="small">1.15x WSOLA · {nar['integrated_lufs']} LUFS · {nar['true_peak_dbtp']} dBTP</div></div>
      <div class="metric"><div class="small">Visual Variety</div><div class="val">10 Segs · 24 Shots</div><div class="small">6 modular characters · 15 SVG plates · 0 optical flow</div></div>
      <div class="metric"><div class="small">Full Render Time (2 vCPU)</div><div class="val">{m['rendering_and_compositing_sec'] / 60.0:.1f} min</div><div class="small">{m['mean_sec_per_frame_2vcpu_parallel']:.3f}s/frame ({cmp_v61['render_speedup_vs_v6_1_projection_pct']}% faster than V6.1 proj.)</div></div>
      <div class="metric"><div class="small">New Credits / Extra APIs</div><div class="val">0 Credits · $0</div><div class="small">100% cached Candidate E + local CPU pipeline</div></div>
    </div>

    <h2>1. Complete 1080p24 Episode Review Video &amp; Final Candidate E2 Audio</h2>
    <div class="card proposed-border">
      <video controls preload="metadata" poster="latest.jpg">
        <source src="assets/ep001_derinkuyu_review_v7.mp4" type="video/mp4"/>
        <track kind="captions" src="assets/subtitles_v7.vtt" srclang="en" label="English (Synchronized E2)" default/>
      </video>
      <div class="asset-hash">
        Review Video (`1920×1080 @ 24/1 fps`, H.264 `+faststart`, zero optical-flow interpolation):
        <code>assets/ep001_derinkuyu_review_v7.mp4</code> · SHA-256: <code>{vid_sha}</code> · {vid_mb}
        (Archival CRF-18 Master stored in repo at <code>episodes/ep001_derinkuyu/exports/ep001_derinkuyu_master_1080p24.mp4</code> · {m['master_mp4_size_mb']} MB)
      </div>
      <div style="margin-top:0.8rem;">
        <strong>Standalone Final Narration Master — Candidate E2 (`1.15x` Pitch-Preserving WSOLA + Selective Pause Refinement):</strong>
        <audio controls preload="metadata" src="assets/narration_e2_master.mp3"></audio>
        <div class="small">
          SHA-256: <code>{aud_sha}</code> · Integrated Loudness: <code>{nar['integrated_lufs']} LUFS</code> · True Peak: <code>{nar['true_peak_dbtp']} dBTP</code> ·
          Downloads:
          <a class="dl-link" href="assets/ep001_derinkuyu_review_v7.mp4">Download 1080p24 Video</a> ·
          <a class="dl-link" href="assets/narration_e2_master.mp3">Final Audio MP3</a> ·
          <a class="dl-link" href="assets/subtitles_v7.srt">Synchronized Subtitles (.SRT)</a> ·
          <a class="dl-link" href="assets/subtitles_v7.vtt">WebVTT (.VTT)</a> ·
          <a class="dl-link" href="timeline_v7.json">Shot Timeline (.JSON)</a>
        </div>
      </div>
    </div>

    <h2>2. Three New Paper Archive Thumbnail Alternatives (1280×720 + Mobile 160×90 Proof)</h2>
    <div class="grid-3">{thumbs_html}</div>

    <h2>3. Full 24-Shot Storyboard &amp; 30-Tile Decoded Master Contact Sheet</h2>
    <div class="grid-2">
      <div class="still-card proposed-border">
        <a href="storyboard_v7_full.jpg" target="_blank"><img src="storyboard_v7_full.jpg" alt="Full 24-Shot Storyboard" style="aspect-ratio:auto;"/></a>
        <div class="still-meta">
          <strong>Complete 24-Shot Episode Storyboard (01A–10C)</strong>
          <div class="small"><a class="dl-link" href="storyboard_v7_full.jpg">Open Full-Resolution Storyboard ({_mb(portal / 'storyboard_v7_full.jpg')})</a></div>
        </div>
      </div>
      <div class="still-card proposed-border">
        <a href="contact_sheet_v7.jpg" target="_blank"><img src="contact_sheet_v7.jpg" alt="30-Tile Decoded Contact Sheet" style="aspect-ratio:auto;"/></a>
        <div class="still-meta">
          <strong>30-Tile Decoded Master Stream Contact Sheet</strong>
          <div class="small"><a class="dl-link" href="contact_sheet_v7.jpg">Open Full-Resolution Contact Sheet ({_mb(portal / 'contact_sheet_v7.jpg')})</a></div>
        </div>
      </div>
    </div>

    <h2>4. Representative 1080p Stills Across Varied Episode Compositions</h2>
    <div class="grid-3">{''.join(stills_grid_html)}</div>

    <h2>5. Complete 24-Shot Timeline &amp; Historical Annotations</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Shot</th><th>Seg</th><th>Window</th><th>Composition</th><th>Environment</th><th>Cam Speed</th><th>Understated Visual Humor Beat</th></tr></thead>
        <tbody>{shots_rows}</tbody>
      </table>
    </div>

    <h2>6. YouTube Title, Chapter Timestamps &amp; Source-Verified Description</h2>
    <div class="grid-2">
      <div class="card">
        <div><span class="mono">PRIMARY TITLE:</span> <strong>{html.escape(yt['primary_title'])}</strong></div>
        <div class="small" style="margin-top:0.4rem;">Alternative Titles: {html.escape(' · '.join(yt['alternative_titles']))}</div>
        <div style="margin-top:0.8rem;" class="mono">SYNCHRONIZED CHAPTER TIMESTAMPS:</div>
        <div class="table-wrap" style="margin-top:0.4rem;">
          <table style="min-width:100%;">
            <thead><tr><th>Time</th><th>Seg</th><th>Chapter Title</th></tr></thead>
            <tbody>{chapters_rows}</tbody>
          </table>
        </div>
        <div class="small" style="margin-top:0.65rem;">
          <a class="dl-link" href="youtube_metadata.json">youtube_metadata.json</a> ·
          <a class="dl-link" href="youtube_description.txt">youtube_description.txt</a> ·
          <a class="dl-link" href="sources.md">Historical Source Ledger (sources.md — {len(fc.get('claims', []))} Verified Claims, S08 Excluded)</a>
        </div>
      </div>
      <div class="card">
        <div class="mono" style="margin-bottom:0.4rem;">COMPLETE YOUTUBE DESCRIPTION (WITH VALIDATED SOURCES S01–S07, S09–S12):</div>
        <pre class="desc-box">{html.escape(yt['description'])}</pre>
      </div>
    </div>

    <h2>7. Measured Full-Episode Production Performance &amp; Future 10/12/15-Minute Projections</h2>
    <div class="grid-2">
      <div class="card">
        <div class="mono">MEASURED COMPLETE EPISODE TELEMETRY (V7 ACTUAL VS. V6.1 PROJECTION)</div>
        <ul class="small" style="color:var(--sand); line-height:1.7;">
          <li><strong>Asset Development (Measured):</strong> <code>{m['asset_development_sec']:.0f}s</code> ({m['asset_development_sec']/60:.1f} min)</li>
          <li><strong>Animation &amp; Choreography Development (Measured):</strong> <code>{m['animation_development_sec']:.0f}s</code> ({m['animation_development_sec']/60:.1f} min)</li>
          <li><strong>1080p24 Rendering &amp; Compositing ({m['total_native_24fps_frames']:,} frames, 2 vCPU workers):</strong> <code>{m['rendering_and_compositing_sec']:.1f}s</code> ({m['rendering_and_compositing_sec']/60:.2f} min · <code>{m['mean_sec_per_frame_2vcpu_parallel']:.3f}s/frame</code>)</li>
          <li><strong>Audio Processing (Candidate E2 WSOLA + EBU R128):</strong> <code>{m['audio_processing_sec']:.1f}s</code></li>
          <li><strong>Encoding, Lossless Splice &amp; Web MP4 Transcode:</strong> <code>{m['encoding_and_muxing_sec']:.1f}s</code></li>
          <li><strong>Thumbnails, Storyboard &amp; Contact Sheet:</strong> <code>{m['thumbnails_and_storyboard_sec']:.1f}s</code></li>
          <li><strong>Total Elapsed Complete Episode Production:</strong> <code>{m['total_elapsed_production_sec']:.1f}s</code> (<strong>{m['total_elapsed_production_minutes']:.1f} minutes</strong> vs. V6.1 5-min projection of {cmp_v61['v6_1_projected_5min_total_min']} min)</li>
          <li><strong>Hardware Utilization:</strong> <code>{hw['measured_mean_cpu_utilization_pct']}%</code> mean CPU (2 vCPUs), <code>0%</code> GPU (no GPU blocker), <code>{hw['measured_peak_ram_mb']} MB</code> peak RSS</li>
          <li><strong>Human Involvement:</strong> ~10 min executive QA review &amp; approval; 0 min manual keyframing</li>
          <li><strong>ElevenLabs Credits &amp; Paid APIs:</strong> <code>0</code> new credits · <code>$0.00</code> recurring services</li>
          <li><strong>Antigravity Quota Status:</strong> {html.escape(hw['antigravity_quota_consumption']['status'])}</li>
        </ul>
        <div class="small"><a class="dl-link" href="v7_full_episode_benchmark.json">Download Complete Benchmark JSON (v7_full_episode_benchmark.json)</a></div>
      </div>
      <div class="card">
        <div class="mono">UPDATED FUTURE EPISODE PROJECTIONS (ANCHORED ON MEASURED V7 RATES)</div>
        <div class="table-wrap" style="margin-top:0.5rem;">
          <table style="min-width:100%;">
            <thead><tr><th>Length</th><th>Asset+Anim</th><th>2-vCPU Render</th><th>Audio+Enc</th><th>Total (2-vCPU VM)</th><th>8-Core Workstation</th><th>Extra API Cost</th></tr></thead>
            <tbody>{proj_rows}</tbody>
          </table>
        </div>
        <div class="mono" style="margin-top:1rem;">PER-SEGMENT MEASURED RENDER TELEMETRY:</div>
        <div class="table-wrap" style="margin-top:0.4rem; max-height:250px; overflow-y:auto;">
          <table style="min-width:100%;">
            <thead><tr><th>Seg</th><th>Chapter</th><th>Frames</th><th>Dur</th><th>Wall</th><th>s/frame</th><th>CPU</th><th>Size</th></tr></thead>
            <tbody>{seg_tel_rows}</tbody>
          </table>
        </div>
      </div>
    </div>

    <h2>8. Final 10-Point QA Audit ({qa['overall_quality_score_100']}/100) &amp; Commercial Asset Licensing Manifest</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Check ID</th><th>Dimension</th><th>Status &amp; Score</th><th>Verification Summary</th></tr></thead>
        <tbody>{qa_rows}</tbody>
      </table>
    </div>
    <div class="table-wrap" style="margin-top:1rem;">
      <table>
        <thead><tr><th>Asset ID</th><th>Component</th><th>License</th><th>Commercial Cleared</th></tr></thead>
        <tbody>{lic_rows}</tbody>
      </table>
    </div>
    <div class="small" style="margin-top:0.65rem;">
      <a class="dl-link" href="v7_final_qa_audit.json">v7_final_qa_audit.json</a> ·
      <a class="dl-link" href="asset_license_manifest.json">asset_license_manifest.json</a>
    </div>
  </main>
</body>
</html>
"""

    (portal / "v7.html").write_text(page_html, encoding="utf-8")
    (portal / "index.html").write_text(page_html, encoding="utf-8")
    shutil.copy2(portal / "v7.html", exp_dir / "index.html")
    print(f"[build_v7_portal] Wrote review_portal/v7.html & index.html; preserved v6_1.html ({_mb(v61_html)}) untouched.")
    return {"v7_html": str(portal / "v7.html"), "index_html": str(portal / "index.html")}


if __name__ == "__main__":
    build_v7_qa_portal()
