#!/usr/bin/env python3
"""Render & assemble the complete 10-segment (35-shot, 281s) low-resolution 3D documentary animatic for EP001 Derinkuyu."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.mastering import generate_subterranean_room_tone  # noqa: E402
from src.config_loader import PROJECT_ROOT, episode_dir, load_json, load_yaml, save_json  # noqa: E402
from src.editing.assembler import _load_font, build_contact_sheet  # noqa: E402
from src.editing.subtitles import format_srt_timestamp, wrap_caption_lines  # noqa: E402
from src.rendering.runner import run_blender_script  # noqa: E402

NATIVE_FRAMES_PER_SHOT = 4
ANIMATIC_W, ANIMATIC_H = 960, 540
ANIMATIC_FPS = 24


def build_provisional_timeline_and_srt(ep_path: Path) -> Dict[str, Any]:
    """Map all 10 narration segments and 35 shots onto an exact 281.0s provisional timeline + SRT captions."""
    shot_list = load_json(ep_path / "shot_list.json")
    seg_data = load_json(ep_path / "narration_segments.json")
    segments_by_id = {s["segment_id"]: s for s in seg_data["segments"]}

    shots_timeline: List[Dict[str, Any]] = []
    t_cursor = 0.0
    shots_by_seg: Dict[str, List[Dict[str, Any]]] = {}

    for sh in shot_list["shots"]:
        dur = float(sh["duration_sec"])
        entry = {
            **sh,
            "start_sec": round(t_cursor, 2),
            "end_sec": round(t_cursor + dur, 2),
            "chapter_title": segments_by_id[sh["segment_id"]]["chapter_title"],
        }
        shots_timeline.append(entry)
        shots_by_seg.setdefault(sh["segment_id"], []).append(entry)
        t_cursor += dur

    total_duration_sec = round(t_cursor, 2)

    # Distribute paragraphs of each segment proportionally by word count across that segment's window
    srt_cues: List[Tuple[float, float, str, str]] = []
    seg_summaries: List[Dict[str, Any]] = []

    for seg in seg_data["segments"]:
        sid = seg["segment_id"]
        seg_shots = shots_by_seg.get(sid, [])
        if not seg_shots:
            continue
        seg_t0 = seg_shots[0]["start_sec"]
        seg_t1 = seg_shots[-1]["end_sec"]
        seg_dur = max(1.0, seg_t1 - seg_t0 - 0.45)

        paragraphs = [p.strip() for p in seg["text"].split("\n\n") if p.strip()]
        word_weights = [max(3, len(p.split())) + 2.2 for p in paragraphs]
        total_w = sum(word_weights) or 1.0

        p_cursor = seg_t0 + 0.15
        for p_txt, w in zip(paragraphs, word_weights):
            p_dur = seg_dur * (w / total_w)
            sub_chunks = wrap_caption_lines(p_txt, max_chars_per_line=46, max_lines=2)
            c_weights = [max(2, len(c)) for c in sub_chunks]
            c_tot = sum(c_weights) or 1
            c_cur = p_cursor
            for chunk, cw in zip(sub_chunks, c_weights):
                c_dur = p_dur * (cw / c_tot)
                srt_cues.append((round(c_cur, 3), round(c_cur + max(0.8, c_dur - 0.12), 3), chunk, sid))
                c_cur += c_dur
            p_cursor += p_dur

        seg_summaries.append(
            {
                "segment_id": sid,
                "sequence_id": seg["sequence_id"],
                "chapter_title": seg["chapter_title"],
                "start_sec": seg_t0,
                "end_sec": seg_t1,
                "duration_sec": round(seg_t1 - seg_t0, 2),
                "word_count": len(seg["text"].split()),
                "shot_ids": [s["shot_id"] for s in seg_shots],
                "humor_beats": seg.get("humor_beats", []),
            }
        )

    # Write standard SRT file
    srt_lines: List[str] = []
    for idx, (t0, t1, txt, _) in enumerate(srt_cues, start=1):
        srt_lines.append(f"{idx}\n{format_srt_timestamp(t0)} --> {format_srt_timestamp(t1)}\n{txt}\n")
    srt_path = ep_path / "exports" / "provisional_subtitles.srt"
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    timeline_doc = {
        "episode_id": shot_list["episode_id"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "timing_status": "provisional_128wpm_awaiting_final_voice_approval",
        "total_duration_sec": total_duration_sec,
        "total_segments": len(seg_summaries),
        "total_shots": len(shots_timeline),
        "segments": seg_summaries,
        "shots": shots_timeline,
        "cues": [
            {"index": i + 1, "start_sec": t0, "end_sec": t1, "segment_id": sid, "text": txt}
            for i, (t0, t1, txt, sid) in enumerate(srt_cues)
        ],
    }
    save_json(ep_path / "review" / "animatic_timeline.json", timeline_doc)
    save_json(ep_path / "storyboard.json", {
        "episode_id": shot_list["episode_id"],
        "version": "stage_2_v4_full_animatic",
        "total_duration_sec": total_duration_sec,
        "shot_count": len(shots_timeline),
        "segments": seg_summaries,
        "shots": shots_timeline,
    })
    return timeline_doc


def render_batch_shots(episode_id: str, shot_ids: List[str], force: bool = False) -> Dict[str, Any]:
    """Render native 3D Cycles+OIDN frames for a batch of shots inside a single Blender invocation."""
    ep_path = episode_dir(episode_id)
    root_dir = ep_path / "previews" / "animatic_v4_shots"
    root_dir.mkdir(parents=True, exist_ok=True)

    todo: List[str] = []
    for sid in shot_ids:
        sdir = root_dir / sid
        existing = list(sdir.glob("frame_*.png")) if sdir.exists() else []
        if len(existing) < NATIVE_FRAMES_PER_SHOT or force:
            todo.append(sid)

    if not todo:
        return {"rendered_shots": [], "cached_shots": shot_ids, "elapsed_sec": 0.0}

    expr = f"""
