"""THE DROP - what hangs on Low Bank's blocks of flats, built with td_front_kit.py's parts (that script builds and exports these
too). The blocks themselves come from td_kit_halloran_court.py (Halloran Court) and td_city_lowbank.py (flats()); their walls are
bare brick with clean concrete bands, and no block of 1964 has looked like that since 1965. So each gets, in its own space:

  dirt with a reason: runs from both ends of every sill, a film on the bands, streaks under the bands and the coping, damp and
  moss at the foot, salts, soot over the boiler flues, green where an overflow drips, rust under the balcony rails;
  the services: rainwater pipes with their hoppers, soil stacks at the back, flues, vents, air bricks, overflows, cables, dishes;
  the entrance: a concrete canopy with the block's name, its lamp, the entry panel, the notice board, plates, a dry riser;
  life on the balconies: chairs, a bicycle, washing, pots, boxes, a reed screen.

Halloran Court's two halves have a mesh each: the one that stands, with two cracks and their tell-tales on the wall towards the
hole, and the one that leans over it, with its loose things gone (already turned the ten degrees of td_hc_hanging.py). The five
blocks of six storeys each have their own, with a name; the blocks of five storeys share four variants. Nothing here has collision.
"""
import math
import random

import td_front_estate as estate
import td_front_gables as gables
from td_front_kit import MB, PAINT, PAVE, P, STONE, STONE_COL, Frame, bin_bag, cables, camera, enc, lin, pipe, text_mesh, vent
from td_front_houses import air_brick, flue, meter_box

ESTATE, DIRT = "M_Front_Estate", "M_Front_Dirt"          # plates and papers, cut out;  what darkens the wall under it, laid over it like a glaze
GABLE = "M_Front_Gable"                                  # a whole gable end's glaze (td_front_gables.py)
GLAZES = ("soot", "fan", "rust", "moss", "drip", "band", "damp", "crack")
SH = 3.0
FAR = 1.0e6
NAME_FONT = "Carlito-Bold.ttf"
LEAN = math.radians(10.0)       # td_hc_hanging.TILT: the half over the hole leans back on its street-side foot
C = {k: lin(v) for k, v in {"galv": (150, 154, 156), "pvc": (118, 122, 124), "castiron": (44, 46, 48), "reed": (150, 124, 82), "reed2": (118, 96, 62), "tarp": (38, 84, 140), "seat": (206, 206, 198),
                            "board": (164, 132, 92), "denim": (52, 66, 92), "towel": (150, 60, 62), "sheet": (206, 204, 198), "wool": (120, 128, 104), "tyre": (26, 26, 27), "lamp": (206, 204, 190),
                            "gas": (150, 34, 28), "frost": (188, 192, 192)}.items()}


# ------------------------------------------------------------------ pictures on the wall
def sheet(f, name, u0, u1, z0, z1, holes=(), d=0.005, flip=False, head=False):
    """One cell of the sheet laid over the wall, cut out round the openings (nothing may hang in front of a window)."""
    a = estate.uv(name)
    if head:                                                                            # standing on its head
        a = (a[0], a[3], a[2], a[1])
    ua, ub = (a[2], a[0]) if flip else (a[0], a[2])
    rects = [(u0, u1, z0, z1)]
    for h0, h1, g0, g1 in tuple(holes) + ((-FAR, FAR, -FAR, 0.10),):                    # and nothing goes on below the pavement
        out = []
        for p0, p1, q0, q1 in rects:
            if h1 <= p0 + 1e-4 or h0 >= p1 - 1e-4 or g1 <= q0 + 1e-4 or g0 >= q1 - 1e-4:
                out.append((p0, p1, q0, q1))
                continue
            if g0 > q0:
                out.append((p0, p1, q0, g0))
            if g1 < q1:
                out.append((p0, p1, g1, q1))
            lo, hi = max(q0, g0), min(q1, g1)
            if h0 > p0:
                out.append((p0, h0, lo, hi))
            if h1 < p1:
                out.append((h1, p1, lo, hi))
        rects = out
    for p0, p1, q0, q1 in rects:
        if p1 - p0 < 0.012 or q1 - q0 < 0.012:
            continue
        s0, s1 = ua + (ub - ua) * (p0 - u0) / (u1 - u0), ua + (ub - ua) * (p1 - u0) / (u1 - u0)
        t0, t1 = a[1] + (a[3] - a[1]) * (q0 - z0) / (z1 - z0), a[1] + (a[3] - a[1]) * (q1 - z0) / (z1 - z0)
        f.poly(((p0, d, q0), (p1, d, q0), (p1, d, q1), (p0, d, q1)), DIRT if name.rstrip("0123456789") in GLAZES else ESTATE, (1, 1, 1, 0.4), ((s0, t0), (s1, t0), (s1, t1), (s0, t1)))


def hang(f, name, u, top, w, h, holes=(), d=0.005, flip=False):
    sheet(f, name, u - w / 2, u + w / 2, top - h, top, holes, d, flip)


def pic(f, name, u, z, w, h, d, turn=0.0):
    """A plate or a paper centred on (u, z), turned a few degrees."""
    a = estate.uv(name)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    pts = [(u + x * c - y * s, d, z + x * s + y * c) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    f.poly(pts, ESTATE, (1, 1, 1, 0.4), ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])))


def run(f, kind, n, u0, u1, z0, z1, holes, R, w=3.0, d=0.005, head=False):
    """Cells of one kind side by side from u0 to u1, never the same twice running."""
    u, last = u0, -1
    ends = tuple(holes) + ((u1, FAR, -FAR, FAR),)
    while u < u1 - 0.02:
        i = R.choice([k for k in range(n) if k != last])
        sheet(f, "%s%d" % (kind, i), u, u + w, z0, z1, ends, d, R.random() < 0.5, head)
        u, last = u + w, i


def dirt(f, width, st, wins, doors, band, top, R, first=1, heavy=1.0):
    """The weather's marks on one side of a block. wins and doors: (u0, u1, z0, z1); band: (from, to) of a storey's concrete."""
    holes = [tuple(q) for q in wins] + [tuple(q) for q in doors]
    for s in range(first, st):
        run(f, "band", 4, 0.0, width, s * SH + band[0], s * SH + band[1], holes, R, d=0.004)
        k = R.uniform(0.75, 1.0) * heavy
        run(f, "drip", 4, 0.0, width, s * SH + band[0] - 1.05 * k, s * SH + band[0], holes, R)
    run(f, "damp", 3, -0.7, width, top - 1.35, top, list(holes) + [(-FAR, 0.0, -FAR, FAR)], R, d=0.0045, head=True)    # the coping sheds most: the head of the wall is black
    run(f, "drip", 4, 0.0, width, top - 1.20, top, holes, R)
    run(f, "drip", 4, -1.4, width, top - 0.80, top, list(holes) + [(-FAR, 0.0, -FAR, FAR)], R, d=0.0065)
    run(f, "damp", 3, 0.0, width, PAVE - 0.03, PAVE + 0.95, holes, R)
    for a, b, z0, _z1 in wins:                                                          # a sill throws the rain off at its two ends
        for q, side in ((a - 0.045, -1), (b + 0.045, 1)):
            if R.random() < 0.86:
                h = R.uniform(0.7, 1.45) * heavy
                hang(f, "soot%d" % R.randrange(8), q + 0.02 * side, z0 - 0.05, R.uniform(0.28, 0.40), h, holes, 0.0055, R.random() < 0.5)
        if R.random() < 0.35:
            sheet(f, "drip%d" % R.randrange(4), a, b, z0 - 0.50, z0 - 0.06, holes, 0.006)
    for _ in range(int(width * st * SH / 210.0 + R.random())):
        u, w = R.uniform(0.8, width - 0.8), R.uniform(1.8, 3.0)
        z = R.randint(first, st - 1) * SH + band[0]
        sheet(f, "lime%d" % R.randrange(2), u - w / 2, u + w / 2, z - 0.45 * w, z, tuple(holes) + ((-FAR, 0.0, -FAR, FAR), (width, FAR, -FAR, FAR)), 0.007, R.random() < 0.5)


# ------------------------------------------------------------------ services
def rainwater(f, u, top, R, holes=(), z0=PAVE):
    pipe(f, u, z0, top, 0.085, 0.052, enc(C["castiron"], 0.8), hopper=True, shoe=True)
    for k in range(int((top - z0) / 1.83)):                                            # joints that weep: black beside the pipe, green under it
        z = z0 + 0.55 + 1.83 * k
        if R.random() < 0.55:
            hang(f, "soot%d" % R.randrange(8), u + R.uniform(-0.10, 0.10), z, 0.42, R.uniform(0.8, 1.5), holes, 0.0060)
        if R.random() < 0.30:
            hang(f, "moss%d" % R.randrange(2), u + R.uniform(-0.05, 0.05), z, 0.50, R.uniform(0.7, 1.3), holes, 0.0068)
    hang(f, "moss%d" % R.randrange(2), u, z0 + 0.62, 0.62, 0.62, holes, 0.0072)
    hang(f, "soot%d" % R.randrange(8), u, top - 0.25, 0.60, 1.5, holes, 0.0062)


