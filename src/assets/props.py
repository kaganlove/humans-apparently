"""Reusable modular Blender 3D assets for Derinkuyu interiors, cutaways, and figures."""
from __future__ import annotations

import math
from typing import Tuple


def _perturb_rock_vertices(obj, amplitude: float = 0.08, freq: float = 1.7, seed: float = 0.0) -> None:
    """Deterministic multi-harmonic vertex displacement so carved rock never looks like flat concrete."""
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        n1 = math.sin(x * freq + seed) * math.cos(y * freq * 1.13 - seed) * math.sin(z * freq * 0.91 + 1.2)
        n2 = 0.45 * math.sin(x * freq * 2.7 + 2.1) * math.cos(z * freq * 2.3 + y * 1.4)
        disp = amplitude * (n1 + n2)
        v.co.x += disp * 0.65
        v.co.y += disp * 0.65
        v.co.z += disp * 0.45
    obj.data.update()


def _smooth_shade(obj) -> None:
    for poly in obj.data.polygons:
        poly.use_smooth = True


def create_rock_slab(
    bpy_mod,
    bmesh_mod,
    name: str,
    size: Tuple[float, float, float],
    location: Tuple[float, float, float],
    material,
    subdiv: int = 4,
    perturb: float = 0.06,
    seed: float = 0.0,
):
    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)
    bm = bmesh_mod.new()
    bmesh_mod.ops.create_cube(bm, size=1.0)
    bmesh_mod.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    if perturb > 0:
        _perturb_rock_vertices(obj, amplitude=perturb, freq=1.6, seed=seed)
    _smooth_shade(obj)
    obj.data.materials.append(material)
    return obj


def create_carved_pillar(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    height: float,
    radius: float,
    material,
    seed: float = 1.0,
):
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=height, location=location)
    obj = bpy_mod.context.active_object
    obj.name = name
    # Add loop cuts via subdiv modifier then apply in bmesh or vertex taper
    for v in obj.data.vertices:
        z_norm = v.co.z / (height * 0.5 + 1e-5)
        flare = 1.0 + 0.18 * (z_norm ** 2)  # natural wider base & capital flare into rock ceiling
        v.co.x *= flare
        v.co.y *= flare
    _perturb_rock_vertices(obj, amplitude=0.045, freq=2.4, seed=seed)
    _smooth_shade(obj)
    obj.data.materials.append(material)
    return obj


def create_amphora(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    scale: float,
    material,
):
    """Lathed Mediterranean/Anatolian storage amphora."""
    profile = [
        (0.00, 0.00),
        (0.11, 0.02),
        (0.24, 0.22),
        (0.27, 0.44),
        (0.21, 0.64),
        (0.10, 0.78),
        (0.09, 0.92),
        (0.13, 0.98),
        (0.08, 0.98),
    ]
    segs = 20
    verts = []
    faces = []
    for r, z in profile:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            verts.append((r * scale * math.cos(ang), r * scale * math.sin(ang), z * scale))
    for i in range(len(profile) - 1):
        for s in range(segs):
            s_next = (s + 1) % segs
            v0 = i * segs + s
            v1 = i * segs + s_next
            v2 = (i + 1) * segs + s_next
            v3 = (i + 1) * segs + s
            faces.append((v0, v1, v2, v3))

    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)
    obj.location = location
    _smooth_shade(obj)
    obj.data.materials.append(material)
    return obj


def create_woven_basket(bpy_mod, name: str, location: Tuple[float, float, float], radius: float, height: float, material):
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=18, radius=radius, depth=height, location=(location[0], location[1], location[2] + height * 0.5))
    obj = bpy_mod.context.active_object
    obj.name = name
    for v in obj.data.vertices:
        if v.co.z > 0:
            v.co.x *= 1.14
            v.co.y *= 1.14
    _smooth_shade(obj)
    obj.data.materials.append(material)
    return obj


def create_oil_lamp_sconce(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    clay_mat,
    flame_mat,
    energy: float = 85.0,
):
    bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.085, location=location)
    bowl = bpy_mod.context.active_object
    bowl.name = name + "_bowl"
    bowl.scale = (1.15, 0.95, 0.50)
    bowl.data.materials.append(clay_mat)

    flame_pos = (location[0], location[1] - 0.02, location[2] + 0.065)
    bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.032, location=flame_pos)
    flame = bpy_mod.context.active_object
    flame.name = name + "_flame"
    flame.scale = (0.65, 0.65, 1.45)
    flame.visible_diffuse = False
    flame.visible_glossy = False
    flame.visible_shadow = False
    flame.data.materials.append(flame_mat)

    light_data = bpy_mod.data.lights.new(name=name + "_light", type="POINT")
    light_data.energy = energy
    light_data.color = (1.0, 0.66, 0.32)  # warm #D8A05C lamplight
    light_data.shadow_soft_size = 0.07
    light_obj = bpy_mod.data.objects.new(name=name + "_light", object_data=light_data)
    bpy_mod.context.collection.objects.link(light_obj)
    light_obj.location = (location[0], location[1] - 0.18, location[2] + 0.12)
    return bowl, flame, light_obj


