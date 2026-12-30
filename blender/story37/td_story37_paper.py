"""THE DROP - mission 3.7: the three sheets with a sentence each, the council's letter, the paper cup. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

Sheets and letter lie on z = 0 round the origin, their faces up; the top of the writing is towards +x: whoever reads them looks along +x."""
import math

import cv2
import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, sm
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Story37_"
TYPE = "/usr/share/fonts/X11/Type1/c0419bt_.pfb"                     # the face of a typewriter
A3, A4 = (420.0, 297.0), (210.0, 297.0)
STRIP = 18.0                                                         # millimetres below (or beside) the page in its texture: the back of the paper


# ------------------------------------------------------------------ the three sheets
def page(m, o, W, H, lift, nu, nv):
    """A sheet of paper: W to the reader's right, H away from him. lift(u, v) from -1 to 1 -> how far a point has come (right, away, up)."""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    D = lift(u, v)
    X, Y, Z = u * W / 2 + D[0], v * H / 2 + D[1], D[2]
    P = np.stack([Y, -X, Z], -1)
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    n = n * np.sign(n[..., 2:3].mean())
    P[..., 2] += 0.25 - min(0.0, P[..., 2].min())
    uv = np.stack([(u + 1) * W / 2, (v + 1) * H / 2], -1)
    L = np.concatenate([uv, np.zeros(uv.shape[:2] + (1,))], -1)
    m.grid("page", P + n * 0.09, uv, L, flip=False, obj=o, smooth=80)
    m.grid("back", P - n * 0.09, uv, L, flip=True, obj=o, smooth=80)


def curl(u, v, su, sv, at, R, cap):
    """A corner that has rolled up: how far along the diagonal it starts, how tight."""
    d = np.clip((su * u + sv * v) / 2 - at, 0, None) * 230.0
    a = np.minimum(d / R, cap)
    s = R * np.sin(a) + np.maximum(d - cap * R, 0) * math.cos(cap) - d
    return su * s * 0.7, sv * s * 0.7, R * (1 - np.cos(a)) + np.maximum(d - cap * R, 0) * math.sin(cap)


def sheet_lift(u, v):
    x, y = u * 210, v * 148
    Q = np.stack([x, y, 0 * x], -1).reshape(-1, 3).astype(F)
    z = 1.6 * fbm(Q, 170, 3, 2).reshape(u.shape) + 0.9 * (1 - np.abs(u)) * (1 + np.cos(3.0 * u))
    a = curl(u, v, 1, 1, 0.70, 42.0, 1.25)
    b = curl(u, v, -1, -1, 0.80, 34.0, 0.95)
    c = curl(u, v, -1, 1, 0.90, 60.0, 0.5)
    return a[0] + b[0] + c[0], a[1] + b[1] + c[1], z + a[2] + b[2] + c[2] + 1.6


def lay_page(W, H, turned):
    """How such a page lies in its texture: the front as large as it can, the back in a strip."""
    def pack(isl, w, h, gutter=0):
        for i in isl:
            q = i["UV"] / [W, H]
            if turned:                                               # the strip stands at the right
                q = q * [W, 1] / [W + STRIP, 1] if i["part"] == "page" else np.stack([(W + 2 + q[..., 0] * (STRIP - 4)) / (W + STRIP), q[..., 1]], -1)
            else:                                                    # or lies along the foot
                q = np.stack([q[..., 0], (STRIP + q[..., 1] * H) / (H + STRIP)], -1) if i["part"] == "page" else np.stack([q[..., 0], (2 + q[..., 1] * (STRIP - 4)) / (H + STRIP)], -1)
            i.update(tex=q, mmpp=W / w if not turned else H / h)
        return w / W if not turned else h / H
    return pack


SAID = {1: (("Somebody is letting", 26, 92), ("the lake under this", 22, 166), ("town run out.", 30, 240)), 2: (("They knew before", 24, 120), ("the street went.", 34, 204)),
        3: (("And they'd rather", 28, 118), ("nobody looked.", 52, 206))}


