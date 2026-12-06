#!/usr/bin/env python3
"""Generate 3 brand-new Episode 001 YouTube thumbnails strictly in the approved V6.1 Paper Archive aesthetic
(1280x720 + clean + 160x90 mobile proof), completely replacing any abandoned 3D thumbnails."""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Dict, Tuple

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import episode_dir, save_json  # noqa: E402
from src.paper_archive.characters import (  # noqa: E402
    POSE_LIBRARY,
    CharacterPose,
    render_character_sprite,
    render_cutout_chicken,
)
from src.paper_archive.ep001_scenes import render_ep001_frame  # noqa: E402
from src.paper_archive.palette import PALETTE, hex_to_rgb, load_archive_font, svg_shared_defs  # noqa: E402
from src.paper_archive.scenes import _stylize_env_layer  # noqa: E402
from src.paper_archive.textures import build_vignette_mask, svg_to_rgba  # noqa: E402

THUMB_W, THUMB_H = 1280, 720


def _draw_thumb_headline_badge(
    img: Image.Image,
    line1: str,
    line2: str,
    pos: Tuple[int, int],
    box_w: int,
    accent_hex: str,
) -> Image.Image:
    """Crisp museum-editorial high-contrast thumbnail headline readable even at 160x90 mobile scale."""
    out = img.copy()
    d = ImageDraw.Draw(out, "RGBA")
    x0, y0 = pos
    ink = hex_to_rgb(PALETTE["charcoal_ink"])
    ivory = hex_to_rgb(PALETTE["parchment_ivory"])
    acc = hex_to_rgb(accent_hex)

    f1 = load_archive_font("sans_bold", 64)
    f2 = load_archive_font("sans_bold", 58)

    d.rounded_rectangle([x0 + 7, y0 + 8, x0 + box_w + 7, y0 + 188 + 8], radius=10, fill=(14, 17, 20, 165))
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + 188], radius=10, fill=(*ivory, 250), outline=ink, width=5)
    d.rectangle([x0 + 10, y0 + 10, x0 + 24, y0 + 178], fill=acc)
    d.text((x0 + 40, y0 + 16), line1, fill=ink, font=f1)
    d.text((x0 + 40, y0 + 96), line2, fill=acc, font=f2)
    return out


