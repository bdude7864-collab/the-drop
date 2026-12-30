"""THE DROP - what Mr Okafor sells. Every good is one mesh round its own middle, 60 to 800 triangles, its label in T_Shop_Goods_BC.

GOODS: name -> (builder, shape for the physics, size in metres (wide, deep, high), weight in kg, whether it floats)
"""
import math

from mathutils import Matrix, Vector, noise

import td_shop_cells as C
from td_shop_lib import S, T, TAU, n3, rotx, roty, rotz

CARD, FILM, TIN, PRINTTIN = "MS_Goods", "MS_GoodsFilm", "MS_GoodsTin", "MS_GoodsCan"


def dent(seed, amount=0.004, corner=0.010, bulge=0.0):
    """What handling and a fall do to a carton: sides out of true, a corner pushed in."""
    k = [math.copysign(1, noise.noise(Vector((seed, i * 3.1, 0.5)))) for i in range(3)]

    def f(p, u):
        q = p.copy()
        e = [max(0.0, 1 - u[a] ** 2) for a in range(3)]
        for a in range(3):
            o = [b for b in range(3) if b != a]
            w = e[o[0]] * e[o[1]]
            q[a] += u[a] * w * bulge + w * amount * 1.6 * n3(p, 9.0, seed + a * 5) * abs(u[a])
        near = max(0.0, 1 - Vector([u[a] - k[a] for a in range(3)]).length / 0.75)
        q -= Vector([k[a] * near * corner * (1.0 if a != 2 else 0.6) for a in range(3)])
        return q
    return f


def tin(name, cell, r=0.0375, h=0.108, n=20, seed=0.0, lid="canlid"):
    s = S("SM_Shop_Good_" + name)
    z0, z1 = -h / 2, h / 2
    hit = seed * 1.7

    def push(p, a):                                                          # a dent in its side
        d = max(0.0, 1 - ((math.remainder(a - hit, TAU) / 0.55) ** 2 + ((p.z - 0.012) / 0.028) ** 2)) if seed else 0.0
        k = 1 - 0.16 * d
        return Vector((p.x * k, p.y * k, p.z))
    prof = [(0.0, z0 + 0.003, TIN, ("disc", lid)), (r * 0.93, z0 + 0.003, TIN, None), (r * 0.955, z0, TIN, None), (r, z0 + 0.0012, TIN, None), (r, z0 + 0.0035, TIN, None), (r * 0.985, z0 + 0.0055, CARD, cell),
            (r * 0.985, z0 + h * 0.36, CARD, cell), (r * 0.985, z0 + h * 0.62, CARD, cell), (r * 0.985, z1 - 0.0055, TIN, None), (r, z1 - 0.0035, TIN, None), (r, z1 - 0.0012, TIN, None), (r * 0.955, z1, TIN, None), (r * 0.93, z1 - 0.003, TIN, ("disc", lid)), (0.0, z1 - 0.003, TIN, None)]
    s.turned(prof, n, wobble=push)
    return s


def popcan(name, cell):
    s = S("SM_Shop_Good_" + name)
    r, z0, z1 = 0.033, -0.0575, 0.0575
    s.turned([(0.0, z0 + 0.008, TIN, None), (0.020, z0 + 0.004, TIN, None), (0.0245, z0, TIN, None), (0.030, z0 + 0.007, TIN, None), (r, z0 + 0.013, PRINTTIN, cell), (r, z0 + 0.05, PRINTTIN, cell), (r, z1 - 0.014, PRINTTIN, cell), (0.0275, z1 - 0.003, TIN, None),
              (0.0278, z1, TIN, None), (0.0262, z1, TIN, None), (0.0255, z1 - 0.004, TIN, ("disc", "poplid")), (0.0, z1 - 0.004, TIN, None)], 18)
    return s


