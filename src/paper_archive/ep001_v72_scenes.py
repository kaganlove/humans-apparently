"""V7.2 — Episode 001 Complete Entertainment-First Scene Renderer (10 Segments / 23 Shots @ 1920x1080p24).

Applies the approved V7.1 entertainment-first direction across all 10 segments:
- Zero persistent archive headers or lecture panels (-94% on-screen text vs V7).
- Recurring cast personalities, background callbacks, delayed reactions, and continuous motion across pauses.
- Synchronized to the V7.2 E6 Intelligent Narration-Pacing timeline.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw

from .characters import (
    POSE_LIBRARY,
    CharacterPose,
    lerp_pose,
    render_character_sprite,
    render_cutout_chicken,
    render_cutout_goat,
)
from .ep001_scenes import (
    _build_seg01_descent_plate,
    _build_seg02_excavation_layers,
    _build_seg03_retreat_plate,
    _build_seg04_isolated_wells_plate,
    _build_seg04_shaft_plate,
    _build_seg06_winery_plate,
    _build_seg07_neighbors_plate,
    _build_seg08_basement_plate,
    _build_seg08_reveal_plate,
    _build_seg09_access_map,
    _build_seg09_modern_stairs_plate,
    _build_seg10_twilight_plate,
    _calm_cam_curve,
    _place_grounded_character,
)
from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .scenes import (
    FPS,
    OUT_H,
    OUT_W,
    PLATE_H,
    PLATE_W,
    _crop_parallax_layer,
    _style_frame_chrome,
    _stylize_env_layer,
    _world_to_screen,
    cosine_ease,
)
from .textures import apply_paper_stock_grain, svg_to_rgba
from .v71_directors_cut import _draw_minimal_tag, render_v71_dc_frame

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


@lru_cache(maxsize=1)
def load_ep001_v72_timeline() -> Dict[str, Any]:
    p = PROJECT_ROOT / "episodes" / "ep001_derinkuyu" / "review" / "timeline_v7_2.json"
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# NEW SHOW-DON'T-TELL SCENE PLATES (Replacing V7's Static Lecture Panels!)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _build_v72_basement_window_room() -> Image.Image:
    """Full-bleed cozy subterranean chamber for Shot 01C: window shutters opening onto solid volcanic rock!"""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.58"/>
      <!-- Warm arched lower-floor bedroom/living chamber -->
      <path d="M 420 995 V 500 C 420 340, 1980 340, 1980 500 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="4.0"/>
      <circle cx="960" cy="640" r="280" fill="url(#lamp_glow)"/>
      <!-- Sleeping bench & wool blanket on left -->
      <rect x="520" y="885" width="320" height="110" rx="6" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="535" y="862" width="290" height="28" rx="6" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Carved Window Frame Looking Straight Into Solid Uncut Volcanic Rock! (cx=1350, y=490..780) -->
      <rect x="1210" y="490" width="280" height="290" fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.5"/>
      <rect x="1222" y="502" width="256" height="266" fill="url(#tuff_strata)" opacity="0.90"/>
      <path d="M 1260 565 L 1365 582 M 1310 660 L 1435 642 M 1265 725 L 1380 738"
            stroke="{PALETTE['parchment_dark']}" stroke-width="2.8" opacity="0.55"/>
      <!-- Optimistic tiny clay flowerpot on window sill -->
      <polygon points="1332,780 1372,780 1364,748 1340,748" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 1352 748 Q 1362 728, 1374 736" fill="none" stroke="{PALETTE['teal_mid']}" stroke-width="3.0"/>

      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=7201, cast_shadow=False)


@lru_cache(maxsize=1)
def _build_v72_multigen_excavation_plate() -> Image.Image:
    """Replaces V7's 3-box text timeline (02B) with an expanding 3-era rock hall + rubble basket."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Left: Rough early archaic rock-cut niche -> Center/Right: Refined Byzantine arched hall & column! -->
      <path d="M 320 995 L 365 650 L 520 535 L 840 520 C 960 365, 1920 365, 1980 535 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.8"/>
      <!-- Subtle geological joint seam marking generational expansion -->
      <path d="M 840 520 L 815 745 L 850 995" fill="none" stroke="{PALETTE['parchment_dark']}" stroke-width="3.0" stroke-dasharray="10 8"/>
      <!-- Byzantine carved cross roundel on newer right arch -->
      <circle cx="1410" cy="465" r="32" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.6"/>
      <path d="M 1410 444 V 486 M 1389 465 H 1431" stroke="{PALETTE['terracotta_deep']}" stroke-width="4.0" stroke-linecap="round"/>
      <circle cx="1380" cy="640" r="270" fill="url(#lamp_glow)"/>
      <!-- Rubble basket waiting for the unsigned '?' tablet! -->
      <polygon points="1595,995 1735,995 1755,895 1575,895" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="3.0"/>
      <line x1="1585" y1="930" x2="1745" y2="930" stroke="{ink}" stroke-width="2.0"/>
      <line x1="1590" y1="962" x2="1740" y2="962" stroke="{ink}" stroke-width="2.0"/>
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=7202, cast_shadow=False)


