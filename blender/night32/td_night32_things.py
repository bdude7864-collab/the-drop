"""THE DROP - the things of mission 3.2 "Night Work": the old rails on the shelf, Carrick's drone, the bit that comes through the roof and what it brings with it, the gauge, the hole's edge from below.

  python3 blender/night32/td_night32_things.py [rails drone bit slurry rim]      writes export/night32; unreal/Python/td_ue_night32_things.py brings them into the engine

Metres, in the mission's own frame where it says "in place" (unreal/Setup/SPEC_M32_NightWork.md): the shelf is a circle of sixty metres round (0, 60), s metres along it.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_NIGHT32_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "night32")))
os.environ["TD_CATHEDRAL34_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "cathedral34"), os.path.join(HERE, "..", "river27")]
import td_cathedral34_things as T  # noqa: E402
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

BENDS, REACH = 60.0, 72.0
GAP = (34.0, 37.5)
RIM, RIM_R = 108.0, 25.0


def on(s, out=0.0, up=0.0):
    a, r = s / BENDS, BENDS - out
    return Vector((r * math.sin(a), BENDS - r * math.cos(a), up))


def sweep(bm, rows, close=True):
    """rows: rings of points (all of one length), joined to a skin."""
    V = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(V[0])
    for a, b in zip(V[:-1], V[1:]):
        for k in range(n if close else n - 1):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if close:
        bm.faces.new(V[0][::-1])
        bm.faces.new(V[-1])


def rails():
    """In place. A narrow line for tubs: where the shelf has fallen it goes on through the air."""
    g = np.random.default_rng(32)
    t = T.Thing("SM_Night32_Rails")
    profile = [(-0.026, 0.0), (0.026, 0.0), (0.026, 0.007), (0.006, 0.013), (0.006, 0.040), (0.013, 0.046), (0.013, 0.058), (0.009, 0.061), (-0.009, 0.061), (-0.013, 0.058), (-0.013, 0.046), (-0.006, 0.040), (-0.006, 0.013), (-0.026, 0.007)]
    sag = lambda s: -0.075 * math.sin(math.pi * min(max((s - GAP[0] + 0.2) / (GAP[1] - GAP[0] + 0.4), 0.0), 1.0)) ** 1.5      # noqa: E731
    for out0, ph in ((0.62, 0.0), (1.22, 1.7)):
        s = -2.0
        while s < REACH + 1.9:
            e = min(s + 3.6 + 0.02 * g.normal(), REACH + 2.0)
            step, up0, up1 = 0.012 * g.normal(), 0.005 * g.normal(), 0.005 * g.normal()
            rows = []
            n = max(2, int((e - s) / 0.2))
            for i in range(n + 1):
                u = i / n
                q = s + 0.004 + (e - s - 0.008) * u
                out = out0 + 0.014 * math.sin(0.83 * q + ph) + step * (1 - u) * 0.5
                up = 0.050 + up0 * (1 - u) + up1 * u + sag(q)
                a = q / BENDS
                side = Vector((math.sin(a), -math.cos(a), 0.0))        # outwards from the circle's middle
                rows.append([on(q, out, up) + side * w + Vector((0, 0, h)) for w, h in profile])
            bm = bmesh.new()
            sweep(bm, rows)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            t.add(bm, "Rust", smooth=False)
            if s > -1.9 and g.uniform() < 0.85:                        # plates with four bolts at the joint
                a = s / BENDS
                M = Matrix.Translation(on(s, out0, 0.050 + sag(s))) @ Matrix.Rotation(a, 4, "Z")
                for w in (-0.0095, 0.0095):
                    t.box((0.34, 0.006, 0.026), (0, 0, 0), "Rust", 0.0012, turn=M @ Matrix.Translation((0, w, 0.027)))
                    for x in (-0.125, -0.045, 0.045, 0.125):
                        bm = bmesh.new()
                        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0095, radius2=0.0095, depth=0.009)
                        t.add(bm, "Rust", at=M @ Matrix.Translation((x, w * 1.75, 0.027)) @ Matrix.Rotation(math.pi / 2, 4, "X"), smooth=False)
            s = e
    s = -1.7
    while s < REACH + 1.8:                                           # sleepers, most of them still there
        air = GAP[0] - 0.05 < s < GAP[1] + 0.05
        if (g.uniform() < 0.88) if not air else g.uniform() < 0.55:
            a = s / BENDS + math.radians(g.normal(0, 2.4) + (g.normal(0, 7) if air else 0))
            L, w, h = 0.98 + 0.05 * g.normal(), 0.125 + 0.012 * g.normal(), 0.085 + 0.008 * g.normal()
            bm = bmesh.new()
            rows = []
            for i in range(9):
                y = (i / 8 - 0.5) * L
                e = 1 - 0.16 * max(0.0, abs(i / 8 - 0.5) * 2 - 0.8) / 0.2
                rows.append([(e * (x + 0.006 * g.normal()), y + 0.004 * g.normal(), z * e + 0.004 * g.normal()) for x, z in ((-w / 2, -h), (0.0, -h), (w / 2, -h), (w / 2, -h / 2), (w / 2, -0.012), (w / 4, 0.0), (-w / 4, 0.0), (-w / 2, -0.012), (-w / 2, -h / 2))])
            sweep(bm, [r[::-1] for r in rows])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            drop = sag(s) + (-0.004 if air else 0.0)
            t.add(bm, "Oak", at=Matrix.Translation(on(s, 0.92 + 0.02 * g.normal(), 0.050 + drop)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.radians(g.normal(0, 1.2)), 4, "X"), smooth=False)
            for out in (0.62, 1.22):                                   # dogs that hold the rail
                for d in (-0.034, 0.034):
                    if g.uniform() < 0.8:
                        t.box((0.012, 0.022, 0.018), on(s + 0.02 * g.normal(), out + d, 0.062 + drop), "Rust", 0.0015, turn=Matrix.Rotation(a, 4, "Z"))
        s += 0.74 + 0.035 * g.normal()
    t.write()


def drone():
    """Its own frame, looks along +x: six arms, a lamp in a tin, an eye beside it. What Carrick's people inspect a wall with."""
    t = T.Thing("SM_Night32_Drone")
    t.box((0.25, 0.17, 0.050), (0.0, 0.0, 0.0), "Black", 0.012)
    t.box((0.20, 0.13, 0.040), (-0.01, 0.0, 0.040), "Black", 0.010, taper=(0.82, 0.80))
    t.box((0.15, 0.075, 0.052), (-0.035, 0.0, 0.084), "Battery", 0.006)
    for y in (-0.022, 0.022):
        t.box((0.012, 0.079, 0.056), (-0.035 + 1.6 * y, 0.0, 0.085), "Black", 0.001)
    t.rod((-0.10, 0.045, 0.055), (-0.125, 0.052, 0.21), 0.0032, "Black", r2=0.002, n=8)
    t.rod((-0.10, -0.045, 0.055), (-0.13, -0.058, 0.20), 0.0032, "Black", r2=0.002, n=8)
    for i in range(6):
        a = math.radians(60.0 * i + 30.0)
        c, s = math.cos(a), math.sin(a)
        t.rod((0.09 * c, 0.075 * s, 0.012), (0.54 * c, 0.54 * s, 0.030), 0.0125, "Carbon", n=18)
        t.box((0.055, 0.036, 0.030), (0.115 * c, 0.10 * s, 0.013), "Black", 0.004, turn=Matrix.Rotation(a, 4, "Z"))
        t.rod((0.54 * c, 0.54 * s, 0.012), (0.54 * c, 0.54 * s, 0.046), 0.024, "Black", n=24, bevel=0.002)
        t.rod((0.54 * c, 0.54 * s, 0.046), (0.54 * c, 0.54 * s, 0.066), 0.0225, "Metal", n=24, bevel=0.002)
        t.rod((0.54 * c, 0.54 * s, 0.004), (0.54 * c, 0.54 * s, 0.011), 0.0085, "Red" if c > 0.3 else "Black", n=12)
        # the rotor as the eye has it when it turns: four faint blades
        for k in range(2):
            b = a + math.pi * k + 0.9 * i
            bm = bmesh.new()
            rows = []
            for j in range(9):
                u = j / 8
                r, w = 0.014 + 0.165 * u, 0.016 * (0.6 + 0.9 * math.sin(math.pi * min(1.0, 0.2 + 0.75 * u))) * (1 - 0.6 * max(0.0, u - 0.85) / 0.15)
                tw = math.radians(20 - 13 * u)
                rows.append([(r, -w * math.cos(tw), 0.070 - w * math.sin(tw)), (r, 0.0, 0.0725), (r, w * math.cos(tw), 0.070 + w * math.sin(tw)), (r, 0.0, 0.0695)])
            sweep(bm, rows)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            t.add(bm, "Carbon", at=Matrix.Translation((0.54 * c, 0.54 * s, 0.0)) @ Matrix.Rotation(b, 4, "Z"))
    for y in (-0.14, 0.14):                                          # skids
        t.rod((0.055, 0.6 * y, -0.02), (0.065, y, -0.205), 0.008, "Carbon", n=12)
        t.rod((-0.055, 0.6 * y, -0.02), (-0.065, y, -0.205), 0.008, "Carbon", n=12)
        t.rod((-0.17, y, -0.208), (0.17, y, -0.208), 0.0085, "Black", n=12, bevel=0.002)
    # under its nose: a bracket, the lamp in its tin with ribs, and the eye
    t.box((0.10, 0.05, 0.016), (0.165, 0.0, -0.022), "Black", 0.003)
    t.box((0.014, 0.10, 0.060), (0.185, 0.0, -0.055), "Black", 0.003)
    t.rod((0.150, 0.0, -0.090), (0.252, 0.0, -0.090), 0.036, "Metal", n=32, bevel=0.002)
    for i in range(6):
        t.rod((0.156 + 0.012 * i, 0.0, -0.090), (0.161 + 0.012 * i, 0.0, -0.090), 0.0425, "Metal", n=32)
    t.rod((0.246, 0.0, -0.090), (0.256, 0.0, -0.090), 0.0405, "Black", n=32, bevel=0.0015)
    t.box((0.050, 0.044, 0.044), (0.190, 0.078, -0.085), "Black", 0.005)
    t.rod((0.213, 0.078, -0.085), (0.232, 0.078, -0.085), 0.0165, "Metal", n=24, bevel=0.001)
    t.rod((0.231, 0.078, -0.085), (0.2335, 0.078, -0.085), 0.0135, "Glass", n=24)
    t.write()


