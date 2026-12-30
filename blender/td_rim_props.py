# ==========================================================================
#  THE DROP  -  loose pieces for the broken ground round the hole (Blender 5.3)
#  blender -b --factory-startup -P blender/td_rim_props.py      after td_rim_ground.py  ->  export/rim/SM_Rim_*.fbx
#
#  SM_Rim_Kerb_A/B/C          estate kerb stones, 900 x 125 mm, half battered; B chipped, C broken
#  SM_Rim_KerbWide_A/B/C      street kerb stones, 900 x 150 mm, for Halloran Road's pavements
#  SM_Rim_Slab_A..H           broken plates: A to D road (bound layers on sub-base, reinforcement sticking out), E and F concrete path,
#                             G and H turf. Origin on the hinge edge, they reach along +X, their top is +Z
#  SM_Rim_Chunk_A..F          lumps of asphalt, concrete, brick and soil, about 0.5 m; SM_Rim_Crumbs_A..C  strewn small stuff
#  SM_Rim_Manhole             a shaft ring with its iron frame and cover: it stays where the ground round it has sunk
#  SM_Rim_LampFoot, SM_Rim_DrainPipe
#  SM_Rim_Cables              in world space: the torn lamp's taut cable, cables and reinforcement hanging out of the crust
# ==========================================================================
import importlib.util
import json
import math
import os
import random
import sys

import bpy  # first: outside Blender it brings bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_rim_ground", os.path.join(HERE, "td_rim_ground.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
OUT = R.OUT


class Part:
    """Polygons with a material and UVs in metres, projected along each face's main axis unless given."""

    def __init__(self):
        self.v, self.f, self.m, self.uv, self.s = [], [], [], [], []
        self.dirt = lambda p: 0.55                             # the soil on a piece (vertex colour red), by position

    def poly(self, pts, mat, uv=None, smooth=False):
        pts = [Vector(p) for p in pts]
        if uv is None:
            n = Vector((0, 0, 0))
            for i in range(1, len(pts) - 1):
                n += (pts[i] - pts[0]).cross(pts[i + 1] - pts[0])
            k = max(range(3), key=lambda a: abs(n[a]))
            uv = [(p.y, p.z) if k == 0 else (p.x, p.z) if k == 1 else (p.x, p.y) for p in pts]
        i = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(mat)
        self.uv.append([tuple(q) for q in uv])
        self.s.append(smooth)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip=""):
        P = lambda x, y, z: (x, y, z)
        for key, q in (("-y", (P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1))), ("+y", (P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1))),
                       ("-x", (P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1))), ("+x", (P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1))),
                       ("+z", (P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1))), ("-z", (P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0)))):
            if key not in skip:
                self.poly(q, mat)

    def lathe(self, prof, mat, n=24, c=(0, 0, 0), smooth=True, a0=0.0, a1=math.tau):
        """prof: (radius, z) from the bottom outside up, over the top and down inside; faces look outward from that walk."""
        full = abs(a1 - a0 - math.tau) < 1e-6
        ang = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
        for i in range(n):
            for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
                q = []
                for a, r, z in ((ang[i], r0, z0), (ang[i + 1], r0, z0), (ang[i + 1], r1, z1), (ang[i], r1, z1)):
                    p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + z)
                    if not q or (Vector(p) - Vector(q[-1])).length > 1e-6:
                        q.append(p)
                if len(q) > 2 and (Vector(q[0]) - Vector(q[-1])).length < 1e-6:
                    q.pop()
                if len(q) >= 3:
                    self.poly(q, mat, smooth=smooth)

    def tube(self, pts, r, mat, n=6, cap=True):
        pts = [Vector(p) for p in pts]
        rings = []
        ref = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if ref is None:
                ref = d.orthogonal().normalized()
            ref = (ref - d * ref.dot(d)).normalized()
            b = d.cross(ref)
            rr = r(i / (len(pts) - 1)) if callable(r) else r
            rings.append([p + (ref * math.cos(math.tau * k / n) + b * math.sin(math.tau * k / n)) * rr for k in range(n)])
        s = 0.0
        for i in range(len(rings) - 1):
            L = (pts[i + 1] - pts[i]).length
            for k in range(n):
                j = (k + 1) % n
                self.poly((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]), mat, [(k / n * .1, s), (j / n * .1, s), (j / n * .1, s + L), (k / n * .1, s + L)], True)
            s += L
        if cap:
            self.poly(rings[-1], mat)
            self.poly(rings[0][::-1], mat)

    def hull(self, pts, mat, top=None):
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.normal_update()
            self.poly([v.co.copy() for v in f.verts], top if top and f.normal.z > 0.9 else mat)
        bm.free()

    def object(self, name):
        index, verts, fs = {}, [], []
        for f in self.f:
            g = []
            for i in f:
                p = self.v[i]
                key = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
                if key not in index:
                    index[key] = len(verts)
                    verts.append(p)
                g.append(index[key])
            fs.append(g)
        keep = [i for i, g in enumerate(fs) if len(set(g)) == len(g)]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in verts], [], [fs[i] for i in keep])
        mats = []
        for i in keep:
            if self.m[i] not in mats:
                mats.append(self.m[i])
                me.materials.append(bpy.data.materials.get(self.m[i]) or bpy.data.materials.new(self.m[i]))
        me.polygons.foreach_set("material_index", [mats.index(self.m[i]) for i in keep])
        me.polygons.foreach_set("use_smooth", [self.s[i] for i in keep])
        me.uv_layers.new(name="UVMap").uv.foreach_set("vector", [c for i in keep for q in self.uv[i] for c in q])
        cols = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
        cols.data.foreach_set("color", [c for i in keep for j in fs[i] for c in (self.dirt(verts[j]), 0.0, 0.0, 1.0)])
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


