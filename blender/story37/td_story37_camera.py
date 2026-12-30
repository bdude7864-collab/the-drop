"""THE DROP - mission 3.7: Hana Lee's news camera on its tripod, ten years on the road. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

The lens looks along +x, 1450 above the ground; the origin lies on the ground under the head. The glass of the lamp on the handle is the slot Lamp."""
import math

import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, spline, unit
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Story37_Camera"
SLOTS = {"lampglass": "Lamp"}
H = 1450.0
ALONG = rot((0, 1, 0), 90)                                           # what turns round z turns round x
SIDE = rot((1, 0, 0), -90)                                           # round +y
K_ = dict(obj=O)


def body(m):
    b = lambda part, c, s, r=2.0, **k: m.box(part, V3(*c) + V3(0, 0, H), s, r, **{**dict(seg=2, dens=1.5), **K_, **k})                  # noqa: E731
    b("case", (-62, 0, 2), (236, 100, 186), 11.0, seg=3, n=(5, 2, 4), dens=1.7)
    b("case", (-52, 0, 100), (206, 82, 20), 7.0, n=(4, 2, 1))
    b("case", (60, 0, 2), (22, 92, 150), 6.0, n=(1, 2, 3))
    # the side at which he stands who works it
    b("panel", (-78, 51.5, 34), (168, 9, 92), 3.0, n=(4, 1, 2), dens=2.0)
    b("panel", (-104, 56.0, 44), (92, 6, 62), 3.0, n=(2, 1, 2), dens=2.2)
    b("panel", (10, 52.0, 44), (52, 7, 62), 3.0, dens=2.0)
    b("panel", (-70, 51.0, -48), (196, 7, 54), 3.0, n=(4, 1, 1), dens=2.0)
    for i in range(9):
        b("key", (-156 + 19 * i, 56.0, -34), (9, 5, 5.5), 1.4, dens=2.0)
    for i in range(6):
        b("key", (-150 + 24 * i, 56.0, -60), (12, 4, 7), 1.6, dens=2.0)
    for x, z, r in ((-2, 62, 9.5), (-2, 34, 9.5), (22, 62, 6.5), (22, 34, 6.5), (24, -52, 8.0), (4, -52, 8.0)):
        m.lathe("key", [(r + 1.5, 0), (r + 1.5, 2.0), (r, 2.6), (r * 0.96, 11), (r * 0.80, 12.5), (0.01, 12.8)], 24, SIDE, V3(x, 54.0, H + z), dens=1.8, smooth=35, **K_)
    m.lathe("key", [(3.0, 0), (3.0, 4), (1.6, 5), (1.6, 17), (0.01, 18)], 14, SIDE, V3(-168, 54.0, H - 34), dens=1.6, **K_)
    # the other side: sockets under caps, a strap's eye
    for x, z in ((-150, -10), (-150, -44), (-150, 24)):
        m.lathe("steel", [(13.5, 0), (13.5, 7), (11.6, 8), (11.4, 2), (0.01, 2)], 28, rot((1, 0, 0), 90), V3(x, -49.0, H + z), dens=1.6, smooth=30, **K_)
    b("panel", (-36, -51.0, 10), (150, 7, 120), 3.0, n=(3, 1, 3), dens=1.8)
    for x in (-148, 46):
        for y in (-44, 44):
            m.lathe("steel", [(5, 0), (5, 5), (3, 7), (0.01, 7.5)], 14, at=V3(x, y, H + 92), dens=1.2, **K_)
            q = np.linspace(0, TAU, 25)
            m.tube("steel", np.stack([x + 9 * np.cos(q), y + 0 * q + 3 * np.sign(y), H + 101 + 6.5 * np.sin(q)], 1), 1.5, 8, caps=False, dens=1.0, **K_)
    # what lies on the shoulder
    b("rub", (-50, 0, -101), (176, 78, 24), 9.0, seg=3, n=(4, 2, 1), dens=1.0)
    # handle
    b("case", (-50, 0, 157), (236, 31, 23), 9.0, seg=3, n=(5, 1, 1), dens=1.7)
    for x in (56, -146):
        b("case", (x, 0, 128), (28, 29, 42), 6.0, dens=1.5)
    b("rub", (-44, 0, 155), (134, 33.5, 22), 9.0, seg=3, n=(3, 1, 1), dens=1.6)
    # the finder
    b("case", (38, 48, 118), (34, 46, 22), 5.0, dens=1.3)
    b("case", (52, 76, 116), (58, 48, 50), 8.0, seg=3, dens=1.6)
    m.lathe("black", [(21, 0), (21, 62), (23.5, 64), (23.5, 78), (21.5, 80)], 36, -ALONG @ np.diag([1.0, -1.0, 1.0]), V3(26, 76, H + 116), dens=1.4, smooth=32, **K_)
    m.lathe("rub", [(21.5, 79), (22, 86), (26, 98), (33, 108), (34.5, 110), (33, 111), (27, 103), (20, 90), (0.01, 88)], 40, -ALONG @ np.diag([1.0, -1.0, 1.0]), V3(26, 76, H + 116), dens=1.4, smooth=50, **K_)
    # behind: plate, battery, the box that takes the sound out of the air
    b("steel", (-184, 0, 0), (9, 92, 150), 2.0, dens=1.2)
    b("batt", (-218, 0, -4), (60, 88, 142), 8.0, seg=3, n=(1, 2, 3), dens=1.6)
    b("panel", (-212, 0, 92), (42, 74, 42), 4.0, dens=1.6)
    for y, a, e in ((-26, -7, 0), (24, 5, 1)):
        t = rot((1, 0, 0), a) @ V3(0, 0, 1)
        p = V3(-216, y, H + 112)
        m.tube("rub", [p, p + t * 14, p + t * 15, p + t * 82, p + t * 84], [4.6, 4.4, 3.2, 2.8, 1.8], 12, dens=1.2, **K_)


