"""THE DROP - which parts of a mesh look inwards. The engine draws a face from its front only, Blender from both sides: what was made inside out looks right
in Blender, and in the game one sees through its near wall on to the inside of the far one.

  python3 tools/insideout.py a.fbx b.fbx ...           or: blender -b -P tools/insideout.py -- folder|file ... [> list]
  from insideout import outwards; T, n = outwards(V, T)      in a script that makes a model: turns such parts round (turn the UVs with them)

Every connected part is looked at by itself; closed ones are certain, open ones are named as wrong when their rim is short, and else only to be looked at.
"""
import sys
import numpy as np

def parts(T, n):
    """Number of the connected part of every triangle."""
    a = np.concatenate([T[:, 0], T[:, 1]]); b = np.concatenate([T[:, 1], T[:, 2]]); lab = np.arange(n)
    while True:                                              # everybody takes the smallest number among his neighbours, and then that one's own
        m = np.minimum(lab[a], lab[b]); new = lab.copy(); np.minimum.at(new, lab[a], m); np.minimum.at(new, lab[b], m)
        while True:
            far = new[new]
            if np.array_equal(far, new):
                break
            new = far
        if np.array_equal(new, lab):
            return lab[T[:, 0]]
        lab = new

def weld(V, T, eps=1e-5):
    k = np.round(V / eps).astype(np.int64); _, i = np.unique(k, axis=0, return_inverse=True); return i.ravel()[T], i.max() + 1

def measure(V, T):
    """For each part: triangles, size (m), volume against a ball's of the same skin (-1 to 1), share of open edges; and the part of every triangle."""
    W, n = weld(V, T); p = parts(W, n); m = p.max() + 1; q = np.unique(p); r = np.zeros(m, int); r[q] = np.arange(len(q)); p = r[p]; m = len(q)
    lo = np.full((m, 3), 1e9); hi = -lo; P = V[T]
    for k in range(3):
        np.minimum.at(lo, p, P[:, k]); np.maximum.at(hi, p, P[:, k])
    c = (lo + hi) / 2; A, B, C = (P[:, k] - c[p] for k in range(3))
    vol = np.bincount(p, np.einsum("ij,ij->i", A, np.cross(B, C)) / 6, m); area = np.bincount(p, np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2, m)
    e = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1); u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    op = np.bincount(np.tile(p, 3)[cnt[inv.ravel()] == 1], minlength=m); tri = np.bincount(p, minlength=m)
    return p, tri, (hi - lo).max(1), vol / np.maximum(area ** 1.5 / 10.635, 1e-15), op / np.maximum(1.5 * tri, 1)

def wrong(tri, size, full, rim, biggest=0.6):
    """Closed parts of negative volume; and open ones that are nearly closed."""
    return (tri >= 8) & (full > -1.05) & (((rim == 0) & (full < -0.004)) | ((rim < 0.04) & (full < -0.08) & (size < biggest)))

def linings(V, T, p, w):
    """Of the parts w those that lie close inside another one: the lining of a bag, the inner face of a bulb. They look inwards and are right to."""
    m = len(w); P = V[T]; lo = np.full((m, 3), 1e9); hi = -lo
    for k in range(3):
        np.minimum.at(lo, p, P[:, k]); np.maximum.at(hi, p, P[:, k])
    g = np.flatnonzero(~w); r = np.zeros(m, bool)
    for i in np.flatnonzero(w):
        d = hi[i] - lo[i]; r[i] = ((lo[g] <= lo[i] + 5e-4) & (hi[g] >= hi[i] - 5e-4) & (hi[g] - lo[g] - d <= 0.4 * d + 6e-3)).all(1).any()
    return r

def outwards(V, T, biggest=0.6):
    """T with the wrong parts turned round, and how many there were."""
    p, tri, size, full, rim = measure(V, T); w = wrong(tri, size, full, rim, biggest); w &= ~linings(V, T, p, w); T = T.copy(); f = w[p]; T[f] = T[f][:, ::-1]; return T, int(w.sum())

if __name__ == "__main__":
    import glob
    import os
    import bpy
    todo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    todo = [f for t in todo for f in (sorted(glob.glob(os.path.join(t, "**", "*.fbx"), recursive=True)) if os.path.isdir(t) else [t])]
    for path in todo:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path)
        for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
            me = ob.data; me.calc_loop_triangles(); V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); M = np.array(ob.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            T = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); mi = np.zeros(len(T), int); me.loop_triangles.foreach_get("material_index", mi)
            if np.linalg.det(M[:3, :3]) < 0: T = T[:, ::-1]
            if len(T) == 0:
                continue
            p, tri, size, full, rim = measure(V, T); w = wrong(tri, size, full, rim); w &= ~linings(V, T, p, w); names = [m.name if m else "none" for m in me.materials] or ["none"]
            if w.any() or len(todo) == 1:
                print("==", os.path.basename(path), ob.name, "parts", len(tri), "wrong", int(w.sum()), flush=True)
            first = np.zeros(len(tri), int); first[p[::-1]] = mi[::-1]
            for k in np.unique(first[w]):
                q = w & (first == k); g = np.flatnonzero(q); mid = V[T[p == g[0]]].mean((0, 1)).round(3)
                print("  %s: %d of %d parts, up to %.1f cm, %d triangles, full %.2f to %.2f, rim %.3f, first at %s" % (names[k], q.sum(), (first == k).sum(), size[q].max() * 100, tri[q].sum(), full[q].min(), full[q].max(), rim[q].max(), mid))
            o = ~w & (full < -0.08) & (tri >= 60)
            for k in np.unique(first[o]) if len(todo) == 1 else ():
                q = o & (first == k); g = np.flatnonzero(q); mid = V[T[p == g[0]]].mean((0, 1)).round(3)
                print("    open, look: %s: %d parts, up to %.1f cm, full %.2f, rim %.3f, first at %s" % (names[k], q.sum(), size[q].max() * 100, full[q].min(), rim[q].min(), mid))
