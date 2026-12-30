"""THE DROP - mission 2.8: the yellow bag in the crack, the notebook in it, shut and open at three places, and a sample label. td_pool28_gear.py runs it. Millimetres; Unreal's +y is -y here.

The writing is a hand of its own, drawn stroke by stroke: capitals and figures come out of blender/under25/td_under25_left.py (she wrote the line of gas on the rock), the small letters are here. Every four
leans to the right.
"""
import math

import cv2
import numpy as np

from td_below22_kit import F, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells
from td_under24_paper import read
from td_under25_left import PEN

rng = np.random.default_rng
TAU = math.tau
CLAY = np.array([0.190, 0.158, 0.115], F)
SMALL = {"a": "~.42,.44 .24,.51 .05,.36 .04,.14 .18,.0 .34,.10 .43,.32;.43,.48 .42,.12 .50,.0|.50", "b": ".05,1.0 .05,.02;~.05,.30 .18,.50 .36,.46 .44,.24 .32,.02 .14,.0 .05,.10|.46",
         "c": "~.40,.42 .26,.51 .07,.38 .04,.16 .18,.0 .40,.07|.42", "d": "~.42,.40 .24,.50 .05,.34 .04,.12 .18,.0 .34,.08 .42,.28;.43,1.0 .42,.10 .48,.0|.50", "e": "~.05,.26 .26,.29 .41,.36 .32,.50 .14,.46 .04,.24 .13,.03 .30,.0 .42,.09|.44",
         "f": "~.36,.94 .25,1.0 .16,.88 .16,.5 .15,.0;.02,.50 .32,.52|.32", "g": "~.41,.42 .24,.51 .05,.36 .05,.14 .20,.02 .36,.14 .42,.36;~.43,.48 .42,-.10 .34,-.36 .14,-.38 .04,-.26|.48", "h": ".05,1.0 .04,.0;~.04,.28 .18,.49 .34,.46 .39,.28 .39,.0|.44",
         "i": ".06,.49 .06,.0;.06,.68 .08,.71|.15", "k": ".05,1.0 .04,.0;.36,.50 .06,.22;.16,.30 .38,.0|.41", "l": ".05,1.0 .05,.08;.05,.10 .08,.02;.08,.02 .15,.01|.18", "m": ".04,.49 .04,.0;~.04,.28 .15,.49 .26,.46 .29,.28 .29,.0;~.29,.28 .41,.49 .52,.46 .56,.28 .56,.0|.61",
         "n": ".04,.49 .04,.0;~.04,.28 .18,.49 .34,.46 .39,.28 .39,.0|.44", "o": "~.24,.50 .07,.40 .03,.20 .14,.01 .32,.02 .43,.22 .38,.42 .20,.50|.46", "p": ".05,.49 .04,-.40;~.05,.30 .18,.50 .36,.46 .44,.24 .32,.02 .14,.0 .05,.12|.46",
         "r": ".05,.49 .04,.0;~.04,.26 .14,.45 .30,.48|.31", "s": "~.34,.43 .20,.51 .06,.42 .10,.29 .28,.22 .33,.10 .20,.0 .03,.05|.37", "t": ".16,.80 .15,.10;~.15,.12 .20,.0 .32,.04;.0,.50 .32,.52|.33", "u": "~.04,.49 .04,.16 .14,.0 .30,.06 .38,.24;.39,.49 .39,.0|.44",
         "v": ".0,.49 .17,.0;.17,.0 .36,.50|.37", "w": ".0,.49 .13,.0;.13,.0 .27,.40;.27,.40 .41,.0;.41,.0 .56,.50|.57", "y": ".02,.49 .20,.04;~.40,.50 .22,.02 .10,-.34 -.02,-.37|.40", ",": "~.08,.06 .08,-.04 .03,-.14|.16", ":": ".07,.06 .09,.08;.07,.40 .09,.42|.18"}
HAND = {**PEN, **SMALL}