def custard(name):
    s = S("SM_Shop_Good_" + name)
    r, z0, z1 = 0.042, -0.0725, 0.0725
    s.turned([(0.0, z0 + 0.002, TIN, ("disc", "canlid")), (r * 0.95, z0 + 0.002, TIN, None), (r, z0, TIN, None), (r, z0 + 0.004, CARD, "custard"), (r * 0.99, z0 + 0.06, CARD, "custard"), (r * 0.99, z1 - 0.010, TIN, None), (r * 0.99, z1 - 0.006, TIN, None),
              (r * 0.90, z1 - 0.004, TIN, None), (r * 0.88, z1, TIN, None), (r * 0.80, z1, TIN, None), (r * 0.78, z1 - 0.004, TIN, ("disc", "canlid")), (0.0, z1 - 0.004, TIN, None)], 22)
    return s


def carton(name, size, front, side=None, top=None, seed=1.0, amount=0.0035, back=None, slot=CARD, n=(3, 2, 4), r=0.0016):
    s = S("SM_Shop_Good_" + name)
    cells = {"-y": front, "+y": back or front}
    if side:
        cells["-x"] = cells["+x"] = side
    if top:
        cells["+z"] = cells["-z"] = top
    blank = {k: "MS_CardWhite" for k in ("-x", "+x", "+z", "-z") if k not in cells}
    s.gbox((0, 0, 0), size, slot, n, r, cells, dent(seed, amount, 0.012), slots=blank)
    return s


def tea(name):
    return carton(name, (0.155, 0.084, 0.125), "tea", "tea_side", "tea_top", 2.0)


def flakes(name):
    return carton(name, (0.19, 0.065, 0.29), "flakes", "flakes_side", None, 3.0, 0.006)


def wheat(name):
    return carton(name, (0.19, 0.07, 0.27), "wheat", "wheat_side", None, 4.0, 0.006)


def powder(name):
    return carton(name, (0.19, 0.09, 0.26), "powder", "powder_side", None, 5.0, 0.004)


def matches(name):
    s = S("SM_Shop_Good_" + name)
    s.gbox((0, 0, 0), (0.110, 0.064, 0.021), CARD, (1, 1, 1), 0.0008, {"+z": "matches", "-z": "matches", "-y": "matches_side", "+y": "matches_side"}, slots={"-x": "MS_CardWhite", "+x": "MS_CardWhite"})
    return s


def eggs(name):
    s = S("SM_Shop_Good_" + name)

    def f(p, u):
        q = p.copy()
        k = 1 - 0.10 * abs(u[2])
        q.x, q.y = q.x * k, q.y * k
        q.z += 0.0035 * math.cos(u[0] * math.pi * 3) * (0 if abs(u[2]) < 0.5 else math.copysign(1, u[2])) * (1 - u[1] ** 2)
        return q
    s.gbox((0, 0, 0), (0.155, 0.104, 0.068), "MS_EggBox", (12, 4, 2), 0.006, {"+z": "eggs"}, f, slots={"+z": CARD}, seg=2)
    return s


def sardines(name):
    s = S("SM_Shop_Good_" + name)
    s.gbox((0, 0, 0), (0.106, 0.074, 0.022), TIN, (1, 1, 1), 0.007, {"+z": "sardines"}, slots={"+z": CARD}, seg=3)
    return s


def crisps(flavour, seed):
    def f(name):
        s = S("SM_Shop_Good_" + name)
        s.bag(0.180, 0.240, 0.062, FILM, "crisps_" + flavour, 12, 16, 0.013, seed, wrinkle=0.0045, slump=0.12)
        return s
    return f


def digestive(name):
    s = S("SM_Shop_Good_" + name)
    r, h = 0.035, 0.215

    def w(p, a):
        k = 1 + 0.012 * math.sin(p.z * 520) + 0.02 * n3((p.x * 3, p.y * 3, p.z), 30, 2)
        return Vector((p.x * k, p.y * k, p.z))
    s.turned([(0.0, -h / 2 + 0.004, FILM, None), (r * 0.45, -h / 2, FILM, None), (r, -h / 2 + 0.006, FILM, "digestive"), (r, -h / 4, FILM, "digestive"), (r, 0.0, FILM, "digestive"), (r, h / 4, FILM, "digestive"), (r, h / 2 - 0.006, FILM, None), (r * 0.45, h / 2, FILM, None), (0.0, h / 2 - 0.004, FILM, None)], 18, wobble=w)
    return s


