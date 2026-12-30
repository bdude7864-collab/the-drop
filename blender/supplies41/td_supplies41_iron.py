"""THE DROP - mission 4.1: the old signal of Brendan Shaft. Pull_Frame, Pull_Handle and Wire at its foot, Bell and Bell_Hammer in the crypt above, the board with the code. td_supplies41_gear.py runs it.
Millimetres; Unreal's +y is -y here. All of it hangs on a wall: the origin is the middle of the plate, +x looks out of the wall.

The rod of the handle runs through the frame's two eyes, 75 from the wall. The hammer's axle lies in the bell's own frame at (32, 108, -115), which in Unreal is (3.2, -10.8, -11.5) cm; as it is built it hangs
at rest, and a roll of +12 degrees lets it strike the rim."""
import math

import cv2
import numpy as np
from PIL import ImageFont

from td_below22_kit import F, V3, fbm, rot, sm, spline, strap
from td_garage_lib import cells
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Supplies41_"
SLOTS = {"rope": "Wire"}
OUTX = rot((0, 1, 0), 90)                                            # what turns round z turns round x
CLAY = np.array([0.165, 0.135, 0.096], F)
AXLE, GONG, REST = V3(32, 108, -115), V3(0, -20, 30), -7.2


def bolt(m, o, at, turn, k, size=21.0):
    """A bolt with a square head on its washer, both a little crooked."""
    m.lathe("iron", [(0.01, 3.6), (15, 3.4), (16.5, 2.0), (17, -1)][::-1], 22, OUTX, at, obj=o, smooth=35, **k)
    m.box("iron", at + V3(3 + 6.0, 0, 0), (13, size, size), 2.0, M=rot((1, 0, 0), turn), seg=2, obj=o, **k)


# ------------------------------------------------------------------ at the shaft's foot
def pull(m):
    o, k = N_ + "Pull_Frame", dict(dens=1.6)
    z = np.concatenate([np.linspace(-250, -160, 22), np.linspace(-140, 140, 15), np.linspace(160, 250, 22)])
    t = np.clip((np.abs(z) - 160) / 90, 0, 1)
    w = 27 + 11 * np.sin(PI * np.clip(t / 0.95, 0, 1)) ** 1.3 - 27 * t ** 5 + 0.8 * np.sin(z / 17.0)
    w = np.maximum(w, 1.2)
    out = np.concatenate([np.stack([w, z], 1), np.stack([-w, z], 1)[::-1]])
    m.slab("iron", out, [], 8.0, 1.8, lambda p, h: np.column_stack([4 + h + 1.2 * np.sin(p[:, 1] / 60.0), p]), step=11, obj=o, dens=1.6, dens_back=0.1)
    for i, zz in enumerate((-212, -96, 100, 208)):
        bolt(m, o, V3(8 + 1.2 * math.sin(zz / 60.0), (2, -3, 2, -1)[i], zz), (12, 38, 71, 25)[i], k)
    q = np.linspace(0, TAU, 41)
    for zz in (168.0, -168.0):
        m.tube("iron", np.stack([75 + 14.5 * np.cos(q), 14.5 * np.sin(q), zz + 0.8 * np.sin(2 * q)], 1), 6.4 + 0.5 * np.sin(3 * q), 12, caps=False, obj=o, **k)
        x = np.linspace(6, 63, 12)
        m.tube("iron", np.stack([x, 0.8 * np.sin(x / 9), zz + 1.5 * np.sin(x / 20)], 1), np.interp(x, [6, 16, 63], [12.5, 8.6, 7.0]), 12, obj=o, **k)
        s = spline(np.array([[7, 0, zz - 66], [20, 0, zz - 60], [34, 0, zz - 40], [46, 0, zz - 16], [58, 0, zz - 7]], float), 26)        # a stay under each arm, its foot hammered flat
        m.tube("iron", s, np.interp(np.linspace(0, 1, 26), [0, 0.2, 1], [8.0, 5.6, 4.6]), 10, obj=o, **k)
    o = N_ + "Pull_Handle"
    y = np.linspace(-52, 52, 22)
    m.tube("grip", np.stack([0 * y, y, 0 * y], 1), 10.2 + 1.7 * np.cos(y / 52 * PI / 2) ** 2, 18, obj=o, dens=2.0)
    b = spline(np.array([[0, -50, 0], [0, -57, 13], [0, -51, 42], [0, -27, 65], [0, 0, 73], [0, 27, 65], [0, 51, 42], [0, 57, 13], [0, 50, 0]], float), 70)
    m.tube("bow", b, 7.4 + 0.4 * np.sin(np.arange(70) * 0.5), 14, obj=o, dens=1.8)
    m.lathe("iron", [(6, 66), (10.5, 69), (11.5, 76), (10, 84), (6.4, 88)], 18, obj=o, smooth=60, dens=1.8)
    m.tube("iron", [[0, 0, 74], [0, 0, 180], [0.6, 0.3, 300], [0, 0, 416]], 6.0, 14, obj=o, dens=1.5)
    m.tube("iron", np.stack([0 * q, 10 * np.sin(q), 426 + 10 * -np.cos(q)], 1), 4.4, 10, caps=False, obj=o, dens=1.6)
    o = N_ + "Wire"
    m.tube("rope", [[0, 0, 0], [0, 0, 500], [0, 0, 1000]], 2.0, 10, obj=o, dens=0.05)


