"""THE DROP - the car park in Keel Street: the things with something written on them. python3 blender/garage/td_garage_props.py

Pay machine with its taped note, barrier, height bar on its chains, tariff board, level sign, way out, switch off your engine, danger plates, the stair door and its
frame. Two sheets of textures, T_Garage_Props and T_Garage_Signs. Millimetres, X out towards whoever reads it, Y to his right, Z up; every maker and every council here is invented.
"""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_garage_lib as G

F, fbm, sm, rot = np.float32, G.fbm, G.sm, G.rot
rng = np.random.default_rng
GF = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-%s.ttf"
HAND = "/root/.fonts/ReenieBeanie.ttf"
PICS = {}                                                            # part: (picture, left, right, foot, head) in millimetres of the part's own Y and Z


def font(w, h):
    return ImageFont.truetype(GF % w if "/" not in w else w, int(h))


class Pic:
    def __init__(self, w, h, px, bg):
        self.k = px
        self.im = Image.new("RGB", (int(w * px), int(h * px)), bg)
        self.d = ImageDraw.Draw(self.im)

    def t(self, x, y, s, h, fill, w="Bold", a="mm"):
        self.d.text((x * self.k, y * self.k), s, font=font(w, h * self.k), fill=fill, anchor=a)

    def b(self, x0, y0, x1, y1, fill, r=0):
        q = [v * self.k for v in (x0, y0, x1, y1)]
        self.d.rounded_rectangle(q, r * self.k, fill=fill) if r else self.d.rectangle(q, fill=fill)

    def poly(self, P, fill):
        self.d.polygon([(x * self.k, y * self.k) for x, y in P], fill=fill)

    def arr(self):
        return np.asarray(self.im, F) / 255


BLACK, WHITE, YEL, RED, BLUE, CREAM = (22, 22, 23), (226, 224, 214), (219, 164, 24), (176, 30, 30), (26, 70, 118), (214, 207, 184)


def arrow(p, x, y, s, fill, turn=0):
    q = np.array([(-1, -.16), (.1, -.16), (.1, -.55), (1, 0), (.1, .55), (.1, .16), (-1, .16)]) * s
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p.poly([(x + a * c - b * n, y + a * n + b * c) for a, b in q], fill)


