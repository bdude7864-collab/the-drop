"""THE DROP - the shop's own surfaces, put together from the photographs in source/polyhaven (Linux side: python3 blender/shop/td_shop_surfaces.py [out folder]).

  T_Shop_Floor_BC/_N      the whole floor of the shop, 8.0 m along the picture and 5.2 m up it (up is the left-hand wall): old vinyl tiles, the path worn between
                          door, counter and back, the clean places where the freezer and the free-standing shelf stood and the tracks of their feet
  T_Shop_Whitewash_BC/_N  2.4 m of cellar wall: brick under lime wash that comes off in scales
  T_Shop_Metal_BC/_N      2 m of painted sheet metal without its colour (the material gives it one), with rust round the holes and runs under them
  T_Shop_PaintWood_BC/_N  1.6 m of painted boards, the grain up the picture; the alpha says where there is paint (white) and where bare wood
Elsewhere the alpha says how dull a spot is. Normals have green down the picture's way, like the sources (DirectX).
"""
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from td_shop_draw import F, noise  # noqa: E402

PH = os.environ.get("TD_PHOTOS", os.path.join(HERE, "..", "..", "source", "polyhaven"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "export", "shop", "tex")


def photo(name, kind, px):
    for p in (os.path.join(PH, "%s_%s" % (name, kind)), os.path.join(PH, name, "%s_%s" % (name, kind))):
        for k in ("_4k.jpg", "_2k.jpg"):
            if os.path.exists(p + k):
                a = cv2.imread(p + k)[..., ::-1]
                return cv2.resize(a, (px, px), interpolation=cv2.INTER_AREA).astype(F)
    raise SystemExit("no photograph " + name)


def wrap(h, w, cell, seed, octaves=4):
    """Noise that meets itself at the edges."""
    rng = np.random.default_rng(seed)
    out, amp = np.zeros((h, w), F), 1.0
    for o in range(octaves):
        gh, gw = max(2, int(round(h / max(1.0, cell / 2 ** o)))), max(2, int(round(w / max(1.0, cell / 2 ** o))))
        g = rng.standard_normal((gh, gw)).astype(F)
        g = np.pad(g, 3, mode="wrap")
        big = cv2.resize(g, None, fx=w / gw, fy=h / gh, interpolation=cv2.INTER_CUBIC)
        y, x = int(round(3 * h / gh)), int(round(3 * w / gw))
        out += amp * big[y:y + h, x:x + w]
        amp *= 0.55
    return out / 1.6


def normal(height, strength):
    """Height (in pixels) to a DirectX normal map."""
    height = height.astype(F)
    dx = cv2.Sobel(np.pad(height, 2, mode="wrap"), cv2.CV_32F, 1, 0, ksize=3)[2:-2, 2:-2] / 8 * strength
    dy = cv2.Sobel(np.pad(height, 2, mode="wrap"), cv2.CV_32F, 0, 1, ksize=3)[2:-2, 2:-2] / 8 * strength
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def blend(n1, n2):
    """Two normal maps on top of one another (n2 a photograph, 0 to 255)."""
    b = n2 / 127.5 - 1
    n = np.dstack([n1[..., 0] + b[..., 0], n1[..., 1] + b[..., 1], n1[..., 2] * np.maximum(b[..., 2], 0.05)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def save(name, rgb, a=None):
    x = np.clip(rgb, 0, 255).astype(np.uint8)[..., ::-1]
    if a is not None:
        x = np.dstack([x, np.clip(a * 255, 0, 255).astype(np.uint8)])
    cv2.imwrite(os.path.join(OUT, name + ".png"), x, [cv2.IMWRITE_PNG_COMPRESSION, 4])
    print(name, x.shape)


def over(a, c, m):
    m = np.clip(m, 0, 1)[..., None]
    return a * (1 - m) + np.array(c, F) * m


# ------------------------------------------------------------------ the shop's floor
def floor():
    W, H, LX, LY = 4096, 2048, 8.0, 5.2
    X = (np.arange(W, dtype=F) + 0.5) / W * LX
    Y = 2.6 - (np.arange(H, dtype=F) + 0.5) / H * LY
    X, Y = np.meshgrid(X, Y)
    n1, n2, n3 = noise(H, W, 420, 1, 5), noise(H, W, 90, 2, 5), noise(H, W, 12, 3, 4)
    warp = 0.004 * noise(H, W, 300, 4, 2)
    T = 0.305
    tx, ty = (X + warp + 0.11) / T, (Y + warp + 0.07) / T
    ix, iy = np.floor(tx).astype(int), np.floor(ty).astype(int)
    fx, fy = tx - ix, ty - iy
    rng = np.random.default_rng(7)
    tone = rng.normal(0, 1, (64, 64)).astype(F)
    t = tone[(iy + 20) % 64, ix % 64]
    dark = ((ix + iy) % 2 == 0)
    base = np.where(dark[..., None], np.array((124, 60, 44), F), np.array((205, 191, 156), F))
    # marbling, along the tile and across it by turns
    ma, mb = cv2.resize(noise(H // 8, W, 34, 5, 4), (W, H), interpolation=cv2.INTER_CUBIC), cv2.resize(noise(H, W // 8, 34, 6, 4), (W, H), interpolation=cv2.INTER_CUBIC)
    m = np.where(((ix + iy) // 2 + ix) % 2 == 0, ma, mb)
    vein = np.clip(m * 1.3 - 0.35, 0, 1)
    base = base * (1 + 0.055 * t[..., None] + 0.05 * m[..., None])
    base = np.where(dark[..., None], over(base, (176, 118, 92), vein * 0.40), over(base, (150, 128, 92), vein * 0.36))
    e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * T                                                # metres to the nearest joint
    joint = np.clip(1 - e / 0.0016, 0, 1)
    height = -joint * 1.4 + 0.25 * t * np.clip(e / 0.01, 0, 1)
    # where feet go: from the door along the counter to the back, and to the freezer
    way = [(-0.2, -1.25), (1.0, -1.15), (2.2, -0.86), (3.4, -0.80), (4.8, -0.72), (6.2, -0.55), (7.0, 0.1), (7.1, 0.9)]
    side = [(1.0, -1.0), (1.3, 0.9), (1.5, 1.55), (3.2, 1.60), (5.4, 1.55), (6.2, 0.2)]

    def along(pts):
        d = np.full((H // 4, W // 4), 9.0, F)
        x, y = X[::4, ::4], Y[::4, ::4]
        for (a, b), (c, q) in zip(pts, pts[1:]):
            L = (c - a) ** 2 + (q - b) ** 2
            s = np.clip(((x - a) * (c - a) + (y - b) * (q - b)) / L, 0, 1)
            d = np.minimum(d, np.hypot(x - a - s * (c - a), y - b - s * (q - b)))
        return cv2.resize(d, (W, H), interpolation=cv2.INTER_LINEAR)
    d1, d2 = along(way), along(side)
    wear = np.clip(1.15 * np.exp(-(d1 / 0.42) ** 2) + 0.55 * np.exp(-(d2 / 0.36) ** 2), 0, 1.2)
    stand = np.exp(-(((X - 3.15) / 0.62) ** 2 + ((Y + 0.82) / 0.30) ** 2)) + 0.8 * np.exp(-(((X - 0.25) / 0.5) ** 2 + ((Y + 1.25) / 0.45) ** 2))      # in front of the till, and inside the door
    # what never saw a foot or a mop: the old places of the freezer and the free-standing shelf
    def box(x0, x1, y0, y1, soft=0.012):
        return np.clip(np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)) / soft + 0.5 + 0.35 * n3, 0, 1)
    was_freezer, was_shelf = box(7.27, 7.95, 0.27, 1.54), box(2.75, 5.10, 0.24, 0.92)
    left, till = box(0.86, 5.72, 2.17, 2.70), box(2.2, 4.6, -1.76, -1.22)
    clean = np.clip(was_freezer + was_shelf + left * 0.8 + till, 0, 1)
    # the photograph's scratches and spots, twice over
    ph = photo("concrete_floor_worn_001", "diff", 2048)
    g = ph.mean(2)
    g = (g - cv2.GaussianBlur(g, (0, 0), 40)) / 24.0
    scr = np.tile(g, (1, 2)) * 1.0 + 0.8 * cv2.resize(np.tile(g[::-1, ::-1], (2, 4)), (W, H), interpolation=cv2.INTER_AREA)
    # worn: the pattern goes grey and pale, its polish off
    k = np.clip(wear * (0.62 + 0.22 * n1 + 0.10 * n2), 0, 0.85)
    grey = base.mean(2, keepdims=True) * np.array((1.03, 0.99, 0.91), F) * 0.92 + 12
    base = base * (1 - k[..., None]) + grey * k[..., None]
    base += (scr * (5.0 + 12.0 * np.clip(wear, 0, 1)))[..., None]
    # worn through: first the black backing, then the boards
    q = stand * 1.05 + 0.42 * n1 + 0.30 * n2 + 0.10 * n3 - 0.55 * np.clip(e / 0.06, 0, 1)
    thru = np.clip((q - 0.66) * 7, 0, 1) * (1 - clean)
    thru2 = np.clip((q - 0.98) * 7, 0, 1) * (1 - clean)
    base = over(base, (46, 38, 32), thru * 0.93)
    boards = photo("weathered_brown_planks", "diff", 1024)
    by, bx = ((Y / 1.8) * 1024).astype(int) % 1024, ((X / 1.8) * 1024).astype(int) % 1024
    base = base * (1 - thru2[..., None]) + boards[by, bx] * 0.80 * thru2[..., None]
    height -= thru * 1.6 + thru2 * 1.2
    # dirt: in the joints, along the walls, round the feet of things
    wall = np.minimum(np.minimum(X, 8.0 - X), np.minimum(Y + 2.6, 2.6 - Y))
    grime = np.clip(0.34 + 0.28 * n1 + 0.20 * n2 + 0.9 * np.exp(-wall / 0.10) + 0.35 * np.exp(-wall / 0.45) - 0.45 * wear, 0, 1)
    edge = np.zeros((H, W), F)
    for b in (was_freezer, was_shelf, left):
        edge = np.maximum(edge, 4 * b * (1 - b))
        s = cv2.GaussianBlur(b, (0, 0), 14)
        edge = np.maximum(edge, np.clip(s * (1 - b) * 1.7, 0, 1))
    grime = np.clip(grime * (1 - 0.88 * clean) + 0.95 * edge * (0.75 + 0.3 * n2), 0, 1)
    base = base * (1 - (grime * 0.52)[..., None] * (1 - np.array((0.42, 0.34, 0.24), F)))
    base = base * (1 - (joint * (0.45 + 0.45 * grime) * (1 - thru))[..., None])
    base = over(base, (226, 214, 180), was_freezer * 0.10)
    # rust from the freezer's feet, and the tracks they cut on the way down
    feet, tracks = np.zeros((H, W), F), np.zeros((H, W), F)
    for fy0 in (0.33, 1.47):
        for fx0 in (7.33, 7.88):
            r = np.hypot(X - fx0, Y - fy0)
            feet = np.maximum(feet, np.exp(-(r / 0.035) ** 2) + 0.55 * np.exp(-((r - 0.045) / 0.012) ** 2))
            y = fy0 + 0.018 * np.sin(X * 9 + fy0) + 0.004 * n3
            on = np.clip((fx0 - X) / 0.02, 0, 1) * np.clip((X - (fx0 - 1.24)) / 0.02, 0, 1)
            w = 0.014 + 0.005 * np.sin(X * 31 + fy0 * 7) + 0.003 * n3
            tracks = np.maximum(tracks, on * np.clip((w - np.abs(Y - y)) / 0.003, 0, 1) * np.clip(0.75 + 0.6 * noise(H, W, 26, int(fy0 * 10 + fx0 * 7), 2), 0, 1))
    for y0 in (0.27, 0.56, 0.90):                                           # the shelf's feet: it went the same way, turning
        a = np.clip((X - 1.75) / (2.80 - 1.75), 0, 1)
        y = y0 + (1 - a) * (0.10 - 0.25 * (y0 - 0.56)) + 0.005 * n3
        on = np.clip((X - 1.72) / 0.02, 0, 1) * np.clip((2.80 - X) / 0.02, 0, 1)
        tracks = np.maximum(tracks, 0.8 * on * np.clip((0.006 - np.abs(Y - y)) / 0.003, 0, 1) * np.clip(0.6 + 0.8 * noise(H, W, 34, int(y0 * 30), 2), 0, 1))
    base = over(base, (112, 54, 24), feet * 0.80)
    base = over(base, (58, 48, 40), tracks * 0.85)
    burr = np.clip(cv2.GaussianBlur(tracks, (0, 0), 2.2) * 1.6 - tracks, 0, 1)
    base = over(base, (222, 208, 176), burr * 0.55)
    height += -tracks * 2.6 + burr * 1.3
    # spills: something orange that was squash, something dark that was not
    for x0, y0, r, c, s in ((1.95, 1.35, 0.33, (150, 78, 20), 11), (5.55, -0.35, 0.24, (70, 34, 30), 12), (4.75, 1.75, 0.20, (190, 184, 168), 13)):
        r1 = np.hypot(X - x0, (Y - y0) * 1.3) + 0.09 * noise(H, W, 130, s, 3)
        base = over(base, c, np.clip((r - r1) * 60, 0, 1) * 0.28 + np.clip(1 - np.abs(r1 - r) / 0.007, 0, 1) * 0.55)
    # the water has been here: silt that thins out uphill, and the line where it stood for an hour
    up = X + 0.10 * noise(H, W, 500, 21, 3) + 0.03 * n2
    silt = np.clip((4.45 - up) / 4.0, 0, 1) ** 0.7 * np.clip(0.52 + 0.38 * n1 + 0.25 * n2, 0, 1)
    base = over(base, (104, 88, 64), silt * 0.62)
    for x0, s in ((4.62, 0.75), (4.38, 0.55), (4.93, 0.35)):
        base = over(base, (74, 58, 40), np.exp(-((up - x0) / 0.011) ** 2) * s * np.clip(0.75 + 0.5 * n2, 0, 1))
    scum = np.clip(noise(H, W, 9, 22, 3) + 0.4 * n2 - 1.05, 0, 1) * np.exp(-((up - 4.55) / 0.22) ** 2)
    base = over(base, (52, 42, 30), scum * 1.6)
    rough = np.clip(0.50 + 0.22 * wear * 0.6 + 0.12 * n1 + 0.05 * scr + 0.25 * grime - 0.28 * clean + 0.4 * thru + 0.2 * silt, 0.05, 0.97)
    height += scr * 0.10 + 0.5 * cv2.GaussianBlur(noise(H, W, 220, 31, 2), (0, 0), 8)
    save("T_Shop_Floor_BC", base * 0.92, rough)
    n = normal(height, 0.9)
    n = cv2.resize(n, (2048, 1024), interpolation=cv2.INTER_AREA)
    save("T_Shop_Floor_N", (n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5) * 255)


# ------------------------------------------------------------------ the cellar's walls
def whitewash():
    P = 2048
    brick, nb = photo("medieval_red_brick", "diff", P), photo("medieval_red_brick", "nor_dx", P)
    plaster, np_ = photo("white_plaster_02", "diff", P), photo("white_plaster_02", "nor_dx", P)
    n1, n2, n3 = wrap(P, P, 520, 1, 5), wrap(P, P, 120, 2, 5), wrap(P, P, 16, 3, 4)
    lum = brick.mean(2)
    joint = np.clip((cv2.GaussianBlur(lum, (0, 0), 3) - 128) / 30, 0, 1)
    k = 0.55 * n1 + 0.60 * n2 + 0.30 * n3 - 0.25 * joint
    lim = 0.52
    gone = np.clip((k - lim) * 9, 0, 1)                                     # down to the brick
    thin = np.clip((k - lim + 0.55) * 1.7, 0, 1) * (1 - gone)               # washed thin
    rim = np.clip(1 - np.abs(k - lim) * 14, 0, 1)
    pl = plaster / plaster.mean((0, 1), keepdims=True)
    wash = np.array((206, 199, 180), F) * (0.55 + 0.45 * pl) * (1 + 0.05 * n2 + 0.05 * n3)[..., None]
    old = brick * 0.62 + np.array((60, 52, 44), F) * 0.25
    a = wash * (1 - 0.42 * thin[..., None]) + brick * np.array((0.92, 0.95, 0.98), F) * 0.42 * thin[..., None]
    a = a * (1 - gone[..., None]) + old * gone[..., None]
    a = over(a, (236, 230, 214), rim * (1 - gone) * 0.45)
    mould = np.clip(wrap(P, P, 260, 5, 5) * 0.8 + 0.35 * n3 - 0.72, 0, 1)
    a = over(a, (66, 72, 56), mould * 0.85)
    salt = np.clip(wrap(P, P, 200, 6, 5) * 0.8 + 0.5 * n3 - 0.95, 0, 1)
    a = over(a, (228, 226, 220), salt * 1.1)
    h = cv2.GaussianBlur((1 - gone) * 3.2, (0, 0), 1.0) + 0.5 * n3 * (1 - gone)
    n = blend(normal(h, 1.0), nb)
    n = blend(n, np_ * 0.5 + 127.5 * 0.5 * np.array((1, 1, 1), F) + np.array((0, 0, 63.75), F))
    save("T_Shop_Whitewash_BC", a, np.clip(0.56 + 0.1 * n2 - 0.1 * mould, 0, 1))
    save("T_Shop_Whitewash_N", (n * 0.5 + 0.5) * 255)


# ------------------------------------------------------------------ painted sheet metal without its colour
def metal():
    P = 2048
    d, n, arm = photo("green_metal_rust", "diff", P), photo("green_metal_rust", "nor_dx", P), photo("green_metal_rust", "arm", P)
    med = np.median(d.reshape(-1, 3), 0)
    far = np.clip(((d[..., 0] - d[..., 1]) - (med[0] - med[1]) - 10) / 26, 0, 1)                                    # redder than the paint: rust and its runs
    far = cv2.GaussianBlur(far, (0, 0), 1.2)
    lum = d.mean(2) / d.mean(2).mean()
    flat = np.clip(1 + (lum / cv2.GaussianBlur(lum, (0, 0), 160) - 1) * 0.85, 0.2, 1.7)
    n1, n2 = wrap(P, P, 420, 11, 5), wrap(P, P, 60, 12, 5)
    grey = 206 * flat * (1 + 0.03 * n1 + 0.02 * n2)
    a = np.dstack([grey, grey * 0.995, grey * 0.975])
    rust = np.clip(d * np.array((2.1, 1.35, 0.95), F), 0, 235)
    a = a * (1 - far[..., None]) + rust * far[..., None]
    spots = np.clip(wrap(P, P, 14, 13, 3) + 0.7 * n1 - 1.75, 0, 1)                                                   # pinholes
    a = over(a, (120, 62, 30), spots * 1.4)
    save("T_Shop_Metal_BC", a, np.clip(0.42 + (arm[..., 1] / 255 - np.median(arm[..., 1]) / 255) * 0.9 + 0.07 * n1 + 0.4 * far + 0.3 * spots, 0.05, 0.95))
    save("T_Shop_Metal_N", n)


# ------------------------------------------------------------------ old paint on wood
def bareboard(P):
    """The grain of the weathered planks as one endless board, running up the picture, and its fine relief."""
    d = np.rot90(photo("weathered_brown_planks", "diff", P)).copy()
    # four planks side by side, each stretched to a quarter of the picture, their joins hidden in one another
    grain = np.hstack([cv2.resize(d[:, slice(int(P * c), int(P * c) + int(P * 0.066))], (P // 4, P), interpolation=cv2.INTER_CUBIC) for c in (0.386, 0.081, 0.542, 0.700)])
    roll = np.roll(grain, P // 8, 1)
    x = np.arange(P) % (P // 4)
    m = np.clip(np.minimum(x, P // 4 - x) / (P / 32.0), 0, 1)[None, :, None].astype(F)
    grain = grain * m + roll * (1 - m)
    y = np.arange(P, dtype=F)
    m = np.clip(np.minimum(y, P - 1 - y) / (P / 14.0), 0, 1)[:, None, None]
    grain = grain * m + np.roll(grain, P // 2, 0) * (1 - m)
    g = grain.mean(2)
    return grain, (g - cv2.GaussianBlur(g, (0, 0), 14)) / 20.0


def paintwood():
    P = 2048
    grain, fine = bareboard(P)
    n1, n2, n3 = wrap(P, P, 460, 21, 5), wrap(P, P, 90, 22, 5), wrap(P, P, 14, 23, 3)
    up = cv2.resize(np.random.default_rng(9).standard_normal((P // 90, P // 5)).astype(F), (P, P), interpolation=cv2.INTER_CUBIC)            # cracks along the grain
    k = 0.42 * n1 + 0.40 * n2 + 0.24 * n3 + 0.30 * up - 0.26 * fine
    lim = 1.02
    bare = np.clip((k - lim) * 9, 0, 1)
    crack = np.clip((up - 1.55) * 2.4 + 0.3 * n3, 0, 1) * np.clip(0.4 + n1, 0, 1)
    bare = np.maximum(bare, crack * 0.85)
    rim = np.clip(1 - np.abs(k - lim) * 13, 0, 1) * (1 - bare)
    paint = 214 * (1 + 0.028 * fine + 0.03 * n1 + 0.02 * n2)
    a = np.dstack([paint, paint, paint * 0.99])
    a = a * (1 - 0.16 * np.clip(-n1, 0, 1))[..., None]
    a = over(a, (250, 250, 246), rim * 0.35)
    wood = grain * np.array((1.02, 1.02, 1.04), F) * 1.05 + 8
    a = a * (1 - bare[..., None]) + wood * bare[..., None]
    h = cv2.GaussianBlur((1 - bare) * 3.0, (0, 0), 0.8) + fine * 0.7 + rim * 0.8
    save("T_Shop_PaintWood_BC", a, 1 - bare)
    save("T_Shop_PaintWood_N", (normal(h, 0.9) * 0.5 + 0.5) * 255)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in ([globals()[q] for q in sys.argv[2:]] or (floor, whitewash, metal, paintwood)):
        f()
