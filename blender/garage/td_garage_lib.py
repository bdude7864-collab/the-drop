"""THE DROP - the workbench for the car park in Keel Street (Linux side: python3 with bpy, numpy, OpenCV, scipy and scikit-image). It is blender/cordon/td_cordon_lib.py with folders of its own.

Everything is built in millimetres, X out of the wall or towards the viewer, Z up. A piece is a list of islands: triangles with their UVs already laid out flat in
millimetres, so that a height in millimetres becomes a normal map without a high polygon model. The painter gets the place, the normal, the part and the part's own
coordinates of every texel and lays colour, roughness, metal and height on them. td_garage_rays.cpp does the rays, the noise and the distances.
"""
import ctypes
import hashlib
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_GARAGE_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "garage")))
TMP = os.environ.get("TD_GARAGE_TMP", "/tmp/garage/w")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)
F, TAU, PI = np.float32, math.tau, math.pi
_so = os.path.join(TMP, "rays_%s.so" % hashlib.md5(open(os.path.join(HERE, "td_garage_rays.cpp"), "rb").read()).hexdigest()[:8])
if not os.path.exists(_so):
    subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", _so, os.path.join(HERE, "td_garage_rays.cpp"), "-lpthread"], check=True)
R = ctypes.CDLL(_so)


def c32(a):
    return np.ascontiguousarray(a, F)