def pencil(im, px, text, x, y, high, seed, wide=0.52, press=0.9, gap=0.085, rise=0.0, fours=0.36):
    """Quick upright print with a pencil. x, y: the foot of the first letter, y down, millimetres; high: a capital's height. Returns where it ends."""
    r = rng(seed)
    u = x
    for ch in text:
        if ch == " ":
            u += (0.30 + 0.05 * r.normal()) * high
            continue
        body, w = HAND[ch].split("|")
        size, dy = high * (1 + 0.035 * r.normal()), 0.022 * high * r.normal()
        tip = 0.03 + 0.022 * r.normal() + (fours if ch == "4" else 0.0)                                                                 # she always wrote them like that
        for st in body.split(";"):
            P = np.array([[float(c) for c in q.split(",")] for q in st.strip("~").split(" ")])
            P = P + 0.011 * r.normal(size=P.shape)
            if st[0] == "~":
                P = spline(P, 9 * len(P))
            else:
                t = np.linspace(0, 1, 10)[:, None]
                P = np.concatenate([a + (b - a) * t + (b - a)[::-1] * [1, -1] * 0.03 * r.normal() * np.sin(math.pi * t) for a, b in zip(P[:-1], P[1:])])
            X = np.stack([u + (P[:, 0] + tip * P[:, 1]) * size, y - rise * (u - x) + dy - P[:, 1] * size], 1)
            k = np.linspace(0, 1, len(X))
            p = press * (0.86 + 0.16 * np.sin(k * 4 + r.uniform(0, 6)) - 0.30 * k ** 4)
            one = np.zeros((max(1, int((X[:, 1].max() - X[:, 1].min() + 3) * px)), max(1, int((X[:, 0].max() - X[:, 0].min() + 3) * px))), F)
            o = np.array([X[:, 0].min() - 1.5, X[:, 1].min() - 1.5])
            for a, b, q in zip(X[:-1], X[1:], p):
                cv2.line(one, tuple(int(c * px * 16) for c in a - o), tuple(int(c * px * 16) for c in b - o), float(q), max(1, int(round(wide * (0.8 + 0.4 * q) * px))), cv2.LINE_AA, 4)
            j, i = int(o[1] * px), int(o[0] * px)
            j0, i0 = max(j, 0), max(i, 0)
            c = im[j0:j + one.shape[0], i0:i + one.shape[1]]
            c[:] = 1 - (1 - c) * (1 - one[j0 - j:j0 - j + c.shape[0], i0 - i:i0 - i + c.shape[1]])
        u += (float(w) + gap * (1 + 0.3 * r.normal())) * size
    return u


# ------------------------------------------------------------------ the notebook
W, H = 105.0, 148.0
THICK = 7.0                                                          # all its leaves
STATE = {"1": 0.0, "2": 0.34, "3": 0.90}                             # how many of them have been turned over



