# Humans, Apparently — Permanent Channel Visual Style Guide (The Paper Archive)

**Status**: Approved Production Foundation (Supersedes Photorealistic 3D Human Workflow)  
**Baseline Visual Assessment**: `84/100` (Refined in V6.1 with micro-expression rigging, multi-scale camera framing, environmental layering, and mobile-first typography)

---

## 1. Core Aesthetic Philosophy
*Humans, Apparently* presents rigorous historical, archaeological, and engineering documentaries narrated by **The Archivist** (*Candidate E — The Disappointed Machine*): an ancient, hyper-competent intelligence quietly exhausted by human decision-making.

Visually, every episode looks like a **living archival monograph and multi-plane paper shadowbox**:
- **Tactile cotton-rag & laid-parchment stocks** with baked organic fiber tooth (`13–15` grain strength), `2 px` exposed cream cardstock bevels on lit upper-left edges, and soft directional cast shadows (`6–10 px` blur) separating depth planes.
- **Historical engraving & editorial ink linework** (`2.6–3.0 px` iron-gall `#181B1E` contours, copperplate diagonal hatching, geological rock strata, woven cloth textures).
- **Strict Anti-Slop Rules**:
  1. **Zero mannequin-like 3D human meshes.**
  2. **Zero stick figures or generic whiteboard doodle hands.**
  3. **Zero optical-flow frame interpolation** — every frame at `1920×1080 @ 24 fps` is deterministically rendered from mathematical keyframe curves.
  4. **Zero paid visual/video generation APIs.**

---

## 2. Permanent Channel Color Palette
All episodes draw from a disciplined five-family historical palette (`src/paper_archive/palette.py`), with 1–2 episode-specific mineral accents permitted when historically warranted:

| Color Family | Primary Hex | Shadow / Deep | Highlight / Wash | Canonical Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Parchment** | `#E2D3BA` | `#B8A282` / `#8F7B5E` | `#F4ECDD` / `#EDE2CE` | Laid paper stock, dressed limestone/tuff, callout specimen cards |
| **Charcoal** | `#181B1E` | `#22262B` | `#2F353D` / `#434B55` | Iron-gall ink outlines, deep subterranean vaults, boots, crosshatching |
| **Deep Teal** | `#1D4B52` | `#132E32` | `#2D6B73` / `#4C8C93` | Background depth planes, water/air shafts, secondary cloaks |
| **Terracotta** | `#B34D34` | `#8F3925` / `#6E2A1B` | `#CC694E` | Primary hero cloaks (*chlamys*), ceramics/amphorae, wax seals, focal callouts |
| **Muted Ochre** | `#C89648` | `#A17534` / `#7A5725` | `#DFB469` / `#F2D596` | Oil-lamp flames & radial glow, garment borders, brass instruments |

---

## 3. Character Design & Articulation Standards
- **Proportions**: `1 : 3.55` oversized expressive head-to-body ratio. Silhouettes must pass the **Pure-Ink Silhouette Test** (action, facing direction, headwear, and held prop immediately legible when filled solid `#181B1E`).
- **Facial Expressiveness (Micro-Acting)**:
  - Characters never mug or grimace theatrically. Humor comes from **subtle eyebrow angles (`brow_tilt`, `brow_raise`), pupil gaze tracking (`pupil_dx`, `pupil_dy`), heavy upper-eyelid blinks (`lid_drop`), slight head tilts (`head_tilt`), and postural weight shifts (`torso_lean`, `shoulder_offset`)**.
- **Physical Grounding & Contact Rules**:
  - Boots plant squarely on a consistent ground line (`0.0 px` vertical drift or foot slip during stationary contact).
  - Load-bearing actions (pushing stone doors, lifting amphorae, climbing) require visible forward torso pitch (`20°–35°`), bent drive/brace knees, and verified palm-to-surface contact.

---

## 4. Composition Variety & Camera Pacing Grammar
Every sequence alternates deliberately across **four canonical shot scales** to prevent flat staging:
1. **Establishing Wide (`zoom 1.00x–1.05x`)**: Multi-level environment context with 5 parallax planes (`L0` abyss backing → `L1` distant chambers → `L2` mid architecture → `L3` characters/props → `L4` foreground proscenium arch).
2. **Medium Action (`zoom 1.25x–1.36x`)**: Waist/full-figure framing emphasizing physical mechanics, hand contact, and posture changes.
3. **Architectural Cross-Section (`orthographic museum plate`)**: Cutaway diagram styled as a curated museum exhibit with animated functional indicators (e.g., descending `O₂` chevrons, bottleneck queues).
4. **Intimate Close-Up / Medium-Close (`zoom 1.42x–1.65x`)**: Focused on facial micro-expressions, spy-holes, plaques, and visual punchlines.

### Camera & Editing Pacing Rules
- **Decouple Camera Speed from Speech Rate**: Faster, more efficient narration (`140–155 WPM`) must **never** cause faster camera pans. Camera drift stays calm (`<= 12 px/s` in narrative shots, `<= 24 px/s` in wide diagram scans) with `1.4–2.5s` stationary orientation holds at the head and tail of shots.
- **Internal Storytelling Over Rapid Cutting**: Prefer multi-beat character posture, gaze, and prop changes inside a sustained composition over MTV-style cuts.

---

## 5. V7.1 Presentation De-Cluttering & Minimalist Typography
Over 65% of YouTube viewing occurs on mobile screens, and episodes must feel like **animated historical cinema**, never an instructional slide deck:
- **No Persistent Top Banners or Section Headers**: Never place persistent museum header bars across scenes or display written captions that repeat spoken narration. Use optional synchronized `.srt`/`.vtt` subtitles instead.
- **60 / 25 / 10 / 5 Editorial Mix**: Target ~`60%` character-driven storytelling, ~`25%` environmental storytelling, ~`10%` animated explanatory cutaways, and ~`5%` text-based information (`>= 75%` reduction in explanatory word count relative to V7).
- **Most Scenes Contain Zero Explanatory Text**: Reserve in-frame text strictly for diegetic signage (e.g., a carved `KNOCK` tag) or concise `2–5` word measurements, dates, and epistemic uncertainty qualifiers (`~55 m AIR SHAFT`, `20,000? [UNVERIFIED]`) rendered at mobile-legible scale (`>= 24 px` bold/mono on `1920×1080`) without paragraphs.

---

## 6. Permanent Channel Branding: Animated Dossier Intro & Stamped End-Screen Outro (V7.3+)
Implemented in `src/paper_archive/branding.py` and `assets/channel_branding/`:
- **Animated Archive Introduction (`~7–10s`)**:
  - A tactile laid-cardstock archival dossier opens on a dark engraved walnut desk (`#191D21`), revealing the `HUMANS, APPARENTLY` masthead, episode-specific illustrated specimen plates, and the `ARCHIVE ENTRY XXX · SUBJECT` index card before dissolving smoothly into the scene.
  - Zero spinning 3D logos, zero digital glitch effects, and zero loud theme music—only subtle cardstock/paper movement and quiet archival foley (`folder_open`, `page_slide`).
- **Illustrated Archive Outro & End-Screen (`~10–15s`)**:
  - The episode's dossier closes on the left third (`x = 84..740`), receives a restrained terracotta `[ ARCHIVED ]` hand-stamp (`archive_stamp` foley), keeps `ARCHIVE ENTRY XXX` and `HUMANS, APPARENTLY` visible, and leaves the right two-thirds (`x = 800..1836`) as an unobstructed laid-parchment mounting mat sized for YouTube end-screen video and subscribe elements.
