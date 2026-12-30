"""THE DROP - the house over Mr Okafor's shop, as one sees it from the street: brick on all sides, two rows of sash windows, one of them lit behind its curtain, a gutter and what is
left of its downpipe, a slate roof with holes, the stump of a chimney, and on its left the wall it shared with a neighbour who is no longer there. In the shop's own frame."""
import math
import random

from mathutils import Matrix, Vector

from td_shop_building import ss, water
from td_shop_lib import S, T, TAU, Lining, fbm, n3, rotx, roty, rotz

X0, X1, Y0, Y1, TOP, FOOT = -0.30, 8.30, -3.00, 3.00, 7.20, -0.55
WIN = [      # middle y, sill z, width, height, what is behind it
    (1.42, 3.62, 0.98, 1.46, "lit"), (-1.42, 3.62, 0.98, 1.46, "net"), (1.42, 5.66, 0.98, 1.06, "dark"), (-1.42, 5.66, 0.98, 1.06, "net")]
FLOORS = (2.80, 4.98)                                                         # the neighbour's floors, on the wall they shared


def brickwear(p, inner=False):
    x, y, z = p
    # the large dirt (clouds, foot, gutter) is the material's; here only what the shape explains. damp says how much of a gutter hangs over the wall
    d = {"open": 1.0, "dirt": 0.25, "damp": 1.0 if abs(y) < Y1 - 0.01 else 0.45, "off": 0.004 * fbm(p, 2.2, 83.0)}
    if abs(x - X0) < 0.05:
        for y0, z0, w, h, _ in WIN:                                            # what runs off a sill
            if z < z0 and abs(y - y0) < w * 0.62:
                k = math.exp(-(z0 - z) / 0.9)
                d["dirt"] += 0.55 * k * (0.35 + 0.65 * ss(0.32, 0.5, abs(y - y0) / w))
        if z < 3.35:
            d["dirt"] += 0.35
        d["dirt"] += 0.7 * math.exp(-((y - 2.86) / 0.16) ** 2) * ss(2.9, 6.0, z)                                       # where the downpipe leaked
        d["open"] = 0.45 + 0.55 * ss(0.0, 0.35, 6.98 - z) if z > 6.6 else 1.0
    d["dirt"] = min(1.0, d["dirt"])
    return d


