"""Cycles 3.6 procedural aerospace materials; distances are in meters."""
from __future__ import annotations

import bpy  # type: ignore[import-not-found]


def rgba(code: str) -> tuple[float, float, float, float]:
    c = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return (linear[0], linear[1], linear[2], 1.0)


def node(tree, kind: str, name: str, x: int, y: int):
    n = tree.nodes.new(kind)
    n.name = name
    n.label = name
    n.location = (x, y)
    return n


def put(n, key: str, value) -> None:
    if key in n.inputs:
        n.inputs[key].default_value = value


def base_material(name: str, color: str):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = node(tree, "ShaderNodeOutputMaterial", "Surface Output", 920, 120)
    bsdf = node(tree, "ShaderNodeBsdfPrincipled", "Principled / Blender 3.6", 620, 120)
    put(bsdf, "Base Color", rgba(color))
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, tree, bsdf


def noise_bump(tree, bsdf, scale: float, strength: float, rough: tuple[float, float],
               stretch=None, bevel=0.00018, detail=8.0) -> None:
    tex = node(tree, "ShaderNodeTexCoord", "True 3D object coordinates", -900, 100)
    source = tex.outputs["Object"]
    if stretch:
        mapping = node(tree, "ShaderNodeMapping", "Directional machining grain", -720, 100)
        mapping.inputs["Scale"].default_value = stretch
        tree.links.new(source, mapping.inputs["Vector"])
        source = mapping.outputs["Vector"]
    noise = node(tree, "ShaderNodeTexNoise", "Micro surface / 3D", -500, 100)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.65
    tree.links.new(source, noise.inputs["Vector"])
    remap = node(tree, "ShaderNodeMapRange", "Physical roughness range", -230, -80)
    remap.inputs["To Min"].default_value = rough[0]
    remap.inputs["To Max"].default_value = rough[1]
    tree.links.new(noise.outputs["Fac"], remap.inputs["Value"])
    tree.links.new(remap.outputs["Result"], bsdf.inputs["Roughness"])
    bump = node(tree, "ShaderNodeBump", "Micro-normal", 80, -100)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.00008
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bevel_node = node(tree, "ShaderNodeBevel", "Cycles micro-bevel edge highlights", 80, -340)
    bevel_node.inputs["Radius"].default_value = bevel
    bevel_node.samples = 4
    tree.links.new(bevel_node.outputs["Normal"], bump.inputs["Normal"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def cavity(tree, bsdf, color: str, distance=0.006, factor=0.55) -> None:
    ao = node(tree, "ShaderNodeAmbientOcclusion", "Cavity and socket darkening", -260, 390)
    ao.inputs["Distance"].default_value = distance
    ao.samples = 8
    mix = node(tree, "ShaderNodeMixRGB", "AO multiply / preserve metal color", 220, 330)
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = factor
    mix.inputs[1].default_value = rgba(color)
    tree.links.new(ao.outputs["AO"], mix.inputs[2])
    tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])


def principled(name: str, color: str, metallic: float, rough=(0.2, 0.3), **kw):
    mat, tree, bsdf = base_material(name, color)
    put(bsdf, "Metallic", metallic)
    for key, value in kw.items():
        put(bsdf, key.replace("_", " "), value)
    return mat, tree, bsdf


def emission(name: str, color: str, strength: float, coat=0.0):
    mat, _tree, bsdf = base_material(name, color)
    put(bsdf, "Base Color", rgba("#D0081C" if name == "MOSS luminous crimson" else color))
    put(bsdf, "Roughness", 0.19)
    put(bsdf, "Clearcoat", coat)
    put(bsdf, "Emission", rgba(color))
    put(bsdf, "Emission Strength", strength)
    return mat


