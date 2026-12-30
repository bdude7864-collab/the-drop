# ==========================================================================
#  THE DROP  -  what the street trees stand in (Blender 5.3)
#    blender -b --factory-startup -P blender/td_tree_pits.py   ->  export/plants/SM_Plant_Pit*.fbx, SM_Plant_LiftSlab.fbx
#  All 1.2 m square, set on the pavement's top (z = 0 here), at most 5 cm proud of it, the road side -Y:
#    PitGrille   a cast-iron grille in two halves in its frame, soil and rubbish under it, one half rocked up by the roots
#    PitGravel   resin-bound gravel, worn hollow and broken away round the bole, a kerb of granite setts
#    PitSoil     bare trodden earth in a concrete edging, a dog's path across one corner
#  Cigarette ends, a crushed cup lid and bottle tops lie in all three. LiftSlab: one 600 mm paving slab, 65 mm thick, to be laid tilted
#  on the paving's own grid beside a tree whose roots have come up. Materials: M_Plant_Iron, M_Plant_Soil, M_Plant_Gravel,
#  M_Plant_Sett, M_Plant_Bits (its colour is the vertex colour), M_City_Paving and M_HC_Concrete.
# ==========================================================================
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_tree_lib as t  # noqa: E402
import td_tree_planes as tp  # noqa: E402

H = 0.6
SLOT = {"M_Plant_Iron": 0, "M_Plant_Soil": 1, "M_Plant_Gravel": 2, "M_Plant_Sett": 3, "M_Plant_Bits": 4, "M_City_Paving": 5, "M_HC_Concrete": 6}


