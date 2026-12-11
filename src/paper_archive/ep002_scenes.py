"""Archive Entry 002 — The Great Emu War of 1932 (V2 Cinematic Storybook Scene Renderer, 1080p24).

Implements all V2 Cinematic Composition & Entertainment Pass improvements:
- Balanced shot-scale distribution (~24% Wide / ~45% Medium / ~31% Close-up).
- Medium shots stage characters at 50–64% of frame height (540–690 px native vector rasterization).
- Close-up & detail shots stage readable 3/4 faces, eyebrows, hands, account books, stamps, and `EMU_01`
  reactions at 860–1220 px native vector scale (zero low-res raster magnification).
- 3-plane storybook depth using foreground framing overlays (`wheat_corners`, `wheat_bottom_dense`,
  `eucalyptus_canopy`, `office_desk_edge`, `fence_post_left`, `scrub_tussocks`) and over-the-shoulder staging.
- Sentence-synchronized visual comedy payoffs ('primarily interested in lunch', 'prepared to cooperate',
  'arrived with legs', 'No emu representative arrived', 'not authorized any such program').
- Native 24 FPS output (`0` optical-flow interpolation), stable cameras, and strict ethical compliance.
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
from .cinematography import build_foreground_frame_overlay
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
    render_emu_closeup_portrait,
    render_emu_legs_closeup,
    render_emu_wheat_head,
    render_ep002_human,
    render_period_truck,
    render_rabbit,
)
from .palette import hex_to_rgb, load_archive_font

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_W, OUT_H = 1920, 1080
FPS = 24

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
    """Crop a 1920x1080 window from a prescaled 2240x1260 storybook plate in O(1)."""
    z = round(max(1.0, min(1.52, zoom)), 3)
    key = (id(plate), z)
    entry = _PRESCALED_PLATES.get(key)
    if entry is None:
        if z == 1.0:
            scaled = plate
        else:
            sw = max(OUT_W, int(round(PLATE_W * z)))
            sh = max(OUT_H, int(round(PLATE_H * z)))
            scaled = plate.resize((sw, sh), Image.Resampling.BILINEAR)
        if len(_PRESCALED_PLATES) > 56:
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


def _alpha_paste_clipped(canvas: Image.Image, sprite: Image.Image, px: int, py: int) -> None:
    """Safely alpha-composite a sprite even when cropped off-screen (essential for chest-up close-ups & OTS)."""
    cw, ch = canvas.size
    sw, sh = sprite.size
    x0 = max(0, px)
    y0 = max(0, py)
    x1 = min(cw, px + sw)
    y1 = min(ch, py + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if x0 == px and y0 == py and x1 == px + sw and y1 == py + sh:
        canvas.alpha_composite(sprite, (px, py))
    else:
        sub = sprite.crop((x0 - px, y0 - py, x1 - px, y1 - py))
        canvas.alpha_composite(sub, (x0, y0))


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    """Place a vector cutout sprite so its feet/base contact `(foot_x, foot_y)` cleanly (clip-safe)."""
    sw, sh = sprite.size
    px = int(round(foot_x - sw * 0.50))
    py = int(round(foot_y - sh * 0.935))
    _alpha_paste_clipped(canvas, sprite, px, py)


def _paste_human_eye_line(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    eye_y: float = 365.0,
    seated: bool = False,
) -> None:
    """Place a human chest-up close-up so the eyes sit on the upper-third eye line (`eye_y ~ 350-420`)."""
    sw, sh = sprite.size
    eye_frac = 0.362 if seated else 0.318
    px = int(round(cx - sw * 0.50))
    py = int(round(eye_y - sh * eye_frac))
    _alpha_paste_clipped(canvas, sprite, px, py)


def _paste_emu_closeup(
    canvas: Image.Image,
    sprite: Image.Image,
    head_cx: float,
    eye_y: float = 390.0,
) -> None:
    """Place a `render_emu_closeup_portrait` sprite so EMU_01's amber eyes sit cleanly at `(head_cx, eye_y)`."""
    sw, sh = sprite.size
    px = int(round(head_cx - sw * 0.50))
    py = int(round(eye_y - sh * 0.305))
    _alpha_paste_clipped(canvas, sprite, px, py)


def _slow_blink(local_t: float, trigger_sec: float = 0.85, dur: float = 0.36) -> float:
    if trigger_sec <= local_t <= trigger_sec + dur:
        u = (local_t - trigger_sec) / dur
        return 8.5 * math.sin(math.pi * u)
    return 0.0


