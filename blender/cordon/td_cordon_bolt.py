"""THE DROP - mission 1.8, the bolt that is not his: SM_Cordon_Bolt_Tag, _Bolt_B, _Bolt_C (Linux side: python3 blender/cordon/td_cordon_bolt.py [tag] [bc] [look]).

Origin on the wall in the bolt's axis, X out of the wall, Z up, millimetres here and metres in the FBX. A 10 mm stud in grey resin, a washer standing a little off the plate because the
wire of the tag was caught under it, a 17 mm nut, a bent plate whose eye is worn on its upper edge, limescale over the plate and over a corner of the tag.
"""
import math
import sys

import numpy as np

import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_lib import F, TAU, fbm, mix, rot, sm, smin, spline, unit

GRAY = (0.170, 0.162, 0.148)
TAG_AT, TAG_HOLE = np.array([9.3, -27.0, -33.5]), (0.0, 5.7)
TAG_M = rot((0, 0, 1), -7) @ rot((0, 1, 0), 7) @ rot((1, 0, 0), -6.5)


def tag_place(q, h):
    a, b = q[:, 0], q[:, 1]
    curl = 0.35 * (a / 17) ** 2 - 0.25 * (b / 9) ** 2 + 0.10 * np.sin(a * 0.45 + 1) * np.cos(b * 0.5)
    e = 0.12
    n = np.stack([np.ones_like(a), -0.7 * a / 289, 0.5 * b / 81], 1)
    del e
    P = np.stack([np.zeros_like(a), a, b], 1) + curl[:, None] * [1, 0, 0] + np.asarray(h)[:, None] * unit(n)
    return P @ TAG_M.T + TAG_AT


def tag(m, **k):
    def f(a, b):
        u, v = np.abs(a) - 17 + 2.6, np.abs(b) - 9 + 2.6
        return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - 2.6
    ol = K.contour(f, (-19, -11), (19, 11), 0.05, 1.3)
    t = np.linspace(0, -TAU, 18, endpoint=False)
    m.slab("tag", ol, [np.stack([TAG_HOLE[0] + 1.55 * np.cos(t), TAG_HOLE[1] + 1.55 * np.sin(t)], 1)], 1.0, 0.27, tag_place, 2.4, **k)


def wire(m, r=0.52, **k):
    """Two strands from under the washer, twisted, open again into a loop through the tag's hole."""
    hole = tag_place(np.array([TAG_HOLE]), np.zeros(1))[0]
    nrm = TAG_M @ [1, 0, 0]
    a0, a1 = np.array([7.6, -11.3, -11.6]), np.array([9.0, -19.0, -20.3])
    ax = unit(a1 - a0)
    u = unit(np.cross(ax, [1, 0, 0]))
    w = np.cross(ax, u)
    t = np.linspace(0, 1, 26)
    for sg, start in ((1, [(6.62, -3.0, -5.4), (6.62, -6.3, -8.0)]), (-1, [(6.62, -5.6, -1.6), (6.62, -8.9, -5.6)])):
        c = a0 + (a1 - a0) * t[:, None]
        q = sg * 0.98 * r * (np.cos(t * TAU * 1.9)[:, None] * w + np.sin(t * TAU * 1.9)[:, None] * u) + c
        way = hole + nrm * sg * 2.9
        pts = np.concatenate([start, q[::3], [q[-1] + (way - q[-1]) * 0.45 + nrm * sg * 1.0, way + (hole - way) * 0.05 + np.array([0, 0, 0.7]), hole + nrm * sg * 1.15 - [0, 0, 1.05], hole - [0, 0, 1.0]]])
        m.tube("wire", spline(pts, 58), r, 7, caps=sg > 0, **k)
    # the cut end of one strand
    e = np.array([8.1, -12.6, -12.2])
    m.tube("wire", spline([a0 + ax * 1.0, e + [0.9, 0.6, -1.4], e + [2.6, 1.6, -2.2], e + [4.2, 1.7, -2.4]], 9), r, 7, **k)