def bit():
    """Its own frame, tip in the origin, the string goes up: three wings with teeth, a rod of ninety millimetres, wet grey mud on it."""
    t = T.Thing("SM_Night32_Bit")
    t.rod((0, 0, 0.055), (0, 0, 0.16), 0.036, "Steel", r2=0.044, n=32, bevel=0.003)
    for i in range(3):
        a = 2 * math.pi * i / 3
        bm = bmesh.new()
        outline = [(0.004, 0.030), (0.026, 0.004), (0.052, 0.0), (0.068, 0.012), (0.071, 0.030), (0.071, 0.105), (0.050, 0.135), (0.030, 0.135), (0.020, 0.060)]
        rows = [[(x, y - 0.35 * (x - 0.03) * (1 if y > 0 else 1) * 0.3, z) for x, z in outline] for y in (-0.011, 0.011)]
        sweep(bm, rows)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        t.add(bm, "Steel", bevel=0.002, at=Matrix.Rotation(a, 4, "Z"), smooth=False)
        for x, z in ((0.016, 0.014), (0.032, 0.004), (0.048, 0.001), (0.063, 0.008), (0.0705, 0.024)):
            t.rod(Matrix.Rotation(a, 4, "Z") @ Vector((x, 0.004, z + 0.002)), Matrix.Rotation(a, 4, "Z") @ Vector((x, 0.0150, z + 0.004)), 0.0065, "Metal", n=14, bevel=0.0008)
    t.rod((0, 0, 0.155), (0, 0, 0.27), 0.0445, "Steel", n=32, bevel=0.002)
    for i in range(5):
        a = 2 * math.pi * i / 5
        t.box((0.005, 0.016, 0.085), (0.0455 * math.cos(a), 0.0455 * math.sin(a), 0.212), "Steel", 0.001, turn=Matrix.Rotation(a, 4, "Z"))
    z = 0.27
    for i in range(2):                                               # rods, with the flats for the spanner under each joint
        t.rod((0, 0, z), (0, 0, z + 0.055), 0.0475, "Steel", n=32, bevel=0.002)
        t.rod((0, 0, z + 0.05), (0, 0, z + 1.16), 0.0425, "Steel", n=32)
        for k in range(26):
            u = z + 0.10 + 1.0 * k / 26
            a = k * 2.399
            t.box((0.004, 0.024 + 0.010 * math.sin(k), 0.030 + 0.012 * math.cos(1.7 * k)), (0.0432 * math.cos(a), 0.0432 * math.sin(a), u), "Mud", 0.0015, turn=Matrix.Rotation(a, 4, "Z"))
        z += 1.12
    t.write()


