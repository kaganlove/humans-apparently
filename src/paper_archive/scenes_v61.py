"""V6.1 — The Paper Archive Refined: 5-plane environments, 4-scale shot variety, micro-acting, and mobile-first typography."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, Tuple

from PIL import Image, ImageDraw

from .characters import POSE_LIBRARY, CharacterPose, lerp_pose, render_character_sprite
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
    build_shot1_layers,
    build_shot2_layers,
    cosine_ease,
)
from .textures import apply_paper_stock_grain, svg_to_rgba

# Synchronized to recommended Candidate E 1.15x tempo test (tempo_E2_115x.wav: 24.367s -> 585 frames @ 24 fps = 24.375s)
V61_TOTAL_FRAMES = 585
V61_DURATION_SEC = V61_TOTAL_FRAMES / float(FPS)


@lru_cache(maxsize=4)
def build_v61_threshold_layers() -> Dict[str, Image.Image]:
    """Build enriched 5-plane Paper Cutout threshold hall with uncluttered side alcoves, floor cleat & oak crossbar."""
    base = build_shot1_layers("cutout")
    ink = PALETTE["charcoal_ink"]

    # New intermediate depth plane L1_ribs (between L0_bg and L2_mid): secondary rock arch & deep storage sack alcove
    svg_l1 = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <!-- Secondary mid-depth rib arch visible inside doorway -->
      <path fill-rule="evenodd"
            d="M 790 995 V 575 C 790 445, 1210 445, 1210 575 V 995 Z
               M 845 995 V 615 C 845 505, 1155 505, 1155 615 V 995 Z"
            fill="{PALETTE['teal_mid']}" stroke="{ink}" stroke-width="2.6"/>
      <!-- Distant grain sacks on stone shelf inside subterranean vault -->
      <ellipse cx="920" cy="898" rx="28" ry="18" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.0"/>
      <ellipse cx="965" cy="900" rx="26" ry="17" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.0"/>
    </svg>"""
    l1_ribs = _stylize_env_layer(svg_to_rgba(svg_l1, PLATE_W, PLATE_H), "cutout", seed=61, cast_shadow=True, shadow_offset=(7, 9))

    # Enhanced L2_mid: add chiselled keystone, Byzantine cross medallion, stone lamp plinth, iron bar bracket & boot cleat!
    svg_l2_detail = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <!-- Keystone & carved Byzantine heritage medallion above arch (x=1020, y=458) -->
      <polygon points="992,482 1048,482 1038,530 1002,530" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.8"/>
      <circle cx="1020" cy="422" r="28" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 1020 403 V 441 M 1001 422 H 1039" stroke="{PALETTE['terracotta_deep']}" stroke-width="3.4" stroke-linecap="round"/>

      <!-- Left iron U-bracket on jamb to receive the oak locking crossbar (x=858, y=756) -->
      <rect x="836" y="742" width="28" height="36" rx="3" fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="2.6"/>
      <circle cx="846" cy="751" r="3" fill="{PALETTE['ochre_base']}"/>
      <circle cx="846" cy="769" r="3" fill="{PALETTE['ochre_base']}"/>

      <!-- Carved stone lamp plinth & coiled hemp rope in right foreground-alcove (clean silhouette separation!) -->
      <rect x="1715" y="868" width="96" height="124" rx="3" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.8"/>
      <rect x="1706" y="856" width="114" height="18" rx="2" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.6"/>
      <!-- Coiled rope beside plinth -->
      <ellipse cx="1875" cy="978" rx="38" ry="13" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="1875" cy="968" rx="32" ry="11" fill="{PALETTE['ochre_warm']}" stroke="{ink}" stroke-width="2.2"/>

      <!-- Carved stone floor cleat aligned cleanly behind Keeper's planted rear boot -->
      <polygon points="1540,990 1574,990 1568,977 1548,977" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.4"/>
    </svg>"""
    l2_addon = _stylize_env_layer(svg_to_rgba(svg_l2_detail, PLATE_W, PLATE_H), "cutout", seed=62, cast_shadow=True, shadow_offset=(5, 6))
    mid_enriched = Image.alpha_composite(base["mid"], l2_addon)

    # Standalone Bronze Oil Lamp sprite (for sitting on stone plinth once Keeper sets it down)
    svg_lamp = f"""<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="-90 -90 180 180">
      {svg_shared_defs("cutout")}
      <circle cx="8" cy="-8" r="78" fill="url(#lamp_glow)"/>
      <path d="M -24 14 C -20 34, 18 35, 30 16 L 40 9 L 22 9 Z"
            fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.6" stroke-linejoin="round"/>
      <path d="M 32 8 C 27 -6, 34 -16, 37 -24 C 42 -14, 44 -3, 38 8 Z"
            fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="1.7"/>
    </svg>"""
    lamp_spr = svg_to_rgba(svg_lamp, 180, 180)

    # Hinged Oak Crossbar sprite (pivots down across sealed stone disc at end of Shot 2!)
    svg_bar = f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="48" viewBox="0 0 440 48">
      <rect x="8" y="10" width="424" height="26" rx="4" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="3.0"/>
      <line x1="20" y1="19" x2="418" y2="19" stroke="{PALETTE['ochre_base']}" stroke-width="2.0" opacity="0.55"/>
      <circle cx="408" cy="23" r="6" fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="2.2"/>
    </svg>"""
    bar_spr = _stylize_env_layer(svg_to_rgba(svg_bar, 440, 48), "cutout", seed=63, cast_shadow=True, shadow_offset=(5, 7))

    return {
        "bg": base["bg"],
        "ribs": l1_ribs,
        "mid": mid_enriched,
        "door": base["door"],
        "lamp": lamp_spr,
        "bar": bar_spr,
        "fg": base["fg"],
    }


