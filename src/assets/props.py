"""Authentic archaeological Blender 3D assets for Derinkuyu chambers, architectural cutaways, and defensive doors."""
from __future__ import annotations

import math
from typing import List, Tuple


def _smooth_shade(obj) -> None:
    for poly in obj.data.polygons:
        poly.use_smooth = True


def _displace_tuff_mesh(
    obj,
    macro_amp: float = 0.08,
    strata_amp: float = 0.035,
    scallop_amp: float = 0.018,
    seed: float = 0.0,
    pin_bottom_z: float | None = None,
) -> None:
    """Multi-scale 3D physical rock-carving displacement: geological strata + irregular facets + pickaxe scallops."""
    mesh = obj.data
    # Precompute vertex normals for normal-directed carving scallops
    mesh.update()
    for v in mesh.vertices:
        wx = v.co.x + obj.location.x
        wy = v.co.y + obj.location.y
        wz = v.co.z + obj.location.z

        fade = 1.0
        if pin_bottom_z is not None and wz < pin_bottom_z + 0.25:
            fade = max(0.0, (wz - pin_bottom_z) / 0.25)

        # 1. Macro irregular geological undulation
        m1 = math.sin(wx * 1.15 + seed) * math.cos(wy * 0.95 - seed * 0.7) * math.sin(wz * 1.35 + 0.8)
        m2 = 0.55 * math.sin(wx * 2.3 - wy * 1.8 + 1.7 + seed) * math.cos(wz * 2.1 + wx * 0.7)

        # 2. Horizontal pyroclastic bedding ledges
        strata = math.sin(wz * 5.2 + 0.5 * math.sin(wx * 1.4 + wy * 1.2 + seed))

        # 3. Concave pick/adze excavation scallops (1 - |sin| creates scooped hollows between ridges!)
        sc_x = abs(math.sin(wx * 7.5 + wy * 2.5 + seed * 2.1))
        sc_y = abs(math.sin(wy * 7.2 - wz * 3.1 + seed * 1.3))
        scallop = (0.5 - sc_x) * 0.6 + (0.5 - sc_y) * 0.4

        disp = fade * (macro_amp * (m1 + m2) + strata_amp * strata + scallop_amp * scallop)
        nx, ny, nz = v.normal.x, v.normal.y, v.normal.z
        if abs(nx) + abs(ny) + abs(nz) > 1e-4:
            v.co.x += nx * disp + 0.35 * macro_amp * m2 * fade
            v.co.y += ny * disp
            v.co.z += nz * disp * 0.85
        else:
            v.co.x += disp * 0.7
            v.co.y += disp * 0.7
            v.co.z += disp * 0.5
    mesh.update()


