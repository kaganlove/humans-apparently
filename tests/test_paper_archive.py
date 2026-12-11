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

    # Verify YouTube metadata stages initial upload as unlisted and description excludes unreachable S08
    yt = json.loads((root / "episodes/ep001_derinkuyu/exports/youtube_metadata.json").read_text())
    desc_pub = (root / "episodes/ep001_derinkuyu/publication/description.txt").read_text()
    assert yt["initial_upload_privacy"] == "unlisted"
    assert "S08" not in desc_pub
    assert "[S10]" in desc_pub and "[S11]" in desc_pub

    # Verify distinct 1080p frames across opening surface, winery, and end card
    f_open = render_ep001_frame(10)
    f_end = render_ep001_frame(tl["total_frames"] - 5)
    assert f_open.size == (OUT_W, OUT_H) and f_end.size == (OUT_W, OUT_H)
    assert f_open.tobytes() != f_end.tobytes()


def test_v71_entertainment_first_script_foley_and_decluttering():
    import json
    from src.audio.foley import mix_foley_cue_sheet, synth_quiet_chicken_cluck, synth_stone_door_roll
    from src.paper_archive.v71_directors_cut import (
        build_v71_foley_cues,
        build_v71_shot_schedule,
        render_v71_dc_frame,
    )

    root = Path(__file__).resolve().parent.parent
    s71 = json.loads((root / "episodes/ep001_derinkuyu/narration_segments_v7_1.json").read_text())
    assert len(s71["segments"]) == 10
    # Verify all 23 historical claims CLM_01..CLM_23 are preserved across the rewritten script
    all_claims = {c for seg in s71["segments"] for c in seg["preserved_claims"]}
    assert len(all_claims) == 23

    shots, tot_sec, tot_frames = build_v71_shot_schedule(60.0)
    assert 60.0 <= tot_sec <= 90.0
    assert tot_frames == int(round(tot_sec * 24))
    # Verify >=75% explanatory word reduction vs V7's 147 words
    tot_words = sum(s["explanatory_word_count"] for s in shots)
    assert tot_words <= 36

    # Verify procedural foley synthesizer
    roll = synth_stone_door_roll(1.2)
    cluck = synth_quiet_chicken_cluck()
    assert roll.shape[1] == 2 and cluck.shape[1] == 2
    bed, log = mix_foley_cue_sheet(8.0, build_v71_foley_cues(shots)[:4])
    assert bed.shape[1] == 2 and len(log) >= 3

    # Verify Director's Cut 1080p frame rendering
    f_dc = render_v71_dc_frame(shots[4]["start_frame"] + 60, shots)
    assert f_dc.size == (OUT_W, OUT_H) and f_dc.mode == "RGB"


