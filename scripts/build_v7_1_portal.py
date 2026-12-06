#!/usr/bin/env python3
"""Build revision-specific V7.1 Entertainment-First Director's Cut QA page (v7_1.html)
and update root portal (index.html) to point to V7.1 as the latest revision while preserving
v7.html, v6_1.html, v6.html, v5.html, and v4.html."""
from __future__ import annotations

import hashlib
import html
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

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


def build_v71_qa_portal(episode_id: str = "ep001_derinkuyu") -> Dict[str, str]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    portal = PROJECT_ROOT / "review_portal"
    assets = portal / "assets"
    portal.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)

    # Ensure preserved history pages remain untouched
    for prev_p in ("v7.html", "v6_1.html", "v6.html", "v5.html"):
        if not (portal / prev_p).exists():
            raise FileNotFoundError(f"Expected preserved revision {prev_p} in review_portal/!")

    aud_man = load_json(rev_dir / "v7_1_auditions_manifest.json")
    dc_met = load_json(rev_dir / "v7_1_directors_cut_metrics.json")
    qa_v71 = load_json(rev_dir / "qa_report_v7_1.json")
    script_v71 = load_json(ep_path / "narration_segments_v7_1.json")

    # Stage V7.1 media & comparison files into review_portal/assets/
    dc_mp4_src = PROJECT_ROOT / dc_met["preview_mp4"]
    v7_cmp_mp4_src = PROJECT_ROOT / dc_met["v7_baseline_comparison_mp4"]
    foley_mp3_src = PROJECT_ROOT / dc_met["audio_and_subtitles"]["foley_stem_mp3"]
    srt_src = PROJECT_ROOT / dc_met["audio_and_subtitles"]["srt"]
    vtt_src = PROJECT_ROOT / dc_met["audio_and_subtitles"]["vtt"]

    shutil.copy2(dc_mp4_src, assets / "preview_v7_1_directors_cut.mp4")
    shutil.copy2(v7_cmp_mp4_src, assets / "comparison_v7_seg05_07_baseline.mp4")
    shutil.copy2(foley_mp3_src, assets / "foley_only_v7_1_stem.mp3")
    shutil.copy2(srt_src, assets / "subtitles_v7_1_dc.srt")
    shutil.copy2(vtt_src, assets / "subtitles_v7_1_dc.vtt")

    # Stage all 3 standalone narrator auditions (E2, E5, E6)
    for cid in ("E2", "E5", "E6"):
        src_mp3 = PROJECT_ROOT / aud_man["auditions"][cid]["mp3_file"]
        shutil.copy2(src_mp3, assets / f"audition_v7_1_{cid}.mp3")

    # Stage 3 Before/After visual comparison plates + update latest.jpg
    cmp_cards_html = []
    for item in dc_met["visual_comparisons"]:
        c_src = PROJECT_ROOT / item["comparison_jpg"]
        c_dst = assets / c_src.name
        shutil.copy2(c_src, c_dst)
        cmp_cards_html.append(f"""
        <div class="still-card proposed-border" style="margin-bottom:1rem;">
          <a href="assets/{c_dst.name}" target="_blank"><img src="assets/{c_dst.name}" alt="Before vs After Comparison" style="aspect-ratio:auto;"/></a>
          <div class="still-meta">
            <div><strong style="color:var(--terra);">{html.escape(item['before_label'])}</strong> &nbsp;→&nbsp; <strong style="color:var(--teal);">{html.escape(item['after_label'])}</strong></div>
            <div class="asset-hash">SHA-256: <code>{_sha12(c_dst)}</code> · {_mb(c_dst)}</div>
          </div>
        </div>""")

    crowd_still = rev_dir / "v7_1_comparisons" / "v71_still_03_crowd_vs_slide.png"
    if crowd_still.exists():
        Image.open(crowd_still).convert("RGB").save(portal / "latest.jpg", "JPEG", quality=92)

    # Save V7.1 structured JSON & script deliverables to portal root
    save_json(portal / "v7_1_directors_cut_metrics.json", dc_met)
    save_json(portal / "v7_1_auditions_manifest.json", aud_man)
    save_json(portal / "qa-report.json", qa_v71)
    save_json(portal / "qa_report_v7_1.json", qa_v71)
    shutil.copy2(ep_path / "script_v7_1_entertainment.md", portal / "script_v7_1_entertainment.md")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    save_json(portal / "manifest.json", {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "latest_revision": "v7_1",
        "latest_page": "v7_1.html",
        "preserved_history": ["v7.html", "v6_1.html", "v6.html", "v5.html", "v4.html"],
        "generated_at": now_iso,
        "awaiting_user_approval_for_full_episode_regen": True,
        "publish_authorized": False,
        "weighted_qa_score_100": qa_v71["preliminary_weighted_score_100"],
        "explanatory_word_reduction_pct": dc_met["editorial_telemetry"]["explanatory_word_reduction_pct"],
    })
    (portal / "health.txt").write_text(f"OK v7_1 ep001_derinkuyu {now_iso}\n", encoding="utf-8")

    # Build HTML sections
    ed = dc_met["editorial_telemetry"]
    smix = ed["scene_mix_pct"]
    add_m = dc_met["additional_v7_1_production_metrics"]

    aud_cards_html = []
    for cid in ("E2", "E5", "E6"):
        a = aud_man["auditions"][cid]
        rec_badge = "<span class='badge' style='margin-left:0.4rem;'>RECOMMENDED</span>" if a["recommended"] else ""
        aud_cards_html.append(f"""
        <div class="card {'proposed-border' if a['recommended'] else ''}">
          <div><strong>{html.escape(a['label'])}</strong>{rec_badge}</div>
          <div class="small">{html.escape(a['creative_intent'])}</div>
          <audio controls preload="metadata" src="assets/audition_v7_1_{cid}.mp3"></audio>
          <div class="asset-hash">
            Duration: <code>{a['total_duration_sec']}s</code> · Active WPM: <code>{a['active_speech_wpm']}</code> ·
            Median F0: <code>{a['median_f0_hz']} Hz</code> · Inflection Span: <code>{a['inflection_span_semitones']} st</code> ·
            Loudness: <code>{a['integrated_lufs']} LUFS</code> / <code>{a['true_peak_dbtp']} dBTP</code>
          </div>
          <div class="small">
            Settings: <code>stability={a['elevenlabs_settings']['stability']}, style={a['elevenlabs_settings']['style']}, sim={a['elevenlabs_settings']['similarity_boost']}, speed={a['elevenlabs_settings']['speed']}</code> ·
            <a class="dl-link" href="assets/audition_v7_1_{cid}.mp3">Download {cid} MP3</a>
          </div>
        </div>""")

    seg_cards_html = "".join(f"""
      <div class="card">
        <div class="mono">{s['segment_id'].upper()} · {html.escape(s['chapter_title'])} &nbsp;[{', '.join(s['preserved_claims'])}]</div>
        <p style="margin:0.5rem 0; font-size:0.9rem; white-space:pre-line;">{html.escape(s['text'])}</p>
        <div class="small" style="border-top:1px solid #2F3740; padding-top:0.4rem;">
          <strong>Show-Don't-Tell Visual Action:</strong> {html.escape(s['visual_storytelling'])}
        </div>
      </div>""" for s in script_v71["segments"])

    rubric_rows = "".join(
        f"<tr><td><strong>{html.escape(r['category'])}</strong></td>"
        f"<td class='mono'>{r['weight_pct']}%</td>"
        f"<td class='mono'>{r['raw_score_100']}/100</td>"
        f"<td class='mono' style='color:#7AD3A8;'><strong>{r['weighted_points']:.1f}</strong></td>"
        f"<td>{html.escape(r['notes'])}</td></tr>"
        for r in qa_v71["rubric_breakdown"]
    )

    shots_rows = "".join(
        f"<tr><td class='mono'><strong>{s['shot_id']}</strong></td>"
        f"<td class='mono'>{s['start_sec']:.1f}s–{s['end_sec']:.1f}s ({s['duration_sec']:.1f}s)</td>"
        f"<td>{html.escape(s['category'].replace('_', ' '))}</td>"
        f"<td class='mono'>{s['explanatory_word_count']} words</td>"
        f"<td>{html.escape(s['description'])}</td></tr>"
        for s in dc_met["shots"]
    )

    dc_sha = _sha12(assets / "preview_v7_1_directors_cut.mp4")
    dc_mb = _mb(assets / "preview_v7_1_directors_cut.mp4")
    v7_sha = _sha12(assets / "comparison_v7_seg05_07_baseline.mp4")
    v7_mb = _mb(assets / "comparison_v7_seg05_07_baseline.mp4")

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <title>Humans, Apparently — V7.1 Entertainment-First Director's Cut &amp; Narrator Auditions</title>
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
    table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; min-width: 640px; }}
    th, td {{ text-align: left; padding: 0.58rem 0.75rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; text-transform: uppercase; }}
    blockquote.excerpt {{ background: #161A1E; border-left: 4px solid var(--amber); margin: 0.7rem 0; padding: 0.85rem 1.1rem; border-radius: 4px; font-size: 0.92rem; white-space: pre-line; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · V7.1 Entertainment-First Director's Cut · Built {now_iso}</div>
      <h1>Episode 001: Entertainment-First Preview &amp; Narrator Refinement (E2 / E5 / E6)</h1>
    </div>
    <div><span class="badge">LATEST REVISION: v7_1.html · AWAITING DIRECTION APPROVAL</span></div>
  </header>

  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="v7_1.html"><strong>V7.1 Entertainment-First Director's Cut (Latest)</strong></a> ·
      <a class="dl-link" href="v7.html">Preserved V7.0 (Educational Full Episode)</a> ·
      <a class="dl-link" href="v6_1.html">Preserved V6.1 Reference Baseline</a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0</a>
    </div>

    <div class="gate-banner">
      <strong>CONTROLLED PREVIEW APPROVAL GATE:</strong>
      Compare the <code>{dc_met['preview_duration_sec']:.1f}s</code> Entertainment-First Director's Cut and standalone Narrator Auditions (<code>E2</code>, <code>E5</code>, <code>E6</code>) below before full-episode regeneration. YouTube publication remains locked (<code>publish_authorized: false</code>).
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">On-Screen Text Cut</div><div class="val">-{ed['explanatory_word_reduction_pct']}%</div><div class="small">147 words (V7) → {ed['v7_1_explanatory_words']} words (V7.1)</div></div>
      <div class="metric"><div class="small">Zero-Text Scenes</div><div class="val">{ed['zero_text_scenes_count']}/{ed['total_scenes_count']} ({ed['zero_text_scenes_pct']}%)</div><div class="small">0% static presentation panels</div></div>
      <div class="metric"><div class="small">Scene Mix (Char/Env/Diag/Txt)</div><div class="val">{smix['character_driven_storytelling_pct']}/{smix['environmental_storytelling_pct']}/{smix['animated_explanatory_diagrams_pct']}/{smix['text_based_information_pct']}%</div><div class="small">Target ~60 / 25 / 10 / 5%</div></div>
      <div class="metric"><div class="small">Narrator Inflection Gain</div><div class="val">+57% (E6)</div><div class="small">9.6 st (E2) → 14.3 st (E5) / 15.0 st (E6)</div></div>
      <div class="metric"><div class="small">V7.1 Credits Used</div><div class="val">{add_m['elevenlabs_credits_consumed_v7_1']:.0f} Credits</div><div class="small">{add_m['elevenlabs_remaining_account_credits']:,} credits remaining</div></div>
    </div>

    <h2>1. Direct Video Comparison: V7.1 Entertainment-First Director's Cut vs. V7 Presentation Baseline</h2>
    <div class="grid-2">
      <div class="card proposed-border">
        <div><strong>AFTER — V7.1 Entertainment-First Director's Cut ({dc_met['preview_duration_sec']:.1f}s @ 1080p24, E6 + Subtle Foley)</strong></div>
        <div class="small">Zero persistent headers · Background vintner/mason callbacks · Spy-hole shutter slam · Progressive 4 m² crowd + goat · Optional captions</div>
        <video controls preload="metadata" poster="latest.jpg" style="margin-top:0.5rem;">
          <source src="assets/preview_v7_1_directors_cut.mp4" type="video/mp4"/>
          <track kind="captions" src="assets/subtitles_v7_1_dc.vtt" srclang="en" label="English (Optional Subtitles)"/>
        </video>
        <div class="asset-hash">
          <code>assets/preview_v7_1_directors_cut.mp4</code> · SHA-256: <code>{dc_sha}</code> · {dc_mb} ·
          <code>{dc_met['audio_and_subtitles']['integrated_lufs']} LUFS</code> / <code>{dc_met['audio_and_subtitles']['true_peak_dbtp']} dBTP</code>
        </div>
        <div class="small">
          <a class="dl-link" href="assets/preview_v7_1_directors_cut.mp4">Download V7.1 Preview MP4</a> ·
          <a class="dl-link" href="assets/foley_only_v7_1_stem.mp3">Isolated Procedural Foley Stem (MP3)</a> ·
          <a class="dl-link" href="assets/subtitles_v7_1_dc.srt">Optional Subtitles (.SRT)</a>
        </div>
      </div>

      <div class="card">
        <div><strong style="color:var(--terra);">BEFORE — Corresponding V7 Presentation Material (Seg 05–07, 90.4s)</strong></div>
        <div class="small">Previous educational cut with persistent top banners, explanatory callout cards, 22s statistical slide, and flatter E2 narration</div>
        <video controls preload="metadata" style="margin-top:0.5rem;">
          <source src="assets/comparison_v7_seg05_07_baseline.mp4" type="video/mp4"/>
        </video>
        <div class="asset-hash">
          <code>assets/comparison_v7_seg05_07_baseline.mp4</code> · SHA-256: <code>{v7_sha}</code> · {v7_mb}
        </div>
        <div class="small"><a class="dl-link" href="v7.html">Open Complete Preserved V7 Page (v7.html)</a></div>
      </div>
    </div>

    <h2>2. Three Comparable 45–60s Narrator Auditions (Identical Text on Deep British Voice E)</h2>
    <div class="card">
      <div class="mono">IDENTICAL AUDITION SCRIPT ({aud_man['word_count']} WORDS · {aud_man['character_count']} CHARS):</div>
      <blockquote class="excerpt">{html.escape(aud_man['audition_text'])}</blockquote>
    </div>
    <div class="grid-3">{''.join(aud_cards_html)}</div>

    <h2>3. Before (V7) vs. After (V7.1) Visual De-Cluttering &amp; Show-Don't-Tell Comparisons</h2>
    {''.join(cmp_cards_html)}

    <h2>4. V7.1 Director's Cut Scene Breakdown ({dc_met['preview_duration_sec']:.1f}s)</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Scene</th><th>Window</th><th>Editorial Role</th><th>On-Screen Words</th><th>Action &amp; Visual Comedy</th></tr></thead>
        <tbody>{shots_rows}</tbody>
      </table>
    </div>

    <h2>5. Complete Entertainment-First Script Rewrite (All 10 Segments · 100% Claims Preserved)</h2>
    <div class="small" style="margin-bottom:0.6rem;">Full Markdown script: <a class="dl-link" href="script_v7_1_entertainment.md">script_v7_1_entertainment.md</a></div>
    <div class="grid-2">{seg_cards_html}</div>

    <h2>6. Updated Permanent Quality Scorecard (30/20/20/15/10/5 Weights) &amp; V7.1 Telemetry</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Category</th><th>Weight</th><th>Raw</th><th>Weighted</th><th>Evaluation Notes</th></tr></thead>
        <tbody>{rubric_rows}</tbody>
      </table>
    </div>
    <div class="card" style="margin-top:1rem;">
      <div class="mono">MEASURED V7.1 INCREMENTAL PRODUCTION TELEMETRY:</div>
      <ul class="small" style="color:var(--sand); line-height:1.7;">
        <li><strong>Script Rewrite &amp; Editorial Standards Update:</strong> <code>{add_m['additional_script_and_editorial_dev_sec']:.0f}s</code> ({add_m['additional_script_and_editorial_dev_sec']/60:.1f} min)</li>
        <li><strong>Procedural Foley Engine &amp; 6-Scene Comedy Choreography:</strong> <code>{add_m['additional_foley_and_scene_choreography_dev_sec']:.0f}s</code> ({add_m['additional_foley_and_scene_choreography_dev_sec']/60:.1f} min)</li>
        <li><strong>3 Narrator Auditions Synthesis &amp; Mastering (E2, E5, E6):</strong> <code>{add_m['narrator_auditions_synthesis_and_mastering_sec']:.1f}s</code></li>
        <li><strong>65.6s 1080p24 Preview Render &amp; Encode (2 vCPUs):</strong> <code>{add_m['directors_cut_rendering_and_encoding_sec']:.1f}s</code> (<code>{add_m['sec_per_frame_2vcpu']:.3f}s/frame</code> · <code>{add_m['mean_cpu_utilization_pct']}%</code> CPU)</li>
        <li><strong>Total Incremental V7.1 Elapsed Time:</strong> <code>{add_m['total_v7_1_additional_elapsed_sec']:.1f}s</code> (<strong>{add_m['total_v7_1_additional_elapsed_sec']/60:.1f} minutes</strong>)</li>
        <li><strong>ElevenLabs Credits Used in V7.1:</strong> <code>{add_m['elevenlabs_credits_consumed_v7_1']:.0f}</code> credits (<code>{add_m['elevenlabs_remaining_account_credits']:,}</code> remaining; full regeneration deferred until approved)</li>
        <li><strong>Antigravity Quota Status:</strong> {html.escape(add_m['antigravity_quota_status'])}</li>
      </ul>
      <div class="small">
        <a class="dl-link" href="v7_1_directors_cut_metrics.json">v7_1_directors_cut_metrics.json</a> ·
        <a class="dl-link" href="v7_1_auditions_manifest.json">v7_1_auditions_manifest.json</a> ·
        <a class="dl-link" href="qa_report_v7_1.json">qa_report_v7_1.json</a>
      </div>
    </div>
  </main>
</body>
</html>
"""

    (portal / "v7_1.html").write_text(page_html, encoding="utf-8")
    (portal / "index.html").write_text(page_html, encoding="utf-8")
    shutil.copy2(portal / "v7_1.html", exp_dir / "index.html")
    print(f"[build_v7_1_portal] Wrote review_portal/v7_1.html & updated root index.html; preserved v7.html & v6_1.html.")
    return {"v7_1_html": str(portal / "v7_1.html"), "index_html": str(portal / "index.html")}


if __name__ == "__main__":
    build_v71_qa_portal()
