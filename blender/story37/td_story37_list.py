"""THE DROP - mission 3.7: the nineteen names, typed on two sheets in plastic sleeves and taped to the hoarding, with candles in jars under them. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

The origin lies on the ground at the foot of the hoarding, which is the plane x = 0; everything looks along +x. The middle of the sheets hangs 1.48 m high. Slots List and Flame (the crypt's own flames); the
glass of the jars is a mesh by itself, SM_Story37_ListJars, slot Jar, for the same place."""
import math

import numpy as np

from td_below22_kit import F, V3, fbm, sm
from td_garage_lib import cells
from td_story37_paper import TYPE
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O, J = "SM_Story37_List", "SM_Story37_ListJars"
SLOTS = {"flame": "Flame", "jar": "Jar"}
NAMES = ["ARTHUR WEBB 14", "JOS. PELL", "WM. PELL", "GEO. TRANTER", "SAML. OAKES", "JN. DYSON", "ELI MARSH", "HY. COLLIER", "ALB. NASH", "THOS. NASH", "JAS. BIRTLE", "EDW. SLACK", "FRED. SLACK", "CHAS. HOLROYD",
         "WALTER IMPEY", "D. REES", "IDRIS REES", "PATK. DOYLE", "ISAAC TURLEY"]
SW, SH = 232.0, 318.0                                                # a sleeve; the sheet in it is A4
PLACE = ((-126.0, 1486.0, 1.6), (124.0, 1474.0, -1.2))
JARS = ((96, -262, 33, 88, 40), (150, -150, 36, 100, 22), (84, -58, 31, 78, 52), (168, 44, 36, 100, 60), (92, 138, 34, 92, 30), (146, 246, 32, 84, 12))         # x, y, radius, height, how much candle is left


def sheets(m):
    for i, (y0, z0, turn) in enumerate(PLACE):
        u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 33), indexing="ij")
        n = fbm(np.stack([u * SW, v * SH, 0 * u + 400 * i], -1).reshape(-1, 3), 120, 3, 3).reshape(u.shape)
        out = 2.0 + 2.2 * (1 + n) * (1 - np.abs(u) ** 4) * (1 - np.abs(v) ** 4) + 15 * sm(0.55, 1, u) * sm(0.6, 1, -v) * (i == 1) + 1.0 * np.sin(3 * v + i)
        a = math.radians(turn)
        Y, Z = u * SW / 2, v * SH / 2
        P = np.stack([out, y0 + Y * math.cos(a) - Z * math.sin(a), z0 + Y * math.sin(a) + Z * math.cos(a)], -1)
        L = np.stack([Y, Z, 0 * u + i], -1)
        m.grid("sheet%d" % i, P, L[..., :2], L, flip=False, obj=O, dens=2.4, smooth=75)
        r = rng(20 + i)
        for k, (cy, cz, w, h, t) in enumerate(((-SW / 2 + 6, SH / 2 - 8, 74, 40, 38), (SW / 2 - 6, SH / 2 - 8, 70, 40, -42), (-SW / 2 + 4, -SH / 2 + 10, 76, 40, -36), (SW / 2 - 8, -SH / 2 + 6, 62, 40, 47))):
            if i == 1 and k == 3:                                    # this one has let go
                continue
            p, q = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 5), indexing="ij")
            b = math.radians(t + r.normal(0, 5))
            yy, zz = p * w / 2 * math.cos(b) - q * h / 2 * math.sin(b) + cy, p * w / 2 * math.sin(b) + q * h / 2 * math.cos(b) + cz
            on = sm(5, -9, np.maximum(np.abs(yy) - SW / 2, np.abs(zz) - SH / 2))
            X = 0.7 + 4.2 * on + 0.35 * k + 0.9 * i
            m.grid("tape", np.stack([X, y0 + yy * math.cos(a) - zz * math.sin(a), z0 + yy * math.sin(a) + zz * math.cos(a)], -1), np.stack([p * w / 2, q * h / 2], -1), np.stack([p * w / 2, q * h / 2, 0 * p + k], -1), flip=False, obj=O, dens=1.5, smooth=70)


def candles(m):
    for i, (x, y, R, H, left) in enumerate(JARS):
        c = V3(x, y, 0)
        r = rng(30 + i)
        prof = [(0.01, 1.5), (R - 4, 1.0), (R - 1, 4), (R, 9), (R, H - 20), (R - 1.5, H - 14), (R - 5, H - 10), (R - 5, H - 3), (R - 3.6, H - 1.5), (R - 3.6, H)]
        m.lathe("jar", prof, 28, at=c, obj=J, dens=0.5, smooth=50)
        m.lathe("jar", [(R - 5.4, H), (R - 6.6, H - 4), (R - 6.6, H - 10), (R - 2.8, H - 15), (R - 2, H - 22), (R - 2, 9), (R - 4, 5), (0.01, 4.5)], 28, at=c, obj=J, dens=0.5, smooth=50)
        top = 6 + left
        m.lathe("wax", [(0.01, 5.2), (R - 3.2, 5.2), (R - 2.6, 8), (R - 2.6, top + 2.5), (R - 5, top - 1), (9, top - 3.0), (4, top - 3.6), (0.01, top - 3.4)], 26, at=c, obj=O, dens=1.4, smooth=50)
        m.tube("wick", c + np.array([[0, 0, top - 5], [0.4, 0.2, top + 3], [1.8, 0.6, top + 7.5]]), [0.9, 0.9, 0.7], 6, obj=O, dens=1.5)
        if i != 5:                                                   # one has gone out
            z = top + 18
            m.lathe("flame", [(0.5, z - 13), (2.6, z - 10), (3.8, z - 5), (3.4, z + 1), (2.1, z + 9), (0.8, z + 15), (0.01, z + 18)], 12, at=c + V3(1.8, 0.6, 0), obj=O, dens=0.3)
        else:
            m.lathe("water", [(0.01, top + 1.2), (R - 3.0, top + 1.0)], 24, at=c, obj=O, dens=1.0)
    r = rng(44)
    for _ in range(3):                                               # burnt matches
        a = r.uniform(0, TAU)
        p = V3(r.uniform(190, 230), r.uniform(-200, 220), 1.6)
        d = V3(math.cos(a), math.sin(a), 0) * 21
        m.tube("match", [p - d, p, p + d * 0.9 + V3(0, 0, 1.0)], [1.1, 1.1, 0.8], 5, obj=O, dens=2.0)


