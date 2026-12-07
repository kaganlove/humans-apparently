#!/usr/bin/env python3
"""V7.3 — Incremental Episode 001 Renderer, Standalone Intro/Outro Exporter & Lossless Master Assembler.

Reuses all 6 unaffected V7.2 segment MP4s (`seg_02, seg_03, seg_04, seg_05, seg_08, seg_09` = 4,375 frames)
byte-for-byte, renders only the 7 affected/branding segments, and exports:
- `exports/ep001_derinkuyu_master_v7_3_1080p24.mp4`
- `exports/ep001_derinkuyu_review_v7_3.mp4`
- `exports/preview_v7_3_channel_intro.mp4` (standalone animated channel intro preview)
- `exports/preview_v7_3_channel_outro.mp4` (standalone animated channel outro & end-screen preview)
- `exports/storyboard_v7_3_full.jpg` & `exports/contact_sheet_v7_3.jpg`
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import resource
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT, episode_dir, load_json, save_json  # noqa: E402
from src.paper_archive.ep001_v73_scenes import load_ep001_v73_timeline, render_ep001_v73_frame  # noqa: E402
from src.paper_archive.palette import PALETTE, hex_to_rgb, load_archive_font  # noqa: E402

FPS = 24
OUT_W, OUT_H = 1920, 1080


def _worker_render_rgb_bytes(frame_idx: int) -> bytes:
    return render_ep001_v73_frame(frame_idx).tobytes()


def _cpu_times_total() -> float:
    self_r = resource.getrusage(resource.RUSAGE_SELF)
    ch_r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(self_r.ru_utime + self_r.ru_stime + ch_r.ru_utime + ch_r.ru_stime)


def _peak_rss_mb() -> float:
    self_r = resource.getrusage(resource.RUSAGE_SELF)
    ch_r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(max(self_r.ru_maxrss, ch_r.ru_maxrss) / 1024.0, 1)


def render_or_reuse_segment_mp4(
    seg_meta: Dict[str, Any],
    shots_for_seg: List[Dict[str, Any]],
    v73_seg_dir: Path,
    v72_seg_dir: Path,
    workers: int = 2,
    force: bool = False,
) -> Dict[str, Any]:
    seg_id = seg_meta["segment_id"]
    mp4_path = v73_seg_dir / f"{seg_id}.mp4"
    tel_path = v73_seg_dir / f"telemetry_{seg_id}.json"
    v73_seg_dir.mkdir(parents=True, exist_ok=True)

    f_start = shots_for_seg[0]["start_frame"]
    f_end = shots_for_seg[-1]["end_frame"]
    n_frames = f_end - f_start

    # 1. Reuse unaffected V7.2 segment MP4 directly!
    if seg_meta.get("reused_v72_video_segment") and not force:
        v72_mp4 = v72_seg_dir / f"{seg_id}.mp4"
        v72_tel_p = v72_seg_dir / f"telemetry_{seg_id}.json"
        if v72_mp4.exists() and v72_tel_p.exists():
            v72_tel = load_json(v72_tel_p)
            if v72_tel.get("frame_count") == n_frames:
                shutil.copy2(v72_mp4, mp4_path)
                tel = {
                    "segment_id": seg_id,
                    "chapter_title": seg_meta["chapter_title"],
                    "shot_ids": [s["shot_id"] for s in shots_for_seg],
                    "start_frame": f_start,
                    "end_frame": f_end,
                    "frame_count": n_frames,
                    "duration_sec": round(n_frames / float(FPS), 4),
                    "reused_from_v7_2": True,
                    "wall_sec": 0.0,
                    "sec_per_frame": 0.0,
                    "effective_fps": 0.0,
                    "cpu_core_sec": 0.0,
                    "cpu_utilization_pct": 0.0,
                    "peak_rss_mb": _peak_rss_mb(),
                    "file_size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
                }
                save_json(tel_path, tel)
                print(f"[{seg_id}] Reused unaffected V7.2 MP4 ({n_frames} frames, 0.0s incremental render)")
                return tel

    # 2. Check existing V7.3 checkpoint
    if mp4_path.exists() and tel_path.exists() and not force:
        cached = load_json(tel_path)
        if cached.get("frame_count") == n_frames and mp4_path.stat().st_size > 10_000:
            print(f"[{seg_id}] Reusing V7.3 checkpoint ({n_frames} frames, {cached['wall_sec']}s)")
            return cached

    tmp_mp4 = v73_seg_dir / f"_partial_{seg_id}.mp4"
    tmp_mp4.unlink(missing_ok=True)

    t0 = time.perf_counter()
    cpu0 = _cpu_times_total()

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-g", "48", "-bf", "2",
        "-video_track_timescale", "24000",
        str(tmp_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    frame_indices = list(range(f_start, f_end))
    with mp.Pool(processes=workers) as pool:
        for rgb_bytes in pool.imap(_worker_render_rgb_bytes, frame_indices, chunksize=10):
            proc.stdin.write(rgb_bytes)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed encoding {seg_id} with exit code {rc}")

    shutil.move(str(tmp_mp4), str(mp4_path))
    wall_sec = round(time.perf_counter() - t0, 3)
    cpu_sec = round(_cpu_times_total() - cpu0, 3)
    nproc = os.cpu_count() or 2
    cpu_pct = round(min(100.0, (cpu_sec / max(0.01, wall_sec * nproc)) * 100.0), 1)

    telemetry = {
        "segment_id": seg_id,
        "chapter_title": seg_meta["chapter_title"],
        "shot_ids": [s["shot_id"] for s in shots_for_seg],
        "start_frame": f_start,
        "end_frame": f_end,
        "frame_count": n_frames,
        "duration_sec": round(n_frames / float(FPS), 4),
        "reused_from_v7_2": False,
        "wall_sec": wall_sec,
        "sec_per_frame": round(wall_sec / max(1, n_frames), 4),
        "effective_fps": round(n_frames / max(0.01, wall_sec), 2),
        "cpu_core_sec": cpu_sec,
        "cpu_utilization_pct": cpu_pct,
        "peak_rss_mb": _peak_rss_mb(),
        "file_size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
    }
    save_json(tel_path, telemetry)
    print(f"[{seg_id}] Rendered {n_frames} frames ({telemetry['duration_sec']:.2f}s) in {wall_sec:.1f}s ({telemetry['effective_fps']:.1f} fps)")
    return telemetry


def _generate_v73_sheets(master_mp4: Path, shots: List[Dict[str, Any]], exp_dir: Path) -> Dict[str, str]:
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])

    cols, rows = 4, 6
    tw, th = 440, 248
    pad_x, pad_y = 28, 62
    hdr_h = 110
    sb_w = cols * tw + (cols + 1) * pad_x
    sb_h = hdr_h + rows * (th + pad_y) + 36

    sb = Image.new("RGB", (sb_w, sb_h), hex_to_rgb(PALETTE["parchment_light"]))
    ds = ImageDraw.Draw(sb)
    ds.rectangle([16, 16, sb_w - 16, sb_h - 16], outline=ink, width=4)
    ds.text(
        (36, 32),
        "EPISODE 001: DERINKUYU — COMPLETE 24-SHOT STORYBOARD (V7.3 RELEASE CANDIDATE + BRANDING)",
        fill=ink,
        font=load_archive_font("sans_bold", 27),
    )
    ds.text(
        (36, 72),
        "Cold Open + Permanent Dossier Intro  ·  Non-Repetitive Seg 07  ·  Permanent Stamped Archive Outro & End Screen",
        fill=teal,
        font=load_archive_font("mono_medium", 18),
    )

    f_lbl = load_archive_font("mono_medium", 15)
    f_cap = load_archive_font("sans_medium", 15)
    for idx, sh in enumerate(shots[:24]):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (tw + pad_x)
        y0 = hdr_h + r * (th + pad_y)
        frac = 0.72 if sh["shot_id"] in ("INTRO", "OUTRO") else 0.56
        mid_f = sh["start_frame"] + int(sh["frame_count"] * frac)
        im = render_ep001_v73_frame(mid_f).resize((tw, th), Image.Resampling.LANCZOS)
        sb.paste(im, (x0, y0))
        ds.rectangle([x0, y0, x0 + tw, y0 + th], outline=ink, width=2)
        mm_s, ss_s = divmod(int(sh["start_sec"]), 60)
        mm_e, ss_e = divmod(int(sh["end_sec"]), 60)
        ds.text(
            (x0, y0 + th + 6),
            f"SHOT {sh['shot_id']} [{mm_s:02d}:{ss_s:02d}-{mm_e:02d}:{ss_e:02d}] · {sh['segment_id'].upper()}",
            fill=terra,
            font=f_lbl,
        )
        ds.text((x0, y0 + th + 27), sh["description"].replace("_", " ")[:44], fill=ink, font=f_cap)

    sb_v73 = exp_dir / "storyboard_v7_3_full.jpg"
    sb.save(sb_v73, "JPEG", quality=91)
    shutil.copy2(sb_v73, exp_dir / "storyboard.jpg")

    cs_v73 = exp_dir / "contact_sheet_v7_3.jpg"
    dur = float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(master_mp4)],
            text=True,
        ).strip()
    )
    step = max(1.0, dur / 30.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_mp4),
            "-vf", f"fps=1/{step:.4f},scale=360:202,tile=5x6:padding=8:margin=16:color=0xEDE2CE",
            "-frames:v", "1", "-q:v", "3",
            str(cs_v73),
        ],
        check=True,
    )
    shutil.copy2(cs_v73, exp_dir / "contact_sheet.jpg")
    return {
        "storyboard_v7_3": str(sb_v73.relative_to(PROJECT_ROOT)),
        "contact_sheet_v7_3": str(cs_v73.relative_to(PROJECT_ROOT)),
    }


def assemble_v73(episode_id: str = "ep001_derinkuyu") -> Dict[str, Any]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    seg_dir = ep_path / "renders" / "v7_3_segments"
    tl = load_ep001_v73_timeline()

    seg_telemetries: List[Dict[str, Any]] = []
    concat_lines: List[str] = []
    for s in tl["segments"]:
        sid = s["segment_id"]
        mp4_p = seg_dir / f"{sid}.mp4"
        tel_p = seg_dir / f"telemetry_{sid}.json"
        if not mp4_p.exists() or not tel_p.exists():
            raise FileNotFoundError(f"Missing segment {sid} ({mp4_p})")
        seg_telemetries.append(load_json(tel_p))
        concat_lines.append(f"file '{mp4_p.resolve()}'")

    t_enc0 = time.perf_counter()
    concat_txt = seg_dir / "concat_list.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    audio_wav = exp_dir / "audio_v7_3_episode_mix.wav"
    master_v73 = exp_dir / "ep001_derinkuyu_master_v7_3_1080p24.mp4"
    review_v73 = exp_dir / "ep001_derinkuyu_review_v7_3.mp4"
    intro_prev = exp_dir / "preview_v7_3_channel_intro.mp4"
    outro_prev = exp_dir / "preview_v7_3_channel_outro.mp4"

    # 1. Standalone Channel Intro & Outro Previews (1080p24 web-streaming MP4s)
    for v_src, a_src, dst_mp4 in [
        (seg_dir / "seg_intro.mp4", ep_path / "audio" / "v7_3_intro_preview.wav", intro_prev),
        (seg_dir / "seg_outro.mp4", ep_path / "audio" / "v7_3_outro_preview.wav", outro_prev),
    ]:
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(v_src), "-i", str(a_src),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest",
                str(dst_mp4),
            ],
            check=True,
        )

    # 2. Lossless H.264 stream concat -> Archival Master
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_wav),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(master_v73),
        ],
        check=True,
    )
    shutil.copy2(master_v73, exp_dir / "ep001_derinkuyu_master_1080p24.mp4")

    # 3. Web-streaming Review Video (<50 MB for GitHub Pages)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_v73),
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-maxrate", "1900k", "-bufsize", "3800k",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            str(review_v73),
        ],
        check=True,
    )
    shutil.copy2(review_v73, exp_dir / "ep001_derinkuyu_final.mp4")
    enc_sec = round(time.perf_counter() - t_enc0, 3)

    sheets = _generate_v73_sheets(master_v73, tl["shots"], exp_dir)

    ren_only = [x for x in seg_telemetries if not x.get("reused_from_v7_2")]
    reused_frames = sum(x["frame_count"] for x in seg_telemetries if x.get("reused_from_v7_2"))
    rendered_frames = sum(x["frame_count"] for x in ren_only)
    inc_render_wall = round(sum(x["wall_sec"] for x in ren_only), 3)
    avg_cpu_pct = round(sum(x["cpu_utilization_pct"] * x["wall_sec"] for x in ren_only) / max(0.01, inc_render_wall), 1)
    peak_rss = round(max(x["peak_rss_mb"] for x in seg_telemetries), 1)

    summary = {
        "episode_id": episode_id,
        "revision": "v7_3_final_editorial_polish_and_channel_branding",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_frames": tl["total_frames"],
        "reused_v7_2_frames": reused_frames,
        "incremental_rendered_frames": rendered_frames,
        "incremental_render_wall_sec": inc_render_wall,
        "incremental_render_wall_min": round(inc_render_wall / 60.0, 2),
        "assembly_encode_sec": enc_sec,
        "effective_incremental_fps": round(rendered_frames / max(0.01, inc_render_wall), 2),
        "avg_cpu_utilization_pct": avg_cpu_pct,
        "peak_rss_mb": peak_rss,
        "master_mp4_size_mb": round(master_v73.stat().st_size / (1024 * 1024), 2),
        "review_mp4_size_mb": round(review_v73.stat().st_size / (1024 * 1024), 2),
        "intro_preview_mp4": str(intro_prev.relative_to(PROJECT_ROOT)),
        "outro_preview_mp4": str(outro_prev.relative_to(PROJECT_ROOT)),
        "per_segment_telemetry": seg_telemetries,
        **sheets,
    }
    save_json(rev_dir / "v7_3_render_telemetry.json", summary)
    print(
        f"[ASSEMBLE V7.3] Master={summary['master_mp4_size_mb']} MB, Review={summary['review_mp4_size_mb']} MB | "
        f"Reused {reused_frames} V7.2 frames, incrementally rendered {rendered_frames} frames in {inc_render_wall}s"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--segments", default="all")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--assemble", action="store_true")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    v73_seg_dir = ep_path / "renders" / "v7_3_segments"
    v72_seg_dir = ep_path / "renders" / "v7_2_segments"
    tl = load_ep001_v73_timeline()

    if args.segments != "none":
        wanted = None if args.segments == "all" else {s.strip() for s in args.segments.split(",") if s.strip()}
        for seg_meta in tl["segments"]:
            sid = seg_meta["segment_id"]
            if wanted is not None and sid not in wanted:
                continue
            shots_for_seg = [sh for sh in tl["shots"] if sh["segment_id"] == sid]
            render_or_reuse_segment_mp4(seg_meta, shots_for_seg, v73_seg_dir, v72_seg_dir, workers=args.workers, force=args.force)

    if args.assemble:
        assemble_v73(args.episode)


if __name__ == "__main__":
    main()
