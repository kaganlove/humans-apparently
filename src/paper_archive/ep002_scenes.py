"""Archive Entry 002 — The Great Emu War of 1932: Complete 96-Beat Native 1080p24 Scene Renderer.

Renders every storyboard beat (`01A..10K`) synchronized to `episodes/ep002_great_emu_war/timeline.json`:
- Native 24 FPS Paper Archive compositing (`0` optical-flow interpolation).
- Smooth cosine-eased camera drift (`<=2.5%` zoom or gentle pan, ~1s comedic reaction holds).
- Grounded character silhouettes, planted feet, staggered multi-emu motion, and restrained micro-acting.
- Explicit satirical/metaphor framing on `06G` (`EDITORIAL CARTOON`) and `08E–08G` (`IMAGINED METAPHOR`).
- Strict ethical compliance: sympathetic farmers, zero weapons close-ups, zero gunfire, zero animal injury/deaths.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

from .branding import (
    ArchiveBrandingConfig,
    render_archive_intro_frame,
    render_archive_outro_frame,
)
from .ep002_assets import (
    EP002_PALETTE,
    PLATE_H,
    PLATE_W,
    build_ep002_environment,
    draw_minimal_label,
    ep002_frame_chrome,
    render_australian_coat_of_arms,
    render_emu,
    render_emu_chick,
    render_emu_wheat_head,
    render_ep002_human,
    render_period_truck,
    render_rabbit,
)
from .palette import hex_to_rgb, load_archive_font

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_W, OUT_H = 1920, 1080
FPS = 24

# Note: episode_title="" ensures 01H displays ONLY "ARCHIVE ENTRY 002" and "THE GREAT EMU WAR" per Part 4!
EP002_BRANDING_CONFIG = ArchiveBrandingConfig(
    entry_number=2,
    entry_code="002",
    entry_spoken_word="two",
    episode_title="",
    historical_subject="THE GREAT EMU WAR",
    artifact_id="emu_feather_and_ledger",
    end_screen_layout="standard_right_mat",
)


@lru_cache(maxsize=1)
def load_ep002_timeline() -> Dict[str, Any]:
    p = PROJECT_ROOT / "episodes" / "ep002_great_emu_war" / "timeline.json"
    return json.loads(p.read_text(encoding="utf-8"))


def _ease(u: float) -> float:
    u_c = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u_c)


_PRESCALED_PLATES: Dict[Tuple[int, float], Tuple[Image.Image, Image.Image]] = {}


def _cam_window(
    plate: Image.Image,
    dx: float = 0.0,
    dy: float = 0.0,
    zoom: float = 1.0,
) -> Tuple[Image.Image, Tuple[int, int, float]]:
    """Crop a 1920x1080 window from a prescaled 2240x1260 plate with O(1) pan/crop (zero per-frame resize)."""
    z = round(max(1.0, min(1.38, zoom)), 3)
    key = (id(plate), z)
    entry = _PRESCALED_PLATES.get(key)
    if entry is None:
        if z == 1.0:
            scaled = plate
        else:
            sw = max(OUT_W, int(round(PLATE_W * z)))
            sh = max(OUT_H, int(round(PLATE_H * z)))
            scaled = plate.resize((sw, sh), Image.Resampling.BILINEAR)
        if len(_PRESCALED_PLATES) > 48:
            _PRESCALED_PLATES.clear()
        _PRESCALED_PLATES[key] = (plate, scaled)
    else:
        scaled = entry[1]

    sw, sh = scaled.size
    cx = sw // 2 + int(round(dx * z))
    cy = sh // 2 + int(round(dy * z))
    x0 = max(0, min(sw - OUT_W, cx - OUT_W // 2))
    y0 = max(0, min(sh - OUT_H, cy - OUT_H // 2))
    return scaled.crop((x0, y0, x0 + OUT_W, y0 + OUT_H)), (int(round(x0 / z)), int(round(y0 / z)), z)


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    """Place a cutout sprite so its feet/base contact `(foot_x, foot_y)` cleanly."""
    sw, sh = sprite.size
    px = int(round(foot_x - sw * 0.50))
    py = int(round(foot_y - sh * 0.935))
    canvas.alpha_composite(sprite, (px, py))


def _slow_blink(local_t: float, trigger_sec: float = 0.9, dur: float = 0.36) -> float:
    if trigger_sec <= local_t <= trigger_sec + dur:
        u = (local_t - trigger_sec) / dur
        return 8.5 * math.sin(math.pi * u)
    return 0.0


@lru_cache(maxsize=1)
def _first_frame_of_02a() -> Image.Image:
    plate = build_ep002_environment("farmhouse_active")
    canvas, _ = _cam_window(plate, dx=-45, dy=12, zoom=1.02)
    spr = render_ep002_human("farmer", height_px=380, facing=1, prop="suitcase", expression="neutral")
    _paste_grounded(canvas, spr, 560, 965)
    d = ImageDraw.Draw(canvas, "RGBA")
    draw_minimal_label(d, (54, 48), "WESTERN AUSTRALIA")
    canvas.alpha_composite(ep002_frame_chrome())
    return canvas.convert("RGB")


@lru_cache(maxsize=1)
def _last_frame_of_10h() -> Image.Image:
    plate = build_ep002_environment("wheatfield_barrier_fence")
    canvas, _ = _cam_window(plate, dx=20, dy=0, zoom=1.02)
    emu_bg = render_emu(height_px=210, facing=1, is_emu01=True, pose_mode="walk", stride_phase=1.2)
    _paste_grounded(canvas, emu_bg, 1460, 748)
    farmer = render_ep002_human("farmer", height_px=390, facing=1, prop="account_book_closed", expression="neutral")
    _paste_grounded(canvas, farmer, 620, 995)
    canvas.alpha_composite(ep002_frame_chrome())
    return canvas.convert("RGB")


def _draw_archival_paper_stack(
    d: ImageDraw.ImageDraw,
    cx: int,
    base_y: int,
    count: int,
    width: int = 230,
) -> None:
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    teal = hex_to_rgb(EP002_PALETTE["archive_teal"])
    for i in range(count):
        off_x = ((i * 7) % 15) - 7
        y = base_y - i * 13
        d.rectangle([cx - width // 2 + off_x, y - 14, cx + width // 2 + off_x, y], fill=parch, outline=ink, width=2)
        if i % 3 == 0:
            d.line([(cx - width // 2 + 16 + off_x, y - 7), (cx + width // 2 - 18 + off_x, y - 7)], fill=teal, width=2)


def render_ep002_frame(frame_idx: int) -> Image.Image:
    tl = load_ep002_timeline()
    shots: List[Dict[str, Any]] = tl["shots"]
    sh = shots[-1]
    for cand in shots:
        if cand["start_frame"] <= frame_idx < cand["end_frame"]:
            sh = cand
            break

    sid = sh["shot_id"]
    local_f = frame_idx - sh["start_frame"]
    local_t = local_f / float(FPS)
    u = min(1.0, max(0.0, local_f / float(max(1, sh["frame_count"] - 1))))
    eu = _ease(u)
    ink_rgb = hex_to_rgb(EP002_PALETTE["ink"])

    # =======================================================================
    # SEGMENT 01 — THE INCIDENT & RECURRING ARCHIVE INTRO
    # =======================================================================
    if sid == "01A":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-60 + 55 * eu, dy=10, zoom=1.02)
        farmer = render_ep002_human(
            "farmer", height_px=395, facing=1, torso_lean=4.0,
            arm_angle=34.0 + 6.0 * math.sin(local_t * 1.6), expression="neutral",
        )
        _paste_grounded(canvas, farmer, 520 + 22 * eu, 985)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01B":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=65, dy=-8, zoom=1.08)
        rise = _ease(min(1.0, u / 0.45))
        emu_h = render_emu_wheat_head(
            height_px=235, facing=-1, is_emu01=True,
            head_tilt=-4.0 + 6.0 * rise, lid_drop=_slow_blink(local_t, 1.4),
        )
        _paste_grounded(canvas, emu_h, 1280, 795 - 145 * rise)
        farmer = render_ep002_human("farmer", height_px=380, facing=1, expression="neutral")
        _paste_grounded(canvas, farmer, 470, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01C":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=20 + 30 * eu, dy=0, zoom=1.04)
        # EMU_01 already up + 6 more heads rising across field at staggered cues!
        pop_specs = [
            (1260, 650, 210, -1, True, 0.00),
            (890, 642, 185, 1, False, 0.12),
            (1540, 660, 195, -1, False, 0.24),
            (1065, 622, 168, -1, False, 0.36),
            (1715, 640, 178, -1, False, 0.48),
            (735, 634, 170, 1, False, 0.58),
            (1410, 618, 162, 1, False, 0.68),
        ]
        for wx, wy, hh, fac, is01, delay in pop_specs:
            ru = _ease(min(1.0, max(0.0, (u - delay) / 0.26)))
            if ru > 0.02:
                eh = render_emu_wheat_head(height_px=hh, facing=fac, is_emu01=is01, head_tilt=(wx % 7) - 3)
                _paste_grounded(canvas, eh, wx, wy + (1.0 - ru) * 135)
        farmer = render_ep002_human("farmer", height_px=390, facing=1, expression="concerned", head_tilt=-4.0)
        _paste_grounded(canvas, farmer, 390, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01D":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-180, dy=-35, zoom=1.24)
        farmer = render_ep002_human(
            "farmer", height_px=590, facing=1, expression="concerned",
            head_tilt=-5.0 * eu, pupil_dx=1.5, prop="account_book_open", arm_angle=44.0,
        )
        _paste_grounded(canvas, farmer, 760, 1140)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01E":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=-15, zoom=1.08)
        d = ImageDraw.Draw(canvas, "RGBA")
        add_done = u > 0.58
        _draw_archival_paper_stack(d, 1080, 632, 7 + (1 if add_done else 0))
        off = render_ep002_human(
            "gov_official", height_px=445, facing=1, seated=True,
            expression="perplexed" if u > 0.4 else "composed",
            arm_angle=54.0 if not add_done else 34.0,
            prop="newspaper" if not add_done else "none",
        )
        _paste_grounded(canvas, off, 560, 845)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01F":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=140, dy=-25, zoom=1.22)
        emu = render_emu(
            height_px=560, facing=-1, is_emu01=True,
            pose_mode="peck" if u < 0.62 else "stand",
            stride_phase=local_t * 3.2,
            lid_drop=_slow_blink(local_t, 1.5),
            pupil_dx=-1.0,
        )
        _paste_grounded(canvas, emu, 1120, 1065)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("01G", "01H"):
        # Unified smooth progression across 01G -> 01H permanent Paper Archive intro!
        seg_shots = [s for s in shots if s["shot_id"] in ("01G", "01H")]
        f0 = seg_shots[0]["start_frame"]
        f1 = seg_shots[-1]["end_frame"]
        u_intro = min(1.0, max(0.0, (frame_idx - f0) / float(max(1, f1 - f0 - 1))))
        return render_archive_intro_frame(u_intro, EP002_BRANDING_CONFIG, transition_target_rgb=_first_frame_of_02a())

    # =======================================================================
    # SEGMENT 02 — A FARMER'S PROBLEM
    # =======================================================================
    if sid == "02A":
        plate = build_ep002_environment("farmhouse_active")
        canvas, _ = _cam_window(plate, dx=-45 + 40 * eu, dy=12, zoom=1.02)
        farmer = render_ep002_human(
            "farmer", height_px=385, facing=1, walk_phase=local_t * 3.2 if u < 0.72 else 0.0,
            prop="suitcase", expression="neutral",
        )
        _paste_grounded(canvas, farmer, 520 + 185 * min(1.0, u / 0.72), 975)
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (54, 48), "WESTERN AUSTRALIA")
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02B":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-40 + 60 * eu, dy=5, zoom=1.03)
        farmer = render_ep002_human(
            "farmer", height_px=375, facing=1, walk_phase=local_t * 2.6,
            torso_lean=12.0, arm_angle=48.0 + 14.0 * math.sin(local_t * 3.0),
        )
        _paste_grounded(canvas, farmer, 640 + 210 * eu, 965)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02C":
        plate = build_ep002_environment("farmhouse_active")
        canvas, _ = _cam_window(plate, dx=35, dy=15, zoom=1.08)
        farmer = render_ep002_human(
            "farmer", height_px=425, facing=-1, walk_phase=local_t * 2.4,
            torso_lean=9.0, prop="bucket", expression="concerned",
        )
        _paste_grounded(canvas, farmer, 1140 - 150 * eu, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02D":
        plate = build_ep002_environment("farmhouse_drought")
        # Solitary cloud passes without rain as camera holds steady over dry property
        canvas, _ = _cam_window(plate, dx=-70 + 140 * u, dy=-25, zoom=1.02)
        farmer = render_ep002_human("farmer", height_px=330, facing=1, head_tilt=-14.0, expression="concerned")
        _paste_grounded(canvas, farmer, 780, 965)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02E":
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=-20, dy=0, zoom=1.10)
        farmer = render_ep002_human(
            "farmer", height_px=470, facing=1, seated=True,
            torso_lean=8.0, head_tilt=8.0, arm_angle=52.0,
            prop="account_book_open", expression="concerned",
            lid_drop=_slow_blink(local_t, 1.8),
        )
        _paste_grounded(canvas, farmer, 560, 885)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02F":
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=10, dy=0, zoom=1.08)
        closed = u > 0.62
        farmer = render_ep002_human(
            "farmer", height_px=460, facing=1, seated=True,
            torso_lean=4.0, head_tilt=-3.0 if u > 0.45 else 7.0,
            arm_angle=48.0, prop="account_book_closed" if closed else "account_book_open",
            expression="concerned",
        )
        _paste_grounded(canvas, farmer, 545, 882)
        partner = render_ep002_human(
            "farmer_partner", height_px=445, facing=-1,
            walk_phase=local_t * 2.2 if u < 0.45 else 0.0,
            arm_angle=52.0 if u < 0.55 else 24.0,
            prop="dinner_plate" if u < 0.55 else "none",
            expression="concerned",
        )
        _paste_grounded(canvas, partner, 1085 - 115 * min(1.0, u / 0.45), 890)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02G":
        plate = build_ep002_environment("farmhouse_abandoned")
        canvas, _ = _cam_window(plate, dx=-35 + 70 * eu, dy=0, zoom=1.01)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02H":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-25 + 45 * eu, dy=8, zoom=1.05)
        farmer = render_ep002_human(
            "farmer", height_px=405, facing=1, walk_phase=local_t * 2.0,
            expression="relieved", arm_angle=32.0,
        )
        _paste_grounded(canvas, farmer, 620 + 110 * eu, 985)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02I":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=85, dy=-12, zoom=1.04)
        emu = render_emu(height_px=225, facing=-1, is_emu01=True, pose_mode="alert", head_tilt=-3.0)
        _paste_grounded(canvas, emu, 1520, 742)
        farmer = render_ep002_human("farmer", height_px=380, facing=1, expression="neutral")
        _paste_grounded(canvas, farmer, 510, 990)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02J":
        # Balanced visual confrontation: Farmer left, EMU_01 right eyeing the wheat
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=20, dy=0, zoom=1.12)
        farmer = render_ep002_human(
            "farmer", height_px=445, facing=1, expression="perplexed",
            pupil_dx=1.8, head_tilt=-4.0,
        )
        _paste_grounded(canvas, farmer, 490, 1020)
        emu = render_emu(
            height_px=415, facing=-1, is_emu01=True, pose_mode="stand",
            pupil_dx=-1.5, lid_drop=_slow_blink(local_t, 0.8),
        )
        _paste_grounded(canvas, emu, 1390, 1005)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02K":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=60, dy=10, zoom=1.12)
        farmer = render_ep002_human(
            "farmer", height_px=435, facing=1, expression="exasperated",
            prop="account_book_open", arm_angle=40.0,
        )
        _paste_grounded(canvas, farmer, 470, 1020)
        emu = render_emu(
            height_px=425, facing=-1, is_emu01=True, pose_mode="peck", stride_phase=local_t * 3.4,
        )
        _paste_grounded(canvas, emu, 1340, 1005)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 03 — AN UNINVITED CUSTOMER
    # =======================================================================
    if sid == "03A":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=0, dy=5, zoom=1.06)
        # Establish ~2 m emu height right next to adult farmer
        farmer = render_ep002_human("farmer", height_px=430, facing=1, expression="perplexed", head_tilt=-6.0)
        _paste_grounded(canvas, farmer, 690, 995)
        emu = render_emu(
            height_px=455, facing=-1, is_emu01=True, pose_mode="stand",
            lid_drop=_slow_blink(local_t, 1.2),
        )
        _paste_grounded(canvas, emu, 1185, 998)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03B":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-80 + 160 * u, dy=10, zoom=1.04)
        emu = render_emu(
            height_px=395, facing=1, is_emu01=True, pose_mode="run", stride_phase=local_t * 11.5,
        )
        _paste_grounded(canvas, emu, 360 + 1240 * u, 980)
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (54, 48), "50 km/h · 31 mph", bg_hex=EP002_PALETTE["archive_teal"])
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03C":
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=-110 + 40 * eu, dy=65, zoom=1.14)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Animated dashed movement arrows from inland dry scrub into Campion Wheatbelt
        for k in range(3):
            y_off = k * 28 - 28
            x_s, y_s = 865, 555 + y_off
            x_e, y_e = 655, 675 + y_off
            xm = int(x_s + (x_e - x_s) * eu)
            ym = int(y_s + (y_e - y_s) * eu)
            d.line([(x_s, y_s), (xm, ym)], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=5)
        draw_minimal_label(d, (540, 718), "CAMPION", bg_hex=EP002_PALETTE["stamp_crimson"])
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03D":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-30 + 60 * eu, dy=0, zoom=1.02)
        # Varied unsynchronized flock entering farmland
        flock = [
            (380, 955, 340, 0, True, 3.1, 0.0, "walk"),
            (690, 915, 305, 1, False, 2.5, 1.4, "walk"),
            (1020, 965, 330, 2, False, 2.8, 2.7, "peck"),
            (1340, 895, 285, 0, False, 2.3, 0.8, "walk"),
            (1610, 935, 315, 1, False, 3.0, 2.1, "alert"),
        ]
        for bx, by, hh, var, is01, spd, ph0, pmode in flock:
            em = render_emu(height_px=hh, facing=1, is_emu01=is01, pose_mode=pmode, stride_phase=local_t * spd + ph0, plumage_variant=var)
            drift = 110 * u if pmode == "walk" else 0
            _paste_grounded(canvas, em, bx + drift, by)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03E":
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=0, dy=18, zoom=1.06)
        emu_away = render_emu(height_px=275, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 3.0)
        _paste_grounded(canvas, emu_away, 1480 + 130 * u, 865)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03F":
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=10, dy=45, zoom=1.18)
        # Rabbit pauses at broken fence opening, looks left/right (ear tilt), then hops through!
        hopping = u > 0.58
        hu = max(0.0, (u - 0.58) / 0.42)
        ear_t = 12.0 * math.sin(local_t * 5.0) if not hopping else -8.0
        rab1 = render_rabbit(height_px=115, facing=1, pose="hop" if (hopping and hu < 0.7) else "pause", ear_tilt=ear_t)
        rx = 890 + 230 * _ease(hu)
        ry = 945 - (32 * math.sin(math.pi * min(1.0, hu / 0.7)) if hopping and hu < 0.7 else 0)
        _paste_grounded(canvas, rab1, rx, ry)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03G":
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=25, dy=45, zoom=1.16)
        # First rabbit inside eating; second & third rabbits follow through the customer referral entrance!
        rab1 = render_rabbit(height_px=112, facing=1, pose="pause", ear_tilt=4.0)
        _paste_grounded(canvas, rab1, 1265, 940)
        rab2 = render_rabbit(height_px=108, facing=1, pose="hop" if 0.15 < u < 0.65 else "pause")
        _paste_grounded(canvas, rab2, 860 + 275 * eu, 955 - (28 * math.sin(math.pi * ((u - 0.15) / 0.5)) if 0.15 < u < 0.65 else 0))
        if u > 0.45:
            rab3 = render_rabbit(height_px=100, facing=1, pose="hop")
            _paste_grounded(canvas, rab3, 760 + 220 * ((u - 0.45) / 0.55), 962)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03H":
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=-35, dy=20, zoom=1.08)
        check_book = u > 0.42
        farmer = render_ep002_human(
            "farmer", height_px=425, facing=1,
            expression="exasperated" if check_book else "perplexed",
            prop="account_book_open" if check_book else "mallet",
            arm_angle=44.0 if check_book else 26.0,
        )
        _paste_grounded(canvas, farmer, 520, 1005)
        rab = render_rabbit(height_px=96, facing=-1, pose="pause", ear_tilt=9.0)
        _paste_grounded(canvas, rab, 1250, 945)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03I":
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=30, dy=15, zoom=1.10)
        farmer = render_ep002_human(
            "farmer", height_px=415, facing=1, torso_lean=14.0,
            prop="mallet", arm_angle=35.0 + 22.0 * math.sin(local_t * 4.5), expression="concerned",
        )
        _paste_grounded(canvas, farmer, 760, 995)
        emu = render_emu(
            height_px=405, facing=-1, is_emu01=True, pose_mode="stand",
            lid_drop=_slow_blink(local_t, 0.7), head_tilt=4.0,
        )
        _paste_grounded(canvas, emu, 1395, 965)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 04 — THE GOVERNMENT RECEIVES A REQUEST
    # =======================================================================
    if sid == "04A":
        plate = build_ep002_environment("settlers_hall")
        canvas, _ = _cam_window(plate, dx=0, dy=10, zoom=1.03)
        f1 = render_ep002_human("farmer", height_px=385, facing=1, prop="account_book_closed", arm_angle=38.0, expression="concerned")
        f2 = render_ep002_human("citizen", height_px=378, facing=-1, arm_angle=28.0 + 8.0 * math.sin(local_t * 2.2), expression="concerned")
        f3 = render_ep002_human("farmer", height_px=372, facing=-1, expression="perplexed", head_tilt=-4.0)
        _paste_grounded(canvas, f1, 690, 985)
        _paste_grounded(canvas, f2, 1020, 980)
        _paste_grounded(canvas, f3, 1255, 988)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04B":
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-20, dy=10, zoom=1.08)
        f1 = render_ep002_human("farmer", height_px=425, facing=1, prop="account_book_open", arm_angle=62.0, expression="concerned")
        f2 = render_ep002_human("citizen", height_px=410, facing=1, expression="concerned")
        _paste_grounded(canvas, f1, 590, 1005)
        _paste_grounded(canvas, f2, 390, 1010)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04C":
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=0, dy=15, zoom=1.02)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Dotted postal path from Western Australia (560, 725) across continent to Canberra (1450, 795)
        x0, y0 = 560, 725
        x1, y1 = 1450, 795
        xm = int(x0 + (x1 - x0) * eu)
        ym = int(y0 + (y1 - y0) * eu - 75 * math.sin(math.pi * eu))
        d.line([(x0, y0), (xm, ym)], fill=hex_to_rgb(EP002_PALETTE["archive_teal"]), width=5)
        # Illustrated sealed petition envelope traveling along route
        d.rectangle([xm - 36, ym - 24, xm + 36, ym + 24], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        d.line([(xm - 36, ym - 24), (xm, ym + 4), (xm + 36, ym - 24)], fill=ink_rgb, width=2)
        d.ellipse([xm - 6, ym - 2, xm + 6, ym + 10], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04D":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-10, dy=-10, zoom=1.08)
        off = render_ep002_human(
            "gov_official", height_px=450, facing=1, seated=True,
            prop="newspaper", arm_angle=52.0, expression="composed",
            head_tilt=4.0 * math.sin(local_t * 1.4),
        )
        _paste_grounded(canvas, off, 560, 845)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04E":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-45, dy=35, zoom=1.28)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Close-up of official's fountain pen hesitating thoughtfully above request sheet
        d.rectangle([710, 625, 1020, 668], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        off = render_ep002_human(
            "gov_official", height_px=550, facing=1, seated=True,
            prop="fountain_pen", arm_angle=54.0 + 4.0 * math.sin(local_t * 3.2),
            expression="perplexed",
        )
        _paste_grounded(canvas, off, 530, 915)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04F":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.12)
        d = ImageDraw.Draw(canvas, "RGBA")
        stamped = u > 0.48
        press = 16.0 if 0.40 <= u <= 0.54 else 0.0
        d.rectangle([700, 635, 935, 668], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=2)
        if stamped:
            d.rectangle([760, 641, 870, 662], outline=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=3)
        off = render_ep002_human(
            "gov_official", height_px=465, facing=1, seated=True,
            prop="rubber_stamp", arm_angle=44.0 + press, expression="composed",
        )
        _paste_grounded(canvas, off, 550, 855)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04G":
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=-65 + 65 * eu, dy=0, zoom=1.02)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Gentle steam puffs drifting above locomotive funnel
        for p_i in range(3):
            px = int(785 - p_i * 55 - local_t * 28)
            py = int(435 - p_i * 34 - local_t * 14)
            r = 26 + p_i * 12
            d.ellipse([px - r, py - r, px + r, py + r], fill=(246, 239, 224, 175), outline=(*ink_rgb, 140), width=2)
        draw_minimal_label(d, (54, 48), "CAMPION, NOV 1932")
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04H":
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=60, dy=15, zoom=1.10)
        meredith = render_ep002_human(
            "major_meredith", height_px=425, facing=1,
            walk_phase=local_t * 2.4 if u < 0.65 else 0.0,
            prop="clipboard", arm_angle=36.0, expression="composed",
        )
        soldier = render_ep002_human(
            "junior_soldier", height_px=415, facing=1,
            walk_phase=local_t * 2.4 + 0.9 if u < 0.65 else 0.0,
            torso_lean=5.0, expression="perplexed", pupil_dx=-1.5 if u > 0.55 else 1.0,
        )
        _paste_grounded(canvas, soldier, 835 + 110 * min(1.0, u / 0.65), 975)
        _paste_grounded(canvas, meredith, 1035 + 110 * min(1.0, u / 0.65), 980)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04I":
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=110, dy=15, zoom=1.12)
        soldier = render_ep002_human("junior_soldier", height_px=415, facing=1, torso_lean=5.0, expression="perplexed", pupil_dx=1.5)
        meredith = render_ep002_human("major_meredith", height_px=430, facing=1, prop="clipboard", arm_angle=42.0, expression="composed")
        farmer = render_ep002_human("farmer", height_px=425, facing=-1, arm_angle=48.0, expression="relieved")
        _paste_grounded(canvas, soldier, 720, 985)
        _paste_grounded(canvas, meredith, 945, 990)
        _paste_grounded(canvas, farmer, 1295, 990)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04J":
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=90, dy=-20, zoom=1.01)
        meredith = render_ep002_human("major_meredith", height_px=350, facing=1, prop="clipboard")
        farmer = render_ep002_human("farmer", height_px=345, facing=-1, expression="relieved")
        _paste_grounded(canvas, meredith, 1020, 885)
        _paste_grounded(canvas, farmer, 1250, 885)
        # EMU_01 silently observing from the distant ridge behind the station!
        emu = render_emu(height_px=155, facing=-1, is_emu01=True, pose_mode="alert")
        _paste_grounded(canvas, emu, 1735, 562)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 05 — THE BIRDS ARE INCONVENIENT
    # =======================================================================
    if sid == "05A":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-90 + 180 * eu, dy=-15, zoom=1.01)
        for bx, by, hh in [(920, 745, 130), (1260, 730, 120), (1540, 755, 135)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=1, is_emu01=(bx == 920), pose_mode="stand"), bx, by)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05B":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-40, dy=10, zoom=1.12)
        meredith = render_ep002_human("major_meredith", height_px=440, facing=1, prop="clipboard", arm_angle=44.0, expression="composed")
        soldier = render_ep002_human("junior_soldier", height_px=430, facing=1, torso_lean=8.0, head_tilt=-4.0, expression="perplexed", pupil_dx=2.0)
        _paste_grounded(canvas, soldier, 610, 1015)
        _paste_grounded(canvas, meredith, 880, 1015)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05C":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=80, dy=0, zoom=1.18)
        emu = render_emu(
            height_px=455, facing=-1, is_emu01=True,
            pose_mode="alert" if u > 0.25 else "peck",
            head_tilt=8.0 * _ease(max(0.0, (u - 0.35) / 0.4)),
            pupil_dx=-2.0,
        )
        _paste_grounded(canvas, emu, 1180, 1020)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05D":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.03)
        # Non-tactical natural wildlife scattering in varied directions & speeds
        scatter = [
            (960, 880, 1, 760, -50, 290, True, 11.0),
            (880, 835, -1, -720, -35, 255, False, 10.2),
            (1080, 935, 1, 840, 35, 320, False, 11.8),
            (1160, 810, 1, 650, -75, 235, False, 9.6),
            (790, 910, -1, -680, 40, 285, False, 10.8),
        ]
        for x0, y0, fac, dx_tot, dy_tot, hh, is01, spd in scatter:
            em = render_emu(height_px=hh, facing=fac, is_emu01=is01, pose_mode="run", stride_phase=local_t * spd)
            _paste_grounded(canvas, em, x0 + dx_tot * u, y0 + dy_tot * u)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05E":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=20, dy=10, zoom=1.12)
        side_glance = u > 0.45
        meredith = render_ep002_human("major_meredith", height_px=435, facing=1, prop="clipboard", arm_angle=38.0, expression="composed")
        soldier = render_ep002_human(
            "junior_soldier", height_px=425, facing=1, torso_lean=6.0,
            expression="perplexed", pupil_dx=-2.0 if side_glance else 1.8,
            head_tilt=-5.0 if side_glance else 2.0,
        )
        _paste_grounded(canvas, meredith, 560, 1015)
        _paste_grounded(canvas, soldier, 835, 1015)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05F":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-60 + 120 * u, dy=20, zoom=1.05)
        bounce = 11.0 * abs(math.sin(local_t * 9.5))
        trk = render_period_truck(width_px=540, facing=1)
        _paste_grounded(canvas, trk, 520 + 680 * u, 1005 - bounce)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05G":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-40 + 110 * u, dy=10, zoom=1.05)
        emu = render_emu(height_px=380, facing=1, is_emu01=True, pose_mode="run", stride_phase=local_t * 11.5)
        _paste_grounded(canvas, emu, 320 + 1280 * u, 955)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05H":
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=80, dy=10, zoom=1.08)
        d = ImageDraw.Draw(canvas, "RGBA")
        n_sheets = 3 + int(u * 6)
        _draw_archival_paper_stack(d, 1340, 650, n_sheets, width=260)
        ed = render_ep002_human("editor", height_px=420, facing=-1, prop="newspaper", arm_angle=44.0, expression="composed")
        _paste_grounded(canvas, ed, 1620, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05I":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=20, dy=0, zoom=1.15)
        emu = render_emu(
            height_px=480, facing=1, is_emu01=True,
            pose_mode="peck" if u < 0.55 else "stand",
            stride_phase=local_t * 2.8,
            lid_drop=_slow_blink(local_t, 1.3),
        )
        _paste_grounded(canvas, emu, 960, 1035)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05J":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=0, dy=20, zoom=1.08)
        emu = render_emu(height_px=430, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 4.2)
        _paste_grounded(canvas, emu, 760 + 680 * eu, 1015)
        soldier = render_ep002_human("junior_soldier", height_px=405, facing=1, expression="perplexed", torso_lean=5.0)
        _paste_grounded(canvas, soldier, 390, 1005)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 06 — A PUBLIC RELATIONS PROBLEM
    # =======================================================================
    if sid == "06A":
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=95, dy=10, zoom=1.08)
        ed = render_ep002_human("editor", height_px=430, facing=-1, prop="newspaper", arm_angle=46.0, expression="neutral")
        col = render_ep002_human("colleague", height_px=420, facing=1, arm_angle=38.0 if u < 0.5 else 18.0, expression="composed")
        _paste_grounded(canvas, col, 1140, 995)
        _paste_grounded(canvas, ed, 1510, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06B":
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=110, dy=-5, zoom=1.18)
        ed = render_ep002_human("editor", height_px=475, facing=-1, arm_angle=52.0 if u > 0.35 else 34.0, expression="perplexed", head_tilt=-5.0)
        col = render_ep002_human("colleague", height_px=465, facing=1, prop="newspaper" if u > 0.35 else "none", arm_angle=44.0, expression="relieved")
        _paste_grounded(canvas, col, 780, 1030)
        _paste_grounded(canvas, ed, 1195, 1030)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06C":
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=-120, dy=-10, zoom=1.10)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Animated rotating press spokes & moving newsprint sheets
        for cx, cy, rad in [(415, 425, 95), (735, 425, 88)]:
            ang = local_t * 5.2
            x2 = cx + int(rad * math.cos(ang))
            y2 = cy + int(rad * math.sin(ang))
            d.line([(cx, cy), (x2, y2)], fill=ink_rgb, width=5)
        _draw_archival_paper_stack(d, 1365, 648, 4 + int(u * 6), width=230)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06D":
        plate = build_ep002_environment("city_newsstand")
        canvas, _ = _cam_window(plate, dx=-30 + 60 * eu, dy=10, zoom=1.03)
        c1 = render_ep002_human("citizen", height_px=395, facing=1, prop="newspaper", arm_angle=48.0, expression="relieved")
        c2 = render_ep002_human("colleague", height_px=390, facing=-1, prop="newspaper", arm_angle=45.0, walk_phase=local_t * 2.0)
        _paste_grounded(canvas, c1, 720, 995)
        _paste_grounded(canvas, c2, 1380 - 95 * eu, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06E":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=20, dy=10, zoom=1.06)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Illustrative 1932 hand-cranked cinema camera on wooden tripod panning toward distant dust
        tx, ty = 780, 745
        d.line([(tx, ty), (tx - 65, 995)], fill=hex_to_rgb("#5A3E28"), width=8)
        d.line([(tx, ty), (tx + 5, 1002)], fill=hex_to_rgb("#5A3E28"), width=8)
        d.line([(tx, ty), (tx + 72, 995)], fill=hex_to_rgb("#5A3E28"), width=8)
        d.rectangle([tx - 42, ty - 74, tx + 46, ty], fill=hex_to_rgb("#35393A"), outline=ink_rgb, width=3)
        d.ellipse([tx - 38, ty - 118, tx + 4, ty - 74], fill=hex_to_rgb("#464B4C"), outline=ink_rgb, width=3)
        d.ellipse([tx + 2, ty - 118, tx + 44, ty - 74], fill=hex_to_rgb("#464B4C"), outline=ink_rgb, width=3)
        d.polygon([(tx + 46, ty - 48), (tx + 82, ty - 62), (tx + 82, ty - 22), (tx + 46, ty - 34)], fill=hex_to_rgb("#262829"), outline=ink_rgb)
        cin = render_ep002_human("cinematographer", height_px=410, facing=1, arm_angle=52.0 + 12.0 * math.sin(local_t * 5.0), expression="perplexed")
        _paste_grounded(canvas, cin, 635, 1000)
        emu_far = render_emu(height_px=210, facing=1, is_emu01=True, pose_mode="run", stride_phase=local_t * 10.5)
        _paste_grounded(canvas, emu_far, 1340 + 360 * u, 835)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06F":
        plate = build_ep002_environment("parliament_chamber")
        canvas, _ = _cam_window(plate, dx=0, dy=10, zoom=1.05)
        mp1 = render_ep002_human("mp_speaker", height_px=380, facing=1, arm_angle=52.0 + 8.0 * math.sin(local_t * 2.6), expression="relieved")
        mp2 = render_ep002_human("mp_listener", height_px=365, facing=1, seated=True, expression="relieved")
        mp3 = render_ep002_human("gov_official", height_px=375, facing=-1, seated=True, expression="exasperated", head_tilt=6.0)
        _paste_grounded(canvas, mp2, 470, 885)
        _paste_grounded(canvas, mp1, 745, 920)
        _paste_grounded(canvas, mp3, 1390, 895)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("06G", "06H"):
        # Clearly framed satirical editorial cartoon on cream newsprint (06G), turning back to daylight (06H)
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.03)
        if sid == "06H":
            emu_live = render_emu(height_px=380, facing=1, is_emu01=True, pose_mode="peck", stride_phase=local_t * 2.5)
            _paste_grounded(canvas, emu_live, 1040, 965)
        page_slide = 0 if sid == "06G" else int(1550 * eu)
        if page_slide < 1480:
            card = Image.new("RGBA", (1280, 820), (*hex_to_rgb(EP002_PALETTE["parchment_card"]), 250))
            cd = ImageDraw.Draw(card, "RGBA")
            cd.rectangle([0, 0, 1279, 819], outline=ink_rgb, width=5)
            cd.rectangle([18, 18, 1261, 801], outline=hex_to_rgb(EP002_PALETTE["archive_teal"]), width=2)
            draw_minimal_label(cd, (38, 34), "EDITORIAL CARTOON", bg_hex=EP002_PALETTE["charcoal"])
            # Pen-and-ink satirical cartoon sketch inside frame: natural emu staring blankly at a medal pillow
            em_sketch = render_emu(height_px=470, facing=-1, is_emu01=True, pose_mode="stand", head_tilt=6.0)
            _paste_grounded(card, em_sketch, 780, 725)
            # Small velvet cushion & satirical ribbon on pedestal (never worn as uniform!)
            cd.rectangle([380, 565, 520, 725], fill=hex_to_rgb("#C9B898"), outline=ink_rgb, width=3)
            cd.polygon([(450, 470), (432, 520), (468, 520)], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), outline=ink_rgb)
            cd.ellipse([428, 512, 472, 556], fill=hex_to_rgb(EP002_PALETTE["wheat_gold"]), outline=ink_rgb, width=3)
            canvas.alpha_composite(card, (320 - page_slide, 130))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06I":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=30, dy=0, zoom=1.14)
        emu = render_emu(
            height_px=475, facing=1, is_emu01=True,
            pose_mode="peck" if u < 0.5 else "stand",
            stride_phase=local_t * 2.8,
            lid_drop=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, emu, 980, 1025)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06J":
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-25, dy=15, zoom=1.10)
        farmer = render_ep002_human(
            "farmer", height_px=440, facing=1,
            prop="account_book_closed" if u > 0.6 else "account_book_open",
            arm_angle=42.0, expression="concerned", head_tilt=6.0 if u > 0.6 else 2.0,
        )
        _paste_grounded(canvas, farmer, 660, 1015)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 07 — THE HUMANS DISAGREE
    # =======================================================================
    if sid == "07A":
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=40, dy=-10, zoom=1.08)
        cit = render_ep002_human("colleague", height_px=460, facing=-1, seated=True, prop="newspaper", arm_angle=52.0, expression="concerned")
        _paste_grounded(canvas, cit, 1345, 882)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07B":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=35, dy=30, zoom=1.24)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rectangle([710, 625, 1045, 672], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        writer = render_ep002_human(
            "citizen", height_px=525, facing=1, seated=True,
            prop="fountain_pen", arm_angle=52.0 + 6.0 * math.sin(local_t * 6.5), expression="concerned",
        )
        _paste_grounded(canvas, writer, 535, 905)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07C":
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=0, dy=10, zoom=1.07)
        farmer = render_ep002_human("farmer", height_px=420, facing=1, prop="account_book_closed", expression="concerned")
        partner = render_ep002_human("farmer_partner", height_px=405, facing=1, expression="concerned")
        _paste_grounded(canvas, partner, 560, 1005)
        _paste_grounded(canvas, farmer, 765, 1008)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("07D", "07E"):
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=-5, zoom=1.08 if sid == "07D" else 1.14)
        d = ImageDraw.Draw(canvas, "RGBA")
        n_l = 4 + (int(u * 4) if sid == "07D" else 6 + int(u * 4))
        n_r = 3 + (int(u * 4) if sid == "07D" else 5 + int(u * 5))
        _draw_archival_paper_stack(d, 820, 642, n_l, width=195)
        _draw_archival_paper_stack(d, 1185, 642, n_r, width=205)
        off = render_ep002_human(
            "gov_official", height_px=455, facing=1, seated=True,
            expression="exasperated", pupil_dx=1.8 * math.sin(local_t * 2.4),
        )
        _paste_grounded(canvas, off, 555, 845)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07F":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-180, dy=-90, zoom=1.15)
        d = ImageDraw.Draw(canvas, "RGBA")
        # 1932 Wall Calendar leaf turning cleanly from NOVEMBER to DECEMBER
        cx, cy = 960, 490
        d.rectangle([cx - 230, cy - 175, cx + 230, cy + 185], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=4)
        d.rectangle([cx - 230, cy - 175, cx + 230, cy - 85], fill=hex_to_rgb(EP002_PALETTE["archive_teal"]), outline=ink_rgb, width=4)
        month_txt = "NOVEMBER" if u < 0.48 else "DECEMBER"
        f_m = load_archive_font("sans_bold", 44)
        bb = d.textbbox((0, 0), month_txt, font=f_m)
        d.text((cx - (bb[2] - bb[0]) // 2, cy - 155), month_txt, fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), font=f_m)
        # Calendar day grid lines (non-word visual grid)
        for gx in range(cx - 175, cx + 180, 58):
            d.line([(gx, cy - 45), (gx, cy + 145)], fill=(*ink_rgb, 90), width=2)
        for gy in range(cy - 45, cy + 150, 46):
            d.line([(cx - 175, gy), (cx + 173, gy)], fill=(*ink_rgb, 90), width=2)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07G":
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-40 + 80 * eu, dy=-10, zoom=1.02)
        for bx, by, hh, ph0 in [(940, 745, 185, 0.0), (1220, 760, 195, 1.3), (1510, 738, 175, 2.4)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=1, is_emu01=(bx == 1220), pose_mode="walk", stride_phase=local_t * 2.8 + ph0), bx + 95 * u, by)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07H":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=-10, zoom=1.18)
        off = render_ep002_human(
            "gov_official", height_px=495, facing=1, seated=True,
            arm_angle=76.0 if u < 0.55 else 38.0, expression="exasperated", head_tilt=5.0,
        )
        _paste_grounded(canvas, off, 560, 885)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07I":
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=-10, dy=0, zoom=1.12)
        farmer = render_ep002_human(
            "farmer", height_px=475, facing=1, seated=True,
            prop="account_book_closed" if u > 0.4 else "account_book_open",
            arm_angle=46.0, expression="concerned", head_tilt=7.0,
        )
        _paste_grounded(canvas, farmer, 550, 895)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 08 — AN UNUSUAL DEFEAT
    # =======================================================================
    if sid == "08A":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-160, dy=-80, zoom=1.16)
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (760, 440), "DECEMBER 1932", bg_hex=EP002_PALETTE["archive_teal"], font_size=36)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08B":
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=80, dy=10, zoom=1.14)
        meredith = render_ep002_human(
            "major_meredith", height_px=455, facing=-1,
            prop="account_book_closed" if u > 0.45 else "clipboard",
            arm_angle=36.0, expression="composed",
        )
        soldier = render_ep002_human("junior_soldier", height_px=440, facing=-1, prop="suitcase", expression="perplexed")
        _paste_grounded(canvas, meredith, 980, 1010)
        _paste_grounded(canvas, soldier, 1230, 1005)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08C":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=40 - 80 * eu, dy=10, zoom=1.03)
        trk = render_period_truck(width_px=460, facing=-1)
        _paste_grounded(canvas, trk, 1280 - 760 * eu, 985)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08D":
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=20, dy=0, zoom=1.04)
        farmer = render_ep002_human("farmer", height_px=400, facing=1, expression="concerned")
        _paste_grounded(canvas, farmer, 490, 995)
        for bx, by, hh in [(1190, 742, 185), (1440, 752, 195), (1680, 735, 175)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=-1, is_emu01=(bx == 1440), pose_mode="peck", stride_phase=local_t * 2.4 + bx), bx, by)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("08E", "08F", "08G"):
        plate = build_ep002_environment("negotiating_table_metaphor")
        dx_cam = 0 if sid == "08E" else (-180 if sid == "08F" else 230)
        zm = 1.02 if sid == "08E" else 1.16
        canvas, _ = _cam_window(plate, dx=dx_cam, dy=10, zoom=zm)
        if sid in ("08E", "08F"):
            off = render_ep002_human(
                "gov_official", height_px=445 if sid == "08E" else 505, facing=1, seated=True,
                prop="fountain_pen", arm_angle=52.0, expression="composed",
                pupil_dx=1.8 if u > 0.5 else 0.5, lid_drop=_slow_blink(local_t, 1.1),
            )
            _paste_grounded(canvas, off, 435 if sid == "08E" else 565, 835 if sid == "08E" else 885)
        if sid == "08E":
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_minimal_label(d, (64, 54), "IMAGINED METAPHOR", bg_hex=EP002_PALETTE["charcoal"])
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08H":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=30, dy=10, zoom=1.14)
        emu = render_emu(height_px=470, facing=1, is_emu01=True, pose_mode="peck", stride_phase=local_t * 3.2)
        _paste_grounded(canvas, emu, 980, 1025)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08I":
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=35, zoom=1.14)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rounded_rectangle([610, 360, 1310, 770], radius=10, fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=4)
        d.rounded_rectangle([640, 325, 920, 368], radius=6, fill=hex_to_rgb(EP002_PALETTE["wheat_gold"]), outline=ink_rgb, width=3)
        draw_minimal_label(d, (740, 520), "THE GREAT EMU WAR", bg_hex=EP002_PALETTE["archive_teal"], font_size=34)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 09 — THE FENCE
    # =======================================================================
    if sid in ("09A", "09B", "09C"):
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.10)
        d = ImageDraw.Draw(canvas, "RGBA")
        n_folders = (1 + int(u * 2.9)) if sid == "09A" else 3
        for fi in range(n_folders):
            fx = 745 + fi * 165
            d.rectangle([fx, 634, fx + 135, 672], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
            if sid == "09C" and u > (fi * 0.28 + 0.15):
                d.rectangle([fx + 22, 643, fx + 108, 663], outline=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=3)
        if sid == "09B":
            draw_minimal_label(d, (835, 555), "1934 · 1943 · 1948", bg_hex=EP002_PALETTE["charcoal"])
        off = render_ep002_human(
            "gov_official", height_px=455, facing=1, seated=True,
            prop="rubber_stamp" if sid == "09C" else "none",
            arm_angle=(44.0 + 16.0 * abs(math.sin(local_t * 5.0))) if sid == "09C" else 36.0,
            expression="composed",
        )
        _paste_grounded(canvas, off, 555, 850)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("09D", "09E"):
        plate = build_ep002_environment("wheatfield_barrier_fence")
        zm = 1.06 if sid == "09D" else 1.18
        canvas, _ = _cam_window(plate, dx=-30, dy=15, zoom=zm)
        farmer = render_ep002_human(
            "farmer", height_px=420 if sid == "09D" else 485, facing=1,
            torso_lean=12.0, prop="mallet",
            arm_angle=32.0 + 26.0 * abs(math.sin(local_t * 4.5)),
            expression="neutral",
        )
        _paste_grounded(canvas, farmer, 760, 1005 if sid == "09D" else 1045)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09F":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-80 + 160 * eu, dy=-10, zoom=1.01)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09G":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-20, dy=10, zoom=1.12)
        farmer = render_ep002_human(
            "farmer", height_px=445, facing=1,
            arm_angle=78.0 if u > 0.3 else 34.0, expression="relieved", head_tilt=-4.0,
        )
        _paste_grounded(canvas, farmer, 680, 1015)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09H":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=40, dy=10, zoom=1.08)
        # EMU_01 strolls up on the bushland side behind the sturdy fence; farmer stands in foreground
        emu = render_emu(
            height_px=340, facing=-1, is_emu01=True,
            pose_mode="walk" if u < 0.72 else "stand", stride_phase=local_t * 3.4,
        )
        _paste_grounded(canvas, emu, 1580 - 240 * min(1.0, u / 0.72), 855)
        farmer = render_ep002_human("farmer", height_px=430, facing=1, expression="neutral")
        _paste_grounded(canvas, farmer, 560, 1015)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("09I", "09J"):
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=15, dy=12, zoom=1.12)
        emu = render_emu(
            height_px=365, facing=-1, is_emu01=True, pose_mode="stand",
            head_tilt=7.0 if sid == "09I" else 4.0,
            lid_drop=_slow_blink(local_t, 0.6),
            pupil_dx=-1.5,
        )
        _paste_grounded(canvas, emu, 1310, 868)
        farmer = render_ep002_human(
            "farmer", height_px=445, facing=1,
            expression="composed" if sid == "09J" else "perplexed",
            pupil_dx=1.5, prop="account_book_closed",
        )
        _paste_grounded(canvas, farmer, 595, 1020)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 10 — THE EMU CONTINUES & PERMANENT OUTRO
    # =======================================================================
    if sid == "10A":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-30 + 60 * eu, dy=-5, zoom=1.04)
        emu = render_emu(height_px=435, facing=1, is_emu01=True, pose_mode="alert", lid_drop=_slow_blink(local_t, 1.4))
        _paste_grounded(canvas, emu, 960, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10B":
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.02)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rounded_rectangle([420, 135, 1500, 945], radius=14, fill=(*hex_to_rgb(EP002_PALETTE["parchment_card"]), 246), outline=ink_rgb, width=4)
        coa = render_australian_coat_of_arms(width_px=760)
        canvas.alpha_composite(coa, ((OUT_W - coa.width) // 2, (OUT_H - coa.height) // 2))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10C":
        plate = build_ep002_environment("bushland_nest")
        canvas, _ = _cam_window(plate, dx=0, dy=20, zoom=1.08)
        # Male emu settled low and protective over ground nest
        father = render_emu(
            height_px=360, facing=1, is_emu01=False, pose_mode="stand",
            head_tilt=4.0, lid_drop=_slow_blink(local_t, 1.2),
        )
        # Crop lower legs so father sits nestled snugly over the dark-green eggs
        fw, fh = father.size
        seated_father = father.crop((0, 0, fw, int(fh * 0.72)))
        canvas.alpha_composite(seated_father, (int(965 - fw * 0.5), int(910 - seated_father.height * 0.86)))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10D":
        plate = build_ep002_environment("bushland_nest")
        canvas, _ = _cam_window(plate, dx=20, dy=35, zoom=1.14)
        father = render_emu(height_px=430, facing=1, is_emu01=False, pose_mode="stand", head_tilt=12.0)
        _paste_grounded(canvas, father, 790, 995)
        for ci, (cx_off, ph0) in enumerate([(1065, 0.0), (1185, 1.6), (1295, 3.1)]):
            ch = render_emu_chick(height_px=125, facing=1 if ci != 1 else -1, stride_q=local_t * 4.0 + ph0)
            _paste_grounded(canvas, ch, cx_off + 18 * math.sin(local_t + ci), 990)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10E":
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-40 + 80 * eu, dy=10, zoom=1.04)
        father = render_emu(height_px=415, facing=1, is_emu01=False, pose_mode="walk", stride_phase=local_t * 3.0)
        base_x = 840 + 280 * u
        _paste_grounded(canvas, father, base_x, 985)
        for ci, lag in enumerate([165, 275, 380]):
            ch = render_emu_chick(height_px=118, facing=1, stride_q=local_t * 5.2 + ci * 1.1)
            _paste_grounded(canvas, ch, base_x - lag, 992 + (ci % 2) * 10)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10F":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-10, dy=5, zoom=1.06)
        farmer = render_ep002_human("farmer", height_px=415, facing=1, prop="account_book_closed", expression="neutral")
        _paste_grounded(canvas, farmer, 610, 1005)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10G":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=10, dy=0, zoom=1.04)
        emu_bg = render_emu(height_px=225, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 3.2)
        _paste_grounded(canvas, emu_bg, 1120 + 320 * u, 755)
        farmer = render_ep002_human("farmer", height_px=400, facing=1, prop="account_book_closed", pupil_dx=1.5)
        _paste_grounded(canvas, farmer, 610, 998)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10H":
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=20, dy=0, zoom=1.02)
        emu_bg = render_emu(height_px=210, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 3.0)
        _paste_grounded(canvas, emu_bg, 1440 + 180 * u, 748)
        nod = 6.0 * math.sin(math.pi * ((u - 0.35) / 0.25)) if 0.35 <= u <= 0.60 else 0.0
        farmer = render_ep002_human("farmer", height_px=390, facing=1, head_tilt=nod, prop="account_book_closed", expression="composed")
        _paste_grounded(canvas, farmer, 620, 995)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # PERMANENT REUSABLE PAPER ARCHIVE OUTRO & END-SCREEN (10I, 10J, 10K)
    # =======================================================================
    outro_shots = [s for s in shots if s["shot_id"] in ("10I", "10J", "10K")]
    f_o0 = outro_shots[0]["start_frame"]
    f_o1 = outro_shots[-1]["end_frame"]
    local_t_outro = max(0.0, (frame_idx - f_o0) / float(FPS))
    total_dur_outro = max(1.0, (f_o1 - f_o0) / float(FPS))
    outro_rgb = render_archive_outro_frame(local_t_outro, total_dur_outro, EP002_BRANDING_CONFIG)
    if local_t_outro < 0.45:
        outro_rgb = Image.blend(_last_frame_of_10h(), outro_rgb, _ease(local_t_outro / 0.45))
    return outro_rgb