def paint_sheet(k):
    def paint(A):
        W, H = A3
        x, y = A.l[:, 0], H - A.l[:, 1]                              # from the left, from the top
        Q = np.stack([x, y, 0 * x + 900 * k], 1).astype(F)
        n1, n2, n3 = fbm(Q, 150, 1, 4), fbm(Q, 30, 2, 4), fbm(Q, 1.4, 3, 4)
        A.lay(np.ones(A.k), np.array([0.700, 0.692, 0.660], F) * (1 + 0.02 * n1 + 0.015 * n2 + 0.02 * n3)[:, None], 0.82)
        A.h += 0.012 * n3 + 0.10 * n2
        page_ = A.on("page")
        r = rng(40 + k)
        px = 5.0
        im = np.zeros((int(H * px), int(W * px)), F)
        for j, (text, x0, y0) in enumerate(SAID[k]):
            pencil(im, px, text, x0 + r.normal(0, 2), y0 + r.normal(0, 2), (43.0, 46.0, 46.0)[k - 1], 370 + 10 * k + j, 6.4, 0.90, gap=0.075, rise=0.022 + 0.012 * r.normal(), fours=0.0)
        soft = cv2.GaussianBlur(im, (0, 0), 1.1)
        w = np.zeros(A.k, F)
        q = np.where(page_)[0]
        w[q] = read(soft, px, x[q], y[q])
        w = sm(0.30, 0.62, w + 0.10 * n3)                            # felt: a sharp edge that the paper draws out a little
        twice = np.zeros(A.k, F)
        twice[q] = read(cv2.GaussianBlur(im, (0, 0), 3.0), px, x[q], y[q])
        dry = fbm(np.stack([x * 0.35, y * 2.2, 0 * x], 1).astype(F), 9, 7 + k, 4)
        A.lay(w * np.clip(0.965 + 0.05 * n3 - 0.60 * np.clip(dry - 0.24, 0, 1) * (twice < 0.93), 0.70, 0.99), (0.009, 0.009, 0.012), 0.55)
        A.lay(page_ * sm(0.05, 0.5, twice) * (1 - w) * 0.10, (0.30, 0.29, 0.33), 0.82)
        # hands, the table's dust, dents
        A.lay(sm(0.12, 0.5, n1 + 0.5 * n2) * 0.16, (0.40, 0.375, 0.325), 0.84)
        rim = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
        A.lay(sm(5, 0, rim + 3 * n2) * 0.35, (0.36, 0.335, 0.285), 0.85)
        for _ in range(7):
            c = (r.uniform(20, W - 20), r.choice([r.uniform(4, 22), H - r.uniform(4, 22)]))
            d = np.hypot((x - c[0]) / 8, (y - c[1]) / 11)
            A.lay(page_ * sm(1.1, 0.6, d + 0.3 * n2) * np.clip(0.4 + n2 + 0.6 * n3, 0, 1) * r.uniform(0.15, 0.45), (0.24, 0.215, 0.175), 0.84)
        for _ in range(4):                                           # dents where it was held
            c, a = V3(r.uniform(40, W - 40), r.uniform(40, H - 40), 0), r.uniform(0, PI)
            t, s = (x - c[0]) * math.cos(a) + (y - c[1]) * math.sin(a), -(x - c[0]) * math.sin(a) + (y - c[1]) * math.cos(a) + 0.004 * ((x - c[0]) ** 2 + (y - c[1]) ** 2) ** 0.5
            A.h += 0.5 * np.exp(-(s / 2.2) ** 2) * sm(34, 8, np.abs(t))
        if k == 3:                                                   # it was folded once, on the way up
            A.h -= 0.35 * np.exp(-((x - W / 2 - 1.5 * n1) / 0.8) ** 2)
            A.lay(np.exp(-((x - W / 2 - 1.5 * n1) / 1.2) ** 2) * 0.30, (0.42, 0.40, 0.355), 0.84)
        if k == 2:                                                   # the cup has stood on it, twice
            for cx, cy, R, much, seed in ((338.0, 62.0, 39.0, 0.95, 3), (331.0, 71.0, 39.0, 0.35, 5)):
                th = np.arctan2(y - cy, x - cx)
                q3 = np.stack([30 * np.cos(th), 30 * np.sin(th), 0 * th + seed * 50], 1).astype(F)
                a1, a2 = fbm(q3, 22, seed, 3), fbm(q3, 7, seed + 1, 3)
                d = np.hypot(x - cx, y - cy) - R - 0.8 * a1
                wide = 1.3 + 1.1 * np.clip(0.5 + a1, 0, 1)
                ring = np.exp(-(d / wide) ** 2) * np.clip(0.62 + 1.1 * a1 + 0.5 * a2, 0.04, 1) + 0.75 * np.exp(-((d - wide * 0.9) / 0.35) ** 2) * np.clip(0.5 + a1, 0, 1)
                A.lay(page_ * ring * much, (0.225, 0.125, 0.050), 0.70)
                A.lay(page_ * sm(0.5, -2, d) * 0.05 * much, (0.35, 0.24, 0.13), 0.8)
            for dx, dy, R in ((47, 30, 3.4), (56, 37, 1.6), (39, 49, 1.1)):
                d = np.hypot(x - 338 - dx, y - 62 - dy) + 0.5 * n2
                A.lay(page_ * (0.45 * sm(R, R - 0.6, d) + 0.5 * np.exp(-((d - R) / 0.35) ** 2)), (0.235, 0.135, 0.055), 0.70)
        A.a[:] = 1
    return paint