def glass(name: str, color: str, ior: float, roughness: float, ar_coat=False):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = node(tree, "ShaderNodeOutputMaterial", "Surface Output", 760, 100)
    glass_node = node(tree, "ShaderNodeBsdfGlass", "Physical dielectric refraction", -350, 220)
    glass_node.distribution = "BECKMANN"
    glass_node.inputs["Color"].default_value = rgba(color)
    glass_node.inputs["IOR"].default_value = ior
    glass_node.inputs["Roughness"].default_value = roughness
    surface = glass_node.outputs[0]
    if ar_coat:
        facing = node(tree, "ShaderNodeLayerWeight", "Fresnel anti-reflective coat", -600, -100)
        glossy = node(tree, "ShaderNodeBsdfAnisotropic", "Blue-violet AR reflection", -350, -100)
        glossy.inputs["Color"].default_value = rgba("#B9C8FF")
        glossy.inputs["Roughness"].default_value = 0.035
        mult = node(tree, "ShaderNodeMath", "Subtle optical coating", -100, -100)
        mult.operation = "MULTIPLY"
        mult.inputs[1].default_value = 0.10
        tree.links.new(facing.outputs["Facing"], mult.inputs[0])
        coat = node(tree, "ShaderNodeMixShader", "AR coating over sapphire", 100, 200)
        tree.links.new(mult.outputs[0], coat.inputs[0])
        tree.links.new(surface, coat.inputs[1])
        tree.links.new(glossy.outputs[0], coat.inputs[2])
        surface = coat.outputs[0]
    path = node(tree, "ShaderNodeLightPath", "Transparent only for shadow rays", -300, -400)
    transparent = node(tree, "ShaderNodeBsdfTransparent", "Unobstructed internal optics", 80, -250)
    mix = node(tree, "ShaderNodeMixShader", "Physical glass / clear shadows", 470, 100)
    tree.links.new(path.outputs["Is Shadow Ray"], mix.inputs[0])
    tree.links.new(surface, mix.inputs[1])
    tree.links.new(transparent.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def make_slate_table_material():
    # Honed dark architectural basalt/slate catching soft crimson MOSS & titanium reflections
    mat, tree, bsdf = principled("Studio honed slate", "#10141A", 0.22)
    put(bsdf, "Specular", 0.55)
    put(bsdf, "Clearcoat", 0.35)
    put(bsdf, "Clearcoat Roughness", 0.14)
    noise_bump(tree, bsdf, 420, 0.10, (0.11, 0.25), bevel=0.00005, detail=5)
    return mat


def make_decal_material(png_path, is_oled=False):
    name = "OLED / generated HUD" if is_oled else f"Silkscreen / {png_path.stem}"
    mat, tree, bsdf = base_material(name, "#FFFFFF")
    tex = node(tree, "ShaderNodeTexImage", "Packed 2048px artwork", -300, 150)
    tex.image = bpy.data.images.load(str(png_path), check_existing=True)
    tex.interpolation = "Linear"
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if is_oled:
        tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission"])
        put(bsdf, "Emission Strength", 2.4)
        put(bsdf, "Roughness", 0.25)
    else:
        put(bsdf, "Roughness", 0.42)
        tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mat.blend_method = "BLEND"
    mat.use_screen_refraction = is_oled
    return mat


def upgrade_all_materials() -> None:
    specs = {
        "Anodized gunmetal chassis": ("#1F2630", .88, (.26, .44), 2200, .08, .00022, {"Clearcoat": .14}),
        "Hard-anodized satin black armor": ("#0D1015", .52, (.38, .54), 2600, .08, .00022, {}),
        "Bead-blasted aerospace titanium": ("#9EA9B5", .96, (.16, .32), 1, .06, .00018, {"Anisotropic": .65}),
        "Machined stainless steel": ("#DFE6EE", 1., (.11, .21), 1, .045, .00014, {"Anisotropic": .45}),
        "CNC copper heatsink": ("#D6763E", 1., (.15, .28), 1, .05, .00014, {"Anisotropic": .55}),
        "Gold-plated electrical contacts": ("#F2C044", 1., (.13, .13), 900, .025, .00010, {}),
        "Matte elastomer rubber": ("#101216", 0., (.84, .94), 2800, .22, .00020, {"Sheen": .35}),
        "Industrial caution amber": ("#EC9D10", .10, (.22, .38), 1, .035, .00016, {"Clearcoat": .70}),
    }
    for mat in list(bpy.data.materials):
        root = mat.name.split(".")[0]
        if root not in specs:
            continue
        color, metal, rough, scale, strength, bevel, extra = specs[root]
        built, tree, bsdf = principled(mat.name, color, metal, **extra)
        brushed = root in {"Bead-blasted aerospace titanium", "Machined stainless steel", "CNC copper heatsink", "Industrial caution amber"}
        noise_bump(tree, bsdf, scale, strength, rough, (35, 1400, 1400) if brushed else None, bevel)
        if root == "Matte elastomer rubber":
            vor = node(tree, "ShaderNodeTexVoronoi", "3D micro-pebble Voronoi", -500, -520)
            vor.inputs["Scale"].default_value = 2800
            tree.links.new(tree.nodes["True 3D object coordinates"].outputs["Object"], vor.inputs["Vector"])
            pebble = node(tree, "ShaderNodeMixRGB", "Noise plus pebble height", -160, -500)
            pebble.blend_type = "MULTIPLY"
            pebble.inputs[0].default_value = 1.0
            tree.links.new(tree.nodes["Micro surface / 3D"].outputs["Fac"], pebble.inputs[1])
            tree.links.new(vor.outputs["Distance"], pebble.inputs[2])
            tree.links.new(pebble.outputs[0], tree.nodes["Micro-normal"].inputs["Height"])
        cavity(tree, bsdf, color, .003 if root == "Machined stainless steel" else .006)
        built["procedural_cycles"] = True
    glass("Optical sapphire lens dome", "#F4FAFF", 1.77, .012, True)
    glass("Smoked OLED cover glass", "#D6ECF5", 1.52, .018)
    emission("MOSS luminous crimson", "#FF1224", 13.0, 1.0)
    emission("Telemetry cyan HUD", "#1CE8FF", 4.5)
    emission("Status green LED", "#1FF268", 5.5)
