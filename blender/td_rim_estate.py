# ==========================================================================
#  THE DROP  -  what stands on the estate round Halloran Court (Blender 5.3)
#  blender -b --factory-startup -P blender/td_rim_estate.py     ->  export/rim/SM_Rim_*.fbx and TD_Rim_Estate.json
#
#  A 1960s council estate's outdoors, on the ground plan of td_rim_ground.py: a row of six lock-up garages at the garage
#  court (one door up, one buckled), a brick bin store with its big bins on the service road, timber knee rails that keep
#  cars off the grass, steel drying posts with their lines behind the southern block, benches on the paths, lamp columns
#  and road gullies. TD_Rim_Estate.json holds the placements, Unreal cm [x, y, z, pitch, yaw, roll, scale].
# ==========================================================================
import importlib.util
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_rim_props", os.path.join(HERE, "td_rim_props.py"))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
R, Part = K.R, K.Part

CONC, BRICK, STEEL, GALV, WOOD = "M_Rim_PathUV", "M_HC_Brick", "M_HC_SteelPaint", "M_City_Galv", "M_Rim_Timber"


def grain(P):
    """Timber's own UVs, in metres: v runs along each board's length, wherever it points (td_ue_rim.py's TIMBER_HLSL draws the grain along v)."""
    for i, (f, m) in enumerate(zip(P.f, P.m)):
        if m != WOOD:
            continue
        pts = [P.v[j] for j in f]
        n = Vector((0, 0, 0))
        for k in range(1, len(pts) - 1):
            n += (pts[k] - pts[0]).cross(pts[k + 1] - pts[0])
        along = max((q - p for p, q in zip(pts, pts[1:] + pts[:1])), key=lambda e: e.length)
        if n.length < 1e-10 or along.length < 1e-6:
            continue
        v = along.normalized()
        u = v.cross(n.normalized())
        P.uv[i] = [(p.dot(u), p.dot(v)) for p in pts]