def _p(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def cf(x):
    return ctypes.c_float(float(x))


# ------------------------------------------------------------------ noise at places (n, 3), in millimetres
def fbm(P, cell, seed=0, oct=4, gain=0.5, mode=0):
    """About -1 to 1. cell: the size of the largest feature, one number or one per axis."""
    P = c32(P).reshape(-1, 3)
    c = (cell,) * 3 if np.isscalar(cell) else cell
    o = np.empty(len(P), F)
    R.fbm(_p(P), len(P), cf(1 / c[0]), cf(1 / c[1]), cf(1 / c[2]), int(seed), int(oct), cf(gain), int(mode), _p(o))
    return o


def cells(P, cell, seed=0, jitter=1.0):
    P = c32(P).reshape(-1, 3)
    a, b, i = (np.empty(len(P), F) for _ in range(3))
    R.worley(_p(P), len(P), cf(1.0 / cell), int(seed), cf(jitter), _p(a), _p(b), _p(i))
    return a, b, i


def dist_to(tri, P, far=50.0, which=False):
    tri, P = c32(tri), c32(P).reshape(-1, 3)
    o, t = np.empty(len(P), F), np.empty(len(P), np.int32)
    R.distance_(_p(tri), len(tri), _p(P), len(P), cf(far), _p(o), _p(t))
    return (o, t) if which else o


def open_sky(tri, P, N, rays=48, far=20.0, bias=0.02):
    tri, P, N = c32(tri), c32(P).reshape(-1, 3), c32(N).reshape(-1, 3)
    o = np.empty(len(P), F)
    R.occlusion(_p(tri), len(tri), _p(P), _p(N), len(P), int(rays), cf(far), cf(bias), _p(o))
    return o


def seg_dist(Q, S):
    Q, S = c32(Q).reshape(-1, 2), c32(S).reshape(-1, 4)
    o, k = np.empty(len(Q), F), np.empty(len(Q), np.int32)
    R.segments(_p(Q), len(Q), _p(S), len(S), _p(o), _p(k))
    return o, k


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def mix(a, b, t):
    return a + (b - a) * t


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rot(axis, deg):
    a = unit(np.array(axis, float))
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def srgb(*c):
    """A colour as it stands in a paint program, 0 to 255, in linear light."""
    c = np.asarray(c, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


# ------------------------------------------------------------------ meshes
class Mesh:
    def __init__(self, cut=1e9):
        self.isl = []                       # one dict per island
        self.cut = cut                      # no strip is longer than this, or it alone decides how fine all the others can be

    def add(self, part, V, T, UV, L=None, dens=1.0, obj="", keep=False, smooth=50.0):
        """An island. V (n, 3), T (k, 3) wound outwards, UV per point or per corner, L the part's own coordinates. dens: how much finer than the rest its texels are."""
        V, T = np.asarray(V, float), np.asarray(T, int)
        UV = np.asarray(UV, float)
        UV = UV[T] if UV.ndim == 2 else UV
        L = V if L is None else np.asarray(L, float)
        P = V[T]
        ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-7
        a = UV[ok]
        if len(a) == 0:
            return
        area = np.sum((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1]))
        if area < 0:                         # never a mirrored island: the light would come from the wrong side
            a = a * [-1, 1]
        self.isl.append(dict(part=part, obj=obj, P=P[ok], UV=a, L=L[T][ok], dens=dens, keep=keep, smooth=smooth))

    def grid(self, part, P, UV, L=None, flip=False, **k):
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        UV = np.asarray(UV, float)
        long = np.ptp(UV[..., 0].mean(1))
        if long > self.cut and nu > 8:
            e = np.linspace(0, nu - 1, int(math.ceil(long / self.cut)) + 1).astype(int)
            for a, b in zip(e[:-1], e[1:]):
                Mesh.grid(self, part, P[a:b + 1], UV[a:b + 1], None if L is None else np.asarray(L)[a:b + 1], flip, **k)
            return
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        a, b, c, d = (i * nv + j).ravel(), ((i + 1) * nv + j).ravel(), ((i + 1) * nv + j + 1).ravel(), (i * nv + j + 1).ravel()
        T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        self.add(part, P.reshape(-1, 3), T[:, ::-1] if flip else T, np.asarray(UV, float).reshape(-1, 2), None if L is None else np.asarray(L, float).reshape(-1, 3), **k)

    def moved(self, M=np.eye(3), at=(0, 0, 0), obj=None, parts=None, rename=None):
        o = Mesh(self.cut)
        for i in self.isl:
            if parts is None or i["part"] in parts:
                j = dict(i)
                j["P"] = i["P"] @ np.asarray(M).T + np.asarray(at, float)
                if obj is not None:
                    j["obj"] = obj
                if rename:
                    j["part"] = rename.get(i["part"], i["part"])
                o.isl.append(j)
        return o

    def copies(self, lib, M=np.eye(3), at=(0, 0, 0), obj="", bend=None):
        """Sets a piece of the pattern book down once more: it shares the texels of the first one. lib: a Mesh whose islands stand in this one under the object "_lib"."""
        for i in lib.isl:
            P = i["P"] - lib.seat
            if bend is not None:
                P = bend(P.reshape(-1, 3)).reshape(P.shape)
            self.isl.append(dict(i, P=P @ np.asarray(M).T + np.asarray(at, float), obj=obj, ref=i))

    def __iadd__(self, o):
        self.isl += o.isl
        return self

    def tri(self, obj=None, parts=None):
        return np.concatenate([i["P"] for i in self.isl if (obj is None or i["obj"] == obj) and (parts is None or i["part"] in parts)])

    def count(self, obj=None):
        return sum(len(i["P"]) for i in self.isl if obj is None or i["obj"] == obj)

    # -------------------------------------------------------------- shapes
    def lathe(self, part, prof, n=48, M=np.eye(3), at=(0, 0, 0), arc=(0, TAU), wob=None, cuts=(), **k):
        """prof: (radius, height) from below to above on the outside; turned about Z. cuts: rows where a new island begins."""
        prof = np.asarray(prof, float)
        th = np.linspace(arc[0], arc[1], n + 1)
        rows = [0] + sorted(cuts) + [len(prof) - 1]
        for a, b in zip(rows[:-1], rows[1:]):
            q = prof[a:b + 1]
            r, z = q[:, 0][None, :], q[:, 1][None, :]
            one = np.ones((n + 1, 1))
            rr = r * one
            if wob is not None:
                rr = rr * (1 + wob(th)[:, None])
            P = np.stack([rr * np.cos(th)[:, None], rr * np.sin(th)[:, None], z * one], -1)
            s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q[:, 0]), np.diff(q[:, 1])))])
            if np.abs(np.diff(q[:, 1])).sum() < 0.8 * np.abs(np.diff(q[:, 0])).sum():
                up = q[-1, 0] < q[0, 0]
                UV = np.stack([q[:, 0][None, :] * np.cos(th)[:, None] * (1 if up else -1), q[:, 0][None, :] * np.sin(th)[:, None]], -1)
            else:
                UV = np.stack([th[:, None] * q[:, 0].mean() * np.ones((1, len(q))), s[None, :] * one], -1)
            L = np.stack([th[:, None] * np.ones((1, len(q))), rr, z * one], -1)
            self.grid(part, P @ np.asarray(M).T + np.asarray(at, float), UV, L, **k)

    def tube(self, part, path, r, n=8, caps=True, twist=0.0, up=(0.13, 0.2, 0.97), **k):
        """A round bar along a path; r may be one number per point."""
        P = np.asarray(path, float)
        t = unit(np.gradient(P, axis=0))
        r = np.broadcast_to(np.asarray(r, float), (len(P),))
        a = np.empty_like(P)
        x = np.asarray(up, float)
        for i in range(len(P)):
            x = unit(x - t[i] * (x @ t[i]))
            a[i] = x
        b = np.cross(t, a)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        th = np.linspace(0, TAU, n + 1)[None, :] + twist * s[:, None]
        G = P[:, None] + r[:, None, None] * (np.cos(th)[..., None] * a[:, None] + np.sin(th)[..., None] * b[:, None])
        o, q = np.ones((1, n + 1)), np.linspace(0, TAU, n + 1)[None, :] * np.ones((len(P), 1))
        self.grid(part, G, np.stack([s[:, None] * o, q * r.mean()], -1), np.stack([s[:, None] * o, q, r[:, None] * o], -1), flip=True, **k)
        if caps:
            for e, sg in ((0, -1), (-1, 1)):
                V = np.concatenate([G[e][:-1], [P[e] + t[e] * sg * r[e] * 0.25]])
                q = np.arange(n)
                T = np.stack([q, (q + 1) % n, np.full(n, n)], 1)
                uv = np.concatenate([np.stack([np.cos(th[e][:-1]), np.sin(th[e][:-1])], 1) * r[e], [[0, 0]]])
                self.add(part, V, T if sg > 0 else T[:, ::-1], uv, np.column_stack([np.full(n + 1, s[e]), np.zeros(n + 1), np.zeros(n + 1)]), **k)

    def box(self, part, c, s, r=1.0, M=np.eye(3), seg=1, n=(1, 1, 1), skip=(), deform=None, at=None, **k):
        """A box of size s round c, its edges rounded by r. Every side is an island that ends in the middle of the rounding. L: the place in the box, before it is turned."""
        s, c, M = np.asarray(s, float), np.asarray(c, float), np.asarray(M, float)
        h = s / 2
        r = min(r, 0.49 * s.min())
        a45 = np.linspace(0, PI / 4, seg + 1)[1:]
        core = h - r
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3
            for sg in (-1, 1):
                if ("xyz"[a] if sg > 0 else "-" + "xyz"[a]) in skip:
                    continue

                def line(ax):
                    m = np.linspace(-core[ax], core[ax], n[ax] + 1)
                    return np.concatenate([-core[ax] - a45[::-1], m, core[ax] + a45]), np.concatenate([-(core[ax] + r * a45[::-1]), m, core[ax] + r * a45])
                (pu, fu), (pv, fv) = line(u), line(v)
                qu, qv = np.meshgrid(pu, pv, indexing="ij")
                eu, ev = np.clip(np.abs(qu) - core[u], 0, None) * np.sign(qu), np.clip(np.abs(qv) - core[v], 0, None) * np.sign(qv)
                d = unit(np.stack([np.tan(eu), np.tan(ev), np.ones_like(eu)], -1))
                P = np.zeros(qu.shape + (3,))
                P[..., u] = np.clip(qu, -core[u], core[u]) + r * d[..., 0]
                P[..., v] = np.clip(qv, -core[v], core[v]) + r * d[..., 1]
                P[..., a] = sg * (core[a] + r * d[..., 2])
                fU, fV = np.meshgrid(fu, fv, indexing="ij")
                Q = P if deform is None else deform(P + c) - c
                self.grid(part, Q @ M.T + (c if at is None else np.asarray(at, float)), np.stack([fU * sg, fV], -1), P, flip=sg < 0, **k)

    def slab(self, part, outline, holes, thick, r, bend, step=1.6, dens_back=0.6, **k):
        """A plate cut out of sheet: the outline (against the clock) and its holes (with the clock), closed lines (n, 2), edges rounded by r (a number, or a function of the
        points). bend(points, height) puts it into space. Its own coordinates are the flat ones, with the height over the middle as the third."""
        loops = [np.asarray(outline, float)] + [np.asarray(h, float) for h in holes]
        a45 = 1 - math.sin(PI / 4)
        rings = []
        for q in loops:
            d = np.roll(q, -1, 0) - np.roll(q, 1, 0)
            nrm = unit(np.stack([d[:, 1], -d[:, 0]], 1))                      # out of the material
            rr = np.broadcast_to(np.asarray(r(q) if callable(r) else r, float), (len(q),))[:, None]
            rings.append((q, nrm, rr))
        H = thick / 2
        dens = k.pop("dens", 1.0)

        def lay(q, h):
            return bend(q, np.broadcast_to(h, (len(q),)))
        for up in (1, -1):
            pts = [q - nrm * rr for q, nrm, rr in rings]
            lo, hi = loops[0].min(0), loops[0].max(0)
            x, y = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.866))
            x = x + (np.arange(x.shape[0]) % 2)[:, None] * step / 2
            g = np.stack([x.ravel(), y.ravel()], 1)
            d, _ = seg_dist(g, np.concatenate([np.concatenate([p, np.roll(p, -1, 0)], 1) for p in pts]))
            g = g[self._inside(g, pts) & (d > step * 0.55)]
            A = np.concatenate(pts + [g])
            T = Delaunay(A).simplices
            T = T[self._inside(A[T].mean(1), pts)]
            e1, e2 = A[T[:, 1]] - A[T[:, 0]], A[T[:, 2]] - A[T[:, 0]]
            back = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0
            T[back] = T[back][:, ::-1]
            self.add(part, lay(A, up * H), T if up > 0 else T[:, ::-1], A if up > 0 else A * [-1, 1], np.column_stack([A, np.full(len(A), up * H)]), dens=dens * (1 if up > 0 else dens_back), **k)
        for q, nrm, rr in rings:
            o0, o1, R2 = q - nrm * rr, q - nrm * rr * a45, rr[:, 0]
            cols = [(o0, H + 0 * R2), (o1, H - R2 * a45), (q, H - R2), (q, -H + R2), (o1, -H + R2 * a45), (o0, -H + 0 * R2)]
            P = np.stack([lay(a, b) for a, b in cols], 1)
            L = np.stack([np.column_stack([a, b]) for a, b in cols], 1)
            P, L, c = np.concatenate([P, P[:1]]), np.concatenate([L, L[:1]]), np.concatenate([q, q[:1]])
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
            v = np.array([0, 0.785, 1.57, 1.57, 2.355, 3.14]) * R2.mean() + np.array([0, 0, 0, 1, 1, 1]) * (thick - 2 * R2.mean())
            self.grid(part, P, np.stack([s[:, None] * np.ones((1, 6)), -v[None, :] * np.ones((len(c), 1))], -1), L, flip=True, dens=dens, **k)

    @staticmethod
    def _inside(g, loops):
        n = np.zeros(len(g), int)
        for q in loops:
            for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
                if y1 != y0:
                    n += ((y0 > g[:, 1]) != (y1 > g[:, 1])) & (g[:, 0] < (x1 - x0) * (g[:, 1] - y0) / (y1 - y0) + x0)
        return n % 2 == 1

    def soft(self, part, field, lo, hi, step, faces, angle=66.0, drop=None, whole=False, **k):
        """A lump out of a field (negative is inside), brought down to so many triangles and unwrapped. drop(middles, normals): triangles nobody will ever see."""
        from skimage import measure
        ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
        X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype(F)
        f = np.asarray(field(X.reshape(-1, 3))).reshape(X.shape[:3]).copy()
        for a in range(3):
            for e in (0, -1):
                s = [slice(None)] * 3
                s[a] = e
                f[tuple(s)] = np.maximum(f[tuple(s)], 0.01)
        V, T, _, _ = measure.marching_cubes(f, 0.0)
        if whole:                            # no crumbs that hang in the air
            _, lab = connected_components(coo_matrix((np.ones(len(T) * 2), (T[:, [0, 1]].ravel(), T[:, [1, 2]].ravel())), shape=(len(V), len(V))), directed=False)
            T = T[lab[T[:, 0]] == np.bincount(lab[T[:, 0]]).argmax()]
        V, T, UV = unwrap(V * step + np.asarray(lo, float), T, faces, angle, drop)
        for t in uv_islands(T, UV):
            self.add(part, V, T[t], UV[t], None, **k)


