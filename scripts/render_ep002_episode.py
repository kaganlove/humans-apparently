#!/usr/bin/env python3
"""Episode 002 V2 — Stage D Native 1080p24 Resumable Segment Renderer, Preflight Still Inspector,
14 Side-by-Side V1 vs V2 Composition Comparison Builder & Master Assembler.

Produces:
- `episodes/ep002_great_emu_war/renders/preflight_stills_v2/*.jpg` (`--preflight-stills`)
- `episodes/ep002_great_emu_war/episode_master.mp4` (1920x1080 @ 24 fps, native 24 FPS, 0 optical flow)
- `episodes/ep002_great_emu_war/episode_review.mp4` (1920x1080 @ 24 fps web-optimized QA portal stream)
- `episodes/ep002_great_emu_war/storyboard.jpg` (24-panel V2 representative storyboard grid)
- `episodes/ep002_great_emu_war/contact_sheet.jpg` (30-frame uniform contact sheet from V2 master MP4)
- `episodes/ep002_great_emu_war/renders/v1_vs_v2_comparisons/compare_01..14.jpg` (14 side-by-side V1 vs V2 plates)
- `episodes/ep002_great_emu_war/renders/render_telemetry.json`
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import resource
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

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


def _cpu_times_total() -> float:
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime)


def _peak_rss_mb() -> float:
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(max(s.ru_maxrss, c.ru_maxrss) / 1024.0, 1)


def render_preflight_stills() -> List[str]:
    load_ep002_timeline.cache_clear()
    tl = load_ep002_timeline()
    smap = {s["shot_id"]: s for s in tl["shots"]}
    stills_dir = EP_DIR / "renders" / "preflight_stills_v2"
    stills_dir.mkdir(parents=True, exist_ok=True)

    targets = [
        ("01B", 0.72, "01B_medium_farmer_emu_behind.jpg"),
        ("01D", 0.55, "01D_closeup_farmer_3q_reaction.jpg"),
        ("01F", 0.48, "01F_closeup_emu_lunch_wheat.jpg"),
        ("01E", 0.52, "01E_medium_bookshelf_gov_office.jpg"),
        ("02E", 0.55, "02E_closeup_kitchen_account_book.jpg"),
        ("02F", 0.45, "02F_medium_furnished_kitchen.jpg"),
        ("03H", 0.52, "03H_closeup_unauthorized_rabbit_gag.jpg"),
        ("04F", 0.45, "04F_medium_official_stamping.jpg"),
        ("04F2", 0.50, "04F2_closeup_emu_indifferent_smashcut.jpg"),
        ("04H", 0.60, "04H_medium_campion_platform_greeting.jpg"),
        ("05J", 0.55, "05J_closeup_emu_legs_detail.jpg"),
        ("05K", 0.50, "05K_medium_ots_soldier_emu_walkaway.jpg"),
        ("08F", 0.58, "08F_medium_official_empty_treaty_chair.jpg"),
        ("10D", 0.55, "10D_closeup_father_emu_and_chicks.jpg"),
    ]
    saved = []
    for sid, frac, fname in targets:
        sh = smap[sid]
        f_idx = min(sh["end_frame"] - 1, sh["start_frame"] + int(sh["frame_count"] * frac))
        im = render_ep002_frame(f_idx)
        out_p = stills_dir / fname
        im.save(out_p, "JPEG", quality=93)
        saved.append(str(out_p.relative_to(PROJECT_ROOT)))
    print(json.dumps({"preflight_stills_v2": saved}, indent=2))
    return saved


# 14 Side-by-side V1 vs V2 Composition Comparisons (>=12 required by Part 9!)
V1_VS_V2_SPECS: List[Tuple[str, str, str, float, str, str]] = [
    ("compare_01_cold_open_vista", "01A", "01A", 0.55, "01A — Wheatbelt Establishing Vista", "V1 sparse 1-row stalks vs V2 3-tier bearded wheat, windmill, gnarled gums & foreground wheat framing"),
    ("compare_02_lunch_closeup", "01F", "01F", 0.48, "01F — 'Primarily Interested in Lunch'", "V1 distant side-view bird vs V2 razor-sharp 3/4 vector close-up munching golden wheat sprig"),
    ("compare_03_farmer_reaction", "01D", "01D", 0.55, "01D — Farmer's Disbelief Reaction", "V1 flat profile figure vs V2 chest-up 3/4 portrait with furrowed brows & red-ink account book"),
    ("compare_04_gov_office_richness", "01E", "01E", 0.52, "01E — 1932 Government Office", "V1 bare tan wall vs V2 mahogany bookshelves, framed map, brass banker's lamp, inkwell & foreground desk"),
    ("compare_05_kitchen_hardship", "02F", "02F", 0.45, "02F — Settler Farmhouse Kitchen", "V1 empty plank room vs V2 shelves, enamelware, kettle, sepia portrait, curtains, rug & 56% character scale"),
    ("compare_06_scale_comparison", "03A", "03A", 0.55, "03A — 2-Metre Emu Scale Comparison", "V1 tiny distant silhouettes vs V2 62% medium two-shot with expressive 3/4 eye contact & foreground tussocks"),
    ("compare_07_rabbit_referral_gag", "03H", "03H", 0.52, "03H — 'Not Authorized Any Such Program'", "V1 tiny 20px grey dot vs V2 readable exasperated 3/4 farmer close-up as rabbit hops past his account book"),
    ("compare_08_paperwork_stamping", "04F", "04F", 0.45, "04F — 'Prepared to Cooperate' (Part 1)", "V1 distant desk profile vs V2 medium-close 3/4 official stamping dossier (followed by 04F2 EMU_01 smash-cut)"),
    ("compare_09_campion_station", "04H", "04H", 0.60, "04H — Campion Railway Platform", "V1 small figures by flat shed vs V2 riveted locomotive, milk churns, crates, signal post & 58% 3/4 characters"),
    ("compare_10_arrived_with_legs", "05J", "05J", 0.55, "05J — 'The Birds Had Arrived With Legs'", "V1 wide walk vs V2 dedicated vector close-up of scaly legs & 3 clawed toes kicking up red dirt (+ 05K OTS walk-off)"),
    ("compare_11_pressroom_rotary", "06B", "06B", 0.55, "06B — 1930s Newspaper Pressroom", "V1 simple box machine vs V2 geared cast-iron rotary press, hanging enamel lamps & sceptical 3/4 eyebrow raise"),
    ("compare_12_empty_treaty_chair", "08F", "08F", 0.58, "08F — 'No Emu Representative Arrived'", "V1 sparse room vs V2 sepia drapery, wall clock & 58% official looking expectantly toward empty high-backed chair"),
    ("compare_13_barrier_fence_standoff", "09I", "09J", 0.55, "09J — Reinforced Barrier Fence Standoff", "V1 small figures in flat band vs V2 foreground jarrah strainer post, taut wire mesh & 56% mutual 3/4 eye contact"),
    ("compare_14_father_emu_chicks", "10D", "10D", 0.55, "10D — Father Emu & Striped Chicks", "V1 distant small chicks vs V2 ground-level close-up of textured striped chicks beside attentive 3/4 father"),
]


def build_v1_vs_v2_comparisons() -> List[Dict[str, str]]:
    load_ep002_timeline.cache_clear()
    tl = load_ep002_timeline()
    smap = {s["shot_id"]: s for s in tl["shots"]}
    v1_frames_dir = EP_DIR / "renders" / "v1_baseline" / "frames"
    comp_dir = EP_DIR / "renders" / "v1_vs_v2_comparisons"
    comp_dir.mkdir(parents=True, exist_ok=True)

    ink = hex_to_rgb(EP002_PALETTE["ink"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_sky"])
    teal = hex_to_rgb(EP002_PALETTE["archive_teal"])
    crimson = hex_to_rgb(EP002_PALETTE["stamp_crimson"])

    f_title = load_archive_font("sans_bold", 26)
    f_sub = load_archive_font("sans_medium", 18)
    f_tag = load_archive_font("mono_medium", 18)

    results: List[Dict[str, str]] = []
    pw, ph = 768, 432
    cw, ch = pw * 2 + 72, ph + 138

    for slug, v1_id, v2_id, frac, heading, note in V1_VS_V2_SPECS:
        v1_p = v1_frames_dir / f"v1_{v1_id}.jpg"
        if not v1_p.exists():
            continue
        im_v1 = Image.open(v1_p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)

        sh2 = smap[v2_id]
        f_idx = min(sh2["end_frame"] - 1, sh2["start_frame"] + int(sh2["frame_count"] * frac))
        im_v2 = render_ep002_frame(f_idx).resize((pw, ph), Image.Resampling.LANCZOS)

        plate = Image.new("RGB", (cw, ch), parch)
        d = ImageDraw.Draw(plate)
        d.rectangle([8, 8, cw - 9, ch - 9], outline=ink, width=3)
        d.text((26, 18), heading, fill=ink, font=f_title)
        d.text((26, 52), note, fill=teal, font=f_sub)

        # Left: V1 Baseline
        x1, y1 = 24, 86
        plate.paste(im_v1, (x1, y1))
        d.rectangle([x1, y1, x1 + pw, y1 + ph], outline=crimson, width=3)
        lbl1 = f"V1 BASELINE ({v1_id})"
        bb1 = d.textbbox((0, 0), lbl1, font=f_tag)
        w1 = (bb1[2] - bb1[0]) + 22
        by = y1 + ph - 42
        d.rectangle([x1 + 10, by, x1 + 10 + w1, by + 32], fill=crimson, outline=ink, width=2)
        d.text((x1 + 21, by + 4), lbl1, fill=(248, 241, 228), font=f_tag)

        # Right: V2 Cinematic Pass
        x2 = x1 + pw + 24
        plate.paste(im_v2, (x2, y1))
        d.rectangle([x2, y1, x2 + pw, y1 + ph], outline=teal, width=3)
        lbl2 = f"V2 CINEMATIC ({v2_id} · {sh2['shot_scale'].upper()})"
        bb2 = d.textbbox((0, 0), lbl2, font=f_tag)
        w2 = (bb2[2] - bb2[0]) + 22
        d.rectangle([x2 + 10, by, x2 + 10 + w2, by + 32], fill=teal, outline=ink, width=2)
        d.text((x2 + 21, by + 4), lbl2, fill=(248, 241, 228), font=f_tag)

        out_p = comp_dir / f"{slug}.jpg"
        plate.save(out_p, "JPEG", quality=92)
        results.append({
            "slug": slug,
            "v1_shot_id": v1_id,
            "v2_shot_id": v2_id,
            "v2_shot_scale": sh2["shot_scale"],
            "heading": heading,
            "note": note,
            "image_rel_path": str(out_p.relative_to(PROJECT_ROOT)),
        })

    # Also build Thumbnail A V1 vs V2 comparison plate!
    v1_thumb = EP_DIR / "renders" / "v1_baseline" / "thumbnail_a.jpg"
    v2_thumb = EP_DIR / "thumbnail_a.jpg"
    if v1_thumb.exists() and v2_thumb.exists():
        t1 = Image.open(v1_thumb).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        t2 = Image.open(v2_thumb).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        plate = Image.new("RGB", (cw, ch), parch)
        d = ImageDraw.Draw(plate)
        d.rectangle([8, 8, cw - 9, ch - 9], outline=ink, width=3)
        d.text((26, 18), "Thumbnail Option A — 'THE EMUS WON?' (V1 vs V2 Editorial Upgrade)", fill=ink, font=f_title)
        d.text((26, 52), "V1 small profile figures & empty brown middle vs V2 giant bespoke 3/4 EMU_01 face, expressive 3/4 farmer & wheat framing", fill=teal, font=f_sub)
        y1 = 86
        by = y1 + ph - 42
        plate.paste(t1, (24, y1))
        d.rectangle([24, y1, 24 + pw, y1 + ph], outline=crimson, width=3)
        bb1 = d.textbbox((0, 0), "V1 THUMBNAIL A", font=f_tag)
        d.rectangle([34, by, 34 + (bb1[2] - bb1[0]) + 22, by + 32], fill=crimson, outline=ink, width=2)
        d.text((45, by + 4), "V1 THUMBNAIL A", fill=(248, 241, 228), font=f_tag)
        x2 = 48 + pw
        plate.paste(t2, (x2, y1))
        d.rectangle([x2, y1, x2 + pw, y1 + ph], outline=teal, width=3)
        bb2 = d.textbbox((0, 0), "V2 THUMBNAIL A", font=f_tag)
        d.rectangle([x2 + 10, by, x2 + 10 + (bb2[2] - bb2[0]) + 22, by + 32], fill=teal, outline=ink, width=2)
        d.text((x2 + 21, by + 4), "V2 THUMBNAIL A", fill=(248, 241, 228), font=f_tag)
        tp_out = comp_dir / "compare_00_thumbnail_a.jpg"
        plate.save(tp_out, "JPEG", quality=93)
        results.insert(0, {
            "slug": "compare_00_thumbnail_a",
            "v1_shot_id": "THUMB_A",
            "v2_shot_id": "THUMB_A",
            "v2_shot_scale": "thumbnail",
            "heading": "Primary Thumbnail ('THE EMUS WON?') — V1 vs V2",
            "note": "V1 small profile figures & empty center vs V2 giant bespoke 3/4 EMU_01 face, readable exasperated 3/4 farmer & rich wheat textures",
            "image_rel_path": str(tp_out.relative_to(PROJECT_ROOT)),
        })

    save_json(comp_dir / "comparisons_manifest.json", {"count": len(results), "comparisons": results})
    return results


def _render_segment_direct_worker(args: tuple) -> Dict[str, Any]:
    seg_meta, shots_for_seg, seg_dir_str, force = args
    return render_segment_mp4(seg_meta, shots_for_seg, Path(seg_dir_str), force=force)


def render_segment_mp4(
    seg_meta: Dict[str, Any],
    shots_for_seg: List[Dict[str, Any]],
    seg_dir: Path,
    force: bool = False,
) -> Dict[str, Any]:
    load_ep002_timeline.cache_clear()
    seg_id = seg_meta["segment_id"]
    mp4_path = seg_dir / f"{seg_id}.mp4"
    tel_path = seg_dir / f"telemetry_{seg_id}.json"
    seg_dir.mkdir(parents=True, exist_ok=True)

    f_start = shots_for_seg[0]["start_frame"]
    f_end = shots_for_seg[-1]["end_frame"]
    n_frames = f_end - f_start

    if mp4_path.exists() and tel_path.exists() and not force:
        cached = load_json(tel_path)
        if cached.get("frame_count") == n_frames and cached.get("revision") == "v2" and mp4_path.stat().st_size > 10_000:
            print(f"[{seg_id}] Reusing verified V2 checkpoint ({n_frames} frames, {cached['wall_sec']}s)", flush=True)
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
        "revision": "v2",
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
    print(f"[{seg_id}] Rendered V2 {n_frames} frames ({telemetry['duration_sec']:.2f}s) in {wall_sec:.1f}s ({telemetry['effective_fps']:.1f} fps)", flush=True)
    return telemetry


def generate_storyboard_and_contact_sheet(master_mp4: Path, shots: List[Dict[str, Any]]) -> Dict[str, str]:
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    teal = hex_to_rgb(EP002_PALETTE["archive_teal"])
    crimson = hex_to_rgb(EP002_PALETTE["stamp_crimson"])

    key_ids = [
        "01A", "01B", "01D", "01F",
        "01E", "01H", "02A", "02E",
        "02F", "02K", "03A", "03B",
        "03F", "03H", "04D", "04F",
        "04F2", "04H", "05E", "05J",
        "05K", "06B", "08F", "10D",
    ]
    smap = {s["shot_id"]: s for s in shots}
    selected = [smap[k] for k in key_ids if k in smap]

    cols, rows = 4, 6
    tw, th = 440, 248
    pad_x, pad_y = 28, 64
    hdr_h = 114
    sb_w = cols * tw + (cols + 1) * pad_x
    sb_h = hdr_h + rows * (th + pad_y) + 36

    sb = Image.new("RGB", (sb_w, sb_h), hex_to_rgb(EP002_PALETTE["parchment_sky"]))
    ds = ImageDraw.Draw(sb)
    ds.rectangle([16, 16, sb_w - 16, sb_h - 16], outline=ink, width=4)
    ds.text(
        (36, 30),
        "ARCHIVE ENTRY 002 (V2 CINEMATIC PASS): THE GREAT EMU WAR — 24-KEY-BEAT STORYBOARD",
        fill=ink,
        font=load_archive_font("sans_bold", 26),
    )
    ds.text(
        (36, 70),
        f"{len(shots)} Sentence-Synced Beats  ·  ~24% Wide / ~45% Medium / ~31% Close-Up  ·  3-Plane Storybook Richness",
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
        im = render_ep002_frame(mid_f).resize((tw, th), Image.Resampling.LANCZOS)
        sb.paste(im, (x0, y0))
        ds.rectangle([x0, y0, x0 + tw, y0 + th], outline=ink, width=2)
        mm_s, ss_s = divmod(int(sh["start_sec"]), 60)
        mm_e, ss_e = divmod(int(sh["end_sec"]), 60)
        ds.text(
            (x0, y0 + th + 6),
            f"{sh['shot_id']} ({sh.get('shot_scale','medium').upper()}) [{mm_s:02d}:{ss_s:02d}-{mm_e:02d}:{ss_e:02d}]",
            fill=crimson,
            font=f_lbl,
        )
        ds.text((x0, y0 + th + 27), sh["description"][:48], fill=ink, font=f_cap)

    sb_path = EP_DIR / "storyboard.jpg"
    sb.save(sb_path, "JPEG", quality=92)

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
    load_ep002_timeline.cache_clear()
    tl = load_ep002_timeline()
    seg_dir = EP_DIR / "renders" / "segments_v2"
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
    comparisons = build_v1_vs_v2_comparisons()
    sheets_sec = round(time.perf_counter() - t_sh0, 3)

    tot_frames = sum(t["frame_count"] for t in seg_telemetries)
    sum_worker_sec = round(sum(t["wall_sec"] for t in seg_telemetries), 3)
    tot_render_wall = round(max(batch_wall_sec, sum_worker_sec / max(1, workers)), 3)
    tot_cpu_sec = round(sum(t["cpu_core_sec"] for t in seg_telemetries), 3)
    peak_rss = max(t["peak_rss_mb"] for t in seg_telemetries)

    summary = {
        "episode_id": "ep002_great_emu_war",
        "revision": "v2",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "resolution": [OUT_W, OUT_H],
        "fps": FPS,
        "optical_flow_interpolation": False,
        "total_frames": tot_frames,
        "total_duration_sec": round(tot_frames / float(FPS), 3),
        "rendering_wall_sec": tot_render_wall,
        "sum_worker_wall_sec": sum_worker_sec,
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
        "v1_vs_v2_comparisons_count": len(comparisons),
        **sheets,
        "segments": seg_telemetries,
    }
    save_json(EP_DIR / "renders" / "render_telemetry.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "segments"}, indent=2))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight-stills", action="store_true")
    ap.add_argument("--comparisons-only", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if args.preflight_stills:
        render_preflight_stills()
    elif args.comparisons_only:
        print(json.dumps({"comparisons": build_v1_vs_v2_comparisons()}, indent=2))
    else:
        render_and_assemble_ep002(workers=args.workers, force=args.force)