def lens(m):
    M, at = ALONG, V3(0, 0, H)
    L = lambda part, prof, n=64, **k: m.lathe(part, [(r, x) for x, r in prof], n, M, at, **{**dict(dens=1.7, smooth=32), **K_, **k})     # noqa: E731
    L("steel", [(66, 47), (71, 47), (72, 44), (76, 43)])
    L("lensb", [(74, 40), (84, 40), (85, 42.5), (92, 42.5), (93, 40.5), (106, 40.5)])
    L("ringa", [(106, 43), (107, 45.5), (131, 45.5), (132, 43)])
    L("lensb", [(131, 42), (140, 42), (142, 47), (146, 48)])
    L("ringb", [(146, 49), (147, 50.5), (184, 50.5), (185, 49)])
    L("lensb", [(185, 47.5), (191, 47.5), (193, 51), (196, 52)])
    L("ringa", [(196, 53), (197, 54.5), (228, 54.5), (229, 53)])
    L("lensb", [(228, 52), (240, 52), (242, 55), (252, 56), (253, 60), (256, 61), (318, 68), (320, 67.5), (320, 65.5), (262, 57.5), (260, 50)], cuts=(8,))
    L("front", [(260.5, 50), (263, 38), (265.0, 24), (265.8, 10), (266, 0.01)], dens=1.2)
    # the grip with the rocker, held on by a strap
    b = lambda part, c, s, r=2.0, **k: m.box(part, V3(*c) + V3(0, 0, H), s, r, **{**dict(seg=3, dens=1.6), **K_, **k})                  # noqa: E731
    b("lensb", (128, -68, -8), (102, 38, 78), 13.0, seg=4, n=(2, 1, 2))
    b("key", (134, -66, 34), (40, 17, 9), 3.5, seg=2, dens=1.8)
    b("key", (92, -80, 22), (9, 14, 12), 3.0, seg=2, dens=1.8)
    q = np.linspace(0, PI, 21)
    u = np.stack([0 * q + 128, -84 - 13 * np.sin(q), H - 8 + 40 * np.cos(q)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(u, axis=0), axis=1))])
    for sg in (1, -1):
        w = np.array([-24.0, -12, 0, 12, 24])
        nrm = np.stack([0 * q, -np.sin(q), np.cos(q)], 1)
        P = u[:, None] + w[None, :, None] * V3(1, 0, 0) + (nrm * 1.3 * sg)[:, None]
        m.grid("strap", P, np.stack(np.broadcast_arrays(s[:, None], w[None]), -1), None, flip=sg > 0, dens=1.4, smooth=60, **K_)


