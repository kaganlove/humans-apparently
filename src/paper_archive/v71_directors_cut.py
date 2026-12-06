"""V7.1 — Entertainment-First Director's Cut Scene Engine (68-72s Controlled Preview @ 1920x1080p24).

Replaces V7's presentation banners and static statistical slides with character-driven historical comedy,
background gags, delayed reactions, progressive crowd staging, and >90% reduction in on-screen text.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

from .characters import (
    POSE_LIBRARY,
    CharacterPose,
    lerp_pose,
    render_character_sprite,
    render_cutout_goat,
)
from .ep001_scenes import (
    _build_seg06_winery_plate,
    _build_seg07_neighbors_plate,
    _calm_cam_curve,
    _place_grounded_character,
)
from .palette import PALETTE, hex_to_rgb, load_archive_font
from .scenes import (
    FPS,
    OUT_H,
    OUT_W,
    _crop_parallax_layer,
    _style_frame_chrome,
    _world_to_screen,
    build_shot2_layers,
    cosine_ease,
)
from .scenes_v61 import build_v61_reception_layers, build_v61_threshold_layers


def _draw_minimal_tag(
    draw: ImageDraw.ImageDraw,
    pos_xy: Tuple[int, int],
    label: str,
    accent_hex: str = PALETTE["teal_deep"],
) -> None:
    """Minimalist 2-4 word diegetic/archival pill tag (replaces V7's giant banners & paragraph cards!)."""
    x0, y0 = pos_xy
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    acc = hex_to_rgb(accent_hex)
    bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 238)
    font = load_archive_font("mono_medium", 24)
    bb = draw.textbbox((0, 0), label, font=font)
    w = (bb[2] - bb[0]) + 34
    h = 48
    draw.rounded_rectangle([x0 + 3, y0 + 4, x0 + w + 3, y0 + h + 4], radius=6, fill=(16, 19, 22, 95))
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=6, fill=bg, outline=ink, width=3)
    draw.text((x0 + 17, y0 + 10), label, fill=acc, font=font)


@lru_cache(maxsize=1)
def _reception_clean_layers() -> Dict[str, Image.Image]:
    """Reuse V6.1 reception corridor with subtle diegetic stone knocking-tag."""
    return build_v61_reception_layers()


def build_v71_shot_schedule(narration_dur_sec: float) -> Tuple[List[Dict[str, Any]], float, int]:
    """
    Build the 6-scene Entertainment-First Director's Cut timeline (~68s total):
    - 2.2s atmospheric foley + visual setup lead-in before speech starts
    - Synced across the 3 paragraphs of the V7.1 audition excerpt
    - 3.4s silent deadpan neighbor reaction & water-drip payoff tail
    """
    lead_in = 2.20
    tail_hold = 3.40
    tot_raw = lead_in + narration_dur_sec + tail_hold
    total_frames = int(round(tot_raw * FPS))
    total_sec = total_frames / float(FPS)

    # Proportional splits aligned cleanly to the 3 spoken paragraphs of audition_excerpt_v7_1:
    # Para 1 (Stone door & parcel): 0.00 .. 0.41 of speech
    # Para 2 (Livestock, church & winery priorities): 0.41 .. 0.66 of speech
    # Para 3 (20,000 vs ~2,000 Tanasi crowd & week-3 neighbor chewing): 0.66 .. 1.00 of speech
    t_sp0 = lead_in
    t_s1_end = t_sp0 + narration_dur_sec * 0.165   # Rolling stone door + background vintner callback
    t_s2_end = t_sp0 + narration_dur_sec * 0.285   # Brief kinetic choke-tunnel cutaway (only ~7s!)
    t_s3_end = t_sp0 + narration_dur_sec * 0.435   # Courier knock, spy-shutter & parcel set-down
    t_s4_end = t_sp0 + narration_dur_sec * 0.675   # Winery celebration vs exhausted background mason
    t_s5_end = t_sp0 + narration_dur_sec * 0.885   # Progressive 2 -> 11+goat crowd demonstration in 4m2 room
    t_s6_end = total_sec                           # Two cramped neighbors & loud chewing side-eye payoff

    raw_defs = [
        ("DC_01", "character_and_environment", 0.0, t_s1_end, 0, "Subterranean threshold: Eirene carries grapes in background while Nikephoros heaves stone disc shut"),
        ("DC_02", "animated_cutaway", t_s1_end, t_s2_end, 3, "Kinetic bottleneck cutaway: stooped intruders bump helmets single-file; '~55 m AIR SHAFT'"),
        ("DC_03", "character_comedy", t_s2_end, t_s3_end, 0, "Courier taps stone, waits through delayed spy-hole shutter close, sets parcel down, glances sideways"),
        ("DC_04", "character_comedy", t_s3_end, t_s4_end, 0, "Rock-cut winery: exhausted mason hauls bucket behind vintner & Keeper toasting the vintage"),
        ("DC_05", "character_crowd_demo", t_s4_end, t_s5_end, 7, "4m2 chamber progressively crowds from 2 residents (~2,000) to 10+goat ('20,000? UNVERIFIED') and back"),
        ("DC_06", "character_comedy", t_s5_end, t_s6_end, 0, "Week three in a 4m2 cave: neighbor chews rhythmically; companion slowly inches toward bare rock wall"),
    ]

    shots: List[Dict[str, Any]] = []
    for i, (sid, cat, a, b, words, desc) in enumerate(raw_defs):
        f0 = 0 if i == 0 else shots[i - 1]["end_frame"]
        f1 = total_frames if i == len(raw_defs) - 1 else int(round(b * FPS))
        shots.append({
            "shot_id": sid,
            "category": cat,
            "start_frame": f0,
            "end_frame": f1,
            "frame_count": f1 - f0,
            "start_sec": round(f0 / float(FPS), 4),
            "end_sec": round(f1 / float(FPS), 4),
            "duration_sec": round((f1 - f0) / float(FPS), 4),
            "explanatory_word_count": words,
            "description": desc,
        })
    return shots, total_sec, total_frames


