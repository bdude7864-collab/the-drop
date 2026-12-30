"""THE DROP - what men had buried round the sinkhole, cut through by the collapse: a brick sewer that crossed the hole (two
ends, still trickling), a brick coal vault and a pair of cellar walls of the terrace that stood here before the flats, a
burst cast-iron water main, clay drains, a gas pipe, ducts with torn cables hanging down the wall, and tree roots.

    blender -b --factory-startup -P blender/td_hole_manmade.py -- export
    blender -b --factory-startup -P blender/td_hole_manmade.py -- render <name>     pictures with the wall, to review/q

Real sizes: bricks 215 x 102 x 65 mm with 10 mm joints; an egg-shaped sewer 0.90 x 1.35 m in two half-brick rings; the
main is 300 mm cast iron with lead-run spigot and socket joints; drains are 150 mm salt-glazed clay. Everything is fitted
to the wall that blender/td_hole_shape.py makes (positions SEWER, VAULT, CUT_WALLS, MAIN there), so run this again when
that changes. One material for all of it, M_Hole_Things (unreal/Python/td_ue_hole.py): vertex colour is the finished
colour (stored as its square root), alpha the roughness; UV1.x = rust, UV1.y = wet.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_hole_shape as S  # noqa: E402
import td_hole_walls as W  # noqa: E402

RNG = np.random.default_rng(1893)
BRICKS = [(0.235, 0.078, 0.046), (0.20, 0.064, 0.042), (0.265, 0.105, 0.058), (0.165, 0.068, 0.052), (0.215, 0.085, 0.052)]
MORTAR = (0.30, 0.275, 0.235)
EARTH = (0.070, 0.052, 0.036)


class Build:
    """Collects boxes, tubes and sheets with a colour, roughness, rust and wetness per piece."""
    def __init__(self, name):
        self.name, self.v, self.f, self.c, self.u, self.n = name, [], [], [], [], 0

    def add(self, verts, faces, col, rough=0.85, rust=0.0, wet=0.0):
        verts = np.asarray(verts, dtype=np.float32)
        self.v.append(verts)
        self.f.extend([tuple(i + self.n for i in f) for f in faces])
        self.n += len(verts)
        c = np.empty((len(verts), 4), dtype=np.float32)
        c[:, :3] = np.sqrt(np.clip(np.asarray(col, dtype=np.float32), 0, 1))
        c[:, 3] = rough
        self.c.append(c)
        u = np.empty((len(verts), 2), dtype=np.float32)
        u[:, 0], u[:, 1] = rust, wet
        self.u.append(u)

    def object(self, sharp=40.0):
        me = bpy.data.meshes.new(self.name)
        v, c, u = np.concatenate(self.v), np.concatenate(self.c), np.concatenate(self.u)
        me.from_pydata(v.tolist(), [], self.f)
        lv = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", lv)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
        for k, data in (("UV0", v[:, :2]), ("UV1", u)):
            me.uv_layers.new(name=k).uv.foreach_set("vector", data[lv].astype(np.float32).ravel())
        ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        ca.data.foreach_set("color", c[lv].ravel())
        me.set_sharp_from_angle(angle=math.radians(sharp))
        me.materials.append(bpy.data.materials.get("M_Hole_Things") or bpy.data.materials.new("M_Hole_Things"))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ pieces
def _chamfer_box():
    """A box with its edges broken: corners as (sign triple, which axis stands proud)."""
    s = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    vid = {}
    for i, c in enumerate(s):
        for ax in range(3):
            vid[(c, ax)] = 3 * i + ax
    faces = []
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        for sg in (-1, 1):
            ring = []
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]
                c[ax], c[a], c[b] = sg, p, q
                ring.append(vid[(tuple(c), ax)])
            faces.append(tuple(ring if sg > 0 else ring[::-1]))
    for ax in range(3):                                     # edges running along ax, between the faces of the other two
        a, b = (ax + 1) % 3, (ax + 2) % 3
        for p in (-1, 1):
            for q in (-1, 1):
                c0, c1 = [0, 0, 0], [0, 0, 0]
                c0[a] = c1[a] = p
                c0[b] = c1[b] = q
                c0[ax], c1[ax] = -1, 1
                c0, c1 = tuple(c0), tuple(c1)
                f = (vid[(c0, a)], vid[(c0, b)], vid[(c1, b)], vid[(c1, a)])
                faces.append(f if p * q > 0 else f[::-1])
    for c in s:
        f = (vid[(c, 0)], vid[(c, 1)], vid[(c, 2)])
        faces.append(f if c[0] * c[1] * c[2] > 0 else f[::-1])
    return s, faces


_CB = _chamfer_box()


def brick(b, o, ax, ay, az, l, w, h, col=None, rough=0.88, wet=0.0, loose=1.0, bev=0.005, rust=0.0):
    """A brick (or any hewn block) of l x w x h metres round the point o, axes ax, ay, az; loose: how badly it sits."""
    r = RNG
    j = 0.0025 * loose
    half = np.array([l, w, h]) * 0.5
    pts = np.empty((24, 3))
    for i, c in enumerate(_CB[0]):
        corner = np.array(c) * half + r.normal(0, j, 3)
        k = bev * r.uniform(0.5, 1.8)
        for a in range(3):
            p = corner.copy()
            for q in range(3):
                if q != a:
                    p[q] -= c[q] * k
            pts[3 * i + a] = p
    tilt = Matrix.Rotation(r.normal(0, 0.012 * loose), 3, "X") @ Matrix.Rotation(r.normal(0, 0.012 * loose), 3, "Z")
    pts = pts @ np.array(tilt).T
    M = np.array([ax, ay, az])
    if col is None:
        col = np.array(BRICKS[r.integers(len(BRICKS))]) * r.uniform(0.75, 1.2)
    b.add(np.asarray(o) + pts @ M, _CB[1], col, rough + r.uniform(-0.05, 0.05), rust, wet)


def tube(b, path, radii, n, col, rough=0.8, rust=0.0, wet=0.0, cap0=False, cap1=False, inward=False, ragged=0.0, colf=None):
    """A tube along a path of points. radii: one or one per point. ragged: how unevenly the far end breaks off (m)."""
    path = np.asarray(path, dtype=np.float64)
    m = len(path)
    radii = np.broadcast_to(np.asarray(radii, dtype=np.float64), (m,))
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    u = np.cross(t[0], (0, 0, 1.0) if abs(t[0][2]) < 0.9 else (1.0, 0, 0))
    u /= np.linalg.norm(u)
    rings = []
    for i in range(m):
        u = u - t[i] * np.dot(u, t[i])
        u /= np.linalg.norm(u) + 1e-12
        w = np.cross(t[i], u)
        a = np.arange(n) * S.TAU / n
        rings.append(path[i] + radii[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    if ragged:
        q, p = np.arange(n) * S.TAU / n, RNG.uniform(0, S.TAU, 3)            # brittle: a slanting break with a few steps in it
        cut = ragged * (0.42 + 0.30 * np.sin(q + p[0]) + 0.16 * np.sin(2 * q + p[1]) + 0.12 * np.sign(np.sin(3 * q + p[2])) + RNG.uniform(-0.05, 0.05, n))
        rings[-1] = rings[-1] - cut[:, None] * t[-1]
    v = np.concatenate(rings)
    f = []
    for i in range(m - 1):
        for k in range(n):
            q = (i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
            f.append(q[::-1] if inward else q)
    if cap0:
        f.append(tuple(range(n))[::-1])
    if cap1:
        f.append(tuple((m - 1) * n + k for k in range(n)))
    b.add(v, f, col, rough, rust, wet)


def pipe(b, path, r_out, wall, n, col, ragged, **kw):
    """A hollow pipe: outside, inside, and the broken rim between them."""
    path = np.asarray(path, dtype=np.float64)
    st = RNG.bit_generator.state
    tube(b, path, r_out, n, col, ragged=ragged, **kw)
    RNG.bit_generator.state = st                            # the inside breaks along the same line
    dark = np.asarray(col) * 0.55
    tube(b, path, r_out - wall, n, dark, inward=True, ragged=ragged, **kw)
    a, c = b.v[-2][-n:], b.v[-1][-n:]
    b.add(np.concatenate([a, c]), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], np.asarray(col) * 1.25, 0.9,
          kw.get("rust", 0) * 0.6, kw.get("wet", 0))


# ------------------------------------------------------------------ the wall we fit to
class Wall:
    def __init__(self):
        b = S.wall_band(*S.BANDS[0])
        self.phi, self.r, self.z = b["phi"], b["face"], b["z"]
        self.nc = self.phi.shape[1]

    def radius(self, deg, z, spread=0.0):
        """The wall's face (radius from the hole's middle) at a direction and a height z; spread: median over +- metres."""
        c = int(round(((math.radians(deg) + math.pi) % S.TAU) * S.R0 / (S.LA / self.nc)))
        k = int(spread / (S.LA / self.nc))
        out = []
        for i in range(c - k, c + k + 1, max(1, k // 4)):
            i %= self.nc
            out.append(np.interp(-np.asarray(z), -self.z[:, i], self.r[:, i]))
        return np.median(np.array(out), axis=0)


WALL = None


def frame_at(deg, z, spread=0.6):
    """Origin on the wall's face, and the axes out (into the hole), side (to the right, seen from the hole) and up."""
    th = math.radians(deg)
    d = np.array([math.cos(th), math.sin(th), 0.0])
    r = float(WALL.radius(deg, z, spread))
    o = np.array([S.HOLE_CX, S.HOLE_CY, 0.0]) + d * r + np.array([0, 0, z])
    return o, -d, np.array([-d[1], d[0], 0.0]), np.array([0, 0, 1.0])