def soil_stack(f, u, top, st, R, holes=()):
    """The bathrooms' stack: a grey pipe the height of the block, a branch into the wall at every floor, a cowl over the roof."""
    c = enc(C["pvc"], 0.7)
    f.cyl((u, 0.10, PAVE), (u, 0.10, top + 0.55), 0.055, PAINT, c, 12, caps=False)
    f.cyl((u, 0.10, top + 0.55), (u, 0.10, top + 0.66), 0.068, PAINT, c, 12)
    for s in range(st):
        z = s * SH
        f.cyl((u, 0.10, z + 1.55), (u, 0.10, z + 1.64), 0.066, PAINT, c, 12)
        f.box(u - 0.11, u + 0.11, 0.0, 0.05, z + 1.57, z + 1.62, PAINT, c, ch=0.004)
        side = 1 if R.random() < 0.5 else -1
        f.tube([(u, 0.10, z + 0.42), (u + 0.16 * side, 0.10, z + 0.52), (u + 0.46 * side, 0.10, z + 0.56), (u + 0.52 * side, 0.09, z + 0.57), (u + 0.54 * side, 0.0, z + 0.57)], 0.050, PAINT, c, 10)
        w = u - 0.30 * side                                                            # the basin's waste, into a small hopper of its own
        f.tube([(w, 0.0, z + 0.78), (w, 0.07, z + 0.775), (w + 0.03 * side, 0.09, z + 0.74), (u - 0.05 * side, 0.10, z + 0.60)], 0.021, PAINT, enc(P["plastic"], 0.7), 8)
        hang(f, "soot%d" % R.randrange(8), u + 0.20 * side, z + 0.48, 0.40, 1.0, holes, 0.0060)


def overflow(f, u, z, R, holes=()):
    w = enc(P["plastic"], 0.8)
    f.tube([(u, 0.0, z), (u, 0.15, z - 0.004), (u, 0.168, z - 0.016), (u, 0.17, z - 0.05)], 0.0115, PAINT, w, 8, caps=True)
    if R.random() < 0.75:
        hang(f, "moss%d" % R.randrange(2), u, z - 0.05, R.uniform(0.40, 0.62), R.uniform(1.0, 2.1), holes, 0.0070)
        hang(f, "soot%d" % R.randrange(8), u, z - 0.05, 0.34, 1.2, holes, 0.0064)


def boiler(f, u, z, R, holes=()):
    flue(f, u, z)
    sheet(f, "fan%d" % R.randrange(2), u - 0.40, u + 0.40, z - 0.02, z + 0.78, holes, 0.0066, R.random() < 0.5)
    hang(f, "soot%d" % R.randrange(8), u + 0.02, z - 0.05, 0.26, 0.7, holes, 0.0060)


def dish(f, u, d, z, R, turn=0.35):
    """An offset dish on its arm, looking up to the south-south-east like every dish in Britain; u, d, z: its bracket."""
    g, w = enc(C["galv"], 0.6), enc(P[R.choice(("grey", "charcoal", "grey", "putty"))], 0.65)
    f.box(u - 0.06, u + 0.06, d, d + 0.012, z - 0.10, z + 0.10, PAINT, g, ch=0.003)
    f.tube([(u, d, z), (u, d + 0.16, z), (u, d + 0.18, z + 0.03), (u, d + 0.18, z + 0.20)], 0.018, PAINT, g, 8, caps=True)
    ax = (math.sin(turn) * 0.94, math.cos(turn) * 0.94, 0.342)                         # where it looks: u, d, z
    e1 = (math.cos(turn), -math.sin(turn), 0.0)
    e2 = (-ax[2] * math.sin(turn), -ax[2] * math.cos(turn), 0.94)
    c = (u + 0.06 * math.sin(turn), d + 0.24, z + 0.24)

    def at(r, a, back=0.0):
        q = 0.085 * (r / 0.26) ** 2 - back
        x, y = r * math.cos(a), 1.10 * r * math.sin(a)
        return tuple(c[i] + e1[i] * x + e2[i] * y + ax[i] * q for i in range(3))
    n = 20
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for r0, r1 in ((0.0, 0.09), (0.09, 0.18), (0.18, 0.26)):
            front = [at(r0, a0), at(r1, a0), at(r1, a1), at(r0, a1)] if r0 else [at(0, 0), at(r1, a0), at(r1, a1)]
            f.poly(front, PAINT, w, smooth=True)
            f.poly([at(r, a, 0.012) for r, a in (((r1, a0), (r0, a0), (r0, a1), (r1, a1)) if r0 else ((r1, a0), (0, 0), (r1, a1)))], PAINT, w, smooth=True)
        f.poly([at(0.26, a0), at(0.26, a0, 0.012), at(0.26, a1, 0.012), at(0.26, a1)], PAINT, w)
    foot, lnb = at(0.26, -math.pi / 2), tuple(c[i] + ax[i] * 0.32 - e2[i] * 0.14 for i in range(3))
    f.tube([foot, lnb], 0.010, PAINT, g, 6)
    f.cyl(lnb, tuple(lnb[i] - ax[i] * 0.09 + e2[i] * 0.03 for i in range(3)), 0.026, PAINT, enc(P["plastic"], 0.6), 10)
    return foot


def coax(f, u, z0, z1, R, d=0.008, col="black"):
    """A cable clipped down a wall, never quite straight."""
    pts, z = [], z1
    while z > z0:
        pts.append((u + R.uniform(-0.012, 0.012), d, z))
        z -= R.uniform(0.35, 0.8)
    pts.append((u, d, z0))
    f.tube(pts, 0.0045, PAINT, enc(P[col], 0.6), 4)


def bulkhead(f, u, z, d=0.0):
    """An oval lamp in a cast ring with a guard, one of a thousand."""
    k, g = enc(P["black"], 0.7), enc(C["lamp"], 0.5)
    ring = lambda a, b, dd: [(u + a * math.cos(2 * math.pi * i / 20), dd, z + b * math.sin(2 * math.pi * i / 20)) for i in range(20)]          # noqa: E731
    outer, lip, glass, crown = ring(0.15, 0.10, d), ring(0.145, 0.095, d + 0.055), ring(0.118, 0.070, d + 0.055), ring(0.07, 0.040, d + 0.088)
    for i in range(20):
        j = (i + 1) % 20
        f.poly((outer[i], outer[j], lip[j], lip[i]), PAINT, k)
        f.poly((lip[i], lip[j], glass[j], glass[i]), PAINT, k)
        f.poly((glass[i], glass[j], crown[j], crown[i]), PAINT, g, smooth=True)
    f.poly(crown, PAINT, g)
    for q in (-0.04, 0.04):
        f.tube([(u + q, d + 0.05, z - 0.085), (u + q, d + 0.10, z - 0.04), (u + q, d + 0.10, z + 0.04), (u + q, d + 0.05, z + 0.085)], 0.005, PAINT, k, 5)


# ------------------------------------------------------------------ the way in
def entrance(f, a, b, head, R, name=None, plate="block0", deep=1.10, notice=True, panel=True):
    """A canopy with the block's name on its edge, a lamp, the entry panel, the notice board and the number plate round a door."""
    c0, c1, z0, z1 = a - 0.45, b + 0.45, head + 0.13, head + 0.37
    f.box(c0, c1, 0.0, deep, z0, z1, STONE, STONE_COL, ch=0.012)
    f.box(c0 + 0.04, c1 - 0.04, 0.0, deep - 0.05, z1, z1 + 0.012, PAINT, enc(P["charcoal"], 0.9))      # felt on top
    run(f, "band", 4, c0 + 0.012, c1 - 0.012, z0 + 0.012, z1 - 0.012, (), R, d=deep + 0.003)
    for g in (Frame(f.mb, f.P(c0, 0.0, 0.0), f.n), Frame(f.mb, f.P(c1, deep, 0.0), -f.n)):              # its cheeks are as dirty as its face
        sheet(g, "band%d" % R.randrange(4), 0.0, deep, z0 + 0.012, z1 - 0.012, (), 0.003)
    if name:
        h, zl = 0.135, (z0 + z1) / 2 - 0.0675
        text_mesh(f, name, NAME_FONT, h, (a + b) / 2, zl, deep, 0.018, enc(P["white"], 0.75), wmax=c1 - c0 - 0.25)
        for _ in range(6):
            hang(f, "rust%d" % R.randrange(4), R.uniform(c0 + 0.3, c1 - 0.3), zl + 0.02, 0.045, zl + 0.01 - z0, (), deep + 0.0045)
    bulkhead(f, a - 0.24, 2.28)
    q = b + 0.20                                                                                        # the entry panel, in its steel box
    f.box(q - 0.135, q + 0.135, 0.0, 0.034, 1.12, 1.62, PAINT, enc(P["steel"], 0.55), ch=0.006)
    if panel:
        pic(f, "entry", q, 1.37, 0.25, 0.458, 0.0355)
    else:                                                                                               # its plate has sprung off: the wires show
        f.quad(q - 0.11, q + 0.11, 1.15, 1.59, 0.0345, PAINT, enc(P["black"], 0.3))
        for i in range(7):
            u, z = q - 0.08 + 0.026 * i, R.uniform(1.28, 1.5)
            f.tube([(u, 0.035, z), (u + R.uniform(-0.03, 0.03), 0.075, z - 0.05), (u + R.uniform(-0.05, 0.05), 0.06, z - R.uniform(0.12, 0.30))], 0.0022, PAINT, enc(P[R.choice(("red", "blue", "mustard", "white", "green"))], 0.3), 4)
    if plate:
        pic(f, plate, b + 0.36, 2.10, 0.50, 0.25, 0.010)
        f.box(b + 0.11, b + 0.61, 0.0, 0.009, 1.975, 2.225, PAINT, enc(P["black"], 0.7))
    if notice:                                                                                          # behind scratched plastic, in an aluminium frame
        q = a - 0.86
        f.box(q - 0.33, q + 0.33, 0.0, 0.030, 1.08, 1.98, PAINT, enc(P["alu"], 0.55))
        f.rim(q - 0.33, q + 0.33, 1.08, 1.98, 0.030, 0.030, 0.022, PAINT, enc(P["alu"], 0.55), ch=0.003)
        pic(f, "notice", q, 1.53, 0.60, 0.84, 0.0315)
        hang(f, "soot%d" % R.randrange(8), q - 0.30, 1.08, 0.20, 0.7, (), 0.0060)
        hang(f, "soot%d" % R.randrange(8), q + 0.30, 1.08, 0.20, 0.6, (), 0.0060)