FONTS = {}


def lettering(P, text, size, at, mat, right=(1, 0, 0), up=(0, 1, 0), proud=0.0015, font="Carlito-Bold", width=None):
    """Raised capitals as real geometry, centred on at. width squeezes the line to that length."""
    if font not in FONTS:
        FONTS[font] = bpy.data.fonts.load(os.path.join(R.ROOT, "tools", "fonts", font + ".ttf"))
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.font, cu.align_x, cu.align_y, cu.resolution_u = text, size, FONTS[font], "CENTER", "CENTER", 3
    ob = bpy.data.objects.new("text", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    r, u, at = Vector(right).normalized(), Vector(up).normalized(), Vector(at)
    n = r.cross(u)
    xs = [v.co.x for v in me.vertices] or [0.0]
    k = min(1.0, width / max(1e-6, max(xs) - min(xs))) if width else 1.0
    pos = lambda v, h: at + r * v.co.x * k + u * v.co.y + n * h
    use = set()
    for p in me.polygons:
        ids = list(p.vertices) if p.normal.z > 0 else list(p.vertices)[::-1]
        P.poly([pos(me.vertices[i], proud) for i in ids], mat)
        use.update(zip(ids, ids[1:] + ids[:1]))
    for a, b in use:
        if (b, a) not in use and proud > 0.0009:
            P.poly([pos(me.vertices[a], 0), pos(me.vertices[b], 0), pos(me.vertices[b], proud), pos(me.vertices[a], proud)], mat)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)


def save(part, name, collide=None):
    ob = part.object(name)
    obs = [ob]
    if collide:
        for i, (x0, x1, y0, y1, z0, z1) in enumerate(collide):
            c = Part()
            c.box(x0, x1, y0, y1, z0, z1, "M_Rim_Collision")
            obs.append(c.object("UCX_%s_%02d" % (name, i)))
    size = R.export(obs, name)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    for o in obs[1:]:
        bpy.data.objects.remove(o, do_unlink=True)
    return [tris, size, [round(d, 3) for d in ob.dimensions]]


# ------------------------------------------------------------------ kerb stones
def kerb(L, w, z0, z1, batter, chips, seed):
    """A kerb stone along X, its face on y = 0 looking to -Y, ground at z = 0. Worn arris, a few chips, never quite straight."""
    rng = random.Random(seed)
    P = Part()
    n = 18
    xs = [-L / 2 + 0.004 + (L - 0.008) * i / n for i in range(n + 1)]
    hits = [(rng.uniform(-L / 2, L / 2), rng.uniform(0.02, 0.07), rng.uniform(0.012, 0.035)) for _ in range(chips)]
    ends = [rng.uniform(0.004, 0.02), rng.uniform(0.004, 0.02)]
    rows = []
    for i, x in enumerate(xs):
        c = 0.0
        for hx, hw, hd in hits:
            c = max(c, hd * max(0.0, 1 - ((x - hx) / hw) ** 2))
        e = min(x + L / 2, L / 2 - x)
        c = max(c, ends[0 if x < 0 else 1] * max(0.0, 1 - e / 0.03))
        c += 0.0015 * (1 + noise.noise((x * 9, seed, 0)))
        a = 0.010 + c                                                      # how much of the arris is gone
        rows.append([(x, w, z0), (x, 0.0, z0), (x, 0.0, z1 - 0.055 - c * 1.2), (x, batter * 0.55 + c * 0.35, z1 - a * 1.0 - 0.006), (x, batter + a * 0.7, z1 - 0.0016 * noise.noise((x * 14, 3, seed))),
                     (x, w - 0.006, z1), (x, w, z1 - 0.006)])
    mat = "M_Rim_Kerb"
    for a, b in zip(rows[:-1], rows[1:]):
        s0, s1 = a[0][0] + seed * 0.37, b[0][0] + seed * 0.37
        acc = 0.0
        for k in range(len(a) - 1):
            d = math.dist(a[k][1:], a[k + 1][1:])
            P.poly((a[k + 1], b[k + 1], b[k], a[k]), mat, [(s0, acc + d), (s1, acc + d), (s1, acc), (s0, acc)])
            acc += d
    a, b, d = rows[0], rows[-1], z1 - z0                                      # the back: from the lawn one looks at it wherever a stone stands proud
    P.poly((a[0], b[0], b[-1], a[-1]), mat, [(0.0, 0.0), (L, 0.0), (L, d), (0.0, d)])
    P.poly([rows[0][k] for k in range(len(rows[0]) - 1, -1, -1)], mat)
    P.poly(rows[-1], mat)
    P.f = [f[::-1] for f in P.f]                                            # the profile runs front, top, back: turn the faces out
    P.uv = [q[::-1] for q in P.uv]
    return P


