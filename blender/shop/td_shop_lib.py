"""THE DROP - modelling helpers for Mr Okafor's shop, on top of the homes kit's (blender/td_home_lib.py). Blender 5.3, metres.

Vertex colour "Col" of things:   R how open the spot is to the air, G 1 on an edge that rubs, B a number per part, A 1 minus rust, rot or damp
Vertex colour "Col" of linings:  R a place that stayed fresh, G soot and dirt, B damp, A how open the spot is; their second UV holds what is worn off and dust
UV0 is in metres, or a place in one of the two printed atlases (td_shop_cells.py).
"""
import math
import os
import random
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import td_shop_cells as C  # noqa: E402
from td_home_lib import P, T, TAU, export, rotx, roty, rotz, tris, uniq  # noqa: E402,F401

PRINTS = ("MS_Signs", "MS_SignsGloss", "MS_PrintPaper", "M_Shop_LostWords", "M_Shop_FridgeSign")
FACES = {"-x": (0, 0), "+x": (0, 1), "-y": (1, 0), "+y": (1, 1), "-z": (2, 0), "+z": (2, 1)}


def n3(p, f=1.0, seed=0.0):
    return noise.noise(Vector((p[0] * f + seed, p[1] * f - seed * 0.7, p[2] * f + seed * 0.3)))


def fbm(p, f=1.0, seed=0.0, o=4):
    v, a, s = 0.0, 1.0, 0.0
    for _ in range(o):
        v, s = v + a * n3(p, f, seed), s + a
        a, f, seed = a * 0.5, f * 2.03, seed + 7.1
    return v / s


