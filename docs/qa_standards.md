# Permanent Quality Assurance Standards & Entertainment-First Scorecard (V7.1+)

## 1. Core QA Principle
Technical pass/fail checks (resolution, loudness, frame count, subtitle syntax) are **necessary hygiene gates, never sufficient proof of episode quality**. Do not award high overall quality scores merely because FFmpeg and schema checks pass. Educational information density is **not** an independent success metric.

---

## 2. Weighted Channel Quality Rubric (`100` Points; Target `>= 85`, `0` Critical Defects)

| Category | Weight | What Is Evaluated |
| :--- | :---: | :--- |
| **1. Entertainment & Storytelling** | **30%** | Narrative momentum, human curiosity, scene-to-scene flow, absence of lecture/slide-deck drag, standalone audio enjoyment |
| **2. Narrator Personality & Delivery** | **20%** | Deep British vocal authority (`9/10`), dry cynicism (`8/10`), intellectual curiosity (`8/10`), natural conversational inflection (`5/10`), sharp comedic timing (`9/10`), `~145–150 WPM` |
| **3. Visual Storytelling & Comedy** | **20%** | Show-don't-tell staging, character personalities, delayed reactions, sideways glances, background gags, visual callbacks, minimal explanatory text |
| **4. Historical Accuracy** | **15%** | Verified claims against `sources.md` & `fact_check.json`, honest epistemic qualification of uncertain figures & oral folklore, zero unreachable sources (`S08` excluded) |
| **5. Artistic & Technical Quality** | **10%** | Paper Archive craft, grounded character feet/hands, native `1920×1080 @ 24 fps` without optical-flow interpolation, `-16 LUFS` / `< -1.0 dBTP` mix with subtle procedural foley |
| **6. Production Efficiency** | **5%** | Asset reuse, localized scene regeneration, disciplined ElevenLabs credit usage, CPU-native render throughput, `$0` extra paid APIs |
| **Total** | **100%** | *Distinguish automated editorial telemetry from human creative judgment* |

---

## 3. Mandatory Tracked Editorial & Visual Telemetry

Every preview and episode QA report (`episodes/<ep>/review/qa_report_v7_1.json`) must measure and report:
1. **`explanatory_on_screen_word_count`** (and `%` reduction vs. V7 presentation baseline — must achieve `>= 75%` reduction).
2. **`zero_text_shots_pct`** (percentage of shots with zero non-diegetic explanatory text).
3. **`presentation_panel_time_pct`** (percentage of runtime spent on static text/statistical lecture panels — target `0%`).
4. **Scene Allocation Breakdown**:
   - `character_driven_pct` (target `~60%`)
   - `environmental_storytelling_pct` (target `~25%`)
   - `animated_diagram_pct` (target `~10%`)
   - `text_information_pct` (target `~5%`)
5. **`visual_variety_metrics`** (distinct environments, character cast count, recurring character callbacks, subtle foley cue count).

---

## 4. Technical Hygiene Gates (Pass/Fail Blockers)
- **Video**: `1920×1080 @ 24/1 fps` native frames, `yuv420p`, `0` black-frame dropouts, `0` optical-flow interpolation.
- **Audio**: `48 kHz` stereo, `-16.0 ± 1.0 LUFS` integrated loudness, `< -1.0 dBTP` true peak, subtle environmental foley never masking speech.
- **Subtitles**: Optional synchronized `.srt` and `.vtt`, monotonic non-overlapping cues, `<= 2` lines/cue.
- **Security & Publication Gate**: `0` leaked secrets (`sk_`, `.env`), `100%` cleared asset licenses, `publish_authorized: false` until explicit human approval.
