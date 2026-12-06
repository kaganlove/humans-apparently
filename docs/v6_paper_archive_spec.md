# V6 — The Paper Archive: Visual & Technical Production Specification

## 1. Artistic Direction Overview
**The Paper Archive** replaces photorealistic 3D human meshes with a handcrafted adult-editorial visual identity combining layered rag-paper cutouts, historical copperplate/woodcut engravings, retro mid-century gouache editorial illustration, and multi-plane miniature shadowbox environments.

### Non-Negotiable Production Rules
- **Zero stick figures** and **zero whiteboard drawing hands**.
- **Zero mannequin-like 3D humans**.
- **Zero optical-flow frame interpolation** — all output frames render natively at `1920×1080 @ 24 fps` via deterministic keyframe curves.
- **Zero additional paid subscriptions or generation APIs** — 100% open-source local `Python`, `CairoSVG`, `Pillow`, `NumPy`, `Blender`, and `FFmpeg`.
- **Preserved Locked Narrator**: Candidate E (*The Disappointed Machine*, `UBLHUGM5TXUP5zyPBpdS`, `-16.0 LUFS`).

---

## 2. Master Palette (`src/paper_archive/palette.py`)
| Family | Primary Hex | Shadow / Deep | Highlight / Accent | Role |
| :--- | :--- | :--- | :--- | :--- |
| **Parchment** | `#E2D3BA` | `#B8A282` | `#F4ECDD` | Rag paper stock, carved volcanic tuff, specimen cards |
| **Charcoal** | `#181B1E` | `#22262B` | `#434B55` | Iron-gall ink contours, crosshatching, deep cavern shadow |
| **Deep Teal** | `#1D4B52` | `#132E32` | `#4C8C93` | Subterranean depth planes, ventilation airflow, travel cloaks |
| **Terracotta** | `#B34D34` | `#8F3925` | `#CC694E` | Byzantine *chlamys* cloaks, Cappadocian amphorae, wax seals |
| **Muted Ochre** | `#C89648` | `#A17534` | `#F2D596` | Bronze oil-lamp glow, woven garment borders, brass calipers |

---

## 3. Modular Character Architecture (`src/paper_archive/characters.py`)
- **Proportion Standard**: `1 : 3.55` oversized expressive head-to-body ratio with prominent Anatolian profile silhouettes verified via pure-ink silhouette tests.
- **Interchangeable Modules**:
  - **Outfits**: `keeper_terracotta`, `courier_ochre_slate`, `provisioner_teal`, `scholar_charcoal`
  - **Facial Expressions (4)**: `deadpan_neutral`, `weary_side_eye`, `stoic_exertion`, `mild_disbelief`
  - **Hand & Prop Modules (5)**: `brace_push`, `lantern_grip` (+ bronze oil lamp), `parcel_hold` (+ twine & wax-sealed parcel), `caliper_point` (+ brass dividers), `relaxed_hang` (+ terracotta cup)
- **Hierarchical Joint Topology**:
  - `pelvis_root (x, y)` → `torso (lean, cloak_flare)` → `head (tilt, expression, hat)`
  - `shoulder_front/back` → `elbow_front/back` → `wrist (hand_pose, prop)`
  - `hip_front/back` → `knee_front/back` → `boot`

---

## 4. Candidate Production Styles
1. **Direction A — Textured Paper-Cutout (`style_mode="cutout"`)**: Multi-ply cotton-rag & dyed cardstock cutouts with `2px` deckle-cut bevels, layered shadowbox drop shadows, and brass joint brads.
2. **Direction B — Historical Engraving with Selective Color (`style_mode="engraving"`)**: Monochrome iron-gall copperplate crosshatching on ivory rag paper (`TABULA V`) with selective terracotta, ochre, and verdigris spot washes.
3. **Direction C — Hybrid Paper Diorama & Retro Editorial Illustration (`style_mode="diorama"` + `blender_diorama.py`)**: Nocturnal teal/terracotta/ochre gouache illustration with Ben-Day halftone screens, screenprint color-plate misregistration, diagonal stage spotlighting, and optional `.blend` 3D shadowbox staging (`v6_paper_diorama_stage.blend`).