def dry_riser(f, u, z, R):
    c = enc(P["red"], 0.75)
    f.box(u - 0.30, u + 0.30, 0.0, 0.022, z, z + 0.44, PAINT, c, ch=0.004)
    f.rim(u - 0.30, u + 0.30, z, z + 0.44, 0.022, 0.030, 0.012, PAINT, c, ch=0.003)
    pic(f, "riser", u, z + 0.22, 0.30, 0.30, 0.0245)
    f.box(u + 0.215, u + 0.245, 0.022, 0.040, z + 0.19, z + 0.25, PAINT, enc(P["steel"], 0.6), ch=0.003)
    for q in (u - 0.27, u + 0.24):
        hang(f, "rust%d" % R.randrange(4), q, z, 0.13, R.uniform(0.25, 0.42), (), 0.0066)


# ------------------------------------------------------------------ life on the balconies: u, d on the floor at z
def hoop(f, u, d, z, r, th, col, turn=0.0, n=20, k=5):
    c, s = math.cos(turn), math.sin(turn)
    f.tube([(u + r * math.cos(a) * c, d + r * math.cos(a) * s, z + r * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n + 1))], th, PAINT, col, k)


def bicycle(f, u, d, z, R, side=1):
    """Leaning on the rail or the wall, tyres flat since the summer."""
    col, k, st = enc(P[R.choice(("red", "blue", "green", "black", "teal", "mustard"))], 0.6), enc(C["tyre"], 0.8), enc(P["steel"], 0.5)
    q = lambda x, y, zz: (u + side * x, d + y, z + zz)                                                  # noqa: E731
    for x in (0.0, 1.02):
        hoop(f, u + side * x, d, z + 0.335, 0.325, 0.017, k)
        hoop(f, u + side * x, d, z + 0.335, 0.300, 0.008, st, k=4)
        for i in range(9):
            a = 2 * math.pi * i / 9 + 0.2
            f.tube([q(x, 0.012 * (-1) ** i, 0.335), q(x + 0.30 * math.cos(a), 0.0, 0.335 + 0.30 * math.sin(a))], 0.0016, PAINT, st, 3)
        f.cyl(q(x, -0.04, 0.335), q(x, 0.04, 0.335), 0.018, PAINT, st, 8)
    bb, top, h0, h1 = (0.43, 0.29), (0.30, 0.82), (0.895, 0.70), (0.860, 0.86)
    for (a, b, r) in ((bb, top, 0.015), (bb, h0, 0.018), ((0.31, 0.77), h1, 0.015), (h0, h1, 0.019), ((0.0, 0.335), bb, 0.010), ((0.0, 0.335), (0.315, 0.75), 0.008), (h0, (1.02, 0.335), 0.012)):
        f.tube([q(a[0], 0, a[1]), q(b[0], 0, b[1])], r, PAINT, col, 7, caps=True)
    f.tube([q(0.30, 0, 0.80), q(0.285, 0, 0.90)], 0.012, PAINT, st, 6)
    f.box(min(u + side * 0.16, u + side * 0.42), max(u + side * 0.16, u + side * 0.42), d - 0.06, d + 0.06, z + 0.90, z + 0.945, PAINT, enc(P["black"], 0.5), ch=0.015, skip="")
    f.tube([q(0.86, 0, 0.86), q(0.85, 0, 0.97)], 0.012, PAINT, st, 6)
    f.tube([q(0.80, -0.29, 0.98), q(0.88, -0.18, 0.985), q(0.88, 0.18, 0.985), q(0.80, 0.29, 0.98)], 0.011, PAINT, st, 6, caps=True)
    hoop(f, u + side * 0.43, d + 0.03, z + 0.29, 0.09, 0.005, st, n=16, k=4)
    f.tube([q(0.43, -0.05, 0.29), q(0.52, -0.06, 0.16)], 0.008, PAINT, st, 5)


def garden_chair(f, u, d, z, R, col=None, turn=1):
    """The white plastic chair, gone grey and green."""
    c = col or enc(C["seat"], 0.95)
    f.box(u - 0.22, u + 0.22, d - 0.21, d + 0.21, z + 0.40, z + 0.425, PAINT, c, ch=0.01, skip="")
    back = d - 0.21 * turn
    for i in range(5):
        q = u - 0.185 + 0.0925 * i
        f.poly(((q - 0.030, back, z + 0.43), (q + 0.030, back, z + 0.43), (q + 0.030, back - 0.09 * turn, z + 0.84), (q - 0.030, back - 0.09 * turn, z + 0.84)), PAINT, c)
        f.poly(((q + 0.030, back - 0.006, z + 0.43), (q - 0.030, back - 0.006, z + 0.43), (q - 0.030, back - 0.09 * turn - 0.006, z + 0.84), (q + 0.030, back - 0.09 * turn - 0.006, z + 0.84)), PAINT, c)
    f.tube([(u - 0.23, back, z + 0.42), (u - 0.235, back - 0.09 * turn, z + 0.86), (u + 0.235, back - 0.09 * turn, z + 0.86), (u + 0.23, back, z + 0.42)], 0.019, PAINT, c, 7)
    for sx in (-1, 1):
        f.tube([(u + sx * 0.205, d - 0.20, z + 0.41), (u + sx * 0.235, d - 0.25, z)], 0.017, PAINT, c, 6)
        f.tube([(u + sx * 0.205, d + 0.20, z + 0.41), (u + sx * 0.235, d + 0.24, z)], 0.017, PAINT, c, 6)
        f.tube([(u + sx * 0.235, back, z + 0.62), (u + sx * 0.25, d + 0.17 * turn, z + 0.62), (u + sx * 0.225, d + 0.20 * turn, z + 0.41)], 0.016, PAINT, c, 6)


def cloth(f, u0, u1, d, top, drop, col, R, wave=0.02, gap=0.008):
    """Washing over a rail: both of its sides, a little creased."""
    n, p = 6, R.uniform(0, 6)
    for sgn, k in ((1, 1.0), (-1, R.uniform(0.7, 1.0))):
        for i in range(n):
            for j in range(3):
                g = []
                for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    x, y = a / n, b / 3.0
                    g.append((u0 + (u1 - u0) * x, d + sgn * (gap + 0.030 * y) + wave * y * math.sin(x * 9.0 + p + sgn), top - drop * k * y))
                for q in (g, list(reversed(g))):
                    f.poly(q, PAINT, col, smooth=True)


def airer(f, u, d, z, R, w=0.9):
    m = enc(P["plastic"], 0.6)
    top = z + 0.98
    for x in (u - w / 2, u + w / 2):
        f.tube([(x, d - 0.26, z), (x, d + 0.24, top)], 0.008, PAINT, m, 5)
        f.tube([(x, d + 0.26, z), (x, d - 0.24, top)], 0.008, PAINT, m, 5)
    rails = [(-0.24, top), (0.24, top), (-0.12, z + 0.72), (0.12, z + 0.72), (0.0, top - 0.02)]
    for dd, zz in rails:
        f.tube([(u - w / 2, d + dd, zz), (u + w / 2, d + dd, zz)], 0.006, PAINT, m, 5)
    for dd, zz in rails:
        x = u - w / 2 + 0.03
        while x < u + w / 2 - 0.15:
            k = min(R.choice((0.12, 0.28, 0.42, 0.42)), u + w / 2 - 0.03 - x)
            if R.random() < 0.75 and k > 0.08:
                col = enc(C[R.choice(("denim", "towel", "sheet", "sheet", "wool"))] if R.random() < 0.7 else P[R.choice(("navy", "sky", "pink", "charcoal", "mustard"))], 0.3)
                cloth(f, x, x + k, d + dd, zz + 0.007, R.uniform(0.28, 0.62) if k > 0.2 else 0.20, col, R)
            x += k + 0.03


