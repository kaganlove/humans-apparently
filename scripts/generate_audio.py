#!/usr/bin/env python3
"""CLI for ElevenLabs validation, voice listing, dry-run cost calculation, auditions, and narration."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.cache import load_cache_manifest, normalize_narration_text  # noqa: E402
from src.audio.elevenlabs_client import ElevenLabsManager  # noqa: E402
from src.audio.mastering import concat_segments_with_pauses, measure_loudness  # noqa: E402
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, load_yaml, save_json  # noqa: E402


def cmd_dry_run(mgr: ElevenLabsManager, episode_id: str) -> dict:
    ep_path = episode_dir(episode_id)
    voice_cfg = load_yaml("config/voice.yaml")
    seg_data = load_json(ep_path / "narration_segments.json")

    aud_est_abc = mgr.estimate_cost(voice_cfg["audition_excerpt"])
    aud_est_de = mgr.estimate_cost(voice_cfg["audition_excerpt_expanded"])
    seg_estimates = []
    total_seg_chars = 0
    total_seg_credits = 0.0
    total_seg_usd = 0.0

    for seg in seg_data["segments"]:
        est = mgr.estimate_cost(seg["text"])
        words = len(seg["text"].split())
        est_sec = round((words / 130.0) * 60.0, 1)
        seg_estimates.append(
            {
                "segment_id": seg["segment_id"],
                "words": words,
                "estimated_duration_sec_at_130wpm": est_sec,
                **est,
            }
        )
        total_seg_chars += est["characters"]
        total_seg_credits += est["estimated_credits"]
        total_seg_usd += est["estimated_api_usd"]

    cache_manifest = load_cache_manifest()
    total_aud_credits = round(aud_est_abc["estimated_credits"] * 3 + aud_est_de["estimated_credits"] * 2, 2)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "episode_id": episode_id,
        "model_id": mgr.model_id,
        "api_key_configured": mgr.has_api_key(),
        "max_pilot_credits_cap": mgr.max_credits,
        "auditions_plan": {
            "candidate_count": 5,
            "preserved_abc_characters_each": aud_est_abc["characters"],
            "expanded_de_characters_each": aud_est_de["characters"],
            "expanded_de_credits_needed": round(aud_est_de["estimated_credits"] * 2, 2),
            "total_audition_characters": aud_est_abc["characters"] * 3 + aud_est_de["characters"] * 2,
            "total_audition_credits": total_aud_credits,
            "total_audition_api_usd_equivalent": round(aud_est_abc["estimated_api_usd"] * 3 + aud_est_de["estimated_api_usd"] * 2, 4),
        },
        "full_narration_plan": {
            "segment_count": len(seg_estimates),
            "total_characters": total_seg_chars,
            "total_words": sum(s["words"] for s in seg_estimates),
            "estimated_spoken_duration_sec_at_130wpm": round(sum(s["estimated_duration_sec_at_130wpm"] for s in seg_estimates) + 9 * 0.65, 1),
            "total_credits": round(total_seg_credits, 2),
            "total_api_usd_equivalent": round(total_seg_usd, 4),
            "segments": seg_estimates,
        },
        "combined_baseline_pilot_credits": round(total_aud_credits + total_seg_credits, 2),
        "remaining_contingency_credits": round(mgr.max_credits - (total_aud_credits + total_seg_credits), 2),
        "cache_ledger_summary": {
            "total_billed_credits_to_date": cache_manifest.get("total_billed_credits", 0.0),
            "total_api_requests_to_date": cache_manifest.get("total_api_requests", 0),
            "total_cache_hits_to_date": cache_manifest.get("total_cache_hits", 0),
        },
    }
    save_json(ep_path / "review" / "cost_estimate_report.json", report)
    return report


def cmd_audition(mgr: ElevenLabsManager, episode_id: str) -> dict:
    ep_path = episode_dir(episode_id)
    voice_cfg = load_yaml("config/voice.yaml")
    candidates_cfg = voice_cfg["candidates"]
    existing_manifest_path = ep_path / "review" / "audition_manifest.json"
    existing_manifest = load_json(existing_manifest_path) if existing_manifest_path.exists() else {}
    existing_cands = existing_manifest.get("candidates", {})

    out_candidates: dict = {}
    missing_cids: list[str] = []

    # 1. Strictly preserve any already-synthesized candidates (A, B, C — zero regeneration!)
    for cid, cinfo in candidates_cfg.items():
        dst_wav = ep_path / "audio" / f"audition_{cid}.wav"
        dst_mp3 = ep_path / "audio" / f"audition_{cid}.mp3"
        prev_c = existing_cands.get(cid, {})
        excerpt_key = cinfo.get("excerpt_key", "audition_excerpt")
        c_excerpt = normalize_narration_text(voice_cfg[excerpt_key])
        est = mgr.estimate_cost(c_excerpt)

        if dst_wav.exists() and prev_c.get("voice_id"):
            preserved = dict(prev_c)
            preserved["label"] = cinfo["label"]
            preserved["recommended"] = cinfo["recommended"]
            preserved["performance_profile"] = cinfo.get("performance_profile", {})
            preserved["voice_design_variant"] = " ".join(cinfo["voice_design_variant"].split())
            preserved["excerpt_used"] = c_excerpt
            preserved["characters_billed"] = preserved.get("characters_billed", est["characters"])
            preserved["credits_consumed"] = preserved.get("credits_consumed", est["estimated_credits"])
            preserved["status"] = "ready_preserved"
            out_candidates[cid] = preserved
        else:
            missing_cids.append(cid)

    if not missing_cids:
        manifest = {
            **existing_manifest,
            "episode_id": episode_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "all_5_auditions_ready_for_human_review",
            "excerpt_abc": normalize_narration_text(voice_cfg["audition_excerpt"]),
            "excerpt_de": normalize_narration_text(voice_cfg["audition_excerpt_expanded"]),
            "recommended_candidate": "D",
            "candidates": out_candidates,
        }
        save_json(existing_manifest_path, manifest)
        return manifest

    if not mgr.has_api_key():
        cmd_dry_run(mgr, episode_id)
        for cid in missing_cids:
            cinfo = candidates_cfg[cid]
            excerpt_key = cinfo.get("excerpt_key", "audition_excerpt")
            c_excerpt = normalize_narration_text(voice_cfg[excerpt_key])
            est = mgr.estimate_cost(c_excerpt)
            out_candidates[cid] = {
                "label": cinfo["label"],
                "recommended": cinfo["recommended"],
                "voice_id": None,
                "voice_name": cinfo["voice_name"],
                "performance_profile": cinfo.get("performance_profile", {}),
                "settings": cinfo["settings"],
                "voice_design_variant": " ".join(cinfo["voice_design_variant"].split()),
                "excerpt_used": c_excerpt,
                "audio_file": None,
                "mp3_file": None,
                "measured_duration_sec": None,
                "estimated_credits": est["estimated_credits"],
                "credits_consumed": 0.0,
                "status": "awaiting_elevenlabs_api_key_in_vm",
            }
        manifest = {
            "episode_id": episode_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "api_key_configured": False,
            "account_subscription": existing_manifest.get("account_subscription"),
            "status": "candidates_abc_live_awaiting_key_for_de",
            "excerpt": normalize_narration_text(voice_cfg["audition_excerpt"]),
            "excerpt_abc": normalize_narration_text(voice_cfg["audition_excerpt"]),
            "excerpt_de": normalize_narration_text(voice_cfg["audition_excerpt_expanded"]),
            "recommended_candidate": "D",
            "candidates": out_candidates,
        }
        save_json(existing_manifest_path, manifest)
        return manifest

    # Synthesize ONLY the missing new candidates (D and E — 1 initial audition each!)
    acct = mgr.validate_account()
    if not acct.get("authenticated"):
        raise RuntimeError(f"ElevenLabs authentication failed: {acct.get('error', 'unknown error')}")
    rem_sub_credits = (acct.get("subscription") or {}).get("remaining_account_credits")
    needed_new_credits = sum(
        mgr.estimate_cost(voice_cfg[candidates_cfg[cid].get("excerpt_key", "audition_excerpt")])["estimated_credits"]
        for cid in missing_cids
    )
    mgr.check_budget_allowance(needed_new_credits, account_remaining_credits=rem_sub_credits)

    selected_voices = mgr.select_british_archivist_candidates(target_ids=missing_cids)
    for cid in missing_cids:
        cinfo = candidates_cfg[cid]
        excerpt_key = cinfo.get("excerpt_key", "audition_excerpt")
        c_excerpt = voice_cfg[excerpt_key]
        vmeta = selected_voices[cid]
        vid = vmeta["voice_id"]
        dst_wav = ep_path / "audio" / f"audition_{cid}.wav"
        dst_mp3 = ep_path / "audio" / f"audition_{cid}.mp3"
        entry = mgr.synthesize_segment(
            segment_id=f"audition_{cid}",
            text=c_excerpt,
            voice_id=vid,
            voice_settings_dict=cinfo["settings"],
            dst_wav_path=dst_wav,
            normalize_loudness=True,
            account_remaining_credits=rem_sub_credits,
        )
        __import__("subprocess").run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(dst_wav), "-c:a", "libmp3lame", "-b:a", "128k", str(dst_mp3)],
            check=True,
        )
        loudness = measure_loudness(dst_wav)
        if rem_sub_credits is not None and not entry["cache_hit"]:
            rem_sub_credits = max(0.0, rem_sub_credits - entry["estimated_credits"])
        out_candidates[cid] = {
            "label": cinfo["label"],
            "recommended": cinfo["recommended"],
            "voice_id": vid,
            "voice_name": vmeta.get("name", ""),
            "voice_labels": vmeta.get("labels", {}),
            "performance_profile": cinfo.get("performance_profile", {}),
            "voice_design_variant": " ".join(cinfo["voice_design_variant"].split()),
            "excerpt_used": normalize_narration_text(c_excerpt),
            "settings": cinfo["settings"],
            "audio_file": str(dst_wav.relative_to(PROJECT_ROOT)),
            "mp3_file": str(dst_mp3.relative_to(PROJECT_ROOT)),
            "measured_duration_sec": entry["measured_duration_sec"],
            "loudness": loudness,
            "characters_billed": len(normalize_narration_text(c_excerpt)),
            "credits_consumed": 0.0 if entry["cache_hit"] else entry["estimated_credits"],
            "cache_hit": entry["cache_hit"],
            "status": "ready_live",
        }

    manifest = {
        "episode_id": episode_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "api_key_configured": True,
        "account_subscription": acct.get("subscription"),
        "status": "all_5_auditions_ready_for_human_review",
        "excerpt": normalize_narration_text(voice_cfg["audition_excerpt"]),
        "excerpt_abc": normalize_narration_text(voice_cfg["audition_excerpt"]),
        "excerpt_de": normalize_narration_text(voice_cfg["audition_excerpt_expanded"]),
        "recommended_candidate": "D",
        "candidates": out_candidates,
    }
    save_json(existing_manifest_path, manifest)
    return manifest


def cmd_generate_narration(mgr: ElevenLabsManager, episode_id: str, only_segment: str | None = None) -> dict:
    import time

    ep_path = episode_dir(episode_id)
    ep_cfg = load_yaml(ep_path / "episode.yaml")
    if not ep_cfg.get("approvals", {}).get("stage_1_voice_and_lookdev", False) and not only_segment:
        raise RuntimeError("Stage 1 approval gate is false in episode.yaml. Approve voice candidate before full synthesis.")

    voice_cfg = load_yaml("config/voice.yaml")
    approved = voice_cfg.get("approved_narrator") or {}
    voice_id = (os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or approved.get("voice_id", "").strip())
    if not voice_id:
        raise RuntimeError("Approved narrator voice_id missing in config/voice.yaml and ELEVENLABS_VOICE_ID.")

    settings = dict(approved.get("settings") or voice_cfg["candidates"]["E"]["settings"])
    seg_data = load_json(ep_path / "narration_segments.json")
    segments = seg_data["segments"]

    # Verify account & voice existence before any paid API calls (never silently substitute another voice!)
    rem_sub_credits = None
    if mgr.has_api_key():
        acct = mgr.validate_account()
        if not acct.get("authenticated"):
            raise RuntimeError(f"ElevenLabs authentication failed: {acct.get('error', 'unknown')}")
        rem_sub_credits = (acct.get("subscription") or {}).get("remaining_account_credits")
        avail_ids = {v["voice_id"] for v in mgr.list_voices()}
        if voice_id not in avail_ids:
            raise RuntimeError(
                f"Approved narrator voice_id '{voice_id}' ({approved.get('persona_name')}) not found in ElevenLabs account! "
                "Refusing to substitute another voice."
            )

    t_synth0 = time.monotonic()
    entries = []
    wav_paths = []
    for i, seg in enumerate(segments):
        sid = seg["segment_id"]
        if only_segment and sid != only_segment:
            continue
        prev_txt = segments[i - 1]["text"] if i > 0 else None
        next_txt = segments[i + 1]["text"] if i < len(segments) - 1 else None
        dst_wav = ep_path / "audio" / f"{sid}.wav"
        entry = mgr.synthesize_segment(
            segment_id=sid,
            text=seg["text"],
            voice_id=voice_id,
            voice_settings_dict=settings,
            dst_wav_path=dst_wav,
            previous_text=prev_txt,
            next_text=next_txt,
            normalize_loudness=False,
            account_remaining_credits=rem_sub_credits,
        )
        if rem_sub_credits is not None and not entry.get("cache_hit"):
            rem_sub_credits = max(0.0, rem_sub_credits - float(entry.get("estimated_credits", 0.0)))
        entries.append(entry)
        wav_paths.append(dst_wav)

    synth_elapsed_sec = round(time.monotonic() - t_synth0, 2)
    result: dict = {
        "approved_narrator": approved,
        "synthesis_elapsed_sec": synth_elapsed_sec,
        "segments_generated": entries,
    }
    if not only_segment:
        master_wav = ep_path / "exports" / "narration.wav"
        assembly = concat_segments_with_pauses(wav_paths, master_wav, inter_segment_pause_sec=2.1)
        narration_manifest = {
            "episode_id": episode_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "approved_narrator": approved,
            "synthesis_elapsed_sec": synth_elapsed_sec,
            "master_wav": str(master_wav.relative_to(PROJECT_ROOT)),
            "total_duration_sec": assembly["total_duration_sec"],
            "loudness": assembly["loudness"],
            "segment_timings": assembly["segments_timing"],
            "segments": entries,
        }
        save_json(ep_path / "exports" / "narration_manifest.json", narration_manifest)
        result["narration_manifest"] = narration_manifest
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="ElevenLabs audio synthesis, caching, and budget CLI.")
    parser.add_argument(
        "--mode",
        required=True,
        choices=["validate", "list-voices", "dry-run", "audition", "segment", "generate-all", "cache-info", "usage"],
    )
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--segment-id", default=None)
    args = parser.parse_args()

    mgr = ElevenLabsManager()
    if args.mode == "validate":
        out = mgr.validate_account()
    elif args.mode == "list-voices":
        out = {"voices": mgr.list_voices()}
    elif args.mode == "dry-run":
        out = cmd_dry_run(mgr, args.episode)
    elif args.mode == "audition":
        out = cmd_audition(mgr, args.episode)
    elif args.mode == "segment":
        if not args.segment_id:
            raise SystemExit("--segment-id required for --mode segment")
        out = cmd_generate_narration(mgr, args.episode, only_segment=args.segment_id)
    elif args.mode == "generate-all":
        out = cmd_generate_narration(mgr, args.episode)
    else:
        out = load_cache_manifest()

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