# ------------------------------------------------------------------ sewer
def egg_ring(off, step):
    """Points round the egg-shaped sewer, off metres outside its inner face, about step apart: (y, z, ny, nz)."""
    w, h = S.SEWER["w"], S.SEWER["h"]
    t = np.linspace(0, 1, 1500)
    pts = []
    for k in t:                                             # up one side, over the crown, down the other
        z = -(h - w / 2) + k * h
        pts.append((float(S.egg_half(z, w, h)), z))
    pts = np.array(pts)
    loop = np.concatenate([pts, (pts * [-1, 1])[::-1]])
    d = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    loop = loop[np.concatenate([[True], d > 1e-6])]
    tg = np.roll(loop, -1, 0) - np.roll(loop, 1, 0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12
    nrm = np.stack([tg[:, 1], -tg[:, 0]], -1)
    # smooth the normals at the pointed ends
    for _ in range(40):
        nrm = (np.roll(nrm, 1, 0) + nrm * 2 + np.roll(nrm, -1, 0))
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    q = loop + nrm * off
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    n = int(round(s[-1] / step))
    at = (np.arange(n) + 0.5) * s[-1] / n
    out = np.stack([np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1]), np.interp(at, s, nrm[:, 0]), np.interp(at, s, nrm[:, 1])], -1)
    out[:, 2:] /= np.linalg.norm(out[:, 2:], axis=1, keepdims=True)
    return out