def create_rock_slab(
    bpy_mod,
    bmesh_mod,
    name: str,
    size: Tuple[float, float, float],
    location: Tuple[float, float, float],
    material,
    subdiv: int = 5,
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
    _smooth_shade(obj)
    if perturb > 0:
        _displace_tuff_mesh(
            obj,
            macro_amp=perturb,
            strata_amp=perturb * 0.42,
            scallop_amp=perturb * 0.28,
            seed=seed,
        )
    obj.data.materials.append(material)
    return obj


def create_carved_cavern_shell(
    bpy_mod,
    name: str,
    width: float,
    length: float,
    height: float,
    y_start: float,
    wall_mat,
    floor_mat,
    double_vault: bool = True,
    end_openings: List[Tuple[float, float, float]] | None = None,
    seed: float = 1.0,
):
    """Build a continuous, rounded, organic rock-cut subterranean cavern (zero sharp 90-degree room corners!).

    end_openings: list of (center_x, half_width, arch_height) arched openings in the back wall at y = y_start + length.
    """
    end_openings = end_openings or []

    # 1. Continuous Vaulted Walls + Ceiling Shell (extruded arched cross-section along Y)
    n_arc = 56   # cross-sectional arch stations from left floor cove -> left wall -> vaulted ceiling -> right wall -> right floor cove
    n_len = 44   # stations along Y from y_start to y_start + length

    verts = []
    hw = width * 0.5
    for iy in range(n_len):
        ty = iy / (n_len - 1)
        y = y_start + ty * length
        # Organic tunnel width/height breathing along chamber length
        w_breath = 1.0 + 0.055 * math.sin(ty * math.pi * 2.2 + seed) + 0.03 * math.cos(ty * 5.5)
        h_breath = 1.0 + 0.045 * math.cos(ty * math.pi * 1.8 - seed)
        for ia in range(n_arc):
            # Parameter s in [0, 1]: 0 = left floor inner edge, 0.5 = ceiling center, 1 = right floor inner edge
            s = ia / (n_arc - 1)
            ang = math.pi * (1.0 - s)  # pi (left) -> pi/2 (top) -> 0 (right)

            # Superellipse / horseshoe rock-cut cavern profile with rounded floor-to-wall coving!
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            x_base = hw * w_breath * math.copysign(abs(cos_a) ** 0.78, cos_a)

            # Floor cove below z=0.22m curves inward gently onto the floor
            z_arch = height * h_breath * (sin_a ** 0.72)
            if double_vault:
                # Like ref_chamber.jpg: subtle twin barrel-vault dip in the middle where central rock piers merge!
                mid_dip = 0.24 * math.exp(-((x_base / (hw * 0.28)) ** 2)) * (sin_a ** 2)
                z_arch -= mid_dip

            # Multi-scale irregular carved rock relief (zero periodic horizontal corduroy stripes!)
            m_und = (
                0.11 * math.sin(x_base * 1.15 + y * 0.85 + seed) * math.cos(z_arch * 1.25 - y * 0.72)
                + 0.055 * math.sin(x_base * 2.4 - y * 1.9 + z_arch * 1.7 + seed * 1.7)
            )
            broad_bed = 0.032 * math.sin(z_arch * 1.65 + 0.8 * math.sin(y * 0.6 + x_base * 0.5))
            scallop = 0.024 * (0.5 - abs(math.sin(x_base * 5.3 + y * 4.7 + 1.8 * math.cos(z_arch * 3.1) + seed)))
            inward = (m_und + broad_bed + scallop) * min(1.0, z_arch / 0.35)

            x = x_base - math.copysign(inward, x_base if abs(x_base) > 0.05 else 1.0) * abs(cos_a)
            z = max(-0.04, z_arch - inward * sin_a)
            verts.append((x, y, z))

    faces = []
    for iy in range(n_len - 1):
        for ia in range(n_arc - 1):
            v0 = iy * n_arc + ia
            v1 = v0 + 1
            v2 = v0 + n_arc + 1
            v3 = v0 + n_arc
            # Flip winding so normals point INWARD into the cavern!
            faces.append((v0, v3, v2, v1))

    mesh = bpy_mod.data.meshes.new(name + "_VaultMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    vault_obj = bpy_mod.data.objects.new(name + "_Vault", mesh)
    bpy_mod.context.collection.objects.link(vault_obj)
    _smooth_shade(vault_obj)
    vault_obj.data.materials.append(wall_mat)

    # 2. Organic Carved Back Wall Diaphragm with Rounded Horseshoe Arch Openings (zero rectangular lintels!)
    y_back = y_start + length - 0.12
    nx_b, nz_b = 64, 36
    b_verts = []
    for iz in range(nz_b):
        z = -0.05 + (height + 0.25) * (iz / (nz_b - 1))
        for ix in range(nx_b):
            x = -hw * 1.08 + (width * 1.08) * (ix / (nx_b - 1))
            lip_push = 0.0
            for ox, ohw, oah in end_openings:
                dx = (x - ox) / ohw
                dz = max(0.0, z) / oah
                d_arch = math.sqrt(dx * dx + max(0.0, dz - 0.38) ** 2 / (0.62 ** 2)) if z > oah * 0.38 else abs(dx)
                if 0.92 < d_arch < 1.45:
                    lip_push += 0.24 * math.exp(-((d_arch - 1.02) / 0.22) ** 2)
            und = (
                0.095 * math.sin(x * 1.25 + z * 1.35 + seed) * math.cos(x * 0.85 - z * 1.1)
                + 0.045 * math.sin(x * 2.7 - z * 2.1 + seed * 1.5)
                + 0.020 * (0.5 - abs(math.sin(x * 5.8 + z * 4.9 + 1.4 * math.sin(x * 2.2))))
            )
            b_verts.append((x, y_back + lip_push + und, z))

    b_faces = []
    for iz in range(nz_b - 1):
        for ix in range(nx_b - 1):
            cx = -hw * 1.08 + (width * 1.08) * ((ix + 0.5) / (nx_b - 1))
            cz = -0.05 + (height + 0.25) * ((iz + 0.5) / (nz_b - 1))
            inside_opening = False
            for ox, ohw, oah in end_openings:
                dx = (cx - ox) / ohw
                if cz <= oah * 0.42:
                    if abs(dx) < 0.96 and cz >= -0.06:
                        inside_opening = True
                        break
                else:
                    dz = (cz - oah * 0.42) / (oah * 0.58)
                    if (dx * dx + dz * dz) < 0.96:
                        inside_opening = True
                        break
            if not inside_opening:
                v0 = iz * nx_b + ix
                b_faces.append((v0, v0 + 1, v0 + nx_b + 1, v0 + nx_b))

    b_mesh = bpy_mod.data.meshes.new(name + "_BackWallMesh")
    b_mesh.from_pydata(b_verts, [], b_faces)
    b_mesh.update()
    back_obj = bpy_mod.data.objects.new(name + "_BackWall", b_mesh)
    bpy_mod.context.collection.objects.link(back_obj)
    _smooth_shade(back_obj)
    back_obj.data.materials.append(wall_mat)

    # 3. Undulating Worn Tuff Floor with Sunken Walking Paths & Pithos Sockets
    nx_f, ny_f = 48, 48
    f_verts = []
    for iy in range(ny_f):
        y = y_start - 0.5 + (length + 1.2) * (iy / (ny_f - 1))
        for ix in range(nx_f):
            x = -hw * 1.05 + (width * 1.05) * (ix / (nx_f - 1))
            edge_rise = 0.14 * max(0.0, (abs(x) / hw - 0.72) / 0.28) ** 1.8
            path_dip = -0.035 * math.exp(-((x - 0.35 * math.sin(y * 0.4)) / 1.35) ** 2)
            und = 0.020 * math.sin(x * 1.7 + seed) * math.cos(y * 1.5) + 0.008 * math.sin(x * 5.2 + y * 4.6)
            f_verts.append((x, y, path_dip + edge_rise + und))

    f_faces = []
    for iy in range(ny_f - 1):
        for ix in range(nx_f - 1):
            v0 = iy * nx_f + ix
            f_faces.append((v0, v0 + 1, v0 + nx_f + 1, v0 + nx_f))

    f_mesh = bpy_mod.data.meshes.new(name + "_FloorMesh")
    f_mesh.from_pydata(f_verts, [], f_faces)
    f_mesh.update()
    floor_obj = bpy_mod.data.objects.new(name + "_Floor", f_mesh)
    bpy_mod.context.collection.objects.link(floor_obj)
    _smooth_shade(floor_obj)
    floor_obj.data.materials.append(floor_mat)
    return vault_obj, back_obj, floor_obj


def create_in_situ_rock_pier(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    height: float,
    base_rx: float,
    base_ry: float,
    material,
    seed: float = 1.0,
):
    """Organic trapezoidal/four-sided Derinkuyu rock pier flaring smoothly into floor plinth & vaulted ceiling."""
    n_u, n_z = 36, 32
    verts = []
    for iz in range(n_z):
        t = iz / (n_z - 1)
        z = -0.06 + (height + 0.16) * t
        plinth = 0.28 * ((1.0 - min(1.0, t / 0.20)) ** 2.0)
        capital = 0.62 * (max(0.0, (t - 0.62) / 0.38) ** 1.85)
        waist = 1.0 - 0.08 * math.sin(math.pi * min(1.0, t / 0.75))
        scale_z = waist + plinth + capital

        for iu in range(n_u):
            th = 2.0 * math.pi * iu / n_u
            ct, st = math.cos(th), math.sin(th)
            x0 = base_rx * scale_z * math.copysign(abs(ct) ** 0.76, ct)
            y0 = base_ry * scale_z * math.copysign(abs(st) ** 0.76, st)

            # Craggy multi-harmonic rock facets (zero regular horizontal rings!)
            asym = (
                0.065 * math.sin(3.0 * th + seed + z * 1.1)
                + 0.038 * math.cos(5.0 * th - z * 1.85 + seed * 0.7)
                + 0.022 * math.sin(2.0 * th + z * 2.6) * math.cos(4.0 * th)
            )
            scallop = 0.015 * (0.5 - abs(math.sin(th * 7.0 + z * 5.2 + 1.5 * math.cos(th * 3.0) + seed)))
            dr = 1.0 + (asym + scallop) / max(base_rx, 0.3)
            verts.append((x0 * dr, y0 * dr, z))

    faces = []
    for iz in range(n_z - 1):
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            v0 = iz * n_u + iu
            v1 = iz * n_u + iun
            v2 = (iz + 1) * n_u + iun
            v3 = (iz + 1) * n_u + iu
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


def create_arched_tunnel_passage(
    bpy_mod,
    name: str,
    start_loc: Tuple[float, float, float],
    length: float,
    width: float,
    height: float,
    slope_z: float,
    curve_x: float,
    wall_mat,
    floor_mat,
    num_steps: int = 7,
    seed: float = 2.0,
):
    """Build a receding horseshoe-arched carved rock passage with worn stone steps (like ref_04.jpg & ref_door2.jpg)."""
    ox, oy, oz = start_loc
    n_arc, n_len = 36, 28
    verts = []
    hw = width * 0.5
    for iy in range(n_len):
        t = iy / (n_len - 1)
        y = oy + t * length
        cx = ox + curve_x * (t ** 1.6)
        cz = oz + slope_z * t
        for ia in range(n_arc):
            s = ia / (n_arc - 1)
            ang = math.pi * (1.0 - s)
            ca, sa = math.cos(ang), math.sin(ang)
            lx = hw * math.copysign(abs(ca) ** 0.82, ca)
            lz = height * (sa ** 0.76)
            und = 0.045 * math.sin(lx * 3.1 + y * 1.9 + seed) + 0.018 * (0.5 - abs(math.sin(y * 6.8 + lz * 5.4)))
            verts.append((cx + lx - ca * und, y, cz + lz - sa * und))

    faces = []
    for iy in range(n_len - 1):
        for ia in range(n_arc - 1):
            v0 = iy * n_arc + ia
            faces.append((v0, v0 + n_arc, v0 + n_arc + 1, v0 + 1))

    mesh = bpy_mod.data.meshes.new(name + "_TunnelMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    t_obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(t_obj)
    _smooth_shade(t_obj)
    t_obj.data.materials.append(wall_mat)

    # Carved rock steps with worn concave central treads
    if num_steps > 0:
        for si in range(num_steps):
            ts = (si + 0.5) / num_steps
            sy = oy + 0.25 + ts * (length - 0.5)
            sx = ox + curve_x * (ts ** 1.6)
            sz = oz + slope_z * ts
            step_d = (length - 0.4) / num_steps * 1.15
            bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, sz - 0.08))
            st_obj = bpy_mod.context.active_object
            st_obj.name = f"{name}_Step_{si}"
            st_obj.scale = (width * 1.05, step_d, 0.22)
            # Subdivide & hollow worn central foot-tread
            sub = st_obj.modifiers.new("Bevel", type="BEVEL")
            sub.width = 0.035
            sub.segments = 2
            _smooth_shade(st_obj)
            st_obj.data.materials.append(floor_mat)
    return t_obj


def create_carved_lamp_niche(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    facing_yaw_rad: float,
    rock_mat,
    soot_mat,
    clay_mat,
    flame_mat,
    energy: float = 85.0,
):
    """Authentic soot-darkened rock-cut wall niche cradling a pinched-spout Anatolian terracotta oil lamp."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, facing_yaw_rad)

    # 1. Small rough-hewn dark soot-stained stone corbel ledge & dark smoke smear above flame
    bpy_mod.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.095, location=(0, 0, 0))
    sill = bpy_mod.context.active_object
    sill.name = name + "_RockCorbel"
    sill.parent = root
    sill.location = (0.0, 0.025, -0.032)
    sill.scale = (0.95, 0.72, 0.36)
    _displace_tuff_mesh(sill, macro_amp=0.015, strata_amp=0.005, scallop_amp=0.006, seed=2.3)
    _smooth_shade(sill)
    sill.data.materials.append(soot_mat)

    bpy_mod.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.115, location=(0, 0, 0))
    niche_back = bpy_mod.context.active_object
    niche_back.name = name + "_SootHollow"
    niche_back.parent = root
    niche_back.location = (0.0, -0.014, 0.092)
    niche_back.scale = (0.82, 0.20, 1.35)
    _smooth_shade(niche_back)
    niche_back.data.materials.append(soot_mat)

    # Upward charcoal smoke smudge discoloring the tuff above the burning oil wick
    bpy_mod.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.090, location=(0, 0, 0))
    plume = bpy_mod.context.active_object
    plume.name = name + "_SootPlume"
    plume.parent = root
    plume.location = (0.0, -0.022, 0.28)
    plume.scale = (0.68, 0.14, 2.25)
    _displace_tuff_mesh(plume, macro_amp=0.012, strata_amp=0.004, scallop_amp=0.004, seed=4.1)
    _smooth_shade(plume)
    plume.data.materials.append(soot_mat)

    # 2. Small wheel-thrown dark oil-soaked clay lamp (lucerna) resting ON the stone corbel
    bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.052, location=(0, 0, 0))
    bowl = bpy_mod.context.active_object
    bowl.name = name + "_LampBowl"
    bowl.parent = root
    bowl.location = (0.0, 0.032, 0.006)
    bowl.scale = (0.88, 1.18, 0.40)
    bowl.visible_shadow = False
    _smooth_shade(bowl)
    bowl.data.materials.append(clay_mat)

    # Tiny glowing amber wick flame at front spout of oil lamp
    bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.022, location=(0, 0, 0))
    flame = bpy_mod.context.active_object
    flame.name = name + "_WickFlame"
    flame.parent = root
    flame.location = (0.0, 0.088, 0.036)
    flame.scale = (0.58, 0.58, 1.80)
    flame.visible_diffuse = False
    flame.visible_glossy = False
    flame.visible_shadow = False
    flame.data.materials.append(flame_mat)

    # Offset soft oil-lamp point light forward so it rakes across chamber stone with crisp shadow contrast!
    light_data = bpy_mod.data.lights.new(name=name + "_Light", type="POINT")
    light_data.energy = energy
    light_data.color = (1.0, 0.63, 0.28)
    light_data.shadow_soft_size = 0.16
    light_obj = bpy_mod.data.objects.new(name=name + "_Light", object_data=light_data)
    bpy_mod.context.collection.objects.link(light_obj)
    light_obj.parent = root
    light_obj.location = (0.0, 0.34, 0.09)
    return root


def create_pithos_jar(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    scale: float,
    clay_mat,
    lid_mat=None,
    tilt_rad: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    with_handles: bool = True,
):
    """Authentic Anatolian ribbed storage pithos / amphora with rolled rim, raised rope ribs, and curved handles."""
    # Rich lathed profile with raised horizontal reinforcement ribs & inner hollow mouth
    profile = [
        (0.00, 0.00),
        (0.11, 0.01),
        (0.20, 0.10),
        (0.28, 0.26),
        (0.305, 0.30),  # raised clay rib 1
        (0.295, 0.33),
        (0.32, 0.48),
        (0.335, 0.52),  # raised clay rib 2
        (0.315, 0.55),
        (0.26, 0.70),
        (0.16, 0.82),
        (0.125, 0.90),
        (0.115, 0.96),
        (0.155, 1.00),  # rolled overhanging lip
        (0.158, 1.03),
        (0.115, 1.035),
        (0.095, 0.96),  # dark interior throat
        (0.00, 0.88),
    ]
    segs = 28
    verts = []
    faces = []
    for r, z in profile:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            verts.append((r * scale * math.cos(ang), r * scale * math.sin(ang), z * scale))
    for i in range(len(profile) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            v0 = i * segs + s
            faces.append((v0, v0 + 1 if sn != 0 else i * segs, (i + 1) * segs + sn, (i + 1) * segs + s))

    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = tilt_rad
    _smooth_shade(obj)
    obj.data.materials.append(clay_mat)

    if with_handles:
        # Two curved loop handles connecting shoulder (z=0.72) to neck (z=0.95)
        for side in (-1.0, 1.0):
            curve_data = bpy_mod.data.curves.new(f"{name}_HandleCurve_{int(side)}", type="CURVE")
            curve_data.dimensions = "3D"
            curve_data.bevel_depth = 0.020 * scale
            curve_data.bevel_resolution = 4
            spline = curve_data.splines.new("BEZIER")
            pts = [
                (side * 0.12 * scale, 0.0, 0.95 * scale),
                (side * 0.25 * scale, 0.0, 0.91 * scale),
                (side * 0.27 * scale, 0.0, 0.76 * scale),
                (side * 0.21 * scale, 0.0, 0.69 * scale),
            ]
            spline.bezier_points.add(len(pts) - 1)
            for pi, pco in enumerate(pts):
                bp = spline.bezier_points[pi]
                bp.co = pco
                bp.handle_left_type = "AUTO"
                bp.handle_right_type = "AUTO"
            h_obj = bpy_mod.data.objects.new(f"{name}_Handle_{int(side)}", curve_data)
            bpy_mod.context.collection.objects.link(h_obj)
            h_obj.parent = obj
            h_obj.data.materials.append(clay_mat)

    if lid_mat is not None:
        bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.135 * scale, depth=0.045 * scale, location=(0, 0, 0))
        lid = bpy_mod.context.active_object
        lid.name = f"{name}_Lid"
        lid.parent = obj
        lid.location = (0.0, 0.0, 1.035 * scale)
        _smooth_shade(lid)
        lid.data.materials.append(lid_mat)

    return obj


def create_wine_pressing_vat(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    rock_mat,
    liquid_mat,
):
    """Authentic Derinkuyu rock-cut grape-pressing trough (sirahane), crushed-must pool & lower fermentation catch basin."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location

    nx, ny = 28, 24
    verts = []
    for iy in range(ny):
        y = -0.75 + 1.50 * (iy / (ny - 1))
        for ix in range(nx):
            x = -0.95 + 1.90 * (ix / (nx - 1))
            in_x = max(0.0, 1.0 - (abs(x) / 0.68) ** 4)
            in_y = max(0.0, 1.0 - (abs(y) / 0.48) ** 4)
            cavity = in_x * in_y
            # Carved front-left drainage lip (-x, -y) feeding the lower collection basin
            spout_notch = 0.22 * math.exp(-(((x + 0.72) / 0.16) ** 2 + ((y + 0.35) / 0.22) ** 2))
            edge_falloff = min(1.0, (0.98 - max(abs(x) / 0.95, abs(y) / 0.75)) * 5.0)
            z = 0.58 * max(0.0, edge_falloff) - 0.38 * cavity - spout_notch
            und = 0.018 * math.sin(x * 4.5 + y * 3.8) + 0.008 * math.cos(x * 9.0 - y * 8.0)
            verts.append((x, y, max(-0.02, z + und)))
    faces = []
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            v0 = iy * nx + ix
            faces.append((v0, v0 + 1, v0 + nx + 1, v0 + nx))
    mesh = bpy_mod.data.meshes.new(name + "_VatMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    vat_obj = bpy_mod.data.objects.new(name + "_Trough", mesh)
    bpy_mod.context.collection.objects.link(vat_obj)
    vat_obj.parent = root
    _smooth_shade(vat_obj)
    vat_obj.data.materials.append(rock_mat)

    # Dark crushed grape-must pool inside sunken treading basin
    bpy_mod.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    must = bpy_mod.context.active_object
    must.name = name + "_GrapeMust"
    must.parent = root
    must.location = (0.0, 0.0, 0.235)
    must.scale = (1.26, 0.88, 1.0)
    must.data.materials.append(liquid_mat)

    # Lower carved stone fermentation collection basin receiving juice below the spout
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.34, depth=0.28, location=(0, 0, 0))
    catch = bpy_mod.context.active_object
    catch.name = name + "_CatchBasin"
    catch.parent = root
    catch.location = (-0.98, -0.42, 0.12)
    _displace_tuff_mesh(catch, macro_amp=0.016, strata_amp=0.006, scallop_amp=0.005, seed=3.4)
    _smooth_shade(catch)
    catch.data.materials.append(rock_mat)

    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.25, depth=0.02, location=(0, 0, 0))
    catch_liq = bpy_mod.context.active_object
    catch_liq.name = name + "_CatchMust"
    catch_liq.parent = root
    catch_liq.location = (-0.98, -0.42, 0.255)
    catch_liq.data.materials.append(liquid_mat)
    return root