def bush(f, u, d, z, r, h, R, kind=None):
    """A small plant: stems and a few dozen leaves; heather, a geranium past its best, box, or only the dead stems."""
    kind = kind or R.choice(("box", "box", "geranium", "heather", "dead"))
    cols = {"box": ("leaf", "leaf", "leaf2"), "geranium": ("leaf2", "leaf", "brown"), "heather": ("leaf", "brown", "pink"), "dead": ("brown", "oldply", "soil")}[kind]
    for _ in range(7):
        a, q = R.uniform(0, 6.28), R.uniform(0.3, 0.9) * r
        f.tube([(u, d, z), (u + 0.5 * q * math.cos(a), d + 0.5 * q * math.sin(a), z + 0.45 * h), (u + q * math.cos(a), d + q * math.sin(a), z + h * R.uniform(0.7, 1.0))], 0.0022, PAINT, enc(P["brown"], 0.8), 3)
    for _ in range(22 if kind == "dead" else 64):
        a, e, q = R.uniform(0, 6.28), R.uniform(-0.2, 1.45), r * R.uniform(0.45, 1.0) ** 0.6
        x, y, zz = u + q * math.cos(a) * math.cos(e), d + q * math.sin(a) * math.cos(e), z + 0.42 * h + 0.58 * h * math.sin(max(e, -0.2)) * R.uniform(0.7, 1.0)
        s, t, k = R.uniform(0.010, 0.022) * (1.6 if kind == "geranium" else 1.0), R.uniform(0, 6.28), R.uniform(-0.6, 0.9)
        dx, dy = math.cos(t) * s, math.sin(t) * s
        tip = (x + 1.6 * dx, y + 1.6 * dy, zz + k * s * 1.5)
        c = enc(tuple(v * R.uniform(0.55, 1.15) for v in P[R.choice(cols)]), 0.4)
        for q4 in (((x, y, zz), (x + dx + dy * 0.55, y + dy - dx * 0.55, zz + k * s), tip, (x + dx - dy * 0.55, y + dy + dx * 0.55, zz + k * s)),):
            f.poly(q4, PAINT, c, smooth=True)
            f.poly(tuple(reversed(q4)), PAINT, c, smooth=True)


def pot(f, u, d, z, R, big=False):
    s = R.uniform(0.9, 1.2) * (1.6 if big else 1.0)
    f.cyl((u, d, z), (u, d, z + 0.17 * s), 0.065 * s, PAINT, enc(P[R.choice(("terracotta", "terracotta", "charcoal", "green", "white"))], 0.8), 14, r2=0.092 * s)
    f.cyl((u, d, z + 0.155 * s), (u, d, z + 0.158 * s), 0.084 * s, PAINT, enc(P["soil"], 0.9), 14)
    bush(f, u, d, z + 0.15 * s, 0.13 * s, R.uniform(0.22, 0.38) * s * (1.5 if big else 1.0), R)


def reed_screen(f, u0, u1, d, z0, z1, R):
    """Reeds wired side by side along the rail, sagging where a wire has gone."""
    n, w = int((u1 - u0) / 0.021), 0.021
    for i in range(n):
        u, c = u0 + i * w, enc(C[R.choice(("reed", "reed", "reed2"))], R.uniform(0.4, 1.0))
        a, b = z0 + R.uniform(0.0, 0.02), z1 + R.uniform(-0.035, 0.02) - 0.05 * max(0.0, math.sin(i * 0.05 + 1.3)) ** 6
        for (p, q) in (((u, d), (u + w * 0.5, d + 0.008)), ((u + w * 0.5, d + 0.008), (u + w, d))):
            f.poly(((p[0], p[1], a), (q[0], q[1], a), (q[0], q[1], b), (p[0], p[1], b)), PAINT, c)
        f.poly(((u + w, d - 0.001, a), (u, d - 0.001, a), (u, d - 0.001, b), (u + w, d - 0.001, b)), PAINT, c)
    for z in (z0 + 0.15, (z0 + z1) / 2, z1 - 0.15):
        f.tube([(u0, d + 0.011, z), (u1, d + 0.011, z)], 0.0018, PAINT, enc(P["steel"], 0.8), 3)


def tarpaulin(f, u0, u1, d, z0, z1, R, col):
    n, p = 16, R.uniform(0, 6)
    pt = lambda i, y: (u0 + (u1 - u0) * i / n, d + 0.028 * (1 - y) * math.sin(i * 1.7 + p) + 0.012 * math.sin(i * 3.1 + p), z0 + (z1 - z0) * y - 0.03 * (0.5 - 0.5 * math.cos(i * math.pi / 2)) * y)  # noqa: E731
    for i in range(n):
        for y0, y1 in ((0.0, 0.5), (0.5, 1.0)):
            q = [pt(i, y0), pt(i + 1, y0), pt(i + 1, y1), pt(i, y1)]
            f.poly(q, PAINT, col, smooth=True)
            f.poly(list(reversed(q)), PAINT, col, smooth=True)


def chest(f, u, d, z, R):
    c = enc(P[R.choice(("charcoal", "green", "brown", "grey"))], 0.7)
    f.box(u - 0.55, u + 0.55, d - 0.24, d + 0.24, z, z + 0.48, PAINT, c, ch=0.015, skip="")
    for i in range(7):
        q = u - 0.48 + 0.16 * i
        f.box(q, q + 0.02, d + 0.24, d + 0.252, z + 0.03, z + 0.45, PAINT, c)
    f.box(u - 0.57, u + 0.57, d - 0.26, d + 0.26, z + 0.48, z + 0.55, PAINT, c, ch=0.02, skip="")


def boxes(f, u, d, z, R):
    zz = z
    for _ in range(R.randint(1, 3)):
        w, h, q = R.uniform(0.18, 0.26), R.uniform(0.18, 0.34), R.uniform(-0.04, 0.04)
        col = enc(C["board"], 0.9) if R.random() < 0.6 else enc(P[R.choice(("sky", "grey", "red"))], 0.7)
        f.box(u + q - w, u + q + w, d - 0.18, d + 0.18, zz, zz + h, PAINT, col, ch=0.006, skip="")
        zz += h


def gas_bottle(f, u, d, z):
    c = enc(C["gas"], 0.8)
    f.cyl((u, d, z), (u, d, z + 0.46), 0.155, PAINT, c, 18)
    f.cyl((u, d, z + 0.46), (u, d, z + 0.54), 0.155, PAINT, c, 18, r2=0.05)
    f.cyl((u, d, z + 0.54), (u, d, z + 0.62), 0.07, PAINT, c, 12)


def broom(f, u, d, z):
    f.tube([(u, d, z + 0.05), (u + 0.12, 0.03, z + 1.35)], 0.012, PAINT, enc(C["board"], 0.8), 6, caps=True)
    f.box(u - 0.14, u + 0.14, d - 0.03, d + 0.03, z, z + 0.08, PAINT, enc(P["red"], 0.7), ch=0.006, skip="")


def balcony_life(f, u0, w, z, deep, R, solid=False, rail=1.06, much=1.0):
    """u0: the slab's left edge; deep: the inside of the rail; the door is in the middle and stays free."""
    a, b, wall, out = u0 + 0.10, u0 + w - 0.10, 0.16, deep
    kinds = ["bicycle", "chairs", "airer", "chest", "pots", "boxes", "gas", "broom"]
    R.shuffle(kinds)
    left, right = [a, u0 + 0.62], [u0 + w - 0.62, b]
    if solid:
        if R.random() < 0.55 * much:
            k = R.randint(2, 5)
            for i in range(k):
                q = u0 + 0.35 + (w - 0.7) * (i + R.uniform(0.2, 0.8)) / k
                f.box(q - 0.26, q + 0.26, out - 0.02, out + 0.20, z + rail - 0.17, z + rail + 0.005, PAINT, enc(P[R.choice(("terracotta", "green", "charcoal"))], 0.8), ch=0.006, skip="")
                kind = R.choice(("box", "geranium", "geranium", "heather", "dead", "dead"))
                for x in (-0.16, 0.0, 0.16):
                    if R.random() < 0.85:
                        bush(f, q + x + R.uniform(-0.02, 0.02), out + 0.09, z + rail - 0.02, R.uniform(0.09, 0.13), R.uniform(0.13, 0.24), R, kind)
    else:
        r = R.random()
        if r < 0.22:
            reed_screen(f, u0 + 0.06, u0 + w * R.choice((1.0, 1.0, 0.55)) - 0.06, out - 0.03, z + 0.07, z + rail - 0.03, R)
        elif r < 0.36:
            tarpaulin(f, u0 + 0.10, u0 + w * R.choice((0.6, 0.97)), out - 0.05, z + 0.06, z + rail - 0.04, R, enc(C["tarp"] if R.random() < 0.6 else P["green"], 0.7))
    if R.random() < 0.35 * much:                                       # something airing over the rail
        q = u0 + R.uniform(0.3, w - 1.1)
        cloth(f, q, q + R.uniform(0.5, 0.9), out + (0.04 if solid else 0.02), z + rail + 0.012, R.uniform(0.35, 0.7), enc(C[R.choice(("sheet", "towel", "wool", "denim"))], 0.4), R, 0.012, 0.036 if solid else 0.030)
    n = 0
    for kind in kinds:
        if n >= (3 if R.random() < 0.6 else 2) * much:
            break
        if kind == "bicycle" and (left or right):
            q = left or right
            side = 1 if q is left else -1
            bicycle(f, (u0 + 0.40) if side > 0 else (u0 + w - 0.40), out - 0.33, z, R, side)
            n += 1
        elif kind == "chairs" and right:
            garden_chair(f, right[0] + 0.22, wall + 0.42, z, R)
            if R.random() < 0.5:
                garden_chair(f, right[0] + 0.24, wall + 0.44, z + 0.07, R)
            right, n = None, n + 1
        elif kind == "airer":
            airer(f, u0 + w / 2 + R.uniform(-0.4, 0.4), out - 0.36, z, R, R.uniform(0.8, 1.1))
            n += 1
        elif kind == "chest" and left:
            f2 = left[0] + 0.52
            chest(f, f2, wall + 0.12, z, R) if R.random() < 0.5 else boxes(f, left[0] + 0.26, wall + 0.10, z, R)
            left, n = None, n + 1
        elif kind == "pots":
            for _ in range(R.randint(2, 5)):
                pot(f, u0 + R.uniform(0.2, w - 0.2), out - 0.16 + R.uniform(-0.03, 0.03), z, R, R.random() < 0.35)
            n += 1
        elif kind == "boxes" and right:
            boxes(f, right[1] - 0.26, wall + 0.12, z, R)
            right, n = None, n + 1
        elif kind == "gas" and R.random() < 0.4 and left:
            gas_bottle(f, left[0] + 0.18, wall + 0.05, z)
            left, n = None, n + 1
        elif kind == "broom":
            broom(f, u0 + (0.22 if R.random() < 0.5 else w - 0.36), 0.22, z)