def sewer(b, deg, reach, flowing):
    """One cut end: two half-brick rings, their courses broken off unevenly, mortar behind, silt and water in the invert."""
    o, out, side, up = frame_at(deg, -S.SEWER["axis"], 0.9)
    far = S.SEWER["far"]
    for ring, off in enumerate((0.054, 0.168)):
        pts = egg_ring(off, 0.076)
        n = len(pts)
        edge = reach * (0.72 if ring else 1.0) + 0.28 * np.convolve(np.tile(RNG.normal(0, 1, n), 3), np.ones(5) / 5, "same")[n:2 * n]
        for k, (y, z, ny, nz) in enumerate(pts):
            nrm = side * ny + up * nz
            tan = np.cross(out, nrm)
            x = edge[k] - (0.112 if k % 2 else 0.0)
            low = z < -0.62
            first = True
            while x > -far:
                gone = first and RNG.random() < 0.35 or (x > -0.1 and RNG.random() < 0.06)
                if not gone:
                    slime = float(np.clip((-0.45 - z) / 0.3, 0, 1)) if not ring else 0.0
                    c = np.array(BRICKS[RNG.integers(5)]) * RNG.uniform(0.6, 1.05) * (1 - 0.6 * slime) + np.array([0.02, 0.022, 0.012]) * slime
                    c = c * (0.55 if not ring else 0.85)
                    p = o + out * (x - 0.107) + side * y + up * z
                    brick(b, p, out, tan, nrm, 0.213, 0.066, 0.102, c, 0.9 - 0.45 * slime, wet=0.9 * slime if flowing else 0.4 * slime,
                          loose=2.2 if x > -0.2 else 0.8)
                first = False
                x -= 0.225
            del low
    for off, r_in in ((0.012, True), (0.100, False), (0.210, False)):       # mortar: behind the brick faces, between and outside the rings
        pts = egg_ring(off if off else 0.012, 0.09)
        n = len(pts)
        e0 = min(0.05, reach - 0.35) if not r_in else reach - 0.33
        v = []
        for x in (e0, -far):
            for k, (y, z, ny, nz) in enumerate(pts):
                v.append(o + out * (x + (0.05 * math.sin(k * 1.7) if x == e0 else 0)) + side * y + up * z)
        f = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        f = [q[::-1] for q in f] if r_in else f
        b.add(np.array(v), f, np.array(MORTAR) * 0.55, 0.92)
    # the end of what you can see: a black wall
    pts = egg_ring(0.02, 0.15)
    b.add(np.array([o - out * (far - 0.05) + side * y + up * z for y, z, _, _ in pts]), [tuple(range(len(pts)))], (0.004, 0.004, 0.004), 1.0)
    # silt in the invert, and the water that still runs over it
    w, h = S.SEWER["w"], S.SEWER["h"]
    xs = np.linspace(reach - 0.06, -far + 0.06, 40)
    zs = -(h - w / 2) + 0.10
    rows = []
    for x in xs:
        hw = float(S.egg_half(zs + 0.02, w, h)) * 0.97
        rows.append([o + out * x + side * (hw * s) + up * (zs + 0.02 * s * s + 0.012 * math.sin(x * 7 + s * 2)) for s in (-1, -0.6, -0.2, 0.2, 0.6, 1)])
    v = np.array(rows).reshape(-1, 3)
    f = [(i * 6 + k, i * 6 + k + 1, (i + 1) * 6 + k + 1, (i + 1) * 6 + k) for i in range(len(xs) - 1) for k in range(5)]
    b.add(v, orient(v, f, up), (0.018, 0.016, 0.011), 0.14 if flowing else 0.6, wet=1.0 if flowing else 0.35)
    return o, out, side, up, zs


