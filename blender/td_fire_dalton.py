# ==========================================================================
#  THE DROP  -  Layer 2, Dalton Street: Bus 41 on its side and the crossing's signal, built like the fire engine and aged and
#  baked with it (Blender 5.3). They take the places of the first, plain ones under their own names, with the same origins,
#  sizes and axes (blender/td_l2_dalton.py: nose to +X, wheels on z = 0), so the layout keeps placing them right:
#    SM_L2_Bus       an 11.6 m single-decker of the Graybridge buses: maroon and cream, a white roof with its fleet number, a
#                    roller blind that still says 41 Dalton Street, the windscreen crazed, the whole underside. It lies on its nearside in the level,
#                    so it bakes lying down: the dust is on what faces up there and the scrapes are where it slid.
#    SM_L2_Signal    a Pelican crossing's signal, two heads on one pole with their white-edged boards, the WAIT box and its button.
#                    The lenses keep their own slots (M_L2_SigRed, _SigAmber, _SigGreen): World/TDBlinker flashes the amber.
#    SM_L2_ShopSign  Mr. Okafor's board, over the right-hand sign of the city's front SM_Front_Corner_B, and the street's name plate above it; in
#                    the shop's own frame (origin at the middle of its front, on the pavement).
#    SM_L2_NewsBoard the newsagent's pavement board, on its back: last week's headline.
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- dalton        bakes and exports them (sets Bus41, BusUnder, Signal, ShopSign)
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, arc, circle, clip, front, move, rear, rrect, side, turn  # noqa: E402

SURF = {       # colour (linear), roughness, metallic, kind, film, dust, edge
    "BusMaroon": ((0.150, 0.010, 0.016), 0.30, 0.0, "paint", 0.55, 0.85, 0.5),
    "BusCream": ((0.600, 0.520, 0.360), 0.34, 0.0, "paint", 0.60, 0.85, 0.5),
    "BusRoof": ((0.640, 0.640, 0.610), 0.44, 0.0, "scuffed", 0.95, 0.60, 0.8),
    "MaroonFilm": ((0.150, 0.010, 0.016), 0.30, 0.0, "paint", 0.55, 0.85, 0.0),          # edge wear 0: thin panels and bands would count
    "CreamFilm": ((0.600, 0.520, 0.360), 0.34, 0.0, "paint", 0.60, 0.85, 0.0),           # as edges all over
    "Scrape": ((0.40, 0.40, 0.40), 0.42, 0.85, "metal", 0.45, 0.35, 0.0),
    "Primer": ((0.180, 0.150, 0.120), 0.75, 0.0, "flat", 0.60, 0.30, 0.0),
    "BusGlass": ((0.010, 0.013, 0.014), 0.06, 0.0, "glass", 0.45, 0.80, 0.0),
    "BusGasket": ((0.014, 0.014, 0.015), 0.55, 0.0, "rubber", 0.50, 0.70, 0.0),
    "BusGrey": ((0.090, 0.092, 0.095), 0.50, 0.0, "plastic", 0.65, 0.70, 0.7),
    "Craze": ((0.62, 0.66, 0.66), 0.30, 0.0, "flat", 0.05, 0.10, 0.0),
    "Blind": ((0.012, 0.012, 0.012), 0.55, 0.0, "flat", 0.10, 0.05, 0.0),
    "BlindInk": ((0.70, 0.66, 0.40), 0.60, 0.0, "flat", 0.10, 0.05, 0.0),
    "Digits": ((0.014, 0.014, 0.015), 0.40, 0.0, "film", 0.35, 0.55, 0.0),
    "PlateWhite": ((0.70, 0.70, 0.66), 0.34, 0.0, "flat", 0.60, 0.40, 0.0),
    "PlateYellow": ((0.72, 0.52, 0.02), 0.34, 0.0, "flat", 0.60, 0.40, 0.0),
    "LampClear": ((0.42, 0.44, 0.45), 0.10, 0.6, "glass", 0.35, 0.50, 0.0),
    "LampRedOff": ((0.150, 0.006, 0.005), 0.16, 0.0, "glass", 0.35, 0.50, 0.0),
    "LampAmberOff": ((0.300, 0.075, 0.006), 0.16, 0.0, "glass", 0.35, 0.50, 0.0),
    "Bellows": ((0.017, 0.017, 0.017), 0.74, 0.0, "rubber", 1.0, 0.5, 0.2),
    "TankGrey": ((0.110, 0.110, 0.112), 0.50, 0.0, "blackworn", 1.0, 0.5, 0.8),
    "PipeSteel": ((0.30, 0.29, 0.27), 0.45, 1.0, "metal", 1.0, 0.4, 0.4),
    "FloorRust": ((0.060, 0.042, 0.032), 0.82, 0.0, "plastic", 1.0, 0.4, 0.4),
    "SigBlack": ((0.017, 0.017, 0.018), 0.44, 0.0, "plastic", 0.55, 0.75, 0.6),
    "SigWhite": ((0.66, 0.66, 0.62), 0.36, 0.0, "film", 0.55, 0.55, 0.5),
    "SigYellow": ((0.62, 0.42, 0.02), 0.40, 0.0, "blackworn", 0.45, 0.60, 0.8),
    "SigGalv": ((0.40, 0.41, 0.42), 0.48, 1.0, "galv", 0.75, 0.50, 0.3),
    "WaitLens": ((0.10, 0.045, 0.012), 0.25, 0.0, "glass", 0.30, 0.45, 0.0),
    "BoardGreen": ((0.012, 0.050, 0.030), 0.42, 0.0, "paint", 0.70, 0.60, 0.8),
    "SignCream": ((0.640, 0.560, 0.380), 0.44, 0.0, "film", 0.45, 0.40, 0.0),
    "SignGold": ((0.500, 0.300, 0.060), 0.38, 0.0, "film", 0.45, 0.40, 0.0),
    "SignShade": ((0.004, 0.012, 0.009), 0.50, 0.0, "film", 0.45, 0.40, 0.0),
    "OldWood": ((0.170, 0.115, 0.070), 0.86, 0.0, "wood", 0.80, 0.40, 0.0),
    "OldPaint": ((0.360, 0.080, 0.050), 0.60, 0.0, "film", 0.60, 0.40, 0.0),
    "PlateEnamel": ((0.680, 0.680, 0.650), 0.24, 0.0, "blackworn", 0.65, 0.45, 0.8),
    "BoardFrame": ((0.380, 0.385, 0.390), 0.40, 1.0, "metal", 0.60, 0.60, 0.6),
    "Newsprint": ((0.560, 0.545, 0.490), 0.62, 0.0, "flat", 0.55, 0.30, 0.0),
}
BUS, UNDER, SIG, SHOP = "Bus41", "BusUnder", "Signal", "ShopSign"
LN, WD, HT = 11.6, 2.55, 3.0
WX = (3.10, -2.90)                 # the axles, where the first bus had them
WR = 0.48
RF, RR, BOW = 0.30, 0.17, 0.055     # corner radii in plan, the face's bow


# ------------------------------------------------------------------ the bus: one skin, everything else laid on it
def lerp_table(t, z):
    if z <= t[0][0]:
        return t[0][1]
    for (a, p), (b, q) in zip(t, t[1:]):
        if z <= b:
            k = (z - a) / (b - a)
            return p + (q - p) * k
    return t[-1][1]


Z1, ZE, RE = 2.62, 0.31, 0.30       # the roof's edge: where it starts, how high and how wide it is
CROWN = 0.07


def dome(z):
    """How far in the skin is at height z over the roof's edge."""
    if z <= Z1:
        return 0.0
    if z <= Z1 + ZE:
        return RE * (1.0 - math.cos(math.asin(min(1.0, (z - Z1) / ZE))))
    k = min(1.0, (z - Z1 - ZE) / CROWN)
    return RE + 0.93 * (1.0 - math.sqrt(max(0.0, 1.0 - k)))


def half(z):
    return WD / 2 - lerp_table([(0.3, 0.012), (0.55, 0.0), (1.05, 0.0), (2.30, 0.020), (2.62, 0.045)], z) - dome(z)


def nose(z):
    return LN / 2 - lerp_table([(0.3, 0.02), (0.6, 0.0), (1.05, 0.0), (1.7, 0.035), (2.30, 0.115), (2.62, 0.175)], z) - dome(z) * 1.15


def tail(z):
    return -LN / 2 + lerp_table([(0.3, 0.02), (0.6, 0.0), (1.20, 0.0), (2.30, 0.060), (2.62, 0.095)], z) + dome(z)


def end_pt(front_, s, z, off=0.0):
    """A point on the nose or the tail: s runs from the middle to the offside (-Y) or the nearside (+Y), round the corner."""
    w = half(z)
    r = max(0.02, (RF if front_ else RR) - dome(z) * 0.35)
    r = min(r, w - 0.05)
    s0 = w - r
    xe = nose(z) if front_ else tail(z)
    d = 1.0 if front_ else -1.0
    bow = BOW if front_ else BOW * 0.4
    a = abs(s)
    sg = 1.0 if s >= 0 else -1.0
    if a <= s0:
        x = xe - d * bow * (a / s0) ** 2
        n = Vector((d, sg * 2.0 * bow * a / (s0 * s0), 0.0)).normalized()
        p = Vector((x, s, z))
    else:
        t = min((a - s0) / r, PI / 2)
        c = Vector((xe - d * (bow + r), sg * s0, z))
        n = Vector((d * math.cos(t), sg * math.sin(t), 0.0))
        p = c + n * r
        over = a - s0 - r * PI / 2
        if over > 0:
            p.x -= d * over
    return p + n * off


