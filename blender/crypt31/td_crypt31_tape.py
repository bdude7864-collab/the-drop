"""The tape measure of 3.5: he hooks it on one white line and reads it at the next. Runs inside Blender and needs nothing else:

  tools\\td model blender/crypt31/td_crypt31_tape.py        (then unreal/Python/td_ue_crypt31.py with TD_CRYPT31=Tape,Blade,SM_Crypt31_TapeCase,SM_Crypt31_TapeBlade)

SM_Crypt31_TapeBlade   3.2 m of steel blade along +x from its hook at the origin, 19 mm wide, print on +z, the wall behind it at -z. UV1.x is the
                       distance from the hook in metres: M_Crypt31_Blade shows as much of it as is out of the case.
SM_Crypt31_TapeCase    the case; the origin is the mouth where the blade goes in, it lies towards +x and stands up towards +z.
T_Crypt31_Tape_*       one sheet for both: sixteen rows of 20 cm on its left, the case on its right.
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from td_crypt31_core import OUT, fbm, png, step                         # noqa: E402

SIZE, MM, ROWS, ROW = 2048, 6.4, 16, 200.0                             # pixels, pixels per mm, rows of the blade and their length in mm
WIDE, SAG = 19.0, 2.0                                                  # the blade across, and how far its edges stand up
A, D, ROUND = 62.0, 34.0, 13.0                                         # the case: its sides, its depth, its corners
YELLOW, INK, RED = (0.640, 0.400, 0.030), (0.018, 0.017, 0.016), (0.400, 0.020, 0.014)
RUBBER, STEEL = (0.022, 0.022, 0.023), (0.50, 0.49, 0.47)
ring = lambda x, y, a, b: [(x + a * np.cos(q), y + b * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 21)]
SIX = [(.5, .95), (.25, .9), (.07, .6), (.04, .28), (.16, .04), (.36, 0), (.56, .14), (.56, .42), (.36, .58), (.14, .5), (.05, .3)]
GLYPHS = {"0": [ring(.3, .5, .27, .5)], "1": [[(.08, .76), (.34, 1), (.34, 0)]], "2": [[(.03, .72), (.08, .9), (.3, 1), (.52, .9), (.56, .72), (.48, .52), (.02, 0), (.58, 0)]],
          "3": [[(.04, .86), (.28, 1), (.52, .88), (.52, .66), (.3, .53), (.56, .42), (.58, .18), (.32, 0), (.03, .12)]], "4": [[(.44, 0), (.44, 1), (0, .3), (.6, .3)]],
          "5": [[(.54, 1), (.1, 1), (.06, .56), (.3, .64), (.55, .5), (.56, .2), (.32, 0), (.03, .1)]], "6": [SIX], "7": [[(.02, 1), (.58, 1), (.22, 0)]],
          "8": [ring(.3, .76, .22, .24), ring(.3, .27, .27, .27)], "9": [[(.6 - x, 1 - y) for x, y in SIX]],
          "m": [[(0, 0), (0, .62)], [(0, .48), (.14, .62), (.29, .5), (.29, 0)], [(.29, .48), (.43, .62), (.58, .5), (.58, 0)]], "f": [[(.46, .95), (.3, 1), (.2, .85), (.2, 0)], [(.02, .6), (.42, .6)]],
          "t": [[(.2, .9), (.2, .1), (.32, 0), (.44, .04)], [(.02, .62), (.42, .62)]], " ": []}


def write(M, text, x, y, high, thick, k=MM):
    """Strokes of a text into the picture M (0..1), its lower left corner at pixel (x, y), y down; high and thick in mm."""
    h, w = high * k, thick * k / 2
    for c in text:
        for line in GLYPHS[c]:
            q = np.array(line) * [h, -h] + [x, y]
            lo, hi = np.floor(q.min(0) - w - 2).astype(int), np.ceil(q.max(0) + w + 2).astype(int)
            lo = np.maximum(lo, 0)
            Y, X = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + 0.5
            best = np.full(X.shape, 1e9)
            for a, b in zip(q[:-1], q[1:]):
                d = b - a
                t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / max((d ** 2).sum(), 1e-9), 0, 1)
                best = np.minimum(best, np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]))
            s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
            M[s] = np.maximum(M[s], np.clip(w - best + 0.5, 0, 1))
        x += h * (0.86 if c != " " else 0.5)
    return x


def pictures():
    n = int(ROW * MM)
    C, R, S, O = np.zeros((SIZE, SIZE, 3)), np.full((SIZE, SIZE), 0.42), np.zeros((SIZE, SIZE)), np.ones((SIZE, SIZE))
    C[:] = YELLOW
    ink, red, flag = (np.zeros((SIZE, SIZE)) for _ in range(3))
    for r in range(ROWS):
        top, low = int(r * SIZE / ROWS) + 3, int(r * SIZE / ROWS) + 3 + int(WIDE * MM)
        for mm in range(int(ROW) + 1):
            at = r * int(ROW) + mm
            x = mm * MM
            long, thick = (WIDE, 0.22) if at % 10 == 0 else (4.4, 0.26) if at % 5 == 0 else (3.0, 0.20)
            a = np.clip(thick * MM / 2 + 0.5 - np.abs(np.arange(n) + 0.5 - x), 0, 1)
            for y0, y1 in ((low - int(long * MM), low), (top, top + int(min(long, 2.6) * MM))):
                ink[y0:y1, :n] = np.maximum(ink[y0:y1, :n], a)
        for cm in range(r * 20 + 1, r * 20 + 21):
            x, text = (cm - r * 20) * 10 * MM, str(cm)
            if cm % 100 == 0:
                x0 = int(x - 8.8 * MM)
                flag[top + int(3.6 * MM):low - int(5.4 * MM), x0:int(x - 0.4 * MM)] = 1
                cut = np.zeros((SIZE, SIZE))
                write(cut, "%dm" % (cm // 100), x0 + 0.6 * MM, low - 7.4 * MM, 5.0, 0.8)
                flag = np.where(cut > 0.5, 0, flag)
                continue
            tens = cm % 10 == 0
            high = 6.6 if tens else 4.6
            if cm >= 100:
                high *= 0.82
            wide = high * (0.86 * len(text) - 0.26)
            write(red if tens else ink, text, x - (wide + 1.0) * MM, low - 5.6 * MM, high, 1.05 if tens else 0.62)
    # ---- the case: one side at 11 px a mm on the right half, below it the band round it and the steel
    k, x0 = 11.0, 1330
    side = np.s_[0:int(A * k), x0:x0 + int(A * k)]
    Y, X = np.mgrid[0:int(A * k), 0:int(A * k)] + 0.5
    X, Z = X / k, A - Y / k                                             # mm on the side of the case
    q = np.maximum(np.abs(np.stack([X - A / 2, Z - A / 2])) - (A / 2 - ROUND), 0)
    rim = ROUND - np.hypot(q[0], q[1])                                 # from its outline inwards
    disc = np.hypot(X - A / 2, Z - A / 2)
    rubber = np.maximum(step(8.6, 8.2, rim), step(20.6, 21.0, disc) * step(15.0, 14.6, rim) * (np.abs(X - A / 2) + np.abs(Z - A / 2) > 38))
    C[side] = np.where(rubber[..., None] > 0.5, RUBBER, YELLOW)
    R[side] = np.where(rubber > 0.5, 0.78, 0.46)
    label = np.zeros((SIZE, SIZE))
    write(label, "5m", x0 + 18.5 * k, (A - 27.0) * k, 13.0, 2.5, k)
    write(label, "16ft", x0 + 21.0 * k, (A - 18.6) * k, 5.0, 0.9, k)
    band = np.s_[int(A * k) + 8:int(A * k) + 8 + int(D * k), x0:SIZE]   # across it the depth, along it whatever comes: rubber with a yellow middle
    d = (np.arange(int(D * k)) + 0.5) / k - D / 2
    C[band] = np.where((np.abs(d) < 8.0)[:, None, None], YELLOW, RUBBER)
    R[band] = np.where((np.abs(d) < 8.0)[:, None], 0.46, 0.78)
    iron = np.s_[1500:SIZE, x0:SIZE]
    C[iron], R[iron], S[iron] = STEEL, 0.36, 1.0
    for M, c in ((red, RED), (ink, INK), (flag, INK), (label, INK)):
        C = C * (1 - M[..., None]) + np.array(c) * M[..., None]
    # ---- what use has done to it: the print rubbed thin, grit, pale dust of the rock
    row, col = np.mgrid[0:SIZE:2, 0:SIZE:2]
    p = np.stack([col.ravel() / MM, row.ravel() / MM, 0.0 * row.ravel() + 3.3], 1)
    big = lambda a: np.repeat(np.repeat(a.reshape(SIZE // 2, SIZE // 2), 2, 0), 2, 1)
    n1, n2, n3 = big(fbm(p, 34, 1)), big(fbm(p, 7, 2)), big(fbm(p * [0.12, 1, 1], 0.8, 3, 3))
    dust = np.clip(step(0.05, 0.7, n1 + 0.45 * n2) * 0.34 + step(0.35, 0.8, n3) * 0.22, 0, 0.6)
    grime = np.clip(step(0.1, 0.8, n2 - 0.4 * n1) * 0.34, 0, 0.5) * (1 - S)
    C = C * (1 - grime[..., None]) + np.array([0.075, 0.058, 0.040]) * grime[..., None]
    C = C * (1 - dust[..., None]) + np.array([0.400, 0.370, 0.310]) * dust[..., None]
    worn = step(0.52, 0.72, n3 + 0.3 * n2) * (1 - S)
    worn[:, int(ROW * MM):] = 0                                        # only on the blade: bare steel through the paint
    C = C * (1 - 0.55 * worn[..., None]) + np.array(STEEL) * 0.55 * worn[..., None]
    R = np.clip(R + 0.30 * dust + 0.12 * grime + 0.04 * n2, 0.2, 0.95)
    srgb = np.where(C <= 0.0031308, 12.92 * C, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - 0.055)
    h = -0.06 * worn + 0.02 * n3 + 0.05 * np.maximum(ink, flag)
    gy, gx = np.gradient(h)
    N = np.stack([-gx * 2.0, gy * 2.0, np.ones_like(h)], -1)
    png(os.path.join(OUT, "T_Crypt31_Tape_BC.png"), srgb)
    png(os.path.join(OUT, "T_Crypt31_Tape_N.png"), N / np.linalg.norm(N, axis=-1, keepdims=True) * 0.5 + 0.5)
    png(os.path.join(OUT, "T_Crypt31_Tape_ORM.png"), np.stack([O, R, S * (1 - 0.8 * dust)], -1))


class Mesh:
    def __init__(self):
        self.V, self.T, self.W, self.U, self.M = [], [], [], [], []

    def quad(self, pts, uv, mat, far=None, out=None):
        """Four corners, their places on the sheet in pixels, and for the blade how far from the hook they are (m). Turned to look along out."""
        pts, uv = np.array(pts, float), np.array(uv, float)
        far = np.zeros(4) if far is None else np.array(far, float)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0]) + np.cross(pts[2] - pts[0], pts[3] - pts[0])
        o = [0, 1, 2, 3] if out is None or n @ np.array(out, float) >= 0 else [3, 2, 1, 0]
        i = len(self.V)
        self.V += list(pts[o] * 0.001)
        self.W += [(u / SIZE, 1 - v / SIZE) for u, v in uv[o]]
        self.U += list(far[o])
        self.T.append((i, i + 1, i + 2, i + 3))
        self.M.append(mat)

    def write(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.V], [], self.T)
        order = np.array(self.T).ravel()
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(self.W, np.float32)[order].ravel())
        me.uv_layers.new(name="Far").data.foreach_set("uv", np.stack([np.array(self.U)[order], 0 * order], 1).astype(np.float32).ravel())
        mats = list(dict.fromkeys(self.M))
        for m in mats:
            me.materials.append(bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", [mats.index(m) for m in self.M])
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.00002)
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.shade_smooth_by_angle(angle=np.radians(38))
        for m in ob.modifiers:
            bpy.ops.object.modifier_apply(modifier=m.name)
        path = os.path.join(OUT, name + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
        print("[TD tape] %s: %d faces, %s" % (name, len(me.polygons), mats))


def patch(x, y):
    return 1360 + x * 6.0, 1560 + y * 6.0                              # a place in the steel, mm


def plate(m, pts, lift, out):
    """A thin steel plate: its face, its back and its edges."""
    p, o = np.array(pts, float), np.array(out, float) / np.linalg.norm(out)
    uv = [patch(0, 0), patch(16, 0), patch(16, 16), patch(0, 16)]
    q = p - o * lift
    m.quad(p, uv, "Tape", out=o)
    m.quad(q, uv, "Tape", out=-o)
    c = p.mean(0)
    for i in range(4):
        j = (i + 1) % 4
        m.quad([p[i], p[j], q[j], q[i]], [patch(0, 0), patch(16, 0), patch(16, 1), patch(0, 1)], "Tape", out=(p[i] + p[j]) / 2 - c)


def blade():
    m = Mesh()
    ys = np.linspace(-WIDE / 2, WIDE / 2, 7)
    zs = 0.6 + SAG * (ys / (WIDE / 2)) ** 2
    for r in range(ROWS):
        low = int(r * SIZE / ROWS) + 3 + int(WIDE * MM)
        for a in np.linspace(0, ROW, 5)[:-1]:
            b = a + ROW / 4
            for i in range(6):
                x0, x1 = r * ROW + a, r * ROW + b
                m.quad([(x0, ys[i], zs[i]), (x1, ys[i], zs[i]), (x1, ys[i + 1], zs[i + 1]), (x0, ys[i + 1], zs[i + 1])],
                       [(a * MM, low - (ys[i] + WIDE / 2) * MM), (b * MM, low - (ys[i] + WIDE / 2) * MM), (b * MM, low - (ys[i + 1] + WIDE / 2) * MM), (a * MM, low - (ys[i + 1] + WIDE / 2) * MM)],
                       "Blade", [x0 / 1000, x1 / 1000, x1 / 1000, x0 / 1000], (0, 0, 1))
    plate(m, [(-0.4, -8, 2.6), (17, -8, 2.6), (17, 8, 2.6), (-0.4, 8, 2.6)], 0.9, (0, 0, 1))
    plate(m, [(-1.3, -8, 2.6), (-1.3, 8, 2.6), (-1.3, 8, -9.0), (-1.3, -8, -9.0)], 0.9, (-1, 0, 0))
    for x, y in ((5, 0), (12, -3.5), (12, 3.5)):                         # its rivets
        t = np.linspace(0, 2 * np.pi, 9)
        for a, b in zip(t[:-1], t[1:]):
            c, d = (x + 1.6 * np.cos(a), y + 1.6 * np.sin(a)), (x + 1.6 * np.cos(b), y + 1.6 * np.sin(b))
            m.quad([(*c, 2.6), (*d, 2.6), (x + (d[0] - x) * .55, y + (d[1] - y) * .55, 3.3), (x + (c[0] - x) * .55, y + (c[1] - y) * .55, 3.3)], [patch(2, 2), patch(3, 2), patch(3, 3), patch(2, 3)], "Tape", out=(np.cos(a), np.sin(a), 1))
            m.quad([(x + (c[0] - x) * .55, y + (c[1] - y) * .55, 3.3), (x + (d[0] - x) * .55, y + (d[1] - y) * .55, 3.3), (x, y, 3.5), (x, y, 3.5001)], [patch(4, 4), patch(5, 4), patch(5, 5), patch(4, 5)], "Tape", out=(0, 0, 1))
    m.write("SM_Crypt31_TapeBlade")


def case():
    m, k, x0 = Mesh(), 11.0, 1330
    low = -4.0                                                         # the blade goes in four millimetres above the case's sole
    t = np.linspace(0, 0.5 * np.pi, 8)
    out = []
    for cx, cz, a in ((A - ROUND, A - ROUND, 0), (ROUND, A - ROUND, .5 * np.pi), (4.0, 4.0, np.pi), (A - ROUND, ROUND, 1.5 * np.pi)):
        r = 4.0 if cx == 4.0 else ROUND                                 # the corner with the mouth is nearly square
        out += [(cx + r * np.cos(a + q), cz + r * np.sin(a + q)) for q in t]
    out = np.array(out)
    c = np.array([A / 2, A / 2])
    face = c + (out - c) * (1 - 2.6 / 31.0)                            # its edges are taken off
    n = len(out)
    y1 = int(A * k) + 8
    run = 0.0
    for i in range(n):
        j = (i + 1) % n
        L = float(np.hypot(*(out[j] - out[i])))
        o = (out[i] + out[j]) / 2 - c
        for s in (-1, 1):
            f0, f1 = face[i], face[j]
            px = lambda q: (x0 + q[0] * k, (A - q[1]) * k)
            m.quad([(c[0], s * D / 2, c[1] + low), (f0[0], s * D / 2, f0[1] + low), (f1[0], s * D / 2, f1[1] + low), (c[0], s * D / 2 + 1e-4 * s, c[1] + low)], [px(c), px(f0), px(f1), px(c)], "Tape", out=(0, s, 0))
            m.quad([(f0[0], s * D / 2, f0[1] + low), (f1[0], s * D / 2, f1[1] + low), (out[j][0], s * (D / 2 - 2.6), out[j][1] + low), (out[i][0], s * (D / 2 - 2.6), out[i][1] + low)],
                   [px(f0), px(f1), px(out[j]), px(out[i])], "Tape", out=(o[0], s * 20, o[1]))
        u0 = x0 + 6 + (run * k) % 290
        v = lambda y: y1 + (y + D / 2) * k
        for ya, yb in ((-(D / 2 - 2.6), 0), (0, D / 2 - 2.6)):
            m.quad([(out[i][0], ya, out[i][1] + low), (out[j][0], ya, out[j][1] + low), (out[j][0], yb, out[j][1] + low), (out[i][0], yb, out[i][1] + low)], [(u0, v(ya)), (u0 + L * k, v(ya)), (u0 + L * k, v(yb)), (u0, v(yb))], "Tape", out=(o[0], 0, o[1]))
        run += L
    # the lock on top of the mouth, and the clip for the belt
    dark = lambda u, w: (x0 + 8 + u * 4, y1 + 12 + w * 4)
    b0, b1 = np.array([-3.0, -6.5, 22.0]), np.array([4.5, 6.5, 39.0])
    for ax in range(3):
        for s in (0, 1):
            o = np.zeros(3)
            o[ax] = 2 * s - 1
            a, b = [q for q in range(3) if q != ax]
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                w = np.zeros(3)
                w[ax], w[a], w[b] = (b0, b1)[s][ax], (b0, b1)[i][a], (b0, b1)[j][b]
                q.append(w)
            m.quad(q, [dark(0, 0), dark(8, 0), dark(8, 8), dark(0, 8)], "Tape", out=o)
    y = -D / 2
    plate(m, [(24, y - 3.4, 50), (40, y - 3.4, 50), (40, y - 2.6, 9), (24, y - 2.6, 9)], 0.9, (0, -1, 0))
    plate(m, [(24, y - 0.1, 51), (40, y - 0.1, 51), (40, y - 3.4, 50), (24, y - 3.4, 50)], 0.9, (0, 0, 1))
    m.write("SM_Crypt31_TapeCase")


pictures()
blade()
case()