def orient(v, faces, toward):
    """Turns each face so that it looks toward a direction."""
    out = []
    for f in faces:
        n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        out.append(f if np.dot(n, toward) > 0 else f[::-1])
    return out


# ------------------------------------------------------------------ walls and vault
def wall_run(b, o, along, across, up, x0, x1, thick, z0, z1, ragged0=0.0, ragged1=0.0, white=False, face=0):
    """An English-bond wall from x0 to x1 along `along`, thick across (0.215 or 0.327), z0 to z1; ends broken unevenly.
    white: old limewash on the face on the side `face`."""
    zc, course = z0 + 0.0375, 0
    top_rag = RNG.normal(0, 0.05, 64)
    while zc < z1:
        a, e = x0 - ragged0 * RNG.uniform(-0.4, 1.0), x1 + ragged1 * RNG.uniform(-1.0, 0.6)
        if zc > z1 - 0.3 and RNG.random() < 0.35:
            a, e = a + abs(top_rag[course % 64]) * 4, e - abs(top_rag[(course + 7) % 64]) * 4
        if course % 2:                                      # stretchers, side by side
            rows = [(-(thick - 0.1025) / 2 + 0.1125 * k, 0.215, 0.1025) for k in range(int(round((thick + 0.01) / 0.1125)))]
        else:                                               # headers right through (and a stretcher behind on a thick wall)
            rows = [(-(thick - 0.215) / 2, 0.1025, 0.215)] + ([((thick - 0.1025) / 2, 0.215, 0.1025)] if thick > 0.3 else [])
        for y, l, w in rows:
            x = a + (0.0 if course % 2 else -0.056) + l / 2
            while x - l / 2 < e:
                c = np.array(BRICKS[RNG.integers(5)]) * RNG.uniform(0.7, 1.1)
                sooty = RNG.uniform(0.75, 1.0)
                if white and (y * face > thick / 2 - 0.2):
                    k = 0.0 if RNG.random() < 0.22 else RNG.uniform(0.35, 0.95)
                    c = c * (1 - k) + np.array([0.46, 0.44, 0.39]) * k * RNG.uniform(0.75, 1.0)
                if not (RNG.random() < 0.02):
                    brick(b, o + along * x + across * y + up * zc, along, across, up, l - 0.002, w, 0.065, c * sooty, loose=1.0)
                x += l + 0.010
        zc += 0.075
        course += 1
    brick(b, o + along * (x0 + x1) / 2 + up * (z0 + z1) / 2, along, across, up, x1 - x0 - 0.12, thick - 0.016, z1 - z0 - 0.05, np.array(MORTAR) * 0.8,
          0.95, loose=0, bev=0.004)


