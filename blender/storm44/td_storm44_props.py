"""THE DROP - mission 4.4 "Storm": four things from the camps underground. The telephone on the wall, a sleeping bag in its sack, a first aid pouch, eight batteries in a freezer bag.
python3 td_storm44_props.py        writes export/storm44/SM_Storm44_{Phone,SleepingBag,Aid,Batteries}.fbx and T_Storm44_Set_BC (alpha: how dense the film of the freezer bag is), _N, _ORM, 2048

Millimetres here, metres in the files. Phone: the origin is the middle of its back, which lies against the wall, it faces +x. The others stand on z 0, their middle over the origin, their front towards +x.
Slots: Set, and Bag for the clear film.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["TD_BELOW22_OUT"] = os.path.normpath(os.path.join(HERE, "..", "..", "export", "storm44"))
sys.path.insert(0, os.path.join(HERE, "..", "sump42"))
import bpy  # noqa: E402,F401
import cv2  # noqa: E402
import numpy as np  # noqa: E402

import td_sump42_dive as D  # noqa: E402
from td_sump42_dive import AXIS, F, G, K, PI, SILT, TAU, V3, fbm, rot, sm, spline, strap, unit  # noqa: E402

for d in ("under23", "under24", "under25", "under26", "river27", "pool28"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
from td_pool28_notes import pencil  # noqa: E402

K.PREFIX = "Storm44"
rng = np.random.default_rng
FACE = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)                              # flat coordinates (to the reader's right, up, out) on something that faces +x


def rrect(w, h, r, n=6):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        a = np.radians(np.linspace(a0, a0 + 90, n))
        out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
    return np.concatenate(out)


def shell(m, part, w, h, prof, o, r0=16.0, n=7, **k):
    """A box with round corners that faces +x, lofted from the back to the front: prof (how far in from its outline, how far from the wall)."""
    rows, L = [], []
    for d, x in prof:
        q = rrect(w - 2 * d, h - 2 * d, max(r0 - d, 1.5), n)
        q = np.concatenate([q, q[:1]])
        fine = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.ceil(np.linalg.norm(b - a) / 24))) if np.linalg.norm(b - a) > 24 else 2)[:-1, None] for a, b in zip(rrect(w, h, r0, n), np.roll(rrect(w, h, r0, n), -1, 0))])
        s = np.linalg.norm(fine / [w, h], axis=1)
        del s
        f = np.sign(fine) * np.minimum(np.abs(fine), [w / 2 - d, h / 2 - d]) if d <= 0 else fine * [(w / 2 - d) / (w / 2), (h / 2 - d) / (h / 2)]
        f = np.concatenate([f, f[:1]])
        rows.append(np.column_stack([np.full(len(f), x), f[:, 0], f[:, 1]]))
        L.append(f)
    P = np.stack(rows, 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.hypot(np.diff([p[0] for p in prof]), np.diff([p[1] for p in prof])))])
    U = np.stack(np.broadcast_arrays(s[:, None], v[None]), -1)
    m.grid(part, P, U, P, obj=o, **k)


def panel(m, part, w, h, x, o, r0=16.0, bulge=0.0, y=0.0, z=0.0, **k):
    """The flat front of it."""
    u, v = np.linspace(-1, 1, 9), np.linspace(-1, 1, 11)
    q, t = np.meshgrid(u, v, indexing="ij")
    a, b = q * w / 2, t * h / 2
    c = r0 * (1 - 1 / math.sqrt(2)) * (np.abs(q) == 1) * (np.abs(t) == 1)
    a, b = a - np.sign(a) * c, b - np.sign(b) * c
    # Its rim goes under the shell's: the shell is round at the corners, the panel straight from point to point, and one looked into the case through the cracks between them.
    R, e, f = 14.7, np.abs(q) == 1, np.abs(t) == 1
    A, B = np.where(np.isclose(np.abs(q), 0.75), np.sign(q) * (w / 2 - R), q * w / 2), np.where(np.isclose(np.abs(t), 0.8), np.sign(t) * (h / 2 - R), t * h / 2)
    c = R * (1 - 1 / math.sqrt(2)) * (e & f)
    A, B = A - np.sign(q) * (c - 1.2 * e), B - np.sign(t) * (c - 1.2 * f)
    P = np.stack([x + bulge * (1 - q ** 2) * (1 - t ** 2) - 0.42 * (e | f), y + A, z + B], -1)
    m.grid(part, P, np.stack([a, b], -1), P, obj=o, **k)


# ------------------------------------------------------------------ 1. the telephone
def phone(m):
    o = "Phone"
    k = dict(obj=o)
    shell(m, "yellow", 200, 260, [(14, 0.5), (6, 1.5), (2, 5), (0.6, 12), (0, 40), (0, 58), (-2.4, 59.5), (-2.4, 64.5), (0, 66), (0, 84), (1.2, 91), (4.2, 95), (8.5, 96.4)], o, dens=1.0, smooth=42)
    panel(m, "yellow", 183, 243, 96.4, o, 9.0, 0.6, dens=1.2, smooth=42)
    shell(m, "seal", 206, 266, [(3.6, 60.0), (0.6, 60.2), (0.2, 62.0), (0.6, 63.8), (3.6, 64.0)], o, r0=19.0, dens=0.8, smooth=60)
    for z in (-96, 96):                                                                 # the clamps that hold the halves together
        for sy in (-1, 1):
            K.bx(m, o, "steel", (52, sy * 103 - 2.0, z - 13), (76, sy * 103 + 2.0, z + 13), 1.4, dens=1.2)
            m.tube("steel", np.array([[78, sy * 104, z - 11], [81, sy * 104.5, z], [78, sy * 104, z + 11]], float), 1.6, 7, dens=1.0, **k)
    for y in (-86, 86):
        for z in (-116, 116):
            m.lathe("screw", [(4.2, 0), (4.2, 1.6), (3.4, 2.6), (0.01, 2.9)], 16, AXIS["+x"], V3(95.4, y, z), dens=1.6, smooth=50, **k)
    # the handset lies upright in two rubber cups, to the reader's left
    y0 = -47.0
    P = spline(np.array([(121, y0, 96), (131, y0, 74), (136, y0, 40), (137, y0, 0), (136, y0, -40), (131, y0, -74), (121, y0, -96)], float), 34)
    s = np.linspace(0, 1, 34)
    a = np.linspace(0, TAU, 25)
    wid, thk = 15.0 + 4.0 * np.abs(2 * s - 1) ** 3, 9.5 + 3.0 * np.abs(2 * s - 1) ** 2
    t = unit(np.gradient(P, axis=0))
    nrm = np.stack([-t[:, 2], 0 * s, t[:, 0]], 1) * np.sign(-t[:, 2:3])
    c_, s_ = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.72, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.72
    Q = P[:, None] + V3(0, 1, 0) * (c_[None, :, None] * wid[:, None, None]) + nrm[:, None] * (s_[None, :, None] * thk[:, None, None])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    m.grid("grip", Q, np.stack(np.broadcast_arrays(arc[:, None], (a * 14)[None]), -1), np.stack(np.broadcast_arrays(arc[:, None], a[None], 0 * a[None]), -1), flip=True, dens=1.6, smooth=60, **k)
    for sz, tilt in ((1, 20), (-1, -20)):
        M = AXIS["-x"] @ rot((0, 1, 0), 0)
        M = rot((0, 1, 0), tilt) @ M
        at = V3(127, y0, sz * 92)
        m.lathe("grip", [(0.01, -13.5), (15, -13.0), (23.5, -9), (26.0, -3), (26.2, 8), (25.0, 13.5), (22.0, 15.0), (19.5, 14.0), (0.01, 12.6)], 32, M, at, dens=1.5, smooth=48, **k)
        m.lathe("rubber", [(29.5, 0), (30.5, 1), (30.5, 11), (29.5, 13), (27.4, 13), (27.0, 11)], 32, AXIS["+x"], V3(96, y0, sz * 95), dens=1.2, smooth=40, **k)
    q = [(121, y0 + 3, -118), (124, y0 + 6, -134), (112, y0 + 16, -160), (92, y0 + 40, -176), (70, y0 + 66, -170), (56, y0 + 78, -150), (52, y0 + 80, -132), (50, y0 + 80, -122)]      # the curly lead sags below the case
    C = spline(np.array(q, float), 420)
    t = unit(np.gradient(C, axis=0))
    e1 = unit(np.cross(t, V3(1, 0.3, 0.2)))
    e2 = np.cross(t, e1)
    s = np.linspace(0, 1, 420)
    f = sm(0.03, 0.12, s) * sm(0.97, 0.88, s) * 6.2
    ph = s * TAU * 27
    m.tube("grip", C + e1 * (f * np.cos(ph))[:, None] + e2 * (f * np.sin(ph))[:, None], 2.0, 6, dens=0.7, smooth=60, **k)
    m.lathe("rubber", [(6.5, 0), (6.5, 3), (4.5, 6), (3.0, 14), (2.4, 14.5)], 16, AXIS["+x"] @ rot((0, 1, 0), 90) @ np.eye(3), V3(50, y0 + 80, -128), dens=1.0, smooth=40, **k)
    # the bell: two shells, its hammer, a guard of bent wire
    for y in (27.0, 71.0):
        m.lathe("bell", [(19.4, 3.0), (20.0, 3.2), (19.8, 6.5), (18.0, 11.0), (14.0, 14.6), (8.0, 16.4), (3.4, 16.8), (0.01, 16.8)], 34, AXIS["+x"], V3(97, y, 80), dens=1.5, smooth=60, **k)
        m.lathe("screw", [(3.6, 16.6), (3.6, 18.8), (2.8, 19.8), (0.01, 20.0)], 14, AXIS["+x"], V3(97, y, 80), dens=1.4, smooth=45, **k)
    m.tube("steel", np.array([[99, 49, 50], [103, 49, 60], [105, 49, 74]], float), 1.3, 7, dens=0.9, **k)
    m.lathe("steel", [(0.01, -4.5), (3.2, -3.2), (4.5, 0), (3.2, 3.2), (0.01, 4.5)], 14, np.eye(3), V3(105, 49, 78), dens=1.0, smooth=70, **k)
    for y in (12, 37, 61, 86):
        q = spline(np.array([(97, y, 48), (116, y, 49), (122.5, y, 56), (123.5, y, 80), (122.5, y, 104), (116, y, 111), (97, y, 112)], float), 26)
        m.tube("steel", q, 1.7, 8, dens=1.0, smooth=60, **k)
    for z in (56, 104):
        m.tube("steel", spline(np.array([(120, 8, z), (124.8, 28, z), (124.8, 70, z), (120, 90, z)], float), 14), 1.7, 8, dens=1.0, smooth=60, **k)
    # the button, the strip of tape
    m.lathe("steel", [(17.5, 0), (17.5, 2.6), (16.6, 3.6), (14.2, 3.6), (13.4, 3.0), (13.2, 1.5)], 34, AXIS["+x"], V3(96.4, 49, 16), dens=1.5, smooth=38, **k)
    m.lathe("rubber", [(13.2, 1.5), (13.0, 6.5), (11.8, 8.8), (8.5, 10.2), (0.01, 10.8)], 30, AXIS["+x"], V3(96.4, 49, 16), dens=1.6, smooth=55, **k)
    u, v = np.meshgrid(np.linspace(-41, 41, 15), np.linspace(-11, 11, 5), indexing="ij")
    t = math.radians(-1.8)
    P = np.stack([97.2 + 0 * u + 1.2 * sm(34, 41, u) * sm(0, 11, -v), 47 + u * math.cos(t) - v * math.sin(t), -36 + u * math.sin(t) + v * math.cos(t)], -1)
    m.grid("label", P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), dens=2.0, **k)
    # two binding posts on top, the brown pair that goes up to the surface
    r = rng(5)
    w = []
    for i, y in enumerate((14.0, 38.0)):
        m.lathe("brass", [(5.5, 0), (5.5, 3), (3.2, 3.2), (3.2, 7), (5.8, 7.4), (6.2, 8), (6.2, 13), (5.8, 13.6), (2.4, 14), (2.4, 17), (0.01, 17.5)], 18, np.eye(3), V3(44, y, 129), dens=1.2, smooth=36, **k)
        q = [(47, y - 5, 134), (50, y, 135), (47, y + 5, 137), (40, y + 3, 146), (30, 26 + (y - 26) * 0.5, 170), (20, 26 + (y - 26) * 0.2, 205)]
        w.append(spline(np.array(q, float), 26))
    z = np.linspace(205, 432, 60)
    for i in (0, 1):
        a = (z - 205) / 30.0 * TAU + i * PI + 0.35
        c = np.column_stack([17 - 8 * sm(205, 430, z) + 1.7 * np.cos(a), 26 + 9 * np.sin((z - 205) / 80) + 1.7 * np.sin(a), z])
        m.tube("wire", np.concatenate([w[i][:-1], spline(np.concatenate([w[i][-1:], c[2:4]]), 5), c[5:]]), 1.45, 7, dens=1.0, smooth=60, **k)
    # what it hangs by
    m.lathe("steel", [(5.0, 0.0), (5.0, 34.0), (4.4, 35.0), (0.01, 35.0)], 16, AXIS["+x"], V3(-8, -12, 206), dens=0.9, smooth=40, **k)
    m.lathe("steel", [(9.6, 6.0), (9.6, 13.0), (5.0, 13.0)], 6, AXIS["+x"], V3(-8, -12, 206), dens=1.0, smooth=20, **k)
    m.lathe("steel", [(14.0, 3.5), (14.0, 5.8), (5.0, 6.0)], 24, AXIS["+x"], V3(-8, -12, 206), dens=1.0, smooth=30, **k)
    for sy in (-1, 1):
        m.tube("steel", spline(np.array([(36, sy * 78, 126), (36, sy * 78, 139), (30, sy * 78, 144), (24, sy * 78, 139), (24, sy * 78, 126)], float), 14), 2.4, 8, dens=1.0, **k)
    q = [(30, -81, 139), (33, -76, 138), (30, -72, 146), (24, -46, 178), (17, -20, 212), (15, -12, 215.5), (17, -4, 212), (24, 30, 180), (30, 72, 146), (33, 76, 138), (30, 81, 139)]
    m.tube("cord", spline(np.array(q, float), 70), 2.6, 9, dens=1.0, smooth=60, **k)
    for y in (-66, 66):
        m.lathe("cord", [(0.01, -7), (4.0, -5.5), (5.2, 0), (4.0, 5.5), (0.01, 7)], 10, rot((1, 0, 0), -40 * np.sign(y)), V3(29, y, 152), dens=1.0, smooth=70, **k)


# ------------------------------------------------------------------ 2. the sleeping bag in its sack
def bag(m):
    o = "SleepingBag"
    a, s = np.linspace(0, TAU, 97), np.linspace(0, 1, 49)
    y = 180.0 * (2 * s - 1)
    end = np.sqrt(np.clip(1 - np.abs(2 * s - 1) ** 7, 0, 1))
    ST = np.array([0.40, 2.05, 3.75, 5.35])                                             # where the four straps lie round it
    A, Y = np.meshgrid(a, y, indexing="ij")
    E = np.broadcast_to(end[None], A.shape)
    d = np.min(np.abs((A[..., None] - ST + PI) % TAU - PI), -1)
    p = np.stack([np.cos(A) * 95, Y, np.sin(A) * 95], -1).reshape(-1, 3)
    puff = 7.5 * fbm(p, 85, 3, 3).reshape(A.shape) + 2.6 * fbm(p, 24, 4, 3).reshape(A.shape)
    pull = 9.5 * np.exp(-(d / 0.16) ** 2) + 5.0 * np.exp(-((Y - 6) / 13.0) ** 2)
    crease = 1.8 * np.abs(fbm(np.column_stack([p[:, 0], p[:, 1] * 0.35, p[:, 2]]), 15, 5, 3)).reshape(A.shape)
    R = (96 + puff - pull - crease) * (0.30 + 0.70 * E) + 1.0
    R[-1] = R[0]
    X, Z = R * np.cos(A), R * np.sin(A)
    low = -84.0
    Z = np.where(Z < low, low + (Z - low) * 0.12, Z)                                      # it lies on the ground
    base = Z.min()
    P = np.stack([X, Y + 6 * np.sin(A * 2) * (1 - E), Z - base], -1)
    q = np.stack([A * 95, Y * 1.0], -1)
    m.grid("blue", P, q, np.stack([A, Y, R], -1), flip=False, dens=0.8, smooth=60, obj=o)
    f = lambda t, yy, lift: (lambda i, j: P[i, j] + unit(P[i, j] - np.array([0, P[i, j][1], 90.0])) * lift)(int(round((t % TAU) / TAU * 96)), int(np.argmin(np.abs(y - yy))))      # noqa: E731
    for i, (sg, cap) in enumerate(((-1, "end"), (1, "mouth"))):
        r0 = P[:, 0 if sg < 0 else -1]
        c = r0[:-1].mean(0)
        t = np.linspace(0, 1, 9)
        rows = [c + (r0 - c) * (1 - x) + V3(0, sg, 0) * (7.0 * x * (2 - x) if cap == "end" else -16.0 * x ** 1.3 + 5 * math.sin(PI * x)) for x in t]
        S = np.stack(rows, 1)
        ang = np.arctan2(S[..., 2] - c[2], S[..., 0] - c[0])
        if cap == "mouth":                                                                # drawn shut: folds that run to the middle
            S[..., 1] += 3.2 * np.sin(ang * 17 + 2 * np.sin(ang * 3)) * (t[None] * (1 - t[None]) * 3.4)
        m.grid("blue" if cap == "mouth" else "black", S, S[..., [0, 2]], np.stack([ang, S[..., 0], S[..., 2]], -1), flip=sg < 0, dens=0.7, smooth=60, obj=o)
        if cap == "mouth":
            q = spline(np.array([c + (0, -8, 0), c + (3, 8, 2), c + (12, 16, 6), c + (22, 14, -14), c + (26, 12, -44), c + (22, 14, -66)], float), 30)
            m.tube("cord", q, 1.6, 7, dens=0.9, obj=o, smooth=60)
            q = spline(np.array([c + (-1, -8, 0), c + (-3, 9, 1), c + (4, 18, 8), c + (14, 17, -10), c + (16, 14, -38), c + (12, 15, -58)], float), 30)
            m.tube("cord", q, 1.6, 7, dens=0.9, obj=o, smooth=60)
            m.box("black", c + (6, 15, 7), (17, 10, 21), 3.0, rot((0, 1, 0), 24), seg=2, at=c + (6, 15, 7), dens=1.2, obj=o)
    yy = np.linspace(-176, 176, 40)
    for i, t in enumerate(ST):
        Q = np.stack([np.array([f(t + b_, v, 2.2) for v in yy]) for b_ in (-0.11, -0.055, 0.0, 0.055, 0.11)])                       # as high as the highest of what lies under its width
        rad = np.linalg.norm(Q - Q[..., 1:2] * V3(0, 1, 0) - V3(0, 0, 90), axis=2).max(0)
        rad = np.convolve(np.pad(np.maximum(rad, np.convolve(np.pad(rad, 2, mode="edge"), np.ones(5) / 5, "valid")), 2, mode="edge"), np.ones(5) / 5, "valid") + 0.8
        n0 = unit((Q[2] - V3(0, 0, 90)) * [1, 0, 1])
        Q = V3(0, 0, 90) + n0 * rad[:, None] + Q[2][:, 1:2] * V3(0, 1, 0)
        n = unit((Q - V3(0, 0, 90)) * [1, 0, 1])
        strap(m, o, "web", Q, np.cross(n, V3(0, 1, 0)), 20.0, 1.7, 1.1)
        j = 27 + 2 * i
        M = np.column_stack([np.cross(V3(0, 1, 0), n[j]), V3(0, 1, 0), n[j]])
        m.box("black", (0, 0, 0), (26, 34, 5), 1.8, M, at=Q[j] + n[j] * 3.0, dens=1.4, obj=o)
        q = np.array([Q[j] + n[j] * 4 + V3(0, 16, 0), Q[j] + n[j] * 11 + V3(0, 30, 0), Q[j] + n[j] * 9 + V3(0, 58, 0), Q[j] + n[j] * 3.5 + V3(0, 78 - 6 * i, 0)])
        strap(m, o, "web", spline(q, 14), M[:, 0], 19.0, 1.5, 1.0)
    for v in (-150, 6):                                                                 # and round it
        t = np.linspace(0, TAU, 73)
        Q = np.stack([np.array([f(b_, v + dv, 2.4) for b_ in t]) for dv in (-9, 0, 9)])
        rad = np.linalg.norm((Q - V3(0, 0, 90)) * [1, 0, 1], axis=2).max(0)
        rad[-1] = rad[0]
        d_ = np.min(np.abs((t[:, None] - ST + PI) % TAU - PI), -1)                          # over the others where they cross
        rad = np.convolve(np.concatenate([rad[-4:-1], rad, rad[1:4]]), np.ones(7) / 7, "valid") + 1.2 + 2.2 * np.exp(-(d_ / 0.17) ** 4)
        Q = V3(0, v, 90) + unit((Q[1] - V3(0, 0, 90)) * [1, 0, 1]) * rad[:, None]
        Q[-1] = Q[0]
        strap(m, o, "web", Q, V3(0, 1, 0), 20.0, 1.7, 1.0)


# ------------------------------------------------------------------ 3. the first aid pouch
def aid(m):
    o = "Aid"
    a, s = np.linspace(0, TAU, 89), np.linspace(0, 1, 30)
    z = 108.0 * s
    c_, s_ = np.cos(a), np.sin(a)
    sq = lambda v, e: np.sign(v) * np.abs(v) ** e                                       # noqa: E731
    P, L = [], []
    for zz, t in zip(z, s):
        e = 0.42 + 0.30 * t
        wx, wy = (45 * (1 - sm(0.45, 1.0, t)) + 4.0 * sm(0.45, 1.0, t)) * (0.80 + 0.20 * sm(0, 0.10, t)), 97 + 3 * sm(0.3, 1.0, t) - 5 * sm(0.10, 0, t)
        q = np.stack([wx * sq(c_, e), wy * sq(s_, e), np.full(89, zz)], -1)
        P.append(q)
    P = np.stack(P, 1)
    q = P.reshape(-1, 3)
    n = unit(np.stack([P[..., 0] / 45 ** 2, P[..., 1] / 97 ** 2, 0 * P[..., 0]], -1))
    w = (3.4 * fbm(q, 48, 7, 3) + 1.4 * fbm(q, 15, 8, 3) - 1.3 * np.abs(fbm(q * [1, 1, 0.4], 20, 9, 2))).reshape(P.shape[:2]) * sm(0, 0.12, s)[None]
    w[-1] = w[0]
    P = P + n * w[..., None]
    P[..., 2] = np.maximum(P[..., 2], 0)
    m.grid("red", P, np.stack(np.broadcast_arrays((a * 66)[:, None], z[None] * 1.25), -1), P, dens=1.1, smooth=60, obj=o)
    m.lathe("red", [(0.01, 0.4), (1.0, 0.4)], 88, np.eye(3), (0, 0, 0), dens=0.3, obj=o)
    b = np.concatenate([P[:-1, 0] * [1, 1, 0] + [0, 0, 0.3], [[0, 0, 0.3]]])
    m.add("red", b, np.array([(i, 88, (i + 1) % 88) for i in range(88)]), b[:, :2] * [-1, 1], None, dens=0.3, obj=o)
    # the roll: two and a half turns, pressed flat, folded over at the ends into the buckle
    u = np.linspace(-1, 1, 29)
    th = np.linspace(0, TAU, 25)
    rows = []
    for x in u:
        r = 12.0 + 0.9 * math.sin(x * 9)
        c = V3(3.0 + 26 * abs(x) ** 7, 101 * x - 9 * np.sign(x) * abs(x) ** 7, 121 - 5.0 * abs(x) ** 5)
        k_ = 1.0 + 0.045 * np.sin(3 * th + 5 * x)
        rows.append(np.stack([c[0] + r * 0.80 * np.cos(th) * k_, np.full(25, c[1]), c[2] + r * 1.05 * np.sin(th) * k_], -1))
    R = np.stack(rows)
    m.grid("redroll", R, np.stack(np.broadcast_arrays((u * 101)[:, None], (th * 11)[None]), -1), np.stack(np.broadcast_arrays((u * 101)[:, None], th[None], 0 * th[None]), -1), flip=True, dens=1.1, smooth=60, obj=o)
    for sg, j in ((-1, 0), (1, -1)):                                                      # the wound end: a spiral one can see
        c = R[j][:-1].mean(0)
        t = np.linspace(0, 1, 6)
        S = np.stack([c + (R[j] - c) * (1 - x) for x in t], 1)
        m.grid("redend", S, S[..., [0, 2]], np.stack(np.broadcast_arrays(th[:, None], (1 - t)[None] * 12, 0 * t[None]), -1), flip=sg > 0, dens=1.2, smooth=60, obj=o)
    q = spline(np.array([(0, -95.0, 114), (18, -95.5, 116), (36, -87, 121), (46, -56, 125), (48.5, 0, 126), (46, 56, 125), (36, 87, 121), (18, 95.5, 116), (0, 95.0, 114)], float), 44)
    strap(m, o, "web", q, V3(0, 0.0, 1), 19.0, 1.7, 1.2)
    m.box("black", (0, 0, 0), (7, 46, 25), 2.4, np.eye(3), seg=2, at=(51.5, 4, 126), dens=1.5, obj=o)
    m.box("black", (0, 0, 0), (4, 20, 16), 1.6, np.eye(3), at=(56.0, 4, 126), dens=1.5, obj=o)
    # a loop at its side and the karabiner in it
    q = spline(np.array([(-2, 96, 74), (0, 103, 78), (2, 108, 88), (2, 104, 98), (-1, 97, 101)], float), 18)
    strap(m, o, "web", q, V3(1, 0, 0), 18.0, 1.7, 1.1)
    M, at = rot((1, 0, 0), 12) @ rot((0, 0, 1), 78), V3(3, 116, 51)
    q = np.array([[20, 50], [2, 54], [-16, 49], [-25, 34], [-26, 0], [-26, -34], [-17, -49], [2, -54], [21, -48], [29, -33]], float) * 0.86
    c = spline(q, 56)
    m.tube("alloy", np.stack([c[:, 0], 0 * c[:, 0], c[:, 1]], 1) @ M.T + at, 4.6, 11, dens=1.3, smooth=60, obj=o)
    m.tube("alloy", np.array([[17, 0, 43], [19.8, 0, 36], [24, 0, -22], [25, 0, -28.5]], float) @ M.T + at, [4.3, 3.6, 3.6, 4.3], 10, dens=1.3, smooth=60, obj=o)
    m.tube("alloy", np.array([[20.6, 0, 19], [20.8, 0, 18], [23.2, 0, -9], [23.4, 0, -10]], float) @ M.T + at, [5.2, 6.1, 6.1, 5.2], 12, dens=1.3, smooth=40, obj=o)


# ------------------------------------------------------------------ 4. the batteries
def batteries(m):
    o = "Batteries"
    r = rng(17)
    cells = []
    for i in range(4):
        for j in range(2):
            c = V3((j - 0.5) * 68.5 + r.normal(0, 1.0), (i - 1.5) * 19.4 + r.normal(0, 0.5), 9.6)
            M = rot((0, 0, 1), r.normal(0, 2.0)) @ (AXIS["+x"] if r.random() < 0.5 else AXIS["-x"])
            cells.append(c)
            m.lathe("cell", [(9.0, -32.4), (9.25, -31.8), (9.25, 30.6), (8.6, 31.8), (6.6, 32.2)], 22, M, c, dens=1.6, smooth=40, obj=o)
            m.lathe("tip", [(6.6, 32.2), (6.4, 31.6), (3.4, 31.6), (3.2, 33.0), (0.01, 33.2)], 16, M, c, dens=1.6, smooth=40, obj=o)
            m.lathe("tip", [(0.01, -32.0), (8.9, -32.1), (9.0, -32.4)], 18, M, c, dens=1.2, obj=o)
    C = np.array(cells)
    # the film: it lies on the cells, sinks between them, its empty end with the zip is folded over
    u, v = np.meshgrid(np.linspace(-84, 98, 80), np.linspace(-56, 56, 56), indexing="ij")
    p = np.stack([u, v, 0 * u], -1).reshape(-1, 3)
    h = np.zeros(u.shape)
    for c in C:
        dx = np.clip(np.abs(u - c[0]) - 32.5, 0, None)
        dy = v - c[1]
        h = np.maximum(h, np.sqrt(np.clip(10.3 ** 2 - np.clip(np.abs(dy) - 2.0, 0, None) ** 2, 0, None)) * sm(8, 0, dx) + 9.6 * sm(8, 0, dx) * (np.abs(dy) < 11.8))
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.5)
    e = np.minimum(np.minimum(u + 84, 98 - u), 56 - np.abs(v))
    crease = 1.5 * np.abs(fbm(p * [1, 0.6, 1], 17, 21, 3)).reshape(u.shape) + 0.8 * np.abs(fbm(p * [0.5, 1, 1], 8, 22, 3)).reshape(u.shape)
    top = np.maximum(h + 0.8, 0.9) + crease * sm(0, 10, e) + 2.6 * sm(64, 86, u) * (1 + np.sin(v / 9.0) * 0.6)
    top = np.where(e <= 0.01, 0.6, top)
    P = np.stack([u + 1.3 * np.sin(v / 13) * sm(60, 98, np.abs(u)), v + 1.6 * np.sin(u / 17), top], -1)
    m.grid("film", P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), dens=1.2, smooth=70, obj=o)
    x, y = np.meshgrid(np.linspace(-84, 98, 12), np.linspace(-56, 56, 8), indexing="ij")
    m.grid("film", np.stack([x + 1.3 * np.sin(y / 13) * sm(60, 98, np.abs(x)), y + 1.6 * np.sin(x / 17), 0 * x + 0.25], -1), np.stack([x, y], -1), np.stack([x, y, 0 * x - 9], -1), flip=True, dens=0.3, obj=o)
    for dx, part in ((0.0, "zip"), (4.6, "zipblue")):                                       # the zip: two ribs of thicker plastic, one of them blue
        y = np.linspace(-55, 55, 40)
        x = 87.0 + dx + 1.3 * np.sin(y / 13)
        zz = 4.6 + 2.6 * (1 + np.sin(y / 9.0) * 0.6) + 0.6 * np.sin(y / 5)
        m.tube(part, np.column_stack([x, y, zz]), 1.0, 7, dens=1.0, smooth=60, obj=o)
    y = np.linspace(-46, 46, 60)                                                          # the rubber band round all of it
    i = np.argmin(np.abs(np.linspace(-84, 98, 80) - 7.0))
    zt = np.interp(y, np.linspace(-56, 56, 56), P[i, :, 2])
    zt = np.maximum(zt, cv2.GaussianBlur(zt.astype(np.float32).reshape(1, -1), (0, 0), 6).ravel())
    zt = np.maximum(zt, 20.4 * sm(46, 39, np.abs(y))) + 0.9
    Q = np.concatenate([np.column_stack([7 + 0.05 * y, y, zt]), np.column_stack([[7 + 0.05 * 47.5, 7 + 0.05 * 47, 7, 7 - 0.05 * 47, 7 - 0.05 * 47.5], [48.2, 47.0, 0, -47.0, -48.2], [9.0, 0.9, 0.5, 0.9, 9.0]])])
    Q = np.concatenate([Q, Q[:1]])
    strap(m, o, "band", Q, V3(1, 0, 0), 5.0, 1.2, 1.6)


# ------------------------------------------------------------------ paint
def look(im, x, y):
    x, y = np.asarray(x, F), np.asarray(y, F)
    n = -len(x) % 8192
    a = cv2.remap(im.astype(F), np.pad(x, (0, n), constant_values=-9).reshape(-1, 8192), np.pad(y, (0, n), constant_values=-9).reshape(-1, 8192), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return a.reshape(-1)[:len(x)]


def paint(A):
    p, l, q, nn, of = A.p, A.l, A.on, A.n, A.of
    n1, n2, n3 = fbm(p, 95, 1, 4), fbm(p, 17, 2, 5), fbm(p, 1.5, 3, 4)
    s1, s2, s3 = A.lines(5, 3000, (4, 60), 1.0, 0.4, bright=(0.15, 0.9)), A.lines(6, 520, (5, 40), 2.0, 0.5), A.lines(7, 2600, (1.5, 9), 1.0, 0.8)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    full = np.ones(A.k, F)
    px = 12
    A.lay(full, (0.020, 0.020, 0.021), 0.75)
    y = q("yellow")
    A.lay(y * full, one(0.290, 0.165, 0.013) * (1 + 0.05 * n1 + 0.03 * n2)[:, None], 0.56 + 0.04 * n2)
    A.h += y * 0.05 * n3
    A.lay(y * np.clip(0.6 * s1 + 0.8 * s2 + 0.3 * s3, 0, 1) * 0.65, (0.230, 0.150, 0.045), 0.75)
    A.lay(y * edge * sm(-0.2, 0.2, n2 + 0.4 * n3) * 0.65, (0.185, 0.125, 0.045), 0.80)
    A.h -= y * (0.10 * s2 + 0.03 * s1)
    A.lay(y * sm(0.0, 0.7, n1 + 0.6 * n2) * 0.35, (0.190, 0.120, 0.030), 0.68)
    ru = q("rubber", "grip", "seal", "black")
    A.lay(ru * full, one(0.0190, 0.0190, 0.0200) * (1 + 0.1 * n2)[:, None], 0.80)
    A.lay(ru * np.clip(0.5 * s1 + 0.6 * edge * sm(-0.1, 0.3, n2 + 0.4 * n3) + 0.30 * sm(-0.1, 0.8, n1 + 0.7 * n2), 0, 1) * 0.6, (0.068, 0.066, 0.061), 0.85)
    ear = q("grip") & (l[:, 1] < 16) & (np.abs(nn[:, 0]) > 0.5) & (p[:, 0] < 120)
    A.lay(ear * 0.0, (0, 0, 0), 0.9)
    st = q("steel", "screw", "alloy", "tip")
    A.lay(st * full, one(0.190, 0.188, 0.180) * (1 + 0.08 * n2)[:, None], 0.48 + 0.06 * n2, 0.92)
    A.lay(st * np.clip(0.6 * s1 + 0.5 * s3, 0, 1) * 0.6, (0.420, 0.415, 0.400), 0.55)
    A.lay(q("steel", "screw") * sm(0.02, 0.45, n2 + 0.5 * n3 + 0.3 * sm(0.7, 0.3, A.ao)) * 0.75, (0.145, 0.078, 0.034), 0.85, 0.1)
    be = q("bell", "brass")
    A.lay(be * full, one(0.225, 0.188, 0.118) * (1 + 0.07 * n2)[:, None], 0.44 + 0.06 * n2, 0.94)
    A.lay(be * sm(0.0, 0.5, n2 + 0.5 * n3) * 0.6, (0.105, 0.090, 0.055), 0.72, 0.4)
    wi = q("wire")
    A.lay(wi * full, one(0.085, 0.042, 0.020) * (1 + 0.1 * n2)[:, None], 0.62)
    co = q("cord")
    A.lay(co * full, one(0.215, 0.200, 0.155) * (1 + 0.12 * n2)[:, None], 0.92)
    A.h += co * 0.14 * np.sin(l[:, 0] * TAU / 4.2 + 2 * l[:, 1]) * np.sin(l[:, 0] * TAU / 4.2 - 2 * l[:, 1])
    lb = q("label")
    A.lay(lb * full, one(0.320, 0.306, 0.256) * (1 + 0.04 * n2)[:, None], 0.78)
    im = np.zeros((22 * px, 82 * px), F)
    for i in range(2):
        pencil(im, px, "CAMP 5", 7 + 0.3 * i, 16.6, 11.5, 41, 1.5, 1.0, gap=0.14, rise=0.012, fours=0.0)
    v = np.where(lb, look(im, (l[:, 0] + 41) * px, (11 - l[:, 1]) * px), 0)
    A.lay(sm(0.12, 0.5, v) * np.clip(0.90 + 0.3 * n3 + 0.2 * n2, 0, 1), (0.018, 0.018, 0.022), 0.62)
    e = np.minimum(41 - np.abs(l[:, 0]), 11 - np.abs(l[:, 1]))
    A.lay(lb * sm(3.5, 0, e + 2 * n2) * 0.55, (0.205, 0.165, 0.105), 0.88)

    # ---------------- nylon: the sack
    bl = q("blue")
    A.lay(bl * full, one(0.018, 0.055, 0.170) * (1 + 0.10 * n1 + 0.06 * n2)[:, None], 0.72)
    sack = bl & (np.abs(l[:, 1]) <= 181)
    ga, gy = l[:, 0] * 95 / 5.0, l[:, 1] / 5.0
    rip = np.maximum(sm(0.06, 0.02, np.abs(ga - np.round(ga))), sm(0.06, 0.02, np.abs(gy - np.round(gy)))) * sack
    A.lay(rip * 0.35, (0.030, 0.082, 0.225), 0.70)
    A.h += rip * 0.05 + bl * 0.03 * n3
    A.lay(bl * sm(0.05, 0.6, n2 + 0.3 * n1) * 0.35, (0.050, 0.100, 0.215), 0.78)                                                              # faded on the folds
    damp = bl * sm(0.02, 0.22, fbm(p, 62, 31, 4) + 0.35 * sm(110, 20, p[:, 2]) - 0.05)
    A.lay(damp * 0.75, (0.0065, 0.0200, 0.0640), 0.52)
    wb = q("web")
    A.lay(wb * full, one(0.022, 0.022, 0.024) * (1 + 0.15 * n2)[:, None], 0.92)
    A.h += wb * 0.16 * np.sin(l[:, 0] * TAU / 2.1)
    A.lay(wb * sm(5.5, 9.5, np.abs(l[:, 1])) * np.clip(0.4 + n2 + 0.5 * n3, 0, 1) * 0.5, (0.085, 0.083, 0.078), 0.95)

    # ---------------- the red pouch
    re = q("red", "redroll", "redend")
    A.lay(re * full, one(0.185, 0.017, 0.012) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.62 + 0.04 * n2)
    A.h += re * 0.04 * n3
    A.lay(re * np.clip(0.5 * s1 + 0.6 * sm(0.15, 0.6, n2 + 0.4 * n3), 0, 1) * 0.35, (0.290, 0.075, 0.055), 0.75)
    fr = q("red") & (p[:, 0] > 0) & (nn[:, 0] > 0.45)
    u, w = p[:, 1] + 4, p[:, 2] - 52
    cross = sm(1.2, -0.6, np.maximum(np.minimum(np.maximum(np.abs(u) - 27, np.abs(w) - 9.5), np.maximum(np.abs(w) - 27, np.abs(u) - 9.5)), -9))
    worn = sm(-0.20, 0.22, fbm(p, 23, 41, 4) + 0.35 * n3 + 0.010 * (w + 0.6 * u) + 0.10)
    A.lay(fr * cross * worn, one(0.335, 0.325, 0.290) * (1 + 0.05 * n2)[:, None], 0.70)
    A.lay(fr * cross * (1 - worn) * 0.22, (0.360, 0.170, 0.140), 0.72)
    seam = q("redend")
    A.lay(seam * sm(0.18, 0.06, np.abs((l[:, 1] / 3.6 + l[:, 0] / TAU) % 1.0 - 0.5)) * 0.8, (0.040, 0.006, 0.005), 0.85)
    roll = q("redroll") * sm(0.25, 0.05, np.abs((l[:, 1] + 0.02 * l[:, 0]) % TAU - 2.3))
    A.lay(roll * 0.8, (0.050, 0.007, 0.006), 0.85)
    A.h -= roll * 0.6

    # ---------------- batteries and the film
    ce = q("cell")
    A.lay(ce * full, one(0.030, 0.105, 0.060) * (1 + 0.05 * n2)[:, None], 0.46)
    ring_ = ce & (l[:, 2] > 24)
    A.lay(ring_ * full, (0.350, 0.340, 0.300), 0.5)
    txt = np.zeros((14 * px, 44 * px), np.uint8)
    cv2.putText(txt, "3.7V 3400", (int(1 * px), int(9.6 * px)), cv2.FONT_HERSHEY_SIMPLEX, 0.085 * px * 0.72, 255, int(0.13 * px) + 1, cv2.LINE_AA)
    txt = txt.astype(F) / 255
    v = np.where(ce, look(txt, (l[:, 2] + 24) * px, ((l[:, 0] * 9.25) % 29.0 - 2) * px), 0)
    A.lay(sm(0.3, 0.7, v) * 0.9, (0.420, 0.420, 0.390), 0.5)
    fi = q("film", "zip")
    A.a = np.where(q("film"), 0.11 + 0.02 * n1, 1.0).astype(F)
    A.lay(fi * full, one(0.420, 0.430, 0.420), 0.24 + 0.04 * n2)
    fold = q("film") * sm(0.30, 0.85, np.abs(fbm(p * [1, 0.6, 0.5], 17, 21, 3)) + 0.5 * s1 + 0.25 * s3)
    A.lay(fold * 0.6, (0.500, 0.505, 0.490), 0.38)
    A.a += fold * 0.20
    A.lay(q("zipblue") * full, (0.020, 0.080, 0.300), 0.35)
    # the frosted field that such bags have to write on, over the row of cells that lies towards -x; it reads from there
    top = q("film") & (l[:, 2] > -5)
    fr = top * sm(1.0, 0.0, np.maximum(np.abs(l[:, 1]) - 41, np.abs(l[:, 0] + 45) - 17.5)) * np.clip(0.86 + 0.25 * n2 - 0.5 * sm(0.35, 0.8, s1 + 0.5 * n3), 0, 1)
    A.lay(fr, (0.400, 0.400, 0.380), 0.55)
    A.a = np.maximum(A.a, fr * 0.80)
    im = np.zeros((40 * px, 90 * px), F)
    for i in range(2):
        pencil(im, px, "FULL", 6 + 0.5 * i, 32, 24.0, 63, 3.4, 1.0, gap=0.13, rise=0.015, fours=0.0)
    v = np.where(top, look(im, (41 - l[:, 1]) * px, (-25 - l[:, 0]) * px), 0)
    ink = sm(0.15, 0.55, v) * np.clip(0.88 + 0.25 * n2 + 0.2 * n3, 0, 1)
    A.lay(ink, (0.012, 0.012, 0.016), 0.40)
    A.a = np.maximum(A.a, ink * 0.94)
    A.lay(q("band") * full, one(0.250, 0.130, 0.050) * (1 + 0.08 * n2)[:, None], 0.72)
    drops = q("film") * sm(0.55, 0.65, fbm(p, 6, 47, 3) + 0.2 * n1)
    A.lay(drops * 0.6, SILT * 0.9, 0.7)
    A.a += drops * 0.35
    A.a = np.clip(A.a, 0.05, 1).astype(F)

    # ---------------- weeks underground
    solid = ~q("film")
    A.lay(solid * sm(0.72, 0.28, A.ao + 0.1 * n2) * 0.60, SILT * 0.42, 0.94, 0.0)
    ph = of("Phone")
    spl = fbm(p, 9.0, 55, 4) + 0.55 * fbm(p, 34, 56, 3)
    low = sm(40, -130, p[:, 2])
    mud = ph * solid * np.clip(sm(0.62 - 0.75 * low, 0.80 - 0.75 * low, spl) * (0.35 + 0.65 * low), 0, 1)
    A.lay(mud * 0.92, SILT * (0.80 + 0.12 * n2 + 0.1 * n3)[:, None], 0.95, 0.0)
    A.h += mud * (0.30 + 0.15 * n3)
    for o, high in (("SleepingBag", 70.0), ("Aid", 60.0)):
        k = of(o) & solid
        d = k * np.clip(sm(-0.05, 0.75, n1 + 0.8 * n2 + 0.35 * n3) * (0.20 + 0.55 * sm(high, 0, p[:, 2])) + 0.55 * sm(high * 0.45, 0, p[:, 2] + 9 * n2), 0, 1)
        A.lay(d * 0.85, SILT * (0.72 + 0.12 * n2)[:, None], 0.95, 0.0)
        A.h += d * 0.10
    A.r = np.clip(A.r, 0.18, 1)


SLOTS = dict(film="Bag", zip="Bag")
THINGS = ("Phone", "SleepingBag", "Aid", "Batteries")


def outward(m):
    """The engine does not draw back faces: every skin that has an outside must show it."""
    for o, c in (("Phone", V3(48, 0, 0)), ("SleepingBag", V3(0, 0, 90)), ("Aid", V3(0, 0, 55))):
        for part in ("yellow", "blue", "red", "redroll", "black"):
            for i in m.isl:
                if i["obj"] == o and i["part"] == part and len(i["P"]) > 200:
                    P = i["P"]
                    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                    k = (n * (P.mean(1) - c)).sum(1)
                    if k.sum() < 0:
                        print("turned round:", o, part, len(P))
                        i["P"], i["UV"], i["L"] = P[:, ::-1], i["UV"][:, ::-1] * [-1, 1], i["L"][:, ::-1]


def main():
    M = G.Mesh(cut=520)
    phone(M)
    bag(M)
    aid(M)
    batteries(M)
    outward(M)
    size = int(os.environ.get("TD_SIZE", "2048"))
    A = G.Atlas(M, size, size, gutter=3, rays=40, far=30.0, name="Set")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(SLOTS)
    K.save(A, "Set", alpha=True)
    for o in THINGS:
        D.export(A, o, "Set", "SM_Storm44_" + o)


if __name__ == "__main__":
    main()