def create_rolling_stone_door(
    bpy_mod,
    bmesh_mod,
    name: str,
    location: Tuple[float, float, float],
    radius: float = 0.85,
    thickness: float = 0.44,
    hole_radius: float = 0.09,
    rotation_euler: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    material=None,
):
    """Authentic Cappadocian circular millstone-type defensive door with central axle/spear hole."""
    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)

    segs = 40
    half_t = thickness * 0.5
    verts = []
    faces = []
    # Rings on front (+y) and back (-y): outer bevel, outer rim, inner hole
    rings = [
        (radius * 0.97, half_t),
        (radius, half_t * 0.72),
        (radius, -half_t * 0.72),
        (radius * 0.97, -half_t),
        (hole_radius, -half_t),
        (hole_radius, half_t),
    ]
    for r, y_off in rings:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            verts.append((r * math.cos(ang), y_off, r * math.sin(ang)))

    n_rings = len(rings)
    for ri in range(n_rings):
        ri_next = (ri + 1) % n_rings
        for s in range(segs):
            s_next = (s + 1) % segs
            v0 = ri * segs + s
            v1 = ri * segs + s_next
            v2 = ri_next * segs + s_next
            v3 = ri_next * segs + s
            faces.append((v0, v1, v2, v3))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj.location = location
    obj.rotation_euler = rotation_euler
    _perturb_rock_vertices(obj, amplitude=0.016, freq=4.5, seed=3.7)
    _smooth_shade(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def create_human_silhouette(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    yaw_rad: float,
    wool_mat,
    cloak_mat,
    skin_mat,
    height: float = 1.70,
    reach_arm: bool = False,
):
    """Natural-proportioned, understated historical inhabitant silhouette (no uncanny face detail)."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, yaw_rad)
    s = height / 1.70

    def part(pname: str, prim: str, loc, scl, rot, mat):
        if prim == "cone":
            bpy_mod.ops.mesh.primitive_cone_add(vertices=20, radius1=scl[0], radius2=scl[1], depth=scl[2], location=(0, 0, 0))
        elif prim == "cyl":
            bpy_mod.ops.mesh.primitive_cylinder_add(vertices=16, radius=scl[0], depth=scl[2], location=(0, 0, 0))
        else:
            bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(0, 0, 0))
        o = bpy_mod.context.active_object
        o.name = f"{name}_{pname}"
        if prim == "sphere":
            o.scale = scl
        o.parent = root
        o.location = loc
        o.rotation_euler = rot
        _smooth_shade(o)
        o.data.materials.append(mat)
        return o

    # Grounded boots/feet (zero floating!)
    part("foot_l", "sphere", (-0.10 * s, 0.04 * s, 0.05 * s), (0.065 * s, 0.13 * s, 0.05 * s), (0, 0, 0), cloak_mat)
    part("foot_r", "sphere", (0.10 * s, -0.02 * s, 0.05 * s), (0.065 * s, 0.13 * s, 0.05 * s), (0, 0, 0), cloak_mat)
    # Lower tunic / robe
    part("tunic", "cone", (0.0, 0.0, 0.56 * s), (0.26 * s, 0.17 * s, 0.98 * s), (0, 0, 0), wool_mat)
    # Upper torso + draped cloak shoulders
    part("torso", "sphere", (0.0, 0.0, 1.16 * s), (0.21 * s, 0.14 * s, 0.28 * s), (0, 0, 0), cloak_mat)
    # Simplified shadowed head & hood/wrap
    part("head", "sphere", (0.0, 0.01 * s, 1.54 * s), (0.105 * s, 0.115 * s, 0.13 * s), (0.06, 0, 0), skin_mat)
    part("hood", "sphere", (0.0, -0.015 * s, 1.56 * s), (0.118 * s, 0.125 * s, 0.135 * s), (-0.12, 0, 0), cloak_mat)

    # Connected shoulder caps + upper/forearm segments (zero floating joints)
    part("shoulder_l", "sphere", (-0.19 * s, 0.0, 1.27 * s), (0.068 * s, 0.068 * s, 0.068 * s), (0, 0, 0), cloak_mat)
    part("shoulder_r", "sphere", (0.19 * s, 0.0, 1.27 * s), (0.068 * s, 0.068 * s, 0.068 * s), (0, 0, 0), cloak_mat)
    part("arm_l", "cyl", (-0.21 * s, 0.02 * s, 1.05 * s), (0.052 * s, 0.052 * s, 0.48 * s), (0.08, 0.08, 0), wool_mat)
    if reach_arm:
        part("upper_arm_r", "cyl", (0.21 * s, 0.08 * s, 1.18 * s), (0.054 * s, 0.054 * s, 0.28 * s), (-0.55, -0.18, 0), wool_mat)
        part("elbow_r", "sphere", (0.24 * s, 0.16 * s, 1.08 * s), (0.052 * s, 0.052 * s, 0.052 * s), (0, 0, 0), wool_mat)
        part("forearm_r", "cyl", (0.27 * s, 0.26 * s, 1.13 * s), (0.046 * s, 0.046 * s, 0.26 * s), (-1.15, -0.22, 0), wool_mat)
    else:
        part("arm_r", "cyl", (0.21 * s, -0.02 * s, 1.05 * s), (0.052 * s, 0.052 * s, 0.48 * s), (-0.06, -0.08, 0), wool_mat)
    return root


def create_tiny_parcel(bpy_mod, name: str, location: Tuple[float, float, float], kraft_mat, twine_mat):
    """Subtle Section 16/18 visual gag: a tiny parcel left outside an enormous circular stone door."""
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1], location[2] + 0.075))
    box = bpy_mod.context.active_object
    box.name = name
    box.scale = (0.22, 0.17, 0.15)
    box.rotation_euler = (0.0, 0.0, 0.28)
    box.data.materials.append(kraft_mat)

    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1], location[2] + 0.076))
    twine = bpy_mod.context.active_object
    twine.name = name + "_twine"
    twine.scale = (0.226, 0.025, 0.156)
    twine.rotation_euler = (0.0, 0.0, 0.28)
    twine.data.materials.append(twine_mat)
    return box