def build_v71_foley_cues(shots: List[Dict[str, Any]]) -> List[Tuple[float, str, Dict[str, Any]]]:
    """Timestamped subtle procedural environmental sound cues aligned to physical character actions."""
    s = {sh["shot_id"]: sh for sh in shots}
    s1, s2, s3, s4, s5, s6 = s["DC_01"], s["DC_02"], s["DC_03"], s["DC_04"], s["DC_05"], s["DC_06"]
    cues: List[Tuple[float, str, Dict[str, Any]]] = [
        # DC_01: Distant pickaxe tap + Eirene footsteps + heavy stone-door roll!
        (0.35, "excavation_tap", {"seed": 801, "gain": 0.75}),
        (0.75, "footstep", {"seed": 802, "gain": 0.85}),
        (1.22, "footstep", {"seed": 803, "gain": 0.85}),
        (1.68, "footstep", {"seed": 804, "gain": 0.80}),
        (s1["start_sec"] + s1["duration_sec"] * 0.34, "stone_door_roll", {"dur": s1["duration_sec"] * 0.50, "seed": 805, "gain": 0.92}),
        # DC_02: Scuffling stooped footsteps in narrow corridor
        (s2["start_sec"] + 0.8, "footstep", {"seed": 806, "gain": 0.70}),
        (s2["start_sec"] + 1.4, "footstep", {"seed": 807, "gain": 0.75}),
        (s2["start_sec"] + 2.1, "cloth", {"dur": 0.25, "seed": 808, "gain": 0.80}),
        # DC_03: Courier tap on stone, spy-hole shutter click, parcel set-down & departing footsteps
        (s3["start_sec"] + s3["duration_sec"] * 0.18, "excavation_tap", {"seed": 809, "gain": 0.65}),
        (s3["start_sec"] + s3["duration_sec"] * 0.56, "cloth", {"dur": 0.32, "seed": 810, "gain": 0.90}),
        (s3["start_sec"] + s3["duration_sec"] * 0.84, "footstep", {"seed": 811, "gain": 0.75}),
        (s3["start_sec"] + s3["duration_sec"] * 0.91, "footstep", {"seed": 812, "gain": 0.65}),
        # DC_04: Winery grape must pouring + heavy mason steps in background
        (s4["start_sec"] + 1.1, "water_pour", {"dur": 2.4, "seed": 813, "gain": 0.88}),
        (s4["start_sec"] + 3.8, "footstep", {"seed": 814, "gain": 0.75}),
        (s4["start_sec"] + 4.5, "footstep", {"seed": 815, "gain": 0.75}),
        (s4["start_sec"] + 6.2, "water_pour", {"dur": 1.9, "seed": 816, "gain": 0.80}),
        # DC_05: Rustling cloaks & footsteps as crowd squeezes into 4m2 chamber!
        (s5["start_sec"] + s5["duration_sec"] * 0.24, "footstep", {"seed": 817, "gain": 0.80}),
        (s5["start_sec"] + s5["duration_sec"] * 0.36, "cloth", {"dur": 0.35, "seed": 818, "gain": 0.90}),
        (s5["start_sec"] + s5["duration_sec"] * 0.48, "footstep", {"seed": 819, "gain": 0.80}),
        (s5["start_sec"] + s5["duration_sec"] * 0.58, "cloth", {"dur": 0.40, "seed": 820, "gain": 0.95}),
        # DC_06: Quiet cavern water drips punctuating the awkward silence between neighbors!
        (s6["start_sec"] + 1.6, "water_drip", {"seed": 821, "gain": 0.90}),
        (s6["start_sec"] + s6["duration_sec"] * 0.68, "cloth", {"dur": 0.26, "seed": 822, "gain": 0.75}),
        (s6["start_sec"] + s6["duration_sec"] * 0.84, "water_drip", {"seed": 823, "gain": 0.95}),
    ]
    return cues


