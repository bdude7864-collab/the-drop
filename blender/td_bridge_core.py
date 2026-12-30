# ==========================================================================
#  THE DROP  -  mission 1.1, the Graybridge bridge: the small modelling library its kit is built with (numpy, Blender 5.3).
#
#  Everything is a Part: vertices with their own UV (metres) and colour, quads and tris. Steel is made the way the
#  shops made it: plates with a hair of bevel on their edges, rolled angles with rounded toes, lacing bars with round
#  ends, button-head rivets, all placed as copies of one template.
#
#  Vertex colour drives the paint material (unreal/Python/td_ue_bridge_materials.py):
#    R how far the paint has gone (0 sound, 1 all rust)   G dirt that has settled   B rust weeping down   A open to the air (AO)
# ==========================================================================
import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
from mathutils.kdtree import KDTree

SOUND = (0.035, 0.0, 0.0, 1.0)


class Part:
    def __init__(self):
        self.v = np.zeros((0, 3))
        self.uv = np.zeros((0, 2))
        self.c = np.zeros((0, 4))
        self.q, self.qm, self.qs = np.zeros((0, 4), int), np.zeros(0, int), np.zeros(0, bool)
        self.t, self.tm, self.ts = np.zeros((0, 3), int), np.zeros(0, int), np.zeros(0, bool)
        self.riv = np.zeros((0, 7))                         # rivets on it: place, normal, how badly each one leaks

    def raw(self, v, uv, c, q=None, t=None, mat=0, smooth=False):
        n = len(self.v)
        v = np.asarray(v, float).reshape(-1, 3)
        c = np.asarray(c, float)
        c = np.broadcast_to(c, (len(v), 4)) if c.ndim == 1 else c
        self.v = np.vstack((self.v, v))
        self.uv = np.vstack((self.uv, np.asarray(uv, float).reshape(-1, 2)))
        self.c = np.vstack((self.c, c))
        if q is not None and len(q):
            q = np.asarray(q, int) + n
            self.q = np.vstack((self.q, q))
            self.qm = np.concatenate((self.qm, np.full(len(q), mat)))
            self.qs = np.concatenate((self.qs, np.full(len(q), smooth)))
        if t is not None and len(t):
            t = np.asarray(t, int) + n
            self.t = np.vstack((self.t, t))
            self.tm = np.concatenate((self.tm, np.full(len(t), mat)))
            self.ts = np.concatenate((self.ts, np.full(len(t), smooth)))
        return n

    def tris(self):
        return 2 * len(self.q) + len(self.t)


