"""Multi-scale Blender 4.2 Cycles shader library (fast single-bump architecture, authentic non-striped Cappadocian tuff)."""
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


def _build_multiscale_tuff(
    nt,
    col_deep: str,
    col_mid: str,
    col_high: str,
    macro_scale: float = 0.85,
    clast_scale: float = 7.5,
    chisel_scale: float = 24.0,
    grain_scale: float = 65.0,
    bump_strength: float = 0.62,
    rough_base: float = 0.92,
) -> None:
    """Fast 4-scale Cappadocian pyroclastic tuff: macro rock blotches + pumice clasts + pick gouges + fine grain -> 1 Bump."""
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Scale 1: Broad organic geological mineral & moisture variation (1.2m - 3.5m, non-periodic!)
    map_macro = nt.nodes.new("ShaderNodeMapping")
    map_macro.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale * 1.35)
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 1.35
    noise_macro.inputs["Detail"].default_value = 4.0
    noise_macro.inputs["Roughness"].default_value = 0.62
    noise_macro.inputs["Distortion"].default_value = 0.45

    # Scale 2: Meso fractured rock facets & volcanic pumice clasts (10cm - 35cm)
    vor_clast = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_clast.feature = "F1"
    vor_clast.inputs["Scale"].default_value = clast_scale
    vor_clast.inputs["Randomness"].default_value = 0.95

    noise_meso = nt.nodes.new("ShaderNodeTexNoise")
    noise_meso.inputs["Scale"].default_value = 4.8
    noise_meso.inputs["Detail"].default_value = 5.0
    noise_meso.inputs["Roughness"].default_value = 0.68

    # Scale 3: Short irregular iron-pick / adze excavation gouges (3cm - 7cm, warped so never striped!)
    map_chisel = nt.nodes.new("ShaderNodeMapping")
    map_chisel.inputs["Rotation"].default_value = (0.45, -0.32, 0.62)
    map_chisel.inputs["Scale"].default_value = (1.0, 2.8, 1.15)
    vor_chisel = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_chisel.feature = "F1"
    vor_chisel.inputs["Scale"].default_value = chisel_scale

    # Scale 4: Micro porous volcanic ash mineral grain (3mm - 8mm)
    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.inputs["Scale"].default_value = grain_scale
    noise_grain.inputs["Detail"].default_value = 4.0
    noise_grain.inputs["Roughness"].default_value = 0.70

    # Color blend: macro mineral variation + meso mottled ash + pumice speckles + mesh curvature
    mix_c1 = nt.nodes.new("ShaderNodeMix")
    mix_c1.data_type = "FLOAT"
    mix_c1.inputs["Factor"].default_value = 0.46
    nt.links.new(noise_macro.outputs["Fac"], mix_c1.inputs[2])
    nt.links.new(noise_meso.outputs["Fac"], mix_c1.inputs[3])

    mix_c2 = nt.nodes.new("ShaderNodeMix")
    mix_c2.data_type = "FLOAT"
    mix_c2.inputs["Factor"].default_value = 0.20
    nt.links.new(mix_c1.outputs[0], mix_c2.inputs[2])
    nt.links.new(vor_clast.outputs["Distance"], mix_c2.inputs[3])

    mix_curv = nt.nodes.new("ShaderNodeMix")
    mix_curv.data_type = "FLOAT"
    mix_curv.inputs["Factor"].default_value = 0.26
    nt.links.new(mix_c2.outputs[0], mix_curv.inputs[2])
    nt.links.new(geom.outputs["Pointiness"], mix_curv.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.24
    elems[0].color = srgb_to_linear(col_deep)
    mid_el = elems.new(0.52)
    mid_el.color = srgb_to_linear(col_mid)
    elems[-1].position = 0.80
    elems[-1].color = srgb_to_linear(col_high)

    # Combine all 3 relief heights into ONE single Bump node (5x faster Cycles shader evaluation!)
    h_add1 = nt.nodes.new("ShaderNodeMath")
    h_add1.operation = "MULTIPLY_ADD"
    h_add1.inputs[1].default_value = 0.55
    nt.links.new(noise_meso.outputs["Fac"], h_add1.inputs[0])
    h_clast = nt.nodes.new("ShaderNodeMath")
    h_clast.operation = "MULTIPLY"
    h_clast.inputs[1].default_value = 0.32
    nt.links.new(vor_clast.outputs["Distance"], h_clast.inputs[0])
    nt.links.new(h_clast.outputs["Value"], h_add1.inputs[2])

    h_add2 = nt.nodes.new("ShaderNodeMath")
    h_add2.operation = "MULTIPLY_ADD"
    h_add2.inputs[1].default_value = 0.26
    nt.links.new(vor_chisel.outputs["Distance"], h_add2.inputs[0])
    nt.links.new(h_add1.outputs["Value"], h_add2.inputs[2])

    h_add3 = nt.nodes.new("ShaderNodeMath")
    h_add3.operation = "MULTIPLY_ADD"
    h_add3.inputs[1].default_value = 0.16
    nt.links.new(noise_grain.outputs["Fac"], h_add3.inputs[0])
    nt.links.new(h_add2.outputs["Value"], h_add3.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.032

    rough_ramp = nt.nodes.new("ShaderNodeMapRange")
    rough_ramp.inputs["From Min"].default_value = 0.2
    rough_ramp.inputs["From Max"].default_value = 0.8
    rough_ramp.inputs["To Min"].default_value = max(0.78, rough_base - 0.06)
    rough_ramp.inputs["To Max"].default_value = min(0.99, rough_base + 0.05)

    set_bsdf(bsdf, "Specular IOR Level", 0.13)

    nt.links.new(geom.outputs["Position"], map_macro.inputs["Vector"])
    nt.links.new(map_macro.outputs["Vector"], noise_macro.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], vor_clast.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], noise_meso.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], map_chisel.inputs["Vector"])
    nt.links.new(map_chisel.outputs["Vector"], vor_chisel.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], noise_grain.inputs["Vector"])

    nt.links.new(mix_curv.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise_meso.outputs["Fac"], rough_ramp.inputs["Value"])
    nt.links.new(rough_ramp.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(h_add3.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def build_palette_materials(bpy_mod) -> dict:
    """Create and cache tactile procedural materials inside the active Blender scene."""
    mats = {}

    def get_or_new(name: str):
        if name in bpy_mod.data.materials:
            return bpy_mod.data.materials[name]
        m = bpy_mod.data.materials.new(name=name)
        m.use_nodes = True
        return m

    # 1. Carved Volcanic Tuff (Interior walls/vaults/piers)
    tuff = get_or_new("MAT_VolcanicTuff_Interior")
    _build_multiscale_tuff(
        tuff.node_tree,
        col_deep="#3E3328",
        col_mid="#7F6952",
        col_high="#B59D80",
        macro_scale=0.80,
        clast_scale=7.5,
        chisel_scale=24.0,
        grain_scale=68.0,
        bump_strength=0.68,
        rough_base=0.93,
    )
    mats["tuff_interior"] = tuff

    # 1b. Worn Subterranean Floor Tuff
    tuff_floor = get_or_new("MAT_VolcanicTuff_Floor")
    _build_multiscale_tuff(
        tuff_floor.node_tree,
        col_deep="#483B30",
        col_mid="#85705A",
        col_high="#B29C83",
        macro_scale=0.65,
        clast_scale=9.5,
        chisel_scale=16.0,
        grain_scale=72.0,
        bump_strength=0.36,
        rough_base=0.89,
    )
    mats["tuff_floor"] = tuff_floor

    # 1c. Deep Soot-Blackened Lamp Niche Stone (absorbs intense nearby point-lamp glare without blowing out white!)
    tuff_soot = get_or_new("MAT_VolcanicTuff_Soot")
    _build_multiscale_tuff(
        tuff_soot.node_tree,
        col_deep="#0E0C0B",
        col_mid="#1F1915",
        col_high="#382D24",
        macro_scale=1.5,
        clast_scale=12.0,
        chisel_scale=28.0,
        grain_scale=75.0,
        bump_strength=0.55,
        rough_base=0.98,
    )
    mats["tuff_soot"] = tuff_soot

    # 2. Sunlit Surface Cappadocian Tuff
    surf = get_or_new("MAT_SurfaceTuff_Sand")
    _build_multiscale_tuff(
        surf.node_tree,
        col_deep="#84705B",
        col_mid="#B8A186",
        col_high="#E2CFB6",
        macro_scale=0.55,
        clast_scale=5.5,
        chisel_scale=14.0,
        grain_scale=52.0,
        bump_strength=0.45,
        rough_base=0.93,
    )
    mats["tuff_surface"] = surf

    # 2b. Darker Basaltic Fairy-Chimney Caprock
    caprock = get_or_new("MAT_BasaltCaprock")
    _build_multiscale_tuff(
        caprock.node_tree,
        col_deep="#38312C",
        col_mid="#5B4F45",
        col_high="#7E6E60",
        macro_scale=0.9,
        clast_scale=8.5,
        chisel_scale=18.0,
        grain_scale=60.0,
        bump_strength=0.55,
        rough_base=0.91,
    )
    mats["basalt_cap"] = caprock

    # 2c. Cappadocian Cut-Stone Village Masonry
    masonry = get_or_new("MAT_CappadocianMasonry")
    mnt = masonry.node_tree
    mnt.nodes.clear()
    m_out = mnt.nodes.new("ShaderNodeOutputMaterial")
    m_bsdf = mnt.nodes.new("ShaderNodeBsdfPrincipled")
    m_geom = mnt.nodes.new("ShaderNodeNewGeometry")
    m_brick = mnt.nodes.new("ShaderNodeTexBrick")
    m_brick.offset = 0.5
    m_brick.inputs["Scale"].default_value = 3.2
    m_brick.inputs["Mortar Size"].default_value = 0.025
    m_brick.inputs["Mortar Smooth"].default_value = 0.25
    m_brick.inputs["Color1"].default_value = srgb_to_linear("#CFB99D")
    m_brick.inputs["Color2"].default_value = srgb_to_linear("#B39B7F")
    m_brick.inputs["Mortar"].default_value = srgb_to_linear("#72614F")
    m_bump = mnt.nodes.new("ShaderNodeBump")
    m_bump.inputs["Strength"].default_value = 0.30
    m_bump.inputs["Distance"].default_value = 0.02
    set_bsdf(m_bsdf, "Roughness", 0.90)
    set_bsdf(m_bsdf, "Specular IOR Level", 0.15)
    mnt.links.new(m_geom.outputs["Position"], m_brick.inputs["Vector"])
    mnt.links.new(m_brick.outputs["Color"], m_bsdf.inputs["Base Color"])
    mnt.links.new(m_brick.outputs["Fac"], m_bump.inputs["Height"])
    mnt.links.new(m_bump.outputs["Normal"], m_bsdf.inputs["Normal"])
    mnt.links.new(m_bsdf.outputs["BSDF"], m_out.inputs["Surface"])
    mats["village_masonry"] = masonry

    # 3. Cutaway Section Solid Rock Mass (Stratified Museum Geological Earth Slice)
    sec = get_or_new("MAT_CutawayRockSection")
    cnt = sec.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    c_bsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    c_geom = cnt.nodes.new("ShaderNodeNewGeometry")
    c_map = cnt.nodes.new("ShaderNodeMapping")
    c_map.inputs["Scale"].default_value = (0.14, 0.14, 0.42)
    c_wave = cnt.nodes.new("ShaderNodeTexWave")
    c_wave.wave_type = "BANDS"
    c_wave.bands_direction = "Z"
    c_wave.inputs["Scale"].default_value = 0.85
    c_wave.inputs["Distortion"].default_value = 3.2
    c_wave.inputs["Detail"].default_value = 3.0
    c_noise = cnt.nodes.new("ShaderNodeTexNoise")
    c_noise.inputs["Scale"].default_value = 1.1
    c_noise.inputs["Detail"].default_value = 4.0
    c_mix = cnt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "FLOAT"
    c_mix.inputs["Factor"].default_value = 0.42
    cnt.links.new(c_noise.outputs["Fac"], c_mix.inputs[2])
    cnt.links.new(c_wave.outputs["Fac"], c_mix.inputs[3])
    c_ramp = cnt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.18
    c_ramp.color_ramp.elements[0].color = srgb_to_linear("#222528")
    c_mid = c_ramp.color_ramp.elements.new(0.55)
    c_mid.color = srgb_to_linear("#38312B")
    c_ramp.color_ramp.elements[-1].position = 0.88
    c_ramp.color_ramp.elements[-1].color = srgb_to_linear("#52463C")
    c_bump = cnt.nodes.new("ShaderNodeBump")
    c_bump.inputs["Strength"].default_value = 0.22
    c_bump.inputs["Distance"].default_value = 0.03
    set_bsdf(c_bsdf, "Roughness", 0.95)
    set_bsdf(c_bsdf, "Specular IOR Level", 0.08)
    cnt.links.new(c_geom.outputs["Position"], c_map.inputs["Vector"])
    cnt.links.new(c_map.outputs["Vector"], c_wave.inputs["Vector"])
    cnt.links.new(c_geom.outputs["Position"], c_noise.inputs["Vector"])
    cnt.links.new(c_mix.outputs[0], c_ramp.inputs["Fac"])
    cnt.links.new(c_ramp.outputs["Color"], c_bsdf.inputs["Base Color"])
    cnt.links.new(c_mix.outputs[0], c_bump.inputs["Height"])
    cnt.links.new(c_bump.outputs["Normal"], c_bsdf.inputs["Normal"])
    cnt.links.new(c_bsdf.outputs["BSDF"], c_out.inputs["Surface"])
    mats["cutaway_section"] = sec

    # 4. Rolling Stone Door (Dense dressed grey-ochre volcanic millstone)
    door = get_or_new("MAT_RollingStoneDoor")
    _build_multiscale_tuff(
        door.node_tree,
        col_deep="#3E3A36",
        col_mid="#70685F",
        col_high="#A39687",
        macro_scale=1.1,
        clast_scale=12.0,
        chisel_scale=32.0,
        grain_scale=80.0,
        bump_strength=0.62,
        rough_base=0.88,
    )
    mats["stone_door"] = door

    # 5. Wheel-Thrown Terracotta Storage Vessels
    terra = get_or_new("MAT_Terracotta")
    tnt = terra.node_tree
    tnt.nodes.clear()
    t_out = tnt.nodes.new("ShaderNodeOutputMaterial")
    t_bsdf = tnt.nodes.new("ShaderNodeBsdfPrincipled")
    t_tc = tnt.nodes.new("ShaderNodeTexCoord")
    t_wave = tnt.nodes.new("ShaderNodeTexWave")
    t_wave.wave_type = "BANDS"
    t_wave.bands_direction = "Z"
    t_wave.inputs["Scale"].default_value = 22.0
    t_wave.inputs["Distortion"].default_value = 1.4
    t_noise = tnt.nodes.new("ShaderNodeTexNoise")
    t_noise.inputs["Scale"].default_value = 7.5
    t_noise.inputs["Detail"].default_value = 4.0
    t_ramp = tnt.nodes.new("ShaderNodeValToRGB")
    t_ramp.color_ramp.elements[0].position = 0.24
    t_ramp.color_ramp.elements[0].color = srgb_to_linear("#78432A")
    t_mid = t_ramp.color_ramp.elements.new(0.62)
    t_mid.color = srgb_to_linear("#A56542")
    t_ramp.color_ramp.elements[-1].position = 0.88
    t_ramp.color_ramp.elements[-1].color = srgb_to_linear("#C48C6B")
    t_bump = tnt.nodes.new("ShaderNodeBump")
    t_bump.inputs["Strength"].default_value = 0.24
    t_bump.inputs["Distance"].default_value = 0.008
    set_bsdf(t_bsdf, "Roughness", 0.82)
    set_bsdf(t_bsdf, "Specular IOR Level", 0.18)
    tnt.links.new(t_tc.outputs["Object"], t_wave.inputs["Vector"])
    tnt.links.new(t_tc.outputs["Object"], t_noise.inputs["Vector"])
    tnt.links.new(t_noise.outputs["Fac"], t_ramp.inputs["Fac"])
    tnt.links.new(t_ramp.outputs["Color"], t_bsdf.inputs["Base Color"])
    tnt.links.new(t_wave.outputs["Fac"], t_bump.inputs["Height"])
    tnt.links.new(t_bump.outputs["Normal"], t_bsdf.inputs["Normal"])
    tnt.links.new(t_bsdf.outputs["BSDF"], t_out.inputs["Surface"])
    mats["terracotta"] = terra

    # 6. Homespun Woven Textile Helper
    def make_woven_cloth(name: str, col_dark: str, col_light: str, weave_scale: float = 65.0):
        m = get_or_new(name)
        wnt = m.node_tree
        wnt.nodes.clear()
        w_out = wnt.nodes.new("ShaderNodeOutputMaterial")
        w_bsdf = wnt.nodes.new("ShaderNodeBsdfPrincipled")
        w_tc = wnt.nodes.new("ShaderNodeTexCoord")
        w_geom = wnt.nodes.new("ShaderNodeNewGeometry")
        w_noise = wnt.nodes.new("ShaderNodeTexNoise")
        w_noise.inputs["Scale"].default_value = 5.5
        w_noise.inputs["Detail"].default_value = 4.0
        w_weave = wnt.nodes.new("ShaderNodeTexChecker")
        w_weave.inputs["Scale"].default_value = weave_scale
        w_mix_c = wnt.nodes.new("ShaderNodeMix")
        w_mix_c.data_type = "FLOAT"
        w_mix_c.inputs["Factor"].default_value = 0.35
        wnt.links.new(w_noise.outputs["Fac"], w_mix_c.inputs[2])
        wnt.links.new(w_geom.outputs["Pointiness"], w_mix_c.inputs[3])
        w_ramp = wnt.nodes.new("ShaderNodeValToRGB")
        w_ramp.color_ramp.elements[0].position = 0.30
        w_ramp.color_ramp.elements[0].color = srgb_to_linear(col_dark)
        w_ramp.color_ramp.elements[1].position = 0.72
        w_ramp.color_ramp.elements[1].color = srgb_to_linear(col_light)
        w_bump = wnt.nodes.new("ShaderNodeBump")
        w_bump.inputs["Strength"].default_value = 0.18
        w_bump.inputs["Distance"].default_value = 0.004
        set_bsdf(w_bsdf, "Roughness", 0.94)
        set_bsdf(w_bsdf, "Specular IOR Level", 0.10)
        set_bsdf(w_bsdf, "Sheen Weight", 0.38)
        set_bsdf(w_bsdf, "Sheen Roughness", 0.62)
        wnt.links.new(w_geom.outputs["Position"], w_noise.inputs["Vector"])
        wnt.links.new(w_geom.outputs["Position"], w_weave.inputs["Vector"])
        wnt.links.new(w_mix_c.outputs[0], w_ramp.inputs["Fac"])
        wnt.links.new(w_ramp.outputs["Color"], w_bsdf.inputs["Base Color"])
        wnt.links.new(w_weave.outputs["Fac"], w_bump.inputs["Height"])
        wnt.links.new(w_bump.outputs["Normal"], w_bsdf.inputs["Normal"])
        wnt.links.new(w_bsdf.outputs["BSDF"], w_out.inputs["Surface"])
        return m

    mats["garment_wool"] = make_woven_cloth("MAT_GarmentWool", "#5E4C3B", "#8F7860", weave_scale=78.0)
    mats["garment_cloak"] = make_woven_cloth("MAT_GarmentCloak", "#2C2622", "#4E433A", weave_scale=62.0)
    mats["garment_linen"] = make_woven_cloth("MAT_GarmentLinen", "#8A7A66", "#B5A38C", weave_scale=88.0)
    mats["basket_reed"] = make_woven_cloth("MAT_WovenReed", "#5C4328", "#94734B", weave_scale=28.0)

    def make_simple(name: str, hex_col: str, roughness: float = 0.85, emission_hex: str | None = None, emission_str: float = 0.0):
        m = get_or_new(name)
        bs = m.node_tree.nodes.get("Principled BSDF")
        set_bsdf(bs, "Base Color", srgb_to_linear(hex_col))
        set_bsdf(bs, "Roughness", roughness)
        set_bsdf(bs, "Specular IOR Level", 0.16)
        if emission_hex and emission_str > 0.0:
            set_bsdf(bs, "Emission Color", srgb_to_linear(emission_hex))
            set_bsdf(bs, "Emission Strength", emission_str)
        return m

    mats["aged_wood"] = make_simple("MAT_AgedTimber", "#4A3728", roughness=0.88)
    mats["leather_dark"] = make_simple("MAT_AgedLeather", "#33241B", roughness=0.76)
    mats["skin_shadowed"] = make_simple("MAT_SimplifiedSkin", "#8B6C55", roughness=0.80)
    mats["scrub_foliage"] = make_simple("MAT_MediterraneanScrub", "#585E45", roughness=0.92)
    mats["lamp_flame"] = make_simple("MAT_LampAmber", "#F4B462", roughness=0.35, emission_hex="#EA9E44", emission_str=9.5)
    mats["archival_teal"] = make_simple("MAT_ArchivalTeal", "#659F9C", roughness=0.40, emission_hex="#659F9C", emission_str=3.4)
    mats["water_deep"] = make_simple("MAT_DeepWater", "#24474B", roughness=0.14, emission_hex="#559094", emission_str=1.2)
    mats["parcel_paper"] = make_simple("MAT_ParcelKraft", "#BFA47E", roughness=0.88)
    mats["chicken_feather"] = make_simple("MAT_ChickenFeather", "#D4C4AE", roughness=0.90)
    return mats
