"""Permanent Channel Cinematography & Storybook Framing Defaults (V2 Composition Standard).

Establishes reusable shot-scale rules, 3-plane foreground framing layers, and composition distribution
auditing for Episode 002 V2 and all future Humans, Apparently episodes:

- Target Shot Scale Distribution (flexible creative targets):
  * `wide` (~25%): Full historical setting & environmental storytelling (characters ~24–38% frame height).
  * `medium` (~45%): Character-driven action & two-shots (characters occupy ~42–65% of frame height).
  * `closeup` (~30%): Chest-up / head-and-shoulders character reactions, low-angle animal portraits,
    and readable hand/object details (vector-rasterized natively at full target pixel scale — never
    magnifying low-resolution bitmaps).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

from PIL import Image

from .palette import PALETTE, svg_shared_defs
from .textures import apply_paper_stock_grain, svg_to_rgba

VALID_SHOT_SCALES = ("wide", "medium", "closeup")

TARGET_SCALE_DISTRIBUTION_PCT: Dict[str, float] = {
    "wide": 25.0,
    "medium": 45.0,
    "closeup": 30.0,
}

# Standard character pixel heights for 1920x1080 native vector rasterization
MEDIUM_HUMAN_HEIGHT_PX = 585      # ~54% of 1080p frame height (within 40–65% target)
MEDIUM_CLOSE_HUMAN_PX = 685       # ~63% of 1080p frame height (waist/knee-up medium)
CLOSEUP_HUMAN_FULL_RIG_PX = 1080  # Chest/shoulders-up portrait cropped at bottom of 1080p frame


@lru_cache(maxsize=24)
def build_foreground_frame_overlay(
    kind: str,
    width: int = 1920,
    height: int = 1080,
    palette_override: str = "#C5A15A",
) -> Image.Image:
    """Build reusable 3-plane storybook foreground framing elements (RGBA, cached per worker).

    Kinds:
    - `wheat_corners`: Layered golden-ochre bearded wheat stalks framing lower-left & lower-right corners.
    - `wheat_bottom_dense`: Immersive low-angle golden wheat stalks across the bottom foreground edge.
    - `eucalyptus_canopy`: Overhanging dry eucalyptus branch & gum leaves in upper corner + tussock corner.
    - `office_desk_edge`: Dark mahogany foreground desk corner with brass inkwell & stacked dossier edge.
    - `fence_post_left`: Rough-hewn foreground timber strainer post & taut wires framing the left edge.
    - `scrub_tussocks`: Foreground Australian red-earth saltbush & spinifex silhouettes in bottom corners.
    """
    ink = PALETTE["charcoal_ink"]

    if kind == "wheat_corners":
        stalks = []
        # Left foreground cluster
        for i, (bx, lean, h_st) in enumerate([
            (18, 26, 265), (52, 18, 235), (88, 32, 275), (126, 14, 210),
            (164, 24, 195), (206, 16, 165), (245, 12, 140),
        ]):
            tx, ty = bx + lean, height - h_st
            col = "#B38D44" if i % 2 == 0 else palette_override
            stalks.append(
                f'<path d="M {bx} {height+10} Q {bx+lean*0.4:.1f} {height-h_st*0.55:.1f}, {tx} {ty}" '
                f'fill="none" stroke="#6E5322" stroke-width="4.5" stroke-linecap="round"/>'
                f'<ellipse cx="{tx}" cy="{ty-16}" rx="10" ry="28" transform="rotate({lean*0.45:.1f} {tx} {ty-16})" '
                f'fill="{col}" stroke="{ink}" stroke-width="2.4"/>'
                f'<line x1="{tx}" y1="{ty-42}" x2="{tx+lean*0.22:.1f}" y2="{ty-66}" stroke="{ink}" stroke-width="1.6"/>'
            )
        # Right foreground cluster
        for i, (bx, lean, h_st) in enumerate([
            (width - 22, -24, 270), (width - 58, -16, 240), (width - 96, -30, 260),
            (width - 138, -14, 205), (width - 178, -22, 180), (width - 220, -12, 145),
        ]):
            tx, ty = bx + lean, height - h_st
            col = "#9E7A36" if i % 2 == 0 else palette_override
            stalks.append(
                f'<path d="M {bx} {height+10} Q {bx+lean*0.4:.1f} {height-h_st*0.55:.1f}, {tx} {ty}" '
                f'fill="none" stroke="#6E5322" stroke-width="4.5" stroke-linecap="round"/>'
                f'<ellipse cx="{tx}" cy="{ty-16}" rx="10" ry="28" transform="rotate({lean*0.45:.1f} {tx} {ty-16})" '
                f'fill="{col}" stroke="{ink}" stroke-width="2.4"/>'
                f'<line x1="{tx}" y1="{ty-42}" x2="{tx+lean*0.22:.1f}" y2="{ty-66}" stroke="{ink}" stroke-width="1.6"/>'
            )
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{"".join(stalks)}</svg>'
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.0, seed=901)

    if kind == "wheat_bottom_dense":
        stalks = []
        for idx, bx in enumerate(range(-10, width + 30, 46)):
            if 580 < bx < 1340 and idx % 2 == 0:
                h_st = 95 + (idx * 19) % 45
            else:
                h_st = 145 + (idx * 29) % 95
            lean = ((idx % 5) - 2) * 9
            tx, ty = bx + lean, height - h_st
            col = "#DAB973" if idx % 3 == 0 else ("#C5A15A" if idx % 2 == 0 else "#9C7B3B")
            stalks.append(
                f'<path d="M {bx} {height+12} Q {bx+lean*0.5:.1f} {height-h_st*0.5:.1f}, {tx} {ty}" '
                f'fill="none" stroke="#654C20" stroke-width="4.0"/>'
                f'<ellipse cx="{tx}" cy="{ty-14}" rx="9" ry="24" transform="rotate({lean*0.5:.1f} {tx} {ty-14})" '
                f'fill="{col}" stroke="{ink}" stroke-width="2.2"/>'
            )
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{"".join(stalks)}</svg>'
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.0, seed=902)

    if kind == "eucalyptus_canopy":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Overhanging gnarled gum branch top-left -->
          <path d="M -20 42 Q 145 58, 285 118 Q 355 148, 425 136" fill="none" stroke="#4D4337" stroke-width="18" stroke-linecap="round"/>
          <path d="M -20 42 Q 145 58, 285 118 Q 355 148, 425 136" fill="none" stroke="{ink}" stroke-width="3.0"/>
          <g fill="#5D6951" stroke="{ink}" stroke-width="2.2">
            <ellipse cx="135" cy="96" rx="14" ry="44" transform="rotate(18 135 96)"/>
            <ellipse cx="172" cy="108" rx="13" ry="42" transform="rotate(-12 172 108)"/>
            <ellipse cx="245" cy="136" rx="14" ry="46" transform="rotate(14 245 136)"/>
            <ellipse cx="282" cy="148" rx="12" ry="40" transform="rotate(-16 282 148)"/>
            <ellipse cx="368" cy="162" rx="13" ry="42" transform="rotate(8 368 162)"/>
            <ellipse cx="404" cy="158" rx="11" ry="36" transform="rotate(-18 404 158)"/>
          </g>
          <!-- Bottom-right dry saltbush silhouette -->
          <g transform="translate({width-145}, {height-36})" fill="#5C593D" stroke="{ink}" stroke-width="2.4">
            <ellipse cx="-55" cy="12" rx="68" ry="38"/>
            <ellipse cx="25" cy="6" rx="82" ry="46"/>
            <ellipse cx="-12" cy="-10" rx="62" ry="36" fill="#736F4D"/>
          </g>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.5, seed=903)

    if kind == "office_desk_edge":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          {svg_shared_defs("cutout")}
          <!-- Foreground dark mahogany desk ledge & archival dossier corner -->
          <rect x="-10" y="{height-86}" width="{width+20}" height="96" fill="#3D2818" stroke="{ink}" stroke-width="3.6"/>
          <rect x="-10" y="{height-98}" width="{width+20}" height="18" fill="#523722" stroke="{ink}" stroke-width="2.8"/>
          <!-- Foreground brass inkstand & quill nib on right corner -->
          <rect x="{width-265}" y="{height-146}" width="88" height="50" rx="6" fill="#263B3D" stroke="{ink}" stroke-width="2.8"/>
          <rect x="{width-242}" y="{height-162}" width="42" height="18" rx="3" fill="#C5A15A" stroke="{ink}" stroke-width="2.2"/>
          <line x1="{width-215}" y1="{height-156}" x2="{width-158}" y2="{height-235}" stroke="#2B2927" stroke-width="5.5" stroke-linecap="round"/>
          <!-- Stacked manila correspondence on left corner -->
          <polygon points="36,{height-98} 295,{height-98} 275,{height-134} 54,{height-134}" fill="#E6D8BA" stroke="{ink}" stroke-width="2.6"/>
          <polygon points="48,{height-112} 284,{height-112} 266,{height-144} 64,{height-144}" fill="#F4EBDA" stroke="{ink}" stroke-width="2.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.5, seed=904)

    if kind == "fence_post_left":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Foreground rough-hewn jarrah fence strainer post framing left side -->
          <rect x="42" y="340" width="68" height="750" rx="4" fill="#4E3A27" stroke="{ink}" stroke-width="3.6"/>
          <line x1="62" y1="355" x2="60" y2="1075" stroke="#38281A" stroke-width="3.0"/>
          <line x1="88" y1="365" x2="90" y2="1075" stroke="#654C34" stroke-width="2.4"/>
          <!-- Foreground taut fence wires extending partially from post -->
          <line x1="0" y1="435" x2="215" y2="442" stroke="{ink}" stroke-width="3.2"/>
          <line x1="0" y1="585" x2="205" y2="592" stroke="{ink}" stroke-width="3.2"/>
          <line x1="0" y1="735" x2="195" y2="742" stroke="{ink}" stroke-width="3.2"/>
          <circle cx="106" cy="438" r="5" fill="#2D2D2B"/>
          <circle cx="106" cy="588" r="5" fill="#2D2D2B"/>
          <circle cx="106" cy="738" r="5" fill="#2D2D2B"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=10.0, seed=905)

    if kind == "gothic_window_frame":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Foreground Westminster stone mullion & treated olive curtain edges -->
          <rect x="0" y="0" width="96" height="{height}" fill="#4A463E" stroke="{ink}" stroke-width="3.6"/>
          <path d="M 96 0 C 122 240, 82 520, 114 {height} L 54 {height} L 54 0 Z" fill="#63694F" stroke="{ink}" stroke-width="3.2"/>
          <path d="M {width-96} 0 C {width-122} 250, {width-82} 530, {width-114} {height} L {width} {height} L {width} 0 Z" fill="#63694F" stroke="{ink}" stroke-width="3.2"/>
          <rect x="0" y="{height-54}" width="{width}" height="58" fill="#595348" stroke="{ink}" stroke-width="3.4"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.5, seed=907)

    if kind == "thames_stone_parapet":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Foreground weathered riverside stone parapet corner & mooring bollard -->
          <rect x="-12" y="{height-92}" width="440" height="104" rx="4" fill="#6D675B" stroke="{ink}" stroke-width="3.6"/>
          <rect x="-12" y="{height-110}" width="452" height="22" rx="3" fill="#857E70" stroke="{ink}" stroke-width="3.0"/>
          <path d="M 118 {height-110} L 126 {height-168} Q 152 {height-184}, 178 {height-168} L 186 {height-110} Z" fill="#343431" stroke="{ink}" stroke-width="3.2"/>
          <ellipse cx="{width-110}" cy="{height-18}" rx="135" ry="42" fill="#464B3B" stroke="{ink}" stroke-width="2.6"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.5, seed=908)

    if kind == "sewer_brick_arch":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Foreground dark Victorian brick tunnel ring framing upper corners -->
          <path d="M 0 0 L 390 0 Q 155 115, 78 395 L 0 395 Z" fill="#5C392B" stroke="{ink}" stroke-width="3.8"/>
          <path d="M {width} 0 L {width-390} 0 Q {width-155} 115, {width-78} 395 L {width} 395 Z" fill="#5C392B" stroke="{ink}" stroke-width="3.8"/>
          <line x1="88" y1="0" x2="36" y2="215" stroke="{ink}" stroke-width="2.4" stroke-opacity="0.55"/>
          <line x1="{width-88}" y1="0" x2="{width-36}" y2="215" stroke="{ink}" stroke-width="2.4" stroke-opacity="0.55"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=10.0, seed=909)

    if kind == "victorian_lamp_railing":
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
          <!-- Foreground cast-iron Victorian street lamp post left & iron railing finials bottom-right -->
          <rect x="46" y="185" width="26" height="{height-175}" fill="#2C2E2D" stroke="{ink}" stroke-width="3.2"/>
          <polygon points="30,185 88,185 78,96 40,96" fill="#D5AC69" fill-opacity="0.45" stroke="{ink}" stroke-width="3.2"/>
          <polygon points="24,96 94,96 59,62" fill="#2C2E2D" stroke="{ink}" stroke-width="3.0"/>
          <rect x="{width-310}" y="{height-124}" width="320" height="10" fill="#2C2E2D" stroke="{ink}" stroke-width="2.4"/>
          <rect x="{width-270}" y="{height-150}" width="10" height="160" fill="#2C2E2D" stroke="{ink}" stroke-width="2.2"/>
          <rect x="{width-190}" y="{height-150}" width="10" height="160" fill="#2C2E2D" stroke="{ink}" stroke-width="2.2"/>
          <rect x="{width-110}" y="{height-150}" width="10" height="160" fill="#2C2E2D" stroke="{ink}" stroke-width="2.2"/>
        </svg>"""
        return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.5, seed=910)

    # Default: scrub_tussocks
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
      <g fill="#5D5A3E" stroke="{ink}" stroke-width="2.4">
        <ellipse cx="95" cy="{height-18}" rx="115" ry="46"/>
        <ellipse cx="185" cy="{height-8}" rx="85" ry="34" fill="#77734E"/>
        <ellipse cx="{width-110}" cy="{height-16}" rx="125" ry="48"/>
        <ellipse cx="{width-215}" cy="{height-6}" rx="90" ry="34" fill="#77734E"/>
      </g>
    </svg>"""
    return apply_paper_stock_grain(svg_to_rgba(svg, width, height), strength=9.0, seed=906)



def compute_shot_scale_distribution(shots: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute actual distribution of `wide`, `medium`, and `closeup` shots by count and duration."""
    counts = {"wide": 0, "medium": 0, "closeup": 0}
    frames = {"wide": 0, "medium": 0, "closeup": 0}
    narrative_shots = [s for s in shots if s.get("role") != "channel_branding"]
    pool = narrative_shots if narrative_shots else shots

    for s in pool:
        sc = s.get("shot_scale", "medium")
        if sc not in counts:
            sc = "medium"
        counts[sc] += 1
        frames[sc] += int(s.get("frame_count", 0))

    tot_n = max(1, sum(counts.values()))
    tot_f = max(1, sum(frames.values()))
    return {
        "narrative_shot_count": tot_n,
        "total_shot_count_including_branding": len(shots),
        "counts": counts,
        "by_shot_count_pct": {k: round(100.0 * v / tot_n, 1) for k, v in counts.items()},
        "by_runtime_duration_pct": {k: round(100.0 * v / tot_f, 1) for k, v in frames.items()},
        "targets_pct": TARGET_SCALE_DISTRIBUTION_PCT,
    }