def slab_of(m, o, part, y0, side, z0, z1, wave, grow=0.0, dens=1.0, edge_dens=0.6, parts=None, seed=0, crease=0.0):
    """A flat stack W by H beside the wire: side +1 lies towards the reader (+y here), -1 beyond the wire. Its upper face, its edges and its underside; corners rounded by 7 mm."""
    nx, ny = 27, 37
    w, h, r = W / 2 + grow, H + grow, 7.0
    u = np.linspace(-1, 1, nx)
    v = np.concatenate([np.linspace(0, 1 - r / h, ny - 9), 1 - r / h + r / h * np.sin(np.linspace(0, math.pi / 2, 10)[1:])])         # closer together where the corners are round
    U, V = np.meshgrid(u, v, indexing="ij")
    d = V * h
    cut = np.clip(d - (h - r), 0, r)
    half = np.where(d > h - r, w - r + np.sqrt(np.maximum(r * r - cut ** 2, 0)), w)
    X = U * half
    Y = y0 + side * d
    P0 = np.stack([X, Y, 0 * X + 70 * seed], -1).reshape(-1, 3)
    lift = wave * (1.6 * np.sin(math.pi * V) + 2.4 * V ** 3) + wave * 1.1 * fbm(P0, 70, 3 + seed, 2).reshape(X.shape) * V + crease * 2.0 * sm(0.75, 1.0, V) * sm(0.2, 1.0, U)
    top, low = z1 + lift, z0 + lift * 0.35
    parts = parts or (part, part + "edge", part + "under")
    A_, B_ = np.stack([X, Y, top], -1), np.stack([X, Y, low], -1)
    L = np.stack([X, d, 0 * X], -1)
    m.grid(parts[0], A_, np.stack([X, d], -1), L, flip=side < 0, obj=o, dens=dens, smooth=40)
    m.grid(parts[2], B_, np.stack([X, d], -1), L, flip=side > 0, obj=o, dens=0.35, smooth=40)
    ring = [(0, slice(None)), (slice(None), -1), (-1, slice(None, None, -1)), (slice(None, None, -1), 0)]
    a = np.concatenate([A_[k][:-1] for k in ring] + [A_[0, :1]])
    b = np.concatenate([B_[k][:-1] for k in ring] + [B_[0, :1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    n = 4 if z1 - z0 > 2 else 2
    q = np.linspace(0, 1, n)[None, :, None]
    S = a[:, None] * (1 - q) + b[:, None] * q
    m.grid(parts[1], S, np.stack([np.repeat(s[:, None], n, 1), q[0, :, 0][None] * (z1 - z0) + 0 * s[:, None]], -1), np.stack([np.repeat(s[:, None], n, 1), S[..., 2], 0 * S[..., 2]], -1), flip=side > 0, obj=o, dens=edge_dens, smooth=60)


def wire(m, o, zc, ry, rz):
    """Double loops through twelve pairs of holes."""
    for i in range(12):
        x0 = -W / 2 + 8.5 + (W - 17) * i / 11
        for dx in (-1.5, 1.5):
            q = np.linspace(0, TAU, 25)
            m.tube("wire", np.stack([np.full(25, x0 + dx) + 0.5 * np.sin(q), ry * np.cos(q), zc + rz * np.sin(q)], 1), 0.62, 6, caps=False, obj=o, dens=1.0)


def stub_pencil(m, o, zf):
    """A pencil end, 92 mm, on a string that is tied to the wire."""
    M = rot((0, 0, 1), 81)
    at = V3(-W / 2 - 23, 52, zf + 3.7)
    m.lathe("lacquer", [(3.65, -40), (3.65, 34)], 6, rot((0, 0, 1), 0) @ M @ rot((0, 1, 0), 90), at, obj=o, dens=1.6, smooth=20)
    m.lathe("wood", [(3.6, 34), (1.15, 46)], 18, M @ rot((0, 1, 0), 90), at, obj=o, dens=2.0)
    m.lathe("lead", [(1.15, 46), (0.45, 50.5), (0.01, 51)], 12, M @ rot((0, 1, 0), 90), at, obj=o, dens=2.0)
    m.lathe("wood", [(0.01, -41), (3.4, -40.6), (3.65, -40)], 12, M @ rot((0, 1, 0), 90), at, obj=o, dens=1.4)
    e = at + M @ V3(-35, 0, 0)
    q = np.linspace(0, 3 * TAU, 34)
    m.tube("string", np.stack([-3 + 6 * q / q[-1], 4.3 * np.cos(q), 4.3 * np.sin(q)], 1) @ M.T + e, 0.75, 6, obj=o, dens=1.4)
    c = np.array([e + V3(-1, 0, 4), e + V3(-9, -9, 1), V3(-W / 2 - 38, -2, zf + 1), V3(-W / 2 - 30, -30, zf + 1), V3(-W / 2 - 8, -26, zf + 1.2), V3(-W / 2 + 2, -11, zf + 4), V3(-W / 2 + 7, -3, zf + 9)])
    m.tube("string", spline(c, 60), 0.75, 6, obj=o, dens=1.4)


def notebook(which):
    def make(m):
        o = "SM_Pool28_Notebook_" + which
        if which == "Shut":
            z = -THICK / 2 - 0.9
            slab_of(m, o, "backcover", 4, 1, z, z + 0.9, 0.0, 1.0, 0.5, 0.6, ("cover", "coveredge", "cover"), 1)
            slab_of(m, o, "page", 4, 1, z + 0.9, z + 0.9 + THICK, 0.25, 0.0, 0.3, 1.2, None, 2)
            slab_of(m, o, "front", 4, 1, z + 0.95 + THICK, z + 1.85 + THICK, 0.30, 1.0, 1.6, 0.6, ("front", "coveredge", "cover"), 3, crease=0.8)
            wire(m, o, 0, 5.6, THICK / 2 + 2.4)
            stub_pencil(m, o, z)
            return
        t = STATE[which]
        z = -THICK / 2 - 0.9
        lo, hi = THICK * (1 - t) + 0.25, THICK * t
        slab_of(m, o, "backcover", 4, 1, z, z + 0.9, 0.0, 1.0, 0.3, 0.6, ("cover", "coveredge", "cover"), 1)
        slab_of(m, o, "page", 4, 1, z + 0.9, z + 0.9 + lo, 0.55 if t < 0.8 else 0.9, 0.0, 1.0, 0.9, ("page", "pageedge", "pageunder"), 2)
        slab_of(m, o, "inside", -4, -1, z, z + 0.9, 0.0 if t else 0.5, 1.0, 1.0 if not t else 0.3, 0.6, ("inside", "coveredge", "cover"), 3)
        if t:
            slab_of(m, o, "turned", -4, -1, z + 0.9, z + 0.9 + hi, 0.8, 0.0, 0.9, 0.9, ("turned", "pageedge", "pageunder"), 4)
        wire(m, o, 0, 5.6, THICK / 2 + 2.4)
        stub_pencil(m, o, z)
    return make


def written(which, px):
    """What the pencil says. Returns the lower leaf and the upper one, as seen by the reader; y down from the upper edge of each."""
    a, b = (np.zeros((int((H + 4) * px), int((W + 4) * px)), F) for _ in range(2))
    if which == "1":                                                 # the inside of the cover, above the wire
        pencil(b, px, "L. WARD", 16, 54, 12.0, 3, 0.95, 1.0, gap=0.16)            # on the cover with a black pen: a pencil does not take there
        pencil(b, px, "If found, please return.", 9, 82, 8.0, 4, 0.80, 1.0)
        pencil(b, px, "Reward: one pint.", 14, 102, 8.0, 5, 0.80, 1.0)
    if which == "2":
        pencil(a, px, "LAKE, m below old shore", 8, 20, 6.2, 11, 0.50, 0.9)
        cv2.line(a, (int(7.5 * px), int(24.6 * px)), (int(97 * px), int(23.8 * px)), 0.7, max(1, int(0.4 * px)), cv2.LINE_AA)
        for i, (d, n) in enumerate((("old shore", "0.0"), ("5 June", "-30.6"), ("12 June", "-31.9"), ("19 June", "-33.1"), ("26 June", "-34.2"), ("3 July", "-35.4"), ("10 July", "-36.7"), ("17 July", "-38.0"))):
            y = 38 + 13.2 * i
            pencil(a, px, d, 12, y, 6.4, 20 + i)
            e = np.zeros_like(a)
            w = pencil(e, px, n, 10, y, 6.6, 40 + i, 0.46, 0.88)
            c = int((92 - w) * px)                                   # the figures stand under each other from the right
            a[:, c:] = np.maximum(a[:, c:], e[:, :a.shape[1] - c])
    if which == "3":
        for i, t in enumerate(("Lake down 38 m", "since pumping began.")):
            pencil(a, px, t, 9, 27 + 13 * i, 7.0, 60 + i, 0.48, 0.88)
        for i, t in enumerate(("Roof at Low Bank", "critical.")):
            pencil(a, px, t, 9, 62 + 13 * i, 7.0, 64 + i, 0.48, 0.90)
        for k in range(3):                                           # gone over twice
            pencil(a, px, "Carrick knows.", 9 + 0.35 * k * (-1) ** k, 105 + 0.3 * k, 8.6, 70, 0.66, 1.0, rise=0.012)
    return a, b


def paint_note(which):
    def paint(A):
        p, l, q = A.p, A.l, A.on
        n1, n2, n3 = fbm(p, 60, 41, 4), fbm(p, 12, 42, 5), fbm(p, 1.6, 43, 4)
        A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.6)
        co = q("cover", "coveredge", "front", "inside")
        A.lay(co * 1.0, np.array([0.500, 0.150, 0.016], F) * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.46)
        A.h += co * 0.05 * fbm(p, 0.9, 44, 2)
        A.lay(co * A.lines(5, 260, (3, 40), 1.0, 0.3) * 0.5, (0.560, 0.260, 0.090), 0.56)
        pg = q("page", "turned", "pageunder")
        paper = np.array([0.545, 0.545, 0.500], F)
        A.lay(pg * 1.0, paper * (1 + 0.02 * n1 + 0.015 * n2)[:, None], 0.35 + 0.02 * n2)
        A.h += pg * (0.02 * n3 + 0.12 * fbm(p, 26, 45, 3))
        x, d = l[:, 0], l[:, 1]
        # squares of five millimetres, pale blue; holes for the wire
        ruled = q("page", "turned")
        g = np.maximum(np.exp(-((np.mod(x + 52.5, 5) - 2.5) / 0.10) ** 2), np.exp(-((np.mod(d, 5) - 2.5) / 0.10) ** 2))
        A.lay(ruled * g * 0.42, (0.270, 0.360, 0.420), 0.38)
        for part in (q("page", "turned", "front", "inside", "cover"),):
            u = np.mod(x + W / 2 - 8.5 + (W - 17) / 22, (W - 17) / 11) - (W - 17) / 22
            A.lay(part * sm(0.4, -0.2, np.maximum(np.abs(np.abs(u) - 1.5) - 1.0, np.abs(d - 2.6) - 1.9)) * (np.abs(x) < W / 2 - 5), (0.020, 0.018, 0.016), 0.9)
        if which != "Shut":
            px = 14.0
            a, b = written(which, px)
            w = np.zeros(A.k, F)
            for part, im, up in (("page", a, 1), ("inside" if which == "1" else "turned", b, -1)):
                k = np.where(q(part))[0]
                if len(k) and im.any():
                    # the reader's right hand is at -x here; on the lower leaf y runs down from the wire, on the upper one towards it
                    w[k] = read(im, px, W / 2 - x[k], d[k] if up > 0 else H - d[k])
            tooth = np.clip(0.80 + 0.55 * fbm(p, 0.55, 46, 3, 0.6) + 0.2 * n3, 0, 1)
            hard = sm(0.93, 1.0, w) if which == "3" else 0 * w
            A.lay(np.clip(w * (0.96 if which == "1" else np.maximum(tooth, 0.85 * hard)), 0, 1) * 0.95, np.array([0.016, 0.016, 0.018], F) if which == "1" else np.array([0.052, 0.052, 0.056], F), 0.40)
            A.lay(np.clip(A.blur(w, 10) * 1.2, 0, 1) * np.clip(0.3 + n2, 0, 1) * 0.10, (0.120, 0.120, 0.120), 0.40)                    # smudged by a wet hand
            A.h -= A.blur(w, 1.0) * (0.10 + 0.16 * hard)
        if which == "1":                                             # a gnat, that was in the way when it was shut
            k = np.where(q("inside"))[0]
            u, v = W / 2 - x[k] - 80, H - d[k] - 124
            c, s = math.cos(0.5), math.sin(0.5)
            u, v = c * u + s * v, -s * u + c * v
            f = np.maximum(sm(1.0, 0.8, np.hypot(u / 2.6, v / 0.7)), sm(1.0, 0.8, np.hypot((u - 2.9) / 0.8, v / 0.75)))
            for a0 in (-2.2, -1.5, -0.9, 0.9, 1.5, 2.2):
                t = np.clip((u - 0.6) * math.cos(a0) + v * math.sin(a0), 0, 3.6)
                f = np.maximum(f, sm(0.16, 0.05, np.hypot(u - 0.6 - t * math.cos(a0), v - t * math.sin(a0) - 0.25 * np.sin(t * 1.4))))
            wing = np.maximum(sm(1, 0.7, np.hypot((u + 1.4) / 3.2, (v - 1.2) / 0.9)), sm(1, 0.7, np.hypot((u + 1.4) / 3.2, (v + 1.2) / 0.9)))
            e = np.zeros(A.k, F)
            e[k] = wing * 0.35
            A.lay(e, (0.150, 0.130, 0.110), 0.4)
            e[k] = f * 0.92
            A.lay(e, (0.024, 0.017, 0.013), 0.6)
        # its leaves from the side, fingered grey at the lower corner
        ed = q("pageedge")
        A.lay(ed * 1.0, paper * 0.80, 0.62)
        A.lay(ed * (np.sin(l[:, 1] * TAU / 0.24 + 3 * n3) > 0.2) * 0.35, paper * 0.45, 0.7)
        far = np.maximum(np.abs(x) / (W / 2), d / H)
        dirty = (ruled | q("front", "inside")) * sm(0.80, 1.02, far + 0.10 * n1 + 0.06 * n2) + ed * 0.7
        A.lay(np.clip(dirty, 0, 1) * np.clip(0.45 + 0.5 * n2 + 0.3 * n3, 0, 1) * 0.62, CLAY * 0.75, 0.58)
        A.lay(ruled * sm(0.24, 0.42, fbm(p, 30, 47, 4)) * 0.22, CLAY * 1.3, 0.42)
        A.lay(q("front", "cover") * sm(0.0, 0.45, n1 + 0.5 * n2) * 0.55, CLAY * 0.9, 0.80)
        rub = q("coveredge", "front", "cover") * sm(0.45, 0.7, (1 - A.rays(20, 4.0, inner=True)) + 0.25 * n2)
        A.lay(rub * 0.5, (0.600, 0.330, 0.150), 0.66)
        A.lay(q("wire") * 1.0, np.array([0.230, 0.226, 0.212], F) * (1 + 0.1 * n2)[:, None], 0.44, 0.5)
        A.lay(q("wire") * sm(0.1, 0.45, n2 + 0.4 * n3) * 0.7, (0.110, 0.058, 0.030), 0.78, 0.1)
        A.lay(q("lacquer") * 1.0, np.array([0.260, 0.026, 0.018], F) * (1 + 0.06 * n2)[:, None], 0.44)
        A.lay(q("lacquer") * sm(0.12, 0.4, n2 + 0.5 * n3) * 0.7, (0.330, 0.235, 0.130), 0.7)
        A.lay(q("wood") * 1.0, np.array([0.360, 0.245, 0.130], F) * (1 + 0.12 * n3)[:, None], 0.72)
        A.lay(q("lead") * 1.0, (0.040, 0.040, 0.043), 0.42)
        s = q("string")
        A.lay(s * 1.0, np.array([0.300, 0.270, 0.205], F) * (1 + 0.25 * np.sin(l[:, 0] * 3 + l[:, 1]))[:, None], 0.90)
        A.lay(sm(0.55, 0.2, A.ao) * 0.5, (0.040, 0.033, 0.024), 0.8, 0.0)
        A.r = np.clip(A.r, 0.30, 1)
    return paint


# ------------------------------------------------------------------ the yellow bag
def dry_bag(m, o="SM_Pool28_DryBag"):
    """240 by 160 with a notebook in it, squeezed flat and pushed into a crack; its origin is its middle, the rolled end looks to +y here, Unreal's -y."""
    n, rows = 56, 44
    a, t = np.linspace(0, TAU, n + 1), np.linspace(0, 1, rows)
    A_, T = np.meshgrid(a, t, indexing="ij")
    y = -118 + 196 * T
    k = sm(0.60, 1.0, T)
    hx = np.interp(T, [0, 0.03, 0.10, 0.6, 1], [58, 70, 76, 77, 80])
    hz = np.interp(T, [0, 0.03, 0.12, 0.5, 0.78, 1], [3, 10, 17, 19, 12, 3.4])
    c, s = np.cos(A_), np.sin(A_)
    X, Z = np.sign(c) * np.abs(c) ** (0.75 - 0.2 * k) * hx, np.sign(s) * np.abs(s) ** (0.8 - 0.2 * k) * hz
    Q = np.stack([X, y, Z], -1).reshape(-1, 3)
    pinch = 4.2 * fbm(Q, 62, 3, 3).reshape(T.shape) + 3.4 * np.sin(X / 9 + 2 * np.sin(X / 23) + 3 * T) * sm(0.62, 0.95, T) * (1 - 0.5 * k)
    pinch -= 4.5 * (1 - np.abs(fbm(Q * np.array([0.6, 1, 1]), 48, 4, 3).reshape(T.shape))) ** 7 * sm(0.0, 0.15, T)
    P = np.stack([X + 5 * np.sin(y / 60), y, Z + np.sign(s) * np.abs(s) ** 0.3 * pinch + 5 * np.sin(y / 74 + 0.6)], -1)
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 4], axis=0), axis=1))])
    u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, rows // 2], axis=0), axis=1))])
    UV = np.stack(np.meshgrid(u, v, indexing="ij"), -1)
    L = np.stack([X, y, np.sign(s)], -1)
    for i in range(2):
        q = slice(i * n // 2, (i + 1) * n // 2 + 1)
        m.grid("cloth", P[q], UV[q], L[q], flip=True, obj=o, dens=1.0, smooth=70)
    ring = P[:-1, 0]
    m.add("cloth", np.concatenate([ring, [ring.mean(0)]]), np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1), np.concatenate([ring[:, [0, 2]], [ring[:, [0, 2]].mean(0)]]), None, obj=o, dens=0.5)
    # rolled three times, buckled to itself
    x = np.linspace(-81, 81, 28)
    th = np.linspace(0, 3.2 * TAU, 74)
    rad = 3.6 + 6.0 * th / th[-1]
    XX, TH = np.meshgrid(x, th, indexing="ij")
    R_ = np.broadcast_to(rad[None], XX.shape)
    yc, zc = P[n // 2, -1, 1] + 4, float(P[:, -1, 2].mean())
    S = np.stack([XX + 5 * math.sin(yc / 60), yc + 1.05 * R_ * np.cos(TH - 0.8) - 7 * (np.abs(XX) / 81) ** 3, zc + 0.92 * R_ * np.sin(TH - 0.8) + 1.2 * np.sin(XX / 15)], -1)
    S = S + (0.8 * fbm(S.reshape(-1, 3) * [0.5, 1, 1], 24, 5, 3)).reshape(XX.shape)[..., None] * [0, 1, 1]
    w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[9], axis=0), axis=1))])
    UV = np.stack([XX, np.broadcast_to(w[None], XX.shape)], -1)
    L = np.stack([XX, UV[..., 1] + 400, 0 * XX + 2], -1)
    out = np.dot(np.cross(S[12, -1] - S[10, -1], S[10, -1] - S[10, -3]), S[10, -1] - S[10].mean(0)) > 0
    m.grid("roll", S[:, 48:], UV[:, 48:], L[:, 48:], flip=not out, obj=o, dens=0.95, smooth=60)
    m.grid("roll", S - unit(S - S.mean(1, keepdims=True)) * 0.6, UV, L, flip=out, obj=o, dens=0.3, smooth=60)
    top = V3(5 * math.sin(yc / 60), yc, zc)
    for sx in (-1, 1):
        q = np.array([[sx * 66, 2, 0], [sx * 82, 8, 2], [sx * 78, 21, 4], [sx * 52, 28, 5], [sx * 16, 29, 5]], float)
        strap(m, o, "web", spline(q, 24) + top, V3(0, 0.15, 1), 14.0, 1.6, 1.2)
    m.box("dark", top + V3(0, 29, 5), (36, 7, 19), 2.2, seg=2, obj=o, dens=1.5)


