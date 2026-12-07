# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-07T19:46:00Z`  
**Official Channel**: `Humans, Apparently` (`@HumansApparently` · Category: `Entertainment` · Playlist: `The Human Archive`)  
**Active Episode**: `ep001_derinkuyu` — **Why Humans Built an Entire City Underground** (*Archive Entry 001: Derinkuyu*)  
**Current Pipeline State**: **EPISODE 001 V7.3 OFFICIALLY APPROVED FOR LAUNCH — COMPLETE PUBLICATION PACKAGE (`13/13` PREPUB CHECKS PASSED), 3 VERTICAL `1080×1920` PROMOTIONAL SHORTS, PERMANENT CHANNEL STANDARDS, AND ISOLATED YOUTUBE PUBLISHER READY; PAUSED AT OAUTH CHANNEL CONNECTION GATE (`AWAITING_YOUTUBE_CHANNEL_AND_OAUTH_CLIENT_SECRET`)**

---

## 1. Completed Official Launch Deliverables (`V7.3 Launch Package`)

- [x] **Approved V7.3 Master & Complete Publication Directory (`episodes/ep001_derinkuyu/publication/`)**:
  - Verified V7.3 master (`ep001_derinkuyu_master_1080p24.mp4`, SHA-256 `4a3a5d83b05e...`, `1920×1080 @ 24 fps`, `323.29s` / `05:23`, `7,759` native frames, `-16.14 LUFS` / `-3.24 dBTP`, `0` unintended repetitions, `0` rushed `<300 ms` gaps, `0` black frames).
  - Selected **Thumbnail Option A** (`thumbnail_ep001_derinkuyu.jpg`, `1280×720`, `175 KB < 2 MB`, mobile-verified at `160×90`).
  - Final synchronized English subtitles (`subtitles_en.srt` & `.vtt`), optimized human-readable `description.txt` (with chapters, Prof. Davide Tanasi `[S10]` `~2,000` vs. `20,000` qualification, `1963` disappearing-chickens folklore qualification, reconstruction/AI disclosure, 11 validated sources `[S01–S07, S09–S12]`, `S08` excluded, and signature closing *Humanity remains under observation.*), `tags.json`, `chapters.json`, `publication_metadata.json`, `final_qa_report.json` (`96.05/100`, `13/13` prepublication gates passed), and `asset_license_manifest.json`.
- [x] **Isolated, Channel-Guarded YouTube Publishing Integration (`src/publishing/youtube_publisher.py` & `scripts/youtube_auth_and_publish.py`)**:
  - Separate OAuth configuration (`config/youtube.yaml`, `.secrets/humans_apparently_youtube_*.json`) strictly isolated from *Vector Crash* and *Math Mishaps*.
  - Hard destination guard (`validate_destination_channel_payload`) blocking any channel other than `Humans, Apparently`, duplicate-safe resumable `unlisted` upload, playlist `The Human Archive`, `containsSyntheticMedia: true`, HD processing verification, and `--make-public` promotion command.
- [x] **3 Intentional `1080×1920` Vertical Promotional Shorts (`episodes/ep001_derinkuyu/publication/shorts/`)**:
  - `short_01_underground_scale` (*Twenty-Five Stories of Basement*), `short_02_stone_door_parcel` (*Medieval Home Security vs. Expecting a Parcel*), and `short_03_1963_chickens` (*The 1963 Disappearing-Chickens Rediscovery Story*) — purpose-built vertical Paper Archive compositions reusing approved `E6` audio (`0` extra credits, `auto_publish_shorts: false`).
- [x] **Permanent Channel Standards Locked (`AGENTS.md`, `docs/production_workflow.md`, `docs/youtube_publishing_runbook.md`)**:
  - Episode 002+ inherit Paper Archive visuals, locked `E6` narrator, intelligent pacing, entertainment-first writing, and cached recurring intro/outro (`0` future recurring branding credits) with zero prototype cycles.

---

## 2. Cumulative Resource & Cost Ledger (Through Official Launch Prep)

- **Recurring / Extra Paid Third-Party Visual or Video APIs**: `\$0.00` (100% open-source Python/Pillow/CairoSVG/NumPy/FFmpeg + Google YouTube Data API v3).
- **ElevenLabs Credits**: `121,624` remaining out of `131,000` Creator tier (`886` incremental credits in V7.3; `0` credits in Launch & Shorts packaging; recurring intro & outro permanently cached for `0`-credit reuse on Episode 002+).
- **Next Immediate Step**: Complete manual creation of the `Humans, Apparently` (`@HumansApparently`) YouTube channel, place `.secrets/humans_apparently_youtube_client_secret.json`, authorize via `scripts/youtube_auth_and_publish.py --auth-url`, and run `--upload-unlisted`.
