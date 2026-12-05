"""Optimized V3 Blender 4.2 shader library: fast 2-input Bump, multi-mineral non-uniform Cappadocian tuff, non-striped geology."""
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
    col_ash: str,
    col_high: str,
    macro_scale: float = 0.72,
    clast_scale: float = 16.0,
    chisel_scale: float = 12.5,
    bump_strength: float = 0.68,
    rough_base: float = 0.92,
    basal_darken: float = 0.0,
) -> None:
    """Fast physically plausible Cappadocian pyroclastic tuff (V4 anti-mottling calibration):
    - Cohesive dusty volcanic stone albedo (subtle multi-meter mineral drift + fine lithic/pumice flecks + Pointiness edge wear;
      avoids blotchy high-contrast medium-scale noise spots).
    - Crisp localized surface relief: directional adze/pickaxe tool grooves + fractured tuff micro-crags in Bump & Roughness.
    - Optional basal floor-junction contact darkening (z < 0.48m) at zero raytracing cost.
    """
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # 1. Broad multi-meter mineral & moisture drift (gentle shift between warm ochre and cool volcanic ash)
    map_macro = nt.nodes.new("ShaderNodeMapping")
    map_macro.inputs["Scale"].default_value = (macro_scale * 0.75, macro_scale * 0.70, macro_scale * 0.95)
    noise_mineral = nt.nodes.new("ShaderNodeTexNoise")
    noise_mineral.inputs["Scale"].default_value = 0.85
    noise_mineral.inputs["Detail"].default_value = 2.5
    noise_mineral.inputs["Roughness"].default_value = 0.52
    noise_mineral.inputs["Distortion"].default_value = 0.35

    # 2. Meso rock fracture relief (primarily drives Bump & Roughness, with only subtle 14% albedo modulation!)
    noise_meso = nt.nodes.new("ShaderNodeTexNoise")
    noise_meso.inputs["Scale"].default_value = 3.2
    noise_meso.inputs["Detail"].default_value = 4.5
    noise_meso.inputs["Roughness"].default_value = 0.68

    # 3. Fine volcanic pumice / lithic mineral flecks (connected ONLY to Base Color — realistic close-up grain without blotches)
    vor_clast = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_clast.feature = "F1"
    vor_clast.inputs["Scale"].default_value = clast_scale
    vor_clast.inputs["Randomness"].default_value = 0.95

    # 4. Localized directional adze/pickaxe excavation tool marks + crisp micro-stone grain
    map_chisel = nt.nodes.new("ShaderNodeMapping")
    map_chisel.inputs["Rotation"].default_value = (0.52, -0.38, 0.58)
    map_chisel.inputs["Scale"].default_value = (1.0, 3.8, 1.15)
    noise_chisel = nt.nodes.new("ShaderNodeTexNoise")
    noise_chisel.inputs["Scale"].default_value = chisel_scale * 1.65
    noise_chisel.inputs["Detail"].default_value = 5.0
    noise_chisel.inputs["Roughness"].default_value = 0.76
    noise_chisel.inputs["Distortion"].default_value = 0.28

    # Cohesive stone albedo: Pointiness edge highlights + subtle fine clast flecks + restrained meso tone
    mix_f1 = nt.nodes.new("ShaderNodeMix")
    mix_f1.data_type = "FLOAT"
    mix_f1.inputs["Factor"].default_value = 0.22
    nt.links.new(noise_meso.outputs["Fac"], mix_f1.inputs[2])
    nt.links.new(vor_clast.outputs["Distance"], mix_f1.inputs[3])

    mix_curv = nt.nodes.new("ShaderNodeMix")
    mix_curv.data_type = "FLOAT"
    mix_curv.inputs["Factor"].default_value = 0.62
    nt.links.new(mix_f1.outputs[0], mix_curv.inputs[2])
    nt.links.new(geom.outputs["Pointiness"], mix_curv.inputs[3])

    ramp_warm = nt.nodes.new("ShaderNodeValToRGB")
    el_w = ramp_warm.color_ramp.elements
    el_w[0].position = 0.16
    el_w[0].color = srgb_to_linear(col_deep)
    m_w = el_w.new(0.50)
    m_w.color = srgb_to_linear(col_mid)
    el_w[-1].position = 0.86
    el_w[-1].color = srgb_to_linear(col_high)

    mix_ash = nt.nodes.new("ShaderNodeMix")
    mix_ash.data_type = "RGBA"
    mix_ash.blend_type = "MIX"
    ash_mask = nt.nodes.new("ShaderNodeMapRange")
    ash_mask.inputs["From Min"].default_value = 0.36
    ash_mask.inputs["From Max"].default_value = 0.78
    ash_mask.inputs["To Min"].default_value = 0.0
    ash_mask.inputs["To Max"].default_value = 0.46
    nt.links.new(noise_mineral.outputs["Fac"], ash_mask.inputs["Value"])
    nt.links.new(ash_mask.outputs["Result"], mix_ash.inputs["Factor"])
    nt.links.new(ramp_warm.outputs["Color"], mix_ash.inputs[6])
    mix_ash.inputs[7].default_value = srgb_to_linear(col_ash)

    final_col_out = mix_ash.outputs[2]

    if basal_darken > 0.01:
        sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep_xyz.inputs["Vector"])
        z_ao = nt.nodes.new("ShaderNodeMapRange")
        z_ao.inputs["From Min"].default_value = -0.04
        z_ao.inputs["From Max"].default_value = 0.48
        z_ao.inputs["To Min"].default_value = 1.0 - basal_darken
        z_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(sep_xyz.outputs["Z"], z_ao.inputs["Value"])

        mul_col = nt.nodes.new("ShaderNodeMix")
        mul_col.data_type = "RGBA"
        mul_col.blend_type = "MULTIPLY"
        mul_col.inputs["Factor"].default_value = 1.0
        nt.links.new(final_col_out, mul_col.inputs[6])
        nt.links.new(z_ao.outputs["Result"], mul_col.inputs[7])
        final_col_out = mul_col.outputs[2]

    # Fast 2-Noise Bump (localized directional chisel scoring + fractured stone relief)
    h_mix = nt.nodes.new("ShaderNodeMath")
    h_mix.operation = "MULTIPLY_ADD"
    h_mix.inputs[1].default_value = 0.52
    nt.links.new(noise_chisel.outputs["Fac"], h_mix.inputs[0])
    nt.links.new(noise_meso.outputs["Fac"], h_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.024

    rough_ramp = nt.nodes.new("ShaderNodeMapRange")
    rough_ramp.inputs["From Min"].default_value = 0.22
    rough_ramp.inputs["From Max"].default_value = 0.80
    rough_ramp.inputs["To Min"].default_value = max(0.76, rough_base - 0.08)
    rough_ramp.inputs["To Max"].default_value = min(0.99, rough_base + 0.05)

    set_bsdf(bsdf, "Specular IOR Level", 0.14)

    nt.links.new(geom.outputs["Position"], map_macro.inputs["Vector"])
    nt.links.new(map_macro.outputs["Vector"], noise_mineral.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], noise_meso.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], vor_clast.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], map_chisel.inputs["Vector"])
    nt.links.new(map_chisel.outputs["Vector"], noise_chisel.inputs["Vector"])

    nt.links.new(mix_curv.outputs[0], ramp_warm.inputs["Fac"])
    nt.links.new(final_col_out, bsdf.inputs["Base Color"])
    nt.links.new(h_mix.outputs["Value"], rough_ramp.inputs["Value"])
    nt.links.new(rough_ramp.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(h_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def build_palette_materials(bpy_mod) -> dict:
    """Create and cache tactile V4 procedural materials inside the active Blender scene."""
    mats = {}

    def get_or_new(name: str):
        if name in bpy_mod.data.materials:
            return bpy_mod.data.materials[name]
        m = bpy_mod.data.materials.new(name=name)
        m.use_nodes = True
        return m

    # 1. Carved Volcanic Tuff (Cohesive dusty Cappadocian tuff: restrained tonal range + sharp Pointiness edges & chisel relief)
    tuff = get_or_new("MAT_VolcanicTuff_Interior")
    _build_multiscale_tuff(
        tuff.node_tree,
        col_deep="#4E4237",
        col_mid="#7D6B58",
        col_ash="#878178",
        col_high="#B5A692",
        macro_scale=0.55,
        clast_scale=18.5,
        chisel_scale=13.5,
        bump_strength=0.72,
        rough_base=0.92,
        basal_darken=0.34,
    )
    mats["tuff_interior"] = tuff

    # 1b. Worn Subterranean Dust & Compacted Ash Floor Tuff (smoothly worn, cooler dusty taupe without dark blotches)
    tuff_floor = get_or_new("MAT_VolcanicTuff_Floor")
    _build_multiscale_tuff(
        tuff_floor.node_tree,
        col_deep="#433B33",
        col_mid="#665A4E",
        col_ash="#736D66",
        col_high="#948777",
        macro_scale=0.48,
        clast_scale=22.0,
        chisel_scale=9.5,
        bump_strength=0.32,
        rough_base=0.91,
        basal_darken=0.0,
    )
    mats["tuff_floor"] = tuff_floor

    # 1c. Deep Soot-Blackened Lamp Niche & Plume Stone
    tuff_soot = get_or_new("MAT_VolcanicTuff_Soot")
    _build_multiscale_tuff(
        tuff_soot.node_tree,
        col_deep="#0D0B0A",
        col_mid="#1A1613",
        col_ash="#231F1C",
        col_high="#2F2721",
        macro_scale=1.2,
        clast_scale=20.0,
        chisel_scale=16.0,
        bump_strength=0.44,
        rough_base=0.98,
    )
    mats["tuff_soot"] = tuff_soot

    # 2. Sunlit Surface Cappadocian Limestone / Tuff
    surf = get_or_new("MAT_SurfaceTuff_Sand")
    _build_multiscale_tuff(
        surf.node_tree,
        col_deep="#8A7762",
        col_mid="#BAA489",
        col_ash="#C5BFB3",
        col_high="#E2D4BF",
        macro_scale=0.46,
        clast_scale=14.0,
        chisel_scale=8.5,
        bump_strength=0.42,
        rough_base=0.92,
    )
    mats["tuff_surface"] = surf

    # 2b. Darker Basaltic Ignimbrite Caprock
    caprock = get_or_new("MAT_BasaltCaprock")
    _build_multiscale_tuff(
        caprock.node_tree,
        col_deep="#36302C",
        col_mid="#554B43",
        col_ash="#605D59",
        col_high="#7A6E63",
        macro_scale=0.80,
        clast_scale=16.0,
        chisel_scale=12.0,
        bump_strength=0.52,
        rough_base=0.90,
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
    m_brick.inputs["Scale"].default_value = 3.4
    m_brick.inputs["Mortar Size"].default_value = 0.024
    m_brick.inputs["Mortar Smooth"].default_value = 0.25
    m_brick.inputs["Color1"].default_value = srgb_to_linear("#D6C3A8")
    m_brick.inputs["Color2"].default_value = srgb_to_linear("#B59E82")
    m_brick.inputs["Mortar"].default_value = srgb_to_linear("#6E5E4D")
    m_bump = mnt.nodes.new("ShaderNodeBump")
    m_bump.inputs["Strength"].default_value = 0.28
    m_bump.inputs["Distance"].default_value = 0.02
    set_bsdf(m_bsdf, "Roughness", 0.89)
    set_bsdf(m_bsdf, "Specular IOR Level", 0.15)
    mnt.links.new(m_geom.outputs["Position"], m_brick.inputs["Vector"])
    mnt.links.new(m_brick.outputs["Color"], m_bsdf.inputs["Base Color"])
    mnt.links.new(m_brick.outputs["Fac"], m_bump.inputs["Height"])
    mnt.links.new(m_bump.outputs["Normal"], m_bsdf.inputs["Normal"])
    mnt.links.new(m_bsdf.outputs["BSDF"], m_out.inputs["Surface"])
    mats["village_masonry"] = masonry

    # 3. Cutaway Section Solid Geological Mass (Irregular Fractured Pyroclastic Bedrock — ZERO horizontal stripes!)
    sec = get_or_new("MAT_CutawayRockSection")
    cnt = sec.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    c_bsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    c_geom = cnt.nodes.new("ShaderNodeNewGeometry")
    c_sep = cnt.nodes.new("ShaderNodeSeparateXYZ")

    c_map = cnt.nodes.new("ShaderNodeMapping")
    c_map.inputs["Rotation"].default_value = (0.15, 0.22, -0.11)
    c_map.inputs["Scale"].default_value = (0.24, 0.28, 0.30)

    c_noise_macro = cnt.nodes.new("ShaderNodeTexNoise")
    c_noise_macro.inputs["Scale"].default_value = 1.45
    c_noise_macro.inputs["Detail"].default_value = 4.5
    c_noise_macro.inputs["Roughness"].default_value = 0.68
    c_noise_macro.inputs["Distortion"].default_value = 1.55

    # Meso rock fracture grain so the sliced geological face reads as rough-cut stone rather than smooth clay!
    c_noise_meso = cnt.nodes.new("ShaderNodeTexNoise")
    c_noise_meso.inputs["Scale"].default_value = 2.4
    c_noise_meso.inputs["Detail"].default_value = 5.0
    c_noise_meso.inputs["Roughness"].default_value = 0.72

    c_vor = cnt.nodes.new("ShaderNodeTexVoronoi")
    c_vor.feature = "F1"
    c_vor.inputs["Scale"].default_value = 1.85
    c_vor.inputs["Randomness"].default_value = 0.96

    c_depth = cnt.nodes.new("ShaderNodeMapRange")
    c_depth.inputs["From Min"].default_value = -13.5
    c_depth.inputs["From Max"].default_value = 6.2
    c_depth.inputs["To Min"].default_value = 0.08
    c_depth.inputs["To Max"].default_value = 0.80

    c_mix1 = cnt.nodes.new("ShaderNodeMix")
    c_mix1.data_type = "FLOAT"
    c_mix1.inputs["Factor"].default_value = 0.54
    cnt.links.new(c_depth.outputs["Result"], c_mix1.inputs[2])
    cnt.links.new(c_noise_macro.outputs["Fac"], c_mix1.inputs[3])

    c_mix2 = cnt.nodes.new("ShaderNodeMix")
    c_mix2.data_type = "FLOAT"
    c_mix2.inputs["Factor"].default_value = 0.28
    cnt.links.new(c_mix1.outputs[0], c_mix2.inputs[2])
    cnt.links.new(c_vor.outputs["Distance"], c_mix2.inputs[3])

    c_mix3 = cnt.nodes.new("ShaderNodeMix")
    c_mix3.data_type = "FLOAT"
    c_mix3.inputs["Factor"].default_value = 0.24
    cnt.links.new(c_mix2.outputs[0], c_mix3.inputs[2])
    cnt.links.new(c_noise_meso.outputs["Fac"], c_mix3.inputs[3])

    c_ramp = cnt.nodes.new("ShaderNodeValToRGB")
    cel = c_ramp.color_ramp.elements
    cel[0].position = 0.18
    cel[0].color = srgb_to_linear("#16191D")
    cm1 = cel.new(0.45)
    cm1.color = srgb_to_linear("#292725")
    cm2 = cel.new(0.68)
    cm2.color = srgb_to_linear("#433B34")
    cel[-1].position = 0.88
    cel[-1].color = srgb_to_linear("#655748")

    c_hadd = cnt.nodes.new("ShaderNodeMath")
    c_hadd.operation = "MULTIPLY_ADD"
    c_hadd.inputs[1].default_value = 0.45
    cnt.links.new(c_noise_meso.outputs["Fac"], c_hadd.inputs[0])
    cnt.links.new(c_noise_macro.outputs["Fac"], c_hadd.inputs[2])

    c_bump = cnt.nodes.new("ShaderNodeBump")
    c_bump.inputs["Strength"].default_value = 0.52
    c_bump.inputs["Distance"].default_value = 0.045
    set_bsdf(c_bsdf, "Roughness", 0.95)
    set_bsdf(c_bsdf, "Specular IOR Level", 0.08)

    cnt.links.new(c_geom.outputs["Position"], c_sep.inputs["Vector"])
    cnt.links.new(c_sep.outputs["Z"], c_depth.inputs["Value"])
    cnt.links.new(c_geom.outputs["Position"], c_map.inputs["Vector"])
    cnt.links.new(c_map.outputs["Vector"], c_noise_macro.inputs["Vector"])
    cnt.links.new(c_geom.outputs["Position"], c_noise_meso.inputs["Vector"])
    cnt.links.new(c_map.outputs["Vector"], c_vor.inputs["Vector"])
    cnt.links.new(c_mix3.outputs[0], c_ramp.inputs["Fac"])
    cnt.links.new(c_ramp.outputs["Color"], c_bsdf.inputs["Base Color"])
    cnt.links.new(c_hadd.outputs["Value"], c_bump.inputs["Height"])
    cnt.links.new(c_bump.outputs["Normal"], c_bsdf.inputs["Normal"])
    cnt.links.new(c_bsdf.outputs["BSDF"], c_out.inputs["Surface"])
    mats["cutaway_section"] = sec

    # 3a. Feathered Soft Contact-Shadow Decal (radial quadratic falloff to 100% transparent edge — zero hard circle rim!)
    sh_mat = get_or_new("MAT_SoftContactShadow")
    sh_nt = sh_mat.node_tree
    sh_nt.nodes.clear()
    sh_out = sh_nt.nodes.new("ShaderNodeOutputMaterial")
    sh_mix = sh_nt.nodes.new("ShaderNodeMixShader")
    sh_transp = sh_nt.nodes.new("ShaderNodeBsdfTransparent")
    sh_diff = sh_nt.nodes.new("ShaderNodeBsdfDiffuse")
    sh_diff.inputs["Color"].default_value = srgb_to_linear("#0D0B09")
    sh_tc = sh_nt.nodes.new("ShaderNodeTexCoord")
    sh_grad = sh_nt.nodes.new("ShaderNodeTexGradient")
    sh_grad.gradient_type = "QUADRATIC_SPHERE"
    sh_rng = sh_nt.nodes.new("ShaderNodeMapRange")
    sh_rng.inputs["From Min"].default_value = 0.05
    sh_rng.inputs["From Max"].default_value = 0.78
    sh_rng.inputs["To Min"].default_value = 0.0
    sh_rng.inputs["To Max"].default_value = 0.72
    sh_nt.links.new(sh_tc.outputs["Object"], sh_grad.inputs["Vector"])
    sh_nt.links.new(sh_grad.outputs["Fac"], sh_rng.inputs["Value"])
    sh_nt.links.new(sh_rng.outputs["Result"], sh_mix.inputs["Fac"])
    sh_nt.links.new(sh_transp.outputs["BSDF"], sh_mix.inputs[1])
    sh_nt.links.new(sh_diff.outputs["BSDF"], sh_mix.inputs[2])
    sh_nt.links.new(sh_mix.outputs["Shader"], sh_out.inputs["Surface"])
    mats["soft_shadow"] = sh_mat

    # 3b. Atmospheric Horizon Sky Backdrops (Museum Twilight vs. Documentary Daylight for Thumbnail A!)
    def make_sky_backdrop(name: str, low_hex: str, mid_hex: str, high_hex: str, z_min: float, z_max: float, emit_str: float):
        m = get_or_new(name)
        snt = m.node_tree
        snt.nodes.clear()
        s_out = snt.nodes.new("ShaderNodeOutputMaterial")
        s_emit = snt.nodes.new("ShaderNodeEmission")
        s_geom = snt.nodes.new("ShaderNodeNewGeometry")
        s_sep = snt.nodes.new("ShaderNodeSeparateXYZ")
        s_rng = snt.nodes.new("ShaderNodeMapRange")
        s_rng.inputs["From Min"].default_value = z_min
        s_rng.inputs["From Max"].default_value = z_max
        s_ramp = snt.nodes.new("ShaderNodeValToRGB")
        sel = s_ramp.color_ramp.elements
        sel[0].position = 0.0
        sel[0].color = srgb_to_linear(low_hex)
        sm = sel.new(0.45)
        sm.color = srgb_to_linear(mid_hex)
        sel[-1].position = 1.0
        sel[-1].color = srgb_to_linear(high_hex)
        s_emit.inputs["Strength"].default_value = emit_str
        snt.links.new(s_geom.outputs["Position"], s_sep.inputs["Vector"])
        snt.links.new(s_sep.outputs["Z"], s_rng.inputs["Value"])
        snt.links.new(s_rng.outputs["Result"], s_ramp.inputs["Fac"])
        snt.links.new(s_ramp.outputs["Color"], s_emit.inputs["Color"])
        snt.links.new(s_emit.outputs["Emission"], s_out.inputs["Surface"])
        return m

    mats["sky_museum"] = make_sky_backdrop(
        "MAT_SkyMuseum", "#4A463E", "#2C353D", "#191F24", z_min=6.0, z_max=13.5, emit_str=0.85
    )
    mats["sky_daylight"] = make_sky_backdrop(
        "MAT_SkyDaylight", "#E3C89E", "#8FB0C6", "#4D7393", z_min=6.0, z_max=13.2, emit_str=1.35
    )

    # 4. Rolling Stone Door (Cool dressed grey-basalt / dense ash millstone with crisp chisel marks & pale bevel dust!)
    door = get_or_new("MAT_RollingStoneDoor")
    _build_multiscale_tuff(
        door.node_tree,
        col_deep="#3A3633",
        col_mid="#5D5852",
        col_ash="#74706A",
        col_high="#A69D92",
        macro_scale=0.85,
        clast_scale=19.0,
        chisel_scale=16.5,
        bump_strength=0.78,
        rough_base=0.87,
        basal_darken=0.18,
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
    t_noise.inputs["Detail"].default_value = 3.5
    t_ramp = tnt.nodes.new("ShaderNodeValToRGB")
    t_ramp.color_ramp.elements[0].position = 0.24
    t_ramp.color_ramp.elements[0].color = srgb_to_linear("#6E3C25")
    t_mid = t_ramp.color_ramp.elements.new(0.60)
    t_mid.color = srgb_to_linear("#9E5E3C")
    t_ramp.color_ramp.elements[-1].position = 0.88
    t_ramp.color_ramp.elements[-1].color = srgb_to_linear("#C28A68")
    t_bump = tnt.nodes.new("ShaderNodeBump")
    t_bump.inputs["Strength"].default_value = 0.24
    t_bump.inputs["Distance"].default_value = 0.008
    set_bsdf(t_bsdf, "Roughness", 0.80)
    set_bsdf(t_bsdf, "Specular IOR Level", 0.18)
    tnt.links.new(t_tc.outputs["Object"], t_wave.inputs["Vector"])
    tnt.links.new(t_tc.outputs["Object"], t_noise.inputs["Vector"])
    tnt.links.new(t_noise.outputs["Fac"], t_ramp.inputs["Fac"])
    tnt.links.new(t_ramp.outputs["Color"], t_bsdf.inputs["Base Color"])
    tnt.links.new(t_wave.outputs["Fac"], t_bump.inputs["Height"])
    tnt.links.new(t_bump.outputs["Normal"], t_bsdf.inputs["Normal"])
    tnt.links.new(t_bsdf.outputs["BSDF"], t_out.inputs["Surface"])
    mats["terracotta"] = terra

    # 6. Homespun Woven Textiles
    def make_woven_cloth(name: str, col_dark: str, col_light: str, weave_scale: float = 65.0):
        m = get_or_new(name)
        wnt = m.node_tree
        wnt.nodes.clear()
        w_out = wnt.nodes.new("ShaderNodeOutputMaterial")
        w_bsdf = wnt.nodes.new("ShaderNodeBsdfPrincipled")
        w_geom = wnt.nodes.new("ShaderNodeNewGeometry")
        w_noise = wnt.nodes.new("ShaderNodeTexNoise")
        w_noise.inputs["Scale"].default_value = 5.5
        w_noise.inputs["Detail"].default_value = 3.0
        w_weave = wnt.nodes.new("ShaderNodeTexChecker")
        w_weave.inputs["Scale"].default_value = weave_scale
        w_mix_c = wnt.nodes.new("ShaderNodeMix")
        w_mix_c.data_type = "FLOAT"
        w_mix_c.inputs["Factor"].default_value = 0.42
        wnt.links.new(w_noise.outputs["Fac"], w_mix_c.inputs[2])
        wnt.links.new(w_geom.outputs["Pointiness"], w_mix_c.inputs[3])
        w_ramp = wnt.nodes.new("ShaderNodeValToRGB")
        w_ramp.color_ramp.elements[0].position = 0.30
        w_ramp.color_ramp.elements[0].color = srgb_to_linear(col_dark)
        w_ramp.color_ramp.elements[1].position = 0.70
        w_ramp.color_ramp.elements[1].color = srgb_to_linear(col_light)
        w_bump = wnt.nodes.new("ShaderNodeBump")
        w_bump.inputs["Strength"].default_value = 0.18
        w_bump.inputs["Distance"].default_value = 0.004
        set_bsdf(w_bsdf, "Roughness", 0.93)
        set_bsdf(w_bsdf, "Specular IOR Level", 0.10)
        set_bsdf(w_bsdf, "Sheen Weight", 0.42)
        set_bsdf(w_bsdf, "Sheen Roughness", 0.58)
        wnt.links.new(w_geom.outputs["Position"], w_noise.inputs["Vector"])
        wnt.links.new(w_geom.outputs["Position"], w_weave.inputs["Vector"])
        wnt.links.new(w_mix_c.outputs[0], w_ramp.inputs["Fac"])
        wnt.links.new(w_ramp.outputs["Color"], w_bsdf.inputs["Base Color"])
        wnt.links.new(w_weave.outputs["Fac"], w_bump.inputs["Height"])
        wnt.links.new(w_bump.outputs["Normal"], w_bsdf.inputs["Normal"])
        wnt.links.new(w_bsdf.outputs["BSDF"], w_out.inputs["Surface"])
        return m

    mats["garment_wool"] = make_woven_cloth("MAT_GarmentWool", "#665341", "#9B836A", weave_scale=78.0)
    mats["garment_cloak"] = make_woven_cloth("MAT_GarmentCloak", "#282D30", "#4D5458", weave_scale=62.0)  # muted slate-charcoal wool!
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

    mats["aged_wood"] = make_simple("MAT_AgedTimber", "#443223", roughness=0.88)
    mats["leather_dark"] = make_simple("MAT_AgedLeather", "#2E2018", roughness=0.74)
    mats["bronze_clasp"] = make_simple("MAT_BronzeClasp", "#8F6D40", roughness=0.42)
    mats["skin_shadowed"] = make_simple("MAT_SimplifiedSkin", "#8E6E56", roughness=0.78)
    mats["scrub_foliage"] = make_simple("MAT_MediterraneanScrub", "#4B563B", roughness=0.90)
    mats["wine_must"] = make_simple("MAT_CrushedGrapeMust", "#2C1016", roughness=0.18)
    mats["distant_mesa"] = make_simple("MAT_DistantMesa", "#6E655B", roughness=0.96)
    mats["lamp_flame"] = make_simple("MAT_LampAmber", "#F4B462", roughness=0.35, emission_hex="#F0A243", emission_str=10.5)
    mats["archival_teal"] = make_simple("MAT_ArchivalTeal", "#659F9C", roughness=0.40, emission_hex="#659F9C", emission_str=3.4)
    mats["water_deep"] = make_simple("MAT_DeepWater", "#24474B", roughness=0.14, emission_hex="#559094", emission_str=1.2)
    mats["parcel_paper"] = make_simple("MAT_ParcelKraft", "#BFA47E", roughness=0.88)
    mats["chicken_feather"] = make_simple("MAT_ChickenFeather", "#D4C4AE", roughness=0.90)
    return mats
