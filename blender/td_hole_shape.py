"""THE DROP - the sinkhole's shape, in plain numpy (no bpy): the noise, the rim outline, the floor's heights, and the rock
and soil of the walls as grids of points with their masks. blender/td_hole_walls.py turns the grids into meshes,
blender/td_hole_rocks.py puts blocks on the floor and the ledges.

Blender metres, street at z = 0, the hole's centre at (HOLE_CX, HOLE_CY). The rim outline is rim_points() of
blender/td_city_lowbank.py, read from that file so the two cannot drift apart. The crust (road, sub-base, topsoil down to
about 1.6 m) belongs to blender/td_rim_*.py: the wall starts at TOP_Z, at least TOP_BACK outward of the outline.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2.0 * math.pi
TOP_Z = 1.3                  # depth of the wall's top edge, under the crust
TOP_BACK = 0.75              # it stays this far outside the rim outline there (the crust overhangs it)
DEPTH = 150.0
R0 = 27.0                    # the arc coordinate a = (theta + pi) * R0 runs once round the hole
LA = TAU * R0


def _lowbank():
    """The city builder's namespace without running it (its last line is a bare main())."""
    path = os.path.join(HERE, "td_city_lowbank.py")
    if not os.path.exists(path):
        path = "/mnt/user-data/uploads/THE_DROP/blender/td_city_lowbank.py"
    src = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    ns = {"__name__": "td_city_lowbank_read", "__file__": path}
    exec(compile(src.rstrip().rsplit("\nmain()", 1)[0], path, "exec"), ns)  # noqa: S102 (our own file)
    return ns


CITY = _lowbank()
HOLE_CX, HOLE_CY, HINGE_Y, HANG_X = CITY["HOLE_CX"], CITY["HOLE_CY"], CITY["HINGE_Y"], CITY["HANG_X"]


# ------------------------------------------------------------------ noise
def h32(ix, iy, seed):
    """Random numbers 0..1 from integer lattice points."""
    with np.errstate(over="ignore"):
        h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + int(seed) * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
        h = h ^ (h >> 13)
    return (h & 0xFFFFFF).astype(np.float32) / 16777216.0


def _wrap(ix, n):
    return np.mod(ix, n) if n else ix


def gnoise(x, y, seed=0, nx=0, ny=0):
    """Gradient noise, about -1..1. nx, ny: whole periods (in cells) for a pattern that closes on itself, 0 for none."""
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    xi, yi = xi.astype(np.int64), yi.astype(np.int64)
    u, v = xf * xf * xf * (xf * (xf * 6 - 15) + 10), yf * yf * yf * (yf * (yf * 6 - 15) + 10)

    def corner(dx, dy):
        a = h32(_wrap(xi + dx, nx), _wrap(yi + dy, ny), seed) * np.float32(TAU)
        return np.cos(a) * (xf - dx) + np.sin(a) * (yf - dy)
    a, b, c, d = corner(0, 0), corner(1, 0), corner(0, 1), corner(1, 1)
    top = a + (b - a) * u
    return 1.45 * (top + ((c + (d - c) * u) - top) * v)


def fbm(x, y, seed=0, octaves=4, gain=0.5, nx=0, ny=0):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        k = 2 ** o
        total = total + amp * gnoise(x * k, y * k, seed + 17 * o, nx * k, ny * k)
        norm += amp
        amp *= gain
    return total / norm


def cells(x, y, seed=0, nx=0, ny=0, jitter=0.9):
    """The 9 feature points round each point: arrays (9, ...) of offsets dx, dy and two random numbers per point."""
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    xi, yi = xi.astype(np.int64), yi.astype(np.int64)
    dx, dy, ids = [], [], []
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cx, cy = _wrap(xi + i, nx), _wrap(yi + j, ny)
            px = i + 0.5 + jitter * (h32(cx, cy, seed + 1) - 0.5)
            py = j + 0.5 + jitter * (h32(cx, cy, seed + 2) - 0.5)
            dx.append(xf - px)
            dy.append(yf - py)
            ids.append((cx, cy))
    return dx, dy, ids


def facets(x, y, seed=0, nx=0, ny=0, tilt=1.0, dome=1.1, spread=0.5):
    """Broken rock: the highest of a random tilted plane per cell, so flat faces meet along sharp edges. About -0.6..1."""
    dx, dy, ids = cells(x, y, seed, nx, ny)
    best = None
    for k in range(9):
        cx, cy = ids[k]
        g1 = (h32(cx, cy, seed + 3) - 0.5) * 2 * tilt
        g2 = (h32(cx, cy, seed + 4) - 0.5) * 2 * tilt
        v = (h32(cx, cy, seed + 5) - 0.5) * spread + g1 * dx[k] + g2 * dy[k] - dome * (dx[k] ** 2 + dy[k] ** 2)
        best = v if best is None else np.maximum(best, v)
    return best


def planes(x, y, seed=0, nx=0, ny=0, tilt=1.0, dome=0.34, spread=0.7):
    """As facets, but the faces are flat: the domes are so shallow that points two cells away count too."""
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    xi, yi = xi.astype(np.int64), yi.astype(np.int64)
    best = None
    for j in range(-2, 3):
        for i in range(-2, 3):
            if abs(i) == 2 and abs(j) == 2:
                continue
            cx, cy = _wrap(xi + i, nx), _wrap(yi + j, ny)
            dx = xf - (i + 0.5 + 0.9 * (h32(cx, cy, seed + 1) - 0.5))
            dy = yf - (j + 0.5 + 0.9 * (h32(cx, cy, seed + 2) - 0.5))
            v = ((h32(cx, cy, seed + 5) - 0.5) * spread + (h32(cx, cy, seed + 3) - 0.5) * 2 * tilt * dx
                 + (h32(cx, cy, seed + 4) - 0.5) * 2 * tilt * dy - dome * (dx * dx + dy * dy))
            best = v if best is None else np.maximum(best, v)
    return best


