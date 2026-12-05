# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-05T16:08:30Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **APPROVAL GATE 1 — STAGE 1 VISUAL OVERHAUL (V2) PUBLISHED WITH CONTENT-HASHED ASSETS (`v2.html`)**

---

## 1. Completed Stage 1 Tasks

- [x] **Stage 1 Independent Creative Review — Visual Overhaul (v1 -> v2)**:
  - Studied Wikimedia Commons archival reference photographs of Derinkuyu's vaulted tuff chambers, trapezoidal rock-cut piers, recessed lamp niches, stepped single-file tunnels, and circular rolling stone doors.
  - **Still 01 (`still_01_underground_chamber.png`)**: Replaced box room, cylindrical pillars, and floating pink saucers with a sculpted double-vaulted volcanic tuff cavern shell, trapezoidal flaring in-situ rock piers, recessed soot-stained oil-lamp niches, carved wine-pressing vat & spouted basin, wheel-ribbed two-handled terracotta pithoi, and receding horseshoe-arched staircases.
  - **Still 02 (`still_02_architectural_cutaway.png`)**: Replaced stacked flat shelves with an illustrative museum cutaway of 14 staggered barrel/domed chambers, cruciform church ribs, diagonal stepped passages, Cappadocian cut-stone courtyard village, and basalt-capped fairy chimneys, with mobile-legible depth callouts (`0 m`, `~18 m`, `~45 m` occupied chambers, `~55 m` ventilation shaft, `~85 m` max well depth) and explicit non-survey disclaimer.
  - **Still 03 (`still_03_inhabitant_stone_door.png`)**: Replaced wooden ball-jointed mannequin with a rigged CC0 anatomical human inhabitant (`MakeHuman CC0 1.0 Universal`, documented in [`asset_licenses.json`](assets/licenses/asset_licenses.json)) with 37 deform bones, Blender IK hand placement, woven hooded cowl, sculpted back mantle cloak, leather belt, pleated tunic, and grounded leather-wrapped boots bracing against a chiseled 500 kg circular rolling stone door across a horseshoe-arched stepped tunnel.
  - **Cycles + OpenImageDenoise Rendering Quality**: Installed official Blender `4.2.3 LTS` with Intel OpenImageDenoise (`OPENIMAGEDENOISE`, `RGB_ALBEDO_NORMAL`, `ACCURATE`) and AgX color management, eliminating sampling grain (`524.04s`, `152.38s`, `464.28s` @ `1920x1080`, `18 spp + OIDN` on 2-vCPU Cloud VM; `380.23 s/frame` avg).
  - **Thumbnails Rebuilt (`1280x720`)**: Rebuilt Candidates A, B, and C (with & without text), prioritizing Candidate A's edge-to-edge contrast between the sunlit surface settlement and luminous amber subterranean network.
  - **Before & After Comparisons + Manifest-Driven QA Portal**: Preserved v1 baselines under `episodes/ep001_derinkuyu/previews/baseline_v1/` and `review_portal/assets/before_*`; eliminated stale hardcoded portal values so [`build_review.py`](scripts/build_review.py) derives `5,139` script chars (`6,468 / 15,000` credits), `6,911 Active 3D Frames`, and `23 Classified Claims` directly from authoritative JSON manifests.
- [x] **Preserved Stage 1 Assets & Infrastructure (Zero Redundant Regeneration)**:
  - **Three Original British Voice Design Candidates Preserved Untouched**: Candidate A (`-16.07 LUFS` / `-2.62 dBTP`, `29.49 s`), Candidate B (`-16.07 LUFS` / `-2.71 dBTP`, `31.35 s`), Candidate C (`-16.04 LUFS` / `-2.76 dBTP`, `31.39 s`); ElevenLabs spend unchanged at **`1,329` credits** (`13,671 / 15,000` remaining under pilot cap).
  - **Narration, Historical Ledger & Automated QA Preserved**: `730` words, `5,139` chars across 10 segments; `23` classified claims across `12` sources; `0` critical/major/minor QA findings; `7/7` `pytest` checks passing.

---

## 2. Pending Human Review at Approval Gate 1

1. **Inspect Live Before/After Visual Overhaul**: Review v1 vs. v2 1080p stills and 720p thumbnails at `https://kaganlove.github.io/humans-apparently-qa/`.
2. **Approve Visual Direction & Select Narrator Voice**: Confirm visual quality (`>= 85/100` target) and select **Candidate A (Preferred)**, **B**, or **C**.
3. **Run Local Windows NVIDIA OptiX Benchmark (Optional/Recommended Before Stage 3–4)**: Execute `.\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push` to record local GPU frame times before full documentary rendering.
