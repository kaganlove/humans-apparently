# Production Lessons, Audience Baselines & Episode Retrospectives

Compact operational memory distilled from live channel analytics and completed episode retrospectives. Load on demand during episode planning or QA.

---

## 1. Early Audience Analytics Baseline (Pre-Episode 003)

- **Channel Snapshot (`@humansapparentlyarchive`)**: ~2,100 total views, 2 subscribers, 4.2 watch hours; ~2,000 Shorts views (830 engaged, **39.6% stayed to watch** / 60.4% swiped away); **77.4% mobile watch time**.
- **Preliminary Shorts Observations**:
  - Character/creature-led premises with immediate conflict (*Never Underestimate an Emu* ~1,100 views; *Australia's Most Unusual Government Decision* ~493 views; *Chickens / Derinkuyu* ~257 views) gained earliest traction, though low-view items (*Emus Brought Uninvited Guests*, 4 views) reflect limited feed impressions rather than statistically conclusive failure.
  - **Policy**: Never delete or reupload low-view videos. Target experimental Shorts stayed-to-watch progression toward `50% -> 65%` via frame-0 character hooks, oversized mobile-legible characters, and native 9:16 staging.

---

## 2. Visual Composition & Framing Rules (Locked from Ep002 V2 & Ep003 Preflight)

1. **Calibrate SVG ViewBox-to-Figure Ratio**: In `330x475` human vector rigs, the visible figure occupies ~68.4% of canvas height. Always rasterize medium characters at `800–940 px` (`51–60%` of `1080p` height) and close-ups at `1660 px` (`eye_y ~ 360`) so close-ups frame chest/shoulders-up rather than head-to-shoe full bodies.
2. **9-Panel Stage C Preflight Grid**: Always inspect a 9-panel representative grid + `160x90` thumbnail proofs before launching full 1080p24 renders. In Episode 003 this caught character-scale calibration and sign cropping in 15 seconds before encoding a single video segment.
3. **Period Landmark Discipline**: Check landmark construction chronology (e.g., Palace of Westminster Clock Tower under timber scaffolding in summer 1858; completed post-1859 only in 1875 scenes).

---

## 3. Episode 003 Efficiency Retrospective (Baseline for Permanent Efficiency System)

- **Highest Effort Consumers**:
  1. Unattended 2-vCPU CairoSVG + Pillow 1080p24 + 8x 1080x1920 frame rasterization (~85% of wall time, minimal agent tokens).
  2. Initial Stage B foley bed convolution (`O(N*K)` spatial `np.convolve` on 35M audio samples took ~4 minutes of CPU).
- **Permanent Improvements Implemented in Episode 003**:
  1. **`O(N)` Prefix-Sum Audio Filter (`src/audio/foley.py`)**: Replaced `np.convolve` moving average with float64 `np.cumsum`, accelerating 12-minute 48 kHz foley bed synthesis by >100x for all future episodes.
  2. **Deterministic Pipeline (`src/production_pipeline.py`)**: Centralized script 5-gram/duplicate checks, cache-aware ElevenLabs credit estimation, sentence-window shot alignment, pre-render manifest validation, content-hashed per-segment H.264 checkpoints, and `production_state.json` resumability.
  3. **Searchable Asset Index & Modular Skills**: Created `assets/asset_index.json` (`src/assets/asset_index.py`), kept `AGENTS.md` `< 800` words, and registered on-demand skills (`episode-production`, `shorts-production`, `production-qa`).
- **Next Recommended Improvement for Episode 004**:
  - Extract a shared multi-era `HumanCharacterRig` base table so Victorian (1850s) and Interwar (1930s) costume presets share one parameterized kinematics engine instead of episode-specific rig wrappers.