def pictures():
    p = Pic(540, 510, 4, CREAM)
    p.b(0, 0, 540, 62, BLUE)
    p.t(270, 33, "CAR PARK CHARGES", 40, WHITE)
    p.t(28, 118, "UP TO 1 HOUR", 34, BLACK, a="lm")
    p.t(512, 118, "90p", 52, BLACK, a="rm")
    for i, (a, b) in enumerate((("UP TO 2 HOURS", "1.80"), ("UP TO 4 HOURS", "3.60"), ("ALL DAY", "7.20"))):
        p.t(28, 170 + 40 * i, a, 26, BLACK, "Medium", "lm")
        p.t(512, 170 + 40 * i, b, 28, BLACK, "Medium", "rm")
    p.b(22, 286, 518, 290, BLACK)
    for i, s in enumerate(("1  PUT IN COINS: 10p 20p 50p", "2  PRESS GREEN FOR YOUR TICKET", "3  SHOW TICKET IN WINDSCREEN")):
        p.t(28, 318 + 34 * i, s, 25, BLUE, "SemiBold", "lm")
    p.b(22, 414, 518, 492, RED)
    p.t(270, 454, "NO CHANGE GIVEN", 46, WHITE)
    PICS["mplate"] = (p.arr(), -270, 270, 1010, 1520)
    p = Pic(620, 230, 4, BLUE)
    p.t(310, 118, "PAY HERE", 128, WHITE)
    PICS["mheadf"] = (p.arr(), -310, 310, 1560, 1790)
    p = Pic(180, 46, 6, (150, 148, 142))
    p.t(90, 15, "ORMEROD & TASKER LTD", 13, BLACK)
    p.t(90, 33, "METER WORKS  KEIGHLEY  TYPE 9", 9, BLACK, "Medium")
    PICS["mmaker"] = (p.arr(), -90, 90, 0, 46)
    p = Pic(297, 210, 6, (222, 221, 212))
    for i, (s, h, x, y) in enumerate((("OUT OF", 92, 128, 62), ("ORDER", 98, 150, 124), ("(use the one on B)", 40, 158, 180))):
        for dx, dy in ((0, 0), (0.7, 0.3), (-0.5, 0.6), (0.4, -0.6), (1.1, 0.8)):
            p.t(x + dx, y + dy, s, h, (26, 27, 48), HAND)
    PICS["note"] = (p.arr(), 0, 297, 0, 210)
    p = Pic(4700, 260, 1.6, YEL)
    p.t(2350, 134, "HEADROOM  2.0 m", 205, BLACK, "ExtraBold")
    for s in (0, 1):
        for i in range(8):
            x = 40 + i * 170
            q = [(x, 260), (x + 85, 260), (x + 215, 0), (x + 130, 0)]
            p.poly([(4700 - a if s else a, b) for a, b in q], BLACK)
    PICS["hboard"] = (p.arr(), -2350, 2350, 0, 260)
    p = Pic(900, 1300, 2.2, BLUE)
    p.b(14, 14, 886, 1286, WHITE, 24)
    p.b(24, 24, 876, 1276, BLUE, 18)
    p.b(60, 60, 330, 330, WHITE, 26)
    p.t(195, 197, "P", 270, BLUE, "Bold")
    p.t(370, 130, "KEEL STREET", 78, WHITE, a="lm")
    p.t(370, 215, "CAR PARK", 78, WHITE, a="lm")
    p.t(370, 290, "Levels A to D", 44, WHITE, "Medium", "lm")
    p.b(60, 380, 840, 386, WHITE)
    for i, (a, b) in enumerate((("Open", "7 am to 7 pm"), ("Sundays", "closed"), ("Per hour", "90p"), ("Headroom", "2.0 m"))):
        p.t(66, 450 + 82 * i, a, 56, WHITE, "Medium", "lm")
        p.t(836, 450 + 82 * i, b, 56, WHITE, "Bold", "rm")
    p.b(60, 760, 840, 766, WHITE)
    for i, s in enumerate(("Cars are left here at their owners' risk.", "Lock your car. Take your valuables.", "No caravans. No trailers. No ball games.", "Cars still here after 7 pm are locked in", "until the morning.")):
        p.t(66, 830 + 62 * i, s, 40, WHITE, "Regular", "lm")
    p.t(66, 1210, "Borough Engineer's Department", 34, WHITE, "Medium", "lm")
    PICS["tariff"] = (p.arr(), -450, 450, 0, 1300)
    p = Pic(900, 900, 2, CREAM)
    p.b(24, 24, 876, 876, BLUE, 10)
    p.b(40, 40, 860, 860, CREAM, 4)
    p.t(450, 372, "C", 640, BLUE, "ExtraBold")
    p.t(450, 770, "REMEMBER YOUR LEVEL", 66, BLUE, "Bold")
    PICS["level"] = (p.arr(), -450, 450, 0, 900)
    p = Pic(1000, 260, 2.5, CREAM)
    p.t(50, 134, "WAY OUT", 172, BLACK, "Bold", "lm")
    arrow(p, 895, 130, 72, BLACK, 0)
    PICS["wayout"] = (p.arr(), -500, 500, 0, 260)
    p = Pic(560, 380, 3, CREAM)
    p.b(12, 12, 548, 368, RED, 8)
    p.b(20, 20, 540, 360, CREAM, 6)
    p.t(280, 90, "SWITCH OFF", 84, RED)
    p.t(280, 180, "YOUR ENGINE", 84, RED)
    p.t(280, 270, "Fumes can kill in a", 40, BLACK, "Medium")
    p.t(280, 316, "closed space", 40, BLACK, "Medium")
    PICS["engine"] = (p.arr(), -280, 280, 0, 380)
    p = Pic(450, 600, 3, WHITE)
    p.b(14, 14, 436, 200, RED)
    p.t(225, 108, "DANGER", 104, WHITE)
    p.t(225, 262, "OPEN EDGE", 74, BLACK)
    p.t(225, 350, "UNSAFE", 74, BLACK)
    p.t(225, 424, "STRUCTURE", 74, BLACK)
    p.t(225, 520, "Do not pass this rope", 38, BLACK, "Medium")
    PICS["danger"] = (p.arr(), -225, 225, 0, 600)
    p = Pic(170, 170, 5, (150, 160, 158))
    p.d.ellipse([5 * v for v in (4, 4, 166, 166)], fill=BLUE)
    p.t(85, 58, "FIRE DOOR", 25, WHITE)
    p.t(85, 90, "KEEP", 32, WHITE)
    p.t(85, 122, "SHUT", 32, WHITE)
    PICS["disc"] = (p.arr(), -85, 85, 0, 170)
    p = Pic(330, 110, 4, CREAM)
    p.t(165, 57, "STAIRS", 80, BLACK)
    PICS["stairs"] = (p.arr(), -165, 165, 0, 110)