import bpy, bmesh, json, sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT_ROOT)!r})
from src.environments.animatic_scenes import build_animatic_shot_scene
from src.environments.derinkuyu import configure_render_engine

root_dir = Path({str(root_dir)!r})
todo = {todo!r}
n_f = {NATIVE_FRAMES_PER_SHOT}
force = {force!r}

cfg = {{
    "engine": "CYCLES",
    "resolution_x": 384,
    "resolution_y": 216,
    "fps": 10,
    "samples": 24,
    "cpu_samples": 2,
    "use_denoising": True,
    "denoiser": "OPENIMAGEDENOISE",
    "adaptive_threshold": 0.085,
}}

per_shot = {{}}
for sid in todo:
    t0 = time.monotonic()
    sdir = root_dir / sid
    sdir.mkdir(parents=True, exist_ok=True)
    build_animatic_shot_scene(bpy, bmesh, sid, f0=1, f1=n_f)
    configure_render_engine(bpy, cfg)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = n_f
    for f in range(1, n_f + 1):
        fp = sdir / f"frame_{{f:04d}}.png"
        if fp.exists() and not force:
            continue
        sc.frame_set(f)
        sc.render.filepath = str(fp)
        bpy.ops.render.render(write_still=True)
    per_shot[sid] = round(time.monotonic() - t0, 2)
