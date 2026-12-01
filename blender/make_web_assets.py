# 輸出網頁用的水面遮罩、樹葉遮罩與鴨子小圖。
import bpy
import bmesh
import math
import os

ROOT = os.path.dirname(os.path.normpath(bpy.path.abspath("//")))
main = bpy.data.scenes["Scene"]
win = bpy.context.window
win.scene = main

MAKE_MASK = globals().get("MAKE_MASK", True)
if MAKE_MASK:
    vl = main.view_layers[0]
    bpy.data.objects["water"].pass_index = 1
    vl.use_pass_object_index = True
    g = bpy.data.node_groups.get("water_mask_comp") or bpy.data.node_groups.new("water_mask_comp", "CompositorNodeTree")
    for n in list(g.nodes):
        g.nodes.remove(n)
    if not g.interface.items_tree:
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = g.nodes.new("CompositorNodeRLayers")
    idm = g.nodes.new("CompositorNodeIDMask")
    go = g.nodes.new("NodeGroupOutput")
    g.links.new(rl.outputs["Object Index"], idm.inputs["ID value"])
    idm.inputs["Index"].default_value = 1
    idm.inputs["Anti-Alias"].default_value = True
    g.links.new(idm.outputs[0], go.inputs[0])
    old = (main.cycles.samples, main.render.resolution_percentage, main.view_settings.view_transform, main.compositing_node_group, main.render.filepath)
    main.compositing_node_group = g
    main.cycles.samples = 16
    main.render.resolution_percentage = 50
    main.view_settings.view_transform = "Standard"
    main.render.image_settings.color_mode = "BW"
    main.render.filepath = ROOT + r"\_work\water_mask.png"
    bpy.ops.render.render(write_still=True)
    main.render.image_settings.color_mode = "RGB"
    main.cycles.samples, main.render.resolution_percentage, main.view_settings.view_transform, main.compositing_node_group, main.render.filepath = old
    vl.use_pass_object_index = False

