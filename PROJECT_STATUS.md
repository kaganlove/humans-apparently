# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-08T03:27:00Z`  
**Official Channel**: `Humans, Apparently` (`@humansapparentlyarchive` · Channel ID: `UCuqaAujB-Rg-5e9X5BhfEGQ` · Category: `Entertainment` · Public Playlist: `The Human Archive` `PLfQuJbR85-PE`)  
**Active Episode**: `ep001_derinkuyu` — **Why Humans Built an Entire City Underground** (*Archive Entry 001: Derinkuyu* · Live URL: `https://youtu.be/5J8mSKvTwhs`)  
**Current Pipeline State**: **CHANNEL OFFICIALLY LAUNCHED & EPISODE 001 PUBLISHED LIVE (`PUBLIC`, `1080p24 HD`, THUMBNAIL OPTION A APPLIED, ENGLISH CAPTIONS LIVE, PLAYLIST `PLfQuJbR85-PE` PUBLIC); 3 VERTICAL `1080×1920` PROMOTIONAL SHORTS (`EP001_S01..S03`) STAGED IN `data/humans_apparently.db` AWAITING OWNER SCHEDULING GO-AHEAD**

---

## 1. Completed Official Launch Deliverables (`V7.3 Live Release`)

- [x] **Episode 001 Published Live on YouTube (`https://youtu.be/5J8mSKvTwhs`)**:
  - Verified V7.3 master (`ep001_derinkuyu_master_1080p24.mp4`, SHA-256 `4a3a5d83b05e...`, `1920×1080 @ 24 fps`, `323.29s` / `05:23`, `-16.14 LUFS` / `-3.24 dBTP`, `hd` processing `succeeded`) live as **`public`** on **`Humans, Apparently`** (`UCuqaAujB-Rg-5e9X5BhfEGQ`).
  - **Thumbnail Option A** (`thumbnail_ep001_derinkuyu.jpg`), synchronized **English `.srt` captions**, and public playlist **`The Human Archive`** (`PLfQuJbR85-PE`) applied and verified via YouTube Data API v3.
- [x] **Isolated `ChaosEngine`-Compatible Queue, Native `publishAt` Scheduler & Dual-Stack OAuth2 (`distribution/youtube_uploader.py`, `tools/publish_and_sync_queue.py`)**:
  - Strictly isolated `data/humans_apparently.db` + `data/youtube_token.json` blocking Vector Crash (`UCrTBf1fGTLcK3pEQtM7Et1A`) and Math Mishaps (`UCWdXSnfg3q3kZF65FmXYWsw`), plus `scripts/register_windows_youtube_task.ps1` (`HumansApparently_DailyYouTubeQueueSync`).
- [x] **3 Intentional `1080×1920` Vertical Promotional Shorts (`EP001_S01..S03`)**:
  - Staged in `renders/packages/EP001_S01..S03_package.json` and `publishing_schedules` (`STAGED_AWAITING_OWNER_APPROVAL`) ready for one-command native `publishAt` scheduling whenever authorized.
- [x] **Permanent Channel Standards Locked (`AGENTS.md`, `docs/production_workflow.md`, `docs/youtube_publishing_runbook.md`)**:
  - Episode 002+ inherit Paper Archive visuals, locked `E6` narrator, intelligent pacing, entertainment-first writing, and cached recurring intro/outro (`0` future recurring branding credits) with zero prototype cycles.

---

## 2. Cumulative Resource & Cost Ledger (Through Official Channel Launch)

- **Recurring / Extra Paid Third-Party Visual or Video APIs**: `\$0.00` (100% open-source Python/Pillow/CairoSVG/NumPy/FFmpeg + Google YouTube Data API v3).
- **ElevenLabs Credits**: `121,624` remaining out of `131,000` Creator tier (`0` extra credits spent during launch & Shorts packaging; recurring intro & outro permanently cached for `0`-credit reuse on Episode 002+).
- **Next Optional Step**: Native-schedule the 3 vertical `1080×1920` Shorts (`tools/schedule_ep001_launch.py --approve-shorts --execute-live`), or begin Episode 002 topic selection.
