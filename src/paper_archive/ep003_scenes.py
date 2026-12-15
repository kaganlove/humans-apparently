"""Archive Entry 003 — The Great Stink (1858): 92-Shot Sentence-Synchronized Storybook Scene Compositor.

Implements every storyboard direction (`01A..10K`) from Part 6 with the V2 Cinematic Composition Standard:
- ~25% wide establishing, ~45% medium character (`585–685 px`), ~30% close-up & detail (`1080 px` rig, upper-third eye line).
- Immediate frame-0 cold-open character hook (`01A` MP close-up -> `01B` handkerchief reaction).
- Recurring visual gags (handkerchief, escalating lime-treated curtain bundles, open/close window career crisis,
  and Segment 10 open-window payoff).
- Strict historical safeguards: 1858 Westminster Clock Tower under timber scaffolding (completed only in 1875 scenes),
  John Snow strictly in 1854 Soho investigation (deceased June 1858), zero cartoon green stink clouds or graphic sewage.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

from .branding import ArchiveBrandingConfig, render_archive_intro_frame, render_archive_outro_frame
from .cinematography import build_foreground_frame_overlay
from .ep003_assets import (
    EP003_PALETTE,
    build_ep003_environment,
    draw_minimal_label,
    ep003_frame_chrome,
    render_east_london_1866_map,
    render_eighteen_day_calendar,
    render_ep003_human,
    render_soho_spot_map_card,
)
from .palette import hex_to_rgb, hex_to_rgba, load_archive_font

FPS = 24
OUT_W, OUT_H = 1920, 1080
# Calibrated for 330x475 SVG rig (visible character = 68.4% of sprite height):
# - MEDIUM_HUMAN_HEIGHT_PX = 800 -> ~547 px visible height (51% of 1080p frame)
# - MEDIUM_CLOSE_HUMAN_PX  = 940 -> ~643 px visible height (60% of 1080p frame)
# - CLOSEUP_HUMAN_FULL_RIG_PX = 1660 -> true chest/shoulders-up portrait cropped cleanly below waist
MEDIUM_HUMAN_HEIGHT_PX = 800
MEDIUM_CLOSE_HUMAN_PX = 940
CLOSEUP_HUMAN_FULL_RIG_PX = 1660
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EP003_DIR = PROJECT_ROOT / "episodes" / "ep003_great_stink"

EP003_BRANDING_CONFIG = ArchiveBrandingConfig(
    entry_number=3,
    entry_code="003",
    entry_spoken_word="three",
    episode_title="London Smelled So Bad That Parliament Finally Did Something",
    historical_subject="The Great Stink",
    artifact_id="victorian_sewer_and_pump",
    end_screen_layout="standard_right_mat",
)


@lru_cache(maxsize=1)
def load_ep003_timeline() -> Dict[str, Any]:
    return json.loads((EP003_DIR / "timeline.json").read_text(encoding="utf-8"))


def _ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _cam_window(plate: Image.Image, dx: float = 0.0, dy: float = 0.0, zoom: float = 1.0) -> Image.Image:
    pw, ph = plate.size
    cw = min(pw, int(round(OUT_W / max(1.0, zoom))))
    ch = min(ph, int(round(OUT_H / max(1.0, zoom))))
    cx = pw * 0.5 + dx
    cy = ph * 0.5 + dy
    x0 = max(0, min(pw - cw, int(round(cx - cw * 0.5))))
    y0 = max(0, min(ph - ch, int(round(cy - ch * 0.5))))
    cropped = plate.crop((x0, y0, x0 + cw, y0 + ch))
    if (cw, ch) != (OUT_W, OUT_H):
        cropped = cropped.resize((OUT_W, OUT_H), Image.Resampling.BILINEAR)
    return cropped.convert("RGBA")


def _alpha_paste_clipped(canvas: Image.Image, sprite: Image.Image, px: int, py: int) -> None:
    cw, ch = canvas.size
    sw, sh = sprite.size
    x0, y0 = max(0, px), max(0, py)
    x1, y1 = min(cw, px + sw), min(ch, py + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if x0 == px and y0 == py and x1 == px + sw and y1 == py + sh:
        canvas.alpha_composite(sprite, (px, py))
    else:
        canvas.alpha_composite(sprite.crop((x0 - px, y0 - py, x1 - px, y1 - py)), (x0, y0))


def _paste_grounded(canvas: Image.Image, sprite: Image.Image, foot_x: float, foot_y: float) -> None:
    sw, sh = sprite.size
    _alpha_paste_clipped(canvas, sprite, int(round(foot_x - sw * 0.50)), int(round(foot_y - sh * 0.922)))


def _paste_human_eye_line(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    eye_y: float = 360.0,
    seated: bool = False,
) -> None:
    # In 330x475 rig, eyes sit at y=149 standing (31.4%) or y=167 seated (35.2%)
    sw, sh = sprite.size
    eye_frac = 0.352 if seated else 0.314
    _alpha_paste_clipped(canvas, sprite, int(round(cx - sw * 0.50)), int(round(eye_y - sh * eye_frac)))


def _slow_blink(local_t: float, trigger_sec: float = 0.9, dur: float = 0.34) -> float:
    if trigger_sec <= local_t <= trigger_sec + dur:
        return 8.0 * math.sin(math.pi * ((local_t - trigger_sec) / dur))
    return 0.0


def _draw_desk_water_glass_and_papers(canvas: Image.Image, x: int = 1280, y: int = 945, stack: int = 5) -> None:
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = hex_to_rgba(EP003_PALETTE["ink"], 240)
    parch = hex_to_rgba(EP003_PALETTE["parchment_light"], 245)
    teal = hex_to_rgba(EP003_PALETTE["deep_river_teal"], 220)
    for i in range(stack):
        ox = ((i * 7) % 13) - 6
        yy = y - i * 13
        d.rectangle([x - 110 + ox, yy - 14, x + 110 + ox, yy], fill=parch, outline=ink, width=2)
        if i % 2 == 0:
            d.line([(x - 85 + ox, yy - 7), (x + 85 + ox, yy - 7)], fill=teal, width=2)
    # Victorian cut-glass tumbler of water (recurring CHAR_01 prop)
    gx = x + 175
    d.polygon([(gx - 22, y - 58), (gx + 22, y - 58), (gx + 17, y), (gx - 17, y)], fill=(215, 232, 230, 205), outline=ink)
    d.polygon([(gx - 18, y - 34), (gx + 18, y - 34), (gx + 15, y - 3), (gx - 15, y - 3)], fill=(132, 168, 164, 185))


@lru_cache(maxsize=1)
def _first_frame_of_02a() -> Image.Image:
    canvas = _cam_window(build_ep003_environment("victorian_street"), dx=-35, dy=8, zoom=1.02)
    res = render_ep003_human("london_resident", height_px=615, facing=1, prop="shopping_basket", expr="observant")
    _paste_grounded(canvas, res, 620, 1020)
    gent = render_ep003_human("mp_gentleman", height_px=595, facing=-1, top_hat=True, expr="dignified")
    _paste_grounded(canvas, gent, 1340, 1005)
    canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
    draw_minimal_label(canvas, "LONDON · 1850s")
    canvas.alpha_composite(ep003_frame_chrome())
    return canvas.convert("RGB")


@lru_cache(maxsize=1)
def _last_frame_of_10h() -> Image.Image:
    canvas = _cam_window(build_ep003_environment("parliament_office_open"), dx=110, dy=-20, zoom=1.22)
    mp = render_ep003_human("mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, expr="relieved", prop="water_glass", arm_pose=34.0)
    _paste_human_eye_line(canvas, mp, 580, eye_y=395)
    canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
    canvas.alpha_composite(ep003_frame_chrome())
    return canvas.convert("RGB")


def render_ep003_frame(frame_idx: int) -> Image.Image:
    tl = load_ep003_timeline()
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

    # =======================================================================
    # SEGMENT 01 — THE GOVERNMENT NOTICES + ARCHIVE INTRO
    # =======================================================================
    if sid == "01A":
        # Immediate close-up hook: dignified Victorian MP attempting to read parliamentary bill
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=-30, dy=-35, zoom=1.24)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="dignified", prop="parliament_papers", arm_pose=42.0 - 4.0 * eu,
            pupil_dx=1.0, blink=_slow_blink(local_t, 0.7),
        )
        _paste_human_eye_line(canvas, mp, 760, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1340, 982, stack=4)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01B":
        # Close-up payoff: pauses, lowers paper, presses white handkerchief to nose
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=20, dy=-35, zoom=1.28)
        use_hanky = u > 0.32
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="disgusted_restrained" if use_hanky else "perplexed",
            prop="handkerchief_nose" if use_hanky else "handkerchief_low",
            arm_pose=22.0 + 18.0 * eu, head_tilt=-3.0 * eu, pupil_dx=1.5,
            blink=_slow_blink(local_t, 1.3),
        )
        _paste_human_eye_line(canvas, mp, 740, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1360, 982, stack=5)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01C":
        # Wide reveal: Palace of Westminster (1858 scaffolding on Clock Tower) & low muddy Thames
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=-35 + 40 * eu, dy=5, zoom=1.02)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        draw_minimal_label(canvas, "WESTMINSTER · 1858")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01D":
        # Medium shot: London resident beside river, visibly accustomed to conditions
        canvas = _cam_window(build_ep003_environment("thames_riverbank_1858"), dx=20, dy=15, zoom=1.14)
        res = render_ep003_human(
            "london_resident", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=-1,
            expr="unimpressed_accustomed", prop="shopping_basket",
            arm_pose=16.0, pupil_dx=-1.0, blink=_slow_blink(local_t, 1.0),
        )
        _paste_grounded(canvas, res, 820, 1055)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01E":
        # Medium comedy: Parliamentary attendant struggling with chemical-treated curtains
        canvas = _cam_window(build_ep003_environment("parliament_chamber"), dx=-20 + 20 * eu, dy=10, zoom=1.15)
        att = render_ep003_human(
            "attendant", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1,
            walk_phase=local_t * 3.0 if u < 0.7 else 0.0,
            expr="exhausted", prop="curtain_bundle_small", arm_pose=42.0, torso_lean=4.0,
        )
        _paste_grounded(canvas, att, 820 + 70 * eu, 1035)
        mp_bg = render_ep003_human("mp_gentleman", height_px=720, facing=-1, expr="disgusted_restrained", prop="handkerchief_nose")
        _paste_grounded(canvas, mp_bg, 1420, 1015)
        canvas.alpha_composite(build_foreground_frame_overlay("gothic_window_frame"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01F":
        # Medium shot: Politician trying to resume work as if nothing is wrong
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=15, dy=-20, zoom=1.12)
        mp = render_ep003_human(
            "mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, seated=True,
            expr="disgusted_restrained", prop="handkerchief_nose",
            torso_lean=2.0, head_tilt=2.0 * math.sin(local_t * 1.5),
            blink=_slow_blink(local_t, 1.4),
        )
        _paste_grounded(canvas, mp, 780, 1020)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1290, 982, stack=6)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01G":
        # Close-up detail: 18-day calendar flipping rapidly from 1 to 18
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=-60, dy=-30, zoom=1.26)
        day_n = max(1, min(18, 1 + int(eu * 18.9)))
        cal = render_eighteen_day_calendar(day_num=day_n, width_px=640, stamped=(day_n >= 18))
        _alpha_paste_clipped(canvas, cal, 640, 235)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01H":
        # Close-up hold on politician during final administrative joke
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=45, dy=-35, zoom=1.30)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="disgusted_restrained", prop="handkerchief_nose",
            pupil_dx=1.8, shrug=2.5 * eu, blink=_slow_blink(local_t, 1.2),
        )
        _paste_human_eye_line(canvas, mp, 740, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1360, 982, stack=6)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "01I":
        f0, f1 = sh["start_frame"], sh["end_frame"]
        u_intro = min(1.0, max(0.0, (frame_idx - f0) / float(max(1, f1 - f0 - 1))))
        return render_archive_intro_frame(u_intro, EP003_BRANDING_CONFIG, transition_target_rgb=_first_frame_of_02a())

    # =======================================================================
    # SEGMENT 02 — A CITY WITH AN INCONVENIENT OUTPUT
    # =======================================================================
    if sid == "02A":
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=-40 + 45 * eu, dy=8, zoom=1.02)
        res = render_ep003_human("london_resident", height_px=615, facing=1, walk_phase=local_t * 3.0, prop="shopping_basket", expr="observant")
        _paste_grounded(canvas, res, 600 + 85 * eu, 1020)
        gent = render_ep003_human("mp_gentleman", height_px=600, facing=-1, walk_phase=local_t * 2.6 + 1.0, top_hat=True, expr="dignified")
        _paste_grounded(canvas, gent, 1380 - 75 * eu, 1005)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        draw_minimal_label(canvas, "LONDON · 1850s")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02B":
        # Layered Victorian housing rows & population scale
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=30 - 30 * eu, dy=-25, zoom=1.08)
        for i, (cx_p, role_p, fac) in enumerate([(480, "construction_worker", 1), (860, "london_resident", 1), (1240, "wealthy_traveler", -1), (1560, "mp_gentleman", -1)]):
            sp = render_ep003_human(role_p, height_px=415 + (i % 2) * 25, facing=fac, walk_phase=local_t * 2.5 + i, top_hat=(fac < 0))
            _paste_grounded(canvas, sp, cx_p + fac * 35 * eu, 1015 + (i % 2) * 18)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02C":
        # Modest household interior
        canvas = _cam_window(build_ep003_environment("modest_household"), dx=-15, dy=10, zoom=1.12)
        res = render_ep003_human(
            "london_resident", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1,
            expr="observant", prop="water_pail", arm_pose=24.0, blink=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, res, 720, 1055)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02D":
        # Respectful depiction of night-soil collectors (lantern & covered cart, zero graphic waste)
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=40, dy=18, zoom=1.16)
        tint = Image.new("RGBA", (OUT_W, OUT_H), (22, 28, 34, 88))
        canvas.alpha_composite(tint)
        w1 = render_ep003_human("night_soil_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, walk_phase=local_t * 2.4, prop="oil_lantern", expr="exhausted")
        w2 = render_ep003_human("construction_worker", height_px=775, facing=1, walk_phase=local_t * 2.4 + 1.2, prop="water_pail", expr="composed")
        _paste_grounded(canvas, w2, 720 + 55 * eu, 1035)
        _paste_grounded(canvas, w1, 1060 + 55 * eu, 1040)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02E":
        # Close-up comedy: Resident opens window, considers street, closes it
        canvas = _cam_window(build_ep003_environment("modest_household"), dx=-140, dy=-25, zoom=1.26)
        res = render_ep003_human(
            "london_resident", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=-1,
            expr="unimpressed_accustomed" if u > 0.4 else "observant",
            arm_pose=48.0 if (0.2 < u < 0.72) else 18.0,
            pupil_dx=-1.5, blink=_slow_blink(local_t, 1.3),
        )
        _paste_human_eye_line(canvas, res, 1050, eye_y=390)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02F":
        # Character-level street scene: dray, industrial buildings, drainage channel
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=55 - 35 * eu, dy=22, zoom=1.14)
        wkr = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, walk_phase=local_t * 2.7, prop="water_pail", expr="composed")
        _paste_grounded(canvas, wkr, 1180 - 65 * eu, 1035)
        res = render_ep003_human("london_resident", height_px=785, facing=1, prop="shopping_basket", expr="unimpressed_accustomed")
        _paste_grounded(canvas, res, 580, 1035)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02G":
        # Wide river scene with boats and industrial waterfront activity
        canvas = _cam_window(build_ep003_environment("thames_shipping_crowded"), dx=-35 + 45 * eu, dy=0, zoom=1.03)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02H":
        # Close-up symbolic illustration of multiple responsibilities accumulating on 'RIVER THAMES' tray
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=0, dy=-30, zoom=1.28)
        d = ImageDraw.Draw(canvas, "RGBA")
        ink = hex_to_rgba(EP003_PALETTE["ink"], 245)
        d.rounded_rectangle([470, 220, 1450, 820], radius=12, fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 248), outline=ink, width=4)
        d.rectangle([470, 220, 1450, 310], fill=hex_to_rgba(EP003_PALETTE["deep_river_teal"], 245), outline=ink, width=3)
        d.text((660, 246), "RIVER THAMES · DUTIES", fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 255), font=load_archive_font("mono_medium", 34))
        n_tags = min(4, 1 + int(eu * 4.2))
        labels = ["1. SHIPPING & COMMERCE", "2. INDUSTRIAL FACTORIES", "3. DOMESTIC WATER", "4. 2.5 MILLION SEWERS"]
        for i in range(n_tags):
            yy = 355 + i * 105
            col = EP003_PALETTE["archive_red"] if i == 3 else EP003_PALETTE["brass"]
            d.rounded_rectangle([550, yy, 1370, yy + 78], radius=6, fill=hex_to_rgba(EP003_PALETTE["parchment"], 245), outline=ink, width=3)
            d.rectangle([550, yy, 572, yy + 78], fill=hex_to_rgba(col, 245))
            d.text((605, yy + 20), labels[i], fill=ink, font=load_archive_font("sans_bold", 29))
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "02I":
        # Close-up return to London resident's dry, unimpressed expression
        canvas = _cam_window(build_ep003_environment("thames_riverbank_1858"), dx=-40, dy=-25, zoom=1.28)
        res = render_ep003_human(
            "london_resident", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            expr="unimpressed_accustomed", pupil_dx=1.8, shrug=2.0 * eu,
            blink=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, res, 780, eye_y=390)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 03 — THE INVENTION THAT MOVED THE PROBLEM
    # =======================================================================
    if sid == "03A":
        # Medium shot: Historically appropriate Victorian mahogany-and-brass water closet
        canvas = _cam_window(build_ep003_environment("wealthy_bathroom"), dx=40 - 20 * eu, dy=0, zoom=1.08)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, expr="pleased_progress", arm_pose=28.0)
        _paste_grounded(canvas, mp, 760, 1035)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03B":
        # Close-up: Gentleman operates the brass flushing pull-chain mechanism
        canvas = _cam_window(build_ep003_environment("wealthy_bathroom"), dx=110, dy=-45, zoom=1.28)
        pull = 16.0 * math.sin(math.pi * min(1.0, u * 1.4))
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            expr="pleased_progress", arm_pose=64.0 - pull, head_tilt=-4.0,
            blink=_slow_blink(local_t, 0.9),
        )
        _paste_human_eye_line(canvas, mp, 760, eye_y=395)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03C":
        # Close-up: Gentleman looks quietly pleased with civilization
        canvas = _cam_window(build_ep003_environment("wealthy_bathroom"), dx=-40, dy=-35, zoom=1.30)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            expr="pleased_progress", arm_pose=24.0, head_tilt=3.0 * eu,
            blink=_slow_blink(local_t, 1.1),
        )
        _paste_human_eye_line(canvas, mp, 860, eye_y=385)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03D":
        # Wide architectural cutaway following drain from townhouse bathroom into Thames
        canvas = _cam_window(build_ep003_environment("water_closet_cutaway"), dx=-30 + 45 * eu, dy=10, zoom=1.02)
        d = ImageDraw.Draw(canvas, "RGBA")
        # Animated flow pulse moving along drain toward river outfall (purely visual, 0 paragraphs)
        px = int(430 + 980 * eu)
        py = int(680 + 145 * eu)
        d.ellipse([px - 22, py - 12, px + 22, py + 12], fill=hex_to_rgba(EP003_PALETTE["warm_lamplight"], 215))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03E":
        # Medium visual contrast on the cutaway: gentleman proud upstairs while river darkens right
        canvas = _cam_window(build_ep003_environment("water_closet_cutaway"), dx=35, dy=-15, zoom=1.12)
        mp = render_ep003_human("mp_gentleman", height_px=340, facing=1, expr="pleased_progress")
        _paste_grounded(canvas, mp, 260, 485)
        res = render_ep003_human("london_resident", height_px=360, facing=-1, expr="unimpressed_accustomed", prop="shopping_basket")
        _paste_grounded(canvas, res, 1340, 520)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03F":
        # Medium shot: Gentleman tipping top hat, extremely pleased with civilization
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=-20, dy=10, zoom=1.16)
        mp = render_ep003_human(
            "mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, top_hat=True,
            walk_phase=local_t * 2.8, expr="pleased_progress", arm_pose=28.0,
        )
        _paste_grounded(canvas, mp, 860 + 55 * eu, 1050)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03G":
        # Medium river outfall arriving outside Westminster
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=65 - 30 * eu, dy=45, zoom=1.18)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "03H":
        # Close-up match-cut payoff: same gentleman at Westminster encountering the smell again!
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=25, dy=-35, zoom=1.30)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="disgusted_restrained", prop="handkerchief_nose",
            head_tilt=-4.0 * eu, pupil_dx=1.6, blink=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, mp, 860, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1380, 982, stack=5)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 04 — THE WRONG EXPLANATION (JOHN SNOW, STRICTLY 1854)
    # =======================================================================
    if sid == "04A":
        # Quiet, respectful atmosphere over Soho / London street
        canvas = _cam_window(build_ep003_environment("soho_broad_street_1854"), dx=-25 + 25 * eu, dy=5, zoom=1.03)
        canvas.alpha_composite(Image.new("RGBA", (OUT_W, OUT_H), (26, 30, 34, 42)))
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04B":
        # Medium shot: Resident carrying water pail from public pump
        canvas = _cam_window(build_ep003_environment("soho_broad_street_1854"), dx=20, dy=15, zoom=1.14)
        res = render_ep003_human(
            "london_resident", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1,
            walk_phase=local_t * 2.4, expr="concerned", prop="water_pail",
        )
        _paste_grounded(canvas, res, 880 - 60 * eu, 1035)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04C":
        # Respectful concern inside modest household (no graphic illness)
        canvas = _cam_window(build_ep003_environment("modest_household"), dx=15, dy=10, zoom=1.15)
        res = render_ep003_human("london_resident", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="concerned", arm_pose=26.0, blink=_slow_blink(local_t, 1.4))
        wkr = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, expr="concerned", arm_pose=14.0)
        _paste_grounded(canvas, res, 690, 1050)
        _paste_grounded(canvas, wkr, 1210, 1035)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04D":
        # Date transition: 1854 · SOHO focusing on Broad Street pump
        canvas = _cam_window(build_ep003_environment("soho_broad_street_1854"), dx=120, dy=20, zoom=1.28)
        draw_minimal_label(canvas, "1854 · SOHO", accent_hex=EP003_PALETTE["archive_red"], font_size=34)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04E":
        # Medium shot: Introduce physician John Snow studying records in 1854
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=-20, dy=-15, zoom=1.12)
        snow = render_ep003_human(
            "john_snow", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, seated=True,
            expr="composed", prop="case_ledger", arm_pose=42.0, blink=_slow_blink(local_t, 1.2),
        )
        _paste_grounded(canvas, snow, 780, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        draw_minimal_label(canvas, "DR. JOHN SNOW · 1854")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04F":
        # Medium shot: Snow visiting Soho household near Broad Street pump (1854)
        canvas = _cam_window(build_ep003_environment("soho_broad_street_1854"), dx=-10, dy=15, zoom=1.14)
        snow = render_ep003_human("john_snow", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, prop="case_ledger", expr="composed", arm_pose=38.0)
        res = render_ep003_human("london_resident", height_px=775, facing=-1, expr="concerned", arm_pose=22.0)
        _paste_grounded(canvas, snow, 690, 1035)
        _paste_grounded(canvas, res, 1250, 1035)
        draw_minimal_label(canvas, "SOHO · 1854")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04G":
        # Close-up detail: Snow's 1854 Soho spot map highlighting Broad Street pump
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=0, dy=-20, zoom=1.24)
        smap = render_soho_spot_map_card(width_px=960, highlight_pump=eu)
        _alpha_paste_clipped(canvas, smap, 480, 185)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04H":
        # Medium shot: Snow presenting evidence to skeptical Victorian medical officials
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=15, dy=0, zoom=1.12)
        snow = render_ep003_human("john_snow", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, prop="case_ledger", expr="composed", arm_pose=40.0)
        off1 = render_ep003_human("medical_official", height_px=805, facing=-1, expr="perplexed", arm_pose=12.0, head_tilt=4.0)
        off2 = render_ep003_human("mp_gentleman", height_px=785, facing=-1, expr="dignified", arm_pose=10.0)
        _paste_grounded(canvas, snow, 560, 1035)
        _paste_grounded(canvas, off1, 1180, 1035)
        _paste_grounded(canvas, off2, 1460, 1025)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04I":
        # Close-up memorial still life: Snow's closed 1854 notebook & portrait frame (died June 1858)
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=-40, dy=-30, zoom=1.28)
        d = ImageDraw.Draw(canvas, "RGBA")
        ink = hex_to_rgba(EP003_PALETTE["ink"], 245)
        # Framed oval portrait silhouette of John Snow (1813–1858) + closed Soho case ledger on desk
        d.rounded_rectangle([540, 220, 890, 650], radius=10, fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 245), outline=ink, width=4)
        snow_p = render_ep003_human("john_snow", height_px=540, facing=1, expr="composed")
        _alpha_paste_clipped(canvas, snow_p.crop((40, 0, snow_p.width - 40, int(snow_p.height * 0.56))), 585, 255)
        d.rounded_rectangle([960, 480, 1410, 740], radius=8, fill=hex_to_rgba(EP003_PALETTE["deep_river_teal"], 248), outline=ink, width=4)
        d.rectangle([1010, 535, 1360, 625], fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 245), outline=ink, width=2)
        d.text((1042, 565), "SOHO · 1854", fill=ink, font=load_archive_font("mono_medium", 30))
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "04J":
        # Transition back to summer 1858 Westminster
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=-20 + 25 * eu, dy=15, zoom=1.10)
        draw_minimal_label(canvas, "SUMMER 1858")
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 05 — THE SUMMER ARRIVES (THE WINDOW DILEMMA)
    # =======================================================================
    if sid == "05A":
        # Hot summer sun over 1858 Victorian city
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=30 - 30 * eu, dy=-25, zoom=1.03)
        canvas.alpha_composite(Image.new("RGBA", (OUT_W, OUT_H), (213, 172, 105, 34)))
        draw_minimal_label(canvas, "JUNE 1858")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05B":
        # Falling river levels and exposed sun-baked muddy banks
        canvas = _cam_window(build_ep003_environment("thames_riverbank_1858"), dx=-35 + 40 * eu, dy=35, zoom=1.05)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05C":
        # River traffic / boatman continuing under uncomfortable conditions
        canvas = _cam_window(build_ep003_environment("thames_shipping_crowded"), dx=20, dy=20, zoom=1.14)
        wkr = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, expr="disgusted_restrained", prop="handkerchief_nose")
        _paste_grounded(canvas, wkr, 640, 1045)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05D":
        # Wealthier residents departing London with luggage
        canvas = _cam_window(build_ep003_environment("victorian_street"), dx=-25, dy=15, zoom=1.14)
        tr1 = render_ep003_human("wealthy_traveler", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, top_hat=True, walk_phase=local_t * 3.4, prop="suitcase", expr="disgusted_restrained")
        tr2 = render_ep003_human("mp_gentleman", height_px=785, facing=1, top_hat=True, walk_phase=local_t * 3.4 + 1.1, prop="handkerchief_nose", expr="disgusted_restrained")
        _paste_grounded(canvas, tr2, 680 + 90 * eu, 1035)
        _paste_grounded(canvas, tr1, 1020 + 90 * eu, 1040)
        canvas.alpha_composite(build_foreground_frame_overlay("victorian_lamp_railing"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05E":
        # Stifling parliamentary chamber with closed windows & treated curtains
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=10, dy=-15, zoom=1.10)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, seated=True, expr="overheated", prop="parliament_papers", arm_pose=32.0)
        att = render_ep003_human("attendant", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, expr="exhausted", arm_pose=16.0)
        _paste_grounded(canvas, mp, 620, 1025)
        _paste_grounded(canvas, att, 1320, 1030)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05F":
        # Attendant opens the tall Gothic window
        env_k = "parliament_office_open" if u > 0.35 else "parliament_office"
        canvas = _cam_window(build_ep003_environment(env_k), dx=90, dy=-15, zoom=1.16)
        att = render_ep003_human("attendant", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="exhausted", arm_pose=62.0 * eu + 18.0)
        _paste_grounded(canvas, att, 1140, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05G":
        # Close-up: Politician immediately recoils from river smell!
        canvas = _cam_window(build_ep003_environment("parliament_office_open"), dx=-50, dy=-35, zoom=1.30)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="disgusted_restrained", prop="handkerchief_nose",
            torso_lean=-4.0 * eu, head_tilt=-5.0 * eu, pupil_dx=2.0,
        )
        _paste_human_eye_line(canvas, mp, 720, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05H":
        # Attendant promptly closes the window
        env_k = "parliament_office" if u > 0.35 else "parliament_office_open"
        canvas = _cam_window(build_ep003_environment(env_k), dx=90, dy=-15, zoom=1.16)
        att = render_ep003_human("attendant", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="exhausted", arm_pose=72.0 - 48.0 * eu)
        _paste_grounded(canvas, att, 1140, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05I":
        # Close-up: Overheated politician fanning himself with parliamentary paperwork
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=-40, dy=-35, zoom=1.30)
        fan = 18.0 * math.sin(local_t * 11.0)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="overheated", prop="parliament_papers", arm_pose=52.0 + fan,
            blink=_slow_blink(local_t, 0.7),
        )
        _paste_human_eye_line(canvas, mp, 740, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1360, 982, stack=4)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05J":
        # Deadpan close-up of attendant staring ahead ("He considers his career.")
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=80, dy=-30, zoom=1.32)
        att = render_ep003_human(
            "attendant", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=-1,
            expr="career_crisis", pupil_dx=0.0, shrug=2.0,
            blink=_slow_blink(local_t, 1.0),
        )
        _paste_human_eye_line(canvas, att, 980, eye_y=385)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "05K":
        # Cut back to indifferent river outside Parliament
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=25 - 25 * eu, dy=20, zoom=1.04)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 06 — EIGHTEEN DAYS
    # =======================================================================
    if sid == "06A":
        canvas = _cam_window(build_ep003_environment("westminster_thames_1858"), dx=-30 + 35 * eu, dy=10, zoom=1.06)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06B":
        # Recurring visual joke escalation: Attendant returns with HUGE mountain of lime-treated curtains!
        canvas = _cam_window(build_ep003_environment("parliament_chamber"), dx=-15, dy=10, zoom=1.15)
        att = render_ep003_human(
            "attendant", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1,
            walk_phase=local_t * 2.5 if u < 0.75 else 0.0,
            expr="career_crisis", prop="curtain_bundle_huge", arm_pose=48.0, torso_lean=6.0,
        )
        _paste_grounded(canvas, att, 820 + 60 * eu, 1050)
        canvas.alpha_composite(build_foreground_frame_overlay("gothic_window_frame"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06C":
        # Close-up of politician holding handkerchief ("The measure was insufficient.")
        canvas = _cam_window(build_ep003_environment("parliament_chamber"), dx=30, dy=-25, zoom=1.28)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=-1,
            expr="disgusted_restrained", prop="handkerchief_nose",
            pupil_dx=-1.5, blink=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, mp, 960, eye_y=385)
        canvas.alpha_composite(build_foreground_frame_overlay("gothic_window_frame"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06D":
        # Officials examining Metropolitan Board of Works plans
        canvas = _cam_window(build_ep003_environment("parliament_chamber"), dx=0, dy=10, zoom=1.12)
        m1 = render_ep003_human("mp_gentleman", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, prop="parliament_papers", expr="perplexed", arm_pose=38.0)
        m2 = render_ep003_human("medical_official", height_px=785, facing=-1, prop="rolled_plans", expr="composed", arm_pose=34.0)
        _paste_grounded(canvas, m1, 700, 1035)
        _paste_grounded(canvas, m2, 1220, 1035)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06E":
        # Clearly stylized satirical editorial sketch of moving Parliament elsewhere (never an authentic document)
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=0, dy=-25, zoom=1.26)
        d = ImageDraw.Draw(canvas, "RGBA")
        ink = hex_to_rgba(EP003_PALETTE["ink"], 245)
        d.rounded_rectangle([460, 195, 1460, 815], radius=10, fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 248), outline=ink, width=4)
        d.text((530, 232), "SATIRICAL SKETCH · RELOCATE?", fill=hex_to_rgba(EP003_PALETTE["archive_red"], 245), font=load_archive_font("mono_medium", 28))
        # Little cartoon sketch of MPs carrying benches into green countryside hills
        d.arc([530, 520, 1390, 860], start=180, end=360, fill=hex_to_rgba(EP003_PALETTE["muted_olive"], 220), width=42)
        mp_s = render_ep003_human("mp_gentleman", height_px=340, facing=1, top_hat=True, prop="suitcase", expr="dignified")
        _alpha_paste_clipped(canvas, mp_s, 840, 350)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06F":
        # Legislation moving through administrative approval
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=-20, dy=-20, zoom=1.16)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, seated=True, expr="composed", prop="parliament_papers", arm_pose=45.0)
        _paste_grounded(canvas, mp, 780, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1300, 982, stack=7)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06G":
        # 18-day calendar progression stamped LAW · 18 DAYS
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=-50, dy=-30, zoom=1.28)
        day_n = min(18, 8 + int(eu * 11.5))
        cal = render_eighteen_day_calendar(day_num=day_n, width_px=650, stamped=(u > 0.55))
        _alpha_paste_clipped(canvas, cal, 635, 225)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06H":
        # Return to politician having completed his contribution
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=15, dy=-20, zoom=1.15)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, seated=True, expr="exhausted", prop="handkerchief_low", arm_pose=28.0)
        _paste_grounded(canvas, mp, 760, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1300, 982, stack=3)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06I":
        # Attendant looks warily toward the closed river window
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=85, dy=-15, zoom=1.18)
        att = render_ep003_human("attendant", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="perplexed", pupil_dx=2.0, arm_pose=18.0)
        _paste_grounded(canvas, att, 1080, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "06J":
        # Close-up shared deadpan expression ("Preferably in another building.")
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=30, dy=-35, zoom=1.26)
        mp = render_ep003_human("mp_gentleman", height_px=1480, facing=1, seated=True, expr="disgusted_restrained", prop="handkerchief_nose")
        att = render_ep003_human("attendant", height_px=1450, facing=-1, expr="career_crisis", blink=_slow_blink(local_t, 0.9))
        _paste_human_eye_line(canvas, mp, 560, eye_y=400, seated=True)
        _paste_human_eye_line(canvas, att, 1340, eye_y=390)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 07 — SOMEONE COMPETENT ARRIVES (JOSEPH BAZALGETTE)
    # =======================================================================
    if sid == "07A":
        # Medium shot introducing Joseph Bazalgette at his drawing table
        canvas = _cam_window(build_ep003_environment("engineering_office"), dx=-20, dy=-10, zoom=1.10)
        baz = render_ep003_human(
            "bazalgette", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1,
            expr="composed", prop="drafting_compass", arm_pose=42.0, blink=_slow_blink(local_t, 1.2),
        )
        _paste_grounded(canvas, baz, 820, 1045)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        draw_minimal_label(canvas, "JOSEPH BAZALGETTE")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07B":
        # Close-up of plans and drafting instruments
        canvas = _cam_window(build_ep003_environment("engineering_office"), dx=-110, dy=-35, zoom=1.30)
        baz = render_ep003_human(
            "bazalgette", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            expr="composed", prop="drafting_compass", arm_pose=48.0 + 6.0 * eu, pupil_dx=1.4,
        )
        _paste_human_eye_line(canvas, baz, 740, eye_y=385)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07C":
        # Wide attractive city cross-section showing local drains connecting to intercepting sewers
        canvas = _cam_window(build_ep003_environment("intercepting_sewer_cutaway"), dx=-40 + 50 * eu, dy=0, zoom=1.02)
        draw_minimal_label(canvas, "INTERCEPTING SEWERS")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07D":
        # Medium zoom on gravity-driven eastward flow and pumping station lift
        canvas = _cam_window(build_ep003_environment("intercepting_sewer_cutaway"), dx=110, dy=40, zoom=1.20)
        d = ImageDraw.Draw(canvas, "RGBA")
        for k in range(3):
            fx = int(340 + ((eu * 900 + k * 300) % 1050))
            fy = int(660 + fx * 0.06)
            d.ellipse([fx - 16, fy - 9, fx + 16, fy + 9], fill=hex_to_rgba(EP003_PALETTE["warm_lamplight"], 210))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07E":
        # Close-up return to Bazalgette holding rolled plans ("He responds by drawing plans. I find this encouraging.")
        canvas = _cam_window(build_ep003_environment("engineering_office"), dx=20, dy=-30, zoom=1.28)
        baz = render_ep003_human(
            "bazalgette", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            expr="relieved" if u > 0.55 else "composed", prop="rolled_plans",
            arm_pose=38.0, blink=_slow_blink(local_t, 1.0),
        )
        _paste_human_eye_line(canvas, baz, 840, eye_y=385)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07F":
        # Medium shot: 1859 construction begins — Bazalgette & foreman at excavation site
        canvas = _cam_window(build_ep003_environment("street_excavation_1859"), dx=-20, dy=-10, zoom=1.14)
        baz = render_ep003_human("bazalgette", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, top_hat=True, prop="rolled_plans", expr="composed", arm_pose=38.0)
        wkr = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, prop="brick_trowel", expr="composed", arm_pose=28.0)
        _paste_grounded(canvas, baz, 660, 1035)
        _paste_grounded(canvas, wkr, 1260, 1035)
        draw_minimal_label(canvas, "1859")
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07G":
        # Wide street excavation with multiple workers
        canvas = _cam_window(build_ep003_environment("street_excavation_1859"), dx=-30 + 40 * eu, dy=10, zoom=1.02)
        w1 = render_ep003_human("construction_worker", height_px=585, facing=1, walk_phase=local_t * 3.0, prop="water_pail")
        w2 = render_ep003_human("construction_worker", height_px=600, facing=-1, prop="brick_trowel", arm_pose=42.0 + 12.0 * math.sin(local_t * 4.0))
        _paste_grounded(canvas, w1, 560 + 60 * eu, 1020)
        _paste_grounded(canvas, w2, 1460, 1025)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07H":
        # Medium shot: Bricklayers building an arched Portland-cement brick tunnel
        canvas = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=-25, dy=15, zoom=1.14)
        w1 = render_ep003_human("construction_worker", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, prop="brick_trowel", arm_pose=48.0 + 14.0 * math.sin(local_t * 4.5), expr="composed")
        w2 = render_ep003_human("construction_worker", height_px=770, facing=-1, prop="oil_lantern", arm_pose=32.0, expr="composed")
        _paste_grounded(canvas, w1, 680, 1050)
        _paste_grounded(canvas, w2, 1340, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07I":
        # Close-up camera angle: Worker laying brick into tunnel arch
        canvas = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=-90, dy=-35, zoom=1.30)
        wkr = render_ep003_human(
            "construction_worker", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1,
            prop="brick_trowel", arm_pose=56.0 - 12.0 * eu, expr="composed",
            blink=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, wkr, 780, eye_y=390)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07J":
        # Wide underground brick tunnel reveal with warm lamplight
        canvas = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=0, dy=0, zoom=1.02 + 0.03 * eu)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "07K":
        # Medium shot: Bazalgette inspecting the brick tunnel with oil lantern
        canvas = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=20, dy=15, zoom=1.15)
        baz = render_ep003_human(
            "bazalgette", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, top_hat=True,
            prop="oil_lantern", arm_pose=42.0, expr="relieved", blink=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, baz, 740, 1050)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 08 — AN UNDERGROUND CITY & VICTORIAN PUMPING PALACES
    # =======================================================================
    if sid == "08A":
        # Old pre-embankment waterfront
        canvas = _cam_window(build_ep003_environment("thames_riverbank_1858"), dx=-35 + 35 * eu, dy=10, zoom=1.03)
        canvas.alpha_composite(build_foreground_frame_overlay("thames_stone_parapet"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08B":
        # Embankment construction transition with workers
        canvas = _cam_window(build_ep003_environment("street_excavation_1859"), dx=30, dy=15, zoom=1.14)
        w1 = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, prop="brick_trowel", arm_pose=44.0)
        w2 = render_ep003_human("bazalgette", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, top_hat=True, prop="rolled_plans", arm_pose=34.0)
        _paste_grounded(canvas, w1, 680, 1035)
        _paste_grounded(canvas, w2, 1260, 1035)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08C":
        # Respectful illustration of disruption to riverside wharfinger / resident losing direct river access
        canvas = _cam_window(build_ep003_environment("thames_riverbank_1858"), dx=25, dy=15, zoom=1.16)
        wharf = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, expr="concerned", prop="case_ledger", arm_pose=28.0)
        res = render_ep003_human("london_resident", height_px=785, facing=1, expr="observant", prop="shopping_basket")
        _paste_grounded(canvas, wharf, 700, 1040)
        _paste_grounded(canvas, res, 1120, 1040)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08D":
        # Wide reveal of completed granite Thames Embankment scene
        canvas = _cam_window(build_ep003_environment("thames_embankment_1875"), dx=-35 + 45 * eu, dy=0, zoom=1.03)
        ped = render_ep003_human("mp_gentleman", height_px=585, facing=1, top_hat=True, walk_phase=local_t * 2.6, expr="relieved")
        _paste_grounded(canvas, ped, 760 + 70 * eu, 1030)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08E":
        # Layered cutaway beneath pedestrian (roadway, pipe gallery, low-level sewer, District railway)
        canvas = _cam_window(build_ep003_environment("embankment_layered_cutaway"), dx=-25 + 35 * eu, dy=10, zoom=1.02)
        ped = render_ep003_human("london_resident", height_px=275, facing=1, walk_phase=local_t * 2.6, prop="shopping_basket")
        _paste_grounded(canvas, ped, 520 + 60 * eu, 485)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08F":
        # Wide reveal: Ornate Victorian Crossness pumping station interior ('Cathedral of Sewage')
        canvas = _cam_window(build_ep003_environment("pumping_station_cathedral"), dx=-35 + 40 * eu, dy=0, zoom=1.02)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08G":
        # Close-up of ornate cast-iron columns, brass spandrels, brickwork & warm light
        canvas = _cam_window(build_ep003_environment("pumping_station_cathedral"), dx=-140, dy=-120, zoom=1.34)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08H":
        # Scale reveal through worker standing beside monumental beam engine flywheel
        canvas = _cam_window(build_ep003_environment("pumping_station_cathedral"), dx=90, dy=35, zoom=1.12)
        wkr = render_ep003_human("construction_worker", height_px=640, facing=1, prop="oil_lantern", expr="relieved")
        _paste_grounded(canvas, wkr, 980, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "08I":
        # Comedic admiration hold on the unexpectedly grand Victorian sewer cathedral
        canvas = _cam_window(build_ep003_environment("pumping_station_cathedral"), dx=10, dy=10, zoom=1.08)
        baz = render_ep003_human("bazalgette", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=1, prop="rolled_plans", expr="relieved", arm_pose=26.0)
        _paste_grounded(canvas, baz, 620, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 09 — THE EVIDENCE BECOMES DIFFICULT TO IGNORE (1866 & 1875)
    # =======================================================================
    if sid == "09A":
        # Date transition: 1866
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=0, dy=-20, zoom=1.24)
        draw_minimal_label(canvas, "1866", accent_hex=EP003_PALETTE["archive_red"], font_size=40)
        emap = render_east_london_1866_map(width_px=880)
        _alpha_paste_clipped(canvas, emap, 520, 220)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09B":
        # Restrained map of East London unconnected district
        canvas = _cam_window(build_ep003_environment("engineering_office"), dx=0, dy=-15, zoom=1.22)
        emap = render_east_london_1866_map(width_px=960)
        _alpha_paste_clipped(canvas, emap, 480, 190)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09C":
        # Public health inspector examining East London water records (NOT John Snow, who died 1858!)
        canvas = _cam_window(build_ep003_environment("engineering_office"), dx=-20, dy=-10, zoom=1.15)
        insp = render_ep003_human("medical_official", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, prop="case_ledger", expr="concerned", arm_pose=42.0)
        _paste_grounded(canvas, insp, 780, 1045)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09D":
        # Archival callback to Dr. John Snow's 1854 notebook beside 1866 East London findings
        canvas = _cam_window(build_ep003_environment("physician_study_1854"), dx=15, dy=-25, zoom=1.26)
        smap = render_soho_spot_map_card(width_px=640, highlight_pump=1.0)
        _alpha_paste_clipped(canvas, smap, 340, 260)
        d = ImageDraw.Draw(canvas, "RGBA")
        ink = hex_to_rgba(EP003_PALETTE["ink"], 245)
        d.rounded_rectangle([1040, 340, 1540, 720], radius=8, fill=hex_to_rgba(EP003_PALETTE["deep_river_teal"], 248), outline=ink, width=4)
        d.rectangle([1085, 405, 1495, 510], fill=hex_to_rgba(EP003_PALETTE["parchment_light"], 248), outline=ink, width=2)
        d.text((1115, 442), "J. SNOW · 1854", fill=ink, font=load_archive_font("mono_medium", 28))
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09E":
        # Workers completing sections of the network
        canvas = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=15, dy=15, zoom=1.14)
        w1 = render_ep003_human("construction_worker", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, prop="brick_trowel", expr="relieved", arm_pose=44.0)
        baz = render_ep003_human("bazalgette", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, prop="rolled_plans", expr="relieved", arm_pose=30.0)
        _paste_grounded(canvas, w1, 680, 1050)
        _paste_grounded(canvas, baz, 1280, 1035)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09F":
        # Date transition: 1875 completion stamp
        canvas = _cam_window(build_ep003_environment("thames_embankment_1875"), dx=0, dy=-15, zoom=1.18)
        draw_minimal_label(canvas, "COMPLETED · 1875", accent_hex=EP003_PALETTE["deep_river_teal"], font_size=36)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09G":
        # Wide improved central waterfront (1875 — Westminster Clock Tower now completed!)
        canvas = _cam_window(build_ep003_environment("thames_embankment_1875"), dx=-35 + 45 * eu, dy=0, zoom=1.02)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "09H":
        # Historical brick sewer tunnel smoothly cross-dissolving to modern inspection lighting
        hist = _cam_window(build_ep003_environment("brick_sewer_tunnel"), dx=0, dy=0, zoom=1.06)
        mod = _cam_window(build_ep003_environment("brick_sewer_tunnel_modern"), dx=0, dy=0, zoom=1.06)
        canvas = Image.blend(hist, mod, eu)
        canvas.alpha_composite(build_foreground_frame_overlay("sewer_brick_arch"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    # =======================================================================
    # SEGMENT 10 — ARCHIVE CONCLUSION & WINDOW CALLBACK + OUTRO
    # =======================================================================
    if sid == "10A":
        # Medium shot: London resident walking comfortably beside clean Thames Embankment
        canvas = _cam_window(build_ep003_environment("thames_embankment_1875"), dx=-20 + 25 * eu, dy=15, zoom=1.14)
        res = render_ep003_human(
            "london_resident", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1,
            walk_phase=local_t * 2.6, expr="relieved", prop="shopping_basket",
            blink=_slow_blink(local_t, 1.1),
        )
        _paste_grounded(canvas, res, 780 + 80 * eu, 1050)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10B":
        # Wide shot: Boats, pedestrians and layered architecture along clean Thames
        canvas = _cam_window(build_ep003_environment("thames_embankment_1875"), dx=-35 + 40 * eu, dy=0, zoom=1.02)
        res = render_ep003_human("london_resident", height_px=585, facing=1, walk_phase=local_t * 2.5, prop="shopping_basket", expr="relieved")
        gent = render_ep003_human("mp_gentleman", height_px=595, facing=-1, top_hat=True, walk_phase=local_t * 2.3, expr="relieved")
        _paste_grounded(canvas, res, 660 + 55 * eu, 1030)
        _paste_grounded(canvas, gent, 1380 - 55 * eu, 1030)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10C":
        # Dignified tribute tableau of Bazalgette and construction workers
        canvas = _cam_window(build_ep003_environment("pumping_station_cathedral"), dx=-15, dy=15, zoom=1.12)
        baz = render_ep003_human("bazalgette", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, prop="rolled_plans", expr="relieved", arm_pose=32.0)
        w1 = render_ep003_human("construction_worker", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, prop="brick_trowel", expr="relieved", arm_pose=24.0)
        _paste_grounded(canvas, baz, 690, 1050)
        _paste_grounded(canvas, w1, 1230, 1040)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10D":
        # Return to parliamentary gentleman at Westminster desk
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=10, dy=-20, zoom=1.14)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, seated=True, expr="composed", prop="parliament_papers", arm_pose=36.0)
        _paste_grounded(canvas, mp, 760, 1025)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        _draw_desk_water_glass_and_papers(canvas, 1300, 982, stack=3)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10E":
        # Close-up: MP pockets handkerchief and looks toward the window
        canvas = _cam_window(build_ep003_environment("parliament_office"), dx=35, dy=-35, zoom=1.28)
        mp = render_ep003_human(
            "mp_gentleman", height_px=CLOSEUP_HUMAN_FULL_RIG_PX, facing=1, seated=True,
            expr="composed", prop="none", pupil_dx=2.0, head_tilt=2.0 * eu,
            blink=_slow_blink(local_t, 0.8),
        )
        _paste_human_eye_line(canvas, mp, 760, eye_y=385, seated=True)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10F":
        # Final callback payoff: Attendant swings the window open onto clean fresh river air!
        env_k = "parliament_office_open" if u > 0.28 else "parliament_office"
        canvas = _cam_window(build_ep003_environment(env_k), dx=95, dy=-15, zoom=1.16)
        att = render_ep003_human("attendant", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="relieved", arm_pose=24.0 + 48.0 * eu)
        _paste_grounded(canvas, att, 1140, 1045)
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10G":
        # Both characters remain comfortably still in quiet relief ("For once, this is a reasonably good decision.")
        canvas = _cam_window(build_ep003_environment("parliament_office_open"), dx=40, dy=-15, zoom=1.12)
        mp = render_ep003_human("mp_gentleman", height_px=MEDIUM_CLOSE_HUMAN_PX, facing=1, expr="relieved", prop="water_glass", arm_pose=32.0)
        att = render_ep003_human("attendant", height_px=MEDIUM_HUMAN_HEIGHT_PX, facing=-1, expr="relieved", arm_pose=14.0, blink=_slow_blink(local_t, 0.9))
        _paste_grounded(canvas, mp, 660, 1045)
        _paste_grounded(canvas, att, 1290, 1040)
        canvas.alpha_composite(build_foreground_frame_overlay("office_desk_edge"))
        canvas.alpha_composite(ep003_frame_chrome())
        return canvas.convert("RGB")

    if sid == "10H":
        return _last_frame_of_10h()

    # =======================================================================
    # PERMANENT ARCHIVE OUTRO & END SCREEN (10I, 10J, 10K)
    # =======================================================================
    outro_shots = [s for s in shots if s["shot_id"] in ("10I", "10J", "10K")]
    f_o0 = outro_shots[0]["start_frame"]
    f_o1 = outro_shots[-1]["end_frame"]
    local_t_outro = max(0.0, (frame_idx - f_o0) / float(FPS))
    total_dur_outro = max(1.0, (f_o1 - f_o0) / float(FPS))
    outro_rgb = render_archive_outro_frame(local_t_outro, total_dur_outro, EP003_BRANDING_CONFIG)
    if local_t_outro < 0.45:
        outro_rgb = Image.blend(_last_frame_of_10h(), outro_rgb, _ease(local_t_outro / 0.45))
    return outro_rgb