FOLIAGE_KEYS = ("leaves", "leaves_b", "pine_a", "pine_b", "hleaf_a", "hleaf_b", "twig", "shrub", "reed", "hedge", "grass_bermuda_01")
MAKE_FOLIAGE = globals().get("MAKE_FOLIAGE", True)
if MAKE_FOLIAGE:
    vl = main.view_layers[0]
    fol_mats = [m for m in bpy.data.materials if m.name.split(".")[0] in FOLIAGE_KEYS or any(k in m.name.lower() for k in ("twig", "leaves", "leaf"))]
    for m in bpy.data.materials:
        m.pass_index = 0
    for m in fol_mats:
        m.pass_index = 2
    print("foliage mats", sorted(m.name for m in fol_mats))
    vl.use_pass_material_index = True
    g = bpy.data.node_groups.get("foliage_mask_comp") or bpy.data.node_groups.new("foliage_mask_comp", "CompositorNodeTree")
    for n in list(g.nodes):
        g.nodes.remove(n)
    if not g.interface.items_tree:
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = g.nodes.new("CompositorNodeRLayers")
    idm = g.nodes.new("CompositorNodeIDMask")
    go = g.nodes.new("NodeGroupOutput")
    g.links.new(rl.outputs["Material Index"], idm.inputs["ID value"])
    idm.inputs["Index"].default_value = 2
    idm.inputs["Anti-Alias"].default_value = True
    g.links.new(idm.outputs[0], go.inputs[0])
    old = (main.cycles.samples, main.render.resolution_percentage, main.view_settings.view_transform, main.compositing_node_group, main.render.filepath, main.render.threads)
    main.compositing_node_group = g
    main.cycles.samples = 16
    main.render.threads = 8
    main.render.resolution_percentage = 50
    main.view_settings.view_transform = "Standard"
    main.render.image_settings.color_mode = "BW"
    main.render.filepath = ROOT + r"\_work\foliage_mask.png"
    bpy.ops.render.render(write_still=True)
    main.render.image_settings.color_mode = "RGB"
    main.cycles.samples, main.render.resolution_percentage, main.view_settings.view_transform, main.compositing_node_group, main.render.filepath, main.render.threads = old
    vl.use_pass_material_index = False


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def math_node(nt, op, a=None, b=None, c=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def mix_col(nt, fac, c1, c2):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    for sock, v in ((m.inputs[6], c1), (m.inputs[7], c2)):
        if isinstance(v, tuple):
            sock.default_value = (*v, 1)
        else:
            nt.links.new(v, sock)
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        nt.links.new(fac, m.inputs[0])
    return m.outputs[2]


def duck_body_mat():
    m = bpy.data.materials.get("duck_body") or bpy.data.materials.new("duck_body")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = node(nt, "ShaderNodeBsdfPrincipled", Roughness=0.7)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    x, y, z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    mp = node(nt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (13.0, 19.0, 22.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "DISTANCE_TO_EDGE"
    nt.links.new(mp.outputs["Vector"], vo.inputs["Vector"])
    er = node(nt, "ShaderNodeMapRange")
    er.inputs["From Min"].default_value = 0.03
    er.inputs["From Max"].default_value = 0.16
    er.inputs["To Min"].default_value = 1.0
    er.inputs["To Max"].default_value = 0.0
    nt.links.new(vo.outputs["Distance"], er.inputs["Value"])
    feather = mix_col(nt, er.outputs["Result"], (0.08, 0.06, 0.04), (0.18, 0.145, 0.1))
    head = math_node(nt, "GREATER_THAN", x, 0.115)
    face = (0.26, 0.22, 0.16)
    eye_line = math_node(nt, "MULTIPLY", math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", z, 0.212)), 0.005), math_node(nt, "GREATER_THAN", x, 0.17))
    crown = math_node(nt, "GREATER_THAN", z, 0.232)
    dark_head = math_node(nt, "MAXIMUM", eye_line, crown)
    head_col = mix_col(nt, dark_head, face, (0.12, 0.09, 0.06))
    col = mix_col(nt, head, feather, head_col)
    rear = math_node(nt, "MULTIPLY", math_node(nt, "GREATER_THAN", x, -0.17), math_node(nt, "LESS_THAN", x, -0.04))
    side = math_node(nt, "GREATER_THAN", math_node(nt, "ABSOLUTE", y), 0.07)
    band_w = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", rear, side), math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", z, math_node(nt, "MULTIPLY_ADD", x, -0.35, 0.118))), 0.006))
    band_b = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", rear, side), math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", z, math_node(nt, "MULTIPLY_ADD", x, -0.35, 0.104))), 0.007))
    col = mix_col(nt, band_b, col, (0.05, 0.07, 0.2))
    col = mix_col(nt, band_w, col, (0.55, 0.52, 0.46))
    tail = math_node(nt, "LESS_THAN", x, -0.22)
    col = mix_col(nt, tail, col, (0.06, 0.048, 0.035))
    nt.links.new(col, b.inputs["Base Color"])
    nz = node(nt, "ShaderNodeTexNoise", Scale=220.0)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.06)
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m


def plain_mat(name, col, rough=0.4):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def loft(name, stations, ring=12):
    bm = bmesh.new()
    rows = []
    for (cx, cz, ry, rz) in stations:
        rows.append([bm.verts.new((cx, ry * math.cos(2 * math.pi * k / ring), cz + rz * math.sin(2 * math.pi * k / ring))) for k in range(ring)])
    for a_, b_ in zip(rows, rows[1:]):
        for k in range(ring):
            bm.faces.new((a_[k], a_[(k + 1) % ring], b_[(k + 1) % ring], b_[k]))
    for row, sgn in ((rows[0], -1), (rows[-1], 1)):
        c_ = bm.verts.new((row[0].co.x + 0.004 * sgn, 0, sum(v.co.z for v in row) / ring))
        for k in range(ring):
            bm.faces.new((row[k], row[(k + 1) % ring], c_) if sgn > 0 else (row[(k + 1) % ring], row[k], c_))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.modifiers.new("sub", "SUBSURF").levels = 2
    return o


