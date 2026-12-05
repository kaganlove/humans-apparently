"""V3 Scene builders for Derinkuyu Stage 1 hero stills, Candidate A documentary thumbnail, and representative motion preview."""
from __future__ import annotations

import math
from typing import List, Optional, Tuple


def reset_blender_scene(bpy_mod, exposure: float = 0.25) -> None:
    bpy_mod.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy_mod.context.scene
    view_settings = scene.view_settings
    available_transforms = [i.identifier for i in view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in available_transforms:
        view_settings.view_transform = "AgX"
        try:
            view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    elif "Filmic" in available_transforms:
        view_settings.view_transform = "Filmic"
    view_settings.exposure = exposure


def configure_render_engine(bpy_mod, profile_cfg: dict) -> dict:
    scene = bpy_mod.context.scene
    engine = profile_cfg.get("engine", "CYCLES")
    available_engines = {e.identifier for e in bpy_mod.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if engine == "BLENDER_EEVEE" and "BLENDER_EEVEE_NEXT" in available_engines:
        engine = "BLENDER_EEVEE_NEXT"
    scene.render.engine = engine
    scene.render.resolution_x = int(profile_cfg.get("resolution_x", 1920))
    scene.render.resolution_y = int(profile_cfg.get("resolution_y", 1080))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(profile_cfg.get("fps", 30))
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    hw_info = {"engine": engine, "device_used": "CPU", "denoiser_used": "NONE"}

    if engine == "CYCLES":
        cycles = scene.cycles
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = float(profile_cfg.get("adaptive_threshold", 0.035))
        cycles.adaptive_min_samples = min(6, int(profile_cfg.get("cpu_samples", 14)))
        cycles.volume_bounces = 0
        cycles.sample_clamp_direct = 9.0
        cycles.sample_clamp_indirect = 3.2
        cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        cycles.filter_width = 1.28

        gpu_found = False
        compute_used = "CPU"
        prefs = bpy_mod.context.preferences.addons["cycles"].preferences
        for compute_type in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = compute_type
                devs = prefs.get_devices_for_type(compute_type)
                if devs:
                    for d in devs:
                        d.use = True
                    cycles.device = "GPU"
                    compute_used = compute_type
                    hw_info["device_used"] = f"GPU:{compute_type}"
                    gpu_found = True
                    break
            except Exception:
                continue

        if gpu_found:
            cycles.samples = int(profile_cfg.get("samples", 64))
            cycles.max_bounces = 4
            cycles.diffuse_bounces = 2
            cycles.glossy_bounces = 2
            cycles.transmission_bounces = 2
        else:
            cycles.device = "CPU"
            cycles.samples = int(profile_cfg.get("cpu_samples", min(int(profile_cfg.get("samples", 14)), 14)))
            cycles.max_bounces = 2
            cycles.diffuse_bounces = 1
            cycles.glossy_bounces = 1
            cycles.transmission_bounces = 1
        hw_info["samples_used"] = cycles.samples

        if profile_cfg.get("use_denoising", True):
            cand_denoisers = ("OPTIX", "OPENIMAGEDENOISE") if compute_used == "OPTIX" else ("OPENIMAGEDENOISE",)
            for dn in cand_denoisers:
                try:
                    cycles.use_denoising = True
                    cycles.denoiser = dn
                    if hasattr(cycles, "denoising_input_passes"):
                        cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
                    if hasattr(cycles, "denoising_prefilter"):
                        cycles.denoising_prefilter = "ACCURATE"
                    hw_info["denoiser_used"] = dn
                    break
                except Exception:
                    cycles.use_denoising = False
        else:
            cycles.use_denoising = False

    elif "EEVEE" in engine:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = int(profile_cfg.get("taa_render_samples", 12))
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = False

    return hw_info


def _keyframe_subtle_lamp_flicker(bpy_mod, frame_start: int, frame_end: int) -> None:
    """Apply restrained, temporally smooth (<5%) warm breath to interior point lamps for motion preview stability."""
    for idx, lt in enumerate(bpy_mod.data.lights):
        if lt.type != "POINT":
            continue
        base_e = float(lt.energy)
        for f in range(frame_start, frame_end + 1, 6):
            phase = 0.35 * f + idx * 1.7
            lt.energy = base_e * (1.0 + 0.042 * math.sin(phase) + 0.018 * math.cos(phase * 1.9))
            lt.keyframe_insert(data_path="energy", frame=f)


# ---------------------------------------------------------------------------
# STILL 01 — Multi-Mineral Carved Volcanic Tuff Winery & Storage Cavern (V3)
# ---------------------------------------------------------------------------
def build_audition_still_01_chamber(
    bpy_mod,
    bmesh_mod,
    animate_frames: Optional[Tuple[int, int]] = None,
) -> None:
    """Still 1 (V3): Chiaroscuro rock-cut Derinkuyu winery & storage hall with cool shaft bounce, soot plumes & contact shadows."""
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_arched_tunnel_passage,
        create_carved_cavern_shell,
        create_carved_lamp_niche,
        create_contact_shadow_disc,
        create_in_situ_rock_pier,
        create_pithos_jar,
        create_rock_slab,
        create_tiny_parcel,
        create_wine_pressing_vat,
        create_woven_basket,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod, exposure=0.22)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    end_arches = [
        (-1.25, 0.88, 2.12),   # Left rear arch -> ascending curved stone staircase + cool ventilation shaft light
        (1.80, 0.84, 1.96),    # Right rear arch -> deeper receding storage gallery
    ]
    create_carved_cavern_shell(
        bpy_mod,
        "Chamber01",
        width=7.6,
        length=9.2,
        height=2.92,
        y_start=-2.4,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        double_vault=True,
        end_openings=end_arches,
        seed=1.4,
    )

    create_arched_tunnel_passage(
        bpy_mod,
        "RearStairTunnel_L",
        start_loc=(-1.25, 6.55, 0.02),
        length=4.4,
        width=1.72,
        height=2.12,
        slope_z=0.92,
        curve_x=-0.55,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        num_steps=8,
        seed=2.7,
    )
    create_rock_slab(
        bpy_mod, bmesh_mod, "StairBendBack_L", (3.6, 0.6, 3.8), (-1.85, 11.1, 2.1),
        mats["tuff_interior"], subdiv=4, perturb=0.12, seed=4.2,
    )

    create_arched_tunnel_passage(
        bpy_mod,
        "RearGalleryTunnel_R",
        start_loc=(1.80, 6.55, 0.0),
        length=4.8,
        width=1.66,
        height=1.96,
        slope_z=-0.38,
        curve_x=0.45,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        num_steps=5,
        seed=5.1,
    )
    create_rock_slab(
        bpy_mod, bmesh_mod, "GalleryBack_R", (3.6, 0.6, 3.6), (2.3, 11.4, 1.1),
        mats["tuff_interior"], subdiv=4, perturb=0.12, seed=6.3,
    )

    # In-situ trapezoidal rock-cut piers + feathered basal contact shadow collars
    create_in_situ_rock_pier(
        bpy_mod, "Pier_FG_Left", (-1.68, 1.15, 0.0), height=2.82, base_rx=0.48, base_ry=0.52,
        material=mats["tuff_interior"], seed=1.9,
    )
    create_contact_shadow_disc(bpy_mod, "AO_Pier_FG", (-1.68, 1.15, 0.008), 0.72, 0.76, mats["soft_shadow"])

    create_in_situ_rock_pier(
        bpy_mod, "Pier_MG_Center", (0.32, 4.45, 0.0), height=2.76, base_rx=0.44, base_ry=0.48,
        material=mats["tuff_interior"], seed=3.3,
    )
    create_contact_shadow_disc(bpy_mod, "AO_Pier_MG", (0.32, 4.45, 0.008), 0.68, 0.70, mats["soft_shadow"])

    # Left provision storage bench + weathered timber shelf planks; Right active grape-pressing vat (sirahane) + must!
    create_rock_slab(
        bpy_mod, bmesh_mod, "CarvedBench_Left", (1.15, 4.4, 0.48), (-3.25, 2.75, 0.22),
        mats["tuff_interior"], subdiv=5, perturb=0.052, seed=7.4,
    )
    create_wine_pressing_vat(
        bpy_mod, "WinePressingVat_Right", (2.42, 3.35, -0.01), mats["tuff_interior"], mats["wine_must"],
    )
    create_contact_shadow_disc(bpy_mod, "AO_VatCatch", (1.44, 2.93, 0.008), 0.48, 0.48, mats["soft_shadow"])

    # Leaning wooden grape-treading / mash paddle resting against pressing vat rim (storytelling!)
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.026, depth=1.52, location=(1.62, 3.72, 0.72))
    paddle = bpy_mod.context.active_object
    paddle.name = "WineryMashPaddle"
    paddle.rotation_euler = (0.14, 0.34, -0.22)
    paddle.data.materials.append(mats["aged_wood"])

    # Aged timber amphora rack + wooden plank lid on foreground bench
    for by in (1.68, 2.38):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(2.58, by, 0.14))
        beam = bpy_mod.context.active_object
        beam.scale = (0.98, 0.11, 0.11)
        beam.rotation_euler = (0.0, 0.0, 0.08)
        beam.data.materials.append(mats["aged_wood"])

    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(-2.95, 3.85, 0.48))
    plank = bpy_mod.context.active_object
    plank.scale = (0.62, 0.85, 0.045)
    plank.rotation_euler = (0.0, 0.0, -0.11)
    plank.data.materials.append(mats["aged_wood"])

    vessel_specs = [
        (-2.98, 1.45, 0.46, 0.72, (0.04, 0.02, 0.4), True, True),
        (-3.12, 2.25, 0.46, 0.64, (-0.03, 0.05, 1.2), False, True),
        (-2.92, 3.05, 0.46, 0.78, (0.02, -0.04, 2.1), True, False),
        (-0.96, 0.82, -0.02, 0.62, (0.07, 0.05, 0.8), True, True),
        (-2.12, 5.15, -0.02, 0.92, (0.03, -0.02, 0.5), True, False),
        (-1.42, 5.48, -0.02, 0.80, (-0.05, 0.04, 1.9), False, True),
        (2.68, 1.48, -0.02, 0.86, (0.04, -0.06, 2.6), True, True),
        (2.22, 2.02, 0.19, 0.62, (1.35, 0.12, -0.65), False, True),
        (1.88, 8.20, -0.15, 0.76, (0.0, 0.0, 0.4), False, False),
    ]
    for idx, (vx, vy, vz, vsc, vtilt, has_lid, has_h) in enumerate(vessel_specs):
        create_pithos_jar(
            bpy_mod,
            f"Pithos_{idx:02d}",
            (vx, vy, vz),
            scale=vsc,
            clay_mat=mats["terracotta"],
            lid_mat=mats["aged_wood"] if has_lid else None,
            tilt_rad=vtilt,
            with_handles=has_h,
        )
        if vz < 0.1 and vy < 7.0:
            create_contact_shadow_disc(bpy_mod, f"AO_Pithos_{idx:02d}", (vx, vy, 0.006), 0.34 * vsc, 0.34 * vsc, mats["soft_shadow"])

    for b_idx, (bx, by, br, bh) in enumerate([
        (-2.35, 2.02, 0.30, 0.38),
        (1.52, 2.15, 0.27, 0.33),
        (-2.52, 4.42, 0.34, 0.44),
    ]):
        create_woven_basket(bpy_mod, f"GrainBasket_{b_idx}", (bx, by, -0.015), radius=br, height=bh, material=mats["basket_reed"])
        create_contact_shadow_disc(bpy_mod, f"AO_Basket_{b_idx}", (bx, by, 0.006), br * 1.32, br * 1.32, mats["soft_shadow"])

    create_tiny_parcel(bpy_mod, "ProvisionBundle_01", (-2.90, 3.82, 0.50), mats["garment_linen"], mats["aged_wood"])

    # High-contrast selective warm oil-lamp niches + cool pale ventilation-shaft daylight filtering down the rear stair!
    create_carved_lamp_niche(
        bpy_mod, "Niche_PierFG_Inner", (-1.18, 0.92, 1.72), facing_yaw_rad=-math.pi * 0.72,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=108.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_WallRight_FG", (3.55, 1.75, 1.78), facing_yaw_rad=math.pi * 0.64,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=84.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_PierMG_Front", (0.25, 3.92, 1.68), facing_yaw_rad=math.pi * 0.95,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=88.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_DeepGallery_R", (2.05, 9.35, 1.25), facing_yaw_rad=math.pi * 0.90,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=76.0,
    )

    # Cool slate-blue indirect air-shaft daylight filtering down onto the ascending stone staircase steps!
    shaft_pt = bpy_mod.data.lights.new("VentShaft_CoolDaylight", type="POINT")
    shaft_pt.energy = 135.0
    shaft_pt.color = (0.66, 0.88, 1.0)
    shaft_pt.shadow_soft_size = 0.42
    sobj = bpy_mod.data.objects.new("VentShaft_CoolDaylight", shaft_pt)
    bpy_mod.context.collection.objects.link(sobj)
    sobj.location = (-1.52, 8.85, 2.35)

    # Purposeful lateral-forward camera reveal: glides past the foreground carved pier to unveil the sirahane vat & rear stair
    start_loc = (0.48, -2.18, 1.48) if animate_frames else (0.32, -2.08, 1.46)
    start_tgt = (-0.42, 4.35, 1.26) if animate_frames else (-0.16, 4.65, 1.28)
    end_loc = (-0.08, -1.05, 1.42) if animate_frames else None
    end_tgt = (0.28, 5.15, 1.24) if animate_frames else None
    f0, f1 = animate_frames if animate_frames else (1, 1)
    create_camera_rig(
        bpy_mod,
        "Cam_Still01",
        start_loc=start_loc,
        target_loc=start_tgt,
        lens_mm=28.0,
        fstop=5.2,
        end_loc=end_loc,
        end_target_loc=end_tgt,
        frame_start=f0,
        frame_end=f1,
    )
    if animate_frames:
        _keyframe_subtle_lamp_flicker(bpy_mod, f0, f1)


