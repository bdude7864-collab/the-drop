"""THE DROP - what is left in the chapel: the communion rail with the names scratched into it, two pews, the harmonium, the hymn board, the candles. td_under24_props.py runs it. Millimetres."""
import math

import cv2
import numpy as np

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, tint, unit
from td_under24_paper import MUD, OLD, read, words

rng = np.random.default_rng
TAU = math.tau
DUST = np.array([0.170, 0.150, 0.118], F)

# ------------------------------------------------------------------ letters as a nail makes them: straight pulls, corner to corner. A box one wide and one high, y up
NAIL = {"A": "0,0 .45,1 .55,1 1,0;.18,.38 .84,.38", "B": "0,0 0,1 .62,1 .85,.8 .62,.53 0,.53;.62,.53 .95,.28 .66,0 0,0", "C": ".95,.82 .6,1 .22,.94 0,.6 .02,.3 .3,.02 .7,0 .96,.2", "D": "0,0 0,1 .5,1 .92,.68 .92,.3 .5,0 0,0",
        "E": ".85,1 0,1 0,0 .88,0;0,.52 .66,.52", "F": "0,0 0,1 .88,1;0,.53 .66,.53", "G": ".92,.84 .58,1 .2,.92 0,.55 .06,.2 .4,0 .84,.1 .9,.46 .56,.46", "H": "0,0 0,1;.86,0 .86,1;0,.52 .86,.52", "I": ".12,0 .12,1",
        "J": ".7,1 .7,.24 .46,0 .16,.05 0,.26", "K": "0,0 0,1;.84,1 0,.42;.26,.6 .9,0", "L": "0,1 0,0 .8,0", "M": "0,0 .08,1 .5,.3 .94,1 1,0", "N": "0,0 0,1 .86,0 .86,1", "O": ".45,1 .08,.78 0,.4 .22,.04 .6,0 .92,.3 .92,.7 .62,.98 .45,1",
        "P": "0,0 0,1 .64,1 .88,.76 .64,.47 0,.47", "R": "0,0 0,1 .64,1 .88,.77 .62,.5 0,.5;.42,.5 .92,0", "S": ".86,.86 .5,1 .12,.88 .1,.62 .78,.42 .88,.18 .52,0 .04,.12", "T": "0,1 .96,1;.48,1 .48,0", "U": "0,1 .02,.24 .3,0 .66,.02 .86,.28 .88,1",
        "V": "0,1 .44,0 .92,1", "W": "0,1 .24,0 .5,.72 .76,0 1,1", "X": "0,0 .9,1;0,1 .9,0", "Y": "0,1 .44,.48 .92,1;.44,.48 .44,0", "Z": "0,1 .88,1 0,0 .92,0", ".": ".1,0 .16,.08 .22,0", "1": "0,.76 .3,1 .3,0", "2": ".02,.8 .4,1 .8,.8 .72,.5 0,0 .9,0",
        "4": ".66,0 .66,1 0,.32 .94,.32", "8": ".44,.54 .1,.76 .42,1 .78,.78 .44,.54 .02,.24 .42,0 .86,.24 .44,.54", "9": ".82,.62 .4,.46 .04,.72 .36,1 .78,.86 .82,.5 .56,0"}
THIN = {"I": 0.24, ".": 0.30, "1": 0.40, "J": 0.80, "M": 1.12, "W": 1.16}
NAMES = ["21 APRIL 1894", "ARTHUR WEBB 14", "JOS. PELL", "WM. PELL", "GEO. TRANTER", "SAML. OAKES", "JN. DYSON", "ELI MARSH", "HY. COLLIER", "ALB. NASH", "THOS. NASH", "JAS. BIRTLE", "EDW. SLACK", "FRED. SLACK", "CHAS. HOLROYD",
         "WALTER IMPEY", "D. REES", "IDRIS REES", "PATK. DOYLE", "ISAAC TURLEY"]
GROUP = [(-1360, (4, 3)), (-420, (4, 3)), (560, (3, 3))]             # where each of the three groups begins, and how many lines stand in its two columns


