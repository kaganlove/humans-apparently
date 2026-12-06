"""V6 — The Paper Archive: Modular illustrated historical characters, hierarchical limb rig, and design sheets."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Optional, Tuple

from PIL import Image, ImageDraw

from .palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs
from .textures import (
    add_cutout_bevel_and_shadow,
    apply_paper_stock_grain,
    apply_screenprint_misregistration,
    svg_to_rgba,
)


@dataclass(frozen=True)
class CharacterPose:
    """Deterministic keyframe pose state for the modular Paper Archive character rig."""

    outfit: str = "keeper_terracotta"
    expression: str = "deadpan_neutral"
    hand_front: str = "lantern_grip"
    hand_back: str = "relaxed_hang"
    prop_front: str = "none"  # "none", "lantern", "parcel", "calipers", "cup"
    facing: int = 1  # +1 facing right, -1 facing left
    pelvis_y: float = 0.0
    torso_lean: float = 0.0
    head_tilt: float = 0.0
    sh_front: float = 18.0
    el_front: float = -28.0
    wr_front: float = 0.0
    sh_back: float = -14.0
    el_back: float = -18.0
    wr_back: float = 0.0
    hip_front: float = 8.0
    knee_front: float = 6.0
    hip_back: float = -10.0
    knee_back: float = 8.0
    cloak_flare: float = 0.0
    # V6.1 Micro-expression & posture refinement channels (continuous overrides when non-None)
    pupil_dx: Optional[float] = None
    pupil_dy: float = 0.5
    lid_drop: Optional[float] = None
    brow_tilt: Optional[float] = None
    brow_raise: float = 0.0
    shoulder_shrug: float = 0.0


# Canonical reusable key poses (convincing silhouettes & restrained comedy)
POSE_LIBRARY: Dict[str, CharacterPose] = {
    "idle_lantern": CharacterPose(
        outfit="keeper_terracotta",
        expression="weary_side_eye",
        hand_front="lantern_grip",
        hand_back="relaxed_hang",
        prop_front="lantern",
        facing=-1,
        torso_lean=3.0,
        head_tilt=-3.0,
        sh_front=-36.0,
        el_front=-48.0,
        sh_back=12.0,
        el_back=-14.0,
        hip_front=-6.0,
        knee_front=4.0,
        hip_back=8.0,
        knee_back=5.0,
    ),
    "brace_boulder": CharacterPose(
        outfit="keeper_terracotta",
        expression="deadpan_neutral",
        hand_front="brace_push",
        hand_back="brace_push",
        prop_front="none",
        facing=-1,
        pelvis_y=12.0,
        torso_lean=18.0,
        head_tilt=-8.0,
        sh_front=-62.0,
        el_front=-24.0,
        wr_front=28.0,
        sh_back=-52.0,
        el_back=-30.0,
        wr_back=24.0,
        hip_front=-24.0,
        knee_front=28.0,
        hip_back=22.0,
        knee_back=18.0,
        cloak_flare=8.0,
    ),
    "heave_roll_drive": CharacterPose(
        outfit="keeper_terracotta",
        expression="stoic_exertion",
        hand_front="brace_push",
        hand_back="brace_push",
        prop_front="none",
        facing=-1,
        pelvis_y=24.0,
        torso_lean=31.0,
        head_tilt=-14.0,
        sh_front=-78.0,
        el_front=-14.0,
        wr_front=35.0,
        sh_back=-68.0,
        el_back=-20.0,
        wr_back=30.0,
        hip_front=-36.0,
        knee_front=42.0,
        hip_back=34.0,
        knee_back=12.0,
        cloak_flare=18.0,
    ),
    "heave_roll_recover": CharacterPose(
        outfit="keeper_terracotta",
        expression="stoic_exertion",
        hand_front="brace_push",
        hand_back="brace_push",
        prop_front="none",
        facing=-1,
        pelvis_y=15.0,
        torso_lean=21.0,
        head_tilt=-9.0,
        sh_front=-65.0,
        el_front=-32.0,
        wr_front=26.0,
        sh_back=-56.0,
        el_back=-36.0,
        wr_back=22.0,
        hip_front=-18.0,
        knee_front=22.0,
        hip_back=18.0,
        knee_back=26.0,
        cloak_flare=10.0,
    ),
    "sealed_exhale": CharacterPose(
        outfit="keeper_terracotta",
        expression="weary_side_eye",
        hand_front="relaxed_hang",
        hand_back="relaxed_hang",
        prop_front="none",
        facing=-1,
        pelvis_y=2.0,
        torso_lean=-2.0,
        head_tilt=4.0,
        sh_front=10.0,
        el_front=-22.0,
        sh_back=-8.0,
        el_back=-16.0,
        hip_front=-5.0,
        knee_front=4.0,
        hip_back=7.0,
        knee_back=4.0,
        cloak_flare=-2.0,
    ),
    "defender_cup": CharacterPose(
        outfit="keeper_terracotta",
        expression="deadpan_neutral",
        hand_front="lantern_grip",
        hand_back="relaxed_hang",
        prop_front="cup",
        facing=-1,
        torso_lean=-1.0,
        head_tilt=2.0,
        sh_front=-44.0,
        el_front=-68.0,
        sh_back=14.0,
        el_back=-18.0,
        hip_front=-4.0,
        knee_front=3.0,
        hip_back=6.0,
        knee_back=3.0,
    ),
    "courier_parcel_wait": CharacterPose(
        outfit="courier_ochre_slate",
        expression="mild_disbelief",
        hand_front="parcel_hold",
        hand_back="parcel_hold",
        prop_front="parcel",
        facing=1,
        torso_lean=2.0,
        head_tilt=-4.0,
        sh_front=-34.0,
        el_front=-54.0,
        wr_front=-8.0,
        sh_back=-26.0,
        el_back=-48.0,
        hip_front=6.0,
        knee_front=4.0,
        hip_back=-8.0,
        knee_back=5.0,
    ),
    "courier_set_down": CharacterPose(
        outfit="courier_ochre_slate",
        expression="deadpan_neutral",
        hand_front="parcel_hold",
        hand_back="relaxed_hang",
        prop_front="parcel",
        facing=1,
        pelvis_y=32.0,
        torso_lean=34.0,
        head_tilt=-14.0,
        sh_front=-22.0,
        el_front=-14.0,
        wr_front=-16.0,
        sh_back=14.0,
        el_back=-22.0,
        hip_front=-34.0,
        knee_front=48.0,
        hip_back=16.0,
        knee_back=24.0,
        cloak_flare=10.0,
    ),
    "courier_side_eye_empty": CharacterPose(
        outfit="courier_ochre_slate",
        expression="weary_side_eye",
        hand_front="relaxed_hang",
        hand_back="relaxed_hang",
        prop_front="none",
        facing=1,
        pelvis_y=0.0,
        torso_lean=-2.0,
        head_tilt=3.0,
        sh_front=12.0,
        el_front=-18.0,
        sh_back=-10.0,
        el_back=-15.0,
        hip_front=5.0,
        knee_front=3.0,
        hip_back=-7.0,
        knee_back=4.0,
    ),
    "provisioner_amphora": CharacterPose(
        outfit="provisioner_teal",
        expression="deadpan_neutral",
        hand_front="caliper_point",
        hand_back="lantern_grip",
        prop_front="calipers",
        facing=-1,
        torso_lean=2.0,
        head_tilt=-2.0,
        sh_front=-34.0,
        el_front=-46.0,
        sh_back=14.0,
        el_back=-26.0,
        hip_front=-5.0,
        knee_front=3.0,
        hip_back=6.0,
        knee_back=4.0,
    ),
    "stooped_raider": CharacterPose(
        outfit="courier_ochre_slate",
        expression="stoic_exertion",
        hand_front="brace_push",
        hand_back="lantern_grip",
        prop_front="none",
        facing=1,
        pelvis_y=42.0,
        torso_lean=48.0,
        head_tilt=-26.0,
        sh_front=-58.0,
        el_front=-38.0,
        wr_front=20.0,
        sh_back=18.0,
        el_back=-34.0,
        hip_front=-44.0,
        knee_front=56.0,
        hip_back=22.0,
        knee_back=34.0,
        cloak_flare=14.0,
    ),
}


def lerp_pose(p0: CharacterPose, p1: CharacterPose, t: float) -> CharacterPose:
    """Smoothly interpolate numeric joint angles while preserving discrete modular swaps at midpoint."""
    u = max(0.0, min(1.0, t))
    # Smoothstep with subtle hold bias for paper-cutout feel
    s = u * u * (3.0 - 2.0 * u)
    mid = u >= 0.5
    def _opt_lerp(a: Optional[float], b: Optional[float]) -> Optional[float]:
        if a is None and b is None:
            return None
        va = 0.0 if a is None else a
        vb = va if b is None else b
        if a is None and b is not None:
            va = b
        return va + (vb - va) * s

    return CharacterPose(
        outfit=p1.outfit if mid else p0.outfit,
        expression=p1.expression if mid else p0.expression,
        hand_front=p1.hand_front if mid else p0.hand_front,
        hand_back=p1.hand_back if mid else p0.hand_back,
        prop_front=p1.prop_front if mid else p0.prop_front,
        facing=p1.facing if mid else p0.facing,
        pelvis_y=p0.pelvis_y + (p1.pelvis_y - p0.pelvis_y) * s,
        torso_lean=p0.torso_lean + (p1.torso_lean - p0.torso_lean) * s,
        head_tilt=p0.head_tilt + (p1.head_tilt - p0.head_tilt) * s,
        sh_front=p0.sh_front + (p1.sh_front - p0.sh_front) * s,
        el_front=p0.el_front + (p1.el_front - p0.el_front) * s,
        wr_front=p0.wr_front + (p1.wr_front - p0.wr_front) * s,
        sh_back=p0.sh_back + (p1.sh_back - p0.sh_back) * s,
        el_back=p0.el_back + (p1.el_back - p0.el_back) * s,
        wr_back=p0.wr_back + (p1.wr_back - p0.wr_back) * s,
        hip_front=p0.hip_front + (p1.hip_front - p0.hip_front) * s,
        knee_front=p0.knee_front + (p1.knee_front - p0.knee_front) * s,
        hip_back=p0.hip_back + (p1.hip_back - p0.hip_back) * s,
        knee_back=p0.knee_back + (p1.knee_back - p0.knee_back) * s,
        cloak_flare=p0.cloak_flare + (p1.cloak_flare - p0.cloak_flare) * s,
        pupil_dx=_opt_lerp(p0.pupil_dx, p1.pupil_dx),
        pupil_dy=p0.pupil_dy + (p1.pupil_dy - p0.pupil_dy) * s,
        lid_drop=_opt_lerp(p0.lid_drop, p1.lid_drop),
        brow_tilt=_opt_lerp(p0.brow_tilt, p1.brow_tilt),
        brow_raise=p0.brow_raise + (p1.brow_raise - p0.brow_raise) * s,
        shoulder_shrug=p0.shoulder_shrug + (p1.shoulder_shrug - p0.shoulder_shrug) * s,
    )


def _outfit_colors(outfit: str, style_mode: str) -> Dict[str, str]:
    """Return outfit color palette adapted cleanly to Cutout (A), Selective Engraving (B), or Diorama (C)."""
    ink = PALETTE["charcoal_ink"]
    ivory = PALETTE["parchment_ivory"]

    if style_mode == "engraving":
        # Monochrome ivory + iron-gall crosshatching EXCEPT selective terracotta on Keeper cloak & wax seal!
        is_keeper = outfit == "keeper_terracotta"
        return {
            "skin": ivory,
            "skin_shadow": PALETTE["parchment_light"],
            "tunic": ivory,
            "tunic_pat": "url(#hatch30)",
            "cloak": PALETTE["terracotta_base"] if is_keeper else ivory,
            "cloak_back": PALETTE["terracotta_deep"] if is_keeper else PALETTE["parchment_base"],
            "cloak_pat": "url(#hatch_light)" if is_keeper else "url(#crosshatch)",
            "trim": PALETTE["ochre_base"] if is_keeper else PALETTE["parchment_warm"],
            "leg": PALETTE["parchment_light"],
            "boot": PALETTE["parchment_warm"],
            "hat": PALETTE["parchment_base"],
            "hair": ink,
            "stroke": ink,
            "stroke_w": "2.6",
            "brad_op": "0.0",
        }

    # Cutout (A) and Hybrid Diorama (C)
    brad_op = "0.65" if style_mode == "cutout" else "0.0"
    stroke_w = "2.8" if style_mode == "cutout" else "3.3"

    if outfit == "keeper_terracotta":
        return {
            "skin": PALETTE["parchment_light"],
            "skin_shadow": PALETTE["parchment_warm"],
            "tunic": PALETTE["charcoal_slate"],
            "tunic_pat": "url(#woven_cloth)",
            "cloak": PALETTE["terracotta_base"],
            "cloak_back": PALETTE["terracotta_deep"],
            "cloak_pat": "url(#hatch_light)" if style_mode == "cutout" else "url(#halftone_dark)",
            "trim": PALETTE["ochre_base"],
            "leg": PALETTE["parchment_warm"],
            "boot": PALETTE["charcoal_deep"],
            "hat": PALETTE["charcoal_stone"],
            "hair": PALETTE["charcoal_ink"],
            "stroke": ink,
            "stroke_w": stroke_w,
            "brad_op": brad_op,
        }
    if outfit == "courier_ochre_slate":
        return {
            "skin": PALETTE["parchment_light"],
            "skin_shadow": PALETTE["parchment_warm"],
            "tunic": PALETTE["ochre_base"],
            "tunic_pat": "url(#woven_cloth)",
            "cloak": PALETTE["teal_deep"],
            "cloak_back": PALETTE["teal_abyss"],
            "cloak_pat": "url(#hatch_light)" if style_mode == "cutout" else "url(#halftone_dark)",
            "trim": PALETTE["terracotta_base"],
            "leg": PALETTE["charcoal_stone"],
            "boot": PALETTE["charcoal_ink"],
            "hat": PALETTE["teal_deep"],
            "hair": PALETTE["charcoal_deep"],
            "stroke": ink,
            "stroke_w": stroke_w,
            "brad_op": brad_op,
        }
    if outfit == "mason_tunic":
        return {
            "skin": PALETTE["parchment_warm"],
            "skin_shadow": PALETTE["parchment_dark"],
            "tunic": PALETTE["parchment_base"],
            "tunic_pat": "url(#woven_cloth)",
            "cloak": PALETTE["ochre_umber"],
            "cloak_back": PALETTE["charcoal_stone"],
            "cloak_pat": "url(#hatch_light)",
            "trim": PALETTE["terracotta_base"],
            "leg": PALETTE["parchment_dark"],
            "boot": PALETTE["charcoal_deep"],
            "hat": PALETTE["ochre_base"],
            "hair": PALETTE["charcoal_ink"],
            "stroke": ink,
            "stroke_w": stroke_w,
            "brad_op": brad_op,
        }
    if outfit == "villager_1963":
        return {
            "skin": PALETTE["parchment_light"],
            "skin_shadow": PALETTE["parchment_warm"],
            "tunic": PALETTE["parchment_ivory"],
            "tunic_pat": "url(#hatch_light)",
            "cloak": PALETTE["charcoal_stone"],
            "cloak_back": PALETTE["charcoal_slate"],
            "cloak_pat": "url(#woven_cloth)",
            "trim": PALETTE["terracotta_deep"],
            "leg": PALETTE["charcoal_slate"],
            "boot": PALETTE["charcoal_ink"],
            "hat": PALETTE["charcoal_stone"],
            "hair": PALETTE["charcoal_ink"],
            "stroke": ink,
            "stroke_w": stroke_w,
            "brad_op": brad_op,
        }
    if outfit == "tourist_modern":
        return {
            "skin": PALETTE["parchment_light"],
            "skin_shadow": PALETTE["parchment_warm"],
            "tunic": PALETTE["terracotta_soft"],
            "tunic_pat": "url(#woven_cloth)",
            "cloak": PALETTE["teal_mid"],
            "cloak_back": PALETTE["teal_deep"],
            "cloak_pat": "url(#hatch_light)",
            "trim": PALETTE["ochre_warm"],
            "leg": PALETTE["charcoal_slate"],
            "boot": PALETTE["ochre_umber"],
            "hat": PALETTE["ochre_warm"],
            "hair": PALETTE["charcoal_deep"],
            "stroke": ink,
            "stroke_w": stroke_w,
            "brad_op": brad_op,
        }
    # provisioner_teal / scholar
    return {
        "skin": PALETTE["parchment_light"],
        "skin_shadow": PALETTE["parchment_warm"],
        "tunic": PALETTE["teal_mid"],
        "tunic_pat": "url(#woven_cloth)",
        "cloak": PALETTE["teal_deep"],
        "cloak_back": PALETTE["charcoal_slate"],
        "cloak_pat": "url(#hatch_light)",
        "trim": PALETTE["ochre_warm"],
        "leg": PALETTE["parchment_base"],
        "boot": PALETTE["terracotta_deep"],
        "hat": PALETTE["ochre_base"],
        "hair": PALETTE["charcoal_ink"],
        "stroke": ink,
        "stroke_w": stroke_w,
        "brad_op": brad_op,
    }


def _svg_hand_and_prop(hand_pose: str, prop: str, c: Dict[str, str], style_mode: str) -> str:
    """Render sculptural illustrated hand pose plus optional held historical prop at wrist origin (0,0)."""
    ink = c["stroke"]
    sw = c["stroke_w"]
    skin = c["skin"]

    if hand_pose == "brace_push":
        # Sculpted upturned palm with filled thumb & fingers pressing flat against vertical stone
        hand_svg = f"""
        <g transform="rotate(-68)">
          <path d="M -9 -4
                   L -16 8 C -18 12, -13 16, -9 12 L -5 8
                   L -3 30 C -2 35, 3 35, 4 29 L 5 18
                   L 8 33 C 9 38, 14 37, 14 31 L 13 17
                   L 17 29 C 19 33, 23 31, 22 26 L 16 6
                   L 14 -6 Z"
                fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <path d="M -2 12 Q 6 15, 13 11" fill="none" stroke="{ink}" stroke-width="1.7" stroke-linecap="round"/>
        </g>
        """
    elif hand_pose == "parcel_hold":
        hand_svg = f"""
        <g transform="rotate(-18)">
          <path d="M -9 -2 C -11 12, -4 24, 12 24 C 22 24, 26 16, 20 8 C 14 2, 4 -4, -9 -2 Z"
                fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <path d="M 4 8 L 16 10" stroke="{ink}" stroke-width="2.0" stroke-linecap="round"/>
        </g>
        """
    elif hand_pose == "caliper_point":
        hand_svg = f"""
        <g>
          <path d="M -8 -2 C -10 12, -3 22, 9 21 L 24 28 C 27 29, 29 25, 25 21 L 13 12 C 14 4, 7 -3, -8 -2 Z"
                fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        </g>
        """
    elif hand_pose == "lantern_grip":
        hand_svg = f"""
        <g>
          <path d="M -9 -2 C -12 10, -7 22, 5 22 C 15 22, 18 12, 13 1 Z"
                fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <path d="M -3 9 L 9 9 M -2 15 L 8 15" stroke="{ink}" stroke-width="1.9" stroke-linecap="round"/>
        </g>
        """
    else:  # relaxed_hang
        hand_svg = f"""
        <g>
          <path d="M -8 -3 C -11 11, -7 25, 3 27 C 11 28, 15 18, 12 3 Z"
                fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <path d="M 0 15 L 2 25 M 6 14 L 8 23" stroke="{ink}" stroke-width="1.8" stroke-linecap="round"/>
        </g>
        """

    prop_svg = ""
    if prop == "lantern":
        lamp_body = PALETTE["ochre_base"] if style_mode != "engraving" else PALETTE["parchment_warm"]
        flame_col = PALETTE["ochre_glow"]
        prop_svg = f"""
        <g transform="translate(3, 18)">
          <circle cx="0" cy="36" r="56" fill="url(#lamp_glow)"/>
          <circle cx="0" cy="4" r="8" fill="none" stroke="{ink}" stroke-width="2.4"/>
          <line x1="-8" y1="12" x2="-13" y2="28" stroke="{ink}" stroke-width="2.0"/>
          <line x1="8" y1="12" x2="13" y2="28" stroke="{ink}" stroke-width="2.0"/>
          <!-- Cappadocian bronze boat-shaped oil lamp -->
          <path d="M -18 28 C -16 44, 14 45, 24 30 L 31 25 L 18 25 Z"
                fill="{lamp_body}" stroke="{ink}" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M 25 25 C 21 15, 26 8, 28 2 C 32 9, 34 17, 29 25 Z"
                fill="{flame_col}" stroke="{ink}" stroke-width="1.6"/>
        </g>
        """
    elif prop == "parcel":
        box_fill = PALETTE["parchment_warm"] if style_mode != "engraving" else PALETTE["parchment_ivory"]
        seal_fill = PALETTE["terracotta_base"]  # Selective terracotta kept in all modes!
        prop_svg = f"""
        <g transform="translate(18, -12) rotate(-6)">
          <rect x="-34" y="-26" width="76" height="54" rx="4"
                fill="{box_fill}" stroke="{ink}" stroke-width="2.8"/>
          <rect x="-34" y="-26" width="76" height="54" rx="4" fill="url(#hatch_light)" opacity="0.45"/>
          <!-- Twine cross-ties -->
          <line x1="4" y1="-26" x2="4" y2="28" stroke="{ink}" stroke-width="2.4"/>
          <line x1="-34" y1="1" x2="42" y2="1" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 4 -26 C -6 -36, -14 -30, 4 -26 C 20 -35, 16 -28, 4 -26" fill="none" stroke="{ink}" stroke-width="2.2"/>
          <!-- Terracotta wax seal -->
          <circle cx="4" cy="1" r="9.5" fill="{seal_fill}" stroke="{ink}" stroke-width="2.0"/>
        </g>
        """
    elif prop == "calipers":
        prop_svg = f"""
        <g transform="translate(18, 16) rotate(25)">
          <circle cx="0" cy="0" r="5" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.2"/>
          <line x1="-2" y1="4" x2="-16" y2="48" stroke="{ink}" stroke-width="3.0" stroke-linecap="round"/>
          <line x1="2" y1="4" x2="18" y2="46" stroke="{ink}" stroke-width="3.0" stroke-linecap="round"/>
        </g>
        """
    elif prop == "cup":
        cup_fill = PALETTE["terracotta_base"] if style_mode != "engraving" else PALETTE["parchment_warm"]
        prop_svg = f"""
        <g transform="translate(8, 2) rotate(12)">
          <path d="M -11 -14 L 13 -14 L 9 14 C 5 18, -4 18, -8 14 Z"
                fill="{cup_fill}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M 12 -10 C 21 -10, 21 6, 10 8" fill="none" stroke="{ink}" stroke-width="2.4"/>
        </g>
        """
    elif prop == "goblet":
        prop_svg = f"""
        <g transform="translate(12, -8) rotate(-8)">
          <path d="M -14 -24 L 14 -24 C 12 -4, 6 4, 0 6 C -6 4, -12 -4, -14 -24 Z"
                fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.5"/>
          <path d="M -11 -18 L 11 -18 C 9 -6, 5 0, 0 2 C -5 0, -9 -6, -11 -18 Z"
                fill="{PALETTE['terracotta_deep']}"/>
          <line x1="0" y1="6" x2="0" y2="20" stroke="{ink}" stroke-width="3.2"/>
          <ellipse cx="0" cy="21" rx="11" ry="3.5" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.2"/>
        </g>
        """
    elif prop == "pickaxe":
        prop_svg = f"""
        <g transform="translate(10, 6) rotate(32)">
          <rect x="-4" y="-62" width="8" height="106" rx="3" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="2.4"/>
          <path d="M -48 -52 Q 0 -72, 52 -46 L 46 -38 Q 0 -56, -42 -42 Z"
                fill="{PALETTE['charcoal_slate']}" stroke="{ink}" stroke-width="2.6" stroke-linejoin="round"/>
        </g>
        """
    elif prop == "trowel":
        prop_svg = f"""
        <g transform="translate(12, 6) rotate(22)">
          <rect x="-4" y="-12" width="8" height="22" rx="3" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.2"/>
          <path d="M 0 10 L 8 18 L 28 18 L 4 56 L -14 18 Z"
                fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>
        </g>
        """
    elif prop == "tablet":
        prop_svg = f"""
        <g transform="translate(16, -6) rotate(-12)">
          <rect x="-22" y="-32" width="52" height="66" rx="5" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.8"/>
          <line x1="-12" y1="-16" x2="20" y2="-16" stroke="{ink}" stroke-width="1.8" stroke-dasharray="4 5" opacity="0.45"/>
          <text x="-8" y="8" font-family="monospace" font-size="22" font-weight="bold" fill="{PALETTE['terracotta_deep']}">?</text>
        </g>
        """
    return hand_svg + prop_svg


def _svg_head(pose: CharacterPose, c: Dict[str, str], style_mode: str) -> str:
    """Render oversized expressive adult-editorial head (~145px tall) with continuous micro-expressions."""
    outfit = pose.outfit
    expression = pose.expression
    ink = c["stroke"]
    sw = c["stroke_w"]
    skin = c["skin"]
    skin_sh = c["skin_shadow"]

    # Base expression defaults (restrained deadpan historical comedy)
    pupil_dx = 4.0
    lid_drop = 0.0
    brow_tilt = 0.0
    brow_y = -68.0
    mouth_svg = f'<path d="M 22 -24 Q 32 -25, 41 -23" fill="none" stroke="{ink}" stroke-width="2.6" stroke-linecap="round"/>'
    crease_svg = ""

    if expression == "weary_side_eye":
        pupil_dx = -3.5
        lid_drop = 3.5
        brow_tilt = -5.0
        mouth_svg = f'<path d="M 20 -23 Q 31 -25, 40 -21" fill="none" stroke="{ink}" stroke-width="2.6" stroke-linecap="round"/>'
    elif expression == "stoic_exertion":
        pupil_dx = 5.5
        lid_drop = 2.5
        brow_tilt = 11.0
        brow_y = -64.0
        mouth_svg = f'<path d="M 19 -22 L 41 -25 M 24 -19 L 36 -20" fill="none" stroke="{ink}" stroke-width="2.6" stroke-linecap="round"/>'
        crease_svg = f'<path d="M 38 -74 L 41 -65 M 43 -73 L 45 -65" stroke="{ink}" stroke-width="1.9" stroke-linecap="round"/>'
    elif expression == "mild_disbelief":
        pupil_dx = 3.5
        lid_drop = -1.5
        brow_tilt = -9.0
        brow_y = -72.0
        mouth_svg = f'<ellipse cx="32" cy="-22" rx="5.5" ry="3.2" fill="{ink}"/>'

    # Apply continuous V6.1 micro-expression overrides
    if pose.pupil_dx is not None:
        pupil_dx = pose.pupil_dx
    pupil_dy = pose.pupil_dy
    if pose.lid_drop is not None:
        lid_drop = pose.lid_drop
    if pose.brow_tilt is not None:
        brow_tilt = pose.brow_tilt
    brow_y -= pose.brow_raise

    # Neck column
    neck_svg = f"""
    <path d="M -16 -14 L -14 14 L 16 14 L 14 -18 Z"
          fill="{skin_sh}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
    """

    # Sculptural head silhouette with prominent Anatolian nose bridge jutting right (+X)
    skull_svg = f"""
    <path d="M -38 -96
             C -46 -64, -44 -26, -24 -10
             C -4 2, 26 2, 38 -10
             C 45 -18, 45 -34, 44 -46
             L 64 -50
             C 68 -52, 67 -58, 60 -63
             L 45 -78
             C 44 -104, 20 -122, -10 -120
             C -28 -118, -35 -108, -38 -96 Z"
          fill="{skin}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
    <!-- Subtle cheekbone & under-nose shadow -->
    <path d="M 43 -48 L 56 -49" stroke="{ink}" stroke-width="2.0" stroke-linecap="round"/>
    <ellipse cx="8" cy="-46" rx="11" ry="6" fill="{skin_sh}" opacity="0.55"/>
    <!-- Sculpted ear -->
    <path d="M -24 -64 C -35 -66, -37 -44, -23 -43" fill="{skin}" stroke="{ink}" stroke-width="2.4"/>
    <path d="M -27 -57 C -30 -55, -30 -49, -26 -48" fill="none" stroke="{ink}" stroke-width="1.6"/>
    """

    # Beard / Hair / Hat per character archetype
    if outfit == "keeper_terracotta":
        # Full sculpted Byzantine-Anatolian dark beard + pleated wool pileus cap
        hair_hat_svg = f"""
        <!-- Trimmed Anatolian beard & mustache -->
        <path d="M -18 -46 C -16 -18, 0 8, 28 8 C 44 8, 48 -8, 46 -26
                 L 36 -26 C 32 -22, 22 -22, 18 -28 L 44 -32 L 44 -39
                 C 30 -42, 18 -38, 12 -32 C 2 -32, -8 -40, -14 -52 Z"
              fill="{c['hair']}" stroke="{ink}" stroke-width="2.2" stroke-linejoin="round"/>
        <path d="M -4 -14 L 4 2 M 10 -12 L 16 4 M 24 -12 L 28 4" stroke="{PALETTE['parchment_warm']}" stroke-width="1.2" opacity="0.38"/>
        <!-- Rolled-brim wool pileus cap -->
        <path d="M -43 -88 C -44 -122, -8 -142, 24 -132 C 42 -126, 48 -106, 46 -88 Z"
              fill="{c['hat']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        <path d="M -47 -86 C -20 -98, 22 -98, 50 -85 C 52 -78, 46 -73, 38 -75 C 14 -83, -18 -83, -43 -75 C -49 -74, -50 -81, -47 -86 Z"
              fill="{c['trim']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        """
        mouth_svg = f'<path d="M 22 -28 Q 33 -30, 43 -27" fill="none" stroke="{PALETTE["parchment_light"]}" stroke-width="2.4" stroke-linecap="round"/>'
    elif outfit == "courier_ochre_slate":
        # Clean-shaven lanky courier with peaked Anatolian traveler's hood (cucullus)
        hair_hat_svg = f"""
        <path d="M -38 -88 L -56 -128 C -26 -136, 22 -134, 46 -98 L 44 -82
                 C 22 -94, -12 -92, -26 -72 L -28 -26 L -44 -36 Z"
              fill="{c['hat']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        <path d="M -48 -116 L -14 -96" stroke="{ink}" stroke-width="1.9" opacity="0.65"/>
        <path d="M -22 -74 L -16 -52 L -24 -54 Z" fill="{c['hair']}"/>
        """
    elif outfit == "mason_tunic":
        # Curly dark Anatolian hair bound with linen dust-fillet headband + short stubble beard
        hair_hat_svg = f"""
        <path d="M -42 -84 C -46 -118, -14 -132, 24 -124 C 42 -118, 46 -98, 44 -84
                 C 18 -92, -16 -92, -38 -80 Z"
              fill="{c['hair']}" stroke="{ink}" stroke-width="{sw}"/>
        <path d="M -44 -86 C -14 -96, 22 -96, 47 -84 L 45 -74 C 18 -84, -14 -84, -42 -75 Z"
              fill="{c['hat']}" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -38 -80 L -56 -64 L -50 -56 L -34 -72 Z" fill="{c['hat']}" stroke="{ink}" stroke-width="2.0"/>
        """
    elif outfit == "villager_1963":
        # 1960s Turkish villager: tweed flat cap (kasket) with forward peak + expressive thick moustache!
        hair_hat_svg = f"""
        <!-- 1960s Anatolian flat cap (kasket) -->
        <path d="M -44 -88 C -46 -118, -6 -130, 38 -114 C 52 -108, 52 -92, 44 -84 Z"
              fill="{c['hat']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        <path d="M 16 -86 L 70 -80 C 72 -74, 62 -72, 38 -76 Z"
              fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="2.2"/>
        <!-- Iconic thick Anatolian handlebar moustache -->
        <path d="M 14 -34 C 24 -44, 44 -44, 54 -30 C 44 -28, 34 -32, 28 -33 C 20 -31, 14 -28, 10 -32 Z"
              fill="{c['hair']}" stroke="{ink}" stroke-width="1.8"/>
        """
    elif outfit == "tourist_modern":
        # Modern visitor: tousled dark hair + sun-visor baseball/field cap
        hair_hat_svg = f"""
        <path d="M -42 -88 C -44 -120, -8 -132, 32 -120 C 44 -114, 46 -96, 44 -84 Z"
              fill="{c['hat']}" stroke="{ink}" stroke-width="{sw}"/>
        <path d="M 22 -86 L 72 -82 C 72 -76, 56 -75, 36 -79 Z"
              fill="{c['trim']}" stroke="{ink}" stroke-width="2.4"/>
        <path d="M -36 -82 L -28 -52 L -38 -56 Z" fill="{c['hair']}"/>
        """
    else:
        # Provisioner Eirene: draped patterned maphorion headscarf with geometric trim
        hair_hat_svg = f"""
        <path d="M -42 -92 C -46 -128, 12 -138, 44 -102 L 42 -84
                 C 18 -96, -10 -94, -22 -72 L -26 -4 L -48 -16 C -48 -48, -44 -72, -42 -92 Z"
              fill="{c['cloak']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
        <path d="M -22 -88 C 2 -98, 26 -96, 43 -85" fill="none" stroke="{c['trim']}" stroke-width="4.5"/>
        <path d="M -18 -84 C -4 -76, 12 -78, 22 -88" fill="{c['hair']}"/>
        """

    # Expressive eye socket, sclera, pupil, heavy comedy eyelid & single-stroke brow
    eye_svg = f"""
    <g transform="translate(22, -62)">
      <ellipse cx="0" cy="0" rx="10.5" ry="8.5" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="2.2"/>
      <circle cx="{pupil_dx:.1f}" cy="{pupil_dy:.1f}" r="4.2" fill="{ink}"/>
      <circle cx="{pupil_dx - 1.2:.1f}" cy="{pupil_dy - 1.7:.1f}" r="1.2" fill="{PALETTE['parchment_ivory']}"/>
      <!-- Restrained heavy upper eyelid -->
      <path d="M -11 {-3.5 + lid_drop:.1f} Q 0 {-5.5 + lid_drop:.1f}, 11 {-2.5 + lid_drop:.1f}
               L 11 -10 L -11 -10 Z"
            fill="{skin_sh}" stroke="{ink}" stroke-width="2.0" stroke-linejoin="round"/>
    </g>
    <g transform="translate(22, {brow_y:.1f}) rotate({brow_tilt:.1f})">
      <path d="M -13 0 Q 1 -5, 15 -1" fill="none" stroke="{ink}" stroke-width="4.2" stroke-linecap="round"/>
    </g>
    {crease_svg}
    """

    return neck_svg + skull_svg + hair_hat_svg + eye_svg + mouth_svg