class S(P):
    """A piece of the shop."""

    def __init__(self, name, seed=0):
        super().__init__(name, seed)
        self.rot = None                      # a function (place, normal) -> 0 to 1: how rusty, rotten or damp a spot is
        self.origin = None

    # -------------------------------------------------------------- a rounded box in as many fields as it needs
    def gbox(self, c, s, m, n=(1, 1, 1), r=0.002, cells=None, deform=None, mat=None, seg=1, skip=(), grain=None, wear=True, slots=None, uvm=None):
        """A box of size s round c with edges rounded by r, its sides divided n times. cells: side -> name of a print (or (name, quarter turns, mirrored)).
        slots: side -> material. deform(point, (u, v, w) from -1 to 1) moves a point before the box is placed. skip: sides left open."""
        cells, slots = cells or {}, slots or {}
        h = Vector(s) / 2
        r = min(r, 0.49 * min(s))
        lines = []
        for a in range(3):
            e = [-h[a] + r * (1 - math.cos(math.pi / 2 * i / (seg + 1))) if seg > 1 else -h[a] + r * i / (seg + 0.0) for i in range(seg + 1)] if r > 0 else [-h[a]]
            inner = [-(h[a] - r) + 2 * (h[a] - r) * i / n[a] for i in range(n[a] + 1)]
            left = e[:-1] if r > 0 else []
            lines.append(left + inner + [-x for x in reversed(left)])
        N = [len(x) - 1 for x in lines]
        core = Vector([h[a] - r for a in range(3)])
        idx, bm, out = {}, self.bm, []
        rv = self.rng.random()
        off = (self.rng.random() * 3, self.rng.random() * 3)

        def vert(k):
            if k not in idx:
                p = Vector([lines[a][k[a]] for a in range(3)])
                q = Vector([max(-core[a], min(core[a], p[a])) for a in range(3)])
                d = p - q
                if d.length > 1e-9 and r > 0:
                    p = q + d.normalized() * r
                if deform:
                    p = Vector(deform(p, (p.x / h.x, p.y / h.y, p.z / h.z)))
                idx[k] = bm.verts.new(p + Vector(c))
            return idx[k]
        for side, (a, up) in FACES.items():
            if side in skip:
                continue
            o = [b for b in range(3) if b != a]
            si = self.slot(slots.get(side, m))
            cell = cells.get(side)
            if cell:
                cn, turn, mir = cell if isinstance(cell, tuple) else (cell, 0, False)
                u0, v0, u1, v1 = C.uv(cn)
            for i in range(N[o[0]]):
                for j in range(N[o[1]]):
                    ks = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        k = [0, 0, 0]
                        k[a], k[o[0]], k[o[1]] = (N[a] if up else 0), i + di, j + dj
                        ks.append(tuple(k))
                    if (up == 1) == (a == 1):                                 # wind outwards
                        ks = ks[::-1]
                    vs = [vert(k) for k in ks]
                    if len(set(vs)) < 4:
                        continue
                    try:
                        f = bm.faces.new(vs)
                    except ValueError:
                        continue
                    f.material_index, f.smooth = si, True
                    rim = wear and r > 0 and (i < seg or j < seg or i >= N[o[0]] - seg or j >= N[o[1]] - seg)
                    for l, k in zip(f.loops, ks):
                        x, y = lines[o[0]][k[o[0]]], lines[o[1]][k[o[1]]]
                        # seen from outside, u runs right and v up
                        flip = (a == 0 and up == 0) or (a == 1 and up == 1) or (a == 2 and up == 0)
                        if cell:
                            u, v = x / (2 * h[o[0]]) + 0.5, y / (2 * h[o[1]]) + 0.5
                            u = 1 - u if flip != bool(mir) else u
                            for _ in range(turn):
                                u, v = v, 1 - u
                            l[self.uv].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
                        else:
                            u, v = (-x if flip else x), y
                            if grain is not None and grain == o[0]:
                                u, v = v, u
                            l[self.uv].uv = (u + off[0], v + off[1]) if uvm is None else uvm(side, u, v)
                        l[self.col] = (1.0, 1.0 if rim else 0.0, rv, 1.0)
                    out.append(f)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(bm, matrix=X, verts=list(idx.values()))
        for f in out:
            f.normal_update()
        return out

    # -------------------------------------------------------------- turned things with a print round them
    def turned(self, prof, n=20, mat=None, squash=(1.0, 1.0), wobble=None, start=0.0):
        """prof: [(r, z, slot, print), ...]; each entry describes the ring and what covers the strip up to the next one. print: None (metres), a cell that goes
        round once from the bottom to the top of its run of strips, or ("disc", cell) for a flat lid."""
        bm, rings = self.bm, []
        for r, z, *_ in prof:
            if r < 1e-6:
                rings.append([bm.verts.new((0, 0, z))] * n)
            else:
                ring = []
                for k in range(n):
                    a = start + TAU * k / n
                    p = Vector((r * math.cos(a) * squash[0], r * math.sin(a) * squash[1], z))
                    ring.append(bm.verts.new(wobble(p, a) if wobble else p))
                rings.append(ring)
        runs, i = {}, 0
        while i < len(prof) - 1:                                             # how long each print's run is
            j = i
            while j < len(prof) - 1 and prof[j][3] == prof[i][3]:
                j += 1
            L = [0.0]
            for k in range(i, j):
                L.append(L[-1] + math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]))
            for k in range(i, j):
                runs[k] = (L[k - i], L[k - i + 1], L[-1])
            i = j
        out, rv = [], self.rng.random()
        for i in range(len(prof) - 1):
            r, z, slot, pr = prof[i]
            si = self.slot(slot)
            l0, l1, tot = runs[i]
            for k in range(n):
                q = (k + 1) % n
                vs = [rings[i][k], rings[i][q], rings[i + 1][q], rings[i + 1][k]]
                rr = [r, r, prof[i + 1][0], prof[i + 1][0]]
                an = [k, k + 1, k + 1, k]
                keep = [(v, a, w, t) for x, (v, a, w, t) in enumerate(zip(vs, an, rr, (l0, l0, l1, l1))) if v not in vs[:x]]
                if len(keep) < 3:
                    continue
                f = bm.faces.new([v[0] for v in keep])
                f.material_index, f.smooth = si, True
                for l, (_, a, w, t) in zip(f.loops, keep):
                    if pr is None:
                        l[self.uv].uv = (a * TAU * max(r, 0.01) / n, t)
                    elif isinstance(pr, tuple):
                        u0, v0, u1, v1 = C.uv(pr[1])
                        big = max(p[0] for p in prof if p[3] == pr)
                        x, y = w / big * math.cos(TAU * a / n) * 0.5 + 0.5, w / big * math.sin(TAU * a / n) * 0.5 + 0.5
                        l[self.uv].uv = (u0 + (u1 - u0) * x, v0 + (v1 - v0) * y)
                    else:
                        u0, v0, u1, v1 = C.uv(pr)
                        l[self.uv].uv = (u0 + (u1 - u0) * a / n, v0 + (v1 - v0) * t / tot)
                    l[self.col] = (1.0, 0.0, rv, 1.0)
                out.append(f)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(bm, matrix=X, verts=uniq(v for ring in rings for v in ring))
        for f in out:
            f.normal_update()
        return out

    # -------------------------------------------------------------- film bags
    def bag(self, w, h, t, m, cell, nu=10, nv=14, crimp=0.012, seed=1.0, mat=None, wrinkle=0.004, slump=0.0, back=None):
        """A pillow bag lying on its back, its print up; its crimped ends along +y and -y. slump: how far what is in it has run to the -y end."""
        bm, g, out = self.bm, {}, []
        rv = self.rng.random()
        for side in (1, -1):
            for i in range(nu + 1):
                for j in range(nv + 1):
                    u, v = 2 * i / nu - 1, 2 * j / nv - 1
                    if side < 0 and (abs(u) > 0.999 or abs(v) > 0.999):
                        g[(-1, i, j)] = g[(1, i, j)]
                        continue
                    vv = min(1.0, abs(v) * (1 + 2 * crimp / h))
                    hh = max(0.0, (1 - abs(u) ** 2.4)) ** 0.5 * max(0.0, (1 - vv ** 2.6)) ** 0.62
                    hh *= 1.0 + slump * (-v)
                    p = Vector((u * w / 2 * (1 - 0.10 * hh), v * h / 2 * (1 - 0.03 * hh), 0))
                    rad = noise.noise(Vector((u * 2.4 + seed, v * 7.0, side * 2.0))) + 0.6 * noise.noise(Vector((u * 7.0 + seed, v * 3.0 + 4, side * 5.0)))
                    pull = abs(v) ** 3 * math.sin(u * 26 + seed) * 0.35
                    p.z = side * (hh * t / 2 * (1 + 0.10 * rad)) + (rad + pull) * wrinkle * min(1.0, hh * 3 + 0.15)
                    g[(side, i, j)] = bm.verts.new(p)
        for side in (1, -1):
            sl = self.slot(m if side > 0 else (back[0] if back else m))
            u0, v0, u1, v1 = C.uv(cell if side > 0 or not back else back[1])
            for i in range(nu):
                for j in range(nv):
                    ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    if side < 0:
                        ks = ks[::-1]
                    vs = [g[(side, *k)] for k in ks]
                    if len(set(vs)) < 4:
                        continue
                    try:
                        f = bm.faces.new(vs)
                    except ValueError:
                        continue
                    f.material_index, f.smooth = sl, True
                    for l, k in zip(f.loops, ks):
                        u, v = k[0] / nu, k[1] / nv
                        u = 1 - u if side < 0 else u
                        l[self.uv].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
                        l[self.col] = (1, 1.0 if j in (0, nv - 1) else 0.0, rv, 1)
                    out.append(f)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(bm, matrix=X, verts=uniq(g.values()))
        for f in out:
            f.normal_update()
        return out

    # -------------------------------------------------------------- flat prints
    def print_(self, c, w, h, m, cell, mat=None, thick=0.0006, n=(1, 1), curl=None):
        """A sheet of paper or card standing in the XZ plane, its print towards -Y. curl(u, v) -> how far it stands off the wall."""
        u0, v0, u1, v1 = C.uv(cell)

        def fn(u, v):
            return (c[0] + (u - 0.5) * w, c[1] - (curl(u, v) if curl else 0.0), c[2] + (v - 0.5) * h)
        return self.sheet(fn, n[0], n[1], m, thick, u1 - u0, v1 - v0, mat, uv0=(u0, v0))

    # -------------------------------------------------------------- finishing
    def done(self, ao=18, ao_dist=0.30, ground=True, smooth=50):
        ob = super().done(ao, ao_dist, ground)
        me = ob.data
        if self.rot:
            col, nl = me.color_attributes["Col"], len(me.loops)
            a = np.zeros(nl * 4, np.float32)
            col.data.foreach_get("color", a)
            a = a.reshape(-1, 4)
            vi = np.zeros(nl, np.int32)
            me.loops.foreach_get("vertex_index", vi)
            v = np.array([1.0 - max(0.0, min(1.0, self.rot(q.co, q.normal))) for q in me.vertices], np.float32)
            a[:, 3] = v[vi]
            prints = {i for i, m in enumerate(me.materials) if m and m.name in PRINTS}
            if prints:                                                        # what is stuck or painted on the metal rusts from its edges only: it stays legible
                mi = np.zeros(len(me.polygons), np.int32)
                me.polygons.foreach_get("material_index", mi)
                on = np.repeat(np.isin(mi, list(prints)), np.array([p.loop_total for p in me.polygons]))
                a[on, 3] = 1.0 - (1.0 - a[on, 3]) * 0.18
            col.data.foreach_set("color", a.ravel())
        ob["cols"] = []
        return ob