def bpy_():
    import bpy
    return bpy


def unwrap(V, T, faces, angle=66.0, drop=None):
    """Fewer triangles, all facing outwards, and Blender's smart projection, in millimetres."""
    bpy = bpy_()
    me = bpy.data.meshes.new("soft")
    me.from_pydata(np.asarray(V).tolist(), [], np.asarray(T).tolist())
    ob = bpy.data.objects.new("soft", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if faces and len(T) > faces:
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = faces / len(T)
        bpy.ops.object.modifier_apply(modifier="d")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    if drop is not None:
        import bmesh
        b = bmesh.from_edit_mesh(ob.data)
        fs = list(b.faces)
        q = drop(np.array([f.calc_center_median() for f in fs]), np.array([f.normal for f in fs]))
        bmesh.ops.delete(b, geom=[f for f, x in zip(fs, q) if x], context="FACES")
        bmesh.update_edit_mesh(ob.data)
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    t, l = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    me.loop_triangles.foreach_get("loops", l)
    v = np.empty(len(me.vertices) * 3, F)
    me.vertices.foreach_get("co", v)
    uv = np.empty(len(me.loops) * 2, F)
    me.uv_layers[0].data.foreach_get("uv", uv)
    V, T, UV = v.reshape(-1, 3).astype(float), t.reshape(-1, 3), uv.reshape(-1, 2)[l].reshape(-1, 3, 2).astype(float)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    P = V[T]
    a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum()
    a2 = np.abs((UV[:, 1, 0] - UV[:, 0, 0]) * (UV[:, 2, 1] - UV[:, 0, 1]) - (UV[:, 2, 0] - UV[:, 0, 0]) * (UV[:, 1, 1] - UV[:, 0, 1])).sum()
    return V, T, UV * math.sqrt(a3 / max(a2, 1e-12))


def uv_islands(T, UV):
    """The triangles that hang together in the UVs."""
    n = len(T)
    key = np.concatenate([T.reshape(-1, 1), np.round(UV.reshape(-1, 2) * 1000)], 1)
    _, vid = np.unique(key.astype(np.int64), axis=0, return_inverse=True)
    vid = vid.reshape(n, 3)
    g = coo_matrix((np.ones(n * 3), (np.repeat(np.arange(n), 3), vid.ravel())), shape=(n, vid.max() + 1)).tocsr()
    k, lab = connected_components(g @ g.T, directed=False)
    return [np.where(lab == i)[0] for i in range(k)]


def contour(f, lo, hi, step=0.1, space=1.0):
    """The line where a field in the plane is zero, against the clock, a point every `space` (a number, or a function of the points)."""
    from skimage import measure
    X, Y = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step), indexing="ij")
    c = max(measure.find_contours(f(X, Y), 0.0), key=len)[:-1] * step + np.asarray(lo, float)
    if np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) < 0:
        c = c[::-1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(c, -1, 0) - c, axis=1) / (space(c) if callable(space) else space))])
    q = np.linspace(0, s[-1], max(8, int(round(s[-1]))), endpoint=False)
    d = np.concatenate([c, c[:1]])
    return np.stack([np.interp(q, s, d[:, 0]), np.interp(q, s, d[:, 1])], 1)