def mic(m):
    at = V3(0, -58, H + 122)
    m.lathe("steel", [(16.5, -13), (16.5, 13), (13, 13.5), (13, -13.5)][::-1], 28, ALONG, at + V3(36, 0, 0), dens=1.2, smooth=30, **K_)
    m.box("case", at + V3(36, 24, -4), (18, 32, 12), 3.0, seg=2, dens=1.2, **K_)
    m.lathe("black", [(0.01, -84), (8, -83), (9.5, -80), (9.5, 28)], 24, ALONG, at, dens=1.2, smooth=35, **K_)
    m.lathe("foam", [(9.6, 26), (16, 27), (19.5, 33), (20.5, 60), (20.5, 170), (19.0, 196), (14, 208), (7, 213), (0.01, 214)], 40, ALONG, at, dens=1.8, smooth=70, **K_)
    q = spline(np.array([[-84, 0, 0], [-104, 1, -2], [-122, 14, -30], [-132, 12, -78], [-136, 9, -124]], float) + at, 40)
    m.tube("rub", q, 2.6, 10, dens=1.0, **K_)


def lamp(m):
    c = V3(66, 0, H + 236)
    m.lathe("steel", [(9, 0), (9, 5), (5, 6), (5, 26), (9, 28), (11.5, 34), (9, 42), (0.01, 43)], 24, at=V3(62, 0, H + 167), dens=1.4, smooth=35, **K_)
    M = rot((0, 1, 0), 90 + 9)                                       # it looks down a little
    L = lambda part, prof, n=48, **k: m.lathe(part, [(r, x) for x, r in prof], n, M, c, **{**dict(dens=1.8, smooth=32), **K_, **k})     # noqa: E731
    L("lampb", [(-34, 0.01), (-34, 14), (-31, 21), (-12, 27), (6, 31), (24, 33.5), (31, 35), (33, 34.5), (33, 31.5), (27, 30.5)])
    for i in range(6):
        L("lampb", [(-28 + 5.4 * i, 22 + 1.4 * i), (-28 + 5.4 * i, 28.5 + 1.1 * i), (-26.4 + 5.4 * i, 28.5 + 1.1 * i), (-26.4 + 5.4 * i, 22 + 1.4 * i)], dens=1.2)
    L("lampglass", [(27.2, 30.6), (29.0, 22), (30.0, 10), (30.3, 0.01)], dens=0.5, smooth=60)
    m.box("key", c + V3(-20, 0, 34), (16, 9, 9), 2.0, seg=2, dens=1.4, **K_)
    for i, (turn, w, lg, open_) in enumerate(((0, 64, 40, 38), (180, 64, 40, 52), (90, 52, 34, 47), (270, 52, 34, 30))):                # the flaps round it
        R_ = rot((1, 0, 0), turn)
        g = np.array([[0, -w / 2], [0, w / 2], [lg * 0.55, w / 2 + 6], [lg, w / 2 - 2], [lg, -w / 2 + 2], [lg * 0.55, -w / 2 - 6]], float)
        a = math.radians(open_)
        for sg in (1, -1):
            P = np.array([[x * math.cos(a), y, 35.5 + x * math.sin(a)] for x, y in g]) + V3(-math.sin(a), 0, math.cos(a)) * 0.5 * sg
            P = (P + V3(32, 0, 0)) @ R_.T
            P = P @ rot((0, 1, 0), 9).T + c
            T = np.array([[0, 1, 2], [0, 2, 5], [5, 2, 3], [5, 3, 4]])
            m.add("flap", P, T if sg < 0 else T[:, ::-1], g * [1, sg], np.column_stack([g, 0 * g[:, 0]]), dens=1.8, smooth=20, **K_)
    # its lead, coiled like a telephone's, back to the battery
    p = spline(np.array([[34, 4, 230], [14, 24, 212], [-40, 32, 190], [-110, 34, 176], [-168, 30, 140], [-196, 22, 116]], float) + V3(0, 0, H), 700)
    t = unit(np.gradient(p, axis=0))
    a_ = unit(np.cross(t, V3(0.2, 0.9, 0.1)))
    b_ = np.cross(t, a_)
    k = np.linspace(0, 1, 700)
    turns, rad = 46, 5.2 * np.clip(np.minimum(k, 1 - k) * 14, 0, 1)
    P = p + rad[:, None] * (np.cos(TAU * turns * k)[:, None] * a_ + np.sin(TAU * turns * k)[:, None] * b_)
    m.tube("rub", P, 1.5, 6, dens=0.6, **K_)


