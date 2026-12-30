"""THE DROP - mission 3.7: the small telly from Mr Okafor's shop, a portable set of fourteen inches. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

Its front looks along +x, it stands on z = 0, the origin is the middle of its foot. The glass is the slot Screen, measured from corner to corner (0 to 1), so that any picture can run on it."""
import math

import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, spline
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Story37_Telly"
SLOTS = {"screen": "Screen"}
FRONT = 150.0                                                        # x of its front
W, Z0, Z1 = 372.0, 9.0, 347.0
SCR = (0.0, 212.0, 284.0, 214.0)                                     # the opening for the glass: middle (y, z), width, height
DOOR = (118.0, 58.0, 96.0, 40.0)                                     # the flap over the small knobs


def rounded(w, h, r, step=9.0, sides=None):
    """A rectangle with round corners, against the clock, points about as far from each other as step, or so many to a side."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        a = np.radians(np.linspace(a0, a0 + 90, 7))
        out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
    q = []
    for i in range(4):
        a, b = out[i], out[(i + 1) % 4]
        q.append(a)
        n = sides or max(1, int(np.linalg.norm(b[0] - a[-1]) / step))
        q.append(a[-1] + (b[0] - a[-1]) * (np.arange(1, n) / n)[:, None])
    return np.concatenate(q)


def hoops(m, part, stations, dens, flip=False):
    """A skin through rounded rectangles that stand one behind the other: x, middle z, width, height, corner."""
    rows = []
    for x, zc, w, h, r in stations:
        n = []
        for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
            a = np.radians(np.linspace(a0, a0 + 90, 7))
            n.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
        q = []
        for i in range(4):
            a, b = n[i], n[(i + 1) % 4]
            q += [a, a[-1] + (b[0] - a[-1]) * (np.arange(1, 8) / 8)[:, None]]
        q = np.concatenate(q)
        q = np.concatenate([q, q[:1]])
        rows.append(np.column_stack([np.full(len(q), x), q[:, 0], q[:, 1] + zc]))
    P = np.stack(rows)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[len(P) // 3], axis=0), axis=1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    m.grid(part, P, np.stack([np.broadcast_to(t[:, None], P.shape[:2]), np.broadcast_to(s[None], P.shape[:2])], -1), P, flip=flip, dens=dens, smooth=50, obj=O)


def slots():
    """Where one hears it: twelve slots beside the badge."""
    return [(-104.0, 34.0 + 6.2 * i, 124.0 if i < 9 else 124.0 - 14 * (i - 8), 3.0) for i in range(9)]


def telly(m):
    k = dict(obj=O)
    holes = [rounded(SCR[2], SCR[3], 17.0)[::-1] + SCR[:2]]
    for y, z, w, h in slots():
        holes.append(rounded(w, h, 1.45, 20.0)[::-1] + [y, z])
    big = lambda q: np.where((np.abs(q[:, 0]) > 170) | (q[:, 1] > 60 + 45) | (q[:, 1] < 14), 5.0, 0.7)                                  # noqa: E731
    zc = (Z0 + Z1) / 2
    pinch = lambda p, h: np.column_stack([FRONT - 8 + h - 7.0 * (np.clip(np.abs(p[:, 0]) - 120, 0, None) / 66) ** 2 - 5.0 * np.clip((p[:, 1] - 290) / 57, 0, 1) ** 2, p])      # noqa: E731
    m.slab("front", rounded(W, Z1 - Z0, 13.0) + [0, zc], holes, 16.0, big, pinch, step=15, dens=1.7, dens_back=0.05, **k)
    m.box("dark", (FRONT - 20, -104, 59), (4, 136, 62), 0.5, dens=0.5, skip=("-x",), **k)                                               # behind the slots
    rim = rounded(SCR[2] - 6, SCR[3] - 6, 15.0, sides=8) + SCR[:2]                                                                               # the black funnel round the glass
    rim2 = rounded(SCR[2] - 16, SCR[3] - 16, 20.0, sides=8) + SCR[:2]
    a, b = (np.concatenate([q, q[:1]]) for q in (rim, rim2))
    P = np.stack([np.column_stack([np.full(len(a), FRONT - 6.0), a]), np.column_stack([np.full(len(b), FRONT - 17.0), b])], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    m.grid("funnel", P, np.stack([np.repeat(s[:, None], 2, 1), np.broadcast_to([0, 13.0], (len(s), 2))], -1), P, flip=False, dens=1.2, smooth=50, **k)
    u, v = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(-1, 1, 25), indexing="ij")                                                   # the glass: a piece of a ball
    w, h = SCR[2] / 2 - 6, SCR[3] / 2 - 6
    m.grid("screen", np.stack([FRONT - 9.0 - 6.5 * u ** 2 - 4.5 * v ** 2, SCR[0] + u * w, SCR[1] + v * h], -1), np.stack([(u + 1) / 2, (v + 1) / 2], -1), None, flip=False, dens=0.02, smooth=80, **k)
    # its back: the plastic shell, wide as the front, then drawn in towards the neck of the tube
    hoops(m, "shell", [(FRONT - 12, zc, W - 9, Z1 - Z0 - 9, 15), (90, zc, W - 9, Z1 - Z0 - 9, 15), (88, zc, W - 13, Z1 - Z0 - 13, 14), (40, zc, W - 16, Z1 - Z0 - 15, 16), (-20, zc - 3, W - 26, Z1 - Z0 - 22, 22), (-60, zc - 10, W - 60, Z1 - Z0 - 40, 30),
                       (-105, zc - 24, W - 118, Z1 - Z0 - 90, 34), (-150, zc - 34, 206, 200, 34), (-172, zc - 36, 180, 172, 34), (-178, zc - 36, 160, 152, 30)], 1.0, flip=False)
    m.box("shell", (-177.0, 0, zc - 36), (3, 158, 150), 1.4, dens=0.5, skip=("x",), **k)
    m.box("shell", (-20, 0, 14), (200, 300, 14), 4.0, dens=0.4, n=(3, 4, 1), **k)
    for x in (112, -100):
        for y in (-140, 140):
            m.lathe("rubber", [(0.01, 0.0), (9.5, 0.0), (11, 1.6), (11, 12)], 20, at=V3(x, y, 0), dens=0.5, **k)
    # a handle that folds down into the top
    m.box("shell", (46, 0, 338.5), (34, 214, 8), 3.0, seg=2, dens=1.0, n=(1, 5, 1), **k)
    m.box("grip", (46, 0, 344.5), (24, 186, 9), 4.0, seg=3, dens=1.5, n=(1, 6, 1), **k)
    for y in (-99, 99):
        m.box("grip", (46, y, 343.5), (22, 15, 11), 3.5, seg=2, dens=1.4, **k)
    # the flap, its little knobs' edge, the switch, two keys, the eye for the remote control, a hole for headphones
    y, z, w, h = DOOR
    m.box("door", (FRONT + 0.6 - 2.0, y, z), (5.0, w, h), 1.6, seg=2, dens=1.9, n=(1, 4, 2), **k)
    m.box("door", (FRONT + 2.0, y, z - 15.0), (3.0, 30, 4.0), 1.0, dens=1.8, **k)
    m.box("knob", (FRONT + 0.5, -10, 40), (9, 27, 15), 2.0, seg=2, dens=2.0, **k)
    for j, yy in enumerate((22, 40)):
        m.box("knob", (FRONT + 0.0, yy, 39), (7, 13, 9), 1.6, seg=2, dens=2.0, **k)
    m.lathe("red", [(2.4, -3), (2.4, 0.8), (1.6, 1.6), (0.01, 1.9)], 14, rot((0, 1, 0), 90), V3(FRONT, 13.0, 27.0), dens=2.0, **k)
    m.lathe("eye", [(5.6, -3), (5.6, 0.2), (4.9, 0.7), (0.01, 1.2)], 20, rot((0, 1, 0), 90) @ np.diag([1.0, 1.0, 1.0]), V3(FRONT, 62.0, 26.0), dens=2.0, **k)
    m.box("badge", (FRONT + 0.2, 0, 88.5), (1.8, 58, 10), 0.6, dens=3.0, **k)
    # the aerial: six tubes one in the other, out of a joint on the back of the top
    b0 = V3(-52, 118, 322)
    m.box("shell", b0 + V3(0, 0, -4), (34, 28, 14), 4.0, seg=2, dens=0.9, **k)
    m.lathe("black", [(9.5, -4), (9.5, 5), (8, 7.5), (0.01, 8)], 22, at=b0 + V3(0, 0, 4), dens=1.0, **k)
    d = V3(-0.13, 0.50, 0.86)
    d = d / np.linalg.norm(d)
    p = b0 + V3(0, 0, 12)
    m.box("black", p, (11, 11, 15), 3.0, seg=2, M=rot((1, 0, 0), -30), dens=1.0, **k)
    bend = 0.0
    for i, (r, L) in enumerate(((3.7, 118), (3.1, 104), (2.6, 102), (2.05, 98), (1.55, 96), (1.1, 88))):
        if i == 4:
            bend = 8.0                                               # somebody has sat on it
        e = rot((1, 0, 0), bend) @ d
        m.tube("chrome", [p, p + e * (L - 5), p + e * (L - 1.5), p + e * L], [r, r, r * 0.97, r * 0.86], 14, dens=1.0, **k)
        p = p + e * (L - 0.5)
    m.lathe("chrome", [(0.01, -1), (1.9, 0), (2.5, 2.2), (1.9, 4.4), (0.01, 5)], 14, rot((1, 0, 0), -30), p, dens=1.2, **k)
    # the lead: out of the back, down, and round behind it
    q = spline(np.array([[-176, -52, 82], [-192, -53, 80], [-204, -56, 50], [-203, -62, 12], [-196, -40, 4.0], [-192, 20, 3.4], [-200, 74, 3.4], [-222, 104, 3.4]], float), 70)
    m.tube("lead", q, 3.2, 10, dens=0.6, **k)
    m.lathe("black", [(8, 0), (7.4, 6), (5.2, 14), (3.4, 20)], 18, rot((0, 1, 0), -90), V3(-176, -52, 82), dens=0.8, **k)
    sticker(m)


PRICE = (52.0, 34.0)


def sticker(m):
    """The price, on a gummed label that has gone up at one corner."""
    w, h = PRICE
    u, v = np.meshgrid(np.linspace(-w / 2, w / 2, 27), np.linspace(-h / 2, h / 2, 19), indexing="ij")
    d = np.clip((u + v) / 1.414 - 19.0, 0, None)
    x = 0.25 + d ** 2 / 11.0
    a = math.radians(-5.0)
    c = (36.0, 66.0)
    # no: it covers neither badge nor knobs; it sits on the shoulder of the front, at the reader's left under the glass
    P = np.stack([FRONT + x, c[0] + math.cos(a) * u - math.sin(a) * v, c[1] + math.sin(a) * u + math.cos(a) * v], -1)
    m.grid("price", P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), flip=False, dens=3.2, smooth=70, obj=O)
    m.grid("priceback", P + [-0.12, 0, 0], np.stack([-u, v], -1), None, flip=True, dens=0.4, smooth=70, obj=O)


def paint(A):
    A.ao = A.rays(40, 40.0, bias=1.0)
    p, l, q, n = A.p, A.l, A.on, A.n
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 140, 1, 4), fbm(p, 26, 2, 5), fbm(p, 2.2, 3, 4)
    body, fr = q("front", "shell", "door", "knob", "grip"), q("front", "door")
    A.lay(np.ones(A.k), (0.022, 0.022, 0.023), 0.62)
    # grey plastic gone yellow: more where the shop window's sun has stood on it, less behind and below
    sun = np.clip(0.55 + 0.45 * n[:, 0] + 0.35 * n[:, 2] + 0.35 * n1 + 0.15 * n2 + 0.20 * sm(60, 300, z), 0, 1) * sm(-190, 60, x)
    grey, yellow = np.array([0.255, 0.250, 0.232], F), np.array([0.385, 0.305, 0.165], F)
    A.lay(body * 1.0, (grey + (yellow - grey) * sun[:, None]) * (1 + 0.03 * n2 + 0.02 * n3)[:, None], 0.56 + 0.04 * n2)
    A.h += body * (0.030 * n3 + 0.022 * fbm(p, 0.9, 5, 2))                                                                              # moulded grain
    A.lay(q("knob") * 1.0, np.array([0.175, 0.168, 0.150], F) * (1 + 0.05 * n2)[:, None], 0.55)
    A.lay(q("funnel", "dark") * 1.0, (0.016, 0.016, 0.017), 0.60)
    A.lay(q("red") * 1.0, (0.55, 0.020, 0.012), 0.35)
    A.lay(q("eye") * 1.0, (0.045, 0.006, 0.006), 0.22)
    A.lay(q("chrome") * 1.0, np.array([0.500, 0.495, 0.480], F) * (1 + 0.05 * n2)[:, None], 0.24 + 0.08 * n2, 0.95)
    A.lay(q("chrome") * sm(0.12, 0.45, n2 + 0.5 * n3) * 0.75, (0.200, 0.150, 0.100), 0.75, 0.2)
    A.lay(q("badge") * 1.0, (0.400, 0.390, 0.360), 0.36, 0.6)
    im = np.zeros((100, 580), F)
    words(im, 10, "OSTREY  14", 29, 7.0, 6.6, FIRA % "SemiBold", "ms", gap=0.7)
    k = np.where(q("badge") & (n[:, 0] > 0.7))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, y[k] + 29, 93.5 - z[k])
    A.lay(w * 0.95, (0.030, 0.030, 0.034), 0.5, 0.0)
    # small print beside the knobs
    im = np.zeros((900, 3720), F)
    words(im, 10, "ON / OFF", 176, 58.4 + 11.5, 3.6, FIRA % "Regular", "ms")
    words(im, 10, "PROGRAMME", 217, 58.4 + 11.5, 3.4, FIRA % "Regular", "ms")
    words(im, 10, "-", 208, 58.4 + 17.5, 5, FIRA % "Regular", "ms")
    words(im, 10, "+", 226, 58.4 + 17.5, 5, FIRA % "Regular", "ms")
    k = np.where(q("front") & (n[:, 0] > 0.8) & (z < 100))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, y[k] + 186, 98.4 - z[k])
    A.lay(w * np.clip(0.8 + n2, 0, 1) * 0.85, (0.060, 0.058, 0.055), 0.55)
    im = np.zeros((400, 960), F)
    words(im, 10, "PUSH", 48, 12, 4.0, FIRA % "Regular", "ms", gap=0.3)
    k = np.where(q("door") & (n[:, 0] > 0.8))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, y[k] - DOOR[0] + 48, DOOR[1] + 20 - z[k])
    A.lay(w * 0.8, (0.075, 0.072, 0.066), 0.55)
    # vents on the back of the top, on the slope and on the sides: slots with the dust of years in them
    vent = np.zeros(A.k, F)
    shell = q("shell")
    up = n[:, 2] > 0.35
    pitch = np.abs(np.mod(y + 5.5, 11.0) - 5.5)
    vent = np.maximum(vent, shell * up * sm(2.3, 1.7, pitch) * (np.abs(y) < 128) * np.maximum(sm(-96, -94, x) * sm(-32, -34, x), sm(-12, -10, x) * sm(20, 18, x)) * ((np.abs(y - 118) > 24) | (x > -20) | (x < -75)))
    pz = np.abs(np.mod(z + 5.0, 10.0) - 5.0)
    vent = np.maximum(vent, shell * (np.abs(n[:, 1]) > 0.6) * sm(2.2, 1.6, pz) * sm(-70, -68, x) * sm(12, 10, x) * (z > 190) * (z < 300))
    print("slots on top: %d, on the sides: %d texels" % ((vent * up > 0.5).sum(), (vent * ~up > 0.5).sum()), flush=True)
    A.h -= vent * 1.8
    A.lay(vent * 1.0, (0.010, 0.010, 0.010), 0.8)
    fluff = np.clip(0.45 + 0.9 * n2 + 0.7 * n3, 0, 1)
    A.lay(vent * fluff * 0.85, np.array([0.150, 0.136, 0.115], F) * (1 + 0.3 * n3)[:, None], 0.96)
    round_v = np.clip(A.blur(vent, 7) * 2.2, 0, 1) * (1 - vent)
    A.lay(shell * round_v * np.clip(0.45 + n2 + 0.5 * n3, 0, 1) * 0.65, (0.165, 0.148, 0.120), 0.92)
    # dust on whatever faces up; hands have been at the handle
    top = body * sm(0.45, 0.95, n[:, 2])
    A.lay(top * np.clip(0.60 + 0.5 * n1 + 0.5 * n2 + 0.4 * n3, 0, 1) * (1 - 0.75 * sm(24, 10, np.abs(x - 46)) * (np.abs(y) < 90)) * 0.55, (0.205, 0.188, 0.158), 0.92)
    # scuffs: a bright edge here and there, long scratches, one corner that has met a step
    round_ = 1 - np.max(np.abs(n), axis=1)
    edge = sm(0.04, 0.22, round_)
    A.lay(body * edge * sm(0.02, 0.28, n2 + 0.5 * n1 + 0.4 * n3) * 0.55, (0.420, 0.385, 0.300), 0.70)
    hit = np.exp(-(np.linalg.norm(p - V3(FRONT - 4, 183, 344), axis=1) / 15) ** 2) + 0.8 * np.exp(-(np.linalg.norm(p - V3(FRONT - 4, -184, 12), axis=1) / 11) ** 2)
    k = body * sm(0.35, 0.55, hit + 0.35 * n2 + 0.25 * n3)
    A.lay(k * 0.9, (0.330, 0.310, 0.255), 0.78)
    A.h -= k * (0.5 + 0.5 * n3)
    s1, s2 = A.lines(5, 260, (6, 90), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(6, 90, (10, 60), 2.0, 0.4)
    A.lay(body * s1 * np.clip(0.55 + n1 + n2, 0, 1) * 0.55, (0.430, 0.395, 0.310), 0.72)
    A.lay(body * s2 * np.clip(0.3 + n1, 0, 1) * 0.55, (0.060, 0.055, 0.048), 0.7)
    A.h -= body * (0.03 * s1 + 0.05 * s2)
    # grime where fingers go, in the corners, in the gaps
    near = np.exp(-(((y - 14) / 52) ** 2 + ((z - 36) / 22) ** 2)) + np.exp(-(((y - 118) / 56) ** 2 + ((z - 42) / 20) ** 2))
    A.lay(fr * near * np.clip(0.25 + n2 + 0.4 * n3, 0, 1) * 0.55, (0.120, 0.100, 0.072), 0.62)
    A.lay((body | q("badge")) * sm(0.80, 0.35, A.ao + 0.12 * n2) * 0.85, (0.052, 0.046, 0.036), 0.86, 0.0)
    y0, z0, w0, h0 = DOOR
    gap = np.maximum(np.abs(y - y0) - w0 / 2, np.abs(z - z0) - h0 / 2)
    A.lay(q("front") * (n[:, 0] > 0.6) * np.exp(-((gap - 0.8) / 0.9) ** 2) * 0.9, (0.025, 0.022, 0.018), 0.85)
    dribble = np.exp(-((y - 162 - 3 * n1) / 2.4) ** 2) * sm(70, 110, z) * sm(330, 300, z)                                               # something ran down it once
    A.lay(q("front") * (n[:, 0] > 0.6) * dribble * np.clip(0.5 + n2, 0, 1) * 0.45, (0.190, 0.135, 0.070), 0.66)
    A.lay(q("funnel") * sm(0.2, 0.9, np.clip(-n[:, 2] * -1, 0, 1)) * np.clip(0.4 + n2 + 0.5 * n3, 0, 1) * 0.5, (0.120, 0.108, 0.088), 0.95)
    A.lay(q("lead", "black", "rubber") * np.clip(0.2 + n2 + 0.3 * n3, 0, 1) * 0.5, (0.085, 0.077, 0.063), 0.9)
    # the price
    t = q("price")
    A.lay(t * 1.0, np.array([0.660, 0.250, 0.020], F) * (1 + 0.04 * n2)[:, None], 0.68)
    im = np.zeros((int(PRICE[1] * 14), int(PRICE[0] * 14)), F)
    pencil(im, 14, "25", 17, 20.0, 14.5, 41, 1.9, 1.0, gap=0.12, fours=0.0)
    pencil(im, 14, "WORKS", 12, 30.5, 6.4, 43, 1.0, 1.0, gap=0.16, fours=0.0)
    for a in ([(12.2, 8.4), (10.4, 6.8), (8.4, 7.6), (7.9, 10.6), (8.5, 14.0), (8.0, 17.6), (6.2, 19.6)], [(6.0, 19.7), (9.0, 19.2), (12.6, 19.9)], [(6.2, 13.2), (11.4, 12.9)]):      # the sign of the pound
        import cv2
        c = spline(np.array(a, float), 24) if len(a) > 3 else np.array(a, float)
        cv2.polylines(im, [(c * 14 * 16).astype(np.int32)], False, 1.0, int(1.9 * 14), cv2.LINE_AA, 4)
    k = np.where(t)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 14, l[k, 0] + PRICE[0] / 2, PRICE[1] / 2 - l[k, 1])
    A.lay(w * 0.95, (0.014, 0.014, 0.018), 0.55)
    A.lay(t * sm(0.05, 0.5, n2 + 0.5 * n3) * 0.35, (0.42, 0.20, 0.06), 0.75)
    A.lay(q("priceback") * 1.0, (0.50, 0.47, 0.40), 0.8)
    A.r = np.clip(A.r, 0.18, 1)


GROUPS = {"Telly": (telly, paint, 2048, 2048, 40.0, 420)}
