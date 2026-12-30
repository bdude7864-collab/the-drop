# ==========================================================================
#  THE DROP  -  what the first hour of a rope rescue spreads over the ground, mission 1.2 "The Edge" (Blender 5.3)
#  The third family of the fire service's kit, beside td_fire_kit.py and td_fire_stretcher.py, with the same builder, the
#  same ageing and the same bake:
#    SM_Rescue_KitSheet     a salvage sheet on the grass, the rope team's hardware laid out on it in rows, kind by kind, so
#                           that anybody can see what is there and what has gone to the edge (one row has a gap)
#    SM_Rescue_AnchorKit    two slings, four karabiners, a rigging plate and two short ropes on their opened roll: what the
#                           player takes from the command table
#    SM_Rescue_ToolDump     a second sheet with the cutting and spreading tools: spreader, cutter, ram, spare batteries, a
#                           forcible entry bar, a sledge hammer, bolt cutters, wedges
#    SM_Rescue_Generator    a frame generator, SM_Rescue_CableReel its cable drum
#    SM_Rescue_Standpipe    a hydrant standing open: standpipe, key and bar, the iron lid beside its box
#    SM_Rescue_Coupling     two hose ends closed, along X; SM_Rescue_Branch the nozzle at the end of the covering jet
#    SM_Rescue_TraumaBag    the first aid rucksack
#    SM_Rescue_PoliceSign   the folding board, POLICE / ROAD CLOSED, with its sandbag
#    SM_Rescue_LightBar     a police car's blue light bar; SM_Rescue_LightBar_Amber the crew van's
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- site        bakes and exports it
#      blender -b --factory-startup -P blender/td_fire_site.py                counts triangles only
#
#  Metres, origin on the ground. One texture set, Site.
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
import td_fire_kit as Q  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, frame, front, move, np, rear, rrect, side, top, turn  # noqa: E402

# surfaces this family adds to td_fire_bake.S: colour (linear), roughness, metallic, kind, film, dust, edge
SURF = {
    "SheetBlue": ((0.040, 0.082, 0.150), 0.46, 0.0, "tarp", 0.55, 0.55, 0.5),
    "SheetGreen": ((0.050, 0.078, 0.052), 0.50, 0.0, "tarp", 0.60, 0.55, 0.5),
    "Brass": ((0.60, 0.42, 0.17), 0.34, 1.0, "metal", 0.5, 0.3, 0.4),
    "InkSheet": ((0.62, 0.62, 0.58), 0.55, 0.0, "flat", 0.55, 0.30, 0.0),
    "IronCast": ((0.060, 0.054, 0.048), 0.62, 0.0, "blackworn", 1.0, 0.35, 0.9),
    "PitDark": ((0.010, 0.010, 0.010), 0.25, 0.0, "flat", 0.0, 0.0, 0.0),
    "CableOrange": ((0.60, 0.150, 0.018), 0.50, 0.0, "rubber", 0.45, 0.30, 0.0),
    "GenRed": ((0.36, 0.016, 0.014), 0.36, 0.0, "blackworn", 0.55, 0.35, 0.9),
    "SocketBlue": ((0.020, 0.095, 0.42), 0.40, 0.0, "plastic", 0.35, 0.25, 0.5),
    "SignBlue": ((0.010, 0.060, 0.300), 0.32, 0.0, "plastic", 0.45, 0.10, 0.6),
    "SignRed": ((0.46, 0.010, 0.012), 0.32, 0.0, "plastic", 0.45, 0.10, 0.6),
    "Hessian": ((0.300, 0.235, 0.150), 0.92, 0.0, "cloth", 0.60, 0.45, 0.3),
    "BagGreen": ((0.012, 0.150, 0.070), 0.72, 0.0, "cloth", 0.25, 0.40, 0.6),
    "WebGrey": ((0.110, 0.115, 0.120), 0.80, 0.0, "cloth", 0.25, 0.35, 0.4),
    "RopeKern": ((0.60, 0.585, 0.53), 0.82, 0.0, "rope", 0.25, 0.3, 0.2),
    "ToolGrey": ((0.105, 0.110, 0.118), 0.40, 0.0, "blackworn", 0.40, 0.30, 0.9),
    "BladeSteel": ((0.300, 0.295, 0.285), 0.33, 1.0, "metal", 0.55, 0.25, 1.0),
}
SET = "Site"


def noise(x, y, seed):
    """Smooth value noise, -1..1 (one octave)."""
    def h(i, j):
        v = math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return 2.0 * (v - math.floor(v)) - 1.0
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


