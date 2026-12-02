"""Reusable lighting and camera presets for Blender scenes."""
from __future__ import annotations

import math
from typing import Tuple


def setup_world_background(bpy_mod, hex_col: str = "#191D21", strength: float = 0.18) -> None:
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
        setup_world_background(bpy_mod, "#6E7F8C", strength=0.55)
        sun = bpy_mod.data.lights.new("Sun_Cappadocia", type="SUN")
        sun.energy = 3.2
        sun.color = (1.0, 0.90, 0.76)
        sun.angle = math.radians(4.5)
        sobj = bpy_mod.data.objects.new("Sun_Cappadocia", sun)
        bpy_mod.context.collection.objects.link(sobj)
        sobj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-38))

    elif preset == "technical_cutaway":
        setup_world_background(bpy_mod, "#191D21", strength=0.35)
        sun = bpy_mod.data.lights.new("Sun_TopDaylight", type="SUN")
        sun.energy = 2.6
        sun.color = (1.0, 0.91, 0.78)
        sun.angle = math.radians(6.0)
        sobj = bpy_mod.data.objects.new("Sun_TopDaylight", sun)
        bpy_mod.context.collection.objects.link(sobj)
        sobj.rotation_euler = (math.radians(46), math.radians(12), math.radians(-28))

        fill = bpy_mod.data.lights.new("Area_CutawayFill", type="AREA")
        fill.energy = 420.0
        fill.size = 18.0
        fill.color = (0.76, 0.86, 0.88)
        fobj = bpy_mod.data.objects.new("Area_CutawayFill", fill)
        bpy_mod.context.collection.objects.link(fobj)
        fobj.location = (0.0, -22.0, -6.0)
        fobj.rotation_euler = (math.radians(82), 0.0, 0.0)

    elif preset == "modern_visitor":
        setup_world_background(bpy_mod, "#191D21", strength=0.14)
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

    else:  # warm_interior / closing_atmospheric
        setup_world_background(bpy_mod, "#191D21", strength=0.16)
        # Soft ambient bounce fill so shadowed rock crevices stay readable without crushing blacks
        fill = bpy_mod.data.lights.new("InteriorBounceFill", type="AREA")
        fill.energy = 18.0
        fill.size = 4.5
        fill.color = (0.85, 0.72, 0.58)
        fobj = bpy_mod.data.objects.new("InteriorBounceFill", fill)
        bpy_mod.context.collection.objects.link(fobj)
        fobj.location = (0.0, -2.5, 1.8)
        fobj.rotation_euler = (math.radians(75), 0.0, 0.0)


def create_camera_rig(
    bpy_mod,
    name: str,
    start_loc: Tuple[float, float, float],
    target_loc: Tuple[float, float, float],
    lens_mm: float = 32.0,
    fstop: float = 4.0,
    end_loc: Tuple[float, float, float] | None = None,
    frame_start: int = 1,
    frame_end: int = 90,
):
    """Create a Track-To camera with smooth Bezier keyframed motion and controlled DOF."""
    cam_data = bpy_mod.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.12
    cam_data.clip_end = 250.0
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

    bpy_mod.context.scene.camera = cam_obj
    return cam_obj, target
