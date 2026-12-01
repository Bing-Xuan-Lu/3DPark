# 從 Poly Haven 的樹模型切出樹葉樣板。
import bpy
import numpy as np
import os

exec(open(os.path.join(os.path.normpath(bpy.path.abspath("//")), "tree_tools.py"), encoding="utf-8").read(), globals())


def leaves_from(obj_name, mat_key, tpl_name, mat_name):
    o = bpy.data.objects[obj_name]
    A = arrays(o)
    ids = [i for i, m in enumerate(A["mats"]) if m and mat_key in m.name]
    fids = np.nonzero(np.isin(A["mi"], ids))[0]
    old = bpy.data.meshes.get(tpl_name)
    if old:
        old.name = tpl_name + "_old"
    me = extract(A, fids, tpl_name)
    keep = A["mats"][ids[0]]
    me.materials.clear()
    me.materials.append(keep)
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    for p in me.polygons:
        p.use_smooth = True
    me.use_fake_user = True
    keep.name = mat_name
    keep.use_fake_user = True
    if old:
        bpy.data.meshes.remove(old)
    print(tpl_name, len(me.polygons))


leaves_from("tree_small_02_LOD0", "leaves", "TPL_tsm_leaves", "tsm_leaf_real")
leaves_from("pine_tree_01_b_LOD0", "twig", "TPL_pine_twig", "pine_twig_real")
for m in ("tsm_leaf_real", "pine_twig_real"):
    for n in bpy.data.materials[m].node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and not n.image.packed_file:
            n.image.pack()
for o in list(bpy.data.objects):
    if o.name.startswith(("tree_small_02_", "pine_tree_01_")):
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0 and not me.use_fake_user:
        bpy.data.meshes.remove(me)
