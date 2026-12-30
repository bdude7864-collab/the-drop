"""THE DROP - Low Bank Row, the old street under Dalton Street (mission 2.3, and 2.4 walks through the same one): boards and what they lie on, two house fronts, signs under mud, a gas lamp.
python3 blender/under23/td_under23_street.py [Wood Webb Signs Lamp House]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. In Unreal x runs along the boardwalk, +y looks to the mud street, z = 0 is the top of the boards; Unreal turns y round, so here
the street is at -y, and whoever stands in it reads from -x to +x. Everything was buried in wet mud about 1894 and has just been let out: black, wet, and seen by one head lamp.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under23")))
os.environ["TD_KIT_PREFIX"] = "Under23"
sys.path.insert(0, os.path.join(HERE, "..", "below22"))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import F, G, V3, fbm, rot, sm, tint, unit  # noqa: E402

K.SLOTS.clear()
rng = np.random.default_rng
TAU = math.tau
MUD = np.array([0.066, 0.052, 0.036], F)                             # river mud, wet
DRY = np.array([0.150, 0.124, 0.090], F)                             # the same, dried to a skin


# ------------------------------------------------------------------ 1. boards
NAILS = (-900.0, 0.0, 900.0)
HOLE = -450.0                                                        # Unreal's y = +0.45


def board(m, o, seed, rotten=False, hole=False):
    """2400 x 176 x 40, the middle of its top is the origin. rotten: split, soft, a centimetre lower between its nails."""
    r = rng(seed)
    bow = r.uniform(-1, 1)
    split = (r.uniform(-46, 46), r.uniform(0, 9))

    def height(x, y):
        P = np.stack([x, y / 7, 0 * x + seed * 500.0], -1).reshape(-1, 3)
        z = -2.8 * (1 - (x / 88) ** 2) - 4.2 * np.clip((np.abs(x) - 80) / 8, 0, 1) ** 2 + 1.2 * fbm(P, 70, seed, 4).reshape(x.shape) + 0.5 * bow * x / 88
        if rotten:
            near = np.min([np.abs(y - n) for n in NAILS], 0)
            z = z - 10.5 * sm(40, 400, near) * (0.85 + 0.25 * fbm(P, 240, seed + 3, 2).reshape(x.shape))
            c = split[0] + 7 * np.sin(y / 170 + split[1]) + 3 * np.sin(y / 47)
            on = sm(0.0, 0.25, fbm(np.stack([0 * y, y, 0 * y + seed], -1).reshape(-1, 3), 900, seed + 5, 2).reshape(x.shape) + 0.25)
            z = z - 13 * np.exp(-((x - c) / 2.6) ** 2) * on
            z = z - 3.5 * np.clip(fbm(P * [1, 2.2, 1], 34, seed + 6, 4).reshape(x.shape), 0, 1)
        return z

    def piece(y0, end, strips=None):
        """From a sawn end at y0 to `end`: a number, or for the hole a tip for each strip of splinters."""
        s = 1 if (end if strips is None else end[0]) > y0 else -1
        if strips is None:
            xs = np.concatenate([[-88, -86.5, -84], np.linspace(-80, 80, 33), [84, 86.5, 88]])
            tip = np.full(len(xs), float(end))
        else:
            xs = np.concatenate([[a + 0.25, (a + b) / 2, b - 0.25] for a, b in zip(strips[:-1], strips[1:])])
            tip = np.repeat(end, 3) - s * np.stack([r.gamma(1.3, 9, len(end)), r.gamma(1.0, 3, len(end)), r.gamma(1.3, 9, len(end))], 1).ravel()
        v = np.linspace(0, 1, 150 if strips is None else 90)
        if strips is not None:
            v = np.concatenate([np.linspace(0, 0.86, 60), np.linspace(0.875, 1, 26)])
        X = np.broadcast_to(xs[:, None], (len(xs), len(v))).copy()
        Y = y0 + (tip[:, None] - y0) * v
        Z = height(X, Y)
        B = np.full_like(Z, -40.0) + (Z - height(X, 0 * Y)) * (0.8 if rotten else 0.0)
        if strips is not None:
            left = np.abs(tip[:, None] - Y)
            t = sm(62, 0, left)
            bend = 24 * sm(210, 0, np.abs(HOLE - s * 175 - Y) * (np.sign((HOLE - s * 175 - Y) * s) > 0)) + 0.0
            Z, B = Z - bend - 9 * t, B - bend
            B = B + (Z - 1.2 - B) * t ** 1.3
        Y = Y + 1.6 * fbm(np.stack([X, 0 * X, 0 * X + seed], -1).reshape(-1, 3), 22, seed + 8, 3).reshape(X.shape) * (v < 0.01)
        T, U = np.stack([X, Y, Z], -1), np.stack([X, Y, B], -1)
        L = np.stack([X, Y, 0 * X], -1)
        m.grid("top", T, np.stack([Y, X], -1), L, flip=s < 0, obj=o, dens=1.0, smooth=60)
        m.grid("under", U, np.stack([Y, X], -1), L, flip=s > 0, obj=o, dens=0.16)
        for i, fl in ((0, True), (-1, False)):                       # its long edges
            q = np.linspace(0, 1, 5)[None, :, None]
            m.grid("side", U[i][:, None] * (1 - q) + T[i][:, None] * q, np.stack(np.broadcast_arrays(Y[i][:, None], 40 * q[..., 0]), -1),
                   np.stack(np.broadcast_arrays(X[i][:, None], Y[i][:, None], 40 * (1 - q[..., 0])), -1), flip=fl if s > 0 else not fl, obj=o, dens=0.7)
        for j, fl in ((0, s < 0), (-1, s > 0)):                      # and its ends
            q = np.linspace(0, 1, 5)[None, :, None]
            m.grid("end", U[:, j][:, None] * (1 - q) + T[:, j][:, None] * q, np.stack(np.broadcast_arrays(xs[:, None], 40 * q[..., 0]), -1),
                   np.stack(np.broadcast_arrays(xs[:, None], Y[:, j][:, None], 40 * (1 - q[..., 0])), -1), flip=fl, obj=o, dens=1.0)
    if not hole:
        piece(-1200.0, 1200.0)
    else:
        for y0, s in ((-1200.0, 1), (1200.0, -1)):
            cut = [-88.0]
            while cut[-1] < 82:
                cut.append(min(88.0, cut[-1] + float(np.clip(r.gamma(1.6, 6.5), 3.0, 26))))
            if cut[-1] < 88:
                cut[-1] = 88.0
            n = len(cut) - 1
            out = np.clip(r.gamma(1.6, 19, n), 0, 118) + 24 * fbm(np.stack([np.array(cut[:-1]), 0 * np.array(cut[:-1]), 0 * np.array(cut[:-1])], 1), 60, seed, 2)
            piece(y0, HOLE - s * 175 + s * out, np.array(cut))
            for k in range(7):                                       # what still hangs on by a few fibres
                x, a = r.uniform(-78, 78), r.uniform(0.3, 1.25)
                le = r.uniform(35, 130)
                b = V3(x, HOLE - s * 178, -r.uniform(24, 36))
                t = np.linspace(0, 1, 7)[:, None]
                P = b + t * le * V3(r.uniform(-0.25, 0.25), s * math.cos(a), -math.sin(a)) + V3(0, 0, -14) * t * t
                m.tube("sliver", P, np.interp(t[:, 0], [0, 0.6, 1], [3.6, 2.3, 0.3]), 5, obj=o, dens=0.8)
    for n in NAILS:                                                  # cut nails: heads that were never quite square, driven flush and stood proud since
        for x in (-52.0, 52.0):
            at = V3(x + r.uniform(-5, 5), n + r.uniform(-6, 6), 0)
            z = float(height(np.array([[at[0]]]), np.array([[at[1]]]))[0, 0])
            M = rot((0, 0, 1), r.uniform(-28, 28)) @ rot((1, 0, 0), r.uniform(-5, 5))
            m.box("nail", (0, 0, 0), (r.uniform(8.2, 9.8), r.uniform(7.8, 9.4), 4.4), 0.9, M, at=at + V3(0, 0, z + 0.4), obj=o, dens=2.0)


def bearer(m, o="SM_Under23_Bearer"):
    xs = np.linspace(-1800, 1800, 140)
    ring = np.array([(-50, -190), (50, -190), (50, -40), (-50, -40), (-50, -190)], float)
    for k in range(4):
        a, b = ring[k], ring[k + 1]
        q = np.linspace(0, 1, 9)
        yz = a + (b - a) * q[:, None]
        rnd = 5.0 * (np.abs(q - 0.5) * 2) ** 8
        X = np.broadcast_to(xs[:, None], (140, 9))
        Y, Z = np.broadcast_to(yz[:, 0], X.shape).copy(), np.broadcast_to(yz[:, 1], X.shape).copy()
        nrm = ((0, -1), (1, 0), (0, 1), (-1, 0))[k]
        c = np.stack([X, Y, Z], -1).reshape(-1, 3)
        d = (3.2 * fbm(c * [0.16, 1, 1], 46, 3, 3).reshape(X.shape) - 1.5 - rnd) * (0 if k == 2 else 1) - (rnd if k == 2 else 0)
        P = np.stack([X, Y + nrm[0] * d, Z + nrm[1] * d], -1)
        m.grid("beam", P, np.stack([X, np.broadcast_to(q * np.linalg.norm(b - a), X.shape)], -1), np.stack([Y, X, Z], -1), obj=o, dens=0.55 if k != 0 else 0.2, smooth=70)
    for s in (-1, 1):
        Y, Z = np.meshgrid(np.linspace(-47, 47, 5), np.linspace(-187, -43, 6), indexing="ij")
        m.grid("beamend", np.stack([0 * Y + s * 1800, Y, Z], -1), np.stack([Y, Z], -1), np.stack([Y, 0 * Y + s * 1800, Z], -1), flip=s < 0, obj=o, dens=0.8)


BOARDS = {"SM_Under23_Plank_A": (1, False, False), "SM_Under23_Plank_B": (2, False, False), "SM_Under23_Plank_C": (3, False, False), "SM_Under23_Plank_D": (4, False, False),
          "SM_Under23_Plank_E": (5, True, False), "SM_Under23_Plank_F": (6, True, False), "SM_Under23_PlankHole": (7, True, True)}


def boards(m):
    for o, (seed, rotten, hole) in BOARDS.items():
        board(m, o, seed, rotten, hole)
    bearer(m)


def wet_wood(A, m, P, x, y, bad=0.0, light=1.0):
    """Oak or elm that lay in wet mud for a hundred and thirty years: black, its soft rings washed out. P: places for the noise, x across the grain, y along it."""
    long = np.stack([x, y / 26, P[:, 2]], 1)
    g1 = fbm(long, 26, 11, 4, 0.55)
    g2 = fbm(np.stack([x, y / 44, P[:, 2]], 1), 6.5, 12, 4, 0.6)
    g3 = fbm(np.stack([x, y / 60, P[:, 2]], 1), 2.6, 13, 2)
    ring = 0.5 + 0.5 * np.sin(x * 0.42 + 9.0 * fbm(np.stack([x, y / 5.5, P[:, 2]], 1), 150, 14, 3) + 1.5 * g1)
    n = fbm(P, 240, 15, 4)
    c = np.array([0.0215, 0.0175, 0.0135], F)[None] + (np.array([0.060, 0.045, 0.031], F) - np.array([0.0215, 0.0175, 0.0135], F))[None] * np.clip(0.42 * ring + 0.36 + 0.34 * g2 + 0.22 * n, 0, 1)[:, None]
    A.lay(m, c * (light * (1 - 0.30 * bad))[:, None] if np.ndim(light) or np.ndim(bad) else c * light * (1 - 0.30 * bad), 0.24 + 0.10 * g2 + 0.05 * n)
    check = sm(0.36, 0.62, fbm(np.stack([x, y / 34, P[:, 2]], 1), 12, 16, 4, 0.6, 1))                       # drying cracks along the grain
    A.h += m * (0.55 * ring + 0.75 * g2 + 0.25 * g3 - 1.3 * check)
    A.lay(m * check * 0.75, (0.008, 0.0065, 0.005), 0.5)
    return ring, g2, check, n


def paint_boards(A):
    p, l, q = A.p, A.l, A.on
    obj = A._obj.astype(F)
    P = p + np.stack([0 * obj, obj * 3137.0, obj * 911.0], 1)
    x, y = l[:, 0], l[:, 1] + obj * 3137.0
    beam = q("beam", "beamend")
    bad = np.zeros(A.k, F)
    for o, (_, rotten, hole) in BOARDS.items():
        bad += A.of(o) * (1.0 if rotten else 0.0)
    wood = q("top", "side", "under", "end", "sliver", "beam", "beamend")
    tone = 0.92 + 0.16 * np.sin(obj * 2.3 + 1)
    ring, g2, check, n = wet_wood(A, wood * 1.0, P, x, y, bad, tone)
    t = q("top")
    f = fbm(P, 60, 21, 5, 0.6)
    # where feet went for years the middle is paler and smoother; the grain stands up
    walk = t * np.exp(-((x + 14 * n) / 46) ** 2) * np.clip(0.55 + 0.7 * fbm(P * V3(1, 0.3, 1).astype(F), 170, 22, 3), 0, 1) * (1 - 0.6 * bad)
    A.lay(walk * 0.62, np.array([0.098, 0.077, 0.055], F) * (0.72 + 0.5 * ring)[:, None], 0.22)
    # end grain, broken wood: pale inside, for that is new
    e = q("end", "beamend")
    A.lay(e * 0.6, np.array([0.050, 0.038, 0.027], F) * (1 + 0.5 * np.sin(np.hypot(x - 30, l[:, 2] * 1.2 + 90) * 0.9))[:, None], 0.5)
    h = A.of("SM_Under23_PlankHole")
    new = h * sm(150, 40, np.abs(np.abs(l[:, 1] - HOLE) - 135)) * np.clip(0.35 + 0.9 * f + 0.4 * g2, 0, 1)
    A.lay(new * np.where(q("sliver", "end"), 0.9, 0.6), np.array([0.180, 0.112, 0.060], F) * (1 + 0.4 * g2)[:, None], 0.70)
    A.lay(q("sliver") * 0.55, np.array([0.170, 0.105, 0.056], F) * (1 + 0.4 * g2)[:, None], 0.72)
    # rot: it has gone soft, breaks into little cubes, and a grey bloom creeps over it. Not much: one is meant to doubt
    cube = sm(0.10, 0.02, np.abs(((l[:, 1] + 9 * fbm(P, 30, 23, 3) + 60 * np.floor(x / 26 + 0.3 * f)) % 47) - 23.5) / 23.5) * sm(0.0, 0.35, f + 0.2)
    A.h -= t * bad * 0.7 * cube
    A.lay(t * bad * cube * 0.6, (0.007, 0.006, 0.005), 0.75)
    A.lay(t * bad * np.clip(0.25 + 0.7 * f, 0, 1) * 0.40, (0.034, 0.026, 0.019), 0.52)
    A.lay(t * bad * sm(0.30, 0.55, fbm(P, 85, 24, 5, 0.62)) * 0.28, (0.115, 0.112, 0.098), 0.75)
    # mud: in the grain, in the cracks, along the edges, and a film that dries in places
    low = np.clip(0.5 - 0.55 * g2 + 0.8 * check, 0, 1)
    edge = sm(64, 88, np.abs(x)) * (t > 0)
    mud = wood * (~beam) * np.clip(0.34 * low + 0.55 * sm(0.05, 0.55, f + 0.35 * n + 0.25 * edge) + 0.30 * edge * (0.6 + f), 0, 1)
    A.lay(mud * 0.78, MUD * (1 + 0.25 * f)[:, None], 0.36 + 0.10 * f)
    A.h += mud * (0.5 + 0.4 * f)
    A.lay(beam * np.clip(0.45 + 0.9 * f + 0.4 * n, 0, 1) * 0.8, MUD * (0.9 + 0.25 * f)[:, None], 0.38)
    A.lay(q("under") * 0.7, MUD * 0.6, 0.6)
    # nails: rust that has walked out into the wood along its grain, a black rim where iron met oak, and the heads themselves
    A.c *= 0.60                                                      # it has never dried since 1894
    r = rng(77)
    for o in BOARDS:
        for i, isl in enumerate(j for j in A.m.isl if j["obj"] == o and j["part"] == "nail"):
            if i % 1 == 0:
                c = isl["P"].reshape(-1, 3).mean(0)
                k = np.where(A.of(o) & t & (np.abs(l[:, 1] - c[1]) < 240) & (np.abs(x - c[0]) < 60))[0]
                if len(k) == 0:
                    continue
                key = (o, round(c[0] / 30), round(c[1] / 60))
                if key in seen:
                    continue
                seen.add(key)
                # no two alike: a stain of two or three centimetres, dark brown, some hardly there, a few with a tail along the grain
                big, how = float(np.clip(r.gamma(9, 0.115), 0.55, 1.6)), r.uniform(0.35, 1.0)
                dx, dy = x[k] - c[0] - r.uniform(-2.5, 2.5), l[k, 1] - c[1] - r.uniform(-4, 4)
                d = (np.hypot(dx, dy / r.uniform(1.1, 1.7)) + 5.5 * f[k] + 3.5 * g2[k]) / big
                w = np.zeros(A.k, F)
                w[k] = np.exp(-((d - 14) / 5.0) ** 2) * 0.55 * how
                A.lay(w, (0.007, 0.007, 0.008), 0.34)
                w[k] = np.exp(-(dx + 2 * g2[k]) ** 2 / 26) * sm(120 * big, 10, np.abs(dy)) * 0.55 * max(0.0, how - 0.45)
                A.lay(w, (0.030, 0.015, 0.009), 0.36)
                w[k] = sm(13.5, 5.5, d) * (0.45 + 0.50 * how)
                A.lay(w, np.array([0.045, 0.022, 0.012], F) * (1 + 0.45 * f + 0.35 * g2)[:, None], 0.50)
    na = q("nail")
    A.lay(na * 1.0, np.array([0.072, 0.036, 0.020], F) * (1 + 0.6 * f + 0.4 * g2)[:, None], 0.48, 0.35)
    A.lay(na * sm(0.55, 0.95, A.n[:, 2]) * np.clip(0.45 + 0.9 * f, 0, 1) * 0.7, (0.235, 0.200, 0.170), 0.28, 0.85)     # boot soles keep a little iron bright
    A.h += na * 0.35 * fbm(P, 3.0, 25, 3)
    # wet: the hollows stand full
    wet = wood * sm(0.10, -0.35, g2 + 0.4 * f) * sm(0.55, 0.9, A.n[:, 2])
    A.r = np.clip(A.r * np.where(na, 1.0, 0.86) - 0.16 * wet, 0.09, 1)


seen = set()
GROUPS = {"Wood": (boards, paint_boards, 4096, 2048, 90.0, 2600)}
for part in ("fronts", "signs"):
    try:
        mod = __import__("td_under23_" + part)
        GROUPS.update(mod.GROUPS)
    except ImportError as e:
        if "td_under23_" not in str(e):
            raise



def whole_sheet(isl, W, H, gutter=0):
    for i in isl:
        i["tex"], i["mmpp"] = i["UV"] / 2700.0, 2700.0 / W
    return W / 2700.0


if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far = GROUPS[g][:5]
        M = G.Mesh(cut=GROUPS[g][5] if len(GROUPS[g]) > 5 else 1600)
        make(M)
        if g == "Brick":                                             # a tile fills its sheet to the last texel: it may not have the margin that islands need
            keep, G.pack = G.pack, whole_sheet
        A = G.Atlas(M, W, H, gutter=4, rays=28, far=far, name=g)
        if g == "Brick":
            G.pack = keep
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        clear = (A.a < 0.999).any()                                  # panes: how thick the mud on them is stands in the alpha
        A.a = np.clip(A.a, 0.02, 1.0)
        K.save(A, g, alpha=clear)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M