def paint_bag(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 70, 51, 4), fbm(p, 15, 52, 5), fbm(p, 2.2, 53, 4)
    A.lay(np.ones(A.k), (0.03, 0.03, 0.03), 0.7)
    c = q("cloth", "roll")
    ye = np.array([0.400, 0.245, 0.018], F)
    A.lay(c * 1.0, ye * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.54)
    fold = (1 - np.abs(fbm(p * np.array([1, 0.7, 1], F), 34, 54, 3))) ** 11
    A.h += c * (0.9 * fold + 0.35 * fbm(p, 9, 55, 3) + 0.03 * np.sin(p[:, 0] * TAU / 0.9) * np.sin(p[:, 1] * TAU / 0.9))
    A.lay(c * fold * np.clip(0.4 + n3, 0, 1) * 0.5, ye * 1.3 + 0.06, 0.66)
    A.lay(c * A.lines(7, 420, (3, 40), 1.0, 0.3) * np.clip(0.5 + n1, 0, 1) * 0.6, (0.330, 0.270, 0.150), 0.76)
    sc = sm(0.42, 0.68, 0.7 * (1 - A.rays(24, 9.0, inner=True)) + 0.35 * n2 + 0.25 * n3)
    A.lay(c * sc * 0.6, (0.310, 0.255, 0.150), 0.8)
    seam = q("cloth") * np.exp(-((np.abs(l[:, 1] + 104) - 5) / 0.5) ** 2)
    A.lay(seam * 0.6, (0.060, 0.042, 0.018), 0.8)
    A.lay(q("web") * 1.0, np.array([0.022, 0.022, 0.022], F) * (1 + 0.2 * n3)[:, None], 0.86)
    A.h += q("web") * 0.2 * np.sin(l[:, 0] * TAU / 2.0) * np.sin(l[:, 1] * TAU / 2.4)
    # clay that ran into the crack with the water: thick in the folds, cracked where it dried
    cr = cells(p, 7.0, 56)
    dry = sm(0.02, 0.42, 0.75 * sm(0.95, 0.45, A.ao) + 0.55 * n1 + 0.40 * n2 + 0.35 * sm(60, -110, p[:, 1]) - 0.14)
    A.lay(dry * 0.90, CLAY * (1 + 0.14 * n2 + 0.14 * n3)[:, None], 0.93)
    A.h += dry * (0.5 + 0.5 * n2 + 0.3 * n3)
    k = dry * sm(0.07, 0.02, cr[1] - cr[0]) * sm(0.5, 0.8, dry)
    A.lay(k * 0.7, CLAY * 0.35, 0.95)
    A.h -= k * 0.4
    A.lay(sm(0.1, 0.6, n1 + 0.4 * n3) * 0.25, CLAY * 1.1, 0.9)
    A.r = np.clip(A.r, 0.42, 1)


