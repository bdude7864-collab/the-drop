"""THE DROP - the fallen rock in the sinkhole: broken limestone blocks and slabs, patches of small rubble and of bricks, and
where they lie: on the cone and the skirt of the floor, on every ledge wide enough to hold a stone, and on the shelf where
the soil meets the rock.

    blender -b --factory-startup -P blender/td_hole_rocks.py -- export        meshes and positions, to export/hole
    blender -b --factory-startup -P blender/td_hole_rocks.py -- place         positions alone (after the wall changed)
    blender -b --factory-startup -P blender/td_hole_rocks.py -- render <name> pictures of the meshes, to review/q
    blender -b --factory-startup -P blender/td_hole_rocks.py -- floor <name>  pictures of the floor with its stones (or: soil)

SM_Hole_Rock_*.fbx are about a metre across (scaled when placed), ground material M_Hole_Ground, bricks M_Hole_Things.
Bricks and cobbles stand half buried out of the soil's face as well.
TD_Hole_Rocks.json: "batches" for unreal/Python/td_ue_hole.py (Unreal cm; roll, pitch, yaw; scale) and "big", the blocks over
1.2 m on the floor as [x, y, z, radius] in Blender metres, for whoever puts wreckage between them.
"""
import json
import math
import os
import sys
import time

import bpy
import bmesh  # noqa: I001 (after bpy, so the bpy module works outside Blender too)
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_hole_manmade as M  # noqa: E402
import td_hole_shape as S  # noqa: E402
import td_hole_walls as W  # noqa: E402

KINDS = {   # name: (x, y, z in m, corners cut, voxel, seed)
    "BlockA": (1.0, 0.82, 0.62, 5, 0.026, 1), "BlockB": (1.0, 0.70, 0.78, 6, 0.026, 2), "BlockC": (0.95, 0.90, 0.50, 7, 0.026, 3),
    "SlabA": (1.0, 0.78, 0.24, 5, 0.022, 4), "SlabB": (1.0, 0.62, 0.17, 6, 0.020, 5), "ShardA": (1.0, 0.50, 0.40, 9, 0.022, 6),
    "ShardB": (0.9, 0.62, 0.55, 11, 0.024, 7)}


def attributes(ob, kind=4.0, cav=None, wet=0.12, soiled=0.42):
    """The masks that M_Hole_Ground reads. soiled: how much earth clings to it."""
    me = ob.data
    n = len(me.vertices)
    lv = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    col = np.zeros((n, 4), dtype=np.float32)
    col[:, 0] = 0.6 if cav is None else cav
    col[:, 1] = wet
    k = np.full((n, 2), 0.0, dtype=np.float32)
    k[:, 0], k[:, 1] = kind, 0.5
    dirt = np.zeros((n, 2), dtype=np.float32)
    dirt[:, 1] = soiled
    for name, d in (("UV0", co[:, :2]), ("UV1", k), ("UV2", dirt)):
        me.uv_layers.new(name=name).uv.foreach_set("vector", d[lv].ravel())
    ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    ca.data.foreach_set("color", col[lv].ravel())


