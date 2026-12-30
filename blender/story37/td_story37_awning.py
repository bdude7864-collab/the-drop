"""THE DROP - mission 3.7: the awning over Mr Okafor's stall, an old striped cloth on a frame of tubes that stands by itself on two poles, and the bulb under it. td_story37_gear.py runs it. Millimetres;
Unreal's +y is -y here.

Its origin is the stall's own (SM_Cordon_Stall): on the ground under the middle of the table, +x to the customer. 2.2 m wide, 2.15 m high in front. The bulb's glass is the slot Lamp, its middle lies at
(250, 0, 1948). SM_Story37_AwningDrip is made here too (python3 blender/story37/td_story37_awning.py): cards that the material M_Story37_Drip lets fall from the hem, one drop each."""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    import td_story37_gear  # noqa: F401  (it knows where everything lies)

import numpy as np  # noqa: E402

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, spline, unit  # noqa: E402
from td_under24_paper import read, words  # noqa: E402

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Story37_Awning"
SLOTS = {"lampglass": "Lamp"}
BACK, FRONT = V3(-560, 0, 2432), V3(820, 0, 2150)
WIDE, STRIPE, DROP_ = 1100.0, 110.0, 176.0
PX = -430.0                                                          # where the two poles stand
BULB = V3(250, 0, 1948)


def hem(y):
    """How far the cloth hangs down in front: bows, one of them torn."""
    b = np.abs(np.sin(PI * (y + WIDE) / (2 * STRIPE)))
    return DROP_ * (0.70 + 0.30 * b ** 0.55) - 46 * np.exp(-((y - 372) / 30) ** 2) + 8 * np.sin(y / 170)


def cloth(m):
    s = np.concatenate([np.linspace(0, 1, 56), np.linspace(1, 2, 13)[1:]])
    y = np.linspace(-WIDE, WIDE, 121)
    S, Y = np.meshgrid(s, y, indexing="ij")
    k = np.clip(S, 0, 1)
    v = Y / WIDE
    n = fbm(np.stack([k * 1300, Y, 0 * Y], -1).reshape(-1, 3), 420, 3, 3).reshape(S.shape)
    f = fbm(np.stack([k * 1300, Y, 0 * Y + 50], -1).reshape(-1, 3), 90, 4, 3).reshape(S.shape)
    sag = np.sin(PI * k) * (58 * (1 - 0.55 * v ** 4) * (1 - 0.35 * np.exp(-(Y / 90) ** 2)) + 16 * n + 4 * f)
    sag = sag + 46 * np.exp(-((k - 0.66) / 0.17) ** 2 - ((Y - 430) / 260) ** 2) + 34 * np.exp(-((k - 0.62) / 0.16) ** 2 - ((Y + 500) / 220) ** 2)             # where the rain has gathered
    X = BACK[0] + (FRONT[0] - BACK[0]) * k
    Z = BACK[2] + (FRONT[2] - BACK[2]) * k - sag + 14
    d = np.clip(S - 1, 0, 1)
    h = hem(Y)
    wave = np.sin(Y / 61.0) * 13 + np.sin(Y / 27.0 + 1) * 4 + 10 * n
    X = X + 16 * np.sin(np.clip(d * h / 17, 0, PI / 2)) + d * (wave + 4) - 10 * d * np.exp(-((Y - 372) / 40) ** 2)
    Z = Z - np.where(d > 0, 16 * (1 - np.cos(np.clip(d * h / 17, 0, PI / 2))) + np.clip(d * h - 17, 0, None), 0)
    P = np.stack([X, Y, Z], -1)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 60], axis=0), axis=1))])
    uv = np.stack([np.broadcast_to(along[:, None], S.shape), Y], -1)
    L = np.stack([S, Y, np.where(d > 0, d * h, 0)], -1)
    m.grid("cloth", P + N * 0.7, uv, L, flip=False, obj=O, dens=1.0, smooth=75)
    m.grid("under", P - N * 0.7, uv * [1, -1], L, flip=True, obj=O, dens=0.7, smooth=75)
    r = rng(5)
    for i in range(30):                                              # drops that hang at the hem and wait
        yy = r.uniform(-WIDE + 20, WIDE - 20)
        j = int(np.argmin(np.abs(y - yy)))
        p = P[-1, j]
        q = r.uniform(2.6, 4.2)
        m.lathe("drop", [(0.01, 1.7 * q), (0.45 * q, 0.9 * q), (0.92 * q, 0.1 * q), (0.95 * q, -0.45 * q), (0.6 * q, -1.0 * q), (0.01, -1.2 * q)], 9, at=p + V3(0, 0, -0.6 * q), obj=O, dens=0.8, smooth=80)
    return P


