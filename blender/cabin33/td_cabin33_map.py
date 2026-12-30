"""THE DROP - mission 3.3 "Finding Lena": what she has written and drawn. The map on the table (set Map, with the enamelled staff of the channel), and the sheet for the jam labels: a printed label and ten digits in pencil,
out of which M_Cabin33_Label puts the number of custom primitive data 0. td_cabin33_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math
import os

import cv2
import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, spline
from td_pool28_notes import HAND, pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Cabin33_"
HAND.update({"!": ".07,1.0 .06,.28;.06,.04 .08,.07|.17", "?": "~.03,.78 .16,1.0 .36,.90 .34,.66 .18,.50 .18,.28;.18,.04 .20,.07|.42", "X": ".02,1.0 .44,.0;.44,1.0 .0,.0|.47", "Z": ".03,.97 .44,1.0;.44,1.0 .02,.02;.02,.02 .46,.0|.49",
             "z": ".03,.49 .34,.50;.34,.50 .02,.02;.02,.02 .36,.0|.39"})
W, H = 1250.0, 800.0                                                 # the map
SHEETS = [(0, 318, 0, 404), (314, 628, 3, 402), (622, 940, -2, 405), (934, 1250, 2, 400), (3, 316, 398, 800), (312, 630, 396, 798), (624, 938, 400, 800), (932, 1250, 394, 800)]


def the_map(m, o=N_ + "Map"):
    """Eight sheets taped together, 1.25 x 0.80 m, lying on the table. Whoever stands to the south of it can read it: its right hand is at -x, its upper edge at Unreal's +y."""
    u, v = np.meshgrid(np.linspace(0, W, 126), np.linspace(0, H, 81), indexing="ij")
    Q = np.stack([u, v, 0 * u], -1).reshape(-1, 3).astype(F)
    n = fbm(Q, 260, 3, 3).reshape(u.shape)
    e = np.minimum(np.minimum(u, W - u), np.minimum(v, H - v))
    corner = np.hypot(np.minimum(u, W - u), np.minimum(v, H - v))
    fold = 1.6 * np.exp(-((u - 625) / 9) ** 2) + 1.2 * np.exp(-((v - 400) / 8) ** 2)
    z = 0.5 + 1.3 * np.clip(n + 0.2, 0, 1) + fold + 9 * sm(80, 0, corner) ** 2 * np.clip(0.4 + 1.5 * fbm(np.stack([np.sign(u - 600), np.sign(v - 400), 0 * u], -1).reshape(-1, 3).astype(F) * 500, 300, 8, 2).reshape(u.shape), 0, 1) + 1.5 * sm(30, 0, e) * np.clip(n, 0, 1)
    P = np.stack([W / 2 - u, -(H / 2 - v), z], -1)                   # Unreal's +y, the upper edge, is -y here
    m.grid("map", P, np.stack([u, -v], -1), np.stack([u, v, 0 * u], -1), flip=True, obj=o, dens=1.0, smooth=70)
    m.grid("under", P - [0, 0, 0.35], np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), flip=False, obj=o, dens=0.12, smooth=70)


def staff(m, o=N_ + "Staff"):
    """An enamelled gauge, 0.42 high, 70 wide; it looks along +x. Its nought is 10 mm above the origin, which is the sole of the channel."""
    m.box("enamel", (-1.0, 0, 210), (3.0, 70, 420), 1.2, obj=o, seg=1, n=(1, 4, 20), dens=1.45)
    for z in (30, 206, 392):
        for y in (-27, 27):
            m.lathe("screw", [(4.6, 0), (4.2, 1.4), (2.0, 2.2), (0.01, 2.3)], 14, rot((0, 1, 0), 90), V3(0.5, y, z), obj=o, dens=1.3)


