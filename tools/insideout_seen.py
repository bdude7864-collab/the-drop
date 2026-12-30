"""THE DROP - which parts of a mesh show their backs to the world. insideout.py weighs the volume of closed parts; this one looks from outside: from places on every connected part it follows 48
directions and counts how much of the sky its faces see in front of them and how much behind. A part whose backs see more is inside out, closed or not: that finds what the other cannot judge (the open
pin of a buckle, a pipe, a glove that is open at the wrist, the grip of a telephone) and clears what it names wrongly (the folded collar of a shirt). It cannot judge a room that one stands in.

  python3 tools/insideout_seen.py a.fbx garment.pkl ...           or: blender -b -P tools/insideout_seen.py -- file ...

front, back: share of the sky, 0 to 1. A lining that peeps out of a trouser leg, a card of hair and the inside of a helmet may be named; they are meant so.
"""
import os
import pickle
import sys

import bpy  # noqa: F401  mathutils comes with it
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insideout import measure, wrong  # noqa: E402

N = 48
_i = np.arange(N) + 0.5
_p, _t = np.arccos(1 - 2 * _i / N), 4 * np.pi * _i / (1 + 5 ** 0.5)
DIR = np.stack([np.cos(_t) * np.sin(_p), np.sin(_t) * np.sin(_p), np.cos(_p)], 1)
WAY = [Vector(d) for d in DIR]


def seen(V, T, most=40, far=0.6, seed=3):
    """For every part: how much of the sky its faces see in front and behind (nan: too small), what measure() says about it, and the part of every triangle. Metres."""
    p, tri, size, full, rim = measure(V, T)
    tree = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], [tuple(t) for t in T.tolist()])
    P = V[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(n, axis=1)
    n, mid = n / np.maximum(area, 1e-15)[:, None], P.mean(1)
    o = np.argsort(p, kind="stable")
    at = np.searchsorted(p[o], np.arange(len(tri) + 1))
    rng, sky = np.random.default_rng(seed), np.full((len(tri), 2), np.nan)
    for k in range(len(tri)):
        ix = o[at[k]:at[k + 1]]
        ix = ix[area[ix] > 1e-12]
        if len(ix) < 4 or size[k] < 0.0015:
            continue
        got, m = np.zeros(2), 0
        for j in rng.choice(ix, most, p=area[ix] / area[ix].sum()) if len(ix) > most else ix:
            up = DIR @ n[j]
            a, b = Vector(mid[j] + n[j] * 2e-5), Vector(mid[j] - n[j] * 2e-5)
            for q in np.flatnonzero(np.abs(up) >= 0.15):
                m += 0.5
                if tree.ray_cast(a if up[q] > 0 else b, WAY[q], far)[0] is None:
                    got[0 if up[q] > 0 else 1] += 1
        sky[k] = got / m
    return sky, (tri, size, full, rim), p


def meshes(path):
    """Name, points, triangles, slots, slot of every triangle."""
    if path.endswith(".pkl"):                                                          # a garment of blender/clothes
        D = pickle.load(open(path, "rb"))
        n = np.cumsum([0] + [len(q["V"]) for q in D["parts"]])
        T = np.vstack([np.asarray(q["T"]) + k for q, k in zip(D["parts"], n)])
        return [(os.path.basename(path), np.vstack([np.asarray(q["V"], float) for q in D["parts"]]), T, [D["name"]], np.zeros(len(T), int))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    out = []
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = ob.data
        me.calc_loop_triangles()
        V, T, s = np.zeros(len(me.vertices) * 3), np.zeros(len(me.loop_triangles) * 3, int), np.zeros(len(me.loop_triangles), int)
        me.vertices.foreach_get("co", V)
        me.loop_triangles.foreach_get("vertices", T)
        me.loop_triangles.foreach_get("material_index", s)
        M, T = np.array(ob.matrix_world), T.reshape(-1, 3)
        if len(T):
            out.append((ob.name, V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], T[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else T, [m.name if m else "none" for m in me.materials] or ["none"], s))
    return out


def main(files):
    for path in files:
        for name, V, T, slots, s in meshes(path):
            sky, (tri, size, full, rim), p = seen(V, T)
            w, back = wrong(tri, size, full, rim), (sky[:, 1] > 0.06) & (sky[:, 1] > 1.3 * sky[:, 0])
            slot = np.zeros(len(tri), int)
            slot[p[::-1]] = s[::-1]
            print("== %s %s: %d parts, %d show their back; the volume names %d, %d of them wrongly" % (os.path.basename(path), name, len(tri), back.sum(), w.sum(), (w & (sky[:, 0] > sky[:, 1])).sum()), flush=True)
            for k in sorted(np.flatnonzero(back | w), key=lambda k: (slot[k], -tri[k])):
                q = V[T[p == k]].reshape(-1, 3)
                print("  %s %s: %d triangles, %.1f cm, front %.2f back %.2f, volume %.2f, rim %.3f, at %s" % ("INSIDE OUT" if back[k] else "all right ", slots[slot[k]], tri[k], size[k] * 100, *sky[k], full[k], rim[k], ((q.min(0) + q.max(0)) / 2).round(3).tolist()), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