# ------------------------------------------------------------------ broken plates
def plate(L, W, T, reg, sag, seed, bars):
    rng = random.Random(seed)
    P = Part()
    # outline: a rectangle that lost its corners, then a ragged edge
    pts = [(0.0, -W / 2), (L * rng.uniform(.75, 1), -W / 2 * rng.uniform(.8, 1)), (L, W * rng.uniform(-.25, .05)), (L * rng.uniform(.8, 1), W / 2 * rng.uniform(.75, 1)), (L * .3, W / 2), (0.0, W / 2 * rng.uniform(.8, 1))]
    ring = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        d = math.hypot(bx - ax, by - ay)
        n = max(2, int(d / 0.055))
        nx, ny = (by - ay) / d, -(bx - ax) / d
        for i in range(n):
            t = i / n
            o = 0.045 * noise.noise((ax * 2 + t * d * 2.2, seed, 1)) + 0.022 * noise.noise((ay * 3 + t * d * 7, seed, 2)) + 0.012 * rng.uniform(-1, 1)
            ring.append((ax + (bx - ax) * t + nx * o, ay + (by - ay) * t + ny * o))
    N = len(ring)
    inner = [(x, y) for x in np.arange(0.12, L, 0.2) for y in np.arange(-W / 2 + .1, W / 2, 0.2)]
    vs, _, fs, _, _, _ = delaunay_2d_cdt([Vector(p) for p in ring + inner], [], [list(range(N))], 1, 1e-5, True)
    zt = lambda x, y: -sag * (max(x, 0) / L) ** 2 + 0.012 * noise.noise((x * 1.7, y * 1.7, seed)) + (0.016 * noise.noise((x * 5, y * 5, seed + .5)) if reg == R.GRASS else 0.0)
    top = {R.ROAD: "M_Rim_AsphaltUV", R.PATH: "M_Rim_PathUV", R.GRASS: "M_Rim_GrassUV"}[reg]
    ou, ov = rng.uniform(0, 4), rng.uniform(0, 4)
    for f in fs:
        q = [vs[i] for i in f]
        if (q[1] - q[0]).cross(q[2] - q[0]) < 0:
            q = q[::-1]
        P.poly([(p.x, p.y, zt(p.x, p.y)) for p in q], top, [(p.x + ou, p.y + ov) for p in q])
        P.poly([(p.x, p.y, zt(p.x, p.y) - T + 0.035 * noise.noise((p.x * 4, p.y * 4, seed + 9))) for p in q[::-1]], "M_Rim_SoilUV", [(p.x + ou, p.y + ov) for p in q[::-1]])
    prof = [k for k in R.PROFILE[reg] if k[0] < T - 0.02] + [(T, 0.0, 0.0)]
    cols, s = [], rng.uniform(0, 3)
    vv = [Vector(p) for p in ring]
    for i in range(N):
        a, b = vv[i - 1], vv[(i + 1) % N]
        d = (b - a).normalized()
        nx, ny = d.y, -d.x
        z0 = zt(*vv[i])
        col = []
        for k, (dep, o, r) in enumerate(prof):
            last = k == len(prof) - 1
            o = 0.0 if last else o + r * rng.uniform(-1, 1)
            zz = z0 - T + 0.035 * noise.noise((vv[i].x * 4, vv[i].y * 4, seed + 9)) if last else z0 - dep
            col.append((vv[i].x + nx * o, vv[i].y + ny * o, zz, dep))
        cols.append((col, s))
        s += (vv[(i + 1) % N] - vv[i]).length
    for i in range(N):
        (a, sa), (b, sb) = cols[i], cols[(i + 1) % N]
        if i == N - 1:
            sb = s
        base = math.floor(sa / 3.0) * 3.0
        for k in range(len(prof) - 1):
            P.poly((a[k + 1][:3], b[k + 1][:3], b[k][:3], a[k][:3]), "M_Rim_Section",
                   [R.sec_uv(sa - base, a[k + 1][3], reg), R.sec_uv(sb - base, b[k + 1][3], reg), R.sec_uv(sb - base, b[k][3], reg), R.sec_uv(sa - base, a[k][3], reg)])
    # reinforcement mesh: sticks out of the hinge edge, still holding it, and a little out of the free end
    for i in range(bars):
        y = -W / 2 * 0.82 + W * 0.82 * (i + 0.5) / bars + rng.uniform(-.015, .015)
        z = -min(0.16, T * 0.65)
        a = rng.uniform(0.2, 0.55)
        up = rng.uniform(-0.05, 0.30)
        P.tube([(0.10, y, z), (-0.02, y, z), (-a * .5, y + rng.uniform(-.02, .02), z + up * .35), (-a, y + rng.uniform(-.05, .05), z + up)], 0.0045, "M_HC_Rebar", 5)
        if rng.random() < 0.6:
            e = next((x for x in np.arange(L, 0, -0.05) if min(math.dist((x, y), p) for p in ring) < 0.06), L * .9)
            q = rng.uniform(0.08, 0.3)
            P.tube([(e - .1, y, zt(e, y) + z), (e + .05, y, zt(e, y) + z), (e + q, y + rng.uniform(-.05, .05), zt(e, y) + z - q * rng.uniform(.1, .8))], 0.0045, "M_HC_Rebar", 5)
    return P


