"""Scene builders for Derinkuyu Stage 1 hero stills (v2 visual overhaul), thumbnails, and Episode 001 shots."""
from __future__ import annotations

import math
from typing import List, Tuple


def reset_blender_scene(bpy_mod, exposure: float = 0.22) -> None:
    bpy_mod.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy_mod.context.scene
    view_settings = scene.view_settings
    available_transforms = [i.identifier for i in view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in available_transforms:
        view_settings.view_transform = "AgX"
        available_looks = [i.identifier for i in view_settings.bl_rna.properties["look"].enum_items]
        if "AgX - Medium High Contrast" in available_looks:
            view_settings.look = "AgX - Medium High Contrast"
    elif "Filmic" in available_transforms:
        view_settings.view_transform = "Filmic"
    view_settings.exposure = exposure


def configure_render_engine(bpy_mod, profile_cfg: dict) -> dict:
    scene = bpy_mod.context.scene
    avail_engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    engine = profile_cfg.get("engine", "CYCLES")
    if engine == "BLENDER_EEVEE" and "BLENDER_EEVEE" not in avail_engines and "BLENDER_EEVEE_NEXT" in avail_engines:
        engine = "BLENDER_EEVEE_NEXT"
    scene.render.engine = engine
    scene.render.resolution_x = int(profile_cfg.get("resolution_x", 1920))
    scene.render.resolution_y = int(profile_cfg.get("resolution_y", 1080))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(profile_cfg.get("fps", 30))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    hw_info = {"engine": engine, "device_used": "CPU", "denoiser_used": "NONE", "samples_used": 0}

    if engine == "CYCLES":
        cycles = scene.cycles
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = float(profile_cfg.get("adaptive_threshold", 0.018))
        cycles.max_bounces = 3
        cycles.diffuse_bounces = 2
        cycles.glossy_bounces = 2
        cycles.transmission_bounces = 2
        cycles.volume_bounces = 0
        cycles.sample_clamp_direct = 9.0
        cycles.sample_clamp_indirect = 3.6
        cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        cycles.filter_width = 1.30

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
        else:
            cycles.device = "CPU"
            cycles.samples = int(profile_cfg.get("cpu_samples", min(int(profile_cfg.get("samples", 18)), 18)))
            cycles.max_bounces = 2
            cycles.diffuse_bounces = 2
            cycles.glossy_bounces = 1
            cycles.transmission_bounces = 1
        hw_info["samples_used"] = cycles.samples

        # Note: cycles.denoiser is a dynamic C enum in Blender 4.x (bl_rna enum_items is empty statically),
        # so assign directly with try/except to activate native OptiX / Intel OpenImageDenoise 2.x!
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
            scene.eevee.taa_render_samples = int(profile_cfg.get("taa_render_samples", 16))
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = False

    return hw_info


# ---------------------------------------------------------------------------
# STILL 01 — Atmospheric Carved Volcanic Tuff Winery & Storage Cavern
# ---------------------------------------------------------------------------
def build_audition_still_01_chamber(bpy_mod, bmesh_mod) -> None:
    """Still 1: Authentic rock-cut Derinkuyu storage & winery chamber (modeled after ref_chamber.jpg & ref_large_room.jpg)."""
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_arched_tunnel_passage,
        create_carved_cavern_shell,
        create_carved_lamp_niche,
        create_in_situ_rock_pier,
        create_pithos_jar,
        create_rock_slab,
        create_wine_pressing_vat,
        create_woven_basket,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod, exposure=0.28)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    # 1. Unified double-vaulted rock-cut cavern shell with two asymmetric horseshoe-arched rear passages
    end_arches = [
        (-1.25, 0.88, 2.12),   # Left rear arch -> ascending curved stone staircase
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

    # 2. Receding background passages for deep environmental storytelling
    # Left rear passage: curving rock-cut staircase ascending toward an upper level in warm glow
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
    # Back stopper wall behind stair bend
    create_rock_slab(bpy_mod, bmesh_mod, "StairBendBack_L", (3.6, 0.6, 3.8), (-1.85, 11.1, 2.1), mats["tuff_interior"], subdiv=4, perturb=0.12, seed=4.2)

    # Right rear passage: deeper vaulted storage tunnel receding into shadow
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
    create_rock_slab(bpy_mod, bmesh_mod, "GalleryBack_R", (3.6, 0.6, 3.6), (2.3, 11.4, 1.1), mats["tuff_interior"], subdiv=4, perturb=0.12, seed=6.3)

    # 3. In-situ trapezoidal rock-cut piers flaring organically into floor & ceiling vaults (ref_chamber.jpg!)
    create_in_situ_rock_pier(
        bpy_mod, "Pier_FG_Left", (-1.68, 1.15, 0.0), height=2.82, base_rx=0.48, base_ry=0.52,
        material=mats["tuff_interior"], seed=1.9,
    )
    create_in_situ_rock_pier(
        bpy_mod, "Pier_MG_Center", (0.32, 4.45, 0.0), height=2.76, base_rx=0.44, base_ry=0.48,
        material=mats["tuff_interior"], seed=3.3,
    )

    # 4. Carved rock storage bench on left + authentic Derinkuyu grape-pressing vat (sirahane) on right
    create_rock_slab(
        bpy_mod, bmesh_mod, "CarvedBench_Left", (1.15, 4.4, 0.48), (-3.25, 2.75, 0.22),
        mats["tuff_interior"], subdiv=5, perturb=0.045, seed=7.4,
    )
    create_wine_pressing_vat(
        bpy_mod, "WinePressingVat_Right", (2.42, 3.35, 0.0), mats["tuff_interior"], mats["water_deep"],
    )

    # Aged timber beam rack beside wine press
    for by in (1.75, 2.45):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(2.65, by, 0.16))
        beam = bpy_mod.context.active_object
        beam.scale = (0.95, 0.11, 0.11)
        beam.rotation_euler = (0.0, 0.0, 0.08)
        beam.data.materials.append(mats["aged_wood"])

    # 5. Varied Anatolian ribbed pithoi & two-handled amphorae + woven reed baskets
    vessel_specs = [
        # (x, y, z, scale, tilt, with_lid, with_handles)
        (-2.98, 1.45, 0.46, 0.72, (0.04, 0.02, 0.4), True, True),
        (-3.12, 2.25, 0.46, 0.64, (-0.03, 0.05, 1.2), False, True),
        (-2.92, 3.15, 0.46, 0.78, (0.02, -0.04, 2.1), True, False),
        (-0.98, 1.55, 0.00, 0.58, (0.08, 0.06, 0.8), False, True),
        (-2.15, 5.15, 0.00, 0.92, (0.03, -0.02, 0.5), True, False),
        (-1.45, 5.45, 0.00, 0.80, (-0.05, 0.04, 1.9), False, True),
        (2.68, 1.55, 0.00, 0.86, (0.04, -0.06, 2.6), True, True),
        (2.25, 2.08, 0.20, 0.62, (1.35, 0.12, -0.65), False, True),  # resting horizontally on timber rack!
        (1.88, 8.20, -0.15, 0.76, (0.0, 0.0, 0.4), False, False),     # deep background vessel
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

    create_woven_basket(bpy_mod, "GrainBasket_01", (-2.38, 2.05, 0.0), radius=0.30, height=0.38, material=mats["basket_reed"])
    create_woven_basket(bpy_mod, "GrainBasket_02", (1.58, 2.55, 0.0), radius=0.26, height=0.32, material=mats["basket_reed"])
    create_woven_basket(bpy_mod, "GrainBasket_03", (-2.55, 4.45, 0.0), radius=0.34, height=0.44, material=mats["basket_reed"])

    # 6. Recessed soot-stained oil-lamp wall niches (mounted ON rock piers & walls — zero midair floating saucers!)
    # Facing yaw: 0.0 = shines toward +Y; pi = shines toward -Y (camera); pi/2 = shines toward -X; -pi/2 = shines toward +X
    create_carved_lamp_niche(
        bpy_mod, "Niche_PierFG_Inner", (-1.18, 0.92, 1.72), facing_yaw_rad=-math.pi * 0.72,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=95.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_WallRight_FG", (3.55, 1.65, 1.78), facing_yaw_rad=math.pi * 0.62,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=88.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_PierMG_Front", (0.25, 3.92, 1.68), facing_yaw_rad=math.pi * 0.95,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=92.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_WallLeft_MG", (-3.52, 4.15, 1.82), facing_yaw_rad=-math.pi * 0.45,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=75.0,
    )
    # Warm distant glow around the ascending rear staircase & deep right gallery
    create_carved_lamp_niche(
        bpy_mod, "Niche_DeepStair_L", (-1.45, 9.25, 2.15), facing_yaw_rad=math.pi * 0.85,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=115.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "Niche_DeepGallery_R", (2.05, 9.35, 1.25), facing_yaw_rad=math.pi * 0.90,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=70.0,
    )

    create_camera_rig(
        bpy_mod,
        "Cam_Still01",
        start_loc=(0.28, -2.05, 1.48),
        target_loc=(-0.18, 4.65, 1.30),
        lens_mm=27.0,
        fstop=5.6,
    )


# ---------------------------------------------------------------------------
# STILL 02 — Museum-Grade Subterranean Network & Well Depth Cutaway
# ---------------------------------------------------------------------------
def _carve_cutaway_sdf(x: float, z: float) -> float:
    """Return > 0 inside excavated subterranean chambers/tunnels/shafts, <= 0 inside solid geological rock."""
    # Helper for organic vaulted chamber: flat-ish floor at z0, arched dome ceiling of height h and half-width hw
    def chamber_val(cx: float, z_floor: float, hw: float, h: float, arch_pow: float = 1.6) -> float:
        if z < z_floor - 0.04 or z > z_floor + h + 0.1:
            return -1.0
        dx = max(0.0, abs(x - cx) / hw + 0.04 * math.sin(z * 3.1 + cx))
        if z <= z_floor + h * 0.35:
            return 1.0 - dx
        dz = max(0.0, (z - (z_floor + h * 0.35)) / (h * 0.65))
        return 1.0 - ((dx ** arch_pow) + (dz ** 1.85))

    # Helper for angled connecting tunnel / staircase tube from (x1, z1) to (x2, z2) with half-radius r
    def tunnel_val(x1: float, z1: float, x2: float, z2: float, r: float, curve_bulge: float = 0.0) -> float:
        vx, vz = x2 - x1, z2 - z1
        l2 = vx * vx + vz * vz + 1e-6
        t = max(0.0, min(1.0, ((x - x1) * vx + (z - z1) * vz) / l2))
        px = x1 + t * vx + curve_bulge * math.sin(math.pi * t)
        pz = z1 + t * vz
        dist = math.hypot(x - px, (z - pz) * 0.85)
        return 1.0 - dist / r

    vals = [
        # --- Staggered Organic Multi-Level Subterranean Network (asymmetric elevations — zero flat floor shelves!) ---
        chamber_val(-7.8, 4.45, 2.35, 1.38),                 # L1 West Stables (~8m)
        chamber_val(-2.1, 3.65, 1.90, 1.30),                 # L1 Courtyard Cellar Vestibule (~11m)
        chamber_val(6.3, 4.25, 2.25, 1.40),                  # L1 East Winery & Grape Press (~9m)

        chamber_val(-8.5, 1.95, 1.95, 1.48),                 # L2 Conical Smoke Kitchen (~18m)
        chamber_val(-2.9, 1.15, 2.95, 1.72, arch_pow=2.0),   # Famous Barrel-Vaulted School Hall (~22m)
        chamber_val(5.9, 1.85, 2.10, 1.38),                  # L2 East Granary (~19m)

        chamber_val(-6.8, -0.55, 2.45, 1.45),                # L3 West Oil & Wine Pithos Cellar (~29m)
        chamber_val(-0.3, -1.25, 1.95, 1.35),                # L3 Central Guarded Chokepoint (~32m)
        chamber_val(6.7, -0.45, 2.15, 1.40),                 # L3 East Living Quarters (~28m)

        chamber_val(-8.1, -3.05, 2.10, 1.38),                # L4 Deep West Shelter (~39m)
        chamber_val(-2.5, -3.45, 2.35, 1.44),                # L4 Central Refuge Hall (~41m)
        chamber_val(5.5, -2.75, 1.98, 1.35),                 # L4 East Cistern Chamber (~38m)

        chamber_val(-3.5, -5.75, 3.25, 1.95, arch_pow=2.2),  # L5/7 Cruciform Underground Church (~48m)
        chamber_val(-3.5, -5.75, 1.35, 2.38, arch_pow=1.8),  # Raised Central Vault of Church
        chamber_val(1.2, -5.45, 1.35, 1.30),                 # Deep Wellhead Access Chamber (~50m)

        # --- Diagonal Stepped Passages, Winding Tunnels & Air Branches ---
        tunnel_val(-4.2, 6.25, -2.6, 4.05, 0.34, -0.25),     # Secret courtyard entrance stair!
        tunnel_val(-5.6, 4.65, -3.8, 4.05, 0.32, 0.15),      # Stables -> Vestibule
        tunnel_val(-0.3, 3.95, 4.2, 4.45, 0.30, -0.22),      # Vestibule -> Shaft -> East Winery
        tunnel_val(-7.9, 4.50, -8.4, 2.35, 0.32, -0.32),     # Steep stair Stables -> Kitchen
        tunnel_val(-2.2, 3.70, -2.7, 1.85, 0.35, 0.28),      # Stepped tunnel Vestibule -> Barrel School
        tunnel_val(6.2, 4.30, 5.9, 2.25, 0.32, 0.25),        # Winery -> Granary
        tunnel_val(-5.7, 1.55, -7.8, 2.15, 0.30, 0.12),      # Barrel School -> Kitchen
        tunnel_val(0.0, 1.45, 4.0, 2.05, 0.30, -0.18),       # Barrel School -> Shaft -> Granary
        tunnel_val(-4.8, 1.20, -6.3, 0.15, 0.35, -0.25),     # Diagonal stair School -> L3 Cellar
        tunnel_val(-1.5, 1.20, -0.5, -0.55, 0.34, 0.22),     # Defensive corridor School -> L3 Chokepoint
        tunnel_val(5.9, 1.90, 6.5, 0.25, 0.32, 0.25),        # Granary -> East Quarters
        tunnel_val(-4.5, -0.25, -2.1, -0.95, 0.31, -0.12),   # L3 Cellar -> Central Chokepoint
        tunnel_val(1.5, -0.95, 4.7, -0.20, 0.30, -0.15),     # L3 Chokepoint -> Shaft -> East Quarters
        tunnel_val(-7.0, -0.50, -7.9, -2.45, 0.33, -0.28),   # Diagonal stair L3 -> L4 West Shelter
        tunnel_val(-0.9, -1.20, -2.3, -2.75, 0.35, -0.20),   # Stepped corridor L3 -> L4 Refuge Hall
        tunnel_val(6.4, -0.40, 5.6, -2.15, 0.32, 0.24),      # East Quarters -> Cistern Room
        tunnel_val(-4.8, -3.15, -6.2, -2.85, 0.29),          # Refuge Hall <-> West Shelter
        tunnel_val(-0.3, -3.15, 3.7, -2.55, 0.29, -0.15),    # Refuge Hall <-> Shaft <-> Cistern Room
        tunnel_val(-2.9, -3.40, -3.4, -4.65, 0.36, 0.26),    # Deep stair L4 -> Cruciform Church
        tunnel_val(-0.4, -5.25, 2.7, -5.15, 0.30),           # Church <-> Wellhead & Ventilation Shaft

        # --- Primary 55m Vertical Ventilation & Communication Shaft (x = +2.85, surface z=6.65 down to z=-7.4) ---
        1.0 - abs(x - 2.85) / 0.38 if (-7.4 <= z <= 6.75) else -1.0,
        # Secondary West Ventilation Air-Shaft (x = -10.8, surface z=6.4 down to z=-3.2)
        1.0 - abs(x - (-10.8)) / 0.24 if (-3.2 <= z <= 6.6) else -1.0,
        tunnel_val(-10.8, 2.25, -10.1, 2.25, 0.22),
        tunnel_val(-10.8, -2.75, -9.9, -2.75, 0.22),

        # --- Deepest Water Well Shaft Extending Through Unexcavated Bedrock to ~85m (x = +2.10, z=-5.45 down to z=-14.2) ---
        1.0 - abs(x - 2.10) / 0.28 if (-14.2 <= z <= -5.2) else -1.0,
        chamber_val(2.10, -14.55, 0.85, 0.72),
    ]
    return max(vals)


def _surface_elevation(x: float) -> float:
    """Natural gently rolling Cappadocian valley topography across top of cutaway."""
    return 6.25 + 0.32 * math.sin(x * 0.24 + 0.5) + 0.16 * math.cos(x * 0.62 - 0.3)


def build_audition_still_02_cutaway(bpy_mod, bmesh_mod, thumbnail_framing: bool = False) -> None:
    """Still 2: Professional museum visualization of Derinkuyu's multi-level subterranean network & well depth."""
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

    reset_blender_scene(bpy_mod, exposure=0.26)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "technical_cutaway")

    # 1. Sculpted Rolling Cappadocian Surface Terrain Deck
    nx_t, ny_t = 96, 28
    t_verts = []
    for iy in range(ny_t):
        y = -0.15 + 6.65 * (iy / (ny_t - 1))
        for ix in range(nx_t):
            x = -15.5 + 31.0 * (ix / (nx_t - 1))
            z_top = _surface_elevation(x) + 0.22 * (iy / (ny_t - 1)) + 0.08 * math.sin(x * 1.3 + y * 1.1)
            t_verts.append((x, y, z_top))
    t_faces = []
    for iy in range(ny_t - 1):
        for ix in range(nx_t - 1):
            v0 = iy * nx_t + ix
            t_faces.append((v0, v0 + 1, v0 + nx_t + 1, v0 + nx_t))
    base_offset = len(t_verts)
    for ix in range(nx_t):
        x, y, z_top = t_verts[ix]
        t_verts.append((x, y, z_top - 0.48))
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

    # 2. Authentic Cappadocian Cut-Stone Village Courtyard Houses, Wellhead, Fairy Chimneys & Scrub
    houses = [
        (-8.6, 1.35, (2.3, 1.7, 1.35), 0.08),
        (-4.3, 1.15, (2.8, 1.9, 1.62), -0.05),
        (-1.2, 1.55, (2.2, 1.6, 1.28), 0.12),
        (1.1, 1.85, (1.9, 1.5, 1.18), -0.10),
        (5.2, 1.25, (2.6, 1.8, 1.52), 0.06),
        (8.4, 1.65, (2.1, 1.6, 1.25), -0.08),
    ]
    for idx, (hx, hy, hsz, hyaw) in enumerate(houses):
        hz = _surface_elevation(hx) + 0.02
        create_cappadocian_village_house(
            bpy_mod, bmesh_mod, f"VillageHouse_{idx}", (hx, hy, hz), hsz,
            mats["village_masonry"], mats["aged_wood"], mats["cutaway_section"], yaw_rad=hyaw,
        )

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.58, depth=0.46, location=(2.85, 0.65, _surface_elevation(2.85) + 0.18))
    wh = bpy_mod.context.active_object
    wh.name = "SurfaceWellhead_55m"
    wh.data.materials.append(mats["village_masonry"])

    hoodoos = [
        (-12.4, 2.4, 1.25, 3.45, 1.1),
        (-10.5, 3.1, 0.92, 2.55, 2.4),
        (0.2, 3.4, 0.85, 2.25, 3.7),
        (10.8, 2.2, 1.30, 3.55, 4.9),
        (12.8, 2.9, 1.02, 2.75, 6.1),
    ]
    for idx, (fx, fy, fr, fh, fseed) in enumerate(hoodoos):
        create_fairy_chimney_hoodoo(
            bpy_mod, f"FairyChimney_{idx}", (fx, fy, _surface_elevation(fx)), fr, fh,
            mats["tuff_surface"], mats["basalt_cap"], seed=fseed,
        )

    for idx, sx in enumerate((-11.2, -6.4, -2.8, 3.6, 7.1, 9.8, 11.8)):
        bpy_mod.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.34, location=(sx, 0.85 + (idx % 3) * 0.55, _surface_elevation(sx) + 0.14))
        bush = bpy_mod.context.active_object
        bush.scale = (1.35, 1.15, 0.62)
        bush.data.materials.append(mats["scrub_foliage"])

    # 3. Front Sliced Geological Rock Mass with Smooth Contour-Snapped Cavern Cutouts (ZERO jagged stair-steps!)
    nx_g, nz_g = 240, 160
    x_min, x_max = -15.2, 15.2
    z_min = -15.4
    dx_g = (x_max - x_min) / (nx_g - 1)

    sdf_grid = [[0.0] * nx_g for _ in range(nz_g)]
    g_verts: List[List[float]] = []
    for iz in range(nz_g):
        tz = iz / (nz_g - 1)
        for ix in range(nx_g):
            x = x_min + ix * dx_g
            z_top = _surface_elevation(x) - 0.35
            z = z_min + tz * (z_top - z_min)
            s_val = _carve_cutaway_sdf(x, z)
            sdf_grid[iz][ix] = s_val
            rim_bevel = 0.24 * max(0.0, (s_val + 0.20) / 0.24) if s_val > -0.20 else 0.0
            strata_rel = 0.04 * math.sin(z * 2.1 + 0.3 * math.sin(x * 0.8))
            g_verts.append([x, -0.08 + rim_bevel + strata_rel, z])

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

    # Project all cutout boundary vertices directly onto the smooth iso-contour _carve_cutaway_sdf(x, z) == 0!
    eps = 0.025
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
                g_verts[vi][1] = 0.16  # smooth carved lip inward into chamber!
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
            depth_y = 0.22 + 1.55 * min(1.0, max(0.0, s_val * 1.6))
            und = 0.09 * math.sin(x * 1.9 + z * 2.1) + 0.04 * math.cos(x * 4.7 - z * 3.8)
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

    # 5. Staggered Chamber Floors, Barrel-Vault Ribs, Cruciform Church Columns, Stepped Tunnels & Warm Illumination
    chamber_interiors = [
        ("L1_Stables", -7.8, 4.45, 4.5, 1.38, 190.0),
        ("L1_CellarEntry", -2.1, 3.65, 3.6, 1.30, 155.0),
        ("L1_Winery", 6.3, 4.25, 4.3, 1.40, 190.0),
        ("L2_Kitchen", -8.5, 1.95, 3.7, 1.48, 170.0),
        ("L2_BarrelSchool", -2.9, 1.15, 5.7, 1.72, 245.0),
        ("L2_Granary", 5.9, 1.85, 4.0, 1.38, 170.0),
        ("L3_WineCellar", -6.8, -0.55, 4.7, 1.45, 195.0),
        ("L3_GuardJunction", -0.3, -1.25, 3.7, 1.35, 180.0),
        ("L3_EastQuarters", 6.7, -0.45, 4.1, 1.40, 180.0),
        ("L4_WestShelter", -8.1, -3.05, 4.0, 1.38, 170.0),
        ("L4_RefugeHall", -2.5, -3.45, 4.5, 1.44, 200.0),
        ("L4_EastCistern", 5.5, -2.75, 3.8, 1.35, 170.0),
        ("L5_CruciformChurch", -3.5, -5.75, 6.3, 2.18, 275.0),
        ("L5_WellChamber", 1.2, -5.45, 2.5, 1.30, 135.0),
    ]
    for cname, cx, zf, cw, ch, pwr in chamber_interiors:
        create_rock_slab(
            bpy_mod, bmesh_mod, f"{cname}_Floor", (cw, 1.85, 0.22), (cx, 0.92, zf - 0.08),
            mats["tuff_floor"], subdiv=3, perturb=0.025, seed=abs(hash(cname)) % 11,
        )
        lt = bpy_mod.data.lights.new(f"{cname}_WarmLamp", type="POINT")
        lt.energy = pwr
        lt.color = (1.0, 0.67, 0.32)
        lt.shadow_soft_size = 0.28
        lo = bpy_mod.data.objects.new(f"{cname}_WarmLamp", lt)
        bpy_mod.context.collection.objects.link(lo)
        lo.location = (cx, 0.82, zf + ch * 0.62)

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
        lt.energy = 72.0
        lt.color = (1.0, 0.64, 0.28)
        lt.shadow_soft_size = 0.18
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
            location=(rx, 0.88, 1.68), rotation=(0.0, math.pi * 0.5, 0.0),
        )
        arch = bpy_mod.context.active_object
        arch.scale = (1.0, 1.25, 0.75)
        arch.data.materials.append(mats["tuff_interior"])

    for px in (-4.9, -2.1):
        bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.18, depth=1.85, location=(px, 0.78, -4.85))
        col = bpy_mod.context.active_object
        col.data.materials.append(mats["tuff_interior"])

    for idx, (dx, dz) in enumerate([(-0.95, 4.12), (0.85, 1.62), (-1.45, -0.78), (-0.95, -2.98)]):
        create_rolling_stone_door(
            bpy_mod, bmesh_mod, f"CutawayStoneDoor_{idx}", (dx, 0.65, dz),
            radius=0.50, thickness=0.22, hole_radius=0.06, material=mats["stone_door"],
        )

    for idx, (px, pz) in enumerate([(-8.6, 4.48), (-7.0, 4.48), (5.7, 4.28), (6.8, 4.28), (-7.8, -0.52), (-7.0, -0.52), (-6.2, -0.52), (5.4, 1.88)]):
        create_pithos_jar(bpy_mod, f"CutawayPithos_{idx}", (px, 0.78, pz), scale=0.52, clay_mat=mats["terracotta"], with_handles=False)

    create_historical_inhabitant(bpy_mod, "CutFig_School", (-3.3, 0.72, 1.18), yaw_rad=1.2, mats=mats, height=1.02, pose="stand")
    create_historical_inhabitant(bpy_mod, "CutFig_Cellar", (-5.7, 0.72, -0.52), yaw_rad=-1.1, mats=mats, height=1.02, pose="stand")
    create_historical_inhabitant(bpy_mod, "CutFig_Refuge", (-2.2, 0.72, -3.42), yaw_rad=0.8, mats=mats, height=1.02, pose="stand")
    create_historical_inhabitant(bpy_mod, "CutFig_Church", (-3.5, 0.72, -5.72), yaw_rad=-0.6, mats=mats, height=1.05, pose="stand")

    # 6. Muted Archival Teal (#659F9C) Shaft & Deep-Well Extent Highlighting
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.075, depth=13.9, location=(2.85, 0.35, -0.35))
    shaft_teal = bpy_mod.context.active_object
    shaft_teal.name = "TealMarker_55mShaft"
    shaft_teal.data.materials.append(mats["archival_teal"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.065, depth=9.0, location=(2.10, 0.35, -9.90))
    well_teal = bpy_mod.context.active_object
    well_teal.name = "TealMarker_85mWell"
    well_teal.data.materials.append(mats["archival_teal"])

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.78, depth=0.42, location=(2.10, 0.62, -14.42))
    aquifer = bpy_mod.context.active_object
    aquifer.name = "DeepAquifer_85m"
    aquifer.data.materials.append(mats["water_deep"])
    wt_lt = bpy_mod.data.lights.new("AquiferTealGlow", type="POINT")
    wt_lt.energy = 45.0
    wt_lt.color = (0.40, 0.75, 0.74)
    wt_lo = bpy_mod.data.objects.new("AquiferTealGlow", wt_lt)
    bpy_mod.context.collection.objects.link(wt_lo)
    wt_lo.location = (2.10, 0.45, -14.05)

    if thumbnail_framing:
        # Edge-to-edge hero composition for Candidate A thumbnail: full sunlit village headroom + luminous underground labyrinth!
        create_camera_rig(
            bpy_mod,
            "Cam_ThumbA_Cutaway",
            start_loc=(-1.35, -26.4, 2.95),
            target_loc=(-1.05, 0.65, 1.55),
            lens_mm=33.0,
            fstop=8.0,
        )
    else:
        create_camera_rig(
            bpy_mod,
            "Cam_Still02_Cutaway",
            start_loc=(1.15, -36.8, -2.55),
            target_loc=(1.05, 0.65, -3.05),
            lens_mm=31.0,
            fstop=8.0,
        )