def scratch(im, px, text, x, y, high, seed):
    """x, y: the foot of the first letter, y down. Some lines were pulled twice, none is quite straight, and the nail slipped now and then."""
    r = rng(seed)
    slope = r.normal(0, 0.012)
    for ch in text:
        w = high * 0.62 * THIN.get(ch, 1.0)
        if ch != " ":
            k, lean, up = high * (1 + r.normal(0, 0.05)), r.normal(0.02, 0.05), r.normal(0, 0.7)
            for part in NAIL[ch].split(";"):
                q = np.array([[float(v) for v in c.split(",")] for c in part.split()])
                q = q + r.normal(0, 0.018, q.shape)
                q[:, 1] += 0.20 * (q[:, 0] - 0.4)                    # nobody kneeling pulls a level line, and a light from the end of the rail finds only what is not level
                P = np.stack([x + q[:, 0] * w + lean * q[:, 1] * k, y - q[:, 1] * k + up], 1)
                for again in range(1 + (r.random() < 0.35)):
                    for a, b in zip(P[:-1], P[1:]):
                        n = max(4, int(np.hypot(*(b - a)) / 1.2))
                        t = np.linspace(-0.02, 1.02 + 0.10 * (r.random() < 0.15), n)[:, None]
                        L = a + (b - a) * t + again * r.normal(0, 0.28, 2) + np.cumsum(r.normal(0, 0.035, (n, 2)), 0)
                        cv2.polylines(im, [(L * px * 16).astype(np.int32)], False, float(r.uniform(0.72, 1.0)), max(1, int(round(px * r.uniform(0.75, 1.05)))), cv2.LINE_AA, 4)
        x += w + high * 0.23 if ch != " " else high * 0.42
        y += slope * w
    return x


def names(px=5.0, W=3400.0, D=150.0):
    """The top board from above, height in millimetres; the picture's upper edge is the side away from whoever kneels there."""
    im = np.zeros((int(D * px), int(W * px)), F)
    k = 0
    for g, (x0, rows) in enumerate(GROUP):
        for c, n in enumerate(rows):
            for i in range(n):
                scratch(im, px, NAMES[k], W / 2 + x0 + c * 400 + rng(k).normal(0, 5), 35 + 34.5 * i + rng(k + 40).normal(0, 1.4) + 9 * (c == 1), 24.0, 500 + k)
                k += 1
    assert k == len(NAMES)
    im = cv2.GaussianBlur(np.clip(im, 0, 1), (0, 0), 0.46 * px)
    gy, gx = np.gradient(im * px)
    s = np.hypot(gx, gy)
    return -im * 0.31 / np.percentile(s[s > 0.25 * s.max()], 85)


def turned(m, part, o, x, y, z0, z1, r, dens=1.0, n=20):
    """A baluster: square ends, between them what a lathe makes of oak."""
    h = z1 - z0
    for a, b in ((z0, z0 + 0.13 * h), (z1 - 0.12 * h, z1)):
        m.box(part, (x, y, (a + b) / 2), (2 * r, 2 * r, b - a), 2.5, obj=o, dens=dens)
    t = [(0.13, 0.70), (0.15, 0.98), (0.17, 1.0), (0.185, 0.72), (0.20, 0.55), (0.235, 0.62), (0.31, 0.93), (0.38, 1.0), (0.46, 0.92), (0.58, 0.66), (0.70, 0.50), (0.755, 0.46), (0.77, 0.66), (0.785, 0.72), (0.80, 0.62), (0.815, 0.50), (0.84, 0.74),
         (0.86, 0.95), (0.88, 0.92)]
    m.lathe(part, [(r * k, z0 + h * v) for v, k in t], n, at=(x, y, 0), obj=o, dens=dens)


def rail(m, o="SM_Under24_Rail"):
    X, Y = np.meshgrid(np.linspace(-1700, 1700, 120), np.linspace(-75, 75, 9), indexing="ij")
    m.grid("top", np.stack([X, Y, 0 * X + 880], -1), np.stack([X, Y], -1), obj=o, dens=2.75)
    e = np.linspace(-1700, 1700, 60)
    for s in (-1, 1):                                                # a moulding under its edge
        prof = np.array([(75, 880), (78, 877), (79, 868), (76, 860), (70, 856), (66, 848), (58, 842), (52, 838)], float)
        P = np.stack([np.repeat(e[:, None], len(prof), 1), np.repeat(s * prof[None, :, 0], 60, 0), np.repeat(prof[None, :, 1], 60, 0)], -1)
        c = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
        m.grid("side", P, np.stack([P[..., 0], np.broadcast_to(c, P.shape[:2])], -1), flip=s < 0, obj=o, dens=0.8, smooth=40)
        q = np.concatenate([[[0, 838]], np.stack([prof[:, 0], prof[:, 1]], 1)[::-1]])
        for z in (-1, 1):
            V = np.concatenate([np.stack([0 * q[:, 0] + z * 1700, s * q[:, 0], q[:, 1]], 1), [[z * 1700, 0, 880]]])
            j = np.arange(1, len(V) - 1)
            T_ = np.stack([0 * j, j, j + 1], 1)
            m.add("end", V, T_ if s * z > 0 else T_[:, ::-1], V[:, 1:], obj=o, dens=0.9)
    m.box("side", (0, 0, 826), (3380, 62, 30), 2, obj=o, dens=0.5)
    m.box("side", (0, 0, 40), (3400, 96, 80), 5, obj=o, dens=0.6, n=(6, 1, 1))
    for x in np.linspace(-1660, 1660, 5):
        turned(m, "post", o, x, 0, 80, 812, 38, 0.9, 24)
    for x in np.linspace(-1660, 1660, 21):
        if min(abs(x - k) for k in np.linspace(-1660, 1660, 5)) > 20:
            turned(m, "post", o, x, 0, 80, 812, 20, 0.8, 16)


