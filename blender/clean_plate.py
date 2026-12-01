# 去葉背景圖：樹葉只對鏡頭隱形，算圖時用 --python 掛上、不存檔。
import bpy

KEYS = ("leaves", "leaves_b", "pine_a", "pine_b", "hleaf_a", "hleaf_b", "twig", "shrub", "reed", "hedge")
mats = [m for m in bpy.data.materials if m.use_nodes and (m.name.split(".")[0] in KEYS or any(k in m.name.lower() for k in ("twig", "leaves", "leaf")))]
for m in mats:
    nt = m.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if out is None or not out.inputs["Surface"].links:
        continue
    src = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
print("clean plate mats", len(mats), sorted(m.name for m in mats))