def resin(m, h, seed, obj, faces=3000, drip=True, dens=0.7):
    """What the stud was set in: pressed out all round under the plate, wiped off with a finger on one side, run down a little on the other."""
    def f(P):
        x = P[:, 0]
        yz = P[:, 1:]
        a, b = yz @ h.T[1:], -(yz @ h.D[1:])
        r = np.hypot(a, b)
        d = np.maximum(r - h.ra, np.minimum(-b - 14, 0) * 0 - 50)                       # out of the plate's round head
        th = np.arctan2(yz[:, 1], yz[:, 0])
        ring = np.stack([np.cos(th), np.sin(th), 0 * th], 1)
        wide = 5.6 + 4.6 * fbm(ring, 0.55, seed, 3) + 1.4 * np.cos(th - 2.3)
        q = np.clip(d / np.maximum(wide, 1.2), 0, 1.7)
        flat = P * [0, 1, 1]
        hx = np.where(q < 1, 5.6 * np.sqrt(np.clip(1 - q ** 2.2, 0, 1)), -5 * (q - 1))
        hx = hx * (0.80 + 0.75 * fbm(flat, 9, seed + 3, 3) + 0.30 * fbm(ring, 0.30, seed + 5, 2)) - 0.3
        e = (x - np.where(d < 0, 3.1, hx)) * 0.62
        if drip:
            for (p, g, r0, r1) in (((2.4, -15.8, -8.5), (1.4, -19.4, -24.5), 3.4, 2.2), ((1.8, 15.5, 11.5), (0.6, 19.5, 8.5), 3.6, 2.2), ((2.0, -4, 18.5), (0.9, -10, 21.0), 3.2, 2.4)):
                p, g = np.array(p), np.array(g)
                t = np.clip((P - p) @ (g - p) / ((g - p) @ (g - p)), 0, 1)
                e = smin(e, np.linalg.norm(P - p - t[:, None] * (g - p), axis=1) - (r0 + (r1 - r0) * t) * (1 + 0.5 * fbm(P, 7, seed + 7, 2)), 3.0)
        return np.maximum(e + 0.42 * fbm(P, 3.6, seed + 9, 3), -9 - x)
    m.soft("resin", f, (-9.5, -31, -33), (8.5, 31, 31), 0.7, faces, obj=obj, dens=dens, smooth=85,
           drop=lambda c, n: (c[:, 0] < -6.5) | ((c[:, 0] < 4.0) & (np.hypot(c[:, 1], c[:, 2]) < h.ra - 2.5)))


FLOW = np.array([(-2, 21), (-8, 13.5), (-10.6, 3), (-9.0, -9.5), (-9.6, -17), (-10.5, -23), (-11.5, -29)], float)


def crust(m, metal, seed, obj, flow=FLOW, lo=(1.5, -30, -48), hi=(24, 14, 22), thick=2.1, wide=4.3, faces=5200, extra=(), dens=0.9):
    """Limescale: as thick as the water that ran there left it. It bridges what lies close together, and hangs in little drops from the lower edges."""
    segs = np.concatenate([flow[:-1], flow[1:]], 1)

    def f(P):
        d = K.dist_to(metal, P, 7.0)
        w, _ = K.seg_dist(P[:, 1:] + 3.4 * np.stack([fbm(P, 8, seed + 11, 3), fbm(P, 8, seed + 12, 3)], 1) * [1.6, 1.0], segs)
        t = thick * np.exp(-(w / wide) ** 2) * (1 + 1.5 * fbm(P, 6, seed, 3)) - 0.42
        for (c, r, h) in extra:
            t = np.maximum(t, h * np.exp(-(np.linalg.norm(P - np.array(c), axis=1) / r) ** 2) * (1 + 0.8 * fbm(P, 5, seed + 4, 3)) - 0.40)
        t = t + 0.30 * fbm(P, 1.7, seed + 2, 3) * sm(-0.3, 0.6, t)
        # little steps across the flow
        t = t + 0.09 * np.sin(P[:, 2] * 3.6 + 9 * fbm(P, 7, seed + 6, 3)) * sm(0.2, 0.9, t)
        f1, _, _ = K.cells(P, 1.5, seed + 8)
        t = t + 0.30 * (0.45 - f1) * sm(0.0, 0.7, t)
        return d - t
    m.soft("crust", f, lo, hi, 0.5, faces, obj=obj, dens=dens, smooth=80, drop=lambda c, n: K.dist_to(metal, c, 4.0) < 0.02)