def slab_dirt(f, u0, w, z0, z1, deep, R, posts=()):
    """The edge of a balcony's slab: soot, and rust under each post of its rail."""
    sheet(f, "band%d" % R.randrange(4), u0 + 0.01, u0 + w - 0.01, z0 + 0.01, z1 - 0.01, (), deep + 0.003, R.random() < 0.5)
    for q in posts:
        if R.random() < 0.75:
            hang(f, "rust%d" % R.randrange(4), u0 + q, z1 - 0.004, R.uniform(0.05, 0.10), (z1 - z0) - 0.012, (), deep + 0.0040)


def panel_rail(f, a, b, d, z0, z1, R):
    """What holds a balcony's sheet-steel panels: a flat bar along the top, uprights bolted to the slab, and the rust at their feet."""
    c = enc(tuple(q * 0.8 for q in P["slate"]), 0.85)
    f.box(a - 0.012, b + 0.012, d - 0.082, d + 0.016, z1, z1 + 0.022, PAINT, c, skip="", ch=0.004)
    for q in (a, b - 0.05):
        f.box(q, q + 0.05, 0.0, d - 0.06, z1, z1 + 0.022, PAINT, c, skip="bf", ch=0.004)
    n = 4
    for i in range(n):
        q = a + (b - a - 0.05) * i / (n - 1)
        f.box(q, q + 0.05, d, d + 0.012, z0 - 0.10, z1, PAINT, c, skip="bt", ch=0.003)
        for z in (z0 - 0.05, z0 + 0.22, z1 - 0.10):
            f.cyl((q + 0.025, d + 0.010, z), (q + 0.025, d + 0.021, z), 0.010, PAINT, enc(P["rust"] if R.random() < 0.5 else P["steel"], 0.9), 6)
        if R.random() < 0.7:
            hang(f, "rust%d" % R.randrange(4), q + 0.025, z0 - 0.05, R.uniform(0.07, 0.12), 0.10, (), d + 0.0135)
        if R.random() < 0.6:
            hang(f, "rust%d" % R.randrange(4), q + 0.025 + R.uniform(-0.03, 0.03), z0 + 0.21, R.uniform(0.05, 0.10), R.uniform(0.12, 0.20), (), d + 0.0032)


def grille(f, a, b, z0, z1, R):
    """Bars over a ground-floor window, painted white once."""
    c, d = enc(P[R.choice(("white", "white", "cream", "black"))], 0.8), 0.045
    f.rim(a - 0.05, b + 0.05, z0 - 0.02, z1 + 0.05, d, 0.022, 0.012, PAINT, c, ch=0.002)
    n = 8
    for i in range(1, n):
        q = a - 0.05 + (b - a + 0.10) * i / n
        f.box(q - 0.006, q + 0.006, d, d + 0.012, z0, z1 + 0.03, PAINT, c, skip="tu")
    for z in ((z0 * 2 + z1) / 3, (z0 + z1 * 2) / 3):
        f.box(a - 0.03, b + 0.03, d - 0.004, d + 0.016, z, z + 0.014, PAINT, c, skip="lr")
    for q in (a - 0.045, b + 0.030):
        for z in (z0 + 0.10, z1 - 0.12):
            f.box(q, q + 0.015, 0.0, d, z, z + 0.022, PAINT, c, skip="b")
            hang(f, "rust%d" % R.randrange(4), q + 0.008, z, 0.07, R.uniform(0.15, 0.35), (), 0.0068)


# ------------------------------------------------------------------ Halloran Court
HC_TOP = 18.98                  # under the parapet's coping
HC_BAND = (0.0, 0.25)


def hc_bay(i):
    return 0.3 + 3.0 * i


def hc_win(i, s):
    return (hc_bay(i) + 0.9, hc_bay(i) + 2.1, s * SH + 1.15, s * SH + 2.65)


def hc_front(f, R, lean=False):
    """The street side, six bays by six storeys: the same for the half that stands and the half that leans over the hole. There
    everything loose on the balconies has slid or gone, three letters are down, and the entry panel has sprung."""
    W, st, top, bay = 18.6, 6, HC_TOP, hc_bay
    wins = [hc_win(i, s) for i in range(6) for s in range(st) if not (i == 2 and s == 0) and not (i in (1, 4) and s > 0)]
    doors = [(bay(2) + 0.7, bay(2) + 2.3, 0.0, 2.65)] + [(bay(i) + 0.6, bay(i) + 2.4, s * SH + 0.25, s * SH + 2.45) for i in (1, 4) for s in range(1, st)]
    holes = wins + doors
    dirt(f, W, st, wins, doors, HC_BAND, top, R)
    for u in (0.42, 9.42, 18.18):
        rainwater(f, u, top - 0.55, R, holes)
    for i in (1, 4):
        for s in range(1, st):
            z = s * SH
            slab_dirt(f, bay(i), 3.0, z + 0.02, z + 0.20, 1.40, R, (0.03, 1.5, 2.97))
            if lean:
                slid_life(f, bay(i), 3.0, z + 0.20, 1.33, R)
            else:
                balcony_life(f, bay(i), 3.0, z + 0.20, 1.33, R, much=1.0 if s < 5 else 0.7)
            for q in (bay(i) + 0.02, bay(i) + 2.98):                                                    # what the slab's ends let run down the wall
                hang(f, "soot%d" % R.randrange(8), q, z + 0.02, 0.40, 1.3, holes, 0.0060)
            if R.random() < 0.6:
                q = bay(i) + (0.30 if R.random() < 0.5 else 2.70)
                vent(f, q, z + 2.45, 0.0, 0.18, enc(P["plastic"], 0.8))
                hang(f, "soot%d" % R.randrange(8), q, z + 2.36, 0.22, 0.6, holes, 0.0062)
    homes = ((0, 0), (0, 2), (0, 3), (0, 5), (3, 1), (3, 2), (3, 4), (5, 0), (5, 1), (5, 3), (5, 4), (2, 1), (2, 3), (2, 4))       # a boiler in every kitchen that has one
    for i, s in homes if not lean else ((0, 1), (0, 2), (0, 4), (3, 0), (3, 3), (3, 4), (5, 2), (5, 3), (5, 5), (2, 2), (2, 5)):
        boiler(f, bay(i) + (0.52 if i != 0 else 2.52), s * SH + 2.10, R, holes)
    for i in (0, 2, 3, 5):
        for s in range(st):
            if (i, s) not in ((2, 0), (3, 0)):
                air_brick(f, bay(i) + (2.62 if i in (2, 3) else 0.50), s * SH + 0.42, R)
    for i, s in ((0, 1), (3, 3), (5, 5), (2, 2), (5, 2)) if not lean else ((0, 3), (3, 1), (5, 4), (2, 4)):
        overflow(f, bay(i) + 2.45, s * SH + 2.62, R, holes)
    for i, s, side in ((0, 4, 1), (3, 5, 1), (5, 2, -1), (2, 5, -1)) if not lean else ((0, 5, 1), (5, 1, -1), (3, 2, 1)):
        u, z = bay(i) + (2.55 if side > 0 else 0.42), s * SH + 1.70
        dish(f, u, 0.0, z, R)
        coax(f, u + 0.03, z - R.uniform(0.6, 1.0), z - 0.05, R, col="black" if R.random() < 0.6 else "white")
    for i, s in ((1, 2), (4, 4)) if not lean else ((4, 3),):                                            # and some on the balconies' rails
        dish(f, bay(i) + 2.55, 1.37, s * SH + 1.02, R)
    entrance(f, bay(2) + 0.7, bay(2) + 2.3, 2.65, R, "HALLORAN COURT" if not lean else "HALLO  AN  CO  RT", "block0" if not lean else "block1", panel=not lean)
    dry_riser(f, 2.98, 0.50, R)
    for k in range(3):
        meter_box(f, 11.83 + 0.46 * k, R)
    pic(f, "noball", 15.32, 2.12, 0.50, 0.35, 0.010)
    f.box(15.07, 15.57, 0.0, 0.009, 1.945, 2.295, PAINT, enc(P["steel"], 0.7))
    for q in (15.10, 15.54):
        hang(f, "rust%d" % R.randrange(4), q, 1.95, 0.10, R.uniform(0.3, 0.5), holes, 0.0066)
    camera(f, 0.90, 3.55, 0.0, 1)
    cables(f, 0.55, 9.25, 2.93, 0.0, R, 3)
    cables(f, 9.60, 18.0, 2.93, 0.0, R, 2)
    for u, s in ((9.555, 5), (9.58, 4), (9.605, 3), (0.60, 5), (17.98, 4)):
        coax(f, u, 2.95, s * SH + 0.5, R, col=R.choice(("black", "white", "grey")))
    crack(f, "crack1", 16.90, 3.45, holes)
    if lean:
        crack(f, "crack0", 11.55, 0.55, holes)
        crack(f, "crack0", 1.10, 6.45, holes, flip=True)
        crack(f, "crack1", 8.55, 9.40, holes)
        crack(f, "crack0", 14.35, 12.5, holes, flip=True)