# ------------------------------------------------------------------ the bell in the crypt
def bell(m):
    o, k = N_ + "Bell", dict(dens=1.5)
    c = 24.0
    a = np.linspace(0, PI / 2, 7)
    cor = np.concatenate([np.stack([150 - c + c * np.cos(a), 150 - c + c * np.sin(a)], 1), np.stack([-150 + c - c * np.sin(a), 150 - c + c * np.cos(a)], 1), np.stack([-150 + c - c * np.cos(a), -150 + c - c * np.sin(a)], 1), np.stack([150 - c + c * np.sin(a), -150 + c - c * np.cos(a)], 1)])
    edge = []
    for p, q in zip(cor, np.roll(cor, -1, 0)):
        n = max(1, int(np.linalg.norm(q - p) / 12))
        edge += [p + (q - p) * i / n for i in range(n)]
    edge = np.array(edge) + rng(4).normal(0, 0.35, (len(edge), 2))
    m.slab("plate", edge, [], 9.0, 2.4, lambda p, h: np.column_stack([4.5 + h, p]), step=9, obj=o, dens=1.5, dens_back=0.1)
    for i, (y, z) in enumerate(((-122, 122), (122, 122), (-122, -122), (126, -60))):
        bolt(m, o, V3(9, y, z), 20 * i + 8, k, 19.0)
    m.lathe("iron", [(24, 8), (24, 12), (15, 16), (10.5, 22), (10, 79.5), (13, 80.4), (0.01, 81.3)], 28, OUTX, GONG, obj=o, smooth=40, **k)
    # a mine's gong is a quarter as deep as it is wide; at half of that it looks like a lid from the front
    prof = [(12, 84), (40, 82.2), (70, 74.1), (95, 59.7), (109, 44.3), (114.5, 29), (115, 24.5), (113.6, 23.4), (111.4, 24.4), (105.5, 40.7), (92, 54.2), (68, 68), (40, 75.9), (12, 77.7)]
    p = spline(np.array(prof, float), 64)
    m.lathe("gong", p, 72, OUTX, GONG, obj=o, dens=1.7, smooth=60, cuts=(34,))
    m.lathe("iron", [(6, 81.3), (17, 84), (18, 85.5), (17, 87.5), (6, 87.9)], 26, OUTX, GONG, obj=o, smooth=40, **k)
    m.box("iron", GONG + V3(92.5, 0, 0), (12, 20, 20), 2.0, M=rot((1, 0, 0), 31), seg=2, obj=o, **k)
    m.lathe("iron", [(5.4, 96.5), (5.4, 104.5), (4, 105.9), (0.01, 106.3)], 14, OUTX, GONG, obj=o, smooth=35, **k)
    m.lathe("iron", [(17, 8), (17, 13), (11, 17), (9.5, 21.5), (5.2, 21.6), (5.2, 44), (8.5, 44.4), (8.5, 48), (4, 50), (0.01, 50.4)], 24, OUTX, V3(0, AXLE[1], AXLE[2]), obj=o, smooth=35, **k)
    m.lathe("iron", [(12, 8.6), (12, 11.6), (5.0, 11.8), (4.6, 9.0)], 20, OUTX, V3(0, 58, -133), obj=o, smooth=30, **k)                 # the bush of the hole that the wire comes out of
    q = spline(np.array([[2, 58, -133], [14, 58, -133], [24, 66, -136], [30, 88, -141], [32, 103, -139.5]], float), 26)
    m.tube("lead", q, 1.5, 7, obj=o, dens=2.0)
    e = np.linspace(0, 3.2 * TAU, 50)
    m.tube("lead", np.stack([18 + 0.55 * e, 59.5 + 0.9 * e * 0.4 + 3.0 * np.cos(e), -133.6 + 3.0 * np.sin(e)], 1), 1.1, 6, obj=o, dens=2.0)
    o = N_ + "Bell_Hammer"
    T = rot((1, 0, 0), REST)                                         # away from the rim, to the reader's right
    f = lambda P: np.asarray(P, float) @ T.T                         # noqa: E731
    m.lathe("iron", [(5.6, -9), (11.5, -9), (12.5, -7.5), (12.5, 7.5), (11.5, 9), (5.6, 9)], 24, OUTX, obj=o, smooth=35, **k)
    z = np.linspace(9, 84, 20)
    strap(m, o, "spring", f(np.stack([0 * z - 2, 2.4 * np.sin((z - 9) / 75 * PI), z], 1)), (1, 0, 0), np.interp(z, [9, 30, 84], [15, 13, 10]), 1.7, 2.0)
    m.box("iron", f(V3(-2, 0, 16)), (17, 7, 14), 1.6, M=T, seg=2, obj=o, **k)
    m.lathe("iron", [(0.01, -17), (6, -16.5), (8.5, -13), (11.5, -8), (13, 0), (12, 6), (8.5, 10.5), (4, 12.5), (0.01, 13)], 24, T, f(V3(-2, 0, 100)), obj=o, smooth=60, dens=2.0)
    m.box("iron", f(V3(0, 0, -19)), (5, 11, 24), 2.0, M=T, seg=2, obj=o, **k)


