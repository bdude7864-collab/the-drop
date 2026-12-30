# ==========================================================================
#  THE DROP  -  the fire department's vehicle and rescue kit: the shared builder (Blender 5.3)
#  Used by blender/td_fire_engine.py and blender/td_fire_kit.py. A Kit collects geometry as plain lists, each face with
#  its surface (a key of SURF), its texture set and a texel weight; objects() turns it into meshes. Every primitive makes
#  its faces wound outwards, so nothing here ever recalculates normals. Edges sharper than 50 degrees stay hard, the
#  chamfers shade smooth (area-weighted normals), so every edge catches light.
#  Metres; the vehicle's nose is +X, its left (driver's) side +Y, Z up.
# ==========================================================================
import math
import os
import random
from contextlib import contextmanager

import bpy                      # first: outside Blender, bmesh and mathutils come with it
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("TD_FIRE_ROOT") or os.path.normpath(os.path.join(HERE, ".."))
FONTS = os.path.join(ROOT, "tools", "fonts")
PI, TAU = math.pi, math.tau
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def frame(o, xa, ya, za):
    """A matrix with the given origin and axes."""
    m = Matrix.Identity(4)
    for i, a in enumerate((xa, ya, za)):
        a = Vector(a)
        m[0][i], m[1][i], m[2][i] = a.x, a.y, a.z
    m[0][3], m[1][3], m[2][3] = o[0], o[1], o[2]
    return m


def side(s, y=0.0, x=0.0, z=0.0):
    """Frame on the vehicle's side s (+1 left, -1 right): local x runs to the viewer's right (so it is -s * X), y up, z out."""
    return frame((x, s * y, z), (-s, 0, 0), Z, (0, s, 0))


def front(x, y=0.0, z=0.0):
    return frame((x, y, z), Y, Z, X)


def rear(x, y=0.0, z=0.0):
    return frame((x, y, z), -Y, Z, -X)


def top(z, x=0.0, y=0.0):
    return frame((x, y, z), X, Y, Z)


def move(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def turn(deg, axis='Z'):
    return Matrix.Rotation(math.radians(deg), 4, axis)


# ------------------------------------------------------------------ 2D outlines
def rrect(x0, y0, x1, y1, r=0.0, n=4):
    """A rounded rectangle, counter-clockwise."""
    if x1 < x0:
        x0, x1 = x1, x0
    r = min(r, (x1 - x0) / 2 - 1e-5, (y1 - y0) / 2 - 1e-5)
    if r <= 1e-5:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -PI / 2), (x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, PI / 2), (x0 + r, y0 + r, PI)):
        for i in range(n + 1):
            t = a + PI / 2 * i / n
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def circle(cx, cy, r, n=24, ry=None, a0=0.0):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(a0 + TAU * i / n), cy + ry * math.sin(a0 + TAU * i / n)) for i in range(n)]


def arc(cx, cy, r, d0, d1, n):
    return [(cx + r * math.cos(math.radians(d0 + (d1 - d0) * i / n)), cy + r * math.sin(math.radians(d0 + (d1 - d0) * i / n))) for i in range(n + 1)]


def area2(lp):
    return sum(lp[i][0] * lp[(i + 1) % len(lp)][1] - lp[(i + 1) % len(lp)][0] * lp[i][1] for i in range(len(lp))) / 2.0


def inset(lp, d):
    """Moves a loop by d towards the material (which is on its left): counter-clockwise loops shrink, clockwise ones grow."""
    n = len(lp)
    out = []
    for i in range(n):
        a, b, c = Vector(lp[i - 1]), Vector(lp[i]), Vector(lp[(i + 1) % n])
        e0, e1 = (b - a), (c - b)
        if e0.length < 1e-9 or e1.length < 1e-9:
            e0 = e1 = e0 if e0.length > e1.length else e1
        e0.normalize()
        e1.normalize()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        k = 1.0 + n0.dot(n1)
        q = b + (n0 + n1) * (d / max(k, 0.35))
        out.append((q.x, q.y))
    return out