def tube(m, part, a, b, r, n=14, dens=0.8, bow=0.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, 9)[:, None]
    P = a + (b - a) * t - V3(0, 0, bow) * np.sin(PI * t)
    d = unit(b - a)
    m.tube(part, np.concatenate([[a - d * 0.6], P, [b + d * 0.6]]), np.concatenate([[r * 0.80], np.full(9, r), [r * 0.80]]), n, obj=O, dens=dens)


def joint(m, at, turn=0.0):
    M = rot((0, 0, 1), turn)
    m.box("clamp", at, (52, 44, 46), 7.0, M=M, seg=2, obj=O, dens=1.1)
    for z in (-12, 12):
        m.lathe("bolt", [(8.5, 0), (8.5, 7), (5, 7.4), (5, 15), (0.01, 15.5)], 6, M @ rot((0, 1, 0), 90), V3(*at) + V3(25, 0, z) @ M.T, obj=O, dens=1.2, smooth=20)


def frame(m):
    s = 1062.0
    tube(m, "bar", (BACK[0], -WIDE - 14, BACK[2] - 6), (BACK[0], WIDE + 14, BACK[2] - 6), 15.5, bow=5)
    tube(m, "bar", (FRONT[0], -WIDE - 14, FRONT[2] - 6), (FRONT[0], WIDE + 14, FRONT[2] - 6), 15.5, bow=11)
    for sg in (-1, 1):
        y = sg * s
        d = unit(FRONT - BACK)
        tube(m, "bar", BACK + V3(-20, y, -36), FRONT + V3(-8, y, -38), 15.5)
        zt = BACK[2] - 36 + (PX - BACK[0]) * d[2] / d[0]
        tube(m, "pole", (PX, y, 60), (PX + 6 * sg, y, zt + 52), 19.0, n=18, dens=0.9)
        tube(m, "bar", (PX + 8, y + sg * 4, 1540), (430, y + sg * 2, BACK[2] - 40 + (430 - BACK[0]) * d[2] / d[0]), 13.0)
        joint(m, (PX, y, zt))
        joint(m, (PX, y, 1540))
        joint(m, (430, y, BACK[2] - 40 + (430 - BACK[0]) * d[2] / d[0]))
        joint(m, (BACK[0] + 4, y, BACK[2] - 40))
        joint(m, (FRONT[0] - 24, y, FRONT[2] - 46))
        c = V3(PX, y + sg * 6, 0)                                    # a paint tin full of concrete holds it up
        m.lathe("tin", [(118, 0), (121, 1.5), (121, 8), (118, 10), (118, 60), (119.5, 62), (118, 64), (118, 124), (119.5, 126), (118, 128), (118, 172), (122, 174), (122, 180), (116, 181), (115, 172)], 40, at=c, obj=O, dens=0.9, smooth=30, cuts=(4,))
        a, q = np.meshgrid(np.linspace(0, TAU, 41), np.linspace(1, 0, 8), indexing="ij")
        X, Y = 116 * q * np.cos(a), 116 * q * np.sin(a)
        m.grid("concrete", np.stack([X, Y, 165 + 4 * fbm(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), 40, 6, 3).reshape(X.shape) + 9 * np.exp(-((q * 116 - 19) / 16) ** 2)], -1) + c, np.stack([X, Y], -1), None, flip=True, obj=O, dens=0.8, smooth=70)
    r = rng(8)
    for y in np.linspace(-WIDE + 60, WIDE - 60, 13):                 # the cloth is laced to the bar behind
        t = np.linspace(0.12 * PI, 1.88 * PI, 15)
        c = BACK + V3(0, y + r.normal(0, 9), -8)
        m.tube("lace", c + np.stack([20 * np.sin(t), 5 * np.cos(t), 20 * np.cos(t) + 3], 1), 2.6, 7, obj=O, dens=0.8)


