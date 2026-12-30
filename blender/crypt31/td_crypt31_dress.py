"""THE DROP - mission 3.1: what stands about in the crypt. Moss's table, battery and lamp, stacked chairs, a hymn board, a saint under a sheet, a stand of candles, a rolled carpet, the vicar's mower.
td_crypt31_gear.py runs it. Millimetres; Unreal's +y is -y here. Everything is made round the origin and set down at its place (SHIFT); the origin of each mesh is the shaft's mouth on the floor."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, unit
from td_crypt31_hand import bar
from td_crypt31_oak import paint_carpet
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
DIRT = np.array([0.060, 0.050, 0.038], F)
N_ = "SM_Crypt31_"
SHIFT = {N_ + "Table": (3300, 3900, 0), N_ + "Battery": (2300, 4300, 0), N_ + "Lamp": (3750, 3950, 762), N_ + "HymnBoard": (400, -5060, 0), N_ + "Saint": (4700, -4300, 0), N_ + "CarpetRoll": (-2700, -4600, 0), N_ + "Mower": (3600, -2900, 0),
         N_ + "Candles": (2700, -1500, 0), N_ + "Chairs": (-3600, 0, 0)}


# ------------------------------------------------------------------ wood
def plank(m, o, a, b, w, t, seed, part="deal", up=(0, 0, 1), dens=1.0):
    """A sawn board from a to b, its edges knocked about."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    s = np.linspace(0, L, max(6, int(L / 45)))
    P = a + (b - a) * (s / L)[:, None]

    def used(X, th, R, T):
        n = fbm(X.reshape(-1, 3) + seed * 311, 60, seed, 3).reshape(R.shape)
        k = fbm(X.reshape(-1, 3) + seed * 517, 17, seed + 1, 3).reshape(R.shape)
        e = sm(0.55, 1.0, np.abs(np.sin(2 * th)))[None]
        return X - unit(X - P[:, None]) * (1.2 * n + 3.0 * e * np.clip(k, 0, 1))[..., None]
    bar(m, part, o, P, lambda i: [(0.0, w / 2), (PI / 2, t / 2), (PI, w / 2), (1.5 * PI, t / 2)], 40, up=up, p=50, more=used, swell=0.3, dens=dens, smooth=50)


def table(m, o=N_ + "Table"):
    """An old vestry table: four boards on two trestles, 1.5 x 0.7 m, 0.76 high."""
    r = rng(3)
    for i in range(4):
        y = -262.5 + 175 * i
        plank(m, o, (-750 + r.normal(0, 3), y, 744 + r.normal(0, 0.8)), (750 + r.normal(0, 3), y, 744 + r.normal(0, 0.8)), 172.5, 32, 10 + i, dens=1.25)
    for x in (-560, 560):
        s = np.sign(x)
        plank(m, o, (x, -330, 706), (x, 330, 706), 70, 44, 20 + int(s), dens=0.7)
        for y in (-1, 1):
            plank(m, o, (x, y * 225, 690), (x + s * 34, y * 318, 0), 62, 44, 24 + int(s) + 3 * y, up=(1, 0, 0), dens=0.7)
        plank(m, o, (x + s * 22, -270, 262), (x + s * 22, 270, 262), 58, 24, 30 + int(s), dens=0.6)
    plank(m, o, (-566, 0, 262), (566, 0, 262), 60, 26, 33, dens=0.6)


def chair_book():
    """One stacking chair of the 1960s: bent steel tube, seat and back of moulded ply."""
    L = G.Mesh()
    at = V3(9000, 0, 500)
    for s in (-1, 1):
        x = s * 212
        q = spline(np.array([[x * 1.04, 232, 0], [x * 1.02, 214, 200], [x, 196, 405], [x, 170, 436], [x, 60, 441], [x, -120, 432], [x, -182, 440], [x, -206, 480], [x, -232, 640], [x * 0.98, -262, 830]], float), 52)
        L.tube("tube", q + at, 10.5, 12, obj="_lib", dens=0.8)
        q = spline(np.array([[x * 1.10, -258, 0], [x * 1.05, -206, 200], [x * 1.0, -160, 396], [x * 0.99, -130, 424]], float), 22)
        L.tube("tube", q + at, 10.5, 12, obj="_lib", dens=0.8)
        for f in ((x * 1.04, 232), (x * 1.10, -258)):
            L.lathe("foot", [(13.5, 0), (13.8, 3), (13.0, 26), (11.5, 28)], 14, np.eye(3), V3(f[0], f[1], -2) + at, obj="_lib", dens=0.8)
    for y, z in ((150, 428), (-140, 420)):
        L.tube("tube", np.array([[-212, y, z], [212, y, z]], float) + at, 9.0, 10, obj="_lib", dens=0.7)
    u, v = np.meshgrid(np.linspace(-1, 1, 27), np.linspace(-1, 1, 25), indexing="ij")
    r = 1 - 0.10 * np.clip(np.abs(u) ** 4 * np.abs(v) ** 4, 0, 1)

    def ply(P, t, rest):
        N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        lay = np.concatenate([rest, 0 * rest[..., :1]], -1)
        L.grid("ply", P + N * t / 2 + at, rest, lay, obj="_lib", dens=1.1)
        L.grid("ply", P - N * t / 2 + at, rest * [-1, 1], lay, flip=True, obj="_lib", dens=0.7)
        for A, n, fl in ((P[0], N[0], False), (P[-1], N[-1], True), (P[:, 0], N[:, 0], True), (P[:, -1], N[:, -1], False)):
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))])
            L.grid("plyedge", np.stack([A + n * t / 2, A - n * t / 2], 1) + at, np.stack([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + t], 1)], 1), None, flip=not fl, obj="_lib", dens=0.8)
    ply(np.stack([u * 205 * r, v * 198 * r + 8, 455 + 9 * u ** 2 - 12 * sm(0.5, 1.0, v) + 5 * sm(-0.6, -1.0, v)], -1), 11.0, np.stack([u * 205, v * 198], -1))
    ply(np.stack([u * 214 * r, -246 - 20 * v + 24 * (u ** 2 - 0.3) + 9, 738 + v * 88 * r], -1), 10.0, np.stack([u * 214, v * 88 + 700], -1))
    L.seat = at
    return L


