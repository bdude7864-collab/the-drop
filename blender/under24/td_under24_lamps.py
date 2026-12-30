"""THE DROP - the lamp room of the pit: the shed of corrugated iron, the tally board with its sixty hooks, one brass tally, the lamp man's slate, a shelf of safety lamps with five gaps.
td_under24_props.py runs it. Millimetres; the side one looks at is -y here, +y in Unreal."""
import math

import cv2
import numpy as np

import td_below22_kit as K
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, tint, unit
from td_under23_fronts import Front
from td_under24_chapel import grain, mud, oak
from td_under24_office import metals, tile_mesh, tiler
from td_under24_paper import MUD, OLD, read, words

rng = np.random.default_rng
TAU = math.tau
K.TILES["corrugated"] = ("Zinc", 2280.0)                                  # thirty waves of corrugated iron
PITCH = 76.0


# ------------------------------------------------------------------ the shed
def waves(m, o, at, u, v, long, high, out, seed):
    """A wall of corrugated iron: from `at` along u and up v, so many millimetres; `out` is the way it looks. Its lower edge is eaten."""
    n = int(round(long / PITCH * 6)) + 1
    s = np.linspace(0, long, n)
    t = np.linspace(0, high, max(3, int(high / 170)))
    S, T_ = np.meshgrid(s, t, indexing="ij")
    P = np.stack([S, T_, 0 * S + seed * 900.0], -1).reshape(-1, 3)
    dent = (14 * fbm(P, 900, seed, 3) + 5 * fbm(P, 240, seed + 1, 3)).reshape(S.shape)
    eaten = (np.clip(34 + 60 * fbm(np.stack([s, 0 * s, 0 * s + seed], 1), 260, seed + 2, 4), 0, 95))[:, None] * (T_ < 1)
    A = np.asarray(at, float) + S[..., None] * u + (T_ + eaten)[..., None] * v + (9 * np.sin(S / PITCH * TAU) + dent)[..., None] * out
    i, j = np.meshgrid(np.arange(n - 1), np.arange(len(t) - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a, b, c, d = i * len(t) + j, (i + 1) * len(t) + j, (i + 1) * len(t) + j + 1, i * len(t) + j + 1
    Q = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    right = np.dot(np.cross(u, v), out) > 0
    for off, fl in ((0.0, not right), (-1.2, right)):
        m.add("corrugated", (A + off * np.asarray(out)).reshape(-1, 3), Q[:, ::-1] if fl else Q, np.stack([S, T_], -1).reshape(-1, 2), obj=o, dens=0.01, smooth=60)


def shed(m, o="SM_Under24_LampShed"):
    """4.0 m wide and open in front, 3.4 m deep, 2.7 m high at its open side. The middle of the open side is at the origin, it goes back to +y here, Unreal's -y."""
    f = Front(m, o)
    W, D, H0, H1 = 2000.0, 3400.0, 2700.0, 2440.0
    z = lambda y: H0 - (H0 - H1) * y / D                             # noqa: E731
    for x in (-W + 60, W - 60):
        for y in (60, D / 2, D - 60):
            f.box("post", x - 58, x + 58, y - 58, y + 58, 0, z(y) - 160, 6, 0.8, ("-z",), (1, 1, 5))
    f.box("post", -58, 58, D - 118, D - 2, 0, z(D) - 160, 6, 0.7, ("-z",), (1, 1, 5))
    for y in (60, D / 2, D - 60):                                    # beams across, rafters on them
        f.box("post", -W, W, y - 52, y + 52, z(y) - 160, z(y) - 32, 6, 0.6, (), (6, 1, 1))
    tilt = rot((1, 0, 0), -math.degrees(math.atan2(H0 - H1, D)))
    for x in np.linspace(-W + 40, W - 40, 6):
        m.box("post", (0, 0, 0), (52, D + 190, 72), 4, tilt, at=V3(x, D / 2 - 20, (H0 + H1) / 2 - 22 - 20), obj=o, dens=0.45, n=(1, 6, 1))
    for y0 in (62, D / 2 + 58):                                      # braces at the open side and in the middle
        for s in (-1, 1):
            m.box("post", (0, 0, 0), (640, 62, 62), 4, rot((0, 1, 0), s * 45), at=V3(s * (W - 300), y0 - 2, z(y0) - 380), obj=o, dens=0.6)
    for x in (-W + 62, W - 62):
        for h in (420, 1340):
            f.box("post", x - 34, x + 34, 120, D - 120, h, h + 74, 4, 0.5, (), (1, 5, 1))
    for h in (420, 1340):
        f.box("post", -W + 120, W - 120, D - 74, D - 6, h, h + 74, 4, 0.5, (), (6, 1, 1))
    k = unit(V3(0, D + 260, -(H0 - H1) * (D + 260) / D))
    waves(m, o, (-W - 120, -150, H0 + 24), V3(1, 0, 0), k, 2 * W + 240, D + 330, np.cross([1.0, 0, 0], k), 1)
    waves(m, o, (-W + 8, D + 4, 0), V3(1, 0, 0), V3(0, 0, 1), 2 * W - 16, H1 - 60, V3(0, 1, 0), 2)
    waves(m, o, (-W - 4, 30, 0), V3(0, 1, 0), V3(0, 0, 1), D - 30, H1 - 40, V3(-1, 0, 0), 3)
    waves(m, o, (W + 4, 30, 0), V3(0, 1, 0), V3(0, 0, 1), D - 30, H1 - 40, V3(1, 0, 0), 4)


def paint_iron(A):
    x, z, t = tiler(A, 2280.0)
    n1, n2, n3 = t(700, 1), t(90, 2, 5), t(8, 3)
    down = t((44, 44, 1100), 4, 4, 0.6)
    phase = np.sin(x / PITCH * TAU)
    A.lay(np.ones(A.k), np.array([0.100, 0.102, 0.098], F) * (1 + 0.10 * n1 + 0.12 * n2 + 0.05 * n3)[:, None], 0.62, 0.0)     # zinc gone chalky
    old = n1 + 0.55 * n2 + 0.45 * down - 0.10 * phase
    A.lay(sm(-0.42, 0.0, old) * 0.55, np.array([0.072, 0.060, 0.049], F) * (1 + 0.2 * n3)[:, None], 0.76)                       # a brown breath over the zinc, before the rust itself
    rust = sm(-0.16, 0.14, old + 0.14 * n3)
    A.lay(rust * 0.95, np.array([0.050, 0.0325, 0.0235], F) * (1 + 0.40 * n3 + 0.35 * n2)[:, None], 0.88)                       # sixty years old: brown, no longer orange
    A.lay(rust * sm(0.02, 0.40, t(40, 6, 5, 0.6)) * 0.75, np.array([0.024, 0.0175, 0.0140], F) * (1 + 0.3 * n3)[:, None], 0.84)
    A.lay(rust * sm(0.30, 0.52, t(26, 9, 5, 0.62) + 0.3 * n3) * 0.55, (0.078, 0.043, 0.024), 0.92)                              # a little of it is fresh
    A.h += rust * (0.8 * n3 + 0.6 * n2)
    side, below = np.abs(np.mod(x + 19, PITCH * 2) - 38), np.mod(380 - z, 760)                                                  # what ran down from the nails
    A.lay(sm(9, 1, side + 5 * t(60, 8, 3)) * np.exp(-below / 210) * np.clip(0.6 + 0.8 * n1, 0, 1) * 0.7, (0.034, 0.0225, 0.0160), 0.82)
    seam = np.exp(-((np.mod(x + 30, 760) - 30) / 3.0) ** 2)                                                                    # each sheet laps over the next
    A.lay(seam * 0.85, (0.012, 0.010, 0.008), 0.8)
    A.h += 1.6 * sm(-6, 6, np.mod(x + 30, 760) - 30) * sm(120, 20, np.mod(x + 30, 760) - 30)
    r = np.hypot(np.mod(x + 19, PITCH * 2) - 38, np.mod(z + 380, 760) - 380)
    A.lay(sm(7.5, 6.5, r) * 0.9, (0.042, 0.027, 0.018), 0.7)
    A.h += 2.6 * sm(8, 4, r)
    A.lay(np.clip(0.30 + 0.6 * n1 + 0.4 * down, 0, 1) * 0.55, (0.024, 0.019, 0.013), 0.60)
    A.ao = np.clip(0.80 + 0.20 * phase, 0, 1).astype(F)


# ------------------------------------------------------------------ the tally board
HOOKX, HOOKZ = [-660.0 + 120.0 * i for i in range(12)], [1870.0 - 210.0 * r for r in range(5)]


def tally_board(m, o="SM_Under24_TallyBoard"):
    """1560 x 1120 on two posts, its middle 1450 above the floor. Every hook carries at y = -45 here, Unreal's +45, and at its height exactly."""
    f, r = Front(m, o), rng(60)
    z = 890.0
    for h in (188, 186, 190, 185, 187, 184):                         # six tarred boards
        f.box("tar", -780, 780, -18, 8, z + 1, z + h - 1, 3, 1.45, ("y",), (6, 1, 1))
        z += h
    for x in (-560, 560):
        f.box("post", x - 45, x + 45, 8, 98, -40, 2090, 5, 0.6, ("-z",), (1, 1, 6))
        m.box("post", (0, 0, 0), (60, 60, 900), 4, rot((1, 0, 0), -32), at=V3(x, 290, 390), obj=o, dens=0.5)
    f.box("tar", -812, 812, -34, 30, 2010, 2042, 5, 1.0, (), (6, 1, 1))
    for hz in HOOKZ:
        for hx in HOOKX:
            a = r.normal(0, 3.0)
            m.lathe("hook", [(0.01, 2.4), (7.5, 2.2), (8.5, 0.4), (8.5, 0)], 12, rot((1, 0, 0), 90), V3(hx, -18, hz + 9), obj=o, dens=2.0)
            P = np.array([[0, -18, 9], [0, -27, 8.6], [0, -36, 2.6], [0, -45, -2.1], [0, -54, 1.0], [0, -58, 8.5], [a * 0.3, -57, 13]], float)
            m.tube("hook", spline(P, 14) + V3(hx, 0, hz), np.concatenate([np.full(11, 2.1), [2.0, 1.8, 1.3]]), 8, obj=o, dens=2.0)


def tally(m, o="SM_Under24_Tally"):
    """A disc of brass, 38 mm; it hangs by the upper edge of its hole, and that is its origin."""
    a = np.linspace(0, TAU, 49)[:-1]
    out = np.stack([19 * np.cos(a), 19 * np.sin(a) - 16.6], 1)
    b = np.linspace(0, TAU, 21)[:-1]
    hole = np.stack([2.6 * np.cos(-b), 2.6 * np.sin(-b) - 2.6], 1)
    m.slab("disc", out, [hole], 2.0, 0.35, lambda q, h: np.column_stack([q[:, 0], -h, q[:, 1]]), step=2.2, obj=o, dens=8.0)


# ------------------------------------------------------------------ the slate
def slate(m, o="SM_Under24_Slate"):
    """1000 x 600 with its frame; the slate's face lies at y = -4 here, Unreal's +4. Two loops of wire at its top, for two nails in the wall."""
    f = Front(m, o)
    f.plane("slate", -462, 462, -262, 262, -4, 1.9)
    for a, b, c, d in ((-500, 500, 256, 300), (-500, 500, -300, -256)):
        f.box("frame", a, b, -12, 11, c, d, 4, 1.4, (), (4, 1, 1))
    for a, b in ((-500, -456), (456, 500)):
        f.box("frame", a, b, -12, 11, -256, 256, 4, 1.4)
    f.plane("frame", -456, 456, -256, 256, 9, 0.2, back=True)
    for x in (-330, 330):
        q = np.linspace(-0.2 * math.pi, 1.2 * math.pi, 16)
        m.tube("iron", np.stack([x + 13 * np.cos(q), 0 * q + 3, 306 + 15 * np.sin(q) + 4], 1), 1.6, 6, obj=o, dens=1.4)
        m.tube("iron", [[x, 12, 327], [x, -16, 324]], 2.6, 8, obj=o, dens=1.4)
        m.lathe("iron", [(0.01, 1.6), (5.4, 1.2), (5.8, 0)], 10, rot((1, 0, 0), 90), V3(x, -15, 324), obj=o, dens=1.4)
    f.box("frame", -470, 470, -34, -12, -304, -292, 3, 1.0)          # a ledge for the chalk
    m.tube("chalk", [[118, -24, -286], [171, -22, -286.5]], 5.2, 10, obj=o, dens=1.6)


# ------------------------------------------------------------------ the shelf
GAPS = {(0, 2), (0, 7), (1, 0), (1, 5), (1, 6)}                      # shelf from the top, place from the left: the five that never came back


def lamp_mesh():
    """A miner's safety lamp: oil vessel, glass in four pillars, gauze under a bonnet, a hook to carry it by. 262 mm without the hook."""
    L, o = G.Mesh(), "_lib"
    k = dict(obj=o, dens=1.5)
    L.lathe("vessel", [(0.01, 0), (41, 0), (43, 3), (43, 44), (40, 49), (44, 52), (45, 58), (45, 66), (39, 69), (30, 70)], 26, **k)
    L.lathe("glas", [(29, 69), (31.5, 76), (31.5, 124), (29, 131)], 24, **k)
    for i in range(5):
        a = i * TAU / 5 + 0.3
        L.tube("vessel", [[40 * math.cos(a), 40 * math.sin(a), 66], [40 * math.cos(a), 40 * math.sin(a), 134]], 2.6, 7, **k)
    L.lathe("vessel", [(30, 130), (44, 131), (45, 136), (45, 142), (40, 146)], 26, **k)
    L.lathe("bonnet", [(40, 145), (37, 150), (35.5, 236), (38, 240), (38, 245), (30, 252), (12, 260), (0.01, 262)], 26, **k)
    for i in range(6):
        a = i * TAU / 6
        L.box("slot", (0, 0, 0), (11, 2, 4), 0.6, rot((0, 0, 1), math.degrees(a) + 90), at=V3(35.4 * math.cos(a), 35.4 * math.sin(a), 163), obj=o, dens=1.5)
    L.tube("bonnet", [[0, 0, 258], [0, 0, 272]], 3.6, 9, **k)
    q = np.linspace(-0.5 * math.pi, 1.15 * math.pi, 18)
    L.tube("bonnet", np.stack([0 * q, 21 * np.cos(q), 293 + 21 * np.sin(q)], 1), np.linspace(3.2, 1.8, 18), 7, **k)
    L.seat = V3(0, 0, 0)
    for i in L.isl:                                                  # it stands apart while it is painted
        i["P"] = i["P"] + V3(5000, 0, 700)
        i["L"] = i["P"].copy()
    L.seat = V3(5000, 0, 700)
    return L


def lamp_shelf(m, o="SM_Under24_LampShelf"):
    """2400 long, two boards; its back is at y = 0, it reaches 260 towards whoever stands before it (-y here)."""
    f, r = Front(m, o), rng(5)
    for z in (1080.0, 1560.0):
        f.box("board", -1200, 1200, -250, 0, z - 30, z, 5, 1.0, (), (6, 1, 1))
        f.box("board", -1200, 1200, -262, -248, z - 34, z + 12, 3, 1.0, (), (6, 1, 1))
        f.box("board", -1200, 1200, -22, 0, z, z + 74, 3, 0.7, ("y",), (6, 1, 1))
        for x in (-1080, -360, 360, 1080):
            m.box("board", (0, 0, 0), (34, 300, 34), 3, rot((1, 0, 0), 45), at=V3(x, -118, z - 142), obj=o, dens=0.7)
    for x in (-1080, -360, 360, 1080):
        f.box("board", x - 34, x + 34, -30, 0, 0, 1660, 4, 0.7, ("y",), (1, 1, 5))
    L = lamp_mesh()
    m += L
    for s, z in enumerate((1560.0, 1080.0)):
        for i in range(10):
            if (s, i) not in GAPS:
                M = rot((0, 0, 1), r.uniform(0, 360)) @ rot((1, 0, 0), r.normal(0, 0.5))
                m.copies(L, M, (-1080 + 240 * i + r.normal(0, 4), -128 + r.normal(0, 5), z), obj=o)


def paint_lamps(A):
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 42, 2, 5), fbm(p, 6, 3, 3)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.021), 0.6)
    board, slate_, shelf = A.of("SM_Under24_TallyBoard"), A.of("SM_Under24_Slate"), A.of("SM_Under24_LampShelf")
    oak(A, q("post"), (0.058, 0.042, 0.027), 31, tide=600.0, gloss=0.60)
    oak(A, q("board"), (0.066, 0.046, 0.028), 32, tide=600.0, gloss=0.58)
    oak(A, q("frame"), (0.078, 0.054, 0.032), 33, coat=(0.050, 0.030, 0.017), worn=0.8, tide=0, gloss=0.56)
    # tarred boards, white numbers a sign painter's boy did, chalky by now
    t = q("tar")
    oak(A, t, (0.026, 0.021, 0.016), 34, coat=(0.0125, 0.0115, 0.0105), worn=0.50, tide=0, gloss=0.66)
    f = t & board & (A.n[:, 1] < -0.6) & (y < -10)
    px, W, H = 2.6, 1560.0, 1120.0
    im = np.zeros((int(H * px), int(W * px)), F)
    r = rng(8)
    for k in range(60):
        hx, hz = HOOKX[k % 12], HOOKZ[k // 12]
        words(im, px, str(k + 1), hx + W / 2 + r.normal(0, 1.2), 2010 - (hz - 79) + r.normal(0, 1.0), 42 * (1 + r.normal(0, 0.03)), OLD, bold=0.8)
    words(im, px, "LOW BANK PIT", W / 2, 2010 - 1922, 74, OLD, gap=15, bold=1.4)
    k = np.where(f)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, px, x[k] + W / 2, 2010 - z[k])
    hold = sm(0.60, 0.44, 0.62 * fbm(p, 60, 36, 6, 0.65) + 0.25 * fbm(p, 7, 37, 3) + 0.16)
    A.lay(w * hold * 0.92, np.array([0.420, 0.400, 0.340], F) * (1 + 0.12 * n2)[:, None], 0.70)
    A.h += w * hold * 0.20
    for hz in HOOKZ:                                                 # sixty years of discs have rubbed a pale half-moon under every hook
        for hx in HOOKX:
            k = np.where(f & (np.abs(x - hx) < 24) & (np.abs(z - hz + 20) < 26))[0]
            if len(k):
                w = np.zeros(A.k, F)
                d = np.hypot(x[k] - hx, z[k] - hz + 19)
                w[k] = np.exp(-((d - 18) / 1.8) ** 2) * (z[k] < hz - 14) * 0.5
                A.lay(w, (0.075, 0.066, 0.052), 0.6)
    A.lay(f * np.clip(0.20 + 0.5 * n1 + 0.4 * n2, 0, 1) * 0.40, MUD * 0.8, 0.60)
    # brass
    h = q("hook", "disc", "vessel")
    A.lay(h * 1.0, np.array([0.185, 0.125, 0.048], F) * (1 + 0.25 * n2 + 0.10 * n3)[:, None], 0.44, 0.8)
    A.lay(h * sm(-0.15, 0.35, n2 + 0.4 * n1) * 0.75, (0.048, 0.040, 0.023), 0.62, 0.4)
    A.lay(h * sm(0.10, 0.5, fbm(p, 15, 38, 4)) * 0.45, (0.040, 0.058, 0.040), 0.75, 0.1)
    d = q("disc")
    if d.any():
        im = np.zeros((int(40 * 16), int(40 * 16)), F)
        words(im, 16, "L. B. P.", 20, 23.5, 7.4, OLD, bold=0.12)
        s = d * read(im, 16, np.where(y > 0, -x, x) + 20, 20 - (z + 16.6))
        ring = d * np.exp(-((np.hypot(x, z + 16.6) - 16.6) / 0.28) ** 2)
        A.h -= 0.28 * s + 0.20 * ring
        A.lay(np.maximum(s, 0.7 * ring) * 0.7, (0.030, 0.022, 0.012), 0.6, 0.4)
        A.lay(d * sm(0.3, 0.75, A.n[:, 1] ** 2) * np.clip(0.30 + 0.8 * n3, 0, 1) * 0.35, (0.300, 0.215, 0.095), 0.36, 0.9)
    metals(A, 0, n1, n2, n3)
    b = q("bonnet", "slot")
    A.lay(b * 1.0, np.array([0.030, 0.028, 0.026], F) * (1 + 0.25 * n2)[:, None], 0.52, 0.35)
    A.lay(b * sm(-0.05, 0.3, n2 + 0.3 * n1 + 0.25 * n3) * 0.85, np.array([0.086, 0.040, 0.020], F) * (1 + 0.4 * n3)[:, None], 0.76, 0.05)
    A.h += b * 0.25 * n3
    A.lay(q("slot") * 0.9, (0.005, 0.004, 0.004), 0.8, 0.0)
    g = q("glas")
    A.lay(g * 1.0, (0.030, 0.034, 0.028), 0.30)
    A.lay(g * np.clip(0.40 + 0.7 * n2 + 0.4 * n3, 0, 1) * 0.75, (0.075, 0.064, 0.046), 0.70)
    lib = q("vessel", "glas", "bonnet") & (x > 4000)
    A.lay(lib * sm(0.4, 0.95, A.n[:, 2]) * 0.7, MUD * 1.4, 0.7, 0.0)
    A.lay(lib * np.clip(0.18 + 0.5 * n2, 0, 1) * 0.5, MUD * 1.2, 0.65, 0.1)
    # on the shelf: a number for every place, a ring where the lamp has always stood
    k = np.where(shelf & q("board") & (y < -255))[0]
    im = np.zeros((int(60 * 4), int(2400 * 4)), F)
    for i in range(20):
        words(im, 4, str(i + 1), 120 + 240 * (i % 10), 14 if i < 10 else 44, 26, OLD, bold=0.6)
    w = np.zeros(A.k, F)
    up = z[k] > 1300
    w[k] = read(im, 4, x[k] + 1200, np.where(up, 5 + 1549 - z[k], 35 + 1069 - z[k]))
    A.lay(w * sm(0.62, 0.46, 0.6 * fbm(p, 50, 39, 5) + 0.3) * 0.85, (0.330, 0.310, 0.250), 0.75)
    top = shelf & q("board") & (A.n[:, 2] > 0.8) & (y > -246)
    u = np.mod(x + 1200, 240) - 120
    A.lay(top * np.exp(-((np.hypot(u, y + 128) - 43) / 2.2) ** 2) * 0.7, (0.012, 0.010, 0.008), 0.6)
    A.lay(top * sm(42, 38, np.hypot(u, y + 128)) * 0.35, (0.040, 0.030, 0.020), 0.5)
    # slate: grey-black, scratched, and over it the cloud that a wet sleeve leaves of a thousand names
    s = q("slate")
    A.lay(s * 1.0, np.array([0.024, 0.026, 0.029], F) * (1 + 0.12 * n1 + 0.14 * n2)[:, None], 0.62 + 0.05 * n2)
    A.h += s * (0.10 * n3 + 0.25 * fbm(p * V3(0.3, 1, 1).astype(F), 60, 41, 4))
    a = math.radians(24)
    wipe = fbm(np.stack([(x * math.cos(a) + z * math.sin(a)) / 7, 0 * x, -x * math.sin(a) + z * math.cos(a)], 1), 34, 42, 5, 0.6)
    a = math.radians(-38)
    wipe2 = fbm(np.stack([(x * math.cos(a) + z * math.sin(a)) / 6, 0 * x, -x * math.sin(a) + z * math.cos(a) + 900], 1), 40, 43, 5, 0.6)
    A.lay(s * np.clip(0.24 + 0.55 * wipe + 0.45 * wipe2 + 0.30 * n1, 0, 1) * 0.40, (0.150, 0.150, 0.142), 0.80)
    im = np.zeros((int(524 * 3), int(924 * 3)), F)                   # strokes that were words once
    r = rng(17)
    for row in range(7):
        c = 40.0
        while c < 860:
            for _ in range(int(r.integers(2, 8))):
                P = np.cumsum(np.concatenate([[[c, 60 + 66 * row]], r.normal(0, 9, (5, 2)) * [0.9, 1.5]]), 0)
                cv2.polylines(im, [(spline(P, 14) * 48).astype(np.int32)], False, float(r.uniform(0.25, 0.8)), 6, cv2.LINE_AA, 4)
                c += r.uniform(12, 24)
            c += r.uniform(20, 60)
    im = cv2.GaussianBlur(im, (0, 0), 4.5)
    w = np.zeros(A.k, F)
    k = np.where(s)[0]
    w[k] = read(im, 3, x[k] + 462, 262 - z[k])
    A.lay(w * np.clip(0.35 + 0.9 * fbm(p, 120, 44, 4), 0, 1) * 0.34, (0.200, 0.200, 0.188), 0.85)
    e = np.minimum(462 - np.abs(x), 262 - np.abs(z))
    A.lay(s * sm(40, 0, e + 14 * n2) * 0.5, (0.120, 0.114, 0.100), 0.85)
    sc = A.lines(5, 500, (8, 90), 1.0, 0.3)
    A.lay(s * sc * 0.35, (0.110, 0.114, 0.118), 0.7)
    A.lay(q("chalk") * 1.0, np.array([0.420, 0.410, 0.370], F) * (1 + 0.1 * n3)[:, None], 0.92)
    A.r = np.maximum(A.r, 0.34)


GROUPS = {"Zinc": (tile_mesh(2280.0), paint_iron, 2048, 2048, 0, 2280.0),
          "Lamps": (lambda m: (tally_board(m), tally(m), slate(m), lamp_shelf(m), shed(m)), paint_lamps, 4096, 2048, 90.0, 2600)}