# ---------------------------------------------------------------------------
# STILL 03 — Believable Historical Inhabitant & Rolling Stone Door
# ---------------------------------------------------------------------------
def build_audition_still_03_stone_door(bpy_mod, bmesh_mod) -> None:
    """Still 3: Rigged CC0 historical inhabitant rolling a 500 kg circular stone door across a horseshoe-arched tunnel."""
    from src.assets.character import create_historical_inhabitant
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_arched_tunnel_passage,
        create_carved_cavern_shell,
        create_carved_lamp_niche,
        create_pithos_jar,
        create_rock_slab,
        create_rolling_stone_door,
        create_tiny_parcel,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig

    reset_blender_scene(bpy_mod, exposure=0.28)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "warm_interior")

    # 1. Carved Inner Defensive Threshold Chamber (BackWall at y = 2.48m, narrow single-file arched doorway at x=-0.18!)
    create_carved_cavern_shell(
        bpy_mod,
        "ThresholdChamber",
        width=5.6,
        length=5.40,
        height=2.68,
        y_start=-2.80,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        double_vault=False,
        end_openings=[(-0.18, 0.47, 1.74)],
        seed=2.6,
    )

    # 2. Organic Carved Stone Floor Threshold Ledge beneath stone wheel track (clear of inhabitant's boots!)
    create_rock_slab(
        bpy_mod, bmesh_mod, "CarvedDoorStep_Inner", (2.05, 0.48, 0.12), (0.68, 1.98, 0.01),
        mats["tuff_floor"], subdiv=5, perturb=0.042, seed=9.1,
    )
    # Right-hand recessed stone retaining cheek guiding the wheel on the inner side
    create_rock_slab(
        bpy_mod, bmesh_mod, "DoorPocket_RightPier", (0.85, 0.45, 2.55), (1.88, 1.98, 1.22),
        mats["tuff_interior"], subdiv=4, perturb=0.065, seed=8.2,
    )

    # 3. Narrow Receding Horseshoe-Arched Stepped Passage Beyond the Stone Door (ref_door2.jpg & ref_04.jpg!)
    create_arched_tunnel_passage(
        bpy_mod,
        "SingleFileSteppedTunnel",
        start_loc=(-0.18, 2.52, 0.04),
        length=5.2,
        width=0.98,
        height=1.78,
        slope_z=0.78,
        curve_x=-0.38,
        wall_mat=mats["tuff_interior"],
        floor_mat=mats["tuff_floor"],
        num_steps=8,
        seed=3.8,
    )
    create_rock_slab(
        bpy_mod, bmesh_mod, "TunnelBend_BackStop", (2.8, 0.6, 3.2), (-0.55, 7.82, 1.65),
        mats["tuff_interior"], subdiv=4, perturb=0.10, seed=4.9,
    )

    # 4. Massive 500 kg Hand-Dressed Circular Rolling Stone Door (~1.68m diameter, 0.40m thick)
    # Positioned cleanly on the defenders' inner threshold track at y = 2.02m (y_span = 1.82..2.22m),
    # 100% clear in front of BackWall (y >= 2.38m) -> ZERO wall clipping, complete circular silhouette & peephole visible!
    create_rolling_stone_door(
        bpy_mod,
        bmesh_mod,
        "CircularStoneDoor_Hero",
        location=(0.48, 2.02, 0.84),
        radius=0.84,
        thickness=0.40,
        hole_radius=0.085,
        rotation_euler=(0.0, 0.34, -0.04),
        material=mats["stone_door"],
    )

    # 5. Believable Rigged CC0 Historical Inhabitant (~1.70m) Bracing Both Hands Against the Stone Wheel Rim!
    create_historical_inhabitant(
        bpy_mod,
        "Inhabitant_Hero",
        location=(-0.58, 1.62, -0.048),
        yaw_rad=-0.92,
        mats=mats,
        height=1.70,
        pose="push_door",
    )

    # Foreground left guard-post props (ribbed two-handled water jar + rough-hewn round timber bracing log)
    create_pithos_jar(
        bpy_mod, "GuardWaterJar_01", (-1.68, 1.15, -0.024), scale=0.66,
        clay_mat=mats["terracotta"], lid_mat=mats["aged_wood"], tilt_rad=(0.04, 0.02, 0.6), with_handles=True,
    )
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.055, depth=1.48, location=(-1.38, 2.12, 0.67))
    bar = bpy_mod.context.active_object
    bar.name = "TimberBracingLog"
    bar.rotation_euler = (0.16, 0.24, 0.12)
    bar.data.materials.append(mats["aged_wood"])

    # Subtle Visual Bible gag: soft hemp-tied linen bundle tucked quietly on the side of the threshold step
    create_tiny_parcel(bpy_mod, "TinyParcel_Gag", (-1.12, 1.48, -0.022), mats["garment_wool"], mats["aged_wood"])

    # 6. Naturalistic Raking Oil-Lamp Niches + Warm Backlight Down the Stepped Single-File Tunnel!
    create_carved_lamp_niche(
        bpy_mod, "DoorNiche_LeftKey", (-2.42, 0.35, 1.74), facing_yaw_rad=-math.pi * 0.32,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=115.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "DoorNiche_RightRim", (2.38, 0.55, 1.78), facing_yaw_rad=math.pi * 0.65,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=85.0,
    )
    create_carved_lamp_niche(
        bpy_mod, "TunnelNiche_Backlight", (-0.32, 5.45, 1.85), facing_yaw_rad=math.pi * 0.92,
        rock_mat=mats["tuff_interior"], soot_mat=mats["tuff_soot"], clay_mat=mats["terracotta"], flame_mat=mats["lamp_flame"], energy=115.0,
    )

    create_camera_rig(
        bpy_mod,
        "Cam_Still03_StoneDoor",
        start_loc=(-0.22, -2.15, 1.28),
        target_loc=(0.04, 2.02, 0.98),
        lens_mm=32.0,
        fstop=4.8,
    )
