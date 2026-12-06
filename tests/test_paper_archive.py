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


def test_v61_micro_expressions_and_four_shot_scales():
    from src.paper_archive.characters import CharacterPose
    from src.paper_archive.scenes_v61 import V61_TOTAL_FRAMES, render_v61_frame

    assert V61_TOTAL_FRAMES == 585
    p_neutral = CharacterPose(outfit="courier_ochre_slate", pupil_dx=4.0, brow_raise=0.0)
    p_side_eye = CharacterPose(outfit="courier_ochre_slate", pupil_dx=-4.5, brow_raise=4.0, shoulder_shrug=-4.0)
    s0 = render_character_sprite(p_neutral, style_mode="cutout", height_px=260)
    s1 = render_character_sprite(p_side_eye, style_mode="cutout", height_px=260)
    assert s0.tobytes() != s1.tobytes()

    f_est = render_v61_frame(20)
    f_cut = render_v61_frame(350)
    assert f_est.size == (OUT_W, OUT_H)
    assert f_cut.size == (OUT_W, OUT_H)
    assert f_est.tobytes() != f_cut.tobytes()


def test_v7_full_episode_cast_timeline_and_historical_rules():
    import json
    from src.paper_archive.characters import CharacterPose, render_cutout_chicken, render_cutout_goat
    from src.paper_archive.ep001_scenes import load_ep001_timeline, render_ep001_frame

    root = Path(__file__).resolve().parent.parent
    tl = load_ep001_timeline()
    assert len(tl["segments"]) == 10
    assert len(tl["shots"]) == 24
    assert tl["fps"] == 24
    assert tl["optical_flow_interpolation"] is False

    # Contiguous frame coverage from 0 to total_frames
    assert tl["shots"][0]["start_frame"] == 0
    assert tl["shots"][-1]["end_frame"] == tl["total_frames"]
    for i in range(1, len(tl["shots"])):
        assert tl["shots"][i]["start_frame"] == tl["shots"][i - 1]["end_frame"]

    # Candidate E2 narrator & broadcast loudness invariants
    nar = tl["approved_narrator"]
    assert nar["elevenlabs_new_credits_consumed"] == 0
    assert 143.0 <= nar["measured_active_speech_wpm"] <= 152.0
    assert -17.0 <= nar["integrated_lufs"] <= -15.2
    assert nar["true_peak_dbtp"] < -1.0

    # New V7 modular outfits & cutout animals
    for outfit in ("mason_tunic", "villager_1963", "tourist_modern"):
        spr = render_character_sprite(CharacterPose(outfit=outfit, prop_front="lantern"), style_mode="cutout", height_px=240)
        assert spr.mode == "RGBA" and spr.height == 240
    assert render_cutout_chicken(height_px=110).height == 110
    assert render_cutout_goat(height_px=150).height == 150

    # Verify YouTube metadata excludes unreachable S08 and keeps publish_authorized=False
    yt = json.loads((root / "episodes/ep001_derinkuyu/exports/youtube_metadata.json").read_text())
    assert yt["publish_authorized"] is False
    assert "S08" not in yt["description"]
    assert "[S10]" in yt["description"] and "[S11]" in yt["description"]

    # Verify distinct 1080p frames across opening surface, winery, and end card
    f_open = render_ep001_frame(10)
    f_end = render_ep001_frame(tl["total_frames"] - 5)
    assert f_open.size == (OUT_W, OUT_H) and f_end.size == (OUT_W, OUT_H)
    assert f_open.tobytes() != f_end.tobytes()