def legs(m):
    b = lambda part, c, s, r=2.0, **k: m.box(part, c, s, r, **{**dict(seg=2, dens=1.0), **K_, **k})          # noqa: E731
    # plate and head
    b("steel", (-26, 0, 1338), (176, 54, 11), 2.0, dens=1.3)
    b("head", (-22, 0, 1322), (134, 82, 24), 7.0, seg=3, dens=1.2)
    b("head", (-14, 0, 1282), (74, 62, 74), 9.0, seg=3, dens=1.2)
    m.lathe("head", [(0.01, -61), (39, -60), (43, -56), (43, 56), (39, 60), (0.01, 61)], 48, SIDE, V3(-14, 0, 1282), dens=1.2, smooth=32, **K_)
    for s in (-1, 1):
        m.lathe("key", [(27, 0), (28, 2), (28, 12), (25, 15), (0.01, 16)], 36, SIDE if s > 0 else rot((1, 0, 0), 90), V3(-14, 60 * s, 1282), dens=1.3, smooth=30, **K_)
    m.lathe("head", [(46, 1246), (50, 1243), (50, 1222), (46, 1219), (40, 1218)][::-1], 48, dens=1.0, smooth=32, **K_)
    m.lathe("steel", [(38, 1172), (60, 1178), (66, 1186), (66, 1212), (62, 1218), (40, 1219)], 48, dens=1.0, smooth=32, **K_)
    m.lathe("rub", [(0.01, 1086), (11, 1087), (15, 1092), (16, 1118), (11, 1146), (13, 1160), (20, 1168), (20, 1174)], 28, dens=1.0, smooth=50, **K_)
    m.lathe("steel", [(16, 0), (16, 9), (12, 11), (0.01, 11.5)], 24, SIDE, V3(-52, 42, 1318), dens=1.2, **K_)
    p0, p1 = V3(-52, 57, 1318), V3(-438, 118, 1196)
    d = unit(p1 - p0)
    m.tube("tube", [p0, p0 + d * 150, p1 - d * 120], 7.0, 16, dens=0.9, **K_)
    m.tube("rub", [p1 - d * 128, p1 - d * 126, p1 - d * 60, p1 - d * 3, p1], [10, 13.5, 14.5, 13.5, 9], 20, dens=1.3, **K_)
    # three legs, two drawers each
    A0, B0 = (60.0, 1200.0), (505.0, 22.0)
    long = math.hypot(B0[0] - A0[0], B0[1] - A0[1])
    for i, phi in enumerate((58.0, 180.0, 302.0)):
        out = V3(math.cos(math.radians(phi)), math.sin(math.radians(phi)), 0)
        tan = V3(-out[1], out[0], 0)
        d = unit(out * (B0[0] - A0[0]) + V3(0, 0, B0[1] - A0[1]))
        nrm = np.cross(d, tan)                                       # away from the middle
        M = np.stack([tan, nrm, d], 1)
        P = lambda s, t=0.0, e=0.0: out * A0[0] + V3(0, 0, A0[1]) + d * s + tan * t + nrm * e              # noqa: E731
        b("steel", P(-2), (62, 30, 34), 5.0, M=M, dens=1.1)
        for t in (-23, 23):
            m.tube("tube", [P(8, t), P(330, t), P(606, t)], 8.0, 16, dens=0.9, **K_)
        b("black", P(616), (70, 32, 46), 6.0, M=M, dens=1.3)
        m.lathe("key", [(9, 0), (10, 2), (10, 13), (7, 15), (0.01, 15.5)], 18, np.stack([d, tan, nrm], 1), P(618, 0, 15), dens=1.4, **K_)
        for t in (-11.5, 11.5):
            m.tube("tube2", [P(560, t), P(800, t), P(980, t)], 6.6, 14, dens=0.9, **K_)
        b("black", P(988), (46, 28, 38), 5.0, M=M, dens=1.3)
        m.lathe("key", [(7.5, 0), (8.5, 2), (8.5, 11), (6, 13), (0.01, 13.4)], 18, np.stack([d, tan, nrm], 1), P(990, 0, 13), dens=1.4, **K_)
        m.tube("tube2", [P(940), P(1100), P(long - 26)], 8.2, 14, dens=0.9, **K_)
        z = rot((1, 0, 0), 180)
        m.lathe("rub", [(9.0, -34), (15, -30), (19, -10), (26, 10), (26, 18), (22, 22), (0.01, 22)], 24, z, V3(*(out * (B0[0] - 8))) + V3(0, 0, 22), dens=1.1, smooth=50, **K_)
        # the spreader half way down
        hub = V3(0, 0, 420)
        e = P(700) - nrm * 14
        m.tube("tube2", [hub + out * 22, hub + (e - hub) * 0.55], 7.0, 12, dens=0.8, **K_)
        m.tube("tube", [hub + (e - hub) * 0.42, e], 5.0, 12, dens=0.8, **K_)
        b("black", e, (30, 20, 24), 4.0, M=M, dens=1.0)
    m.lathe("black", [(0.01, 404), (26, 405), (30, 410), (30, 430), (26, 435), (0.01, 436)], 32, dens=1.0, smooth=32, **K_)