def crack(f, name, u0, z0, holes, flip=False, gauge=None, gu=0.5, gz=0.5):
    sheet(f, name, u0, u0 + 1.333, z0, z0 + 2.333, holes, 0.0085, flip)
    if gauge:
        pic(f, gauge, u0 + 1.333 * gu, z0 + 2.333 * gz, 0.42, 0.1575, 0.011, 2.0)


def slid_life(f, u0, w, z, deep, R):
    """After the drop: what was tied on is still there, what was not lies in a heap against the wall."""
    r = R.random()
    if r < 0.18:
        reed_screen(f, u0 + 0.06, u0 + w * R.choice((1.0, 0.55)) - 0.06, deep - 0.03, z + 0.05, z + R.choice((0.98, 0.72)), R)
    elif r < 0.36:
        tarpaulin(f, u0 + 0.10, u0 + w * R.choice((0.6, 0.97)), deep - 0.05, z + 0.06, z + 1.0, R, enc(C["tarp"] if R.random() < 0.6 else P["green"], 0.7))
    if R.random() < 0.45:
        boxes(f, u0 + R.choice((0.36, w - 0.36)), 0.20, z, R)
    if R.random() < 0.35:                                                                               # a chair on its back
        c, u = enc(C["seat"], 0.95), u0 + w - 0.75
        f.box(u - 0.22, u + 0.22, 0.10, 0.125, z + 0.02, z + 0.44, PAINT, c, ch=0.01, skip="")
        for sx in (-1, 1):
            for zz in (z + 0.05, z + 0.41):
                f.tube([(u + 0.2 * sx, 0.12, zz), (u + 0.235 * sx, 0.52, zz + 0.03)], 0.017, PAINT, c, 6)


def court():
    """The half that stands: 18.6 x 12.6 m, its corner on the pavement at (0, 0)."""
    R = random.Random(1964)
    mb = MB("SM_Front_Court")
    W, D, st, top = 18.6, 12.6, 6, HC_TOP
    east, west, back = Frame(mb, (W, 0, 0), (0, 1, 0)), Frame(mb, (0, D, 0), (0, -1, 0)), Frame(mb, (W, D, 0), (-1, 0, 0))
    bay, win = hc_bay, hc_win
    hc_front(Frame(mb, (0, 0, 0), (1, 0, 0)), R)
    # the wall towards the hole is solid in the middle, and that is where it has cracked
    side_wins = [win(i, s) for i in (0, 3) for s in range(st)]
    for f in (east, west):
        dirt(f, D, st, side_wins, [], HC_BAND, top, R)
        rainwater(f, 6.3 if f is west else 9.55, top - 0.55, R, side_wins)
        for i, s in ((0, 1), (3, 2), (3, 4), (0, 3), (0, 5)):
            boiler(f, bay(i) + (2.55 if i == 0 else 0.48), s * SH + 2.10, R, side_wins)
        for s in range(st):
            air_brick(f, bay(1) + 0.5, s * SH + 0.42, R)
            air_brick(f, bay(2) + 2.4, s * SH + 0.42, R)
        overflow(f, bay(1) + 0.9, 2 * SH + 2.6, R, side_wins)
        overflow(f, bay(2) + 1.3, 4 * SH + 2.6, R, side_wins)
        cables(f, 0.4, D - 0.4, 2.93, 0.0, R, 2)
    crack(east, "crack0", 4.55, 0.36, side_wins, gauge="gauge0", gu=0.52, gz=0.55)
    crack(east, "crack1", 6.65, 3.55, side_wins, gauge="gauge1", gu=0.60, gz=0.42)
    pic(west, "cctv", 11.6, 2.45, 0.30, 0.42, 0.010)
    west.box(11.45, 11.75, 0.0, 0.009, 2.24, 2.66, PAINT, enc(P["steel"], 0.7))
    camera(west, 12.25, 3.6, 0.0, -1)
    # the back: bathrooms
    bwins = [win(i, s) for i in range(6) for s in range(st)]
    dirt(back, W, st, bwins, [], HC_BAND, top, R)
    for i in (1, 3, 5):
        soil_stack(back, bay(i), 19.08, st, R, bwins)
    for i in (2, 4):
        rainwater(back, bay(i), top - 0.55, R, bwins)
    for i in range(6):
        for s in range(st):
            if R.random() < 0.55:
                vent(back, bay(i) + 2.45, s * SH + 2.45, 0.0, 0.16, enc(P["plastic"], 0.8))
            if R.random() < 0.30:
                overflow(back, bay(i) + 0.62, s * SH + 2.60, R, bwins)
            if R.random() < 0.45:
                boiler(back, bay(i) + 2.52, s * SH + 1.65, R, bwins)
    return mb


def hanging():
    """The half over the hole, built upright like the other and then turned with it. Its sides are whole for 6.3 m; its back is gone."""
    R = random.Random(2026)
    mb = MB("SM_Front_Hanging")
    W, D, st, top = 18.6, 6.3, 6, HC_TOP
    hc_front(Frame(mb, (0, 0, 0), (1, 0, 0)), R, lean=True)
    for f, east in ((Frame(mb, (W, 0, 0), (0, 1, 0)), True), (Frame(mb, (0, D, 0), (0, -1, 0)), False)):
        b0 = 0.0 if east else D                                                                         # u of the street corner
        at = lambda y: y if east else D - y                                                             # noqa: E731
        w = [(min(at(1.2), at(2.4)), max(at(1.2), at(2.4)), s * SH + 1.15, s * SH + 2.65) for s in range(st)]
        dirt(f, D, st, w, [], HC_BAND, top, R)
        pipe(f, at(4.9), 7.4, top - 0.55, 0.085, 0.052, enc(C["castiron"], 0.8), hopper=True, shoe=False)          # the lower lengths went with the ground
        for z in (8.0, 11.6, 15.3):
            hang(f, "soot%d" % R.randrange(8), at(4.9), z, 0.45, 1.6, w, 0.0062)
        for s in (0, 2, 3, 5) if east else (1, 2, 4):
            boiler(f, at(2.92), s * SH + 2.10, R, w)
        for s in range(st):
            air_brick(f, at(0.62), s * SH + 0.42, R)
        overflow(f, at(3.7), 3 * SH + 2.6, R, w)
        cables(f, 0.3, D - 0.9, 2.93, 0.0, R, 2)
        for z, y, name, fl in ((0.45, 3.2, "crack0", False), (3.40, 4.3, "crack1", False), (6.55, 3.1, "crack1", True), (9.5, 4.2, "crack0", False), (12.6, 3.4, "crack0", True)):
            crack(f, name, min(at(y), at(y + 1.333)), z, w, flip=fl if east else not fl)
        if east:
            pic(f, "cctv", b0 + 0.62, 2.45, 0.30, 0.42, 0.010)
            f.box(0.47, 0.77, 0.0, 0.009, 2.24, 2.66, PAINT, enc(P["steel"], 0.7))
    c, s = math.cos(LEAN), math.sin(LEAN)
    for v in mb.v:                                                                                      # the texture's places were taken upright, so they stay with the bricks
        v.y, v.z = v.y * c + v.z * s, -v.y * s + v.z * c
    return mb


