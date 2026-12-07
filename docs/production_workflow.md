# Repeatable Episode Production & Publication Workflow (Permanent V7.3+ Standard)

> Prototype look-dev and voice audition stages are retired. Every new episode (`ep002_*`, `ep003_*`, ...) follows this streamlined, deterministic 5-step pipeline inheriting the locked **Paper Archive** engine, **`E6` narrator**, **intelligent pacing**, and **recurring channel branding**.

---

## Step 1 — Historical Research, Source Validation & Entertainment-First Script
1. Research primary museum/government archives, peer-reviewed studies, and archaeological journalism; verify every URL returns `HTTP 200` and record claims in `episodes/<ep>/sources.md` and `fact_check.json` (`VERIFIED`, `OFFICIAL ESTIMATE`, `DISPUTED`, `HYPOTHESIS`, `UNVERIFIED ANECDOTE`).
2. Author `episodes/<ep>/narration_segments.json` following [`docs/editorial_bible.md`](editorial_bible.md):
   - **`seg_01_cold` (`8–15s`)**: Immediate *in media res* hook (zero overlap with the channel intro).
   - **`seg_intro`**: Reuse cached permanent `E6` intro (`assets/channel_branding/audio/intro_permanent_e6_48k.wav`, `0` credits) + synthesize only `"Archive entry <word>: <Subject>."` (`~30` credits).
   - **Body Segments**: Entertainment-first human situations, dry setups/payoffs, explicit spoken qualification of uncertain numbers or folklore, zero textbook transitions.
   - **Closing & `seg_outro` (`10–15s` end screen)**: Episode-specific closing joke followed by cached permanent `E6` signature (`assets/channel_branding/audio/outro_permanent_e6_48k.wav`, `0` credits).

## Step 2 — Timestamp-Aligned `E6` Synthesis, Intelligent Pacing & Repetition Audit
1. Synthesize new episode segments via `ElevenLabsManager.synthesize_segment_with_timestamps` using locked `config/voice.yaml` `E6` settings (`stability=0.38, style=0.24, similarity_boost=0.85, speed=1.0`).
2. Run `src/audio/pacing.py` (`apply_intelligent_pacing_to_segment`) to extend **only** insufficient boundaries at minimum-RMS zero-crossings (`0` gaps `< 300 ms`), mix subtle procedural foley (`src/audio/foley.py` + `assets/channel_branding/sfx/`), master to `-16.0 LUFS` / `< -1.0 dBTP`, export `.srt`/`.vtt`, and run the automated `5-gram` zero-repetition audit.

## Step 3 — Native `1080p24` Paper Archive Rendering & Visual Pre-Flight
1. Configure `ArchiveBrandingConfig` (`src/paper_archive/branding.py`) with the new entry number, subject, title, and episode-specific illustrated specimen artifact.
2. Render pre-flight stills of new scenes (`~60%` character comedy, `~25%` environment, `~10%` kinetic cutaways, `~5%` minimal text; zero persistent banners) and inspect visually before batch-rendering segments in parallel (`--workers 2` on cloud VM or `--workers 8` locally) at native `1920×1080 @ 24 fps` (`0` optical flow) and losslessly splicing the master MP4.

## Step 4 — Publication Package, 13-Gate Prepublication QA & Intentional `1080×1920` Shorts
1. Assemble `episodes/<ep>/publication/` (`master MP4`, mobile-verified `1280×720` Paper Archive thumbnail `< 2 MB`, `.srt`, optimized description with explicit qualifications & AI/reconstruction disclosure, chapters, tags, sources, license manifest, and `final_qa_report.json` passing all 13 prepublication gates).
2. Render 3 vertical `1080×1920 @ 24 fps` promotional Shorts with **intentional vertical reframing** and safe-zone Paper Archive captions, reusing the episode's approved audio (`0` extra credits).
3. Stage the review & launch dashboard on `humans-apparently-qa` (preserving all prior pages).

## Step 5 — Channel-Guarded Unlisted Upload & Human Public Sign-Off
1. Run `scripts/youtube_auth_and_publish.py --check-status` to confirm the authenticated destination channel is **`Humans, Apparently`** (`@HumansApparently`) — hard-blocking any sibling channel.
2. Run `scripts/youtube_auth_and_publish.py --episode <ep> --upload-unlisted` (duplicate-checked resumable upload -> thumbnail -> English `.srt` -> playlist `The Human Archive` -> HD processing check).
3. Share the unlisted URL with the user; once confirmed, run `--make-public --video-id <ID>`.