def lamp(m):
    # a line from bar to bar carries it; the lead goes back along the line and down one pole
    a, b = BACK + V3(8, 0, -24), FRONT + V3(-10, 0, -28)
    t = np.linspace(0, 1, 40)[:, None]
    P = a + (b - a) * t - V3(0, 0, 150) * np.sin(PI * t)
    m.tube("line", P, 2.6, 7, obj=O, dens=0.6)
    j = int(np.argmin(np.abs(P[:, 0] - BULB[0])))
    top = P[j]
    back = P[:j - 4][::-1]
    w = np.arange(len(back))
    q = np.concatenate([spline(np.array([BULB + V3(0, 0, 92), BULB + V3(2, 1, 120), top + V3(-4, 3, -10), top + V3(-60, 4, 2)], float), 14), back + V3(0, 5, 3) + 2.5 * np.stack([0 * w, np.sin(w * 0.9), np.cos(w * 0.9)], 1)])
    m.tube("lead", q, 3.4, 8, obj=O, dens=0.7)
    e = q[-1]
    q = spline(np.array([e, e + V3(-16, -60, 8), V3(BACK[0] + 4, -540, BACK[2] - 26), V3(BACK[0] + 6, -1010, BACK[2] - 28), V3(PX - 40, -1040, BACK[2] - 70), V3(PX - 23, -1062, 2200), V3(PX - 24, -1064, 1200), V3(PX - 24, -1062, 340), V3(PX - 138, -1040, 176),
                         V3(PX - 160, -1010, 60), V3(PX - 200, -960, 5)], float), 100)
    m.tube("lead", q, 3.4, 8, obj=O, dens=0.6)
    for z in (2050, 1700, 1300, 900, 500):                           # bound to the pole with tape
        m.lathe("tape", [(20.0, -14), (24.5, -13), (24.5, 13), (20.0, 14)], 18, at=V3(PX - 3, -1062, z), obj=O, dens=1.0, smooth=40)
    c = BULB
    m.lathe("socket", [(4, 96), (10, 94), (13, 86), (21, 80), (23, 62), (23, 44), (26, 42), (26, 34), (22, 32), (20, 30)][::-1], 28, at=c, obj=O, dens=1.6, smooth=35)
    m.lathe("lampglass", [(15, 36), (16, 28), (22, 12), (28, -4), (30, -16), (28, -29), (21, -39), (11, -44.5), (0.01, -46)][::-1], 28, at=c, obj=O, dens=0.4, smooth=80)
    prof = [(24, 38), (34, 30), (46, 10), (51, -14), (49, -38), (38, -58), (20, -70), (7, -73)]
    k = spline(np.array(prof, float), 20)
    for i in range(8):
        an = TAU * i / 8 + 0.2
        bent = 1 + (0.07 if i == 2 else 0) * np.exp(-((np.arange(len(k)) - 12) / 3.0) ** 2)
        m.tube("wire", c + np.stack([k[:, 0] * bent * math.cos(an), k[:, 0] * bent * math.sin(an), k[:, 1]], 1), 1.25, 6, obj=O, dens=1.0)
    a = np.linspace(0, TAU, 33)
    for R, z, w in ((26, 38, 2.4), (50.5, -10, 1.3), (43, -50, 1.3), (7, -73, 1.6)):
        m.tube("wire", c + np.stack([R * np.cos(a), R * np.sin(a), 0 * a + z], 1), w, 7, caps=False, obj=O, dens=1.0)


