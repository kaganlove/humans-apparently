"""Scene builders for Derinkuyu Stage 1 hero stills, thumbnails, and Episode 001 shots."""
from __future__ import annotations

import math


def reset_blender_scene(bpy_mod) -> None:
    bpy_mod.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy_mod.context.scene
    # Filmic / AgX neutral color management for warm tactile highlights without neon clipping
    view_settings = scene.view_settings
    available_transforms = [i.identifier for i in view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in available_transforms:
        view_settings.view_transform = "AgX"
    elif "Filmic" in available_transforms:
        view_settings.view_transform = "Filmic"
    view_settings.exposure = 0.15


def configure_render_engine(bpy_mod, profile_cfg: dict) -> dict:
    scene = bpy_mod.context.scene
    engine = profile_cfg.get("engine", "CYCLES")
    scene.render.engine = engine
    scene.render.resolution_x = int(profile_cfg.get("resolution_x", 1920))
    scene.render.resolution_y = int(profile_cfg.get("resolution_y", 1080))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(profile_cfg.get("fps", 30))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    hw_info = {"engine": engine, "device_used": "CPU", "denoiser_used": "NONE"}

    if engine == "CYCLES":
        cycles = scene.cycles
        cycles.samples = int(profile_cfg.get("samples", 48))
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = float(profile_cfg.get("adaptive_threshold", 0.03))
        cycles.max_bounces = 4
        cycles.diffuse_bounces = 2
        cycles.glossy_bounces = 2
        cycles.transmission_bounces = 2
        cycles.volume_bounces = 0
        cycles.sample_clamp_direct = 8.0
        cycles.sample_clamp_indirect = 3.2
        cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        cycles.filter_width = 1.35

        # Probe actual GPU (OPTIX / CUDA) before assuming availability
        gpu_found = False
        prefs = bpy_mod.context.preferences.addons["cycles"].preferences
        for compute_type in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = compute_type
                devs = prefs.get_devices_for_type(compute_type)
                if devs:
                    for d in devs:
                        d.use = True
                    cycles.device = "GPU"
                    hw_info["device_used"] = f"GPU:{compute_type}"
                    gpu_found = True
                    break
            except Exception:
                continue
        if not gpu_found:
            cycles.device = "CPU"
            # Section 4: use reduced-quality Cycles settings when no GPU is present for major resource savings
            cycles.samples = min(cycles.samples, 9)
            cycles.adaptive_threshold = max(cycles.adaptive_threshold, 0.06)
            cycles.max_bounces = 2
            cycles.diffuse_bounces = 1
            cycles.glossy_bounces = 1
            cycles.transmission_bounces = 1

        denoisers = [i.identifier for i in cycles.bl_rna.properties["denoiser"].enum_items]
        if profile_cfg.get("use_denoising", True) and denoisers:
            cycles.use_denoising = True
            preferred = profile_cfg.get("denoiser", "OPENIMAGEDENOISE")
            cycles.denoiser = preferred if preferred in denoisers else denoisers[0]
            hw_info["denoiser_used"] = cycles.denoiser
        else:
            cycles.use_denoising = False
    elif engine == "BLENDER_EEVEE":
        scene.eevee.taa_render_samples = int(profile_cfg.get("taa_render_samples", 16))
        scene.eevee.use_gtao = True
        scene.eevee.use_bloom = False  # Explicitly avoid artificial cinematic glow

    return hw_info


def build_audition_still_01_chamber(bpy_mod, bmesh_mod) -> None:
    """Still 1: Atmospheric underground storage & winery chamber carved in volcanic tuff."""
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_amphora,
        create_carved_pillar,
        create_oil_lamp_sconce,
        create_rock_slab,
        create_woven_basket,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    # Carved floor, irregular vaulted ceiling, and rock walls
    create_rock_slab(bpy_mod, bmesh_mod, "Floor", (9.5, 11.0, 0.5), (0.0, 1.5, -0.25), mats["tuff_interior"], subdiv=5, perturb=0.035, seed=1.1)
    create_rock_slab(bpy_mod, bmesh_mod, "Ceiling", (9.8, 11.5, 0.9), (0.0, 1.5, 3.35), mats["tuff_interior"], subdiv=5, perturb=0.14, seed=2.3)
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_Left", (0.9, 11.5, 3.8), (-4.1, 1.5, 1.6), mats["tuff_interior"], subdiv=5, perturb=0.12, seed=3.4)
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_Right", (0.9, 11.5, 3.8), (4.1, 1.5, 1.6), mats["tuff_interior"], subdiv=5, perturb=0.12, seed=4.5)
    # Back wall with dark receding arched passage on right
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_Back_L", (5.4, 0.9, 3.8), (-1.6, 6.4, 1.6), mats["tuff_interior"], subdiv=4, perturb=0.11, seed=5.2)
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_Back_R", (1.8, 0.9, 3.8), (3.4, 6.4, 1.6), mats["tuff_interior"], subdiv=4, perturb=0.11, seed=6.1)
    create_rock_slab(bpy_mod, bmesh_mod, "Arch_Lintel", (2.6, 1.0, 1.3), (1.8, 6.35, 2.85), mats["tuff_interior"], subdiv=4, perturb=0.09, seed=7.0)
    create_rock_slab(bpy_mod, bmesh_mod, "Deep_Corridor_Back", (4.0, 0.8, 3.8), (1.8, 9.4, 1.6), mats["tuff_interior"], subdiv=3, perturb=0.10, seed=8.1)

    # Carved rock support pillars & low storage bench
    create_carved_pillar(bpy_mod, "Pillar_FG_L", (-1.85, 1.2, 1.55), height=3.2, radius=0.46, material=mats["tuff_interior"], seed=1.9)
    create_carved_pillar(bpy_mod, "Pillar_MG_R", (1.95, 3.6, 1.55), height=3.2, radius=0.44, material=mats["tuff_interior"], seed=2.9)
    create_rock_slab(bpy_mod, bmesh_mod, "StorageBench_L", (1.2, 4.8, 0.55), (-3.1, 2.8, 0.26), mats["tuff_interior"], subdiv=3, perturb=0.04, seed=9.2)
    # Carved wine pressing vat in corner
    create_rock_slab(bpy_mod, bmesh_mod, "WineVat_Rim", (1.6, 1.4, 0.65), (-2.6, 5.1, 0.32), mats["tuff_interior"], subdiv=3, perturb=0.03, seed=4.1)

    # Terracotta storage amphorae & reed baskets
    amphora_coords = [
        (-2.95, 1.6, 0.54, 0.72),
        (-3.15, 2.35, 0.54, 0.66),
        (-2.85, 3.15, 0.54, 0.76),
        (-1.25, 4.85, 0.0, 0.86),
        (-0.75, 5.15, 0.0, 0.78),
        (2.75, 2.4, 0.0, 0.82),
    ]
    for idx, (ax, ay, az, sc) in enumerate(amphora_coords):
        create_amphora(bpy_mod, f"Amphora_{idx}", (ax, ay, az), scale=sc, material=mats["terracotta"])

    create_woven_basket(bpy_mod, "Basket_01", (-2.15, 2.1, 0.0), radius=0.32, height=0.36, material=mats["basket_reed"])
    create_woven_basket(bpy_mod, "Basket_02", (2.55, 3.25, 0.0), radius=0.28, height=0.42, material=mats["basket_reed"])

    # Warm oil-lamp sconces mounted cleanly clear of pillar surfaces + subtle distant corridor glow
    create_oil_lamp_sconce(bpy_mod, "Sconce_PillarL", (-1.30, 0.62, 1.82), mats["terracotta"], mats["lamp_flame"], energy=70.0)
    create_oil_lamp_sconce(bpy_mod, "Sconce_WallL", (-3.35, 3.8, 1.95), mats["terracotta"], mats["lamp_flame"], energy=65.0)
    create_oil_lamp_sconce(bpy_mod, "Sconce_PillarR", (1.40, 3.05, 1.78), mats["terracotta"], mats["lamp_flame"], energy=68.0)
    create_oil_lamp_sconce(bpy_mod, "Sconce_DeepPass", (1.85, 8.1, 1.55), mats["terracotta"], mats["lamp_flame"], energy=55.0)

    create_camera_rig(
        bpy_mod,
        "Cam_Still01",
        start_loc=(0.35, -3.35, 1.52),
        target_loc=(-0.35, 3.85, 1.32),
        lens_mm=28.0,
        fstop=4.5,
    )


def build_audition_still_02_cutaway(bpy_mod, bmesh_mod) -> None:
    """Still 2: Architectural subterranean cutaway distinguishing ~40-50m rooms from ~85m deep well."""
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_amphora,
        create_human_silhouette,
        create_oil_lamp_sconce,
        create_rock_slab,
        create_rolling_stone_door,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "technical_cutaway")

    # Surface = z=6.2; Occupied chambers = z=4.8 down to z=-5.5 (~45m); Deep well shaft reaches z=-14.6 (~85m)
    create_rock_slab(bpy_mod, bmesh_mod, "SurfaceTerrain", (30.0, 8.0, 0.9), (-0.5, 1.6, 6.2), mats["tuff_surface"], subdiv=5, perturb=0.12, seed=1.2)

    # Sunlit Cappadocian stone village houses & volcanic tuff cones on surface
    house_specs = [(-6.8, 1.1, 2.0, 1.5, 1.25), (-4.1, 1.4, 2.5, 1.6, 1.55), (-1.1, 1.2, 2.1, 1.5, 1.35), (3.8, 1.3, 2.3, 1.5, 1.40)]
    for i, (hx, hy, hw, hd, hh) in enumerate(house_specs):
        create_rock_slab(bpy_mod, bmesh_mod, f"VillageHouse_{i}", (hw, hd, hh), (hx, hy, 6.65 + hh * 0.48), mats["tuff_surface"], subdiv=2, perturb=0.02, seed=i)
    for i, (cx, cy, cr, ch) in enumerate([(-9.6, 2.2, 1.2, 3.2), (7.2, 2.0, 1.35, 3.6), (9.2, 2.5, 0.95, 2.6)]):
        bpy_mod.ops.mesh.primitive_cone_add(vertices=18, radius1=cr, radius2=cr * 0.22, depth=ch, location=(cx, cy, 6.55 + ch * 0.48))
        cone = bpy_mod.context.active_object
        cone.name = f"TuffCone_{i}"
        cone.data.materials.append(mats["tuff_surface"])

    # Dark geological cross-section mass behind open cutaway chambers
    create_rock_slab(bpy_mod, bmesh_mod, "GeologicalMass_Back", (30.0, 3.0, 22.5), (-0.5, 3.2, -5.0), mats["cutaway_section"], subdiv=4, perturb=0.08, seed=4.4)

    # Clean sectional rock strata framing left/right flanks, floor slabs, and unexcavated lower bedrock around deep well
    strata_blocks = [
        ("Strata_LeftFlank", (-10.4, 0.8, -4.5), (6.8, 2.4, 21.0)),
        ("Strata_Floor_1", (-3.0, 0.8, 3.75), (8.4, 2.2, 0.55)),
        ("Strata_Floor_2", (-2.6, 0.8, 1.25), (8.8, 2.2, 0.58)),
        ("Strata_Floor_3", (-2.6, 0.8, -1.35), (8.8, 2.2, 0.58)),
        ("Strata_Floor_4", (-2.6, 0.8, -3.95), (8.4, 2.2, 0.60)),
        ("Strata_DeepBedrock_L", (-4.2, 0.8, -10.8), (10.2, 2.4, 8.6)),
        ("Strata_DeepBedrock_R", (6.6, 0.8, -10.8), (8.8, 2.4, 8.6)),
        ("Strata_RightFlank", (7.2, 0.8, 0.4), (8.2, 2.4, 11.4)),
    ]
    for bname, bloc, bsz in strata_blocks:
        create_rock_slab(bpy_mod, bmesh_mod, bname, bsz, bloc, mats["cutaway_section"], subdiv=3, perturb=0.05, seed=hash(bname) % 13)

    # Excavated multi-level chamber interiors glowing warmly inside cutaway
    chambers = [
        ("Lvl1_StablesWinery", (-4.2, 1.5, 4.9), (4.6, 1.8, 1.55), 110.0),
        ("Lvl2_BarrelSchool", (-1.8, 1.5, 2.5), (5.4, 1.8, 1.65), 130.0),
        ("Lvl3_StorageCellar", (-4.5, 1.5, -0.05), (3.8, 1.8, 1.60), 110.0),
        ("Lvl4_RefugeQuarters", (0.0, 1.5, -0.05), (3.4, 1.8, 1.60), 105.0),
        ("Lvl5_PassageHall", (-2.8, 1.5, -2.65), (4.8, 1.8, 1.60), 115.0),
        ("Lvl7_CruciformChurch", (-2.2, 1.5, -5.35), (5.6, 2.0, 1.85), 145.0),
    ]
    for cname, (cx, cy, cz), (cw, cd, ch), pwr in chambers:
        create_rock_slab(bpy_mod, bmesh_mod, cname + "_Back", (cw, 0.25, ch), (cx, cy + 0.75, cz), mats["tuff_interior"], subdiv=3, perturb=0.04, seed=2.1)
        create_rock_slab(bpy_mod, bmesh_mod, cname + "_Floor", (cw, cd, 0.20), (cx, cy, cz - ch * 0.5), mats["tuff_interior"], subdiv=2, perturb=0.02, seed=3.1)
        create_oil_lamp_sconce(bpy_mod, cname + "_Lamp", (cx - cw * 0.18, cy + 0.25, cz + 0.22), mats["terracotta"], mats["lamp_flame"], energy=pwr)

    # Props, circular doors & scale silhouettes inside chambers
    create_amphora(bpy_mod, "Cut_Amph1", (-5.4, 1.2, 4.18), scale=0.55, material=mats["terracotta"])
    create_amphora(bpy_mod, "Cut_Amph2", (-5.1, 1.2, -0.82), scale=0.58, material=mats["terracotta"])
    create_rolling_stone_door(bpy_mod, bmesh_mod, "Cut_Door1", (0.95, 1.1, 2.25), radius=0.55, thickness=0.24, material=mats["stone_door"])
    create_rolling_stone_door(bpy_mod, bmesh_mod, "Cut_Door2", (-0.35, 1.1, -2.90), radius=0.55, thickness=0.24, material=mats["stone_door"])
    create_human_silhouette(bpy_mod, "Cut_Fig1", (-2.4, 1.1, 1.72), 0.4, mats["garment_wool"], mats["garment_cloak"], mats["skin_shadowed"], height=1.05)
    create_human_silhouette(bpy_mod, "Cut_Fig2", (-2.2, 1.1, -6.22), -0.3, mats["garment_wool"], mats["garment_cloak"], mats["skin_shadowed"], height=1.05)

    # Visual joke: tiny framed window carved into lower rock looking straight into solid stone
    create_rock_slab(bpy_mod, bmesh_mod, "GagWindow_Frame", (0.65, 0.18, 0.75), (-7.2, 0.5, -2.65), mats["aged_wood"], subdiv=1, perturb=0.0)

    # Vertical 55m Ventilation + Water Shaft (x = 2.15, from surface z=6.6 down to z=-7.8)
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.40, depth=14.6, location=(2.15, 1.1, -0.6))
    shaft55 = bpy_mod.context.active_object
    shaft55.name = "VentilationWaterShaft_55m"
    shaft55.data.materials.append(mats["tuff_interior"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.075, depth=14.4, location=(2.15, 0.65, -0.6))
    teal_line = bpy_mod.context.active_object
    teal_line.name = "TealShaftMarker_55m"
    teal_line.data.materials.append(mats["archival_teal"])

    # Deeper narrow water well extending from 7th floor (z=-5.6) through unexcavated bedrock to ~85m (z=-14.6)
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.30, depth=9.2, location=(1.55, 1.1, -10.1))
    deep_well = bpy_mod.context.active_object
    deep_well.name = "DeepWell_85m"
    deep_well.data.materials.append(mats["tuff_interior"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.52, depth=0.65, location=(1.55, 0.90, -14.6))
    aquifer = bpy_mod.context.active_object
    aquifer.name = "DeepWell_WaterTable"
    aquifer.data.materials.append(mats["water_deep"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.06, depth=9.0, location=(1.55, 0.62, -10.1))
    teal_well = bpy_mod.context.active_object
    teal_well.name = "TealWellMarker_85m"
    teal_well.data.materials.append(mats["archival_teal"])

    # Framed to show sunlit surface village + tuff cones at top AND ~85m aquifer at bottom
    create_camera_rig(
        bpy_mod,
        "Cam_Still02_Cutaway",
        start_loc=(-0.6, -39.5, -2.8),
        target_loc=(-0.6, 1.0, -3.1),
        lens_mm=29.0,
        fstop=8.0,
    )


def build_audition_still_03_stone_door(bpy_mod, bmesh_mod) -> None:
    """Still 3: Historical inhabitant beside circular rolling stone door + tiny parcel gag."""
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_human_silhouette,
        create_oil_lamp_sconce,
        create_rock_slab,
        create_rolling_stone_door,
        create_tiny_parcel,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    # Threshold chamber & narrow single-file passage beyond
    create_rock_slab(bpy_mod, bmesh_mod, "Floor", (7.5, 10.5, 0.5), (0.0, 1.5, -0.25), mats["tuff_interior"], subdiv=5, perturb=0.03, seed=2.2)
    create_rock_slab(bpy_mod, bmesh_mod, "Ceiling", (7.8, 10.5, 0.8), (0.0, 1.5, 3.05), mats["tuff_interior"], subdiv=5, perturb=0.11, seed=3.3)
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_L", (0.9, 10.5, 3.5), (-3.2, 1.5, 1.45), mats["tuff_interior"], subdiv=4, perturb=0.10, seed=4.4)
    create_rock_slab(bpy_mod, bmesh_mod, "Wall_R", (0.9, 10.5, 3.5), (3.2, 1.5, 1.45), mats["tuff_interior"], subdiv=4, perturb=0.10, seed=5.5)

    # Defensive threshold wall at y=2.4 with narrow single-person doorway (width 0.86m) + recessed door slot on right
    create_rock_slab(bpy_mod, bmesh_mod, "Threshold_LeftPier", (2.55, 0.75, 3.4), (-1.70, 2.4, 1.45), mats["tuff_interior"], subdiv=4, perturb=0.07, seed=6.6)
    create_rock_slab(bpy_mod, bmesh_mod, "Threshold_RightPier_Front", (2.15, 0.30, 3.4), (1.75, 2.02, 1.45), mats["tuff_interior"], subdiv=4, perturb=0.06, seed=7.7)
    create_rock_slab(bpy_mod, bmesh_mod, "Threshold_RightPier_Back", (2.15, 0.30, 3.4), (1.75, 2.86, 1.45), mats["tuff_interior"], subdiv=4, perturb=0.06, seed=8.8)
    create_rock_slab(bpy_mod, bmesh_mod, "Threshold_Lintel", (2.4, 0.90, 1.25), (0.0, 2.42, 2.48), mats["tuff_interior"], subdiv=4, perturb=0.07, seed=9.9)

    # Narrow receding corridor behind doorway
    create_rock_slab(bpy_mod, bmesh_mod, "NarrowPass_L", (0.6, 5.0, 2.6), (-0.75, 5.2, 1.15), mats["tuff_interior"], subdiv=3, perturb=0.07, seed=1.5)
    create_rock_slab(bpy_mod, bmesh_mod, "NarrowPass_R", (0.6, 5.0, 2.6), (0.75, 5.2, 1.15), mats["tuff_interior"], subdiv=3, perturb=0.07, seed=2.5)
    create_rock_slab(bpy_mod, bmesh_mod, "NarrowPass_Back", (3.0, 0.6, 2.8), (0.0, 7.6, 1.2), mats["tuff_interior"], subdiv=3, perturb=0.08, seed=3.5)

    # Enormous circular stone door (~1.72m tall, radius 0.86m) rolled partially out of its recessed wall slot, zero wall clipping!
    create_rolling_stone_door(
        bpy_mod,
        bmesh_mod,
        "CircularStoneDoor_Hero",
        location=(0.56, 2.44, 0.86),
        radius=0.86,
        thickness=0.42,
        hole_radius=0.095,
        rotation_euler=(0.0, 0.35, 0.0),
        material=mats["stone_door"],
    )

    # Historical inhabitant silhouette (~1.70m) standing on the protected side for unmistakable human scale
    create_human_silhouette(
        bpy_mod,
        "Inhabitant_ScaleFigure",
        location=(-0.82, 1.68, 0.0),
        yaw_rad=-0.48,
        wool_mat=mats["garment_wool"],
        cloak_mat=mats["garment_cloak"],
        skin_mat=mats["skin_shadowed"],
        height=1.70,
        reach_arm=True,
    )

    # Subtle Section 16/18 visual gag: tiny parcel waiting politely on the corridor floor beside the threshold
    create_tiny_parcel(bpy_mod, "TinyParcel_Gag", (-0.18, 1.88, 0.0), mats["parcel_paper"], mats["aged_wood"])

    # Warm oil-lamp sconces illuminating stone door relief, figure silhouette, and receding single-file corridor
    create_oil_lamp_sconce(bpy_mod, "DoorSconce_FG_L", (-2.45, 0.65, 1.78), mats["terracotta"], mats["lamp_flame"], energy=95.0)
    create_oil_lamp_sconce(bpy_mod, "DoorSconce_FG_R", (2.25, 0.55, 1.82), mats["terracotta"], mats["lamp_flame"], energy=80.0)
    create_oil_lamp_sconce(bpy_mod, "CorridorSconce_Deep", (-0.36, 5.6, 1.52), mats["terracotta"], mats["lamp_flame"], energy=55.0)

    create_camera_rig(
        bpy_mod,
        "Cam_Still03_StoneDoor",
        start_loc=(-0.38, -2.55, 1.32),
        target_loc=(0.12, 2.35, 0.98),
        lens_mm=32.0,
        fstop=4.0,
    )
