"""THE DROP - the car park in Keel Street: what fifty years left on it, painted. python3 blender/garage/td_garage_maps.py [floor ceiling columns ramp grime chalk]

The floor's wear is not drawn: a few hundred cars drive in and park, and where their tyres went the coating is gone. Sheets lie on the deck as (x + 32) / 36, (y + 9) / 18.
T_Garage_Floor_A   R how far the coating is worn, G oil, rubber and gum, B white paint, A water (0.5 is the line where a puddle ends)
T_Garage_Floor_B   R lime and what pigeons leave, G rust, B silt, A 0.5 nothing, more: yellow paint, less: a repair in another grey
T_Garage_Ceiling   R damp, G lime, B rust, A soot
T_Garage_Columns   nine columns unrolled side by side (06 to 14): R yellow band, G black letters, B scrapes and dirt, A damp
T_Garage_Ramp      the ramp from its foot to its top: like Floor_A
T_Garage_Grime     a tile of 4 m for every wall: R runs, G blotches, B hairlines, A splashes from below
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_garage_kit as K
import td_garage_lib as G

F = np.float32
sm = G.sm
rng = np.random.default_rng
FONT = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"
FONT2 = "/usr/share/fonts/truetype/adf/GilliusADFNo2-BoldCond.otf"
X0, LX, Y0, LY = K.MAP
JOINT = -17.25                                                       # the expansion joint
GULLY = [(-9.3, -6.35), (-24.9, -6.1), (-17.95, 6.2)]
# cracks in deck D that weep: x0, y0, x1, y1, how many straws. The mesh of the straws, the damp round them and the crusts on the floor all go by this list
WEEP = [(-17.25, -6.6, -17.25, -2.2, 46), (-17.25, 0.6, -17.25, 3.1, 22), (-11.9, 0.9, -11.3, 3.2, 26), (-23.1, -5.2, -23.6, -2.4, 24), (-4.0, -6.7, -4.6, -4.1, 30), (-7.6, 4.2, -7.1, 6.6, 24),
        (-28.6, -2.2, -28.0, 0.3, 16), (-14.4, 5.0, -14.1, 6.7, 18)]


class Sheet:
    """A sheet of the deck; s: texels a metre."""

    def __init__(self, W, H, lx=LX, ly=LY, x0=X0, y0=Y0):
        self.W, self.H, self.x0, self.y0, self.sx, self.sy = W, H, x0, y0, W / lx, H / ly
        self.x = (np.arange(W, dtype=F) + 0.5) / self.sx + x0
        self.y = (np.arange(H, dtype=F) + 0.5) / self.sy + y0

    def noise(self, cell, seed=0, oct=4, gain=0.5, mode=0, warp=None, div=1):
        """Noise in metres; div: made that much smaller and enlarged, for soft things."""
        x, y = self.x[::div], self.y[::div]
        P = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2).astype(F)
        P = np.column_stack([P, np.full(len(P), seed * 7.7, F)])
        if warp is not None:
            P[:, :2] += warp
        n = G.fbm(P, cell, seed, oct, gain, mode).reshape(len(y), len(x))
        return n if div == 1 else cv2.resize(n, (self.W, self.H), interpolation=cv2.INTER_CUBIC)

    def px(self, x, y):
        return (np.asarray(x) - self.x0) * self.sx, (np.asarray(y) - self.y0) * self.sy

    def line(self, im, P, width, val=1.0):
        """P in metres (n, 2); drawn into a uint8 sheet with soft sides."""
        q = np.stack(self.px(*np.asarray(P, float).T), 1)
        cv2.polylines(im, [(q * 16).round().astype(np.int32)], False, int(round(255 * val)), max(1, int(round(width * self.sx))), cv2.LINE_AA, 4)

    def box(self, im, x0, y0, x1, y1, val=1.0):
        (a, b), (c, d) = self.px([x0, x1], [y0, y1])
        cv2.rectangle(im, (int(a * 16), int(c * 16)), (int(b * 16), int(d * 16)), int(255 * val), -1, cv2.LINE_AA, 4)

    def bar(self, im, a, b, width, val=1.0):
        """A painted line: straight ends, sides as straight as a roller goes."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / max(1e-9, np.linalg.norm(b - a))
        n = np.array([-d[1], d[0]]) * width / 2
        q = np.stack(self.px(*np.stack([a + n, b + n, b - n, a - n]).T), 1)
        cv2.fillPoly(im, [(q * 16).round().astype(np.int32)], int(255 * val), cv2.LINE_AA, 4)

    def u8(self):
        return np.zeros((self.H, self.W), np.uint8)

    def splat(self, a, x, y, r, seed, val=1.0, rough=0.35, run=(1.0, 1.0)):
        """A blot with an uneven edge, laid over what is there (the larger wins)."""
        cx, cy = self.px(x, y)
        R = int(r * self.sx * 1.9) + 3
        i0, i1, j0, j1 = max(0, int(cy) - R), min(self.H, int(cy) + R), max(0, int(cx) - R), min(self.W, int(cx) + R)
        if i1 <= i0 or j1 <= j0:
            return
        yy, xx = np.mgrid[i0:i1, j0:j1].astype(F)
        dx, dy = (xx - cx) / self.sx / run[0], (yy - cy) / self.sy / run[1]
        P = np.stack([dx.ravel(), dy.ravel(), np.full(dx.size, seed * 1.37, F)], 1)
        n = G.fbm(P, r * 0.9, int(seed) % 997, 5, 0.55).reshape(dx.shape)
        d = np.hypot(dx, dy) / r + rough * n
        a[i0:i1, j0:j1] = np.maximum(a[i0:i1, j0:j1], val * sm(1.0, 0.72, d))


def save(name, *ch):
    # never quite nothing in the alpha: the engine's importer paints over the colours of every point whose alpha is zero
    ch = tuple(np.maximum(c, 3 / 255) if i == 3 else c for i, c in enumerate(ch))
    im = np.stack([np.clip(c, 0, 1) for c in ch], -1)
    im = (im * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(G.OUT, name + ".png"), im[..., [2, 1, 0, 3]] if im.shape[-1] == 4 else im[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 6])
    print(name, im.shape, [round(float(c.mean()), 3) for c in ch], flush=True)


def text(sheet, s, h, w=None, font=FONT, gap=0.0):
    """Letters as a picture: h metres high, stretched to w metres; its rows run down as one reads."""
    f = ImageFont.truetype(font, 400)
    b = f.getbbox(s)
    im = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8), 0)
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), s, font=f, fill=255)
    a = np.asarray(im)
    W = int((w or h * a.shape[1] / a.shape[0]) * sheet.sx)
    return cv2.resize(a, (max(2, W), max(2, int(h * sheet.sy))), interpolation=cv2.INTER_AREA)


