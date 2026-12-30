"""THE DROP - a small modelling kit for Low Bank's roofs and back yards (td_roof_kit.py, td_yard_kit.py).

Every object is built from real parts with real dimensions, in metres, Z up. One material, M_Roof_Prop, draws nearly all
of them, so what a surface is made of travels in the mesh:
  Col   sRGB albedo in RGB; how open the point is to the sky (baked ambient occlusion, 0..1) in A
  UV0   real-world metres, planar per face (cylinders: unrolled), for the tiling grunge and the brick
  UV1   (roughness, metallic)
  UV2   (tint group, part seed): the material gives every part its own colour per copy; groups are in GROUPS
Other slots: M_Yard_Brick (UV2.x 1: this wall may be whitewashed), M_Yard_Ground, M_City_RoofFelt.
"""
import contextlib
import math
import os
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = {"none": 0, "timber": 1, "door": 2, "cloth": 3, "plastic": 4, "unit": 5, "pot": 6, "tarp": 7, "glass": 8,
          "lit": 9, "paint": 10, "slate": 11}
PROP, BRICK, GROUND, FELT = "M_Roof_Prop", "M_Yard_Brick", "M_Yard_Ground", "M_City_RoofFelt"
# name: (linear albedo, roughness, metallic, tint group). A tinted part's albedo is a multiplier on the group's colour.
INK = {
    "galv": ((0.33, 0.34, 0.34), 0.52, 0.65, "none"), "alu": ((0.52, 0.52, 0.51), 0.42, 0.8, "none"),
    "steel": ((0.17, 0.175, 0.18), 0.55, 0.3, "none"), "rust": ((0.15, 0.062, 0.028), 0.95, 0.0, "none"),
    "lead": ((0.165, 0.17, 0.18), 0.62, 0.2, "none"), "felt": ((0.052, 0.053, 0.05), 0.93, 0.0, "none"),
    "feltgreen": ((0.07, 0.085, 0.065), 0.95, 0.0, "none"), "bitumen": ((0.014, 0.014, 0.015), 0.38, 0.0, "none"),
    "concrete": ((0.27, 0.26, 0.24), 0.93, 0.0, "none"), "mortar": ((0.33, 0.31, 0.27), 0.95, 0.0, "none"),
    "render": ((0.38, 0.36, 0.32), 0.92, 0.0, "none"), "slate": ((0.075, 0.08, 0.09), 0.6, 0.0, "slate"),
    "oldwood": ((0.17, 0.145, 0.115), 0.9, 0.0, "none"), "newwood": ((0.33, 0.23, 0.13), 0.85, 0.0, "none"),
    "timber": ((1.0, 1.0, 1.0), 0.88, 0.0, "timber"), "door": ((1.0, 1.0, 1.0), 0.5, 0.0, "door"),
    "white": ((0.58, 0.575, 0.54), 0.42, 0.0, "none"), "greypvc": ((0.20, 0.21, 0.22), 0.5, 0.0, "none"),
    "black": ((0.02, 0.02, 0.021), 0.6, 0.0, "none"), "cable": ((0.016, 0.016, 0.017), 0.65, 0.0, "none"),
    "foam": ((0.026, 0.026, 0.027), 0.92, 0.0, "none"), "copper": ((0.30, 0.14, 0.08), 0.5, 0.5, "none"),
    "unit": ((1.0, 1.0, 1.0), 0.5, 0.0, "unit"), "paint": ((1.0, 1.0, 1.0), 0.5, 0.0, "paint"),
    "pot": ((1.0, 1.0, 1.0), 0.85, 0.0, "pot"), "plastic": ((1.0, 1.0, 1.0), 0.45, 0.0, "plastic"),
    "cloth": ((1.0, 1.0, 1.0), 0.95, 0.0, "cloth"), "tarp": ((1.0, 1.0, 1.0), 0.55, 0.0, "tarp"),
    "glass": ((1.0, 1.0, 1.0), 0.12, 0.0, "glass"), "lit": ((1.0, 1.0, 1.0), 0.12, 0.0, "lit"),
    "rubber": ((0.022, 0.022, 0.023), 0.85, 0.0, "none"), "earth": ((0.06, 0.045, 0.031), 0.96, 0.0, "none"),
    "dark": ((0.006, 0.006, 0.007), 0.9, 0.0, "none"), "moss": ((0.05, 0.07, 0.02), 0.97, 0.0, "none"),
    "ceramic": ((0.62, 0.61, 0.57), 0.18, 0.0, "none"), "terracotta": ((0.32, 0.125, 0.06), 0.85, 0.0, "none"),
    "stone": ((0.29, 0.27, 0.23), 0.93, 0.0, "none"), "grp": ((0.42, 0.42, 0.38), 0.55, 0.0, "none"),
}


