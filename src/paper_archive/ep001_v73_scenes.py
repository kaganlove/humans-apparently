"""V7.3 — Episode 001 Final Release Scene Dispatcher (1920x1080 @ 24 fps).

Integrates:
1. Cold Open (`01A`) -> Reusable Animated Paper Archive Intro (`INTRO`, `src/paper_archive/branding.py`) ->
   Seamless cross-dissolve into `01B` subterranean cutaway.
2. Cleanly aligned `06A/06B` and non-repetitive `07A/07B` ('A rather generous rounding error').
3. Episode closing observation (`10A/10B`) -> Smooth dissolve into Reusable Paper Archive Outro & End-Screen (`OUTRO`).
4. Preserves `ep001_v72_scenes.py` 100% intact for V7.2 comparison and unit tests.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw

from .branding import (
    ArchiveBrandingConfig,
    render_archive_intro_frame,
    render_archive_outro_frame,
)
from .characters import (
    POSE_LIBRARY,
    CharacterPose,
    render_character_sprite,
    render_cutout_goat,
)
from .ep001_scenes import (
    _build_seg01_descent_plate,
    _build_seg10_twilight_plate,
    _calm_cam_curve,
    _place_grounded_character,
)
from .ep001_v72_scenes import (
    _build_v72_basement_window_room,
    _build_v72_stables_and_church_clean,
    _delegate_to_v71_dc_scene,
)
from .palette import PALETTE, hex_to_rgb
from .scenes import (
    FPS,
    OUT_H,
    OUT_W,
    _crop_parallax_layer,
    _style_frame_chrome,
    _world_to_screen,
    cosine_ease,
)
from .v71_directors_cut import _draw_minimal_tag

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

EP001_BRANDING_CONFIG = ArchiveBrandingConfig(
    entry_number=1,
    entry_code="001",
    entry_spoken_word="one",
    episode_title="The City Humans Built Beneath Their Own City",
    historical_subject="Derinkuyu",
    artifact_id="derinkuyu_stone_wheel",
    end_screen_layout="standard_right_mat",
)


@lru_cache(maxsize=1)
def load_ep001_v73_timeline() -> Dict[str, Any]:
    p = PROJECT_ROOT / "episodes" / "ep001_derinkuyu" / "review" / "timeline_v7_3.json"
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _first_frame_of_01b() -> Image.Image:
    plate = _build_seg01_descent_plate()
    canvas = plate.crop((220, 760, 220 + OUT_W, 760 + OUT_H)).copy()
    ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="parcel_hold", facing=-1)
    espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
    ey = 1730 - 760 - int(195 * 0.905)
    canvas.alpha_composite(espr, (1640 - 220, ey))
    d = ImageDraw.Draw(canvas, "RGBA")
    _draw_minimal_tag(d, (52, 46), "~40–50 m FLOORS · ~85 m WELL DEPTH", PALETTE["teal_deep"])
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")


@lru_cache(maxsize=1)
def _last_frame_of_10b() -> Image.Image:
    canvas = _build_seg10_twilight_plate().copy()
    d = ImageDraw.Draw(canvas, "RGBA")
    ochre = hex_to_rgb(PALETTE["ochre_glow"])
    d.ellipse([765, 435, 835, 505], fill=(*ochre, 42))
    d.ellipse([1005, 442, 1075, 512], fill=(*ochre, 42))
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")


def render_ep001_v73_frame(frame_idx: int) -> Image.Image:
    tl = load_ep001_v73_timeline()
    shots: List[Dict[str, Any]] = tl["shots"]
    sh = shots[-1]
    for cand in shots:
        if cand["start_frame"] <= frame_idx < cand["end_frame"]:
            sh = cand
            break

    sid = sh["shot_id"]
    local_f = frame_idx - sh["start_frame"]
    local_t = local_f / float(FPS)
    u_shot = min(1.0, max(0.0, local_f / float(max(1, sh["frame_count"] - 1))))
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])

    # 1. Cold Open (01A): Sunlit Cappadocian village lane dropping straight through bedrock
    if sid == "01A":
        plate = _build_seg01_descent_plate()
        u_desc = _calm_cam_curve(u_shot, hold_in=0.34, hold_out=0.14)
        top_y = int(round(20 + 960 * u_desc))
        left_x = int(round(240 - 30 * cosine_ease(u_shot)))
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()

        if top_y < 520:
            v_pose = CharacterPose(
                outfit="villager_1963", expression="deadpan_neutral", hand_front="relaxed_hang",
                facing=1, hip_front=11.0 * math.sin(local_t * 3.4), hip_back=-11.0 * math.sin(local_t * 3.4),
            )
            vspr = render_character_sprite(v_pose, style_mode="cutout", height_px=185)
            canvas.alpha_composite(vspr, (int(510 + local_t * 24.0) - left_x, 682 - top_y - int(185 * 0.905)))

        if top_y > 360:
            gy = 1010 - top_y - int(130 * 0.90)
            if -140 < gy < OUT_H:
                canvas.alpha_composite(render_cutout_goat(facing=1, brace=0, height_px=130), (690 - left_x, gy))
            kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=210)
            ky = 1360 - top_y - int(210 * 0.905)
            if -220 < ky < OUT_H:
                canvas.alpha_composite(kspr, (870 - left_x - int(local_t * 8.0), ky))

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 2. Permanent Animated Paper Archive Intro (dissolving seamlessly into 01B over final 12%)
    if sid == "INTRO":
        return render_archive_intro_frame(u_shot, EP001_BRANDING_CONFIG, transition_target_rgb=_first_frame_of_01b())

    # 3. Seg 01 Body Continuation (01B & 01C)
    if sid == "01B":
        plate = _build_seg01_descent_plate()
        u_pan = _calm_cam_curve(u_shot, 0.16, 0.22)
        top_y = int(round(760 + 340 * u_pan))
        left_x = 220
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="parcel_hold", facing=-1, hip_front=8.0 * math.sin(local_t * 3.2))
        espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
        ey = 1730 - top_y - int(195 * 0.905)
        if -190 < ey < OUT_H:
            canvas.alpha_composite(espr, (int(1640 - local_t * 14.0) - left_x, ey))
        d = ImageDraw.Draw(canvas, "RGBA")
        _draw_minimal_tag(d, (52, 46), "~40–50 m FLOORS · ~85 m WELL DEPTH", PALETTE["teal_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "01C":
        plate = _build_v72_basement_window_room()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.34)
        cam_x = -25.0 + 45.0 * u_cam
        cam_y = 28.0 + 14.0 * u_cam
        zoom = 1.14 + 0.06 * u_cam
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.90, zoom=zoom)
        d = ImageDraw.Draw(canvas, "RGBA")

        wsx, wsy, wz = _world_to_screen(1350.0, 635.0, cam_x, cam_y, parallax=0.90, zoom=zoom)
        half_w = int(140 * wz)
        half_h = int(145 * wz)
        u_open = cosine_ease(min(1.0, max(0.0, (u_shot - 0.16) / 0.22)))
        wood = hex_to_rgb(PALETTE["ochre_umber"])
        if u_open < 0.5:
            cov_w = int(round(half_w * (1.0 - 1.5 * u_open)))
            lx0, lx1 = wsx - half_w, wsx - half_w + max(20, cov_w)
            rx0, rx1 = wsx + half_w - max(20, cov_w), wsx + half_w
        else:
            out_w = int(round(56 * wz * ((u_open - 0.5) * 2.0) + 18 * wz))
            lx0, lx1 = wsx - half_w - out_w, wsx - half_w
            rx0, rx1 = wsx + half_w, wsx + half_w + out_w
        d.rectangle([lx0, wsy - half_h, lx1, wsy + half_h], fill=wood, outline=ink_rgb, width=3)
        d.rectangle([rx0, wsy - half_h, rx1, wsy + half_h], fill=wood, outline=ink_rgb, width=3)
        for sy_slat in range(wsy - half_h + 24, wsy + half_h - 18, 26):
            d.line([(lx0 + 6, sy_slat), (lx1 - 6, sy_slat)], fill=ink_rgb, width=2)
            d.line([(rx0 + 6, sy_slat), (rx1 - 6, sy_slat)], fill=ink_rgb, width=2)

        blink = 6.8 if (0.54 <= u_shot <= 0.58 or 0.78 <= u_shot <= 0.82) else (3.6 if u_shot >= 0.58 else 0.5)
        side = cosine_ease(min(1.0, max(0.0, (u_shot - 0.55) / 0.16)))
        kp = CharacterPose(
            outfit="keeper_terracotta",
            expression="weary_side_eye" if u_shot >= 0.55 else "deadpan_neutral",
            hand_front="brace_push" if u_shot < 0.42 else "relaxed_hang",
            prop_front="cup" if u_shot >= 0.42 else "none",
            facing=1,
            sh_front=-52.0 * (1.0 - cosine_ease(min(1.0, max(0.0, (u_shot - 0.36) / 0.15)))) + 10.0,
            pupil_dx=4.5 - 8.8 * side,
            lid_drop=blink,
            brow_tilt=-6.0 * side,
            shoulder_shrug=-2.5 * side,
        )
        _place_grounded_character(canvas, kp, 1085.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=470)
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 4. Cleanly Aligned Seg 06 & Non-Repetitive Seg 07
    if sid == "06A":
        canvas = _build_v72_stables_and_church_clean().copy()
        goat = render_cutout_goat(facing=-1, brace=1 if int(local_t * 1.5) % 2 == 0 else 0, height_px=165)
        canvas.alpha_composite(goat, (575, 465 - int(165 * 0.90)))
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point", facing=1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=240)
        canvas.alpha_composite(espr, (1160, 465 - int(240 * 0.905)))
        kp = CharacterPose(outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="lantern", facing=1, hip_front=8.0 * math.sin(local_t * 2.8))
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=270)
        canvas.alpha_composite(kspr, (int(620 + local_t * 14.0), 995 - int(270 * 0.905)))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "06B":
        return _delegate_to_v71_dc_scene("DC_04", u_shot, sh["frame_count"])
    if sid == "07A":
        return _delegate_to_v71_dc_scene("DC_05", u_shot, sh["frame_count"])
    if sid == "07B":
        return _delegate_to_v71_dc_scene("DC_06", u_shot, sh["frame_count"])

    # 5. Seg 10 Closing Observation (10A & 10B)
    if sid == "10A":
        plate = _build_seg01_descent_plate()
        u_pull = _calm_cam_curve(u_shot, 0.14, 0.22)
        top_y = int(round(1020 - 480 * u_pull))
        left_x = 240
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()
        cast_placements = [
            (POSE_LIBRARY["idle_lantern"], 780, 1360, 195),
            (CharacterPose(outfit="provisioner_teal", prop_front="goblet", facing=-1), 1560, 1360, 190),
            (CharacterPose(outfit="mason_tunic", prop_front="pickaxe", facing=1), 820, 1730, 190),
            (POSE_LIBRARY["courier_parcel_wait"], 1490, 1730, 190),
        ]
        for cpose, wx, wy, ch in cast_placements:
            sy = wy - top_y - int(ch * 0.905)
            if -200 < sy < OUT_H:
                canvas.alpha_composite(render_character_sprite(cpose, style_mode="cutout", height_px=ch), (wx - left_x, sy))
        gy = 1010 - top_y - int(135 * 0.90)
        if -150 < gy < OUT_H:
            canvas.alpha_composite(render_cutout_goat(facing=1, brace=0, height_px=135), (710 - left_x, gy))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "10B":
        canvas = _build_seg10_twilight_plate().copy()
        d = ImageDraw.Draw(canvas, "RGBA")
        glow_a = int(38 + 18 * math.sin(local_t * 2.2))
        ochre = hex_to_rgb(PALETTE["ochre_glow"])
        d.ellipse([765, 435, 835, 505], fill=(*ochre, glow_a))
        d.ellipse([1005, 442, 1075, 512], fill=(*ochre, glow_a))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 6. Permanent Illustrated Archive Outro & Unobstructed End-Screen (OUTRO)
    if sid == "OUTRO":
        outro_rgb = render_archive_outro_frame(local_t, sh["duration_sec"], EP001_BRANDING_CONFIG)
        if local_t < 0.45:
            blend_u = cosine_ease(local_t / 0.45)
            return Image.blend(_last_frame_of_10b(), outro_rgb, blend_u)
        return outro_rgb

    # Fallback for storyboard midpoint sampling on reused V7.2 segments (`02A..05C`, `08A..09B`)!
    from .ep001_v72_scenes import load_ep001_v72_timeline, render_ep001_v72_frame

    tl72 = load_ep001_v72_timeline()
    sh72 = next(x for x in tl72["shots"] if x["shot_id"] == sid)
    mapped_f = sh72["start_frame"] + min(sh72["frame_count"] - 1, int(round(u_shot * (sh72["frame_count"] - 1))))
    return render_ep001_v72_frame(mapped_f)