def spline(P, n=12, closed=False):
    """A smooth line through points."""
    from scipy.interpolate import splev, splprep
    P = np.asarray(P, float)
    if closed:
        P = np.concatenate([P, P[:1]])
    tck, _ = splprep(P.T, s=0, per=closed, k=min(3, len(P) - 1))
    return np.stack(splev(np.linspace(0, 1, n), tck), 1)


# ------------------------------------------------------------------ the atlas
def _ids(keys):
    d = {}
    return [d.setdefault(k, len(d)) for k in keys]


def corner_normals(isl):
    """Smooth normals weighted by area, welded inside a part of an object; a crease sharper than the island's `smooth` stays a crease."""
    P = np.concatenate([i["P"] for i in isl])
    n = len(P)
    grp = np.concatenate([np.full(len(i["P"]), g) for i, g in zip(isl, _ids([(i["obj"], i["part"]) for i in isl]))])
    lim = np.cos(np.radians(np.concatenate([np.full(len(i["P"]), i["smooth"]) for i in isl])))
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(area, 1e-20)[:, None]
    key = np.concatenate([np.repeat(grp, 3)[:, None], np.round(P.reshape(-1, 3) * 500).astype(np.int64)], 1)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    o = np.argsort(vid, kind="stable")
    v, f = vid[o], np.repeat(np.arange(n), 3)[o]
    acc = np.zeros((len(o), 3))
    big = min(int(np.bincount(vid).max()), 40)
    for k in range(-big, big + 1):
        a = np.arange(max(0, -k), len(o) - max(0, k))
        b = a + k
        same = (v[a] == v[b]) & (np.einsum("ij,ij->i", fn[f[a]], fn[f[b]]) > lim[f[a]])
        acc[a[same]] += (fn[f[b]] * area[f[b]][:, None])[same]
    N = np.empty_like(acc)
    N[o] = unit(acc)
    return N.reshape(n, 3, 3), vid.reshape(n, 3)


