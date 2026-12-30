# ==========================================================================
#  THE DROP  -  the brick and the concrete of Halloran Court and of the district around it, as seamless 4 m tiles
#
#  Writes T_HC_Brick_BC / _ORM / _N and T_HC_Concrete_BC / _ORM / _N (4096 px, 1 px = 1 mm) to export/facade/tiles
#  under the names and with the packing of blender/td_bake_tiles.py. Not to export/textures: td_ue_textured_materials.py imports
#  whatever has changed there, for the whole city. td_ue_facade.py (TD_FACADE_ONLY=tiles) puts them into the project.
#  They are painted in numpy, not baked: a height field first (brick by brick, joint by joint), and the normal map, the
#  cavity, the roughness and the dirt all come from it.
#    BC   sRGB base colour
#    ORM  R cavity (ambient occlusion of the height field), G roughness, B 0
#    N    tangent-space normal, DirectX green
#
#  The brick is the British metric one of the sixties: 215 x 65 mm faces, 10 mm joints, so 225 x 75 mm to a brick, laid in
#  stretcher bond with now and then two snapped headers in the place of a stretcher. A tile is 18 bricks x 54 courses, 4.05 m;
#  materials that still sample it as 4.0 m get bricks 1.2 % small, which nobody sees. In the even courses (counted from the
#  bottom) the joints lie half a brick along. Halloran Court's bays are 3 m and their UVs start again at 0 on each, which no
#  British brick divides: td_ue_facade.py gives the kit a brick material that takes the bond from the place on the wall.
#  The concrete of the bands does use those UVs: its fields are the same at u = 3 m as at u = 0 (SEAM), so no bay line shows.
#
#  Run in a background Blender (numpy only):  blender -b --factory-startup -P blender/td_facade_tiles.py -- [brick] [concrete] [look]
# ==========================================================================
import os
import sys
import time

import numpy as np

OUT = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "facade", "tiles")
BW, RH = 0.225, 0.075           # brick and course, joints included (m)
BRICK_TILE, CONCRETE_TILE = 18 * BW, 4.0
PX = 4096
MM = 0.001
F = np.float32


# ------------------------------------------------------------------ fields
PPM = PX / BRICK_TILE            # pixels per metre: set for the tile that is being painted


def scale_to(n, tile):
    global PPM
    PPM = n / tile


class Fields:
    """Seamless random fields over one tile, normalised to mean 0, deviation 1."""

    def __init__(self, n, seed, seam=None):
        self.n, self.rng, self.seam = n, np.random.default_rng(seed), seam
        fx = np.fft.rfftfreq(n, d=1.0 / PPM)                   # cycles per metre
        fz = np.fft.fftfreq(n, d=1.0 / PPM)
        self.fx, self.fz = fx[None, :].astype(F), fz[:, None].astype(F)

    def band(self, short, long, slope=1.0, ax=1.0, az=1.0, seam=True):
        """Noise of wavelengths short..long (m); slope: how much stronger the long ones are; ax, az: how many times longer along x / z."""
        f = np.sqrt((self.fx * ax) ** 2 + (self.fz * az) ** 2)
        f[0, 0] = 1.0
        g = f ** -slope * np.exp(-(f * short) ** 2 * 0.7) * (1.0 - np.exp(-(f * long) ** 2 * 1.5))
        g[0, 0] = 0.0
        w = self.rng.standard_normal((self.n, self.n), dtype=F)
        a = np.fft.irfft2(np.fft.rfft2(w) * g, s=(self.n, self.n)).astype(F)
        a -= a.mean()
        a /= a.std()
        return self.sew(a) if seam else a

    def sew(self, a):
        """Makes the field at u = SEAM the same as at u = 0, blended in over 0.3 m on both sides."""
        if self.seam is None:
            return a
        s = int(round(self.seam * PPM))
        x = np.abs(np.arange(self.n) - s) / (0.3 * PPM)
        w = np.clip(1.0 - x, 0.0, 1.0)
        w = (w * w * (3.0 - 2.0 * w)).astype(F)[None, :]
        k = np.sqrt(w * w + (1.0 - w) ** 2)
        return (a * (1.0 - w) + np.roll(a, s, axis=1) * w) / k


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, k):
    return a + (b - a) * (k[..., None] if np.ndim(a) == 3 and np.ndim(k) == 2 else k)


