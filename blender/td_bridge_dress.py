# ==========================================================================
#  THE DROP  -  mission 1.1: what is on the Graybridge bridge besides the bridge, round the place where Eli goes over the rail:
#  the crew's rig and gear, their cones and barriers, the marks of every inspection before this one, nests, bird lime, planks the
#  painters left, drops hanging from the lower edges (Blender 5.3).
#
#      blender -b --factory-startup -P blender/td_bridge_dress.py -- [export] [only=Name,Name]
#
#  SM_GB_Dress is one mesh in the bridge's own coordinates (place it at 0, 0, 0). The rest are props. The anchors' positions come from
#  td_m1_graybridge.py: the two bolts in the walkway, the rebelay on the bottom chord. Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_GB_NO_RUN"] = "1"
import td_bridge_core as tk  # noqa: E402
import td_bridge_deck as deck  # noqa: E402
import td_bridge_kit as kit  # noqa: E402
import td_bridge_marks as marks  # noqa: E402
from td_bridge_core import Part, Stack, frame, frames_on  # noqa: E402
from td_bridge_kit import (BOT0, BOT1, DECK, DROP, GALV, GLASS, LINE, MARKS, ORANGE, PAINT, RUBBER, SLAB0, TA, TIMBER, TOP0, TOP1, TWIG, TW, WALK, WEB, YF, YW, pitch, tr)  # noqa: E402

CLEAN = (0.0, 0.0, 0.0, 1.0)
Y = 9.6
RIG_X = 8.4
FACE = Y + YW + TW                   # the outer face of the chords' web on Eli's side
FLAT = Y + YW                        # the outer face of the gussets


def mark(s, name, at, w, normal, up=(0, 0, 1), turn=0.0, lift=0.0025):
    """A mark from the atlas, w metres wide, its middle at `at` on a face with this normal."""
    x, y, pw, ph = marks.RECTS[name]
    h = w * ph / pw
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    v = np.asarray(up, float)
    v = v - n * (v @ n)
    v /= np.linalg.norm(v)
    u = np.cross(v, n)
    a = math.radians(turn)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
    o = np.asarray(at, float) + n * lift
    P = [o - u * w / 2 - v * h / 2, o + u * w / 2 - v * h / 2, o + u * w / 2 + v * h / 2, o - u * w / 2 + v * h / 2]
    u0, u1, v0, v1 = x / marks.W, (x + pw) / marks.W, 1 - (y + ph) / marks.H, 1 - y / marks.H
    p = Part()
    p.raw(P, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], CLEAN, [(0, 1, 2, 3)], mat=MARKS)
    s.add(p)