def grain(A):
    """For every texel: along its piece's longest side, across it, and a number of its own for every piece."""
    P = [i["P"].reshape(-1, 3) for i in A.m.isl]
    ax = np.array([int(np.argmax(np.ptp(q, 0))) for q in P])[A.isl][A.t]
    c = np.array([q.mean(0) for q in P], F)[A.isl][A.t]
    k = np.arange(A.k)
    own = np.sin(c[:, 0] * 0.0137 + c[:, 1] * 0.0291 + c[:, 2] * 0.0173)
    along = A.p[k, ax]
    across = np.stack([np.where(ax == 0, A.p[:, 1], A.p[:, 0]), np.where(ax == 2, A.p[:, 1], A.p[:, 2])], 1)
    return along, across, own


def oak(A, m, col, seed=1, coat=None, worn=0.5, tide=600.0, soak=1.0, gloss=0.50, rel=1.0):
    """Old timber of any piece: its grain, its cracks, what is left of a coat of paint or varnish, edges rubbed bare, and the mud up to `tide`, with a line where it stood."""
    p = A.p
    if not np.any(m):
        return
    m = np.asarray(m, F)
    al, ac, own = grain(A)
    off = own * 700
    g0 = np.stack([ac[:, 0] + off, ac[:, 1] - off, al / 28], 1)
    g1, g2 = fbm(g0, 34, seed, 4, 0.55), fbm(np.stack([ac[:, 0] + off, ac[:, 1], al / 46], 1), 6.0, seed + 1, 4, 0.6)
    n1, n2, n3 = fbm(p, 260, seed + 2, 4), fbm(p, 42, seed + 3, 5), fbm(p, 5, seed + 4, 3)
    ring = 0.5 + 0.5 * np.sin((ac[:, 0] + 0.6 * ac[:, 1]) * 0.36 + 7 * g1)
    A.lay(m, np.asarray(col, F)[None] * (0.62 + 0.42 * ring + 0.34 * g2 + 0.16 * n1 + 0.16 * own)[:, None].clip(0.15), gloss + 0.10 * g2)
    ck = sm(0.42, 0.64, fbm(np.stack([ac[:, 0] + off, ac[:, 1], al / 38], 1), 14, seed + 5, 4, 0.6, 1))
    A.lay(m * ck * 0.75, np.asarray(col, F) * 0.12, 0.7)
    A.h += rel * m * (0.18 * ring + 0.26 * g2 + 0.06 * n3 - 0.9 * ck)      # rel: how far the grain stands up; little on what was planed and varnished
    if not hasattr(A, "_edge"):
        A._edge = sm(0.22, 0.62, 1 - A.rays(18, 9.0, inner=True, bias=0.3))
    w = 0.60 * fbm(p, 95, seed + 6, 6, 0.62) + 0.36 * A._edge + 0.18 * ck
    if coat is not None:
        on = m * sm(0.40 + 0.14 * (0.5 - worn), 0.36 + 0.14 * (0.5 - worn), w)
        A.lay(on * 0.94, np.asarray(coat, F)[None] * (1 + 0.16 * n1 + 0.14 * n2 + 0.06 * n3)[:, None], gloss - 0.10 + 0.08 * n2)
        A.h += on * (0.30 + 0.05 * n3)
    else:
        A.lay(m * sm(0.30, 0.52, w) * 0.40, np.asarray(col, F) * 1.7, gloss + 0.12)
    # what a hundred and thirty wet years put on it
    A.lay(m * np.clip(0.26 + 0.55 * n1 + 0.50 * n2, 0, 1) * 0.55 * soak, (0.016, 0.013, 0.010), gloss)
    A.lay(m * sm(0.5, 0.95, A.n[:, 2]) * np.clip(0.42 + 0.55 * n2 + 0.3 * n1, 0, 1) * 0.72 * soak, MUD * 1.15, 0.55)
    A.lay(m * sm(0.62, 0.20, A.ao + 0.14 * n2) * 0.62, MUD * 0.55, 0.6)
    if tide:
        mud(A, m, tide, n1, n2, n3)