def blur(a, r):
    """Gaussian blur, radius r in metres, wrapping round."""
    n = a.shape[0]
    fx, fz = np.fft.rfftfreq(n, d=1.0 / PPM)[None, :], np.fft.fftfreq(n, d=1.0 / PPM)[:, None]
    g = np.exp(-2.0 * (np.pi * r) ** 2 * (fx * fx + fz * fz))
    return np.fft.irfft2(np.fft.rfft2(a) * g, s=a.shape).astype(F)


def normal(h):
    k = 0.5 * PPM
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    inv = 1.0 / np.sqrt(dx * dx + dz * dz + 1.0)
    return np.stack([-dx * inv, -dz * inv, inv], 2)


def cavity(h, reach=(1, 2, 4, 7, 12, 18)):
    """How much of the sky a point of the height field sees: horizon angles in eight directions, 1 = all of it."""
    occ = np.zeros_like(h)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
        top = np.zeros_like(h)
        for s in reach:
            d = s * np.hypot(dx, dz) / PPM
            np.maximum(top, (np.roll(h, (-dz * s, -dx * s), (0, 1)) - h) / d, out=top)
        occ += top / np.sqrt(1.0 + top * top)
    return 1.0 - occ / 8.0


def rgb(r, g, b):
    return np.array([r, g, b], dtype=F) / 255.0