def create_contact_shadow_disc(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    rx: float,
    ry: float,
    soot_mat,
):
    """Lightweight dark soot/dust ground-contact collar grounding vessels, piers, and stone doors."""
    bpy_mod.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=0.012, location=location)
    disc = bpy_mod.context.active_object
    disc.name = name
    disc.scale = (rx, ry, 1.0)
    disc.visible_shadow = False
    _smooth_shade(disc)
    disc.data.materials.append(soot_mat)
    return disc


def create_woven_basket(bpy_mod, name: str, location: Tuple[float, float, float], radius: float, height: float, material):
    profile = [
        (0.0, 0.0),
        (radius * 0.78, 0.01),
        (radius * 0.96, height * 0.35),
        (radius * 1.06, height * 0.78),
        (radius * 1.12, height * 0.96),
        (radius * 1.02, height * 1.00),
        (radius * 0.94, height * 0.88),
        (0.0, height * 0.82),
    ]
    segs = 24
    verts = []
    faces = []
    for r, z in profile:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            wobble = 1.0 + 0.025 * math.sin(3.0 * ang + z * 8.0)
            verts.append((r * wobble * math.cos(ang), r * wobble * math.sin(ang), z))
    for i in range(len(profile) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            v0 = i * segs + s
            faces.append((v0, i * segs + sn, (i + 1) * segs + sn, (i + 1) * segs + s))
    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)
    obj.location = location
    _smooth_shade(obj)
    obj.data.materials.append(material)
    return obj