def camera(m):
    body(m)
    lens(m)
    mic(m)
    lamp(m)
    legs(m)


def paint(A):
    A.ao = A.rays(40, 40.0, bias=1.0)
    p, l, q, n = A.p, A.l, A.on, A.n
    x, y, z = p[:, 0], p[:, 1], p[:, 2] - H
    n1, n2, n3 = fbm(p, 110, 1, 4), fbm(p, 22, 2, 5), fbm(p, 1.8, 3, 4)
    case, metal = q("case", "panel", "lampb"), q("steel")
    A.lay(np.ones(A.k), np.array([0.020, 0.020, 0.021], F) * (1 + 0.12 * n2)[:, None], 0.56 + 0.05 * n2)
    A.lay(case * 1.0, np.array([0.040, 0.041, 0.043], F) * (1 + 0.08 * n1 + 0.08 * n2 + 0.05 * n3)[:, None], 0.60 + 0.05 * n2)
    A.h += case * (0.045 * n3 + 0.030 * fbm(p, 0.8, 5, 2))                                                                              # wrinkled paint
    A.lay(q("panel") * 1.0, np.array([0.030, 0.030, 0.032], F) * (1 + 0.08 * n2)[:, None], 0.54)
    A.lay(q("head", "black") * 1.0, np.array([0.024, 0.024, 0.026], F) * (1 + 0.10 * n2)[:, None], 0.52)
    A.lay(q("rub") * 1.0, np.array([0.016, 0.016, 0.017], F) * (1 + 0.12 * n2)[:, None], 0.78)
    A.lay(q("key") * 1.0, np.array([0.026, 0.026, 0.028], F) * (1 + 0.1 * n2)[:, None], 0.50)
    A.lay(q("batt") * 1.0, np.array([0.033, 0.033, 0.036], F) * (1 + 0.08 * n2)[:, None], 0.55)
    A.lay(q("lensb", "ringa", "ringb") * 1.0, np.array([0.017, 0.017, 0.018], F) * (1 + 0.1 * n2)[:, None], 0.46)
    A.lay(metal * 1.0, np.array([0.330, 0.330, 0.325], F) * (1 + 0.08 * n2)[:, None], 0.42 + 0.08 * n2, 0.9)
    A.lay(q("tube") * 1.0, np.array([0.036, 0.036, 0.039], F) * (1 + 0.1 * n2)[:, None], 0.44, 0.5)
    A.lay(q("tube2") * 1.0, np.array([0.300, 0.300, 0.298], F) * (1 + 0.08 * n2)[:, None], 0.40 + 0.06 * n2, 0.9)
    A.lay(q("flap") * 1.0, np.array([0.022, 0.022, 0.023], F) * (1 + 0.12 * n2)[:, None], 0.66)
    A.lay(q("strap") * 1.0, np.array([0.020, 0.020, 0.021], F) * (1 + 0.2 * n3)[:, None], 0.88)
    A.h += q("strap") * 0.2 * np.sin(l[:, 0] * TAU / 1.8) * np.sin(l[:, 1] * TAU / 1.8)
    A.lay(q("foam") * 1.0, np.array([0.030, 0.030, 0.032], F) * (1 + 0.25 * n3)[:, None], 0.97)
    A.h += q("foam") * (0.5 * n3 + 0.35 * fbm(p, 0.9, 7, 2))
    # the lens' front: dark glass with a coat that shines green and violet, dust and one wiped thumb
    fr, rr = q("front"), np.hypot(y, z)
    A.lay(fr * 1.0, (0.006, 0.008, 0.012), 0.07)
    A.lay(fr * np.exp(-((rr - 30) / 9) ** 2) * 0.7, (0.012, 0.022, 0.016), 0.07)
    A.lay(fr * np.exp(-((rr - 14) / 6) ** 2) * 0.7, (0.022, 0.010, 0.030), 0.07)
    A.lay(fr * sm(0.28, 0.5, n3 + 0.4 * n2) * 0.35, (0.110, 0.105, 0.095), 0.5)
    # rings: ribs along the axis; figures on the barrel
    an = np.arctan2(y, z)
    rib = q("ringa", "ringb") * (np.abs(n[:, 0]) < 0.5)
    A.h += rib * 0.55 * np.sign(np.sin(an * 62)) * np.clip(np.abs(np.sin(an * 62)) * 2, 0, 1)
    A.lay(rib * sm(0.0, 0.6, np.sin(an * 62)) * np.clip(0.2 + n2 + 0.4 * n3, 0, 1) * 0.5, (0.085, 0.078, 0.066), 0.75)
    im = np.zeros((560, 3400), F)
    for i, t in enumerate(("0.9", "1.2", "1.5", "2", "3", "5", "10", "30")):
        words(im, 10, t, 20 + 42 * i, 10, 5.4, FIRA % "Regular", "ms")
        words(im, 10, ("8.5", "12", "20", "35", "60", "85", "120", "160")[i], 26 + 42 * i, 44, 5.4, FIRA % "Regular", "ms")
    w = np.zeros(A.k, F)
    for x0, row, r in ((236.0, 6.0, 52.0), (136.0, 40.0, 42.0)):
        k = np.where(q("lensb") & (np.abs(x - x0) < 5.5) & (rr > r - 4))[0]
        w[k] = read(im, 10, np.mod(an[k] + 0.9, TAU) * r, row + 5.5 - (x[k] - x0))
    A.lay(w * 0.85, (0.480, 0.475, 0.450), 0.5)
    red = q("lensb") * (np.abs(x - 193) < 1.2)
    A.lay(red * 0.9, (0.300, 0.020, 0.015), 0.5)
    # print on the panels
    k = np.where(q("panel") & (n[:, 1] > 0.8))[0]
    w = np.zeros(A.k, F)
    # a reader who stands on that side (+y) has -x at his right hand: the print is laid the other way round
    im = np.zeros((2100, 2600), F)

    def lay_text(t, xx, zz, size, face="Regular"):
        words(im, 10, t, 60 - xx, 100 - zz, size, FIRA % face, "ms")
    for i, t in enumerate(("REC", "GAIN", "OUTPUT", "WHITE", "SHUTTER", "MENU", "ZEBRA", "SCAN", "HOLD")[::-1]):
        lay_text(t, -156 + 19 * i, -27.5, 3.2)
    for i in range(6):
        lay_text(str(6 - i), -150 + 24 * i, -53.0, 3.6)
    lay_text("AUDIO 1", -2, 75.0, 3.4)
    lay_text("AUDIO 2", -2, 47.0, 3.4)
    lay_text("MEMORY A / B", -104, 66.0, 4.4, "SemiBold")
    lay_text("OPEN", -104, 18.0, 3.6)
    w[k] = read(im, 10, 60 - x[k], 100 - z[k])
    A.lay(w * np.clip(0.85 + 0.8 * n2, 0.1, 1) * 0.8, (0.430, 0.425, 0.405), 0.55)
    # a strip of white cloth tape with its number, a strip of blue, rests of a sticker
    f = q("panel") & (n[:, 1] < -0.8)                                 # on the side away from him
    u, v = x + 36.0, z - 38.0                                         # who stands there (-y) has +x at his right hand
    e1, e2 = 41 + 1.2 * n3 + 0.8 * np.sin(v * 1.9), 12.5 + 0.3 * n3
    tp = f * sm(0.4, -0.4, np.abs(u) - e1) * sm(0.3, -0.3, np.abs(v) - e2)
    A.lay(tp * 1.0, np.array([0.480, 0.470, 0.430], F) * (1 + 0.06 * n2)[:, None], 0.82)
    A.h += tp * (0.22 + 0.05 * np.sin(u * TAU / 0.8) * np.sin(v * TAU / 0.8))
    im = np.zeros((300, 900), F)
    pencil(im, 10, "NEWS 2", 9, 22.5, 14.0, 91, 2.2, 0.95, gap=0.16, fours=0.0)
    k = np.where(tp > 0.3)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, u[k] + 43, 15 - v[k])
    A.lay(w * 0.93, (0.012, 0.012, 0.015), 0.6)
    A.lay(tp * sm(0.05, 0.45, n2 + 0.5 * n3) * 0.4, (0.200, 0.180, 0.145), 0.88)
    bl = q("batt") * (np.abs(z + 40 + 0.4 * n3) < 11) * (n[:, 2] < 0.6) * 1.0
    A.lay(bl, np.array([0.020, 0.055, 0.140], F) * (1 + 0.1 * n2)[:, None], 0.62)
    A.h += bl * 0.2
    lab = q("batt") * (n[:, 1] > 0.8) * (np.abs(z - 22) < 20) * (np.abs(x + 218) < 21)
    A.lay(lab * 1.0, np.array([0.330, 0.325, 0.300], F) * (1 + 0.05 * n2)[:, None], 0.55)
    A.lay(lab * (np.abs(np.mod(z, 5.2) - 2.6) < 0.7) * (np.abs(x + 218) < 17 + 6 * np.sin(np.floor(z / 5.2) * 9.1)) * 0.8, (0.05, 0.05, 0.055), 0.6)
    # ten years: paint gone at the edges, down to the metal; scratches; the head's silver where the plate has slid
    round_ = 1 - np.max(np.abs(n), axis=1)
    edge = sm(0.05, 0.24, round_)
    bare = q("case", "lampb", "head", "black") * edge * sm(0.10, 0.34, n2 + 0.5 * n1 + 0.4 * n3)
    A.lay(bare * 0.9, np.array([0.260, 0.258, 0.250], F) * (1 + 0.1 * n3)[:, None], 0.44, 0.8)
    A.lay(q("case", "panel", "lampb", "head", "black", "key", "batt") * edge * sm(-0.05, 0.25, n2 + 0.4 * n3) * (1 - bare) * 0.45, (0.090, 0.089, 0.086), 0.58)
    s1, s2 = A.lines(5, 700, (4, 60), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(6, 200, (4, 30), 2.0, 0.4)
    b = q("case", "panel", "head", "black", "batt", "lampb", "tube", "flap", "lensb")
    A.lay(b * s1 * np.clip(0.5 + n1 + n2, 0, 1) * 0.65, (0.150, 0.148, 0.142), 0.55)
    A.lay(b * s2 * np.clip(0.2 + n1, 0, 1) * 0.70, (0.250, 0.248, 0.240), 0.45, 0.6)
    A.h -= b * (0.03 * s1 + 0.05 * s2)
    A.lay(q("tube2") * s1 * 0.5, (0.42, 0.42, 0.415), 0.35, 0.9)
    k = q("tube2") * sm(0.1, 0.5, n2 + 0.4 * n1)
    A.lay(k * 0.55, (0.160, 0.155, 0.142), 0.66, 0.4)
    # grease of hands on the grips, dust on top, dirt in corners, dried mud at the feet
    A.lay(q("rub") * sm(0.0, 0.5, n2 + 0.4 * n1) * 0.35, (0.055, 0.052, 0.047), 0.62)
    A.lay(sm(0.45, 0.95, n[:, 2]) * (1 - q("lampglass")) * np.clip(0.42 + 0.6 * n2 + 0.5 * n3 + 0.3 * n1, 0, 1) * 0.42, (0.130, 0.120, 0.102), 0.90, 0.0)
    A.lay(sm(0.72, 0.30, A.ao + 0.1 * n2) * 0.65, (0.045, 0.040, 0.033), 0.88, 0.0)
    zz = p[:, 2]
    low = sm(260, 10, zz + 70 * n1 + 30 * n2)
    A.lay(low * np.clip(0.45 + 0.8 * n2 + 0.6 * n3, 0, 1) * 0.85, np.array([0.120, 0.098, 0.070], F) * (1 + 0.2 * n3)[:, None], 0.92, 0.0)
    A.h += low * 0.12 * np.clip(n2 + 0.5 * n3, 0, 1)
    drops_ = np.zeros(A.k, F)                                        # rain that has dried on it
    r = rng(9)
    c = p[r.integers(0, A.k, 260)]
    for i in range(260):
        d = np.abs(np.linalg.norm(p - c[i], axis=1) - r.uniform(1.2, 3.4))
        drops_ = np.maximum(drops_, sm(0.5, 0.1, d))
    A.lay(drops_ * b * 0.25, (0.120, 0.115, 0.102), 0.8)
    A.r = np.clip(A.r, 0.07, 1)


GROUPS = {"Camera": (camera, paint, 4096, 2048, 40.0, 420)}
