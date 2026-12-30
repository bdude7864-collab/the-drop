"""THE DROP - mission 2.8: the case with the sample jars, shut and open; the haul line as it lies after ninety metres of fall, its burst bag, its cut end; the two slings of the wall.
td_pool28_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells
from td_pool28_notes import CLAY, pencil
from td_river27_camp import krab
from td_under24_paper import OLD, read, words

rng = np.random.default_rng
TAU = math.tau
NORTH = rot((1, 0, 0), 90)


# ------------------------------------------------------------------ the case
def jar_places():
    return [(-141.0 + 94.0 * (i % 4), -93.0 + 93.0 * (i // 4)) for i in range(12)]


def shell(m, o, z0, z1, wall, top, dens=1.0):
    """Half a case: sheet between edge profiles. wall: how thick; top: the closed side is above."""
    k = dict(obj=o)
    X, Y = 200.0, 150.0
    zc, h = (z0 + z1) / 2, z1 - z0
    for s in (-1, 1):
        m.box("sheet", (0, s * (Y - 3), zc), (2 * X - 24, 2.4, h - 6), 0.6, dens=dens, n=(6, 1, 1), **k)
        m.box("sheet", (s * (X - 3), 0, zc), (2.4, 2 * Y - 24, h - 6), 0.6, dens=dens, n=(1, 5, 1), **k)
        for t in (-1, 1):                                            # upright corners
            m.box("rail", (s * (X - 9), t * (Y - 9), zc), (18, 18, h), 5.0, seg=3, dens=0.9, **k)
        for z in (z0 + 7, z1 - 7):                                   # rails round both edges
            m.box("rail", (0, s * (Y - 3.6), z), (2 * X - 12, 8, 14), 2.2, dens=0.9, n=(5, 1, 1), **k)
            m.box("rail", (s * (X - 3.6), 0, z), (8, 2 * Y - 12, 14), 2.2, dens=0.9, n=(1, 4, 1), **k)
    zf = z1 - 3 if top else z0 + 3
    m.box("sheet", (0, 0, zf), (2 * X - 20, 2 * Y - 20, 2.6), 0.6, dens=dens if top else 0.4, n=(6, 5, 1), **k)
    zc = z1 - 9 if top else z0 + 9
    for s in (-1, 1):
        for t in (-1, 1):                                            # corner caps, rounded like a ball
            m.box("cap", (s * (X - 13), t * (Y - 13), zc), (32, 32, 24), 9.0, seg=4, dens=1.0, **k)


def lid_dent(P):
    d = np.linalg.norm((P - V3(-96, 60, 160)) / [80, 60, 30], axis=-1)
    e = np.linalg.norm((P - V3(150, -150, 70)) / [60, 26, 40], axis=-1)
    return P + np.stack([0 * d, 5 * np.exp(-e ** 2), -7 * np.exp(-d ** 2)], -1)


def case(is_open):
    def make(m):
        o = "SM_Pool28_SampleBox" + ("_Open" if is_open else "")
        k = dict(obj=o)
        n0 = len(m.isl)
        shell(m, o, 0, 112, 3, False)
        for x in (-128, 128):                                        # draw latches in front (-y), a folding handle between them
            m.box("steel", (x, -152, 96), (34, 4, 26), 1.0, dens=1.2, **k)
            m.box("steel", (x, -155, 84), (22, 5, 30), 1.6, dens=1.3, **k)
            if not is_open:
                m.box("steel", (x, -154.5, 121), (30, 5, 20), 1.6, dens=1.3, **k)
                for s in (-1, 1):
                    m.tube("steel", [[x + s * 9, -156.5, 92], [x + s * 9, -157, 120]], 1.6, 8, dens=1.0, **k)
        for x in (-58, 58):
            m.box("steel", (x, -154, 74), (18, 8, 26), 2.0, dens=1.2, **k)
        q = spline(np.array([[-58, -160, 70], [-59, -161, 54], [-50, -161, 44], [0, -161, 42], [50, -161, 44], [59, -161, 54], [58, -160, 70]], float), 34)
        m.tube("black", q, 4.6 + 2.8 * np.exp(-(q[:, 0] / 40) ** 6), 12, dens=1.2, **k)
        for x in (-120, 120):                                        # hinges behind
            m.tube("steel", [[x - 26, 153, 112], [x + 26, 153, 112]], 4.0, 12, dens=1.0, **k)
            m.box("steel", (x, 151.5, 98), (50, 3, 24), 0.8, dens=0.9, **k)
        for i in m.isl[n0:]:
            i["P"] = lid_dent(i["P"])
        L = G.Mesh()                                                 # the lid, built shut
        shell(L, o, 113, 160, 3, True)
        for x in (-120, 120):
            L.box("steel", (x, 151.5, 126), (50, 3, 24), 0.8, dens=0.9, **k)
        L.box("tape", (52, 6, 160.8), (150, 46, 0.8), 0.3, dens=2.2, skip=("-z",), **k)
        for i in L.isl:
            i["P"] = lid_dent(i["P"])
        if is_open:
            L.box("foamlid", (0, 0, 145), (372, 272, 20), 3.0, dens=0.6, n=(5, 4, 1), **k)
            M, c = rot((1, 0, 0), -104), V3(0, 153, 112)
            for i in L.isl:
                i["P"] = (i["P"] - c) @ M.T + c
        m += L
        if is_open:
            holes = []
            a = np.linspace(0, TAU, 33)[:-1]
            for x, y in jar_places():
                holes.append(np.stack([x + 31.5 * np.cos(-a), y + 31.5 * np.sin(-a)], 1))
            out = np.array([[-188, -138], [-60, -138], [60, -138], [188, -138], [188, 0], [188, 138], [60, 138], [-60, 138], [-188, 138], [-188, 0]], float)
            m.slab("foam", out, holes, 44.0, 1.6, lambda p, h: np.column_stack([p, 34 + h]), step=22, dens=0.7, dens_back=0.05, **k)
            m.box("black", (0, 0, 8), (376, 276, 3), 0.5, dens=0.05, **k)
            r = rng(4)
            for j, (x, y) in enumerate(jar_places()):
                if j == 6:                                           # one is empty: somebody has it in his hand
                    continue
                T = rot((0, 0, 1), r.uniform(0, 360)) @ rot((1, 0, 0), r.normal(0, 1.1))
                at = V3(x + r.normal(0, 0.8), y + r.normal(0, 0.8), 12 + r.uniform(0, 3))
                m.lathe("jar%d" % j, [(27.5, 0.6), (29, 3), (29.2, 10), (29.2, 74), (28, 79), (25.5, 82.5), (25.2, 85)], 36, T, at, dens=1.0, smooth=45, **k)
                m.lathe("jarlid%d" % j, [(29.6, 82), (30.2, 83), (30.2, 96.5), (29.4, 98), (27, 98.6), (0.01, 98.8)], 40, T, at, dens=1.5, smooth=35, cuts=(4,), **k)
    return make


def paint_case(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 120, 11, 4), fbm(p, 24, 12, 5), fbm(p, 3.0, 13, 4)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    al = q("sheet", "rail", "cap", "steel")
    A.lay(al * 1.0, np.array([0.255, 0.257, 0.256], F) * (1 + 0.05 * n1 + 0.05 * n2)[:, None], 0.52, 0.4)
    sh = q("sheet")
    A.h += sh * 0.35 * np.sin((l[:, 0] + l[:, 1]) * TAU / 5.0) * np.sin((l[:, 0] - l[:, 1]) * TAU / 5.0)                               # stippled sheet
    A.lay(q("cap", "steel") * 1.0, np.array([0.205, 0.205, 0.200], F) * (1 + 0.08 * n2)[:, None], 0.48, 0.45)
    sc = A.lines(5, 700, (5, 90), 1.0, 0.25)
    A.lay(al * sc * np.clip(0.6 + n1, 0, 1) * 0.55, (0.360, 0.360, 0.355), 0.46, 0.45)
    A.h -= al * sc * 0.03
    A.lay(al * sm(0.08, 0.5, n1 + 0.5 * n2) * 0.45, (0.170, 0.165, 0.150), 0.74, 0.1)
    A.lay(q("black", "foam", "foamlid") * 1.0, np.array([0.024, 0.024, 0.025], F) * (1 + 0.1 * n2 + 0.2 * n3)[:, None], 0.92)
    A.h += q("foam", "foamlid") * 0.12 * n3
    t = q("tape")
    A.lay(t * 1.0, np.array([0.470, 0.460, 0.410], F) * (1 + 0.03 * n2)[:, None], 0.62)
    im = np.zeros((int(46 * 10), int(150 * 10)), F)
    pencil(im, 10, "SAMPLES 1 - 12", 9, 20, 13.0, 31, 1.5, 1.0, gap=0.16, fours=0.0)
    pencil(im, 10, "keep upright", 24, 37, 13.0, 32, 1.2, 1.0, gap=0.13, fours=0.0)
    k = np.where(t & (l[:, 2] > 0.1))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, l[k, 0] + 75, 23 - l[k, 1])
    A.lay(w * 0.95, (0.018, 0.018, 0.022), 0.55)
    r = rng(12)
    for j in range(12):                                              # behind the glass: water, clay that has settled, stones
        g, c = q("jar%d" % j), q("jarlid%d" % j)
        if not g.any():
            continue
        h, th = l[:, 2], l[:, 0]
        Q = np.stack([29 * np.cos(th), 29 * np.sin(th), h + 200 * j], 1).astype(F)
        kind, fill = j % 3, 66 + r.uniform(-8, 5)
        murk = np.array([(0.060, 0.072, 0.050), (0.120, 0.088, 0.050), (0.075, 0.078, 0.060)][kind], F)
        m1 = fbm(Q, 26, 40 + j, 4)
        A.lay(g * 1.0, (0.105, 0.112, 0.105), 0.24)
        A.lay(g * (h < fill), murk * (1 + 0.15 * m1)[:, None], 0.22)
        bed = (12, 34, 40)[kind] + r.uniform(-4, 4) + 5 * m1
        A.lay(g * sm(bed + 2, bed - 2, h), np.array([(0.085, 0.066, 0.042), (0.165, 0.112, 0.060), (0.100, 0.092, 0.075)][kind], F) * (1 + 0.2 * m1 + 0.14 * n3 + 0.12 * np.sin(h * 1.3 + 2 * m1))[:, None], 0.26)
        if kind == 2:
            s = cells(Q, 11.0, 60 + j)
            A.lay(g * (h < bed) * sm(0.02, 0.12, s[1] - s[0]) * 0.8, np.array([0.200, 0.180, 0.145], F) * (0.55 + 0.9 * np.mod(s[2] * 7.1, 1))[:, None], 0.26)
        A.lay(g * np.exp(-((h - fill) / 0.7) ** 2) * 0.6, (0.260, 0.270, 0.250), 0.2)
        A.lay(g * sm(0.2, 0.5, n2 + 0.3 * n1) * 0.35, CLAY * 0.9, 0.7)
        A.lay(c * 1.0, np.array([0.440, 0.435, 0.405], F) * (1 + 0.03 * n2)[:, None], 0.60)
        A.h += c * (l[:, 1] > 29.5) * (h < 96) * 0.5 * np.sin(th * 44)
        im = np.zeros((int(60 * 12), int(60 * 12)), F)
        t_ = str(j + 1)
        wide = pencil(np.zeros((900, 900), F), 12, t_, 5, 40, 24.0, 80 + j, 2.3, 1.0, gap=0.14, fours=0.0) - 5
        pencil(im, 12, t_, 30 - wide / 2, 41, 24.0, 80 + j, 2.3, 1.0, gap=0.14, fours=0.0)
        k = np.where(c & (h > 97.5))[0]
        w = np.zeros(A.k, F)
        px_, py_ = jar_places()[j]
        w[k] = read(im, 12, x[k] - px_ + 30, 30 - (y[k] - py_))
        A.lay(w * 0.93, (0.022, 0.022, 0.026), 0.6)
        A.lay(c * sm(0.12, 0.5, n2 + 0.3 * n3) * 0.45, CLAY * 0.9, 0.85)
    d = sm(0.08, 0.5, n1 + 0.5 * n2 + 0.25 * sm(60, 0, z)) * np.clip(0.6 + 0.6 * n3, 0, 1)
    A.lay(al * d * 0.65, CLAY * (0.8 + 0.2 * n3)[:, None], 0.88, 0.0)
    A.lay(al * sm(0.70, 0.35, A.ao) * 0.6, (0.040, 0.034, 0.026), 0.88, 0.0)
    A.r = np.clip(A.r, 0.20, 1)


# ------------------------------------------------------------------ rope: eleven millimetres, painted once by the metre and laid down by the ninety
RR = 5.5
LONG, PER, VAR = 500.0, 21, 8                                        # a book: its length, its points, how many there are
CARRY, PICK = 16, 500.0 / 192                                        # strands that go one way round the sheath; how far along it a strand is as wide as it is


def frames(P):
    T = unit(np.gradient(P, axis=0))
    a = np.empty_like(P)
    x = V3(0.13, 0.2, 0.97)
    for i in range(len(P)):
        x = unit(x - T[i] * (x @ T[i]))
        a[i] = x
    return a, np.cross(T, a)


def rope_books(m, n=10):
    """Four metres of rope in pieces of half a metre, each with dirt of its own, stretched out beside everything."""
    out = []
    s = np.linspace(0, LONG, PER)
    th = np.linspace(0, TAU, n + 1)
    for k in range(VAR):
        P = np.stack([np.repeat(s[:, None], n + 1, 1), 9000 + 100 * k + RR * np.cos(th)[None] + 0 * s[:, None], 500 + RR * np.sin(th)[None] + 0 * s[:, None]], -1)
        m.grid("rope", P, np.stack([np.repeat(s[:, None], n + 1, 1), np.broadcast_to(th[None] * RR, (PER, n + 1))], -1), np.stack([np.repeat(s[:, None], n + 1, 1), np.broadcast_to(th[None], (PER, n + 1)), np.full((PER, n + 1), float(k))], -1),
               flip=True, obj="_lib", dens=1.0, smooth=70)
        out.append(m.isl[-1])
    return out, th


def lay_rope(m, o, books, path, seed=0):
    """Sets a long line down in half metres that share the books' texels. path: its middle, about 24 mm from point to point."""
    base, th = books
    n = len(th) - 1
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    pieces = int(s[-1] // LONG)
    q = np.arange(pieces * (PER - 1) + 1) * LONG / (PER - 1)
    P = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], 1)
    a, b = frames(P)
    ring = P[:, None] + RR * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])
    i, j = np.meshgrid(np.arange(PER - 1), np.arange(n), indexing="ij")
    A_, B_, C_, D_ = (i * (n + 1) + j).ravel(), ((i + 1) * (n + 1) + j).ravel(), ((i + 1) * (n + 1) + j + 1).ravel(), (i * (n + 1) + j + 1).ravel()
    T = np.concatenate([np.stack([A_, B_, C_], 1), np.stack([A_, C_, D_], 1)])[:, ::-1]
    r = rng(seed)
    for k in range(pieces):
        V = ring[k * (PER - 1):(k + 1) * (PER - 1) + 1].reshape(-1, 3)
        ref = base[int(r.integers(0, VAR))]
        m.isl.append(dict(ref, P=V[T], obj=o, ref=ref))
    return P


