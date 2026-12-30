"""THE DROP - mission 4.1: Bag_3 and Bag_4, the two tackle bags that go down first. td_supplies41_gear.py runs it. Millimetres; Unreal's +y is -y here.

Each hangs from its origin, the top of the haul loop; its foot is at z -1120. The number looks along +x, the shoulder straps lie behind."""
import math

import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, spline, strap, unit
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
FOOT, NECK, RIM = -1120.0, 845.0, 920.0                              # heights are counted from the foot
CLAY = np.array([0.165, 0.135, 0.096], F)
# what presses from within: where round it (degrees), how high, how wide, how tall, how far; the last one says how square
FULL = {3: ((18, 210, 120, 95, 15, 2.0), (72, 330, 60, 210, 17, 1.6), (128, 160, 85, 80, 19, 1.4), (182, 420, 130, 120, 13, 2.2), (236, 250, 55, 190, 20, 1.7), (292, 470, 95, 85, 17, 1.3), (338, 600, 80, 70, 12, 1.2), (60, 590, 90, 80, 14, 1.4)),
        4: ((8, 480, 135, 110, 13, 2.2), (58, 180, 80, 75, 20, 1.3), (110, 440, 58, 230, 18, 1.8), (165, 210, 110, 110, 16, 2.0), (222, 520, 90, 90, 15, 1.3), (268, 200, 62, 170, 19, 1.7), (318, 300, 75, 130, 16, 1.5), (345, 110, 60, 50, 15, 1.2))}


def form(n, th, h):
    """How far from the middle the cloth is, for each angle and height. Returns that and how hard it is stretched there."""
    seed = 700 + 40 * n
    a = np.mod(th, TAU)
    barrel = 192 + 9 * np.sin(PI * np.clip(h / 700, 0, 1))
    t = np.clip((h - 640) / (NECK - 640), 0, 1)
    R = barrel * (1 - t ** 2.4) + 44 * t ** 2.4
    R = np.where(h > NECK, 44 + 20 * np.clip((h - NECK) / (RIM - NECK), 0, 1) ** 0.8, R)
    foot = np.clip((24 - h) / 24, 0, 1)
    R = R - 24 * (1 - np.sqrt(np.clip(1 - foot ** 2, 0, 1)))
    push = np.zeros_like(R)
    for deg, h0, w, tall, out, p in FULL[n]:
        d = np.mod(a - math.radians(deg) + PI, TAU) - PI
        push = np.maximum(push, out * np.exp(-(np.abs(d * 200 / w) ** (2 * p) + np.abs((h - h0) / tall) ** (2 * p))))
    P = np.stack([200 * np.cos(a), 200 * np.sin(a), h], -1)
    flat = P.reshape(-1, 3)
    soft = fbm(flat * [1, 1, 0.8], 190, seed, 3).reshape(R.shape)
    fold = fbm(flat * [0.7, 0.7, 1.5], 105, seed + 1, 4).reshape(R.shape)
    sag = fbm(flat * [0.45, 0.45, 2.2], 150, seed + 2, 3).reshape(R.shape)                          # what is loose hangs in folds that run round it
    body = sm(20, 90, h) * sm(NECK, 640, h)
    R = R + body * (push + 9 * soft + 3.0 * fold + 8.0 * sag * (1 - np.clip(push / 16, 0, 1)) * sm(700, 420, h))
    side = np.exp(-((np.abs(np.abs(np.mod(a, TAU) - PI) - PI / 2) * 200) / 26) ** 2)               # the webbing that carries it lies a little deeper
    R = R - 5 * side * body
    k = 15
    w = a * k + 0.7 * soft + 1.1 * np.sin(2 * a + n)
    pleat = np.abs(np.mod(w / TAU, 1) * 2 - 1) ** 0.8 - 0.55
    grow = sm(560, NECK, h) ** 1.7
    wide = np.where(h > NECK, 1 - 0.25 * np.clip((h - NECK) / 75, 0, 1), 1)
    R = R + pleat * 34 * grow * wide * (1 + 0.35 * np.sin(3 * a + 2 * n))
    return np.maximum(R, 8), np.clip(push / 18, 0, 1) * body