def create_rolling_stone_door(
    bpy_mod,
    bmesh_mod,
    name: str,
    location: Tuple[float, float, float],
    radius: float = 0.84,
    thickness: float = 0.42,
    hole_radius: float = 0.085,
    rotation_euler: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    material=None,
):
    """Authentic Derinkuyu circular millstone door (~200–500 kg illustrative mass est.) with chipped rim & adze dressing."""
    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)

    segs = 64
    half_t = thickness * 0.5
    verts = []
    faces = []
    rings = [
        (hole_radius, half_t * 0.76),
        (hole_radius * 1.42, half_t * 0.96),
        (radius * 0.44, half_t * 1.03),
        (radius * 0.74, half_t * 0.99),
        (radius * 0.91, half_t * 0.88),
        (radius * 0.985, half_t * 0.62),
        (radius * 1.012, 0.0),
        (radius * 0.985, -half_t * 0.62),
        (radius * 0.91, -half_t * 0.88),
        (radius * 0.74, -half_t * 0.99),
        (radius * 0.44, -half_t * 1.03),
        (hole_radius * 1.42, -half_t * 0.96),
        (hole_radius, -half_t * 0.76),
        (hole_radius * 0.90, 0.0),
    ]
    for r, y_off in rings:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            # Chipped hand-quarried stone rim + radial adze dressing facets so raking light catches real geometry!
            chip = -0.018 * max(0.0, math.sin(11.0 * ang + 1.4) - 0.55) if r > radius * 0.88 else 0.0
            rim_irreg = 1.0 + 0.024 * math.sin(3.0 * ang + 0.7) + 0.015 * math.cos(7.0 * ang - 1.2) + 0.008 * math.sin(19.0 * ang) + chip
            r_eff = r * (rim_irreg if r > hole_radius * 1.5 else 1.0 + 0.05 * math.sin(5.0 * ang))
            face_chisel = (
                0.015 * math.sin(r * 21.0 + ang * 5.0)
                + 0.008 * math.cos(ang * 13.0 - r * 14.0)
            ) if abs(y_off) > half_t * 0.55 else 0.006 * math.sin(ang * 15.0 + y_off * 18.0)
            verts.append((r_eff * math.cos(ang), y_off + face_chisel, r_eff * math.sin(ang)))

    n_rings = len(rings)
    for ri in range(n_rings):
        ri_next = (ri + 1) % n_rings
        for s in range(segs):
            sn = (s + 1) % segs
            v0 = ri * segs + s
            v1 = ri * segs + sn
            v2 = ri_next * segs + sn
            v3 = ri_next * segs + s
            faces.append((v0, v1, v2, v3))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj.location = location
    obj.rotation_euler = rotation_euler
    _smooth_shade(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def create_cappadocian_village_house(
    bpy_mod,
    bmesh_mod,
    name: str,
    location: Tuple[float, float, float],
    size: Tuple[float, float, float],
    masonry_mat,
    wood_mat,
    dark_mat,
    yaw_rad: float = 0.0,
):
    """Detailed Anatolian cut-stone courtyard house with roof parapet, recessed arched doorway, windows & timber beams."""
    root = bpy_mod.data.objects.new(name, None)
    bpy_mod.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, yaw_rad)
    w, d, h = size

    # Main masonry block
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    main = bpy_mod.context.active_object
    main.name = f"{name}_Main"
    main.parent = root
    main.location = (0.0, 0.0, h * 0.5)
    main.scale = (w, d, h)
    bev = main.modifiers.new("Bevel", type="BEVEL")
    bev.width = 0.04
    bev.segments = 2
    main.data.materials.append(masonry_mat)

    # Raised flat-roof stone parapet coping
    for px, py, sx, sy in [
        (0.0, -d * 0.47, w * 1.03, 0.12),
        (0.0, d * 0.47, w * 1.03, 0.12),
        (-w * 0.47, 0.0, 0.12, d * 1.03),
        (w * 0.47, 0.0, 0.12, d * 1.03),
    ]:
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        par = bpy_mod.context.active_object
        par.parent = root
        par.location = (px, py, h + 0.09)
        par.scale = (sx, sy, 0.18)
        par.data.materials.append(masonry_mat)

    # Recessed dark arched doorway + 2 upper windows on front (-Y) facade
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    door = bpy_mod.context.active_object
    door.parent = root
    door.location = (-w * 0.16, -d * 0.505, 0.42)
    door.scale = (0.42, 0.08, 0.82)
    door.data.materials.append(dark_mat)

    for wx in (w * 0.22, -w * 0.22):
        bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        win = bpy_mod.context.active_object
        win.parent = root
        win.location = (wx, -d * 0.505, h * 0.68)
        win.scale = (0.28, 0.08, 0.36)
        win.data.materials.append(dark_mat)

    # Projecting timber roof-beam ends (classic Anatolian vernacular detail)
    for bi in range(4):
        bx = -w * 0.36 + (w * 0.72) * (bi / 3.0)
        bpy_mod.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.045, depth=0.22, location=(0, 0, 0))
        bm_obj = bpy_mod.context.active_object
        bm_obj.parent = root
        bm_obj.location = (bx, -d * 0.54, h * 0.90)
        bm_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        bm_obj.data.materials.append(wood_mat)
    return root


