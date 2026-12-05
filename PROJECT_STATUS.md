# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T07:46:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE 1 — VOICE AUDITIONS SYNTHESIZED, SEGMENT 07 UPDATED, QA PORTAL STAGED**

---

## 1. Completed Stage 1 Tasks

- [x] **ElevenLabs Official CLI Onboarding & Quota Guard**:
  - Verified via `npx -y @elevenlabs/cli@latest onboard check --written` against `/home/antigravity/humans-apparently/.env` (`chmod 600`, `.gitignore`d).
  - Account tier: `creator` (`131,000` monthly credits; **Commercial License active**).
  - Measured credit spend: **`1,329` credits** (`129,671` remaining on subscription; `13,671 / 15,000` remaining under pilot cap).
- [x] **Three Distinct Original British Voice Design Candidates Synthesized & Normalized**:
  - **Candidate A (Preferred — Deep, scholarly, dry)**: `Humans Apparently — Archivist Candidate A (Deep Dry Scholar)` · `29.49 s` · **`-16.07 LUFS`** / `-2.62 dBTP`.
  - **Candidate B (Warmer, conversational, quietly sarcastic)**: `Humans Apparently — Archivist Candidate B (Warm Conversational)` (`TZe72dQQusxctTBifH47`) · `31.35 s` · **`-16.07 LUFS`** / `-2.71 dBTP`.
  - **Candidate C (Slightly more detached, clinical, institutional)**: `Humans Apparently — Archivist Candidate C (Clinical Institutional)` (`2FLufGuGIFz1yFVhC0iN`) · `31.39 s` · **`-16.04 LUFS`** / `-2.76 dBTP`.
  - Raw outputs preserved in `cache/audio/`; `.wav` (`48 kHz`) and `.mp3` (`128 kbps`) exported to `review_portal/assets/`.
- [x] **Approved Segment 07 Historical Revision Applied**:
  - Updated [`narration.md`](episodes/ep001_derinkuyu/narration.md), [`narration_segments.json`](episodes/ep001_derinkuyu/narration_segments.json), [`fact_check.json`](episodes/ep001_derinkuyu/fact_check.json), [`storyboard.json`](episodes/ep001_derinkuyu/storyboard.json), [`shot_list.json`](episodes/ep001_derinkuyu/shot_list.json), [`subtitles.srt`](episodes/ep001_derinkuyu/exports/subtitles.srt), [`youtube_metadata.json`](episodes/ep001_derinkuyu/exports/youtube_metadata.json), and [`cost_estimate_report.json`](episodes/ep001_derinkuyu/review/cost_estimate_report.json) (`730` words, `5,139` chars across 10 segments; `0` QA defects).
- [x] **Windows Local NVIDIA Desktop Path & All-3-Scene Benchmark**:
  - Bundled `IBM Plex Sans/Mono` `.ttf` fonts into `assets/fonts/` for Windows/Linux parity; added [`scripts/run_windows_gpu.ps1`](scripts/run_windows_gpu.ps1).
  - Measured Cloud 2-vCPU VM baseline across all 3 representative scenes (`90.78s`, `24.00s`, `91.54s` -> **Average: `68.77 s/frame`**, **Worst-case: `91.54 s/frame`** on `scene_03_stone_door` -> `132.0 hrs` avg / `175.7 hrs` worst-case for `6,911` smart-cached 3D frames).
- [x] **Permanent Mobile QA Portal Staged & Secret-Scanned**:
  - Staged in `/home/antigravity/humans-apparently-qa` (`remote origin`: `https://github.com/kaganlove/humans-apparently-qa.git` -> `https://kaganlove.github.io/humans-apparently-qa/`), passing automated secret scan (`0` violations) and exposing all stable endpoints (`index.html`, `latest.jpg`, `storyboard.jpg`, `contact_sheet.jpg`, `timeline.json`, `manifest.json`, `health.txt`, `qa-report.json`).

---

## 2. Pending Human Review at Approval Gate 1

1. **Connect GitHub Plugin**: Authorize push to `https://github.com/kaganlove/humans-apparently-qa.git` (`https://kaganlove.github.io/humans-apparently-qa/`) and `https://github.com/kaganlove/humans-apparently.git`.
2. **Select Final Narrator Voice**: Approve **Candidate A (Preferred)**, **B**, or **C**.
3. **Run Local Windows NVIDIA OptiX Benchmark**: Execute `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` and review measured GPU frame times before Stage 2/3/4 execution.
