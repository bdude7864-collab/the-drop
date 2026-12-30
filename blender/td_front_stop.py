"""THE DROP - Halloran Road's two bus stops, built with td_front_kit.py's parts (that script builds and exports these too): a shelter
and the stop's plate on its pole, one pair on each side of the road, west of the zebra. They take the place of the two plain meshes of
td_city_busstop.py, whose boards were blank.

The shelter, 3.0 x 1.4 m, its back to the houses, its open side to the road (-Y here): painted steel with foot plates, a bowed roof
of clear sheets on ribs, three panes at the back and one at the far end with their band of dots, the timetable in its case, a red
perch, and at the end where one walks up a glazed case with a poster on both sides. The panes are as dirty as they are in December:
splash at the foot, runs, a name cut in with a key, papers taped up. On the south side one pane is gone, and its crumbs lie there.

The plate says what a plate says: whose stop it is, where the buses go, which ones; under it the timetable, readable from both sides.
Collision: boxes round the back, the ends, the front post, the roof and the perch; the pole.
"""
import math
import random

import td_front_estate as estate
from td_front_blocks import DIRT, ESTATE, pic, sheet
from td_front_kit import MB, P, PAINT, X, Frame, enc, lin

GLASS = "M_Front_Pane"                  # seen from both sides; its dirt is in it
STEEL = lin((60, 64, 68))
RED = lin((140, 26, 24))
L, D, H = 3.0, 1.40, 2.42               # length, depth, the underside of the fascia's top
RISE = 0.16


def clear(f, u0, u1, z0, z1, d, k, flip=False):
    """A sheet of glass or plastic. k: which of the two pictures of dirt."""
    a = estate.uv("pane%d" % (k % 2))
    f.quad(u0, u1, z0, z1, d, GLASS, uv=(a[2], a[1], a[0], a[3]) if flip else a)


def pane(f, u0, u1, z0, z1, d, k, R, scratch=False):
    """One sheet of glass: its dirt, its band of dots on both faces, perhaps a name."""
    clear(f, u0, u1, z0, z1, d, k, k % 3 == 0)
    b = Frame(f.mb, f.P(0.0, 0.0, 0.0), -f.t)                                           # the same sheet from behind: u runs the other way, d too
    n = (u1 - u0) / 0.94
    a = estate.uv("frit")
    for g, x0, x1, dd in ((f, u0, u1, d + 0.003), (b, -u1, -u0, -d + 0.003)):
        for zz in (1.36, 0.92):
            g.poly(((x0, dd, zz), (x1, dd, zz), (x1, dd, zz + 0.044), (x0, dd, zz + 0.044)), ESTATE, (1, 1, 1, 0.4), ((a[0], a[1]), (a[0] + (a[2] - a[0]) * min(1.0, n), a[1]), (a[0] + (a[2] - a[0]) * min(1.0, n), a[3]), (a[0], a[3])))
    if scratch:
        q = R.uniform(u0 + 0.22, u1 - 0.22)
        sheet(f, "scratch%d" % (k % 2), q - 0.20, q + 0.20, 1.44, 1.76, (), d + 0.005)