class Stack:
    """Collects parts and joins them once at the end (joining as you go would copy the arrays every time)."""
    def __init__(self):
        self.parts = []
        self.riv = []

    def add(self, part, M=None, uv=None, c=None, mat=None):
        self.parts.append((part, M, uv, c, mat))
        return self

    def many(self, part, Ms, seed=0, jitter=0.0, bad=None):
        """Copies of one template. bad: extra rust per copy (array), else random with a long tail times jitter."""
        r = np.random.default_rng(abs(int(seed)))
        Ms = np.asarray(Ms, float)
        n = len(Ms)
        if n == 0:
            return self
        out = Part()
        k = len(part.v)
        out.v = (np.einsum("nij,kj->nki", Ms[:, :3, :3], part.v) + Ms[:, None, :3, 3]).reshape(-1, 3)
        out.uv = (part.uv[None] + r.uniform(0, 7, (n, 1, 2))).reshape(-1, 2)
        c = np.repeat(part.c[None], n, 0).copy()
        extra = (r.uniform(0, 1, n) ** 4 * jitter) if bad is None else np.asarray(bad)
        c[:, :, 0] = np.clip(c[:, :, 0] + extra[:, None], 0, 1)
        out.c = c.reshape(-1, 4)
        off = (np.arange(n) * k)[:, None, None]
        flip = np.linalg.det(Ms[:, :3, :3]) < 0
        q = part.q[None] + off
        t = part.t[None] + off
        q[flip] = q[flip][:, :, ::-1]
        t[flip] = t[flip][:, :, ::-1]
        out.q, out.t = q.reshape(-1, 4), t.reshape(-1, 3)
        out.qm, out.tm = np.tile(part.qm, n), np.tile(part.tm, n)
        out.qs, out.ts = np.tile(part.qs, n), np.tile(part.ts, n)
        self.parts.append((out, None, None, None, None))
        return self

    def join(self):
        o = Part()
        vs, us, cs, qs, qm, qf, ts, tm, tf = [], [], [], [], [], [], [], [], []
        n = 0
        for (p, M, uv, c, mat) in self.parts:
            v, q, t = p.v, p.q, p.t
            if M is not None:
                M = np.asarray(M, float)
                v = v @ M[:3, :3].T + M[:3, 3]
                if np.linalg.det(M[:3, :3]) < 0:
                    q, t = q[:, ::-1], t[:, ::-1]
            vs.append(v)
            us.append(p.uv if uv is None else p.uv + np.asarray(uv))
            cs.append(p.c if c is None else np.clip(p.c + np.asarray(c), 0, 1))
            qs.append(q + n)
            ts.append(t + n)
            qm.append(p.qm if mat is None else np.full(len(q), mat))
            tm.append(p.tm if mat is None else np.full(len(t), mat))
            qf.append(p.qs)
            tf.append(p.ts)
            n += len(v)
        o.v, o.uv, o.c = np.vstack(vs), np.vstack(us), np.vstack(cs)
        o.q, o.qm, o.qs = np.vstack(qs), np.concatenate(qm), np.concatenate(qf)
        o.t, o.tm, o.ts = np.vstack(ts), np.concatenate(tm), np.concatenate(tf)
        riv = list(self.riv)
        for (p, M, _, _, _) in self.parts:
            if len(p.riv):
                w = p.riv.copy()
                if M is not None:
                    M = np.asarray(M, float)
                    w[:, :3] = w[:, :3] @ M[:3, :3].T + M[:3, 3]
                    w[:, 3:6] = w[:, 3:6] @ M[:3, :3].T
                riv.append(w)
        if riv:
            o.riv = np.vstack(riv)
        return o