# ------------------------------------------------------------------ the city's flats (td_city_lowbank.flats())
def block(name, bays, st, D, seed, title=None, plate="block1"):
    R = random.Random(seed)
    mb = MB(name)
    W, top = bays * 3.0 + 0.6, st * SH + 0.55
    f, back = Frame(mb, (-W / 2, 0, 0), (1, 0, 0)), Frame(mb, (W / 2, D, 0), (-1, 0, 0))
    left, right = Frame(mb, (-W / 2, D, 0), (0, -1, 0)), Frame(mb, (W / 2, 0, 0), (0, 1, 0))
    band = (-0.05, 0.25)
    bay = lambda i: 0.3 + 3.0 * i                                                                       # noqa: E731
    way_in = lambda i: i % 4 == 1                                                                       # noqa: E731
    wins, doors, bwins = [], [], []
    for i in range(bays):
        for s in range(st):
            z = s * SH
            if s == 0 and way_in(i):
                doors.append((bay(i) + 0.7, bay(i) + 2.3, 0.0, 2.4))
            elif s > 0 and i % 2 == 0:
                doors.append((bay(i) + 0.6, bay(i) + 2.4, z + 0.25, z + 2.45))
            else:
                wins.append((bay(i) + 0.9, bay(i) + 2.1, z + 0.9, z + 2.4))
            j = bays - 1 - i                                                                            # the back seen from behind: its bays run the other way
            if way_in(i) and s > 0:
                bwins.append((bay(j) + 0.9, bay(j) + 2.1, z - 0.6, z + 0.6))
            elif not way_in(i):
                bwins.append((bay(j) + 1.0, bay(j) + 2.0, z + 1.0, z + 2.2))
    holes = wins + doors
    dirt(f, W, st, wins, doors, band, top, R)
    for i in range(bays):
        if way_in(i):
            entrance(f, bay(i) + 0.7, bay(i) + 2.3, 2.4, R, title if i == 1 else None, plate if i == 1 or bays > 6 else None, notice=i == 1)
        for s in range(1, st):
            z = s * SH
            if i % 2 == 0:
                slab_dirt(f, bay(i) + 0.15, 2.7, z, z + 0.20, 1.25, R)
                sheet(f, "drip%d" % R.randrange(4), bay(i) + 0.17, bay(i) + 2.83, z + 0.42, z + 1.09, (), 1.253, R.random() < 0.5)          # the panel under its cap
                panel_rail(f, bay(i) + 0.15, bay(i) + 2.85, 1.25, z + 0.20, z + 1.10, R)
                for g, o in ((Frame(f.mb, f.P(bay(i) + 0.15, 0.0, 0.0), f.n), 1.25), (Frame(f.mb, f.P(bay(i) + 2.85, 1.25, 0.0), -f.n), 1.25)):
                    sheet(g, "drip%d" % R.randrange(4), 0.0, o * 2.0, z + 0.52, z + 1.09, ((o, FAR, -FAR, FAR),), 0.003)
                    sheet(g, "band%d" % R.randrange(4), 0.0, o * 2.0, z + 0.01, z + 0.19, ((o, FAR, -FAR, FAR),), 0.003)
                balcony_life(f, bay(i) + 0.21, 2.58, z + 0.20, 1.18, R, solid=True, rail=0.90, much=0.75)
                for q in (bay(i) + 0.15, bay(i) + 2.85):
                    hang(f, "soot%d" % R.randrange(8), q, z, 0.40, 1.2, holes, 0.0060)
                if R.random() < 0.22:
                    dish(f, bay(i) + R.choice((0.55, 2.45)), 1.25, z + 0.86, R, R.uniform(0.1, 0.5))
            else:
                if R.random() < 0.62:
                    boiler(f, bay(i) + 2.55, z + 1.95, R, holes)
                if R.random() < 0.25:
                    overflow(f, bay(i) + 0.45, z + 2.55, R, holes)
                if R.random() < 0.16:
                    dish(f, bay(i) + 0.42, 0.0, z + 1.6, R, R.uniform(0.1, 0.5))
                    coax(f, bay(i) + 0.45, z + 0.8, z + 1.55, R)
                air_brick(f, bay(i) + 0.44, z + 0.44, R)
    for a, b, z0, z1 in wins:
        if z0 < SH and R.random() < 0.34:
            grille(f, a, b, z0, z1, R)
    for q in (0.16, W - 0.16):
        rainwater(f, q, top - 0.25, R, holes)
    cables(f, 0.35, W - 0.35, 2.80, 0.0, R, 3)
    for k in range(3):
        meter_box(f, bay(3) - 0.55 + 0.45 * k, R)
    dry_riser(f, bay(1) - 0.06, 0.55, R)
    if R.random() < 0.7:
        q = bay(3) + 2.98 if bays > 4 else W - 1.0
        pic(f, "noball", q, 2.05, 0.50, 0.35, 0.010)
        f.box(q - 0.25, q + 0.25, 0.0, 0.009, 1.875, 2.225, PAINT, enc(P["steel"], 0.7))
    camera(f, 0.36, 2.66, 0.0, 1)
    # the gables
    gw = [(D / 2 - 0.6, D / 2 + 0.6, s * SH + 0.9, s * SH + 2.4) for s in range(st)]
    for g in (left, right):
        dirt(g, D, st, gw, [], band, top, R)
        rainwater(g, D * 0.24, top - 0.25, R, gw)
        for s in range(st):
            if R.random() < 0.5:
                boiler(g, D / 2 + 0.98, s * SH + 1.95, R, gw)
            air_brick(g, D * 0.76, s * SH + 0.44, R)
            if R.random() < 0.3:
                overflow(g, D * 0.66, s * SH + 2.55, R, gw)
        q = 1.4 if g is right else D - 1.4
        kind = R.choice(("noball", "cctv"))
        w, h = (0.50, 0.35) if kind == "noball" else (0.30, 0.42)
        pic(g, kind, q, 2.35, w, h, 0.010)
        g.box(q - w / 2, q + w / 2, 0.0, 0.009, 2.35 - h / 2, 2.35 + h / 2, PAINT, enc(P["steel"], 0.7))
    # the back
    dirt(back, W, st, bwins, [], band, top, R)
    for i in range(1, bays):
        if i % 2 == 1:
            soil_stack(back, bay(i) + 0.02, top + 0.05, st, R, bwins)
        elif i % 4 == 2:
            rainwater(back, bay(i) + 0.02, top - 0.25, R, bwins)
        for s in range(st):
            if R.random() < 0.4:
                vent(back, bay(i) + 2.42, s * SH + 2.05, 0.0, 0.16, enc(P["plastic"], 0.8))
            if R.random() < 0.3:
                boiler(back, bay(i) + 0.55, s * SH + 1.95, R, bwins)
    return mb


# the five blocks of six storeys by their places in the city (Unreal cm, yaw), then the shared variants of the long ones
SIX = [("SM_Front_Flats6_A", (4430.0, 0.0, 0.0), 61, "TANNER HOUSE", "block1"), ("SM_Front_Flats6_B", (-2300.0, -4400.0, 90.0), 62, "COOPER HOUSE", "block1"),
       ("SM_Front_Flats6_C", (930.0, -8800.0, 180.0), 63, "WEAVER HOUSE", "block0"), ("SM_Front_Flats6_D", (4430.0, -8800.0, 180.0), 64, "CHANDLER HOUSE", "block1"),
       ("SM_Front_Flats6_E", (10100.0, -8800.0, 180.0), 65, "FULLER HOUSE", "block0")]
FIVE = [("SM_Front_Flats5_%s" % c, 500 + i) for i, c in enumerate("ABCD")]