def mud(A, m, tide, n1, n2, n3):
    """The coat it stood in, the line, two older lines, a brown breath above."""
    hz = A.p[:, 2] - tide - 14 * n1 - 9 * n2
    c = m * sm(12, -12, hz + 5 * n3) * np.clip(0.78 + 0.4 * n2 + 0.3 * sm(-60, -400, hz), 0, 1)
    A.lay(c, MUD * (1 + 0.24 * n2 + 0.2 * n3)[:, None], 0.46)
    A.lay(c * sm(-220, -10, hz + 40 * n2) * 0.5, np.array([0.120, 0.099, 0.072], F) * (1 + 0.2 * n2)[:, None], 0.72)
    A.h += c * (0.9 + 0.7 * n2 + 0.4 * n3)
    for at, how, w in ((4, 0.85, 4.0), (-52, 0.40, 4.0), (-104, 0.30, 5.0)):
        A.lay(m * np.exp(-((hz - at) / w) ** 2) * how, (0.205, 0.170, 0.125), 0.8)
    A.lay(m * sm(420, 0, hz) * (hz > 0) * np.clip(0.30 + 0.6 * n2, 0, 1) * 0.5, MUD * 0.9, 0.55)


def paint_rail(A):
    p, q = A.p, A.on
    A.lay(np.ones(A.k), (0.03, 0.025, 0.02), 0.6)
    a = q("top", "side", "end", "post") * 1.0
    oak(A, a, (0.078, 0.050, 0.027), 3, coat=(0.034, 0.019, 0.010), worn=0.62, tide=430.0, soak=0.8, gloss=0.52)
    t = q("top")
    n2 = fbm(p, 42, 6, 5)
    # its top: flat, dull, pale from elbows. The grain there is kept low, or it would write as loudly as the nail
    A.h[t] *= 0.22
    A.lay(t * 0.75, np.array([0.066, 0.045, 0.027], F) * (1 + 0.20 * fbm(p * V3(0.03, 1, 1).astype(F), 7, 8, 4, 0.6) + 0.12 * n2)[:, None], 0.66)
    A.lay(t * np.clip(0.20 + 0.5 * n2, 0, 1) * 0.30, MUD * 0.8, 0.70)
    px = 5.0
    A.h += t * read(names(px), px, p[:, 0] + 1700, 75 - p[:, 1])     # real cuts, and nothing of them in the colour
    A.r = np.where(t, np.clip(A.r, 0.58, 0.8), A.r)


GROUPS = {"Rail": (rail, paint_rail, 4096, 2048, 90.0, 1150)}


# ------------------------------------------------------------------ pews, harmonium, hymn board, candles
def end_panel(m, part, o, x, y0, y1, z1, thick, dens=1.0, round_=True):
    """The end of a pew: a board on edge, cut out for the arm, its top round or square. y0: the front."""
    if round_:
        P = [(y0 + 30, 0), (y0 + 8, 60), (y0, 200), (y0 + 14, 430), (y0 + 40, 560), (y0 + 92, 622), (y0 + 170, 640), (y0 + 262, 668)]
        a = np.linspace(math.pi, 0.0, 14)
        c, r = (y0 + 262 + y1) / 2, (y1 - y0 - 262) / 2
        P += [(c + r * math.cos(v), z1 - r + r * math.sin(v)) for v in a] + [(y1 + 6, 300), (y1, 0)]
    else:
        P = [(y0, 0), (y0, 610), (y0 + 210, 640), (y0 + 236, z1 - 60), (y0 + 270, z1), (y1, z1), (y1, 0)]
    P = np.array(P, float)
    m.slab(part, P, [], thick, 4.0, lambda q, h: np.column_stack([np.asarray(h, float) + x, q]), step=40, obj=o, dens=dens)


def pew(kind):
    """2300 long; whoever sits in it looks to -y here, Unreal's +y. The middle of its foot is the origin."""
    from td_under23_fronts import Front

    def make(m, o="SM_Under24_Pew_" + kind):
        f = Front(m, o)
        A_ = kind == "A"
        z1, D = (930.0, 235.0) if A_ else (860.0, 225.0)
        for s in (-1, 1):
            end_panel(m, "wood", o, s * (1150 - 21), -D, D, z1, 42, 1.0, A_)
        seat = 445.0
        if A_:
            f.box("wood", -1108, 1108, -D + 26, 118, seat - 30, seat, 6, 1.0, (), (6, 2, 1))
        else:                                                        # two boards; the front one has come away at one end
            f.box("wood", -1108, 1108, -28, 112, seat - 28, seat, 5, 1.0, (), (6, 1, 1))
            m.box("wood", (0, 0, 0), (2196, 158, 27), 5, rot((0, 1, 0), 3.1) @ rot((1, 0, 0), -4.0), at=V3(-6, -112, seat - 72), obj=o, dens=1.0, n=(6, 1, 1))
        for x in (-560, 0, 560):
            f.box("wood", x - 19, x + 19, -D + 60, 100, 0, seat - 30, 4, 0.6, ("z",))
        f.box("wood", -1108, 1108, -D + 62, -D + 84, seat - 118, seat - 30, 4, 0.7, (), (6, 1, 1))
        M = rot((1, 0, 0), -9.0)                                     # the back leans a little away from the sitter
        h = (z1 - seat - 70) / (3 if A_ else 2)
        for k in range(3 if A_ else 2):
            m.box("wood", (0, 0, 0), (2216, 21, h - (3 if A_ else 26)), 3, M, at=V3(0, 128 + (k + 0.5) * h * 0.158, seat + 26 + (k + 0.5) * h), obj=o, dens=1.0, n=(6, 1, 1))
        zt = seat + 26 + (z1 - seat - 70)
        m.box("wood", (0, 0, 0), (2216, 58, 30), 8, M, at=V3(0, 128 + (zt - seat) * 0.158, zt + 12), obj=o, dens=1.0, n=(6, 1, 1))
        if A_:                                                       # a ledge behind it for the books of the next row
            f.box("wood", -1108, 1108, 190, 304, 772, 792, 5, 0.9, (), (6, 1, 1))
            f.box("wood", -1108, 1108, 296, 310, 792, 806, 3, 0.8, (), (6, 1, 1))
    return make