def pack(isl, W, H, gutter=6):
    """Finds the largest scale (texels per millimetre) at which all islands lie side by side, and where each one lies."""
    box = []
    for i in isl:
        lo, hi = i["UV"].reshape(-1, 2).min(0), i["UV"].reshape(-1, 2).max(0)
        w, h = (hi - lo) * i["dens"]
        turn = (not i["keep"]) and h > w
        box.append((lo, (h, w) if turn else (w, h), turn))
    order = sorted(range(len(isl)), key=lambda k: -box[k][1][1])

    def lay(sc):
        sky, at = [(0, 0, W)], {}                           # x, height, width
        for k in order:
            w, h = int(math.ceil(box[k][1][0] * sc)) + gutter * 2, int(math.ceil(box[k][1][1] * sc)) + gutter * 2
            if w > W:
                return None
            best = None
            for s in range(len(sky)):
                x, y, left, e = sky[s][0], 0, w, s
                if x + w > W:
                    break
                while left > 0:
                    y = max(y, sky[e][1])
                    left -= sky[e][2]
                    e += 1
                if y + h <= H and (best is None or y + h < best[0]):
                    best = (y + h, x, y)
            if best is None:
                return None
            _, x, y = best
            at[k] = (x, y)
            new = [(x, y + h, w)]
            for a, b, c in sky:
                if a < x:
                    new.append((a, b, min(c, x - a)))
                if a + c > x + w:
                    q = max(a, x + w)
                    new.append((q, b, a + c - q))
            new.sort()
            sky = [new[0]]
            for q in new[1:]:
                if q[1] == sky[-1][1]:
                    sky[-1] = (sky[-1][0], q[1], sky[-1][2] + q[2])
                else:
                    sky.append(q)
        return at
    lo, hi = 1e-4, 200.0
    for _ in range(24):
        m = math.sqrt(lo * hi)
        if lay(m):
            lo = m
        else:
            hi = m
    at = lay(lo)
    for k, i in enumerate(isl):
        u = (i["UV"] - box[k][0]) * i["dens"] * lo
        if box[k][2]:
            u = np.stack([box[k][1][0] * lo - u[..., 1], u[..., 0]], -1)
        i["tex"] = np.stack([(u[..., 0] + at[k][0] + gutter) / W, (u[..., 1] + at[k][1] + gutter) / H], -1)
        i["mmpp"] = 1 / (lo * i["dens"])
    return lo


def outward(isl):
    """Turns round what has been built inside out. Islands that share edges have to run along them in opposite directions; a body that is closed then has to look away from its own middle.
    Whatever is not closed (sheets, the inside of a pipe) stays as it was made. Returns what it has turned, by object and part."""
    own = [k for k, i in enumerate(isl) if "ref" not in i and len(i["P"])]
    if not own:
        return {}
    P = np.concatenate([isl[k]["P"] for k in own])
    who = np.concatenate([np.full(len(isl[k]["P"]), j) for j, k in enumerate(own)])
    _, v = np.unique(np.round(P.reshape(-1, 3) / 0.02).astype(np.int64), axis=0, return_inverse=True)
    v = v.reshape(-1, 3)
    fine = (v[:, 0] != v[:, 1]) & (v[:, 1] != v[:, 2]) & (v[:, 0] != v[:, 2])
    v, w = v[fine], who[fine]
    a, b = np.concatenate([v[:, 0], v[:, 1], v[:, 2]]), np.concatenate([v[:, 1], v[:, 2], v[:, 0]])
    e = np.concatenate([w, w, w])
    lo, hi, up = np.minimum(a, b), np.maximum(a, b), a < b
    key = lo.astype(np.int64) * (int(v.max()) + 1) + hi
    order = np.argsort(key, kind="stable")
    key, e, up = key[order], e[order], up[order]
    first = np.concatenate([[True], key[1:] != key[:-1]])
    start = np.where(first)[0]
    n = np.diff(np.append(start, len(key)))
    two = start[n == 2]
    i, j, same = e[two], e[two + 1], up[two] == up[two + 1]
    m = len(own)
    whole = np.zeros(m)
    np.add.at(whole, e, 1.0)
    lone = np.zeros(m)
    np.add.at(lone, e[start[n == 1]], 1.0)
    diff = i != j
    votes = {}
    for p, q, s_ in zip(i[diff], j[diff], same[diff]):
        k = (min(p, q), max(p, q))
        votes[k] = votes.get(k, 0) + (1 if s_ else -1)
    near = [[] for _ in range(m)]
    for (p, q), s_ in votes.items():
        near[p].append((q, s_ > 0))
        near[q].append((p, s_ > 0))
    turn, seen, turned = np.zeros(m, bool), np.zeros(m, bool), {}
    for r in range(m):
        if seen[r]:
            continue
        seen[r], stack, body = True, [r], [r]
        while stack:
            p = stack.pop()
            for q, s_ in near[p]:
                if not seen[q]:
                    seen[q], turn[q] = True, turn[p] ^ s_
                    stack.append(q)
                    body.append(q)
        areas = [0.5 * np.cross(isl[own[q]]["P"][:, 1] - isl[own[q]]["P"][:, 0], isl[own[q]]["P"][:, 2] - isl[own[q]]["P"][:, 0]) for q in body]
        sides = np.linalg.norm(sum((-1.0 if turn[q] else 1.0) * d.sum(0) for q, d in zip(body, areas)))
        if lone[body].sum() > 0.03 * whole[body].sum() or sides > 0.06 * sum(np.linalg.norm(d, axis=1).sum() for d in areas):           # not closed
            turn[body] = False
            continue
        c = np.concatenate([isl[own[q]]["P"].reshape(-1, 3) for q in body]).mean(0)
        vol = sum((-1.0 if turn[q] else 1.0) * float(np.sum(np.cross(isl[own[q]]["P"][:, 0] - c, isl[own[q]]["P"][:, 1] - c) * (isl[own[q]]["P"][:, 2] - c))) for q in body)
        if vol < 0:
            turn[body] ^= True
    for r in np.where(turn)[0]:
        i_ = isl[own[r]]
        for k in ("P", "UV", "L"):
            i_[k] = i_[k][:, ::-1]
        k = "%s: %s" % (i_["obj"], i_["part"])
        turned[k] = turned.get(k, 0) + 1
    return turned


