"""V6 — The Paper Archive: Master color palette, SVG engraving patterns, and font helpers."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

from PIL import ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FONTS_DIR = PROJECT_ROOT / "assets" / "fonts"

# Master Paper Archive Palette (Parchment, Charcoal, Deep Teal, Terracotta, Muted Ochre)
PALETTE: Dict[str, str] = {
    # Parchment family
    "parchment_ivory": "#F4ECDD",
    "parchment_light": "#EDE2CE",
    "parchment_base": "#E2D3BA",
    "parchment_warm": "#D3C0A1",
    "parchment_shadow": "#B8A282",
    "parchment_dark": "#8F7B5E",
    # Charcoal family
    "charcoal_ink": "#181B1E",
    "charcoal_deep": "#22262B",
    "charcoal_slate": "#2F353D",
    "charcoal_stone": "#434B55",
    "charcoal_ash": "#626B76",
    # Deep Teal family
    "teal_abyss": "#132E32",
    "teal_deep": "#1D4B52",
    "teal_mid": "#2D6B73",
    "teal_verdigris": "#4C8C93",
    "teal_mist": "#8AB5B8",
    # Terracotta family
    "terracotta_shadow": "#6E2A1B",
    "terracotta_deep": "#8F3925",
    "terracotta_base": "#B34D34",
    "terracotta_warm": "#CC694E",
    "terracotta_soft": "#CC694E",
    "terracotta_wash": "#DF937B",
    # Muted Ochre family
    "ochre_umber": "#7A5725",
    "ochre_deep": "#A17534",
    "ochre_base": "#C89648",
    "ochre_warm": "#DFB469",
    "ochre_glow": "#F2D596",
}


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def hex_to_rgba(h: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(h)
    return (r, g, b, alpha)


def load_archive_font(kind: str = "sans_bold", size: int = 24) -> ImageFont.FreeTypeFont:
    mapping = {
        "sans_regular": "IBMPlexSans-Regular.ttf",
        "sans_medium": "IBMPlexSans-Medium.ttf",
        "sans_semibold": "IBMPlexSans-Bold.ttf",
        "sans_bold": "IBMPlexSans-Bold.ttf",
        "mono_regular": "IBMPlexMono-Regular.ttf",
        "mono_medium": "IBMPlexMono-Medium.ttf",
    }
    fname = mapping.get(kind, "IBMPlexSans-Regular.ttf")
    fpath = FONTS_DIR / fname
    if fpath.exists():
        return ImageFont.truetype(str(fpath), size=size)
    return ImageFont.load_default()


def svg_shared_defs(style_mode: str = "cutout") -> str:
    """Return reusable SVG <defs> for copperplate crosshatching, volcanic strata, and halftone stippling."""
    ink = PALETTE["charcoal_ink"]
    slate = PALETTE["charcoal_slate"]
    parch_dk = PALETTE["parchment_dark"]
    teal_dp = PALETTE["teal_deep"]
    ochre_w = PALETTE["ochre_warm"]

    hatch_op = "0.78" if style_mode == "engraving" else ("0.28" if style_mode == "cutout" else "0.42")
    cross_op = "0.85" if style_mode == "engraving" else ("0.34" if style_mode == "cutout" else "0.48")

    return f"""
    <defs>
      <!-- Fine 30-degree copperplate diagonal hatch -->
      <pattern id="hatch30" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">
        <line x1="0" y1="0" x2="0" y2="7" stroke="{ink}" stroke-width="1.05" stroke-opacity="{hatch_op}"/>
      </pattern>

      <!-- Wider 30-degree light rock shading hatch -->
      <pattern id="hatch_light" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(-28)">
        <line x1="0" y1="0" x2="0" y2="10" stroke="{ink}" stroke-width="0.85" stroke-opacity="0.45"/>
      </pattern>

      <!-- Dense crosshatch for deep subterranean recesses -->
      <pattern id="crosshatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
        <line x1="0" y1="0" x2="0" y2="7" stroke="{ink}" stroke-width="1.1" stroke-opacity="{cross_op}"/>
        <line x1="0" y1="0" x2="7" y2="0" stroke="{ink}" stroke-width="0.95" stroke-opacity="{hatch_op}"/>
      </pattern>

      <!-- Heavy dark cavern crosshatch -->
      <pattern id="crosshatch_heavy" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(22)">
        <line x1="0" y1="0" x2="0" y2="5" stroke="{ink}" stroke-width="1.35" stroke-opacity="0.88"/>
        <line x1="0" y1="0" x2="5" y2="0" stroke="{ink}" stroke-width="1.15" stroke-opacity="0.78"/>
      </pattern>

      <!-- Volcanic tuff horizontal sedimentary strata & chisel marks -->
      <pattern id="tuff_strata" width="64" height="22" patternUnits="userSpaceOnUse">
        <path d="M0 5 Q 16 3, 32 5 T 64 5" fill="none" stroke="{ink}" stroke-width="0.9" stroke-opacity="{hatch_op}"/>
        <path d="M0 14 Q 20 16, 40 13 T 64 14" fill="none" stroke="{slate}" stroke-width="0.8" stroke-opacity="0.42"/>
        <line x1="12" y1="9" x2="18" y2="8" stroke="{ink}" stroke-width="1.0" stroke-opacity="0.40"/>
        <line x1="44" y1="19" x2="51" y2="18" stroke="{ink}" stroke-width="1.0" stroke-opacity="0.38"/>
        <circle cx="28" cy="10" r="0.8" fill="{ink}" fill-opacity="0.35"/>
        <circle cx="55" cy="9" r="0.7" fill="{parch_dk}" fill-opacity="0.45"/>
      </pattern>

      <!-- Woven Byzantine garment fabric texture -->
      <pattern id="woven_cloth" width="8" height="8" patternUnits="userSpaceOnUse">
        <line x1="0" y1="2" x2="8" y2="2" stroke="{ink}" stroke-width="0.65" stroke-opacity="0.20"/>
        <line x1="2" y1="0" x2="2" y2="8" stroke="{ink}" stroke-width="0.65" stroke-opacity="0.16"/>
      </pattern>

      <!-- Retro editorial halftone dot screen for Direction C -->
      <pattern id="halftone_dark" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(18)">
        <circle cx="2.5" cy="2.5" r="1.55" fill="{ink}" fill-opacity="0.38"/>
        <circle cx="6.5" cy="6.5" r="1.15" fill="{teal_dp}" fill-opacity="0.32"/>
      </pattern>

      <pattern id="halftone_warm" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(-15)">
        <circle cx="3" cy="3" r="1.4" fill="{ochre_w}" fill-opacity="0.34"/>
      </pattern>

      <!-- Radial oil lamp glow gradient -->
      <radialGradient id="lamp_glow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="{PALETTE['ochre_glow']}" stop-opacity="0.92"/>
        <stop offset="35%" stop-color="{PALETTE['ochre_base']}" stop-opacity="0.48"/>
        <stop offset="72%" stop-color="{PALETTE['terracotta_base']}" stop-opacity="0.14"/>
        <stop offset="100%" stop-color="{PALETTE['charcoal_ink']}" stop-opacity="0.0"/>
      </radialGradient>

      <!-- Selective watercolor wash gradient for Engraving mode -->
      <radialGradient id="ochre_wash" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="{PALETTE['ochre_warm']}" stop-opacity="0.72"/>
        <stop offset="60%" stop-color="{PALETTE['ochre_base']}" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="{PALETTE['parchment_ivory']}" stop-opacity="0.0"/>
      </radialGradient>
    </defs>
    """
