# PROJECT_STATUS.md — Humans, Apparently

**Last Updated**: `2026-12-06T06:10:00Z`  
**Active Episode**: `ep001_derinkuyu` (*The City Humans Built Beneath Their Own City*)  
**Current Pipeline State**: **V6 — THE PAPER ARCHIVE PROOF-OF-CONCEPT GATE — THREE 29.0s 1080p24 PREVIEWS (A: PAPER CUTOUT, B: SELECTIVE ENGRAVING, C: HYBRID EDITORIAL DIORAMA), MODULAR CHARACTER SHEETS & V6 vs. V5 BENCHMARKS PUBLISHED (`index.html` / `v6.html`) — AWAITING ARTISTIC DIRECTION SELECTION**

---

## 1. Completed Tasks in V6 — The Paper Archive Proof of Concept

- [x] **1. Original Non-Photorealistic Visual Identity (`src/paper_archive/`)**:
  - Replaced uncanny photorealistic 3D human animation with three distinct, handcrafted editorial directions built from deterministic local Python, SVG/Cairo (`cairosvg`), procedural rag-paper & copperplate textures (`NumPy`/`Pillow`), Blender 3D diorama staging, and `FFmpeg` (`$0.00` recurring visual/video API spend; zero stick figures, zero whiteboard animation, zero optical-flow interpolation):
    - **Direction A (`preview_v6_a_paper_cutout.mp4`)**: Textured multi-ply cotton-rag & dyed cardstock collage with 2px deckle-cut bevels, layered shadowbox drop-shadows, and brass joint rivets.
    - **Direction B (`preview_v6_b_engraving.mp4`)**: 19th-century archaeological copperplate etching (`TABULA V`) on aged ivory laid rag paper with iron-gall crosshatching and selective terracotta, ochre, and verdigris washes.
    - **Direction C (`preview_v6_c_hybrid_diorama.mp4` + `v6_paper_diorama_stage.blend`)**: Nocturnal verdigris-teal, terracotta & ochre mid-century retro editorial gouache illustration staged inside a miniature shadowbox theater (`DIORAMA CASE 05`) with halftone screens, screenprint offset, and stage spotlighting.
- [x] **2. Modular Adult-Editorial Historical Character System & Design Sheets**:
  - Built [`src/paper_archive/characters.py`](src/paper_archive/characters.py) featuring `1 : 3.55` head-to-body proportions, 4 interchangeable restrained comedy expressions (`deadpan_neutral`, `weary_side_eye`, `stoic_exertion`, `mild_disbelief`), 5 sculptural hand & prop modules, interchangeable Byzantine-Cappadocian outfits, and hierarchical 2D joint articulation.
  - Published `v6_character_sheet_lineup.png` (with pure-ink silhouette test) and `v6_character_sheet_modular_kit.png`.
- [x] **3. Three 29.0s (`696`-Frame) Native `1920×1080 @ 24 fps` Previews with Preserved Voice E**:
  - Synchronized identically to locked **Candidate E (*The Disappointed Machine*, `UBLHUGM5TXUP5zyPBpdS`)** Segment 05 narration (`-16.0 LUFS`, `0` new ElevenLabs credits used).
  - Demonstrates all 6 required elements: subterranean environment, distinctive human characters, rolling the ~500-kg circular stone door, museum-exhibit architectural cutaway (`55 m` shaft + `0.65 m` single-file bottleneck), `RECEPTION / KNOCK WITH ROCK` + peephole shutter + parcel-on-floor deadpan gag, and smooth 24 fps multi-plane parallax.
- [x] **4. Measured V6 vs. V5 Production Benchmarks & 5 / 7 / 10 / 12 / 15-Minute Projections**:
  - Recorded measured asset creation, 1080p24 compositing, FFmpeg muxing, CPU/RAM telemetry, and Blender 3D Cycles diorama stage timings in [`episodes/ep001_derinkuyu/review/v6_paper_archive_benchmark.json`](episodes/ep001_derinkuyu/review/v6_paper_archive_benchmark.json), clearly separated from extrapolated `5, 7, 10, 12, and 15-minute` estimates.

---

## 2. Preserved Prior Baselines (V1–V5)

- **Locked Permanent Narrator**: Candidate E (`UBLHUGM5TXUP5zyPBpdS`) + all 10 Episode 001 segments synthesized & cached (`7,820 / 15,000` pilot credits used; `0` additional TTS calls needed).
- **V5 Slow-Paced 24-Shot Animatic (`7m 15.9s`)**: Preserved at `review_portal/v5.html` and in [`episodes/ep001_derinkuyu/previews/animatic_ep001_v5.mp4`](episodes/ep001_derinkuyu/previews/animatic_ep001_v5.mp4).

---

## 3. Current Approval Gate

1. **Select Preferred Artistic Direction (`A`, `B`, or `C`)**: Review the three 29.0s 1080p24 previews, character design sheets, representative stills, and V6 vs. V5 production benchmarks at `https://kaganlove.github.io/humans-apparently-qa/` before rebuilding the complete Episode 001 documentary.
