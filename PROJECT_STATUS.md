# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-08T23:06:00Z`  
**Official Channel**: `Humans, Apparently` (`@humansapparentlyarchive` · Channel ID: `UCuqaAujB-Rg-5e9X5BhfEGQ` · Category: `Entertainment` · Public Playlist: `The Human Archive` `PLfQuJbR85-PE`)  
**Active Episode**: `ep001_derinkuyu` — **Why Humans Built an Entire City Underground** (*Archive Entry 001: Derinkuyu* · Live Public URL: `https://youtu.be/5J8mSKvTwhs`)  
**Current Pipeline State**: **EPISODE 001 LIVE PUBLIC (`1080p24 HD`) + 6-SHORT DISCOVERY & GROWTH BATCH (`EP001_S01..S06`, `1080×1920 @ 24 fps`, `27.3s–40.3s`, `<0.15s` HOOKS) RENDERED, PUBLISHED TO QA PORTAL (`shorts.html`), AND STAGED IN `data/humans_apparently.db` (`STAGED_AWAITING_OWNER_APPROVAL`) FOR EXPERIMENTAL `12:00 PM` & `7:00 PM CENTRAL` RELEASE**

---

## 1. Completed Deliverables

- [x] **Episode 001 Published Live on YouTube (`https://youtu.be/5J8mSKvTwhs`)**:
  - Public `1080p24` HD (`processing_status: succeeded`), Thumbnail Option A applied (`thumbnail_applied: true`), English `.srt` captions live, and public playlist **`The Human Archive`** (`PLfQuJbR85-PE`) active on **`Humans, Apparently`** (`UCuqaAujB-Rg-5e9X5BhfEGQ`).
- [x] **Initial 6-Short Discovery Batch (`episodes/ep001_derinkuyu/publication/shorts/` & `shorts.html`)**:
  1. `EP001_S02` (*Priority #1 · Day 1 12:00 PM CT*): **Ancient Home Security Was Brutal** (`30.21s`, hook @ `0.12s`, `CLM_12–13`)
  2. `EP001_S03` (*Priority #2 · Day 1 7:00 PM CT*): **The Chickens That Allegedly Discovered a City** (`32.29s`, hook @ `0.12s`, `CLM_17–19`, explicitly qualified as archivally unverified folklore)
  3. `EP001_S01` (*Priority #3 · Day 2 12:00 PM CT*): **An Entire City Beneath Your Feet** (`40.33s`, hook @ `0.14s`, `CLM_01–05`, `~40–50 m` floors vs `~85 m` well shaft)
  4. `EP001_S04` (*Priority #4 · Day 2 7:00 PM CT*): **How Did Thousands Breathe Underground?** (`36.83s`, hook @ `0.12s`, `CLM_10–11`, `~55 m` shaft & surface-isolated lower wells)
  5. `EP001_S05` (*Priority #5 · Day 3 12:00 PM CT*): **History's Most Generous Rounding Error** (`39.96s`, hook @ `0.12s`, `CLM_15–16`, `20,000` popular claim vs Davide Tanasi `[S10]` `~2,000` room estimate, true capacity uncertain)
  6. `EP001_S06` (*Priority #6 · Day 3 7:00 PM CT*): **Even Underground, Humans Needed Wine** (`27.33s`, hook @ `0.12s`, `CLM_14`, siege winery & cruciform church)
- [x] **Shorts + Long-Form Attribution Analytics & `24h / 72h / 7d` Checkpoints (`analytics/youtube_channel_tracker.py`)**:
  - Tracks Shorts feed KPIs, Long-Form CTR / 30s retention / watch hours / Shorts-attributed traffic, automatic `24h / 72h / 7d` windows, Studio CSV importer (`--import-studio-csv`), and strict anti-churn rule (*never delete or reupload underperforming content on low initial views*).
- [x] **Sustainable `2 Documentaries / Week + 5–7 Shorts / Documentary` Workflow (`docs/shorts_and_growth_playbook.md`, `docs/production_workflow.md`, `AGENTS.md`)**.

---

## 2. Cumulative Resource & Cost Ledger

- **Additional Paid Third-Party Services**: `\$0.00` (100% open-source Python/Pillow/CairoSVG/NumPy/FFmpeg + Google YouTube Data API v3).
- **ElevenLabs Credits**: `546` incremental characters for the 5 single-sentence `<2s` Short hooks (permanently cached; `~121,078` credits remaining out of `131,000` Creator tier).
- **Next Immediate Step**: Owner review of the 6 Shorts on `https://kaganlove.github.io/humans-apparently-qa/shorts.html` -> run `.venv/bin/python tools/schedule_ep001_launch.py --approve-shorts --execute-live` -> link `5J8mSKvTwhs` under **YouTube Studio → Shorts → Related video**.
