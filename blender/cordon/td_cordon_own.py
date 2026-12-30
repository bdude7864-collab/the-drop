"""THE DROP - mission 1.8: Eli's own anchor beside the old bolt, three days old (Linux side): SM_Cordon_Own_Stud stays in the wall, SM_Cordon_Own_Hanger is plate, washer and nut,
SM_Cordon_Own_Kara a used screw gate karabiner with a short sewn sling. One origin for the three: on the wall in the bolt's axis, X out of the wall, Z up."""
import math
import sys

import numpy as np

import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_lib import F, TAU, fbm, mix, rot, sm, spline, unit

STUD, HANG, KARA = "SM_Cordon_Own_Stud", "SM_Cordon_Own_Hanger", "SM_Cordon_Own_Kara"
H = X.Hanger(turn=58, xm=3.6, thick=3.0, eye=31.5, hole=11.0, ra=15.0, rb=16.5, waist=13.5, s0=11.8, bend_r=5.0, phi=70, groove=0, seed=3, wobble=0.0)
ROD = 5.3


def kara_frame():
    """Where the karabiner's top bar lies in the eye, and how the karabiner hangs from there: u along the wall, v up, w out of the wall."""
    q = np.array([[0.0, -H.eye]]) - H.g * (H.hole - ROD - 0.15)
    at = H.place(q, np.zeros(1))[0]
    M = rot((0, 0, 1), -9) @ rot((0, 1, 0), 3.0) @ rot((1, 0, 0), 4.0)
    return at, M


def on_kara(P):
    """(u, v, w) in the karabiner's own plane into the world."""
    at, M = kara_frame()
    P = np.asarray(P, float)
    return np.stack([P[..., 2], P[..., 0], P[..., 1]], -1) @ M.T + at


SPINE = [(-24.6, -20.5), (-23.0, -8.5), (-13.5, -0.8), (0, 0.6), (13.5, -1.2), (24.0, -9.5), (27.2, -24), (26.6, -50), (24.6, -76), (17.5, -91), (3, -96.5), (-11.5, -94.5), (-21.5, -86.5), (-25.2, -76.5)]


def karabiner(m, **k):
    c = spline([(u, v, 0) for u, v in SPINE], 84)
    s = np.linspace(0, 1, 84)
    r = ROD * (1 - 0.10 * sm(0.42, 0.52, s) * sm(0.72, 0.62, s))
    m.tube("body", on_kara(c), r, 14, up=on_kara([0, 0, 1]) - on_kara([0, 0, 0]), **k)
    a, b = np.array([-25.2, -75.5, 0.0]), np.array([-24.7, -21.5, 0.0])
    line = lambda t0, t1, n: on_kara(a + (b - a) * np.linspace(t0, t1, n)[:, None])  # noqa: E731
    m.tube("gate", line(0.0, 1.0, 5), 4.55, 14, **k)
    # the sleeve, with flats milled into it that the fingers find, screwed up to the nose
    n = 40
    prof = [(4.6, 0), (6.7, 0), (7.25, 0.6), (7.25, 5.0), (6.75, 5.5), (6.75, 6.5), (7.25, 7.0), (7.25, 23.0), (6.75, 23.5), (6.75, 24.5), (7.25, 25.0), (7.25, 28.4), (6.7, 29.0), (4.6, 29.0)]
    ax = on_kara(b) - on_kara(a)
    ax = unit(ax)
    t = unit(np.cross(ax, [1, 0, 0]))
    m.lathe("sleeve", prof, n, np.stack([t, np.cross(ax, t), ax], 1), on_kara(a + (b - a) * 0.455), cuts=[1, 12], **k)
    # the pin of the hinge
    w = on_kara([0, 0, 1]) - on_kara([0, 0, 0])
    t = unit(np.cross(w, [0, 0, 1]))
    m.lathe("pin", [(0, -5.75), (1.7, -5.7), (2.0, -5.3), (2.0, 5.3), (1.7, 5.7), (0, 5.75)], 14, np.stack([t, np.cross(w, t), w], 1), on_kara([-25.2, -78.5, 0]), cuts=[2, 3], **k)