def rock_mesh(size, cuts, voxel, seed):
    """A block of bedded limestone: flat above and below, broken round the sides, corners off, its faces hackly."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    for k in range(4 + cuts):
        if k < 4:                                           # the joint faces lean a little
            a = k * math.pi / 2 + rng.normal(0, 0.16)
            n = Vector((math.cos(a), math.sin(a), rng.normal(0, 0.16))).normalized()
            d = 0.5 * (abs(n.x) * size[0] + abs(n.y) * size[1]) * rng.uniform(0.84, 0.97)
        else:
            n = Vector(rng.normal(0, 1, 3) * np.array([1, 1, 0.75])).normalized()
            d = 0.5 * (abs(n.x) * size[0] + abs(n.y) * size[1] + abs(n.z) * size[2]) * rng.uniform(0.60, 0.86)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * d, plane_no=n, clear_outer=True)
        e = [x for x in r["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
        if e:
            bmesh.ops.contextual_create(bm, geom=e)
    me = bpy.data.meshes.new("TMP")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("TMP", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size, m.adaptivity = "VOXEL", voxel, 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    out.update()
    nv = len(out.vertices)
    co, no = np.empty(nv * 3, dtype=np.float32), np.empty(nv * 3, dtype=np.float32)
    out.vertices.foreach_get("co", co)
    out.vertices.foreach_get("normal", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3)
    off = Vector(rng.uniform(-50, 50, 3))
    d = np.empty(nv, dtype=np.float32)
    for i in range(nv):
        p = Vector(co[i]) + off
        c1, p1 = noise.voronoi(p * 3.1, distance_metric="DISTANCE", exponent=2.5)
        c2, _ = noise.voronoi(p * 9.0, distance_metric="DISTANCE", exponent=2.5)
        cell = noise.cell(p1[0] * 7.0)
        bed = noise.noise(Vector((p.x * 0.6, p.y * 0.6, p.z * 11.0)))
        d[i] = (0.009 * (cell - 0.5) + 0.020 * (c1[1] - c1[0]) + 0.006 * (c2[1] - c2[0]) + 0.012 * bed * (1 - abs(no[i, 2]))
                + 0.010 * noise.fractal(p * 4.0, 1.0, 2.0, 4))
    co = co + no * d[:, None]
    out.vertices.foreach_set("co", co.ravel())
    out.update()
    return out, d


def make_rock(name):
    x, y, z, cuts, vox, seed = KINDS[name]
    me, d = rock_mesh((x, y, z), cuts, vox, seed)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.name = "SM_Hole_Rock_" + name
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    attributes(ob, 4.0, np.clip(0.62 + (d - d.mean()) / 0.05, 0.15, 1.0))
    me.set_sharp_from_angle(angle=math.radians(38))
    me.materials.append(bpy.data.materials.get(W.MAT) or bpy.data.materials.new(W.MAT))
    return ob


def make_pile(name, seed, bricks=False):
    """A patch about 1.6 m across of small stuff that lies together: 60 to 90 pieces, sunk a little."""
    rng = np.random.default_rng(seed)
    if bricks:
        M.RNG = rng
        b = M.Build("SM_Hole_Rock_" + name)
        up = np.array([0, 0, 1.0])
        for k in range(64):
            r = 0.85 * math.sqrt(rng.random())
            a = rng.uniform(0, S.TAU)
            f = M.rand_frame()
            x = f[0] - up * np.dot(f[0], up) * rng.uniform(0.4, 1.0)
            x /= np.linalg.norm(x)
            y = np.cross(up + rng.normal(0, 0.35, 3), x)
            y /= np.linalg.norm(y)
            z = np.cross(x, y)
            h = 0.14 * (1 - r / 0.9) * rng.random() + 0.012
            l = rng.choice([0.213, 0.16, 0.11, 0.07])
            c = np.array(M.BRICKS[rng.integers(5)]) * rng.uniform(0.55, 0.95)
            if rng.random() < 0.3:
                c = c * 0.5 + np.array(M.MORTAR) * 0.4
            if rng.random() < 0.18:                         # a lump of mortar or concrete among them
                c, l = np.array([0.21, 0.20, 0.18]) * rng.uniform(0.7, 1.1), 0.12
            M.brick(b, np.array([r * math.cos(a), r * math.sin(a), h]), x, y, z, l, 0.102, 0.065, c, 0.92, loose=2.4, bev=0.007)
        ob = b.object()
        return ob
    bm = bmesh.new()
    for k in range(95):
        r = 0.95 * math.sqrt(rng.random())
        a = rng.uniform(0, S.TAU)
        s = float(np.clip(rng.lognormal(math.log(0.085), 0.5), 0.03, 0.26))
        pts = rng.normal(0, 1, (11, 3))
        pts = pts / np.linalg.norm(pts, axis=1, keepdims=True) * rng.uniform(0.75, 1.0, (11, 1)) * np.array([1.0, rng.uniform(0.6, 0.95), rng.uniform(0.35, 0.8)]) * s
        q = np.array(Matrix.Rotation(rng.uniform(0, S.TAU), 3, "Z") @ Matrix.Rotation(rng.normal(0, 0.4), 3, "X"))
        pts = pts @ q.T + np.array([r * math.cos(a), r * math.sin(a), s * 0.2 + 0.10 * (1 - r) * rng.random()])
        vs = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs)
        junk = [v for v in res["geom_interior"] if isinstance(v, bmesh.types.BMVert)] + [v for v in res["geom_unused"] if isinstance(v, bmesh.types.BMVert)]
        if junk:
            bmesh.ops.delete(bm, geom=list(set(junk)), context="VERTS")
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_Hole_Rock_" + name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    z = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", z)
    attributes(ob, 4.0, np.clip(0.30 + z.reshape(-1, 3)[:, 2] * 3.0, 0.15, 0.7), 0.2, 0.62)
    me.set_sharp_from_angle(angle=math.radians(30))
    me.materials.append(bpy.data.materials.get(W.MAT) or bpy.data.materials.new(W.MAT))
    return ob


def make_cobble(name, size, seed):
    """A river cobble: a worn oval with one or two flatter sides."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
    off = Vector(rng.uniform(-40, 40, 3))
    cut = [(Vector(rng.normal(0, 1, 3)).normalized(), rng.uniform(0.34, 0.44)) for _ in range(3)]
    for v in bm.verts:
        p = v.co.copy()
        for n, d in cut:
            q = p.dot(n)
            if q > d:
                p -= n * (q - d) * 0.75
        p *= 1.0 + 0.16 * noise.noise(v.co * 2.2 + off) + 0.03 * noise.noise(v.co * 7.0 + off)
        v.co = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
    me = bpy.data.meshes.new("SM_Hole_Rock_" + name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    attributes(ob, 4.0, soiled=0.7)
    me.materials.append(bpy.data.materials.get(W.MAT) or bpy.data.materials.new(W.MAT))
    return ob


def make_brick(name, length, seed):
    """One old brick (or the end of one), its broken end rough."""
    M.RNG = np.random.default_rng(seed)
    b = M.Build("SM_Hole_Rock_" + name)
    e = np.eye(3)
    M.brick(b, np.zeros(3), e[0], e[1], e[2], length, 0.102, 0.065, np.array(M.BRICKS[seed % 5]) * 0.8, 0.9, loose=1.8, bev=0.007)
    return b.object()


# ------------------------------------------------------------------ where they lie
def rotator(R):
    """Unreal roll, pitch, yaw (degrees) of a Blender-space rotation matrix, for a mesh whose Y the FBX import mirrored."""
    k = np.diag([1.0, -1.0, 1.0])
    U = k @ R @ k
    X, Y, Z = U[:, 0], U[:, 1], U[:, 2]
    return (math.degrees(math.atan2(-Y[2], Z[2])), math.degrees(math.atan2(X[2], math.hypot(X[0], X[1]))), math.degrees(math.atan2(X[1], X[0])))


def lying(rng, n, tilt):
    """A rotation: any way round, lying on a slope with normal n, tilted by about `tilt` radians."""
    n = np.asarray(n, dtype=float)
    n = n + rng.normal(0, tilt, 3)
    n /= np.linalg.norm(n)
    a = rng.uniform(0, S.TAU)
    x = np.array([math.cos(a), math.sin(a), 0.0])
    x -= n * np.dot(x, n)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(n, x), n], axis=1)