def end_len(front_, z):
    """How far along s the corner ends at height z."""
    w = half(z)
    r = min(max(0.02, (RF if front_ else RR) - dome(z) * 0.35), w - 0.05)
    return (w - r) + r * PI / 2


def side_pt(s, x, z, off=0.0):
    return Vector((x, s * (half(z) + off), z))


DENTS = [(-3.9, 0.55, 0.60, 0.060), (-1.1, -0.72, 0.85, 0.045), (1.7, 0.75, 0.50, 0.070), (3.6, -0.20, 0.95, 0.035), (0.6, 0.15, 0.40, 0.022), (-2.3, 0.92, 0.45, 0.050), (4.6, 0.80, 0.40, 0.045)]


def dent(x, y):
    """How far the roof is stove in at (x, y): it met the kerb, a wall and its own weight on the way down."""
    d = 0.0
    for cx, cy, r, h in DENTS:
        q = ((x - cx) / r) ** 2 + ((y - cy) / (r * 0.6)) ** 2
        if q < 4.0:
            k = max(0.0, 1.0 - q / 4.0)
            d += h * k * k * (1.0 + 0.35 * math.sin(7.0 * x + 5.0 * y + cx))
    return d


def roof_z(x, y):
    """The roof's height under (x, y): the crown between the edges, dents and all."""
    y = abs(y)
    lo, hi = Z1, HT - 1e-6
    for _ in range(24):
        m = (lo + hi) / 2
        w = half(m)
        if y < w and tail(m) < x < nose(m):
            lo = m
        else:
            hi = m
    return lo


def ring(z, nx=46):
    """The skin's outline at height z, counter-clockwise from above: offside, nose, nearside, tail."""
    a, b = end_len(True, z), end_len(False, z)
    nf, nr = 22, 16
    f = [end_pt(True, -a + 2 * a * i / nf, z) for i in range(nf + 1)]
    r = [end_pt(False, a2, z) for a2 in [b - 2 * b * i / nr for i in range(nr + 1)]]
    out = [Vector((r[-1].x + (f[0].x - r[-1].x) * i / nx, r[-1].y + (f[0].y - r[-1].y) * i / nx, z)) for i in range(1, nx)]
    out += f
    out += [Vector((f[-1].x + (r[0].x - f[-1].x) * i / nx, f[-1].y + (r[0].y - f[-1].y) * i / nx, z)) for i in range(1, nx)]
    out += r
    return out


def patch(K, mat, pt, u0, u1, z0, z1, off, r=0.05, nu=1, nz=1, t=0.006, wall=None, slant=0.0):
    """A pane or a panel laid on the skin: a rectangle in (u, z) with rounded corners, off proud of it, t thick at its edge.
    pt(u, z, off) gives the skin. slant leans the upright edges (u per metre of z)."""
    steps = 4
    r = min(r, (z1 - z0) / 2.01, abs(u1 - u0) / 2.01)
    rows = []
    for i in range(steps + 1):
        a = PI / 2 * i / steps
        rows.append((z0 + r * (1 - math.cos(a)), r * (1 - math.sin(a))))
    for i in range(1, nz):
        rows.append((z0 + r + (z1 - z0 - 2 * r) * i / nz, 0.0))
    rows += [(z1 - (z - z0), c) for z, c in rows[:steps + 1][::-1]]
    vs, n = [], nu + 1
    for lift in (off, off - t):
        for z, c in rows:
            sh = slant * (z - z0)
            for k in range(n):
                vs.append(pt(u0 + c + sh + (u1 - u0 - 2 * c) * k / nu, z, lift))
    m = len(rows)
    fs, ms = [], []
    for j in range(m - 1):
        for k in range(nu):
            fs.append((j * n + k, j * n + k + 1, (j + 1) * n + k + 1, (j + 1) * n + k))
            ms.append(mat)
    q = m * n
    edge = [k for k in range(n)] + [j * n + nu for j in range(1, m)] + [(m - 1) * n + k for k in range(nu - 1, -1, -1)] + [j * n for j in range(m - 2, 0, -1)]
    for i in range(len(edge)):
        a, b = edge[i], edge[(i + 1) % len(edge)]
        fs.append((q + a, q + b, b, a))
        ms.append(wall or mat)
    # which way round the skin runs decides which way the faces look
    c0 = pt((u0 + u1) / 2, (z0 + z1) / 2, off)
    out = pt((u0 + u1) / 2, (z0 + z1) / 2, off + 0.01) - c0
    k0 = (m // 2) * n + nu // 2
    e1, e2 = Vector(vs[k0 + 1]) - Vector(vs[k0]), Vector(vs[k0 + n]) - Vector(vs[k0])
    if e1.cross(e2).dot(out) < 0:
        fs = [f[::-1] for f in fs]
    K.add(vs, fs, ms)


def frame_on(pt, u, z, off=0.0):
    """A local frame on the skin: z outwards, y up the skin, x along it the way lettering reads."""
    p = pt(u, z, off)
    n = (pt(u, z, off + 0.01) - p).normalized()
    up = (pt(u, z + 0.02, off) - pt(u, z - 0.02, off)).normalized()
    x = up.cross(n).normalized()
    up = n.cross(x).normalized()
    M = Matrix((x, up, n)).transposed().to_4x4()
    M.translation = p
    return M


def craze(K, pt, u, z, R, n=15, seed=3, off=0.0045):
    """Laminated glass that something hit: a white bruise, rays that fork, rings between them."""
    r = random.Random(seed)
    rays = []
    for i in range(n):
        a = TAU * i / n + r.uniform(-0.13, 0.13)
        L_, pts, w = R * r.uniform(0.45, 1.0), [], r.uniform(-0.3, 0.3)
        for k in range(9):
            d = L_ * k / 8
            b = a + w * d + r.uniform(-0.03, 0.03)
            pts.append((u + d * math.cos(b), z + d * math.sin(b)))
        rays.append((a, L_, pts))
    def line(pts, w0, w1):
        vs = []
        for i, p in enumerate(pts):
            a = Vector(pts[max(0, i - 1)])
            b = Vector(pts[min(len(pts) - 1, i + 1)])
            d = (b - a).normalized()
            h = (w0 + (w1 - w0) * i / (len(pts) - 1)) / 2
            for s in (-1, 1):
                vs.append(pt(p[0] - d.y * h * s, p[1] + d.x * h * s, off))
        fs = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)]
        o = pt(u, z, off + 0.01) - pt(u, z, off)
        q = [Vector(vs[i]) for i in fs[0]]
        if (q[1] - q[0]).cross(q[3] - q[0]).dot(o) < 0:
            fs = [f[::-1] for f in fs]
        K.add(vs, fs, "Craze")
    for a, L_, pts in rays:
        line(pts, 0.0032, 0.0008)
        if L_ > R * 0.7:
            i = r.randint(3, 6)
            b = a + r.choice((-1, 1)) * r.uniform(0.35, 0.6)
            p0 = pts[i]
            line([(p0[0] + 0.05 * k * math.cos(b), p0[1] + 0.05 * k * math.sin(b)) for k in range(4)], 0.0016, 0.0006)
    for ringr in (0.030, 0.055, 0.10, 0.17):
        for i in range(n):
            a0, a1 = rays[i], rays[(i + 1) % n]
            if min(a0[1], a1[1]) < ringr or r.random() < 0.20 + 2.6 * ringr:
                continue
            p, q = a0[2], a1[2]
            f = lambda q_, L__: q_[max(1, min(8, int(round(ringr / L__ * 8))))]
            line([f(p, a0[1]), f(q, a1[1])], 0.0016, 0.0016)
    line([(u - 0.016, z), (u + 0.016, z + 0.004)], 0.024, 0.018)