def custardcream(name):
    s = S("SM_Shop_Good_" + name)
    s.gbox((0, 0, 0), (0.200, 0.055, 0.058), FILM, (8, 1, 1), 0.010, {"-y": "custardcream", "+y": "custardcream", "+z": "custardcream", "-z": "custardcream"},
           lambda p, u: Vector((p.x, p.y * (1 + 0.03 * math.sin(p.x * 260)), p.z * (1 + 0.03 * math.sin(p.x * 260 + 1)))), seg=2)
    return s


def loo(name):
    s = S("SM_Shop_Good_" + name)

    def f(p, u):                                                             # four rolls show through the film
        q = p.copy()
        k = abs(math.cos(u[0] * math.pi)) ** 0.7 * 0.5 + 0.5
        if abs(u[1]) > 0.5:
            q.y = math.copysign(abs(q.y) * (0.70 + 0.30 * (abs(math.sin(u[0] * math.pi)) ** 0.6)), q.y) if abs(u[0]) < 0.98 else q.y * 0.72
        q.z += 0.004 * n3(p, 24, 3) + (0 if abs(u[2]) < 0.9 else -math.copysign(0.006, u[2]) * (1 - k))
        return q
    s.gbox((0, 0, 0), (0.220, 0.110, 0.205), FILM, (12, 2, 6), 0.012, {"-y": "loo", "+y": "loo"}, f, slots={"-x": "MS_Paper", "+x": "MS_Paper", "-z": "MS_Paper", "+z": "MS_Paper"}, seg=2)
    return s


def looroll(name):
    s = S("SM_Shop_Good_" + name)
    r, h = 0.053, 0.10
    s.turned([(0.021, -h / 2, "MS_Paper", None), (r * 0.98, -h / 2, "MS_Paper", None), (r, -h / 2 + 0.002, "MS_Paper", None), (r, h / 2 - 0.002, "MS_Paper", None), (r * 0.98, h / 2, "MS_Paper", None), (0.021, h / 2, "MS_CardBrown", None), (0.0205, -h / 2, "MS_CardBrown", None)], 24)
    return s


def bread(name):
    s = S("SM_Shop_Good_" + name)

    def f(p, u):
        q = p.copy()
        t = u[0]
        k = 1.0 if t < 0.55 else max(0.10, 1 - ((t - 0.55) / 0.45) ** 1.3 * 0.92)                                     # gathered into its tie at one end
        q.y *= k * (1 + 0.04 * math.sin(p.x * 190))
        q.z = (q.z + 0.06) * k * (1 + 0.03 * math.sin(p.x * 170 + 2)) - 0.06
        q.z += 0.012 * (1 - u[1] ** 2) * (u[2] > 0.5) * k
        return q + Vector((0, 0.003 * n3(p, 30, 1), 0.003 * n3(p, 26, 5)))
    s.gbox((0, 0, 0), (0.300, 0.115, 0.120), FILM, (16, 4, 4), 0.018, {"-y": "bread", "+y": "bread", "+z": "bread", "-z": "bread"}, f, seg=2)
    s.gbox((0.150, 0, -0.055), (0.012, 0.020, 0.002), "MS_PlasticBlue", (1, 1, 1), 0.0005)
    return s


def packet(kind, size, seed):
    def f(name):
        s = S("SM_Shop_Good_" + name)
        d = dent(seed, 0.006, 0.010, 0.004)

        def g(p, u):
            q = d(p, u)
            if u[2] > 0.55:                                                  # the folded top
                q.y *= 1 - 0.30 * (u[2] - 0.55) / 0.45
            return q
        s.gbox((0, 0, 0), size, CARD, (3, 2, 4), 0.004, {"-y": kind, "+y": kind, "-x": kind + "_side", "+x": kind + "_side"}, g, slots={"+z": "MS_CardWhite", "-z": "MS_CardWhite"}, seg=2)
        return s
    return f


