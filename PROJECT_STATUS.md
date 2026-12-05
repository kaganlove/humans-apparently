# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T20:18:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **STAGE 2 ANIMATIC & EXPANDED NARRATOR AUDITIONS PUBLISHED (`v4.html`) — AWAITING VOICE SELECTION (A–E) & LOCAL WINDOWS NVIDIA GPU BENCHMARK**

---

## 1. Completed Stage 1 -> Stage 2 Tasks

- [x] **Recoverable Baselines Preserved**:
  - `baseline_v1/` (`45/100`), `baseline_v2/` (`71/100`), and `baseline_v3/` (`79/100` — stills, thumbnails, and `preview_v3_motion.mp4`) preserved on disk and SHA-256 catalogued in [`manifest.json`](review_portal/manifest.json).
- [x] **Targeted V4 Visual & Biomechanics Corrections (`v4.html`)**:
  - **Underground Chamber (`still_01_underground_chamber.png`)**: Eliminated medium-scale procedural mottling on volcanic tuff surfaces while strengthening localized directional adze/chisel scoring, fine pumice flecks, and Pointiness edge wear; preserved warm oil-lamp vs. cool air-shaft lighting contrast (`276.74s` @ `1920x1080`, `14 spp + OIDN`).
  - **Architectural Cutaway (`still_02_architectural_cutaway.png`)**: Added progressive tier-by-tier chamber illumination, animated muted-teal directional airflow chevrons & lateral vent branches (`~55 m` shaft), surface-isolated interior cistern well vs. `~85 m` max well depth, and 6 human-scale figures across chambers (`140.27s` @ `1920x1080`).
  - **Rolling Stone Door & Inhabitant (`still_03_inhabitant_stone_door.png` & `preview_v4_motion.mp4`)**: Added world-space planted-boot Leg IK (`0.00 mm` foot slip + rear heel push-off), natural knee flexion & forward hip/shoulder weight transfer, smooth root-blended wool tunic drape, and rim-parented Hand IK synchronized to exact physical stone rolling (`dx = R * dtheta_y`) along a heavy inertia ease curve (`270.63s` @ `1920x1080`).
- [x] **Full 10-Segment Low-Resolution Documentary Animatic (`animatic_ep001_v4.mp4`)**:
  - Rendered and assembled all **36 purposeful animated 3D shots** across all **10 segments** (`281.0s` / `4m 41s`, `144` native path-traced Cycles+OIDN 3D frames upscaled & blended to `960x540 @ 24 fps` with archival telemetry HUD, animated infographics, provisional 128 WPM subtitles, and `-26 LUFS` subterranean room tone), plus full 36-shot storyboard sheet (`storyboard_full_35shots.jpg`) and `provisional_subtitles.srt`.
- [x] **Expanded Narrator Auditions Configured (Candidates A–E)**:
  - Preserved **Candidates A, B, and C** untouched (`1,329` billed credits, `0` regeneration).
  - Configured **Candidate D (*The Reluctant Archivist*)** and **Candidate E (*The Disappointed Machine*)** in [`config/voice.yaml`](config/voice.yaml) and [`scripts/generate_audio.py`](scripts/generate_audio.py) using the exact expanded 9-paragraph audition script (`~1,252` est. credits total for 1 initial audition each; awaiting `ELEVENLABS_API_KEY` in VM).
- [x] **Section 7 Mandatory Production Performance Report (`production_benchmark.json`)**:
  - Upgraded [`scripts/benchmark_gpu.py`](scripts/benchmark_gpu.py) and [`scripts/run_windows_gpu.ps1`](scripts/run_windows_gpu.ps1) with live `nvidia-smi` GPU/VRAM utilization sampling, scene init vs. compile vs. steady-frame timing, `CYCLES (OPTIX)` vs. `BLENDER_EEVEE_NEXT` comparison, **5, 10, 12, and 15-minute** documentary projections, and **8h / 12h / 24h daily availability** weekly capacity. Unavailable local GPU and internal Antigravity quota metrics are explicitly marked `"unavailable"` (zero fabricated values).

---

## 2. Pending Human Actions Before Final Narration & 1080p Production Render

1. **Provide `ELEVENLABS_API_KEY` via Secure Credential Card**: Enables 1-shot Voice Design synthesis of **Candidates D & E** (`~1,252` credits) without touching Candidates A–C.
2. **Execute Local Windows NVIDIA GPU Benchmark**: Run `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` on the local NVIDIA desktop to populate measured OptiX vs. Eevee hardware numbers in `production_benchmark.json`.
3. **Approve Final Narrator Voice (A, B, C, D, or E) & Full Animatic (Approval Gate 2)**: Required before synthesizing full episode narration or rendering full-resolution 1080p sequences.
