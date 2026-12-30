"""THE DROP - mission 1.8: bolts, nuts, washers, hanger plates, and how steel looks after years in wet rock. Millimetres; X out of the wall, Z up."""
import math

import numpy as np

import td_cordon_lib as K
from td_cordon_lib import TAU, cells, contour, fbm, mix, sm, smin, unit

AXIS = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)          # turns a lathe's upright axis into the bolt's


def arc(cx, cy, rx, ry, a, b, n=9):
    t = np.radians(np.linspace(a, b, n))
    return [(cx + rx * math.cos(q), cy + ry * math.sin(q)) for q in t]


# The strokes of the letter punches: height 1, about 0.62 wide, the middle of the letter at x = 0.
S = 0.31
PUNCH = {
    "C": [arc(0.02, 0.5, 0.31, 0.5, 52, 308, 14)], "A": [[(-S, 0), (0, 1), (S, 0)], [(-0.2, 0.33), (0.2, 0.33)]],
    "R": [[(-0.27, 0), (-0.27, 1), (0.05, 1)] + arc(0.05, 0.76, 0.24, 0.24, 90, -90, 8) + [(-0.27, 0.52)], [(0.02, 0.52), (0.30, 0)]],
    "I": [[(0, 0), (0, 1)]], "K": [[(-0.26, 0), (-0.26, 1)], [(0.28, 1), (-0.26, 0.38)], [(-0.06, 0.60), (0.30, 0)]],
    "D": [[(-0.27, 0), (-0.27, 1), (-0.02, 1)] + arc(-0.02, 0.5, 0.31, 0.5, 90, -90, 12) + [(-0.27, 0)]],
    "E": [[(0.25, 1), (-0.25, 1), (-0.25, 0), (0.25, 0)], [(-0.25, 0.52), (0.18, 0.52)]], "V": [[(-S, 1), (0, 0), (S, 1)]],
    ".": [[(-0.03, 0.02), (0.03, 0.02)]], "-": [[(-0.20, 0.47), (0.20, 0.47)]], "/": [[(-0.2, 0), (0.2, 1)]],
    "S": [arc(0, 0.75, 0.27, 0.25, 25, 270, 11) + arc(0, 0.25, 0.28, 0.25, 90, -155, 11)],
    "B": [[(-0.27, 0), (-0.27, 1), (0.02, 1)] + arc(0.02, 0.765, 0.22, 0.235, 90, -90, 8) + [(-0.27, 0.53)], [(0.02, 0.53)] + arc(0.03, 0.265, 0.25, 0.265, 90, -90, 8) + [(-0.27, 0)]],
    "0": [arc(0, 0.5, 0.28, 0.5, 90, 450, 20)], "7": [[(-0.28, 1), (0.28, 1), (-0.08, 0)]], "4": [[(0.14, 0), (0.14, 1), (-0.28, 0.30), (0.30, 0.30)]],
    "8": [arc(0, 0.76, 0.22, 0.24, 90, 450, 14), arc(0, 0.26, 0.27, 0.26, 90, 450, 16)], "1": [[(-0.18, 0.78), (0.03, 1), (0.03, 0)]], "7b": [],
    "U": [[(-0.27, 1), (-0.27, 0.3)] + arc(0, 0.28, 0.27, 0.28, 180, 360, 9) + [(0.27, 1)]], "H": [[(-0.27, 0), (-0.27, 1)], [(0.27, 0), (0.27, 1)], [(-0.27, 0.5), (0.27, 0.5)]]}


def struck(lines, seed, wild=1.0):
    """lines: (text, x of the first letter's middle, y of the foot, height, pitch). Gives the strokes, which letter each belongs to, and per letter: middle, tilt of the blow, depth."""
    r = np.random.default_rng(seed)
    seg, own, let = [], [], []
    for t, x0, y0, h, pitch in lines:
        for i, ch in enumerate(t):
            if ch == " ":
                continue
            a, o = math.radians(r.normal(0, 3.2) * wild), r.normal(0, 0.05 * h, 2) * wild
            ca, sa = math.cos(a), math.sin(a)
            c = np.array([x0 + i * pitch, y0]) + o
            for line in PUNCH[ch]:
                p = np.array(line, float) - [0, 0.5]
                p = np.stack([p[:, 0] * ca - p[:, 1] * sa, p[:, 0] * sa + p[:, 1] * ca], 1) * h + c + [0, h / 2]
                seg += [(*u, *v) for u, v in zip(p[:-1], p[1:])]
                own += [len(let)] * (len(p) - 1)
            f = r.uniform(0, TAU)
            let.append((c[0], c[1] + h / 2, math.cos(f) * r.uniform(0, 0.55) / h * wild, math.sin(f) * r.uniform(0, 0.55) / h * wild, r.uniform(0.72, 1.12)))
    return np.array(seg), np.array(own), np.array(let)