@lru_cache(maxsize=1)
def _build_v72_snug_refuge_chamber() -> Image.Image:
    """Replaces V7's 4-quadrant diagram (03B) with a single lived-in chamber + teal air flue."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Vertical Fresh Air Flue Descending From Surface Into Chamber Ceiling -->
      <rect x="1420" y="0" width="96" height="480" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.6"/>
      <path d="M 440 995 V 545 C 440 410, 1940 410, 1940 545 V 995 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.8"/>
      <rect x="1420" y="420" width="96" height="55" fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="3.0"/>
      <circle cx="1140" cy="660" r="270" fill="url(#lamp_glow)"/>
      <!-- Grain sacks, water amphorae & sleeping mat -->
      <ellipse cx="590" cy="935" rx="34" ry="58" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="668" cy="935" rx="34" ry="58" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="765" cy="962" rx="58" ry="32" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6"/>
      <rect x="1615" y="910" width="250" height="85" rx="6" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="0" y="995" width="{PLATE_W}" height="355" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, PLATE_W, PLATE_H), "cutout", seed=7203, cast_shadow=False)


@lru_cache(maxsize=1)
def _build_v72_stables_and_church_clean() -> Image.Image:
    """Clean two-level cutaway for Shot 06A (upper stable + lower cross-shaped church, zero side lecture box!)."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{OUT_W}" height="{OUT_H}" viewBox="0 0 {OUT_W} {OUT_H}">
      {svg_shared_defs("cutout")}
      <rect width="{OUT_W}" height="{OUT_H}" fill="{PALETTE['charcoal_deep']}"/>
      <rect width="{OUT_W}" height="{OUT_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Upper Level: Livestock Stable & Provision Amphorae -->
      <path d="M 180 465 V 185 C 180 110, 1740 110, 1740 185 V 465 Z"
            fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.6"/>
      <circle cx="960" cy="295" r="220" fill="url(#lamp_glow)"/>
      <rect x="310" y="385" width="260" height="80" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.8"/>
      <ellipse cx="1360" cy="405" rx="34" ry="56" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="1438" cy="405" rx="34" ry="56" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.6"/>
      <ellipse cx="1516" cy="405" rx="34" ry="56" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6"/>

      <!-- Lower Level: Vaulted Cruciform (Cross-Shaped) Church -->
      <path d="M 240 995 V 675 C 240 570, 680 570, 680 675 V 995 Z
               M 680 995 V 610 C 680 515, 1240 515, 1240 610 V 995 Z
               M 1240 995 V 675 C 1240 570, 1680 570, 1680 675 V 995 Z"
            fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.8"/>
      <circle cx="960" cy="760" r="260" fill="url(#lamp_glow)"/>
      <path d="M 880 995 V 715 C 880 640, 1040 640, 1040 715 V 995 Z"
            fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.0"/>
      <path d="M 960 690 V 782 M 918 730 H 1002" stroke="{PALETTE['terracotta_deep']}" stroke-width="6.5" stroke-linecap="round"/>
    </svg>"""
    return _stylize_env_layer(svg_to_rgba(svg, OUT_W, OUT_H), "cutout", seed=7206, cast_shadow=False)


@lru_cache(maxsize=1)
def _build_v72_end_card() -> Image.Image:
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_base"])
    ivory_rgb = hex_to_rgb(PALETTE["parchment_ivory"])
    card = Image.new("RGBA", (OUT_W, OUT_H), (*ivory_rgb, 255))
    card = apply_paper_stock_grain(card, strength=13.0, seed=7210, laid_lines=True)
    d = ImageDraw.Draw(card)
    d.rectangle([52, 52, OUT_W - 52, OUT_H - 52], outline=ink_rgb, width=4)
    d.rectangle([64, 64, OUT_W - 64, OUT_H - 64], outline=teal_rgb, width=2)
    f_title = load_archive_font("sans_bold", 48)
    f_sub = load_archive_font("mono_medium", 28)
    f_seal = load_archive_font("mono_medium", 27)
    t1 = "HUMANS, APPARENTLY"
    b1 = d.textbbox((0, 0), t1, font=f_title)
    d.text((960 - (b1[2] - b1[0]) // 2, 345), t1, fill=ink_rgb, font=f_title)
    d.line([(620, 418), (1300, 418)], fill=ink_rgb, width=3)
    t2 = "ARCHIVE ENTRY 001"
    b2 = d.textbbox((0, 0), t2, font=f_sub)
    d.text((960 - (b2[2] - b2[0]) // 2, 448), t2, fill=teal_rgb, font=f_sub)
    cx, cy = 960, 615
    d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], fill=terra_rgb, outline=ink_rgb, width=4)
    d.ellipse([cx - 43, cy - 43, cx + 43, cy + 43], outline=ivory_rgb, width=2)
    t3 = "001"
    b3 = d.textbbox((0, 0), t3, font=f_seal)
    d.text((cx - (b3[2] - b3[0]) // 2, cy - (b3[3] - b3[1]) // 2 - 4), t3, fill=ivory_rgb, font=f_seal)
    return card


def _delegate_to_v71_dc_scene(dc_shot_id: str, u_shot: float, frame_count: int) -> Image.Image:
    """Reuse approved V7.1 Director's Cut choreography directly for Shots 05A-05C, 06B, 07A-07B."""
    nf = max(2, frame_count)
    local_f = min(nf - 1, max(0, int(round(u_shot * (nf - 1)))))
    synthetic = [
        {"shot_id": cid, "start_frame": i * nf, "end_frame": (i + 1) * nf, "frame_count": nf}
        for i, cid in enumerate(["DC_01", "DC_02", "DC_03", "DC_04", "DC_05", "DC_06"])
    ]
    idx_map = {"DC_01": 0, "DC_02": 1, "DC_03": 2, "DC_04": 3, "DC_05": 4, "DC_06": 5}[dc_shot_id]
    return render_v71_dc_frame(idx_map * nf + local_f, synthetic)