class Kit:
    def __init__(self, name, seed=1, ao=0.5, ground=True):
        self.name, self.ao, self.ground = name, ao, ground
        self.v, self.f, self.a, self.uv = [], [], [], []
        self.mats = []
        self.M = Matrix.Identity(4)
        self.rng = random.Random(seed)
        self.part = 0
        self.ink("galv")

    # -------------------------------------------------------------- what the next parts are made of
    def ink(self, name, mul=1.0, rough=None, metal=None, group=None, seed=None, mat=PROP):
        rgb, r, m, g = INK[name]
        self.cur = (mat, tuple(min(1.0, c * mul) for c in rgb), r if rough is None else rough, m if metal is None else metal,
                    GROUPS[group or g], self.next_seed() if seed is None else seed)
        return self

    def brick(self, paintable=False, mul=1.0):
        self.cur = (BRICK, (mul, mul, mul), 0.9, 0.0, 1 if paintable else 0, 0.0)
        return self

    def soil(self, kind):
        """M_Yard_Ground: 0 flags, 1 concrete, 2 brick paving, 3 bare earth, 4 setts, 5 gravel."""
        self.cur = (GROUND, (1.0, 1.0, 1.0), 0.95, 0.0, kind, 0.0)
        return self

    def next_seed(self):
        self.part += 1
        return (self.part * 0.61803) % 1.0

    @contextlib.contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        old = self.M
        sc = s if isinstance(s, (tuple, list)) else (s, s, s)
        self.M = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, "Z") \
            @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Diagonal((*sc, 1.0))
        try:
            yield self
        finally:
            self.M = old

    # -------------------------------------------------------------- raw geometry
    def mesh(self, verts, faces, smooth=False, uvs=None):
        i0 = len(self.v)
        self.v.extend(self.M @ Vector(p) for p in verts)
        if self.cur[0] not in self.mats:
            self.mats.append(self.cur[0])
        flip = self.M.determinant() < 0
        for k, f in enumerate(faces):
            idx = tuple(i0 + i for i in f)
            uv = list(uvs[k]) if uvs else None
            if flip:
                idx = idx[::-1]
                uv = uv[::-1] if uv else None
            self.f.append(idx)
            self.a.append(self.cur + (smooth,))
            self.uv.append(uv)

    def box(self, x0, x1, y0, y1, z0, z1, bev=0.0, skip=""):
        """Six faces (skip some: '-z+y'), or with chamfered edges."""
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        b = min(bev, (x1 - x0) * 0.45, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
        if b <= 1e-5:
            v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            fs = {"-y": (0, 1, 5, 4), "+x": (1, 2, 6, 5), "+y": (2, 3, 7, 6), "-x": (3, 0, 4, 7), "+z": (4, 5, 6, 7), "-z": (3, 2, 1, 0)}
            self.mesh(v, [f for k, f in fs.items() if k not in skip])
            return
        v, ix = [], {}
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    cx, cy, cz = (x1 if sx else x0), (y1 if sy else y0), (z1 if sz else z0)
                    dx, dy, dz = (-b if sx else b), (-b if sy else b), (-b if sz else b)
                    ix[(sx, sy, sz, "x")] = len(v)
                    v.append((cx, cy + dy, cz + dz))
                    ix[(sx, sy, sz, "y")] = len(v)
                    v.append((cx + dx, cy, cz + dz))
                    ix[(sx, sy, sz, "z")] = len(v)
                    v.append((cx + dx, cy + dy, cz))
        def I(sx, sy, sz, a):
            return ix[(sx, sy, sz, a)]
        fs = [(I(0, 0, 0, "y"), I(1, 0, 0, "y"), I(1, 0, 1, "y"), I(0, 0, 1, "y")), (I(1, 1, 0, "y"), I(0, 1, 0, "y"), I(0, 1, 1, "y"), I(1, 1, 1, "y")),
              (I(1, 0, 0, "x"), I(1, 1, 0, "x"), I(1, 1, 1, "x"), I(1, 0, 1, "x")), (I(0, 1, 0, "x"), I(0, 0, 0, "x"), I(0, 0, 1, "x"), I(0, 1, 1, "x")),
              (I(0, 0, 1, "z"), I(1, 0, 1, "z"), I(1, 1, 1, "z"), I(0, 1, 1, "z")), (I(0, 1, 0, "z"), I(1, 1, 0, "z"), I(1, 0, 0, "z"), I(0, 0, 0, "z"))]
        for sx in (0, 1):
            for sy in (0, 1):
                e = (I(sx, sy, 0, "x"), I(sx, sy, 0, "y"), I(sx, sy, 1, "y"), I(sx, sy, 1, "x"))
                fs.append(e if (sx + sy) % 2 == 0 else e[::-1])
            for sz in (0, 1):
                e = (I(sx, 0, sz, "x"), I(sx, 0, sz, "z"), I(sx, 1, sz, "z"), I(sx, 1, sz, "x"))
                fs.append(e if (sx + sz) % 2 == 1 else e[::-1])
        for sy in (0, 1):
            for sz in (0, 1):
                e = (I(0, sy, sz, "y"), I(0, sy, sz, "z"), I(1, sy, sz, "z"), I(1, sy, sz, "y"))
                fs.append(e if (sy + sz) % 2 == 0 else e[::-1])
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    e = (I(sx, sy, sz, "x"), I(sx, sy, sz, "y"), I(sx, sy, sz, "z"))
                    fs.append(e if (sx + sy + sz) % 2 == 1 else e[::-1])
        # every face outwards, whatever the corner tables say (the box is convex)
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        out = []
        for f in fs:
            p = [Vector(v[i]) for i in f]
            n = (p[1] - p[0]).cross(p[2] - p[0])
            out.append(f if n.dot(sum(p, Vector()) / len(p) - c) > 0 else f[::-1])
        self.mesh(v, out)

    def lathe(self, prof, n=16, smooth=True, caps=(True, True), arc=360.0):
        """Revolves [(radius, z), ...] (bottom to top for an outer wall) about local Z."""
        full = arc > 359.9
        m = n if full else n + 1
        v, f, uv = [], [], []
        for r, z in prof:
            for k in range(m):
                a = math.radians(arc) * k / n
                v.append((r * math.cos(a), r * math.sin(a), z))
        run = 0.0
        for j in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[j], prof[j + 1]
            d = math.hypot(r1 - r0, z1 - z0)
            rm = max(r0, r1, 0.01)
            for k in range(n):
                a, b = j * m + k, j * m + (k + 1) % m
                f.append((a, b, b + m, a + m))
                u0, u1 = math.radians(arc) * rm * k / n, math.radians(arc) * rm * (k + 1) / n
                uv.append(((u0, run), (u1, run), (u1, run + d), (u0, run + d)))
            run += d
        self.mesh(v, f, smooth, uv)
        if full:
            if caps[0] and prof[0][0] > 1e-4:
                r, z = prof[0]
                self.mesh([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)], [tuple(range(n))[::-1]])
            if caps[1] and prof[-1][0] > 1e-4:
                r, z = prof[-1]
                self.mesh([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)], [tuple(range(n))])

    def frame(self, p0, p1):
        d = (Vector(p1) - Vector(p0)).normalized()
        a = d.cross(Vector((0, 0, 1))) if abs(d.z) < 0.98 else d.cross(Vector((1, 0, 0)))
        a.normalize()
        b = d.cross(a)
        return Matrix((a, b, d)).transposed().to_4x4()

    def cyl(self, p0, p1, r, r1=None, n=12, caps=(True, True), bev=0.0, smooth=True):
        p0, p1 = Vector(p0), Vector(p1)
        L = (p1 - p0).length
        if L < 1e-6:
            return
        r1 = r if r1 is None else r1
        old = self.M
        self.M = old @ Matrix.Translation(p0) @ self.frame(p0, p1)
        prof = [(r, 0.0), (r1, L)] if bev <= 0 else [(r - bev, 0.0), (r, bev), (r1, L - bev), (r1 - bev, L)]
        self.lathe(prof, n, smooth, caps)
        self.M = old

    def tube(self, pts, r, n=8, caps=True, smooth=True):
        """A pipe or cable through the points, with mitred corners."""
        P = [Vector(p) for p in pts]
        P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > 1e-5]
        if len(P) < 2:
            return
        dirs = [(P[i + 1] - P[i]).normalized() for i in range(len(P) - 1)]
        d0 = dirs[0]
        a = d0.cross(Vector((0, 0, 1))) if abs(d0.z) < 0.95 else d0.cross(Vector((1, 0, 0)))
        a.normalize()
        last = d0.copy()
        v, f, uv, run = [], [], [], 0.0
        for i, p in enumerate(P):
            d = dirs[0] if i == 0 else dirs[-1] if i == len(P) - 1 else (dirs[i - 1] + dirs[i])
            if d.length < 1e-6:
                d = dirs[i]
            d.normalize()
            a = last.rotation_difference(d) @ a          # carried along without twisting
            a = (a - d * a.dot(d)).normalized()
            last = d.copy()
            b = d.cross(a)
            k = 1.0
            if 0 < i < len(P) - 1:
                k = 1.0 / max(0.35, math.cos(dirs[i - 1].angle(dirs[i], 0.0) / 2))
            side = dirs[i - 1].cross(dirs[i]) if 0 < i < len(P) - 1 else Vector((0, 0, 0))
            for q in range(n):
                t = 2 * math.pi * q / n
                o = a * math.cos(t) * r + b * math.sin(t) * r
                if side.length > 1e-4 and k > 1.001:           # stretch the ring in the plane of the bend
                    w = d.cross(side.normalized())
                    o += w * o.dot(w) * (k - 1.0)
                v.append(p + o)
            if i:
                L = (P[i] - P[i - 1]).length
                for q in range(n):
                    j, j2 = (i - 1) * n + q, (i - 1) * n + (q + 1) % n
                    f.append((j, j2, j2 + n, j + n))
                    u0, u1 = 2 * math.pi * r * q / n, 2 * math.pi * r * (q + 1) / n
                    uv.append(((u0, run), (u1, run), (u1, run + L), (u0, run + L)))
                run += L
        self.mesh(v, f, smooth, uv)
        if caps and n > 2:
            self.mesh(v[:n], [tuple(range(n))[::-1]])
            self.mesh(v[-n:], [tuple(range(n))])

    def cable(self, p0, p1, sag=0.1, r=0.008, seg=10, n=5):
        p0, p1 = Vector(p0), Vector(p1)
        self.tube([p0.lerp(p1, t / seg) - Vector((0, 0, sag * 4 * (t / seg) * (1 - t / seg))) for t in range(seg + 1)], r, n)

    def bend(self, p0, corner, p1, r, rb=0.1, n=8, steps=4):
        """A pipe from p0 to p1 round a corner with bend radius rb."""
        p0, c, p1 = Vector(p0), Vector(corner), Vector(p1)
        d0, d1 = (c - p0).normalized(), (p1 - c).normalized()
        a, b = c - d0 * rb, c + d1 * rb
        pts = [p0, a]
        for i in range(1, steps):
            t = i / steps
            pts.append(a.lerp(c, t).lerp(c.lerp(b, t), t))
        self.tube(pts + [b, p1], r, n)

    def grid(self, fn, nu, nv, thick=0.0, smooth=True, back=True):
        """A sheet through fn(u, v) for u, v in 0..1, facing du x dv; with a back and edges, so that it is seen from both
        sides, unless back is False (a lid with something solid under it)."""
        P = [[Vector(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        t = max(thick, 0.002)
        N = [[None] * (nu + 1) for _ in range(nv + 1)]
        for j in range(nv + 1):
            for i in range(nu + 1):
                du = P[j][min(i + 1, nu)] - P[j][max(i - 1, 0)]
                dv = P[min(j + 1, nv)][i] - P[max(j - 1, 0)][i]
                m = du.cross(dv)
                N[j][i] = m.normalized() if m.length > 1e-9 else Vector((0, 0, 1))
        W = nu + 1
        v = [P[j][i] for j in range(nv + 1) for i in range(W)]
        f = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(nv) for i in range(nu)]
        Lu = max((P[0][nu] - P[0][0]).length, 0.01)
        Lv = max((P[nv][0] - P[0][0]).length, 0.01)
        uv = [((i / nu * Lu, j / nv * Lv), ((i + 1) / nu * Lu, j / nv * Lv), ((i + 1) / nu * Lu, (j + 1) / nv * Lv), (i / nu * Lu, (j + 1) / nv * Lv)) for j in range(nv) for i in range(nu)]
        self.mesh(v, f, smooth, uv)
        if not back:
            return
        rear = [P[j][i] - N[j][i] * t for j in range(nv + 1) for i in range(W)]
        self.mesh(rear, [q[::-1] for q in f], smooth, [q[::-1] for q in uv])
        rim = [(j, 0) for j in range(nv, 0, -1)] + [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)]
        k = len(rim)
        ev = [P[j][i] for j, i in rim] + [P[j][i] - N[j][i] * t for j, i in rim]
        self.mesh(ev, [(q, k + q, k + (q + 1) % k, (q + 1) % k) for q in range(k)])

    def plate(self, pts, thick, bev=0.0):
        """A flat polygon with thickness, extruded against its normal."""
        P = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            n += (P[i] - P[0]).cross(P[i + 1] - P[0])
        n.normalize()
        k = len(P)
        self.mesh(P + [p - n * thick for p in P], [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)])

    def extrude(self, prof, p0, p1, up=(0, 0, 1), caps=True):
        """Sweeps a closed 2D outline [(side, up), ...] (counter-clockwise seen against the run) from p0 to p1."""
        p0, p1, up = Vector(p0), Vector(p1), Vector(up)
        d = (p1 - p0).normalized()
        s = up.cross(d).normalized()               # to the left of the run
        u = d.cross(s)
        k = len(prof)
        A = [p0 + s * -a + u * b for a, b in prof]
        B = [p1 + s * -a + u * b for a, b in prof]
        area = sum(prof[i][0] * prof[(i + 1) % k][1] - prof[(i + 1) % k][0] * prof[i][1] for i in range(k))
        f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
        ends = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] if caps else []
        if area > 0:
            f = [q[::-1] for q in f]
            ends = [q[::-1] for q in ends]
        # the run's left is -side, so a counter-clockwise outline faces out this way round
        self.mesh(A + B, [q for q in f] + ends)

    def blob(self, c, size, nu=10, nv=7, rough=0.12, seed=0, flat=0.0, smooth=True):
        """A lumpy closed shape: rubbish sacks, stones, cushions. flat: how much of its underside is pressed flat."""
        rng = random.Random(seed * 7 + 3)
        ph = [rng.uniform(0, 6.28) for _ in range(6)]
        v, c = [], Vector(c)
        def bump(a, b):
            return 1.0 + rough * (math.sin(3 * a + ph[0]) * math.cos(2 * b + ph[1]) + 0.6 * math.sin(5 * a + ph[2] + 2 * b) + 0.5 * math.cos(4 * b + ph[3] + a))
        for j in range(nv + 1):
            b = -math.pi / 2 + math.pi * j / nv
            for i in range(nu):
                a = 2 * math.pi * i / nu
                k = bump(a, b) if 0 < j < nv else 1.0
                p = Vector((math.cos(b) * math.cos(a) * size[0] / 2, math.cos(b) * math.sin(a) * size[1] / 2, math.sin(b) * size[2] / 2)) * k
                p.z = max(p.z, -size[2] / 2 * (1.0 - flat))
                v.append(c + p)
        f = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
        self.mesh(v, f, smooth)

    def louvres(self, x0, x1, z0, z1, y, n, depth=0.04):
        """Sloping blades in an opening that faces -Y."""
        h = (z1 - z0) / n
        for k in range(n):
            z = z0 + k * h
            self.plate(((x0, y, z), (x1, y, z), (x1, y + depth, z + h * 0.85), (x0, y + depth, z + h * 0.85)), 0.003)

    # -------------------------------------------------------------- into Blender
    def bake_open(self, rays=20):
        """Per face corner: the share of the sky and room it sees within self.ao metres (0 buried, 1 open)."""
        polys = []
        keep = []
        for i, f in enumerate(self.f):
            polys.append(f)
            keep.append(i)
        tree = BVHTree.FromPolygons(self.v, polys, all_triangles=False, epsilon=0.0)
        ga = math.pi * (3 - math.sqrt(5))
        base = []
        for i in range(rays):
            r = math.sqrt((i + 0.5) / rays)
            base.append((r * math.cos(ga * i), r * math.sin(ga * i), math.sqrt(1 - r * r)))
        out, memo = [], {}
        for f in self.f:
            P = [self.v[i] for i in f]
            c = sum(P, Vector()) / len(P)
            n = Vector((0, 0, 0))
            for i in range(1, len(P) - 1):
                n += (P[i] - P[0]).cross(P[i + 1] - P[0])
            if n.length < 1e-12:
                out.append([1.0] * len(P))
                continue
            n.normalize()
            t = n.orthogonal().normalized()
            b = n.cross(t)
            vals = []
            for p in P:
                key = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in memo:
                    d = c - p
                    q = p + d * min(0.25, 0.012 / max(d.length, 1e-6)) + n * 0.003
                    hits = 0.0
                    for (x, y, z) in base:
                        w = t * x + b * y + n * z
                        h = tree.ray_cast(q, w, self.ao)
                        dist = h[3] if h[0] is not None else None
                        if self.ground and w.z < -1e-4:
                            g = q.z / -w.z
                            if g < self.ao and (dist is None or g < dist):
                                dist = max(g, 0.0)
                        if dist is not None:
                            hits += 1.0 - 0.7 * dist / self.ao
                    memo[key] = max(0.0, 1.0 - hits / rays)
                vals.append(memo[key])
            out.append(vals)
        return out

    def build(self, coll=None, bake=True):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(p) for p in self.v], [], [list(f) for f in self.f])
        for m in self.mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", [self.mats.index(a[0]) for a in self.a])
        me.polygons.foreach_set("use_smooth", [bool(a[6]) for a in self.a])
        open_ = self.bake_open() if bake else [[1.0] * len(f) for f in self.f]
        uv0, uv1, uv2, col = [], [], [], []
        for f, a, uv, o in zip(self.f, self.a, self.uv, open_):
            pts = [self.v[i] for i in f]
            for (u, v) in (uv if uv else planar(pts)):
                uv0.extend((u, v))
            for k in range(len(f)):
                uv1.extend((a[2], a[3]))
                uv2.extend((float(a[4]), a[5]))
                col.extend((*a[1], o[k]))
        for name, data in (("UV0", uv0), ("UV1", uv1), ("UV2", uv2)):
            me.uv_layers.new(name=name).uv.foreach_set("vector", data)
        me.uv_layers.active_index = 0
        ca = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
        ca.data.foreach_set("color", col)
        me.color_attributes.active_color = ca
        me.set_sharp_from_angle(angle=math.radians(38))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        return ob

    def stats(self):
        xs, ys, zs = zip(*[tuple(p) for p in self.v])
        return {"tris": sum(len(f) - 2 for f in self.f), "min": [round(min(a), 2) for a in (xs, ys, zs)], "max": [round(max(a), 2) for a in (xs, ys, zs)],
                "mats": list(self.mats)}


def planar(pts):
    """Metres in the plane of the face: along the horizontal and up the slope (as td_city_lowbank.auto_uv)."""
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    if n.length < 1e-12:
        return [(p.x, p.y) for p in pts]
    n.normalize()
    if abs(n.z) > 0.999:
        return [(p.x, p.y) for p in pts]
    t = Vector((0, 0, 1)).cross(n).normalized()
    b = n.cross(t).normalized()
    return [(p.dot(t), p.dot(b)) for p in pts]


def export(ob, path):
    for o in bpy.context.scene.objects:
        if o.select_get():
            o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type="SRGB", path_mode="AUTO")
    ob.select_set(False)
    return os.path.getsize(path)


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