def punch(A, q, Q, strokes, w=0.27, deep=0.22, dirt=0.9, ink=(0.026, 0.019, 0.013)):
    """Strikes the letters into the texels q, whose places on the sheet are Q (n, 2)."""
    seg, own, let = strokes
    d, k = K.seg_dist(Q, seg)
    o = let[own[k]]
    m = np.clip(o[:, 4] * (1 + (Q[:, 0] - o[:, 0]) * o[:, 2] + (Q[:, 1] - o[:, 1]) * o[:, 3]), 0.25, 1.35)
    ww = w * (0.72 + 0.28 * m)
    A.h[q] += (-deep * m * np.clip(1 - d / ww, 0, 1) ** 0.8 + 0.035 * m * np.exp(-((d - ww * 1.32) / (0.38 * w)) ** 2)).astype(K.F)
    full = np.zeros(A.k, K.F)
    P3 = A.p[q]
    full[q] = sm(ww * 0.98, ww * 0.45, d) * np.clip(dirt * (0.75 + 0.8 * fbm(P3, 2.2, 5)), 0, 1)
    A.lay(full, ink, 0.92, 0.0)
    lip = np.zeros(A.k, K.F)
    lip[q] = np.exp(-((d - ww * 1.25) / (0.30 * w)) ** 2) * np.clip(0.55 + 0.9 * fbm(P3, 1.7, 9), 0, 1)
    A.lay(lip * 0.75, (0.62, 0.605, 0.57), 0.30, 1.0)
    A.ao[q] *= (1 - 0.55 * sm(ww * 1.05, ww * 0.3, d)).astype(K.F)


# ------------------------------------------------------------------ parts
def thread(m, x0, x1, r=5.0, pitch=1.5, n=36, part="stud", end=True, turn=0.0, **k):
    """A right hand thread along X with its chamfered end; four rows to the turn follow the helix."""
    root = r - 0.61 * pitch
    ph, rad = np.array([0.0, 0.13, 0.45, 0.63]), np.array([r, r, root, root])
    th = np.linspace(0, TAU, n + 1)
    rows, rr = [], []
    for i in range(-1, int((x1 - x0) / pitch) + 2):
        for p, q in zip(ph, rad):
            rows.append(x0 + (i + p) * pitch + pitch * (th / TAU))
            rr.append(np.full(n + 1, q))
    X = np.clip(np.stack(rows, 1), x0, x1)
    Q = np.minimum(np.stack(rr, 1), root - 0.1 + (x1 - X) * 1.0)
    a = th[:, None] + turn
    P = np.stack([X, Q * np.cos(a), Q * np.sin(a)], -1)
    m.grid(part, P, np.stack([th[:, None] * r * np.ones(X.shape), X * 1.25], -1), np.stack([X, Q, a * np.ones(X.shape)], -1), smooth=32, **k)
    if end:
        m.lathe(part + "end", [(root - 0.1, x1), (root * 0.5, x1), (0.0, x1)], n, AXIS, **k)


def nut(m, x0, af=17.0, high=8.0, turn=13.0, part="nut", bore=5.05, at=(0, 0), **k):
    """A hexagon nut whose outer face stands at x0 + high."""
    off = np.array([-30, -22, -14, -8, -4, -2, 0, 2, 4, 8, 14, 22])
    dg = np.concatenate([30 + 60 * i + off for i in range(6)] + [[360.0]])
    d = np.radians((dg + 30) % 60 - 30)
    rh = af / 2 / np.cos(d)
    rh = smin(rh, np.full_like(rh, af / 2 * 1.128), 0.25)
    rc = af / 2 * 0.955
    zi = np.clip((rh - rc) * 0.577, 0.05, None)
    o = np.ones_like(rh)
    th = np.radians(dg + turn)

    def ring(r, z):
        return np.stack([x0 + high - z, at[0] + r * np.cos(th), at[1] + r * np.sin(th)], -1)
    top = [(rh, zi + 0.16), (rh - 0.22, zi - 0.03), (o * (rc + 0.12), 0.05 * o), (o * (rc - 0.15), 0 * o), (o * (bore + 0.75), 0 * o), (o * bore, 0.7 * o)]
    G = np.stack([ring(*q) for q in top], 1)
    R_ = np.stack([q[0] for q in top], 1)
    UV = np.stack([R_ * np.cos(th)[:, None], R_ * np.sin(th)[:, None]], -1)
    m.grid(part, G, UV, np.stack([UV[..., 0], UV[..., 1], np.zeros_like(R_)], -1), smooth=28, **k)
    side = [(rc * o, high * o), (rh - 0.22, high - zi + 0.03), (rh, high - zi - 0.16), (rh, zi + 0.16)]
    G = np.stack([ring(*q) for q in side], 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rh * np.cos(th)), np.diff(rh * np.sin(th))))])
    z = np.stack([q[1] for q in side], 1)
    m.grid(part, G, np.stack([s[:, None] * np.ones_like(z), -z], -1), np.stack([s[:, None] * np.ones_like(z), z, np.ones_like(z)], -1), smooth=28, **k)