def vault(b):
    """The coal vault: side walls, a segmental arch of two rings, flags, a back wall with a bricked-up door, coal and rubble."""
    q = S.VAULT
    o, out, side, up = frame_at(q["dir"], -q["floor"] + 1.0, 1.2)
    o = o + up * (-1.0)                                     # the floor's level, in the middle of the span
    hw, far = q["w"] / 2, q["far"]
    for s in (-1, 1):
        wall_run(b, o + side * s * (hw + 0.1075), out, side, up, -far, 0.10, 0.215, -0.15, q["spring"], ragged1=0.22, white=True, face=-s)
    # the arch
    n = 0
    R = (hw ** 2 + q["rise"] ** 2) / (2 * q["rise"])
    zc = q["spring"] + q["rise"] - R
    amax = math.asin(min(1.0, hw / R))
    for ring in range(2):
        r = R + 0.054 + 0.114 * ring
        m = int(round(2 * amax * r / 0.076))
        cut = 0.12 + 0.30 * np.convolve(RNG.normal(0, 1, m + 8), np.ones(7) / 7, "same")[:m] - 0.16 * ring
        for k in range(m):
            a = -amax + (k + 0.5) * 2 * amax / m
            nrm = side * math.sin(a) + up * math.cos(a)
            tan = np.cross(out, nrm)
            x = cut[k] - (0.112 if k % 2 else 0.0)
            first = True
            while x > -far:
                if not (first and RNG.random() < 0.3):
                    c = np.array(BRICKS[RNG.integers(5)]) * RNG.uniform(0.65, 1.05)
                    if ring == 0 and RNG.random() < 0.75:
                        w = RNG.uniform(0.2, 0.85)
                        c = c * (1 - w) + np.array([0.42, 0.40, 0.35]) * w
                    brick(b, o + out * (x - 0.107) + up * zc + nrm * r, out, tan, nrm, 0.213, 0.066, 0.102, c, loose=2.0 if x > -0.2 else 0.8)
                    n += 1
                first = False
                x -= 0.225
    for r, inward in ((R + 0.012, True), (R + 0.225, False)):
        aa = np.linspace(-amax, amax, 40)
        v = np.array([o + out * x + up * zc + (side * math.sin(a) + up * math.cos(a)) * r for x in (-0.16, -far) for a in aa])
        f = [(k, k + 1, 40 + k + 1, 40 + k) for k in range(39)]
        mid = o + up * (zc)
        f = [g if (np.dot(np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]), v[g[0]] - mid) > 0) != inward else g[::-1] for g in f]
        b.add(v, f, np.array(MORTAR) * 0.7, 0.95)
    # back wall with a door bricked up in a different brick
    bo = o - out * far
    wall_run(b, bo, side, out, up, -hw - 0.2, -0.62, 0.215, -0.15, q["spring"] + q["rise"] + 0.1, white=True, face=1)
    wall_run(b, bo, side, out, up, 0.40, hw + 0.2, 0.215, -0.15, q["spring"] + q["rise"] + 0.1, white=True, face=1)
    wall_run(b, bo - out * 0.06, side, out, up, -0.60, 0.38, 0.215, -0.15, q["spring"] + q["rise"] + 0.1)
    # flags
    x = 0.42
    while x > -far:
        d = RNG.uniform(0.45, 0.75)
        y = -hw
        while y < hw:
            w = min(RNG.uniform(0.45, 0.9), hw - y + 0.02)
            if not (x > 0.1 and RNG.random() < 0.6):
                brick(b, o + out * (x - d / 2) + side * (y + w / 2) + up * (-0.04 + RNG.normal(0, 0.006)), out, side, up, d - 0.014, w - 0.014, 0.075,
                      np.array([0.155, 0.145, 0.125]) * RNG.uniform(0.7, 1.1), 0.8, loose=1.5, bev=0.008)
            y += w
        x -= d
    # coal in a corner, rubble fallen from the edge
    for _ in range(520):
        r = abs(RNG.normal(0, 0.55))
        a = RNG.uniform(0, math.pi / 2)
        h = max(0.0, 0.62 - 0.62 * r / 1.25)
        p = o - out * (far - 0.15 - r * math.cos(a)) + side * (hw - 0.12 - r * math.sin(a)) + up * (h * RNG.uniform(0.55, 1.0) + 0.02)
        ax = rand_frame()
        z = RNG.uniform(0.03, 0.12)
        brick(b, p, ax[0], ax[1], ax[2], z * 1.3, z, z * 0.9, np.array([0.012, 0.012, 0.013]) * RNG.uniform(0.7, 1.6), 0.38, loose=4, bev=z * 0.16)
    for _ in range(70):
        ax = rand_frame()
        half = RNG.random() < 0.6
        p = o + out * RNG.uniform(-1.6, 0.25) + side * RNG.uniform(-hw + 0.1, hw - 0.1) + up * RNG.uniform(0.02, 0.06)
        flat = [ax[0] - up * np.dot(ax[0], up) * 0.85, None, None]
        flat[0] /= np.linalg.norm(flat[0])
        flat[1] = np.cross(up, flat[0])
        flat[1] /= np.linalg.norm(flat[1])
        brick(b, p, flat[0], flat[1], np.cross(flat[0], flat[1]), 0.11 if half else 0.213, 0.102, 0.065, None, loose=3)
    return n


def rand_frame():
    m = Matrix.Rotation(RNG.uniform(0, S.TAU), 3, Vector(RNG.normal(0, 1, 3)).normalized())
    return np.array(m)


def cut_walls(b):
    """Two cellar walls of the old terrace in section, the floor between them, and a stub of joist or two."""
    q = S.CUT_WALLS
    o, out, side, up = frame_at(q["dir"], -2.6, 1.5)
    r0 = float(np.linalg.norm((o - np.array([S.HOLE_CX, S.HOLE_CY, 0]))[:2]))
    for s, t in ((-1, 0.327), (1, 0.215)):
        d2 = q["dir"] + math.degrees(s * q["gap"] / 2 / r0)
        o2, out2, side2, _ = frame_at(d2, -2.9, 0.5)
        o2 = o2 * [1, 1, 0]
        top = -q["top"] - (0.0 if s < 0 else 0.55)
        wall_run(b, o2, out2, side2, up, -1.1, 0.34 if s < 0 else 0.22, t, -q["floor"] - 0.25, top, ragged1=0.24, white=True, face=-s)
        for k in range(3):                                  # footing courses step out
            brick(b, o2 + out2 * (-0.45) + up * (-q["floor"] - 0.29 - 0.075 * k), out2, side2, up, 1.2 - 0.12 * k, t + 0.11 * (k + 1), 0.07,
                  np.array(BRICKS[1]) * 0.8, loose=2)
    y = -q["gap"] / 2 + 0.2
    while y < q["gap"] / 2 - 0.15:
        w = RNG.uniform(0.5, 0.85)
        th = math.radians(q["dir"]) + (y + w / 2) / r0
        rr = float(WALL.radius(math.degrees(th), -q["floor"], 0.2))
        d = -np.array([math.cos(th), math.sin(th), 0.0])
        p = np.array([S.HOLE_CX, S.HOLE_CY, -q["floor"]]) - d * rr
        reach = RNG.uniform(0.0, 0.45)
        brick(b, p + d * (reach - 0.5), d, np.array([-d[1], d[0], 0]), up, 1.0, w - 0.015, 0.07, np.array([0.15, 0.14, 0.12]) * RNG.uniform(0.75, 1.1), 0.82, loose=2, bev=0.008)
        y += w


