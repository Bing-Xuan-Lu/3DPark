# 依 WEATHER（sunny / overcast / rainy）換打光與材質，模型不動。
import bpy
import math
import os
from mathutils import Vector

WEATHER = globals().get("WEATHER", "overcast")
NIGHT = "night_windows" in bpy.data.objects
scene = bpy.context.scene
wnt = scene.world.node_tree
HERE = os.path.normpath(bpy.path.abspath("//"))


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def darken(m, k):
    nt = m.node_tree
    b = principled(m)
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    if src:
        nt.links.new(src, mx.inputs[6])
    else:
        mx.inputs[6].default_value = b.inputs["Base Color"].default_value[:]
    mx.inputs[7].default_value = (k, k, k, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return mx


def wet_path(m):
    nt = m.node_tree
    b = principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.45
    nz.inputs["Detail"].default_value = 4.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rough_src = b.inputs["Roughness"].links[0].from_socket if b.inputs["Roughness"].is_linked else None
    hgt = nt.nodes.new("ShaderNodeMath")
    hgt.operation = "MULTIPLY_ADD"
    nt.links.new(nz.outputs["Fac"], hgt.inputs[0])
    hgt.inputs[1].default_value = 1.0
    if rough_src:
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "MULTIPLY"
        nt.links.new(rough_src, inv.inputs[0])
        inv.inputs[1].default_value = -0.25
        nt.links.new(inv.outputs[0], hgt.inputs[2])
    else:
        hgt.inputs[2].default_value = 0.0
    pud = nt.nodes.new("ShaderNodeMapRange")
    pud.inputs["From Min"].default_value = 0.225
    pud.inputs["From Max"].default_value = 0.25
    pud.inputs["To Min"].default_value = 0.0
    pud.inputs["To Max"].default_value = 1.0
    nt.links.new(hgt.outputs[0], pud.inputs["Value"])
    puddle = nt.nodes.new("ShaderNodeMath")
    puddle.operation = "SUBTRACT"
    puddle.inputs[0].default_value = 1.0
    nt.links.new(pud.outputs["Result"], puddle.inputs[1])
    dry_r = nt.nodes.new("ShaderNodeMapRange")
    dry_r.inputs["To Min"].default_value = 0.15
    dry_r.inputs["To Max"].default_value = 0.28
    if rough_src:
        nt.links.new(rough_src, dry_r.inputs["Value"])
    else:
        dry_r.inputs["Value"].default_value = 0.5
    rmix = nt.nodes.new("ShaderNodeMix")
    rmix.data_type = "FLOAT"
    nt.links.new(puddle.outputs[0], rmix.inputs[0])
    nt.links.new(dry_r.outputs["Result"], rmix.inputs[2])
    rmix.inputs[3].default_value = 0.02
    nt.links.new(rmix.outputs[0], b.inputs["Roughness"])
    if b.inputs["Normal"].is_linked:
        nsrc = b.inputs["Normal"].links[0].from_socket
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nmix = nt.nodes.new("ShaderNodeMix")
        nmix.data_type = "VECTOR"
        nt.links.new(puddle.outputs[0], nmix.inputs[0])
        nt.links.new(nsrc, nmix.inputs[4])
        nt.links.new(geo.outputs["Normal"], nmix.inputs[5])
        nt.links.new(nmix.outputs[1], b.inputs["Normal"])
    dk = darken(m, 0.62)
    dk2 = nt.nodes.new("ShaderNodeMapRange")
    dk2.inputs["To Min"].default_value = 0.62
    dk2.inputs["To Max"].default_value = 0.4
    nt.links.new(puddle.outputs[0], dk2.inputs["Value"])
    cmb = nt.nodes.new("ShaderNodeCombineColor")
    for k in range(3):
        nt.links.new(dk2.outputs["Result"], cmb.inputs[k])
    nt.links.new(cmb.outputs[0], dk.inputs[7])
    b.inputs["Specular IOR Level"].default_value = 0.6


def wet_wood(m):
    nt = m.node_tree
    b = principled(m)
    darken(m, 0.62)
    b.inputs["Roughness"].default_value = 0.22
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    top = nt.nodes.new("ShaderNodeMapRange")
    top.inputs["From Min"].default_value = 0.5
    top.inputs["From Max"].default_value = 0.9
    top.inputs["To Min"].default_value = 0.25
    top.inputs["To Max"].default_value = 0.9
    nt.links.new(sep.outputs["Z"], top.inputs["Value"])
    nt.links.new(top.outputs["Result"], b.inputs["Coat Weight"])
    b.inputs["Coat Roughness"].default_value = 0.04


def wet_bark(m):
    darken(m, 0.6)
    principled(m).inputs["Roughness"].default_value = 0.35


def apply_wet():
    wet_path(bpy.data.materials["path"])
    wet_wood(bpy.data.materials["wood"])
    for mn in ("bark", "bark_curved", "stem"):
        if mn in bpy.data.materials:
            wet_bark(bpy.data.materials[mn])
    for m in [x for x in bpy.data.materials if x.name.startswith("pine_tree_01_trunk") and x.use_nodes and not x.get("wet")]:
        wm = m.copy()
        wm["wet"] = True
        for me in bpy.data.meshes:
            if me.name.startswith("TPL_"):
                continue
            for i, slot in enumerate(me.materials):
                if slot == m:
                    me.materials[i] = wm
        wet_bark(wm)
    for mn in ("terrazzo", "band", "concrete", "concrete_dark", "plinth"):
        if mn in bpy.data.materials:
            darken(bpy.data.materials[mn], 0.75)
            principled(bpy.data.materials[mn]).inputs["Roughness"].default_value = 0.45


def far_mist(density, color):
    hv = next(n for n in bpy.data.materials["haze"].node_tree.nodes if n.type == "VOLUME_SCATTER")
    hv.inputs["Density"].default_value = density
    hv.inputs["Color"].default_value = (*color, 1)


bgn = next(n for n in wnt.nodes if n.type == "BACKGROUND" and any(l.to_socket.node.type == "MIX_SHADER" and l.to_socket == l.to_socket.node.inputs[1] for l in n.outputs[0].links))
bs = next(n for n in wnt.nodes if n.type == "BACKGROUND" and n != bgn)
env = next(n for n in wnt.nodes if n.type == "TEX_ENVIRONMENT")
sun = bpy.data.objects["sun"]

if not NIGHT and WEATHER == "sunny":
    sun_dir = Vector((0.55, 0.45, 0.70)).normalized()
    sun.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 6.5
    sun.data.angle = math.radians(0.6)
    sun.data.color = (1.0, 0.9, 0.75)
    sky = wnt.nodes.new("ShaderNodeTexSky")
    types = [i.identifier for i in bpy.types.ShaderNodeTexSky.bl_rna.properties["sky_type"].enum_items]
    sky.sky_type = next((t for t in types if "NISHITA" in t or "MULTIPLE" in t), types[0])
    try:
        sky.sun_disc = False
    except AttributeError:
        pass
    try:
        sky.sun_direction = sun_dir
    except AttributeError:
        sky.sun_elevation = math.asin(sun_dir.z)
        sky.sun_rotation = math.atan2(sun_dir.x, sun_dir.y)
    wnt.links.new(sky.outputs["Color"], bgn.inputs["Color"])
    bgn.inputs["Strength"].default_value = 0.12
    wnt.links.new(sky.outputs["Color"], bs.inputs["Color"])
    bs.inputs["Strength"].default_value = 0.09
    scene.view_settings.exposure = 0.1
    far_mist(0.003, (0.85, 0.9, 1.0))

elif not NIGHT and WEATHER == "overcast":
    env.image = bpy.data.images.load(os.path.join(HERE, "tex_src", "cloudy_vondelpark_2k.hdr"), check_existing=True)
    bgn.inputs["Strength"].default_value = 0.6
    sun.data.energy = 0.8
    sun.data.angle = math.radians(40)
    sun.data.color = (0.95, 0.97, 1.0)
    bs.inputs["Color"].default_value = (0.86, 0.88, 0.9, 1)
    bs.inputs["Strength"].default_value = 1.1
    scene.view_settings.exposure = 1.0
    far_mist(0.008, (0.82, 0.85, 0.88))

elif not NIGHT and WEATHER == "rainy":
    img = bpy.data.images.load(os.path.join(HERE, "tex_src", "cloudy_vondelpark_2k.hdr"), check_existing=True)
    env.image = img
    tint = wnt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (0.78, 0.86, 1.0, 1)
    wnt.links.new(env.outputs["Color"], tint.inputs[6])
    wnt.links.new(tint.outputs[2], bgn.inputs["Color"])
    bgn.inputs["Strength"].default_value = 0.55
    sun.data.energy = 0.0
    bs.inputs["Color"].default_value = (0.6, 0.64, 0.68, 1)
    bs.inputs["Strength"].default_value = 1.0
    scene.view_settings.exposure = 0.9
    far_mist(0.012, (0.75, 0.8, 0.85))
    apply_wet()

elif NIGHT and WEATHER == "overcast":
    bs.inputs["Color"].default_value = (0.07, 0.062, 0.066, 1)
    far_mist(0.007, (0.35, 0.3, 0.3))
    try:
        scene.view_settings.look = "AgX - Medium Low Contrast"
    except TypeError:
        pass

elif NIGHT and WEATHER == "rainy":
    bs.inputs["Color"].default_value = (0.045, 0.045, 0.055, 1)
    far_mist(0.007, (0.3, 0.28, 0.3))
    apply_wet()

print("weather", "night" if NIGHT else "day", WEATHER)