def bus(K):
    offs = lambda x, z, off=0.0: side_pt(-1, x, z, off)
    near = lambda x, z, off=0.0: side_pt(1, x, z, off)
    fr = lambda s, z, off=0.0: end_pt(True, s, z, off)
    re = lambda s, z, off=0.0: end_pt(False, s, z, off)
    xa, xb = -LN / 2 + RR + 0.03, LN / 2 - RF - BOW - 0.03
    # ---- the skin from the waist up, one band at a time
    bands = [("BusMaroon", [1.02, 1.10]), ("BusGasket", [1.10, 1.45, 1.85, 2.27]), ("BusCream", [2.27, 2.45, 2.62]),
             ("BusRoof", [Z1 + ZE * math.sin(PI / 2 * i / 7) for i in range(8)] + [Z1 + ZE + CROWN * k for k in (0.16, 0.36, 0.56, 0.74, 0.89, 0.985)])]
    with K.use(BUS, 1.0):
        for m, zs in bands:
            td = {"BusGasket": 0.10, "BusRoof": 1.25}.get(m, 1.0)
            rings = [ring(z) for z in zs]
            if m == "BusRoof":
                for R in rings:
                    for p in R:
                        p.z -= dent(p.x, p.y)
            with K.use(td=td):
                K.loft(m, rings, caps=(False, m == "BusRoof"))
    # ---- below the waist: the sides cut out over the wheels, the two ends
    zb = 0.33
    for s in (-1, 1):
        with K.use(BUS, 1.0 if s < 0 else 0.35):
            q = 1.0
            path = [(xa, zb)]
            for xw in (WX[1], WX[0]):
                path += [(xw + 0.60 * math.cos(math.radians(a)), max(zb, WR + 0.60 * math.sin(math.radians(a)))) for a in range(195, -16, -10)]
            path += [(xb, zb), (xb, 1.02), (xa, 1.02)]
            # three pieces, joints between them where the panels meet: tail to the back wheel, between the wheels, from the front wheel on
            for x0, x1 in ((xa, WX[1]), (WX[1], WX[0]), (WX[0], xb)):
                po = [p for p in path if x0 - 1e-6 <= p[0] <= x1 + 1e-6 and p[1] < 1.0]
                po = sorted(po, key=lambda p: p[0])
                lo = [(x0, 1.02)] + [(x0, WR + 0.60)] * (x0 in WX) + po + [(x1, WR + 0.60)] * (x1 in WX) + [(x1, 1.02)]
                clean = [lo[0]]
                for p in lo[1:]:
                    if abs(p[0] - clean[-1][0]) + abs(p[1] - clean[-1][1]) > 1e-4:
                        clean.append(p)
                with K.at(side(s, WD / 2)):
                    K.plate("BusMaroon", [(p[0] * 1.0, p[1]) for p in clean] if s < 0 else [(-p[0], p[1]) for p in clean][::-1], t=0.022, b=0.002, wall="BusGasket")
        # the panels' joints, a rubbing strip along the waist, the arches' lips and liners
        with K.use(BUS, 0.8 if s < 0 else 0.3), K.at(side(s, WD / 2)):
            f = 1.0 if s < 0 else -1.0
            for x in (-4.62, -1.62, -0.22, 1.18, 4.30):
                if min(abs(x - w) for w in WX) > 0.66:
                    K.box("Ink", (f * x - 0.0025, zb + 0.01, -0.001), (f * x + 0.0025, 1.02, 0.0006), 0.0)
                    for zz in (0.44, 0.66, 0.90):
                        for d in (-0.035, 0.035):
                            K.rivet("BusMaroon", (f * x + d, zz, 0.0), r=0.0065, h=0.0022)
            K.box("BusGasket", (-LN / 2 + 0.30, 0.955, 0.0), (LN / 2 - 0.42, 0.995, 0.014), 0.004)
            for xw in WX:
                K.sweep("BusGasket", [Vector((f * xw + 0.605 * math.cos(math.radians(a)), WR + 0.605 * math.sin(math.radians(a)), 0.004)) for a in range(195, -16, -8)], [(0.013, -0.02), (0.013, 0.012), (-0.010, 0.012), (-0.010, -0.02)], up=(0, 0, 1))
        with K.use(UNDER, 0.35):
            for xw in WX:
                K.lathe("Undercoat", (xw, s * (WD / 2 - 0.02), WR), (0, -1, 0), [(0.60, 0.0), (0.60, s * 0.50)], 22, -15, 195, ref=X, flip=s > 0)
                K.lathe("Undercoat", (xw, s * (WD / 2 - 0.52), WR), (0, -1, 0), [(0.60, 0.0), (0, 0.0)], 22, -15, 195, ref=X, flip=s > 0)
    with K.use(BUS, 1.0):
        for front_, pt in ((True, fr), (False, re)):
            zs = [zb, 0.45, 0.62, 0.82, 1.02]
            ends = []
            for z in zs:
                a = end_len(front_, z) + 0.03
                n = 22
                row = [end_pt(front_, -a + 2 * a * i / n, z) for i in range(n + 1)]
                ends.append(row if front_ else row[::-1])
            K.loft("BusMaroon", ends, closed=False, caps=(False, False))
    # ---- glass: driver, five bays, the pane over the engine; hoppers over every second one
    for s, pt in ((-1, offs), (1, near)):
        with K.use(BUS, 0.85 if s < 0 else 0.22):
            x = 4.12
            patch(K, "BusGlass", pt, 4.25, 5.22, 1.16, 2.21, 0.0035, 0.07, 1, 3, slant=0.02)
            bays = 0
            while x - 1.58 > -5.55:
                patch(K, "BusGlass", pt, x - 1.555, x, 1.15, 2.22, 0.0035, 0.055, 1, 3)
                if s < 0 and bays in (0, 2, 4):                                    # a hopper: its own frame, the pull at its top
                    for z0, z1 in ((1.888, 1.900), (2.188, 2.200)):
                        patch(K, "BusGrey", pt, x - 1.50, x - 0.055, z0, z1, 0.013, 0.003, 1, 1, 0.012)
                    for x0 in (x - 1.50, x - 0.067):
                        patch(K, "BusGrey", pt, x0, x0 + 0.012, 1.888, 2.200, 0.013, 0.003, 1, 1, 0.012)
                    patch(K, "BusGrey", pt, x - 0.86, x - 0.70, 2.150, 2.176, 0.022, 0.006, 1, 1, 0.020)
                if s < 0:                                                         # a film along the top: how many it seats is nobody's business now
                    patch(K, "SigWhite", pt, x - 0.30, x - 0.14, 1.21, 1.29, 0.0046, 0.008, 1, 1, 0.0005)
                x -= 1.58
                bays += 1
            for zz in (2.30, 2.585):
                patch(K, "MaroonFilm", pt, xa + 0.02, xb - 0.10, zz, zz + 0.016, 0.0012, 0.002, 1, 1, 0.001)
    # the way out through the offside: a red pull and its words on the third bay
    with K.use(BUS, 2.0), K.at(frame_on(offs, 0.17, 2.36, 0.001)):
        K.text("LblRed", "EMERGENCY EXIT", 0.040, z=0.0006, edge=False)
    with K.use(BUS, 1.6), K.at(frame_on(offs, -2.3, 2.445, 0.001)):
        K.text("BusMaroon", "GRAYBRIDGE BUSES", 0.115, z=0.0008, font="Carlito-Bold.ttf", space=1.12, edge=False)
    with K.use(BUS, 1.8):
        for x, m, h in ((4.62, "PlateWhite", 0.05),):
            with K.at(frame_on(offs, x, 0.90, 0.001)):
                K.text(m, "1417", h, z=0.0006, edge=False)
        with K.at(frame_on(offs, 4.86, 0.72, 0.0)):                                 # the fuel flap
            K.plate("BusMaroon", rrect(-0.16, -0.13, 0.16, 0.13, 0.02), t=0.006, b=0.002, lift=0.005)
            K.lathe("BusGasket", (0.11, 0, 0.005), Z, [(0.016, 0), (0.016, 0.003), (0.010, 0.002), (0, 0.002)], 14)
        for x in (-4.95, -4.05):                                                    # the engine's vents
            for i in range(9):
                with K.at(frame_on(offs, x, 0.50 + i * 0.047, 0.0)):
                    K.box("BusGasket", (-0.36, -0.010, -0.002), (0.36, 0.010, 0.0008), 0.0)
                    K.box("BusMaroon", (-0.36, 0.010, -0.002), (0.36, 0.017, 0.012), 0.003)
    nose_(K, fr)
    tail_(K, re)
    roof(K)
    under(K)


def nose_(K, fr):
    S = end_len(True, 1.6)
    with K.use(BUS, 1.35):
        patch(K, "BusGlass", fr, -S + 0.10, S - 0.10, 1.02, 2.26, 0.006, 0.10, 26, 6, 0.008)            # one screen, corner to corner
        craze(K, fr, -0.42, 1.62, 0.62, 17, 5, 0.0075)
        craze(K, fr, 0.55, 1.95, 0.30, 11, 9, 0.0075)
        for y0, y1, z, a in ((-1.02, -0.06, 1.085, 0.10), (-0.02, 0.92, 1.075, -0.06)):                 # wipers, parked
            P = [fr(y0 + (y1 - y0) * i / 10, z + a * i / 10 * 0.6 + 0.02 * math.sin(PI * i / 10), 0.020) for i in range(11)]
            K.sweep("PlasticBlack", P, [(-0.010, -0.005), (0.010, -0.005), (0.006, 0.006), (-0.006, 0.006)], up=(0, 0, 1))
            K.sweep("Rubber", [p - Vector((0.010, 0, 0)) for p in P], [(-0.003, -0.008), (0.003, -0.008), (0.002, 0.005), (-0.002, 0.005)], up=(0, 0, 1))
            K.tube("PlasticBlack", [fr(y0 + 0.10, 0.985, 0.012), fr(y0 + 0.22, 1.03, 0.030), fr((y0 + y1) / 2, z + 0.04, 0.030)], 0.0075, 7, bend=0.04)
            K.lathe("PlasticBlack", fr(y0 + 0.10, 0.985, 0.0), (1, 0, 0), [(0.022, 0), (0.020, 0.018), (0.012, 0.026), (0, 0.027)], 14)
        # the box over the screen with its blind behind glass
        patch(K, "BusGasket", fr, -0.98, 0.98, 2.285, 2.60, 0.004, 0.03, 12, 2, 0.006)
        patch(K, "Blind", fr, -0.92, 0.92, 2.315, 2.575, 0.0052, 0.015, 12, 2, 0.002)
    with K.use(BUS, 2.2):
        for s, w, h, u in (("41", 0.40, 0.190, -0.70), ("Dalton Street", 1.12, 0.118, 0.20)):
            n0 = len(K.v)
            K.text("BlindInk", s, h, z=0.0, font="Carlito-Bold.ttf", edge=False, fit=w)
            for i in range(n0, len(K.v)):
                x, y, _ = K.v[i]
                K.v[i] = tuple(fr(u + x, 2.445 + y, 0.0060))
    with K.use(BUS, 1.4):
        # the lower face: a black bumper, the grille with the maker's bar left blank, twin round lamps
        S0 = end_len(True, 0.5)
        patch(K, "BusGrey", fr, -S0 + 0.02, S0 - 0.02, 0.325, 0.560, 0.030, 0.03, 26, 2, 0.05)
        patch(K, "BusGasket", fr, -0.50, 0.50, 0.70, 0.86, 0.003, 0.03, 8, 1, 0.004)
        for i in range(5):
            patch(K, "BusGrey", fr, -0.47, 0.47, 0.716 + i * 0.027, 0.728 + i * 0.027, 0.012, 0.004, 8, 1, 0.010)
        for s in (-1, 1):
            patch(K, "BusGrey", fr, min(s * 0.60, s * 1.12), max(s * 0.60, s * 1.12), 0.64, 0.90, 0.007, 0.05, 6, 2, 0.008)
            for u in (0.73, 0.955):
                with K.at(frame_on(fr, s * u, 0.77, 0.007)):
                    K.lathe("Chrome", (0, 0, 0), Z, [(0.098, 0.0), (0.098, 0.006), (0.088, 0.010), (0.083, 0.004), (0.070, -0.020), (0.030, -0.045), (0, -0.048)], 32)
                    K.lathe("LampClear", (0, 0, -0.046), Z, [(0.016, 0), (0.016, 0.030), (0.010, 0.038), (0, 0.040)], 12)
                    K.lathe("LampClear", (0, 0, 0.0), Z, [(0.0835, 0.002), (0.060, 0.008), (0.030, 0.011), (0, 0.012)], 32) if s < 0 else None    # the nearside glasses are gone
            with K.at(frame_on(fr, s * 1.165, 0.77, 0.004)):
                K.plate("LampAmberOff", rrect(-0.028, -0.085, 0.028, 0.085, 0.012), t=0.012, b=0.004, lift=0.010)
        with K.at(frame_on(fr, 0.0, 0.445, 0.031)):
            K.plate("PlateWhite", rrect(-0.262, -0.057, 0.262, 0.057, 0.008), t=0.004, b=0.001, lift=0.003)
            with K.at(move(0, 0, 0.0032)):
                K.text("Ink", "GB08 DTN", 0.078, z=0.0004, font="Carlito-Bold.ttf", space=1.12, edge=False, fit=0.470)
        with K.at(frame_on(fr, 0.0, 0.645, 0.001)):
            K.text("BusCream", "1417", 0.055, z=0.0006, edge=False)
        # one mirror arm left, hanging; the other's bracket broken off clean
        with K.at(frame_on(fr, -1.02, 2.38, 0.0)):
            K.box("PlasticBlack", (-0.045, -0.03, 0), (0.045, 0.03, 0.05), 0.010)
        a = fr(-1.02, 2.38, 0.05)
        K.tube("PlasticBlack", [a, a + Vector((0.26, -0.03, 0.02)), a + Vector((0.33, -0.10, -0.16)), a + Vector((0.31, -0.13, -0.34))], 0.017, 10, bend=0.09)
        with K.at(Matrix.Translation(a + Vector((0.31, -0.14, -0.56))) @ turn(-14, 'X')):
            K.box("PlasticBlack", (-0.045, -0.10, -0.20), (0.045, 0.10, 0.20), 0.035)
            K.box("MirrorGlass", (-0.049, -0.082, -0.18), (-0.044, 0.082, 0.18), 0.0)
        with K.at(frame_on(fr, 1.02, 2.38, 0.0)):
            K.box("PlasticBlack", (-0.045, -0.03, 0), (0.045, 0.03, 0.05), 0.010)