def rough(P, pts, mat, top=None, cell=0.026, amp=0.010, seed=0):
    """The hull of these points as something that broke: cut fine, its faces uneven, its edges and corners chipped. A skin of its own on top (the
    road's, the pavement's) stays flat but for its rim. UVs go by the face that a piece was cut from, so nothing swims."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    src, planes = bm.faces.layers.int.new("src"), []
    for i, f in enumerate(bm.faces):
        f.normal_update()
        f[src] = i
        planes.append((f.normal.copy(), f.calc_center_median(), bool(top) and f.normal.z > 0.9))
    for _ in range(8):
        long = [e for e in bm.edges if e.calc_length() > cell]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    o = Vector((7.1 * seed, 3.3 * seed, 1.7))
    new = {}
    for v in bm.verts:
        p, mine = v.co, {f[src] for f in v.link_faces}
        n = sum((planes[i][0] for i in mine), Vector((0, 0, 0))).normalized()
        far = min((abs((p - c).dot(m)) for i, (m, c, _) in enumerate(planes) if i not in mine), default=1.0) if len(mine) < 2 else 0.0      # from the nearest edge
        flat = any(planes[i][2] for i in mine)
        wear = math.exp(-far / 0.011) * (0.35 + 0.9 * max(0.0, noise.noise(p / 0.045 + o) + 0.25))
        lump = noise.noise(p / 0.075 + o) + 0.55 * noise.noise(p / 0.033 - o) + 0.30 * noise.noise(p / 0.015 + 2 * o)
        new[v] = p + n * amp * ((0.10 if flat and len(mine) < 2 else 0.85) * lump - 1.15 * wear)
    for f in bm.faces:
        n, _, skin = planes[f[src]]
        k = max(range(3), key=lambda a: abs(n[a]))
        q = [v.co for v in f.verts]
        P.poly([new[v] for v in f.verts], top if skin else mat, [(p.y, p.z) if k == 0 else (p.x, p.z) if k == 1 else (p.x, p.y) for p in q], smooth=True)
    bm.free()


def chunk(kind, seed):
    rng = random.Random(seed)
    P = Part()
    dims = {"road": (0.26, 0.2, 0.075), "sub": (0.2, 0.17, 0.12), "conc": (0.24, 0.17, 0.10), "brick": (0.11, 0.054, 0.036), "soil": (0.17, 0.15, 0.10)}[kind]
    mat, top = {"road": ("M_Rim_SubBaseUV", "M_Rim_AsphaltUV"), "sub": ("M_Rim_SubBaseUV", None), "conc": ("M_HC_BrokenCore", "M_Rim_PathUV"),
                "brick": ("M_HC_Brick", None), "soil": ("M_Rim_SoilUV", None)}[kind]
    pts = []
    for i in range(26 if kind != "brick" else 16):
        a, z = rng.uniform(0, math.tau), rng.uniform(-1, 1)
        if kind in ("road", "conc", "brick"):
            q = Vector((rng.choice((-1, 1)) * rng.uniform(.55, 1), rng.choice((-1, 1)) * rng.uniform(.55, 1), rng.choice((-1, 1)) * (1.0 if rng.random() < .6 else rng.uniform(.4, 1))))
            if kind != "brick":                                              # nobody has cut it: what breaks off has five or six corners and none of them square
                k = 0.55 + 0.45 * abs(math.sin(1.5 * math.atan2(q.y, q.x) + seed))
                q.x, q.y = q.x * k, q.y * k
        else:
            k = math.sqrt(1 - z * z)
            q = Vector((k * math.cos(a), k * math.sin(a), z)) * rng.uniform(.8, 1.08)
        pts.append((q.x * dims[0], q.y * dims[1], q.z * dims[2] + dims[2] * 0.8))
    rough(P, pts, mat, top, 0.014 if kind == "brick" else 0.026, {"brick": 0.0035, "soil": 0.022, "sub": 0.016}.get(kind, 0.012), seed)
    if kind in ("road", "conc"):
        for j in range(4):
            c = Vector((rng.uniform(-.2, .2), rng.uniform(-.16, .16), rng.uniform(0, .05)))
            rough(P, [c + Vector((rng.gauss(0, .05), rng.gauss(0, .05), rng.gauss(0, .03))) for _ in range(12)], mat, None, 0.018, 0.006, seed + j)
    return P


def crumbs(seed):
    rng = random.Random(seed)
    P = Part()
    for i in range(58):
        r, a = abs(rng.gauss(0, 0.24)), rng.uniform(0, math.tau)
        s = min(0.05, 0.007 + rng.expovariate(1 / 0.0085))
        c = Vector((r * math.cos(a), r * math.sin(a), s * 0.35))
        mat = rng.choices(("M_Rim_SubBaseUV", "M_Rim_SoilUV", "M_Rim_AsphaltUV", "M_HC_Brick"), (4, 5, 3, 1))[0]
        P.hull([c + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, .7))).normalized() * s * rng.uniform(.8, 1.1) for _ in range(9)], mat)
    return P


def manhole():
    P = Part()
    iron, conc = "M_Rim_Iron", "M_HC_Concrete"
    # precast shaft ring, two courses of brick, mortar bed, frame, cover
    P.lathe([(0.50, -1.25), (0.50, -0.27), (0.46, -0.25)], conc, 28)
    for z in (-0.25, -0.178):
        for k in range(16):
            a = math.tau * (k + (0.5 if z > -.2 else 0.0)) / 16
            c, s = math.cos(a), math.sin(a)
            q = Part()
            q.box(0.335, 0.44, -0.075, 0.075, z + 0.006, z + 0.066, "M_HC_Brick")
            for f, uv in zip(q.f, q.uv):
                P.poly([(q.v[i].x * c - q.v[i].y * s, q.v[i].x * s + q.v[i].y * c, q.v[i].z) for i in f], "M_HC_Brick", uv)
    P.lathe([(0.425, -0.25), (0.425, -0.108)], conc, 28)
    P.lathe([(0.46, -0.112), (0.435, -0.085), (0.40, -0.09)], conc, 28)
    P.lathe([(0.41, -0.10), (0.41, -0.088), (0.365, -0.080), (0.352, -0.004), (0.348, 0.0), (0.312, 0.0), (0.309, -0.004), (0.309, -0.03)], iron, 36)
    P.lathe([(0.304, -0.03), (0.304, -0.0045), (0.300, -0.0015), (0.0, -0.0015)], iron, 36)
    for i in range(-6, 7):                                                  # raised studs in a square pattern
        for j in range(-6, 7):
            x, y = i * 0.043, j * 0.043
            if math.hypot(x, y) < 0.275 and not (abs(j) == 0 and 3 <= abs(i) <= 4):
                P.box(x - .012, x + .012, y - .012, y + .012, -0.002, 0.0025, iron, "-z")
    for sx in (-1, 1):
        P.box(sx * 0.15 - .022, sx * 0.15 + .022, -0.012, 0.012, -0.0016, -0.0008, "M_City_Rubber", "-z")
    return P


def cover_round():
    """A sewer cover in the road: iron frame and cover, flush, in a collar of newer tarmac that has sunk a little."""
    P = Part()
    iron = "M_Rim_Iron"
    rng = random.Random(8)
    n = 36
    edge = [(0.50 + 0.012 * rng.uniform(-1, 1)) / max(abs(math.cos(math.tau * k / n)), abs(math.sin(math.tau * k / n))) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        a, b = math.tau * k / n, math.tau * j / n
        ra, rb = min(edge[k], 0.60), min(edge[j], 0.60)
        q = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
        P.poly((q(ra, a, 0.0012), q(rb, b, 0.0012), q(0.36, b, 0.0035), q(0.36, a, 0.0035)), "M_Rim_AsphaltUV")
    P.lathe([(0.362, 0.002), (0.360, 0.006), (0.318, 0.006), (0.315, 0.002), (0.315, -0.02)], iron, n)
    P.lathe([(0.310, -0.02), (0.310, 0.0025), (0.306, 0.0045), (0.0, 0.0045)], iron, n)
    for i in range(-6, 7):
        for j in range(-6, 7):
            x, y = i * 0.044, j * 0.044
            if math.hypot(x, y) < 0.28 and abs(j) > 1:
                P.box(x - .013, x + .013, y - .013, y + .013, 0.004, 0.0085, iron, "-z")
    lettering(P, "HADLEY & SONS", 0.062, (0, 0.024, 0.0045), iron, proud=0.004, width=0.40)
    lettering(P, "GRAYBRIDGE", 0.062, (0, -0.030, 0.0045), iron, proud=0.004, width=0.36)
    return P


def cover_double():
    """The usual cover in a British road: two loose triangles in a square frame, chequered, with the foundry's name."""
    P = Part()
    iron = "M_Rim_Iron"
    rng = random.Random(9)
    a, b, z = 0.345, 0.300, 0.0045
    n = 10
    side = [(-1 + 2 * i / n, -1) for i in range(n)] + [(1, -1 + 2 * i / n) for i in range(n)] + [(1 - 2 * i / n, 1) for i in range(n)] + [(-1, 1 - 2 * i / n) for i in range(n)]
    outer = [(x * 0.47 + rng.uniform(-.012, .012), y * 0.47 + rng.uniform(-.012, .012)) for x, y in side]
    for i in range(len(side)):
        j = (i + 1) % len(side)
        p, q = side[i], side[j]
        P.poly(((*outer[i], .0012), (*outer[j], .0012), (q[0] * a, q[1] * a, .003), (p[0] * a, p[1] * a, .003)), "M_Rim_AsphaltUV")
    for x0, x1, y0, y1 in ((-a, a, -a, -b), (-a, a, b, a), (-a, -b, -b, b), (b, a, -b, b)):
        P.poly(((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)), iron)
    g = 0.0035
    c = b - 0.004
    P.poly(((-b, -b, -.012), (b, -b, -.012), (b, b, -.012), (-b, b, -.012)), "M_City_Rubber")
    for tri in ([(-c, -c + 2 * g), (c - 2 * g, c), (-c, c)], [(c, c - 2 * g), (-c + 2 * g, -c), (c, -c)]):
        P.poly([(x, y, z) for x, y in tri], iron)
        for i in range(3):
            (x0, y0), (x1, y1) = tri[i], tri[(i + 1) % 3]
            P.poly(((x0, y0, -.012), (x1, y1, -.012), (x1, y1, z), (x0, y0, z)), iron)
    # chequer: short bars, turned by quarters, leaving a flat place for the name in each triangle
    for i in range(-8, 9):
        for j in range(-8, 9):
            x, y = i * 0.033, j * 0.033
            if abs(x) > c - .014 or abs(y) > c - .014 or abs(x - y) < 0.028 or (0.115 < y < 0.205 and x < 0.0) or (-0.205 < y < -0.115 and x > 0.0):
                continue
            w, h = (.0125, .005) if (i + j) % 2 else (.005, .0125)
            P.box(x - w, x + w, y - h, y + h, z - .0005, z + .0045, iron, "-z")
    lettering(P, "HADLEY", 0.055, (-0.14, 0.160, z), iron, proud=0.004, width=0.20)
    lettering(P, "D400", 0.055, (0.14, -0.160, z), iron, proud=0.004, width=0.15)
    return P


