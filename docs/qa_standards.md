# Quality Assurance Standards & Pilot Scorecard

## 1. Automated Deterministic Checks (`scripts/run_qa.py`)

Automated QA classifies findings into `critical`, `major`, `minor`, and `informational`. Any `critical` finding blocks stage advancement or publication.

1. **Editorial & Script Integrity**:
   - Zero prohibited AI-slop clichés or ellipses from `docs/editorial_bible.md`.
   - Exact segment count and non-spoken metadata separation in `narration_segments.json`.
2. **Historical Source & Ledger Coverage**:
   - Every factual claim in `fact_check.json` maps to valid segment IDs, valid source IDs in `sources.md`, and an explicit taxonomy label.
   - Uncertain/folklore claims carry explicit spoken qualifications in `narration_segments.json`.
3. **Audio & Loudness Compliance** (when audio artifacts exist):
   - Sample rate `48000 Hz`, stereo, integrated loudness `-16.0 ± 1.5 LUFS`, true peak `< -1.0 dBTP`.
   - No unexpected long dead-air gaps (`> 2.5s`) or clipped samples.
4. **Video & Image Integrity** (per stage):
   - Audition stills: `1920×1080`, non-corrupt, non-black (`mean_luma > 8`), readable contrast.
   - Thumbnails: `1280×720` (both text and clean variants).
   - Master video: `1920×1080`, `30 FPS`, `yuv420p`, `H.264` + `48 kHz AAC`, frame count matching measured duration, no unintended black frames.
5. **Subtitles (`subtitles.srt`)**:
   - Monotonic non-overlapping timestamps, max 42 chars/line, max 2 lines/cue.
6. **Security & Licensing Hygiene**:
   - Zero leaked API keys (`sk_`, `xi-api-key`, `.env` values) across `episodes/`, `docs/`, `review_portal/`, and `exports/`.
   - All fonts, procedural materials, and ambient sounds documented in `assets/licenses/asset_licenses.json`.

## 2. Human Creative & Visual Evaluation Checklist

Deterministic scripts cannot judge humor, vocal charm, or visual beauty. Human review evaluates:
- **Test A (Normal Watch)**: Visual credibility of carved tuff, rolling door geometry without wall clipping, calm camera motion, subtle visual gags, sync with narration.
- **Test B (Eyes-Closed / Driving)**: Complete factual and comedic comprehension without looking at diagrams.
- **Test C (Low-Volume Bedtime)**: Relaxing vocal cadence, zero startling transitions or harsh frequencies.

## 3. Pilot Evaluation Scorecard (100 Points; Target >= 85, 0 Critical Defects)

| Criterion | Max Points | Evaluated By |
|---|---:|---|
| Narrator personality | 20 | Human Creative Review |
| Humor and entertainment | 20 | Human Creative Review |
| Historical credibility | 15 | Automated Preflight + Human Review |
| Storytelling and pacing | 15 | Human Creative Review |
| Visual quality | 15 | Visual Check + Human Review |
| Audio-only listening experience | 10 | Human Listening Tests B & C |
| Production efficiency | 5 | Measured Metrics vs. Budget |
| **Total** | **100** | *Never fabricate human scores* |
