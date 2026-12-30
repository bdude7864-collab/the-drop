"""THE DROP - the dressing for Low Bank's terraced houses, built with td_front_kit.py's parts (that script builds and exports
these too). Each terrace mesh of the city (td_city_lowbank.terrace(): Terrace4/5/6 = 4/5/6 brick houses 5 m wide, two
storeys; Terrace3R = 3 stucco houses 6 m wide, three storeys) has some variants, one mesh each, with the terrace's own origin:

  a door of its own kind and colour for every house (panelled, glazed, flush, plastic, or a steel sheet on an empty one) with
  its letter plate, knocker and bell, a worn step, a surround, hood or brick arch; changed windows between the old sashes,
  one boarded up, plants, shutters or balcony guards; rainwater pipes on the party walls, a soil stack, meter boxes, air
  bricks, cables tacked along the wall, a boot scraper, a boiler flue.

Every house also gets its number, painted, in brass or on a small plate beside the door: SM_Front_Numbers is one mesh for the
whole near city, in world space, because the numbers run along the real streets (odd on one side, even on the other).
"""
import json
import math
import os
import random

from td_front_kit import (BASE, MB, blade, OWN, P, PAINT, PAVE, STONE, STONE_COL, WALL, WINDOW, X, Frame, cables, cornice, dentils, enc, lin, new_window, pipe, sill_things,
                          skin, stain, surround, vent, alarm_box)

TERRACES = {"SM_City_Terrace4": (4, 5.0, 2), "SM_City_Terrace5": (5, 5.0, 2), "SM_City_Terrace6": (6, 5.0, 2), "SM_City_Terrace3R": (3, 6.0, 3)}
SH = 3.0
DOOR_PAINT = {k: lin(v) for k, v in {"red": (134, 24, 24), "green": (20, 56, 40), "navy": (22, 32, 62), "black": (24, 24, 26), "white": (222, 220, 212), "plum": (80, 22, 46), "teal": (26, 86, 92),
                                     "yellow": (196, 150, 40), "brown": (88, 54, 32), "sage": (132, 150, 130), "blue": (44, 96, 140), "cream": (208, 198, 168), "maroon": (92, 20, 24), "grey": (104, 110, 114)}.items()}


def worn_step(f, a, b, top):
    """A stone step, hollowed by a hundred years of feet."""
    n, c = 10, (a + b) / 2
    z = lambda q: top - 0.016 * math.exp(-((q - c) / 0.24) ** 2)                         # noqa: E731
    for i in range(n):
        q0, q1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        z0, z1 = z(q0), z(q1)
        f.poly(((q0, 0.30, z0), (q1, 0.30, z1), (q1, -0.17, z1), (q0, -0.17, z0)), STONE, STONE_COL, smooth=True)
        f.poly(((q0, 0.32, 0.0), (q1, 0.32, 0.0), (q1, 0.30, z1), (q0, 0.30, z0)), STONE, STONE_COL)
    f.poly(((a, -0.17, 0.0), (a, 0.32, 0.0), (a, 0.30, z(a)), (a, -0.17, z(a))), STONE, STONE_COL)
    f.poly(((b, 0.32, 0.0), (b, -0.17, 0.0), (b, -0.17, z(b)), (b, 0.30, z(b))), STONE, STONE_COL)