print("ANIMATIC_BATCH_JSON:" + json.dumps(per_shot))
"""
    t0 = time.monotonic()
    res = run_blender_script(expr, is_file=False)
    elapsed = round(time.monotonic() - t0, 2)
    per_shot_times = {}
    for ln in res["stdout_tail"].splitlines():
        if ln.startswith("ANIMATIC_BATCH_JSON:"):
            per_shot_times = json.loads(ln.split("ANIMATIC_BATCH_JSON:", 1)[1])
    return {
        "rendered_shots": todo,
        "per_shot_sec": per_shot_times,
        "elapsed_sec": elapsed,
    }


def _draw_shot_hud_frame(
    base_img: Image.Image,
    shot_meta: Dict[str, Any],
    t_abs: float,
    total_dur: float,
    active_caption: str | None,
    fonts: Dict[str, str],
) -> Image.Image:
    """Composite crisp archival documentary HUD, animated data callouts & provisional narration captions."""
    im = base_img.resize((ANIMATIC_W, ANIMATIC_H), Image.Resampling.LANCZOS).convert("RGBA")
    overlay = Image.new("RGBA", (ANIMATIC_W, ANIMATIC_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_mono_sm = _load_font(fonts["mono_medium"], 13)
    f_mono_md = _load_font(fonts["mono_medium"], 15)
    f_sans_bd = _load_font(fonts.get("sans_bold", fonts["mono_medium"]), 18)
    f_capt = _load_font(fonts.get("sans_regular", fonts["mono_medium"]), 19)

    sid = shot_meta["shot_id"]
    seg_num = shot_meta["segment_id"].replace("seg_", "")
    tc_mm = int(t_abs // 60)
    tc_ss = t_abs % 60.0

    # Top archival telemetry bar (subtle translucent charcoal)
    draw.rectangle([(0, 0), (ANIMATIC_W, 34)], fill=(20, 24, 28, 188))
    hdr_left = f"ANIMATIC V4 // SEG {seg_num}: {shot_meta['chapter_title'].upper()} // SHOT {sid}"
    hdr_right = f"{tc_mm:02d}:{tc_ss:04.1f} / {int(total_dur // 60):02d}:{total_dur % 60:04.1f}"
    draw.text((16, 9), hdr_left, font=f_mono_sm, fill=(101, 159, 156, 255))
    rw = draw.textbbox((0, 0), hdr_right, font=f_mono_sm)[2]
    draw.text((ANIMATIC_W - rw - 16, 9), hdr_right, font=f_mono_sm, fill=(182, 161, 138, 240))

    # Shot-specific animated documentary infographics (for disputed capacity, 25-story scale, wells & 1963 note!)
    shot_u = min(1.0, max(0.0, (t_abs - shot_meta["start_sec"]) / max(0.1, shot_meta["duration_sec"])))

    if sid == "1D":
        # Progressive 25-story depth scale bar
        bx, by0, by1 = 38, 66, 412
        cur_y = int(by0 + (by1 - by0) * min(1.0, shot_u * 1.25))
        draw.rectangle([(24, 54), (336, 148)], fill=(20, 24, 28, 210), outline=(101, 159, 156, 210), width=1)
        draw.text((36, 64), "25-STORY BUILDING COMPARISON", font=f_mono_md, fill=(216, 160, 92, 255))
        draw.text((36, 88), "Occupied Chambers: ~40–50 m", font=f_mono_sm, fill=(235, 228, 216, 255))
        draw.text((36, 108), "Official Max Well Depth: ~85 m", font=f_mono_sm, fill=(101, 159, 156, 255))
        draw.text((36, 127), "Floor B21 View: Solid Volcanic Rock", font=f_mono_sm, fill=(182, 161, 138, 255))
        draw.line([(bx, by0), (bx, cur_y)], fill=(101, 159, 156, 230), width=3)

    elif sid == "2D":
        # Animated archival uncertainty dossier card
        draw.rectangle([(180, 130), (780, 326)], fill=(22, 26, 30, 226), outline=(101, 159, 156, 220), width=2)
        draw.text((208, 150), "ARCHIVAL CLASSIFICATION // ORIGIN UNCERTAINTY", font=f_mono_md, fill=(101, 159, 156, 255))
        draw.text((208, 184), "• Earliest Excavation: DISPUTED (Phrygian / Anatolian hypotheses)", font=f_mono_sm, fill=(235, 228, 216, 255))
        draw.text((208, 212), "• Major Expansion: VERIFIED Christian & Byzantine refuge eras", font=f_mono_sm, fill=(235, 228, 216, 255))
        draw.text((208, 248), "• Original Construction Permits / Records:", font=f_mono_sm, fill=(182, 161, 138, 255))
        if shot_u > 0.22:
            draw.rectangle([(208, 274), (545, 304)], fill=(58, 42, 34, 235), outline=(216, 160, 92, 230), width=1)
            draw.text((220, 281), "[ STATUS: NEGLECTED BY HUMANS ]", font=f_mono_sm, fill=(216, 160, 92, 255))

    elif sid == "4D":
        draw.rectangle([(28, 56), (438, 126)], fill=(20, 24, 28, 212), outline=(101, 159, 156, 200), width=1)
        draw.text((40, 66), "LEFT: Surface-Open Shaft (~55 m — Vulnerable)", font=f_mono_sm, fill=(216, 160, 92, 255))
        draw.text((40, 92), "RIGHT: Surface-Isolated Well (Protected Supply)", font=f_mono_sm, fill=(101, 159, 156, 255))

    elif sid == "7B":
        # Animated 20,000 vs ~2,000 capacity bar chart ("substantial rounding error")
        draw.rectangle([(140, 120), (820, 322)], fill=(20, 24, 28, 228), outline=(101, 159, 156, 220), width=2)
        draw.text((168, 140), "CAPACITY ESTIMATES // DISPUTED HISTORICAL RECORD", font=f_mono_md, fill=(101, 159, 156, 255))
        w_pop = int(460 * min(1.0, shot_u * 1.8))
        w_tan = int(46 * min(1.0, max(0.0, (shot_u - 0.25) * 1.8)))
        draw.text((168, 178), "Popular Claim: 20,000 (No documented calculation)", font=f_mono_sm, fill=(216, 160, 92, 255))
        draw.rectangle([(168, 200), (168 + max(4, w_pop), 222)], fill=(216, 160, 92, 215))
        draw.text((168, 242), "Room-Count Estimate (D. Tanasi): ~2,000 (Uncertain)", font=f_mono_sm, fill=(101, 159, 156, 255))
        draw.rectangle([(168, 264), (168 + max(4, w_tan), 286)], fill=(101, 159, 156, 235))

    elif sid == "10D":
        draw.rectangle([(210, 165), (750, 335)], fill=(20, 24, 28, 238), outline=(101, 159, 156, 235), width=2)
        draw.text((355, 195), "ARCHIVE ENTRY 001", font=f_mono_md, fill=(101, 159, 156, 255))
        draw.text((405, 232), "DERINKUYU", font=f_sans_bd, fill=(240, 233, 222, 255))
        draw.text((332, 276), "RECORD STATUS: COMPLETE", font=f_mono_md, fill=(216, 160, 92, 255))

    # Optional shot-level archival classification badge (top-left below header)
    ov_txt = shot_meta.get("overlay")
    if ov_txt and sid not in ("1D", "2D", "4D", "7B", "10D"):
        tw = draw.textbbox((0, 0), ov_txt, font=f_mono_sm)[2]
        draw.rectangle([(16, 44), (tw + 38, 72)], fill=(20, 24, 28, 212), outline=(101, 159, 156, 195), width=1)
        draw.text((27, 50), ov_txt, font=f_mono_sm, fill=(232, 224, 212, 255))

    # Provisional spoken-script subtitle box at bottom so pacing & dry humor beats are 100% reviewable!
    if active_caption:
        lines = active_caption.splitlines()
        line_w = max(draw.textbbox((0, 0), ln, font=f_capt)[2] for ln in lines)
        box_h = 18 + 25 * len(lines)
        bx0 = (ANIMATIC_W - line_w) // 2 - 18
        bx1 = (ANIMATIC_W + line_w) // 2 + 18
        by1 = ANIMATIC_H - 14
        by0 = by1 - box_h
        draw.rectangle([(bx0, by0), (bx1, by1)], fill=(18, 21, 25, 216), outline=(81, 70, 60, 180), width=1)
        for li, ln in enumerate(lines):
            lw = draw.textbbox((0, 0), ln, font=f_capt)[2]
            draw.text(((ANIMATIC_W - lw) // 2, by0 + 8 + li * 24), ln, font=f_capt, fill=(244, 239, 230, 255))

    return Image.alpha_composite(im, overlay).convert("RGB")


def assemble_full_animatic(episode_id: str) -> Dict[str, Any]:
    """Assemble all 35 rendered 3D shot sequences into the 281.0s synchronized MP4 animatic + 35-shot storyboard."""
    ep_path = episode_dir(episode_id)
    timeline = build_provisional_timeline_and_srt(ep_path)
    shots_root = ep_path / "previews" / "animatic_v4_shots"
    clips_dir = ep_path / "previews" / "animatic_v4_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    fonts = load_yaml("config/channel.yaml")["typography"]["font_paths"]
    cues = timeline["cues"]
    total_dur = timeline["total_duration_sec"]
    storyboard_items: List[Tuple[Path, str]] = []

    t_assemble0 = time.monotonic()
    clip_paths: List[Path] = []

    for sh in timeline["shots"]:
        sid = sh["shot_id"]
        sdir = shots_root / sid
        raw_frames = sorted(sdir.glob("frame_*.png"))
        if not raw_frames:
            raise FileNotFoundError(f"Missing rendered 3D frames for shot {sid} in {sdir}")

        loaded_imgs = [Image.open(p).convert("RGB") for p in raw_frames]
        # Save representative mid-shot keyframe for the 35-shot storyboard sheet
        mid_rep_path = sdir / "storyboard_rep.jpg"
        mid_hud = _draw_shot_hud_frame(
            loaded_imgs[len(loaded_imgs) // 2],
            sh,
            0.5 * (sh["start_sec"] + sh["end_sec"]),
            total_dur,
            None,
            fonts,
        )
        mid_hud.save(mid_rep_path, "JPEG", quality=90)
        storyboard_items.append((mid_rep_path, f"{sid} ({sh['start_sec']:.0f}-{sh['end_sec']:.0f}s): {sh['description'][:54]}"))

        clip_mp4 = clips_dir / f"clip_{sid}.mp4"
        n_out = max(1, int(round(sh["duration_sec"] * ANIMATIC_FPS)))

        # Stream raw RGB24 frames directly to FFmpeg stdin (fast, zero disk bloat!)
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{ANIMATIC_W}x{ANIMATIC_H}",
                "-r", str(ANIMATIC_FPS),
                "-i", "-",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-pix_fmt", "yuv420p",
                str(clip_mp4),
            ],
            stdin=subprocess.PIPE,
        )
        assert proc.stdin is not None
        n_src = len(loaded_imgs)
        for fi in range(n_out):
            t_abs = sh["start_sec"] + (fi / ANIMATIC_FPS)
            # Smooth temporal blend between adjacent native 3D frames!
            pos = (fi / max(1, n_out - 1)) * (n_src - 1)
            i0 = min(n_src - 1, int(math.floor(pos)))
            i1 = min(n_src - 1, i0 + 1)
            alpha = pos - i0
            blended = Image.blend(loaded_imgs[i0], loaded_imgs[i1], alpha) if (i1 != i0 and alpha > 0.01) else loaded_imgs[i0]

            cap_txt = None
            for c in cues:
                if c["start_sec"] <= t_abs <= c["end_sec"]:
                    cap_txt = c["text"]
                    break

            out_im = _draw_shot_hud_frame(blended, sh, t_abs, total_dur, cap_txt, fonts)
            proc.stdin.write(out_im.tobytes())

        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg clip encoding failed for shot {sid}")
        clip_paths.append(clip_mp4)

    # Concatenate all 35 clips + mix subtle subterranean room tone (-26 LUFS) for quiet bedtime/review playback
    concat_txt = clips_dir / "concat_list.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in clip_paths) + "\n", encoding="utf-8")

    amb_wav = clips_dir / "animatic_room_tone.wav"
    generate_subterranean_room_tone(amb_wav, duration_sec=total_dur)

    out_mp4 = ep_path / "previews" / "animatic_ep001_v4.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(amb_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-af", "volume=0.35",
            "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
            "-shortest",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    amb_wav.unlink(missing_ok=True)

    full_sb = ep_path / "exports" / "storyboard_full_35shots.jpg"
    build_contact_sheet(storyboard_items, full_sb, cols=5)
    shutil.copy2(full_sb, PROJECT_ROOT / "review_portal" / "storyboard_full_35shots.jpg")

    elapsed_asm = round(time.monotonic() - t_assemble0, 2)
    manifest = {
        "episode_id": episode_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "visual_revision": "stage_2_v4_full_animatic",
        "file": str(out_mp4.relative_to(PROJECT_ROOT)),
        "storyboard_sheet": str(full_sb.relative_to(PROJECT_ROOT)),
        "provisional_srt": "episodes/ep001_derinkuyu/exports/provisional_subtitles.srt",
        "duration_sec": total_dur,
        "shot_count": len(timeline["shots"]),
        "segment_count": timeline["total_segments"],
        "native_3d_frames_per_shot": NATIVE_FRAMES_PER_SHOT,
        "total_native_3d_frames": len(timeline["shots"]) * NATIVE_FRAMES_PER_SHOT,
        "output_resolution": f"{ANIMATIC_W}x{ANIMATIC_H} @ {ANIMATIC_FPS} fps (upscaled from 384x216 Cycles + OIDN)",
        "narration_sync_status": "Provisional 128 WPM timing + burned-in reference captions (awaiting final narrator approval A–E before paid TTS synthesis)",
        "assembly_elapsed_sec": elapsed_asm,
    }
    save_json(ep_path / "review" / "animatic_manifest.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Render & assemble full 35-shot EP001 low-resolution documentary animatic.")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--batch", type=int, choices=[1, 2, 3, 4], default=None, help="Render 1 of 4 shot batches.")
    parser.add_argument("--only-assemble", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    all_shots = [s["shot_id"] for s in load_json(ep_path / "shot_list.json")["shots"]]
    batches = {
        1: all_shots[0:9],
        2: all_shots[9:18],
        3: all_shots[18:27],
        4: all_shots[27:],
    }

    if args.only_assemble:
        out = assemble_full_animatic(args.episode)
        print(json.dumps(out, indent=2))
        return 0

    if args.batch is not None:
        out = render_batch_shots(args.episode, batches[args.batch], force=args.force)
        print(json.dumps(out, indent=2))
        return 0

    for b in (1, 2, 3, 4):
        render_batch_shots(args.episode, batches[b], force=args.force)
    out = assemble_full_animatic(args.episode)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