def build_character_svg(
    pose: CharacterPose,
    style_mode: str = "cutout",
    canvas_size: Tuple[int, int] = (520, 680),
) -> str:
    """Build complete hierarchical SVG for a posed Paper Archive character."""
    w, h = canvas_size
    c = _outfit_colors(pose.outfit, style_mode)
    ink = c["stroke"]
    sw = c["stroke_w"]

    internal_shadow = ""
    limb_filter = ""
    if style_mode == "cutout":
        internal_shadow = """
        <filter id="limb_drop" x="-20%" y="-20%" width="150%" height="150%">
          <feDropShadow dx="3.5" dy="4.5" stdDeviation="2.4" flood-color="#14171A" flood-opacity="0.34"/>
        </filter>
        """
        limb_filter = 'filter="url(#limb_drop)"'

    flip_transform = ""
    if pose.facing < 0:
        flip_transform = f"translate({w}, 0) scale(-1, 1)"

    # Pelvis anchor in 520x680 space: ground is at y = 620, standing hip center is (245, 392 + pelvis_y)
    px = 245.0
    py = 392.0 + pose.pelvis_y

    def render_leg(hip_ang: float, knee_ang: float, is_front: bool) -> str:
        tone = c["leg"] if is_front else c["skin_shadow"]
        boot_col = c["boot"]
        return f"""
        <g transform="translate({0 if is_front else 10}, 6) rotate({hip_ang:.2f})" {limb_filter if is_front else ""}>
          <!-- Sculpted upper thigh / breeches -->
          <path d="M -20 -8 L 22 -8 L 17 98 L -15 98 Z"
                fill="{tone}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <!-- Cross-gartered Anatolian leg wrap lines -->
          <path d="M -16 32 L 18 46 M -15 58 L 17 72 M -16 74 L 18 56" stroke="{ink}" stroke-width="1.6" opacity="0.55"/>
          <circle cx="0" cy="4" r="3.2" fill="{c['trim']}" opacity="{c['brad_op']}"/>
          <!-- Knee -> Shin -> Boot -->
          <g transform="translate(1, 94) rotate({knee_ang:.2f})">
            <path d="M -15 -6 L 16 -6 L 13 88 L -12 88 Z"
                  fill="{tone}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
            <path d="M -13 24 L 14 38 M -12 52 L 13 64" stroke="{ink}" stroke-width="1.6" opacity="0.55"/>
            <circle cx="0" cy="0" r="2.8" fill="{c['trim']}" opacity="{c['brad_op']}"/>
            <!-- Grounded curved-toe Anatolian leather boot -->
            <path d="M -16 82 L 16 82 L 24 102 C 38 104, 48 110, 46 120
                     C 44 126, 24 126, -16 126 C -21 126, -21 108, -16 82 Z"
                  fill="{boot_col}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
            <line x1="-18" y1="120" x2="44" y2="120" stroke="{c['trim']}" stroke-width="2.2"/>
          </g>
        </g>
        """

    sh_y = -132.0 - pose.shoulder_shrug
    def render_arm(sh_ang: float, el_ang: float, wr_ang: float, hand_pose: str, prop: str, is_front: bool) -> str:
        sleeve = c["cloak"] if (is_front and pose.outfit == "keeper_terracotta") else c["tunic"]
        cuff = c["trim"]
        return f"""
        <g transform="translate({-8 if is_front else 14}, {sh_y:.1f}) rotate({sh_ang:.2f})" {limb_filter if is_front else ""}>
          <!-- Tapered historical sleeve upper arm -->
          <path d="M -18 -10 C -22 24, -19 64, -14 86 L 16 86 C 20 62, 20 22, 16 -10 Z"
                fill="{sleeve}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
          <circle cx="0" cy="0" r="3.4" fill="{c['trim']}" opacity="{c['brad_op']}"/>
          <!-- Elbow -> Forearm -> Wrist -->
          <g transform="translate(1, 80) rotate({el_ang:.2f})">
            <path d="M -14 -6 L 15 -6 L 11 74 L -10 74 Z"
                  fill="{c['tunic']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
            <rect x="-11" y="62" width="23" height="11" rx="2" fill="{cuff}" stroke="{ink}" stroke-width="2.0"/>
            <circle cx="0" cy="0" r="2.8" fill="{c['trim']}" opacity="{c['brad_op']}"/>
            <g transform="translate(1, 76) rotate({wr_ang:.2f})">
              {_svg_hand_and_prop(hand_pose, prop, c, style_mode)}
            </g>
          </g>
        </g>
        """

    flare = pose.cloak_flare
    torso_svg = f"""
    <!-- Sweeping back cloak layer -->
    <path d="M -34 -148 C {-68 - flare:.1f} -64, {-84 - flare * 1.4:.1f} 32, {-66 - flare:.1f} 96
             L 32 82 L 24 -142 Z"
          fill="{c['cloak_back']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>

    <!-- Main pleated historical tunic body -->
    <path d="M -36 -148 L 36 -148 C 46 -72, 54 16, 58 76
             C 22 86, -24 86, -54 74 C -48 12, -42 -74, -36 -148 Z"
          fill="{c['tunic']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>
    <path d="M -36 -148 L 36 -148 C 46 -72, 54 16, 58 76
             C 22 86, -24 86, -54 74 C -48 12, -42 -74, -36 -148 Z"
          fill="{c['tunic_pat']}"/>
    <!-- Tunic hem geometric border & vertical pleat lines -->
    <path d="M -52 62 Q 2 74, 56 64" fill="none" stroke="{c['trim']}" stroke-width="5.5"/>
    <path d="M -14 -40 L -22 72 M 8 -40 L 14 74 M 26 -30 L 36 70" stroke="{ink}" stroke-width="1.8" opacity="0.55"/>
    <!-- Rope belt & cellar key ring -->
    <path d="M -42 -36 Q 2 -28, 43 -36" fill="none" stroke="{c['trim']}" stroke-width="6.5" stroke-linecap="round"/>
    <circle cx="22" cy="-22" r="8" fill="none" stroke="{ink}" stroke-width="2.2"/>
    <path d="M 22 -14 L 24 8 L 30 8 M 24 2 L 29 2" fill="none" stroke="{ink}" stroke-width="2.2"/>

    <!-- Draped asymmetrical Byzantine chlamys / shoulder cloak -->
    <path d="M -38 {-150 - pose.shoulder_shrug * 0.6:.1f} C -8 -142, 26 -144, 42 {-148 - pose.shoulder_shrug * 0.5:.1f}
             C 48 -102, 42 -58, 22 -38
             C -8 -24, -44 -38, {-62 - flare * 0.8:.1f} 44
             C {-72 - flare:.1f} -18, -56 -104, -38 {-150 - pose.shoulder_shrug * 0.6:.1f} Z"
          fill="{c['cloak']}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round" {limb_filter}/>
    <path d="M -38 {-150 - pose.shoulder_shrug * 0.6:.1f} C -8 -142, 26 -144, 42 {-148 - pose.shoulder_shrug * 0.5:.1f}
             C 48 -102, 42 -58, 22 -38
             C -8 -24, -44 -38, {-62 - flare * 0.8:.1f} 44
             C {-72 - flare:.1f} -18, -56 -104, -38 {-150 - pose.shoulder_shrug * 0.6:.1f} Z"
          fill="{c['cloak_pat']}" opacity="0.65"/>
    <!-- Engraved circular fibula cloak clasp -->
    <circle cx="18" cy="{-136 - pose.shoulder_shrug * 0.5:.1f}" r="10.5" fill="{c['trim']}" stroke="{ink}" stroke-width="2.5"/>
    <circle cx="18" cy="{-136 - pose.shoulder_shrug * 0.5:.1f}" r="4.0" fill="{ink}"/>
    """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
      {svg_shared_defs(style_mode)}
      <defs>{internal_shadow}</defs>
      <g transform="{flip_transform}">
        <g transform="translate({px:.2f}, {py:.2f})">
          <!-- Back leg & back arm -->
          {render_leg(pose.hip_back, pose.knee_back, is_front=False)}
          <g transform="rotate({pose.torso_lean:.2f})">
            {render_arm(pose.sh_back, pose.el_back, pose.wr_back, pose.hand_back, "none", is_front=False)}
          </g>
          <!-- Front leg -->
          {render_leg(pose.hip_front, pose.knee_front, is_front=True)}
          <!-- Torso, cloak, head & front arm -->
          <g transform="rotate({pose.torso_lean:.2f})">
            {torso_svg}
            <g transform="translate(2, {-154 - pose.shoulder_shrug * 0.4:.1f}) rotate({pose.head_tilt:.2f})" {limb_filter}>
              {_svg_head(pose, c, style_mode)}
            </g>
            {render_arm(pose.sh_front, pose.el_front, pose.wr_front, pose.hand_front, pose.prop_front, is_front=True)}
          </g>
        </g>
      </g>
    </svg>"""
    return svg


@lru_cache(maxsize=384)
def _render_quantized_character(
    q_pose: CharacterPose,
    style_mode: str,
    scale_h: int,
) -> Image.Image:
    base_w, base_h = 520, 680
    out_h = scale_h
    out_w = max(32, int(round(base_w * (out_h / base_h))))
    svg = build_character_svg(q_pose, style_mode=style_mode, canvas_size=(base_w, base_h))
    rgba = svg_to_rgba(svg, width=out_w, height=out_h)

    if style_mode == "cutout":
        rgba = apply_paper_stock_grain(rgba, strength=13.5, seed=202, laid_lines=True)
        rgba = add_cutout_bevel_and_shadow(
            rgba,
            bevel_px=2,
            shadow_offset=(7, 9),
            shadow_blur=5.5,
            shadow_opacity=0.45,
        )
    elif style_mode == "engraving":
        rgba = apply_paper_stock_grain(rgba, strength=9.0, seed=303, laid_lines=True)
    else:  # diorama
        rgba = apply_paper_stock_grain(rgba, strength=10.5, seed=404, laid_lines=False)
        rgba = apply_screenprint_misregistration(rgba, offset_px=(3, -2), tint_hex=PALETTE["ochre_warm"], opacity=0.32)
        rgba = add_cutout_bevel_and_shadow(
            rgba,
            bevel_px=1,
            shadow_offset=(10, 12),
            shadow_blur=7.5,
            shadow_opacity=0.52,
        )
    return rgba


def render_character_sprite(pose: CharacterPose, style_mode: str = "cutout", height_px: int = 480) -> Image.Image:
    """Quantize continuous angles and micro-acting channels for deterministic 24fps smoothness + hold caching."""
    qp = CharacterPose(
        outfit=pose.outfit,
        expression=pose.expression,
        hand_front=pose.hand_front,
        hand_back=pose.hand_back,
        prop_front=pose.prop_front,
        facing=pose.facing,
        pelvis_y=round(pose.pelvis_y),
        torso_lean=round(pose.torso_lean * 2.0) / 2.0,
        head_tilt=round(pose.head_tilt * 2.0) / 2.0,
        sh_front=round(pose.sh_front * 2.0) / 2.0,
        el_front=round(pose.el_front * 2.0) / 2.0,
        wr_front=round(pose.wr_front * 2.0) / 2.0,
        sh_back=round(pose.sh_back * 2.0) / 2.0,
        el_back=round(pose.el_back * 2.0) / 2.0,
        wr_back=round(pose.wr_back * 2.0) / 2.0,
        hip_front=round(pose.hip_front * 2.0) / 2.0,
        knee_front=round(pose.knee_front * 2.0) / 2.0,
        hip_back=round(pose.hip_back * 2.0) / 2.0,
        knee_back=round(pose.knee_back * 2.0) / 2.0,
        cloak_flare=round(pose.cloak_flare),
        pupil_dx=None if pose.pupil_dx is None else round(pose.pupil_dx * 2.0) / 2.0,
        pupil_dy=round(pose.pupil_dy * 2.0) / 2.0,
        lid_drop=None if pose.lid_drop is None else round(pose.lid_drop * 2.0) / 2.0,
        brow_tilt=None if pose.brow_tilt is None else round(pose.brow_tilt),
        brow_raise=round(pose.brow_raise * 2.0) / 2.0,
        shoulder_shrug=round(pose.shoulder_shrug * 2.0) / 2.0,
    )
    return _render_quantized_character(qp, style_mode, height_px)


def generate_character_design_sheets(out_dir) -> Dict[str, str]:
    """Generate two 1920x1080 Character Design Sheets (Cast/Style Lineup + Modular Expression/Hand/Rig Kit)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    f_h1 = load_archive_font("sans_bold", 30)
    f_h2 = load_archive_font("sans_semibold", 20)
    f_mono = load_archive_font("mono_medium", 15)
    f_small = load_archive_font("sans_regular", 15)

    # --- SHEET 1: Cast Lineup, 1:3.55 Proportion Grid & Silhouette Readability Test ---
    sheet1 = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(PALETTE["parchment_light"]), 255))
    sheet1 = apply_paper_stock_grain(sheet1, strength=12.0, seed=701, laid_lines=True)
    d1 = ImageDraw.Draw(sheet1)

    ink_rgb = hex_to_rgb(PALETTE["charcoal_ink"])
    teal_rgb = hex_to_rgb(PALETTE["teal_deep"])
    terra_rgb = hex_to_rgb(PALETTE["terracotta_base"])

    # Double museum frame border
    d1.rectangle([26, 26, 1894, 1054], outline=ink_rgb, width=3)
    d1.rectangle([34, 34, 1886, 1046], outline=hex_to_rgb(PALETTE["parchment_dark"]), width=1)

    d1.text((58, 50), "V6 — THE PAPER ARCHIVE · CHARACTER DESIGN SHEET I: CAST, PROPORTIONS & SILHOUETTE", fill=ink_rgb, font=f_h1)
    d1.text(
        (58, 90),
        "PROPORTION SYSTEM: 1 : 3.55 HEAD-TO-BODY RATIO  ·  EXAGGERATED ADULT-EDITORIAL PROFILES  ·  ZERO STICK FIGURES / ZERO 3D MANNEQUINS",
        fill=teal_rgb,
        font=f_mono,
    )
    d1.line([(58, 120), (1862, 120)], fill=ink_rgb, width=2)

    # Horizontal 3.55-head proportion guide ticks across cast area
    guide_top, guide_bot = 215, 795
    head_unit = int((guide_bot - guide_top) / 3.55)
    for h_i in range(4):
        yy = guide_top + h_i * head_unit
        d1.line([(65, yy), (1440, yy)], fill=(*hex_to_rgb(PALETTE["parchment_dark"]), 120), width=1)
        d1.text((68, yy + 4), f"HEAD {h_i + 1}" if h_i < 3 else "3.55 BASE", fill=hex_to_rgb(PALETTE["charcoal_stone"]), font=f_mono)
    d1.line([(65, guide_bot), (1855, guide_bot)], fill=ink_rgb, width=2)

    entries = [
        ("A · PAPER CUTOUT", "Nikephoros (Keeper)", POSE_LIBRARY["idle_lantern"], "cutout", 70),
        ("B · ENGRAVING", "Nikephoros (Etching)", POSE_LIBRARY["heave_roll_drive"], "engraving", 405),
        ("C · HYBRID DIORAMA", "Cappadocian Courier", POSE_LIBRARY["courier_parcel_wait"], "diorama", 755),
        ("A · PAPER CUTOUT", "Eirene (Vintner)", POSE_LIBRARY["provisioner_amphora"], "cutout", 1095),
    ]
    for badge, label, pose, mode, x0 in entries:
        spr = render_character_sprite(pose, style_mode=mode, height_px=610)
        sheet1.alpha_composite(spr, (x0, 212))
        d1.rectangle([x0 + 25, 142, x0 + 315, 174], fill=hex_to_rgb(PALETTE["charcoal_ink"]))
        d1.text((x0 + 36, 149), badge, fill=hex_to_rgb(PALETTE["ochre_glow"]), font=f_mono)
        d1.text((x0 + 25, 812), label, fill=ink_rgb, font=f_h2)

    # Right panel: Solid Black Silhouette Test (instant silhouette readability verification!)
    d1.rectangle([1475, 142, 1855, 860], fill=hex_to_rgb(PALETTE["parchment_base"]), outline=ink_rgb, width=2)
    d1.text((1498, 158), "SILHOUETTE READABILITY TEST", fill=terra_rgb, font=f_mono)
    d1.text((1498, 182), "Action & props readable in pure ink:", fill=ink_rgb, font=f_small)
    for idx, (p_key, py_off, lbl) in enumerate([
        ("heave_roll_drive", 215, "1. Rolling 500-kg Stone Disc"),
        ("courier_parcel_wait", 525, "2. Courier Holding Parcel"),
    ]):
        raw_spr = render_character_sprite(POSE_LIBRARY[p_key], style_mode="engraving", height_px=300)
        alpha = raw_spr.getchannel("A")
        sil = Image.new("RGBA", raw_spr.size, (*ink_rgb, 0))
        sil.putalpha(alpha)
        sheet1.alpha_composite(sil, (1545, py_off))
        d1.text((1500, py_off + 276), lbl, fill=ink_rgb, font=f_mono)

    # Bottom Palette Swatch Strip
    swatches = [
        ("PARCHMENT", PALETTE["parchment_base"]),
        ("CHARCOAL INK", PALETTE["charcoal_ink"]),
        ("DEEP TEAL", PALETTE["teal_deep"]),
        ("TERRACOTTA", PALETTE["terracotta_base"]),
        ("MUTED OCHRE", PALETTE["ochre_base"]),
    ]
    d1.text((58, 905), "APPROVED V6 PALETTE:", fill=ink_rgb, font=f_mono)
    for idx, (sname, shex) in enumerate(swatches):
        sx = 290 + idx * 310
        d1.rectangle([sx, 892, sx + 56, 944], fill=hex_to_rgb(shex), outline=ink_rgb, width=2)
        d1.text((sx + 68, 896), sname, fill=ink_rgb, font=f_mono)
        d1.text((sx + 68, 918), shex, fill=hex_to_rgb(PALETTE["charcoal_stone"]), font=f_mono)

    d1.text(
        (58, 982),
        "Episodes 001+ Reusable Rig · Deterministic SVG/Cairo Hierarchical Joints · Zero Stick Figures · Zero Paid Generation APIs",
        fill=hex_to_rgb(PALETTE["charcoal_stone"]),
        font=f_small,
    )

    p1 = out_dir / "v6_character_sheet_lineup.png"
    sheet1.convert("RGB").save(p1, "PNG", optimize=True)

    # --- SHEET 2: Modular Expressions, Hand Poses & Articulated Key-Pose Kit ---
    sheet2 = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(PALETTE["parchment_ivory"]), 255))
    sheet2 = apply_paper_stock_grain(sheet2, strength=11.0, seed=702, laid_lines=True)
    d2 = ImageDraw.Draw(sheet2)
    d2.rectangle([26, 26, 1894, 1054], outline=ink_rgb, width=3)
    d2.text((58, 50), "V6 — THE PAPER ARCHIVE · CHARACTER DESIGN SHEET II: MODULAR RIG, EXPRESSIONS & HAND KIT", fill=ink_rgb, font=f_h1)
    d2.text(
        (58, 90),
        "INTERCHANGEABLE FACIAL STATES (4)  ·  MODULAR HAND & PROP POSES (5)  ·  CONVINCING KEY POSES OVER RUBBERY INTERPOLATION",
        fill=terra_rgb,
        font=f_mono,
    )
    d2.line([(58, 120), (1862, 120)], fill=ink_rgb, width=2)

    # Top Row: 4 Restrained Adult-Comedy Facial Expressions (Cropped Head Portraits)
    d2.text((58, 138), "A. RESTRAINED FACIAL EXPRESSIONS (INTERCHANGEABLE HEAD MODULES)", fill=teal_rgb, font=f_h2)
    exprs = [
        ("deadpan_neutral", "1. Deadpan Neutral", "keeper_terracotta"),
        ("weary_side_eye", "2. Weary Audience Side-Eye", "keeper_terracotta"),
        ("stoic_exertion", "3. Stoic Stone-Rolling Strain", "keeper_terracotta"),
        ("mild_disbelief", "4. Unimpressed Disbelief", "courier_ochre_slate"),
    ]
    for idx, (ekey, elabel, eoutfit) in enumerate(exprs):
        bx = 58 + idx * 458
        by = 176
        d2.rectangle([bx, by, bx + 430, by + 320], fill=hex_to_rgb(PALETTE["parchment_light"]), outline=ink_rgb, width=2)
        epose = CharacterPose(outfit=eoutfit, expression=ekey, facing=1)
        full = render_character_sprite(epose, style_mode="cutout", height_px=680)
        head_crop = full.crop((110, 45, 420, 295))
        sheet2.alpha_composite(head_crop, (bx + 60, by + 18))
        d2.rectangle([bx, by + 278, bx + 430, by + 320], fill=hex_to_rgb(PALETTE["charcoal_ink"]))
        d2.text((bx + 16, by + 290), elabel, fill=hex_to_rgb(PALETTE["parchment_ivory"]), font=f_mono)

    # Bottom Left: 5 Modular Hand & Historical Prop States
    d2.text((58, 524), "B. INTERCHANGEABLE HAND & PROP MODULES", fill=teal_rgb, font=f_h2)
    hands = [
        ("brace_push", "none", "Brace / Stone Push"),
        ("lantern_grip", "lantern", "Bronze Oil Lamp"),
        ("parcel_hold", "parcel", "Twine & Wax Parcel"),
        ("caliper_point", "calipers", "Surveyor Calipers"),
        ("relaxed_hang", "cup", "Terracotta Cup"),
    ]
    for idx, (hp, pr, hlbl) in enumerate(hands):
        hx = 58 + idx * 224
        hy = 562
        d2.rectangle([hx, hy, hx + 208, hy + 245], fill=hex_to_rgb(PALETTE["parchment_base"]), outline=ink_rgb, width=2)
        c = _outfit_colors("keeper_terracotta", "cutout")
        h_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="208" height="200" viewBox="-80 -70 160 160">
          {svg_shared_defs("cutout")}
          <g transform="scale(1.35)">{_svg_hand_and_prop(hp, pr, c, "cutout")}</g>
        </svg>"""
        h_img = svg_to_rgba(h_svg, 208, 200)
        sheet2.alpha_composite(h_img, (hx, hy + 4))
        d2.text((hx + 10, hy + 216), hlbl, fill=ink_rgb, font=f_mono)

    # Bottom Right: Keyframe Action Breakdown (Brace -> Heave -> Set Down)
    d2.text((1195, 524), "C. KEY-POSE ACTION BREAKDOWN", fill=teal_rgb, font=f_h2)
    d2.rectangle([1195, 562, 1862, 1015], fill=hex_to_rgb(PALETTE["parchment_light"]), outline=ink_rgb, width=2)
    for idx, (pkey, klabel) in enumerate([
        ("brace_boulder", "KEY 1: Brace"),
        ("heave_roll_drive", "KEY 2: Full Drive"),
        ("courier_set_down", "KEY 3: Set Parcel"),
    ]):
        kx = 1200 + idx * 215
        kspr = render_character_sprite(POSE_LIBRARY[pkey], style_mode="cutout", height_px=380)
        sheet2.alpha_composite(kspr, (kx - 25, 585))
        d2.text((kx + 18, 976), klabel, fill=ink_rgb, font=f_mono)

    # Bottom Left Rig Hierarchy note box
    d2.rectangle([58, 828, 1166, 1015], fill=hex_to_rgb(PALETTE["charcoal_deep"]), outline=ink_rgb, width=2)
    d2.text((82, 846), "HIERARCHICAL 2D PIVOT TOPOLOGY (REUSABLE JSON/PYTHON RIG)", fill=hex_to_rgb(PALETTE["ochre_glow"]), font=f_mono)
    d2.text(
        (82, 878),
        "pelvis_root (x, y)  -->  torso (lean, cloak_flare)  -->  neck_head (tilt, 4 facial states, modular hats)\n"
        "                    +->  shoulder_front/back        -->  elbow_front/back  -->  wrist (5 hand poses + props)\n"
        "                    +->  hip_front/back             -->  knee_front/back   -->  boot (grounded contact plane)",
        fill=hex_to_rgb(PALETTE["parchment_ivory"]),
        font=f_mono,
    )
    d2.text(
        (82, 968),
        "Unified rig automatically renders Style A (Paper Cutout), Style B (Copperplate Engraving), and Style C (Editorial Diorama).",
        fill=hex_to_rgb(PALETTE["teal_mist"]),
        font=f_small,
    )

    p2 = out_dir / "v6_character_sheet_modular_kit.png"
    sheet2.convert("RGB").save(p2, "PNG", optimize=True)
    return {"lineup_sheet": str(p1), "modular_kit_sheet": str(p2)}


@lru_cache(maxsize=64)
def render_cutout_chicken(facing: int = 1, stride: int = 0, peck: int = 0, height_px: int = 130) -> Image.Image:
    """Render an adult-editorial Paper Archive cutout white Anatolian hen (for Seg 08 folklore qualification)."""
    ink = PALETTE["charcoal_ink"]
    w, h = 220, 200
    flip = "" if facing >= 0 else f"translate({w}, 0) scale(-1, 1)"
    leg_a = stride * 12
    head_r = peck * 10
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
      {svg_shared_defs("cutout")}
      <g transform="{flip}">
        <!-- Legs -->
        <g transform="translate(102, 134) rotate({-leg_a})">
          <line x1="0" y1="0" x2="-4" y2="38" stroke="{PALETTE['ochre_base']}" stroke-width="4.2" stroke-linecap="round"/>
          <line x1="-14" y1="38" x2="10" y2="38" stroke="{PALETTE['ochre_base']}" stroke-width="3.6" stroke-linecap="round"/>
        </g>
        <g transform="translate(118, 134) rotate({leg_a})">
          <line x1="0" y1="0" x2="4" y2="38" stroke="{PALETTE['ochre_umber']}" stroke-width="4.2" stroke-linecap="round"/>
          <line x1="-6" y1="38" x2="16" y2="38" stroke="{PALETTE['ochre_umber']}" stroke-width="3.6" stroke-linecap="round"/>
        </g>
        <!-- Sculpted paper-cutout hen body & tail fan -->
        <path d="M 52 98 L 24 62 L 42 74 L 30 48 L 56 68
                 C 74 58, 118 58, 138 78 C 154 94, 150 132, 114 140
                 C 78 144, 54 128, 52 98 Z"
              fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.2" stroke-linejoin="round"/>
        <!-- Folded wing cutout -->
        <path d="M 76 88 C 98 82, 122 92, 118 116 C 102 124, 78 116, 76 88 Z"
              fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="2.5"/>
        <!-- Neck, comb, beak & deadpan chicken eye -->
        <g transform="translate(134, 78) rotate({head_r})">
          <path d="M -12 8 L -4 -26 C 4 -38, 22 -36, 26 -20 L 22 12 Z"
                fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.0"/>
          <!-- Terracotta comb & wattle -->
          <path d="M -2 -30 C 0 -44, 10 -44, 10 -34 C 14 -44, 24 -40, 20 -28 Z"
                fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.2"/>
          <path d="M 22 -8 C 28 -2, 26 8, 18 6 Z" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="1.8"/>
          <!-- Beak -->
          <polygon points="24,-18 42,-12 24,-6" fill="{PALETTE['ochre_base']}" stroke="{ink}" stroke-width="2.2"/>
          <circle cx="14" cy="-18" r="3.2" fill="{ink}"/>
        </g>
      </g>
    </svg>"""
    out_w = int(round(w * (height_px / float(h))))
    rgba = svg_to_rgba(svg, out_w, height_px)
    rgba = apply_paper_stock_grain(rgba, strength=10.0, seed=808, laid_lines=True)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=1, shadow_offset=(4, 6), shadow_blur=4.0, shadow_opacity=0.42)


