# 從樹模型切出部件、減面的共用函式。
import bpy
import math
import os
import random
import numpy as np
from mathutils import Vector, Matrix

TEXDIR = os.path.join(os.path.normpath(bpy.path.abspath("//")), "tex_src", "game")


def arrays(o):
    me = o.data
    nP, nV, nL = len(me.polygons), len(me.vertices), len(me.loops)
    v = np.empty(nV * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    li = np.empty(nL, np.int32)
    me.loops.foreach_get("vertex_index", li)
    st = np.empty(nP, np.int32)
    me.polygons.foreach_get("loop_start", st)
    ls = np.empty(nP, np.int32)
    me.polygons.foreach_get("loop_total", ls)
    mi = np.empty(nP, np.int32)
    me.polygons.foreach_get("material_index", mi)
    uv = np.empty(nL * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    cen = np.add.reduceat(v[li], st, axis=0) / ls[:, None]
    return dict(v=v, li=li, st=st, ls=ls, mi=mi, uv=uv, cen=cen, mats=list(me.materials))


def extract(A, fids, name, loc=(0, 0, 0)):
    counts = A["ls"][fids]
    starts = A["st"][fids]
    total = int(counts.sum())
    csum = np.cumsum(counts) - counts
    loop_idx = np.repeat(starts, counts) + (np.arange(total) - np.repeat(csum, counts))
    vi = A["li"][loop_idx]
    uniq, inv = np.unique(vi, return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(uniq))
    me.vertices.foreach_set("co", A["v"][uniq].reshape(-1))
    me.loops.add(total)
    me.loops.foreach_set("vertex_index", inv.astype(np.int32))
    me.polygons.add(len(fids))
    me.polygons.foreach_set("loop_start", csum.astype(np.int32))
    me.polygons.foreach_set("loop_total", counts.astype(np.int32))
    me.polygons.foreach_set("material_index", A["mi"][fids])
    me.update(calc_edges=True)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", A["uv"][loop_idx].reshape(-1))
    for m in A["mats"]:
        me.materials.append(m)
    return me


def decimated(me, ratio, name):
    ob = bpy.data.objects.new("tmp_dec", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out.name = name
    bpy.data.objects.remove(ob, do_unlink=True)
    for p in out.polygons:
        p.use_smooth = True
    return out


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def render_cluster(A, mesh_center, outward, radius, mat_ids, out_png, frame, res=512, samples=24):
    sc = bpy.context.scene
    idx = np.where(np.isin(A["mi"], mat_ids) & (np.linalg.norm(A["cen"] - mesh_center, axis=1) < radius))[0]
    me = extract(A, idx, "tmp_cluster")
    ob = bpy.data.objects.new("tmp_cluster", me)
    sc.collection.objects.link(ob)
    hidden = []
    for o in sc.objects:
        if o is not ob and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    cam = bpy.data.cameras.new("tmp_cam")
    cam.type = "ORTHO"
    cam.ortho_scale = frame
    co = bpy.data.objects.new("tmp_cam", cam)
    sc.collection.objects.link(co)
    n = Vector(outward).normalized()
    c = Vector(mesh_center)
    co.location = c + n * 8
    co.rotation_euler = (c - co.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("tmp_world")
    w.use_nodes = True
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 1.0
    old = dict(cam=sc.camera, world=sc.world, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage,
               vt=sc.view_settings.view_transform, ex=sc.view_settings.exposure, fp=sc.render.filepath, ft=sc.render.film_transparent,
               sm=sc.cycles.samples, dn=sc.cycles.use_denoising, cm=sc.render.image_settings.color_mode)
    sc.camera = co
    sc.world = w
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    sc.camera = old["cam"]
    sc.world = old["world"]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = old["rx"], old["ry"], old["rp"]
    sc.view_settings.view_transform = old["vt"]
    sc.view_settings.exposure = old["ex"]
    sc.render.filepath = old["fp"]
    sc.render.film_transparent = old["ft"]
    sc.cycles.samples = old["sm"]
    sc.cycles.use_denoising = old["dn"]
    sc.render.image_settings.color_mode = old["cm"]
    for o in hidden:
        o.hide_render = False
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    bpy.data.cameras.remove(cam)
    bpy.data.worlds.remove(w)
    return len(idx)


def card_material(name, png, tint=(1, 1, 1)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEXDIR, png), check_existing=True)
    t.image.reload()
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = tuple(tint) + (1.0,)
    nt.links.new(t.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.8
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    m.use_fake_user = True
    return m


def foliage_cards(A, mat_ids, voxel, size, mats, name, rng, min_ratio=0.35, crossed=True, aspect=1.0, lean=0.35, keep_z=None):
    sel = np.isin(A["mi"], mat_ids)
    C = A["cen"][sel]
    if keep_z is not None:
        C = C[(C[:, 2] >= keep_z[0]) & (C[:, 2] <= keep_z[1])]
    keys = np.floor(C / voxel).astype(np.int64)
    uk, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    sums = np.zeros((len(uk), 3))
    np.add.at(sums, inv, C)
    means = sums / cnt[:, None]
    thr = np.median(cnt) * min_ratio
    means = means[cnt >= thr]
    centre = C.mean(axis=0)
    me = bpy.data.meshes.new(name)
    verts, faces, uvs, mi = [], [], [], []
    for p in means:
        out = Vector(p - centre)
        if out.length < 1e-3:
            out = Vector((0, 1, 0))
        out = out.normalized()
        out = (out + Vector((rng.uniform(-lean, lean), rng.uniform(-lean, lean), rng.uniform(-lean, lean)))).normalized()
        side = out.cross(Vector((0, 0, 1)))
        if side.length < 0.1:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(out).normalized()
        roll = rng.uniform(-0.5, 0.5)
        s2 = side * math.cos(roll) + up * math.sin(roll)
        u2 = -side * math.sin(roll) + up * math.cos(roll)
        variants = [(s2, u2)]
        if crossed:
            variants.append((u2.cross(out).normalized() if False else (s2 * 0.5 + out * 0.87).normalized(), u2))
        m_i = rng.randrange(len(mats))
        for (s_, u_) in variants:
            c = Vector(p)
            hw, hh = size * aspect / 2, size / 2
            b = len(verts)
            verts.extend([tuple(c - s_ * hw - u_ * hh), tuple(c + s_ * hw - u_ * hh), tuple(c + s_ * hw + u_ * hh), tuple(c - s_ * hw + u_ * hh)])
            faces.append((b, b + 1, b + 2, b + 3))
            uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
            mi.append(m_i)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UVMap")
    for p, uv, k in zip(me.polygons, uvs, mi):
        p.material_index = k
        p.use_smooth = False
        for li, u in zip(p.loop_indices, uv):
            uvl.data[li].uv = u
    return me, len(means)


def render_objs(objs, cam_loc, target, frame, out_png, res=512, samples=24, frame_y=None):
    sc = bpy.context.scene
    hidden = []
    for o in sc.objects:
        if o not in objs and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    cam = bpy.data.cameras.new("tmp_cam")
    cam.type = "ORTHO"
    cam.ortho_scale = frame
    co = bpy.data.objects.new("tmp_cam", cam)
    sc.collection.objects.link(co)
    co.location = Vector(cam_loc)
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("tmp_world")
    w.use_nodes = True
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 1.0
    old = dict(cam=sc.camera, world=sc.world, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage,
               vt=sc.view_settings.view_transform, ex=sc.view_settings.exposure, fp=sc.render.filepath, ft=sc.render.film_transparent,
               sm=sc.cycles.samples, dn=sc.cycles.use_denoising, cm=sc.render.image_settings.color_mode)
    sc.camera = co
    sc.world = w
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    sc.camera = old["cam"]
    sc.world = old["world"]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = old["rx"], old["ry"], old["rp"]
    sc.view_settings.view_transform = old["vt"]
    sc.view_settings.exposure = old["ex"]
    sc.render.filepath = old["fp"]
    sc.render.film_transparent = old["ft"]
    sc.cycles.samples = old["sm"]
    sc.cycles.use_denoising = old["dn"]
    sc.render.image_settings.color_mode = old["cm"]
    for o in hidden:
        o.hide_render = False
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cam)
    bpy.data.worlds.remove(w)
