"""THE DROP - what the lawns of Halloran Court look like from above, for whoever plants on them: every 20 cm which ground it is, how far it is trodden, and how much mud the material shows there.

  python3 blender/lawn/td_lawn_ground.py            reads export/rim/SM_Rim_Edge_*, SM_Rim_Estate_* and writes export/lawn/TD_Lawn_Ground.json

The meshes lie in the city's own coordinates (metres here, y the other way round than in Unreal). Trodden is the red of the vertex colours (td_rim_ground.py). The mud is worked out from the place
in the world exactly as LAWN_HLSL in unreal/Python/td_lawn_surface.py does it: change that, and this has to be run again.
"""
import base64
import glob
import json
import os
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.environ.get("TD_ROOT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RIM = os.environ.get("TD_RIM", os.path.join(ROOT, "export", "rim"))
OUT = os.path.join(ROOT, "export", "lawn", "TD_Lawn_Ground.json")
X0, Y0, X1, Y1, STEP = 1400, -3600, 8000, 400, 20                      # Unreal, cm


def ground():
    V, T, grass, red = [], [], [], []
    for f in sorted(glob.glob(os.path.join(RIM, "SM_Rim_Edge_*.fbx")) + glob.glob(os.path.join(RIM, "SM_Rim_Estate_*.fbx"))):
        old = set(bpy.data.objects)
        bpy.ops.wm.fbx_import(filepath=f) if hasattr(bpy.ops.wm, "fbx_import") else bpy.ops.import_scene.fbx(filepath=f)
        bpy.context.view_layer.update()
        for ob in [o for o in bpy.data.objects if o not in old]:
            if ob.type == "MESH" and not ob.name.startswith("UCX"):
                me, M, i0 = ob.data, ob.matrix_world, len(V)
                V += [tuple(M @ v.co) for v in me.vertices]
                names = [m.name.split(".")[0] if m else "" for m in me.materials]
                ca = me.color_attributes[0] if len(me.color_attributes) else None
                for p in me.polygons:
                    T.append([i0 + i for i in p.vertices])
                    grass.append(names[p.material_index].startswith("M_Rim_Grass") if names else False)
                    red.append(0.0 if ca is None else sum(ca.data[k].color[0] for k in (p.loop_indices if ca.domain == "CORNER" else p.vertices)) / len(p.vertices))
            bpy.data.objects.remove(ob, do_unlink=True)
    print("ground: %d faces, %d of them grass; trodden %.2f on average" % (len(T), sum(grass), float(np.mean([r for r, g in zip(red, grass) if g]))), flush=True)
    return BVHTree.FromPolygons(V, T), np.array(grass), np.array(red)


def frac(a):
    return a - np.floor(a)


def H(x, y):
    q = frac(np.stack([x, y, x], -1).astype(np.float32) * np.float32(0.1031))
    q = q + (q * (q[..., [1, 2, 0]] + np.float32(33.33))).sum(-1, keepdims=True)
    return frac((q[..., 0] + q[..., 1]) * q[..., 2])


def N(x, y):
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = H(ix, iy) + (H(ix + 1, iy) - H(ix, iy)) * fx, H(ix, iy + 1) + (H(ix + 1, iy + 1) - H(ix, iy + 1)) * fx
    return a + (b - a) * fy


def mud(X, Y, K):
    """How bare LAWN_HLSL shows the ground there, 0 to 1, without the pattern of the turf itself."""
    sat = lambda a: np.clip(a, 0, 1)                                 # noqa: E731
    n2, n1, n3, n4 = N(X / 310 + 5, Y / 310 + 5), N(X / 1130, Y / 1130), N(X / 74 + 9, Y / 74 + 9), N(X / 19 + 3, Y / 19 + 3)
    kx = np.where(X < 4750, -3000 - 10500 * np.clip(np.round((-3000 - X) / 10500), 0, 6), 12500 + 11500 * np.clip(np.round((X - 12500) / 11500), 0, 5))
    ky = np.where(Y > -4400, 700 + 9500 * np.clip(np.round((Y - 700) / 9500), 0, 6), np.where(Y > -14250, -9500, -19000))
    ex, ey = np.abs(X - kx) - 720, np.abs(Y - ky) - 720
    edge = np.minimum(ex, ey)
    turn = H(kx * 0.013 + np.where(X > kx, 3.0, 7.0), ky * 0.013 + np.where(Y > ky, 1.0, 5.0))
    cut = 300 + 260 * frac(turn * 7.3)
    dp = np.where(np.maximum(ex, ey) < 900, np.abs(ex + ey - cut + (n2 - 0.5) * 130 + (n3 - 0.5) * 36) * 0.7071, 1e4)
    bare = np.maximum(sat((25 + 24 * n3 - dp) / 32), sat((-12 + 74 * n2 * n2 + 22 * n4 - edge) / 24))
    bare = np.maximum(bare, sat((n1 * 0.42 + n2 * 0.58 - 0.72) * 6) * 0.80)
    bare = np.maximum(bare, sat(K * 1.25 + (n4 - 0.5) * 0.35 * sat(K * 6)))
    trod = np.maximum(sat((120 + 50 * n2 - dp) / 95), np.maximum(sat((70 + 90 * n2 - edge) / 90) * 0.7, sat(K * 4)))
    return sat((bare - 0.5) * 2.7 + 0.5), trod


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tree, grass, red = ground()
    x, y = np.arange(X0, X1, STEP) + STEP / 2, np.arange(Y0, Y1, STEP) + STEP / 2
    g, k, z = (np.zeros((len(y), len(x)), np.float32) for _ in range(3))
    for j, yy in enumerate(y):
        for i, xx in enumerate(x):
            p, n, f, _ = tree.ray_cast(Vector((xx / 100, -yy / 100, 6.0)), Vector((0, 0, -1)), 12.0)
            if p is not None and grass[f] and n.z > 0.6:
                g[j, i], k[j, i], z[j, i] = 1, red[f], p.z * 100
    X, Y = np.meshgrid(x, y)
    m, t = mud(X, Y, k)
    print("lawn: %.0f m2 of %.0f; mud shows on %.0f%% of it" % (g.sum() * STEP * STEP / 1e4, g.size * STEP * STEP / 1e4, 100 * (m * g).sum() / g.sum()), flush=True)
    pack = lambda a: base64.b64encode(zlib.compress((np.clip(a, 0, 1) * 255).round().astype(np.uint8).tobytes(), 9)).decode()     # noqa: E731
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(dict(note="THE DROP: the lawns of Halloran Court from above, made by blender/lawn/td_lawn_ground.py. Rows along y, columns along x, bytes, zlib, base64.", x0=X0, y0=Y0, step=STEP, nx=len(x), ny=len(y),
                       grass=pack(g), mud=pack(m * g), trod=pack(t * g)), fh)
    np.savez("/tmp/garage/lawn/ground.npz", g=g, k=k, z=z, m=m, t=t, x=x, y=y) if os.path.isdir("/tmp/garage/lawn") else None


main()