def chairs(m, o=N_ + "Chairs"):
    """Three stacks, as somebody pushed them aside."""
    lib = chair_book()
    m += lib
    r = rng(5)
    for (x, y), n, yaw in (((0, -4500), 7, 6), ((-800, -4480), 4, -11), ((40, 4500), 8, 176)):
        for i in range(n):
            M = rot((0, 0, 1), yaw + r.normal(0, 1.6)) @ rot((1, 0, 0), -1.2 * i + r.normal(0, 0.4)) @ rot((0, 1, 0), r.normal(0, 0.5))
            d = rot((0, 0, 1), yaw) @ V3(0, 7.0 * i, 0)
            m.copies(lib, M, V3(x, y, 0) + d + [r.normal(0, 4), r.normal(0, 4), 92.0 * i], obj=o)


def hymn_board(m, o=N_ + "HymnBoard"):
    """It leans on the wall behind it, 500 x 900, its face to the nave (+y here)."""
    M = rot((1, 0, 0), 9.0)
    at = V3(0, 40, 4)
    z = lambda P: np.asarray(P, float) @ M.T + at                    # noqa: E731
    k = dict(obj=o)
    m.box("deal", (0, 0, 0), (460, 16, 760), 2.0, M, at=z(V3(0, 0, 400)), dens=1.2, n=(6, 1, 8), **k)
    for x in (-236, 236):
        m.box("mould", (0, 0, 0), (34, 34, 800), 5.0, M, seg=2, at=z(V3(x, 4, 400)), dens=1.1, **k)
    for h, w, d in ((14, 520, 40), (786, 540, 44), (806, 566, 56)):
        m.box("mould", (0, 0, 0), (w, d, 28 if h < 800 else 14), 5.0, M, seg=2, at=z(V3(0, 5, h)), dens=1.1, **k)
    c = np.array([[-262, 812], [262, 812], [150, 862], [40, 902], [0, 912], [-40, 902], [-150, 862]], float)                              # a gable on top
    for s in (1, -1):
        T = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 6]])
        m.add("mould", z(np.column_stack([c[:, 0], np.full(7, 4 + 13.0 * s), c[:, 1]])), T if s < 0 else T[:, ::-1], c, dens=1.1, **k)
    d = np.concatenate([c, c[:1]])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
    m.grid("mould", np.stack([z(np.column_stack([d[:, 0], np.full(8, 17.0), d[:, 1]])), z(np.column_stack([d[:, 0], np.full(8, -9.0), d[:, 1]]))], 1), np.stack([np.stack([s_, 0 * s_], 1), np.stack([s_, 0 * s_ + 26], 1)], 1), None, flip=False, dens=0.9, **k)
    r = rng(8)
    for row in range(5):
        h = 640 - 130 * row
        m.box("mould", (0, 0, 0), (440, 12, 9), 2.0, M, at=z(V3(0, 12, h - 56)), dens=1.1, **k)
        for col in range(3):
            if (row, col) in ((1, 0), (4, 0), (4, 2), (3, 1)):       # some have fallen out
                continue
            tilt = r.normal(0, 1.5) if (row, col) != (2, 2) else 13.0
            m.box("card%d%d" % (row, col), (0, 0, 0), (84, 2.0, 100), 0.5, M @ rot((0, 1, 0), tilt), at=z(V3(-118 + 118 * col + r.normal(0, 4), 11, h)), dens=1.6, **k)


