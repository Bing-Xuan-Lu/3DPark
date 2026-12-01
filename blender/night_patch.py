# 在白天場景上改成夜晚：夜空、路燈、窗燈、招牌與光暈。
def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def set_emit(mat_name, color, strength):
    m = bpy.data.materials[mat_name]
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength


bs = next(n_ for n_ in nt.nodes if n_.type == "BACKGROUND" and n_ != bgn)
scene.view_settings.exposure = 0.0
sun.data.energy = 0.0
bgn.inputs["Strength"].default_value = 0.004
bs.inputs["Color"].default_value = (0.02, 0.028, 0.06, 1)
bs.inputs["Strength"].default_value = 1.0
hv.inputs["Density"].default_value = 0.003
hv.inputs["Color"].default_value = (0.35, 0.22, 0.28, 1)

w_gl.inputs["Color"].default_value = (0.55, 0.55, 0.55, 1)
w_gl.inputs["Roughness"].default_value = 0.02
w_df.inputs["Color"].default_value = (0.002, 0.003, 0.002, 1)

set_emit("lamp", (0.3, 0.3, 0.3), 0.0)
set_emit("tent_glass", (1.0, 0.8, 0.55), 0.018)

mw = emit_mat("nw_warm", (1.0, 0.65, 0.3), 7.0)
mc = emit_mat("nw_white", (0.9, 0.95, 1.0), 3.0)
mr = emit_mat("nw_red", (1.0, 0.05, 0.05), 10.0)
mp = emit_mat("nw_pink", (1.0, 0.55, 0.7), 18.0)
mo = emit_mat("nw_orange", (1.0, 0.5, 0.15), 40.0)

nrng = random.Random(5)
nb = bmesh.new()
mats_n = [mw, mc]
nme = bpy.data.meshes.new("night_windows")
nme.materials.append(mw)
nme.materials.append(mc)
for (mn, a0, a1, b0, b1, h) in towers:
    if b0 > 70:
        continue
    for zi in range(2, int(h / 3.2)):
        for xi in range(int((a1 - a0) / 3.0)):
            if nrng.random() < 0.16:
                x0_ = a0 + 0.7 + xi * 3.0
                z0_ = zi * 3.2 + 0.6
                vs = [nb.verts.new(p) for p in ((x0_, b0 - 0.06, z0_), (x0_ + 1.3, b0 - 0.06, z0_), (x0_ + 1.3, b0 - 0.06, z0_ + 1.5), (x0_, b0 - 0.06, z0_ + 1.5))]
                f_ = nb.faces.new(vs)
                f_.material_index = nrng.randint(0, 1)
nb.to_mesh(nme)
nb.free()
nobj = bpy.data.objects.new("night_windows", nme)
scene.collection.objects.link(nobj)


def sign(mat_, x0_, x1_, y_, z0_, z1_, name):
    me_ = bpy.data.meshes.new(name)
    me_.from_pydata([(x0_, y_, z0_), (x1_, y_, z0_), (x1_, y_, z1_), (x0_, y_, z1_)], [], [(0, 1, 2, 3)])
    me_.materials.append(mat_)
    o_ = bpy.data.objects.new(name, me_)
    scene.collection.objects.link(o_)


sign(mp, pk_x0 + 1.4, pk_x0 + 4.6, pk_y0 + 0.78, 5.8, 6.5, "pinksign")
sign(mw, pk_x0 + 12.8, pk_x0 + 14.2, pk_y0 - 0.06, 0.0, 2.6, "door")
set_emit("win_arch", (1.0, 0.72, 0.42), 0.35)
sign(mr, -29.0, -22.0, 28.8, 3.1, 3.9, "redsign1")
sign(mr, -19.0, -14.0, 28.8, 3.1, 3.9, "redsign2")
sign(mc, -27.0, -25.0, 28.8, 0.9, 2.4, "shopwin1")
sign(mc, -22.0, -20.0, 28.8, 0.9, 2.4, "shopwin2")

for (x, y, col, pw) in [(-8.7, 16.2, (1.0, 0.45, 0.1), 120), (0.74, 16.2, (1.0, 0.92, 0.78), 200), (5.2, 16.2, (1.0, 0.92, 0.78), 120), (7.0, 16.2, (1.0, 0.92, 0.78), 120), (14.0, 16.2, (1.0, 0.92, 0.78), 120), (21.0, 16.2, (1.0, 0.92, 0.78), 120), (27.0, 16.2, (1.0, 0.92, 0.78), 120)]:
    ld = bpy.data.lights.new("lampL", "SPOT")
    ld.spot_size = 2.4
    ld.spot_blend = 0.8
    hm = emit_mat("lamphead", col, 25.0 if col[2] < 0.5 else 30.0)
    hb2 = bmesh.new()
    bmesh.ops.create_icosphere(hb2, subdivisions=2, radius=0.2)
    hme2 = bpy.data.meshes.new("lamphead")
    hb2.to_mesh(hme2)
    hb2.free()
    hme2.materials.append(hm)
    ho2 = bpy.data.objects.new("lamphead", hme2)
    ho2.location = (x, y, 3.3)
    scene.collection.objects.link(ho2)
    ld.energy = pw
    ld.color = col
    ld.shadow_soft_size = 0.15
    lo = bpy.data.objects.new("lampL", ld)
    lo.location = (x, y - 0.3, 3.3)
    scene.collection.objects.link(lo)

fd = bpy.data.lights.new("frontL", "SPOT")
fd.energy = 1100
fd.color = (1.0, 0.95, 0.85)
fd.shadow_soft_size = 0.4
fd.spot_size = math.radians(48)
fd.spot_blend = 0.6
fo = bpy.data.objects.new("frontL", fd)
fo.location = (3.8, -7.0, 5.0)
fo.rotation_euler = (Vector((-0.2, -2.0, 0.0)) - Vector(fo.location)).normalized().to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fo)
fl_ex = bpy.data.collections.get("frontL_excl") or bpy.data.collections.new("frontL_excl")
for o_ in scene.objects:
    if o_.name.startswith("hedge") and o_.name not in fl_ex.objects:
        fl_ex.objects.link(o_)
fo.light_linking.receiver_collection = fl_ex
for co_ in fl_ex.collection_objects:
    co_.light_linking.link_state = "EXCLUDE"

w_mp.inputs["Scale"].default_value = (0.6, 14.0, 1.0)
w_bp.inputs["Strength"].default_value = 0.2
wb = next(n_ for n_ in bpy.data.materials["wood"].node_tree.nodes if n_.type == "BSDF_PRINCIPLED")
wb.inputs["Coat Weight"].default_value = 0.35
wb.inputs["Coat Roughness"].default_value = 0.3

cg = bpy.data.node_groups.get("night_comp")
if cg is None:
    cg = bpy.data.node_groups.new("night_comp", "CompositorNodeTree")
    cg.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    c_rl = cg.nodes.new("CompositorNodeRLayers")
    c_gl = cg.nodes.new("CompositorNodeGlare")
    c_gl.name = "night_glare"
    c_go = cg.nodes.new("NodeGroupOutput")
    cg.links.new(c_rl.outputs["Image"], c_gl.inputs["Image"])
    cg.links.new(c_gl.outputs["Image"], c_go.inputs[0])
c_gl = cg.nodes["night_glare"]
c_gl.inputs["Type"].default_value = "Fog Glow"
c_gl.inputs["Highlights Threshold"].default_value = 1.5
c_gl.inputs["Strength"].default_value = 0.35
c_gl.inputs["Size"].default_value = 0.6
scene.compositing_node_group = cg
