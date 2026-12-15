"""Searchable Machine-Readable Asset Library & Retrieval Index (Part 3.6 Standard).

Builds and queries `assets/asset_index.json`, indexing reusable character rigs, props, environments,
foreground framing overlays, textures, and channel branding across historical periods so future episodes
can deterministically retrieve compatible validated assets before authoring new artwork.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config_loader import PROJECT_ROOT, save_json

ASSET_INDEX_PATH = PROJECT_ROOT / "assets" / "asset_index.json"


def _file_sha256(rel_path: str) -> str:
    p = PROJECT_ROOT / rel_path
    if not p.exists() or not p.is_file():
        return "missing"
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def build_asset_index() -> Dict[str, Any]:
    """Generate and validate `assets/asset_index.json` from the repository's reusable asset modules."""
    entries: List[Dict[str, Any]] = [
        # --- Channel Branding & Permanent Audio ---
        {
            "asset_id": "BRAND_INTRO_E6_AUDIO",
            "category": "channel_branding_audio",
            "file_location": "assets/channel_branding/audio/intro_permanent_e6_48k.wav",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "paper_archive_v7_3",
            "available_poses": [],
            "available_animation_cycles": ["dossier_open_intro"],
            "dependencies": ["assets/channel_branding/audio/intro_permanent_e6_alignment.json"],
            "license": "First-party Humans, Apparently original E6 synthesis (Commercial)",
        },
        {
            "asset_id": "BRAND_OUTRO_E6_AUDIO",
            "category": "channel_branding_audio",
            "file_location": "assets/channel_branding/audio/outro_permanent_e6_48k.wav",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "paper_archive_v7_3",
            "available_poses": [],
            "available_animation_cycles": ["dossier_close_stamp_endscreen"],
            "dependencies": ["assets/channel_branding/audio/outro_permanent_e6_alignment.json"],
            "license": "First-party Humans, Apparently original E6 synthesis (Commercial)",
        },
        {
            "asset_id": "BRAND_DOSSIER_RIG",
            "category": "channel_branding_visual",
            "file_location": "src/paper_archive/branding.py",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "paper_archive_v7_3",
            "available_poses": ["derinkuyu_stone_wheel", "emu_feather_and_ledger", "victorian_sewer_and_pump"],
            "available_animation_cycles": ["render_archive_intro_frame", "render_archive_outro_frame"],
            "dependencies": ["src/paper_archive/palette.py", "src/paper_archive/textures.py"],
            "license": "First-party procedural SVG/Pillow code (MIT/Proprietary)",
        },
        # --- Generic Reusable Textures, Foley & Foreground Framing ---
        {
            "asset_id": "GENERIC_PAPER_TEXTURES",
            "category": "texture_and_compositing",
            "file_location": "src/paper_archive/textures.py",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "paper_archive_v7_3",
            "available_poses": ["laid_rag_grain", "cutout_bevel_shadow", "vignette_mask"],
            "available_animation_cycles": ["static_deterministic_seed"],
            "dependencies": ["src/paper_archive/palette.py"],
            "license": "First-party procedural NumPy/Pillow code",
        },
        {
            "asset_id": "GENERIC_FOREGROUND_OVERLAYS",
            "category": "cinematography_foreground",
            "file_location": "src/paper_archive/cinematography.py",
            "historical_period": "1800_1950_and_rural",
            "geographic_applicability": "global_europe_australia",
            "visual_style": "paper_archive_v7_3_v2_storybook",
            "available_poses": [
                "office_desk_edge",
                "gothic_window_frame",
                "thames_stone_parapet",
                "sewer_brick_arch",
                "victorian_lamp_railing",
                "wheat_corners",
                "wheat_bottom_dense",
                "eucalyptus_canopy",
                "fence_post_left",
                "scrub_tussocks",
            ],
            "available_animation_cycles": ["multiplane_parallax"],
            "dependencies": ["src/paper_archive/textures.py"],
            "license": "First-party procedural SVG code",
        },
        {
            "asset_id": "GENERIC_PROCEDURAL_FOLEY",
            "category": "sound_design_foley",
            "file_location": "src/audio/foley.py",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "restrained_archival_audio",
            "available_poses": [
                "gentle_room_ambience",
                "stone_footstep",
                "stone_excavation_tap",
                "cloth_rustle",
                "water_pour_or_drip",
                "archive_folder_open_close",
                "archive_stamp",
            ],
            "available_animation_cycles": ["48khz_stereo_procedural"],
            "dependencies": [],
            "license": "First-party procedural NumPy synthesizer",
        },
        # --- Episode 001 Ancient / 1963 Cappadocia Library ---
        {
            "asset_id": "EP001_CUTOUT_CHARACTER_RIG",
            "category": "character_rig",
            "file_location": "src/paper_archive/characters.py",
            "historical_period": "antiquity_byzantine_1963",
            "geographic_applicability": "anatolia_mediterranean",
            "visual_style": "paper_archive_v7_3",
            "available_poses": ["keeper_terracotta", "courier_ochre_slate", "provisioner_teal", "mason_tunic", "villager_1963"],
            "available_animation_cycles": ["walk", "brace_push", "lantern_grip", "blink", "cutout_chicken", "cutout_goat"],
            "dependencies": ["src/paper_archive/palette.py", "src/paper_archive/textures.py"],
            "license": "First-party procedural SVG character rig",
        },
        # --- Episode 002 1932 Rural Australia & Wildlife Library ---
        {
            "asset_id": "EP002_1932_HUMAN_AND_EMU_LIBRARY",
            "category": "character_and_environment_library",
            "file_location": "src/paper_archive/ep002_assets.py",
            "historical_period": "1920_1945_interwar",
            "geographic_applicability": "australia_british_commonwealth",
            "visual_style": "paper_archive_v7_3_v2_storybook",
            "available_poses": [
                "farmer", "farmer_partner", "major_meredith", "junior_soldier",
                "gov_official", "editor", "cinematographer", "EMU_01", "emu_chick", "rabbit",
            ],
            "available_animation_cycles": ["walk_stride", "run_cycle", "seated_acting", "slow_blink", "head_tilt", "peck"],
            "dependencies": ["src/paper_archive/cinematography.py", "src/audio/ep002_foley.py"],
            "license": "First-party procedural SVG character & environment library",
        },
        # --- Episode 003 1854-1875 Victorian London Library ---
        {
            "asset_id": "EP003_VICTORIAN_CHARACTER_RIG",
            "category": "character_rig",
            "file_location": "src/paper_archive/ep003_assets.py",
            "historical_period": "1850_1880_victorian",
            "geographic_applicability": "britain_western_europe",
            "visual_style": "paper_archive_v7_3_victorian_storybook",
            "available_poses": [
                "CHAR_01_mp_gentleman",
                "CHAR_02_london_resident",
                "CHAR_03_parliamentary_attendant",
                "CHAR_04_joseph_bazalgette",
                "CHAR_05_john_snow_1854",
                "CHAR_06_construction_worker",
                "night_soil_worker",
                "medical_official",
                "wealthy_traveler",
            ],
            "available_animation_cycles": [
                "walk_stride",
                "seated_desk_acting",
                "handkerchief_to_nose",
                "paper_fanning",
                "window_casement_reach",
                "bricklaying_trowel",
                "slow_blink",
                "asymmetrical_brow_reaction",
            ],
            "dependencies": ["src/paper_archive/palette.py", "src/paper_archive/textures.py"],
            "license": "First-party procedural SVG character rig",
        },
        {
            "asset_id": "EP003_VICTORIAN_LONDON_ENVIRONMENTS",
            "category": "environment_library",
            "file_location": "src/paper_archive/ep003_assets.py",
            "historical_period": "1854_1875_victorian_london",
            "geographic_applicability": "london_britain",
            "visual_style": "paper_archive_v7_3_victorian_storybook",
            "available_poses": [
                "westminster_thames_1858_incomplete_clock_tower",
                "parliament_chamber",
                "parliament_office_closed_and_open_window",
                "thames_riverbank_1858",
                "thames_shipping_crowded",
                "victorian_street",
                "modest_household",
                "wealthy_bathroom",
                "water_closet_cutaway",
                "soho_broad_street_1854",
                "physician_study_1854",
                "engineering_office",
                "intercepting_sewer_cutaway",
                "street_excavation_1859",
                "brick_sewer_tunnel_historical_and_modern",
                "pumping_station_cathedral",
                "thames_embankment_1875_completed_clock_tower",
                "embankment_layered_cutaway",
            ],
            "available_animation_cycles": ["2240x1260_multiplane_camera_window"],
            "dependencies": ["src/paper_archive/cinematography.py", "src/audio/ep003_foley.py"],
            "license": "First-party procedural SVG environment plates",
        },
        {
            "asset_id": "IBM_PLEX_FONTS",
            "category": "typography",
            "file_location": "assets/fonts/IBMPlexSans-Bold.ttf",
            "historical_period": "all_periods",
            "geographic_applicability": "global",
            "visual_style": "paper_archive_editorial_typography",
            "available_poses": ["IBMPlexSans-Regular", "IBMPlexSans-Medium", "IBMPlexSans-Bold", "IBMPlexMono-Regular", "IBMPlexMono-Medium"],
            "available_animation_cycles": [],
            "dependencies": [],
            "license": "SIL Open Font License 1.1 (OFL-1.1)",
        },
    ]

    now_iso = datetime.now(timezone.utc).isoformat()
    for item in entries:
        h = _file_sha256(item["file_location"])
        item["content_hash"] = h
        item["last_validation_status"] = "VALIDATED_OK" if h != "missing" else "MISSING_FILE"
        item["validated_at"] = now_iso

    payload = {
        "schema_version": "1.0.0",
        "channel": "Humans, Apparently",
        "updated_at": now_iso,
        "total_indexed_asset_packs": len(entries),
        "reused_in_ep003": [
            "BRAND_INTRO_E6_AUDIO",
            "BRAND_OUTRO_E6_AUDIO",
            "BRAND_DOSSIER_RIG",
            "GENERIC_PAPER_TEXTURES",
            "GENERIC_FOREGROUND_OVERLAYS",
            "GENERIC_PROCEDURAL_FOLEY",
            "IBM_PLEX_FONTS",
        ],
        "newly_authored_in_ep003": [
            "EP003_VICTORIAN_CHARACTER_RIG",
            "EP003_VICTORIAN_LONDON_ENVIRONMENTS",
        ],
        "assets": entries,
    }
    save_json(ASSET_INDEX_PATH, payload)
    return payload


def search_assets(
    period: Optional[str] = None,
    category: Optional[str] = None,
    query: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Query `assets/asset_index.json` deterministically before generating new assets."""
    if not ASSET_INDEX_PATH.exists():
        data = build_asset_index()
    else:
        data = json.loads(ASSET_INDEX_PATH.read_text(encoding="utf-8"))
    out: List[Dict[str, Any]] = []
    for a in data.get("assets", []):
        if category and category.lower() not in a["category"].lower():
            continue
        if period and a["historical_period"] != "all_periods" and period.lower() not in a["historical_period"].lower():
            continue
        if query:
            blob = json.dumps(a).lower()
            if query.lower() not in blob:
                continue
        out.append(a)
    return out
