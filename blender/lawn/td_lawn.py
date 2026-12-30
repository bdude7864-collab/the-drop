"""THE DROP - a council lawn in January, tuft by tuft: SM_Lawn_A to _E, what the mower leaves, and SM_Lawn_Long_A, _B for the foot of a wall and round a post, where it does not get to.

  python3 blender/lawn/td_lawn.py            writes export/lawn/SM_Lawn_<name>_LOD0.fbx, _LOD1, _LOD2

Each blade is a strip of 3 to 5 triangles. The second model has a third of the blades, the third a tenth, wider ones, so that as much ground is covered from further off. No texture: M_Lawn takes the
colour from the ground under it. Colours of the points: red how far up the blade, green a number of its own for each blade, blue 1 for dead straw and a half for thatch, alpha how far its tip has
gone brown.
Metres; the origin is on the ground in the middle of the tuft; the blades stand 6 mm in it.
"""
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.environ.get("TD_LAWN_OUT", os.path.join(ROOT, "export", "lawn"))
F = np.float32
TAU = math.tau

# name: seed, radius, blades, length from and to, share of straw, share that lies flat, how far the rest leans (degrees from, to), how much it bends (degrees from, to), how far all lean one way, bundles
TUFTS = {"A": (11, 0.160, 205, 0.034, 0.068, 0.24, 0.10, 4, 44, 14, 66, 0.40, 13), "B": (12, 0.185, 215, 0.030, 0.060, 0.32, 0.16, 8, 54, 14, 66, 0.60, 17),
         "C": (13, 0.145, 190, 0.040, 0.076, 0.20, 0.07, 3, 38, 18, 78, 0.30, 9), "D": (14, 0.200, 165, 0.020, 0.046, 0.48, 0.34, 25, 74, 5, 45, 0.55, 26),
         "E": (15, 0.115, 175, 0.050, 0.092, 0.26, 0.08, 3, 34, 24, 95, 0.20, 5),
         "Long_A": (21, 0.140, 170, 0.080, 0.190, 0.38, 0.10, 6, 40, 20, 95, 0.35, 9), "Long_B": (22, 0.110, 130, 0.065, 0.160, 0.50, 0.16, 8, 50, 25, 105, 0.50, 8)}
THATCH = 0.20                                                         # on top of them: so many short dead ones that lie on the ground, dark, the bottom of the tuft
LODS = ((1.0, 1.0), (0.34, 1.85), (0.105, 3.7))                        # share of the blades, how much wider they are


def blades(name):
    """Every blade of a tuft as numbers, the ones that matter most first."""
    seed, R, n, l0, l1, straw, flat, a0, a1, c0, c1, one, bundles = TUFTS[name]
    g = np.random.default_rng(seed)
    out = []
    lay = g.uniform(0, TAU)                                          # the way rain and mower have combed it
    lob = [(g.uniform(0, TAU), g.uniform(0.06, 0.16)) for _ in range(3)]
    tillers = [(R * math.sqrt(g.random()), g.uniform(0, TAU)) for _ in range(bundles)]          # grass grows in bundles, not blade by blade
    while len(out) < n:
        r, t = tillers[g.integers(len(tillers))]
        s = 0.012 + 0.10 * R
        x, y = r * math.cos(t) + g.normal(0, s), r * math.sin(t) + g.normal(0, s)
        r, t = math.hypot(x, y), math.atan2(y, x)
        edge = R * (1 + sum(k * math.cos((i + 2) * t + p) for i, (p, k) in enumerate(lob)))
        if r > edge:
            continue
        rim = r / edge
        dead = g.random() < straw
        low = g.random() < (flat * (1.9 if dead else 0.8))
        L = g.uniform(l0, l1) * (1 - 0.30 * rim * rim) * (0.85 if dead else 1.0)
        a = lay + g.normal(0, 0.75) if g.random() < one else (t + g.normal(0, 0.9) if g.random() < 0.35 * rim else g.uniform(0, TAU))
        lean = math.radians(g.uniform(78, 89) if low else g.uniform(a0, a1) + 12 * rim)
        bend = math.radians(g.uniform(-4, 14) if low else g.uniform(c0, c1) * (0.7 if dead else 1.0))
        w = g.uniform(0.0042, 0.0072) * (0.85 if dead else 1.0) * (1.25 if L > 0.09 else 1.0)
        out.append((x, y, a, L, lean, bend, w, g.random(), float(dead), float(np.clip(g.normal(0.30, 0.34), 0, 1)), g.normal(0, 0.35)))
    for i in range(int(n * THATCH)):
        r, t = R * 1.02 * math.sqrt(g.random()), g.uniform(0, TAU)
        k = (r * math.cos(t), r * math.sin(t), g.uniform(0, TAU), g.uniform(0.030, 0.060), math.radians(g.uniform(80, 88)), math.radians(g.uniform(2, 12)), g.uniform(0.0070, 0.0125), g.random(), 0.5, 0.0, g.normal(0, 0.5))
        out.insert(int((i + 0.5) / (n * THATCH) * len(out)), k)
    return np.array(out)