# ------------------------------------------------------------------ brick
def brick(tile=BRICK_TILE, seed=1963, n=PX):
    scale_to(n, tile)
    fl = Fields(n, seed)
    rng = np.random.default_rng(seed + 1)
    cols, rows = int(round(tile / BW)), int(round(tile / RH))
    ax = (np.arange(n, dtype=F) + 0.5) / PPM
    X, Zc = ax[None, :], ax[:, None]

    # courses that are not ruled: the whole wall wanders by about a millimetre
    wx = fl.band(0.25, 1.2) * F(0.7 * MM)
    wz = fl.band(0.20, 1.5) * F(0.9 * MM)
    x, z = X + wx, Zc + wz
    row = np.floor(z / RH).astype(np.int32)
    odd = (row & 1).astype(F)                                  # the joints of the odd courses lie at 0, 0.2, 0.4 ...
    col = np.floor(x / BW + 0.5 * (1.0 - odd)).astype(np.int32)
    lx = x - (col + 0.5 * odd) * BW                            # from the brick's centre
    lz = z - (row + 0.5) * RH
    row %= rows
    col %= cols
    b = row * cols + col
    nb = rows * cols
    odds = _spread(rng, rows, cols)                            # 0 ordinary, 1 burnt dark, 2 pale, 3 two snapped headers
    split = (odds == 3)[b]
    right = split & (lx > 0)
    lx = np.where(split, lx + np.where(right, -0.25, 0.25) * F(BW), lx)
    half = np.where(split, 0.25, 0.5).astype(F) * F(BW)        # half the length of this brick with its joint
    b = b + nb * right                                         # the second header has its own numbers
    na = 2 * nb

    def nrm(s, c=2.2):                                         # one value a brick
        return (np.clip(rng.standard_normal(na), -c, c) * s).astype(F)

    def uni(lo=0.0, hi=1.0):
        return rng.uniform(lo, hi, na).astype(F)

    def odd_ones(k):
        return np.concatenate([odds == k, np.zeros(nb, dtype=bool)]).astype(F)

    ox, oz = rng.integers(0, n, na), rng.integers(0, n, na)
    I, J = np.arange(n)[None, :], np.arange(n)[:, None]
    ii, jj = (I + ox[b]) % n, (J + oz[b]) % n

    def own(a):                                                # every brick cut from its own place in the field
        return a[jj, ii]

    # --- the outline of each brick: size, place, turn, edges that wander, chips, a lost corner here and there
    th = nrm(0.0016, 2.0)[b]
    px = lx - nrm(0.7 * MM)[b] + lz * th
    pz = lz - nrm(0.45 * MM)[b] - lx * th
    hx = half - F(4.9 * MM) + nrm(0.7 * MM)[b]
    hz = (F(RH * 0.5 - 4.9 * MM) + nrm(0.45 * MM))[b]
    r = F(1.3 * MM)
    qx, qz = np.abs(px) - hx + r, np.abs(pz) - hz + r
    d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r     # < 0 inside
    e1, e2 = fl.band(0.012, 0.07, 1.2, seam=False), fl.band(0.0022, 0.012, 0.8, seam=False)
    e1, e2 = own(e1), own(e2)
    d += e1 * F(0.40 * MM) + e2 * F(0.17 * MM)
    ch = own(fl.band(0.006, 0.030, 1.0, seam=False))
    chip = step(ch, 1.45, 2.7) * (uni() ** 2 * 1.7)[b]
    rough_edge = own(fl.band(0.03, 0.12, 1.0, seam=False))
    chip += step(rough_edge, 1.4, 2.6) * step(e2, -0.5, 1.5) * F(0.5)
    d0 = d.copy()
    d += chip * F(4.6 * MM)
    corner = (rng.random(na) < 0.10) * uni(5.0, 13.0) * F(MM)
    csx, csz = rng.choice((-1.0, 1.0), na).astype(F)[b], rng.choice((-1.0, 1.0), na).astype(F)[b]
    dc = corner[b] - np.hypot(px - csx * hx, pz - csz * hz) * (1.0 + 0.16 * e1)
    lost = corner[b] > 0
    d = np.where(lost, np.maximum(d, dc), d)
    chipped = step(d - d0, 0.6 * MM, 2.2 * MM) * step(d, 3.5 * MM, -1.0 * MM) + np.where(lost, step(dc, -2.5 * MM, 0.5 * MM), 0.0)
    chipped = np.clip(chipped, 0.0, 1.0)

    # --- the skin: nearly flat, dragged up and down by the die, a crease or a tear now and then, grain, pits
    drag = own(fl.band(0.0021, 0.010, 0.7, az=12.0, seam=False))
    swell = own(fl.band(0.018, 0.08, 1.3, seam=False))
    grain = fl.band(0.0011, 0.0030, 0.3, seam=False)
    # a crease is a fold of the clay: a line that opens and closes, mostly level, one or two on some of the bricks
    cr = own(fl.band(0.030, 0.12, 1.8, ax=2.2, seam=False))
    crease = np.exp(-(cr / 0.030) ** 2) * step(own(fl.band(0.020, 0.07, 1.0, ax=1.6, seam=False)), 1.0, 2.1)
    pit = step(own(fl.band(0.0022, 0.0060, 0.6, seam=False)), 3.15, 4.2)
    kd, ks = uni(0.25, 1.0)[b], uni(0.3, 1.0)[b]
    skin = (drag * kd * F(0.085) + swell * ks * F(0.13) + own(grain) * F(0.026) - crease * uni(0.0, 1.0)[b] * F(0.60) - pit * F(0.6)) * F(MM)
    hb = nrm(0.45 * MM)[b] + px * nrm(0.0045)[b] + pz * nrm(0.007)[b] + skin
    wr = (1.5 + 0.8 * step(e1, -0.5, 1.8)) * MM                # the arris: worn round over a millimetre or two, never a bevel
    t = np.clip(-d / wr, 0.0, 1.0)
    hb -= (1.0 - t) ** 2 * F(0.8 * MM)
    hb -= chipped * (1.1 + 0.55 * ch) * F(MM)
    hb = np.where(d > 0, hb - d * 2.6, hb)

    # --- the joints: struck hollow, washed out in places, flush and smeared over the arris in others
    j1, j2 = fl.band(0.04, 0.30, 1.0), fl.band(0.008, 0.05, 0.8)
    sand, sand2 = fl.band(0.0012, 0.0035, 0.2), fl.band(0.0030, 0.0080, 0.4)
    patch = fl.band(0.25, 0.9, 1.2)
    wash = step(j1 * 0.7 + patch * 0.6, 0.55, 1.9)
    flush = step(fl.band(0.05, 0.25, 0.9, ax=1.7) * 0.9 - patch * 0.35, 0.80, 2.0)
    t = np.clip(d / (4.6 * MM), 0.0, 1.0)
    head = np.abs(lx) > half - F(9.0 * MM)                            # the upright joints: never as full as the beds
    depth = (0.35 + 1.55 * (1.0 - (1.0 - t) ** 2)) * (1.0 + 0.25 * j2) + wash * (1.5 + 0.7 * j2) + head * (0.35 + 0.3 * j2)
    depth *= 1.0 - 0.9 * flush
    hole = step(fl.band(0.004, 0.011, 0.5), 2.35, 3.1)
    hm = -(np.maximum(depth, 0.05) + hole * 1.6) * F(MM) + (sand * 0.10 + sand2 * 0.13) * F(MM) * (1.0 + 1.0 * wash)
    reach = (flush * (2.6 + 2.2 * j2 + 1.6 * e1) + 0.30 * e2) * MM                           # how far the smear goes over the brick
    film = step(d + reach, -0.6 * MM, 0.9 * MM) * step(flush, 0.03, 0.35)
    film *= np.where(d < 0, 0.80 + 0.20 * step(sand2, -1.0, 0.8), 1.0)
    hs = hb + (0.28 + 0.16 * j2 + 0.10 * sand2) * F(MM)
    gap = np.exp(-((d - 0.4 * MM) / (0.55 * MM)) ** 2) * step(fl.band(0.03, 0.14, 0.8), 0.35, 1.3) * (1.0 - film)
    inside = step(d, 0.5 * MM, -0.5 * MM)                      # 1 on the brick, 0 in the joint
    h = np.maximum(hb, hm)
    h = np.where(d < 0, h + (hs - h) * film, np.maximum(h, hm))
    h -= gap * F(1.5 * MM)
    is_brick = inside * (1.0 - film)
    del qx, qz, I, J, hs

    # --- colour: one family that drifts over the wall, a few burnt dark, now and then a pale one
    cz = (np.arange(rows) + 0.5) * RH
    drift = np.empty((rows, cols), dtype=F)
    big = fl.band(0.5, 1.8, 0.8)
    for q in range(rows):
        cx = (np.arange(cols) + (0.5 if q & 1 else 0.0)) * BW
        drift[q] = big[int(cz[q] * PPM) % n, (cx * PPM).astype(int) % n]
    fam = 0.42 * np.tile(drift.ravel(), 2) + 0.90 * rng.standard_normal(na)
    fam = np.argsort(np.argsort(fam)) / (na - 1.0)
    keys = np.stack([rgb(107, 65, 55), rgb(119, 71, 57), rgb(128, 78, 61), rgb(136, 85, 66), rgb(146, 94, 71)])
    at = np.array([0.0, 0.25, 0.55, 0.85, 1.0])
    base = np.stack([np.interp(fam, at, keys[:, c]) for c in range(3)], 1).astype(F)
    burnt, pale = odd_ones(1), odd_ones(2)
    base += (rgb(84, 59, 53) - base) * (burnt * uni(0.45, 0.95))[:, None]
    base += (rgb(155, 107, 84) - base) * (pale * uni(0.4, 0.9))[:, None]
    base *= (1.0 + nrm(0.022))[:, None]
    alb = base[b]
    m1, m2 = own(fl.band(0.010, 0.07, 1.1, seam=False)), own(fl.band(0.0020, 0.010, 0.5, seam=False))
    hue = own(fl.band(0.015, 0.09, 1.0, seam=False))
    tone = 1.0 + 0.048 * m1 + 0.040 * m2 + 0.030 * drag * kd + px * nrm(0.55)[b]
    # the bricks stood crosswise on each other in the kiln: a paler or darker band across about a third of them
    band = step(np.abs(px - uni(-0.055, 0.055)[b] + 0.0016 * hue) - uni(0.012, 0.030)[b], 0.004, -0.004)
    tone *= 1.0 + band * ((rng.random(na) < 0.32) * rng.choice((-0.115, 0.075), na)).astype(F)[b]
    alb = alb * tone[..., None]
    alb *= 1.0 + hue[..., None] * np.array([0.012, -0.010, -0.022], dtype=F)
    fleck = step(own(fl.band(0.0016, 0.0046, 0.4, seam=False)), 2.7, 3.9)
    alb *= (1.0 - 0.45 * fleck)[..., None]
    alb = mix(alb, rgb(176, 146, 122), step(own(fl.band(0.0014, 0.0036, 0.2, seam=False)), 2.9, 3.6) * F(0.55))
    alb = mix(alb, rgb(150, 92, 70), chipped * F(0.42))
    # the mortar: lime and river sand, sixty winters old
    mor = rgb(133, 125, 113) * (1.0 + 0.045 * j1 + 0.05 * sand2 + 0.075 * sand + 0.04 * patch)[..., None]
    mor *= (1.0 - 0.17 * wash - 0.35 * hole - 0.08 * head)[..., None]
    mor = mix(mor, rgb(150, 142, 129), np.clip(flush, 0, 1) * F(0.40))
    cover = np.clip(1.0 - is_brick, 0.0, 1.0)
    alb = mix(alb, mor, cover)
    alb *= (1.0 - 0.55 * gap)[..., None]

    # --- what sixty years left on it, from the height field and in patches bigger than a brick
    fine = blur(h, 1.6 * MM) - h
    wide = blur(h, 6.0 * MM) - h
    grim = np.clip(fine / (0.35 * MM), 0.0, 1.0) * 0.20 + np.clip(wide / (2.2 * MM), 0.0, 1.0) * 0.24
    alb *= (1.0 - grim)[..., None]
    soot = step(fl.band(0.30, 1.0, 1.0) * 0.8 + fl.band(0.02, 0.10, 0.8, az=9.0) * 0.45, 0.35, 2.1)
    soot *= 0.75 + 0.25 * step(m1, -1.2, 0.8)
    grey = alb.mean(2, keepdims=True) * np.array([0.80, 0.765, 0.74], dtype=F)
    alb = mix(alb, grey, soot * F(0.20))                      # faint: a strong patch would come back every four metres
    bloom = step(fl.band(0.22, 0.8, 1.0) - 0.25 * soot, 0.80, 2.6) * uni(0.25, 1.0)[b]
    bloom *= step(fl.band(0.004, 0.035, 1.3) + 0.5 * m1, -1.6, 2.0) * (1.0 - 0.5 * cover)
    alb = mix(alb, rgb(178, 168, 157), bloom * F(0.36))
    alb *= (1.0 + 0.020 * fl.band(0.4, 2.0, 0.6))[..., None]

    rough = 0.865 + 0.016 * m1 + 0.018 * m2 - 0.10 * burnt[b] * (0.6 + 0.4 * step(m1, -1, 1)) + 0.02 * soot
    rough = mix(rough, 0.945 + 0.012 * sand, cover)
    rough = mix(rough, 0.95, np.clip(bloom + grim * 0.5, 0.0, 1.0))
    ao = cavity(h)
    return alb, rough, ao, h