class Lay:
    def __init__(self):
        self.items = {}

    def add(self, mesh, p, R, s):
        r = rotator(R)
        self.items.setdefault(mesh, []).append([round(p[0] * 100, 1), round(-p[1] * 100, 1), round(p[2] * 100, 1), round(r[0], 1), round(r[1], 1),
                                                round(r[2], 1), round(s[0], 3), round(s[1], 3), round(s[2], 3)])


def stuck(rng, lay, b):
    """What stands out of the soil's face, half buried: bricks and stones in the made ground, cobbles in the gravel."""
    nr, nc = b["R"].shape
    L, hole, zn = b["L"], b["hole"], b["zn"]
    dz = np.abs(np.gradient(b["z"], axis=0))
    for lo, hi, zmax, n, kinds, sizes_ in ((0.9, 1.15, 9.0, 1500, ("BrickA", "BrickB", "BrickC", "ShardB", "CobbleB"), (0.85, 1.1)),
                                           (1.9, 2.15, 13.0, 420, ("CobbleA", "CobbleB", "ShardB"), (0.06, 0.20)),
                                           (2.75, 3.1, 13.0, 3400, ("CobbleA", "CobbleB", "CobbleC"), (0.07, 0.30))):
        rr, cc = np.nonzero((L > lo) & (L < hi) & (zn < zmax) & (zn > 1.7) & (hole < 0.02) & (dz > 0.02))
        if not len(rr):
            continue
        for k in rng.integers(0, len(rr), n):
            r, c = rr[k], cc[k]
            nm = kinds[rng.integers(len(kinds))]
            s = float(rng.uniform(*sizes_)) if nm.startswith("Brick") else float(np.clip(rng.lognormal(math.log(0.125), 0.40), 0.06, 0.32))
            ph, size = float(b["phi"][r, c]), 0.07 if nm.startswith("Brick") else 0.40 * s
            rad = float(b["R"][r, c]) + size * rng.uniform(-0.25, 0.75)      # + is into the wall
            p = (S.HOLE_CX + rad * math.cos(ph), S.HOLE_CY + rad * math.sin(ph), float(b["z"][r, c]))
            R = lying(rng, (0, 0, 1), 0.35) if rng.random() < 0.7 else M.rand_frame()
            lay.add("SM_Hole_Rock_" + nm, p, R, np.full(3, s) * rng.uniform(0.9, 1.1, 3))