def pasta(name):
    s = S("SM_Shop_Good_" + name)
    s.bag(0.120, 0.250, 0.055, FILM, "pasta", 9, 14, 0.016, 5.0, wrinkle=0.005, slump=0.10)
    return s


def dogbiscuit(name):
    s = S("SM_Shop_Good_" + name)
    d = dent(7.0, 0.012, 0.02, 0.016)

    def g(p, u):
        q = d(p, u)
        if u[2] > 0.5:
            q.y *= 1 - 0.55 * (u[2] - 0.5) / 0.5
        return q
    s.gbox((0, 0, 0), (0.270, 0.110, 0.400), CARD, (6, 4, 8), 0.016, {"-y": "dogbiscuit", "+y": "dogbiscuit"}, g, slots={"-x": "MS_SackYellow", "+x": "MS_SackYellow", "+z": "MS_SackYellow", "-z": "MS_SackYellow"}, seg=2)
    return s


def bottle(name, prof, cell, lab, body, cap, n=20, squash=(1, 1), h=None):
    """prof: (r, z) from the bottom to the neck; lab: (z0, z1) of the label's strip; cap: (r, height, slot)."""
    s = S("SM_Shop_Good_" + name)
    pr = []
    for r, z in prof:
        pr.append((r, z, body, None))
    out = []
    for i, p in enumerate(pr):
        out.append(p)
    s.turned(out, n, squash=squash)
    r = max(q[0] for q in prof)
    s.turned([(r + 0.0004, lab[0], CARD if lab[2] else FILM, cell), (r + 0.0004, (lab[0] + lab[1]) / 2, CARD if lab[2] else FILM, cell), (r + 0.0004, lab[1], body, None)], n, squash=squash)
    zt = prof[-1][1]
    s.turned([(cap[0], zt - 0.004, cap[2], None), (cap[0], zt - 0.004 + cap[1], cap[2], None), (cap[0] * 0.9, zt - 0.002 + cap[1], cap[2], None), (0.0, zt - 0.002 + cap[1], cap[2], None)], 14)
    return s


def squash(name):
    H = 0.145
    return bottle(name, [(0.0, -H + 0.006), (0.030, -H), (0.040, -H + 0.006), (0.040, -H + 0.075), (0.036, -H + 0.095), (0.040, -H + 0.115), (0.040, H - 0.095), (0.036, H - 0.065), (0.022, H - 0.035), (0.0135, H - 0.022), (0.0135, H - 0.012)], "squash", (-0.018, 0.045, False), "MS_BottleOrange", (0.0155, 0.018, "MS_PlasticBlue"))


def pop(name):
    H = 0.108
    return bottle(name, [(0.0, -H + 0.005), (0.022, -H), (0.0315, -H + 0.006), (0.0315, -H + 0.05), (0.029, -H + 0.06), (0.0315, -H + 0.07), (0.0315, H - 0.075), (0.027, H - 0.05), (0.014, H - 0.026), (0.012, H - 0.012)], "pop", (-0.022, 0.032, False), "MS_BottleClear", (0.0145, 0.014, "MS_PlasticBlue"), 18)


def bleach(name):
    H = 0.13
    s = bottle(name, [(0.0, -H + 0.003), (0.036, -H), (0.042, -H + 0.006), (0.042, 0.055), (0.034, 0.078), (0.017, 0.095), (0.015, H - 0.022)], "bleach", (-0.10, 0.04, False), "MS_BottleBlue", (0.021, 0.036, "MS_PlasticRed"), 18, (1.0, 0.72))
    return s


