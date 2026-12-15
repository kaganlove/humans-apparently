"""Deterministic Episode Production, Content-Addressed Caching & Progressive QA Pipeline (Part 3 Standard).

Centralizes repeated cross-episode operations into deterministic software so future episodes avoid
redundant AI reasoning, full-episode audio resynthesis, or full-episode video rerenders:

- Compact machine-readable checkpoints (`production_state.json`).
- Script parsing, duplicate sentence & 5-gram audit, character counting, and cache-aware ElevenLabs credit estimation.
- Broadcast loudness mastering (-16.0 LUFS, < -1.0 dBTP) via EBU R128 + 192 kHz true-peak limiter.
- Exact sentence-timestamp shot boundary partitioning (`align_shots_to_sentence_windows`).
- Pre-render progressive QA manifest validation (`validate_timeline_manifest`).
- Content-addressed per-segment H.264 checkpointed rendering (`render_segments_checkpointed`) that invalidates
  only segments whose `scene_code_hash` or frame window changed.
"""
from __future__ import annotations

import hashlib
import json
import re
import resource
import shutil
import subprocess
import time
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from src.audio.cache import compute_cache_key, lookup_cached_audio
from src.audio.mastering import measure_loudness, normalize_to_broadcast_wav
from src.config_loader import PROJECT_ROOT, load_json, load_yaml, save_json
from src.paper_archive.cinematography import VALID_SHOT_SCALES, compute_shot_scale_distribution
from src.paper_archive.palette import hex_to_rgb, load_archive_font

FPS = 24
SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS  # 2000 samples @ 24 fps
OUT_W, OUT_H = 1920, 1080


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cpu_times_total() -> float:
    ru_s = resource.getrusage(resource.RUSAGE_SELF)
    ru_c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(ru_s.ru_utime + ru_s.ru_stime + ru_c.ru_utime + ru_c.ru_stime)


def peak_rss_mb() -> float:
    kb = max(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
    )
    return round(kb / 1024.0, 1)


def read_mono_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        return arr.reshape(-1, 2).mean(axis=1)
    return arr


def trim_outer_silence(mono: np.ndarray, thresh: float = 0.0032) -> Tuple[np.ndarray, float]:
    idx = np.where(np.abs(mono) > thresh)[0]
    if len(idx) == 0:
        return mono, 0.0
    pad_in = int(0.05 * SAMPLE_RATE)
    pad_out = int(0.07 * SAMPLE_RATE)
    i0 = max(0, int(idx[0]) - pad_in)
    i1 = min(len(mono), int(idx[-1]) + pad_out)
    return mono[i0:i1], i0 / float(SAMPLE_RATE)


def master_broadcast_and_tp_safe(src_wav: Path, dst_wav: Path, scratch: Path, tag: str) -> Dict[str, float]:
    """Deterministic EBU R128 -16.0 LUFS mastering with 4x oversampled true-peak ceiling < -1.0 dBTP."""
    scratch.mkdir(parents=True, exist_ok=True)
    normalize_to_broadcast_wav(
        src_wav, dst_wav, target_i=-16.0, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE
    )
    tmp_tp = scratch / f"_tp_{tag}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(dst_wav),
            "-af", "aresample=192000,alimiter=limit=0.82:level=false:attack=5:release=50,aresample=48000",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_tp),
        ],
        check=True,
    )
    shutil.move(str(tmp_tp), str(dst_wav))
    loud = measure_loudness(dst_wav)
    return {
        "integrated_lufs": round(loud["input_i_lufs"], 2),
        "true_peak_dbtp": round(loud["input_tp_dbtp"], 2),
        "lra": round(loud["input_lra"], 2),
    }


# ---------------------------------------------------------------------------
# 3.8 Production Checkpoints (`production_state.json`)
# ---------------------------------------------------------------------------
ALL_STAGES = [
    "stage_a_preflight",
    "stage_b_narration_and_timeline",
    "stage_c_visual_preflight_and_scenes",
    "stage_d_master_render_and_assembly",
    "stage_e_shorts_and_thumbnails",
    "stage_f_quality_assurance",
    "stage_g_efficiency_retrospective",
    "stage_h_review_portal",
]