def cover_square():
    """An inspection cover in the pavement, in the place of one 600 mm slab: a steel tray filled with mortar, rusty edges."""
    P = Part()
    a, b, z = 0.297, 0.258, 0.004
    for x0, x1, y0, y1 in ((-a, a, -a, -b), (-a, a, b, a), (-a, -b, -b, b), (b, a, -b, b)):
        P.poly(((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)), "M_Rim_Iron")
    c = b - 0.006
    P.poly(((-b, -b, z), (-b, b, z), (-b, b, -.01), (-b, -b, -.01)), "M_Rim_Iron")
    P.box(-c, c, -c, c, -0.01, z - 0.0005, "M_Rim_PathUV", "-z")
    d = c - 0.008
    for x0, x1, y0, y1 in ((-c, c, -c, -d), (-c, c, d, c), (-c, -d, -d, d), (d, c, -d, d)):
        P.poly(((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)), "M_Rim_Iron")
    for sx in (-1, 1):
        P.box(sx * .17 - .02, sx * .17 + .02, -.02, .02, z - .001, z + .0015, "M_Rim_Iron", "-z")
    return P


def stopcock(word):
    """The little hinged lid over a stopcock or gas valve, 140 x 190 mm, set in a dab of mortar, its word cast on it."""
    P = Part()
    P.box(-0.115, 0.115, -0.09, 0.09, -0.01, 0.0015, "M_Rim_PathUV", "-z")
    P.box(-0.095, 0.095, -0.07, 0.07, 0.0, 0.0045, "M_Rim_Iron", "-z")
    P.box(-0.080, 0.080, -0.055, 0.055, 0.0045, 0.0065, "M_Rim_Iron", "-z")
    for y in (-0.040, 0.040):
        for i in range(-4, 5):
            P.box(i * .016 - .005, i * .016 + .005, y - .009, y + .009, 0.0065, 0.0082, "M_Rim_Iron", "-z")
    lettering(P, word, 0.050, (0, 0.0, 0.0065), "M_Rim_Iron", proud=0.0022, width=0.125)
    return P