def tail_(K, re):
    S = end_len(False, 1.6)
    with K.use(BUS, 1.1):
        patch(K, "BusGlass", re, -S + 0.20, S - 0.20, 1.42, 2.22, 0.005, 0.09, 14, 4, 0.007)
        patch(K, "CreamFilm", re, -S + 0.02, S - 0.02, 1.06, 1.36, 0.0035, 0.02, 16, 1, 0.003)
        patch(K, "MaroonFilm", re, -0.95, 0.95, 0.42, 1.03, 0.012, 0.05, 10, 2, 0.012)                  # the engine's lid
        for i in range(8):
            patch(K, "BusGasket", re, -0.72, 0.10, 0.56 + i * 0.046, 0.582 + i * 0.046, 0.0125, 0.006, 6, 1, 0.001)
            patch(K, "MaroonFilm", re, -0.72, 0.10, 0.582 + i * 0.046, 0.590 + i * 0.046, 0.024, 0.003, 6, 1, 0.012)
        S0 = end_len(False, 0.4)
        patch(K, "BusGrey", re, -S0 + 0.02, S0 - 0.02, 0.325, 0.440, 0.022, 0.02, 16, 1, 0.04)
        with K.at(frame_on(re, -0.62, 1.21, 0.004)):
            K.text("BusMaroon", "41", 0.200, z=0.0008, font="Carlito-Bold.ttf", edge=False)
        with K.at(frame_on(re, 0.40, 1.21, 0.004)):
            K.text("BusMaroon", "GRAYBRIDGE BUSES", 0.075, z=0.0008, font="Carlito-Bold.ttf", space=1.1, edge=False)
        with K.at(frame_on(re, 0.52, 0.74, 0.012)):
            K.plate("PlateYellow", rrect(-0.262, -0.057, 0.262, 0.057, 0.008), t=0.004, b=0.001, lift=0.004)
            with K.at(move(0, 0, 0.0042)):
                K.text("Ink", "GB08 DTN", 0.078, z=0.0004, font="Carlito-Bold.ttf", space=1.12, edge=False, fit=0.470)
        for x in (-0.80, 0.80):
            with K.at(frame_on(re, x, 0.985, 0.012)):
                K.box("PlasticBlack", (-0.05, -0.018, 0), (0.05, 0.018, 0.014), 0.004)
    with K.use(BUS, 1.6):
        for s in (-1, 1):
            for z, m in ((0.58, "LampRedOff"), (0.76, "LampRedOff"), (0.94, "LampAmberOff"), (2.42, "LampRedOff")):
                with K.at(frame_on(re, s * (S - 0.13), z, 0.0)):
                    K.lathe("PlasticBlack", (0, 0, 0), Z, [(0.074, 0), (0.074, 0.008), (0.066, 0.012), (0.064, 0.004)], 28)
                    K.lathe(m, (0, 0, 0.0), Z, [(0.0645, 0.004), (0.058, 0.014), (0.036, 0.021), (0.034, 0.018), (0.012, 0.022), (0, 0.022)], 28)


def drape(K, n0, fn):
    for i in range(n0, len(K.v)):
        x, y, z = K.v[i]
        K.v[i] = (x, y, z + fn(x, y))


def roof(K):
    top_ = lambda x, y: roof_z(x, y) - dent(x, y)
    with K.use(BUS, 1.3):
        # laps where the sheets meet, riveted
        for x in (-4.65, -3.10, -1.55, 0.0, 1.55, 3.10, 4.55):
            n0 = len(K.v)
            ys = [-1.02 + 2.04 * i / 16 for i in range(17)]
            K.sweep("BusRoof", [(x, y, 0.0) for y in ys], [(0.0025, -0.020), (0.0025, 0.020), (-0.004, 0.022), (-0.004, -0.022)], up=(0, 0, 1))
            for y in ys[::1]:
                for d in (-0.012, 0.012):
                    K.rivet("BusRoof", (x + d, y + 0.03, 0.0025), r=0.0055, h=0.002)
            drape(K, n0, top_)
        for s in (-1, 1):
            n0 = len(K.v)
            K.sweep("BusRoof", [(-5.25 + 10.4 * i / 40, s * 0.80, 0.0) for i in range(41)], [(0.012, -0.010), (0.012, 0.010), (-0.004, 0.018), (-0.004, -0.018)], up=(0, 0, 1))
            drape(K, n0, top_)
        # hatches, the heater's pod, a fan's cowl, the aerial
        for x in (2.35, -2.30):
            zt = top_(x, 0.0) + 0.004
            with K.at(move(x, 0, zt)):
                K.plate("BusGasket", rrect(-0.37, -0.45, 0.37, 0.45, 0.06), t=0.03, b=0.004, lift=0.012)
                K.plate("BusRoof", rrect(-0.345, -0.425, 0.345, 0.425, 0.05), t=0.05, b=0.014, lift=0.055)
                K.plate("BusRoof", rrect(-0.255, -0.335, 0.255, 0.335, 0.04), t=0.02, b=0.010, lift=0.068)
                with K.at(turn(90), move(0, 0, 0.0685)):
                    K.text("LblRed", "EMERGENCY EXIT", 0.050, z=0.0008, edge=False)
                for y in (-0.30, 0.30):
                    K.box("BusGrey", (-0.42, y - 0.03, 0.0), (-0.34, y + 0.03, 0.040), 0.008)
        zt = top_(-4.35, 0) - 0.02
        with K.at(move(-4.05, 0, zt)):
            prof = [(0.0, 0.0), (0.022, 0.10), (0.060, 0.150), (0.12, 0.170)]
            rings = [[(p[0], p[1], z) for p in rrect(-0.62 + d, -0.78 + d, 0.62 - d, 0.78 - d, 0.10, 5)] for d, z in prof]
            K.loft("BusRoof", rings, caps=(False, True))
            for i in range(9):
                K.box("BusGasket", (-0.34 + i * 0.085, -0.52, 0.168), (-0.31 + i * 0.085, 0.52, 0.1715), 0.0)
            for px in (-0.58, 0.58):
                for py in (-0.70, 0.0, 0.70):
                    K.bolt("Steel", (px * 1.09, py, 0.012), Z, 0.010, 0.008)
        with K.at(move(4.55, 0.30, top_(4.55, 0.30))):
            K.lathe("PlasticBlack", (0, 0, 0), Z, [(0.045, 0), (0.043, 0.012), (0.020, 0.030), (0.008, 0.040), (0, 0.041)], 18)
            K.tube("PlasticBlack", [(0, 0, 0.03), (-0.10, 0, 0.16), (-0.42, 0.02, 0.21)], 0.0025, 6, bend=0.06)
    # the fleet number, big enough to read from a helicopter: along the roof, its foot to the nearside
    with K.use(BUS, 1.5):
        n0 = len(K.v)
        with K.at(move(-0.02, 0.02, 0), turn(180)):
            fine_text(K, "Digits", "1417", 0.92, 0.10)
        for i in range(n0, len(K.v)):
            K.v[i] = (K.v[i][0], K.v[i][1], K.v[i][2] + 0.0022)
        drape(K, n0, top_)
    # where it slid: bundles of long scratches down to the primer and the metal, most of them the same way
    r = random.Random(41)
    with K.use(BUS, 1.1):
        for b_ in range(26):
            x, y = r.uniform(-5.0, 5.1), r.uniform(-0.95, 0.95)
            a = math.radians(r.gauss(14.0, 9.0) if r.random() < 0.8 else r.uniform(0, 180))
            for _ in range(r.randint(2, 7)):
                l, w = r.uniform(0.25, 1.9) * r.uniform(0.4, 1.0), r.choice((0.0018, 0.0025, 0.0035, 0.006, 0.012))
                x0, y0 = x + r.uniform(-0.3, 0.3), y + r.uniform(-0.10, 0.10)
                n, P = 14, []
                for i in range(n + 1):
                    t = i / n
                    P.append((x0 + l * t * math.cos(a) + 0.01 * math.sin(t * 9 + b_), y0 + l * t * math.sin(a) + 0.012 * math.sin(t * 5 + b_)))
                P = [q for q in P if abs(q[1]) < 1.02 and abs(q[0]) < 5.35]
                if len(P) < 4:
                    continue
                vs, m = [], len(P)
                for i, q in enumerate(P):
                    d = (Vector(P[min(i + 1, m - 1)]) - Vector(P[max(i - 1, 0)])).normalized()
                    h = w * math.sin(PI * (i + 0.35) / (m - 0.3)) ** 0.5
                    for s in (-1, 1):
                        X_, Y_ = q[0] - d.y * h * s, q[1] + d.x * h * s
                        vs.append((X_, Y_, top_(X_, Y_) + 0.0012))
                K.add(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m - 1)], "Primer" if w > 0.004 and r.random() < 0.6 else "Scrape")


