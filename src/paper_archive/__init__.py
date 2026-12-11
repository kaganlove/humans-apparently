"""The Paper Archive: Reusable paper-cutout, storybook cinematography, and procedural illustration engine."""
from .cinematography import (
    CLOSEUP_HUMAN_FULL_RIG_PX,
    MEDIUM_CLOSE_HUMAN_PX,
    MEDIUM_HUMAN_HEIGHT_PX,
    TARGET_SCALE_DISTRIBUTION_PCT,
    VALID_SHOT_SCALES,
    build_foreground_frame_overlay,
    compute_shot_scale_distribution,
)
from .palette import PALETTE, hex_to_rgb, hex_to_rgba, load_archive_font

__all__ = [
    "PALETTE",
    "hex_to_rgb",
    "hex_to_rgba",
    "load_archive_font",
    "VALID_SHOT_SCALES",
    "TARGET_SCALE_DISTRIBUTION_PCT",
    "MEDIUM_HUMAN_HEIGHT_PX",
    "MEDIUM_CLOSE_HUMAN_PX",
    "CLOSEUP_HUMAN_FULL_RIG_PX",
    "build_foreground_frame_overlay",
    "compute_shot_scale_distribution",
]