def smooth(a, b, x):
    t = np.clip((np.asarray(x, dtype=np.float32) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the floor
def floor_z(x, y, fine=True):
    """Height of the ground on the floor: a cone of what fell in, highest under the hanging block, a skirt of fallen rock
    along the foot of the walls, and a low place in the north where water stands. fine=False leaves out the rubble's own
    bumps (up to about 0.4 m)."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    hx, hy = HOLE_CX - 1.5, HINGE_Y + 8.5
    ang = np.arctan2(y - hy, x - hx)
    d = np.sqrt((x - hx) ** 2 + (y - hy) ** 2 + 9.0) - 2.2                      # a blunt top, not a point
    lobe = 1.0 + smooth(3.0, 16.0, d) * (0.13 * np.sin(2 * ang + 0.7) + 0.09 * np.sin(5 * ang + 2.1) + 0.05 * np.sin(9 * ang))
    lobe = lobe + 0.10 * fbm(x / 9.0, y / 9.0, 541, 2)
    t = np.clip(1.0 - d / (32.0 * lobe), 0.0, 1.0)
    cone = 16.6 * t ** 1.18
    r = np.hypot(x - HOLE_CX, y - HOLE_CY)
    th = np.arctan2(y - HOLE_CY, x - HOLE_CX)
    skirt = smooth(17.0, 27.5, r) * (2.6 + 1.7 * np.sin(3 * th + 0.8) + 1.1 * np.sin(7 * th + 2.0))
    base = np.maximum(cone, 0.0) + np.maximum(skirt, 0.0) * (1.0 - 0.6 * t)
    big = 0.75 * fbm(x / 7.0, y / 7.0, 501, 3)
    z = -DEPTH + base + big * (0.35 + 0.65 * smooth(0.2, 2.5, base))
    if fine:
        lump = facets(x / 2.3, y / 2.3, 511, tilt=0.8) * 0.34 + facets(x / 0.95, y / 0.95, 521, tilt=0.9) * 0.15
        lump = lump + 0.05 * fbm(x / 0.4, y / 0.4, 531, 2)
        z = z + lump * (0.25 + 0.75 * smooth(0.1, 1.6, base))
    return z


WATER_Z = -DEPTH + 0.02       # what stands in the low place


_FTH = np.arange(1024) * TAU / 1024 - math.pi
_FR = np.array([CITY["rim_r"](t) for t in _FTH]) * 1.03


def floor_radius(th):
    """The wall's foot: how far out the floor reaches."""
    return np.interp(th, _FTH, _FR, period=TAU)


def write_floor_json(path, step=1.0):
    pts = []
    n = int(34 / step)
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x, y = HOLE_CX + i * step, HOLE_CY + j * step
            r = math.hypot(x - HOLE_CX, y - HOLE_CY)
            if r < floor_radius(math.atan2(y - HOLE_CY, x - HOLE_CX)):
                pts.append((x, y))
    p = np.array(pts)
    zs = floor_z(p[:, 0], p[:, 1])
    data = {"note": "THE DROP: the sinkhole's floor, Blender metres [x, y, z] on a grid; made by blender/td_hole_shape.py. "
                    "Unreal cm = (100 x, -100 y, 100 z). water_z: standing water in the low place in the north.",
            "step_m": step, "water_z": WATER_Z, "points": [[round(float(a), 2), round(float(b), 2), round(float(c), 3)]
                                                           for (a, b), c in zip(pts, zs)]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)
    return len(pts), float(zs.min()), float(zs.max())


# ------------------------------------------------------------------ the walls: the big shapes
def _polar_outline():
    pts = [(p.x - HOLE_CX, p.y - HOLE_CY) for _, p in CITY["rim_points"]()]
    ph = np.array([math.atan2(y, x) for x, y in pts])
    r = np.array([math.hypot(x, y) for x, y in pts])
    o = np.argsort(ph)
    return ph[o], r[o]


_OPH, _OR = _polar_outline()


def outline_r(phi):
    """The rim outline as a radius from the centre, by direction (the outline is star-shaped)."""
    return np.interp(phi, _OPH, _OR, period=TAU)


def _smoothed_outline(n=2048, grow=0.9, blur=1.6):
    phi = np.arange(n) * TAU / n - math.pi
    r = outline_r(phi)
    k = max(1, int(round(grow / (R0 * TAU / n))))
    r = np.max(np.stack([np.roll(r, s) for s in range(-k, k + 1)]), axis=0)
    k = max(1, int(round(blur / (R0 * TAU / n))))
    w = np.hanning(2 * k + 3)[1:-1]
    r = sum(np.roll(r, s) * w[s + k] for s in range(-k, k + 1)) / w.sum()
    return phi, r


_SPH, _SR = _smoothed_outline()


def base_r(phi):
    return np.interp(phi, _SPH, _SR, period=TAU)


# rock units: massive groups of beds that stand forward of or behind each other, each with flat joint faces
ROCK_TOP = 11.2
UNITS = [24.6, 38.5, 56.0, 78.0, 101.0, 124.0, 153.0]      # depth of each unit's foot
UNIT_BACK = [-0.35, 0.75, 1.7, 2.3, 2.5, 1.9, 1.1]         # how far outside the rim outline its face stands on average


def _unit_outlines(seed=41, k=13):
    rng = np.random.default_rng(seed)
    base = (np.arange(k) + rng.uniform(-0.32, 0.32, k)) * TAU / k - math.pi + 0.1
    shared = rng.uniform(-1.0, 1.0, k) * 0.85
    out = []
    for u, back in enumerate(UNIT_BACK):
        ph = base + rng.uniform(-0.05, 0.05, k)
        own = rng.uniform(-1.0, 1.0, k) * (0.45 + 0.08 * u)
        out.append((ph, base_r(ph) + back + shared + own))
    return out


_UNITS = _unit_outlines()


def unit_r(u, phi):
    """Radius of rock unit u: flat faces between corners (straight chords)."""
    ph, rr = _UNITS[u]
    k = len(ph)
    p = np.mod(phi - ph[0], TAU)
    rel = np.mod(ph - ph[0], TAU)
    i = np.clip(np.searchsorted(rel, p, side="right") - 1, 0, k - 1)
    p1, p2 = rel[i], np.where(i + 1 < k, rel[(i + 1) % k], TAU)
    r1, r2 = rr[i], rr[(i + 1) % k]
    return r1 * r2 * np.sin(p2 - p1) / np.maximum(r1 * np.sin(p - p1) + r2 * np.sin(p2 - p), 1e-6)


def dip(phi):
    """The beds are not level: they fall about 2 degrees to the north-east, with a little waviness."""
    a = (phi + math.pi) * R0
    return 0.95 * np.cos(phi - 0.7) + 0.16 * gnoise(a / (LA / 11), 0 * a, 61, nx=11)


# ------------------------------------------------------------------ beds, joints, caves
def make_beds(seed=1890):
    rng = np.random.default_rng(seed)
    beds, z, off, u = [], ROCK_TOP, 0.0, 0
    while z < UNITS[-1]:
        k = (z - ROCK_TOP) / (DEPTH - ROCK_TOP)
        t = float(np.clip(rng.lognormal(math.log(0.80 + 1.75 * k ** 0.8), 0.52), 0.34, 4.0))
        marl = rng.random() < 0.13 and z > 14.5 and not (beds and beds[-1]["marl"])
        if marl:
            t = float(rng.uniform(0.14, 0.36))
        end = z + t
        if UNITS[u] - end < 0.5:                       # the unit's foot is a bed's foot
            end = UNITS[u]
        off = 0.55 * off + float(rng.normal(0.0, 0.105))
        beds.append({"top": z, "bot": end, "unit": u, "marl": marl, "hash": float(rng.random()),
                     "off": -float(rng.uniform(0.22, 0.6)) if marl else off})
        z = end
        if z >= UNITS[u] - 1e-6:
            u += 1
            if u >= len(UNITS):
                break
    return beds


BEDS = make_beds()


def arc(deg):
    return (math.radians(deg) + math.pi) % TAU * R0


def da_wrap(a, a0):
    """Signed distance along the arc, the short way round."""
    return np.mod(a - a0 + LA / 2, LA) - LA / 2


def blocky(a, z):
    """0..1: where the rock is broken into blocks (1) and where it stands in big plain faces (0)."""
    return smooth(-0.30, 0.42, gnoise(a / (LA / 10), z / 13.0, 401, nx=10))


def make_joints(seed=77):
    """Vertical joints of every bed that stand open: (position along the arc, lean). Close together where the rock is
    blocky, far apart in the plain faces; two in five run on from the bed above, so they line up into long cracks."""
    rng = np.random.default_rng(seed)
    out, prev = [], []
    for b in BEDS:
        t, zc = max(b["bot"] - b["top"], 0.5), 0.5 * (b["top"] + b["bot"])
        js = [((j + le * t + float(rng.normal(0, 0.03))) % LA, le) for j, le in prev if rng.random() < 0.45]
        x = float(rng.uniform(0.0, 3.0))
        while x < LA:
            k = float(blocky(np.array([x]), np.array([zc]))[0])
            if all(abs(float(da_wrap(x, j))) > 0.5 for j, _ in js):
                js.append((x, float(np.clip(rng.normal(0.0, 0.13), -0.35, 0.35))))
            x += float(np.clip(t, 0.5, 2.2)) * float(rng.uniform(0.6, 2.4)) * (1.9 + 4.2 * (1.0 - k))
        prev = sorted(js)
        out.append(prev)
    return out


JOINTS = make_joints()

# caves and widened joints: arc direction in degrees (0 east, 90 north, -90 under the hanging block), depth, half width,
# half height, how far in (m), lean of the arch
CAVES = [(148, 30.5, 1.5, 1.0, 4.5), (62, 36.8, 2.6, 1.35, 6.0), (-28, 44.0, 1.1, 1.7, 4.0), (100, 54.6, 3.6, 1.7, 8.0),
         (-150, 61.0, 1.7, 2.6, 5.5), (18, 76.2, 4.8, 2.7, 10.0), (-70, 88.5, 2.0, 1.5, 6.0), (128, 99.3, 2.6, 3.6, 8.0),
         (-118, 112.0, 1.4, 2.0, 5.0), (70, 122.0, 3.2, 2.0, 8.0), (-10, 134.5, 2.3, 4.2, 8.5), (170, 141.0, 3.4, 2.4, 7.0)]
SLOTS = [(118, 15.5, 31.0, 0.24, 2.4), (-172, 20.0, 47.0, 0.42, 3.0), (2, 40.0, 66.0, 0.30, 3.0), (-100, 30.0, 52.0, 0.22, 2.0),
         (155, 58.0, 84.0, 0.36, 3.2), (50, 84.0, 112.0, 0.55, 3.8), (-135, 86.0, 118.0, 0.34, 3.0), (-32, 108.0, 149.0, 0.60, 3.6)]


# what men had buried round the hole: directions in degrees, depths in metres. Lines that crossed the hole are cut twice,
# on opposite sides. The wall opens round the sewer and the vault; blender/td_hole_manmade.py builds the things themselves.
SEWER = {"dirs": (-129.0, 51.0), "axis": 4.25, "w": 0.90, "h": 1.35, "ring": 0.225, "far": 6.0}     # axis: depth of the egg's widest point
VAULT = {"dir": 106.0, "floor": 4.25, "w": 3.0, "spring": 1.15, "rise": 0.85, "ring": 0.225, "far": 3.4}
CUT_WALLS = {"dir": 14.0, "gap": 4.4, "top": 1.35, "floor": 3.75}
MAIN = {"dirs": (171.0, -9.0), "axis": 2.15, "r": 0.17}


def egg_half(dz, w, h):
    """Half width of an egg-shaped sewer dz metres above (+) or below (-) its widest point; 0 outside it."""
    dz = np.asarray(dz, dtype=np.float32)
    up = np.sqrt(np.clip((w / 2) ** 2 - np.clip(dz, 0, None) ** 2, 0, None))
    dn = (w / 2) * np.sqrt(np.clip(1.0 - (np.clip(-dz, 0, None) / (h - w / 2)) ** 2.2, 0, None))
    return np.where(dz >= 0, up, dn)


def feature_r(deg):
    """The radius at which the ground was broken back round the sewer, the vault and the cellar walls."""
    return float(base_r(np.array([math.radians(deg)]))[0]) + 1.45


def flush(a, zd, r):
    """The ground round what men built broke off with it: the face is drawn level with the brickwork's edge there."""
    todo = [(d, SEWER["axis"] + 0.2, SEWER["w"] / 2 + SEWER["ring"], SEWER["h"] / 2 + SEWER["ring"]) for d in SEWER["dirs"]]
    todo += [(VAULT["dir"], VAULT["floor"] - 1.0, VAULT["w"] / 2 + VAULT["ring"], 1.15)]
    todo += [(CUT_WALLS["dir"], 2.7, CUT_WALLS["gap"] / 2 + 0.3, 1.1)]
    for deg, zc, hw, hh in todo:
        lat = np.abs(da_wrap(a, arc(deg))) * r / R0
        d = np.hypot(np.clip(lat - hw, 0, None), np.clip(np.abs(zd - zc) - hh, 0, None))
        w = smooth(1.1, 0.12, d + 0.25 * gnoise(a / 0.7, zd / 0.6, 591))
        want = feature_r(deg) + 0.14 * gnoise(a / 1.1, zd / 0.9, 592) + 0.05 * facets(a / 0.35, zd / 0.35, 593)
        r = r * (1 - w) + want * w
    return r


def openings(phi, a, zd, r):
    """How far back (m) the wall is dug out for the sewer and the vault; zd is the real depth, r the wall's radius."""
    back = np.zeros_like(r)
    for d in SEWER["dirs"]:
        lat = np.abs(da_wrap(a, arc(d))) * r / R0
        g = SEWER["ring"] - 0.07                            # the edge of the cut lies inside the brick ring
        half = egg_half(SEWER["axis"] - zd, SEWER["w"] + 2 * g, SEWER["h"] + 2 * g)
        back = np.maximum(back, np.where(lat < half, SEWER["far"] + 0.4, 0.0))
    lat = np.abs(da_wrap(a, arc(VAULT["dir"]))) * r / R0
    g = VAULT["ring"] - 0.07
    up = VAULT["floor"] - zd
    hw = VAULT["w"] / 2 + g
    q = (VAULT["w"] ** 2 / 4 + VAULT["rise"] ** 2) / (2 * VAULT["rise"])                      # the arch is part of a circle
    top = VAULT["spring"] + VAULT["rise"] - q + np.sqrt(np.clip((q + g) ** 2 - lat ** 2, 0, None))
    top = np.where(lat > VAULT["w"] / 2, np.minimum(top, VAULT["spring"] - 0.02), top)
    back = np.maximum(back, np.where((lat < hw) & (up > -0.06) & (up < top), VAULT["far"] + 0.4, 0.0))
    return back


def rockhead(a):
    """Depth of the top of the limestone: uneven, with clay-filled clefts running down into it."""
    z = 12.9 + 1.0 * gnoise(a / (LA / 19), 0 * a, 71, nx=19) + 0.45 * gnoise(a / (LA / 71), 0 * a, 72, nx=71)
    rng = np.random.default_rng(73)
    for _ in range(12):
        a0, w, dp = rng.uniform(0, LA), rng.uniform(0.3, 1.5), rng.uniform(0.5, 2.6)
        x = da_wrap(a, a0) + 0.25 * gnoise(a / 0.9, 0 * a, 74)
        z = z + dp * smooth(w * 1.25, w * rng.uniform(0.1, 0.8), np.abs(x))                 # some steep-sided, some open bowls
    return z


def made_foot(a):
    """Where the made ground ends and the clay begins: old pits and trenches."""
    z = 5.4 + 0.9 * gnoise(a / (LA / 13), 0 * a, 81, nx=13) + 0.35 * gnoise(a / (LA / 47), 0 * a, 82, nx=47)
    rng = np.random.default_rng(83)
    for _ in range(9):                                      # cellars and pits dug down into the clay, square-cut
        a0, w, dp = rng.uniform(0, LA), rng.uniform(1.0, 3.0), rng.uniform(0.6, 2.0)
        z = z + dp * smooth(w + 0.25, w, np.abs(da_wrap(a, a0)))
    return z


# ------------------------------------------------------------------ a band of wall as a grid
def _rows(z0, z1, dz_soil, dz_rock):
    """The band's rows: (kind, nominal depth, bed, v). Kinds: s soil, i inside a bed, t and b its top and bottom edge,
    p the parting between two beds, l ledge rows between a parting and an edge at a unit's foot."""
    rows = []
    if z0 < ROCK_TOP:
        n = int(round((ROCK_TOP - z0) / dz_soil))
        rows += [("s", z0 + (ROCK_TOP - z0) * k / n, -1, 0.0) for k in range(n)]
    e = 0.018
    for i, b in enumerate(BEDS):
        if b["top"] < z0 - 1e-6 or b["top"] >= z1 - 1e-6:
            continue
        foot = i > 0 and BEDS[i - 1]["unit"] != b["unit"]
        rows.append(("p", b["top"], i, 0.0))
        if foot:
            rows += [("l", b["top"] + e * k / 6, i, k / 6.0) for k in range(1, 6)]
        t = b["bot"] - b["top"]
        n = max(2, int(round(t / dz_rock)))
        for k in range(n + 1):
            v = k / n
            kind = "t" if k == 0 else "b" if k == n else "i"
            rows.append((kind, b["top"] + (e if k == 0 else t - e if k == n else v * t), i, v))
        if i + 1 < len(BEDS) and BEDS[i + 1]["unit"] != b["unit"]:
            rows += [("u", b["bot"] - e * (1 - k / 5), i, k / 5.0) for k in range(1, 5)]
    return rows


def _nearest_joint(js, a):
    j = np.asarray(js + [js[0] + LA])
    i = np.searchsorted(j, a)
    lo, hi = j[np.clip(i - 1, 0, len(j) - 1)], j[np.clip(i, 0, len(j) - 1)]
    lo = np.where(i == 0, j[-2] - LA, lo)
    return a - lo, hi - a


def seep_masks(a, z, zrh):
    """Water, iron and black streaks: every seep starts on a bedding plane and runs down the wall, fading."""
    rng = np.random.default_rng(301)
    wet = np.zeros_like(a)
    iron, black, flow = wet.copy(), wet.copy(), wet.copy()
    wob = 0.35 * gnoise(z / 3.1, a / 9.0, 311) + 0.12 * gnoise(z / 0.8, a / 3.0, 312)
    rowz = z[:, :1]
    tops = [b["top"] for b in BEDS if b["marl"]] * 3 + [b["top"] for b in BEDS]
    for n in range(330):
        if n < 60:                                          # along the foot of the soils, above the rock
            a0, z0 = rng.uniform(0, LA), 12.4 + rng.uniform(-0.6, 0.9)
        else:
            a0, z0 = rng.uniform(0, LA), tops[rng.integers(len(tops))]
        k = z0 / DEPTH
        w, L = rng.uniform(0.12, 1.1) * (0.8 + 0.8 * k), rng.uniform(2.0, 9.0) * (1.0 + 1.6 * k)
        r0, r1 = np.searchsorted(rowz[:, 0], (z0 - 1.6, z0 + L + 1.6))
        if r1 - r0 < 2:
            continue
        s = slice(max(r0, 0), r1)
        d = np.abs(da_wrap(a[s] + wob[s], a0))
        run = np.clip((z[s] - z0) / L, 0.0, 1.0)
        m = np.exp(-(d / (w * (1.0 + 0.5 * run))) ** 2) * smooth(-0.12, 0.15, z[s] - z0) * (1.0 - run) ** 0.7
        kind = rng.random()
        wet[s] = np.maximum(wet[s], m * rng.uniform(0.5, 1.0))
        if kind < 0.36:
            iron[s] = np.maximum(iron[s], m * rng.uniform(0.35, 1.0))
        elif kind < 0.80:
            black[s] = np.maximum(black[s], m * rng.uniform(0.4, 1.0))
        elif z0 > 26 and w > 0.35:
            flow[s] = np.maximum(flow[s], np.clip(m * 1.5, 0, 1) * rng.uniform(0.6, 1.0))
    return wet, iron, black, flow


def blur_a(x, k):
    """Box blur along the arc (closed), k columns each side."""
    c = np.cumsum(np.concatenate([x[:, -k - 1:], x, x[:, :k]], axis=1).astype(np.float64), axis=1)
    return ((c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) / (2 * k + 1)).astype(np.float32)


def blur_r(x, k):
    """Box blur down the rows (ends held)."""
    p = np.concatenate([np.repeat(x[:1], k + 1, 0), x, np.repeat(x[-1:], k, 0)], axis=0)
    c = np.cumsum(p.astype(np.float64), axis=0)
    return ((c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)).astype(np.float32)


def gravel(a, z):
    """0..1: the river gravel, a bed in the clay that thickens and dies out, and a thin one on the rock."""
    gb = 0.0
    for zc, th, sd in ((9.2, 1.0, 561), (11.9, 0.5, 562)):
        mid = zc + 0.8 * gnoise(a / (LA / 9), 0 * a, sd, nx=9)
        half = th * (0.35 + 0.95 * np.clip(gnoise(a / (LA / 11), 0 * a, sd + 5, nx=11) + 0.35, 0, 1.2))
        gb = np.maximum(gb, smooth(half + 0.14, half - 0.10, np.abs(z - mid + 0.12 * gnoise(a / 0.6, z / 0.4, sd + 9))))
    return gb


def soil_r(phi, a, z, zrh):
    """The soil's face: undercut below the crust, slumped and rilled, a slope of debris down to the edge of the rock."""
    big = gnoise(a / (LA / 15), z / 14.0, 201, nx=15)
    back = 0.98 + (0.75 + 0.65 * big) * smooth(1.4, 3.4, z) - 0.55 * smooth(4.5, 11.0, z)
    clay = smooth(-0.6, 0.8, z - made_foot(a))
    # slumps: scoops with a sharp upper lip where a lens of ground slid out, running out at the bottom
    aw = a + 0.9 * gnoise(a / (LA / 50), z / 2.4, 207, nx=50) + 0.3 * gnoise(a / (LA / 150), z / 0.9, 208, nx=150)
    zw = z + 0.55 * gnoise(a / (LA / 60), z / 2.0, 209, nx=60) + 0.2 * gnoise(a / (LA / 190), z / 0.8, 210, nx=190)
    dx, dy, ids = cells(aw / (LA / 26), zw / 4.2, 211, nx=26, jitter=0.85)
    scoop = 0.0
    for k in range(9):
        cx, cy = ids[k]
        q = h32(cx, cy, 215)
        d2 = (dx[k] * 1.2) ** 2 + (dy[k] * np.where(dy[k] < 0, 2.1, 0.95)) ** 2
        lens = np.clip(1.0 - d2 * 3.4, 0.0, 1.0)
        scoop = np.maximum(scoop, np.where(q > 0.4, 1.05 * q * lens ** np.where(dy[k] < 0, 0.75, 1.5), 0.0))
    # rills: rain and seepage cut channels down the clay in places, deeper towards its foot
    warp = 0.9 * gnoise(a / (LA / 45), z / 3.0, 221, nx=45)
    where = smooth(-0.15, 0.45, gnoise(a / (LA / 17), z / 6.0, 222, nx=17))
    rl = np.abs(gnoise(a / (LA / 120) + warp, z / 6.0, 223, nx=120))
    rl2 = np.abs(gnoise(a / (LA / 330) + 1.8 * warp, z / 2.6, 225, nx=330))
    rill = (0.42 * (1 - np.clip(rl * 2.6, 0, 1)) ** 1.5 + 0.11 * (1 - np.clip(rl2 * 2.6, 0, 1))) * where * (0.15 + 0.85 * clay) * smooth(2.5, 9.0, z)
    lumps = 0.30 * facets(a / (LA / 125) + 0.3 * warp, z / 1.15, 229, nx=125, tilt=0.9) + 0.17 * facets(a / (LA / 290), z / 0.5, 231, nx=290, tilt=0.9)
    lumps = lumps + 0.07 * facets(a / (LA / 700), z / 0.21, 235, nx=700, tilt=0.9) + 0.34 * fbm(a / (LA / 62), z / 2.3, 241, 3, nx=62)
    # laid in layers: harder and softer clay, and gravel that drops out and leaves a notch
    lay = 0.10 * gnoise(a / (LA / 30), z / 0.33, 245, nx=30) + 0.07 * gnoise(a / (LA / 21), z / 0.15, 246, nx=21)
    notch = 0.42 * gravel(a, z) * (0.6 + 0.6 * gnoise(a / (LA / 40), z / 2.0, 247, nx=40))
    r = base_r(phi) + back + scoop + rill - lumps * (1.0 - 0.3 * clay) - lay * clay + notch
    edge = unit_r(0, phi) + 0.30 + 0.35 * fbm(a / (LA / 37), 0 * a, 251, 2, nx=37)
    slope = 0.95 + 0.4 * gnoise(a / (LA / 30), z / 6.0, 253, nx=30)
    apron = edge + np.clip(zrh - z, 0.0, None) * slope - 0.6 * lumps + 0.5 * rill
    k = 5.0                                                 # the nearer to the hole's middle of the two, with a soft join
    r = -np.log(np.exp(-k * np.clip(r - 26, -6, 9)) + np.exp(-k * np.clip(apron - 26, -6, 9))) / k + 26
    return np.maximum(r, outline_r(phi) + (TOP_BACK + 0.02) * smooth(2.6, 1.3, z) - 9.0 * smooth(1.6, 3.0, z))


def wall_band(z0, z1, ncol, dz_soil, dz_rock):
    """One band of the wall. Returns a dict of (rows, ncol) arrays: x, y, z and the masks."""
    rows = _rows(z0, z1, dz_soil, dz_rock)
    nr = len(rows)
    kind = np.array([r[0] for r in rows])
    zs = np.array([r[1] for r in rows], dtype=np.float32)[:, None]
    bed = np.array([r[2] for r in rows])
    vv = np.array([r[3] for r in rows], dtype=np.float32)[:, None]
    da = LA / ncol
    a_uni = (np.arange(ncol) * da).astype(np.float32)
    A = np.tile(a_uni, (nr, 1))
    offs = np.zeros((nr, ncol), dtype=np.float32)
    ta, tz, amid = offs.copy(), offs.copy(), offs.copy()
    jd = np.full((nr, ncol), 9.0, dtype=np.float32)          # distance to the nearest joint
    centre = np.zeros((nr, ncol), dtype=bool)
    jdeep = offs.copy()
    hsh = offs.copy()
    rng = np.random.default_rng(int(z0 * 10) + 5)
    for bi in sorted(set(bed[bed >= 0].tolist())):
        b = BEDS[bi]
        t = b["bot"] - b["top"]
        rr = np.random.default_rng(9000 + bi)
        line, blk, cen, deep = a_uni.copy(), np.zeros(ncol, dtype=np.int64), np.zeros(ncol, bool), np.zeros(ncol, np.float32)
        last, nb, js, leans = -9, 0, [], []
        for j, le in JOINTS[bi]:
            h, dp = rr.uniform(0.012, 0.045), (rr.uniform(0.08, 0.45) if rr.random() < 0.4 else rr.uniform(0.0, 0.04)) * min(1.0, 0.4 + t)
            i = int(round(j / da))
            if i - last < 4 or i < 2 or i > ncol - 3:
                continue
            line[i - 1], line[i], line[i + 1] = j - h, j, j + h
            nb += 1
            blk[i + 1:] = nb
            cen[i], deep[i] = True, dp
            js.append(j)
            leans.append((i, le))
            last = i
        blk[blk == nb] = 0 if nb else 0                     # the block that closes the ring
        n = max(nb, 1)
        o = rr.normal(0.0, 0.12, n)
        mid = np.array([line[blk == q].mean() if (blk == q).any() else 0.0 for q in range(n)])
        fell = gnoise(mid / (LA / 21), np.full(n, 0.5 * (b["top"] + b["bot"])) / 5.5, 407, nx=21)       # whole patches of wall fell out
        lost = rr.random(n) < 0.03 + 0.85 * smooth(0.24, 0.42, fell)
        o[lost] = -rr.uniform(0.3, 1.0, lost.sum()) * min(1.0, 0.45 + 0.5 * t)
        proud = rr.random(n) < 0.05
        o[proud] = rr.uniform(0.15, 0.38, proud.sum())
        ga, gz = rr.normal(0.0, 0.055, n), rr.normal(0.0, 0.075, n)
        sel = bed == bi
        lines = np.tile(line, (int(sel.sum()), 1))
        va = (vv[sel][:, 0] - 0.5) * t
        for q, (i, le) in enumerate(leans):                 # joints lean and wander: their columns shift row by row
            gap = min([abs(i - i2) for i2, _ in leans if i2 != i] or [12])
            K = max(1, min(7, gap // 2 - 1))
            sh = np.clip(le * va + 0.05 * gnoise(va / 0.7 + 7.3 * q, np.full(len(va), bi * 1.7), 409), -0.33 * da * K, 0.33 * da * K)
            for w in range(-K - 1, K + 2):
                if 0 < i + w < ncol - 1:
                    lines[:, i + w] += sh * (1.0 if abs(w) <= 1 else max(0.0, 1.0 - (abs(w) - 1) / (K + 0.5)))
        A[sel] = lines
        offs[sel] = o[blk]
        ta[sel], tz[sel] = ga[blk], gz[blk]
        hsh[sel] = np.mod(b["hash"] + 0.13 * rr.random(n)[blk], 1.0)
        centre[sel] = cen
        jdeep[sel] = deep
        if js:
            dl, dr = _nearest_joint(js, line)
            jd[sel] = np.minimum(dl, dr)
            amid[sel] = 0.5 * (dr - dl)
    del rng
    phi = A / R0 - math.pi
    ramp = smooth(7.5, 13.5, zs)
    tb = np.array([BEDS[i]["bot"] - BEDS[i]["top"] if i >= 0 else 1.0 for i in bed], dtype=np.float32)[:, None]
    boff = np.array([BEDS[i]["off"] if i >= 0 else 0.0 for i in bed], dtype=np.float32)[:, None]
    unit = np.array([BEDS[i]["unit"] if i >= 0 else 0 for i in bed])
    zn = zs + 0 * A                                          # nominal depth: the noise follows the beds
    # ---- rock
    block = 0.12 + 1.15 * blocky(A, zn)
    D = boff * (0.25 + 0.85 * block) + offs * block + (ta * amid + tz * (vv - 0.5) * tb) * (0.35 + 0.75 * block)
    big = planes(A / (LA / 31) + 0.30 * gnoise(A / (LA / 40), zn / 3.0, 405, nx=40), zn / 4.6, 403, nx=31, tilt=0.80)
    D = D + 0.95 * big                                      # broken faces metres across, running through the beds
    hack = smooth(-0.15, 0.40, gnoise(A / (LA / 34), zn / 3.6, 463, nx=34))                    # freshly broken here, a plain old joint face there
    D = D + (0.10 + 0.21 * hack) * planes(A / (LA / 90), zn / 1.4, 411, nx=90, tilt=0.9)
    D = D + (0.030 + 0.105 * hack) * planes(A / (LA / 260), zn / 0.52, 421, nx=260, tilt=1.0)
    if da < 0.15:
        D = D + (0.010 + 0.038 * hack) * facets(A / (LA / 640), zn / 0.24, 431, nx=640, tilt=0.9)
    D = D + 0.40 * fbm(A / (LA / 18), zn / 8.0, 441, 2, nx=18)
    ed = np.where(kind[:, None] == "i", np.minimum(vv, 1 - vv) * tb, 0.0)                     # distance to the bed's edges
    wild = smooth(-0.1, 0.45, gnoise(A / (LA / 52), zn / 2.1, 449, nx=52))                     # long clean edges, then a chewed stretch
    cn = np.clip(0.55 * facets(A / (LA / 210), zn / 0.8, 451, nx=210, tilt=1.3) + 0.25, 0.0, 1.0) * (0.12 + 0.88 * wild)
    cb = np.clip(gnoise(A / (LA / 90), zn / 1.3, 453, nx=90) - 0.12, 0.0, 1.0)                # corners knocked off
    D = D - (0.01 + 0.17 * cn) * np.exp(-jd / (0.05 + 0.10 * cn)) - (0.01 + 0.15 * cn) * np.exp(-ed / (0.05 + 0.09 * cn)) * (bed >= 0)[:, None]
    D = D - 0.75 * cb * np.exp(-(ed + 0.7 * np.minimum(jd, 1.2)) / 0.34) * (bed >= 0)[:, None]
    # joints: the middle column runs back into the crack
    left, right = np.roll(D, 1, 1), np.roll(D, -1, 1)
    open_j = 0.5 + 0.9 * smooth(-0.2, 0.5, gnoise(A / (LA / 14), zn / 9.0, 461, nx=14))
    D = np.where(centre, np.minimum(left, right) - jdeep * open_j, D)
    R = np.zeros_like(D)
    for u in sorted(set(unit.tolist())):
        sel = unit == u
        R[sel] = unit_r(u, phi[sel])
    R = R - D
    zoff = np.zeros_like(R)
    wave = {}
    for bi in sorted(set(bed[bed >= 0].tolist())):
        for q in (bi, bi + 1):
            if q not in wave and q < len(BEDS):
                th = min(BEDS[q]["bot"] - BEDS[q]["top"], BEDS[q - 1]["bot"] - BEDS[q - 1]["top"]) if q else 0.3
                wave[q] = lambda a, q=q, th=th: 0.30 * min(th, 1.2) * fbm(a / (LA / 27), 0 * a + q * 3.7, 475, 3, nx=27)
    zoff[kind == "t"] = (0.12 * cn + 0.02 * gnoise(A / (LA / 120), zn, 471, nx=120))[kind == "t"]
    zoff[kind == "b"] = -(0.09 * cn)[kind == "b"]
    lim = 0.3 * tb
    zoff = np.clip(zoff, -lim, lim)
    drift = np.zeros_like(R)
    for r in range(nr):
        if bed[r] >= 0:
            lo = wave[bed[r]](A[r])
            hi = wave[bed[r] + 1](A[r]) if bed[r] + 1 in wave else 0.0 * lo
            v = 0.0 if kind[r] in "pl" else 1.0 if kind[r] == "u" else float(vv[r, 0])
            drift[r] = lo * (1 - v) + hi * v
    zoff = zoff + drift
    # partings: the crack between two beds, behind both faces
    tight = smooth(-0.10, 0.22, gnoise(A / (LA / 25), zn * 3.1, 481, nx=25) + 0.34 * (block - 0.62))       # 0 where two beds are one
    g = tight * (0.03 + 0.26 * np.clip(gnoise(A / (LA / 44), zn / 1.3, 483, nx=44) + 0.10, 0, 1))
    pr = np.nonzero(kind == "p")[0]
    for r in pr:
        below = next(k for k in range(r + 1, nr) if kind[k] == "t")
        above = next((k for k in range(r - 1, -1, -1) if kind[k] in "bs"), None)
        if above is not None and unit[above] == unit[below]:          # where the parting is tight the two faces are one
            f = 0.95 * (1.0 - tight[r])
            mean = 0.5 * (R[above] + R[below])
            for q, k0 in ((above, -1), (below, 1)):
                shift = (mean - R[q]) * f
                k = q
                while 0 <= k < nr and bed[k] == bed[q]:                # carried into the bed, dying out half way
                    R[k] = R[k] + shift * max(0.0, 1.0 - abs(float(vv[k, 0] - vv[q, 0])) * 1.6)
                    k += k0
        R[r] = (np.maximum(R[below], R[above]) if above is not None else R[below]) + g[r]
    # ledges and undersides where one unit stands forward of the next
    bump = 0.10 * facets(A / (LA / 150), zn * 40.0, 491, nx=150) + 0.05 * gnoise(A / (LA / 300), zn * 90.0, 492, nx=300)
    for r in np.nonzero(kind == "l")[0]:
        p = max(k for k in pr if k < r)
        below = next(k for k in range(r + 1, nr) if kind[k] == "t")
        f = vv[r, 0]
        R[r] = R[p] * (1 - f) + R[below] * f
        wide = np.clip((R[p] - R[below]) / 1.2, 0, 1)
        zoff[r] = zoff[below] * f - wide * bump[r] * 4 * f * (1 - f) - 0.16 * wide * (1 - f)
    for r in np.nonzero(kind == "u")[0]:
        above = max(k for k in range(r) if kind[k] == "b")
        nxt = next((k for k in range(r + 1, nr) if kind[k] == "p"), None)
        f = vv[r, 0]
        far = R[nxt] if nxt is not None else R[above] + g[r]
        R[r] = R[above] * (1 - f) + far * f
        zoff[r] = zoff[above] * (1 - f) - np.clip((far - R[above]) / 1.2, 0, 1) * np.abs(bump[r]) * 2.5 * f * (1 - f)
    # ---- soil over it
    zrh = rockhead(A)
    m = smooth(-0.10, 0.12, zn - zrh + 0.10 * gnoise(A / (LA / 230), zn / 0.5, 501, nx=230))
    if z0 < 18.0:
        Rs = soil_r(phi, A, zn, zrh)
        if z0 < 3.0:
            Rs = flush(A, zn + dip(phi) * ramp, Rs)
        Rs = 0.5 * Rs + 0.5 * blur_r(blur_a(Rs, 1), 1)      # no stair-steps where a lip crosses the grid
        R = Rs * (1 - m) + R * m
    zoff = zoff * m
    # ---- caves and widened joints
    hole = np.zeros_like(R)
    for deg, zc, hw, hh, far in CAVES:
        wx = da_wrap(A, arc(deg)) / hw
        wz = (zn - zc) / np.where(zn > zc, hh * 0.72, hh * 1.15)                              # an arch over a flatter floor
        n = 0.42 * gnoise(A / 1.9, zn / 1.3, 511 + int(zc)) + 0.10 * gnoise(A / 0.7, zn / 0.6, 512 + int(zc))
        q = np.sqrt(np.abs(wx) ** 2.4 + np.abs(wz) ** 2.4) ** (1 / 1.2) + n
        hole = np.maximum(hole, far * (1.0 - np.clip(q, 0, 1) ** 5) * smooth(1.0, 0.86, q))
    for deg, za, zb, hw, far in SLOTS:
        c = arc(deg) + 0.55 * gnoise(zn / 4.3, 0 * zn, 541 + int(deg)) + 0.10 * gnoise(zn / 0.7, 0 * zn, 542)
        wd = hw * (0.30 + 0.9 * smooth(za, za + 5, zn) * smooth(zb, zb - 6, zn) + 0.75 * gnoise(zn / 2.6, 0 * zn, 543 + int(deg)))
        q = np.abs(da_wrap(A, c)) / np.maximum(wd, 0.05)
        hole = np.maximum(hole, far * np.exp(-q ** 3) * smooth(za - 0.5, za + 1.5, zn) * smooth(zb + 0.5, zb - 2.5, zn))
    hole = hole * m
    if z0 < 3.0:
        hole = np.maximum(hole, openings(phi, A, zn + dip(phi) * ramp + zoff, R))
    wet, iron, black, flow = seep_masks(A, zn, zrh)
    if z0 < 3.0:                                            # the sewer's trickle and the burst main's
        for d, zt, w_, len_ in ((SEWER["dirs"][0], 5.1, 0.30, 12.0), (SEWER["dirs"][1], 5.1, 0.16, 8.0), (MAIN["dirs"][0], 2.4, 0.45, 13.0),
                                (MAIN["dirs"][1], 2.4, 0.22, 9.0)):
            q = np.abs(da_wrap(A + 0.25 * gnoise(zn / 1.9, 0 * zn + d, 587), arc(d))) / (w_ * (1 + 0.12 * np.clip(zn - zt, 0, 9)))
            run = np.exp(-q ** 2) * smooth(zt - 0.1, zt + 0.25, zn) * smooth(zt + len_, zt + 0.6 * len_, zn)
            wet = np.maximum(wet, run)
            iron = np.maximum(iron, 0.55 * run * (d in MAIN["dirs"]))
    # flowstone: smooth curtains over the broken face
    fl = np.clip(flow * 1.3, 0, 1) * m
    if fl.max() > 0:
        soft = blur_r(blur_a(R, max(2, int(0.7 / da))), 5)
        drape = 0.10 * np.abs(gnoise(A / 0.33, zn / 6.0, 551)) + 0.05 * gnoise(A / 0.12, zn / 3.0, 552)
        R = R * (1 - 0.8 * fl) + (soft - 0.10 - drape) * 0.8 * fl
    face = R
    R = R + hole
    # ---- masks
    k1, k2 = max(1, int(round(0.45 / da))), max(2, int(round(1.5 / da)))
    cav = 0.6 * (blur_r(blur_a(R, k1), 3) - R) / 0.10 + 0.4 * (blur_r(blur_a(R, k2), 9) - R) / 0.35
    cav = np.clip(0.55 + 0.45 * cav, 0.0, 1.0)
    cav = cav * (1.0 - 0.75 * np.clip(hole / 1.5, 0, 1))
    cav = np.where(np.isin(kind, ("p", "l", "u"))[:, None] & (m > 0.5), np.minimum(cav, 0.35 + 0.4 * np.clip((R - np.roll(R, -1, 0)) / 1.0, 0, 1)), cav)
    mf = made_foot(A)
    gb = gravel(A, zn)
    L = 1.0 + smooth(-0.12, 0.12, zn - mf + 0.10 * gnoise(A / 0.5, zn / 0.35, 571))
    L = np.where(L > 1.5, np.maximum(L, 2.0 + gb), L)
    L = L * (1 - m) + 4.0 * m
    marl = np.array([1.0 if i >= 0 and BEDS[i]["marl"] else 0.0 for i in bed], dtype=np.float32)[:, None] * m
    if z0 < 18.0:
        wet = np.maximum(wet, (1 - m) * smooth(3.2, 0.2, zrh - zn) * (0.35 + 0.65 * smooth(-0.1, 0.4, gnoise(A / 3.0, zn / 6.0, 581))))
    wet = np.clip(wet + 0.35 * smooth(30.0, 140.0, zn) * smooth(-0.15, 0.5, gnoise(A / 5.0, zn / 9.0, 583)), 0, 1)
    Z = -(zn + dip(phi) * ramp + zoff)
    x, y = HOLE_CX + R * np.cos(phi), HOLE_CY + R * np.sin(phi)
    return {"x": x, "y": y, "z": Z, "a": A, "zn": zn, "R": R, "face": face, "hole": hole, "cav": cav, "wet": wet, "iron": iron * m,
            "black": black * m, "flow": fl, "phi": phi, "L": L, "hash": hsh, "marl": marl, "kind": kind, "bed": bed}


# depth range, columns, spacing down the soil, spacing down the rock. The bands meet on partings between beds.
def _parting(z):
    return min((b["top"] for b in BEDS), key=lambda t: abs(t - z))


BANDS = [(TOP_Z, _parting(17.5), 2048, 0.095, 0.115), (_parting(17.5), _parting(46.0), 1280, 0.1, 0.19),
         (_parting(46.0), _parting(96.0), 1024, 0.1, 0.27), (_parting(96.0), 152.5, 1024, 0.1, 0.32)]
SECTORS = 8


def write_probe_json(path, bands, n=600, seed=9):
    """Where level rays from the hole's middle meet the wall, for the collision check in unreal/Python/td_ue_hole.py
    (Unreal cm: origin, direction, distance)."""
    rng = np.random.default_rng(seed)
    rays = []
    while len(rays) < n:
        b = bands[rng.integers(len(bands))]
        nr, nc = b["R"].shape
        c, z = rng.integers(nc), None
        zc, rc, pc = b["z"][:, c], b["R"][:, c], b["phi"][:, c]
        z = float(zc[rng.integers(3, nr - 3)]) - 0.03
        hit = np.nonzero((zc[:-1] - z) * (zc[1:] - z) <= 0)[0]
        if not len(hit):
            continue
        f = (zc[hit] - z) / np.where(np.abs(zc[hit] - zc[hit + 1]) < 1e-9, 1e-9, zc[hit] - zc[hit + 1])
        rr = rc[hit] + (rc[hit + 1] - rc[hit]) * f
        k = int(np.argmin(rr))
        if b["hole"][hit[k], c] > 0.02:
            continue
        ph = float(pc[hit[k]] + (pc[hit[k] + 1] - pc[hit[k]]) * f[k])
        rays.append([[HOLE_CX * 100, -HOLE_CY * 100, z * 100], [math.cos(ph), -math.sin(ph), 0.0], float(rr[k]) * 100])
    with open(path, "w") as f:
        json.dump({"note": "level rays from the hole's middle and where they meet the wall; made by blender/td_hole_shape.py", "rays": rays}, f)


if __name__ == "__main__":
    print(write_floor_json(os.path.join(HERE, "out", "TD_Hole_Floor.json")))
