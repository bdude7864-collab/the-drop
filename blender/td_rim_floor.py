# ==========================================================================
#  THE DROP  -  what fell into the hole: the wreckage on its floor, 150 m down (Blender 5.3)
#  blender -b --factory-startup -P blender/td_rim_floor.py     ->  export/rim/SM_Rim_Floor_*.fbx and TD_Rim_Floor.json
#
#  Laid on the rubble cone of td_hole_*.py (heights from export/hole/TD_Hole_Floor.json, clear of the big rocks in
#  TD_Hole_Rocks.json when that exists). Where a thing lies follows from where it fell: the missing north half of Halloran
#  Court on the cone's top under the hanging block; crushed cars under the car park's lost half in the west and north-west;
#  plates of road, path and turf close to the walls all round; fence panels and a lamp column; what was in the flats
#  scattered down the slope: doors, wardrobe sides, drawers, mattresses, rags, papers. No bodies, no blood.
#  New meshes: SM_Rim_Floor_Car_A/B/C (the city's cars, crushed), _Rebar_A/B (tangles), _Beams, _Splinters_A/B, _Mattress,
#  _Rag_A/B/C, _Pipe.
# ==========================================================================
import importlib.util
import json
import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_rim_props", os.path.join(HERE, "td_rim_props.py"))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
R, Part, save = K.R, K.Part, K.save
ROOT = R.ROOT
KIT = {  # Blender-local boxes of the Halloran Court kit (x0, x1, y0, y1, z0, z1) in metres
    "SM_HC_Wall_Window": (0, 3, -0.06, .30, 0, 3), "SM_HC_Wall_Solid": (0, 3, 0, .30, 0, 3), "SM_HC_Wall_BalconyDoor": (0, 3, 0, .30, 0, 3),
    "SM_HC_Wall_Solid_Broken_Hi": (0, 2.56, 0, .30, 0, 3), "SM_HC_Wall_Solid_Broken_Lo": (.5, 3, 0, .30, 0, 3),
    "SM_HC_Floor": (0, 3, 0, 3, 0, .25), "SM_HC_Floor_Broken_A": (0, 3, 0, 2.48, -.22, .25), "SM_HC_Floor_Broken_B": (0, 3, 0, 2.7, -.22, .25),
    "SM_HC_Floor_Broken_C": (0, 3, 0, 2.81, -.18, .25), "SM_HC_Partition": (0, 3, 0, .12, 0, 2.75), "SM_HC_Parapet": (0, 3, -.05, .33, 0, 1.08),
    "SM_HC_Balcony": (0, 3, -1.4, 0, 0, 1.29), "SM_HC_Corner": (0, .3, 0, .3, 0, 3), "SM_HC_Rubble_Concrete_C": (-1.31, 1.23, -.76, .73, 0, .45),
    "SM_HC_Rubble_Concrete_A": (-.6, .6, -.46, .58, 0, .64), "SM_HC_Rubble_Concrete_B": (-.19, .44, -.37, .4, 0, .44), "SM_HC_Rubble_Brick_A": (-.39, .42, -.25, .32, 0, .49),
    "SM_City_Heras": (-2.06, 2.06, -.1, .1, 0, 2.02), "SM_City_Lamp": (-.17, .17, -1.85, .16, 0, 7.7), "SM_HC_Door_Sliding": (.6, 2.4, .12, .21, .24, 2.46),
    "SM_HC_Window_DH": (.89, 2.11, .12, .19, 1.14, 2.66), "SM_City_WheelieBin": (-.29, .29, -.39, .4, 0, 1.03), "SM_Rim_BigBin": (-.7, .7, -.53, .55, 0, 1.38)}


