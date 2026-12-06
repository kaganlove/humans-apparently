# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-06T15:38:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **V6.1 — PAPER ARCHIVE APPROVED AS PRODUCTION FOUNDATION (`84/100` BASELINE UPGRADED) & NARRATOR TEMPO REFINEMENT (`E0`–`E4` PUBLISHED AT `v6_1.html` / `index.html`) — AWAITING PREFERRED NARRATOR TEMPO APPROVAL BEFORE EXPANDING TO COMPLETE DOCUMENTARY**

---

## 1. Completed Tasks in V6.1 — Artistic Approval & Narrator Refinement

- [x] **1. Narrator Tempo Refinement (`E0`–`E4`, `0` ElevenLabs Credits Consumed)**:
  - Built [`scripts/build_narrator_tempo_tests.py`](scripts/build_narrator_tempo_tests.py) applying pitch-preserving 48 kHz WSOLA (`atempo`) + selective ordinary-gap trimming while preserving the `0.87s` deadpan comedic hold before the parcel punchline, normalized to `-16.3..-16.4 LUFS` with locked deep baritone resonance (`F0 ≈ 85–91 Hz`):
    - **E0 (`1.00x` Original)**: `29.00s` · `122.1` clip WPM / `125.5` active WPM (`87.0 Hz`, `-16.4 LUFS`)
    - **E1 (`1.10x`)**: `25.43s` · `139.2` clip WPM / `142.2` active WPM (`85.1 Hz`, `-16.4 LUFS`)
    - **E2 (`1.15x` Recommended)**: `24.37s` · `145.3` clip WPM / **`148.2` active WPM** (`89.4 Hz`, `-16.3 LUFS`)
    - **E3 (`1.20x`)**: `23.37s` · `151.5` clip WPM / `154.7` active WPM (`90.6 Hz`, `-16.3 LUFS`)
    - **E4 (`1.25x`)**: `22.44s` · `157.7` clip WPM / `161.1` active WPM (`91.1 Hz`, `-16.4 LUFS`)
  - Documented long-term comparison of native ElevenLabs `speed` parameter vs. local WSOLA + selective pause sculpting.
- [x] **2. Permanent Channel-Wide Visual Style Guide & Reusable Asset Library**:
  - Published [`docs/paper_archive_style_guide.md`](docs/paper_archive_style_guide.md) and [`assets/paper_archive_library/manifest.json`](assets/paper_archive_library/manifest.json).
- [x] **3. Targeted Visual & Storytelling Improvements (`src/paper_archive/scenes_v61.py`)**:
  - Upgraded [`src/paper_archive/characters.py`](src/paper_archive/characters.py) with continuous eyebrow tilt/elevation, horizontal/vertical pupil gaze tracking, natural blinks, and shoulder posture shifts (`v6_1_character_sheet_micro_acting.png`).
  - Added 5-plane subterranean environmental depth without clutter, flush outer-rim hand contact + planted-boot stone floor cleat, `25–27 px` mobile-legible callout cards (verified at `360×202` 1:1 mobile scale), and 4 distinct shot scales (Establishing Wide, Medium Action, Museum Cross-Section, Intimate Medium-Close Gag) with calm, un-accelerated camera velocities.
- [x] **4. Measured Pipeline Benchmarks & QA Portal (`v6_1.html` + `index.html`)**:
  - Published [`episodes/ep001_derinkuyu/review/v6_1_refinement_benchmark.json`](episodes/ep001_derinkuyu/review/v6_1_refinement_benchmark.json) comparing V6.1 against the previous 3D workflow and projecting 5, 7, 10, 12, and 15-minute documentary times. Preserved `v6.html`, `v5.html`, and `v4.html` intact.

---

## 2. Current Approval Gate

1. **Select Preferred Narrator Tempo (`E0`, `E1`, `E2`, `E3`, or `E4`)**: Review the five playable audio comparisons and the refined `1080p24` visual preview at `https://kaganlove.github.io/humans-apparently-qa/` (`v6_1.html`) so we can expand the approved Paper Archive approach across the complete Episode 001 documentary.
