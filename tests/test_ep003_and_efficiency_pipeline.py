"""Deterministic tests for the Permanent Token Efficiency System (Part 3) and Archive Entry 003 safeguards."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.assets.asset_index import build_asset_index, search_assets
from src.audio.foley import _moving_avg
from src.config_loader import PROJECT_ROOT, load_json
from src.production_pipeline import validate_timeline_manifest


def test_agents_md_concise_word_budget() -> None:
    agents_md = (PROJECT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    word_count = len(agents_md.split())
    assert 250 <= word_count <= 1000, f"AGENTS.md should remain <1000 words (got {word_count})"


def test_cumsum_moving_avg_matches_reference() -> None:
    rng = np.random.default_rng(42)
    x = rng.standard_normal(4096).astype(np.float32)
    k = 125
    fast = _moving_avg(x, k)
    ref = np.convolve(x, np.ones(k, dtype=np.float32) / float(k), mode="same").astype(np.float32)
    assert fast.shape == ref.shape
    assert float(np.max(np.abs(fast - ref))) < 1e-4


def test_asset_index_build_and_retrieval() -> None:
    idx = build_asset_index()
    assert idx["total_indexed_asset_packs"] >= 9
    for item in idx["assets"]:
        assert item["last_validation_status"] == "VALIDATED_OK", f"Missing asset: {item['asset_id']}"
    vic = search_assets(period="victorian", query="bazalgette")
    assert len(vic) >= 1


def test_ep003_timeline_and_historical_safeguards() -> None:
    ep_dir = PROJECT_ROOT / "episodes" / "ep003_great_stink"
    tl = load_json(ep_dir / "timeline.json")
    check = validate_timeline_manifest(tl)
    assert check["passed"], f"Manifest validation failed: {check['errors']}"
    assert tl["character_driven_storytelling_pct"] >= 65.0
    assert len(tl["shorts_audio"]) == 8

    fc = load_json(ep_dir / "fact_check.json")
    assert fc["historical_safeguards_enforced"]["john_snow_dated_1854_and_deceased_june_1858_absent_from_sewer_construction"]
    assert fc["historical_safeguards_enforced"]["westminster_clock_tower_depicted_incomplete_in_summer_1858"]
