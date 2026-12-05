"""Rigged CC0 anatomical human inhabitant with IK-posed limbs and continuous Byzantine hooded cloak & pleated tunic."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from src.config_loader import PROJECT_ROOT

MH_DIR = PROJECT_ROOT / "assets" / "characters" / "makehuman_cc0"
CACHE_NPZ = PROJECT_ROOT / "cache" / "geometry" / "cc0_inhabitant_rig_v3.npz"

CORE_BONES = [
    "root",
    "pelvis.L", "pelvis.R",
    "spine05", "spine04", "spine03", "spine02", "spine01",
    "breast.L", "breast.R",
    "neck01", "neck02", "neck03", "head",
    "clavicle.L", "shoulder01.L", "upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L",
    "clavicle.R", "shoulder01.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R",
    "upperleg01.L", "upperleg02.L", "lowerleg01.L", "lowerleg02.L", "foot.L",
    "upperleg01.R", "upperleg02.R", "lowerleg01.R", "lowerleg02.R", "foot.R",
]


def _load_or_compile_cc0_rig() -> dict:
    """Compile and cache CC0 MakeHuman male mesh + garments + 37-bone consolidated weights."""
    if CACHE_NPZ.exists():
        data = np.load(CACHE_NPZ, allow_pickle=True)
        return {k: data[k] for k in data.files}

    raw_verts: List[List[float]] = []
    groups_faces: Dict[str, List[List[int]]] = {}
    cur_g = "default"
    for line in (MH_DIR / "base.obj").read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            raw_verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            parts = line.split()
            cur_g = parts[1] if len(parts) > 1 else "default"
        elif line.startswith("f "):
            idxs = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
            if len(idxs) in (3, 4):
                groups_faces.setdefault(cur_g, []).append(idxs)

    V = np.array(raw_verts, dtype=np.float64)

    target_path = MH_DIR / "caucasian-male-young.target"
    if target_path.exists():
        for line in target_path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) == 4:
                vi = int(parts[0])
                if 0 <= vi < len(V):
                    V[vi, 0] += 0.92 * float(parts[1])
                    V[vi, 1] += 0.92 * float(parts[2])
                    V[vi, 2] += 0.92 * float(parts[3])

    skel = json.loads((MH_DIR / "default.mhskel").read_text(encoding="utf-8"))
    weights_raw = json.loads((MH_DIR / "default_weights.mhw").read_text(encoding="utf-8"))["weights"]

    # Relax finger curl naturally
    for side in ("L", "R"):
        wrist_j = skel["joints"].get(f"wrist.{side}____head", [])
        if wrist_j:
            wc = V[wrist_j].mean(axis=0)
            for fi in range(1, 6):
                for seg in range(1, 4):
                    bname = f"finger{fi}-{seg}.{side}"
                    for vi, w in weights_raw.get(bname, []):
                        if vi < 13380 and w > 0.05:
                            rel = V[vi] - wc
                            V[vi, 1] -= 0.09 * w * max(0.0, abs(rel[0]))
                            V[vi, 2] -= 0.04 * w * seg

    # Soften tiny eyelid/lip crevices for understated historical silhouette
    body_faces = groups_faces["body"]
    adj: Dict[int, List[int]] = {}
    for f in body_faces:
        n = len(f)
        for i in range(n):
            u, v = f[i], f[(i + 1) % n]
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
    V_smooth = V.copy()
    for _ in range(3):
        V_next = V_smooth.copy()
        for vi in range(13380):
            if V[vi, 1] > 6.65 and V[vi, 2] > 0.15 and abs(V[vi, 0]) < 0.85:
                nbrs = adj.get(vi)
                if nbrs:
                    V_next[vi] = 0.45 * V_smooth[vi] + 0.55 * V_smooth[nbrs].mean(axis=0)
        V_smooth = V_next
    V[:13380] = V_smooth[:13380]

    min_y = float(V[:13380, 1].min())
    max_y = float(V[:13380, 1].max())
    scale = 1.70 / (max_y - min_y)

    B = np.zeros_like(V)
    B[:, 0] = -V[:, 0] * scale
    B[:, 1] = V[:, 2] * scale
    B[:, 2] = (V[:, 1] - min_y) * scale

    core_set = set(CORE_BONES)
    parent_map = {b: info["parent"] for b, info in skel["bones"].items()}

    def map_to_core(bname: str) -> str:
        cur = bname
        while cur and cur not in core_set:
            cur = parent_map.get(cur)
        return cur or "root"

    bone_idx = {b: i for i, b in enumerate(CORE_BONES)}
    W_body = np.zeros((13380, len(CORE_BONES)), dtype=np.float32)
    for bname, vw_list in weights_raw.items():
        cb = map_to_core(bname)
        bi = bone_idx[cb]
        for vi, w in vw_list:
            if 0 <= vi < 13380:
                W_body[vi, bi] += float(w)
    row_sums = W_body.sum(axis=1, keepdims=True)
    zero_rows = row_sums[:, 0] < 1e-5
    W_body[zero_rows, 0] = 1.0
    row_sums[zero_rows, 0] = 1.0
    W_body /= row_sums

    bone_heads = np.zeros((len(CORE_BONES), 3), dtype=np.float64)
    bone_tails = np.zeros((len(CORE_BONES), 3), dtype=np.float64)
    bone_parents: List[str] = []
    for i, b in enumerate(CORE_BONES):
        binfo = skel["bones"][b]
        hj = skel["joints"][binfo["head"]]
        tj = skel["joints"][binfo["tail"]]
        bone_heads[i] = B[hj].mean(axis=0)
        bone_tails[i] = B[tj].mean(axis=0)
        if np.linalg.norm(bone_tails[i] - bone_heads[i]) < 1e-4:
            bone_tails[i] = bone_heads[i] + np.array([0.0, 0.0, 0.04])
        p = binfo["parent"]
        while p and p not in core_set:
            p = parent_map.get(p)
        bone_parents.append(p or "")

    def extract_submesh(group_name: str):
        faces = groups_faces[group_name]
        used = sorted({vi for f in faces for vi in f})
        remap = {old: new for new, old in enumerate(used)}
        sub_v = B[used].astype(np.float32)
        sub_f = np.array([[remap[vi] for vi in f] for f in faces], dtype=np.int32)
        body_v = B[:13380]
        nn_idx = np.zeros(len(used), dtype=np.int32)
        for start in range(0, len(used), 256):
            end = min(len(used), start + 256)
            diff = sub_v[start:end, None, :] - body_v[None, :, :]
            dist2 = (diff * diff).sum(axis=2)
            nn_idx[start:end] = dist2.argmin(axis=1)
        sub_w = W_body[nn_idx]
        return sub_v, sub_f, sub_w

    body_v = B[:13380].astype(np.float32)
    body_f = np.array(body_faces, dtype=np.int32)
    tights_v, tights_f, tights_w = extract_submesh("helper-tights")
    skirt_v, skirt_f, skirt_w = extract_submesh("helper-skirt")

    CACHE_NPZ.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "bone_names": np.array(CORE_BONES),
        "bone_parents": np.array(bone_parents),
        "bone_heads": bone_heads.astype(np.float32),
        "bone_tails": bone_tails.astype(np.float32),
        "body_v": body_v,
        "body_f": body_f,
        "body_w": W_body,
        "tights_v": tights_v,
        "tights_f": tights_f,
        "tights_w": tights_w,
        "skirt_v": skirt_v,
        "skirt_f": skirt_f,
        "skirt_w": skirt_w,
    }
    np.savez_compressed(CACHE_NPZ, **payload)
    return payload


def _compute_vertex_normals(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    normals = np.zeros_like(verts, dtype=np.float64)
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    for k in range(faces.shape[1]):
        np.add.at(normals, faces[:, k], fn)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    normals /= np.maximum(lens, 1e-8)
    return normals.astype(np.float32)


def _cloth_fold(theta: float, freq: float, phase: float = 0.0) -> float:
    """Realistic pinched cloth pleat profile (sharp convex fold crests + smooth concave drape valleys)."""
    s = abs(math.sin(0.5 * freq * theta + phase))
    return 1.0 - 2.0 * (s ** 0.68)


def _build_hooded_cowl_and_mantle(
    body_v: np.ndarray,
    body_w: np.ndarray,
    bone_names: List[str],
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build (1) a continuous woven cloth hood/cowl over head+neck and (2) a tailored shoulder/back cloak."""
    # --- A. Continuous Woven Cowl Hood (tucked cleanly under mantle collar at z=1.39m up to closed crown z=1.74m) ---
    nu_h, nv_h = 36, 20
    h_verts = []
    for iv in range(nv_h):
        v = iv / (nv_h - 1)  # 0 = neck base (z=1.38m), 1 = closed crown (z=1.74m)
        # Face window open from v=0.18..0.82, closed smoothly under chin (v<0.15) and across forehead/crown (v>0.84)!
        if v > 0.84:
            gap = 0.0
        elif v < 0.14:
            gap = 0.15 * (v / 0.14)
        else:
            win = math.sin(math.pi * (v - 0.14) / 0.70)
            gap = 0.50 * (win ** 0.75)
        thetas = np.linspace(gap, 2.0 * math.pi - gap, nu_h)
        for th in thetas:
            back = 0.5 * (1.0 - math.cos(th))
            if v < 0.25:
                t_col = (0.25 - v) / 0.25
                z = 1.45 - 0.065 * t_col - 0.015 * back * t_col
                # Tuck cleanly inside MantleCloak top collar (rx=0.148, ry=0.118) so zero overhang lip!
                rx = 0.106 + 0.036 * t_col
                ry = 0.112 + 0.012 * t_col
                cy = 0.004 - 0.010 * back
            else:
                t_hd = (v - 0.25) / 0.75
                dome = math.cos(0.5 * math.pi * (t_hd ** 1.05))
                z = 1.45 + 0.288 * math.sin(0.5 * math.pi * t_hd)
                rx = 0.004 + 0.116 * dome
                ry = 0.005 + 0.136 * dome
                cy = 0.012 + 0.026 * math.sin(math.pi * t_hd) * (1.0 - 1.45 * back)

            fold = 0.007 * (1.0 - 0.75 * v) * _cloth_fold(th, 7.0, 0.3)
            x = (rx + fold) * math.sin(th)
            y = cy + (ry + fold) * math.cos(th)
            h_verts.append([x, y, z])

    hood_v = np.array(h_verts, dtype=np.float32)
    h_faces = []
    for iv in range(nv_h - 1):
        for iu in range(nu_h - 1):
            v0 = iv * nu_h + iu
            h_faces.append([v0, v0 + 1, v0 + nu_h + 1, v0 + nu_h])
    hood_f = np.array(h_faces, dtype=np.int32)

    hood_w = np.zeros((len(hood_v), len(bone_names)), dtype=np.float32)
    i_head = bone_names.index("head")
    i_neck = bone_names.index("neck01")
    i_sp1 = bone_names.index("spine01")
    for vi in range(len(hood_v)):
        z = hood_v[vi, 2]
        if z >= 1.49:
            hood_w[vi, i_head] = 1.0
        elif z >= 1.42:
            t = (z - 1.42) / 0.07
            hood_w[vi, i_head] = t
            hood_w[vi, i_neck] = 1.0 - t
        else:
            hood_w[vi, i_sp1] = 0.75
            hood_w[vi, i_neck] = 0.25

    # --- B. Tailored Byzantine/Anatolian Back & Shoulder Mantle Cloak with Deep Sculpted Folds ---
    nu_c, nv_c = 48, 28
    c_verts = []
    for iv in range(nv_c):
        t = iv / (nv_c - 1)  # 0 = rolled collar (z=1.425m), 1 = hem (z=0.61m)
        front_gap = 0.42 + 0.72 * (t ** 0.72)
        thetas = np.linspace(front_gap, 2.0 * math.pi - front_gap, nu_c)
        for th in thetas:
            back = 0.5 * (1.0 - math.cos(th))
            # Soft rolled collar rim at top (t < 0.08) + curved medieval/Byzantine hem
            collar_roll = 0.014 * math.exp(-((t - 0.03) / 0.045) ** 2)
            z = 1.425 - 0.75 * (t ** 1.04) - 0.09 * back * t + 0.5 * collar_roll
            rx = 0.152 + collar_roll + 0.088 * math.sin(0.5 * math.pi * min(1.0, t * 3.0)) + 0.072 * (t ** 1.08)
            ry = 0.124 + collar_roll + 0.048 * (t ** 0.75) + 0.042 * back * t

            pleat = (
                0.026 * (t ** 0.78) * _cloth_fold(th, 7.0, 0.25 + 0.18 * t)
                + 0.013 * (t ** 1.02) * _cloth_fold(th, 13.0, 1.15 - 0.35 * t)
            )
            x = (rx + pleat) * math.sin(th)
            y = (ry + pleat) * math.cos(th) - 0.024 * back
            c_verts.append([x, y, z])

    cloak_v = np.array(c_verts, dtype=np.float32)
    c_faces = []
    for iv in range(nv_c - 1):
        for iu in range(nu_c - 1):
            v0 = iv * nu_c + iu
            c_faces.append([v0, v0 + 1, v0 + nu_c + 1, v0 + nu_c])
    cloak_f = np.array(c_faces, dtype=np.int32)

    # Weight cloak strictly to spine + pelvis + clavicles so arm lifting never balloons the back cape!
    cloak_w = np.zeros((len(cloak_v), len(bone_names)), dtype=np.float32)
    i_sp2 = bone_names.index("spine02")
    i_sp4 = bone_names.index("spine04")
    i_root = bone_names.index("root")
    for vi in range(len(cloak_v)):
        z = cloak_v[vi, 2]
        if z > 1.22:
            cloak_w[vi, i_sp1] = 0.75
            cloak_w[vi, i_sp2] = 0.25
        elif z > 0.96:
            cloak_w[vi, i_sp2] = 0.55
            cloak_w[vi, i_sp4] = 0.45
        else:
            cloak_w[vi, i_sp4] = 0.45
            cloak_w[vi, i_root] = 0.55

    return hood_v, hood_f, hood_w, cloak_v, cloak_f, cloak_w