# ------------------------------------------------------------------ frames
def frame(o, x, z):
    """4x4 with local +X along x and local +Z as near z as it can be."""
    x = np.asarray(x, float) / np.linalg.norm(x)
    z = np.asarray(z, float)
    y = np.cross(z, x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


def frames_on(points, normal, seed=0, spin=True, tilt=0.0, size=0.0):
    """One frame per point with +Z along normal, turned at random: rivets, bolts, drops."""
    r = np.random.default_rng(abs(int(seed)))
    P = np.asarray(points, float).reshape(-1, 3)
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    a = np.array((1.0, 0, 0)) if abs(n[0]) < 0.9 else np.array((0, 1.0, 0))
    u = np.cross(a, n)
    u /= np.linalg.norm(u)
    w = np.cross(n, u)
    th = r.uniform(0, 2 * np.pi, len(P)) if spin else np.zeros(len(P))
    U = np.cos(th)[:, None] * u + np.sin(th)[:, None] * w
    N = n + tilt * (r.uniform(-1, 1, (len(P), 1)) * u + r.uniform(-1, 1, (len(P), 1)) * w)
    N /= np.linalg.norm(N, axis=1)[:, None]
    W = np.cross(N, U)
    s = 1.0 + size * r.uniform(-1, 1, len(P))
    M = np.zeros((len(P), 4, 4))
    M[:, :3, 0], M[:, :3, 1], M[:, :3, 2], M[:, :3, 3] = U * s[:, None], W * s[:, None], N * s[:, None], P
    M[:, 3, 3] = 1.0
    return M


# ------------------------------------------------------------------ solids
def lines(a, b, d, bev=0.0):
    n = max(1, int(round((b - a - 2 * bev) / d)))
    return np.linspace(a + bev, b - bev, n + 1)


def rows(a, b, inner):
    """a, the places in between, b; without slivers."""
    q = np.asarray(sorted(inner), float)
    return np.concatenate(([a], q[(q > a + 0.004) & (q < b - 0.004)], [b]))


def box(lo, hi, d=0.12, bev=0.0016, c=SOUND, edge=0.42, mat=0, uvrot=False, uvoff=(0.0, 0.0), skip="", at=None):
    """A plate or bar. d: spacing of the vertices (the paint is painted on them); edge: how much worse it is at the edges;
    at: {axis: places} puts lines of vertices exactly there, for example where the rivets are."""
    p = Part()
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    size = hi - lo
    bev = min(bev, 0.3 * size.min())
    dd = d if isinstance(d, (tuple, list)) else (d, d, d)
    L = [lines(lo[i], hi[i], dd[i], bev) if not at or i not in at else rows(lo[i] + bev, hi[i] - bev, at[i]) for i in range(3)]
    c = np.asarray(c, float)
    grids = {}
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        lu, lv = (b, e) if size[b] >= size[e] else (e, b)
        if uvrot:
            lu, lv = lv, lu
        for s in (0, 1):
            B, E = np.meshgrid(L[b], L[e], indexing="ij")
            v = np.zeros(B.shape + (3,))
            v[..., a], v[..., b], v[..., e] = (hi if s else lo)[a], B, E
            uv = np.stack((v[..., lu] + uvoff[0] + 0.37 * a, v[..., lv] + uvoff[1] + 0.61 * a + 0.29 * s), -1)
            cc = np.broadcast_to(c, B.shape + (4,)).copy()
            rim = np.zeros(B.shape)
            rim[0, :] = rim[-1, :] = rim[:, 0] = rim[:, -1] = 1.0
            cc[..., 0] = np.clip(cc[..., 0] + edge * rim, 0, 1)
            nb, ne = B.shape
            i = np.arange(nb * ne).reshape(nb, ne)
            q = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)
            grids[(a, s)] = (v, uv, cc)
            if ("xyz"[a] + "-+"[s]) in skip:
                continue
            p.raw(v, uv, cc.reshape(-1, 4), q if s else q[:, ::-1], mat=mat)
    if bev <= 0:
        return p
    sharp = c.copy()
    sharp[0] = min(1.0, c[0] + edge * 1.35)
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        for s in (0, 1):
            for t in (0, 1):
                va, ua, _ = grids[(a, s)]
                vb, _, _ = grids[(b, t)]
                ra = va[-1 if t else 0, :, :]                     # face a, its rim at b = t, along e
                rb = vb[:, -1 if s else 0, :]                     # face b (axes e, a), its rim at a = s, along e
                ur = ua[-1 if t else 0, :, :]
                n = len(ra)
                v = np.vstack((ra, rb))
                uv = np.vstack((ur, ur + bev))
                i = np.arange(n - 1)
                q = np.stack((i, i + 1, i + 1 + n, i + n), -1)
                nrm = np.cross(ra[1] - ra[0], rb[0] - ra[0])
                out = np.zeros(3)
                out[a], out[b] = (1 if s else -1), (1 if t else -1)
                p.raw(v, uv, sharp, q if nrm @ out > 0 else q[:, ::-1], mat=mat)
    for s in (0, 1):
        for t in (0, 1):
            for u in (0, 1):
                k = [grids[(0, s)][0][-t, -u], grids[(1, t)][0][-u, -s], grids[(2, u)][0][-s, -t]]
                nrm = np.cross(k[1] - k[0], k[2] - k[0])
                out = np.array([1 if s else -1, 1 if t else -1, 1 if u else -1])
                p.raw(k, np.zeros((3, 2)) + uvoff, sharp, t=[(0, 1, 2) if nrm @ out > 0 else (0, 2, 1)], mat=mat)
    return p


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def extrude(runs, x0, x1, d=0.15, c=SOUND, mat=0, caps=True, uvoff=(0.0, 0.0), edge=0.42, xs=None, flat=0.026):
    """A rolled section along X. runs: polylines (y, z), counter-clockwise as seen from +X; the round ones shade smooth in themselves,
    the flat ones are split every `flat` metres so that they can take paint. xs: exact places for the vertices."""
    p = Part()
    xs = lines(x0, x1, d) if xs is None else rows(x0, x1, xs)
    peri = 0.0
    for run in runs:
        pts = np.asarray(run, float)
        curved = len(pts) > 2
        if not curved:
            n = max(1, int(round(np.linalg.norm(pts[1] - pts[0]) / flat)))
            pts = pts[0] + (pts[1] - pts[0]) * np.linspace(0, 1, n + 1)[:, None]
        seg = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))))
        X, K = np.meshgrid(xs, np.arange(len(pts)), indexing="ij")
        v = np.stack((X, pts[K, 0], pts[K, 1]), -1)
        uv = np.stack((X + uvoff[0], peri + seg[K] + uvoff[1]), -1)
        cc = np.broadcast_to(np.asarray(c, float), X.shape + (4,)).copy()
        rim = np.ones(X.shape) if curved else ((K == 0) | (K == len(pts) - 1)) * (0.8 if len(pts) > 2 else 1.0)
        cc[..., 0] = np.clip(cc[..., 0] + edge * rim, 0, 1)
        n, m = X.shape
        i = np.arange(n * m).reshape(n, m)
        q = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)
        p.raw(v, uv, cc.reshape(-1, 4), q[:, ::-1], mat=mat, smooth=curved)
        peri += seg[-1]
    if caps:
        poly = [pt for run in runs for pt in run[:-1]]
        tri = np.asarray(tessellate_polygon([[Vector((y, z, 0)) for y, z in poly]]), int)
        P2 = np.asarray(poly)
        a = P2[tri[:, 1]] - P2[tri[:, 0]]
        b = P2[tri[:, 2]] - P2[tri[:, 0]]
        ccw = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 0
        tri = np.where(ccw[:, None], tri, tri[:, ::-1])
        cc = np.asarray(c, float).copy()
        cc[0] = min(1.0, cc[0] + edge * 1.5)
        for x, tt in ((x1, tri), (x0, tri[:, ::-1])):
            v = np.column_stack((np.full(len(P2), x), P2))
            p.raw(v, P2 + uvoff, cc, t=tt, mat=mat)
    return p