# ------------------------------------------------------------------ a coated sheet on the ground
class Sheet:
    """A salvage sheet w by d, folded for years to a pack of fold cells: the creases stand up or lie down in turn, wrinkles run where
    it was dragged straight, its edges curl, one corner has blown over. flat: discs (x, y, r) that something presses down."""

    def __init__(self, w, d, seed, fold=0.62, flat=(), corner=(1, 1), over=0.34):
        self.w, self.d, self.seed, self.fold, self.flat, self.corner, self.over = w, d, seed, fold, list(flat), corner, over
        rg = random.Random(seed)
        self.lines = []
        for _ in range(13):
            a = rg.gauss(0.5, 0.45) if rg.random() < 0.6 else rg.uniform(0, PI)
            self.lines.append((rg.uniform(-w / 2, w / 2), rg.uniform(-d / 2, d / 2), a, rg.uniform(0.25, 0.80), rg.uniform(0.008, 0.019), rg.uniform(0.012, 0.026)))

    def h(self, x, y):
        s = self.seed
        z = 0.0045 + 0.0035 * noise(x * 3.1, y * 3.1, s) + 0.0022 * noise(x * 8.3, y * 8.3, s + 1)
        for k, (v, u) in enumerate(((x, y), (y, x))):
            i = round(v / self.fold)
            e = v - i * self.fold + 0.006 * noise(u * 2.0, i, s + 5)
            sg = 1.0 if (i + k) % 2 else -0.35
            z += sg * 0.0115 * math.exp(-(e / 0.012) ** 2) * (0.65 + 0.35 * noise(u * 3.0, i + 9 * k, s + 3))
            z += 0.0040 * math.exp(-(e / 0.055) ** 2) * (sg > 0)
        for (cx, cy, a, l, h, r) in self.lines:
            dx, dy = x - cx, y - cy
            t, n = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
            n += 0.020 * math.sin(t * 7.0 + cx * 9)
            z += h * math.exp(-(n / r) ** 2) * max(0.0, 1 - (t / l) ** 2)
        ex = min(self.w / 2 - abs(x), self.d / 2 - abs(y))
        z += 0.020 * max(0.0, 1.0 - ex / 0.075) ** 2 * max(0.0, 0.25 + noise(x * 2.7, y * 2.7, s + 7))
        for (cx, cy, r) in self.flat:
            q = math.hypot(x - cx, y - cy) / r
            if q < 1.6:
                k = min(1.0, max(0.0, (q - 0.9) / 0.7))
                z = z * (0.30 + 0.70 * k) + 0.0012 * (1 - k)
        return max(z, 0.0015)

    def build(self, K, mat, step=0.028):
        nx, ny = int(self.w / step), int(self.d / step)
        c = self.corner
        # the corner lies folded back along a diagonal: points beyond the diagonal are mirrored over it and lie on the sheet
        kx, ky = c[0] * self.w / 2, c[1] * self.d / 2
        def place(x, y):
            t = (self.over - (abs(kx - x) + abs(ky - y))) / math.sqrt(2.0)      # how far beyond the fold line
            if t <= 0:
                return Vector((x, y, self.h(x, y)))
            q = t * math.sqrt(2.0)
            fx, fy = x - c[0] * q, y - c[1] * q                                  # mirrored over the fold
            bend = min(1.0, t / 0.05)
            return Vector((fx, fy, self.h(fx, fy) + 0.004 + 0.020 * math.sin(min(1.0, t / 0.10) * PI) * (1 - 0.6 * bend) + 0.010 * bend))
        P = [[place(-self.w / 2 + self.w * i / nx, -self.d / 2 + self.d * j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
        vs, fs = [p for r in P for p in r], []
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                fs.append((a, a + 1, a + nx + 2, a + nx + 1))
        K.add(vs, fs, mat)
        n = len(vs)                                                              # the underside, a thickness lower, and the hem
        K.add([p - Z * 0.0014 for p in vs], [f[::-1] for f in fs], mat)
        rim = [j for j in range(nx + 1)] + [k * (nx + 1) + nx for k in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [k * (nx + 1) for k in range(ny - 1, 0, -1)]
        hem = [vs[i] - Z * 0.0007 for i in rim]
        K.tube(mat, hem[::2], 0.0030, 5, closed=True)
        for sx in (-1, 0, 1):                                                    # eyelets along the hem
            for sy in (-1, 1):
                if (sx, sy) != c:
                    p = place(sx * (self.w / 2 - 0.035), sy * (self.d / 2 - 0.035))
                    K.lathe("Brass", p, Z, [(0.0065, 0.0006), (0.0085, 0.0022), (0.0115, 0.0018), (0.0130, 0.0003)], 14)
                    K.lathe("PitDark", p, Z, [(0.0068, 0.0007), (0, 0.0007)], 10)
        return n

    def on(self, x, y, step=0.028):
        """The height of the built sheet at a point: between the grid's corners, as its two triangles run."""
        nx, ny = int(self.w / step), int(self.d / step)
        u, v = (x + self.w / 2) / self.w * nx, (y + self.d / 2) / self.d * ny
        i, j = min(nx - 1, max(0, int(u))), min(ny - 1, max(0, int(v)))
        f, g = u - i, v - j
        z = lambda a, b: self.h(-self.w / 2 + self.w * a / nx, -self.d / 2 + self.d * b / ny)
        return (z(i, j) * (1 - f) + z(i + 1, j) * f) * (1 - g) + (z(i, j + 1) * (1 - f) + z(i + 1, j + 1) * f) * g

    def stencil(self, K, s, x, y, a, height, mat="InkSheet"):
        """Letters sprayed through a stencil: cut small, so that they follow every wrinkle."""
        T = Kit()
        T.text(mat, s, height, z=0.0, edge=False, res=2, space=1.15, font="Anton-Regular.ttf")
        M = move(x, y, 0) @ turn(a)
        todo = [[M @ Vector(T.v[i]) for i in f] for f in T.f]
        todo = [[f[0], f[k], f[k + 1]] for f in todo for k in range(1, len(f) - 1)]
        vs, fs = [], []
        while todo:
            t = todo.pop()
            e = [(t[(i + 1) % 3] - t[i]).length for i in range(3)]
            k = e.index(max(e))
            if e[k] > 0.016:
                m = (t[k] + t[(k + 1) % 3]) / 2
                todo += [[t[k], m, t[(k + 2) % 3]], [m, t[(k + 1) % 3], t[(k + 2) % 3]]]
                continue
            fs.append((len(vs), len(vs) + 1, len(vs) + 2))
            vs += [Vector((p.x, p.y, self.on(p.x, p.y) + 0.0012)) for p in t]
        K.add(vs, fs, mat)


# ------------------------------------------------------------------ the rope team's hardware
def krab(K, M, mat="Alu", s=1.0, sleeve="SteelGrey"):
    """A screwgate karabiner lying in the frame's xy plane, 112 mm long: an offset D of 11 mm bar, its gate with the knurled sleeve."""
    with K.at(M, Matrix.Scale(s, 4)):
        P = [(-0.030, 0.040, 0), (-0.020, 0.054, 0), (0.012, 0.054, 0), (0.031, 0.036, 0), (0.026, -0.030, 0), (0.010, -0.053, 0), (-0.014, -0.053, 0), (-0.028, -0.040, 0)]
        K.tube(mat, fillet(P, 0.012, 4), 0.0056, 8)
        K.cyl(mat, (-0.0298, 0.0415, 0), (-0.0282, -0.0415, 0), 0.0046, 8)
        K.lathe(sleeve, (-0.0292, 0.004, 0), (0.016, -1, 0), [(0.0052, 0), (0.0074, 0.0008), (0.0076, 0.004), (0.0070, 0.0055), (0.0076, 0.007), (0.0070, 0.0085), (0.0076, 0.010), (0.0070, 0.0115), (0.0076, 0.013), (0.0074, 0.026), (0.0052, 0.027)], 12)
        for y in (0.0400, -0.0405):
            K.cyl("Steel", (-0.0296, y, -0.0062), (-0.0296, y, 0.0062), 0.0020, 6)


def pulley(K, M, mat="AluBlue"):
    """A rescue pulley on its side: two cheeks, the sheave between them, the axle's nuts, the hole for the karabiner."""
    with K.at(M):
        loop = V.P2([(-0.036, -0.036), (0.036, -0.036), (0.034, 0.030), (0.018, 0.070), (-0.018, 0.070), (-0.034, 0.030)], 0.020, 5)
        for z in (0.0065, 0.0375):
            with K.at(move(0, 0, z)):
                V.slab(K, mat, loop, [circle(0, 0.050, 0.0105, 16)], 0.0042, 0.0010)
        K.lathe("SteelBright", (0, -0.004, 0.009), Z, [(0, 0), (0.028, 0.0), (0.0295, 0.0015), (0.0225, 0.0130), (0.0295, 0.0245), (0.028, 0.026), (0, 0.026)], 26)
        for z, d in ((0.0390, 1), (0.0050, -1)):
            K.bolt("Steel", (0, -0.004, z), (0, 0, d), 0.0095, 0.0055)


def plate(K, M, holes=6, mat="AluRed"):
    """A rigging plate: a rounded triangle of 10 mm alloy with a row of holes and the big one for the load."""
    with K.at(M, move(0, 0, 0.0056)):
        loop = V.P2([(-0.082, 0.040), (0.082, 0.040), (0.052, -0.030), (0.020, -0.062), (-0.020, -0.062), (-0.052, -0.030)], 0.020, 5)
        hs = [circle(-0.058 + 0.029 * i, 0.0195 + 0.0007 * (i % 2) + 0.00013 * i, 0.0088, 16, a0=0.11 + 0.17 * i) for i in range(5)] + [circle(-0.0235, -0.0117, 0.0090, 16, a0=0.31), circle(0.0239, -0.0123, 0.0090, 16, a0=0.07), circle(0.0003, -0.0393, 0.0100, 16, a0=0.23)]
        V.slab(K, mat, loop, hs[:holes + 2], 0.0100, 0.0014)


def descender(K, M, mat="AluBlue"):
    """A bobbin descender with its long handle."""
    with K.at(M):
        V.slab(K, mat, V.P2([(-0.030, -0.105), (0.028, -0.105), (0.034, 0.0), (0.030, 0.095), (-0.018, 0.105), (-0.034, 0.02)], 0.018, 4), [circle(0, -0.088, 0.0105, 14), circle(0.0, 0.082, 0.008, 12)], 0.006, 0.0012)
        for y, r, m in ((-0.030, 0.021, "SteelBright"), (0.032, 0.024, "Steel")):
            K.lathe(m, (0, y, 0.003), Z, [(r, 0), (r * 0.80, 0.010), (r * 0.80, 0.014), (r, 0.024), (r * 0.6, 0.026), (0, 0.026)], 20)
        K.tube("PlasticBlack", [(0.010, 0.030, 0.026), (0.045, 0.012, 0.026), (0.070, -0.050, 0.022), (0.068, -0.120, 0.020)], 0.0085, 8, bend=0.02, sy=0.8)


def ascender(K, M, mat="AluRed"):
    """A handled ascender: the cast frame round the hand, the toothed cam and its trigger."""
    with K.at(M):
        K.tube(mat, [(-0.012, -0.085, 0), (0.046, -0.080, 0), (0.052, 0.018, 0), (0.030, 0.060, 0), (0.026, 0.095, 0), (-0.016, 0.098, 0), (-0.020, 0.052, 0)], 0.0072, 8, bend=0.016, sy=0.62)
        K.box("PlasticBlack", (0.038, -0.070, -0.012), (0.064, 0.008, 0.012), 0.008)
        V.slab(K, mat, V.P2([(-0.024, 0.030), (0.030, 0.034), (0.028, 0.098), (-0.022, 0.100)], 0.010, 3), [circle(0.012, 0.086, 0.006, 10)], 0.0045, 0.0008)
        K.box("Steel", (-0.014, 0.046, 0.002), (0.014, 0.074, 0.013), 0.003)
        K.box("BladeSteel", (-0.020, 0.030, 0.003), (-0.004, 0.052, 0.012), 0.003)


def hank(K, M, mat, l=0.30, n=7, seed=0, tag=None):
    """A 25 mm webbing sling shaken into a hank: its turns side by side, standing on their edges and leaning, bound round the middle with
    a few turns of its own end."""
    rg = random.Random(seed)
    w = 0.0125
    with K.at(M):
        for i in range(n):
            a, b = l / 2 * rg.uniform(0.86, 1.02), 0.0045 + 0.0037 * i
            yo, lean = rg.uniform(-0.002, 0.002), rg.uniform(-0.30, 0.30)
            P = []
            for k in range(30):
                t = TAU * k / 30
                c, q = math.cos(t), math.sin(t)
                P.append(Vector((a * math.copysign(abs(c) ** 0.55, c), yo + (b + 0.011 * abs(c) ** 3) * math.copysign(abs(q) ** 0.8, q) + 0.0022 * math.sin(3 * t + i * 1.3), w + 0.0015 + 0.0022 * math.sin(2 * t + i))))
            K.sweep(mat, P, [(-w, -0.0010), (w, -0.0010), (w, 0.0010), (-w, 0.0010)], closed=True, up=(0.0, lean, 1.0))
        by, bz = 0.0045 + 0.0037 * n + 0.004, 2 * w + 0.0035
        for k in range(4):                                                    # the binding
            x = -0.030 + 0.0165 * k + rg.uniform(-0.002, 0.002)
            r_ = 1.0 + 0.05 * (k % 2)
            P = [Vector((x + 0.004 * math.sin(t), by * r_ * math.copysign(abs(math.cos(t)) ** 0.7, math.cos(t)), bz * 0.5 + bz * 0.5 * r_ * math.copysign(abs(math.sin(t)) ** 0.7, math.sin(t)))) for t in [TAU * q / 24 for q in range(24)]]
            K.sweep(mat, P, [(-0.0110, -0.0010), (0.0110, -0.0010), (0.0110, 0.0010), (-0.0110, 0.0010)], closed=True, up=(1, 0, 0))
        K.sweep(mat, [Vector(p) for p in ((0.022, by * 0.4, bz + 0.001), (0.050, by * 0.75, bz + 0.002), (0.085, by * 1.25, bz * 0.6), (0.105, by * 1.7, 0.004), (0.150, by * 1.9, 0.002))], [(-0.0110, -0.0010), (0.0110, -0.0010), (0.0110, 0.0010), (-0.0110, 0.0010)], up=(0.3, 1.0, 0.0))
        if tag:                                                                # its tag: number and the year it was last tested
            K.box(tag, (0.112, by * 1.9 - 0.0095, 0.0035), (0.148, by * 1.9 + 0.0095, 0.0044), 0.0003)


def coil(K, M, mat, R=0.13, turns=9, r=0.0055, seed=0, wrap=True, tracer=None):
    """A rope coiled in the hand and finished with a few turns round it, laid down flat."""
    rg = random.Random(seed)
    P, n = [], 30
    q = [(rg.uniform(-0.013, 0.013), rg.uniform(-0.013, 0.013), rg.uniform(0, TAU)) for _ in range(turns + 2)]
    for i in range(turns * n):
        t, k = i / n, i // n
        f = t - k
        u = [q[k][j] * (1 - f) + q[k + 1][j] * f for j in range(2)]
        a = TAU * t
        lay = (k % 5) * 1.55 * r + r * (1.0 + 0.45 * math.sin(2 * a + k * 1.7)) + 0.0025 * (k // 5)
        P.append(Vector(((R + u[0]) * math.cos(a) * 1.12, (R + u[1]) * math.sin(a), lay)))
    with K.at(M):
        K.tube(mat, P, r, 7)
        if wrap:
            c, w = Vector((0.0, R, 0.0)), []
            for i in range(8 * 14):
                a = TAU * i / 14
                w.append(c + Vector((-0.045 + 0.0112 * i / 14, 0.030 * math.cos(a), 0.0225 + 0.0245 * math.sin(a))))
            K.tube(mat, w, r, 6)
        tail = [P[-1], P[-1] + Vector((0.03, 0.05, -0.004)), Vector((R * 1.2, R * 0.9, r)), Vector((R * 1.55, R * 0.72, r)), Vector((R * 1.7, R * 0.35, r))]
        K.tube(mat, fillet(tail, 0.04, 3), r, 7)
        K.cyl(tracer or "WebRed", tail[-1], tail[-1] + Vector((0.004, -0.022, 0)), r * 1.12, 8, 0.001)


def kit_sheet(K):
    """Laid out so that a tired man finds it in the dark: slings, karabiners, pulleys and plates, devices, ropes, each kind in its row, hung
    ends all one way; two karabiners and a sling have gone from their rows."""
    rg = random.Random(12)
    W, D = 2.60, 1.86
    rows = []
    press = []
    def lay(x, y, r=0.10):
        press.append((x, y, r))
        return x, y
    slings = [(-1.05 + 0.375 * i, 0.66) for i in range(6) if i != 4]
    krabs = [(-1.12 + 0.105 * i, 0.36) for i in range(13) if i not in (5, 6)]
    steel = [(-1.12 + 0.105 * i, 0.185) for i in range(9)]
    pulls = [(0.02 + 0.15 * i, 0.175) for i in range(4)]
    plates = [(-1.02 + 0.24 * i, -0.06) for i in range(3)]
    devs = [(-0.30 + 0.16 * i, -0.07) for i in range(5)]
    ropes = [(-0.98, -0.52), (-0.50, -0.55), (-0.02, -0.52), (0.46, -0.54)]
    for x, y in slings:
        lay(x, y, 0.17)
    for x, y in krabs + steel:
        lay(x, y, 0.07)
    for x, y in pulls + plates + devs:
        lay(x, y, 0.09)
    for x, y in ropes:
        lay(x, y, 0.20)
    lay(0.98, -0.28, 0.24)
    lay(0.95, 0.30, 0.17)
    S = Sheet(W, D, 3, flat=press, corner=(1, 1), over=0.30)
    with K.use(SET, 0.42):
        S.build(K, "SheetBlue")
        S.stencil(K, "GRAYBRIDGE FRS", 0.06, -0.835, 0, 0.082)
        S.stencil(K, "ROPES 1", 1.03, -0.835, 0, 0.082)
    z = lambda x, y: S.h(x, y)
    with K.use(SET, 1.5):
        for i, (x, y) in enumerate(slings):
            hank(K, move(x + rg.uniform(-0.01, 0.01), y, z(x, y)) @ turn(rg.uniform(-5, 5)), ("WebRed", "WebRed", "WebYellow", "WebGrey", "WebOrange")[i], 0.30, 7, 40 + i, "LblWhite")
        for i, (x, y) in enumerate(krabs):
            krab(K, move(x, y, z(x, y) + 0.0058) @ turn(rg.uniform(-7, 7)), ("AluRed", "AluBlue", "Alu")[min(2, i // 4)])
        for i, (x, y) in enumerate(steel):
            krab(K, move(x, y, z(x, y) + 0.0060) @ turn(rg.uniform(-7, 7)), "SteelBright", 1.06, "Steel")
        for i, (x, y) in enumerate(pulls):
            pulley(K, move(x, y, z(x, y)) @ turn(rg.uniform(-6, 6)), "AluBlue" if i < 2 else "AluRed")
        for i, (x, y) in enumerate(plates):
            plate(K, move(x, y, z(x, y)) @ turn(rg.uniform(-5, 5)), 6, ("AluRed", "Alu", "AluBlue")[i])
        for i, (x, y) in enumerate(devs):
            (descender if i < 3 else ascender)(K, move(x, y, z(x, y) + (0.0045 if i < 3 else 0.0125)) @ turn(rg.uniform(-5, 5)), "AluBlue" if i % 2 else "AluRed")
        for i, (x, y) in enumerate(ropes):
            coil(K, move(x, y, z(x, y)) @ turn(rg.uniform(-14, 14)), ("RopeKern", "RopeKern", "RopeBlue", "RopeRed")[i], 0.145, 11 - i % 2, 0.0056, 70 + i, tracer=("WebRed", "WebRed", "WebYellow", "WebGrey")[i])
        # an edge protector, two canvas sleeves rolled up, the log card in its pouch with a pencil on a string
        for i in range(2):
            with K.at(move(0.80 + 0.145 * i, 0.29 - 0.02 * i, z(0.80, 0.29) + 0.045), turn(90 + 6 * i)):
                K.lathe("WebGrey", (-0.21, 0, 0), X, [(0, 0.004), (0.014, 0.004), (0.016, 0.0), (0.030, 0.003), (0.033, 0.0), (0.044, 0.004), (0.046, 0.40), (0.030, 0.42), (0.0, 0.412)], 18, mod=lambda i_, q, h: 0.0022 * math.sin(i_ * 1.9 + h * 21))
                for x_ in (-0.12, 0.11):
                    K.lathe("WebRed", (x_, 0, 0), X, [(0.0455, 0), (0.0480, 0.001), (0.0480, 0.024), (0.0455, 0.025)], 18)
        with K.at(move(0.98, -0.28, z(0.98, -0.28)), turn(-12)):
            K.box("BagRed", (-0.15, -0.21, 0.0), (0.15, 0.21, 0.010), 0.004)
            with K.at(top(0.0105)):
                K.sheet("Paper", rrect(-0.128, -0.185, 0.128, 0.165), 0.0)
                with K.at(move(0, 0.140, 0.0003)):
                    K.text("Ink", "ROPE LOG", 0.016, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
                for i in range(11):
                    K.sheet("Ink", rrect(-0.115, 0.112 - 0.0245 * i, 0.115, 0.1127 - 0.0245 * i), 0.0002)
                for i, t in enumerate(("R1  60 M   OUT 02:51", "R2  60 M   OUT 02:51", "R3  30 M", "R4  30 M", "SLING 5   OUT 02:49", "KRAB 6, 7   OUT 02:49")):
                    with K.at(move(-0.020 - 0.004 * (i % 3), 0.1195 - 0.0245 * i, 0.0003)):
                        K.text("InkBlue", t, 0.0105, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
            with K.at(move(0.06, -0.09, 0.0165), turn(58)):
                K.lathe("PencilBlack", (-0.07, 0, 0), X, [(0, 0), (0.0040, 0.0), (0.0042, 0.003), (0.0042, 0.118), (0.0010, 0.136), (0, 0.137)], 8)


def anchor_kit(K):
    """What Eli takes off the table: a canvas roll open on the plan, two slings, four karabiners, a plate and two short ropes."""
    with K.use(SET, 1.7):
        S = Sheet(0.50, 0.36, 8, fold=0.17, corner=(-1, 1), over=0.05, flat=[(x, y, 0.105) for x in (-0.16, 0.0, 0.16) for y in (-0.09, 0.09)])
        S.build(K, "BagRed", 0.016)
        for x in (-0.10, 0.02, 0.14):                                    # the loops the karabiners hang in when it is rolled up
            K.sweep("WebBlack", [(x, 0.150, 0.004), (x + 0.02, 0.150, 0.016), (x + 0.05, 0.150, 0.015), (x + 0.07, 0.150, 0.004)], [(-0.0008, -0.0125), (0.0008, -0.0125), (0.0008, 0.0125), (-0.0008, 0.0125)], up=None)
        for i, x in enumerate((-0.080, -0.015, 0.050, 0.115)):
            krab(K, move(x, 0.108, 0.0135) @ turn((4, -6, 3, -11)[i]), "SteelBright" if i < 2 else "AluRed")
        plate(K, move(0.185, 0.085, 0.008) @ turn(24), 6, "Alu")
        hank(K, move(-0.115, -0.010, 0.006) @ turn(8), "WebRed", 0.215, 7, 91, "LblWhite")
        hank(K, move(-0.118, -0.115, 0.006) @ turn(-5), "WebYellow", 0.215, 7, 92, "LblWhite")
        coil(K, move(0.075, -0.075, 0.006) @ turn(20), "RopeKern", 0.078, 7, 0.0055, 93, tracer="WebRed")
        coil(K, move(0.176, -0.052, 0.040) @ turn(-35) @ turn(9, 'Y'), "RopeBlue", 0.072, 6, 0.0055, 94, tracer="WebYellow")


# ------------------------------------------------------------------ cutting and spreading
def tool_body(K, mat="ToolRed"):
    """The back half that spreader and cutter share, lying along -X from the head at x = 0: cylinder, valve block, star grip, the
    battery in its shoe, the loop handle over the balance point. z = 0 is the tool's axis."""
    K.lathe(mat, (0, 0, 0), -X, [(0, -0.01), (0.060, -0.01), (0.066, 0.0), (0.066, 0.020), (0.058, 0.030), (0.058, 0.215), (0.063, 0.225), (0.063, 0.262), (0.050, 0.275)], 26)
    K.lathe("Alu", (-0.120, 0, 0), -X, [(0.0585, 0), (0.0600, 0.001), (0.0600, 0.030), (0.0585, 0.031)], 26)
    K.box("PlasticBlack", (-0.415, -0.052, -0.050), (-0.262, 0.052, 0.060), 0.014)
    K.lathe("PlasticBlack", (-0.415, 0, 0.0), -X, [(0.030, 0), (0.030, 0.018), (0.052, 0.026), (0.054, 0.046), (0.046, 0.056), (0, 0.056)], 20, mod=lambda i, r, h: 0.004 * math.cos(5 * TAU * i / 20) if r > 0.045 else 0.0)
    K.box("ToolGrey", (-0.420, -0.046, 0.058), (-0.275, 0.046, 0.128), 0.010)                     # the battery
    K.box("LblYellow", (-0.400, -0.0468, 0.075), (-0.300, 0.0468, 0.088), 0.0004)
    for i in range(4):
        K.box("LblGreen" if i < 3 else "PlasticBlack", (-0.385 + 0.018 * i, 0.0458, 0.100), (-0.375 + 0.018 * i, 0.0474, 0.106), 0.0004)
    K.tube("PlasticBlack", [(-0.045, 0.052, 0.020), (-0.060, 0.075, 0.105), (-0.075, 0.045, 0.150), (-0.075, -0.045, 0.150), (-0.060, -0.075, 0.105), (-0.045, -0.052, 0.020)], 0.0135, 10, bend=0.030)
    with K.at(side(1, 0.0585, -0.185, 0.0)):
        K.sheet("LblWhite", rrect(-0.030, -0.018, 0.030, 0.018, 0.003), 0.0012)
        with K.at(move(0, 0, 0.0016)):
            K.text("Ink", "720 BAR", 0.011, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)


def spreader(K, M):
    """A battery spreader lying down, its arms a hand open."""
    with K.at(M):
        tool_body(K)
        K.box("ToolRed", (-0.004, -0.062, -0.040), (0.060, 0.062, 0.040), 0.010)
        for s in (1, -1):
            K.cyl("Steel", (0.040, s * 0.038, -0.046), (0.040, s * 0.038, 0.046), 0.016, 14, 0.003)
            lp = [(0.030, 0.020), (0.090, 0.012), (0.230, 0.060), (0.345, 0.050), (0.455, 0.026), (0.465, 0.040), (0.440, 0.074), (0.300, 0.128), (0.170, 0.128), (0.060, 0.074), (0.024, 0.052)]
            with K.at(Matrix.Diagonal((1, s, 1, 1))):
                V.slab(K, "Alu", V.P2(lp, 0.012, 3), [circle(0.205, 0.096, 0.012, 12)], 0.034, 0.004)
                for i in range(5):                                                                    # the grooves of the tips
                    K.box("BladeSteel", (0.385 + 0.015 * i, 0.034 - 0.0018 * i, -0.0185), (0.393 + 0.015 * i, 0.060 - 0.004 * i, 0.0185), 0.0015)


def cutter(K, M):
    """A battery cutter: two hooked blades on one bolt."""
    with K.at(M):
        tool_body(K)
        K.box("ToolRed", (-0.004, -0.050, -0.040), (0.050, 0.050, 0.040), 0.010)
        K.lathe("Steel", (0.075, 0, -0.034), Z, [(0, 0), (0.026, 0.0), (0.028, 0.004), (0.028, 0.060), (0.026, 0.066), (0, 0.068)], 6)
        for s in (1, -1):
            lp = [(0.040, -0.022), (0.110, -0.026), (0.150, 0.026), (0.196, 0.052), (0.252, 0.044), (0.262, 0.052), (0.246, 0.092), (0.190, 0.108), (0.120, 0.086), (0.066, 0.048), (0.036, 0.030)]
            with K.at(move(0, 0, 0.0085 * s), Matrix.Diagonal((1, s, 1, 1))):
                V.slab(K, "BladeSteel", V.P2(lp, 0.010, 3), [], 0.015, 0.005)


def ram(K, M):
    """A telescopic ram, shut: the cylinder, the plunger's polished step, cross-cut heads, a carrying grip."""
    with K.at(M):
        K.lathe("ToolRed", (-0.24, 0, 0), X, [(0, 0), (0.030, 0), (0.034, 0.004), (0.034, 0.330), (0.030, 0.336)], 22)
        K.lathe("SteelBright", (0.096, 0, 0), X, [(0.022, 0), (0.022, 0.085)], 20)
        for x, d in ((-0.24, -1), (0.181, 1)):
            K.lathe("Steel", (x, 0, 0), X * d, [(0.024, -0.006), (0.036, 0.0), (0.038, 0.024), (0.034, 0.030), (0, 0.030)], 16, mod=lambda i, r, h: -0.004 * (i % 4 == 0) if r > 0.03 else 0.0)
        K.tube("PlasticBlack", [(-0.16, 0, 0.030), (-0.15, 0, 0.070), (0.02, 0, 0.070), (0.03, 0, 0.030)], 0.0105, 9, bend=0.02)
        K.box("PlasticBlack", (0.030, -0.030, 0.026), (0.082, 0.030, 0.062), 0.008)


def tool_dump(K):
    """The tool dump of a building collapse: everything heavy on one sheet, handles towards whoever comes running."""
    rg = random.Random(5)
    W, D = 2.10, 1.50
    press = [(-0.55, 0.32, 0.30), (0.40, 0.34, 0.30), (-0.62, -0.06, 0.24), (0.38, -0.08, 0.20), (-0.1, -0.42, 0.45), (0.72, -0.36, 0.25)]
    S = Sheet(W, D, 21, fold=0.55, flat=press, corner=(-1, -1), over=0.26)
    with K.use(SET, 0.42):
        S.build(K, "SheetGreen")
        S.stencil(K, "GRAYBRIDGE FRS", 0.30, -0.690, 0, 0.062)
    with K.use(SET, 1.15):
        spreader(K, move(-0.42, 0.40, 0.068) @ turn(7))
        cutter(K, move(0.62, 0.42, 0.068) @ turn(-4))
        ram(K, move(-0.62, 0.02, 0.040) @ turn(5))
        ram(K, move(-0.60, -0.13, 0.040) @ turn(-3) @ Matrix.Diagonal((0.80, 1, 1, 1)))
        # spare batteries in their charger box
        with K.at(move(0.30, 0.02, 0.004), turn(-8)):
            K.box("PlasticBlack", (-0.19, -0.12, 0.0), (0.19, 0.12, 0.060), 0.012)
            for i in range(3):
                x = -0.115 + 0.115 * i
                if i != 1:
                    K.box("ToolGrey", (x - 0.046, -0.085, 0.050), (x + 0.046, 0.085, 0.112), 0.010)
                    K.box("LblYellow", (x - 0.030, -0.060, 0.1118), (x + 0.030, 0.0, 0.1126), 0.0003)
                else:
                    K.box("PitDark", (x - 0.046, -0.085, 0.0594), (x + 0.046, 0.085, 0.0604), 0.0)
        # the entry bar: a round bar with a fork one end, adze and pike the other
        with K.at(move(-0.30, -0.36, 0.020), turn(3)):
            K.cyl("SteelWorn", (-0.40, 0, 0), (0.40, 0, 0), 0.0135, 12, 0.002)
            K.box("SteelBright", (0.39, -0.022, -0.016), (0.44, 0.022, 0.016), 0.005)
            for s in (1, -1):
                K.loft("SteelBright", [[(0.435, s * 0.020 + q[0] * 0.011, q[1] * 0.012) for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::1], [(0.56, s * 0.026 + q[0] * 0.007, 0.012 + q[1] * 0.0035) for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], flip=True)
            K.box("SteelBright", (-0.44, -0.020, -0.018), (-0.395, 0.020, 0.018), 0.005)
            K.box("SteelBright", (-0.440, 0.018, -0.026), (-0.428, 0.130, 0.028), 0.003)
            K.lathe("SteelBright", (-0.417, -0.018, 0), -Y, [(0.012, 0), (0.0095, 0.05), (0.0015, 0.135), (0, 0.137)], 10)
        # a long-handled sledge hammer and a felling axe
        with K.at(move(0.02, -0.475, 0.030), turn(-2)):
            K.tube("Crib", [(-0.46, 0, 0.0), (0.40, 0, 0.004)], 0.0165, 10, sy=1.25)
            K.box("ToolGrey", (0.36, -0.085, -0.028), (0.415, 0.085, 0.032), 0.010)
            for s in (1, -1):
                K.lathe("SteelBright", (0.3875, s * 0.080, 0.002), Y * s, [(0.026, 0), (0.030, 0.004), (0.029, 0.012), (0.024, 0.016), (0, 0.016)], 8)
        with K.at(move(-0.10, -0.595, 0.028) @ turn(177)):
            K.tube("ToolYellow", [(-0.42, 0, 0.0), (0.0, 0.010, 0.0), (0.36, 0, 0.002)], 0.0145, 10, bend=0.15, sy=1.35)
            K.loft("ToolRed", [[(0.335 + p[0] * 0.026, 0.050, 0.002 + p[1] * 0.013) for p in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0.335 + p[0] * 0.030, -0.020, 0.002 + p[1] * 0.015) for p in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                                [(0.335 + p[0] * 0.052, -0.110, 0.002 + p[1] * 0.0025) for p in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], flip=True)
        # bolt cutters
        with K.at(move(0.70, -0.30, 0.018), turn(68)):
            for s in (1, -1):
                K.tube("ToolRed", [(0.10, s * 0.014, 0), (0.02, s * 0.028, 0), (-0.36, s * 0.052, 0)], 0.0115, 9, bend=0.05)
                K.tube("Rubber", [(-0.25, s * 0.0430, 0), (-0.40, s * 0.0545, 0)], 0.0145, 10)
                V.slab(K, "BladeSteel", V.P2([(0.085, s * 0.004), (0.150, s * 0.006), (0.185, s * 0.002), (0.178, s * 0.028), (0.120, s * 0.036), (0.085, s * 0.026)][::s], 0.006, 2), [], 0.016, 0.003)
            K.lathe("Steel", (0.095, 0, -0.012), Z, [(0, 0), (0.012, 0), (0.012, 0.024), (0, 0.025)], 10)
        # wedges and blocks
        for i, (x, y, a, z) in enumerate(((0.86, 0.06, 12, 0.0), (0.88, 0.17, -5, 0.0), (0.86, 0.11, 32, 0.052))):
            with K.at(move(x, y, z + 0.003), turn(a)):
                K.add([(-0.11, -0.045, 0), (0.11, -0.045, 0), (0.11, 0.045, 0), (-0.11, 0.045, 0), (0.11, -0.045, 0.052), (0.11, 0.045, 0.052)], [(3, 2, 1, 0), (0, 1, 4), (2, 3, 5), (1, 2, 5, 4), (3, 0, 4, 5)], "CribWood")


# ------------------------------------------------------------------ power
def generator(K):
    """A 6 kVA frame generator, 0.74 x 0.52 x 0.56 m: a tube cradle on rubber feet, the engine with its fins and pull start, the tank on top, the
    alternator, the socket panel with one lead plugged in."""
    with K.use(SET, 1.0):
        w, d, h = 0.37, 0.26, 0.55
        for s in (1, -1):
            K.tube("GenRed", [(-w, s * d, 0.045), (w, s * d, 0.045), (w, s * d, h), (-w, s * d, h)], 0.0145, 10, closed=True, bend=0.075)
        for x, z in ((-w + 0.03, 0.045), (w - 0.03, 0.045), (-w + 0.02, h - 0.005), (w - 0.02, h - 0.005)):
            K.cyl("GenRed", (x, -d, z), (x, d, z), 0.0135, 10)
        for x in (-0.25, 0.25):
            for s in (1, -1):
                K.lathe("Rubber", (x, s * d, 0.0), Z, [(0, 0), (0.026, 0.0), (0.028, 0.006), (0.020, 0.034), (0, 0.034)], 14)
            K.box("Steel", (x - 0.030, -d, 0.056), (x + 0.030, d, 0.066), 0.002)
        # tank
        K.box("GenRed", (-0.255, -0.185, 0.395), (0.265, 0.185, 0.525), 0.032)
        K.box("GenRed", (-0.262, -0.192, 0.418), (0.272, 0.192, 0.428), 0.004)
        K.lathe("PlasticBlack", (-0.13, 0.05, 0.524), Z, [(0.038, 0), (0.040, 0.004), (0.040, 0.020), (0.034, 0.026), (0, 0.027)], 18, mod=lambda i, r, z: 0.0015 * (i % 2) if r > 0.038 else 0)
        K.box("Screen", (0.10, -0.06, 0.5245), (0.16, 0.0, 0.5275), 0.002)
        # engine: crankcase, finned barrel lying over, cowl with the pull start at the -X end, air box, exhaust
        K.box("ToolGrey", (-0.235, -0.13, 0.070), (-0.030, 0.13, 0.260), 0.018)
        for i in range(8):
            K.box("Alu", (-0.215 + 0.0215 * i, 0.10, 0.185), (-0.204 + 0.0215 * i, 0.225, 0.355), 0.0015)
        K.box("ToolGrey", (-0.205, 0.115, 0.200), (-0.065, 0.200, 0.340), 0.006)
        K.cyl("PlasticBlack", (-0.135, 0.205, 0.345), (-0.135, 0.245, 0.375), 0.012, 8)
        K.lathe("PlasticBlack", (-0.235, 0, 0.205), -X, [(0.150, 0), (0.150, 0.045), (0.138, 0.060), (0.075, 0.066), (0.070, 0.074), (0, 0.075)], 30)
        for i in range(16):
            a = TAU * i / 16
            c = Vector((-0.2975, 0.105 * math.cos(a), 0.205 + 0.105 * math.sin(a)))
            with K.at(frame(c, (0, math.cos(a), math.sin(a)), (0, math.sin(a), -math.cos(a)), (-1, 0, 0))):
                K.sheet("PitDark", rrect(-0.026, -0.0065, 0.026, 0.0065, 0.004), 0.0012)
        K.tube("Rubber", [(-0.312, -0.028, 0.262), (-0.322, 0.028, 0.262)], 0.0095, 9)
        K.box("PlasticBlack", (-0.200, -0.235, 0.250), (-0.040, -0.130, 0.380), 0.018)
        K.box("Exhaust", (0.040, 0.120, 0.265), (0.240, 0.235, 0.375), 0.014)
        for i in range(6):
            K.box("PitDark", (0.062 + 0.029 * i, 0.2352, 0.285), (0.076 + 0.029 * i, 0.2360, 0.352), 0.0)
        K.cyl("Exhaust", (0.240, 0.178, 0.320), (0.285, 0.185, 0.322), 0.0145, 10)
        # alternator
        K.lathe("Alu", (-0.030, 0, 0.185), X, [(0.112, 0), (0.118, 0.006), (0.118, 0.050), (0.105, 0.056), (0.105, 0.200), (0.112, 0.206), (0.112, 0.262), (0.096, 0.276), (0, 0.276)], 28)
        for i in range(12):
            a = TAU * i / 12
            K.box("Alu", (0.030, 0.105 * math.cos(a) - 0.004, 0.185 + 0.105 * math.sin(a) - 0.004), (0.168, 0.105 * math.cos(a) + 0.004, 0.185 + 0.105 * math.sin(a) + 0.004), 0.0015)
        # the panel on the -Y side: two blue sockets, a breaker, a meter, a plug in the first
        with K.at(side(-1, 0.236, 0.115, 0.255)):
            K.plate("PanelBlack", rrect(-0.165, -0.130, 0.165, 0.110, 0.012), t=0.085, b=0.004, back=True)
            for i, x in enumerate((-0.085, 0.020)):
                K.lathe("SocketBlue", (x, -0.030, 0), Z, [(0.040, 0), (0.040, 0.010), (0.034, 0.016), (0.033, 0.034), (0.029, 0.034), (0.028, 0.012), (0, 0.012)], 22)
                if i:
                    with K.at(move(x, 0.004, 0.034), turn(-62, 'X')):
                        K.lathe("SocketBlue", (0, 0, 0), Z, [(0.0, 0.0), (0.036, 0.0), (0.037, 0.004), (0.034, 0.010), (0, 0.011)], 22)
            K.lathe("SocketBlue", (-0.085, -0.030, 0.026), Z, [(0.0275, 0), (0.0275, 0.030), (0.031, 0.036), (0.031, 0.052), (0.021, 0.066), (0.017, 0.110), (0.011, 0.116), (0, 0.116)], 22)
            K.tube("CableOrange", [(-0.085, -0.030, 0.135), (-0.085, -0.050, 0.175), (-0.095, -0.150, 0.205), (-0.120, -0.2475, 0.255), (-0.20, -0.2475, 0.36), (-0.34, -0.2475, 0.40)], 0.0068, 8, bend=0.05)
            with K.at(move(0.108, 0.030, 0.0)):
                V.gauge(K, 0.026, needle=22, unit="V")
            K.box("PlasticBlack", (0.085, -0.070, 0.0), (0.130, -0.018, 0.016), 0.003)
            K.box("LblRed", (0.098, -0.052, 0.015), (0.117, -0.036, 0.026), 0.002)
            V.tag(K, -0.032, 0.078, 0.150, 0.026, "LblWhite", "230 V   16 A")
        for s in (1, -1):
            with K.at(side(s, 0.1853, 0.0, 0.460)):
                K.text("InkWhite", "GRAYBRIDGE FRS", 0.034, z=0.0006, space=1.1, fit=0.40, edge=False)


def cable_reel(K):
    """A cable drum on its stand: orange lead wound on, half of it gone, four sockets in the hub, its brake knob and crank."""
    with K.use(SET, 1.1):
        z0, R = 0.215, 0.150
        for s in (1, -1):
            K.lathe("PlasticBlack", (0, s * 0.085, z0), Y * s, [(0.040, -0.002), (R, -0.002), (R + 0.004, 0.002), (R + 0.004, 0.008), (R - 0.006, 0.010), (0.075, 0.012), (0.070, 0.016), (0, 0.016)], 36)
            K.tube("Steel", [(-0.135, s * 0.118, 0.010), (-0.045, s * 0.118, 0.360), (0.045, s * 0.118, 0.360), (0.135, s * 0.118, 0.010)], 0.0095, 9, bend=0.035)
        for x in (-0.135, 0.135):
            K.cyl("Steel", (x, -0.128, 0.010), (x, 0.128, 0.010), 0.0100, 9)
        K.cyl("Rubber", (0, -0.118, 0.365), (0, 0.118, 0.365), 0.0145, 12, 0.002)
        for k, r in enumerate((0.088, 0.101, 0.114)):
            for i in range(13 if k < 2 else 8):
                y = -0.076 + 0.0127 * i + (0.0063 if k % 2 else 0.0)
                if y < 0.079:
                    K.tube("CableOrange", [(r * math.cos(a), y + 0.0045 * math.sin(a * 0.5), z0 + r * math.sin(a)) for a in [TAU * j / 30 for j in range(30)]], 0.0066, 6, closed=True)
        K.tube("CableOrange", [(0.10, 0.028, z0 - 0.055), (0.120, 0.045, 0.075), (0.170, 0.070, 0.0075), (0.30, 0.110, 0.0070), (0.44, 0.080, 0.0070)], 0.0066, 7, bend=0.04)
        with K.at(side(-1, 0.1012, 0.0, z0)):
            for i in range(4):
                a = TAU * (i + 0.5) / 4
                K.lathe("SocketBlue" if i < 3 else "PlasticBlack", (0.042 * math.cos(a), 0.042 * math.sin(a), 0.0), Z, [(0.022, 0), (0.0225, 0.003), (0.0215, 0.010), (0, 0.011)], 16)
            K.lathe("LblRed", (0, 0, 0), Z, [(0.007, 0), (0.007, 0.006), (0, 0.007)], 10)
        with K.at(side(1, 0.1012, 0.0, z0)):
            K.lathe("PlasticBlack", (0.0, 0.0, 0.0), Z, [(0.020, 0), (0.020, 0.030), (0.014, 0.036), (0, 0.036)], 14)
            K.cyl("Steel", (0.105, 0.030, 0.008), (0.105, 0.030, 0.090), 0.0055, 8)
            K.cyl("PlasticBlack", (0.105, 0.030, 0.030), (0.105, 0.030, 0.094), 0.0120, 12, 0.003)


# ------------------------------------------------------------------ water
def standpipe(K):
    """A hydrant in the pavement, open: the iron box flush with the slabs, its lid tipped out beside it, the standpipe screwed down with its two
    handles, the head turned to the road with the hose's female coupling on it, the key and bar standing in the pit."""
    with K.use(SET, 0.9):
        a, b = 0.250, 0.170                                                     # half the box, inside
        ring = [rrect(-a - 0.040, -b - 0.040, a + 0.040, b + 0.040, 0.012, 3)]
        with K.at(top(0.006)):
            K.plate("IronCast", ring[0], [rrect(-a, -b, a, b, 0.010, 3)], t=0.060, b=0.004)
        for q in ((-a, -b, a, -b), (a, -b, a, b), (a, b, -a, b), (-a, b, -a, -b)):          # the shaft's walls, 6 cm of them (the pavement is not cut)
            K.add([(q[0], q[1], 0.002), (q[2], q[3], 0.002), (q[2], q[3], 0.0012), (q[0], q[1], 0.0012)], [(0, 1, 2, 3)], "PitDark")
        K.sheet("PitDark", rrect(-a, -b, a, b, 0.0), 0.0012)
        with K.at(move(-0.03, 0.455, 0.012), turn(9), turn(2.0, 'X')):          # the lid, on the pavement
            K.plate("IronCast", rrect(-a, -b, a, b, 0.012, 3), t=0.016, b=0.003, back=True, lift=0.010)
            for i in range(5):
                for j in range(8):
                    K.box("IronCast", (-0.205 + 0.055 * j, -0.125 + 0.057 * i, 0.0095), (-0.205 + 0.055 * j + 0.026, -0.125 + 0.057 * i + 0.026, 0.0125), 0.001) if not (i == 2 and 1 < j < 6) else None
            with K.at(move(0, 0.0, 0.0102)):
                K.text("IronCast", "FH", 0.052, z=0.0030)
        # standpipe
        K.lathe("Brass", (0.075, 0, 0.0), Z, [(0.060, 0.0), (0.062, 0.010), (0.062, 0.030), (0.050, 0.040), (0.040, 0.048)], 26)
        K.cyl("Alu", (0.075, 0, 0.040), (0.075, 0, 0.840), 0.0370, 24)
        for z in (0.075, 0.800):
            K.lathe("Brass", (0.075, 0, z), Z, [(0.037, 0), (0.044, 0.004), (0.044, 0.034), (0.037, 0.038)], 24)
        for s in (1, -1):                                                        # the two handles it is screwed down with
            K.tube("Brass", [(0.075, s * 0.040, 0.560), (0.075, s * 0.120, 0.572), (0.075, s * 0.215, 0.572)], 0.0115, 10, bend=0.03)
        K.lathe("Brass", (0.075, 0, 0.545), Z, [(0.037, 0), (0.046, 0.004), (0.046, 0.030), (0.037, 0.034)], 24)
        with K.at(move(0.075, 0, 0.838)):                                        # the swivelling head, its outlet turned down to the road at +Y... and X
            K.lathe("Brass", (0, 0, 0), Z, [(0.044, 0), (0.049, 0.004), (0.049, 0.045), (0.043, 0.052)], 26)
            K.tube("Alu", [(0, 0, 0.040), (0, 0, 0.115), (0.085, 0, 0.150), (0.150, 0, 0.105)], 0.0400, 20, bend=0.060, n=6)
            d = Vector((0.82, 0, -0.57)).normalized()
            Q.coupling(K, Vector((0.150, 0, 0.105)) + d * 0.030, d, 0.0350)
            K.lathe("PlasticBlack", (0, 0, 0.143), Z, [(0.012, 0), (0.012, 0.012), (0.030, 0.016), (0.030, 0.026), (0, 0.028)], 14)
        # key and bar in the pit
        with K.at(move(-0.130, 0.020, 0.0), turn(6, 'X'), turn(-4, 'Y')):
            K.cyl("SteelWorn", (0, 0, 0.0), (0, 0, 0.930), 0.0130, 12, 0.002)
            K.lathe("SteelWorn", (0, 0, 0.900), Z, [(0.013, -0.02), (0.021, -0.015), (0.021, 0.030), (0.013, 0.034)], 12)
            with K.at(turn(31)):
                K.cyl("SteelWorn", (-0.245, 0, 0.915), (0.235, 0, 0.915), 0.0105, 10, 0.003)
        chain_ = [Vector((0.112, 0.012, 0.660)), Vector((0.135, 0.020, 0.52)), Vector((0.120, 0.030, 0.44))]
        K.tube("Steel", chain_, 0.0030, 5)
        K.lathe("Brass", (0.120, 0.036, 0.400), Y, [(0, -0.012), (0.040, -0.012), (0.043, -0.006), (0.043, 0.010), (0.036, 0.014), (0, 0.014)], 22)


def coupling(K):
    with K.use(SET, 1.8):
        Q.coupling(K, (0, 0, 0), X, 0.0350)


def branch(K):
    """The branch at the end of the covering jet, lying on its side: coupling, shut-off with its bail, the bumper, the pistol grip."""
    with K.use(SET, 1.8):
        Q.coupling(K, (-0.055, 0, 0), X, 0.0245)
        K.lathe("AluRed", (0, 0, 0), X, [(0.024, -0.03), (0.030, -0.02), (0.031, 0.0), (0.036, 0.012), (0.036, 0.052), (0.031, 0.062), (0.024, 0.074), (0.023, 0.110), (0.034, 0.124), (0.036, 0.170)], 26)
        K.lathe("Rubber", (0, 0, 0), X, [(0.036, 0.166), (0.044, 0.172), (0.0455, 0.180), (0.0455, 0.222), (0.041, 0.232), (0.030, 0.229), (0.027, 0.205), (0.010, 0.198), (0.009, 0.222), (0, 0.223)], 26, mod=lambda i, r, h: -0.0022 * (i % 3 == 0) if r > 0.042 else 0.0)
        for s in (1, -1):
            K.cyl("Steel", (0.032, s * 0.034, 0), (0.032, s * 0.050, 0), 0.0085, 10, 0.001)
        K.tube("PlasticBlack", [(0.032, -0.046, 0), (-0.012, -0.050, 0.055), (-0.028, -0.030, 0.082), (-0.028, 0.030, 0.082), (-0.012, 0.050, 0.055), (0.032, 0.046, 0)], 0.0078, 8, bend=0.018)
        K.box("PlasticBlack", (0.074, -0.0125, -0.128), (0.110, 0.0125, -0.020), 0.007)
        for i in range(4):
            K.box("PlasticBlack", (0.108, -0.010, -0.108 + 0.021 * i), (0.1135, 0.010, -0.098 + 0.021 * i), 0.002)


# ------------------------------------------------------------------ first aid, police
def trauma_bag(K):
    """The first aid rucksack, 0.52 m tall, lying on its back with the main flap unzipped a hand's width: green, a white cross, reflective piping."""
    with K.use(SET, 1.1):
        n, m = 30, 11
        def ring(z, q, hx, hy, r):
            out = []
            for i in range(n):
                a = TAU * i / n
                c, s = math.cos(a), math.sin(a)
                k = 2.0 / 5.0
                x, y = hx * math.copysign(abs(c) ** k, c), hy * math.copysign(abs(s) ** k, s)
                w = 1.0 + 0.018 * math.sin(3 * a + z * 31) + 0.012 * math.sin(7 * a - z * 23)
                out.append((x * w * q, y * w * q, z))
            return out
        prof = [(0.000, 0.93), (0.010, 0.985), (0.035, 1.0), (0.085, 1.012), (0.135, 1.0), (0.170, 0.975), (0.192, 0.92), (0.205, 0.80), (0.212, 0.55), (0.214, 0.25)]
        K.loft("BagGreen", [ring(z, q, 0.255, 0.170, 0.05) for z, q in prof])
        K.tube("ReflWhite", ring(0.150, 1.006, 0.255, 0.170, 0.05), 0.0045, 5, closed=True)
        K.tube("PlasticBlack", ring(0.100, 1.016, 0.255, 0.170, 0.05), 0.0030, 5, closed=True)
        for y in (-0.105, 0.105):
            K.sweep("WebBlack", [(-0.262, y, 0.03), (-0.262, y, 0.150), (-0.235, y, 0.202), (0.0, y, 0.2185), (0.235, y, 0.202), (0.262, y, 0.150), (0.262, y, 0.03)], [(-0.016, -0.0012), (0.016, -0.0012), (0.016, 0.0012), (-0.016, 0.0012)], up=(0, 1, 0))
            K.box("PlasticBlack", (0.115, y - 0.020, 0.2150), (0.165, y + 0.020, 0.2260), 0.003)
        with K.at(top(0.2170, -0.03, 0.0)):
            K.sheet("ReflWhite", rrect(-0.060, -0.021, 0.060, 0.021), 0.0008)
            K.sheet("ReflWhite", rrect(-0.021, -0.060, 0.021, 0.060), 0.0010)
        K.tube("WebBlack", [(-0.255, -0.055, 0.145), (-0.315, -0.045, 0.165), (-0.330, 0.0, 0.170), (-0.315, 0.045, 0.165), (-0.255, 0.055, 0.145)], 0.0105, 8, bend=0.03, sy=0.6)
        with K.at(move(0.262, 0, 0.095)):
            K.box("BagGreen", (-0.020, -0.115, -0.060), (0.045, 0.115, 0.055), 0.022)
            K.box("ReflWhite", (0.0445, -0.080, -0.010), (0.0458, 0.080, 0.012), 0.0004)


def police_sign(K):
    """The board every patrol car carries: a folding steel frame, white on blue POLICE, white on red ROAD CLOSED, a sandbag across its feet."""
    with K.use(SET, 0.9):
        t = 17.0
        for s in (1, -1):
            with K.at(move(0, 0, 0.915), turn(s * t, 'Y')):
                for y in (-0.385, 0.385):
                    K.box("Steel", (-0.008, y - 0.012, -0.955), (0.008, y + 0.012, 0.0), 0.002)
                for z in (-0.012, -0.700, -0.900):
                    K.box("Steel", (-0.008, -0.385, z - 0.012), (0.008, 0.385, z + 0.012), 0.002)
                for y in (-0.385, 0.385):
                    K.box("Rubber", (-0.013, y - 0.018, -0.962), (0.013, y + 0.018, -0.935), 0.003)
                f = front(0.0095) if s < 0 else rear(-0.0095)
                with K.at(f, move(0, -0.352, 0)):
                    K.plate("SignBlue", rrect(-0.375, 0.030, 0.375, 0.335, 0.012), t=0.0022, b=0.0004, back=True)
                    K.plate("SignRed", rrect(-0.375, -0.335, 0.375, 0.022, 0.012), t=0.0022, b=0.0004, back=True)
                    for y0, y1 in ((0.041, 0.047), (0.318, 0.324), (-0.324, -0.318), (0.005, 0.011)):
                        K.sheet("ReflWhite", rrect(-0.362, y0, 0.362, y1), 0.0006)
                    with K.at(move(0, 0.182, 0.0006)):
                        K.text("ReflWhite", "POLICE", 0.150, z=0.0006, space=1.06, fit=0.66, edge=False, font="Carlito-Bold.ttf")
                    with K.at(move(0, -0.092, 0.0006)):
                        K.text("ReflWhite", "ROAD", 0.112, z=0.0006, space=1.06, fit=0.60, edge=False, font="Carlito-Bold.ttf")
                    with K.at(move(0, -0.236, 0.0006)):
                        K.text("ReflWhite", "CLOSED", 0.112, z=0.0006, space=1.06, fit=0.64, edge=False, font="Carlito-Bold.ttf")
        for y in (-0.385, 0.385):                                                 # the stay between the two halves
            K.tube("Steel", [(-0.135, y, 0.470), (0.135, y, 0.470)], 0.0045, 6)
        rg = random.Random(3)
        def bag(M, l=0.24, r=0.085):
            with K.at(M):
                rings = []
                for j in range(15):
                    u = -1 + 2 * j / 14
                    q = max(0.10, (1 - abs(u) ** 3.2)) ** 0.5
                    rings.append([(u * l, r * 1.55 * q * math.cos(a) * (1 + 0.05 * math.sin(3 * a + j)), max(-r * 0.62, r * 0.72 * q * math.sin(a) * (1 + 0.08 * math.sin(2 * a + j * 0.7))) + r * 0.62) for a in [TAU * i / 18 for i in range(18)]])
                K.loft("Hessian", rings, flip=False)
                K.tube("RopeWhite", [(l * 0.90, 0.045 * math.cos(a), r * 0.55 + 0.040 * math.sin(a)) for a in [TAU * i / 12 for i in range(12)]], 0.0035, 5, closed=True)
        bag(move(0.265, 0.02, 0.012) @ turn(84))


def light_bar(lens, w=1.10):
    def fn(K):
        with K.use(SET, 1.2):
            K.box("PlasticBlack", (-0.125, -w / 2, 0.030), (0.125, w / 2, 0.052), 0.010)
            for s in (1, -1):
                K.box("PlasticBlack", (-0.050, s * (w / 2 - 0.17) - 0.028, 0.0), (0.050, s * (w / 2 - 0.17) + 0.028, 0.034), 0.006)
                y0, y1 = s * 0.115, s * (w / 2 - 0.006)
                K.box(lens, (-0.118, y0, 0.051), (0.118, y1, 0.112), 0.024)
                for i in range(3):
                    y = s * (0.17 + (w / 2 - 0.21) * i / 2)
                    K.box("Chrome", (-0.080, y - 0.045, 0.0515), (0.080, y + 0.045, 0.060), 0.004)
            K.box("PlasticBlack", (-0.112, -0.113, 0.051), (0.112, 0.113, 0.104), 0.014)
            with K.at(front(0.1125, 0, 0.078)):
                if w > 0.9:
                    K.text("ReflWhite", "POLICE", 0.026, z=0.0006, fit=0.17, edge=False, font="Carlito-Bold.ttf")
            with K.at(rear(-0.1125, 0, 0.078)):
                if w > 0.9:
                    K.text("ReflWhite", "POLICE", 0.026, z=0.0006, fit=0.17, edge=False, font="Carlito-Bold.ttf")
    return fn


BUILD = {
    "SM_Rescue_KitSheet": kit_sheet, "SM_Rescue_AnchorKit": anchor_kit, "SM_Rescue_ToolDump": tool_dump, "SM_Rescue_Generator": generator, "SM_Rescue_CableReel": cable_reel,
    "SM_Rescue_Standpipe": standpipe, "SM_Rescue_Coupling": coupling, "SM_Rescue_Branch": branch, "SM_Rescue_TraumaBag": trauma_bag, "SM_Rescue_PoliceSign": police_sign,
    "SM_Rescue_LightBar": light_bar("M_Fire_LensBlue"), "SM_Rescue_LightBar_Amber": light_bar("M_Fire_LensAmber", 0.72),
}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {SET: 4096}
OFFSET = {n: ((i % 4) * 8.0 - 12.0, (i // 4) * 8.0 - 8.0, 0.0) for i, n in enumerate(BUILD)}
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _h, _l in (("KitSheet", 2.9, 0.0, 34), ("AnchorKit", 0.85, 0.02, 40), ("ToolDump", 2.5, 0.05, 34), ("Generator", 1.7, 0.28, 40), ("CableReel", 1.0, 0.18, 40), ("Standpipe", 2.2, 0.45, 40),
                       ("Coupling", 0.42, 0.0, 40), ("Branch", 0.62, 0.05, 40), ("TraumaBag", 1.3, 0.10, 40), ("PoliceSign", 2.4, 0.45, 40), ("LightBar", 1.8, 0.05, 40), ("LightBar_Amber", 1.4, 0.05, 40)):
    _o = Vector(OFFSET["SM_Rescue_" + _n])
    VIEWS[_n] = (tuple(_o + Vector((_d * 0.55, -_d * 0.72, _h + _d * 0.55))), tuple(_o + Vector((0, 0, _h))), _l)
_o = Vector(OFFSET["SM_Rescue_KitSheet"])
VIEWS["KitClose"] = (tuple(_o + Vector((-0.55, -0.75, 0.95))), tuple(_o + Vector((-0.45, 0.18, 0.0))), 35)
VIEWS["KitClose2"] = (tuple(_o + Vector((0.75, -1.15, 0.85))), tuple(_o + Vector((0.55, -0.20, 0.0))), 35)
_o = Vector(OFFSET["SM_Rescue_Generator"])
VIEWS["GenBack"] = (tuple(_o + Vector((-1.1, 1.0, 0.95))), tuple(_o + Vector((0, 0, 0.27))), 40)


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        K.fs = [SET for q in K.fs]                                      # one set, whatever the borrowed parts say
        out.append((n, K))
        counts[n] = sum(len(f) - 2 for f in K.f)
    return out, counts


def arrange(obs):
    for o in obs:
        n = max((m for m in MESHES if o.name.startswith(m)), key=len, default=None)
        if n:
            o.location = OFFSET[n]


def sockets():
    return {}


def hulls(name):
    return {"SM_Rescue_Generator": [((-0.38, -0.29, 0.0), (0.38, 0.27, 0.565))], "SM_Rescue_CableReel": [((-0.16, -0.13, 0.0), (0.16, 0.13, 0.38))],
            "SM_Rescue_Standpipe": [((0.03, -0.05, 0.0), (0.13, 0.05, 1.0)), ((-0.16, -0.02, 0.0), (-0.10, 0.12, 0.93))],
            "SM_Rescue_TraumaBag": [((-0.26, -0.17, 0.0), (0.30, 0.17, 0.21))], "SM_Rescue_PoliceSign": [((-0.29, -0.40, 0.0), (0.29, 0.40, 0.92))]}.get(name, [])


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm})}))