# ------------------------------------------------------------------ shapes
def bx(m, o, part, lo, hi, r=3.0, M=None, at=None, **k):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = (lo + hi) / 2
    if M is None:
        m.box(part, c, hi - lo, r, obj=o, **k)
    else:
        m.box(part, (0, 0, 0), hi - lo, r, M, at=M @ c + np.asarray(at if at is not None else 0, float), obj=o, **k)


def face(m, o, part, x, y0, y1, z0, z1, own=None, M=np.eye(3), at=(0, 0, 0), dens=1.0, bulge=None, n=(1, 1), back=False):
    """A printed face that looks along x. own: its own coordinates begin at (own y, own z)."""
    y, z = np.meshgrid(np.linspace(y0, y1, n[0] + 1), np.linspace(z0, z1, n[1] + 1), indexing="ij")
    X = np.full_like(y, x) if bulge is None else x + bulge(y, z)
    P = np.stack([X, y, z], -1)
    L = np.stack([-y if back else y, z, 0 * z], -1) if own is None else np.stack([y - y0 + own[0], z - z0 + own[1], 0 * z], -1)
    m.grid(part, P @ np.asarray(M).T + np.asarray(at, float), np.stack([y - y0, z - z0], -1), L, flip=back, obj=o, dens=dens, keep=True)


def machine(m, o="SM_Garage_PayMachine"):
    bx(m, o, "mfoot", (12, -285, 0), (300, 285, 92), 6, dens=0.4)
    bx(m, o, "mbody", (8, -310, 90), (318, 310, 1560), 9, dens=0.75)
    bx(m, o, "mhead", (4, -314, 1560), (343, 314, 1794), 7, skip=("x",), dens=0.7)
    face(m, o, "mheadf", 343, -310, 310, 1564, 1790, own=(-310, 1564), dens=0.8)
    face(m, o, "mplate", 319.5, -270, 270, 1010, 1520, dens=1.6)
    bx(m, o, "msteel", (318, 96, 872), (336, 214, 984), 3, dens=1.4)            # the coin slot
    bx(m, o, "msteel", (318, -205, 690), (352, 5, 828), 5, dens=1.1)              # the hood the ticket comes from
    bx(m, o, "msteel", (318, 92, 690), (346, 214, 798), 5, dens=1.1)              # and the cup for coins it does not like
    for y, part in ((-40, "mgreen"), (-120, "mred")):
        m.tube(part, [[318, y, 928], [331, y, 928]], 15, 20, obj=o, dens=1.6)
        m.lathe("msteel", [(23, 0), (23, 5), (17, 7)], 24, rot((0, 1, 0), 90), (318, y, 928), obj=o, dens=1.2)
    for z in (560, 220):
        m.tube("msteel", [[316, 268, z], [326, 268, z]], 13, 18, obj=o, dens=1.4)
    face(m, o, "mmaker", 319.4, -90, 90, 612, 658, own=(-90, 0), dens=2.0)
    r = rng(5)
    f = lambda y, z: 4 + 7 * np.sin((y + 160) / 300 * math.pi) * np.sin((z - 1185) / 210 * math.pi) + 34 * sm(70, 175, y) * sm(1290, 1190, z) + 1.5 * np.sin(y / 17 + z / 23)      # noqa: E731
    M = rot((1, 0, 0), -2.5)
    at = np.array([319.5, 0, 1290]) - M @ np.array([0, 0, 1290.0])
    face(m, o, "note", 0, -170, 127, 1185, 1395, own=(0, 0), M=M, at=at, dens=2.2, bulge=f, n=(18, 14))
    face(m, o, "noteb", -0.6, -170, 127, 1185, 1395, own=(0, 0), M=M, at=at, dens=0.4, bulge=f, n=(18, 14), back=True)
    for y, z, a in ((-160, 1388, 38), (118, 1386, -42), (-162, 1194, -36)):
        N = M @ rot((1, 0, 0), a + r.normal(0, 4))
        c = M @ np.array([0, y, z]) + at
        yy, zz = np.meshgrid(np.linspace(-46, 46, 7), np.linspace(-13, 13, 3), indexing="ij")
        P = np.stack([5.0 + 4.0 * np.cos(yy / 46 * 1.5) + 0 * zz, yy, zz], -1) @ N.T + c
        m.grid("tape", P, np.stack([yy, zz], -1), np.stack([yy, zz, 0 * zz], -1), obj=o, dens=1.4)


