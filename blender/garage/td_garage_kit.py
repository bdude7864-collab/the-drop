"""THE DROP - the car park in Keel Street, 1971: how it is built, and how it broke. (Linux side: python3 blender/garage/td_garage_deck.py makes the meshes.)

Everything stands in the frame the engine uses: metres, X out over the hole, Y to the right of somebody who looks that way, Z up, the origin on deck C's floor in the
middle of the torn edge. export() turns that into Blender's frame, so nobody else has to think about left and right hands.

Concrete is a field (negative inside) that is turned into triangles, so that every arris is a little round, chips are holes in the solid and a break is rough all the
way through. Vertex colours: R 1 on a broken face, 0 on a cast one; G how much rain gets there; B how far an arris is worn or chipped; A nothing yet.
UV0 is in metres, laid on by the side a triangle looks to; UV1 is the place on the deck: (x + 32) / 36, (y + 9) / 18.
"""
import math
import os
import sys
import time

import numpy as np
from skimage import measure

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_garage_lib as G  # noqa: E402

F = np.float32
sm, unit, fbm = G.sm, G.unit, G.fbm

# ------------------------------------------------------------------ measures, metres
REAR = -31.2                     # the outer face at the ramp's end
HALF, PAR = 8.2, 8.05            # outer and inner face of the parapets
STOREY = 2.85                    # floor to floor: 2.75 clear between the ribs, 2.25 under them, 2.15 under the beams along the sides
RIB, SLAB, BEAM = -0.60, -0.10, -0.70
COL_X, COL_Y = (-28.5, -21.0, -13.5, -6.0), 7.75
WALL_X = (-10.2, -9.95)          # two walls that brace the frame; what lies between them and the edge is the base
WALL_L, WALL_R = (-7.45, -4.9), (3.4, 7.45)
CORE = (-31.2, -26.6, 4.2, 8.2)  # the stairs: x0, x1, y0, y1
RAMP_X, RAMP_W = (-50.8, -31.2), 2.4
MAP = (-32.0, 36.0, -9.0, 18.0)  # the sheet that the floor and the ceiling are painted on

# where the decks end, (y, x): the break follows the ribs, so x is a rib's outer side, and between two of them it runs across
EDGE = {
    "C": [(-8.3, 1.75), (-7.55, 1.6), (-7.40, 1.0), (-4.1, 1.0), (-3.75, 0.4), (-1.9, 0.4), (-1.6, -0.2), (0.9, -0.2), (1.15, 0.4), (2.2, 0.4), (2.7, -0.8), (3.8, -0.8), (4.3, -2.0), (6.5, -2.0),
          (6.8, -1.4), (7.40, -1.4), (7.55, -0.3), (8.3, -0.1)],
    "D": [(-8.3, 2.45), (-7.55, 2.3), (-7.40, 1.0), (-5.2, 1.0), (-4.8, 0.4), (-2.7, 0.4), (-2.3, 1.0), (0.4, 1.0), (0.8, -0.2), (1.35, -0.2), (1.6, -0.8), (6.5, -0.8), (6.8, -0.2), (7.4, -0.2),
          (7.55, 0.5), (8.3, 0.7)],
    "B": [(-8.3, 3.0), (-7.55, 2.8), (-7.40, 2.2), (-4.7, 2.2), (-4.2, 1.6), (-1.7, 1.6), (-1.2, 2.2), (1.3, 2.2), (1.9, 1.0), (3.9, 1.0), (4.3, 1.6), (7.4, 1.6), (7.55, 2.3), (8.3, 2.5)],
}
SAG = {"C": (0.07, -3.0, 1.2), "D": (0.15, -5.0, 1.2), "B": (0.10, -3.0, 2.4)}


def sag(P, deck):
    """The end of a deck hangs a little."""
    P = np.array(P, float)
    a, x0, x1 = SAG[deck]
    t = np.clip((P[..., 0] - x0) / (x1 - x0), 0, 1.3)
    P[..., 2] -= a * t * t * (1.0 + 0.35 * np.sin(P[..., 1] * 0.7 + 1.0))
    return P