def render_v71_dc_frame(frame_idx: int, shots: List[Dict[str, Any]]) -> Image.Image:
    """Render single native 1920x1080 @ 24fps frame of the V7.1 Entertainment-First Director's Cut."""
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

    # =======================================================================
    # DC_01: Threshold Hall — Background Vintner Callback + Rolling Stone Door (0 TEXT!)
    # =======================================================================
    if sid == "DC_01":
        layers = build_v61_threshold_layers()
        u_cam = _calm_cam_curve(u_shot, 0.18, 0.16)
        cam_x = 85.0 - 55.0 * u_cam
        cam_y = 38.0 + 18.0 * u_cam
        zoom = 1.12 + 0.14 * u_cam

        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.24, zoom=zoom)
        canvas.alpha_composite(_crop_parallax_layer(layers["ribs"], cam_x, cam_y, parallax=0.56, zoom=zoom))

        # Background Storytelling Callback (u_shot 0.0 .. 0.36): Eirene briskly carries grapes past inner arch!
        if u_shot < 0.40:
            bg_wx = 860.0 + 310.0 * (u_shot / 0.40)
            wob = 14.0 * math.sin(local_t * 5.2)
            ep = CharacterPose(
                outfit="provisioner_teal", expression="deadpan_neutral",
                hand_front="parcel_hold", prop_front="cup", facing=1,
                hip_front=wob, hip_back=-wob,
            )
            _place_grounded_character(canvas, ep, bg_wx, 975.0, cam_x, cam_y, parallax=0.68, zoom=zoom, world_height_px=310)

        canvas.alpha_composite(_crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.88, zoom=zoom))

        # Lamp sits warmly on stone plinth
        lsx, lsy, lz = _world_to_screen(1762.0, 838.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        lw = int(round(140 * lz))
        canvas.alpha_composite(layers["lamp"].resize((lw, lw), Image.Resampling.BILINEAR), (lsx - lw // 2, lsy - lw // 2))

        # Stone Door Roll (0.34 .. 0.84) + Oak Bar Drop (0.82 .. 0.94)
        if u_shot < 0.34:
            u_roll = 0.0
        elif u_shot < 0.84:
            raw = (u_shot - 0.34) / 0.50
            ripple = 0.020 * math.sin(raw * 4.0 * math.pi) * (1.0 - raw)
            u_roll = max(0.0, min(1.0, cosine_ease(raw) + ripple))
        else:
            u_roll = 1.0

        door_wx = 1310.0 - 290.0 * u_roll
        rot_deg = (290.0 * u_roll / 238.0) * (180.0 / math.pi)
        door_rot = layers["door"].rotate(rot_deg, resample=Image.Resampling.BILINEAR)
        dsx, dsy, dz = _world_to_screen(door_wx, 762.0, cam_x, cam_y, parallax=0.90, zoom=zoom)
        dw, dh = int(round(door_rot.width * dz)), int(round(door_rot.height * dz))
        canvas.alpha_composite(door_rot.resize((dw, dh), Image.Resampling.BILINEAR), (dsx - dw // 2, dsy - dh // 2))

        if u_shot >= 0.82:
            u_bar = cosine_ease(min(1.0, (u_shot - 0.82) / 0.11))
            bar_rot = layers["bar"].rotate(-52.0 * (1.0 - u_bar), resample=Image.Resampling.BILINEAR, expand=True)
            bsx, bsy, bz = _world_to_screen(1045.0, 760.0, cam_x, cam_y, parallax=0.91, zoom=zoom)
            bw, bh = int(round(bar_rot.width * bz)), int(round(bar_rot.height * bz))
            canvas.alpha_composite(bar_rot.resize((bw, bh), Image.Resampling.BILINEAR), (bsx - bw // 2, bsy - bh // 2))

        # Keeper looks suspiciously into doorway first (0..0.20), braces (0.20..0.34), drives boulder (0.34..0.84), exhales
        if u_shot < 0.20:
            peek = CharacterPose(
                **{
                    **POSE_LIBRARY["sealed_exhale"].__dict__,
                    "head_tilt": -7.0, "pupil_dx": 5.2, "brow_raise": 4.0, "brow_tilt": -5.0,
                }
            )
            pose = peek
            kwx = 1585.0
        elif u_shot < 0.34:
            u_st = (u_shot - 0.20) / 0.14
            pose = lerp_pose(POSE_LIBRARY["sealed_exhale"], POSE_LIBRARY["brace_boulder"], u_st)
            kwx = 1585.0 - (1585.0 - (door_wx + 236.0)) * cosine_ease(u_st)
        elif u_shot < 0.84:
            phase = (((u_shot - 0.34) / 0.50) * 2.0) % 1.0
            cyc = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], POSE_LIBRARY["heave_roll_drive"], cyc)
            kwx = door_wx + 235.0 + 3.0 * (1.0 - cyc)
        else:
            u_ex = min(1.0, (u_shot - 0.84) / 0.14)
            ex = CharacterPose(**{**POSE_LIBRARY["sealed_exhale"].__dict__, "pupil_dx": -3.8, "brow_raise": 2.5, "shoulder_shrug": -3.0 * u_ex})
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], ex, u_ex)
            kwx = door_wx + 238.0 + 24.0 * cosine_ease(u_ex)

        _place_grounded_character(canvas, pose, kwx, 992.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=500)
        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.35, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # DC_02: Kinetic Choke-Corridor Cutaway — Traffic Jam & Minimal 3-Word Tag!
    # =======================================================================
    if sid == "DC_02":
        layers = build_shot2_layers("cutout")
        u_pan = _calm_cam_curve(u_shot, 0.15, 0.20)
        cam_x = -45.0 + 95.0 * u_pan
        cam_y = 12.0
        zoom = 1.06
        canvas = _crop_parallax_layer(layers["cav"], cam_x, cam_y, parallax=0.45, zoom=zoom)

        # Descending fresh air chevrons in ~55m shaft
        d_air = ImageDraw.Draw(canvas, "RGBA")
        air_col = hex_to_rgb(PALETTE["teal_verdigris"])
        for ai in range(7):
            wy_a = 290.0 + ((ai * 125.0 + local_t * 68.0) % 830.0)
            asx, asy, az = _world_to_screen(438.0, wy_a, cam_x, cam_y, parallax=0.85, zoom=zoom)
            aw, ah = int(22 * az), int(12 * az)
            d_air.line([(asx - aw, asy - ah), (asx, asy), (asx + aw, asy - ah)], fill=(*air_col, 235), width=4)

        # Single-file stooped intruders: they shuffle forward until u=0.42, halt abruptly at stone door, and bump!
        if u_shot < 0.42:
            advance = 38.0 * cosine_ease(u_shot / 0.42)
        else:
            bump = 8.0 * math.exp(-(u_shot - 0.42) * 14.0) * math.sin((u_shot - 0.42) * 38.0)
            advance = 38.0 - bump
        qsx, qsy, qz = _world_to_screen(725.0 + advance, 760.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        qw, qh = int(round(650 * qz)), int(round(215 * qz))
        canvas.alpha_composite(layers["queue"].resize((qw, qh), Image.Resampling.BILINEAR), (qsx, qsy))

        # Defender Nikephoros calmly sipping tea on inside, completely unbothered
        sip = cosine_ease(min(1.0, max(0.0, (u_shot - 0.35) / 0.40)))
        def_pose = CharacterPose(
            **{
                **POSE_LIBRARY["defender_cup"].__dict__,
                "el_front": -68.0 - 16.0 * sip, "head_tilt": 2.0 + 4.0 * sip, "brow_raise": 3.0 * sip, "pupil_dx": -3.5,
            }
        )
        _place_grounded_character(canvas, def_pose, 1715.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom, world_height_px=335)
        canvas.alpha_composite(_crop_parallax_layer(layers["cut"], cam_x, cam_y, parallax=0.85, zoom=zoom))

        # ONLY ONE tiny 3-word architectural label — zero banners, zero lecture boxes!
        _draw_minimal_tag(ImageDraw.Draw(canvas, "RGBA"), (52, 46), "~55 m AIR SHAFT", PALETTE["teal_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # DC_03: Upgraded Parcel Comedy — Knock, Spy-Shutter Slam, Delayed Side-Eye (0 TEXT!)
    # =======================================================================
    if sid == "DC_03":
        layers = _reception_clean_layers()
        u_push = _calm_cam_curve(u_shot, 0.12, 0.25)
        cam_x = -20.0 + 36.0 * u_push
        cam_y = 32.0 + 16.0 * u_push
        zoom = 1.20 + 0.08 * u_push
        canvas = _crop_parallax_layer(layers["corridor"], cam_x, cam_y, parallax=0.88, zoom=zoom)
        d_spy = ImageDraw.Draw(canvas, "RGBA")

        # Spy-hole comedic beat:
        # Opens at u=0.22..0.48 (looks down at parcel!), then SLAMS wooden inner shutter closed at u=0.48..0.54!
        esx, esy, ez = _world_to_screen(1395.0, 720.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        if 0.22 <= u_shot < 0.50:
            open_amt = cosine_ease(min(1.0, (u_shot - 0.22) / 0.08))
            erx, ery = max(3, int(19 * ez)), max(2, int(11 * ez * open_amt))
            d_spy.ellipse([esx - erx, esy - ery, esx + erx, esy + ery], fill=hex_to_rgb(PALETTE["parchment_ivory"]))
            # Pupil shifts from Courier's face (-5) down to parcel (-3, +3)!
            py_off = 3 if u_shot >= 0.35 else 0
            pr = max(2, int(5.5 * ez))
            d_spy.ellipse([esx - 4 - pr, esy + py_off - pr, esx - 4 + pr, esy + py_off + pr], fill=ink_rgb)
        elif u_shot >= 0.50:
            # Closed oak shutter plug inside spy-hole!
            sr = max(4, int(26 * ez))
            d_spy.ellipse([esx - sr, esy - sr, esx + sr, esy + sr], fill=hex_to_rgb(PALETTE["ochre_umber"]), outline=ink_rgb, width=2)

        parcel_on_floor = u_shot >= 0.68
        if u_shot < 0.16:
            # Approaches holding parcel
            c_pose = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "pupil_dx": 4.5, "brow_raise": 2.0})
            c_wx = 1005.0 + 45.0 * cosine_ease(u_shot / 0.16)
        elif u_shot < 0.24:
            # Taps stone / plaque politely
            tap = math.sin(((u_shot - 0.16) / 0.08) * math.pi)
            c_pose = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "torso_lean": 2.0 + 6.0 * tap, "sh_back": -26.0 - 28.0 * tap})
            c_wx = 1050.0
        elif u_shot < 0.54:
            # Stands waiting patiently -> delayed blink at u=0.51 right after spy-hole slams shut!
            blink = 6.8 if 0.50 <= u_shot <= 0.54 else 0.5
            c_pose = CharacterPose(**{**POSE_LIBRARY["courier_parcel_wait"].__dict__, "lid_drop": blink, "pupil_dx": 5.0})
            c_wx = 1050.0
        elif u_shot < 0.68:
            # Sets parcel neatly onto stone floor
            u_sd = (u_shot - 0.54) / 0.14
            c_pose = lerp_pose(POSE_LIBRARY["courier_parcel_wait"], POSE_LIBRARY["courier_set_down"], u_sd)
            c_wx = 1050.0 + 14.0 * cosine_ease(u_sd)
        elif u_shot < 0.84:
            # Straightens up, gives sideways glance & raised eyebrow to camera!
            u_up = min(1.0, (u_shot - 0.68) / 0.10)
            end_p = CharacterPose(
                **{
                    **POSE_LIBRARY["courier_side_eye_empty"].__dict__,
                    "pupil_dx": -4.5, "lid_drop": 3.5, "brow_tilt": -8.0, "brow_raise": 4.2, "shoulder_shrug": 4.0 * math.sin(u_up * math.pi),
                }
            )
            c_pose = lerp_pose(POSE_LIBRARY["courier_set_down"], end_p, u_up)
            c_wx = 1064.0 - 14.0 * cosine_ease(u_up)
        else:
            # Turns & walks off screen left leaving lonely parcel in front of giant stone wheel!
            u_wk = (u_shot - 0.84) / 0.16
            stride = 16.0 * math.sin(local_t * 6.0)
            c_pose = CharacterPose(
                outfit="courier_ochre_slate", expression="weary_side_eye", hand_front="relaxed_hang",
                facing=-1, hip_front=stride, hip_back=-stride,
            )
            c_wx = 1050.0 - 240.0 * u_wk

        _place_grounded_character(canvas, c_pose, c_wx, 990.0, cam_x, cam_y, parallax=0.92, zoom=zoom, world_height_px=495)
        if parcel_on_floor:
            psx, psy, pz = _world_to_screen(1212.0, 962.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
            pw, ph = int(round(136 * pz)), int(round(100 * pz))
            canvas.alpha_composite(layers["parcel"].resize((pw, ph), Image.Resampling.BILINEAR), (psx - pw // 2, psy - ph // 2))

        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.35, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # DC_04: Underground Winery Priorities vs. Exhausted Chore-Worker (0 TEXT!)
    # =======================================================================
    if sid == "DC_04":
        plate = _build_seg06_winery_plate()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.22)
        cam_x = -30.0 + 60.0 * u_cam
        cam_y = 24.0
        zoom = 1.08
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Background Comedy: Exhausted Stonemason trudges across carrying mundane heavy supplies, stops to stare at wine tasting!
        if 0.12 <= u_shot <= 0.88:
            u_m = (u_shot - 0.12) / 0.76
            if u_m < 0.42:
                m_wx = 1920.0 - 520.0 * (u_m / 0.42)
                st = 12.0 * math.sin(local_t * 4.5)
                mp = CharacterPose(
                    outfit="mason_tunic", expression="stoic_exertion", hand_front="parcel_hold", prop_front="parcel",
                    facing=-1, torso_lean=18.0, pelvis_y=12.0, hip_front=st, hip_back=-st,
                )
            elif u_m < 0.72:
                # Stops dead in his tracks, stares in exhausted disbelief at Nikephoros swirling wine!
                m_wx = 1400.0
                mp = CharacterPose(
                    outfit="mason_tunic", expression="mild_disbelief", hand_front="parcel_hold", prop_front="parcel",
                    facing=-1, torso_lean=6.0, head_tilt=-6.0, brow_raise=4.5, pupil_dx=4.5, shoulder_shrug=3.5,
                )
            else:
                m_wx = 1400.0 - 440.0 * ((u_m - 0.72) / 0.28)
                st = 12.0 * math.sin(local_t * 4.5)
                mp = CharacterPose(
                    outfit="mason_tunic", expression="weary_side_eye", hand_front="parcel_hold", prop_front="parcel",
                    facing=-1, torso_lean=18.0, pelvis_y=12.0, hip_front=st, hip_back=-st,
                )
            _place_grounded_character(canvas, mp, m_wx, 978.0, cam_x, cam_y, parallax=0.84, zoom=zoom, world_height_px=375)

        # Foreground Left: Eirene enthusiastically pressing & tending grapes!
        press_bob = abs(math.sin(local_t * 3.2))
        ep = CharacterPose(
            outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point",
            facing=1, pelvis_y=8.0 * press_bob, torso_lean=6.0 * press_bob, sh_front=-42.0 - 12.0 * press_bob, brow_raise=2.5,
        )
        _place_grounded_character(canvas, ep, 565.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)

        # Foreground Center-Right: Nikephoros lifts ruby goblet, swirls, and nods approvingly!
        toast = cosine_ease(min(1.0, max(0.0, (u_shot - 0.32) / 0.28)))
        swirl = 6.0 * math.sin(local_t * 5.0) if 0.35 <= u_shot <= 0.75 else 0.0
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="goblet",
            facing=-1, sh_front=-40.0 - 26.0 * toast, el_front=-56.0 - 14.0 * toast, wr_front=swirl,
            head_tilt=5.0 * toast, brow_raise=4.0 * toast, pupil_dx=3.5 if u_shot < 0.65 else -3.8,
        )
        _place_grounded_character(canvas, kp, 1215.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=475)

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # DC_05: Progressive Crowd Demonstration Replacing V7's Statistical Slide!
    # =======================================================================
    if sid == "DC_05":
        plate = _build_seg07_neighbors_plate()
        cam_x = 0.0
        cam_y = 26.0
        zoom = 1.12
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.90, zoom=zoom)
        d = ImageDraw.Draw(canvas, "RGBA")

        # Progressive crowding timeline inside the 4m2 chamber:
        # 0.00..0.58: "Guidebooks love claiming twenty thousand people hid down here..." -> Wave 1, 2, 3, 4 pack in + GOAT!
        # 0.58..1.00: "...Counting the actual rooms gives something closer to two thousand, though true capacity remains uncertain." -> Back to 2 relieved (still snug!) inhabitants!
        is_20k_crowd = u_shot < 0.60

        if is_20k_crowd:
            # Base pair squeezed toward center
            crowd_specs = [
                (0.00, "keeper_terracotta", 1, 1105.0, "mild_disbelief", "cup"),
                (0.00, "courier_ochre_slate", -1, 1295.0, "weary_side_eye", "none"),
                # Wave 1 (u >= 0.10): Mason & Vintner squeeze in
                (0.10, "mason_tunic", 1, 945.0, "stoic_exertion", "pickaxe"),
                (0.14, "provisioner_teal", -1, 1455.0, "mild_disbelief", "goblet"),
                # Wave 2 (u >= 0.22): Villager & Tourist ancestors cram behind shoulders
                (0.22, "villager_1963", 1, 835.0, "weary_side_eye", "lantern"),
                (0.26, "tourist_modern", -1, 1565.0, "mild_disbelief", "none"),
                # Wave 3 (u >= 0.34): Even MORE inhabitants pack the back row (Courier STILL holding his parcel!)
                (0.34, "courier_ochre_slate", 1, 1025.0, "stoic_exertion", "parcel"),
                (0.38, "provisioner_teal", -1, 1375.0, "weary_side_eye", "none"),
                (0.42, "keeper_terracotta", 1, 1195.0, "mild_disbelief", "none"),
            ]
            # Render back-row characters slightly higher/smaller first, then front row
            for idx, (thresh, outfit, fac, wx, expr, prop) in enumerate(crowd_specs):
                if u_shot >= thresh:
                    pop_in = cosine_ease(min(1.0, (u_shot - thresh) / 0.06))
                    is_back = idx >= 6
                    wy = (955.0 if is_back else 995.0) + (1.0 - pop_in) * 28.0
                    sway = 3.0 * math.sin(local_t * 3.0 + idx)
                    cp = CharacterPose(
                        outfit=outfit, expression=expr,
                        hand_front="parcel_hold" if prop == "parcel" else "relaxed_hang",
                        prop_front=prop, facing=fac,
                        torso_lean=sway, pupil_dx=-4.0 if idx % 2 == 0 else 4.0, brow_raise=3.5,
                    )
                    _place_grounded_character(
                        canvas, cp, wx, wy, cam_x, cam_y, parallax=0.90, zoom=zoom,
                        world_height_px=415 if is_back else 455,
                    )

            # Wave 4 (u >= 0.45): Stubborn cutout goat pokes its horned head in at bottom left!
            if u_shot >= 0.45:
                u_g = cosine_ease(min(1.0, (u_shot - 0.45) / 0.08))
                gsx, gsy, gz = _world_to_screen(760.0 + 95.0 * u_g, 998.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
                goat = render_cutout_goat(facing=1, brace=1, height_px=int(185 * gz))
                canvas.alpha_composite(goat, (gsx - goat.width // 2, gsy - int(goat.height * 0.90)))

            if u_shot >= 0.16:
                _draw_minimal_tag(d, (54, 46), "20,000? [UNVERIFIED]", PALETTE["terracotta_deep"])
        else:
            # Cut cleanly back to the ~2,000 room-count reality: just the 2 inhabitants in the 4m2 room, exhaling in relief!
            u_rel = cosine_ease(min(1.0, (u_shot - 0.60) / 0.12))
            p_l = CharacterPose(
                outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang", prop_front="cup",
                facing=1, pelvis_y=24.0, shoulder_shrug=-3.0 * u_rel, pupil_dx=-3.5, brow_raise=2.0,
            )
            p_r = CharacterPose(
                outfit="courier_ochre_slate", expression="deadpan_neutral", hand_front="relaxed_hang",
                facing=-1, pelvis_y=24.0, shoulder_shrug=-3.0 * u_rel, pupil_dx=3.5,
            )
            _place_grounded_character(canvas, p_l, 995.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=455)
            _place_grounded_character(canvas, p_r, 1405.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=455)
            _draw_minimal_tag(d, (54, 46), "~2,000 [ROOM ESTIMATE · UNCERTAIN]", PALETTE["teal_deep"])

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # DC_06: Week Three in a 4m² Cave — Loud Chewing & Inching Away (0 TEXT!)
    # =======================================================================
    plate = _build_seg07_neighbors_plate()
    u_cam = _calm_cam_curve(u_shot, 0.15, 0.35)
    cam_x = 0.0
    cam_y = 42.0 + 18.0 * u_cam
    zoom = 1.24 + 0.06 * u_cam
    canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.90, zoom=zoom)

    # Right neighbor happily chews / sips rhythmically, oblivious
    chew = 0.5 - 0.5 * math.cos(local_t * 6.8)
    p_chewer = CharacterPose(
        outfit="courier_ochre_slate", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="cup",
        facing=-1, pelvis_y=28.0, sh_front=-48.0 - 8.0 * chew, el_front=-64.0,
        head_tilt=-2.0 + 3.5 * chew, lid_drop=2.5, pupil_dx=2.0,
    )

    # Left neighbor freezes, darts eyes sideways at the chewing (u>=0.28), narrows lids, and inches 38px toward bare rock wall (u>=0.58)!
    look_side = cosine_ease(min(1.0, max(0.0, (u_shot - 0.25) / 0.15)))
    inch_away = cosine_ease(min(1.0, max(0.0, (u_shot - 0.56) / 0.22)))
    blink = 6.8 if 0.46 <= u_shot <= 0.50 else (1.5 + 3.0 * look_side)

    p_sufferer = CharacterPose(
        outfit="keeper_terracotta", expression="weary_side_eye", hand_front="relaxed_hang",
        facing=1, pelvis_y=28.0, torso_lean=-6.0 * inch_away,
        pupil_dx=4.8 * look_side, lid_drop=blink, brow_tilt=-8.0 * look_side, brow_raise=2.5 * look_side,
    )

    _place_grounded_character(canvas, p_sufferer, 1015.0 - 42.0 * inch_away, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=465)
    _place_grounded_character(canvas, p_chewer, 1385.0, 995.0, cam_x, cam_y, parallax=0.90, zoom=zoom, world_height_px=465)

    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")
