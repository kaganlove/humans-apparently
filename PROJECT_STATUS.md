# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T07:21:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE 1 — AWAITING ELEVENLABS BROWSER AUTH, GITHUB CONNECTION & SEGMENT 07 SIGN-OFF**

---

## 1. Completed Infrastructure & Stage 1 Work (Preserved, Zero Redundant Regeneration)

- [x] **Stage 0 & Stage 1 Visual Assets Preserved**:
  - `still_01_underground_chamber.png`, `still_02_architectural_cutaway.png`, `still_03_inhabitant_stone_door.png` (`1920×1080` Cycles) + `thumbnail_a/b/c.jpg` (`1280×720` text & clean) + `.blend` files preserved untouched.
- [x] **Local NVIDIA GPU Execution & Benchmark Harness**:
  - Added [`scripts/benchmark_gpu.py`](scripts/benchmark_gpu.py), [`scripts/sync_local_gpu.py`](scripts/sync_local_gpu.py), and [`docs/local_gpu_execution.md`](docs/local_gpu_execution.md).
  - Measured Cloud 2-vCPU VM baseline in [`gpu_benchmark_report.json`](episodes/ep001_derinkuyu/review/gpu_benchmark_report.json):
    - `1920×1080` Cycles CPU (`9 spp`): `90.78 s/frame` -> `171.6 hrs` (`6,806` smart-cached 3D frames) / `238.3 hrs` (`9,450` naive frames).
    - `960×540` Eevee `llvmpipe` CPU (`16 spp`): `34.24 s/frame` -> `64.7 hrs`.
    - Ready for 1-command local desktop NVIDIA OptiX/CUDA measurement (`python3 scripts/sync_local_gpu.py --action benchmark --push`).
- [x] **Historical Refinement Prepared (`Segment 07` — `20,000` vs. `~2,000`)**:
  - Verified verbatim in `S10` (Prof. Davide Tanasi, *Architectural Digest*, 12 Oct 2026) and drafted concise revision + dry real-estate rounding joke in [`proposed_segment_07_revision.json`](episodes/ep001_derinkuyu/review/proposed_segment_07_revision.json) (`+11 words`, `+63 credits`, passes `pytest` anti-slop linter `7/7`). Apply upon approval via `.venv/bin/python scripts/production.py --apply-seg07-revision`.
- [x] **Permanent Mobile-Accessible QA Portal Ready**:
  - Upgraded [`scripts/build_review.py`](scripts/build_review.py) (playable + downloadable MP3/WAV voice cards, `-16 LUFS` telemetry, Segment 07 diff, GPU benchmark table, stills, thumbnails, source ledger) and added [`.github/workflows/deploy-review-portal.yml`](.github/workflows/deploy-review-portal.yml) with pre-deploy secret scanning.
- [x] **ElevenLabs British Narrator & Subscription Quota Guard**:
  - [`ElevenLabsManager`](src/audio/elevenlabs_client.py) now enforces existing subscription credits only (blocks overage), ranks deep/mature/dry British masculine voices automatically for Candidate A (`Priority`), B, and C, caches raw synthesis, and exports `-16.0 LUFS` `48 kHz` WAV + `128 kbps` mobile MP3.