def washer(m, x0, od=21.0, bore=10.6, t=2.0, part="washer", M=np.eye(3), **k):
    a, b, e = od / 2, bore / 2, 0.35
    m.lathe(part, [(b, 0), (a - e, 0), (a - 0.1, 0.1), (a, e), (a, t - e), (a - 0.1, t - 0.1), (a - e, t), (b + 0.2, t), (b, t - 0.3)], 44, M @ AXIS, (x0, 0, 0), cuts=[1, 6], **k)


class Hanger:
    """A bent hanger plate. a runs to its right, b up the plate; the bolt's hole is at (0, 0), the middle of the eye at (0, -eye)."""

    def __init__(self, turn=20.0, xm=4.5, thick=3.0, eye=33.5, hole=11.5, ra=16.5, rb=18.5, waist=13.0, s0=12.5, bend_r=5.5, phi=48.0, groove=1.7, flip=1.0, seed=1, wobble=0.12):
        self.__dict__.update(locals())
        t = math.radians(turn)
        self.D, self.T = np.array([0, math.sin(t), -math.cos(t)]), np.array([0, math.cos(t), math.sin(t)])
        p = math.radians(phi)
        up = np.array([self.T[2], -self.D[2] * math.cos(p)])                  # the world's up in the plate's wing
        self.g = unit(up)

    def place(self, q, h):
        s, p = -q[:, 1], math.radians(self.phi)
        th = np.clip((s - self.s0) / self.bend_r, 0, p)
        far = np.clip(s - self.s0 - self.bend_r * p, 0, None)
        x = self.xm + self.bend_r * (1 - np.cos(th)) + far * math.sin(p)
        S_ = np.minimum(s, self.s0) + self.bend_r * np.sin(th) + far * math.cos(p)
        n = np.cos(th)[:, None] * np.array([1.0, 0, 0]) - np.sin(th)[:, None] * self.D
        P = np.column_stack([x, 0 * x, 0 * x]) + q[:, :1] * self.T + S_[:, None] * self.D + np.asarray(h)[:, None] * n
        w = fbm(np.column_stack([q, 0 * s]), 26, self.seed, 2) * self.wobble * sm(12, 24, np.hypot(q[:, 0], q[:, 1]))
        return P + w[:, None] * n

    def outline(self):
        e = self.eye

        def f(a, b):
            t = np.clip(-b / e, 0, 1)
            return smin(smin(np.hypot(a, b) - self.ra, np.hypot(a, b + t * e) - self.waist, 5.0), np.hypot(a, b + e) - self.rb, 6.0)
        return contour(f, (-26, -60), (26, 24), 0.1, 1.25)

    def eye_line(self):
        e, g, r = self.eye, self.g, 5.1
        c = self.hole + self.groove - r

        def f(a, b):
            d = np.hypot(a, b + e) - self.hole
            return d if self.groove <= 0 else smin(d, np.hypot(a - g[0] * c, b + e - g[1] * c) - r, 0.7)

        def space(q):
            v = unit(q + [0, e])
            return 1.15 - 0.55 * np.exp(-((1 - v @ g) / 0.12) ** 2) * (self.groove > 0)
        return contour(f, (-16, -e - 16), (16, -e + 16), 0.05, space)[::-1]

    def near(self, a, b):
        """How close a place on the plate is to the worn groove: the angle round the eye from it, and the distance to the eye's edge."""
        v = np.stack([a, b + self.eye], -1)
        d = np.linalg.norm(v, axis=-1)
        cosv = (v @ self.g) / np.maximum(d, 1e-6)
        c = self.hole + self.groove - 5.1
        e = np.minimum(d - self.hole, np.hypot(a - self.g[0] * c, b + self.eye - self.g[1] * c) - 5.1)
        return np.arccos(np.clip(cosv, -1, 1)), e

    def build(self, m, part="plate", edge=0.42, step=1.7, **k):
        def r(q):
            w, _ = self.near(q[:, 0], q[:, 1])
            return edge + (0.98 * np.exp(-(w / 0.40) ** 2) if self.groove > 0 else 0)
        m.slab(part, self.outline(), [self.eye_line()], self.thick, r, self.place, step, **k)


