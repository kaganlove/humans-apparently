# AGENTS.md — Operating Instructions for Antigravity Sessions

Before modifying code, scripts, narration, or renders in `humans-apparently`, read:

1. `PROJECT_STATUS.md` — Current production stage, approval gates, blockers, and cumulative resource metrics. Do **not** re-audit unchanged files.
2. `docs/editorial_bible.md` — Narrator identity (*The Archivist*), vocal performance rules, dry humor cadence (every 20–40s, irregular), bedtime/driving audio compatibility, and mandatory anti-slop writing standards.
3. `docs/historical_standards.md` — Non-negotiable claim taxonomy (`VERIFIED`, `OFFICIAL ESTIMATE`, `DISPUTED`, `HYPOTHESIS`, `UNVERIFIED ANECDOTE`, `HUMOR`) and source verification rules.
4. `docs/visual_bible.md` — Palette (`#191D21`, `#51463C`, `#B6A18A`, `#D8A05C`, `#659F9C`), IBM Plex typography, restrained camera/character standards, and prohibited AI-slop tropes.
5. `docs/production_workflow.md` & `docs/qa_standards.md` — Stage 0–6 approval gates, caching rules, loudness targets (`-16 LUFS`, `< -1 dBTP`), and automated QA checks.

## Core Operational Constraints

- **Conserve LLM & API Allowances**: Use deterministic Python scripts (`scripts/*.py`) for rendering, audio synthesis, FFmpeg assembly, subtitle generation, and QA. Never keep an agent polling in a loop during local renders.
- **Approval Gates Are Mandatory**:
  - **Gate 1 (Stage 1 -> Stage 2)**: Pause after generating the 3 voice auditions + 3 visual stills + review dashboard. Do **not** generate full narration or render the documentary before approval.
  - **Gate 2 (Stage 3 -> Stage 4)**: Pause after assembling the complete low-resolution animatic synchronized to approved narration.
  - **Gate 3 (Stage 6 -> Publish)**: Never upload, publish, or expose public endpoints without explicit user authorization.
- **Strict Separation of Concerns**:
  - Narrator voice settings live in `config/voice.yaml` (separate from episode scripts).
  - Episode narration lives in `episodes/<ep>/narration.md` and `narration_segments.json` (separate from Blender animation code).
- **Secret Hygiene**: Never print, log, embed, or commit `ELEVENLABS_API_KEY` or `.env`.
- **Bounded Debugging**: After two unsuccessful attempts to resolve the same material issue, stop and report the blocker, evidence, and proposed fix.
- **State Persistence**: Update `PROJECT_STATUS.md` and commit a clean Git checkpoint after every completed stage.
