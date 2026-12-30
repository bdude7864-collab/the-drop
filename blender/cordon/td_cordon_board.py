"""THE DROP - mission 1.8: SM_Cordon_Board, the fire service's white board with the twenty-three names (Linux side). 1.20 x 0.90 m on a folding stand; origin on the ground under its middle,
X towards the reader. Three nights: Sunday the 12th, Monday, Tuesday; the last name was struck through at ten past six this morning."""
import math
import sys

import cv2
import numpy as np

import td_cordon_hand as W
import td_cordon_lib as K
from td_cordon_lib import F, TAU, fbm, mix, rot, sm, spline

O = "SM_Cordon_Board"
TILT = 7.0
M = rot((0, 1, 0), -TILT)                     # the board leans back
AT = np.array([64.0, 0.0, 1395.0])            # its middle: it hangs in front of the legs
BW, BH = 1200.0, 900.0

# initials, flat or bus, when they were found or rang; the ones the player went down for are among them
LEFT = [("P. ASHDOWN", "1A", "23.40"), ("B. KOWALCZYK", "2A", "01.15"), ("A. KOWALCZYK", "2A", "01.15"), ("N. DEVLIN", "2D", "23.50"), ("E. FERREIRA", "3B", "00.35"), ("S. IQBAL", "3C", "23.55"),
        ("M. IQBAL", "3C", "23.55"), ("T. PROSSER", "4A", "00.10"), ("D. LENNOX", "4D", "MON 09.20"), ("R. HOLLIS", "5C", "00.50"), ("J. ABARA", "5D", "MON 11.05"), ("K. TREMLETT", "5A", "TUE 16.30")]
RIGHT = [("GARETH L.", "BUS 41", "03.25"), ("JOYCE M.", "BUS 41", "03.40"), ("CALLUM R.", "BUS 41", "03.40"), ("THEO MERCER", "ROPES", "04.05"), ("W. OKAFOR", "SHOP", "05.30"), ("H. SANGHERA", "1C", "23.35"),
         ("L. PIKE", "No 3", "MON 07.45"), ("G. McALLISTER", "No 9", "MON 14.00"), ("F. OYELARAN", "No 11", "MON 14.10"), ("V. BECKWITH", "No 11", "TUE 10.50"), ("C. RAWLINS", "4B", "WED 06.10")]