# ------------------------------------------------------------------ steel
def steel(A, q, seed=1, tone=0.43, rough=0.47, film=1.0, stain=1.0, grain=None, scratches=1.0, tint=(1.0, 0.985, 0.95), pits=1.0, age=1.0, metal=1.0):
    """The bare metal of the texels q (a mask), with what the years did to its shine. metal: less than 1 for a skin that scatters light, so that a single lamp shows it from every side. grain: places whose first coordinate runs across the rolling lines."""
    p, w = A.p, q.astype(K.F)
    v = 1 + age * 0.42 * fbm(p, 11, seed) + (0.06 + 0.16 * age) * fbm(p, 1.6, seed + 1, 3)
    if grain is not None:
        g = fbm(grain, (0.16, 14, 14), seed + 2, 3, 0.65)
        v = v + 0.16 * g
        A.h += w * 0.0016 * g
        A.r += 0.05 * g * w
    v = v * mix(1.0, 0.62, age * sm(0.02, 0.45, fbm(p, 13, seed + 21)))                    # the darker skin that wet rock leaves on steel
    A.lay(w, (tone * v)[:, None] * np.array(tint), rough + (0.10 + 0.16 * age) * fbm(p, 7, seed + 3) + (0.08 + 0.08 * age) * fbm(p, 0.7, seed + 4, 3), metal)
    if grain is not None:
        A.r += 0.07 * g * w
    A.h += w * 0.004 * fbm(p, 0.55, seed + 5, 3)
    if pits:
        f1, _, i = cells(p, 0.8, seed + 6)
        k = w * sm(0.26, 0.12, f1) * (i > 0.80) * pits
        A.h -= 0.022 * k
        A.lay(0.55 * k, (0.10, 0.075, 0.05), 0.75, 0.3)
    # a brown breath over the metal, stronger in the lee of things
    t = w * sm(-0.02, 0.42, fbm(p, 8, seed + 7) + 0.35 * (1 - A.ao)) * 0.85 * stain
    A.c *= 1 - t[:, None] * (1 - np.array([0.80, 0.60, 0.38], K.F))
    # dried water: a grey film with rings where drops stood
    f1, f2, i = cells(p, 4.2, seed + 8)
    ring = np.exp(-((f1 - 0.20 - 0.22 * i) / 0.030) ** 2) * (i > 0.45)
    A.lay(w * film * np.clip(0.34 * sm(0.0, 0.42, fbm(p, 6, seed + 9)) + 0.24 * ring, 0, 1), (0.27, 0.255, 0.225), 0.78, 0.15)


def scratches(A, q, seed, n=700, mm=(1.2, 13), strength=1.0, deep=0.005, px=1.6):
    s = A.lines(seed, n, mm, px, 0.5) * q * strength
    A.lay(s * 0.85, (0.66, 0.645, 0.61), 0.27, 1.0)
    A.h -= deep * s
    d = A.lines(seed + 1, int(n * 1.6), mm, 1.0, 0.5, bright=(0.1, 0.5)) * q * strength
    A.r += 0.10 * d
    A.h -= deep * 0.6 * d


def rubbed(A, q, edge, k=1.0, seed=3):
    """Edges that things knock against."""
    A.lay(q * np.clip(edge * (0.9 + 1.1 * fbm(A.p, 5, seed)), 0, 1) * k, (0.60, 0.585, 0.55), 0.31, 1.0)


def dust(A, q, seed=4, k=1.0, dirt=(0.075, 0.058, 0.042), pale=(0.27, 0.235, 0.185), lo=0.42, hi=0.86, lying=0.34):
    """Dirt where nothing wipes it away, and rock dust on it and on what faces up."""
    n1, n2 = fbm(A.p, 4.0, seed), fbm(A.p, 0.5, seed + 1, 2)
    m = sm(hi, lo, A.ao + 0.30 * n1 + 0.10 * n2)
    A.lay(q * m * 0.92 * k, dirt, 0.93, 0.0)
    up = np.clip(A.n[:, 2] * 1.4 - 0.35, 0, 1) * lying * np.clip(0.75 + 1.4 * n1 + 0.6 * n2, 0, 1)
    A.lay(q * np.clip(up + 0.75 * m * sm(-0.10, 0.35, fbm(A.p, 2.5, seed + 2)), 0, 1) * k, np.array(pale) * (1 + 0.5 * n2)[:, None], 0.96, 0.0)
    A.h += q * 0.012 * m * n2 * k