def build_duck(sc, pose):
    for o in list(sc.collection.objects):
        if o.type == "MESH" and o.name != "sprite_water":
            bpy.data.objects.remove(o)
    body_st = [(-0.28, 0.14, 0.012, 0.01), (-0.25, 0.125, 0.05, 0.04), (-0.18, 0.105, 0.105, 0.075), (-0.08, 0.092, 0.13, 0.085),
               (0.02, 0.092, 0.13, 0.085), (0.09, 0.105, 0.105, 0.078)]
    if pose == "dabble":
        neck = [(0.13, 0.1, 0.07, 0.065), (0.17, 0.06, 0.058, 0.052), (0.2, 0.02, 0.045, 0.045)]
        tilt = 0.45
    else:
        hx = 0.13 + (0.02 if pose == "bob" else 0.0)
        neck = [(hx - 0.005, 0.14, 0.07, 0.065), (hx + 0.01, 0.17, 0.06, 0.058), (hx + 0.035, 0.202, 0.056, 0.05),
                (hx + 0.072, 0.208, 0.047, 0.04), (hx + 0.1, 0.198, 0.024, 0.024)]
        tilt = 0.0
    body = loft("dk_body", body_st + neck)
    body.data.materials.append(duck_body_mat())
    body.rotation_euler.y = tilt
    sc.collection.objects.link(body)
    if pose != "dabble":
        bx = hx + 0.1
        bill = loft("dk_bill", [(bx - 0.005, 0.196, 0.018, 0.013), (bx + 0.025, 0.187, 0.017, 0.008), (bx + 0.048, 0.18, 0.015, 0.006), (bx + 0.056, 0.179, 0.006, 0.004)], ring=10)
        bill.data.materials.append(plain_mat("duck_bill", (0.05, 0.048, 0.045), 0.4))
        sc.collection.objects.link(bill)
        tip = loft("dk_tip", [(bx + 0.034, 0.184, 0.0165, 0.0075), (bx + 0.049, 0.18, 0.0155, 0.0064), (bx + 0.058, 0.179, 0.005, 0.004)], ring=10)
        tip.data.materials.append(plain_mat("duck_tip", (0.75, 0.55, 0.04), 0.35))
        sc.collection.objects.link(tip)
        for sy in (-1, 1):
            eye = loft("dk_eye", [(hx + 0.058, 0.212, 0.001, 0.005), (hx + 0.06, 0.212, 0.005, 0.005), (hx + 0.064, 0.212, 0.001, 0.005)], ring=8)
            eye.location.y = sy * 0.045
            eye.data.materials.append(plain_mat("duck_eye", (0.01, 0.008, 0.006), 0.1))
            sc.collection.objects.link(eye)


sp = bpy.data.scenes.get("sprite") or bpy.data.scenes.new("sprite")
for o in list(sp.collection.objects):
    bpy.data.objects.remove(o)
hm = bpy.data.materials.get("sprite_holdout") or bpy.data.materials.new("sprite_holdout")
hm.use_nodes = True
hnt = hm.node_tree
for n in list(hnt.nodes):
    hnt.nodes.remove(n)
hnt.links.new(hnt.nodes.new("ShaderNodeHoldout").outputs[0], hnt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
pme = bpy.data.meshes.new("sprite_water")
pme.from_pydata([(-1, -1, 0.04), (1, -1, 0.04), (1, 1, 0.04), (-1, 1, 0.04)], [], [(0, 1, 2, 3)])
pme.materials.append(hm)
sp.collection.objects.link(bpy.data.objects.new("sprite_water", pme))
sp.world = main.world
cd = bpy.data.cameras.new("spcam")
cd.type = "ORTHO"
cd.ortho_scale = 0.7
c = bpy.data.objects.new("spcam", cd)
c.location = (0.0, -3.0, 0.47)
c.rotation_euler = (math.radians(84), 0, 0)
sp.collection.objects.link(c)
sp.camera = c
sd = bpy.data.lights.new("spsun", "SUN")
sd.energy = 3
s = bpy.data.objects.new("spsun", sd)
s.rotation_euler = (math.radians(40), math.radians(-30), 0)
sp.collection.objects.link(s)
sp.render.engine = "CYCLES"
sp.cycles.device = "CPU"
sp.render.threads_mode = "FIXED"
sp.render.threads = 8
sp.cycles.samples = 64
sp.cycles.use_denoising = True
sp.render.resolution_x, sp.render.resolution_y, sp.render.resolution_percentage = 256, 128, 100
sp.render.film_transparent = True
sp.render.image_settings.file_format = "PNG"
sp.render.image_settings.color_mode = "RGBA"
sp.view_settings.view_transform = "AgX"
sp.view_settings.exposure = 0.3
os.makedirs(ROOT + r"\blender\sprite_tmp", exist_ok=True)
win.scene = sp
for i, pose in enumerate(("swim", "bob", "dabble")):
    build_duck(sp, pose)
    sp.render.filepath = ROOT + r"\blender\sprite_tmp\duck_%d.png" % i
    bpy.ops.render.render(write_still=True)
win.scene = main
