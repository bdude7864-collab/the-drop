# THE DROP - the hanging block's flats: eighteen homes cut open at ten past two in the morning.
#   blender -b --factory-startup -P blender/td_home_rooms.py -- build [floors, e.g. 01 or 012345]
#       -> export/home/SM_Home_Flat_<floor><bay>.fbx     the shell of one flat: wallpaper, tiles, carpets, ceilings, joinery
#          export/home/SM_Home_Wall_*.fbx, SM_Home_SlabEdge_*.fbx   the block walls between rooms and the torn slab edges
#          export/home/TD_Home_Layout.json               where everything stands (tweak it, or the FLATS below, and place again)
#   blender -b --factory-startup -P blender/td_home_rooms.py -- edges      -> only the three torn slab edges, nothing else is worked out again
#   blender -b --factory-startup -P blender/td_home_rooms.py -- look out_prefix view [view ...]    -> preview renders
#
# Everything is worked out in the block's own upright frame: metres, x along the street from the block's west corner,
# y north from the street into the hole, z up from the ground floor slab's underside; floor k's boards are at
# 3 k + 0.25. The block leans 10 degrees north about its street edge, so in this frame the world's down is
# (0, sin 10, -cos 10): loose things slide north, and what hangs free leans north by 10 degrees. The engine puts the
# whole set at PIV_HC_Hinge.
#
# How a room is made: the building kit's bare walls get linings 1 cm in front of them (wallpaper, paint, tiles) whose
# vertex colours carry the wear: R 1 where a picture or a cupboard kept the paper fresh, G soot over the radiators and grime,
# B damp; UV1 carries (how torn it is, how thick the plaster dust lies). Then the furniture goes where the people had put
# it, and a rigid-body run gives it the drop's jolt and the lean, so it ends up where it would.
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Quaternion, Vector, noise  # noqa: E402

import td_home_data as D  # noqa: E402
import td_home_kit as K  # noqa: E402
import td_home_lib as L  # noqa: E402
from td_home_lib import P, T, TAU, rotx, roty, rotz  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "export", "home")
TILT = 10.0
DOWN = Vector((0.0, math.sin(math.radians(TILT)), -math.cos(math.radians(TILT))))
PLUMB = rotx(TILT)
STORY, SLAB, H = 3.0, 0.25, 2.75
SW = 0.05                                     # half the thickness of the walls between rooms


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smooth(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)


def interp(line, x):
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        if x <= xb:
            return lerp(ya, yb, clamp((x - xa) / max(xb - xa, 1e-6)))
    return line[-1][1]


# ------------------------------------------------------------------ the break
def slab_edge(k, x):
    """How far north floor k's slab still runs at x (its top edge)."""
    i = int(clamp((x - 0.3) / 3.0, 0, 5.999))
    return 6.3 + interp(D.FLOOR_BREAK["ABC"[(i * 7 + k * 5) % 3]], x - 0.3 - 3.0 * i)


def gable_end(side, z):
    zz = z + SLAB
    return 9.3 - interp(D.BRICK_LO, zz) if side == "W" else 6.3 + interp(D.BRICK_HI, zz)


COURSE = H / 12.0


def torn(seed, base, spread=0.55, slope=0.0):
    """Where each of the 12 block courses of a torn wall ends: steps of half a block, wandering."""
    r = random.Random(seed)
    out, y = [], base + r.uniform(-0.1, 0.1)
    for c in range(12):
        y += r.choice((-0.225, 0.0, 0.0, 0.225)) + slope * COURSE
        y = clamp(y, base - spread, base + spread)
        out.append(round(y / 0.05) * 0.05)
    return out


def plaster_edge(wall, z0, z1, seed):
    """Where the plaster on a torn wall stops. It does not follow the blocks: it breaks away in scallops of a hand's to a head's size, behind the end of
    whatever block carries it, further back where the wall wandered, and never bridges a missing block."""
    r = random.Random(int(seed * 1000))
    n = 96
    dz = (z1 - z0) / n
    raw = [min(wall(clamp(z0 + dz * i + o, z0, z1 - 0.005)) for o in (-0.05, 0.0, 0.05)) for i in range(n + 1)]
    line = []
    for i in range(n + 1):
        near = [raw[j] for j in range(max(0, i - 9), min(n, i + 9) + 1)]
        z = z0 + dz * i
        back = 0.055 + 0.075 * (1 + noise.noise(Vector((z * 2.3, seed, 1.0)))) * 0.8 + 0.034 * noise.noise(Vector((z * 11.0, seed, 5.0))) + 0.016 * noise.noise(Vector((z * 27.0, seed, 8.0)))
        line.append(min(raw[i] - 0.018, 0.55 * sum(near) / len(near) + 0.45 * min(near) - back))
    for _ in range(int(3.2 * (z1 - z0))):                                  # the scallops
        zc, big = r.uniform(z0, z1), r.uniform(0.07, 0.22)
        deep = big * r.uniform(0.35, 0.75)
        for i in range(n + 1):
            q = (z0 + dz * i - zc) / big
            if abs(q) < 1:
                line[i] -= deep * math.sqrt(1 - q * q) * 0.8
    line = [min(raw[i] - 0.018, (line[max(0, i - 1)] + 4 * line[i] + line[min(n, i + 1)]) / 6) for i in range(n + 1)]

    def at(z):
        t = clamp((z - z0) / dz, 0, n - 1e-6)
        i = int(t)
        return lerp(line[i], line[i + 1], t - i)
    return at


WALLS = {}                                    # name -> (variant ends)
for _n, _b, _sl in (("nsA", 7.25, 0.05), ("nsB", 7.3, -0.12), ("nsC", 7.2, 0.1), ("part", 7.05, 0.0), ("nsL", 7.3, 0.0), ("nsD", 7.0, 0.0)):
    WALLS[_n] = [torn(100 * v + sum(map(ord, _n)), _b, slope=_sl) for v in range(3)]


WALLS["part"] = [[min(e, 7.24) for e in v] for v in WALLS["part"]]     # they stop at the frame's columns
WALLS["nsD"] = [[min(e, 7.12) for e in v] for v in WALLS["nsD"]]
COLUMN_X, COLUMN_Y = (6.30, 12.30), 7.40


def variant(k, name):
    return (k * 2 + len(name) + (1 if name.endswith("2") else 0)) % 3


def wall_end(k, name, z):
    if name in ("gW", "gE"):
        return gable_end(name[1], z)
    base = "part" if name.startswith("part") else name
    return WALLS[base][variant(k, name)][int(clamp(z / COURSE, 0, 11.99))]


# ------------------------------------------------------------------ the plan: what each side of a room is
# door openings: along the wall from, to; every one 2.0 m high
CROSS = {"A": (0.30, 6.24, ((1.70, 2.45), (2.95, 3.70))), "B": (6.36, 12.24, ((8.60, 9.35),)), "C": (15.80, 18.30, ())}
NS = {"nsA": (2.75, 4.25, ()), "nsB": (8.31, 4.25, ((5.05, 5.80),)), "nsC": (15.75, 0.30, ((2.85, 3.60), (4.75, 5.50))), "nsL": (9.25, 0.30, ((1.60, 2.40),)), "nsD": (2.75, 4.25, ((4.92, 5.74),))}
DOOR_H = 2.0
WIN = (0.9, 2.4)
ROOMS = {
    "A0": dict(x=(0.30, 6.24), y=(0.30, 4.15), S="front", N="crossA", W="gW", E="part1"),
    "A1": dict(x=(0.30, 2.70), y=(4.25, None), S="crossA", W="gW", E="nsA"),
    "A2": dict(x=(2.80, 6.24), y=(4.25, None), S="crossA", W="nsA", E="part1"),
    "A9": dict(x=(0.30, 6.24), y=(4.25, None), S="crossA", W="gW", E="part1"),
    "B0": dict(x=(6.36, 12.24), y=(0.30, 4.15), S="front", N="crossB", W="part1", E="part2"),
    "B2": dict(x=(6.36, 8.26), y=(4.25, None), S="crossB", W="part1", E="nsB"),
    "B1": dict(x=(8.36, 12.24), y=(4.25, None), S="crossB", W="nsB", E="part2"),
    "C0": dict(x=(12.36, 15.70), y=(0.30, None), S="front", W="part2", E="nsC"),
    "C2": dict(x=(15.80, 18.30), y=(0.30, 4.15), S="front", N="crossC", W="nsC", E="gE"),
    "C1": dict(x=(15.80, 18.30), y=(4.25, None), S="crossC", W="nsC", E="gE"),
    "L0": dict(x=(6.36, 9.20), y=(0.30, None), S="front", W="part1", E="nsL"),
    "L1": dict(x=(9.30, 12.24), y=(0.30, None), S="front", W="nsL", E="part2"),
}


def openings(k, side):
    """Holes in a wall as (from, to, z0, z1), along x for east-west walls and along y for the others."""
    if side == "front":
        out = []
        for i in range(6):
            x = 0.3 + 3.0 * i
            if k == 0 and i == 2:
                out.append((x + 0.70, x + 2.30, 0.0, 2.40, "entrance"))
            elif k > 0 and i in (1, 4):
                out.append((x + 0.60, x + 2.40, 0.0, 2.20, "balcony"))
            else:
                out.append((x + 0.90, x + 2.10, WIN[0], WIN[1], "window"))
        return out
    if side in ("gW", "gE"):
        return [(1.20, 2.40, WIN[0], WIN[1], "window")]
    if side.startswith("cross"):
        return [(a, b, 0.0, DOOR_H, "door") for a, b in CROSS[side[-1]][2]]
    if side in NS:
        return [(a, b, 0.0, DOOR_H, "door") for a, b in NS[side][2]]
    return []