def test_v72_intelligent_narration_pacing_and_full_episode():
    import json
    import numpy as np
    from src.audio.pacing import (
        PacingConfig,
        apply_intelligent_pacing_to_segment,
        extract_boundaries_from_alignment,
    )
    from src.paper_archive.ep001_v72_scenes import load_ep001_v72_timeline, render_ep001_v72_frame

    root = Path(__file__).resolve().parent.parent

    # 1. Test intelligent pacing extends rushed (<350ms) sentence pause without altering speech samples or extending adequate pauses
    sr = 48000
    rng = np.random.default_rng(42)
    s1 = (0.18 * np.sin(2 * np.pi * 130.0 * np.arange(int(0.50 * sr)) / sr)).astype(np.float32)
    rushed_gap = (0.0004 * rng.normal(size=int(0.08 * sr))).astype(np.float32)  # 80 ms rushed gap
    s2 = (0.18 * np.sin(2 * np.pi * 145.0 * np.arange(int(0.50 * sr)) / sr)).astype(np.float32)
    good_gap = (0.0004 * rng.normal(size=int(0.62 * sr))).astype(np.float32)    # 620 ms already natural gap
    s3 = (0.18 * np.sin(2 * np.pi * 120.0 * np.arange(int(0.50 * sr)) / sr)).astype(np.float32)
    mono = np.concatenate([s1, rushed_gap, s2, good_gap, s3])

    text = "First sentence here. Second sentence follows. Third concludes."
    sents_txt = ["First sentence here.", "Second sentence follows.", "Third concludes."]
    chars, c_starts, c_ends = [], [], []
    spans_t = [(0.0, 0.50), (0.58, 1.08), (1.70, 2.20)]
    for idx_s, (st_txt, (t0, t1)) in enumerate(zip(sents_txt, spans_t)):
        dt = (t1 - t0) / len(st_txt)
        for ci, ch in enumerate(st_txt):
            chars.append(ch)
            c_starts.append(t0 + ci * dt)
            c_ends.append(t0 + (ci + 1) * dt)
        if idx_s < 2:
            chars.append(" ")
            c_starts.append(t1)
            c_ends.append(spans_t[idx_s + 1][0])

    alignment = {"characters": chars, "character_start_times_seconds": c_starts, "character_end_times_seconds": c_ends}
    sentences, boundaries = extract_boundaries_from_alignment(text, alignment)
    paced_mono, paced_sents, tel = apply_intelligent_pacing_to_segment("test_seg", mono, sentences, boundaries, PacingConfig())
    assert len(tel) == 2
    assert tel[0]["extended"] is True
    assert 350.0 <= tel[0]["final_pause_ms"] <= 550.0
    assert tel[1]["extended"] is False
    assert tel[1]["added_ms"] == 0.0
    assert len(paced_mono) > len(mono)

    # 2. Verify Episode 001 V7.2 timeline, locked E6 settings, zero rushed gaps, and 1080p scene frames
    tl = load_ep001_v72_timeline()
    rep = json.loads((root / "episodes/ep001_derinkuyu/review/narration_pacing_report_v7_2.json").read_text())
    assert tl["approved_narrator"]["reference_id"] == "E6"
    assert tl["approved_narrator"]["settings"]["stability"] == 0.38
    assert tl["approved_narrator"]["settings"]["style"] == 0.24
    assert rep["summary"]["sentence_gap_stats_after_ms"]["rushed_under_300ms_count"] == 0
    assert len(tl["shots"]) == 23
    assert sum(sh["explanatory_words"] for sh in tl["shots"]) <= 40

    f_win = render_ep001_v72_frame(tl["shots"][2]["start_frame"] + 60)
    f_end = render_ep001_v72_frame(tl["total_frames"] - 5)
    assert f_win.size == (OUT_W, OUT_H) and f_end.size == (OUT_W, OUT_H)
    assert f_win.tobytes() != f_end.tobytes()


def test_v73_channel_branding_and_zero_repetition():
    import json
    from src.audio.foley import synth_archive_folder_close, synth_archive_folder_open, synth_archive_stamp
    from src.paper_archive.branding import (
        ArchiveBrandingConfig,
        render_archive_intro_frame,
        render_archive_outro_frame,
    )
    from src.paper_archive.ep001_v73_scenes import load_ep001_v73_timeline, render_ep001_v73_frame

    root = Path(__file__).resolve().parent.parent

    # 1. Configurable reusable channel branding templates & archival SFX
    cfg_ep2 = ArchiveBrandingConfig(
        entry_number=2,
        entry_code="002",
        entry_spoken_word="two",
        episode_title="The Antikythera Mechanism",
        historical_subject="Antikythera",
        artifact_id="generic_specimen",
    )
    f_in0 = render_archive_intro_frame(0.10, cfg_ep2)
    f_in1 = render_archive_intro_frame(0.78, cfg_ep2)
    f_out = render_archive_outro_frame(4.0, 12.5, cfg_ep2)
    assert f_in0.size == (OUT_W, OUT_H) and f_in1.size == (OUT_W, OUT_H) and f_out.size == (OUT_W, OUT_H)
    assert f_in0.tobytes() != f_in1.tobytes()
    assert synth_archive_folder_open().shape[1] == 2
    assert synth_archive_folder_close().shape[1] == 2
    assert synth_archive_stamp().shape[1] == 2

    # 2. Verify Episode 001 V7.3 repetition audit, shared branding manifest, and timeline
    rep_aud = json.loads((root / "episodes/ep001_derinkuyu/review/narration_repetition_audit_v7_3.json").read_text())
    assert rep_aud["unintended_repetition_count"] == 0
    assert rep_aud["cold_open_intro_duplication_free"] is True

    brand_man = json.loads((root / "assets/channel_branding/manifest.json").read_text())
    assert brand_man["cached_permanent_narration"]["future_episode_credit_cost_for_recurring_lines"] == 0
    assert (root / brand_man["cached_permanent_narration"]["recurring_intro_wav"]).exists()
    assert (root / brand_man["cached_permanent_narration"]["recurring_outro_wav"]).exists()

    tl73 = load_ep001_v73_timeline()
    assert 8.0 <= tl73["cold_open_duration_sec"] <= 15.5
    assert 10.0 <= tl73["branded_outro_duration_sec"] <= 15.0
    f73 = render_ep001_v73_frame(tl73["shots"][1]["start_frame"] + 100)
    assert f73.size == (OUT_W, OUT_H)