# ---------------------------------------------------------------------------
# STILL 02 — Stripe-Free Museum Cutaway of Excavated Rooms & Landscape (V3)
# ---------------------------------------------------------------------------
def _carve_cutaway_sdf(x: float, z: float) -> float:
    """Return > 0 inside excavated rectilinear-vaulted rooms, tunnels & shafts; <= 0 inside solid volcanic rock."""
    # Rectilinear-vaulted rock-cut chamber (vertical battered side walls up to 74% height + cambered/barrel ceiling — NOT a bubble!)
    def chamber_val(cx: float, z_floor: float, hw: float, h: float, barrel: bool = False) -> float:
        if z < z_floor - 0.03 or z > z_floor + h + 0.08:
            return -1.0
        # Slight hand-hewn wall irregularity
        wall_wobble = 0.028 * math.sin(z * 4.3 + cx * 1.7)
        dx = max(0.0, abs(x - cx) / hw + wall_wobble)
        wall_split = 0.56 if barrel else 0.76
        if z <= z_floor + h * wall_split:
            # Flat floor + crisp vertical rock-cut walls!
            floor_clip = (z - z_floor) / 0.10
            return min(floor_clip, 1.0 - dx)
        dz = max(0.0, (z - (z_floor + h * wall_split)) / (h * (1.0 - wall_split)))
        arch_exp = 2.1 if barrel else 4.4
        ceil_exp = 1.9 if barrel else 2.8
        return 1.0 - ((dx ** arch_exp) + (dz ** ceil_exp))

    def tunnel_val(x1: float, z1: float, x2: float, z2: float, r: float, curve_bulge: float = 0.0) -> float:
        vx, vz = x2 - x1, z2 - z1
        l2 = vx * vx + vz * vz + 1e-6
        t = max(0.0, min(1.0, ((x - x1) * vx + (z - z1) * vz) / l2))
        px = x1 + t * vx + curve_bulge * math.sin(math.pi * t)
        pz = z1 + t * vz
        dist = math.hypot((x - px) * 0.95, (z - pz) * 0.82)
        return 1.0 - dist / r

    vals = [
        # Rectilinear-vaulted excavated rooms at staggered elevations
        chamber_val(-7.8, 4.45, 2.38, 1.32),                         # L1 West Stables (~8m)
        chamber_val(-2.1, 3.65, 1.92, 1.26),                         # L1 Courtyard Cellar Vestibule (~11m)
        chamber_val(6.3, 4.25, 2.28, 1.34),                          # L1 East Winery & Grape Press (~9m)

        chamber_val(-8.5, 1.95, 1.98, 1.42),                         # L2 Kitchen & Food Prep (~18m)
        chamber_val(-2.9, 1.15, 2.98, 1.68, barrel=True),            # Famous Barrel-Vaulted School Hall (~22m)
        chamber_val(5.9, 1.85, 2.14, 1.34),                          # L2 East Granary (~19m)

        chamber_val(-6.8, -0.55, 2.46, 1.38),                        # L3 West Pithos Cellar (~29m)
        chamber_val(-0.3, -1.25, 1.96, 1.30),                        # L3 Central Rolling-Door Chokepoint (~32m)
        chamber_val(6.7, -0.45, 2.18, 1.34),                         # L3 East Living Quarters (~28m)

        chamber_val(-8.1, -3.05, 2.12, 1.32),                        # L4 Deep West Shelter (~39m)
        chamber_val(-2.5, -3.45, 2.38, 1.38),                        # L4 Central Refuge Hall (~41m)
        chamber_val(5.5, -2.75, 2.00, 1.30),                        # L4 East Cistern Chamber (~38m)

        chamber_val(-3.5, -5.75, 3.28, 1.65),                        # L5/7 Cruciform Underground Church Transept (~48m)
        chamber_val(-3.5, -5.75, 1.32, 2.32, barrel=True),           # Raised Central Nave Vault of Cruciform Church
        chamber_val(1.2, -5.45, 1.36, 1.26),                         # Deep Wellhead Access Chamber (~50m)

        # Diagonal stepped passages & narrow corridors
        tunnel_val(-4.2, 6.25, -2.6, 4.05, 0.33, -0.22),
        tunnel_val(-5.5, 4.70, -3.9, 4.05, 0.31, 0.12),
        tunnel_val(-0.2, 3.95, 4.1, 4.50, 0.29, -0.18),
        tunnel_val(-7.9, 4.50, -8.4, 2.35, 0.31, -0.28),
        tunnel_val(-2.2, 3.70, -2.7, 1.85, 0.34, 0.24),
        tunnel_val(6.2, 4.30, 5.9, 2.25, 0.31, 0.22),
        tunnel_val(-5.7, 1.55, -7.8, 2.15, 0.29, 0.10),
        tunnel_val(0.0, 1.45, 4.0, 2.05, 0.29, -0.16),
        tunnel_val(-4.8, 1.20, -6.3, 0.15, 0.34, -0.22),
        tunnel_val(-1.5, 1.20, -0.5, -0.55, 0.33, 0.20),
        tunnel_val(5.9, 1.90, 6.5, 0.25, 0.31, 0.22),
        tunnel_val(-4.5, -0.25, -2.1, -0.95, 0.30, -0.10),
        tunnel_val(1.5, -0.95, 4.7, -0.20, 0.29, -0.14),
        tunnel_val(-7.0, -0.50, -7.9, -2.45, 0.32, -0.25),
        tunnel_val(-0.9, -1.20, -2.3, -2.75, 0.34, -0.18),
        tunnel_val(6.4, -0.40, 5.6, -2.15, 0.31, 0.22),
        tunnel_val(-4.8, -3.15, -6.2, -2.85, 0.28),
        tunnel_val(-0.3, -3.15, 3.7, -2.55, 0.28, -0.14),
        tunnel_val(-2.9, -3.40, -3.4, -4.65, 0.35, 0.22),
        tunnel_val(-0.3, -5.25, 2.7, -5.15, 0.29),

        # Primary ~55m Vertical Ventilation Shaft (x = +2.85) & West Air Shaft (x = -10.8)
        1.0 - abs(x - 2.85) / 0.38 if (-7.4 <= z <= 6.75) else -1.0,
        1.0 - abs(x - (-10.8)) / 0.24 if (-3.2 <= z <= 6.6) else -1.0,
        tunnel_val(-10.8, 2.25, -10.1, 2.25, 0.22),
        tunnel_val(-10.8, -2.75, -9.9, -2.75, 0.22),

        # Deepest ~85m Water Well Shaft Extending Through Unexcavated Bedrock (x = +2.10)
        1.0 - abs(x - 2.10) / 0.28 if (-14.2 <= z <= -5.2) else -1.0,
        chamber_val(2.10, -14.55, 0.85, 0.70),
    ]
    return max(vals)