def build(kind):
    m = K.Mesh(44)
    if kind == "tag":
        o = "SM_Cordon_Bolt_Tag"
        h = X.Hanger(turn=20, seed=1, groove=2.2)
        h.build(m, obj=o)
        tag(m, obj=o, dens=1.45)
        X.washer(m, 7.2, M=rot((0, 0.6, 1), 1.6), obj=o)
        X.nut(m, 9.2, obj=o)
        X.thread(m, 8.0, 25.6, obj=o)
        wire(m, obj=o)
        metal = m.tri(o, ("plate", "washer", "nut", "tag", "wire"))
        crust(m, metal, 5, o, extra=(((9.5, -11.5, -26.0), 4.6, 2.6), ((6.0, -13.0, 6.0), 4.0, 1.7)))
        resin(m, h, 3, o)
        return m, {o: h}
    a, b = "SM_Cordon_Bolt_B", "SM_Cordon_Bolt_C"
    hb = X.Hanger(turn=-32, seed=5, groove=0.9, phi=44)              # B: its nut came loose, and the plate has swung down to one side
    hb.build(m, obj=a, step=2.1)
    X.washer(m, 6.3, M=rot((0, 1, 0.3), 2.2), obj=a)
    X.nut(m, 8.6, turn=41, obj=a)
    X.thread(m, 7.5, 27.0, n=28, obj=a)
    crust(m, m.tri(a), 17, a, flow=np.array([(4, 20), (7, 12), (10, 2), (2, -13), (-6, -22), (-12, -31)], float), lo=(1.5, -34, -48), hi=(26, 24, 22), thick=1.7, faces=2600)
    resin(m, hb, 13, a, faces=1500, drip=False)
    hc = X.Hanger(turn=12, seed=9, groove=1.3, phi=52)
    hc.build(m, obj=b, step=2.1)
    X.washer(m, 6.3, M=rot((0, 1, 0.3), -1.2), obj=b)
    X.nut(m, 8.4, turn=5, obj=b)
    X.thread(m, 7.5, 23.0, n=28, obj=b)
    cord(m, hc, b)
    crust(m, m.tri(b, ("plate", "washer", "nut")), 29, b, flow=np.array([(-6, 21), (-3, 11), (-11, -2), (-7, -14), (-2, -20)], float), lo=(1.5, -30, -48), hi=(26, 24, 22), thick=1.9, faces=2400)
    resin(m, hc, 23, b, faces=1500, drip=False)
    return m, {a: hb, b: hc}


def cord(m, h, obj):
    """12 cm of old cord, still knotted through the eye, its end frayed."""
    e = h.place(np.array([[0.0, -h.eye - 11.0]]), np.zeros(1))[0]
    r = 2.9
    loop = np.array([e + [4.5, 1.5, 6], e + [6.2, 0.5, 1], e + [2.5, 0, -5.5], e + [-5.5, -0.5, -5.5], e + [-8.5, -1, 1], e + [-6.0, 0.5, 7.0], e + [0.5, 2.0, 9.6]])
    m.tube("cord", spline(loop, 40, True), r, 9, caps=False, obj=obj)
    k = e + np.array([-1.5, 1.0, -10.5])
    q = np.linspace(0, TAU * 1.55, 30)
    m.tube("cord", np.stack([k[0] + 4.6 * np.cos(q), k[1] + 4.9 * np.sin(q), k[2] - 1.1 * q], 1), r, 9, obj=obj)
    tail = spline([k + [0, 0, 0], k + [1, 1.5, -14], k + [-0.5, 3.5, -42], k + [0.8, 2.0, -74], k + [0.4, 4.2, -96]], 34)
    m.tube("cord", tail, np.linspace(r, r * 1.12, 34), 9, obj=obj, caps=False)
    g = np.random.default_rng(4)
    end = tail[-1]
    for _ in range(26):
        a, l = g.uniform(0, TAU), g.uniform(9, 24)
        o = np.array([math.cos(a), math.sin(a), 0]) * g.uniform(0.3, 2.6)
        s = np.array([math.cos(a), math.sin(a), 0]) * g.uniform(1.0, 7.5)
        m.tube("strand", spline([end + o * 0.8 + [0, 0, 3], end + o + [0, 0, -2], end + o + s * 0.5 + [0, 0, -l * 0.5], end + o + s + g.normal(0, 1.2, 3) + [0, 0, -l]], 7), g.uniform(0.28, 0.5), 4, obj=obj, caps=False)


