"""THE DROP - mission 3.7: the end of the haul line that somebody cut with a knife. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

38 cm of it in a slight curve along +x, the origin in its middle, on its axis (on a table it lies 5.5 mm higher). The cut looks along +x; the other end is bound with black tape."""
import math

import numpy as np

from td_below22_kit import F, fbm, sm, unit
from td_pool28_things import RR, braid, frames

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Story37_RopeEnd"
HALF = 190.0
TAPE = 46.0


def rope_end(m):
    x = np.linspace(-HALF - 8, HALF + 8, 160)
    path = np.stack([x, 15.0 * np.cos(x * PI / 470.0) - 9.0 + 2.2 * np.sin(x / 47.0), 0.9 * np.sin(x / 60.0 + 1.0)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    long = 380.0
    q = 0.5 * (s[-1] - long) + np.concatenate([np.linspace(0, 270, 32), np.linspace(275, long, 40)])
    P = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], 1)
    a, b = frames(P)
    d = unit(P[-1] - P[-2])
    n = 29
    th = np.linspace(0, TAU, n)
    left = q[-1] - q
    R = RR * (1 + 0.07 * np.exp(-(left / 8.0) ** 2))
    S = P[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])
    oblique = lambda X: (X - P[-1]) @ (0.20 * a[-1] + 0.05 * b[-1])  # noqa: E731
    S = S + d * (oblique(S) * np.exp(-(left[:, None] / 5.0)))[..., None]            # the knife went through at a slant
    along = np.repeat((q - q[0])[:, None], n, 1)
    turn = np.broadcast_to(th[None], along.shape)
    for i, j, dens in ((0, 33, 1.5), (32, len(q), 3.0)):
        m.grid("sheath", S[i:j], np.stack([along, turn * RR], -1)[i:j], np.stack([along, turn, 0 * along], -1)[i:j], flip=True, obj=O, dens=dens, smooth=70)
    I = P[-8:, None] + (R[-8:, None, None] - 0.85) * (np.cos(th)[None, :, None] * a[-8:, None] + np.sin(th)[None, :, None] * b[-8:, None])
    I = I + d * (oblique(I) * np.exp(-(left[-8:, None] / 5.0)))[..., None]
    m.grid("core", I, np.stack([along, turn * RR], -1)[-8:], None, flip=False, obj=O, dens=1.2)
    ring = np.stack([S[-1], I[-1]], 1)
    m.grid("cutface", ring, np.stack([np.stack([th * RR, 0 * th], 1), np.stack([th * RR, 0 * th + 0.85], 1)], 1), None, flip=True, obj=O, dens=3.0)
    r = rng(16)
    places = [(0.0, 0.0)] + [(1.80, k * TAU / 5 + 0.3) for k in range(5)] + [(3.55, k * TAU / 11) for k in range(11)]                   # the white strands, side by side: they spring out a little
    for rr, t in places:
        u = math.cos(t) * a[-1] + math.sin(t) * b[-1]
        out = r.uniform(3.0, 6.5) + (5.0 * r.random() if rr > 1 else 1.0)
        w = np.linspace(0, 1, 12)
        bend = r.normal(0, 0.16 * out, 3) + u * 0.12 * out * (rr / 3.55)
        c = P[-1] + d * (-14 + (14 + out) * w)[:, None] + u * (rr * (1 + 0.25 * sm(0.6, 1, w)))[:, None] + bend * (sm(0.55, 1, w) ** 2)[:, None] + d * float(u @ (0.20 * a[-1] + 0.05 * b[-1])) * rr * w[:, None]
        m.tube("strand", c, 1.04 * np.interp(w, [0, 0.7, 0.93, 1], [1, 1.05, 1.16, 1.10]), 12, obj=O, dens=3.0, smooth=60)
        e, f = c[-1], unit(c[-1] - c[-2])
        for _ in range(12):                                          # cut clean, so short hairs only
            h = e + r.normal(0, 0.50, 3) - f * 0.4
            g = unit(f + r.normal(0, 0.38, 3))
            m.tube("strand", [h, h + g * 0.8, h + g * r.uniform(1.0, 2.2) + r.normal(0, 0.22, 3)], [0.15, 0.11, 0.05], 3, obj=O, dens=0.8)
    # the tape: wound three times round, each turn lying a little on the last
    k = np.where(q - q[0] <= TAPE + 6)[0]
    t = np.linspace(-1.5, TAPE, 60)
    C = np.stack([np.interp(t, (q - q[0])[k], P[k, i]) for i in range(3)], 1) + np.clip(-t, 0, None)[:, None] * -unit(P[1] - P[0])
    A_, B_ = np.stack([np.interp(t, (q - q[0])[k], a[k, i]) for i in range(3)], 1), np.stack([np.interp(t, (q - q[0])[k], b[k, i]) for i in range(3)], 1)
    T_, H_ = np.meshgrid(t, th, indexing="ij")
    lap = np.mod((T_ + 15.0 * H_ / TAU) / 15.0, 1.0)
    G_ = RR + 0.42 + 0.34 * sm(0.0, 0.05, lap) * (1 - lap) + 0.10 * np.sin(5 * H_ + T_ * 0.3)
    G_ = np.where(T_ < 1.5, G_ * (0.80 + 0.20 * sm(-1.5, 1.5, T_)), G_)
    X = C[:, None] + G_[..., None] * (np.cos(H_)[..., None] * A_[:, None] + np.sin(H_)[..., None] * B_[:, None])
    X[:, -1] = X[:, 0]
    m.grid("tape", X, np.stack([T_, H_ * RR], -1), np.stack([T_, H_, lap], -1), flip=True, obj=O, dens=2.4, smooth=50)
    f = np.linspace(1, 0, 6)[:, None, None]
    D = C[0] + (X[0][None] - C[0]) * f - unit(P[1] - P[0]) * 0.8 * (1 - f ** 2)
    m.grid("tapeend", D, np.stack([f[..., 0] * RR * np.cos(th)[None], f[..., 0] * RR * np.sin(th)[None]], -1), np.stack([f[..., 0] * RR * np.cos(th)[None], f[..., 0] * RR * np.sin(th)[None], 0 * f[..., 0] * th[None]], -1), flip=False, obj=O, dens=2.0, smooth=50)