def fine_text(K, mat, s, height, step):
    """Lettering cut into cells no larger than step, so that it can be laid on a curved, dented sheet."""
    T = Kit()
    T.text(mat, s, height, z=0.0, font="Carlito-Bold.ttf", space=1.06, edge=False, res=6)
    bm = L.bmesh.new()
    vs = [bm.verts.new(v) for v in T.v]
    for f in T.f:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    lo = [min(v[i] for v in T.v) for i in (0, 1)]
    hi = [max(v[i] for v in T.v) for i in (0, 1)]
    for ax in (0, 1):
        c = lo[ax] + step / 2
        while c < hi[ax]:
            co, no = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            co[ax], no[ax] = c, 1.0
            L.bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
            c += step
    bm.verts.index_update()
    K.add([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], mat)
    bm.free()


def wheel(K, front_):
    """A bus wheel in its own frame: axis z outwards, z = 0 the middle of the tread. The fire engine's, a size down."""
    k = WR / V.TR
    with K.at(Matrix.Scale(k, 4)):
        V.tyre(K, not front_)
        V.rim(K, front_)


def under(K):
    """What it shows the far side: floor pan, rails, axles, bellows, tanks, the engine's belly, the pipe to its silencer."""
    with K.use(UNDER, 0.55):
        for x0, x1 in ((-5.55, WX[1] - 0.62), (WX[1] + 0.62, WX[0] - 0.62), (WX[0] + 0.62, 5.45)):
            K.box("FloorRust", (x0, -1.235, 0.40), (x1, 1.235, 0.43), 0.0, skip="z+")
        for xw in WX:
            K.box("FloorRust", (xw - 0.62, -0.76, 0.78), (xw + 0.62, 0.76, 0.80), 0.0, skip="z+")
            for d in (-1, 1):
                K.box("FloorRust", (xw + d * 0.62 - 0.01, -1.235, 0.40), (xw + d * 0.62 + 0.01, 1.235, 0.80), 0.0)
    with K.use(UNDER, 1.0):
        for s in (-1, 1):
            K.box("BlackSteel", (-5.40, s * 0.46 - 0.035, 0.300), (WX[1] - 0.66, s * 0.46 + 0.035, 0.402), 0.006)
            K.box("BlackSteel", (WX[1] + 0.66, s * 0.46 - 0.035, 0.300), (WX[0] - 0.66, s * 0.46 + 0.035, 0.402), 0.006)
            K.box("BlackSteel", (WX[0] + 0.66, s * 0.46 - 0.035, 0.300), (5.35, s * 0.46 + 0.035, 0.402), 0.006)
        for x in (-1.75, -0.95, -0.15, 0.65, 1.45, 2.25, 4.25, 4.95):
            K.box("BlackSteel", (x - 0.025, -1.20, 0.330), (x + 0.025, 1.20, 0.402), 0.005)
        # the axles on their bellows
        fx, rx = WX
        K.tube("BlackSteel", [(fx, -0.96, WR), (fx, -0.76, WR), (fx, -0.62, 0.36), (fx, 0.62, 0.36), (fx, 0.76, WR), (fx, 0.96, WR)], 0.052, 10, bend=0.07)
        K.cyl("BlackSteel", (rx, -0.96, WR), (rx, 0.96, WR), 0.080, 16)
        K.lathe("BlackSteel", (rx + 0.24, 0.12, WR), (-1, 0, 0), [(0, -0.06), (0.07, -0.05), (0.10, 0.03), (0.20, 0.10), (0.235, 0.24), (0.20, 0.38), (0.10, 0.45), (0, 0.46)], 24)
        for i in range(10):
            a = TAU * i / 10
            K.bolt("Steel", (rx + 0.13, 0.12 + 0.205 * math.cos(a), WR + 0.205 * math.sin(a)), X, 0.012, 0.010)
        for xw, dx in ((fx, 0.30), (rx, 0.36)):
            for s in (-1, 1):
                for sx in ((-1, 1) if xw == rx else (-1,)):
                    p = (xw + sx * dx, s * 0.60, 0.50)
                    K.lathe("Bellows", p, Z, [(0.0, 0.0), (0.075, 0.0), (0.080, 0.02), (0.130, 0.05), (0.137, 0.09), (0.112, 0.12), (0.137, 0.15), (0.130, 0.20), (0.090, 0.24), (0.088, 0.29)], 26)
                    K.cyl("BlackSteel", (p[0], p[1], 0.42), (p[0], p[1], 0.502), 0.052, 14)
                K.cyl("TankGrey", (xw + 0.16, s * 0.72, 0.38), (xw + 0.24, s * 0.70, 0.76), 0.032, 14, 0.004)
                K.cyl("SteelBright", (xw + 0.155, s * 0.72, 0.355), (xw + 0.16, s * 0.72, 0.40), 0.014, 10)
                K.tube("BlackSteel", [(xw - 0.60, s * 0.50, 0.44), (xw - 0.05, s * 0.52, 0.40)], 0.030, 10)
                with K.at(move(xw - 0.14, s * 0.80, WR + 0.02), turn(90 * s, 'X')):                    # brake chamber
                    K.lathe("TankGrey", (0, 0, -0.04), Z, [(0, 0), (0.070, 0.0), (0.082, 0.02), (0.082, 0.05), (0.090, 0.055), (0.090, 0.068), (0.080, 0.074), (0.060, 0.115), (0, 0.12)], 20)
        K.tube("PipeSteel", [(fx + 0.32, -0.70, 0.40), (fx + 0.36, 0.0, 0.40), (fx + 0.32, 0.70, 0.40)], 0.019, 10, bend=0.10)
        K.tube("PipeSteel", [(fx + 0.10, -0.86, 0.42), (fx + 0.13, 0.86, 0.42)], 0.016, 8)
        # gearbox and the engine's belly behind the axle, the shaft between
        K.cyl("BlackSteel", (rx - 0.18, 0.12, WR), (-3.72, 0.10, 0.52), 0.050, 14)
        for x in (rx - 0.24, -3.66):
            K.lathe("Steel", (x, 0.115, WR + (x - rx) * -0.045), (1, 0, 0), [(0, -0.03), (0.078, -0.03), (0.078, 0.03), (0, 0.03)], 16)
        with K.at(move(-4.05, 0.10, 0.50)):
            K.lathe("TankGrey", (0.34, 0, 0), (-1, 0, 0), [(0, 0), (0.10, 0.0), (0.16, 0.10), (0.18, 0.28), (0.24, 0.36), (0.25, 0.62), (0, 0.62)], 22)
            for i in range(12):
                a = TAU * i / 12
                K.bolt("Steel", (-0.02, 0.236 * math.cos(a), 0.236 * math.sin(a)), X, 0.009, 0.008)
        K.box("BlackSteel", (-5.42, -0.24, 0.262), (-4.36, 0.40, 0.52), 0.035)                      # the sump, its bolts and plug
        for i in range(9):
            for y in (-0.222, 0.382):
                K.bolt("Steel", (-5.36 + i * 0.118, y, 0.262), -Z, 0.008, 0.007)
        K.lathe("SteelBright", (-5.05, 0.05, 0.262), -Z, [(0.030, 0), (0.030, 0.004), (0.017, 0.005), (0.017, 0.016), (0, 0.016)], 6)
        K.box("BlackSteel", (-5.30, -0.92, 0.32), (-4.55, -0.34, 0.402), 0.02)
        for i in range(4):
            K.cyl("Rubber", (-5.30 + 0.30 * i, 0.50 + 0.03 * (i % 2), 0.36), (-5.10 + 0.30 * i, 0.66, 0.40), 0.030, 10)
        # exhaust: down from the engine, a silencer across the tail, a pipe out at the offside corner
        K.tube("Exhaust", [(-4.60, 0.55, 0.42), (-4.70, 0.82, 0.34), (-5.02, 0.86, 0.33)], 0.052, 14, bend=0.10)
        K.lathe("Exhaust", (-5.20, 0.95, 0.345), (0, -1, 0), [(0, 0), (0.09, 0.0), (0.125, 0.02), (0.125, 0.42), (0.09, 0.44), (0, 0.44)], 22)
        K.tube("Exhaust", [(-5.20, 0.52, 0.345), (-5.20, -0.90, 0.330), (-5.52, -1.02, 0.325), (-5.86, -1.02, 0.320)], 0.045, 14, bend=0.12, caps=False)
        for y in (0.85, 0.60):
            K.lathe("Steel", (-5.20, y, 0.345), (0, 1, 0), [(0.127, 0), (0.130, 0), (0.130, 0.025), (0.127, 0.025)], 22)
        # tanks: three for air, one for fuel on its straps
        for i, (x, y) in enumerate(((0.95, 0.82), (0.95, 0.58), (-0.55, 0.82))):
            K.lathe("TankGrey", (x, y, 0.255), (-1, 0, 0), [(0, 0), (0.070, 0.012), (0.105, 0.045), (0.108, 0.06), (0.108, 0.74), (0.105, 0.755), (0.070, 0.788), (0, 0.80)], 24)
            for xx in (x - 0.16, x - 0.64):
                K.lathe("Steel", (xx, y, 0.255), (-1, 0, 0), [(0.1085, 0), (0.1115, 0), (0.1115, 0.030), (0.1085, 0.030)], 24)
                K.box("BlackSteel", (xx - 0.030, y - 0.02, 0.345), (xx, y + 0.02, 0.402), 0.002)
            K.lathe("SteelBright", (x - 0.40, y, 0.148), -Z, [(0.012, 0), (0.012, 0.012), (0.006, 0.014), (0.006, 0.024), (0, 0.024)], 8)
        K.box("TankGrey", (0.30, -1.16, 0.200), (1.85, -0.58, 0.395), 0.045)
        for x in (0.55, 1.08, 1.60):
            K.box("Steel", (x - 0.022, -1.166, 0.194), (x + 0.022, -0.574, 0.199), 0.0)
            K.box("Steel", (x - 0.022, -1.167, 0.196), (x + 0.022, -1.162, 0.400), 0.0)
        K.box("BusGrey", (-1.60, -1.17, 0.215), (-0.80, -0.62, 0.395), 0.020)                         # batteries in their tray
        for x in (-1.40, -1.00):
            K.box("BlackSteel", (x - 0.05, -1.176, 0.25), (x + 0.05, -1.168, 0.34), 0.003)
        # what runs along the rails: air lines in loom, a coolant pair to the heater, the loom's clips
        r = random.Random(8)
        for y, z, m, rad, f in ((0.385, 0.322, "Rubber", 0.015, 0.006), (0.355, 0.342, "Rubber", 0.011, 0.007), (-0.385, 0.330, "PipeSteel", 0.019, 0.003), (-0.345, 0.330, "PipeSteel", 0.019, 0.003),
                                 (0.415, 0.292, "LblBlue", 0.0055, 0.008), (0.402, 0.285, "LblRed", 0.0055, 0.008), (0.300, 0.384, "Rubber", 0.022, 0.010)):
            for xa_, xb_ in ((-2.24, 2.44),):
                pts = [(xa_ + (xb_ - xa_) * i / 26, y + r.uniform(-f, f), z + r.uniform(-f, f) - (0.010 if i % 4 == 2 else 0.0)) for i in range(27)]
                K.tube(m, pts, rad, 8, bend=0.05, n=2)
        for i in range(8):
            x = -2.0 + i * 0.60
            K.box("Steel", (x - 0.010, 0.330, 0.276), (x + 0.010, 0.425, 0.282), 0.0)
            K.box("Steel", (x - 0.010, -0.415, 0.303), (x + 0.010, -0.320, 0.308), 0.0)
        for x, y in ((4.42, 0.0), (5.02, -0.10)):                                                  # the steering box, a spare towing eye
            K.box("BlackSteel", (x - 0.13, y - 0.10, 0.31), (x + 0.13, y + 0.10, 0.402), 0.02)
        K.tube("SteelBright", [(4.42, 0.0, 0.33), (fx + 0.10, 0.30, 0.42)], 0.016, 8)
        for y in (-0.46, 0.46):
            K.lathe("SteelWorn", (5.52, y - 0.012, 0.345), Y, [(0.026, 0), (0.044, 0.0), (0.044, 0.024), (0.026, 0.024), (0.026, 0)], 18)
    with K.use(UNDER, 1.0):
        for s in (-1, 1):
            w = 1.0 if s < 0 else 0.7
            with K.use(td=w), K.at(move(fx, s * 1.075, WR), turn(-14.0), L.frame((0, 0, 0), (-s, 0, 0), Z, (0, s, 0)), turn(33 if s > 0 else -12)):
                wheel(K, True)
            for y, out in ((1.110, True), (0.815, False)):
                with K.use(td=w * (1.0 if out else 0.5)), K.at(move(rx, s * y, WR - 0.002), L.frame((0, 0, 0), (-s, 0, 0), Z, (0, s, 0)), turn(12 + 50 * s)):
                    if out:
                        wheel(K, False)
                    else:
                        with K.at(Matrix.Scale(WR / V.TR, 4)):
                            V.tyre(K, True, plain=True)
        for x, s in ((WX[0] - 0.58, 1), (WX[0] - 0.58, -1), (WX[1] - 0.58, 1), (WX[1] - 0.58, -1)):
            K.box("Rubber", (x - 0.005, s * 0.80, 0.14), (x + 0.005, s * 1.24, 0.46), 0.002)