class Floor:
    def __init__(self):
        with open(os.path.join(ROOT, "export", "hole", "TD_Hole_Floor.json")) as f:
            d = json.load(f)
        P = np.array(d["points"])
        self.x0, self.y0 = P[:, 0].min(), P[:, 1].min()
        nx, ny = int(round(P[:, 0].max() - self.x0)) + 1, int(round(P[:, 1].max() - self.y0)) + 1
        self.g = np.full((nx, ny), np.nan)
        self.g[np.round(P[:, 0] - self.x0).astype(int), np.round(P[:, 1] - self.y0).astype(int)] = P[:, 2]
        self.water = d.get("water_z", -999.0)
        self.top = P[np.argmax(P[:, 2])]
        rocks = os.path.join(ROOT, "export", "hole", "TD_Hole_Rocks.json")
        self.rocks = []
        if os.path.exists(rocks):
            with open(rocks) as f:
                r = json.load(f)
            for q in (r.get("rocks") or r.get("points") or []):
                q = q if isinstance(q, list) else [q.get("x"), q.get("y"), q.get("z"), q.get("r", 1.0)]
                if len(q) >= 4:
                    self.rocks.append((float(q[0]), float(q[1]), float(q[3])))

    def z(self, x, y):
        a, b = x - self.x0, y - self.y0
        i, j = int(math.floor(a)), int(math.floor(b))
        if not (0 <= i < self.g.shape[0] - 1 and 0 <= j < self.g.shape[1] - 1):
            return None
        q = self.g[i:i + 2, j:j + 2]
        if np.isnan(q).any():
            return None
        s, t = a - i, b - j
        return float((q[0, 0] * (1 - s) + q[1, 0] * s) * (1 - t) + (q[0, 1] * (1 - s) + q[1, 1] * s) * t)

    def normal(self, x, y):
        h = [self.z(x + .7, y), self.z(x - .7, y), self.z(x, y + .7), self.z(x, y - .7)]
        if any(q is None for q in h):
            return Vector((0, 0, 1))
        return Vector((-(h[0] - h[1]) / 1.4, -(h[2] - h[3]) / 1.4, 1.0)).normalized()

    def free(self, x, y, r):
        return self.z(x, y) is not None and all(math.hypot(x - a, y - b) > r + c * 0.8 for a, b, c in self.rocks)


def lay(F, box, x, y, yaw, tilt, tilt_dir, face, sink, scale=1.0):
    """Pose of a box that came to rest on the slope: which side is up (face: 0 as built, 1 on its back, 2 on its front, 3 on its side),
    tipped by tilt degrees towards tilt_dir, its lowest corners pressed sink metres into the rubble."""
    n = F.normal(x, y)
    a = Vector((math.cos(tilt_dir), math.sin(tilt_dir), 0))
    up = (n * math.cos(math.radians(tilt)) + a * math.sin(math.radians(tilt))).normalized()
    f = Vector((math.cos(yaw), math.sin(yaw), 0))
    f = (f - up * f.dot(up)).normalized()
    s = up.cross(f)
    X, Y, Z = {0: (f, s, up), 1: (f, up, -s), 2: (f, -up, s), 3: (up, f, s)}[face]
    M = Matrix((X, Y, Z)).transposed()
    x0, x1, y0, y1, z0, z1 = [q * scale for q in box]
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    cor = [M @ (Vector((p, q, r)) - c) for p in (x0, x1) for q in (y0, y1) for r in (z0, z1)]
    low = sorted(cor, key=lambda v: v.z)[:4]
    ds = [((F.z(x + v.x, y + v.y) if F.z(x + v.x, y + v.y) is not None else F.z(x, y)) - v.z) for v in low]
    # what stands steeply has dug itself in, or it would have fallen over
    h = sorted(ds)[-2] - sink - 0.20 * math.sin(math.radians(tilt)) ** 2 * max(x1 - x0, y1 - y0, z1 - z0)
    o = Vector((x, y, h)) - M @ c
    return R.ue_tf(o, (X, Y, Z), scale)