def box(M, c, s, slot, col=(0.5, 0.5, 0.5, 0), yaw=0.0, tilt=(0.0, 0.0), bevel=0.0, uvs=1.0, bottom=False):
    """A box with its own flat normals; bevel cuts a narrow lighter-catching edge round the top."""
    x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
    b = min(bevel, x * 0.4, y * 0.4, z)
    P = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z - b), (x, -y, z - b), (x, y, z - b), (-x, y, z - b),
         (-x + b, -y + b, z), (x - b, -y + b, z), (x - b, y - b, z), (-x + b, y - b, z)]
    Q = [(8, 9, 10, 11), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if b > 0:
        Q += [(4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11)]
    if bottom:
        Q.append((3, 2, 1, 0))
    P = np.array(P, float)
    cy, sy = math.cos(yaw), math.sin(yaw)
    Rz = np.array(((cy, -sy, 0), (sy, cy, 0), (0, 0, 1)))
    cx, sx, cz, sz = math.cos(tilt[0]), math.sin(tilt[0]), math.cos(tilt[1]), math.sin(tilt[1])
    Rx = np.array(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    Ry = np.array(((cz, 0, sz), (0, 1, 0), (-sz, 0, cz)))
    R = Rz @ Rx @ Ry
    W = P @ R.T + np.asarray(c, float)
    for q in Q:
        v = W[list(q)]
        n = t.unit(np.cross(v[1] - v[0], v[2] - v[0]))
        k = int(np.argmax(np.abs(n)))
        uv = np.delete(v, k, axis=1) * uvs
        M.add(v, np.tile(n, (4, 1)), uv, np.tile(col, (4, 1)), [(0, 1, 2), (0, 2, 3)], slot)


def field(M, fz, slot, half=H, n=26, uvs=1.0 / 1.2, col=(0.5, 0.5, 0.5, 0), hole=None):
    """A square sheet, height fz(x, y), smooth normals."""
    g = np.linspace(-half, half, n + 1)
    X, Y = np.meshgrid(g, g)
    Z = fz(X, Y)
    G = np.stack([X, Y, Z], -1)
    nn = t.unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    f = []
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            if hole is not None and math.hypot(g[i] + half / n, g[j] + half / n) < hole:
                continue
            f += [(a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1)]
    M.add(G.reshape(-1, 3), nn.reshape(-1, 3), G.reshape(-1, 3)[:, :2] * uvs + 0.5, np.tile(col, ((n + 1) ** 2, 1)), f, slot)


def bits(M, rng, z, n, slot=4, spread=0.56, keep=0.24):
    """Cigarette ends, filters browned, and a few bottle tops."""
    for _ in range(n):
        while True:
            x, y = rng.normal(0, 0.32, 2)
            if max(abs(x), abs(y)) < spread and math.hypot(x, y) > keep:
                break
        a = rng.uniform(0, 6.28)
        d = np.array((math.cos(a), math.sin(a), rng.normal(0, 0.08)))
        c = np.array((x, y, z(x, y) + 0.0035))
        ln = rng.uniform(0.010, 0.017)
        paper = np.array((0.42, 0.40, 0.35)) * rng.uniform(0.55, 1.0)
        filt = np.array((0.36, 0.20, 0.09)) * rng.uniform(0.6, 1.0)
        tp.tube_simple(M, [c - d * ln, c + d * 0.002], [0.0037, 0.0037], slot, (*filt, 0), 6)
        tp.tube_simple(M, [c + d * 0.002, c + d * 0.002 + d * rng.uniform(0.003, 0.016)], [0.0037, 0.0033], slot, (*paper, 0), 6)
    for _ in range(3):
        x, y = rng.uniform(-0.5, 0.5, 2)
        if math.hypot(x, y) < keep:
            continue
        c = np.array((x, y, z(x, y)))
        col = [(0.35, 0.30, 0.12, 0), (0.30, 0.03, 0.02, 0), (0.03, 0.09, 0.05, 0)][int(rng.integers(3))]
        tp.tube_simple(M, [c, c + np.array((0.0004, 0.0003, 0.006))], [0.0158, 0.0135], slot, col, 14)


def bumps(seed, amp, scale):
    return lambda X, Y: amp * t.fbm3(np.stack([X, Y, np.full_like(X, 0.3)], -1), seed, 4, scale)


def grille():
    rng = np.random.default_rng(3)
    M = t.Mesh()
    nz = bumps(11, 0.004, 5.0)
    soil = lambda X, Y: 0.006 + nz(X, Y)
    field(M, soil, 1, half=0.575)
    for a, b in (((-0.6, 0), (0.05, 1.2)), ((0.6, 0), (0.05, 1.2)), ((0, -0.6), (1.2, 0.05)), ((0, 0.6), (1.2, 0.05))):
        box(M, (a[0] * 0.959, a[1] * 0.959, 0.008), (b[0], b[1], 0.040), 0, bevel=0.003)
    for half in (-1, 1):                                     # each half its own casting, one rocked up along the joint
        up = 0.016 if half > 0 else 0.004
        tilt = 0.022 if half > 0 else -0.004

        def at(x, y):
            return (x, y, 0.0215 + up * (1 - abs(y) / 0.55) + 0.002)
        for k in range(8):                                   # rings of bars, open towards the joint, widest gap at the bole
            q = 0.545 - 0.042 * k
            yb = half * q
            box(M, at(0, yb), (2 * q + 0.024, 0.024, 0.016), 0, tilt=(-tilt * half, 0), bevel=0.0025)
            for sx in (-1, 1):
                ln = q - 0.012
                box(M, at(sx * q, half * (0.008 + ln / 2)), (0.024, ln, 0.016), 0, tilt=(-tilt * half, 0), bevel=0.0025)
        for x in (-0.545, -0.36, 0.36, 0.545):               # ribs, and the bar along the joint
            box(M, at(x, half * 0.28), (0.018, 0.53, 0.013), 0, tilt=(-tilt * half, 0))
        for sx in (-1, 1):
            box(M, at(sx * 0.40, half * 0.014), (0.31, 0.020, 0.016), 0, bevel=0.002)
            r = half * 0.40
            box(M, at(sx * 0.13, r), (0.018, 0.30, 0.013), 0, tilt=(-tilt * half, 0))
    bits(M, rng, lambda x, y: 0.007, 22)
    return M


def gravel():
    rng = np.random.default_rng(5)
    M = t.Mesh()
    nz, wear = bumps(12, 0.0035, 4.0), bumps(13, 1.0, 2.2)

    def z(X, Y):
        r = np.hypot(X, Y)
        hollow = 0.016 * np.exp(-(((X - 0.28) / 0.30) ** 2 + ((Y + 0.1) / 0.45) ** 2))
        lift = 0.030 * np.exp(-(r / 0.40) ** 2)
        broken = -0.020 * np.clip((0.365 - r - 0.07 * wear(X, Y)) / 0.022, 0, 1)
        return 0.016 + nz(X, Y) + lift - hollow + broken
    field(M, z, 2, half=0.505, n=76, uvs=1 / 0.6, hole=None)
    field(M, lambda X, Y: 0.012 + bumps(14, 0.010, 5.0)(X, Y) + 0.012 * np.exp(-(np.hypot(X, Y) / 0.3) ** 2), 1, half=0.40, n=22)
    for side in range(4):
        x = -0.6
        while x < 0.595:
            ln = min(rng.uniform(0.17, 0.24), 0.6 - x)
            if ln < 0.06:
                break
            c = np.array((x + ln / 2, -0.552, 0.005 + rng.normal(0, 0.003)))
            a = side * math.pi / 2
            c2 = np.array((c[0] * math.cos(a) - c[1] * math.sin(a), c[0] * math.sin(a) + c[1] * math.cos(a), c[2]))
            box(M, c2, (ln - 0.009, 0.094, 0.05), 3, (rng.uniform(0.35, 0.65),) * 3 + (0,), yaw=a + rng.normal(0, 0.012),
                tilt=(rng.normal(0, 0.02), rng.normal(0, 0.012)), bevel=0.008, uvs=1.0)
            x += ln
    bits(M, rng, lambda x, y: float(z(np.array(x), np.array(y))), 14)
    return M


def soil():
    rng = np.random.default_rng(8)
    M = t.Mesh()
    nz, clod = bumps(15, 0.011, 3.0), bumps(16, 0.006, 11.0)

    def z(X, Y):
        r = np.hypot(X, Y)
        path = 0.030 * np.exp(-((X * 0.75 + Y * 0.66 - 0.36) / 0.13) ** 2)
        return 0.022 + nz(X, Y) + clod(X, Y) + 0.030 * np.exp(-(r / 0.34) ** 2) - path * 0.8
    field(M, z, 1, half=0.565, n=52)
    for side in range(4):
        a = side * math.pi / 2
        c = np.array((0.0, -0.575))
        for part, (x0, x1) in enumerate(((-0.6, 0.05), (0.05, 0.6))):
            if side == 1 and part == 1:
                x1 = 0.33                                    # one length of edging is broken off and gone
            m = (x0 + x1) / 2
            c2 = (m * math.cos(a) - c[1] * math.sin(a), m * math.sin(a) + c[1] * math.cos(a), 0.004 + rng.normal(0, 0.003))
            box(M, c2, (x1 - x0 - 0.006, 0.05, 0.05), 6, yaw=a + rng.normal(0, 0.01), tilt=(rng.normal(0, 0.03), rng.normal(0, 0.01)), bevel=0.006)
    bits(M, rng, lambda x, y: float(z(np.array(x), np.array(y))), 30)
    return M


def slab():
    M = t.Mesh()
    box(M, (0, 0, -0.0325), (0.594, 0.594, 0.065), 5, bevel=0.004, bottom=True)
    M.m = [np.full(len(m), 5 if i == 0 else 6) for i, m in enumerate(M.m)]
    return M


def main():
    out = {}
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for name, fn in (("PitGrille", grille), ("PitGravel", gravel), ("PitSoil", soil), ("LiftSlab", slab)):
        M = fn()
        used = sorted({int(m) for a in M.m for m in np.unique(a)})
        remap = {u: i for i, u in enumerate(used)}
        M.m = [np.vectorize(remap.get)(a) for a in M.m]
        names = list(SLOT)
        ob = t.to_object(M, "SM_Plant_" + name, [names[u] for u in used])
        size = tp.export(ob)
        out[name] = {"tris": len(ob.data.polygons), "slots": [m.name for m in ob.data.materials], "z": [round(min(v.co.z for v in ob.data.vertices), 3),
                                                                                                        round(max(v.co.z for v in ob.data.vertices), 3)]}
        ob.hide_render = True
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