def _create_weighted_mesh_obj(
    bpy_mod,
    name: str,
    verts: np.ndarray,
    faces: np.ndarray,
    weights: np.ndarray,
    bone_names: List[str],
    arm_obj,
    material,
    solidify_thickness: float = 0.0,
    subsurf_levels: int = 0,
):
    mesh = bpy_mod.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy_mod.data.objects.new(name, mesh)
    bpy_mod.context.collection.objects.link(obj)
    obj.parent = arm_obj

    for bi, bname in enumerate(bone_names):
        nz = np.nonzero(weights[:, bi] > 0.004)[0]
        if len(nz) > 0:
            vg = obj.vertex_groups.new(name=bname)
            for vi in nz:
                vg.add([int(vi)], float(weights[vi, bi]), "REPLACE")

    arm_mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj
    arm_mod.use_deform_preserve_volume = True

    if solidify_thickness > 0.0:
        sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
        sol.thickness = solidify_thickness
        sol.offset = 0.0

    if subsurf_levels > 0:
        sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        sub.levels = subsurf_levels
        sub.render_levels = subsurf_levels

    if material is not None:
        obj.data.materials.append(material)
    return obj


def _rotate_pose_bone_char_space(pb, axis_char: Tuple[float, float, float], angle_deg: float) -> None:
    """Rotate a Blender PoseBone around an axis defined in character object space (+X=Right, +Y=Front, +Z=Up)."""
    from mathutils import Matrix, Vector

    loc = pb.matrix.to_translation()
    rot_m = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(angle_deg), 4, Vector(axis_char)) @ Matrix.Translation(-loc)
    pb.matrix = rot_m @ pb.matrix