def create_fairy_chimney_hoodoo(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    radius: float,
    height: float,
    tuff_mat,
    cap_mat,
    seed: float = 1.0,
):
    """Eroded Cappadocian volcanic tuff cone (hoodoo) with fluted gullies and darker basaltic capstone."""
    n_u, n_z = 28, 24
    verts = []
    for iz in range(n_z):
        t = iz / (n_z - 1)
        z = height * t
        # Concave eroded taper with pinched neck just below capstone!
        r_prof = radius * ((1.0 - 0.74 * (t ** 0.82)) + 0.06 * math.exp(-((t - 0.92) / 0.08) ** 2))
        for iu in range(n_u):
            th = 2.0 * math.pi * iu / n_u
            flute = 1.0 + 0.11 * math.sin(6.0 * th + seed) * (1.0 - 0.4 * t) + 0.06 * math.cos(11.0 * th - t * 3.0)
            verts.append((r_prof * flute * math.cos(th), r_prof * flute * math.sin(th), z))
    faces = []
    for iz in range(n_z - 1):
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            v0 = iz * n_u + iu
            faces.append((v0, iz * n_u + iun, (iz + 1) * n_u + iun, (iz + 1) * n_u + iu))
    mesh = bpy_mod.data.meshes.new(name + "_StemMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    stem = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(stem)
    stem.location = location
    _smooth_shade(stem)
    stem.data.materials.append(tuff_mat)

    # Darker harder ignimbrite/basalt mushroom capstone perched atop eroded neck
    bpy_mod.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=radius * 0.42, location=(0, 0, 0))
    cap = bpy_mod.context.active_object
    cap.name = f"{name}_Caprock"
    cap.parent = stem
    cap.location = (0.03 * radius, -0.02 * radius, height * 0.98)
    cap.scale = (1.18, 1.08, 0.68)
    cap.rotation_euler = (0.08, -0.11, seed)
    _displace_tuff_mesh(cap, macro_amp=0.05 * radius, strata_amp=0.02 * radius, scallop_amp=0.01 * radius, seed=seed)
    _smooth_shade(cap)
    cap.data.materials.append(cap_mat)
    return stem


