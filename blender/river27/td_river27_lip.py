"""Mission 2.7, the head of the shaft: rock that is as fine as one sees it from there.

td_river27_rock.py cut all of this rock in cells of nine centimetres. That is enough for a wall ten metres off, but he stands on this edge, leans over it and clips in to the
rope: flat triangles as large as a hand, and ledges like folded paper. The rock itself cannot be cut again on this laptop, so only this part of its export is made finer: every
triangle near the edge becomes sixteen, the new corners lie on a smooth surface through the old ones (Loop's rule), then come the small bumps and chips that water and frost
leave. What he walks on (the _Walk mesh) and everything farther away stay as they are. Run it once after the rock was cut anew; a file that is fine already is left alone.

  blender -b --factory-startup -P blender/river27/td_river27_lip.py -- [--dry] [picture.png]
  tools\\td ue unreal/Python/td_ue_river27_rock.py --tag "[TD rock27]" --no-level --env TD_ONLY=PitchHead
  tools\\td ue unreal/Python/td_ue_river.py --tag "[TD river]" --env TD_RIVER=stand
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import td_fbx  # noqa: E402

PATH = os.path.normpath(os.path.join(HERE, "..", "..", "export", "river27", "SM_River27_PitchHead.fbx"))
WEST, LOW = -3.7, 51.9                                               # from here on it is made finer: metres along the passage, height


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(P, size, seed):
    """Smooth, between -1 and 1."""
    p = P / size + seed * 17.31
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        c = i + o
        h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
        h = ((h ^ h >> 15) * 2246822519) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 3266489917) & 0xFFFFFFFF
        out = out + ((h ^ h >> 16) & 0xFFFFFFFF) / 0xFFFFFFFF * np.prod(np.where(o, f, 1 - f), 1)
    return 2 * out - 1


def finer(V, T, A, on):
    """Every triangle of `on` becomes four, its neighbours are cut so that no gap opens. A: what each corner of each triangle carries."""
    n = len(V)
    e = np.sort(np.stack([T, np.roll(T, -1, 1)], 2).reshape(-1, 2), 1)          # edge i of a triangle goes from its corner i to i + 1
    key, which = np.unique(e[:, 0] * n + e[:, 1], return_inverse=True)
    which = which.reshape(-1, 3)
    cut = np.zeros(len(key), bool)
    cut[which[on].ravel()] = True
    a, b = key // n, key % n
    many = np.bincount(which.ravel(), minlength=len(key))
    far = np.zeros((len(key), 3))                                    # the corners that lie across an edge
    for i in range(3):
        np.add.at(far, which[:, i], V[T[:, (i + 2) % 3]])
    all_on = np.bincount(which[on].ravel(), minlength=len(key)) == 2
    mid = 0.5 * (V[a] + V[b])
    soft = cut & all_on & (many == 2)
    mid[soft] = 0.375 * (V[a[soft]] + V[b[soft]]) + 0.125 * far[soft]
    # the old corners settle too, if all round them is made finer
    tris, mine = np.bincount(T.ravel(), minlength=n), np.bincount(T[on].ravel(), minlength=n)
    rim = np.zeros(n, bool)
    rim[a[many != 2]] = rim[b[many != 2]] = True
    k = np.bincount(np.concatenate([a, b]), minlength=n)
    ring = np.zeros((n, 3))
    np.add.at(ring, a, V[b])
    np.add.at(ring, b, V[a])
    move = (tris == mine) & (mine > 0) & ~rim & (k > 2)
    beta = np.where(k == 3, 3 / 16, 3 / (8 * np.maximum(k, 1)))
    W = V.copy()
    W[move] = (1 - k[move] * beta[move])[:, None] * V[move] + beta[move][:, None] * ring[move]
    new = np.full(len(key), -1)
    new[cut] = n + np.arange(cut.sum())
    W = np.vstack([W, mid[cut]])
    m = new[which]                                                   # the new corner on each edge, or -1
    out_t, out_a = [T[(m < 0).all(1)]], [[x[(m < 0).all(1)] for x in A]]

    def add(rows, corners):
        """corners: three of 0, 1, 2 (its own) or 3, 4, 5 (the middle of edge 0, 1, 2), counted from the turned triangle"""
        r, turn = rows
        if len(r) == 0:
            return
        own = lambda x: np.concatenate([x[r[:, None], (np.arange(3)[None] + turn[:, None]) % 3], 0.5 * (x[r[:, None], (np.arange(3)[None] + turn[:, None]) % 3] + x[r[:, None], (np.arange(3)[None] + turn[:, None] + 1) % 3])], 1)
        t = np.concatenate([T[r[:, None], (np.arange(3)[None] + turn[:, None]) % 3], m[r[:, None], (np.arange(3)[None] + turn[:, None]) % 3]], 1)
        out_t.append(t[:, corners])
        out_a.append([own(x)[:, corners] for x in A])

    c = (m >= 0).sum(1)
    r = np.nonzero(c == 3)[0]
    for q in ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5)):
        add((r, 0 * r), q)
    r = np.nonzero(c == 1)[0]                                        # turned so that the cut edge is edge 0
    turn = np.argmax(m[r] >= 0, 1)
    for q in ((0, 3, 2), (3, 1, 2)):
        add((r, turn), q)
    r = np.nonzero(c == 2)[0]                                        # turned so that the whole edge is edge 2
    turn = (np.argmax(m[r] < 0, 1) + 1) % 3
    for q in ((0, 3, 2), (3, 4, 2), (3, 1, 4)):
        add((r, turn), q)
    return W, np.vstack(out_t), [np.vstack([a[i] for a in out_a]) for i in range(len(A))]


def normals(V, T):
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), len(V)) for k in range(3)], 1)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def main():
    root, version, g = td_fbx.read(PATH)
    V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    edge = np.linalg.norm(V[T[:, 0]] - V[T[:, 1]], axis=1)
    M = V[T].mean(1)
    near = (M[:, 0] > WEST) & (M[:, 2] > LOW)
    print("[TD lip] %d triangles, %d at the head, their edges %.3f m" % (len(T), near.sum(), np.median(edge[near])))
    if np.median(edge[near]) < 0.05:
        print("[TD lip] it is fine already")
        return
    n, ni = td_fbx.get(g, b"Normals", 3, b"LayerElementNormal").astype(float), td_fbx.get(g, b"NormalsIndex", 0, b"LayerElementNormal")
    c, ci = td_fbx.get(g, b"Colors", 4, b"LayerElementColor").astype(float), td_fbx.get(g, b"ColorIndex", 0, b"LayerElementColor")
    uvs = [e for e in g.elems if e.id == b"LayerElementUV"]
    A = [n[ni].reshape(-1, 3, 3), c[ci].reshape(-1, 3, 4)]
    for e in uvs:
        A.append(np.array(td_fbx.kid(e, b"UV").props[0]).reshape(-1, 2)[np.array(td_fbx.kid(e, b"UVIndex").props[0])].reshape(-1, 3, 2))
    side = np.sign((A[0] * normals(V, T)[T]).sum(2).mean())
    # corners that lie in the same place twice, with triangles of no size between them, would tear open
    V, same = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    T = same.ravel()[T]
    real = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])
    T, A = T[real], [a[real] for a in A]
    old = V.copy()
    for step in (0.0, 0.18):
        M = V[T].mean(1)
        V, T, A = finer(V, T, A, (M[:, 0] > WEST + step) & (M[:, 2] > LOW + step))
    e = np.sort(np.stack([T, np.roll(T, -1, 1)], 2).reshape(-1, 2), 1)
    key, many = np.unique(e[:, 0] * len(V) + e[:, 1], return_counts=True)
    m = 0.5 * (V[key // len(V)] + V[key % len(V)])
    head = (m[:, 0] > WEST - 0.5) & (m[:, 2] > LOW - 0.5)
    print("[TD lip] at the head %d edges with one face, %d with more than two %s" % (((many == 1) & head).sum(), ((many > 2) & head).sum(), np.round(m[(many != 2) & head][:5], 2).tolist()))
    # blades of rock that are thinner than a hand is wide wear back into the wall: the cells left them like bent sheet metal
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    around = np.maximum(np.bincount(e[:, 0], minlength=len(V)), 1)

    def mean(x):
        return np.stack([np.bincount(e[:, 0], x[e[:, 1], k], len(V)) for k in range(x.shape[1])], 1) / around[:, None]

    def turned(V):
        """Triangles that fold back over their neighbours: seen from outside they would be holes."""
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-15)
        m = V[T].mean(1)
        return ((f * normals(V, T)[T].mean(1)).sum(1) < 0.25) & (m[:, 0] > WEST - 0.3) & (m[:, 2] > LOW - 0.3)

    def iron(V):
        first = turned(V).sum()
        for _ in range(40):
            bad = turned(V)
            if not bad.any():
                break
            on = np.zeros((len(V), 1))
            on[T[bad].ravel()] = 1
            V = np.where(mean(on) > 0, 0.5 * (V + mean(V)), V)
        print("[TD lip] %d turned triangles, %d left" % (first, turned(V).sum()))
        return V

    V = iron(V)
    w = sm(WEST + 0.2, WEST + 0.6, V[:, 0]) * sm(LOW + 0.2, LOW + 0.6, V[:, 2])
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    N = normals(V, T) * side
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
    thin = np.zeros((len(V), 1))
    for i in np.nonzero(w > 0)[0]:
        hit = tree.ray_cast(Vector(V[i] - N[i] * 0.003), Vector(-N[i]), 0.09)
        if hit[0] is not None and hit[3] > 0.004:
            thin[i] = min(1.0, (0.09 - hit[3]) / 0.04)
    many = (thin > 0).sum()
    for _ in range(3):
        thin = np.maximum(thin, mean(thin))
    for _ in range(6):
        thin = mean(thin)
    thin *= w[:, None]
    for _ in range(90):
        V = V + 0.6 * thin * (mean(V) - V)
    # what water and frost have left: shallow hollows as long as a hand, small bumps, and chips off whatever stands out
    N = normals(V, T) * side
    out = np.clip(-((mean(V) - V) * N).sum(1) / 0.0020, 0, 1)[:, None]
    for _ in range(4):
        out = mean(out)
    out = sm(0.22, 0.62, out[:, 0])                                  # 1 along an edge; a single corner that stands out is none
    print("[TD lip] %d corners on thin blades" % many)
    level = sm(0.80, 0.95, N[:, 2])                                  # the trodden mud keeps nearly still
    lie = V * [1.0, 1.0, 1.6]                                        # beds lie level: longer along than up
    d = 0.0065 * noise(lie, 0.21, 5) + 0.0042 * noise(lie, 0.093, 6) + 0.0024 * noise(lie, 0.045, 7)
    d -= out * (0.003 + 0.010 * sm(-0.1, 0.5, noise(V, 0.13, 9)) + 0.004 * sm(0.0, 0.5, noise(V, 0.055, 10)))
    V2 = V + N * (d * w * (1 - 0.72 * level * (1 - out)))[:, None]
    V2 = iron(V2)
    fine = w[T].max(1) > 0
    N2 = normals(V2, T) * side
    A[0] = np.where(fine[:, None, None], N2[T], A[0])
    print("[TD lip] now %d triangles; moved %.1f mm on the average, %.1f at most; faces look %s" % (len(T), 1000 * np.abs(d * w)[w > 0].mean(), 1000 * np.abs(d * w).max(), "out" if side > 0 else "in, by the file's own rule"))
    if "--dry" not in sys.argv:
        p = T.copy()
        p[:, 2] = -p[:, 2] - 1
        count = np.arange(3 * len(T))
        td_fbx.put(g, b"Vertices", V2)
        td_fbx.put(g, b"PolygonVertexIndex", p)
        g.elems[:] = [k for k in g.elems if k.id != b"Edges"]        # they are found again on import
        for name, index, layer, x in ((b"Normals", b"NormalsIndex", b"LayerElementNormal", A[0]), (b"Colors", b"ColorIndex", b"LayerElementColor", A[1])):
            td_fbx.put(g, name, x, layer)
            td_fbx.put(g, index, count, layer)
        for e, x in zip(uvs, A[2:]):
            td_fbx.put(e, b"UV", x)
            td_fbx.put(e, b"UVIndex", count)
        for layer, name in ((b"LayerElementSmoothing", b"Smoothing"), (b"LayerElementMaterial", b"Materials")):
            e = td_fbx.kid(g, layer)
            how = bytes(td_fbx.kid(e, b"MappingInformationType").props[0])
            if how == b"ByPolygon":
                was = np.array(td_fbx.kid(e, name).props[0])
                assert (was == was[0]).all(), "%s differs from face to face" % name
                td_fbx.put(e, name, np.full(len(T), was[0]))
            elif how != b"AllSame":                                  # by edge: without edges it says nothing, and the normals are there
                g.elems.remove(e)
                for l in [k for k in g.elems if k.id == b"Layer"]:
                    l.elems[:] = [k for k in l.elems if k.id != b"LayerElement" or bytes(td_fbx.kid(k, b"Type").props[0]) != layer]
            print("[TD lip] %s: %s" % (layer.decode(), how.decode()))
        td_fbx.write(PATH, root, version)
        print("[TD lip] written")
    for a in sys.argv:
        if a.endswith(".png"):
            picture(V2, T if side > 0 else T[:, ::-1], a)
            picture(old, None, a.replace(".png", "_before.png"), root)


def picture(V, T, to, root=None):
    import bpy
    from mathutils import Vector
    if T is None:
        root, version, g = td_fbx.read(PATH) if "--dry" in sys.argv else (None, None, None)
        if g is None:
            return
        V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    me = bpy.data.meshes.new("s")
    me.from_pydata(V.tolist(), [], T.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    m = bpy.data.materials.new("m")
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.30, 0.26, 0.20, 1), 0.85
    me.materials.append(m)
    s = bpy.context.scene
    s.collection.objects.link(bpy.data.objects.new("s", me))
    eye = Vector((-2.2, 0.0, 54.72))
    look = (Vector((0.0, 0.0, 53.0)) - eye).to_track_quat("-Z", "Y").to_euler()
    l = bpy.data.lights.new("k", "SPOT")
    l.energy, l.shadow_soft_size, l.spot_size, l.spot_blend = 160, 0.012, 1.7, 1.0
    lo = bpy.data.objects.new("k", l)
    lo.location, lo.rotation_euler = eye + Vector((0.0, 0.0, 0.10)), look
    s.collection.objects.link(lo)
    cam = bpy.data.cameras.new("c")
    cam.angle = 1.57
    co = bpy.data.objects.new("c", cam)
    co.location, co.rotation_euler = eye, look
    s.collection.objects.link(co)
    s.camera = co
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 20, True
    s.render.resolution_x, s.render.resolution_y, s.render.filepath = 960, 540, to
    bpy.ops.render.render(write_still=True)


main()
