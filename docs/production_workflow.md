# Repeatable Episode & Shorts Growth Workflow (`2 Documentaries / Week + 5–7 Shorts / Episode`)

> Prototype look-dev and voice audition stages are retired. Every new episode (`ep002_*`, `ep003_*`, ...) follows this deterministic 6-step pipeline inheriting the locked **Paper Archive** engine, **`E6` narrator**, **intelligent pacing**, **recurring channel branding**, and **5–7 standalone vertical Shorts** driving discovery into full documentaries.

---

## Step 1 — Topic Selection, Historical Source Validation & Dual Long-Form + Shorts Scripting
1. Select a high-curiosity topic from [`docs/shorts_and_growth_playbook.md`](shorts_and_growth_playbook.md) involving extraordinary human behavior, engineering, historical mysteries, or absurd decisions.
2. Verify every primary museum/government/academic source returns `HTTP 200` and record claims in `episodes/<ep>/sources.md` and `fact_check.json` (`VERIFIED`, `OFFICIAL ESTIMATE`, `DISPUTED`, `HYPOTHESIS`, `UNVERIFIED ANECDOTE`).
3. Author `episodes/<ep>/narration_segments.json` following [`docs/editorial_bible.md`](editorial_bible.md) (`seg_01_cold` -> cached `seg_intro` + `"Archive entry <word>: <Subject>."` -> entertainment-first body segments -> closing joke + cached `seg_outro`), **simultaneously tagging 5–7 self-contained comedic/curiosity moments** (`20–45s` each) with standalone `<2.0s` 1-sentence opening hooks so Shorts need almost zero extra production work.

## Step 2 — Timestamp-Aligned `E6` Synthesis, Intelligent Pacing & Zero-Repetition Audit
1. Synthesize episode segments (plus the 4–6 single-sentence standalone Short hooks) via `ElevenLabsManager.synthesize_segment_with_timestamps` using locked `config/voice.yaml` `E6` settings (`stability=0.38, style=0.24, similarity_boost=0.85, speed=1.0`).
2. Run `src/audio/pacing.py` (`apply_intelligent_pacing_to_segment`) to extend **only** insufficient boundaries at minimum-RMS zero-crossings (`0` gaps `< 300 ms`), mix subtle procedural foley (`src/audio/foley.py`), master to `-16.0 LUFS` / `< -1.0 dBTP`, export `.srt`/`.vtt`, and run the automated `5-gram` zero-repetition audit across both the full documentary and all 5–7 Shorts.

## Step 3 — Native `1080p24` Documentary & `1080×1920p24` Vertical Shorts Rendering
1. Configure `ArchiveBrandingConfig` (`src/paper_archive/branding.py`) with the new entry number, subject, title, and episode-specific illustrated specimen artifact.
2. Visually inspect pre-flight stills (`~60%` character comedy, `~25%` environment, `~10%` kinetic cutaways, `~5%` minimal text; zero persistent banners) and batch-render the `1920×1080 @ 24 fps` documentary master.
3. Render **5–7 distinct `1080×1920 @ 24 fps` vertical Shorts** (`20–45s`, `<2.0s` hook, restrained mobile safe-zone Paper Archive captions, **intentional 9:16 vertical recomposition** reusing the episode's characters, SVG strata, foley, and `E6` narration—never blind widescreen cropping).

## Step 4 — QA Portal Review Package & Approval Gate
1. Assemble `episodes/<ep>/publication/` (`13/13` prepublication checks, mobile-verified `1280×720` thumbnail `< 2 MB`, `.srt`, qualified description, and `shorts/shorts_manifest.json` with `publish_authorized: false`).
2. Publish previews, metadata, production metrics, and proposed `12:00 PM` & `7:00 PM Central` Shorts schedule to `humans-apparently-qa` for owner review before publishing.

## Step 5 — Channel-Guarded Publishing, Native `publishAt` Shorts Cadence & Related Video Link
1. Verify `YouTubeUploader.verify_channel()` matches **`UCuqaAujB-Rg-5e9X5BhfEGQ`** (`Humans, Apparently`) — hard-blocking Vector Crash (`UCrTBf1fGTLcK3pEQtM7Et1A`) and Math Mishaps (`UCWdXSnfg3q3kZF65FmXYWsw`).
2. Upload the full documentary initially as **`unlisted`**, verify `1080p24` HD + Thumbnail + English `.srt` + playlist `The Human Archive` (`PLfQuJbR85-PE`), and promote to **`public`** upon owner sign-off (`tools/publish_and_sync_queue.py --promote-public <EP>`).
3. Upon owner approval of the Shorts batch, run `tools/schedule_ep001_launch.py --approve-shorts --execute-live` to native-schedule **2 Shorts/day (`12:00 PM Central` & `7:00 PM Central` experimental slots)** via `private` + `publishAt`, then complete the flagged 4-click **YouTube Studio → Related video** attachment pointing every Short to its parent documentary.

## Step 6 — `24h / 72h / 7d` Growth Analytics & Anti-Churn Iteration
1. Run `analytics/youtube_channel_tracker.py` (and `--import-studio-csv` when exporting Studio Reach tables) at **24 hours**, **72 hours**, and **7 days** post-release to evaluate Shorts feed retention (`Stayed to watch %`, `Avg % viewed`) and **Shorts-to-Long-Form bridge watch hours & subscriber conversion**.
2. **Never delete or reupload underperforming videos simply because initial views are low**; feed retention and CTR findings forward into the next week's hooks and thumbnails.