def update_production_state(
    ep_dir: Path,
    episode_id: str,
    current_stage: str,
    completed_stage: Optional[str] = None,
    canonical_script_hash: Optional[str] = None,
    audio_cache_status: Optional[Dict[str, Any]] = None,
    asset_manifest_status: Optional[Dict[str, Any]] = None,
    scene_render_status: Optional[Dict[str, Any]] = None,
    qa_status: Optional[Dict[str, Any]] = None,
    blockers: Optional[List[str]] = None,
    next_action: str = "",
) -> Dict[str, Any]:
    """Persist compact resumable production checkpoint state on disk."""
    state_path = ep_dir / "production_state.json"
    if state_path.exists():
        state = load_json(state_path)
    else:
        state = {
            "current_episode": episode_id,
            "current_stage": current_stage,
            "completed_stages": [],
            "pending_stages": list(ALL_STAGES),
            "canonical_script_hash": "",
            "audio_cache_status": {"status": "pending"},
            "asset_manifest_status": {"status": "pending"},
            "scene_render_status": {"status": "pending"},
            "qa_status": {"status": "pending"},
            "current_blockers": [],
            "next_executable_action": "",
            "updated_at": "",
        }

    state["current_episode"] = episode_id
    state["current_stage"] = current_stage
    if completed_stage and completed_stage not in state["completed_stages"]:
        state["completed_stages"].append(completed_stage)
    state["pending_stages"] = [s for s in ALL_STAGES if s not in state["completed_stages"]]
    if canonical_script_hash is not None:
        state["canonical_script_hash"] = canonical_script_hash
    if audio_cache_status is not None:
        state["audio_cache_status"] = audio_cache_status
    if asset_manifest_status is not None:
        state["asset_manifest_status"] = asset_manifest_status
    if scene_render_status is not None:
        state["scene_render_status"] = scene_render_status
    if qa_status is not None:
        state["qa_status"] = qa_status
    if blockers is not None:
        state["current_blockers"] = blockers
    if next_action:
        state["next_executable_action"] = next_action
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_json(state_path, state)
    return state