def _build_thumb_a_cross_section() -> Tuple[Image.Image, Image.Image]:
    """Option A: Dramatic Paper Archive Cross-Section Beneath a Sunlit Cappadocian House ('A CITY BENEATH')."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{THUMB_W}" height="{THUMB_H}" viewBox="0 0 {THUMB_W} {THUMB_H}">
      {svg_shared_defs("cutout")}
      <!-- Warm Parchment Sky Strip -->
      <rect width="{THUMB_W}" height="185" fill="{PALETTE['parchment_ivory']}"/>
      <circle cx="1110" cy="82" r="54" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.5"/>
      <!-- Fairy chimneys & Cappadocian Village House -->
      <polygon points="620,185 645,55 675,55 702,185" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="2.8"/>
      <polygon points="632,60 660,28 688,60" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.5"/>
      <rect x="780" y="72" width="245" height="113" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <polygon points="765,72 902,22 1040,72" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="3.0"/>
      <rect x="832" y="106" width="44" height="46" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>
      <rect x="928" y="106" width="44" height="46" fill="{PALETTE['ochre_glow']}" stroke="{ink}" stroke-width="2.4"/>

      <!-- Deep Subterranean Cutaway Bedrock -->
      <rect x="0" y="185" width="{THUMB_W}" height="535" fill="{PALETTE['charcoal_deep']}"/>
      <rect x="0" y="185" width="{THUMB_W}" height="535" fill="url(#tuff_strata)" opacity="0.55"/>
      <rect x="0" y="178" width="{THUMB_W}" height="16" fill="{PALETTE['ochre_umber']}" stroke="{ink}" stroke-width="3.0"/>

      <!-- Vertical Teal Ventilation Shaft + Glowing Layered Chambers on Right Half -->
      <rect x="882" y="185" width="48" height="505" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- Tier 1 -->
      <path d="M 560 345 V 255 C 560 215, 845 215, 845 255 V 345 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <circle cx="702" cy="285" r="95" fill="url(#lamp_glow)"/>
      <path d="M 965 345 V 255 C 965 215, 1225 215, 1225 255 V 345 Z" fill="{PALETTE['parchment_light']}" stroke="{ink}" stroke-width="3.2"/>
      <!-- Tier 2 -->
      <path d="M 480 515 V 410 C 480 370, 855 370, 855 410 V 515 Z" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="668" cy="445" r="120" fill="url(#lamp_glow)"/>
      <circle cx="822" cy="462" r="48" fill="{PALETTE['parchment_base']}" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="822" cy="462" r="10" fill="{ink}"/>
      <path d="M 955 515 V 410 C 955 370, 1240 370, 1240 410 V 515 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.2"/>
      <ellipse cx="1120" cy="482" rx="20" ry="32" fill="{PALETTE['terracotta_base']}" stroke="{ink}" stroke-width="2.4"/>
      <ellipse cx="1168" cy="482" rx="20" ry="32" fill="{PALETTE['terracotta_deep']}" stroke="{ink}" stroke-width="2.4"/>
      <!-- Tier 3 -->
      <path d="M 595 685 V 575 C 595 535, 1190 535, 1190 575 V 685 Z" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="3.4"/>
      <circle cx="905" cy="615" r="150" fill="url(#lamp_glow)"/>
    </svg>"""
    clean = _stylize_env_layer(svg_to_rgba(svg, THUMB_W, THUMB_H), "cutout", seed=1101, cast_shadow=False)
    kspr = render_character_sprite(POSE_LIBRARY["idle_lantern"], style_mode="cutout", height_px=240)
    clean.alpha_composite(kspr, (580, 515 - int(240 * 0.905)))
    clean.alpha_composite(build_vignette_mask(THUMB_W, THUMB_H, strength=0.28, tint_hex="#14181C"))
    badged = _draw_thumb_headline_badge(clean, "A CITY", "BENEATH", (44, 245), 445, PALETTE["terracotta_base"])
    return clean.convert("RGB"), badged.convert("RGB")


def _build_thumb_b_stone_door() -> Tuple[Image.Image, Image.Image]:
    """Option B: Expressive Paper Archive Keeper Heaving the Giant Circular Stone Door ('SEALED IN STONE')."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{THUMB_W}" height="{THUMB_H}" viewBox="0 0 {THUMB_W} {THUMB_H}">
      {svg_shared_defs("cutout")}
      <rect width="{THUMB_W}" height="{THUMB_H}" fill="{PALETTE['teal_deep']}"/>
      <rect width="{THUMB_W}" height="{THUMB_H}" fill="url(#tuff_strata)" opacity="0.52"/>
      <!-- Massive Carved Archway & Giant Circular Millstone Door -->
      <path d="M 540 650 V 260 C 540 90, 1080 90, 1080 260 V 650 Z" fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.5"/>
      <circle cx="810" cy="405" r="245" fill="{PALETTE['parchment_ivory']}" stroke="{ink}" stroke-width="5.0"/>
      <circle cx="810" cy="405" r="185" fill="none" stroke="{ink}" stroke-width="2.6" stroke-dasharray="22 14"/>
      <circle cx="810" cy="405" r="42" fill="{PALETTE['charcoal_ink']}" stroke="{ink}" stroke-width="4.0"/>
      <circle cx="1050" cy="340" r="260" fill="url(#lamp_glow)"/>
      <rect x="0" y="645" width="{THUMB_W}" height="75" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.6"/>
    </svg>"""
    clean = _stylize_env_layer(svg_to_rgba(svg, THUMB_W, THUMB_H), "cutout", seed=1102, cast_shadow=False)
    kp = CharacterPose(**{**POSE_LIBRARY["heave_roll_drive"].__dict__, "facing": -1})
    kspr = render_character_sprite(kp, style_mode="cutout", height_px=540)
    clean.alpha_composite(kspr, (943, 648 - int(540 * 0.905)))
    clean.alpha_composite(build_vignette_mask(THUMB_W, THUMB_H, strength=0.30, tint_hex="#101518"))
    badged = _draw_thumb_headline_badge(clean, "SEALED", "IN STONE", (46, 52), 465, PALETTE["teal_deep"])
    return clean.convert("RGB"), badged.convert("RGB")