def edge_x(deck, y):
    e = np.array(EDGE[deck])
    return np.interp(y, e[:, 0], e[:, 1])


# ------------------------------------------------------------------ fields
def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def smin(a, b, k):
    return -smax(-a, -b, k)


def box(P, lo, hi, r=0.0):
    c, h = (np.asarray(lo, F) + np.asarray(hi, F)) / 2, (np.asarray(hi, F) - np.asarray(lo, F)) / 2 - r
    q = np.abs(P - c) - h
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def chamfer(P, lo, hi, c):
    """A box whose upright arrises are cut off by a fillet strip in the mould."""
    q = np.abs(P - (np.asarray(lo, F) + np.asarray(hi, F)) / 2) - (np.asarray(hi, F) - np.asarray(lo, F)) / 2
    return np.maximum(q.max(1), (q[:, 0] + q[:, 1] + c) / math.sqrt(2))


def hollow(x, z):
    """The trough between two ribs, seen along them: ribs 60 cm apart, 14 cm wide below and 20 above, 40 cm deep, and a fillet of 10 cm up to the slab."""
    u = np.abs((x + 0.3) % 0.6 - 0.3)
    w = 0.20 + 0.03 * np.clip((-0.20 - z) / 0.40, -0.5, 1.4)
    qx, qz = u - (w - 0.09), z - (SLAB - 0.09)
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - 0.09