KEYS = dict(x0=-419.0, w=23.28, y0=-266.0, y1=-134.0, z=752.0)
DOWN = {9, 13, 16, 24, 30}                                           # white keys that never came up again


def harmonium(m, o="SM_Under24_Harmonium"):
    """1150 x 550 x 1200; the player sits at -y here, Unreal's +y."""
    from td_under23_fronts import Front
    f = Front(m, o)
    W = 575.0
    f.box("case", -W, W, -262, 275, 0, 74, 7, 0.9, (), (4, 2, 1))
    for s in (-1, 1):                                                # its cheeks, cut out in front of the keys
        P = np.array([(-150, 74), (-150, 640), (-275, 676), (-275, 790), (-262, 806), (-150, 838), (-128, 1158), (262, 1158), (262, 74)], float)
        m.slab("case", P, [], 36, 4.0, lambda q, h, s=s: np.column_stack([np.asarray(h, float) + s * (W - 18), q]), step=60, obj=o, dens=0.95)
    f.box("case", -W - 18, W + 18, -190, 275, 1158, 1186, 8, 1.0, (), (4, 2, 1))
    f.box("case", -W - 6, W + 6, -176, 266, 1186, 1200, 5, 0.7, ("-z",), (4, 2, 1))
    f.plane("case", -W + 36, W - 36, 74, 1158, 262, 0.35, back=True)
    # below the keys: three panels of fretwork with cloth behind, two treadles
    f.box("case", -W + 36, W - 36, -146, -120, 74, 260, 4, 0.9)
    f.box("case", -W + 36, W - 36, -146, -120, 590, 690, 4, 0.9)
    e = np.linspace(-W + 36, W - 36, 4)
    for a, b in zip(e[:-1], e[1:]):
        f.box("case", a, a + 34, -146, -120, 260, 590, 4, 0.9)
        f.box("case", b - 34, b, -146, -120, 260, 590, 4, 0.9)
        f.plane("fret", a + 34, b - 34, 260, 590, -130, 1.1)
    for s in (-1, 1):
        M = rot((1, 0, 0), 27)
        m.box("case", (0, 0, 0), (250, 212, 20), 4, M, at=V3(s * 150, -186, 132), obj=o, dens=0.9)
        m.box("carpet", (0, 0, 0), (232, 184, 6), 2, M, at=V3(s * 150, -186, 132) + M @ V3(0, -4, 12), obj=o, dens=1.0)
        f.box("iron", s * 150 - 6, s * 150 + 6, -190, -184, 150, 262, 1, 0.8)
    # the keyboard
    f.box("case", -W + 36, W - 36, -274, -70, 676, 716, 5, 0.9)
    f.box("case", -W + 36, W - 36, -274, -268, 716, 744, 3, 0.9)
    k, r = KEYS, rng(3)
    for s in (-1, 1):
        f.box("case", *sorted((s * (W - 36), s * 421)), -266, -120, 716, 774, 5, 1.0)
    for i in range(36):
        x = k["x0"] + i * k["w"]
        dip = 9.0 if i in DOWN else r.normal(0, 0.45)
        tip = V3(x + k["w"] / 2, -100, k["z"] - 15)
        M = rot((1, 0, 0), math.degrees(math.asin(np.clip(dip / 166, -0.2, 0.2))))
        m.box("ivory", (0, 0, 0), (k["w"] - 1.1, 166, 26), 1.6, M, at=tip + M @ V3(0, -83, 2), obj=o, dens=1.8)
        if i % 7 in (0, 1, 3, 4, 5) and i < 35:
            m.box("ebony", (0, 0, 0), (11.6, 94, 17), 2.4, M, at=tip + M @ V3(k["w"] / 2, -46, 22), obj=o, dens=1.8)
    f.box("felt", -421, 421, -136, -118, 738, 762, 2, 0.8)
    # stops: nine of them, some drawn
    m.box("case", (0, 0, 0), (2 * W - 72, 16, 96), 3, rot((1, 0, 0), -18), at=V3(0, -124, 806), obj=o, dens=1.1)
    for i in range(9):
        out = (34, 6, 34, 6, 6, 34, 6, 6, 34)[i]
        M = rot((1, 0, 0), 90 - 18)
        at = V3(-400 + 100 * i, -128, 806)
        m.lathe("ebony", [(5.5, -4), (5.5, 14 + out), (12, 17 + out), (13.5, 23 + out), (12.5, 30 + out), (10.4, 31 + out)], 16, M, at, obj=o, dens=1.5)
        m.lathe("ivory", [(10.4, 31 + out), (9, 32.2 + out), (0.01, 32.4 + out)], 16, M, at, obj=o, dens=3.0)
    f.box("case", -W + 36, W - 36, -118, -100, 850, 1158, 4, 1.0)
    # the lid folded up against it, and the desk for the book
    m.box("case", (0, 0, 0), (2 * W - 76, 16, 236), 4, rot((1, 0, 0), -9), at=V3(0, -146, 972), obj=o, dens=1.1)
    m.box("case", (0, 0, 0), (560, 12, 190), 3, rot((1, 0, 0), -14), at=V3(0, -178, 1014), obj=o, dens=1.1)
    m.box("case", (0, 0, 0), (560, 34, 12), 3, rot((1, 0, 0), -14), at=V3(0, -216, 922), obj=o, dens=1.1)
    for s in (-1, 1):                                                # two arms of brass for candles
        m.tube("brass", spline(np.array([[s * 520, -126, 905], [s * 520, -170, 896], [s * 520, -222, 912], [s * 520, -236, 948]]), 20), 5, 8, obj=o, dens=1.2)
        m.lathe("brass", [(4, 0), (30, 6), (31, 9), (12, 8), (13, 30), (11, 30), (10.5, 12), (0.01, 12)], 18, at=(s * 520, -236, 946), obj=o, dens=1.2)
        m.lathe("brass", [(0.01, 5), (17, 4), (19, 0)], 16, rot((1, 0, 0), 90), V3(s * 520, -120, 905), obj=o, dens=1.2)


