"""V6 — The Paper Archive: Blender 3D Shadowbox Diorama scene builder and benchmark probe."""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict

from .characters import POSE_LIBRARY, render_character_sprite
from .scenes import build_shot1_layers


BLENDER_DIORAMA_SCRIPT = r'''
import bpy
import json
import math
import sys
import time

argv = sys.argv[sys.argv.index("--") + 1:]
cfg_path = argv[0]
with open(cfg_path, "r", encoding="utf-8") as fh:
    cfg = json.load(fh)

t_build0 = time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start = 1
sc.frame_end = 72
sc.render.resolution_x = int(cfg.get("width", 1920))
sc.render.resolution_y = int(cfg.get("height", 1080))
sc.render.resolution_percentage = 100

# Configure Cycles with automatic NVIDIA OptiX / CUDA detection on local GPU desktops
sc.render.engine = "CYCLES"
backend_used = "CPU"
gpu_devices = []
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            usable = [d for d in prefs.devices if d.type == dev_type]
            if usable:
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                sc.cycles.device = "GPU"
                backend_used = dev_type
                gpu_devices = [d.name for d in usable]
                break
        except Exception:
            continue
except Exception:
    pass

if backend_used == "CPU":
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(cfg.get("cpu_samples", 8))
    sc.cycles.use_denoising = False
else:
    sc.cycles.samples = int(cfg.get("gpu_samples", 32))
    try:
        sc.cycles.use_denoising = True
    except Exception:
        sc.cycles.use_denoising = False

sc.cycles.max_bounces = 2
sc.cycles.transparent_max_bounces = 8

# World background (subterranean abyss teal-charcoal)
world = bpy.data.worlds.new("PaperArchiveWorld")
sc.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes.get("Background")
bg_node.inputs[0].default_value = (0.018, 0.045, 0.052, 1.0)
bg_node.inputs[1].default_value = 0.35

def make_paper_card(name, img_path, z_pos, width_m, x_pos=0.0, y_pos=0.0, emit=0.18):
    img = bpy.data.images.load(img_path)
    aspect = img.size[1] / float(max(1, img.size[0]))
    height_m = width_m * aspect

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x_pos, z_pos, y_pos), rotation=(math.pi / 2.0, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width_m, height_m, 1.0)

    mat = bpy.data.materials.new(name=f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj

# Place physical Z-layered paper diorama cards along Y depth axis (camera looks +Y)
plates = cfg["plates"]
make_paper_card("L0_Backing", plates["bg"], z_pos=2.20, width_m=6.8, emit=0.28)
make_paper_card("L1_ThresholdWall", plates["mid"], z_pos=0.80, width_m=5.35, emit=0.22)
door_obj = make_paper_card("L2_StoneDoor", plates["door"], z_pos=0.42, width_m=1.18, x_pos=0.14, y_pos=-0.46, emit=0.22)
char_obj = make_paper_card("L3_Keeper", plates["char"], z_pos=0.24, width_m=0.82, x_pos=0.68, y_pos=-0.48, emit=0.24)
make_paper_card("L4_ForegroundArch", plates["fg"], z_pos=-0.55, width_m=4.25, emit=0.14)

# Deterministic keyframe animation on stone door + camera push
door_obj.location.x = 0.42
door_obj.rotation_euler.y = 0.0
door_obj.keyframe_insert(data_path="location", frame=1)
door_obj.keyframe_insert(data_path="rotation_euler", frame=1)
door_obj.location.x = -0.18
door_obj.rotation_euler.y = -1.05
door_obj.keyframe_insert(data_path="location", frame=72)
door_obj.keyframe_insert(data_path="rotation_euler", frame=72)

# Warm miniature diorama key spotlight + cool subterranean rim light
bpy.ops.object.light_add(type="AREA", location=(-1.45, -1.85, 1.35), rotation=(math.radians(62), 0.0, math.radians(-24)))
key_l = bpy.context.active_object
key_l.data.energy = 85.0
key_l.data.size = 1.4
key_l.data.color = (1.0, 0.82, 0.56)

bpy.ops.object.light_add(type="AREA", location=(1.60, 0.20, 0.90), rotation=(math.radians(75), 0.0, math.radians(32)))
rim_l = bpy.context.active_object
rim_l.data.energy = 32.0
rim_l.data.size = 1.8
rim_l.data.color = (0.42, 0.76, 0.80)

# Camera setup with deterministic push-in
bpy.ops.object.camera_add(location=(0.06, -3.55, -0.04), rotation=(math.pi / 2.0, 0.0, 0.0))
cam = bpy.context.active_object
cam.data.lens = 42.0
sc.camera = cam
cam.keyframe_insert(data_path="location", frame=1)
cam.location = (-0.06, -3.22, -0.03)
cam.keyframe_insert(data_path="location", frame=72)

sc.frame_set(38)
bpy.ops.wm.save_as_mainfile(filepath=cfg["blend_out"])
build_sec = time.perf_counter() - t_build0

sc.render.filepath = cfg["render_out"]
t_ren0 = time.perf_counter()
bpy.ops.render.render(write_still=True)
render_sec = time.perf_counter() - t_ren0

res = {
    "engine": "CYCLES",
    "backend": backend_used,
    "gpu_devices": gpu_devices,
    "blender_version": bpy.app.version_string,
    "resolution": f"{sc.render.resolution_x}x{sc.render.resolution_y}",
    "samples": sc.cycles.samples,
    "scene_build_sec": round(build_sec, 3),
    "render_frame_sec": round(render_sec, 3),
    "blend_file": cfg["blend_out"],
    "proof_image": cfg["render_out"],
}
print("V6_BLENDER_DIORAMA_RESULT:" + json.dumps(res))
'''