def shelter(name, stop, ad_out, ad_in, seed, broken=None):
    """stop: 0 or 1 (A, B). ad_out: the poster people see walking up; ad_in: the one inside. broken: the pane that is gone."""
    R = random.Random(seed)
    mb = MB(name)
    f = Frame(mb, (0, 0, 0), X)
    s, dark, galv = enc(STEEL, 0.62), enc(P["black"], 0.6), enc(P["steel"], 0.6)
    u0, u1 = -L / 2, L / 2
    # posts on their foot plates
    for u in (u0, u1 - 0.08):
        for d in (0.0, D - 0.08):
            f.box(u, u + 0.08, d, d + 0.08, 0.0, H - 0.12, PAINT, s, skip="t", ch=0.008)
            f.box(u - 0.04, u + 0.12, max(d - 0.04, -0.01), d + 0.12, 0.0, 0.010, PAINT, s, ch=0.003)
            for a, b in ((u - 0.022, d - 0.004), (u + 0.102, d - 0.004), (u - 0.022, d + 0.102), (u + 0.102, d + 0.102)):
                f.cyl((a, b, 0.008), (a, b, 0.024), 0.011, PAINT, galv, 6)
    # the fascia, with the stop's name along the road side, and the bowed roof
    a, b, c, e = u0 - 0.08, u1 + 0.08, -0.05, D + 0.12
    for x0, x1, y0, y1 in ((a, b, c, c + 0.05), (a, b, e - 0.05, e), (a, a + 0.05, c + 0.05, e - 0.05), (b - 0.05, b, c + 0.05, e - 0.05)):
        f.box(x0, x1, y0, y1, H - 0.14, H + 0.02, PAINT, s, skip="", ch=0.006)
    pic(f, "fascia%d" % stop, 0.0, H - 0.058, L, 0.1277, e + 0.002)
    n = 12
    arc = [(c + 0.025 + (e - c - 0.05) * i / n, H + 0.01 + RISE * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        (d0, z0), (d1, z1) = arc[i], arc[i + 1]
        g = estate.uv("pane%d" % stop)
        v0, v1 = g[1] + (g[3] - g[1]) * i / n, g[1] + (g[3] - g[1]) * (i + 1) / n
        f.poly(((a + 0.03, d1, z1), (b - 0.03, d1, z1), (b - 0.03, d0, z0), (a + 0.03, d0, z0)), GLASS, uv=((g[0], v1), (g[2], v1), (g[2], v0), (g[0], v0)), smooth=True)
        t = estate.uv("damp%d" % stop)                                                  # moss and wet leaves lie along its lower edges, seen from below
        for k in range(3):
            x0, x1 = a + 0.03 + (b - a - 0.06) * k / 3.0, a + 0.03 + (b - a - 0.06) * (k + 1) / 3.0
            p, q = t[1] + (t[3] - t[1]) * min(i, n - i) / (n * 0.62), t[1] + (t[3] - t[1]) * min(i + 1, n - i - 1) / (n * 0.62)
            s0, s1 = t[0] + (t[2] - t[0]) * k / 3.0, t[0] + (t[2] - t[0]) * (k + 1) / 3.0
            f.poly(((x0, d0, z0 - 0.009), (x1, d0, z0 - 0.009), (x1, d1, z1 - 0.009), (x0, d1, z1 - 0.009)), DIRT, (1, 1, 1, 0.4), ((s0, p), (s1, p), (s1, q), (s0, q)))
            f.poly(((x0, d1, z1 + 0.003), (x1, d1, z1 + 0.003), (x1, d0, z0 + 0.003), (x0, d0, z0 + 0.003)), DIRT, (1, 1, 1, 0.4), ((s0, q), (s1, q), (s1, p), (s0, p)))
    for u in (a + 0.04, u0 + L / 3.0, u0 + 2 * L / 3.0, b - 0.04):
        f.tube([(u, d, z - 0.018) for d, z in arc], 0.014, PAINT, s, 6)
    f.box(-0.55, 0.55, D * 0.52, D * 0.52 + 0.09, H + 0.03, H + 0.10, PAINT, enc(P["plastic"], 0.7), skip="", ch=0.01)        # the lamp
    f.tube([(u1 - 0.12, 0.04, H - 0.14), (u1 - 0.12, 0.10, H - 0.22), (u1 - 0.12, 0.10, 0.14), (u1 - 0.12, 0.17, 0.05)], 0.024, PAINT, s, 10, caps=True)      # the gutter's pipe
    # the back: rails, mullions, three panes
    x0, x1 = u0 + 0.08, u1 - 0.08
    f.box(x0, x1, 0.0, 0.05, 0.10, 0.15, PAINT, s, skip="", ch=0.005)
    f.box(x0, x1, 0.0, 0.05, H - 0.20, H - 0.14, PAINT, s, skip="", ch=0.005)
    m = [x0, u0 + L / 3.0 - 0.03, u0 + L / 3.0 + 0.03, u0 + 2 * L / 3.0 - 0.03, u0 + 2 * L / 3.0 + 0.03, x1]
    for k in (1, 3):
        f.box(m[k], m[k + 1], 0.0, 0.05, 0.15, H - 0.20, PAINT, s, skip="tu", ch=0.005)
    for k in range(3):
        if k == broken:                                                                 # gone: teeth left in the rail, crumbs on the slabs
            for _ in range(26):
                q, w, h = R.uniform(m[2 * k], m[2 * k + 1] - 0.05), R.uniform(0.02, 0.07), R.uniform(0.01, 0.06)
                low = R.random() < 0.7
                z = 0.15 if low else H - 0.20
                p = ((q, 0.03, z), (q + w, 0.03, z), (q + w * R.uniform(0.2, 0.8), 0.03, z + (h if low else -h)))
                g = estate.uv("pane0")
                f.poly(p if low else (p[1], p[0], p[2]), GLASS, uv=((g[0] + 0.01, g[1] + 0.05),) * 3)
            for _ in range(240):
                q, d, w = R.gauss((m[2 * k] + m[2 * k + 1]) / 2, 0.30), abs(R.gauss(0.0, 0.22)) - 0.12, R.uniform(0.003, 0.0065)
                f.box(q - w, q + w, d - w, d + w * R.uniform(0.4, 1.2), 0.001, 0.001 + w * R.uniform(0.9, 1.6), PAINT, enc(lin(R.choice(((150, 172, 164), (196, 208, 202), (110, 134, 128)))), 0.1), skip="u")
            continue
        pane(f, m[2 * k], m[2 * k + 1], 0.15, H - 0.20, 0.03, k + seed, R, scratch=k != 1)
    for k, (u, z, turn) in enumerate(((m[2] + 0.24, 1.62, -3.0), (m[4] + 0.55, 1.55, 4.0))):
        if (k + 1) != broken:
            pic(f, "flyer%d" % ((k * 2 + stop) % 3), u, z, 0.19, 0.27, 0.0365, turn)
    # the far end: glass, and the timetable in its case
    g = Frame(mb, f.P(u1 - 0.05, D - 0.08, 0.0), -f.n)                                  # its outside: u runs from the road to the wall
    g.box(0.0, D - 0.16, 0.0, 0.05, 0.10, 0.15, PAINT, s, skip="", ch=0.005)
    g.box(0.0, D - 0.16, 0.0, 0.05, H - 0.20, H - 0.14, PAINT, s, skip="", ch=0.005)
    pane(g, 0.0, D - 0.16, 0.15, H - 0.20, 0.03, 5, R, scratch=True)
    i = Frame(mb, f.P(u1 - 0.05, 0.08, 0.0), f.n)                                       # and its inside: from the wall to the road
    c0, c1 = 0.36, 0.92
    i.box(c0, c1, -0.012, 0.035, 1.06, 1.76, PAINT, s, skip="", ch=0.006)
    pic(i, "tt0", (c0 + c1) / 2, 1.41, 0.49, 0.60, 0.0365)
    i.rim(c0, c1, 1.06, 1.76, 0.035, 0.030, 0.014, PAINT, s)
    clear(i, c0 + 0.03, c1 - 0.03, 1.09, 1.73, 0.046, stop)
    # the near end: a case on two feet, a poster on each side behind plastic
    y0, y1, z0, z1 = 0.10, D - 0.10, 0.42, 2.22
    for d in (y0 + 0.10, y1 - 0.22):
        f.box(u0 + 0.01, u0 + 0.09, d, d + 0.12, 0.0, z0, PAINT, s, skip="tu", ch=0.006)
    f.box(u0 - 0.02, u0 + 0.12, y0, y1, z0, z1, PAINT, s, skip="", ch=0.016)
    for w, ad in ((Frame(mb, f.P(u0 - 0.02, y0, 0.0), f.n), ad_out), (Frame(mb, f.P(u0 + 0.12, y1, 0.0), -f.n), ad_in)):
        W = y1 - y0
        h = z1 - z0 - 0.12
        pic(w, ad, W / 2, (z0 + z1) / 2, h * 2.0 / 3.0, h, 0.004)
        for a_, b_ in ((0.05, W / 2 - h / 3.0), (W / 2 + h / 3.0, W - 0.05)):              # the white of the light box either side of the paper
            w.quad(a_, b_, z0 + 0.06, z1 - 0.06, 0.003, PAINT, enc(P["plastic"], 0.6))
        w.rim(0.03, W - 0.03, z0 + 0.03, z1 - 0.03, 0.0, 0.032, 0.020, PAINT, s)
        clear(w, 0.055, W - 0.055, z0 + 0.055, z1 - 0.055, 0.016, stop, ad == "ad1")
    # the perch: a bowed red board on two arms
    prof = [(0.10, 0.645), (0.20, 0.640), (0.29, 0.655), (0.335, 0.690), (0.340, 0.705), (0.325, 0.712), (0.28, 0.685), (0.20, 0.668), (0.10, 0.673)]
    f.prism(prof, -1.12, 1.12, PAINT, enc(RED, 0.72), smooth=True)
    for u in (-0.85, 0.85):
        f.box(u - 0.025, u + 0.025, 0.05, 0.30, 0.600, 0.640, PAINT, s, skip="", ch=0.004)
        f.box(u - 0.025, u + 0.025, 0.05, 0.09, 0.15, 0.62, PAINT, s, skip="", ch=0.004)
    f.cyl((0.46, 0.21, 0.668), (0.46, 0.21, 0.775), 0.030, PAINT, enc(P["cream"], 0.3), 14, r2=0.041)      # somebody's coffee
    f.cyl((0.46, 0.21, 0.775), (0.46, 0.21, 0.786), 0.043, PAINT, enc(P["black"], 0.2), 14)
    f.solid(u0, u1, -0.01, 0.05, 0.0, H)
    f.solid(u1 - 0.06, u1, 0.05, D, 0.0, H)
    f.solid(u0 - 0.02, u0 + 0.12, 0.05, D, 0.0, H)
    f.solid(a, b, c, e, H - 0.14, H + RISE)
    f.solid(-1.15, 1.15, 0.05, 0.34, 0.58, 0.71)
    return mb


def flag(name, stop):
    mb = MB(name)
    f = Frame(mb, (0, 0, 0), X)
    b = Frame(mb, (0, 0, 0), -X)
    s = enc(P["steel"], 0.75)
    f.cyl((0, 0, 0), (0, 0, 2.98), 0.038, PAINT, s, 16)
    f.cyl((0, 0, 2.98), (0, 0, 3.02), 0.043, PAINT, enc(P["black"], 0.5), 16, r2=0.024)
    f.cyl((0, 0, 0.0), (0, 0, 0.05), 0.062, PAINT, enc(P["stone"], 0.9), 14, r2=0.048)
    z0, z1 = 2.28, 2.88
    f.box(0.05, 0.50, -0.013, 0.013, z0, z1, PAINT, enc(P["grey"], 0.6), skip="", ch=0.003)
    f.box(0.040, 0.062, -0.020, 0.020, z0 - 0.01, z1 + 0.01, PAINT, s, skip="", ch=0.003)
    for z in (z0 + 0.08, z1 - 0.10):
        f.cyl((0, 0, z), (0, 0, z + 0.045), 0.045, PAINT, s, 16)
        f.box(0.03, 0.06, -0.022, 0.022, z, z + 0.045, PAINT, s, skip="", ch=0.003)
    pic(f, "flag%d" % stop, 0.281, (z0 + z1) / 2, 0.432, 0.576, 0.0142)
    pic(b, "flag%d" % stop, -0.281, (z0 + z1) / 2, 0.432, 0.576, 0.0142)
    for g, cell in ((f, "tt1"), (b, "tt1")):
        g.box(-0.20, 0.20, 0.040, 0.082, 1.16, 1.70, PAINT, enc(STEEL, 0.6), skip="", ch=0.006)
        pic(g, cell, 0.0, 1.43, 0.36, 0.49, 0.0835)
        g.rim(-0.20, 0.20, 1.16, 1.70, 0.082, 0.020, 0.012, PAINT, enc(STEEL, 0.6))
        clear(g, -0.18, 0.18, 1.18, 1.68, 0.091, stop, g is b)
        for z in (1.24, 1.60):
            f.cyl((0, 0, z), (0, 0, z + 0.03), 0.044, PAINT, s, 16)
    pic(f, "flyer2", 0.0, 0.92, 0.10, 0.142, 0.041, 4.0)
    f.solid(-0.045, 0.045, -0.045, 0.045, 0.0, 3.0)
    return mb


# Unreal cm and yaw: the shelters 30 cm off the houses' line, open to the road; the plates at the kerb, standing out over the pavement
STOPS = [("SM_Front_Shelter_N", (1350.0, 30.0, 0.0), lambda n: shelter(n, 0, "ad0", "ad1", 71)), ("SM_Front_Shelter_S", (-1000.0, 1370.0, 180.0), lambda n: shelter(n, 1, "ad1", "ad0", 72, broken=2)),
         ("SM_Front_BusFlag_N", (1650.0, 270.0, -90.0), lambda n: flag(n, 0)), ("SM_Front_BusFlag_S", (-1300.0, 1130.0, 90.0), lambda n: flag(n, 1))]


def build(only=None):
    return [(make(n), "street", list(at)) for n, at, make in STOPS if not only or n in only]