# ===========================================================================
# MASTER V7.2 EPISODE FRAME RENDERER (ALL 23 ENTERTAINMENT-FIRST SHOTS)
# ===========================================================================
def render_ep001_v72_frame(frame_idx: int) -> Image.Image:
    tl = load_ep001_v72_timeline()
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

    # -----------------------------------------------------------------------
    # SEG 01: 01A (Surface -> Descent), 01B (Depth Cutaway), 01C (Rock Window Gag)
    # -----------------------------------------------------------------------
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
            vx = int(510 + local_t * 24.0) - left_x
            vy = 682 - top_y - int(185 * 0.905)
            canvas.alpha_composite(vspr, (vx, vy))

        if top_y > 360:
            # Recurring Goat sleeping/standing in Tier 1 stable + Keeper carrying lamp on Tier 2!
            gy = 1010 - top_y - int(130 * 0.90)
            if -140 < gy < OUT_H:
                canvas.alpha_composite(render_cutout_goat(facing=1, brace=0, height_px=130), (690 - left_x, gy))
            kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=210)
            ky = 1360 - top_y - int(210 * 0.905)
            if -220 < ky < OUT_H:
                canvas.alpha_composite(kspr, (870 - left_x - int(local_t * 8.0), ky))

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "01B":
        plate = _build_seg01_descent_plate()
        u_pan = _calm_cam_curve(u_shot, 0.16, 0.22)
        top_y = int(round(760 + 340 * u_pan))
        left_x = 220
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()

        # Mason & Vintner moving across lower chambers so environment stays alive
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

        # Wooden shutters swing wide open onto solid rock at u_shot=0.16..0.38!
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

        # Resident steps up, looks optimistically at rock (0..0.52), blinks twice, turns deadpan side-eye during post-punchline hold!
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

    # -----------------------------------------------------------------------
    # SEG 02: 02A (Pickaxe Excavation), 02B (Generational Expansion & '?' Tablet)
    # -----------------------------------------------------------------------
    if sid == "02A":
        plate = _build_seg02_excavation_layers()["main"]
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.20)
        cam_x = -35.0 + 70.0 * u_cam
        cam_y = 22.0
        zoom = 1.08
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        swing = 0.5 - 0.5 * math.cos(local_t * 3.4)
        mason_p = CharacterPose(
            outfit="mason_tunic", expression="stoic_exertion", hand_front="lantern_grip", prop_front="pickaxe",
            facing=1, pelvis_y=10.0 * swing, torso_lean=12.0 + 20.0 * swing, head_tilt=-4.0 + 8.0 * swing,
            sh_front=-112.0 + 52.0 * swing, el_front=-18.0 + 10.0 * swing, hip_front=-16.0, knee_front=20.0, hip_back=18.0,
        )
        _place_grounded_character(canvas, mason_p, 1445.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=470)

        # Eirene waiting with rubble basket, tapping foot lightly & blinking
        tap = 5.0 * abs(math.sin(local_t * 2.8))
        prov_p = CharacterPose(
            outfit="provisioner_teal", expression="weary_side_eye", hand_front="parcel_hold",
            facing=1, head_tilt=2.0, knee_front=tap, pupil_dx=4.2, lid_drop=6.5 if 0.45 <= u_shot <= 0.49 else 2.2,
        )
        _place_grounded_character(canvas, prov_p, 865.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)

        d = ImageDraw.Draw(canvas, "RGBA")
        if swing > 0.72:
            imp_x, imp_y, _ = _world_to_screen(1555.0, 685.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            for ci in range(5):
                cx = imp_x - 12 + ci * 9
                cy = imp_y + int((swing - 0.70) * 140) + ci * 11
                d.rectangle([cx, cy, cx + 6, cy + 6], fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb)

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "02B":
        plate = _build_v72_multigen_excavation_plate()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.28)
        cam_x = -45.0 + 85.0 * u_cam
        cam_y = 22.0
        zoom = 1.07
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)
        d = ImageDraw.Draw(canvas, "RGBA")

        # Left archaic generation carver working quietly in the older niche
        chip = 0.5 - 0.5 * math.cos(local_t * 2.6)
        arch_p = CharacterPose(
            outfit="courier_ochre_slate", expression="deadpan_neutral", hand_front="caliper_point", prop_front="calipers",
            facing=-1, torso_lean=8.0 * chip, sh_front=-45.0 - 14.0 * chip,
        )
        _place_grounded_character(canvas, arch_p, 610.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=430)

        # Right Byzantine mason examines unsigned '?' stone tablet, shrugs on pre-punchline pause, drops it into rubble basket!
        dropped = u_shot >= 0.72
        shrug = 6.5 * math.sin(min(1.0, max(0.0, (u_shot - 0.50) / 0.22)) * math.pi)
        mp = CharacterPose(
            outfit="mason_tunic",
            expression="weary_side_eye" if u_shot >= 0.50 else "mild_disbelief",
            hand_front="relaxed_hang" if dropped else "parcel_hold",
            prop_front="none" if dropped else "tablet",
            facing=1 if u_shot < 0.54 else -1,
            sh_front=12.0 if dropped else -42.0,
            el_front=-18.0 if dropped else -54.0,
            shoulder_shrug=shrug,
            pupil_dx=-4.2 if u_shot >= 0.54 else 4.2,
            brow_raise=4.0 if u_shot >= 0.50 else 1.5,
        )
        _place_grounded_character(canvas, mp, 1385.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)

        if dropped:
            bx, by, bz = _world_to_screen(1665.0, 875.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            tw, th = int(52 * bz), int(42 * bz)
            d.rounded_rectangle([bx - tw // 2, by - th // 2, bx + tw // 2, by + th // 2], radius=4, fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=3)
            d.text((bx - 8, by - 14), "?", fill=hex_to_rgb(PALETTE["terracotta_deep"]), font=load_archive_font("mono_medium", 24))

        _draw_minimal_tag(d, (52, 46), "ORIGINS UNCERTAIN · BYZANTINE EXPANSION", PALETTE["terracotta_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEG 03: 03A (Retreat With Stubborn Goat), 03B (Snug Refuge & Fresh Air)
    # -----------------------------------------------------------------------
    if sid == "03A":
        plate = _build_seg03_retreat_plate()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.22)
        cam_x = -80.0 + 135.0 * u_cam
        cam_y = -45.0 + 82.0 * u_cam
        zoom = 1.05
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        step_prog = min(1.0, u_shot * 1.12)
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="deadpan_neutral", hand_front="parcel_hold", prop_front="parcel",
            facing=1, hip_front=14.0 * math.sin(local_t * 4.2), hip_back=-14.0 * math.sin(local_t * 4.2),
        )
        _place_grounded_character(canvas, kp, 1080.0 + 270.0 * step_prog, 695.0 + 165.0 * step_prog, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=390)

        # Eirene pulling/coaxing & stubborn goat bracing all four hooves!
        tug = 6.0 * math.sin(local_t * 3.8)
        ep = CharacterPose(outfit="provisioner_teal", expression="weary_side_eye", hand_front="brace_push", facing=-1, torso_lean=10.0 + tug, brow_raise=3.0)
        _place_grounded_character(canvas, ep, 905.0, 560.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=370)

        gsx, gsy, gz = _world_to_screen(695.0 - 4.0 * abs(math.sin(local_t * 3.8)), 560.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        goat_spr = render_cutout_goat(facing=1, brace=1, height_px=max(80, int(185 * gz)))
        canvas.alpha_composite(goat_spr, (gsx - goat_spr.width // 2, gsy - int(goat_spr.height * 0.90)))

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "03B":
        plate = _build_v72_snug_refuge_chamber()
        u_cam = _calm_cam_curve(u_shot, 0.16, 0.24)
        cam_x = -20.0 + 45.0 * u_cam
        cam_y = 18.0
        zoom = 1.07
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)
        d = ImageDraw.Draw(canvas, "RGBA")

        # Fresh teal air chevrons drifting out of ceiling flue when oxygen is mentioned (u >= 0.42)
        if u_shot >= 0.36:
            air_col = hex_to_rgb(PALETTE["teal_verdigris"])
            for ai in range(5):
                wy_a = 160.0 + ((ai * 95.0 + local_t * 70.0) % 420.0)
                asx, asy, az = _world_to_screen(1468.0, wy_a, cam_x, cam_y, parallax=0.88, zoom=zoom)
                aw, ah = int(20 * az), int(11 * az)
                d.line([(asx - aw, asy - ah), (asx, asy), (asx + aw, asy - ah)], fill=(*air_col, 230), width=4)

        # Eirene checking grain amphorae on left
        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="caliper_point", facing=-1)
        _place_grounded_character(canvas, ep, 920.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=445)

        # Mason standing beneath air duct: fans himself anxiously early, then looks up relieved as fresh air arrives!
        relieved = u_shot >= 0.45
        fan = 14.0 * math.sin(local_t * 7.0) if not relieved else 0.0
        mp = CharacterPose(
            outfit="mason_tunic",
            expression="deadpan_neutral" if relieved else "stoic_exertion",
            hand_front="brace_push" if not relieved else "relaxed_hang",
            facing=1,
            head_tilt=-14.0 if relieved else 4.0,
            sh_front=-58.0 + fan if not relieved else 12.0,
            shoulder_shrug=-3.5 if relieved else 3.0,
            pupil_dy=-2.5 if relieved else 1.0,
            brow_raise=3.5 if relieved else 0.0,
        )
        _place_grounded_character(canvas, mp, 1440.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEG 04: 04A (~55m Air/Well Cutaway), 04B (Surface-Isolated Well Comedy)
    # -----------------------------------------------------------------------
    if sid == "04A":
        plate = _build_seg04_shaft_plate()
        u_pan = _calm_cam_curve(u_shot, 0.14, 0.20)
        top_y = int(round(40 + 820 * u_pan))
        canvas = plate.crop((0, top_y, OUT_W, top_y + OUT_H)).copy()
        d = ImageDraw.Draw(canvas, "RGBA")

        air_c = hex_to_rgb(PALETTE["parchment_ivory"])
        for ai in range(9):
            wy = 260 + int((ai * 165 + local_t * 85.0) % 1480)
            sy = wy - top_y
            if 40 < sy < OUT_H - 40:
                d.line([(938, sy - 12), (960, sy + 4), (982, sy - 12)], fill=air_c, width=4)

        ep = CharacterPose(outfit="provisioner_teal", expression="deadpan_neutral", hand_front="lantern_grip", prop_front="cup", facing=-1)
        espr = render_character_sprite(ep, style_mode="cutout", height_px=195)
        ey = (420 + 2 * 265 + 135) - top_y - int(195 * 0.905)
        if -180 < ey < OUT_H:
            canvas.alpha_composite(espr, (1085, ey))

        _draw_minimal_tag(d, (52, 46), "~55 m AIR & WELL SHAFT", PALETTE["teal_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "04B":
        canvas = _build_seg04_isolated_wells_plate().copy()
        # Raider paces overhead searching in vain for a well opening, then stops & shrugs during post-punchline hold!
        if u_shot < 0.62:
            pace_x = 1220.0 + 180.0 * math.sin((u_shot / 0.62) * math.pi)
            wlk = 12.0 * math.sin(local_t * 5.0)
            rp = CharacterPose(
                outfit="courier_ochre_slate", expression="stoic_exertion", hand_front="parcel_hold", prop_front="cup",
                facing=1 if u_shot < 0.31 else -1, head_tilt=12.0, hip_front=wlk, hip_back=-wlk, pupil_dy=2.8,
            )
        else:
            pace_x = 1320.0
            shrug = 5.5 * cosine_ease(min(1.0, (u_shot - 0.62) / 0.18))
            rp = CharacterPose(
                outfit="courier_ochre_slate", expression="mild_disbelief", hand_front="parcel_hold", prop_front="cup",
                facing=-1, head_tilt=8.0, shoulder_shrug=shrug, brow_raise=4.2, pupil_dx=-4.0,
            )
        rspr = render_character_sprite(rp, style_mode="cutout", height_px=275)
        canvas.alpha_composite(rspr, (int(pace_x), 425 - int(275 * 0.905)))

        # Below ground: Nikephoros calmly toasts with fresh clean well water!
        sip = cosine_ease(min(1.0, max(0.0, (u_shot - 0.40) / 0.30)))
        kp = CharacterPose(
            outfit="keeper_terracotta", expression="weary_side_eye", hand_front="lantern_grip", prop_front="cup",
            facing=-1, sh_front=-38.0 - 22.0 * sip, el_front=-58.0 - 12.0 * sip, brow_raise=3.0 * sip, pupil_dx=-3.8,
        )
        kspr = render_character_sprite(kp, style_mode="cutout", height_px=285)
        canvas.alpha_composite(kspr, (1455, 865 - int(285 * 0.905)))

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEG 05, SEG 06B, SEG 07: Approved V7.1 Director's Cut Scenes!
    # -----------------------------------------------------------------------
    if sid == "05A":
        return _delegate_to_v71_dc_scene("DC_01", u_shot, sh["frame_count"])
    if sid == "05B":
        return _delegate_to_v71_dc_scene("DC_02", u_shot, sh["frame_count"])
    if sid == "05C":
        return _delegate_to_v71_dc_scene("DC_03", u_shot, sh["frame_count"])
    if sid == "06A":
        canvas = _build_v72_stables_and_church_clean().copy()
        # Goat calmly bobbing head at upper manger + Eirene tending grain jars + Keeper with lantern in church below!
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

    # -----------------------------------------------------------------------
    # SEG 08: 1963 Chicken Investigation Reenactment (08A & 08B)
    # -----------------------------------------------------------------------
    if sid == "08A":
        plate = _build_seg08_basement_plate()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.24)
        cam_x = -40.0 + 80.0 * u_cam
        cam_y = 20.0
        zoom = 1.07
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Homeowner plasters wall (0..0.28), freezes & double-blinks as TWO hens hop sequentially into the dark crack!
        confused = u_shot >= 0.28
        dbl_blink = 6.8 if (0.44 <= u_shot <= 0.48 or 0.52 <= u_shot <= 0.56) else 0.0
        trowel_sw = 18.0 * math.sin(local_t * 4.5) if not confused else 0.0
        vp = CharacterPose(
            outfit="villager_1963",
            expression="mild_disbelief" if confused else "deadpan_neutral",
            hand_front="lantern_grip", prop_front="trowel",
            facing=1, head_tilt=9.0 if confused else 2.0,
            sh_front=-38.0 + trowel_sw, el_front=-42.0,
            lid_drop=dbl_blink if dbl_blink > 0 else (-1.5 if confused else 0.0),
            brow_raise=4.5 if confused else 0.0,
            pupil_dx=5.0, pupil_dy=2.4,
        )
        _place_grounded_character(canvas, vp, 1015.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=475)

        # Two cutout white hens hopping one after the other into the wall breach!
        for h_idx, h_offset in enumerate((0.08, 0.34)):
            if h_offset <= u_shot <= h_offset + 0.48:
                hu = (u_shot - h_offset) / 0.48
                hwx = 1170.0 + 325.0 * hu
                hwy = 995.0 - 20.0 * abs(math.sin((local_t + h_idx * 0.4) * 6.0))
                hsx, hsy, hz = _world_to_screen(hwx, hwy, cam_x, cam_y, parallax=0.88, zoom=zoom)
                stride = 1 if int((local_t + h_idx) * 6) % 2 == 0 else -1
                hen_spr = render_cutout_chicken(facing=1, stride=stride, peck=0, height_px=max(56, int(125 * hz)))
                if hwx > 1435.0:
                    fade = max(0.0, 1.0 - (hwx - 1435.0) / 60.0)
                    r, g, b, a = hen_spr.split()
                    a = a.point(lambda p: int(p * fade))
                    hen_spr = Image.merge("RGBA", (r, g, b, a))
                canvas.alpha_composite(hen_spr, (hsx - hen_spr.width // 2, hsy - int(hen_spr.height * 0.88)))

        _draw_minimal_tag(ImageDraw.Draw(canvas, "RGBA"), (52, 46), "1963 · UNVERIFIED FOLKLORE", PALETTE["terracotta_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "08B":
        plate = _build_seg08_reveal_plate()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.28)
        cam_x = -65.0 + 115.0 * u_cam
        cam_y = 15.0
        zoom = 1.08 - 0.05 * u_cam
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Homeowner peers in with lantern, leaning forward in amazement, then slowly lifts eyebrow on post-punchline beat!
        lean = 12.0 * cosine_ease(min(1.0, u_shot / 0.45))
        vp = CharacterPose(
            outfit="villager_1963", expression="mild_disbelief", hand_front="lantern_grip", prop_front="lantern",
            facing=1, torso_lean=lean, sh_front=-52.0, el_front=-28.0, brow_raise=4.5,
            pupil_dx=4.5 if u_shot < 0.72 else -4.0,
        )
        _place_grounded_character(canvas, vp, 645.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)

        # Both cutout hens perched unbothered on the ancient stone steps!
        for hi, (hx, hy) in enumerate([(1065.0, 1058.0), (1255.0, 1102.0)]):
            hsx, hsy, hz = _world_to_screen(hx, hy, cam_x, cam_y, parallax=0.88, zoom=zoom)
            peck = 1 if int(local_t * 2.5 + hi) % 3 == 0 else 0
            hen = render_cutout_chicken(facing=1 if hi == 0 else -1, stride=0, peck=peck, height_px=max(56, int(122 * hz)))
            canvas.alpha_composite(hen, (hsx - hen.width // 2, hsy - int(hen.height * 0.88)))

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEG 09: 09A (~10% Open Today), 09B (Modern Tourist Ducking at 45 Degrees)
    # -----------------------------------------------------------------------
    if sid == "09A":
        canvas = _build_seg09_access_map().copy()
        tp = CharacterPose(outfit="tourist_modern", expression="deadpan_neutral", hand_front="caliper_point", facing=1, hip_front=8.0 * math.sin(local_t * 3.2))
        tspr = render_character_sprite(tp, style_mode="cutout", height_px=165)
        canvas.alpha_composite(tspr, (int(855 + local_t * 12.0), 470 - int(165 * 0.905)))
        _draw_minimal_tag(ImageDraw.Draw(canvas, "RGBA"), (52, 46), "~10% OPEN TO VISITORS", PALETTE["teal_deep"])
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    if sid == "09B":
        plate = _build_seg09_modern_stairs_plate()
        u_cam = _calm_cam_curve(u_shot, 0.14, 0.26)
        cam_x = -60.0 + 115.0 * u_cam
        cam_y = 22.0
        zoom = 1.07
        canvas = _crop_parallax_layer(plate, cam_x, cam_y, parallax=0.88, zoom=zoom)

        # Tall modern tourist shuffles crouched at 45 degrees (0..0.62), straightens slightly in open hall & rubs lower back / side-eyes!
        if u_shot < 0.65:
            walk_w = math.sin(local_t * 3.8)
            stoop_p = CharacterPose(
                outfit="tourist_modern", expression="stoic_exertion", hand_front="brace_push",
                facing=1, pelvis_y=42.0, torso_lean=45.0, head_tilt=-22.0,
                hip_front=-32.0 + 11.0 * walk_w, knee_front=48.0, hip_back=18.0 - 11.0 * walk_w, knee_back=32.0,
                pupil_dx=4.5, brow_raise=3.0,
            )
            twx = 665.0 + 485.0 * (u_shot / 0.65)
        else:
            u_rel = cosine_ease(min(1.0, (u_shot - 0.65) / 0.18))
            stand_p = CharacterPose(
                outfit="tourist_modern", expression="weary_side_eye", hand_front="relaxed_hang",
                facing=1, pelvis_y=12.0 * (1.0 - u_rel), torso_lean=-6.0 * u_rel, head_tilt=5.0 * u_rel,
                pupil_dx=-4.2, lid_drop=3.5, brow_tilt=-6.0, shoulder_shrug=3.5 * u_rel,
            )
            stoop_p = stand_p
            twx = 1150.0 + 35.0 * u_rel

        _place_grounded_character(canvas, stoop_p, twx, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=465)

        v2 = CharacterPose(outfit="villager_1963", expression="deadpan_neutral", hand_front="caliper_point", facing=1, head_tilt=-8.0)
        _place_grounded_character(canvas, v2, 1410.0, 995.0, cam_x, cam_y, parallax=0.88, zoom=zoom, world_height_px=455)
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # -----------------------------------------------------------------------
    # SEG 10: 10A (Recurring Cast Subterranean Pullback), 10B (Twilight), 10C (End)
    # -----------------------------------------------------------------------
    if sid == "10A":
        plate = _build_seg01_descent_plate()
        u_pull = _calm_cam_curve(u_shot, 0.14, 0.22)
        top_y = int(round(1020 - 480 * u_pull))
        left_x = 240
        canvas = plate.crop((left_x, top_y, left_x + OUT_W, top_y + OUT_H)).copy()

        # Recurring cast ensemble peacefully inhabiting the glowing tiers!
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
        # Subtle twinkling starlight & warm window glow during "genuinely impressive work... Just keep that between us."
        d = ImageDraw.Draw(canvas, "RGBA")
        glow_a = int(38 + 18 * math.sin(local_t * 2.2))
        ochre = hex_to_rgb(PALETTE["ochre_glow"])
        d.ellipse([765, 435, 835, 505], fill=(*ochre, glow_a))
        d.ellipse([1005, 442, 1075, 512], fill=(*ochre, glow_a))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # 10C — Clean Paper Archive End Card
    canvas = _build_v72_end_card().copy()
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")