def paint(A):
    p, l, q = A.p, A.l, A.on
    sh, st = q("sheath"), q("strand")
    along, tw = l[:, 0], l[:, 1]
    n1, n2, n3 = fbm(p, 90, 21, 4), fbm(p, 18, 22, 5), fbm(p, 2.2, 23, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    br, strand = braid(along + 1700, tw)
    clean = sm(352, 377, along)                                      # where the knife came the sheath is new inside
    A.lay(sh * 1.0, np.array([0.400, 0.385, 0.340], F) * (0.70 + 0.36 * br + 0.07 * n1 + 0.07 * n2)[:, None], 0.88)
    A.lay(sh * ((strand == 0) | (strand == 8)) * 0.92, np.array([0.260, 0.030, 0.022], F) * (0.7 + 0.4 * br)[:, None], 0.88)
    A.h += sh * 0.45 * br
    A.lay(sh * np.clip(0.36 + 0.6 * n1 + 0.4 * n2 + 0.35 * (0.6 - br), 0, 1) * 0.55 * (1 - 0.6 * clean), np.array([0.165, 0.135, 0.096], F) * (1 + 0.2 * n3)[:, None], 0.90)
    A.lay(sh * sm(0.12, 0.42, n1 + 0.5 * n2) * (1 - 0.8 * clean) * 0.75, np.array([0.092, 0.071, 0.047], F) * (1 + 0.25 * n3)[:, None], 0.80)
    A.lay(sh * sm(376.5, 379.5, along) * 0.75, np.array([0.560, 0.545, 0.500], F) * (0.8 + 0.25 * br)[:, None], 0.86)
    fuzz = sh * A.lines(5, 900, (1.0, 4.0), 1.0, 0.8, bright=(0.2, 0.8))                                                                 # worn yarns stand off it
    A.lay(fuzz * 0.35, (0.480, 0.460, 0.400), 0.92)
    c = q("core", "strand", "cutface")
    ply = np.abs(np.sin(1.5 * l[:, 1] + l[:, 0] * TAU / 9.0))
    A.lay(c * 1.0, np.array([0.640, 0.632, 0.600], F) * (1 + 0.04 * n2 + st * (0.24 * ply ** 0.5 - 0.20 + 0.06 * np.sin(6 * l[:, 1] + l[:, 0] * 2.2)))[:, None], 0.86)
    A.h += st * (0.30 * ply ** 0.5 + 0.05 * np.sin(6 * l[:, 1] + l[:, 0] * 2.2))
    A.lay(q("core", "strand") * sm(0.60, 0.15, A.ao) * 0.40, (0.300, 0.280, 0.240), 0.9)
    A.h += q("cutface") * 0.25 * np.sin(l[:, 0] * TAU / 0.55)
    A.ao = np.where(q("cutface"), np.maximum(A.ao, 0.85), A.ao).astype(F)
    t = q("tape", "tapeend")
    A.lay(t * 1.0, np.array([0.020, 0.020, 0.021], F) * (1 + 0.12 * n2)[:, None], 0.46 + 0.10 * n2)
    lap = l[:, 2]
    A.lay(q("tape") * np.exp(-(np.minimum(lap, 1 - lap) / 0.035) ** 2) * 0.8, (0.075, 0.070, 0.060), 0.85)                             # grey fluff sticks to every edge
    A.h += q("tape") * (0.05 * np.sin(l[:, 0] * TAU / 0.9) * 0.4 + 0.12 * fbm(p * np.array([0.3, 1, 1], F), 3.0, 41, 3))
    A.lay(t * sm(0.05, 0.45, n2 + 0.5 * n1) * 0.45, (0.082, 0.068, 0.050), 0.82)
    A.lay(sh * sm(0.65, 0.25, A.ao) * 0.5, (0.030, 0.025, 0.018), 0.9)
    A.r = np.clip(A.r, 0.38, 1)


GROUPS = {"RopeEnd": (rope_end, paint, 2048, 1024, 9.0, 420)}