# ------------------------------------------------------------------ meshes
def crushed(src, name, seed, roof, nose):
    """One of the city's cars after a 150 m fall: roof pushed down on the seats, one end shortened, everything buckled."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "export", "city", src + ".fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in new if o.type == "MESH" and not o.name.startswith("UCX"))
    me = ob.data.copy()
    me.transform(ob.matrix_world)
    names = [m.name.split(".")[0] for m in me.materials]
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(me)
    glass = [f for f in bm.faces if "Glass" in names[f.material_index]]
    rng = random.Random(seed)
    # most of the glass is gone; what is left hangs in its frame
    bmesh.ops.delete(bm, geom=[f for f in glass if rng.random() < 0.8 and "Lights" not in names[f.material_index]], context="FACES")
    for _ in range(2):
        long_ = [e for e in bm.edges if e.calc_length() > 0.22]
        bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
    zs = [v.co.z for v in bm.verts]
    H, L = max(zs), max(abs(v.co.x) for v in bm.verts)
    belt = H * 0.60
    for v in bm.verts:
        p = v.co
        f = Vector((p.x * 1.1 + seed, p.y * 1.3, p.z * 1.4))
        big = noise.noise_vector(f * 0.9)
        small = noise.noise_vector(f * 3.4 + Vector((9, 3, 1)))
        if p.z > belt:
            k = (p.z - belt) / (H - belt)
            p.z = belt + (p.z - belt) * (roof * 0.6 + 0.30 * abs(noise.noise(f * 0.8)))
            p.x += 0.10 * k * big.x
            p.y += 0.16 * k * math.sin(seed)
        e = max(0.0, p.x * nose / L - 0.25) / 0.75
        p.x -= nose * L * 0.34 * e * e
        p.z += 0.20 * e * (0.4 + noise.noise(Vector((p.y * 2.2, seed, 4)))) + 0.10 * e * e
        soft = 0.35 if p.z < 0.25 else 1.0
        p.z = p.z * 0.80 if p.z > 0.3 else p.z * 0.92                       # it came down flat: springs, sills and floor are gone
        p += big * 0.13 * soft + small * 0.045 * soft
        p.y += 0.10 * math.sin(p.x * 1.7 + seed * 2)
        p.z += 0.10 * math.sin(p.x * 1.3 + seed) * soft
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(me)
    bm.free()
    me.name = name
    me.set_sharp_from_angle(angle=math.radians(28))
    while me.uv_layers and len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[-1])
    for i, nm in enumerate(names):
        me.materials[i] = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    c = Part()
    xs = [v.co for v in me.vertices]
    x0, x1, y0, y1, z1 = min(v.x for v in xs), max(v.x for v in xs), min(v.y for v in xs), max(v.y for v in xs), max(v.z for v in xs)
    c.box(x0 * .95, x1 * .95, y0 * .92, y1 * .92, 0.05, z1 * .9, "M_Rim_Collision")
    u = c.object("UCX_%s_00" % name)
    size = R.export([o, u], name)
    bpy.data.objects.remove(u, do_unlink=True)
    KIT[name] = (x0, x1, y0, y1, 0.0, z1)
    return [sum(len(p.vertices) - 2 for p in me.polygons), size, [round(q, 2) for q in (x1 - x0, y1 - y0, z1)]]


def tangle(seed, n):
    rng = random.Random(seed)
    P = Part()
    for i in range(n):
        p = Vector((rng.gauss(0, .5), rng.gauss(0, .5), rng.uniform(0.02, .25)))
        a, e = rng.uniform(0, math.tau), rng.uniform(-.1, .7)
        pts, seg = [p.copy()], rng.uniform(.10, .18)
        k = rng.choice((-1, 1)) * rng.uniform(.3, 1.6)
        for j in range(rng.randint(9, 24)):
            a += k * .3 + rng.gauss(0, .16)
            if math.hypot(p.x, p.y) > 1.15:                                # it hangs together: turn back in
                home = math.atan2(-p.y, -p.x)
                a += .6 * math.sin(home - a)
            e = e * .9 + rng.gauss(0, .12) - .05 * (p.z > .7) + .25 * (p.z < .03)
            p = p + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * seg
            p.z = max(p.z, -.05)
            pts.append(p.copy())
        P.tube(pts, rng.choice((.005, .006, .008)), "M_HC_Rebar", 5)
    return P


def board(P, rng, L, W, T, mat, at, axes):
    """A plank or a panel, broken off at both ends: a panel along a ragged, slanting line, a plank in slivers of every length."""
    x, y, z = axes
    plank = W < 0.25
    n = max(5, int(round(W / (0.014 if plank else 0.026))))
    ks = sorted([0.0, 1.0] + [rng.random() for _ in range(n - 1)])

    def end():
        slant, v, out = rng.uniform(-0.55, 0.55) * W, 0.0, []
        for k in ks:
            v = 0.72 * v + rng.gauss(0, 0.009 if plank else 0.013)
            sliver = rng.expovariate(13.0) if plank and rng.random() < 0.5 else 0.0
            out.append(min(0.30 * L, abs(v) + sliver + slant * (k - 0.5) + 0.5 * abs(slant)))
        return out
    e0, e1 = [-L / 2 + q for q in end()], [L / 2 - q for q in end()]
    pt = lambda a, k, h: at + x * a + y * (W * (ks[k] - .5)) + z * h
    for k in range(n):
        P.poly((pt(e0[k], k, T / 2), pt(e1[k], k, T / 2), pt(e1[k + 1], k + 1, T / 2), pt(e0[k + 1], k + 1, T / 2)), mat)
        P.poly((pt(e0[k + 1], k + 1, -T / 2), pt(e1[k + 1], k + 1, -T / 2), pt(e1[k], k, -T / 2), pt(e0[k], k, -T / 2)), mat)
        P.poly((pt(e1[k], k, -T / 2), pt(e1[k + 1], k + 1, -T / 2), pt(e1[k + 1], k + 1, T / 2), pt(e1[k], k, T / 2)), mat)
        P.poly((pt(e0[k + 1], k + 1, -T / 2), pt(e0[k], k, -T / 2), pt(e0[k], k, T / 2), pt(e0[k + 1], k + 1, T / 2)), mat)
    P.poly((pt(e0[0], 0, -T / 2), pt(e1[0], 0, -T / 2), pt(e1[0], 0, T / 2), pt(e0[0], 0, T / 2)), mat)
    P.poly((pt(e1[n], n, -T / 2), pt(e0[n], n, -T / 2), pt(e0[n], n, T / 2), pt(e1[n], n, T / 2)), mat)


def heap(seed, kinds, n, spread):
    rng = random.Random(seed)
    P = Part()
    for i in range(n):
        L, W, T, mat = rng.choice(kinds)
        L *= rng.uniform(.5, 1.0)
        a, e = rng.uniform(0, math.tau), rng.gauss(0, .28)
        x = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        q = rng.gauss(0, .5)
        y = Vector((-math.sin(a), math.cos(a), 0)) * math.cos(q) + Vector((0, 0, 1)) * math.sin(q)
        y = (y - x * y.dot(x)).normalized()
        board(P, rng, L, W, T, mat, Vector((rng.gauss(0, spread), rng.gauss(0, spread), abs(math.sin(e)) * L / 2 + .05 + .05 * i * rng.random())), (x, y, x.cross(y)))
    return P


def mattress():
    P = Part()
    L, W, T, nx, ny = 1.9, .95, .17, 26, 13
    bend = lambda x, y: 0.42 * max(0, x - .15) ** 1.6 + 0.05 * noise.noise((x * 2, y * 2, 1))
    puff = lambda x, y: 0.012 * math.cos(x * 19) * math.cos(y * 19) - 0.05 * max(0, (abs(y) / (W / 2)) - .8) - .05 * max(0, abs(x) / (L / 2) - .9)
    pt = lambda i, j, s: (lambda x, y: Vector((x * (1 - .06 * (x > .15)), y, bend(x, y) + (T + puff(x, y) if s else -.4 * puff(x, y)))))(L * (i / nx - .5), W * (j / ny - .5))
    m = "M_Rim_Mattress"
    for i in range(nx):
        for j in range(ny):
            P.poly((pt(i, j, 1), pt(i + 1, j, 1), pt(i + 1, j + 1, 1), pt(i, j + 1, 1)), m, smooth=True)
            P.poly((pt(i, j + 1, 0), pt(i + 1, j + 1, 0), pt(i + 1, j, 0), pt(i, j, 0)), m, smooth=True)
    for i in range(nx):
        P.poly((pt(i, 0, 0), pt(i + 1, 0, 0), pt(i + 1, 0, 1), pt(i, 0, 1)), m)
        P.poly((pt(i + 1, ny, 0), pt(i, ny, 0), pt(i, ny, 1), pt(i + 1, ny, 1)), m)
    for j in range(ny):
        P.poly((pt(nx, j, 0), pt(nx, j + 1, 0), pt(nx, j + 1, 1), pt(nx, j, 1)), m)
        P.poly((pt(0, j + 1, 0), pt(0, j, 0), pt(0, j, 1), pt(0, j + 1, 1)), m)
    return P


def rag(seed, mat):
    """A garment or towel lying over rubble: a sheet with an uneven outline, folded and creased."""
    rng = random.Random(seed)
    P = Part()
    n = 26
    a, b = rng.uniform(.35, .6), rng.uniform(.22, .4)
    def pt(i, j, s):
        u, v = i / n * 2 - 1, j / n * 2 - 1
        r = 1 + .3 * noise.noise((math.atan2(v, u + 1e-6) * 1.3, seed, 2))
        x, y = u * a * r, v * b * r
        z = .05 + .10 * noise.noise((x * 3, y * 3, seed)) + .045 * abs(noise.noise((x * 9 + y * 4, y * 7, seed + 3))) + .02 * noise.noise((x * 24, y * 21, seed + 5))
        return Vector((x + .03 * noise.noise((y * 9, seed, 7)), y + .03 * noise.noise((x * 9, seed, 8)), z - (0 if s else .004)))
    for i in range(n):
        for j in range(n):
            P.poly((pt(i, j, 1), pt(i + 1, j, 1), pt(i + 1, j + 1, 1), pt(i, j + 1, 1)), mat, smooth=True)
            P.poly((pt(i, j + 1, 0), pt(i + 1, j + 1, 0), pt(i + 1, j, 0), pt(i, j, 0)), mat, smooth=True)
    return P


def pipe():
    P = Part()
    pts = [(-1.7, 0, .06), (-.6, .02, .07), (.1, .06, .10), (.42, .20, .22), (.55, .42, .40), (1.1, .9, .46)]
    P.tube(pts, .055, "M_Rim_Iron", 14)
    P.tube([(-1.74, 0, .06), (-1.6, 0, .06)], .075, "M_Rim_Iron", 14)
    return P


# ------------------------------------------------------------------ the floor
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    rng = random.Random(150)
    F = Floor()
    rep, B = {}, {}
    rep["Car_A"] = crushed("SM_City_CarSedan", "SM_Rim_Floor_Car_A", 3, .18, 1)
    rep["Car_B"] = crushed("SM_City_CarHatch", "SM_Rim_Floor_Car_B", 8, .30, -1)
    rep["Car_C"] = crushed("SM_City_CarWagon", "SM_Rim_Floor_Car_C", 14, .10, 1)
    for nm, part, box in (("Rebar_A", tangle(1, 34), (-1.3, 1.3, -1.3, 1.3, 0, .8)), ("Rebar_B", tangle(2, 16), (-1, 1, -1, 1, 0, .6)),
                          ("Beams", heap(5, ((4.2, .22, .05, "M_Rim_Timber"), (3.0, .16, .075, "M_Rim_Timber"), (2.2, .1, .05, "M_Rim_Timber")), 9, .5), (-1.6, 1.6, -1.6, 1.6, 0, .7)),
                          ("Splinters_A", heap(6, ((1.9, .55, .018, "M_Rim_Veneer"), (1.2, .4, .018, "M_Rim_Veneer"), (.8, .09, .03, "M_Rim_Timber"), (.45, .15, .016, "M_Rim_Veneer")), 15, .55), (-1.1, 1.1, -1.1, 1.1, 0, .5)),
                          ("Splinters_B", heap(7, ((.7, .4, .018, "M_HC_Plaster"), (1.0, .3, .02, "M_Rim_Veneer"), (.6, .05, .04, "M_Rim_Timber"), (.5, .5, .012, "M_HC_Plaster")), 13, .5), (-1, 1, -1, 1, 0, .4)),
                          ("Mattress", mattress(), (-.95, .95, -.48, .48, 0, .5)), ("Rag_A", rag(1, "M_Rim_Cloth_A"), (-.5, .5, -.35, .35, 0, .08)),
                          ("Rag_B", rag(2, "M_Rim_Cloth_B"), (-.5, .5, -.35, .35, 0, .08)), ("Rag_C", rag(5, "M_Rim_Cloth_C"), (-.5, .5, -.35, .35, 0, .08)), ("Pipe", pipe(), (-1.7, 1.1, -.1, .9, 0, .5))):
        rep[nm] = save(part, "SM_Rim_Floor_" + nm)
        KIT["SM_Rim_Floor_" + nm] = box
    for nm, L, W, T in (("A", 1.9, 1.5, .24), ("B", 1.3, 1.9, .2), ("C", 2.5, 1.7, .26), ("D", 1.0, 1.1, .13), ("E", 1.7, 1.75, .12), ("F", .95, 1.2, .11), ("G", 1.5, 1.9, .2), ("H", 1.0, 1.3, .16)):
        KIT["SM_Rim_Slab_" + nm] = (0, L, -W / 2, W / 2, -T, 0)

    def put(name, x, y, tilt=(0, 25), face=0, sink=(.05, .25), scale=1.0, yaw=None, room=0.0):
        if not F.free(x, y, room):
            return False
        z = F.z(x, y)
        if z < F.water + 0.05 and rng.random() < 0.5:
            return False
        q = lay(F, KIT[name], x, y, rng.uniform(0, math.tau) if yaw is None else yaw, rng.uniform(*tilt), rng.uniform(0, math.tau), face, rng.uniform(*sink), scale)
        B.setdefault(name, []).append(q)
        return True

    def cone(spread_x, spread_y, down=0.0):
        """A spot on the heap under the hanging block, spilling north."""
        for _ in range(40):
            x, y = 79.3 + rng.gauss(0, spread_x), 12.5 + abs(rng.gauss(0, spread_y)) + down
            if F.z(x, y) is not None:
                return x, y
        return 79.0, 15.0
    # the north half of Halloran Court: big pieces on top and just below, smaller ones further down the slope
    for name, k in (("SM_HC_Floor_Broken_A", 7), ("SM_HC_Floor_Broken_B", 7), ("SM_HC_Floor_Broken_C", 6), ("SM_HC_Floor", 7)):
        for _ in range(k):
            put(name, *cone(6.5, 8.0), tilt=(6, 58), face=rng.choice((0, 0, 1)), sink=(.1, .5), room=.3)
    for name, k in (("SM_HC_Wall_Window", 7), ("SM_HC_Wall_Solid_Broken_Hi", 6), ("SM_HC_Wall_Solid_Broken_Lo", 6), ("SM_HC_Wall_BalconyDoor", 2), ("SM_HC_Wall_Solid", 3), ("SM_HC_Parapet", 6),
                    ("SM_HC_Partition", 6), ("SM_HC_Balcony", 4), ("SM_HC_Corner", 5)):
        for _ in range(k):
            put(name, *cone(7.5, 10.0), tilt=(4, 50), face=rng.choice((1, 2, 1, 2, 3)), sink=(.05, .45), room=.3)
    for name, k, sc in (("SM_HC_Rubble_Concrete_C", 34, (.7, 1.7)), ("SM_HC_Rubble_Concrete_A", 46, (.6, 1.6)), ("SM_HC_Rubble_Concrete_B", 60, (.7, 2.0)), ("SM_HC_Rubble_Brick_A", 80, (.6, 1.9))):
        for _ in range(k):
            put(name, *cone(8.5, 12.0, -1.0), tilt=(0, 40), sink=(.03, .2), scale=rng.uniform(*sc))
    for name, k in (("SM_Rim_Floor_Rebar_A", 9), ("SM_Rim_Floor_Rebar_B", 12), ("SM_Rim_Floor_Beams", 7), ("SM_Rim_Floor_Splinters_A", 13), ("SM_Rim_Floor_Splinters_B", 12),
                    ("SM_Rim_Floor_Pipe", 9), ("SM_Rim_Floor_Mattress", 5), ("SM_HC_Door_Sliding", 3), ("SM_HC_Window_DH", 9)):
        for _ in range(k):
            put(name, *cone(9.0, 13.0), tilt=(0, 22), face=2 if name.startswith("SM_HC_") else 0, sink=(.03, .14), scale=rng.uniform(.85, 1.15) if "Floor_" in name else 1.0)
    for name, k in (("SM_Rim_Floor_Rag_A", 12), ("SM_Rim_Floor_Rag_B", 12), ("SM_Rim_Floor_Rag_C", 11)):
        for _ in range(k):
            put(name, *cone(10.0, 14.0), tilt=(0, 10), sink=(.0, .05), scale=rng.uniform(.7, 1.25))
    KIT["SM_City_LitterPaper"] = (-.15, .15, -.1, .1, 0, .01)
    for _ in range(90):
        put("SM_City_LitterPaper", *cone(12.0, 16.0), tilt=(0, 12), sink=(-.012, .0), scale=rng.uniform(.8, 1.2))
    # the car park's lost half: under its edge in the west and north-west
    cars = 0
    for x, y, nm, face in ((62.5, 41.0, "A", 0), (66.0, 36.2, "C", 0), (63.5, 47.5, "B", 0), (69.5, 44.5, "A", 0), (67.5, 50.5, "C", 0), (71.5, 38.6, "B", 0), (60.5, 34.8, "C", 0)):
        for dx, dy in ((0, 0), (1.5, 1), (-1.5, 1), (1.5, -1.5), (0, 2.5), (2.8, 0)):
            if put("SM_Rim_Floor_Car_" + nm, x + dx, y + dy, tilt=(3, 17), face=face, sink=(.22, .45), room=1.0):
                cars += 1
                break
    # two stand on their noses against the rubble
    # plates of the crust: near the foot of the walls, all the way round
    for _ in range(120):
        u = rng.uniform(0, R.U)
        v = -rng.uniform(1.5, 9.0) if rng.random() < .75 else -rng.uniform(9, 16)
        x, y = (float(q) for q in R.at(np.array(u), np.array(v)))
        kind = int(R.region_at(*(float(q) for q in R.at(np.array(u), np.array(1.0))))[0])
        put("SM_Rim_Slab_" + rng.choice({0: "ABCD", 1: "GHGHAD", 2: "EFAD", 3: "AB"}[kind]), x, y, tilt=(0, 55), sink=(.04, .3), scale=rng.uniform(.8, 1.5), room=.3)
    KIT.update({"SM_Rim_Chunk_" + c: (-.22, .22, -.18, .18, 0, .18) for c in "ABCDEF"})
    for _ in range(420):
        u, v = rng.uniform(0, R.U), -rng.uniform(1.0, 13.0)
        x, y = (float(q) for q in R.at(np.array(u), np.array(v)))
        put("SM_Rim_Chunk_" + rng.choice("ABCDEF"), x, y, tilt=(0, 60), sink=(.0, .1), scale=rng.uniform(.5, 2.4))
    for x, y in ((74.0, 52.5), (86.5, 50.0), (99.0, 26.5), (63.0, 28.5), (83.0, 38.0)):
        put("SM_City_Heras", x, y, tilt=(0, 30), face=rng.choice((1, 2)), sink=(.05, .2))
    put("SM_City_Lamp", 66.5, 24.5, tilt=(2, 9), face=1, sink=(.02, .1), yaw=1.9)
    put("SM_Rim_BigBin", 72.5, 49.5, tilt=(50, 80), sink=(.1, .2))
    for x, y in ((84.0, 22.5), (74.8, 27.0)):
        put("SM_City_WheelieBin", x, y, tilt=(60, 85), sink=(.02, .08))
    with open(os.path.join(R.OUT, "TD_Rim_Floor.json"), "w") as f:
        json.dump({"note": "THE DROP: wreckage on the sinkhole's floor, Unreal cm [x, y, z, pitch, yaw, roll, scale]; made by blender/td_rim_floor.py", "batches": B, "world": []}, f)
    print("@@JSON@@" + json.dumps({"props": rep, "counts": {k: len(v) for k, v in B.items()}, "cars": cars, "rocks": len(F.rocks), "top": [round(float(q), 1) for q in F.top]}))


if __name__ == "__main__":
    main()
