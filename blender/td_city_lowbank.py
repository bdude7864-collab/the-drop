# ==========================================================================
#  THE DROP  -  Low Bank: the city around the sinkhole  (Blender 5.3)
#  Headless:  blender -b --factory-startup -P blender/td_city_lowbank.py
#  One mesh:  ... -P blender/td_city_lowbank.py -- only=SM_City_Frame12     (no layout, no .blend)
#
#  Builds the district around Halloran Court and writes, for Unreal:
#    export/city/SM_City_*.fbx        one mesh per building or prop type
#    export/city/TD_City_Layout.json  every placement, in Unreal cm and yaw
#  then saves blender/TD_City_LowBank.blend with the whole layout as
#  collection instances (for review renders).
#
#  Same world as the Halloran Court kit: metres, street level z = 0, the
#  intact block at x 0..18.6 / y 0..12.6, the hanging block 70 m east
#  (x 70..88.6, hinge line y = 6.3). The hole opens north of that hinge.
#  Buildings face -Y with their origin at the front-centre of the footprint,
#  on the ground. UVs are real-world metres so the kit's textured materials
#  (M_HC_*) fit; window glass carries a per-window random in vertex colour R
#  (curtains and blinds in M_City_Window).
#
#  District: Halloran Road (the estate's street) with shops along it, 1890s
#  terraces south and west, 1960s towers, riverside warehouses, Carrick's
#  Riverside Yards site (two concrete frames, two tower cranes, dewatering
#  pumps) and its finished first phase, the river with a bridge, the far
#  bank, a ring of outer districts and the city centre skyline to the
#  north-west. Detail falls off with distance; the far ring has no collision.
# ==========================================================================
import bpy, bisect, math, json, os, random, sys
from mathutils import Vector

BASE = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
OUT = os.path.join(BASE, "export", "city")
BLEND = os.path.join(BASE, "blender", "TD_City_LowBank.blend")
SEED = 1893
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

HOLE_R = 26.0
HOLE_DEPTH = 150.0           # metres from the street to the rubble floor
HINGE_Y = 6.3
HANG_X = (70.0, 88.6)
HANG_TILT = 10.0              # degrees the hanging block leans back into the hole on its street-side footing (td_hc_hanging.TILT)
HOLE_CX = 79.3
SQUARE = 70.0                 # half-size of the ground patch cut around the hole
RIVER_Y = (197.0, 303.0)
GROUND = 2500.0
STREET_HALF = 7.0             # centreline to building line: 4 m carriageway half + 3 m pavement
CURB = 4.0                    # centreline to kerb

XS = sorted([-30.0 - 105.0 * k for k in range(7)] + [125.0 + 115.0 * k for k in range(6)])
YS = sorted([-7.0 - 95.0 * k for k in range(7)] + [95.0, 190.0])
YF = [310.0 + 100.0 * k for k in range(5)]


def log(*a):
    print("[city]", *a)


# ------------------------------------------------------------------ mesh builder
def auto_uv(pts):
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    if n.length < 1e-9:
        return [(p.x, p.y) for p in pts]
    n.normalize()
    if abs(n.z) > 0.999:
        return [(p.x, p.y) for p in pts]
    t = Z.cross(n).normalized()
    b = n.cross(t).normalized()
    return [(p.dot(t), p.dot(b)) for p in pts]