def _surface_elevation(x: float) -> float:
    return 6.25 + 0.34 * math.sin(x * 0.22 + 0.5) + 0.16 * math.cos(x * 0.58 - 0.3)


def build_audition_still_02_cutaway(
    bpy_mod,
    bmesh_mod,
    thumbnail_framing: bool = False,
    animate_frames: Optional[Tuple[int, int]] = None,
) -> None:
    """Still 2 (V3): Stripe-free geological cutaway with rectilinear excavated halls, Cappadocian sky/mesas & village."""
    from src.assets.character import create_historical_inhabitant
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_cappadocian_village_house,
        create_fairy_chimney_hoodoo,
        create_pithos_jar,
        create_rock_slab,
        create_rolling_stone_door,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod, exposure=0.28 if thumbnail_framing else 0.24)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "documentary_thumbnail_cutaway" if thumbnail_framing else "technical_cutaway")

    half_span = 19.2 if thumbnail_framing else 15.6

    # 0. Atmospheric Cappadocian Sky Backdrop + Layered Distant Volcanic Mesa Ridge (clipped cleanly to rock block width!)
    bpy_mod.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 9.8, 10.6), rotation=(math.pi * 0.5, 0.0, 0.0))
    sky_plane = bpy_mod.context.active_object
    sky_plane.name = "CappadociaSkyBackdrop"
    sky_plane.scale = (half_span * 2.0, 9.4, 1.0)
    sky_plane.visible_shadow = False
    sky_plane.data.materials.append(mats["sky_daylight"] if thumbnail_framing else mats["sky_museum"])

    nx_m = 64
    m_verts = []
    for ix in range(nx_m):
        mx = -half_span + (half_span * 2.0) * (ix / (nx_m - 1))
        mesa_h = (
            7.45
            + 0.85 * math.tanh(2.2 * math.sin(mx * 0.19 + 0.8))
            + 0.35 * math.cos(mx * 0.48)
            + 0.12 * math.sin(mx * 1.7)
        )
        m_verts.append((mx, 8.4, 5.9))
        m_verts.append((mx, 8.4, mesa_h))
    m_faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(nx_m - 1)]
    m_mesh = bpy_mod.data.meshes.new("DistantMesa_Mesh")
    m_mesh.from_pydata(m_verts, [], m_faces)
    m_mesh.update()
    m_obj = bpy_mod.data.objects.new("DistantMesaRidge", m_mesh)
    bpy_mod.context.collection.objects.link(m_obj)
    m_obj.data.materials.append(mats["distant_mesa"])

    # 1. Sculpted Rolling Cappadocian Surface Terrain Deck
    nx_t, ny_t = 96, 28
    t_verts = []
    for iy in range(ny_t):
        y = -0.15 + 8.6 * (iy / (ny_t - 1))
        for ix in range(nx_t):
            x = -(half_span + 0.4) + (half_span * 2.0 + 0.8) * (ix / (nx_t - 1))
            z_top = _surface_elevation(x) + 0.32 * (iy / (ny_t - 1)) + 0.08 * math.sin(x * 1.3 + y * 1.1)
            t_verts.append((x, y, z_top))
    t_faces = []
    for iy in range(ny_t - 1):
        for ix in range(nx_t - 1):
            v0 = iy * nx_t + ix
            t_faces.append((v0, v0 + 1, v0 + nx_t + 1, v0 + nx_t))
    base_offset = len(t_verts)
    for ix in range(nx_t):
        x, y, z_top = t_verts[ix]
        t_verts.append((x, y, z_top - 0.44))
    for ix in range(nx_t - 1):
        t_faces.append((ix, base_offset + ix, base_offset + ix + 1, ix + 1))

    t_mesh = bpy_mod.data.meshes.new("SurfaceTerrain_Mesh")
    t_mesh.from_pydata(t_verts, [], t_faces)
    t_mesh.update()
    t_obj = bpy_mod.data.objects.new("SurfaceTerrain", t_mesh)
    bpy_mod.context.collection.objects.link(t_obj)
    for p in t_obj.data.polygons:
        p.use_smooth = True
    t_obj.data.materials.append(mats["tuff_surface"])

    # 2. Enriched Cappadocian Cut-Stone Terraced Village, Courtyard Walls, Chimneys, Hoodoos & Cypress/Olive Trees
    houses = [
        (-9.4, 1.55, (2.4, 1.8, 1.42), 0.10),
        (-6.8, 2.25, (2.1, 1.7, 2.05), -0.06),
        (-4.2, 1.20, (2.9, 1.9, 1.65), -0.04),
        (-1.3, 1.65, (2.3, 1.7, 1.38), 0.11),
        (0.9, 2.15, (2.0, 1.6, 1.88), -0.09),
        (5.1, 1.30, (2.7, 1.8, 1.58), 0.07),
        (7.9, 1.75, (2.3, 1.7, 1.34), -0.07),
        (10.1, 2.35, (1.9, 1.5, 1.22), 0.05),
    ]
    for idx, (hx, hy, hsz, hyaw) in enumerate(houses):
        hz = _surface_elevation(hx) + 0.04
        create_cappadocian_village_house(
            bpy_mod, bmesh_mod, f"VillageHouse_{idx}", (hx, hy, hz), hsz,
            mats["village_masonry"], mats["aged_wood"], mats["cutaway_section"], yaw_rad=hyaw,
        )
        if idx % 2 == 0:
            bpy_mod.ops.mesh.primitive_cylinder_add(
                vertices=12, radius=0.11, depth=0.38,
                location=(hx + hsz[0] * 0.25, hy + 0.1, hz + hsz[2] + 0.22),
            )
            chim = bpy_mod.context.active_object
            chim.data.materials.append(mats["terracotta"])

    for wx, wy, wlen in ((-5.6, 0.75, 2.2), (-2.7, 0.82, 1.8), (3.6, 0.78, 1.9), (6.6, 0.85, 1.7)):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, _surface_elevation(wx) + 0.28))
        cwall = bpy_mod.context.active_object
        cwall.scale = (wlen, 0.22, 0.56)
        cwall.data.materials.append(mats["village_masonry"])

    bpy_mod.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=0.58, depth=0.52, location=(2.85, 0.65, _surface_elevation(2.85) + 0.20)
    )
    wh = bpy_mod.context.active_object
    wh.name = "SurfaceWellhead_55m"
    wh.data.materials.append(mats["village_masonry"])

    hoodoos = [
        (-12.6, 2.5, 1.22, 3.15, 1.1),
        (-10.8, 3.4, 0.92, 2.45, 2.4),
        (-2.6, 3.9, 0.85, 2.25, 3.7),
        (11.2, 2.3, 1.26, 3.25, 4.9),
        (13.0, 3.2, 0.98, 2.55, 6.1),
    ]
    for idx, (fx, fy, fr, fh, fseed) in enumerate(hoodoos):
        create_fairy_chimney_hoodoo(
            bpy_mod, f"FairyChimney_{idx}", (fx, fy, _surface_elevation(fx) + 0.05), fr, fh,
            mats["tuff_surface"], mats["basalt_cap"], seed=fseed,
        )

    for idx, tx in enumerate((-11.5, -8.0, -5.4, -0.2, 3.8, 6.7, 9.3, 12.1)):
        ty = 1.05 + (idx % 3) * 0.75
        tz = _surface_elevation(tx) + 0.05
        if idx % 3 == 1:
            bpy_mod.ops.mesh.primitive_cone_add(vertices=14, radius1=0.34, radius2=0.05, depth=1.85, location=(tx, ty, tz + 0.95))
            cyp = bpy_mod.context.active_object
            cyp.data.materials.append(mats["scrub_foliage"])
        else:
            bpy_mod.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.42, location=(tx, ty, tz + 0.36))
            olive = bpy_mod.context.active_object
            olive.scale = (1.28, 1.12, 0.74)
            olive.data.materials.append(mats["scrub_foliage"])

    # 3. Front Sliced Geological Rock Mass — Irregular Craggy Fracture Face (ZERO horizontal sine stripes!)
    nx_g, nz_g = 248, 168
    x_min, x_max = -half_span, half_span
    z_min = -15.4
    dx_g = (x_max - x_min) / (nx_g - 1)

    sdf_grid = [[0.0] * nx_g for _ in range(nz_g)]
    g_verts: List[List[float]] = []
    for iz in range(nz_g):
        tz = iz / (nz_g - 1)
        for ix in range(nx_g):
            x = x_min + ix * dx_g
            z_top = _surface_elevation(x) - 0.32
            z = z_min + tz * (z_top - z_min)
            s_val = _carve_cutaway_sdf(x, z)
            sdf_grid[iz][ix] = s_val
            rim_bevel = 0.22 * max(0.0, (s_val + 0.18) / 0.22) if s_val > -0.18 else 0.0
            # Irregular multi-directional rock fracture relief (NO periodic horizontal sin(z) bands!)
            crag = 0.045 * math.sin(x * 0.65 + z * 0.58) * math.cos(x * 1.15 - z * 0.82) + 0.022 * math.sin(x * 2.3 - z * 1.9)
            g_verts.append([x, -0.08 + rim_bevel + crag, z])

    quad_kept = [[False] * (nx_g - 1) for _ in range(nz_g - 1)]
    g_faces = []
    for iz in range(nz_g - 1):
        for ix in range(nx_g - 1):
            c_sdf = 0.25 * (
                sdf_grid[iz][ix] + sdf_grid[iz][ix + 1] + sdf_grid[iz + 1][ix] + sdf_grid[iz + 1][ix + 1]
            )
            if c_sdf <= 0.0:
                quad_kept[iz][ix] = True
                v0 = iz * nx_g + ix
                g_faces.append((v0, v0 + 1, v0 + nx_g + 1, v0 + nx_g))

    eps = 0.024
    for iz in range(1, nz_g - 1):
        for ix in range(1, nx_g - 1):
            adj_kept = (
                quad_kept[iz - 1][ix - 1],
                quad_kept[iz - 1][ix],
                quad_kept[iz][ix - 1],
                quad_kept[iz][ix],
            )
            if any(adj_kept) and not all(adj_kept):
                vi = iz * nx_g + ix
                vx, vy, vz = g_verts[vi]
                for _ in range(4):
                    f0 = _carve_cutaway_sdf(vx, vz)
                    if abs(f0) < 1e-3:
                        break
                    gx = (_carve_cutaway_sdf(vx + eps, vz) - _carve_cutaway_sdf(vx - eps, vz)) / (2.0 * eps)
                    gz = (_carve_cutaway_sdf(vx, vz + eps) - _carve_cutaway_sdf(vx, vz - eps)) / (2.0 * eps)
                    g2 = gx * gx + gz * gz
                    if g2 < 1e-6:
                        break
                    step = max(-0.14, min(0.14, f0 / g2))
                    vx -= step * gx
                    vz -= step * gz
                g_verts[vi][0] = vx
                g_verts[vi][1] = 0.16
                g_verts[vi][2] = vz

    g_mesh = bpy_mod.data.meshes.new("GeologicalSectionFront_Mesh")
    g_mesh.from_pydata([tuple(v) for v in g_verts], [], g_faces)
    g_mesh.update()
    g_obj = bpy_mod.data.objects.new("GeologicalSectionFront", g_mesh)
    bpy_mod.context.collection.objects.link(g_obj)
    for p in g_obj.data.polygons:
        p.use_smooth = True
    g_obj.data.materials.append(mats["cutaway_section"])

    # 4. Recessed Carved Volcanic Tuff Cavern Back Wall
    nx_b, nz_b = 140, 96
    b_verts = []
    for iz in range(nz_b):
        z = z_min + (7.0 - z_min) * (iz / (nz_b - 1))
        for ix in range(nx_b):
            x = x_min + (x_max - x_min) * (ix / (nx_b - 1))
            s_val = _carve_cutaway_sdf(x, z)
            depth_y = 0.22 + 1.65 * min(1.0, max(0.0, s_val * 1.7))
            und = 0.08 * math.sin(x * 1.8 + z * 1.9) + 0.04 * math.cos(x * 4.5 - z * 3.6)
            b_verts.append((x, depth_y + und, z))
    b_faces = []
    for iz in range(nz_b - 1):
        for ix in range(nx_b - 1):
            v0 = iz * nx_b + ix
            b_faces.append((v0, v0 + 1, v0 + nx_b + 1, v0 + nx_b))
    b_mesh = bpy_mod.data.meshes.new("CavernInteriorBack_Mesh")
    b_mesh.from_pydata(b_verts, [], b_faces)
    b_mesh.update()
    b_obj = bpy_mod.data.objects.new("CavernInteriorBack", b_mesh)
    bpy_mod.context.collection.objects.link(b_obj)
    for p in b_obj.data.polygons:
        p.use_smooth = True
    b_obj.data.materials.append(mats["tuff_interior"])

    # 5. Architectural Excavated Room Interiors: Flat Floors, Square Rock Piers, Rear Arched Doorways & Warm Illumination!
    chamber_interiors = [
        ("L1_Stables", -7.8, 4.45, 4.6, 1.32, 210.0),
        ("L1_CellarEntry", -2.1, 3.65, 3.7, 1.26, 175.0),
        ("L1_Winery", 6.3, 4.25, 4.4, 1.34, 215.0),
        ("L2_Kitchen", -8.5, 1.95, 3.8, 1.42, 185.0),
        ("L2_BarrelSchool", -2.9, 1.15, 5.8, 1.68, 280.0),
        ("L2_Granary", 5.9, 1.85, 4.1, 1.34, 190.0),
        ("L3_WineCellar", -6.8, -0.55, 4.8, 1.38, 215.0),
        ("L3_GuardJunction", -0.3, -1.25, 3.8, 1.30, 195.0),
        ("L3_EastQuarters", 6.7, -0.45, 4.2, 1.34, 195.0),
        ("L4_WestShelter", -8.1, -3.05, 4.1, 1.32, 185.0),
        ("L4_RefugeHall", -2.5, -3.45, 4.6, 1.38, 220.0),
        ("L4_EastCistern", 5.5, -2.75, 3.9, 1.30, 185.0),
        ("L5_CruciformChurch", -3.5, -5.75, 6.4, 2.18, 295.0),
        ("L5_WellChamber", 1.2, -5.45, 2.6, 1.26, 150.0),
    ]
    f0, f1 = animate_frames if animate_frames else (1, 1)
    light_boost = 1.28 if thumbnail_framing else 1.0
    chamber_lights = []
    for idx, (cname, cx, zf, cw, ch, pwr) in enumerate(chamber_interiors):
        create_rock_slab(
            bpy_mod, bmesh_mod, f"{cname}_Floor", (cw, 1.90, 0.22), (cx, 0.94, zf - 0.08),
            mats["tuff_floor"], subdiv=3, perturb=0.022, seed=idx + 1.5,
        )
        # Dark recessed arched rear doorway + carved square rock-cut wall pilaster inside each room (reads as real architecture!)
        door_x = cx + ((-0.26 * cw) if idx % 2 == 0 else (0.24 * cw))
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(door_x, 1.72, zf + 0.44))
        rdoor = bpy_mod.context.active_object
        rdoor.scale = (0.58, 0.22, 0.88)
        rdoor.data.materials.append(mats["tuff_soot"])

        if cw >= 4.2:
            pil_x = cx + (0.28 * cw if idx % 2 == 0 else -0.28 * cw)
            create_rock_slab(
                bpy_mod, bmesh_mod, f"{cname}_RockPier", (0.34, 0.46, ch * 0.94), (pil_x, 1.15, zf + ch * 0.46),
                mats["tuff_interior"], subdiv=3, perturb=0.025, seed=idx + 4.1,
            )

        lt = bpy_mod.data.lights.new(f"{cname}_WarmLamp", type="POINT")
        full_e = pwr * light_boost
        lt.energy = full_e
        lt.color = (1.0, 0.65, 0.29)
        lt.shadow_soft_size = 0.24
        lo = bpy_mod.data.objects.new(f"{cname}_WarmLamp", lt)
        bpy_mod.context.collection.objects.link(lo)
        lo.location = (cx, 0.84, zf + ch * 0.60)
        chamber_lights.append((cname, zf, lt, full_e))

    # Progressive level-by-level chamber illumination synchronized with cutaway motion!
    if animate_frames and not thumbnail_framing:
        span_f = max(1, f1 - f0)
        for cname, zf, lt, full_e in chamber_lights:
            # Map depth zf in [4.5 .. -5.8] -> normalized reveal delay in [0.0 .. 0.62]
            depth_norm = min(1.0, max(0.0, (4.5 - zf) / 10.3))
            f_on_start = int(round(f0 + span_f * (0.04 + 0.54 * depth_norm)))
            f_on_full = min(f1, f_on_start + max(4, int(round(span_f * 0.22))))
            lt.energy = full_e * (0.85 if depth_norm < 0.12 else 0.14)
            lt.keyframe_insert(data_path="energy", frame=f0)
            if f_on_start > f0:
                lt.energy = full_e * 0.18
                lt.keyframe_insert(data_path="energy", frame=f_on_start)
            lt.energy = full_e
            lt.keyframe_insert(data_path="energy", frame=f_on_full)
            lt.keyframe_insert(data_path="energy", frame=f1)

    # Carved stone livestock mangers in L1 West Stables & stone benches in L2 Barrel School
    for mx in (-8.8, -7.8, -6.9):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(mx, 1.25, 4.66))
        manger = bpy_mod.context.active_object
        manger.scale = (0.56, 0.36, 0.38)
        manger.data.materials.append(mats["tuff_interior"])

    for sx_b in (-4.6, -1.2):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(sx_b, 1.22, 1.32))
        sbench = bpy_mod.context.active_object
        sbench.scale = (1.45, 0.38, 0.32)
        sbench.data.materials.append(mats["tuff_interior"])

    stair_runs = [
        (-3.5, 5.25, -2.5, 4.05),
        (-5.5, 0.95, -6.3, 0.15),
        (-1.1, 0.55, -0.5, -0.55),
        (-1.5, -1.85, -2.3, -2.75),
        (-3.0, -3.95, -3.4, -4.65),
        (6.1, 1.25, 6.5, 0.25),
        (-7.4, -1.35, -7.9, -2.45),
    ]
    for idx, (sx1, sz1, sx2, sz2) in enumerate(stair_runs):
        mx, mz = 0.5 * (sx1 + sx2), 0.5 * (sz1 + sz2)
        lt = bpy_mod.data.lights.new(f"StairGlow_{idx}", type="POINT")
        lt.energy = 82.0 * light_boost
        lt.color = (1.0, 0.62, 0.26)
        lt.shadow_soft_size = 0.16
        lo = bpy_mod.data.objects.new(f"StairGlow_{idx}", lt)
        bpy_mod.context.collection.objects.link(lo)
        lo.location = (mx, 0.55, mz)
        for st_i in range(5):
            ft = (st_i + 0.5) / 5.0
            bpy_mod.ops.mesh.primitive_cube_add(
                size=1.0,
                location=(sx1 + ft * (sx2 - sx1), 0.58, sz1 + ft * (sz2 - sz1) - 0.10),
            )
            step = bpy_mod.context.active_object
            step.scale = (0.34, 0.80, 0.09)
            step.data.materials.append(mats["tuff_floor"])

    for rx in (-4.5, -2.9, -1.3):
        bpy_mod.ops.mesh.primitive_torus_add(
            major_radius=0.95, minor_radius=0.11, major_segments=24, minor_segments=10,
            location=(rx, 0.88, 1.66), rotation=(0.0, math.pi * 0.5, 0.0),
        )
        arch = bpy_mod.context.active_object
        arch.scale = (1.0, 1.25, 0.72)
        arch.data.materials.append(mats["tuff_interior"])

    for px in (-4.5, -2.5):
        create_rock_slab(
            bpy_mod, bmesh_mod, f"ChurchPillar_{px}", (0.38, 0.48, 1.85), (px, 0.90, -4.85),
            mats["tuff_interior"], subdiv=3, perturb=0.03, seed=6.0,
        )

    for idx, (dx, dz) in enumerate([(-0.9, 3.92), (1.3, 1.42), (-1.85, -0.98), (-0.75, -3.18)]):
        create_rolling_stone_door(
            bpy_mod, bmesh_mod, f"CutawayStoneDoor_{idx}", (dx, 0.65, dz),
            radius=0.50, thickness=0.22, hole_radius=0.06, material=mats["stone_door"],
        )

    for idx, (jx, jz) in enumerate([(-8.9, 4.46), (-6.8, 4.46), (5.4, 4.26), (7.0, 4.26), (-7.9, -0.54), (-7.2, -0.54), (-6.4, -0.54), (5.2, 1.86)]):
        create_pithos_jar(bpy_mod, f"CutawayJar_{idx}", (jx, 0.75, jz), scale=0.54, clay_mat=mats["terracotta"], with_handles=False)

    # Clear human-scale references across surface courtyard AND multiple underground levels!
    scale_figures = [
        (-3.2, _surface_elevation(-3.2) + 0.02, 0.95, -0.35),  # Surface village courtyard scale figure
        (6.0, 4.26, 0.78, -0.5),                               # L1 East Winery scale figure
        (-3.2, 1.16, 0.78, 0.4),                               # L2 Barrel-Vaulted School scale figure
        (-5.4, -0.54, 0.78, -0.6),                             # L3 West Cellar scale figure
        (-1.4, -3.44, 0.78, 0.8),                              # L4 Central Refuge Hall scale figure
        (-3.8, -5.74, 0.78, 0.2),                              # L5 Cruciform Church scale figure
    ]
    for idx, (hx, hz, hy, hyaw) in enumerate(scale_figures):
        create_historical_inhabitant(
            bpy_mod, f"ScaleInhabitant_{idx}", (hx, hy, hz), yaw_rad=hyaw, mats=mats, height=1.02, pose="stand_scale",
        )

    # Prominent Archival Teal (#72BDB9) ~55m ventilation shaft + enlarged fresh-air chevrons & lateral branch arrows!
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.095, depth=13.7, location=(2.85, 0.52, -0.35))
    air_line = bpy_mod.context.active_object
    air_line.data.materials.append(mats["archival_teal"])

    for b_idx, (bx1, bx2, bz) in enumerate([(2.85, 4.45, 4.45), (2.85, 4.15, 2.02), (2.85, 4.65, -0.25), (2.85, 3.75, -2.55)]):
        bpy_mod.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=0.058, depth=abs(bx2 - bx1),
            location=(0.5 * (bx1 + bx2), 0.48, bz), rotation=(0.0, math.pi * 0.5, 0.0),
        )
        b_duct = bpy_mod.context.active_object
        b_duct.name = f"AirVentBranch_{b_idx}"
        b_duct.data.materials.append(mats["archival_teal"])
        # Prominent horizontal directional cone showing fresh air branching into each occupied level!
        bpy_mod.ops.mesh.primitive_cone_add(
            vertices=14, radius1=0.16, radius2=0.02, depth=0.34,
            location=(bx2 - 0.18, 0.42, bz), rotation=(0.0, math.pi * 0.5, 0.0),
        )
        b_arr = bpy_mod.context.active_object
        b_arr.name = f"AirVentBranchArrow_{b_idx}"
        b_arr.data.materials.append(mats["archival_teal"])

    for p_idx in range(6):
        z_p0 = 5.95 - p_idx * 2.25
        bpy_mod.ops.mesh.primitive_cone_add(
            vertices=16, radius1=0.29, radius2=0.025, depth=0.52,
            location=(2.85, 0.36, z_p0), rotation=(math.pi, 0.0, 0.0),
        )
        pulse = bpy_mod.context.active_object
        pulse.name = f"AirflowChevron_{p_idx}"
        pulse.data.materials.append(mats["archival_teal"])
        if animate_frames and not thumbnail_framing:
            pulse.location.z = z_p0
            pulse.keyframe_insert(data_path="location", index=2, frame=f0)
            pulse.location.z = z_p0 - 2.25
            pulse.keyframe_insert(data_path="location", index=2, frame=f1)

    # Secondary west ventilation shaft indicator (x = -10.8) for full-network airflow clarity
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.062, depth=9.6, location=(-10.8, 0.52, 1.75))
    west_air = bpy_mod.context.active_object
    west_air.data.materials.append(mats["archival_teal"])
    for wp_i, wz in enumerate((4.6, 1.8, -1.0)):
        bpy_mod.ops.mesh.primitive_cone_add(
            vertices=14, radius1=0.22, radius2=0.02, depth=0.42,
            location=(-10.8, 0.38, wz), rotation=(math.pi, 0.0, 0.0),
        )
        wp = bpy_mod.context.active_object
        wp.name = f"WestAirChevron_{wp_i}"
        wp.data.materials.append(mats["archival_teal"])

    # ~85m Deep Water Well Shaft + Interior-Isolated Cistern Wellhead (contamination protection!)
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.075, depth=9.1, location=(2.10, 0.55, -9.85))
    well_line = bpy_mod.context.active_object
    well_line.data.materials.append(mats["water_deep"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.82, depth=0.40, location=(2.10, 0.65, -14.38))
    aquifer = bpy_mod.context.active_object
    aquifer.data.materials.append(mats["water_deep"])

    # Surface-isolated interior well curb inside L4 East Cistern
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.38, depth=0.44, location=(5.5, 0.85, -2.55))
    iso_well = bpy_mod.context.active_object
    iso_well.name = "SurfaceIsolatedCisternCurb"
    iso_well.data.materials.append(mats["village_masonry"])
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.055, depth=3.8, location=(5.5, 0.55, -4.65))
    iso_water = bpy_mod.context.active_object
    iso_water.data.materials.append(mats["water_deep"])

    if animate_frames and not thumbnail_framing:
        bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.16, depth=0.28, location=(2.10, 0.45, -12.6))
        bucket = bpy_mod.context.active_object
        bucket.name = "WellWaterDrawIndicator"
        bucket.data.materials.append(mats["water_deep"])
        bucket.location.z = -13.4
        bucket.keyframe_insert(data_path="location", index=2, frame=f0)
        bucket.location.z = -7.8
        bucket.keyframe_insert(data_path="location", index=2, frame=f1)

    if thumbnail_framing:
        create_camera_rig(
            bpy_mod,
            "Cam_ThumbnailA_Cutaway",
            start_loc=(-0.95, -26.8, 3.65),
            target_loc=(-0.95, 0.45, 2.05),
            lens_mm=36.0,
            fstop=8.0,
        )
    else:
        # High screen-utilization framing (~82% vertical & horizontal fill across village, rooms, 55m shaft & 85m well)
        end_loc = (-0.65, -30.6, -2.55) if animate_frames else None
        end_tgt = (-0.65, 0.5, -2.85) if animate_frames else None
        create_camera_rig(
            bpy_mod,
            "Cam_Still02_Cutaway",
            start_loc=(-0.65, -31.8, -0.35 if animate_frames else -2.35),
            target_loc=(-0.65, 0.5, -0.65 if animate_frames else -2.55),
            lens_mm=37.0,
            fstop=8.0,
            end_loc=end_loc,
            end_target_loc=end_tgt,
            frame_start=f0,
            frame_end=f1,
        )