def _spread(rng, rows, cols, dark=0.040, pale=0.022, pairs=0.018):
    """Picks the odd bricks so that no two lie close together: thrown dice make clusters, and the eye finds them again in
    the next tile."""
    kind = np.zeros((rows, cols), dtype=np.int32)
    want = [1] * int(dark * rows * cols) + [2] * int(pale * rows * cols) + [3] * int(pairs * rows * cols)
    rng.shuffle(want)
    placed = []
    lim, tries = 0.36, 0
    while want and tries < 200000:
        tries += 1
        if tries % 4000 == 0:
            lim *= 0.92
        r, c = int(rng.integers(rows)), int(rng.integers(cols))
        x, z = (c + 0.5 * (r & 1)) * BW, r * RH
        for px, pz in placed:
            dx, dz = abs(px - x), abs(pz - z)
            if min(dx, cols * BW - dx) ** 2 + min(dz, rows * RH - dz) ** 2 < lim * lim * rng.uniform(0.35, 1.0):
                break
        else:
            placed.append((x, z))
            kind[r, c] = want.pop()
    return kind.ravel()


# ------------------------------------------------------------------ concrete
def concrete(tile=CONCRETE_TILE, seed=1964, seam=3.0, n=PX):
    """Shuttered concrete of the sixties, washed for sixty years: the boards' faint lines, blow holes, the skin gone in
    patches and the sand and small stones showing, hairline crazing. Bands, sills, lintels, slabs and kerbs."""
    scale_to(n, tile)
    fl = Fields(n, seed, seam)
    rng = np.random.default_rng(seed + 1)
    ax = (np.arange(n, dtype=F) + 0.5) / PPM
    X, Zc = ax[None, :], ax[:, None]
    big, mid, small = fl.band(0.30, 1.6, 0.9), fl.band(0.05, 0.35, 1.0), fl.band(0.008, 0.05, 0.9)
    sand, grit = fl.band(0.0012, 0.0032, 0.2), fl.band(0.0032, 0.0090, 0.4)
    # boards 0.125 m wide laid flat: a level each, a fin or a groove where two met, the grain of the wood
    bz = Zc + fl.band(0.4, 2.0, 1.0) * F(0.8 * MM)
    brd = np.floor(bz / 0.125).astype(np.int32)
    nbd = int(round(tile / 0.125))
    lev = rng.normal(0.0, 0.28, nbd)[brd % nbd]
    e = np.abs(bz - np.round(bz / 0.125) * 0.125)
    fin = np.exp(-(e / (1.1 * MM)) ** 2) * (step(fl.band(0.05, 0.4, 1.0), 0.0, 1.4) * 0.9 - step(fl.band(0.05, 0.4, 1.0), 0.4, 1.6) * 1.1)
    wood = fl.band(0.0022, 0.010, 0.8, ax=20.0)
    worn = step(mid * 0.55 + big * 0.55 + small * 0.25, 0.10, 1.50)              # where the skin has gone
    stone = fl.band(0.0055, 0.014, 0.3)
    stones = step(stone, 0.85, 1.5) * step(worn, 0.35, 0.9)
    bug = np.zeros((n, n), dtype=F)                                              # blow holes: air caught at the shutter
    for q in range(int(170 * tile * tile)):
        rad = min(0.0048, 0.0009 + rng.exponential(0.00085))
        cx, cz = rng.uniform(0, tile, 2)
        if seam is not None and min(cx, tile - cx, abs(cx - seam)) < 0.012:
            continue                                       # half a hole at every bay line
        k = int(rad * PPM) + 3
        i, j = np.arange(int(cx * PPM) - k, int(cx * PPM) + k + 1), np.arange(int(cz * PPM) - k, int(cz * PPM) + k + 1)
        dx, dz = (i + 0.5) / PPM - cx, (j + 0.5) / PPM - cz
        el = rng.uniform(0.75, 1.3)
        dd = np.sqrt((dx[None, :] * el) ** 2 + (dz[:, None] / el) ** 2) / rad
        v = np.clip(1.25 - dd, 0.0, 1.0) ** 0.6 * min(1.0, rad / 0.0022)
        s = np.ix_(j % n, i % n)
        bug[s] = np.maximum(bug[s], v)
    cr = fl.band(0.05, 0.28, 1.5)
    hair = np.exp(-(cr / 0.010) ** 2) * step(fl.band(0.2, 0.8, 1.0), 0.75, 1.7)   # crazing, only in patches
    h = (lev + fin * 0.45 + wood * 0.10 * (1.0 - worn) + mid * 0.25 + small * 0.10 + sand * (0.035 + 0.075 * worn)
         + grit * (0.02 + 0.10 * worn) - worn * 0.45 + stones * 0.45 - bug * 2.4 - hair * 0.8) * F(MM)
    alb = np.broadcast_to(rgb(133, 130, 124), (n, n, 3)).copy()
    alb *= (1.0 + 0.040 * big + 0.045 * mid + 0.030 * small + 0.022 * grit + 0.035 * sand + 0.018 * wood * (1.0 - worn)
            + 0.03 * rng.normal(0.0, 1.0, nbd)[brd % nbd])[..., None]
    alb = mix(alb, rgb(124, 118, 108) * (1.0 + 0.12 * sand + 0.07 * grit)[..., None], worn * F(0.45))
    tint = np.stack([1.0 + 0.10 * stone, 1.0 + 0.06 * stone, 1.0 + 0.01 * stone], 2)
    alb = mix(alb, rgb(136, 129, 119) * tint, stones * F(0.45))
    alb *= (1.0 - 0.52 * np.clip(bug * 1.2, 0, 1) - 0.34 * hair - 0.10 * np.clip(-fin, 0, 1))[..., None]
    dirt = step(fl.band(0.015, 0.10, 0.9, az=8.0) * 0.6 + big * 0.55 + small * 0.2, 0.25, 2.2)
    alb = mix(alb, alb * np.array([0.78, 0.765, 0.735], dtype=F), dirt * F(0.65))
    lime = step(fl.band(0.02, 0.12, 1.0, az=3.0) + small * 0.35, 1.25, 2.6)
    alb = mix(alb, rgb(168, 164, 156), lime * F(0.40))
    alb *= (1.0 - np.clip((blur(h, 2.0 * MM) - h) / (0.6 * MM), 0.0, 1.0) * 0.16)[..., None]
    rough = 0.865 + 0.05 * worn + 0.012 * small + 0.02 * dirt + 0.05 * np.clip(bug, 0, 1) + 0.008 * sand
    return alb, rough, cavity(h), h