def drawing(px):
    """Three pictures: graphite, red and blue pencil."""
    size = (int(H * px), int(W * px))
    g, red, blue = np.zeros(size, F), np.zeros(size, F), np.zeros(size, F)
    r = rng(33)

    def stroke(im, q, wide=0.42, dark=0.85, wob=0.5, seed=0, dash=None):
        q, wide = np.asarray(q, float), wide * 1.9
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        n = max(3, int(s[-1] / 1.6))
        t = np.linspace(0, s[-1], n)
        p = np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)
        if wob:
            k = np.stack([t, 0 * t + seed * 31.7, 0 * t], 1).astype(F)
            p = p + wob * np.stack([fbm(k, 26, seed % 89, 3), fbm(k, 26, seed % 89 + 7, 3)], 1)
        hand = 0.78 + 0.35 * fbm(np.stack([t, 0 * t + seed * 11.0, 0 * t], 1).astype(F), 14, 5, 3)
        for i in range(n - 1):
            if dash and (t[i] % (dash[0] + dash[1])) > dash[0]:
                continue
            a, b = (p[i] * px * 16).astype(int), (p[i + 1] * px * 16).astype(int)
            cv2.line(im, tuple(int(v) for v in a), tuple(int(v) for v in b), float(np.clip(dark * hand[i], 0, 1)), max(1, int(round(wide * px))), cv2.LINE_AA, 4)
    # the way: stations of her traverse, from the winze to the edge where she stopped. Places in millimetres on the paper
    way = np.array([(92, 668), (128, 622), (150, 560), (205, 540), (262, 566), (318, 548), (352, 486), (398, 452), (462, 462), (520, 438), (560, 384), (596, 322), (652, 300), (712, 322), (760, 300), (806, 246), (862, 214), (914, 226), (958, 262), (1008, 250), (1046, 208)], float)
    half = np.array([20, 15, 11, 13, 24, 17, 9, 12, 26, 34, 22, 12, 9, 16, 30, 24, 12, 10, 14, 22, 26], float)
    d = np.gradient(way, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    for sg in (-1, 1):
        L = spline(way + side * (half * r.uniform(0.75, 1.25, len(half)))[:, None] * sg, 460)
        L = L + 2.4 * np.stack([fbm(np.stack([L[:, 0], L[:, 1], 0 * L[:, 0] + sg * 90], 1).astype(F), 24, 9 + sg, 4), fbm(np.stack([L[:, 1], L[:, 0], 0 * L[:, 0] + sg * 50], 1).astype(F), 24, 12 + sg, 4)], 1)
        stroke(g, L, 0.85, 0.95, 0.5, 3 + sg)
        stroke(g, L + [0.45, 0.30], 0.50, 0.70, 0.9, 23 + sg)       # gone over twice
        t = np.gradient(L, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = np.stack([-t[:, 1], t[:, 0]], 1) * sg
        for i in range(4, 456, 3):                                  # the rock behind the wall: short slanting lines, thick in some places and none in others
            if r.random() < 0.35 + 0.6 * math.sin(i / 17.0 + sg):
                e = L[i] + out[i] * r.uniform(0.8, 1.6)
                stroke(g, [e, e + out[i] * r.uniform(2.5, 6.0) + t[i] * r.uniform(1.0, 2.6)], 0.30, r.uniform(0.35, 0.65), 0.1, 800 + i)
    stroke(g, way, 0.30, 0.42, 0.0, 9)                               # the traverse itself
    for i, p in enumerate(way):
        a = 2.6
        stroke(g, p + a * np.array([(0, -1.1), (0.95, 0.6), (-0.95, 0.6), (0, -1.1)]), 0.34, 0.9, 0.1, 40 + i)
        cv2.circle(g, tuple(int(v) for v in p * px), max(1, int(0.4 * px)), 0.9, -1, cv2.LINE_AA)
        q = p + side[i] * (half[i] + 12.0) * (1 if i % 2 else -1)
        pencil(g, px, str(i + 1), q[0] - 2.6, q[1] + 2.0, 5.6, 60 + i)
        if 0 < i:
            c = (p + way[i - 1]) / 2 + side[i] * (3.2 if i % 3 else -5.0)
            if np.linalg.norm(p - way[i - 1]) > 52:
                pencil(g, px, "%.1f" % (np.linalg.norm(p - way[i - 1]) / 5), c[0], c[1], 3.8, 90 + i, press=0.6)
    # two side passages that go nowhere
    for q, w in ((np.array([(462, 470), (478, 530), (520, 566), (566, 560)], float), 8), (np.array([(712, 322), (736, 372), (724, 418)], float), 6)):
        c = spline(q, 90)
        t = np.gradient(c, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        n = np.stack([-t[:, 1], t[:, 0]], 1) * (w * (1 - 0.55 * np.linspace(0, 1, 90)))[:, None]
        for sg in (-1, 1):
            stroke(g, c[8:] + sg * n[8:], 0.5, 0.8, 0.9, 120 + w + sg)
        stroke(g, c[8:], 0.25, 0.35, 0.0, 130 + w, (3, 2.5))
    # water: short level lines, in blue
    for c, a, b in (((486, 452), 40, 20), ((778, 280), 34, 19), ((250, 566), 20, 11)):
        for i in range(34):
            y = c[1] + r.uniform(-b, b)
            lim = a * math.sqrt(max(0.0, 1 - ((y - c[1]) / b) ** 2))
            x = c[0] + r.uniform(-lim, lim * 0.7)
            stroke(blue, [(x, y), (x + r.uniform(4, 9), y + r.normal(0, 0.3))], 0.36, 0.7, 0.2, 200 + i)
        stroke(blue, np.array([(c[0] + a * math.cos(t), c[1] + b * math.sin(t)) for t in np.linspace(0, TAU, 40)]), 0.40, 0.75, 1.5, 240 + int(a))
    # boulders
    for c, n, sp in (((332, 528), 13, 11), ((640, 304), 9, 7), ((596, 344), 8, 7), ((1000, 254), 10, 12)):
        for i in range(n):
            p = np.array(c) + r.normal(0, sp, 2) * [1.4, 0.8]
            k, s = r.integers(4, 7), r.uniform(1.4, 3.6)
            t = np.sort(r.uniform(0, TAU, k))
            q = p + s * np.stack([np.cos(t) * r.uniform(0.8, 1.3, k), np.sin(t) * r.uniform(0.7, 1.1, k)], 1)
            stroke(g, np.concatenate([q, q[:1]]), 0.32, 0.75, 0.1, 300 + i)
    # the winze, and the edge where she let go of a stone: a closed line with its teeth inwards
    for c, a, b, sd in (((78, 690), 17, 13, 1), ((1086, 172), 40, 33, 2)):
        t = np.linspace(0.0, TAU if sd == 1 else TAU * 0.56, 90) + (0 if sd == 1 else 1.05)
        q = np.array(c) + np.stack([a * np.cos(t), b * np.sin(t)], 1) + 1.2 * np.stack([np.sin(3 * t + sd), np.cos(4 * t)], 1)
        stroke(g, q, 0.6, 0.95, 0.4, 400 + sd)
        for i in range(0, 90, 4 if sd == 1 else 5):
            v = np.array(c) - q[i]
            stroke(g, [q[i], q[i] + v / np.linalg.norm(v) * r.uniform(3.4, 5.2)], 0.36, 0.8, 0.1, 420 + i)
    stroke(g, [(1046, 208), (1086, 172), (1128, 132), (1170, 92)], 0.42, 0.75, 0.6, 470, (5, 4))                                        # and from there a line that ends in white paper
    pencil(g, px, "1, 2, 3, 4, 5 3/4", 1066, 246, 9.0, 480)
    pencil(g, px, "?", 1180, 88, 19.0, 481)
    say = [("WINZE  -54 m", 36, 732, 10.0, g), ("low, 0.35", 64, 584, 7.0, g), ("LETTERBOX", 262, 446, 10.5, g), ("keep left", 356, 520, 6.4, g), ("LAKE 2", 470, 528, 12.5, blue), ("LAKE 3", 762, 366, 12.5, blue), ("-61 m", 772, 384, 8.0, blue), ("DW-3", 838, 296, 9.5, red), ("pump", 868, 310, 7.0, red),
           ("air", 572, 268, 9.5, red), ("goes this way", 598, 266, 6.5, red), ("too tight", 576, 588, 6.8, g), ("choked", 690, 446, 6.8, g), ("clay", 196, 516, 6.8, g), ("old timber, do not touch", 876, 288, 6.2, g), ("that is where I stopped", 1000, 318, 8.0, g)]
    for i, (t, x, y, h, im) in enumerate(say):
        pencil(im, px, t, x, y, h, 500 + i, wide=0.42 + 0.062 * h, press=0.96)
    for a, b in (((620, 316), (664, 306)), ((838, 236), (882, 218))):                                                                  # two arrows for the draught
        stroke(red, [a, b], 0.5, 0.8, 0.5, 540)
        v = (np.array(b) - a) / np.linalg.norm(np.array(b, float) - a)
        for sg in (-1, 1):
            stroke(red, [b, np.array(b) - 4.5 * v + sg * 2.2 * np.array([-v[1], v[0]])], 0.45, 0.8, 0.1, 541)
    # sections, with a man in one of them; north; the scale; whose it is
    for i, (x, y, a, b, t) in enumerate(((150, 330, 24, 9, "a  st. 4"), (232, 322, 13, 25, "b  st. 7"), (322, 328, 31, 22, "c  st. 10"), (420, 334, 10, 17, "d  st. 13"))):
        q = np.array([(x + a * math.cos(k) * (1 + 0.10 * math.sin(3 * k + i)), y + b * math.sin(k) * (1 + 0.13 * math.cos(2 * k + i))) for k in np.linspace(0, TAU, 50)])
        stroke(g, q, 0.5, 0.85, 1.0, 560 + i)
        pencil(g, px, t, x - 20, y + b + 15, 6.2, 570 + i)
        for k in range(14):                                          # rock round it: slanting lines
            e = q[(k * 7) % 50]
            v = (e - [x, y]) / np.linalg.norm(e - [x, y])
            stroke(g, [e + v * 1.5, e + v * 1.5 + [3.0, -4.0]], 0.25, 0.45, 0.1, 580 + k)
    x, y = 322, 338
    cv2.circle(g, (int(x * px), int((y - 6.5) * px)), int(1.3 * px), 0.85, max(1, int(0.35 * px)), cv2.LINE_AA)
    for a, b in (((0, -5), (0, 1)), ((0, 1), (-1.6, 6)), ((0, 1), (1.7, 6)), ((0, -3.5), (-2.4, -0.5)), ((0, -3.5), (2.5, -1))):
        stroke(g, [(x + a[0], y + a[1]), (x + b[0], y + b[1])], 0.36, 0.85, 0.1, 600)
    stroke(g, [(1180, 700), (1168, 628)], 0.5, 0.85, 0.2, 610)
    stroke(g, [(1162, 640), (1168, 628), (1177, 638)], 0.5, 0.85, 0.1, 611)
    pencil(g, px, "N", 1163, 622, 6.5, 612)
    stroke(g, [(900, 740), (1100, 740)], 0.5, 0.85, 0.2, 613)
    for i in range(5):
        stroke(g, [(900 + 50 * i, 736), (900 + 50 * i, 744)], 0.45, 0.85, 0.1, 614 + i)
        pencil(g, px, str(10 * i), 896 + 50 * i, 756, 6.0, 620 + i)
    pencil(g, px, "m   1 : 200", 1112, 744, 7.5, 630)
    pencil(g, px, "UPPER VALE   from the winze", 822, 682, 13.0, 631)
    pencil(g, px, "L. Ward   June to January", 824, 706, 8.0, 632)
    # levels of the lake, week by week, in a corner
    pencil(g, px, "LAKE 3", 56, 60, 9.0, 640)
    for i, t in enumerate(("4 Jul   -37.2", "11 Jul  -38.1", "17 Jul  -38.0", "8 Aug   -41.4", "2 Oct   -49.0", "12 Dec  -59.2", "9 Jan   -60.7")):
        pencil(g, px, t, 56, 77 + 13 * i, 7.0, 650 + i, press=0.85)
    stroke(g, [(170, 58), (170, 158), (296, 158)], 0.45, 0.8, 0.3, 660)
    q = np.array([(175, 70), (186, 77), (192, 79), (211, 92), (240, 120), (271, 142), (288, 151)], float)
    stroke(blue, q, 0.45, 0.8, 0.2, 661)
    for p in q:
        stroke(blue, [p - 1.6, p + 1.6], 0.4, 0.9, 0.0, 662)
        stroke(blue, [p + [-1.6, 1.6], p + [1.6, -1.6]], 0.4, 0.9, 0.0, 662)
    for a in range(160):                                             # crumbs of old lines, rubbed out
        c = r.uniform([40, 180], [1000, 700])
        t = r.uniform(0, TAU)
        stroke(g, [c, c + r.uniform(5, 26) * np.array([math.cos(t), math.sin(t)])], 0.35, 0.10, 0.6, 700 + a)
    return g, red, blue


def paint_map(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 240, 1, 4), fbm(p, 32, 2, 5), fbm(p, 1.6, 3, 3)
    A.lay(np.ones(A.k), (0.33, 0.315, 0.262), 0.86)
    mp = q("map")
    u, v = l[:, 0], l[:, 1]
    tone = {0: (0.420, 0.392, 0.318), 1: (0.455, 0.432, 0.362), 2: (0.440, 0.415, 0.340), 3: (0.640, 0.632, 0.590), 4: (0.385, 0.350, 0.270), 5: (0.430, 0.402, 0.330), 6: (0.445, 0.428, 0.365), 7: (0.462, 0.440, 0.372)}      # the last one was put on this winter: it is white
    rim = np.zeros(A.k, F)
    for i, (x0, x1, y0, y1) in enumerate(SHEETS):
        a = 0.004 * math.sin(i * 2.1)
        x, y = u + a * (v - 400), v - a * (u - 600)
        inside = mp & (x > x0) & (x < x1) & (y > y0) & (y < y1)
        A.lay(inside * 1.0, np.asarray(tone[i], F) * (1 + 0.035 * n1 + 0.025 * n2 + 0.03 * n3)[:, None], 0.86)
        e = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
        A.lay(inside * sm(14, 0, e + 5 * n2) * 0.30, (0.270, 0.225, 0.150), 0.88)
        rim = np.maximum(rim, inside * sm(0.7, 0.15, e))
        A.h[inside] = 0.12 * (i % 3)
        if i in (0, 5, 6):                                           # squared paper
            grid = np.maximum(sm(0.28, 0.08, np.abs(np.mod(x, 5) - 2.5)), sm(0.28, 0.08, np.abs(np.mod(y, 5) - 2.5)))
            A.lay(inside * grid * 0.30, (0.235, 0.330, 0.330), 0.86)
        if i in (1, 4):                                              # ruled paper
            A.lay(inside * sm(0.30, 0.08, np.abs(np.mod(y, 8) - 4)) * 0.35, (0.260, 0.300, 0.370), 0.86)
    A.lay(rim * 0.45, (0.180, 0.155, 0.110), 0.88)
    A.h += mp * (0.05 * n3 + 0.25 * n2)
    for x0, x1, y0, y1 in ((306, 326, 40, 95), (306, 326, 300, 352), (616, 636, 60, 118), (616, 636, 320, 372), (927, 947, 90, 150), (927, 947, 310, 360), (60, 118, 391, 411), (220, 280, 391, 411), (400, 462, 391, 411), (560, 604, 391, 411), (700, 762, 391, 411), (860, 916, 391, 411), (1000, 1064, 388, 408), (1160, 1216, 388, 408), (306, 326, 470, 530), (306, 326, 700, 752), (616, 636, 500, 560), (616, 636, 690, 748), (926, 946, 450, 512), (926, 946, 680, 742)):
        t = mp & (u > x0 + 0.8 * n2) & (u < x1 + 0.8 * n2) & (v > y0 + 0.8 * n2) & (v < y1 + 0.8 * n2)
        A.lay(t * 0.55, np.array([0.365, 0.265, 0.120], F) * (1 + 0.10 * n2)[:, None], 0.30)                                               # tape, gone yellow
        A.h += t * 0.10
    for x in (156, 625, 1090):                                       # it has been folded
        A.lay(mp * sm(1.6, 0.2, np.abs(u - x - 1.2 * n2)) * 0.45, (0.230, 0.200, 0.148), 0.9)
        A.h -= mp * 0.4 * sm(2.0, 0.0, np.abs(u - x - 1.2 * n2))
    A.lay(mp * sm(1.6, 0.2, np.abs(v - 400 - 1.0 * n2)) * 0.45, (0.230, 0.200, 0.148), 0.9)
    k = np.where(mp)[0]
    px = 5.0
    for im, col, depth in zip(drawing(px), ((0.032, 0.032, 0.036), (0.330, 0.030, 0.020), (0.022, 0.070, 0.230)), (0.97, 0.92, 0.92)):
        w = np.zeros(A.k, F)
        w[k] = read(im, px, u[k], v[k])
        tooth = np.clip(0.80 + 0.9 * n3, 0.3, 1.0)                   # a pencil only touches the grain of the paper
        A.lay(np.clip(w * 1.25, 0, 1) * tooth * depth, col, 0.60)
    for x, y, R0 in ((236, 226, 41), (1020, 560, 40)):               # a cup has stood there
        d = np.hypot(u - x, v - y)
        A.lay(mp * np.exp(-((d - R0 - 1.2 * n2) / 1.3) ** 2) * np.clip(0.55 + 0.9 * n2, 0, 1) * 0.55, (0.150, 0.085, 0.035), 0.75)
        A.lay(mp * sm(R0, R0 - 4, d) * 0.10, (0.220, 0.150, 0.075), 0.85)
    for x, y in ((1230, 420), (40, 420), (640, 786), (980, 300), (520, 480)):                                                             # her thumbs
        A.lay(mp * np.exp(-(((u - x) / 26) ** 2 + ((v - y) / 34) ** 2)) * np.clip(0.4 + 0.8 * n2, 0, 1) * 0.35, (0.130, 0.110, 0.082), 0.88)
    A.lay(mp * np.exp(-((v - 440 - 0.12 * (u - 600)) / 90) ** 2) * (u < 930) * np.clip(0.35 + 0.8 * n1, 0, 1) * 0.16, (0.180, 0.178, 0.172), 0.85)       # graphite smeared by a sleeve
    # the staff
    e = q("enamel")
    A.lay(e * 1.0, np.array([0.560, 0.560, 0.535], F) * (1 + 0.03 * n2)[:, None], 0.22)
    f = np.where(e & (A.n[:, 0] > 0.7))[0]
    yy, zz = p[f, 1], p[f, 2] - 10.0
    im = np.zeros((int(420 * 8), int(70 * 8)), F)
    red = np.zeros_like(im)
    for c in range(0, 41):
        y0 = int((420 - 10 - c * 10) * 8)
        if c % 2 == 0 and c < 40:
            cv2.rectangle(im, (int(35 * 8), y0 - 80), (int((66 if c % 10 == 0 else 52) * 8), y0), 1.0, -1)
        if c % 5 == 0 and 0 < c < 41:
            words(red if c % 10 == 0 else im, 8, str(c), 18, 420 - 10 - c * 10 + 4.6, 17.0 if c % 10 == 0 else 13.0, FIRA % "Bold")
    for pic, col in ((im, (0.016, 0.016, 0.018)), (red, (0.270, 0.022, 0.016))):
        w = np.zeros(A.k, F)
        w[f] = read(pic, 8, 35 + yy, 410 - zz)
        A.lay(w * 0.97, col, 0.24)
    chip = e * sm(0.37, 0.43, fbm(p, 13, 21, 5) + 0.30 * sm(26, 35, np.abs(p[:, 1])) - 0.05 + 0.25 * np.exp(-(np.hypot(np.abs(p[:, 1]) - 27, np.min(np.abs(p[:, 2][:, None] - np.array([30, 206, 392], F)), 1)) / 7.0) ** 2))
    A.lay(chip * 0.95, (0.026, 0.026, 0.030), 0.45)
    A.lay(chip * sm(0.05, 0.3, n2 + 0.5 * n3) * 0.8, (0.110, 0.050, 0.024), 0.88)
    A.h -= chip * 0.5
    slime_ = e * sm(4, -4, p[:, 2] - 112 - 5 * n2) * 0.45
    A.lay(slime_, (0.070, 0.080, 0.035), 0.32)                       # below the water's level it is green
    A.lay(e * np.exp(-((p[:, 2] - 114 - 4 * n2) / 3.0) ** 2) * 0.45, (0.105, 0.090, 0.050), 0.6)
    A.lay(q("screw") * 1.0, np.array([0.115, 0.062, 0.034], F) * (1 + 0.2 * n2)[:, None], 0.8, 0.1)
    A.lay(sm(0.5, 0.1, A.ao) * 0.4 * ~mp, (0.03, 0.027, 0.02), 0.9)
    A.r = np.clip(A.r, 0.18, 1)


def label_sheet(out):
    """1024 x 512, ten texels to a millimetre: the printed label of 55 x 45 on the left, the digits in cells of 92 x 128 texels on the right, five in a row. The alpha is unused: what is dark is ink."""
    px = 10.0
    Q = np.stack(np.meshgrid(np.arange(1024) / px, np.arange(512) / px, indexing="xy") + (np.zeros((512, 1024)),), -1).reshape(-1, 3).astype(F)
    n = lambda c, s, k=4: fbm(Q, c, s, k).reshape(512, 1024)         # noqa: E731
    paper = np.array([0.560, 0.520, 0.410], F) * (1 + 0.05 * n(20, 1) + 0.04 * n(0.7, 2, 2))[..., None]
    x, y = Q[:, 0].reshape(512, 1024), Q[:, 1].reshape(512, 1024)
    e = np.minimum(np.minimum(x, 55 - x), np.minimum(y, 45 - y))
    paper = paper * (1 - 0.22 * sm(5, 0, e + 2 * n(6, 3)))[..., None]
    line = np.maximum(sm(0.28, 0.12, np.abs(e - 2.6)), sm(0.14, 0.05, np.abs(e - 3.6)))
    for cx, cy in ((3.1, 3.1), (51.9, 3.1), (3.1, 41.9), (51.9, 41.9)):                                                                    # a little berry in every corner
        d = np.hypot(x - cx, y - cy)
        line = np.maximum(line * sm(2.0, 2.4, d), sm(1.7, 1.45, d))
    w = np.zeros((512, 1024), F)
    words(w, px, "PRESERVE", 27.5, 11.0, 4.6, FIRA % "Medium", gap=0.8)
    line = np.maximum(line, w)
    line = np.maximum(line, sm(0.12, 0.04, np.abs(y - 39.0)) * (x > 9) * (x < 46))
    c = paper * (1 - 0.9 * line[..., None] * (x < 55)[..., None]) + np.array([0.200, 0.030, 0.034], F) * (0.9 * line * (x < 55))[..., None]
    for i in range(10):                                              # the digits stand on white: only how dark they are counts
        g = np.zeros((128 * 2, 92 * 2), F)
        pencil(g, 20.0, str(i), 1.7, 10.4, 7.8, 70 + i, wide=0.60)
        g = cv2.resize(g, (92, 128), interpolation=cv2.INTER_AREA)
        a, b = 562 + 92 * (i % 5), 10 + 140 * (i // 5)
        c[b:b + 128, a:a + 92] = np.clip(1.0 - 1.15 * g, 0, 1)[..., None]
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
    cv2.imwrite(os.path.join(out, "T_Cabin33_LabelSheet.png"), (np.clip(s, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))
    print("LabelSheet written", flush=True)


SLOTS = {}
GROUPS = {"Map": (lambda m: (the_map(m), staff(m)), paint_map, 4096, 2048, 30.0, 1400)}