@lru_cache(maxsize=2)
def build_v61_reception_layers() -> Dict[str, Image.Image]:
    """Build enriched outer approach corridor with mobile-legible RECEPTION plaque & stone masonry."""
    ink = PALETTE["charcoal_ink"]
    svg_corr = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{PLATE_W}" height="{PLATE_H}" viewBox="0 0 {PLATE_W} {PLATE_H}">
      {svg_shared_defs("cutout")}
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="{PALETTE['parchment_warm']}"/>
      <rect width="{PLATE_W}" height="{PLATE_H}" fill="url(#tuff_strata)" opacity="0.68"/>

      <!-- Subtle carved wall pilaster & recessed tool marks on left wall (adds depth without clutter) -->
      <rect x="460" y="320" width="54" height="670" fill="{PALETTE['parchment_shadow']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 448 320 H 526 V 346 H 448 Z" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Recessed arched rock doorframe holding the sealed 500-kg Circular Millstone -->
      <path d="M 1100 990 L 1100 610 C 1100 415, 1690 415, 1690 610 L 1690 990 Z"
            fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.2"/>
      <path d="M 1074 990 L 1074 605 C 1074 385, 1716 385, 1716 605 L 1716 990"
            fill="none" stroke="{ink}" stroke-width="3.0"/>

      <!-- Massive Sealed Circular Millstone Boulder (cx=1395, cy=735, R=262) -->
      <circle cx="1395" cy="735" r="262" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="4.2"/>
      <circle cx="1395" cy="735" r="262" fill="url(#tuff_strata)" opacity="0.62"/>
      <circle cx="1395" cy="735" r="210" fill="none" stroke="{ink}" stroke-width="2.2" stroke-dasharray="24 14" opacity="0.65"/>
      <circle cx="1395" cy="735" r="130" fill="none" stroke="{ink}" stroke-width="1.8" stroke-dasharray="14 18" opacity="0.52"/>
      <path d="M 1395 490 L 1395 532 M 1640 735 L 1598 735 M 1395 980 L 1395 938 M 1150 735 L 1192 735
               M 1567 563 L 1537 593 M 1223 907 L 1253 877 M 1567 907 L 1537 877 M 1223 563 L 1253 593"
            stroke="{ink}" stroke-width="2.8" stroke-linecap="round" opacity="0.68"/>
      <!-- Central 12cm spy-hole aperture at (1395, 720, r=38) -->
      <circle cx="1395" cy="720" r="48" fill="none" stroke="{ink}" stroke-width="2.4"/>
      <circle cx="1395" cy="720" r="38" fill="#14171A" stroke="{ink}" stroke-width="3.6"/>

      <!-- Enlarged Mobile-Readable Crooked 'RECEPTION' Plaque & Hanging Knocking-Rock -->
      <g transform="translate(895, 575) rotate(-3.2)">
        <line x1="98" y1="-34" x2="28" y2="0" stroke="{ink}" stroke-width="2.6"/>
        <line x1="98" y1="-34" x2="168" y2="0" stroke="{ink}" stroke-width="2.6"/>
        <circle cx="98" cy="-34" r="5" fill="{ink}"/>
        <rect x="0" y="0" width="196" height="84" rx="5" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.2"/>
        <rect x="7" y="7" width="182" height="70" fill="none" stroke="{ink}" stroke-width="1.4"/>
        <line x1="98" y1="84" x2="98" y2="132" stroke="{ink}" stroke-width="2.4"/>
        <ellipse cx="98" cy="140" rx="11" ry="8.5" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="2.6"/>
      </g>

      <!-- Warm flickering wall sconce on left wall -->
      <circle cx="635" cy="545" r="155" fill="url(#lamp_glow)"/>
      <path d="M 565 520 L 640 520 L 632 552" fill="none" stroke="{ink}" stroke-width="3.8"/>
      <path d="M 616 562 C 620 578, 648 578, 656 564 L 664 559 L 648 559 Z"
            fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.4"/>
      <path d="M 658 558 C 654 546, 660 537, 662 530 C 666 538, 668 548, 663 558 Z"
            fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="1.5"/>

      <!-- Stone Corridor Floor -->
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.4"/>
      <rect x="0" y="990" width="{PLATE_W}" height="360" fill="url(#tuff_strata)" opacity="0.52"/>
    </svg>"""
    corr = _stylize_env_layer(svg_to_rgba(svg_corr, PLATE_W, PLATE_H), "cutout", seed=71, cast_shadow=False)
    dc = ImageDraw.Draw(corr)
    f_plq = load_archive_font("sans_bold", 23)
    f_sub = load_archive_font("mono_medium", 14)
    dc.text((918, 588), "RECEPTION", fill=hex_to_rgb(ink), font=f_plq)
    dc.text((912, 620), "KNOCK WITH ROCK ->", fill=hex_to_rgb(PALETTE["terracotta_deep"]), font=f_sub)

    svg_parcel = f"""<svg xmlns="http://www.w3.org/2000/svg" width="136" height="100" viewBox="0 0 136 100">
      {svg_shared_defs("cutout")}
      <ellipse cx="68" cy="88" rx="50" ry="8" fill="#14171A" opacity="0.40"/>
      <rect x="23" y="22" width="90" height="64" rx="4" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <rect x="23" y="22" width="90" height="64" rx="4" fill="url(#hatch_light)" opacity="0.42"/>
      <line x1="68" y1="22" x2="68" y2="86" stroke="{ink}" stroke-width="2.8"/>
      <line x1="23" y1="54" x2="113" y2="54" stroke="{ink}" stroke-width="2.8"/>
      <path d="M 68 22 C 54 7, 46 15, 68 22 C 90 15, 82 7, 68 22" fill="none" stroke="{ink}" stroke-width="2.5"/>
      <circle cx="68" cy="54" r="11.5" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>
    </svg>"""
    parcel_spr = _stylize_env_layer(svg_to_rgba(svg_parcel, 136, 100), "cutout", seed=72, cast_shadow=True, shadow_offset=(4, 5))

    return {"corridor": corr, "parcel": parcel_spr, "fg": build_shot1_layers("cutout")["fg"]}


def _draw_mobile_callout(
    draw: ImageDraw.ImageDraw,
    box_xy: Tuple[int, int, int, int],
    target_xy: Tuple[int, int],
    title: str,
    subtitle: str,
    title_rgb: Tuple[int, int, int],
) -> None:
    """Render high-contrast mobile-legible museum specimen card (>=26px title, >=21px subtitle)."""
    x0, y0, x1, y1 = box_xy
    tx, ty = target_xy
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    card_bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 246)
    shadow_bg = (18, 21, 24, 110)

    # Leader line from card bottom/center to target with circular terminal dot
    anchor_x = max(x0 + 36, min(x1 - 36, tx))
    anchor_y = y1 if ty >= y1 else y0
    draw.line([(anchor_x, anchor_y), (tx, ty)], fill=ink, width=4)
    draw.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=title_rgb, outline=ink, width=2)

    # Soft card drop shadow + crisp 3px bordered ivory specimen card
    draw.rounded_rectangle([x0 + 5, y0 + 6, x1 + 5, y1 + 6], radius=6, fill=shadow_bg)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=card_bg, outline=ink, width=3)

    f_title = load_archive_font("mono_medium", 25)
    f_sub = load_archive_font("sans_medium", 21)
    draw.text((x0 + 18, y0 + 13), title, fill=title_rgb, font=f_title)
    draw.text((x0 + 18, y0 + 48), subtitle, fill=ink, font=f_sub)


def render_v61_frame(frame_idx: int) -> Image.Image:
    """Render frame `frame_idx` (0..584) of the V6.1 Refined Paper Archive preview @ 1920x1080p24."""
    t_sec = frame_idx / float(FPS)

    # =======================================================================
    # SHOT 1 (0.00s .. 4.42s, Frames 0..105): Wide Subterranean Establishing Shot
    # =======================================================================
    if frame_idx < 106:
        layers = build_v61_threshold_layers()
        # Calm camera: 1.35s hold -> gentle 6.2 px/s drift (18px over 2.4s) -> 0.67s hold
        if t_sec < 1.35:
            u_cam = 0.0
        elif t_sec < 3.75:
            u_cam = cosine_ease((t_sec - 1.35) / 2.40)
        else:
            u_cam = 1.0

        cam_x = 34.0 - 18.0 * u_cam
        cam_y = 6.0 - 6.0 * u_cam
        zoom = 1.01 + 0.015 * u_cam

        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.24, zoom=zoom)
        canvas.alpha_composite(_crop_parallax_layer(layers["ribs"], cam_x, cam_y, parallax=0.56, zoom=zoom))
        canvas.alpha_composite(_crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.86, zoom=zoom))

        # Stone door resting open at wx=1310
        door_wx, door_wy = 1310.0, 762.0
        dsx, dsy, dz = _world_to_screen(door_wx, door_wy, cam_x, cam_y, parallax=0.90, zoom=zoom)
        dw, dh = int(round(layers["door"].width * dz)), int(round(layers["door"].height * dz))
        canvas.alpha_composite(layers["door"].resize((dw, dh), Image.Resampling.BILINEAR), (dsx - dw // 2, dsy - dh // 2))

        # Lamp placed onto carved stone plinth at t >= 1.95s
        lamp_on_plinth = t_sec >= 1.95
        if lamp_on_plinth:
            lsx, lsy, lz = _world_to_screen(1762.0, 838.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
            lw = int(round(140 * lz))
            canvas.alpha_composite(layers["lamp"].resize((lw, lw), Image.Resampling.BILINEAR), (lsx - lw // 2, lsy - lw // 2))

        # Keeper posture & micro-expressions:
        # 0..1.2s: Holds lamp, subtle blink at 0.75..0.92s
        # 1.2..2.2s: Sets lamp onto stone plinth
        # 2.2..4.42s: Steps to stone disc, tilts head up to appraise boulder, places palms flush on rim!
        blink_amt = 6.5 if 0.75 <= t_sec <= 0.92 else None
        if t_sec < 1.20:
            base_p = POSE_LIBRARY["idle_lantern"]
            pose = CharacterPose(**{**base_p.__dict__, "lid_drop": blink_amt, "pupil_dx": 3.5, "pupil_dy": 0.5})
            keeper_wx = 1625.0
        elif t_sec < 1.95:
            u = (t_sec - 1.20) / 0.75
            set_p = CharacterPose(
                **{
                    **POSE_LIBRARY["idle_lantern"].__dict__,
                    "facing": 1,
                    "torso_lean": 14.0,
                    "head_tilt": 8.0,
                    "sh_front": -22.0,
                    "el_front": -28.0,
                    "pupil_dx": 4.5,
                    "pupil_dy": 2.5,
                }
            )
            pose = lerp_pose(POSE_LIBRARY["idle_lantern"], set_p, u)
            keeper_wx = 1625.0 + 35.0 * cosine_ease(u)
        else:
            u = min(1.0, (t_sec - 1.95) / 2.15)
            start_turn = CharacterPose(
                **{
                    **POSE_LIBRARY["sealed_exhale"].__dict__,
                    "head_tilt": -9.0,
                    "pupil_dx": 5.0,
                    "pupil_dy": -2.2,
                    "brow_raise": 3.5,
                    "brow_tilt": -4.0,
                }
            )
            end_brace = CharacterPose(
                **{
                    **POSE_LIBRARY["brace_boulder"].__dict__,
                    "pupil_dx": 5.0,
                    "pupil_dy": -1.0,
                    "brow_raise": 1.5,
                }
            )
            pose = lerp_pose(start_turn, end_brace, u)
            # Lock palm contact flush on outer stone rim at door_wx + 238!
            keeper_wx = 1660.0 - (1660.0 - (door_wx + 238.0)) * cosine_ease(u)

        ksx, ksy, kz = _world_to_screen(keeper_wx, 992.0, cam_x, cam_y, parallax=0.92, zoom=zoom)
        base_kspr = render_character_sprite(pose, style_mode="cutout", height_px=520)
        ch_h = int(round(500 * kz))
        ch_w = int(round(base_kspr.width * (ch_h / 520.0)))
        canvas.alpha_composite(
            base_kspr.resize((ch_w, ch_h), Image.Resampling.BILINEAR),
            (ksx - int(ch_w * 0.24), ksy - int(ch_h * 0.90)),
        )

        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.42, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # SHOT 2 (4.42s .. 9.71s, Frames 106..232): Medium Action Shot (Hand Contact & Weight)
    # =======================================================================
    if frame_idx < 233:
        layers = build_v61_threshold_layers()
        local_t = t_sec - 4.42  # 0.0 .. 5.29s

        # Calm medium framing (zoom=1.30 -> 1.32) tracking the boulder settle without rushing!
        u_cam = cosine_ease(min(1.0, max(0.0, (local_t - 0.35) / 4.10)))
        cam_x = 135.0 - 95.0 * u_cam  # Smooth ~7.5 px/s world glide keeping Keeper + Door centered
        cam_y = 68.0 - 8.0 * u_cam
        zoom = 1.30 + 0.02 * u_cam

        canvas = _crop_parallax_layer(layers["bg"], cam_x, cam_y, parallax=0.24, zoom=zoom)
        canvas.alpha_composite(_crop_parallax_layer(layers["ribs"], cam_x, cam_y, parallax=0.56, zoom=zoom))
        canvas.alpha_composite(_crop_parallax_layer(layers["mid"], cam_x, cam_y, parallax=0.88, zoom=zoom))

        # Lamp stays glowing on the stone plinth in background right
        lsx, lsy, lz = _world_to_screen(1762.0, 838.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        lw = int(round(140 * lz))
        canvas.alpha_composite(layers["lamp"].resize((lw, lw), Image.Resampling.BILINEAR), (lsx - lw // 2, lsy - lw // 2))

        # Stone Door Roll (0.25s anticipation -> 0.25..4.15s heavy 2-drive roll -> 4.15..5.29s sealed + crossbar drop!)
        if local_t < 0.25:
            u_roll = 0.0
        elif local_t < 4.15:
            raw = (local_t - 0.25) / 3.90
            ripple = 0.022 * math.sin(raw * 2.0 * 2.0 * math.pi) * (1.0 - raw)
            u_roll = max(0.0, min(1.0, cosine_ease(raw) + ripple))
        else:
            u_roll = 1.0

        door_wx = 1310.0 - 290.0 * u_roll
        door_wy = 762.0
        rot_deg = (290.0 * u_roll / 238.0) * (180.0 / math.pi)

        door_rot = layers["door"].rotate(rot_deg, resample=Image.Resampling.BILINEAR)
        dsx, dsy, dz = _world_to_screen(door_wx, door_wy, cam_x, cam_y, parallax=0.90, zoom=zoom)
        dw, dh = int(round(door_rot.width * dz)), int(round(door_rot.height * dz))
        canvas.alpha_composite(door_rot.resize((dw, dh), Image.Resampling.BILINEAR), (dsx - dw // 2, dsy - dh // 2))

        # Hinged Oak Locking Crossbar pivots down across the sealed stone disc at local_t >= 4.15s!
        if local_t >= 4.05:
            u_bar = cosine_ease(min(1.0, (local_t - 4.05) / 0.55))
            bar_ang = -52.0 * (1.0 - u_bar)
            bar_rot = layers["bar"].rotate(bar_ang, resample=Image.Resampling.BILINEAR, expand=True)
            bsx, bsy, bz = _world_to_screen(1045.0, 760.0, cam_x, cam_y, parallax=0.91, zoom=zoom)
            bw, bh = int(round(bar_rot.width * bz)), int(round(bar_rot.height * bz))
            canvas.alpha_composite(bar_rot.resize((bw, bh), Image.Resampling.BILINEAR), (bsx - bw // 2, bsy - bh // 2))

        # Keeper Weight Transfer & Verified Flush Outer-Rim Contact:
        if local_t < 0.25:
            pose = lerp_pose(POSE_LIBRARY["brace_boulder"], POSE_LIBRARY["heave_roll_drive"], local_t / 0.25)
            keeper_wx = door_wx + 236.0
        elif local_t < 4.15:
            phase = ((local_t - 0.25) / 3.90 * 2.0) % 1.0
            cyc = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)
            p_rec = CharacterPose(**{**POSE_LIBRARY["heave_roll_recover"].__dict__, "shoulder_shrug": 2.0, "pupil_dy": 1.0})
            p_drv = CharacterPose(**{**POSE_LIBRARY["heave_roll_drive"].__dict__, "shoulder_shrug": 5.5, "pupil_dy": 1.5})
            pose = lerp_pose(p_rec, p_drv, cyc)
            # Exact flush outer-rim palm contact throughout push!
            keeper_wx = door_wx + 234.0 + 4.0 * (1.0 - cyc)
        else:
            u_rel = min(1.0, (local_t - 4.15) / 0.75)
            blink_end = 6.8 if 4.85 <= local_t <= 5.02 else 2.5
            exhale_p = CharacterPose(
                **{
                    **POSE_LIBRARY["sealed_exhale"].__dict__,
                    "shoulder_shrug": -2.5 * cosine_ease(u_rel),
                    "lid_drop": blink_end,
                    "brow_tilt": -4.0,
                    "pupil_dx": -3.5,
                }
            )
            pose = lerp_pose(POSE_LIBRARY["heave_roll_recover"], exhale_p, u_rel)
            keeper_wx = door_wx + 238.0 + 26.0 * cosine_ease(u_rel)

        ksx, ksy, kz = _world_to_screen(keeper_wx, 992.0, cam_x, cam_y, parallax=0.90, zoom=zoom)
        base_kspr = render_character_sprite(pose, style_mode="cutout", height_px=520)
        ch_h = int(round(500 * kz))
        ch_w = int(round(base_kspr.width * (ch_h / 520.0)))
        canvas.alpha_composite(
            base_kspr.resize((ch_w, ch_h), Image.Resampling.BILINEAR),
            (ksx - int(ch_w * 0.24), ksy - int(ch_h * 0.90)),
        )

        # Chalk dust motes rising from recessed stone groove
        if 0.3 <= local_t <= 4.5:
            dm = ImageDraw.Draw(canvas)
            m_alpha = int(175 * math.sin(min(1.0, (local_t - 0.3) / 4.2) * math.pi))
            m_rgb = hex_to_rgb(PALETTE["parchment_ivory"])
            for mi in range(8):
                mx = dsx - 50 + mi * 24 + int(9 * math.sin(t_sec * 3.2 + mi))
                my = dsy + int(222 * dz) - int(((t_sec * 30 + mi * 11) % 42))
                rm = 3 + (mi % 3)
                dm.ellipse([mx - rm, my - rm, mx + rm, my + rm], fill=(*m_rgb, m_alpha))

        canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.35, zoom=zoom))
        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # SHOT 3 (9.71s .. 17.75s, Frames 233..425): Architectural Cutaway (Mobile-Readable)
    # =======================================================================
    if frame_idx < 426:
        layers = build_shot2_layers("cutout")
        local_t = t_sec - 9.71  # 0.0 .. 8.04s

        # Calm, unhurried diagram scan (~18 px/s, NEVER accelerated for faster speech!)
        if local_t < 1.60:
            u_pan = 0.0
        elif local_t < 6.50:
            u_pan = cosine_ease((local_t - 1.60) / 4.90)
        else:
            u_pan = 1.0

        cam_x = -55.0 + 110.0 * u_pan
        cam_y = -6.0 + 12.0 * u_pan
        zoom = 1.03

        canvas = _crop_parallax_layer(layers["cav"], cam_x, cam_y, parallax=0.45, zoom=zoom)

        # Animated descending O2 air-current chevrons in 55m Ventilation Shaft
        d_air = ImageDraw.Draw(canvas)
        air_col = hex_to_rgb(PALETTE["teal_verdigris"])
        for ai in range(7):
            wy_a = 290.0 + ((ai * 125.0 + local_t * 64.0) % 830.0)
            asx, asy, az = _world_to_screen(438.0, wy_a, cam_x, cam_y, parallax=0.85, zoom=zoom)
            aw, ah = int(22 * az), int(12 * az)
            d_air.line([(asx - aw, asy - ah), (asx, asy), (asx + aw, asy - ah)], fill=(*air_col, 235), width=4)

        # Stooped single-file unwanted visitors jammed in the 0.65m bottleneck corridor
        shuf = 10.0 * math.sin(local_t * 2.0) if local_t < 5.8 else 0.0
        qsx, qsy, qz = _world_to_screen(740.0 + shuf, 760.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        qw, qh = int(round(650 * qz)), int(round(215 * qz))
        canvas.alpha_composite(layers["queue"].resize((qw, qh), Image.Resampling.BILINEAR), (qsx, qsy))

        # Defender Nikephoros standing comfortably upright in spacious right chamber with subtle sip & brow raise!
        sip_lift = 0.5 - 0.5 * math.cos(min(1.0, max(0.0, (local_t - 3.5) / 2.2)) * math.pi)
        def_pose = CharacterPose(
            **{
                **POSE_LIBRARY["defender_cup"].__dict__,
                "el_front": -68.0 - 16.0 * sip_lift,
                "head_tilt": 2.0 + 4.0 * sip_lift,
                "brow_raise": 3.0 * sip_lift,
                "pupil_dx": -3.0,
            }
        )
        dsx, dsy, dz = _world_to_screen(1720.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
        base_dspr = render_character_sprite(def_pose, style_mode="cutout", height_px=350)
        dh_px = int(round(335 * dz))
        dw_px = int(round(base_dspr.width * (dh_px / 350.0)))
        canvas.alpha_composite(
            base_dspr.resize((dw_px, dh_px), Image.Resampling.BILINEAR),
            (dsx - dw_px // 2, dsy - int(dh_px * 0.90)),
        )

        canvas.alpha_composite(_crop_parallax_layer(layers["cut"], cam_x, cam_y, parallax=0.85, zoom=zoom))

        # Mobile-First High-Contrast Museum Callouts (>=25px bold headers, >=21px subtitles!)
        d_ov = ImageDraw.Draw(canvas, "RGBA")
        ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
        teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
        terra_rgb = hex_to_rgb(PALETTE["terracotta_deep"])
        card_bg = (*hex_to_rgb(PALETTE["parchment_ivory"]), 246)

        # Top Section Banner
        d_ov.rounded_rectangle([48, 38, 865, 128], radius=6, fill=card_bg, outline=ink_rgb, width=3)
        d_ov.text((68, 48), "DERINKUYU SECTION · LEVELS I–III", fill=ink_rgb, font=load_archive_font("sans_bold", 27))
        d_ov.text((68, 86), "55 m Air Shaft  ·  0.65 m Choke Tunnel  ·  500 kg Stone Disc", fill=teal_rgb, font=load_archive_font("sans_medium", 21))

        # Callout 1: Choke-Point Calipers & Mobile Specimen Card
        if local_t >= 0.30:
            cx1, cy_top, _ = _world_to_screen(1015.0, 785.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            _, cy_bot, _ = _world_to_screen(1015.0, 955.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            d_ov.line([(cx1, cy_top), (cx1, cy_bot)], fill=teal_rgb, width=4)
            d_ov.line([(cx1 - 18, cy_top), (cx1 + 18, cy_top)], fill=teal_rgb, width=4)
            d_ov.line([(cx1 - 18, cy_bot), (cx1 + 18, cy_bot)], fill=teal_rgb, width=4)
            bx = max(180, cx1 - 270)
            by = max(150, cy_top - 148)
            _draw_mobile_callout(
                d_ov,
                (bx, by, bx + 535, by + 88),
                (cx1, cy_top - 2),
                "0.65 m SINGLE-FILE CORRIDOR",
                "Low ceiling forces stooping approach",
                terra_rgb,
            )

        # Callout 2: Recessed Millstone Barrier
        if local_t >= 4.05:
            sx2, sy2, _ = _world_to_screen(1430.0, 625.0, cam_x, cam_y, parallax=0.85, zoom=zoom)
            bx2 = min(OUT_W - 545, max(760, sx2 - 120))
            by2 = max(150, sy2 - 152)
            _draw_mobile_callout(
                d_ov,
                (bx2, by2, bx2 + 505, by2 + 88),
                (sx2, sy2),
                "500 kg MILLSTONE BARRIER",
                "Bottleneck limit: 1 visitor at a time",
                teal_rgb,
            )

        canvas.alpha_composite(_style_frame_chrome("cutout"))
        return canvas.convert("RGB")

    # =======================================================================
    # SHOT 4 (17.75s .. 24.375s, Frames 426..584): Intimate Medium-Close Parcel Gag
    # =======================================================================
    layers = build_v61_reception_layers()
    local_t = t_sec - 17.75  # 0.0 .. 6.625s

    # Intimate Medium-Close Two-Shot (zoom = 1.40 -> 1.44, serene 4.8 px/s drift!)
    u_push = cosine_ease(min(1.0, max(0.0, (local_t - 0.90) / 4.40)))
    cam_x = -55.0 + 22.0 * u_push
    cam_y = 26.0 + 10.0 * u_push
    zoom = 1.40 + 0.04 * u_push

    canvas = _crop_parallax_layer(layers["corridor"], cam_x, cam_y, parallax=0.88, zoom=zoom)

    # Spy-hole Eye Tracking & Preserved Comedic Pause Shutter Slide (20.38s..21.25s -> local_t 2.63..3.50s!)
    psx, psy, pz = _world_to_screen(1395.0, 720.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
    pr = int(round(34 * pz))
    d_peep = ImageDraw.Draw(canvas)
    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])

    if local_t < 2.68:
        eye_dx = -5 if local_t < 1.1 else (-9 if local_t < 2.0 else -3)
        eye_dy = 0 if local_t < 1.1 else (5 if local_t < 1.9 else 0)
        blink = 2.22 <= local_t <= 2.42
        for ex_off in (-12, 12):
            ex = psx + int(ex_off * pz)
            ey = psy + int(eye_dy * pz)
            if blink:
                d_peep.line([(ex - 9, ey), (ex + 9, ey)], fill=hex_to_rgb(PALETTE["parchment_light"]), width=3)
            else:
                d_peep.ellipse([ex - 10, ey - 7, ex + 10, ey + 7], fill=hex_to_rgb(PALETTE["parchment_ivory"]), outline=ink_rgb, width=2)
                d_peep.ellipse([ex + eye_dx - 4, ey - 4, ex + eye_dx + 4, ey + 4], fill=ink_rgb)
    else:
        u_shut = min(1.0, (local_t - 2.68) / 0.28)
        shutter_col = hex_to_rgb(PALETTE["ochre_umber"])
        hole_d = 2 * pr
        shut_img = Image.new("RGBA", (hole_d, hole_d), (20, 23, 26, 255))
        sd = ImageDraw.Draw(shut_img)
        shut_h = int(round(hole_d * u_shut))
        sd.rectangle([0, 0, hole_d, shut_h], fill=(*shutter_col, 255))
        sd.line([(0, shut_h), (hole_d, shut_h)], fill=(*ink_rgb, 255), width=3)
        sd.ellipse([pr - 5, max(2, shut_h - 14), pr + 5, max(12, shut_h - 4)], fill=(*ink_rgb, 255))
        mask = Image.new("L", (hole_d, hole_d), 0)
        ImageDraw.Draw(mask).ellipse([1, 1, hole_d - 2, hole_d - 2], fill=255)
        canvas.paste(shut_img, (psx - pr, psy - pr), mask)
        d_peep.ellipse([psx - pr, psy - pr, psx + pr, psy + pr], outline=ink_rgb, width=3)

    # Courier Rich Micro-Acting & Grounded Parcel Placement:
    # 0.00..1.35s: Glances up at crooked RECEPTION plaque (head_tilt=-8, pupil_dy=-2.5, brow_raise=+4)
    # 1.35..2.95s: Looks into spy-hole as shutter slides closed
    # 2.95..3.55s: Resigned blink + subtle shoulder sigh drop during comedic silence!
    # 3.55..4.60s: Grounded crouch placing parcel on stone floor ('There was also no obvious place...')
    # 4.60..5.55s: Rises empty-handed
    # 5.55..6.625s: Turns pupils toward audience (-4.5) with arched eyebrow (-7 deg)!
    parcel_on_floor = False
    if local_t < 1.35:
        c_pose = CharacterPose(
            **{
                **POSE_LIBRARY["courier_parcel_wait"].__dict__,
                "head_tilt": -8.0,
                "pupil_dx": 4.0,
                "pupil_dy": -2.5,
                "brow_raise": 4.0,
                "brow_tilt": -8.0,
            }
        )
    elif local_t < 2.95:
        u_gaze = min(1.0, (local_t - 1.35) / 0.55)
        p_sign = CharacterPose(
            **{
                **POSE_LIBRARY["courier_parcel_wait"].__dict__,
                "head_tilt": -8.0,
                "pupil_dx": 4.0,
                "pupil_dy": -2.5,
                "brow_raise": 4.0,
            }
        )
        p_hole = CharacterPose(
            **{
                **POSE_LIBRARY["courier_parcel_wait"].__dict__,
                "head_tilt": -2.0,
                "pupil_dx": 5.0,
                "pupil_dy": 0.5,
                "brow_raise": 1.5,
            }
        )
        c_pose = lerp_pose(p_sign, p_hole, u_gaze)
    elif local_t < 3.55:
        # Resigned sigh + slow blink during deadpan comedic hold!
        sigh_u = cosine_ease((local_t - 2.95) / 0.60)
        blink_l = 7.0 if 3.02 <= local_t <= 3.24 else 2.5
        c_pose = CharacterPose(
            **{
                **POSE_LIBRARY["courier_parcel_wait"].__dict__,
                "expression": "deadpan_neutral",
                "head_tilt": -2.0 + 5.0 * sigh_u,
                "shoulder_shrug": -4.5 * sigh_u,
                "lid_drop": blink_l,
                "pupil_dx": 4.0,
                "pupil_dy": 2.0 * sigh_u,
            }
        )
    elif local_t < 4.60:
        u_down = (local_t - 3.55) / 1.05
        sigh_done = CharacterPose(
            **{
                **POSE_LIBRARY["courier_parcel_wait"].__dict__,
                "expression": "deadpan_neutral",
                "head_tilt": 3.0,
                "shoulder_shrug": -4.0,
                "pupil_dy": 2.5,
            }
        )
        c_pose = lerp_pose(sigh_done, POSE_LIBRARY["courier_set_down"], u_down)
    elif local_t < 5.55:
        parcel_on_floor = True
        u_up = (local_t - 4.60) / 0.95
        down_empty = CharacterPose(
            **{
                **POSE_LIBRARY["courier_set_down"].__dict__,
                "prop_front": "none",
                "hand_front": "relaxed_hang",
            }
        )
        audience_look = CharacterPose(
            **{
                **POSE_LIBRARY["courier_side_eye_empty"].__dict__,
                "head_tilt": 3.5,
                "pupil_dx": -4.5,
                "pupil_dy": 0.5,
                "lid_drop": 3.2,
                "brow_tilt": -7.0,
                "brow_raise": 3.0,
                "shoulder_shrug": -2.0,
            }
        )
        c_pose = lerp_pose(down_empty, audience_look, u_up)
    else:
        parcel_on_floor = True
        c_pose = CharacterPose(
            **{
                **POSE_LIBRARY["courier_side_eye_empty"].__dict__,
                "head_tilt": 3.5,
                "pupil_dx": -4.5,
                "pupil_dy": 0.5,
                "lid_drop": 3.2,
                "brow_tilt": -7.0,
                "brow_raise": 3.0,
                "shoulder_shrug": -2.0,
            }
        )

    if parcel_on_floor:
        bx, by, bz = _world_to_screen(1025.0, 992.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
        pw, ph = int(round(136 * bz)), int(round(100 * bz))
        canvas.alpha_composite(layers["parcel"].resize((pw, ph), Image.Resampling.BILINEAR), (bx - pw // 2, by - int(ph * 0.88)))

    csx, csy, cz = _world_to_screen(830.0, 992.0, cam_x, cam_y, parallax=0.88, zoom=zoom)
    base_cspr = render_character_sprite(c_pose, style_mode="cutout", height_px=520)
    ch_px = int(round(505 * cz))
    cw_px = int(round(base_cspr.width * (ch_px / 520.0)))
    canvas.alpha_composite(
        base_cspr.resize((cw_px, ch_px), Image.Resampling.BILINEAR),
        (csx - int(cw_px * 0.46), csy - int(ch_px * 0.90)),
    )

    canvas.alpha_composite(_crop_parallax_layer(layers["fg"], cam_x, cam_y, parallax=1.32, zoom=zoom))
    canvas.alpha_composite(_style_frame_chrome("cutout"))
    return canvas.convert("RGB")
