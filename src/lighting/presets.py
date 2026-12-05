"""Cinematic V3 lighting and camera presets for Derinkuyu interiors, museum cutaways, and daylight-contrast thumbnails."""
from __future__ import annotations

import math
from typing import Tuple


def setup_world_background(bpy_mod, hex_col: str = "#191D21", strength: float = 0.14) -> None:
    from src.assets.materials import srgb_to_linear

    world = bpy_mod.context.scene.world
    if world is None:
        world = bpy_mod.data.worlds.new("ArchiveWorld")
        bpy_mod.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = srgb_to_linear(hex_col)
        bg.inputs[1].default_value = strength


def apply_lighting_preset(bpy_mod, preset: str) -> None:
    if preset == "surface_daylight":
        setup_world_background(bpy_mod, "#6E7F8C", strength=0.60)
        sun = bpy_mod.data.lights.new("Sun_Cappadocia", type="SUN")
        sun.energy = 4.2
        sun.color = (1.0, 0.89, 0.74)
        sun.angle = math.radians(3.0)
        sobj = bpy_mod.data.objects.new("Sun_Cappadocia", sun)
        bpy_mod.context.collection.objects.link(sobj)
        sobj.rotation_euler = (math.radians(54), math.radians(22), math.radians(-36))

    elif preset == "technical_cutaway":
        # Museum architectural section: crisp golden raking Anatolian sunlight on surface village
        # + restrained cool gallery fill so irregular fractured bedrock reads clearly without washing out chambers
        setup_world_background(bpy_mod, "#191D21", strength=0.14)
        sun = bpy_mod.data.lights.new("Sun_TopDaylight", type="SUN")
        sun.energy = 4.8
        sun.color = (1.0, 0.89, 0.72)
        sun.angle = math.radians(2.2)
        sobj = bpy_mod.data.objects.new("Sun_TopDaylight", sun)
        bpy_mod.context.collection.objects.link(sobj)
        sobj.rotation_euler = (math.radians(60), math.radians(-22), math.radians(36))

        fill = bpy_mod.data.lights.new("Area_CutawayMuseumFill", type="AREA")
        fill.energy = 580.0
        fill.size = 26.0
        fill.color = (0.76, 0.84, 0.90)
        fobj = bpy_mod.data.objects.new("Area_CutawayMuseumFill", fill)
        bpy_mod.context.collection.objects.link(fobj)
        fobj.location = (-8.0, -32.0, 1.5)
        fobj.rotation_euler = (math.radians(84), 0.0, math.radians(-14))

    elif preset == "documentary_thumbnail_cutaway":
        # High-contrast National Geographic / BBC documentary key-art lighting for Candidate A:
        # Brilliant golden afternoon daylight raking across surface settlement vs. deep subterranean rock & warm firelit rooms!
        setup_world_background(bpy_mod, "#26333D", strength=0.16)
        sun = bpy_mod.data.lights.new("Sun_DocumentaryDaylight", type="SUN")
        sun.energy = 6.4
        sun.color = (1.0, 0.91, 0.76)
        sun.angle = math.radians(1.9)
        sobj = bpy_mod.data.objects.new("Sun_DocumentaryDaylight", sun)
        bpy_mod.context.collection.objects.link(sobj)
        sobj.rotation_euler = (math.radians(58), math.radians(-26), math.radians(38))

        fill = bpy_mod.data.lights.new("Area_SubterraneanRockFill", type="AREA")
        fill.energy = 440.0
        fill.size = 24.0
        fill.color = (0.68, 0.78, 0.88)
        fobj = bpy_mod.data.objects.new("Area_SubterraneanRockFill", fill)
        bpy_mod.context.collection.objects.link(fobj)
        fobj.location = (-6.0, -28.0, 1.0)
        fobj.rotation_euler = (math.radians(84), 0.0, math.radians(-10))

    elif preset == "modern_visitor":
        setup_world_background(bpy_mod, "#191D21", strength=0.10)
        for idx, y_pos in enumerate((-2.5, 0.5, 3.5)):
            lt = bpy_mod.data.lights.new(f"ModernWalkway_{idx}", type="SPOT")
            lt.energy = 110.0
            lt.color = (1.0, 0.86, 0.68)
            lt.spot_size = math.radians(78)
            lt.spot_blend = 0.55
            lo = bpy_mod.data.objects.new(f"ModernWalkway_{idx}", lt)
            bpy_mod.context.collection.objects.link(lo)
            lo.location = (0.6, y_pos, 0.35)
            lo.rotation_euler = (math.radians(-65), math.radians(20), 0.0)

    else:  # warm_interior — high-contrast chiaroscuro subterranean lighting!
        # Deep Archive Charcoal shadow floor (#191D21) + restrained cool indirect fill so raking amber oil lamps carve real shadows!
        setup_world_background(bpy_mod, "#15191D", strength=0.025)
        fill = bpy_mod.data.lights.new("InteriorCoolShadowFill", type="AREA")
        fill.energy = 9.5
        fill.size = 4.5
        fill.color = (0.68, 0.78, 0.86)  # subtle cool subterranean stone shadow fill (eliminates muddy orange-brown wash!)
        fobj = bpy_mod.data.objects.new("InteriorCoolShadowFill", fill)
        bpy_mod.context.collection.objects.link(fobj)
        fobj.location = (-1.2, -2.4, 1.85)
        fobj.rotation_euler = (math.radians(76), 0.0, math.radians(-14))


def create_camera_rig(
    bpy_mod,
    name: str,
    start_loc: Tuple[float, float, float],
    target_loc: Tuple[float, float, float],
    lens_mm: float = 32.0,
    fstop: float = 5.6,
    end_loc: Tuple[float, float, float] | None = None,
    end_target_loc: Tuple[float, float, float] | None = None,
    frame_start: int = 1,
    frame_end: int = 90,
):
    """Create a Track-To camera with smooth Bezier keyframed motion and restrained architectural DOF."""
    cam_data = bpy_mod.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.12
    cam_data.clip_end = 300.0
    cam_obj = bpy_mod.data.objects.new(name, cam_data)
    bpy_mod.context.collection.objects.link(cam_obj)
    cam_obj.location = start_loc

    target = bpy_mod.data.objects.new(name + "_Target", None)
    bpy_mod.context.collection.objects.link(target)
    target.location = target_loc

    cns = cam_obj.constraints.new(type="TRACK_TO")
    cns.target = target
    cns.track_axis = "TRACK_NEGATIVE_Z"
    cns.up_axis = "UP_Y"

    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = fstop

    if end_loc is not None and frame_end > frame_start:
        cam_obj.location = start_loc
        cam_obj.keyframe_insert(data_path="location", frame=frame_start)
        cam_obj.location = end_loc
        cam_obj.keyframe_insert(data_path="location", frame=frame_end)
        if cam_obj.animation_data and cam_obj.animation_data.action:
            for fc in cam_obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"

    if end_target_loc is not None and frame_end > frame_start:
        target.location = target_loc
        target.keyframe_insert(data_path="location", frame=frame_start)
        target.location = end_target_loc
        target.keyframe_insert(data_path="location", frame=frame_end)
        if target.animation_data and target.animation_data.action:
            for fc in target.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"

    bpy_mod.context.scene.camera = cam_obj
    return cam_obj, target