# ------------------------------------------------------------------ the signal at the crossing
def head(K, s):
    """One three-aspect head facing s * X, on its board."""
    cx = s * 0.17
    with K.at(L.frame((cx, 0, 0), (0, s, 0), Z, (s, 0, 0))):                          # x across, y up, z out of the lenses
        outer = rrect(-0.310, 2.175, 0.310, 3.425, 0.055, 5)
        K.plate("SigBlack", outer, t=0.005, b=0.0015, lift=0.0, back=True)
        ins = rrect(-0.262, 2.223, 0.262, 3.377, 0.030, 5)
        K.plate("SigWhite", rrect(-0.302, 2.183, 0.302, 3.417, 0.050, 5), [ins], t=0.0008, b=0.0, lift=0.0012)
        for k, m in enumerate(("M_Fire_LensRed", "M_Fire_LensAmber", "M_Fire_LensBlue")):         # RENAME gives them the slots the game knows
            z = 3.05 - k * 0.31
            K.plate("SigBlack", rrect(-0.150, z - 0.150, 0.150, z + 0.150, 0.030, 4), [circle(0, z, 0.106, 36)], t=0.060, b=0.006, lift=0.030, wall="SigBlack")
            K.lathe("SigBlack", (0, z, 0.030), Z, [(0.106, 0.0), (0.110, 0.004), (0.118, 0.004), (0.121, 0.0)], 36)
            K.lathe(m, (0, z, 0.022), Z, [(0.107, 0.0), (0.096, 0.006), (0.070, 0.013), (0.036, 0.0175), (0, 0.019)], 32)
            # the hood: a tube cut away underneath, its lip dipping
            n, r0, r1 = 26, 0.112, 0.117
            a0, a1 = math.radians(-28), math.radians(208)
            def ring_(r, d):
                return [Vector((r * math.cos(a0 + (a1 - a0) * i / n), z + r * math.sin(a0 + (a1 - a0) * i / n), d * (0.55 + 0.45 * max(0.0, math.sin(a0 + (a1 - a0) * i / n)) ** 0.6))) for i in range(n + 1)]
            o0, o1, i0, i1 = ring_(r1, 0.030), ring_(r1, 0.225), ring_(r0, 0.030), ring_(r0, 0.225)
            for q in (o0, i0):
                for p in q:
                    p.z = 0.030
            vs = o0 + o1 + i0 + i1
            m_ = n + 1
            fs = []
            for i in range(n):
                fs += [(i, m_ + i, m_ + i + 1, i + 1)[::-1], (2 * m_ + i, 2 * m_ + i + 1, 3 * m_ + i + 1, 3 * m_ + i)[::-1], (m_ + i, 3 * m_ + i, 3 * m_ + i + 1, m_ + i + 1)[::-1]]
            for e in (0, n):
                f = (e, 2 * m_ + e, 3 * m_ + e, m_ + e)
                fs.append(f if e == 0 else f[::-1])
            K.add(vs, fs, "SigBlack")
        # the housing behind the board and its brackets
        K.box("SigBlack", (-0.135, 2.30, -0.105), (0.135, 3.21, -0.004), 0.018)
        for z in (2.62, 2.93):
            K.box("SigBlack", (-0.137, z - 0.005, -0.107), (0.137, z + 0.005, -0.003), 0.002)
            for x in (-0.139, 0.139):
                K.box("SigBlack", (x - 0.006, z - 0.030, -0.075), (x + 0.006, z + 0.030, -0.035), 0.003)
        for z in (2.36, 3.15):
            K.box("SigGalv", (-0.030, z - 0.025, -0.17), (0.030, z + 0.025, -0.100), 0.004)
            for x in (-0.24, 0.24):
                K.bolt("Steel", (x, z, 0.0012), Z, 0.008, 0.005)


