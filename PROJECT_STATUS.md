# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T17:37:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE 1 — STAGE 1 V3 VISUAL OVERHAUL & 11.7s MOTION PREVIEW PUBLISHED (`v3.html`)**

---

## 1. Completed Stage 1 Tasks

- [x] **Stage 1 V3 Visual & Performance Overhaul (Addressing 71/100 Independent Review -> Target >= 85/100)**:
  - **Recoverable Baselines Preserved**: Original V1 (`baseline_v1/`) and V2 (`baseline_v2/`) renders & thumbnails preserved on disk and SHA-256 catalogued in [`manifest.json`](review_portal/manifest.json).
  - **Still 01 (`still_01_underground_chamber.png`)**: Replaced uniform brown tuff with multi-mineral ochre + pale volcanic ash + basal floor darkening, added upward charcoal soot smoke stains above lamp niches, cool air-shaft staircase bounce contrasting warm oil lamps, feathered radial floor contact shadows, and an active rock-cut grape-pressing vat (`şirahane`) filled with dark must, catch basin, and leaning wooden mash paddle (`310.80s` @ `1920x1080`, `14 spp + OIDN` — **41% faster than V2's `524.04s`**).
  - **Still 02 (`still_02_architectural_cutaway.png`)**: Eliminated horizontal geological stripes in both geometry and shader; built irregular fractured volcanic bedrock, rectilinear excavated halls with pillars, mangers, benches, and rear arched doorways (replacing bubble ovals), added Cappadocian sky/mesa landscape context and terraced village courtyards, and enlarged high-contrast mobile depth callouts + survey disclaimer (`149.89s` @ `1920x1080`).
  - **Still 03 (`still_03_inhabitant_stone_door.png`)**: Upgraded to a low three-quarter `36mm` cinema composition; deepened forward lunging drive (`~28°` spine pitch, hooded face naturally shadowed), sculpted an asymmetric bronze-fibula-clasped slate-wool cloak hanging plumb under gravity, positioned both hands pressing squarely onto the chiseled basalt outer rim across a recessed floor track groove and glowing stepped tunnel crescent, and explicitly qualified the stone door weight as `~200–500 kg (UNVERIFIED RANGE)` (`294.44s` @ `1920x1080` — **37% faster than V2's `464.28s`**).
  - **Thumbnails Rebuilt + `160x90` Readability Verified**: Rebuilt Candidate A (`thumbnail_a.jpg`) as documentary key art with sunlit Cappadocian sky & terraced village above vs. dark fractured rock & glowing amber halls below, verified at `160x90` pixels (`thumbnail_a_160x90.jpg`).
  - **11.67s Representative Animation Preview (`preview_v3_motion.mp4`)**: Rendered `105` native path-traced Cycles+OIDN 3D frames across all 3 hero shots (Chamber dolly, Cutaway descent, and coordinated Inhabitant + Rolling Stone Door motion) paired with the preserved `-16 LUFS` Candidate A voice audition (`0` new TTS credits).
  - **Engine Comparison & Performance**: Optimized 2-node fast Bump + adaptive Cycles settings reduced average 1080p CPU render time by **34%** (`380.23s` -> `251.71s`); benchmarked `BLENDER_EEVEE_NEXT` vs. `CYCLES` and configured side-by-side `OPTIX` (`48 spp`) vs. `BLENDER_EEVEE_NEXT` (`16 spp`) benchmarking in [`benchmark_gpu.py`](scripts/benchmark_gpu.py).
- [x] **Preserved Stage 1 Assets & Infrastructure (Zero Redundant Regeneration)**:
  - Voice auditions (`audition_A/B/C`), narration (`730` words, `5,139` chars), historical ledger (`23` classified claims across `12` sources), and pilot credit spend (`1,329 / 15,000` spent; `6,468 / 15,000` planned total) preserved untouched (`0` QA defects; `7/7` `pytest` passing).

---

## 2. Pending Human Review at Approval Gate 1

1. **Inspect Live V3 QA Portal & V2-vs-V3 Comparisons**: Review `https://kaganlove.github.io/humans-apparently-qa/v3.html` (stills, `160x90` thumbnail proof, and `11.67s` motion preview).
2. **Approve Visual Direction & Final Narrator Voice**: Confirm V3 visual & motion approval (`>= 85/100`) and lock **Candidate A (Preferred)**, **B**, or **C** before full documentary rendering.
3. **Run Local Windows NVIDIA OptiX vs. Eevee Benchmark**: Execute `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` prior to full episode rendering.