def iron(m):
    pull(m)
    bell(m)


def rust(A, k, n1, n2, n3):
    """Old iron that has long stopped rusting: scale and flakes, dark and brown."""
    A.lay(k * 1.0, np.array([0.092, 0.047, 0.026], F) * (1 + 0.20 * n2 + 0.20 * n3 + 0.10 * n1)[:, None], 0.86)
    A.lay(k * sm(0.05, 0.35, n2 + 0.4 * n3) * 0.7, np.array([0.155, 0.074, 0.034], F) * (1 + 0.25 * n3)[:, None], 0.92)
    A.lay(k * sm(0.02, 0.30, -n2 + 0.3 * n3) * 0.75, (0.040, 0.030, 0.025), 0.74, 0.25)
    f = cells(A.p, 5.5, 9)
    A.h += k * (0.38 * n3 + 0.55 * n2 + 0.22 * (np.mod(f[2] * 7.7, 1) > 0.6) * sm(0.05, 0.3, f[1] - f[0]))


def paint(A):
    A.ao = A.rays(40, 40.0, bias=0.9)
    p, q, nn = A.p, A.on, A.n
    n1, n2, n3 = fbm(p, 95, 1, 4), fbm(p, 17, 2, 5), fbm(p, 1.7, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.03, 0.02), 0.85)
    rust(A, q("iron", "plate", "bow", "grip", "spring", "lead", "rope"), n1, n2, n3)
    # hands: a hundred thousand signals have kept the grip bright
    s1, s2 = A.lines(5, 260, (3, 40), 1.0, 0.4), A.lines(6, 80, (4, 25), 2.0, 0.4)
    bright = np.clip(q("grip") * (1.05 - 0.55 * sm(38, 50, np.abs(p[:, 1])) + 0.30 * n2) + q("bow") * sm(44, 8, p[:, 2] + 8 * n2) * 0.8, 0, 1)
    bright = bright * sm(-0.55, -0.25, n2 + 0.4 * n3)
    A.lay(bright, np.array([0.330, 0.316, 0.292], F) * (1 + 0.08 * n2)[:, None], 0.34 + 0.08 * n2, 0.95)
    A.h *= 1 - 0.85 * bright
    A.lay(bright * s1 * 0.5, (0.42, 0.41, 0.385), 0.42, 0.95)
    A.lay(bright * sm(0.12, 0.4, n3 + 0.5 * n2) * 0.45, (0.110, 0.070, 0.045), 0.7, 0.3)
    # where the rod has run in the eyes, and the spring's blue back
    rod = q("iron") & A.of(N_ + "Pull_Handle") & (p[:, 2] > 200) & (p[:, 2] < 400)
    A.lay(rod * 0.55 * sm(-0.2, 0.3, n2), (0.225, 0.205, 0.180), 0.45, 0.85)
    A.lay(q("spring") * sm(-0.1, 0.3, n2 + 0.3 * n3) * 0.7, (0.085, 0.086, 0.095), 0.5, 0.75)
    # bronze: brown-gold where it was struck and rubbed, dark, and green in what ran off
    g = q("gong")
    r = np.hypot(p[:, 1] - GONG[1], p[:, 2] - GONG[2])
    a = np.arctan2(p[:, 2] - GONG[2], p[:, 1] - GONG[1])
    A.lay(g * 1.0, np.array([0.165, 0.106, 0.052], F) * (1 + 0.12 * n1 + 0.10 * n2)[:, None], 0.52 + 0.07 * n2, 0.80)
    A.lay(g * sm(-0.05, 0.4, n1 + 0.5 * n2) * 0.65, (0.075, 0.052, 0.032), 0.60, 0.6)
    A.h += g * (0.012 * np.sin(r * TAU / 1.7) + 0.08 * n3 + 0.10 * n2)
    run = fbm(np.stack([p[:, 1], p[:, 2] * 0.14, 0 * r], 1).astype(F), 10, 7, 4)
    A.lay(g * sm(0.08, 0.36, run + 0.25 * n1 + 0.3 * sm(88, 114, r)) * 0.60, np.array([0.105, 0.190, 0.150], F) * (1 + 0.2 * n3)[:, None], 0.88, 0.1)
    A.lay(g * s2 * 0.6, (0.330, 0.220, 0.105), 0.4, 0.95)
    hit = np.exp(-((np.mod(a - math.atan2(-15 - 30, 108 + 20) + PI, TAU) - PI) * 115 / 11) ** 2) * sm(98, 112, r)
    A.lay(g * hit * 0.9, (0.370, 0.255, 0.130), 0.36, 0.95)
    # whitewash: thirteen coats, thick in every corner, let go in shells where the iron has moved under it
    bl = A.of(N_ + "Bell") | A.of(N_ + "Bell_Hammer")
    low = fbm(p, 62, 11, 5) + 0.45 * fbm(p, 15, 12, 5) + 0.12 * n3
    keep = low + 0.55 * sm(0.80, 0.35, A.ao) + 0.22 * q("plate") - 0.17 * g * sm(0.2, 0.9, nn[:, 0]) - 0.50 * hit * g - 0.60 * A.of(N_ + "Bell_Hammer") * sm(60, 95, p[:, 2]) - 0.35 * q("spring", "lead")
    f = cells(p + 6 * np.stack([fbm(p, 20, 13 + i, 3) for i in range(3)], 1), 13.0, 15)
    crack = sm(0.045, 0.006, f[1] - f[0]) * sm(-0.10, 0.30, n1 + 0.5 * n2)
    gone = 0.24 * (np.mod(f[2] * 5.37, 1) - 0.5)                    # it goes shell by shell
    w1, w2 = bl * sm(-0.045, -0.015, keep + gone), bl * sm(0.115, 0.145, keep + 0.8 * gone)
    A.lay(w1, np.array([0.290, 0.260, 0.205], F) * (1 + 0.06 * n2 + 0.05 * n3)[:, None], 0.90, 0.0)                                      # the first coats, yellow with age
    A.lay(w2, np.array([0.430, 0.412, 0.362], F) * (1 + 0.04 * n2 + 0.03 * n3)[:, None], 0.92, 0.0)
    A.h = np.where(w1 > 0.5, A.h * 0.25, A.h) + 0.75 * w1 + 0.95 * w2 + w2 * (0.25 * n2 + 0.16 * n3)
    A.lay(np.maximum(w1, w2) * crack * 0.55, (0.150, 0.125, 0.095), 0.92)
    A.h -= np.maximum(w1, w2) * crack * 0.55
    w = np.maximum(w1, w2)
    A.lay(w * sm(0.05, 0.45, fbm(np.stack([p[:, 1], p[:, 2] * 0.12, p[:, 0]], 1).astype(F), 9, 17, 4) + 0.2 * n1) * 0.45, (0.235, 0.150, 0.085), 0.9)                     # rust has bled through
    A.lay(w * sm(0.05, 0.5, n1 + 0.5 * n2) * 0.35, (0.300, 0.285, 0.245), 0.92)
    A.lay(sm(0.62, 0.22, A.ao + 0.06 * n2) * np.where(w > 0.5, 0.45, 0.70), (0.040, 0.030, 0.022), 0.92, 0.0)
    fr = A.of(N_ + "Pull_Frame") | A.of(N_ + "Pull_Handle")
    A.lay(fr * (1 - bright) * sm(0.30, 0.95, nn[:, 2]) * np.clip(0.5 + n2, 0, 1) * 0.45, CLAY * 1.1, 0.95, 0.0)
    A.r = np.clip(A.r, 0.30, 1)