def hymn_board(m, o="SM_Under24_HymnBoard"):
    """440 x 660; its back is at y = 0, the middle of it is the origin."""
    from td_under23_fronts import Front
    f = Front(m, o)
    P = [(-220, -330), (220, -330), (220, 210)] + [(220 * math.cos(a), 210 + 120 * math.sin(a)) for a in np.linspace(0.12, math.pi - 0.12, 15)] + [(-220, 210)]
    m.slab("case", np.array(P, float), [], 20, 4, lambda q, h: np.column_stack([q[:, 0], -np.asarray(h, float) - 10, q[:, 1]]), step=30, obj=o, dens=1.3)
    for z in (-290, -132, 26, 184):
        f.box("case", -196, 196, -34, -18, z - 9, z + 9, 3, 1.2)
        f.box("case", -196, 196, -40, -33, z - 16, z + 15, 2, 1.0)
    for row, n in enumerate(("205", "18", "412")):
        for i, c in enumerate(n):
            x = (i - (len(n) - 1) / 2) * 98 + (3, -2, 4)[i] * (row - 1)
            m.box("card" + c, (0, 0, 0), (88, 3, 134), 0.8, rot((0, 1, 0), (1.2, -0.8, 2.0)[i] * (1 - row) - 0.4), at=V3(x, -25 - i, 105 - 158 * row), obj=o, dens=1.5)