def walls():
    """The four sides, the plaster and paper of the neighbour's rooms on the left one."""
    L = Lining("SM_Shop_House")
    m = "ML_Brick"
    h = TOP - 2.88
    holes = [(y - w / 2 - Y0, y + w / 2 - Y0, z - 2.88, z + hh - 2.88) for y, z, w, hh, _ in WIN]
    L.add((X0, Y1, 2.88), (0, Y0 - Y1, 0), (0, 0, h), m, brickwear, 0.16, [(Y1 - Y0 - b, Y1 - Y0 - a, c, d) for a, b, c, d in holes], uv=lambda p: (-p.y, p.z))
    L.add((X1, Y0, FOOT), (0, Y1 - Y0, 0), (0, 0, TOP - FOOT), m, brickwear, 0.30, uv=lambda p: (p.y, p.z))
    L.add((X0, Y0, FOOT), (X1 - X0, 0, 0), (0, 0, TOP - FOOT), m, brickwear, 0.24, uv=lambda p: (p.x, p.z))
    L.add((X1, Y1, FOOT), (X0 - X1, 0, 0), (0, 0, TOP - FOOT), m, lambda p: {**brickwear(p), "dirt": 0.45}, 0.20, uv=lambda p: (-p.x, p.z))
    # beside the shopfront the brick comes down to the ground behind the pilasters
    for a, b in ((Y1, 2.70), (-2.72, Y0)):
        L.add((X0, a, FOOT), (0, b - a, 0), (0, 0, 2.90 - FOOT), m, brickwear, 0.20, uv=lambda p: (-p.y, p.z))
    # reveals of the windows
    for y, z, w, hh, _ in WIN:
        for a, e, v in (((X0, y - w / 2, z), (0.14, 0, 0), (0, 0, hh)), ((X0 + 0.14, y + w / 2, z), (-0.14, 0, 0), (0, 0, hh)), ((X0, y + w / 2, z + hh), (0.14, 0, 0), (0, -w, 0)), ((X0, y - w / 2, z), (0.14, 0, 0), (0, w, 0))):
            L.add(a, e, v, m, lambda p: {"open": 0.62, "dirt": 0.35}, 0.14, uv=lambda p: (p.x + p.y, p.z))
    # the neighbour's rooms: three layers of plaster, each with its paper, in what tatters the fall left them
    rng = random.Random(3)
    y = Y1 + 0.016
    for z0, z1, paper, s in ((FOOT + 0.45, FLOORS[0] - 0.24, "ML_PaperStripe", 11.0), (FLOORS[0] + 0.03, FLOORS[1] - 0.24, "ML_PaperRose", 23.0), (FLOORS[1] + 0.03, TOP - 0.16, "ML_Paper70", 37.0)):
        def torn(p, s=s, z0=z0, z1=z1):
            e = min(p[0] - 0.05, 7.9 - p[0], (p[2] - z0) + 0.05, (z1 - p[2]) + 0.10)
            return fbm(p, 0.75, s) * 0.9 + 0.55 * ss(0.0, 0.55, e) - 0.36

        def wear(p, s=s):
            return {"torn": max(0.0, min(1.0, 0.52 - 0.9 * torn(p) + 0.25 * fbm(p, 2.0, s + 2))), "dirt": 0.22 + 0.45 * max(0.0, fbm(p, 1.1, s + 4)), "damp": ss(0.05, 0.6, fbm(p, 0.8, s + 9)) * 0.8, "fresh": 0.9 if 5.1 < p[0] < 5.75 and (p[2] - z0) % 9 > 1.15 and (p[2] - z0) % 9 < 1.75 else 0.0}
        n, mz = 76, int((z1 - z0) / 0.105)
        pts = {}
        si, bm = L.slot(paper), L.bm
        for i in range(n + 1):
            for j in range(mz + 1):
                p = Vector((0.0 + 8.0 * i / n, y, z0 + (z1 - z0) * j / mz))
                if torn(p) > 0.0:
                    q = p + Vector((rng.uniform(-0.03, 0.03), 0.004 * n3(p, 3), rng.uniform(-0.03, 0.03) if 0 < j < mz else 0))
                    pts[(i, j)] = (bm.verts.new(q), wear(p), p)
        for i in range(n):
            for j in range(mz):
                ks = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                ks = [k for k in ks if k in pts]
                if len(ks) < 3:
                    continue
                f = bm.faces.new([pts[k][0] for k in ks])
                f.normal_update()
                if f.normal.y < 0:
                    f.normal_flip()
                f.material_index, f.smooth = si, True
                for l in f.loops:
                    _, d, p = next(v for v in (pts[k] for k in ks) if v[0] is l.vert)
                    l[L.uv].uv, l[L.uv2].uv = (-p.x, p.z), (d["torn"], 0.0)
                    l[L.col] = (d["fresh"], d["dirt"], d["damp"], 0.95)
    return L.done()


