"""Deterministic automated QA validator covering Editorial, Sources, Audio, Visuals, and Secret Hygiene."""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from src.audio.mastering import measure_loudness, probe_audio_duration
from src.config_loader import PROJECT_ROOT, episode_dir, load_env, load_json, load_yaml, save_json
from src.quality.editorial_lint import lint_narration_segments


def _finding(severity: str, sequence: str, evidence: str, recommendation: str, status: str = "open") -> Dict[str, str]:
    return {
        "severity": severity,
        "sequence": sequence,
        "evidence": evidence,
        "recommendation": recommendation,
        "status": status,
    }


def run_episode_qa(episode_id: str, stage: int = 1) -> Dict[str, Any]:
    load_env()
    ep_path = episode_dir(episode_id)
    findings: List[Dict[str, str]] = []

    # 1. Editorial & Narration Script Check
    seg_data = load_json(ep_path / "narration_segments.json")
    segments = seg_data.get("segments", [])
    ed_report = lint_narration_segments(segments)
    findings.extend(ed_report["findings"])
    if len(segments) != 10:
        findings.append(_finding("critical", "narration", f"Found {len(segments)} segments, expected 10.", "Restore all 10 approved segments."))

    # 2. Historical Source & Claim Ledger Coverage
    sources_md = (ep_path / "sources.md").read_text(encoding="utf-8")
    defined_sources = set(re.findall(r"^##\s+(S\d+)\b", sources_md, re.M))
    fact_check = load_json(ep_path / "fact_check.json")
    claims = fact_check.get("claims", [])
    seg_ids = {s["segment_id"] for s in segments}

    if len(claims) < 20:
        findings.append(_finding("major", "fact_check", f"Only {len(claims)} claims logged.", "Ensure complete claim coverage."))

    for clm in claims:
        cid = clm.get("claim_id", "unknown")
        if not clm.get("classification"):
            findings.append(_finding("critical", cid, "Missing claim classification.", "Assign valid historical classification."))
        for sid in clm.get("segment_ids", []):
            if sid not in seg_ids:
                findings.append(_finding("major", cid, f"Unknown segment_id {sid}", "Fix segment link in fact_check.json."))
        for src_id in clm.get("source_ids", []):
            if src_id not in defined_sources:
                findings.append(_finding("critical", cid, f"Undefined source_id {src_id}", "Add validated source entry to sources.md."))
            if src_id == "S08":
                findings.append(_finding("major", cid, "Claim cites unreachable source S08.", "Remove S08 from active claim support."))

    # 3. Stage 1 Visual Stills Integrity
    if stage >= 1:
        expected_stills = [
            "still_01_underground_chamber.png",
            "still_02_architectural_cutaway.png",
            "still_03_inhabitant_stone_door.png",
        ]
        for sname in expected_stills:
            spath = ep_path / "previews" / sname
            if not spath.exists():
                findings.append(_finding("critical", "stage_1_stills", f"Missing {sname}", "Render all 3 representative stills."))
                continue
            im = Image.open(spath).convert("RGB")
            if im.size != (1920, 1080):
                findings.append(_finding("major", "stage_1_stills", f"{sname} size={im.size}", "Render at 1920x1080."))
            arr = np.asarray(im, dtype=np.float32)
            mean_luma = float(arr.mean())
            std_luma = float(arr.std())
            if mean_luma < 8.0:
                findings.append(_finding("critical", "stage_1_stills", f"{sname} unintended black frame (mean={mean_luma:.1f})", "Fix scene lighting/camera."))
            elif std_luma < 10.0:
                findings.append(_finding("major", "stage_1_stills", f"{sname} low visual contrast (std={std_luma:.1f})", "Check geometry/shader visibility."))

        # Check voice auditions status
        aud_manifest = ep_path / "review" / "audition_manifest.json"
        if aud_manifest.exists():
            am = load_json(aud_manifest)
            if not am.get("api_key_configured", False):
                findings.append(
                    _finding(
                        "informational",
                        "stage_1_audio",
                        "ElevenLabs API key not yet configured in .env; dry-run budget & acoustic timing previews generated.",
                        "Provide ELEVENLABS_API_KEY in .env and run `scripts/generate_audio.py --mode audition` to synthesize live candidates A/B/C.",
                    )
                )
            else:
                for cand in ("A", "B", "C", "D", "E"):
                    wav_p = ep_path / "audio" / f"audition_{cand}.wav"
                    if not wav_p.exists():
                        findings.append(_finding("major", f"audition_{cand}", f"Missing {wav_p.name}", "Synthesize all 5 narrator audition candidates."))
                        continue
                    ld = measure_loudness(wav_p)
                    if abs(ld["input_i_lufs"] - (-16.0)) > 1.5 or ld["input_tp_dbtp"] > -0.9:
                        findings.append(_finding("major", f"audition_{cand}", f"Loudness {ld}", "Re-normalize audition WAV to -16 LUFS / < -1 dBTP."))

    # 4. Stage 5 Master Video & Subtitles Checks (when present)
    if stage >= 5:
        master_mp4 = ep_path / "exports" / "episode_master.mp4"
        if not master_mp4.exists():
            findings.append(_finding("critical", "exports", "Missing episode_master.mp4", "Run final video assembly."))
        else:
            probe = json.loads(
                subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(master_mp4)],
                    text=True,
                )
            )
            vstreams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
            if not vstreams or (vstreams[0].get("width"), vstreams[0].get("height")) != (1920, 1080):
                findings.append(_finding("critical", "exports", "Master video is not 1920x1080.", "Re-encode at 1920x1080 30fps yuv420p."))

    # 5. Asset Licenses & Secret Leak Scan
    lic_path = PROJECT_ROOT / "assets" / "licenses" / "asset_licenses.json"
    if not lic_path.exists():
        findings.append(_finding("critical", "licenses", "Missing asset_licenses.json", "Document all asset licenses."))
    else:
        lic = load_json(lic_path)
        for item in lic.get("assets", []):
            if not item.get("commercial_use", False):
                findings.append(_finding("critical", "licenses", f"Non-commercial asset {item.get('asset_id')}", "Replace with commercially licensed asset."))

    secret_pat = re.compile(r"\bsk_[A-Za-z0-9_\-]{20,}\b")
    for scan_dir in (ep_path, PROJECT_ROOT / "review_portal", PROJECT_ROOT / "docs"):
        if not scan_dir.exists():
            continue
        for p in scan_dir.rglob("*"):
            if p.is_file() and p.suffix in (".json", ".md", ".html", ".srt", ".txt", ".yaml"):
                txt = p.read_text(encoding="utf-8", errors="ignore")
                if secret_pat.search(txt):
                    findings.append(_finding("critical", "security", f"Potential API token pattern in {p.relative_to(PROJECT_ROOT)}", "Purge secret immediately."))

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("critical", "major", "minor", "informational")}
    report = {
        "episode_id": episode_id,
        "stage_evaluated": stage,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "publication_blocked": counts["critical"] > 0,
        "summary_counts": counts,
        "editorial_metrics": {
            "total_segments": ed_report["total_segments"],
            "total_words": ed_report["total_words"],
            "total_characters": ed_report["total_characters"],
            "estimated_duration_minutes_at_130wpm": ed_report["estimated_duration_minutes_at_130wpm"],
            "documented_humor_beats": ed_report["documented_humor_beats"],
        },
        "source_coverage": {
            "defined_sources_count": len(defined_sources),
            "claims_logged": len(claims),
        },
        "findings": findings,
    }
    save_json(ep_path / "review" / "qa_report.json", report)
    save_json(PROJECT_ROOT / "review_portal" / "qa-report.json", report)
    return report
