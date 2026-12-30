"""THE DROP - what the demolished house next to the newsagent left on the party wall (plain Python: numpy, opencv).

    python3 td_ghost_house.py <folder with T_HC_Brick_BC/_N.png and T_HC_Plaster_BC.png> <folder for the result>

T_City_GhostHouse_BC.png (with alpha), _N.png, _ORM.png, 4096 x 4096, for 12 m of wall by 10 m of height; u runs from the street to the yard,
v from the top down. It is the inside of a terrace house of the 1890s, cut open: 9 m deep, two storeys and an attic, eaves at 6 m, ridge at
8.5 m, with a lean-to scullery behind. Four rooms with what was last on their walls (green damask, kitchen gloss and cream distemper, rose
stripes over blue, pale blue), the ghosts of pictures and a mantelpiece, chimney breasts hacked back to the brick, fireplaces bricked up,
the joists' sockets, the torn ends of the front and back walls, the line of the roof with its mortar and tar, and three tie plates. Rain has
run over all of it for fifty years. The rest of the wall stays as it is: alpha 0. unreal/Python/td_ue_street.py (step ghost) hangs it.
"""
import os
import subprocess
import sys

import cv2
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
N, WM, HM = 4096, 12.0, 10.0                       # pixels; metres across and up
KINDS = ("BC", "N", "ORM")
if len(sys.argv) < 4:                               # four strips one after another, or it takes more memory than the machine has
    for k in range(4):
        subprocess.run([sys.executable, os.path.abspath(__file__), SRC, OUT, str(k)], check=True)
    for kind in KINDS:
        parts = [os.path.join(OUT, "_ghost_%s_%d.npy" % (kind, k)) for k in range(4)]
        cv2.imwrite(os.path.join(OUT, "T_City_GhostHouse_%s.png" % kind), np.concatenate([np.load(p) for p in parts], 1), [cv2.IMWRITE_PNG_COMPRESSION, 6])
        for p in parts:
            os.remove(p)
    print("[ghost house] done")
    sys.exit(0)
