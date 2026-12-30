# THE DROP - Graybridge Fire & Rescue's first engine, RESCUE 1: a British rescue pump, for mission 1.2 "The Edge".
# An original design of the usual kind: a two-axle tilt cab, a locker body with roller shutters, the pump at the back, a
# 13.5 m ladder on the roof gantry, right-hand drive. No maker's name or badge.
#
#   blender -b --factory-startup -P blender/td_fire_engine_gb.py -- [--render <whole path without the number>]     only to look at it
#   blender -b --factory-startup -P blender/td_fire_bake.py -- gb
#       -> export/fire/SM_FireEngineGB.fbx and its baked, worn textures T_Fire_GB*     (blender/td_fire_gb.py names the surfaces;
#          imported by unreal/Python/td_ue_edge_site.py)
#
# Metres, nose +X, left (nearside) +Y, origin on the ground under the middle: 8.2 long, 2.5 wide, 3.2 high. Slots are named
# M_GB_* (made by the Unreal script) and M_Fire_Lens* (the rescue kit's lamps; ATDEmergencyLights pulses the blue ones).
# Two shutters are up: the pump's at the back and the first locker's on the nearside. The body has real openings there; what is
# in them comes from blender/td_fire_bay.py (SM_Rescue_PumpBay, SM_Rescue_Locker), placed with this mesh's own transform.
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402  (first: outside Blender, bmesh and mathutils come with it)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "export", "fire")
FONT = os.environ.get("TD_GB_FONT", "C:/Windows/Fonts/arialbd.ttf")
TAU = math.tau
FA, RA, WR, WZ = 2.75, -1.65, 0.49, 0.49
CX0, CX1, HW = 1.22, 4.02, 1.22                       # the cab's back wall, its face, half its width
BX0, BX1, BW, BZ0, BZ1 = -3.98, 1.10, 1.25, 0.52, 2.50
OPEN_BACK = ((-4.20, -0.50, 0.84), (-3.46, 0.50, 2.20))            # corners of the two openings, the same as in td_fire_bay.py
OPEN_SIDE = ((0.12, 0.60, 0.62), (1.02, 1.40, 2.24))
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
MATS = []


def mi(name):
    if name not in MATS:
        MATS.append(name)
    return MATS.index(name)


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def R(a, ax):
    return Matrix.Rotation(math.radians(a), 4, ax)


def tag(faces, m, smooth=False):
    i = mi(m)
    for f in faces:
        f.material_index, f.smooth = i, smooth