def writing(px):
    """The face of the board, px texels to the millimetre. Gives the colours (h, w, 3) and how much ink lies where."""
    s = 2
    k = px * s
    w, h = int(BW * k), int(BH * k)
    X, Y = lambda x: (x + BW / 2) * k, lambda y: (BH / 2 - y) * k  # noqa: E731
    black, blue, red, green, ghost = (np.zeros((h, w), F) for _ in range(5))
    r = np.random.default_rng(9)
    # what was on it before, never quite wiped off
    for i, (t, x, y, sz) in enumerate((("PUMP 2 - RELIEF 0400", -520, 330, 52), ("GAS OFF  YES", -430, 95, 44), ("LADDER N/A", 60, 215, 48), ("CREW C  HALE  OSEI  TAIT", -540, -190, 40), ("WATER - RING BACK", 40, -160, 46), ("SECTOR 2", 190, 20, 60))):
        W.write(ghost, t, X(x), Y(y), sz * k, 6 * k, 40 + i, a=0.8)
    W.write(black, "MISSING", X(-556), Y(318), 92 * k, 9.5 * k, 3, track=0.86, a=0.95, climb=-0.012)
    W.stroke(black, W.smooth([(X(-560), Y(301)), (X(-300), Y(297)), (X(-70), Y(303))], 30), 6 * k, 0.9)
    # three nights and how many were still on the list
    for i, (d, n, x) in enumerate((("SUN 12", "23", 40), ("MON 13", "8", 222), ("TUE 14", "3", 402))):
        W.write(blue, d, X(x), Y(372), 33 * k, 4.6 * k, 11 + i, a=0.9)
        W.write(blue, n, X(x + (30 if len(n) > 1 else 48)), Y(312), 46 * k, 5.2 * k, 21 + i, a=0.9)
        W.stroke(red, W.smooth([(X(x + 12), Y(312 + r.uniform(4, 16))), (X(x + 60), Y(335)), (X(x + 112), Y(346 + r.uniform(0, 14)))], 16), 5.5 * k, 0.9)
    pitch = 46.5
    for col, x in ((LEFT, -556), (RIGHT, 14)):
        for i, (n, where, t) in enumerate(col):
            y = 242 - i * pitch + r.normal(0, 1.6)
            big = 27 * r.uniform(0.95, 1.06)
            pen = blue if (col is RIGHT and i in (6, 7, 8, 9)) or (col is LEFT and i in (8, 10, 11)) else black         # somebody else wrote these down
            end = W.write(pen, n, X(x), Y(y), big * k, 4.4 * k, 100 + i + (50 if col is RIGHT else 0), track=0.76, climb=r.normal(-0.004, 0.006))
            W.write(pen, where, X(x + 262), Y(y), big * 0.86 * k, 4.0 * k, 200 + i + (50 if col is RIGHT else 0), track=0.70)
            a, b = X(x) - 8 * k, max(end, X(x + 230)) + 6 * k
            m = Y(y + big * 0.48)
            z = [(a, m + r.normal(0, 4) * k), (a + (b - a) * 0.35, m + r.normal(0, 2) * k), (a + (b - a) * 0.7, m + r.normal(0, 2) * k), (b, m + r.normal(-3, 5) * k)]
            W.stroke(red, W.smooth(z, 26), 5.0 * k, 0.92)
            if col is RIGHT and i == 10:                         # the last one: twice
                W.stroke(red, W.smooth([(q[0] + r.normal(0, 4) * k, q[1] + 6 * k) for q in z[::-1]], 26), 5.0 * k, 0.92)
            W.write(green, t, X(x + 392 - (0 if len(t) < 6 else 18)), Y(y), big * 0.92 * k, 4.2 * k, 300 + i + (50 if col is RIGHT else 0), track=0.66 if len(t) > 6 else 0.74)
    W.write(green, "HER SISTER'S!", X(222), Y(242 - 10.92 * pitch), 21 * k, 3.6 * k, 77, track=0.72, climb=-0.02)
    # and nobody left
    c = np.array([X(480), Y(-352)])
    t = np.linspace(0.6, 0.6 + TAU, 40)
    W.stroke(black, np.stack([c[0] + 24 * k * np.cos(t), c[1] + 33 * k * np.sin(t)], 1), 10 * k, 0.95)
    t = np.linspace(-1.9, -1.9 + TAU * 1.12, 70)
    rr = 62 + 3.5 * np.sin(t * 2 + 1) + (t + 1.9) * 1.1
    W.stroke(red, np.stack([c[0] + rr * 1.05 * k * np.cos(t), c[1] + rr * 0.86 * k * np.sin(t)], 1), 8 * k, 0.92)
    # rain got at it: one line has run, down through the names below it
    run = np.zeros((h, w), F)
    y0 = Y(242 - 4 * pitch + 10)
    for i in range(34):
        x = X(-556 + r.uniform(0, 205))
        le = r.uniform(14, 150) * k * (0.35 + 0.65 * (r.random() > 0.5))
        q = np.stack([x + np.cumsum(r.normal(0, 0.30, 14)) * k, np.linspace(y0, y0 + le, 14)], 1)
        W.stroke(run, W.smooth(q, 26), r.uniform(1.6, 4.4) * k, r.uniform(0.12, 0.42))
    run = cv2.GaussianBlur(run, (0, 0), 1.3 * k)
    sl = (slice(int(Y(242 - 4 * pitch + 36)), int(Y(242 - 4 * pitch - 14))), slice(int(X(-560)), int(X(-300))))
    for lay in (black, red):
        b = cv2.GaussianBlur(lay[sl], (0, 0), 2.6 * k)
        lay[sl] = np.maximum(lay[sl] * 0.55, b * 1.2)
    # wiped places: the side of a hand through a corner, a cloth over the end of a line
    wipe = np.zeros((h, w), F)
    for q, wd, a in (([(300, -20), (420, -36), (560, -30)], 40, 0.75), ([(-90, 300), (-20, 280), (30, 225)], 34, 0.6), ([(-300, -345), (-120, -372), (90, -360)], 58, 0.8)):
        W.stroke(wipe, W.smooth([(X(a_), Y(b_)) for a_, b_ in q], 20), wd * k, a)
    wipe = cv2.GaussianBlur(wipe, (0, 0), 5 * k)
    smear = cv2.GaussianBlur(np.maximum(np.maximum(black, blue), np.maximum(red, green)), (0, 0), sigmaX=26 * k, sigmaY=2 * k) * wipe
    for lay in (black, blue, red, green):
        lay *= 1 - 0.72 * wipe
    small = lambda a: cv2.resize(a, (int(BW * px), int(BH * px)), interpolation=cv2.INTER_AREA)  # noqa: E731
    black, blue, red, green, ghost, run, smear = (small(a) for a in (black, blue, red, green, ghost, run, smear))
    hh, ww = black.shape
    # a felt pen is never even: it runs dry along the line
    dry = np.clip(0.86 + 0.6 * (W.clouds(hh, ww, 26 * px, 5) - 0.5) + 0.22 * (W.clouds(hh, ww, 2.6 * px, 6, 2) - 0.5), 0.45, 1)
    im = np.ones((hh, ww, 3), F) * np.array([0.905, 0.912, 0.905], F)
    im *= (0.965 + 0.07 * W.clouds(hh, ww, 300 * px, 7))[..., None]
    grey = np.clip((W.clouds(hh, ww, 150 * px, 8) - 0.42) * 1.3, 0, 1) * (0.35 + 0.65 * cv2.resize(W.clouds(hh, max(8, ww // 24), 9 * px, 12), (ww, hh)))
    im *= 1 - 0.16 * grey[..., None] * np.array([0.9, 0.95, 1.0], F)
    W.ink(im, cv2.GaussianBlur(ghost, (0, 0), 0.8 * px), (0.52, 0.56, 0.64), 0.20)
    W.ink(im, smear, (0.36, 0.36, 0.42), 0.55)
    W.ink(im, run, (0.27, 0.22, 0.26), 0.85)
    for lay, col in ((blue, (0.075, 0.115, 0.38)), (black, (0.070, 0.070, 0.085)), (green, (0.045, 0.27, 0.155)), (red, (0.66, 0.075, 0.070))):
        W.ink(im, lay * dry, col, 0.96)
    return im, np.clip(np.maximum(np.maximum(black, blue), np.maximum(red, green)), 0, 1)


def on(P):
    """A place on the board (x out of its face, y to the reader's right, z up its face) into the world."""
    return np.asarray(P, float) @ M.T + AT


def build():
    m = K.Mesh(1210)
    b = lambda part, c, s, r=1.5, **k: m.box(part, np.zeros(3), s, r, M @ k.pop("turn", np.eye(3)), at=on(c), obj=O, **k)  # noqa: E731
    b("face", (0, 0, 0), (9, BW - 6, BH - 6), 0.6, skip=("-x",), dens=1.0)
    b("back", (-5.2, 0, 0), (2, BW - 8, BH - 8), 0.5, skip=("x",), dens=0.16)
    # the frame: a rounded aluminium channel, four corners of grey plastic, one of them broken off and taped over
    for s in (-1, 1):
        b("frame", (1.0, 0, s * (BH / 2 - 7)), (20, BW - 66, 20), 3.0, seg=2, dens=0.62)
        b("frame", (1.0, s * (BW / 2 - 7), 0), (20, 20, BH - 66), 3.0, seg=2, dens=0.62)
        for t in (-1, 1):
            if (s, t) == (1, 1):
                b("stub", (0.0, s * (BW / 2 - 22), t * (BH / 2 - 13)), (17, 27, 15), 1.0, turn=rot((1, 0, 0), 7), dens=0.7)
                continue
            b("corner", (1.4, s * (BW / 2 - 24), t * (BH / 2 - 7)), (23, 50, 23), 5.0, seg=2, dens=0.7)
            b("corner", (1.4, s * (BW / 2 - 7), t * (BH / 2 - 27)), (22.6, 22.6, 48), 5.0, seg=2, dens=0.7)
    # tape round the broken corner, in two goes, creased
    g = np.random.default_rng(5)
    for n, (a, wd, off, up) in enumerate(((38, 48, 0, 0), (-33, 44, -10, 0.7), (4, 46, 6, 1.3))):
        t = np.linspace(-1, 1, 15)
        u = np.linspace(-0.5, 0.5, 6)
        T, U = np.meshgrid(t, u, indexing="ij")
        q = math.radians(a)
        ln = 66
        y, z = T * ln * math.cos(q) - U * wd * math.sin(q), T * ln * math.sin(q) + U * wd * math.cos(q)
        cy, cz = BW / 2 - 20 + off, BH / 2 - 20 + off
        yy, zz = cy + y, cz + z
        x = 12.6 + up + 1.2 * np.sin(T * 7 + U * 3 + n) * 0.6 + g.normal(0, 0.35, T.shape)
        for ax, lim in ((yy, BW / 2 + 4.5), (zz, BH / 2 + 4.5)):             # it folds round the edge
            o = np.clip(ax - lim, 0, None)
            ax -= o
            x = x - o * 0.96
        m.grid("tape", on(np.stack([x, yy, zz], -1)), np.stack([T * ln, U * wd], -1), np.stack([T * ln, U * wd, 0 * T + n], -1), dens=1.5, obj=O, smooth=70)
        # its underside, so that the ends that let go can be seen from behind
        m.grid("tapeb", on(np.stack([x - 0.4, yy, zz], -1)), np.stack([T * ln, U * wd], -1), flip=True, dens=0.3, obj=O, smooth=70)
    # the shelf for the pens
    z0 = -BH / 2 - 9
    b("shelf", (34, 0, z0 - 4), (66, 760, 2.4), 0.8, dens=0.95)
    b("shelf", (66, 0, z0 + 3), (2.4, 760, 14), 0.8, dens=0.6)
    b("shelf", (4.5, 0, z0 + 6), (2.4, 760, 20), 0.8, dens=0.4)
    pen(m, (40, -118, z0 + 6.2), 82, 0, True)
    pen(m, (30, 96, z0 + 6.4), 97, 1, False)
    cap = on((48, 210, z0 + 5.6))
    m.lathe("penred", [(0, -14), (6.3, -14), (7.0, -13), (7.2, 12), (6.2, 14), (0, 14)], 18, M @ rot((0, 0, 1), 24) @ rot((1, 0, 0), 90), cap, cuts=[2, 4], dens=2.4, obj=O)
    b("rubber", (34, -262, z0 + 14), (44, 118, 30), 5.0, turn=rot((0, 0, 1), 8), dens=1.0, seg=2)
    b("felt", (34, -262, z0 + 1.5), (42, 115, 9), 2.0, turn=rot((0, 0, 1), 8), dens=1.0)
    # the stand: two frames of square tube, a pin between them, feet of rubber, a strap that keeps them from sliding apart
    f = lambda part, a, c, s=24.0, r=3.0, **k: bar(m, part, a, c, s, r, **k)  # noqa: E731
    for s in (-1, 1):
        y = s * 470
        top, foot = np.array([-30, y, 1890.0]), np.array([198, y, 16.0])
        f("stand", foot, top)
        f("stand", np.array([-58, y * 0.94, 1850.0]), np.array([-560, y * 0.94, 16.0]))
        for q in (foot, np.array([-560, y * 0.94, 16.0])):
            m.box("foot", q + [0, 0, 3], (34, 34, 38), 5.0, seg=2, obj=O, dens=0.5)
        m.lathe("bolt", [(0, -30), (9, -30), (9, 26), (0, 30)], 12, K.rot((1, 0, 0), 90), (-42, y * 0.97, 1845), cuts=[1, 2], obj=O, dens=0.5)
        m.box("clip", on((-16, y, BH / 2 - 40)), (30, 40, 26), 3.0, M, obj=O, dens=0.5)
        m.box("clip", on((-16, y, -BH / 2 + 40)), (30, 40, 26), 3.0, M, obj=O, dens=0.5)
        x = lambda z: -560 + (z - 16) / 1834 * 502  # noqa: E731
        P = spline([(198 - (300 - 16) * 0.1217, y * 0.985, 300), (0, y * 0.98, 262), (x(300), y * 0.94, 300)], 14)
        m.tube("strap", P, 2.6, 6, obj=O, dens=0.5)
    for z in (330, 860):
        px = 198 - (z - 16) * 0.1217
        f("stand", np.array([px, -470, z]), np.array([px, 470, z]), 20.0)
    f("stand", np.array([-560 + (240 - 16) / 1834 * 502, -442, 240.0]), np.array([-560 + (240 - 16) / 1834 * 502, 442, 240.0]), 20.0)
    # a paper cup's ring is painted on the shelf; a laminated sheet hangs from the stand by a cable tie
    return m


def bar(m, part, a, b, s, r, **k):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    le = np.linalg.norm(d)
    z = d / le
    x = K.unit(np.cross([0, 1, 0], z)) if abs(z[1]) < 0.9 else np.array([1.0, 0, 0])
    y = np.cross(z, x)
    m.box(part, np.zeros(3), (s, s, le), r, np.stack([x, y, z], 1), at=(a + b) / 2, seg=1, n=(1, 1, 10), obj=O, dens=0.42, **k)


def pen(m, at, ang, seed, capped):
    R = M @ rot((0, 0, 1), ang) @ rot((0, 1, 0), 90)
    part = "penblack" if capped else "penred"
    c = on(at)
    m.lathe(part, [(0, -66), (6.2, -66), (6.9, -64), (7.0, -20), (7.0, 30), (6.6, 32)], 18, R, c, cuts=[2], dens=2.4, obj=O)
    if capped:
        m.lathe(part, [(7.6, 28), (7.8, 30), (7.6, 66), (6.6, 68.5), (0, 69)], 18, R, c, cuts=[3], dens=2.4, obj=O)
    else:
        m.lathe("nose", [(6.6, 32), (5.0, 34), (4.6, 46), (2.6, 48)], 16, R, c, dens=2.4, obj=O)
        m.lathe("nib", [(2.6, 48), (2.5, 52), (1.2, 55), (0, 55.4)], 12, R, c, dens=2.4, obj=O)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 160, 1, 4), fbm(p, 24, 2, 4), fbm(p, 3, 3, 3)
    edge = sm(0.30, 0.75, 1 - A.rays(20, 6.0, inner=True, bias=0.2))
    corner = sm(0.80, 0.35, A.ao + 0.2 * n2)
    up = np.clip(A.n[:, 2], 0, 1)
    # the enamel
    fc = q("face")
    px = A.scale
    im, ink = writing(px * 1.0)
    mx, my = ((l[:, 1] + BW / 2) * px - 0.5).astype(F), ((BH / 2 - l[:, 2]) * px - 0.5).astype(F)
    get = lambda a: cv2.remap(a, mx.reshape(-1, 512) if len(mx) % 512 == 0 else mx[None], my.reshape(-1, 512) if len(my) % 512 == 0 else my[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
    i = np.where(fc & (A.n @ M[:, 0] > 0.7))[0]
    c, k = sample(im, mx[i], my[i]), sample(ink, mx[i], my[i])
    del get
    A.lay(fc * 1.0, (0.70, 0.71, 0.69), 0.24, 0.0)
    A.c[i] = K.srgb(1, 1, 1)[0] * 0 + np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, 1) + 0.055) / 1.055) ** 2.4) * 0.86
    A.r[i] = 0.20 + 0.30 * k + 0.10 * n2[i] + 0.10 * sm(0.0, 0.5, n1[i])
    A.h[i] += 0.02 * k
    d = np.minimum(BW / 2 - np.abs(l[:, 1]), BH / 2 - np.abs(l[:, 2]))
    A.lay(fc * sm(34, 6, d + 14 * n2) * 0.55, (0.21, 0.185, 0.15), 0.75)
    dirt = fc * sm(0.12, 0.45, fbm(p, (90, 40, 150), 5, 4)) * 0.16
    A.lay(dirt, (0.24, 0.215, 0.18), 0.7)
    # drops of rain that dried
    f1, _, w = K.cells(p, 21, 6)
    A.lay(fc * np.exp(-((f1 - 0.10 - 0.10 * w) / 0.016) ** 2) * (w > 0.62) * 0.30, (0.30, 0.28, 0.25), 0.6)
    # metal
    X = __import__("td_cordon_metal")
    al = q("frame", "shelf", "clip", "bolt")
    X.steel(A, al, 21, 0.52, 0.42, age=0.35, film=0.25, stain=0.1, pits=0.0)
    A.lay(al * np.clip(edge * (0.6 + 1.2 * n2), 0, 1) * 0.6, (0.72, 0.715, 0.70), 0.34, 1.0)
    X.scratches(A, (al * 0.8).astype(F), 23, 700, (6, 90), 0.8, 0.02)
    st = q("stand")
    A.lay(st * 1.0, np.array([0.030, 0.031, 0.034]) * (1 + 0.5 * n1 + 0.4 * n3)[:, None], 0.52 + 0.14 * n2, 0.0)
    chip = st * sm(0.35, 0.62, edge * 0.55 + 0.75 * fbm(p, 22, 31, 5) + 0.18 * n3)
    A.lay(chip, np.array([0.30, 0.285, 0.265]) * (1 + 0.4 * n3)[:, None], 0.48, 0.85)
    A.lay(chip * sm(0.0, 0.3, fbm(p, 12, 32, 3)) * 0.8, (0.145, 0.062, 0.025), 0.86, 0.1)
    A.h -= 0.10 * chip
    A.lay(q("corner", "stub") * 1.0, np.array([0.105, 0.108, 0.112]) * (1 + 0.4 * n2)[:, None], 0.58 + 0.12 * n2, 0.0)
    A.lay(q("foot", "strap", "rubber") * 1.0, np.array([0.022, 0.022, 0.023]) * (1 + 0.6 * n2)[:, None], 0.80, 0.0)
    A.lay(q("rubber") * 1.0, np.array([0.055, 0.075, 0.13]) * (1 + 0.3 * n2)[:, None], 0.55, 0.0)
    A.lay(q("felt") * 1.0, np.array([0.055, 0.050, 0.055]) * (1 + 0.8 * n3)[:, None], 0.97, 0.0)
    A.lay(q("back") * 1.0, np.array([0.23, 0.225, 0.215]) * (1 + 0.25 * n1)[:, None], 0.6, 0.0)
    # silver tape: cloth under a skin, creased, grey with fingers along its edges
    t = q("tape", "tapeb")
    we = np.sin(l[:, 0] * TAU / 1.4) * np.sin(l[:, 1] * TAU / 1.4)
    cr = fbm(np.stack([l[:, 0], l[:, 1], l[:, 2] * 50], 1), (13, 5, 9), 41, 3, 0.6, 1)
    A.lay(t * 1.0, np.array([0.40, 0.405, 0.41]) * (1 + 0.22 * cr + 0.05 * we)[:, None], 0.40 + 0.15 * n2, 0.35)
    A.h += t * (0.035 * we + 0.35 * cr)
    A.lay(t * sm(18, 23, np.abs(l[:, 1]) + 3 * n3) * 0.75, (0.075, 0.066, 0.055), 0.8, 0.0)
    # pens
    for part, col in (("penblack", (0.028, 0.028, 0.031)), ("penred", (0.42, 0.022, 0.020)), ("nose", (0.30, 0.30, 0.30)), ("nib", (0.20, 0.010, 0.012))):
        A.lay(q(part) * 1.0, np.array(col) * (1 + 0.3 * n2)[:, None], 0.38 if part.startswith("pen") else 0.7, 0.0)
    lab = q("penblack", "penred") & (l[:, 2] > -52) & (l[:, 2] < 22) & (np.abs(l[:, 1] - 7) < 0.4)
    A.lay(lab * sm(-0.3, 0.0, n2) * 0.92, (0.66, 0.65, 0.62), 0.5, 0.0)
    A.lay(lab * (np.abs(l[:, 2] + 16) < 9) * (np.abs((l[:, 0] % TAU) - 3.1) < 1.3) * (np.sin(l[:, 2] * 1.7) > -0.2) * 0.85, (0.05, 0.05, 0.055), 0.5, 0.0)
    sh = q("shelf") & (A.n[:, 2] > 0.8)
    # ink dust on the shelf, mud on the feet and up the legs, dust on what faces up
    A.lay(sh * sm(0.0, 0.4, n2) * 0.35, (0.07, 0.065, 0.08), 0.85, 0.0)
    A.lay((~fc) * corner * 0.75, (0.050, 0.043, 0.035), 0.9, 0.0)
    A.lay((~fc) * (~q("tape")) * sm(0.55, 0.95, up) * np.clip(0.35 + 1.0 * n2, 0, 1) * 0.5, (0.26, 0.235, 0.20), 0.95, 0.0)
    foot = q("stand", "foot", "strap") * sm(330, 30, p[:, 2] + 150 * n2 + 60 * n3)
    A.lay(foot * np.clip(0.55 + 1.6 * fbm(p, 12, 61, 4), 0, 1), np.array([0.175, 0.128, 0.085]) * (1 + 0.5 * n3)[:, None], 0.94, 0.0)
    A.h += foot * 0.25 * n3
    # a ring of coffee on the shelf, and the drip that ran from it
    a, b = l[:, 0] - 4, l[:, 1] - 288
    rr = np.hypot(a, b) + 0.8 * n3
    A.lay(sh * np.exp(-((rr - 25.5) / 2.0) ** 2) * np.clip(0.75 + 1.2 * fbm(p, 30, 51), 0, 1) * 0.97, (0.070, 0.032, 0.012), 0.35, 0.0)
    A.lay(sh * sm(26, 23, rr) * 0.38, (0.16, 0.085, 0.040), 0.4, 0.0)
    A.lay(sh * np.exp(-((np.hypot(a - 5, b + 66) + 1.2 * n3 - 25) / 1.0) ** 2) * 0.62, (0.12, 0.06, 0.028), 0.4, 0.0)


def sample(im, x, y):
    """The picture at places (n,), in its own texels."""
    n = len(x)
    pad = -n % 1024
    X, Y = np.pad(x, (0, pad)).reshape(-1, 1024), np.pad(y, (0, pad)).reshape(-1, 1024)
    out = [cv2.remap(im, X[i:i + 8000], Y[i:i + 8000], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for i in range(0, len(X), 8000)]
    o = np.concatenate(out)
    return o.reshape((-1,) + o.shape[2:])[:n]


if __name__ == "__main__":
    if "face" in sys.argv:
        im, _ = writing(1.45)
        cv2.imwrite("/tmp/cordon/w/face.jpg", (np.clip(im, 0, 1) * 255).astype(np.uint8)[..., ::-1])
        sys.exit()
    A = K.Atlas(build(), 2048, name="Board", rays=28, far=90.0)
    paint(A)
    A.save("Board")
    A.fbx(O, "M_Cordon_Board")
    if "look" in sys.argv:
        K.stage(1.0, sun=1.2, floor=True)
        A.object(O, mat=K.textured("Board"))
        K.shoot("/tmp/cordon/w/Board.png", (2300, 600, 1650), (0, 0, 1000), 42, (860, 900), 12)
        K.shoot("/tmp/cordon/w/Board2.png", (620, 420, 1250), (40, 330, 1010), 40, (900, 640), 12)
