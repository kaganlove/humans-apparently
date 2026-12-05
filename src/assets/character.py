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
                rx = 0.004 + 0.118 * dome
                ry = 0.005 + 0.146 * dome
                cy = 0.018 + 0.042 * math.sin(math.pi * t_hd) * (1.0 - 1.35 * back)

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

    # --- B. Asymmetric Shoulder-Clasped Byzantine/Anatolian Mantle Cloak with Gravity-Hung Catenary Folds ---
    nu_c, nv_c = 56, 32
    c_verts = []
    for iv in range(nv_c):
        t = iv / (nv_c - 1)  # 0 = rolled collar (z=1.425m), 1 = hem (z=0.56m)
        # Asymmetric chlamys opening: swept open on right (+X, theta ~ 0.55..1.45) to free right pushing arm,
        # draped full over back (theta ~ pi) and left shoulder (theta ~ 4.4..5.9)!
        th_start = 0.52 + 0.88 * (t ** 0.65)
        th_end = 2.0 * math.pi - (0.22 + 0.34 * (t ** 0.75))
        thetas = np.linspace(th_start, th_end, nu_c)
        for th in thetas:
            back = 0.5 * (1.0 - math.cos(th))
            left_side = max(0.0, -math.sin(th))
            collar_roll = 0.015 * math.exp(-((t - 0.035) / 0.045) ** 2)
            # Natural uneven diagonal Byzantine chlamys hem (longer over back & left side)
            hem_drop = 0.08 * back * t + 0.05 * left_side * (t ** 1.1)
            z = 1.425 - 0.78 * (t ** 1.03) - hem_drop + 0.5 * collar_roll

            # Tapered upper shoulder drape, hanging nearly plumb vertically (not flaring out like a stiff cone!)
            rx = 0.150 + collar_roll + 0.074 * math.sin(0.5 * math.pi * min(1.0, t * 2.8)) + 0.028 * (t ** 1.15) + 0.022 * left_side * t
            ry = 0.122 + collar_roll + 0.036 * (t ** 0.72) + 0.024 * back * (1.0 - 0.35 * t)

            # Deep irregular vertical catenary drapery folds radiating from right-shoulder clasp & neck
            pleat = (
                0.030 * (t ** 0.72) * _cloth_fold(th, 6.0, 0.35 + 0.12 * t)
                + 0.018 * (t ** 0.92) * _cloth_fold(th, 11.0, 1.30 - 0.25 * t)
                + 0.009 * (t ** 1.10) * _cloth_fold(th, 19.0, 0.65)
            )
            # Gravity plumb shift: lower cloak hangs down toward ground rather than sticking out behind tilted torso
            grav_y = 0.045 * (t ** 1.45) * back
            x = (rx + pleat) * math.sin(th)
            y = (ry + pleat) * math.cos(th) - 0.020 * back + grav_y
            c_verts.append([x, y, z])

    cloak_v = np.array(c_verts, dtype=np.float32)
    c_faces = []
    for iv in range(nv_c - 1):
        for iu in range(nu_c - 1):
            v0 = iv * nu_c + iu
            c_faces.append([v0, v0 + 1, v0 + nu_c + 1, v0 + nu_c])
    cloak_f = np.array(c_faces, dtype=np.int32)

    # Weight upper collar to spine01/02 so it follows shoulders, and blend smoothly to vertical root below mid-back
    # so gravity keeps the lower cloak hanging plumb downward when the body leans forward!
    cloak_w = np.zeros((len(cloak_v), len(bone_names)), dtype=np.float32)
    i_sp2 = bone_names.index("spine02")
    i_sp4 = bone_names.index("spine04")
    i_root = bone_names.index("root")
    for vi in range(len(cloak_v)):
        z = cloak_v[vi, 2]
        if z > 1.24:
            cloak_w[vi, i_sp1] = 0.78
            cloak_w[vi, i_sp2] = 0.22
        elif z > 0.98:
            t_w = (1.24 - z) / 0.26
            cloak_w[vi, i_sp2] = 0.60 * (1.0 - t_w)
            cloak_w[vi, i_sp4] = 0.40 * (1.0 - t_w) + 0.45 * t_w
            cloak_w[vi, i_root] = 0.55 * t_w
        else:
            cloak_w[vi, i_sp4] = 0.20
            cloak_w[vi, i_root] = 0.80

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
    return_ik_handles: bool = False,
):
    """Build a rigged CC0 anatomical human inhabitant in layered woven Anatolian garments with planted-foot & hand IK."""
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
        [(tights_v[f, 2].mean() >= 0.88) and (np.abs(tights_v[f, 0]).max() <= 0.478) for f in tights_f]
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

    top_mat = mats["garment_cloak"] if pose == "modern_visitor" else mats["garment_wool"]
    _create_weighted_mesh_obj(
        bpy_mod, f"{name}_TunicUpper", tunic_top_v, tights_f[upper_face_mask], tights_w,
        bone_names, arm_obj, top_mat, solidify_thickness=0.003, subsurf_levels=1,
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

    # Flowing Pleated Anatolian Tunic Skirt (or modern trousers silhouette for modern_visitor)
    skirt_v = rig_data["skirt_v"].copy()
    skirt_f = rig_data["skirt_f"]
    skirt_w = rig_data["skirt_w"].copy()
    if pose != "modern_visitor":
        # Blend 48% root weight into lower skirt so woven wool hem drapes smoothly across wide strides without creasing!
        i_rt = bone_names.index("root")
        z_min_w, z_max_w = float(skirt_v[:, 2].min()), float(skirt_v[:, 2].max())
        for vi in range(len(skirt_v)):
            tw_hem = (z_max_w - skirt_v[vi, 2]) / max(z_max_w - z_min_w, 1e-4)
            blend_rt = 0.25 + 0.35 * tw_hem
            skirt_w[vi] *= (1.0 - blend_rt)
            skirt_w[vi, i_rt] += blend_rt
    z_min_s, z_max_s = float(skirt_v[:, 2].min()), float(skirt_v[:, 2].max())
    for vi in range(len(skirt_v)):
        x, y, z = skirt_v[vi]
        t = (z_max_s - z) / max(z_max_s - z_min_s, 1e-4)
        new_z = 1.02 - (0.56 if pose == "modern_visitor" else 0.67) * t
        ang = math.atan2(y, x)
        cinch = (0.84 + 0.14 * t) if pose == "modern_visitor" else (0.88 + 0.30 * (t ** 0.62))
        pleat = 0.008 * _cloth_fold(ang, 8.0, 0.3) if pose == "modern_visitor" else (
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
        bone_names, arm_obj, mats["garment_linen"] if pose == "modern_visitor" else mats["garment_wool"],
        solidify_thickness=0.005, subsurf_levels=1,
    )

    # Visible Cinched Leather Waist Belt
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

    # Continuous Hooded Cowl + Tailored Back Mantle Cloak (omitted on modern_visitor so modern silhouette is unmistakable)
    if pose != "modern_visitor":
        hood_v, hood_f, hood_w, cloak_v, cloak_f, cloak_w = _build_hooded_cowl_and_mantle(body_v, body_w, bone_names)
        _create_weighted_mesh_obj(
            bpy_mod, f"{name}_HoodCowl", hood_v, hood_f, hood_w,
            bone_names, arm_obj, mats["garment_cloak"], solidify_thickness=0.005, subsurf_levels=1,
        )
        _create_weighted_mesh_obj(
            bpy_mod, f"{name}_MantleCloak", cloak_v, cloak_f, cloak_w,
            bone_names, arm_obj, mats["garment_cloak"], solidify_thickness=0.006, subsurf_levels=1,
        )
        if "bronze_clasp" in mats:
            bpy_mod.ops.mesh.primitive_torus_add(
                major_radius=0.024, minor_radius=0.0055, major_segments=20, minor_segments=8,
                location=(0.118, 0.088, 1.375), rotation=(math.radians(68), math.radians(18), math.radians(-28)),
            )
            fib = bpy_mod.context.active_object
            fib.name = f"{name}_BronzeFibula"
            fib.parent = arm_obj
            for p in fib.data.polygons:
                p.use_smooth = True
            fib.data.materials.append(mats["bronze_clasp"])

    scale_fac = height / 1.70
    arm_obj.scale = (scale_fac, scale_fac, scale_fac)
    arm_obj.location = location
    arm_obj.rotation_euler = (0.0, 0.0, yaw_rad)
    bpy_mod.context.view_layer.update()

    # Pose Skeleton cleanly using character-space rotations + IK hand & planted-foot targets
    bpy_mod.context.view_layer.objects.active = arm_obj
    bpy_mod.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    ik_handles = {}

    def add_arm_ik(
        side: str,
        hand_loc: Tuple[float, float, float],
        pole_loc: Tuple[float, float, float],
        world_space: bool = False,
    ):
        tgt = bpy_mod.data.objects.new(f"{name}_IK_{side}", None)
        bpy_mod.context.collection.objects.link(tgt)
        if not world_space:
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
        cns.chain_count = 4
        return tgt, pole

    def add_world_leg_ik(
        side: str,
        ankle_world: Tuple[float, float, float],
        knee_pole_local: Tuple[float, float, float],
        foot_world_rot_euler: Tuple[float, float, float],
    ):
        # Gentle pose-space knee pre-bend so 4-bone leg IK solves cleanly forward without twisting tunic skirt!
        _rotate_pose_bone_char_space(pb[f"upperleg01.{side}"], (1.0, 0.0, 0.0), -8.0)
        _rotate_pose_bone_char_space(pb[f"lowerleg01.{side}"], (1.0, 0.0, 0.0), 16.0)

        ft_tgt = bpy_mod.data.objects.new(f"{name}_FootIK_{side}", None)
        bpy_mod.context.collection.objects.link(ft_tgt)
        ft_tgt.location = ankle_world
        ft_tgt.rotation_euler = foot_world_rot_euler

        kpole = bpy_mod.data.objects.new(f"{name}_KneePole_{side}", None)
        bpy_mod.context.collection.objects.link(kpole)
        kpole.parent = arm_obj
        kpole.location = knee_pole_local

        cns = pb[f"lowerleg02.{side}"].constraints.new(type="IK")
        cns.target = ft_tgt
        cns.pole_target = kpole
        cns.pole_angle = math.radians(-90.0)
        cns.chain_count = 4

        toe_tgt = bpy_mod.data.objects.new(f"{name}_ToeLock_{side}", None)
        bpy_mod.context.collection.objects.link(toe_tgt)
        dx_f = -math.sin(yaw_rad) * 0.14
        dy_f = math.cos(yaw_rad) * 0.14
        toe_tgt.location = (ankle_world[0] + dx_f, ankle_world[1] + dy_f, 0.024)

        trk = pb[f"foot.{side}"].constraints.new(type="DAMPED_TRACK")
        trk.target = toe_tgt
        trk.track_axis = "TRACK_Y"
        return ft_tgt, toe_tgt

    if pose == "push_door":
        # High-exertion ~33 deg forward lean, deep shoulder protraction & tucked chin driving into the heavy stone wheel
        _rotate_pose_bone_char_space(pb["spine05"], (1.0, 0.0, 0.0), -11.5)
        _rotate_pose_bone_char_space(pb["spine04"], (1.0, 0.0, 0.0), -11.0)
        _rotate_pose_bone_char_space(pb["spine02"], (1.0, 0.0, 0.0), -11.0)
        _rotate_pose_bone_char_space(pb["spine02"], (0.0, 0.0, 1.0), 8.5)
        _rotate_pose_bone_char_space(pb["clavicle.R"], (0.0, 0.0, 1.0), -12.0)
        _rotate_pose_bone_char_space(pb["clavicle.L"], (0.0, 0.0, 1.0), 11.0)
        _rotate_pose_bone_char_space(pb["neck01"], (1.0, 0.0, 0.0), -8.5)
        _rotate_pose_bone_char_space(pb["head"], (1.0, 0.0, 0.0), -5.0)
        _rotate_pose_bone_char_space(pb["head"], (0.0, 0.0, 1.0), -7.5)

        if return_ik_handles:
            from mathutils import Vector

            fwd_w = Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0))
            right_w = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0))
            base_w = Vector((location[0], location[1], 0.0))

            # Wide braced athletic pushing stance: front right boot anchored ahead, rear left boot driving hard behind
            ank_r = base_w + fwd_w * 0.20 + right_w * 0.115 + Vector((0.0, 0.0, 0.068))
            ank_l = base_w - fwd_w * 0.20 - right_w * 0.115 + Vector((0.0, 0.0, 0.068))
            ft_r, toe_r = add_world_leg_ik("R", tuple(ank_r), (0.14, 0.62, 0.48), (0.0, 0.0, yaw_rad))
            ft_l, toe_l = add_world_leg_ik("L", tuple(ank_l), (-0.14, 0.52, 0.44), (0.0, 0.0, yaw_rad))

            hand_r_w = base_w + fwd_w * 0.46 + right_w * 0.11 + Vector((0.0, 0.0, 1.05))
            hand_l_w = base_w + fwd_w * 0.44 - right_w * 0.11 + Vector((0.0, 0.0, 0.87))
            h_r, p_r = add_arm_ik("R", tuple(hand_r_w), (0.34, -0.10, 0.86), world_space=True)
            h_l, p_l = add_arm_ik("L", tuple(hand_l_w), (-0.34, -0.12, 0.76), world_space=True)
            ik_handles = {
                "foot_R": ft_r,
                "toe_R": toe_r,
                "foot_L": ft_l,
                "toe_L": toe_l,
                "hand_R": h_r,
                "hand_L": h_l,
            }
        else:
            _rotate_pose_bone_char_space(pb["upperleg01.L"], (0.0, 1.0, 0.0), -6.5)
            _rotate_pose_bone_char_space(pb["upperleg01.R"], (0.0, 1.0, 0.0), 6.5)
            _rotate_pose_bone_char_space(pb["upperleg01.L"], (1.0, 0.0, 0.0), 17.5)
            _rotate_pose_bone_char_space(pb["lowerleg01.L"], (1.0, 0.0, 0.0), -9.5)
            _rotate_pose_bone_char_space(pb["foot.L"], (1.0, 0.0, 0.0), -8.0)
            _rotate_pose_bone_char_space(pb["upperleg01.R"], (1.0, 0.0, 0.0), -21.0)
            _rotate_pose_bone_char_space(pb["lowerleg01.R"], (1.0, 0.0, 0.0), 26.0)
            _rotate_pose_bone_char_space(pb["foot.R"], (1.0, 0.0, 0.0), -5.0)
            bpy_mod.context.view_layer.update()
            add_arm_ik("R", hand_loc=(0.13, 0.56, 1.15), pole_loc=(0.34, -0.10, 0.88))
            add_arm_ik("L", hand_loc=(-0.11, 0.53, 0.94), pole_loc=(-0.34, -0.12, 0.78))
    elif pose == "carry_vessel":
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (1.0, 0.0, 0.0), 10.0)
        _rotate_pose_bone_char_space(pb["lowerleg01.L"], (1.0, 0.0, 0.0), 8.0)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (1.0, 0.0, 0.0), -12.0)
        _rotate_pose_bone_char_space(pb["lowerleg01.R"], (1.0, 0.0, 0.0), 14.0)
        _rotate_pose_bone_char_space(pb["spine04"], (1.0, 0.0, 0.0), -6.0)
        bpy_mod.context.view_layer.update()
        add_arm_ik("R", hand_loc=(0.16, 0.30, 1.02), pole_loc=(0.34, -0.18, 0.92))
        add_arm_ik("L", hand_loc=(-0.16, 0.30, 0.98), pole_loc=(-0.34, -0.18, 0.90))
    elif pose == "inspect_wall":
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (0.0, 1.0, 0.0), -6.0)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (0.0, 1.0, 0.0), 6.0)
        _rotate_pose_bone_char_space(pb["spine04"], (1.0, 0.0, 0.0), -11.0)
        _rotate_pose_bone_char_space(pb["head"], (1.0, 0.0, 0.0), -8.0)
        bpy_mod.context.view_layer.update()
        add_arm_ik("R", hand_loc=(0.18, 0.38, 1.24), pole_loc=(0.34, -0.15, 0.96))
        add_arm_ik("L", hand_loc=(-0.20, 0.12, 0.92), pole_loc=(-0.34, -0.22, 0.95))
    else:
        _rotate_pose_bone_char_space(pb["upperleg01.L"], (0.0, 1.0, 0.0), -7.5)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (0.0, 1.0, 0.0), 7.5)
        _rotate_pose_bone_char_space(pb["upperleg01.R"], (1.0, 0.0, 0.0), -4.0)
        _rotate_pose_bone_char_space(pb["lowerleg01.R"], (1.0, 0.0, 0.0), 5.0)
        _rotate_pose_bone_char_space(pb["head"], (0.0, 0.0, 1.0), 8.0)
        bpy_mod.context.view_layer.update()

        add_arm_ik("R", hand_loc=(0.20, 0.10, 0.92), pole_loc=(0.34, -0.25, 1.05))
        add_arm_ik("L", hand_loc=(-0.21, 0.06, 0.86), pole_loc=(-0.34, -0.25, 1.02))

    bpy_mod.ops.object.mode_set(mode="OBJECT")
    bpy_mod.context.view_layer.update()
    if return_ik_handles:
        return arm_obj, ik_handles
    return arm_obj