# ------------------------------------------------------------------ paint
def paint(A, H, seed=0):
    p, l, n = A.p, A.l, A.n
    q = A.on
    edge = 1 - A.rays(24, 1.3, inner=True)                               # 1 where the metal is thin behind the surface: along its edges
    plate, tg, nt, ws, st, wr = q("plate"), q("tag"), q("nut"), q("washer"), q("stud", "studend"), q("wire")
    X.steel(A, plate, 11 + seed, 0.30, 0.53, metal=0.80, grain=l, film=1.0)
    X.steel(A, tg, 31 + seed, 0.40, 0.56, metal=0.72, grain=l[:, [1, 0, 2]], film=1.15, stain=1.1)
    X.steel(A, nt, 41 + seed, 0.43, 0.48, metal=0.85, film=0.8, pits=0.6)
    X.steel(A, ws, 51 + seed, 0.45, 0.48, metal=0.85, film=0.8, pits=0.6)
    X.steel(A, st, 61 + seed, 0.40, 0.50, metal=0.85, film=0.7, pits=0.5)
    X.steel(A, wr, 71 + seed, 0.36, 0.50, metal=0.80, film=0.9, pits=0.0)
    metal = plate | tg | nt | ws | st | wr
    e = sm(0.35, 0.80, edge)
    X.rubbed(A, (plate | nt | ws | tg) * 1.0, e, 0.62, 7 + seed)
    X.scratches(A, (plate * 1.0 + tg * 0.55 + nt * 0.8 + ws * 0.8).astype(F), 101 + seed, 900)
    # the end of the stud, sawn off
    s = q("studend")
    saw = fbm(np.stack([p[:, 1] * 0.94 + p[:, 2] * 0.34, p[:, 1] * 0.02, 0 * p[:, 0]], 1), (0.35, 9, 9), 3, 3, 0.7)
    A.h += s * 0.03 * saw
    A.r += s * 0.10 * saw
    # streaks: what the water brought down with it, brown, darker at their rims
    low = sm(6, -10, p[:, 2] + 9 * fbm(p * [1, 1, 0.2], 9, 21 + seed))
    s1 = fbm(p, (6, 2.1, 34), 22 + seed, 4)
    s2 = fbm(p, (4, 0.8, 24), 23 + seed, 3)
    run = sm(0.02, 0.30, s1 + 0.35 * s2) * low
    rim = np.exp(-((s1 + 0.35 * s2 - 0.03) / 0.035) ** 2) * low
    k = metal * np.clip(0.72 * run + 0.45 * rim, 0, 1) * np.clip(0.5 + 0.9 * np.clip(n[:, 0], 0, 1), 0, 1)
    A.lay(k * 0.80, np.array([0.140, 0.068, 0.026]) * (1 + 0.5 * s2)[:, None], 0.66, 0.25)
    X.dust(A, metal * 1.0, 81 + seed, lying=0.22)
    # where the karabiner has worked, year in, year out: on top of the eye, down to the bright steel
    for o, h in H.items():
        m = plate & A.of(o)
        w, d = h.near(l[:, 0], l[:, 1])
        if h.groove > 0:
            wide = np.exp(-(w / 0.40) ** 2) * m
            bed = wide * sm(1.5, 0.25, d + 0.35 * fbm(p, 2.2, 8))
            halo = np.exp(-(w / 0.62) ** 2) * m * np.exp(-(np.clip(d, 0, 20) / 5.0) ** 2)
            k = min(1.15, h.groove / 1.7)
            fine = A.lines(501 + seed, 5200, (0.8, 5), 1.0, 0.2)
            A.c *= 1 - (0.42 * k * m * np.exp(-(w / 0.75) ** 2) * np.exp(-((d - 6.2) / 2.6) ** 2))[:, None]          # what it pushed aside
            A.lay(halo * np.clip(1.05 + 1.5 * fbm(p, 2.4, 77), 0, 1) * k, (0.92, 0.905, 0.87), 0.38, 1.0)
            A.lay(halo * fine * 0.8 * k, (0.95, 0.94, 0.91), 0.30, 1.0)
            A.lay(bed * k ** 0.5, (0.94, 0.93, 0.90), 0.34 + 0.10 * fine, 1.0)
            A.h -= (0.010 * fine * np.clip(halo + bed, 0, 1) * k).astype(F)
        # round the eye the skin of the years is thinner all the way
        A.lay(m * sm(1.6, 0.1, np.abs(d)) * 0.30, (0.52, 0.505, 0.47), 0.38, 1.0)
    # letters
    if tg.any():
        t = np.where(tg & (l[:, 2] > 0.3))[0]
        stroke = X.struck([("CARRICK DEV.", -14.5, -0.65, 3.0, 2.30), ("SB-07", -9.0, -7.0, 4.7, 4.05)], 12)
        X.punch(A, t, l[t][:, :2], stroke, 0.27, 0.23)
    if nt.any():
        t = np.where(nt & (l[:, 2] < 0.5))[0]
        ang = np.degrees(np.arctan2(l[t][:, 1], l[t][:, 0]))
        for a0, word in ((90, "A4"), (270, "80")):
            u = np.radians(a0 - ang)
            rr = np.hypot(l[t][:, 0], l[t][:, 1])
            Q = np.stack([np.sin(u) * 7.0, rr * np.cos(np.clip(u, -1.2, 1.2)) - 6.1], 1)
            ok = (np.abs(((ang - a0 + 180) % 360) - 180) < 60) & (rr > 5.9)
            if ok.any():
                X.punch(A, t[ok], Q[ok], X.struck([(word, -0.75, 0, 1.35, 1.35)], 5 + a0, 0.5), 0.13, 0.09, 0.7)
    # limescale: cream and ochre in bands, wet looking where it is thick, and a white breath on the metal round it
    c = q("crust")
    if c.any():
        band = fbm(p + 1.2 * np.stack([fbm(p, 5, 88), fbm(p, 5, 89), 2 * fbm(p, 5, 90)], 1), (8, 8, 3.2), 91 + seed, 4)
        lump = fbm(p, 1.1, 92 + seed, 3)
        col = mix(np.array([0.50, 0.455, 0.365]), np.array([0.27, 0.185, 0.100]), sm(0.02, 0.50, band + 0.35 * fbm(p, 7, 93 + seed))[:, None])
        col = mix(col, np.array([0.62, 0.59, 0.52]), sm(0.10, 0.45, fbm(p, 3.4, 94 + seed))[:, None] * 0.75)
        A.lay(c * 1.0, col * (1 + 0.28 * lump)[:, None], 0.52 + 0.25 * lump + 0.2 * band, 0.0)
        A.h += c * (0.070 * lump + 0.016 * np.sin(p[:, 2] * 8 + 14 * fbm(p, 5, 95 + seed)) + 0.018 * fbm(p, 0.35, 96 + seed, 2))
        A.lay(c * sm(0.62, 0.25, A.ao + 0.2 * lump) * 0.7, (0.115, 0.075, 0.042), 0.85, 0.0)
        for o in H:
            w = np.where(metal & A.of(o))[0]
            d = K.dist_to(A.m.tri(o, ("crust",)), p[w], 9.0)
            f = np.zeros(A.k, F)
            f[w] = np.exp(-np.abs(d) / 1.5) * np.clip(0.85 + 0.9 * fbm(p[w], 2.4, 97 + seed), 0, 1)
            A.lay(f * 0.85, (0.40, 0.365, 0.30), 0.70, 0.0)
            A.h += 0.05 * f * (0.6 + fbm(p, 1.0, 98 + seed))
    # resin: a grey putty with pin holes, pushed about by a finger, dirty where it meets the rock
    s = q("resin")
    if s.any():
        n1 = fbm(p, 9, 111 + seed)
        th = np.arctan2(p[:, 2], p[:, 1])
        rr = np.hypot(p[:, 1], p[:, 2])
        fing = fbm(np.stack([rr, th * 5, 0 * th], 1), (1.1, 9, 9), 112 + seed, 3)
        A.lay(s * 1.0, np.array(GRAY) * (1 + 0.35 * n1 + 0.10 * fing)[:, None], 0.60 + 0.16 * n1 + 0.06 * fing, 0.0)
        A.h += s * (0.055 * fing + 0.05 * fbm(p, 1.3, 113 + seed))
        f1, _, i = K.cells(p, 1.9, 114 + seed)
        pit = s * sm(0.23, 0.15, f1 / (0.22 + 0.9 * i ** 3)) * (i > 0.45) * (fbm(p, 6, 119 + seed) > 0.0)
        A.h -= 0.16 * pit
        A.lay(pit * 0.8, (0.045, 0.040, 0.034), 0.9, 0.0)
        A.lay(s * np.clip(sm(3.6, 0.2, p[:, 0] + 5.0 * n1) + 0.6 * sm(0.0, 0.35, fbm(p, 5, 117 + seed)), 0, 1) * 0.88, np.array([0.175, 0.145, 0.108]) * (1 + 0.6 * fbm(p, 0.8, 115 + seed, 3))[:, None], 0.95, 0.0)
        A.lay(s * sm(0.05, 0.35, s1 + 0.3 * s2) * low * 0.55, (0.11, 0.062, 0.03), 0.7, 0.0)
        X.dust(A, s * 1.0, 121 + seed, 0.8, dirt=(0.062, 0.050, 0.038), lo=0.15, hi=0.55)
    r = q("cord", "strand")
    if r.any():
        braid(A, r, (0.30, 0.235, 0.155), seed, 1.45, 0.9)
    A.ao = np.clip(mix(A.ao, 1.0, 0.12), 0, 1).astype(F)