def test_official_launch_package_and_youtube_destination_guard():
    import json
    import pytest
    from src.publishing.youtube_publisher import (
        DestinationChannelSafetyError,
        validate_destination_channel_payload,
    )

    root = Path(__file__).resolve().parent.parent

    # 1. Verify hard destination safety blocks against Vector Crash, Math Mishaps, and wrong accounts
    for forbidden_title, forbidden_handle in [
        ("Vector Crash", "@vectorcrash"),
        ("Math Mishaps", "@mathmishaps"),
        ("Math Mayhem", "@mathmayhem"),
        ("Some Other Channel", "@otherchannel"),
    ]:
        with pytest.raises(DestinationChannelSafetyError):
            validate_destination_channel_payload({
                "id": "UC_WRONG_12345",
                "snippet": {"title": forbidden_title, "customUrl": forbidden_handle},
                "status": {"isLinked": True},
            })

    # Verify exact official channel ('Humans, Apparently' / '@HumansApparently') passes cleanly
    ok = validate_destination_channel_payload({
        "id": "UC_HUMANS_APPARENTLY_001",
        "snippet": {"title": "Humans, Apparently", "customUrl": "@HumansApparently"},
        "status": {"isLinked": True, "longUploadsStatus": "allowed"},
        "contentDetails": {"relatedPlaylists": {"uploads": "UU_HUMANS_APPARENTLY_001"}},
    })
    assert ok["verified"] is True
    assert ok["channel_title"] == "Humans, Apparently"

    # 2. Verify Episode 001 publication package completeness & disclosures
    pub_dir = root / "episodes/ep001_derinkuyu/publication"
    meta = json.loads((pub_dir / "publication_metadata.json").read_text())
    qa = json.loads((pub_dir / "final_qa_report.json").read_text())
    desc = (pub_dir / "description.txt").read_text()

    assert meta["title"] == "Why Humans Built an Entire City Underground"
    assert meta["category_name"] == "Entertainment" and meta["category_id"] == "24"
    assert meta["playlist_title"] == "The Human Archive"
    assert meta["initial_upload_privacy"] == "unlisted"
    assert meta["self_declared_made_for_kids"] is False
    assert meta["contains_synthetic_media"] is True
    assert qa["prepublication_checks_passed"] == 13
    assert desc.startswith("Most humans prefer sunlight, fresh air, and relatively little rock between themselves and the sky.\n\nThe inhabitants of Derinkuyu made other arrangements.")
    assert desc.strip().endswith("Humanity remains under observation.")
    assert "Davide Tanasi" in desc and "[S10]" in desc
    assert "S08" not in desc