def clip(poly, nx, ny, d):
    """The part of a convex polygon where nx * x + ny * y >= d."""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        a, b = nx * p[0] + ny * p[1] - d, nx * q[0] + ny * q[1] - d
        if a >= 0:
            out.append(p)
        if (a > 0 > b) or (a < 0 < b):
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def fillet(pts, r, n=5, closed=False):
    """A polyline with its corners rounded to radius r."""
    pts = [Vector(p) for p in pts]
    m = len(pts)
    out = []
    for i in range(m):
        if not closed and i in (0, m - 1):
            out.append(pts[i])
            continue
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % m]
        u, v = (a - b), (c - b)
        lu, lv = u.length, v.length
        u.normalize()
        v.normalize()
        ang = u.angle(v)
        if ang > PI - 0.02 or r <= 0:
            out.append(b)
            continue
        t = min(r / math.tan(ang / 2), lu * 0.48, lv * 0.48)
        rr = t * math.tan(ang / 2)
        ctr = b + (u + v).normalized() * (rr / math.sin(ang / 2))
        p0, p1 = b + u * t, b + v * t
        w0, w1 = p0 - ctr, p1 - ctr
        full = w0.angle(w1)
        ax = w0.cross(w1).normalized()
        for k in range(n + 1):
            out.append(ctr + Matrix.Rotation(full * k / n, 3, ax) @ w0)
    return out


# ------------------------------------------------------------------ the chamfered box, worked out once
def _cbox():
    s = (-1, 1)
    vs, ix = [], {}
    for sx in s:
        for sy in s:
            for sz in s:
                for a in range(3):
                    ix[(sx, sy, sz, a)] = len(vs)
                    vs.append(((sx, sy, sz), a))
    def pos(v, h=1.0, b=0.3):
        c, a = v
        return Vector([c[i] * (h if i == a else h - b) for i in range(3)])
    fs = []
    for a in range(3):
        u, w = (a + 1) % 3, (a + 2) % 3
        for sg in s:
            ring = []
            for (p, q) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]
                c[a], c[u], c[w] = sg, p, q
                ring.append(ix[(c[0], c[1], c[2], a)])
            fs.append((ring, "xyz"[a] + ("+" if sg > 0 else "-")))
    for a in range(3):                        # edges parallel to axis a
        u, w = (a + 1) % 3, (a + 2) % 3
        for p in s:
            for q in s:
                c0, c1 = [0, 0, 0], [0, 0, 0]
                c0[a], c1[a] = -1, 1
                c0[u] = c1[u] = p
                c0[w] = c1[w] = q
                fs.append(([ix[(*c0, u)], ix[(*c1, u)], ix[(*c1, w)], ix[(*c0, w)]], None))
    for sx in s:
        for sy in s:
            for sz in s:
                fs.append(([ix[(sx, sy, sz, 0)], ix[(sx, sy, sz, 1)], ix[(sx, sy, sz, 2)]], None))
    out = []
    P = [pos(v) for v in vs]
    for ring, tag in fs:
        n = (P[ring[1]] - P[ring[0]]).cross(P[ring[2]] - P[ring[0]])
        c = sum((P[i] for i in ring), Vector()) / len(ring)
        out.append((ring if n.dot(c) > 0 else ring[::-1], tag))
    return vs, out


CB_V, CB_F = _cbox()
_fonts, _capH = {}, {}