def deck_solid(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ay = np.abs(y)
    block = np.maximum(np.maximum(z, RIB - z), np.maximum(ay - 7.6, REAR - x))
    end = ay - (6.98 - 0.06 * np.clip((z - RIB) / 0.4, 0, 1))
    body = smax(block, -np.maximum(hollow(x, z), end), 0.010)
    q = np.maximum(np.maximum(z, BEAM - z), np.maximum(np.maximum(7.45 - ay, ay - HALF), REAR - x))
    q = np.maximum(q, (BEAM - z + 7.45 - ay + 0.02) / math.sqrt(2))
    return np.minimum(body, q)


def facets(P, cell, seed):
    """Concrete breaks in lumps with flat sides: every cell of a net stands out or back by its own amount and is tilted its own way. About -1 to 1."""
    near, _, me = G.cells(P, cell, seed, 0.95)
    q = fbm(np.floor(me[:, None] * 9973.0) * F(0.137) + P * 0.02, 1.0, seed + 5, 1)
    return (me - 0.5) * 1.5 + 0.5 * q + (0.45 - near) * 0.5


def tear(P, deck, seed, up=0.0):
    """Beyond this it fell. The break is rough at every scale down to the stones; the slab on top breaks elsewhere than the ribs under it."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    A = np.column_stack([y, z, y * 0 + seed * 3.1])
    yy = y + 0.16 * fbm(A, 0.9, seed, 3) + 0.10 * facets(A, 0.33, seed + 1)
    X = edge_x(deck, yy)
    top = sm(-0.13, -0.09, z + 0.02 * fbm(A, 0.15, seed + 6, 3))
    B = np.column_stack([y, y * 0, y * 0 + seed])
    X = X + top * (0.06 + 0.10 * fbm(B, 0.8, seed + 2, 3) + 0.10 * facets(B, 0.24, seed + 8)) + up
    X = X + (np.abs(y) > 7.42) * (0.45 * (z + 0.35))
    rough = 0.05 * fbm(P, 0.50, seed + 3, 4, 0.5) + 0.050 * facets(P, 0.17, seed + 4) + 0.020 * facets(P, 0.055, seed + 7) + 0.008 * fbm(P, 0.03, seed + 9, 2)
    return (x - X - rough) / 1.5


# ------------------------------------------------------------------ from a field to triangles
def march(field, xs, ys, zs):
    n = (len(xs), len(ys), len(zs))
    f = np.empty(n, F)
    yz = np.stack(np.meshgrid(ys, zs, indexing="ij"), -1).reshape(-1, 2).astype(F)
    k = max(1, 3000000 // len(yz))
    for i in range(0, n[0], k):
        x = np.asarray(xs[i:i + k], F)
        f[i:i + k] = field(np.column_stack([np.repeat(x, len(yz)), np.tile(yz, (len(x), 1))])).reshape(len(x), n[1], n[2])
    V, T, _, _ = measure.marching_cubes(f, 0.0)
    for a, ax in enumerate((xs, ys, zs)):
        V[:, a] = np.interp(V[:, a], np.arange(n[a]), ax)
    return V.astype(float), T


def thin(V, T, faces):
    """Fewer triangles where nothing happens."""
    if len(T) <= faces:
        return V, T
    bpy = G.bpy_()
    me = bpy.data.meshes.new("t")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(len(T) * 3)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = faces / len(T)
    m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.empty(len(m2.vertices) * 3, F)
    m2.vertices.foreach_get("co", v)
    m2.calc_loop_triangles()
    t = np.empty(len(m2.loop_triangles) * 3, np.int32)
    m2.loop_triangles.foreach_get("vertices", t)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return v.reshape(-1, 3).astype(float), t.reshape(-1, 3)


def split_long(V, T, pick, most):
    """Cuts every side of the picked triangles that is longer than `most`, in all triangles that share it: colours that stand on the points need points. pick(V, T) -> mask."""
    for _ in range(12):
        m = pick(V, T)
        E = np.stack([T, np.roll(T, -1, 1)], -1)                     # corner i to corner i + 1
        k = np.sort(E, -1)
        key = k[..., 0].astype(np.int64) * len(V) + k[..., 1]
        long_ = np.linalg.norm(V[E[..., 0]] - V[E[..., 1]], axis=-1) > most
        cut = np.unique(key[m[:, None] & long_])
        if len(cut) == 0:
            break
        mid = np.searchsorted(cut, key)
        has = cut[np.minimum(mid, len(cut) - 1)] == key
        V = np.concatenate([V, (V[cut // len(V)] + V[cut % len(V)]) / 2])
        n0 = len(V) - len(cut)
        M = np.where(has, n0 + mid, -1)
        out = [T[~has.any(1)]]
        n = has.sum(1)
        for r in range(3):                                           # turned so that the cases below cover all
            A, B, C = T[:, r], T[:, (r + 1) % 3], T[:, (r + 2) % 3]
            ab, bc, ca = M[:, r], M[:, (r + 1) % 3], M[:, (r + 2) % 3]
            q = (n == 1) & (ab >= 0)
            out += [np.stack([A, ab, C], 1)[q], np.stack([ab, B, C], 1)[q]]
            q = (n == 2) & (ca < 0)
            out += [np.stack([ab, B, bc], 1)[q], np.stack([A, ab, bc], 1)[q], np.stack([A, bc, C], 1)[q]]
        q = n == 3
        a, b, c = M[q].T
        A, B, C = T[q].T
        out += [np.stack([A, a, c], 1), np.stack([a, B, b], 1), np.stack([c, b, C], 1), np.stack([a, b, c], 1)]
        T = np.concatenate(out)
    return V, T


def soft_normals(V, T, angle=38.0):
    """One normal a corner: the faces round a point that look about the same way, each by its size. Flat sides stay flat, arrises turn."""
    P = V[T]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    fu = fn / np.maximum(ar, 1e-20)[:, None]
    v = T.ravel()
    f = np.repeat(np.arange(len(T)), 3)
    o = np.argsort(v, kind="stable")
    vs, fs = v[o], f[o]
    acc = np.zeros((len(o), 3))
    lim, big = math.cos(math.radians(angle)), min(int(np.bincount(v).max()), 60)
    for k in range(-big, big + 1):
        a = np.arange(max(0, -k), len(o) - max(0, k))
        s = vs[a] == vs[a + k]
        a = a[s]
        s = np.einsum("ij,ij->i", fu[fs[a]], fu[fs[a + k]]) > lim
        a = a[s]
        acc[a] += fn[fs[a + k]]
    N = np.empty_like(acc)
    N[o] = unit(acc)
    return N.reshape(-1, 3, 3)


def side_uv(V, T):
    """Metres, laid on from the side a triangle looks to."""
    P = V[T]
    n = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    a = n.argmax(1)
    u = np.where((a == 0)[:, None], P[..., 1], P[..., 0])
    v = np.where((a == 2)[:, None], P[..., 1], -P[..., 2])
    return np.stack([u, v], -1)


def deck_uv(V, T):
    p = V[T]
    return np.stack([(p[..., 0] - MAP[0]) / MAP[1], (p[..., 1] - MAP[2]) / MAP[3]], -1)


class Part:
    """Triangles with everything the engine needs. slot: which material."""

    def __init__(self, V, T, slot="Concrete", col=None, uv=None, uv1=None, N=None, angle=38.0):
        V, T = np.asarray(V, float), np.asarray(T, int)
        ok = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-9
        T = T[ok]
        self.V, self.T = V, T
        self.N = soft_normals(V, T, angle) if N is None else N[ok]
        self.uv = side_uv(V, T) if uv is None else uv[ok]
        self.uv1 = deck_uv(V, T) if uv1 is None else uv1[ok]
        self.col = np.zeros((len(V), 4)) if col is None else np.broadcast_to(np.asarray(col, float), (len(V), 4)).copy()
        self.slot = np.array([slot] * len(T), dtype=object) if isinstance(slot, str) else np.asarray(slot, object)[ok]

    def moved(self, M=np.eye(3), at=(0, 0, 0), warp=None):
        o = object.__new__(Part)
        o.__dict__.update(self.__dict__)
        M = np.asarray(M, float)
        o.V = self.V @ M.T + np.asarray(at, float)
        if warp is not None:
            o.V = warp(o.V)
        o.N = self.N @ M.T
        return o


def join(parts):
    o = object.__new__(Part)
    n = np.cumsum([0] + [len(p.V) for p in parts])
    o.V, o.T = np.concatenate([p.V for p in parts]), np.concatenate([p.T + k for p, k in zip(parts, n)])
    o.N, o.uv, o.uv1 = (np.concatenate([getattr(p, k) for p in parts]) for k in ("N", "uv", "uv1"))
    o.col, o.slot = np.concatenate([p.col for p in parts]), np.concatenate([p.slot for p in parts])
    return o


def turn(axis, deg):
    """A turn as the engine's axes see it."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def plate(lo, hi, slot="Concrete", r=0.004, col=None, seg=None, **k):
    """A plain box with small bevels: for everything that was not cast."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    r = min(r, 0.45 * h.min())
    V, T = [], []
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            g = np.zeros((4, 4, 3))
            pu, pv = np.array([-h[u], -h[u] + r, h[u] - r, h[u]]), np.array([-h[v], -h[v] + r, h[v] - r, h[v]])
            g[..., u], g[..., v] = pu[:, None], pv[None, :]
            drop = np.zeros((4, 4))
            drop[[0, -1], :] = r * 0.45
            drop[:, [0, -1]] = r * 0.45
            g[..., a] = s * (h[a] - drop)
            # the rim of each side comes in to meet the next one half way round
            for ax, p in ((u, 0), (v, 1)):
                e = [0, -1]
                if p == 0:
                    g[e, :, ax] = np.sign(g[e, :, ax]) * (h[ax] - r * 0.45)
                else:
                    g[:, e, ax] = np.sign(g[:, e, ax]) * (h[ax] - r * 0.45)
            b = len(V) * 16
            V.append(g.reshape(-1, 3))
            for i in range(3):
                for j in range(3):
                    q = [b + i * 4 + j, b + (i + 1) * 4 + j, b + (i + 1) * 4 + j + 1, b + i * 4 + j + 1]
                    t = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
                    T += t if s > 0 else [x[::-1] for x in t]
    V = np.concatenate(V) + c
    V, T = weld(V, np.array(T))
    return Part(V, T, slot, col, angle=50.0, **k)


def weld(V, T, eps=1e-5):
    _, i, j = np.unique(np.round(V / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return V[i], j.ravel()[T]


def tube(path, r, n=8, slot="Steel", col=None, caps=True, flat=1.0, up=(0.13, 0.2, 0.97)):
    """A round bar along a line of points; r a number or one a point."""
    P = np.asarray(path, float)
    m = len(P)
    t = unit(np.gradient(P, axis=0))
    r = np.broadcast_to(np.asarray(r, float), (m,))
    a = np.empty_like(P)
    x = np.asarray(up, float)
    for i in range(m):
        x = x - t[i] * (x @ t[i])
        if np.linalg.norm(x) < 1e-6:
            x = np.array([1.0, 0.31, 0.17]) - t[i] * (t[i] @ [1.0, 0.31, 0.17])
        x = unit(x)
        a[i] = x
    b = np.cross(t, a)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    th = np.linspace(0, math.tau, n + 1)
    d = np.cos(th)[None, :, None] * a[:, None] + flat * np.sin(th)[None, :, None] * b[:, None]
    V = (P[:, None] + r[:, None, None] * d).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    q = np.stack([i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1], -1).reshape(-1, 4)
    T = np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]])
    uvv = np.stack([np.repeat(s, n + 1), np.tile(th * r.mean(), m)], -1)
    N = unit(d.reshape(-1, 3))
    T2, uv, nn = [T], [uvv[T]], [N[T]]
    if caps:
        for e, sg in ((0, -1), (m - 1, 1)):
            c = len(V)
            V = np.concatenate([V, [P[e]]])
            k = e * (n + 1) + np.arange(n)
            tt = np.stack([k, k + 1, np.full(n, c)], 1)
            tt = tt if sg > 0 else tt[:, ::-1]
            T2.append(tt)
            uv.append(np.zeros((n, 3, 2)))
            nn.append(np.broadcast_to(t[e] * sg, (n, 3, 3)))
    T, uv, nn = np.concatenate(T2), np.concatenate(uv), np.concatenate(nn)
    P3 = V[T]                                                       # outwards, whatever the frame did
    g = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0])
    f = np.einsum("ij,ij->i", g, nn.mean(1)) < 0
    T[f], uv[f], nn[f] = T[f][:, ::-1], uv[f][:, ::-1], nn[f][:, ::-1]
    return Part(V, T, slot, col, uv=uv, N=nn)


def outward(V, T):
    """Signed volume: marching cubes and mirrored frames are easily inside out."""
    P = V[T]
    return np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6


# ------------------------------------------------------------------ into a file
def export(name, part, precision=None):
    """One mesh asset. The engine's frame is left-handed: Y is turned round here and the triangles with it."""
    bpy = G.bpy_()
    p = part
    me = bpy.data.meshes.new(name)
    V = p.V * [1, -1, 1]
    T = p.T[:, ::-1]
    n = len(T)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    names = list(dict.fromkeys(p.slot.tolist()))
    for s in names:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.polygons.foreach_set("material_index", np.array([names.index(s) for s in p.slot], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    for nm, uv in (("UVMap", p.uv), ("Map", p.uv1)):
        q = uv[:, ::-1].copy()
        q[..., 1] = 1.0 - q[..., 1]                                 # the engine counts V from above
        me.uv_layers.new(name=nm).data.foreach_set("uv", q.astype(F).ravel())
    c = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    c.data.foreach_set("color", p.col[T].astype(F).ravel())
    me.update(calc_edges=True)
    me.normals_split_custom_set((p.N[:, ::-1] * [1, -1, 1]).reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    f = os.path.join(G.OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP",
                             colors_type="LINEAR")
    lo, hi = p.V.min(0), p.V.max(0)
    print("%-28s %7d triangles  %s  (%.2f %.2f %.2f) to (%.2f %.2f %.2f)  %.1f MB" % (name, n, names, *lo, *hi, os.path.getsize(f) / 1e6), flush=True)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


T0 = time.time()
