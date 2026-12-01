# 把下載的貼圖縮成場景用的尺寸。
import bpy
import numpy as np
import os

SRC = os.path.join(os.path.normpath(bpy.path.abspath("//")), "tex_src")
OUT = os.path.join(SRC, "game")
os.makedirs(OUT, exist_ok=True)


def load(name):
    img = bpy.data.images.load(os.path.join(SRC, name), check_existing=True)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4), w, h


def save(arr, name, maxside=1024):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("tmp_" + name, w, h, alpha=True)
    img.pixels.foreach_set(arr.reshape(-1))
    img.update()
    if max(w, h) > maxside:
        k = maxside / max(w, h)
        img.scale(max(4, int(w * k) // 4 * 4), max(4, int(h * k) // 4 * 4))
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = "PNG"
    img.save()
    print(name, img.size[0], img.size[1], os.path.getsize(img.filepath_raw))
    bpy.data.images.remove(img)


K = 1024 / 400.0
CROPS = [
    ("pine_tree_01_twig_diff.png", "pine_tree_01_twig_alpha.png", "twig_rgba.png", (10, 5, 100, 180), 0.85),
    ("tree_small_02_leaves_diff.png", "tree_small_02_leaves_alpha.png", "leaves_rgba.png", (5, 0, 335, 400), 0.85),
    ("shrub_04_diff.png", "shrub_04_alpha.png", "shrub_rgba.png", (10, 15, 310, 395), 0.6),
]
for diff, alpha, out, box, thr in CROPS:
    d, w, h = load(diff)
    a, w2, h2 = load(alpha)
    if (w, h) != (w2, h2):
        raise SystemExit("size mismatch " + diff)
    x0, y0, x1, y1 = [int(v * K) for v in box]
    x1 = x0 + (x1 - x0) // 4 * 4
    y1 = y0 + (y1 - y0) // 4 * 4
    d = d[::-1][y0:y1, x0:x1].copy()
    a = a[::-1][y0:y1, x0:x1]
    mask = (a[..., 0] > thr) & (d[..., :3].max(axis=2) > 0.004)
    fill = d[mask][:, :3].mean(axis=0) if mask.any() else np.array([0.1, 0.1, 0.1])
    d[~mask, :3] = fill
    d[..., 3] = mask.astype(np.float32)
    print(out, "coverage", round(float(mask.mean()), 3), d.shape)
    save(d[::-1].copy(), out, 1024)

for name, out in [
    ("pine_tree_01_bark_diff.png", "bark.png"),
    ("leafy_grass_green.png", "grass.png"),
    ("concrete_pavement_03_Diffuse.png", "terrazzo.png"),
    ("concrete_floor_01_Diffuse.png", "concrete.png"),
    ("dark_wooden_planks_Diffuse.png", "wood.png"),
    ("painted_plaster_wall_Diffuse.png", "plaster_a.png"),
    ("plastered_wall_02_Diffuse.png", "plaster_b.png"),
    ("grey_roof_01_Diffuse.png", "roof.png"),
    ("cobblestone_04_Diffuse.png", "cobble_d.png"),
    ("cobblestone_04_Rough.png", "cobble_r.png"),
    ("cobblestone_04_nor_gl.png", "cobble_n.png"),
]:
    a, w, h = load(name)
    save(a, out, 1024)
