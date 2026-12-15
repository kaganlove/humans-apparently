# AGENTS.md — Permanent Operating, Production & Efficiency Rules for *Humans, Apparently*

**Channel**: `Humans, Apparently` (`@humansapparentlyarchive` · `UCuqaAujB-Rg-5e9X5BhfEGQ`)  
**Tagline**: *Documenting humanity. With reservations.* · **Closing**: *Humanity remains under observation.*  
**Category**: `Entertainment` (`24`) · **Default Playlist**: `The Human Archive` (`PLfQuJbR85-PE`)

> **PERMANENT LOCK (EPISODE 002+)**: Creative look-development and voice auditions are permanently locked at Paper Archive V7.3 + V2 Cinematic Composition. Never restart voice auditions, 3D human experiments, or style redesigns, and never introduce additional paid services.

---

## 1. On-Demand Specialist Knowledge (Load Only What the Active Task Needs)

Keep always-loaded context lean. Load specialist docs or registered Antigravity skills (`lookup_skill`) on demand:

- **Skills**: `episode-production` (Stages A–D long-form), `shorts-production` (Stage E vertical Shorts & 160px thumbnails), `production-qa` (Stages F–H QA, efficiency retrospective & GitHub Pages portal).
- **Workflow & Efficiency**: [`PROJECT_STATUS.md`](PROJECT_STATUS.md), [`docs/production_workflow.md`](docs/production_workflow.md), [`docs/token_efficiency.md`](docs/token_efficiency.md), [`docs/production_lessons.md`](docs/production_lessons.md).
- **Narration & Pacing**: [`config/voice.yaml`](config/voice.yaml), [`docs/elevenlabs_setup.md`](docs/elevenlabs_setup.md), [`src/audio/pacing.py`](src/audio/pacing.py).
- **Visual & Editorial Standards**: [`docs/paper_archive_style_guide.md`](docs/paper_archive_style_guide.md), [`docs/editorial_bible.md`](docs/editorial_bible.md), [`src/paper_archive/cinematography.py`](src/paper_archive/cinematography.py).
- **Historical, QA & Publishing**: [`docs/historical_standards.md`](docs/historical_standards.md), [`docs/qa_standards.md`](docs/qa_standards.md), [`docs/shorts_and_growth_playbook.md`](docs/shorts_and_growth_playbook.md), [`docs/youtube_publishing_runbook.md`](docs/youtube_publishing_runbook.md).

---

## 2. Canonical Narrator & Audio Standards

- **Approved Voice (`E6`)**: Voice ID `UBLHUGM5TXUP5zyPBpdS`, `eleven_multilingual_v2`, `stability: 0.38`, `similarity_boost: 0.85`, `style: 0.24`, `speed: 1.00`, `use_speaker_boost: true` ([`config/voice.yaml`](config/voice.yaml)).
- **Character-Aligned Synthesis**: Synthesize strictly via `ElevenLabsManager.synthesize_segment_with_timestamps` (`src/audio/elevenlabs_client.py`). Never speed up narration or synthesize production notes.
- **Cached Intro/Outro**: Always reuse `assets/channel_branding/audio/intro_permanent_e6_48k.wav` and `outro_permanent_e6_48k.wav` at `0` credits; synthesize only `"Archive entry [N]: [Subject]."`
- **Intelligent Pacing & Mastering**: Extend only insufficient pauses at minimum-RMS zero-crossings (`src/audio/pacing.py`: `350–550 ms` sentences, `600–850 ms` thought shifts, `400–700 ms` pre-punchline, `800–1200 ms` post-punchline, `900–1300 ms` transitions). Mix subtle procedural foley (`-28` to `-42 dBFS`, zero crude/meme SFX) and master via `master_broadcast_and_tp_safe` to `-16.0 LUFS` and `< -1.0 dBTP`.

---

## 3. Paper Archive V2 Visual, Historical & Shorts Standards

- **Composition & Character Scale (`1920x1080 @ 24 fps`, `optical_flow_interpolation: false`)**:
  - Target `~25%` wide, `~45%` medium (`585–685 px` tall, `40–65%` of frame height), `~30%` close-up/detail (`1080 px` rig, upper-third eye line `y ~ 365–405`). Rasterize vector rigs directly at target pixel height; never magnify low-res bitmaps.
  - Open frame 0 with an immediate character/premise cold-open hook. Maintain `>= 65%` character-driven runtime, 3-plane storybook richness (`build_foreground_frame_overlay`), minimal non-subtitle text, and sentence-synced cuts (`align_shots_to_sentence_windows`).
- **Historical Integrity**: Verify every claim against the episode source ledger (`fact_check.json`) before synthesis. Frame fictional composite characters honestly, never invent historical quotations, qualify uncertain figures, respect human hardship (zero jokes targeting disease/suffering victims, zero graphic sewage/gore), and enforce period landmark accuracy.
- **Shorts (`5–8` per episode, `1080x1920 @ 24 fps`, `20–40s`) & Thumbnails (`3 x 1280x720`)**:
  - Native 9:16 vertical staging (`1060–1520 px` characters), `< 2.0s` frame-0 hook, no archive intro, safe-zone 1–2 line captions (`y ~ 1315`).
  - Verify all 3 high-contrast editorial thumbnails at `160x90` mobile width before selecting primary.

---

## 4. Permanent Token & Compute Efficiency Rules

1. **Deterministic Pipeline (`src/production_pipeline.py`)**: Use deterministic code for script parsing, 5-gram/duplicate checks, cache-aware credit estimates, sentence alignment, manifest validation, checkpointed rendering, subtitles, and metrics (`metrics/`).
2. **Asset Index Lookup (`assets/asset_index.json`)**: Query `src.assets.asset_index.search_assets()` before authoring new assets. Reuse generic textures, overlays, branding, and foley; never reuse historically anachronistic costumes or architecture.
3. **Selective Caching & Checkpoints**: Track resumable state in `episodes/<ep>/production_state.json`. Never resynthesize unchanged narration or rerender unchanged video segments (`segment_cache_key`). Inspect a representative preflight frame grid (`--preflight-only`) before full rendering.
4. **Context & VM Discipline**: Avoid reading entire repos or printing large JSON files. Run heavy renders sequentially (`-threads 1` / 1 worker) under `nice -n 10` to protect 2-vCPU VM responsiveness, and keep `review_portal/` `< 760 MB`.

---

## 5. Security & Channel-Guarded Publishing

- **Secret Hygiene**: Never print, log, commit, or publish `ELEVENLABS_API_KEY`, `.env`, `client_secret.json`, or `data/youtube_token.json`.
- **Channel Isolation**: Verify `channels().list(mine=True)` equals `UCuqaAujB-Rg-5e9X5BhfEGQ` (`Humans, Apparently`); hard-block `UCrTBf1fGTLcK3pEQtM7Et1A` (Vector Crash) and `UCWdXSnfg3q3kZF65FmXYWsw` (Math Mishaps).
- **Approval Gate**: Stage deliverables on the QA portal (`scripts/publish_qa_portal.py --push`) and await explicit user approval before public YouTube release. Attach the parent documentary as `Related video` on Shorts in YouTube Studio, and never delete/reupload videos due to low initial views.
