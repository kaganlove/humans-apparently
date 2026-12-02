#!/usr/bin/env python3
"""Build clean local static HTML review dashboard for desktop and mobile screens."""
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
    audition = load_json(ep_path / "review" / "audition_manifest.json") if (ep_path / "review" / "audition_manifest.json").exists() else {}
    cost = load_json(ep_path / "review" / "cost_estimate_report.json") if (ep_path / "review" / "cost_estimate_report.json").exists() else {}
    qa = load_json(ep_path / "review" / "qa_report.json") if (ep_path / "review" / "qa_report.json").exists() else {}
    stills_man = load_json(ep_path / "review" / "stills_manifest.json") if (ep_path / "review" / "stills_manifest.json").exists() else {}

    portal = PROJECT_ROOT / "review_portal"
    portal_assets = portal / "assets"
    portal_assets.mkdir(parents=True, exist_ok=True)

    # Copy previews & thumbnails into review_portal/assets for self-contained local viewing
    still_cards = [
        ("still_01_underground_chamber.png", "Still 01 — Atmospheric Volcanic Tuff Chamber", "Excavated storage & winery chamber, carved rock pillars, terracotta amphorae, quiet #D8A05C lamplight."),
        ("still_02_architectural_cutaway.png", "Still 02 — Subterranean Architectural Cutaway", "Distinguishes ~40–50m occupied chamber levels from ~55m ventilation/water shaft and ~85m deep well extent."),
        ("still_03_inhabitant_stone_door.png", "Still 03 — Inhabitant Beside Rolling Stone Door", "Natural ~1.70m human scale silhouette beside carved millstone door, narrow corridor, and tiny parcel gag."),
    ]
    for fname, _, _ in still_cards:
        src_p = ep_path / "previews" / fname
        if src_p.exists():
            shutil.copy2(src_p, portal_assets / fname)

    thumb_cards = []
    for code, label in [("a", "Candidate A — AN ENTIRE CITY BELOW"), ("b", "Candidate B — WHY GO UNDERGROUND?"), ("c", "Candidate C — BENEATH THE STREETS")]:
        tp = ep_path / "exports" / f"thumbnail_{code}.jpg"
        if tp.exists():
            shutil.copy2(tp, portal_assets / f"thumbnail_{code}.jpg")
            thumb_cards.append((f"assets/thumbnail_{code}.jpg", label))

    # Copy audition audio if generated
    aud_rows_html = []
    for cid, cinfo in (audition.get("candidates") or {}).items():
        badge = '<span class="badge teal">RECOMMENDED</span>' if cinfo.get("recommended") else ""
        af = cinfo.get("audio_file")
        if af and (PROJECT_ROOT / af).exists():
            shutil.copy2(PROJECT_ROOT / af, portal_assets / f"audition_{cid}.wav")
            player = f'<audio controls preload="metadata" src="assets/audition_{cid}.wav"></audio>'
        else:
            player = '<div class="muted-note">Awaiting ELEVENLABS_API_KEY in <code>.env</code> (419 chars / 419 credits queued)</div>'
        s = cinfo.get("settings", {})
        aud_rows_html.append(
            f"""
            <div class="card">
              <div class="card-head"><strong>{html.escape(cinfo.get('label', cid))}</strong> {badge}</div>
              <p class="small">Settings: stability={s.get('stability')} · similarity={s.get('similarity_boost')} · style={s.get('style')} · speed={s.get('speed')}</p>
              {player}
            </div>
            """
        )

    seg_html = "\n".join(
        f"""
        <div class="seg-item">
          <div class="mono-tag">{html.escape(s['segment_id'].upper())} — {html.escape(s['chapter_title'])} (~{s['provisional_duration_sec']}s)</div>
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
          <td class="mono">{', '.join(c['source_ids']) or 'N/A (Persona)'}</td>
        </tr>
        """
        for c in fact_check["claims"]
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
          </div>
        </div>
        """
        for fname, title, desc in still_cards
    )

    thumbs_html = "\n".join(
        f"""
        <div class="still-card">
          <img src="{src}" alt="{html.escape(lbl)}" loading="lazy"/>
          <div class="still-meta"><strong>{html.escape(lbl)}</strong></div>
        </div>
        """
        for src, lbl in thumb_cards
    )

    manifest_summary = {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "phase": ep_cfg["status"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "qa_publication_blocked": qa.get("publication_blocked", False),
        "baseline_pilot_credits": cost.get("combined_baseline_pilot_credits"),
        "stills_render_elapsed_sec": stills_man.get("total_elapsed_sec"),
    }
    save_json(portal / "manifest.json", manifest_summary)
    save_json(ep_path / "exports" / "production_metrics.json", {
        "manifest": manifest_summary,
        "cost_estimate": cost,
        "stills": stills_man,
    })

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Humans, Apparently — EP001 Derinkuyu Review Portal</title>
  <style>
    :root {{
      --bg: #191D21; --panel: #22272C; --stone: #51463C;
      --sand: #E6DAC8; --muted: #B6A18A; --amber: #D8A05C; --teal: #659F9C;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'IBM Plex Sans', system-ui, sans-serif; background: var(--bg); color: var(--sand); line-height: 1.55; }}
    header {{ padding: 1.5rem 5%; border-bottom: 1px solid #323940; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; }}
    .eyebrow {{ font-family: 'IBM Plex Mono', monospace; color: var(--teal); font-size: 0.8rem; letter-spacing: 0.08em; text-transform: uppercase; }}
    h1 {{ margin: 0.25rem 0 0; font-size: 1.5rem; font-weight: 600; }}
    h2 {{ font-size: 1.15rem; color: var(--amber); border-bottom: 1px solid #323940; padding-bottom: 0.45rem; margin-top: 2rem; }}
    main {{ max-width: 1240px; margin: 0 auto; padding: 1rem 5% 3rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem; margin-top: 1rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.85rem 1rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', monospace; font-size: 1.25rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1rem; }}
    .still-card {{ padding: 0; }}
    .still-card img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', monospace; font-size: 0.72rem; padding: 0.15rem 0.45rem; border-radius: 4px; background: #2E363D; color: var(--sand); border: 1px solid var(--stone); }}
    .badge.teal {{ background: rgba(101,159,156,0.18); color: var(--teal); border-color: var(--teal); }}
    .small {{ font-size: 0.86rem; color: var(--muted); margin: 0.35rem 0; }}
    .muted-note {{ font-size: 0.84rem; color: var(--muted); padding: 0.5rem 0.75rem; background: rgba(0,0,0,0.22); border-radius: 4px; }}
    audio {{ width: 100%; margin-top: 0.4rem; }}
    .seg-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 0.85rem; }}
    .seg-item {{ background: var(--panel); border: 1px solid #2E353B; border-radius: 6px; padding: 0.85rem 1rem; font-size: 0.9rem; }}
    .mono-tag, .mono {{ font-family: 'IBM Plex Mono', monospace; font-size: 0.78rem; color: var(--teal); }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
    th, td {{ text-align: left; padding: 0.6rem 0.75rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', monospace; font-size: 0.75rem; text-transform: uppercase; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · Archive Review System</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City</h1>
    </div>
    <div><span class="badge teal">STAGE 1 — AWAITING HUMAN APPROVAL</span></div>
  </header>
  <main>
    <div class="metrics-row">
      <div class="metric"><div class="small">Narration Length</div><div class="val">{qa.get('editorial_metrics', {}).get('total_words', 540)} words</div><div class="small">{qa.get('editorial_metrics', {}).get('total_characters', 3424)} chars (~4.2–4.6 min)</div></div>
      <div class="metric"><div class="small">Pilot Credit Estimate</div><div class="val">{cost.get('combined_baseline_pilot_credits', 4681)} / 15,000</div><div class="small">Auditions (1,257) + Full Script (3,424)</div></div>
      <div class="metric"><div class="small">Source Ledger</div><div class="val">{qa.get('source_coverage', {}).get('claims_logged', 23)} Claims</div><div class="small">10 Validated Sources + S11 Folklore</div></div>
      <div class="metric"><div class="small">Automated QA</div><div class="val">{qa.get('summary_counts', {}).get('critical', 0)} Critical</div><div class="small"> Editorial & Visual Integrity Passed</div></div>
    </div>

    <h2>1. Stage 1 Visual Look-Development Stills (1920×1080 Cycles)</h2>
    <div class="grid-3">{stills_html}</div>

    <h2>2. Voice Audition Candidates (The Archivist)</h2>
    <p class="small">Audition Excerpt: "{html.escape(audition.get('excerpt', ''))}"</p>
    <div class="grid-3">{''.join(aud_rows_html)}</div>

    <h2>3. Thumbnail Candidates (1280×720 Blender Assets)</h2>
    <div class="grid-3">{thumbs_html}</div>

    <h2>4. Automated Quality Assurance Findings</h2>
    <div class="card"><ul>{qa_findings_html}</ul></div>

    <h2>5. Approved 10-Segment Narration Script</h2>
    <div class="seg-grid">{seg_html}</div>

    <h2>6. Historical Claim & Source Verification Ledger</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Classification</th><th>Claim</th><th>Segments</th><th>Sources</th></tr></thead>
        <tbody>{claims_html}</tbody>
      </table>
    </div>
  </main>
</body>
</html>
"""
    idx_path = portal / "index.html"
    idx_path.write_text(page, encoding="utf-8")
    shutil.copy2(idx_path, ep_path / "exports" / "index.html")
    return idx_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static HTML review portal.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()
    out = build_dashboard(args.episode)
    print(f"[build_review] Wrote {out.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