# ------------------------------------------------------------------ iron, clay, cables, roots
IRON, RUSTY = (0.055, 0.032, 0.022), (0.105, 0.045, 0.018)


def main_pipe(b):
    r, z = S.MAIN["r"], -S.MAIN["axis"]
    for deg, reach, rag in ((S.MAIN["dirs"][0], 1.45, 0.34), (S.MAIN["dirs"][1], 0.75, 0.16)):
        o, out, side, up = frame_at(deg, z, 0.4)
        droop = 0.05 if reach > 1 else 0.02
        xs = np.linspace(-1.6, reach, 14)
        path = [o + out * x - up * droop * max(0.0, x + 0.4) ** 2 for x in xs]
        pipe(b, path, r, 0.018, 40, IRON, rag, rough=0.72, rust=0.85, wet=0.25)
        # a spigot and socket joint, run with lead
        j = reach - 0.95 if reach > 1 else -0.05
        for x, rr, l, c, q in ((j, r + 0.040, 0.13, IRON, 0.8), (j + 0.075, r + 0.052, 0.035, IRON, 0.8), (j + 0.10, r + 0.030, 0.02, (0.20, 0.20, 0.21), 0.0)):
            pp = [o + out * (x + l * s) - up * droop * max(0.0, x + l * s + 0.4) ** 2 for s in (-0.5, -0.35, 0.35, 0.5)]
            tube(b, pp, [rr * 0.93, rr, rr, rr * 0.95], 40, c, 0.7, q, cap0=True, cap1=True)
    # the gas pipe: steel, wrapped, bent down where the ground let go
    for deg, z, l in ((-35.0, -1.95, 1.1), (143.0, -2.0, 0.7)):
        o, out, side, up = frame_at(deg, z, 0.3)
        path = [o + out * (-1.2 + 0.1 * k) for k in range(12)]
        p, d = path[-1], out.copy()
        for k in range(int(l / 0.06)):
            d = d - up * 0.045 + side * 0.012
            d = d / np.linalg.norm(d)
            p = p + d * 0.06
            path.append(p)
        pipe(b, path, 0.057, 0.005, 20, (0.030, 0.028, 0.026), 0.05, rough=0.6, rust=0.45)


def drains(b):
    for deg, z, reach in ((-146.0, -2.55, 0.42), (-60.0, -2.9, 0.30), (32.0, -2.35, 0.55), (84.0, -2.75, 0.25), (126.0, -3.1, 0.46), (-20.0, -3.3, 0.35)):
        o, out, side, up = frame_at(deg, z, 0.3)
        glaze = np.array([0.115, 0.050, 0.022]) * RNG.uniform(0.8, 1.2)
        tilt = up * 0.03
        path = [o + (out + tilt) * x for x in np.linspace(-0.8, reach, 9)]
        pipe(b, path, 0.092, 0.016, 28, glaze, 0.12, rough=0.28, wet=0.15)
        x = reach - RNG.uniform(0.28, 0.4)
        for w, rr in ((0.07, 0.122),):
            pp = [o + (out + tilt) * (x + w * s) for s in (-0.6, -0.4, 0.5, 0.52)]
            tube(b, pp, [0.093, rr, rr, 0.10], 28, glaze * 0.9, 0.3, wet=0.1, cap1=True)
        tube(b, [o - out * 0.55, o - out * 0.56], [0.076, 0.01], 20, (0.02, 0.015, 0.01), 1.0)