def washup(name):
    H = 0.11
    return bottle(name, [(0.0, -H + 0.003), (0.030, -H), (0.034, -H + 0.006), (0.034, 0.030), (0.028, 0.058), (0.013, 0.078), (0.012, H - 0.020)], "washup", (-0.085, 0.030, False), "MS_BottleYellow", (0.014, 0.022, "MS_PlasticGreen"), 18, (1.0, 0.70))


def jam(name):
    s = S("SM_Shop_Good_" + name)
    r, H = 0.035, 0.050
    s.turned([(0.0, -H + 0.003, "MS_JamDark", None), (r * 0.85, -H, "MS_JamDark", None), (r, -H + 0.006, "MS_JamDark", None), (r, H - 0.030, "MS_JamDark", None), (r * 0.86, H - 0.016, "MS_JamDark", None), (r * 0.90, H - 0.015, "MS_LidGingham", None), (r * 0.92, H - 0.002, "MS_LidGingham", None), (r * 0.80, H, "MS_LidGingham", None), (0.0, H, "MS_LidGingham", None)], 20)
    s.turned([(r + 0.0004, -H + 0.014, CARD, "jam"), (r + 0.0004, H - 0.034, CARD, None)], 20)
    return s


def noodle(name):
    s = S("SM_Shop_Good_" + name)
    H = 0.055
    s.turned([(0.0, -H + 0.004, "MS_PlasticWhite", None), (0.032, -H + 0.004, "MS_PlasticWhite", None), (0.034, -H, FILM, "noodle"), (0.040, 0.0, FILM, "noodle"), (0.047, H - 0.008, "MS_PlasticWhite", None), (0.050, H - 0.004, "MS_PlasticWhite", None), (0.050, H, TIN, None), (0.0, H - 0.001, TIN, None)], 22)
    return s


def milk(name):
    """The two pint jug with its handle."""
    s = S("SM_Shop_Good_" + name)
    s.gbox((0, 0, -0.020), (0.098, 0.098, 0.150), "MS_MilkJug", (3, 3, 4), 0.014, None, lambda p, u: Vector((p.x * (1 - 0.35 * max(0, u[2] - 0.55) / 0.45), p.y * (1 - 0.35 * max(0, u[2] - 0.55) / 0.45), p.z)), seg=2)
    s.turned([(0.030, 0.050, "MS_MilkJug", None), (0.019, 0.074, "MS_MilkJug", None), (0.019, 0.084, "MS_MilkJug", None)], 14)
    s.turned([(0.0205, 0.078, "MS_PlasticGreen", None), (0.0205, 0.092, "MS_PlasticGreen", None), (0.018, 0.094, "MS_PlasticGreen", None), (0.0, 0.094, "MS_PlasticGreen", None)], 16)
    s.tube([(0.022, 0.022, 0.066), (0.044, 0.044, 0.056), (0.050, 0.050, 0.020), (0.046, 0.046, -0.022)], 0.009, "MS_MilkJug", 7)
    s.print_((0, -0.0496, -0.028), 0.088, 0.080, FILM, "milk", thick=0.0004)
    return s


def bar(kind):
    def f(name):
        s = S("SM_Shop_Good_" + name)
        s.gbox((0, 0, 0), (0.158, 0.038, 0.016), FILM, (8, 2, 1), 0.004, {"+z": "bar_" + kind, "-z": "bar_" + kind}, lambda p, u: Vector((p.x, p.y * (1 - 0.08 * u[0] ** 8), p.z * (1 - 0.86 * u[0] ** 10) + 0.001 * n3(p, 60, 2))), seg=2)
        return s
    return f


def gazette(name):
    s = S("SM_Shop_Good_" + name)
    s.gbox((0, 0, 0), (0.290, 0.380, 0.010), "MS_PrintPaper", (4, 5, 1), 0.003, {"+z": "gazette", "-z": "gazette_back"}, lambda p, u: p + Vector((0, 0, 0.004 * math.sin(u[0] * 2.2 + 0.5) * (1 - abs(u[1]) * 0.3) + 0.002 * n3(p, 12, 4))), slots={"-x": "MS_Paper", "+x": "MS_Paper", "-y": "MS_Paper", "+y": "MS_Paper"}, seg=2)
    return s


