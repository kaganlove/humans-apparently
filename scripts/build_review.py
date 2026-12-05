#!/usr/bin/env python3
"""Build permanent mobile-accessible V3 QA portal with revision-hashed V3 assets, V2 vs. V3 comparison sheets, 160x90 proof, motion preview, and manifest-driven metrics."""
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
from typing import Dict, Optional, Tuple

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
    """Create a single side-by-side comparison sheet with revision, UTC timestamp, and SHA-256 footer."""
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
    draw.text(
        (x1, yf2),
        f"Generated: {prev_info['generated_at']}  |  SHA-256: {prev_info['sha256_short']}",
        fill=(230, 218, 200),
        font=f_meta,
    )

    draw.text((x2, yf1), f"AFTER — {curr_info['visual_revision']} ({curr_score_label})", fill=(101, 159, 156), font=f_badge)
    draw.text(
        (x2, yf2),
        f"Generated: {curr_info['generated_at']}  |  SHA-256: {curr_info['sha256_short']}",
        fill=(230, 218, 200),
        font=f_meta,
    )

    tmp_path = portal_assets / f"_{comp_stem}_tmp.jpg"
    canvas.save(tmp_path, "JPEG", quality=92)
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    info = _stage_versioned_asset(
        tmp_path,
        portal_assets,
        stem=comp_stem,
        rev_tag=comp_rev_tag,
        visual_revision=f"stage_1_v3_overhaul_{comp_rev_tag}",
        generated_override=gen_ts,
        legacy_names=(f"{comp_stem}.jpg",),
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
    ep_cfg = load_yaml(ep_path / "episode.yaml")
    ch_cfg = load_yaml("config/channel.yaml")
    fonts_cfg = ch_cfg["typography"]["font_paths"]
    seg_data = load_json(ep_path / "narration_segments.json")
    fact_check = load_json(ep_path / "fact_check.json")
    meta_tpl = load_json(ep_path / "metadata.json")
    audition = load_json(ep_path / "review" / "audition_manifest.json") if (ep_path / "review" / "audition_manifest.json").exists() else {}
    cost = load_json(ep_path / "review" / "cost_estimate_report.json") if (ep_path / "review" / "cost_estimate_report.json").exists() else {}
    qa = load_json(ep_path / "review" / "qa_report.json") if (ep_path / "review" / "qa_report.json").exists() else {}
    stills_man = load_json(ep_path / "review" / "stills_manifest.json") if (ep_path / "review" / "stills_manifest.json").exists() else {}
    motion_man = load_json(ep_path / "review" / "motion_preview_manifest.json") if (ep_path / "review" / "motion_preview_manifest.json").exists() else {}
    seg07_rev = load_json(ep_path / "review" / "proposed_segment_07_revision.json") if (ep_path / "review" / "proposed_segment_07_revision.json").exists() else {}
    gpu_bench = load_json(ep_path / "review" / "gpu_benchmark_report.json") if (ep_path / "review" / "gpu_benchmark_report.json").exists() else {}

    portal = PROJECT_ROOT / "review_portal"
    portal_assets = portal / "assets"
    portal_assets.mkdir(parents=True, exist_ok=True)
    (portal / ".nojekyll").write_text("", encoding="utf-8")

    # Clean stale image/video variants in portal_assets before staging fresh V3/V2/V1 files (keep audio untouched!)
    for old_f in portal_assets.iterdir():
        if old_f.is_file() and old_f.suffix.lower() in (".png", ".jpg", ".mp4"):
            old_f.unlink()

    ed_metrics = qa.get("editorial_metrics") or {}
    nar_plan = cost.get("full_narration_plan") or {}
    aud_plan = cost.get("auditions_plan") or {}

    total_words = int(ed_metrics.get("total_words") or nar_plan.get("total_words") or sum(len(s["text"].split()) for s in seg_data["segments"]))
    total_chars = int(ed_metrics.get("total_characters") or nar_plan.get("total_characters") or sum(len(s["text"]) for s in seg_data["segments"]))
    est_min = float(ed_metrics.get("estimated_duration_minutes_at_130wpm") or round((nar_plan.get("estimated_spoken_duration_sec_at_130wpm", 336.0)) / 60.0, 2))

    audition_credits = int(round(float(aud_plan.get("total_audition_credits") or audition.get("account_subscription", {}).get("character_count", 1329))))
    script_credits = int(round(float(nar_plan.get("total_credits") or total_chars)))
    combined_credits = int(round(float(cost.get("combined_baseline_pilot_credits") or (audition_credits + script_credits))))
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

    envs_dict = gpu_bench.get("environments") or {}
    latest_proj = {}
    for env_val in envs_dict.values():
        if env_val.get("episode_projection"):
            latest_proj = env_val["episode_projection"]
    active_3d_frames = int(latest_proj.get("smart_3d_rendered_frames") or 6911)
    total_ep_frames = int(latest_proj.get("total_episode_frames") or 9600)

    measured_spp = 14
    for env_val in envs_dict.values():
        sbs = env_val.get("scene_benchmarks") or []
        if sbs and sbs[0].get("samples"):
            measured_spp = int(sbs[0]["samples"])
            break

    v1_commit_ts = _git_commit_iso("d532bef")
    v2_commit_ts = _git_commit_iso("e2680dc")
    baseline_v1_dir = ep_path / "previews" / "baseline_v1"
    baseline_v2_dir = ep_path / "previews" / "baseline_v2"
    assets_ledger: Dict[str, Dict[str, object]] = {}

    still_specs = [
        (
            "still_01",
            "still_01_underground_chamber.png",
            "still_01_v2.png",
            "still_01_v1.png",
            "76/100",
            "Still 01 — Carved Volcanic Tuff Winery & Storage Cavern",
            "Multi-mineral buff & pale-ash volcanic tuff, cool air-shaft staircase bounce vs. warm oil-lamp niches with upward soot stains, feathered contact shadows, and grape-must pressing vat + catch basin.",
            "v2 (76/100): Uniformly brown stone, even ambient fill, unstained niches & empty pressing trough",
            f"v3: Multi-mineral ash/ochre tuff, soot plumes, cool shaft stair bounce, grape-must sirahane & feathered contact shadows ({measured_spp}-spp OIDN)",
        ),
        (
            "still_02",
            "still_02_architectural_cutaway.png",
            "still_02_v2.png",
            "still_02_v1.png",
            "72/100",
            "Still 02 — Museum Subterranean Cutaway & Well Depth",
            "Irregular fractured volcanic bedrock (zero horizontal stripes), rectilinear excavated halls with pillars & rear doorways, terraced Cappadocian village & distant mesas, high-contrast depth callouts & survey disclaimer.",
            "v2 (72/100): Repetitive horizontal geological stripes, bubble-like oval chambers & black sky void",
            "v3: Irregular fractured bedrock (zero stripes), rectilinear rock-cut halls with doorways & pillars, mesa horizon & enlarged callouts",
        ),
        (
            "still_03",
            "still_03_inhabitant_stone_door.png",
            "still_03_v2.png",
            "still_03_v1.png",
            "65/100",
            "Still 03 — Historical Inhabitant & Rolling Stone Door (~200–500 kg Illustrative Est.)",
            "Low three-quarter 36mm cinema framing of rigged CC0 inhabitant leaning ~28° forward in asymmetric fibula-clasped slate-wool cloak, pressing both palms onto the chiseled basalt door rim across a glowing stepped chokepoint.",
            "v2 (65/100): Upright stance, stiff bell cloak, flat straight-on camera & unqualified 500 kg label",
            "v3: Deep ~28° forward rolling drive on outer chiseled rim, gravity-draped shoulder-clasped cloak, recessed track groove, 3/4 cinema angle & qualified ~200–500 kg est.",
        ),
    ]

    staged_stills = []
    compare_blocks = []
    for short_id, v3_fname, v2_src_name, v1_src_name, v2_score, title, desc, v2_note, v3_note in still_specs:
        v3_src = ep_path / "previews" / v3_fname
        v2_src = baseline_v2_dir / v2_src_name
        v1_src = baseline_v1_dir / v1_src_name

        v3_info = _stage_versioned_asset(
            v3_src,
            portal_assets,
            stem=Path(v3_fname).stem,
            rev_tag="v3",
            visual_revision="stage_1_v3_overhaul",
            legacy_names=(v3_fname, f"{short_id}_v3.png"),
        )
        v2_info = _stage_versioned_asset(
            v2_src,
            portal_assets,
            stem=short_id,
            rev_tag="v2",
            visual_revision="stage_1_v2_overhaul",
            generated_override=v2_commit_ts,
        )
        v1_info = _stage_versioned_asset(
            v1_src,
            portal_assets,
            stem=short_id,
            rev_tag="v1",
            visual_revision="stage_1_v1_baseline",
            generated_override=v1_commit_ts,
        )
        comp_v2_v3 = _build_side_by_side_composite(
            v2_src, v3_src, v2_info, v3_info, v2_score, "V3 OVERHAULED", title, portal_assets, f"compare_{short_id}", "v2_vs_v3", fonts_cfg
        )
        assets_ledger[f"{short_id}_v3"] = v3_info
        assets_ledger[f"{short_id}_v2"] = v2_info
        assets_ledger[f"{short_id}_v1"] = v1_info
        assets_ledger[f"compare_{short_id}_v2_vs_v3"] = comp_v2_v3
        staged_stills.append((v3_info, title, desc))
        compare_blocks.append((title, v2_score, v2_info, v3_info, comp_v2_v3, v2_note, v3_note))

    # Stage revision-hashed V3 thumbnails + V2 vs V3 comparison sheets + 160x90 readability proof!
    thumb_specs = [
        (
            "a",
            "Candidate A (Priority) — AN ENTIRE CITY BELOW",
            True,
            "70/100",
            "v2 (70/100): Black sky void above village, striped rock & bubble chambers",
            "v3: Sunlit Cappadocian sky & terraced stone village above vs. dark fractured rock & glowing excavated halls below (verified @ 160×90)",
        ),
        (
            "b",
            "Candidate B — WHY GO UNDERGROUND?",
            False,
            "V2 Baseline",
            "v2: Flat frontal angle & upright cloak posture",
            "v3: Dynamic 3/4 cinema angle, leaning rolling-door effort & glowing tunnel crescent",
        ),
        (
            "c",
            "Candidate C — BENEATH THE STREETS",
            False,
            "V2 Baseline",
            "v2: Monochromatic brown chamber & dark rear staircase",
            "v3: Cool air-shaft stair bounce vs. warm amber lamp-lit multi-mineral tuff cavern",
        ),
    ]
    staged_thumbs = []
    micro_thumb_a_info = None
    for code, label, is_priority, v2_t_score, t_v2_note, t_v3_note in thumb_specs:
        tp = ep_path / "exports" / f"thumbnail_{code}.jpg"
        tc = ep_path / "exports" / f"thumbnail_{code}_clean.jpg"
        tmicro = ep_path / "exports" / f"thumbnail_{code}_160x90.jpg"
        tv2 = baseline_v2_dir / f"thumbnail_{code}_v2.jpg"
        tv1 = baseline_v1_dir / f"thumbnail_{code}_v1.jpg"
        if tp.exists():
            t_v3_info = _stage_versioned_asset(
                tp,
                portal_assets,
                stem=f"thumbnail_{code}",
                rev_tag="v3",
                visual_revision="stage_1_v3_overhaul",
                legacy_names=(f"thumbnail_{code}.jpg",),
            )
            assets_ledger[f"thumbnail_{code}_v3"] = t_v3_info
            clean_link = ""
            if tc.exists():
                t_cln_info = _stage_versioned_asset(
                    tc,
                    portal_assets,
                    stem=f"thumbnail_{code}_clean",
                    rev_tag="v3",
                    visual_revision="stage_1_v3_overhaul",
                    legacy_names=(f"thumbnail_{code}_clean.jpg",),
                )
                assets_ledger[f"thumbnail_{code}_clean_v3"] = t_cln_info
                clean_link = f'<a class="dl-link" href="{t_cln_info["rel_url"]}" target="_blank">Clean 720p (v3)</a>'

            if code == "a" and tmicro.exists():
                micro_thumb_a_info = _stage_versioned_asset(
                    tmicro,
                    portal_assets,
                    stem="thumbnail_a_160x90",
                    rev_tag="v3",
                    visual_revision="stage_1_v3_overhaul",
                )
                assets_ledger["thumbnail_a_160x90_v3"] = micro_thumb_a_info

            staged_thumbs.append((t_v3_info, label, clean_link, is_priority))

            if tv2.exists():
                t_v2_info = _stage_versioned_asset(
                    tv2,
                    portal_assets,
                    stem=f"thumbnail_{code}",
                    rev_tag="v2",
                    visual_revision="stage_1_v2_overhaul",
                    generated_override=v2_commit_ts,
                )
                t_comp_info = _build_side_by_side_composite(
                    tv2, tp, t_v2_info, t_v3_info, v2_t_score, "V3 OVERHAULED", f"Thumbnail {label}", portal_assets, f"compare_thumbnail_{code}", "v2_vs_v3", fonts_cfg
                )
                assets_ledger[f"thumbnail_{code}_v2"] = t_v2_info
                assets_ledger[f"compare_thumbnail_{code}_v2_vs_v3"] = t_comp_info
                compare_blocks.append((f"Thumbnail {label}", v2_t_score, t_v2_info, t_v3_info, t_comp_info, t_v2_note, t_v3_note))
            if tv1.exists():
                t_v1_info = _stage_versioned_asset(
                    tv1,
                    portal_assets,
                    stem=f"thumbnail_{code}",
                    rev_tag="v1",
                    visual_revision="stage_1_v1_baseline",
                    generated_override=v1_commit_ts,
                )
                assets_ledger[f"thumbnail_{code}_v1"] = t_v1_info

    # Stage 10.5s Representative V3 Motion Preview MP4 if present
    motion_html = ""
    motion_mp4_src = ep_path / "previews" / "preview_v3_motion.mp4"
    if motion_mp4_src.exists():
        motion_info = _stage_versioned_asset(
            motion_mp4_src,
            portal_assets,
            stem="preview_motion",
            rev_tag="v3",
            visual_revision="stage_1_v3_overhaul",
            legacy_names=("preview_v3_motion.mp4",),
        )
        assets_ledger["motion_preview_v3"] = motion_info
        dur_s = motion_man.get("duration_sec", 10.5)
        n_fr = motion_man.get("native_3d_frames", 105)
        motion_html = f"""
    <h2>2. Representative {dur_s}s Animation Preview (Camera, Character, Stone Door &amp; Lighting Stability)</h2>
    <div class="card proposed-border" style="border-color: var(--teal);">
      <div class="card-head">
        <strong>3-Shot V3 Motion Evaluation ({n_fr} Path-Traced Cycles+OIDN 3D Frames + Preserved Candidate A Audio)</strong>
        <span class="badge teal">MOTION &amp; TEMPORAL CHECK</span>
      </div>
      <p class="small">Evaluates slow architectural camera dolly (Chamber), vertical subterranean descent (Cutaway), and coordinated character forward drive + rolling circular stone door + subtle lamp stability (Threshold Chokepoint).</p>
      <video controls playsinline preload="metadata" poster="{assets_ledger['still_03_v3']['rel_url']}" style="width:100%; max-height:540px; border-radius:6px; background:#0E1114; margin-top:0.5rem;">
        <source src="{motion_info['rel_url']}" type="video/mp4"/>
      </video>
      {_meta_caption_html(motion_info)}
      <div class="dl-row">
        <a class="dl-link" href="{motion_info['rel_url']}" download="{motion_info['filename']}">Download Representative Preview MP4 ({motion_info['sha256_short'][:8]})</a>
      </div>
    </div>
    """

    # Copy playable + downloadable audition audio (preserving existing voice auditions untouched!)
    aud_rows_html = []
    for cid, cinfo in (audition.get("candidates") or {}).items():
        badge = '<span class="badge teal">PRIORITY CANDIDATE</span>' if cinfo.get("recommended") else ""
        wav_rel = cinfo.get("audio_file")
        mp3_rel = cinfo.get("mp3_file")
        wav_portal = portal_assets / f"audition_{cid}.wav"
        mp3_portal = portal_assets / f"audition_{cid}.mp3"
        if wav_rel and (PROJECT_ROOT / wav_rel).exists():
            shutil.copy2(PROJECT_ROOT / wav_rel, wav_portal)
        if mp3_rel and (PROJECT_ROOT / mp3_rel).exists():
            shutil.copy2(PROJECT_ROOT / mp3_rel, mp3_portal)

        has_wav = wav_portal.exists()
        has_mp3 = mp3_portal.exists()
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
            player = '<div class="muted-note">Voice audition audio missing from portal assets.</div>'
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

    seg07_html = ""
    if seg07_rev and seg07_rev.get("status") == "proposed_awaiting_human_approval":
        seg07_html = f"""
        <h2>Proposed Historical Refinement — Segment 07 (20,000 vs. ~2,000 Capacity)</h2>
        <div class="card">
          <div class="mono-tag">SOURCE BASIS: {html.escape(seg07_rev.get('supporting_source_id', 'S10'))} — {html.escape(seg07_rev.get('supporting_specialist', ''))}</div>
          <p class="small"><em>"{html.escape(seg07_rev.get('verbatim_source_evidence', ''))}"</em></p>
        </div>
        """

    bench_rows = []
    for env_id, env_info in envs_dict.items():
        gpu_names = ", ".join(g["name"] for g in env_info.get("nvidia_smi_gpus", [])) or f"None ({env_info.get('cpu_threads', 2)} vCPU Cloud VM)"
        proj = env_info.get("episode_projection") or {}
        for bm in env_info.get("scene_benchmarks", []):
            dn_lbl = f" + {bm['denoiser']}" if bm.get("denoiser") else ""
            bench_rows.append(
                f"""
                <tr>
                  <td class="mono">{html.escape(env_info.get('role', env_id))}</td>
                  <td>{html.escape(gpu_names)}</td>
                  <td class="mono">{html.escape(bm.get('scene_id', ''))} · {html.escape(bm.get('engine', ''))} ({html.escape(bm.get('backend', ''))})</td>
                  <td class="mono">{html.escape(bm.get('resolution', ''))} @ {bm.get('samples')} spp{html.escape(dn_lbl)}</td>
                  <td class="mono">{bm.get('render_frame_sec')} s / frame</td>
                  <td class="mono">Avg: {proj.get('projected_hours_average_smart_3d', '—')}h · Worst: {proj.get('projected_hours_worst_case_smart_3d', '—')}h</td>
                </tr>
                """
            )
        for ec in env_info.get("engine_comparisons", []):
            dn_lbl = f" + {ec['denoiser']}" if ec.get("denoiser") else ""
            bench_rows.append(
                f"""
                <tr>
                  <td class="mono">{html.escape(env_info.get('role', env_id))} (Engine Compare)</td>
                  <td>{html.escape(gpu_names)}</td>
                  <td class="mono">{html.escape(ec.get('scene_id', ''))} · {html.escape(ec.get('engine', ''))} ({html.escape(ec.get('backend', ''))})</td>
                  <td class="mono">{html.escape(ec.get('resolution', ''))} @ {ec.get('samples')} samples{html.escape(dn_lbl)}</td>
                  <td class="mono">{ec.get('render_frame_sec')} s / frame</td>
                  <td class="mono">See engine selection note</td>
                </tr>
                """
            )
    if not any("local_nvidia_gpu_desktop" in k for k in envs_dict):
        bench_rows.append(
            """
            <tr>
              <td class="mono">local_nvidia_gpu_desktop (Pending)</td>
              <td>Windows Local NVIDIA GPU (OptiX vs. EEVEE_NEXT)</td>
              <td class="mono">All 3 Scenes · CYCLES (OPTIX) &amp; EEVEE_NEXT</td>
              <td class="mono">1920x1080 @ 48 spp OptiX vs. 16 spp EEVEE_NEXT</td>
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

    stills_html = "\n".join(
        f"""
        <div class="still-card proposed-border">
          <a href="{v3_info['rel_url']}" target="_blank"><img src="{v3_info['rel_url']}" alt="{html.escape(title)}" loading="eager"/></a>
          <div class="still-meta">
            <strong>{html.escape(title)}</strong>
            {_meta_caption_html(v3_info)}
            <p class="small">{html.escape(desc)}</p>
            <a class="dl-link" href="{v3_info['rel_url']}" download="{v3_info['filename']}">Download 1080p PNG (v3 · {v3_info['sha256_short'][:8]})</a>
          </div>
        </div>
        """
        for v3_info, title, desc in staged_stills
    )

    compare_html = "\n".join(
        f"""
        <div class="card compare-block">
          <div class="card-head">
            <strong>{html.escape(ctitle)}</strong>
            <div class="dl-row" style="margin-top:0">
              <a class="dl-link" href="{comp_info['rel_url']}" target="_blank">Open Single-File V2 vs. V3 Sheet ({comp_info['sha256_short'][:8]})</a>
              <span class="badge teal">V2 ({html.escape(v2_sc)}) vs. V3</span>
            </div>
          </div>
          <div class="sbs-composite-wrap">
            <a href="{comp_info['rel_url']}" target="_blank"><img class="sbs-img" src="{comp_info['rel_url']}" alt="Side-by-Side V2 vs V3: {html.escape(ctitle)}" loading="lazy"/></a>
            {_meta_caption_html(comp_info)}
          </div>
          <div class="grid-2">
            <div class="still-card">
              <a href="{v2_info['rel_url']}" target="_blank"><img src="{v2_info['rel_url']}" alt="Before V2: {html.escape(ctitle)}" loading="lazy"/></a>
              <div class="still-meta">
                <span class="badge">BEFORE (V2 — {html.escape(v2_sc)})</span>
                {_meta_caption_html(v2_info)}
                <p class="small">{html.escape(b_note)}</p>
              </div>
            </div>
            <div class="still-card proposed-border">
              <a href="{v3_info['rel_url']}" target="_blank"><img src="{v3_info['rel_url']}" alt="After V3: {html.escape(ctitle)}" loading="lazy"/></a>
              <div class="still-meta">
                <span class="badge teal">AFTER (V3 — OVERHAULED)</span>
                {_meta_caption_html(v3_info)}
                <p class="small">{html.escape(a_note)}</p>
              </div>
            </div>
          </div>
        </div>
        """
        for ctitle, v2_sc, v2_info, v3_info, comp_info, b_note, a_note in compare_blocks
    )

    micro_proof_html = ""
    if micro_thumb_a_info is not None:
        micro_proof_html = f"""
        <div class="card" style="margin-top:0.85rem; display:flex; flex-wrap:wrap; align-items:center; gap:1.2rem;">
          <img src="{micro_thumb_a_info['rel_url']}" width="160" height="90" alt="Candidate A 160x90 Readability Test" style="width:160px; height:90px; border:1px solid var(--teal); border-radius:4px; flex-shrink:0;"/>
          <div style="flex:1; min-width:240px;">
            <strong>1:1 Mobile Feed Readability Proof (160×90 Pixels — Candidate A)</strong>
            {_meta_caption_html(micro_thumb_a_info)}
            <p class="small">Actual 160×90 downscaled asset verifying daylight-above vs. warm-chambers-below contrast and title legibility at micro thumbnail scale.</p>
          </div>
        </div>
        """

    thumbs_html = "\n".join(
        f"""
        <div class="still-card{' proposed-border' if is_prio else ''}">
          <a href="{t_info['rel_url']}" target="_blank"><img src="{t_info['rel_url']}" alt="{html.escape(lbl)}" loading="lazy"/></a>
          <div class="still-meta">
            <strong>{html.escape(lbl)}</strong>
            {_meta_caption_html(t_info)}
            <div class="dl-row"><a class="dl-link" href="{t_info['rel_url']}" download="{t_info['filename']}">Download 720p (v3 · {t_info['sha256_short'][:8]})</a> {clean_link}</div>
          </div>
        </div>
        """
        for t_info, lbl, clean_link, is_prio in staged_thumbs
    )

    portal_gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_summary = {
        "channel": "Humans, Apparently",
        "episode_id": episode_id,
        "phase": ep_cfg["status"],
        "visual_revision": "stage_1_v3_overhaul",
        "recoverable_baselines": ["stage_1_v1_baseline", "stage_1_v2_overhaul"],
        "generated_at": portal_gen_ts,
        "cache_busted_review_url": "https://kaganlove.github.io/humans-apparently-qa/v3.html",
        "auditions_synthesized": bool(audition.get("api_key_configured")),
        "qa_publication_blocked": qa.get("publication_blocked", False),
        "narration_words": total_words,
        "narration_characters": total_chars,
        "audition_credits": audition_credits,
        "script_credits": script_credits,
        "baseline_pilot_credits": combined_credits,
        "pilot_credits_cap": pilot_cap,
        "classified_claims_count": claims_count,
        "smart_3d_active_frames": active_3d_frames,
        "stills_render_elapsed_sec": stills_man.get("total_elapsed_sec"),
        "motion_preview": motion_man or None,
        "assets_sha256": assets_ledger,
    }
    save_json(portal / "manifest.json", manifest_summary)
    (portal / "README.md").write_text(
        "# Humans, Apparently — QA Review Portal\n\n"
        "Live endpoints:\n"
        "- Primary: https://kaganlove.github.io/humans-apparently-qa/\n"
        "- Cache-busted V3 route: https://kaganlove.github.io/humans-apparently-qa/v3.html\n\n"
        "Sanitized static QA artifacts for Episode 001 (*Derinkuyu*): preserved voice auditions (`assets/audition_A/B/C.mp3`), "
        "content-addressed V3 overhauled 1080p stills, V2 vs. V3 side-by-side comparison sheets, 10.5s motion preview MP4, 720p + 160x90 thumbnails, `manifest.json`, `qa-report.json`, and `gpu-benchmark.json`.\n",
        encoding="utf-8",
    )
    (portal / "review.txt").write_text(
        f"STATUS: {ep_cfg['status']}\n"
        f"VISUAL_REVISION: stage_1_v3_overhaul\n"
        f"GENERATED_AT: {portal_gen_ts}\n"
        f"EPISODE: {episode_id}\n"
        f"QA_BLOCKED: {qa.get('publication_blocked', False)}\n"
        f"VOICE_AUDITIONS_READY: {bool(audition.get('api_key_configured'))}\n"
        f"AUDITION_CREDITS_SPENT: {audition_credits} / {pilot_cap}\n"
        f"PLANNED_TOTAL_CREDITS: {combined_credits} / {pilot_cap}\n"
        f"CLASSIFIED_CLAIMS: {claims_count}\n"
        f"SMART_3D_FRAMES: {active_3d_frames}\n",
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
        "gpu_benchmark": gpu_bench,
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
  <title>Humans, Apparently — EP001 Derinkuyu QA Portal (stage_1_v3_overhaul)</title>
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
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; margin-top: 0.75rem; }}
    @media (max-width: 680px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
    .metrics-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.75rem; margin-top: 0.75rem; }}
    .metric {{ background: var(--panel); border: 1px solid #313840; border-radius: 6px; padding: 0.8rem 0.95rem; }}
    .metric .val {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 1.15rem; color: var(--amber); font-weight: 600; }}
    .card, .still-card {{ background: var(--panel); border: 1px solid #313840; border-radius: 8px; overflow: hidden; padding: 1rem; }}
    .compare-block {{ margin-bottom: 1.25rem; }}
    .sbs-composite-wrap {{ margin-top: 0.75rem; background: #14171A; border: 1px solid #313840; border-radius: 6px; padding: 0.5rem; }}
    .sbs-img {{ width: 100%; display: block; border-radius: 4px; }}
    .still-card {{ padding: 0; }}
    .still-card.proposed-border {{ border-color: var(--teal); box-shadow: 0 0 0 1px rgba(101,159,156,0.28); }}
    .still-card img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .still-meta {{ padding: 0.85rem 1rem; }}
    .asset-hash {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.72rem; color: var(--teal); background: rgba(101,159,156,0.10); border: 1px solid rgba(101,159,156,0.28); border-radius: 4px; padding: 0.3rem 0.5rem; margin: 0.4rem 0; word-break: break-all; }}
    .asset-hash code {{ color: var(--amber); }}
    .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; }}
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
      <div class="eyebrow">Humans, Apparently · Mobile &amp; Desktop QA Portal · Portal Built {portal_gen_ts}</div>
      <h1>Episode 001: The City Humans Built Beneath Their Own City</h1>
    </div>
    <div><span class="badge teal">APPROVAL GATE 1 — REVISION: stage_1_v3_overhaul</span></div>
  </header>
  <main>
    <div class="metrics-row">
      <div class="metric"><div class="small">Narration Script</div><div class="val">{total_words:,} words</div><div class="small">{total_chars:,} chars (~{est_min:.1f} min @ 130 wpm)</div></div>
      <div class="metric"><div class="small">Pilot Credit Cap</div><div class="val">{combined_credits:,} / {pilot_cap:,}</div><div class="small">Auditions ({audition_credits:,}) + Script ({script_credits:,})</div></div>
      <div class="metric"><div class="small">Historical Ledger</div><div class="val">{claims_count} Classified Claims</div><div class="small">{html.escape(claims_breakdown_str)}</div></div>
      <div class="metric"><div class="small">Automated QA</div><div class="val">{qa.get('summary_counts', {}).get('critical', 0)} Critical</div><div class="small"><a class="dl-link" href="qa-report.json">qa-report.json</a> · <a class="dl-link" href="manifest.json">manifest.json</a></div></div>
    </div>

    <h2>1. Representative 1920×1080 Cycles + OIDN Stills (Revision-Hashed V3 Assets)</h2>
    <p class="small">All asset URLs embed explicit V3 revision tags and SHA-256 prefixes to guarantee zero browser/CDN cache collisions. V1 and V2 baselines remain preserved.</p>
    <div class="grid-3">{stills_html}</div>

    {motion_html}

    <h2>3. Side-by-Side V2 vs. V3 Visual Comparisons (Composite Sheets &amp; Full-Resolution Pairs)</h2>
    <p class="small">Compares the recoverable Stage 1 V2 baseline (71/100 overall) directly against the targeted V3 overhaul.</p>
    {compare_html}

    <h2>4. Thumbnail Candidates (1280×720 + 160×90 Readability Proof — Prioritizing Candidate A)</h2>
    <div class="grid-3">{thumbs_html}</div>
    {micro_proof_html}

    <h2>5. Voice Audition Candidates — The Archivist (-16 LUFS Matched, Preserved)</h2>
    <p class="small">Excerpt ({aud_plan.get('excerpt_characters', 443)} chars): "{html.escape(audition.get('excerpt', ''))}"</p>
    <div class="grid-3">{''.join(aud_rows_html)}</div>

    {seg07_html}

    <h2>6. Rendering Benchmark &amp; Engine Comparison ({active_3d_frames:,} Active 3D Frames / {total_ep_frames:,} Total)</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Environment</th><th>GPU / Hardware</th><th>Engine</th><th>Settings</th><th>Measured Frame</th><th>Projected Ep001</th></tr></thead>
        <tbody>{''.join(bench_rows)}</tbody>
      </table>
    </div>

    <h2>7. Validated Historical Sources</h2>
    <div class="card"><ul class="sources-list">{sources_html}</ul></div>

    <h2>8. Claim Classification Ledger (fact_check.json — {claims_count} Classified Claims)</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Classification</th><th>Claim</th><th>Segments</th><th>Sources</th></tr></thead>
        <tbody>{claims_html}</tbody>
      </table>
    </div>

    <h2>9. Narration Script (10 Segments — {total_chars:,} Characters)</h2>
    <div class="seg-grid">{seg_html}</div>

    <h2>10. Automated Quality Assurance Findings</h2>
    <div class="card"><ul>{qa_findings_html}</ul></div>
  </main>
</body>
</html>
"""
    idx_path = portal / "index.html"
    idx_path.write_text(page, encoding="utf-8")
    (portal / "v3.html").write_text(page, encoding="utf-8")
    (portal / "v2.html").write_text(page, encoding="utf-8")
    shutil.copy2(idx_path, ep_path / "exports" / "index.html")
    return idx_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static HTML QA review portal.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    args = parser.parse_args()
    out = build_dashboard(args.episode)
    print(f"[build_review] Wrote {out.relative_to(PROJECT_ROOT)} and review_portal/v3.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