def paint_wood(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 240, 1, 4), fbm(p, 38, 2, 5), fbm(p, 4.0, 3, 4)
    d = q("deal", "deal_a", "deal_z")
    A.lay(np.ones(A.k), (0.05, 0.04, 0.03), 0.8)
    T, H = A.of(N_ + "Table"), A.of(N_ + "HymnBoard")
    flat = T & (p[:, 2] > 720)
    along = np.where(flat, p[:, 0], np.where(H, p[:, 2], np.where(q("deal"), l[:, 0], p[:, 2])))
    ac = np.stack([np.where(flat, p[:, 1], p[:, 0]), np.where(flat, p[:, 2], p[:, 1]), along * 0.04], 1).astype(F)
    g, f = fbm(ac, 15, 11, 4, 0.6), fbm(ac, 3.2, 12, 4, 0.6)
    A.lay(d * 1.0, np.array([0.125, 0.078, 0.042], F) * (1 + 0.30 * g + 0.24 * f + 0.10 * n1)[:, None], 0.62)
    A.h += d * (0.45 * g + 0.5 * f)
    ck = d * sm(0.44, 0.62, fbm(ac, 9, 13, 4, 0.6, 1))
    A.lay(ck * 0.8, (0.020, 0.013, 0.008), 0.9)
    A.h -= ck * 1.2
    top = T & (A.n[:, 2] > 0.7) & (p[:, 2] > 740)                    # a hundred years of cups, wax and parish magazines
    for x, y, R0 in ((210, -120, 41), (236, -98, 41), (-310, 60, 38), (460, 190, 44)):
        r0 = np.hypot(p[:, 0] - x, p[:, 1] - y)
        A.lay(top * np.exp(-((r0 - R0 - 1.4 * n2) / 1.8) ** 2) * 0.55, (0.030, 0.019, 0.011), 0.6)
    wax = top * sm(1.0, 0.8, np.hypot((p[:, 0] + 520) / 34, (p[:, 1] - 190) / 27) + 0.4 * n2)
    A.lay(wax * 0.9, (0.260, 0.238, 0.180), 0.40)
    A.h += wax * 2.2
    A.lay(top * A.lines(5, 900, (8, 160), 1.0, 0.2) * 0.4, (0.185, 0.128, 0.076), 0.7)
    A.lay(d * np.clip(0.30 + 0.5 * n1 + 0.5 * n2, 0, 1) * 0.55, (0.034, 0.024, 0.016), 0.58)
    mo = q("mould")
    A.lay(mo * 1.0, np.array([0.066, 0.034, 0.017], F) * (1 + 0.22 * fbm(ac, 6, 14, 4) + 0.1 * n1)[:, None], 0.46)
    A.lay((d & H) * 0.75, np.array([0.030, 0.026, 0.022], F), 0.72)  # the ground of the board is black
    for row, no in enumerate(("162", " 48", "391", "3 7", " 5 ")):
        for col, ch in enumerate(no):
            c = q("card%d%d" % (row, col))
            if not c.any():
                continue
            A.lay(c * 1.0, np.array([0.270, 0.255, 0.208], F) * (1 + 0.06 * n2)[:, None], 0.82)
            im = np.zeros((int(100 * 6), int(84 * 6)), F)
            words(im, 6, ch, 42, 82, 98.0, FIRA % "Bold")
            k = np.where(c & (l[:, 1] > 0.5))[0]
            w = np.zeros(A.k, F)
            w[k] = read(im, 6, 42 - l[k, 0], 50 - l[k, 2])
            A.lay(w * 0.93, (0.014, 0.013, 0.013), 0.7)
            A.lay(c * np.clip(sm(9, 0, np.minimum(42 - np.abs(l[:, 0]), 50 - np.abs(l[:, 2]))) * 0.6 + 0.4 * n2, 0, 1) * 0.5, (0.130, 0.104, 0.070), 0.88)
    t, y = q("tube"), q("ply")
    A.lay(t * 1.0, np.array([0.050, 0.055, 0.052], F) * (1 + 0.1 * n2)[:, None], 0.52)                      # grey-green enamel, chipped
    ch = t * sm(0.26, 0.36, fbm(p, 13, 21, 5) + 0.2 * n2)
    A.lay(ch * 0.9, np.array([0.075, 0.042, 0.024], F) * (1 + 0.3 * n3)[:, None], 0.82, 0.05)
    A.h -= ch * 0.15
    yg = fbm(l * np.array([1, 0.05, 1], F), 7, 22, 4, 0.6)
    A.lay(y * 1.0, np.array([0.185, 0.108, 0.049], F) * (1 + 0.22 * yg + 0.08 * n1)[:, None], 0.42)
    bare = y * sm(0.10, 0.42, 0.55 * np.exp(-(l[:, 0] / 130) ** 2 - ((l[:, 1] - 20) / 110) ** 2) + 0.5 * n2)
    A.lay(bare * 0.6, np.array([0.172, 0.119, 0.068], F) * (1 + 0.2 * yg)[:, None], 0.72)
    A.lay(q("plyedge") * 1.0, np.array([0.115, 0.071, 0.038], F) * (1 + 0.3 * n3)[:, None], 0.8)
    A.lay(q("foot") * 1.0, (0.022, 0.022, 0.022), 0.85)
    up = sm(0.45, 0.9, A.n[:, 2])
    A.lay(up * (~top) * np.clip(0.55 + 0.6 * n1 + 0.3 * n2, 0, 1) * 0.55, np.array([0.092, 0.085, 0.072], F), 0.95)
    A.lay(sm(150, 0, p[:, 2] + 60 * n1) * 0.4 * (p[:, 0] < 8000), DIRT, 0.9)
    A.lay(sm(0.5, 0.1, A.ao) * 0.6, (0.018, 0.014, 0.010), 0.92)
    A.r = np.clip(A.r, 0.34, 1)


