# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T20:59:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE — ALL 5 NARRATOR AUDITIONS (A–E) LIVE & V4 PRODUCTION BASELINE (`83/100`) PRESERVED (`v4.html`) — AWAITING VOICE SELECTION & LOCAL WINDOWS NVIDIA GPU BENCHMARK**

---

## 1. Completed Tasks Following V4 Independent Review (`83/100`)

- [x] **Priority 1 — Narrator Candidates D & E Synthesized & Published (`0` Regeneration of A–C)**:
  - Restored ElevenLabs authentication via gitignored local `.env` (`0600` permissions; secret scan verified `0` leaks).
  - Preserved **Candidates A, B, and C** untouched (`1,329` previously billed credits; `0` regenerated credits).
  - Designed and synthesized single initial auditions for **Candidate D (*The Reluctant Archivist*, `GVSJ7GnM2wv4d6XLQ4fa`, `60.56s`, `-16.24 LUFS`, `-1.17 dBTP`, `676` credits)** and **Candidate E (*The Disappointed Machine*, `UBLHUGM5TXUP5zyPBpdS`, `52.94s`, `-16.36 LUFS`, `-2.98 dBTP`, `676` credits)**.
  - Total pilot credit spend to date: **`2,681 / 15,000` credits** (`5` total API requests; `5,139` estimated for locked 10-segment narration = `7,820 / 15,000` projected total).
  - All 5 playable + downloadable WAV/MP3 auditions (`audition_A`–`audition_E`) published to `https://kaganlove.github.io/humans-apparently-qa/v4.html`.
- [x] **Priority 2 & Priority 4 — Multi-Frame Sequence GPU Benchmark & Hybrid Production Architecture**:
  - Halted redundant cloud CPU benchmarks in [`scripts/benchmark_gpu.py`](scripts/benchmark_gpu.py).
  - Upgraded [`scripts/benchmark_gpu.py`](scripts/benchmark_gpu.py) and [`scripts/run_windows_gpu.ps1`](scripts/run_windows_gpu.ps1) to benchmark **multi-frame 1080p animated sequences** across **Cycles OptiX** vs. **Blender Eevee Next** plus **Tier 3 `2880×1620` oversampled master pan-and-scan**, recording initialization overhead, steady-state frame times, peak VRAM, and Pure-Cycles vs. Hybrid **5, 10, 12, and 15-minute** projections on the local Windows NVIDIA desktop.
  - Defined [`src/editing/hybrid_pipeline.py`](src/editing/hybrid_pipeline.py) allocating all 36 shots across Tier 1 Cycles OptiX Hero (`16` shots), Tier 2 Eevee Next Architectural (`12` shots), and Tier 3 `2880×1620` Master Pan + 2D Vector Overlays (`8` shots), plus `9` narrator joke-sync anchors.
- [x] **Priority 3 — Storytelling, Cutaway Utilization, Prominent Airflow & Stone-Door Exertion**:
  - Preserved V4 (`83/100`) stills, `preview_v4_motion.mp4`, and the 36-shot `animatic_ep001_v4.mp4` in [`baseline_v4/`](episodes/ep001_derinkuyu/previews/baseline_v4).
  - Upgraded [`derinkuyu.py`](src/environments/derinkuyu.py), [`animatic_scenes.py`](src/environments/animatic_scenes.py), [`character.py`](src/assets/character.py), and [`materials.py`](src/assets/materials.py) with tighter ~82% cutaway screen utilization, brighter & larger vertical + lateral directional teal airflow chevrons, closer individual underground level views (`2C`, `4A`, `4B`, `4D`, `7A`), and two-phase high-exertion stone-door pushing biomechanics (`~33°` torso pitch, shoulder protraction, static-friction strain phase + `2.6 cm` rear heel drive with `0.00 mm` boot slip).
- [x] **Deterministic QA & Tests**: `0` critical, `0` major, `0` minor, `0` informational findings (`7/7` `pytest` passing).

---

## 2. Pending Human Approval Gate Before Full Narration & 1080p Render

1. **Select Approved Narrator Voice**: Listen to **Candidates A, B, C, D (*The Reluctant Archivist*), and E (*The Disappointed Machine*)** at `https://kaganlove.github.io/humans-apparently-qa/v4.html` and confirm the final narrator voice.
2. **Run Local Windows NVIDIA Desktop Multi-Frame & Hybrid Benchmark**:
   - Pull `main` and execute `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` on your Windows NVIDIA desktop to publish measured multi-frame OptiX, Eevee, VRAM, and Hybrid 5/10/12/15-minute production numbers.