# ------------------------------------------------------------------ the shell of a flat
class Shell:
    def __init__(self, name, seed):
        self.name, self.bm, self.slots = name, bmesh.new(), []
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.uw = self.bm.loops.layers.uv.new("Wear")
        self.col = self.bm.loops.layers.float_color.new("Col")
        self.rng = random.Random(seed)
        self.seed = seed

    def slot(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def quad(self, vs, uvs, wears, m, smooth_=True):
        f = self.bm.faces.new(vs)
        f.material_index, f.smooth = self.slot(m), smooth_
        for l, t, w in zip(f.loops, uvs, wears):
            l[self.uv].uv = t
            l[self.col] = (w[0], w[1], w[2], 1.0)
            l[self.uw].uv = (w[3], w[4])
        return f

    def skin(self, pts, uvs, wears, keep, m, lift_dir=None, lift=0.0):
        """A grid of points as one sheet; keep(i, j) says which cells exist; its free edges are turned back by lift."""
        n, q = len(pts), len(pts[0])
        vs = [[None] * q for _ in range(n)]
        cells = dict.fromkeys((i, j) for i in range(n - 1) for j in range(q - 1) if keep(i, j))
        made = []
        for i, j in cells:
            for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                if vs[a][b] is None:
                    vs[a][b] = self.bm.verts.new(pts[a][b])
        for i, j in cells:
            c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            made.append(self.quad([vs[a][b] for a, b in c], [uvs[a][b] for a, b in c], [wears[a][b] for a, b in c], m))
        if lift:
            back = {}
            def bk(a, b):
                if (a, b) not in back:
                    d = lift_dir[a][b] if isinstance(lift_dir, list) else lift_dir
                    back[(a, b)] = self.bm.verts.new(Vector(pts[a][b]) - d * lift)
                return back[(a, b)]
            for i, j in cells:
                for (ni, nj), (a, b) in (((i, j - 1), ((i, j), (i + 1, j))), ((i + 1, j), ((i + 1, j), (i + 1, j + 1))),
                                         ((i, j + 1), ((i + 1, j + 1), (i, j + 1))), ((i - 1, j), ((i, j + 1), (i, j)))):
                    if (ni, nj) not in cells:
                        w = [(0, 0.1, 0, 1.0, 0.4)] * 4
                        self.quad([vs[b[0]][b[1]], vs[a[0]][a[1]], bk(*a), bk(*b)], [uvs[b[0]][b[1]], uvs[a[0]][a[1]], uvs[a[0]][a[1]], uvs[b[0]][b[1]]], w, m)
        return made

    def box(self, c, s, m, mat=None, bev=0.004, wear=(0, 0.1, 0, 0, 0.12), grain=None):
        """Joinery: a box with softened edges, in the block's frame."""
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        faces = L.faces_of(r["verts"])
        if bev and min(s) > 2.2 * bev:
            b = bmesh.ops.bevel(self.bm, geom=L.uniq(e for v in r["verts"] for e in v.link_edges), offset=bev, segments=1, affect='EDGES', clamp_overlap=True)
            faces = L.uniq([f for f in faces if f.is_valid] + list(b["faces"]))
        g = max(range(3), key=lambda a: s[a]) if grain is None else grain
        si = self.slot(m)
        off = self.rng.random() * 4
        for f in faces:
            f.normal_update()
            f.material_index, f.smooth = si, True
            ax = max(range(3), key=lambda a: abs(f.normal[a]))
            rest = [a for a in range(3) if a != ax]
            v = g if g in rest else rest[1]
            u = rest[0] if rest[1] == v else rest[1]
            for l in f.loops:
                l[self.uv].uv = (l.vert.co[u] + off, l.vert.co[v] + off)
                l[self.col] = (wear[0], wear[1], wear[2], 1.0)
                l[self.uw].uv = (wear[3], wear[4])
        X = T(*c) if mat is None else T(*c) @ mat
        bmesh.ops.transform(self.bm, matrix=X, verts=L.uniq(v for f in faces for v in f.verts))

    # -------------------------------------------------------------- a wall's lining
    def lining(self, O, U, N, m, u0, u1, z0, z1, holes=(), end=None, pics=(), soot=(), damp=(), peel=(), step=0.11, lift=0.011, grime=0.12, dust0=0.0):
        """Wallpaper on the plane through O, along U, facing N. end(z): where a torn wall stops."""
        O, U, N = Vector(O), Vector(U), Vector(N)
        sd = self.rng.random() * 60
        if end is not None:
            end = plaster_edge(end, z0, z1, sd)
        cap = u1 if end is None else min(u1, min(end(z0 + (z1 - z0) * i / 90) for i in range(91)) - 0.04)
        ul, zl = {u0, cap}, {z0, z1}
        n = max(1, int((cap - u0) / step))
        ul |= {u0 + (cap - u0) * i / n for i in range(n + 1)}
        n = max(1, int((z1 - z0) / (step if end is None else 0.034)))
        zl |= {z0 + (z1 - z0) * i / n for i in range(n + 1)}
        for a, b, c, d in [q[:4] for q in holes] + [(p[0] - p[2] / 2 + s, p[0] + p[2] / 2 - s, p[1] - p[3] / 2 + s, p[1] + p[3] / 2 - s) for p in pics for s in (-0.002, 0.002)]:
            ul |= {v for v in (a, b) if u0 < v < cap}
            zl |= {v for v in (c, d) if z0 < v < z1}
        for a, b, c in peel:
            ul |= {v + s for v in (a, b) for s in (-0.003, 0.003) if u0 < v < cap}
            zl |= {v for v in (c - 0.003, c + 0.003) if z0 < v < z1}
        def thin(s):                                          # drop grid lines that nearly coincide
            out = []
            for v in sorted(s):
                if not out or v - out[-1] > 0.0015:
                    out.append(v)
            return out
        ul, zl = thin(ul), thin(zl)
        extra = 0 if end is None else 7
        def pt(i, z):
            if i < len(ul):
                return ul[i]
            return lerp(cap, max(cap + 0.01, end(z)), (i - len(ul) + 1) / extra)
        nu = len(ul) + extra
        pts, uvs, ws = [], [], []
        u_off = self.rng.randrange(8) * 0.53 + self.rng.uniform(0, 0.5)
        for i in range(nu):
            pa, ua, wa = [], [], []
            for z in zl:
                u = pt(i, z)
                e = end(z) if end else 1e9
                es = (end(max(z0, z - 0.12)) + e + end(min(z1 - 0.02, z + 0.12))) / 3 if end else 1e9
                p = O + U * u + Vector((0, 0, z)) + N * lift
                n1 = noise.noise(Vector((u * 1.7 + sd, z * 1.7, 0.0)))
                n2 = noise.noise(Vector((u * 5.0 + sd, z * 5.0, 7.0)))
                fresh = 1.0 if any(abs(u - q[0]) < q[2] / 2 and abs(z - q[1]) < q[3] / 2 for q in pics) else 0.0
                s = grime * (0.55 + 0.7 * n1) + 0.35 * smooth(1 - (z - z0) / 0.35) * 0.5 + 0.25 * smooth(1 - (z1 - z) / 0.3)
                for su, sz, sw in soot:                       # the plume a radiator or a cooker leaves
                    if z > sz - 0.05:
                        s += 0.95 * math.exp(-((u - su) / (sw * (0.55 + 0.12 * (z - sz)))) ** 4) * smooth(1 - (z - sz) / 1.5) * (0.75 + 0.5 * n2)
                d = 0.0
                for du, dz, dr in damp:
                    d = max(d, 1.15 * smooth(1.25 - math.hypot(u - du, (z - dz) * 0.8) / dr) + 0.16 * n2)
                t = 0.0
                if end:
                    r = 0.28 + 0.24 * n1
                    t = 1.0 - clamp((0.5 * (e + es) - u) / max(0.07, r)) * 0.98
                    t = max(t, smooth((0.62 + 0.5 * n2) * (1 - (es - u) / 1.3)) * (0.75 if n1 > 0.12 else 0.25))
                for a, b, c in peel:
                    if a < u < b and z > c:
                        t = 1.0
                dust = dust0 + 0.10 + 0.45 * (smooth(1 - (e - u) / 1.5) if end else 0.0)
                pa.append(p)
                ua.append((u + u_off, z))
                wa.append((fresh, clamp(s), clamp(d), clamp(t), clamp(dust)))
            pts.append(pa)
            uvs.append(ua)
            ws.append(wa)
        def keep(i, j):
            z = (zl[j] + zl[j + 1]) / 2
            u = (pt(i, z) + pt(i + 1, z)) / 2
            return not any(a < u < b and c < z < d for a, b, c, d in [q[:4] for q in holes])
        made = self.skin(pts, uvs, ws, keep, m, N, lift + 0.004)
        if U.cross(Vector((0, 0, 1))).dot(N) < 0:             # the grid runs the other way round on this side
            for f in made:
                f.normal_flip()
        for a, b, c in peel:
            self.peel(O, U, N, m, a, b, c, z1, lift)
        return u_off

    def peel(self, O, U, N, m, a, b, zf, z1, lift):
        """A drop of paper that let go at the top, folded over at zf and hangs, showing its pale back."""
        ln, r = (z1 - zf) * self.rng.uniform(0.8, 1.0), self.rng.uniform(0.035, 0.07)
        sd = self.rng.random() * 30
        nu, nv = 7, 22
        g = [[None] * (nv + 1) for _ in range(nu + 1)]
        side = DOWN - N * DOWN.dot(N)
        for i in range(nu + 1):
            u = lerp(a, b, i / nu)
            for j in range(nv + 1):
                s = ln * j / nv * (1 - 0.06 * abs(math.sin(i * 1.7 + sd)))
                arc = math.pi * r
                if s < arc:
                    t = s / r
                    out, dz = r * (1 - math.cos(t)), r * math.sin(t)
                else:
                    out, dz = 2 * r + 0.03 * math.sin((s - arc) * 5 + sd) + 0.05 * ((s - arc) / ln) ** 2, -(s - arc)
                p = O + U * u + Vector((0, 0, zf)) + N * (lift + 0.002 + out)
                p += Vector((0, 0, dz)) if s < arc else side * -dz
                p += U * (0.02 * math.sin(s * 4 + i * 0.5 + sd))
                g[i][j] = self.bm.verts.new(p)
        w, wb = (0, 0.05, 0, 0, 0.1), (0, 0.15, 0, 1.0, 0.1)
        for i in range(nu):
            for j in range(nv):
                q = [g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]
                uv = [(lerp(a, b, (i + x) / nu), zf + ln * (j + y) / nv) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
                self.quad(q, uv, [wb] * 4, m)
                c = [self.bm.verts.new(v.co - N * 0.0012) for v in q]
                self.quad(c[::-1], uv[::-1], [w] * 4, m)

    # -------------------------------------------------------------- floors and ceilings
    def floor(self, k, m, x0, x1, y0, y1=None, kind="soft", fresh=(), lift=0.014, seed=0):
        """A floor covering. kind: soft (carpet, vinyl: hangs over the broken edge), boards, tiles (break off short)."""
        r = random.Random(self.seed * 7 + seed)
        sd = r.random() * 70
        nx = max(2, int((x1 - x0) / 0.055))
        xs = [lerp(x0, x1, i / nx) for i in range(nx + 1)]
        ends, hang = [], []
        rag, u = [], x0 - r.uniform(0.0, 0.3)                    # torn pieces: (from, to, drop at each end)
        while u < x1:
            w = r.choice((r.uniform(0.12, 0.3), r.uniform(0.3, 0.75), r.uniform(0.6, 1.5)))
            d = r.choice((-0.16, -0.06, 0.0, 0.04, 0.12, 0.2, 0.3, r.uniform(0.4, 0.95)))
            rag.append((u, u + w, d, d + r.uniform(-0.45, 0.45) * min(w, 0.5)))
            u += w
        bw = 0.183 if kind == "boards" else 0.25
        be = {}
        for x in xs:
            if y1 is not None:
                ends.append(y1)
                hang.append(0.0)
                continue
            e = slab_edge(k, x)
            if kind == "soft":
                a, b, da, db = next((q for q in rag if q[0] <= x <= q[1]), rag[-1])
                h = clamp(lerp(da, db, (x - a) / (b - a)) + 0.03 * noise.noise(Vector((x * 9 + sd, 0, 0))) + 0.02 * noise.noise(Vector((x * 31 + sd, 3, 0))), -0.4, 1.1)
                ends.append(e + min(0.0, h) - (0.02 if h < 0 else 0))
                hang.append(max(0.0, h))
            else:
                b = int((x - x0) / bw)
                if b not in be:
                    be[b] = r.uniform(0.03, 0.42) if kind == "tiles" else r.choice((r.uniform(-0.26, 0.0), r.uniform(0.02, 0.3), r.uniform(0.05, 0.5)))
                    if kind == "tiles":
                        be[b] = round(be[b] / 0.125) * 0.125 + 0.03
                ends.append(e - be[b])
                hang.append(0.0)
        cols = []
        for i, x in enumerate(xs):
            pa, ua, wa, dd = [], [], [], []
            path = []
            ny = max(3, int((min(ends) - 0.5 - y0) / 0.13)) if y1 is None else max(3, int((y1 - y0) / 0.13))
            ym = (min(ends) - 0.5) if y1 is None else y1
            path = [("f", lerp(y0, ym, j / ny)) for j in range(ny + 1)]
            if y1 is None:
                path += [("f", lerp(ym, ends[i], j / 6)) for j in range(1, 7)]
                if kind == "soft":
                    path += [("h", hang[i] * j / 13) for j in range(1, 14)]
            ripple = 0.0
            for tag, v in path:
                if tag == "f":
                    y, s = v, 0.0
                    rk = 0.0
                    if kind == "soft" and y1 is None:             # rucked up where the things that slid pushed it
                        rk = 0.012 * smooth(1 - abs(ends[i] - 0.9 - y) / 0.5) * (0.5 + 0.5 * math.sin(y * 19 + math.sin(x * 3 + sd) * 2))
                    p = Vector((x, y, lift + rk + 0.002 * noise.noise(Vector((x * 6, y * 6, sd)))))
                    dv = Vector((0, 0, 1))
                else:
                    s = v
                    br = 0.045
                    arc = br * math.radians(80)
                    e = ends[i]
                    wob = 0.035 * math.sin(x * 7.3 + 2.0 * math.sin(x * 1.9 + sd) + s * 3) * smooth(s / 0.25)
                    if s < arc:
                        t = s / br
                        p = Vector((x, e + br * math.sin(t), lift - br * (1 - math.cos(t))))
                        dv = Vector((0, math.sin(t), math.cos(t)))
                    else:
                        q = s - arc
                        p = Vector((x + 0.25 * wob, e + br * 0.985, lift - br * 0.826)) + DOWN * q + Vector((0, wob + 0.02, 0)) * smooth(q / 0.2)
                        dv = Vector((0, 1, 0.17))
                    y = e + s
                near = smooth(1 - (ends[i] - min(y, ends[i])) / 1.9) if y1 is None else 0.0
                n1 = noise.noise(Vector((x * 1.4 + sd, y * 1.4, 2.0)))
                fr = 1.0 if any(a < x < b and c < y < d for a, b, c, d in fresh) else 0.0
                t = 0.0
                if y1 is None:
                    if kind != "soft":
                        t = 1.0 - clamp((ends[i] - y) / 0.10)
                    else:
                        t = 0.8 * smooth(1 - (hang[i] - s) / 0.05) if tag == "h" else 0.0
                g = 0.16 + 0.22 * n1 + 0.22 * smooth(1 - min(x - x0, x1 - x) / 0.2)
                pa.append(p)
                ua.append((x, y))
                wa.append((fr, clamp(g), 0.0, clamp(t), clamp(0.21 + 0.52 * near + 0.2 * n1 + 0.1 * smooth(1 - min(x - x0, x1 - x, y - y0) / 0.25)) if tag == "f" else clamp(0.42 - s * 0.4)))
                dd.append(dv)
            cols.append((pa, ua, wa, dd))
        made = self.skin([c[0] for c in cols], [c[1] for c in cols], [c[2] for c in cols], lambda i, j: True, m, [c[3] for c in cols],
                         0.012 if kind == "soft" else 0.018)
        return made

    def ceiling(self, k, m, x0, x1, y0, y1=None, damp=(), seed=0, holes=()):
        """The skim or lining paper under the slab above, broken off short of the slab's edge, cracked and stained."""
        r = random.Random(self.seed * 11 + seed + 5)
        sd = r.random() * 80
        nx = max(2, int((x1 - x0) / 0.12))
        cols = []
        for i in range(nx + 1):
            x = lerp(x0, x1, i / nx)
            e = y1 if y1 is not None else slab_edge(k + 1, x) - clamp(0.34 + 0.75 * noise.noise(Vector((x * 1.1 + sd, 4, 0))) + 0.3 * noise.noise(Vector((x * 4 + sd, 9, 0))), 0.04, 1.4)
            pa, ua, wa = [], [], []
            n = max(3, int((7.4 - y0) / 0.14)) if y1 is None else max(3, int((y1 - y0) / 0.14))
            for j in range(n + 1):
                y = lerp(y0, e, j / n)
                n1 = noise.noise(Vector((x * 1.2 + sd, y * 1.2, 0)))
                n2 = noise.noise(Vector((x * 4 + sd, y * 4, 5)))
                d = 0.0
                for dx, dy, dr in damp:
                    d = max(d, 1.15 * smooth(1.25 - math.hypot(x - dx, y - dy) / dr) + 0.18 * n2)
                t = 0.0 if y1 is not None else max(1.0 - clamp((e - y) / (0.12 + 0.1 * n2)) * 0.95, smooth((0.6 + 0.55 * n1) * (1 - (e - y) / 1.8)) * 0.8)
                for hx, hy, hr in holes:
                    t = max(t, smooth(1.35 - math.hypot(x - hx, y - hy) / hr + 0.4 * n2))
                sag = 0.0 if y1 is not None else 0.03 * smooth(1 - (e - y) / 0.5) * max(0.0, n1 + 0.2)
                pa.append(Vector((x, y, H - 0.012 - sag)))
                ua.append((x, y))
                wa.append((0.0, clamp(0.14 + 0.2 * n1 + 0.25 * smooth(1 - min(x - x0, x1 - x, y - y0) / 0.25)), clamp(d), clamp(t), 0.05))
            cols.append((pa, ua, wa))
        made = self.skin([c[0] for c in cols], [c[1] for c in cols], [c[2] for c in cols], lambda i, j: True, m, Vector((0, 0, -1)), 0.014)
        for f in made:
            f.normal_flip()

    def done(self):
        for f in self.bm.faces:
            f.normal_update()
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.set_sharp_from_angle(angle=math.radians(42))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ walls between rooms, the slab's torn edge
def block_wall(name, axis, at, a0, ends, holes, seed):
    """A plastered block wall 10 cm thick. axis x: along x at y = at; axis y: along y at x = at, torn at its far end."""
    p = P(name, seed)
    r = random.Random(seed)
    M = "MH_Block"
    def put(a, b, z0, z1):
        if b - a < 0.03:
            return
        c, s = ((a + b) / 2, at, (z0 + z1) / 2), (b - a, 2 * SW, z1 - z0 - 0.006)
        if axis == "y":
            c, s = (at, (a + b) / 2, (z0 + z1) / 2), (2 * SW, b - a, z1 - z0 - 0.006)
        p.box(c, s, M, 0.007, 1, grain=0)
    solid = []
    for c in range(12):
        z0, z1 = c * COURSE, (c + 1) * COURSE
        e = ends[c]
        cuts = [(a, b) for a, b in holes if z0 < DOOR_H - 0.02]
        x = a0
        for a, b in sorted(cuts):
            put(x, a, z0, z1)
            x = b
        put(x, e, z0, z1)
        if axis == "y" and r.random() < 0.3 and c > 0:              # a loosened half block still sitting there
            q = r.uniform(0.1, 0.2)
            p.box((0, 0, 0), (2 * SW - 0.004, q, COURSE - 0.012), M, 0.008, 1, mat=T(at + r.uniform(-0.02, 0.02), e + q / 2 + 0.008, (z0 + z1) / 2) @ rotz(r.uniform(-7, 7)) @ rotx(r.uniform(-5, 0)))
    lo = min(ends)
    x = a0
    for a, b in sorted(holes) + [(lo, lo)]:
        if a - x > 0.05:
            c, s = ((x + a) / 2, at, H / 2), (a - x, 2 * SW, H)
            if axis == "y":
                c, s = (at, (x + a) / 2, H / 2), (2 * SW, a - x, H)
            p.cube_col(c, s)
        if b > a:
            c, s = ((a + b) / 2, at, (H + DOOR_H) / 2), (b - a, 2 * SW, H - DOOR_H)
            if axis == "y":
                c, s = (at, (a + b) / 2, (H + DOOR_H) / 2), (2 * SW, b - a, H - DOOR_H)
            p.cube_col(c, s)
        x = b
    return p


def slab_edge_piece(v):
    """Rough broken concrete over the slab's snapped edge (SM_HC_Floor_Broken_<v>): origin as the slab piece's."""
    line = D.FLOOR_BREAK[v]
    p = P("SM_Home_SlabEdge_" + v)
    sd = ord(v) * 3.7
    nx = 150
    prof = [(-0.13, 0.253), (-0.07, 0.2535), (-0.03, 0.251), (0.0, 0.243)] + [(0.0, 0.25 - 0.25 * j / 12) for j in range(1, 12)] + [(0.0, 0.004), (-0.03, -0.004), (-0.09, -0.004)]
    bm = p.bm
    g = []
    for i in range(nx + 1):
        x = 3.0 * i / nx
        y = interp(line, x)
        row = []
        for j, (o, z) in enumerate(prof):
            f = 1.0 if 2 < j < len(prof) - 2 else 0.0
            n = 0.030 * noise.noise(Vector((x * 5 + sd, z * 8, 0))) + 0.018 * noise.noise(Vector((x * 14 + sd, z * 20, 3))) + 0.009 * noise.noise(Vector((x * 37 + sd, z * 45, 9)))
            d = (0.018 + n) if f else 0.0
            lay = 0.03 * smooth((z - 0.17) / 0.05) * (0.5 + noise.noise(Vector((x * 3 + sd, 8, 1)))) if f else 0.0      # the screed broke back further than the slab
            rag = 0.05 * noise.noise(Vector((x * 9 + sd, 2, 2))) if j in (0, len(prof) - 1) else 0.0
            row.append(bm.verts.new((x, y + o + d - lay + rag, z + (0.006 * noise.noise(Vector((x * 11, j, 1))) if f else 0))))
        g.append(row)
    fs = []
    for i in range(nx):
        for j in range(len(prof) - 1):
            f = bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
            f.normal_update()
            fs.append(f)
    if sum(f.normal.y * f.calc_area() for f in fs) < 0:
        for f in fs:
            f.normal_flip()
            f.normal_update()
    p._finish(fs, "MH_Fracture", 0)
    r = p.rng
    for i in range(96):                                       # stones and crumbs still sitting on the lip, thickest right at the break
        x, s = r.uniform(0.04, 2.96), 0.010 + 0.045 * r.random() ** 2.4
        K._shard(p, "MH_Fracture", s, Vector((x, interp(line, x) - 0.015 - 0.21 * r.random() ** 1.6, 0.2525)), 14.0)
    for x in (0.1 + 0.2 * i for i in range(15)):               # the reinforcement: more of it, thicker, bent by the fall
        for z in (0.045, 0.2):
            if r.random() < 0.2:
                y = interp(line, x)
                a, ln = r.uniform(0.2, 1.35), r.uniform(0.25, 0.75)
                pts = [(x, y - 0.03, z)]
                for t in range(1, 7):
                    u = t / 6
                    an = a * u * u
                    q0 = pts[-1]
                    pts.append((q0[0] + r.uniform(-0.004, 0.004), q0[1] + ln / 6 * math.cos(an), q0[2] - ln / 6 * math.sin(an)))
                p.tube(pts, 0.0055, "MH_CastIron", 6)
    p.cols = [((1.5, 1.7, 0.125), (0.01, 0.01, 0.01))]
    return p


def structure():
    out = {}
    for b, (x0, x1, doors) in CROSS.items():
        out["Wall_Cross" + b] = lambda b=b, x0=x0, x1=x1, doors=doors: block_wall("SM_Home_Wall_Cross" + b, "x", 4.20, x0, [x1] * 12, doors, 5)
    for n, (x, y0, doors) in NS.items():
        for v in range(3):
            out["Wall_%s_%d" % (n, v)] = lambda n=n, x=x, y0=y0, doors=doors, v=v: block_wall("SM_Home_Wall_%s_%d" % (n, v), "y", x, y0, WALLS[n][v], doors, 30 + v)
    for v in range(3):
        def part(v=v):
            global SW
            keep, SW = SW, 0.06
            try:
                return block_wall("SM_Home_Wall_Part_%d" % v, "y", 0.0, 6.302, WALLS["part"][v], (), 60 + v)
            finally:
                SW = keep
        out["Wall_Part_%d" % v] = part
    for v in "ABC":
        out["SlabEdge_" + v] = lambda v=v: slab_edge_piece(v)
    return out


# ------------------------------------------------------------------ dressing a flat
class Flat:
    """One flat (or the entrance hall): its rooms' linings and everything in it, in the block's frame at its own floor."""

    def __init__(self, k, bay):
        self.k, self.bay = k, bay
        self.id = "%d%s" % (k, bay)
        self.seed = k * 17 + ord(bay)
        self.rng = random.Random(self.seed * 31)
        self.items = []                       # dicts: m, M (matrix), loose, col, child, static
        self.shell = Shell("SM_Home_Flat_" + self.id, self.seed)
        self.marks = {}
        self.rooms = {}
        self.sides = {}                       # (room, side) -> another wall than the plan's
        self.keep = []                        # (x0, x1, y0, y1): nothing loose may come to rest here
        self.actors = []                      # things that are actors of their own: dicts: label, tag, mesh, M, move
        self.holes = []                       # (x, y, r): the ceiling is down here
        self.mission = None

    def side(self, room, s):
        return self.sides.get((room, s), ROOMS[room].get(s))

    def slab_edge(self, x):
        return slab_edge(self.k, x)

    # ---------------------------------------------------------- adding things
    def put(self, m, x, y, z=0.0, yaw=0.0, loose=True, rot=None, col=None, plumb=False, snag=False, drop=0.0):
        M = T(x, y, z + 0.016 + drop) @ (PLUMB if plumb else Matrix.Identity(4)) @ (rotz(yaw) if rot is None else rot)
        it = dict(m=m, M=M, loose=loose and not plumb, col=col, child=None, snag=snag)
        self.items.append(it)
        return it

    def on(self, parent, m, x, y, z, yaw=0.0, rot=None):
        """Something that stays with another piece (a duvet on its mattress, a drawer in its chest)."""
        it = dict(m=m, M=T(x, y, z) @ (rotz(yaw) if rot is None else rot), loose=False, col=False, child=parent, snag=False)
        self.items.append(it)
        return it

    def wall(self, room, side, u, z=0.0, off=0.0, m=None, loose=False, **kw):
        """Against a wall of a room: u metres along it from its west or south end."""
        r = ROOMS[room]
        x0, x1 = r["x"]
        y0 = r["y"][0]
        g = 0.013 + off
        if side == "S":
            return self.put(m, x0 + u, y0 + g, z, 180.0, loose, **kw)
        if side == "N":
            return self.put(m, x0 + u, r["y"][1] - g, z, 0.0, loose, **kw)
        if side == "W":
            return self.put(m, x0 + g, y0 + u, z, 90.0, loose, **kw)
        return self.put(m, x1 - g, y0 + u, z, -90.0, loose, **kw)

    def mark(self, room, side, kind, *a):
        self.marks.setdefault((room, side), []).append((kind, a))

    PIC = {n: (w, h) for n, w, h, *_ in K.PICS + K.PICS2}
    PIC.update(Poster_Ferry=(0.6, 0.8), Poster_Tide=(0.6, 0.8), Drawing_House=(0.3, 0.24), Drawing_Family=(0.3, 0.24), Calendar_A=(0.3, 0.36), Mirror_A=(0.5, 0.7), Noticeboard_A=(0.9, 0.6), Clock_A=(0.3, 0.3))

    def picture(self, room, side, u, z, name, fell=False):
        """A picture on its nail: true to the world, so askew against a leaning wall, with its fresh patch behind it."""
        w, h = self.PIC[name]
        r = ROOMS[room]
        x0, x1 = r["x"]
        y0 = r["y"][0]
        if not name.startswith(("Poster", "Drawing")):
            self.mark(room, side, "pic", u, z, w, h)
        if fell:
            return
        yaw = {"S": 180.0, "N": 0.0, "W": 90.0, "E": -90.0}[side]
        x, y = {"S": (x0 + u, y0 + 0.014), "N": (x0 + u, (r["y"][1] or 0) - 0.014), "W": (x0 + 0.014, y0 + u), "E": (x1 - 0.014, y0 + u)}[side]
        stuck = name.startswith(("Poster", "Drawing", "Notice")) or side == "N"
        R = rotz(yaw) if stuck else PLUMB @ rotz(yaw)
        M = T(x, y, z + h / 2) @ R @ T(0, 0, -h / 2)
        self.items.append(dict(m=name, M=M, loose=False, col=False, child=None, snag=False))

    def radiator(self, room, side, u, w=1.0):
        self.wall(room, side, u, m="Radiator_A", col=True)
        self.mark(room, side, "soot", u, 0.74, w)

    def window(self, room, side, u, kind, cloth, net=False, blind=False, half=False):
        """Pole and curtains for an opening whose middle is u along the wall."""
        r = ROOMS[room]
        w = 2.1 if kind == "balcony" else 1.5
        z = 2.44 if kind == "balcony" else 2.56
        z = min(z, H - 0.12)
        self.wall(room, side, u, z=z, m="CurtainRail_A")
        ln = "Curtain_Long" if kind == "balcony" else "Curtain_Short"
        yaw = {"S": 180.0, "W": 90.0, "E": -90.0}[side]
        for s in ((-1, 1) if not half else (self.rng.choice((-1, 1)),)):
            d = s * (w / 2 - (0.12 if kind == "balcony" else 0.05) - self.rng.uniform(0, 0.18))
            if side == "S":
                M = T(r["x"][0] + u + d, r["y"][0] + 0.1, z) @ PLUMB @ rotz(yaw)
                m = ln
            else:
                x = r["x"][0] + 0.1 if side == "W" else r["x"][1] - 0.1
                M = T(x, r["y"][0] + u + d, z) @ rotz(yaw)
                m = "Curtain_GableL" if side == "W" else "Curtain_GableR"
            self.items.append(dict(m="%s:%s" % (m, cloth), M=M, loose=False, col=False, child=None, snag=False))
        if blind:
            self.wall(room, side, u, z=2.38, off=-0.05, m="Blind_A")

    def pendant(self, room, name, x=None, y=None):
        r = ROOMS[room]
        y1 = r["y"][1] or min(slab_edge(self.k + 1, sum(r["x"]) / 2), 7.6)
        x = sum(r["x"]) / 2 if x is None else x
        y = (r["y"][0] + y1) / 2 if y is None else y
        self.items.append(dict(m=name, M=T(x, y, H - 0.02) @ PLUMB @ rotz(self.rng.uniform(0, 360)), loose=False, col=False, child=None, snag=False))

    # ---------------------------------------------------------- the linings of a room
    def line(self, room, walls, floor, ceil, kind="soft", skirting="MW_Skirting", dado=None, peel=0.6, damp=(), cdamp=(), fresh=(), grime=0.12, feature=None, floors=True):
        """Papers, floors and ceils one room. walls: a material, or per side; dado: (material, height) of tiles below it."""
        k, r, S = self.k, ROOMS[room], self.shell
        x0, x1 = r["x"]
        y0, y1 = r["y"]
        rng = self.rng
        for side in "SNWE":
            if side == "N" and "N" not in r:
                continue
            nm = self.side(room, side)
            m = walls if isinstance(walls, str) else walls.get(side, walls["*"])
            if feature and side == feature[0]:
                m = feature[1]
            if side in "SN":
                O = Vector((0, y0 if side == "S" else y1, 0))
                U, N, a, b, end = Vector((1, 0, 0)), Vector((0, 1 if side == "S" else -1, 0)), x0, x1, None
                holes = [h for h in openings(k, nm) if a - 0.01 < h[0] and h[1] < b + 0.01]
                org = x0
            else:
                O = Vector((x0 if side == "W" else x1, 0, 0))
                U, N, a = Vector((0, 1, 0)), Vector((1 if side == "W" else -1, 0, 0)), y0
                holes = [h for h in openings(k, nm) if h[0] > y0 and (y1 is None or h[1] < y1)]
                org = y0
                if y1 is None:
                    sd = rng.random() * 50
                    b = 9.0
                    jag = [rng.uniform(0.0, 0.3) if rng.random() < 0.55 else rng.uniform(0.0, 0.07) for _ in range(40)]

                    def end(z, nm=nm, sd=sd, jag=jag):
                        q = clamp(z / H, 0, 0.9999) * 26                       # a piece came off every ten centimetres or so
                        i, t = int(q), q % 1.0
                        a = lerp(jag[i], jag[i + 1], smooth((t - 0.62) / 0.38))
                        return wall_end(k, nm, z) - 0.025 - a - 0.05 * abs(noise.noise(Vector((z * 17 + sd, 4, 0)))) - 0.02 * abs(noise.noise(Vector((z * 43 + sd, 9, 0))))
                else:
                    b, end = y1, None
            mk = self.marks.get((room, side), [])
            pics = [(org + q[0], q[1], q[2], q[3]) for t, q in mk if t == "pic"]
            soot = [(org + q[0], q[1], q[2]) for t, q in mk if t == "soot"]
            dp = [(org + q[0], q[1], q[2]) for t, q in mk if t == "damp"]
            pl = [(org + q[0], org + q[1], q[2]) for t, q in mk if t == "peel"]
            if end is not None and rng.random() < peel and m.startswith("MW_") and "Tile" not in m and "Paint" not in m:
                e = min(end(z / 10 * H) for z in range(5, 11))
                pw = 0.53
                a0 = e - pw - rng.uniform(0.05, 0.35)
                if a0 > a + 0.4 and not any(h[0] - 0.1 < a0 + pw and h[1] + 0.1 > a0 for h in holes):
                    pl.append((a0, a0 + pw, rng.uniform(0.9, 1.9)))
            z0 = 0.0
            if dado:
                dh = dado[1] if not isinstance(dado[1], dict) else dado[1].get(side, dado[1]["*"])
                if dh > 0:
                    S.lining(O, U, N, dado[0], a, b, 0.0, min(dh, H - 0.01), holes, end, [q for q in pics if q[1] < dh], soot, dp, (), lift=0.017, grime=grime + 0.06)
                    z0 = min(dh, H - 0.01) - 0.01
            if z0 < H - 0.1:
                S.lining(O, U, N, m, a, b, z0, H - 0.008, holes, end, pics, soot, dp, pl, grime=grime)
            # skirting boards, architraves, window boards
            stop = b if end is None else min(end(0.05), end(0.2)) - rng.uniform(0.02, 0.5)
            u = a
            if not (dado and z0 > 0.5):
                for h in sorted(h for h in holes if h[2] < 0.05) + [(stop, stop, 0, 0)]:
                    e = min(h[0] - (0.06 if h[1] > h[0] else 0), stop)
                    if e - u > 0.08:
                        c = O + U * ((u + e) / 2) + N * 0.019 + Vector((0, 0, 0.055))
                        S.box(c, (e - u, 0.016, 0.1) if side in "SN" else (0.016, e - u, 0.1), skirting, bev=0.005, wear=(0, 0.22, 0, 0, 0.25))
                    u = max(u, h[1] + 0.06)
            for h in holes:
                if h[4] == "door":
                    for q in (h[0] - 0.03, h[1] + 0.03):
                        c = O + U * q + N * 0.02 + Vector((0, 0, DOOR_H / 2 + 0.02))
                        S.box(c, (0.062, 0.02, DOOR_H + 0.05) if side in "SN" else (0.02, 0.062, DOOR_H + 0.05), skirting, bev=0.006, wear=(0, 0.2, 0, 0, 0.1))
                    c = O + U * ((h[0] + h[1]) / 2) + N * 0.02 + Vector((0, 0, DOOR_H + 0.03))
                    S.box(c, (h[1] - h[0] + 0.12, 0.02, 0.062) if side in "SN" else (0.02, h[1] - h[0] + 0.12, 0.062), skirting, bev=0.006, wear=(0, 0.2, 0, 0, 0.1))
                    if side in "SW":                           # the lining of the opening itself, once per wall
                        t = 2 * SW + 0.024
                        for q in (h[0] + 0.008, h[1] - 0.008):
                            c = O + U * q - N * SW + Vector((0, 0, DOOR_H / 2))
                            S.box(c, (0.018, t, DOOR_H) if side == "S" else (t, 0.018, DOOR_H), skirting, bev=0.003)
                        c = O + U * ((h[0] + h[1]) / 2) - N * SW + Vector((0, 0, DOOR_H - 0.008))
                        S.box(c, (h[1] - h[0], t, 0.018) if side == "S" else (t, h[1] - h[0], 0.018), skirting, bev=0.003)
                elif h[4] == "window":
                    c = O + U * ((h[0] + h[1]) / 2) + N * 0.035 + Vector((0, 0, h[2] - 0.012))
                    S.box(c, (h[1] - h[0] + 0.16, 0.16, 0.026) if side in "SN" else (0.16, h[1] - h[0] + 0.16, 0.026), skirting, bev=0.008, wear=(0, 0.15, 0.2, 0, 0.5))
        self.fittings(room)
        if floors:
            S.floor(k, floor, x0, x1, y0, y1, kind, fresh, seed=len(room) + ord(room[1]))
        S.ceiling(k, ceil, x0, x1, y0, y1, cdamp, seed=ord(room[1]), holes=self.holes)

    def fittings(self, room):
        """Double sockets low on the side walls and a light switch beside every door and way in, at 1.20 m."""
        r = ROOMS[room]
        rng = random.Random(self.seed * 13 + ord(room[1]))        # its own dice, so nothing else moves
        x0, x1 = r["x"]
        y0, y1 = r["y"]
        far = y1 or 6.6
        for side in "WE":
            busy = [(h[0] - y0 - 0.15, h[1] - y0 + 0.15) for h in openings(self.k, self.side(room, side))]
            for u in ((0.75, far - y0 - 0.7) if far - y0 > 2.2 else (0.9,)):
                u += rng.uniform(-0.2, 0.25)
                if not any(a < u < b for a, b in busy):
                    self.wall(room, side, u, z=0.42, m="Socket_Double", off=-0.001)
        for side in "SNWE":
            nm = self.side(room, side)
            if nm is None:
                continue
            org = x0 if side in "SN" else y0
            for a, b, z0, z1, kind in openings(self.k, nm):
                if kind != "door" or not (org < a and b < (x1 if side in "SN" else 9.0)):
                    continue
                u = b - org + 0.17 if b + 0.3 < (x1 if side in "SN" else far) else a - org - 0.17
                self.wall(room, side, u, z=1.2, m="Switch_Light", off=-0.001)

    # ---------------------------------------------------------- whole rooms by kind
    def kitchen(self, style, hob=True, wall_open=(1,), low=("Sink", "Base"), fridge=(1.55, True), table=None, pend="Pendant_Shade", splash="MW_TileWhite", washer=False, bare=False, kids=False):
        """Room A2: the run stands along the cross wall under its wall units, the riser in the corner."""
        r = "A2"
        self.wall(r, "S", 3.44 - 0.62, m="Kitchen_Sink:" + style, col=True)
        self.wall(r, "S", 3.44 - 1.22 - 0.3, m="Kitchen_%s:%s" % (low[1], style), col=True)
        if hob:
            c = self.wall(r, "S", 3.44 - 1.82 - 0.29, m="Cooker_A", loose=True, off=0.01)
            c["heavy"] = True
        for i, u in enumerate((3.44 - 0.32, 3.44 - 0.92, 3.44 - 1.52)):
            self.wall(r, "S", u, z=1.42, m="Kitchen_%s:%s" % ("Wall_Open" if i in wall_open else "Wall", style), col=True)
        S = self.shell
        S.lining((0, 4.25, 0), (1, 0, 0), (0, 1, 0), splash, 4.10, 6.24, 0.86, 1.43, lift=0.019, grime=0.3, soot=[(4.41, 0.9, 0.3)])
        self.mark(r, "S", "soot", 1.33, 1.3, 0.5)
        self.wall(r, "E", 0.86, m="Pipes_Riser", off=0.0)
        self.wall(r, "E", 0.55, z=1.36, m="Boiler_A", col=True)
        for u in (1.92, 3.2):
            self.wall(r, "S", u, z=1.1, off=0.008, m="Socket_Double")
        if fridge:
            f = self.wall(r, "E", fridge[0], m="Fridge_Kids" if kids else "Fridge_A", loose=fridge[1], off=0.02, col=True)
            f["heavy"] = True
            self.mark(r, "E", "pic", fridge[0], 0.83, 0.6, 1.66)
        if washer:
            self.wall(r, "W", 1.75, m="Washer_A", loose=True, col=True)
        if table:
            t, ch, n, tx, ty = table
            self.put(t, tx, ty, yaw=90 + self.rng.uniform(-4, 4), col=True)
            for q in range(n):
                sx, sy, yw = ((0.62, 0.0, -90), (-0.62, 0.0, 90), (0.0, -0.78, 180), (0.0, 0.78, 0))[q]
                self.put(ch, tx + sx, ty + sy, yaw=yw + self.rng.uniform(-12, 12))
        if pend:
            self.pendant(r, pend, 4.45, 6.15)
        if not bare:
            for m, x, y in (("Kettle_A", 4.75, 4.55), ("Toaster_A", 5.98, 4.42), ("Mug_A", 4.95, 4.62), ("Mug_A", 5.05, 4.5), ("Plate_A", 5.9, 4.6), ("Cereal_A", 4.65, 4.45), ("Pan_A", 4.12, 4.62), ("Bottle_A", 6.05, 4.42)):
                self.put(m, x, y, 0.9, self.rng.uniform(0, 360))

    def bathroom(self, suite, tile, paint, floor="MF_LinoGreen", curtain="White", ceil="MC_White", towel="Towel_GableL", dado=1.3, cabinet=True, peel=0.0, kind="soft"):
        """Room B2: the bath along the cross wall, the closet and basin on the party wall beside the riser."""
        r, S = "B2", self.shell
        self.wall(r, "S", 1.03, m="Bath_A:" + suite, col=True)
        self.wall(r, "W", 0.86, m="Pipes_Riser", rot=rotz(90) @ Matrix.Diagonal((1, 1, 1, 1)))
        self.wall(r, "W", 1.52, m="Toilet_A:" + suite, col=True)
        self.wall(r, "W", 2.35, m="Basin_A:" + suite, col=True)
        if cabinet:
            self.wall(r, "W", 2.35, z=1.32, m="Bathroom_Cabinet", col=True)
            self.mark(r, "W", "pic", 2.35, 1.6, 0.5, 0.55)
        if curtain:
            a, b = (6.37, 4.965, 1.95), (8.25, 4.965, 1.95)
            p = P("rail")
            p.tube([a, b], 0.011, "MH_Chrome", 10)
            _merge(S, p)
            self.items.append(dict(m="ShowerCurtain_A:" + curtain, M=T(7.75, 4.965, 1.95) @ PLUMB, loose=False, col=False, child=None, snag=False))
        self.wall(r, "E", 2.1, z=1.05, m="TowelRail_A")
        self.items.append(dict(m=towel, M=T(8.26 - 0.078, 4.25 + 2.1, 1.05) @ rotz(-90), loose=False, col=False, child=None, snag=False))
        self.mark(r, "W", "damp", 2.35, 0.6, 0.35)
        self.mark(r, "S", "damp", 0.2, 2.5, 0.5)
        self.line(r, paint, floor, ceil, kind, dado=(tile, {"S": 2.1, "*": dado}), peel=peel, cdamp=((7.0, 4.8, 0.8),), grime=0.2)
        self.pendant(r, "Pendant_Globe" if self.k % 3 == 1 else "Pendant_Bulb", 7.3, 6.0)
        self.put("LaundryBasket_A", 7.9, 5.6, yaw=90)
        self.door(8.28, 5.80, 90 if self.k % 2 else 60, off=(0.08, 0))

    def door(self, x, y, yaw, off=(0, 0)):
        self.items.append(dict(m="Door_A", M=T(x + off[0], y + off[1], 0.012) @ rotz(yaw), loose=False, col=True, child=None, snag=False))

    def cross_doors(self, bay):
        """The doors in the cross wall opened towards the hole and gravity has them wide open."""
        for a, b in CROSS[bay][2]:
            self.door(a + 0.02, 4.27, 90 - self.rng.uniform(2, 14))

    def bed(self, m, mat, duvet, x, y, yaw, pillows=2, slip=0.0, loose=True):
        """A made-up bed: the mattress lies in its frame, the duvet has come off towards the hole."""
        b = self.put(m, x, y, yaw=yaw, col=True)
        if not loose:
            b["loose"] = False
        l = 0.0
        q = self.on(b, mat, 0, -0.05 - slip, 0.276)
        self.on(q, duvet, 0, 0.0, 0.2 if "Double" in mat else 0.18)
        w = 0.36 if "Double" in mat else 0.0
        for i in range(pillows):
            s = (-1, 1)[i] if pillows > 1 else 0
            self.on(q, "Pillow_A", s * w, -0.28 - self.rng.uniform(0, 0.12), 0.19, self.rng.uniform(-14, 14))
        b["heavy"] = True
        return b

    def chest(self, room, side, u, fin="", runs=(0.05, 0.18, 0.3, 0.12), loose=True):
        c = self.wall(room, side, u, m="Chest_A" + fin, loose=loose, col=True, off=0.01)
        c["heavy"] = True
        for i, s in enumerate(runs):
            if s is None:
                continue
            self.on(c, "Drawer_A" + fin, 0, -0.01 - s, 0.09 + i * 0.207, rot=rotx(min(7.0, s * 14)))
        return c

    def litter(self, room, n, names, y0=None):
        r = ROOMS[room]
        for i in range(n):
            x = self.rng.uniform(r["x"][0] + 0.3, r["x"][1] - 0.3)
            y = self.rng.uniform((y0 or r["y"][0]) + 0.4, (r["y"][1] or 7.4) - 0.4)
            self.put(self.rng.choice(names), x, y, 0.02 + 0.1 * self.rng.random(), self.rng.uniform(0, 360))

    def rubble(self, room, heaps=2, boards=3, chunks=5, wool=1):
        """What came down with the ceiling, thickest near the break."""
        r = ROOMS[room]
        x0, x1 = r["x"]
        for i in range(heaps):
            x = self.rng.uniform(x0 + 0.6, x1 - 0.6)
            e = slab_edge(self.k, x)
            y = e - self.rng.uniform(0.35, 0.9)
            s = self.rng.uniform(0.6, 1.0)
            M = T(x, y, 0.012) @ rotz(self.rng.uniform(-14, 14)) @ Matrix.Diagonal((s, s, s * self.rng.uniform(0.8, 1.3), 1))
            if any(a - 0.7 < x < b + 0.7 and c - 0.4 < y < d + 0.4 for a, b, c, d in self.keep):
                continue
            self.items.append(dict(m="Debris_Heap", M=M, loose=False, col=False, child=None, snag=False))
        for i in range(boards):
            self.put(self.rng.choice(("Debris_Board", "Debris_Board_B")), self.rng.uniform(x0 + 0.5, x1 - 0.5), self.rng.uniform(5.2, 7.2), 0.5 + 0.25 * i, self.rng.uniform(0, 360), rot=rotz(self.rng.uniform(0, 360)) @ rotx(self.rng.uniform(-25, 25)))
        for i in range(chunks):
            x = self.rng.uniform(x0 + 0.35, x1 - 0.35)
            y = min(slab_edge(self.k, x) - 0.15, max(r["y"][0] + 0.4, 7.7 - abs(self.rng.gauss(0, 1.3))))
            if any(a - 0.2 < x < b + 0.2 and c - 0.2 < y < d + 0.2 for a, b, c, d in self.keep):
                continue
            self.items.append(dict(m="Debris_Chunks", M=T(x, y, 0.014) @ rotz(self.rng.uniform(0, 360)) @ Matrix.Scale(self.rng.uniform(0.7, 1.2), 4), loose=False, col=False, child=None, snag=False))
        for i in range(7 if x1 - x0 > 3 else 4):                # crumbs lie everywhere, also where the way is clear
            x = self.rng.uniform(x0 + 0.3, x1 - 0.3)
            y = min(slab_edge(self.k, x) - 0.3, max(r["y"][0] + 0.3, 7.6 - abs(self.rng.gauss(0, 1.6))))
            self.items.append(dict(m=self.rng.choice(("Debris_Crumbs", "Debris_Crumbs_B")), M=T(x, y, 0.0145) @ rotz(self.rng.uniform(0, 360)) @ Matrix.Diagonal((1.0, 1.0, self.rng.uniform(0.8, 1.2), 1.0)), loose=False, col=False, child=None, snag=False))
        for i in range(wool):
            self.put("Insulation_A", self.rng.uniform(x0 + 0.5, x1 - 0.5), self.rng.uniform(6.3, 7.3), 0.3, self.rng.uniform(0, 360))

    def torn_services(self, room, cables=1, pipes=0):
        """What ran through the slab above and is now hanging out of it."""
        x0, x1 = ROOMS[room]["x"]
        for i in range(cables):
            x = self.rng.uniform(x0 + 0.4, x1 - 0.4)
            if self.rng.random() < 0.3:
                continue
            y = slab_edge(self.k + 1, x)
            s = self.rng.uniform(0.75, 1.15)
            self.items.append(dict(m=self.rng.choice(("Cables_A", "Cables_B", "Cables_C", "Cables_D")), M=T(x, y - 0.02, H + 0.05) @ PLUMB @ rotz(self.rng.uniform(-40, 40)) @ Matrix.Scale(s, 4), loose=False, col=False, child=None, snag=False))
        for i in range(pipes):
            x = self.rng.uniform(x0 + 0.3, x1 - 0.3)
            self.items.append(dict(m="Pipe_Bent", M=T(x, slab_edge(self.k, x) - 0.03, -0.1), loose=False, col=False, child=None, snag=False))


def _merge(S, p):
    """A few kit parts straight into a flat's shell."""
    base = {i: S.slot(s) for i, s in enumerate(p.slots)}
    for f in p.bm.faces:
        vs = [S.bm.verts.new(l.vert.co) for l in f.loops]
        g = S.bm.faces.new(vs)
        g.material_index, g.smooth = base[f.material_index], f.smooth
        for a, b in zip(g.loops, f.loops):
            a[S.uv].uv = b[p.uv].uv
            a[S.col] = b[p.col]
    p.bm.free()


from td_home_flats import FLATS  # noqa: E402  (who lives where)


# ------------------------------------------------------------------ the drop: a rigid-body run
def simulate(flat, frames=150):
    """Gives a flat's loose things the block's jolt and lean and stores where they come to rest."""
    sc = bpy.context.scene
    loose = [it for it in flat.items if it["loose"]]
    if not loose:
        return 0
    if sc.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    col = bpy.data.collections.new("RB")
    rw.collection = col
    rw.substeps_per_frame, rw.solver_iterations = 10, 20
    made = []

    def body(name, verts, faces, M, kind, shape, mass=1.0, fr=0.8):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        ob.matrix_world = M
        made.append(ob)
        col.objects.link(ob)
        rb = ob.rigid_body
        rb.type, rb.collision_shape = kind, shape
        rb.mass, rb.friction, rb.restitution = mass, fr, 0.05
        rb.use_margin, rb.collision_margin = True, 0.002
        rb.linear_damping, rb.angular_damping = 0.08, 0.25
        return ob

    CUBE = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    CF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    def cube(c, s, M, kind="PASSIVE", fr=0.9, mass=1.0):
        return body("b", [(x * s[0], y * s[1], z * s[2]) for x, y, z in CUBE], CF, M @ T(*c), kind, 'BOX', mass, fr)

    k = flat.k
    xs = [r for r in flat.rooms]
    x0 = min(ROOMS[r]["x"][0] for r in xs)
    x1 = max(ROOMS[r]["x"][1] for r in xs)
    n = int((x1 - x0) / 0.12)
    for i in range(n):                                        # the floor in strips, each as long as the slab still is there
        a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        e = slab_edge(k, (a + b) / 2)
        cube(((a + b) / 2, e / 2, -0.12), (b - a, e, 0.24 + 0.024), Matrix.Identity(4), fr=0.95)
        cube(((a + b) / 2, e - 0.06, 0.02), (b - a, 0.05, 0.05), Matrix.Identity(4), fr=1.4)      # the lip: broken screed and rucked carpet
    for r in xs:
        R = ROOMS[r]
        y0, y1 = R["y"]
        rx0, rx1 = R["x"]
        cube(((rx0 + rx1) / 2, y0 - 0.05, 1.4), (rx1 - rx0 + 0.2, 0.1, 2.8), Matrix.Identity(4), fr=0.5)
        if y1:
            cube(((rx0 + rx1) / 2, y1 + 0.05, 1.4), (rx1 - rx0 + 0.2, 0.1, 2.8), Matrix.Identity(4), fr=0.5)
        for side, x in (("W", rx0 - 0.05), ("E", rx1 + 0.05)):
            e = y1 or sum(wall_end(k, flat.side(r, side), z) for z in (0.3, 0.8, 1.3)) / 3
            cube((x, (y0 + e) / 2, 1.4), (0.1, e - y0, 2.8), Matrix.Identity(4), fr=0.5)
        cube(((rx0 + rx1) / 2, 4.0, H + 0.1), (rx1 - rx0, 9.0, 0.2), Matrix.Identity(4))
    for x in COLUMN_X:
        if x0 - 0.3 < x < x1 + 0.3:
            cube((x, COLUMN_Y, 1.4), (0.3, 0.3, 2.8), Matrix.Identity(4), fr=0.7)
    for a in flat.actors:
        for c, s in cols_of(a["mesh"]):
            cube(c, s, a["M"], fr=0.7)
    for it in flat.items:
        if it["loose"] or it["child"] is not None or not it["col"]:
            continue
        for c, s in cols_of(it["m"]):
            cube(c, s, it["M"], fr=0.7)
    bodies = []
    for it in loose:
        cols = cols_of(it["m"])
        vol = [max(1e-6, s[0] * s[1] * s[2]) for _, s in cols]
        com = sum((Vector(c) * v for (c, _), v in zip(cols, vol)), Vector()) / sum(vol)
        if it.get("heavy"):
            com.z *= 0.8
        mass, fr = PROPS[it["m"].split(":")[0]]
        R = it["M"] @ T(*com)
        if len(cols) == 1:
            c, s = cols[0]
            ob = cube(Vector(c) - com, s, R, "ACTIVE", fr, mass)
        else:                                                  # several boxes as one rigid piece
            ob = body("c", [(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0)], [(0, 1, 2)], R, "ACTIVE", 'COMPOUND', mass, fr)
            for c, s in cols:
                ch = cube(Vector(c) - com, s, Matrix.Identity(4), "ACTIVE", fr, mass)
                ch.parent = ob
                ch.matrix_world = R @ T(*(Vector(c) - com))
        bodies.append((it, ob, com))
    sc.frame_start, sc.frame_end = 1, frames
    rw.point_cache.frame_start, rw.point_cache.frame_end = 1, frames
    sc.render.fps = 30
    sc.gravity = (0, 0, -9.81)
    g = 9.81
    for f in range(1, frames + 1):
        t = f / 30.0
        if t < 0.25:
            a, m = 4.0, 1.0
        elif t < 0.25 + flat.jolt:                             # the block drops and slams back on its footing
            a, m = 36.0, 1.15
        elif t < 0.45 + flat.jolt:
            a, m = -4.0, 1.5
        else:
            a, m = TILT, 1.0
        a = math.radians(a)
        sc.gravity = (0.35 * math.sin(t * 21) * (1 if t < 0.5 + flat.jolt else 0), g * m * math.sin(a), -g * m * math.cos(a))
        sc.frame_set(f)
    lost = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for it, ob, com in bodies:
        M = ob.evaluated_get(dg).matrix_world @ T(*(-com))
        p = M @ com
        e = slab_edge(k, clamp(p.x, x0, x1))
        if any(a < p.x < b and c < p.y < d for a, b, c, d in flat.keep):
            it["gone"] = True
        elif p.z < -0.35 or p.y > e + 0.75 or p.z > H:
            it["gone"] = True
            lost += 1
        else:
            it["M"] = M
    sc.frame_set(1)
    for ob in made:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    rw.collection = None
    bpy.data.collections.remove(col)
    bpy.ops.rigidbody.world_remove()
    return lost


COLS, PROPS = {}, {}


def cols_of(m):
    return COLS[m.split(":")[0]]


def load_props():
    """Collision boxes, weight and grip of every kit piece."""
    for n, make in K.KIT.items():
        p = make()
        cols = list(p.cols)
        if not cols:
            lo = Vector([min(v.co[a] for v in p.bm.verts) for a in range(3)])
            hi = Vector([max(v.co[a] for v in p.bm.verts) for a in range(3)])
            cols = [(tuple((lo + hi) / 2), tuple(hi - lo))]
        COLS[n] = cols
        PROPS[n] = (p.mass, p.friction)
        p.bm.free()


# ------------------------------------------------------------------ the whole block
def make_flats(floors, sim=True):
    flats = []
    for k in floors:
        for bay in "ABC":
            fl = Flat(k, bay)
            fl.jolt = 0.55
            FLATS[(k, bay)](fl)
            if sim:
                lost = simulate(fl)
                print("[home] %s: %d things, %d loose, %d went over the edge" % (fl.id, len(fl.items), sum(1 for i in fl.items if i["loose"]), lost), flush=True)
            flats.append(fl)
    return flats


def world_of(it):
    if it["child"] is None:
        return it["M"]
    return world_of(it["child"]) @ it["M"]


def gone(it):
    return it.get("gone") or (it["child"] is not None and gone(it["child"]))


NOCOL = ("Curtain", "Pendant", "Picture", "Poster", "Drawing", "Calendar", "Clock", "Towel", "Cables", "Pipe_Bent", "Banner", "Balloon", "Blind", "Sheet_", "Rug_", "Blanket", "TableCloth", "Net", "Shower", "Mug", "Plate", "Can_", "Bottle",
         "Book_Open", "Debris", "Insulation", "Party", "Cushion", "Pillow", "Duvet", "Drawer", "Clothes", "Shelf", "Mirror", "TowelRail", "CurtainRail", "Socket", "Switch")


def layout(flats):
    out = []

    def add(mesh, M, flat, col, lumen=True, cull=0.0, shadow=True):
        p, q, s = M.decompose()
        out.append(dict(mesh=mesh, flat=flat, p=[round(v, 4) for v in p], q=[round(v, 5) for v in q], s=round(s.x, 4) if abs(s.x - s.z) < 1e-3 else [round(v, 4) for v in s],
                        col=bool(col), lumen=lumen, cull=cull, shadow=shadow))
    floors = sorted({f.k for f in flats})
    for f in flats:
        Z = T(0, 0, STORY * f.k + SLAB)
        add("SM_Home_Flat_" + f.id, Z, f.id, False, lumen=False)
        for it in f.items:
            if gone(it):
                continue
            n, _, fin = it["m"].partition(":")
            small = max(max(s) for _, s in COLS[n]) < 0.32
            add("SM_Home_%s%s" % (n, "_" + fin if fin else ""), Z @ world_of(it), f.id, not n.startswith(NOCOL) and not small, lumen=not small, cull=9000.0 if small else 0.0)
        for w in f.walls:
            if w.startswith("cross"):
                add("SM_Home_Wall_Cross" + w[-1], Z, f.id, True)
            elif w.startswith("part"):
                add("SM_Home_Wall_Part_%d" % variant(f.k, w), Z @ T(6.30 if w == "part1" else 12.30, 0, 0), f.id, True)
            else:
                add("SM_Home_Wall_%s_%d" % (w, variant(f.k, w)), Z, f.id, True)
    for k in floors:
        for i, x in enumerate(COLUMN_X):
            add("SM_Home_Column_RC", T(x, COLUMN_Y, STORY * k + SLAB) @ rotz(90 * ((k + 2 * i) % 4)), "frame", True)
    for k in floors + ([max(floors) + 1] if floors else []):
        for i in range(6):
            add("SM_Home_SlabEdge_" + "ABC"[(i * 7 + k * 5) % 3], T(0.3 + 3 * i, 6.3, STORY * k), "edge%d" % k, False)
    return out


def to_level(p):
    """A point of the upright block (metres) where it is in the level, in Unreal centimetres."""
    c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    return [round(7000.0 + 100.0 * p[0], 1), round(-100.0 * (p[1] * c + p[2] * s), 1), round(100.0 * (-p[1] * s + p[2] * c), 1)]


def level_yaw(d):
    """The Unreal yaw of a direction (x, y) in the block's plan."""
    return round(math.degrees(math.atan2(-d[1] * math.cos(math.radians(TILT)), d[0])), 1)


def own_actors(flats):
    out = []
    for f in flats:
        Z = T(0, 0, STORY * f.k + SLAB)
        for a in f.actors:
            p, q, _ = (Z @ a["M"]).decompose()
            n, _, fin = a["mesh"].partition(":")
            out.append(dict(label=a["label"], tag=a["tag"], mesh="SM_Home_%s%s" % (n, "_" + fin if fin else ""), flat=f.id, p=[round(v, 4) for v in p], q=[round(v, 5) for v in q], move=a["move"]))
    return out


def mission(flats):
    """Places the missions need, in the level's own numbers (Unreal cm, after the lean)."""
    m = dict(frame="Unreal world centimetres and degrees, after the lean; up is the world's Z", torn_edge={})
    for k in range(6):
        for bay, x in (("A", 3.27), ("B", 9.30), ("C", 15.33)):
            m["torn_edge"]["%d%s" % (k, bay)] = to_level((x, slab_edge(k, x), STORY * k + SLAB))
    for f in flats:
        if f.mission:
            z0 = STORY * f.k + SLAB
            conv = lambda v: to_level((v[0], v[1], v[2] + z0))
            m[f.id] = {key: ({a: (conv(b) if a == "at" else [conv(c) for c in b] if a == "corners" else level_yaw(b) if a in ("yaw", "actor_yaw") else b) for a, b in val.items()} if isinstance(val, dict)
                             else [{a: (conv(b) if a == "at" else b) for a, b in q.items()} for q in val]) for key, val in f.mission.items()}
    return m


def used_finishes(items):
    fin = {}
    for it in items:
        n = it["mesh"][len("SM_Home_"):]
        for key, swap in D.FINISHES.items():
            a, _, b = key.partition(":")
            if n == a + ("_" + b if b else ""):
                fin[it["mesh"]] = dict(base="SM_Home_" + a, swap=swap)
    return fin


def build(floors, shells=True, struct=True):
    K.clean()
    load_props()
    flats = make_flats(floors)
    tri = {}
    for f in flats:
        ob = f.shell.done()
        tri[f.id] = L.tris(ob)
        if shells:
            L.export(ob, os.path.join(OUT, ob.name + ".fbx"), cols=[])
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    if struct:
        for n, fn in structure().items():
            ob = fn().done(12)
            tri[n] = L.tris(ob)
            L.export(ob, os.path.join(OUT, ob.name + ".fbx"))
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
    items = layout(flats)
    actors = own_actors(flats)
    path = os.path.join(OUT, "TD_Home_Layout.json")
    data = dict(frame="metres in the block's upright frame: x east from its west corner, y north into the hole, z up; q is w, x, y, z", floors=list(floors),
                finishes=used_finishes(items + actors), mission=mission(flats), actors=actors, items=items)
    os.makedirs(OUT, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print("@@JSON@@" + json.dumps(dict(items=len(items), meshes=len({i["mesh"] for i in items}), shells=tri)))
    return flats


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args and args[0] == "build":
        build([int(c) for c in (args[1] if len(args) > 1 else "012345")])
    elif args and args[0] == "edges":
        K.clean()
        for v in "ABC":
            ob = slab_edge_piece(v).done(12)
            print("%s: %d triangles, written: %s" % (ob.name, L.tris(ob), L.export(ob, os.path.join(OUT, ob.name + ".fbx"))))


if __name__ == "__main__":
    main()
