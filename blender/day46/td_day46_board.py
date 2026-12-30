"""THE DROP - the last mission: the notice board of the site: two treated posts, a printed panel on two battens, and one line that somebody added by hand.

  python3 blender/day46/td_day46_board.py            writes export/day46/SM_Day46_Board.fbx, T_Day46_Board_*

Origin on the ground in the middle between the posts; the face looks to -y in Unreal's axes, so x runs to the reader's left there. Millimetres here, y the other way round than in Unreal."""
import os
import sys

os.environ["TD_UP45_SET"] = "Day46"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "up45"))

import cv2  # noqa: E402

from td_up45_kit import F, G, PI, bake, cells, edges, fbm, math, mud, np, read, rng, rot, sm, words, write  # noqa: E402

WIDE, HIGH, TOP, POST, GAP = 1200.0, 800.0, 1950.0, 95.0, 1250.0
FACE = 36.5                                                            # where the panel's front is; the posts stand out in front of it by 11 mm
MID = TOP - HIGH / 2
BOLTS = [(sx * 560.0, sy * 360.0) for sx in (-1, 1) for sy in (-1, 1)]  # on the panel: to the reader's right, up
SANS, BOLD = ("/usr/share/fonts/truetype/adf/GilliusADF-%s.otf" % k for k in ("Regular", "Bold"))
HAND = "/root/.fonts/ReenieBeanie.ttf"
AY = rot((1, 0, 0), -90)                                               # what turns round z turns round the way the face looks