def lay(sheet, im, a, x, y, facing):
    """Lays letters on the floor with their middle at x, y. facing: which way (degrees, 0 is +x) somebody looks who can read them."""
    k = {0: 1, 90: 2, 180: 3, 270: 0}[int(facing) % 360]             # rows run towards the reader
    a = np.rot90(a, {0: 3, 90: 2, 180: 1, 270: 0}[int(facing) % 360])
    del k
    cx, cy = sheet.px(x, y)
    i, j = int(cy - a.shape[0] / 2), int(cx - a.shape[1] / 2)
    i0, j0, i1, j1 = max(0, i), max(0, j), min(sheet.H, i + a.shape[0]), min(sheet.W, j + a.shape[1])
    if i1 > i0 and j1 > j0:
        im[i0:i1, j0:j1] = np.maximum(im[i0:i1, j0:j1], a[i0 - i:i1 - i, j0 - j:j1 - j])


# ------------------------------------------------------------------ the cars that made the floor
BAYS_L = [-28.5 + 2.5 * i for i in range(12)]                       # the lines, every 2.5 m; columns stand on every third
BAYS_R = [-23.5 + 2.5 * i for i in range(10)]


def drive(xb, side, r, back=False):
    """The path of the middle between the back wheels: along the lane, round, into the bay."""
    R0 = r.normal(4.6, 0.5)
    lane = -1.45 + r.normal(0, 0.22) if not back else 1.45 + r.normal(0, 0.22)
    sgn = -1 if not back else 1                                      # where it comes from
    P = [np.stack([np.linspace(-33 if not back else 5, xb + sgn * R0, 60), np.full(60, lane)], 1)]
    th = np.linspace(0, math.pi / 2, 26)
    dy = side * (3.4 + r.normal(0, 0.3)) - lane
    P.append(np.stack([xb + sgn * R0 - sgn * R0 * np.sin(th), lane + dy * (1 - np.cos(th))], 1)[1:])
    xo = r.normal(0, 0.10)
    P.append(np.stack([xb + xo * np.linspace(0, 1, 16), np.linspace(lane + dy, side * r.uniform(5.7, 6.35), 16)], 1)[1:])
    return np.concatenate(P)


def wheels(P, half=0.74):
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    return P + n * half, P - n * half


def traffic(S, seed=5, n=420):
    """How often a tyre went over each place."""
    r = rng(seed)
    acc, tmp = np.zeros((S.H, S.W), F), S.u8()
    use = [(x + 1.25, -1) for x in BAYS_L[:-1]] + [(x + 1.25, 1) for x in BAYS_R[:-1]]
    like = r.uniform(0.35, 1.0, len(use))
    for i in range(n):
        tmp[:] = 0
        k = r.choice(len(use), p=like / like.sum())
        if r.random() < 0.30:                                        # through traffic: the ramp and the part that is gone
            y = (-1.45 if r.random() < 0.5 else 1.45) + r.normal(0, 0.20)
            P = np.stack([np.linspace(-33, 5, 80), y + 0.25 * np.sin(np.linspace(0, 5, 80) + r.uniform(0, 6))], 1)
        else:
            P = drive(use[k][0], use[k][1], r, r.random() < 0.3)
        for w in wheels(P):
            S.line(tmp, w, 0.17)
        acc += tmp.astype(F) / 255
    return acc


def soft(a, m, S):
    return cv2.GaussianBlur(a, (0, 0), m * S.sx)


def crack(S, im, P, r, width=0.004, wob=0.05, fork=0.25, val=1.0):
    P = np.asarray(P, float)
    n = max(3, int(np.linalg.norm(P[-1] - P[0]) / 0.05))
    q = P[0] + (P[-1] - P[0]) * np.linspace(0, 1, n)[:, None]
    d = np.cumsum(r.normal(0, 1, (n, 2)), 0)
    d -= d[0] + (d[-1] - d[0]) * np.linspace(0, 1, n)[:, None]
    q += d * wob / math.sqrt(n) * 2.0 + r.normal(0, 0.006, (n, 2))
    S.line(im, q, width, val)
    if r.random() < fork and n > 10:
        i = r.integers(3, n - 3)
        e = q[i] + (P[-1] - P[0]) * r.uniform(0.15, 0.35) + r.normal(0, 0.4, 2)
        crack(S, im, [q[i], e], r, width * 0.7, wob, 0.0, val * 0.8)
    return q


def drips(x0, y0, x1, y1, n, seed):
    """Where the straws of one crack hang."""
    r = rng(seed)
    t = np.sort(r.uniform(0, 1, n) ** 1.0)
    w = np.cumsum(r.normal(0, 1, n))
    w = (w - w.mean()) / max(1e-6, np.abs(w).max())
    return np.stack([x0 + (x1 - x0) * t + 0.05 * w + r.normal(0, 0.008, n), y0 + (y1 - y0) * t + r.normal(0, 0.02, n)], 1), r