def signal(K):
    with K.use(SIG, 1.0):
        # a galvanised pole in its socket, a cap, a numbered band, stickers people leave
        K.lathe("SigGalv", (0, 0, 0), Z, [(0.090, 0.0), (0.090, 0.225), (0.080, 0.250), (0.0585, 0.262), (0.057, 0.30), (0.057, 3.33)], 30)
        K.lathe("SigBlack", (0, 0, 3.325), Z, [(0.0600, 0), (0.0625, 0.002), (0.0625, 0.045), (0.050, 0.060), (0.020, 0.070), (0, 0.071)], 28)
        K.lathe("SigWhite", (0, 0, 1.86), Z, [(0.0573, 0), (0.0580, 0.0005), (0.0580, 0.0995), (0.0573, 0.100)], 30)
        for z in (2.36, 3.15):
            K.lathe("SigGalv", (0, 0, z - 0.024), Z, [(0.0575, 0), (0.0640, 0.001), (0.0640, 0.047), (0.0575, 0.048)], 28)
        with K.at(move(0.0905, 0, 0.12), L.frame((0, 0, 0), Y, Z, X)):
            K.plate("SigGalv", rrect(-0.028, -0.062, 0.028, 0.062, 0.010), t=0.004, b=0.001, lift=0.0015)
            K.lathe("Steel", (0, 0, 0.0015), Z, [(0.009, 0), (0.009, 0.004), (0.005, 0.004), (0.005, 0.001), (0, 0.001)], 3)
    with K.use(SIG, 1.8):
        for i, (c, a) in enumerate((("D", 0.0), ("4", 0.36), ("1", 0.70))):
            n0 = len(K.v)
            K.text("Ink", c, 0.050, z=0.0, edge=False)
            for j in range(n0, len(K.v)):
                x, y, _ = K.v[j]
                t = -PI / 2 + a - 0.36 + x / 0.058
                K.v[j] = (0.0584 * math.cos(t), 0.0584 * math.sin(t), 1.91 + y)
    with K.use(SIG, 1.15):
        head(K, 1)
        head(K, -1)
    # the push-button box: yellow, on the pole at waist height, WAIT over the button, the arrow and the little cone underneath
    with K.use(SIG, 2.2), K.at(L.frame((0, 0, 1.12), X, Z, (0, -1, 0))):
        K.box("SigYellow", (-0.062, -0.155, 0.045), (0.062, 0.155, 0.128), 0.010)
        K.box("SigBlack", (-0.045, -0.12, 0.030), (0.045, 0.12, 0.048), 0.0)
        with K.at(move(0, 0, 0.128)):
            K.plate("SigBlack", rrect(-0.052, 0.018, 0.052, 0.143, 0.006), t=0.004, b=0.001, lift=0.0025)
            K.plate("WaitLens", rrect(-0.044, 0.085, 0.044, 0.134, 0.004), t=0.002, b=0.0005, lift=0.0035)
            with K.at(move(0, 0.1095, 0.0036)):
                K.text("InkWhite", "WAIT", 0.022, z=0.0004, font="Carlito-Bold.ttf", space=1.15, edge=False)
            with K.at(move(0, 0.052, 0.0026)):
                K.text("InkWhite", "push button and", 0.0072, z=0.0003, font="Carlito-Bold.ttf", edge=False, fit=0.086)
                with K.at(move(0, -0.013, 0)):
                    K.text("InkWhite", "wait for signal", 0.0072, z=0.0003, font="Carlito-Bold.ttf", edge=False, fit=0.086)
            K.lathe("Stainless", (0, -0.055, 0), Z, [(0.040, 0), (0.040, 0.003), (0.034, 0.006), (0.031, 0.006), (0.031, 0.002)], 30)
            K.lathe("SteelBright", (0, -0.055, 0), Z, [(0.030, 0.002), (0.029, 0.009), (0.020, 0.0125), (0, 0.0135)], 28)
            for x in (-0.050, 0.050):
                for y in (-0.142, 0.150):
                    K.bolt("Steel", (x, y - 0.004, 0.0), Z, 0.0045, 0.003)
        K.lathe("SteelBright", (0.030, -0.155, 0.090), (0, -1, 0), [(0.0085, 0), (0.0085, 0.006), (0.0035, 0.020), (0, 0.0205)], 14)      # the cone that turns when it is safe


# ------------------------------------------------------------------ Mr. Okafor's
def flake(K, x, y, r, mat, z, seed):
    """A patch where the paint has come off: a ragged outline lying z proud of the board (the bake sees only its colour)."""
    q = random.Random(seed)
    n = 13
    pts = []
    for i in range(n):
        a = TAU * i / n
        d = r * q.uniform(0.45, 1.0)
        pts.append((x + d * 1.5 * math.cos(a), y + d * math.sin(a)))
    c = (x, y)
    vs = [(p[0], p[1], z) for p in pts] + [(c[0], c[1], z)]
    K.add(vs, [(i, (i + 1) % n, n) for i in range(n)], mat)


def shop_sign(K):
    # the city's sign it hides leans forward: from y -0.28 at its foot (z 3.14) to -0.34 at its top (z 3.92)
    W_, H_, lean = 5.76, 0.80, 4.6
    M = Matrix.Translation((3.0, -0.332, 3.53)) @ Matrix.Rotation(math.radians(lean), 4, 'X') @ L.frame((0, 0, 0), X, Z, (0, -1, 0))
    r = random.Random(5)
    with K.use(SHOP, 1.0), K.at(M):
        K.box("BoardGreen", (-W_ / 2, -H_ / 2, -0.022), (W_ / 2, H_ / 2, 0.0), 0.004)
        for y in (-H_ / 2 + 0.020, H_ / 2 - 0.020):                              # a moulding round it, one length of it gone
            for x0, x1 in ((-W_ / 2, -0.62), (-0.60, 1.42 if y < 0 else W_ / 2)) + (((2.35, W_ / 2),) if y < 0 else ()):
                K.box("BoardGreen", (x0, y - 0.020, -0.002), (x1, y + 0.020, 0.016), 0.005)
        for x in (-W_ / 2 + 0.020, W_ / 2 - 0.020):
            K.box("BoardGreen", (x - 0.020, -H_ / 2 + 0.040, -0.002), (x + 0.020, H_ / 2 - 0.040, 0.016), 0.005)
        for x in (-2.70, -1.35, 0.02, 1.38, 2.70):
            for y in (-0.31, 0.31):
                K.lathe("Steel", (x, y, 0.0), Z, [(0.0065, 0), (0.0055, 0.0015), (0, 0.002)], 10)
        for i in range(74):                                                        # it peels from its edges and round its screws
            e = r.random()
            x = r.uniform(-W_ / 2 + 0.06, W_ / 2 - 0.06)
            y = (-1 if r.random() < 0.68 else 1) * (H_ / 2 - 0.05 - abs(r.gauss(0, 0.055))) if e < 0.8 else r.uniform(-0.3, 0.3)
            flake(K, x, max(-0.34, min(0.34, y)), r.uniform(0.008, 0.042), r.choice(("OldPaint", "OldWood", "OldPaint")), 0.0010 if e < 0.8 else 0.0024, 100 + i)
    font = "OldStandard-Bold.ttf"
    with K.use(SHOP, 1.5), K.at(M):
        for mat, dx, dy, z in (("SignShade", 0.012, -0.012, 0.0014), ("SignCream", 0.0, 0.0, 0.0018)):
            with K.at(move(-1.28 + dx, 0.045 + dy, z)):
                K.text(mat, "OKAFOR'S", 0.36, z=0.0, font=font, space=1.10, edge=False, res=8, fit=2.75)
        with K.at(move(1.55, 0.150, 0.0018)):
            K.text("SignGold", "NEWS   FOOD   DRINKS", 0.128, z=0.0, font="Carlito-Bold.ttf", space=1.12, edge=False, res=6, fit=2.10)
        with K.at(move(1.55, -0.060, 0.0018)):
            K.text("SignCream", "OFF LICENCE", 0.110, z=0.0, font="Carlito-Bold.ttf", space=1.30, edge=False, res=6)
        with K.at(move(1.55, -0.240, 0.0018)):
            K.text("SignCream", "open six till late, every day", 0.074, z=0.0, font=font, space=1.05, edge=False, res=6, fit=1.7)
        with K.at(move(-1.28, -0.265, 0.0018)):
            K.text("SignGold", "on Dalton Street since 1987", 0.066, z=0.0, font=font, space=1.10, edge=False, res=6)
        for y in (0.045, -0.155):
            K.box("SignGold", (0.60, y - 0.003, 0.0012), (2.50, y + 0.003, 0.0018), 0.0)
    # round the corner, over the shutter of the gable: the fascia there runs from y 0.12 to 4.86 and leans 2.3 degrees
    W_, H_ = 4.70, 0.72
    M = Matrix.Translation((6.222, 2.49, 3.50)) @ Matrix.Rotation(math.radians(2.3), 4, 'Y') @ L.frame((0, 0, 0), (0, 1, 0), Z, (1, 0, 0))
    r = random.Random(11)
    with K.use(SHOP, 1.0), K.at(M):
        K.box("BoardGreen", (-W_ / 2, -H_ / 2, -0.022), (W_ / 2, H_ / 2, 0.0), 0.004)
        for y in (-H_ / 2 + 0.018, H_ / 2 - 0.018):
            for x0, x1 in ((-W_ / 2, 0.35), (0.37, W_ / 2 if y < 0 else 1.96)):
                K.box("BoardGreen", (x0, y - 0.018, -0.002), (x1, y + 0.018, 0.016), 0.005)
        for x in (-W_ / 2 + 0.018, W_ / 2 - 0.018):
            K.box("BoardGreen", (x - 0.018, -H_ / 2 + 0.036, -0.002), (x + 0.018, H_ / 2 - 0.036, 0.016), 0.005)
        for x in (-2.18, -1.08, 0.0, 1.10, 2.18):
            for y in (-0.28, 0.28):
                K.lathe("Steel", (x, y, 0.0), Z, [(0.0065, 0), (0.0055, 0.0015), (0, 0.002)], 10)
        for i in range(56):
            e = r.random()
            x = r.uniform(-W_ / 2 + 0.06, W_ / 2 - 0.06)
            y = (-1 if r.random() < 0.7 else 1) * (H_ / 2 - 0.05 - abs(r.gauss(0, 0.050))) if e < 0.8 else r.uniform(-0.27, 0.27)
            flake(K, x, max(-0.30, min(0.30, y)), r.uniform(0.008, 0.040), r.choice(("OldPaint", "OldWood", "OldPaint")), 0.0010 if e < 0.8 else 0.0024, 300 + i)
    with K.use(SHOP, 1.4), K.at(M):
        for mat, dx, dy, z in (("SignShade", 0.011, -0.011, 0.0014), ("SignCream", 0.0, 0.0, 0.0018)):
            with K.at(move(-0.95 + dx, 0.005 + dy, z)):
                K.text(mat, "OKAFOR'S", 0.34, z=0.0, font=font, space=1.10, edge=False, res=8, fit=2.45)
        with K.at(move(1.37, 0.105, 0.0018)):
            K.text("SignGold", "CORNER SHOP", 0.128, z=0.0, font="Carlito-Bold.ttf", space=1.16, edge=False, res=6, fit=1.62)
        with K.at(move(1.37, -0.135, 0.0018)):
            K.text("SignCream", "papers, groceries, hot drinks", 0.072, z=0.0, font=font, space=1.05, edge=False, res=6, fit=1.62)
        K.box("SignGold", (0.55, -0.022, 0.0012), (2.19, -0.016, 0.0018), 0.0)
    # the street's name on the wall above it
    with K.use(SHOP, 1.6), K.at(L.frame((4.70, -0.016, 4.47), X, Z, (0, -1, 0)), turn(-0.8)):
        K.plate("PlateEnamel", rrect(-0.56, -0.115, 0.56, 0.115, 0.012), t=0.012, b=0.003, lift=0.006)
        for x in (-0.525, 0.525):
            K.lathe("Steel", (x, 0, 0.006), Z, [(0.0085, 0), (0.007, 0.0025), (0, 0.003)], 12)
        with K.at(move(0, 0.026, 0.0068)):
            K.text("Ink", "DALTON STREET", 0.088, z=0.0, font="Carlito-Bold.ttf", space=1.12, edge=False, res=6, fit=0.96)
        with K.at(move(0, -0.070, 0.0068)):
            K.text("OldPaint", "BOROUGH OF GRAYBRIDGE", 0.028, z=0.0, font="Carlito-Bold.ttf", space=1.25, edge=False, res=4)


