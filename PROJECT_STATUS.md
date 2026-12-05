# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T23:02:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE 2 — CANDIDATE E LOCKED PERMANENTLY & V5 SLOW-PACED 24-SHOT ANIMATIC (`7m 15.9s`, `-16.37 LUFS`) PUBLISHED (`v5.html`) — AWAITING APPROVAL BEFORE 1080p FINAL RENDER**

---

## 1. Completed Tasks in V5 Cinematic Pacing & Narrator Lock Revision

- [x] **1. Permanent Channel Narrator Locked (`Candidate E — The Disappointed Machine`)**:
  - Locked **Candidate E (`voice_id: UBLHUGM5TXUP5zyPBpdS`, `eleven_multilingual_v2`, `stability: 0.94, similarity_boost: 0.84, style: 0.0, use_speaker_boost: false, speed: 0.88`)** permanently in [`config/voice.yaml`](config/voice.yaml) and enforced non-fallback verification in [`scripts/generate_audio.py`](scripts/generate_audio.py).
  - Preserved all 5 existing auditions (`audition_A`–`audition_E`, `2,681` credits) with zero regeneration.
  - Synthesized and content-addressed cached all 10 Episode 001 narration segments (`seg_01.wav`–`seg_10.wav`, `5,139` credits, `25.09s` synthesis elapsed). Total pilot credit spend: **`7,820 / 15,000` credits** (`0` additional TTS calls required).
- [x] **2. Authoritative ~7m 16s Timeline & Consolidated 24-Shot Cinematic Pacing**:
  - Built [`scripts/build_v5_narration_and_timeline.py`](scripts/build_v5_narration_and_timeline.py) expanding naturally from V4's rushed `281.0s` (`4m 41s`, `36` cuts) to **`435.891s` (`7m 15.9s`, `24` consolidated shots)** synchronized to Candidate E's WAVs and mastered with `-42 dBFS` subterranean room tone to **`-16.37 LUFS` / `-2.08 dBTP`**.
  - **Shot Duration Expansion (`2.33x` mean)**: Min `10.40s`, Median `17.68s`, Mean `18.16s`, Max `25.55s` (vs. V4 mean `7.81s`).
  - **Camera Speed & Stationary Holds (`-68.9%` speed)**: Reduced mean camera velocity from `0.434 m/s` to **`0.135 m/s`** with `2.6–3.2s` stationary orientation lead-in holds, cosine ease-in/ease-out, and `2.6–6.2s` stationary post-move / punchline holds.
  - **Educational & Comedic Timing**:
    - Opening Shot `1A` holds on the sunlit Cappadocian village (`0–10.3s`) and smoothly descends past the foundations (`10.3–16.0s`) to unveil the glowing 5-tier underground city within the 10–15s opening retention window.
    - Segment 07 (`7B`) holds the `20,000` popular claim bar alongside Davide Tanasi's `~2,000` room-count bar (`10×` discrepancy) **100% stationary for `>10.2s` BEFORE** the real-estate rounding-error punchline.
    - Eliminated `100%` of the persistent top telemetry HUD bar (`~82%` overall archive UI chrome reduction; `15/24` shots are pure full-bleed cinema) and added a mild shadow-toe readability curve on dark cavern interiors.
- [x] **3. Section 9 GPU Benchmark & Recalculated 5 / 7 / 10 / 12 / 15-Minute Hybrid Workload Projections**:
  - Updated [`src/editing/hybrid_pipeline.py`](src/editing/hybrid_pipeline.py) and [`scripts/benchmark_gpu.py`](scripts/benchmark_gpu.py) for **5, 7, 10, 12, and 15-minute** documentaries (`~84%` fewer 3D frames required vs. naive all-frame path tracing).
  - Local Windows NVIDIA desktop benchmark remains honestly marked `unavailable_pending_local_windows_gpu_execution` (cloud CPU benchmarks remain halted); Antigravity host quota marked `unavailable_not_exposed_inside_vm_environment`.
- [x] **4. Deterministic QA & Automated Tests**: `0` critical, `0` major, `0` minor, `0` informational findings (`8/8` `pytest` passing).

---

## 2. Pending Human Approval Gate 2 (Before Full-Resolution 1080p Final Render)

1. **Review Complete V5 Animatic & Candidate E Sync (`7m 15.9s`)**: Inspect `https://kaganlove.github.io/humans-apparently-qa/v5.html` and confirm Approval Gate 2 (`stage_3_animatic -> true`) before launching the full-resolution 1080p production render.
2. **Optional Local Windows NVIDIA Desktop Benchmark**: Pull `main` and execute `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` on your local Windows NVIDIA desktop to populate measured multi-frame OptiX, Eevee, and VRAM metrics.