# ------------------------------------------------------------------ the board
BW, BH = 420.0, 560.0
SCREWS = ((-188, 256), (188, 256), (-188, -256), (188, -256), (0, 262), (0, -262))
FACE = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"


def board(m):
    o = N_ + "Code"
    y, z = np.meshgrid(np.concatenate([np.linspace(-210, -200, 6), np.linspace(-192, 192, 38), np.linspace(200, 210, 6)]), np.concatenate([np.linspace(-280, -270, 6), np.linspace(-262, 262, 50), np.linspace(270, 280, 6)]), indexing="ij")
    e = np.minimum(210 - np.abs(y), 280 - np.abs(z))
    x = 4.2 - 4.0 * (1 - np.sqrt(np.clip(1 - (np.clip(9 - e, 0, 9) / 9) ** 2, 0, 1))) + 2.6 * np.cos(y / 210 * PI / 2) * np.cos(z / 280 * PI / 2)
    x += 1.1 * fbm(np.stack([y, z, 0 * y], -1).reshape(-1, 3), 190, 3, 3).reshape(y.shape) * sm(0, 40, e)
    for sy, sz in SCREWS:
        x -= 2.2 * np.exp(-((y - sy) ** 2 + (z - sz) ** 2) / 30.0 ** 2) * sm(0, 14, e)
    P = np.stack([x, y, z], -1)
    m.grid("front", P, np.stack([y, z], -1), np.stack([y, z, e], -1), flip=False, obj=o, dens=1.0, smooth=60)
    m.grid("back", np.stack([np.minimum(x - 0.6, 0.4 * np.ones_like(x)), y, z], -1)[::5, ::5], np.stack([-y, z], -1)[::5, ::5], None, flip=True, obj=o, dens=0.05, smooth=60)
    for i, (sy, sz) in enumerate(SCREWS):
        m.lathe("screw", [(0.01, 3.6), (4.5, 3.3), (7.4, 1.4), (8.0, -1.5)][::-1], 20, OUTX, V3(2.6, sy, sz), obj=o, smooth=50, dens=2.0)


