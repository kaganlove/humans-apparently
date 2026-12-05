"""Complete 10-segment (35-shot) 3D documentary animatic scene builders for Episode 001: Derinkuyu."""
from __future__ import annotations

import math
from typing import Tuple


def _build_25_story_comparison_tower(bpy_mod, mats: dict, f0: int, f1: int) -> None:
    """Build translucent muted-teal 25-story architectural scale reference beside the cutaway + rock-facing window gag."""
    # Cutaway vertical scale: surface z ~ +6.25m down to -14.55m (~85m total => ~0.245 Blender units per meter).
    # 25 stories (~82-85m) spans z = +6.25 down to z = -14.35 at x = -12.8!
    z_top = 6.25
    z_bot = -14.35
    total_h = z_top - z_bot
    tx, ty = -12.6, 0.35
    tw, td = 3.1, 1.35

    # 4 slender vertical corner columns in Muted Archival Teal (#659F9C)
    for cx in (tx - tw * 0.5, tx + tw * 0.5):
        for cy in (ty - td * 0.5, ty + td * 0.5):
            bpy_mod.ops.mesh.primitive_cylinder_add(
                vertices=8, radius=0.048, depth=total_h, location=(cx, cy, 0.5 * (z_top + z_bot))
            )
            col = bpy_mod.context.active_object
            col.name = "ScaleTower_Col"
            col.data.materials.append(mats["archival_teal"])

    # 25 horizontal floor plates (progressive downward reveal!)
    for floor_i in range(26):
        fz = z_top - total_h * (floor_i / 25.0)
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, fz))
        slab = bpy_mod.context.active_object
        slab.name = f"ScaleTower_Floor_{floor_i:02d}"
        slab.scale = (tw, td, 0.032 if floor_i % 5 != 0 else 0.062)
        slab.data.materials.append(mats["archival_teal"])

    # Subtle visual gag: a warm-lit "apartment window" on lower floor #21 staring straight into solid dark volcanic rock!
    gag_z = z_top - total_h * (21.0 / 25.0)
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(tx + tw * 0.48, ty - 0.15, gag_z + 0.32))
    win = bpy_mod.context.active_object
    win.name = "LowerFloor_RockWindowGag"
    win.scale = (0.08, 0.42, 0.46)
    win.data.materials.append(mats["lamp_flame"])

    # Solid dark volcanic rock face 18cm outside that window!
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(tx + tw * 0.5 + 0.24, ty - 0.15, gag_z + 0.32))
    rock_blk = bpy_mod.context.active_object
    rock_blk.name = "DisappointingViewRock"
    rock_blk.scale = (0.28, 0.85, 0.82)
    rock_blk.data.materials.append(mats["cutaway_section"])


def _build_stylized_pack_animal(bpy_mod, name: str, location: Tuple[float, float, float], yaw: float, mat) -> object:
    """Restrained earth-toned anatomical silhouette of a tethered Anatolian donkey/pack animal for stable chambers."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, yaw)

    parts = [
        ("Barrel", (0.0, 0.0, 0.78), (0.24, 0.52, 0.25), (0.0, 0.0, 0.0)),
        ("Neck", (0.0, 0.46, 0.98), (0.13, 0.18, 0.26), (0.52, 0.0, 0.0)),
        ("Head", (0.0, 0.64, 1.12), (0.10, 0.22, 0.11), (-0.38, 0.0, 0.0)),
        ("EarL", (-0.07, 0.58, 1.28), (0.03, 0.05, 0.13), (-0.15, -0.22, 0.0)),
        ("EarR", (0.07, 0.58, 1.28), (0.03, 0.05, 0.13), (-0.15, 0.22, 0.0)),
        ("LegFL", (-0.13, 0.34, 0.38), (0.055, 0.055, 0.38), (0.0, 0.0, 0.0)),
        ("LegFR", (0.13, 0.34, 0.38), (0.055, 0.055, 0.38), (0.04, 0.0, 0.0)),
        ("LegBL", (-0.13, -0.34, 0.38), (0.06, 0.06, 0.38), (-0.04, 0.0, 0.0)),
        ("LegBR", (0.13, -0.34, 0.38), (0.06, 0.06, 0.38), (0.0, 0.0, 0.0)),
    ]
    for pname, loc, sc, rot in parts:
        bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(0, 0, 0))
        ob = bpy_mod.context.active_object
        ob.name = f"{name}_{pname}"
        ob.parent = root
        ob.location = loc
        ob.scale = sc
        ob.rotation_euler = rot
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.materials.append(mat)
    return root


def _build_stylized_chicken(bpy_mod, name: str, location: Tuple[float, float, float], yaw: float, feather_mat, beak_mat) -> object:
    """Understated stylized Anatolian hen for Segment 08's unverified 1963 disappearing-chicken account."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, yaw)

    parts = [
        ("Body", (0.0, 0.0, 0.19), (0.095, 0.145, 0.095), (0.12, 0.0, 0.0), feather_mat),
        ("Tail", (0.0, -0.14, 0.25), (0.045, 0.085, 0.085), (-0.55, 0.0, 0.0), feather_mat),
        ("Neck", (0.0, 0.11, 0.27), (0.045, 0.050, 0.075), (0.35, 0.0, 0.0), feather_mat),
        ("Head", (0.0, 0.15, 0.34), (0.040, 0.046, 0.040), (0.0, 0.0, 0.0), feather_mat),
        ("Beak", (0.0, 0.20, 0.335), (0.014, 0.028, 0.012), (0.0, 0.0, 0.0), beak_mat),
        ("LegL", (-0.035, 0.01, 0.06), (0.010, 0.010, 0.065), (0.0, 0.0, 0.0), beak_mat),
        ("LegR", (0.035, -0.01, 0.06), (0.010, 0.010, 0.065), (0.0, 0.0, 0.0), beak_mat),
    ]
    for pname, loc, sc, rot, m in parts:
        bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(0, 0, 0))
        ob = bpy_mod.context.active_object
        ob.name = f"{name}_{pname}"
        ob.parent = root
        ob.location = loc
        ob.scale = sc
        ob.rotation_euler = rot
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.materials.append(m)
    return root