def angle(a, b, t, sy=1, sz=1):
    """Runs of a rolled angle: heel at the origin, leg a along y, leg b along z, thickness t; sy, sz -1 turn it over."""
    rt, r = 0.35 * t, 0.8 * t
    runs = [[(0, 0), (a, 0)], [(a, 0), (a, t - rt)], arc(a - rt, t - rt, rt, 0, 90, 2), [(a - rt, t), (t + r, t)], arc(t + r, t + r, r, 270, 180, 3),
            [(t, t + r), (t, b - rt)], arc(t - rt, b - rt, rt, 0, 90, 2), [(t - rt, b), (0, b)], [(0, b), (0, 0)]]
    runs = [[(y * sy, z * sz) for y, z in run] for run in runs]
    if sy * sz < 0:
        runs = [run[::-1] for run in runs[::-1]]
    return runs


def ibeam(h, w, tw, tf):
    """Runs of a rolled I: centred on y, from z 0 to h."""
    r = 0.9 * tw
    y, a = w / 2, tw / 2
    return [[(-y, 0), (y, 0)], [(y, 0), (y, tf)], [(y, tf), (a + r, tf)], arc(a + r, tf + r, r, 270, 180, 3), [(a, tf + r), (a, h - tf - r)],
            arc(a + r, h - tf - r, r, 180, 90, 3), [(a + r, h - tf), (y, h - tf)], [(y, h - tf), (y, h)], [(y, h), (-y, h)], [(-y, h), (-y, h - tf)],
            [(-y, h - tf), (-a - r, h - tf)], arc(-a - r, h - tf - r, r, 90, 0, 3), [(-a, h - tf - r), (-a, tf + r)], arc(-a - r, tf + r, r, 0, -90, 3),
            [(-a - r, tf), (-y, tf)], [(-y, tf), (-y, 0)]]