def lettering(px):
    im = np.zeros((int(BH * px), int(BW * px)), F)

    def line(text, x0, x1, base, high, middle=False):
        """As large as fits between x0 and x1 and under this height of a capital."""
        f = ImageFont.truetype(FACE, 1000)
        size = min((x1 - x0) / (f.getlength(text) / 1000), high / 0.70)
        words(im, px, text, (x0 + x1) / 2 if middle else x0, base, size, FACE, "ms" if middle else "ls")
    for a, w in ((13.0, 4.5), (20.5, 1.2)):
        cv2.rectangle(im, (int(a * px), int(a * px)), (int((BW - a) * px), int((BH - a) * px)), 1.0, int(w * px))
    line("BRENDAN SHAFT", 48, BW - 48, 88, 44, True)
    line("CODE OF SIGNALS", 70, BW - 70, 134, 29, True)
    im[int(151 * px):int(154.5 * px), int(44 * px):int((BW - 44) * px)] = 1
    for i, (n, t) in enumerate((("1", "STOP"), ("1", "WHEN AT REST: RAISE"), ("2", "LOWER"), ("3", "MEN"))):
        b = 208 + 64 * i
        line(n, 52, 82, b, 40)
        line(t, 104, BW - 40, b, 34)
    im[int(425 * px):int(428.5 * px), int(44 * px):int((BW - 44) * px)] = 1
    line("ANSWER EVERY SIGNAL", 46, BW - 46, 482, 34, True)
    return im