def letters(text, size, thick, font):
    """Text as solid letters, centred, standing in the X-Z plane and facing +Y: (vertices, triangles)."""
    import bpy
    names = {"serif": ("OldStandard-Bold.ttf", "/home/claude/work/bridge/OldStandard-Bold.ttf"), "block": ("Anton-Regular.ttf", "/home/claude/fonts/Anton-Regular.ttf")}[font]
    path = next(p for p in (os.path.join(HERE, "..", "tools", "fonts", names[0]), names[1]) if os.path.exists(p))
    cu = bpy.data.curves.new("letters", 'FONT')
    cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u, cu.align_x, cu.align_y = text, bpy.data.fonts.load(path, check_existing=True), size, thick / 2, 3, 'CENTER', 'CENTER'
    ob = bpy.data.objects.new("letters", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    v = np.array([tuple(q.co) for q in me.vertices])
    t = np.array([tuple(q.vertices) for q in me.loop_triangles], int)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    return np.column_stack((-v[:, 0], v[:, 2] + thick / 2, v[:, 1])), t       # read from +Y, so X runs the other way: a turn, not a mirror


def makers_plate(s, x, z, y):
    """Cast iron, half a metre wide, under as many coats of paint as the bridge: who built it, and when."""
    s.add(tk.box((x - 0.25, y, z - 0.135), (x + 0.25, y + 0.009, z + 0.135), 0.05, 0.002, (0.06, 0.1, 0, 1), 0.45))
    for a, b, c, e in ((-0.25, 0.25, 0.121, 0.135), (-0.25, 0.25, -0.135, -0.121), (-0.25, -0.236, -0.121, 0.121), (0.236, 0.25, -0.121, 0.121)):
        s.add(tk.box((x + a, y + 0.009, z + c), (x + b, y + 0.0135, z + e), 0.05, 0.0015, (0.18, 0.05, 0, 1), 0.3))
    for text, size, dz in (("HARGREAVE & PELL LTD", 0.046, 0.078), ("BRIDGE BUILDERS", 0.030, 0.034), ("TEESBANK WORKS", 0.030, -0.004), ("1934", 0.082, -0.070)):
        v, t = letters(text, size, 0.0055, "serif")
        p = Part()
        p.raw(v + (x, y + 0.008, z + dz), v[:, (0, 2)], (0.20, 0.0, 0.0, 1.0), t=t, mat=PAINT)
        s.add(p)
    kit.rivets(s, [(x + a, y + 0.0135, z + b) for a in (-0.222, 0.222) for b in (-0.107, 0.107)], (0, 1, 0), 12, tk.rivet(0.0095, 0.007, 10, 2))


def face(name, w, shape="box", z=0.0):
    """A sign's face, w metres wide, its foot at z, facing -Y; a grey back a few millimetres behind."""
    x, y, pw, ph = marks.SIGNS[name]
    h = w * ph / pw
    if shape == "disc":
        P = [(0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]
    elif shape == "tri":                                                       # rounded corners
        P = []
        for cx, cy, a0 in ((0.5, 0.925, 30), (0.075, 0.14, 150), (0.925, 0.14, 270)):
            P += [(cx + 0.055 * math.cos(math.radians(a)), cy + 0.055 * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 120, 6)]
    else:
        P = [(0, 0), (1, 0), (1, 1), (0, 1)]
    n = len(P)
    s = Stack()
    uv = [((x + u * pw) / marks.SW, 1 - (y + (1 - v) * ph) / marks.SH) for u, v in P]
    f = Part()
    f.raw([((u - 0.5) * w, 0.0, z + v * h) for u, v in P], uv, CLEAN, t=[(0, i, i + 1) for i in range(1, n - 1)], mat=kit.SIGNS)
    s.add(f)
    b = Part()
    b.raw([((u - 0.5) * w, 0.003, z + v * h) for u, v in P], P, (0.1, 0.3, 0.1, 1.0), t=[(0, i + 1, i) for i in range(1, n - 1)], mat=GALV)
    s.add(b)
    return s.join(), h


def stand_sign(name, w, shape):
    """A road works sign on its folding frame, with a sandbag on the foot."""
    s = Stack()
    p, h = face(name, w, shape, 0.32)
    s.add(p, frame((0, 0, 0), (1, 0, 0), (0, 0.10, 1)))
    for sx in (-1, 1):
        s.add(tk.tube([(sx * w * 0.42, 0.012, 0.02), (sx * w * 0.16, 0.030 + 0.1 * h * 0.8, 0.32 + h * 0.8)], 0.012, 6, (0.3, 0.3, 0.1, 1), GALV))
        s.add(tk.tube([(sx * w * 0.42, 0.62, 0.02), (sx * w * 0.16, 0.045 + 0.1 * h * 0.8, 0.32 + h * 0.8)], 0.012, 6, (0.3, 0.3, 0.1, 1), GALV))
        s.add(tk.tube([(sx * w * 0.42, 0.012, 0.02), (sx * w * 0.42, 0.62, 0.02)], 0.012, 6, (0.3, 0.4, 0.1, 1), GALV))
    s.add(tk.box((-w * 0.42, 0.012, 0.31), (w * 0.42, 0.036, 0.335), 0.2, 0.002, (0.3, 0.3, 0.1, 1), 0.1, GALV))
    s.add(tk.box((-0.30, 0.40, 0.03), (0.28, 0.66, 0.13), 0.08, 0.045, (0.1, 0.6, 0.0, 1), 0.0, RUBBER))
    return s.join()


def weak_bridge():
    """The weight limit on a lamp column: put it where the column stands; it faces -Y."""
    s = Stack()
    p, h = face("weak", 0.72, "box", 0.0)
    s.add(p, tr(0, -0.155, 2.35))
    for z in (2.50, 3.12):
        s.add(tk.box((-0.30, -0.150, z), (0.30, -0.125, z + 0.045), 0.3, 0.0, (0.35, 0.2, 0.2, 1), 0.1, GALV))
        s.add(tk.tube([(0.118 * math.cos(a), 0.118 * math.sin(a), z + 0.022) for a in np.linspace(0, 2 * math.pi, 17)], 0.006, 6, (0.4, 0.1, 0.1, 1), GALV, caps=False))
    return s.join()


def road_closed():
    """Across the lanes before the sheeting: a board on a trestle."""
    s = Stack()
    p, h = face("closed", 2.2, "box", 0.62)
    s.add(p)
    for sx in (-0.85, 0.85):
        for sy in (-1, 1):
            s.add(tk.tube([(sx, 0.02 + sy * 0.34, 0.0), (sx, 0.02, 1.33)], 0.018, 8, (0.35, 0.3, 0.1, 1), GALV))
        s.add(tk.box((sx - 0.2, -0.14, 0.30), (sx + 0.2, 0.16, 0.42), 0.12, 0.04, (0.1, 0.6, 0.0, 1), 0.0, RUBBER))
    return s.join()


def number_plate(name):
    """520 x 111 mm, its middle at the origin, facing -Y."""
    p, h = face(name, 0.52, "box", -0.056)
    return p


def nest(seed, r=0.17):
    """A pigeon's idea of a nest: a mat of twigs, wire and a zip tie, hollow in the middle."""
    s = Stack()
    g = np.random.default_rng(seed)
    n = 210
    a = g.uniform(0, 2 * np.pi, n)
    d = r * np.sqrt(g.uniform(0.12, 1.0, n))
    z = 0.012 + 0.055 * (d / r) ** 2 * g.uniform(0.3, 1.2, n)
    for i in range(n):
        th = a[i] + math.pi / 2 + g.normal(0, 0.55)
        L = g.uniform(0.08, 0.26)
        dz = g.normal(0, 0.10)
        e = np.array((math.cos(th), math.sin(th), dz)) * L / 2
        c = np.array((d[i] * math.cos(a[i]), d[i] * math.sin(a[i]), z[i]))
        m = c + np.array((g.normal(0, 0.006), g.normal(0, 0.006), g.normal(0, 0.004)))
        k = g.uniform(0.0010, 0.0024)
        t = tk.tube([c - e, m, c + e], [k, k * 1.1, k * 0.6], 5, (g.uniform(0, 0.2), g.uniform(0, 0.4), 0, g.uniform(0.6, 1.0)), GALV if i % 41 == 0 else TWIG, caps=False)
        s.add(t)
    return s.join()


def plank(L, seed, w=0.225, t=0.038):
    """A scaffold board: banded ends, grey, paint on it."""
    s = Stack()
    g = np.random.default_rng(seed)
    s.add(tk.box((0, -w / 2, 0), (L, w / 2, t), (0.2, 0.06, 0.04), 0.003, (0.1, g.uniform(0.1, 0.4), 0.0, 1.0), 0.0, TIMBER, uvoff=(g.uniform(0, 5), 0)))
    for x in (0.0, L - 0.035):
        s.add(tk.box((x - 0.002, -w / 2 - 0.002, -0.002), (x + 0.037, w / 2 + 0.002, t + 0.002), 0.2, 0.001, (0.5, 0.2, 0.2, 1.0), 0.1, GALV))
    return s.join()


def drops(s, runs, seed):
    """Water hanging from an edge: runs are (from, to, how many)."""
    g = np.random.default_rng(seed)
    tpl = Part()
    prof = [(0.35, 0.0), (0.75, -0.35), (1.0, -1.0), (0.86, -1.55), (0.45, -1.9), (0.02, -2.0)]
    v = [(r * math.cos(2 * math.pi * j / 8), r * math.sin(2 * math.pi * j / 8), z) for r, z in prof for j in range(8)]
    q = [(k * 8 + j, (k + 1) * 8 + j, (k + 1) * 8 + (j + 1) % 8, k * 8 + (j + 1) % 8) for k in range(5) for j in range(8)]
    tpl.raw(v, np.zeros((48, 2)), CLEAN, q, mat=DROP, smooth=True)
    M = []
    for a, b, n in runs:
        a, b = np.asarray(a, float), np.asarray(b, float)
        for t in g.uniform(0, 1, n):
            r = 0.0012 + 0.0022 * g.uniform(0, 1) ** 1.6
            m = np.diag((r, r, r * g.uniform(0.8, 1.25), 1.0))
            m[:3, 3] = a + (b - a) * t
            M.append(m)
    s.many(tpl, M, seed)


def rope_bag(seed, mat=ORANGE):
    """A tackle bag slumped on the deck with the tail of a rope coming out of it."""
    s = Stack()
    g = np.random.default_rng(seed)
    prof = [(0.02, 0.0), (0.135, 0.0), (0.158, 0.03), (0.165, 0.16), (0.150, 0.34), (0.158, 0.48), (0.120, 0.55), (0.085, 0.575), (0.02, 0.56)]
    k = 28
    v, uv = [], []
    for i, (r, z) in enumerate(prof):
        for j in range(k + 1):
            a = 2 * math.pi * j / k
            f = 1 + 0.05 * math.sin(3 * a + z * 9) + 0.035 * math.sin(7 * a - z * 15 + seed) + 0.10 * math.cos(a) * (z - 0.2)
            v.append((r * f * math.cos(a) + 0.10 * z * z, r * f * math.sin(a), z * (1 + 0.05 * math.sin(2 * a))))
            uv.append((a * 0.16, z))
    q = [(i * (k + 1) + j, i * (k + 1) + j + 1, (i + 1) * (k + 1) + j + 1, (i + 1) * (k + 1) + j) for i in range(len(prof) - 1) for j in range(k)]
    p = Part()
    p.raw(v, uv, (0.1, 0.35, 0.05, 1.0), q, mat=mat, smooth=True)
    s.add(p)
    for a in (-0.35, 0.35):                                           # shoulder straps
        s.add(tk.tube([(0.165 * math.cos(a) + 0.10 * z * z + 0.012 + 0.05 * math.sin(math.pi * z / 0.5), 0.165 * math.sin(a), z) for z in np.linspace(0.05, 0.50, 9)], 0.008, 6, (0, 0.3, 0, 1), RUBBER))
    pts = [(0.03, 0.0, 0.55), (0.06, 0.03, 0.60), (0.14, 0.06, 0.58), (0.23, 0.10, 0.40), (0.27, 0.16, 0.12), (0.33, 0.24, 0.012)]
    pts += [(0.33 + 0.16 * math.cos(t) * (1 - t / 40), 0.40 + 0.16 * math.sin(t) * (1 - t / 40), 0.008 + 0.0035 * t) for t in np.linspace(-1.3, 12.0, 60)]
    s.add(tk.tube(pts, 0.0055, 8, (0.0, 0.25, 0.0, 1.0), LINE))
    return s.join()


def maillon(c=(0.0, 0.1, 0.0, 1.0)):
    """An oval screw link, 7 mm wire, hanging in the X-Z plane."""
    pts = [(0.017 * math.cos(a), 0.0, 0.026 * math.sin(a) - 0.024) for a in np.linspace(0, 2 * math.pi, 25)]
    s = Stack()
    s.add(tk.tube(pts, 0.0036, 8, c, GALV, caps=False))
    s.add(tk.prism(6, 0.0062, -0.034, -0.014, c, GALV, bev=0.001), tr(0.017, 0, 0))
    return s.join()


def dress(seed=91):
    s = Stack()
    g = np.random.default_rng(seed)
    out, dn = (0, 1, 0), (0, 0, -1)

    # ---- the rig: two through bolts with hangers in the walkway, a canvas over the edge, the rebelay on the chord
    for x in (RIG_X - 0.4, RIG_X + 0.4):
        s.add(kit.bolt((0.0, 0.1, 0.0, 1.0), GALV, 0.016, 0.0105, 0.010), tr(x, 9.5, WALK + 0.004))
        s.add(tk.box((x - 0.019, 9.482, WALK), (x + 0.019, 9.532, WALK + 0.004), 0.05, 0.0008, (0, 0.1, 0, 1), 0.0, GALV))
        s.add(tk.box((x - 0.017, 9.528, WALK + 0.001), (x + 0.017, 9.532, WALK + 0.046), 0.05, 0.0008, (0, 0.1, 0, 1), 0.0, GALV))
        s.add(maillon(), frame((x, 9.531, WALK + 0.040), (1, 0, 0), (0, -0.85, 0.5)))
        s.add(tk.prism(24, 0.045, WALK + 0.0005, WALK + 0.0012, (0, 0.5, 0, 1), RUBBER), tr(x, 9.5, 0))
    pts, w = [], 0.30
    prof = [(9.62, WALK + 0.007), (9.75, WALK + 0.009), (9.90, WALK + 0.006), (9.985, WALK + 0.005), (10.004, WALK - 0.004), (10.007, WALK - 0.10), (10.006, WALK - 0.30), (10.010, WALK - 0.42)]
    nx = 13
    v, uv = [], []
    for i, (yy, zz) in enumerate(prof):
        for j in range(nx):
            x = -w + 2 * w * j / (nx - 1)
            v.append((RIG_X + x * (1 - 0.03 * math.sin(i)), yy + (0.005 * abs(math.sin(j * 1.3 + i)) if i > 4 else 0.0), zz + (0.004 * abs(math.sin(j * 0.9 + i * 1.7)) if i < 4 else 0.0)))
            uv.append((x, i * 0.1))
    q = [(i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j) for i in range(len(prof) - 1) for j in range(nx - 1)]
    p = Part()
    nr = np.cross(np.subtract(v[1], v[0]), np.subtract(v[nx], v[0]))
    if nr[2] < 0:
        q = [f[::-1] for f in q]
    p.raw(v, uv, (0.1, 0.5, 0.0, 1.0), q, mat=ORANGE, smooth=True)
    p.raw(v, uv, (0.1, 0.8, 0.0, 1.0), [f[::-1] for f in q], mat=RUBBER, smooth=True)
    s.add(p)
    # the rebelay: a galvanised cleat through the chord's web, an eye at (8.9, 9.92, 24.23)
    ax, az = RIG_X + 0.5, 24.23
    s.add(tk.box((ax - 0.06, FACE, az - 0.095), (ax + 0.06, FACE + 0.010, az + 0.085), 0.05, 0.0015, (0.05, 0.1, 0, 1), 0.1, GALV))
    s.add(tk.box((ax - 0.06, FACE, az - 0.050), (ax + 0.06, Y + YF + 0.030, az - 0.040), 0.05, 0.0015, (0.05, 0.1, 0, 1), 0.1, GALV))
    s.many(kit.BOLT, frames_on([(ax - 0.035, FACE + 0.010, az + 0.050), (ax + 0.035, FACE + 0.010, az + 0.050), (ax, FACE + 0.010, az - 0.075)], out, 3), 3, 0.0)
    s.add(tk.tube([(ax, Y + YF, az - 0.062), (ax, Y + YF, az - 0.018)], 0.008, 10, (0, 0.1, 0, 1), GALV))
    s.add(tk.tube([(ax + 0.019 * math.cos(a), Y + YF, az + 0.019 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 23)], 0.0065, 8, (0, 0.1, 0, 1), GALV, caps=False))
    s.add(tk.prism(6, 0.013, az - 0.040, az - 0.028, (0, 0.1, 0, 1), GALV, bev=0.001), tr(ax, Y + YF, 0))
    s.add(tk.prism(6, 0.013, az - 0.062, az - 0.050, (0, 0.1, 0, 1), GALV, bev=0.001), tr(ax, Y + YF, 0))

    # ---- marks: stencils from the last repainting, chalk from every inspection since
    zt, zb = (TOP0 + TOP1) / 2, (BOT0 + BOT1) / 2
    mark(s, "st_load", (7.02, FACE, zt), 0.26, out, turn=0.5)
    mark(s, "st_member", (10.15, FACE, zt + 0.01), 0.62, out, turn=-0.4)
    mark(s, "ch_date", (8.02, FACE, zt + 0.045), 0.27, out, turn=5)
    mark(s, "ch_ok", (8.34, FACE, zt - 0.055), 0.15, out, turn=-7)
    mark(s, "ch_arrow", (9.05, FACE, zt - 0.02), 0.24, out, turn=-38)
    mark(s, "ch_ring", (8.913, FACE + TA + 0.012, TOP0 + 0.064), 0.075, out, lift=0.006)
    mark(s, "st_member", (7.30, FACE, zb + 0.005), 0.66, out, turn=0.6)
    mark(s, "ch_count", (8.38, 9.63, BOT1), 0.40, (0, 0, 1), up=(0, -1, 0), turn=6)          # on the stay plate, to be read from the rope
    mark(s, "ch_repl", (9.42, FACE, zb + 0.035), 0.34, out, turn=-4)
    mark(s, "ch_note", (6.42, FLAT, 24.72), 0.23, out, turn=4)
    mark(s, "ch_tick", (6.0, FLAT + 0.0005, 24.62), 0.10, out, turn=8)
    mark(s, "tag", (11.62, FLAT, 25.02), 0.115, out)
    mark(s, "ch_cross", (12.52, FLAT, 24.82), 0.13, out, turn=12)
    mark(s, "ch_date", (12.0, FACE, zb + 0.140), 0.24, out, turn=-2)
    mark(s, "ch_ring2", (11.4, FACE + 0.001, zb), 0.10, out, lift=0.018)
    mark(s, "st_panel", (9.9, 9.6 + YW - 0.016, 25.95), 0.30, out, turn=-40.1)
    mark(s, "st_year", (13.6, FACE, zt), 0.27, out)
    mark(s, "smear", (7.7, FACE + TA, TOP0 + 0.05), 0.24, out, turn=2)
    for name, at, w, up in (("dp_run", (6.92, FACE, 24.30), 0.10, (0, 0, 1)), ("dp_run2", (6.71, FACE, 24.31), 0.11, (0, 0, 1)), ("dp_run", (11.05, FACE, zt + 0.02), 0.11, (0, 0, 1)),
                            ("dp_run2", (6.02, Y + kit.YP + 0.0005, 26.4), 0.09, (0, 0, 1))):
        mark(s, name, at, w, out)
    for name, x, y, w, t in (("dp_a", 6.82, 9.70, 0.20, 20), ("dp_b", 6.62, 9.52, 0.18, 80), ("dp_c", 6.95, 9.60, 0.22, 200)):
        mark(s, name, (x, y, BOT1), w, (0, 0, 1), up=(0, 1, 0), turn=t)
    for x, y, w, t in ((7.35, 9.70, 0.22, 40), (10.9, 9.3, 0.25, 160), (12.4, 9.72, 0.18, 10)):
        mark(s, "dp_a" if t > 20 else "dp_c", (x, y, WALK), w, (0, 0, 1), up=(0, 1, 0), turn=t, lift=0.002)

    makers_plate(s, 9.50, 29.262, FACE)

    # ---- nests: on the stay plate by the post, and up in the corner of a top gusset
    s.add(nest(5), tr(6.80, 9.62, BOT1 + 0.001))
    s.add(nest(6, 0.13), tr(12.33, 9.60, 25.02))
    s.add(nest(7, 0.15), tr(5.55, 9.58, BOT1 + 0.012))

    # ---- what the painters left: two boards on the laterals, wedges, a kettle on a hook, a rag
    s.add(plank(3.9, 1), frame((9.1, 8.62, 24.262), (1, -0.04, 0), (0, 0, 1)))
    s.add(plank(3.4, 2), frame((9.55, 8.88, 24.262), (1, 0.035, 0.0), (0, 0, 1)))
    s.add(plank(2.4, 3, 0.15, 0.05), frame((12.9, 8.95, 24.30), (0.55, -1, 0.02), (0, 0, 1)))
    s.add(tk.box((10.7, 9.42, BOT1 + 0.012), (10.98, 9.56, BOT1 + 0.075), 0.1, 0.004, (0.1, 0.3, 0.1, 1), 0.0, TIMBER), None)
    s.add(tk.prism(4, 0.06, BOT1 + 0.012, BOT1 + 0.30, (0.1, 0.4, 0.1, 1), TIMBER, r1=0.045), tr(5.06, 9.50, 0))
    kx, ky, kz = 7.92, 8.05, 25.60
    s.add(tk.prism(24, 0.078, kz, kz + 0.17, (0.35, 0.2, 0.55, 1), GALV, smooth=True, r1=0.088, caps=(True, False)), tr(kx, ky + 0.12, 0))
    s.add(tk.prism(24, 0.082, kz + 0.10, kz + 0.105, (0.05, 0.0, 0.0, 1), PAINT), tr(kx, ky + 0.12, 0))
    s.add(tk.tube([(kx - 0.088, ky + 0.12, kz + 0.16), (kx - 0.07, ky + 0.10, kz + 0.27), (kx, ky + 0.06, kz + 0.34), (kx + 0.07, ky + 0.10, kz + 0.27), (kx + 0.088, ky + 0.12, kz + 0.16)], 0.0025, 6, (0.3, 0, 0, 1), GALV))
    s.add(tk.tube([(kx, ky + 0.06, kz + 0.33), (kx, ky + 0.03, kz + 0.42), (kx, ky - 0.02, kz + 0.42), (kx, ky - 0.02, kz + 0.38)], 0.003, 6, (0.3, 0, 0, 1), GALV))
    # a bit of blue rope somebody tied round a post and never took off (it is grey now)
    rope = [(6.0 + 0.115 * math.cos(t), 9.6 + 0.215 * math.sin(t), 26.02 + 0.0016 * t + 0.004 * math.sin(3 * t)) for t in np.linspace(0, 18.8, 90)]
    rope += [(6.11, 9.62 + 0.14, 25.98), (6.12, 9.80, 25.80), (6.10, 9.83, 25.55), (6.13, 9.82, 25.33)]
    s.add(tk.tube(rope, 0.005, 6, (0.0, 0.5, 0.1, 1), LINE))

    # ---- what has come off and stayed: flakes of rust and paint on every ledge a hand would rest on
    m = 620
    ledge = g.integers(0, 4, m)
    fx = g.uniform(5.2, 13.2, m)
    fy = np.select([ledge == 0, ledge == 1, ledge == 2], [Y + YW + TW + TA + g.beta(1.2, 2.5, m) * 0.078, Y + g.uniform(-0.29, 0.29, m), Y + YW + TW + TA + g.beta(1.2, 2.5, m) * 0.078], Y - 0.20 + g.uniform(0, 0.4, m))
    fz = np.select([ledge == 0, ledge == 1, ledge == 2], [np.full(m, BOT0 + 0.012 + TA), np.full(m, BOT1 + 0.0005), np.full(m, TOP0 + 0.012 + TA)], np.full(m, BOT0 + 0.0125))
    on = (ledge != 1) | ((fx > 6.56) & (fx < 7.16)) | ((fx > 7.98) & (fx < 8.82)) | ((fx > 10.84) & (fx < 11.44))      # lacing lets them through, stay plates keep them
    v, tri, col = [], [], []
    for x, y, z in np.column_stack((fx, fy, fz))[on]:
        r = 0.0025 + 0.010 * g.uniform(0, 1) ** 2.5
        a = np.sort(g.uniform(0, 2 * np.pi, 6))
        q = r * g.uniform(0.6, 1.1, 6)
        i = len(v)
        tx, ty = g.normal(0, 0.12, 2)
        v += [(x, y, z + 0.0018)] + [(x + k * math.cos(t), y + k * math.sin(t), z + 0.0009 + abs(k * (tx * math.cos(t) + ty * math.sin(t)))) for k, t in zip(q, a)]
        tri += [(i, i + 1 + k, i + 1 + (k + 1) % 6) for k in range(6)]
        col += [(1.0 if g.uniform() < 0.72 else 0.0, g.uniform(0.0, 0.5), 0.0, 0.8)] * 7
    p = Part()
    p.raw(v, np.asarray(v)[:, :2] * 1.7, col, t=tri, mat=PAINT)
    s.add(p)
    # a cable that has lost its clips: down from the junction box, a loop, a taped end
    cx = 10.62
    cab = [(cx, Y + YW + TW + 0.03, 29.33), (cx + 0.01, 9.875, 29.20), (cx + 0.03, 9.945, 29.02), (cx + 0.07, 9.95, 28.80), (cx + 0.16, 9.93, 28.55), (cx + 0.27, 9.90, 28.45), (cx + 0.37, 9.88, 28.52),
           (cx + 0.40, 9.88, 28.66), (cx + 0.35, 9.89, 28.74), (cx + 0.29, 9.90, 28.68)]
    from mathutils.geometry import interpolate_bezier
    from mathutils import Vector
    P = [Vector(c) for c in cab]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]) / 6 for i in range(len(P))]
    curve = [c for i in range(len(P) - 1) for c in interpolate_bezier(P[i], P[i] + T[i], P[i + 1] - T[i + 1], P[i + 1], 7)[: 7 if i == len(P) - 2 else 6]]
    s.add(tk.tube([tuple(c) for c in curve], 0.0058, 8, (0.0, 0.35, 0.0, 1), RUBBER))
    s.add(tk.tube([tuple(c) for c in curve[-4:]], 0.0078, 8, (0.0, 0.2, 0.0, 1), WEB))

    # ---- drops along every lower edge near the rig, thickest where the runs come down
    runs = []
    for x0, x1, k in ((5.0, 7.5, 40), (7.5, 9.6, 90), (9.6, 13.0, 55)):
        runs += [((x0, Y + YF - 0.004, TOP0 + 0.0125), (x1, Y + YF - 0.004, TOP0 + 0.0125), k), ((x0, Y + YF - 0.004, BOT0 + 0.0125), (x1, Y + YF - 0.004, BOT0 + 0.0125), k),
                 ((x0, 9.988, SLAB0 + 0.002), (x1, 9.988, SLAB0 + 0.002), k), ((x0, Y - YF + 0.004, BOT0 + 0.0125), (x1, Y - YF + 0.004, BOT0 + 0.0125), k // 2)]
    runs += [((6.6, Y + kit.YP - 0.01, 28.35), (9.6, Y + kit.YP - 0.01, 25.75), 60)]
    drops(s, runs, seed)

    # ---- the rail panel they unbolted, flat on two battens, its bolts in a tin
    lay = Stack()
    deck.rail_rails(lay, 0.03, 2.33, 77, y=0.0)
    p = lay.join()
    M = np.array([[1, 0, 0, 4.25], [0, 0, -1, 8.62 + DECK + 0.27], [0, 1, 0, WALK + 0.115], [0, 0, 0, 1.0]])
    s.add(p, M)
    for x in (4.75, 6.05):
        s.add(tk.box((x - 0.04, 7.45, WALK), (x + 0.04, 8.75, WALK + 0.05), 0.3, 0.003, (0.1, 0.3, 0.1, 1), 0.0, TIMBER))
    s.add(tk.prism(20, 0.055, WALK, WALK + 0.12, (0.5, 0.2, 0.2, 1), GALV, smooth=True, caps=(True, False)), tr(6.75, 8.28, 0))
    s.many(kit.bolt((0.6, 0.2, 0, 1), GALV, 0.05), frames_on([(6.75 + g.uniform(-0.03, 0.03), 8.28 + g.uniform(-0.03, 0.03), WALK + 0.03 + 0.012 * i) for i in range(6)], (0.3, 0.2, 1), 4, tilt=0.9), 4, 0.5)

    # ---- the crew's gear on the walkway, out of the way of anyone climbing back over
    s.add(rope_bag(3), frame((7.02, 9.25, WALK), (0.6, 0.8, 0), (0, 0, 1)))
    s.add(rope_bag(8, WEB), frame((10.15, 9.42, WALK), (-0.9, 0.3, 0), (0, 0, 1)))
    s.add(tk.box((10.45, 8.35, WALK), (10.97, 8.62, WALK + 0.20), 0.15, 0.012, (0.3, 0.3, 0.05, 1), 0.2, GALV))
    s.add(tk.box((10.47, 8.37, WALK + 0.20), (10.95, 8.60, WALK + 0.245), 0.15, 0.010, (0.3, 0.3, 0.05, 1), 0.2, GALV))
    s.add(tk.tube([(10.60, 8.485, WALK + 0.24), (10.60, 8.485, WALK + 0.285), (10.82, 8.485, WALK + 0.285), (10.82, 8.485, WALK + 0.24)], 0.007, 8, (0.1, 0.2, 0, 1), RUBBER))
    coil = [(9.92 + 0.19 * math.cos(t) * (1 + 0.05 * math.sin(t * 0.37)), 8.55 + 0.19 * math.sin(t) * (1 + 0.05 * math.cos(t * 0.53)), WALK + 0.008 + 0.0017 * t + 0.004 * math.sin(t * 2.1)) for t in np.linspace(0, 47, 260)]
    s.add(tk.tube(coil, 0.0055, 7, (0.0, 0.3, 0.0, 1), WEB))
    return s.join()


def cone(seed=93):
    """A traffic cone, 750 mm, with a sleeve; scuffed, dirty at the foot."""
    s = Stack()
    s.add(tk.box((-0.20, -0.20, 0.0), (0.20, 0.20, 0.035), 0.1, 0.012, (0.1, 0.6, 0, 1), 0.0, RUBBER))
    s.add(tk.prism(28, 0.145, 0.035, 0.40, (0.1, 0.35, 0, 1), ORANGE, smooth=True, r1=0.092, caps=(False, False)))
    s.add(tk.prism(28, 0.094, 0.40, 0.58, (0.05, 0.25, 0, 1), LINE, smooth=True, r1=0.066, caps=(False, False)))
    s.add(tk.prism(28, 0.064, 0.58, 0.75, (0.05, 0.15, 0, 1), ORANGE, smooth=True, r1=0.030, caps=(False, True)))
    return s.join()


def barrier(seed=95):
    """A trestle with a red-and-white board, 1.8 m; its feet along X, the board faces +Y and -Y."""
    s = Stack()
    n = 9
    for i in range(n):
        x0 = -0.9 + 1.8 * i / n
        s.add(tk.box((x0, -0.012, 0.72), (x0 + 1.8 / n, 0.012, 0.92), 0.2, 0.0, (0.1, 0.25, 0.05, 1), 0.0, WEB if i % 2 == 0 else LINE))
    for sx in (-0.75, 0.75):
        for sy in (-1, 1):
            s.add(tk.tube([(sx, sy * 0.28, 0.0), (sx, sy * 0.018, 0.98)], 0.014, 8, (0.35, 0.3, 0.1, 1), GALV))
        s.add(tk.tube([(sx, -0.20, 0.28), (sx, 0.20, 0.28)], 0.008, 6, (0.35, 0.3, 0.1, 1), GALV))
        s.add(tk.box((sx - 0.17, -0.12, 0.29), (sx + 0.17, 0.12, 0.40), 0.12, 0.03, (0.1, 0.5, 0.0, 1), 0.0, RUBBER))
    s.add(tk.prism(16, 0.055, 0.92, 1.00, (0, 0.2, 0, 1), RUBBER), tr(0.62, 0, 0))
    s.add(tk.prism(18, 0.090, -0.025, 0.025, CLEAN, GLASS, bev=0.012), tr(0.62, 0, 1.09) @ np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return s.join()


def roof_sign(seed=97):
    """The developer's name on the roof of an office block across the river, 2.6 m letters on a steel frame, one of them dead.
    Faces -Y here (Unreal's +Y), its foot at z 0."""
    import bpy
    s = Stack()
    font = next(p for p in (os.path.join(HERE, "..", "tools", "fonts", "Anton-Regular.ttf"), "/home/claude/fonts/Anton-Regular.ttf") if os.path.exists(p))
    ff = bpy.data.fonts.load(font)
    x = 0.0
    parts = []
    for i, ch in enumerate("CARRICK"):
        cu = bpy.data.curves.new("sign", 'FONT')
        cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u = ch, ff, 3.0, 0.09, 4
        ob = bpy.data.objects.new("sign", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        me.calc_loop_triangles()
        v = np.array([tuple(q.co) for q in me.vertices])
        t = np.array([tuple(q.vertices) for q in me.loop_triangles], int)
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob, do_unlink=True)
        w = v[:, 0].max() - v[:, 0].min()
        v[:, 0] += x - v[:, 0].min()
        P = np.column_stack((v[:, 0], -v[:, 2], v[:, 1]))           # stand it up: the letter's face looks to -Y
        parts.append((P, t, GALV if i == 3 else GLASS))
        x += w + 0.42
    L = x - 0.42
    z0 = 1.35 - min(p[:, 2].min() for p, _, _ in parts)
    for P, t, mat in parts:
        p = Part()
        P = P + (-L / 2, 0.0, z0)
        a = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        front = a[:, 1] < -1e-9
        if (P[t[front]].mean(1)[:, 1]).mean() > 0:                  # faces turned by the axis swap
            t = t[:, ::-1]
        p.raw(P, P[:, (0, 2)], (0.1, 0.2, 0.0, 1.0), t=t, mat=mat)
        s.add(p)
    col = (0.5, 0.2, 0.2, 1.0)
    for xx in pitch(-L / 2, L / 2, 2.2):
        s.add(tk.box((xx - 0.05, 0.16, 0.0), (xx + 0.05, 0.26, 4.3), 1.0, 0.0, col, 0.0, PAINT))
        s.add(tk.tube([(xx, 0.26, 3.6), (xx, 2.4, 0.0)], 0.035, 6, col, PAINT))
    for z in (1.5, 2.7, 3.9):
        s.add(tk.box((-L / 2 - 0.3, 0.10, z - 0.035), (L / 2 + 0.3, 0.17, z + 0.035), 2.0, 0.0, col, 0.0, PAINT))
    return s.join()


def barge(seed=99):
    """A work barge, 31 m, moored for the winter: rusty hull, sheeted hold, tyres along her sides, a light left on in the wheelhouse.
    Her waterline is z 0, X runs from stern to bow."""
    s = Stack()
    g = np.random.default_rng(seed)
    st = [(-15.0, 2.4, 0.0, 1.45), (-13.6, 2.95, -0.9, 1.25), (12.0, 3.0, -0.9, 1.25), (14.6, 2.5, -0.2, 1.60), (15.7, 1.8, 0.6, 1.85)]
    fine = []
    for (xa, ha, ba, ta), (xb, hb, bb, tb) in zip(st, st[1:]):
        n = max(1, int(round((xb - xa) / 1.0)))
        fine += [tuple(p + (q - p) * i / n for p, q in zip((xa, ha, ba, ta), (xb, hb, bb, tb))) for i in range(n)]
    fine.append(st[-1])
    sec = lambda h, b, t: [(-h, t), (-h, 0.45 * t + 0.55 * (b + 0.3)), (-h, b + 0.3), (-h + 0.3, b), (h - 0.3, b), (h, b + 0.3), (h, 0.45 * t + 0.55 * (b + 0.3)), (h, t)]
    v, uv, c = [], [], []
    for x, h, b, t in fine:
        for k, (y, z) in enumerate(sec(h, b, t)):
            v.append((x, y, z))
            uv.append((x, k * 1.1 + z))
            c.append((0.42 + 0.35 * math.exp(-abs(z) / 0.25) + g.uniform(-0.1, 0.1), 0.25, 0.35, 1.0))
    q = [(i * 8 + k, i * 8 + k + 1, (i + 1) * 8 + k + 1, (i + 1) * 8 + k) for i in range(len(fine) - 1) for k in range(7)]
    A = np.asarray(v)
    f = A[list(q[0])]
    if np.cross(f[1] - f[0], f[3] - f[0])[1] > 0:                          # the first strip is her port side: it looks to -Y
        q = [w[::-1] for w in q]
    p = Part()
    p.raw(v, uv, c, q, mat=PAINT)
    s.add(p)
    for x, h, b, t in (fine[0], fine[-1]):                                 # transom and stem plate
        e = sec(h, b, t)
        w = [(x, y, z) for y, z in e]
        tri = [(0, k, k + 1) for k in range(1, 7)]
        n = np.cross(np.subtract(w[1], w[0]), np.subtract(w[2], w[0]))
        if n[0] * x < 0:
            tri = [a[::-1] for a in tri]
        p = Part()
        p.raw(w, e, (0.5, 0.3, 0.4, 1.0), t=tri, mat=PAINT)
        s.add(p)
    dv = [(x, sy * h, t - 0.22) for x, h, b, t in fine for sy in (-1, 1)]
    p = Part()
    p.raw(dv, [(x, y) for x, y, _ in dv], (0.45, 0.6, 0.1, 0.8), [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(fine) - 1)], mat=PAINT)
    s.add(p)
    for sy in (-1, 1):
        s.add(tk.tube([(x, sy * (h + 0.03), t - 0.02) for x, h, b, t in fine], 0.075, 6, (0.5, 0.3, 0.2, 1.0), PAINT))
        s.add(tk.tube([(x, sy * (h + 0.05), t - 0.55) for x, h, b, t in fine[1:-2]], 0.055, 6, (0.5, 0.3, 0.3, 1.0), PAINT))
        for x in np.arange(-11.5, 12.0, 3.9):
            s.add(tk.tube([(x + 0.36 * math.cos(a), sy * 3.16, 0.55 + 0.36 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)], 0.12, 8, (0, 0.5, 0, 1), RUBBER, caps=False))
            s.add(tk.tube([(x, sy * 3.05, 1.2), (x, sy * 3.16, 0.9)], 0.018, 5, (0, 0.5, 0, 1), LINE))
    s.add(tk.box((-6.6, -2.25, 1.0), (10.9, 2.25, 1.62), (1.0, 1.0, 0.4), 0.0, (0.45, 0.3, 0.3, 1.0), 0.1, PAINT))
    n = 60                                                                 # the sheet over the hatch, sagging between its hoops
    X, K = np.meshgrid(np.linspace(-6.7, 11.0, n), np.linspace(-1, 1, 15), indexing="ij")
    hoop = np.abs(np.cos(np.pi * (X + 6.7) / 1.77))
    Z = 1.60 + (0.75 - 0.10 * (1 - hoop)) * (1 - np.abs(K) ** 2.6) + 0.02 * np.sin(X * 7 + K * 5)
    v = np.stack((X, K * 2.32, Z), -1)
    i = np.arange(X.size).reshape(X.shape)
    q = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)
    p = Part()
    p.raw(v, np.stack((X, K * 2.3), -1), (0.0, 0.45, 0.15, 1.0), q, mat=kit.SHEET, smooth=True)
    s.add(p)
    s.add(tk.box((-12.2, -1.5, 1.0), (-9.0, 1.5, 3.55), (0.8, 0.8, 0.8), 0.03, (0.30, 0.25, 0.3, 1.0), 0.15, PAINT))      # wheelhouse
    s.add(tk.box((-12.5, -1.75, 3.55), (-8.7, 1.75, 3.65), 1.0, 0.02, (0.35, 0.5, 0.2, 1.0), 0.15, PAINT))
    for y in (-0.95, 0.0, 0.95):
        s.add(tk.box((-9.0, y - 0.38, 2.45), (-8.985, y + 0.38, 3.25), 1.0, 0.0, CLEAN, 0.0, GLASS))
    for sy in (-1, 1):
        for x in (-11.4, -9.9):
            s.add(tk.box((x - 0.5, min(sy * 1.5, sy * 1.512), 2.45), (x + 0.5, max(sy * 1.5, sy * 1.512), 3.25), 1.0, 0.0, CLEAN, 0.0, GLASS))
    s.add(tk.tube([(-10.6, 0, 3.6), (-10.6, 0, 6.6)], 0.035, 6, (0.4, 0.2, 0.2, 1.0), PAINT))
    s.add(tk.prism(10, 0.10, 6.55, 6.75, CLEAN, GLASS), tr(-10.6, 0, 0))
    for x in (-14.0, 13.6):
        for y in (-1.1, 1.1):
            s.add(tk.prism(10, 0.10, 1.2, 1.85, (0.6, 0.3, 0.2, 1.0), PAINT, bev=0.02), tr(x, y, 0))
    for x0, x1 in ((-14.0, -17.5), (13.6, 17.2)):                          # mooring lines to the quay on her +Y side
        s.add(tk.tube([(x0 + (x1 - x0) * t, 1.1 + 2.7 * t, 1.75 + 2.85 * t - 0.7 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)], 0.022, 6, (0, 0.5, 0, 1), LINE))
    return s.join()


MODULES = {"SM_GB_Barge": barge, "SM_GB_Dress": dress, "SM_GB_Cone": cone, "SM_GB_Barrier": barrier, "SM_GB_RoofSign": roof_sign,
           "SM_GB_SignWorks": lambda: stand_sign("works", 0.90, "tri"), "SM_GB_SignArrow": lambda: stand_sign("arrow", 0.75, "disc"), "SM_GB_SignWeak": weak_bridge, "SM_GB_SignClosed": road_closed,
           "SM_GB_PlateFront": lambda: number_plate("plate_f"), "SM_GB_PlateRear": lambda: number_plate("plate_r")}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    kit.MODULES = MODULES
    rows, _ = kit.main(argv)
    print("@@JSON@@" + json.dumps({"modules": rows}))