# ------------------------------------------------------------------ cloth
def saint(m, o=N_ + "Saint"):
    """A saint of plaster, 1.7 m, under a sheet with a cord round it. Nobody can see which one."""
    nz, na = 170, 220
    z = np.concatenate([np.linspace(1712, 1690, 8), np.linspace(1680, 30, nz - 22), np.linspace(22, 4, 14)])
    a = np.linspace(0, TAU, na + 1)
    Z, A_ = np.meshgrid(z, a, indexing="ij")
    c, s = np.cos(A_), np.sin(A_)
    head = 96 * np.sqrt(np.clip(1 - ((Z - 1600) / 118) ** 2, 0, 1))
    w = np.interp(Z, [0, 60, 500, 880, 1000, 1240, 1400, 1470, 1530, 1600, 1712], [372, 330, 292, 226, 232, 262, 232, 150, 88, 0, 0])
    d = np.interp(Z, [0, 60, 500, 880, 1000, 1240, 1400, 1470, 1530, 1600, 1712], [330, 296, 246, 176, 178, 186, 150, 112, 84, 0, 0])
    R = np.maximum((w * d) / np.maximum(np.hypot(d * c, w * s), 1e-6) * (Z < 1590), head)
    R = np.maximum(R, 4)
    arm = np.exp(-((np.mod(A_ - 1.25 + PI, TAU) - PI) / 0.33) ** 2 - ((Z - 1165) / 95) ** 2) * 105        # one hand is raised under it
    arm = arm + np.exp(-((np.mod(A_ - 1.28 + PI, TAU) - PI) / 0.75) ** 2 - ((Z - 900) / 330) ** 2) * 34 * (Z < 1165)
    S3 = np.stack([460 * c, 460 * s, 0.22 * Z], -1).reshape(-1, 3)
    n = fbm(S3, 330, 3, 3).reshape(Z.shape)
    deep = np.interp(Z, [0, 200, 840, 905, 960, 1300, 1450, 1600], [58, 46, 14, 5, 13, 24, 10, 2])
    k = 15 * A_ + 2.6 * n + 0.8 * np.sin(Z / 260)
    fold = deep * (np.abs(np.sin(k / 2)) ** 0.7 * 2 - 1.15 + 0.35 * np.sin(k * 1.63 + 1) + 0.6 * n)
    cinch = -26 * np.exp(-((Z - 902) / 20) ** 2) + 12 * np.exp(-((Z - 955) / 26) ** 2)
    pool = np.where(Z < 60, (60 - Z) * 1.9, 0) * (1 + 0.8 * n)       # it trails on the floor
    r2 = R + (fold + cinch + arm + pool) * sm(1712, 1600, Z) + 3
    P = np.stack([r2 * c, r2 * s, Z + (Z < 26) * (6 * n)], -1)
    P[..., 2] = np.maximum(P[..., 2], 3)
    P[0] = [0, 0, 1713]
    P[:, -1] = P[:, 0]
    ss = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 40], axis=0), axis=1))])
    m.grid("linen", P, np.stack([np.broadcast_to(ss[:, None], Z.shape), A_ * 290], -1), np.stack([np.broadcast_to(ss[:, None], Z.shape), A_ * 290, 0 * Z], -1), flip=False, obj=o, dens=1.0, smooth=70)
    q = np.linspace(0, TAU, 90)
    i = int(np.argmin(np.abs(z - 902)))
    line = np.stack([np.interp(q, a, P[i, :, j]) for j in range(3)], 1)
    line[:, :2] *= 1.018
    m.tube("cord", line, 4.2, 9, caps=False, obj=o, dens=0.9)
    e = line[14]
    for t in (-1, 1):
        m.tube("cord", spline(np.array([e, e + [6 + 4 * t, 22, 8], e + [t * 26, 26, -40], e + [t * 22, 24, -130 - 34 * t]]), 24), 4.0, 8, obj=o, dens=0.9)
    m.box("plinth", (0, 0, 26), (560, 500, 60), 6.0, obj=o, dens=0.6, skip=("-z",))