# ------------------------------------------------------------------ the letter
def letter_lift(u, v):
    """Folded twice: the two folds still stand up a little, and it does not lie flat."""
    H = A4[1]
    y = v * H / 2
    f1, f2 = H / 6, -H / 6
    a1, a2 = math.radians(9.0), math.radians(7.0)
    soft = lambda q: 0.5 * (q + np.sqrt(q * q + 9.0))                # noqa: E731
    up, dn = soft(y - f1), soft(f2 - y)
    x = u * A4[0] / 2
    Q = np.stack([x, y, 0 * x], -1).reshape(-1, 3).astype(F)
    z = 5.0 - 0.075 * (soft(y - f2) - soft(y - f1)) + math.sin(a1) * up + math.sin(a2) * dn * 0.8 + 0.8 * fbm(Q, 120, 5, 2).reshape(u.shape)
    z += 0.7 * np.exp(-((y - f1) / 2.0) ** 2) + 0.7 * np.exp(-((y - f2) / 2.0) ** 2)
    c = curl(u, v, 1, -1, 0.88, 30.0, 0.8)
    return c[0], -(1 - math.cos(a1)) * up + (1 - math.cos(a2)) * dn + c[1], z + c[2]


LETTER = ["Dr P. Shah", "Survey hut, Low Bank", "", "Our ref: HPS/V/0114                      By hand, 4.10 p.m.", "", "", "Dear Dr Shah,", "", "PERMIT TO ENTER THE VOID AT LOW BANK, No. 0114", "",
          "The permit to enter the void at Low Bank is withdrawn from", "six o'clock this evening.", "",
          "No person who is named on it, and nobody who acts for them,", "may go below the level of the road after that hour. Ropes,", "lights, instruments and stores that are left in the void will",
          "be removed by the Council's contractor without further notice.", "",
          "Your request of yesterday for the record of the water level", "beneath the town has been noted. It has no bearing on this", "decision, for which the Council need not give a reason.", "",
          "Please return the original of the permit to this office by", "noon tomorrow.", "", "Yours sincerely,", "", "", "", "for the Borough Engineer"]


def stamp(px):
    """A rubber stamp, 62 x 34: the office, the word, somebody's initials."""
    im = np.zeros((int(34 * px), int(62 * px)), F)
    for a, w in ((1.0, 0.9), (2.7, 0.35)):
        cv2.rectangle(im, (int(a * px), int(a * px)), (int((62 - a) * px), int((34 - a) * px)), 1.0, max(1, int(w * px)))
    words(im, px, "GRAYBRIDGE BOROUGH COUNCIL", 31, 8.4, 3.7, FIRA % "SemiBold", "ms")
    words(im, px, "WITHDRAWN", 31, 20.0, 10.6, FIRA % "Bold", "ms", gap=0.35)
    words(im, px, "Highways and Public Safety", 31, 28.2, 3.7, FIRA % "Regular", "ms")
    return im