def barrier(m, o="SM_Garage_Barrier"):
    """X up the ramp; lowered, the arm would lie across the road along -Y; it stands open."""
    bx(m, o, "steel", (-230, -230, 0), (230, 230, 14), 3, dens=0.3)
    for x in (-190, 190):
        for y in (-190, 190):
            m.tube("bolt", [[x, y, 12], [x, y, 40]], 11, 6, obj=o, dens=0.5)
    bx(m, o, "bcab", (-175, -175, 14), (175, 175, 1010), 8, dens=0.6)
    bx(m, o, "bcab", (-188, -188, 1010), (188, 188, 1040), 8, dens=0.6)
    M = rot((1, 0, 0), 81.0)                                         # from lying along -Y up into the air
    p = np.array([222.0, 0, 905.0])
    m.tube("steel", [[170, 0, 905], [246, 0, 905]], 44, 20, obj=o, dens=0.5)
    Q = lambda P: np.asarray(P, float)                               # noqa: E731
    lo, hi = Q((-22, -3250, -52)), Q((22, 330, 52))

    def taper(P):
        q = P.copy()
        q[..., 2] *= 1 - 0.32 * np.clip(-P[..., 1] / 3250, 0, 1)
        return q
    m.box("barm", (lo + hi) / 2, hi - lo, 5, np.array([[1, 0, 0], [0, math.cos(math.radians(-81)), -math.sin(math.radians(-81))], [0, math.sin(math.radians(-81)), math.cos(math.radians(-81))]]), n=(1, 12, 1), deform=taper,
          at=np.array([[1, 0, 0], [0, math.cos(math.radians(-81)), -math.sin(math.radians(-81))], [0, math.sin(math.radians(-81)), math.cos(math.radians(-81))]]) @ ((lo + hi) / 2) + p, obj=o, dens=0.75)
    bx(m, o, "weight", (196, -60, 380), (250, 60, 600), 6, dens=0.5)
    del M


def heightbar(m, o="SM_Garage_HeightBar"):
    """Across the road at the ramp's foot; it reads from -X, so the face looks along X here and the piece is turned in place."""
    for s in (-1, 1):
        m.tube("gpost", [[0, s * 2950, 0], [0, s * 2950, 1300], [0, s * 2950, 2700]], 57, 20, obj=o, dens=0.35)
        bx(m, o, "steel", (-150, s * 2950 - 150, 0), (150, s * 2950 + 150, 14), 3, dens=0.35)
        for a in (-110, 110):
            for b in (-110, 110):
                m.tube("bolt", [[a, s * 2950 + b, 12], [a, s * 2950 + b, 38]], 10, 6, obj=o, dens=0.5)
    bx(m, o, "gpost", (-50, -3010, 2700), (50, 3010, 2800), 5, dens=0.35)
    M = rot((1, 0, 0), 1.3) @ rot((0, 0, 1), 3.0)
    at = np.array([0, 0, 2003.0])
    bx(m, o, "hedge", (-16, -2350, 0), (16, 2350, 260), 3, M, at, skip=("x", "-x"), dens=0.5)
    face(m, o, "hboard", 16, -2350, 2350, 0, 260, M=M, at=at, dens=0.75)
    face(m, o, "hboard", -16, -2350, 2350, 0, 260, M=M, at=at, dens=0.6, back=True)
    for s in (-1, 1):
        a, b = M @ np.array([0, s * 1700, 268]) + at, np.array([0, s * 1700, 2700.0])
        n = 11
        for i in range(n):
            c = a + (b - a) * (i + 0.5) / n
            t = np.linspace(0, math.tau, 15)
            h = np.linalg.norm(b - a) / n * 0.68
            q = np.stack([13 * np.cos(t), 0 * t, h * np.sin(t)], 1) @ rot((0, 0, 1), 90 * (i % 2) + 8 * i).T
            m.tube("chain", q + c, 3.4, 6, caps=False, obj=o, dens=0.8)