def paint_board(A):
    p, l, q = A.p, A.l, A.on
    y, z = p[:, 1], p[:, 2]
    Q = np.stack([0 * y, y, z], 1).astype(F)
    n1, n2, n3 = fbm(Q, 150, 1, 4), fbm(Q, 26, 2, 5), fbm(Q, 1.8, 3, 4)
    fr = q("front")
    A.lay(np.ones(A.k), (0.05, 0.03, 0.02), 0.9)
    A.lay(fr * 1.0, np.array([0.470, 0.458, 0.415], F) * (1 + 0.03 * n1 + 0.02 * n2)[:, None], 0.47 + 0.04 * n2)
    A.h += fr * 0.10 * n2
    px = 8.0
    k = np.where(fr)[0]
    w = np.zeros(A.k, F)
    w[k] = read(lettering(px), px, y[k] + BW / 2, BH / 2 - z[k])
    A.lay(sm(0.35, 0.65, w) * 0.97, (0.016, 0.016, 0.018), 0.45)
    A.h += w * 0.05
    # it has cracked like old china; brown water stands in the cracks
    f = cells(Q, 44.0, 5)
    cr = sm(0.030, 0.004, f[1] - f[0]) * sm(0.02, 0.35, n1 + 0.3 * n2 + 0.30 * np.exp(-(np.minimum(210 - np.abs(y), 280 - np.abs(z)) / 60) ** 2))
    A.lay(fr * cr * 0.65, (0.135, 0.080, 0.045), 0.7)
    # chips: at every screw, along the rim, two large ones where something fell against it
    d = np.min(np.stack([np.hypot(y - a, z - b) for a, b in SCREWS]), 0)
    e = l[:, 2]
    big = np.maximum(1.05 - np.hypot((y - 128) / 34, (z + 34) / 22), 1.05 - np.hypot((y + 176) / 20, (z - 120) / 38))
    ang = fbm(Q, 11, 7, 4) + 0.35 * fbm(Q, 4, 8, 3)
    c = np.maximum.reduce([1.0 - d / 27.0, 0.72 - e / 11.0, 0.75 * big]) + 0.55 * ang
    ground, steel = fr * sm(0.36, 0.40, c), fr * sm(0.52, 0.57, c)
    A.lay(ground, np.array([0.018, 0.020, 0.030], F) * (1 + 0.2 * n3)[:, None], 0.40)                                                    # the dark first coat
    A.lay(steel, np.array([0.120, 0.055, 0.028], F) * (1 + 0.35 * n3 + 0.25 * n2)[:, None], 0.92)
    A.lay(steel * sm(0.0, 0.3, n2 + 0.5 * n3) * 0.6, (0.190, 0.092, 0.040), 0.95)
    A.h -= 0.45 * ground + 0.35 * steel - steel * 0.35 * n3
    halo = fr * (1 - ground) * sm(0.05, 0.36, c)
    A.lay(halo * 0.45, (0.300, 0.205, 0.120), 0.55)                                                                                     # rust has crept in under the enamel
    A.h += halo * 0.16
    # and has run down from each of them
    run = np.zeros(A.k, F)
    r = rng(8)
    for a, b, lg, wd in [(sy, sz, r.uniform(80, 210), r.uniform(4, 8)) for sy, sz in SCREWS[:2] + SCREWS[4:5]] + [(120, -50, 150, 9), (136, -46, 110, 5), (-176, 88, 170, 8), (-60, 268, 90, 4), (92, 268, 140, 5)]:
        t = np.clip((b - z) / lg, 0, 1)
        run = np.maximum(run, (z < b) * (z > b - lg) * np.exp(-((y - a - 3.0 * n1 - 1.2 * n2) / (wd * (1 - 0.5 * t))) ** 2) * (1 - t) ** 0.7)
    A.lay(fr * (1 - ground) * run * np.clip(0.65 + 0.7 * n2, 0, 1) * 0.60, (0.215, 0.118, 0.060), 0.62)
    # mud that stood up to a third of it, and has dried and been wiped a little by somebody who wanted to read it
    top = -93 + 11 * n1 + 5 * n2
    mud = sm(top + 5, top - 9, z)
    thick = np.clip(0.60 + 0.55 * n2 + 0.35 * n3 + 0.45 * sm(-150, -275, z), 0, 1)
    wipe = sm(0.10, 0.55, fbm(np.stack([0 * y, y * 0.16, z], 1).astype(F), 15, 21, 3) + 0.55 * np.exp(-((z + 192) / 26) ** 2))
    A.lay(fr * mud * thick * (1 - 0.80 * wipe) * 0.88, CLAY * (1.0 + 0.22 * n3 + 0.12 * n2)[:, None], 0.94)
    A.lay(fr * mud * 0.22, CLAY * 0.95, 0.85)
    A.lay(fr * np.exp(-((z - top) / 2.2) ** 2) * 0.55, CLAY * 0.8, 0.92)
    A.h += fr * mud * thick * (1 - 0.8 * wipe) * (0.45 + 0.3 * n3)
    A.lay(fr * sm(0.05, 0.5, n1 + 0.5 * n2) * 0.18, (0.285, 0.262, 0.215), 0.7)
    s1 = A.lines(5, 160, (5, 60), 1.0, 0.4)
    A.lay(fr * s1 * 0.30, (0.270, 0.250, 0.215), 0.6)
    A.lay(fr * sm(6, 0, e) * 0.35, (0.110, 0.070, 0.045), 0.85)
    s = q("screw")
    A.lay(s * 1.0, np.array([0.125, 0.060, 0.030], F) * (1 + 0.3 * n3)[:, None], 0.9)
    sy, sz = np.array(SCREWS)[:, 0], np.array(SCREWS)[:, 1]
    j = np.argmin(np.hypot(y[:, None] - sy[None], z[:, None] - sz[None]), 1)
    t = 0.7 * j + 0.3
    slot = np.abs((y - sy[j]) * np.sin(t) + (z - sz[j]) * np.cos(t)) < 0.9
    A.lay(s * slot, (0.025, 0.018, 0.014), 0.95)
    A.h -= s * slot * 1.2
    A.lay(s * sm(0.1, 0.4, n3 + 0.4 * n2) * 0.4, (0.400, 0.385, 0.340), 0.6)
    A.ao = np.maximum(A.ao, 0.8)
    A.r = np.clip(A.r, 0.38, 1)


GROUPS = {"Iron": (iron, paint, 2048, 2048, 40.0, 700), "Code": (board, paint_board, 2048, 2048, 30.0, 1e9)}