def channel(h, w, tw, tf):
    """Runs of a rolled channel: back on z axis at y 0, flanges to +y, z from 0 to h."""
    r = 0.9 * tw
    return [[(0, 0), (w, 0)], [(w, 0), (w, tf)], [(w, tf), (tw + r, tf)], arc(tw + r, tf + r, r, 270, 180, 3), [(tw, tf + r), (tw, h - tf - r)],
            arc(tw + r, h - tf - r, r, 180, 90, 3), [(tw + r, h - tf), (w, h - tf)], [(w, h - tf), (w, h)], [(w, h), (0, h)], [(0, h), (0, 0)]]


def rivet(r=0.018, h=0.0145, segs=12, rings=3, c=(0.16, 0.0, 0.0, 1.0), mat=0):
    """A button head, 22 mm shank: a flattened dome on +Z, its foot the rustiest."""
    p = Part()
    v, uv, cc = [], [], []
    for k in range(rings + 1):
        a = math.radians(90.0 * k / rings)
        rr, z = r * math.cos(a * 0.985), h * math.sin(a) ** 0.92
        for j in range(segs):
            th = 2 * math.pi * j / segs
            v.append((rr * math.cos(th), rr * math.sin(th), z - 0.0004))
            uv.append((rr * math.cos(th) * 1.3, rr * math.sin(th) * 1.3))
            cc.append((min(1, c[0] + (0.26 if k == 0 else 0.0)), c[1] + (0.35 if k == 0 else 0.0), c[2], c[3]))
    q = [(k * segs + j, k * segs + (j + 1) % segs, (k + 1) * segs + (j + 1) % segs, (k + 1) * segs + j) for k in range(rings) for j in range(segs)]
    p.raw(v, uv, cc, q, mat=mat, smooth=True)
    return p


def prism(n, r, z0, z1, c=SOUND, mat=0, bev=0.0, smooth=False, r1=None, caps=(True, True), phase=0.0):
    """An n-sided prism or cone along Z: bolt heads, washers, pipes' ends, cones."""
    p = Part()
    r1 = r if r1 is None else r1
    th = np.arange(n) * 2 * np.pi / n + phase
    ring = np.stack((np.cos(th), np.sin(th)), -1)
    prof = [(r, z0), (r1, z1)] if bev <= 0 else [(r, z0), (r1, z1 - bev), (r1 - bev * 1.7, z1)]
    v, uv, q = [], [], []
    if smooth:
        for (rr, z) in prof:
            v += [(rr * a, rr * b, z) for a, b in ring]
            uv += [(rr * 6.2832 * i / n, z) for i in range(n)]
        for k in range(len(prof) - 1):
            q += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    else:
        for k in range(len(prof) - 1):
            for i in range(n):
                a, b = ring[i], ring[(i + 1) % n]
                (ra, za), (rb, zb) = prof[k], prof[k + 1]
                j = len(v)
                v += [(ra * a[0], ra * a[1], za), (ra * b[0], ra * b[1], za), (rb * b[0], rb * b[1], zb), (rb * a[0], rb * a[1], zb)]
                w = 2 * r * math.sin(math.pi / n)
                uv += [(i * w, za), (i * w + w, za), (i * w + w, zb), (i * w, zb)]
                q.append((j, j + 1, j + 2, j + 3))
    p.raw(v, uv, c, q, mat=mat, smooth=smooth)
    for on, (rr, z), up in ((caps[0], prof[0], False), (caps[1], prof[-1], True)):
        if on and rr > 1e-6:
            vv = [(rr * a, rr * b, z) for a, b in ring]
            t = [(0, i, i + 1) if up else (0, i + 1, i) for i in range(1, n - 1)]
            p.raw(vv, [(x, y) for x, y, _ in vv], c, t=t, mat=mat)
    return p


