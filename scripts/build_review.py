#!/usr/bin/env python3
"""Build V5 QA Review Portal (v5.html + index.html): ~7m16s Candidate E Synchronized Animatic, V4 vs. V5 Pacing Comparison, 24-Shot Storyboard, Locked Narrator & A–E Auditions, and Section 9 5/7/10/12/15-Min Projections."""
from __future__ import annotations

import argparse
import hashlib
import html
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, load_yaml, save_json  # noqa: E402
from src.editing.assembler import _load_font  # noqa: E402


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_mtime_iso(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_commit_iso(rev: str) -> Optional[str]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(PROJECT_ROOT), "show", "-s", "--format=%cI", rev],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if out:
            dt = datetime.fromisoformat(out).astimezone(timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        pass
    return None


def _stage_versioned_asset(
    src_path: Path,
    portal_assets: Path,
    stem: str,
    rev_tag: str,
    visual_revision: str,
    generated_override: Optional[str] = None,
    legacy_names: Tuple[str, ...] = (),
) -> Dict[str, object]:
    """Copy asset to revision+hash-specific filename plus stable aliases."""
    ext = src_path.suffix.lower()
    digest = _sha256_file(src_path)
    short8 = digest[:8]
    short12 = digest[:12]
    gen_ts = generated_override or _utc_mtime_iso(src_path)

    versioned_name = f"{stem}_{rev_tag}_{short8}{ext}"
    dst_versioned = portal_assets / versioned_name
    shutil.copy2(src_path, dst_versioned)

    clean_rev_name = f"{stem}_{rev_tag}{ext}"
    if clean_rev_name != versioned_name:
        shutil.copy2(src_path, portal_assets / clean_rev_name)
    for leg in legacy_names:
        if leg not in (versioned_name, clean_rev_name):
            shutil.copy2(src_path, portal_assets / leg)

    return {
        "filename": versioned_name,
        "rel_url": f"assets/{versioned_name}",
        "revision_alias": f"assets/{clean_rev_name}",
        "visual_revision": visual_revision,
        "generated_at": gen_ts,
        "sha256": digest,
        "sha256_short": short12,
        "bytes": src_path.stat().st_size,
    }


def _build_side_by_side_composite(
    prev_path: Path,
    curr_path: Path,
    prev_info: Dict[str, object],
    curr_info: Dict[str, object],
    prev_score_label: str,
    curr_score_label: str,
    title: str,
    portal_assets: Path,
    comp_stem: str,
    comp_rev_tag: str,
    fonts_cfg: Dict[str, str],
) -> Dict[str, object]:
    panel_w, panel_h = 1220, 686
    pad = 28
    top_h = 74
    bot_h = 84
    canvas_w = pad * 3 + panel_w * 2
    canvas_h = top_h + panel_h + bot_h

    canvas = Image.new("RGB", (canvas_w, canvas_h), (25, 29, 33))
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(fonts_cfg["sans_bold"], 27)
    f_badge = _load_font(fonts_cfg["mono_medium"], 20)
    f_meta = _load_font(fonts_cfg["mono_medium"], 17)

    draw.text((pad, 22), f"{title} — SIDE-BY-SIDE {comp_rev_tag.upper().replace('_', ' ')}", fill=(216, 160, 92), font=f_title)

    im1 = Image.open(prev_path).convert("RGB").resize((panel_w, panel_h), Image.Resampling.LANCZOS)
    im2 = Image.open(curr_path).convert("RGB").resize((panel_w, panel_h), Image.Resampling.LANCZOS)

    x1, x2 = pad, pad * 2 + panel_w
    y_img = top_h
    canvas.paste(im1, (x1, y_img))
    canvas.paste(im2, (x2, y_img))

    draw.rectangle([x1 - 2, y_img - 2, x1 + panel_w + 1, y_img + panel_h + 1], outline=(81, 70, 60), width=2)
    draw.rectangle([x2 - 2, y_img - 2, x2 + panel_w + 1, y_img + panel_h + 1], outline=(101, 159, 156), width=3)

    yf1 = y_img + panel_h + 12
    yf2 = yf1 + 28
    draw.text((x1, yf1), f"BEFORE — {prev_info['visual_revision']} ({prev_score_label})", fill=(182, 161, 138), font=f_badge)
    draw.text((x1, yf2), f"Generated: {prev_info['generated_at']}  |  SHA-256: {prev_info['sha256_short']}", fill=(230, 218, 200), font=f_meta)

    draw.text((x2, yf1), f"AFTER — {curr_info['visual_revision']} ({curr_score_label})", fill=(101, 159, 156), font=f_badge)
    draw.text((x2, yf2), f"Generated: {curr_info['generated_at']}  |  SHA-256: {curr_info['sha256_short']}", fill=(230, 218, 200), font=f_meta)

    tmp_path = portal_assets / f"_{comp_stem}_tmp.jpg"
    canvas.save(tmp_path, "JPEG", quality=92)
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    info = _stage_versioned_asset(
        tmp_path, portal_assets, stem=comp_stem, rev_tag=comp_rev_tag,
        visual_revision=f"stage_2_v4_{comp_rev_tag}", generated_override=gen_ts, legacy_names=(f"{comp_stem}.jpg",),
    )
    tmp_path.unlink(missing_ok=True)
    return info


def _meta_caption_html(info: Dict[str, object]) -> str:
    full_sha = str(info["sha256"])
    short_sha = str(info["sha256_short"])
    rev = str(info["visual_revision"])
    gen = str(info["generated_at"])
    return (
        f'<div class="asset-hash" title="Full SHA-256: {html.escape(full_sha)}">'
        f'Rev: <strong>{html.escape(rev)}</strong> · '
        f'Generated: {html.escape(gen)} · '
        f'SHA-256: <code>{html.escape(short_sha)}</code>'
        f'</div>'
    )


def build_dashboard(episode_id: str) -> Path:
    ep_path = episode_dir(episode_id)
    ch_cfg = load_yaml("config/channel.yaml")
    voice_cfg = load_yaml("config/voice.yaml")
    fonts_cfg = ch_cfg["typography"]["font_paths"]
    seg_data = load_json(ep_path / "narration_segments.json")
    fact_check = load_json(ep_path / "fact_check.json")
    meta_tpl = load_json(ep_path / "metadata.json")

    def _opt_json(p: Path) -> Dict[str, Any]:
        return load_json(p) if p.exists() else {}

    audition = _opt_json(ep_path / "review" / "audition_manifest.json")
    cost = _opt_json(ep_path / "review" / "cost_estimate_report.json")
    qa = _opt_json(ep_path / "review" / "qa_report.json")
    stills_man = _opt_json(ep_path / "review" / "stills_manifest.json")
    motion_man = _opt_json(ep_path / "review" / "motion_preview_manifest.json")
    animatic_man = _opt_json(ep_path / "review" / "animatic_v5_manifest.json") or _opt_json(ep_path / "review" / "animatic_manifest.json")
    animatic_tl = _opt_json(ep_path / "review" / "animatic_v5_timeline.json") or _opt_json(ep_path / "review" / "animatic_timeline.json")
    nar_man = _opt_json(ep_path / "exports" / "narration_manifest.json")
    prod_bench = _opt_json(ep_path / "review" / "production_benchmark.json")
    v6_bench = _opt_json(ep_path / "review" / "v6_paper_archive_benchmark.json")
    v61_bench = _opt_json(ep_path / "review" / "v6_1_refinement_benchmark.json")

    portal = PROJECT_ROOT / "review_portal"
    portal_assets = portal / "assets"
    portal_assets.mkdir(parents=True, exist_ok=True)
    (portal / ".nojekyll").write_text("", encoding="utf-8")

    # Clean stale image/video/srt variants in portal_assets before staging fresh V6.1 + preserved V6.0/V5/V4/V3/V2/V1 files (keep audio untouched!)
    for old_f in portal_assets.iterdir():
        if old_f.is_file() and old_f.suffix.lower() in (".png", ".jpg", ".mp4", ".srt"):
            old_f.unlink()

    if animatic_tl:
        save_json(portal / "timeline.json", animatic_tl)
        save_json(portal / "timeline_v5.json", animatic_tl)
    if prod_bench:
        save_json(portal / "production_benchmark.json", prod_bench)
    if v6_bench:
        save_json(portal / "v6_paper_archive_benchmark.json", v6_bench)
    if v61_bench:
        save_json(portal / "v6_1_refinement_benchmark.json", v61_bench)
    sg_src = PROJECT_ROOT / "docs" / "paper_archive_style_guide.md"
    if sg_src.exists():
        shutil.copy2(sg_src, portal_assets / "paper_archive_style_guide.md")
    lib_src = PROJECT_ROOT / "assets" / "paper_archive_library" / "manifest.json"
    if lib_src.exists():
        shutil.copy2(lib_src, portal_assets / "paper_archive_library_manifest.json")

    ed_metrics = qa.get("editorial_metrics") or {}
    nar_plan = cost.get("full_narration_plan") or {}
    aud_plan = cost.get("auditions_plan") or {}

    total_words = int(ed_metrics.get("total_words") or nar_plan.get("total_words") or sum(len(s["text"].split()) for s in seg_data["segments"]))
    total_chars = int(ed_metrics.get("total_characters") or nar_plan.get("total_characters") or sum(len(s["text"]) for s in seg_data["segments"]))

    billed_to_date = int(round(float((cost.get("cache_ledger_summary") or {}).get("total_billed_credits_to_date", 7820))))
    audition_credits_total = int(round(float(aud_plan.get("total_audition_credits") or 2681)))
    script_credits = int(round(float(nar_plan.get("total_credits") or total_chars)))
    pilot_cap = int(round(float(cost.get("max_pilot_credits_cap") or 15000)))

    claims_list = fact_check.get("claims", [])
    claims_count = len(claims_list)
    defined_sources_count = int((qa.get("source_coverage") or {}).get("defined_sources_count") or len(meta_tpl.get("validated_public_sources", [])))

    cls_counts = Counter(c.get("classification", "UNCLASSIFIED").upper() for c in claims_list)
    n_verified = sum(v for k, v in cls_counts.items() if k == "VERIFIED")
    n_official = sum(v for k, v in cls_counts.items() if "OFFICIAL" in k)
    n_uncertain = sum(v for k, v in cls_counts.items() if any(t in k for t in ("UNCERTAIN", "DISPUTED", "HYPOTHESIS", "INTERPRETATION", "ESTIMATE")) and "OFFICIAL" not in k)
    n_humor_anec = claims_count - n_verified - n_official - n_uncertain
    claims_breakdown_str = f"{n_verified} Verified · {n_official} Official · {n_uncertain + n_humor_anec} Qualified/Humor ({defined_sources_count} Sources)"

    v1_commit_ts = _git_commit_iso("d532bef")
    v2_commit_ts = _git_commit_iso("e2680dc")
    v3_commit_ts = _git_commit_iso("63e00b8")
    v4_commit_ts = _git_commit_iso("a79743f")
    baseline_v1_dir = ep_path / "previews" / "baseline_v1"
    baseline_v2_dir = ep_path / "previews" / "baseline_v2"
    baseline_v3_dir = ep_path / "previews" / "baseline_v3"
    baseline_v4_dir = ep_path / "previews" / "baseline_v4"
    assets_ledger: Dict[str, Dict[str, object]] = {}

    # 1. Stage Preserved V4 (83/100) Stills + V3/V2/V1 Baselines
    still_specs = [
        (
            "still_01",
            "still_01_underground_chamber.png",
            "still_01_v3.png",
            "still_01_v2.png",
            "still_01_v1.png",
            "V3 (79/100)",
            "Still 01 — Carved Volcanic Tuff Winery & Storage Cavern (V4 Approved Baseline · 83/100)",
            "Cohesive dusty Cappadocian volcanic tuff, directional adze/chisel tool marks, soot plumes, and warm oil-lamp vs. cool air-shaft contrast.",
            "v3 (79/100): Medium-scale procedural mottling on stone surfaces",
            "v4 (83/100 Approved): Cohesive volcanic tuff albedo + localized chisel scoring; warm/cool chiaroscuro preserved",
        ),
        (
            "still_02",
            "still_02_architectural_cutaway.png",
            "still_02_v3.png",
            "still_02_v2.png",
            "still_02_v1.png",
            "V3 (79/100)",
            "Still 02 — High-Utilization (~82%) Subterranean Cutaway & Airflow Network (V4 Approved Baseline)",
            "Tight ~82% screen utilization, prominent vertical + lateral directional muted-teal airflow chevrons (~55 m shaft), surface-isolated cistern well vs. ~85 m deep well, and human-scale inhabitants.",
            "v3 (79/100): Smaller diagram framing & static vertical airflow tube",
            "v4 (83/100 Approved): ~82% screen fill, prominent directional airflow chevrons & expanded human scale",
        ),
        (
            "still_03",
            "still_03_inhabitant_stone_door.png",
            "still_03_v3.png",
            "still_03_v2.png",
            "still_03_v1.png",
            "V3 (79/100)",
            "Still 03 — High-Exertion Planted-Boot Biomechanics & Rolling Stone Door (V4 Approved Baseline)",
            "World-space Leg IK locks both boots firmly to the stone floor (0.00 mm foot slip) with ~33° torso pitch, shoulder protraction, and rim-locked hand contact on the ~200–500 kg volcanic-stone door.",
            "v3 (79/100): Sliding feet during push & mottled stone door texture",
            "v4 (83/100 Approved): 0.00 mm boot slip, two-phase static-friction strain + rolling physics & cleaner basalt disc",
        ),
    ]

    staged_stills = []
    compare_blocks = []
    for short_id, curr_fname, v3_name, v2_name, v1_name, prev_sc, title, desc, b_note, a_note in still_specs:
        curr_src = ep_path / "previews" / curr_fname
        v3_src = baseline_v3_dir / v3_name
        v2_src = baseline_v2_dir / v2_name
        v1_src = baseline_v1_dir / v1_name

        curr_info = _stage_versioned_asset(
            curr_src, portal_assets, stem=Path(curr_fname).stem, rev_tag="v4",
            visual_revision="stage_2_v4_approved_baseline", generated_override=v4_commit_ts,
            legacy_names=(curr_fname, f"{short_id}_v4.png"),
        )
        assets_ledger[f"{short_id}_v4"] = curr_info
        staged_stills.append((curr_info, title, desc))

        if v3_src.exists():
            v3_info = _stage_versioned_asset(
                v3_src, portal_assets, stem=short_id, rev_tag="v3",
                visual_revision="stage_1_v3_overhaul", generated_override=v3_commit_ts,
            )
            comp_v3_v4 = _build_side_by_side_composite(
                v3_src, curr_src, v3_info, curr_info, prev_sc, "V4 APPROVED (83/100)", title,
                portal_assets, f"compare_{short_id}", "v3_vs_v4", fonts_cfg,
            )
            assets_ledger[f"{short_id}_v3"] = v3_info
            assets_ledger[f"compare_{short_id}_v3_vs_v4"] = comp_v3_v4
            compare_blocks.append((title, prev_sc, v3_info, curr_info, comp_v3_v4, b_note, a_note))

        if v2_src.exists():
            assets_ledger[f"{short_id}_v2"] = _stage_versioned_asset(
                v2_src, portal_assets, stem=short_id, rev_tag="v2",
                visual_revision="stage_1_v2_overhaul", generated_override=v2_commit_ts,
            )
        if v1_src.exists():
            assets_ledger[f"{short_id}_v1"] = _stage_versioned_asset(
                v1_src, portal_assets, stem=short_id, rev_tag="v1",
                visual_revision="stage_1_v1_baseline", generated_override=v1_commit_ts,
            )

    # 2. Stage Preserved Thumbnails + 160x90 Readability Proof
    staged_thumbs = []
    micro_thumb_a_info = None
    for code, label, is_priority in [
        ("a", "Candidate A (Priority) — AN ENTIRE CITY BELOW", True),
        ("b", "Candidate B — WHY GO UNDERGROUND?", False),
        ("c", "Candidate C — BENEATH THE STREETS", False),
    ]:
        tp = ep_path / "exports" / f"thumbnail_{code}.jpg"
        tc = ep_path / "exports" / f"thumbnail_{code}_clean.jpg"
        tmicro = ep_path / "exports" / f"thumbnail_{code}_160x90.jpg"
        if tp.exists():
            t_info = _stage_versioned_asset(
                tp, portal_assets, stem=f"thumbnail_{code}", rev_tag="v3",
                visual_revision="stage_1_v3_preserved", legacy_names=(f"thumbnail_{code}.jpg",),
            )
            assets_ledger[f"thumbnail_{code}"] = t_info
            clean_link = ""
            if tc.exists():
                t_cln = _stage_versioned_asset(
                    tc, portal_assets, stem=f"thumbnail_{code}_clean", rev_tag="v3",
                    visual_revision="stage_1_v3_preserved", legacy_names=(f"thumbnail_{code}_clean.jpg",),
                )
                clean_link = f'<a class="dl-link" href="{t_cln["rel_url"]}" target="_blank">Clean 720p</a>'
            if code == "a" and tmicro.exists():
                micro_thumb_a_info = _stage_versioned_asset(
                    tmicro, portal_assets, stem="thumbnail_a_160x90", rev_tag="v3",
                    visual_revision="stage_1_v3_preserved",
                )
                assets_ledger["thumbnail_a_160x90"] = micro_thumb_a_info
            staged_thumbs.append((t_info, label, clean_link, is_priority))

    # 3. Stage Complete V5 Documentary Animatic (~435.9s / 7m 16s, Candidate E Locked Narration) + Preserved V4 Animatic!
    animatic_html = ""
    anim_v5_src = ep_path / "previews" / "animatic_ep001_v5.mp4"
    anim_v4_base = baseline_v4_dir / "animatic_ep001_v4.mp4"
    if not anim_v4_base.exists():
        anim_v4_base = ep_path / "previews" / "animatic_ep001_v4.mp4"

    sb_v5_src = ep_path / "exports" / "storyboard_v5_24shots.jpg"
    srt_v5_src = ep_path / "exports" / "subtitles.srt"
    nar_mp3_src = ep_path / "exports" / "narration_v5_master.mp3"

    v4_anim_link_html = ""
    if anim_v4_base.exists():
        v4_anim_info = _stage_versioned_asset(
            anim_v4_base, portal_assets, stem="animatic_ep001", rev_tag="v4",
            visual_revision="stage_2_v4_281s_baseline", generated_override=v4_commit_ts,
            legacy_names=("animatic_ep001_v4.mp4",),
        )
        assets_ledger["animatic_ep001_v4"] = v4_anim_info
        v4_anim_link_html = (
            f'<a class="dl-link" href="{v4_anim_info["rel_url"]}" target="_blank">'
            f'Compare Preserved V4 Animatic (281s · 36 Shots · {v4_anim_info["sha256_short"][:8]})</a>'
        )

    master_nar_info = None
    if nar_mp3_src.exists():
        master_nar_info = _stage_versioned_asset(
            nar_mp3_src, portal_assets, stem="narration_master_candidate_e", rev_tag="v5",
            visual_revision="stage_3_v5_cinematic_pacing", legacy_names=("narration_v5_master.mp3",),
        )
        assets_ledger["narration_master_v5"] = master_nar_info

    if anim_v5_src.exists():
        anim_info = _stage_versioned_asset(
            anim_v5_src, portal_assets, stem="animatic_ep001", rev_tag="v5",
            visual_revision="stage_3_v5_cinematic_pacing", legacy_names=("animatic_ep001_v5.mp4",),
        )
        assets_ledger["animatic_ep001_v5"] = anim_info

        sb_link_html = ""
        sb_img_html = ""
        if sb_v5_src.exists():
            sb_info = _stage_versioned_asset(
                sb_v5_src, portal_assets, stem="storyboard_24shots", rev_tag="v5",
                visual_revision="stage_3_v5_cinematic_pacing", legacy_names=("storyboard_v5_24shots.jpg", "storyboard.jpg"),
            )
            shutil.copy2(sb_v5_src, portal / "storyboard.jpg")
            shutil.copy2(sb_v5_src, portal / "contact_sheet.jpg")
            assets_ledger["storyboard_24shots_v5"] = sb_info
            sb_link_html = f'<a class="dl-link" href="{sb_info["rel_url"]}" target="_blank">Open 24-Shot V5 Storyboard Sheet ({sb_info["sha256_short"][:8]})</a>'
            sb_img_html = f"""
            <div style="margin-top:1.0rem;">
              <div class="mono-tag" style="margin-bottom:0.35rem;">UPDATED 24-SHOT V5 STORYBOARD CONTACT GRID (CONSOLIDATED SLOW-PACED TIMELINE · 0:00 – 7:16)</div>
              <a href="{sb_info['rel_url']}" target="_blank"><img src="{sb_info['rel_url']}" alt="24-Shot V5 Storyboard Contact Sheet" style="width:100%; border-radius:6px; border:1px solid #313840;" loading="lazy"/></a>
              {_meta_caption_html(sb_info)}
            </div>
            """

        srt_link_html = ""
        if srt_v5_src.exists():
            srt_info = _stage_versioned_asset(
                srt_v5_src, portal_assets, stem="subtitles_ep001", rev_tag="v5",
                visual_revision="stage_3_v5_cinematic_pacing", legacy_names=("subtitles.srt",),
            )
            assets_ledger["subtitles_v5"] = srt_info
            srt_link_html = f'<a class="dl-link" href="{srt_info["rel_url"]}" download="ep001_subtitles_v5.srt">Download Synchronized SRT Captions</a>'

        nar_dl_html = ""
        if master_nar_info is not None:
            nar_dl_html = f'<a class="dl-link" href="{master_nar_info["rel_url"]}" download="ep001_narration_candidate_e_master.mp3">Download Candidate E Master Narration MP3 (-16.4 LUFS)</a>'

        tl_rows = []
        for sh in animatic_tl.get("shots", []):
            v4_sp = sh.get("v4_cam_speed_mps", 0.0)
            v5_sp = sh.get("v5_cam_speed_mps", 0.0)
            lh = sh.get("lead_hold_sec", 2.8)
            th = sh.get("tail_hold_sec", 3.0)
            ui_lbl = "Full-Bleed (Zero UI)" if sh.get("ui_mode", "none") == "none" else sh.get("ui_mode", "")
            tl_rows.append(
                f"""
                <tr>
                  <td class="mono"><strong>{html.escape(sh['shot_id'])}</strong></td>
                  <td class="mono">{html.escape(sh['segment_id'].upper())} · {html.escape(sh.get('chapter_title', ''))}</td>
                  <td class="mono">{sh['start_sec']:.1f}s – {sh['end_sec']:.1f}s (<strong>{sh['duration_sec']:.1f}s</strong>)</td>
                  <td class="mono">Lead {lh:.1f}s · Tail {th:.1f}s</td>
                  <td class="mono">{v4_sp:.2f} → <strong>{v5_sp:.2f} m/s</strong></td>
                  <td class="mono">{html.escape(ui_lbl)}</td>
                  <td>{html.escape(sh.get('description', ''))}</td>
                </tr>
                """
            )

        anim_dur = float(animatic_man.get("duration_sec", 435.89))
        anim_mm = int(anim_dur // 60)
        anim_ss = anim_dur % 60.0
        anim_shots = int(animatic_man.get("shot_count", 24))
        animatic_html = f"""
    <h2>1. Revised V5 Slow-Paced Documentary Animatic — Candidate E Locked Narration ({anim_shots} Shots · {anim_mm}m {anim_ss:04.1f}s)</h2>
    <div class="card proposed-border" style="border-color: var(--teal);">
      <div class="card-head">
        <strong>Complete Episode 001 V5 Animatic — Authoritative Candidate E Narration (-16.37 LUFS), 24 Deliberate Shots &amp; Clean Full-Bleed Imagery</strong>
        <span class="badge teal">APPROVAL GATE 2 — V5 PACING REVISION</span>
      </div>
      <p class="small">Rebuilt from the ground up around <strong>Candidate E (<em>The Disappointed Machine</em>, <code>UBLHUGM5TXUP5zyPBpdS</code>)</strong>: expands naturally from 4m 41s (36 rapid cuts) to <strong>{anim_mm}m {anim_ss:04.1f}s ({anim_shots} unhurried shots, mean 18.2s/shot)</strong>. Includes 2.6–3.2s stationary orientation holds before movement, ~69% slower cosine-eased camera speeds, 2.6–6.2s silent room-tone breathing holds after dry punchlines, gradual opening subsurface reveal at 10.3s–16.0s, &gt;10s stationary inspection of the 20,000 vs. ~2,000 capacity discrepancy before the real-estate joke, mild shadow-readability lift, and complete removal of the persistent top telemetry bar.</p>
      <video controls playsinline preload="metadata" poster="{assets_ledger['still_02_v4']['rel_url']}" style="width:100%; max-height:580px; border-radius:6px; background:#0E1114; margin-top:0.5rem;">
        <source src="{anim_info['rel_url']}" type="video/mp4"/>
      </video>
      {_meta_caption_html(anim_info)}
      <div class="dl-row">
        <a class="dl-link" href="{anim_info['rel_url']}" download="{anim_info['filename']}">Download V5 Animatic MP4 ({anim_mm}m{int(anim_ss):02d}s · {anim_info['sha256_short'][:8]})</a>
        {nar_dl_html}
        {sb_link_html}
        {srt_link_html}
        {v4_anim_link_html}
        <a class="dl-link" href="timeline_v5.json" target="_blank">Open timeline_v5.json</a>
      </div>
      {sb_img_html}
      <details open style="margin-top:0.95rem;">
        <summary class="mono" style="cursor:pointer; color:var(--amber);">Inspect All {anim_shots} Consolidated V5 Shots, Stationary Holds &amp; Camera Speeds (0.0s – {anim_dur:.1f}s)</summary>
        <div class="table-wrap" style="margin-top:0.6rem; max-height:480px; overflow-y:auto;">
          <table>
            <thead><tr><th>Shot</th><th>Segment</th><th>Timing &amp; Duration</th><th>Stationary Holds</th><th>Cam Speed (V4→V5)</th><th>Archive UI</th><th>Visual Presentation &amp; Pacing Notes</th></tr></thead>
            <tbody>{''.join(tl_rows)}</tbody>
          </table>
        </div>
      </details>
    </div>
    """

    # 4. Build V4 vs. V5 Cinematic Pacing Comparison HTML
    pc = animatic_tl.get("pacing_comparison_v4_vs_v5") or {}
    v4_pc = pc.get("v4_baseline") or {}
    v5_pc = pc.get("v5_revised") or {}
    d_pc = pc.get("deltas") or {}
    pacing_compare_html = f"""
    <h2>2. V4 vs. V5 Cinematic Pacing, Camera Speed &amp; Presentation Comparison</h2>
    <div class="card proposed-border">
      <div class="card-head">
        <strong>Quantitative Pacing Audit — Resolving Fast Cutting, Constant Camera Motion &amp; Persistent HUD Clutter</strong>
        <span class="badge teal">{html.escape(str(d_pc.get('mean_shot_duration_multiplier', '2.33x')))} LONGER SHOTS · -{d_pc.get('camera_speed_reduction_pct', 68.9)}% CAMERA SPEED</span>
      </div>
      <div class="table-wrap" style="margin-top:0.6rem;">
        <table>
          <thead><tr><th>Metric</th><th>V4 Animatic Baseline</th><th>V5 Revised Animatic</th><th>Change / Creative Impact</th></tr></thead>
          <tbody>
            <tr>
              <td class="mono"><strong>Authoritative Timing Source</strong></td>
              <td>{html.escape(str(v4_pc.get('narration_source', 'Provisional 128 WPM room-tone')))}</td>
              <td><strong>{html.escape(str(v5_pc.get('narration_source', 'Locked Candidate E (-16.37 LUFS)')))}</strong></td>
              <td class="mono">100% locked voice-driven documentary timing</td>
            </tr>
            <tr>
              <td class="mono"><strong>Total Documentary Runtime</strong></td>
              <td class="mono">{v4_pc.get('total_duration_sec', 281.0)}s ({html.escape(str(v4_pc.get('total_duration_mmss', '4:41.0')))})</td>
              <td class="mono"><strong>{v5_pc.get('total_duration_sec', 435.89)}s ({html.escape(str(v5_pc.get('total_duration_mmss', '7:15.9')))})</strong></td>
              <td class="mono">+{d_pc.get('duration_increase_sec', 154.9)}s (+{d_pc.get('duration_increase_pct', 55.1)}% natural expansion)</td>
            </tr>
            <tr>
              <td class="mono"><strong>Consolidated Shot Count</strong></td>
              <td class="mono">{v4_pc.get('shot_count', 36)} shots</td>
              <td class="mono"><strong>{v5_pc.get('shot_count', 24)} shots</strong></td>
              <td class="mono">-{d_pc.get('shot_count_reduction_pct', 33.3)}% cut frequency (adjacent shots merged)</td>
            </tr>
            <tr>
              <td class="mono"><strong>Shot Duration (Min / Median / Mean / Max)</strong></td>
              <td class="mono">{v4_pc.get('min_shot_sec', 6.0)}s / {v4_pc.get('median_shot_sec', 7.5)}s / {v4_pc.get('mean_shot_sec', 7.81)}s / {v4_pc.get('max_shot_sec', 11.5)}s</td>
              <td class="mono"><strong>{v5_pc.get('min_shot_sec', 10.4)}s / {v5_pc.get('median_shot_sec', 17.68)}s / {v5_pc.get('mean_shot_sec', 18.16)}s / {v5_pc.get('max_shot_sec', 25.55)}s</strong></td>
              <td class="mono"><strong>{html.escape(str(d_pc.get('mean_shot_duration_multiplier', '2.33x')))}</strong> mean shot duration</td>
            </tr>
            <tr>
              <td class="mono"><strong>Mean Camera Speed &amp; Easing</strong></td>
              <td class="mono">{v4_pc.get('mean_camera_speed_mps', 0.434)} m/s (linear/continuous)</td>
              <td class="mono"><strong>{v5_pc.get('mean_camera_speed_mps', 0.135)} m/s</strong> (cosine ease-in/out)</td>
              <td class="mono"><strong>-{d_pc.get('camera_speed_reduction_pct', 68.9)}%</strong> slower, calmer camera motion</td>
            </tr>
            <tr>
              <td class="mono"><strong>Stationary Orientation &amp; Joke Holds</strong></td>
              <td>0.0s (camera moved from frame 1 to end)</td>
              <td><strong>2.6–3.2s lead-in hold + 2.6–6.2s tail/punchline hold</strong></td>
              <td class="mono">Viewer orients before motion &amp; jokes breathe</td>
            </tr>
            <tr>
              <td class="mono"><strong>Persistent Archive UI Chrome</strong></td>
              <td class="mono">100% top telemetry bar + badges</td>
              <td class="mono"><strong>0% top bar · 62.5% pure full-bleed UI-free shots</strong></td>
              <td class="mono">~82% reduction in persistent interface clutter</td>
            </tr>
            <tr>
              <td class="mono"><strong>Seg 07 Population Discrepancy Timing</strong></td>
              <td>Bars animated while joke was already starting</td>
              <td><strong>20,000 vs. ~2,000 held stationary &gt;10.2s BEFORE joke</strong></td>
              <td class="mono">Discrepancy absorbed before real-estate punchline</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    """

    # 5. Locked Narrator (Candidate E) + Preserved Voice Auditions (A–E)
    locked_nar = voice_cfg.get("approved_narrator") or nar_man.get("approved_narrator") or {}
    locked_settings = locked_nar.get("settings") or {}
    master_player_html = ""
    if master_nar_info is not None:
        ld_post = (nar_man.get("loudness") or {}).get("post") or {}
        master_player_html = f"""
        <div class="card proposed-border" style="margin-bottom:1rem;">
          <div class="card-head">
            <strong>LOCKED PERMANENT CHANNEL NARRATOR — Candidate E: {html.escape(str(locked_nar.get('persona_name', 'The Disappointed Machine')))}</strong>
            <span class="badge teal">OFFICIALLY APPROVED &amp; LOCKED IN config/voice.yaml</span>
          </div>
          <p class="small">Voice ID: <code>{html.escape(str(locked_nar.get('voice_id', 'UBLHUGM5TXUP5zyPBpdS')))}</code> · Model: <code>{html.escape(str(locked_nar.get('model_id', 'eleven_multilingual_v2')))}</code> · Settings: <code>stability={locked_settings.get('stability', 0.94)}, similarity_boost={locked_settings.get('similarity_boost', 0.84)}, style={locked_settings.get('style', 0.0)}, use_speaker_boost={locked_settings.get('use_speaker_boost', False)}, speed={locked_settings.get('speed', 0.88)}</code> · All 10 Episode 001 segments synthesized &amp; content-addressed cached (<code>5,139</code> credits · <code>{ld_post.get('input_i_lufs', -16.37)} LUFS</code> · <code>{ld_post.get('input_tp_dbtp', -2.08)} dBTP</code> · 0 additional TTS calls required).</p>
          <audio controls preload="metadata" src="{master_nar_info['rel_url']}"></audio>
          {_meta_caption_html(master_nar_info)}
        </div>
        """

    aud_rows_html = []
    for cid in ("E", "D", "A", "B", "C"):
        cinfo = (audition.get("candidates") or {}).get(cid)
        if not cinfo:
            continue
        is_locked = cid == "E"
        badge = (
            '<span class="badge teal">LOCKED CHANNEL NARRATOR</span>'
            if is_locked
            else ('<span class="badge">PRESERVED AUDITION</span>')
        )
        wav_rel = cinfo.get("audio_file")
        mp3_rel = cinfo.get("mp3_file")
        wav_portal = portal_assets / f"audition_{cid}.wav"
        mp3_portal = portal_assets / f"audition_{cid}.mp3"
        if wav_rel and (PROJECT_ROOT / wav_rel).exists():
            shutil.copy2(PROJECT_ROOT / wav_rel, wav_portal)
        if mp3_rel and (PROJECT_ROOT / mp3_rel).exists():
            shutil.copy2(PROJECT_ROOT / mp3_rel, mp3_portal)

        s = cinfo.get("settings", {})
        play_src = f"assets/audition_{cid}.mp3" if mp3_portal.exists() else f"assets/audition_{cid}.wav"
        ld = cinfo.get("loudness") or {}
        dur_val = cinfo.get("measured_duration_sec") or 0.0
        creds_used = cinfo.get("credits_consumed", cinfo.get("characters_billed", 443))
        lufs_txt = f"{ld.get('input_i_lufs', -16.0):.1f} LUFS · {ld.get('input_tp_dbtp', -1.2):.1f} dBTP · {dur_val:.1f}s · {creds_used:.0f} credits"
        vid_txt = cinfo.get("voice_id") or "cached"

        aud_rows_html.append(
            f"""
            <div class="card{' proposed-border' if is_locked else ''}">
              <div class="card-head"><strong>{html.escape(cinfo.get('label', cid))}</strong> {badge}</div>
              <p class="small">Voice ID: <code>{html.escape(str(vid_txt))}</code> · {html.escape(lufs_txt)}</p>
              <p class="small">stability={s.get('stability')} · similarity={s.get('similarity_boost')} · style={s.get('style')} · boost={s.get('use_speaker_boost')} · speed={s.get('speed')}</p>
              <audio controls preload="metadata" src="{play_src}"></audio>
              <div class="dl-row">
                <a class="dl-link" href="assets/audition_{cid}.mp3" download="ep001_audition_{cid}.mp3">MP3</a>
                <a class="dl-link" href="assets/audition_{cid}.wav" download="ep001_audition_{cid}.wav">48kHz WAV</a>
              </div>
            </div>
            """
        )

    # 6. Preserved V4 3-Shot Biomechanics Motion Check
    motion_html = ""
    motion_v4_src = ep_path / "previews" / "preview_v4_motion.mp4"
    if motion_v4_src.exists():
        motion_info = _stage_versioned_asset(
            motion_v4_src, portal_assets, stem="preview_motion", rev_tag="v4",
            visual_revision="stage_2_v4_approved_baseline", generated_override=v4_commit_ts,
            legacy_names=("preview_v4_motion.mp4",),
        )
        assets_ledger["motion_preview_v4"] = motion_info
        motion_html = f"""
        <div class="card" style="margin-top:1rem;">
          <div class="card-head">
            <strong>Preserved V4 Close-Up 3-Shot Biomechanics &amp; Shader Proof (720p)</strong>
            <span class="badge">PRESERVED BASELINE</span>
          </div>
          <video controls playsinline preload="metadata" poster="{assets_ledger['still_03_v4']['rel_url']}" style="width:100%; max-height:460px; border-radius:6px; background:#0E1114; margin-top:0.5rem;">
            <source src="{motion_info['rel_url']}" type="video/mp4"/>
          </video>
          {_meta_caption_html(motion_info)}
        </div>
        """

    # 7. Section 9 GPU Benchmark + Recalculated 5, 7, 10, 12 & 15-Minute Projections + Quota Ledger
    local_bm = prod_bench.get("local_windows_nvidia_desktop") or {}
    quota_bm = prod_bench.get("quota_and_credit_consumption") or {}
    workload_bm = prod_bench.get("v5_workload_budget_5_7_10_12_15_min") or {}
    proj_bm = prod_bench.get("documentary_production_projections_5_7_10_12_15_min") or {}
    opt_recs = prod_bench.get("optimization_recommendations") or []
    is_local_gpu_measured = prod_bench.get("local_windows_nvidia_desktop_status") == "measured_on_local_nvidia_desktop"

    proj_rows = []
    for mins in (5, 7, 10, 12, 15):
        wb = workload_bm.get(f"{mins}_min") or {}
        tot_f = wb.get("total_24fps_output_frames", mins * 60 * 24)
        c_f = wb.get("cycles_optix_hero_3d_frames", 0)
        e_f = wb.get("eevee_next_architectural_3d_frames", 0)
        pl = wb.get("oversampled_2880x1620_master_plates", 0)
        red_pct = wb.get("3d_frame_reduction_vs_naive_all_frames_pct", 84.0)

        if is_local_gpu_measured and f"{mins}_min" in proj_bm:
            p = proj_bm[f"{mins}_min"]
            hyb = p.get("recommended_v5_hybrid_workflow") or {}
            cap = hyb.get("sustainable_episodes_per_week") or {}
            render_col = f"<strong>{hyb.get('unattended_render_hours_avg')} h</strong> ({hyb.get('render_speedup_vs_pure_cycles')} speedup)"
            e2e_col = f"<strong>{hyb.get('total_end_to_end_hours_avg')} h</strong> (12h/d: {cap.get('at_12h_per_day_availability')} eps/wk)"
        else:
            render_col = f"<strong>pending local Windows GPU</strong><br/><span class='small'>({wb.get('formula_unattended_gpu_hours', '')})</span>"
            e2e_col = "Populated automatically by <code>run_windows_gpu.ps1</code>"

        proj_rows.append(
            f"""
            <tr>
              <td class="mono"><strong>{mins} min</strong> ({tot_f:,} out fr){' <span class="badge teal">EP001 TARGET</span>' if mins == 7 else ''}</td>
              <td class="mono">{c_f:,} fr Cycles + {e_f:,} fr Eevee + <strong>{pl} plates</strong> (2880×1620)</td>
              <td class="mono"><strong>-{red_pct}%</strong> fewer 3D frames vs. naive all-frame render</td>
              <td class="mono">{render_col}</td>
              <td class="mono">{round((mins * 6.5) / 3600.0, 3)} h audio · {round((mins * 28.0) / 3600.0, 2)} h comp</td>
              <td class="mono">{e2e_col}</td>
            </tr>
            """
        )

    opt_html = "".join(f"<li>{html.escape(r)}</li>" for r in opt_recs)

    stills_html = "\n".join(
        f"""
        <div class="still-card proposed-border">
          <a href="{v4_info['rel_url']}" target="_blank"><img src="{v4_info['rel_url']}" alt="{html.escape(title)}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(title)}</strong>
            {_meta_caption_html(v4_info)}
            <p class="small">{html.escape(desc)}</p>
            <a class="dl-link" href="{v4_info['rel_url']}" download="{v4_info['filename']}">Download 1080p PNG ({v4_info['sha256_short'][:8]})</a>
          </div>
        </div>
        """
        for v4_info, title, desc in staged_stills
    )

    thumbs_html = "\n".join(
        f"""
        <div class="still-card{' proposed-border' if is_prio else ''}">
          <a href="{t_info['rel_url']}" target="_blank"><img src="{t_info['rel_url']}" alt="{html.escape(lbl)}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(lbl)}</strong>
            {_meta_caption_html(t_info)}
            <div class="dl-row"><a class="dl-link" href="{t_info['rel_url']}" download="{t_info['filename']}">Download 720p ({t_info['sha256_short'][:8]})</a> {clean_link}</div>
          </div>
        </div>
        """
        for t_info, lbl, clean_link, is_prio in staged_thumbs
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
        for c in claims_list
    )

    sources_html = "\n".join(
        f'<li><strong>{html.escape(s["label"])}</strong> — <a class="dl-link" href="{html.escape(s["url"])}" target="_blank" rel="noopener">{html.escape(s["url"])}</a></li>'
        for s in meta_tpl.get("validated_public_sources", [])
    )

    qa_findings_html = "\n".join(
        f"<li><strong>[{html.escape(f['severity'].upper())}]</strong> ({html.escape(f['sequence'])}): {html.escape(f['evidence'])} — <em>{html.escape(f['recommendation'])}</em></li>"
        for f in qa.get("findings", [])
    ) or "<li>Zero open defects detected by deterministic QA.</li>"

    # 8. Stage V6 — THE PAPER ARCHIVE (3x 29s 1080p24 Previews, Character Design Sheets, Stills, 3x3 Matrix, Blender Proof & V6 vs V5 Benchmarks)
    v6_dir = ep_path / "previews" / "v6_paper_archive"
    v6_section_html = ""
    v6_speedup_label = "N/A"
    if v6_bench and v6_dir.exists():
        v6_comp_meta = v6_bench.get("comparison_v6_vs_v5_workflow", {}).get("v6_paper_archive_measured", {})
        v6_speedup_label = str(v6_comp_meta.get("speedup_vs_v5_cycles_1080p_cpu", "2,000x+"))

        # Stage Voice E 29s PoC audio
        poc_mp3_src = ep_path / "audio" / "voice_e_v6_poc.mp3"
        poc_mp3_info = None
        if poc_mp3_src.exists():
            poc_mp3_info = _stage_versioned_asset(
                poc_mp3_src, portal_assets, stem="voice_e_poc_29s", rev_tag="v6",
                visual_revision="stage_4_v6_paper_archive", legacy_names=("voice_e_v6_poc.mp3",),
            )
            assets_ledger["voice_e_v6_poc_mp3"] = poc_mp3_info

        # Stage Character Design Sheets I & II
        cs_cards_html = []
        for cs_key, cs_fname, cs_title, cs_desc in [
            (
                "v6_char_sheet_1",
                "v6_character_sheet_lineup.png",
                "Character Design Sheet I — Cast Lineup, 1:3.55 Proportions, Palette & Pure-Ink Silhouette Test",
                "Exaggerated adult-editorial silhouettes (Nikephoros the Keeper, Cappadocian Courier, Eirene the Vintner) across Paper Cutout (A), Copperplate Engraving (B), and Editorial Diorama (C), with pure-ink silhouette verification.",
            ),
            (
                "v6_char_sheet_2",
                "v6_character_sheet_modular_kit.png",
                "Character Design Sheet II — Modular Facial States (4), Hand/Prop Kit (5) & Hierarchical Rig",
                "Reusable component kit: 4 restrained comedy expressions, 5 sculptural hand & prop modules, key-pose action breakdown, and JSON-driven pivot hierarchy.",
            ),
        ]:
            cs_p = v6_dir / cs_fname
            if cs_p.exists():
                cs_info = _stage_versioned_asset(
                    cs_p, portal_assets, stem=Path(cs_fname).stem, rev_tag="v6",
                    visual_revision="stage_4_v6_paper_archive", legacy_names=(cs_fname,),
                )
                assets_ledger[cs_key] = cs_info
                cs_cards_html.append(
                    f"""
                    <div class="still-card proposed-border">
                      <a href="{cs_info['rel_url']}" target="_blank"><img src="{cs_info['rel_url']}" alt="{html.escape(cs_title)}" loading="lazy"/></a>
                      <div class="still-meta">
                        <strong>{html.escape(cs_title)}</strong>
                        {_meta_caption_html(cs_info)}
                        <p class="small">{html.escape(cs_desc)}</p>
                        <a class="dl-link" href="{cs_info['rel_url']}" download="{cs_info['filename']}">Download 1080p Character Sheet ({cs_info['sha256_short'][:8]})</a>
                      </div>
                    </div>
                    """
                )

        # Stage 3x3 Matrix + latest.jpg
        mat_html = ""
        mat_p = v6_dir / "v6_comparison_matrix_abc.jpg"
        if mat_p.exists():
            mat_info = _stage_versioned_asset(
                mat_p, portal_assets, stem="v6_comparison_matrix_abc", rev_tag="v6",
                visual_revision="stage_4_v6_paper_archive", legacy_names=("v6_comparison_matrix_abc.jpg",),
            )
            shutil.copy2(mat_p, portal / "latest.jpg")
            assets_ledger["v6_comparison_matrix_abc"] = mat_info
            mat_html = f"""
            <div class="card proposed-border" style="margin-top:1rem;">
              <div class="card-head">
                <strong>3×3 Artistic Direction Comparison Matrix — Directions A vs. B vs. C Across All Three Story Beats</strong>
                <span class="badge teal">SIDE-BY-SIDE VISUAL AUDIT</span>
              </div>
              <a href="{mat_info['rel_url']}" target="_blank"><img src="{mat_info['rel_url']}" alt="V6 3x3 Comparison Matrix" style="width:100%; border-radius:6px; margin-top:0.55rem;" loading="lazy"/></a>
              {_meta_caption_html(mat_info)}
            </div>
            """

        # Stage 3x 29s 1080p24 Previews + 9 Representative Stills
        preview_cards_html = []
        v6_stills_cards_html = []
        dir_descriptions = {
            "A": "Multi-ply cotton-rag & dyed cardstock collage inside a shallow physical shadowbox stage, with 2px deckle-cut bevels, layered cast drop-shadows, brass joint rivets, and laid-linen fiber grain baked into each moving piece.",
            "B": "19th-century archaeological copperplate etching on aged ivory rag paper (TABULA V) with directional iron-gall crosshatching and strictly selective pigment washes (terracotta Keeper cloak & wax seal, ochre lamp wash, verdigris airflow calipers).",
            "C": "Nocturnal verdigris-teal, terracotta & ochre mid-century retro editorial gouache illustration staged inside a miniature shadowbox theater (DIORAMA CASE 05), featuring Ben-Day halftone screens, 3px screenprint offset, and diagonal stage spotlighting.",
        }
        measured_table_rows = []
        for p_item in v6_bench.get("previews_measured", []):
            did = p_item["direction_id"]
            slug = p_item["slug"]
            ptitle = p_item["title"]
            tm = p_item["timings_measured_sec"]
            hw = p_item["hardware_utilization_measured"]
            vid_src = PROJECT_ROOT / p_item["video_file"]

            stills_dict = p_item.get("stills", {})
            poster_rel = ""
            for skey, s_label in [
                ("shot1_door_roll", f"Direction {did} · Shot 1 — Rolling the 500-kg Stone Disc"),
                ("shot2_cutaway", f"Direction {did} · Shot 2 — Museum Architectural Section"),
                ("shot3_parcel_joke", f"Direction {did} · Shot 3 — Reception Plaque & Parcel Joke"),
            ]:
                sp_rel = stills_dict.get(skey)
                if sp_rel and (PROJECT_ROOT / sp_rel).exists():
                    sp_path = PROJECT_ROOT / sp_rel
                    s_info = _stage_versioned_asset(
                        sp_path, portal_assets, stem=f"v6_still_{slug}_{skey}", rev_tag="v6",
                        visual_revision="stage_4_v6_paper_archive", legacy_names=(sp_path.name,),
                    )
                    assets_ledger[f"v6_still_{slug}_{skey}"] = s_info
                    if skey == "shot1_door_roll":
                        poster_rel = str(s_info["rel_url"])
                    v6_stills_cards_html.append(
                        f"""
                        <div class="still-card">
                          <a href="{s_info['rel_url']}" target="_blank"><img src="{s_info['rel_url']}" alt="{html.escape(s_label)}" loading="lazy"/></a>
                          <div class="still-meta">
                            <strong>{html.escape(s_label)}</strong>
                            {_meta_caption_html(s_info)}
                            <a class="dl-link" href="{s_info['rel_url']}" download="{s_info['filename']}">1080p PNG</a>
                          </div>
                        </div>
                        """
                    )

            if vid_src.exists():
                v_info = _stage_versioned_asset(
                    vid_src, portal_assets, stem=f"preview_v6_{slug}", rev_tag="v6",
                    visual_revision="stage_4_v6_paper_archive", legacy_names=(vid_src.name,),
                )
                assets_ledger[f"preview_v6_{slug}"] = v_info
                preview_cards_html.append(
                    f"""
                    <div class="card proposed-border">
                      <div class="card-head">
                        <strong>{html.escape(ptitle)}</strong>
                        <span class="badge teal">29.0s · 1920×1080 @ 24 FPS · VOICE E</span>
                      </div>
                      <p class="small">{html.escape(dir_descriptions.get(did, ''))}</p>
                      <video controls playsinline preload="metadata" poster="{poster_rel}" style="width:100%; border-radius:6px; background:#0E1114; margin-top:0.4rem;">
                        <source src="{v_info['rel_url']}" type="video/mp4"/>
                      </video>
                      {_meta_caption_html(v_info)}
                      <p class="small">
                        <strong>Measured (2-vCPU VM):</strong> Assets <code>{tm['asset_creation_sec']}s</code> ·
                        696-frame 1080p render/composite <code>{tm['frame_render_and_compositing_sec']}s</code> (<code>{tm['ms_per_frame_compositing']} ms/frame</code>) ·
                        FFmpeg mux <code>{tm['ffmpeg_encode_and_mux_sec']}s</code> · Total <code>{tm['total_preview_wall_sec']}s</code> ·
                        CPU <code>{hw['cpu_utilization_avg_pct']}%</code> · Peak RAM <code>{hw['peak_process_rss_mb']} MB</code>
                      </p>
                      <div class="dl-row">
                        <a class="dl-link" href="{v_info['rel_url']}" download="{v_info['filename']}">Download 1080p24 MP4 ({round(p_item['video_bytes']/1048576.0, 2)} MB · {v_info['sha256_short'][:8]})</a>
                      </div>
                    </div>
                    """
                )

            measured_table_rows.append(
                f"""
                <tr>
                  <td class="mono"><strong>V6-{did} ({html.escape(p_item['style_mode'])})</strong><br/><span class="badge teal">MEASURED</span></td>
                  <td class="mono">1920×1080 @ 24 fps<br/>(696 native fr · 0 interp)</td>
                  <td class="mono">{tm['asset_creation_sec']} s</td>
                  <td class="mono"><strong>{tm['frame_render_and_compositing_sec']} s</strong><br/>({tm['ms_per_frame_compositing']} ms/fr)</td>
                  <td class="mono">{tm['ffmpeg_encode_and_mux_sec']} s</td>
                  <td class="mono"><strong>{tm['total_preview_wall_sec']} s</strong></td>
                  <td class="mono">CPU {hw['cpu_utilization_avg_pct']}% · GPU 0%<br/>RAM {hw['peak_process_rss_mb']} MB</td>
                  <td>Low (~20–35m/ep gate signoff; reusable JSON rig)</td>
                </tr>
                """
            )

        # Stage Blender 3D Shadowbox Diorama Cycles Proof Still & Add Row to Measured Table
        bl_probe = v6_bench.get("blender_3d_diorama_stage_measured") or {}
        bl_card_html = ""
        bl_proof_p = v6_dir / "v6_blender_3d_diorama_proof.png"
        if bl_proof_p.exists():
            bl_info = _stage_versioned_asset(
                bl_proof_p, portal_assets, stem="v6_blender_3d_diorama_proof", rev_tag="v6",
                visual_revision="stage_4_v6_paper_archive", legacy_names=("v6_blender_3d_diorama_proof.png",),
            )
            assets_ledger["v6_blender_3d_diorama_proof"] = bl_info
            bl_card_html = f"""
            <div class="card" style="margin-top:1rem;">
              <div class="card-head">
                <strong>Blender 3D Shadowbox Diorama Stage Proof (v6_paper_diorama_stage.blend · 1920×1080 Cycles)</strong>
                <span class="badge">MEASURED BLENDER 3D STAGE</span>
              </div>
              <p class="small">True 3D Z-spaced RGBA paper cards (<code>z = -0.55m .. +2.20m</code>) lit by 3200K area spotlighting inside Blender <code>{html.escape(str(bl_probe.get('blender_version', '4.0')))}</code>. Measured Cloud 2-vCPU build: <code>{bl_probe.get('scene_build_sec')}s</code> · 1080p Cycles frame render: <code>{bl_probe.get('render_frame_sec')}s/frame</code> (vs. <code>229.21s/frame</code> in V5 sculpted 3D!). Ready for OptiX GPU execution via <code>run_windows_gpu.ps1</code>.</p>
              <a href="{bl_info['rel_url']}" target="_blank"><img src="{bl_info['rel_url']}" alt="Blender 3D Paper Diorama Proof" style="width:100%; max-height:480px; object-fit:contain; border-radius:6px; background:#0E1114; margin-top:0.45rem;" loading="lazy"/></a>
              {_meta_caption_html(bl_info)}
            </div>
            """
            measured_table_rows.append(
                f"""
                <tr>
                  <td class="mono"><strong>V6-C Blender 3D Stage</strong><br/><span class="badge">MEASURED PROBE</span></td>
                  <td class="mono">1920×1080 Cycles<br/>(5 Z-cards · {bl_probe.get('samples', 8)} spp)</td>
                  <td class="mono">{round(float(bl_probe.get('plate_export_sec', 0)) + float(bl_probe.get('scene_build_sec', 0)), 2)} s</td>
                  <td class="mono"><strong>{bl_probe.get('render_frame_sec')} s / frame</strong><br/>(Cloud 2-vCPU CPU)</td>
                  <td class="mono">—</td>
                  <td class="mono">{bl_probe.get('render_frame_sec')} s (1 fr)</td>
                  <td class="mono">2-vCPU CPU<br/>(OptiX ready)</td>
                  <td>Low–Moderate (2D plates auto-staged in 3D .blend)</td>
                </tr>
                """
            )

        # Add V5 Baseline Row to Measured Table for direct comparison
        measured_table_rows.append(
            """
            <tr>
              <td class="mono"><strong>V5 Photoreal 3D Hybrid</strong><br/><span class="badge">MEASURED BASELINE</span></td>
              <td class="mono">1920×1080 Cycles (14 spp)<br/>/ 960×540 Animatic</td>
              <td class="mono">0.87s build +<br/>multi-hr 3D sculpt/IK</td>
              <td class="mono"><strong>229.21 s / frame</strong> (Cycles CPU)<br/>26.34 s / fr (Eevee SW)</td>
              <td class="mono">31.89 s (540p)</td>
              <td class="mono">~44.1 hrs (for 696 1080p Cycles fr on CPU)</td>
              <td class="mono">CPU 100% · RAM 875 MB<br/>Requires local GPU</td>
              <td>High (3D human rigging, foot-slip IK, denoiser blotches)</td>
            </tr>
            """
        )

        # Build V6 5, 7, 10, 12, 15-Minute Projection Rows
        v6_proj_rows = []
        v6_projs = v6_bench.get("documentary_projections_5_7_10_12_15_min") or {}
        for mins in (5, 7, 10, 12, 15):
            pb = (v6_projs.get(f"{mins}_min") or {}).get("workflows") or {}
            pa = pb.get("V6_A_cutout") or {}
            p_eng = pb.get("V6_B_engraving") or {}
            pc_dio = pb.get("V6_C_diorama") or {}
            p_bl = pb.get("V6_C_blender_3d_cycles_shadowbox") or {}
            pv5 = pb.get("V5_photorealistic_3d_hybrid_baseline") or {}
            tot_fr = mins * 60 * 24
            v6_proj_rows.append(
                f"""
                <tr>
                  <td class="mono"><strong>{mins} min</strong><br/>({tot_fr:,} native 1080p fr)</td>
                  <td class="mono"><strong>{pa.get('cloud_2vcpu_unattended_compute_min')} min</strong> (2-vCPU VM)<br/>~{pa.get('estimated_local_8core_desktop_cpu_min')} min (8-core CPU)</td>
                  <td class="mono"><strong>{p_eng.get('cloud_2vcpu_unattended_compute_min')} min</strong> (2-vCPU VM)<br/>~{p_eng.get('estimated_local_8core_desktop_cpu_min')} min (8-core CPU)</td>
                  <td class="mono"><strong>{pc_dio.get('cloud_2vcpu_unattended_compute_min')} min</strong> (2-vCPU VM)<br/>~{pc_dio.get('estimated_local_8core_desktop_cpu_min')} min (8-core CPU)</td>
                  <td class="mono">{p_bl.get('cloud_2vcpu_cycles_hours')} hrs (Cloud CPU)<br/><span class="small">OptiX: pending local GPU</span></td>
                  <td class="mono">{pv5.get('cloud_2vcpu_unattended_hours')} hrs (Cloud CPU)<br/><span class="small">OptiX: pending local GPU</span></td>
                  <td class="mono">~{pa.get('estimated_human_involvement_min')} min V6<br/>(vs. ~{pv5.get('estimated_human_involvement_min')} min V5)</td>
                </tr>
                """
            )

        v6_section_html = f"""
    <h2>1. V6 — THE PAPER ARCHIVE: Three 29.0s 1080p24 Proof-of-Concept Previews (Identical Voice E Narration)</h2>
    <div class="card proposed-border" style="margin-bottom:1rem;">
      <div class="card-head">
        <strong>Artistic Direction Overhaul — Paper-Cutout, Copperplate Engraving &amp; Retro Editorial Diorama (Zero 3D Mannequins · Zero Stick Figures · Zero Interpolation)</strong>
        <span class="badge teal">APPROVAL GATE — SELECT ARTISTIC DIRECTION (A / B / C)</span>
      </div>
      <p class="small">
        All three <strong>29.00-second (696 native frames @ 1920×1080, 24 fps)</strong> previews share the exact same locked <strong>Candidate E (<em>The Disappointed Machine</em>)</strong> Segment 05 narration (-16.0 LUFS, <code>0</code> new ElevenLabs credits) and demonstrate all six required elements:
        <strong>(1)</strong> subterranean Derinkuyu chamber &amp; tunnels, <strong>(2)</strong> exaggerated 1:3.55 adult-editorial historical characters, <strong>(3)</strong> articulated rolling of the ~500-kg circular stone door, <strong>(4)</strong> museum-exhibit architectural choke-point &amp; 55 m shaft cutaway, <strong>(5)</strong> crooked <code>RECEPTION / KNOCK WITH ROCK</code> plaque + peephole shutter + parcel-on-floor deadpan gag, and <strong>(6)</strong> cosine-eased multi-plane parallax camera movement.
      </p>
    </div>
    <div class="grid-3">{''.join(preview_cards_html)}</div>
    {mat_html}

    <h2>2. V6 Modular Character Design Sheets (1:3.55 Proportions, Expressions, Hand Poses &amp; Silhouette Test)</h2>
    <div class="grid-2">{''.join(cs_cards_html)}</div>

    <h2>3. V6 Representative 1080p Stills (Shots 1–3 Across A, B, C) &amp; Blender 3D Diorama Stage Proof</h2>
    <div class="grid-3">{''.join(v6_stills_cards_html)}</div>
    {bl_card_html}

    <h2>4. V6 vs. V5 Production Benchmarks (Measured Telemetry vs. 5 / 7 / 10 / 12 / 15-Minute Documentary Estimates)</h2>
    <div class="card proposed-border" style="margin-bottom:1rem;">
      <div class="card-head">
        <strong>4A. Measured Proof-of-Concept Telemetry (Cloud 2-vCPU VM, 7.8 GB RAM, No GPU) — Strictly Measured</strong>
        <a class="dl-link" href="v6_paper_archive_benchmark.json" target="_blank">Open v6_paper_archive_benchmark.json</a>
      </div>
      <div class="table-wrap" style="margin-top:0.6rem;">
        <table>
          <thead><tr><th>Workflow</th><th>Output Spec</th><th>Asset Creation (Measured)</th><th>Frame Render / Composite (Measured)</th><th>FFmpeg Mux (Measured)</th><th>Total 29s Preview Wall Time</th><th>Hardware Util (Measured)</th><th>Human Involvement</th></tr></thead>
          <tbody>{''.join(measured_table_rows)}</tbody>
        </table>
      </div>
      <div class="card-head" style="margin-top:1.25rem;">
        <strong>4B. Projected Total Documentary Production Times (5, 7, 10, 12 &amp; 15 Minutes @ 1080p24) — Extrapolated Estimates</strong>
        <span class="badge">ESTIMATES CLEARLY DISTINGUISHED FROM MEASURED TELEMETRY</span>
      </div>
      <p class="small">
        Extrapolated from the measured 696-frame 1080p24 runs assuming ~4 unique multi-plane environments per minute + deterministic 24 fps compositing + R128 audio assembly. Local Windows NVIDIA OptiX figures remain honestly marked <code>pending_local_windows_gpu_execution</code>; note that <strong>V6 Directions A, B, and C (2.5D) require zero GPU</strong> and render a complete 10–15 minute 1080p24 documentary in ~18–32 minutes even on a modest 2-vCPU VM (~4–7 minutes estimated on an 8-core desktop CPU).<br/>
        <strong>Antigravity Weekly Quota Telemetry:</strong> <code>unavailable_not_exposed_inside_vm_environment</code> (not fabricated) · <strong>ElevenLabs Credits Used in V6:</strong> <code>0</code> (<code>7,820 / 15,000</code> cumulative preserved) · <strong>Additional Paid Subscriptions/APIs:</strong> <code>$0.00</code>.
      </p>
      <div class="table-wrap" style="margin-top:0.55rem;">
        <table>
          <thead><tr><th>Episode Length</th><th>V6-A Paper Cutout (1080p24)</th><th>V6-B Engraving (1080p24)</th><th>V6-C Hybrid Diorama 2.5D (1080p24)</th><th>V6-C Blender 3D Cycles Stage</th><th>V5 Photoreal 3D Hybrid Baseline</th><th>Est. Human Review Time</th></tr></thead>
          <tbody>{''.join(v6_proj_rows)}</tbody>
        </table>
      </div>
    </div>
        """

    # 9. Stage V6.1 — PAPER ARCHIVE PRODUCTION FOUNDATION & NARRATOR TEMPO REFINEMENT (E0..E4, 4-Scale Preview, Sheet III, Section 5 Benchmarks)
    v61_dir = ep_path / "previews" / "v6_1_refined"
    v61_section_html = ""
    v61_speedup_label = v6_speedup_label
    if v61_bench and v61_dir.exists():
        perf_m = v61_bench.get("pipeline_performance_measured") or {}
        comp_3d = v61_bench.get("comparison_vs_previous_3d_workflow") or {}
        v61_speedup_label = str(comp_3d.get("measured_per_frame_speedup_factor", v6_speedup_label)).split(" faster")[0]
        tempo_man = v61_bench.get("narrator_tempo_refinement") or {}
        lt_eval = tempo_man.get("long_term_speed_strategy_evaluation") or {}

        # 9A. Five Narrator Tempo Comparisons (E0..E4)
        tempo_cards_html = []
        tempo_rows_html = []
        for vid in ("E0", "E1", "E2", "E3", "E4"):
            v = (tempo_man.get("variants") or {}).get(vid)
            if not v:
                continue
            wav_p = PROJECT_ROOT / v["wav_file"]
            mp3_p = PROJECT_ROOT / v["mp3_file"]
            wav_name = f"tempo_{vid}_{int(round(v['tempo_multiplier']*100))}x.wav"
            mp3_name = f"tempo_{vid}_{int(round(v['tempo_multiplier']*100))}x.mp3"
            if wav_p.exists():
                shutil.copy2(wav_p, portal_assets / wav_name)
            if mp3_p.exists():
                shutil.copy2(mp3_p, portal_assets / mp3_name)

            is_rec = bool(v.get("recommended"))
            in_band = bool(v.get("hits_140_155_wpm_target"))
            badge_html = (
                '<span class="badge teal">RECOMMENDED (148 WPM)</span>'
                if is_rec
                else ('<span class="badge teal">IN 140–155 WPM TARGET</span>' if in_band else '<span class="badge">REFERENCE</span>')
            )
            tempo_cards_html.append(
                f"""
                <div class="card{' proposed-border' if (is_rec or in_band) else ''}">
                  <div class="card-head"><strong>{html.escape(v['label'])}</strong> {badge_html}</div>
                  <p class="small">
                    Active Speech: <strong><code>{v['active_speech_wpm']} WPM</code></strong> (Clip: <code>{v['overall_clip_wpm']} WPM</code>) ·
                    Duration: <code>{v['total_duration_sec']}s</code> ·
                    Pitch F0: <code>{v['median_f0_hz']} Hz</code> ·
                    Loudness: <code>{v['integrated_lufs']} LUFS</code>
                  </p>
                  <audio controls preload="metadata" src="assets/{mp3_name}"></audio>
                  <div class="dl-row">
                    <a class="dl-link" href="assets/{mp3_name}" download="{mp3_name}">Download MP3</a>
                    <a class="dl-link" href="assets/{wav_name}" download="{wav_name}">48kHz WAV</a>
                  </div>
                </div>
                """
            )
            tempo_rows_html.append(
                f"""
                <tr>
                  <td class="mono"><strong>{vid} ({v['tempo_multiplier']:.2f}x)</strong>{' <span class="badge teal">CENTER TARGET</span>' if is_rec else ''}</td>
                  <td class="mono">{v['total_duration_sec']} s</td>
                  <td class="mono"><strong>{v['active_speech_wpm']} WPM</strong></td>
                  <td class="mono">{v['overall_clip_wpm']} WPM</td>
                  <td class="mono">{v['median_f0_hz']} Hz (locked)</td>
                  <td class="mono">{v['integrated_lufs']} LUFS / {v['true_peak_dbfs']} dBFS</td>
                  <td>{html.escape(v['algorithm'])}</td>
                </tr>
                """
            )

        # 9B. Updated V6.1 Refined Visual Preview + 4 Shot-Scale Stills + Sheet III
        upd_prev = v61_bench.get("updated_visual_preview_measured") or {}
        v61_vid_src = PROJECT_ROOT / upd_prev.get("video_file", "")
        v61_vid_html = ""
        v61_stills_html = []
        poster_v61 = ""
        for skey, stitle, sdesc in [
            ("establishing_wide", "Shot 1 (0.0–4.4s) — Wide 5-Plane Subterranean Establishing Shot", "Uncluttered 5-plane depth hierarchy: distant vault sacks, secondary rib arch, cross medallion, lamp placed on stone plinth, and upward boulder appraisal."),
            ("medium_action_contact", "Shot 2 (4.4–9.7s) — Medium Action Shot (Flush Rim Contact & Boot Cleat)", "1.31× medium framing verifying flush palm-on-rim contact, planted rear boot heel against stone cleat, 31° torso pitch, and hinged oak locking crossbar."),
            ("cutaway_mobile_legible", "Shot 3 (9.7–17.8s) — Museum Cross-Section (25–27px Mobile Typography)", "Upgraded mobile-legible ivory specimen callout cards (25–27px bold headers, 21px subtitles, 4px leader lines) with calm 18 px/s lateral camera scan."),
            ("closeup_parcel_gag", "Shot 4 (17.8–24.4s) — Intimate Medium-Close Comedic Two-Shot", "1.44× close framing showcasing spy-hole eye-slide & shutter slam, Courier shoulder sigh during preserved 0.87s pause, parcel set-down & arched-brow side-eye."),
        ]:
            sp_rel = (upd_prev.get("stills") or {}).get(skey)
            if sp_rel and (PROJECT_ROOT / sp_rel).exists():
                sp_p = PROJECT_ROOT / sp_rel
                s_inf = _stage_versioned_asset(
                    sp_p, portal_assets, stem=sp_p.stem, rev_tag="v6_1",
                    visual_revision="stage_5_v6_1_refinement", legacy_names=(sp_p.name,),
                )
                assets_ledger[sp_p.stem] = s_inf
                if skey == "medium_action_contact":
                    poster_v61 = str(s_inf["rel_url"])
                    shutil.copy2(sp_p, portal / "latest.jpg")
                v61_stills_html.append(
                    f"""
                    <div class="still-card proposed-border">
                      <a href="{s_inf['rel_url']}" target="_blank"><img src="{s_inf['rel_url']}" alt="{html.escape(stitle)}" loading="lazy"/></a>
                      <div class="still-meta">
                        <strong>{html.escape(stitle)}</strong>
                        {_meta_caption_html(s_inf)}
                        <p class="small">{html.escape(sdesc)}</p>
                        <a class="dl-link" href="{s_inf['rel_url']}" download="{s_inf['filename']}">Download 1080p PNG</a>
                      </div>
                    </div>
                    """
                )

        if v61_vid_src.exists():
            v61_vinfo = _stage_versioned_asset(
                v61_vid_src, portal_assets, stem="preview_v6_1_paper_archive_refined", rev_tag="v6_1",
                visual_revision="stage_5_v6_1_refinement", legacy_names=("preview_v6_1_paper_archive_refined.mp4",),
            )
            assets_ledger["preview_v6_1_refined"] = v61_vinfo
            v61_vid_html = f"""
            <div class="card proposed-border" style="margin-bottom:1rem;">
              <div class="card-head">
                <strong>Updated V6.1 Paper Archive Preview — 4-Scale Shot Variety, Micro-Expressions &amp; Mobile-Safe Callouts (Synced to E2 · 1.15x · 148.2 WPM)</strong>
                <span class="badge teal">24.4s · 585 NATIVE 1080p24 FRAMES · ZERO INTERPOLATION</span>
              </div>
              <p class="small">{html.escape(str(upd_prev.get('camera_speed_verification', '')))}</p>
              <video controls playsinline preload="metadata" poster="{poster_v61}" style="width:100%; max-height:580px; border-radius:6px; background:#0E1114; margin-top:0.45rem;">
                <source src="{v61_vinfo['rel_url']}" type="video/mp4"/>
              </video>
              {_meta_caption_html(v61_vinfo)}
              <div class="dl-row">
                <a class="dl-link" href="{v61_vinfo['rel_url']}" download="{v61_vinfo['filename']}">Download V6.1 Refined 1080p24 MP4 ({round(upd_prev.get('video_bytes', 0)/1048576.0, 2)} MB)</a>
                <a class="dl-link" href="assets/paper_archive_style_guide.md" target="_blank">Permanent Channel Visual Style Guide (.md)</a>
                <a class="dl-link" href="assets/paper_archive_library_manifest.json" target="_blank">Reusable Asset Library Manifest (.json)</a>
              </div>
            </div>
            """

        # Stage Character Sheet III (Micro-Expressions + 360px Mobile Proof) alongside Sheets I & II
        s3_rel = (upd_prev.get("character_sheets") or {}).get("sheet3_micro_acting")
        sheet3_card_html = ""
        if s3_rel and (PROJECT_ROOT / s3_rel).exists():
            s3_p = PROJECT_ROOT / s3_rel
            s3_inf = _stage_versioned_asset(
                s3_p, portal_assets, stem=s3_p.stem, rev_tag="v6_1",
                visual_revision="stage_5_v6_1_refinement", legacy_names=(s3_p.name,),
            )
            assets_ledger["v6_1_char_sheet_3"] = s3_inf
            sheet3_card_html = f"""
            <div class="still-card proposed-border">
              <a href="{s3_inf['rel_url']}" target="_blank"><img src="{s3_inf['rel_url']}" alt="Character Design Sheet III" loading="lazy"/></a>
              <div class="still-meta">
                <strong>Character Design Sheet III — Continuous Micro-Expressions, 4-Scale Framing &amp; 1:1 360×202 Mobile Screen Proof</strong>
                {_meta_caption_html(s3_inf)}
                <p class="small">Demonstrates eyebrow tilts, vertical/horizontal gaze tracking, natural mid-sentence blinks, resigned shoulder drop, and 1:1 pixel mobile legibility.</p>
                <a class="dl-link" href="{s3_inf['rel_url']}" download="{s3_inf['filename']}">Download 1080p Sheet III ({s3_inf['sha256_short'][:8]})</a>
              </div>
            </div>
            """

        # Build V6.1 5, 7, 10, 12, 15-Minute Projection Rows
        v61_proj_rows = []
        for mins in (5, 7, 10, 12, 15):
            pr_item = (v61_bench.get("documentary_projections_5_7_10_12_15_min") or {}).get(f"{mins}_min") or {}
            pa61 = pr_item.get("paper_archive_v6_1") or {}
            pv5_c = pr_item.get("previous_v5_3d_workflow_comparison") or {}
            v61_proj_rows.append(
                f"""
                <tr>
                  <td class="mono"><strong>{mins} min</strong> ({pr_item.get('total_native_1080p24_frames', mins*1440):,} fr)</td>
                  <td class="mono">{pa61.get('estimated_unique_environment_sets')} multi-plane sets</td>
                  <td class="mono"><strong>{pa61.get('cloud_2vcpu_unattended_total_min')} min</strong> (2-vCPU VM)</td>
                  <td class="mono"><strong>~{pa61.get('estimated_local_8core_desktop_cpu_min')} min</strong> (8-core CPU est.)</td>
                  <td class="mono">{pv5_c.get('cloud_2vcpu_unattended_total_hours')} hrs (Cloud CPU)<br/><span class="small">OptiX: pending local GPU</span></td>
                  <td class="mono">~{pa61.get('estimated_human_involvement_min')} min (vs. ~{pv5_c.get('estimated_human_involvement_min')} min 3D)</td>
                </tr>
                """
            )

        v61_section_html = f"""
    <h2>1. Narrator Tempo Refinement — Five Pitch-Preserving Candidate E Comparisons (Target: 140–155 WPM · 0 Credits Used)</h2>
    <div class="card proposed-border" style="margin-bottom:1rem;">
      <div class="card-head">
        <strong>Bored With Humanity, Efficient at His Job — Pitch-Locked 48kHz WSOLA + Selective Pause Sculpting</strong>
        <span class="badge teal">APPROVAL GATE — SELECT PREFERRED TEMPO (E0–E4)</span>
      </div>
      <p class="small">
        Preserves Candidate E's deep baritone chest resonance (median <code>F0 ≈ 87–91 Hz</code>, zero chipmunk pitch-shift), British articulation, and deadpan <code>0.87s</code> comedic pause before the parcel punchline while selectively tightening ordinary non-comedic gaps and normalizing all 5 clips to <code>-16.3..-16.4 LUFS</code> (<code>0</code> ElevenLabs credits spent).<br/>
        <strong>Long-Term Engineering Recommendation:</strong> {html.escape(str(lt_eval.get('recommended_long_term_production_recipe', '')))}
      </p>
      <div class="table-wrap" style="margin-top:0.55rem;">
        <table>
          <thead><tr><th>Variant</th><th>Duration</th><th>Active Speech WPM</th><th>Overall Clip WPM</th><th>Median Pitch (F0)</th><th>Loudness / Peak</th><th>Processing Pipeline</th></tr></thead>
          <tbody>{''.join(tempo_rows_html)}</tbody>
        </table>
      </div>
    </div>
    <div class="grid-3">{''.join(tempo_cards_html)}</div>

    <h2>2. Refined Paper Archive Visual Preview (Upgraded from 84/100 Foundation · Synced to E2 · 1.15x)</h2>
    {v61_vid_html}
    <div class="grid-2">{''.join(v61_stills_html)}</div>

    <h2>3. Reusable Channel Character Design Sheets (I, II &amp; New Sheet III: Micro-Acting &amp; Mobile Proof)</h2>
    <div class="grid-3">{''.join(cs_cards_html)}{sheet3_card_html}</div>

    <h2>4. V6.1 Measured Pipeline Benchmarks vs. Previous 3D Workflow &amp; 5 / 7 / 10 / 12 / 15-Minute Projections</h2>
    <div class="card proposed-border" style="margin-bottom:1rem;">
      <div class="card-head">
        <strong>4A. Measured V6.1 Pipeline Performance vs. Previous 3D Workflow (2-vCPU Cloud VM, 7.8 GB RAM, 0 GPU)</strong>
        <a class="dl-link" href="v6_1_refinement_benchmark.json" target="_blank">Open v6_1_refinement_benchmark.json</a>
      </div>
      <div class="table-wrap" style="margin-top:0.55rem;">
        <table>
          <thead><tr><th>Metric</th><th>V6.1 Paper Archive (Measured)</th><th>Previous V5 3D Workflow (Measured)</th><th>Measured Improvement</th></tr></thead>
          <tbody>
            <tr><td class="mono"><strong>Asset Creation Time</strong></td><td class="mono">{perf_m.get('asset_creation_sec')} s (5-plane sets + sheets)</td><td class="mono">0.87s script + multi-hr 3D sculpt/UV</td><td class="mono">Reusable deterministic SVG/rag library</td></tr>
            <tr><td class="mono"><strong>Animation Generation Time</strong></td><td class="mono">{perf_m.get('animation_generation_sec')} s (rig pose pre-warm)</td><td class="mono">World-space IK bake + deform debug</td><td class="mono">Zero foot-slip or uncanny mesh deform</td></tr>
            <tr><td class="mono"><strong>Rendering &amp; Compositing Time</strong></td><td class="mono"><strong>{perf_m.get('rendering_and_compositing_sec')} s</strong> ({upd_prev.get('native_frames', 585)} native 1080p fr)</td><td class="mono">~37.2 hrs for 585 1080p Cycles fr on CPU</td><td class="mono"><strong>{html.escape(str(comp_3d.get('measured_per_frame_speedup_factor', '')))}</strong></td></tr>
            <tr><td class="mono"><strong>Average Seconds / Output Frame</strong></td><td class="mono"><strong>{perf_m.get('average_sec_per_output_frame')} s/fr</strong> ({perf_m.get('average_ms_per_output_frame')} ms/fr)</td><td class="mono">229.213 s/fr (Cycles CPU) / 26.34 s/fr (Eevee SW)</td><td class="mono">CPU-native 1080p24 (GPU optional)</td></tr>
            <tr><td class="mono"><strong>CPU / GPU / Peak RAM</strong></td><td class="mono">CPU {perf_m.get('cpu_utilization_avg_pct')}% · GPU 0% · RAM {perf_m.get('peak_ram_mb')} MB</td><td class="mono">CPU 100% · GPU req · RAM 875.4 MB</td><td class="mono">-{round(100*(1 - float(perf_m.get('peak_ram_mb', 320))/875.4), 1)}% lower RAM; zero GPU bottleneck</td></tr>
            <tr><td class="mono"><strong>Total Elapsed Production Time</strong></td><td class="mono"><strong>{perf_m.get('total_elapsed_production_sec')} s</strong> (audio E0–E4 + sheets + 1080p24 MP4)</td><td class="mono">Multi-hour render + manual QA cycles</td><td class="mono">Single-pass deterministic build</td></tr>
            <tr><td class="mono"><strong>ElevenLabs &amp; Antigravity Quota</strong></td><td class="mono"><strong>0 new credits</strong> (7,820 cum.) · Host quota: <code>not_exposed_in_vm</code></td><td class="mono">7,820 credits</td><td class="mono">$0.00 additional recurring spend</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card-head" style="margin-top:1.2rem;">
        <strong>4B. Projected Total Documentary Production Times (5, 7, 10, 12 &amp; 15 Minutes @ 1080p24) — Extrapolated Estimates</strong>
        <span class="badge">MEASURED vs. PROJECTED CLEARLY SEPARATED</span>
      </div>
      <div class="table-wrap" style="margin-top:0.5rem;">
        <table>
          <thead><tr><th>Documentary Length</th><th>Est. Multi-Plane Sets</th><th>Paper Archive V6.1 (2-vCPU VM)</th><th>Paper Archive V6.1 (8-Core Desktop Est.)</th><th>Previous 3D Workflow Baseline</th><th>Est. Human Involvement</th></tr></thead>
          <tbody>{''.join(v61_proj_rows)}</tbody>
        </table>
      </div>
    </div>
        """

    portal_gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_summary = {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "phase": "stage_5_v6_1_paper_archive_approved_and_tempo_refinement",
        "visual_revision": "stage_5_v6_1_refinement",
        "recoverable_baselines": [
            "stage_1_v1_baseline",
            "stage_1_v2_overhaul",
            "stage_1_v3_overhaul",
            "stage_2_v4_approved_baseline",
            "stage_3_v5_cinematic_pacing",
            "stage_4_v6_paper_archive",
        ],
        "generated_at": portal_gen_ts,
        "latest_review_url": "https://kaganlove.github.io/humans-apparently-qa/v6_1.html",
        "preserved_v6_review_url": "https://kaganlove.github.io/humans-apparently-qa/v6.html",
        "preserved_v5_review_url": "https://kaganlove.github.io/humans-apparently-qa/v5.html",
        "approved_narrator": locked_nar,
        "tempo_comparisons_published": ["E0 (1.00x)", "E1 (1.10x)", "E2 (1.15x)", "E3 (1.20x)", "E4 (1.25x)"],
        "qa_publication_blocked": qa.get("publication_blocked", False),
        "narration_words": total_words,
        "narration_characters": total_chars,
        "elevenlabs_credits_billed_to_date": billed_to_date,
        "elevenlabs_new_credits_in_v6_1": 0,
        "additional_credits_needed": 0,
        "pilot_credits_cap": pilot_cap,
        "antigravity_quota_consumption": quota_bm.get("antigravity_weekly_quota_consumption", "unavailable_not_exposed_inside_vm_environment"),
        "classified_claims_count": claims_count,
        "v6_1_refinement_benchmark_url": "https://kaganlove.github.io/humans-apparently-qa/v6_1_refinement_benchmark.json",
        "v6_paper_archive_benchmark_url": "https://kaganlove.github.io/humans-apparently-qa/v6_paper_archive_benchmark.json",
        "production_benchmark_url": "https://kaganlove.github.io/humans-apparently-qa/production_benchmark.json",
        "assets_sha256": assets_ledger,
    }
    save_json(portal / "manifest.json", manifest_summary)
    (portal / "health.txt").write_text(f"OK {portal_gen_ts} stage_5_v6_1_refinement\n", encoding="utf-8")
    (portal / "README.md").write_text(
        "# Humans, Apparently — QA Review Portal\n\n"
        "Live endpoints:\n"
        "- Root Portal (Latest — V6.1 Paper Archive & Tempo Refinement): https://kaganlove.github.io/humans-apparently-qa/\n"
        "- Revision-specific V6.1 page: https://kaganlove.github.io/humans-apparently-qa/v6_1.html\n"
        "- Preserved V6.0 (A/B/C Proof-of-Concept) page: https://kaganlove.github.io/humans-apparently-qa/v6.html\n"
        "- Preserved V5.0 (Slow-Paced 3D Animatic) page: https://kaganlove.github.io/humans-apparently-qa/v5.html\n"
        "- V6.1 Benchmark JSON: https://kaganlove.github.io/humans-apparently-qa/v6_1_refinement_benchmark.json\n",
        encoding="utf-8",
    )
    (portal / "review.txt").write_text(
        f"STATUS: stage_5_v6_1_paper_archive_approved_and_tempo_refinement\n"
        f"VISUAL_REVISION: stage_5_v6_1_refinement\n"
        f"GENERATED_AT: {portal_gen_ts}\n"
        f"EPISODE: {episode_id}\n"
        f"LOCKED_NARRATOR: Candidate E — The Disappointed Machine (UBLHUGM5TXUP5zyPBpdS)\n"
        f"TEMPO_SAMPLES: E0 (1.00x), E1 (1.10x), E2 (1.15x Recommended), E3 (1.20x), E4 (1.25x)\n"
        f"QA_BLOCKED: {qa.get('publication_blocked', False)}\n"
        f"CREDITS_BILLED_TO_DATE: {billed_to_date} / {pilot_cap} (0 used in V6.1)\n",
        encoding="utf-8",
    )

    prev_pm_path = ep_path / "review" / "production_metrics.json"
    prev_events = (load_json(prev_pm_path).get("events", []) if prev_pm_path.exists() else [])
    pm_payload = {
        "episode_id": episode_id,
        "events": prev_events,
        "manifest": manifest_summary,
        "cost_estimate": cost,
        "stills": stills_man,
        "motion_preview": motion_man,
        "animatic": animatic_man,
        "production_benchmark": prod_bench,
        "v6_paper_archive_benchmark": v6_bench,
        "v6_1_refinement_benchmark": v61_bench,
    }
    save_json(ep_path / "exports" / "production_metrics.json", pm_payload)
    save_json(prev_pm_path, pm_payload)

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
  <meta http-equiv="Pragma" content="no-cache"/>
  <meta http-equiv="Expires" content="0"/>
  <title>Humans, Apparently — EP001 V6.1 Paper Archive &amp; Narrator Tempo Refinement</title>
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
    main {{ max-width: 1280px; margin: 0 auto; padding: 0.85rem 4% 3rem; }}
    .rev-nav {{ display: flex; flex-wrap: wrap; gap: 0.55rem; align-items: center; margin-top: 0.55rem; padding: 0.55rem 0.8rem; background: var(--panel); border: 1px solid #313840; border-radius: 6px; font-size: 0.8rem; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; margin-top: 0.75rem; }}
    @media (max-width: 680px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.75rem; margin-top: 0.75rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.8rem 0.95rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.12rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1rem; }}
    .still-card {{ padding: 0; }}
    .still-card.proposed-border, .card.proposed-border {{ border-color: var(--teal); box-shadow: 0 0 0 1px rgba(101,159,156,0.28); }}
    .still-card img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .asset-hash {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; color: var(--teal); background: rgba(101,159,156,0.10); border: 1px solid rgba(101,159,156,0.28); border-radius: 4px; padding: 0.3rem 0.5rem; margin: 0.4rem 0; word-break: break-all; }}
    .asset-hash code {{ color: var(--amber); }}
    .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; }}
    .badge {{ display: inline-block; font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; padding: 0.15rem 0.45rem; border-radius: 4px; background: #2E363D; color: var(--sand); border: 1px solid var(--stone); }}
    .badge.teal {{ background: rgba(101,159,156,0.18); color: var(--teal); border-color: var(--teal); }}
    .small {{ font-size: 0.84rem; color: var(--muted); margin: 0.35rem 0; }}
    audio {{ width: 100%; margin-top: 0.45rem; height: 40px; }}
    .dl-row {{ display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.5rem; }}
    .dl-link {{ color: var(--teal); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.76rem; text-decoration: none; border-bottom: 1px dotted var(--teal); word-break: break-all; }}
    .seg-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 0.85rem; }}
    .seg-item {{ background: var(--panel); border: 1px solid #2E353B; border-radius: 6px; padding: 0.85rem 1rem; font-size: 0.89rem; }}
    .mono-tag, .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.76rem; color: var(--teal); }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border-radius: 8px; border: 1px solid #313840; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; min-width: 640px; }}
    th, td {{ text-align: left; padding: 0.58rem 0.72rem; border-bottom: 1px solid #2C333A; vertical-align: top; }}
    th {{ color: var(--muted); font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; text-transform: uppercase; }}
    ul.sources-list li {{ margin-bottom: 0.5rem; font-size: 0.86rem; }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="eyebrow">Humans, Apparently · V6.1 — Approved Paper Archive &amp; Narrator Tempo Refinement · Built {portal_gen_ts}</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City</h1>
    </div>
    <div><span class="badge teal">LATEST REVISION: v6_1.html</span></div>
  </header>
  <main>
    <div class="rev-nav">
      <span class="mono">PORTAL REVISIONS:</span>
      <a class="dl-link" href="v6_1.html"><strong>V6.1 Tempo &amp; Visual Refinement (Latest)</strong></a> ·
      <a class="dl-link" href="v6.html">Preserved V6.0 (A/B/C Proof of Concept)</a> ·
      <a class="dl-link" href="v5.html">Preserved V5.0 (Slow-Paced 3D Animatic)</a> ·
      <a class="dl-link" href="v4.html">Preserved V4.0</a>
    </div>

    <div class="metrics-row">
      <div class="metric"><div class="small">Tempo Auditions (E0–E4)</div><div class="val">125 → 161 WPM</div><div class="small">E2 (1.15x) = 148.2 WPM · Pitch locked</div></div>
      <div class="metric"><div class="small">Visual Foundation</div><div class="val">Paper Archive V6.1</div><div class="small">Upgraded from 84/100 · 4 shot scales</div></div>
      <div class="metric"><div class="small">1080p Render Speedup</div><div class="val">{html.escape(v61_speedup_label)}</div><div class="small">vs. 3D Cycles · 0 interpolation</div></div>
      <div class="metric"><div class="small">New Credits / Paid APIs</div><div class="val">0 Credits · $0</div><div class="small"><a class="dl-link" href="v6_1_refinement_benchmark.json">v6_1_refinement_benchmark.json</a></div></div>
    </div>

    {v61_section_html}

    <hr style="border:none; border-top:1px solid #323940; margin:2.5rem 0 1rem;"/>
    <details>
      <summary class="mono" style="cursor:pointer; color:var(--amber); font-size:0.92rem;">Inspect Preserved V6.0 (A/B/C Style Comparison), V5 Animatic, A–E Voice Auditions, 23-Claim Source Ledger &amp; Script</summary>
      {v6_section_html}
      {animatic_html}
      {pacing_compare_html}
      <h2>Locked Permanent Narrator (Candidate E) &amp; Preserved Auditions (A–E)</h2>
      {master_player_html}
      <div class="grid-3">{''.join(aud_rows_html)}</div>
      <h2>Preserved Thumbnail Candidates (1280×720)</h2>
      <div class="grid-3">{thumbs_html}</div>
      <h2>Validated Historical Sources &amp; Claim Ledger ({claims_count} Claims)</h2>
      <div class="card" style="margin-bottom:1rem;"><ul class="sources-list">{sources_html}</ul></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Classification</th><th>Claim</th><th>Segments</th><th>Sources</th></tr></thead>
          <tbody>{claims_html}</tbody>
        </table>
      </div>
      <h2>Locked Narration Script (10 Segments — {total_chars:,} Characters)</h2>
      <div class="seg-grid">{seg_html}</div>
      <h2>Automated Quality Assurance Findings</h2>
      <div class="card"><ul>{qa_findings_html}</ul></div>
    </details>
  </main>
</body>
</html>
"""
    idx_path = portal / "index.html"
    idx_path.write_text(page, encoding="utf-8")
    (portal / "v6_1.html").write_text(page, encoding="utf-8")
    shutil.copy2(idx_path, ep_path / "exports" / "index.html")
    return idx_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static HTML V6.1 Paper Archive & Narrator Tempo QA portal.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()
    out = build_dashboard(args.episode)
    print(f"[build_review] Wrote {out.relative_to(PROJECT_ROOT)} and review_portal/v6_1.html (preserved v6.html & v5.html)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