def bag(n):
    o = "SM_Supplies41_Bag_%d" % n
    k = dict(obj=o)
    up = V3(0, 0, FOOT)

    def at(th, h, more=0.0):
        R, _ = form(n, th, h)
        lean = 7 * np.sin(h / 260.0 + n)
        return np.stack([(R + more) * np.cos(th) + lean, (R + more) * np.sin(th), h + 0 * th], -1) + up

    def make(m):
        th = np.linspace(0, TAU, 241) - PI
        h = np.concatenate([np.linspace(0, 24, 8), np.linspace(32, 620, 74), np.linspace(628, NECK, 34), np.linspace(NECK + 5, RIM, 12)])
        H, T = np.meshgrid(h, th, indexing="ij")
        P = at(T, H)
        P[:, -1] = P[:, 0]
        L = np.stack([T * 200, H, 0 * H + form(n, T, H)[1]], -1)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
        for i, j in ((0, 121), (120, 241)):                          # two halves, or it would be too long for its sheet
            m.grid("cloth", P[:, i:j], np.stack([T[:, i:j] * 205, np.broadcast_to(s[:, None], T[:, i:j].shape)], -1), L[:, i:j], flip=True, dens=1.0, smooth=60, **k)
        e = h >= NECK - 12
        Q = at(T[e], H[e], -2.0)
        Q[:, -1] = Q[:, 0]
        m.grid("inner", Q, np.stack([T[e] * 60, H[e]], -1), L[e], flip=False, dens=0.7, smooth=60, **k)
        q = np.linspace(1, 0, 5)[:, None, None]
        c = np.array([Q[0][:, 0].mean(), 0, Q[0][0, 2]])
        m.grid("inner", c + (Q[0][None] - c) * q, np.stack([(q[..., 0] * 50) * np.cos(th)[None], (q[..., 0] * 50) * np.sin(th)[None]], -1), None, flip=True, dens=0.4, smooth=60, **k)
        # the welded foot: a second layer up to 95, and the disc under it
        hb = np.concatenate([np.linspace(0, 24, 8), np.linspace(32, 94, 9), [95.0]])
        H, T = np.meshgrid(hb, th, indexing="ij")
        B = at(T, H, 1.9)
        B[-1] = at(T, H, 0.2)[-1]
        B[:, -1] = B[:, 0]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=2).mean(1))])
        for i, j in ((0, 121), (120, 241)):
            m.grid("foot", B[:, i:j], np.stack([T[:, i:j] * 200, np.broadcast_to(s[:, None], T[:, i:j].shape)], -1), np.stack([T * 200, H, 0 * H], -1)[:, i:j], flip=True, dens=1.0, smooth=50, **k)
        q = np.linspace(1, 0, 12)[:, None, None]
        c = np.array([B[0][:, 0].mean(), 0, B[0][0, 2]])
        D = c + (B[0][None] - c) * q
        D[..., 2] += 5.0 * np.sin(np.clip(1 - q[..., 0], 0, 1) * PI / 2) + 1.5 * fbm(D.reshape(-1, 3), 70, 5, 3).reshape(D.shape[:2]) * (q[..., 0] < 0.98)
        m.grid("disc", D, np.stack([D[..., 0], -D[..., 1]], -1), np.stack([D[..., 0], D[..., 1], q[..., 0] * np.ones_like(D[..., 0])], -1), flip=False, dens=0.8, smooth=50, **k)
        # one long webbing: up one side, round the eye above, down the other
        w = np.linspace(14, 712, 60)
        one = at(np.full(60, -PI / 2), w, 3.4)
        two = at(np.full(60, PI / 2), w, 3.4)
        eye = np.array([(-26, 1000), (-3.0, 1022), (-2.2, 1048), (-6, 1062), (-19, 1082), (-21, 1102), (-13, 1115.4), (0, 1118.4), (13, 1115.4), (21, 1102), (19, 1082), (6, 1062), (2.2, 1048), (3.0, 1022), (26, 1000)], float)
        mid = spline(np.column_stack([np.full(len(eye), 1.5), eye[:, 0], eye[:, 1] + FOOT]), 70)

        def leg(a, b):                                               # from the shoulder to the seam under the eye it hangs straight
            t = np.linspace(0, 1, 16)[1:-1, None]
            return a + (b - a) * t + V3(0, 0, -2.0) * np.sin(PI * t)
        path = np.concatenate([one, leg(one[-1], mid[0]), mid, leg(two[-1], mid[-1])[::-1], two[::-1]])
        strap(m, o, "web", path, (1, 0, 0), 40.0, 2.6, 1.3)
        m.box("tack", V3(1.5, 0, 1034 + FOOT), (41.5, 8.4, 40), 1.4, seg=2, dens=1.6, **k)
        # the lace: twice round the neck, a bow in front
        a = np.linspace(0, 2 * TAU, 170)
        ring = at(a, np.full(170, NECK - 5.0) + 7 * a / TAU, 0.0)
        c = np.array([ring[:, 0].mean(), ring[:, 1].mean()])
        rad = np.hypot(ring[:, 0] - c[0], ring[:, 1] - c[1])
        out = np.array([np.max(rad[np.maximum(0, i - 9):i + 10]) for i in range(170)])
        out = np.convolve(np.pad(out, 6, mode="edge"), np.ones(13) / 13, "valid") + 0.6
        ang = np.arctan2(ring[:, 1] - c[1], ring[:, 0] - c[0])
        cord = np.column_stack([c[0] + out * np.cos(ang), c[1] + out * np.sin(ang), ring[:, 2]])
        m.tube("cord", cord, 2.9, 8, dens=1.4, **k)
        kn = V3(c[0] + out[0] + 4, c[1], NECK + FOOT - 1)
        m.lathe("cord", [(0.01, -8), (6.5, -6), (8.5, 0), (6.5, 6), (0.01, 8)], 12, rot((1, 0, 0), 70), kn, dens=1.4, smooth=70, **k)
        for sg, lo, hi in ((-1, 74, 40), (1, 62, 34)):               # two loops and two ends that lie on the shoulder
            q = spline(np.array([[0, 0, 0], [16, sg * hi * 0.6, 8], [24, sg * hi * 1.35, -14], [26, sg * hi * 1.15, -44], [18, sg * hi * 0.45, -24], [2, 0, -2]], float), 30)
            m.tube("cord", kn + q, 2.8, 8, dens=1.3, **k)
            z = np.linspace(0, 1, 22)
            tail = kn + np.column_stack([6 * np.sin(z * 3), sg * (12 + lo * 0.35 * z), -lo * 1.9 * z])
            for i in range(1, 22):
                th_ = math.atan2(tail[i, 1], tail[i, 0])
                tail[i, :2] = at(np.array([th_]), np.array([tail[i, 2] - FOOT]), 4.0)[0, :2]
            m.tube("cord", tail, 2.8, 8, dens=1.3, **k)
            m.tube("frayed", [tail[-1], tail[-1] + V3(2, sg, -7)], [2.9, 3.4], 8, dens=1.3, **k)
        # two shoulder straps behind
        for sg in (-1, 1):
            a0, a1 = PI - sg * 0.30, PI - sg * 0.52
            t = np.linspace(0, 1, 60)
            hh = 655 - 590 * t
            aa = a0 + (a1 - a0) * t
            off = 4 + (46 + 12 * sg * (1 if n == 3 else -1)) * np.sin(PI * np.clip((t - 0.06) / 0.86, 0, 1)) ** 0.8 * (1 - 0.35 * t)
            q = at(aa, hh, 0.0)
            base = np.stack([np.cos(aa), np.sin(aa), 0 * aa], 1)
            q = np.stack([np.convolve(np.pad(q[:, i], 7, mode="edge"), np.ones(15) / 15, "valid") for i in range(2)] + [q[:, 2]], 1) + base * off[:, None]
            q[:, 1] += sg * 14 * np.sin(PI * t) * (1 if n == 3 else -0.6)
            tan = np.stack([-np.sin(aa), np.cos(aa), 0 * aa], 1)
            tw = 0.35 * np.sin(PI * t) * sg
            strap(m, o, "belt", q, tan + base * tw[:, None], 45.0, 3.0, 1.2)
            for i in (3, 56):                                        # sewn on with a square of the bag's own cloth
                c_, b_ = at(aa[i:i + 1], hh[i:i + 1], 1.0)[0], base[i]
                M = np.stack([b_, tan[i], np.cross(b_, tan[i])], 1)
                m.box("patch", c_ + b_ * 1.0, (3.0, 74, 62), 1.0, M=M, n=(1, 3, 3), dens=1.2, **k)
            i = 40                                                   # the buckle, and the strap's end that hangs out of it
            d = unit(q[i + 1] - q[i - 1])
            nrm = np.cross(tan[i], d) * (1 if np.dot(np.cross(tan[i], d), base[i]) > 0 else -1)
            M = np.stack([tan[i], unit(np.cross(nrm, tan[i])), nrm], 1)
            for v in (-15, 0, 15):
                m.tube("steel", [q[i] + tan[i] * -27 + M[:, 1] * v + nrm * 3.6, q[i] + tan[i] * 27 + M[:, 1] * v + nrm * 3.6], 2.5, 8, dens=1.4, **k)
            for u in (-27, 27):
                m.tube("steel", [q[i] + tan[i] * u + M[:, 1] * -16 + nrm * 3.6, q[i] + tan[i] * u + M[:, 1] * 16 + nrm * 3.6], 2.5, 8, dens=1.4, **k)
            z = np.linspace(0, 1, 18)
            tail = q[i] + nrm * (6 + 16 * np.sin(z * 2.2))[:, None] + V3(0, 0, -1) * (150 * z)[:, None]
            strap(m, o, "belt", tail, tan[i], 43.0, 2.6, 1.2)
    return make


