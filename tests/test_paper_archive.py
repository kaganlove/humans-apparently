from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.paper_archive.characters import POSE_LIBRARY, lerp_pose, render_character_sprite
from src.paper_archive.palette import PALETTE
from src.paper_archive.scenes import FPS, OUT_H, OUT_W, TOTAL_FRAMES, render_v6_frame


def test_paper_archive_palette_and_frame_budget():
    assert TOTAL_FRAMES == 696
    assert FPS == 24
    for key in ("parchment_base", "charcoal_ink", "teal_deep", "terracotta_base", "ochre_base"):
        assert PALETTE[key].startswith("#") and len(PALETTE[key]) == 7


def test_modular_character_rig_and_pose_interpolation():
    p0 = POSE_LIBRARY["idle_lantern"]
    p1 = POSE_LIBRARY["heave_roll_drive"]
    mid = lerp_pose(p0, p1, 0.5)
    assert mid.expression == p1.expression
    assert p0.torso_lean < mid.torso_lean < p1.torso_lean

    spr_a = render_character_sprite(p0, style_mode="cutout", height_px=320)
    spr_b = render_character_sprite(p1, style_mode="engraving", height_px=320)
    spr_c = render_character_sprite(POSE_LIBRARY["courier_parcel_wait"], style_mode="diorama", height_px=320)
    assert spr_a.mode == "RGBA" and spr_a.height == 320
    assert spr_b.mode == "RGBA" and spr_b.height == 320
    assert spr_c.mode == "RGBA" and spr_c.height == 320


def test_three_directions_render_distinct_1080p_frames():
    fa = render_v6_frame(180, style_mode="cutout")
    fb = render_v6_frame(180, style_mode="engraving")
    fc = render_v6_frame(180, style_mode="diorama")
    for im in (fa, fb, fc):
        assert im.size == (OUT_W, OUT_H)
        assert im.mode == "RGB"
    # Verify genuine visual distinction across A, B, and C
    assert fa.tobytes() != fb.tobytes()
    assert fb.tobytes() != fc.tobytes()
    assert fa.tobytes() != fc.tobytes()