def case(kind, size, seed):
    """A carton the goods came in, taped along its top."""
    def f(name):
        s = S("SM_Shop_Good_" + name)
        s.gbox((0, 0, 0), size, "MS_Cardboard", (5, 4, 4), 0.004, {"-y": "case_" + kind, "+y": "case_" + kind}, dent(seed, 0.012, 0.028, 0.006), slots={"-y": CARD, "+y": CARD})
        s.gbox((0, 0, size[2] / 2 + 0.0012), (size[0] * 0.98, 0.050, 0.0008), "MS_Tape", (6, 1, 1), 0.0)
        for q in (-1, 1):
            s.gbox((q * (size[0] / 2 + 0.0012), 0, size[2] / 2 - 0.045), (0.0008, 0.050, 0.085), "MS_Tape", (1, 1, 2), 0.0)
        return s
    return f


def case_wet(name):
    """The same, a night in the water: it has sat down on itself and come open."""
    s = S("SM_Shop_Good_" + name)

    def g(p, u):
        q = p.copy()
        k = (u[2] + 1) / 2
        sag = 0.10 * k * (0.6 + 0.5 * n3((u[0], u[1], 0.0), 1.3, 3.0))
        q.z -= sag
        b = 1 + 0.16 * math.sin(k * math.pi) * (1 - 0.4 * k) + 0.05 * n3(p, 7, 2)
        q.x, q.y = q.x * b, q.y * b
        q.x += 0.03 * k + 0.012 * n3(p, 9, 8) * k
        return q + Vector((0, 0, 0.012 * n3(p, 12, 6) * k))
    s.gbox((0, 0, 0), (0.40, 0.30, 0.26), "MS_Cardboard", (9, 7, 7), 0.006, {"-y": "case_crisps", "+y": "case_crisps"}, g, slots={"-y": CARD, "+y": CARD}, skip=("+z",))
    s.rot = lambda p, n: 0.95 - 1.5 * max(0.0, p.z + 0.02) / 0.10
    for q, a in ((-1, 118), (1, 97)):
        s.gbox((0, 0.078, 0), (0.37, 0.150, 0.003), "MS_Cardboard", (7, 3, 1), 0.001, None, lambda p, u: p + Vector((0, 0, 0.010 * n3(p, 10, q) - 0.018 * max(0, u[1]) ** 2)), mat=T(0.03, q * 0.150, 0.055) @ (rotz(180) if q > 0 else rotz(0)) @ rotx(-a + 180))
    return s