def door(f, a, b, kind, col, R):
    """A front door in the old opening (1 m wide, 18 cm deep, its back wall 18 cm in): frame, leaf, furniture."""
    z0, z1, back, d = PAVE + 0.12, 2.35, -0.178, -0.115
    fc = enc(DOOR_PAINT["white"] if R.random() < 0.6 or kind == "upvc" else DOOR_PAINT[R.choice(("cream", "black", "brown"))], 0.5)
    if kind == "sheet":                                              # an empty house: a perforated steel sheet bolted over the hole
        c = enc(P["steel"], 0.75)
        f.box(a - 0.05, b + 0.05, 0.0, 0.025, PAVE + 0.02, z1 + 0.04, PAINT, c, ch=0.004)
        for i in range(9):
            f.box(a + 0.02, b - 0.02, 0.025, 0.031, PAVE + 0.2 + i * 0.235, PAVE + 0.225 + i * 0.235, PAINT, c, ch=0.003)
        for (q, z) in ((a, 0.35), (b, 0.35), (a, 1.3), (b, 1.3), (a, 2.25), (b, 2.25)):
            f.box(q - 0.02, q + 0.02, 0.025, 0.04, z - 0.02, z + 0.02, PAINT, enc(P["rust"], 0.8), ch=0.004)
        f.print("secured", (a + b) / 2, 1.62, 0.42, 0.28, 0.033, R.uniform(-3, 3))
        return
    w = 0.055
    f.box(a, a + w, back, -0.07, z0 - 0.02, z1, PAINT, fc, ch=0.006, skip="bu")
    f.box(b - w, b, back, -0.07, z0 - 0.02, z1, PAINT, fc, ch=0.006, skip="bu")
    f.box(a + w, b - w, back, -0.07, z1 - w, z1, PAINT, fc, ch=0.006)
    la, lb, lt = a + w, b - w, z1 - w
    if kind in ("four", "six", "glazed", "flush") and R.random() < 0.75:                  # a light over the door
        lt = 2.02
        f.box(la, lb, back, -0.075, lt, lt + 0.05, PAINT, fc, ch=0.006)
        r = R.random()
        f.quad(la, lb, lt + 0.05, z1 - w, -0.13, WINDOW, (r, r, r, 1))
        if R.random() < 0.4:
            f.box((la + lb) / 2 - 0.012, (la + lb) / 2 + 0.012, -0.13, -0.11, lt + 0.05, z1 - w, PAINT, fc)
    f.box(la, lb, back, d, z0, lt, PAINT, col, skip="bu")
    f.box(la, lb, back, d + 0.03, z0 - 0.02, z0 + 0.05, PAINT, col, ch=0.012)               # the weather bar
    m, W = (la + lb) / 2, lb - la
    knob = enc(P["brass"], 0.35)

    def panel(p0, p1, q0, q1):
        f.rim(p0, p1, q0, q1, d, 0.024, 0.014, PAINT, col, ch=0.006)
        f.quad(p0 + 0.05, p1 - 0.05, q0 + 0.05, q1 - 0.05, d + 0.005, PAINT, col)

    def pane(p0, p1, q0, q1):
        r = 0.80 + 0.1 * R.random()
        f.quad(p0, p1, q0, q1, d + 0.002, WINDOW, (r, r, r, 1))
        f.rim(p0 - 0.02, p1 + 0.02, q0 - 0.02, q1 + 0.02, d, 0.022, 0.014, PAINT, col, ch=0.005)
    s, lo, mid, hi = 0.10, z0 + 0.20, z0 + 0.86, lt - 0.12
    if kind == "four":
        for (p0, p1) in ((la + s, m - 0.04), (m + 0.04, lb - s)):
            panel(p0, p1, lo, z0 + 0.66)
            panel(p0, p1, mid, hi)
    elif kind == "six":
        for (p0, p1) in ((la + s, m - 0.04), (m + 0.04, lb - s)):
            panel(p0, p1, lo, z0 + 0.62)
            panel(p0, p1, z0 + 0.84, hi - 0.30)
            panel(p0, p1, hi - 0.22, hi)
    elif kind == "glazed":
        for (p0, p1) in ((la + s + 0.02, m - 0.045), (m + 0.045, lb - s - 0.02)):
            pane(p0, p1, mid + 0.10, hi)
            panel(p0 - 0.02, p1 + 0.02, lo, z0 + 0.66)
    elif kind == "flush":
        if R.random() < 0.5:
            pane(m - 0.11, m + 0.11, z0 + 1.28, z0 + 1.54)
        else:
            for i in range(3):
                pane(la + 0.13, la + 0.27, z0 + 0.95 + 0.27 * i, z0 + 1.12 + 0.27 * i)
    else:                                                            # plastic: a big moulded panel and a light in the top
        pane(la + 0.18, lb - 0.18, z0 + 1.12, hi)
        panel(la + 0.14, lb - 0.14, lo, z0 + 0.86)
    left = R.random() < 0.5
    k = la + 0.07 if left else lb - 0.07
    plate = enc(P["brass"] if kind not in ("upvc", "flush") else P["alu"], 0.4)
    zl = z0 + 0.755 if kind != "upvc" else z0 + 0.98
    f.box(m - 0.125, m + 0.125, d, d + 0.010, zl - 0.03, zl + 0.03, PAINT, plate, ch=0.004)        # letter plate
    f.box(m - 0.095, m + 0.095, d + 0.010, d + 0.014, zl - 0.016, zl + 0.016, PAINT, plate, ch=0.002)
    if kind in ("upvc", "flush"):
        f.box(k - 0.018, k + 0.018, d, d + 0.012, z0 + 0.92, z0 + 1.12, PAINT, plate, ch=0.004)
        f.box(min(k, k + (0.11 if left else -0.11)), max(k, k + (0.11 if left else -0.11)), d + 0.035, d + 0.05, z0 + 1.02, z0 + 1.04, PAINT, plate, ch=0.004)
    else:
        f.cyl((k, d, z0 + 1.0), (k, d + 0.05, z0 + 1.0), 0.012, PAINT, knob, 8)
        f.cyl((k, d + 0.035, z0 + 1.0), (k, d + 0.065, z0 + 1.0), 0.030, PAINT, knob, 12)
        f.cyl((k, d, z0 + 1.22), (k, d + 0.008, z0 + 1.22), 0.022, PAINT, knob, 10)
        if kind in ("four", "six") and R.random() < 0.7:             # a ring knocker
            zk = z0 + 1.38
            f.cyl((m, d, zk + 0.05), (m, d + 0.02, zk + 0.05), 0.022, PAINT, knob, 10)
            f.tube([(m + 0.045 * math.sin(q * math.pi / 5), d + 0.025, zk + 0.045 * math.cos(q * math.pi / 5)) for q in range(11)], 0.007, PAINT, knob, 6)
    if R.random() < 0.2:
        f.print("nomail" if R.random() < 0.6 else "beware", m, zl + 0.10, 0.10, 0.083, d + 0.004, R.uniform(-2, 2))