def mower(m, o=N_ + "Mower"):
    """The vicar's mower under an old bed sheet, pushed aside: its handle props the sheet up at one end, the wheels look out below."""
    from scipy.ndimage import gaussian_filter
    nx, ny = 150, 130
    x, y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing="ij")
    X, Y = x * 640, y * 470
    S3 = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    n, f = fbm(S3, 210, 5, 3).reshape(X.shape), fbm(S3, 60, 6, 3).reshape(X.shape)
    tops = [(150, 0, 335, 150), (60, 0, 385, 95), (330, 0, 255, 150), (250, 200, 215, 60), (250, -200, 215, 60)]                          # the engine, its hood, the deck
    q = np.linspace(0, 1, 40)
    tops += [(-330, y0, 905, 13) for y0 in np.linspace(-215, 215, 60)]                                                                     # the handle: a bar across, two arms that come down from it
    tops += [(-330 + 400 * t, sg * (212 - 40 * t), 905 - 560 * t, 13) for sg in (-1, 1) for t in q]
    solid, H = np.full(X.shape, -1e3), np.full(X.shape, -1e3)
    for a, b, h, r in tops:
        d = np.hypot(X - a, Y - b)
        solid = np.maximum(solid, np.where(d < r, h, -1e3))
        H = np.maximum(H, h - 2.3 * np.maximum(d - r, 0) - 0.0012 * np.maximum(d - r, 0) ** 2)
    free = H > 40                                                    # a cloth is a skin that will not stretch: it lies taut between what carries it and hangs down outside
    for _ in range(900):
        G_ = gaussian_filter(H, 1.0)
        H = np.maximum(np.where(free & (H < 900), H + 0.9 * (G_ - H) - 0.020, H), solid)
    H = np.maximum(gaussian_filter(H, 1.1), np.where(solid > 0, solid - 4, -1e3))
    steep = np.hypot(*np.gradient(H, X[1, 0] - X[0, 0], Y[0, 1] - Y[0, 0]))
    th = np.arctan2(Y, (X + 90) * 0.8)
    fall = sm(0.5, 1.8, steep) * sm(820, 330, H)                     # folds are only where it hangs
    H = H + fall * (26 * np.sin(th * 15 + 3.4 * n) + 13 * np.sin(th * 31 + 4 * n)) * sm(-60, 120, H) + 9 * f + 6 * np.sin(X / 47 + 5 * n) * sm(1.2, 0.3, steep)
    low = 14 + 10 * np.clip(f, 0, 1)
    P = np.stack([X + 12 * n, Y + 12 * f, np.where(H > low, H, low + 0.02 * np.clip(H - low, -300, 0))], -1)
    edge = H > -190 + 90 * n
    keep = (edge[1:, 1:] | edge[:-1, 1:] | edge[1:, :-1] | edge[:-1, :-1]).ravel()
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
    a, b, c, d = [v.ravel()[keep] for v in (i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1)]
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    stretch = np.concatenate([np.zeros((1, ny)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)])
    side = np.concatenate([np.zeros((nx, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
    uv = np.stack([0.5 * X + 0.5 * (stretch - stretch[nx // 2]), 0.5 * Y + 0.5 * (side - side[:, ny // 2:ny // 2 + 1])], -1).reshape(-1, 2)
    m.add("sheet", P.reshape(-1, 3), T, uv, np.column_stack([uv, 0 * uv[:, 0]]), obj=o, dens=1.0, smooth=70)
    for sx, sy in ((1, 1), (1, -1), (-1, 1)):
        at = V3(300 * sx + 40, 268 * sy, 92)
        m.lathe("tyre", [(52, -22), (84, -22), (90, -16), (91, 0), (90, 16), (84, 22), (52, 22)], 40, rot((1, 0, 0), 90), at, obj=o, dens=0.8, smooth=40, wob=lambda t: 0.012 * np.sign(np.sin(t * 22)))
        for e in (90, -90):
            m.lathe("hub", [(52, 14), (50, 20), (18, 24), (0.01, 24)], 28, rot((1, 0, 0), e), at, obj=o, dens=0.8)
    m.box("deck", (40, 0, 120), (600, 470, 90), 22.0, seg=2, obj=o, dens=0.4)


def carpet_roll(m, o=N_ + "CarpetRoll"):
    """What is left of the runner, rolled up and tied, a metre wide, lying along y. Its loose end hangs down in front."""
    pitch, na = 11.5, 420
    a = np.linspace(0, TAU * 5.55, na)
    r0 = 62 + pitch * a / TAU
    v = np.linspace(-1, 1, 46)
    A_, V_ = np.meshgrid(a, v, indexing="ij")
    R_ = np.broadcast_to(r0[:, None], A_.shape)
    n = fbm(np.stack([R_ * np.cos(A_), V_ * 500, R_ * np.sin(A_)], -1).reshape(-1, 3), 200, 3, 3).reshape(A_.shape)
    R_ = R_ + 3.5 * n
    P = np.stack([R_ * np.cos(A_) * 1.04, V_ * (500 + 5 * n) + 8 * np.sin(A_ * 0.8), np.maximum(R_ * np.sin(A_) + 124, 4.5)], -1)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r0 * np.cos(a)), np.diff(r0 * np.sin(a))))])
    N = unit(np.stack([np.cos(A_), 0 * A_, np.sin(A_)], -1))
    L = np.stack([np.broadcast_to(s[:, None], A_.shape), V_ * 275, 0 * A_], -1)
    uv = np.stack([np.broadcast_to(s[:, None], A_.shape), V_ * 500], -1)
    k = na - 78                                                      # only the last turn can be seen from outside, only the first from within
    m.grid("jute", (P + N * 4.0)[k:], uv[k:], L[k:], flip=True, obj=o, dens=1.0, smooth=70)
    m.grid("pile", (P - N * 4.0)[:80], uv[:80], L[:80], flip=False, obj=o, dens=0.6, smooth=70)
    for e, fl in ((0, True), (-1, False)):                           # its ends: the edge of every turn
        X = np.stack([(P - N * 4.0)[:, e], (P + N * 4.0)[:, e]], 1)
        m.grid("edge", X, np.stack([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + 8], 1)], 1), np.stack([np.stack([s, 0 * s, 0 * s], 1)] * 2, 1), flip=fl, obj=o, dens=0.9)
    r = rng(5)
    q = np.linspace(0, TAU, 60)
    for y in (-290, 270):
        w = r0[-40] + 12
        m.tube("cord", np.stack([w * 1.04 * np.cos(q), y + 9 * np.sin(q + 1), np.maximum(w * np.sin(q) + 124, 3)], 1), 4.5, 8, caps=False, obj=o, dens=0.8)
        m.tube("cord", spline(np.array([[20, y, 124 + w], [44, y + 20, 130 + w], [92, y + 34, 90 + w], [132, y + 30 + r.normal(0, 9), 10 + w]], float), 16), 4.0, 8, obj=o, dens=0.8)


def paint_cloth(A):
    p, l, q = A.p, A.l, A.on
    roll = A.of(N_ + "CarpetRoll")
    paint_carpet(A)                                                  # the carpet is the one over the edge
    n1, n2, n3 = fbm(p, 330, 1, 4), fbm(p, 60, 2, 5), fbm(p, 4.0, 3, 4)
    li, sh = q("linen"), q("sheet")
    A.lay(li * 1.0, np.array([0.250, 0.238, 0.205], F) * (1 + 0.06 * n1 + 0.05 * n2 + 0.04 * n3)[:, None], 0.90)
    A.lay(sh * 1.0, np.array([0.225, 0.225, 0.215], F) * (1 + 0.06 * n1 + 0.04 * n3)[:, None], 0.90)
    band = np.mod(l[:, 0] + 30, 210)
    A.lay(sh * (np.maximum(sm(1, -1, np.abs(band - 40) - 11), sm(1, -1, np.abs(band - 66) - 3))) * 0.55, np.array([0.090, 0.107, 0.141], F), 0.90)                     # a bed sheet with stripes
    c = li | sh
    A.h[c] = 0
    A.h += c * (0.12 * n3 + 0.10 * np.sin(l[:, 0] * TAU / 2.6) * np.sin(l[:, 1] * TAU / 2.6))
    up = sm(0.25, 0.9, A.n[:, 2])
    A.lay(c * np.clip(0.18 + 0.75 * up + 0.4 * n1, 0, 1) * 0.55, np.array([0.105, 0.094, 0.076], F) * (1 + 0.15 * n2)[:, None], 0.95)                                  # the dust of ten winters
    A.lay(c * sm(330, 10, p[:, 2] + 150 * n1) * 0.65, np.array([0.074, 0.061, 0.042], F) * (1 + 0.2 * n2)[:, None], 0.86)
    st = fbm(p, 240, 9, 5, 0.55)
    A.lay(c * np.exp(-((st - 0.20) / 0.014) ** 2) * 0.35, (0.100, 0.073, 0.041), 0.9)                       # where the damp stood
    A.lay(c * sm(0.20, 0.24, st) * 0.14, (0.135, 0.106, 0.067), 0.9)
    A.lay(sh * sm(0.36, 0.46, fbm(p, 70, 10, 4)) * (p[:, 0] > 0) * 0.45, (0.050, 0.043, 0.030), 0.8)          # oil
    co = q("cord")
    A.lay(co * 1.0, np.array([0.165, 0.134, 0.085], F) * (1 + 0.25 * np.sin(l[:, 0] * TAU / 7 + 2 * l[:, 1]) + 0.1 * n2)[:, None], 0.92)
    A.h += co * 0.6 * np.sin(l[:, 0] * TAU / 7 + 2 * l[:, 1])
    A.lay(q("plinth") * 1.0, np.array([0.200, 0.187, 0.157], F) * (1 + 0.12 * n2)[:, None], 0.85)
    t = q("tyre")
    A.lay(t * 1.0, np.array([0.030, 0.030, 0.029], F) * (1 + 0.15 * n2)[:, None], 0.88)
    A.lay(q("hub") * 1.0, np.array([0.130, 0.024, 0.016], F) * (1 + 0.12 * n2)[:, None], 0.55)
    A.lay(q("deck") * 1.0, np.array([0.024, 0.052, 0.028], F) * (1 + 0.12 * n2)[:, None], 0.55)
    A.lay((t | q("hub", "deck")) * np.clip(0.55 + 0.6 * n1 + 0.4 * n2, 0, 1) * 0.6, np.array([0.060, 0.058, 0.033], F), 0.92)                                         # old grass
    A.lay(roll * sm(0.35, 0.9, A.n[:, 2]) * np.clip(0.5 + 0.5 * n1, 0, 1) * 0.5, np.array([0.092, 0.083, 0.068], F), 0.95)
    A.lay(sm(0.5, 0.1, A.ao) * 0.55, (0.022, 0.018, 0.013), 0.95)
    A.r = np.clip(A.r, 0.4, 1)


# ------------------------------------------------------------------ battery, lamp, candles
def battery(m, o=N_ + "Battery"):
    k = dict(obj=o)
    m.box("case", (0, 0, 84), (262, 172, 168), 6.0, seg=2, n=(5, 4, 3), dens=1.2, skip=("-z",), **k)
    m.box("case", (0, 0, 184), (268, 178, 32), 5.0, seg=2, n=(5, 4, 1), dens=1.2, **k)
    for i in range(6):
        m.lathe("cap", [(15, 200), (15, 205), (13, 207), (0.01, 207)], 20, np.eye(3), V3(-92 + 37 * i, 18, 0), dens=1.4, **k)
    for x, c in ((-96, "red"), (96, "blk")):
        m.lathe("lead", [(9.5, 199), (8.6, 216), (0.01, 217)], 18, np.eye(3), V3(x, -52, 0), dens=1.4, **k)
        m.box("clip" + c, (x, -52, 211), (30, 44, 13), 3.0, dens=1.4, **k)
        s = np.sign(x)
        q = spline(np.array([[x, -70, 214], [x + s * 6, -118, 236], [x + s * 22, -170, 190], [x + s * 34, -196, 90], [x + s * 60, -176, 14], [x + s * 26 + 130, -60, 6], [330, 40 + 14 * s, 5], [560, 66 + 13 * s, 5], [740, 40 + 10 * s, 6]], float), 90)
        m.tube("wire" + c, q, 4.4, 10, dens=0.9, **k)


def lamp(m, o=N_ + "Lamp"):
    """A battery lantern. It stands on the table; the middle of its glass is 278 above its foot."""
    k = dict(obj=o)
    m.lathe("body", [(58, 0), (62, 3), (62, 150), (60, 156), (54, 160), (54, 168), (63, 172), (64, 186), (58, 190), (46, 191)], 56, dens=1.2, smooth=35, cuts=(3, 6), **k)
    m.lathe("glass", [(46, 191), (47, 194), (48.5, 232), (49, 278), (48.5, 324), (47, 362), (46, 365)], 48, dens=0.6, smooth=60, **k)
    m.lathe("body", [(46, 364), (60, 366), (63, 370), (62, 384), (50, 398), (24, 408), (10, 410), (0.01, 410)], 56, dens=1.2, smooth=35, cuts=(4,), **k)
    for a in range(4):
        t = math.radians(45 + 90 * a)
        m.tube("wire", [[57 * math.cos(t), 57 * math.sin(t), 184], [58 * math.cos(t), 58 * math.sin(t), 372]], 2.4, 8, dens=1.0, **k)
    q = np.linspace(0.08, PI - 0.08, 40)
    m.tube("wire", np.stack([66 * np.cos(q) * 1.02, 0 * q + 24 * np.sin(q), 376 + 78 * np.sin(q)], 1), 3.0, 10, dens=1.0, **k)
    for s in (-1, 1):
        m.lathe("knob", [(8, 0), (8, 6), (6, 8), (0.01, 8)], 16, rot((0, 1, 0), 90 * s), V3(61 * s, 0, 378), dens=1.2, **k)
    m.lathe("knob", [(15, 0), (15, 12), (13, 14), (0.01, 14)], 24, rot((1, 0, 0), 90), V3(0, -60, 92), dens=1.3, wob=lambda t: 0.03 * np.sin(t * 16), **k)


FLAMES = ((-38, 22, 1262), (52, 46, 1290), (-14, -68, 1288))          # their middle is 1280 high


def candles(m, o=N_ + "Candles"):
    """A stand of wrought iron with what is left of its candles; three burn. Wax has run down it for years, on to the floor."""
    k = dict(obj=o)
    r = rng(9)
    m.lathe("iron", [(15, 60), (13, 200), (13, 560), (20, 575), (20, 595), (13, 610), (12, 1040), (22, 1060), (40, 1070)], 20, dens=1.0, smooth=35, cuts=(2, 5), **k)
    for a in range(3):
        t = math.radians(90 + 120 * a)
        q = spline(np.array([[12, 180], [40, 178], [90, 120], [150, 40], [196, 8], [226, 9], [232, 26], [216, 34]], float), 30)
        m.tube("iron", np.stack([q[:, 0] * math.cos(t), q[:, 0] * math.sin(t), q[:, 1]], 1), np.interp(np.linspace(0, 1, 30), [0, 0.7, 1], [11, 9, 6]), 12, dens=1.0, **k)
    m.lathe("iron", [(0.01, 1068), (150, 1070), (156, 1074), (158, 1090), (154, 1091), (150, 1079), (0.01, 1077)], 60, dens=1.1, smooth=35, cuts=(1, 5), **k)
    spots = [(x, y, z - 1078 - 21, True) for x, y, z in FLAMES]      # the ones that burn stand where their flames have to be
    for i in range(9):
        t = math.radians(40 * i + 8)
        c = (104 * math.cos(t), 104 * math.sin(t))
        if min(math.hypot(c[0] - a, c[1] - b) for a, b, _, _ in spots) > 42:
            spots.append((*c, r.uniform(16, 84), False))
    for i, (x, y, h, lit) in enumerate(spots):
        R = 15.5 if lit else r.uniform(13, 18)

        def stump(P, x=x, y=y, h=h, R=R, i=i):
            Q = P - np.array([x, y, 1078], F)
            t, rr = np.arctan2(Q[:, 1], Q[:, 0]), np.hypot(Q[:, 0], Q[:, 1])
            n = fbm(P, 14, 3 + i, 3)
            run = 4.5 * np.clip(np.sin(t * 3 + i * 1.7) + 0.6 * np.sin(t * 5 + i), 0, 2) * sm(-0.2, 0.6, np.sin(Q[:, 2] / 23 + t * 2 + i))     # drips down its side
            foot = 17 * np.exp(-np.clip(Q[:, 2], 0, None) / 7.0) * (1 + 0.6 * np.sin(t * 4 + i))
            body = rr - (R + run + foot + 1.5 * n)
            bowl = (Q[:, 2] - h) - 5.0 * sm(R * 0.3, R, rr) + 2.0
            return np.maximum(np.maximum(body, bowl), -Q[:, 2] - 3)
        c = V3(x, y, 1078)
        m.soft("wax", stump, c - [48, 48, 6], c + [48, 48, h + 12], 2.6, 900, obj=o, dens=1.3)
        m.tube("wick", [[x, y, 1078 + h - 6], [x + 0.5, y, 1078 + h + 5], [x + 2.2, y + 0.8, 1078 + h + 11]], 1.1, 6, obj=o, dens=1.4)
    for x, y, z in FLAMES:
        m.lathe("flame", [(0.5, z - 19), (3.6, z - 15), (5.2, z - 8), (4.7, z + 1), (2.9, z + 12), (1.0, z + 21), (0.01, z + 25)], 14, np.eye(3), V3(x + 2, y + 1, 0), obj=o, dens=0.3)

    def spilt(P):                                                    # and on the floor under it
        rr = np.hypot(P[:, 0], P[:, 1])
        n = fbm(P * np.array([1, 1, 0.3], F), 52, 8, 4, 0.6)
        return (P[:, 2] - 7.5 * sm(0.02, 0.30, n + 0.55 * sm(180, 60, rr) - 0.32 * sm(190, 270, rr))) * 0.8
    m.soft("wax", spilt, V3(-280, -280, -6), V3(280, 280, 14), 3.2, 5000, obj=o, dens=0.7, drop=lambda c, n: (c[:, 2] < 0.6) | (n[:, 2] < -0.1))


def paint_bits(A):
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 130, 1, 4), fbm(p, 20, 2, 5), fbm(p, 2.6, 3, 4)
    A.lay(np.ones(A.k), (0.03, 0.03, 0.03), 0.7)
    c = q("case", "cap")
    A.lay(c * 1.0, np.array([0.026, 0.026, 0.027], F) * (1 + 0.12 * n2 + 0.08 * n3)[:, None], 0.60)
    lab = q("case") & (A.n[:, 1] < -0.7) & (np.abs(p[:, 0]) < 88) & (np.abs(p[:, 2] - 92) < 48)
    A.lay(lab * 1.0, np.array([0.180, 0.171, 0.140], F) * (1 + 0.06 * n2)[:, None], 0.7)
    A.lay((lab & (np.abs(p[:, 2] - 120) < 15)) * 1.0, np.array([0.120, 0.022, 0.015], F), 0.6)
    im = np.zeros((int(96 * 8), int(176 * 8)), F)
    words(im, 8, "NORTHSTAR", 88, 27, 21.0, FIRA % "Bold", gap=1.0)
    im2 = np.zeros_like(im)
    words(im2, 8, "12 V   74 Ah", 88, 60, 17.0, FIRA % "Bold")
    words(im2, 8, "DO NOT TIP", 88, 80, 10.0, FIRA % "Medium", gap=0.5)
    k = np.where(lab)[0]
    for pic, col in ((im, (0.230, 0.220, 0.190)), (im2, (0.030, 0.030, 0.032))):
        w = np.zeros(A.k, F)
        w[k] = read(pic, 8, p[k, 0] + 88, 140 - p[k, 2])
        A.lay(w * 0.93, col, 0.6)
    A.lay(q("clipred", "wirered") * 1.0, np.array([0.130, 0.018, 0.013], F) * (1 + 0.1 * n2)[:, None], 0.55)
    A.lay(q("clipblk", "wireblk") * 1.0, np.array([0.022, 0.022, 0.022], F), 0.58)
    A.lay(q("lead") * 1.0, np.array([0.150, 0.150, 0.148], F), 0.5, 0.35)
    A.lay(q("case", "lead", "clipred", "clipblk") * sm(0.18, 0.4, n2 + 0.5 * n3) * sm(185, 206, p[:, 2]) * (np.abs(np.abs(p[:, 0]) - 96) < 40) * 0.8, (0.165, 0.195, 0.186), 0.95)                 # what grows on the poles
    b = q("body", "knob")
    A.lay(b * 1.0, np.array([0.040, 0.066, 0.038], F) * (1 + 0.08 * n2 + 0.05 * n3)[:, None], 0.52)
    chip = q("body") * sm(0.28, 0.36, fbm(p, 17, 21, 5) + 0.12 * n1)
    A.lay(chip * 0.9, np.array([0.125, 0.121, 0.112], F), 0.5, 0.4)
    A.lay(q("wire", "knob") * 1.0, np.array([0.115, 0.113, 0.106], F) * (1 + 0.1 * n2)[:, None], 0.45, 0.4)
    A.lay(q("glass") * 1.0, (0.300, 0.290, 0.250), 0.35)
    ir = q("iron")
    A.lay(ir * 1.0, np.array([0.030, 0.026, 0.023], F) * (1 + 0.2 * n2 + 0.25 * n3)[:, None], 0.70, 0.15)
    A.lay(ir * sm(0.12, 0.45, n2 + 0.4 * n1) * 0.7, np.array([0.055, 0.031, 0.019], F) * (1 + 0.3 * n3)[:, None], 0.86, 0.0)
    A.h += ir * (0.4 * n2 + 0.3 * n3)
    x, tallow = q("wax"), np.array([0.255, 0.235, 0.180], F)
    A.lay(x * 1.0, tallow * (1 + 0.05 * n2)[:, None], 0.40)
    A.lay((ir * sm(0.25, 0.45, fbm(p * np.array([1, 1, 0.2], F), 15, 22, 4) + 0.1) * sm(0.0, 0.5, np.cos(p[:, 2] / 160.0) + n1)) * 0.9, tallow, 0.42, 0.0)
    A.lay(x * sm(0.2, 0.9, A.n[:, 2]) * np.clip(0.35 + 0.6 * n2, 0, 1) * 0.45, (0.110, 0.096, 0.073), 0.7)
    A.lay(x * (p[:, 2] < 40) * np.clip(0.5 + 0.7 * n2 + 0.4 * n1, 0, 1) * 0.6, (0.085, 0.074, 0.056), 0.62)
    A.lay(q("wick") * 1.0, (0.008, 0.007, 0.006), 0.95)
    A.lay(q("flame") * 1.0, (0.4, 0.3, 0.1), 0.9)
    A.lay(c * sm(0.3, 0.9, A.n[:, 2]) * np.clip(0.5 + 0.6 * n1, 0, 1) * 0.5, (0.095, 0.087, 0.073), 0.95)
    A.lay(sm(0.5, 0.1, A.ao) * 0.6 * ~q("glass", "flame"), (0.012, 0.010, 0.008), 0.92)
    A.r = np.clip(A.r, 0.28, 1)


SLOTS = {"glass": "Glass", "flame": "Flame"}
GROUPS = {"Wood": (lambda m: (table(m), chairs(m), hymn_board(m)), paint_wood, 4096, 2048, 140.0, 1600), "Cloth": (lambda m: (saint(m), mower(m), carpet_roll(m)), paint_cloth, 4096, 2048, 160.0, 2000),
          "Bits": (lambda m: (battery(m), lamp(m), candles(m)), paint_bits, 2048, 2048, 60.0, 700)}