@lru_cache(maxsize=32)
def render_cutout_goat(facing: int = -1, brace: int = 0, height_px: int = 210) -> Image.Image:
    """Render an Anatolian livestock goat in layered Paper Archive cutout style (for Seg 03 & Seg 06)."""
    ink = PALETTE["charcoal_ink"]
    w, h = 300, 240
    flip = "" if facing >= 0 else f"translate({w}, 0) scale(-1, 1)"
    lean = -brace * 8
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
      {svg_shared_defs("cutout")}
      <g transform="{flip}">
        <g transform="translate(140, 140) rotate({lean})">
          <!-- Four sturdy legs -->
          <line x1="-54" y1="22" x2="-64" y2="78" stroke="{ink}" stroke-width="6.5" stroke-linecap="round"/>
          <line x1="-36" y1="22" x2="-42" y2="78" stroke="{PALETTE['charcoal_stone']}" stroke-width="6.5" stroke-linecap="round"/>
          <line x1="36" y1="22" x2="48" y2="78" stroke="{ink}" stroke-width="6.5" stroke-linecap="round"/>
          <line x1="52" y1="22" x2="66" y2="78" stroke="{PALETTE['charcoal_stone']}" stroke-width="6.5" stroke-linecap="round"/>
          <!-- Shaggy parchment-warm wool body -->
          <path d="M -72 -24 C -68 -48, 48 -52, 68 -22 C 78 6, 68 34, 42 34 L -52 34 C -76 32, -80 0, -72 -24 Z"
                fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
          <path d="M -72 -18 L -90 -32 L -82 -8 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="2.4"/>
          <!-- Neck, curved horns, beard & horizontal-pupil goat eye -->
          <g transform="translate(58, -22)">
            <path d="M -8 12 L 12 -38 L 48 -26 L 44 -8 L 16 14 Z"
                  fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.0" stroke-linejoin="round"/>
            <path d="M 14 -36 C -6 -66, -34 -64, -42 -44 C -26 -50, -8 -48, 6 -30 Z"
                  fill="{PALETTE['charcoal_stone']}" stroke="{ink}" stroke-width="2.6"/>
            <path d="M 34 -8 L 38 14 L 26 4 Z" fill="{PALETTE['charcoal_stone']}" stroke="{ink}" stroke-width="2.0"/>
            <ellipse cx="26" cy="-24" rx="5.5" ry="4.2" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="1.8"/>
            <rect x="23" y="-25.5" width="6" height="2.6" fill="{ink}"/>
          </g>
        </g>
      </g>
    </svg>"""
    out_w = int(round(w * (height_px / float(h))))
    rgba = svg_to_rgba(svg, out_w, height_px)
    rgba = apply_paper_stock_grain(rgba, strength=11.0, seed=809, laid_lines=True)
    return add_cutout_bevel_and_shadow(rgba, bevel_px=1, shadow_offset=(5, 7), shadow_blur=4.5, shadow_opacity=0.42)