def trim():
    """Everything on the walls that is not wall."""
    s = S("SM_Shop_HouseTrim")
    W, rng = "MS_PaintWhite", random.Random(12)
    for k, (y, z, w, h, what) in enumerate(WIN):
        x = X0 + 0.115
        s.box((X0 - 0.030, y, z - 0.045), (0.170, w + 0.20, 0.090), "MS_Stone", 0.010, 2, grain=1)                      # sill and lintel
        s.box((X0 - 0.006, y, z + h + 0.105), (0.050, w + 0.30, 0.210), "MS_Stone", 0.008, 2, grain=1)
        s.box((X0 - 0.020, y, z + h + 0.112), (0.060, 0.150, 0.250), "MS_Stone", 0.010, 2, taper=1.12)
        for q in (-1, 1):
            s.box((x, y + q * (w / 2 - 0.030), z + h / 2), (0.110, 0.060, h), W, 0.005, 1, grain=2)
        for zz in (z + 0.030, z + h - 0.030):
            s.box((x, y, zz), (0.106, w - 0.004, 0.060), W, 0.005, 1, grain=1)
        drop = 0.0 if k != 3 else 0.16                                        # one upper sash has come down
        for upper in (0, 1):
            xx = x - 0.022 + 0.040 * (1 - upper) - (0.0 if upper else 0.0)
            z0 = z + 0.05 + (h / 2 - 0.045) * upper - (drop if upper else 0)
            hh = h / 2 - 0.02
            for q in (-1, 1):
                s.box((xx, y + q * (w / 2 - 0.080), z0 + hh / 2), (0.034, 0.045, hh), W, 0.004, 1, grain=2)
            for zz in (z0 + 0.024, z0 + hh - 0.020):
                s.box((xx, y, zz), (0.032, w - 0.150, 0.044), W, 0.004, 1, grain=1)
            s.box((xx, y, z0 + hh / 2), (0.022, 0.020, hh - 0.05), W, 0.003, 1, grain=2)
            for q in (-1, 1):
                s.gbox((xx + 0.004, y + q * (w / 4 - 0.047), z0 + hh / 2), (0.003, w / 2 - 0.110, hh - 0.08), "M_Shop_PaneDirty", (1, 1, 1), 0.0, skip=("-y", "+y", "-z", "+z", "+x"))
        back = X0 + 0.30
        cloth = {"lit": "M_Shop_Curtain", "net": "MS_Net", "dark": None}[what]
        if cloth:                                                             # curtains, drawn or not
            for q in ((-1, 1) if what == "lit" else (0,)):
                ww = w / 2 + 0.02 if q else w

                def fold(u, v, q=q, ww=ww, k=k):
                    yy = y + (q * w / 4 if q else 0) + (u - 0.5) * ww * (1.0 if v > 0.1 else 0.98)
                    if what == "lit" and q > 0:
                        yy += 0.05 * (1 - v)                                  # they do not quite meet
                    return (back - 0.03 + 0.022 * math.sin(u * (26 if q else 44) + k) * (0.6 + 0.4 * (1 - v)) - 0.12 * (1 - v) * 0.0, yy, z + 0.02 + v * (h - 0.05))
                s.sheet(fold, 40 if q else 70, 6, cloth, 0.002, ww, h)
        s.gbox((back + 0.10, y, z + h / 2), (0.004, w + 0.5, h + 0.5), "MS_Dark", (1, 1, 1), 0.0)
        for q in (-1, 1):
            s.gbox((X0 + 0.27, y + q * (w / 2 + 0.05), z + h / 2), (0.26, 0.004, h + 0.4), "MS_Dark", (1, 1, 1), 0.0)
        s.gbox((X0 + 0.27, y, z + h + 0.05), (0.26, w + 0.2, 0.004), "MS_Dark", (1, 1, 1), 0.0)
        s.gbox((X0 + 0.27, y, z - 0.05), (0.26, w + 0.2, 0.004), "MS_Dark", (1, 1, 1), 0.0)
    s.box((X0 - 0.015, 0, 5.32), (0.070, 6.02, 0.120), "MS_Stone", 0.012, 2, grain=1)                                   # string course, eaves
    for i in range(24):
        s.box((X0 - 0.060, -2.875 + 0.25 * i, 6.965), (0.120, 0.115, 0.075), "MS_Brick", 0.004)
    s.box((X0 - 0.060, 0, 7.045), (0.180, 6.04, 0.085), "MS_Stone", 0.010, 2, grain=1)
    # gutter, sagging at its broken end; its downpipe still holds at the top and leans out over the street
    n = 30
    prof = [(math.cos(a) * 0.058, math.sin(a) * 0.058) for a in [math.pi + math.pi * i / 8 for i in range(9)]]
    rows, si, rv = [], s.slot("MS_IronPaint"), 0.4
    for i in range(n + 1):
        y = -3.03 + 6.06 * i / n
        sag = -0.20 * ss(1.1, 3.03, y) ** 2 - 0.012 * math.sin(i * 0.9)
        rows.append([s.bm.verts.new((X0 - 0.205 + a, y, 7.085 + b + sag)) for a, b in prof] + [s.bm.verts.new((X0 - 0.205 + a * 0.90, y, 7.085 + b * 0.90 + sag)) for a, b in reversed(prof)])
    for r, q in zip(rows, rows[1:]):
        for j in range(len(r)):
            jj = (j + 1) % len(r)
            f = s.bm.faces.new((r[j], q[j], q[jj], r[jj]))
            f.normal_update()
            f.material_index, f.smooth = si, True
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (l.vert.co.y, l.vert.co.z + l.vert.co.x), (1, 0, rv, 1)
    for i in range(7):
        s.box((X0 - 0.190, -2.9 + 0.9 * i, 7.025 - 0.20 * ss(1.1, 3.03, -2.9 + 0.9 * i) ** 2), (0.150, 0.026, 0.012), "MS_IronPaint", 0.002)
    s.tube([(X0 - 0.205, 2.86, 6.86), (X0 - 0.205, 2.86, 6.70), (X0 - 0.10, 2.86, 6.55), (X0 - 0.075, 2.86, 6.40), (X0 - 0.085, 2.85, 5.6), (X0 - 0.14, 2.84, 4.75)], 0.036, "MS_IronPaint", 12)
    s.tube([(X0 - 0.17, 2.80, 4.55), (X0 - 0.42, 2.42, 3.95), (X0 - 0.78, 1.90, 3.30), (X0 - 0.92, 1.72, 3.06)], 0.036, "MS_IronPaint", 12)                       # the length that came away and leans on the cornice
    for z in (6.30, 5.35):
        s.box((X0 - 0.045, 2.86, z), (0.090, 0.130, 0.045), "MS_IronPaint", 0.004)
    # the shared wall: ends of joists, a hearth with nothing under it, a door's outline, pipes
    for zf in FLOORS:
        x = 0.35
        while x < 7.9:
            L = 0.10 + 0.42 * max(0.0, 0.5 + 0.9 * n3((x, zf, 0), 2.3))
            a = rng.uniform(-3, 7) * (L > 0.25)
            s.box((x, Y1 + L / 2, zf - 0.115), (0.050, L, 0.190), "MS_Joist", 0.005, grain=1, mat=T(x, Y1, zf - 0.115) @ rotx(-a) @ T(-x, -Y1, -zf + 0.115))
            if rng.random() < 0.55:                                            # splinters at the break
                s.box((x + rng.uniform(-0.012, 0.012), Y1 + L + 0.05, zf - 0.10 + rng.uniform(-0.05, 0.05)), (0.014, 0.16, 0.030), "MS_WoodPine", 0.001, grain=1, taper=0.3, mat=T(x, Y1, zf - 0.115) @ rotx(-a) @ T(-x, -Y1, -zf + 0.115))
            x += 0.40
        for i in range(5):                                                     # floorboards that did not let go
            x0 = 0.9 + 1.55 * i + rng.uniform(-0.3, 0.3)
            L = rng.uniform(0.22, 0.75)
            s.box((x0, Y1 + L / 2, zf + 0.012), (rng.uniform(0.5, 1.1), L, 0.024), "MS_WoodOld", 0.002, grain=0, mat=T(0, Y1, zf) @ rotx(-rng.uniform(0, 9)) @ T(0, -Y1, -zf))
    bx, zf = 3.55, FLOORS[0]
    s.box((bx, Y1 + 0.13, zf + 1.02), (1.30, 0.26, 1.98), "MS_PaintCream", 0.010, 1, grain=2)                                                                     # chimney breast
    s.box((bx, Y1 + 0.27, zf + 0.52), (1.06, 0.035, 0.98), "MS_WoodWhiteOld", 0.006, 2, grain=2)
    s.box((bx, Y1 + 0.33, zf + 1.045), (1.24, 0.170, 0.040), "MS_WoodWhiteOld", 0.008, 2, grain=0)
    for q in (-1, 1):
        s.box((bx + q * 0.44, Y1 + 0.295, zf + 0.50), (0.120, 0.040, 0.94), "MS_WoodWhiteOld", 0.006, 2, grain=2)
        s.box((bx + q * 0.44, Y1 + 0.330, zf + 0.96), (0.100, 0.110, 0.120), "MS_WoodWhiteOld", 0.012, 2, grain=2)
    s.box((bx, Y1 + 0.292, zf + 0.42), (0.62, 0.020, 0.80), "MS_Iron", 0.006, 2)
    s.box((bx, Y1 + 0.304, zf + 0.36), (0.40, 0.010, 0.56), "MS_Dark", 0.0)
    for i in range(7):
        s.cyl((bx - 0.15 + 0.05 * i, Y1 + 0.33, zf + 0.10), (bx - 0.15 + 0.05 * i, Y1 + 0.33, zf + 0.26), 0.006, "MS_Iron", 6)
    s.box((bx, Y1 + 0.34, zf + 0.10), (0.42, 0.07, 0.020), "MS_Iron", 0.003)
    s.box((bx, Y1 + 0.40, zf - 0.015), (1.20, 0.46, 0.050), "MS_Stone", 0.006, 2)                                                                                  # the hearth stone
    s.box((bx + 0.33, Y1 + 0.33, zf + 1.13), (0.13, 0.08, 0.13), "MS_WoodDark", 0.02, 3)                                                                            # a clock stayed on the shelf
    s.lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.006), (0.0, 0.008)], "MS_CardWhite", 20, mat=T(bx + 0.33, Y1 + 0.372, zf + 1.135) @ rotx(-90))
    s.cyl((bx - 0.38, Y1 + 0.33, zf + 1.065), (bx - 0.38, Y1 + 0.33, zf + 1.20), 0.030, "MS_BottleGreen", 14, r2=0.018)
    s.box((5.42, Y1 + 0.030, zf + 1.47), (0.62, 0.030, 0.62), "MS_WoodDark", 0.006, 2, mat=T(5.42, 0, zf + 1.47) @ roty(17) @ T(-5.42, 0, -zf - 1.47))              # a picture askew on its nail
    s.box((5.42, Y1 + 0.044, zf + 1.47), (0.50, 0.010, 0.50), "MS_PlasticBrown", 0.0, mat=T(5.42, 0, zf + 1.47) @ roty(17) @ T(-5.42, 0, -zf - 1.47))
    s.tube([(7.2, Y1 + 0.04, 6.6), (7.2, Y1 + 0.05, 5.2), (7.22, Y1 + 0.05, 3.6), (7.28, Y1 + 0.10, 2.9), (7.45, Y1 + 0.30, 2.55)], 0.022, "MS_Iron", 9)
    # roof
    pitch, run = 32.0, 4.42
    for side in (0, 1):
        for r in range(26):
            for c in range(25):
                d = 0.205 * r
                if d > run / math.cos(math.radians(pitch)) - 0.02:
                    continue
                y = Y0 - 0.03 + 0.245 * c + (0.122 if r % 2 else 0.0)
                if y > Y1:
                    continue
                gone = fbm((d, y * 0.9, side * 7.0), 0.8, 91.0)
                if gone > 0.30:
                    continue
                X = T(X0 - 0.17, y + 0.12, 7.13) @ roty(-pitch) if side == 0 else T(X1 + 0.12, y + 0.12, 7.13) @ rotz(180) @ roty(-pitch)
                X = X @ T(d + 0.15, 0, 0.012 + 0.008 * (gone > 0.2)) @ roty(3.0) @ rotz(rng.uniform(-1.0, 1.0) + (rng.uniform(-14, 14) if gone > 0.22 else 0))
                s.box((0, 0, 0), (0.330, 0.240, 0.009), "MS_Slate", 0.0, mat=X, grain=0, edge=False)
        X = T(X0 - 0.17, 0, 7.13) @ roty(-pitch) if side == 0 else T(X1 + 0.12, 0, 7.13) @ rotz(180) @ roty(-pitch)
        L = run / math.cos(math.radians(pitch))
        s.gbox((L / 2, 0, -0.030), (L, 6.0, 0.004), "MS_Dark", (1, 1, 1), 0.0, mat=X)
        for i in range(26):
            s.box((0.10 + 0.205 * i, 0, -0.012), (0.036, 6.0, 0.022), "MS_WoodOld", 0.0, mat=X, grain=1, edge=False)
    zr = 7.13 + run * math.tan(math.radians(pitch))
    for i in range(20):
        if i in (6, 7, 13):
            continue
        s.cyl((X0 - 0.17 + run, -3.0 + 0.30 * i, zr - 0.02), (X0 - 0.17 + run, -2.705 + 0.30 * i, zr - 0.02), 0.095, "MS_Terracotta", 12)
    for y in (Y0, Y1):                                                         # gables
        q = [s.bm.verts.new(v) for v in ((X0, y, 7.18), (X1, y, 7.18), (X0 - 0.17 + run, y, zr - 0.06))]
        f = s.bm.faces.new(q)
        f.normal_update()
        if f.normal.y * y < 0:
            f.normal_flip()
        f.material_index = s.slot("ML_Brick")                                  # the wall below goes on
        for l in f.loops:
            l[s.uv].uv, l[s.col] = (l.vert.co.x if y < 0 else -l.vert.co.x, l.vert.co.z), (0, 0.25, 0.45, 1)
    # the stump of the chimney, its bricks in steps, and some of them on the slates
    cx, cy = 4.45, 2.62
    for i in range(9):
        for a in range(5):
            for b in range(4):
                if not (a in (0, 4) or b in (0, 3)):
                    continue
                hgt = 5.2 + 3.2 * fbm((a * 0.6, b * 0.6, 3.0), 1.0, 97.0) + (a - 2) * 0.9
                if i > hgt:
                    continue
                s.box((cx - 0.45 + 0.225 * a, cy - 0.36 + 0.225 * b + (0.02 if i % 2 else 0), zr - 0.75 + 0.078 * i), (0.212, 0.212, 0.066), "MS_BrickLoose", 0.005, mat=T(0, 0, 0))
    for i in range(16):
        d, y = rng.uniform(0.6, 4.2), rng.uniform(0.6, 2.8)
        X = T(X0 - 0.17, y, 7.13) @ roty(-pitch) @ T(d, 0, 0.055) @ rotz(rng.uniform(0, 360)) @ rotx(rng.choice((0, 90, 0)))
        s.box((0, 0, 0), (0.215, 0.102, 0.065), "MS_BrickLoose", 0.006, mat=X)
    s.rot = lambda p, n: 0.55 * max(0.0, n3(p, 1.7, 5.0) + 0.15)
    return s.done(ao=8, ao_dist=0.35, ground=False)