def candles(m, o="SM_Under24_Candles"):
    """Nine ends on a strip of tin; the middle of its foot is the origin."""
    from td_under23_fronts import Front
    f, r = Front(m, o), rng(9)
    f.box("tin", -232, 232, -34, 34, 0, 1.6, 0.6, 1.3, (), (6, 1, 1))
    for s in (-1, 1):
        f.box("tin", -232, 232, *sorted((s * 34, s * 32.6)), 0, 9, 0.5, 1.2, (), (6, 1, 1))
        f.box("tin", *sorted((s * 232, s * 230.6)), -34, 34, 0, 9, 0.5, 1.2)
    for i, h in enumerate((58, 22, 7, 41, 74, 13, 31, 4, 49)):
        x, y, R0 = -196 + 49 * i + r.normal(0, 2), r.normal(0, 4), 11.2
        s = 40 + i

        def wax(X, x=x, y=y, h=h, s=s):
            q = X - [x, y, 0]
            a = np.arctan2(q[:, 1], q[:, 0])
            d = np.hypot(q[:, 0], q[:, 1])
            rim = h + 2.2 * np.sin(a + s) + 1.2 * np.sin(3 * a + 2 * s)
            runs = 3.4 * np.clip(fbm(np.stack([np.cos(a) * 14, np.sin(a) * 14 + 60 * s, q[:, 2] * 0.10], 1), 13, s, 3) + 0.15, 0, 1) * sm(h + 2, h - 14, q[:, 2])
            body = np.maximum(d - R0 - runs - 0.4 * fbm(X, 9, s, 2), q[:, 2] - rim)
            body = np.maximum(body, -(np.hypot(d / 8.4, (q[:, 2] - rim - 1.0) / min(7.0, 0.6 * h)) - 1) * 6)
            pool = np.maximum(d - (17 + 5 * np.sin(2 * a + s) + 3 * np.sin(5 * a)), q[:, 2] - (3.4 + 5 * sm(18, 10, d)))
            k = np.clip(0.5 + 0.5 * (pool - body) / 4, 0, 1)
            return np.maximum(pool + (body - pool) * k - 4 * k * (1 - k), 1.4 - q[:, 2])
        m.soft("wax", wax, (x - 30, y - 30, 0), (x + 30, y + 30, h + 9), 1.1, 900, obj=o, dens=2.2, whole=True)
        lean = r.normal(0, 2.2, 2)
        m.tube("wick", [[x, y, max(2, h - 6)], [x + lean[0] * 0.4, y + lean[1] * 0.4, h + 2], [x + lean[0], y + lean[1], h + 6]], [0.9, 0.9, 0.6], 6, obj=o, dens=2.0)