def euro_bin(f, u, d, z, R, col, label, lid=0.0, bag=False):
    """The flats' big bin on four castors: a ribbed tub, a bowed lid, somebody's bag keeping it open. u: its middle, d: its back."""
    c, dark, st = enc(P[col] if col in P else C[col], 0.85), enc(P["black"], 0.7), enc(C["galv"], 0.8)
    w0, w1, d0, d1, d2, d3, z0, z1 = 0.56, 0.665, d + 0.14, d + 0.92, d + 0.03, d + 1.03, z + 0.17, z + 1.10
    lo = [(u - w0, d1), (u + w0, d1), (u + w0, d0), (u - w0, d0)]
    hi = [(u - w1, d3), (u + w1, d3), (u + w1, d2), (u - w1, d2)]
    for i in range(4):
        a, b, a2, b2 = lo[i], lo[(i + 1) % 4], hi[i], hi[(i + 1) % 4]
        f.poly(((a[0], a[1], z0), (b[0], b[1], z0), (b2[0], b2[1], z1), (a2[0], a2[1], z1)), PAINT, c)
        for k in range(1, 6 if i % 2 == 0 else 5):                                                      # pressed ribs
            t = k / (6.0 if i % 2 == 0 else 5.0)
            p, q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (a2[0] + (b2[0] - a2[0]) * t, a2[1] + (b2[1] - a2[1]) * t)
            f.tube([(p[0], p[1], z0 + 0.03), (p[0] + (q[0] - p[0]) * 0.88, p[1] + (q[1] - p[1]) * 0.88, z0 + (z1 - z0) * 0.88)], 0.014, PAINT, c, 6, caps=True)
    f.poly([(q[0], q[1], z0) for q in reversed(lo)], PAINT, c)
    cu, cd = u, d + 0.53
    li, hi2 = [(cu + (x - cu) * 0.965, cd + (y - cd) * 0.955) for x, y in lo], [(cu + (x - cu) * 0.965, cd + (y - cd) * 0.955) for x, y in hi]
    for i in range(4):                                                                                  # its inside, or one looks through it under the lid
        a, b, a2, b2 = li[i], li[(i + 1) % 4], hi2[i], hi2[(i + 1) % 4]
        f.poly(((b[0], b[1], z0 + 0.02), (a[0], a[1], z0 + 0.02), (a2[0], a2[1], z1 - 0.01), (b2[0], b2[1], z1 - 0.01)), PAINT, dark)
    f.poly([(q[0], q[1], z0 + 0.02) for q in li], PAINT, dark)
    for a, b, e0, e1 in ((u - w1 - 0.035, u + w1 + 0.035, d3 - 0.01, d3 + 0.035), (u - w1 - 0.035, u + w1 + 0.035, d2 - 0.035, d2 + 0.01), (u - w1 - 0.035, u - w1 + 0.01, d2, d3), (u + w1 - 0.01, u + w1 + 0.035, d2, d3)):
        f.box(a, b, e0, e1, z1 - 0.035, z1 + 0.012, PAINT, c, skip="", ch=0.006)
    n, cl, sl = 9, math.cos(lid), math.sin(lid)
    arc = []
    for i in range(n + 1):                                                                              # the lid, hinged at the back
        x, y = (d3 + 0.05 - d2 + 0.02) * i / n, 0.014 + 0.17 * math.sin(math.pi * i / n) ** 0.75
        arc.append((d2 - 0.02 + x * cl - y * sl, z1 + x * sl + y * cl))
    lc = enc(tuple(q * 0.8 for q in (P[col] if col in P else C[col])), 0.75)
    for i in range(n):
        (a0, b0), (a1, b1) = arc[i], arc[i + 1]
        f.poly(((u - w1 - 0.04, a1, b1), (u + w1 + 0.04, a1, b1), (u + w1 + 0.04, a0, b0), (u - w1 - 0.04, a0, b0)), PAINT, lc, smooth=True)
        f.poly(((u - w1 - 0.04, a0, b0 - 0.012), (u + w1 + 0.04, a0, b0 - 0.012), (u + w1 + 0.04, a1, b1 - 0.012), (u - w1 - 0.04, a1, b1 - 0.012)), PAINT, lc, smooth=True)
    for s in (-1, 1):
        x = u + s * (w1 + 0.04)
        side = [(x, a, b) for a, b in arc] + [(x, arc[-1][0], arc[-1][1] - 0.02), (x, arc[0][0], arc[0][1] - 0.02)]
        f.poly(side if s > 0 else list(reversed(side)), PAINT, lc)
        f.cyl((u + s * (w1 + 0.03), d + 0.53, z1 - 0.10), (u + s * (w1 + 0.115), d + 0.53, z1 - 0.10), 0.026, PAINT, st, 10)            # what the lorry lifts it by
        f.tube([(u + s * (w1 - 0.05), arc[-1][0] - 0.03, arc[-1][1] - 0.02), (u + s * (w1 - 0.10), arc[-1][0] + 0.035, arc[-1][1] - 0.01), (u + s * (w1 - 0.30), arc[-1][0] + 0.035, arc[-1][1] - 0.01),
                (u + s * (w1 - 0.35), arc[-1][0] - 0.03, arc[-1][1] - 0.02)], 0.011, PAINT, dark, 6)
        for y in (d0 + 0.07, d1 - 0.10):                                                                # castors
            q = u + s * (w0 - 0.11)
            f.box(q - 0.035, q + 0.035, y - 0.03, y + 0.05, z + 0.12, z0 + 0.005, PAINT, st, skip="")
            f.cyl((q - 0.021, y + 0.02, z + 0.078), (q + 0.021, y + 0.02, z + 0.078), 0.078, PAINT, dark, 14)
    f.cyl((u - w1 - 0.02, d2 - 0.012, z1 + 0.012), (u + w1 + 0.02, d2 - 0.012, z1 + 0.012), 0.024, PAINT, dark, 10)      # the hinge
    m = 0.45
    pts = ((u - 0.24, d1 + (d3 - d1) * (m - 0.10) + 0.017, z0 + (z1 - z0) * (m - 0.10)), (u + 0.24, d1 + (d3 - d1) * (m - 0.10) + 0.017, z0 + (z1 - z0) * (m - 0.10)),
           (u + 0.24, d1 + (d3 - d1) * (m + 0.115) + 0.017, z0 + (z1 - z0) * (m + 0.115)), (u - 0.24, d1 + (d3 - d1) * (m + 0.115) + 0.017, z0 + (z1 - z0) * (m + 0.115)))
    a = estate.uv(label)
    f.poly(pts, ESTATE, (1, 1, 1, 0.4), ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])))
    if bag:
        up = Frame(f.mb, f.P(0.0, 0.0, z1 - PAVE - 0.16), f.t)
        bin_bag(up, u - 0.22, d + 0.66, 0.24, R)
        bin_bag(up, u + 0.26, d + 0.72, 0.20, R)


def bins():
    """Two of them at the kerb before Tanner House: bin day has moved, and nobody told the bins."""
    R = random.Random(77)
    mb = MB("SM_Front_Bins")
    f = Frame(mb, (0, 0, 0), (1, 0, 0))
    euro_bin(f, -0.78, 0.0, 0.0, R, "green", "bin0", 0.24, True)
    euro_bin(f, 0.80, 0.05, 0.0, R, "slate", "bin1", 0.0)
    low = Frame(mb, (0, 0, -PAVE), (1, 0, 0))                                                           # bin_bag() stands things on the pavement's height itself
    for u, d, r in ((1.78, 0.42, 0.25), (1.66, 0.86, 0.21), (-1.72, 0.55, 0.23)):
        bin_bag(low, u, d, r, R)
    f.solid(-1.50, 1.52, 0.0, 1.08, 0.0, 1.35)
    return mb


def tie_plate(f, u, z, r=0.17):
    """The iron cross at the end of a rod that holds two walls together."""
    c = enc(P["iron"], 0.95)
    for a in (math.pi / 4, 3 * math.pi / 4):
        x, y, t = r * math.cos(a), r * math.sin(a), 0.026
        p, q = -math.sin(a) * t, math.cos(a) * t
        pts = [(u - x - p, 0.030, z - y - q), (u + x - p, 0.030, z + y - q), (u + x + p, 0.030, z + y + q), (u - x + p, 0.030, z - y + q)]
        f.poly(pts, PAINT, c)
        for i in range(4):
            a0, a1 = pts[i], pts[(i + 1) % 4]
            f.poly(((a1[0], 0.030, a1[2]), (a0[0], 0.030, a0[2]), (a0[0], 0.0, a0[2]), (a1[0], 0.0, a1[2])), PAINT, c)
    f.cyl((u, 0.028, z), (u, 0.055, z), 0.030, PAINT, c, 6)


def gable(name, i, u0, u1, high, ties, pipe_at=None):
    """A bare end wall that has something to tell: wall i of td_front_gables.py from u0 to u1, and the iron in it. Its middle is the origin."""
    mb, R = MB(name), random.Random(name)
    W = u1 - u0
    f = Frame(mb, (-W / 2, 0, 0), (1, 0, 0))
    f.quad(0.0, W, 0.10, high, 0.006, GABLE, uv=gables.uv(i, u0, u1, 0.10, high))
    for u, z in ties:
        tie_plate(f, u - u0, z)
    if pipe_at is not None:
        pipe(f, pipe_at, PAVE, high - 0.9, 0.085, 0.05, enc(C["castiron"], 0.85))
    cables(f, 0.4, W - 0.4, min(high - 1.4, 8.95) if i else 9.25, 0.0, R, 2)
    return mb


def split(mb, dirt):
    """The things, or only the glazes on the wall (SM_..._Dirt): see-through, so not for Nanite, and without a shadow."""
    out = MB(mb.name + ("_Dirt" if dirt else ""))
    for f, m, uv, c, s in zip(mb.f, mb.m, mb.uv, mb.c, mb.s):
        if (mb.mats[m] in (DIRT, GABLE)) == dirt:
            if mb.mats[m] not in out.mats:
                out.mats.append(mb.mats[m])
            i0 = len(out.v)
            out.v.extend(mb.v[i] for i in f)
            out.f.append(tuple(range(i0, i0 + len(f))))
            out.m.append(out.mats.index(mb.mats[m]))
            out.uv.append(uv)
            out.c.append(c)
            out.s.append(s)
    return out


def build(only=None):
    """[(mesh, base, place)] like td_front_kit.build_shops(); each block gives two meshes, its things and its dirt."""
    todo = [("SM_Front_Court", "court", [0.0, 0.0, 0.0], court), ("SM_Front_Hanging", "court", [7000.0, 0.0, 0.0], hanging)]
    todo += [(n, "SM_City_Flats6", list(at), lambda n=n, seed=seed, t=t, p=p: block(n, 6, 6, 12.6, seed, t, p)) for n, at, seed, t, p in SIX]
    todo += [(n, "SM_City_Flats5", None, lambda n=n, seed=seed: block(n, 10, 5, 10.0, seed, None, "block1" if seed % 2 else "block0")) for n, seed in FIVE]
    todo += [("SM_Front_Gable_Ropes", "court", [10543.0, 2000.0, -90.0], lambda: gable("SM_Front_Gable_Ropes", 0, 0.0, 12.0, 13.75, ((1.2, 6.9), (1.2, 4.0), (10.9, 9.2), (3.4, 9.2)), 0.35)),
             ("SM_Front_Gable_Tea", "court", [-507.0, 2000.0, 90.0], lambda: gable("SM_Front_Gable_Tea", 1, 0.0, 12.0, 13.75, ((2.6, 9.35), (6.0, 9.35), (9.6, 9.35)), 11.6)),
             ("SM_Front_Gable_Tea2", "court", [-4200.0, -5000.0, 0.0], lambda: gable("SM_Front_Gable_Tea2", 1, 0.0, 10.0, 8.95, ((1.6, 2.6), (8.6, 2.6)), None))]
    out = [(bins(), "street", [4640.0, 296.0, 180.0])] if not only or "SM_Front_Bins" in only else []
    for n, base, at, make in todo:
        if not only or n in only:
            mb = make()
            out += [(split(mb, False), base, at), (split(mb, True), base, at)]
    return out