def sign(m, o, part, w, h, t=3.0, screws=True, dens=0.9, posts=False):
    face(m, o, part, t, -w / 2, w / 2, 0, h, dens=dens)
    bx(m, o, "sedge", (0, -w / 2, 0), (t, w / 2, h), 0.8, skip=("x",), dens=0.25)
    if screws:
        for y in (-w / 2 + 28, w / 2 - 28):
            for z in (28, h - 28):
                m.lathe("bolt", [(9, 0), (9, 1.5), (5, 4.0), (0.5, 4.6)], 12, rot((0, 1, 0), 90), (t, y, z), obj=o, dens=1.0)
    if posts:
        for y in (-w / 2 + 120, w / 2 - 120):
            m.tube("gpost", [[-42, y, -900], [-42, y, h + 60]], 38, 16, obj=o, dens=0.35)
            for z in (180, h - 180):
                bx(m, o, "steel", (-88, y - 60, z - 20), (0, y + 60, z + 20), 3, dens=0.4)


def door(m, o="SM_Garage_StairDoor"):
    """The frame in its opening (1.00 by 2.06 m), the leaf a hand's breadth open. The hinge is on the reader's left."""
    for y0, y1, z0, z1 in ((-500, -446, 0, 2060), (446, 500, 0, 2060), (-446, 446, 2006, 2060)):
        bx(m, o, "dframe", (-110, y0, z0), (6, y1, z1), 3, dens=0.5)
    A = rot((0, 0, 1), 13.0)
    h = np.array([-20.0, -444, 0])

    def leaf(part, lo, hi, r=2.5, **k):
        bx(m, o, part, lo, hi, r, A, h, **k)
    w, t, H = 884, 44, 1990
    for y0, y1, z0, z1 in ((0, 500, 10, H), (760, w, 10, H), (500, 760, 10, 780), (500, 760, 1780, H)):
        leaf("dleaf", (-t, y0, z0), (0, y1, z1), 1.0 if y0 in (500,) else 2.5, dens=0.75)
    for y0, y1, z0, z1 in ((494, 506, 774, 1786), (754, 766, 774, 1786), (494, 766, 774, 786), (494, 766, 1774, 1786)):
        leaf("dbead", (-t - 5, y0, z0), (5, y1, z1), 2.0, dens=0.7)
    leaf("dkick", (0, 30, 24), (1.6, w - 30, 250), 0.6, dens=0.8)
    leaf("dkick", (0, 786, 1000), (1.6, 862, 1330), 0.6, dens=1.2)
    m.tube("dhandle", np.array([[4, 824, 1010 + 0], [58, 824, 1022], [62, 824, 1060], [62, 824, 1270], [58, 824, 1308], [4, 824, 1320]]) @ A.T + h, 9.5, 14, obj=o, dens=1.0)
    face(m, o, "stairs", 1.6, 85, 415, 1500, 1610, own=(-165, 0), M=A, at=h, dens=1.3)
    face(m, o, "disc", 1.4, 165, 335, 1290, 1460, own=(-85, 0), M=A, at=h, dens=1.5)
    for z in (220, 1000, 1780):
        m.tube("steel", [[-14, -448, z], [-14, -448, z + 100]], 8, 12, obj=o, dens=0.8)
    # the arm of the closer, let go
    bx(m, o, "steel", (-75, 30, 1900), (-44, 260, 1956), 5, A, h, dens=0.5)