def hood(f, a, b, kind, R):
    c = enc(P[R.choice(("white", "cream", "black", "green", "brown"))], 0.55)
    if kind == "canopy":                                             # a small lead-topped canopy on gallows brackets
        z = 2.52
        f.prism([(0.0, z), (0.56, z), (0.56, z + 0.09), (0.0, z + 0.30)], a - 0.28, b + 0.28, PAINT, enc(P["lead"], 0.7))
        f.box(a - 0.29, b + 0.29, 0.54, 0.575, z - 0.02, z + 0.10, PAINT, c, ch=0.006)
        for q in (a - 0.20, b + 0.13):
            f.box(q, q + 0.07, 0.0, 0.05, z - 0.62, z, PAINT, c, ch=0.006)
            f.box(q, q + 0.07, 0.05, 0.50, z - 0.07, z, PAINT, c, ch=0.004)
            f.poly(((q, 0.05, z - 0.55), (q + 0.07, 0.05, z - 0.55), (q + 0.07, 0.44, z - 0.07), (q, 0.44, z - 0.07)), PAINT, c)
            f.poly(((q + 0.07, 0.05, z - 0.44), (q, 0.05, z - 0.44), (q, 0.36, z - 0.07), (q + 0.07, 0.36, z - 0.07)), PAINT, c)
            for (u0, flip) in ((q, True), (q + 0.07, False)):
                pts = ((u0, 0.05, z - 0.55), (u0, 0.44, z - 0.07), (u0, 0.36, z - 0.07), (u0, 0.05, z - 0.44))
                f.poly(pts if flip else tuple(reversed(pts)), PAINT, c)
    elif kind == "case":                                             # pilasters, frieze and a cornice
        for q in (a - 0.25, b + 0.02):
            f.box(q, q + 0.23, 0.0, 0.07, PAVE, 2.42, PAINT, c, ch=0.008, skip="bu")
            f.box(q - 0.02, q + 0.25, 0.0, 0.10, PAVE, PAVE + 0.26, PAINT, c, ch=0.01, skip="bu")
            f.rim(q + 0.045, q + 0.185, PAVE + 0.40, 2.26, 0.07, 0.022, 0.012, PAINT, c)
            f.box(q - 0.015, q + 0.245, 0.0, 0.10, 2.36, 2.42, PAINT, c, ch=0.01)
        f.box(a - 0.27, b + 0.27, 0.0, 0.09, 2.42, 2.66, PAINT, c, ch=0.008)
        cornice(f, a - 0.32, b + 0.32, 0.06, 2.655, PAINT, c, 0.95)
    elif kind == "arch":
        surround(f, a, b, PAVE, 2.35, "arch", enc(lin((112, 58, 45)), 0.5))