def lamp_foot():
    rng = random.Random(5)
    P = Part()
    P.lathe([(0.10, -1.0), (0.27, -0.96), (0.33, -0.6), (0.31, -0.25), (0.24, -0.05), (0.165, -0.02)], "M_HC_BrokenCore", 14, smooth=False)
    for _ in range(26):
        a, z = rng.uniform(0, math.tau), rng.uniform(-0.95, -0.05)
        c = Vector((math.cos(a) * 0.32, math.sin(a) * 0.32, z))
        s = rng.uniform(0.05, 0.15)
        P.hull([c + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * s * rng.uniform(.7, 1.1) for _ in range(12)], rng.choice(("M_Rim_SoilUV", "M_Rim_SoilUV", "M_HC_BrokenCore")))
    return P


def drain():
    """A clay drain, 150 mm bore, snapped where the ground went: along +X, its broken end at x = 1.15."""
    rng = random.Random(3)
    P = Part()
    n = 22
    end = [1.15 + 0.07 * noise.noise((math.cos(math.tau * k / n) * 1.6, math.sin(math.tau * k / n) * 1.6, 4)) + rng.uniform(-.012, .012) for k in range(n)]
    ro, ri = 0.094, 0.076
    P2 = lambda k, r, x: (x, r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n))
    for k in range(n):
        j = (k + 1) % n
        P.poly((P2(k, ro, 0), P2(j, ro, 0), P2(j, ro, end[j]), P2(k, ro, end[k])), "M_Rim_Clay", smooth=True)
        P.poly((P2(k, ri, end[k] - .01), P2(j, ri, end[j] - .01), P2(j, ri, 0), P2(k, ri, 0)), "M_Rim_Clay", smooth=True)
        P.poly((P2(k, ro, end[k]), P2(j, ro, end[j]), P2(j, ri, end[j] - .01), P2(k, ri, end[k] - .01)), "M_Rim_Clay")
        for x0, x1, r in ((0.52, 0.60, 0.122),):
            P.poly((P2(k, r, x0), P2(j, r, x0), P2(j, r, x1), P2(k, r, x1)), "M_Rim_Clay", smooth=True)
            P.poly((P2(k, r, x1), P2(j, r, x1), P2(j, ro, x1 + .012), P2(k, ro, x1 + .012)), "M_Rim_Clay")
            P.poly((P2(k, ro, x0), P2(j, ro, x0), P2(j, r, x0), P2(k, r, x0)), "M_Rim_Clay")
    # an inside end, so nobody looks through it into nothing
    P.poly([P2(k, ri, 0.02) for k in range(n)], "M_City_Rubber")
    return P


def bent(pts, cuts=3):
    """A curve through these points instead of straight pieces with corners between them."""
    p, out = [Vector(q) for q in pts], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for j in range(cuts):
            s = j / cuts
            out.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
    return out + [p[-1]]


def root_way(s, d, long, rng, step=0.045, droop=0.10, stray=0.30):
    """The way of a root out of torn ground: it went round stones, so it changes its mind every hand's breadth, and what is free of the soil sinks."""
    pts, d, turn = [Vector(s)], Vector(d).normalized(), Vector((0, 0, 0))
    for j in range(max(4, int(long / step))):
        turn = turn * 0.72 + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.8))) * stray * 0.45
        d = (d + turn * 0.55 + Vector((0, 0, -droop * min(1.0, j * step / 0.18)))).normalized()
        pts.append(pts[-1] + d * step * rng.uniform(0.8, 1.2))
    return pts