def hang(o, out, side, length, stiff, drift, clear=0.07):
    """A cable's path: out of its duct, over, and down in front of the wall, never inside it."""
    p, d = np.array(o, dtype=np.float64), np.array(out, dtype=np.float64)
    down = np.array([0, 0, -1.0])
    path, step, s = [p - out * 0.5, p - out * 0.2], 0.05, 0.0
    ph = RNG.uniform(0, S.TAU)
    c = np.array([S.HOLE_CX, S.HOLE_CY])
    while s < length:
        d = d + (down - d) * step / stiff + side * drift * math.sin(s * 1.7 + ph) * step
        d /= np.linalg.norm(d)
        p = p + d * step
        v = p[:2] - c
        r = float(np.hypot(*v))
        lim = float(WALL.radius(math.degrees(math.atan2(v[1], v[0])), p[2])) - clear
        if r > lim and s > 0.35:
            p[:2] = c + v * lim / r
        path.append(p.copy())
        s += step
    k = np.array(path)
    for _ in range(3):
        k[2:-1] = (k[1:-2] + 2 * k[2:-1] + k[3:]) / 4
    return k


def ducts(b, cb):
    for deg, z, rows in ((-49.0, -2.05, 2), (117.0, -2.0, 2), (-158.0, -2.25, 1)):
        o, out, side, up = frame_at(deg, z, 0.4)
        for i in range(2):
            for j in range(rows):
                p = o + side * (0.125 * (i - 0.5)) + up * (0.125 * j)
                reach = RNG.uniform(0.10, 0.45)
                pipe(b, [p + out * x for x in np.linspace(-1.0, reach, 6)], 0.055, 0.006, 20, (0.10, 0.045, 0.028) if rows == 2 else (0.05, 0.05, 0.052), 0.07,
                     rough=0.55, rust=0.0)
                tube(b, [p - out * 0.35, p - out * 0.36], [0.05, 0.005], 12, (0.01, 0.01, 0.01), 1.0)
                if RNG.random() < 0.85:
                    for _ in range(RNG.integers(1, 3)):
                        r = float(RNG.choice([0.011, 0.016, 0.024, 0.031]))
                        q = p + side * RNG.normal(0, 0.012) - up * (0.05 - r)
                        L = float(RNG.uniform(1.2, 7.5))
                        path = hang(q + out * reach, out, side, L, 0.16 + 9 * r, 0.10)
                        col = [(0.012, 0.012, 0.013), (0.035, 0.035, 0.037), (0.055, 0.045, 0.035), (0.10, 0.10, 0.105)][RNG.integers(4)]
                        tube(cb, path, r, 10, col, 0.55, rust=0.3 if r > 0.02 else 0.0)
                        end = path[-1]
                        for _ in range(4 if r > 0.014 else 3):                       # the cores, splayed where it tore
                            d = np.array([0, 0, -1.0]) + RNG.normal(0, 0.55, 3)
                            d /= np.linalg.norm(d)
                            pts = [end - np.array([0, 0, -0.02]) * 0, end + d * 0.05, end + d * RNG.uniform(0.09, 0.2) + RNG.normal(0, 0.012, 3)]
                            tube(cb, pts, [r * 0.36, r * 0.34, r * 0.16], 6, [(0.20, 0.075, 0.03), (0.16, 0.02, 0.015), (0.02, 0.03, 0.10), (0.02, 0.02, 0.02)][RNG.integers(4)], 0.5)


def roots(b):
    for _ in range(34):                                     # clumps where the trees of the estate stood close
        deg = RNG.uniform(-180, 180)
        if -112 < deg < -66:
            continue
        for _ in range(RNG.integers(3, 12)):
            dd = deg + RNG.normal(0, 1.3)
            z = -RNG.uniform(1.5, 3.2)
            o, out, side, up = frame_at(dd, z, 0.1)
            r = float(RNG.choice([0.003, 0.005, 0.008, 0.014], p=[0.4, 0.35, 0.18, 0.07]))
            path = hang(o - out * 0.05, out * RNG.uniform(0.4, 1.0) + side * RNG.normal(0, 0.5), side, float(RNG.uniform(0.25, 1.5)) * (0.7 + 60 * r), 0.25, 1.3, 0.02)
            path[2:] += np.cumsum(RNG.normal(0, 0.0035, (len(path) - 2, 3)), axis=0)
            m = len(path)
            tube(b, path, r * np.linspace(1.0, 0.25, m), 6 if r > 0.004 else 4, np.array([0.085, 0.058, 0.036]) * RNG.uniform(0.6, 1.4), 0.9)