def build(name):
    m = G.Mesh(cut=1900)
    if name == "Props":
        machine(m)
        door(m)
        return m
    barrier(m)
    heightbar(m)
    sign(m, "SM_Garage_Sign_Tariff", "tariff", 900, 1300, 4, dens=0.9, posts=True)
    sign(m, "SM_Garage_Sign_Level", "level", 900, 900, 3, dens=0.75)
    sign(m, "SM_Garage_Sign_WayOut", "wayout", 1000, 260, 3, dens=0.9)
    sign(m, "SM_Garage_Sign_Engine", "engine", 560, 380, 2.5, dens=1.0)
    sign(m, "SM_Garage_Sign_Danger", "danger", 450, 600, 4, dens=1.0)
    return m


# ------------------------------------------------------------------ paint
def look_up(im, x, y):
    x, y = np.clip(x, 0, im.shape[1] - 1.001), np.clip(y, 0, im.shape[0] - 1.001)
    i, j = y.astype(int), x.astype(int)
    a, b = (y - i)[:, None], (x - j)[:, None]
    c = (im[i, j] * (1 - b) + im[i, j + 1] * b) * (1 - a) + (im[i + 1, j] * (1 - b) + im[i + 1, j + 1] * b) * a
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(F)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 42, 2, 5), fbm(p, 5, 3, 4)
    edge = sm(0.25, 0.80, 1 - A.rays(20, 9.0, inner=True, bias=0.25))
    for part, (_, y0, y1, z0, z1) in PICS.items():
        k = q(part)
        rim = np.minimum(np.minimum(l[:, 0] - y0, y1 - l[:, 0]), np.minimum(l[:, 1] - z0, z1 - l[:, 1]))
        edge = np.where(k, sm(16, 1, rim + 7 * n2), edge)
    edge = np.where(q("sedge", "tape"), 0.4, edge)
    dents = fbm(p, (170, 130, 150), 9, 3)
    run = fbm(p * np.array([1, 1, 0.05], F), 26, 11, 4) * 0.6 + fbm(p * np.array([1, 1, 0.03], F), 9, 12, 3) * 0.4
    up = np.clip(A.n[:, 2], 0, 1)
    one = np.ones(A.k, F)

    def coat(m, col, r, metal=0.0, vary=0.25, fine=0.12):
        A.lay(m * one, np.clip(np.array(col, F) * (1 + vary * n1 + fine * n3)[:, None], 0, 1), r + 0.10 * n2, metal)
    coat(q("mbody", "mhead"), G.srgb(46, 92, 116)[0] if G.srgb(1, 1, 1).ndim > 1 else G.srgb(46, 92, 116), 0.42)
    A.h += q("mbody") * dents * 0.7
    # the machine's two doors, cut into the paint of the body as grooves
    fr = q("mbody") & (A.n[:, 0] > 0.8)
    for z0, z1 in ((118, 670), (1000, 1532)):
        d = np.maximum(np.abs(p[:, 1]) - 286, np.maximum(z0 - p[:, 2], p[:, 2] - z1)) if z0 > 500 else np.maximum(np.abs(p[:, 1]) - 286, np.maximum(z0 - p[:, 2], p[:, 2] - 600))
        gr = fr * sm(2.0, 1.0, np.abs(d))
        A.lay(gr * 0.9, (0.012, 0.012, 0.012), 0.9)
        A.h -= gr * 1.2
    coat(q("mfoot"), (0.13, 0.125, 0.115), 0.85)
    coat(q("bcab"), G.srgb(196, 150, 30), 0.45)
    A.h += q("bcab") * dents * 0.9
    coat(q("dframe", "dbead"), G.srgb(96, 104, 98), 0.45)
    coat(q("dleaf"), G.srgb(38, 78, 66), 0.40)
    coat(q("sedge"), (0.38, 0.38, 0.37), 0.5, 0.6)
    coat(q("hedge"), G.srgb(190, 140, 24), 0.55)
    coat(q("weight"), (0.055, 0.056, 0.058), 0.6)
    st = q("steel", "bolt", "chain", "gpost", "msteel", "dkick", "dhandle")
    A.lay(st * one, np.array([0.33, 0.335, 0.335], F) * (1 + 0.3 * n1 + 0.2 * n3)[:, None], 0.46 + 0.12 * n2, 0.85)
    A.lay(q("mgreen") * one, (0.02, 0.20, 0.06), 0.35, 0.0)
    A.lay(q("mred") * one, (0.32, 0.02, 0.02), 0.35, 0.0)
    # printed faces
    for part, (im, y0, y1, z0, z1) in PICS.items():
        k = np.where(q(part))[0]
        if len(k):
            A.c[k] = look_up(im, (l[k, 0] - y0) / (y1 - y0) * im.shape[1] - 0.5, (z1 - l[k, 1]) / (z1 - z0) * im.shape[0] - 0.5) * 0.86
            A.r[k], A.me[k] = 0.42 + 0.12 * n2[k], 0.0
    A.lay(q("noteb") * one, (0.60, 0.59, 0.55), 0.8)
    paper = q("note", "noteb")
    A.lay(paper * np.clip(0.30 + 1.2 * n1 + 0.6 * sm(150, 40, l[:, 1]) * (0.6 + n2), 0, 1) * 0.42, (0.42, 0.36, 0.25), 0.8)       # it has been wet more than once
    A.r[paper] = 0.80
    A.h += paper * 0.35 * fbm(l, 40, 71, 3)
    t = q("tape")
    A.lay(t * one, np.array([0.34, 0.20, 0.085], F) * (1 + 0.3 * n2)[:, None], 0.32, 0.0)
    A.lay(t * sm(8, 13, np.abs(l[:, 1])) * 0.5, (0.09, 0.07, 0.05), 0.8)
    # the arm: red and white, 45 cm each
    s = -l[:, 1] / 450.0 + 0.2
    arm = q("barm")
    A.lay(arm * one, np.array([0.60, 0.59, 0.55], F) * (1 + 0.12 * n1)[:, None], 0.45)
    A.lay(arm * (np.floor(s) % 2 == 0), np.array(G.srgb(170, 34, 30), F) * (1 + 0.25 * n1)[:, None], 0.45)
    # dark places in the machine: the slot, the mouth of the hood, the cup
    for y0, y1, z0, z1, x in ((150, 160, 902, 954, 330), (-190, -10, 698, 753, 345), (106, 200, 700, 770, 340)):
        d = q("msteel") & (p[:, 0] > x) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] > z0) & (p[:, 2] < z1)
        A.lay(d * one, (0.010, 0.010, 0.010), 0.85, 0.0)
        A.h -= d * 2.0
    # sun has bleached what is printed, the rest is what hands, rain and fifty years do
    painted = q("mbody", "mhead", "mheadf", "bcab", "dleaf", "dframe", "dbead", "barm", "weight", "hedge", "hboard", "tariff", "level", "wayout", "engine", "danger")
    enamel = q("tariff", "level", "wayout", "engine", "mplate", "hboard", "danger", "mheadf")
    A.lay(enamel * np.clip(0.18 + 0.35 * n1, 0, 1) * 0.6, (0.50, 0.48, 0.42), 0.62)
    A.lay(painted * np.clip(0.28 + 0.55 * n1 + 0.25 * n2, 0, 1) * 0.55, (0.20, 0.195, 0.175), 0.72)
    # chips: along the edges and where a bumper went, primer, then steel, then rust out of it and down
    w = edge * 0.60 + 0.62 * fbm(p, 60, 31, 6, 0.6) + 0.12 * n3
    low = sm(700, 250, p[:, 2]) * q("mbody", "bcab", "dleaf", "dkick") * 0.13
    hit = q("hboard", "hedge") * 0.10 * sm(120, 0, l[:, 1]) + q("barm") * 0.03
    chip = painted * sm(0.50, 0.56, w + low + hit)
    A.lay(chip, np.array([0.105, 0.080, 0.062], F) * (1 + 0.5 * n3)[:, None], 0.75, 0.2)
    ru = painted * sm(0.44, 0.66, w + low + hit + 0.10 * n2)
    A.lay(chip * sm(-0.2, 0.25, n2), np.array([0.155, 0.060, 0.022], F) * (1 + 0.6 * n3)[:, None], 0.90, 0.0)
    A.h -= chip * 0.18
    im = A.img(ru)
    fall = im.copy()
    for _ in range(1):
        k = np.zeros((161, 1), F)
        k[:81, 0] = np.linspace(0, 1, 81) ** 2
        fall = cv2.filter2D(im, -1, k / k.sum() * 1.0)
        fall2 = cv2.filter2D(im, -1, (k / k.sum())[::-1])
    keep = A.get(np.maximum(fall, fall2))
    A.lay(painted * np.clip(keep * 2.4, 0, 1) * np.clip(0.4 + 1.6 * run, 0, 1) * 0.55, (0.19, 0.085, 0.035), 0.78)
    A.lay(st * (~q("dkick", "dhandle")) * sm(0.30, 0.55, w * 0.9 + 0.20 * n1 + 0.1) * 0.85, np.array([0.150, 0.066, 0.028], F) * (1 + 0.6 * n3)[:, None], 0.88, 0.05)
    # scratches
    sc = A.lines(5, 420, (12, 170), 1.0, 0.35) * np.clip(0.2 + 1.5 * n1, 0, 1)
    A.lay(painted * sc * 0.45, (0.30, 0.29, 0.27), 0.55, 0.0)
    A.h -= painted * sc * 0.05
    hb = q("hboard") & (l[:, 1] < 70)
    gouge = fbm(np.stack([l[:, 0] * 0.03, l[:, 1], l[:, 2]], 1), 9, 77, 3)
    A.lay(hb * sm(0.18, 0.35, gouge + 0.25 * fbm(l, 700, 78, 2)) * 0.9, (0.33, 0.32, 0.30), 0.5, 0.5)                       # roofs have been along it
    # dirt: from below, in the corners, in runs, and on whatever faces up
    A.lay(sm(0.75, 0.30, A.ao + 0.2 * n2) * 0.75, (0.030, 0.027, 0.022), 0.92, 0.0)
    A.lay(np.clip(run * 1.9 - 0.15, 0, 1) * (~paper) * 0.60, (0.055, 0.048, 0.037), 0.85, 0.0)
    A.lay(np.clip(0.30 + 0.8 * fbm(p, 90, 62, 5), 0, 1) * (~paper) * 0.30, (0.070, 0.062, 0.048), 0.86, 0.0)
    foot = q("mbody", "mfoot", "bcab", "dleaf", "dkick", "dframe") * sm(420, 20, p[:, 2] + 130 * n1 + 60 * n2)
    A.lay(foot * 0.70, np.array([0.070, 0.058, 0.042], F) * (1 + 0.6 * n3)[:, None], 0.93, 0.0)
    A.lay(sm(0.6, 0.95, up) * np.clip(0.55 + n2, 0, 1) * 0.75, (0.120, 0.108, 0.088), 0.95, 0.0)
    A.lay((q("mhead") & (up > 0.7)) * sm(0.15, 0.3, fbm(p, 30, 91, 4)) * 0.9, (0.52, 0.51, 0.47), 0.85, 0.0)                    # and a pigeon
    # hands: round the buttons, the slot, the door's pull
    for part, y, z, R in (("mbody", -60, 930, 190),):
        if R:
            A.lay(q(part) * sm(1.0, 0.2, np.hypot(p[:, 1] - y, p[:, 2] - z) / R + 0.4 * n2) * 0.35, (0.050, 0.043, 0.035), 0.5)
    A.r = np.clip(A.r, 0.12, 1.0)


if __name__ == "__main__":
    pictures()
    for name in sys.argv[1:] or ("Props", "Signs"):                  # two sheets: one would not fit into this machine's memory
        M = build(name)
        A = G.Atlas(M, 4096, 2048, gutter=5, rays=28, far=400.0, name=name)
        paint(A)
        A.save(name)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            A.fbx(o, name)
        del A, M