def paint_letter(A):
    W, H = A4
    x, y = A.l[:, 0], H - A.l[:, 1]
    Q = np.stack([x, y, 0 * x], 1).astype(F)
    n1, n2, n3 = fbm(Q, 110, 1, 4), fbm(Q, 24, 2, 4), fbm(Q, 1.1, 3, 4)
    page_ = A.on("page")
    A.lay(np.ones(A.k), np.array([0.690, 0.680, 0.640], F) * (1 + 0.02 * n1 + 0.02 * n2 + 0.02 * n3)[:, None], 0.80)
    A.h += 0.010 * n3 + 0.06 * n2
    q = np.where(page_)[0]
    px = 9.0
    put = lambda im: np.bincount(q, read(im, px, x[q], y[q]), A.k).astype(F)          # noqa: E731
    head, line = np.zeros((int(H * px), int(W * px)), F), np.zeros((int(H * px), int(W * px)), F)
    words(head, px, "GRAYBRIDGE BOROUGH COUNCIL", W / 2, 22.5, 7.0, FIRA % "SemiBold", "ms", gap=0.35)
    words(head, px, "Highways and Public Safety     Town Hall, Graybridge", W / 2, 29.0, 3.7, FIRA % "Regular", "ms", gap=0.10)
    head[int(33.0 * px):int(33.5 * px), int(22 * px):int((W - 22) * px)] = 1
    words(head, px, "Page 1 of 2", W / 2, H - 11, 3.2, FIRA % "Regular", "ms")
    A.lay(put(head) * np.clip(0.94 + 0.4 * n3, 0, 1), (0.028, 0.040, 0.075), 0.70)
    r = rng(12)
    for j, text in enumerate(LETTER):                                # typed: every letter struck by itself, some harder than others, a line that is not quite straight
        y0 = 46.0 + 7.0 * j * 1.0
        for i, ch in enumerate(text):
            if ch != " ":
                words(line, px, ch, 24.0 + 2.54 * i + r.normal(0, 0.04), y0 + r.normal(0, 0.06) + 0.002 * i, 4.25, TYPE, "ls", bold=0.035)
    ink = put(line)
    A.lay(ink * np.clip(0.80 + 0.9 * n3 + 0.35 * n2, 0.35, 0.97), (0.022, 0.022, 0.027), 0.72)
    A.h -= ink * 0.035
    sig = np.zeros_like(line)                                        # a signature that nobody can read
    t = np.linspace(0, 1, 420)
    X = 25 + 46 * t + 2.2 * np.sin(31 * t) + 1.2 * np.sin(58 * t + 1)
    Y = 46.0 + 7.0 * 27.0 - 5.5 * np.exp(-((t - 0.10) / 0.06) ** 2) - 3.0 * np.sin(43 * t) * np.exp(-1.5 * t) * (t > 0.10) + 2.5 * t
    cv2.polylines(sig, [(np.stack([X, Y], 1) * px * 16).astype(np.int32)], False, 1.0, 4, cv2.LINE_AA, 4)
    A.lay(put(cv2.GaussianBlur(sig, (0, 0), 0.7)) * 0.92, (0.020, 0.030, 0.110), 0.60)
    st = stamp(px)
    a = math.radians(-9.0)
    dx, dy = x - 142.0, y - 226.0
    s_ = np.zeros(A.k, F)
    s_[q] = read(st, px, (math.cos(a) * dx + math.sin(a) * dy)[q] + 31, (-math.sin(a) * dx + math.cos(a) * dy)[q] + 17)
    A.lay(s_ * np.clip(0.55 + 1.2 * n2 + 0.8 * n3 + 0.35 * sm(20, -20, dx), 0.08, 0.92), (0.330, 0.030, 0.045), 0.72)
    for fy, dark in ((H / 3, 0.40), (2 * H / 3, 0.46)):              # the folds: the fibre broken, a little dirt in it
        d = y - fy - 0.35 * n1
        A.lay(np.exp(-(d / 0.42) ** 2) * dark * np.clip(0.8 + n2, 0, 1), (0.33, 0.305, 0.255), 0.86)
        A.lay(np.exp(-(d / 3.5) ** 2) * 0.10, (0.45, 0.425, 0.37), 0.84)
        A.h += 0.12 * np.exp(-(d / 0.6) ** 2)
    rim = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    A.lay(sm(4, 0, rim + 2.5 * n2) * 0.35, (0.38, 0.355, 0.30), 0.85)
    A.lay(sm(0.10, 0.5, n1 + 0.6 * n2) * 0.16, (0.42, 0.395, 0.34), 0.84)
    for cx, cy, tone in ((16.0, 214.0, 0.5), (196.0, 96.0, 0.35), (190.0, 281.0, 0.45)):     # thumbs that had held a rope before
        d = np.hypot((x - cx) / 8.5, (y - cy) / 12)
        A.lay(page_ * sm(1.1, 0.55, d + 0.3 * n2) * np.clip(0.45 + 1.1 * n2 + 0.6 * n3, 0, 1) * tone, (0.20, 0.172, 0.130), 0.84)
    for cx, cy, R in ((60.0, 262.0, 6.5), (71.0, 270.0, 3.0)):       # rain
        d = np.hypot(x - cx, y - cy) + 0.9 * n2
        A.lay(page_ * (0.10 * sm(R, R - 1, d) + 0.25 * np.exp(-((d - R) / 0.5) ** 2)), (0.42, 0.39, 0.32), 0.82)
        A.h += page_ * 0.10 * sm(R, 0, d) * (0.5 + n2)