# ------------------------------------------------------------------ the label
def label(m, o="SM_Pool28_Label"):
    """A sample label, 92 by 50, that has fallen out of the book: flat on its back, read from Unreal's -y (+y here); a hole at its left end, a bit of string in it."""
    nx, ny = 47, 27
    x, y = np.linspace(-46, 46, nx), np.linspace(-25, 25, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    # the reader's left is +x here: there the corners are cut off
    c = np.clip(np.abs(Y) - 25 + np.clip(X - 34, 0, 12), 0, None)
    Y2 = np.sign(Y) * (np.abs(Y) - c)
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    Z = 1.0 + 2.2 * (X / 46) ** 2 + 4.0 * sm(20, 46, -X) * sm(4, 25, Y) + 1.2 * fbm(P, 30, 3, 2).reshape(X.shape)
    T_ = np.stack([X, Y2, np.maximum(Z, 0.4)], -1)
    UV = np.stack([X, Y2], -1)
    L = np.stack([X, Y2, 0 * X + 1], -1)
    m.grid("card", T_, UV, L, obj=o, dens=1.0, smooth=50)
    m.grid("cardback", T_ - [0, 0, 0.35], UV * [-1, 1], L, flip=True, obj=o, dens=0.4, smooth=50)
    e = np.concatenate([T_[:-1, 0], T_[-1, :-1], T_[1:, -1][::-1], T_[0, 1:][::-1], T_[:1, 0]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))])
    m.grid("cardedge", np.stack([e, e - [0, 0, 0.35]], 1), np.stack([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + 0.35], 1)], 1), None, flip=False, obj=o, dens=0.5)
    z = float(np.interp(39, x, Z[:, ny // 2]))
    for up in (1, -1):
        m.lathe("ring", [(2.0, 0.0), (5.4, 0.0), (5.6, 0.35)] if up < 0 else [(5.6, 0.0), (5.4, 0.4), (2.0, 0.4)], 28, np.eye(3) if up > 0 else np.eye(3), (39, 0, z + (0.05 if up > 0 else -0.75)), obj=o, dens=1.4)
    c = np.array([[39, 0.5, z - 1.4], [39.5, 0.2, z + 1.4], [44, -1, z + 2.6], [52, -4, 1.2], [63, 1, 0.9], [71, 11, 0.9], [68, 22, 0.9], [58, 25, 1.0]], float)
    m.tube("string", spline(c, 60), 0.8, 7, obj=o, dens=1.4)
    c = np.array([[39, -0.5, z - 1.2], [44, 1.4, z - 1.0], [50, 5, 0.9], [57, 13, 0.9], [60, 17, 1.2]], float)
    m.tube("string", spline(c, 30), 0.8, 7, obj=o, dens=1.4)


def paint_label(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 34, 61, 4), fbm(p, 8, 62, 5), fbm(p, 0.9, 63, 4)
    c = q("card", "cardback", "cardedge")
    A.lay(np.ones(A.k), (0.2, 0.17, 0.12), 0.8)
    A.lay(c * 1.0, np.array([0.430, 0.330, 0.190], F) * (1 + 0.05 * n1 + 0.04 * n2 + 0.03 * n3)[:, None], 0.70)
    A.h += c * (0.02 * n3 + 0.05 * n2)
    f = q("card")
    im = np.zeros((int(50 * 24), int(92 * 24)), F)
    pencil(im, 24, "No. 14", 20, 15.5, 8.8, 91, 0.66, 1.0)
    pencil(im, 24, "Ness Weir", 20, 29.4, 8.0, 92, 0.62, 1.0)
    pencil(im, 24, "L.W.", 58, 43.0, 7.6, 93, 0.62, 1.0, gap=0.14)
    k = np.where(f)[0]
    w = np.zeros(A.k, F)
    w[k] = np.clip(read(im, 24, 46 - l[k, 0], l[k, 1] + 25) * 1.2, 0, 1)
    damp = sm(-0.06, 0.20, n1 + 0.35 * n2 + 0.5 * sm(10, -46, l[:, 0]) - 0.18)
    A.lay(c * damp * 0.42, np.array([0.250, 0.182, 0.100], F) * (1 + 0.08 * n2)[:, None], 0.46)
    A.lay(c * np.exp(-((n1 + 0.35 * n2 + 0.5 * sm(10, -46, l[:, 0]) - 0.19) / 0.022) ** 2) * 0.55, (0.150, 0.095, 0.045), 0.6)
    A.lay(w * np.clip(0.75 + 0.6 * fbm(p, 0.5, 64, 3), 0, 1) * 0.92, (0.060, 0.060, 0.064), 0.44)
    A.h -= A.blur(w, 1.0) * 0.08
    A.lay(q("ring") * 1.0, np.array([0.300, 0.085, 0.050], F) * (1 + 0.08 * n2)[:, None], 0.7)
    A.lay(sm(2.1, 1.9, np.hypot(p[:, 0] - 39, p[:, 1])) * (c | q("ring")), (0.020, 0.016, 0.012), 0.9)
    A.lay(q("string") * 1.0, np.array([0.330, 0.285, 0.200], F) * (1 + 0.25 * np.sin(l[:, 0] * 3 + l[:, 1]) + 0.1 * n2)[:, None], 0.9)
    A.lay(np.clip(0.15 + 0.6 * n2, 0, 1) * 0.35, CLAY * 0.8, 0.8)
    A.r = np.clip(A.r, 0.40, 1)


GROUPS = {"Bag": (dry_bag, paint_bag, 1024, 1024, 40.0, 500), "Shut": (notebook("Shut"), paint_note("Shut"), 1024, 1024, 12.0, 170), "Note1": (notebook("1"), paint_note("1"), 2048, 2048, 12.0, 170),
          "Note2": (notebook("2"), paint_note("2"), 2048, 2048, 12.0, 170), "Note3": (notebook("3"), paint_note("3"), 2048, 2048, 12.0, 170), "Label": (label, paint_label, 1024, 1024, 8.0, 95)}