class Kit:
    def __init__(self):
        self.v, self.f, self.fm, self.fs, self.fw = [], [], [], [], []
        self.uv = {}                                  # faces that bring their own UVs (the tape): face number -> corners
        self.M = Matrix.Identity(4)
        self.set, self.td = "Body", 1.0
        self.rng = random.Random(41)

    # ---- state
    @contextmanager
    def at(self, *Ms):
        old = self.M
        m = old.copy()
        for q in Ms:
            m = m @ q
        self.M = m
        yield self
        self.M = old

    @contextmanager
    def use(self, set=None, td=None):
        old = (self.set, self.td)
        self.set, self.td = set or old[0], old[1] if td is None else td
        yield self
        self.set, self.td = old

    def add(self, vs, fs, mat, td=None, uvs=None):
        base = len(self.v)
        M = self.M
        flip = M.determinant() < 0
        self.v.extend([(M @ Vector(p)).to_tuple() for p in vs])
        w = self.td if td is None else td
        many = not isinstance(mat, str)
        for i, f in enumerate(fs):
            g = [base + k for k in f]
            if uvs is not None:
                self.uv[len(self.f)] = uvs[i][::-1] if flip else uvs[i]
            self.f.append(g[::-1] if flip else g)
            self.fm.append(mat[i] if many else mat)
            self.fs.append(self.set)
            self.fw.append(w)

    # ---- primitives
    def box(self, mat, lo, hi, b=0.003, skip=(), rot=None):
        lo, hi = [min(p, q) for p, q in zip(lo, hi)], [max(p, q) for p, q in zip(lo, hi)]
        c = [(p + q) / 2 for p, q in zip(lo, hi)]
        h = [(q - p) / 2 for p, q in zip(lo, hi)]
        if isinstance(skip, str):
            skip = skip.split()
        if b <= 0.0:
            vs = [(sx * h[0], sy * h[1], sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            fs = [f for f, t in (((0, 1, 3, 2), "x-"), ((4, 6, 7, 5), "x+"), ((0, 4, 5, 1), "y-"), ((2, 3, 7, 6), "y+"),
                                 ((0, 2, 6, 4), "z-"), ((1, 5, 7, 3), "z+")) if t not in skip]
        else:
            b = min(b, min(h) * 0.8)
            vs = [tuple(sg[i] * (h[i] if i == a else h[i] - b) for i in range(3)) for sg, a in CB_V]
            fs = [f for f, t in CB_F if t is None or t not in skip]
        R = rot if rot is not None else None
        if R is not None:
            vs = [R @ Vector(p) for p in vs]
        self.add([(p[0] + c[0], p[1] + c[1], p[2] + c[2]) for p in vs], fs, mat)

    def cbox(self, mat, c, size, b=0.003, skip=(), rot=None):
        self.box(mat, [c[i] - size[i] / 2 for i in range(3)], [c[i] + size[i] / 2 for i in range(3)], b, skip, rot)

    def lathe(self, mat, o, ax, prof, seg=24, d0=0.0, d1=360.0, ref=None, mod=None, flip=False, angs=None):
        """Revolves prof [(r, h)] round ax from o. Going up the axis (h rising) the surface faces outwards; going inwards (r
        falling) it faces along the axis. So bottom centre, rim, top centre makes a closed solid. mat may be one per span."""
        o, ax = Vector(o), Vector(ax).normalized()
        u = Vector(ref) if ref is not None else (Z if abs(ax.z) < 0.9 else X)
        u = (u - ax * u.dot(ax)).normalized()
        w = ax.cross(u)
        full = abs(d1 - d0) > 359.9
        seg = len(angs) if angs else seg                      # angs: the columns' own angles in degrees, all the way round
        cols = seg if full else seg + 1
        vs, idx = [], []
        for r, h in prof:
            if r < 1e-6:
                idx.append([len(vs)] * cols)
                vs.append(o + ax * h)
                continue
            row = []
            for i in range(cols):
                t = math.radians(angs[i] if angs else d0 + (d1 - d0) * i / seg)
                rr = r if mod is None else r + mod(i, r, h)
                row.append(len(vs))
                vs.append(o + ax * h + (u * math.cos(t) + w * math.sin(t)) * rr)
            idx.append(row)
        fs, ms = [], []
        for j in range(len(prof) - 1):
            m = mat if isinstance(mat, str) else mat[j]
            for i in range(seg):
                k = (i + 1) % cols if full else i + 1
                f = [idx[j][i], idx[j][k], idx[j + 1][k], idx[j + 1][i]]
                g = [f[q] for q in range(4) if f[q] != f[q - 1]]
                if len(g) > 2:
                    fs.append(g[::-1] if flip else g)
                    ms.append(m)
        self.add(vs, fs, ms)

    def cyl(self, mat, a, b, r, seg=12, ch=0.0, r2=None, caps=(1, 1)):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        r2 = r if r2 is None else r2
        p = [(0, 0)] if caps[0] else []
        p += ([(r - ch, 0), (r, ch)] if ch > 0 else [(r, 0)]) + ([(r2, L - ch), (r2 - ch, L)] if ch > 0 else [(r2, L)])
        p += [(0, L)] if caps[1] else []
        self.lathe(mat, a, b - a, p, seg)

    def tube(self, mat, pts, r, seg=8, closed=False, bend=0.0, n=4, caps=True, sy=1.0, up=None):
        """A round (or flattened: sy) section swept along a polyline whose corners are first rounded to bend."""
        prof = [(r * math.cos(TAU * i / seg), r * sy * math.sin(TAU * i / seg)) for i in range(seg)]
        self.sweep(mat, fillet(pts, bend, n, closed) if bend > 0 else [Vector(p) for p in pts], prof, closed, caps, up)

    def sweep(self, mat, pts, prof, closed=False, caps=True, up=None, rad=None):
        """prof is counter-clockwise seen with the path coming at you. up: keep the section's x axis square to this vector
        (hose, tape); without it the section is carried along without twist. rad: a scale per point."""
        P = [Vector(p) for p in pts]
        n = len(P)
        T = []
        for i in range(n):
            a = P[i - 1] if (i > 0 or closed) else P[i]
            b = P[(i + 1) % n] if (i < n - 1 or closed) else P[i]
            T.append((b - a).normalized())
        vs, k = [], len(prof)
        N = None
        for i in range(n):
            t = T[i]
            if up is not None:
                S = Vector(up)
                S = (S - t * S.dot(t)).normalized()
            else:
                if N is None:
                    S = (Z if abs(t.z) < 0.9 else X)
                    S = (S - t * S.dot(t)).normalized()
                else:
                    S = (N - t * N.dot(t)).normalized()
            N = S
            B = t.cross(S)
            q = rad[i] if rad else 1.0
            vs += [P[i] + S * (p[0] * q) + B * (p[1] * q) for p in prof]
        fs = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for c in range(k):
                d = (c + 1) % k
                fs.append((i * k + c, i * k + d, j * k + d, j * k + c))
        if caps and not closed:
            fs.append(tuple(range(k))[::-1])
            fs.append(tuple((n - 1) * k + c for c in range(k)))
        self.add(vs, fs, mat)

    def plate(self, mat, outer, holes=(), t=0.01, b=0.002, back=False, wall=None, lift=0.0):
        """A flat plate in the current frame: outline and holes in (x, y), face at z = lift, t thick behind it, its face
        edges chamfered by b. wall: another surface for the edges."""
        loops = [outer if area2(outer) > 0 else outer[::-1]] + [h if area2(h) < 0 else h[::-1] for h in holes]
        fl = [inset(l, b) for l in loops] if b > 0 else loops
        tri = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in l] for l in fl])
        flat = [p for l in fl for p in l]
        vs = [(p[0], p[1], lift) for p in flat]
        fs, ms = [], []
        for q in tri:
            a, c, d = (flat[i] for i in q)
            ar = (c[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (c[1] - a[1])
            if abs(ar) < 1e-12:
                continue
            fs.append(tuple(q) if ar > 0 else tuple(q)[::-1])
            ms.append(mat)
        wm = wall or mat
        base = 0
        for l, g in zip(loops, fl):
            n = len(l)
            r1 = len(vs)
            vs += [(p[0], p[1], lift - b) for p in l]
            r2 = len(vs)
            vs += [(p[0], p[1], lift - t) for p in l]
            for i in range(n):
                j = (i + 1) % n
                if b > 0:
                    fs.append((r1 + i, r1 + j, base + j, base + i))
                    ms.append(mat)
                if t > b:
                    fs.append((r2 + i, r2 + j, r1 + j, r1 + i))
                    ms.append(wm)
            base += n
        if back:
            off = len(vs)
            vs += [(p[0], p[1], lift - t) for l in loops for p in l]
            fs += [f[::-1] for f, m in zip(list(fs), ms) if max(f) < len(flat)]
            k = len(ms)
            fs[k:] = [tuple(i + off for i in f) for f in fs[k:]]
            ms += [mat] * (len(fs) - k)
        self.add(vs, fs, ms)

    def sheet(self, mat, poly, z=0.0):
        """One flat convex face in the current frame, facing +z (reflective film, decals)."""
        p = poly if area2(poly) > 0 else poly[::-1]
        self.add([(q[0], q[1], z) for q in p], [tuple(range(len(p)))], mat)

    def bolt(self, mat, p, n=(0, 0, 1), r=0.008, h=0.005, turn=0.0):
        n = Vector(n).normalized()
        self.lathe(mat, p, n, [(r, 0.0), (r, h * 0.75), (r * 0.8, h), (0, h)], 6, turn, 360.0 + turn)

    def rivet(self, mat, p, n=(0, 0, 1), r=0.006, h=0.003):
        self.lathe(mat, p, n, [(r, 0.0), (r * 0.75, h * 0.7), (0, h)], 7)

    def text(self, mat, s, height, z=0.0008, font="Anton-Regular.ttf", align='CENTER', space=1.0, res=3, arc_r=0.0, squeeze=1.0, edge=True, fit=0.0):
        """Lettering standing z proud of the current frame's xy plane, its capitals height tall, centred on the origin."""
        if font not in _fonts:
            _fonts[font] = bpy.data.fonts.load(os.path.join(FONTS, font))
            _capH[font] = None
        def mesh(body, size, extr):
            cu = bpy.data.curves.new("t", 'FONT')
            cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u = body, _fonts[font], size, extr, res
            cu.align_x, cu.space_character = align, space
            ob = bpy.data.objects.new("t", cu)
            bpy.context.scene.collection.objects.link(ob)
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            bpy.data.objects.remove(ob)
            bpy.data.curves.remove(cu)
            return me
        if _capH[font] is None:
            me = mesh("H", 1.0, 0.0)
            _capH[font] = max(v.co.y for v in me.vertices)
            bpy.data.meshes.remove(me)
        me = mesh(s, height / _capH[font], z / 2 if edge else 0.0)
        if fit:                                               # no wider than fit
            wide = max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)
            squeeze = min(squeeze, fit / max(wide, 1e-6))
        vs = []
        for v in me.vertices:
            x, y, w = v.co.x * squeeze, v.co.y - height / 2, v.co.z + z / 2 if edge else z
            if arc_r:
                a = x / arc_r
                x, y = (arc_r + y) * math.sin(a), (arc_r + y) * math.cos(a) - arc_r
            vs.append((x, y, w))
        fs = [tuple(p.vertices) for p in me.polygons if (p.normal.z > -0.5 if edge else True)]
        if not edge:
            fs = [f if me.polygons[i].normal.z > 0 else f[::-1] for i, f in enumerate(fs)]
        self.add(vs, fs, mat)
        bpy.data.meshes.remove(me)

    def loft(self, mat, rings, closed=True, caps=(True, True), flip=False):
        """Joins rings of equal length. Counter-clockwise rings seen from the end the loft runs to face outwards."""
        n = len(rings[0])
        vs = [p for r in rings for p in r]
        fs = []
        for i in range(len(rings) - 1):
            for c in range(n if closed else n - 1):
                d = (c + 1) % n
                fs.append((i * n + c, i * n + d, (i + 1) * n + d, (i + 1) * n + c))
        if caps[0]:
            fs.append(tuple(range(n))[::-1])
        if caps[1]:
            fs.append(tuple((len(rings) - 1) * n + c for c in range(n)))
        if flip:
            fs = [f[::-1] for f in fs]
        self.add(vs, fs, mat)

    def take(self, ob, mat_of):
        """Adds a Blender mesh (a boolean's result): mat_of(centre, normal) names each face's surface."""
        me = ob.data
        self.add([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], [mat_of(p.center, p.normal) for p in me.polygons])

    # ---- hose, folded the way a bed is loaded
    def hose(self, mat, L, w, layers, t=0.013, seed=0, slack=0.004, bend=6):
        """Flat hose folded back and forth along local x (0..L), w wide in y (centred), stacked up in z."""
        r = random.Random(seed)
        pts = []
        z = t / 2
        for i in range(layers):
            a, b = r.uniform(-slack, slack) * 3, L + r.uniform(-slack, slack) * 3
            run = [(a, z), (b, z)] if i % 2 == 0 else [(b, z), (a, z)]
            for k, (x, zz) in enumerate(run):
                pts.append((x, r.uniform(-slack, slack) * 0.4, zz))
            if i < layers - 1:
                dz = t * r.uniform(1.0, 1.12)
                s = 1 if i % 2 == 0 else -1
                x0 = run[1][0]
                for k in range(1, bend):
                    a2 = PI * k / bend
                    pts.append((x0 + s * math.sin(a2) * dz * 0.9, 0.0, z + dz / 2 - math.cos(a2) * dz / 2))
                z += dz
        h = w / 2
        e = t * 0.55
        prof = [(-h, 0), (-h + e, -t * 0.47), (h - e, -t * 0.47), (h, 0), (h - e, t * 0.47), (-h + e, t * 0.47)]
        self.sweep(mat, pts, prof, False, True, up=(0, 1, 0))
        return z + t / 2

    # ---- to Blender
    def objects(self, prefix, mats, split=None):
        """One mesh per texture set (or per split(set, surface)), with UV1 "Tile" in metres and the texel weights."""
        groups = {}
        for i, s in enumerate(self.fs):
            groups.setdefault(split(s, self.fm[i]) if split else s, []).append(i)
        out = {}
        V = np.array(self.v, dtype=np.float32)
        for key, ids in groups.items():
            used = {}
            faces, names = [], []
            for i in ids:
                faces.append([used.setdefault(k, len(used)) for k in self.f[i]])
                if self.fm[i] not in names:
                    names.append(self.fm[i])
            me = bpy.data.meshes.new("%s_%s" % (prefix, key))
            me.from_pydata(V[list(used)].tolist(), [], faces)
            for nm in names:
                me.materials.append(mats(nm))
            me.polygons.foreach_set("material_index", [names.index(self.fm[i]) for i in ids])
            if any(i in self.uv for i in ids):
                lay = me.uv_layers.new(name="UVMap")
                lay.data.foreach_set("uv", [c for i in ids for p in self.uv.get(i, [(0.0, 0.0)] * len(self.f[i])) for c in p])
            at = me.attributes.new("td", 'FLOAT', 'FACE')
            at.data.foreach_set("value", [self.fw[i] for i in ids])
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)
            out[key] = ob
        return out