class Atlas:
    """One set of textures and all the islands that share it."""

    def __init__(self, mesh, W=2048, H=None, gutter=6, rays=40, far=18.0, name="x"):
        self.m, self.W, self.H, self.name = mesh, W, H or W, name
        H = self.H
        isl = mesh.isl
        t = outward(isl)
        if t:
            print("%s: turned round, for they were inside out: %s" % (name, t), flush=True)
        own = [i for i in isl if "ref" not in i]
        self.scale = pack(own, W, H, gutter)
        for i in isl:
            if "ref" in i:
                i["tex"], i["mmpp"] = i["ref"]["tex"], i["ref"]["mmpp"]
        self.N, self.vid = corner_normals(isl)
        self.P, self.uv, self.L = (np.concatenate([i[k] for i in isl]) for k in ("P", "tex", "L"))
        self.isl = np.concatenate([np.full(len(i["P"]), k) for k, i in enumerate(isl)])
        mine = np.where(np.concatenate([np.full(len(i["P"]), "ref" not in i) for i in isl]))[0]
        n = len(mine)
        oP, oN, oT = np.zeros((H * W, 3), F), np.zeros((H * W, 3), F), np.empty(H * W, np.int32)
        uv, N, P, L = c32(self.uv[mine]), c32(self.N[mine]), c32(self.P[mine]), c32(self.L[mine])
        R.raster(_p(uv), _p(P), _p(N), n, W, H, cf(2.0), _p(oP), _p(oN), _p(oT))
        self.i = np.where(oT >= 0)[0]
        self.t = mine[oT[self.i]]
        self.p, self.n = oP[self.i], unit(oN[self.i]).astype(F)
        R.raster(_p(uv), _p(L), _p(N), n, W, H, cf(2.0), _p(oP), _p(oN), _p(oT))
        self.l = oP[self.i].copy()
        self.k = len(self.i)
        # numbers, not names: a name for each of sixteen million texels would fill the memory
        self.parts, self.objs = {}, {}
        code = [(self.parts.setdefault(i["part"], len(self.parts)), self.objs.setdefault(i["obj"], len(self.objs))) for i in isl]
        code = np.array(code, np.int16)[self.isl][self.t]
        self.part, self._obj = code[:, 0].copy(), code[:, 1].copy()
        del oP, oN, oT, uv, N, P, L, code
        self.mmpp = np.array([i["mmpp"] for i in isl], F)[self.isl][self.t]
        self.c, self.r, self.me, self.h = np.full((self.k, 3), 0.5, F), np.full(self.k, 0.6, F), np.zeros(self.k, F), np.zeros(self.k, F)
        self.a = np.ones(self.k, F)                               # what the alpha of the colour says
        self.ao = self.rays(rays, far)
        print("%s: %d islands, %d triangles, %.2f texels per mm, %d%% covered" % (name, len(isl), len(self.P), self.scale, 100 * self.k / (W * H)), flush=True)

    def rays(self, rays, far, inner=False, bias=0.02, only=None):
        """How open every texel is (or, from the inside, how close an edge is), shot at half the size and kept on disk while the shape is the same."""
        key = hashlib.md5(self.uv.tobytes() + self.P.tobytes() + repr((rays, far, inner, bias, only, self.W)).encode()).hexdigest()[:16]
        f = os.path.join(TMP, "ao_%s.npy" % key)
        if os.path.exists(f):
            return np.load(f)
        y, x = self.i // self.W, self.i % self.W
        pick = (x % 2 == 0) & (y % 2 == 0)
        out = np.ones(self.k, F)
        for o in sorted(set(i["obj"] for i in self.m.isl if "ref" not in i)):
            q = np.where(pick & self.of(o))[0]
            if len(q):
                out[q] = open_sky(self.m.tri(o, only), self.p[q], self.n[q] * (-1 if inner else 1), rays, far, bias)
        full, w = np.zeros((self.H // 2 + 1, self.W // 2 + 1), F), np.zeros((self.H // 2 + 1, self.W // 2 + 1), F)
        full[y[pick] // 2, x[pick] // 2] = out[pick]
        w[y[pick] // 2, x[pick] // 2] = 1

        def g(a):
            return cv2.resize(cv2.GaussianBlur(a, (0, 0), 0.9), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
        a, b = g(full), g(w)
        out = np.where(b[y, x] > 1e-4, (a / np.maximum(b, 1e-4))[y, x], 1.0).astype(F)
        np.save(f, out)
        return out

    def on(self, *parts):
        m = np.zeros(self.k, bool)
        for s in parts:
            if s in self.parts:
                m |= self.part == self.parts[s]
        return m

    def of(self, obj):
        return self._obj == self.objs.get(obj, -1)

    def img(self, a, fill=0.0):
        o = np.full((self.H * self.W,) + a.shape[1:], fill, F)
        o[self.i] = a
        return o.reshape((self.H, self.W) + a.shape[1:])

    def get(self, im):
        return im.reshape((self.H * self.W,) + im.shape[2:])[self.i]

    def spread(self, im):
        """Texels outside every island take what the nearest one has."""
        if not hasattr(self, "_near"):
            b = np.ones(self.H * self.W, bool)
            b[self.i] = False
            self._near = ndimage.distance_transform_edt(b.reshape(self.H, self.W), return_distances=False, return_indices=True)
        return im[self._near[0], self._near[1]]

    def blur(self, a, px):
        """Inside the islands."""
        w = cv2.GaussianBlur(self.img(np.ones(self.k, F)), (0, 0), px)
        return self.get(cv2.GaussianBlur(self.img(a), (0, 0), px) / np.maximum(w, 1e-4))

    def lay(self, m, colour=None, rough=None, metal=None):
        """A coat over what is there, as thick as m (0 to 1) says."""
        m = np.clip(np.asarray(m, F), 0, 1)
        if colour is not None:
            self.c += (np.asarray(colour, F) - self.c) * m[:, None]
        if rough is not None:
            self.r += (np.asarray(rough, F) - self.r) * m
        if metal is not None:
            self.me += (F(metal) - self.me) * m

    def lines(self, seed, n, mm=(3, 30), px=1.0, bend=0.25, ang=None, spread=0.4, bright=(0.25, 1.0)):
        """Scratches over the whole sheet, 0 to 1. ang: the direction most of them have, in radians."""
        r = np.random.default_rng(seed)
        im = np.zeros((self.H, self.W), np.uint8)
        for _ in range(n):
            le = math.exp(r.uniform(math.log(mm[0]), math.log(mm[1]))) * self.scale
            a = r.uniform(0, TAU) if ang is None else ang + r.normal(0, spread)
            k = np.linspace(0, le, max(3, int(le / 12)))
            d = a + r.normal(0, bend) / max(le, 1) * k
            q = np.stack([r.uniform(0, self.W) + np.cumsum(np.cos(d)) * (k[1] - k[0]), r.uniform(0, self.H) + np.cumsum(np.sin(d)) * (k[1] - k[0])], 1)
            cv2.polylines(im, [(q * 16).astype(np.int32)], False, int(255 * r.uniform(*bright)), 1 if px <= 1 or r.random() < 0.6 else int(round(px)), cv2.LINE_AA, 4)
        return self.get(im.astype(F) / 255)

    def normal(self, strength=1.0):
        h, w, mm = self.img(self.h), self.img(np.ones(self.k, F)), self.img(self.mmpp, 1.0)
        dx, dy = np.zeros_like(h), np.zeros_like(h)
        a, b = w[:, 2:] * w[:, 1:-1], w[:, :-2] * w[:, 1:-1]
        dx[:, 1:-1] = ((h[:, 2:] - h[:, 1:-1]) * a + (h[:, 1:-1] - h[:, :-2]) * b) / np.maximum(a + b, 1)
        a, b = w[2:] * w[1:-1], w[:-2] * w[1:-1]
        dy[1:-1] = -((h[2:] - h[1:-1]) * a + (h[1:-1] - h[:-2]) * b) / np.maximum(a + b, 1)
        n = np.stack([-dx / mm * strength, -dy / mm * strength, np.ones_like(h)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def save(self, name, alpha=False, size=None):
        bc = self.spread(self.img(to_srgb(self.c).astype(F)))
        orm = self.spread(self.img(np.stack([np.clip(self.ao, 0, 1), np.clip(self.r, 0.02, 1), np.clip(self.me, 0, 1)], -1).astype(F)))
        nn = self.spread(self.normal()) * 0.5 + 0.5
        bc = np.concatenate([bc, self.img(self.a)[..., None]], -1) if alpha else bc
        for k, im in (("BC", bc), ("ORM", orm), ("N", nn)):
            im = (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)
            im = im[..., [2, 1, 0, 3]] if im.shape[-1] == 4 else im[..., ::-1]
            if size:
                im = cv2.resize(im, size, interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(OUT, "T_Garage_%s_%s.png" % (name, k)), im)

    # -------------------------------------------------------------- into Blender
    def object(self, obj, name=None, mat=None, scale=0.001):
        bpy = bpy_()
        name = name or obj
        q = np.isin(self.isl, [k for k, i in enumerate(self.m.isl) if i["obj"] == obj])
        _, first, v = np.unique(self.vid[q].ravel(), return_index=True, return_inverse=True)
        V, T = self.P[q].reshape(-1, 3)[first] * scale, v.reshape(-1, 3)
        N, U = self.N[q], self.uv[q]
        keep = np.zeros(len(T), bool)
        keep[np.unique(np.sort(T, 1), axis=0, return_index=True)[1]] = True
        keep &= (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        T, N, U = T[keep], N[keep].reshape(-1, 3), U[keep].reshape(-1, 2)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], T.tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(F).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
        me.normals_split_custom_set(N.tolist())
        if mat is not None:
            me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def fbx(self, obj, mat="M_Garage", scale=0.001):
        bpy = bpy_()
        ob = self.object(obj, obj, bpy.data.materials.get(mat) or bpy.data.materials.new(mat), scale)
        for o in bpy.context.view_layer.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
        v = np.array([x.co for x in ob.data.vertices]) * 1000
        print("%s: %d triangles, from %s to %s mm" % (obj, len(ob.data.polygons), v.min(0).round(1), v.max(0).round(1)), flush=True)
        bpy.data.objects.remove(ob)


# ------------------------------------------------------------------ pictures, to look at things before they go into the engine
def flat(name, col, rough=0.6, metal=0.0):
    m = bpy_().data.materials.new(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    return m


def stage(sky=1.0, sun=0.0, sun_dir=(0.5, 0.4, 0.9), wall=None, exposure=0.0, floor=False):
    """An overcast sky, a sun if asked for, a wall behind or a floor below."""
    bpy = bpy_()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    c = bpy.context.scene
    w = bpy.data.worlds.get("w") or bpy.data.worlds.new("w")
    c.world = w
    nt = w.node_tree
    nt.nodes.clear()
    tc, xyz, mr, ra, bg, out = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB", "Background", "OutputWorld"))
    mr.inputs[1].default_value = -1.0
    nt.links.new(tc.outputs["Generated"], xyz.inputs[0])
    nt.links.new(xyz.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], ra.inputs[0])
    e = ra.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.10, 0.09, 0.08, 1)
    e[1].position, e[1].color = 0.95, (0.95, 1.0, 1.05, 1)
    e.new(0.47).color = (0.16, 0.15, 0.14, 1)
    e.new(0.53).color = (0.50, 0.54, 0.58, 1)
    nt.links.new(ra.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = sky
    nt.links.new(bg.outputs[0], out.inputs[0])
    if sun:
        from mathutils import Vector
        s = bpy.data.lights.new("s", "SUN")
        s.energy, s.angle = sun, 0.05
        o = bpy.data.objects.new("s", s)
        o.rotation_euler = Vector(sun_dir).to_track_quat("Z", "Y").to_euler()
        c.collection.objects.link(o)
    c.view_settings.exposure = exposure
    for on, name, pts, col in ((wall is not None, "wall", [(0, -2, -2), (0, 2, -2), (0, 2, 2), (0, -2, 2)], wall), (floor, "floor", [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], (0.16, 0.155, 0.15))):
        if on:
            me = bpy.data.meshes.new(name)
            me.from_pydata(pts, [], [(0, 1, 2, 3)])
            me.materials.append(flat(name, col, 0.95))
            c.collection.objects.link(bpy.data.objects.new(name, me))


def textured(name, alpha=False):
    m = bpy_().data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    def im(k, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy_().data.images.load(os.path.join(OUT, "T_Garage_%s_%s.png" % (name, k)), check_existing=False)
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return n
    c, o, n = im("BC", 0), im("ORM", 1), im("N", 1)
    s, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(c.outputs[0], b.inputs["Base Color"])
    if alpha:
        nt.links.new(c.outputs[1], b.inputs["Alpha"])
    nt.links.new(o.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs["Roughness"])
    nt.links.new(s.outputs[2], b.inputs["Metallic"])
    nt.links.new(n.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def shoot(path, eye, at, lens=50, res=(900, 800), samples=24, lamp=0.0, up=(0, 0, 1), scale=0.001):
    """eye and at in millimetres. lamp: watts of a head lamp at the eye."""
    bpy = bpy_()
    from mathutils import Matrix, Vector
    c = bpy.context.scene
    E, L = Vector(eye) * scale, Vector(at) * scale
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    c.collection.objects.link(co)
    c.camera = co
    cam.lens, cam.clip_start = lens, 0.002
    z = (E - L).normalized()
    x = Vector(up).cross(z).normalized()
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    co.matrix_world = Matrix.Translation(E) @ M
    lo = None
    if lamp:
        l = bpy.data.lights.new("l", "SPOT")
        l.energy, l.spot_size, l.spot_blend, l.shadow_soft_size = lamp, 1.3, 0.8, 0.014
        lo = bpy.data.objects.new("l", l)
        lo.matrix_world = Matrix.Translation(E + Vector((0, 0, 0.09))) @ M
        c.collection.objects.link(lo)
    c.render.engine = "CYCLES"
    c.cycles.samples, c.cycles.use_denoising = samples, True
    c.render.resolution_x, c.render.resolution_y = res
    c.render.filepath = path
    c.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)
    if lo:
        bpy.data.objects.remove(lo)