def fallen(seed=2, long=90.0):
    """Where ninety metres of rope come to lie that fall out of the dark: loop after loop round a middle that wanders, some the other way round, a few thrown far out."""
    r = rng(seed)
    ds = 0.024
    n = int(long / ds)
    P, stand = np.zeros((n, 2)), np.zeros(n)
    turn, sign, big, want, wide, wants = r.uniform(0, TAU), 1.0, 0.3, 0.3, 1.0, 1.0
    c, v, goal = np.zeros(2), np.zeros(2), np.zeros(2)
    left = 0
    for i in range(n):
        if left <= 0:                                                # another loop: its size, its hand, where it is thrown
            left = int(r.uniform(1.2, 4.5) / ds)
            want = r.choice([r.uniform(0.13, 0.23), r.uniform(0.23, 0.44), r.uniform(0.44, 0.78)], p=[0.32, 0.46, 0.22])
            goal = r.normal(0, 1.05, 2) * min(1.0, 0.45 + i / n)
            many, tall, side = left, r.uniform(40, 150) * (r.random() < 0.38), r.uniform(0, TAU)                                       # some do not fall flat: one side of them stands up
            wants = r.uniform(0.75, 1.25)
            if r.random() < 0.30:                                    # an eight: it goes on round the other side
                c = c + 2 * big * np.array([math.cos(turn), math.sin(turn)])
                turn, sign = turn + math.pi, -sign
        left -= 1
        big += (want - big) * 0.03
        wide += (wants - wide) * 0.02
        v += ((goal - c) * 0.35 - v) * 0.05
        fast = float(np.hypot(*v))
        c = c + v / max(1e-6, fast) * min(fast, 0.52) * ds
        turn += sign * ds / big
        P[i] = c + big * np.array([math.cos(turn) * wide, math.sin(turn) / wide])
        stand[i] = tall * (0.5 + 0.5 * math.cos(turn - side)) ** 1.5 * math.sin(math.pi * left / many)
    k = np.exp(-0.5 * (np.arange(-8, 9) / 2.6) ** 2)                 # a rope does not bend in a point
    P = np.stack([np.convolve(np.pad(P[:, i], 8, mode="edge"), k / k.sum(), "valid") for i in range(2)], 1) * 1000.0
    P -= 0.5 * (P.max(0) + P.min(0))
    # how high: over whatever lies there already, and a rope is too stiff to drop straight down behind it
    cell, half = 8.0, 2400.0
    H = np.zeros((int(2 * half / cell),) * 2, F)
    z = np.zeros(n)
    step = 26
    ij = np.clip(((P + half) / cell).astype(int), 1, H.shape[0] - 2)
    for a in range(0, n, step):
        b = min(n, a + step)
        w = slice(max(0, a - 8), min(n, b + 14))
        k = ij[w]
        raw = np.max([H[k[:, 0] + i, k[:, 1] + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)
        raw = np.maximum(raw, stand[w])
        up = raw.copy()
        for lag in range(1, 13):                                     # it comes down 5 mm in every 24
            up[lag:] = np.maximum(up[lag:], raw[:-lag] - 5.0 * lag)
            up[:-lag] = np.maximum(up[:-lag], raw[lag:] - 5.0 * lag)
        z[a:b] = up[a - w.start:b - w.start] * 0.93
        c = ij[a:b]
        for i in (-1, 0, 1):                                         # what lies there now, as wide as a rope
            for j in (-1, 0, 1):
                if abs(i) + abs(j) < 2:
                    np.maximum.at(H, (c[:, 0] + i, c[:, 1] + j), (z[a:b] + 2 * RR * 0.92).astype(F))
    z = np.convolve(np.pad(z, 5, mode="edge"), np.hanning(13)[1:-1] / np.hanning(13).sum(), "valid")
    return np.column_stack([P, z + RR])


def rope_heap(m, books):
    P = fallen()
    lay_rope(m, "SM_Pool28_RopeHeap", books, P, 3)


def cut_end(m, books, o="SM_Pool28_CutEnd"):
    """The last 60 cm, on the ground; the cut looks along +x. Its origin is the middle of it."""
    x = np.linspace(-700, 300, 60)
    path = np.stack([x, 16 * np.sin(x / 150) + 7 * np.sin(x / 61), RR + 5.0 * sm(120, 300, x)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    q = s[-1] - 600 + np.concatenate([np.linspace(0, 456, 24), np.linspace(480, 600, 26)])
    P = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], 1)
    a, b = frames(P)
    n = 25
    t2 = np.linspace(0, TAU, n)
    flare = RR * (1 + 0.10 * np.exp(-((q[-1] - q) / 7) ** 2))
    S = P[:, None] + flare[:, None, None] * (np.cos(t2)[None, :, None] * a[:, None] + np.sin(t2)[None, :, None] * b[:, None])
    along = np.repeat((q - q[0])[:, None], n, 1)
    round_ = np.broadcast_to(t2[None], along.shape)
    for i, j, dens in ((0, 27, 0.9), (26, len(q), 2.4)):             # the end is looked at from close by
        m.grid("sheath", S[i:j], np.stack([along, round_ * RR], -1)[i:j], np.stack([along, round_, 0 * along + 9], -1)[i:j], flip=True, obj=o, dens=dens, smooth=70)
    d = unit(P[-1] - P[-2])
    I = P[-6:, None] + (flare[-6:, None, None] - 0.8) * (np.cos(t2)[None, :, None] * a[-6:, None] + np.sin(t2)[None, :, None] * b[-6:, None])
    m.grid("core", I, np.stack([along, round_ * RR], -1)[-6:], None, obj=o, dens=1.0)
    ring = np.stack([S[-1], I[-1]], 1)                               # the cut sheath itself: a clean edge
    m.grid("cutface", ring, np.stack([np.stack([t2 * RR, 0 * t2], 1), np.stack([t2 * RR, 0 * t2 + 0.8], 1)], 1), None, flip=True, obj=o, dens=2.5)
    r = rng(6)
    places = [(0.0, 0.0)] + [(1.85, k * TAU / 5 + 0.3) for k in range(5)] + [(3.65, k * TAU / 11) for k in range(11)]                   # seventeen twisted strands, side by side
    for rr, t in places:
        out = r.uniform(1.0, 3.5) + (8 * r.random() ** 2 if rr > 1 else 0)
        u = math.cos(t) * a[-1] + math.sin(t) * b[-1]
        w = np.linspace(0, 1, 9)
        bend = r.normal(0, 0.10 * out, 3)
        c = P[-1] + d * (-12 + (12 + out) * w)[:, None] + u * (rr * (1 + 0.40 * sm(0.55, 1, w) * out / 8))[:, None] + bend * (sm(0.5, 1, w) ** 2)[:, None]
        m.tube("strand", c, 1.06 * np.interp(w, [0, 0.8, 1], [1, 1.04, 0.92]), 10, obj=o, dens=2.0, smooth=60)
        e, f = c[-1], unit(c[-1] - c[-2])
        for _ in range(9):                                           # and each strand begins to come apart into hairs
            g = unit(f + r.normal(0, 0.42, 3))
            h = e + r.normal(0, 0.45, 3) - f * 0.3
            m.tube("strand", [h, h + g * 0.9, h + g * r.uniform(1.4, 3.0) + r.normal(0, 0.3, 3)], [0.17, 0.12, 0.05], 3, obj=o, dens=0.7)
    m.lathe("rope", [(0.01, -0.5), (RR * 0.98, 0)][::-1], 20, np.stack([a[0], b[0], np.cross(a[0], b[0])], 1), P[0], obj=o, dens=0.6)


def slings(m, o="SM_Pool28_Slings"):
    """Two sewn slings from one ring, a krab at the end of each: 0.95 and 0.70 m from the ring to the krab's far end. They hang from the origin and show their flat side along y."""
    q = np.linspace(0, TAU, 33)
    m.tube("alloy", np.stack([19 * np.cos(q), 0 * q, -23 + 23 * np.sin(q)], 1), 4.2, 12, caps=False, obj=o, dens=1.2)
    for i, (long, sx) in enumerate(((950.0, -1), (700.0, 1))):
        z0, z1 = -42.0, -long + 104.0
        # its middle, how it turns, how far its two sides are apart
        mid = lambda t: np.stack([sx * (4 + 30 * np.sin(t * math.pi * 0.55) + 4 * np.sin(t * 6 + i)), 5 * np.sin(t * 5 + 2 * i) + sx * 3, z0 + (z1 - z0) * t], -1)      # noqa: E731
        turn = lambda t: 0.55 * np.sin(t * 5.2 + i * 1.8) + 0.25 * (1 - 2 * i)                                                          # noqa: E731
        t = np.linspace(0, 1, 60)
        for side in (-1, 1):
            c, s = np.cos(turn(t)), np.sin(turn(t))
            open_ = side * 11.0 * np.sin(math.pi * t) ** 0.7
            deep = side * (2.8 + 3.0 * np.sin(math.pi * t))
            strap(m, o, "sling%d" % i, mid(t) + np.stack([c * open_ + s * deep, s * open_ - c * deep, 0 * t], 1), np.stack([c, s, 0 * t], 1), 16.0, 2.2, 1.0)
        for e, up in ((0.0, 1), (1.0, -1)):                          # round the ring and round the krab
            w = np.linspace(0, math.pi, 13)
            c, s = math.cos(turn(e)), math.sin(turn(e))
            strap(m, o, "sling%d" % i, mid(np.array(e)) + np.stack([s * 2.8 * np.cos(w), -c * 2.8 * np.cos(w), up * 4.5 * np.sin(w)], 1), V3(c, s, 0), 16.0, 2.2, 1.0)
        at = mid(np.array(1.0))
        krab(m, o, rot((0, 0, 1), 16 + 24 * i) @ rot((1, 0, 0), 180), V3(at[0], at[1], z1 - 50))
        e = 0.32 + 0.12 * i                                          # the sewn part, with a band of cloth round it
        m.box("mark", tuple(mid(np.array(e))), (42, 18, 46), 3.0, rot((0, 0, 1), math.degrees(turn(e))), obj=o, seg=2, dens=1.0)


def ropes(m):
    b = rope_books(m)
    rope_heap(m, b)
    cut_end(m, b)
    slings(m)


def braid(along, turn):
    """The sheath: strands that run round it both ways and pass over and under each other. Returns how high it is, and which strand lies on top (those of one hand 0 and up, the others -1 and down)."""
    u, v = CARRY * turn / TAU + along / PICK, CARRY * turn / TAU - along / PICK
    i, j = np.floor(u), np.floor(v)
    a, b = u - i - 0.5, v - j - 0.5
    one = np.mod(i + j, 2) < 1
    across, on = np.where(one, a, b), np.where(one, b, a)
    return np.sqrt(np.clip(1 - (1.9 * across) ** 2, 0, 1)) * (1 - 1.2 * on ** 2), np.where(one, np.mod(i, CARRY), -1 - np.mod(j, CARRY))


def paint_ropes(A):
    p, l, q = A.p, A.l, A.on
    book = q("rope") & (l[:, 2] > -0.5) & (p[:, 1] > 8000)
    sh = q("sheath")
    r_ = q("rope", "sheath")
    along, tw = l[:, 0], l[:, 1]
    k = np.where(book, l[:, 2], 9.0)
    Q = np.stack([along + 1700 * k, RR * np.cos(tw), RR * np.sin(tw)], 1).astype(F)
    Q = np.where(r_[:, None], Q, p)
    # a metre has to go on in the next one: the dirt fades to the same grey at both ends of it
    end = np.where(book, sm(0, 45, along) * sm(LONG, LONG - 45, along), 1.0)
    n1, n2, n3 = fbm(Q, 130, 21, 4) * end, fbm(Q, 26, 22, 5) * np.maximum(end, 0.25), fbm(Q, 3.2, 23, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    br, strand = braid(along, tw)
    A.lay(r_ * 1.0, np.array([0.400, 0.385, 0.340], F) * (0.72 + 0.34 * br + 0.07 * n1 + 0.07 * n2)[:, None], 0.88)
    A.lay(r_ * ((strand == 0) | (strand == 8)) * 0.92, np.array([0.260, 0.030, 0.022], F) * (0.7 + 0.4 * br)[:, None], 0.88)           # two red strands
    A.h += r_ * 0.45 * br
    A.lay(r_ * np.clip(0.34 + 0.6 * n1 + 0.4 * n2 + 0.3 * (0.6 - br), 0, 1) * 0.55, np.array([0.165, 0.135, 0.096], F) * (1 + 0.2 * n3)[:, None], 0.90)
    mud = r_ * sm(0.10, 0.36, n1 + 0.45 * n2 * end - 0.02)           # lengths that fell into the wet
    A.lay(mud * 0.85, np.array([0.092, 0.071, 0.047], F) * (1 + 0.25 * n3)[:, None], 0.78)
    A.h += mud * (0.35 * n3 - 0.2 * br)
    A.lay(sh * sm(586, 599, along) * 0.55, np.array([0.470, 0.455, 0.410], F) * (0.75 + 0.3 * br)[:, None], 0.88)                       # the end is clean: it was cut today
    c = q("core", "strand", "cutface")
    ply = np.abs(np.sin(1.5 * l[:, 1] + l[:, 0] * TAU / 9.0))        # three plies twisted together, each of fine yarn
    A.lay(c * 1.0, np.array([0.570, 0.560, 0.520], F) * (1 + 0.05 * n2 + q("strand") * (0.22 * ply ** 0.5 - 0.20 + 0.06 * np.sin(6 * l[:, 1] + l[:, 0] * 2.2)))[:, None], 0.86)
    A.h += q("strand") * (0.30 * ply ** 0.5 + 0.05 * np.sin(6 * l[:, 1] + l[:, 0] * 2.2))
    A.lay(c * sm(0.60, 0.15, A.ao) * 0.5, (0.260, 0.240, 0.200), 0.9)
    sc = A.lines(5, 500, (3, 26), 1.0, 0.3)
    al = q("alloy")
    A.lay(al * 1.0, np.array([0.200, 0.202, 0.205], F) * (1 + 0.07 * n2)[:, None], 0.48, 0.45)
    A.lay(al * sc * 0.6, (0.330, 0.330, 0.325), 0.42, 0.5)
    A.lay(q("sleevering") * 1.0, np.array([0.140, 0.028, 0.018], F) * (1 + 0.1 * n2)[:, None], 0.55, 0.2)
    A.lay(q("sleevering") * np.maximum(sc, sm(0.2, 0.5, n2)) * 0.6, (0.250, 0.245, 0.235), 0.5, 0.4)
    for i, col in enumerate(((0.185, 0.070, 0.014), (0.030, 0.075, 0.120))):
        w = q("sling%d" % i)
        A.lay(w * 1.0, np.array(col, F) * (1 + 0.12 * n3)[:, None], 0.84)
        A.lay(w * (np.abs(np.abs(l[:, 1]) - 5.4) < 0.9) * 0.8, (0.330, 0.320, 0.290), 0.84)
        A.h += w * 0.25 * np.sin(l[:, 0] * TAU / 2.4) * np.sin(l[:, 1] * TAU / 2.8)
        A.lay(w * np.clip(0.30 + 0.6 * n2 + 0.3 * n1, 0, 1) * 0.55, (0.105, 0.084, 0.058), 0.9)
    A.lay(q("mark") * 1.0, np.array([0.024, 0.024, 0.025], F) * (1 + 0.15 * n3)[:, None], 0.84)
    A.lay(~r_ * sm(0.65, 0.25, A.ao) * 0.6, (0.030, 0.025, 0.018), 0.9, 0.0)
    A.r = np.clip(A.r, 0.38, 1)


# ------------------------------------------------------------------ the bag that hung on it
def tin_book(m, k):
    """A tin of food, dented, with a paper label nobody sells."""
    L = G.Mesh()
    at = V3(9000, 400 * k, 500)
    prof = [(0.01, 1.8), (32, 1.8), (34.5, 0.2), (37, 0), (37.4, 1.6), (36.4, 3.2), (36.4, 104), (37.4, 105.6), (37, 107.4), (34.5, 107.2), (32, 105.8), (0.01, 105.8)]
    L.lathe("tin%d" % k, prof, 40, np.eye(3), at, obj="_lib", dens=1.0, smooth=35, cuts=(5, 6))
    for i in L.isl:
        P = i["P"] - at
        for c, wide, deep, to in (((30 * math.cos(k + 1), 30 * math.sin(k + 1), 70 - 20 * k), 26, 9 + 3 * k, (-math.cos(k + 1), -math.sin(k + 1), 0)), ((34 * math.cos(k + 3.6), 34 * math.sin(k + 3.6), 106), 20, 8, (-0.6 * math.cos(k + 3.6), -0.6 * math.sin(k + 3.6), -0.7))):
            P = P + np.asarray(to) * (deep * np.exp(-(np.linalg.norm(P - np.asarray(c), axis=-1) / wide) ** 2))[..., None]
        i["P"] = P + at
        i["L"] = i["P"] - at
    L.seat = at
    return L


def haul_bag(m, o="SM_Pool28_HaulBag"):
    """A hauling bag, 800 long, on its side along x; its seam has burst from end to end, above and in front (-y here, Unreal's +y), and what was in it comes out. Its origin is under its middle."""
    r = rng(15)
    k = dict(obj=o)
    nu, na = 74, 66
    u = np.linspace(0, 1, nu)
    edge0 = 0.30 * fbm(np.stack([u * 800, 0 * u, 0 * u], 1), 190, 71, 3) + 0.10 * fbm(np.stack([u * 800, 0 * u, 0 * u], 1), 34, 72, 3)
    edge1 = 0.28 * fbm(np.stack([u * 800 + 3000, 0 * u, 0 * u], 1), 170, 73, 3) + 0.10 * fbm(np.stack([u * 800, 0 * u + 50, 0 * u], 1), 30, 74, 3)
    gap = 0.10 + 0.95 * np.sin(math.pi * np.clip((u - 0.03) / 0.90, 0, 1)) ** 0.7
    mid = -math.pi * 0.5 + math.pi * 0.86                            # where the seam was: over the top, a little to the front
    mid = math.pi / 2 + 0.55                                         # measured from +y over the top to -y
    a0, a1 = mid + gap * 0.62 + edge0, mid + TAU - gap * 0.62 + edge1
    q = np.linspace(0, 1, na)
    U, Q_ = np.meshgrid(u, q, indexing="ij")
    A_ = a0[:, None] + (a1 - a0)[:, None] * Q_
    R_ = 208 * np.interp(U, [0, 0.02, 0.06, 0.80, 0.90, 1.0], [0.93, 0.99, 1.0, 1.0, 0.84, 0.50])
    X = -400 + 800 * U
    Y, Z = R_ * np.cos(A_), R_ * np.sin(A_)
    S3 = np.stack([X, Y, Z], -1).reshape(-1, 3)
    sag = sm(-0.2, 1.0, np.sin(A_)) * (52 + 26 * np.sin(math.pi * U))                                                                  # half empty: it has sunk in
    fold = 17 * fbm(S3, 150, 75, 3).reshape(U.shape) - 24 * (1 - np.abs(fbm(S3 * np.array([0.6, 1, 1]), 130, 76, 3).reshape(U.shape))) ** 6
    pleat = 9 * np.sin(A_ * 11 + 2 * np.sin(3 * A_)) * sm(0.80, 0.98, U)
    lip = np.exp(-(np.minimum(Q_, 1 - Q_) / 0.055) ** 2) * (34 * sm(0.05, 0.3, U) * sm(0.97, 0.7, U))                                  # torn edges stand up and curl
    rr = 1 + (fold + pleat + lip) / np.maximum(R_, 60)
    Y2, Z2 = Y * rr * 1.10, Z * rr - sag
    low = -150.0
    Z2 = np.where(Z2 < low + 26, low + 26 * np.exp((np.minimum(Z2, low + 26) - low - 26) / 26), Z2) - low                             # it lies flat underneath
    P = np.stack([X + 10 * np.sin(A_ * 2 + 1) * U, Y2, Z2 + 1.0], -1)
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[nu // 2], axis=0), axis=1))])
    UV = np.stack([X, np.broadcast_to(v[None], X.shape)], -1)
    L = np.stack([X, np.mod(A_, TAU), np.minimum(Q_, 1 - Q_) * 1000], -1)
    e = np.linspace(0, na - 1, 4).astype(int)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    c = np.array([0, 0, 150.0])
    out = np.einsum("ijk,ijk->ij", N, P - [0, 0, 0] * P - c * [0, 0, 1] - P * [1, 0, 0]).mean() > 0
    for i, j in zip(e[:-1], e[1:]):
        m.grid("skin", P[:, i:j + 1], UV[:, i:j + 1], L[:, i:j + 1], flip=not out, dens=0.9, smooth=70, **k)
        m.grid("lining", (P - N * (2.0 if out else -2.0))[:, i:j + 1], UV[:, i:j + 1], L[:, i:j + 1], flip=out, dens=0.45, smooth=70, **k)
    ring = P[0]
    V = np.concatenate([ring, [ring.mean(0) + [-14, 0, 0]]])
    j = np.arange(na - 1)
    T = np.stack([j, j + 1, np.full(na - 1, na)], 1)
    for part, t_, d in (("bottom", T, 0.8), ("lining", T[:, ::-1], 0.3)):
        nrm = np.cross(V[t_[5, 1]] - V[t_[5, 0]], V[t_[5, 2]] - V[t_[5, 0]])[0]
        m.add(part, V + ([0, 0, 0] if part == "bottom" else [2, 0, 0]), t_ if (nrm < 0) == (part == "bottom") else t_[:, ::-1], V[:, 1:], None, dens=d, **k)
    for q_, sg in ((0, 1), (na - 1, -1)):                            # threads along the seam
        for _ in range(20):
            i = int(r.integers(6, nu - 8))
            c = P[i, q_]
            d = unit(r.normal(0, 0.6, 3) + [0, 0, 0.5] + unit(P[i, q_] - P[i, q_ + 3 * sg]))
            long = r.uniform(8, 34)
            m.tube("thread", spline(np.array([c, c + d * long * 0.4, c + d * long * 0.8 + r.normal(0, 5, 3) - [0, 0, 4], c + d * long + r.normal(0, 6, 3) - [0, 0, 11]]), 7), 0.55, 4, dens=0.6, **k)
    # its straps: one whole, one torn off its seam, the haul loop with a rag of rope end
    for s, pts in ((0, [[-330, 150, 246], [-200, 232, 240], [-20, 262, 178], [170, 240, 218], [300, 150, 232]]), (1, [[-300, -186, 66], [-250, -262, 40], [-120, -330, 6], [40, -372, 4], [150, -440, 4], [180, -520, 5]])):
        c = spline(np.array(pts, float), 44)
        t = unit(np.gradient(c, axis=0))
        side = unit(np.cross(t, V3(0, 0, 1) if s else V3(0, 0.8, 0.6)))
        strap(m, o, "web", c, side, 50.0, 3.2, 0.9)
        if s:
            for _ in range(9):
                w = r.uniform(-22, 22)
                d = unit(t[-1] + r.normal(0, 0.35, 3) * [1, 1, 0.3])
                m.tube("thread", [c[-1] + side[-1] * w, c[-1] + side[-1] * w + d * 12, c[-1] + side[-1] * w + d * r.uniform(18, 40) + [0, 0, -2]], 0.8, 4, dens=0.6, **k)
    c = spline(np.array([[352, 40, 150], [420, 70, 176], [476, 20, 152], [452, -46, 96], [372, -50, 104]], float), 34)
    strap(m, o, "web", c, unit(np.cross(unit(np.gradient(c, axis=0)), V3(0.2, 0.3, 0.9))), 40.0, 3.2, 0.9)
    # ---- the blanket: out over the torn edge, down to the ground and forward
    bu, bv = np.linspace(-1, 1, 58), np.linspace(0, 1, 66)
    B, W_ = np.meshgrid(bu, bv, indexing="ij")
    line = np.array([[70, 128], [10, 176], [-70, 214], [-150, 206], [-214, 150], [-250, 78], [-292, 26], [-372, 13], [-470, 12], [-560, 11]], float)
    c = spline(line, 66)
    wide = np.interp(bv, [0, 0.35, 0.6, 1], [130, 168, 210, 236])
    S3 = np.stack([B * 200, W_ * 800, 0 * B + 500], -1).reshape(-1, 3)
    w1 = np.sin(B * 6.5 + 2.6 * np.sin(W_ * 5) + 1.5 * fbm(S3, 300, 81, 2).reshape(B.shape))
    lift = (17 + 13 * np.exp(-((W_ - 0.62) / 0.12) ** 2)) * w1 * sm(0.1, 0.35, W_) + 9 * fbm(S3, 90, 82, 3).reshape(B.shape)
    nrm = unit(np.stack([0 * bv, -np.gradient(c[:, 1]), np.gradient(c[:, 0])], 1))
    nrm = nrm * np.sign(nrm[len(bv) // 3, 2] + 1e-6)
    X = -40 + B * wide[None] + 40 * np.sin(W_ * 3) + 24 * fbm(S3, 260, 83, 2).reshape(B.shape)
    Pb = np.stack([X, c[None, :, 0] + 34 * np.sin(B * 2.2 + 0.6) * W_, c[None, :, 1] + 0 * B], -1) + nrm[None] * (lift + 18)[..., None]
    Pb[..., 2] = np.maximum(Pb[..., 2], 5 + 3 * w1)
    front = P[:, :na * 3 // 5]                                       # the bag from its torn edge in front down to the ground: the blanket lies over that edge and hangs outside
    for soft in (3, 2, 0):
        for i in range(Pb.shape[0]):
            for j in range(Pb.shape[1]):
                x, y, z = Pb[i, j]
                f = front[int(np.clip(round((x + 400) / 800 * (nu - 1)), 0, nu - 1))]
                edge = f[int(np.argmax(f[:14, 2]))]
                if y > edge[1] - 6:
                    Pb[i, j, 2] = max(z, edge[2] + 17 - 0.45 * max(0.0, y - edge[1] - 10))
                elif z < edge[2] + 17:
                    near = f[np.abs(f[:, 2] - z) < 22]
                    if len(near):
                        Pb[i, j, 1] = min(y, near[:, 1].min() - 13)
        for _ in range(soft):
            Pb[:, 1:-1] = 0.25 * Pb[:, :-2] + 0.5 * Pb[:, 1:-1] + 0.25 * Pb[:, 2:]
            Pb[1:-1] = 0.25 * Pb[:-2] + 0.5 * Pb[1:-1] + 0.25 * Pb[2:]
    Pb[..., 2] = np.maximum(Pb[..., 2], 5)
    from td_below22_kit import sheet
    sheet(m, o, Pb, 5.0, ("wool", "wool"), dens=0.8, rim="woolrim")
    books = [tin_book(m, i) for i in range(3)]
    for b in books:
        m += b
    lie = lambda yaw: rot((0, 0, 1), yaw) @ rot((0, 1, 0), 90)         # noqa: E731
    for j, (M, at) in enumerate(((lie(25), (250, -330, 37)), (lie(-64), (118, -640, 37)), (np.eye(3), (330, -470, 0)), (lie(108), (-330, -470, 37)), (lie(165), (430, -205, 37)), (lie(10), (150, -120, 196)), (lie(70), (228, -60, 178)),
                                    (rot((1, 0, 0), 24) @ rot((0, 0, 1), 40), (90, -28, 158)))):
        m.copies(books[j % 3], M, V3(*at), obj=o)


def paint_haul(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 170, 91, 4), fbm(p, 34, 92, 5), fbm(p, 4.5, 93, 4)
    A.lay(np.ones(A.k), (0.04, 0.04, 0.04), 0.8)
    s = q("skin", "bottom")
    col = np.array([0.205, 0.020, 0.013], F)                         # the red of the bags on the rope in 2.6
    A.lay(s * 1.0, col * (1 + 0.10 * n1 + 0.07 * n2)[:, None], 0.60)
    A.lay(q("bottom") * 1.0, np.array([0.026, 0.026, 0.026], F) * (1 + 0.1 * n2)[:, None], 0.66)
    sk = q("skin")
    A.lay(sk * (np.abs(l[:, 0] - 250) < 34), np.array([0.350, 0.340, 0.300], F) * (1 + 0.05 * n2)[:, None], 0.62)
    A.lay(sk * (l[:, 0] < -330), np.array([0.026, 0.026, 0.026], F) * (1 + 0.1 * n2)[:, None], 0.66)
    fold = (1 - np.abs(fbm(p * np.array([0.6, 1, 1], F), 84, 94, 3))) ** 12
    A.h += s * (1.6 * fold + 0.6 * fbm(p, 24, 95, 3) + 0.05 * np.sin(l[:, 0] * TAU / 2.4) * np.sin(p[:, 2] * TAU / 2.4))
    A.lay(s * fold * np.clip(0.4 + n3, 0, 1) * 0.5, col * 1.2 + 0.05, 0.74)
    A.lay(s * A.lines(5, 600, (10, 150), 1.0, 0.25) * np.clip(0.55 + n1, 0, 1) * 0.55, (0.230, 0.225, 0.205), 0.8)
    torn = q("skin", "lining") * sm(14, 2, l[:, 2] + 5 * n2)          # the cloth's own threads, where it tore
    A.lay(torn * 0.85, np.array([0.330, 0.320, 0.285], F) * (1 + 0.15 * n3)[:, None], 0.9)
    A.lay(q("lining") * (1 - np.clip(torn, 0, 1)), np.array([0.090, 0.095, 0.105], F) * (1 + 0.1 * n2)[:, None], 0.8)
    A.lay(q("thread") * 1.0, (0.340, 0.330, 0.295), 0.9)
    w = q("web")
    A.lay(w * 1.0, np.array([0.024, 0.024, 0.024], F) * (1 + 0.2 * n3)[:, None], 0.86)
    A.h += w * 0.3 * np.sin(l[:, 0] * TAU / 3.0) * np.sin(l[:, 1] * TAU / 3.6)
    A.lay(w * np.clip(0.30 + 0.6 * n2, 0, 1) * 0.5, CLAY * 0.7, 0.9)
    b = q("wool", "woolrim")
    x, y = l[:, 0], l[:, 1]
    A.lay(b * 1.0, np.array([0.215, 0.212, 0.205], F) * (1 + 0.10 * n1 + 0.08 * n2 + 0.22 * n3)[:, None], 0.96)
    for c, wd in ((96.0, 13.0), (128.0, 5.0)):                       # two dark blue stripes near its end
        A.lay(b * sm(1.5, -1.5, np.abs(y - y.max() - (-c)) - wd) * 0.8, np.array([0.030, 0.045, 0.085], F) * (1 + 0.2 * n3)[:, None], 0.96)
    A.h += b * (0.55 * n3 + 0.35 * np.sin(x * TAU / 3.6) * np.sin(y * TAU / 3.6))
    for k, (name, what, col, ink) in enumerate((("HARBY'S", "BAKED BEANS", (0.030, 0.090, 0.115), (0.430, 0.400, 0.310)), ("ORCHARD GATE", "PEACHES IN JUICE", (0.420, 0.300, 0.130), (0.170, 0.040, 0.020)), ("HARBY'S", "VEGETABLE SOUP", (0.110, 0.040, 0.022), (0.430, 0.400, 0.310)))):
        t = q("tin%d" % k)
        A.lay(t * 1.0, np.array([0.250, 0.246, 0.234], F) * (1 + 0.08 * n2)[:, None], 0.46, 0.5)
        r = np.hypot(l[:, 0], l[:, 1])
        ring = t * ((l[:, 2] > 104) | (l[:, 2] < 3)) * np.maximum(np.exp(-((r - 26) / 0.8) ** 2), np.exp(-((r - 20) / 0.8) ** 2))
        A.h += ring * 0.6
        f = t & (r > 27) & (l[:, 2] > 5) & (l[:, 2] < 102)
        im = np.zeros((int(98 * 8), int(230 * 8)), F)
        for u0 in (57, 172):
            words(im, 8, name, u0, 40, 17 if len(name) < 9 else 12.5, OLD, bold=0.4)
            words(im, 8, what, u0, 60, 9.6, FIRA % "Bold", gap=0.3)
            words(im, 8, "400 g", u0, 82, 8.0, FIRA % "Medium")
        j = np.where(f)[0]
        w = np.zeros(A.k, F)
        w[j] = read(im, 8, (np.arctan2(l[j, 1], l[j, 0]) + math.pi) * 36.4, 103 - l[j, 2])
        A.lay(f * 1.0, np.array(col, F) * (1 + 0.05 * n2)[:, None], 0.62, 0.0)
        A.lay(w * 0.95, ink, 0.62, 0.0)
        A.lay(f * sm(0.26, 0.42, n2 + 0.4 * n3) * 0.85, (0.250, 0.246, 0.234), 0.5, 0.4)
        A.lay(t * sm(0.05, 0.45, n1 + 0.4 * n2) * 0.45, CLAY * 0.6, 0.85, 0.0)
    mud = sm(70, 6, p[:, 2] + 34 * n1 + 16 * n2) * (p[:, 1] < 8000) + 0.8 * sm(0.12, 0.45, fbm(p, 120, 96, 5) - 0.02)
    A.lay(np.clip(mud, 0, 1) * np.clip(0.75 + 0.5 * n3, 0, 1) * ~q("thread") * (p[:, 0] < 8000) * 0.8, np.array([0.086, 0.066, 0.044], F) * (1 + 0.25 * n3)[:, None], 0.74, 0.0)
    A.lay(sm(0.60, 0.25, A.ao) * 0.6, (0.022, 0.018, 0.013), 0.9, 0.0)
    A.r = np.clip(A.r, 0.40, 1)


# ------------------------------------------------------------------ one krab by itself, and a wet sock
KRAB = V3(-2, 0, -48.6)                                              # the krab's middle, when the sling that holds it lies in the origin


def krab_alone(m, o="SM_Pool28_Krab"):
    """One krab with its gate shut and screwed up. It hangs along -z from the origin, where the sling lies in it, and its flat side looks along y."""
    k = dict(obj=o, dens=2.2)
    at = lambda P: np.asarray(P, float) * [1, -1, -1] + KRAB           # noqa: E731
    q = np.array([[20.9, 42], [19.4, 48.5], [13, 52.6], [2, 54], [-16, 49], [-25, 34], [-26, 0], [-26, -34], [-17, -49], [2, -54], [21, -48], [28.2, -35.5]], float)
    c = spline(q, 130)
    t = np.linspace(0, 1, 130)
    m.tube("alloy", at(np.stack([c[:, 0], 0 * t, c[:, 1]], 1)), (5.2 + 0.7 * np.sin(math.pi * t)) * (1 - 0.10 * np.exp(-((t - 1) / 0.02) ** 2)), 20, smooth=60, **k)
    a, b = V3(20, 0, 50), V3(29, 0, -33)
    g = lambda e: at(np.stack([a + (b - a) * x for x in e]))           # noqa: E731
    m.tube("alloy", g([0.03, 0.05, 0.98, 1.06]), [4.2, 4.5, 4.5, 4.5], 18, smooth=50, **k)
    m.tube("thread", g([0.02, 0.60]), 5.1, 18, smooth=50, **k)
    m.tube("sleevering", g([0.045, 0.060, 0.10, 0.105, 0.125, 0.13, 0.42, 0.425, 0.445, 0.45, 0.49, 0.505]), [5.9, 6.7, 6.9, 6.5, 6.5, 7.0, 7.0, 6.5, 6.5, 6.9, 6.7, 5.9], 26, smooth=40, **k)
    h = at(V3(28.4, 0, -30.5))
    for s in (-1, 1):
        m.lathe("pin", [(0.01, 6.2), (1.5, 6.1), (1.9, 5.6), (1.9, 3.0)], 14, rot((1, 0, 0), 90 * s), h, obj=o, dens=2.2)


def sock(m, o="SM_Pool28_Sock"):
    """A walking sock, wrung out and hung up by its loop on a nail: 100 wide, 60 deep, 300 long, its back to the wall at -x. Its origin is the nail."""
    k = dict(obj=o)
    nu, na = 86, 72
    t, a = np.linspace(0, 1, nu), np.linspace(-math.pi / 2, 1.5 * math.pi, na)
    c = spline(np.array([[17, 0, -14], [18, 0, -70], [20, -2, -128], [23, -1, -172], [25, 9, -212], [25, 27, -252], [22, 44, -292]], float), nu)
    d = unit(np.gradient(c, axis=0))
    w = unit(np.cross(d, V3(1, 0, 0)))                               # across the sock, in the plane of the wall
    w = w * np.sign(w[0, 1])
    wide = np.interp(t, [0, 0.10, 0.25, 0.45, 0.56, 0.66, 0.84, 0.93, 0.98, 1.0], [27, 37, 41, 41, 50, 46, 41, 34, 20, 4])
    deep = np.interp(t, [0, 0.12, 0.30, 0.52, 0.62, 0.86, 0.96, 1.0], [15, 12, 12, 17, 16, 13, 8, 2])
    k5 = np.array([1, 2, 3, 2, 1]) / 9
    wide, deep = [np.convolve(np.pad(v, 2, mode="edge"), k5, "valid") for v in (wide, deep)]
    heel = -7 * np.exp(-((t - 0.56) / 0.09) ** 2)
    T_, A_ = np.meshgrid(t, a, indexing="ij")
    ca, sa = np.cos(A_), np.sin(A_)
    S3 = np.stack([60 * ca, 60 * sa, 330 * T_], -1).reshape(-1, 3)
    soft = 5.5 * fbm(S3, 70, 5, 3).reshape(T_.shape) + 2.4 * fbm(S3, 24, 6, 3).reshape(T_.shape)
    ankle = np.exp(-((T_ - 0.57) / 0.10) ** 2) * sm(0.0, 0.8, ca) * 3.4 * np.sin(T_ * 118 + 2 * ca)                                     # it bunches where the foot turns
    hang = 3.6 * np.sin(A_ * 5 + 1.2) * np.exp(-(T_ / 0.24) ** 2)    # and it is drawn together at the top
    r = 1 + (soft + ankle + hang) / 34.0
    body = c[:, None] + w[:, None] * ((wide[:, None] * ca * r) + heel[:, None])[..., None] + V3(1, 0, 0) * (deep[:, None] * np.sign(sa) * np.abs(sa) ** 0.85 * r + 0.35 * soft)[..., None]
    droop = (1 - np.cos(A_ + math.pi / 2)) / 2                       # the loop holds its back up, its front hangs open
    body[..., 2] -= 17 * droop * np.exp(-(T_ / 0.10) ** 2)
    body[..., 0] += 9 * droop * np.exp(-(T_ / 0.12) ** 2)
    body[..., 0] = 2.0 + np.logaddexp(0, (body[..., 0] - 2.0) / 2.5) * 2.5                                                             # flat where it touches the wall
    body[:, -1] = body[:, 0]
    along = 330 * T_
    round_ = (A_ + math.pi / 2) * 33.0
    m.grid("wool", body, np.stack([along, round_], -1), np.stack([along, A_, round_], -1), obj=o, dens=1.0, smooth=80, flip=True)
    N = np.cross(np.gradient(body, axis=0), np.gradient(body, axis=1))
    N = unit(N)
    if np.einsum("ijk,ijk->ij", N, body - c[:, None]).mean() < 0:
        N = -N
    e = 26
    m.grid("woolin", (body - N * 2.6)[:e], np.stack([along, round_], -1)[:e], np.stack([along, A_, round_], -1)[:e], obj=o, dens=0.6, smooth=80)
    lip = np.stack([body[0], body[0] + N[0] * -1.3 + [0, 0, 1.4], body[0] - N[0] * 2.6], 1)
    m.grid("rimw", lip, np.stack([np.stack([round_[0], 0 * a + 1.8 * j], 1) for j in range(3)], 1), np.stack([np.stack([0 * a + 1.8 * j, a, round_[0]], 1) for j in range(3)], 1), obj=o, dens=0.9, smooth=80)
    top = body[0, 0]
    m.tube("loop", spline(np.array([top + [0, -7, -9], top + [1, -5, 2], [5, -2.4, 0.5], [6, 0, 3.4], [5, 2.4, 0.5], top + [1, 5, 2], top + [0, 7, -9]]), 30), 1.5, 9, dens=1.2, smooth=70, **k)
    m.lathe("nail", [(0.01, 17.5), (3.6, 17.2), (4.4, 16.2), (4.2, 15.2), (2.0, 14.6), (1.9, -8)], 16, rot((0, 1, 0), 90), V3(0, 0, 0), dens=1.4, **k)
    low = body[-1].mean(0)
    m.lathe("drop", [(0.01, 1.0), (1.2, 0.2), (2.0, -2.4), (2.1, -4.2), (1.4, -5.9), (0.01, -6.6)], 14, np.eye(3), low + [0, 0, -1.0], dens=1.0, smooth=80, **k)


def paint_small(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 60, 41, 4), fbm(p, 14, 42, 5), fbm(p, 2.2, 43, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    # ---- the krab: grey, polished where ropes ran through it, its letters struck into the spine
    al = q("alloy", "pin", "thread")
    z = p[:, 2] - KRAB[2]
    A.lay(al * 1.0, np.array([0.205, 0.207, 0.210], F) * (1 + 0.06 * n2 + 0.05 * n1)[:, None], 0.46, 0.45)
    bow = q("alloy") * sm(34, 50, np.abs(z)) * sm(40, 34, np.hypot(p[:, 0] - KRAB[0], z * 0.72))
    A.lay(bow * np.clip(0.6 + n2, 0, 1) * 0.8, (0.330, 0.330, 0.325), 0.34, 0.5)
    for seed, many, long, much in ((5, 900, (2, 16), 0.65), (6, 260, (8, 34), 0.5)):
        sc = A.lines(seed, many, long, 0.5, 0.3)
        A.lay(al * sc * np.clip(0.55 + n1, 0, 1) * much, (0.340, 0.340, 0.335), 0.40, 0.5)
        A.h -= al * sc * 0.03
    A.h += q("thread") * 0.35 * np.sin(l[:, 0] * TAU / 1.0)
    im = np.zeros((int(12 * 24), int(64 * 24)), F)
    words(im, 24, "24 kN   7   6      No. 0417", 32, 7.4, 4.4, FIRA % "Medium", gap=0.25)
    sp = q("alloy") & (p[:, 0] < KRAB[0] - 18) & (np.abs(z) < 32)
    for s in (-1, 1):
        j = np.where(sp & (s * p[:, 1] > 1.0))[0]
        w = np.zeros(A.k, F)
        w[j] = read(im, 24, 32 - z[j], 5.6 + s * (p[j, 0] - KRAB[0] + 26))
        A.lay(w * 0.85, (0.060, 0.060, 0.060), 0.7, 0.1)
        A.h -= w * 0.22
    r_ = q("sleevering")
    A.lay(r_ * 1.0, np.array([0.150, 0.026, 0.017], F) * (1 + 0.08 * n2)[:, None], 0.46, 0.25)
    A.h += r_ * 0.40 * np.abs(np.sin(l[:, 1] * 12)) * (A.ao > 0)
    A.lay(r_ * np.clip(np.maximum(sm(0.15, 0.42, n2 + 0.5 * n3), 0.9 * A.lines(9, 300, (2, 9), 0.6, 0.3)), 0, 1) * 0.7, (0.270, 0.265, 0.255), 0.42, 0.45)
    A.lay((al | r_) * sm(0.62, 0.25, A.ao) * 0.75, np.array([0.060, 0.047, 0.032], F), 0.85, 0.0)
    A.lay((al | r_) * sm(0.22, 0.55, n1 + 0.4 * n3) * 0.35, CLAY * 0.8, 0.85, 0.0)
    # ---- the sock: grey wool with a red heel and a red toe, darned once, and wet: the wetter the lower
    wool, inn = q("wool", "rimw"), q("woolin")
    along, turn, rd = l[:, 0], l[:, 1], l[:, 2]
    u, v = rd / 3.1, along / 2.5
    e = np.abs(2 * np.mod(u, 1) - 1)                                 # 0 in the middle of a row of stitches
    st = (1 - e ** 3) * (0.55 + 0.45 * np.sin(TAU * (v + 0.42 * (1 - e))))
    cuff = sm(78, 70, along) * (wool | inn)
    rib = np.sin(rd * TAU / 9.2)
    A.lay((wool | inn) * 1.0, np.array([0.098, 0.096, 0.088], F) * (1 + 0.34 * n3 + 0.10 * n2 + 0.38 * (st - 0.45))[:, None], 0.80)
    A.lay(cuff * sm(0.2, -0.5, rib) * 0.55, (0.030, 0.029, 0.027), 0.86)
    A.lay(cuff * (np.abs(along - 22) < 4.5) * 0.9, np.array([0.098, 0.028, 0.020], F) * (1 + 0.3 * n3 + 0.38 * (st - 0.45))[:, None], 0.80)
    he = wool * np.maximum(sm(1.05, 0.95, np.hypot((along - 186) / 40, (np.cos(turn) + 1.0) / 0.95)), sm(291, 294, along))
    A.lay(he * 0.95, np.array([0.098, 0.028, 0.020], F) * (1 + 0.3 * n3 + 0.38 * (st - 0.45))[:, None], 0.80)
    darn = wool * sm(1.02, 0.98, np.maximum(np.abs(along - 150) / 13, np.abs(rd - 128) / 11) + 0.08 * n2)
    weave = np.sign(np.sin(along * TAU / 4.4) * np.sin(rd * TAU / 4.4)) * 0.5
    A.lay(darn * 0.95, np.array([0.125, 0.104, 0.066], F) * (1 + 0.5 * weave + 0.2 * n3)[:, None], 0.82)
    A.h += (wool | inn) * (0.55 * st + 0.18 * n3) * (1 - darn) + cuff * 0.8 * rib + darn * 0.5 * weave
    wet = (wool | inn) * np.clip(0.35 + 0.65 * sm(40, 300, along) + 0.35 * n1, 0, 1)
    A.c *= (1 - 0.42 * wet)[:, None]
    A.r = np.where(wool | inn, 0.86 - 0.42 * wet + 0.08 * n3, A.r)
    A.lay(wool * sm(0.16, 0.45, n1 + 0.4 * n2) * 0.45, CLAY * 0.55, 0.62)
    A.lay(inn * sm(0.0, 60, along) * 0.7, (0.012, 0.012, 0.011), 0.9)
    A.lay(q("loop") * 1.0, np.array([0.130, 0.120, 0.095], F) * (1 + 0.25 * np.sin(l[:, 0] * TAU / 2.0 + 3 * l[:, 1]))[:, None], 0.82)
    A.lay(q("nail") * 1.0, np.array([0.085, 0.048, 0.028], F) * (1 + 0.3 * n3 + 0.2 * n2)[:, None], 0.82, 0.15)
    A.lay(q("drop") * 1.0, (0.045, 0.047, 0.045), 0.08)
    A.lay((wool | q("loop", "nail")) * sm(0.55, 0.15, A.ao) * 0.5, (0.016, 0.014, 0.011), 0.85)
    A.r = np.clip(A.r, 0.08, 1)


def small(m):
    krab_alone(m)
    sock(m)


GROUPS = {"Small": (small, paint_small, 2048, 1024, 40.0, 160),
          "Case": (lambda m: (case(False)(m), case(True)(m)), paint_case, 2048, 2048, 60.0, 420), "Ropes": (ropes, paint_ropes, 2048, 2048, 26.0, 520), "Haul": (haul_bag, paint_haul, 2048, 2048, 140.0, 900)}