# ---------------------------------------------------------------------------
# 3.4 & 3.5 Script Audit + Cache-Aware Credit Estimation + Sentence Framing
# ---------------------------------------------------------------------------
def audit_script_and_estimate_credits(
    segments_spec: List[Dict[str, Any]],
    shorts_spec: List[Dict[str, Any]],
    allowed_repeated_5grams: Optional[set] = None,
) -> Dict[str, Any]:
    """Deterministic preflight: character/word counts, duplicate sentence & 5-gram audit, and cache-hit check."""
    voice_cfg = load_yaml("config/voice.yaml")
    app = voice_cfg["approved_narrator"]
    voice_id = app["voice_id"]
    model_id = voice_cfg.get("elevenlabs", {}).get("model_id", app.get("model_id", "eleven_multilingual_v2"))
    output_fmt = voice_cfg.get("elevenlabs", {}).get("output_format", "mp3_44100_192")
    pron_cfg = voice_cfg.get("pronunciation_guide", {})
    settings = dict(app["settings"])

    allowed_5g = allowed_repeated_5grams or set()
    full_texts: List[str] = []
    seg_estimates: List[Dict[str, Any]] = []
    uncached_chars = 0
    cached_chars = 0

    for idx, seg in enumerate(segments_spec):
        sid = seg["segment_id"]
        prev_txt = segments_spec[idx - 1]["text"][-140:] if idx > 0 else None
        next_txt = segments_spec[idx + 1]["text"][:140] if idx + 1 < len(segments_spec) else None
        if sid == "seg_intro":
            synth_txt = seg["variable_identifier_text"]
            perm_chars = len(seg["permanent_intro_text"])
            cached_chars += perm_chars
            full_texts.append(seg["permanent_intro_text"] + " " + synth_txt)
            prev_txt = seg["permanent_intro_text"]
        elif sid == "seg_outro":
            cached_chars += len(seg["text"])
            full_texts.append(seg["text"])
            seg_estimates.append({
                "id": sid, "chars": len(seg["text"]), "words": len(seg["text"].split()),
                "cached": True, "estimated_new_credits": 0,
            })
            continue
        else:
            synth_txt = seg["text"]
            full_texts.append(synth_txt)

        settings_ctx = {**settings, "_prev_ctx": (prev_txt or "")[:80], "_next_ctx": (next_txt or "")[:80]}
        ck = compute_cache_key(synth_txt, voice_id, model_id, settings_ctx, pron_cfg, output_fmt)
        hit = lookup_cached_audio(ck) is not None
        c_len = len(synth_txt)
        if hit:
            cached_chars += c_len
        else:
            uncached_chars += c_len
        seg_estimates.append({
            "id": sid,
            "chars": c_len,
            "words": len(synth_txt.split()),
            "cache_key": ck[:16],
            "cached": hit,
            "estimated_new_credits": 0 if hit else c_len,
        })

    short_estimates: List[Dict[str, Any]] = []
    for sh in shorts_spec:
        txt = sh["text"]
        settings_ctx = {**settings, "_prev_ctx": "", "_next_ctx": ""}
        ck = compute_cache_key(txt, voice_id, model_id, settings_ctx, pron_cfg, output_fmt)
        hit = lookup_cached_audio(ck) is not None
        c_len = len(txt)
        if hit:
            cached_chars += c_len
        else:
            uncached_chars += c_len
        short_estimates.append({
            "id": sh["short_id"],
            "chars": c_len,
            "words": len(txt.split()),
            "cache_key": ck[:16],
            "cached": hit,
            "estimated_new_credits": 0 if hit else c_len,
        })

    joined_main = " ".join(full_texts)
    raw_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", joined_main) if s.strip()]
    seen_sents = set()
    dup_sents: List[str] = []
    for s in raw_sents:
        norm = re.sub(r"[^a-z0-9 ]+", "", s.lower()).strip()
        if len(norm) > 12:
            if norm in seen_sents:
                dup_sents.append(s)
            seen_sents.add(norm)

    words_norm = re.findall(r"[a-z0-9']+", joined_main.lower())
    grams: Dict[str, int] = {}
    for i in range(max(0, len(words_norm) - 4)):
        g = " ".join(words_norm[i : i + 5])
        if g not in allowed_5g:
            grams[g] = grams.get(g, 0) + 1
    repeated_5grams = {g: c for g, c in grams.items() if c > 1}

    main_words = sum(len(t.split()) for t in full_texts)
    shorts_words = sum(len(sh["text"].split()) for sh in shorts_spec)
    return {
        "canonical_script_sha256": sha256_text(joined_main + "||" + "||".join(sh["text"] for sh in shorts_spec)),
        "main_episode_words": main_words,
        "main_episode_characters": sum(len(t) for t in full_texts),
        "shorts_count": len(shorts_spec),
        "shorts_total_words": shorts_words,
        "shorts_total_characters": sum(len(sh["text"]) for sh in shorts_spec),
        "cached_characters": cached_chars,
        "uncached_billable_characters": uncached_chars,
        "estimated_elevenlabs_credits": uncached_chars,
        "duplicate_sentences": dup_sents,
        "repeated_5grams": repeated_5grams,
        "segments": seg_estimates,
        "shorts": short_estimates,
    }


