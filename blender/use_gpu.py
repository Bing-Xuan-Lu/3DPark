# 背景算圖時改用顯卡（OptiX）。
import bpy

p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
bpy.context.scene.cycles.device = "GPU"
print("gpu devices", [d.name for d in p.devices if d.use])