def strap(L, w, t, segs=5, c=(0.10, 0.0, 0.0, 1.0), mat=0, foot=0.62):
    """A lacing bar with round ends, rivet centre to rivet centre L along X, lying from z 0 to t; rusty at its feet, sound in the middle."""
    r = w / 2
    xs = np.array((0.0, min(0.045, 0.2 * L), 0.34 * L, 0.66 * L, L - min(0.045, 0.2 * L), L))
    pts = [(x, -r) for x in xs] + arc(L, 0, r, -90, 90, segs)[1:-1] + [(x, r) for x in xs[::-1]] + arc(0, 0, r, 90, 270, segs)[1:-1]
    p = Part()
    n = len(pts)
    P = np.asarray(pts)
    k = len(xs)
    e = segs - 1
    near = np.minimum(np.abs(P[:, 0]), np.abs(P[:, 0] - L))
    cc = np.broadcast_to(np.asarray(c, float), (n, 4)).copy()
    cc[:, 0] = np.clip(cc[:, 0] + foot * np.clip(1.15 - near / 0.055, 0, 1), 0, 1)
    up = [(i, i + 1, 2 * k + e - 2 - i, 2 * k + e - 1 - i) for i in range(k - 1)]                      # across the bar, station by station
    right = [k - 1] + list(range(k, k + e)) + [k + e]
    left = [2 * k + e - 1] + list(range(2 * k + e, n)) + [0]
    fan = [(f[0], f[i], f[i + 1]) for f in (right, left) for i in range(1, len(f) - 1)]
    for z, turn in ((t, 1), (0.0, -1)):
        p.raw(np.column_stack((P, np.full(n, z))), P, cc, [q[::turn] for q in up], [f[::turn] for f in fan], mat=mat)
    v = np.vstack((np.column_stack((P, np.zeros(n))), np.column_stack((P, np.full(n, t)))))
    q = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    peri = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    side = np.vstack((cc, cc))
    side[:, 0] = np.clip(side[:, 0] + 0.22, 0, 1)
    p.raw(v, np.vstack((np.column_stack((peri, np.zeros(n))), np.column_stack((peri, np.full(n, t))))), side, q, mat=mat, smooth=False)
    return p


def plate(poly, t, d=0.10, c=SOUND, mat=0, edge=0.42, uvoff=(0.0, 0.0)):
    """A cut plate: polygon (x, z) counter-clockwise as seen from -Y (x right, z up), from y 0 to t, filled with a grid so it takes paint."""
    P = np.asarray(poly, float)
    x0, z0 = P.min(0)
    x1, z1 = P.max(0)
    p = Part()
    xs, zs = lines(x0, x1, d), lines(z0, z1, d)
    inside = lambda x, z: all((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) > d * 0.35 * math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, np.roll(P, -1, 0)))
    pts = [Vector((x, z)) for x in xs for z in zs if inside(x, z)]
    rim = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        n = max(1, int(round(np.linalg.norm(b - a) / d)))
        rim += [Vector(a + (b - a) * i / n) for i in range(n)]
    from mathutils.geometry import delaunay_2d_cdt
    m = len(rim)
    vv, _, faces, _, _, _ = delaunay_2d_cdt(rim + pts, [(i, (i + 1) % m) for i in range(m)], [], 1, 1e-6)
    vv = np.asarray([(v.x, v.y) for v in vv])
    cc = np.broadcast_to(np.asarray(c, float), (len(vv), 4)).copy()
    cc[:m, 0] = np.clip(cc[:m, 0] + edge, 0, 1)
    f = np.asarray([tuple(q) for q in faces if len(q) == 3], int)
    for y, tt in ((0.0, f), (t, f[:, ::-1])):
        p.raw(np.column_stack((vv[:, 0], np.full(len(vv), y), vv[:, 1])), vv + np.asarray(uvoff) + (0.0 if y == 0 else 0.4), cc, t=tt, mat=mat)
    R = np.asarray([(v.x, v.y) for v in rim])
    v = np.vstack((np.column_stack((R[:, 0], np.zeros(m), R[:, 1])), np.column_stack((R[:, 0], np.full(m, t), R[:, 1]))))
    peri = np.arange(m) * d
    cs = np.asarray(c, float).copy()
    cs[0] = min(1.0, cs[0] + 1.4 * edge)
    p.raw(v, np.vstack((np.column_stack((peri, np.zeros(m))), np.column_stack((peri, np.full(m, t))))), cs, [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], mat=mat)
    return p