def paint_chapel(A):
    from td_under24_office import metals
    from td_under24_paper import INK, PAPER
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 220, 1, 4), fbm(p, 36, 2, 5), fbm(p, 4.5, 3, 3)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.021), 0.6)
    pewA, pewB, har, hym, can = (A.of("SM_Under24_" + k) for k in ("Pew_A", "Pew_B", "Harmonium", "HymnBoard", "Candles"))
    oak(A, q("wood") & pewA, (0.070, 0.044, 0.025), 51, coat=(0.034, 0.019, 0.011), worn=0.62, tide=430.0, gloss=0.56, rel=0.45)
    oak(A, q("wood") & pewB, (0.080, 0.058, 0.036), 52, tide=430.0, gloss=0.64, rel=0.7)
    oak(A, q("case") & har, (0.072, 0.042, 0.024), 53, coat=(0.040, 0.019, 0.011), worn=0.56, tide=430.0, gloss=0.56, rel=0.28)
    oak(A, q("case") & hym, (0.074, 0.048, 0.027), 54, coat=(0.036, 0.020, 0.012), worn=0.6, tide=0, gloss=0.58, rel=0.35)
    A.lay(q("wood") * sm(0.75, 0.95, A.n[:, 2]) * (np.abs(z - 447) < 14) * np.clip(0.30 + 0.8 * n2, 0, 1) * 0.4, (0.090, 0.060, 0.036), 0.42)     # polished by sitting
    for ob, no in ((pewA, "7"), (pewB, "12")):                       # a number at each end, for the rent
        s = ob & (np.abs(A.n[:, 0]) > 0.9) & (np.abs(x) > 1140)
        im = np.zeros((90 * 6, 90 * 6), F)
        words(im, 6, no, 45, 66, 62, OLD, bold=1.0)
        w = s * read(im, 6, np.where(x > 0, y, -y) + 45 + 60, 45 - (z - 520))
        A.lay(w * sm(0.62, 0.46, 0.6 * fbm(p, 30, 55, 5) + 0.28) * 0.8, (0.330, 0.300, 0.220), 0.7)
    # ivory gone the yellow of old teeth, ebony, felt
    iv, eb = q("ivory"), q("ebony")
    A.lay(iv * 1.0, np.array([0.420, 0.360, 0.225], F) * (1 + 0.10 * n2 + 0.05 * n3 + 0.05 * np.sin(np.floor((x + 419) / 23.28) * 2.7))[:, None], 0.42)
    A.lay(iv * np.clip(0.18 + 0.7 * n2, 0, 1) * 0.55, (0.130, 0.095, 0.052), 0.55)
    joint = iv & (np.abs(y + 206) < 0.5) & (z > 735)
    A.lay(joint * 0.6, (0.09, 0.07, 0.04), 0.6)
    A.lay(eb * 1.0, np.array([0.014, 0.012, 0.011], F) * (1 + 0.2 * n2)[:, None], 0.42)
    A.lay(q("felt") * 1.0, (0.060, 0.010, 0.010), 0.95)
    im = np.zeros((26 * 16, 26 * 9 * 16), F)                         # what the stops are called
    for i, s in enumerate(("Bourdon", "Dulciana", "Diapason", "Echo", "Forte", "Voix", "Viola", "Flute", "Vox")):
        words(im, 16, s, 26 * i + 13, 14.6, 4.6, OLD, bold=0.05)
    st = iv & (z > 780)
    i_ = np.clip(np.round((x + 400) / 100), 0, 8)
    w = st * read(im, 16, i_ * 26 + 13 + (x + 400 - 100 * i_), 13 - (z - 806 - (-128 - y) * 0.325) / 0.95)
    A.lay(w * 0.9, (0.020, 0.018, 0.016), 0.5)
    # fretwork: a pattern sawn out of a thin board, faded cloth behind it
    fr = q("fret")
    u, v = np.mod(x + 1000, 66) - 33, np.mod(z - 260, 66) - 33
    d = np.minimum(np.abs(np.hypot(u, v) - 24), np.minimum(np.abs(np.abs(u) - np.abs(v)) * 0.707, np.hypot(np.abs(u) - 33, np.abs(v) - 33) - 9)) - 3.4
    wood = fr * sm(0.7, -0.7, d)
    A.lay(fr * 1.0, np.array([0.070, 0.022, 0.018], F) * (1 + 0.3 * n2 + 0.12 * np.sin(x * 3) * np.sin(z * 3))[:, None], 0.95)
    A.lay(wood, np.array([0.046, 0.023, 0.013], F) * (1 + 0.3 * n2)[:, None], 0.50)
    A.h += 2.2 * wood
    A.lay(fr * (1 - wood) * sm(1.8, 0, d) * 0.7, (0.010, 0.006, 0.005), 0.95)
    c = q("carpet")
    A.lay(c * 1.0, np.array([0.072, 0.026, 0.020], F) * (1 + 0.35 * np.sin(x * 0.13) * np.sin(y * 0.13) + 0.4 * n2 + 0.2 * n3)[:, None], 0.97)
    A.h += c * 0.8 * n3
    A.lay(c * np.exp(-((np.abs(x) - 150) / 60) ** 2) * 0.6, (0.050, 0.040, 0.028), 0.97)
    mud(A, (fr | c) * 1.0, 430.0, n1, n2, n3)
    metals(A, 0, n1, n2, n3)
    # hymn board: gilt letters, numbers on card
    im = np.zeros((90 * 5, 400 * 5), F)
    words(im, 5, "HYMNS", 200, 66, 62, OLD, gap=10, bold=1.0)
    w = hym * (A.n[:, 1] < -0.8) * (y < -18) * read(im, 5, x + 200, 66 - (z - 224))
    A.lay(w * sm(0.60, 0.46, 0.6 * fbm(p, 34, 56, 5) + 0.28) * 0.9, (0.250, 0.170, 0.062), 0.48, 0.35)
    r = rng(12)
    for ch in "20518412":
        s = q("card" + ch)
        A.lay(s * 1.0, PAPER * (1 + 0.08 * n1 + 0.10 * n2)[:, None], 0.80)
    im = np.zeros((480 * 5, 440 * 5), F)
    for row, n in enumerate(("205", "18", "412")):
        for i, ch in enumerate(n):
            cx = (i - (len(n) - 1) / 2) * 98 + (3, -2, 4)[i] * (row - 1)
            words(im, 5, ch, 220 + cx, 80 + 158 * row + 42, 122, OLD, bold=1.6)
    cards = q(*["card" + c for c in "0124518"])
    w = cards * (A.n[:, 1] < -0.8) * read(im, 5, x + 220, 185 - z)
    A.lay(w * np.clip(0.92 + 0.2 * n2, 0, 1), INK * 0.5, 0.65)
    A.lay(cards * sm(-0.1, 0.4, n2) * 0.45, (0.150, 0.105, 0.055), 0.85)
    A.lay(hym * np.clip(0.18 + 0.5 * n1 + 0.4 * n2, 0, 1) * 0.35, MUD * 0.9, 0.7)
    # tallow and tin
    wa = q("wax")
    A.lay(wa * 1.0, np.array([0.420, 0.370, 0.255], F) * (1 + 0.08 * n2 + 0.05 * n3)[:, None], 0.46)
    A.lay(wa * np.clip(0.22 + 0.6 * n2 + 0.3 * sm(0.4, 0.9, A.n[:, 2]), 0, 1) * 0.55, (0.120, 0.098, 0.064), 0.60)
    A.lay(q("wick") * 1.0, (0.010, 0.009, 0.008), 0.9)
    t = q("tin")
    A.lay(t * 1.0, np.array([0.085, 0.050, 0.030], F) * (1 + 0.5 * n2 + 0.2 * n3)[:, None], 0.70, 0.15)
    A.lay(t * sm(0.05, 0.4, n2) * 0.6, (0.140, 0.140, 0.130), 0.5, 0.4)
    A.r = np.maximum(A.r, 0.34)


GROUPS["Chapel"] = (lambda m: (pew("A")(m), pew("B")(m), harmonium(m), hymn_board(m), candles(m)), paint_chapel, 4096, 2048, 90.0, 2600)