def positions():
    rng = np.random.default_rng(150)
    lay, big = Lay(), []
    names = list(KINDS)

    def ground(x, y):
        e = 0.35
        z = S.floor_z(np.array([x, x + e, x - e, x, x]), np.array([y, y, y, y + e, y - e]))
        n = np.array([-(z[1] - z[2]) / (2 * e), -(z[3] - z[4]) / (2 * e), 1.0])
        return float(z[0]), n / np.linalg.norm(n)

    def spot(inner, outer):
        while True:
            x, y = rng.uniform(-31, 31, 2)
            r, th = math.hypot(x, y), math.atan2(y, x)
            if inner <= r <= float(S.floor_radius(th)) - outer:
                return S.HOLE_CX + x, S.HOLE_CY + y, r
    # floor: the big ones first, apart from each other; more under the walls and round the foot of the cone
    want = [(46, 1.3, 4.2, 1.9), (330, 0.6, 1.3, 2.2), (2300, 0.18, 0.6, 2.3)]
    for n, lo, hi, pw in want:
        k = 0
        while k < n:
            x, y, r = spot(0.0, -0.6 if hi < 1.4 else 1.0)
            d = math.hypot(x - (S.HOLE_CX - 1.5), y - (S.HINGE_Y + 8.5))
            keep = 0.35 + 0.65 * float(S.smooth(16.0, 26.0, r)) + (0.3 if 14 < d < 30 else 0.0)
            if rng.random() > keep:
                continue
            s = float((lo ** (1 - pw) + (hi ** (1 - pw) - lo ** (1 - pw)) * rng.random()) ** (1 / (1 - pw)))
            if any(math.hypot(x - q[0], y - q[1]) < 0.55 * (s + q[3] * 2) for q in big):
                continue
            z, nrm = ground(x, y)
            kind = names[rng.integers(len(names))]
            h = KINDS[kind][2] * s
            lay.add("SM_Hole_Rock_" + kind, (x, y, z + h * rng.uniform(-0.12, 0.28)), lying(rng, nrm, 0.30 if s < 1.3 else 0.22), s * rng.uniform(0.88, 1.12, 3))
            if s > 1.2:
                big.append((x, y, z, s * 0.5))
            k += 1
    for name, n in (("PileA", 420), ("PileB", 420), ("Bricks", 240)):
        k = 0
        while k < n:
            x, y, r = spot(0.0, 0.2)
            d = math.hypot(x - (S.HOLE_CX - 1.5), y - (S.HINGE_Y + 8.5))
            if name == "Bricks" and (d > 25 or rng.random() > 0.9 - d / 32):
                continue
            if name != "Bricks" and rng.random() > 0.45 + 0.55 * float(S.smooth(12.0, 24.0, r)):
                continue
            z, nrm = ground(x, y)
            s = rng.uniform(0.8, 1.6)
            lay.add("SM_Hole_Rock_" + name, (x, y, z - 0.03 * s), lying(rng, nrm, 0.06), (s, s, s * rng.uniform(0.8, 1.2)))
            k += 1
    # ledges: wherever a bed stands far enough forward of the one above, stones have come to rest
    on = 0
    for k, band in enumerate(S.BANDS):
        b = S.wall_band(*band)
        R, kind = b["R"], b["kind"]
        nr, nc = R.shape
        da = S.LA / nc
        for r in np.nonzero(kind == "p")[0]:
            t = next((q for q in range(r + 1, nr) if kind[q] == "t"), None)
            if t is None:
                continue
            wide = R[r] - R[t]
            ok = np.nonzero((wide > 0.28) & (b["hole"][r] < 0.05) & (b["L"][t] > 3.5))[0]
            if not len(ok):
                continue
            for c in rng.choice(ok, size=rng.poisson(len(ok) * da * 0.85)):
                w = float(wide[c])
                s = float(np.clip(rng.lognormal(math.log(0.20), 0.55), 0.07, min(1.1, 0.75 * w)))
                f = rng.uniform(0.25, 0.8)
                rad = float(R[r, c]) * (1 - f) + float(R[t, c]) * f
                z = float(b["z"][r, c]) * (1 - f) + float(b["z"][t, c]) * f
                ph = float(b["phi"][r, c])
                nm = names[rng.integers(len(names))]
                p = (S.HOLE_CX + rad * math.cos(ph), S.HOLE_CY + rad * math.sin(ph), z + KINDS[nm][2] * s * 0.32)
                lay.add("SM_Hole_Rock_" + nm, p, lying(rng, (0, 0, 1), 0.25), s * rng.uniform(0.85, 1.15, 3))
                on += 1
        if k == 0:                                          # the shelf at the foot of the soil
            stuck(rng, lay, b)
            zrh = S.rockhead(b["a"][0])
            for _ in range(560):
                c = rng.integers(nc)
                row = int(np.searchsorted(b["zn"][:, c], zrh[c] - rng.uniform(0.05, 0.9)))
                row = min(max(row, 1), nr - 2)
                nm, s = names[rng.integers(len(names))], float(np.clip(rng.lognormal(math.log(0.20), 0.5), 0.08, 0.7))
                ph = float(b["phi"][row, c])
                rad = float(R[row, c])
                p = (S.HOLE_CX + rad * math.cos(ph), S.HOLE_CY + rad * math.sin(ph), float(b["z"][row, c]) + 0.05 * s)
                lay.add("SM_Hole_Rock_" + nm, p, lying(rng, (-math.cos(ph) * 0.6, -math.sin(ph) * 0.6, 0.8), 0.3), s * rng.uniform(0.85, 1.15, 3))
    small = ("Brick", "Cobble")
    data = {"note": "THE DROP: fallen rock in the sinkhole, made by blender/td_hole_rocks.py. batches: Unreal cm, items [x, y, z, roll, pitch, yaw, "
                    "scale x, y, z]. big: blocks over 1.2 m on the floor, Blender metres [x, y, z, radius].",
            "big": [[round(float(v), 2) for v in q] for q in big],
            "batches": [{"mesh": m, "collision": not m.split("_")[-1].startswith(small), "cull": 4500 if m.split("_")[-1].startswith(small) else 0,
                         "lumen": not m.split("_")[-1].startswith(small), "items": v} for m, v in sorted(lay.items.items())]}
    with open(os.path.join(W.OUT, "TD_Hole_Rocks.json"), "w") as f:
        json.dump(data, f)
    return {"stones": sum(len(v) for v in lay.items.values()), "ledges": on, "big": len(big)}