STRIP, EDGE = int(sys.argv[3]), 48
C0, C1 = max(0, STRIP * N // 4 - EDGE), min(N, (STRIP + 1) * N // 4 + EDGE)                    # the columns of this strip and a little over
M = C1 - C0
F = np.float32
rng = np.random.default_rng(1893)


def noise(cell, seed, sx=1.0, sy=1.0, octaves=3):
    """Smooth noise, 0..1, features about `cell` metres; sx, sy stretch it."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((N, M), F), 1.0, 0.0
    for o in range(octaves):
        c = cell / 2 ** o
        w, h = max(3, int(WM / (c * sx)) + 3), max(3, int(HM / (c * sy)) + 3)
        a = cv2.resize(r.random((h, w)).astype(F), (N, N), interpolation=cv2.INTER_CUBIC)[:, C0:C1]
        out += amp * a
        tot += amp
        amp *= 0.55
    return np.clip(out / tot, 0, 1)


def st(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def col(r, g, b):
    return np.array([b, g, r], F) / 255.0


def mix(a, b, k):
    return a + (b - a) * (k[..., None] if k.ndim == 2 else k)


X = ((np.arange(C0, C1, dtype=F) + 0.5) / N * WM)[None, :]              # metres from the street front
Z = (HM - (np.arange(N, dtype=F) + 0.5) / N * HM)[:, None]          # metres up
XX, ZZ = np.broadcast_to(X, (N, M)), np.broadcast_to(Z, (N, M))


def tile(name, metres, dx=0.0, dz=0.0):
    im = cv2.imread(os.path.join(SRC, name + ".png")).astype(F) / 255.0
    im = cv2.resize(im, (1640, 1640), interpolation=cv2.INTER_AREA)
    u, v = ((XX + dx) / metres % 1.0) * 1640, ((dz - ZZ) / metres % 1.0) * 1640
    return cv2.remap(im, u.astype(F), v.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def rect(x0, x1, z0, z1, soft=0.004):
    return st(XX, x0 - soft, x0 + soft) * (1 - st(XX, x1 - soft, x1 + soft)) * st(ZZ, z0 - soft, z0 + soft) * (1 - st(ZZ, z1 - soft, z1 + soft))


n_big, n_mid, n_small, n_fine = noise(1.6, 1), noise(0.45, 2), noise(0.12, 3), noise(0.03, 4, octaves=2)
torn = (n_mid - 0.5) * 0.5 + (n_small - 0.5) * 0.35 + (n_fine - 0.5) * 0.15              # +-0.5: how a plaster edge wanders

# ------------------------------------------------------------------ the wall under everything: common bricks, laid to be covered
brick = tile("T_HC_Brick_BC", 4.0, 0.37, 0.0)
bn = tile("T_HC_Brick_N", 4.0, 0.37, 0.0)
g = brick.mean(2, keepdims=True)
brick = (g + (brick - g) * 0.72) * np.array([0.90, 0.88, 0.92], F)
raw = brick.copy()
limed = st(n_small * 0.6 + n_mid * 0.4, 0.44, 0.62)                                        # mortar and size smeared over them
brick = mix(brick, col(176, 164, 146) * (0.85 + 0.3 * n_fine[..., None]), 0.42 * limed)
plaster = tile("T_HC_Plaster_BC", 4.0, 1.3, 0.6)
plaster = plaster / plaster.reshape(-1, 3).mean(0)

# ------------------------------------------------------------------ the rooms
D1, D2, EAVE, RIDGE = 0.0, 9.0, 6.0, 8.55                                                   # the house: front, back, eaves, ridge
roof = np.minimum(EAVE + (XX - D1) * (RIDGE - EAVE) / 4.5, EAVE + (D2 - XX) * (RIDGE - EAVE) / 4.5)
house = (XX > D1 - 0.02) & (XX < D2) & (ZZ < roof)
lean = (XX >= D2) & (XX < 11.6) & (ZZ < 2.65 - (XX - D2) * 0.22)
BC = brick.copy()
rough = np.full((N, M), 0.93, F)
high = np.zeros((N, M), F)                                                                    # how far a layer stands out, metres


def damask():
    p, q = XX / 0.265, ZZ / 0.40
    q = q + 0.5 * (np.floor(p) % 2)
    a, b = (p % 1) - 0.5, (q % 1) - 0.5
    r = np.hypot(a * 1.15, b * 0.95)
    t = np.arctan2(b, a)
    m = st(0.30 + 0.09 * np.cos(4 * t) + 0.03 * np.cos(8 * t) - r, 0.0, 0.02) * (1 - 0.75 * st(0.13 + 0.03 * np.cos(6 * t) - r, 0.0, 0.02))
    return np.maximum(m, st(0.045 - np.abs(np.abs(a) + np.abs(b) - 0.5), 0.0, 0.02))


def stripes():
    p = XX / 0.095 % 1
    m = st(p, 0.46, 0.50) * (1 - st(p, 0.96, 1.0))
    f = np.hypot((XX / 0.19 % 1) - 0.63, ((ZZ / 0.21 + 0.5 * np.floor(XX / 0.19) % 1) % 1) - 0.5)
    return m * 0.7 + 0.5 * st(0.11 - f, 0, 0.03)


def room(x0, x1, z0, z1, paint, keep, seed, sheen=0.92):
    """Plaster with its last paint or paper from floor to ceiling; keep: how much of it still hangs there (0..1)."""
    global BC, rough, high
    r = np.random.default_rng(seed)
    a = rect(x0, x1, z0, z1, 0.006)
    edge = np.minimum(np.minimum(XX - x0, x1 - XX), np.minimum(ZZ - z0, z1 - ZZ))
    field = keep - 0.5 + torn * 1.7 + (n_big - 0.5) * 1.1 + 0.25 * st(edge, 0.0, 0.5) - 0.1 + 0.18 * st(ZZ, z0, z1)
    for _ in range(5):                                                                        # sheets that have come down
        cx, cz, s = r.uniform(x0, x1), r.uniform(z0, z1), r.uniform(0.25, 0.8)
        field -= 0.9 * np.exp(-(((XX - cx) / s) ** 2 + ((ZZ - cz) / (s * 1.3)) ** 2))
    on = a * st(field, 0.0, 0.035)
    under = a * st(field + 0.13, 0.0, 0.04)                                                    # the grey backing coat shows round every hole
    BC = mix(BC, col(139, 128, 112) * plaster * (0.86 + 0.2 * n_small[..., None]), under * 0.94)
    BC = mix(BC, paint, on)
    rough = rough + (sheen - rough) * on
    high = np.maximum(high, 0.014 * under + 0.006 * on)
    return on


def aged(c, seed, stain=0.35):
    """A colour as fifty years of rain leave it: paler, streaked, foxed."""
    s = noise(0.5, seed, 0.25, 3.0)
    f = noise(0.22, seed + 1)
    c = c * plaster
    c = c + (c.mean(2, keepdims=True) * 1.02 - c) * 0.42
    c = c * (1.0 - stain * st(s, 0.52, 0.86)[..., None])
    c = c * (1.0 - 0.16 * st(noise(1.1, seed + 2), 0.45, 0.75))[..., None]
    return mix(c, col(136, 114, 82), 0.36 * st(f, 0.58, 0.84))


P1 = 4.62                                                                                      # the partition between front and back
base = np.ones((N, M, 1), F)
# ground floor front, the parlour: green damask up to the rail, cream above it, brown skirting and rail
wall = mix(base * col(150, 166, 138), col(112, 136, 108), damask() * 0.75)
wall = mix(wall, base * col(208, 198, 172), st(ZZ, 2.28, 2.285))
wall = mix(wall, base * col(84, 58, 40), np.clip(rect(0, 5, 2.235, 2.285, 0.002) + rect(0, 5, 0.25, 0.43, 0.002), 0, 1))
wall = aged(wall, 21)
for x0, x1, z0, z1 in ((0.45, 0.95, 1.25, 1.85), (3.45, 4.15, 1.15, 1.95)):                      # where pictures kept the light off
    wall = mix(wall, wall * 1.16 * np.array([0.98, 1.05, 0.98], F), rect(x0, x1, z0, z1, 0.008) * 0.8)
room(0.16, P1 - 0.10, 0.22, 2.84, wall, 0.62, 31)
# ground floor back, the kitchen: bottle-green gloss to the dado, cream distemper over it, a line between
wall = np.where((ZZ < 1.42)[..., None], base * col(52, 82, 64), base * col(206, 196, 160))
wall = mix(wall, base * col(40, 34, 30), rect(4, 9, 1.405, 1.44, 0.002))
wall = aged(wall, 22, 0.30)
wall = mix(wall, wall * 0.62, st(n_mid + 0.5 * st(ZZ, 1.6, 2.8) * st(1.3 - np.abs(XX - 6.85), 0, 1), 0.72, 1.05))       # the range's steam and smoke
on = room(P1 + 0.10, 8.80, 0.22, 2.84, wall, 0.70, 32)
rough = np.where((on > 0.5) & (ZZ < 1.4), 0.55, rough)
# first floor front: rose stripes, torn off in strips from older blue
blue = aged(base * col(134, 152, 170) * (0.92 + 0.08 * (np.sin(XX * 60) * np.sin(ZZ * 60) > 0.2))[..., None], 23)
rose = mix(base * col(205, 176, 166), col(172, 122, 120), stripes())
rose = aged(rose, 24)
wall = mix(blue, rose, st(noise(0.5, 77, 0.35, 2.2) + 0.25 * (n_small - 0.5), 0.40, 0.42))
wall = mix(wall, base * col(214, 206, 186), st(ZZ, 5.42, 5.425))
wall = mix(wall, base * col(92, 66, 48), np.clip(rect(0, 5, 5.38, 5.425, 0.002) + rect(0, 5, 3.15, 3.31, 0.002), 0, 1))
room(0.16, P1 - 0.10, 3.12, 5.86, wall, 0.60, 33)
# first floor back: pale blue distemper, a wardrobe's shape
wall = aged(base * col(172, 188, 192), 25, 0.42)
wall = mix(wall, wall * np.array([0.90, 0.95, 1.02], F) * 0.86, rect(7.55, 8.62, 3.15, 5.02, 0.01) * 0.6)
wall = mix(wall, base * col(120, 112, 100), rect(4, 9, 3.15, 3.29, 0.002))
room(P1 + 0.10, 8.80, 3.12, 5.86, wall, 0.58, 34)
# attic: whitewash straight on the brick
k = house * st(ZZ, 6.10, 6.14) * st(torn + n_big * 0.8, 0.22, 0.60)
BC = mix(BC, BC * 0.35 + col(196, 190, 176) * 0.60, k * 0.75)
# the scullery: whitewash, damp to the knee
k = lean * st(torn + n_big * 0.7, 0.10, 0.45)
BC = mix(BC, BC * 0.3 + col(190, 186, 170) * 0.62, k * 0.85)

# ------------------------------------------------------------------ chimney breasts: hacked off, the stumps faced up with whatever there was
for cx, w in ((2.32, 1.36), (6.85, 1.42)):
    wob = (n_small - 0.5) * 0.10 + (n_fine - 0.5) * 0.04
    top = np.minimum(roof - 0.05, 99)
    a = st(w / 2 + wob - np.abs(XX - cx), 0, 0.02) * (ZZ < top) * st(ZZ, 0.0, 0.05)
    cut = brick * 0.90 * (0.75 + 0.5 * noise(0.10, int(cx * 10), 2.2, 0.75, 2))[..., None]
    cement = col(158, 153, 143) * plaster * (0.85 + 0.25 * n_mid[..., None])
    face = mix(cut, cement, st(noise(0.7, int(cx * 100)) + torn * 0.4, 0.50, 0.55))
    BC = mix(BC, face, a)
    high = np.where(a > 0.5, 0.030, high)
    rough = np.where(a > 0.5, 0.95, rough)
    flue = np.exp(-((XX - cx - 0.12 * np.sin(ZZ * 0.9 + cx)) / 0.17) ** 2) * st(n_mid + 0.25 * torn, 0.34, 0.60) * a             # soot where the flue lies open
    BC = mix(BC, col(24, 22, 21), flue * 0.86)
    for z0, hw, hh in ((0.0, 0.50, 0.98), (3.10, 0.36, 0.78)):                                 # the fireplaces, bricked up in a hurry
        b = rect(cx - hw, cx + hw, z0 + 0.02, z0 + hh, 0.01)
        new = np.roll(raw, 211, 0)
        new = (new + (new.mean(2, keepdims=True) - new) * 0.45) * np.array([0.98, 1.00, 1.04], F) * 1.12           # stocks from a builder's yard, paler
        BC = mix(BC, new, b)
        rim = st(0.05 - np.abs(np.maximum(np.abs(XX - cx) - hw, np.abs(ZZ - z0 - hh / 2 + 0.01) - hh / 2)), 0, 0.03) * (ZZ < z0 + hh + 0.07)
        BC = mix(BC, col(36, 32, 30), rim * 0.65 * st(n_small, 0.2, 0.5))
        high = np.where(b > 0.5, 0.004, high)
        sm = np.exp(-((XX - cx) / (hw * 0.9)) ** 2) * st(ZZ, z0 + hh - 0.02, z0 + hh + 0.05) * (1 - st(ZZ, z0 + hh + 0.1, z0 + hh + 0.9))
        BC = mix(BC, BC * 0.42, sm * 0.7)
        m = np.clip(rect(cx - hw - 0.24, cx + hw + 0.24, z0 + hh + 0.17, z0 + hh + 0.23, 0.004) + rect(cx - hw - 0.21, cx - hw - 0.04, z0, z0 + hh + 0.17, 0.004)
                    + rect(cx + hw + 0.04, cx + hw + 0.21, z0, z0 + hh + 0.17, 0.004), 0, 1)                   # the mantelpiece was never papered behind
        BC = mix(BC, col(168, 158, 140) * plaster, m * 0.62 * st(n_small, 0.25, 0.45))

# the partition's scar and the two floors: a chase of broken laths and plaster; sockets where the joists were
a = st(0.075 + (n_small - 0.5) * 0.07 - np.abs(XX - P1), 0, 0.012) * (ZZ < 5.95)
BC = mix(BC, brick * 0.78 * (0.8 + 0.4 * n_fine[..., None]), a)
high = np.where(a > 0.5, 0.0, high)
for zf in (2.98, 5.98):
    a = st(0.125 + (n_small - 0.5) * 0.08 - np.abs(ZZ - zf), 0, 0.012) * (XX > 0.1) * (XX < 8.95)
    BC = mix(BC, brick * 0.70 * (0.75 + 0.5 * n_fine[..., None]), a)
    high = np.where(a > 0.5, 0.0, high)
    x = 0.32
    while x < 8.8:
        if not any(abs(x - cx) < w / 2 for cx, w in ((2.32, 1.36), (6.85, 1.42))):
            h0 = rect(x - 0.036, x + 0.036, zf - 0.105, zf + 0.085, 0.006)
            if rng.random() < 0.45:
                BC = mix(BC, col(150, 144, 132) * plaster * rng.uniform(0.8, 1.1), h0)
            else:
                BC = mix(BC, col(16, 14, 13), h0)
                high = np.where(h0 > 0.5, -0.05, high)
                run = np.exp(-((XX - x) / 0.03) ** 2) * (ZZ < zf - 0.1) * st(ZZ, zf - 0.1 - rng.uniform(0.3, 1.1), zf - 0.1)
                BC = mix(BC, BC * 0.55, run * 0.6)
        x += 0.40 + rng.uniform(-0.015, 0.015)

# the torn ends of the front and the back wall: every other course a stump of brick, mortar thrown over it since
course = np.floor(ZZ / 0.0741)
jog = np.random.default_rng(5).random(400).astype(F)[np.clip(course.astype(int), 0, 399)]
for xe, sgn in ((0.0, 1.0), (9.0, -1.0)):
    reach = 0.10 + 0.115 * (course % 2) + 0.06 * jog
    d = (XX - xe) * sgn
    a = st(reach + (n_fine - 0.5) * 0.02 - np.abs(d - 0.0), 0, 0.008) * (ZZ < EAVE + 0.1) * (d > -0.12)
    BC = mix(BC, mix(brick * 0.84, col(166, 160, 148) * plaster, st(n_mid + torn * 0.4, 0.42, 0.50)), a)
    high = np.where(a > 0.5, 0.035 * jog + 0.01, high)

# ------------------------------------------------------------------ the roof's line: a cement fillet with rags of lead, tar above it
dr = (ZZ - roof) / np.sqrt(1 + ((RIDGE - EAVE) / 4.5) ** 2)
inx = (XX > -0.02) & (XX < D2 + 0.15)
fil = st(0.062 + (n_small - 0.5) * 0.05 - np.abs(dr - 0.05), 0, 0.010) * inx
tar = st(0.105 + (n_mid - 0.5) * 0.20 + (n_small - 0.5) * 0.08 - np.abs(dr - 0.17), 0, 0.03) * inx * st(n_mid + 0.5 * torn, 0.30, 0.52) * (0.55 + 0.45 * n_small)
BC = mix(BC, col(30, 29, 30) * (0.8 + 0.5 * n_fine[..., None]), tar * 0.90)
BC = mix(BC, col(163, 158, 148) * plaster, fil)
step_ = np.floor((XX * 1.0) / 0.225)
lead = fil * (np.random.default_rng(6).random(80).astype(F)[np.clip(step_.astype(int), 0, 79)] > 0.72)
BC = mix(BC, col(112, 116, 122) * (0.9 + 0.2 * n_small[..., None]), lead)
high = np.where(fil > 0.5, 0.045, high)
rough = np.where(tar > 0.5, 0.72, rough)
rough = np.where(lead > 0.5, 0.55, rough)
dl = (ZZ - (2.65 - (XX - D2) * 0.22))
fl = st(0.05 + (n_small - 0.5) * 0.05 - np.abs(dl - 0.04), 0, 0.01) * (XX > D2 + 0.1) * (XX < 11.65)
BC = mix(BC, col(150, 146, 137) * plaster, fl)
high = np.where(fl > 0.5, 0.04, high)

# ------------------------------------------------------------------ what holds the wall now: three cross-shaped tie plates and their rust
for cx, cz in ((1.05, 3.02), (4.95, 3.05), (8.10, 5.95)):
    dx, dz = XX - cx, ZZ - cz
    bar = np.minimum(np.maximum(np.abs(dx + dz), np.abs(dx - dz) / 9.5), np.maximum(np.abs(dx - dz), np.abs(dx + dz) / 9.5))
    a = np.maximum(st(0.042 - bar, 0, 0.004), st(0.06 - np.hypot(dx, dz), 0, 0.004))
    sh = np.roll(np.roll(a, 14, 0), 9, 1)
    BC = mix(BC, BC * 0.45, cv2.GaussianBlur(sh, (0, 0), 5) * (1 - a) * 0.8)
    rust = np.exp(-(dx / 0.10) ** 2) * (dz < 0) * st(dz, -1.35, -0.05) * (0.4 + 0.6 * noise(0.05, int(cx * 9), 1.0, 6.0, 2))
    BC = mix(BC, col(104, 58, 34), rust * 0.42 * (1 - a))
    BC = mix(BC, col(46, 33, 27) * (0.75 + 0.5 * n_fine[..., None]), a)
    high = np.where(a > 0.5, 0.05, high)

# ------------------------------------------------------------------ alpha: the house, its line and stains; then fifty years of rain over all of it
inside = np.maximum(house.astype(F), lean.astype(F))
A = np.maximum.reduce([inside, fil, tar * 0.96, fl, st(0.08 - np.abs(XX), 0, 0.03) * (ZZ < EAVE) * 0])
A = A * st(ZZ, 0.0, 0.02)
soot = np.exp(-((XX - 4.5) / 1.5) ** 2) * st(dr, 0.2, 0.5) * (1 - st(dr, 0.6, 2.0)) * st(n_mid + torn * 0.4, 0.36, 0.7)      # the old stack stood against the wall
BC = np.where((A < 0.02)[..., None], col(64, 60, 56), BC)
A = np.maximum(A, soot * 0.40)
rain = noise(0.35, 90, 0.22, 5.0)
BC *= (1.0 - 0.21 * st(rain, 0.50, 0.90) - 0.10 * (n_big - 0.5))[..., None]
low = (1 - st(ZZ + (n_mid - 0.5) * 1.2, 0.2, 1.3))
BC = mix(BC, BC * np.array([0.66, 0.84, 0.76], F), low * 0.55)                                    # green to the knee
BC = BC + (BC.mean(2, keepdims=True) - BC) * 0.12
BC = np.clip(BC, 0.03, 1)

# ------------------------------------------------------------------ normal: the bricks where they show, and every layer's edge
bare = np.clip(1 - cv2.GaussianBlur((high > 0.012).astype(F) * (high < 0.029), (0, 0), 2), 0, 1)
nx, ny = (bn[..., 2] * 2 - 1) * bare, (bn[..., 1] * 2 - 1) * bare
h = cv2.GaussianBlur(high + 0.0016 * (n_fine - 0.5) + 0.004 * (n_small - 0.5), (0, 0), 1.6)
px = WM / N
gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 / px, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 / px
nx, ny = np.clip(nx * 0.9 - gx * 0.85, -0.95, 0.95), np.clip(ny * 0.9 - gy * 0.85, -0.95, 0.95)          # DirectX: green looks down the picture
nz = np.sqrt(np.clip(1 - np.clip(nx * nx + ny * ny, 0, 0.92), 0.08, 1))
ao = np.clip(1.0 - 0.55 * cv2.GaussianBlur((high < -0.01).astype(F), (0, 0), 3) - 0.4 * np.clip(cv2.GaussianBlur(h, (0, 0), 9) - h, 0, 0.02) / 0.02, 0.25, 1)
os.makedirs(OUT, exist_ok=True)
u8 = lambda a: np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
cut = slice(STRIP * N // 4 - C0, STRIP * N // 4 - C0 + N // 4)
for kind, im in (("BC", np.dstack([u8(BC), u8(A)])), ("N", u8(np.dstack([nz, ny, nx]) * 0.5 + 0.5)), ("ORM", u8(np.dstack([np.zeros_like(rough), np.clip(rough, 0.05, 1), ao])))):
    np.save(os.path.join(OUT, "_ghost_%s_%d.npy" % (kind, STRIP)), im[:, cut])