def create_historical_inhabitant(
    bpy_mod,
    name: str,
    location: Tuple[float, float, float],
    yaw_rad: float,
    mats: dict,
    height: float = 1.70,
    pose: str = "push_door",
):
    """Build a rigged CC0 anatomical human inhabitant in layered woven Anatolian garments with IK hand placement."""
    rig_data = _load_or_compile_cc0_rig()
    bone_names: List[str] = [str(x) for x in rig_data["bone_names"].tolist()]
    bone_parents: List[str] = [str(x) for x in rig_data["bone_parents"].tolist()]
    bone_heads = rig_data["bone_heads"]
    bone_tails = rig_data["bone_tails"]

    arm_data = bpy_mod.data.armatures.new(name + "_ArmatureData")
    arm_obj = bpy_mod.data.objects.new(name, arm_data)
    bpy_mod.context.collection.objects.link(arm_obj)

    bpy_mod.context.view_layer.objects.active = arm_obj
    bpy_mod.ops.object.mode_set(mode="EDIT")
    edit_bones = {}
    for i, bname in enumerate(bone_names):
        eb = arm_data.edit_bones.new(bname)
        eb.head = tuple(float(c) for c in bone_heads[i])
        eb.tail = tuple(float(c) for c in bone_tails[i])
        edit_bones[bname] = eb
    for i, bname in enumerate(bone_names):
        pname = bone_parents[i]
        if pname and pname in edit_bones:
            edit_bones[bname].parent = edit_bones[pname]
    bpy_mod.ops.object.mode_set(mode="OBJECT")

    body_v = rig_data["body_v"].copy()
    body_f = rig_data["body_f"]
    body_w = rig_data["body_w"]
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_Body", body_v, body_f, body_w, bone_names, arm_obj,
        mats["skin_shadowed"], solidify_thickness=0.0, subsurf_levels=1,
    )

    # Tailored Woven Tunic Sleeves + Bloused Torso + Wrapped Boots
    tights_v = rig_data["tights_v"].copy()
    tights_f = rig_data["tights_f"]
    tights_w = rig_data["tights_w"]
    tights_n = _compute_vertex_normals(tights_v, tights_f)

    upper_face_mask = np.array(
        [(tights_v[f, 2].mean() >= 0.88) and (np.abs(tights_v[f, 0]).max() <= 0.466) for f in tights_f]
    )
    lower_face_mask = np.array([tights_v[f, 2].mean() <= 0.50 for f in tights_f])

    tunic_top_v = tights_v.copy()
    for vi in range(len(tunic_top_v)):
        x, y, z = tunic_top_v[vi]
        ang = math.atan2(y, x)
        waist_blouse = 0.018 * math.exp(-((z - 1.04) / 0.085) ** 2)
        arm_dist = abs(x)
        cuff_taper = max(0.25, 1.0 - max(0.0, (arm_dist - 0.40) / 0.07))
        sleeve_drape = 0.012 * min(1.0, max(0.0, (arm_dist - 0.16) * 3.0)) * cuff_taper
        sleeve_folds = 0.006 * _cloth_fold(arm_dist * 6.5, 5.0, ang) * cuff_taper if arm_dist > 0.18 else 0.0
        torso_folds = 0.008 * _cloth_fold(ang, 9.0, z * 4.5)
        tunic_top_v[vi] += tights_n[vi] * (0.007 * cuff_taper + waist_blouse + sleeve_drape + sleeve_folds + torso_folds)
        if 0.20 < arm_dist < 0.44:
            tunic_top_v[vi, 2] -= 0.018 * math.sin(min(math.pi, (arm_dist - 0.20) * 11.0))

    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_TunicUpper", tunic_top_v, tights_f[upper_face_mask], tights_w,
        bone_names, arm_obj, mats["garment_wool"], solidify_thickness=0.003, subsurf_levels=1,
    )

    boots_v = tights_v.copy()
    for vi in range(len(boots_v)):
        x, y, z = boots_v[vi]
        wrap_ridge = 0.004 * abs(math.sin(z * 48.0 + x * 4.0)) if 0.07 < z < 0.44 else 0.0
        boots_v[vi] += tights_n[vi] * (0.008 + wrap_ridge)
        if z < 0.025:
            boots_v[vi, 2] = max(0.0, z * 0.5)
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_Boots", boots_v, tights_f[lower_face_mask], tights_w,
        bone_names, arm_obj, mats["leather_dark"], solidify_thickness=0.003, subsurf_levels=1,
    )

    # Flowing Pleated Anatolian Tunic Skirt (cinched neatly inside leather belt at z=1.01m, flaring to z=0.35m)
    skirt_v = rig_data["skirt_v"].copy()
    skirt_f = rig_data["skirt_f"]
    skirt_w = rig_data["skirt_w"].copy()
    z_min_s, z_max_s = float(skirt_v[:, 2].min()), float(skirt_v[:, 2].max())
    for vi in range(len(skirt_v)):
        x, y, z = skirt_v[vi]
        t = (z_max_s - z) / max(z_max_s - z_min_s, 1e-4)
        new_z = 1.02 - 0.67 * t
        ang = math.atan2(y, x)
        cinch = 0.88 + 0.30 * (t ** 0.62)
        pleat = (
            0.026 * (t ** 0.76) * _cloth_fold(ang, 10.0, 0.3)
            + 0.012 * (t ** 1.02) * _cloth_fold(ang, 17.0, 1.4 - t)
        )
        r_xy = math.hypot(x, y)
        if r_xy > 1e-4:
            new_r = r_xy * cinch + 0.014 + pleat
            skirt_v[vi, 0] = (x / r_xy) * new_r
            skirt_v[vi, 1] = (y / r_xy) * new_r
        skirt_v[vi, 2] = new_z
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_TunicSkirt", skirt_v, skirt_f, skirt_w,
        bone_names, arm_obj, mats["garment_wool"], solidify_thickness=0.005, subsurf_levels=1,
    )

    # Visible Cinched Leather Waist Belt (outside tunic waist at z=0.985..1.038m)
    belt_segs = 32
    belt_v = []
    belt_f = []
    for bz in (0.985, 1.038):
        for s in range(belt_segs):
            th = 2.0 * math.pi * s / belt_segs
            belt_v.append([0.194 * math.sin(th), 0.162 * math.cos(th) + 0.008, bz])
    for s in range(belt_segs):
        sn = (s + 1) % belt_segs
        belt_f.append([s, sn, belt_segs + sn, belt_segs + s])
    belt_v_np = np.array(belt_v, dtype=np.float32)
    belt_f_np = np.array(belt_f, dtype=np.int32)
    belt_w_np = np.zeros((len(belt_v_np), len(bone_names)), dtype=np.float32)
    belt_w_np[:, bone_names.index("spine04")] = 0.7
    belt_w_np[:, bone_names.index("spine05")] = 0.3
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_Belt", belt_v_np, belt_f_np, belt_w_np,
        bone_names, arm_obj, mats["leather_dark"], solidify_thickness=0.008, subsurf_levels=1,
    )

    # Continuous Hooded Cowl + Tailored Back Mantle Cloak
    hood_v, hood_f, hood_w, cloak_v, cloak_f, cloak_w = _build_hooded_cowl_and_mantle(body_v, body_w, bone_names)
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_HoodCowl", hood_v, hood_f, hood_w,
        bone_names, arm_obj, mats["garment_cloak"], solidify_thickness=0.005, subsurf_levels=1,
    )
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_MantleCloak", cloak_v, cloak_f, cloak_w,
        bone_names, arm_obj, mats["garment_cloak"], solidify_thickness=0.006, subsurf_levels=1,
    )

    # Pose Skeleton cleanly using character-space rotations + exact 3D IK hand targets!
    bpy_mod.context.view_layer.objects.active = arm_obj
    bpy_mod.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    def add_arm_ik(side: str, hand_loc: Tuple[float, float, float], pole_loc: Tuple[float, float, float]) -> None:
        tgt = bpy_mod.data.objects.new(f"{name}_IK_{side}", None)
        bpy_mod.context.collection.objects.link(tgt)
        tgt.parent = arm_obj
        tgt.location = hand_loc

        pole = bpy_mod.data.objects.new(f"{name}_Pole_{side}", None)
        bpy_mod.context.collection.objects.link(pole)
        pole.parent = arm_obj
        pole.location = pole_loc

        cns = pb[f"lowerarm02.{side}"].constraints.new(type="IK")
        cns.target = tgt
        cns.pole_target = pole
        cns.pole_angle = math.radians(-90.0 if side == "R" else 90.0)
        cns.chain_count = 4  # lowerarm02 -> lowerarm01 -> upperarm02 -> upperarm01

    if pose == "push_door":
        # Natural shoulder-width bracing stride leaning forward into the stone wheel (+Y):
        # Adduct legs slightly inward from wide bind pose & step right foot forward
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (0.0, 1.0, 0.0), -6.5)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (0.0, 1.0, 0.0), 6.5)
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (1.0, 0.0, 0.0), 9.0)    # left leg back
        _rotate_pose_bone_char_space(pb["lowerleg01.L"], (1.0, 0.0, 0.0), -8.0)
        _rotate_pose_bone_char_space(pb["foot.L"], (1.0, 0.0, 0.0), -2.0)

        _rotate_pose_bone_char_space(pb["upperleg01.R"], (1.0, 0.0, 0.0), -12.0)  # right leg stepped forward
        _rotate_pose_bone_char_space(pb["lowerleg01.R"], (1.0, 0.0, 0.0), 14.0)
        _rotate_pose_bone_char_space(pb["foot.R"], (1.0, 0.0, 0.0), -2.0)

        # Spine leans forward (+Y -> negative X rotation around +X Right axis!) into the wheel effort
        _rotate_pose_bone_char_space(pb["spine04"], (1.0, 0.0, 0.0), -7.0)
        _rotate_pose_bone_char_space(pb["spine02"], (1.0, 0.0, 0.0), -8.0)
        _rotate_pose_bone_char_space(pb["neck01"], (1.0, 0.0, 0.0), 6.0)
        _rotate_pose_bone_char_space(pb["head"], (0.0, 0.0, 1.0), -14.0)
        bpy_mod.context.view_layer.update()

        # IK hands bracing directly forward (+Y) at chest & rib height on the curved stone door rim, elbows down!
        add_arm_ik("R", hand_loc=(0.16, 0.44, 1.24), pole_loc=(0.32, -0.22, 0.96))
        add_arm_ik("L", hand_loc=(-0.12, 0.42, 1.04), pole_loc=(-0.32, -0.22, 0.88))
    else:
        # Relaxed natural museum scale figure stance (arms resting naturally down near sides/waist!)
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (0.0, 1.0, 0.0), -7.5)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (0.0, 1.0, 0.0), 7.5)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (1.0, 0.0, 0.0), -4.0)
        _rotate_pose_bone_char_space(pb["lowerleg01.R"], (1.0, 0.0, 0.0), 5.0)
        _rotate_pose_bone_char_space(pb["head"], (0.0, 0.0, 1.0), 8.0)
        bpy_mod.context.view_layer.update()

        add_arm_ik("R", hand_loc=(0.20, 0.10, 0.92), pole_loc=(0.34, -0.25, 1.05))
        add_arm_ik("L", hand_loc=(-0.21, 0.06, 0.86), pole_loc=(-0.34, -0.25, 1.02))

    bpy_mod.ops.object.mode_set(mode="OBJECT")

    scale_fac = height / 1.70
    arm_obj.scale = (scale_fac, scale_fac, scale_fac)
    arm_obj.location = location
    arm_obj.rotation_euler = (0.0, 0.0, yaw_rad)
    bpy_mod.context.view_layer.update()
    return arm_obj