def nineteen(m):
    sheets(m)
    candles(m)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 110, 1, 4), fbm(p, 22, 2, 4), fbm(p, 1.6, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    r = rng(9)
    for i in (0, 1):
        s = q("sheet%d" % i)
        u, v = l[:, 0], l[:, 1]
        e = np.maximum(np.abs(u) - 105, np.abs(v) - 148.5)
        A.lay(s * 1.0, (0.330, 0.330, 0.320), 0.16)                                                                                     # the clear rim of the sleeve, the hoarding dull behind it
        page = s * sm(0.4, -0.4, e)
        A.lay(page, np.array([0.600, 0.590, 0.545], F) * (1 + 0.03 * n1 + 0.02 * n3)[:, None], 0.16)
        px = 8.0
        im = np.zeros((int(297 * px), int(210 * px)), F)
        rows = ([("LOW BANK, 21st APRIL 1894", 34, 5.6), ("", 0, 0)] + [(n, 58 + 20.5 * j, 7.6) for j, n in enumerate(NAMES[:10])]) if i == 0 else [(n, 38 + 20.5 * j, 7.6) for j, n in enumerate(NAMES[10:])] + [("\"There was no loss of life.\"", 246, 5.2), ("The Graybridge paper, 23rd April", 257, 5.2)]
        for text, y0, size in rows:
            for c, ch in enumerate(text):
                if ch != " ":
                    words(im, px, ch, 30 + 0.62 * size * c + r.normal(0, 0.05), y0 + r.normal(0, 0.08), size, TYPE, "ls", bold=0.07)
        k = np.where(page > 0.5)[0]
        w = np.zeros(A.k, F)
        w[k] = read(im, px, u[k] + 105, 148.5 - v[k])
        A.lay(w * np.clip(0.86 + 0.8 * n3 + 0.3 * n2, 0.4, 0.97), (0.022, 0.022, 0.027), 0.16)
        # water has crept in from below: the sheet is wavy there, the ink has run
        damp = page * sm(-70, -146, v + 26 * n1)
        A.lay(damp * 0.40, (0.400, 0.365, 0.290), 0.2)
        A.lay(page * np.exp(-((v + 92 - 26 * n1) / 1.6) ** 2) * 0.35, (0.290, 0.240, 0.165), 0.2)
        A.h += damp * 1.1 * np.sin(u / 7.5 + 3 * n2)
        # the plastic: drops, creases, the weld along its edge
        A.lay(s * np.exp(-((e - 9) / 0.7) ** 2) * 0.5, (0.45, 0.45, 0.44), 0.3)
        A.h += s * (0.5 * fbm(p, 46, 7, 3) + 0.35 * np.exp(-(fbm(p, 70, 8, 3) / 0.02) ** 2))
        for cell, seed, lot in ((8.0, 41, 0.50), (4.5, 42, 0.55)):
            d, _, num = cells(p, cell, seed)[:3]
            size = cell * (0.10 + 0.20 * np.mod(num * 7.31, 1.0))
            bead = np.clip(1 - (d * cell / size) ** 2, 0, 1) * (np.mod(num * 3.77, 1.0) < lot) * s
            A.h += 0.5 * np.sqrt(bead) * size * 0.45
            A.lay(sm(0, 0.15, bead), None, 0.05)
    t = q("tape")
    A.lay(t * 1.0, np.array([0.235, 0.150, 0.070], F) * (1 + 0.08 * n2)[:, None], 0.30)
    A.h += t * 0.35 * np.exp(-(fbm(p, 18, 11, 3) / 0.03) ** 2)
    A.lay(t * sm(0.05, 0.45, n2 + 0.4 * n3) * 0.35, (0.330, 0.250, 0.150), 0.35)
    x = q("wax")
    A.lay(x * 1.0, np.array([0.560, 0.520, 0.420], F) * (1 + 0.05 * n2)[:, None], 0.45)
    A.lay(x * sm(0.6, 0.2, A.ao) * 0.25, (0.300, 0.250, 0.170), 0.5)
    for i, (cx, cy, R, H, left) in enumerate(JARS):                  # soot round the wick, one red candle among them
        d = np.hypot(p[:, 0] - cx, p[:, 1] - cy)
        if i == 3:
            A.lay(x * (d < R + 2), np.array([0.250, 0.030, 0.026], F) * (1 + 0.05 * n2)[:, None], 0.45)
        A.lay(x * sm(7, 2, d) * 0.6, (0.050, 0.040, 0.030), 0.6)
    A.lay(q("wick") * 1.0, (0.012, 0.011, 0.010), 0.9)
    A.lay(q("water") * 1.0, (0.060, 0.055, 0.045), 0.06)
    A.lay(q("match") * 1.0, (0.250, 0.190, 0.120), 0.85)
    A.r = np.clip(A.r, 0.05, 1)


GROUPS = {"List": (nineteen, paint, 2048, 1024, 40.0, 420)}