def webbing(m, part, path, across, width, thick, **k):
    """Flat webbing along a path; across: which way its width lies, at every point."""
    P = np.asarray(path, float)
    t = unit(np.gradient(P, axis=0))
    a = np.broadcast_to(np.asarray(across, float), P.shape)
    a = unit(a - t * np.einsum("ij,ij->i", a, t)[:, None])
    n = np.cross(t, a)
    h, d, e = width / 2, thick / 2, thick * 0.32
    ring = [(-h, -d + e), (-h + e, -d), (-h * 0.5, -d), (0, -d), (h * 0.5, -d), (h - e, -d), (h, -d + e), (h, d - e), (h - e, d), (h * 0.5, d), (0, d), (-h * 0.5, d), (-h + e, d), (-h, d - e), (-h, -d + e)]
    q = np.array(ring)
    g = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    G = P[:, None] + q[None, :, :1] * a[:, None] + q[None, :, 1:] * n[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    o = np.ones((1, len(q)))
    L = np.stack([s[:, None] * o, q[None, :, 0] * np.ones((len(P), 1)), q[None, :, 1] * np.ones((len(P), 1))], -1)
    m.grid(part, G, np.stack([s[:, None] * o, g[None, :] * np.ones((len(P), 1))], -1), L, flip=False, **k)
    for i, f in ((0, True), (-1, False)):
        m.add(part, np.concatenate([G[i][:-1], [P[i]]]), np.stack([np.arange(14), (np.arange(14) + 1) % 14, np.full(14, 14)], 1)[:, ::-1 if f else 1], np.concatenate([q[:-1], [[0, 0]]]), np.column_stack([np.full(15, s[i]), np.append(q[:-1, 0], 0), np.append(q[:-1, 1], 0)]), **k)


def sling(m, **k):
    """Hung in the basket of the karabiner, 20 cm down, sewn together above, its lower end an open loop."""
    c = on_kara([0.5, -96.5, 0])
    w = on_kara([0, 0, 1]) - on_kara([0, 0, 0])
    u = on_kara([1, 0, 0]) - on_kara([0, 0, 0])
    R_ = ROD + 1.15
    pts = [c + w * R_ * math.cos(a) + np.array([0, 0, 1]) * R_ * math.sin(a) for a in np.linspace(0, math.pi, 7)]
    down = lambda x, z, y=0.0: np.array([c[0] + x, c[1] + y, c[2] - z])  # noqa: E731
    front = [down(5.6, 9, 0.2), down(2.6, 24, 0.6), down(1.45, 36, 0.9), down(1.3, 62, 1.6), down(1.8, 82, 2.2), down(7.5, 112, 3.4), down(11.5, 146, 4.2), down(9.5, 180, 4.6), down(4.0, 197, 4.6)]
    back = [down(-3.0, 196, 4.4), down(-7.6, 178, 4.0), down(-7.0, 146, 3.4), down(-3.0, 112, 2.6), down(-0.9, 82, 1.9), down(-1.05, 62, 1.4), down(-1.0, 36, 0.8), down(-2.3, 24, 0.5), down(-5.6, 9, 0.1)]
    line = pts[::-1] + front + [down(0.6, 200.5, 4.6)] + back
    P = spline(line, 92, True)
    f = np.linspace(0, 1, len(P))
    turn = 0.32 * np.sin(f * TAU) + 0.10 * np.sin(f * TAU * 3 + 1)
    ac = u * np.cos(turn)[:, None] + w * np.sin(turn)[:, None]
    webbing(m, "web", P[:-1], ac[:-1], 15.5, 2.1, **k)


def dust_ring(m, **k):
    def f(P):
        r = np.hypot(P[:, 1], P[:, 2])
        a = np.arctan2(P[:, 2], P[:, 1])
        ring = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        wide = 12.5 + 5 * fbm(ring, 0.6, 3, 3)
        h = 2.3 * np.exp(-((r - 6.4) / 2.6) ** 2) * (0.75 + 0.9 * fbm(ring, 0.5, 5)) + 1.5 * sm(wide, 6, r)
        run = 1.6 * np.exp(-((P[:, 1] - 1.0 - 2 * fbm(P * [0, 0, 1], 14, 6)) / (4.6 + 0.06 * -P[:, 2])) ** 2) * sm(-46, -8, P[:, 2]) * (P[:, 2] < 2)
        h = np.maximum(h, run) + 0.30 * fbm(P, 2.4, 7, 3) + 0.16 * fbm(P, 0.9, 8, 2) - 0.35
        return P[:, 0] - h
    m.soft("dust", f, (-1.6, -21, -50), (5, 21, 20), 0.6, 1300, obj=STUD, dens=0.8, smooth=80, whole=True, drop=lambda c, n: (c[:, 0] < -1.2) | (np.hypot(c[:, 1], c[:, 2]) < 4.2), **k)


def build():
    m = K.Mesh(44)
    X.thread(m, 0.0, 30.0, n=22, obj=STUD)
    dust_ring(m)
    H.build(m, step=2.4, obj=HANG)
    X.washer(m, 5.15, od=20, obj=HANG)
    X.nut(m, 7.15, turn=22, obj=HANG)
    karabiner(m, obj=KARA)
    sling(m, obj=KARA)
    return m


def paint(A):
    p, l = A.p, A.l
    q = A.on
    edge = sm(0.35, 0.80, 1 - A.rays(24, 1.3, inner=True))
    st, pl, nt, ws = q("stud", "studend"), q("plate"), q("nut"), q("washer")
    zinc = (1.0, 0.985, 0.93)
    X.steel(A, st, 211, 0.62, 0.42, age=0.12, metal=0.84, film=0.10, stain=0.0, pits=0.2, tint=zinc)
    X.steel(A, pl, 221, 0.62, 0.42, age=0.12, metal=0.80, film=0.08, stain=0.0, pits=0.0, grain=l)
    X.steel(A, nt, 231, 0.62, 0.40, age=0.12, metal=0.82, film=0.10, stain=0.0, pits=0.0, tint=zinc)
    X.steel(A, ws, 241, 0.62, 0.40, age=0.12, metal=0.82, film=0.10, stain=0.0, pits=0.0, tint=zinc)
    m = st | pl | nt | ws
    X.rubbed(A, m * 1.0, edge, 0.6, 7)
    X.scratches(A, (m * 0.7).astype(F), 251, 500)
    # the spanner has bitten the corners of the nut, and turned a bright ring into the washer
    A.lay(nt * edge * sm(-0.1, 0.2, fbm(p, 2, 252)) * 0.8, (0.80, 0.785, 0.75), 0.24, 1.0)
    # a depth mark in red felt pen near the end of the stud
    A.lay(q("stud") * sm(0.7, 0.4, np.abs(p[:, 0] - 24.2 + 0.4 * fbm(p, 3, 253))) * sm(-0.35, 0.1, fbm(p, 2.2, 254)) * 0.85, (0.33, 0.022, 0.020), 0.55, 0.1)
    # mud off a glove
    s = sm(0.22, 0.40, fbm(p, (16, 11, 7), 261, 4)) * (0.55 + 0.45 * sm(-0.1, 0.3, fbm(p, (9, 1.2, 9), 262, 3)))
    A.lay(m * s * 0.85, np.array([0.125, 0.092, 0.062]) * (1 + 0.6 * fbm(p, 0.8, 263, 3))[:, None], 0.93, 0.0)
    A.h += m * s * 0.05 * fbm(p, 1.0, 264, 3)
    X.dust(A, m * 1.0, 265, 0.7, dirt=(0.10, 0.078, 0.055), pale=(0.24, 0.21, 0.17), lo=0.25, hi=0.62, lying=0.12)
    # drill dust
    d = q("dust")
    A.lay(d * 1.0, np.array([0.40, 0.365, 0.305]) * (1 + 0.32 * fbm(p, 4, 271) + 0.35 * fbm(p, 0.6, 272, 3))[:, None], 0.98, 0.0)
    A.h += d * 0.10 * fbm(p, 0.6, 273, 3)
    # the karabiner: grey anodising, worn through to bright metal where rope and hangers have run
    b, g, sl, pn = q("body"), q("gate"), q("sleeve"), q("pin")
    X.steel(A, b | g, 301, 0.27, 0.45, age=0.35, metal=0.80, film=0.25, stain=0.15, pits=0.4, tint=(0.96, 1.0, 1.04))
    X.steel(A, pn, 305, 0.50, 0.36, film=0.1, stain=0.0, pits=0.0)
    at, M = kara_frame()
    w = (p - at) @ M                                                     # w: out of the wall, u, v
    top, low = np.exp(-(w[:, 1] / 13) ** 2) * sm(-16, -2, w[:, 2]), np.exp(-(w[:, 1] / 15) ** 2) * sm(-84, -96, w[:, 2])
    side = sm(0.30, 0.95, np.abs(A.n @ M[:, 0]))
    bare = np.clip(1.1 * np.maximum(top, low) + 0.42 * side + 0.45 * fbm(p, (9, 9, 22), 306) - 0.20, 0, 1)
    A.lay((b * sm(0.25, 0.55, bare + 0.45 * fbm(p, 0.9, 307))).astype(F), np.array([0.62, 0.615, 0.60]) * (1 + 0.2 * fbm(p, 2, 308))[:, None], 0.36, 1.0)
    X.scratches(A, ((b | g) * (0.35 + 0.65 * bare)).astype(F), 309, 2600, (0.8, 9), 0.95, 0.007)
    X.steel(A, sl, 311, 0.075, 0.48, age=0.3, metal=0.75, film=0.2, stain=0.0, pits=0.0, tint=(0.80, 0.95, 1.25))
    kn = np.abs(((l[:, 0] / TAU * 34 + l[:, 2] * 0.42) % 1) - 0.5) + np.abs(((l[:, 0] / TAU * 34 - l[:, 2] * 0.42) % 1) - 0.5)
    zone = sl & (l[:, 2] > 7.2) & (l[:, 2] < 22.8)
    A.h += zone * 0.22 * np.clip(kn, 0, 0.7)
    A.lay(zone * sm(0.55, 0.85, kn) * np.clip(0.55 + 1.2 * fbm(p, 5, 312), 0, 1) * 0.8, (0.58, 0.575, 0.565), 0.36, 1.0)
    A.lay(sl * edge * 0.75, (0.60, 0.595, 0.585), 0.34, 1.0)
    kk = b | g | sl | pn
    A.lay(kk * sm(0.24, 0.46, fbm(p, 12, 313, 4)) * 0.45, np.array([0.115, 0.087, 0.060]) * (1 + 0.6 * fbm(p, 0.8, 314, 3))[:, None], 0.93, 0.0)
    X.dust(A, kk * 1.0, 315, 0.85, dirt=(0.070, 0.055, 0.040), lo=0.35, hi=0.75, lying=0.12)
    # webbing: a twill, faded where the light got at it, furred at its edges, dark along the folds; sewn with a pale thread
    r = q("web")
    s, y = l[:, 0], l[:, 1]
    tw = (s / 1.55 + np.abs(y) / 1.9) % 1
    fib = fbm(np.stack([s, y, l[:, 2]], 1), (1.4, 0.22, 0.6), 321, 3)
    rib = np.sqrt(np.clip(1 - (2 * tw - 1) ** 2, 0, 1))
    fade = sm(-0.25, 0.35, fbm(p, 60, 322, 3) + 0.10 * fbm(p, 6, 323))
    col = mix(np.array([0.235, 0.030, 0.026]), np.array([0.36, 0.105, 0.080]), fade[:, None])
    A.lay(r * 1.0, col * (1 + 0.30 * fib + 0.35 * (rib - 0.7))[:, None], 0.92, 0.0)
    A.h += r * (0.13 * rib + 0.05 * fib)
    fur = r * sm(6.4, 7.7, np.abs(y))
    A.lay(fur * 0.55, (0.47, 0.22, 0.18), 0.97, 0.0)
    z = p[:, 2] - on_kara([0.5, -96.5, 0])[2]
    for z0, z1 in ((-30, -41), (-60, -71)):
        zone = r & (z < z0) & (z > z1) & (np.abs(y) < 6.6)
        t = (z - z0) / (z1 - z0)
        tack = np.abs(((y / 1.35 + 0.5 * np.sign(np.sin(t * 40))) % 1) - 0.5)
        A.h += zone * 0.22 * sm(0.45, 0.10, tack)
        A.lay(zone * sm(0.42, 0.16, tack) * 0.95, np.array([0.40, 0.355, 0.285]) * (1 + 0.8 * fib + 0.5 * fbm(p, 5, 330))[:, None], 0.88, 0.0)
        A.lay(zone * sm(0.30, 0.48, tack) * 0.6, (0.07, 0.018, 0.015), 0.95, 0.0)
    dirt = sm(-0.05, 0.42, fbm(p, 26, 324, 4) + 0.15 * fib + 0.25 * sm(-150, -205, z))
    A.lay(r * dirt * 0.70, np.array([0.125, 0.088, 0.058]) * (1 + 0.4 * fib)[:, None], 0.95, 0.0)
    A.ao[:] = np.clip(mix(A.ao, 1.0, 0.12), 0, 1)


if __name__ == "__main__":
    m = build()
    A = K.Atlas(m, 2048, name="Own", rays=36, far=11.0)
    for o in (STUD, HANG, KARA):
        print(o, {s: sum(len(i["P"]) for i in m.isl if i["part"] == s and i["obj"] == o) for s in sorted({i["part"] for i in m.isl})})
    paint(A)
    A.save("Own")
    for o in (STUD, HANG, KARA):
        A.fbx(o, "M_Cordon_Own")
    if "look" in sys.argv:
        K.stage(0.5, wall=(0.13, 0.105, 0.08))
        mt = K.textured("Own")
        for o in (STUD, HANG, KARA):
            A.object(o, mat=mt)
        K.shoot("/tmp/cordon/w/Own_all.png", (560, -150, 30), (10, 25, -140), 66, (620, 900), 10, lamp=5.0)
        K.shoot("/tmp/cordon/w/Own_near.png", (190, -70, 40), (14, 14, -42), 66, (760, 900), 10, lamp=0.8)