def cracks():
    from td_shop_building import cracks as _  # noqa: F401  (the same idea as indoors)
    s = S("SM_Shop_HouseCracks")
    rng = random.Random(18)

    def crack(o, u, v, n, a, length, w0, forks=2):
        o, u, v, n = Vector(o), Vector(u), Vector(v), Vector(n)
        x = y = 0.0
        steps, pts = max(8, int(length / 0.075)), []
        for i in range(steps + 1):
            t = i / steps
            pts.append((x, y, w0 * (0.25 + 0.75 * math.sin(math.pi * min(1.0, t * 1.4 + 0.12))) * rng.uniform(0.5, 1.2) * (1 - t) ** 0.4 + 0.0006))
            if i % 2:                                                         # along the joints: a step across, a step down
                x += 0.075 * math.copysign(1, math.cos(a)) * rng.uniform(0.6, 1.3)
            else:
                y += length / steps * 1.6 * math.copysign(1, math.sin(a))
            if forks and 0.25 < t < 0.7 and rng.random() < 1.6 / steps:
                crack(o + u * x + v * y, u, v, n, math.pi - a, length * 0.35, w0 * 0.5, 0)
        si, rows = s.slot("MS_Dark"), []
        for x, y, w in pts:
            c = o + u * x + v * y + n * 0.007
            rows.append([s.bm.verts.new(c + (u * 0.8 + v * 0.3) * k) for k in (-w, w)])
        for r, q in zip(rows, rows[1:]):
            f = s.bm.faces.new((r[0], q[0], q[1], r[1]))
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()
            f.material_index = si
            for l in f.loops:
                l[s.col], l[s.uv].uv = (1, 0, 0.5, 1), (l.vert.co.y, l.vert.co.z)
    Y, Z, N = (0, 1, 0), (0, 0, 1), (-1, 0, 0)
    crack((X0, 0.95, 5.60), Y, Z, N, -2.2, 1.9, 0.011)
    crack((X0, -0.93, 6.9), Y, Z, N, -1.0, 2.6, 0.014)
    crack((X0, 2.45, 7.0), Y, Z, N, -2.0, 1.6, 0.009)
    crack((X0, -2.0, 3.55), Y, Z, N, -2.2, 0.65, 0.008)
    X, N = (1, 0, 0), (0, -1, 0)
    crack((1.2, Y0, 6.8), X, Z, N, -1.0, 4.2, 0.016)
    crack((5.4, Y0, 7.0), X, Z, N, -2.0, 3.4, 0.012)
    return s.done(ao=0)


ALL = {"SM_Shop_House": walls, "SM_Shop_HouseTrim": trim, "SM_Shop_HouseCracks": cracks}


def static():
    I = Matrix.Identity(4)
    return [(n, I, None) for n in ALL]
