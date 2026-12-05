"""V5 Slower-Paced Hybrid Documentary Rendering & Narrator Joke-Synchronization Architecture.

Assigns every shot in V5 shot_list.json (24 consolidated shots, ~436s) to its optimal final-production rendering tier,
taking full advantage of slower cinematic pacing, stationary orientation holds, and selective motion:
- TIER_1_CYCLES_OPTIX_HERO: Native 24/30 fps Cycles OptiX (with persistent data) ONLY during active 3D motion strokes (rolling stone door, dusk walkers, disappearing hen, through-wall reveal), bookended by true stationary hero holds.
- TIER_2_EEVEE_ARCHITECTURAL: Native 24/30 fps Blender Eevee Next (with raytracing) for gradual 3D village-to-subsurface reveal & modern LED walkway traversal.
- TIER_3_OVERSAMPLED_MASTER_PAN_2D: High-clarity 2880x1620 Cycles OptiX master plates (including dual unlit/lit plates for progressive cutaway illumination) with sub-pixel 24/30 fps cosine-eased drift, subtle lamp warmth modulation, 24 fps vector airflow chevrons, and stationary educational overlays.
"""
from __future__ import annotations

from typing import Any, Dict, List

SHOT_HYBRID_TIERS: Dict[str, Dict[str, Any]] = {
    # Segment 01 (3 consolidated shots)
    "1A": {
        "tier": "TIER_2_EEVEE_ARCHITECTURAL",
        "active_motion_fraction": 0.62,
        "reason": "Stationary sunlit village establish -> gradual 3D subsurface reveal at 10.6s–15.8s",
    },
    "1B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 2,
        "reason": "Dual 2.5K unlit/lit cutaway plates with 24 fps progressive downward tier illumination + stationary depth callout",
    },
    "1C": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "Oversampled 25-story comparison tower plate -> slow cosine push onto stationary Floor B21 rock-facing window gag",
        "gag_id": "rock_facing_window",
    },
    # Segment 02 (3 consolidated shots)
    "2A": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K Cycles chiaroscuro cavern plate (adze-carved tuff, tool & stone-carver) with subtle 2.5D drift & lamp breath",
    },
    "2B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K close sectional cutaway plate (L1 Stables -> L2 Barrel-Vaulted School Hall) with slow 24 fps drift",
    },
    "2C": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "Stationary deep cutaway plate + clean historical origin dossier ('neglected construction records')",
        "gag_id": "neglected_construction_records",
    },
    # Segment 03 (2 consolidated shots)
    "3A": {
        "tier": "TIER_1_CYCLES_OPTIX_HERO",
        "active_motion_fraction": 0.58,
        "reason": "Native 3D walking dusk inhabitants entering firelit cellar refuge + stationary post-punchline hold",
        "gag_id": "danger_other_humans",
    },
    "3B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K warm multi-lamp refuge chamber plate with gentle cosine drift & stationary oxygen punchline hold",
        "gag_id": "oxygen_dependency",
    },
    # Segment 04 (2 consolidated shots)
    "4A": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K ~55m ventilation shaft plate + 24 fps animated muted-teal directional airflow chevrons",
    },
    "4B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "Stationary 2.5K sectional comparison of surface-open shaft vs. surface-isolated protected groundwater well",
        "gag_id": "untrusted_surface_water",
    },
    # Segment 05 (2 consolidated shots)
    "5A": {
        "tier": "TIER_1_CYCLES_OPTIX_HERO",
        "active_motion_fraction": 0.56,
        "reason": "Native 3D two-phase planted-boot high-exertion rolling stone door demonstration + stationary holds",
    },
    "5B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K claustrophobic single-file corridor plate settling into dead-still hold on tiny parcel outside sealed stone door",
        "gag_id": "tiny_parcel_threshold",
    },
    # Segment 06 (3 consolidated shots)
    "6A": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K upper-level stables, stone mangers, reed baskets & pack animals plate with subtle drift",
    },
    "6B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K high-angle cruciform rock-cut church plate with slow cosine push & lamp flicker",
    },
    "6C": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K close chiaroscuro sirahane grape-pressing vat plate with long stationary punchline hold",
        "gag_id": "wine_production_priorities",
    },
    # Segment 07 (3 consolidated shots)
    "7A": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K close lower-tier cutaway plate showing sparse realistic occupant clusters",
    },
    "7B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "Stationary 2.5K cutaway plate + 20,000 vs ~2,000 bar chart held >10s BEFORE rounding-error joke",
        "gag_id": "real_estate_rounding_error",
    },
    "7C": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K close-quarters refuge chamber plate with sheltered neighbors & stationary punchline hold",
        "gag_id": "strong_opinions_neighbors",
    },
    # Segment 08 (2 consolidated shots)
    "8A": {
        "tier": "TIER_1_CYCLES_OPTIX_HERO",
        "active_motion_fraction": 0.52,
        "reason": "Native 3D 1963 stone basement renovation + stylized Anatolian hen stepping quietly into masonry breach",
    },
    "8B": {
        "tier": "TIER_2_EEVEE_ARCHITECTURAL",
        "active_motion_fraction": 0.55,
        "reason": "Native 3D slow glide past breached basement wall into ancient steps + stationary qualified note & chicken punchline",
        "gag_id": "chicken_without_a_road",
    },
    # Segment 09 (2 consolidated shots)
    "9A": {
        "tier": "TIER_2_EEVEE_ARCHITECTURAL",
        "active_motion_fraction": 0.60,
        "reason": "Native 3D gentle walkway traversal past modern electric floor uplights & steel handrail",
    },
    "9B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K modern visitor beside ancient stone door & steep stairs (~10% accessible) with stationary hold",
        "gag_id": "accessibility_not_prominent",
    },
    # Segment 10 (2 consolidated shots)
    "10A": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K empty golden-amber carved hall plate honoring anonymous architects",
    },
    "10B": {
        "tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D",
        "plates": 1,
        "reason": "2.5K twilight village above glowing subterranean city + deadpan silence after 'Please do not tell them.' + minimal sign-off",
        "gag_id": "please_do_not_tell_them",
    },
}