def shutters(f, a, b, z0, z1, col):
    w = 0.40
    for q in (a - w - 0.05, b + 0.05):
        f.rim(q, q + w, z0, z1, 0.0, 0.055, 0.035, PAINT, col)
        n = 13
        for i in range(n):
            z = z0 + 0.06 + (z1 - z0 - 0.12) * i / n
            f.poly(((q + 0.05, 0.030, z), (q + w - 0.05, 0.030, z), (q + w - 0.05, 0.010, z + 0.10), (q + 0.05, 0.010, z + 0.10)), PAINT, col)


def guard(f, a, b, z):
    """An iron balcony guard in front of a tall first-floor window."""
    c = enc(P["iron"], 0.6)
    a, b = a - 0.12, b + 0.12
    for zz in (z + 0.04, z + 0.50):
        f.box(a, b, 0.17, 0.19, zz, zz + 0.022, PAINT, c, skip="")
        for q in (a, b - 0.02):
            f.box(q, q + 0.02, 0.0, 0.17, zz, zz + 0.022, PAINT, c)
    n = 13
    for i in range(n + 1):
        q = a + 0.01 + (b - a - 0.02) * i / n
        f.cyl((q, 0.18, z + 0.05), (q, 0.18, z + 0.51), 0.008, PAINT, c, 5, caps=False)


def meter_box(f, q, R):
    c = enc(P[R.choice(("plastic", "brown", "grey", "putty"))], 0.6)
    z, h, w = R.choice((0.50, 0.95)), 0.46, 0.33
    f.box(q - w / 2, q + w / 2, 0.0, 0.10, z, z + h, PAINT, c, ch=0.012, skip="b")
    f.rim(q - w / 2 + 0.02, q + w / 2 - 0.02, z + 0.02, z + h - 0.02, 0.10, 0.018, 0.006, PAINT, c)
    f.cyl((q - 0.09, 0.03, PAVE), (q - 0.09, 0.03, z), 0.014, PAINT, enc(P["mustard"] if R.random() < 0.3 else P["steel"], 0.6), 6, caps=False)


def air_brick(f, q, z, R):
    c = enc(P[R.choice(("terracotta", "iron", "iron"))], 0.6)
    f.box(q - 0.115, q + 0.115, 0.0, 0.010, z, z + 0.15, PAINT, c, ch=0.003)
    for i in range(3):
        for k in range(6):
            f.quad(q - 0.10 + 0.034 * k, q - 0.078 + 0.034 * k, z + 0.022 + 0.041 * i, z + 0.044 + 0.041 * i, 0.0108, PAINT, enc(P["black"], 0.1))


def scraper(f, q):
    c = enc(P["iron"], 0.9)
    for u in (q - 0.12, q + 0.10):
        f.box(u, u + 0.018, 0.05, 0.07, PAVE, PAVE + 0.20, PAINT, c, skip="")
    f.box(q - 0.12, q + 0.118, 0.052, 0.062, PAVE + 0.10, PAVE + 0.135, PAINT, c, skip="")


def flue(f, q, z):
    w = enc(P["plastic"], 0.6)
    f.cyl((q, 0.0, z), (q, 0.012, z), 0.085, PAINT, w, 16)
    f.cyl((q, 0.0, z), (q, 0.20, z), 0.052, PAINT, w, 14)
    f.cyl((q, 0.18, z), (q, 0.201, z), 0.036, PAINT, enc(P["black"], 0.1), 12)