def news_board(K):
    """Built as it lies: on its back leg, face up, x to its right, y to its head."""
    with K.use(SHOP, 1.25), K.at(move(0, 0, 0.060), turn(2.6, 'X')):
        w, h = 0.320, 0.485
        prof = [(-0.016, -0.012), (0.016, -0.012), (0.016, 0.004), (0.010, 0.013), (-0.016, 0.013)]
        for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
            K.sweep("BoardFrame", [(a[0], a[1], 0), (b[0], b[1], 0)], prof, up=(0, 0, 1))
        for x in (-w, w):
            for y in (-h, h):
                K.box("PlasticBlack", (x - 0.022, y - 0.022, -0.014), (x + 0.022, y + 0.022, 0.015), 0.006)
        K.box("SteelGrey", (-w + 0.012, -h + 0.012, -0.010), (w - 0.012, h - 0.012, -0.002), 0.0)
        # the bill under its sheet, slipped to one side
        with K.at(move(0.012, 0.010, 0.0), turn(-1.6)):
            K.plate("Newsprint", rrect(-0.278, -0.420, 0.278, 0.420, 0.002), t=0.0012, b=0.0, lift=0.0004)
            with K.at(move(0, 0, 0.0008)):
                K.box("OldPaint", (-0.262, 0.318, 0.0), (0.262, 0.402, 0.0004), 0.0)
                with K.at(move(0, 0.360, 0.0006)):
                    K.text("Newsprint", "Graybridge Echo", 0.050, z=0.0, font="OldStandard-Bold.ttf", edge=False, res=5, fit=0.47)
                for i, (t, hh) in enumerate((("CRACKS IN", 0.108), ("LOW BANK:", 0.108), ("COUNCIL", 0.108), ("\"NOT", 0.108), ("WORRIED\"", 0.108))):
                    with K.at(move(0, 0.232 - i * 0.142, 0.0006)):
                        K.text("Ink", t, hh, z=0.0, font="Anton-Regular.ttf", edge=False, res=4, fit=0.50)
    with K.use(SHOP, 0.8):                                                            # the back leg, folded crooked underneath
        for x in (-0.30, 0.31):
            K.box("BoardFrame", (x - 0.014, -0.46, 0.004), (x + 0.014, 0.44, 0.024), 0.003)
        K.box("BoardFrame", (-0.30, -0.45, 0.006), (0.31, -0.42, 0.022), 0.003)
        K.tube("Steel", [(0.30, 0.02, 0.020), (0.20, 0.10, 0.030), (0.27, 0.22, 0.016), (0.24, 0.30, 0.045)], 0.0025, 6, bend=0.04)


# ------------------------------------------------------------------ for td_fire_bake.py
BUILD = {"SM_L2_Bus": bus, "SM_L2_Signal": signal, "SM_L2_ShopSign": shop_sign, "SM_L2_NewsBoard": news_board}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {BUS: 4096, UNDER: 4096, SIG: 2048, SHOP: 4096}
OFFSET = {"SM_L2_Bus": (0.0, 0.0, 0.0), "SM_L2_Signal": (0.0, -9.0, 0.0), "SM_L2_ShopSign": (10.0, -9.0, 0.0), "SM_L2_NewsBoard": (5.0, -10.0, 0.0)}
# it lies on its nearside: the offside faces up, the roof looks north, the wheels south (and it is turned back for the export)
POSE = {"SM_L2_Bus": Matrix.Translation((0.0, 0.0, WD / 2)) @ Matrix.Rotation(math.radians(-90.0), 4, 'X') @ Matrix.Translation((0.0, 0.0, -HT / 2))}
RENAME = {"SM_L2_Signal": {"LensRed": "M_L2_SigRed", "LensAmber": "M_L2_SigAmber", "LensBlue": "M_L2_SigGreen"}}
DROP = ("Undercoat", "FloorRust", "BusGasket")
TOGETHER = True
VIEWS = {"roof": ((3.5, 9.5, 3.2), (-0.3, 0.5, 1.1), 32), "roof2": ((-4.6, 5.0, 1.7), (-1.0, 1.0, 1.2), 34), "under": ((-3.0, -9.5, 2.4), (0.4, -0.8, 1.1), 32), "under2": ((-6.8, -4.6, 1.7), (-3.4, -0.9, 1.0), 34),
         "nose": ((10.2, 3.2, 1.7), (5.2, 0.0, 1.2), 34), "nose2": ((8.4, 0.6, 1.6), (5.6, 0.2, 1.2), 34), "tail": ((-10.0, 2.6, 1.8), (-5.4, 0.0, 1.2), 34), "wheel": ((1.6, -4.2, 1.6), (3.1, -1.0, 1.3), 34),
         "above": ((-3.0, 3.6, 5.6), (0.4, 0.0, 2.0), 36), "signal": ((2.6, -11.0, 2.0), (0.0, -9.0, 2.2), 36), "wait": ((0.45, -9.95, 1.35), (0.0, -9.0, 1.13), 34), "head": ((1.5, -9.8, 2.9), (0.1, -9.0, 2.85), 34),
         "shop": ((12.6, -15.6, 2.0), (13.0, -9.3, 3.6), 30), "shop2": ((14.3, -11.6, 2.4), (13.6, -9.3, 3.7), 34), "news": ((5.2, -11.2, 1.0), (5.0, -10.0, 0.05), 34), "side": ((20.6, -7.6, 2.4), (16.2, -6.5, 3.45), 32)}


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        out.append((n, K))
        counts[n] = sum(len(f) - 2 for f in K.f)
    return out, counts


def arrange(obs):
    for o in obs:
        n = max((m for m in MESHES if o.name.startswith(m)), key=len, default=None)
        if n:
            o.matrix_world = Matrix.Translation(OFFSET[n]) @ POSE.get(n, Matrix.Identity(4))


def sockets():
    return {}


def hulls(name):
    if name == "SM_L2_NewsBoard":
        return [((-0.34, -0.50, 0.0), (0.34, 0.50, 0.085))]
    if name == "SM_L2_Signal":
        return [((-0.06, -0.06, 0.0), (0.06, 0.06, 3.35)), ((-0.32, -0.31, 2.18), (0.32, 0.31, 3.42))]
    if name == "SM_L2_Bus":
        a, b, w = -LN / 2, LN / 2, WD / 2
        return [((a, -w, 0.62), (b, w, 2.72)), ((a + 0.12, -w + 0.12, 2.70), (b - 0.22, w - 0.12, 2.95)), ((-4.70, -0.80, 2.90), (-3.40, 0.80, 3.10)), ((a + 0.05, -w, 0.34), (WX[1] - 0.60, w, 0.64)),
                ((WX[1] + 0.60, -w, 0.34), (WX[0] - 0.60, w, 0.64)), ((WX[0] + 0.60, -w, 0.34), (b, w, 0.64))] + [((x - 0.44, s * 0.70 if s > 0 else -1.23, 0.04), (x + 0.44, 1.23 if s > 0 else -0.70, 0.92)) for x in WX for s in (-1, 1)]
    return []


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "surfaces": sorted({f for _, K in ks for f in K.fm if f not in SURF})}))