def build_and_benchmark_blender_diorama(
    blend_out: Path,
    proof_png_out: Path,
    plates_dir: Path,
    blender_bin: str = "blender",
) -> Dict[str, Any]:
    """Export RGBA diorama plates, save reusable .blend shadowbox stage, and measure 1080p render speed."""
    t_export0 = time.perf_counter()
    plates_dir.mkdir(parents=True, exist_ok=True)
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    proof_png_out.parent.mkdir(parents=True, exist_ok=True)

    layers = build_shot1_layers("diorama")
    char_spr = render_character_sprite(POSE_LIBRARY["heave_roll_drive"], style_mode="diorama", height_px=620)

    plate_paths = {
        "bg": str(plates_dir / "diorama_l0_bg.png"),
        "mid": str(plates_dir / "diorama_l1_mid.png"),
        "door": str(plates_dir / "diorama_l2_door.png"),
        "char": str(plates_dir / "diorama_l3_keeper.png"),
        "fg": str(plates_dir / "diorama_l4_fg.png"),
    }
    layers["bg"].save(plate_paths["bg"], "PNG")
    layers["mid"].save(plate_paths["mid"], "PNG")
    layers["door"].save(plate_paths["door"], "PNG")
    char_spr.save(plate_paths["char"], "PNG")
    layers["fg"].save(plate_paths["fg"], "PNG")
    export_sec = time.perf_counter() - t_export0

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        script_p = td_p / "build_diorama.py"
        cfg_p = td_p / "cfg.json"
        script_p.write_text(BLENDER_DIORAMA_SCRIPT, encoding="utf-8")
        cfg_p.write_text(
            json.dumps(
                {
                    "plates": plate_paths,
                    "blend_out": str(blend_out.resolve()),
                    "render_out": str(proof_png_out.resolve()),
                    "width": 1920,
                    "height": 1080,
                    "cpu_samples": 8,
                    "gpu_samples": 32,
                }
            ),
            encoding="utf-8",
        )
        proc = subprocess.run(
            [blender_bin, "-b", "--python", str(script_p), "--", str(cfg_p)],
            capture_output=True,
            text=True,
            check=True,
        )

    parsed: Dict[str, Any] = {}
    for ln in proc.stdout.splitlines():
        if ln.startswith("V6_BLENDER_DIORAMA_RESULT:"):
            parsed = json.loads(ln.split("V6_BLENDER_DIORAMA_RESULT:", 1)[1])
            break
    parsed["plate_export_sec"] = round(export_sec, 3)
    return parsed