# ------------------------------------------------------------------ out
def maps(alb, rough, ao, h):
    nn = normal(h)
    nn[:, :, 1] *= -1.0                                        # DirectX green
    orm = np.stack([np.clip(ao, 0, 1), np.clip(rough, 0.3, 1.0), np.zeros_like(rough)], 2)
    return {"BC": np.clip(alb, 0.0, 1.0), "ORM": orm, "N": nn * 0.5 + 0.5}


def write_png(path, a, space):
    import bpy
    img = bpy.data.images.new("TMP_" + os.path.basename(path), a.shape[1], a.shape[0], alpha=False, float_buffer=False)
    img.colorspace_settings.name = space
    px = np.ones((a.shape[0], a.shape[1], 4), dtype=F)
    px[:, :, :3] = np.round(np.clip(a, 0.0, 1.0) * 255.0) / 255.0
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    import json
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    what = [a for a in args if a in ("brick", "concrete")] or ["brick", "concrete"]
    os.makedirs(OUT, exist_ok=True)
    rep = {}
    for w in what:
        t0 = time.time()
        a = brick() if w == "brick" else concrete()
        m = maps(*a)
        base = {"brick": "T_HC_Brick", "concrete": "T_HC_Concrete"}[w]
        for k, v in m.items():
            write_png(os.path.join(OUT, "%s_%s.png" % (base, k)), v, "sRGB" if k == "BC" else "Non-Color")
        if "look" in args:
            bc = m["BC"]
            n = bc.shape[0]
            s = int(3.0 * PPM)
            bay = np.concatenate([bc[1000:2024, s - 512:s], bc[1000:2024, :512]], 1)          # across a bay line of the kit (concrete)
            one = bc[2048:3072, 1024:2048]
            front = np.concatenate([np.concatenate([bc] * 2, 1)] * 2, 0).reshape(n // 4, 8, n // 4, 8, 3).mean((1, 3))
            strip = np.concatenate([bay, one, front], 1)
            write_png(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(OUT))), "review", "facade_tile_%s.png" % w), strip, "sRGB")
        rep[w] = {"seconds": round(time.time() - t0, 1), "bc": [round(float(v) * 255, 1) for v in m["BC"].reshape(-1, 3).mean(0)],
                  "rough": round(float(m["ORM"][:, :, 1].mean()), 3), "ao": round(float(m["ORM"][:, :, 0].mean()), 3),
                  "height_mm": [round(float(a[3].min()) * 1000, 2), round(float(a[3].max()) * 1000, 2)]}
    print("@@JSON@@" + json.dumps(rep))


if __name__ == "__main__" and not os.environ.get("TD_FACADE_TILES_NO_RUN"):
    main()