# ------------------------------------------------------------------ walls, floors and ceilings
class Lining:
    """Flat surfaces in fields of about a hand's breadth that carry their wear. add() takes a corner, two edges (vectors), a slot and a function that says
    for a place (metres in the shop's frame) what is wrong with it: dict(fresh, dirt, damp, torn, dust, open, off), off moves the point along the normal."""

    def __init__(self, name):
        self.name, self.bm, self.slots = name, bmesh.new(), []
        self.uv, self.uv2 = self.bm.loops.layers.uv.new("UVMap"), self.bm.loops.layers.uv.new("Wear")
        self.col = self.bm.loops.layers.float_color.new("Col")

    def slot(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def add(self, o, eu, ev, m, fn=None, cell=0.10, holes=(), uv=None, cuts=None):
        """holes: rectangles (u0, u1, v0, v1) in metres along the edges; the fields are cut exactly at their sides. uv(place) -> (u, v), else metres."""
        o, eu, ev = Vector(o), Vector(eu), Vector(ev)
        lu, lv, si = eu.length, ev.length, self.slot(m)
        nu, nv = eu / lu, ev / lv
        nor = nu.cross(nv).normalized()

        def ticks(L, extra):
            t = [L * i / max(1, round(L / cell)) for i in range(max(1, round(L / cell)) + 1)]
            for x in extra:
                if 0 < x < L:
                    k = min(range(len(t)), key=lambda q: abs(t[q] - x))
                    if 0 < k < len(t) - 1 and t[k] not in extra:
                        t[k] = x
                    else:
                        t.append(x)
            return sorted(set(t))
        cu, cv = cuts or ((), ())
        tu = ticks(lu, [x for h in holes for x in h[:2]] + list(cu))
        tv = ticks(lv, [x for h in holes for x in h[2:]] + list(cv))
        pts, info = {}, {}
        for i, a in enumerate(tu):
            for j, b in enumerate(tv):
                p = o + nu * a + nv * b
                d = fn(p) if fn else {}
                info[(i, j)] = d
                pts[(i, j)] = self.bm.verts.new(p + nor * d.get("off", 0.0))
        for i in range(len(tu) - 1):
            for j in range(len(tv) - 1):
                mu, mv = (tu[i] + tu[i + 1]) / 2, (tv[j] + tv[j + 1]) / 2
                if any(h[0] < mu < h[1] and h[2] < mv < h[3] for h in holes):
                    continue
                ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                f = self.bm.faces.new([pts[k] for k in ks])
                f.material_index, f.smooth = si, True
                for l, k in zip(f.loops, ks):
                    d = info[k]
                    p = o + nu * tu[k[0]] + nv * tv[k[1]]
                    l[self.uv].uv = uv(p) if uv else (tu[k[0]], tv[k[1]])
                    l[self.uv2].uv = (d.get("torn", 0.0), d.get("dust", 0.0))
                    l[self.col] = (d.get("fresh", 0.0), d.get("dirt", 0.0), d.get("damp", 0.0), d.get("open", 1.0))
        for v in [v for v in pts.values() if not v.link_faces]:
            self.bm.verts.remove(v)
        return nor

    def slab(self, nor, thick):
        """Gives what has been added so far a back and sides, thick behind it: the engine's bounced light needs walls that are bodies, not sheets, and one body to a wall."""
        bm, front = self.bm, list(self.bm.faces)
        twin = {v: bm.verts.new(v.co - nor * thick) for v in list(bm.verts)}
        edge, back = [e for e in bm.edges if len(e.link_faces) == 1], set(twin.values())

        def like(f, vs, src):
            q = bm.faces.new(vs)
            q.material_index, q.smooth = f.material_index, False
            for l, m in zip(q.loops, src):
                l[self.uv].uv, l[self.uv2].uv, l[self.col] = m[self.uv].uv, (0.0, 0.0), (0.0, 0.6, 0.0, 0.5)
        for e in edge:
            f = e.link_faces[0]
            a = next(l for l in f.loops if l.edge == e)
            b = a.link_loop_next
            like(f, (b.vert, a.vert, twin[a.vert], twin[b.vert]), (b, a, a, b))
        for f in front:
            ls = list(f.loops)[::-1]
            like(f, [twin[l.vert] for l in ls], ls)
        bm.normal_update()
        bmesh.ops.dissolve_limit(bm, angle_limit=0.05, verts=list(twin.values()), edges=[e for e in bm.edges if e.verts[0] in back and e.verts[1] in back], use_dissolve_boundaries=False)

    def done(self):
        self.bm.normal_update()
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.set_sharp_from_angle(angle=math.radians(40))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob["cols"] = []
        return ob


def join(name, obs):
    """Several objects made here as one mesh, with the first one's name and origin."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    bm = bmesh.new()
    slots = []
    for ob in obs:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(ob.matrix_world)
        remap = []
        for m in ob.data.materials:
            if m.name not in slots:
                slots.append(m.name)
            remap.append(slots.index(m.name))
        idx = np.zeros(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", idx)
        if remap:
            me.polygons.foreach_set("material_index", np.array(remap, np.int32)[idx])
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    for ob in obs:
        bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob["cols"] = []
    return ob