def strip(b, wide, rows):
    """One blade: its points, their normals, how far up they are."""
    x, y, a, L, lean, bend, w, *_ = b
    twist = b[10]
    h, up = np.array([math.cos(a), math.sin(a), 0.0]), np.array([0, 0, 1.0])
    side = np.array([-math.sin(a), math.cos(a), 0.0])
    p, t0, P, N = np.array([x, y, -0.006]), 0.0, [], []
    for t in rows:
        m = lean + bend * 0.5 * (t + t0)
        p = p + L * (t - t0) * (math.sin(m) * h + math.cos(m) * up)
        if t > 0:
            p[2] = max(p[2], 0.0035)
        t0 = t
        m = lean + bend * t
        d, n = math.sin(m) * h + math.cos(m) * up, -math.cos(m) * h + math.sin(m) * up
        c, s = math.cos(twist * t), math.sin(twist * t)
        across = c * side + s * n
        half = 0.5 * w * wide * (0.80 + 0.35 * t if t < 0.45 else 0.96) * (1 - max(0.0, (t - 0.30) / 0.70) ** 1.7)
        nn = 0.52 * up + 0.48 * (c * n - s * side)
        nn = nn / np.linalg.norm(nn)
        if t >= 1.0:
            P.append(p.copy())
            N.append(nn)
        else:
            P += [p - across * half, p + across * half]
            N += [nn, nn]
        del d
    return P, N


def model(B, share, wide, lod):
    V, N, C, UV, T = [], [], [], [], []
    for i, b in enumerate(B[:max(8, int(round(len(B) * share)))]):
        long = b[3] > 0.085
        rows = ((0, 0.30, 0.62, 1.0) if (b[5] > 0.6 or long) else (0, 0.48, 1.0)) if lod == 0 else ((0, 0.52, 1.0) if lod == 1 else ((0, 0.55, 1.0) if long else (0, 1.0)))
        P, n = strip(b, wide * (1.45 if len(rows) == 2 else 1.0), rows)
        k = len(V)
        V += P
        N += n
        for j, t in enumerate(rows):
            for e in ((0.0, 1.0) if t < 1 else (0.5,)):
                C.append((t, b[7], b[8], b[9]))
                UV.append((e, t))
        for j in range(len(rows) - 1):
            a = k + 2 * j
            T += [(a, a + 1, a + 2)] if j == len(rows) - 2 else [(a, a + 1, a + 3), (a, a + 3, a + 2)]
    return np.array(V), np.array(N), np.array(C), np.array(UV), np.array(T)


def write(name, V, N, C, UV, T):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.update(calc_edges=True)
    k = T.ravel()
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[k].astype(F).ravel())
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    ca.data.foreach_set("color", C[k].astype(F).ravel())
    me.materials.append(bpy.data.materials.new("Lawn"))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(N[k].tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             path_mode="STRIP", colors_type="LINEAR")


if __name__ == "__main__":
    keep = os.environ.get("TD_LAWN_KEEP")
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or TUFTS:
        B = blades(name)
        note = []
        for lod, (share, wide) in enumerate(LODS):
            M = model(B, share, wide, lod)
            write("SM_Lawn_%s_LOD%d" % (name, lod), *M)
            note.append(len(M[4]))
            if keep:
                np.savez(os.path.join(keep, "%s_%d.npz" % (name, lod)), V=M[0], N=M[1], C=M[2], T=M[4])
        V = model(B, 1.0, 1.0, 0)[0]
        print("SM_Lawn_%s: %d blades, %s triangles, %.0f cm across, %.1f cm high" % (name, len(B), note, 100 * np.ptp(V[:, :2], axis=0).max(), 100 * V[:, 2].max()), flush=True)
