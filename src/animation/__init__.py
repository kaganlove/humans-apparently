"""Procedural mechanism and restrained character animation helpers."""
from __future__ import annotations

import math


def animate_rolling_stone_door(
    door_obj,
    x_open: float,
    x_closed: float,
    radius: float,
    frame_start: int,
    frame_end: int,
) -> None:
    """Physically coupled translation + rotation (theta = -dx / radius) preventing floor slip or wall clipping."""
    dx = x_closed - x_open
    dtheta = -dx / max(radius, 0.05)

    door_obj.location.x = x_open
    door_obj.rotation_euler.y = 0.0
    door_obj.keyframe_insert(data_path="location", index=0, frame=frame_start)
    door_obj.keyframe_insert(data_path="rotation_euler", index=1, frame=frame_start)

    door_obj.location.x = x_closed
    door_obj.rotation_euler.y = dtheta
    door_obj.keyframe_insert(data_path="location", index=0, frame=frame_end)
    door_obj.keyframe_insert(data_path="rotation_euler", index=1, frame=frame_end)

    if door_obj.animation_data and door_obj.animation_data.action:
        for fc in door_obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