def both(m):
    bag(3)(m)
    bag(4)(m)


NEW = {3: ((0.270, 0.030, 0.024), (0.315, 0.088, 0.068)), 4: ((0.395, 0.225, 0.026), (0.420, 0.300, 0.110))}


def number(n):
    """The figure cut out of a stencil: bridges hold what lies inside. 180 x 250 millimetres."""
    im = np.zeros((2500, 1800), F)
    words(im, 10, str(n), 90, 232, 318, FIRA % "Bold", "ms")
    if n == 3:
        im[:, 780:900] = 0
    else:
        im[:, 930:1040] = 0
        im[1330:1440, 0:900] = 0
    return im


def creases(l, out, h, n):
    """Coated cloth does not wrinkle, it breaks: single sharp folds, upright under the lace, across where it hangs loose, slanting between. Returns where the coat has cracked, and how high it stands."""
    r = rng(900 + n)
    i = np.where(out)[0]
    x, y = l[i, 0], h[i]
    sharp, high = np.zeros(len(i), F), np.zeros(len(i), F)
    for _ in range(190):
        c = np.array([r.uniform(-PI, PI) * 200, r.uniform(40, 800)])
        t = c[1] / 800
        a = r.normal(PI / 2, 0.28) if t > 0.72 else (r.normal(0, 0.30) if r.random() < 0.62 else r.choice([-1, 1]) * r.normal(0.85, 0.25))
        L, w, up = r.uniform(24, 110) * (1.4 if t > 0.72 else 1), r.uniform(2.6, 6.5), r.uniform(0.5, 2.4) * r.choice([1, 1, -1])
        dx, dy = np.mod(x - c[0] + PI * 200, TAU * 200) - PI * 200, y - c[1]
        u = dx * math.cos(a) + dy * math.sin(a)
        k = np.where(np.abs(u) < L)[0]
        u = u[k] / L
        v = -dx[k] * math.sin(a) + dy[k] * math.cos(a) - r.normal(0, 0.10) * L * u ** 2 - r.normal(0, 0.05) * L * u
        end = (1 - u ** 2) ** 1.5
        side = np.where(v > 0, 1.0, r.uniform(0.35, 0.9))
        high[k] += up * end * np.exp(-np.abs(v) * side / w)
        sharp[k] = np.maximum(sharp[k], end * np.exp(-(v / 1.1) ** 2) * min(1.0, abs(up)))
    a, b = np.zeros(len(l), F), np.zeros(len(l), F)
    a[i], b[i] = sharp, high
    return a, b


