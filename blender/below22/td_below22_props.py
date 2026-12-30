"""THE DROP - what Eli and Dr Shah carry down to the street below, and what people left there: mission 2.2.
python3 blender/below22/td_below22_props.py [Staff Level Camp Crack Left]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres, X towards whoever looks at the thing, Y to his right, Z up, the origin on the floor in the middle.
One set of textures a group: T_Below22_<group>_BC, _N, _ORM. Every maker, school and department here is invented. Seen from one to three metres by one head lamp: seams,
wear where hands and boots go, and limestone dust in the lowest twenty centimetres.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from td_below22_kit import DUST, F, FIRA, G, V3, bx, coat, dirt, export, fbm, look_up, noises, rot, save, sm, spline, strap, tint, unit

rng = np.random.default_rng

# ------------------------------------------------------------------ 1. the levelling staff
STAFF = ((12, 1130, 34, 62), (1130, 2080, 28, 52), (2080, 2992, 22, 43))      # from, to, deep, wide


def staff(m, o="SM_Below22_Staff"):
    for i, (z0, z1, d, w) in enumerate(STAFF):
        bx(m, o, "tube", (-d / 2, -w / 2, z0), (d / 2 - 1.6, w / 2, z1), 2.4, dens=1.0, n=(1, 1, 6))
        for s in (-1, 1):                                            # the ribs that keep the figures off the ground when it lies down
            bx(m, o, "rib", (d / 2 - 2.6, s * w / 2 - (4.2 if s > 0 else 0), z0), (d / 2 + 0.4, s * w / 2 + (0 if s > 0 else 4.2), z1), 1.0, dens=0.7)
        if i < 2:
            bx(m, o, "collar", (-d / 2 - 3.5, -w / 2 - 4, z1 - 40), (d / 2 + 2.6, w / 2 + 4, z1 + 6), 4.0, dens=0.9)
            m.tube("button", [[0, -w / 2 - 3, z1 - 17], [0, -w / 2 - 8.5, z1 - 17]], 7.5, 18, obj=o, dens=1.2)
            for x in (-6, 6):
                m.tube("screw", [[x, w / 2 + 3.6, z1 - 28], [x, w / 2 + 5.0, z1 - 28]], 2.6, 10, obj=o, dens=1.4)
    bx(m, o, "foot", (-22, -36, 0), (22, 36, 13), 2.0, dens=1.2)
    bx(m, o, "collar", (-13, -24, 2988), (13, 24, 3000), 3.0, dens=0.9)
    # the round level: an angle of sheet on the side of the second length, a black ring, a dome of glass
    bx(m, o, "plate", (-13, 26, 1262), (13, 28.4, 1311), 0.8, dens=1.2)
    bx(m, o, "plate", (-19, 26.5, 1286), (19, 68, 1288.4), 0.8, dens=1.2)
    for z in (1270, 1303):
        m.tube("screw", [[0, 28.0, z], [0, 30.6, z]], 4.0, 6, obj=o, dens=1.4)
    c = (0, 48, 1288.4)
    m.lathe("ring", [(17.5, 0), (18, 1), (18, 12), (16.8, 13.2), (14, 13.2), (13.6, 12.2)], 40, at=c, obj=o, dens=1.8)
    m.lathe("vial", [(13.7, 12.0), (9, 13.2), (0.01, 13.7)], 40, at=c, obj=o, dens=3.0)


def staff_face(px=4):
    """3 m of figures: ten centimetres are an E and its mirror image; black in the first and the third metre, red in the second."""
    W, H = 62 * px, 3000 * px
    pil = Image.new("RGB", (W, H), (226, 225, 219))
    d = ImageDraw.Draw(pil)

    def X(y):
        return int((31 + y) * px)
    for z0, z1, _, w in STAFF:
        h = w / 2 - 4.6
        for cm in range(int(z0 // 10), int(math.ceil(z1 / 10))):
            col = (24, 24, 26) if (cm // 100) % 2 == 0 else (178, 26, 30)
            k = cm % 10
            y0, y1 = H - (cm + 1) * 10 * px, H - cm * 10 * px - 1
            if k < 5:
                d.rectangle((X(-h), y0, X(-h * 0.60), y1), fill=col)
                if k % 2 == 0:
                    d.rectangle((X(-h), y0, X(-0.02 * h), y1), fill=col)
            else:
                d.rectangle((X(h * 0.60), y0, X(h), y1), fill=col)
                if k % 2 == 1:
                    d.rectangle((X(0.02 * h), y0, X(h), y1), fill=col)
        for dm in range(max(1, int(math.ceil(z0 / 100))), int(z1 // 100) + 1):
            if dm * 100 + 46 < z1:
                col = (24, 24, 26) if (dm // 10) % 2 == 0 else (178, 26, 30)
                big = 34 * px * min(1.0, h / 24)
                big *= min(1.0, h * 0.86 * px / ImageFont.truetype(FIRA % "ExtraBold", 100).getlength(str(dm)) * 100 / big)
                d.text(((31 + h * 0.50) * px, H - (dm * 100 + 25) * px), str(dm), font=ImageFont.truetype(FIRA % "ExtraBold", int(big)), fill=col, anchor="mm")
    return np.asarray(pil, F) / 255


def label(words, size, ground, ink, px=10, font="Medium"):
    """A strip of tape with letters pressed into it, as a picture. size: millimetres."""
    im = Image.new("RGB", (int(size[0] * px), int(size[1] * px)), ground)
    ImageDraw.Draw(im).text((size[0] * px / 2, size[1] * px * 0.52), words, font=ImageFont.truetype(FIRA % font, int(size[1] * px * 0.66)), fill=ink, anchor="mm")
    return np.asarray(im, F) / 255


def paint_staff(A):
    p, q = A.p, A.on
    n = n1, n2, n3 = noises(A, 160)
    edge = sm(0.25, 0.8, 1 - A.rays(20, 5.0, inner=True, bias=0.15))
    long_ = fbm(p * V3(1, 1, 0.02).astype(F), 6, 11, 4)
    coat(A, np.ones(A.k), (0.46, 0.465, 0.465), 0.46, 0.85, n=n)
    A.lay(np.clip(0.35 + 0.8 * long_, 0, 1) * 0.5, (0.30, 0.305, 0.305), 0.56, 0.7)
    coat(A, q("collar", "ring"), (0.028, 0.028, 0.030), 0.55, n=n)
    coat(A, q("button"), (0.40, 0.045, 0.030), 0.45, n=n)
    coat(A, q("foot"), (0.21, 0.205, 0.195), 0.55, 0.8, n=n)
    # the printed face
    im = staff_face()
    w = np.select([p[:, 2] < 1130, p[:, 2] < 2080], [62.0, 52.0], 43.0)
    f = q("tube") & (A.n[:, 0] > 0.75) & (np.abs(p[:, 1]) < w / 2 - 3.6)
    k = np.where(f)[0]
    A.c[k] = look_up(im, (p[k, 1] + 31) * 4 - 0.5, (3000 - p[k, 2]) * 4 - 0.5) * 0.80
    A.r[k], A.me[k] = 0.42, 0.0
    A.lay(f * np.clip(0.30 + 0.5 * n1, 0, 1) * 0.35, (0.52, 0.49, 0.40), 0.55)
    # where the lengths slide in each other the print has fine lines; at the foot and along the ribs it is gone
    slide = f * sm(0.18, 0.42, long_) * (p[:, 2] > 1130)
    A.lay(slide * 0.55, (0.42, 0.42, 0.41), 0.5, 0.4)
    gone = f * sm(0.50, 0.58, 0.62 * sm(260, 15, p[:, 2] + 60 * n1) + 0.42 * fbm(p, 24, 31, 6, 0.6) + 0.25 * sm(5, 1.0, w / 2 - 3.6 - np.abs(p[:, 1])) + 0.12)
    A.lay(gone, np.array([0.40, 0.40, 0.395], F) * (1 + 0.25 * n3)[:, None], 0.50, 0.8)
    A.h -= gone * 0.06
    # blue cloth tape wound round it where one holds it
    g = q("tube", "rib") & (p[:, 2] > 905) & (p[:, 2] < 1062)
    wind = ((p[:, 2] - 905 + 0.12 * p[:, 1] * np.sign(A.n[:, 0] + 1e-3)) / 19.0) % 1.0
    weave = np.sin(p[:, 2] * 5.2) * np.sin((p[:, 1] + p[:, 0]) * 5.2)
    A.lay(g * 1.0, tint(38, 66, 110) * (0.95 + 0.25 * n2 + 0.10 * weave)[:, None], 0.78, 0.0)
    A.h += g * (0.35 + 0.05 * weave - 0.30 * sm(0.10, 0.0, wind))
    A.lay(g * sm(0.14, 0.0, wind) * 0.7, (0.03, 0.035, 0.05), 0.9)
    A.lay(g * np.clip(0.25 + 1.1 * n2, 0, 1) * 0.5, (0.085, 0.080, 0.072), 0.62)
    # on the back: a strip of embossed tape, and the ghost of another label
    b = q("tube") & (A.n[:, 0] < -0.75)
    im = label("GEOGRAPHY  STAFF 2", (90, 9.6), (14, 46, 26), (214, 220, 214))
    t = b & (np.abs(p[:, 1]) < 4.8) & (np.abs(p[:, 2] - 780) < 45)
    k = np.where(t)[0]
    A.c[k] = look_up(im, (p[k, 2] - 735) * 10, (4.8 - p[k, 1]) * 10)
    A.r[k], A.me[k] = 0.35, 0.0
    A.h += t * 0.25
    g2 = b & (np.abs(p[:, 1] - 2) < 19) & (np.abs(p[:, 2] - 640) < 32)
    A.lay(g2 * np.clip(0.55 + 0.9 * fbm(p, 14, 41, 4), 0, 1) * 0.6, (0.30, 0.28, 0.23), 0.75, 0.0)
    # the vial: yellow-green spirit, a black circle, the bubble a little off
    v = q("vial")
    x, y = p[:, 0], p[:, 1] - 48
    A.lay(v * 1.0, (0.28, 0.33, 0.035), 0.12, 0.0)
    A.lay(v * np.exp(-((np.hypot(x, y) - 5.2) / 0.35) ** 2), (0.01, 0.01, 0.01), 0.15)
    rr = np.hypot(x - 1.4, y + 0.9)
    A.lay(v * sm(4.1, 3.7, rr), (0.50, 0.54, 0.22), 0.10)
    A.lay(v * np.exp(-((rr - 3.9) / 0.30) ** 2) * 0.8, (0.06, 0.07, 0.01), 0.15)
    # wear and dirt
    bare = q("collar", "ring") * sm(0.45, 0.62, edge * 0.6 + 0.6 * fbm(p, 16, 32, 5))
    A.lay(bare * 0.8, (0.13, 0.13, 0.13), 0.62)
    sc = A.lines(5, 900, (6, 90), 1.0, 0.2)
    A.lay(q("tube", "rib", "plate") * sc * 0.45, (0.56, 0.56, 0.55), 0.36, 0.8)
    A.lay(sm(500, 60, p[:, 2]) * sc * 0.6, (0.12, 0.115, 0.105), 0.7, 0.2)
    A.lay(np.clip(0.18 + 0.8 * fbm(p, 60, 62, 5) + 0.5 * long_, 0, 1) * 0.42, (0.075, 0.066, 0.052), 0.85, 0.0)
    dirt(A, n, 200)


# ------------------------------------------------------------------ 2. the optical level on its legs
def leg(m, o, a, foot):
    """Two slats with a third one sliding between them, a clamp with a wing screw, a steel shoe with a step for the boot."""
    a, foot = np.asarray(a, float), np.asarray(foot, float)
    d, L = unit(foot - a), np.linalg.norm(foot - a)
    out = unit(V3(foot[0], foot[1], 0))
    x = unit(out - d * (out @ d))                                    # away from the middle
    M = np.stack([x, np.cross(-d, x), -d], 1)                        # the leg's own z runs up it
    w = L * 0.60
    for s in (-1, 1):
        bx(m, o, "wood", (-9, s * 23 - 8, -w), (9, s * 23 + 8, 6), 2.5, M, a, dens=0.8, n=(1, 1, 5))
    bx(m, o, "wood", (-9, -14, -(L - 78)), (9, 14, -L * 0.42), 2.5, M, a, dens=0.8, n=(1, 1, 5))
    bx(m, o, "brass", (-13, -33, -w - 4), (13, 33, -w + 26), 2.0, M, a, dens=0.9)
    m.tube("screwb", np.array([[12, 0, -w + 11], [25, 0, -w + 11]]) @ M.T + a, 7, 16, obj=o, dens=1.2)
    for s in (-1, 1):
        bx(m, o, "screwb", (22, s * 10 - 6, -w + 6), (26, s * 10 + 6, -w + 18), 1.6, M, a, dens=1.2)
    bx(m, o, "brass", (-11.5, -33, -40), (11.5, 33, -14), 2.0, M, a, dens=0.8)
    m.tube("screwb", np.array([[0, -38, -26], [0, 38, -26]]) @ M.T + a, 5, 10, obj=o, dens=1.0)
    m.lathe("shoe", [(1.5, 0), (4, 14), (11, 46), (17.5, 52), (17.5, 96), (16, 98)], 18, M, foot, obj=o, dens=1.0)
    bx(m, o, "shoe", (12, -13, 56), (48, 13, 61), 1.4, M, foot, dens=1.0)


def level(m, o="SM_Below22_Level"):
    X90, Xm, Yp, Ym = rot((0, 1, 0), 90), rot((0, 1, 0), -90), rot((1, 0, 0), -90), rot((1, 0, 0), 90)
    z = 1420.0
    k = dict(obj=o, dens=1.35)
    m.lathe("yellow", [(25, 40), (25, 92), (28, 95), (28, 116), (26.5, 117.5), (24, 116)], 40, X90, (0, 0, z), **k)
    m.lathe("inside", [(24, 116), (23, 104)], 40, X90, (0, 0, z), **k)
    m.lathe("lens", [(23, 104), (13, 107.5), (0.01, 109)], 40, X90, (0, 0, z), obj=o, dens=1.8)
    m.lathe("grey", [(21, 45), (21, 74), (17, 77)], 36, Xm, (0, 0, z), **k)
    m.lathe("black", [(17, 77), (17, 92), (20.5, 94), (20.5, 113), (17, 121), (12, 121), (9, 116)], 36, Xm, (0, 0, z), **k)
    m.lathe("lens", [(9, 116), (5, 117), (0.01, 117.4)], 24, Xm, (0, 0, z), obj=o, dens=2.0)
    bx(m, o, "yellow", (-58, -33, z - 30), (56, 33, z + 33), 11, dens=1.3)
    bx(m, o, "grey", (-50, -37, z - 58), (48, 37, z - 25), 8, dens=1.3)
    bx(m, o, "black", (-34, -4, z + 32), (34, 4, z + 43), 1.6, dens=1.3)                    # the sight one points it with
    bx(m, o, "black", (28, -1.2, z + 42), (30, 1.2, z + 50), 0.5, dens=1.3)
    m.lathe("knob", [(9, 31), (9, 37), (18.5, 38), (19, 40), (19, 53), (17.5, 55), (0.01, 55.5)], 40, Yp, (6, 0, z - 2), **k)
    for x in (-26, 26):                                              # the slow motion, on both sides
        for M in (Yp, Ym):
            m.lathe("knob", [(5, 34), (5, 41), (9, 42), (9, 52), (8, 53), (0.01, 53)], 24, M, (x, 0, z - 44), **k)
    bx(m, o, "grey", (-46, -51, z - 6), (-14, -31, z + 20), 3, dens=1.3)                    # the bubble and the mirror one sees it in
    m.lathe("vial", [(9, 0), (5, 1.2), (0.01, 1.6)], 24, at=(-30, -41, z + 19.6), obj=o, dens=2.4)
    bx(m, o, "mirror", (-44, -1.2, 0), (-16, 1.2, 24), 0.8, rot((1, 0, 0), 38), (0, -50, z + 20), dens=1.3)
    m.lathe("black", [(56, 1344), (57, 1346), (57, 1360), (52, 1363)], 60, **k)             # the circle with its degrees
    m.lathe("grey", [(30, 1330), (44, 1332), (44, 1345)], 48, **k)
    m.lathe("grey", [(58, 1301), (61, 1303), (61, 1309), (58, 1311), (20, 1311.5)], 60, **k)
    for i in range(3):
        a = math.radians(30 + 120 * i)
        m.lathe("knob", [(5, 1308), (5, 1313), (13, 1314), (13.5, 1316), (13.5, 1326), (12, 1328), (5, 1328.5), (5, 1336)], 28, at=(42 * math.cos(a), 42 * math.sin(a), 0), **k)
    m.lathe("alu", [(20, 1262), (62, 1264), (72, 1270), (74, 1276), (74, 1292), (71, 1295), (58, 1296), (30, 1302)], 60, obj=o, dens=0.9)
    m.tube("brass", [[0, 0, 1225], [0, 0, 1266]], 9, 16, obj=o, dens=0.9)
    m.tube("knob", [[0, 0, 1206], [0, 0, 1230]], 15, 20, obj=o, dens=0.9)
    for deg, R, dz in ((4, 545, -6.0), (127, 505, 26.0), (242, 575, -22.0)):                # no ground is even
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        leg(m, o, (54 * c, 54 * s, 1272), (R * c, R * s, dz))
        bx(m, o, "alu", (-14, -11, 0), (14, 11, 26), 3, rot((0, 0, 1), deg), (58 * c, 58 * s, 1246), dens=0.8)
    # the strap that holds the legs together when it is carried, hanging by its rivet from the first one
    P = spline(np.array([[118, 26, 1085], [150, 36, 1040], [148, 42, 930], [122, 50, 800], [118, 56, 700], [146, 62, 640], [176, 60, 668], [168, 56, 720]]), 48)
    strap(m, o, "leather", P, np.stack([0.15 + 0 * P[:, 0], 1 + 0 * P[:, 0], 0.12 * np.sin(np.linspace(0, 3, len(P)))], 1), 21, 2.6, dens=0.9)
    for y0, y1, z0, z1 in ((-15, 15, -15, -11.5), (-15, 15, 11.5, 15), (-15, -11.5, -15, 15), (11.5, 15, -15, 15)):
        bx(m, o, "brass", (1.0, y0, z0), (4.2, y1, z1), 0.9, rot((0, 0, 1), 10), P[9], dens=1.2)


def wood(A, m, seed=5):
    """Ash that was varnished once: grey where the varnish has gone, dark where hands held it."""
    l = A.l + (A.isl[A.t][:, None] * F(13.7))
    g = fbm(l * V3(1, 1, 0.035).astype(F), 5.0, seed, 5, 0.6)
    g2 = fbm(l * V3(1, 1, 0.02).astype(F), 1.4, seed + 1, 3)
    A.lay(m * 1.0, np.clip(np.array([0.33, 0.185, 0.072], F) * (1 + 0.42 * g + 0.22 * g2)[:, None], 0.01, 1), 0.42 + 0.10 * g, 0.0)
    old = m * sm(0.02, 0.34, fbm(A.p, 90, seed + 2, 5) + 0.35 * g)
    A.lay(old * 0.85, np.array([0.235, 0.190, 0.140], F) * (1 + 0.40 * g + 0.25 * g2)[:, None], 0.80, 0.0)
    A.h += m * (0.05 * g2 + 0.10 * g)
    A.lay(m * np.clip(0.30 + 1.3 * fbm(A.p, 34, seed + 3, 5), 0, 1) * 0.55, (0.060, 0.045, 0.030), 0.72, 0.0)


def handled(A, n, ye, painted, w):
    """What hands and wet fields left on the instrument and its legs."""
    n1, n2, n3 = n
    p, q, r = A.p, A.on, rng(63)
    # fingers: greasy ovals with the lines of a finger in them, darker and smoother than the paint, most of them on its sides and round the eyepiece
    body = np.where(painted & (p[:, 2] > 1375))[0]
    for i in r.choice(body, 34, replace=False):
        c, N = p[i], A.n[i]
        a = unit(np.cross(N, r.normal(size=3)))
        b = np.cross(N, a)
        d = p - c
        near = painted & (np.abs(d @ N) < 5)
        u, v = d @ a, d @ b
        o = near * sm(1.0, 0.80, np.hypot(u / 9.5, v / 6.6) + 0.16 * n2) * r.uniform(0.45, 0.95)
        ring = 0.5 + 0.5 * np.sin(np.hypot(u + 3, v * 1.35) * math.tau / 1.55 + 0.7 * n2)
        A.lay(o * (0.18 + 0.24 * ring), (0.070, 0.052, 0.030), 0.30)
    # chalk dust in every corner that a cloth does not reach
    A.lay((~q("lens", "vial", "mirror")) * (p[:, 2] > 1180) * sm(0.66, 0.30, A.ao + 0.14 * n2) * 0.70, DUST * (0.85 + 0.2 * n3)[:, None], 0.96, 0.0)
    # its legs: varnish worn through to grey wood where they are carried and along the edges, scratched, and pale mud from the last field on the lowest thirty centimetres
    wo = q("wood")
    carry = sm(180, 40, np.abs(p[:, 2] - 860 + 60 * n1)) * 0.55
    bare = wo * sm(0.44, 0.52, w + 0.16 * carry + 0.10 * n1)
    gr = fbm(p * V3(1, 1, 0.05).astype(F), 5, 64, 4, 0.6)
    A.lay(bare * 0.88, np.array([0.235, 0.205, 0.160], F) * (1 + 0.35 * gr)[:, None], 0.90)
    A.lay(wo * (1 - bare) * 0.5, (0.215, 0.105, 0.036), 0.26)                                    # what is left of it shines
    low = 300 + 46 * n1 + 26 * n2
    f1, _, a = G.cells(p, 15.0, 65)
    a = a % 1.0
    legs = q("wood", "shoe", "alu", "screwb", "brass", "leather") & (p[:, 2] < 620)
    mud = legs * np.clip(sm(low, low * 0.62, p[:, 2]) * (0.74 + 0.5 * n2 + 0.3 * n3), 0, 1)
    spl = legs * sm(0.34, 0.22, f1) * (a < 0.75 * sm(560, 240, p[:, 2]))
    mud = np.maximum(mud, 0.9 * spl)
    A.lay(mud, np.array([0.330, 0.300, 0.245], F) * (1 + 0.16 * n2 + 0.16 * n3)[:, None], 0.97, 0.0)
    A.h += mud * (0.30 + 0.35 * n2 + 0.2 * n3)


def paint_level(A):
    p, l, q = A.p, A.l, A.on
    n = n1, n2, n3 = noises(A, 60)
    edge = sm(0.25, 0.8, 1 - A.rays(20, 5.0, inner=True, bias=0.15))
    coat(A, np.ones(A.k), (0.33, 0.335, 0.335), 0.5, 0.8, n=n)
    ye = q("yellow")
    coat(A, ye, tint(196, 160, 58), 0.46, vary=0.22, n=n)
    A.lay(ye * np.clip(0.35 + 0.8 * n1, 0, 1) * 0.55, (0.52, 0.44, 0.25), 0.66)                  # bleached on top
    coat(A, q("grey"), tint(124, 130, 130), 0.50, n=n)
    A.h += (ye | q("grey")) * 0.045 * fbm(p, 1.6, 15, 2)                                         # hammered paint
    coat(A, q("black", "knob", "inside"), (0.022, 0.022, 0.024), 0.48, n=n)
    ribs = np.sin(l[:, 0] * 46)
    side = q("knob") & (l[:, 1] > 7.5)
    A.h += side * 0.22 * ribs
    A.lay(side * (ribs < -0.2) * 0.4, (0.012, 0.012, 0.012), 0.8)
    coat(A, q("alu"), (0.40, 0.405, 0.40), 0.48, 0.85, n=n)
    coat(A, q("brass", "screwb"), (0.42, 0.29, 0.105), 0.42, 0.9, n=n)
    A.lay(q("brass", "screwb") * np.clip(0.55 + 0.9 * n2, 0, 1) * 0.75, (0.13, 0.090, 0.045), 0.62, 0.5)
    coat(A, q("shoe"), (0.26, 0.255, 0.25), 0.52, 0.85, n=n)
    A.lay(q("shoe") * sm(-0.1, 0.35, fbm(p, 18, 21, 5)) * 0.8, (0.135, 0.062, 0.028), 0.88, 0.05)
    wood(A, q("wood"))
    A.lay(q("mirror") * 1.0, (0.62, 0.64, 0.64), 0.08, 1.0)
    A.lay(q("mirror") * sm(-0.1, 0.4, n2) * 0.4, (0.20, 0.19, 0.17), 0.5, 0.2)
    A.lay(q("lens") * 1.0, (0.020, 0.012, 0.030), 0.05, 0.0)                                     # coated glass: violet, almost black
    A.lay(q("lens") * sm(0.15, 0.5, n1 + 0.4 * n2) * 0.12, (0.25, 0.23, 0.20), 0.4)
    v = q("vial")
    A.lay(v * 1.0, (0.26, 0.31, 0.04), 0.10)
    A.lay(v * sm(3.3, 2.9, np.hypot(p[:, 0] + 29.2, p[:, 1] + 41.6)), (0.48, 0.52, 0.22), 0.1)
    A.lay(v * np.exp(-((np.hypot(p[:, 0] + 30, p[:, 1] + 41) - 4.4) / 0.3) ** 2), (0.01, 0.01, 0.01), 0.2)
    # degrees on the circle
    c = q("black") & (p[:, 2] > 1345) & (p[:, 2] < 1361)
    a = np.degrees(np.arctan2(p[:, 1], p[:, 0])) % 360
    tick = (np.abs((a % 10) - 5) > 4.75) & (p[:, 2] < 1353) | (np.abs((a % 2) - 1) > 0.82) & (p[:, 2] < 1349.5)
    A.lay(c * tick * 0.8, (0.60, 0.60, 0.56), 0.5)
    # a strip of embossed tape on its right side, and on the left a sticker nobody reads any more
    im = label("GEOG. DEPT.  1", (56, 8.2), (120, 18, 16), (226, 220, 212))
    t = ye & (A.n[:, 1] > 0.8) & (np.abs(p[:, 0] + 26) < 28) & (np.abs(p[:, 2] - 1440) < 4.1)
    k = np.where(t)[0]
    A.c[k] = look_up(im, (2 - p[k, 0]) * 10, (1444.1 - p[k, 2]) * 10)
    A.r[k] = 0.35
    A.h += t * 0.25
    t = ye & (A.n[:, 1] < -0.8) & (np.abs(p[:, 0] - 22) < 19) & (np.abs(p[:, 2] - 1428) < 12)
    A.lay(t * np.clip(0.75 + 0.5 * n2, 0, 1), (0.50, 0.48, 0.42), 0.7)
    A.h += t * 0.08
    # leather: cracked across, polished where it is pulled through, dark holes, a line of stitches along either side
    le = q("leather")
    cr = fbm(l * V3(1, 0.35, 1).astype(F), 5, 51, 4, 0.6, 1)
    A.lay(le * 1.0, np.array([0.120, 0.052, 0.021], F) * (1 + 0.45 * n2 + 0.3 * cr)[:, None], 0.52 - 0.12 * cr, 0.0)
    A.h += le * 0.12 * cr
    hole = le & (np.hypot((l[:, 0] % 28) - 14, l[:, 1]) < 2.3) & (l[:, 0] > 330)
    A.lay(hole * 1.0, (0.008, 0.006, 0.005), 0.9)
    A.lay(le * np.exp(-((np.abs(l[:, 1]) - 8.4) / 0.35) ** 2) * (np.sin(l[:, 0] * 1.9) > -0.35) * 0.7, (0.42, 0.36, 0.25), 0.8)
    # paint chipped to the metal along the edges
    w = edge * 0.62 + 0.60 * fbm(p, 20, 31, 6, 0.6) + 0.12 * n3
    paint_ = ye | q("grey", "black")
    round_ = sm(0.24, 0.52, 1 - A.rays(28, 17.0, inner=True, bias=0.4))                          # the housing's corners are too round for the other measure
    w = np.where(ye | q("grey"), np.maximum(w, round_ * 0.50 + 0.50 * fbm(p, 24, 32, 6, 0.62) + 0.10 * n3), w)
    faded = ye * sm(0.36, 0.50, w)
    A.lay(faded * 0.35, (0.56, 0.49, 0.32), 0.60)                                                # rubbed thin before it goes
    prime = paint_ * sm(0.465, 0.490, w)                                                         # first the primer shows, grey-red, and then the metal in the middle of it
    A.lay(prime, np.where(ye[:, None], (0.205, 0.120, 0.090), (0.17, 0.165, 0.155)) * (1 + 0.2 * n3)[:, None], 0.74, 0.0)
    A.h -= prime * 0.07
    chip = paint_ * sm(0.540, 0.565, w)
    A.lay(chip, np.array([0.40, 0.395, 0.38], F) * (1 + 0.25 * n3)[:, None], 0.38, 0.9)
    A.h -= chip * 0.08
    A.lay(chip * sm(0.0, 0.45, n2) * 0.5, (0.16, 0.12, 0.085), 0.7, 0.3)
    A.lay(q("knob") * sm(0.45, 0.62, w) * 0.7, (0.30, 0.29, 0.27), 0.42, 0.8)
    sc = A.lines(8, 700, (5, 60), 1.0, 0.25)
    A.lay((ye | q("grey", "alu", "wood")) * sc * 0.45, (0.50, 0.48, 0.42), 0.55, 0.1)
    glass = q("lens", "vial", "mirror")
    A.lay(np.clip(0.15 + 0.9 * fbm(p, 40, 62, 5), 0, 1) * (~glass) * 0.42, (0.070, 0.060, 0.046), 0.82, 0.0)
    handled(A, n, ye, paint_, w)
    dirt(A, n, 200, but=glass)


GROUPS = {"Staff": (staff, paint_staff, 2048, 2048, 60.0), "Level": (level, paint_level, 2048, 2048, 60.0)}
try:
    import td_below22_soft                                           # the tarpaulin, the sleeping bags and what people left
    GROUPS.update(td_below22_soft.GROUPS)
except ImportError:
    pass
try:
    import td_below22_crack                                          # the ridge in the street
    GROUPS.update(td_below22_crack.GROUPS)
except ImportError:
    pass

if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far = GROUPS[g][:5]
        M = G.Mesh(cut=GROUPS[g][5] if len(GROUPS[g]) > 5 else 1600)  # one long strap would decide how fine all the rest can be
        make(M)
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        save(A, g)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                export(A, o, g)
        del A, M
