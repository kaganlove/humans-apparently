"""Procedural Blender 4.0 shader library adhering strictly to the Visual Bible palette."""
from __future__ import annotations

from typing import Tuple


def srgb_to_linear(hex_color: str) -> Tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def conv(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (conv(rgb[0]), conv(rgb[1]), conv(rgb[2]), 1.0)


def set_bsdf(bsdf, name: str, val) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def build_palette_materials(bpy_mod) -> dict:
    """Create and cache tactile procedural materials inside the active Blender scene."""
    mats = {}

    def get_or_new(name: str):
        if name in bpy_mod.data.materials:
            return bpy_mod.data.materials[name]
        m = bpy_mod.data.materials.new(name=name)
        m.use_nodes = True
        return m

    # 1. Carved Volcanic Tuff (Interior walls/ceilings/pillars — matte, porous, subtle chisel striations)
    tuff = get_or_new("MAT_VolcanicTuff_Interior")
    nt = tuff.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 2.2)

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 3.2
    noise_macro.inputs["Detail"].default_value = 3.5
    noise_macro.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb_to_linear("#433930")
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = srgb_to_linear("#9C8872")

    bump_macro = nt.nodes.new("ShaderNodeBump")
    bump_macro.inputs["Strength"].default_value = 0.42
    bump_macro.inputs["Distance"].default_value = 0.05

    set_bsdf(bsdf, "Roughness", 0.91)
    set_bsdf(bsdf, "Specular IOR Level", 0.18)

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise_macro.inputs["Vector"])
    nt.links.new(noise_macro.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise_macro.outputs["Fac"], bump_macro.inputs["Height"])
    nt.links.new(bump_macro.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["tuff_interior"] = tuff

    # 2. Sunlit Surface Cappadocian Tuff / Sand
    surf = get_or_new("MAT_SurfaceTuff_Sand")
    snt = surf.node_tree
    snt.nodes.clear()
    s_out = snt.nodes.new("ShaderNodeOutputMaterial")
    s_bsdf = snt.nodes.new("ShaderNodeBsdfPrincipled")
    s_tc = snt.nodes.new("ShaderNodeTexCoord")
    s_noise = snt.nodes.new("ShaderNodeTexNoise")
    s_noise.inputs["Scale"].default_value = 3.5
    s_noise.inputs["Detail"].default_value = 5.0
    s_ramp = snt.nodes.new("ShaderNodeValToRGB")
    s_ramp.color_ramp.elements[0].position = 0.3
    s_ramp.color_ramp.elements[0].color = srgb_to_linear("#8E7B66")
    s_ramp.color_ramp.elements[1].position = 0.75
    s_ramp.color_ramp.elements[1].color = srgb_to_linear("#C9B59D")
    s_bump = snt.nodes.new("ShaderNodeBump")
    s_bump.inputs["Strength"].default_value = 0.25
    s_bump.inputs["Distance"].default_value = 0.04
    set_bsdf(s_bsdf, "Roughness", 0.93)
    set_bsdf(s_bsdf, "Specular IOR Level", 0.15)
    snt.links.new(s_tc.outputs["Object"], s_noise.inputs["Vector"])
    snt.links.new(s_noise.outputs["Fac"], s_ramp.inputs["Fac"])
    snt.links.new(s_ramp.outputs["Color"], s_bsdf.inputs["Base Color"])
    snt.links.new(s_noise.outputs["Fac"], s_bump.inputs["Height"])
    snt.links.new(s_bump.outputs["Normal"], s_bsdf.inputs["Normal"])
    snt.links.new(s_bsdf.outputs["BSDF"], s_out.inputs["Surface"])
    mats["tuff_surface"] = surf

    # 3. Cutaway Section Solid Rock Mass (Archive Charcoal / Deep Stone)
    sec = get_or_new("MAT_CutawayRockSection")
    cnt = sec.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    c_bsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    c_tc = cnt.nodes.new("ShaderNodeTexCoord")
    c_noise = cnt.nodes.new("ShaderNodeTexNoise")
    c_noise.inputs["Scale"].default_value = 1.8
    c_noise.inputs["Detail"].default_value = 4.0
    c_ramp = cnt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.2
    c_ramp.color_ramp.elements[0].color = srgb_to_linear("#232629")
    c_ramp.color_ramp.elements[1].position = 0.85
    c_ramp.color_ramp.elements[1].color = srgb_to_linear("#3E362F")
    set_bsdf(c_bsdf, "Roughness", 0.96)
    set_bsdf(c_bsdf, "Specular IOR Level", 0.08)
    cnt.links.new(c_tc.outputs["Object"], c_noise.inputs["Vector"])
    cnt.links.new(c_noise.outputs["Fac"], c_ramp.inputs["Fac"])
    cnt.links.new(c_ramp.outputs["Color"], c_bsdf.inputs["Base Color"])
    cnt.links.new(c_bsdf.outputs["BSDF"], c_out.inputs["Surface"])
    mats["cutaway_section"] = sec

    # 4. Rolling Stone Door (Dense carved basaltic/andesitic tuff)
    door = get_or_new("MAT_RollingStoneDoor")
    dnt = door.node_tree
    dnt.nodes.clear()
    d_out = dnt.nodes.new("ShaderNodeOutputMaterial")
    d_bsdf = dnt.nodes.new("ShaderNodeBsdfPrincipled")
    d_tc = dnt.nodes.new("ShaderNodeTexCoord")
    d_vor = dnt.nodes.new("ShaderNodeTexVoronoi")
    d_vor.inputs["Scale"].default_value = 14.0
    d_noise = dnt.nodes.new("ShaderNodeTexNoise")
    d_noise.inputs["Scale"].default_value = 7.5
    d_noise.inputs["Detail"].default_value = 7.0
    d_ramp = dnt.nodes.new("ShaderNodeValToRGB")
    d_ramp.color_ramp.elements[0].position = 0.25
    d_ramp.color_ramp.elements[0].color = srgb_to_linear("#5B4F43")
    d_ramp.color_ramp.elements[1].position = 0.8
    d_ramp.color_ramp.elements[1].color = srgb_to_linear("#A8947D")
    d_bump = dnt.nodes.new("ShaderNodeBump")
    d_bump.inputs["Strength"].default_value = 0.35
    d_bump.inputs["Distance"].default_value = 0.025
    set_bsdf(d_bsdf, "Roughness", 0.88)
    set_bsdf(d_bsdf, "Specular IOR Level", 0.20)
    dnt.links.new(d_tc.outputs["Object"], d_noise.inputs["Vector"])
    dnt.links.new(d_tc.outputs["Object"], d_vor.inputs["Vector"])
    dnt.links.new(d_noise.outputs["Fac"], d_ramp.inputs["Fac"])
    dnt.links.new(d_ramp.outputs["Color"], d_bsdf.inputs["Base Color"])
    dnt.links.new(d_vor.outputs["Distance"], d_bump.inputs["Height"])
    dnt.links.new(d_bump.outputs["Normal"], d_bsdf.inputs["Normal"])
    dnt.links.new(d_bsdf.outputs["BSDF"], d_out.inputs["Surface"])
    mats["stone_door"] = door

    # Helper for simple clean matte/emissive materials
    def make_simple(name: str, hex_col: str, roughness: float = 0.85, emission_hex: str | None = None, emission_str: float = 0.0):
        m = get_or_new(name)
        bs = m.node_tree.nodes.get("Principled BSDF")
        set_bsdf(bs, "Base Color", srgb_to_linear(hex_col))
        set_bsdf(bs, "Roughness", roughness)
        set_bsdf(bs, "Specular IOR Level", 0.18)
        if emission_hex and emission_str > 0.0:
            set_bsdf(bs, "Emission Color", srgb_to_linear(emission_hex))
            set_bsdf(bs, "Emission Strength", emission_str)
        return m

    mats["terracotta"] = make_simple("MAT_Terracotta", "#9E6242", roughness=0.78)
    mats["basket_reed"] = make_simple("MAT_WovenReed", "#A58963", roughness=0.90)
    mats["aged_wood"] = make_simple("MAT_AgedTimber", "#4B382A", roughness=0.86)
    mats["garment_wool"] = make_simple("MAT_GarmentWool", "#6B5B4B", roughness=0.94)
    mats["garment_cloak"] = make_simple("MAT_GarmentCloak", "#3B3530", roughness=0.95)
    mats["skin_shadowed"] = make_simple("MAT_SimplifiedSkin", "#8B6E58", roughness=0.82)
    mats["lamp_flame"] = make_simple("MAT_LampAmber", "#E59A46", roughness=0.4, emission_hex="#D89244", emission_str=4.2)
    mats["archival_teal"] = make_simple("MAT_ArchivalTeal", "#659F9C", roughness=0.45, emission_hex="#659F9C", emission_str=2.6)
    mats["water_deep"] = make_simple("MAT_DeepWater", "#27484C", roughness=0.18, emission_hex="#4A7E82", emission_str=0.8)
    mats["parcel_paper"] = make_simple("MAT_ParcelKraft", "#BFA47E", roughness=0.88)
    mats["chicken_feather"] = make_simple("MAT_ChickenFeather", "#D4C4AE", roughness=0.9)
    return mats