def terrace(name, base, seed):
    R = random.Random(seed)
    n, hw, st = TERRACES[base]
    stucco = st == 3
    mb = MB(name)
    W, H = n * hw, st * SH
    fr = Frame(mb, (-W / 2, 0, 0), X)
    kinds = ["four", "four", "six", "glazed", "glazed", "flush", "upvc", "upvc"]
    cols = list(DOOR_PAINT)
    last = (None, None)
    empty = R.randrange(n) if R.random() < 0.55 else -1                       # which house stands empty, if any
    for i in range(n):
        f = fr.shift(i * hw)
        m = i % 2 == 1
        a, b = (hw - 1.45, hw - 0.45) if m else (0.45, 1.45)
        g0, g1 = (0.75, 3.05) if m else (1.95, 4.25)
        kind, cname = last
        while kind == last[0]:
            kind = "sheet" if i == empty else R.choice(kinds)
        while cname == last[1]:
            cname = R.choice(cols)
        last = (kind, cname)
        col = enc(DOOR_PAINT["white"] if kind == "upvc" and R.random() < 0.7 else DOOR_PAINT[cname], R.uniform(0.25, 0.8))
        worn_step(f, a - 0.06, b + 0.06, PAVE + 0.11)
        door(f, a, b, kind, col, R)
        h = R.choice(("case", "case", "canopy") if stucco else ("arch", "arch", "canopy", "case", "none"))
        if kind != "sheet":
            hood(f, a, b, h, R)
        inner = b if not m else a                                             # the door's side towards its window
        sg = 1 if not m else -1
        if kind != "sheet":
            f.print("bell4" if R.random() < 0.2 else "bell", inner + sg * (0.10 if h != "case" else 0.33), PAVE + 1.18, 0.045, 0.085, 0.006)
        if stucco and kind not in ("sheet", "upvc") and R.random() < 0.5:           # a professional man's plate, or the flats'
            f.box(inner + sg * (0.31 if h != "case" else 0.52) - 0.15, inner + sg * (0.31 if h != "case" else 0.52) + 0.15, 0.0, 0.018, PAVE + 1.32, PAVE + 1.45, PAINT, enc(P["brass"], 0.4), ch=0.004)
            f.print(R.choice(("plate0", "plate1", "plate2", "plate3")), inner + sg * (0.31 if h != "case" else 0.52), PAVE + 1.385, 0.28, 0.105, 0.0185)
        if R.random() < 0.6:
            meter_box(f, inner + sg * 0.27 if h != "case" else (g0 + g1) / 2 + sg * 1.42, R)
        if R.random() < 0.45:
            scraper(f, (a if not m else b) - sg * 0.22)
        for q in (g0 + 0.35, g1 - 0.35):
            if R.random() < 0.7:
                air_brick(f, q, 0.36, R)
        if R.random() < 0.5:
            air_brick(f, hw / 2, 2.78, R)
        # the windows
        style = R.choice(("old", "old", "new", "mixed", "mixed"))
        new = R.choice(("toplight", "tilt", "casement2"))
        wc = enc(P["plastic"], 0.3) if R.random() < 0.8 else enc(P["brown"], 0.5)
        head = R.choice(("none", "arch", "arch", "band")) if not stucco else R.choice(("hood", "band", "band", "gable"))
        hc = enc(P[R.choice(("white", "cream", "stone", "putty"))], 0.5) if stucco or head == "band" else enc(lin((R.randint(92, 128), R.randint(48, 66), R.randint(38, 50))), 0.5)
        wins = [(g0, g1, 0.85, 2.45, 0)] + [(p, q, s * SH + 0.8, s * SH + 2.4, s) for s in range(1, st) for p, q in ((0.7, 1.85), (hw - 1.85, hw - 0.7))]
        sh = R.random() < (0.25 if stucco else 0.04)
        sc = enc(DOOR_PAINT[cname], 0.6)
        for j, (p, q, z0, z1, s) in enumerate(wins):
            if head != "none":
                surround(f, p, q, z0, z1, head if s < 2 or head != "gable" else "band", hc)
            if i == empty:
                if s == 0 or R.random() < 0.6:
                    new_window(f, p, q, z0, z1, "boarded", R)
                continue
            if style == "new" or (style == "mixed" and R.random() < 0.45):
                new_window(f, p, q, z0, z1, new if s else "casement2" if new == "tilt" else new, R, wc)
            elif R.random() < 0.16:
                sill_things(f, p, q, z0, R, R.choice(("box", "pots", "pots")))
            if sh and s:
                shutters(f, p, q, z0, z1, sc)
            elif stucco and s == 1 and head != "gable" and R.random() < 0.55:
                guard(f, p, q, z0 - 0.02)
                stain(f, "rust", p - 0.11, z0 + 0.02, 0.14, 0.55, 0.031 if head == "band" else 0.056)
                stain(f, "rust", q + 0.11, z0 + 0.02, 0.14, 0.55, 0.031 if head == "band" else 0.056)
        if R.random() < 0.22:
            fu, fz = hw / 2 + R.uniform(-0.3, 0.3), 3.0 + R.choice((0.35, 2.1)) if not stucco else 5.6
            flue(f, fu, fz)
            stain(f, "moss", fu, fz - 0.05, 0.28, 0.9)
        if R.random() < (0.5 if i == empty else 0.07):                        # a house agent's board
            blade(f, hw / 2 + 0.35, 3.55 if not stucco else 6.6, 0.04, "agent%d" % R.choice((0, 0, 1, 1, 2)), 0.62, 0.83)
        if R.random() < 0.15:
            alarm_box(f, hw / 2, H - 1.0, 0.0, R)
        if stucco:                                                            # channelled ground floor, a band, a cornice
            c0 = OWN
            if R.random() < 0.7:
                holes = [(a - (0.27 if h == "case" else 0.0), b + (0.27 if h == "case" else 0.0), 0.0, 2.7 if h == "case" else 2.36, 0), (g0 - 0.16, g1 + 0.16, 0.70, 2.62, 0)]
                z = 0.50
                while z < 2.75:
                    f_ = [w for w in holes if w[2] < z + 0.27 and w[3] > z]
                    xs = [0.03] + sorted(v for w in f_ for v in (w[0], w[1])) + [hw - 0.03]
                    for k in range(0, len(xs), 2):
                        f.box(xs[k], xs[k + 1], 0.0, 0.016, z, z + 0.27, WALL, c0, ch=0.008)
                    z += 0.30
            f.box(0.0, hw, 0.0, 0.05, 2.90, 3.12, PAINT, hc, ch=0.012)
            f.box(0.0, hw, 0.0, 0.03, H - 0.52, H - 0.44, PAINT, hc, ch=0.008)
            cornice(f, 0.0, hw, 0.02, H - 0.36, PAINT, hc, 0.85)
        else:
            if R.random() < 0.5:                                              # a dentil course under the gutter
                dentils(f, 0.02, hw - 0.02, 0.0, H - 0.34, OWN, 0.25, WALL, 0.115, 0.15, 0.055)
                f.box(0.0, hw, 0.0, 0.055, H - 0.19, H - 0.13, WALL, OWN, ch=0.004)
            if R.random() < 0.4:
                f.box(0.0, hw, 0.0, 0.022, 2.98, 3.13, WALL, OWN, ch=0.004)
    # pipes on the party walls between two front doors, a soil stack now and then, cables along the whole row
    for i in range(0, n + 1):
        u = min(max(i * hw, 0.09), W - 0.09)
        if i % 2 == 0 and (0 < i < n or R.random() < 0.6):
            if R.random() < 0.5:
                stain(fr, "moss", u + R.uniform(-0.1, 0.1), H - R.choice((0.15, 1.9, 3.7)), 0.5, 1.7)
            pipe(fr, u, PAVE, H - 0.12, 0.075, 0.038, enc(P[R.choice(("black", "black", "green", "brown", "grey", "white"))], R.uniform(0.5, 0.9)), hopper=False)
        elif i % 2 and i < n and R.random() < 0.28:                           # a soil stack, with its branch
            c = enc(P[R.choice(("black", "grey"))], 0.7)
            fr.cyl((u, 0.09, PAVE), (u, 0.09, H - 0.14), 0.055, PAINT, c, 12, caps=False)
            fr.tube([(u, 0.09, 3.45), (u + 0.20, 0.075, 3.56), (u + 0.42, 0.06, 3.60), (u + 0.44, 0.0, 3.60)], 0.032, PAINT, c, 8)
            for z in (0.9, 2.6, 4.4):
                fr.cyl((u, 0.09, z), (u, 0.09, z + 0.1), 0.066, PAINT, c, 12)
                fr.box(u - 0.10, u + 0.10, 0.0, 0.03, z + 0.03, z + 0.07, PAINT, c)
    cables(fr, 0.2, W - 0.2, 2.86 if not stucco else 3.17, 0.0, R, R.randint(1, 3))
    q = R.randrange(n) * hw + hw / 2                                          # an aerial lead down from the eaves
    pts = [(q, 0.012, H - 0.14)]
    z = H - 0.14
    while z > 3.3:
        z -= R.uniform(0.4, 0.8)
        pts.append((q + R.uniform(-0.03, 0.03), 0.014, max(z, 3.2)))
    fr.tube(pts, 0.005, PAINT, enc(P[R.choice(("white", "black"))], 0.4), 4)
    return mb