def summarize_hybrid_shot_allocation(shots: List[Dict[str, Any]], fps: int = 24) -> Dict[str, Any]:
    """Compute exact frame, plate & active-3D-motion distribution across the 3 V5 slower-paced hybrid tiers."""
    counts = {
        "TIER_1_CYCLES_OPTIX_HERO": {"shots": 0, "duration_sec": 0.0, "output_frames": 0, "active_3d_rendered_frames": 0},
        "TIER_2_EEVEE_ARCHITECTURAL": {"shots": 0, "duration_sec": 0.0, "output_frames": 0, "active_3d_rendered_frames": 0},
        "TIER_3_OVERSAMPLED_MASTER_PAN_2D": {"shots": 0, "duration_sec": 0.0, "output_frames": 0, "master_plates": 0},
    }
    gag_sync_points = []
    for sh in shots:
        sid = sh["shot_id"]
        dur = float(sh["duration_sec"])
        spec = SHOT_HYBRID_TIERS.get(sid, {"tier": "TIER_3_OVERSAMPLED_MASTER_PAN_2D", "plates": 1})
        tier = spec["tier"]
        out_f = int(round(dur * fps))
        counts[tier]["shots"] += 1
        counts[tier]["duration_sec"] = round(counts[tier]["duration_sec"] + dur, 2)
        counts[tier]["output_frames"] += out_f
        if tier == "TIER_3_OVERSAMPLED_MASTER_PAN_2D":
            counts[tier]["master_plates"] += int(spec.get("plates", 1))
        else:
            act_frac = float(spec.get("active_motion_fraction", 0.60))
            counts[tier]["active_3d_rendered_frames"] += int(round(out_f * act_frac))

        if spec.get("gag_id"):
            gag_sync_points.append(
                {
                    "shot_id": sid,
                    "segment_id": sh["segment_id"],
                    "gag_id": spec["gag_id"],
                    "start_sec": sh.get("start_sec"),
                    "end_sec": sh.get("end_sec"),
                    "sync_rule": "Synchronized to measured Candidate E WAV timestamps with 1.1s–2.8s post-punchline room-tone hold.",
                }
            )
    total_dur = sum(float(s["duration_sec"]) for s in shots) or 1.0
    total_out_frames = sum(int(round(float(s["duration_sec"]) * fps)) for s in shots) or 1
    return {
        "fps": fps,
        "strategy": "v5_slower_paced_stationary_holds_plus_selective_3d_motion",
        "total_shots": len(shots),
        "total_duration_sec": round(total_dur, 2),
        "total_output_frames": total_out_frames,
        "tiers": counts,
        "tier_shares": {
            k: round(v["duration_sec"] / total_dur, 4) for k, v in counts.items()
        },
        "active_3d_frame_share_of_total_episode": round(
            (
                counts["TIER_1_CYCLES_OPTIX_HERO"]["active_3d_rendered_frames"]
                + counts["TIER_2_EEVEE_ARCHITECTURAL"]["active_3d_rendered_frames"]
            )
            / total_out_frames,
            4,
        ),
        "narrator_joke_sync_anchors": gag_sync_points,
    }
