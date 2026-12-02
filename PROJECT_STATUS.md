# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-02T21:29:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **STAGE 1 COMPLETE — PAUSED AT APPROVAL GATE 1**

---

## 1. Completed Phases

- [x] **Stage 0 — Setup & Preflight**
  - Isolated `.venv` (`Python 3.12.16`), `Blender 4.0.2`, `FFmpeg 6.1.1`, `IBM Plex Sans/Mono` verified via `scripts/doctor.py --smoke-test` (`logs/smoke_test_cycles.png`, `2.30s`).
  - Hardware profile: 2 vCPU Linux VM (`Ubuntu 24.04.5 LTS`), `84.1 GB` free disk, CPU Cycles (`GPU/CUDA/OptiX` absent; automatic CPU Cycles scaling + `FFmpeg nlmeans` spatial denoising active).
  - Automated unit test suite (`pytest`): **6/6 passed** (`tests/test_pipeline.py`).
  - Historical source preflight: **11 live sources validated** (`S01–S07`, `S09–S12`, including BBC Travel folklore citation `S11` by Geena Truman, 11 Aug 2022, and specialist commentary by Prof. Davide Tanasi in `S10` and Prof. Andrea De Giorgi in `S11`). Candidate `S08` (`dosyalar.nevsehir.edu.tr`) was unreachable (`ConnectError`) and excluded from active claims and public metadata.
  - All **23 required claim classifications** mapped in `episodes/ep001_derinkuyu/fact_check.json` with **0 blocking issues**.
- [x] **Stage 1 — Visual Look-Dev, Thumbnails & Dry-Run Voice Audition Package**
  - Rendered 3 representative `1920×1080` Cycles stills (`still_01_underground_chamber.png`, `still_02_architectural_cutaway.png`, `still_03_inhabitant_stone_door.png`).
  - Generated 3 `1280×720` thumbnail candidates (`thumbnail_a.jpg`, `thumbnail_b.jpg`, `thumbnail_c.jpg` + clean textless variants).
  - Saved reusable `.blend` scenes (`stage1_chamber.blend`, `stage1_cutaway.blend`, `stage1_stone_door.blend`).
  - Built local review portal (`review_portal/index.html`) and ran `scripts/run_qa.py --stage 1` (**0 critical, 0 major, 0 minor, 1 informational**).

---

## 2. Pending Human Decisions (Approval Gate 1)

1. **ElevenLabs Credential Configuration**:
   - `ELEVENLABS_API_KEY` is not yet present in `/home/antigravity/humans-apparently/.env`.
   - Once added (Starter plan `$6/mo` includes Commercial License + `30,000` credits/mo), run:
     ```bash
     .venv/bin/python scripts/generate_audio.py --mode validate
     .venv/bin/python scripts/generate_audio.py --mode audition --episode ep001_derinkuyu
     ```
2. **Voice Candidate Selection**:
   - Approve **Candidate A (Recommended — Deep, scholarly, markedly dry)**, **Candidate B**, or **Candidate C** after listening to the `-16 LUFS` normalized samples.
3. **Visual Look-Dev Sign-Off**:
   - Confirm art direction across Stills 01–03 and Thumbnail Candidates A–C before unlocking Stage 2 (Full Narration) and Stage 3 (Full Animatic).

---

## 3. Cumulative Resource & Cost Ledger (Measured vs. Estimated)

| Metric | Value | Basis |
|---|---|---|
| Antigravity Agent Sessions | `1` session | Proxy count (exact platform token meter not exposed) |
| Paid External API Requests | `0` requests (`$0.00`) | Measured (`cache/audio/manifest.json`) |
| Queued Voice Audition Cost (3 × 443 chars) | `1,329` credits (`~$0.11` API eq.) | Exact character count on `eleven_multilingual_v2` |
| Queued Full Episode Narration (10 segs, 715 words) | `5,044` credits (`~$0.40` API eq.) | Exact character count (`5,044` chars) |
| Total Baseline Pilot Credit Usage | `6,373 / 15,000` credits (`42.5%` of cap) | Leaves `8,627` credits contingency |
| Estimated Future 12-Min Episode Recurring Voice Cost | `~11,500–13,000` credits (`~$0.92–$1.04` API eq., or `<50%` of $6 Starter plan) | Extrapolated at 130 WPM (`~1,560` words) |
| Local Smoke Test Render Time | `2.30 s` | Measured (`160×90` Cycles) |
| Stage 1 Stills Render Time (3 × `1920×1080`) | `206.32 s` (`90.8s` + `24.0s` + `91.5s`) | Measured (`episodes/ep001_derinkuyu/review/production_metrics.json`) |