def turned_in(ob):
    """Pieces of a mesh whose faces look inwards: [(where, triangles)]. One sees through such a piece to its far side."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0002)
    seen, bad = set(), []
    for f0 in bm.faces:
        if f0 in seen:
            continue
        part, todo = [], [f0]
        seen.add(f0)
        while todo:
            f = todo.pop()
            part.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        area = sum(f.calc_area() for f in part)
        c = sum((f.calc_center_median() * f.calc_area() for f in part), Vector()) / max(area, 1e-12)
        out = sum((f.calc_center_median() - c).dot(f.normal) * f.calc_area() for f in part)
        if out < -1e-4 * area:
            bad.append(([round(q, 2) for q in c], len(part)))
    bm.free()
    return bad


WRONG = {}                                               # what turned_in() found; main() reports it


def save(part, name, collide=None):
    grain(part)
    got = K.save(part, name, collide)
    bad = turned_in(bpy.data.objects[name])
    if bad:
        WRONG[name] = bad[:12]
    return got


def foot_dirt(high=0.5, most=0.75):
    return lambda p: max(0.0, most * (1.0 - p[2] / high)) + 0.12


# ------------------------------------------------------------------ garages
def lockup(P, x0, x1, D):
    """What people keep behind a garage door for thirty years: shelves of old paint, a ladder on the wall, the last washing machine but one."""
    rng = random.Random(7)
    F = 0.035
    ENAMEL, CARD, TAPE, DARK, RED, GREEN = "M_Rim_Door_D", "M_Rim_Card", "M_Rim_Mattress", "M_City_Rubber", "M_Rim_Door_C", "M_Rim_Door_A"

    def turned(cx, cy, deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return lambda x, y, z: (cx + x * c - y * s, cy + x * s + y * c, z)

    def slab(T, xa, xb, ya, yb, za, zb, mat, skip="", r=0.0):
        """A box in a turned frame, its upright edges cut by r."""
        ring = [(xa + r, ya), (xb - r, ya), (xb, ya + r), (xb, yb - r), (xb - r, yb), (xa + r, yb), (xa, yb - r), (xa, ya + r)] if r else [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            P.poly((T(a, b, za), T(c, d, za), T(c, d, zb), T(a, b, zb)), mat)
        if "+z" not in skip:
            P.poly([T(a, b, zb) for a, b in ring], mat)
        if "-z" not in skip:
            P.poly([T(a, b, za) for a, b in ring[::-1]], mat)

    def carton(cx, cy, z, w, d, h, deg, flaps=False):
        T = turned(cx, cy, deg)
        w, d = w / 2, d / 2
        n = 5
        side = lambda t: 0.008 * math.sin(math.pi * t)                                                 # full boxes belly out
        for (ax, ay), (bx, by) in (((-w, -d), (w, -d)), ((w, -d), (w, d)), ((w, d), (-w, d)), ((-w, d), (-w, -d))):
            nx, ny = (by - ay), -(bx - ax)
            k = math.hypot(nx, ny)
            for i in range(n):
                t, u = i / n, (i + 1) / n
                p = lambda q, zz, m: T(ax + (bx - ax) * q + nx / k * side(q) * m, ay + (by - ay) * q + ny / k * side(q) * m, zz)
                for za, zb, ma, mb in ((z, z + h / 2, 0.4, 1.0), (z + h / 2, z + h, 1.0, 0.2)):
                    P.poly((p(t, za, ma), p(u, za, ma), p(u, zb, mb), p(t, zb, mb)), CARD)
        if flaps:
            P.poly([T(a, b, z + h * 0.55) for a, b in ((-w, -d), (w, -d), (w, d), (-w, d))], DARK)
            for (ax, ay), (bx, by), up in (((-w, -d), (w, -d), 0.10), ((w, -d), (w, d), 0.03), ((w, d), (-w, d), 0.05), ((-w, d), (-w, -d), 0.12)):
                nx, ny = (by - ay), -(bx - ax)
                k = math.hypot(nx, ny)
                f = min(w, d) * 0.92
                a, b = T(ax, ay, z + h), T(bx, by, z + h)
                c, e = T(bx + nx / k * f, by + ny / k * f, z + h + up - 0.05), T(ax + nx / k * f, ay + ny / k * f, z + h + up)
                P.poly((a, b, c, e), CARD)
                P.poly((e, c, b, a), CARD)
        else:
            P.poly([T(a, b, z + h) for a, b in ((-w, -d), (w, -d), (w, -0.003), (-w, -0.003))], CARD)
            P.poly([T(a, b, z + h) for a, b in ((-w, 0.003), (w, 0.003), (w, d), (-w, d))], CARD)
            P.poly([T(a, b, z + h + 0.001) for a, b in ((-w, -0.028), (w, -0.028), (w, 0.028), (-w, 0.028))], TAPE)
            for s in (-1, 1):
                q = [T(s * (w + 0.0095), b, zz) for b, zz in ((-0.028, z + h * 0.72), (0.028, z + h * 0.70), (0.028, z + h), (-0.028, z + h))]
                P.poly(q if s > 0 else q[::-1], TAPE)

    def ring_y(cx, y, cz, prof, mat, n=28):
        """Round about the axis y, looking to -y: prof (radius, y)."""
        for i in range(n):
            a, b = math.tau * i / n, math.tau * (i + 1) / n
            for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
                q = [(cx + r0 * math.cos(a), y + y0, cz + r0 * math.sin(a)), (cx + r0 * math.cos(b), y + y0, cz + r0 * math.sin(b)), (cx + r1 * math.cos(b), y + y1, cz + r1 * math.sin(b)), (cx + r1 * math.cos(a), y + y1, cz + r1 * math.sin(a))]
                P.poly(q[:3] if r1 < 1e-6 else q[1:] if r0 < 1e-6 else q, mat, smooth=True)

    def tin(cx, cy, z, r, h, label):
        P.lathe([(r * 0.96, z), (r, z + 0.006), (r, z + h * 0.16)], GALV, 18, (cx, cy, 0))
        P.lathe([(r * 1.004, z + h * 0.16), (r * 1.004, z + h * 0.84)], label, 18, (cx, cy, 0))
        P.lathe([(r, z + h * 0.84), (r, z + h), (r * 0.90, z + h), (r * 0.88, z + h - 0.008), (0.0, z + h - 0.008)], GALV, 18, (cx, cy, 0))
    # the washing machine, in the back corner, its door ajar no more
    T = turned(x0 + 0.46, 4.86, 0.0)
    slab(T, -0.297, 0.297, -0.27, 0.27, F + 0.05, F + 0.85, ENAMEL, "-z", 0.018)
    slab(T, -0.270, 0.270, -0.235, 0.25, F, F + 0.05, DARK, "-z+z")
    slab(T, -0.285, 0.285, -0.276, -0.27, F + 0.715, F + 0.835, GALV, "")
    ring_y(x0 + 0.46, 4.59, F + 0.41, [(0.185, 0.0), (0.185, -0.022), (0.150, -0.034), (0.135, -0.016)], GALV)
    ring_y(x0 + 0.46, 4.59, F + 0.41, [(0.135, -0.016), (0.09, -0.030), (0.0, -0.036)], DARK)
    ring_y(x0 + 0.60, 4.584, F + 0.775, [(0.030, 0.0), (0.028, -0.022), (0.0, -0.024)], ENAMEL, 16)
    slab(T, -0.24, -0.06, -0.279, -0.276, F + 0.745, F + 0.805, DARK, "")
    # cartons
    carton(x0 + 1.02, 4.62, F, 0.46, 0.36, 0.34, 6.0)
    carton(x0 + 1.00, 4.60, F + 0.342, 0.40, 0.30, 0.27, -11.0, flaps=True)
    carton(x0 + 0.40, 3.90, F, 0.42, 0.34, 0.40, 14.0)
    # shelves along the left wall
    ya, yb, dep = 1.35, 3.25, 0.36
    for y in (ya, yb):
        for xx in (x0 + 0.02, x0 + dep):
            P.box(xx, xx + 0.034, y, y + 0.034, F, 1.86, GALV, "-z")
    for z in (0.42, 0.92, 1.42):
        P.box(x0 + 0.015, x0 + dep + 0.04, ya - 0.05, yb + 0.09, z, z + 0.022, WOOD)
    labels = (RED, GREEN, "M_Rim_Door_B", ENAMEL, TAPE, CARD)
    for z, gap in ((0.442, 0.30), (0.942, 0.16), (1.442, 0.24)):
        y = ya + 0.06
        while y < yb - 0.05:
            r = rng.choice((0.085, 0.085, 0.062, 0.048))
            if rng.random() > gap:
                tin(x0 + rng.uniform(0.12, 0.27), y + r, z, r, r * rng.uniform(1.9, 2.3), rng.choice(labels))
                if r > 0.08 and rng.random() < 0.4:
                    tin(x0 + rng.uniform(0.13, 0.22), y + r, z + r * 2.32, 0.062, 0.13, rng.choice(labels))
            y += 2 * r + rng.uniform(0.01, 0.10)
    # a ladder on hooks along the right wall
    xl = x1 - 0.075
    for z in (1.36, 1.72):
        P.box(xl - 0.012, xl + 0.012, 0.9, 4.1, z - 0.032, z + 0.032, GALV)
    for i in range(11):
        P.tube([(xl, 1.05 + 0.29 * i, 1.36), (xl, 1.05 + 0.29 * i, 1.72)], 0.014, GALV, 8, cap=False)
    for y in (1.6, 3.5):
        P.box(xl - 0.03, x1, y, y + 0.02, 1.30, 1.327, GALV)
    # the bench at the back: a top on trestles, a vice, a box under it
    bx0, bx1, by0, by1 = x0 + 1.42, x1 - 0.12, 4.72, 5.28
    P.box(bx0, bx1, by0, by1, 0.86, 0.905, WOOD)
    for xx in (bx0 + 0.05, bx1 - 0.12):
        for y in (by0 + 0.04, by1 - 0.11):
            P.box(xx, xx + 0.07, y, y + 0.07, F, 0.86, WOOD, "-z+z")
        P.box(xx + 0.01, xx + 0.05, by0 + 0.08, by1 - 0.08, 0.30, 0.36, WOOD)
    vx = bx0 + 0.24
    P.box(vx - 0.06, vx + 0.06, by0 - 0.01, by0 + 0.16, 0.905, 0.95, "M_Rim_Iron")
    P.box(vx - 0.065, vx + 0.065, by0 - 0.02, by0 + 0.015, 0.95, 1.035, "M_Rim_Iron")
    P.box(vx - 0.065, vx + 0.065, by0 - 0.10, by0 - 0.065, 0.93, 1.035, "M_Rim_Iron")
    P.tube([(vx, by0 - 0.20, 0.965), (vx, by0, 0.965)], 0.012, "M_Rim_Iron", 8)
    P.tube([(vx - 0.09, by0 - 0.195, 0.93), (vx + 0.09, by0 - 0.195, 1.0)], 0.006, "M_Rim_Iron", 6)
    slab(turned(bx0 + 0.72, by0 + 0.26, 8.0), -0.23, 0.23, -0.10, 0.10, 0.905, 1.07, RED, "-z", 0.012)
    P.tube([(bx0 + 0.58, by0 + 0.24, 1.07), (bx0 + 0.60, by0 + 0.243, 1.12), (bx0 + 0.84, by0 + 0.277, 1.12), (bx0 + 0.86, by0 + 0.28, 1.07)], 0.009, GALV, 6)
    tin(bx1 - 0.18, by0 + 0.33, 0.905, 0.085, 0.18, GREEN)
    # a rolled carpet in the corner, and the tyres of the car before last
    P.tube([(x1 - 0.52, 4.35, F + 0.02), (x1 - 0.30, 4.62, 1.02), (x1 - 0.17, 4.80, 1.98)], 0.125, "M_Rim_Cloth_A", 14)
    for k in range(4):
        r = 0.30 + rng.uniform(-0.006, 0.006)
        c = (x1 - 0.66 + rng.uniform(-0.03, 0.03), 2.35 + rng.uniform(-0.03, 0.03), F + 0.192 * k)
        P.lathe([(r * 0.70, 0.02), (r * 0.80, 0.0), (r * 0.95, 0.012), (r + 0.010, 0.05), (r + 0.012, 0.095), (r + 0.010, 0.14), (r * 0.95, 0.178), (r * 0.80, 0.190), (r * 0.62, 0.175), (r * 0.60, 0.10), (r * 0.62, 0.02), (r * 0.70, 0.02)], DARK, 26, c)


def garages(n=6, w=2.75, D=5.4):
    """A row along +X, the doors in the plane y = 0 looking to -Y: precast posts and panels, a felted roof falling to the back."""
    rng = random.Random(60)
    P = Part()
    P.dirt = foot_dirt(0.7)
    L = n * w
    hf, hb, dh = 2.42, 2.16, 2.03
    zt = lambda y: hf + (hb - hf) * (y / D)
    # floor, back and end walls in panels 600 mm high with a groove between, posts between the bays
    P.box(-0.05, L + 0.05, -0.35, D + 0.05, -0.12, 0.035, CONC, "-z")
    for k in range(4):
        z0, z1 = 0.035 + 0.54 * k + 0.006, 0.035 + 0.54 * (k + 1) - 0.006
        for i in range(n):
            P.box(i * w + 0.07, (i + 1) * w - 0.07, D - 0.055, D, z0, min(z1, hb - .02), CONC, "")
        for x0, x1 in ((0.0, 0.055), (L - 0.055, L)):
            for a, b in ((0.10, D / 2 - .06), (D / 2 + .06, D - .08)):
                P.box(x0, x1, a, b, z0, min(z1, zt(b) - .02), CONC, "")
    # a skin inside the panels, so no daylight comes through their joints
    P.box(0.05, L - 0.05, D - 0.048, D - 0.030, 0.0, hb + 0.02, CONC, "-z")
    for x0 in (0.028, L - 0.046):
        for a, b in ((0.02, D / 3), (D / 3, 2 * D / 3), (2 * D / 3, D - 0.03)):
            P.box(x0, x0 + 0.018, a, b, 0.0, zt(b) + 0.02, CONC, "-z")
    P.box(0.05, L - 0.05, 0.145, 0.160, dh - 0.06, hf, CONC, "-z")
    for i in range(n + 1):
        for y in (0.0, D / 2 - .07, D - .1):
            if 0 < i < n and 0 < y < D - .2:
                continue
            P.box(max(-0.01, i * w - 0.09), min(L + .01, i * w + 0.09), y - (0.012 if y == 0 else 0), y + 0.14, 0.0, zt(y) - 0.02, CONC, "-z")
        if 0 < i < n:
            P.box(i * w - 0.03, i * w + 0.03, 0.14, D - .06, 0.035, 2.0, CONC, "-z")
    # beam over the doors, fascia, roof with rolled felt and a drip at the back
    P.box(-0.01, L + 0.01, 0.0, 0.14, dh + 0.04, hf - 0.02, CONC)
    P.box(-0.06, L + 0.06, -0.045, -0.018, hf - 0.16, hf + 0.055, WOOD)
    for a, b in ((-0.02, D + 0.12),):
        q = [(-0.08, a, zt(a) + .03), (L + .08, a, zt(a) + .03), (L + .08, b, zt(b) + .03), (-0.08, b, zt(b) + .03)]
        for i in range(24):
            for j in range(8):
                # its waves die away at the edge, or the felt dips under its own drip there
                s = lambda u, v: (-0.08 + (L + .16) * u, a + (b - a) * v, zt(a + (b - a) * v) + .038 + 0.012 * noise.noise((u * 19, v * 6, 2)) * min(1.0, 9.0 * min(u, 1 - u, v, 1 - v)))
                P.poly((s(i / 24, j / 8), s((i + 1) / 24, j / 8), s((i + 1) / 24, (j + 1) / 8), s(i / 24, (j + 1) / 8)), "M_City_RoofFelt")
        P.poly([(x, y, z - .05) for x, y, z in q[::-1]], WOOD)
        for (x0, y0, z0), (x1, y1, z1) in zip(q, q[1:] + q[:1]):
            # a metal trim: the felt's material is laid from above and would turn into stripes on an upright edge
            P.poly(((x0, y0, z0 - .05), (x1, y1, z1 - .05), (x1, y1, z1 + .008), (x0, y0, z0 + .008)), GALV)
    # doors
    for i in range(n):
        x0, x1 = i * w + 0.115, (i + 1) * w - 0.115
        mat = "M_Rim_Door_" + "ABCADB"[i]
        P.box(x0 - .03, x0, 0.03, 0.10, 0.035, dh + .04, GALV, "-z")
        P.box(x1, x1 + .03, 0.03, 0.10, 0.035, dh + .04, GALV, "-z")
        H, W = dh - 0.045, x1 - x0
        m = int(W / 0.105)
        up = i == 2
        bent = i == 4

        def pt(u, h, d):
            """u across, h up the leaf, d out of it (towards the street)."""
            if bent:
                d += 0.17 * math.exp(-((u - W * .62) / .38) ** 2 - ((h - 0.35) / .45) ** 2) * -1.0
            if up:                                                            # swung up under the roof, a hand's breadth out
                a = math.radians(83)
                return (x0 + u, 0.05 - (H - h) * math.cos(a) * 0 - 0.42 + h * math.sin(a) * 0 + (H - h) * 0 + (h * 0.96), dh - 0.10 - h * 0.05 - d)
            return (x0 + u, 0.055 - d, 0.045 + h)
        for k in range(m):
            a, b = W * k / m, W * (k + 1) / m
            r = 0.013
            us = [(a, 0), (a + .022, 0), (a + .034, r), (b - .012, r), (b, 0)]
            for (ua, da), (ub, db) in zip(us[:-1], us[1:]):
                hs = [0.10, 0.5, 0.95, 1.4, H - 0.10] if bent else [0.10, H - 0.10]
                for ha, hb_ in zip(hs[:-1], hs[1:]):
                    q = [pt(ua, ha, da), pt(ub, ha, db), pt(ub, hb_, db), pt(ua, hb_, da)]
                    P.poly(q if not up else q[::-1], mat)                         # swung up, its street side looks down
        for ha, hb_ in ((0.0, 0.10), (H - 0.10, H)):
            q = [pt(0, ha, .004), pt(W, ha, .004), pt(W, hb_, .004), pt(0, hb_, .004)]
            P.poly(q if not up else q[::-1], mat)
        # back of the leaf: only the open one shows it
        if up:
            P.poly([pt(0, 0, -.012), pt(W, 0, -.012), pt(W, H, -.012), pt(0, H, -.012)], mat)
        else:
            hx = W / 2 - 0.06
            q0, q1 = pt(hx, 0.98, 0.045), pt(hx + .12, 0.98, 0.045)
            P.box(q0[0], q1[0], q0[1] - .012, q0[1] + .04, 1.01, 1.035, GALV)
    lockup(P, 2 * w + 0.03, 3 * w - 0.03, D - 0.06)                                 # behind the open door
    return P, L, D, hf


def bin_store(W=5.4, D=3.1, H=1.8):
    """Brick on three sides and half of the fourth, brick-on-edge coping, a concrete floor. Origin at the front left corner, front at y = 0."""
    P = Part()
    P.dirt = foot_dirt(0.4)
    t = 0.215
    P.box(-0.05, W + 0.05, -0.05, D + 0.05, -0.1, 0.02, CONC, "-z")
    for x0, x1, y0, y1 in ((0, t, 0, D), (W - t, W, 0, D), (t, W - t, D - t, D), (t, 1.15, 0, t), (W - 1.15, W - t, 0, t)):
        P.box(x0, x1, y0, y1, 0.0, H, BRICK, "-z+z")
    rng = random.Random(9)
    for ax, ay, bx, by in ((0, 0, 0, D), (W - t, 0, W - t, D), (t, D - t, W - t, D - t), (t, 0, 1.15, 0), (W - 1.15, 0, W - t, 0)):
        L = math.hypot(bx - ax, by - ay)
        for i in range(int(L / 0.075)):
            s = i * 0.075
            if rng.random() < 0.035:
                continue
            z = H + rng.uniform(-.002, .002)
            if abs(by - ay) > abs(bx - ax):
                P.box(ax - .004, ax + t + .004, ay + s + .005, ay + s + .070, z, z + .103, BRICK, "-z")
            else:
                P.box(ax + s + .005, ax + s + .070, ay - .004, ay + t + .004, z, z + .103, BRICK, "-z")
    return P, W, D, H


def big_bin():
    """A four-wheeled refuse container of 1100 litres: tapered body with ribs, a hinged lid that never quite shuts."""
    P = Part()
    P.dirt = foot_dirt(1.2, 0.35)
    m = "M_City_WheelieBin"
    a0, a1, b0, b1, z0, z1 = 0.56, 0.66, 0.40, 0.50, 0.20, 1.22
    lo = [(-a0, -b0, z0), (a0, -b0, z0), (a0, b0, z0), (-a0, b0, z0)]
    hi = [(-a1, -b1, z1), (a1, -b1, z1), (a1, b1, z1), (-a1, b1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        P.poly((lo[i], lo[j], hi[j], hi[i]), m)
    P.poly(lo[::-1], m)
    for i in range(5):
        x = -0.42 + 0.21 * i
        for s in (-1, 1):
            y0, y1 = s * (b0 + .012), s * (b1 + .0)
            q = [(x - .02, y0 + s * .012, z0 + .05), (x + .02, y0 + s * .012, z0 + .05), (x + .024, y1 + s * .004, z1 - .1), (x - .024, y1 + s * .004, z1 - .1)]
            P.poly(q if s < 0 else q[::-1], m)
    P.box(-a1 - .02, a1 + .02, -b1 - .025, b1 + .025, z1 - .035, z1 + .02, m)
    tilt = 0.10
    top = lambda x, y: z1 + .03 + tilt * (0.5 - y / (2 * b1)) + 0.055 * math.cos(x / a1 * 1.4) * 0.6
    for i in range(8):
        x0, x1 = -a1 - .03 + (2 * a1 + .06) * i / 8, -a1 - .03 + (2 * a1 + .06) * (i + 1) / 8
        P.poly(((x0, -b1 - .05, top(x0, -b1)), (x1, -b1 - .05, top(x1, -b1)), (x1, b1 + .03, top(x1, b1)), (x0, b1 + .03, top(x0, b1))), m)
        P.poly(((x0, -b1 - .05, top(x0, -b1) - .05), (x1, -b1 - .05, top(x1, -b1) - .05), (x1, -b1 - .05, top(x1, -b1)), (x0, -b1 - .05, top(x0, -b1))), m)
        P.poly(((x0, b1 + .03, top(x0, b1) - .02), (x0, -b1 - .05, top(x0, -b1) - .05), (x1, -b1 - .05, top(x1, -b1) - .05), (x1, b1 + .03, top(x1, b1) - .02)), "M_City_Rubber")
    for sx in (-1, 1):
        q = [(sx * (a1 + .03), -b1 - .05, top(sx * a1, -b1) - .05), (sx * (a1 + .03), b1 + .03, top(sx * a1, b1) - .02), (sx * (a1 + .03), b1 + .03, top(sx * a1, b1)), (sx * (a1 + .03), -b1 - .05, top(sx * a1, -b1))]
        P.poly(q if sx > 0 else q[::-1], m)
        P.tube([(sx * (a1 + .02), -.25, z1 - .12), (sx * (a1 + .09), -.25, z1 - .12), (sx * (a1 + .09), .25, z1 - .12), (sx * (a1 + .02), .25, z1 - .12)], .014, GALV, 6)
        for sy in (-1, 1):
            c = (sx * 0.46, sy * 0.30)
            P.box(c[0] - .03, c[0] + .03, c[1] - .035, c[1] + .035, .13, .21, GALV)
            w = [(c[0] - .022, c[1] + .1 * math.cos(math.tau * k / 14), .1 + .1 * math.sin(math.tau * k / 14)) for k in range(14)]
            for k in range(14):
                u, v = w[k], w[(k + 1) % 14]
                P.poly(((u[0], u[1], u[2]), (v[0], v[1], v[2]), (v[0] + .044, v[1], v[2]), (u[0] + .044, u[1], u[2])), "M_City_Rubber")
            P.poly(w[::-1], "M_City_Rubber")
            P.poly([(x + .044, y, z) for x, y, z in w], "M_City_Rubber")
    return P


def knee_rail(broken=False):
    """One 2 m bay: a post at x = 0 and the rail to the next, set on its corner so nobody sits on it."""
    P = Part()
    P.dirt = foot_dirt(0.3, 0.5)
    L = 2.0
    h = 0.050
    P.box(-.05, .05, -.05, .05, -.25, 0.36, WOOD, "-z+z")
    P.poly(((-.05, -.05, .36), (0, -.05, .41), (0, .05, .41), (-.05, .05, .36)), WOOD)
    P.poly(((0, -.05, .41), (.05, -.05, .36), (.05, .05, .36), (0, .05, .41)), WOOD)
    P.poly(((-.05, -.05, .36), (.05, -.05, .36), (0, -.05, .41)), WOOD)
    P.poly(((.05, .05, .36), (-.05, .05, .36), (0, .05, .41)), WOOD)
    parts = [((-.02, 0, .405), (L + .02, 0, .405))] if not broken else [((-.02, 0, .405), (0.86, .02, .33)), ((L + .02, 0, .405), (1.05, .16, .05))]
    for a, b in parts:
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized()
        u = s.cross(d)
        ring = [s * h, u * h, s * -h, u * -h]
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            P.poly((b + p, b + q, a + q, a + p), WOOD)                     # wound so that they look outwards: once one saw into the rail
        P.poly([a + r for r in ring], WOOD)
        P.poly([b + r for r in ring[::-1]], WOOD)
    P.f = [f for f in P.f]
    return P


def drying_post():
    P = Part()
    P.dirt = foot_dirt(0.25, 0.6)
    P.lathe([(0.034, -.2), (0.034, 2.05), (0.0, 2.07)], GALV, 12)
    P.lathe([(0.11, -.02), (0.10, 0.03), (0.036, 0.05)], CONC, 12, smooth=False)
    P.tube([(-.62, 0, 1.98), (.62, 0, 1.98)], .021, GALV, 8)
    for x in (-.55, -.2, .2, .55):
        P.tube([(x, 0, 1.96), (x, .02, 1.92), (x, .045, 1.93), (x, .05, 1.96)], .005, GALV, 5)
    return P


def bench():
    P = Part()
    P.dirt = foot_dirt(0.4, 0.6)
    for x in (-.68, .68):
        P.box(x - .05, x + .05, -.21, .21, -.05, .30, CONC, "-z")
        P.box(x - .05, x + .05, -.24, .24, .30, .39, CONC)
        P.box(x - .05, x + .05, .16, .25, .39, .82, CONC, "-z")
    for y in (-.19, -.045, .10):
        P.box(-.9, .9, y - .06, y + .06, .39, .432, WOOD)
    for z in (.53, .70):
        P.box(-.9, .9, .125, .16, z - .06, z + .06, WOOD)
    return P


def lines(posts):
    """Washing lines between the drying posts, in world space, with a few forgotten pegs."""
    rng = random.Random(4)
    P = Part()
    for a, b in ((0, 1), (2, 3)):
        (ax, ay, az), (bx, by, bz) = posts[a], posts[b]
        d = Vector((bx - ax, by - ay, 0)).normalized()
        s = Vector((-d.y, d.x, 0))
        for o in (-.55, -.2, .2, .55):
            if rng.random() < .2:
                continue
            p0, p1 = Vector((ax, ay, az + 1.94)) + s * o, Vector((bx, by, bz + 1.94)) + s * o
            sag = rng.uniform(.06, .22)
            pt = lambda t: p0.lerp(p1, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
            P.tube([pt(i / 14) for i in range(15)], .0022, "M_City_SignWhite", 4)
            for _ in range(rng.randint(0, 4)):
                q = pt(rng.uniform(.08, .92))
                P.box(q.x - .006, q.x + .006, q.y - .004, q.y + .004, q.z - .055, q.z + .018, WOOD)
    return P


WHITE, RED, BLACK = "M_City_SignWhite", "M_City_SignRed", "M_City_SignBlack"
COUNCIL = "Graybridge City Council"


def sign(w, h, lines_, field, border=None, posts=0.0, frame_=False):
    """A flat sign, its face looking to -Y, centred on x = 0, z = 0. lines_: (text, letter height, z, material, width)."""
    P = Part()
    P.dirt = lambda p: 0.2
    r = 0.022
    rim = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        rim += [(cx + r * math.cos(math.radians(a0 + 30 * k)), cz + r * math.sin(math.radians(a0 + 30 * k))) for k in range(4)]
    P.poly([(x, 0.0, z) for x, z in rim[::-1]][::-1], field)
    P.poly([(x, 0.003, z) for x, z in rim][::-1], GALV)
    for (x0, z0), (x1, z1) in zip(rim, rim[1:] + rim[:1]):
        P.poly(((x0, 0.0, z0), (x0, 0.003, z0), (x1, 0.003, z1), (x1, 0.0, z1)), GALV)
    flat = lambda x0, x1, z0, z1, y, mat: P.poly(((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)), mat)
    if border:
        t, m = 0.010, 0.012
        for x0, x1, z0, z1 in ((-w / 2 + m, w / 2 - m, h / 2 - m - t, h / 2 - m), (-w / 2 + m, w / 2 - m, -h / 2 + m, -h / 2 + m + t),
                               (-w / 2 + m, -w / 2 + m + t, -h / 2 + m + t, h / 2 - m - t), (w / 2 - m - t, w / 2 - m, -h / 2 + m + t, h / 2 - m - t)):
            flat(x0, x1, z0, z1, -.0006, border)
    for text, size, z, mat, width in lines_:
        if text == "#":                                                     # a coloured band behind the words: size its height
            flat(-w / 2 + .012, w / 2 - .012, z - size / 2, z + size / 2, -.0005, mat)
        else:
            K.lettering(P, text, size, (0, -0.0008, z), mat, right=(1, 0, 0), up=(0, 0, 1), proud=0.0004, width=width)
    if posts:
        for x in ((-w / 2 + .10, w / 2 - .10) if w > .5 else (0.0,)):
            P.tube([(x, .035, -posts), (x, .035, h / 2 + .03)], .030, GALV, 12)
            for z in (-h / 4, h / 4):
                P.box(x - .045, x + .045, .003, .012, z - .014, z + .014, GALV)
    if frame_:                                                              # a folding steel frame weighed down with a sandbag
        b = -h / 2 - 0.22
        for x in (-w / 2 + .05, w / 2 - .05):
            P.tube([(x, .012, h / 2 - .02), (x, .012, -h / 2), (x, -.03, b)], .012, GALV, 8)
            P.tube([(x, .016, h / 2 - .06), (x, .56, b)], .012, GALV, 8)
        P.tube([(-w / 2 + .05, .56, b + .02), (w / 2 - .05, .56, b + .02)], .010, GALV, 8)
        P.tube([(-w / 2 + .05, -.02, b + .05), (w / 2 - .05, -.02, b + .05)], .010, GALV, 8)
        q = lambda u, v: (-.24 + .48 * u, .36 + .30 * v, b + .015 + .13 * max(0, math.sin(math.pi * u)) ** .5 * max(0, math.sin(math.pi * v)) ** .6 + .012 * noise.noise((u * 5, v * 5, 1)))
        for i in range(10):
            for j in range(6):
                P.poly((q(i / 10, j / 6), q((i + 1) / 10, j / 6), q((i + 1) / 10, (j + 1) / 6), q(i / 10, (j + 1) / 6)), "M_Rim_Card", smooth=True)
    return P


def swings(G):
    """The play area's swing frame, in world space: it stood along the hole's radius, and the ground under its inner legs is
    gone. The frame has tipped on its outer legs; the seats hang plumb over the drop, one by a single chain."""
    rng = random.Random(12)
    P = Part()
    P.dirt = lambda p: 0.15
    L, n, t, _ = R.lip_near(G, *R.SWING)
    paint, chain, seat = "M_Rim_Door_B", GALV, "M_City_Rubber"
    base = L - n * 1.55 + Vector((0, 0, -0.02))
    down = math.radians(11.5)
    ax = (n * math.cos(down) - Vector((0, 0, 1)) * math.sin(down)).normalized()      # along the beam, over the hole
    up = (Vector((0, 0, 1)) * math.cos(down) + n * math.sin(down)).normalized()
    at = lambda s, w, h: base + ax * s + t * w + up * h
    H, S = 2.35, 3.1
    P.tube([at(-.12, 0, H), at(S + .12, 0, H)], .038, paint, 12)
    for s, foot in ((0.0, .22), (S, .26)):
        for w in (-1, 1):
            P.tube([at(s, w * .82, -.18 if s else -.10), at(s, w * .06, H - .01)], .028, paint, 10)
            c = at(s, w * .83, -.16)
            if s:                                                            # the inner feet came out of the ground with their concrete
                P.hull([c + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1.3))).normalized() * rng.uniform(.13, .20) for _ in range(18)], "M_HC_BrokenCore")
        P.tube([at(s, -.44, 1.08), at(s, .44, 1.08)], .018, paint, 8)
    for s, length, broken in ((0.98, 1.72, False), (2.12, 1.70, True)):
        top = [at(s - .23, 0, H - .04), at(s + .23, 0, H - .04)]
        ends = []
        for k, a in enumerate(top):
            b = a + Vector((0, 0, -length))
            if broken and k == 1:                                            # this one has let go: its end hangs from the seat
                P.tube([a, a + Vector((0, 0, -.16))], .006, chain, 5)
                continue
            m = 26
            for i in range(m):                                               # links, turned a quarter each
                p, q = a.lerp(b, i / m), a.lerp(b, (i + .82) / m)
                o = (t if i % 2 else n) * .009
                P.tube([p + o, q + o], .0035, chain, 4)
                P.tube([p - o, q - o], .0035, chain, 4)
            ends.append(b)
        if broken:
            c = ends[0] + Vector((0, 0, -.22))
            f = (n * .25 + Vector((0, 0, -1))).normalized()
            s2 = t
        else:
            c = (ends[0] + ends[1]) / 2 + Vector((0, 0, -.02))
            f = (ends[1] - ends[0]).normalized()
            s2 = t
        g = f.cross(s2).normalized()
        q = lambda a, b, h: c + f * a + s2 * b + g * h
        for i in range(6):
            u0, u1 = -.23 + .46 * i / 6, -.23 + .46 * (i + 1) / 6
            z0, z1 = -.05 * (1 - (u0 / .23) ** 2), -.05 * (1 - (u1 / .23) ** 2)
            P.poly((q(u0, -.085, z0), q(u1, -.085, z1), q(u1, .085, z1), q(u0, .085, z0)), seat, smooth=True)
            P.poly((q(u0, .085, z0 - .016), q(u1, .085, z1 - .016), q(u1, -.085, z1 - .016), q(u0, -.085, z0 - .016)), seat, smooth=True)
            P.poly((q(u0, -.085, z0 - .016), q(u1, -.085, z1 - .016), q(u1, -.085, z1), q(u0, -.085, z0)), seat)
            P.poly((q(u1, .085, z1 - .016), q(u0, .085, z0 - .016), q(u0, .085, z0), q(u1, .085, z1)), seat)
    return P


# ------------------------------------------------------------------ the layout
# ------------------------------------------------------------------ what the ground leaves open
def path_sides(surf, step=0.125):
    """The narrow upright edge between lawn and path, in earth. td_rim_ground.py draws a step only where the lawn stands higher, and its picture
    shows concrete there; where feet have worn the lawn lower than the path one saw through the ground to the sky."""
    P = Part()
    P.dirt = lambda p: 0.5
    paths = [p for k, p in R.REGIONS if k == R.PATH]
    for poly in paths:
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            L = math.hypot(bx - ax, by - ay)
            tx, ty = (bx - ax) / L, (by - ay) / L
            ox, oy = ty, -tx                                                  # outward of a counter-clockwise rectangle
            n, last = int(math.ceil(L / step)), None
            for i in range(n + 1):
                s = L * i / n
                x, y, now = ax + tx * s, ay + ty * s, None
                # a little off the corner points, or a ray meets the end of the side itself
                qx, qy = ax + tx * min(max(s, 0.01), L - 0.01), ay + ty * min(max(s, 0.01), L - 0.01)
                if R.region_at(qx + ox * 0.02, qy + oy * 0.02)[0] == R.GRASS and R.region_at(qx - ox * 0.02, qy - oy * 0.02)[0] == R.PATH:
                    zi, zo = surf.z(qx - ox * 0.02, qy - oy * 0.02), surf.z(qx + ox * 0.02, qy + oy * 0.02)
                    if zi is not None and zo is not None and abs(zi - zo) < 0.15:
                        now = (x, y, zi, zo, s)
                if last and now:
                    up = (last[3] - last[2]) + (now[3] - now[2]) > 0          # the lawn is the higher one: the side looks to the path
                    k = -0.004 if up else 0.004
                    (x0, y0, a0, b0, s0), (x1, y1, a1, b1, s1) = last, now
                    q = [(x0 + ox * k, y0 + oy * k, min(a0, b0) - 0.03), (x1 + ox * k, y1 + oy * k, min(a1, b1) - 0.03), (x1 + ox * k, y1 + oy * k, max(a1, b1)), (x0 + ox * k, y0 + oy * k, max(a0, b0))]
                    uv = [(s0, q[0][2]), (s1, q[1][2]), (s1, q[2][2]), (s0, q[3][2])]
                    P.poly(q[::-1] if up else q, "M_Rim_SoilUV", uv[::-1] if up else uv)
                last = now
    return P


def turf_lips(mesh, rng):
    """Turf hangs a finger's breadth over every crack. The walls under the broken lawn begin 1 to 2 cm out from its edge (PROFILE in td_rim_ground.py),
    and through that slit one saw the sky, a thin blue line along each crack."""
    P = Part()
    P.dirt = lambda p: 0.42
    tops, near = ("M_Rim_Grass", "M_Rim_Soil", "M_Rim_Path", "M_Rim_Asphalt"), lambda p: (round(p[0], 3), round(p[1], 3))
    has, rims = {}, []
    for f, m in zip(mesh.f, mesh.m):
        if m in tops:
            for i, j in zip(f, f[1:] + f[:1]):
                a, b = mesh.v[i], mesh.v[j]
                has.setdefault((near(a), near(b)), []).append((a[2] + b[2]) / 2)
                if m in tops[:2]:
                    rims.append((a, b, m))
    # a neighbour at the same height closes an edge; the floor of a crack, further down, does not
    rims = [(a, b, m) for a, b, m in rims if near(a) != near(b) and all(abs(z - (a[2] + b[2]) / 2) > 0.045 for z in has.get((near(b), near(a)), ()))]
    # and none along an edge that stands: where a crack came out at the hole such a lip was a pole of earth as high as a man
    rims = [(a, b, m) for a, b, m in rims if abs(a[2] - b[2]) < max(0.12, 1.5 * math.hypot(a[0] - b[0], a[1] - b[1]))]
    out = {}                                                                  # which way is out at each corner: the mean of its two edges
    for a, b, _ in rims:
        L = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
        for p in (a, b):
            k = out.setdefault((round(p[0], 3), round(p[1], 3), round(p[2], 2)), [0.0, 0.0, rng.uniform(0.022, 0.036), rng.uniform(0.004, 0.013)])
            k[0] += (b[1] - a[1]) / L
            k[1] -= (b[0] - a[0]) / L

    def ring(p):
        x, y, w, s = out[(round(p[0], 3), round(p[1], 3), round(p[2], 2))]
        L = max(0.6, math.hypot(x, y))
        x, y = x / L, y / L
        return (p[0], p[1], p[2]), (p[0] + x * w, p[1] + y * w, p[2] - s), (p[0] + x * w * 0.86, p[1] + y * w * 0.86, p[2] - s - 0.026)
    for a, b, m in rims:
        (a0, a1, a2), (b0, b1, b2) = ring(a), ring(b)
        P.poly((a0, a1, b1, b0), m)
        P.poly((a1, a2, b2, b1), m)
    return P


def packer():
    """Six boards on top of each other, their upper side at z = 0: what holds a fence's foot where the ground falls away under it."""
    rng = random.Random(12)
    P = Part()
    P.dirt = lambda p: 0.4
    for k in range(6):
        a, dx, dy = math.radians(rng.uniform(-6, 6)), rng.uniform(-.02, .02), rng.uniform(-.015, .015)
        c, s, w, d, z = math.cos(a), math.sin(a), 0.15 + rng.uniform(-.015, .02), 0.055 + rng.uniform(0, .012), -0.05 * k
        ring = [(dx + u * c - v * s, dy + u * s + v * c) for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            P.poly(((x0, y0, z - 0.048), (x1, y1, z - 0.048), (x1, y1, z), (x0, y0, z)), WOOD)
        P.poly([(x, y, z) for x, y in ring], WOOD)
    return P


def packed(surf):
    """Where a foot of the fence (TD_Rim_Layout.json; its feet lie across it, see heras() in td_city_lowbank.py) has air under one end."""
    rng, out = random.Random(13), []
    with open(os.path.join(R.OUT, "TD_Rim_Layout.json")) as f:
        panels = json.load(f)["batches"]["SM_City_Heras"]
    for x, y, z, pitch, yaw, roll, _ in panels:
        if abs(pitch) > 12 or abs(roll) > 12:                              # those that hang over the edge
            continue
        a, p, r = (math.radians(q) for q in (yaw, pitch, roll))
        for along, half in ((175.0, 25.0), (-173.0, 22.0)):
            cx, cy, cz = x + along * math.cos(a) * math.cos(p), y + along * math.sin(a) * math.cos(p), z + along * math.sin(p)
            for side in (-1, 1):
                qx, qy, qz = cx - math.sin(a) * half * side, cy + math.cos(a) * half * side, cz - side * half * math.sin(r)
                g = surf.z(qx / 100.0, -qy / 100.0)
                if g is not None and 2.5 < qz - g * 100.0 < 28.0:
                    out.append([round(qx, 1), round(qy, 1), round(qz + 0.6, 1), round(pitch, 2), round(yaw + rng.uniform(-8, 8), 1), round(roll, 2), 1.0])
    return out


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    G, ground, surf = R.finished()
    if "lips" in sys.argv:                   # they alone, after td_rim_ground.py -- crust
        print("@@JSON@@" + json.dumps({"props": save(turf_lips(ground, random.Random(14)), "SM_Rim_TurfLips")}))
        return
    rng = random.Random(1964)
    B, rep = {}, {}

    def put(name, x, y, yaw=0.0, z=None, scale=1.0, roll=0.0, pitch=0.0, r=0.1):
        z = surf.near(x, y, r) if z is None else z
        if z is None:
            return False
        a = math.radians(yaw)
        B.setdefault(name, []).append(R.ue_tf((x, y, z), R.frame((math.cos(a), math.sin(a), math.tan(math.radians(pitch))), roll=roll), scale))
        return True
    P, L, D, H = garages()
    rep["Garages"] = save(P, "SM_Rim_Garages", [(-0.1, 5.5, -0.02, D, 0, H), (8.25, L + .1, -0.02, D, 0, H), (5.5, 8.25, 2.2, D, 0, H), (5.5, 5.95, 1.25, 2.2, 0, 1.95), (5.5, 8.25, -.4, 2.2, 1.95, H)])
    put("SM_Rim_Garages", -2.6, 16.8, 90.0, z=0.0)
    P, W, D, H = bin_store()
    t = 0.215
    rep["BinStore"] = save(P, "SM_Rim_BinStore", [(0, t, 0, D, 0, H + .1), (W - t, W, 0, D, 0, H + .1), (t, W - t, D - t, D, 0, H + .1), (t, 1.15, 0, t, 0, H + .1), (W - 1.15, W - t, 0, t, 0, H + .1)])
    zb = surf.z(21.0, 72.8)
    put("SM_Rim_BinStore", 18.7, 71.6, 0.0, z=zb)
    rep["BigBin"] = save(big_bin(), "SM_Rim_BigBin", [(-.68, .68, -.52, .52, 0, 1.3)])
    for x, y, a in ((19.75, 73.9, 3.0), (21.35, 73.85, -2.0), (22.95, 74.0, 182.0), (25.0, 72.2, 24.0), (8.6, 31.9, 96.0)):
        put("SM_Rim_BigBin", x, y, a)
    rep["KneeRail_A"] = save(knee_rail(), "SM_Rim_KneeRail_A", [(-.05, 2.0, -.06, .06, 0, .45)])
    rep["KneeRail_B"] = save(knee_rail(True), "SM_Rim_KneeRail_B")

    def rail(ax, ay, bx, by, skip=()):
        LL = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        n = int(LL / 2.0)
        for i in range(n):
            x, y = ax + (bx - ax) * i * 2.0 / LL, ay + (by - ay) * i * 2.0 / LL
            xe, ye = x + (bx - ax) * 2.0 / LL, y + (by - ay) * 2.0 / LL
            if any(a < (x + xe) / 2 < b for a, b in skip) or R.region_at((x + xe) / 2, (y + ye) / 2)[0] != R.GRASS:
                continue
            z0, z1 = surf.z(x, y), surf.z(xe, ye)
            if z0 is None or z1 is None or abs(z0 - z1) > 0.25 or min(z0, z1) < -0.6:
                continue
            q = rng.random()
            if q < 0.05:
                continue
            put("SM_Rim_KneeRail_B" if q < 0.11 else "SM_Rim_KneeRail_A", x, y, yaw, z=z0, pitch=math.degrees(math.atan2(z1 - z0, 2.0)), roll=rng.gauss(0, 1.6))
    for y in (64.05, 70.55):
        rail(-20.0, y, 104.0, y, skip=((14.4, 24.0), (63.4, 66.4)) if y < 66 else ((17.2, 28.4), (63.2, 66.6)))
    rail(9.65, 34.4, 9.65, 64.0)
    rail(28.4, 33.15, 50.6, 33.15)
    rail(15.8, 23.75, 25.6, 23.75)
    rail(103.4, 1.2, 103.4, 11.4)
    rep["DryingPost"] = save(drying_post(), "SM_Rim_DryingPost", [(-.05, .05, -.05, .05, 0, 2.0)])
    posts = []
    for x, y in ((36.8, 19.4), (43.6, 19.9), (36.5, 26.6), (43.3, 27.3)):
        z = surf.near(x, y)
        posts.append((x, y, z))
        put("SM_Rim_DryingPost", x, y, 94.0 + rng.uniform(-3, 3), z=z, roll=rng.gauss(0, 1.5))
    rep["WashingLines"] = save(lines(posts), "SM_Rim_WashingLines")
    signs = {
        "Danger": sign(.60, .45, [("#", .150, .125, RED, 0), ("DANGER", .125, .125, WHITE, .46), ("KEEP OUT", .110, -.045, BLACK, .50), (COUNCIL, .040, -.165, BLACK, .44)], WHITE, RED),
        "Footpath": sign(.60, .45, [("FOOTPATH", .115, .095, WHITE, .50), ("CLOSED", .115, -.040, WHITE, .40), (COUNCIL, .038, -.165, WHITE, .42)], RED, WHITE),
        "FootpathFrame": sign(.60, .45, [("FOOTPATH", .115, .095, WHITE, .50), ("CLOSED", .115, -.040, WHITE, .40), (COUNCIL, .038, -.165, WHITE, .42)], RED, WHITE, frame_=True),
        "Road": sign(1.05, .75, [("ROAD", .24, .165, WHITE, .62), ("CLOSED", .24, -.105, WHITE, .84), (COUNCIL, .055, -.285, WHITE, .62)], RED, WHITE, frame_=True),
        "BallGames": sign(.61, .38, [("NO", .090, .110, BLACK, .2), ("BALL GAMES", .090, .010, BLACK, .50), (COUNCIL, .040, -.115, BLACK, .44)], WHITE, BLACK, posts=1.75)}
    for nm, part in signs.items():
        solid = {"Road": [(-.52, .52, -.04, .34, -.60, .37)], "FootpathFrame": [(-.30, .30, -.04, .34, -.44, .22)],      # nobody walks through them
                 "BallGames": [(-.24, -.17, .0, .07, -1.75, .22), (.17, .24, .0, .07, -1.75, .22), (-.30, .30, -.01, .02, -.19, .19)]}
        rep["Sign_" + nm] = save(part, "SM_Rim_Sign_" + nm, solid.get(nm))
    for nm, x, y, a, h in (("Road", 58.6, 0.12, 4.0, .595), ("Road", 64.35, -0.52, -13.0, .595), ("FootpathFrame", 104.9, 2.2, 3.0, .445), ("FootpathFrame", 50.6, 14.65, -88.0, .445),
                           ("FootpathFrame", 104.9, 61.6, 183.0, .445), ("BallGames", 30.2, 3.4, 0.0, 1.75), ("BallGames", 37.6, 32.4, 180.0, 1.75), ("BallGames", 111.0, 14.5, 90.0, 1.75),
                           ("BallGames", 4.0, 61.8, 180.0, 1.75)):
        z = surf.near(x, y, .15)
        if y < 0:
            z = float(R.pave_top(R.np.array(x), R.np.array(y)))
        put("SM_Rim_Sign_" + nm, x, y, a, z=z + h, roll=rng.gauss(0, .8))
    rep["Swings"] = save(swings(G), "SM_Rim_Swings")
    rep["Bench"] = save(bench(), "SM_Rim_Bench", [(-.9, .9, -.24, .25, 0, .43), (-.9, .9, .12, .25, .43, .8)])
    for x, y, a in ((25.3, 20.2, -90.0), (28.6, 29.8, 90.0), (-10.1, 47.0, -90.0), (106.6, 9.5, 90.0), (50.5, 71.5, 180.0), (103.1, 55.2, -90.0)):
        put("SM_Rim_Bench", x, y, a, roll=rng.gauss(0, 1.0))
    for x, y, a in ((-14.0, 70.9, 0.0), (12.0, 70.9, 0.0), (44.0, 70.9, 0.0), (98.5, 70.9, 0.0), (9.4, 45.0, 90.0), (15.0, 15.95, 180.0), (34.2, 58.0, 0.0)):
        put("SM_City_Lamp", x, y, a, roll=rng.gauss(0, .5))
    for x, y, a in ((-10.0, 64.9, 0), (6.0, 64.9, 0), (36.0, 64.9, 0), (60.0, 69.7, 0), (92.0, 69.7, 0), (19.2, 30.4, 90), (19.2, 52.0, 90), (36.4, 44.6, 90), (6.4, 25.0, 0)):
        put("SM_City_Gully", x, y, a, z=(surf.near(x, y) or 0.0))
    rep["PathSides"] = save(path_sides(surf), "SM_Rim_PathSides")
    rep["TurfLips"] = save(turf_lips(ground, random.Random(14)), "SM_Rim_TurfLips")
    rep["Packer"] = save(packer(), "SM_Rim_Packer")
    B["SM_Rim_Packer"] = packed(surf)
    with open(os.path.join(R.OUT, "TD_Rim_Estate.json"), "w") as f:
        json.dump({"note": "THE DROP: the estate's outdoor furniture, Unreal cm [x, y, z, pitch, yaw, roll, scale]; made by blender/td_rim_estate.py",
                   "batches": B, "world": ["SM_Rim_WashingLines", "SM_Rim_Swings", "SM_Rim_PathSides", "SM_Rim_TurfLips"]}, f)
    print("@@JSON@@" + json.dumps({"inside_out": WRONG, "props": rep, "counts": {k: len(v) for k, v in B.items()}}))


if __name__ == "__main__":
    main()