# ------------------------------------------------------------------ the cup
def cup(m, o=N_ + "Cup"):
    k = dict(obj=o)
    r = lambda z: 29.5 + 15.0 * z / 112.0                            # noqa: E731
    sag = lambda P: P + np.stack([0.9 * np.sin(P[..., 2] / 40) * (P[..., 1] / 45), 0 * P[..., 0], 0 * P[..., 0]], -1)          # noqa: E731
    n0 = len(m.isl)
    m.lathe("cup", [(r(3) - 1.8, 6.0), (r(3) - 1.6, 0.4), (r(0) - 0.2, 0.0), (r(0), 0.8)] + [(r(z), z) for z in (8, 20, 30)], 64, dens=1.6, smooth=40, **k)
    m.lathe("cup", [(r(z), z) for z in (28, 50, 70, 92, 104, 110.5)], 64, dens=2.0, smooth=40, **k)
    m.lathe("under", [(0.01, 6.0), (r(3) - 1.8, 6.0)], 48, dens=0.5, **k)
    m.lathe("sleeve", [(r(27) + 0.3, 26.8), (r(27) + 1.5, 27.0)] + [(r(z) + 1.6, z) for z in (30, 45, 60, 75, 86)] + [(r(87) + 1.5, 87.0), (r(87) + 0.3, 87.2)], 64, dens=2.0, smooth=40, **k)
    m.lathe("lid", [(r(104) + 0.5, 103.6), (r(104) + 1.9, 103.8), (r(106) + 2.5, 105.2), (r(108) + 2.6, 109.0), (r(110) + 2.0, 111.2), (r(110) + 0.6, 112.0), (43.6, 113.2), (42.0, 121.6), (41.0, 122.9), (39.4, 123.2), (38.0, 122.6),
                    (37.2, 120.6), (36.4, 117.6), (34.8, 116.8), (0.01, 116.4)], 72, dens=2.3, smooth=34, cuts=(8, 12), **k)
    for i in m.isl[n0:]:
        i["P"] = sag(i["P"])


