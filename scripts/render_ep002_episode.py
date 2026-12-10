#!/usr/bin/env python3
"""Episode 002 — Stage D Native 1080p24 Resumable Segment Renderer, Preflight Still Inspector & Lossless Master Assembler.

Produces:
- `episodes/ep002_great_emu_war/renders/preflight_stills/*.jpg` (`--preflight-stills`)
- `episodes/ep002_great_emu_war/episode_master.mp4` (1920x1080 @ 24 fps, native 24 FPS, 0 optical flow)
- `episodes/ep002_great_emu_war/episode_review.mp4` (1920x1080 @ 24 fps web-optimized QA portal stream)
- `episodes/ep002_great_emu_war/storyboard.jpg` (24-panel representative storyboard grid)
- `episodes/ep002_great_emu_war/contact_sheet.jpg` (30-frame uniform contact sheet from master MP4)
- `episodes/ep002_great_emu_war/renders/render_telemetry.json`
"""
from __future__ import annotations

import argparse
import json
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

from src.config_loader import PROJECT_ROOT, load_json, save_json  # noqa: E402
from src.paper_archive.ep002_assets import EP002_PALETTE  # noqa: E402
from src.paper_archive.ep002_scenes import load_ep002_timeline, render_ep002_frame  # noqa: E402
from src.paper_archive.palette import hex_to_rgb, load_archive_font  # noqa: E402

FPS = 24
OUT_W, OUT_H = 1920, 1080
EP_DIR = PROJECT_ROOT / "episodes" / "ep002_great_emu_war"


def _worker_render_rgb_bytes(frame_idx: int) -> bytes:
    return render_ep002_frame(frame_idx).tobytes()


def _cpu_times_total() -> float:
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime)


def _peak_rss_mb() -> float:
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(max(s.ru_maxrss, c.ru_maxrss) / 1024.0, 1)


def render_preflight_stills() -> List[str]:
    tl = load_ep002_timeline()
    smap = {s["shot_id"]: s for s in tl["shots"]}
    stills_dir = EP_DIR / "renders" / "preflight_stills"
    stills_dir.mkdir(parents=True, exist_ok=True)

    targets = [
        ("01C", 0.78, "01C_wheat_emus_popup.jpg"),
        ("01H", 0.65, "01H_archive_intro_card.jpg"),
        ("02F", 0.42, "02F_kitchen_account_book.jpg"),
        ("03B", 0.50, "03B_emu_50kmh_run.jpg"),
        ("03G", 0.52, "03G_rabbit_fence_referral.jpg"),
        ("04H", 0.72, "04H_meredith_campion_station.jpg"),
        ("06G", 0.55, "06G_satirical_editorial_cartoon.jpg"),
        ("08E", 0.60, "08E_empty_negotiating_table.jpg"),
        ("10E", 0.55, "10E_father_emu_and_chicks.jpg"),
    ]
    saved = []
    for sid, frac, fname in targets:
        sh = smap[sid]
        f_idx = min(sh["end_frame"] - 1, sh["start_frame"] + int(sh["frame_count"] * frac))
        im = render_ep002_frame(f_idx)
        out_p = stills_dir / fname
        im.save(out_p, "JPEG", quality=92)
        saved.append(str(out_p.relative_to(PROJECT_ROOT)))
    print(json.dumps({"preflight_stills": saved}, indent=2))
    return saved


def _render_segment_direct_worker(args: tuple) -> Dict[str, Any]:
    seg_meta, shots_for_seg, seg_dir_str, force = args
    seg_dir = Path(seg_dir_str)
    return render_segment_mp4(seg_meta, shots_for_seg, seg_dir, workers=1, force=force)