def braid(A, r, col, seed=0, pitch=2.4, dirt=0.8, mark=(0.10, 0.028, 0.022)):
    """Kernmantle: threads that cross on the sheath. l: the way along, the angle round, the radius."""
    p, l = A.p, A.l
    a, b = l[:, 0] / pitch, l[:, 1] / TAU * 8
    u, v = (a + b), (a - b)
    cu, cv = u - np.floor(u), v - np.floor(v)
    over = (np.floor(u) + np.floor(v)) % 2
    k = np.where(over > 0.5, cu, cv)
    h = np.sqrt(np.clip(1 - (2 * k - 1) ** 2, 0, 1))
    fib = fbm(np.stack([l[:, 0], l[:, 1] * l[:, 2], 0 * a], 1), 0.35, 5 + seed, 3)
    tone = 1 + 0.35 * fbm(p, 18, 6 + seed) + 0.25 * fib + 0.22 * (h - 0.6)
    A.lay(r * 1.0, np.array(col) * tone[:, None], 0.90, 0.0)
    m = r * (((np.floor(u) % 8) < 1) & (over > 0.5)) * 0.55
    A.lay(m, np.array(mark) * tone[:, None], 0.90, 0.0)
    A.h += r * (0.16 * h + 0.05 * fib)
    A.lay(r * dirt * sm(-0.12, 0.40, fbm(p, 14, 7 + seed) + 0.2 * fib), (0.085, 0.062, 0.042), 0.95, 0.0)
    A.lay(r * sm(0.62, 0.15, h) * 0.38, (0.055, 0.042, 0.030), 0.95, 0.0)