def paint_cup(A):
    p, q = A.p, A.on
    A.ao = A.rays(40, 30.0, bias=1.0)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    th, rr = np.arctan2(y, x), np.hypot(x, y)
    n1, n2, n3 = fbm(p, 55, 1, 4), fbm(p, 14, 2, 4), fbm(p, 1.2, 3, 4)
    cup_, sl, lid = q("cup", "under"), q("sleeve"), q("lid")
    A.lay(np.ones(A.k), np.array([0.640, 0.632, 0.605], F) * (1 + 0.02 * n1 + 0.02 * n3)[:, None], 0.56)
    for z0, w, col in ((97.0, 1.6, (0.095, 0.052, 0.030)), (93.0, 0.5, (0.095, 0.052, 0.030)), (14.0, 2.4, (0.095, 0.052, 0.030))):          # two printed lines and a band at its foot
        A.lay(cup_ * sm(w + 0.12, w - 0.12, np.abs(z - z0)) * 0.95, col, 0.56)
    seam = np.abs(np.mod(th - 2.2 + PI, TAU) - PI) * rr
    A.lay(cup_ * np.exp(-(seam / 0.30) ** 2) * 0.45, (0.35, 0.33, 0.29), 0.6)
    A.h += cup_ * 0.12 * sm(0.4, -0.4, np.mod(th - 2.2 + PI, TAU) - PI)
    A.lay(sl * 1.0, np.array([0.265, 0.180, 0.108], F) * (1 + 0.08 * n1 + 0.10 * n2 + 0.16 * n3)[:, None], 0.88)
    flute = np.sin(th * rr * TAU / 3.4)
    A.h += sl * (0.20 * flute + 0.05 * n3)
    A.lay(sl * sm(0.2, 1.0, flute) * 0.18, (0.33, 0.235, 0.15), 0.88)
    A.lay(sl * np.exp(-((np.mod(th + 1.1 + PI, TAU) - PI) * rr / 0.5) ** 2) * 0.7, (0.11, 0.070, 0.040), 0.9)
    A.lay(lid * 1.0, np.array([0.560, 0.555, 0.535], F) * (1 + 0.02 * n1)[:, None], 0.42 + 0.05 * n2)
    a0 = 0.0                                                         # the hole that one drinks from looks along +x
    u, v = (np.mod(th - a0 + PI, TAU) - PI) * 40.0, rr - 39.6
    hole = lid * (z > 119) * sm(1.0, 0.86, np.hypot(u / 7.0, v / 1.9))
    A.lay(hole * 1.0, (0.010, 0.008, 0.007), 0.5)
    A.h -= hole * 1.2
    air = lid * sm(0.95, 0.75, np.hypot(x + 24, y - 6)) * (z > 115)
    A.lay(air * 1.0, (0.02, 0.018, 0.016), 0.5)
    for a in range(24):                                              # ribs round its edge
        d = (np.mod(th - a * TAU / 24 + PI, TAU) - PI) * rr
        A.h += lid * (z < 111) * 0.18 * np.exp(-(d / 0.8) ** 2)
    w = np.stack([x, y * 1.0, 0 * z + 60], 1).astype(F)              # raised print on the lid
    im = np.zeros((560, 560), F)
    words(im, 8, "CAREFUL: HOT", 35, 41.0, 6.2, FIRA % "SemiBold", "ms", gap=0.3)
    k = np.where(lid & (rr < 33) & (z < 118))[0]
    up = np.zeros(A.k, F)
    up[k] = read(cv2.GaussianBlur(im, (0, 0), 1.2), 8, y[k] + 35, 35 + x[k] + 6)
    A.h += up * 0.35
    del w
    # her lips: twice on the rim, once wiped with a thumb
    for a, much, seed in ((0.02, 1.0, 3), (0.42, 0.45, 5)):
        s = (np.mod(th - a + PI, TAU) - PI) * 42.0
        side = np.where(v > 0, 2.0 + (122.0 - z) * 0.95, v)          # over the edge and down the outside
        e = np.hypot((s) / (13.5 - 2.0 * np.cos(s / 4.0)), (side - 3.2) / 6.4)
        fine = fbm(np.stack([s * 3.2, side * 0.35, 0 * s + seed], 1).astype(F), 3.0, seed, 4)          # the lines of the lip
        mark = lid * (z > 112.5) * sm(1.10, 0.62, e + 0.35 * fine) * np.clip(0.60 + 1.3 * fine + 0.8 * n2, 0.05, 1) * much
        A.lay(mark * 0.85, (0.340, 0.030, 0.040), 0.52)
    A.lay(lid * (z > 112) * np.exp(-((np.mod(th - 0.75 + PI, TAU) - PI) / 0.20) ** 2) * sm(121, 114, z) * np.clip(0.2 + n2, 0, 1) * 0.35, (0.42, 0.18, 0.17), 0.5)
    # coffee: round the hole, and one drop that ran down
    A.lay(lid * (z > 115) * sm(1.9, 1.0, np.hypot(u / 7.0, v / 3.2) + 0.5 * n2) * (1 - hole) * 0.45, (0.200, 0.105, 0.045), 0.40)
    d = (np.mod(th - 0.16 + PI, TAU) - PI) * rr - 0.8 * np.sin(z / 9.0)
    run = (np.exp(-(d / 0.75) ** 2) + 0.9 * np.exp(-((d / 1.3) ** 2 + ((z - 61) / 2.6) ** 2))) * sm(59, 62, z) * ((rr > 41.5) | (z < 112))
    A.lay(run * 0.75, (0.150, 0.078, 0.032), 0.42)
    soak = sl * sm(7, 0, np.abs(d) + 3 * n2) * sm(48, 58, z)
    A.lay(soak * 0.45, (0.120, 0.072, 0.036), 0.8)
    A.lay((cup_ | lid) * sm(0.10, 0.5, n1 + 0.7 * n2) * 0.14, (0.40, 0.37, 0.31), 0.62)
    A.lay(sm(0.72, 0.30, A.ao) * 0.35, (0.12, 0.10, 0.075), 0.8)
    A.r = np.clip(A.r, 0.35, 1)




GROUPS = {**{"Sheet%d" % k: ((lambda k: lambda m: page(m, N_ + "Sheet" if k == 1 else "_Sheet", A3[0], A3[1], sheet_lift, 71, 51))(k), paint_sheet(k), 2048, 1536, 20.0, 1e9, lay_page(A3[0], A3[1], False)) for k in (1, 2, 3)},
          "Letter": (lambda m: page(m, N_ + "Letter", A4[0], A4[1], letter_lift, 43, 91), paint_letter, 1536, 2048, 20.0, 1e9, lay_page(A4[0], A4[1], True)),
          "Cup": (cup, paint_cup, 2048, 1024, 30.0, 400)}
