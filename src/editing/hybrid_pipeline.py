"""Priority 4 Hybrid Documentary Rendering & Narrator Joke-Synchronization Architecture.

Assigns every shot in shot_list.json to its optimal final-production rendering tier based on motion type and lighting needs:
- TIER_1_CYCLES_OPTIX_HERO: Cinematic chiaroscuro interior & rigged character shots rendered at full native 24/30 fps in Cycles OptiX (zero sparse-frame interpolation).
- TIER_2_EEVEE_ARCHITECTURAL: Multi-level architectural cutaway, shaft descent & airflow sequences rendered at full native 24/30 fps in Blender Eevee Next (with raytracing).
- TIER_3_OVERSAMPLED_MASTER_PAN_2D: Diagram, dossier & comparison shots rendered as oversampled 2880x1620 Cycles OptiX master plates with smooth sub-pixel 24/30 fps composited camera drift + crisp 2D vector overlays.
"""
from __future__ import annotations

from typing import Any, Dict, List

SHOT_HYBRID_TIERS: Dict[str, Dict[str, Any]] = {
    # Segment 01
    "1A": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Sunlit surface village rooftop pan"},
    "1B": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Continuous vertical camera descent past foundations into subsurface"},
    "1C": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Progressive chamber illumination across tighter 82%-fill cutaway"},
    "1D": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "25-story comparison zoom + Floor B21 rock-window gag + vector depth ruler", "gag_id": "rock_facing_window"},
    # Segment 02
    "2A": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Raking oil-lamp micro-bump across adze-carved volcanic tuff"},
    "2B": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Rigged stone-carver & chiaroscuro lamp bounce"},
    "2C": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Close underground level scan (L1 Stables -> L2 Barrel School)"},
    "2D": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Subtle cutaway drift + animated missing-construction-records dossier", "gag_id": "neglected_construction_records"},
    # Segment 03
    "3A": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Walking cloaked inhabitants entering dusk cellar firelight"},
    "3B": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "First-person lantern-lit narrow stair descent"},
    "3C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Warm multi-lamp refuge cavern & inhabitants"},
    # Segment 04
    "4A": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Close vertical ~55m ventilation shaft tracking shot"},
    "4B": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Prominent animated teal airflow chevrons branching into L2/L3 vents"},
    "4C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Interior stone wellhead curb & rising water bucket reflections"},
    "4D": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Surface-open vs. surface-isolated cistern well comparison + 2D callouts", "gag_id": "untrusted_surface_water"},
    # Segment 05
    "5A": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Raking macro orbit across chiseled basalt stone door"},
    "5B": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Two-phase high-exertion planted-boot stone door roll + tiny parcel", "gag_id": "tiny_parcel_threshold"},
    "5C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Single-file stepped chokepoint push toward sealed stone door"},
    # Segment 06
    "6A": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Chiaroscuro amphora & basket storage cavern dolly"},
    "6B": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Upper-level stables, carved mangers & pack animals"},
    "6C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Close dolly on sirahane grape-pressing vat & dark must", "gag_id": "wine_production_priorities"},
    "6D": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "High-angle reveal of barrel-vaulted cruciform church"},
    # Segment 07
    "7A": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Close lower-tier scan across L3–L5 refuge clusters"},
    "7B": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Animated 20,000 vs. Tanasi ~2,000 capacity bar comparison", "gag_id": "real_estate_rounding_error"},
    "7C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Close-quarters refuge chamber dolly past crowded neighbors", "gag_id": "strong_opinions_neighbors"},
    # Segment 08
    "8A": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "1963 Anatolian stone basement wall repair"},
    "8B": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Stylized Anatolian hen stepping quietly into breached masonry gap", "gag_id": "chicken_without_a_road"},
    "8C": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Through-wall glide into ancient descending rock-cut passage"},
    "8D": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Official 1963 rediscovery vs. unverified chicken lore archival split"},
    # Segment 09
    "9A": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Modern electric floor uplights & guide rail traversal"},
    "9B": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Steep narrow modern-lit visitor stairs (~10% accessible)"},
    "9C": {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Modern visitor silhouette beside ancient stone door", "gag_id": "accessibility_not_prominent"},
    # Segment 10
    "10A": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Slow contemplative pan across empty golden-amber stone hall"},
    "10B": {"tier": "TIER_2_EEVEE_ARCHITECTURAL", "reason": "Smooth pullback from deep chambers to full subterranean network"},
    "10C": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Peaceful twilight village resting above glowing underground refuge", "gag_id": "please_do_not_tell_them"},
    "10D": {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "reason": "Minimalist archival completion card over subtle 2.5K twilight drift"},
}


def summarize_hybrid_shot_allocation(shots: List[Dict[str, Any]], fps: int = 24) -> Dict[str, Any]:
    """Compute exact frame & duration distribution across the 3 hybrid production tiers."""
    counts = {
        "TIER_1_CYCLES_OPTIX_HERO": {"shots": 0, "duration_sec": 0.0, "frames": 0},
        "TIER_2_EEVEE_ARCHITECTURAL": {"shots": 0, "duration_sec": 0.0, "frames": 0},
        "TIER_3_OVERSAMPLED_MASTER_PAN_2D": {"shots": 0, "duration_sec": 0.0, "frames": 0, "master_plates": 0},
    }
    gag_sync_points = []
    for sh in shots:
        sid = sh["shot_id"]
        dur = float(sh["duration_sec"])
        spec = SHOT_HYBRID_TIERS.get(sid, {"tier": "TIER_1_CYCLES_OPTIX_HERO", "reason": "Default hero"})
        tier = spec["tier"]
        counts[tier]["shots"] += 1
        counts[tier]["duration_sec"] = round(counts[tier]["duration_sec"] + dur, 2)
        counts[tier]["frames"] += int(round(dur * fps))
        if tier == "TIER_3_OVERSAMPLED_MASTER_PAN_2D":
            counts[tier]["master_plates"] += 1
        if spec.get("gag_id"):
            gag_sync_points.append(
                {
                    "shot_id": sid,
                    "segment_id": sh["segment_id"],
                    "gag_id": spec["gag_id"],
                    "sync_rule": "Lock visual reveal / cut / graphic pop to exact spoken punchline onset (-0.15s pre-roll) from approved narrator WAV.",
                }
            )
    total_dur = sum(float(s["duration_sec"]) for s in shots) or 1.0
    return {
        "fps": fps,
        "total_shots": len(shots),
        "total_duration_sec": round(total_dur, 2),
        "tiers": counts,
        "tier_shares": {
            k: round(v["duration_sec"] / total_dur, 4) for k, v in counts.items()
        },
        "narrator_joke_sync_anchors": gag_sync_points,
    }