def render_segment_mp4(
    seg_meta: Dict[str, Any],
    shots_for_seg: List[Dict[str, Any]],
    seg_dir: Path,
    workers: int = 1,
    force: bool = False,
    pool: Any = None,
) -> Dict[str, Any]:
    seg_id = seg_meta["segment_id"]
    mp4_path = seg_dir / f"{seg_id}.mp4"
    tel_path = seg_dir / f"telemetry_{seg_id}.json"
    seg_dir.mkdir(parents=True, exist_ok=True)

    f_start = shots_for_seg[0]["start_frame"]
    f_end = shots_for_seg[-1]["end_frame"]
    n_frames = f_end - f_start

    if mp4_path.exists() and tel_path.exists() and not force:
        cached = load_json(tel_path)
        if cached.get("frame_count") == n_frames and mp4_path.stat().st_size > 10_000:
            print(f"[{seg_id}] Reusing verified checkpoint ({n_frames} frames, {cached['wall_sec']}s)", flush=True)
            return cached

    tmp_mp4 = seg_dir / f"_partial_{seg_id}.mp4"
    tmp_mp4.unlink(missing_ok=True)

    t0 = time.perf_counter()
    cpu0 = _cpu_times_total()

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-threads", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-g", "48", "-bf", "2",
        "-video_track_timescale", "24000",
        str(tmp_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    for f_idx in range(f_start, f_end):
        proc.stdin.write(render_ep002_frame(f_idx).tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed encoding {seg_id} with exit code {rc}")

    shutil.move(str(tmp_mp4), str(mp4_path))
    wall_sec = round(time.perf_counter() - t0, 3)
    cpu_sec = round(_cpu_times_total() - cpu0, 3)
    cpu_pct = round(min(100.0, (cpu_sec / max(0.01, wall_sec)) * 100.0), 1)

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
    print(f"[{seg_id}] Rendered {n_frames} frames ({telemetry['duration_sec']:.2f}s) in {wall_sec:.1f}s ({telemetry['effective_fps']:.1f} fps)", flush=True)
    return telemetry


def generate_storyboard_and_contact_sheet(master_mp4: Path, shots: List[Dict[str, Any]]) -> Dict[str, str]:
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    teal = hex_to_rgb(EP002_PALETTE["archive_teal"])
    crimson = hex_to_rgb(EP002_PALETTE["stamp_crimson"])

    # Select 24 key representative shots spanning Cold Open, Intro, Segs 02..10, and Outro
    key_ids = [
        "01A", "01C", "01E", "01F",
        "01H", "02A", "02F", "02J",
        "03A", "03B", "03G", "03I",
        "04C", "04F", "04H", "05D",
        "05F", "06C", "06F", "06G",
        "07D", "08E", "09I", "10E",
    ]
    smap = {s["shot_id"]: s for s in shots}
    selected = [smap[k] for k in key_ids if k in smap]

    cols, rows = 4, 6
    tw, th = 440, 248
    pad_x, pad_y = 28, 62
    hdr_h = 112
    sb_w = cols * tw + (cols + 1) * pad_x
    sb_h = hdr_h + rows * (th + pad_y) + 36

    sb = Image.new("RGB", (sb_w, sb_h), hex_to_rgb(EP002_PALETTE["parchment_sky"]))
    ds = ImageDraw.Draw(sb)
    ds.rectangle([16, 16, sb_w - 16, sb_h - 16], outline=ink, width=4)
    ds.text(
        (36, 30),
        "ARCHIVE ENTRY 002: THE GREAT EMU WAR — 24-KEY-BEAT STORYBOARD (1080p24 PAPER ARCHIVE)",
        fill=ink,
        font=load_archive_font("sans_bold", 26),
    )
    ds.text(
        (36, 70),
        "96 Total Animated Storyboard Beats  ·  E6 Intelligent Narration Pacing  ·  Entertainment-First Historical Comedy",
        fill=teal,
        font=load_archive_font("mono_medium", 17),
    )

    f_lbl = load_archive_font("mono_medium", 15)
    f_cap = load_archive_font("sans_medium", 15)
    for idx, sh in enumerate(selected[:24]):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (tw + pad_x)
        y0 = hdr_h + r * (th + pad_y)
        mid_f = min(sh["end_frame"] - 1, sh["start_frame"] + int(sh["frame_count"] * 0.58))
        im = render_ep002_frame(mid_f).resize((tw, th), Image.Resampling.LANCZOS)
        sb.paste(im, (x0, y0))
        ds.rectangle([x0, y0, x0 + tw, y0 + th], outline=ink, width=2)
        mm_s, ss_s = divmod(int(sh["start_sec"]), 60)
        mm_e, ss_e = divmod(int(sh["end_sec"]), 60)
        ds.text(
            (x0, y0 + th + 6),
            f"SHOT {sh['shot_id']} [{mm_s:02d}:{ss_s:02d}-{mm_e:02d}:{ss_e:02d}] · {sh['segment_id'].upper()}",
            fill=crimson,
            font=f_lbl,
        )
        ds.text((x0, y0 + th + 27), sh["description"][:46], fill=ink, font=f_cap)

    sb_path = EP_DIR / "storyboard.jpg"
    sb.save(sb_path, "JPEG", quality=91)

    cs_path = EP_DIR / "contact_sheet.jpg"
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
            "-vf", f"fps=1/{step:.4f},scale=360:202,tile=5x6:padding=8:margin=16:color=0xEFE4CC",
            "-frames:v", "1", "-q:v", "3",
            str(cs_path),
        ],
        check=True,
    )
    return {
        "storyboard": str(sb_path.relative_to(PROJECT_ROOT)),
        "contact_sheet": str(cs_path.relative_to(PROJECT_ROOT)),
    }