def _draw_archival_paper_stack(
    d: ImageDraw.ImageDraw,
    cx: int,
    base_y: int,
    count: int,
    width: int = 240,
) -> None:
    ink = hex_to_rgb(EP002_PALETTE["ink"])
    parch = hex_to_rgb(EP002_PALETTE["parchment_card"])
    teal = hex_to_rgb(EP002_PALETTE["archive_teal"])
    crimson = hex_to_rgb(EP002_PALETTE["stamp_crimson"])
    for i in range(count):
        off_x = ((i * 7) % 15) - 7
        y = base_y - i * 14
        d.rectangle([cx - width // 2 + off_x, y - 15, cx + width // 2 + off_x, y], fill=parch, outline=ink, width=2)
        if i % 3 == 0:
            d.line([(cx - width // 2 + 16 + off_x, y - 7), (cx + width // 2 - 18 + off_x, y - 7)], fill=teal, width=2)
        elif i % 4 == 1:
            d.line([(cx - 18 + off_x, y - 15), (cx - 18 + off_x, y)], fill=crimson, width=3)


@lru_cache(maxsize=1)
def _first_frame_of_02a() -> Image.Image:
    plate = build_ep002_environment("farmhouse_active")
    canvas, _ = _cam_window(plate, dx=-40, dy=10, zoom=1.02)
    spr = render_ep002_human("farmer", height_px=430, facing=1, prop="suitcase", expression="neutral")
    _paste_grounded(canvas, spr, 560, 995)
    canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
    d = ImageDraw.Draw(canvas, "RGBA")
    draw_minimal_label(d, (54, 48), "WESTERN AUSTRALIA")
    canvas.alpha_composite(ep002_frame_chrome())
    return canvas.convert("RGB")


@lru_cache(maxsize=1)
def _last_frame_of_10h() -> Image.Image:
    plate = build_ep002_environment("wheatfield_barrier_fence")
    canvas, _ = _cam_window(plate, dx=20, dy=-15, zoom=1.28)
    emu = render_emu_closeup_portrait(height_px=760, facing=-1, is_emu01=True, wheat_in_beak=False, pupil_dx=-1.2)
    _paste_emu_closeup(canvas, emu, 1410, eye_y=415)
    farmer = render_ep002_human("farmer", height_px=1080, facing=1, view_angle="three_quarter", prop="account_book_closed", arm_angle=42.0, expression="composed")
    _paste_human_eye_line(canvas, farmer, 490, eye_y=405)
    canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
    canvas.alpha_composite(ep002_frame_chrome())
    return canvas.convert("RGB")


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
        # WIDE ESTABLISHING: 3-plane golden Wheatbelt vista with foreground wheat framing
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-45 + 40 * eu, dy=8, zoom=1.02)
        farmer = render_ep002_human(
            "farmer", height_px=420, facing=1, torso_lean=4.0,
            arm_angle=34.0 + 5.0 * math.sin(local_t * 1.8), expression="neutral",
            shoulder_lift=1.5 * math.sin(local_t * 1.8),
        )
        _paste_grounded(canvas, farmer, 580 + 24 * eu, 995)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01B":
        # MEDIUM CHARACTER (58% height): Farmer in foreground left; EMU_01 rises silently behind his shoulder!
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=35, dy=20, zoom=1.18)
        rise = _ease(min(1.0, max(0.0, (u - 0.12) / 0.50)))
        emu_h = render_emu_wheat_head(
            height_px=340, facing=-1, is_emu01=True, view_angle="three_quarter",
            head_tilt=-5.0 + 7.0 * rise, pupil_dx=-1.5, lid_drop=_slow_blink(local_t, 1.5),
        )
        _paste_grounded(canvas, emu_h, 1320, 885 - 185 * rise)
        farmer = render_ep002_human(
            "farmer", height_px=625, facing=1, expression="neutral",
            prop="account_book_open", arm_angle=44.0, pupil_dx=1.0,
            lid_drop=_slow_blink(local_t, 0.9),
        )
        _paste_grounded(canvas, farmer, 560, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01C":
        # WIDE COMEDY REVEAL: 7 staggered emu heads rising across the golden wheat sea
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=20 + 25 * eu, dy=4, zoom=1.05)
        pop_specs = [
            (1260, 685, 255, -1, True, 0.00),
            (890, 675, 225, 1, False, 0.10),
            (1545, 695, 240, -1, False, 0.20),
            (1070, 645, 205, -1, False, 0.32),
            (1725, 670, 218, -1, False, 0.44),
            (745, 662, 210, 1, False, 0.55),
            (1410, 642, 198, 1, False, 0.65),
        ]
        for wx, wy, hh, fac, is01, delay in pop_specs:
            ru = _ease(min(1.0, max(0.0, (u - delay) / 0.24)))
            if ru > 0.02:
                eh = render_emu_wheat_head(height_px=hh, facing=fac, is_emu01=is01, head_tilt=(wx % 7) - 3)
                _paste_grounded(canvas, eh, wx, wy + (1.0 - ru) * 155)
        farmer = render_ep002_human("farmer", height_px=455, facing=1, expression="concerned", head_tilt=-5.0, pupil_dx=1.8)
        _paste_grounded(canvas, farmer, 385, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01D":
        # CLOSE-UP REACTION: Chest-up 3/4 portrait of Farmer's furrowed brows & distressed account book on upper-third eye line
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-180, dy=-25, zoom=1.34)
        # Subtle distant emu head behind his shoulder in mid-ground wheat
        _paste_grounded(canvas, render_emu_wheat_head(height_px=265, facing=-1, is_emu01=True), 1440, 745)
        farmer = render_ep002_human(
            "farmer", height_px=1160, facing=1, view_angle="three_quarter",
            expression="concerned", head_tilt=-4.0 * eu, pupil_dx=1.8,
            prop="account_book_open", arm_angle=48.0, lid_drop=_slow_blink(local_t, 1.1),
            shoulder_lift=2.5 * eu,
        )
        _paste_human_eye_line(canvas, farmer, 690, eye_y=368)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01F":
        # CLOSE-UP VISUAL COMEDY PAYOFF ("They were primarily interested in lunch."):
        # Tight high-detail 3/4 portrait of EMU_01 calmly eating golden wheat sprig & giving a deadpan slow blink!
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=160, dy=-15, zoom=1.34)
        munch_tilt = 5.5 * math.sin(local_t * 6.5) if u < 0.58 else -2.0
        emu_cu = render_emu_closeup_portrait(
            height_px=830, facing=-1, is_emu01=True,
            wheat_in_beak=True, head_tilt=munch_tilt,
            pupil_dx=-1.0, lid_drop=_slow_blink(local_t, 1.25, dur=0.45),
        )
        _paste_emu_closeup(canvas, emu_cu, 1040, eye_y=395)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01E":
        # MEDIUM CHARACTER (55% height): Bookshelf-lined 1932 government office (seated cleanly above desktop y=678)
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-35, dy=-35, zoom=1.18)
        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_archival_paper_stack(d, 1035, 676, 7, width=235)
        off = render_ep002_human(
            "gov_official", height_px=595, facing=1, seated=True, view_angle="three_quarter",
            expression="perplexed" if u > 0.42 else "composed",
            arm_angle=52.0, prop="newspaper", pupil_dx=1.4,
            lid_drop=_slow_blink(local_t, 1.3),
        )
        _paste_grounded(canvas, off, 595, 922)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01E2":
        # DETAIL CLOSE-UP: Official's 3/4 face & hand placing dossier onto towering stack beside inkwell & banker's lamp
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=65, dy=15, zoom=1.38)
        d = ImageDraw.Draw(canvas, "RGBA")
        placed = u > 0.38
        _draw_archival_paper_stack(d, 1020, 648, 9 + (1 if placed else 0), width=300)
        off = render_ep002_human(
            "gov_official", height_px=1140, facing=1, seated=True, view_angle="three_quarter",
            expression="exasperated", arm_angle=56.0 if not placed else 36.0,
            prop="account_book_closed" if not placed else "none",
        )
        _paste_human_eye_line(canvas, off, 490, eye_y=415, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid in ("01G", "01H"):
        seg_shots = [s for s in shots if s["shot_id"] in ("01G", "01H")]
        f0 = seg_shots[0]["start_frame"]
        f1 = seg_shots[-1]["end_frame"]
        u_intro = min(1.0, max(0.0, (frame_idx - f0) / float(max(1, f1 - f0 - 1))))
        return render_archive_intro_frame(u_intro, EP002_BRANDING_CONFIG, transition_target_rgb=_first_frame_of_02a())

    # =======================================================================
    # SEGMENT 02 — A FARMER'S PROBLEM
    # =======================================================================
    if sid == "02A":
        # WIDE ESTABLISHING: Veteran arrives at detailed WA weatherboard farmhouse with windmill & split-rail fence
        plate = build_ep002_environment("farmhouse_active")
        canvas, _ = _cam_window(plate, dx=-40 + 36 * eu, dy=10, zoom=1.02)
        farmer = render_ep002_human(
            "farmer", height_px=435, facing=1,
            walk_phase=local_t * 3.2 if u < 0.75 else 0.0,
            prop="suitcase", expression="neutral",
        )
        _paste_grounded(canvas, farmer, 520 + 210 * min(1.0, u / 0.75), 998)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (54, 48), "WESTERN AUSTRALIA")
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02B":
        # MEDIUM CHARACTER (56% height): Sowing & tending wheat with foreground wheat framing
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-45 + 50 * eu, dy=28, zoom=1.18)
        farmer = render_ep002_human(
            "farmer", height_px=605, facing=1, walk_phase=local_t * 2.6,
            torso_lean=10.0, arm_angle=48.0 + 15.0 * math.sin(local_t * 3.2),
            expression="neutral", shoulder_lift=2.0 * math.sin(local_t * 3.2),
        )
        _paste_grounded(canvas, farmer, 720 + 165 * eu, 1135)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02C":
        # MEDIUM CHARACTER (60% height): Physical labor hauling galvanized water bucket past farmyard tools
        plate = build_ep002_environment("farmhouse_active")
        canvas, _ = _cam_window(plate, dx=85, dy=35, zoom=1.22)
        farmer = render_ep002_human(
            "farmer", height_px=645, facing=-1, walk_phase=local_t * 2.5,
            torso_lean=9.0, prop="bucket", expression="concerned",
            shoulder_lift=-2.0, lid_drop=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, farmer, 1165 - 155 * eu, 1165)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02D":
        # WIDE DROUGHT VISTA: Solitary cloud drifts past dry eucalyptus ridge & windmill without dropping rain
        plate = build_ep002_environment("farmhouse_drought")
        canvas, _ = _cam_window(plate, dx=-65 + 130 * u, dy=-18, zoom=1.02)
        farmer = render_ep002_human("farmer", height_px=390, facing=1, head_tilt=-14.0, expression="concerned")
        _paste_grounded(canvas, farmer, 790, 995)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02G":
        # WIDE ABANDONED FARMSTEAD: Crooked gate & boarded windows
        plate = build_ep002_environment("farmhouse_abandoned")
        canvas, _ = _cam_window(plate, dx=-35 + 70 * eu, dy=0, zoom=1.02)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02H":
        # MEDIUM CHARACTER (58% height): Walking beside tall ripe golden wheat with cautious optimism
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-20 + 40 * eu, dy=22, zoom=1.20)
        farmer = render_ep002_human(
            "farmer", height_px=625, facing=1, walk_phase=local_t * 2.1,
            expression="relieved", arm_angle=38.0 + 6.0 * math.sin(local_t * 2.2),
            lid_drop=_slow_blink(local_t, 1.2),
        )
        _paste_grounded(canvas, farmer, 760 + 115 * eu, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02E":
        # CLOSE-UP KITCHEN ACCOUNT BOOK: Tight lamplit 3/4 portrait of farmer studying red-ink expenses above kitchen table
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=-95, dy=18, zoom=1.36)
        farmer = render_ep002_human(
            "farmer", height_px=1120, facing=1, seated=True, view_angle="three_quarter",
            torso_lean=7.0, head_tilt=7.0, arm_angle=52.0,
            prop="account_book_open", expression="concerned",
            lid_drop=_slow_blink(local_t, 0.9),
        )
        _paste_human_eye_line(canvas, farmer, 620, eye_y=410, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02F":
        # MEDIUM FURNISHED KITCHEN TWO-SHOT (55% height): Seated cleanly above y=719 kitchen table as Partner brings dinner
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=15, dy=-30, zoom=1.18)
        closed = u > 0.55
        farmer = render_ep002_human(
            "farmer", height_px=585, facing=1, seated=True, view_angle="three_quarter",
            torso_lean=4.0, head_tilt=-3.0 if u > 0.42 else 7.0,
            arm_angle=48.0, prop="account_book_closed" if closed else "account_book_open",
            expression="concerned",
        )
        _paste_grounded(canvas, farmer, 595, 938)
        partner = render_ep002_human(
            "farmer_partner", height_px=580, facing=-1, view_angle="three_quarter",
            walk_phase=local_t * 2.2 if u < 0.42 else 0.0,
            arm_angle=50.0 if u < 0.52 else 24.0,
            prop="dinner_plate" if u < 0.52 else "none",
            expression="concerned",
        )
        _paste_grounded(canvas, partner, 1215 - 115 * min(1.0, u / 0.42), 935)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02I":
        # WIDE FOREGROUND-TO-BACKGROUND DEPTH REVEAL: Farmer foreground left, EMU_01 appears atop red-earth rise
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=65, dy=-8, zoom=1.05)
        emu = render_emu(height_px=285, facing=-1, is_emu01=True, pose_mode="alert", head_tilt=-3.0)
        _paste_grounded(canvas, emu, 1510, 775)
        farmer = render_ep002_human("farmer", height_px=475, facing=1, expression="perplexed", pupil_dx=1.8)
        _paste_grounded(canvas, farmer, 455, 1055)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02J":
        # MEDIUM CONFRONTATION TWO-SHOT (60% height): Farmer left, EMU_01 right eyeing golden crop
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=25, dy=25, zoom=1.22)
        farmer = render_ep002_human(
            "farmer", height_px=645, facing=1, view_angle="three_quarter",
            expression="perplexed", pupil_dx=2.0, head_tilt=-4.0,
        )
        _paste_grounded(canvas, farmer, 470, 1175)
        emu = render_emu(
            height_px=615, facing=-1, is_emu01=True, pose_mode="stand", view_angle="three_quarter",
            pupil_dx=-1.5, lid_drop=_slow_blink(local_t, 0.7),
        )
        _paste_grounded(canvas, emu, 1410, 1155)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02K":
        # CLOSE-UP COMEDIC PAYOFF: EMU_01 munching golden wheat right opposite exasperated chest-up 3/4 farmer!
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=55, dy=-10, zoom=1.30)
        farmer = render_ep002_human(
            "farmer", height_px=1080, facing=1, view_angle="three_quarter",
            expression="exasperated", prop="account_book_open", arm_angle=46.0,
            pupil_dx=2.0, shoulder_lift=-2.0,
        )
        _paste_human_eye_line(canvas, farmer, 455, eye_y=395)
        emu = render_emu_closeup_portrait(
            height_px=770, facing=-1, is_emu01=True, wheat_in_beak=True,
            head_tilt=6.0 * math.sin(local_t * 5.8),
        )
        _paste_emu_closeup(canvas, emu, 1345, eye_y=415)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 03 — AN UNINVITED CUSTOMER
    # =======================================================================
    if sid == "03A":
        # MEDIUM SCALE COMPARISON (62% height): ~2m EMU_01 towering eye-to-hat beside perplexed 3/4 farmer
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=0, dy=25, zoom=1.20)
        farmer = render_ep002_human(
            "farmer", height_px=635, facing=1, view_angle="three_quarter",
            expression="perplexed", head_tilt=-7.0, pupil_dx=2.0,
        )
        _paste_grounded(canvas, farmer, 640, 1125)
        emu = render_emu(
            height_px=675, facing=-1, is_emu01=True, pose_mode="alert", view_angle="three_quarter",
            lid_drop=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, emu, 1235, 1125)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03B":
        # LOW-ANGLE MEDIUM TRACKING SPRINT (56% height): Smooth 50 km/h · 31 mph stride
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-95 + 190 * u, dy=28, zoom=1.16)
        emu = render_emu(
            height_px=595, facing=1, is_emu01=True, pose_mode="run", stride_phase=local_t * 11.8,
        )
        _paste_grounded(canvas, emu, 420 + 1080 * u, 1085)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (54, 48), "50 km/h · 31 mph", bg_hex=EP002_PALETTE["archive_teal"], font_size=28)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03C":
        # WIDE CARTOGRAPHIC CUTAWAY: WA migration arrows converging on Campion
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=-110 + 40 * eu, dy=65, zoom=1.15)
        d = ImageDraw.Draw(canvas, "RGBA")
        for k in range(3):
            y_off = k * 28 - 28
            x_s, y_s = 865, 555 + y_off
            x_e, y_e = 655, 675 + y_off
            xm = int(x_s + (x_e - x_s) * eu)
            ym = int(y_s + (y_e - y_s) * eu)
            d.line([(x_s, y_s), (xm, ym)], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=6)
        draw_minimal_label(d, (540, 718), "CAMPION", bg_hex=EP002_PALETTE["stamp_crimson"])
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03D":
        # WIDE FLOCK INCURSION: 5 unsynchronized emus striding into 3-tier golden wheat
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=-30 + 60 * eu, dy=8, zoom=1.05)
        flock = [
            (380, 995, 415, 0, True, 3.1, 0.0, "walk"),
            (720, 945, 365, 1, False, 2.5, 1.4, "walk"),
            (1055, 1005, 395, 2, False, 2.8, 2.7, "peck"),
            (1375, 920, 340, 0, False, 2.3, 0.8, "walk"),
            (1645, 965, 375, 1, False, 3.0, 2.1, "alert"),
        ]
        for bx, by, hh, var, is01, spd, ph0, pmode in flock:
            em = render_emu(height_px=hh, facing=1, is_emu01=is01, pose_mode=pmode, stride_phase=local_t * spd + ph0, plumage_variant=var)
            drift = 115 * u if pmode == "walk" else 0
            _paste_grounded(canvas, em, bx + drift, by)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03E":
        # MEDIUM DAMAGED FENCE: Broken wire gap & trampled wheat as EMU_01 walks deeper into crop
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=15, dy=35, zoom=1.22)
        emu_away = render_emu(height_px=495, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 3.1, wheat_in_beak=True)
        _paste_grounded(canvas, emu_away, 1340 + 145 * u, 965)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03F":
        # GROUND-LEVEL CLOSE-UP AT BROKEN FENCE WIRE: First rabbit pauses, twitches ears, and hops in!
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=25, dy=115, zoom=1.46)
        hopping = u > 0.52
        hu = max(0.0, (u - 0.52) / 0.48)
        ear_t = 13.0 * math.sin(local_t * 5.5) if not hopping else -9.0
        rab1 = render_rabbit(height_px=245, facing=1, pose="hop" if (hopping and hu < 0.72) else "pause", ear_tilt=ear_t)
        rx = 740 + 360 * _ease(hu)
        ry = 1015 - (46 * math.sin(math.pi * min(1.0, hu / 0.72)) if hopping and hu < 0.72 else 0)
        _paste_grounded(canvas, rab1, rx, ry)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03G":
        # LOW-ANGLE MEDIUM ("customer referral program"): Rabbits #2 and #3 hop briskly single-file through gap!
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=30, dy=85, zoom=1.32)
        rab1 = render_rabbit(height_px=195, facing=1, pose="pause", ear_tilt=5.0)
        _paste_grounded(canvas, rab1, 1365, 975)
        rab2 = render_rabbit(height_px=205, facing=1, pose="hop" if 0.12 < u < 0.68 else "pause")
        _paste_grounded(canvas, rab2, 740 + 380 * eu, 1005 - (40 * math.sin(math.pi * ((u - 0.12) / 0.56)) if 0.12 < u < 0.68 else 0))
        if u > 0.36:
            su3 = (u - 0.36) / 0.64
            rab3 = render_rabbit(height_px=195, facing=1, pose="hop" if su3 < 0.75 else "pause")
            _paste_grounded(canvas, rab3, 520 + 360 * _ease(su3), 1020 - (34 * math.sin(math.pi * min(1.0, su3 / 0.75)) if su3 < 0.75 else 0))
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03H":
        # CLOSE-UP COMEDIC PAYOFF ("The farmer had not authorized any such program."):
        # Large chest-up exasperated 3/4 farmer on left third watching another bold rabbit hop through the fence gap!
        plate = build_ep002_environment("wheatfield_fence_gap")
        canvas, _ = _cam_window(plate, dx=35, dy=55, zoom=1.28)
        # EMU_01 lurking casually behind fence on far right
        emu_bg = render_emu(height_px=470, facing=-1, is_emu01=True, pose_mode="stand", view_angle="three_quarter", lid_drop=_slow_blink(local_t, 1.3))
        _paste_grounded(canvas, emu_bg, 1595, 975)
        # Another bold rabbit hopping right through the broken fence gap in full view!
        rab_late = render_rabbit(
            height_px=245, facing=1,
            pose="hop" if 0.15 < u < 0.75 else "pause",
            ear_tilt=10.0 * math.sin(local_t * 5.0),
        )
        hop_arc = 44 * abs(math.sin(local_t * 5.8)) if 0.15 < u < 0.75 else 0
        _paste_grounded(canvas, rab_late, 860 + 490 * eu, 985 - hop_arc)
        # Foreground close-up exasperated 3/4 farmer (eye_y=390 so his face & open account book fill left third!)
        shut_book = u > 0.72
        farmer = render_ep002_human(
            "farmer", height_px=1090, facing=1, view_angle="three_quarter",
            expression="exasperated", head_tilt=5.0,
            pupil_dx=2.2 if u > 0.22 else 0.5,
            prop="account_book_closed" if shut_book else "account_book_open",
            arm_angle=48.0, lid_drop=_slow_blink(local_t, 0.95),
        )
        _paste_human_eye_line(canvas, farmer, 425, eye_y=390)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 04 — THE GOVERNMENT RECEIVES A REQUEST
    # =======================================================================
    if sid == "04A":
        # MEDIUM 3-CHARACTER GROUP (56% height): Veteran settlers conferring outside Settlers' Hall
        plate = build_ep002_environment("settlers_hall")
        canvas, _ = _cam_window(plate, dx=0, dy=35, zoom=1.18)
        f1 = render_ep002_human("farmer", height_px=605, facing=1, view_angle="three_quarter", prop="account_book_closed", arm_angle=44.0, expression="concerned")
        f2 = render_ep002_human("citizen", height_px=590, facing=-1, view_angle="three_quarter", arm_angle=34.0 + 9.0 * math.sin(local_t * 2.4), expression="concerned")
        f3 = render_ep002_human("farmer", height_px=575, facing=-1, view_angle="profile", expression="perplexed", head_tilt=-4.0)
        _paste_grounded(canvas, f1, 560, 1140)
        _paste_grounded(canvas, f2, 1035, 1135)
        _paste_grounded(canvas, f3, 1390, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04B":
        # CLOSE-UP FARMER APPEAL: Chest-up 3/4 portrait over flattened golden wheat
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-95, dy=-15, zoom=1.32)
        f1 = render_ep002_human(
            "farmer", height_px=1140, facing=1, view_angle="three_quarter",
            prop="account_book_open", arm_angle=56.0 + 5.0 * math.sin(local_t * 2.2),
            expression="concerned", head_tilt=-3.0, lid_drop=_slow_blink(local_t, 1.0),
        )
        _paste_human_eye_line(canvas, f1, 690, eye_y=375)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04C":
        # WIDE ARCHIVAL POSTAL CUTAWAY: Petition traveling from WA to Canberra
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=0, dy=15, zoom=1.03)
        d = ImageDraw.Draw(canvas, "RGBA")
        x0, y0 = 560, 725
        x1, y1 = 1450, 795
        xm = int(x0 + (x1 - x0) * eu)
        ym = int(y0 + (y1 - y0) * eu - 82 * math.sin(math.pi * eu))
        d.line([(x0, y0), (xm, ym)], fill=hex_to_rgb(EP002_PALETTE["archive_teal"]), width=6)
        d.rectangle([xm - 44, ym - 28, xm + 44, ym + 28], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        d.line([(xm - 44, ym - 28), (xm, ym + 5), (xm + 44, ym - 28)], fill=ink_rgb, width=2)
        d.ellipse([xm - 7, ym - 3, xm + 7, ym + 11], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04D":
        # MEDIUM BOOKSHELF-LINED OFFICE (55% height): Official reading dispatch cleanly above desktop
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-25, dy=-35, zoom=1.18)
        off = render_ep002_human(
            "gov_official", height_px=595, facing=1, seated=True, view_angle="three_quarter",
            prop="newspaper", arm_angle=52.0, expression="composed",
            head_tilt=3.0 * math.sin(local_t * 1.5), lid_drop=_slow_blink(local_t, 1.2),
        )
        _paste_grounded(canvas, off, 595, 922)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04E":
        # TIGHT CLOSE-UP: Official's 3/4 face & fountain pen hovering thoughtfully above neat dossier on desktop
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-45, dy=15, zoom=1.38)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rectangle([760, 628, 1140, 672], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        off = render_ep002_human(
            "gov_official", height_px=1140, facing=1, seated=True, view_angle="three_quarter",
            prop="fountain_pen", arm_angle=54.0 + 4.0 * math.sin(local_t * 3.5),
            expression="perplexed", pupil_dx=1.5,
        )
        _paste_human_eye_line(canvas, off, 560, eye_y=415, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04F":
        # TWO-PART COMEDY PART 1 ("The paperwork... was presumably prepared to cooperate"):
        # Medium-close official seated above mahogany desk confidently stamping dossier on top of blotter!
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-25, dy=-35, zoom=1.22)
        d = ImageDraw.Draw(canvas, "RGBA")
        stamped = u > 0.42
        press = 18.0 if 0.30 <= u <= 0.52 else 0.0
        d.rectangle([725, 650, 1025, 686], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        if stamped:
            d.rectangle([795, 657, 940, 680], outline=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=4)
        off = render_ep002_human(
            "gov_official", height_px=635, facing=1, seated=True, view_angle="three_quarter",
            prop="rubber_stamp", arm_angle=46.0 + press,
            expression="relieved" if stamped else "composed",
            head_tilt=4.0 if stamped else 0.0,
        )
        _paste_grounded(canvas, off, 615, 938)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04F2":
        # TWO-PART COMEDY PART 2 ("...unlike the emus..."):
        # Smash-cut tight 3/4 vector close-up of EMU_01's completely indifferent face & slow blink!
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=145, dy=-20, zoom=1.36)
        emu_cu = render_emu_closeup_portrait(
            height_px=850, facing=-1, is_emu01=True,
            wheat_in_beak=True, head_tilt=3.5,
            pupil_dx=-1.2, lid_drop=1.5 + _slow_blink(local_t, 0.45, dur=0.42),
        )
        _paste_emu_closeup(canvas, emu_cu, 1020, eye_y=390)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04G":
        # WIDE ESTABLISHING: Detailed 1932 steam locomotive pulling into Campion weatherboard station
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=-65 + 65 * eu, dy=0, zoom=1.02)
        d = ImageDraw.Draw(canvas, "RGBA")
        for p_i in range(4):
            px = int(805 - p_i * 55 - local_t * 28)
            py = int(420 - p_i * 32 - local_t * 14)
            r = 26 + p_i * 12
            d.ellipse([px - r, py - r, px + r, py + r], fill=(246, 239, 224, 180), outline=(*ink_rgb, 145), width=2)
        draw_minimal_label(d, (54, 48), "CAMPION, NOV 1932")
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04H":
        # MEDIUM PLATFORM GREETING (58% height): Composed Major Meredith & perplexed Junior Soldier meet relieved Farmer
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=95, dy=25, zoom=1.20)
        # Tiny silent EMU_01 watching from far ridge!
        _paste_grounded(canvas, render_emu(height_px=145, facing=-1, is_emu01=True, pose_mode="alert"), 1765, 535)
        soldier = render_ep002_human(
            "junior_soldier", height_px=605, facing=1, view_angle="three_quarter",
            torso_lean=5.0, expression="perplexed", pupil_dx=-1.8 if u > 0.45 else 1.5,
            head_tilt=-4.0 if u > 0.45 else 1.0,
        )
        meredith = render_ep002_human(
            "major_meredith", height_px=625, facing=1, view_angle="three_quarter",
            prop="clipboard", arm_angle=42.0, expression="composed",
        )
        farmer = render_ep002_human(
            "farmer", height_px=615, facing=-1, view_angle="three_quarter",
            arm_angle=48.0 + 6.0 * math.sin(local_t * 2.5), expression="relieved",
        )
        _paste_grounded(canvas, soldier, 515, 1140)
        _paste_grounded(canvas, meredith, 875, 1145)
        _paste_grounded(canvas, farmer, 1385, 1145)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 05 — THE BIRDS ARE INCONVENIENT
    # =======================================================================
    if sid == "05A":
        # WIDE OUTBACK SCRUBLAND: Framed by overhanging gnarled eucalyptus branch
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-75 + 150 * eu, dy=-10, zoom=1.02)
        for bx, by, hh in [(920, 765, 175), (1260, 748, 160), (1545, 775, 180)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=1, is_emu01=(bx == 920), pose_mode="stand"), bx, by)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05C":
        # TIGHT ALERT CLOSE-UP: EMU_01 snaps head up above saltbush and tilts head 8 degrees
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=95, dy=-15, zoom=1.34)
        emu_cu = render_emu_closeup_portrait(
            height_px=810, facing=-1, is_emu01=True,
            wheat_in_beak=False,
            head_tilt=8.0 * _ease(max(0.0, (u - 0.25) / 0.5)),
            pupil_dx=-2.0, lid_drop=_slow_blink(local_t, 1.0),
        )
        _paste_emu_closeup(canvas, emu_cu, 1020, eye_y=395)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05D":
        # WIDE WILDLIFE SCATTER: Five emus dispersing naturally in varied directions
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.04)
        scatter = [
            (960, 910, 1, 740, -45, 360, True, 11.2),
            (860, 855, -1, -700, -35, 315, False, 10.4),
            (1090, 965, 1, 820, 35, 390, False, 11.8),
            (1180, 825, 1, 640, -70, 290, False, 9.8),
            (770, 935, -1, -660, 40, 345, False, 10.9),
        ]
        for x0, y0, fac, dx_tot, dy_tot, hh, is01, spd in scatter:
            em = render_emu(height_px=hh, facing=fac, is_emu01=is01, pose_mode="run", stride_phase=local_t * spd)
            _paste_grounded(canvas, em, x0 + dx_tot * u, y0 + dy_tot * u)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05F":
        # MEDIUM BOUNCING 1932 UTILITY TRUCK: Soldiers jostled in cab/bed over deep outback ruts
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-60 + 120 * u, dy=35, zoom=1.18)
        bounce = 14.0 * abs(math.sin(local_t * 9.8))
        trk = render_period_truck(width_px=690, facing=1)
        _paste_grounded(canvas, trk, 580 + 620 * u, 1055 - bounce)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05B":
        # MEDIUM TWO-SHOT (58% height): Meredith checks clipboard calmly while Junior Soldier squints at empty plain
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-45, dy=25, zoom=1.22)
        soldier = render_ep002_human(
            "junior_soldier", height_px=615, facing=1, view_angle="three_quarter",
            torso_lean=8.0, head_tilt=-5.0, expression="perplexed", pupil_dx=2.0,
        )
        meredith = render_ep002_human(
            "major_meredith", height_px=635, facing=1, view_angle="three_quarter",
            prop="clipboard", arm_angle=44.0, expression="composed",
            lid_drop=_slow_blink(local_t, 1.4),
        )
        _paste_grounded(canvas, soldier, 560, 1155)
        _paste_grounded(canvas, meredith, 985, 1155)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05E":
        # CLOSE-UP REACTION ("They could simply leave."): Junior Soldier shoots sideways glance toward Meredith
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=30, dy=-15, zoom=1.35)
        side_glance = u > 0.36
        mer_edge = render_ep002_human("major_meredith", height_px=1140, facing=1, view_angle="profile", prop="clipboard", expression="composed")
        _paste_human_eye_line(canvas, mer_edge, 235, eye_y=375)
        soldier = render_ep002_human(
            "junior_soldier", height_px=1140, facing=1, view_angle="three_quarter",
            torso_lean=4.0, expression="perplexed",
            pupil_dx=-2.2 if side_glance else 1.8,
            head_tilt=-5.0 if side_glance else 2.0,
            lid_drop=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, soldier, 1020, eye_y=380)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05H":
        # MEDIUM PRESSROOM (58% height): Newspaper editor inspecting "tactical emu" dispatches beside geared press
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=95, dy=22, zoom=1.18)
        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_archival_paper_stack(d, 1190, 648, 5 + int(u * 5), width=260)
        ed = render_ep002_human(
            "editor", height_px=625, facing=-1, view_angle="three_quarter",
            prop="newspaper", arm_angle=48.0, expression="perplexed", head_tilt=-4.0,
        )
        _paste_grounded(canvas, ed, 1525, 1140)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05I":
        # CLOSE-UP EMU PHILOSOPHY ("Find food. Avoid threats. Continue being an emu.")
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=40, dy=-10, zoom=1.32)
        emu_cu = render_emu_closeup_portrait(
            height_px=820, facing=1, is_emu01=True,
            wheat_in_beak=(u >= 0.30),
            head_tilt=7.0 * math.sin(local_t * 3.5) if u < 0.45 else -2.0,
            lid_drop=_slow_blink(local_t, 1.35),
        )
        _paste_emu_closeup(canvas, emu_cu, 920, eye_y=395)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05I2":
        # LOW-ANGLE MEDIUM ("The humans had arrived with considerable institutional confidence.")
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-60, dy=20, zoom=1.24)
        meredith = render_ep002_human(
            "major_meredith", height_px=680, facing=1, view_angle="three_quarter",
            prop="clipboard", arm_angle=40.0, expression="composed", head_tilt=-3.0,
        )
        soldier = render_ep002_human(
            "junior_soldier", height_px=645, facing=1, view_angle="three_quarter",
            expression="perplexed", pupil_dx=-1.5,
        )
        _paste_grounded(canvas, soldier, 540, 1190)
        _paste_grounded(canvas, meredith, 980, 1195)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05J":
        # DETAIL CLOSE-UP PART 1 ("The birds had arrived with legs."):
        # High-detail vector close-up of EMU_01's scaly legs & three clawed toes flexing and pushing off!
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=40, dy=155, zoom=1.46)
        legs = render_emu_legs_closeup(height_px=1010, step_q=u * math.pi * 1.15)
        _alpha_paste_clipped(canvas, legs, 540 + int(110 * eu), -28)
        # Soft translucent red-earth dust wisps kicked up on push-off (no hard outlines)
        if u > 0.32:
            d = ImageDraw.Draw(canvas, "RGBA")
            for pi_d in range(3):
                rx = int(34 + pi_d * 18 + (u - 0.32) * 45)
                ry = int(16 + pi_d * 9 + (u - 0.32) * 20)
                dx_p = int(785 - pi_d * 58 - (u - 0.32) * 95)
                dy_p = int(895 - pi_d * 14 - (u - 0.32) * 22)
                d.ellipse([dx_p - rx, dy_p - ry, dx_p + rx, dy_p + ry], fill=(214, 172, 136, 72))
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05K":
        # OVER-THE-SHOULDER MEDIUM PART 2: Perplexed Junior Soldier in foreground watches EMU_01 stride briskly away!
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=45, dy=20, zoom=1.18)
        emu = render_emu(height_px=540, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 4.8)
        _paste_grounded(canvas, emu, 880 + 680 * eu, 1060)
        soldier = render_ep002_human(
            "junior_soldier", height_px=760, facing=1, view_angle="three_quarter",
            expression="perplexed", torso_lean=5.0, pupil_dx=2.0,
        )
        _paste_grounded(canvas, soldier, 310, 1295)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 06 — A PUBLIC RELATIONS PROBLEM
    # =======================================================================
    if sid == "06B":
        # MEDIUM PRESSROOM TWO-SHOT (60% height): Editor raises one sceptical 3/4 eyebrow & hands dispatch to colleague
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=135, dy=20, zoom=1.22)
        col = render_ep002_human(
            "colleague", height_px=635, facing=1, view_angle="three_quarter",
            prop="newspaper" if u > 0.35 else "none", arm_angle=46.0, expression="relieved",
        )
        ed = render_ep002_human(
            "editor", height_px=650, facing=-1, view_angle="three_quarter",
            prop="newspaper" if u <= 0.35 else "none",
            arm_angle=54.0 if u <= 0.45 else 30.0,
            expression="perplexed", head_tilt=-5.0,
        )
        _paste_grounded(canvas, col, 720, 1165)
        _paste_grounded(canvas, ed, 1265, 1165)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06C":
        # DETAIL CLOSE-UP: Geared 1932 rotary printing press rollers spinning continuous newsprint web
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=-265, dy=-25, zoom=1.34)
        d = ImageDraw.Draw(canvas, "RGBA")
        for cx, cy, rad in [(412, 396, 118), (868, 396, 106)]:
            ang = local_t * 5.6
            x2 = cx + int(rad * math.cos(ang))
            y2 = cy + int(rad * math.sin(ang))
            x3 = cx - int(rad * math.cos(ang))
            y3 = cy - int(rad * math.sin(ang))
            d.line([(x3, y3), (x2, y2)], fill=ink_rgb, width=6)
        _draw_archival_paper_stack(d, 1520, 692, 5 + int(u * 6), width=265)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06D":
        # WIDE 1930s CITY NEWSSTAND: Striped awning, heritage streetlamp & amused citizens reading broadsheets
        plate = build_ep002_environment("city_newsstand")
        canvas, _ = _cam_window(plate, dx=-25 + 50 * eu, dy=10, zoom=1.04)
        c1 = render_ep002_human("citizen", height_px=455, facing=1, view_angle="three_quarter", prop="newspaper", arm_angle=48.0, expression="relieved")
        c2 = render_ep002_human("colleague", height_px=445, facing=-1, view_angle="three_quarter", prop="newspaper", arm_angle=45.0, walk_phase=local_t * 2.1)
        _paste_grounded(canvas, c1, 680, 1025)
        _paste_grounded(canvas, c2, 1410 - 95 * eu, 1025)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06E":
        # MEDIUM CINEMATOGRAPHER (58% height): Hand-cranked 1932 tripod cinema camera panning toward empty dust
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=20, dy=28, zoom=1.18)
        d = ImageDraw.Draw(canvas, "RGBA")
        tx, ty = 785, 720
        d.line([(tx, ty), (tx - 82, 1065)], fill=hex_to_rgb("#5A3E28"), width=10)
        d.line([(tx, ty), (tx + 6, 1075)], fill=hex_to_rgb("#5A3E28"), width=10)
        d.line([(tx, ty), (tx + 88, 1065)], fill=hex_to_rgb("#5A3E28"), width=10)
        d.rectangle([tx - 52, ty - 92, tx + 58, ty], fill=hex_to_rgb("#35393A"), outline=ink_rgb, width=3)
        d.ellipse([tx - 48, ty - 146, tx + 4, ty - 92], fill=hex_to_rgb("#464B4C"), outline=ink_rgb, width=3)
        d.ellipse([tx + 2, ty - 146, tx + 54, ty - 92], fill=hex_to_rgb("#464B4C"), outline=ink_rgb, width=3)
        d.polygon([(tx + 58, ty - 60), (tx + 104, ty - 78), (tx + 104, ty - 28), (tx + 58, ty - 42)], fill=hex_to_rgb("#262829"), outline=ink_rgb)
        cin = render_ep002_human(
            "cinematographer", height_px=625, facing=1, view_angle="three_quarter",
            arm_angle=52.0 + 14.0 * math.sin(local_t * 5.2), expression="perplexed",
        )
        _paste_grounded(canvas, cin, 565, 1140)
        emu_far = render_emu(height_px=285, facing=1, is_emu01=True, pose_mode="run", stride_phase=local_t * 11.0)
        _paste_grounded(canvas, emu_far, 1340 + 420 * u, 885)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06F":
        # MEDIUM PARLIAMENTARY CHAMBER (54% height): Amused MPs across despatch table from exasperated minister
        plate = build_ep002_environment("parliament_chamber")
        canvas, _ = _cam_window(plate, dx=0, dy=-25, zoom=1.18)
        mp2 = render_ep002_human("mp_listener", height_px=520, facing=1, seated=True, view_angle="three_quarter", expression="relieved")
        mp1 = render_ep002_human("mp_speaker", height_px=565, facing=1, view_angle="three_quarter", arm_angle=54.0 + 9.0 * math.sin(local_t * 2.8), expression="relieved")
        mp3 = render_ep002_human("gov_official", height_px=540, facing=-1, seated=True, view_angle="three_quarter", expression="exasperated", head_tilt=7.0)
        _paste_grounded(canvas, mp2, 395, 925)
        _paste_grounded(canvas, mp1, 715, 985)
        _paste_grounded(canvas, mp3, 1465, 935)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06G":
        # CLOSE-UP SATIRICAL EDITORIAL CARTOON ("deserved medals"): Crisp newsprint cartoon card
        plate = build_ep002_environment("press_room")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.10)
        card = Image.new("RGBA", (1420, 880), (*hex_to_rgb(EP002_PALETTE["parchment_card"]), 252))
        cd = ImageDraw.Draw(card, "RGBA")
        cd.rectangle([0, 0, 1419, 879], outline=ink_rgb, width=5)
        cd.rectangle([20, 20, 1399, 859], outline=hex_to_rgb(EP002_PALETTE["archive_teal"]), width=2)
        draw_minimal_label(cd, (42, 38), "EDITORIAL CARTOON", bg_hex=EP002_PALETTE["charcoal"], font_size=26)
        em_sketch = render_emu(height_px=610, facing=-1, is_emu01=True, pose_mode="stand", view_angle="three_quarter", head_tilt=7.0, lid_drop=2.5)
        _paste_grounded(card, em_sketch, 915, 805)
        cd.rectangle([410, 585, 595, 795], fill=hex_to_rgb("#C9B898"), outline=ink_rgb, width=3)
        cd.ellipse([395, 558, 610, 602], fill=hex_to_rgb("#8E3829"), outline=ink_rgb, width=3)
        cd.polygon([(502, 455), (478, 520), (526, 520)], fill=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), outline=ink_rgb, width=2)
        cd.ellipse([472, 510, 532, 570], fill=hex_to_rgb(EP002_PALETTE["wheat_gold"]), outline=ink_rgb, width=3)
        canvas.alpha_composite(card, (250, 100))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06I":
        # CLOSE-UP 3/4 PORTRAIT ("professional commitment to eating vegetation"): EMU_01 in golden wheat
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=55, dy=-15, zoom=1.34)
        emu_cu = render_emu_closeup_portrait(
            height_px=830, facing=1, is_emu01=True,
            wheat_in_beak=True, head_tilt=3.5 * math.sin(local_t * 4.5),
            lid_drop=_slow_blink(local_t, 1.0),
        )
        _paste_emu_closeup(canvas, emu_cu, 920, eye_y=395)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_bottom_dense"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06J":
        # SYMPATHETIC MEDIUM (58% height): Farmer beside flattened wheat opening & closing account book
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-35, dy=25, zoom=1.20)
        farmer = render_ep002_human(
            "farmer", height_px=635, facing=1, view_angle="three_quarter",
            prop="account_book_closed" if u > 0.58 else "account_book_open",
            arm_angle=46.0, expression="concerned", head_tilt=7.0 if u > 0.58 else 2.0,
            lid_drop=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, farmer, 680, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 07 — THE HUMANS DISAGREE
    # =======================================================================
    if sid == "07A":
        # MEDIUM LAMPLIT STUDY (55% height): Concerned citizen reading broadsheet cleanly above table
        plate = build_ep002_environment("kitchen_interior")
        canvas, _ = _cam_window(plate, dx=65, dy=-30, zoom=1.20)
        cit = render_ep002_human(
            "colleague", height_px=590, facing=-1, seated=True, view_angle="three_quarter",
            prop="newspaper", arm_angle=52.0, expression="concerned",
        )
        _paste_grounded(canvas, cit, 1320, 945)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07B":
        # TIGHT DESK CLOSE-UP: Fountain pen writing humanitarian protest letter on cream stationery
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=45, dy=15, zoom=1.38)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rectangle([755, 628, 1135, 675], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        writer = render_ep002_human(
            "citizen", height_px=1120, facing=1, seated=True, view_angle="three_quarter",
            prop="fountain_pen", arm_angle=52.0 + 6.0 * math.sin(local_t * 6.8), expression="concerned",
        )
        _paste_human_eye_line(canvas, writer, 545, eye_y=415, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07C":
        # SYMPATHETIC MEDIUM TWO-SHOT (58% height): Farmer and Partner standing together beside damaged crop
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=0, dy=25, zoom=1.20)
        partner = render_ep002_human("farmer_partner", height_px=605, facing=1, view_angle="three_quarter", expression="concerned")
        farmer = render_ep002_human("farmer", height_px=625, facing=1, view_angle="three_quarter", prop="account_book_closed", expression="concerned")
        _paste_grounded(canvas, partner, 620, 1145)
        _paste_grounded(canvas, farmer, 945, 1148)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07D":
        # MEDIUM OFFICE PRESSURE (55% height): Official flanked by rising stacks of competing correspondence
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-15, dy=-35, zoom=1.18)
        d = ImageDraw.Draw(canvas, "RGBA")
        n_l = 5 + int(u * 5)
        n_r = 4 + int(u * 5)
        _draw_archival_paper_stack(d, 875, 678, n_l, width=205)
        _draw_archival_paper_stack(d, 1215, 678, n_r, width=215)
        off = render_ep002_human(
            "gov_official", height_px=595, facing=1, seated=True, view_angle="three_quarter",
            expression="exasperated", pupil_dx=1.8 * math.sin(local_t * 2.4),
        )
        _paste_grounded(canvas, off, 585, 922)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07F":
        # CLOSE-UP 1932 WALL CALENDAR: Clean turn from NOVEMBER to DECEMBER
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-210, dy=-85, zoom=1.24)
        d = ImageDraw.Draw(canvas, "RGBA")
        cx, cy = 960, 495
        d.rounded_rectangle([cx - 280, cy - 210, cx + 280, cy + 225], radius=8, fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=4)
        d.rounded_rectangle([cx - 280, cy - 210, cx + 280, cy - 95], radius=8, fill=hex_to_rgb(EP002_PALETTE["archive_teal"]), outline=ink_rgb, width=4)
        month_txt = "NOVEMBER" if u < 0.46 else "DECEMBER"
        f_m = load_archive_font("sans_bold", 52)
        bb = d.textbbox((0, 0), month_txt, font=f_m)
        d.text((cx - (bb[2] - bb[0]) // 2, cy - 184), month_txt, fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), font=f_m)
        for gx in range(cx - 210, cx + 220, 70):
            d.line([(gx, cy - 55), (gx, cy + 175)], fill=(*ink_rgb, 95), width=2)
        for gy in range(cy - 55, cy + 180, 56):
            d.line([(cx - 210, gy), (cx + 210, gy)], fill=(*ink_rgb, 95), width=2)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07G":
        # WIDE GOLDEN-BROWN PADDOCK: Emus still roaming freely along the horizon
        plate = build_ep002_environment("wheatfield_damaged")
        canvas, _ = _cam_window(plate, dx=-40 + 80 * eu, dy=-5, zoom=1.03)
        for bx, by, hh, ph0 in [(860, 815, 255, 0.0), (1185, 835, 275, 1.3), (1515, 805, 240, 2.4)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=1, is_emu01=(bx == 1185), pose_mode="walk", stride_phase=local_t * 2.8 + ph0), bx + 105 * u, by)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07H":
        # TIGHT 3/4 CLOSE-UP ("two rather different administrative outcomes"): Official adjusts round spectacles
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-65, dy=15, zoom=1.38)
        off = render_ep002_human(
            "gov_official", height_px=1140, facing=1, seated=True, view_angle="three_quarter",
            arm_angle=74.0 if u < 0.52 else 36.0, expression="exasperated",
            head_tilt=5.0, lid_drop=_slow_blink(local_t, 1.0),
        )
        _paste_human_eye_line(canvas, off, 620, eye_y=405, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 08 — AN UNUSUAL DEFEAT
    # =======================================================================
    if sid == "08B":
        # MEDIUM PLATFORM DEPARTURE (58% height): Meredith neatly closes field notebook
        plate = build_ep002_environment("railway_platform")
        canvas, _ = _cam_window(plate, dx=75, dy=25, zoom=1.20)
        meredith = render_ep002_human(
            "major_meredith", height_px=635, facing=-1, view_angle="three_quarter",
            prop="account_book_closed" if u > 0.42 else "clipboard",
            arm_angle=38.0, expression="composed",
        )
        soldier = render_ep002_human(
            "junior_soldier", height_px=615, facing=-1, view_angle="three_quarter",
            prop="suitcase", expression="perplexed",
        )
        _paste_grounded(canvas, meredith, 865, 1150)
        _paste_grounded(canvas, soldier, 1285, 1145)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08C":
        # WIDE DEPARTURE: 1932 utility truck rolling away down rutted red-earth track
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=40 - 80 * eu, dy=10, zoom=1.03)
        trk = render_period_truck(width_px=520, facing=-1)
        _paste_grounded(canvas, trk, 1320 - 780 * eu, 995)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08D":
        # MEDIUM FOREGROUND FARMER + BACKGROUND EMUS (56% height)
        plate = build_ep002_environment("wheatfield_golden")
        canvas, _ = _cam_window(plate, dx=25, dy=18, zoom=1.16)
        for bx, by, hh in [(1190, 775, 220), (1440, 788, 235), (1685, 768, 210)]:
            _paste_grounded(canvas, render_emu(height_px=hh, facing=-1, is_emu01=(bx == 1440), pose_mode="peck", stride_phase=local_t * 2.4 + bx), bx, by)
        farmer = render_ep002_human("farmer", height_px=605, facing=1, view_angle="three_quarter", expression="concerned", prop="account_book_closed")
        _paste_grounded(canvas, farmer, 495, 1135)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08I":
        # CLOSE-UP ARCHIVE FOLDER ("THE GREAT EMU WAR")
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=0, dy=45, zoom=1.22)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rounded_rectangle([540, 325, 1380, 815], radius=12, fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=4)
        d.rounded_rectangle([575, 282, 915, 334], radius=6, fill=hex_to_rgb(EP002_PALETTE["wheat_gold"]), outline=ink_rgb, width=3)
        draw_minimal_label(d, (695, 520), "THE GREAT EMU WAR", bg_hex=EP002_PALETTE["archive_teal"], font_size=38)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08E":
        # WIDE DIPLOMATIC METAPHOR ESTABLISHING ('IMAGINED METAPHOR'): Long table, ticking clock & empty right chair
        plate = build_ep002_environment("negotiating_table_metaphor")
        canvas, _ = _cam_window(plate, dx=0, dy=-10, zoom=1.03)
        off = render_ep002_human(
            "gov_official", height_px=475, facing=1, seated=True, view_angle="three_quarter",
            prop="fountain_pen", arm_angle=52.0, expression="composed",
        )
        _paste_grounded(canvas, off, 495, 845)
        d = ImageDraw.Draw(canvas, "RGBA")
        draw_minimal_label(d, (64, 54), "IMAGINED METAPHOR", bg_hex=EP002_PALETTE["charcoal"])
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08F":
        # DELIBERATELY COMPOSED MEDIUM COMEDY SHOT ("No emu representative arrived to discuss the terms."):
        # Official (55% height, 3/4 view) seated cleanly above treaty table looking toward the empty chair & holding!
        plate = build_ep002_environment("negotiating_table_metaphor")
        canvas, _ = _cam_window(plate, dx=20, dy=-30, zoom=1.20)
        off = render_ep002_human(
            "gov_official", height_px=595, facing=1, seated=True, view_angle="three_quarter",
            prop="fountain_pen", arm_angle=50.0,
            expression="perplexed" if u > 0.45 else "composed",
            pupil_dx=2.0, head_tilt=-3.0 if u > 0.45 else 0.0,
            lid_drop=_slow_blink(local_t, 1.25),
        )
        _paste_grounded(canvas, off, 475, 922)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08G":
        # CLOSE-UP OF EMPTY DIPLOMATIC CHAIR & UNTOUCHED WAX-SEALED TREATY
        plate = build_ep002_environment("negotiating_table_metaphor")
        canvas, _ = _cam_window(plate, dx=315, dy=75, zoom=1.42)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08H":
        # BRIGHT WHEATBELT CLOSE-UP PAYOFF: EMU_01 pecking/blinking in scrubland with total indifference!
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=45, dy=-10, zoom=1.32)
        emu_cu = render_emu_closeup_portrait(
            height_px=815, facing=1, is_emu01=True,
            wheat_in_beak=True,
            head_tilt=8.0 * math.sin(local_t * 3.8) if u < 0.50 else -2.0,
            lid_drop=_slow_blink(local_t, 1.4),
        )
        _paste_emu_closeup(canvas, emu_cu, 930, eye_y=400)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 09 — THE FENCE
    # =======================================================================
    if sid == "09A":
        # MEDIUM OFFICE (55% height): Three dated request folders (1934 · 1943 · 1948) arrive on blotter
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=-15, dy=-35, zoom=1.18)
        d = ImageDraw.Draw(canvas, "RGBA")
        n_folders = min(3, 1 + int(u * 3.0))
        for fi in range(n_folders):
            fx = 770 + fi * 165
            d.rectangle([fx, 645, fx + 140, 682], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
        draw_minimal_label(d, (835, 550), "1934 · 1943 · 1948", bg_hex=EP002_PALETTE["charcoal"])
        off = render_ep002_human("gov_official", height_px=595, facing=1, seated=True, view_angle="three_quarter", expression="composed")
        _paste_grounded(canvas, off, 585, 922)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09C":
        # TIGHT CLOSE-UP: Official briskly stamps all three folders DECLINED in crimson ink
        plate = build_ep002_environment("gov_office")
        canvas, _ = _cam_window(plate, dx=25, dy=15, zoom=1.36)
        d = ImageDraw.Draw(canvas, "RGBA")
        for fi in range(3):
            fx = 760 + fi * 180
            d.rectangle([fx, 628, fx + 152, 672], fill=hex_to_rgb(EP002_PALETTE["parchment_card"]), outline=ink_rgb, width=3)
            if u > (fi * 0.28 + 0.16):
                d.rectangle([fx + 24, 638, fx + 124, 661], outline=hex_to_rgb(EP002_PALETTE["stamp_crimson"]), width=4)
        off = render_ep002_human(
            "gov_official", height_px=1120, facing=1, seated=True, view_angle="three_quarter",
            prop="rubber_stamp", arm_angle=44.0 + 18.0 * abs(math.sin(local_t * 5.2)), expression="composed",
        )
        _paste_human_eye_line(canvas, off, 510, eye_y=415, seated=True)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09D":
        # MEDIUM BARRIER FENCE CONSTRUCTION (58% height)
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-25, dy=25, zoom=1.20)
        farmer = render_ep002_human(
            "farmer", height_px=625, facing=1, view_angle="three_quarter",
            torso_lean=12.0, prop="mallet",
            arm_angle=34.0 + 24.0 * abs(math.sin(local_t * 4.5)), expression="neutral",
        )
        _paste_grounded(canvas, farmer, 760, 1140)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09E":
        # CLOSE-UP FENCE WORK DETAIL: Driving staple firmly into jarrah post against golden wheat
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-55, dy=-10, zoom=1.36)
        farmer = render_ep002_human(
            "farmer", height_px=1120, facing=1, view_angle="three_quarter",
            torso_lean=10.0, prop="mallet",
            arm_angle=38.0 + 24.0 * abs(math.sin(local_t * 4.6)), expression="composed",
        )
        _paste_human_eye_line(canvas, farmer, 690, eye_y=390)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09F":
        # WIDE BARRIER FENCE VISTA: Long sturdy fence dividing golden wheat from eucalyptus bushland
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-75 + 150 * eu, dy=-5, zoom=1.02)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09G":
        # MEDIUM 3/4 RELIEF (58% height): Farmer lifts hat brim and wipes forehead
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-20, dy=22, zoom=1.22)
        farmer = render_ep002_human(
            "farmer", height_px=635, facing=1, view_angle="three_quarter",
            arm_angle=76.0 if u > 0.28 else 36.0, expression="relieved", head_tilt=-4.0,
        )
        _paste_grounded(canvas, farmer, 710, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09H":
        # OVER-THE-FENCE MEDIUM ("The emu is examining it."): EMU_01 strolls up & tilts head at wire
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=55, dy=20, zoom=1.22)
        emu = render_emu(
            height_px=565, facing=-1, is_emu01=True, view_angle="three_quarter",
            pose_mode="walk" if u < 0.65 else "stand", stride_phase=local_t * 3.4,
            head_tilt=8.0 if u >= 0.65 else 0.0,
        )
        _paste_grounded(canvas, emu, 1520 - 240 * min(1.0, u / 0.65), 985)
        farmer = render_ep002_human("farmer", height_px=685, facing=1, view_angle="profile", expression="neutral")
        _paste_grounded(canvas, farmer, 360, 1210)
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09I":
        # REVERSE TIGHT 3/4 CLOSE-UP ("The farmer is examining the emu.")
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-95, dy=-15, zoom=1.36)
        farmer = render_ep002_human(
            "farmer", height_px=1140, facing=1, view_angle="three_quarter",
            expression="perplexed", pupil_dx=2.0, prop="account_book_closed",
            arm_angle=44.0, lid_drop=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, farmer, 690, eye_y=380)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09J":
        # BALANCED MEDIUM STANDOFF ACROSS FENCE ("advise against calling it a treaty")
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=20, dy=22, zoom=1.20)
        emu = render_emu(
            height_px=545, facing=-1, is_emu01=True, pose_mode="stand", view_angle="three_quarter",
            head_tilt=5.0, lid_drop=_slow_blink(local_t, 0.7), pupil_dx=-1.5,
        )
        _paste_grounded(canvas, emu, 1345, 995)
        farmer = render_ep002_human(
            "farmer", height_px=625, facing=1, view_angle="three_quarter",
            expression="composed", pupil_dx=1.5, prop="account_book_closed", arm_angle=40.0,
        )
        _paste_grounded(canvas, farmer, 585, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 10 — THE EMU CONTINUES & PERMANENT OUTRO
    # =======================================================================
    if sid == "10A":
        # LOW-ANGLE DIGNIFIED MEDIUM PORTRAIT (58% height) framed by overhanging gum leaves
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-25 + 50 * eu, dy=15, zoom=1.18)
        emu = render_emu(
            height_px=635, facing=1, is_emu01=True, pose_mode="alert", view_angle="three_quarter",
            lid_drop=_slow_blink(local_t, 1.3),
        )
        _paste_grounded(canvas, emu, 980, 1125)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10B":
        # CRISP CLOSE-UP OF ENGRAVED AUSTRALIAN COAT OF ARMS
        plate = build_ep002_environment("wa_map_campion")
        canvas, _ = _cam_window(plate, dx=0, dy=0, zoom=1.04)
        d = ImageDraw.Draw(canvas, "RGBA")
        d.rounded_rectangle([350, 95, 1570, 985], radius=16, fill=(*hex_to_rgb(EP002_PALETTE["parchment_card"]), 248), outline=ink_rgb, width=4)
        coa = render_australian_coat_of_arms(width_px=880)
        canvas.alpha_composite(coa, ((OUT_W - coa.width) // 2, (OUT_H - coa.height) // 2))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10C":
        # WARM MEDIUM BUSHLAND NEST (54% height): Father emu settled protectively over dark-green eggs
        plate = build_ep002_environment("bushland_nest")
        canvas, _ = _cam_window(plate, dx=0, dy=35, zoom=1.18)
        father = render_emu(
            height_px=520, facing=1, is_emu01=False, pose_mode="stand", view_angle="three_quarter",
            head_tilt=5.0, lid_drop=_slow_blink(local_t, 1.2),
        )
        fw, fh = father.size
        seated_father = father.crop((0, 0, fw, int(fh * 0.72)))
        _alpha_paste_clipped(canvas, seated_father, int(965 - fw * 0.5), int(945 - seated_father.height * 0.84))
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10D":
        # GROUND-LEVEL CLOSE-UP: Striped emu chicks pecking & trotting beside their attentive father
        plate = build_ep002_environment("bushland_nest")
        canvas, _ = _cam_window(plate, dx=25, dy=85, zoom=1.34)
        father = render_emu(height_px=720, facing=1, is_emu01=False, pose_mode="stand", view_angle="three_quarter", head_tilt=12.0)
        _paste_grounded(canvas, father, 640, 1140)
        for ci, (cx_off, ph0) in enumerate([(1020, 0.0), (1215, 1.6), (1395, 3.1)]):
            ch = render_emu_chick(height_px=225, facing=1 if ci != 1 else -1, stride_q=local_t * 4.2 + ph0)
            _paste_grounded(canvas, ch, cx_off + 22 * math.sin(local_t + ci), 1045)
        canvas.alpha_composite(build_foreground_frame_overlay("scrub_tussocks"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10E":
        # WIDE STORYBOOK BUSHLAND: Father emu leading three striped chicks calmly across dry grass
        plate = build_ep002_environment("scrubland_open")
        canvas, _ = _cam_window(plate, dx=-35 + 70 * eu, dy=10, zoom=1.05)
        father = render_emu(height_px=455, facing=1, is_emu01=False, pose_mode="walk", stride_phase=local_t * 3.0)
        base_x = 840 + 280 * u
        _paste_grounded(canvas, father, base_x, 1005)
        for ci, lag in enumerate([175, 295, 410]):
            ch = render_emu_chick(height_px=142, facing=1, stride_q=local_t * 5.2 + ci * 1.1)
            _paste_grounded(canvas, ch, base_x - lag, 1012 + (ci % 2) * 10)
        canvas.alpha_composite(build_foreground_frame_overlay("eucalyptus_canopy"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10F":
        # SYMPATHETIC MEDIUM 3/4 (58% height): Farmer beside intact fence holding closed account book
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=-15, dy=20, zoom=1.20)
        farmer = render_ep002_human(
            "farmer", height_px=625, facing=1, view_angle="three_quarter",
            prop="account_book_closed", arm_angle=40.0, expression="composed",
            lid_drop=_slow_blink(local_t, 1.3),
        )
        _paste_grounded(canvas, farmer, 680, 1145)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10G":
        # WIDE TWO-PLANE HARMONY: Farmer on crop side while EMU_01 strolls peacefully along bushland side
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=10, dy=0, zoom=1.04)
        emu_bg = render_emu(height_px=275, facing=1, is_emu01=True, pose_mode="walk", stride_phase=local_t * 3.2)
        _paste_grounded(canvas, emu_bg, 1120 + 320 * u, 790)
        farmer = render_ep002_human("farmer", height_px=445, facing=1, view_angle="three_quarter", prop="account_book_closed", pupil_dx=1.5)
        _paste_grounded(canvas, farmer, 585, 1020)
        canvas.alpha_composite(build_foreground_frame_overlay("wheat_corners"))
        canvas.alpha_composite(ep002_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10H":
        # FINAL CLOSE-UP PAYOFF ("Further incidents appear inevitable."):
        # Tight two-plane close-up across barrier wire: Farmer nods once; EMU_01 delivers one slow deadpan blink!
        plate = build_ep002_environment("wheatfield_barrier_fence")
        canvas, _ = _cam_window(plate, dx=20, dy=-15, zoom=1.28)
        emu_cu = render_emu_closeup_portrait(
            height_px=760, facing=-1, is_emu01=True, wheat_in_beak=False,
            lid_drop=_slow_blink(local_t, 0.9, dur=0.44), pupil_dx=-1.2,
        )
        _paste_emu_closeup(canvas, emu_cu, 1410, eye_y=415)
        nod = 6.0 * math.sin(math.pi * ((u - 0.28) / 0.26)) if 0.28 <= u <= 0.54 else 0.0
        farmer = render_ep002_human(
            "farmer", height_px=1080, facing=1, view_angle="three_quarter",
            head_tilt=nod, prop="account_book_closed", arm_angle=42.0,
            expression="composed", pupil_dx=1.5,
        )
        _paste_human_eye_line(canvas, farmer, 490, eye_y=405)
        canvas.alpha_composite(build_foreground_frame_overlay("fence_post_left"))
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