def create_tiny_parcel(bpy_mod, name: str, location: Tuple[float, float, float], kraft_mat, twine_mat):
    """Subtle Visual Bible gag: a small pillowed linen-cloth bundle tied with hemp cord beside the stone door."""
    bpy_mod.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1], location[2] + 0.052))
    bundle = bpy_mod.context.active_object
    bundle.name = name
    bundle.scale = (0.17, 0.13, 0.105)
    bundle.rotation_euler = (0.03, -0.04, 0.54)
    sub = bundle.modifiers.new("Subsurf", type="SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    _smooth_shade(bundle)
    bundle.data.materials.append(kraft_mat)

    for rot_xy, maj_r, scale_xyz in (
        ((0.0, math.pi * 0.5, 0.54), 0.044, (1.0, 1.12, 0.88)),
        ((math.pi * 0.5, 0.0, 0.54), 0.052, (1.14, 1.0, 0.76)),
    ):
        bpy_mod.ops.mesh.primitive_torus_add(
            major_radius=maj_r,
            minor_radius=0.0045,
            major_segments=24,
            minor_segments=8,
            location=(location[0], location[1], location[2] + 0.052),
            rotation=rot_xy,
        )
        cord = bpy_mod.context.active_object
        cord.name = name + "_hemp_cord"
        cord.scale = scale_xyz
        _smooth_shade(cord)
        cord.data.materials.append(twine_mat)
    return bundle