def paint(A):
    A.ao = A.rays(36, 70.0, bias=1.5)
    p, l, q, nn = A.p, A.l, A.on, A.n
    h = p[:, 2] - FOOT
    for n in (3, 4):
        me = A.of("SM_Supplies41_Bag_%d" % n)
        Q = (p + 3000.0 * n).astype(F)
        n1, n2, n3 = fbm(Q, 190, 1, 4), fbm(Q, 38, 2, 5), fbm(Q, 2.4, 3, 4)
        new, old = (np.array(c, F) for c in NEW[n])
        c = me & q("cloth", "inner", "patch")
        out = me & q("cloth")
        A.lay(me * 1.0, (0.030, 0.030, 0.031), 0.72)
        A.lay(c * 1.0, new * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.56 + 0.05 * n2)
        # sun and years: paler where it stands out, first of all on top
        fade = np.clip(0.42 + 0.9 * n1 + 0.35 * n2 + 0.40 * l[:, 2] * out + 0.35 * sm(420, 800, h), 0, 1)
        A.lay(c * fade * 0.80, old * (1 + 0.04 * n2)[:, None], 0.66)
        # the scrim under the coat, felt more than seen; small hard creases
        A.h += c * 0.050 * np.sin(l[:, 0] * TAU / 2.2) * np.sin(h * TAU / 2.2) * out
        cr, relief = creases(l, out, h, n)
        A.h += out * (relief + 0.9 * fbm(Q, 46, 9, 2))
        A.lay(out * np.clip(cr, 0, 1) * np.clip(0.55 + n2 + 0.6 * n3, 0, 1) * 0.55, np.clip(old * 1.18 + 0.02, 0, 1), 0.70)               # the colour breaks along them
        # rubbed through on what presses from inside, and along pleats: the grey cloth shows
        hard = l[:, 2] * out
        bare = c * sm(0.30, 0.62, 0.75 * hard + 0.55 * n2 + 0.35 * n3 + 0.55 * sm(0.75, 1.0, A.ao) * sm(640, 800, h) - 0.12)
        A.lay(bare * 0.75, np.array([0.265, 0.250, 0.225], F) * (1 + 0.2 * np.sin(l[:, 0] * TAU / 2.2) * np.sin(h * TAU / 2.2))[:, None], 0.82)
        sc = A.lines(10 + n, 520, (8, 110), 1.0, 0.5, bright=(0.2, 0.9))
        A.lay(out * sc * np.clip(0.5 + n1, 0, 1) * 0.55, np.clip(old * 1.25 + 0.03, 0, 1), 0.75)
        A.h -= out * sc * 0.10
        # the seam behind: one edge over the other, welded in a row of little squares
        back = np.abs(np.abs(l[:, 0]) - PI * 200)
        A.h += out * 0.9 * sm(17, 15, back)
        weld = out * (back < 14) * (np.abs(np.mod(h, 9) - 4.5) < 2.6) * (np.abs(np.mod(back, 7) - 3.5) < 2.0)
        A.h -= weld * 0.35
        # the number
        k = np.where(out & (nn[:, 0] > 0.15) & (h > 170) & (h < 560))[0]
        w = np.zeros(A.k, F)
        a = math.radians(-1.6 if n == 3 else 2.0)
        u, v = l[k, 0], 372 - h[k]
        w[k] = read(number(n), 10, math.cos(a) * u + math.sin(a) * v + 90, -math.sin(a) * u + math.cos(a) * v + 125)
        spray = w * np.clip(1.02 + 0.5 * n3 - 1.25 * sm(0.18, 0.5, n2 + 0.5 * hard + 0.45 * cr), 0, 1)
        A.lay(spray * 0.94, np.array([0.560, 0.545, 0.500], F) * (1 + 0.04 * n2)[:, None], 0.72)
        # the foot: grey, dragged over every edge there was
        f = me & q("foot", "disc")
        A.lay(f * 1.0, np.array([0.082, 0.083, 0.084], F) * (1 + 0.10 * n2 + 0.08 * n1)[:, None], 0.70)
        rub = f * sm(-0.10, 0.45, n2 + 0.6 * n3 + 0.55 * np.exp(-((h - 12) / 16) ** 2) - 0.08)
        A.lay(rub * 0.8, np.array([0.225, 0.220, 0.208], F) * (1 + 0.12 * n3)[:, None], 0.84)
        s2 = A.lines(20 + n, 420, (10, 90), 2.0, 0.4, bright=(0.3, 1.0))
        A.lay(f * s2 * 0.75, (0.285, 0.280, 0.265), 0.86)
        A.h -= f * (0.22 * s2 + 0.20 * rub * (0.6 + n3))
        A.h -= (me & q("foot")) * (np.abs(h - 84) < 6) * (np.abs(np.mod(l[:, 0], 8) - 4) < 2.4) * 0.35
        # webbing: ribs across, stitches, edges gone furry
        wb = me & q("web", "belt")
        A.lay(wb * 1.0, np.array([0.032, 0.032, 0.034], F) * (1 + 0.15 * n2)[:, None], 0.86)
        A.lay((me & q("web")) * 1.0, np.array([0.085, 0.082, 0.072], F) * (1 + 0.12 * n2)[:, None], 0.88)
        A.h += wb * 0.22 * np.sin(l[:, 0] * TAU / 2.6)
        for e in (0.0, 15.5):
            A.lay(wb * (np.abs(np.abs(l[:, 1]) - e) < 0.8) * (np.mod(l[:, 0], 7) < 4.6) * 0.8, (0.300, 0.290, 0.255), 0.9)
        A.lay(wb * sm(14, 21, np.abs(l[:, 1])) * np.clip(0.5 + n2 + 0.6 * n3, 0, 1) * 0.6, (0.190, 0.182, 0.160), 0.92)
        tack = q("tack")
        tk = me & q("tack", "patch")
        lx, ly = np.where(tack, l[:, 0], l[:, 1]), l[:, 2]
        hx, hy = np.where(tack, 19.0, 34.0), np.where(tack, 18.0, 28.0)
        ed = np.minimum(hx - np.abs(lx), hy - np.abs(ly))
        cross = np.minimum(np.abs(lx / hx - ly / hy), np.abs(lx / hx + ly / hy)) * hx * 0.7
        st = tk * np.maximum(np.abs(ed - 2) < 0.9, (cross < 0.9) & (ed > 2)) * (np.mod(lx + ly, 5) < 3.4)
        A.lay((me & tack) * 1.0, (0.085, 0.082, 0.072), 0.88)
        A.lay(st * 0.9, (0.420, 0.405, 0.350), 0.9)
        A.h += st * 0.25
        # cord, buckles
        cd = me & q("cord", "frayed")
        ply = np.sin(l[:, 1] * 6 + l[:, 0] * TAU / 7.0) * np.sin(l[:, 1] * 6 - l[:, 0] * TAU / 7.0)
        A.lay(cd * 1.0, np.array([0.330, 0.310, 0.255], F) * (1 + 0.20 * ply + 0.08 * n2)[:, None], 0.9)
        A.lay(cd * (np.sin(l[:, 1] * 3 + l[:, 0] * TAU / 14) > 0.93) * 0.8, (0.050, 0.075, 0.170), 0.9)
        A.h += cd * 0.35 * ply
        A.lay((me & q("frayed")) * 1.0, (0.45, 0.43, 0.38), 0.9)
        sl = me & q("steel")
        A.lay(sl * 1.0, np.array([0.300, 0.298, 0.290], F) * (1 + 0.1 * n2)[:, None], 0.48, 0.85)
        A.lay(sl * sm(0.05, 0.4, n2 + 0.5 * n3) * 0.7, (0.130, 0.062, 0.030), 0.85, 0.1)
        # clay from the last cave: a tide at the foot, smears, what runs out of the folds; dust on what faces up
        low = sm(250, 10, h + 95 * n1 + 45 * n2)
        A.lay(me * low * np.clip(0.50 + 0.7 * n2 + 0.5 * n3, 0, 1) * 0.70, CLAY * (0.95 + 0.25 * n3 + 0.12 * n2)[:, None], 0.92, 0.0)
        smear = sm(0.22, 0.46, fbm(Q * np.array([1, 1, 0.35], F), 60, 31, 4) + 0.12 * n3)
        A.lay(me * smear * 0.45, CLAY * 0.85, 0.9, 0.0)
        A.lay(me * sm(0.72, 0.30, A.ao + 0.10 * n2) * 0.75, (0.040, 0.032, 0.024), 0.92, 0.0)
        A.lay(me * sm(0.35, 0.9, nn[:, 2]) * np.clip(0.4 + n2 + 0.4 * n3, 0, 1) * 0.35, (0.235, 0.215, 0.180), 0.92, 0.0)
        A.lay((me & q("inner")) * sm(RIM - 5, NECK, h) * 0.7, (0.030, 0.022, 0.018), 0.9)
    A.r = np.clip(A.r, 0.42, 1)


GROUPS = {"Bags": (both, paint, 4096, 2048, 70.0, 900)}