# ------------------------------------------------------------------ Blender side
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def solid(K, name="solid"):
    """A temporary object of everything in a Kit (for booleans)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(K.v, [], K.f)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def carve(ob, cutters, solver='MANIFOLD', op='DIFFERENCE'):
    for c in cutters:
        md = ob.modifiers.new("b", 'BOOLEAN')
        md.operation, md.solver, md.object = op, solver, c
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        old = ob.data
        ob.data = me
        bpy.data.meshes.remove(old)
        bpy.data.objects.remove(c)
    return ob


def finish(ob, sharp=50.0):
    """Triangles, hard edges above the angle, area-weighted normals, box-projected UVs in metres as the second channel."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(sharp))
    for n in ("UVMap", "Tile"):
        if n not in me.uv_layers:
            me.uv_layers.new(name=n)
    n = len(me.loops)
    vi = np.empty(n, dtype=np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)[vi]
    nr = np.empty(len(me.polygons) * 3, dtype=np.float32)
    me.polygons.foreach_get("normal", nr)
    ax = np.abs(nr.reshape(-1, 3)).argmax(1).repeat(3)
    uv = np.where((ax == 0)[:, None], co[:, [1, 2]], np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]]))
    me.uv_layers["Tile"].data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.uv_layers.active = me.uv_layers["UVMap"]
    return ob


def select(obs):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def weighted(ob):
    select([ob])
    md = ob.modifiers.new("wn", 'WEIGHTED_NORMAL')
    md.mode, md.weight, md.keep_sharp = 'FACE_AREA', 50, True
    bpy.ops.object.modifier_apply(modifier="wn")


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(obs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    select(obs)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP')


def ucx(name, boxes):
    """UCX_ hulls for the FBX: each box is (lo, hi) or eight corners."""
    out = []
    for i, b in enumerate(boxes):
        me = bpy.data.meshes.new("UCX_%s_%02d" % (name, i))
        if len(b) == 2:
            K = Kit()
            K.box("x", b[0], b[1], 0.0)
            vs, fs = K.v, K.f
        else:
            vs = [Vector(p) for p in b]
            bm = bmesh.new()
            for p in vs:
                bm.verts.new(p)
            bmesh.ops.convex_hull(bm, input=bm.verts)
            bm.to_mesh(me)
            bm.free()
            vs = None
        if vs is not None:
            me.from_pydata(vs, [], fs)
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out