def slurry():
    """Its own frame, on the floor under the hole: what the bit brings with it runs out round the hole's edge and falls two metres, and what it has laid down there.

    Here is only the skin. Its material (unreal/Python/td_ue_night32_slurry.py) lets it run, thin out and spread, and reads its way from the UVs: Stream and Drops (strand + how far round it, metres over
    the floor), Splash (how far round, how far out), the rest metres. The puddle lies level and its edge goes into the ground all round, so the ground draws its outline: a grid that stopped there had stairs."""
    t = T.Thing("SM_Night32_Slurry")
    roof, first = 2.10, (0.060, 0.050)
    wave = lambda a, *how: sum(k * math.sin(n * a + p) for k, n, p in how)

    def skin(slot, rows, uvs, close=True, flip=False):
        """rows of points, uvs of the same shape; closed: the last of a row meets the first again, a whole step further on in u."""
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        V = [[bm.verts.new(p) for p in row] for row in rows]
        n = len(V[0])
        for i in range(len(V) - 1):
            for k in range(n if close else n - 1):
                q = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))
                f = bm.faces.new([V[r][c % n] for r, c in (q[::-1] if flip else q)])
                for loop, (r, c) in zip(f.loops, q[::-1] if flip else q):
                    u, v = uvs[r][c % n]
                    loop[uv].uv = (u + (1.0 if c == n and uvs[r][n - 1][0] - uvs[r][0][0] > 0.5 else 0.0), v)
        t.add(bm, slot)

    # four strands down the edge of the hole, thinner the faster they fall
    for k, (cx, cy, r0) in enumerate(((first[0], first[1], 0.040), (-0.066, 0.026, 0.015), (0.012, -0.071, 0.020), (-0.030, 0.064, 0.009))):
        rows, uvs, n = [], [], 20 if k == 0 else 12
        for i in range(72):
            z = roof + 0.05 - (roof + 0.05) * i / 71
            r = r0 * (0.65 / math.sqrt(0.65 ** 2 + 2 * 9.81 * max(roof - z, 0.0))) ** 0.36
            x, y = cx * (1 - 0.10 * (roof - z)) + 0.004 * math.sin(2.7 * z + k), cy * (1 - 0.10 * (roof - z)) + 0.004 * math.sin(3.4 * z + 2 * k)
            A = [2 * math.pi * j / n for j in range(n)]
            rows.append([(x + r * (1 + wave(a + 0.9 * z, (0.16, 2, k), (0.07, 3, 1.0))) * math.cos(a), y + r * (1 + wave(a + 0.9 * z, (0.16, 2, k), (0.07, 3, 1.0))) * math.sin(a), z) for a in A])
            uvs.append([(k + j / n, z) for j in range(n)])
        skin("Stream", rows, uvs, flip=True)
    # what flies off them: two skins round all of it, on which only the drops are drawn
    for k, r in enumerate((0.098, 0.165)):
        n = 40
        Z = [roof - 0.12 - 0.25 * k - (roof - 0.12 - 0.25 * k) * i / 13 for i in range(14)]
        skin("Drops", [[(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for j in range(n)] for z in Z], [[(k + j / n, z) for j in range(n)] for z in Z], flip=True)
    # and what jumps up where it lands
    n, S = 36, [i / 11 for i in range(12)]
    ring = lambda s, a: (first[0] + (0.035 + 0.25 * s) * math.cos(a), first[1] + (0.035 + 0.25 * s) * math.sin(a), 0.035 + 0.36 * (s - s * s) - 0.03 * s)
    skin("Splash", [[ring(s, 2 * math.pi * j / n) for j in range(n)] for s in S], [[(j / n, s) for j in range(n)] for s in S], flip=True)
    # the puddle: level, with a hump where it comes down, a round lip, and under the ground outside of it
    n = 144
    A = [2 * math.pi * j / n for j in range(n)]
    out = [1 + wave(a, (0.13, 2, 0.5), (0.085, 3, 2.0), (0.045, 5, 0.7), (0.035, 8, 1.0), (0.018, 13, 2.2), (0.010, 21, 0.3)) for a in A]
    steps = [0.004] + [0.90 * (i / 24) for i in range(1, 25)] + [0.93, 0.955, 0.975, 0.99, 1.0, 1.012, 1.03, 1.06]
    rows = []
    for s in steps:
        row = []
        for a, o in zip(A, out):
            r = 0.90 * s * (1 + (o - 1) * min(1.0, s * 1.4))
            lip = 1.0 if s < 0.90 else math.sqrt(max(0.0, 1 - ((s - 0.90) / 0.10) ** 2)) if s <= 1.0 else 0.0
            z = 0.015 * lip + 0.034 * math.exp(-(r / 0.24) ** 2) * lip - (0.0 if s <= 1.0 else 1.1 * (s - 1.0))
            row.append((first[0] + 1.08 * r * math.cos(a), first[1] + 0.92 * r * math.sin(a), z))
        rows.append(row)
    skin("Slurry", rows, [[(x, y) for x, y, _ in row] for row in rows], flip=True)
    # round the hole it has squeezed out and set; and the hole itself, for the rock over it has none
    n, m = 44, 9
    rows, uvs = [], []
    for j in range(n):
        a = 2 * math.pi * j / n
        thick = 0.013 * (1 + wave(a, (0.30, 3, 0.4), (0.22, 5, 2.0), (0.16, 9, 1.0)))
        c = 0.083 + 0.4 * thick
        rows.append([((c + 1.5 * thick * math.cos(b)) * math.cos(a), (c + 1.5 * thick * math.cos(b)) * math.sin(a), roof + 0.004 + thick * math.sin(b)) for b in (2 * math.pi * q / m for q in range(m))])
        uvs.append([(x, y) for x, y, _ in rows[-1]])
    rows.append(rows[0])
    uvs.append(uvs[0])
    skin("Crust", rows, uvs, flip=True)
    disc = [[(r * math.cos(2 * math.pi * j / 32), r * math.sin(2 * math.pi * j / 32), roof - 0.004) for j in range(32)] for r in (0.002, 0.03, 0.085)]
    skin("Hole", disc, [[(x, y) for x, y, _ in row] for row in disc], flip=True)
    t.write()


def gauge():
    """Its own frame, its face to +x: a yellow case with a lid, a window with a number, a cable that goes up the wall."""
    t = T.Thing("SM_Night32_Gauge")
    t.box((0.28, 0.40, 0.17), (0.0, 0.0, 0.092), "Yellow", 0.018)
    t.box((0.285, 0.405, 0.075), (0.0, 0.0, 0.222), "Yellow", 0.018)
    t.box((0.292, 0.412, 0.010), (0.0, 0.0, 0.181), "Black", 0.003)
    for y in (-0.12, 0.12):
        t.box((0.012, 0.055, 0.062), (0.145, y, 0.180), "Black", 0.003)
    t.rod((0.150, -0.055, 0.236), (0.150, 0.055, 0.236), 0.0095, "Black", n=14)
    t.box((0.006, 0.215, 0.090), (0.1405, 0.0, 0.088), "Black", 0.003)
    t.box((0.004, 0.170, 0.058), (0.1435, 0.0, 0.092), "Window", 0.001)
    cu = bpy.data.curves.new("n", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = "-61.04", 0.050, "CENTER", "CENTER", 0.0004
    ob = bpy.data.objects.new("n", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    # letters lie in x and y, look to z: turned to look along +x, readable from there
    t.add(bm, "Ink", at=Matrix.Translation((0.1462, 0.0, 0.092)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), smooth=False)
    t.rod((0.142, 0.078, 0.040), (0.149, 0.078, 0.040), 0.0060, "Green", n=14)
    t.rod((0.02, 0.19, 0.12), (0.02, 0.222, 0.12), 0.013, "Metal", n=20, bevel=0.001)
    last = Vector((0.02, 0.222, 0.12))
    for i in range(1, 34):                                           # the cable: a loop on the floor, then up the wall behind it
        u = i / 33
        p = Vector((0.02 - 0.14 * u + 0.05 * math.sin(6.0 * u), 0.222 + 0.13 * math.sin(math.pi * min(1.0, 2.2 * u)) * (1 - 0.3 * u), 0.12 - 0.112 * math.sin(math.pi * min(0.5, 1.5 * u)) if u < 0.33 else 0.010 + 1.75 * max(0.0, u - 0.36) ** 1.2))
        t.rod(last, p, 0.0045, "Black", n=8)
        last = p
    t.write()


def rim():
    """In place. The hole's edge from a hundred metres below: broken road, pipes that end in the air, a crash barrier that hangs, and two rigs on it."""
    g = np.random.default_rng(9)
    t = T.Thing("SM_Night32_Rim")
    c = Vector((0.0, BENDS, 0.0))
    K = 260
    a = np.linspace(0, 2 * math.pi, K, endpoint=False)
    wob = 1.3 * np.sin(3 * a + 1) + 0.9 * np.sin(7 * a + 2) + 0.6 * np.sin(13 * a) + 0.45 * np.sin(29 * a + 1) + 0.35 * g.normal(size=K)
    rows = []
    for d, z in ((14.0, 0.0), (3.0, 0.0), (0.3, 0.0), (0.0, -0.25), (0.6, -0.55), (0.9, -1.4), (0.3, -2.2), (1.6, -3.4), (4.5, -5.0)):
        r = RIM_R + wob * (1.0 if d < 3 else 0.6) + d + (0.35 * g.normal(size=K) if 0 < d < 5 else 0)
        rows.append([tuple(c + Vector((r[i] * math.cos(a[i]), r[i] * math.sin(a[i]), RIM + z + (0.12 * g.normal() if d < 5 and z < 0 else 0.0)))) for i in range(K)])
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in row] for row in rows]
    for p, q in zip(V[:-1], V[1:]):
        for k in range(K):
            bm.faces.new((p[k], q[k], q[(k + 1) % K], p[(k + 1) % K]))
    t.add(bm, "Dark", smooth=False)
    R = lambda k: RIM_R + float(np.interp(k % (2 * math.pi), a, wob, period=2 * math.pi))      # noqa: E731
    for i in range(26):                                              # slabs of road that tilt over it
        k = g.uniform(0, 2 * math.pi)
        s = g.uniform(0.8, 2.6)
        t.box((s, s * g.uniform(0.6, 1.2), 0.24), c + Vector((math.cos(k) * (R(k) + 0.2), math.sin(k) * (R(k) + 0.2), RIM - 0.05 - 0.3 * g.uniform())), "Dark", 0.0,
              turn=Matrix.Rotation(k, 4, "Z") @ Matrix.Rotation(math.radians(g.uniform(4, 42)), 4, "Y") @ Matrix.Rotation(math.radians(g.normal(0, 8)), 4, "X"))
    for k, z, r, L in ((0.6, -1.5, 0.30, 2.4), (2.3, -2.1, 0.45, 1.7), (3.9, -1.3, 0.16, 3.1), (5.2, -1.8, 0.22, 2.0)):      # pipes
        d = Vector((math.cos(k), math.sin(k), 0.06))
        t.rod(c + d * (R(k) + 3.0) + Vector((0, 0, RIM + z)), c + d * (R(k) - L) + Vector((0, 0, RIM + z - 0.2)), r, "Dark", n=16)
    for i in range(30):                                              # bars and cables that hang
        k = g.uniform(0, 2 * math.pi)
        p = c + Vector((math.cos(k) * (R(k) + 0.1), math.sin(k) * (R(k) + 0.1), RIM - g.uniform(0.2, 1.8)))
        L, b = g.uniform(0.6, 6.0), g.uniform(0.1, 0.8)
        q = p
        for j in range(1, 7):
            n = p + Vector((-math.cos(k), -math.sin(k), 0)) * (b * math.sin(math.pi * 0.5 * j / 6)) + Vector((0, 0, -L * (j / 6) ** 1.4))
            t.rod(q, n, 0.012 if L < 3 else 0.022, "Dark", n=6)
            q = n
    k0 = 4.4                                                         # a crash barrier that has lost its ground
    q = None
    for j in range(15):
        u = j / 14
        k = k0 + 0.34 * u
        n = c + Vector((math.cos(k) * (R(k) + 1.2 - 2.6 * u), math.sin(k) * (R(k) + 1.2 - 2.6 * u), RIM + 0.6 - 3.4 * u ** 2))
        if q is not None:
            for h in (-0.09, 0.09):
                t.rod(q + Vector((0, 0, h)), n + Vector((0, 0, h)), 0.075, "Dark", n=8)
        q = n
    for deg in (20.0, 335.0):                                        # the rigs: a mast of lattice on tracks
        b = math.radians(deg)
        o = Vector(((RIM_R + 3.0) * math.sin(b), BENDS - (RIM_R + 3.0) * math.cos(b), RIM))
        M = Matrix.Translation(o) @ Matrix.Rotation(b, 4, "Z")
        for y in (-0.8, 0.8):
            t.box((0.45, 2.6, 0.55), (0, 0, 0), "Dark", 0.05, turn=M @ Matrix.Translation((y, 1.4, 0.3)))
        t.box((1.5, 2.3, 1.1), (0, 0, 0), "Dark", 0.04, turn=M @ Matrix.Translation((0.0, 1.7, 1.15)))
        P = lambda x, y, z: M @ Vector((x, y, z))                    # noqa: E731
        for x in (-0.28, 0.28):
            for y in (-0.25, 0.25):
                t.rod(P(x, y - 0.4, 0.2), P(x, y - 0.4, 11.4), 0.045, "Dark", n=8)
        for z in np.arange(0.6, 11.0, 0.8):
            for x in (-0.28, 0.28):
                t.rod(P(x, -0.65, z), P(x, -0.15, z + 0.8), 0.022, "Dark", n=6)
            for y in (-0.65, -0.15):
                t.rod(P(-0.28, y, z), P(0.28, y, z + 0.8), 0.022, "Dark", n=6)
        t.box((0.9, 0.75, 0.5), (0, 0, 0), "Dark", 0.03, turn=M @ Matrix.Translation((0.0, -0.4, 11.5)))
        t.box((0.6, 0.5, 0.9), (0, 0, 0), "Dark", 0.03, turn=M @ Matrix.Translation((0.0, -0.85, 4.6)))
        t.rod(P(0.0, -0.9, 11.2), P(0.0, -0.9, -5.0), 0.055, "Dark", n=10)
        for x, y in ((0.9, 1.4), (-0.9, 1.4)):
            t.rod(P(0, -0.4, 9.6), P(x, y + 0.9, 1.6), 0.04, "Dark", n=8)
    t.write()


if __name__ == "__main__":
    for job in (rails, drone, bit, slurry, rim):
        if len(sys.argv) < 2 or job.__name__ in sys.argv[1:]:
            job()