def tube(pts, r, segs=10, c=SOUND, mat=0, caps=True, uvoff=(0.0, 0.0)):
    """A pipe, rope or cable along a line of points; r may be one number or one per point."""
    P = np.asarray(pts, float)
    n = len(P)
    R = np.broadcast_to(np.asarray(r, float), (n,))
    T = np.gradient(P, axis=0) if n > 2 else np.repeat((P[1] - P[0])[None], 2, 0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    a = np.array((0, 0, 1.0)) if abs(T[0][2]) < 0.9 else np.array((1.0, 0, 0))
    U = np.cross(a, T[0])
    U /= np.linalg.norm(U)
    v, uv = [], []
    L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    for i in range(n):
        U = U - T[i] * (U @ T[i])
        U /= np.linalg.norm(U)
        W = np.cross(T[i], U)
        for j in range(segs + 1):
            th = 2 * math.pi * j / segs
            v.append(P[i] + R[i] * (math.cos(th) * U + math.sin(th) * W))
            uv.append((L[i] + uvoff[0], R[i] * th + uvoff[1]))
    s1 = segs + 1
    q = [(i * s1 + j, i * s1 + j + 1, (i + 1) * s1 + j + 1, (i + 1) * s1 + j) for i in range(n - 1) for j in range(segs)]
    p = Part()
    p.raw(v, uv, c, q, mat=mat, smooth=True)
    if caps:
        for i, up in ((0, False), (n - 1, True)):
            vv = np.asarray(v[i * s1:i * s1 + segs])
            t = [(0, j, j + 1) if up else (0, j + 1, j) for j in range(1, segs - 1)]
            p.raw(vv, np.zeros((segs, 2)), c, t=t, mat=mat)
    return p


# ------------------------------------------------------------------ weather, painted on the vertices
def normals(p):
    """Area-weighted vertex normals."""
    n = np.zeros_like(p.v)
    if len(p.q):
        a = np.cross(p.v[p.q[:, 2]] - p.v[p.q[:, 0]], p.v[p.q[:, 3]] - p.v[p.q[:, 1]])
        for k in range(4):
            np.add.at(n, p.q[:, k], a)
    if len(p.t):
        a = np.cross(p.v[p.t[:, 1]] - p.v[p.t[:, 0]], p.v[p.t[:, 2]] - p.v[p.t[:, 0]])
        for k in range(3):
            np.add.at(n, p.t[:, k], a)
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1.0
    return n / ln[:, None]


def weather(p, reach=0.30, rays=10, seed=1, drips=(), only=None, ledge=0.10):
    """AO into A, settled dirt into G, extra rust where water sits, weeping below the bad places into B.
    drips: (x, y sign or 0, z, strength, half width, length): rust that runs down the faces from there."""
    nr = normals(p)
    polys = [tuple(int(i) for i in q) for q in p.q] + [tuple(int(i) for i in t) for t in p.t]
    tree = BVHTree.FromPolygons([tuple(v) for v in p.v], polys)
    r = random.Random(seed)
    dirs = []
    for i in range(rays):
        z = 1.0 - (i + 0.5) / rays * 0.92
        a = 2.399963 * i + r.random()
        s = math.sqrt(1 - z * z)
        dirs.append((s * math.cos(a), s * math.sin(a), z))
    idx = range(len(p.v)) if only is None else only
    ao = np.ones(len(p.v))
    pool = np.zeros(len(p.v))
    cast = tree.ray_cast
    for i in idx:
        n = Vector(nr[i])
        o = Vector(p.v[i]) + n * 0.004
        t = n.orthogonal().normalized()
        b = n.cross(t)
        hit = 0.0
        for (x, y, z) in dirs:
            h = cast(o, t * x + b * y + n * z, reach)
            if h[0] is not None:
                hit += 1.0 - 0.6 * h[3] / reach
        ao[i] = 1.0 - hit / rays
        if abs(n.z) < 0.6:                                     # a wall just above a ledge: splash, dirt, wet for longest
            h = cast(o, Vector((0, 0, -1)), ledge)
            if h[0] is not None and h[1] is not None and h[1].z > 0.5:
                pool[i] = 1.0 - h[3] / ledge
    c = p.c.copy()
    up = np.clip(nr[:, 2], 0, 1)
    c[:, 3] = np.clip(ao, 0, 1)
    c[:, 1] = np.clip(c[:, 1] + 0.55 * up ** 2 + 0.45 * (1 - ao) + 0.5 * pool, 0, 1)
    c[:, 0] = np.clip(c[:, 0] + 0.10 * up ** 2 + 0.26 * pool + 0.10 * (1 - ao), 0, 1)
    side = np.abs(nr[:, 2]) < 0.5
    if len(p.riv):                                             # water sits under every head and runs out below it
        tree = KDTree(len(p.v))
        for i, v in enumerate(p.v):
            tree.insert(v, i)
        tree.balance()
        for row in p.riv:
            o, n, k = row[:3], row[3:6], row[6]
            for co, i, dist in tree.find_range(o, 0.075):
                v = p.v[i] - o
                if nr[i] @ n < 0.9 or abs(v @ n) > 0.004:
                    continue
                add = math.exp(-(dist / 0.024) ** 2)
                if abs(n[2]) < 0.5 and v[2] < 0.004:
                    run = math.exp(-((v[0] ** 2 + v[1] ** 2) / 0.018 ** 2)) * math.exp(v[2] / 0.05)
                    add = max(add, 0.7 * run)
                    c[i, 2] = min(1.0, c[i, 2] + 0.55 * k * run)
                c[i, 0] = min(1.0, max(c[i, 0], (0.30 + 0.70 * k) * add))
    for (x, s, z, k, w, L) in drips:
        dz = z - p.v[:, 2]
        near = side & (dz > -0.01) & (dz < 3 * L) & (np.abs(p.v[:, 0] - x) < 4 * w)
        if s:
            near &= (nr[:, 1] * s > 0.3)
        add = k * np.exp(-((p.v[:, 0] - x) / w) ** 2) * np.exp(-np.clip(dz, 0, None) / L)
        c[:, 2] = np.where(near, np.clip(c[:, 2] + add, 0, 1), c[:, 2])
        c[:, 0] = np.where(near, np.clip(c[:, 0] + 0.35 * add * np.exp(-np.clip(dz, 0, None) / (0.35 * L)), 0, 1), c[:, 0])
    p.c = c
    return p


# ------------------------------------------------------------------ out
def to_object(p, name, slots):
    me = bpy.data.meshes.new(name)
    nq, nt = len(p.q), len(p.t)
    me.vertices.add(len(p.v))
    me.vertices.foreach_set("co", p.v.astype(np.float32).ravel())
    loops = np.concatenate((p.q.ravel(), p.t.ravel()))
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops.astype(np.int32))
    me.polygons.add(nq + nt)
    start = np.concatenate((np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3))
    me.polygons.foreach_set("loop_start", start.astype(np.int32))
    used = np.unique(np.concatenate((p.qm, p.tm))).astype(int)
    remap = np.zeros(max(used) + 1, int)
    for i, m in enumerate(used):
        remap[m] = i
        me.materials.append(bpy.data.materials.get(slots[m]) or bpy.data.materials.new(slots[m]))
    me.polygons.foreach_set("material_index", remap[np.concatenate((p.qm, p.tm)).astype(int)].astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.concatenate((p.qs, p.ts)))
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", p.uv[loops].astype(np.float32).ravel())
    ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set("color", p.c.astype(np.float32).ravel())
    me.color_attributes.active_color = ca
    bad = me.validate(verbose=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, bad


def export(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=False, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_triangles=True,
                             use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type='LINEAR', path_mode='AUTO')
    return os.path.getsize(path)


def outward(p):
    """How many faces look inwards, for closed convex templates: a check on winding."""
    c = p.v.mean(0)
    bad = 0
    for q in p.q:
        a = p.v[q]
        bad += np.cross(a[2] - a[0], a[3] - a[1]) @ (a.mean(0) - c) < -1e-12
    for t in p.t:
        a = p.v[t]
        bad += np.cross(a[1] - a[0], a[2] - a[0]) @ (a.mean(0) - c) < -1e-12
    return bad