def falls(ends):
    """Thin water: strips that run from a broken end down the wall. Own mesh and material (M_Hole_Trickle); UV0 = across (and 2 more for each next strip), metres down."""
    vs, fs, uv = [], [], []
    for strip, (o, out, side, up, z0, wide, length, x0) in enumerate(ends):
        p = o + out * x0 + up * z0
        path = hang(p, out * 0.6, side, length, 0.10, 0.05, 0.035)[2:]
        n0 = len(vs)
        s = 0.0
        for i, q in enumerate(path):
            if i:
                s += float(np.linalg.norm(path[i] - path[i - 1]))
            w = wide * (1.0 + 0.10 * s) * 0.5
            for k in (-1, -0.33, 0.33, 1):
                vs.append(q + side * w * k - out * 0.03 * k * k)
                uv.append((0.5 + 0.5 * k + 2.0 * strip, s))
        for i in range(len(path) - 1):
            for k in range(3):
                a = n0 + i * 4 + k
                fs.append((a, a + 1, a + 5, a + 4))
    me = bpy.data.meshes.new("SM_Hole_Man_Water")
    v = np.array(vs)
    c = np.array([S.HOLE_CX, S.HOLE_CY, 0])
    fs = [f if np.dot(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])[:2], (c - v[f[0]])[:2]) > 0 else f[::-1] for f in fs]
    me.from_pydata(v.tolist(), [], fs)
    lv = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    me.uv_layers.new(name="UV0").uv.foreach_set("vector", np.array(uv, dtype=np.float32)[lv].ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.materials.append(bpy.data.materials.new("M_Hole_Trickle"))
    ob = bpy.data.objects.new("SM_Hole_Man_Water", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build():
    global WALL
    WALL = Wall()
    sw, br, ir, cb, rt = (Build("SM_Hole_Man_" + n) for n in ("Sewer", "Cellars", "Pipes", "Cables", "Roots"))
    ends = []
    for deg, reach, runs in ((S.SEWER["dirs"][0], 0.62, True), (S.SEWER["dirs"][1], 0.34, False)):
        o, out, side, up, zs = sewer(sw, deg, reach, runs)
        ends.append((o, out, side, up, zs + 0.03, 0.26 if runs else 0.07, 7.0 if runs else 2.5, reach - 0.08))
    vault(br)
    cut_walls(br)
    main_pipe(ir)
    drains(ir)
    ducts(ir, cb)
    roots(rt)
    for deg, reach, w, l in ((S.MAIN["dirs"][0], 1.36, 0.16, 8.0), (S.MAIN["dirs"][1], 0.70, 0.05, 4.0)):
        o, out, side, up = frame_at(deg, -S.MAIN["axis"], 0.4)
        ends.append((o, out, side, up, -S.MAIN["r"] + 0.02 - 0.05, w, l, reach - 0.12))
    obs = [b.object() for b in (sw, br, ir, cb, rt)]
    obs.append(falls(ends))
    return obs


def review_materials():
    W.review_material()
    m = bpy.data.materials["M_Hole_Things"]
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    g = nt.nodes.new("ShaderNodeGamma")
    g.inputs[1].default_value = 2.0
    nt.links.new(vc.outputs[0], g.inputs[0])
    nt.links.new(g.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(vc.outputs[1], bsdf.inputs["Roughness"])


def render(name):
    obs = build()
    bs = [S.wall_band(*S.BANDS[0])]
    P, col, uvs = W.band_arrays(bs[0])
    nr, nc = bs[0]["x"].shape
    tris, qc = W.grid_faces(P, nr, nc, True)
    W.tile("TMP_wall", P, tris, W.corner_normals(P, tris), col, uvs, qc == nc - 1)
    review_materials()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type != "CPU"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "GPU", 48, True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.68, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.angle = math.radians(75)
    lamp = bpy.data.objects.new("L", bpy.data.lights.new("L", "POINT"))
    lamp.data.energy, lamp.data.shadow_soft_size = 260, 0.4
    sc.collection.objects.link(lamp)
    files = []
    views = [(S.SEWER["dirs"][0], -4.2, 3.2, 0.7), (S.VAULT["dir"], -3.4, 4.2, -0.9), (S.CUT_WALLS["dir"], -2.7, 5.0, 0.8), (S.MAIN["dirs"][0], -2.2, 3.2, 1.2),
             (-49.0, -3.6, 4.0, 0.9), (126.0, -2.8, 2.0, 0.6)]
    for i, (deg, z, back, sl) in enumerate(views):
        o, out, side, up = frame_at(deg, z, 0.8)
        eye = o + out * back + side * sl * 1.4 + up * 0.35
        cam.location = Vector(eye)
        cam.rotation_euler = (Vector(o + out * 0.2) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        lamp.location = Vector(eye + side * 0.8 + up * 0.6)
        sc.render.filepath = os.path.join(W.BASE, "review", "q", "%s_%d.png" % (name, i))
        bpy.ops.render.render(write_still=True)
        files.append(sc.render.filepath)
    return {"files": files, "tris": {o.name: len(o.data.polygons) for o in obs}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    t = time.time()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    os.makedirs(W.OUT, exist_ok=True)
    if args and args[0] == "render":
        r = render(args[1] if len(args) > 1 else "hole_m")
    else:
        r = {o.name: [len(o.data.polygons), W.export(o)] for o in build()}
        W.hand_over()
        os.rmdir(W.NEW)
    r["seconds"] = round(time.time() - t, 1)
    print("@@JSON@@" + json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