def cables():
    with open(os.path.join(OUT, "TD_Rim_Layout.json")) as f:
        lay = json.load(f)
    rng = random.Random(17)
    P = Part()
    crust, back = R.finished()[0].crust, []

    def rooted(pts, n):
        """What hangs out of the crust has to begin in it: where the hollow under the edge reaches up to its end, it goes on back into the ground."""
        s, more = pts[0], []
        while len(more) < 28 and s.z < float(crust.under(s.x, s.y)) + 0.10:
            s = s - n * 0.10 + Vector((0, 0, 0.008))
            more.append(s)
        back.append(len(more))
        return more[::-1] + pts
    lx, ly, lz, ux, uy, uz = lay["lamp"]
    base, up = Vector((lx, ly, lz)), Vector((ux, uy, uz))
    away = Vector((-ux, -uy, 0)).normalized()
    # the feed of the torn lamp: out of the broken ground 3 m behind, tight as a string, into the door of the column
    a = base + away * 3.1 + Vector((0, 0, -0.10))
    b = base + up * 0.42 - away * 0.09
    P.tube([a - Vector((0, 0, .3)) + away * .15, a] + [a.lerp(b, t) - Vector((0, 0, 0.05 * math.sin(math.pi * t))) for t in (0.1, .25, .4, .55, .7, .85, .97)] + [b], 0.013, "M_City_Rubber", 7)
    P.tube([a + Vector((.03, .02, -.3)), a + Vector((.03, .02, 0)), a.lerp(b, .35) + Vector((.02, .03, -.10)), a.lerp(b, .62) + Vector((.05, .02, -.02)), a.lerp(b, .7) + Vector((.12, .04, .1))], 0.006, "M_Rim_WireGreen", 5)
    lips = [q for q in lay["lips_m"] if not q[7]]
    # the services in the top metre, in their British colours: yellow gas, blue water, black electricity duct (the clay drains are
    # SM_Rim_DrainPipe). Each was laid in its own trench and snapped or pulled out where the ground went
    for i, (sx, sy, kind) in enumerate(((58.7, 11.4, "gas"), (67.3, 6.8, "water"), (91.4, 8.5, "gas"), (96.2, 13.2, "duct"), (55.4, 31.2, "water"), (54.4, 39.0, "duct"),
                                        (60.4, 50.6, "gas"), (103.2, 24.8, "water"), (107.6, 38.8, "duct"), (88.6, 54.4, "gas"), (70.6, 55.2, "water"))):
        q = min(lips, key=lambda e: math.hypot(e[0] - sx, e[1] - sy))
        L, n = Vector(q[:3]), Vector((q[3], q[4], 0))
        t = Vector((-n.y, n.x, 0))
        d = {"gas": 0.62, "water": 0.80, "duct": 0.48}[kind] + rng.uniform(-.05, .05)
        r, mat = {"gas": (0.045, "M_Rim_GasYellow"), "water": (0.0315, "M_Rim_WaterBlue"), "duct": (0.055, "M_City_Rubber")}[kind]
        f = (n + t * rng.uniform(-.45, .45)).normalized()
        out, dn = rng.uniform(.35, 1.5) if kind != "duct" else rng.uniform(.2, .7), rng.uniform(.05, .8) if kind == "water" else rng.uniform(.02, .3)
        s0 = L - f * 1.3 + Vector((0, 0, -d))
        pts = [s0, s0 + f * 1.0] + [s0 + f * (1.0 + (out + .3) * k / 7) + Vector((0, 0, -dn * (k / 7) ** 2)) + t * .05 * math.sin(k * .9) for k in range(1, 8)]
        P.tube(rooted(pts, f), r, mat, 14)
        e = (pts[-1] - pts[-2]).normalized()
        a = e.orthogonal().normalized()
        b = e.cross(a)
        P.poly([pts[-1] + e * .002 + (a * math.cos(math.tau * k / 14) + b * math.sin(math.tau * k / 14)) * r * .8 for k in range(14)], "M_City_SignalBody" if kind == "duct" else "M_City_Rubber")
        if kind == "duct":                                                    # the cable it carried
            c = pts[-1] - e * .3
            P.tube([c, c + e * .5] + [c + e * (.5 + .12 * k) + Vector((0, 0, -.16 * k ** 1.35)) for k in range(1, 9)], .016, "M_City_Rubber", 8)
    k = 0
    last = -9.0
    for x, y, z, nx, ny, reg, u, _ in sorted(lips, key=lambda q: q[6]):
        if u - last < rng.uniform(2.2, 7.5):
            continue
        last = u
        n, L = Vector((nx, ny, 0)), Vector((x, y, z))
        t = Vector((-ny, nx, 0))
        kind = rng.random()
        if kind < 0.45:                                                      # a run of cables torn out of the crust
            d = rng.uniform(0.45, 0.95)
            for i in range(rng.randint(1, 4)):
                s = L + t * rng.uniform(-.09, .09) - n * 0.7 + Vector((0, 0, -d + rng.uniform(-.03, .03)))
                long, r = rng.uniform(0.9, 4.2), rng.choice((0.007, 0.010, 0.014))
                out = rng.uniform(0.12, 0.35)
                pts = [s, s + n * 0.6, s + n * (0.75 + out * .6) + Vector((0, 0, -.04)), s + n * (0.85 + out) + Vector((0, 0, -.22))]
                e = pts[-1]
                m = max(3, int(long / 0.35))
                ph = rng.uniform(0, 9)
                for j in range(1, m + 1):
                    w = 0.05 * noise.noise((ph, j * .5, 1)) + 0.03 * j / m
                    pts.append(e + Vector((0, 0, -long * j / m)) + t * w * 2 - n * (0.10 * math.sin(j / m * 2.4) + 0.05 * noise.noise((ph, j * .6, 7))))
                P.tube(bent(rooted(pts, n), 2), r, "M_City_Rubber", 7)
            if rng.random() < 0.6:
                s = L - n * 0.7 + Vector((0, 0, -d))
                P.tube(rooted([s, s + n * rng.uniform(.75, 1.15) + Vector((0, 0, -.03))], n), 0.055, "M_City_Rubber", 12)
        elif kind < 0.75 and reg != 1:                                       # reinforcement of the concrete under the road
            for i in range(rng.randint(3, 7)):
                s = L + t * (0.2 * i - 0.5 + rng.uniform(-.02, .02)) - n * 0.4 + Vector((0, 0, -rng.uniform(0.19, 0.23)))
                o, dn = rng.uniform(.45, .85), rng.uniform(.05, .55)
                P.tube(bent(rooted([s, s + n * .36, s + n * (.36 + o * .5) + Vector((0, 0, -dn * .3)), s + n * (.36 + o * .8) + t * rng.uniform(-.08, .08) + Vector((0, 0, -dn))], n)), 0.0055, "M_HC_Rebar", 6)
        else:                                                                # roots and a strip of torn membrane
            for i in range(rng.randint(4, 9)):
                s = L + t * rng.uniform(-.55, .55) - n * 0.25 + Vector((0, 0, -rng.uniform(.10, .55)))
                long, r = rng.uniform(.35, 1.25), rng.uniform(.003, .012)
                way = root_way(s, n + t * rng.uniform(-.5, .5) + Vector((0, 0, rng.uniform(-.25, .15))), long + .25, rng)
                more = len(rooted([s], n)) - 1
                P.tube(rooted(way, n), lambda q, r=r, m=more / (more + len(way)): r * (1.0 if q < m else 1 - .82 * ((q - m) / (1 - m)) ** 1.3), "M_Rim_Root", 6)
                for _ in range(int(long * 5)):                               # what it fed by: finer ones all along it, torn short
                    j = rng.randint(6, len(way) - 2) if len(way) > 9 else len(way) - 2
                    e = (way[j + 1] - way[j]).normalized()
                    side = (e.orthogonal() * math.cos(k + j) + e.cross(e.orthogonal()) * math.sin(k + j) + e * .5).normalized()
                    fine = r * rng.uniform(.22, .45)
                    P.tube(root_way(way[j], side, rng.uniform(.06, .30), rng, .03, .16, .42), lambda q, r=fine: r * (1 - .7 * q), "M_Rim_Root", 4)
        k += 1
    print("cables: %d of %d go on farther back into the ground, by %.1f m at the most" % (sum(1 for q in back if q), len(back), 0.1 * max(back)))
    return P


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    rep = {}
    if "cables" in sys.argv:                # they alone, after td_rim_ground.py -- crust
        print("@@JSON@@" + json.dumps({"props": save(cables(), "SM_Rim_Cables")}))
        return
    if "chunks" in sys.argv:
        for nm, kind in zip("ABCDEF", ("road", "sub", "road", "conc", "brick", "soil")):
            rep["Chunk_" + nm] = save(chunk(kind, ord(nm)), "SM_Rim_Chunk_" + nm)
        print("@@JSON@@" + json.dumps({"props": rep}))
        return
    for i, (nm, ch) in enumerate((("A", 0), ("B", 2), ("C", 5))):
        rep["Kerb_" + nm] = save(kerb(0.9, 0.125, -0.15, 0.10, 0.022, ch, i + 1), "SM_Rim_Kerb_" + nm, [(-0.45, 0.45, 0.0, 0.125, -0.15, 0.10)])
        rep["KerbWide_" + nm] = save(kerb(0.9, 0.15, -0.13, 0.15, 0.014, ch + 1, i + 11), "SM_Rim_KerbWide_" + nm, [(-0.45, 0.45, 0.0, 0.15, -0.13, 0.15)])
    for nm, L, W, T, reg, sag, bars in (("A", 1.9, 1.5, .24, R.ROAD, .05, 7), ("B", 1.3, 1.9, .20, R.ROAD, .02, 8), ("C", 2.5, 1.7, .26, R.ROAD, .10, 8), ("D", 1.0, 1.1, .13, R.ROAD, .03, 0),
                                        ("E", 1.7, 1.75, .12, R.PATH, .01, 8), ("F", 0.95, 1.2, .11, R.PATH, 0.0, 5), ("G", 1.5, 1.9, .20, R.GRASS, .34, 0), ("H", 1.0, 1.3, .16, R.GRASS, .24, 0)):
        rep["Slab_" + nm] = save(plate(L, W, T, reg, sag, ord(nm) * 7, bars), "SM_Rim_Slab_" + nm, [(0.05, L * .92, -W * .43, W * .43, -T - sag * .5, 0.0)])
    for nm, kind in zip("ABCDEF", ("road", "sub", "road", "conc", "brick", "soil")):
        rep["Chunk_" + nm] = save(chunk(kind, ord(nm)), "SM_Rim_Chunk_" + nm)
    for i, nm in enumerate("ABC"):
        rep["Crumbs_" + nm] = save(crumbs(40 + i), "SM_Rim_Crumbs_" + nm)
    rep["Manhole"] = save(manhole(), "SM_Rim_Manhole", [(-0.42, 0.42, -0.42, 0.42, -1.0, 0.0)])
    rep["CoverRound"] = save(cover_round(), "SM_Rim_CoverRound")
    rep["CoverSquare"] = save(cover_square(), "SM_Rim_CoverSquare")
    rep["CoverDouble"] = save(cover_double(), "SM_Rim_CoverDouble")
    rep["Stopcock"] = save(stopcock("WATER"), "SM_Rim_Stopcock")
    rep["GasLid"] = save(stopcock("GAS"), "SM_Rim_StopcockGas")
    rep["LampFoot"] = save(lamp_foot(), "SM_Rim_LampFoot")
    rep["DrainPipe"] = save(drain(), "SM_Rim_DrainPipe")
    rep["Cables"] = save(cables(), "SM_Rim_Cables")
    # winding: every closed piece must have a positive volume
    bad = []
    for o in bpy.context.scene.objects:
        if o.name.startswith(("SM_Rim_Kerb", "SM_Rim_Slab", "SM_Rim_Chunk", "SM_Rim_Manhole", "SM_Rim_Drain")):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            v = bm.calc_volume(signed=True)
            if v <= 0:
                bad.append((o.name, round(v, 5)))
            bm.free()
    print("@@JSON@@" + json.dumps({"props": rep, "inside_out": bad}))


if __name__ == "__main__":
    main()