VARIANTS = [("SM_Front_Houses4_%s" % c, "SM_City_Terrace4", 400 + i) for i, c in enumerate("ABCDE")] + [("SM_Front_Houses5_%s" % c, "SM_City_Terrace5", 500 + i) for i, c in enumerate("ABCDE")] + \
           [("SM_Front_Houses6_%s" % c, "SM_City_Terrace6", 600 + i) for i, c in enumerate("ABCDE")] + [("SM_Front_Houses3R_%s" % c, "SM_City_Terrace3R", 300 + i) for i, c in enumerate("ABCDEF")]


def numbers():
    """Every near house's number beside its door, running along the real streets."""
    with open(os.path.join(BASE, "export", "city", "TD_City_Layout.json")) as fh:
        layout = json.load(fh)
    sides = {}
    for key, bt in sorted(layout["batches"].items()):
        if bt["mesh"] not in TERRACES or key.endswith("|far"):
            continue
        for (x, y, z, yaw, sz) in bt["items"]:
            q = round(yaw) % 360
            sides.setdefault((q, round(y if q % 180 == 0 else x)), []).append((x if q % 180 == 0 else y, bt["mesh"], x, y, yaw))
    mb = MB("SM_Front_Numbers")
    for (q, line), rows in sorted(sides.items()):
        R = random.Random(q * 7919 + line)
        num = 1 if q in (0, 90) else 2                                        # odd on one side of the street, even on the other
        for (_, mesh, x, y, yaw) in sorted(rows):
            n, hw, st = TERRACES[mesh]
            t = math.radians(-yaw)
            fr = Frame(mb, (x / 100.0 - n * hw / 2 * math.cos(t), -y / 100.0 - n * hw / 2 * math.sin(t), 0.0), (math.cos(t), math.sin(t), 0.0))
            order = range(n) if q in (0, 270) else range(n - 1, -1, -1)       # so that the numbers climb the same way on both sides
            for i in order:
                m = i % 2 == 1
                u = i * hw + (hw - 1.45 - 0.42 if m else 1.45 + 0.42)
                s, z = str(num), PAVE + 1.62
                num += 2
                if R.random() < 0.06:
                    continue                                                  # lost
                k = R.random()
                pre, h, d = ("d", 0.105, 0.007) if k < 0.45 else ("w", 0.12, 0.0045)
                w = h * 0.78
                L = w * len(s)
                if k > 0.72:
                    fr.box(u - L / 2 - 0.035, u + L / 2 + 0.035, 0.0, 0.010, z - h / 2 - 0.03, z + h / 2 + 0.03, PAINT,
                           enc(P[R.choice(("black", "navy", "charcoal", "green"))], 0.35), ch=0.003)
                    d = 0.0115
                for j, c in enumerate(s):
                    fr.print(pre + c, u - L / 2 + w * (j + 0.5), z, w, h, d, R.uniform(-3, 3) if k < 0.2 else 0.0)
    return mb


def build(only=None):
    out = [(terrace(name, base, seed), base, None) for name, base, seed in VARIANTS if not only or name in only]
    if (not only or "SM_Front_Numbers" in only) and os.path.exists(os.path.join(BASE, "export", "city", "TD_City_Layout.json")):
        out.append((numbers(), "world", [0.0, 0.0]))
    return out