def render_and_assemble_ep002(workers: int = 2, force: bool = False) -> Dict[str, Any]:
    tl = load_ep002_timeline()
    seg_dir = EP_DIR / "renders" / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    shots_by_seg: Dict[str, List[Dict[str, Any]]] = {}
    for sh in tl["shots"]:
        shots_by_seg.setdefault(sh["segment_id"], []).append(sh)

    tasks = [
        (seg_meta, shots_by_seg[seg_meta["segment_id"]], str(seg_dir), force)
        for seg_meta in tl["segments"]
    ]
    t_batch0 = time.perf_counter()
    with mp.Pool(processes=workers) as pool:
        seg_telemetries = list(pool.imap(_render_segment_direct_worker, tasks))
    batch_wall_sec = round(time.perf_counter() - t_batch0, 3)

    # Lossless segment video splice + mastered 48k stereo Episode 002 mix
    t_enc0 = time.perf_counter()
    concat_txt = seg_dir / "concat_segments.txt"
    concat_txt.write_text(
        "".join(f"file '{(seg_dir / f'{s['segment_id']}.mp4').resolve()}'\n" for s in tl["segments"]),
        encoding="utf-8",
    )

    mix_wav = EP_DIR / "audio" / "episode_mix_48k.wav"
    master_mp4 = EP_DIR / "episode_master.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(mix_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            "-shortest",
            str(master_mp4),
        ],
        check=True,
    )

    # Web-streamable 1080p24 review video (<35 MB for GitHub Pages QA portal!)
    review_mp4 = EP_DIR / "episode_review.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_mp4),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
            "-movflags", "+faststart",
            str(review_mp4),
        ],
        check=True,
    )
    encode_sec = round(time.perf_counter() - t_enc0, 3)

    t_sh0 = time.perf_counter()
    sheets = generate_storyboard_and_contact_sheet(master_mp4, tl["shots"])
    sheets_sec = round(time.perf_counter() - t_sh0, 3)

    tot_frames = sum(t["frame_count"] for t in seg_telemetries)
    tot_render_wall = round(sum(t["wall_sec"] for t in seg_telemetries), 3)
    tot_cpu_sec = round(sum(t["cpu_core_sec"] for t in seg_telemetries), 3)
    peak_rss = max(t["peak_rss_mb"] for t in seg_telemetries)

    summary = {
        "episode_id": "ep002_great_emu_war",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "resolution": [OUT_W, OUT_H],
        "fps": FPS,
        "optical_flow_interpolation": False,
        "total_frames": tot_frames,
        "total_duration_sec": round(tot_frames / float(FPS), 3),
        "rendering_wall_sec": tot_render_wall,
        "encoding_and_mux_sec": encode_sec,
        "storyboard_and_contact_sheet_sec": sheets_sec,
        "avg_sec_per_frame": round(tot_render_wall / max(1, tot_frames), 4),
        "effective_fps": round(tot_frames / max(0.01, tot_render_wall), 2),
        "total_cpu_core_sec": tot_cpu_sec,
        "avg_cpu_utilization_pct": round(
            sum(t["cpu_utilization_pct"] * t["frame_count"] for t in seg_telemetries) / max(1, tot_frames), 1
        ),
        "peak_rss_mb": peak_rss,
        "master_mp4": str(master_mp4.relative_to(PROJECT_ROOT)),
        "master_size_mb": round(master_mp4.stat().st_size / (1024 * 1024), 2),
        "review_mp4": str(review_mp4.relative_to(PROJECT_ROOT)),
        "review_size_mb": round(review_mp4.stat().st_size / (1024 * 1024), 2),
        **sheets,
        "segments": seg_telemetries,
    }
    save_json(EP_DIR / "renders" / "render_telemetry.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "segments"}, indent=2))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight-stills", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if args.preflight_stills:
        render_preflight_stills()
    else:
        render_and_assemble_ep002(workers=args.workers, force=args.force)
