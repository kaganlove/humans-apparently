#!/usr/bin/env python3
"""Render Episode 001 V7.2 Complete Entertainment-First Documentary Master & Review Video (1080p24),
generate full 23-shot storyboard & 30-frame contact sheet, and record V7.2 render telemetry."""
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
from src.paper_archive.ep001_v72_scenes import load_ep001_v72_timeline, render_ep001_v72_frame  # noqa: E402
from src.paper_archive.palette import PALETTE, hex_to_rgb, load_archive_font  # noqa: E402

FPS = 24
OUT_W, OUT_H = 1920, 1080


def _worker_render_rgb_bytes(frame_idx: int) -> bytes:
    """Render single native 1920x1080 RGB frame in worker process and return raw RGB24 buffer."""
    img = render_ep001_v72_frame(frame_idx)
    return img.tobytes()


def _cpu_times_total() -> float:
    self_r = resource.getrusage(resource.RUSAGE_SELF)
    ch_r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(self_r.ru_utime + self_r.ru_stime + ch_r.ru_utime + ch_r.ru_stime)


def _peak_rss_mb() -> float:
    self_r = resource.getrusage(resource.RUSAGE_SELF)
    ch_r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(max(self_r.ru_maxrss, ch_r.ru_maxrss) / 1024.0, 1)


def render_segment_mp4(
    seg_meta: Dict[str, Any],
    shots_for_seg: List[Dict[str, Any]],
    seg_dir: Path,
    workers: int = 2,
    force: bool = False,
) -> Dict[str, Any]:
    seg_id = seg_meta["segment_id"]
    mp4_path = seg_dir / f"{seg_id}.mp4"
    tel_path = seg_dir / f"telemetry_{seg_id}.json"

    f_start = shots_for_seg[0]["start_frame"]
    f_end = shots_for_seg[-1]["end_frame"]
    n_frames = f_end - f_start

    if mp4_path.exists() and tel_path.exists() and not force:
        cached = load_json(tel_path)
        if cached.get("frame_count") == n_frames and mp4_path.stat().st_size > 10_000:
            print(f"[{seg_id}] Reusing verified checkpoint ({n_frames} frames, {cached['wall_sec']}s)")
            return cached

    seg_dir.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = seg_dir / f"_partial_{seg_id}.mp4"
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
        "wall_sec": wall_sec,
        "sec_per_frame": round(wall_sec / max(1, n_frames), 4),
        "effective_fps": round(n_frames / max(0.01, wall_sec), 2),
        "cpu_core_sec": cpu_sec,
        "cpu_utilization_pct": cpu_pct,
        "peak_rss_mb": _peak_rss_mb(),
        "file_size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
    }
    save_json(tel_path, telemetry)
    print(
        f"[{seg_id}] Rendered {n_frames} frames ({telemetry['duration_sec']:.2f}s) in {wall_sec:.1f}s "
        f"({telemetry['sec_per_frame']:.3f}s/f, {telemetry['effective_fps']:.1f} fps, {telemetry['file_size_mb']} MB)"
    )
    return telemetry


def _generate_storyboard_and_contact_sheet(
    master_mp4: Path,
    shots: List[Dict[str, Any]],
    exp_dir: Path,
) -> Dict[str, str]:
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    teal = hex_to_rgb(PALETTE["teal_deep"])
    terra = hex_to_rgb(PALETTE["terracotta_deep"])

    # 1. Full 23-Shot V7.2 Storyboard (4 columns x 6 rows) rendered from exact representative frames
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
        "EPISODE 001: DERINKUYU — COMPLETE 23-SHOT STORYBOARD (V7.2 ENTERTAINMENT-FIRST MASTER)",
        fill=ink,
        font=load_archive_font("sans_bold", 28),
    )
    ds.text(
        (36, 72),
        "1920x1080 @ 24 FPS Native Frames  ·  Zero Lecture Clutter  ·  Narrator E6 + Intelligent Natural Pacing",
        fill=teal,
        font=load_archive_font("mono_medium", 18),
    )

    f_lbl = load_archive_font("mono_medium", 15)
    f_cap = load_archive_font("sans_medium", 15)
    for idx, sh in enumerate(shots[:24]):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (tw + pad_x)
        y0 = hdr_h + r * (th + pad_y)
        mid_f = sh["start_frame"] + int(sh["frame_count"] * 0.56)
        im = render_ep001_v72_frame(mid_f).resize((tw, th), Image.Resampling.LANCZOS)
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
        cap_txt = (sh.get("composition") or sh.get("description") or sh.get("role", "")).replace("_", " ")[:44]
        ds.text((x0, y0 + th + 27), cap_txt, fill=ink, font=f_cap)

    sb_v72 = exp_dir / "storyboard_v7_2_full.jpg"
    sb_alias = exp_dir / "storyboard.jpg"
    sb.save(sb_v72, "JPEG", quality=91)
    shutil.copy2(sb_v72, sb_alias)

    # 2. 30-Tile Decoded Master Video Contact Sheet (5x6 grid sampled directly from encoded H.264 stream)
    cs_v72 = exp_dir / "contact_sheet_v7_2.jpg"
    cs_alias = exp_dir / "contact_sheet.jpg"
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
            str(cs_v72),
        ],
        check=True,
    )
    shutil.copy2(cs_v72, cs_alias)
    return {
        "storyboard_v7_2": str(sb_v72.relative_to(PROJECT_ROOT)),
        "contact_sheet_v7_2": str(cs_v72.relative_to(PROJECT_ROOT)),
    }


