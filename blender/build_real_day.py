# 建白天陰天場景：地形、池塘、長椅、樹、綠籬、對岸建築、材質與打光。
import bpy
import bmesh
import math
import os
import random
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.normpath(bpy.path.abspath("//"))
TEX = os.path.join(HERE, "tex_src", "game")
random.seed(7)
scene = bpy.context.scene

KEEP_MESH = {m for m in bpy.data.meshes if m.name.startswith("TPL_")}
KEEP_MAT = {mt for m in KEEP_MESH for mt in m.materials if mt} | {m for m in bpy.data.materials if m.use_fake_user}
for o in list(bpy.data.objects):
    if not o.name.startswith("TPL_"):
        bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    if m not in KEEP_MESH:
        bpy.data.meshes.remove(m)
for m in list(bpy.data.materials):
    if m not in KEEP_MAT:
        bpy.data.materials.remove(m)
for k in ("A_tsm", "A_pine"):
    bpy.app.driver_namespace.pop(k, None)
for c in list(bpy.data.collections):
    if not c.name.startswith("TPL_"):
        bpy.data.collections.remove(c)
for ng_ in [g for g in bpy.data.node_groups if g.name == "lawn_scatter"]:
    bpy.data.node_groups.remove(ng_)


def make_facade():
    path = os.path.join(TEX, "facade.png")
    n = 256
    rng = np.random.default_rng(3)
    a = np.zeros((n, n, 4), np.float32)
    base = np.array([0.80, 0.77, 0.70])
    a[..., :3] = base + rng.normal(0, 0.015, (n, n, 1))
    a[..., 3] = 1
    a[:8, :, :3] *= 0.8
    x0, x1, y0, y1 = 60, 196, 70, 200
    a[y0 - 6:y1 + 6, x0 - 6:x1 + 6, :3] = [0.92, 0.91, 0.88]
    a[y0:y1, x0:x1, :3] = [0.16, 0.22, 0.27] + rng.normal(0, 0.01, (y1 - y0, x1 - x0, 1))
    a[y0:y1, (x0 + x1) // 2 - 2:(x0 + x1) // 2 + 2, :3] = [0.85, 0.85, 0.82]
    a[y1 + 6:y1 + 22, x0 - 14:x1 + 14, :3] = [0.62, 0.60, 0.56]
    img = bpy.data.images.new("facade_tmp", n, n, alpha=True)
    img.pixels.foreach_set(a[::-1].reshape(-1))
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def make_facade2():
    path = os.path.join(TEX, "facade2.png")
    n = 256
    rng = np.random.default_rng(5)
    a = np.zeros((n, n, 4), np.float32)
    a[..., :3] = np.array([0.82, 0.8, 0.74]) + rng.normal(0, 0.018, (n, n, 1))
    a[..., 3] = 1
    for (x0, x1) in ((26, 108), (148, 230)):
        a[60:196, x0 - 5:x1 + 5, :3] = [0.9, 0.89, 0.86]
        a[66:190, x0:x1, :3] = [0.14, 0.2, 0.26] + rng.normal(0, 0.01, (124, x1 - x0, 1))
        a[66:190, (x0 + x1) // 2 - 1:(x0 + x1) // 2 + 2, :3] = [0.86, 0.86, 0.84]
    a[200:226, :, :3] = [0.66, 0.64, 0.6]
    a[200:204, :, :3] = [0.9, 0.89, 0.86]
    for x in range(0, n, 10):
        a[206:226, x:x + 2, :3] = [0.3, 0.3, 0.3]
    a[226:n, :, :3] *= 0.92
    img = bpy.data.images.new("facade2_tmp", n, n, alpha=True)
    img.pixels.foreach_set(a[::-1].reshape(-1))
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


make_facade()
make_facade2()

SPECS = {
    "path": dict(tex="cobble_d.png", rough="cobble_r.png", nor="cobble_n.png", tile=2.02, tint=(0.88, 0.93, 1.0)),
    "grass": dict(tex="grass.png", tint=(0.80, 0.88, 0.62), tile=2.5, rough_v=0.95),
    "grass_far": dict(tex="grass.png", tint=(0.72, 0.82, 0.55), tile=4.0, rough_v=0.95),
    "road": dict(tex="terrazzo.png", tint=(0.35, 0.35, 0.37), tile=3.0),
    "bed": dict(tex="terrazzo.png", tint=(0.10, 0.11, 0.08), tile=3.0),
    "plaza": dict(tex="concrete.png", tint=(0.9, 0.88, 0.84), tile=3.0),
    "wood": dict(tex="wood.png", tint=(0.5, 0.28, 0.45), tile=0.8, rough_v=0.38, specular=0.6),
    "terrazzo": dict(tex="terrazzo.png", tint=(1.8, 1.9, 2.4), tile=0.6),
    "band": dict(tex="terrazzo.png", tint=(1.0, 1.05, 1.3), tile=0.6),
    "concrete": dict(tex="concrete.png", tint=(0.9, 0.9, 0.86), tile=1.5),
    "concrete_dark": dict(tex="concrete.png", tint=(0.55, 0.55, 0.52), tile=1.5),
    "rail": dict(tex="terrazzo.png", tint=(0.3, 0.36, 0.26), tile=0.5, rough_v=0.5),
    "tent_white": dict(tex="plaster_b.png", tint=(1.0, 1.0, 1.0), tile=2.0),
    "tent_glass": dict(tex="plaster_b.png", tint=(0.62, 0.7, 0.74), tile=2.0),
    "plinth": dict(tex="concrete.png", tint=(0.8, 0.77, 0.72), tile=1.5),
    "pink": dict(tex="plaster_a.png", tint=(1.0, 0.72, 0.7), tile=3.0),
    "pink_trim": dict(tex="plaster_b.png", tint=(1.0, 0.92, 0.88), tile=3.0),
    "roof": dict(tex="roof.png", tint=(1.0, 0.55, 0.45), tile=2.0),
    "shop_a": dict(tex="plaster_b.png", tint=(0.95, 0.9, 0.8), tile=3.0),
    "shop_b": dict(tex="plaster_b.png", tint=(0.85, 0.88, 0.9), tile=3.0),
    "awning": dict(tex="plaster_a.png", tint=(0.85, 0.12, 0.1), tile=2.0),
    "dark": dict(tex="terrazzo.png", tint=(0.1, 0.1, 0.11), tile=1.0),
    "win": dict(tex="terrazzo.png", tint=(0.3, 0.4, 0.46), tile=1.0, rough_v=0.15),
    "win_arch": dict(tex="terrazzo.png", tint=(0.22, 0.27, 0.3), tile=1.0, rough_v=0.12),
    "tw_a": dict(tex="facade.png", tint=(1.0, 0.95, 0.85), tile=3.0),
    "tw_b": dict(tex="facade.png", tint=(0.88, 0.93, 0.98), tile=3.0),
    "tw_c": dict(tex="facade.png", tint=(1.0, 0.98, 0.9), tile=3.0),
    "tw_d": dict(tex="facade.png", tint=(0.82, 0.86, 0.9), tile=3.0),
    "bark": dict(tex="bark.png", tint=(5.5, 5.0, 4.6), tile=1.2),
    "bark_curved": dict(tex="bark.png", tint=(6.0, 5.2, 4.6), tile=1.0),
    "stem": dict(tex="bark.png", tint=(6.0, 5.2, 2.2), tile=0.5),
    "twig": dict(tex="twig_rgba.png", tint=(2.6, 2.6, 1.2), tile=1.0, alpha=True),
    "leaves": dict(tex="leaves_rgba.png", tint=(2.0, 2.5, 1.2), tile=1.0, alpha=True),
    "leaves_b": dict(tex="leaves_rgba.png", tint=(1.7, 2.2, 1.0), tile=1.0, alpha=True),
    "shrub": dict(tex="shrub_rgba.png", tint=(1.5, 2.1, 0.85), tile=1.0, alpha=True),
    "reed": dict(tex="shrub_rgba.png", tint=(1.3, 2.0, 0.8), tile=1.0, alpha=True),
    "bird_dark": dict(tex="terrazzo.png", tint=(0.04, 0.045, 0.05), tile=0.2),
    "bird_light": dict(tex="terrazzo.png", tint=(5, 5, 4.6), tile=0.2),
    "bird_red": dict(tex="terrazzo.png", tint=(4, 0.2, 0.2), tile=0.2),
    "bird_yellow": dict(tex="terrazzo.png", tint=(5, 3.8, 0.4), tile=0.2),
    "bird_blue": dict(tex="terrazzo.png", tint=(0.2, 1.6, 3.5), tile=0.2),
    "bird_orange": dict(tex="terrazzo.png", tint=(4.5, 2.0, 0.4), tile=0.2),
    "lamp": dict(tex="terrazzo.png", tint=(3, 3, 3), tile=0.5),
    "hedge": dict(tex="shrub_bush.png", tint=(1.0, 1.3, 0.7), tile=1.0, alpha=True),
    "pine_a": dict(tex="pine_twig1.png", tint=(1.15, 1.2, 0.7), tile=1.0, alpha=True),
    "hleaf_a": dict(tex="tsm_leaf1.png", tint=(1.05, 1.35, 0.6), tile=1.0, alpha=True, transl=0.3),
    "hleaf_b": dict(tex="tsm_leaf2.png", tint=(0.8, 1.05, 0.45), tile=1.0, alpha=True, transl=0.3),
    "pine_b": dict(tex="pine_twig2.png", tint=(1.1, 1.2, 0.7), tile=1.0, alpha=True),
    "bird_pigeon": dict(tex="terrazzo.png", tint=(1.3, 1.1, 0.9), tile=0.2),
    "tw2_a": dict(tex="facade2.png", tint=(1.0, 0.96, 0.88), tile=3.0),
    "tw2_b": dict(tex="facade2.png", tint=(0.9, 0.94, 0.98), tile=3.0),
    "tw2_c": dict(tex="facade2.png", tint=(0.98, 0.93, 0.85), tile=3.0),
    "float": dict(tex="concrete.png", tint=(0.3, 0.3, 0.28), tile=1.0),
}
MATS = {}


def timg(name, cs="sRGB"):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    im.reload()
    im.colorspace_settings.name = cs
    return im


def mat(name):
    if name in MATS:
        return MATS[name]
    s = SPECS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = timg(s["tex"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(t.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = tuple(s.get("tint", (1, 1, 1))) + (1.0,)
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = s.get("rough_v", 0.9)
    if "specular" in s:
        b.inputs["Specular IOR Level"].default_value = s["specular"]
    if "rough" in s:
        r = nt.nodes.new("ShaderNodeTexImage")
        r.image = timg(s["rough"], "Non-Color")
        nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    if "nor" in s:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = timg(s["nor"], "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if s.get("alpha") and s.get("transl"):
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        nt.links.new(mix.outputs[2], tl.inputs["Color"])
        m1 = nt.nodes.new("ShaderNodeMixShader")
        m1.inputs[0].default_value = s["transl"]
        nt.links.new(b.outputs["BSDF"], m1.inputs[1])
        nt.links.new(tl.outputs["BSDF"], m1.inputs[2])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        m2 = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(t.outputs["Alpha"], m2.inputs[0])
        nt.links.new(tr.outputs["BSDF"], m2.inputs[1])
        nt.links.new(m1.outputs["Shader"], m2.inputs[2])
        nt.links.new(m2.outputs["Shader"], out.inputs["Surface"])
    elif s.get("alpha"):
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if s.get("alpha"):
        try:
            m.surface_render_method = "DITHERED"
        except Exception:
            pass
    MATS[name] = m
    return m


class Builder:
    def __init__(self):
        self.d = {}

    def slot(self, m):
        return self.d.setdefault(m, dict(v=[], f=[]))

    def face(self, m, pts, uv=None, smooth=False):
        s = self.slot(m)
        base = len(s["v"])
        s["v"].extend(pts)
        s["f"].append((tuple(range(base, base + len(pts))), uv, smooth))

    def box(self, m, x0, y0, z0, x1, y1, z1, skip=()):
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces = {"bottom": (0, 3, 2, 1), "top": (4, 5, 6, 7), "front": (0, 1, 5, 4), "right": (1, 2, 6, 5), "back": (2, 3, 7, 6), "left": (3, 0, 4, 7)}
        for k, f in faces.items():
            if k not in skip:
                self.face(m, [v[i] for i in f])

    def quad(self, m, p0, p1, p2, p3, uv=None):
        self.face(m, [p0, p1, p2, p3], uv)

    def tube(self, m, cx, cy, z0, r0, r1, h, seg=8, tile=1.0, xform=None):
        circ = 2 * math.pi * max(r0, r1)
        for i in range(seg):
            j = (i + 1) % seg
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * j / seg
            pts = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z0), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z0),
                   (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z0 + h), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z0 + h)]
            if xform is not None:
                pts = [tuple(xform @ Vector(p)) for p in pts]
            u0, u1 = i / seg * circ / tile, (i + 1) / seg * circ / tile
            self.face(m, pts, [(u0, 0), (u1, 0), (u1, h / tile), (u0, h / tile)], True)

    def card(self, m, base, up, side, length, width, centered=False, vmin=0.0, flip=False):
        up = Vector(up).normalized()
        side = Vector(side).normalized()
        base = Vector(base)
        if centered:
            base = base - up * length / 2
        p0 = base - side * width / 2
        p1 = base + side * width / 2
        self.face(m, [tuple(p0), tuple(p1), tuple(p1 + up * length), tuple(p0 + up * length)], [(1, vmin), (0, vmin), (0, 1), (1, 1)] if flip else [(0, vmin), (1, vmin), (1, 1), (0, 1)])

    def ico(self, m, cx, cy, cz, rx, ry, rz, sub=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        for f in bm.faces:
            self.face(m, [(cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz) for v in f.verts], None, True)
        bm.free()

    def build(self, name):
        out = {}
        for m, s in self.d.items():
            me = bpy.data.meshes.new(f"{name}_{m}")
            faces = [f[0] for f in s["f"]]
            me.from_pydata(s["v"], [], faces)
            me.update()
            me.materials.append(mat(m))
            tile = SPECS[m]["tile"]
            uvl = me.uv_layers.new(name="UVMap")
            for p, (fi, uv, sm) in zip(me.polygons, s["f"]):
                p.use_smooth = sm
                if uv is None:
                    pts = [Vector(s["v"][i]) for i in fi]
                    n = Vector((0, 0, 0))
                    for k in range(len(pts)):
                        a, b2 = pts[k], pts[(k + 1) % len(pts)]
                        n += Vector(((a.y - b2.y) * (a.z + b2.z), (a.z - b2.z) * (a.x + b2.x), (a.x - b2.x) * (a.y + b2.y)))
                    ax = max(range(3), key=lambda i: abs(n[i]))
                    pair = {2: (0, 1), 1: (0, 2), 0: (1, 2)}[ax]
                    uvs = [(pts[k][pair[0]] / tile, pts[k][pair[1]] / tile) for k in range(len(pts))]
                else:
                    uvs = uv
                for li, uvv in zip(p.loop_indices, uvs):
                    uvl.data[li].uv = uvv
            out[m] = me
        return out


def tri_count(meshes):
    return sum(len(p.vertices) - 2 for me in meshes.values() for p in me.polygons)


def spawn(meshes, name, loc=(0, 0, 0), rot=0.0, scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    for m, me in meshes.items():
        o = bpy.data.objects.new(f"{name}_{m}", me)
        o.location = loc
        o.rotation_euler = (0, 0, rot)
        o.scale = scale
        scene.collection.objects.link(o)


CAM_X, CAM_Y, CAM_Z = 0.18, -5.2, 1.5
PATH_Y0, PATH_Y1 = -8.0, -1.7
HEDGE_Y, FENCE_Y = 0.0, 0.4
POND_Y0, POND_Y1 = 0.6, 12.2
FAR_LAWN_END = 16.0
POND_X0, POND_X1 = -30.0, 32.0
WATER_Z = -0.12
FAR_HEDGE_Y, FAR_FENCE_Y = 13.3, 12.7
LAND_X0, LAND_X1 = -110.0, 110.0
LAND_Y0, LAND_Y1 = -8.0, 80.0
PATH_X0, PATH_X1 = -12.0, 12.0

S = Builder()
S.quad("path", (PATH_X0, PATH_Y0, 0), (PATH_X1, PATH_Y0, 0), (PATH_X1, PATH_Y1, 0), (PATH_X0, PATH_Y1, 0))
S.quad("road", (LAND_X0, PATH_Y0, 0), (PATH_X0, PATH_Y0, 0), (PATH_X0, PATH_Y1, 0), (LAND_X0, PATH_Y1, 0))
S.quad("road", (PATH_X1, PATH_Y0, 0), (LAND_X1, PATH_Y0, 0), (LAND_X1, PATH_Y1, 0), (PATH_X1, PATH_Y1, 0))
S.quad("grass", (LAND_X0, PATH_Y1, 0), (LAND_X1, PATH_Y1, 0), (LAND_X1, POND_Y0, 0), (LAND_X0, POND_Y0, 0))
S.quad("bed", (LAND_X0, POND_Y0, -0.8), (LAND_X1, POND_Y0, -0.8), (LAND_X1, POND_Y1, -0.8), (LAND_X0, POND_Y1, -0.8))
S.quad("grass_far", (LAND_X0, POND_Y0, 0), (POND_X0, POND_Y0, 0), (POND_X0, POND_Y1, 0), (LAND_X0, POND_Y1, 0))
S.quad("grass_far", (POND_X1, POND_Y0, 0), (LAND_X1, POND_Y0, 0), (LAND_X1, POND_Y1, 0), (POND_X1, POND_Y1, 0))
S.quad("grass_far", (LAND_X0, POND_Y1, 0), (LAND_X1, POND_Y1, 0), (LAND_X1, FAR_LAWN_END, 0), (LAND_X0, FAR_LAWN_END, 0))
S.quad("plaza", (LAND_X0, FAR_LAWN_END, 0), (LAND_X1, FAR_LAWN_END, 0), (LAND_X1, LAND_Y1, 0), (LAND_X0, LAND_Y1, 0))

bx, by = 0.0, -2.37
x0, x1 = bx - 0.66, bx + 0.66
y0, y1 = by - 0.225, by + 0.225
S.box("wood", x0, y0, 0, x0 + 0.22, y1, 0.37, skip=("bottom",))
S.box("wood", x1 - 0.22, y0, 0, x1, y1, 0.37, skip=("bottom",))
S.box("wood", x0 - 0.02, y0 - 0.02, 0.37, x1 + 0.02, y1 + 0.02, 0.45, skip=("bottom",))
for yy in (y0 + 0.17, y0 + 0.36):
    S.box("dark", x0 + 0.01, yy - 0.004, 0.452, x1 - 0.01, yy + 0.004, 0.456, skip=("bottom", "left", "right"))
for (a0, a1, b0, b1, tz) in [(POND_X0 - 0.5, POND_X1 + 0.5, POND_Y0 - 0.5, POND_Y0, 0.14), (POND_X0 - 0.5, POND_X1 + 0.5, POND_Y1, POND_Y1 + 0.5, 0.2),
                             (POND_X0 - 0.5, POND_X0, POND_Y0, POND_Y1, 0.1), (POND_X1, POND_X1 + 0.5, POND_Y0, POND_Y1, 0.1)]:
    S.box("concrete", a0, b0, -0.8, a1, b1, tz, skip=("bottom",))
S.quad("concrete", (PATH_X0, -2.05, 0.002), (PATH_X1, -2.05, 0.002), (PATH_X1, -1.7, 0.002), (PATH_X0, -1.7, 0.002))
S.box("concrete_dark", POND_X0 - 0.5, POND_Y1 + 0.5, 0.0, POND_X1 + 0.5, POND_Y1 + 0.6, 0.12, skip=("bottom", "back"))
for yy in (FAR_FENCE_Y,):
    for zz in (0.98, 0.52):
        S.box("rail", POND_X0, yy - 0.012, zz, POND_X1, yy + 0.012, zz + 0.025, skip=("bottom",))

tent_x0, tent_x1, tent_yc, tent_r, tent_z0 = -9.6, -0.4, 21.0, 1.9, 0.35
S.box("plinth", tent_x0 - 0.2, tent_yc - tent_r - 0.3, 0.0, tent_x1 + 0.2, tent_yc + tent_r + 0.3, tent_z0, skip=("bottom",))
ARC = 14


def arc_pt(x, k, r):
    t = math.pi * k / ARC
    return (x, tent_yc - r * math.cos(t), tent_z0 + r * math.sin(t))


for k in range(ARC):
    S.quad("tent_glass", arc_pt(tent_x0, k, tent_r), arc_pt(tent_x1, k, tent_r), arc_pt(tent_x1, k + 1, tent_r), arc_pt(tent_x0, k + 1, tent_r),
           uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
for xe in (tent_x0, tent_x1):
    for k in range(ARC):
        S.face("tent_glass", [(xe, tent_yc, tent_z0), arc_pt(xe, k, tent_r), arc_pt(xe, k + 1, tent_r)], uv=[(0, 0), (1, 0), (1, 1)])
rx = tent_x0
while rx <= tent_x1 + 0.01:
    for k in range(ARC):
        for (ra, rb, xa_, xb_) in ((tent_r + 0.07, tent_r + 0.07, rx - 0.05, rx + 0.05), (tent_r + 0.01, tent_r + 0.07, rx - 0.05, rx - 0.05), (tent_r + 0.07, tent_r + 0.01, rx + 0.05, rx + 0.05)):
            S.quad("tent_white", arc_pt(xa_, k, ra), arc_pt(xb_, k, rb), arc_pt(xb_, k + 1, rb), arc_pt(xa_, k + 1, ra))
    rx += 0.92
for kk in (3, 7, 11):
    S.quad("tent_white", arc_pt(tent_x0, kk, tent_r + 0.075), arc_pt(tent_x1, kk, tent_r + 0.075), arc_pt(tent_x1, kk, tent_r + 0.03), arc_pt(tent_x0, kk, tent_r + 0.03))
pk_x0, pk_x1, pk_y0, pk_y1 = 5.5, 19.5, 22.0, 30.0
S.box("pink", pk_x0, pk_y0, 0, pk_x1, pk_y1, 5.4, skip=("bottom", "back"))
S.box("pink_trim", pk_x0 - 0.15, pk_y0 - 0.15, 5.0, pk_x1 + 0.15, pk_y1, 5.6, skip=("bottom", "back"))
xm = (pk_x0 + pk_x1) / 2
S.face("pink", [(pk_x0, pk_y0 + 1.0, 5.6), (pk_x1, pk_y0 + 1.0, 5.6), (pk_x1, pk_y0 + 1.0, 5.6)] if False else [(pk_x0, pk_y0 + 1, 5.6), (pk_x1, pk_y0 + 1, 5.6), (xm, pk_y0 + 1, 7.0)])
S.face("roof", [(pk_x0, pk_y0 + 1, 5.6), (xm, pk_y0 + 1, 7.0), (xm, pk_y1, 7.0), (pk_x0, pk_y1, 5.6)])
S.face("roof", [(pk_x1, pk_y0 + 1, 5.6), (pk_x1, pk_y1, 5.6), (xm, pk_y1, 7.0), (xm, pk_y0 + 1, 7.0)])
S.box("pink", pk_x1 - 3.5, pk_y0 + 2.0, 5.6, pk_x1 - 1.5, pk_y0 + 4.0, 8.0, skip=("bottom",))
S.box("shop_a", -30.0, 29.0, 0, -10.0, 36.0, 4.2, skip=("bottom", "back"))
S.box("shop_b", -10.0, 31.0, 0, -7.5, 37.0, 5.6, skip=("bottom", "back"))
S.box("awning", -28.0, 28.6, 2.6, -14.0, 29.0, 2.95, skip=("bottom",))
S.box("awning", -13.0, 28.6, 2.6, -10.2, 29.0, 2.95, skip=("bottom",))
S.box("dark", -30.0, 28.9, 0.0, -10.0, 29.0, 0.9, skip=("bottom", "back", "left", "right", "top"))
towers = [("tw2_a", -36.0, -22.0, 40.0, 50.0, 48.0), ("tw2_b", -24.0, -10.0, 44.0, 54.0, 56.0), ("tw2_c", -12.0, -2.0, 46.0, 56.0, 42.0),
          ("tw2_a", 4.0, 18.0, 60.0, 70.0, 44.0), ("tw2_b", 26.0, 40.0, 56.0, 66.0, 50.0), ("tw_a", -40.0, -26.0, 52.0, 62.0, 46.0), ("tw_c", -22.0, -13.4, 50.0, 60.0, 40.0), ("tw_d", -13.4, -8.0, 52.0, 60.0, 36.0),
          ("tw_b", 2.0, 14.0, 76.0, 86.0, 20.0), ("tw_d", 16.0, 34.0, 72.0, 84.0, 18.0), ("tw_a", 36.0, 50.0, 60.0, 70.0, 26.0),
          ("tw2_a", -56.0, -42.0, 34.0, 44.0, 30.0), ("tw_c", -75.0, -58.0, 30.0, 40.0, 38.0), ("tw_b", -100.0, -80.0, 40.0, 52.0, 44.0),
          ("tw_d", 52.0, 68.0, 30.0, 40.0, 34.0), ("tw2_b", 70.0, 88.0, 36.0, 48.0, 46.0), ("tw_a", 90.0, 108.0, 30.0, 42.0, 30.0)]
for (mn, a0, a1, b0, b1, h) in towers:
    S.box(mn, a0, b0, 0, a1, b1, h, skip=("bottom", "back"))
def arch_window(mname, xa, xb, y, z0, z1, frame=0.12):
    r = (xb - xa) / 2
    xc = xa + r
    for (m_, rr, yy, zb) in (("pink_trim", r + frame, y - 0.02, z0 - frame), (mname, r, y - 0.04, z0)):
        pts = [(xc - rr, yy, zb), (xc + rr, yy, zb)]
        for k in range(13):
            t = math.pi * k / 12
            pts.append((xc + rr * math.cos(t), yy, z1 + rr * math.sin(t)))
        S.face(m_, pts)
    yb, hw = y - 0.06, 0.035
    S.quad("pink_trim", (xc - hw, yb, z0), (xc + hw, yb, z0), (xc + hw, yb, z1 + r), (xc - hw, yb, z1 + r))
    S.quad("pink_trim", (xc - r, yb, z1 - hw), (xc + r, yb, z1 - hw), (xc + r, yb, z1 + hw), (xc - r, yb, z1 + hw))


for k in range(4):
    arch_window("win_arch", pk_x0 + 1.4 + k * 3.0, pk_x0 + 3.2 + k * 3.0, pk_y0, 0.6, 2.4)
arch_window("win_arch", pk_x1 - 3.3, pk_x1 - 1.7, pk_y0 + 2.0, 6.4, 7.0)
S.box("pink_trim", pk_x0 + 1.2, pk_y0 + 0.8, 5.6, pk_x0 + 4.8, pk_y0 + 0.95, 6.7, skip=("bottom",))
for k in range(5):
    S.quad("win", (pk_x0 + 1.1 + k * 2.8, pk_y0 - 0.03, 3.4), (pk_x0 + 2.1 + k * 2.8, pk_y0 - 0.03, 3.4), (pk_x0 + 2.1 + k * 2.8, pk_y0 - 0.03, 4.4), (pk_x0 + 1.1 + k * 2.8, pk_y0 - 0.03, 4.4))
for k in range(6):
    S.quad("win", (-28.0 + k * 3.0, 28.85, 1.0), (-26.6 + k * 3.0, 28.85, 1.0), (-26.6 + k * 3.0, 28.85, 2.3), (-28.0 + k * 3.0, 28.85, 2.3))
static_meshes = S.build("static")
tg = next(n_ for n_ in bpy.data.materials["tent_glass"].node_tree.nodes if n_.type == "BSDF_PRINCIPLED")
tg.inputs["Transmission Weight"].default_value = 0.65
tg.inputs["Roughness"].default_value = 0.3


def glass_vary(mname, by_pos=False):
    m = bpy.data.materials.get(mname)
    if m is None:
        return
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    base = next(n for n in nt.nodes if n.type == "MIX")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = (0.34, 0.34, 0.3) if by_pos else (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["Object" if by_pos else "UV"], sc.inputs[0])
    fl = nt.nodes.new("ShaderNodeVectorMath")
    fl.operation = "FLOOR"
    nt.links.new(sc.outputs[0], fl.inputs[0])
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    nt.links.new(fl.outputs[0], wn.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    els = rp.color_ramp.elements
    stops = [(0.0, (0.035, 0.045, 0.055)), (0.35, (0.1, 0.13, 0.16)), (0.65, (0.2, 0.24, 0.27)), (0.85, (0.27, 0.28, 0.29)), (0.93, (0.36, 0.32, 0.27)), (1.0, (0.42, 0.41, 0.38))]
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p_, c_ in stops[1:-1]:
        e_ = els.new(p_)
        e_.color = (*c_, 1)
    nt.links.new(wn.outputs["Value"], rp.inputs["Fac"])
    if by_pos:
        mask = None
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.2
        ns.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nm_ = nt.nodes.new("ShaderNodeMix")
        nm_.data_type = "RGBA"
        nm_.blend_type = "MULTIPLY"
        nm_.inputs[0].default_value = 1.0
        nt.links.new(rp.outputs["Color"], nm_.inputs[6])
        nsr = nt.nodes.new("ShaderNodeMapRange")
        nsr.inputs["To Min"].default_value = 0.45
        nsr.inputs["To Max"].default_value = 1.5
        nt.links.new(ns.outputs["Fac"], nsr.inputs["Value"])
        nt.links.new(nsr.outputs["Result"], nm_.inputs[7])
        rp_out = nm_.outputs[2]
    else:
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(tx.outputs["Color"], bw.inputs["Color"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.3
        mr.inputs["From Max"].default_value = 0.45
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(bw.outputs["Val"], mr.inputs["Value"])
        mask = mr.outputs["Result"]
        rp_out = rp.outputs["Color"]
    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type = "RGBA"
    nt.links.new(base.outputs[2], cm.inputs[6])
    nt.links.new(rp_out, cm.inputs[7])
    rm = nt.nodes.new("ShaderNodeMix")
    rm.inputs[2].default_value = b.inputs["Roughness"].default_value
    rm.inputs[3].default_value = 0.05
    if mask is None:
        cm.inputs[0].default_value = 0.85
        rm.inputs[0].default_value = 1.0
    else:
        nt.links.new(mask, cm.inputs[0])
        nt.links.new(mask, rm.inputs[0])
    nt.links.new(cm.outputs[2], b.inputs["Base Color"])
    nt.links.new(rm.outputs[0], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.7


for mn_ in ("tw_a", "tw_b", "tw_c", "tw_d", "tw2_a", "tw2_b", "tw2_c"):
    glass_vary(mn_)
for mn_ in ("win", "win_arch"):
    glass_vary(mn_, by_pos=True)
spawn(static_meshes, "static")
print("static tris", tri_count(static_meshes))

pine_meshes = {"wood": bpy.data.meshes["TPL_pine_wood"], "leaves": bpy.data.meshes["TPL_pine_twig"]}
tsm_meshes = {"wood": bpy.data.meshes["TPL_tsm_wood"], "leaves": bpy.data.meshes["TPL_tsm_leaves"]}
HB = Builder()
for k in range(7):
    HB.tube("stem", -0.5 + k * 0.17, ((k * 37) % 10 - 5) * 0.012, 0, 0.011, 0.006, 0.7, seg=3, tile=0.5)
for k in range(2):
    ang = (k - 0.5) * 0.5
    side = Vector((math.cos(ang), math.sin(ang), 0))
    HB.card("hedge", (-0.3 + k * 0.6, 0.06 * (k * 2 - 1), 0.47), (0, 0, 1), side, 0.42, 0.95, vmin=0.5, flip=(k == 1))
hedge_meshes = HB.build("tpl_hedge")
HN = Builder()
rngh = random.Random(17)
for c in range(4):
    cx = -0.45 + c * 0.3 + rngh.uniform(-0.06, 0.06)
    cy = rngh.uniform(-0.04, 0.04)
    ns = rngh.randint(3, 5)
    for k in range(ns):
        hx = cx + rngh.uniform(-0.025, 0.025)
        hy = cy + rngh.uniform(-0.025, 0.025)
        hh = rngh.uniform(0.3, 0.6)
        fan = (k - (ns - 1) / 2) * 0.13 + rngh.uniform(-0.05, 0.05)
        lean = Matrix.Translation((hx, hy, 0)) @ Matrix.Rotation(rngh.uniform(-0.14, 0.14), 4, "X") @ Matrix.Rotation(fan, 4, "Y") @ Matrix.Translation((-hx, -hy, 0))
        HN.tube("stem", hx, hy, 0, 0.009, 0.0035, hh, seg=3, tile=0.5, xform=lean)
for k in range(90):
    ang = rngh.uniform(-0.8, 0.8)
    side = Vector((math.cos(ang), math.sin(ang), 0))
    up = Vector((rngh.uniform(-0.45, 0.45), rngh.uniform(-0.3, 0.3), 1.0))
    sz = rngh.uniform(0.24, 0.4)
    zc = 0.22 + 0.42 * rngh.random() ** 0.6
    HN.card("hleaf_a" if k % 3 else "hleaf_b", (rngh.uniform(-0.62, 0.62), rngh.uniform(-0.12, 0.12), zc), up, side, sz, sz, centered=True, flip=(k % 2 == 0))
near_hedge_meshes = HN.build("tpl_hedge_near")
NR = Builder()
NEAR_RAIL_Y = 0.32
NR.box("rail", POND_X0, NEAR_RAIL_Y - 0.008, 1.06, POND_X1, NEAR_RAIL_Y + 0.008, 1.075, skip=("bottom",))
for zz in (0.3, 0.48, 0.66, 0.84):
    NR.box("rail", POND_X0, NEAR_RAIL_Y - 0.003, zz, POND_X1, NEAR_RAIL_Y + 0.003, zz + 0.006, skip=("bottom",))
x = POND_X0
while x <= POND_X1 + 0.01:
    NR.box("rail", x - 0.009, NEAR_RAIL_Y - 0.009, 0.14, x + 0.009, NEAR_RAIL_Y + 0.009, 1.06, skip=("bottom",))
    x += 2.5

P = Builder()
P.tube("rail", 0, 0, 0, 0.02, 0.02, 1.02, seg=6, tile=0.5)
post_meshes = P.build("tpl_post")

LM = Builder()
LM.tube("lamp", 0, 0, 0, 0.07, 0.05, 4.6, seg=6, tile=0.5)
LM.ico("lamp", 0, 0, 4.65, 0.22, 0.22, 0.16, 1)
lamp_meshes = LM.build("tpl_lamp")

MH = Builder()
MH.ico("bird_dark", 0, 0, 0.06, 0.17, 0.095, 0.085, 3)
MH.ico("bird_dark", 0.12, 0, 0.12, 0.06, 0.045, 0.07, 3)
MH.ico("bird_dark", 0.17, 0, 0.17, 0.05, 0.04, 0.06, 3)
MH.ico("bird_light", -0.17, 0, 0.1, 0.04, 0.035, 0.03, 1)
MH.ico("bird_red", 0.2, 0, 0.2, 0.025, 0.02, 0.03, 1)
MH.ico("bird_yellow", 0.235, 0, 0.17, 0.025, 0.012, 0.012, 1)
moor_meshes = MH.build("tpl_moor")

E = Builder()
ISLANDS = [(-9.0, 10.2, 2.8, 1.2), (15.0, 10.3, 2.4, 1.1)]
rng3 = random.Random(9)
for (ix, iy, iw, idp) in ISLANDS:
    E.box("float", ix - iw / 2, iy - idp / 2, -0.56, ix + iw / 2, iy + idp / 2, -0.02, skip=("bottom",))
    for k in range(10):
        rx = ix - iw / 2 + 0.3 + (iw - 0.6) * (k / 9)
        ry = iy + rng3.uniform(-0.3, 0.3)
        E.tube("stem", rx, ry, -0.02, 0.02, 0.005, rng3.uniform(0.5, 0.9), seg=3, tile=0.5)
    for dx in (-0.8, 0.0, 0.8):
        E.card("reed", (ix + dx, iy, -0.02), (0, 0, 1), (1, 0.3, 0), 0.65, 0.9)
        E.card("reed", (ix + dx, iy, -0.02), (0, 0, 1), (-0.3, 1, 0), 0.65, 0.9)
kx, ky, kz = -4.0, FAR_FENCE_Y, 1.02
E.ico("bird_blue", kx, ky, kz + 0.06, 0.06, 0.04, 0.05, 1)
E.ico("bird_orange", kx - 0.005, ky - 0.025, kz + 0.05, 0.045, 0.028, 0.04, 1)
E.ico("bird_blue", kx - 0.055, ky, kz + 0.11, 0.035, 0.03, 0.035, 1)
E.ico("bird_dark", kx - 0.1, ky, kz + 0.11, 0.03, 0.008, 0.008, 1)
wx, wy, wz = -8.4, 10.25, -0.02
E.ico("bird_dark", wx, wy, wz + 0.12, 0.13, 0.075, 0.08, 2)
E.ico("bird_light", wx - 0.07, wy - 0.03, wz + 0.13, 0.08, 0.04, 0.07, 1)
E.ico("bird_dark", wx - 0.14, wy, wz + 0.22, 0.045, 0.035, 0.05, 1)
E.ico("bird_yellow", wx - 0.19, wy, wz + 0.225, 0.03, 0.01, 0.01, 1)
eco_meshes = E.build("eco")
spawn(eco_meshes, "eco")

trees = [("pine", 1.96, -1.05, 1.2, 0.0), ("pine", 16.0, -1.0, 0.8, 1.0)]
for (x, y, s) in [(-9.0, -3.5, 1.0), (-14.5, -2.0, 1.1), (-20.0, -3.0, 1.1), (10.0, -3.0, 1.0)]:
    trees.append(("round", x, y, s, random.uniform(0, 6.28)))
x = -62.0
while x < 64.0:
    trees.append(("round", x + random.uniform(-1, 1), 15.0 + random.uniform(-0.8, 2.0), random.uniform(0.85, 1.25), random.uniform(0, 6.28)))
    x += random.uniform(4.2, 6.0)
for (x, y, s) in [(-4.0, 31.0, 1.3), (3.0, 29.0, 1.2), (26.0, 30.0, 1.4), (-20.0, 38.0, 1.5), (30.0, 40.0, 1.6)]:
    trees.append(("round", x, y, s, random.uniform(0, 6.28)))


def droop(src, name, k=0.26, cap=3.2, z0=2.5, z1=4.5, floor=None, oz=-1.44, sc=1.2):
    base = bpy.data.meshes[src]
    co = np.empty(len(base.vertices) * 3, np.float32)
    base.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    t = np.clip((co[:, 2] - z0) / (z1 - z0), 0, 1)
    co[:, 2] -= np.minimum(k * (co[:, 0] ** 2 + co[:, 1] ** 2), cap) * t * t * (3 - 2 * t)
    bm = bmesh.new()
    bm.from_mesh(base)
    bm.verts.ensure_lookup_table()
    for v, c in zip(bm.verts, co):
        v.co = c
    if floor is not None:
        lim = (floor - oz) / sc
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(v.co.z for v in f.verts) < lim], context="FACES")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in base.materials:
        me.materials.append(m)
    return me


big_pine = {"wood": droop("TPL_pine_wood", "pine_big_wood"), "leaves": droop("TPL_pine_twig", "pine_big_twig", floor=2.1)}
big_pine_extra = {"leaves": big_pine["leaves"]}
for (t, x, y, s, r) in trees:
    if t == "pine" and s == 1.2:
        spawn(big_pine, "tree", (x, y, -1.2 * s), r, s)
        for rr in (1.05, 2.1, 4.2):
            spawn(big_pine_extra, "tree_extra", (x, y, -1.2 * s), r + rr, s)
    elif t == "pine":
        spawn(pine_meshes, "tree", (x, y, -1.2 * s), r, s)
    else:
        spawn(tsm_meshes, "tree", (x, y, 0), r, s * 1.45)
spawn(tsm_meshes, "curved", (-14.0, -0.5, 0), math.pi / 2, 1.25)

x = POND_X0 + 0.5
n = 0
while x < POND_X1:
    spawn(near_hedge_meshes, "hedge", (x, HEDGE_Y, 0), ((n * 7) % 5 - 2) * 0.05, (1, 1, 1.0 + ((n * 3) % 4) * 0.05))
    x += 1.15
    n += 1
spawn(NR.build("near_rail"), "near_rail")
x = POND_X0 + 0.5
while x < POND_X1:
    spawn(hedge_meshes, "hedge", (x, FAR_HEDGE_Y, 0), 0.0 + ((n * 7) % 5 - 2) * 0.08, (1, 1, 0.6))
    x += 1.3
    n += 1
x = POND_X0
while x <= POND_X1 + 0.01:
    spawn(post_meshes, "post", (x, FAR_FENCE_Y, 0))
    x += 2.0
for (x, y) in [(-8.7, 16.2), (0.74, 16.2), (5.2, 16.2), (7.0, 16.2), (14.0, 16.2), (21.0, 16.2), (27.0, 16.2)]:
    spawn(lamp_meshes, "lamp", (x, y, 0), 0.0, (1, 1, 0.7))
for (x, y, r) in [(-1.0, 8.4, 0.5), (6.5, 9.2, 3.4), (-9.4, 10.1, 2.0)]:
    spawn(moor_meshes, "moorhen", (x, y, WATER_Z - 0.03), r)
for o_ in scene.objects:
    if o_.name.startswith("moorhen"):
        o_.hide_render = True

wm = bpy.data.materials.new("water")
wm.use_nodes = True
wn = wm.node_tree
for n_ in list(wn.nodes):
    wn.nodes.remove(n_)
w_out = wn.nodes.new("ShaderNodeOutputMaterial")
w_gl = wn.nodes.new("ShaderNodeBsdfGlossy")
w_gl.inputs["Color"].default_value = (0.5, 0.52, 0.44, 1)
w_gl.inputs["Roughness"].default_value = 0.04
w_df = wn.nodes.new("ShaderNodeBsdfDiffuse")
w_df.inputs["Color"].default_value = (0.06, 0.07, 0.05, 1)
w_lw = wn.nodes.new("ShaderNodeLayerWeight")
w_lw.inputs["Blend"].default_value = 0.5
w_tc = wn.nodes.new("ShaderNodeTexCoord")
w_mp = wn.nodes.new("ShaderNodeMapping")
w_mp.inputs["Scale"].default_value = (0.8, 6.0, 1.0)
w_ns = wn.nodes.new("ShaderNodeTexNoise")
w_ns.inputs["Scale"].default_value = 9.0
w_ns.inputs["Detail"].default_value = 6.0
w_bp = wn.nodes.new("ShaderNodeBump")
w_bp.inputs["Strength"].default_value = 0.1
wn.links.new(w_tc.outputs["Object"], w_mp.inputs["Vector"])
wn.links.new(w_mp.outputs["Vector"], w_ns.inputs["Vector"])
wn.links.new(w_ns.outputs["Fac"], w_bp.inputs["Height"])
w_mx = wn.nodes.new("ShaderNodeMixShader")
wn.links.new(w_lw.outputs["Fresnel"], w_mx.inputs[0])
wn.links.new(w_df.outputs["BSDF"], w_mx.inputs[1])
wn.links.new(w_gl.outputs["BSDF"], w_mx.inputs[2])
wn.links.new(w_bp.outputs["Normal"], w_gl.inputs["Normal"])
wn.links.new(w_mx.outputs["Shader"], w_out.inputs["Surface"])
wme = bpy.data.meshes.new("water")
wme.from_pydata([(POND_X0, POND_Y0, WATER_Z), (POND_X1, POND_Y0, WATER_Z), (POND_X1, POND_Y1, WATER_Z), (POND_X0, POND_Y1, WATER_Z)], [], [(0, 1, 2, 3)])
wme.materials.append(wm)
wo = bpy.data.objects.new("water", wme)
scene.collection.objects.link(wo)

PANO_LON, PANO_LAT0, PANO_LAT1 = 68.0, -28.0, 22.0
cam_d = bpy.data.cameras.new("cam")
cam_d.type = "PANO"
cam_d.panorama_type = "EQUIRECTANGULAR"
cam_d.longitude_min, cam_d.longitude_max = math.radians(-PANO_LON), math.radians(PANO_LON)
cam_d.latitude_min, cam_d.latitude_max = math.radians(PANO_LAT0), math.radians(PANO_LAT1)
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
cam.location = (CAM_X, CAM_Y, CAM_Z)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
scene.camera = cam

sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = 13
sun_d.angle = math.radians(2.5)
sun_d.color = (1.0, 0.95, 0.85)
sun = bpy.data.objects.new("sun", sun_d)
scene.collection.objects.link(sun)
sun.rotation_euler = Vector((0.6, 0.1, -0.5)).normalized().to_track_quat("-Z", "Y").to_euler()

w = scene.world
nt = w.node_tree
env = next(n_ for n_ in nt.nodes if n_.type == "TEX_ENVIRONMENT")
for n_ in [x_ for x_ in nt.nodes if x_.type in ("TEX_SKY", "MIX")]:
    nt.nodes.remove(n_)
env.image = bpy.data.images["greenwich_park_03_1k"]
scene.view_settings.look = "None"
if not any(n_.type == "MAPPING" for n_ in nt.nodes):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(180))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
bgn = next(n_ for n_ in nt.nodes if n_.type == "BACKGROUND")
nt.links.new(env.outputs["Color"], bgn.inputs["Color"])
bgn.inputs["Strength"].default_value = 0.38
if not any(n_.type == "LIGHT_PATH" for n_ in nt.nodes):
    out_n = next(n_ for n_ in nt.nodes if n_.type == "OUTPUT_WORLD")
    lp = nt.nodes.new("ShaderNodeLightPath")
    bs = nt.nodes.new("ShaderNodeBackground")
    bs.inputs["Color"].default_value = (0.92, 0.94, 0.94, 1)
    bs.inputs["Strength"].default_value = 1.1
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], ms.inputs[0])
    nt.links.new(bgn.outputs["Background"], ms.inputs[1])
    nt.links.new(bs.outputs["Background"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out_n.inputs["Surface"])
bs = next(n_ for n_ in nt.nodes if n_.type == "BACKGROUND" and n_ != bgn)
bs.inputs["Color"].default_value = (0.92, 0.94, 0.94, 1)
bs.inputs["Strength"].default_value = 1.1
scene.view_settings.exposure = 0.8

for mn_, col_ in (("stem", (0.11, 0.09, 0.055, 1)), ("rail", (0.05, 0.055, 0.055, 1))):
    nt_ = bpy.data.materials[mn_].node_tree
    mx_ = next(x_ for x_ in nt_.nodes if x_.type == "MIX")
    for l_ in list(nt_.links):
        if l_.to_node == mx_ and l_.to_socket == mx_.inputs[6]:
            nt_.links.remove(l_)
    mx_.inputs[6].default_value = (1, 1, 1, 1)
    mx_.inputs[7].default_value = col_

cmat = bpy.data.materials.new("canopy_mat")
cmat.use_nodes = True
cn = cmat.node_tree
for n_ in list(cn.nodes):
    cn.nodes.remove(n_)
c_out = cn.nodes.new("ShaderNodeOutputMaterial")
c_tr = cn.nodes.new("ShaderNodeBsdfTransparent")
c_df = cn.nodes.new("ShaderNodeBsdfDiffuse")
c_mx = cn.nodes.new("ShaderNodeMixShader")
c_ns = cn.nodes.new("ShaderNodeTexNoise")
c_ns.inputs["Scale"].default_value = 2.2
c_ns.inputs["Detail"].default_value = 6.0
c_ns.inputs["Roughness"].default_value = 0.7
c_cr = cn.nodes.new("ShaderNodeValToRGB")
c_cr.color_ramp.elements[0].position = 0.49
c_cr.color_ramp.elements[1].position = 0.51
cn.links.new(c_ns.outputs["Fac"], c_cr.inputs["Fac"])
cn.links.new(c_cr.outputs["Color"], c_mx.inputs[0])
cn.links.new(c_tr.outputs["BSDF"], c_mx.inputs[1])
cn.links.new(c_df.outputs["BSDF"], c_mx.inputs[2])
cn.links.new(c_mx.outputs["Shader"], c_out.inputs["Surface"])
rngc = random.Random(21)
for k in range(14):
    cm = bpy.data.meshes.new("canopy")
    hs = 2.2
    cm.from_pydata([(-hs, -hs, 0), (hs, -hs, 0), (hs, hs, 0), (-hs, hs, 0)], [], [(0, 1, 2, 3)])
    cm.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0.5, 1, 0.5, 1, 1, 0, 1])
    cm.materials.append(cmat)
    co = bpy.data.objects.new("canopy", cm)
    co.location = (rngc.uniform(-16, 5), rngc.uniform(-4.5, 0.5), rngc.uniform(6.0, 8.0))
    co.rotation_euler = (rngc.uniform(-0.3, 0.3), rngc.uniform(-0.3, 0.3), rngc.uniform(0, 6.28))
    co.scale = (rngc.uniform(0.9, 1.6),) * 3
    co.visible_camera = False
    co.visible_diffuse = False
    co.visible_glossy = False
    co.visible_transmission = False
    co.visible_volume_scatter = False
    scene.collection.objects.link(co)

hz = bpy.data.materials.new("haze")
hz.use_nodes = True
hn = hz.node_tree
for n_ in list(hn.nodes):
    hn.nodes.remove(n_)
ho = hn.nodes.new("ShaderNodeOutputMaterial")
hv = hn.nodes.new("ShaderNodeVolumeScatter")
hv.inputs["Color"].default_value = (0.88, 0.9, 0.92, 1)
hv.inputs["Density"].default_value = 0.005
hv.inputs["Anisotropy"].default_value = 0.25
hn.links.new(hv.outputs["Volume"], ho.inputs["Volume"])
hme = bpy.data.meshes.new("haze")
hb = bmesh.new()
bmesh.ops.create_cube(hb, size=1.0)
hb.to_mesh(hme)
hb.free()
hme.materials.append(hz)
ho_ = bpy.data.objects.new("haze", hme)
ho_.scale = (300, 260, 120)
ho_.location = (0, 142, 40)
scene.collection.objects.link(ho_)
scene.render.engine = "CYCLES"
scene.compositing_node_group = None
scene.cycles.device = "CPU"
scene.render.threads_mode = "FIXED"
scene.render.threads = 12
scene.render.resolution_x = 3872
scene.render.resolution_y = 1424
scene.render.resolution_percentage = 100
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.render.image_settings.file_format = "PNG"
from mathutils import noise as mnoise

TRUNK_X, TRUNK_Y, TRUNK_R = 1.96, -1.05, 0.27
LX0, LX1, LY0, LY1, LSTEP = -13.5, 13.8, -1.72, 0.0, 0.05


def lawn_sample(x, y):
    p = Vector((x * 0.9, y * 0.9, 0.0))
    d = math.hypot(x - TRUNK_X, y - TRUNK_Y)
    z = 0.006 + 0.018 * mnoise.noise(p * 1.3) + 0.008 * mnoise.noise(p * 5.0)
    z += 0.10 * math.exp(-max(d - TRUNK_R, 0.0) / 0.45)
    worn = mnoise.noise(Vector((x * 0.55 + 11.0, y * 0.55, 0.0))) * 0.5 + mnoise.noise(Vector((x * 2.2, y * 2.2, 5.0))) * 0.25
    soil = max(min((1.15 - d) / 0.5, 1.0), 0.0)
    soil = max(soil, min(max((worn - 0.3) / 0.15, 0.0), 1.0))
    edge = max(min((y - LY0) / 0.12, 1.0), 0.0)
    return (z + 0.022) * edge + 0.003, soil


nx = int((LX1 - LX0) / LSTEP) + 1
ny = int((LY1 - LY0) / LSTEP) + 1
lv, lsoil = [], []
for j in range(ny):
    for i in range(nx):
        x, y = LX0 + i * LSTEP, LY0 + j * LSTEP
        z, s_ = lawn_sample(x, y)
        lv.append((x, y, z))
        lsoil.append(s_)
lf = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
lme = bpy.data.meshes.new("lawn_near")
lme.from_pydata(lv, [], lf)
lme.update()
for p_ in lme.polygons:
    p_.use_smooth = True
a_soil = lme.attributes.new("soil", "FLOAT", "POINT")
a_soil.data.foreach_set("value", lsoil)
a_dens = lme.attributes.new("dens", "FLOAT", "POINT")
a_dens.data.foreach_set("value", [5500.0 * (1.0 - s_) ** 1.5 + 120.0 for s_ in lsoil])
a_tall = lme.attributes.new("tall", "FLOAT", "POINT")
a_tall.data.foreach_set("value", [1.0 + 1.1 * math.exp(-((math.hypot(v_[0] - TRUNK_X, v_[1] - TRUNK_Y) - 1.05) / 0.28) ** 2) for v_ in lv])

lm = bpy.data.materials.new("lawn_mix")
lm.use_nodes = True
ln = lm.node_tree
lb = next(n_ for n_ in ln.nodes if n_.type == "BSDF_PRINCIPLED")
lb.inputs["Roughness"].default_value = 0.95
l_tc = ln.nodes.new("ShaderNodeTexCoord")
l_gm = ln.nodes.new("ShaderNodeMapping")
l_gm.inputs["Scale"].default_value = (1 / 2.5, 1 / 2.5, 1)
l_gi = ln.nodes.new("ShaderNodeTexImage")
l_gi.image = timg("grass.png")
l_gt = ln.nodes.new("ShaderNodeMix")
l_gt.data_type = "RGBA"
l_gt.blend_type = "MULTIPLY"
l_gt.inputs[0].default_value = 1.0
l_gt.inputs[7].default_value = (0.8, 0.95, 0.55, 1)
l_sm = ln.nodes.new("ShaderNodeMapping")
l_sm.inputs["Scale"].default_value = (1 / 2.11, 1 / 2.11, 1)
soil_src = bpy.data.materials["forest_ground_06"].node_tree
l_si = ln.nodes.new("ShaderNodeTexImage")
l_si.image = next(n_ for n_ in soil_src.nodes if n_.type == "TEX_IMAGE" and any(l_.to_socket.name == "Base Color" for l_ in n_.outputs["Color"].links)).image
l_sn = ln.nodes.new("ShaderNodeTexImage")
l_sn.image = next(n_ for n_ in soil_src.nodes if n_.type == "TEX_IMAGE" and any(l_.to_node.type == "NORMAL_MAP" for l_ in n_.outputs["Color"].links)).image
l_sn.image.colorspace_settings.name = "Non-Color"
l_nm = ln.nodes.new("ShaderNodeNormalMap")
l_at = ln.nodes.new("ShaderNodeAttribute")
l_at.attribute_name = "soil"
l_mx2 = ln.nodes.new("ShaderNodeMix")
l_mx2.data_type = "RGBA"
ln.links.new(l_tc.outputs["Object"], l_gm.inputs["Vector"])
ln.links.new(l_gm.outputs["Vector"], l_gi.inputs["Vector"])
ln.links.new(l_gi.outputs["Color"], l_gt.inputs[6])
ln.links.new(l_tc.outputs["Object"], l_sm.inputs["Vector"])
ln.links.new(l_sm.outputs["Vector"], l_si.inputs["Vector"])
ln.links.new(l_sm.outputs["Vector"], l_sn.inputs["Vector"])
ln.links.new(l_sn.outputs["Color"], l_nm.inputs["Color"])
ln.links.new(l_nm.outputs["Normal"], lb.inputs["Normal"])
ln.links.new(l_at.outputs["Fac"], l_mx2.inputs[0])
ln.links.new(l_gt.outputs[2], l_mx2.inputs[6])
ln.links.new(l_si.outputs["Color"], l_mx2.inputs[7])
ln.links.new(l_mx2.outputs[2], lb.inputs["Base Color"])
lme.materials.append(lm)
lawn = bpy.data.objects.new("lawn_near", lme)
scene.collection.objects.link(lawn)

g = bpy.data.node_groups.new("lawn_scatter", "GeometryNodeTree")
g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = g.nodes.new("NodeGroupInput")
go = g.nodes.new("NodeGroupOutput")
g_na = g.nodes.new("GeometryNodeInputNamedAttribute")
g_na.data_type = "FLOAT"
g_na.inputs["Name"].default_value = "dens"
g_dp = g.nodes.new("GeometryNodeDistributePointsOnFaces")
g_dp.inputs["Seed"].default_value = 4
g_ci = g.nodes.new("GeometryNodeCollectionInfo")
g_ci.inputs["Collection"].default_value = bpy.data.collections["TPL_grass"]
g_ci.inputs["Separate Children"].default_value = True
g_ci.inputs["Reset Children"].default_value = True
g_ip = g.nodes.new("GeometryNodeInstanceOnPoints")
g_ip.inputs["Pick Instance"].default_value = True
def rand_node(dtype, lo, hi, seed):
    n_ = g.nodes.new("FunctionNodeRandomValue")
    n_.data_type = dtype
    for sock in n_.inputs:
        if not sock.enabled:
            continue
        if sock.name == "Min":
            sock.default_value = lo
        elif sock.name == "Max":
            sock.default_value = hi
        elif sock.name == "Seed":
            sock.default_value = seed
    return next(o_ for o_ in n_.outputs if o_.enabled)


g_jg = g.nodes.new("GeometryNodeJoinGeometry")
g.links.new(gi.outputs[0], g_dp.inputs["Mesh"])
g.links.new(g_na.outputs["Attribute"], g_dp.inputs["Density"])
g.links.new(g_dp.outputs["Points"], g_ip.inputs["Points"])
g.links.new(g_ci.outputs[0], g_ip.inputs["Instance"])
g.links.new(rand_node("INT", 0, 100, 3), g_ip.inputs["Instance Index"])
g.links.new(rand_node("FLOAT_VECTOR", (-0.2, -0.2, 0.0), (0.2, 0.2, 6.283), 7), g_ip.inputs["Rotation"])
g_ta = g.nodes.new("GeometryNodeInputNamedAttribute")
g_ta.data_type = "FLOAT"
g_ta.inputs["Name"].default_value = "tall"
g_tm = g.nodes.new("ShaderNodeMath")
g_tm.operation = "MULTIPLY"
g.links.new(rand_node("FLOAT", 0.35, 0.75, 9), g_tm.inputs[0])
g.links.new(g_ta.outputs["Attribute"], g_tm.inputs[1])
g.links.new(g_tm.outputs["Value"], g_ip.inputs["Scale"])
g.links.new(gi.outputs[0], g_jg.inputs[0])
g.links.new(g_ip.outputs[0], g_jg.inputs[0])
g.links.new(g_jg.outputs[0], go.inputs[0])
gm_ = lawn.modifiers.new("lawn_scatter", "NODES")
gm_.node_group = g

RB = bmesh.new()
rngr = random.Random(31)


T_LOC, T_SC = Vector((TRUNK_X, TRUNK_Y, -1.44)), 1.2


def sweep(path, radii, ring=10, flat=0.6):
    prev = None
    for k, (p, r) in enumerate(zip(path, radii)):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        cur = [RB.verts.new(p + (u * math.cos(2 * math.pi * q / ring) + v * flat * math.sin(2 * math.pi * q / ring)) * r) for q in range(ring)]
        if prev is None:
            RB.faces.new(cur).material_index = 1
        else:
            for q in range(ring):
                RB.faces.new((prev[q], prev[(q + 1) % ring], cur[(q + 1) % ring], cur[q])).material_index = 1
        prev = cur
    RB.faces.new(list(reversed(prev))).material_index = 1


fl_h, fl_n = 18, 28
fl_rows = []
for h in range(fl_h + 1):
    zz = -0.08 + 0.7 * (h / fl_h) ** 1.6
    row = []
    for q in range(fl_n):
        th = 2 * math.pi * q / fl_n
        bulge = 0.2 * math.exp(-max(zz, 0.0) / 0.16) * (1.0 + 0.45 * math.sin(5 * th + 0.7) + 0.2 * math.sin(11 * th))
        rr = TRUNK_R - 0.015 + max(bulge, 0.0)
        row.append(RB.verts.new((TRUNK_X + rr * math.cos(th), TRUNK_Y + rr * math.sin(th), zz)))
    fl_rows.append(row)
for h in range(fl_h):
    for q in range(fl_n):
        RB.faces.new((fl_rows[h][q], fl_rows[h][(q + 1) % fl_n], fl_rows[h + 1][(q + 1) % fl_n], fl_rows[h + 1][q]))
for k in range(7):
    th = 2 * math.pi * k / 7 + rngr.uniform(-0.3, 0.3)
    ln_ = rngr.uniform(0.45, 1.3)
    if math.sin(th) < -0.05:
        ln_ = min(ln_, (TRUNK_Y - LY0 - 0.12) / -math.sin(th) - TRUNK_R - 0.3)
    r0 = rngr.uniform(0.055, 0.09)
    wob = rngr.uniform(0, 6.28)
    path, radii = [], []
    for s_ in range(16):
        f = s_ / 15
        rr = TRUNK_R * 0.55 + (ln_ + TRUNK_R * 0.45) * f
        a_ = th + 0.16 * math.sin(f * 5.0 + wob) + 0.06 * math.sin(f * 13.0 + k)
        x_, y_ = TRUNK_X + rr * math.cos(a_), TRUNK_Y + rr * math.sin(a_)
        gz, _ = lawn_sample(x_, y_)
        path.append(Vector((x_, y_, gz + 0.09 * (1 - f) ** 2 + 0.01 - 0.03 * f)))
        radii.append(r0 * (1 - f) ** 1.2 * (1 + 0.15 * math.sin(f * 17 + wob)) + 0.008)
    sweep(path, radii)
for v_ in RB.verts:
    v_.co = (v_.co - T_LOC) / T_SC
rme = bpy.data.meshes.new("roots")
RB.to_mesh(rme)
RB.free()
for p_ in rme.polygons:
    p_.use_smooth = True
roots = bpy.data.objects.new("roots", rme)
roots.location = T_LOC
roots.scale = (T_SC,) * 3
scene.collection.objects.link(roots)

gmat = bpy.data.materials["grass_bermuda_01"]
gnt = gmat.node_tree
if "grass_hsv" not in gnt.nodes:
    g_diff = next(n_ for n_ in gnt.nodes if n_.type == "TEX_IMAGE" and "diff" in n_.image.name)
    g_hsv = gnt.nodes.new("ShaderNodeHueSaturation")
    g_hsv.name = "grass_hsv"
    for l_ in list(g_diff.outputs["Color"].links):
        to_ = l_.to_socket
        gnt.links.remove(l_)
        gnt.links.new(g_hsv.outputs["Color"], to_)
    gnt.links.new(g_diff.outputs["Color"], g_hsv.inputs["Color"])
g_hsv = gnt.nodes["grass_hsv"]
g_hsv.inputs["Hue"].default_value = 0.53
g_hsv.inputs["Saturation"].default_value = 1.15
g_hsv.inputs["Value"].default_value = 1.7
if "grass_var" not in gnt.nodes:
    gv_geo = gnt.nodes.new("ShaderNodeNewGeometry")
    gv_ns = gnt.nodes.new("ShaderNodeTexNoise")
    gv_ns.name = "grass_var_ns"
    gv_cr = gnt.nodes.new("ShaderNodeValToRGB")
    gv_cr.name = "grass_var_ramp"
    gv_mx = gnt.nodes.new("ShaderNodeMix")
    gv_mx.name = "grass_var"
    gv_mx.data_type = "RGBA"
    gv_mx.blend_type = "MULTIPLY"
    gv_mx.inputs[0].default_value = 1.0
    for l_ in list(g_hsv.outputs["Color"].links):
        to_ = l_.to_socket
        gnt.links.remove(l_)
        gnt.links.new(gv_mx.outputs[2], to_)
    gnt.links.new(gv_geo.outputs["Position"], gv_ns.inputs["Vector"])
    gnt.links.new(gv_ns.outputs["Fac"], gv_cr.inputs["Fac"])
    gnt.links.new(g_hsv.outputs["Color"], gv_mx.inputs[6])
    gnt.links.new(gv_cr.outputs["Color"], gv_mx.inputs[7])
gnt.nodes["grass_var_ns"].inputs["Scale"].default_value = 0.45
gnt.nodes["grass_var_ns"].inputs["Detail"].default_value = 3.0
gv_ramp = gnt.nodes["grass_var_ramp"].color_ramp
gv_ramp.elements[0].position = 0.38
gv_ramp.elements[0].color = (0.62, 0.78, 0.5, 1)
gv_ramp.elements[1].position = 0.62
gv_ramp.elements[1].color = (1.12, 1.02, 0.62, 1)

tm = bpy.data.materials["pine_tree_01_trunk_b.001"]
tn = tm.node_tree
t_obj = tn.nodes["Principled BSDF.001"]
t_out = next(n_ for n_ in tn.nodes if n_.type == "OUTPUT_MATERIAL")
tn.links.new(t_obj.outputs["BSDF"], t_out.inputs["Surface"])
for n_ in [n_ for n_ in tn.nodes if n_.name.startswith("lichen") or n_.name.startswith("dirt") or n_.name.startswith("Voronoi") or (n_.type == "MATH" and n_.operation == "MULTIPLY_ADD")]:
    tn.nodes.remove(n_)
t_img = tn.nodes["Image Texture.004"]
t_tc = tn.nodes["Texture Coordinate.001"]
l_mp = tn.nodes.new("ShaderNodeMapping")
l_mp.name = "lichen_map"
l_mp.inputs["Scale"].default_value = (1.0, 1.0, 0.45)
l_ns = tn.nodes.new("ShaderNodeTexNoise")
l_ns.name = "lichen_ns"
l_ns.inputs["Scale"].default_value = 7.0
l_ns.inputs["Detail"].default_value = 12.0
l_ns.inputs["Roughness"].default_value = 0.72
l_cr = tn.nodes.new("ShaderNodeValToRGB")
l_cr.name = "lichen_ramp"
l_cr.color_ramp.elements[0].position = 0.51
l_cr.color_ramp.elements[0].color = (0, 0, 0, 1)
l_cr.color_ramp.elements[1].position = 0.57
l_cr.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1)
l_mx = tn.nodes.new("ShaderNodeMix")
l_mx.name = "lichen_mix"
l_mx.data_type = "RGBA"
l_mx.blend_type = "SCREEN"
l_mx.inputs[7].default_value = (0.2, 0.21, 0.18, 1)
tn.links.new(t_tc.outputs["Object"], l_mp.inputs["Vector"])
tn.links.new(l_mp.outputs["Vector"], l_ns.inputs["Vector"])
tn.links.new(l_ns.outputs["Fac"], l_cr.inputs["Fac"])
tn.links.new(l_cr.outputs["Color"], l_mx.inputs[0])
tn.links.new(t_img.outputs["Color"], l_mx.inputs[6])
d_sep = tn.nodes.new("ShaderNodeSeparateXYZ")
d_sep.name = "dirt_sep"
d_mr = tn.nodes.new("ShaderNodeMapRange")
d_mr.name = "dirt_range"
d_mr.inputs["From Min"].default_value = 1.25
d_mr.inputs["From Max"].default_value = 1.6
d_mr.inputs["To Min"].default_value = 1.0
d_mr.inputs["To Max"].default_value = 0.0
d_mx = tn.nodes.new("ShaderNodeMix")
d_mx.name = "dirt_mix"
d_mx.data_type = "RGBA"
d_mx.blend_type = "MULTIPLY"
d_mx.inputs[7].default_value = (0.5, 0.42, 0.33, 1)
tn.links.new(t_tc.outputs["Object"], d_sep.inputs["Vector"])
tn.links.new(d_sep.outputs["Z"], d_mr.inputs["Value"])
tn.links.new(d_mr.outputs["Result"], d_mx.inputs[0])
tn.links.new(l_mx.outputs[2], d_mx.inputs[6])
tn.links.new(d_mx.outputs[2], t_obj.inputs["Base Color"])
scene.cycles.transparent_max_bounces = 48
rbm = tm.copy()
rbm.name = "root_bark"
rbm.node_tree.nodes["lichen_mix"].inputs[0].default_value = 0.0
for l_ in list(rbm.node_tree.nodes["lichen_mix"].inputs[0].links):
    rbm.node_tree.links.remove(l_)
rme.materials.append(tm)
rme.materials.append(rbm)
print("objects", len(bpy.data.objects))
print("tris pine", tri_count(pine_meshes), "round", tri_count(tsm_meshes), "hedge", tri_count(hedge_meshes), "eco", tri_count(eco_meshes), "moor", tri_count(moor_meshes))