GOODS = {
    "Beans": (lambda n: tin(n, "beans"), "CYLINDER", (0.075, 0.075, 0.108), 0.47, False), "Beans_Dent": (lambda n: tin(n, "beans", seed=1.4), "CYLINDER", (0.075, 0.075, 0.108), 0.47, False),
    "Soup": (lambda n: tin(n, "soup"), "CYLINDER", (0.075, 0.075, 0.108), 0.46, False), "Peaches": (lambda n: tin(n, "peaches", seed=2.2), "CYLINDER", (0.075, 0.075, 0.108), 0.47, False),
    "Rice": (lambda n: tin(n, "rice"), "CYLINDER", (0.075, 0.075, 0.108), 0.46, False), "DogFood": (lambda n: tin(n, "dogfood", 0.042, 0.112), "CYLINDER", (0.084, 0.084, 0.112), 0.46, False),
    "Custard": (custard, "CYLINDER", (0.084, 0.084, 0.145), 0.36, False), "Sardines": (sardines, "BOX", (0.106, 0.074, 0.022), 0.15, False),
    "Tea": (tea, "BOX", (0.155, 0.084, 0.125), 0.28, True), "Flakes": (flakes, "BOX", (0.19, 0.065, 0.29), 0.55, True), "Wheat": (wheat, "BOX", (0.19, 0.07, 0.27), 0.48, True), "Powder": (powder, "BOX", (0.19, 0.09, 0.26), 1.8, False),
    "Matches": (matches, "BOX", (0.11, 0.064, 0.021), 0.05, True), "Eggs": (eggs, "BOX", (0.155, 0.104, 0.068), 0.37, False), "Crisps_Red": (crisps("ready", 1.0), "BOX", (0.165, 0.235, 0.055), 0.035, True),
    "Crisps_Blue": (crisps("onion", 6.0), "BOX", (0.165, 0.235, 0.055), 0.035, True), "Crisps_Green": (crisps("vinegar", 11.0), "BOX", (0.165, 0.235, 0.055), 0.035, True), "Digestive": (digestive, "CYLINDER", (0.07, 0.07, 0.215), 0.42, True),
    "CustardCream": (custardcream, "BOX", (0.20, 0.055, 0.058), 0.16, True), "Loo4": (loo, "BOX", (0.22, 0.106, 0.20), 0.45, True), "LooRoll": (looroll, "CYLINDER", (0.106, 0.106, 0.10), 0.11, True), "Bread": (bread, "BOX", (0.27, 0.11, 0.115), 0.8, True),
    "Flour": (packet("flour", (0.10, 0.07, 0.165), 1.0), "BOX", (0.10, 0.07, 0.16), 1.5, False), "Sugar": (packet("sugar", (0.10, 0.07, 0.14), 4.0), "BOX", (0.10, 0.07, 0.136), 1.0, False), "Pasta": (pasta, "BOX", (0.11, 0.245, 0.05), 0.5, False),
    "DogBiscuit": (dogbiscuit, "BOX", (0.27, 0.11, 0.39), 3.0, False), "Squash": (squash, "CYLINDER", (0.08, 0.08, 0.295), 1.05, True), "Water": (pop, "CYLINDER", (0.063, 0.063, 0.218), 0.51, True), "Bleach": (bleach, "CYLINDER", (0.084, 0.084, 0.27), 0.8, True),
    "WashUp": (washup, "CYLINDER", (0.068, 0.068, 0.225), 0.55, True), "Jam": (jam, "CYLINDER", (0.07, 0.07, 0.10), 0.7, False), "Noodle": (noodle, "CYLINDER", (0.10, 0.10, 0.11), 0.09, True), "Milk": (milk, "BOX", (0.10, 0.10, 0.19), 1.2, True),
    "Cola": (lambda n: popcan(n, "cola"), "CYLINDER", (0.066, 0.066, 0.115), 0.35, False), "Ginger": (lambda n: popcan(n, "ginger"), "CYLINDER", (0.066, 0.066, 0.115), 0.35, False), "Lemonade": (lambda n: popcan(n, "lemonade"), "CYLINDER", (0.066, 0.066, 0.115), 0.35, False),
    "Bar_A": (bar("a"), "BOX", (0.155, 0.037, 0.015), 0.05, False), "Bar_B": (bar("b"), "BOX", (0.155, 0.037, 0.015), 0.05, False), "Bar_C": (bar("c"), "BOX", (0.155, 0.037, 0.015), 0.05, False), "Gazette": (gazette, "BOX", (0.29, 0.38, 0.014), 0.12, True),
    "Case_Crisps": (case("crisps", (0.40, 0.30, 0.28), 1.0), "BOX", (0.40, 0.30, 0.28), 1.9, True), "Case_Tins": (case("tins", (0.40, 0.27, 0.24), 5.0), "BOX", (0.40, 0.27, 0.24), 9.0, False), "Case_Loo": (case("loo", (0.40, 0.32, 0.30), 9.0), "BOX", (0.40, 0.32, 0.30), 2.0, True),
    "Case_Wet": (case_wet, "BOX", (0.42, 0.32, 0.20), 2.0, False),
}


def build(only=None):
    out = {}
    for n, g in GOODS.items():
        if only and n not in only:
            continue
        out[n] = g[0](n).done(ao=14, ao_dist=0.10, ground=False)
    return out