def assemble_and_record(episode_id: str = "ep001_derinkuyu") -> Dict[str, Any]:
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review"
    seg_dir = ep_path / "renders" / "v7_2_segments"
    tl = load_ep001_v72_timeline()

    seg_telemetries: List[Dict[str, Any]] = []
    concat_lines: List[str] = []
    for s in tl["segments"]:
        sid = s["segment_id"]
        mp4_p = seg_dir / f"{sid}.mp4"
        tel_p = seg_dir / f"telemetry_{sid}.json"
        if not mp4_p.exists() or not tel_p.exists():
            raise FileNotFoundError(f"Missing rendered segment {sid} ({mp4_p})")
        seg_telemetries.append(load_json(tel_p))
        concat_lines.append(f"file '{mp4_p.resolve()}'")

    t_enc0 = time.perf_counter()
    concat_txt = seg_dir / "concat_list.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    audio_wav = exp_dir / "audio_v7_2_episode_mix.wav"
    master_v72 = exp_dir / "ep001_derinkuyu_master_v7_2_1080p24.mp4"
    master_alias = exp_dir / "ep001_derinkuyu_master_1080p24.mp4"
    review_v72 = exp_dir / "ep001_derinkuyu_review_v7_2.mp4"
    final_alias = exp_dir / "ep001_derinkuyu_final.mp4"

    # 1. Losslessly splice segment H.264 streams + mux 48kHz broadcast WAV -> Archival Master (CRF 18 lossless splice)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_wav),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-movflags", "+faststart",
            "-shortest",
            str(master_v72),
        ],
        check=True,
    )
    shutil.copy2(master_v72, master_alias)

    # 2. Web-streaming Review Video (<50 MB for fast GitHub Pages streaming & well under 100 MB GitHub limit)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_v72),
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-maxrate", "1950k", "-bufsize", "3900k",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            str(review_v72),
        ],
        check=True,
    )
    shutil.copy2(review_v72, final_alias)
    enc_assembly_sec = round(time.perf_counter() - t_enc0, 3)

    sheets = _generate_storyboard_and_contact_sheet(master_v72, tl["shots"], exp_dir)

    total_frames = sum(x["frame_count"] for x in seg_telemetries)
    total_render_wall = round(sum(x["wall_sec"] for x in seg_telemetries), 3)
    total_cpu_sec = round(sum(x["cpu_core_sec"] for x in seg_telemetries), 3)
    peak_rss = round(max(x["peak_rss_mb"] for x in seg_telemetries), 1)
    avg_cpu_pct = round(sum(x["cpu_utilization_pct"] * x["wall_sec"] for x in seg_telemetries) / max(0.01, total_render_wall), 1)
    sec_per_frame = round(total_render_wall / max(1, total_frames), 4)
    eff_fps = round(total_frames / max(0.01, total_render_wall), 2)

    summary = {
        "episode_id": episode_id,
        "revision": "v7_2_entertainment_first_full_episode",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_frames": total_frames,
        "total_duration_sec": tl["total_duration_sec"],
        "total_duration_mmss": tl["total_duration_mmss"],
        "render_wall_sec": total_render_wall,
        "render_wall_min": round(total_render_wall / 60.0, 2),
        "assembly_encode_sec": enc_assembly_sec,
        "sec_per_frame": sec_per_frame,
        "effective_fps": eff_fps,
        "cpu_core_sec": total_cpu_sec,
        "avg_cpu_utilization_pct": avg_cpu_pct,
        "peak_rss_mb": peak_rss,
        "master_mp4_size_mb": round(master_v72.stat().st_size / (1024 * 1024), 2),
        "review_mp4_size_mb": round(review_v72.stat().st_size / (1024 * 1024), 2),
        "per_segment_telemetry": seg_telemetries,
        **sheets,
    }
    save_json(rev_dir / "v7_2_render_telemetry.json", summary)
    print(f"[ASSEMBLE] Completed master ({summary['master_mp4_size_mb']} MB) & review ({summary['review_mp4_size_mb']} MB) in {enc_assembly_sec}s; render wall={total_render_wall}s ({eff_fps} fps)")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--segments", default="all", help="Comma-separated segment IDs or 'all'")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--assemble", action="store_true")
    args = parser.parse_args()

    ep_path = episode_dir(args.episode)
    seg_dir = ep_path / "renders" / "v7_2_segments"
    tl = load_ep001_v72_timeline()

    if args.segments != "none":
        wanted = None if args.segments == "all" else {s.strip() for s in args.segments.split(",") if s.strip()}
        for seg_meta in tl["segments"]:
            sid = seg_meta["segment_id"]
            if wanted is not None and sid not in wanted:
                continue
            shots_for_seg = [sh for sh in tl["shots"] if sh["segment_id"] == sid]
            render_segment_mp4(seg_meta, shots_for_seg, seg_dir, workers=args.workers, force=args.force)

    if args.assemble:
        assemble_and_record(args.episode)


if __name__ == "__main__":
    main()