def look(name, objs, tag="", size=(760, 680), samples=10):
    K.stage(0.35, wall=(0.13, 0.105, 0.08))
    mt = K.textured(name)
    for o in objs:
        A_[name].object(o, mat=mt)
    K.shoot("/tmp/cordon/w/%s%s_front.png" % (name, tag), (250, -20, 40), (8, -8, -14), 85, size, samples, lamp=1.2)
    K.shoot("/tmp/cordon/w/%s%s_tag.png" % (name, tag), (112, -40, -12), (9, -20, -26), 62, size, samples, lamp=0.35)
    K.shoot("/tmp/cordon/w/%s%s_eye.png" % (name, tag), (95, 45, 38), (14, 8, -18), 60, size, samples, lamp=0.35)


def look_bc():
    K.stage(0.35, wall=(0.13, 0.105, 0.08))
    mt = K.textured("BoltB")
    for o, y in (("SM_Cordon_Bolt_B", -55), ("SM_Cordon_Bolt_C", 55)):
        A_["BoltB"].object(o, mat=mt).location = (0, y / 1000, 0)
    K.shoot("/tmp/cordon/w/BoltB.png", (330, 0, 60), (8, 0, -38), 70, (1100, 760), 10, lamp=2.0)


A_ = {}
if __name__ == "__main__":
    todo = sys.argv[1:] or ["tag", "bc", "look"]
    for kind, name in (("tag", "Bolt"), ("bc", "BoltB")):
        if kind in todo:
            m, H = build(kind)
            A = A_[name] = K.Atlas(m, 2048, name=name, rays=40, far=11.0)
            for o in H:
                print(o, m.count(o), {s: sum(len(i["P"]) for i in m.isl if i["part"] == s and i["obj"] == o) for s in sorted({i["part"] for i in m.isl})})
            paint(A, H, 0 if kind == "tag" else 200)
            A.save(name)
            for o in H:
                A.fbx(o, "M_Cordon_" + name)
            if "look" in todo:
                if kind == "tag":
                    look(name, H)
                else:
                    look_bc()