# ---------------------------------------------------------------------------
# STILL 03 — Cinematic Rolling Stone Door & High-Exertion Inhabitant
# ---------------------------------------------------------------------------
def build_audition_still_03_stone_door(
    bpy_mod,
    bmesh_mod,
    animate_frames: Optional[Tuple[int, int]] = None,
) -> None:
    """Still 3: High-exertion planted-boot Leg IK, knee drive, shoulder strain & rim-locked rolling stone door."""
    from mathutils import Quaternion, Vector

    from src.assets.character import create_historical_inhabitant
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_arched_tunnel_passage,
        create_carved_cavern_shell,
        create_carved_lamp_niche,
        create_contact_shadow_disc,
        create_pithos_jar,
        create_rock_slab,
        create_rolling_stone_door,
        create_tiny_parcel,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod, exposure=0.24)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    create_carved_cavern_shell(
        bpy_mod,
        "ThresholdChamber",
        width=6.4,
        length=5.40,
        height=2.72,
        y_start=-2.80,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        double_vault=False,
        end_openings=[(-0.42, 0.49, 1.78)],
        seed=2.6,
    )

    create_rock_slab(
        bpy_mod, bmesh_mod, "ThresholdSill_Front", (2.35, 0.16, 0.09), (0.38, 1.76, 0.01),
        mats["tuff_floor"], subdiv=4, perturb=0.025, seed=9.1,
    )
    create_rock_slab(
        bpy_mod, bmesh_mod, "ThresholdSill_Back", (2.45, 0.16, 0.11), (0.42, 2.26, 0.02),
        mats["tuff_floor"], subdiv=4, perturb=0.028, seed=9.4,
    )
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(0.40, 2.01, -0.012))
    groove = bpy_mod.context.active_object
    groove.name = "DoorTrackGroove"
    groove.scale = (2.40, 0.36, 0.03)
    groove.data.materials.append(mats["tuff_soot"])

    create_rock_slab(
        bpy_mod, bmesh_mod, "DoorPocket_FrontCheek", (0.78, 0.36, 2.58), (2.32, 1.78, 1.24),
        mats["tuff_interior"], subdiv=4, perturb=0.055, seed=8.2,
    )
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(2.18, 2.04, 0.96))
    slot_dark = bpy_mod.context.active_object
    slot_dark.name = "DoorWallSlotShadow"
    slot_dark.scale = (0.52, 0.42, 1.96)
    slot_dark.data.materials.append(mats["tuff_soot"])

    create_arched_tunnel_passage(
        bpy_mod,
        "SingleFileSteppedTunnel",
        start_loc=(-0.42, 2.52, 0.04),
        length=5.2,
        width=1.00,
        height=1.80,
        slope_z=0.78,
        curve_x=-0.35,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        num_steps=8,
        seed=3.8,
    )
    create_rock_slab(
        bpy_mod, bmesh_mod, "TunnelBend_BackStop", (2.8, 0.6, 3.2), (-0.75, 7.82, 1.65),
        mats["tuff_interior"], subdiv=4, perturb=0.10, seed=4.9,
    )

    door_r = 0.84
    door_x_start = 0.14 if animate_frames else 0.02
    rot_y_start = 0.24
    door_obj = create_rolling_stone_door(
        bpy_mod,
        bmesh_mod,
        "CircularStoneDoor_Hero",
        location=(door_x_start, 2.01, 0.82),
        radius=door_r,
        thickness=0.40,
        hole_radius=0.085,
        rotation_euler=(0.0, rot_y_start, -0.015),
        material=mats["stone_door"],
    )
    ao_door = create_contact_shadow_disc(bpy_mod, "AO_StoneDoor", (door_x_start, 2.01, 0.008), 0.66, 0.36, mats["soft_shadow"])

    char_x_start = door_x_start + 1.32
    char_z_start = -0.068 if animate_frames else -0.062
    char_obj, ik_h = create_historical_inhabitant(
        bpy_mod,
        "Inhabitant_Hero",
        location=(char_x_start, 1.94, char_z_start),
        yaw_rad=1.50,
        mats=mats,
        height=1.70,
        pose="push_door",
        return_ik_handles=True,
    )
    bpy_mod.context.view_layer.update()

    rim_r_world = Vector((door_x_start + math.sqrt(door_r ** 2 - 0.21 ** 2) - 0.012, 2.09, 0.82 + 0.21))
    rim_l_world = Vector((door_x_start + math.sqrt(door_r ** 2 - 0.04 ** 2) - 0.012, 1.89, 0.82 + 0.04))
    inv_door = door_obj.matrix_world.inverted()
    for hk, wpos in (("hand_R", rim_r_world), ("hand_L", rim_l_world)):
        h_obj = ik_h[hk]
        h_obj.parent = door_obj
        h_obj.location = tuple(inv_door @ wpos)

    create_contact_shadow_disc(
        bpy_mod, "AO_Boot_FrontR", (ik_h["foot_R"].location.x - 0.03, ik_h["foot_R"].location.y, 0.006),
        0.24, 0.19, mats["soft_shadow"],
    )
    create_contact_shadow_disc(
        bpy_mod, "AO_Boot_RearL", (ik_h["foot_L"].location.x - 0.03, ik_h["foot_L"].location.y, 0.006),
        0.24, 0.19, mats["soft_shadow"],
    )
    bpy_mod.context.view_layer.update()

    if animate_frames:
        f0, f1 = animate_frames
        dx_roll_total = -0.17
        span = max(1, f1 - f0)
        pb_sp2 = char_obj.pose.bones["spine02"]
        base_sp2_q = pb_sp2.rotation_quaternion.copy()

        for f in range(f0, f1 + 1):
            u = (f - f0) / span
            # Two-phase physical exertion:
            # Phase 1 (0..24%): Character leans deeper & compresses knees/shoulders against static friction before stone budges
            # Phase 2 (24..100%): Heavy ~400kg stone breaks static friction and rolls smoothly (dtheta_y = dx / R)
            strain_load = math.sin(min(1.0, u / 0.28) * math.pi * 0.5)
            u_stone = max(0.0, (u - 0.24) / 0.76)
            s_stone = (u_stone ** 2) * (3.0 - 2.0 * u_stone)
            dx_stone = dx_roll_total * s_stone
            dtheta_y = dx_stone / door_r

            door_obj.location.x = door_x_start + dx_stone
            door_obj.keyframe_insert(data_path="location", index=0, frame=f)
            door_obj.rotation_euler.y = rot_y_start + dtheta_y
            door_obj.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

            ao_door.location.x = door_x_start + dx_stone
            ao_door.keyframe_insert(data_path="location", index=0, frame=f)

            char_obj.location.x = char_x_start - 0.034 * strain_load + (dx_roll_total + 0.034) * s_stone
            char_obj.location.z = char_z_start - 0.015 * math.sin(min(1.0, u / 0.30) * math.pi) + 0.026 * s_stone
            char_obj.keyframe_insert(data_path="location", index=0, frame=f)
            char_obj.keyframe_insert(data_path="location", index=2, frame=f)

            # Upper-torso exertion pitch into the stone
            extra_pitch = math.radians(-4.8 * strain_load * (1.0 - 0.25 * s_stone))
            pb_sp2.rotation_quaternion = base_sp2_q @ Quaternion((1.0, 0.0, 0.0), extra_pitch)
            pb_sp2.keyframe_insert(data_path="rotation_quaternion", frame=f)

            # Rear left heel drives upward 2.6cm while ball of foot & front boot stay 100% planted (0.00mm slip)
            ik_h["foot_L"].location.z = 0.068 + 0.026 * s_stone
            ik_h["foot_L"].keyframe_insert(data_path="location", index=2, frame=f)

    # Foreground left guard-post props framing the 3/4 cinema camera shot
    create_pithos_jar(
        bpy_mod, "GuardWaterJar_01", (-1.92, 0.58, -0.024), scale=0.68,
        clay_mat=mats["terracotta"], lid_mat=mats["aged_wood"], tilt_rad=(0.04, 0.02, 0.6), with_handles=True,
    )
    create_contact_shadow_disc(bpy_mod, "AO_GuardJar", (-1.92, 0.58, 0.006), 0.30, 0.30, mats["soft_shadow"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.055, depth=1.48, location=(-1.62, 1.98, 0.67))
    bar = bpy_mod.context.active_object
    bar.name = "TimberBracingLog"
    bar.rotation_euler = (0.16, 0.24, 0.12)
    bar.data.materials.append(mats["aged_wood"])

    create_tiny_parcel(bpy_mod, "TinyParcel_Gag", (-1.36, 1.15, -0.022), mats["garment_wool"], mats["aged_wood"])

    # 6. Dramatic Chiaroscuro Raking Oil-Lamp Key + Rim Light on Cloak + Strong Golden Tunnel Backlight
    create_carved_lamp_niche(
        bpy_mod, "DoorNiche_LeftRakingKey", (-2.68, 0.15, 1.72), facing_yaw_rad=-math.pi * 0.34,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=125.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "DoorNiche_FrontRightRim", (1.95, -0.55, 1.72), facing_yaw_rad=math.pi * 0.82,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=82.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "TunnelNiche_GoldenBacklight", (-0.52, 4.45, 1.58), facing_yaw_rad=math.pi * 0.94,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=175.0,
    )

    f0, f1 = animate_frames if animate_frames else (1, 1)
    end_loc = (-1.10, -1.40, 0.98) if animate_frames else None
    end_tgt = (0.02, 1.98, 0.90) if animate_frames else None
    create_camera_rig(
        bpy_mod,
        "Cam_Still03_StoneDoor",
        start_loc=(-1.34, -1.78, 1.02),
        target_loc=(0.14, 1.96, 0.92),
        lens_mm=36.0,
        fstop=4.2,
        end_loc=end_loc,
        end_target_loc=end_tgt,
        frame_start=f0,
        frame_end=f1,
    )
    if animate_frames:
        _keyframe_subtle_lamp_flicker(bpy_mod, f0, f1)