class MB:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.m, self.uv, self.c = [], [], [], [], []
        self.mats = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def poly(self, pts, mat, col=0.0, uv=None):
        pts = [Vector(p) for p in pts]
        if len(pts) < 3:
            return
        i0 = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i0, i0 + len(pts))))
        self.m.append(self.mi(mat))
        self.uv.append(uv or auto_uv(pts))
        self.c.append(col)

    def rect(self, o, t, u, a, b, mat, col=0.0):
        if a < 1e-4 or b < 1e-4:
            return
        o, t, u = Vector(o), Vector(t), Vector(u)
        self.poly((o, o + t * a, o + t * a + u * b, o + u * b), mat, col)

    def obox(self, o, ax, ay, az, x0, x1, y0, y1, z0, z1, mat, skip="", col=0.0):
        """Box in the right-handed frame (ax, ay, az) placed at o. skip: faces to leave out, e.g. '+y-z'."""
        o, ax, ay, az = Vector(o), Vector(ax), Vector(ay), Vector(az)
        if ax.cross(ay).dot(az) < 0.0:                       # a left-handed one came out inside out (the bin's pillars, the lamp's door): turn x round
            ax, x0, x1 = -ax, -x1, -x0
            skip = skip.replace("+x", "?x").replace("-x", "+x").replace("?x", "-x")

        def P(x, y, z):
            return o + ax * x + ay * y + az * z
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        if "-y" not in skip:
            self.rect(P(x0, y0, z0), ax, az, dx, dz, mat, col)
        if "+y" not in skip:
            self.rect(P(x1, y1, z0), -ax, az, dx, dz, mat, col)
        if "-x" not in skip:
            self.rect(P(x0, y1, z0), -ay, az, dy, dz, mat, col)
        if "+x" not in skip:
            self.rect(P(x1, y0, z0), ay, az, dy, dz, mat, col)
        if "+z" not in skip:
            self.rect(P(x0, y0, z1), ax, ay, dx, dy, mat, col)
        if "-z" not in skip:
            self.rect(P(x0, y1, z0), ax, -ay, dx, dy, mat, col)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="", col=0.0):
        self.obox((0, 0, 0), X, Y, Z, x0, x1, y0, y1, z0, z1, mat, skip, col)

    def bar(self, p0, p1, s, mat):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-5:
            return
        d.normalize()
        a = d.cross(Z) if abs(d.z) < 0.95 else d.cross(X)
        a.normalize()
        b = d.cross(a)
        self.obox(p0, a, b, d, -s / 2, s / 2, -s / 2, s / 2, 0.0, L, mat, skip="-z+z")

    def cyl(self, c, r, h, mat, n=10, axis=Z, caps=True):
        c, axis = Vector(c), Vector(axis).normalized()
        u = axis.cross(X) if abs(axis.x) < 0.9 else axis.cross(Y)
        u.normalize()
        w = axis.cross(u)
        ring = [u * (r * math.cos(2 * math.pi * k / n)) + w * (r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            a, b = ring[k], ring[(k + 1) % n]
            self.poly((c + a, c + b, c + b + axis * h, c + a + axis * h), mat)
        if caps:
            self.poly([c + p + axis * h for p in ring], mat)
            self.poly([c + p for p in reversed(ring)], mat)


    def lathe(self, prof, n, mat, c=(0.0, 0.0), mats=()):
        """A turned shape: prof is [(z, radius)] from the foot up; its picture runs round it without a seam at every facet. mats: another
        material for some of the steps, {step: name}."""
        mats, v = dict(mats), 0.0
        for i, ((z0, r0), (z1, r1)) in enumerate(zip(prof[:-1], prof[1:])):
            dv, r = math.hypot(z1 - z0, r1 - r0), 0.5 * (r0 + r1)
            for k in range(n):
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                q = [(c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z) for rr, a, z in ((r0, a0, z0), (r0, a1, z0), (r1, a1, z1), (r1, a0, z1))]
                if r1 < 1e-4:
                    q = q[:3]
                self.poly(q, mats.get(i, mat), 0.0, [(r * a0, v), (r * a1, v), (r * a1, v + dv), (r * a0, v + dv)][:len(q)])
            v += dv


# ------------------------------------------------------------------ facades
def opening(mb, o, t, n, p, wall, depth, frame, sill, rng):
    x0, x1, z0, z1, kind = p["x0"], p["x1"], p["z0"], p["z1"], p["kind"]
    d = p.get("depth", depth)

    def P(x, z, k):
        return o + t * x + Z * z + n * k
    rev = p.get("reveal", wall)
    mb.poly((P(x0, z0, 0), P(x1, z0, 0), P(x1, z0, -d), P(x0, z0, -d)), rev)
    mb.poly((P(x0, z1, -d), P(x1, z1, -d), P(x1, z1, 0), P(x0, z1, 0)), rev)
    mb.poly((P(x0, z0, 0), P(x0, z0, -d), P(x0, z1, -d), P(x0, z1, 0)), rev)
    mb.poly((P(x1, z0, -d), P(x1, z0, 0), P(x1, z1, 0), P(x1, z1, -d)), rev)
    w, h = x1 - x0, z1 - z0
    back = p.get("back", "M_City_Window")
    col = rng.random() if (rng is not None and back == "M_City_Window") else 0.0
    mb.rect(P(x0, z0, -d), t, Z, w, h, back, col)
    ay = -n                                    # frame (t, -n, Z) is right-handed: depth into the wall is +y

    def fbox(a0, a1, c0, c1, k=0.06, mat=None):
        mb.obox(o, t, ay, Z, a0, a1, d - k, d - 0.005, c0, c1, mat or frame, skip="+y")
    fw = p.get("fw", 0.06)
    if kind in ("win", "sash", "casement", "ribbon", "shop", "curtain"):
        if kind != "curtain":
            fbox(x0, x1, z0, z0 + fw)
            fbox(x0, x1, z1 - fw, z1)
            fbox(x0, x0 + fw, z0 + fw, z1 - fw)
            fbox(x1 - fw, x1, z0 + fw, z1 - fw)
        if kind == "sash":
            zm = z0 + h * 0.5
            fbox(x0 + fw, x1 - fw, zm - 0.035, zm + 0.035, k=0.09)
            if w > 1.6:                        # wide ground-floor sash: three lights
                for xm in (x0 + w / 3, x0 + 2 * w / 3):
                    fbox(xm - 0.04, xm + 0.04, z0 + fw, z1 - fw, k=0.08)
        elif kind == "casement":
            xm = x0 + w * 0.5
            fbox(xm - 0.035, xm + 0.035, z0 + fw, z1 - fw)
        elif kind in ("ribbon", "shop"):
            step = p.get("mullion", 1.5)
            k = 1
            while x0 + k * step < x1 - 0.4:
                xm = x0 + k * step
                fbox(xm - 0.035, xm + 0.035, z0 + fw, z1 - fw)
                k += 1
            if kind == "shop" and h > 2.2:
                fbox(x0 + fw, x1 - fw, z1 - 0.55, z1 - 0.48)
    if kind in ("win", "sash", "casement") and sill:
        mb.obox(o, t, ay, Z, x0 - 0.06, x1 + 0.06, -0.07, 0.0, z0 - 0.07, z0, sill, skip="+y")
    if kind == "sash" and p.get("lintel", True):
        mb.obox(o, t, ay, Z, x0 - 0.12, x1 + 0.12, -0.015, 0.0, z1, z1 + 0.2, sill, skip="+y")


def facade(mb, o, t, W, H, ops, wall, bands=(), depth=0.18, frame="M_HC_FramePaint", sill="M_HC_Concrete", rng=None):
    """Outer wall seen from outside: bottom-left corner o, running along t, W wide, H high, with openings."""
    o, t = Vector(o), Vector(t).normalized()
    n = t.cross(Z)
    ops = [p for p in ops if p["x0"] > 0.02 and p["x1"] < W - 0.02 and p["z1"] <= H]
    xs, zs = {0.0, W}, {0.0, H}
    for p in ops:
        xs.update((p["x0"], p["x1"]))
        zs.update((p["z0"], p["z1"]))
    for b in bands:
        zs.update((min(H, max(0.0, b[0])), min(H, max(0.0, b[1]))))
    xs, zs = sorted(xs), sorted(zs)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) * 0.5, (zs[j] + zs[j + 1]) * 0.5
            if any(p["x0"] < cx < p["x1"] and p["z0"] < cz < p["z1"] for p in ops):
                continue
            mat = wall
            for b in bands:
                if b[0] <= cz <= b[1]:
                    mat = b[2]
            mb.rect(o + t * xs[i] + Z * zs[j], t, Z, xs[i + 1] - xs[i], zs[j + 1] - zs[j], mat)
    for p in ops:
        opening(mb, o, t, n, p, wall, depth, frame, sill, rng)


def walls4(mb, W, D, H, front, back, left, right, wall, bands=(), rng=None, **kw):
    """Footprint x -W/2..W/2, y 0..D. Each list holds openings in that facade's own coordinates."""
    x0, x1 = -W / 2, W / 2
    facade(mb, (x0, 0, 0), X, W, H, front, wall, bands, rng=rng, **kw)
    facade(mb, (x1, D, 0), -X, W, H, back, wall, bands, rng=rng, **kw)
    facade(mb, (x0, D, 0), -Y, D, H, left, wall, bands, rng=rng, **kw)
    facade(mb, (x1, 0, 0), Y, D, H, right, wall, bands, rng=rng, **kw)


def op(x0, x1, z0, z1, kind, **kw):
    d = dict(x0=x0, x1=x1, z0=z0, z1=z1, kind=kind)
    d.update(kw)
    return d


def roof_flat(mb, W, D, H, par, wall, wt=0.3, cope="M_HC_Concrete", roof="M_City_RoofFelt"):
    x0, x1, y0, y1 = -W / 2, W / 2, 0.0, D
    if par <= 0:
        mb.rect((x0, y0, H), X, Y, W, D, roof)
        return
    a0, a1, b0, b1 = x0 + wt, x1 - wt, y0 + wt, y1 - wt
    mb.rect((a0, b0, H), X, Y, a1 - a0, b1 - b0, roof)
    mb.rect((a1, b0, H), -X, Z, a1 - a0, par, wall)
    mb.rect((a0, b1, H), X, Z, a1 - a0, par, wall)
    mb.rect((a0, b0, H), Y, Z, b1 - b0, par, wall)
    mb.rect((a1, b1, H), -Y, Z, b1 - b0, par, wall)
    Hp = H + par
    mb.rect((x0, y0, Hp), X, Y, W, wt, cope)
    mb.rect((x0, b1, Hp), X, Y, W, wt, cope)
    mb.rect((x0, b0, Hp), X, Y, wt, b1 - b0, cope)
    mb.rect((a1, b0, Hp), X, Y, wt, b1 - b0, cope)


def pitched(mb, W, D, H, rise, wall, chimneys=(), roof="M_City_Slate", gutter="M_HC_SteelPaint", stack="M_HC_Brick"):
    x0, x1, ym, R = -W / 2, W / 2, D / 2, H + rise
    mb.poly(((x0, 0, H), (x1, 0, H), (x1, ym, R), (x0, ym, R)), roof)
    mb.poly(((x1, D, H), (x0, D, H), (x0, ym, R), (x1, ym, R)), roof)
    mb.poly(((x0, D, H), (x0, 0, H), (x0, ym, R)), wall)
    mb.poly(((x1, 0, H), (x1, D, H), (x1, ym, R)), wall)
    mb.box(x0, x1, -0.14, 0.0, H - 0.13, H, gutter, skip="+y")
    mb.box(x0, x1, D, D + 0.14, H - 0.13, H, gutter, skip="-y")
    for cx in chimneys:
        a, b = max(x0, cx - 0.36), min(x1, cx + 0.36)
        mb.box(a, b, ym - 0.8, ym + 0.8, R - 0.7, R + 1.2, stack)
        for k in (-0.45, 0.0, 0.45):
            mb.cyl(((a + b) / 2, ym + k, R + 1.2), 0.1, 0.42, stack, n=6, caps=True)


def rooftop(mb, W, D, H, rng, n=3):
    for _ in range(n):
        w, d, h = rng.uniform(1.0, 2.4), rng.uniform(1.0, 2.0), rng.uniform(0.8, 1.6)
        cx, cy = rng.uniform(-W / 2 + 1.5, W / 2 - 1.5 - w), rng.uniform(1.5, D - 1.5 - d)
        mb.box(cx, cx + w, cy, cy + d, H, H + h, rng.choice(("M_HC_FramePaint", "M_City_Galv")), skip="-z")


# ------------------------------------------------------------------ buildings
def terrace(name, n, hw=5.0, st=2, sh=3.0, D=9.0, wall="M_HC_Brick", door="M_HC_SteelPaint", seed=1):
    rng = random.Random(seed)
    mb = MB(name)
    W, H = n * hw, st * sh
    front, back = [], []
    for i in range(n):
        x, m = i * hw, i % 2 == 1
        dx = (x + hw - 1.45, x + hw - 0.45) if m else (x + 0.45, x + 1.45)
        front.append(op(dx[0], dx[1], 0.15, 2.35, "door", back=door))
        wx = (x + 0.75, x + 3.05) if m else (x + 1.95, x + 4.25)
        front.append(op(wx[0], wx[1], 0.85, 2.45, "sash"))
        for s in range(1, st):
            z = s * sh
            for a, b in ((x + 0.7, x + 1.85), (x + hw - 1.85, x + hw - 0.7)):
                front.append(op(a, b, z + 0.8, z + 2.4, "sash"))
        bx = W - x - hw
        back.append(op(bx + 0.6, bx + 1.5, 0.15, 2.2, "door", back=door))
        back.append(op(bx + 2.4, bx + 3.6, 1.0, 2.2, "casement"))
        for s in range(1, st):
            back.append(op(bx + 1.6, bx + 2.8, s * sh + 0.9, s * sh + 2.2, "casement"))
    walls4(mb, W, D, H, front, back, [], [], wall, [(0.0, 0.45, "M_HC_Concrete")], rng)
    pitched(mb, W, D, H, 2.5 if D < 10 else 2.9, wall, [-W / 2 + i * hw for i in range(n + 1)])
    return mb


def shops(name, n, uw=6.0, st=3, gh=4.0, sh=3.0, D=12.0, wall="M_HC_Brick", corner=False, seed=2):
    rng = random.Random(seed)
    mb = MB(name)
    W, H, par = n * uw, gh + (st - 1) * sh, 0.8
    front, back, left, right = [], [], [], []
    for i in range(n):
        x = i * uw
        front.append(op(x + 0.35, x + uw - 1.55, 0.5, 3.05, "shop", mullion=1.6))
        front.append(op(x + uw - 1.35, x + uw - 0.35, 0.0, 2.7, "shop", mullion=9.0))
        for s in range(1, st):
            z = gh + (s - 1) * sh
            for a, b in ((x + 0.9, x + 2.2), (x + uw - 2.2, x + uw - 0.9)):
                front.append(op(a, b, z + 0.85, z + 2.45, "sash"))
        bx = W - x - uw
        back.append(op(bx + 0.8, bx + 1.8, 0.0, 2.2, "door", back="M_HC_SteelPaint"))
        for s in range(1, st):
            back.append(op(bx + 2.4, bx + 3.5, gh + (s - 1) * sh + 0.9, gh + (s - 1) * sh + 2.2, "casement"))
        paint = rng.random()      # each shop paints its own fascia (M_City_Fascia picks the colour from this)
        mb.box(-W / 2 + x + 0.1, -W / 2 + x + uw - 0.1, -0.16, 0.0, 3.15, 3.85, "M_City_Fascia", skip="+y", col=paint)
    if corner:
        # the shopfront turns the corner; windows above on both sides
        left.append(op(D - 4.6, D - 0.35, 0.5, 3.05, "shop", mullion=1.5))
        right.append(op(0.35, 4.6, 0.5, 3.05, "shop", mullion=1.5))
        for s in range(1, st):
            z = gh + (s - 1) * sh
            for c in (2.4, 6.0, 9.6):
                if c + 0.65 < D:
                    left.append(op(c - 0.65, c + 0.65, z + 0.85, z + 2.45, "sash"))
                    right.append(op(c - 0.65, c + 0.65, z + 0.85, z + 2.45, "sash"))
    bands = [(0.0, 0.5, "M_HC_Concrete"), (H, H + par, wall)]
    walls4(mb, W, D, H + par, front, back, left, right, wall, bands, rng)
    roof_flat(mb, W, D, H, par, wall)
    for i in range(n + 1):
        cx = -W / 2 + i * uw
        mb.box(max(-W / 2 + 0.3, cx - 0.4), min(W / 2 - 0.3, cx + 0.4), D * 0.5 - 0.8, D * 0.5 + 0.8, H, H + par + 1.4, "M_HC_Brick", skip="-z")
    rooftop(mb, W, D, H, rng, 2)
    return mb


def balcony(mb, x0, x1, z, deep=1.25):
    mb.box(x0, x1, -deep, 0.0, z, z + 0.2, "M_HC_Concrete", skip="+y")
    mb.box(x0, x1, -deep, -deep + 0.06, z + 0.2, z + 1.1, "M_HC_SteelPaint")
    mb.box(x0, x0 + 0.06, -deep + 0.06, 0.0, z + 0.2, z + 1.1, "M_HC_SteelPaint", skip="+y")
    mb.box(x1 - 0.06, x1, -deep + 0.06, 0.0, z + 0.2, z + 1.1, "M_HC_SteelPaint", skip="+y")


def flats(name, bays, st, D, bay=3.0, sh=3.0, wall="M_HC_Brick", balconies=True, seed=3):
    rng = random.Random(seed)
    mb = MB(name)
    W, H, par = bays * bay + 0.6, st * sh, 0.6
    front, back, left, right = [], [], [], []
    for b in range(bays):
        x = 0.3 + b * bay
        entrance = b % 4 == 1
        for s in range(st):
            z = s * sh
            if s == 0 and entrance:
                front.append(op(x + 0.7, x + 2.3, 0.0, 2.4, "shop", mullion=0.8))
            elif balconies and s > 0 and b % 2 == 0:
                front.append(op(x + 0.6, x + 2.4, z + 0.25, z + 2.45, "casement"))
                balcony(mb, -W / 2 + x + 0.15, -W / 2 + x + bay - 0.15, z)
            else:
                front.append(op(x + 0.9, x + 2.1, z + 0.9, z + 2.4, "casement"))
            if entrance and s > 0:
                back.append(op(x + 0.9, x + 2.1, z - 0.6, z + 0.6, "win"))
            elif not entrance:
                back.append(op(x + 1.0, x + 2.0, z + 1.0, z + 2.2, "casement"))
    for s in range(st):
        for side in (left, right):
            side.append(op(D / 2 - 0.6, D / 2 + 0.6, s * sh + 0.9, s * sh + 2.4, "casement"))
    bands = [(0.0, 0.5, "M_HC_Concrete")] + [(s * sh - 0.05, s * sh + 0.25, "M_HC_Concrete") for s in range(1, st)]
    walls4(mb, W, D, H + par, front, back, left, right, wall, bands, rng)
    roof_flat(mb, W, D, H, par, wall)
    mb.box(-2.0, 2.0, D * 0.4, D * 0.4 + 3.5, H, H + 2.6, wall, skip="-z")
    for k in range(3):
        ax = -W / 2 + 2.0 + k * (W - 4.0) / 2
        mb.bar((ax, D - 1.0, H), (ax, D - 1.0, H + 3.2), 0.05, "M_City_Galv")
        mb.bar((ax - 0.8, D - 1.0, H + 2.9), (ax + 0.8, D - 1.0, H + 2.9), 0.03, "M_City_Galv")
    return mb


def tower(name, st, W, D, sh=2.8, seed=4):
    rng = random.Random(seed)
    mb = MB(name)
    H, par = st * sh, 1.0

    def side(L, lobby=False):
        ops = []
        nwin = int((L - 1.2) // 1.6)
        start = (L - nwin * 1.6) / 2
        for s in range(1, st):
            for k in range(nwin):
                x = start + k * 1.6
                ops.append(op(x + 0.1, x + 1.5, s * sh + 0.85, s * sh + 2.3, "casement"))
        if lobby:
            ops.append(op(L / 2 - 3.0, L / 2 + 3.0, 0.0, 2.6, "shop", mullion=1.2))
        else:
            for k in range(2, nwin - 2, 3):
                x = start + k * 1.6
                ops.append(op(x + 0.1, x + 1.5, 0.9, 2.3, "win"))
        return ops
    bands = [(s * sh + 2.3, min(H, (s + 1) * sh + 0.85), "M_HC_Plaster") for s in range(1, st)]
    walls4(mb, W, D, H + par, side(W, True), side(W), side(D), side(D), "M_HC_Concrete", bands, rng)
    roof_flat(mb, W, D, H, par, "M_HC_Concrete")
    mb.box(-3.5, 3.5, D / 2 - 3.0, D / 2 + 3.0, H, H + 4.2, "M_HC_Concrete", skip="-z")
    mb.box(4.5, 8.0, D / 2 - 1.5, D / 2 + 1.5, H, H + 2.5, "M_City_Galv", skip="-z")
    return mb


def warehouse(name, W=40.0, D=20.0, st=4, sh=4.2, seed=5, roof="pitched"):
    rng = random.Random(seed)
    mb = MB(name)
    bay = 4.0
    nb = int(W // bay)
    m0 = (W - nb * bay) / 2
    H = st * sh
    front, back, left, right = [], [], [], []
    load = nb // 2
    for b in range(nb):
        x = m0 + b * bay
        for s in range(st):
            z = s * sh
            if b == load:
                front.append(op(x + 0.8, x + 3.2, z + (0.0 if s == 0 else 0.25), z + 3.2, "door", back="M_HC_SteelPaint"))
            elif s == 0 and b % 3 == 0:
                front.append(op(x + 0.4, x + 3.6, 0.0, 3.6, "door", back="M_HC_SteelPaint"))
            else:
                front.append(op(x + 1.2, x + 2.8, z + 1.0, z + 3.4, "sash", lintel=True))
            back.append(op(x + 1.2, x + 2.8, z + 1.0, z + 3.4, "casement"))
    for side in (left, right):
        nbs = int(D // bay)
        for b in range(nbs):
            x = (D - nbs * bay) / 2 + b * bay
            for s in range(st):
                side.append(op(x + 1.2, x + 2.8, s * sh + 1.0, s * sh + 3.4, "sash"))
    walls4(mb, W, D, H, front, back, left, right, "M_HC_Brick", [(0.0, 0.6, "M_HC_Concrete")], rng)
    if roof == "pitched":
        pitched(mb, W, D, H, 4.0, "M_HC_Brick", [-W / 2 + 0.4, W / 2 - 0.4])
    else:
        mb.rect((-W / 2, 0, H), X, Y, W, D, "M_City_RoofFelt")
    xl = -W / 2 + m0 + load * bay + 2.0
    mb.box(xl - 1.4, xl + 1.4, -1.3, 0.0, H - 1.0, H + 1.6, "M_HC_FramePaint", skip="+y")
    mb.box(xl - 0.12, xl + 0.12, -2.2, -1.3, H + 0.9, H + 1.2, "M_HC_SteelPaint")
    return mb


def office(name, W=30.0, D=20.0, st=8, sh=3.6, seed=6):
    rng = random.Random(seed)
    mb = MB(name)
    H, par = st * sh, 1.2

    def side(L):
        ops = [op(0.8, L - 0.8, s * sh + 0.95, s * sh + 2.9, "ribbon", mullion=1.5) for s in range(1, st)]
        ops.append(op(0.8, L - 0.8, 0.0, 3.2, "shop", mullion=2.0))
        return ops
    walls4(mb, W, D, H + par, side(W), side(W), side(D), side(D), "M_HC_Concrete", [], rng, depth=0.12)
    roof_flat(mb, W, D, H, par, "M_HC_Concrete")
    mb.box(-W / 4, W / 4, D * 0.25, D * 0.75, H, H + 3.5, "M_HC_SteelPaint", skip="-z")
    return mb


def modern(name, W=32.0, D=16.0, st=10, sh=3.15, seed=7):
    rng = random.Random(seed)
    mb = MB(name)
    H, par = st * sh, 1.1
    bay = 3.2
    nb = int(W // bay)
    m0 = (W - nb * bay) / 2
    front, back, left, right = [], [], [], []
    for b in range(nb):
        x = m0 + b * bay
        for s in range(st):
            z = s * sh
            if s == 0:
                front.append(op(x + 0.2, x + bay - 0.2, 0.0, 3.0, "shop", mullion=1.5))
                back.append(op(x + 0.6, x + bay - 0.6, 0.6, 2.6, "win"))
                continue
            front.append(op(x + 0.6, x + bay - 0.6, z + 0.15, z + 2.65, "win", fw=0.08))
            back.append(op(x + 0.8, x + bay - 0.8, z + 0.6, z + 2.65, "win", fw=0.08))
            if (b + s) % 2 == 0:
                x0 = -W / 2 + x + 0.25
                mb.box(x0, x0 + bay - 0.5, -1.6, 0.0, z - 0.05, z + 0.15, "M_HC_Plaster", skip="+y")
                mb.box(x0, x0 + bay - 0.5, -1.6, -1.56, z + 0.15, z + 1.15, "M_City_Window", col=0.2)
    for side in (left, right):
        for s in range(1, st):
            side.append(op(D / 2 - 1.0, D / 2 + 1.0, s * sh + 0.4, s * sh + 2.65, "win", fw=0.08))
    walls4(mb, W, D, H + par, front, back, left, right, "M_HC_Plaster", [(0.0, 0.3, "M_HC_SteelPaint")], rng,
           frame="M_HC_SteelPaint", sill=None)
    roof_flat(mb, W, D, H, par, "M_HC_Plaster", cope="M_HC_SteelPaint")
    rooftop(mb, W, D, H, rng, 4)
    return mb


def edge_guard(mb, p0, p1, z, rng):
    """Edge protection as it stands on British sites: galvanised posts clamped to the slab every 2.4 m, steel mesh panels hooked on
    to them, a toe board along the foot. The panels are hire stock: most were yellow once, some are bare, a few came from
    another firm; now and then one is out and a rope hangs there."""
    p0, p1 = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
    t = (p1 - p0).normalized()
    inward = Z.cross(t)                                    # the edges are walked anticlockwise, so the slab lies to the left
    L = (p1 - p0).length
    n = max(1, int(round(L / 2.45)))
    w = L / n
    lean = [rng.uniform(-0.035, 0.035) for _ in range(n + 1)]
    for i in range(n + 1):
        o = p0 + t * min(max(i * w, 0.06), L - 0.06) + inward * 0.09
        mb.obox(o, t, inward, Z, -0.025, 0.025, -0.02, 0.03, -0.30, 1.22, "M_City_Galv", skip="-z")
        mb.obox(o, t, inward, Z, -0.05, 0.05, 0.03, 0.34, 0.0, 0.05, "M_City_Galv", skip="-z-y")
    for i in range(n):
        dice = rng.random()
        mat = "M_City_SitePaint" if dice < 0.60 else ("M_City_Galv" if dice < 0.82 else ("M_City_SiteBlue" if dice < 0.95 else None))
        o0 = p0 + t * (i * w + 0.03) + inward * (0.055 + lean[i])
        o1 = p0 + t * ((i + 1) * w - 0.03) + inward * (0.055 + lean[i + 1])
        d0, d1 = rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02)

        def at(u, h):
            return o0 + (o1 - o0) * u + Z * (h + d0 + (d1 - d0) * u)
        if mat is None:                                    # out for the hoist: a rope with a sag
            for h, sag in ((1.05, 0.10), (0.55, 0.14)):
                pts = [at(u, h - sag * 4 * u * (1 - u)) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
                for a, b in zip(pts[:-1], pts[1:]):
                    mb.bar(a, b, 0.018, "M_City_SiteBlue")
            continue
        for h, k in ((1.13, 0.032), (0.65, 0.022), (0.20, 0.026)):
            mb.bar(at(0.0, h), at(1.0, h), k, mat)
        for u in (0.0, 1.0):
            mb.bar(at(u, 0.02), at(u, 1.13), 0.028, mat)
        wires = 11
        for k in range(1, wires):
            mb.bar(at(k / wires, 0.20), at(k / wires, 1.13), 0.009, mat)
        a, b, c, e = at(0.0, 0.015), at(1.0, 0.015), at(1.0, 0.175), at(0.0, 0.175)
        off = inward * 0.012
        mb.poly((a - off, b - off, c - off, e - off), mat)
        mb.poly((b + off, a + off, e + off, c + off), mat)
        mb.poly((e - off, c - off, c + off, e + off), mat)


def sheeting(mb, p0, p1, z, h, rng):
    """Reinforced sheeting tied across a bay to keep the weather out: it bellies between its ties and its lower corner has torn loose."""
    p0, p1 = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
    t = (p1 - p0).normalized()
    out = -Z.cross(t)
    L, nu, nv = (p1 - p0).length, 14, 8
    ph = rng.uniform(0, 6.28)
    torn = rng.choice((0, 1, 1))
    rows = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            belly = 0.16 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.035 * math.sin(u * 21.0 + ph + 2.0 * v) + 0.02 * math.sin(u * 47.0 + ph)
            loose = max(0.0, 1.0 - math.hypot((1.0 - u) / 0.45, v / 0.55)) if torn else 0.0
            row.append(p0 + t * (L * u - 0.5 * loose) + Z * (h * v + 0.55 * loose * loose - 0.04 * (1 - v) * abs(math.sin(u * 9.0 + ph))) + out * (belly + 0.5 * loose))
        rows.append(row)
    for j in range(nv):
        for i in range(nu):
            q = (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])
            mb.poly(q, "M_City_SiteSheet")
            mb.poly((q[3], q[2], q[1], q[0]), "M_City_SiteSheet")


def frame(name, W=36.0, D=18.0, st=12, sh=3.15, built=10, seed=8):
    rng = random.Random(seed)
    mb = MB(name)
    xs = [-W / 2 + 0.3 + k * (W - 0.6) / round(W / 6) for k in range(int(round(W / 6)) + 1)]
    ys = [0.3 + k * (D - 0.6) / round(D / 6) for k in range(int(round(D / 6)) + 1)]
    for s in range(built):
        z = s * sh
        for x in xs:
            for y in ys:
                if s == built - 1 and rng.random() < 0.4:
                    continue
                mb.box(x - 0.22, x + 0.22, y - 0.22, y + 0.22, z, z + sh - 0.3, "M_HC_Concrete", skip="-z+z")
        zt = (s + 1) * sh
        if s < built - 1 or rng.random() < 0.6:
            mb.box(-W / 2, W / 2, 0.0, D, zt - 0.3, zt, "M_HC_Concrete")
            guard = random.Random(seed * 100 + s)          # its own dice, so the rest of the frame stays as it was
            edge_guard(mb, (-W / 2, 0.0), (W / 2, 0.0), zt, guard)
            edge_guard(mb, (W / 2, 0.0), (W / 2, D), zt, guard)
            edge_guard(mb, (W / 2, D), (-W / 2, D), zt, guard)
            edge_guard(mb, (-W / 2, D), (-W / 2, 0.0), zt, guard)
            if 2 < s < built - 2:                          # below that the brick slips are up
                for _ in range(guard.choice((0, 1, 1, 2))):
                    side = guard.random() < 0.7
                    x = guard.choice(xs[:-1])
                    y = guard.choice(ys[:-1])
                    if side:
                        sheeting(mb, (x + 0.3, -0.09), (x + 5.6, -0.09), zt, sh - 0.35, guard)
                    else:
                        sheeting(mb, (-W / 2 - 0.09, y + 5.4), (-W / 2 - 0.09, y + 0.3), zt, sh - 0.35, guard)
    mb.box(-W / 2, W / 2, 0.0, D, -0.3, 0.0, "M_HC_Concrete", skip="-z")
    core_h = (built + 1) * sh
    mb.box(-3.2, 3.2, D / 2 - 4.0, D / 2 + 4.0, 0.0, core_h, "M_HC_Concrete", skip="-z")
    # rebar starters on the top columns and formwork for the next floor
    ztop = built * sh
    for x in xs[::2]:
        for y in ys:
            for dx in (-0.12, 0.12):
                mb.bar((x + dx, y, ztop), (x + dx, y, ztop + 1.2), 0.025, "M_HC_Rebar")
    for k in range(4):
        x = rng.uniform(-W / 2 + 2, W / 2 - 6)
        y = rng.uniform(1, D - 4)
        mb.box(x, x + 2.4, y, y + 1.2, ztop, ztop + rng.uniform(0.3, 1.0), "M_HC_FramePaint", skip="-z")
    # first floors already clad in brick slips on the street side
    for s in range(1, 3):
        z = s * sh
        for i in range(len(xs) - 1):
            if rng.random() < 0.7:
                a, b = xs[i] + 0.22, xs[i + 1] - 0.22
                mb.box(a, b, -0.12, 0.0, z - 0.3 + 0.3, z + sh - 0.3, "M_HC_Brick")
    return mb


def crane(name, Hm=56.0, jib=50.0, cj=14.0):
    mb = MB(name)
    c, s = "M_City_Crane", 0.8
    corners = [(-s, -s), (s, -s), (s, s), (-s, s)]
    mb.box(-3.0, 3.0, -3.0, 3.0, -0.2, 0.8, "M_HC_Concrete", skip="-z")
    for (cx, cy) in corners:
        mb.bar((cx, cy, 0.8), (cx, cy, Hm), 0.16, c)
    k = 0
    z = 0.8
    while z + 2.0 <= Hm:
        z0, z1 = z, z + 2.0
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            mb.bar((a[0], a[1], z1), (b[0], b[1], z1), 0.08, c)
            if k % 2 == 0:
                mb.bar((a[0], a[1], z0), (b[0], b[1], z1), 0.07, c)
            else:
                mb.bar((b[0], b[1], z0), (a[0], a[1], z1), 0.07, c)
        z += 2.0
        k += 1
    zt = Hm
    mb.box(-1.3, 1.3, -1.3, 1.3, zt, zt + 1.2, c)
    mb.box(0.9, 3.1, -2.1, -0.5, zt - 0.4, zt + 1.9, "M_City_Window", col=0.1)
    mb.box(0.9, 3.1, -2.1, -0.5, zt + 1.9, zt + 2.0, c)
    zb, zr = zt + 1.2, zt + 2.7
    # jib: triangular lattice along +X
    L0 = 1.3
    xj = [L0 + i * 2.5 for i in range(int((jib - L0) // 2.5) + 1)]
    for (y, zz) in ((-0.7, zb), (0.7, zb), (0.0, zr)):
        mb.bar((L0, y, zz), (xj[-1], y, zz), 0.12, c)
    for i, x in enumerate(xj):
        mb.bar((x, -0.7, zb), (x, 0.7, zb), 0.06, c)
        mb.bar((x, -0.7, zb), (x, 0.0, zr), 0.06, c)
        mb.bar((x, 0.7, zb), (x, 0.0, zr), 0.06, c)
        if i + 1 < len(xj):
            mb.bar((x, -0.7, zb), (xj[i + 1], 0.0, zr), 0.05, c)
            mb.bar((x, 0.7, zb), (xj[i + 1], 0.0, zr), 0.05, c)
    # counter-jib with its concrete counterweights
    for y in (-0.9, 0.9):
        mb.bar((-1.3, y, zb), (-cj, y, zb), 0.14, c)
    for i in range(int(cj // 2.5)):
        x = -1.3 - i * 2.5
        mb.bar((x, -0.9, zb), (x, 0.9, zb), 0.07, c)
    mb.box(-cj + 0.2, -cj + 3.4, -1.0, 1.0, zb - 2.4, zb, "M_HC_Concrete")
    # tower head and ties
    apex = Vector((0.0, 0.0, zt + 9.0))
    for (cx, cy) in corners:
        mb.bar((cx * 1.2, cy * 1.2, zt + 1.2), apex, 0.12, c)
    mb.bar(apex, (jib * 0.62, 0.0, zr), 0.05, c)
    mb.bar(apex, (jib * 0.3, 0.0, zr), 0.05, c)
    mb.bar(apex, (-cj + 0.5, 0.0, zb), 0.05, c)
    # trolley, rope and hook block
    xt = jib * 0.55
    mb.box(xt - 0.6, xt + 0.6, -0.8, 0.8, zb - 0.5, zb, c)
    mb.bar((xt, 0.0, zb - 0.5), (xt, 0.0, zb - 22.0), 0.03, "M_HC_SteelPaint")
    mb.box(xt - 0.3, xt + 0.3, -0.25, 0.25, zb - 23.2, zb - 22.0, c)
    return mb


def sky_glass(name, W, D, h, sh=3.8, wall="M_HC_SteelPaint", seed=9):
    rng = random.Random(seed)
    mb = MB(name)
    floors = int(h // sh)
    H = floors * sh

    def side(L):
        nb = int(L // 3.0)
        m0 = (L - nb * 3.0) / 2
        ops = [op(m0 + b * 3.0 + 0.1, m0 + b * 3.0 + 2.9, s * sh + 0.45, s * sh + sh - 0.3, "curtain", depth=0.08)
               for s in range(1, floors) for b in range(nb)]
        ops.append(op(m0 + 0.1, L - m0 - 0.1, 0.0, sh * 2 - 0.3, "shop", mullion=3.0))
        return ops
    walls4(mb, W, D, H, side(W), side(W), side(D), side(D), wall, [], rng, depth=0.08)
    w2, d2 = W * 0.7, D * 0.7
    mb.box(-w2 / 2, w2 / 2, (D - d2) / 2, (D + d2) / 2, H, H + 8.0, wall, skip="-z")
    mb.rect((-W / 2, 0, H), X, Y, W, D, "M_City_RoofFelt")
    mb.bar((0, D / 2, H + 8.0), (0, D / 2, H + 30.0), 0.5, "M_City_Galv")
    return mb


def sky_stone(name, W, D, h, sh=3.6, seed=10):
    rng = random.Random(seed)
    mb = MB(name)
    floors = int(h // sh)
    lo = int(floors * 0.62)
    H1 = lo * sh

    def side(L, f0, f1):
        nb = int((L - 1.0) // 2.4)
        m0 = (L - nb * 2.4) / 2
        return [op(m0 + b * 2.4 + 0.5, m0 + b * 2.4 + 1.9, (s - f0) * sh + 0.9, (s - f0) * sh + 2.9, "casement")
                for s in range(max(1, f0), f1) for b in range(nb)]
    walls4(mb, W, D, H1, side(W, 0, lo), side(W, 0, lo), side(D, 0, lo), side(D, 0, lo), "M_HC_Plaster", [], rng)
    mb.rect((-W / 2, 0, H1), X, Y, W, D, "M_City_RoofFelt")
    w2, d2 = W * 0.66, D * 0.66
    top = MB("tmp")
    walls4(top, w2, d2, (floors - lo) * sh, side(w2, lo, floors), side(w2, lo, floors), side(d2, lo, floors), side(d2, lo, floors),
           "M_HC_Plaster", [], rng)
    off = Vector((0.0, (D - d2) / 2, H1))
    for f, mi, uv, c in zip(top.f, top.m, top.uv, top.c):
        mb.poly([top.v[i] + off for i in f], top.mats[mi], c)
    Ht = H1 + (floors - lo) * sh
    mb.box(-w2 / 2, w2 / 2, (D - d2) / 2, (D + d2) / 2, Ht, Ht + 0.01, "M_City_RoofFelt", skip="-z-x+x-y+y")
    mb.box(-w2 / 4, w2 / 4, D / 2 - d2 / 4, D / 2 + d2 / 4, Ht, Ht + 6.0, "M_HC_Plaster", skip="-z")
    return mb


# ------------------------------------------------------------------ props
def lamp(name):
    """A British tubular steel lighting column, 8 m to the lantern: a 170 mm base with its door on the pavement's side, a shoulder at
    3 m where the shaft goes on thinner, a welded elbow and a long sodium lantern over the road (-Y). The 20 signs clamp round the
    base (td_city_sign20.py wants it 85 mm in radius at 2.4 m); the lit face stays where the night levels look for it."""
    mb = MB(name)
    mb.weld = 40.0
    m, n = "M_City_StreetPaint", 16

    def ring(c, r, ax, ay):
        return [c + ax * (r * math.cos(2 * math.pi * k / n)) + ay * (r * math.sin(2 * math.pi * k / n)) for k in range(n)]

    def loft(rings, cap0=False, cap1=True):
        v = 0.0
        for p, q in zip(rings[:-1], rings[1:]):
            dv, w = (sum(q, Vector()) / len(q) - sum(p, Vector()) / len(p)).length, 0.5 * sum((p[k - 1] - p[k]).length for k in range(len(p))) / len(p) * 2.0
            for k in range(len(p)):
                j = (k + 1) % len(p)
                mb.poly((p[k], p[j], q[j], q[k]), m, 0.0, [(w * k, v), (w * (k + 1), v), (w * (k + 1), v + dv), (w * k, v + dv)])
            v += dv
        if cap0:
            mb.poly(list(reversed(rings[0])), m)
        if cap1:
            mb.poly(rings[-1], m)
    prof = ((0.0, 0.112), (0.165, 0.112), (0.185, 0.085), (2.96, 0.085), (2.985, 0.092), (3.02, 0.092), (3.12, 0.058), (7.05, 0.047))
    rings = [ring(Vector((0, 0, z)), r, X, Y) for z, r in prof]
    # the elbow: a quarter turn of 0.5 m, then out over the road, rising a little
    for k in range(1, 7):
        t = math.radians(15.0 * k * 0.93)
        c = Vector((0, -0.50 * (1 - math.cos(t)), 7.05 + 0.50 * math.sin(t)))
        rings.append(ring(c, 0.045 - 0.0015 * k, X, Vector((0, math.cos(t), math.sin(t)))))
    rings.append(ring(Vector((0, -1.24, 7.60)), 0.030, X, Vector((0, 0.07, 1.0))))
    loft(rings)
    # the door: its plate, two hinges' shadow gap and the lock
    mb.obox((0, 0.080, 0.62), -X, Y, Z, -0.048, 0.048, -0.02, 0.0085, 0.0, 0.52, m, skip="-y")
    mb.obox((0, 0.080, 0.62), -X, Y, Z, 0.022, 0.034, 0.0085, 0.0125, 0.24, 0.252, "M_City_Galv", skip="-y")
    # the lantern: a cast spigot, a body that widens and falls away to the nose
    body = ((-1.13, 0.050, 7.535, 7.63), (-1.24, 0.075, 7.515, 7.655), (-1.34, 0.140, 7.50, 7.69), (-1.55, 0.160, 7.50, 7.70), (-1.78, 0.140, 7.50, 7.665), (-1.90, 0.085, 7.505, 7.60), (-1.93, 0.040, 7.52, 7.565))
    secs = []
    for y, w, z0, z1 in body:
        h = z1 - z0
        secs.append([Vector((x, y, z)) for x, z in ((-w, z0), (w, z0), (w, z0 + 0.42 * h), (0.86 * w, z0 + 0.76 * h), (0.45 * w, z1), (-0.45 * w, z1), (-0.86 * w, z0 + 0.76 * h), (-w, z0 + 0.42 * h))])
    loft(secs, True, True)
    mb.box(-0.13, 0.13, -1.8, -1.25, 7.47, 7.5, "M_City_Window", col=0.95)
    mb.box(-0.15, 0.15, -1.82, -1.80, 7.475, 7.50, m, skip="+z")
    mb.box(-0.15, 0.15, -1.25, -1.23, 7.475, 7.50, m, skip="+z")
    mb.cyl((0, -1.42, 7.69), 0.035, 0.055, "M_City_Rubber", n=8)                     # the photocell
    return mb


def litter_bin(name):
    """A litter bin like the ones on every British high street: a black drum on a plinth with a gold band, four mouths under a domed lid."""
    mb = MB(name)
    mb.weld = 35.0
    up = 0.13                                       # it stands on the pavement, whose top is 15 cm above the layout's zero

    def turn(prof, mat, **kw):
        mb.lathe([(z + up, r) for z, r in prof], 28, mat, **kw)
    k, gold = "M_City_StreetBlack", "M_City_BinGold"
    turn([(-up, 0.27), (0.0, 0.275), (0.055, 0.275), (0.075, 0.255), (0.085, 0.245), (0.10, 0.258), (0.615, 0.272), (0.62, 0.280), (0.628, 0.280), (0.633, 0.273), (0.655, 0.273),
              (0.660, 0.280), (0.668, 0.280), (0.673, 0.273), (0.700, 0.274), (0.712, 0.262)], k, mats={7: gold, 11: gold})
    turn([(0.712, 0.225), (0.872, 0.225)], "M_City_Rubber")                                 # the dark inside, seen through the mouths
    for q in range(4):                                                                              # four pillars carry the lid
        a = math.pi / 4 + q * math.pi / 2
        t = Vector((-math.sin(a), math.cos(a), 0))
        mb.obox((0.236 * math.cos(a), 0.236 * math.sin(a), 0.70 + up), t, Vector((math.cos(a), math.sin(a), 0)), Z, -0.075, 0.075, -0.012, 0.022, 0.0, 0.18, k, skip="-y+z-z")
    turn([(0.866, 0.235), (0.870, 0.288), (0.892, 0.292), (0.905, 0.284), (0.945, 0.250), (0.985, 0.185), (1.012, 0.095), (1.020, 0.0)], k)
    turn([(0.712, 0.262), (0.712, 0.225)], k)
    return mb


def bollard(name):
    """A black cast-iron bollard of the kind at British kerb corners: a tapered post with collars and a domed top."""
    mb = MB(name)
    mb.weld = 35.0
    mb.lathe([(z + (0.13 if z > 0.0 else 0.0), r) for z, r in ((0.0, 0.135), (0.10, 0.135), (0.115, 0.122), (0.135, 0.118), (0.62, 0.088), (0.635, 0.100), (0.665, 0.104), (0.690, 0.100), (0.705, 0.086), (0.735, 0.082), (0.755, 0.098),
              (0.790, 0.106), (0.830, 0.100), (0.862, 0.074), (0.880, 0.036), (0.884, 0.0))], 20, "M_City_StreetBlack")
    return mb


def gully(name):
    """A road gully at the kerb: a cast-iron grate, 45 cm square, hinged on one side, in a frame that stands a few millimetres proud of the
    road. The pit under it is a black sheet just above the tarmac: nothing can lie lower than the road, which has no hole in it."""
    mb = MB(name)
    iron, S, t = "M_City_Iron", 0.235, 0.034
    mb.rect((-S, -S, 0.0015), X, Y, 2 * S, 2 * S, "M_City_Void")
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):                                      # the frame, sloping off to the road
        ax, ay = Vector((sx, sy, 0)), Vector((-sy, sx, 0))
        p = [ax * S - ay * S, ax * S + ay * S]
        q = [ax * (S - t) - ay * (S - t), ax * (S - t) + ay * (S - t)]
        o = [ax * (S + 0.012) - ay * (S + 0.012), ax * (S + 0.012) + ay * (S + 0.012)]
        up = lambda v, h: Vector((v.x, v.y, h))
        mb.poly([up(o[0], 0.0), up(o[1], 0.0), up(p[1], 0.007), up(p[0], 0.007)], iron)
        mb.poly([up(p[0], 0.007), up(p[1], 0.007), up(q[1], 0.007), up(q[0], 0.007)], iron)
        mb.poly([up(q[0], 0.007), up(q[1], 0.007), up(q[1], 0.0015), up(q[0], 0.0015)], iron)
    L = S - t - 0.004
    for i in range(9):                                                                      # bars across the traffic, so that a bicycle's wheel does not drop in
        x = -0.172 + 0.043 * i
        mb.box(x - 0.0105, x + 0.0105, -L, L, 0.0015, 0.0062, iron, skip="-z")
    mb.box(-L, L, -0.014, 0.014, 0.0015, 0.0056, iron, skip="-z")
    for sy in (-1, 1):
        mb.box(L - 0.012, L + 0.016, sy * 0.13 - 0.024, sy * 0.13 + 0.024, 0.0015, 0.0076, iron, skip="-z")      # the hinges
    return mb


def beacon(name):
    """Belisha beacon: a pole in 0.3 m black and white bands with an amber globe on top, the mark of a UK zebra crossing."""
    mb = MB(name)
    mb.cyl((0, 0, 0), 0.075, 0.12, "M_HC_SteelPaint", n=10)
    for i in range(8):
        mb.cyl((0, 0, 0.12 + 0.3 * i), 0.055, 0.3, "M_City_LineWhite" if i % 2 else "M_HC_SteelPaint", n=10, caps=False)
    mb.cyl((0, 0, 2.52), 0.055, 0.2, "M_HC_SteelPaint", n=10, caps=False)
    mb.cyl((0, 0, 2.72), 0.08, 0.05, "M_HC_SteelPaint", n=10)
    c, r, nu, nv = Vector((0, 0, 2.93)), 0.17, 12, 7
    ring = lambda j: [c + Vector((r * math.sin(math.pi * j / nv) * math.cos(2 * math.pi * i / nu),
                                  r * math.sin(math.pi * j / nv) * math.sin(2 * math.pi * i / nu),
                                  -r * math.cos(math.pi * j / nv))) for i in range(nu)]
    for j in range(nv):
        a, b = ring(j), ring(j + 1)
        for i in range(nu):
            i2 = (i + 1) % nu
            if j == 0:
                mb.poly((a[i], b[i2], b[i]), "M_City_Beacon")
            elif j == nv - 1:
                mb.poly((a[i], a[i2], b[i]), "M_City_Beacon")
            else:
                mb.poly((a[i], a[i2], b[i2], b[i]), "M_City_Beacon")
    return mb


def heras(name):
    """A site fence panel, 3.5 m of round tube and welded wire, in two feet that lie across it. The next one stands 4 cm on and shares the clamps.
    td_ue_rim.py brings it in when this FBX has changed (-- only=SM_City_Heras) and gives it its collision."""
    mb = MB(name)
    mb.weld = 35.0
    g, hw = "M_City_Galv", 1.73
    # nobody's panel is flat any more: the wire bellies out a little, and somebody has leant on it. Never 3 cm: the notices hang there
    out = lambda x, z: 0.011 * math.sin(math.pi * (x + hw) / (2 * hw)) * math.sin(math.pi * (z - 0.17) / 1.815) + 0.011 * math.exp(-((x - 0.62) / 0.42) ** 2 - ((z - 0.80) / 0.30) ** 2)

    def pipe(p0, p1, r, n=12, caps=False):
        mb.cyl(p0, r, (Vector(p1) - Vector(p0)).length, g, n, Vector(p1) - Vector(p0), caps)

    def wire(pts, r):
        """Four-sided and in one piece; two millimetres and a half to the side is thicker than the real thing, or it would be gone from ten metres on."""
        d = (Vector(pts[-1]) - Vector(pts[0])).normalized()
        u = d.cross(Y).normalized()
        ring = [u * r, Y * r, u * -r, Y * -r]
        for p, q in zip(pts[:-1], pts[1:]):
            for k in range(4):
                a, b = ring[k], ring[(k + 1) % 4]
                mb.poly((Vector(p) + a, Vector(q) + a, Vector(q) + b, Vector(p) + b), g)
    for x in (-hw, hw):
        pipe((x, 0, 0.02), (x, 0, 2.02), 0.0212, caps=True)
    for z in (0.17, 1.985):
        pipe((-hw, 0, z), (hw, 0, z), 0.0190)
    for i in range(1, 35):
        x = -hw + 2 * hw * i / 35
        wire([(x, out(x, 0.17 + 1.815 * k / 7), 0.17 + 1.815 * k / 7) for k in range(8)], 0.0027)
    for z in (0.43, 0.69, 0.95, 1.21, 1.47, 1.73):
        wire([(-hw + 2 * hw * k / 14, out(-hw + 2 * hw * k / 14, z) + 0.004, z) for k in range(15)], 0.0027)
    for z in (0.66, 1.52):                                        # clamps to the next panel
        mb.box(hw - 0.026, hw + 0.066, -0.031, 0.031, z, z + 0.048, g)
        mb.cyl((hw + 0.020, -0.058, z + 0.024), 0.0065, 0.112, g, 6, Y)
    for x, a, b, h in ((hw + 0.02, 0.115, 0.350, 0.140), (-hw, 0.100, 0.310, 0.122)):      # the second one all but vanishes in its neighbour
        rings = [[(x + sx * (a - i), sy * (b - j), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, j, z in ((0.0, 0.0, 0.0), (0.0, 0.0, h - 0.045), (0.022, 0.050, h))]
        for lo, hi in zip(rings[:-1], rings[1:]):
            for k in range(4):
                mb.poly((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]), "M_HC_Concrete")
        mb.poly(rings[-1], "M_HC_Concrete")
    return mb


def extrude_profile(mb, prof, w, side_mat, skin_mats, skip_edges=()):
    """prof: (x, z) counter-clockwise seen from -Y; extruded from y=-w to y=+w."""
    mb.poly([(x, -w, z) for x, z in prof], side_mat)
    mb.poly([(x, w, z) for x, z in reversed(prof)], side_mat)
    for i in range(len(prof)):
        if i in skip_edges:
            continue
        (x0, z0), (x1, z1) = prof[i], prof[(i + 1) % len(prof)]
        mat = skin_mats[i] if isinstance(skin_mats, (list, tuple)) else skin_mats
        mb.poly(((x0, w, z0), (x1, w, z1), (x1, -w, z1), (x0, -w, z0)), mat)


def hatchback(name, L=4.2, W=1.76):
    """A five-door family hatchback, built in cross-sections so it has a real shape: a bonnet that slopes to the nose,
    sills and wheel arches, a narrower glasshouse with a raked screen and hatch, bumpers, lights, mirrors and UK
    plates (white front, yellow back). Paint is picked per car by the material."""
    mb = MB(name)
    paint, glass, rub = "M_City_CarPaint", "M_City_Window", "M_City_Rubber"
    xw = 1.35                                   # wheel centres at +-xw
    xs = [-2.10, -2.02, -1.78, -1.70, -1.55, -1.35, -1.15, -1.00, -0.92, 0.0, 0.92, 1.00, 1.15, 1.35, 1.55, 1.70, 1.78, 2.02, 2.10]

    def bottom(x):
        for c in (-xw, xw):
            if abs(x - c) <= 0.36:
                return 0.31 + math.sqrt(max(0.0, 0.36 ** 2 - (x - c) ** 2)) * 0.98
        return 0.30 if abs(x) > 2.0 else 0.22

    def belt(x):
        if x > 0.92:
            return 0.95 - (x - 0.92) / (2.10 - 0.92) * 0.17      # bonnet falls to the nose
        if x < -1.95:
            return 0.98
        return 0.96 + 0.02 * max(0.0, -x) / 2.0

    def width(x):
        return W * (0.94 if abs(x) > 2.0 else (0.985 if abs(x) > 1.75 else 1.0))

    rings = []
    for x in xs:
        z0, zb, w = bottom(x), belt(x), width(x)
        rings.append([Vector((x, -0.46 * w, z0)), Vector((x, 0.46 * w, z0)), Vector((x, 0.5 * w, z0 + 0.10)), Vector((x, 0.5 * w, zb - 0.06)),
                      Vector((x, 0.46 * w, zb)), Vector((x, -0.46 * w, zb)), Vector((x, -0.5 * w, zb - 0.06)), Vector((x, -0.5 * w, z0 + 0.10))])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(8):
            k2 = (k + 1) % 8
            mb.poly((a[k], a[k2], b[k2], b[k]), paint)
    mb.poly(rings[-1], paint)
    mb.poly(list(reversed(rings[0])), paint)
    # glasshouse: raked screen, roof, hatch glass; sides are glass with the roof in paint
    cab = [(0.92, 0.0), (0.62, 0.24), (0.22, 0.47), (-0.40, 0.49), (-1.00, 0.49), (-1.30, 0.47), (-1.66, 0.28), (-1.95, 0.02)]
    crings = []
    for x, h in cab:
        zb, w = belt(x), width(x)
        crings.append([Vector((x, 0.45 * w, zb)), Vector((x, 0.37 * w, zb + h)), Vector((x, -0.37 * w, zb + h)), Vector((x, -0.45 * w, zb))])
    for i in range(len(crings) - 1):
        a, b = crings[i + 1], crings[i]            # rear to front keeps the faces looking out
        for k in range(3):
            q = (a[k], a[k + 1], b[k + 1], b[k])
            mat = glass
            if k == 1:
                n = (q[1] - q[0]).cross(q[3] - q[0])
                mat = paint if n.length > 0 and abs(n.normalized().z) > 0.9 else glass
            mb.poly(q, mat)
    # wheels with hub caps, dark arch liners, bumpers, lights, mirrors, plates
    for x in (xw, -xw):
        for side in (-1.0, 1.0):
            y0 = side * (W / 2 - 0.02) - (0.2 if side > 0 else 0.0)
            mb.cyl((x, y0, 0.31), 0.31, 0.2, rub, n=14, axis=Y)
            mb.cyl((x, side * (W / 2 - 0.015) - (0.006 if side > 0 else 0.0), 0.31), 0.19, 0.006, "M_City_Galv", n=10, axis=Y)
            yi = side * (W / 2 - 0.24)
            a, b = sorted((yi, side * (W / 2 - 0.03)))
            mb.box(x - 0.36, x + 0.36, a, b, 0.62, 0.68, rub)
    for xa, xb in ((2.02, 2.15), (-2.15, -2.02)):
        mb.box(xa, xb, -0.45 * W, 0.45 * W, 0.24, 0.46, rub)
    for side in (-1.0, 1.0):
        a, b = sorted((side * 0.24 * W, side * 0.43 * W))
        mb.box(2.04, 2.105, a, b, 0.6, 0.71, glass, col=0.95)
        a, b = sorted((side * 0.30 * W, side * 0.46 * W))
        mb.box(-2.105, -2.03, a, b, 0.72, 0.88, "M_City_TailLight")
        a, b = sorted((side * 0.5 * W, side * (0.5 * W + 0.15)))
        mb.box(0.70, 0.86, a, b, 0.98, 1.08, paint)
    mb.box(2.15, 2.16, -0.26, 0.26, 0.31, 0.42, "M_HC_FramePaint")
    mb.box(-2.16, -2.15, -0.26, 0.26, 0.50, 0.61, "M_City_Crane")
    return mb


def car(name, L=4.2, W=1.76, van=False):
    if not van:
        return hatchback(name, L, W)
    mb = MB(name)
    paint, glass, rub = "M_City_CarPaint", "M_City_Window", "M_City_Rubber"
    body = [(-L / 2, 0.35), (L / 2, 0.35), (L / 2, 0.95), (L / 2 - 0.45, 1.15), (L / 2 - 0.9, 1.2), (-L / 2, 1.2)]
    cab = [(L / 2 - 0.9, 1.2), (L / 2 - 1.45, 2.0), (-L / 2, 2.05), (-L / 2, 1.2)]
    extrude_profile(mb, body, W / 2, paint, paint)
    extrude_profile(mb, cab, W / 2, paint, [glass, paint, paint, paint], skip_edges=(3,))
    mb.box(L / 2 - 1.5, L / 2 - 0.95, -W / 2 - 0.005, W / 2 + 0.005, 1.25, 1.85, glass, skip="-z+z+x-x")
    mb.box(L / 2 - 0.02, L / 2 + 0.1, -0.45 * W, 0.45 * W, 0.3, 0.5, rub)
    mb.box(-L / 2 - 0.1, -L / 2 + 0.02, -0.45 * W, 0.45 * W, 0.3, 0.5, rub)
    mb.box(L / 2 + 0.1, L / 2 + 0.11, -0.26, 0.26, 0.34, 0.45, "M_HC_FramePaint")
    mb.box(-L / 2 - 0.11, -L / 2 - 0.1, -0.26, 0.26, 0.55, 0.66, "M_City_Crane")
    wx = L / 2 - 0.85
    for x in (wx, -wx):
        for y in (-W / 2 + 0.02, W / 2 - 0.24):
            mb.cyl((x, y, 0.33), 0.33, 0.22, rub, n=14, axis=Y)
    return mb


def pump(name):
    mb = MB(name)
    mb.box(-1.1, 1.1, -0.6, 0.6, 0.0, 1.3, "M_City_Crane")
    mb.box(-1.15, 1.15, -0.65, 0.65, 1.3, 1.4, "M_HC_SteelPaint")
    mb.cyl((1.1, 0.0, 0.5), 0.16, 0.6, "M_HC_SteelPaint", n=10, axis=X)
    mb.cyl((1.7, 0.0, 0.16), 0.16, 18.0, "M_HC_SteelPaint", n=10, axis=X)
    mb.cyl((-1.1, 0.0, 0.5), 0.16, 0.5, "M_HC_SteelPaint", n=10, axis=-X)
    return mb


def cabin(name):
    mb = MB(name)
    front = [op(1.0, 2.2, 1.0, 2.0, "win"), op(3.6, 4.6, 0.25, 2.3, "door", back="M_HC_SteelPaint")]
    walls4(mb, 6.0, 2.5, 2.6, front, [], [], [], "M_HC_FramePaint", [], random.Random(11), sill=None, depth=0.06)
    mb.rect((-3.0, 0, 2.6), X, Y, 6.0, 2.5, "M_HC_SteelPaint")
    mb.box(-3.0, 3.0, 0.0, 2.5, -0.25, 0.0, "M_HC_SteelPaint", skip="-z")
    return mb


# ------------------------------------------------------------------ ground, hole, river
def rim_r(th):
    return HOLE_R * (1.0 + 0.07 * math.sin(3 * th + 1.3) + 0.05 * math.sin(5 * th + 0.4) + 0.03 * math.sin(11 * th + 2.0))


HOLE_CY = HINGE_Y + rim_r(-math.pi / 2)


def rim_points():
    ths = sorted(set([2 * math.pi * k / 256 - math.pi for k in range(256)] +
                     [math.pi / 4 - math.pi, -math.pi / 4, math.pi / 4, 3 * math.pi / 4]))
    pts = []
    for th in ths:
        r = rim_r(th)
        x, y = HOLE_CX + r * math.cos(th), HOLE_CY + r * math.sin(th)
        if HANG_X[0] - 1.5 <= x <= HANG_X[1] + 1.5 and y < HINGE_Y + 2.7:
            y = HINGE_Y + 0.08 * math.sin(x * 3.1)          # the straight break line under the hanging block
        pts.append((th, Vector((x, y, 0.0))))
    return pts


def hash3(i, j):
    v = math.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - math.floor(v) - 0.5


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


RINGS = 6
_RING = {}


def ring_grid():
    """The ground between the rim and the edge of the square: RINGS + 1 points out along each rim ray, the street
    sagging up to 22 cm toward the hole over the first ~14 m."""
    if "grid" not in _RING:
        rim = rim_points()
        grid = []
        for th, p in rim:
            c, s = math.cos(th), math.sin(th)
            t = SQUARE / max(abs(c), abs(s))
            outer = Vector((HOLE_CX + t * c, HOLE_CY + t * s, 0.0))
            row = []
            for k in range(RINGS + 1):
                f = (k / RINGS) ** 1.6
                q = p.lerp(outer, f)
                q.z = -0.22 * (1.0 - smooth(0.0, 0.35, f)) if k > 0 else -0.18
                hz = hang_floor_z(q.x, q.y)
                if hz is not None:
                    q.z = min(q.z, hz)
                row.append(q)
            grid.append(row)
        _RING["rim"], _RING["grid"] = rim, grid
        _RING["ths"] = [th for th, _ in rim]
    return _RING["rim"], _RING["grid"]


def hang_floor_z(x, y):
    """Under the hanging block the ground follows its sunken floor: it leans HANG_TILT degrees back on its street-side
    footing (y = 0), so its underside is at -y tan(tilt). The ground there sits 8 cm below that, out to 1.5 m past the
    side walls (as far as the straight break line runs), so it never shows inside the ground floor. None outside."""
    if HANG_X[0] - 1.5 <= x <= HANG_X[1] + 1.5 and -0.5 <= y <= HINGE_Y + 0.3:
        return -max(y, 0.0) * math.tan(math.radians(HANG_TILT)) - 0.08
    return None


def _tri_z(x, y, a, b, c):
    d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
    if abs(d) < 1e-12:
        return None
    l1 = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d
    l2 = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d
    l3 = 1.0 - l1 - l2
    if min(l1, l2, l3) < -1e-6:
        return None
    return l1 * a.z + l2 * b.z + l3 * c.z


def ground_z(x, y):
    """Height of the ground mesh at (x, y): 0 except on the sagging ring around the hole. Where the ring quad is not
    flat this takes the higher of its two possible triangulations, so anything laid on it never sinks in."""
    if max(abs(x - HOLE_CX), abs(y - HOLE_CY)) >= SQUARE:
        return 0.0
    _, grid = ring_grid()
    ths, n = _RING["ths"], len(grid)
    i0 = bisect.bisect_right(ths, math.atan2(y - HOLE_CY, x - HOLE_CX)) - 1
    for di in (0, -1, 1, -2, 2, -3, 3, -4, 4):
        a, b = grid[(i0 + di) % n], grid[(i0 + di + 1) % n]
        for k in range(RINGS):
            q = (a[k], a[k + 1], b[k + 1], b[k])
            za = [_tri_z(x, y, q[0], q[1], q[2]), _tri_z(x, y, q[0], q[2], q[3])]
            zb = [_tri_z(x, y, q[1], q[2], q[3]), _tri_z(x, y, q[1], q[3], q[0])]
            za, zb = [z for z in za if z is not None], [z for z in zb if z is not None]
            if za or zb:
                return max(za + zb)
    return 0.0


def ground_mesh():
    mb = MB("SM_City_Ground")
    A = "M_REF_Asphalt"
    cx, cy, S = HOLE_CX, HOLE_CY, SQUARE
    G = GROUND
    y_r0, y_r1 = RIVER_Y
    for (x0, x1, y0, y1) in ((-G, G, -G, cy - S), (-G, G, cy + S, y_r0), (-G, cx - S, cy - S, cy + S), (cx + S, G, cy - S, cy + S),
                             (-G, G, y_r1, G)):
        mb.rect((x0, y0, 0), X, Y, x1 - x0, y1 - y0, A)
    # ring from the rim out to the square, sagging a little toward the hole
    rim, grid = ring_grid()
    n = len(grid)
    for i in range(n):
        a, b = grid[i], grid[(i + 1) % n]
        for k in range(RINGS):
            mb.poly((a[k], a[k + 1], b[k + 1], b[k]), A)
    # river walls, water, bridge
    mb.rect((G, y_r0, -6.0), -X, Z, 2 * G, 6.0, "M_HC_Concrete")
    mb.rect((-G, y_r1, -6.0), X, Z, 2 * G, 6.0, "M_HC_Concrete")
    mb.box(-37.0, -23.0, y_r0, y_r1, -1.2, 0.0, "M_HC_Concrete", skip="+z")
    mb.rect((-37.0, y_r0, 0.0), X, Y, 14.0, y_r1 - y_r0, A)
    for x0 in (-37.0, -23.6):
        mb.box(x0, x0 + 0.6, y_r0 - 2.0, y_r1 + 2.0, 0.0, 1.1, "M_HC_Concrete")
    for yp in (y_r0 + 35.0, y_r1 - 35.0):
        mb.box(-35.5, -24.5, yp - 1.5, yp + 1.5, -8.0, -1.2, "M_HC_Concrete", skip="+z")
    for y_wall, sgn in ((y_r0, -1.0), (y_r1, 1.0)):
        x = -600.0
        while x <= 600.0:
            if not (-38.0 < x < -22.0):
                mb.box(x - 0.04, x + 0.04, y_wall + sgn * 0.5 - 0.04, y_wall + sgn * 0.5 + 0.04, 0.0, 1.05, "M_HC_SteelPaint", skip="-z")
            x += 2.0
        mb.box(-600.0, 600.0, y_wall + sgn * 0.5 - 0.035, y_wall + sgn * 0.5 + 0.035, 1.05, 1.12, "M_HC_SteelPaint")
    return mb, rim


def vnoise(x, y, seed=0):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi

    def h(i, j):
        v = math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return v - math.floor(v)
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    top = a + (b - a) * u
    return top + ((c + (d - c) * u) - top) * v - 0.5


def fbm(x, y, octaves=4):
    total, amp, f = 0.0, 1.0, 1.0
    for o in range(octaves):
        total += amp * vnoise(x * f, y * f, o)
        amp *= 0.5
        f *= 2.0
    return total


def crater_mesh(rim):
    mb = MB("SM_City_Crater")
    cx, cy = HOLE_CX, HOLE_CY
    # 150 m deep: the street crust, a washed-out void under it, then near-vertical walls down to a rubble floor
    depths = [0.0, 0.35, 0.6, 1.0, 1.5, 2.0, 2.7, 3.5, 4.5] + [5.5 + 2.0 * k for k in range(18)] + [42.0 + 5.0 * k for k in range(22)] + [HOLE_DEPTH]
    rows = []
    arc = 0.0
    prev = None
    for i, (th, p) in enumerate(rim):
        if prev is not None:
            arc += (p - prev).length
        prev = p
        radial = Vector((p.x - cx, p.y - cy, 0.0)).normalized()
        hz = hang_floor_z(p.x, p.y)
        drop = min(0.0, hz + 0.18) if hz is not None else 0.0
        row = []
        for j, d in enumerate(depths):
            f = 1.0 + 0.16 * smooth(0.4, 14.0, d) - 0.08 * smooth(40.0, HOLE_DEPTH, d)
            q = Vector((cx + (p.x - cx) * f, cy + (p.y - cy) * f, -d))
            if d < 0.01:
                q.z = -0.18
            else:
                scour = 0.9 * smooth(0.3, 0.8, d) * (1.0 - smooth(2.5, 6.0, d))      # washed out under the crust
                rough = 1.9 * fbm(arc / 7.0, d / 4.5) * smooth(0.35, 2.5, d)
                gully = 1.1 * fbm(arc / 2.3 + 40.0, d / 38.0, 3) * smooth(1.0, 5.0, d)    # rain and seepage cut runnels down the walls
                ledge = 0.25 * math.sin(d * 0.9 + 3.0 * fbm(arc / 12.0, d / 30.0)) * smooth(3.0, 8.0, d)
                q += radial * (scour + rough + gully + ledge)
                q.z += 0.35 * fbm(arc / 5.0 + 11.0, d / 3.0) * smooth(0.6, 3.0, d)
            q.z += drop * (1.0 - smooth(1.5, 8.0, d))
            row.append(q)
        rows.append(row)
    n = len(rows)
    for i in range(n):
        a, b = rows[i], rows[(i + 1) % n]
        for j in range(len(depths) - 1):
            mb.poly((a[j], b[j], b[j + 1], a[j + 1]), "M_HC_BrokenCore" if j == 0 else "M_City_Soil")
    # the floor: what fell in, heaped highest under the hanging block where the north half of Halloran Court came down
    floor_rng = random.Random(150)
    bottom = [row[-1] for row in rows]
    heap = Vector((cx, HINGE_Y + 9.0, 0.0))
    rings = 7
    grid = []
    for k in range(rings + 1):
        t = k / rings
        ring = []
        for i, q in enumerate(bottom):
            p2 = Vector((q.x, q.y, 0.0)).lerp(Vector((cx, cy, 0.0)), t * 0.96)
            near = max(0.0, 1.0 - (p2 - heap).length / 30.0)
            z = -HOLE_DEPTH + 16.0 * near ** 1.4 + 5.0 * t ** 1.2 + 1.6 * fbm(p2.x / 6.0, p2.y / 6.0, 3)
            ring.append(Vector((p2.x, p2.y, z if k > 0 else q.z)))
        grid.append(ring)
    for k in range(rings):
        a_ring, b_ring = grid[k], grid[k + 1]
        for i in range(n):
            j = (i + 1) % n
            mb.poly((a_ring[i], a_ring[j], b_ring[j], b_ring[i]), "M_HC_BrokenCore")
    centre = sum(grid[-1], Vector((0.0, 0.0, 0.0))) / float(n)
    for i in range(n):
        mb.poly((grid[-1][i], grid[-1][(i + 1) % n], centre), "M_HC_BrokenCore")
    for _ in range(34):
        q = grid[floor_rng.randint(1, rings)][floor_rng.randrange(n)]
        a = floor_rng.uniform(0, math.tau)
        ax = Vector((math.cos(a), math.sin(a), floor_rng.uniform(-0.5, 0.5))).normalized()
        ay = Z.cross(ax).normalized()
        az = ax.cross(ay)
        w, l, h = floor_rng.uniform(1.0, 3.5), floor_rng.uniform(1.0, 4.0), floor_rng.uniform(0.25, 1.4)
        mat = floor_rng.choice(("M_HC_Brick", "M_HC_Concrete", "M_REF_Asphalt", "M_HC_BrokenCore"))
        mb.obox(q, ax, ay, az, -w, w, -l, l, -h * 0.5, h * 0.5, mat)
    # slabs of street that broke off and hang into the hole, and a burst water main
    rng = random.Random(77)
    picks = [k for k in range(0, n, 9) if not (HANG_X[0] - 4 < rim[k][1].x < HANG_X[1] + 4 and rim[k][1].y < 12.0)]
    for k in rng.sample(picks, min(11, len(picks))):
        th, p = rim[k]
        r = Vector((p.x - cx, p.y - cy, 0.0)).normalized()
        t = Vector((-r.y, r.x, 0.0))
        a = math.radians(rng.uniform(18.0, 62.0))
        ay = r * math.cos(a) + Z * math.sin(a)
        az = Z * math.cos(a) - r * math.sin(a)
        o = Vector((p.x, p.y, -0.2)) - r * rng.uniform(0.2, 0.8)
        w, l = rng.uniform(1.2, 2.2), rng.uniform(1.6, 3.2)
        mb.obox(o, -t, ay, az, -w, w, -l, 0.3, -0.08, 0.0, "M_REF_Asphalt")
        mb.obox(o, -t, ay, az, -w, w, -l, 0.3, -0.34, -0.08, "M_HC_BrokenCore", skip="+z")
    for k in rng.sample(picks, 3):
        th, p = rim[k]
        r = Vector((p.x - cx, p.y - cy, 0.0)).normalized()
        mb.cyl(Vector((p.x, p.y, -1.7)) + r * 1.5, 0.22, rng.uniform(2.6, 3.4), "M_HC_Rebar", n=12, axis=-r + Z * -0.12)
    return mb


def markings_mesh():
    """Road paint: a dashed white centre line on every street (2 m of line, 4 m of road), double yellows for 15 m either side of each
    junction on both kerbs (no parking at junctions) and along the shops of Halloran Road, there broken by a loading bay, and a zebra
    crossing on Halloran Road between the blocks. The yellows stop at the gullies and end in a bar across."""
    mb = MB("SM_City_Markings")
    white, yellow = "M_City_LineWhite", "M_City_LineYellow"
    z = 0.012

    def quad(x0, y0, x1, y1, mat):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        if min(max(abs(px - HOLE_CX), abs(py - HOLE_CY)) for px in (x0, x1) for py in (y0, y1)) >= SQUARE:
            mb.rect((x0, y0, z), X, Y, x1 - x0, y1 - y0, mat)
            return
        # on the ring that sags toward the hole: 1 m pieces, each corner on the ground
        along_x = (x1 - x0) >= (y1 - y0)
        L = (x1 - x0) if along_x else (y1 - y0)
        n = max(1, int(math.ceil(L / 1.0)))
        for i in range(n):
            if along_x:
                a0, a1 = x0 + L * i / n, x0 + L * (i + 1) / n
                pts = ((a0, y0), (a1, y0), (a1, y1), (a0, y1))
            else:
                a0, a1 = y0 + L * i / n, y0 + L * (i + 1) / n
                pts = ((x0, a0), (x1, a0), (x1, a1), (x0, a1))
            mb.poly([(px, py, ground_z(px, py) + z) for px, py in pts], mat)

    def yellows(q, lo, a0, a1, side, ends=(True, True)):
        """No waiting at any time from a0 to a1: two lines, a gap at every gully (kerb_details sets them 24 m apart from lo + 17)."""
        cuts, g = [a0], lo + 17.0
        while g < a1:
            if a0 < g:
                cuts += [g - 0.31, g + 0.31]
            g += 24.0
        cuts.append(a1)
        for s0, s1 in zip(cuts[0::2], cuts[1::2]):
            for k in (0, 1):
                b = side * (CURB - 0.25 - k * 0.15)
                if s1 - s0 > 0.1:
                    q(s0, s1, b - 0.0375, b + 0.0375, yellow)
        for a, d, on in ((a0, 1.0, ends[0]), (a1, -1.0, ends[1])):                          # the bar that says: here it ends
            if on:
                q(a - d * 0.075, a, side * (CURB - 0.4375), side * (CURB - 0.13), yellow)

    def street(c, lo, hi, crossings, along_x, skip=lambda t: False):
        def q(a0, a1, b0, b1, mat):                     # a along the street, b across it
            if along_x:
                quad(a0, c + b0, a1, c + b1, mat)
            else:
                quad(c + b0, a0, c + b1, a1, mat)
        t = lo + 3.0
        while t + 2.0 < hi - 3.0:
            if not any(cc - 9.0 < t + 2.0 and t < cc + 9.0 for cc in crossings) and not skip(t) and not skip(t + 2.0):
                q(t, t + 2.0, -0.05, 0.05, white)
            t += 6.0
        for cc in crossings:
            for a0, a1 in ((cc - 22.0, cc - 7.0), (cc + 7.0, cc + 22.0)):
                if a0 < lo or a1 > hi or skip(a0) or skip(a1):
                    continue
                for side in (-1.0, 1.0):
                    yellows(q, lo, a0, a1, side)

    over_river = lambda t: RIVER_Y[0] - 2.0 < t < RIVER_Y[1] + 2.0
    for c in XS:
        street(c, min(YS), max(YF), YS + YF, False, (lambda t: False) if c == -30.0 else over_river)
    for c in YS + YF:
        street(c, min(XS), max(XS), XS, True, (lambda t: 14.0 < t < 46.0) if c == -7.0 else (lambda t: False))
    for k in range(8):                                   # zebra on Halloran Road
        y0 = -11.0 + 0.25 + k * 1.0
        quad(28.5, y0, 31.5, y0 + 0.5, white)

    def strip(p0, p1, w, mat, lift=0.0):                 # a straight line of paint, w wide, laid on the ground
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        pts = ((p0[0] - nx, p0[1] - ny), (p1[0] - nx, p1[1] - ny), (p1[0] + nx, p1[1] + ny), (p0[0] + nx, p0[1] + ny))
        mb.poly([(px, py, ground_z(px, py) + z + lift) for px, py in pts], mat)

    # the shops' kerb on Halloran Road: no waiting from the junction to the zig-zags and beyond them, but for a bay where vans unload
    along = lambda a0, a1, b0, b1, mat: quad(a0, -7.0 + b0, a1, -7.0 + b1, mat)
    yellows(along, min(XS), -8.0, -4.7, -1.0, (False, True))
    yellows(along, min(XS), 5.35, 15.2, -1.0)
    yellows(along, min(XS), 44.8, 60.0, -1.0)
    bay0, bay1, edge = -4.5, 4.65, -1.86
    a = bay0
    while a + 0.6 <= bay1 + 0.01:
        along(a, a + 0.6, edge - 0.05, edge + 0.05, white)
        a += 0.905
    for a in (bay0, bay1 - 0.1):
        for k in range(3):
            along(a, a + 0.1, edge - 0.05 - k * 0.72 - 0.42, edge - 0.05 - k * 0.72, white)
    # LOADING ONLY beside it, for somebody who stands in the road and looks at the shop: strokes on a 50 x 79 field, y down
    O = [(20, 7), (30, 7), (43, 20), (43, 59), (30, 72), (20, 72), (7, 59), (7, 20), (20, 7), (30, 7)]
    letters = {"L": [[(7, 0), (7, 79)], [(7, 72), (48, 72)]], "O": [O], "A": [[(7, 79), (25, 3)], [(25, 3), (43, 79)], [(14, 54), (36, 54)]],
               "D": [[(7, 0), (7, 79)], [(7, 7), (28, 7), (43, 22), (43, 57), (28, 72), (7, 72)]], "I": [[(25, 0), (25, 79)]],
               "N": [[(7, 0), (7, 79)], [(7, 4), (43, 75)], [(43, 0), (43, 79)]],
               "G": [[(43, 22), (43, 20), (30, 7), (20, 7), (7, 20), (7, 59), (20, 72), (30, 72), (43, 59), (43, 44), (26, 44)]],
               "Y": [[(5, 0), (25, 40)], [(45, 0), (25, 40)], [(25, 36), (25, 79)]]}
    k, word = 0.36 / 79.0, "LOADING ONLY"
    step = {" ": 34, "I": 28}                                                          # how far each character moves the pen; 62 for the others
    x = 0.32 + 0.5 * k * sum(step.get(ch, 62) for ch in word)                         # he reads toward -x
    for ch in word:
        shift = 11 if ch == "I" else 0
        for line in letters.get(ch, ()):
            pts = [(x - (u - shift) * k, -7.0 + edge + 0.20 + v * k) for u, v in line]
            for i, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
                strip(p, q, 11.5 * k, white, 0.0004 * (1 + i % 2 + 2 * letters[ch].index(line)))      # strokes that cross do not lie in one plane
        x -= step.get(ch, 62) * k

    # zig-zags along both kerbs for 12 m each side (no stopping), and the give-way line 1 m back on each approach
    for a0, step in ((27.5, -2.0), (32.5, 2.0)):
        for side in (-1.0, 1.0):
            pts = [(a0 + step * i, -7.0 + side * (CURB - 0.3 if i % 2 == 0 else CURB - 0.75)) for i in range(7)]
            for q0, q1 in zip(pts[:-1], pts[1:]):
                strip(q0, q1, 0.1, white)
    for xg, (b0, b1) in ((27.5, (-7.0, -3.0)), (32.5, (-11.0, -7.0))):   # traffic keeps left: eastbound in the north lane
        yy = b0 + 0.15
        while yy + 0.6 <= b1:
            quad(xg - 0.1, yy, xg + 0.1, yy + 0.6, white)
            yy += 0.9
    return mb


def hang_footing_mesh():
    """The hanging block's footing. The block leans HANG_TILT degrees back on its street-side edge (td_hc_hanging:
    pivot at x 70, y 0), so its floor sank up to a metre at the back where the rim gave way. The concrete footing under
    it reaches 1.4 m down, so no gap opens between its walls and the slumped ground; its back shows over the hole."""
    mb = MB("SM_City_HangFooting")
    a = math.radians(HANG_TILT)
    ay = Vector((0.0, math.cos(a), -math.sin(a)))
    az = Vector((0.0, math.sin(a), math.cos(a)))
    mb.obox((HANG_X[0], 0.0, 0.0), X, ay, az, -0.03, HANG_X[1] - HANG_X[0] + 0.03, -0.03, HINGE_Y, -1.4, 0.0,
            "M_HC_FoundationSoiled", skip="+z")
    return mb


def river_mesh():
    mb = MB("SM_City_River")
    mb.rect((-GROUND, RIVER_Y[0], -4.5), X, Y, 2 * GROUND, RIVER_Y[1] - RIVER_Y[0], "M_City_Water")
    return mb


# ------------------------------------------------------------------ layout
class Layout:
    def __init__(self):
        self.items = {}
        self.boxes = []            # occupied footprints (x0, x1, y0, y1) for overlap checks

    def add(self, name, x, y, rot, z=0.0, sz=1.0, far=False):
        key = name + ("|far" if far else "")
        self.items.setdefault(key, []).append((x, y, z, rot, sz))


def footprint(x, y, rot, w, d):
    r = math.radians(rot)
    pts = []
    for (lx, ly) in ((-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d)):
        pts.append((x + lx * math.cos(r) - ly * math.sin(r), y + lx * math.sin(r) + ly * math.cos(r)))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def near_hole(x, y, margin):
    return math.hypot(x - HOLE_CX, y - HOLE_CY) < HOLE_R * 1.2 + margin


SIZES = {}
LANES = []          # (x0, x1, y) of the back streets cut through deep blocks, for the slabs


def fill_side(lay, a, b, rot, palette, rng, reserve, far=False, reserve_end=None):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    L = d.length
    if L < 1.0:
        return
    u = d / L
    s, end = reserve, L - (reserve if reserve_end is None else reserve_end)
    while True:
        opts = [p for p in palette if s + SIZES[p][0] <= end]
        if not opts:
            break
        name = rng.choice(opts)
        w = SIZES[name][0]
        c = a + u * (s + w / 2)
        lay.add(name, c.x, c.y, rot, far=far)
        s += w + rng.choice((0.0, 0.0, 0.0, 0.0, 1.2, 2.5))


def block(lay, xa, xb, ya, yb, zone, rng):
    x0, x1, y0, y1 = xa + STREET_HALF, xb - STREET_HALF, ya + STREET_HALF, yb - STREET_HALF
    far = max(abs((xa + xb) / 2 - 40), abs((ya + yb) / 2 - 40)) > 500
    res = ["SM_City_Terrace4", "SM_City_Terrace6", "SM_City_Terrace5", "SM_City_Terrace3R"]
    if zone == "residential" and rng.random() < 0.16 and (x1 - x0) > 70 and (y1 - y0) > 60:
        t = rng.choice(("SM_City_Tower16", "SM_City_Tower22"))
        rot = rng.choice((0, 180))
        cy = (y0 + y1) / 2 + (SIZES[t][1] / 2) * (1 if rot == 180 else -1)
        lay.add(t, (x0 + x1) / 2, cy, rot, far=far)
        fill_side(lay, (x0, y0), (x1, y0), 0, ["SM_City_Flats5"], rng, 14.0, far)
        fill_side(lay, (x1, y1), (x0, y1), 180, ["SM_City_Flats5"], rng, 14.0, far)
        return
    pal = {"residential": (res, res, res, res),
           "highstreet": (res, ["SM_City_ShopRow4", "SM_City_ShopRow3"], res, res),
           "riverside": (["SM_City_Warehouse", "SM_City_Flats5"], ["SM_City_Flats5", "SM_City_Office8"],
                         ["SM_City_Warehouse", "SM_City_Flats5"], ["SM_City_Warehouse", "SM_City_Flats5"]),
           "farbank": (["SM_City_Warehouse", "SM_City_WarehouseFlat", "SM_City_Office8"],) * 4,
           "uptown": (["SM_City_Office8", "SM_City_Flats5", "SM_City_ShopRow4", "SM_City_Tower16"],) * 4}[zone]
    # sides: south (faces -Y), north (+Y), west (-X), east (+X)
    reserve = max(SIZES[p][1] for side in pal for p in side) + 0.5
    reserve = max(reserve, 12.5)
    if zone in ("residential", "highstreet"):
        for (cx, cy, rot) in ((x0 + 6, y0, 0), (x1 - 6, y0, 0), (x0 + 6, y1, 180), (x1 - 6, y1, 180)):
            if rng.random() < 0.75:
                lay.add("SM_City_ShopCorner", cx, cy, rot, far=far)
    fill_side(lay, (x0, y0), (x1, y0), 0, pal[0], rng, reserve, far)
    fill_side(lay, (x1, y1), (x0, y1), 180, pal[1], rng, reserve, far)
    if zone in ("residential", "highstreet") and (y1 - y0) > 60.0:
        # a back street through the middle, terraced both sides, like the real Victorian grid (gardens behind)
        ym = (y0 + y1) / 2
        LANES.append((x0, x1, ym))
        fill_side(lay, (x0, y1), (x0, ym + 6.0), -90, pal[2], rng, reserve, far, reserve_end=0.0)
        fill_side(lay, (x0, ym - 6.0), (x0, y0), -90, pal[2], rng, 0.0, far, reserve_end=reserve)
        fill_side(lay, (x1, y0), (x1, ym - 6.0), 90, pal[3], rng, reserve, far, reserve_end=0.0)
        fill_side(lay, (x1, ym + 6.0), (x1, y1), 90, pal[3], rng, 0.0, far, reserve_end=reserve)
        fill_side(lay, (x0 + 14.0, ym + 5.0), (x1 - 14.0, ym + 5.0), 0, res, rng, 0.5, far)
        fill_side(lay, (x1 - 14.0, ym - 5.0), (x0 + 14.0, ym - 5.0), 180, res, rng, 0.5, far)
    else:
        fill_side(lay, (x0, y1), (x0, y0), -90, pal[2], rng, reserve, far)
        fill_side(lay, (x1, y0), (x1, y1), 90, pal[3], rng, reserve, far)


def estate(lay, rng):
    # Halloran Court: the intact block and the hanging block are the kit's own (already in the level)
    lay.add("SM_City_Flats6", 44.3, 0.0, 0)
    lay.add("SM_City_Flats6", 9.3, 88.0, 180)
    lay.add("SM_City_Flats6", 44.3, 88.0, 180)
    lay.add("SM_City_Flats6", 101.0, 88.0, 180)
    lay.add("SM_City_Flats6", -23.0, 44.0, -90)
    for i in range(10):
        for _ in range(20):
            x, y = rng.uniform(-8.0, 50.0), rng.uniform(18.0, 70.0)
            if not near_hole(x, y, 10.0):
                kind = rng.choice(("SM_City_Car", "SM_City_Car", "SM_City_Van"))
                lay.add(car_mesh(x, y, kind == "SM_City_Van"), x, y, rng.choice((0, 180)) + rng.uniform(-4, 4))
                break


def site(lay, rng):
    # Carrick's Riverside Yards, phase 2 under construction
    x0, x1, y0, y1 = 125 + STREET_HALF, 240 - STREET_HALF, 95 + STREET_HALF, 190 - STREET_HALF
    lay.add("SM_City_Frame12", (x0 + x1) / 2 - 22, y0 + 8, 0)
    lay.add("SM_City_Frame12", (x0 + x1) / 2 + 24, y1 - 30, 0)
    lay.add("SM_City_Crane", (x0 + x1) / 2 + 2, y0 + 40, 205)
    lay.add("SM_City_Crane", x1 - 14, y0 + 12, 120)
    for k in range(3):
        lay.add("SM_City_Cabin", x0 + 6 + k * 6.2, y1 - 6, 180)
        lay.add("SM_City_Cabin", x0 + 6 + k * 6.2, y1 - 6, 180, z=2.6)
    # the dewatering pumps along the side that faces Halloran Court
    for k in range(4):
        lay.add("SM_City_Pump", x0 + 3.0, y0 + 10 + k * 16, 180)
    x0, x1 = 240 + STREET_HALF, 355 - STREET_HALF
    fill_side(lay, (x1, y1), (x0, y1), 180, ["SM_City_Modern10"], rng, 6.0)
    fill_side(lay, (x0, y0), (x1, y0), 0, ["SM_City_Modern10"], rng, 6.0)


def hoarding_mesh():
    mb = MB("SM_City_Hoarding")
    x0, x1, y0, y1 = 125 + STREET_HALF - 1.0, 240 - STREET_HALF + 1.0, 95 + STREET_HALF - 1.0, 190 - STREET_HALF + 1.0
    h, t = 2.4, 0.06
    for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)):
        mb.box(a0, a1, b0, b1, 0.0, h, "M_HC_Plaster", skip="-z")
    k = x0
    while k <= x1:
        for y in (y0 - 0.06, y1 + 0.06):
            mb.box(k - 0.05, k + 0.05, y - 0.05, y + 0.05, 0.0, h + 0.05, "M_HC_SteelPaint", skip="-z")
        k += 2.4
    return mb


def slabs_mesh():
    mb = MB("SM_City_Slabs")
    top, side = "M_City_Paving", "M_HC_Concrete"
    for ya, yb in zip(YS[:-1], YS[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            x0, x1, y0, y1 = xa + CURB, xb - CURB, ya + CURB, yb - CURB
            if (xa, ya) == (-30.0, -7.0):
                # the street sags toward the hole here, so the pavement's sides run 30 cm down into it (taller kerb, no gap)
                w = STREET_HALF - CURB
                for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + w), (x0, x1, y1 - w, y1), (x0, x0 + w, y0 + w, y1 - w), (x1 - w, x1, y0 + w, y1 - w)):
                    mb.box(a0, a1, b0, b1, -0.3, 0.15, top, skip="-z")
                continue
            inner = "M_City_Soil" if (xa, ya) == (125.0, 95.0) else "M_City_Garden"
            w = STREET_HALF - CURB
            for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + w), (x0, x1, y1 - w, y1), (x0, x0 + w, y0 + w, y1 - w), (x1 - w, x1, y0 + w, y1 - w)):
                mb.box(a0, a1, b0, b1, 0.0, 0.15, top, skip="-z")
            mb.box(x0 + w, x1 - w, y0 + w, y1 - w, 0.0, 0.15, inner, skip="-z")
    for (x0, x1, ym) in LANES:
        mb.box(x0 - 3.0, x1 + 3.0, ym - 3.0, ym + 3.0, 0.15, 0.16, "M_REF_Asphalt", skip="-z")
        for sgn in (-1.0, 1.0):
            a, b = sorted((ym + sgn * 3.0, ym + sgn * 5.0))
            mb.box(x0 - 3.0, x1 + 3.0, a, b, 0.15, 0.22, top, skip="-z")
    for ya, yb in zip(YF[:-1], YF[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            x0, x1, y0, y1 = xa + CURB, xb - CURB, ya + CURB, yb - CURB
            w = STREET_HALF - CURB
            for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + w), (x0, x1, y1 - w, y1), (x0, x0 + w, y0 + w, y1 - w), (x1 - w, x1, y0 + w, y1 - w)):
                mb.box(a0, a1, b0, b1, 0.0, 0.15, top, skip="-z")
            mb.box(x0 + w, x1 - w, y0 + w, y1 - w, 0.0, 0.15, "M_City_Garden", skip="-z")
    return mb


# Parked cars: real models from Sketchfab (td_cars_sketchfab.py, CC BY, see CREDITS.md), picked by where the car
# stands so the rest of the layout's random draws stay as they were. Weights roughly as you see them on a British street.
CAR_TYPES = (("SM_City_CarMilano", 3), ("SM_City_CarHatch", 3), ("SM_City_CarCompact", 2), ("SM_City_CarWagon", 2),
             ("SM_City_CarSedan", 2), ("SM_City_CarSUV", 2), ("SM_City_CarCarter", 1), ("SM_City_CarMinivan", 1))


def car_mesh(x, y, van=False):
    if van:
        return "SM_City_CarMinivan"
    t = (hash3(int(round(x * 10.0)), int(round(y * 10.0))) + 0.5) * sum(w for _, w in CAR_TYPES)
    for name, w in CAR_TYPES:
        if t < w:
            return name
        t -= w
    return CAR_TYPES[0][0]


SPAWN_XY = (7.8, -1.6)        # PlayerStart_Street (td_ue_spawn.py), in Blender metres: keep props off it


def kerb_details(lay):
    """Bollards on the kerb corners of every third junction, and road gullies at the kerbs every 24 m (never in a
    junction, near the hole or on the player start). No random numbers: the rest of the layout stays as it was."""
    for i, x in enumerate(XS):
        for j, y in enumerate(YS + YF):
            if (i + j) % 3 or math.hypot(x - 40.0, y - 40.0) > 420 or near_hole(x, y, 12.0):
                continue
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for a, b in ((CURB + 0.45, CURB + 1.7), (CURB + 1.7, CURB + 0.45)):
                        bx, by = x + sx * a, y + sy * b
                        if math.hypot(bx - SPAWN_XY[0], by - SPAWN_XY[1]) > 4.0:
                            lay.add("SM_City_Bollard", bx, by, 0.0)
    lines = [("x", x) for x in XS] + [("y", y) for y in YS + YF]
    for kind, c in lines:
        lo, hi = (min(YS), max(YF)) if kind == "x" else (min(XS), max(XS))
        s = lo + 17.0
        while s < hi - 10.0:
            junction = any(abs(s - cc) < CURB + 4.0 for cc in (YS + YF if kind == "x" else XS))
            for side in (-1, 1):
                off = (CURB - 0.32) * side
                x, y = (c + off, s) if kind == "x" else (s, c + off)
                if junction or math.hypot(x - 40.0, y - 40.0) > 420 or near_hole(x, y, 12.0) \
                        or (kind == "x" and RIVER_Y[0] - 8 < y < RIVER_Y[1] + 8):
                    continue
                lay.add("SM_City_Gully", x, y, 0.0 if kind == "y" else 90.0)
            s += 24.0


def street_props(lay, rng):
    lines = [("x", x) for x in XS] + [("y", y) for y in YS + YF]
    nlamp = 0
    for kind, c in lines:
        lo, hi = (min(YS), max(YF)) if kind == "x" else (min(XS), max(XS))
        if kind == "y" and c in YS:
            hi = max(XS)
        s = lo + 10.0
        side = 1
        while s < hi - 10.0:
            x, y = (c, s) if kind == "x" else (s, c)
            if kind == "x" and RIVER_Y[0] - 8 < y < RIVER_Y[1] + 8:
                s += 32.0
                continue
            if math.hypot(x - 40.0, y - 40.0) < 480 and not near_hole(x, y, 6.0):
                off = (CURB + 0.6) * side
                if kind == "x":
                    lay.add("SM_City_Lamp", c + off, s, -90 if side > 0 else 90)
                else:
                    lay.add("SM_City_Lamp", s, c + off, 0 if side > 0 else 180)
                nlamp += 1
                # a litter bin a step along from every other lamp (not in a side street's mouth or on the spawn)
                b = s + 1.8
                bx, by = (c + off * 1.06, b) if kind == "x" else (b, c + off * 1.06)
                junction = any(abs(b - cc) < CURB + 3.0 for cc in (YS + YF if kind == "x" else XS))
                if nlamp % 2 == 0 and not junction and not near_hole(bx, by, 6.0) \
                        and math.hypot(bx - SPAWN_XY[0], by - SPAWN_XY[1]) > 4.0:
                    lay.add("SM_City_Bin", bx, by, (nlamp * 37) % 360)
            side = -side
            s += 32.0
        s = lo + 14.0
        while s < hi - 14.0:
            x, y = (c, s) if kind == "x" else (s, c)
            crossing = any(abs((y if kind == "x" else x) - cc) < 14.0 for cc in (YS + YF if kind == "x" else XS))
            if not crossing and math.hypot(x - 60.0, y - 40.0) < 280 and not near_hole(x, y, 8.0) \
                    and not (kind == "x" and RIVER_Y[0] - 8 < y < RIVER_Y[1] + 8):
                for sd in (-1, 1):
                    if rng.random() < 0.42:
                        name = car_mesh(s, c + sd, rng.random() < 0.12)
                        off = (CURB - 1.05) * sd
                        jitter = rng.uniform(-0.25, 0.25)
                        turn = rng.uniform(-2, 2)
                        if kind == "x":
                            lay.add(name, c + off, s + jitter, (90 if sd > 0 else -90) + turn)
                        elif not (c == -7.0 and 13.0 < s < 47.0):    # the zebra's zig-zags on Halloran Road
                            lay.add(name, s + jitter, c + off, (0 if sd > 0 else 180) + turn)
            s += 6.4


def zebra_beacons(lay):
    # one each end of the Halloran Road zebra, on the pavement just past the stripes
    lay.add("SM_City_Beacon", 31.9, -2.45, 0.0, z=0.15)
    lay.add("SM_City_Beacon", 31.9, -11.55, 180.0, z=0.15)


def cordon(lay, rim):
    # Heras panels 4 m back from the edge, except where the hanging block sits on the rim
    pts = []
    for th, p in rim:
        r = Vector((p.x - HOLE_CX, p.y - HOLE_CY, 0.0)).normalized()
        pts.append(p + r * 4.0)
    segs, total = [], 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        L = (b - a).length
        if L > 1e-6:
            segs.append((total, a, b, L))
            total += L
    s = 1.75
    for start, a, b, L in segs:
        while s < start + L:
            q = a.lerp(b, (s - start) / L)
            d = (b - a) / L
            if not (HANG_X[0] - 3 < q.x < HANG_X[1] + 3 and q.y < 16.0):
                lay.add("SM_City_Heras", q.x, q.y, math.degrees(math.atan2(d.y, d.x)))
            s += 3.5


def outer_ring(lay, rng):
    pal = ["SM_City_Tower16", "SM_City_Tower22", "SM_City_Office8", "SM_City_Flats5", "SM_City_Warehouse", "SM_City_ShopRow4"]
    g = 150.0
    x = -1500.0
    while x <= 1500.0:
        y = -1350.0
        while y <= 1350.0:
            inside = (min(XS) - 20 < x < max(XS) + 20) and (min(YS) - 20 < y < max(YF) + 20)
            river = RIVER_Y[0] - 60 < y < RIVER_Y[1] + 60
            if not inside and not river:
                for (ox, oy) in rng.sample(((-37, -37), (37, -37), (-37, 37), (37, 37)), rng.randint(2, 4)):
                    name = rng.choices(pal, (0.12, 0.06, 0.2, 0.25, 0.2, 0.17))[0]
                    lay.add(name, x + ox + rng.uniform(-6, 6), y + oy + rng.uniform(-6, 6), rng.choice((0, 90, 180, 270)), far=True)
            y += g
        x += g


def skyline(lay, rng):
    pal = [("SM_City_SkyGlass", 1.0), ("SM_City_SkySlab", 0.9), ("SM_City_SkyStone", 0.8), ("SM_City_Tower22", 0.5)]
    cx, cy = -1450.0, 1650.0
    x = cx - 800
    while x <= cx + 800:
        y = cy - 650
        while y <= cy + 800:
            d = math.hypot(x - cx, y - cy)
            if rng.random() < 0.85 * math.exp(-(d / 520.0) ** 2) + 0.05:
                name = rng.choices([p[0] for p in pal], [p[1] for p in pal])[0]
                sz = rng.uniform(0.75, 1.35) * (1.25 if d < 250 else 1.0)
                lay.add(name, x + rng.uniform(-18, 18), y + rng.uniform(-18, 18), rng.choice((0, 90, 180, 270)), sz=sz, far=True)
            y += 78.0
        x += 78.0
    for _ in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(900, 2100)
        x, y = 40 + r * math.cos(a), 40 + r * math.sin(a)
        if RIVER_Y[0] - 60 < y < RIVER_Y[1] + 60:
            continue
        lay.add(rng.choice(("SM_City_Tower22", "SM_City_Tower16", "SM_City_SkySlab")), x, y, rng.choice((0, 90)), far=True)


def build_layout(rim):
    rng = random.Random(SEED)
    lay = Layout()
    for ya, yb in zip(YS[:-1], YS[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            if (xa, ya) == (-30.0, -7.0):
                estate(lay, rng)
                continue
            if ya == 95.0 and xa in (125.0, 240.0):
                continue
            if ya == 95.0:
                zone = "riverside"
            elif yb == -7.0:
                zone = "highstreet"
            else:
                zone = "residential"
            block(lay, xa, xb, ya, yb, zone, rng)
    site(lay, rng)
    for ya, yb in zip(YF[:-1], YF[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            block(lay, xa, xb, ya, yb, "farbank" if ya < 500 else "uptown", rng)
    street_props(lay, rng)
    kerb_details(lay)
    zebra_beacons(lay)
    cordon(lay, rim)
    outer_ring(lay, rng)
    skyline(lay, rng)
    return lay


# ------------------------------------------------------------------ Blender objects and export
def mesh_object(mb, coll):
    me = bpy.data.meshes.new(mb.name)
    me.from_pydata([tuple(v) for v in mb.v], [], [list(f) for f in mb.f])
    for name in mb.mats:
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", mb.m)
    uvl = me.uv_layers.new(name="UVMap")
    flat = []
    for uv in mb.uv:
        for (u, v) in uv:
            flat.extend((u, v))
    uvl.uv.foreach_set("vector", flat)
    ca = me.color_attributes.new(name="Col", type='BYTE_COLOR', domain='CORNER')
    cols = []
    for f, c in zip(mb.f, mb.c):
        cols.extend((c, c, c, 1.0) * len(f))
    ca.data.foreach_set("color", cols)
    if getattr(mb, "weld", 0.0):                             # round things: one skin, smooth but for edges sharper than this angle
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(mb.weld))
    me.update()
    ob = bpy.data.objects.new(mb.name, me)
    coll.objects.link(ob)
    return ob


def export_fbx(ob):
    for o in bpy.context.scene.objects:
        if o is not None and o.select_get():
            o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_triangles=True, use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, colors_type='SRGB', path_mode='AUTO')
    ob.select_set(False)
    return os.path.getsize(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    only = [a[5:] for a in sys.argv if a.startswith("only=")]          # -- only=SM_City_Frame12: that mesh and nothing else
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    scene = bpy.context.scene
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', 1.0
    kit = bpy.data.collections.new("CITY_Kit")
    scene.collection.children.link(kit)
    bpy.context.view_layer.update()
    builders = [
        terrace("SM_City_Terrace4", 4, seed=21), terrace("SM_City_Terrace6", 6, seed=22), terrace("SM_City_Terrace5", 5, seed=23),
        terrace("SM_City_Terrace3R", 3, hw=6.0, st=3, D=10.0, wall="M_HC_Plaster", seed=24),
        shops("SM_City_ShopRow4", 4, seed=31), shops("SM_City_ShopRow3", 3, st=4, wall="M_HC_Plaster", seed=32),
        shops("SM_City_ShopCorner", 2, D=12.0, corner=True, seed=33),
        flats("SM_City_Flats5", 10, 5, 10.0, seed=41), flats("SM_City_Flats6", 6, 6, 12.6, seed=42),
        tower("SM_City_Tower16", 16, 24.0, 18.0, seed=51), tower("SM_City_Tower22", 22, 40.0, 14.0, seed=52),
        warehouse("SM_City_Warehouse", seed=61), warehouse("SM_City_WarehouseFlat", W=48.0, D=24.0, st=3, sh=5.0, seed=62, roof="flat"),
        office("SM_City_Office8", seed=71), modern("SM_City_Modern10", seed=81), frame("SM_City_Frame12", seed=91),
        crane("SM_City_Crane"),
        sky_glass("SM_City_SkyGlass", 36.0, 36.0, 180.0, seed=101), sky_glass("SM_City_SkySlab", 50.0, 22.0, 120.0, wall="M_HC_Concrete", seed=102),
        sky_stone("SM_City_SkyStone", 30.0, 30.0, 95.0, seed=103),
        lamp("SM_City_Lamp"), litter_bin("SM_City_Bin"), bollard("SM_City_Bollard"), gully("SM_City_Gully"),
        beacon("SM_City_Beacon"), heras("SM_City_Heras"), car("SM_City_Car"), car("SM_City_Van", L=5.0, W=2.0, van=True),
        pump("SM_City_Pump"), cabin("SM_City_Cabin"),
    ]
    if only:
        builders += [markings_mesh()] if "SM_City_Markings" in only else []
        for mb in builders:
            if mb.name in only:
                log(mb.name, len(mb.f), "faces", export_fbx(mesh_object(mb, kit)), "bytes")
        return
    for mb in builders:
        xs = [v.x for v in mb.v]
        ys = [v.y for v in mb.v]
        SIZES[mb.name] = (max(xs) - min(xs), max(ys))
    ground, rim = ground_mesh()
    lay = build_layout(rim)
    singles = [ground, crater_mesh(rim), river_mesh(), slabs_mesh(), hoarding_mesh(), markings_mesh(), hang_footing_mesh()]
    report = {}
    for mb in builders + singles:
        ob = mesh_object(mb, kit)
        size = export_fbx(ob)
        report[mb.name] = (len(mb.f), size)
    # layout for Unreal: cm, y flipped, yaw negated (the FBX import mirrors Y)
    batches = {}
    for key, items in lay.items.items():
        name = key.split("|")[0]
        batches[key] = {"mesh": name, "collision": not key.endswith("|far") and name not in ("SM_City_Lamp", "SM_City_Gully"),
                        "cull": 60000.0 if name.startswith("SM_City_Car") or name in ("SM_City_Van", "SM_City_Lamp", "SM_City_Bin", "SM_City_Bollard", "SM_City_Gully", "SM_City_Beacon", "SM_City_Heras", "SM_City_Pump",
                                                    "SM_City_Cabin") else 0.0,
                        "items": [[round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1), round(-rot, 2), round(sz, 3)]
                                  for (x, y, z, rot, sz) in items]}
    for mb in singles:
        batches[mb.name] = {"mesh": mb.name, "collision": mb.name not in ("SM_City_River", "SM_City_Markings"), "cull": 0.0,
                            "items": [[0, 0, 0, 0, 1.0]]}
    data = {"note": "THE DROP city layout, Unreal cm (x, y, z, yaw, z-scale); made by blender/td_city_lowbank.py",
            "hole": {"center_cm": [HOLE_CX * 100, -HOLE_CY * 100], "radius_m": HOLE_R, "depth_m": HOLE_DEPTH}, "batches": batches}
    with open(os.path.join(OUT, "TD_City_Layout.json"), "w") as f:
        json.dump(data, f)
    # review copy: the layout as collection instances
    lay_coll = bpy.data.collections.new("CITY_Layout")
    scene.collection.children.link(lay_coll)
    kit_colls = {}
    for mb in builders:
        c = bpy.data.collections.new("KIT_" + mb.name)
        c.objects.link(bpy.data.objects[mb.name])
        kit_colls[mb.name] = c
    for key, items in lay.items.items():
        name = key.split("|")[0]
        if name not in kit_colls:          # the Sketchfab cars live in their own FBX (td_cars_sketchfab.py)
            continue
        for (x, y, z, rot, sz) in items:
            e = bpy.data.objects.new(name + "_i", None)
            e.instance_type = 'COLLECTION'
            e.instance_collection = kit_colls[name]
            e.location = (x, y, z)
            e.rotation_euler = (0.0, 0.0, math.radians(rot))
            e.scale = (1.0, 1.0, sz)
            lay_coll.objects.link(e)
    for mb in builders:
        kit.objects.unlink(bpy.data.objects[mb.name])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    counts = {k: len(v) for k, v in lay.items.items()}
    log("hole centre", round(HOLE_CX, 2), round(HOLE_CY, 2))
    log("meshes", json.dumps({k: v[0] for k, v in report.items()}))
    log("instances", sum(counts.values()), json.dumps(counts))
    log("done")


main()