def test_chaos_engine_isolated_queue_and_channel_guard(tmp_path):
    """Verify isolated ChaosEngine-adapted YouTube queue, PKCE parsing, sanitization, and Vector Crash block."""
    import pytest
    from distribution.youtube_uploader import (
        VECTOR_CRASH_CHANNEL_ID,
        ChannelIsolationError,
        extract_code_from_input,
        sanitize_youtube_text,
        verify_isolated_channel_payload,
    )
    from tools.publish_and_sync_queue import verify_queue
    from tools.schedule_ep001_launch import build_ep001_packages_and_schedule

    # 1. Hard channel isolation against Vector Crash (UCrTBf1fGTLcK3pEQtM7Et1A) & Math Mishaps
    with pytest.raises(ChannelIsolationError):
        verify_isolated_channel_payload({
            "id": VECTOR_CRASH_CHANNEL_ID,
            "snippet": {"title": "Vector Crash", "customUrl": "@vectorcrashsims"},
        })
    with pytest.raises(ChannelIsolationError):
        verify_isolated_channel_payload({
            "id": "UC_MATH_MISHAPS_999",
            "snippet": {"title": "Math Mishaps", "customUrl": "@mathmishaps"},
        })

    verified = verify_isolated_channel_payload({
        "id": "UC_HUMANS_APPARENTLY_LIVE",
        "snippet": {"title": "Humans, Apparently", "customUrl": "@HumansApparently"},
        "statistics": {"subscriberCount": "0", "videoCount": "0"},
    })
    assert verified["title"] == "Humans, Apparently"
    assert verified["handle"] == "@HumansApparently"

    # 2. Angle-bracket sanitization & mobile Chrome redirect URL extraction
    assert "<" not in sanitize_youtube_text("Depth <85m> & Room <A>")
    assert ">" not in sanitize_youtube_text("Depth <85m> & Room <A>")
    assert (
        extract_code_from_input("http://localhost:8889/?state=abc123&code=4%2F0AfJohXnTestCode&scope=youtube")
        == "4/0AfJohXnTestCode"
    )
    with pytest.raises(ValueError):
        extract_code_from_input("https://accounts.google.com/signin/oauth/consent?authuser=0")

    # 3. Experimental Central Time (7:00 PM & 9:00 PM Central) slots & 6-Short queue staging
    from analytics.youtube_channel_tracker import ANTI_CHURN_POLICY, evaluate_reporting_checkpoints
    from tools.schedule_ep001_launch import compute_experimental_central_slots_utc

    slots = compute_experimental_central_slots_utc("2026-12-08", count=6)
    assert len(slots) == 6
    assert slots[0]["utc_iso"] == "2026-12-09T01:00:00Z"  # 7:00 PM CST
    assert slots[1]["utc_iso"] == "2026-12-09T03:00:00Z"  # 9:00 PM CST

    temp_db = tmp_path / "test_humans_apparently.db"
    res = build_ep001_packages_and_schedule(approve_shorts=False, db_path=temp_db)
    assert len(res["scheduled_rows"]) == 7
    # Stone-door (EP001_S02) and Chickens (EP001_S03) must be prioritized in Day 1 batch!
    assert res["scheduled_rows"][1]["episode_code"] == "EP001_S02"
    assert res["scheduled_rows"][2]["episode_code"] == "EP001_S03"
    assert res["scheduled_rows"][1]["related_video_studio_flag"] == "ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD"

    v = verify_queue(db_path=temp_db)
    assert v["verified"] is True
    assert v["approved_queued_count"] == 1
    assert v["staged_awaiting_approval_count"] == 6

    cps = evaluate_reporting_checkpoints(db_path=temp_db)
    assert len(cps) == 7
    assert "NEVER_DELETE_OR_REUPLOAD" in ANTI_CHURN_POLICY or "Never delete" in ANTI_CHURN_POLICY

    # When owner explicitly approves Shorts, all 7 rows (EP001 + 6 Shorts) become APPROVED_QUEUED_FOR_UPLOAD
    build_ep001_packages_and_schedule(approve_shorts=True, db_path=temp_db)
    v2 = verify_queue(db_path=temp_db)
    assert v2["verified"] is True
    assert v2["approved_queued_count"] == 7
    assert v2["staged_awaiting_approval_count"] == 0