def build_animatic_shot_scene(bpy_mod, bmesh_mod, shot_id: str, f0: int = 1, f1: int = 12) -> None:
    """Build purposeful, animated 3D documentary shot for any of the 35 shots (1A..10D) in shot_list.json."""
    from src.assets.character import create_historical_inhabitant
    from src.assets.materials import build_palette_materials
    from src.assets.props import (
        create_arched_tunnel_passage,
        create_carved_cavern_shell,
        create_carved_lamp_niche,
        create_contact_shadow_disc,
        create_in_situ_rock_pier,
        create_pithos_jar,
        create_rock_slab,
        create_rolling_stone_door,
        create_tiny_parcel,
        create_wine_pressing_vat,
        create_woven_basket,
    )
    from src.environments.derinkuyu import (
        _keyframe_subtle_lamp_flicker,
        _surface_elevation,
        build_audition_still_01_chamber,
        build_audition_still_02_cutaway,
        build_audition_still_03_stone_door,
        reset_blender_scene,
    )
    from src.lighting.presets import apply_lighting_preset, create_camera_rig, setup_world_background

    # -----------------------------------------------------------------------
    # GROUP 1: Cutaway / Surface / Ventilation / Population / Closing Pullback
    # -----------------------------------------------------------------------
    cutaway_shots = {
        "1A", "1B", "1C", "1D", "2C", "2D", "3A",
        "4A", "4B", "4D", "7A", "7B", "10B", "10C", "10D",
    }
    if shot_id in cutaway_shots:
        use_daylight_thumb = shot_id in ("1A", "1B")
        build_audition_still_02_cutaway(
            bpy_mod, bmesh_mod, thumbnail_framing=use_daylight_thumb, animate_frames=(f0, f1)
        )
        mats = build_palette_materials(bpy_mod)

        if shot_id == "1A":
            # Wide sunlit Cappadocian village pan across stone houses & fairy chimneys
            create_camera_rig(
                bpy_mod, "Cam_1A",
                start_loc=(-6.8, -14.5, 8.35), target_loc=(-2.5, 2.2, 6.85),
                end_loc=(-2.2, -13.8, 8.05), end_target_loc=(2.4, 2.2, 6.75),
                lens_mm=35.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "1B":
            # Dramatic vertical descent past village foundations into glowing underground chambers!
            create_camera_rig(
                bpy_mod, "Cam_1B",
                start_loc=(-1.2, -21.5, 7.65), target_loc=(-1.2, 0.8, 6.35),
                end_loc=(-1.2, -25.0, 1.45), end_target_loc=(-1.2, 0.6, 0.65),
                lens_mm=34.0, fstop=7.1, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "1C":
            # High-utilization architectural cutaway (~82% frame fill) with progressive downward chamber lighting
            create_camera_rig(
                bpy_mod, "Cam_1C",
                start_loc=(-0.65, -28.8, 0.25), target_loc=(-0.65, 0.5, -0.35),
                end_loc=(-0.65, -30.2, -2.15), end_target_loc=(-0.65, 0.5, -2.55),
                lens_mm=38.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "1D":
            # 25-story comparison tower + close push onto Floor B21 rock-facing window gag!
            _build_25_story_comparison_tower(bpy_mod, mats, f0, f1)
            create_camera_rig(
                bpy_mod, "Cam_1D",
                start_loc=(-4.2, -32.5, -2.6), target_loc=(-4.2, 0.5, -3.2),
                end_loc=(-8.6, -15.5, -9.8), end_target_loc=(-10.6, 0.4, -10.4),
                lens_mm=38.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "2C":
            # Close underground level inspection: tracking across L1 Stables -> L2 Barrel-Vaulted School Hall!
            create_camera_rig(
                bpy_mod, "Cam_2C",
                start_loc=(-6.4, -12.8, 3.85), target_loc=(-6.2, 0.8, 3.55),
                end_loc=(-2.6, -12.2, 1.65), end_target_loc=(-2.8, 0.8, 1.45),
                lens_mm=44.0, fstop=6.3, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "2D":
            # Medium-close deep tier cutaway drift behind archival construction-records dossier
            bpy_mod.context.scene.view_settings.exposure = -0.35
            create_camera_rig(
                bpy_mod, "Cam_2D",
                start_loc=(-2.2, -19.5, -1.2), target_loc=(-2.2, 0.5, -1.5),
                end_loc=(0.4, -19.5, -2.0), end_target_loc=(0.4, 0.5, -2.3),
                lens_mm=40.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "3A":
            # Dusk surface village: inhabitants carrying jars & bundles toward concealed courtyard cellar entrance!
            setup_world_background(bpy_mod, "#262B38", strength=0.30)
            bpy_mod.context.scene.view_settings.exposure = 0.05
            for r_i, (rx0, ry0) in enumerate([(-6.2, 0.85), (-5.1, 1.15), (-7.3, 1.25)]):
                rz0 = _surface_elevation(rx0) + 0.02
                ch = create_historical_inhabitant(
                    bpy_mod, f"RefugeWalker_{r_i}", (rx0, ry0, rz0),
                    yaw_rad=-1.42, mats=mats, height=1.18, pose="carry_vessel",
                )
                ch.location = (rx0, ry0, rz0)
                ch.keyframe_insert(data_path="location", frame=f0)
                rx1 = rx0 + 1.15
                ch.location = (rx1, ry0, _surface_elevation(rx1) + 0.02)
                ch.keyframe_insert(data_path="location", frame=f1)
            clt = bpy_mod.data.lights.new("CellarRefugeGlow", type="POINT")
            clt.energy = 260.0
            clt.color = (1.0, 0.62, 0.25)
            clo = bpy_mod.data.objects.new("CellarRefugeGlow", clt)
            bpy_mod.context.collection.objects.link(clo)
            clo.location = (-3.6, 1.05, _surface_elevation(-3.6) + 0.35)
            create_camera_rig(
                bpy_mod, "Cam_3A",
                start_loc=(-8.8, -8.5, 8.2), target_loc=(-4.6, 1.1, 6.7),
                end_loc=(-6.4, -7.2, 7.8), end_target_loc=(-3.8, 1.1, 6.5),
                lens_mm=38.0, fstop=5.6, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "4A":
            # Close vertical follow-shot down the ~55m ventilation shaft & glowing teal airflow chevrons
            create_camera_rig(
                bpy_mod, "Cam_4A",
                start_loc=(2.85, -13.5, 5.2), target_loc=(2.85, 0.5, 4.6),
                end_loc=(2.85, -13.5, -4.2), end_target_loc=(2.85, 0.5, -4.8),
                lens_mm=44.0, fstop=6.3, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "4B":
            # Macro sectional inspection of prominent teal airflow chevrons branching laterally into L2 & L3 rooms!
            create_camera_rig(
                bpy_mod, "Cam_4B",
                start_loc=(3.8, -9.8, 2.2), target_loc=(3.8, 0.5, 1.8),
                end_loc=(4.1, -9.5, -0.4), end_target_loc=(4.1, 0.5, -0.7),
                lens_mm=46.0, fstop=5.6, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "4D":
            # Tight side-by-side level view: Surface-Open Shaft (x=2.85) vs Surface-Isolated Cistern Well (x=5.50)
            create_camera_rig(
                bpy_mod, "Cam_4D",
                start_loc=(4.2, -14.5, -0.8), target_loc=(4.2, 0.6, -1.6),
                end_loc=(4.5, -13.2, -2.4), end_target_loc=(4.5, 0.6, -2.9),
                lens_mm=42.0, fstop=6.3, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "7A":
            # Closer lower-tier level scan across L3 Cellar -> L4 Refuge Hall -> L5 Cruciform Church occupants!
            for ex_i, (ex_x, ex_z) in enumerate([(-7.4, 4.46), (-2.4, 1.16), (6.2, -0.44), (-2.9, -3.44)]):
                create_historical_inhabitant(
                    bpy_mod, f"SparseOcc_{ex_i}", (ex_x, 0.85, ex_z), yaw_rad=0.5 * ex_i, mats=mats, height=1.08, pose="stand_scale"
                )
            create_camera_rig(
                bpy_mod, "Cam_7A",
                start_loc=(-4.8, -14.8, -0.6), target_loc=(-4.6, 0.6, -1.0),
                end_loc=(-2.8, -14.5, -4.6), end_target_loc=(-2.8, 0.6, -5.0),
                lens_mm=42.0, fstop=6.3, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "7B":
            # Disputed capacity comparison (20,000 popular claim vs ~2,000 room-count estimate)
            bpy_mod.context.scene.view_settings.exposure = -0.15
            create_camera_rig(
                bpy_mod, "Cam_7B",
                start_loc=(0.5, -37.0, -2.2), target_loc=(0.5, 0.6, -2.6),
                end_loc=(-0.8, -39.5, -2.8), end_target_loc=(-0.8, 0.6, -3.1),
                lens_mm=34.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "10B":
            # Gradual pullback from deep glowing chambers to full cross-section
            create_camera_rig(
                bpy_mod, "Cam_10B",
                start_loc=(-2.2, -18.5, -2.6), target_loc=(-2.2, 0.6, -2.9),
                end_loc=(0.4, -37.5, -1.8), end_target_loc=(0.4, 0.6, -2.2),
                lens_mm=34.0, fstop=7.1, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "10C":
            # Twilight pullback to peaceful surface village resting above faintly glowing underground city
            setup_world_background(bpy_mod, "#1C222B", strength=0.18)
            create_camera_rig(
                bpy_mod, "Cam_10C",
                start_loc=(0.2, -32.0, 1.2), target_loc=(0.2, 0.8, 0.8),
                end_loc=(0.0, -26.5, 5.8), end_target_loc=(0.0, 1.5, 4.8),
                lens_mm=35.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "10D":
            # Closing archive completion card backdrop
            bpy_mod.context.scene.view_settings.exposure = -0.85
            create_camera_rig(
                bpy_mod, "Cam_10D",
                start_loc=(0.0, -28.0, 4.5), target_loc=(0.0, 1.5, 3.8),
                end_loc=(0.0, -30.5, 4.8), end_target_loc=(0.0, 1.5, 4.0),
                lens_mm=35.0, fstop=8.0, frame_start=f0, frame_end=f1,
            )
        return

    # -----------------------------------------------------------------------
    # GROUP 2: Volcanic Tuff Excavation, Winery, Storage, Well Curb & Refuge
    # -----------------------------------------------------------------------
    chamber_shots = {"2A", "2B", "3C", "4C", "6A", "6C", "7C", "10A"}
    if shot_id in chamber_shots:
        build_audition_still_01_chamber(bpy_mod, bmesh_mod, animate_frames=(f0, f1))
        mats = build_palette_materials(bpy_mod)

        if shot_id == "2A":
            # Tactile macro raking slider across carved volcanic tuff + iron adze tool resting on stone bench
            bpy_mod.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.022, depth=0.62, location=(-2.72, 1.85, 0.50))
            handle = bpy_mod.context.active_object
            handle.rotation_euler = (math.pi * 0.48, 0.15, 0.55)
            handle.data.materials.append(mats["aged_wood"])
            bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(-2.58, 2.10, 0.52))
            blade = bpy_mod.context.active_object
            blade.scale = (0.18, 0.06, 0.035)
            blade.rotation_euler = (0.1, 0.2, 0.55)
            blade.data.materials.append(mats["stone_door"])

            create_camera_rig(
                bpy_mod, "Cam_2A",
                start_loc=(-0.55, 0.15, 1.52), target_loc=(-1.62, 1.15, 1.46),
                end_loc=(-0.72, 1.45, 1.32), end_target_loc=(-1.72, 2.05, 1.18),
                lens_mm=48.0, fstop=4.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "2B":
            # Inhabitant stone-carver inspecting newly dressed rock pier + quarried tuff blocks on floor
            create_historical_inhabitant(
                bpy_mod, "Excavator_2B", (-0.65, 2.95, -0.03), yaw_rad=0.95, mats=mats, height=1.70, pose="inspect_wall"
            )
            for rb_i, (rx, ry) in enumerate([(-1.05, 2.35), (-0.75, 2.15), (-1.22, 2.65)]):
                create_rock_slab(
                    bpy_mod, bmesh_mod, f"HewnRubble_{rb_i}", (0.28, 0.24, 0.19), (rx, ry, 0.08),
                    mats["tuff_interior"], subdiv=2, perturb=0.03, seed=rb_i + 2.0,
                )
            create_camera_rig(
                bpy_mod, "Cam_2B",
                start_loc=(0.95, -0.65, 1.42), target_loc=(-0.75, 2.75, 1.25),
                end_loc=(0.45, 0.55, 1.38), end_target_loc=(-0.85, 3.05, 1.28),
                lens_mm=32.0, fstop=4.8, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "3C":
            # Warm refuge hall with sheltered inhabitants resting among provisions
            create_historical_inhabitant(
                bpy_mod, "Refugee_3C_A", (-0.95, 2.85, -0.03), yaw_rad=-0.45, mats=mats, height=1.68, pose="stand_scale"
            )
            create_historical_inhabitant(
                bpy_mod, "Refugee_3C_B", (0.75, 3.35, -0.03), yaw_rad=2.15, mats=mats, height=1.64, pose="carry_vessel"
            )
            create_camera_rig(
                bpy_mod, "Cam_3C",
                start_loc=(0.55, -1.95, 1.48), target_loc=(-0.25, 3.45, 1.18),
                end_loc=(0.15, -0.65, 1.38), end_target_loc=(-0.15, 3.65, 1.15),
                lens_mm=29.0, fstop=4.8, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "4C":
            # Subterranean stone wellhead curb & rising water bucket inside chamber!
            bpy_mod.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.58, depth=0.62, location=(-0.35, 2.55, 0.28))
            curb = bpy_mod.context.active_object
            curb.data.materials.append(mats["tuff_interior"])
            bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.44, depth=0.08, location=(-0.35, 2.55, 0.56))
            wsurf = bpy_mod.context.active_object
            wsurf.data.materials.append(mats["water_deep"])
            # Wooden windlass posts + crossbeam + rising bucket!
            for wx in (-0.92, 0.22):
                bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(wx, 2.55, 0.85))
                post = bpy_mod.context.active_object
                post.scale = (0.09, 0.09, 1.25)
                post.data.materials.append(mats["aged_wood"])
            bpy_mod.ops.mesh.primitive_cylinder_add(
                vertices=12, radius=0.06, depth=1.32, location=(-0.35, 2.55, 1.42), rotation=(0.0, math.pi * 0.5, 0.0)
            )
            axle = bpy_mod.context.active_object
            axle.data.materials.append(mats["aged_wood"])
            bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.16, depth=0.28, location=(-0.35, 2.55, 0.68))
            bkt = bpy_mod.context.active_object
            bkt.data.materials.append(mats["aged_wood"])
            bkt.location.z = 0.58
            bkt.keyframe_insert(data_path="location", index=2, frame=f0)
            bkt.location.z = 1.08
            bkt.keyframe_insert(data_path="location", index=2, frame=f1)
            create_camera_rig(
                bpy_mod, "Cam_4C",
                start_loc=(0.85, 0.25, 1.38), target_loc=(-0.35, 2.55, 0.78),
                end_loc=(0.52, 0.85, 1.24), end_target_loc=(-0.35, 2.55, 0.86),
                lens_mm=38.0, fstop=4.2, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "6A":
            # Storage hall dolly focusing on rows of terracotta pithoi & reed grain baskets
            create_camera_rig(
                bpy_mod, "Cam_6A",
                start_loc=(-0.35, -1.65, 1.32), target_loc=(-2.45, 2.85, 0.78),
                end_loc=(-0.65, 0.35, 1.24), end_target_loc=(-2.25, 4.65, 0.72),
                lens_mm=32.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "6C":
            # Close-up lingering dolly on the sirahane wine-pressing vat, spout, dark must & amphorae!
            create_camera_rig(
                bpy_mod, "Cam_6C",
                start_loc=(0.35, 0.95, 1.26), target_loc=(2.25, 3.15, 0.52),
                end_loc=(0.65, 1.65, 1.12), end_target_loc=(2.15, 3.25, 0.44),
                lens_mm=40.0, fstop=4.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "7C":
            # Crowded temporary-refuge quarters ("strong opinions about their neighbors")
            for nb_i, (nx, ny, nyaw) in enumerate([
                (-1.05, 2.15, -0.6), (-0.42, 2.55, 1.8), (0.35, 2.25, 2.4), (0.95, 2.75, 1.2)
            ]):
                create_historical_inhabitant(
                    bpy_mod, f"Neighbor_{nb_i}", (nx, ny, -0.03), yaw_rad=nyaw, mats=mats, height=1.67, pose="stand_scale"
                )
            create_camera_rig(
                bpy_mod, "Cam_7C",
                start_loc=(-0.15, -0.85, 1.36), target_loc=(-0.05, 2.45, 1.15),
                end_loc=(0.05, 0.15, 1.32), end_target_loc=(-0.05, 2.55, 1.15),
                lens_mm=34.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "10A":
            # Quiet empty golden-amber chamber drift at start of closing segment
            bpy_mod.context.scene.view_settings.exposure = 0.12
            create_camera_rig(
                bpy_mod, "Cam_10A",
                start_loc=(-0.25, -1.85, 1.38), target_loc=(0.25, 4.85, 1.20),
                end_loc=(0.22, -0.95, 1.34), end_target_loc=(-0.15, 5.15, 1.18),
                lens_mm=30.0, fstop=5.0, frame_start=f0, frame_end=f1,
            )
        return

    # -----------------------------------------------------------------------
    # GROUP 3: Rolling Stone Doors, Narrow Stepped Corridors & Tiny Parcel
    # -----------------------------------------------------------------------
    door_shots = {"3B", "5A", "5B", "5C"}
    if shot_id in door_shots:
        animate_push = (f0, f1) if shot_id == "5B" else None
        build_audition_still_03_stone_door(bpy_mod, bmesh_mod, animate_frames=animate_push)
        mats = build_palette_materials(bpy_mod)
        _keyframe_subtle_lamp_flicker(bpy_mod, f0, f1)

        if shot_id == "3B":
            # First-person traversal descending narrow carved steps behind a retreating inhabitant!
            if "Inhabitant_Hero" in bpy_mod.data.objects:
                bpy_mod.data.objects["Inhabitant_Hero"].hide_render = True
            if "CircularStoneDoor_Hero" in bpy_mod.data.objects:
                bpy_mod.data.objects["CircularStoneDoor_Hero"].location.x = 1.65  # Rolled open into wall slot!
            walker = create_historical_inhabitant(
                bpy_mod, "TunnelDescender", (-0.52, 4.35, 0.32), yaw_rad=0.08, mats=mats, height=1.66, pose="carry_vessel"
            )
            walker.location = (-0.48, 3.85, 0.24)
            walker.keyframe_insert(data_path="location", frame=f0)
            walker.location = (-0.62, 5.25, 0.48)
            walker.keyframe_insert(data_path="location", frame=f1)
            create_camera_rig(
                bpy_mod, "Cam_3B",
                start_loc=(-0.42, 1.35, 1.24), target_loc=(-0.55, 4.85, 0.96),
                end_loc=(-0.46, 2.75, 1.28), end_target_loc=(-0.66, 6.05, 1.12),
                lens_mm=28.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "5A":
            # Raking macro detail orbit across chiseled circular stone door face, bevel rim & center hole
            if "Inhabitant_Hero" in bpy_mod.data.objects:
                bpy_mod.data.objects["Inhabitant_Hero"].location.x = 2.45
            create_camera_rig(
                bpy_mod, "Cam_5A",
                start_loc=(-0.82, 0.28, 0.92), target_loc=(0.05, 1.98, 0.84),
                end_loc=(0.24, 0.36, 0.98), end_target_loc=(0.02, 1.98, 0.82),
                lens_mm=45.0, fstop=4.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "5B":
            # Full V4 planted-boot rolling stone door push + foreground tiny parcel on threshold ledge!
            parcel = bpy_mod.data.objects.get("TinyParcel_Gag")
            if parcel:
                parcel.location = (-1.12, 1.52, 0.03)
            create_camera_rig(
                bpy_mod, "Cam_5B",
                start_loc=(-1.34, -1.78, 1.02), target_loc=(0.14, 1.96, 0.90),
                end_loc=(-1.06, -1.36, 0.96), end_target_loc=(0.00, 1.98, 0.88),
                lens_mm=36.0, fstop=4.2, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "5C":
            # Claustrophobic single-file tunnel looking from outer corridor toward the sealed circular stone door!
            door = bpy_mod.data.objects.get("CircularStoneDoor_Hero")
            if door:
                door.location.x = -0.38  # Sealed squarely across the single-person doorway!
            if "Inhabitant_Hero" in bpy_mod.data.objects:
                bpy_mod.data.objects["Inhabitant_Hero"].hide_render = True
            # Place tiny parcel helplessly outside the sealed stone door!
            parcel = bpy_mod.data.objects.get("TinyParcel_Gag")
            if parcel:
                parcel.location = (-0.52, 2.72, 0.10)
            create_camera_rig(
                bpy_mod, "Cam_5C",
                start_loc=(-0.58, 5.45, 1.18), target_loc=(-0.42, 2.15, 0.86),
                end_loc=(-0.48, 3.85, 1.02), end_target_loc=(-0.40, 2.15, 0.84),
                lens_mm=30.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        return

    # -----------------------------------------------------------------------
    # GROUP 4: Upper-Level Stables (6B) & Cruciform Underground Church (6D)
    # -----------------------------------------------------------------------
    if shot_id in ("6B", "6D"):
        reset_blender_scene(bpy_mod, exposure=0.24)
        mats = build_palette_materials(bpy_mod)
        apply_lighting_preset(bpy_mod, "warm_interior")

        if shot_id == "6B":
            create_carved_cavern_shell(
                bpy_mod, "StablesCavern", width=6.8, length=8.2, height=2.65, y_start=-2.2,
                wall_mat=mats["tuff_interior"], floor_mat=mats["tuff_floor"], double_vault=False,
                end_openings=[(0.0, 0.82, 1.92)], seed=4.4,
            )
            # Row of carved stone livestock mangers along left wall + tethered pack animals + inhabitant tending!
            for m_i, my in enumerate((0.6, 2.2, 3.8)):
                create_rock_slab(
                    bpy_mod, bmesh_mod, f"StoneManger_{m_i}", (0.85, 1.18, 0.62), (-2.65, my, 0.28),
                    mats["tuff_interior"], subdiv=3, perturb=0.04, seed=m_i + 3.1,
                )
                create_woven_basket(bpy_mod, f"FodderBasket_{m_i}", (-1.95, my + 0.55, -0.01), 0.28, 0.34, mats["basket_reed"])
            _build_stylized_pack_animal(bpy_mod, "Donkey_01", (-1.55, 1.15, 0.0), yaw=-1.35, mat=mats["garment_wool"])
            _build_stylized_pack_animal(bpy_mod, "Donkey_02", (-1.48, 3.05, 0.0), yaw=-1.52, mat=mats["aged_wood"])
            create_historical_inhabitant(
                bpy_mod, "StableKeeper", (0.55, 2.35, -0.03), yaw_rad=1.35, mats=mats, height=1.68, pose="carry_vessel"
            )
            create_carved_lamp_niche(
                bpy_mod, "StableLamp_L", (-2.95, 1.55, 1.75), -math.pi * 0.45,
                mats["tuff_interior"], mats["tuff_soot"], mats["terracotta"], mats["lamp_flame"], energy=115.0,
            )
            create_carved_lamp_niche(
                bpy_mod, "StableLamp_R", (2.95, 2.85, 1.72), math.pi * 0.62,
                mats["tuff_interior"], mats["tuff_soot"], mats["terracotta"], mats["lamp_flame"], energy=95.0,
            )
            _keyframe_subtle_lamp_flicker(bpy_mod, f0, f1)
            create_camera_rig(
                bpy_mod, "Cam_6B",
                start_loc=(1.15, -1.65, 1.44), target_loc=(-1.35, 2.15, 0.92),
                end_loc=(0.65, -0.35, 1.36), end_target_loc=(-1.45, 2.75, 0.95),
                lens_mm=30.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        else:  # 6D — Cruciform (cross-shaped) rock-cut church with barrel vault & transept arms!
            create_carved_cavern_shell(
                bpy_mod, "ChurchNave", width=4.6, length=10.6, height=3.45, y_start=-2.6,
                wall_mat=mats["tuff_interior"], floor_mat=mats["tuff_floor"], double_vault=False,
                end_openings=[(0.0, 1.15, 2.45)], seed=6.8,
            )
            # Intersecting Left & Right Transept Arms forming unmistakable cross-shaped floor plan!
            for side_sgn, tname in ((-1.0, "TranseptWest"), (1.0, "TranseptEast")):
                bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(side_sgn * 3.4, 3.4, 1.35))
                arm_box = bpy_mod.context.active_object
                arm_box.name = tname
                arm_box.scale = (3.2, 3.2, 2.75)
                for poly in arm_box.data.polygons:
                    poly.flip()
                arm_box.data.materials.append(mats["tuff_interior"])
            # Raised rock-cut apse altar platform + barrel-vault stone ribs + 4 crossing piers
            create_rock_slab(
                bpy_mod, bmesh_mod, "ApseDais", (2.4, 1.6, 0.28), (0.0, 6.8, 0.12),
                mats["tuff_floor"], subdiv=3, perturb=0.02, seed=7.1,
            )
            create_rock_slab(
                bpy_mod, bmesh_mod, "StoneAltarBlock", (0.95, 0.62, 0.88), (0.0, 6.9, 0.62),
                mats["tuff_interior"], subdiv=3, perturb=0.025, seed=7.5,
            )
            for px in (-1.85, 1.85):
                for py in (1.75, 4.95):
                    create_in_situ_rock_pier(
                        bpy_mod, f"ChurchPier_{px}_{py}", (px, py, 0.0), height=3.32,
                        base_rx=0.38, base_ry=0.38, material=mats["tuff_interior"], seed=abs(px + py),
                    )
            for ry in (0.8, 2.6, 4.4, 6.2):
                bpy_mod.ops.mesh.primitive_torus_add(
                    major_radius=2.15, minor_radius=0.14, major_segments=28, minor_segments=10,
                    location=(0.0, ry, 2.15), rotation=(math.pi * 0.5, 0.0, 0.0),
                )
                rib = bpy_mod.context.active_object
                rib.scale = (1.0, 0.68, 1.0)
                rib.data.materials.append(mats["tuff_interior"])
            for lx, ly, le in ((-1.55, 1.85, 110.0), (1.55, 1.85, 110.0), (-2.6, 3.4, 95.0), (2.6, 3.4, 95.0), (0.0, 6.5, 145.0)):
                lt = bpy_mod.data.lights.new("ChurchLamp", type="POINT")
                lt.energy = le
                lt.color = (1.0, 0.67, 0.30)
                lo = bpy_mod.data.objects.new("ChurchLamp", lt)
                bpy_mod.context.collection.objects.link(lo)
                lo.location = (lx, ly, 2.05)
            _keyframe_subtle_lamp_flicker(bpy_mod, f0, f1)
            create_camera_rig(
                bpy_mod, "Cam_6D",
                start_loc=(0.0, -2.05, 2.68), target_loc=(0.0, 4.65, 1.08),
                end_loc=(0.0, -0.65, 2.24), end_target_loc=(0.0, 5.45, 1.18),
                lens_mm=26.0, fstop=5.0, frame_start=f0, frame_end=f1,
            )
        return

    # -----------------------------------------------------------------------
    # GROUP 5: 1963 Basement Renovation & Disappearing Chicken Story (8A..8D)
    # -----------------------------------------------------------------------
    if shot_id in ("8A", "8B", "8C", "8D"):
        reset_blender_scene(bpy_mod, exposure=0.24)
        mats = build_palette_materials(bpy_mod)
        apply_lighting_preset(bpy_mod, "warm_interior")

        # 1963 Anatolian cut-stone domestic basement room in front (y = -2.5 .. +1.8)
        create_carved_cavern_shell(
            bpy_mod, "Basement1963", width=5.2, length=4.5, height=2.55, y_start=-2.5,
            wall_mat=mats["village_masonry"], floor_mat=mats["tuff_floor"], double_vault=False,
            end_openings=[(0.15, 0.56, 1.48)], seed=8.1,
        )
        # Ancient descending rock-cut Derinkuyu passage hidden directly behind the breached masonry wall!
        create_arched_tunnel_passage(
            bpy_mod, "Hidden1963Tunnel", start_loc=(0.15, 1.92, -0.05), length=5.8, width=1.22, height=1.88,
            slope_z=-0.95, curve_x=0.38, wall_mat=mats["tuff_interior"], floor_mat=mats["tuff_floor"], num_steps=9, seed=8.6,
        )
        # Breached masonry blocks scattered beside the wall gap
        for bi, (bx, by, bz) in enumerate([(-0.48, 1.52, 0.11), (0.68, 1.48, 0.11), (-0.28, 1.38, 0.09)]):
            bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, bz))
            blk = bpy_mod.context.active_object
            blk.scale = (0.34, 0.22, 0.18)
            blk.rotation_euler = (0.05, -0.08, 0.4 * bi)
            blk.data.materials.append(mats["village_masonry"])

        # Warm 1960s bare filament bulb in basement + mysterious deep amber glow far down the ancient tunnel
        bulb = bpy_mod.data.lights.new("Bulb1963", type="POINT")
        bulb.energy = 135.0
        bulb.color = (1.0, 0.82, 0.56)
        bo = bpy_mod.data.objects.new("Bulb1963", bulb)
        bpy_mod.context.collection.objects.link(bo)
        bo.location = (-0.45, -0.25, 2.15)

        deep_lt = bpy_mod.data.lights.new("AncientTunnelGlow", type="POINT")
        deep_lt.energy = 95.0
        deep_lt.color = (1.0, 0.62, 0.26)
        dlo = bpy_mod.data.objects.new("AncientTunnelGlow", deep_lt)
        bpy_mod.context.collection.objects.link(dlo)
        dlo.location = (0.38, 5.45, -0.15)

        if shot_id == "8A":
            create_historical_inhabitant(
                bpy_mod, "Homeowner1963", (-0.65, 1.15, -0.03), yaw_rad=-0.45, mats=mats, height=1.70, pose="modern_visitor"
            )
            create_camera_rig(
                bpy_mod, "Cam_8A",
                start_loc=(1.15, -1.85, 1.38), target_loc=(-0.25, 1.55, 0.96),
                end_loc=(0.65, -0.95, 1.32), end_target_loc=(-0.05, 1.75, 0.92),
                lens_mm=34.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "8B":
            # Understated stylized chicken stepping quietly through the masonry gap into shadow!
            hen = _build_stylized_chicken(
                bpy_mod, "AnatolianHen", (0.05, 1.25, 0.0), yaw=-0.12,
                feather_mat=mats["chicken_feather"], beak_mat=mats["bronze_clasp"],
            )
            hen.location = (0.02, 1.18, 0.0)
            hen.keyframe_insert(data_path="location", frame=f0)
            hen.location = (0.14, 2.08, -0.04)
            hen.keyframe_insert(data_path="location", frame=f1)
            create_camera_rig(
                bpy_mod, "Cam_8B",
                start_loc=(-0.52, -0.15, 0.58), target_loc=(0.10, 1.78, 0.28),
                end_loc=(-0.38, 0.35, 0.54), end_target_loc=(0.14, 2.05, 0.24),
                lens_mm=42.0, fstop=4.0, frame_start=f0, frame_end=f1,
            )
        elif shot_id == "8C":
            # Camera drifts straight through the breached basement wall to reveal ancient descending rock-cut tunnels!
            create_camera_rig(
                bpy_mod, "Cam_8C",
                start_loc=(0.08, 0.45, 1.05), target_loc=(0.22, 4.65, 0.25),
                end_loc=(0.16, 2.25, 0.92), end_target_loc=(0.42, 6.25, -0.35),
                lens_mm=30.0, fstop=4.5, frame_start=f0, frame_end=f1,
            )
        else:  # 8D — Restrained archival distinction between official 1963 rediscovery & unverified chicken lore
            bpy_mod.context.scene.view_settings.exposure = -0.10
            create_camera_rig(
                bpy_mod, "Cam_8D",
                start_loc=(0.20, 2.35, 0.88), target_loc=(0.42, 6.25, -0.35),
                end_loc=(0.28, 3.15, 0.72), end_target_loc=(0.48, 6.65, -0.52),
                lens_mm=32.0, fstop=5.0, frame_start=f0, frame_end=f1,
            )
        return

    # -----------------------------------------------------------------------
    # GROUP 6: Modern Visitor Exploration & ~10% Accessible Stairs (9A..9C)
    # -----------------------------------------------------------------------
    reset_blender_scene(bpy_mod, exposure=0.22)
    mats = build_palette_materials(bpy_mod)
    apply_lighting_preset(bpy_mod, "modern_visitor")

    create_carved_cavern_shell(
        bpy_mod, "ModernVisitorHall", width=5.6, length=6.8, height=2.68, y_start=-2.6,
        wall_mat=mats["tuff_interior"], floor_mat=mats["tuff_floor"], double_vault=False,
        end_openings=[(-0.35, 0.56, 1.82)], seed=9.2,
    )
    create_arched_tunnel_passage(
        bpy_mod, "ModernSteepStairs", start_loc=(-0.35, 4.05, 0.0), length=5.4, width=1.08, height=1.84,
        slope_z=-1.15, curve_x=-0.28, wall_mat=mats["tuff_interior"], floor_mat=mats["tuff_floor"], num_steps=11, seed=9.6,
    )
    # Modern low-mounted metal LED uplight fixtures + black rubber conduit cable + steel visitor handrail!
    for fy in (-1.2, 0.8, 2.8, 5.2, 7.2):
        fx = 1.45 if fy < 3.6 else 0.12
        fz = 0.08 if fy < 3.6 else -0.35
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(fx, fy, fz))
        fix = bpy_mod.context.active_object
        fix.scale = (0.16, 0.22, 0.10)
        fix.data.materials.append(mats["leather_dark"])
        ult = bpy_mod.data.lights.new(f"ModernUplight_{fy}", type="POINT")
        ult.energy = 78.0
        ult.color = (1.0, 0.90, 0.74)
        ulo = bpy_mod.data.objects.new(f"ModernUplight_{fy}", ult)
        bpy_mod.context.collection.objects.link(ulo)
        ulo.location = (fx - 0.12, fy, fz + 0.22)

    # Tubular steel handrail descending the narrow visitor staircase
    bpy_mod.ops.mesh.primitive_cylinder_add(
        vertices=12, radius=0.022, depth=5.2, location=(-0.82, 6.55, 0.35), rotation=(1.36, 0.0, -0.05)
    )
    rail = bpy_mod.context.active_object
    rail.data.materials.append(mats["archival_teal"])

    create_rolling_stone_door(
        bpy_mod, bmesh_mod, "AncientVisitorDoor", (0.78, 3.25, 0.84),
        radius=0.86, thickness=0.40, hole_radius=0.085, rotation_euler=(0.0, 0.15, -0.18), material=mats["stone_door"],
    )

    if shot_id == "9A":
        create_camera_rig(
            bpy_mod, "Cam_9A",
            start_loc=(-0.45, -2.15, 1.36), target_loc=(0.35, 3.25, 1.05),
            end_loc=(-0.25, -0.45, 1.32), end_target_loc=(0.25, 3.65, 1.02),
            lens_mm=30.0, fstop=4.8, frame_start=f0, frame_end=f1,
        )
    elif shot_id == "9B":
        # Smooth steady descent down steep narrow modern-lit visitor stairs (~10% accessible!)
        create_camera_rig(
            bpy_mod, "Cam_9B",
            start_loc=(-0.35, 3.65, 1.24), target_loc=(-0.48, 7.85, 0.05),
            end_loc=(-0.46, 5.65, 0.82), end_target_loc=(-0.58, 8.95, -0.42),
            lens_mm=28.0, fstop=4.8, frame_start=f0, frame_end=f1,
        )
    else:  # 9C — Modern visitor silhouette standing beside ancient rolling stone door for human scale!
        vis = create_historical_inhabitant(
            bpy_mod, "ModernVisitor_9C", (-0.28, 2.85, -0.03), yaw_rad=-1.15, mats=mats, height=1.72, pose="modern_visitor"
        )
        vis.rotation_euler.z = -1.22
        vis.keyframe_insert(data_path="rotation_euler", index=2, frame=f0)
        vis.rotation_euler.z = -1.02
        vis.keyframe_insert(data_path="rotation_euler", index=2, frame=f1)
        create_camera_rig(
            bpy_mod, "Cam_9C",
            start_loc=(-0.95, -0.25, 1.22), target_loc=(0.28, 3.05, 0.94),
            end_loc=(-0.72, 0.35, 1.18), end_target_loc=(0.32, 3.10, 0.92),
            lens_mm=35.0, fstop=4.5, frame_start=f0, frame_end=f1,
        )