def align_shots_to_sentence_windows(
    sid: str,
    beats: List[Tuple[Any, ...]],
    seg_start_frame: int,
    n_frames: int,
    seg_sents_abs: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Synchronize storyboard shot boundaries directly to character-aligned spoken sentence windows."""
    seg_start_sec = seg_start_frame / float(FPS)
    seg_end_frame = seg_start_frame + n_frames
    seg_end_sec = seg_end_frame / float(FPS)
    n_s = len(seg_sents_abs)

    if n_s == 0:
        out = []
        f_cur = seg_start_frame
        base = n_frames // len(beats)
        rem = n_frames % len(beats)
        for bi, (sh_id, sc, role, _s0, _s1, _sp, expl_w, desc) in enumerate(beats):
            cnt = base + (1 if bi < rem else 0)
            out.append({
                "shot_id": sh_id, "segment_id": sid, "shot_scale": sc, "role": role,
                "start_frame": f_cur, "end_frame": f_cur + cnt, "frame_count": cnt,
                "start_sec": round(f_cur / float(FPS), 4), "end_sec": round((f_cur + cnt) / float(FPS), 4),
                "duration_sec": round(cnt / float(FPS), 4), "explanatory_words": expl_w, "description": desc,
            })
            f_cur += cnt
        return out

    sent_win_starts = []
    sent_win_ends = []
    for i in range(n_s):
        w0 = seg_start_sec if i == 0 else 0.5 * (seg_sents_abs[i - 1]["abs_end_sec"] + seg_sents_abs[i]["abs_start_sec"])
        w1 = seg_end_sec if i == n_s - 1 else 0.5 * (seg_sents_abs[i]["abs_end_sec"] + seg_sents_abs[i + 1]["abs_start_sec"])
        sent_win_starts.append(w0)
        sent_win_ends.append(w1)

    raw_cuts: List[int] = [seg_start_frame]
    for bi in range(len(beats) - 1):
        _sh_id, _sc, _role, s0, s1, sp, _ew, _desc = beats[bi]
        i0 = min(n_s - 1, max(0, int(s0)))
        i1 = min(n_s - 1, max(i0, int(s1)))
        span_t0 = sent_win_starts[i0]
        span_t1 = sent_win_ends[i1]
        t_end = (span_t0 + (span_t1 - span_t0) * float(sp[1])) if sp is not None else span_t1
        f_cut = int(round(t_end * FPS))
        min_f = raw_cuts[-1] + 24
        max_f = seg_end_frame - 24 * (len(beats) - 1 - bi)
        f_cut = max(min_f, min(max_f, f_cut))
        raw_cuts.append(f_cut)
    raw_cuts.append(seg_end_frame)

    records: List[Dict[str, Any]] = []
    for bi, (sh_id, sc, role, _s0, _s1, _sp, expl_w, desc) in enumerate(beats):
        f0 = raw_cuts[bi]
        f1 = raw_cuts[bi + 1]
        cnt = max(1, f1 - f0)
        records.append({
            "shot_id": sh_id,
            "segment_id": sid,
            "shot_scale": sc,
            "role": role,
            "start_frame": f0,
            "end_frame": f1,
            "frame_count": cnt,
            "start_sec": round(f0 / float(FPS), 4),
            "end_sec": round(f1 / float(FPS), 4),
            "duration_sec": round(cnt / float(FPS), 4),
            "explanatory_words": expl_w,
            "description": desc,
        })
    return records


# ---------------------------------------------------------------------------
# 3.9 Pre-Render Progressive QA Validation
# ---------------------------------------------------------------------------
def validate_timeline_manifest(timeline: Dict[str, Any], max_explanatory_words: int = 40) -> Dict[str, Any]:
    """Inexpensive deterministic validation of timeline & shot manifest BEFORE expensive frame rendering."""
    errors: List[str] = []
    shots = timeline.get("shots", [])
    total_frames = int(timeline.get("total_frames", 0))
    if not shots or total_frames <= 0:
        errors.append("Empty shots list or non-positive total_frames.")
        return {"passed": False, "errors": errors}

    cursor = 0
    seen_ids = set()
    for sh in shots:
        sid = sh["shot_id"]
        if sid in seen_ids:
            errors.append(f"Duplicate shot_id: {sid}")
        seen_ids.add(sid)
        if sh["start_frame"] != cursor:
            errors.append(f"Frame discontinuity at {sid}: expected {cursor}, got {sh['start_frame']}")
        if sh["end_frame"] <= sh["start_frame"]:
            errors.append(f"Non-positive frame span in {sid}")
        if sh.get("shot_scale") not in VALID_SHOT_SCALES:
            errors.append(f"Invalid shot_scale in {sid}: {sh.get('shot_scale')}")
        cursor = sh["end_frame"]

    if cursor != total_frames:
        errors.append(f"Final shot end_frame ({cursor}) != total_frames ({total_frames})")

    expl_words = sum(int(s.get("explanatory_words", 0)) for s in shots)
    if expl_words > max_explanatory_words:
        errors.append(f"Explanatory word count ({expl_words}) exceeds threshold ({max_explanatory_words})")

    scale_dist = compute_shot_scale_distribution(shots)
    wide_pct = scale_dist["by_runtime_duration_pct"]["wide"]
    if wide_pct > 36.0:
        errors.append(f"Wide shot runtime ({wide_pct}%) too high; risk of distant characters.")

    char_pct = float(timeline.get("character_driven_storytelling_pct", 0.0))
    if char_pct < 65.0:
        errors.append(f"Character-driven storytelling ({char_pct}%) below 65% target.")

    return {
        "passed": len(errors) == 0,
        "shot_count": len(shots),
        "total_frames": total_frames,
        "explanatory_word_count": expl_words,
        "character_driven_pct": char_pct,
        "shot_scale_distribution": scale_dist,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# 3.4 & 3.5 Content-Addressed Checkpointed Segment Renderer & Assembler
# ---------------------------------------------------------------------------
def render_segments_checkpointed(
    ep_dir: Path,
    timeline: Dict[str, Any],
    render_frame_fn: Callable[[int], Image.Image],
    scene_code_paths: List[Path],
    storyboard_title: str,
    key_shot_ids: List[str],
    parchment_hex: str = "#E6D8BA",
    ink_hex: str = "#343431",
    accent_teal_hex: str = "#354E4C",
    accent_red_hex: str = "#A34E3B",
    force: bool = False,
    max_segments_per_run: Optional[int] = None,
) -> Dict[str, Any]:
    """Render 1080p24 segments sequentially (`-threads 1` VM-safe) with content-hash cache reuse."""
    code_concat = "".join(sha256_file(p) for p in scene_code_paths if p.exists())
    seg_dir = ep_dir / "renders" / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    shots = timeline["shots"]
    segments = timeline["segments"]
    shots_by_seg: Dict[str, List[Dict[str, Any]]] = {}
    for sh in shots:
        shots_by_seg.setdefault(sh["segment_id"], []).append(sh)

    t_wall0 = time.perf_counter()
    seg_telemetries: List[Dict[str, Any]] = []
    reused_segments = 0
    rendered_segments = 0
    deferred_segments = 0

    for seg_meta in segments:
        seg_id = seg_meta["segment_id"]
        seg_shots = shots_by_seg[seg_id]
        f_start = seg_shots[0]["start_frame"]
        f_end = seg_shots[-1]["end_frame"]
        n_frames = f_end - f_start

        seg_cache_key = sha256_text(
            json.dumps({"code": code_concat, "seg_id": seg_id, "shots": seg_shots}, sort_keys=True)
        )[:20]
        mp4_path = seg_dir / f"{seg_id}.mp4"
        tel_path = seg_dir / f"telemetry_{seg_id}.json"

        if mp4_path.exists() and tel_path.exists() and not force:
            cached = load_json(tel_path)
            if (
                cached.get("frame_count") == n_frames
                and cached.get("segment_cache_key") == seg_cache_key
                and mp4_path.stat().st_size > 10_000
            ):
                reused_segments += 1
                cached["reused_checkpoint"] = True
                seg_telemetries.append(cached)
                print(f"[{seg_id}] Cache HIT ({n_frames} frames, key={seg_cache_key[:8]})", flush=True)
                continue

        if max_segments_per_run is not None and rendered_segments >= max_segments_per_run:
            deferred_segments += 1
            continue

        tmp_mp4 = seg_dir / f"_partial_{seg_id}.mp4"
        tmp_mp4.unlink(missing_ok=True)
        t0 = time.perf_counter()
        cpu0 = cpu_times_total()

        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-threads", "1",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
                "-i", "-", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-g", "48", "-bf", "2",
                "-video_track_timescale", "24000",
                str(tmp_mp4),
            ],
            stdin=subprocess.PIPE,
        )
        assert proc.stdin is not None
        for f_idx in range(f_start, f_end):
            proc.stdin.write(render_frame_fn(f_idx).tobytes())
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed encoding {seg_id} (rc={rc})")

        shutil.move(str(tmp_mp4), str(mp4_path))
        wall_sec = round(time.perf_counter() - t0, 3)
        cpu_sec = round(cpu_times_total() - cpu0, 3)
        rendered_segments += 1
        tel = {
            "segment_id": seg_id,
            "segment_cache_key": seg_cache_key,
            "reused_checkpoint": False,
            "chapter_title": seg_meta["chapter_title"],
            "shot_ids": [s["shot_id"] for s in seg_shots],
            "start_frame": f_start,
            "end_frame": f_end,
            "frame_count": n_frames,
            "duration_sec": round(n_frames / float(FPS), 4),
            "wall_sec": wall_sec,
            "sec_per_frame": round(wall_sec / max(1, n_frames), 4),
            "effective_fps": round(n_frames / max(0.01, wall_sec), 2),
            "cpu_core_sec": cpu_sec,
            "cpu_utilization_pct": round(min(100.0, (cpu_sec / max(0.01, wall_sec)) * 100.0), 1),
            "peak_rss_mb": peak_rss_mb(),
            "file_size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
        }
        save_json(tel_path, tel)
        seg_telemetries.append(tel)
        print(
            f"[{seg_id}] Rendered {n_frames}f ({tel['duration_sec']:.2f}s) in {wall_sec:.1f}s ({tel['effective_fps']:.1f} fps)",
            flush=True,
        )

    batch_wall_sec = round(time.perf_counter() - t_wall0, 3)
    if deferred_segments > 0:
        return {
            "status": "PARTIAL_BATCH_CHECKPOINTED",
            "reused_segment_checkpoints": reused_segments,
            "newly_rendered_segments": rendered_segments,
            "deferred_segments": deferred_segments,
            "batch_wall_sec": batch_wall_sec,
        }

    total_seg_render_wall_sec = round(sum(float(t["wall_sec"]) for t in seg_telemetries), 3)

    # Lossless concat + mux mastered episode mix WAV
    t_enc0 = time.perf_counter()
    concat_txt = seg_dir / "concat_segments.txt"
    concat_txt.write_text(
        "".join(f"file '{(seg_dir / (s['segment_id'] + '.mp4')).resolve()}'\n" for s in segments),
        encoding="utf-8",
    )
    mix_wav = ep_dir / "audio" / "episode_mix_master_48k.wav"
    master_mp4 = ep_dir / "episode_master.mp4"
    review_mp4 = ep_dir / "episode_review.mp4"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(mix_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(master_mp4),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-threads", "1",
            "-i", str(master_mp4),
            "-vf", "scale=1280:720:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            str(review_mp4),
        ],
        check=True,
    )

    sheets = build_storyboard_and_contact_sheet(
        ep_dir=ep_dir,
        master_mp4=master_mp4,
        shots=shots,
        render_frame_fn=render_frame_fn,
        title_banner=storyboard_title,
        key_shot_ids=key_shot_ids,
        parchment_hex=parchment_hex,
        ink_hex=ink_hex,
        accent_teal_hex=accent_teal_hex,
        accent_red_hex=accent_red_hex,
    )
    enc_wall_sec = round(time.perf_counter() - t_enc0, 3)

    summary = {
        "status": "COMPLETED",
        "episode_id": timeline["episode_id"],
        "total_frames": timeline["total_frames"],
        "duration_sec": timeline["total_duration_sec"],
        "reused_segment_checkpoints": reused_segments,
        "newly_rendered_segments": rendered_segments,
        "render_wall_sec": total_seg_render_wall_sec,
        "last_batch_wall_sec": batch_wall_sec,
        "encode_mux_and_sheets_sec": enc_wall_sec,
        "master_mp4_size_mb": round(master_mp4.stat().st_size / (1024 * 1024), 2),
        "review_mp4_size_mb": round(review_mp4.stat().st_size / (1024 * 1024), 2),
        "peak_rss_mb": max([t["peak_rss_mb"] for t in seg_telemetries] + [peak_rss_mb()]),
        "segments": seg_telemetries,
        **sheets,
    }
    save_json(ep_dir / "renders" / "render_telemetry.json", summary)
    return summary


def build_storyboard_and_contact_sheet(
    ep_dir: Path,
    master_mp4: Path,
    shots: List[Dict[str, Any]],
    render_frame_fn: Callable[[int], Image.Image],
    title_banner: str,
    key_shot_ids: List[str],
    parchment_hex: str = "#E6D8BA",
    ink_hex: str = "#343431",
    accent_teal_hex: str = "#354E4C",
    accent_red_hex: str = "#A34E3B",
) -> Dict[str, str]:
    """Generate 24-panel illustrated storyboard.jpg and 30-frame contact_sheet.jpg."""
    ink = hex_to_rgb(ink_hex)
    teal = hex_to_rgb(accent_teal_hex)
    crimson = hex_to_rgb(accent_red_hex)
    dist = compute_shot_scale_distribution(shots)["by_runtime_duration_pct"]

    smap = {s["shot_id"]: s for s in shots}
    selected = [smap[k] for k in key_shot_ids if k in smap]
    if len(selected) < 24:
        step = max(1, len(shots) // 24)
        for s in shots[::step]:
            if s not in selected and len(selected) < 24:
                selected.append(s)

    cols, rows = 4, 6
    tw, th = 440, 248
    pad_x, pad_y = 28, 64
    hdr_h = 114
    sb_w = cols * tw + (cols + 1) * pad_x
    sb_h = hdr_h + rows * (th + pad_y) + 36

    sb = Image.new("RGB", (sb_w, sb_h), hex_to_rgb(parchment_hex))
    ds = ImageDraw.Draw(sb)
    ds.rectangle([16, 16, sb_w - 16, sb_h - 16], outline=ink, width=4)
    ds.text((36, 30), title_banner, fill=ink, font=load_archive_font("sans_bold", 25))
    ds.text(
        (36, 70),
        f"{len(shots)} Sentence-Synced Beats  ·  {dist['wide']}% Wide / {dist['medium']}% Medium / {dist['closeup']}% Close-Up  ·  Paper Archive V2 Standard",
        fill=teal,
        font=load_archive_font("mono_medium", 17),
    )

    f_lbl = load_archive_font("mono_medium", 15)
    f_cap = load_archive_font("sans_medium", 15)
    for idx, sh in enumerate(selected[:24]):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (tw + pad_x)
        y0 = hdr_h + r * (th + pad_y)
        mid_f = min(sh["end_frame"] - 1, sh["start_frame"] + int(sh["frame_count"] * 0.52))
        im = render_frame_fn(mid_f).resize((tw, th), Image.Resampling.LANCZOS)
        sb.paste(im, (x0, y0))
        ds.rectangle([x0, y0, x0 + tw, y0 + th], outline=ink, width=2)
        mm_s, ss_s = divmod(int(sh["start_sec"]), 60)
        mm_e, ss_e = divmod(int(sh["end_sec"]), 60)
        ds.text(
            (x0, y0 + th + 6),
            f"{sh['shot_id']} ({sh.get('shot_scale', 'medium').upper()}) [{mm_s:02d}:{ss_s:02d}-{mm_e:02d}:{ss_e:02d}]",
            fill=crimson,
            font=f_lbl,
        )
        ds.text((x0, y0 + th + 27), sh["description"][:48], fill=ink, font=f_cap)

    sb_path = ep_dir / "storyboard.jpg"
    sb.save(sb_path, "JPEG", quality=92)

    cs_path = ep_dir / "contact_sheet.jpg"
    dur = float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(master_mp4)],
            text=True,
        ).strip()
    )
    step_sec = max(1.0, dur / 30.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_mp4),
            "-vf", f"fps=1/{step_sec:.4f},scale=360:202,tile=5x6:padding=8:margin=16:color=0xE6D8BA",
            "-frames:v", "1", "-q:v", "3",
            str(cs_path),
        ],
        check=True,
    )
    return {
        "storyboard": str(sb_path.relative_to(PROJECT_ROOT)),
        "contact_sheet": str(cs_path.relative_to(PROJECT_ROOT)),
    }