# ------------------------------------------------------------------ the floor
def floor():
    S, s = Sheet(8192, 4096), Sheet(4096, 2048)
    up = lambda a: cv2.resize(a, (S.W, S.H), interpolation=cv2.INTER_CUBIC)          # noqa: E731
    r = rng(8)
    X, Y = np.meshgrid(s.x, s.y)
    ay = np.abs(Y)
    # wear: the coating is thin where many went, and goes first where it lay over a hump
    t = traffic(s)
    t = soft(t, 0.012, s)
    wear = 1 - np.exp(-t / 34.0)
    n1, n2, n3 = s.noise(2.4, 1, 4, div=4), s.noise(0.5, 2, 5, div=2), s.noise(0.12, 3, 4)
    wear = wear * 1.15 + 0.22 * n1 + 0.20 * n2 + 0.10 * n3 - 0.10
    wear -= 0.25 * sm(6.9, 7.5, ay)                                  # nobody drives along the parapets
    # at the joint and round the gullies the edges have broken away
    jx = JOINT + 0.012 * s.noise(0.6, 9, 3, div=2)
    wear = np.maximum(wear, sm(0.075, 0.0, np.abs(X - jx) - 0.075 * n2 - 0.03 * n3) * (0.62 + 0.6 * n2))
    # dirt: rubber in the turns, oil under the engines, a dark band between the wheels where every car drips a little
    r2 = rng(21)
    rub = s.u8()
    dark = np.zeros((s.H, s.W), F)
    for i in range(26):
        rub[:] = 0
        side = r2.choice([-1, 1])
        P = drive(r2.choice(BAYS_L[2:-1] if side < 0 else BAYS_R[:-1]) + 1.25, side, r2, r2.random() < 0.4)
        a, b = r2.integers(52, 62), r2.integers(74, 88)
        for w in wheels(P):
            s.line(rub, w[a:b], r2.uniform(0.11, 0.17), 1.0)
        dark += rub.astype(F) / 255 * r2.uniform(0.10, 0.34)
    # somebody went round in circles here one night
    for R, off in ((3.05, 0.0), (1.62, 0.0), (3.35, 0.35), (1.85, 0.35)):
        rub[:] = 0
        th = np.linspace(0.4 + off, 6.1 + off * 2, 90)
        s.line(rub, np.stack([-20.2 + off + R * np.cos(th), 0.2 + 0.82 * R * np.sin(th)], 1), 0.15)
        dark += rub.astype(F) / 255 * 0.30
    dark = soft(dark, 0.010, s) * (0.65 + 0.7 * s.noise(0.05, 31, 3) + 0.4 * n2)
    for y in (-1.45, 1.45):
        dark += 0.20 * np.exp(-((Y - y) / 0.30) ** 2) * (0.8 + 0.8 * n2) * (ay < 3.2)
    oil = np.zeros((s.H, s.W), F)
    for side, B in ((-1, BAYS_L), (1, BAYS_R)):
        for x in B[:-1]:
            c = x + 1.25
            for _ in range(r2.integers(3, 11)):
                s.splat(oil, c + r2.normal(0, 0.24), side * r2.normal(6.65, 0.35), r2.lognormal(-3.0, 0.7), r2.integers(9999), r2.uniform(0.35, 1.0))
            if r2.random() < 0.45:                                   # one that stood and leaked for a week
                q = (c + r2.normal(0, 0.15), side * r2.normal(6.5, 0.2))
                s.splat(oil, *q, r2.uniform(0.16, 0.36), r2.integers(9999), 0.95, 0.5)
                for _ in range(14):
                    s.splat(oil, q[0] + r2.normal(0, 0.26), q[1] + r2.normal(0, 0.26), r2.uniform(0.008, 0.03), r2.integers(9999), 0.9)
    for _ in range(150):
        s.splat(oil, r2.uniform(-31, 0.8), r2.choice([-1.45, 1.45]) + r2.normal(0, 0.22), r2.lognormal(-3.7, 0.6), r2.integers(9999), r2.uniform(0.3, 0.8))
    oil = np.maximum(oil * np.clip(0.62 + 0.9 * n2, 0.25, 1), soft(oil, 0.045, s) * 0.62) * np.clip(0.80 + 0.5 * n3, 0, 1)
    dark = np.maximum(dark * 0.75, oil * 0.86) + 0.16 * sm(7.0, 7.9, ay) * (0.7 + n2)
    dark += 0.10 * sm(3.4, 2.4, ay) * (0.6 + 0.8 * n1) + 0.10 * np.clip(n1 + 0.4 * n2, 0, 1)
    dark = up(np.clip(dark, 0, 1).astype(F))
    # cracks and gum go on the large sheet
    im = S.u8()
    halo = s.u8()
    for q in ([(-21.0, -7.4), (-20.6, -2.0)], [(-13.4, 7.4), (-12.6, 1.6)], [(-6.1, -7.3), (-4.9, -3.0)], [(-6.0, 7.3), (-6.8, 3.0)], [(-28.4, -7.3), (-26.9, -4.4)], [(-9.8, -4.8), (-8.7, -1.2)], [(-9.9, 3.5), (-8.0, 0.2)],
              [(-3.3, -4.6), (-2.7, 3.2)], [(-1.8, -7.0), (-1.7, -1.4)], [(-3.9, 3.0), (-3.6, 7.6)], [(-2.0, 0.4), (-2.5, 2.6)], [(-15.8, -0.5), (-13.0, 0.6)], [(-24.6, 1.4), (-22.9, 7.2)]):
        w = crack(S, im, q, r, 0.0045 if q[0][0] < -4 else 0.007, 0.10, 0.7)
        s.line(halo, w, 0.05, 0.6)
    gum = S.u8()
    for cx, cy, n, sp in ((-26.0, 5.6, 46, 0.7), (-29.0, 1.5, 26, 1.2), (-25.4, 4.6, 22, 0.5), (-15.0, 0.0, 60, 7.0), (-24.0, -7.2, 14, 1.5), (-12.0, 7.2, 12, 1.4)):
        for _ in range(n):
            x, y = S.px(cx + r.normal(0, sp), cy + r.normal(0, sp * 0.6))
            cv2.ellipse(gum, (int(x * 16), int(y * 16)), (int(r.uniform(1.6, 3.6) * 16), int(r.uniform(1.4, 3.0) * 16)), r.uniform(0, 180), 0, 360, int(255 * r.uniform(0.45, 0.8)), -1, cv2.LINE_AA, 4)
    dark = np.maximum(dark, np.maximum(im.astype(F) / 255 * 0.95, gum.astype(F) / 255))
    # white paint: put on twice in fifty years, thin, and gone where tyres turn
    P = S.u8()
    yel = S.u8()
    for B, side in ((BAYS_L, -1), (BAYS_R, 1)):
        for i, x in enumerate(B):
            on_col = min(abs(x - c) for c in K.COL_X) < 0.1
            S.bar(P, (x, side * (7.42 if on_col else 7.95)), (x + r.normal(0, 0.012), side * (3.02 + r.normal(0, 0.02))), 0.10)
        for i, x in enumerate(B[:-1]):
            lay(S, P, text(S, str((61 if side < 0 else 84) + i), 0.34, None, FONT), x + 1.25, side * 3.42, 90 if side > 0 else 270)
    # what the council wanted here once: the name of the whole affair
    for x in (-19.75, -17.25 + 0.0, -14.75):
        lay(S, P, text(S, "PERMIT", 0.42, 1.75), x, -5.35, 270)
        lay(S, P, text(S, "HOLDERS", 0.42, 1.85), x, -4.75, 270)
    # arrows and words in the lane; letters on a road are long, for a driver's eye
    for x, y, f in ((-24.6, -1.5, 0), (-11.8, -1.5, 0), (-3.9, -1.5, 0), (-21.6, 1.5, 180), (-8.4, 1.5, 180)):
        d = 1 if f == 0 else -1
        S.bar(P, (x - d * 1.05, y), (x + d * 0.15, y), 0.15)
        q = np.array([[x + d * 1.05, y], [x + d * 0.10, y - 0.36], [x + d * 0.10, y + 0.36]])
        cv2.fillPoly(P, [(np.stack(S.px(q[:, 0], q[:, 1]), 1) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    lay(S, P, text(S, "SLOW", 1.7, 1.9), -28.6, 1.5, 180)
    lay(S, P, text(S, "OUT", 1.5, 1.35), -18.6, 1.5, 180)
    # by the stairs nobody may stop: a yellow box with bars across
    for a, b in (((-26.35, 3.05), (-23.7, 3.05)), ((-23.7, 3.05), (-23.7, 7.9)), ((-26.35, 3.05), (-26.35, 4.1))):
        S.bar(yel, a, b, 0.10)
    for i in range(8):
        a = np.array([-26.35, 3.05 + 0.95 * i])
        b = a + np.array([2.65, -2.65])
        t0 = max(0.0, (3.05 - b[1]) / 2.65)
        e = a + (b - a) * (1 - t0)
        c = a + (b - a) * max(0.0, (a[1] - 7.9) / 2.65)
        if e[0] > c[0]:
            S.bar(yel, c, e, 0.10)
    gone = up(np.clip(1 - np.exp(-t / 11.0), 0, 1).astype(F))
    coat = up((0.60 + 0.60 * n2 + 0.42 * n1).astype(F)) + 0.34 * S.noise(0.05, 14, 4, div=2)
    thin = np.clip(coat - 0.95 * gone, 0, 1)
    paint = cv2.GaussianBlur(P, (0, 0), 0.9).astype(F) / 255 * np.clip(0.12 + thin, 0, 0.92)
    yel = cv2.GaussianBlur(yel, (0, 0), 0.9).astype(F) / 255 * np.clip(0.05 + thin, 0, 0.92)
    # water: the deck has settled between the columns; it stands before the parapets, at the gullies that are full of silt, and at the edge where it rains in
    h = 0.75 * s.noise(3.2, 41, 3, div=8) + 0.62 * s.noise(1.3, 42, 4, div=4) + 0.13 * s.noise(0.25, 43, 3, div=2)
    low = np.zeros_like(h) - 0.30
    for x, y, rx, ry, d in ((-9.3, -6.0, 1.5, 1.1, 0.60), (-24.6, -5.6, 1.9, 1.4, 0.55), (-18.0, 6.1, 1.6, 1.3, 0.55), (-17.2, -4.0, 0.9, 2.6, 0.42), (-3.6, -5.2, 1.7, 1.5, 0.62), (-1.6, 0.6, 1.0, 3.8, 0.50), (-3.4, 6.2, 1.2, 1.6, 0.55),
                            (-11.4, 1.8, 1.2, 1.3, 0.42), (-30.4, 0.0, 1.2, 2.6, 0.50), (-21.4, 7.2, 2.2, 0.7, 0.5), (-14.0, -7.4, 2.6, 0.5, 0.45), (-7.4, 5.4, 0.8, 1.3, 0.38)):
        low = np.maximum(low, d * np.exp(-((X - x) / rx) ** 2 - ((Y - y) / ry) ** 2) * 1.15 - 0.30 * (1 - np.exp(-((X - x) / rx / 1.6) ** 2 - ((Y - y) / ry / 1.6) ** 2)))
    water = np.clip(0.5 + 0.9 * (low - 0.10) - 0.55 * h, 0, 1)
    save("T_Garage_Floor_A", up(np.clip(wear, 0, 1).astype(F)), dark, paint, up(water.astype(F)))
    # the second sheet
    lime = np.zeros((s.H, s.W), F)
    for k, (x0, y0, x1, y1, n) in enumerate(WEEP):
        q, rr = drips(x0, y0, x1, y1, n, 300 + k)
        for x, y in q:
            if rr.random() < 0.6:
                s.splat(lime, x + rr.normal(0, 0.015), y + rr.normal(0, 0.015), rr.uniform(0.02, 0.085), rr.integers(9999), rr.uniform(0.35, 0.85), 1.0)
        for _ in range(n * 3):
            x, y = q[rr.integers(len(q))]
            s.splat(lime, x + rr.normal(0, 0.13), y + rr.normal(0, 0.13), rr.uniform(0.004, 0.012), rr.integers(9999), rr.uniform(0.3, 0.8))
    for cx, cy, n, sp in ((-21.2, -7.15, 90, 0.35), (-13.0, 3.4, 60, 0.25), (-6.4, 7.0, 70, 0.30), (-27.6, -3.4, 45, 0.22), (-19.4, 3.4, 30, 0.2), (-11.0, -3.4, 26, 0.2)):
        for _ in range(n):                                           # under the places where pigeons sit
            x, y = cx + r.normal(0, sp * 2.2), cy + r.normal(0, sp)
            s.splat(lime, x, y, r.uniform(0.004, 0.020), r.integers(9999), r.uniform(0.30, 0.78), 0.9, run=(1.0, r.uniform(1.0, 1.8)))
    rust = np.zeros((s.H, s.W), F)
    for x0, x1, sd in ((-28.2, -21.3, -1), (-20.7, -13.8, -1), (-13.2, -10.25, -1), (-9.9, -6.3, -1), (-5.7, -2.3, -1), (-25.9, -21.3, 1), (-20.7, -13.8, 1), (-9.9, -6.3, 1), (-5.7, -2.95, 1)):
        k = max(2, int(round((min(x1, -2.35) - x0) / 2.3)) + 1)
        for x in np.linspace(x0 + 0.35, min(x1 - 0.35, -2.35), k):
            s.splat(rust, x + r.normal(0, 0.03), sd * 7.86, r.uniform(0.10, 0.19), r.integers(9999), r.uniform(0.25, 0.62), 1.1)
            s.splat(rust, x + r.normal(0, 0.08), sd * r.uniform(7.45, 7.68), r.uniform(0.05, 0.13), r.integers(9999), r.uniform(0.10, 0.42), 1.2, run=(r.uniform(0.5, 1.2), r.uniform(1.2, 3.0)))
    lime = np.maximum(lime, soft(lime, 0.05, s) * 0.55)
    silt = np.clip(sm(7.35, 8.0, ay + 0.25 * n2 + 0.10 * n1) * 0.9 + 0.35 * sm(0.55, 0.72, water) * (0.5 + n2) + 0.35 * sm(0.35, 0.0, np.abs(X - JOINT) + 0.2 * n2) * 0.7, 0, 1)
    for x, y in GULLY:
        silt = np.maximum(silt, 0.95 * sm(0.75, 0.15, np.hypot(X - x, Y - y) + 0.25 * n2))
    for x, y in ((-10.35, -7.1), (-10.35, 7.1), (-9.8, 7.2), (-9.8, -7.2), (-26.4, 7.7), (-31.0, -7.7)):
        silt = np.maximum(silt, 0.9 * sm(0.9, 0.1, np.hypot(X - x, Y - y) + 0.3 * n2))
    patch = s.u8()
    for x, y, w, h_, v in ((-19.0, -1.9, 1.3, 0.75, 0.55), (-12.9, 0.95, 0.8, 1.6, 0.8), (-26.3, -2.2, 1.0, 0.9, 0.7), (-7.8, -2.6, 0.9, 0.6, 0.5), (-22.4, 2.9, 1.9, 0.5, 0.75), (-15.9, 5.6, 0.7, 0.7, 0.6), (-4.6, 2.0, 1.1, 0.8, 0.7)):
        s.box(patch, x - w / 2, y - h_ / 2, x + w / 2, y + h_ / 2, v)
    a = 0.5 - 0.5 * cv2.GaussianBlur(patch, (0, 0), 0.7).astype(F) / 255
    y2 = cv2.resize(yel, (s.W, s.H), interpolation=cv2.INTER_AREA)
    a = np.where(y2 > 0.02, 0.5 + 0.5 * y2, a)
    save("T_Garage_Floor_B", lime, rust, silt, a)


# ------------------------------------------------------------------ the ceiling
def ceiling():
    S = Sheet(4096, 2048)
    r = rng(12)
    X, Y = np.meshgrid(S.x, S.y)
    n1, n2, n3 = S.noise(1.8, 51, 4, div=4), S.noise(0.35, 52, 5, div=2), S.noise(0.09, 53, 4)
    d = np.full((S.H, S.W), 9.0, F)
    lime = np.zeros((S.H, S.W), F)
    for k, (x0, y0, x1, y1, n) in enumerate(WEEP):
        q, rr = drips(x0, y0, x1, y1, n, 300 + k)
        im = np.full((S.H, S.W), 255, np.uint8)
        S.line(im, q, 0.02, 0.0)
        d = np.minimum(d, cv2.distanceTransform(np.where(im < 200, 0, 255).astype(np.uint8), cv2.DIST_L2, 5) / S.sx)
        im = S.u8()
        S.line(im, q, 0.013, 1.0)
        lime = np.maximum(lime, cv2.GaussianBlur(im, (0, 0), 1.2).astype(F) / 255 * np.clip(0.45 + 1.7 * n2, 0, 1))
        for x, y in q:
            S.splat(lime, x, y, rr.uniform(0.010, 0.045), rr.integers(9999), rr.uniform(0.25, 0.85), 1.1, run=(1.0, 1.7))
    lime = np.maximum(lime * np.clip(0.55 + 1.2 * n3 + 0.5 * n2, 0, 1), soft(lime, 0.055, S) * 0.85)
    # damp: a dark halo round every crack that weeps, with a tide line at its edge; old, dry ones as rings alone
    e = d + 0.28 * n2 + 0.22 * n1
    damp = sm(0.62, 0.20, e) * 0.85
    ring = np.exp(-((e - 0.66) / 0.035) ** 2) * 0.6
    lime = np.maximum(lime, ring * 0.55 * (0.5 + n3))
    for _ in range(26):
        x, y, R = r.uniform(-31, 0), r.uniform(-7, 7), r.uniform(0.25, 0.9)
        q = np.hypot(X - x, (Y - y) * r.uniform(0.6, 1.0)) / R + 0.45 * n2 + 0.3 * n1
        damp = np.maximum(damp, sm(1.0, 0.55, q) * r.uniform(0.12, 0.38))
        lime = np.maximum(lime, np.exp(-((q - 1.02) / 0.05) ** 2) * r.uniform(0.08, 0.35))
    damp = np.maximum(damp, sm(7.1, 8.0, np.abs(Y) + 0.3 * n2) * 0.55)
    damp = np.maximum(damp, sm(-2.6, -0.4, X + 0.7 * n1 + 0.4 * n2) * 0.75)
    # rust where a bar lies too shallow: along the ribs' undersides in short lengths, and across them where a link shows
    rust = np.zeros((S.H, S.W), F)
    for _ in range(70):
        k = r.integers(-52, 3)
        x = 0.6 * k - 0.3 + r.choice([-0.04, 0.04])
        y, L = r.uniform(-7, 7), r.uniform(0.2, 1.8)
        im = S.u8()
        S.line(im, [(x + r.normal(0, 0.004), y + t) for t in np.linspace(0, L, 8)], 0.011, r.uniform(0.5, 1.0))
        a = cv2.GaussianBlur(im, (0, 0), 1.5).astype(F) / 255
        b = cv2.GaussianBlur(im, (0, 0), 7.0).astype(F) / 255
        rust = np.maximum(rust, np.clip(a * 1.3 * (0.55 + 1.2 * n2) + b * 2.2 * (0.3 + n2), 0, 1))
    for _ in range(120):
        S.splat(rust, r.uniform(-31, 1), r.uniform(-7.2, 7.2), r.uniform(0.008, 0.045), r.integers(9999), r.uniform(0.3, 0.9), 0.6)
    # soot: where engines stood and ran
    soot = 0.30 + 0.30 * n1 + 0.16 * n2
    for sd, B in ((-1, BAYS_L), (1, BAYS_R)):
        for x in B[:-1]:
            soot += r.uniform(0.05, 0.35) * np.exp(-((X - x - 1.25) / 0.8) ** 2 - ((np.abs(Y) - 6.6) / 1.0) ** 2) * (np.sign(Y) == sd)
    soot += 0.16 * np.exp(-((np.abs(Y) - 1.5) / 1.0) ** 2) + 0.28 * sm(-26.0, -31.0, X)
    save("T_Garage_Ceiling", damp, lime, rust, np.clip(soot, 0, 1))


# ------------------------------------------------------------------ the columns
def columns():
    n, W, H = 9, 8190, 1024
    S = Sheet(W, H, 2.1 * n, 2.25, 0.0, 0.0)
    r = rng(16)
    X, Y = np.meshgrid(S.x, S.y)                                     # y runs down from 2.25 m
    z = 2.25 - Y
    u = X % 2.1
    face = np.select([u < 0.60, u < 1.05, u < 1.65], [0, 1, 2], 3)
    fc = np.select([face == 0, face == 1, face == 2], [0.30, 0.825, 1.35], 1.875)
    n1, n2, n3 = S.noise(0.7, 61, 4, div=2), S.noise(0.14, 62, 5), S.noise(0.035, 63, 4)
    arris = np.minimum(np.minimum(np.minimum(np.abs(u - 0.0), np.abs(u - 0.60)), np.minimum(np.abs(u - 1.05), np.abs(u - 1.65))), np.abs(u - 2.1))
    del fc
    band = sm(1.198, 1.202, z + 0.003 * n2) * sm(1.752, 1.748, z + 0.003 * n2)                # 55 cm of yellow at the height of a windscreen
    low = sm(0.02, 0.03, z) * sm(0.602, 0.598, z + 0.003 * n2)                               # and black and yellow below, once
    age = 0.66 + 0.55 * n1 + 0.60 * n2 + 0.40 * n3 - 0.60 * sm(0.07, 0.0, arris)
    yel = band * np.clip(age, 0, 1)
    bar = (((u + z * 1.0) / 0.20) % 1.0 < 0.5)
    lowage = np.clip(age - 0.30 - 0.5 * np.exp(-((z - 0.50) / 0.16) ** 2), 0, 1)
    yel = np.maximum(yel, low * ~bar * lowage)
    blk = low * bar * lowage
    im = S.u8()
    for i in range(n):
        s = "C %02d" % (6 + i)
        for c, w in ((0.30, 0.46), (0.825, 0.36), (1.35, 0.46), (1.875, 0.36)):
            a = text(S, s, 0.24, w * 0.94, FONT)
            x, y = S.px(i * 2.1 + c + r.normal(0, 0.004), 2.25 - 1.475)
            j, k = int(x - a.shape[1] / 2), int(y - a.shape[0] / 2)
            im[k:k + a.shape[0], j:j + a.shape[1]] = np.maximum(im[k:k + a.shape[0], j:j + a.shape[1]], a)
    blk = np.maximum(blk, im.astype(F) / 255 * np.clip(age + 0.05, 0, 1))
    # scrapes at the height of bumpers and mirrors, long and level; dirt below, hands and shoulders in the middle
    sc = S.u8()
    for _ in range(620):
        i = r.integers(n)
        zz = r.choice([0.45, 0.52, 0.62, 0.95]) + r.normal(0, 0.05)
        f0 = r.choice([0.0, 0.60, 1.05, 1.65])
        L = r.lognormal(-2.2, 0.8)
        x = i * 2.1 + f0 + r.uniform(0, 0.4)
        S.line(sc, [(x, 2.25 - zz), (x + L, 2.25 - zz + r.normal(0, 0.012))], r.choice([0.002, 0.004, 0.009, 0.02]), r.uniform(0.25, 0.9))
    sc = cv2.GaussianBlur(sc, (0, 0), 0.8).astype(F) / 255 * np.clip(0.6 + 0.9 * n2, 0, 1)
    dirt = np.clip(sc + 0.55 * sm(0.30, 0.0, z + 0.12 * n1) * (0.7 + n2) + 0.24 * n1 + 0.20 * n2 + 0.16, 0, 1)
    damp = np.zeros((H, W), F)
    for _ in range(40):                                              # water that came down from the beam
        x, L, w = r.uniform(0, 2.1 * n), r.uniform(0.3, 2.0), r.uniform(0.02, 0.12)
        q = np.abs(X - x - 0.02 * n1) / w + 0.5 * n2
        damp = np.maximum(damp, sm(1.0, 0.3, q) * sm(L + 0.2, L - 0.3, Y + 0.3 * n1) * r.uniform(0.3, 0.9))
    damp = np.maximum(damp, 0.7 * sm(0.22, 0.02, z + 0.10 * n1 + 0.05 * n2))
    out = [cv2.resize(np.clip(a, 0, 1).astype(F), (8192, 1024), interpolation=cv2.INTER_AREA) for a in (yel, blk, dirt, damp)]
    save("T_Garage_Columns", *out)


# ------------------------------------------------------------------ the ramp
def ramp():
    x0, x1 = K.RAMP_X
    L, w = x1 - x0, K.RAMP_W * 2
    S = Sheet(4096, 1024, L, w, x0, -K.RAMP_W)
    r = rng(31)
    X, Y = np.meshgrid(S.x, S.y)
    n1, n2, n3 = S.noise(1.5, 71, 4, div=2), S.noise(0.3, 72, 5), S.noise(0.05, 73, 4)
    tr = np.exp(-((np.abs(Y) - 0.76 - 0.05 * n1) / 0.24) ** 2) * (0.9 + 0.15 * np.sin(X * 0.6))
    wear = tr * 0.95 + 0.2 * n1 + 0.2 * n2 + 0.1 * n3 + 0.15 * (sm(x0 + 2.4, x0, X) + sm(x1 - 2.4, x1, X))
    dark = 0.30 * np.exp(-(Y / 0.3) ** 2) * (0.7 + n2) + 0.35 * tr * sm(x1 - 7, x1, X) * (0.6 + n2) + 0.35 * sm(1.7, 2.2, np.abs(Y)) * (0.6 + n2)
    for _ in range(60):
        S.splat(dark, r.uniform(x0, x1), r.normal(0, 0.35), r.lognormal(-3.4, 0.7), r.integers(9999), r.uniform(0.3, 0.9))
    P = S.u8()
    for x, d in ((-47.6, 1), (-37.0, 1)):
        S.bar(P, (x - d * 1.0, 0), (x + d * 0.2, 0), 0.16)
        q = np.array([[x + d * 1.1, 0], [x + d * 0.10, -0.38], [x + d * 0.10, 0.38]])
        cv2.fillPoly(P, [(np.stack(S.px(q[:, 0], q[:, 1]), 1) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    for s in (-1, 1):
        S.bar(P, (x0, s * 2.02), (x1, s * 2.02), 0.09)
    paint = cv2.GaussianBlur(P, (0, 0), 0.9).astype(F) / 255 * np.clip(0.9 - 0.75 * np.clip(tr, 0, 1) + 0.45 * n2 + 0.3 * n1, 0, 1)
    water = np.clip(0.18 + 0.30 * sm(1.6, 2.2, np.abs(Y)) + 0.30 * tr * 0.4 - 0.2 * n1 + 0.45 * sm(x0 + 1.3, x0 + 0.1, X), 0, 1)
    save("T_Garage_Ramp", wear, dark, paint, water)


# ------------------------------------------------------------------ a tile for the walls
def grime(N=2048, m=4.0):
    """Tiles both ways: noise on two circles would cost four dimensions, so the sheet is laid over itself with its edges blended."""
    r = rng(44)

    def tile(cell, seed, oct=5, sy=1.0):
        a = np.arange(N, dtype=F) / N
        x, y = np.meshgrid(a, a)
        out = np.zeros((N, N), F)
        tw = 0
        for ox in (0, 1):
            for oy in (0, 1):
                w = (x if ox else 1 - x) * (y if oy else 1 - y)
                P = np.stack([((x - ox) * m).ravel(), ((y - oy) * m * sy).ravel(), np.full(N * N, seed * 3.3, F)], 1)
                out += w * G.fbm(P, cell, seed, oct).reshape(N, N)
                tw = tw + w * w
        return out / np.sqrt(tw)
    n1, n2, n3 = tile(1.2, 1), tile(0.3, 2), tile(0.06, 3)
    streak = tile(0.10, 4, 5, 0.05)
    runs = np.clip(0.5 * sm(0.05, 0.55, streak + 0.35 * n1) + 0.35 * sm(0.25, 0.6, tile(0.03, 5, 4, 0.03) + 0.3 * n1), 0, 1)
    blot = np.clip(0.45 + 0.42 * n1 + 0.30 * n2 + 0.12 * n3, 0, 1)
    im = np.zeros((N, N), np.uint8)
    for _ in range(26):
        p = r.uniform(0, m, 2)
        a = r.uniform(0, 6.28)
        L = r.uniform(0.3, 1.6)
        n = int(L / 0.03)
        q = p + np.cumsum(np.stack([np.cos(a + np.cumsum(r.normal(0, 0.25, n))), np.sin(a + np.cumsum(r.normal(0, 0.25, n)))], 1) * 0.03, 0)
        for dx in (-m, 0, m):
            for dy in (-m, 0, m):
                cv2.polylines(im, [((q + [dx, dy]) / m * N * 16).astype(np.int32)], False, int(r.uniform(90, 255)), 1, cv2.LINE_AA, 4)
    spl = np.zeros((N, N), F)
    S = Sheet(N, N, m, m, 0, 0)
    for _ in range(900):
        S.splat(spl, r.uniform(0.05, m - 0.05), r.uniform(0.05, m - 0.05), r.lognormal(-4.6, 0.6), r.integers(9999), r.uniform(0.3, 1.0), 0.5)
    save("T_Garage_Grime", runs, blot, im.astype(F) / 255, spl)


# ------------------------------------------------------------------ chalk: what the corners are to be one day
CHALK = {"MED": (-15.55, 3.45, 4.1, 3.6), "DRONES": (-21.75, 3.45, 4.1, 3.6)}      # x, y of the corner next to the ramp and the lane, length along the lane, depth
GLYPH = {"M": [[(0, 1), (0, 0), (.5, .62), (1, 0), (1, 1)]], "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.8, .5)]], "D": [[(0, 0), (0, 1), (.55, 1), (.95, .72), (.95, .3), (.55, 0), (0, 0)]],
         "R": [[(0, 1), (0, 0), (.7, 0), (.92, .22), (.7, .48), (0, .5)], [(.42, .5), (1, 1)]], "O": [[(.5, 0), (.08, .25), (.05, .7), (.45, 1), (.9, .75), (.95, .28), (.5, 0)]],
         "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]], "S": [[(.92, .12), (.5, 0), (.1, .18), (.2, .42), (.8, .58), (.92, .82), (.5, 1), (.05, .88)]]}


def chalk():
    """Two boxes drawn by hand on a floor, one above the other on the sheet, with a word in each that reads from the lane."""
    N = 2048
    r = rng(55)
    out = np.zeros((N, N), F)
    for i, (w, (_, _, lx, ly)) in enumerate(CHALK.items()):
        S = Sheet(N, N // 2, lx + 0.4, ly + 0.4, -0.2, -0.2)
        im = np.zeros((S.H, S.W), np.uint8)

        def stroke(P, width, val=1.0):
            P = np.asarray(P, float)
            q = np.concatenate([a + (b - a) * np.linspace(0, 1, max(3, int(np.linalg.norm(b - a) / 0.05)))[:, None] for a, b in zip(P[:-1], P[1:])])
            q += np.cumsum(r.normal(0, 0.0016, q.shape), 0) + r.normal(0, 0.0012, q.shape)
            S.line(im, q, width, val)
        c = [(0, 0), (lx, 0), (lx, ly), (0, ly)]
        for a, b in zip(c, c[1:] + c[:1]):
            a, b = np.array(a) + r.normal(0, 0.02, 2), np.array(b) + r.normal(0, 0.02, 2)
            e = (b - a) / np.linalg.norm(b - a) * r.uniform(0.02, 0.12)
            stroke([a - e, b + e], 0.020)
            if r.random() < 0.7:
                stroke([a + (b - a) * 0.1 + r.normal(0, 0.012, 2), a + (b - a) * r.uniform(0.4, 0.8) + r.normal(0, 0.012, 2)], 0.014, 0.7)
        # letters 45 cm high, their feet to the lane: seen from there x runs to the left
        h, g = 0.46, 0.30 if len(w) < 5 else 0.27
        W = len(w) * g + (len(w) - 1) * 0.11
        for k, ch in enumerate(w):
            for s in GLYPH[ch]:
                q = np.array(s, float)
                for _ in range(2 if ch in "DROS" else 0):            # a hand rounds its corners
                    a, b = q[:-1], q[1:]
                    q = np.concatenate([q[:1], np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], 1).reshape(-1, 2)[1:-1], q[-1:]])
                q = q * [g, h] + [k * (g + 0.11), 0] + r.normal(0, 0.008, 2)
                q = np.stack([lx / 2 + W / 2 - q[:, 0], 0.55 + (h - q[:, 1])], 1)
                stroke(q, 0.024)
                stroke(q + r.normal(0, 0.006, 2), 0.016, 0.8)
        a = cv2.GaussianBlur(im, (0, 0), 1.2).astype(F) / 255 * np.clip(0.75 + 0.5 * S.noise(0.12, 5 + i, 4) + 0.35 * S.noise(0.6, 8 + i, 3), 0, 1)
        for _ in range(3):                                           # somebody has walked through it
            x, y, R = r.uniform(0.3, lx - 0.3), r.uniform(0.1, ly - 0.2), r.uniform(0.10, 0.22)
            X, Y = np.meshgrid(S.x, S.y)
            a *= 1 - 0.75 * np.exp(-((X - x) / R) ** 2 - ((Y - y) / R / 1.6) ** 2)
        out[i * N // 2:(i + 1) * N // 2] = a
    save("T_Garage_Chalk", out, out, out)


# ------------------------------------------------------------------ what people wrote on the walls
# name: (texels x0, y0, x1, y1 on a sheet of 2048 by 1024, how wide it is in metres)
TAGS = {"KEZ": (0, 0, 1024, 512, 1.55), "TASH": (1024, 0, 2048, 512, 1.70), "PRICE": (0, 512, 1024, 768, 0.86), "WOZ": (1024, 512, 2048, 768, 0.80), "CRACK1": (0, 768, 512, 1024, 0.34),
        "CRACK2": (512, 768, 1024, 1024, 0.34), "CRACK3": (1024, 768, 1536, 1024, 0.34)}
GLYPH.update({"K": [[(.05, 0), (0, 1)], [(.95, .02), (.08, .55), (1, 1.02)]], "Z": [[(0, .04), (.95, 0), (.02, .98), (1, 1)]], "T": [[(-.05, .04), (1, 0)], [(.5, 0), (.45, 1.05)]],
              "A": [[(0, 1.02), (.48, 0), (1, 1)], [(.2, .66), (.85, .62)]], "H": [[(.05, 0), (0, 1)], [(1, 0), (.95, 1.03)], [(0, .52), (1, .47)]], "4": [[(.7, 1.05), (.75, 0), (0, .68), (1.05, .66)]],
              "G": [[(.95, .16), (.5, 0), (.08, .3), (.08, .75), (.5, 1), (.95, .8), (.95, .52), (.55, .54)]]})


def tags():
    """Two sprayed names, a felt pen's opinion of the price, somebody who was here, and the engineer's crayon beside the cracks he watches."""
    W, H = 2048, 1024
    r = rng(71)
    col, cov = np.zeros((H, W, 3), F), np.zeros((H, W), F)

    def ink(name, a, rgb):
        x0, y0, x1, y1, _ = TAGS[name]
        cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], a)
        col[y0:y1, x0:x1] = np.array(rgb, F) / 255

    def spray(name, word, rgb, lean, width):
        x0, y0, x1, y1, m = TAGS[name]
        w, h = x1 - x0, y1 - y0
        core, mist = np.zeros((h, w), np.uint8), np.zeros((h, w), F)
        n = len(word)
        gw = w * 0.86 / (n + 0.25 * (n - 1))
        for k, ch in enumerate(word):
            if ch == " ":
                continue
            for s in GLYPH[ch]:
                q = np.array(s, float)
                for _ in range(2):
                    a, b = q[:-1], q[1:]
                    q = np.concatenate([q[:1], np.stack([a * 0.8 + b * 0.2, a * 0.2 + b * 0.8], 1).reshape(-1, 2)[1:-1], q[-1:]])
                q = np.stack([w * 0.07 + (k * 1.25 + q[:, 0]) * gw + (1 - q[:, 1]) * lean, h * (0.14 + 0.05 * (k % 2)) + q[:, 1] * h * 0.62], 1) + r.normal(0, 2.0, q.shape)
                cv2.polylines(core, [(q * 16).astype(np.int32)], False, 255, int(width * r.uniform(0.85, 1.1)), cv2.LINE_AA, 4)
                if r.random() < 0.55:                                # it ran where the can stood still
                    e = q[r.integers(len(q) // 2, len(q))]
                    L = r.uniform(0.05, 0.24) * h
                    cv2.line(core, tuple((e * 16).astype(int).tolist()), ((e + [0, L + width * 0.4]) * 16).astype(int).tolist(), 235, max(2, int(width * 0.16)), cv2.LINE_AA, 4)
        c = cv2.GaussianBlur(core, (0, 0), width * 0.10).astype(F) / 255
        mist = cv2.GaussianBlur(core, (0, 0), width * 0.55).astype(F) / 255
        P = np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1).reshape(-1, 2).astype(F)
        g = G.fbm(np.column_stack([P, P[:, 0] * 0]), 3.0, 5, 2).reshape(h, w)
        ink(name, np.clip(np.maximum(c, (mist * 0.75 + g * 0.35 - 0.18) * (mist > 0.04)), 0, 1), rgb)

    def pen(name, lines, rgb, size, font, wax=False):
        x0, y0, x1, y1, _ = TAGS[name]
        im = Image.new("L", (x1 - x0, y1 - y0), 0)
        d = ImageDraw.Draw(im)
        size = int(min(size, *(100.0 * (x1 - x0 - 70) / ImageFont.truetype(font, 100).getlength(s) for s in lines)))
        for i, s in enumerate(lines):
            f = ImageFont.truetype(font, size)
            x, y = 26 + r.uniform(0, 14), 14 + i * size * 0.70
            for dx, dy in ((0, 0), (1.6, 0.8), (-1.2, 1.4), (0.8, -1.5), (2.6, 2.0)):
                d.text((x + dx, y + dy), s, font=f, fill=255)
        a = np.asarray(im, F) / 255
        if wax:
            P = np.stack(np.meshgrid(np.arange(a.shape[1]), np.arange(a.shape[0])), -1).reshape(-1, 2).astype(F)
            a = a * np.clip(0.75 + 1.1 * G.fbm(np.column_stack([P, P[:, 0] * 0]), 5.0, 9, 3).reshape(a.shape), 0, 1)
        a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).rotate(r.uniform(-2.5, 2.5), Image.BICUBIC), F) / 255
        ink(name, a, rgb)
    hand = "/root/.fonts/ReenieBeanie.ttf"
    spray("KEZ", "KEZ", (22, 22, 24), 40, 40)
    spray("TASH", "TASH 4 GAZ", (150, 158, 166), 26, 21)
    pen("PRICE", ("90p?  FOR THIS?",), (24, 24, 30), 230, hand)
    pen("WOZ", ("DAZ WOZ ERE  94", "so was his mum"), (24, 30, 70), 168, hand)
    for k, (a, b) in (("CRACK1", ("C7", "3 mm")), ("CRACK2", ("C7", "4 mm")), ("CRACK3", ("C7", "6 mm !!"))):
        pen(k, (a, b), (30, 66, 150), 150, hand, True)
    save("T_Garage_Tags", col[..., 0], col[..., 1], col[..., 2], cov)


if __name__ == "__main__":
    want = sys.argv[1:] or ["floor", "ceiling", "columns", "ramp", "grime", "chalk", "tags"]
    for k in want:
        globals()[k]()