def _build_thumb_c_basement_wall() -> Tuple[Image.Image, Image.Image]:
    """Option C: 1963 Homeowner Peering With Lantern Past Cutout Hen Into Hidden Stairs ('BEHIND THE WALL')."""
    ink = PALETTE["charcoal_ink"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{THUMB_W}" height="{THUMB_H}" viewBox="0 0 {THUMB_W} {THUMB_H}">
      {svg_shared_defs("cutout")}
      <rect width="{THUMB_W}" height="{THUMB_H}" fill="{PALETTE['charcoal_deep']}"/>
      <!-- Left Breached Plaster Wall | Right Glowing Subterranean Staircase -->
      <polygon points="0,0 590,0 520,240 610,430 535,645 0,645" fill="{PALETTE['parchment_warm']}" stroke="{ink}" stroke-width="4.5"/>
      <polygon points="560,340 1280,95 1280,665 560,515" fill="{PALETTE['ochre_glow']}" opacity="0.28"/>
      <!-- Glowing subterranean arches & stairs -->
      <path d="M 790 645 V 270 C 790 145, 1185 145, 1185 270 V 645 Z" fill="{PALETTE['teal_deep']}" stroke="{ink}" stroke-width="3.6"/>
      <circle cx="990" cy="420" r="210" fill="url(#lamp_glow)"/>
      {"".join(f'<rect x="{640 + s * 88}" y="{520 + s * 24}" width="115" height="28" fill="{PALETTE["parchment_ivory"]}" stroke="{ink}" stroke-width="2.8"/>' for s in range(6))}
      <rect x="0" y="645" width="{THUMB_W}" height="75" fill="{PALETTE['parchment_dark']}" stroke="{ink}" stroke-width="3.6"/>
    </svg>"""
    clean = _stylize_env_layer(svg_to_rgba(svg, THUMB_W, THUMB_H), "cutout", seed=1103, cast_shadow=False)
    vp = CharacterPose(
        outfit="villager_1963", expression="mild_disbelief", hand_front="lantern_grip", prop_front="lantern",
        facing=1, torso_lean=10.0, sh_front=-50.0, el_front=-28.0, brow_raise=4.5,
    )
    vspr = render_character_sprite(vp, style_mode="cutout", height_px=520)
    clean.alpha_composite(vspr, (265, 648 - int(520 * 0.905)))
    hen = render_cutout_chicken(facing=1, stride=0, peck=0, height_px=150)
    clean.alpha_composite(hen, (835, 568 - int(150 * 0.88)))
    clean.alpha_composite(build_vignette_mask(THUMB_W, THUMB_H, strength=0.28, tint_hex="#12161A"))
    badged = _draw_thumb_headline_badge(clean, "BEHIND", "THE WALL", (42, 46), 460, PALETTE["terracotta_deep"])
    return clean.convert("RGB"), badged.convert("RGB")


def build_all_v7_thumbnails_and_sample_stills(episode_id: str = "ep001_derinkuyu") -> Dict[str, str]:
    t0 = time.perf_counter()
    ep_path = episode_dir(episode_id)
    exp_dir = ep_path / "exports"
    rev_dir = ep_path / "review" / "v7_stills"
    exp_dir.mkdir(parents=True, exist_ok=True)
    rev_dir.mkdir(parents=True, exist_ok=True)

    builders = [
        ("a", "Paper Archive Vertical City Cutaway ('A CITY BENEATH')", _build_thumb_a_cross_section),
        ("b", "Paper Archive Keeper & Circular Stone Door ('SEALED IN STONE')", _build_thumb_b_stone_door),
        ("c", "1963 Breached Basement Wall & Subterranean Stairs ('BEHIND THE WALL')", _build_thumb_c_basement_wall),
    ]

    manifest_entries = []
    for key, desc, fn in builders:
        clean_rgb, badged_rgb = fn()
        p_main = exp_dir / f"thumbnail_{key}.jpg"
        p_v7 = exp_dir / f"thumbnail_v7_{key}.jpg"
        p_clean = exp_dir / f"thumbnail_{key}_clean.jpg"
        p_160 = exp_dir / f"thumbnail_{key}_160x90.jpg"

        badged_rgb.save(p_main, "JPEG", quality=93, subsampling=0)
        badged_rgb.save(p_v7, "JPEG", quality=93, subsampling=0)
        clean_rgb.save(p_clean, "JPEG", quality=93, subsampling=0)
        badged_rgb.resize((160, 90), Image.Resampling.LANCZOS).save(p_160, "JPEG", quality=90)
        manifest_entries.append({
            "option": key.upper(),
            "style": "V6.1 Paper Archive (100% Illustrated Cutout — Zero 3D Reuse)",
            "description": desc,
            "file_1280x720": f"episodes/{episode_id}/exports/thumbnail_{key}.jpg",
            "file_clean": f"episodes/{episode_id}/exports/thumbnail_{key}_clean.jpg",
            "file_mobile_160x90": f"episodes/{episode_id}/exports/thumbnail_{key}_160x90.jpg",
        })

    # Render 8 representative 1080p stills across varied new scenes for visual inspection before full encode!
    from src.paper_archive.ep001_scenes import load_ep001_timeline
    tl = load_ep001_timeline()
    shot_map = {sh["shot_id"]: sh for sh in tl["shots"]}
    sample_specs = [
        ("01A", 0.18, "still_v7_01a_surface_village.png"),
        ("01A", 0.85, "still_v7_01a_subterranean_descent.png"),
        ("01C", 0.65, "still_v7_01c_scale_and_window_gag.png"),
        ("02A", 0.55, "still_v7_02a_tuff_excavation.png"),
        ("03A", 0.50, "still_v7_03a_retreat_with_goat.png"),
        ("05C", 0.60, "still_v7_05c_verified_corridor_cutaway.png"),
        ("06B", 0.65, "still_v7_06b_winery_priorities.png"),
        ("07A", 0.75, "still_v7_07a_capacity_comparison.png"),
        ("08A", 0.45, "still_v7_08a_1963_chickens_qualified.png"),
        ("09B", 0.60, "still_v7_09b_modern_tourists_stooping.png"),
    ]
    stills_out = []
    for sid, frac, fname in sample_specs:
        sh = shot_map[sid]
        f_idx = sh["start_frame"] + int(round((sh["frame_count"] - 1) * frac))
        im = render_ep001_frame(f_idx)
        dst = rev_dir / fname
        im.save(dst, "PNG", optimize=True)
        stills_out.append(str(dst))

    elapsed = round(time.perf_counter() - t0, 3)
    save_json(ep_path / "review" / "v7_thumbnails_manifest.json", {
        "aesthetic": "V6.1 Paper Archive",
        "reused_3d_assets": False,
        "elapsed_sec": elapsed,
        "thumbnails": manifest_entries,
        "qa_sample_stills": stills_out,
    })
    print(f"Generated 3 Paper Archive thumbnails + {len(stills_out)} 1080p QA stills in {elapsed}s")
    return {"elapsed_sec": elapsed}


if __name__ == "__main__":
    build_all_v7_thumbnails_and_sample_stills()
