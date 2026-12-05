"""Automated pytest suite verifying deterministic caching, budget caps, editorial lint, SRT, and ledger QA."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.cache import compute_cache_key, normalize_narration_text  # noqa: E402
from src.audio.elevenlabs_client import BudgetExceededError, ElevenLabsManager  # noqa: E402
from src.config_loader import load_json, redact_secrets  # noqa: E402
from src.editing.subtitles import format_srt_timestamp, wrap_caption_lines  # noqa: E402
from src.quality.editorial_lint import lint_narration_segments  # noqa: E402


def test_secret_redaction() -> None:
    raw = "Error calling API with token sk_1234567890abcdefghijklmnop"
    assert "sk_123456" not in redact_secrets(raw)
    assert "[REDACTED_SK_TOKEN]" in redact_secrets(raw)


def test_deterministic_audio_cache_key() -> None:
    k1 = compute_cache_key("Hello   world.\n\nNext line.", "v1", "eleven_multilingual_v2", {"stability": 0.78, "speed": 0.95}, {}, "mp3_44100_128")
    k2 = compute_cache_key("Hello world.\n\nNext line.", "v1", "eleven_multilingual_v2", {"speed": 0.95, "stability": 0.78}, {}, "mp3_44100_128")
    k3 = compute_cache_key("Hello world.\n\nChanged.", "v1", "eleven_multilingual_v2", {"speed": 0.95, "stability": 0.78}, {}, "mp3_44100_128")
    assert k1 == k2
    assert k1 != k3


def test_budget_guardrail_blocks_overage() -> None:
    mgr = ElevenLabsManager()
    with pytest.raises(BudgetExceededError):
        mgr.check_budget_allowance(mgr.max_credits + 1.0)


def test_ep001_narration_passes_anti_slop_lint() -> None:
    seg_data = load_json(ROOT / "episodes" / "ep001_derinkuyu" / "narration_segments.json")
    report = lint_narration_segments(seg_data["segments"])
    assert report["passed"] is True
    assert report["total_segments"] == 10
    assert report["documented_humor_beats"] >= 10


def test_srt_formatting_and_wrapping() -> None:
    assert format_srt_timestamp(65.432) == "00:01:05,432"
    cues = wrap_caption_lines(
        "Turkey's heritage authorities describe the complex as extending approximately eighty-five meters below the surface.",
        max_chars_per_line=42,
        max_lines=2,
    )
    for cue in cues:
        lines = cue.splitlines()
        assert len(lines) <= 2
        assert all(len(ln) <= 42 for ln in lines)


def test_fact_check_ledger_links_valid() -> None:
    fc = load_json(ROOT / "episodes" / "ep001_derinkuyu" / "fact_check.json")
    assert len(fc["claims"]) == 23
    assert fc["blocking_issues"] == []


def test_proposed_segment_07_revision_passes_anti_slop_lint() -> None:
    rev = load_json(ROOT / "episodes" / "ep001_derinkuyu" / "review" / "proposed_segment_07_revision.json")
    report = lint_narration_segments([{"segment_id": "seg_07_proposed", "text": rev["proposed_revised_text"], "humor_beats": ["real estate"]}])
    assert report["passed"] is True
    assert "twenty thousand" in rev["proposed_revised_text"].lower()
    assert "two thousand" in rev["proposed_revised_text"].lower()
    assert "real estate" in rev["proposed_revised_text"].lower()



def test_v5_locked_narrator_and_cinematic_pacing_timeline() -> None:
    from src.config_loader import load_yaml
    from scripts.benchmark_gpu import compute_workload_budget_table_5_7_10_12_15
    from src.editing.hybrid_pipeline import summarize_hybrid_shot_allocation

    voice_cfg = load_yaml("config/voice.yaml")
    locked = voice_cfg["approved_narrator"]
    assert locked["candidate_id"] == "E"
    assert locked["voice_id"] == "UBLHUGM5TXUP5zyPBpdS"
    assert locked["locked_permanent"] is True

    tl = load_json(ROOT / "episodes" / "ep001_derinkuyu" / "review" / "animatic_v5_timeline.json")
    assert tl["total_shots"] == 24
    assert tl["total_duration_sec"] >= 420.0
    assert all(float(s["duration_sec"]) >= 10.0 for s in tl["shots"])
    assert tl["pacing_comparison_v4_vs_v5"]["v5_revised"]["persistent_top_hud_coverage_pct"] == 0.0

    hyb = summarize_hybrid_shot_allocation(tl["shots"], fps=24)
    wb = compute_workload_budget_table_5_7_10_12_15(hyb, fps=24)
    assert set(wb.keys()) == {"5_min", "7_min", "10_min", "12_min", "15_min"}