def awning(m):
    cloth(m)
    frame(m)
    lamp(m)


def paint(A):
    A.ao = A.rays(36, 220.0, bias=2.0)
    p, l, q = A.p, A.l, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 420, 1, 4), fbm(p, 70, 2, 5), fbm(p, 6.0, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    c, top, und = q("cloth", "under"), q("cloth"), q("under")
    s, hang = l[:, 0], l[:, 2]
    stripe = np.mod(np.floor((y + WIDE + 1.5 * n3) / STRIPE), 2) < 1
    cream, red = np.array([0.400, 0.355, 0.262], F), np.array([0.235, 0.052, 0.036], F)
    A.lay(c * 1.0, np.where(stripe[:, None], cream, red) * (1 + 0.06 * n1 + 0.05 * n2)[:, None], 0.86)
    fade = np.clip(0.45 + 0.8 * n1 + 0.3 * n2, 0, 1) * top
    A.lay(fade * ~stripe * 0.55, (0.300, 0.105, 0.080), 0.88)                                                                            # summers have bleached the red
    A.h += c * 0.06 * fbm(p, 4.5, 9, 2)
    # seams between the lengths of cloth, hems, stitches
    for y0 in (-660.0, 0.0, 660.0):
        d = y - y0
        A.lay(c * np.exp(-(d / 9.0) ** 2) * 0.35, (0.140, 0.095, 0.070), 0.9)
        A.h += c * 0.9 * sm(9, 7, np.abs(d))
        A.lay(c * (np.abs(np.abs(d) - 6) < 1.0) * (np.mod(x, 9) < 6) * 0.7, (0.330, 0.300, 0.230), 0.9)
    h = np.where(hang > 0, hem(y) - hang, 999.0)
    A.h += c * 0.9 * sm(15, 13, h)
    A.lay(c * (np.abs(h - 12) < 1.1) * (np.mod(y, 9) < 6) * 0.7, (0.330, 0.300, 0.230), 0.9)
    A.lay(c * sm(7, 1, h + 3 * n3) * 0.75, (0.085, 0.070, 0.050), 0.8)                                                                   # the bottom edge is black with years

    def patch(x0, y0, w, h_, turn, col, lines, stitch, rough=0.88):
        """A piece of something else on the cloth, sewn or stuck."""
        a = math.radians(turn)
        u, v = (x - x0) * math.cos(a) + (y - y0) * math.sin(a), -(x - x0) * math.sin(a) + (y - y0) * math.cos(a)
        k = c * sm(0.6, -0.6, np.maximum(np.abs(u) - w / 2, np.abs(v) - h_ / 2) + 1.0 * n3) * (s < 1)
        tone = np.array(col, F) * (1 + 0.10 * n2)[:, None]
        if lines:
            tone = tone * (1 - 0.45 * ((np.mod(u, 22) < 5) | (np.mod(v, 22) < 5)))[:, None]
        A.lay(k, tone, rough)
        A.h += k * 1.1
        if stitch:
            e = np.minimum(w / 2 - np.abs(u), h_ / 2 - np.abs(v))
            along = np.where(w / 2 - np.abs(u) < h_ / 2 - np.abs(v), v, u)
            A.lay(k * (np.abs(e - 6) < 1.2) * (np.mod(along, 13) < 8), (0.420, 0.400, 0.330), 0.9)
            A.h -= k * 0.8 * np.exp(-((e - 6) / 2.0) ** 2)
    patch(60, -470, 230, 190, 7, (0.050, 0.085, 0.165), True, True)
    patch(420, 250, 150, 260, -4, (0.300, 0.285, 0.230), False, True)
    patch(330, 640, 52, 330, 62, (0.210, 0.212, 0.215), False, False, 0.42)
    patch(-250, 480, 50, 210, 96, (0.210, 0.212, 0.215), False, False, 0.42)
    # the weather: streaks towards the front, black mould where it never dries, rust from the bars, what birds leave
    run = fbm(np.stack([x * 0.10, y, 0 * x + s * 3], 1).astype(F), 46, 11, 4)
    A.lay(c * sm(0.05, 0.42, run + 0.25 * n1) * 0.50, (0.130, 0.112, 0.082), 0.85)
    damp = 0.34 * np.exp(-((s - 0.68) / 0.20) ** 2) * (0.7 + n1) + 0.16 * sm(1.0, 1.12, s) + 0.22 * np.exp(-(np.minimum(np.minimum(np.abs(y + 660), np.abs(y)), np.abs(y - 660)) / 26) ** 2)
    speck = fbm(p, 9, 12, 5)
    mould = sm(0.10, 0.80, 0.75 * speck + 0.55 * fbm(p, 60, 13, 4) + damp)
    A.lay(c * mould * 0.85, np.array([0.040, 0.043, 0.030], F) * (1 + 0.2 * n3)[:, None], 0.88)
    A.lay(c * sm(0.30, 0.46, speck + 0.45 * damp) * 0.40, (0.030, 0.032, 0.022), 0.9)
    for s0, w in ((0.0, 0.035), (1.0, 0.030)):
        A.lay(c * np.exp(-((s - s0) / w) ** 2) * sm(-0.1, 0.4, n2 + 0.4 * run) * 0.65, (0.160, 0.066, 0.026), 0.88)
    r = rng(21)
    for _ in range(5):
        cx, cy, R = r.uniform(-450, 700), r.uniform(-1000, 1000), r.uniform(9, 17)
        d = np.hypot((x - cx) * 0.6, y - cy) + 5 * n3 + 6 * n2
        A.lay(top * sm(R, R - 3, d) * 0.85, (0.420, 0.415, 0.380), 0.8)
    A.lay(und * 0.25, (0.110, 0.080, 0.058), 0.9)
    A.lay(und * sm(0.7, 0.2, A.ao) * 0.35, (0.050, 0.043, 0.032), 0.9)
    # it rains: dark and shining where the water stands and along the hem
    wet = c * np.clip(sm(-0.2, 0.35, n1 + 0.4 * run + 0.9 * np.exp(-((s - 0.66) / 0.25) ** 2) - 0.1) + sm(1.0, 1.3, s), 0, 1)
    A.c *= (1 - 0.38 * wet)[:, None]
    A.lay(wet * top * 0.9, None, 0.24)
    A.lay(wet * und * 0.6, None, 0.50)
    A.lay(q("drop") * 1.0, (0.340, 0.350, 0.350), 0.05)
    # tubes: zinc gone dull, rust at the joints, a pole that was painted green once
    b = q("bar", "pole", "clamp", "bolt")
    A.lay(b * 1.0, np.array([0.250, 0.250, 0.245], F) * (1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.56, 0.6)
    gr = q("pole") * sm(-0.30, -0.12, n2 + 0.5 * n3 + 0.10)
    A.lay(gr, np.array([0.030, 0.070, 0.045], F) * (1 + 0.12 * n2)[:, None], 0.55, 0.0)
    A.h += gr * 0.12
    ru = b * sm(0.10, 0.36, n2 + 0.4 * n3 + 0.30 * q("clamp", "bolt") + 0.35 * sm(330, 100, z) + 0.2 * sm(0.6, 0.3, A.ao))
    A.lay(ru * 0.92, np.array([0.115, 0.046, 0.020], F) * (1 + 0.30 * n3)[:, None], 0.88, 0.05)
    A.h += ru * 0.15 * n3
    A.lay(q("tin") * 1.0, np.array([0.300, 0.300, 0.295], F) * (1 + 0.1 * n2)[:, None], 0.5, 0.7)
    an = np.arctan2(y - np.sign(y) * 1068, x - PX) * 118
    lab = q("tin") * (z > 14) * (z < 168) * sm(0.45, 0.25, fbm(np.stack([an, z, y * 0.01], 1).astype(F), 50, 31, 3) + 0.1)
    A.lay(lab, np.array([0.300, 0.290, 0.250], F) * (1 + 0.05 * n2)[:, None], 0.75, 0.0)
    A.lay(lab * (np.abs(z - 92) < 34), (0.050, 0.075, 0.130), 0.75)
    im = np.zeros((700, 2600), F)
    words(im, 10, "WHITE GLOSS", 130, 42, 26, FIRA % "Bold", "ms", gap=1.0)
    words(im, 10, "5 litres, for wood and metal", 130, 56, 9, FIRA % "Regular", "ms")
    k = np.where(lab > 0.5)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, an[k] + 130, 92 + 35 - z[k])
    A.lay(w * 0.9, (0.420, 0.410, 0.370), 0.75)
    A.lay(q("tin") * sm(0.0, 0.35, n2 + 0.4 * sm(60, 0, z)) * 0.8, (0.110, 0.045, 0.020), 0.9, 0.0)
    drip_ = q("tin") * sm(0.12, 0.25, fbm(np.stack([an, z * 0.12, y * 0.01], 1).astype(F), 16, 33, 3)) * sm(90, 176, z)
    A.lay(drip_ * 0.95, (0.480, 0.475, 0.450), 0.5, 0.0)
    A.lay(q("concrete") * 1.0, np.array([0.170, 0.163, 0.148], F) * (1 + 0.15 * n3 + 0.1 * n2)[:, None], 0.35)
    A.lay(q("lace") * 1.0, np.array([0.210, 0.185, 0.130], F) * (1 + 0.2 * n3)[:, None], 0.9)
    A.lay(q("line") * 1.0, np.array([0.050, 0.110, 0.150], F) * (1 + 0.2 * n3)[:, None], 0.8)
    A.lay(q("lead", "socket", "tape") * 1.0, np.array([0.018, 0.018, 0.019], F) * (1 + 0.15 * n2)[:, None], 0.55)
    A.lay(q("wire") * 1.0, np.array([0.260, 0.255, 0.240], F) * (1 + 0.1 * n2)[:, None], 0.45, 0.8)
    A.lay(q("wire") * sm(0.0, 0.3, n2 + 0.5 * n3) * 0.8, (0.110, 0.045, 0.020), 0.85, 0.1)
    met = b | q("tin", "lead", "socket")
    A.lay(met * sm(0.0, 0.4, n1 + 0.3 * n3 + 0.3) * 0.55, None, 0.22)                                                                   # wet too
    A.r = np.clip(A.r, 0.05, 1)


def drip():
    """One drop to a card; all its corners lie at the place on the hem where it lets go, the material does the rest."""
    import td_crypt31_build as B
    import td_pool28_fall as W
    B.OUT = W.B.OUT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "story37"))
    r = rng(12)
    at = []
    for i in range(44):
        y = r.uniform(-WIDE + 15, WIDE - 15) if i % 3 else r.choice([-880.0, -660.0, -440.0, 372.0, 660.0, 0.0]) + r.normal(0, 6)
        at.append(((FRONT[0] + 26 + r.normal(0, 8)) / 1000, -y / 1000, (FRONT[2] - float(hem(np.array(y))) - 10) / 1000))
    one = W.cards(np.array(at), -r.uniform(0.7, 1.3, len(at)), r.uniform(0, 1, len(at)), "Drip")
    B.write("SM_Story37_AwningDrip", [one])


GROUPS = {"Awning": (awning, paint, 2048, 2048, 220.0, 700)}

if __name__ == "__main__":
    drip()
