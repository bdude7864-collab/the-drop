# ==========================================================================
#  THE DROP  -  the foil blanket on the stretcher, less of a mirror (Blender 5.3)
#  Baked with a roughness of 0.10 to 0.35 and wetted by the rain, the crumpled foil mirrored a black sky: it read as wet black plastic
#  with glitter. Crushing that is finer than a texel scatters light like roughness does, so its texels get 0.32 to 0.52 here.
#  Only the foil's texels in export/fire/T_Fire_Hero_ORM.png change: they are found by the UVs of the load's faces and by being metal.
#
#      blender -b --factory-startup -P blender/td_fire_foil.py
#
#  Keeps the first version as review/fire/T_Fire_Hero_ORM_mirror.png and always starts from it. Prints @@JSON@@{...}.
# ==========================================================================
import json
import os
import shutil
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORM = os.path.join(ROOT, "export", "fire", "T_Fire_Hero_ORM.png")
KEPT = os.path.join(ROOT, "review", "fire", "T_Fire_Hero_ORM_mirror.png")
FBX = os.path.join(ROOT, "export", "fire", "SM_Rescue_Stretcher_Loaded.fbx")


def covered(size):
    """The texels under the faces of the load (slot M_Fire_Load), from the first UV map."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=FBX)
    mask, faces = np.zeros((size, size), bool), 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.data.uv_layers:                                       # the collision boxes have none
            continue
        me = ob.data
        slots = [i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "M_Fire_Load"]
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        loops, mats = np.empty(n * 3, np.int32), np.empty(n, np.int32)
        me.loop_triangles.foreach_get("loops", loops)
        me.loop_triangles.foreach_get("material_index", mats)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].uv.foreach_get("vector", uv)
        tri = (uv.reshape(-1, 2)[loops].reshape(-1, 3, 2) * size - 0.5)[np.isin(mats, slots)]
        faces += len(tri)
        for a, b, c in tri:
            x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0)
            x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2, size)
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < 1e-9:
                continue
            s = 1.0 if area > 0 else -1.0
            slack = 1.2 * max(np.abs(b - a).max(), np.abs(c - a).max(), np.abs(c - b).max())      # about a texel beyond the edge
            inside = np.ones(X.shape, bool)
            for p, q in ((a, b), (b, c), (c, a)):
                inside &= s * ((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])) >= -slack
            mask[y0:y1, x0:x1] |= inside
    return mask, faces


if not os.path.exists(KEPT):
    os.makedirs(os.path.dirname(KEPT), exist_ok=True)
    shutil.copy2(ORM, KEPT)
img = bpy.data.images.load(KEPT)
size = img.size[0]
mask, faces = covered(size)
img = bpy.data.images.load(KEPT)
img.colorspace_settings.name = "Non-Color"
px = np.empty(size * size * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(size, size, 4)
foil = mask & (px[..., 2] > 0.6)
old = px[..., 1][foil]
if not old.size or np.median(old) > 0.3:                    # a clone has only the changed picture: never change it twice
    os.remove(KEPT)
    print("@@JSON@@" + json.dumps(dict(foil=int(old.size), done_already=bool(old.size))))
    sys.exit(0)
px[..., 1][foil] = np.clip(0.32 + (old - 0.10) * 0.8, 0.32, 0.52)
out = bpy.data.images.new("orm", size, size, alpha=False, float_buffer=False, is_data=True)
out.pixels.foreach_set(px.ravel())
out.filepath_raw = ORM
out.file_format = "PNG"
out.save()
print("@@JSON@@" + json.dumps(dict(size=size, faces=int(faces), load=round(float(mask.mean()), 4), foil=round(float(foil.mean()), 4),
                                   before=[round(float(v), 3) for v in np.percentile(old, (5, 50, 95))] if old.size else None,
                                   after=[round(float(v), 3) for v in np.percentile(px[..., 1][foil], (5, 50, 95))] if old.size else None)))