def on(a, b, h):
    """a: to the reader's right, b: up, from the panel's middle; h: in front of it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    bow = 2.6 * np.sin((a / WIDE + 0.5) * PI) * np.cos(b / HIGH * PI) - 1.8 * np.clip((a - 420) / 180, 0, 1) ** 2 * np.clip((-b - 240) / 160, 0, 1)
    return np.stack([-a, 0 * a + FACE - 2 + bow + h, MID + b], -1)


def board(m):
    k = dict(obj="Board")
    g = rng(4)
    for s in (-1, 1):
        def lean(p, s=s):                                              # nobody sets two posts alike, and wood moves while it dries
            t = p[..., 2:] / 2050
            x, y, z = p[..., :1], p[..., 1:2], p[..., 2:]
            c = s * (GAP + POST) / 2
            a = math.radians(1.6 * s) * t
            x, y = c + (x - c) * np.cos(a) - y * np.sin(a) + 5 * s * np.sin(t * 2.4), (x - c) * np.sin(a) + y * np.cos(a) + 3 * np.sin(t * 3 + s)
            return np.concatenate([x, y, z - 15 * np.clip((z - 2044) / 6, 0, 1) * np.maximum(np.abs(p[..., :1] - c), np.abs(p[..., 1:2])) / (POST / 2)], -1)
        m.box("post", (s * (GAP + POST) / 2, 0, 850), (POST, POST, 2400), 5, seg=2, n=(4, 4, 20), deform=lean, dens=0.62, **k)
    for z in (MID + 360, MID - 360):
        m.box("batten", (0, FACE - 4 - 22.5, z), (GAP + 4, 45, 70), 3, n=(8, 1, 1), dens=0.40, **k)
        for s in (-1, 1):                                              # what holds the battens to the posts, behind
            m.box("zinc", (s * (GAP / 2 - 26), FACE - 4 - 45 - 1.5, z), (50, 3, 44), 0.8, dens=0.5, **k)
            m.box("zinc", (s * (GAP / 2 - 1.5), FACE - 4 - 45 - 20, z), (3, 40, 44), 0.8, dens=0.5, **k)
            for dz in (-11, 11):
                m.lathe("zinc", [(5, 0), (4.6, 2), (0.01, 2.8)], 10, rot((1, 0, 0), 90), (s * (GAP / 2 - 28 + dz), FACE - 4 - 45 - 3, z + dz), smooth=50, dens=0.5, **k)
    q = np.concatenate([np.array([(sx * (WIDE / 2 - 9) + 9 * math.cos(t), sy * (HIGH / 2 - 9) + 9 * math.sin(t)) for t in np.linspace(a, a + PI / 2, 6)]) for sx, sy, a in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI))])
    m.slab("panel", q, [], 4.0, 0.35, lambda p, h: on(p[:, 0], p[:, 1], h), step=60, dens_back=0.25, dens=1.0, **k)
    for a, b in BOLTS:
        P = on(a, b, 2.0)
        m.lathe("zinc", [(14.5, -0.5), (14.5, 1.3), (11.5, 1.6)], 28, AY, P, smooth=35, dens=1.0, **k)
        m.lathe("zinc", [(11, 1.2), (10.6, 2.8), (8.4, 4.8), (4.5, 6.1), (0.01, 6.6)], 28, AY @ rot((1, 0, 0), g.normal(0, 1)), P, smooth=60, dens=1.0, **k)
        m.lathe("zinc", [(0.01, -61), (6.5, -61), (7.5, -60), (7.5, -54), (13, -53.6), (13, -47), (0.01, -46.8)], 6, AY, P, smooth=25, dens=0.4, **k)


def by_hand(im, px, text, x, y, size, seed, turn=-2.6, bold=3.4):
    """Written with a thick marker: every letter a little different, the line climbs."""
    g = rng(seed)
    for w in text.split(" "):
        for c in w:
            t = np.zeros((int(size * 2 * px), int(size * 2 * px)), F)
            words(t, px, c, size, size * 1.3, size * g.uniform(0.94, 1.07), HAND, bold=bold)
            M = cv2.getRotationMatrix2D((size * px, size * 1.1 * px), g.normal(-turn, 2.2), 1.0)
            t = cv2.warpAffine(t, M, t.shape[::-1])
            col = np.where(t.max(0) > 0.3)[0]
            wide = (col[-1] - col[0]) / px if len(col) else 0
            i, j = int((y + g.normal(0, 1.6) - size * 1.3) * px), int(x * px - col[0])
            t = t[:max(0, im.shape[0] - i), :max(0, im.shape[1] - j)]
            im[i:i + t.shape[0], j:j + t.shape[1]] = np.maximum(im[i:i + t.shape[0], j:j + t.shape[1]], t)
            x += wide + size * g.uniform(0.035, 0.075)
            y += math.tan(math.radians(turn)) * (wide + 3)
        x += size * 0.26
    return x


def print_():
    """What stands on it: two pictures, the print and the marker; pixels per millimetre."""
    px = 3.0
    a, b = np.zeros((int(HIGH * px), int(WIDE * px)), F), np.zeros((int(HIGH * px), int(WIDE * px)), F)
    left = 84.0
    for text, y, size, face, gap in (("LOW BANK CAVE", 170, 128, BOLD, 2.6), ("PROTECTED SITE", 272, 92, BOLD, 2.4), ("Low Bank Borough Council", 372, 50, SANS, 0.4),
                                     ("Survey in progress. Ropes in use below.", 474, 57, SANS, 0.3), ("Please leave them alone.", 543, 57, SANS, 0.3)):
        words(a, px, text, left, y, size, face, anchor="ls", gap=gap)
    a[int(303 * px):int(306.5 * px), int(left * px):int((WIDE - left) * px)] = 1
    end = by_hand(b, px, "and the lamp. thank you", left + 20, 688, 108, 7)
    print("the line by hand ends at %.0f of %.0f mm" % (end, WIDE), flush=True)
    return a, b, px


def paint(A):
    p, n, l = A.p, A.n, A.l
    x, y, z = p.T
    e = edges(A)
    n1, n2, n3 = fbm(p, 230, 1), fbm(p, 34, 2), fbm(p, 4.5, 3, 3)
    A.lay(np.ones(A.k, F), (0.06, 0.06, 0.06), 0.85, 0.0)
    # ---- wood: pine, pressed full of green salts, a winter grey on it; it has split along the grain
    w = A.on("post", "batten")
    along = np.where(A.on("post"), z, x)
    a_, b_ = np.where(A.on("post"), x - np.sign(x) * (GAP + POST) / 2, z), y
    ring = np.hypot(a_ + 31 + 4 * np.sin(along / 330), b_ - 24 + 5 * np.sin(along / 410 + 2)) + 3.5 * fbm(np.stack([along * 0.05, a_, b_], 1).astype(F), 26, 5, 3)
    late = sm(0.25, 0.92, np.mod(ring / 6.4, 1)) * sm(1.0, 0.94, np.mod(ring / 6.4, 1))
    fibre = fbm(np.stack([along * 0.03, a_, b_], 1).astype(F), 3.2, 6, 4)
    A.lay(w, (0.172, 0.150, 0.096), 0.90)
    A.lay(w * late * 0.62, (0.100, 0.079, 0.045), 0.92)
    A.lay(w * np.clip(0.42 + 0.9 * n1 + 0.45 * fibre, 0, 0.85), (0.150, 0.145, 0.122), 0.94)
    A.lay(w * sm(0.05, 0.35, fibre) * 0.45, (0.080, 0.068, 0.046), 0.94)
    A.h += w * (0.45 * fibre - 0.18 * late)
    for kx, kz, s in ((-672, 1540, 1), (-650, 620, 1), (690, 1080, 1), (662, 1790, 1), (-690, 1130, -1)):      # knots
        d = np.hypot((x - kx) / 13, (z - kz) / 19) * (1 + 0.25 * n2)
        k = A.on("post") * (np.sign(y) == s) * (np.abs(n[:, 1]) > 0.8)
        A.lay(k * sm(1.25, 0.85, d), (0.060, 0.036, 0.019), 0.88)
        A.lay(k * sm(0.25, 0.0, np.abs(d - 1.1)) * 0.6, (0.040, 0.026, 0.015), 0.92)
        A.h -= 0.5 * k * sm(1.2, 0.9, d)
    for u0, z0, z1, wide, sx, face in ((-12, 900, 1980, 2.6, -1, 1), (17, 180, 1250, 1.7, -1, 1), (6, 420, 2046, 2.9, 1, 1), (-22, 1200, 1900, 1.4, 1, 1), (10, 300, 1700, 2.4, -1, -1), (-8, 700, 2046, 2.2, 1, -1), (4, 500, 1600, 2.0, -1, 0), (-10, 800, 2046, 2.6, 1, 0)):
        c = np.where(face == 0, y, x - sx * (GAP + POST) / 2) - u0 - 7 * fbm(np.stack([0 * z + u0 * 9, 0 * z, z], 1).astype(F), 260, 9, 3)
        k = A.on("post") * (np.sign(x) == sx) * ((np.sign(y) == face) * (np.abs(n[:, 1]) > 0.8) if face else (np.abs(n[:, 0]) > 0.8))
        t = np.clip(np.minimum(z - z0, z1 - z) / 260, 0, 1) if z1 < 2040 else np.clip((z - z0) / 260, 0, 1)
        g = k * sm(0.5 * wide * t + 0.5, 0.5 * wide * t - 0.3, np.abs(c)) * (t > 0)
        A.lay(g, (0.014, 0.011, 0.008), 0.96)
        A.h -= 2.2 * g
    up = A.on("post") & (n[:, 2] > 0.6)
    A.lay(up * (0.5 + 0.4 * late), (0.074, 0.066, 0.048), 0.95)
    A.lay(up * np.clip(0.3 + 1.4 * n2, 0, 0.8), (0.052, 0.066, 0.030), 0.95)
    # ---- the panel: off-white film on aluminium, a black core that shows at its edge
    s = A.on("panel")
    front = s & (n[:, 1] > 0.7)
    A.lay(s, (0.205, 0.205, 0.200), 0.60, 0.4)
    A.lay(s * (np.abs(l[:, 2]) < 1.55) * (np.abs(n[:, 1]) < 0.6), (0.016, 0.016, 0.016), 0.80, 0.0)
    A.lay(front, (0.430, 0.424, 0.388), 0.66, 0.0)
    ink, pen, px = print_()
    u, v = l[:, 0] + WIDE / 2, HIGH / 2 - l[:, 1]
    ink = read(ink, px, u, v)
    A.lay(front * ink * 0.97, (0.016, 0.050, 0.030), 0.62)
    pen = read(pen, px, u + 0.5 * n3, v + 0.5 * n2)
    dry = sm(-0.55, -0.15, fbm(np.stack([u, v, 0 * u], 1).astype(F) * np.array([0.3, 1, 1], F), 9, 15, 3) + 0.5 * n1)
    A.lay(front * pen * (0.80 + 0.17 * dry), np.array([0.022, 0.022, 0.030], F) * np.ones((A.k, 1), F), 0.52)
    # one winter: a grey film that the rain has drawn down, runs under the bolts, green where it stays wet, splashes
    rain = fbm(np.stack([u, v * 0.045, 0 * u], 1).astype(F), 17, 17, 4) + 0.5 * n1
    A.lay(front * np.clip(0.11 + 0.42 * rain + 0.10 * n2, 0.03, 0.42) * (1 - 0.72 * np.maximum(ink, pen)), (0.205, 0.196, 0.165), 0.78)
    A.lay(front * sm(0.16, 0.42, rain) * 0.30, (0.120, 0.110, 0.085), 0.80)
    A.lay(front * np.clip(sm(46, 0, v) * (0.55 + 1.0 * n2) + sm(20, 0, np.minimum(u, WIDE - u)) * (0.40 + 1.0 * n2), 0, 0.6), (0.130, 0.122, 0.095), 0.82)
    for i, (a, b) in enumerate(BOLTS):
        d, down = np.abs(l[:, 0] - a - 5 * fbm(np.stack([0 * v + 50 * i, v, 0 * v], 1).astype(F), 70, 19, 2)), b - l[:, 1]
        for off, wide, long, much in ((0.0, 9.0, 360.0, 0.85), (7.5, 3.0, 500.0, 0.80), (-8.5, 2.4, 240.0, 0.80)):
            q = np.abs(l[:, 0] - a - off - 4 * fbm(np.stack([0 * v + 50 * i + off, v, 0 * v], 1).astype(F), 90, 20, 2))
            A.lay(front * sm(wide, wide * 0.25, q) * (down > 6) * sm(long, 20, down + 60 * n1) * much * np.clip(0.7 + 0.9 * n2, 0, 1), (0.118, 0.086, 0.052), 0.80)
        A.lay(front * sm(26, 14, np.hypot(d, down)) * 0.5, (0.110, 0.096, 0.072), 0.84)
    low = sm(120, 0, HIGH - v + 70 * n1 + 26 * n2) * (0.35 + 0.55 * sm(300, 1150, u + 260 * n1))
    A.lay(front * np.clip(low * (0.85 + 0.9 * n2 + 0.5 * n3), 0, 0.80), (0.070, 0.092, 0.038), 0.90)
    A.lay(front * sm(26, 0, HIGH - v + 10 * n2) * 0.5, (0.050, 0.052, 0.030), 0.92)
    a, _, i = cells(p, 15, 23)
    A.lay(front * sm(0.05, -0.02, a + 0.15 * n3 - 0.30 * i ** 5) * (i > 0.5) * sm(-150, 420, v) * 0.7, (0.125, 0.105, 0.075), 0.92)
    # ---- zinc, the green of the posts' shadow side, mud thrown up from the ground
    q = A.on("zinc")
    A.lay(q, np.array([0.250, 0.252, 0.250], F) * (1 + 0.35 * n2)[:, None], 0.58, 0.55)
    A.lay(q * sm(0.0, 0.35, n2 + 0.6 * n3 + 0.2 * e), (0.330, 0.330, 0.315), 0.80, 0.1)
    A.lay(q * sm(0.62, 0.30, A.ao) * 0.7, (0.080, 0.070, 0.052), 0.88, 0.0)
    A.lay(A.on("post") * np.clip(sm(900, 0, z) * (0.30 + 1.0 * n1 + 0.9 * n2) * sm(0.6, -0.5, n[:, 1]), 0, 0.62), (0.058, 0.076, 0.036), 0.94)
    A.lay(A.on("post") * sm(70, -10, z + 40 * n2) * 0.85, (0.050, 0.038, 0.026), 0.92)
    keep = A.on("post").astype(F)
    C, R_ = A.c.copy(), A.r.copy()
    mud(A, 31, 520.0, 1.0, 0.0, (0.066, 0.049, 0.032))
    A.c, A.r = C + (A.c - C) * keep[:, None], R_ + (A.r - R_) * keep
    A.lay(sm(0.55, 0.12, A.ao) * 0.6, (0.036, 0.031, 0.024), 0.94, 0.0)
    A.h += 0.05 * n3 * ~s


if __name__ == "__main__":
    m = G.Mesh()
    m.cut = 1300.0
    board(m)
    A = bake("Board", m, paint, 4096, 2048, rays=32, far=90.0)
    write("Board", [(A, "Board", "Board")], [((-(GAP + POST) / 2, 0, 1000), (POST, POST, 2100)), (((GAP + POST) / 2, 0, 1000), (POST, POST, 2100)), ((0, 10, MID), (GAP, 60, HIGH))])
