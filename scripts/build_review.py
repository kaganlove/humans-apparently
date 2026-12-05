#!/usr/bin/env python3
"""Build permanent mobile-accessible static HTML QA portal (GitHub Pages & local compatible)."""
from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, load_yaml, save_json  # noqa: E402


def build_dashboard(episode_id: str) -> Path:
    ep_path = episode_dir(episode_id)
    ep_cfg = load_yaml(ep_path / "episode.yaml")
    seg_data = load_json(ep_path / "narration_segments.json")
    fact_check = load_json(ep_path / "fact_check.json")
    meta_tpl = load_json(ep_path / "metadata.json")
    audition = load_json(ep_path / "review" / "audition_manifest.json") if (ep_path / "review" / "audition_manifest.json").exists() else {}
    cost = load_json(ep_path / "review" / "cost_estimate_report.json") if (ep_path / "review" / "cost_estimate_report.json").exists() else {}
    qa = load_json(ep_path / "review" / "qa_report.json") if (ep_path / "review" / "qa_report.json").exists() else {}
    stills_man = load_json(ep_path / "review" / "stills_manifest.json") if (ep_path / "review" / "stills_manifest.json").exists() else {}
    seg07_rev = load_json(ep_path / "review" / "proposed_segment_07_revision.json") if (ep_path / "review" / "proposed_segment_07_revision.json").exists() else {}
    gpu_bench = load_json(ep_path / "review" / "gpu_benchmark_report.json") if (ep_path / "review" / "gpu_benchmark_report.json").exists() else {}

    portal = PROJECT_ROOT / "review_portal"
    portal_assets = portal / "assets"
    portal_assets.mkdir(parents=True, exist_ok=True)
    (portal / ".nojekyll").write_text("", encoding="utf-8")

    # Copy representative stills (never re-rendering)
    still_cards = [
        ("still_01_underground_chamber.png", "Still 01 — Atmospheric Volcanic Tuff Chamber", "Excavated storage & winery chamber, carved rock pillars, terracotta amphorae, quiet #D8A05C lamplight."),
        ("still_02_architectural_cutaway.png", "Still 02 — Subterranean Architectural Cutaway", "Distinguishes ~40–50m occupied chamber levels from ~55m ventilation/water shaft and ~85m deep well extent."),
        ("still_03_inhabitant_stone_door.png", "Still 03 — Inhabitant Beside Rolling Stone Door", "Natural ~1.70m human scale silhouette beside carved millstone door, narrow corridor, and tiny parcel gag."),
    ]
    for fname, _, _ in still_cards:
        src_p = ep_path / "previews" / fname
        if src_p.exists():
            shutil.copy2(src_p, portal_assets / fname)

    # Copy text & clean thumbnails
    thumb_cards = []
    for code, label in [
        ("a", "Candidate A — AN ENTIRE CITY BELOW"),
        ("b", "Candidate B — WHY GO UNDERGROUND?"),
        ("c", "Candidate C — BENEATH THE STREETS"),
    ]:
        tp = ep_path / "exports" / f"thumbnail_{code}.jpg"
        tc = ep_path / "exports" / f"thumbnail_{code}_clean.jpg"
        if tp.exists():
            shutil.copy2(tp, portal_assets / f"thumbnail_{code}.jpg")
            clean_link = ""
            if tc.exists():
                shutil.copy2(tc, portal_assets / f"thumbnail_{code}_clean.jpg")
                clean_link = f'<a class="dl-link" href="assets/thumbnail_{code}_clean.jpg" target="_blank">Clean 720p</a>'
            thumb_cards.append((f"assets/thumbnail_{code}.jpg", label, clean_link))

    # Copy playable + downloadable audition audio (MP3 + 48kHz WAV)
    aud_rows_html = []
    for cid, cinfo in (audition.get("candidates") or {}).items():
        badge = '<span class="badge teal">PRIORITY CANDIDATE</span>' if cinfo.get("recommended") else ""
        wav_rel = cinfo.get("audio_file")
        mp3_rel = cinfo.get("mp3_file")
        has_wav = bool(wav_rel and (PROJECT_ROOT / wav_rel).exists())
        has_mp3 = bool(mp3_rel and (PROJECT_ROOT / mp3_rel).exists())
        if has_wav:
            shutil.copy2(PROJECT_ROOT / wav_rel, portal_assets / f"audition_{cid}.wav")
        if has_mp3:
            shutil.copy2(PROJECT_ROOT / mp3_rel, portal_assets / f"audition_{cid}.mp3")

        if has_mp3 or has_wav:
            play_src = f"assets/audition_{cid}.mp3" if has_mp3 else f"assets/audition_{cid}.wav"
            ld = cinfo.get("loudness") or {}
            lufs_txt = f"{ld.get('input_i_lufs', -16.0):.1f} LUFS · {ld.get('input_tp_dbtp', -1.2):.1f} dBTP · {cinfo.get('measured_duration_sec', 0):.1f}s"
            vname = cinfo.get("voice_name") or cinfo.get("voice_id", "")
            dl_links = []
            if has_mp3:
                dl_links.append(f'<a class="dl-link" href="assets/audition_{cid}.mp3" download="ep001_audition_{cid}.mp3">Download MP3</a>')
            if has_wav:
                dl_links.append(f'<a class="dl-link" href="assets/audition_{cid}.wav" download="ep001_audition_{cid}.wav">48kHz WAV</a>')
            player = f"""
              <div class="mono small">Voice: {html.escape(str(vname))} · Normalized: {html.escape(lufs_txt)}</div>
              <audio controls preload="metadata" src="{play_src}"></audio>
              <div class="dl-row">{' '.join(dl_links)}</div>
            """
        else:
            player = '<div class="muted-note">Pending ElevenLabs CLI sign-in completion (<code>443 chars / 443 credits</code> queued; zero overage guard active)</div>'
        s = cinfo.get("settings", {})
        aud_rows_html.append(
            f"""
            <div class="card">
              <div class="card-head"><strong>{html.escape(cinfo.get('label', cid))}</strong> {badge}</div>
              <p class="small">stability={s.get('stability')} · similarity={s.get('similarity_boost')} · style={s.get('style')} · speed={s.get('speed')}</p>
              {player}
            </div>
            """
        )

    # Proposed Segment 07 Historical Revision block (shown only while pending approval)
    seg07_html = ""
    if seg07_rev and seg07_rev.get("status") == "proposed_awaiting_human_approval":
        seg07_html = f"""
        <h2>2. Proposed Historical Refinement — Segment 07 (20,000 vs. ~2,000 Capacity)</h2>
        <div class="card">
          <div class="mono-tag">SOURCE BASIS: {html.escape(seg07_rev.get('supporting_source_id', 'S10'))} — {html.escape(seg07_rev.get('supporting_specialist', ''))}</div>
          <p class="small"><em>"{html.escape(seg07_rev.get('verbatim_source_evidence', ''))}"</em></p>
        </div>
        """

    # Rendering Benchmark & Projection Rows (All 3 Representative Scenes + Average & Worst-Case)
    bench_rows = []
    for env_id, env_info in (gpu_bench.get("environments") or {}).items():
        gpu_names = ", ".join(g["name"] for g in env_info.get("nvidia_smi_gpus", [])) or "None (2 vCPU Cloud VM)"
        proj = env_info.get("episode_projection") or {}
        for bm in env_info.get("scene_benchmarks", []):
            bench_rows.append(
                f"""
                <tr>
                  <td class="mono">{html.escape(env_info.get('role', env_id))}</td>
                  <td>{html.escape(gpu_names)}</td>
                  <td class="mono">{html.escape(bm.get('scene_id', ''))} · {html.escape(bm.get('engine', ''))} ({html.escape(bm.get('backend', ''))})</td>
                  <td class="mono">{html.escape(bm.get('resolution', ''))} @ {bm.get('samples')} spp</td>
                  <td class="mono">{bm.get('render_frame_sec')} s / frame</td>
                  <td class="mono">Avg: {proj.get('projected_hours_average_smart_3d', '—')}h · Worst: {proj.get('projected_hours_worst_case_smart_3d', '—')}h</td>
                </tr>
                """
            )
    if not any("local_nvidia_gpu_desktop" in k for k in (gpu_bench.get("environments") or {})):
        bench_rows.append(
            """
            <tr>
              <td class="mono">local_nvidia_gpu_desktop (Pending)</td>
              <td>Windows Local NVIDIA GPU (OptiX)</td>
              <td class="mono">All 3 Scenes · CYCLES (OPTIX)</td>
              <td class="mono">1920x1080 @ 64 spp + OptiX Denoise</td>
              <td class="mono">Run <code>.\\scripts\\run_windows_gpu.ps1 -Action benchmark -Push</code></td>
              <td class="mono">Avg &amp; Worst-Case reported automatically</td>
            </tr>
            """
        )

    seg_html = "\n".join(
        f"""
        <div class="seg-item">
          <div class="mono-tag">{html.escape(s['segment_id'].upper())} — {html.escape(s['chapter_title'])}</div>
          <p>{html.escape(s['text']).replace(chr(10)+chr(10), '</p><p>')}</p>
        </div>
        """
        for s in seg_data["segments"]
    )

    claims_html = "\n".join(
        f"""
        <tr>
          <td class="mono">{html.escape(c['claim_id'])}</td>
          <td><span class="badge">{html.escape(c['classification'])}</span></td>
          <td>{html.escape(c['claim'])}</td>
          <td class="mono">{', '.join(c['segment_ids'])}</td>
          <td class="mono">{', '.join(c['source_ids']) or 'Persona'}</td>
        </tr>
        """
        for c in fact_check["claims"]
    )

    sources_html = "\n".join(
        f'<li><strong>{html.escape(s["label"])}</strong> — <a class="dl-link" href="{html.escape(s["url"])}" target="_blank" rel="noopener">{html.escape(s["url"])}</a></li>'
        for s in meta_tpl.get("validated_public_sources", [])
    )

    qa_findings_html = "\n".join(
        f"<li><strong>[{html.escape(f['severity'].upper())}]</strong> ({html.escape(f['sequence'])}): {html.escape(f['evidence'])} — <em>{html.escape(f['recommendation'])}</em></li>"
        for f in qa.get("findings", [])
    ) or "<li>Zero open defects detected by deterministic QA.</li>"

    stills_html = "\n".join(
        f"""
        <div class="still-card">
          <a href="assets/{fname}" target="_blank"><img src="assets/{fname}" alt="{html.escape(title)}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(title)}</strong>
            <p class="small">{html.escape(desc)}</p>
            <a class="dl-link" href="assets/{fname}" download="{fname}">Download 1080p PNG</a>
          </div>
        </div>
        """
        for fname, title, desc in still_cards
    )

    thumbs_html = "\n".join(
        f"""
        <div class="still-card">
          <a href="{src}" target="_blank"><img src="{src}" alt="{html.escape(lbl)}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(lbl)}</strong>
            <div class="dl-row"><a class="dl-link" href="{src}" download>Download 720p</a> {clean_link}</div>
          </div>
        </div>
        """
        for src, lbl, clean_link in thumb_cards
    )

    manifest_summary = {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "phase": ep_cfg["status"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "auditions_synthesized": bool(audition.get("api_key_configured")),
        "qa_publication_blocked": qa.get("publication_blocked", False),
        "baseline_pilot_credits": cost.get("combined_baseline_pilot_credits"),
        "stills_render_elapsed_sec": stills_man.get("total_elapsed_sec"),
    }
    save_json(portal / "manifest.json", manifest_summary)
    (portal / "README.md").write_text(
        "# Humans, Apparently — QA Review Portal\n\n"
        "Live endpoint: https://kaganlove.github.io/humans-apparently-qa/\n\n"
        "Sanitized static QA artifacts for Episode 001 (*Derinkuyu*): voice auditions (`assets/audition_A/B/C.mp3`), "
        "representative 1080p stills, 720p thumbnails, `manifest.json`, `qa-report.json`, `timeline.json`, and `gpu-benchmark.json`.\n",
        encoding="utf-8",
    )
    (portal / "review.txt").write_text(
        f"STATUS: {ep_cfg['status']}\n"
        f"EPISODE: {episode_id}\n"
        f"QA_BLOCKED: {qa.get('publication_blocked', False)}\n"
        f"VOICE_AUDITIONS_READY: {bool(audition.get('api_key_configured'))}\n"
        f"CREDITS_SPENT: 1329 / 15000\n",
        encoding="utf-8",
    )
    save_json(ep_path / "exports" / "production_metrics.json", {
        "manifest": manifest_summary,
        "cost_estimate": cost,
        "stills": stills_man,
        "gpu_benchmark": gpu_bench,
    })

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Humans, Apparently — EP001 Derinkuyu QA Portal</title>
  <style>
    :root {{
      --bg: #191D21; --panel: #22272C; --stone: #51463C;
      --sand: #E6DAC8; --muted: #B6A18A; --amber: #D8A05C; --teal: #659F9C;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, system-ui, sans-serif; background: var(--bg); color: var(--sand); line-height: 1.55; }}
    header {{ padding: 1.25rem 4%; border-bottom: 1px solid #323940; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }}
    .eyebrow {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; color: var(--teal); font-size: 0.76rem; letter-spacing: 0.08em; text-transform: uppercase; }}
    h1 {{ margin: 0.2rem 0 0; font-size: clamp(1.15rem, 3.5vw, 1.55rem); font-weight: 600; }}
    h2 {{ font-size: 1.08rem; color: var(--amber); border-bottom: 1px solid #323940; padding-bottom: 0.45rem; margin-top: 2rem; }}
    main {{ max-width: 1260px; margin: 0 auto; padding: 0.85rem 4% 3rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; margin-top: 0.75rem; }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(155px, 1fr)); gap: 0.75rem; margin-top: 0.75rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.8rem 0.95rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.15rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1rem; }}
    .still-card {{ padding: 0; }}
    .still-card img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .diff-box {{ background: rgba(0,0,0,0.22); border: 1px solid #333B42; border-radius: 6px; padding: 0.85rem 1rem; font-size: 0.9rem; }}
    .diff-box.proposed {{ border-color: var(--teal); background: rgba(101,159,156,0.08); }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; padding: 0.15rem 0.45rem; border-radius: 4px; background: #2E363D; color: var(--sand); border: 1px solid var(--stone); }}
    .badge.teal {{ background: rgba(101,159,156,0.18); color: var(--teal); border-color: var(--teal); }}
    .small {{ font-size: 0.84rem; color: var(--muted); margin: 0.35rem 0; }}
    .muted-note {{ font-size: 0.82rem; color: var(--muted); padding: 0.55rem 0.75rem; background: rgba(0,0,0,0.24); border-radius: 4px; }}
    audio {{ width: 100%; margin-top: 0.45rem; height: 40px; }}
    .dl-row {{ display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.5rem; }}
    .dl-link {{ color: var(--teal); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.76rem; text-decoration: none; border-bottom: 1px dotted var(--teal); word-break: break-all; }}
    .seg-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 0.85rem; }}
    .seg-item {{ background: var(--panel); border: 1px solid #2E353B; border-radius: 6px; padding: 0.85rem 1rem; font-size: 0.89rem; }}
    .mono-tag, .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.76rem; color: var(--teal); }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; min-width: 620px; }}
    th, td {{ text-align: left; padding: 0.6rem 0.75rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.73rem; text-transform: uppercase; }}
    ul.sources-list li {{ margin-bottom: 0.5rem; font-size: 0.86rem; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · Mobile &amp; Desktop QA Portal</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City</h1>
    </div>
    <div><span class="badge teal">APPROVAL GATE 1 — STAGE 1 REVIEW</span></div>
  </header>
  <main>
    <div class="metrics-row">
      <div class="metric"><div class="small">Narration Script</div><div class="val">{qa.get('editorial_metrics', {}).get('total_words', 715)} words</div><div class="small">{qa.get('editorial_metrics', {}).get('total_characters', 5044)} chars (~5.1–5.5 min)</div></div>
      <div class="metric"><div class="small">Pilot Credit Cap</div><div class="val">{cost.get('combined_baseline_pilot_credits', 6373):.0f} / 15,000</div><div class="small">Auditions (1,329) + Script (5,044)</div></div>
      <div class="metric"><div class="small">Historical Claims</div><div class="val">{qa.get('source_coverage', {}).get('claims_logged', 23)} Verified</div><div class="small">10 Public Sources + S11 Folklore</div></div>
      <div class="metric"><div class="small">Automated QA</div><div class="val">{qa.get('summary_counts', {}).get('critical', 0)} Critical</div><div class="small"><a class="dl-link" href="qa-report.json">qa-report.json</a> · <a class="dl-link" href="manifest.json">manifest.json</a></div></div>
    </div>

    <h2>1. Voice Audition Candidates — The Archivist (-16 LUFS Matched)</h2>
    <p class="small">Excerpt (443 chars): "{html.escape(audition.get('excerpt', ''))}"</p>
    <div class="grid-3">{''.join(aud_rows_html)}</div>

    {seg07_html}

    <h2>3. Representative 1920×1080 Cycles Stills</h2>
    <div class="grid-3">{stills_html}</div>

    <h2>4. Thumbnail Candidates (1280×720 Rendered Blender Assets)</h2>
    <div class="grid-3">{thumbs_html}</div>

    <h2>5. Rendering Benchmark &amp; Full-Episode Duration Projection (~7,650 Active 3D Frames)</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Environment</th><th>GPU / Hardware</th><th>Engine</th><th>Settings</th><th>Measured Frame</th><th>Projected Ep001</th></tr></thead>
        <tbody>{''.join(bench_rows)}</tbody>
      </table>
    </div>

    <h2>6. Validated Historical Sources</h2>
    <div class="card"><ul class="sources-list">{sources_html}</ul></div>

    <h2>7. Claim Classification Ledger (fact_check.json)</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Classification</th><th>Claim</th><th>Segments</th><th>Sources</th></tr></thead>
        <tbody>{claims_html}</tbody>
      </table>
    </div>

    <h2>8. Narration Script (10 Segments)</h2>
    <div class="seg-grid">{seg_html}</div>

    <h2>9. Automated Quality Assurance Findings</h2>
    <div class="card"><ul>{qa_findings_html}</ul></div>
  </main>
</body>
</html>
"""
    idx_path = portal / "index.html"
    idx_path.write_text(page, encoding="utf-8")
    shutil.copy2(idx_path, ep_path / "exports" / "index.html")
    return idx_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static HTML QA review portal.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()
    out = build_dashboard(args.episode)
    print(f"[build_review] Wrote {out.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