def test_ep002_great_emu_war_assets_foley_and_deliverables():
    """Verify Archive Entry 002 Paper Archive character/emu rigs, procedural Wheatbelt foley, and deliverables."""
    import json
    import numpy as np
    from src.audio.ep002_foley import mix_ep002_foley_cues, synth_emu_low_drum_boom
    from src.paper_archive.branding import ArchiveBrandingConfig, render_archive_intro_frame
    from src.paper_archive.ep002_assets import (
        EP002_PALETTE,
        build_ep002_environment,
        render_australian_coat_of_arms,
        render_emu,
        render_emu_chick,
        render_ep002_human,
        render_rabbit,
    )

    root = Path(__file__).resolve().parent.parent

    # 1. Verify Episode 002 palette & non-anthropomorphic EMU_01 vs regular flock emu distinction
    for key in ("wheat_gold", "australian_earth", "dry_eucalyptus", "dusty_olive", "emu_plumage", "parchment", "archive_teal", "charcoal"):
        assert EP002_PALETTE[key].startswith("#") and len(EP002_PALETTE[key]) == 7

    emu01 = render_emu(height_px=280, facing=1, is_emu01=True, pose_mode="stand")
    emu_flock = render_emu(height_px=280, facing=1, is_emu01=False, pose_mode="stand")
    assert emu01.mode == "RGBA" and emu01.height == 280
    assert emu01.tobytes() != emu_flock.tobytes()  # Asymmetrical crown tuft distinguishes EMU_01

    for role in ("farmer", "farmer_partner", "major_meredith", "junior_soldier", "gov_official"):
        spr = render_ep002_human(role=role, height_px=260, prop="account_book_open" if role == "farmer" else "none")
        assert spr.mode == "RGBA" and spr.height == 260

    assert render_emu_chick(height_px=95).height == 95
    assert render_rabbit(height_px=85).height == 85
    assert render_australian_coat_of_arms(width_px=420).width == 420
    assert build_ep002_environment("wheatfield_golden").size == (2240, 1260)

    # 2. Verify 01H intro card omits extra title line when episode_title=""
    cfg002 = ArchiveBrandingConfig(
        entry_number=2,
        entry_code="002",
        entry_spoken_word="two",
        episode_title="",
        historical_subject="THE GREAT EMU WAR",
        artifact_id="emu_feather_and_ledger",
    )
    f_intro = render_archive_intro_frame(0.75, cfg002)
    assert f_intro.size == (1920, 1080)

    # 3. Verify NaN-free procedural Wheatbelt & low-drum emu foley
    boom = synth_emu_low_drum_boom("double_drum")
    assert boom.shape[1] == 2 and not np.isnan(boom).any()
    bed, log = mix_ep002_foley_cues(4.0, [
        (0.5, "emu_boom", {"seed": 1}),
        (1.2, "printing_press", {"dur": 1.2, "seed": 2}),
        (2.6, "fence_tap", {"seed": 3}),
    ])
    assert bed.shape[1] == 2 and not np.isnan(bed).any() and len(log) == 3

    # 4. If full Episode 002 timeline & QA report have been generated, verify invariants
    ep2_dir = root / "episodes" / "ep002_great_emu_war"
    if (ep2_dir / "qa_report.json").exists():
        qa = json.loads((ep2_dir / "qa_report.json").read_text())
        assert qa["overall_quality_score"] >= 85.0
        assert qa["critical_defect_count"] == 0
        assert qa["publication_ready"] is True
        assert qa["auto_published_to_youtube"] is False


def test_v2_cinematography_and_ep002_v2_rigs() -> None:
    from src.paper_archive.cinematography import (
        build_foreground_frame_overlay,
        compute_shot_scale_distribution,
    )
    from src.paper_archive.ep002_assets import (
        render_emu,
        render_emu_legs_closeup,
        render_ep002_human,
    )

    # 1. Verify reusable 3-plane foreground framing overlays
    for fg_kind in ("wheat_corners", "wheat_bottom_dense", "eucalyptus_canopy", "office_desk_edge", "fence_post_left"):
        ov = build_foreground_frame_overlay(fg_kind)
        assert ov.size == (1920, 1080) and ov.mode == "RGBA"

    # 2. Verify native high-resolution vector close-up rigs (zero low-res raster magnification)
    farmer_cu = render_ep002_human("farmer", height_px=960, view_angle="three_quarter", expression="exasperated", prop="account_book_open")
    assert farmer_cu.height >= 960
    emu_cu = render_emu(height_px=1140, view_angle="three_quarter", wheat_in_beak=True)
    assert emu_cu.height >= 1140
    legs_cu = render_emu_legs_closeup(height_px=880, step_q=0.7)
    assert legs_cu.height >= 880

    # 3. Verify shot-scale distribution auditor
    dist = compute_shot_scale_distribution([
        {"shot_scale": "wide", "role": "wide_environmental", "frame_count": 250},
        {"shot_scale": "medium", "role": "character_story", "frame_count": 450},
        {"shot_scale": "closeup", "role": "character_comedy", "frame_count": 300},
        {"shot_scale": "closeup", "role": "channel_branding", "frame_count": 120},
    ])
    assert dist["by_runtime_duration_pct"] == {"wide": 25.0, "medium": 45.0, "closeup": 30.0}