def box(c, s, m, b=0.006, M=None, seg=1):
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=(M or Matrix()) @ T(*c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    fs = list({f for v in r["verts"] for f in v.link_faces})
    tag(fs, m)
    b = min(b, 0.45 * min(s))
    if b > 0.0008:
        g = bmesh.ops.bevel(bm, geom=list({e for f in fs for e in f.edges}), offset=b, segments=seg, affect="EDGES", profile=0.6, clamp_overlap=True)
        tag(g["faces"], m)


def hollow(c, s, m, b, cuts, inside="M_GB_Black"):
    """box() with openings cut into it; cuts are pairs of corners. What the cut lays bare gets the surface inside."""
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0, matrix=T(*c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(t, geom=list(t.edges), offset=b, segments=2, affect="EDGES", profile=0.6, clamp_overlap=True)
    me = bpy.data.meshes.new("hollow")
    t.to_mesh(me)
    t.free()
    ob = bpy.data.objects.new("hollow", me)
    bpy.context.scene.collection.objects.link(ob)
    tools = []
    for lo, hi in cuts:
        k = bmesh.new()
        bmesh.ops.create_cube(k, size=1.0, matrix=T(*[(a + b_) / 2 for a, b_ in zip(lo, hi)]) @ Matrix.Diagonal([b_ - a for a, b_ in zip(lo, hi)] + [1.0]))
        cm = bpy.data.meshes.new("cut")
        k.to_mesh(cm)
        k.free()
        co = bpy.data.objects.new("cut", cm)
        bpy.context.scene.collection.objects.link(co)
        tools.append(co)
        md = ob.modifiers.new("cut", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "MANIFOLD", co
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    vs = [bm.verts.new(v.co) for v in out.vertices]
    for q in out.polygons:
        f = bm.faces.new([vs[i] for i in q.vertices])
        bare = any(all(lo[i] - 0.001 < out.vertices[v].co[i] < hi[i] + 0.001 for v in q.vertices for i in range(3)) for lo, hi in cuts)
        tag([f], inside if bare else m)
    for o in [ob] + tools:
        bpy.data.objects.remove(o)


def both(c, s, m, b=0.006, **k):
    for sy in (-1, 1):
        box((c[0], sy * c[1], c[2]), s, m, b, **k)


def lathe(pts, m, M, n=32, smooth=True, caps=True):
    """pts: (radius, height) along local Z."""
    rows = [[bm.verts.new(M @ Vector((r * math.cos(TAU * k / n), r * math.sin(TAU * k / n), h))) for k in range(n)] for r, h in pts]
    fs = [bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for a, b in zip(rows, rows[1:]) for k in range(n)]
    tag(fs, m, smooth)
    for row, rev in ((rows[0], True), (rows[-1], False)) if caps else ():
        tag([bm.faces.new(row[::-1] if rev else row)], m)


def tube(P, r, m, n=10):
    P = [Vector(p) for p in P]
    for a, b in zip(P, P[1:]):
        d = b - a
        M = Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        lathe([(r, 0.0), (r, d.length)], m, M, n)
    for p in P[1:-1]:
        g = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=6, radius=r, matrix=Matrix.Translation(p))
        tag({f for v in g["verts"] for f in v.link_faces}, m, True)


def poly(pts, n, m):
    """A flat face from points, turned so that it looks along n."""
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(Vector(n)) < 0:
        f.normal_flip()
    tag([f], m)


def text(s, h, m, M, align="CENTER"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = s, h, align, "CENTER", 3
    cu.extrude, cu.space_character = 0.0012, 1.06
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [bm.verts.new(M @ v.co) for v in me.vertices]
    for p in me.polygons:
        try:
            tag([bm.faces.new([vs[i] for i in p.vertices])], m)
        except ValueError:
            pass
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    bpy.data.objects.remove(ob)


LEFT = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # text plane -> the +Y side, read from outside
RIGHT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
FRONT = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
REAR = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


# ------------------------------------------------------------------ things that follow the cab's outline
class Outline:
    """From the back of the right side, round the front, to the back of the left side; s runs in metres."""

    def __init__(self, x0, x1, hw, r, rake=0.0, z0=1.5, n=7):
        P = [(x0, -hw), (x1 - r, -hw)]
        P += [(x1 - r + r * math.sin(a), -hw + r - r * math.cos(a)) for a in [math.pi / 2 * k / n for k in range(1, n)]] + [(x1, -hw + r)]
        P += [(x1 + 0.02 * (1 - (y / (hw - r)) ** 2), y) for y in [(-1 + 2 * k / 8) * (hw - r) for k in range(1, 8)]]      # a slight bow
        P += [(x, -y) for x, y in P[1 + n - 1 + 0:0:-1]] if False else []
        P += [(x1, hw - r)] + [(x1 - r + r * math.cos(a), hw - r + r * math.sin(a)) for a in [math.pi / 2 * k / n for k in range(1, n)]] + [(x1 - r, hw), (x0, hw)]
        self.P, self.x0, self.x1, self.rake, self.z0 = P, x0, x1, rake, z0
        self.S = [0.0]
        for a, b in zip(P, P[1:]):
            self.S.append(self.S[-1] + math.dist(a, b))
        self.mid = self.S[-1] / 2

    def at(self, s, z, off=0.0):
        s = max(0.0, min(self.S[-1], s))
        i = max(0, min(len(self.P) - 2, sum(q <= s for q in self.S) - 1))
        a, b, L = self.P[i], self.P[i + 1], self.S[i + 1] - self.S[i]
        k = (s - self.S[i]) / L
        def nrm(j):
            p, q = self.P[max(0, j - 1)], self.P[min(len(self.P) - 1, j + 1)]
            d = math.dist(p, q)
            return ((q[1] - p[1]) / d, -(q[0] - p[0]) / d)
        na, nb = nrm(i), nrm(i + 1)
        if L > 0.5:
            na = nb = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)
        nx, ny = na[0] + (nb[0] - na[0]) * k, na[1] + (nb[1] - na[1]) * k
        x, y = a[0] + (b[0] - a[0]) * k + nx * off, a[1] + (b[1] - a[1]) * k + ny * off
        w = max(0.0, (x - (self.x1 - 0.9)) / 0.9)
        return Vector((x - self.rake * max(0.0, z - self.z0) * w * w, y, z))

    def stops(self, s0, s1):
        return [s0] + [q for q in self.S if s0 + 1e-3 < q < s1 - 1e-3] + [s1]

    def panel(self, s0, s1, z0, z1, off, t, m, smooth=True, nz=1):
        """A plate that lies on the outline between s0 and s1, z0 and z1; off = how proud its face is, t = how thick."""
        S, Z = self.stops(s0, s1), [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
        o = [[bm.verts.new(self.at(s, z, off)) for s in S] for z in Z]
        i = [[bm.verts.new(self.at(s, z, off - t)) for s in S] for z in Z]
        fs = [bm.faces.new((o[r][k], o[r][k + 1], o[r + 1][k + 1], o[r + 1][k])) for r in range(nz) for k in range(len(S) - 1)]
        tag(fs, m, smooth)
        rim = [(o[0][k + 1], o[0][k], i[0][k], i[0][k + 1]) for k in range(len(S) - 1)] + [(o[-1][k], o[-1][k + 1], i[-1][k + 1], i[-1][k]) for k in range(len(S) - 1)]
        rim += [(o[r][0], o[r + 1][0], i[r + 1][0], i[r][0]) for r in range(nz)] + [(o[r + 1][-1], o[r][-1], i[r][-1], i[r + 1][-1]) for r in range(nz)]
        tag([bm.faces.new(f) for f in rim], m)

    def framed(self, s0, s1, z0, z1, glass="M_GB_Glass", w=0.035):
        self.panel(s0, s1, z0, z1, 0.004, 0.02, "M_GB_Rubber", nz=4)
        self.panel(s0 + w, s1 - w, z0 + w, z1 - w, 0.007, 0.02, glass, nz=4)

    def sx(self, x, side):
        """s of the place x on a side (-1 right, 1 left)."""
        return x - self.x0 if side < 0 else self.S[-1] - (x - self.x0)


def cab():
    O = Outline(CX0, CX1, HW, 0.24, rake=0.13, z0=1.55)
    Z = [0.98, 1.0, 1.3, 1.56, 1.9, 2.3, 2.62, 2.72, 2.775, 2.80]
    ins = [0.02, 0, 0, 0, 0, 0, 0.0, 0.015, 0.05, 0.11]
    rows = [[bm.verts.new(O.at(s, z, -k)) for s in O.S] for z, k in zip(Z, ins)]
    n = len(O.S)
    tag([bm.faces.new((a[k], a[k + 1], b[k + 1], b[k])) for a, b in zip(rows, rows[1:]) for k in range(n - 1)], "M_GB_Red", True)
    tag([bm.faces.new((b[0], b[-1], a[-1], a[0])) for a, b in zip(rows, rows[1:])][:], "M_GB_Red")
    tag([bm.faces.new(rows[-1])], "M_GB_Red")
    tag([bm.faces.new(rows[0][::-1])], "M_GB_Black")
    m = O.mid
    O.framed(m - 1.19, m + 1.19, 1.61, 2.50)                                                    # the windscreen
    O.panel(m - 1.0, m + 1.0, 2.525, 2.70, 0.012, 0.03, "M_GB_Red")                             # the header board
    text("FIRE", 0.15, "M_GB_White", T(CX1 - 0.13 * 1.06 + 0.036, 0, 2.612) @ R(-7.4, "Y") @ FRONT)
    for y in (-0.22, 0.42, 1.02):                                                                # wipers
        a, b = O.at(m + y, 1.60, 0.02), O.at(m + y - 0.5, 1.80, 0.022)
        tube([a, b], 0.007, "M_GB_Black", 6)
        tube([O.at(m + y - 0.72, 1.665, 0.02), O.at(m + y - 0.28, 1.935, 0.02)], 0.006, "M_GB_Rubber", 6)
    O.panel(m - 0.86, m + 0.86, 1.02, 1.30, 0.012, 0.03, "M_GB_Black")                          # the grille
    for k in range(6):
        O.panel(m - 0.83, m + 0.83, 1.04 + 0.043 * k, 1.06 + 0.043 * k, 0.03, 0.03, "M_GB_Black", nz=1)
    for y in (-0.55, 0.55):
        O.panel(m + y - 0.10, m + y + 0.10, 1.11, 1.19, 0.045, 0.04, "M_Fire_LensBlue")
    for side in (-1, 1):
        for x0, x1, z0 in ((2.80, 3.74, 1.62), (1.42, 2.50, 1.62)):
            a, b = sorted((O.sx(x0, side), O.sx(x1, side)))
            O.framed(a + 0.05, b - 0.05, z0, 2.46)
            for s in (a, b):                                                                     # the doors' gaps
                O.panel(s - 0.004, s + 0.004, 1.02, 2.62, 0.0015, 0.01, "M_GB_Black")
            O.panel(a, b, 2.616, 2.624, 0.0015, 0.01, "M_GB_Black")
            h = O.sx(x0 + 0.13, side)
            O.panel(h - 0.09, h + 0.09, 1.585, 1.60, 0.034, 0.03, "M_GB_Black")
            for d in (-0.085, 0.085):
                O.panel(h + d - 0.008, h + d + 0.008, 1.575, 1.61, 0.034, 0.034, "M_GB_Black")
            g = O.sx(x0 - 0.05, side)
            p, q = O.at(g, 1.25, 0.05), O.at(g, 2.35, 0.05)
            tube([O.at(g, 1.25, 0.0), p, q, O.at(g, 2.35, 0.0)], 0.014, "M_GB_Yellow", 8)         # grab rails
        for k in range(6):                                                                       # the band of blocks
            x0 = CX0 + 0.02 + 0.47 * k
            x1 = min(x0 + 0.47, CX1 - 0.27)
            if x1 - x0 > 0.05:
                a, b = sorted((O.sx(x0, side), O.sx(x1, side)))
                O.panel(a, b, 1.31, 1.56, 0.0025, 0.004, "M_GB_Yellow" if k % 2 else "M_GB_RedReflect")
        for z in (1.302, 1.568):
            a, b = sorted((O.sx(CX0 + 0.01, side), O.sx(CX1 - 0.27, side)))
            O.panel(a, b, z - 0.006, z + 0.006, 0.003, 0.004, "M_GB_White")
        M = (LEFT if side > 0 else RIGHT)
        text("RESCUE 1", 0.115, "M_GB_White", T(1.95, side * (HW + 0.003), 1.18) @ M)
        text("GRAYBRIDGE", 0.075, "M_GB_White", T(3.22, side * (HW + 0.003), 1.22) @ M)
        text("FIRE & RESCUE", 0.055, "M_GB_White", T(3.22, side * (HW + 0.003), 1.12) @ M)
        # mirrors on their arms
        ya = side * (HW + 0.27)
        tube([(3.70, side * HW, 2.52), (3.92, ya, 2.50), (3.92, ya, 1.72), (3.72, side * HW, 1.66)], 0.013, "M_GB_Black", 8)
        box((3.90, ya, 2.16), (0.09, 0.25, 0.42), "M_GB_Black", 0.03, seg=2)
        box((3.90, ya, 1.83), (0.08, 0.24, 0.18), "M_GB_Black", 0.03, seg=2)
        box((3.853, ya, 2.16), (0.004, 0.21, 0.37), "M_GB_Chrome", 0)
        box((3.858, ya, 1.83), (0.004, 0.20, 0.14), "M_GB_Chrome", 0)
    text("R1", 0.9, "M_GB_White", T(2.4, 0, 2.802) @ R(90, "Z"))
    # the light bar: two blue pods, a white middle, and small repeaters
    box((3.28, 0, 2.835), (0.30, 1.96, 0.05), "M_GB_Black", 0.012)
    for sy in (-1, 1):
        box((3.28, sy * 0.68, 2.92), (0.27, 0.58, 0.135), "M_Fire_LensBlue", 0.03, seg=3)
    box((3.28, 0, 2.92), (0.25, 0.74, 0.125), "M_GB_White", 0.02, seg=2)
    text("FIRE", 0.09, "M_GB_RedReflect", T(3.408, 0, 2.92) @ FRONT)
    box((1.9, 0.55, 2.86), (0.5, 0.42, 0.12), "M_GB_Black", 0.03, seg=2)                         # air conditioning
    tube([(1.5, -0.8, 2.8), (1.46, -0.8, 3.35)], 0.004, "M_GB_Black", 6)                          # the radio's aerial


def bumper():
    O = Outline(3.36, 4.10, 1.24, 0.22)
    e = O.S[-1]
    O.panel(0, e, 0.34, 0.655, 0.0, 0.10, "M_GB_Black", nz=2)
    O.panel(0, e, 0.665, 0.965, -0.006, 0.10, "M_GB_Red", nz=2)
    O.panel(O.mid - 0.98, O.mid + 0.98, 0.955, 0.972, 0.004, 0.2, "M_GB_Black")
    for sy in (-1, 1):
        s = O.mid + sy * 0.90
        O.panel(s - 0.19, s + 0.19, 0.69, 0.90, 0.006, 0.05, "M_GB_Black")
        for d in (-0.085, 0.085):
            p = O.at(s + d, 0.795, 0.0)
            lathe([(0.066, -0.02), (0.066, 0.012), (0.05, 0.022), (0.02, 0.026)], "M_Fire_LensHead", T(p.x, p.y, p.z) @ R(90, "Y"), 24)
        O.panel(s + sy * 0.22 - 0.05, s + sy * 0.22 + 0.05, 0.72, 0.87, 0.012, 0.03, "M_Fire_LensAmber")
        O.panel(s - 0.10, s + 0.10, 0.42, 0.50, 0.012, 0.03, "M_Fire_LensHead")
        # the towing eye in its opening
        O.panel(O.mid + sy * 0.43 - 0.11, O.mid + sy * 0.43 + 0.11, 0.415, 0.625, 0.002, 0.01, "M_GB_Rubber")
        g = [Vector((4.165 + 0.055 * math.cos(a), sy * 0.43, 0.52 + 0.055 * math.sin(a))) for a in [TAU * k / 20 for k in range(21)]]
        tube(g, 0.015, "M_GB_Steel", 10)
        box((4.10, sy * 0.43, 0.52), (0.05, 0.06, 0.13), "M_GB_Steel", 0.008)
        box((3.52, sy * 1.225, 0.47), (0.26, 0.06, 0.03), "M_GB_Alu", 0.004)                      # steps
        box((3.52, sy * 1.225, 0.75), (0.26, 0.06, 0.03), "M_GB_Alu", 0.004)
    box((4.128, 0, 0.51), (0.012, 0.52, 0.115), "M_GB_White", 0.003)
    text("GR12 FRS", 0.088, "M_GB_Black", T(4.136, 0, 0.51) @ FRONT)


def shutter(x0, x1, z0, z1, side, y, up=False):
    """A roller shutter: slats, a frame round it and the lift bar. up: only the frame, the locker stands open."""
    n = 0 if up else int((z1 - z0) / 0.045)
    prof = []
    for k in range(n):
        z = z0 + (z1 - z0) * k / n
        h = (z1 - z0) / n
        prof += [(0.0, z), (0.006, z + h * 0.15), (0.009, z + h * 0.45), (0.007, z + h * 0.8), (0.0, z + h * 0.93)]
    a = [bm.verts.new((x0, side * (y + d), z)) for d, z in prof]
    b = [bm.verts.new((x1, side * (y + d), z)) for d, z in prof]
    for k in range(len(prof) - 1):
        f = (a[k], b[k], b[k + 1], a[k + 1])
        tag([bm.faces.new(f if side < 0 else f[::-1])], "M_GB_Alu", False)
    for x in (x0 - 0.018, x1 + 0.018):
        box((x, side * (y + 0.008), (z0 + z1) / 2), (0.036, 0.034, z1 - z0 + 0.05), "M_GB_Alu", 0.004)
    box(((x0 + x1) / 2, side * (y + 0.010), z1 + 0.03), (x1 - x0 + 0.07, 0.04, 0.06), "M_GB_Alu", 0.004)
    if up:
        box(((x0 + x1) / 2, side * (y + 0.004), z0 - 0.012), (x1 - x0 + 0.07, 0.04, 0.026), "M_GB_Alu", 0.004)
        return
    box(((x0 + x1) / 2, side * (y + 0.014), z0 + 0.03), (x1 - x0, 0.03, 0.05), "M_GB_Alu", 0.006)
    tube([((x0 + x1) / 2 - 0.3, side * (y + 0.05), z0 + 0.05), ((x0 + x1) / 2 + 0.3, side * (y + 0.05), z0 + 0.05)], 0.011, "M_GB_Black", 8)


def body():
    ax0, ax1, az = RA - 0.62, RA + 0.62, 1.16
    top = (BX0 + BX1) / 2
    hollow((top, 0, (az + BZ1) / 2), (BX1 - BX0, 2 * BW - 0.05, BZ1 - az), "M_GB_Red", 0.02, (OPEN_BACK, OPEN_SIDE))
    hollow(((ax1 + BX1) / 2, 0, (BZ0 + az) / 2 + 0.01), (BX1 - ax1, 2 * BW - 0.05, az - BZ0 + 0.03), "M_GB_Red", 0.015, (OPEN_SIDE,))
    hollow(((ax0 + BX0) / 2, 0, (BZ0 + az) / 2 + 0.01), (ax0 - BX0, 2 * BW - 0.05, az - BZ0 + 0.03), "M_GB_Red", 0.015, (OPEN_BACK,))
    box((RA, 0, 0.75), (1.3, 1.5, 0.8), "M_GB_Black", 0)                                         # between the wheels
    y = BW - 0.0235                                                                              # the slats' grooves stay proud of the red side behind them
    for side in (-1, 1):
        for x0, x1, z0 in ((0.12, 1.02, 0.62), (-0.93, 0.03, 0.62), (-2.25, -1.05, 1.24), (-3.88, -2.36, 0.62)):
            shutter(x0, x1, z0, 2.24, side, y, side > 0 and x0 == OPEN_SIDE[0][0])
        gap = (OPEN_SIDE[0][0] - 0.036, OPEN_SIDE[1][0] + 0.036) if side > 0 else (9.0, 9.0)       # no stripes across the open locker

        def runs(a, b):
            return [(p, q) for p, q in ((a, min(b, gap[0])), (max(a, gap[1]), b)) if q - p > 0.004]
        k = 0
        x = BX1
        while x > BX0 + 0.05:
            x0 = max(BX0, x - 0.47)
            for p, q in runs(x0, x):
                box(((p + q) / 2, side * (BW + 0.0), 1.43), (q - p, 0.036, 0.25), "M_GB_RedReflect" if k % 2 else "M_GB_Yellow", 0)
            x, k = x0, k + 1
        for z in (1.302, 1.558):
            for p, q in runs(BX0, BX1):
                box(((p + q) / 2, side * (BW + 0.001), z), (q - p, 0.037, 0.012), "M_GB_White", 0)
        M = LEFT if side > 0 else RIGHT
        text("GRAYBRIDGE FIRE & RESCUE SERVICE", 0.115, "M_GB_White", T(-1.45, side * (BW - 0.022), 2.385) @ M)
        # the wheel arch, its lip, the marker lamps, the kerb rail, the scene lamps
        n = 14
        for i in range(n):
            a = math.radians(4 + 172 * (i + 0.5) / n)
            box((RA + 0.60 * math.cos(a), side * 1.08, WZ + 0.02 + 0.60 * math.sin(a)), (0.02, 0.36, 0.14), "M_GB_Black", 0.0, M=None if False else T(RA + 0.60 * math.cos(a), side * 1.08, WZ + 0.02 + 0.60 * math.sin(a)) @ R(-math.degrees(a), "Y") @ T(-(RA + 0.60 * math.cos(a)), -side * 1.08, -(WZ + 0.02 + 0.60 * math.sin(a))))
        for x in (-3.7, -2.6, -0.45, 0.6):
            box((x, side * (BW - 0.018), 0.565), (0.10, 0.03, 0.035), "M_Fire_LensMarker", 0.006)
        for x in (-3.4, -0.4):
            box((x, side * (BW - 0.02), 2.47), (0.42, 0.10, 0.07), "M_Fire_LensScene", 0.01)
        box((0.65, side * (BW + 0.0), 2.44), (0.20, 0.05, 0.075), "M_Fire_LensBlue", 0.012)
        box((-3.80, side * (BW + 0.0), 2.44), (0.20, 0.05, 0.075), "M_Fire_LensBlue", 0.012)
        box((0.5, side * 1.16, 0.43), (1.0, 0.16, 0.035), "M_GB_Alu", 0.005)                       # fold-down steps
        box((-3.1, side * 1.16, 0.43), (1.3, 0.16, 0.035), "M_GB_Alu", 0.005)
        for x in (1.14, 1.20):
            box((x, side * 1.10, 1.7), (0.05, 0.10, 1.7), "M_GB_Rubber", 0.01)                      # the gap behind the cab
    box((1.16, 0, 1.6), (0.10, 2.1, 1.5), "M_GB_Black", 0)


def back():
    x = BX0 - 0.004
    # chevrons: 45 degree bars of red and yellow, clipped to the two panels either side of the pump locker
    def clip(P, ax, v, keep):
        out = []
        for a, b in zip(P, P[1:] + P[:1]):
            ia, ib = (a[ax] - v) * keep >= 0, (b[ax] - v) * keep >= 0
            if ia:
                out.append(a)
            if ia != ib:
                t = (v - a[ax]) / (b[ax] - a[ax])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out
    for side in (-1, 1):
        for k in range(-3, 22):
            z = 0.2 + 0.15 * k
            P = [(0.0, z), (1.3, z - 1.3), (1.3, z - 1.15), (0.0, z + 0.15)]
            for a, v, s in ((0, 0.60, 1), (0, 1.215, -1), (1, 0.56, 1), (1, 2.26, -1)):
                P = clip(P, a, v, s) if P else P
            if len(P) > 2:
                poly([(x, side * a, b) for a, b in P], (-1, 0, 0), "M_GB_Yellow" if k % 2 else "M_GB_RedReflect")
        box((x - 0.02, side * 1.10, 0.78), (0.05, 0.13, 0.40), "M_GB_Black", 0.01)
        for z, m in ((0.90, "M_Fire_LensTail"), (0.78, "M_Fire_LensAmber"), (0.66, "M_Fire_LensReverse")):
            box((x - 0.046, side * 1.10, z), (0.014, 0.105, 0.10), m, 0.006)
        box((x - 0.02, side * 0.98, 2.40), (0.07, 0.34, 0.12), "M_Fire_LensBlue", 0.015, seg=2)
        tube([(x, side * 0.56, 0.75), (x - 0.06, side * 0.56, 0.80), (x - 0.06, side * 0.56, 2.05), (x, side * 0.56, 2.10)], 0.014, "M_GB_Yellow", 8)
    (_, y0, z0), (_, y1, z1) = OPEN_BACK                                                          # the pump locker stands open: its frame
    for y in (y0 - 0.018, y1 + 0.018):
        box((x - 0.004, y, (z0 + z1) / 2), (0.026, 0.036, z1 - z0 + 0.07), "M_GB_Alu", 0.004)
    for z in (z0 - 0.018, z1 + 0.018):
        box((x - 0.006, 0, z), (0.030, y1 - y0 + 0.07, 0.036), "M_GB_Alu", 0.004)
    text("FIRE", 0.13, "M_GB_White", T(x - 0.002, 0, 2.385) @ REAR)
    box((-4.05, 0, 0.47), (0.16, 2.3, 0.05), "M_GB_Alu", 0.006)
    box((-4.07, 0, 0.40), (0.12, 2.3, 0.09), "M_GB_Black", 0.01)
    box((-4.135, 0, 0.41), (0.008, 0.52, 0.10), "M_GB_Yellow", 0.002)
    text("GR12 FRS", 0.078, "M_GB_Black", T(-4.141, 0, 0.41) @ REAR)
    for y in (-0.43, 0.43):
        tube([Vector((-4.17 + 0.05 * math.cos(a), y, 0.36 + 0.05 * math.sin(a))) for a in [TAU * k / 16 for k in range(17)]], 0.013, "M_GB_Steel", 8)


def ladder(y, w, z, x0, x1, m="M_GB_Alu"):
    for s in (-1, 1):
        box(((x0 + x1) / 2, y + s * w / 2, z), (x1 - x0, 0.03, 0.075), m, 0.004)
    for k in range(int((x1 - x0) / 0.30)):
        x = x0 + 0.15 + 0.30 * k
        tube([(x, y - w / 2, z), (x, y + w / 2, z)], 0.015, m, 8)


def roof():
    box((-1.45, 0, BZ1 + 0.02), (4.9, 2.3, 0.03), "M_GB_Alu", 0.004)
    for side in (-1, 1):
        box((-1.45, side * 1.17, BZ1 + 0.09), (4.9, 0.03, 0.13), "M_GB_Red", 0.006)
    for x in (-3.55, -1.4, 0.7):                                                                 # the gantry
        for y in (-0.92, 0.02):
            box((x, y, 2.72), (0.05, 0.05, 0.40), "M_GB_Alu", 0.004)
        box((x, -0.45, 2.90), (0.06, 1.0, 0.05), "M_GB_Alu", 0.004)
    for k, (w, a, b) in enumerate(((0.62, -3.95, 1.55), (0.54, -3.80, 1.45), (0.46, -3.70, 1.35))):
        ladder(-0.52, w, 2.97 + 0.085 * k, a, b)
    for y in (-0.93, -0.11):
        tube([(-3.9, y, 3.0), (1.1, y, 3.0)], 0.028, "M_GB_RedReflect", 10)                        # the stabilising poles
    ladder(0.42, 0.40, 2.62, -3.6, -0.2)
    ladder(0.42, 0.34, 2.70, -3.6, -0.3)
    for k, y in enumerate((0.80, 0.98)):                                                          # hard suction hose
        tube([(-3.7, y, 2.63), (-0.5, y, 2.63)], 0.062, "M_GB_Rubber", 14)
        for x in (-3.72, -0.48):
            lathe([(0.072, -0.05), (0.072, 0.05)], "M_GB_Chrome", T(x, y, 2.63) @ R(90, "Y"), 14)
    box((0.35, 0.72, 2.70), (0.9, 0.6, 0.34), "M_GB_Alu", 0.012)                                  # the roof box
    for side in (-1, 1):
        box((-3.75, side * 0.98, 2.60), (0.16, 0.16, 0.13), "M_Fire_LensBlue", 0.03, seg=2)


def wheels():
    prof = [(0.28, -0.135), (0.40, -0.145), (0.462, -0.135), (0.485, -0.115), (0.49, -0.075), (0.49, -0.052), (0.478, -0.048), (0.478, -0.038), (0.49, -0.034),
            (0.49, 0.0), (0.49, 0.034), (0.478, 0.038), (0.478, 0.048), (0.49, 0.052), (0.49, 0.075), (0.485, 0.115), (0.462, 0.135), (0.40, 0.145), (0.28, 0.135)]
    for side in (-1, 1):
        for x, y, front in ((FA, 1.07, True), (RA, 1.07, False), (RA, 0.75, False)):
            M = T(x, side * y, WZ) @ R(-90 * side, "X")
            lathe(prof, "M_GB_Tyre", M, 44, caps=False)
            if y > 1.0:                                                                              # lugs on both shoulders, a raised ring and the size on the wall
                for k in range(52):
                    a = TAU * (k + (0.5 if side > 0 else 0.0)) / 52
                    for h in (-0.112, 0.112):
                        box((0.486, 0, h), (0.018, 0.034, 0.052), "M_GB_Tyre", 0.0, M=M @ R(math.degrees(a + (0.02 if h > 0 else -0.02)), "Z"))
                lathe([(0.352, 0.140), (0.355, 0.1465), (0.367, 0.1465), (0.370, 0.140)], "M_GB_Tyre", M, 44, caps=False)
                for a in (20, 200):
                    text("315/70 R22.5", 0.030, "M_GB_Tyre", M @ R(a, "Z") @ T(0, 0.408, 0.1445))
            lathe([(0.29, -0.13), (0.27, -0.13), (0.27, -0.06), (0.0, -0.06)], "M_GB_Black", M, 24, caps=False)
            if y > 1.0:
                if front:
                    lathe([(0.29, 0.10), (0.285, 0.13), (0.26, 0.135), (0.24, 0.09), (0.17, 0.10), (0.155, 0.13), (0.11, 0.135), (0.10, 0.17), (0.0, 0.175)], "M_GB_Steel", M, 36, caps=False)
                    rn, zn = 0.137, 0.125
                else:
                    lathe([(0.29, 0.10), (0.285, 0.13), (0.26, 0.135), (0.235, 0.0), (0.17, -0.03), (0.13, -0.03), (0.12, 0.06), (0.09, 0.09), (0.0, 0.092)], "M_GB_Steel", M, 36, caps=False)
                    rn, zn = 0.150, -0.03
                for k in range(10):
                    a = TAU * k / 10
                    lathe([(0.0145, 0.0), (0.0145, 0.03), (0.008, 0.045)], "M_GB_Yellow" if k % 5 == 0 else "M_GB_Steel", M @ T(rn * math.cos(a), rn * math.sin(a), zn), 6, smooth=False)
        n = 16                                                                                  # the front arch
        for i in range(n):
            a = math.radians(-8 + 196 * (i + 0.5) / n)
            c = (FA + 0.585 * math.cos(a), side * 1.06, WZ + 0.01 + 0.565 * math.sin(a))
            if c[2] > 0.45:
                box((0, 0, 0), (0.022, 0.38, 0.13), "M_GB_Black", 0.0, M=T(*c) @ R(-math.degrees(a), "Y"))
        box((1.68, side * 1.11, 0.74), (0.92, 0.24, 0.46), "M_GB_Red", 0.015)                      # the crew's steps
        for z in (0.56, 0.80):
            box((1.68, side * 1.235, z), (0.70, 0.02, 0.15), "M_GB_Black", 0.004)
            box((1.68, side * 1.20, z - 0.08), (0.70, 0.10, 0.02), "M_GB_Alu", 0.003)
    for y in (-0.43, 0.43):
        box((0.0, y, 0.72), (7.9, 0.08, 0.22), "M_GB_Black", 0.004)
    box((FA, 0, 0.5), (0.16, 1.9, 0.14), "M_GB_Black", 0.01)
    box((RA, 0, 0.49), (0.2, 1.6, 0.18), "M_GB_Black", 0.01)
    lathe([(0.02, -0.2), (0.19, -0.16), (0.21, 0.0), (0.19, 0.16), (0.02, 0.2)], "M_GB_Black", T(RA, 0, 0.49) @ R(90, "Y"), 20)
    box((3.2, 0, 0.82), (1.5, 0.8, 0.4), "M_GB_Black", 0.02)


def build():
    """The whole engine as one object, its faces still named by M_GB_* surface."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for fn in (cab, bumper, body, back, roof, wheels):
        fn()
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:                                                                            # box-mapped UVs, 1 m a tile
        n = f.normal
        k = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[k]
    me = bpy.data.meshes.new("SM_FireEngineGB")
    bm.to_mesh(me)
    for m in MATS:
        me.materials.append(bpy.data.materials.new(m))
    ob = bpy.data.objects.new("SM_FireEngineGB", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def collision():
    """Boxes that follow its shape: (centre, size) each."""
    cols = [((2.65, 0, 1.75), (2.85, 2.46, 2.1)), ((-1.45, 0, 1.55), (5.1, 2.5, 2.0)), ((3.75, 0, 0.66), (0.75, 2.48, 0.64)), ((-4.05, 0, 0.42), (0.2, 2.3, 0.16)), ((-1.3, -0.3, 2.85), (5.4, 1.4, 0.6))]
    return cols + [((x, s * y, 0.49), (0.9, 0.4, 0.98)) for x, y in ((FA, 1.07), (RA, 1.0)) for s in (-1, 1)]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ob = build()
    me = ob.data
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    if "--render" in args:
        render(args[args.index("--render") + 1])
    print("@@JSON@@" + json.dumps(dict(tris=sum(len(q.vertices) - 2 for q in me.polygons), size=[round(b_ - a_, 2) for a_, b_ in zip(lo, hi)], low=[round(v, 2) for v in lo], mats=MATS)))


def render(prefix):
    look = {"M_GB_Red": (0.35, 0.008, 0.006, 0.22, 0), "M_GB_RedReflect": (0.5, 0.012, 0.01, 0.35, 0), "M_GB_Yellow": (0.62, 0.68, 0.02, 0.35, 0), "M_GB_White": (0.75, 0.75, 0.73, 0.4, 0),
            "M_GB_Black": (0.012, 0.012, 0.013, 0.5, 0), "M_GB_Rubber": (0.01, 0.01, 0.01, 0.7, 0), "M_GB_Tyre": (0.012, 0.012, 0.012, 0.8, 0), "M_GB_Glass": (0.008, 0.012, 0.014, 0.03, 0),
            "M_GB_Alu": (0.55, 0.56, 0.57, 0.38, 1), "M_GB_Chrome": (0.75, 0.75, 0.75, 0.1, 1), "M_GB_Steel": (0.4, 0.4, 0.4, 0.45, 1), "M_Fire_LensBlue": (0.01, 0.05, 0.6, 0.08, 0),
            "M_Fire_LensHead": (0.8, 0.8, 0.8, 0.05, 0), "M_Fire_LensAmber": (0.7, 0.2, 0.01, 0.1, 0), "M_Fire_LensTail": (0.4, 0.01, 0.01, 0.1, 0)}
    for m in bpy.data.materials:
        c = look.get(m.name, (0.6, 0.6, 0.6, 0.3, 0))
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*c[:3], 1), c[3], c[4]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1100, 640
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.5, 0.55, 0.62, 1), 0.7
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    s.data.energy, s.data.angle = 3.0, 0.1
    s.rotation_euler = (math.radians(48), 0.1, math.radians(35))
    sc.collection.objects.link(s)
    g = bpy.data.meshes.new("g")
    g.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    sc.collection.objects.link(bpy.data.objects.new("g", g))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.lens = 38
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (p, t) in enumerate((((9.5, 6.2, 2.2), (0.6, 0, 1.4)), ((-9.0, -6.0, 2.6), (-0.6, 0, 1.35)), ((-0.2, -9.5, 1.8), (-0.1, 0, 1.5)), ((6.6, 1.3, 1.55), (3.6, -0.1, 1.3)),
                                ((-7.2, 1.5, 1.8), (-3.6, 0, 1.4)), ((1.6, 4.4, 1.8), (0.5, 1.0, 1.4)))):
        cam.location = p
        cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s_%d.png" % (prefix, i + 1)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