def make_all():
    obs = [make_rock(n) for n in KINDS]
    obs += [make_pile("PileA", 21), make_pile("PileB", 22), make_pile("Bricks", 23, True)]
    obs += [make_cobble("CobbleA", (1.0, 0.78, 0.55), 31), make_cobble("CobbleB", (0.9, 0.85, 0.7), 32), make_cobble("CobbleC", (1.0, 0.6, 0.45), 33)]
    obs += [make_brick("BrickA", 0.213, 40), make_brick("BrickB", 0.125, 41), make_brick("BrickC", 0.08, 43)]
    return obs


def render(name):
    obs = make_all()
    M.bpy.data.materials.get("M_Hole_Things") or bpy.data.materials.new("M_Hole_Things")
    M.review_materials()
    for i, o in enumerate(obs):
        o.location = ((i % 5) * 1.7, -(i // 5) * 1.9, 0.0)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type != "CPU"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "GPU", 48, True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (0.9, 0.2, 0.7)
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (3.4, -6.4, 4.2)
    cam.rotation_euler = (Vector((3.4, -0.9, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(68)
    sc.render.filepath = os.path.join(W.BASE, "review", "q", name + ".png")
    bpy.ops.render.render(write_still=True)
    return {"file": sc.render.filepath, "tris": {o.name: len(o.data.polygons) for o in obs}}


def from_rotator(roll, pitch, yaw):
    """The Blender-space rotation of an Unreal rotator (the way back from rotator())."""
    r, p, y = (math.radians(v) for v in (roll, pitch, yaw))
    sr, cr, sp, cp, sy, cy = math.sin(r), math.cos(r), math.sin(p), math.cos(p), math.sin(y), math.cos(y)
    X = np.array([cp * cy, cp * sy, sp])
    Y = np.array([sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp])
    Z = np.array([-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp])
    k = np.diag([1.0, -1.0, 1.0])
    return k @ np.stack([X, Y, Z], axis=1) @ k


def render_place(name, deep):
    """The stones where they lie: on the floor (deep) or in the soil and on the ledges above 46 m."""
    obs = {o.name: o for o in make_all()}
    for o in obs.values():
        o.hide_render = True
    bands = [S.BANDS[3]] if deep else S.BANDS[:2]
    keep, S.BANDS[:] = list(S.BANDS), bands
    W.walls(keep=True)
    S.BANDS[:] = keep
    W.floor_mesh()
    W.pool_mesh()
    if not deep:
        M.build()
    M.review_materials()
    data = json.load(open(os.path.join(W.OUT, "TD_Hole_Rocks.json")))
    n = 0
    for b in data["batches"]:
        for x, y, z, ro, pi, ya, sx, sy, sz in b["items"]:
            if (z < -9600) != deep or (not deep and z < -4600):
                continue
            o = bpy.data.objects.new("i", obs[b["mesh"]].data)
            m = Matrix(from_rotator(ro, pi, ya).tolist()).to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
            m.translation = Vector((x / 100, -y / 100, z / 100))
            o.matrix_world = m
            bpy.context.scene.collection.objects.link(o)
            n += 1
    c = Vector((S.HOLE_CX, S.HOLE_CY, 0))

    def d(deg, r, z):
        t = math.radians(deg)
        return c + Vector((r * math.cos(t), r * math.sin(t), z))
    if deep:
        views = ((d(60, 16, -143), d(-100, 8, -143), 2.6, 1500), (d(100, 19, -147.4), d(150, 25, -148.5), 2.6, 500), (d(-20, 20, -141), d(-30, 26, -145), 2.4, 600))
    else:
        views = ((d(20, 18, -9.0), d(35, 29, -9.6), 0.6, 0), (d(-160, 23, -10.5), d(-150, 28, -11.5), 0.4, 60), (d(100, 20, -4), d(75, 29, -4.6), 0.6, 60))
    W.camera_views = lambda: views
    W.walls = lambda keep=True: []
    W.floor_mesh = lambda: None
    return {"files": W.render(name, "all"), "stones": n}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    t = time.time()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    os.makedirs(W.OUT, exist_ok=True)
    if args and args[0] == "render":
        r = render(args[1] if len(args) > 1 else "hole_rocks")
    elif args and args[0] in ("floor", "soil"):
        r = render_place(args[1] if len(args) > 1 else "hole_" + args[0], args[0] == "floor")
    else:
        r = {}
        if not args or args[0] == "export":
            r["meshes"] = {o.name: [len(o.data.polygons), W.export(o)] for o in make_all()}
            W.hand_over()
            os.rmdir(W.NEW)
        r.update(positions())
    r["seconds"] = round(time.time() - t, 1)
    print("@@JSON@@" + json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
