# ==========================================================================
#  THE DROP  -  what is laid over the ground of mission 1.2's rescue site and has to follow it (Blender 5.3)
#    SM_Edge_HoseSupply    70 mm yellow hose from the hydrant's standpipe along the gutter to the pump at the engine's back
#    SM_Edge_HoseJet       45 mm yellow hose, the covering jet: from the pump round the engine's nose, up over the kerb to the
#                          verge by the hanging block, its branch lying ready (gas: the mains broke with the street)
#    SM_Edge_LeadTower, SM_Edge_LeadFlood   orange leads: light tower to flood 1, generator to flood 2 by way of the drum
#    SM_Edge_PoliceTape_0..3   the outer cordon between the two Belisha beacons, 4.5 m and 3.4 m lengths
#    SM_Edge_FireTape_0..6     the fire service's tape, one length for each two posts of POSTS: it sags, turns over once and is gathered at the knots
#  Hoses and leads are built where they lie: Unreal cm (x east, y south) about ORIGIN, draped over the heights that
#  unreal/Python/td_ue_edge_ground.py measured (export/fire/TD_Edge_Ground.json): they bridge the cracks, ride up the kerb and
#  bend no tighter than a charged hose will. Slots M_Fire_HoseYellow, M_Fire_Lead and M_Fire_TapeLong, u along in repeats of
#  the textures of blender/td_fire_site_tiles.py. SM_Edge_KitSheet and SM_Edge_ToolSheet are the baked sheets of td_fire_site.py let
#  down onto the same ground (after blender/td_fire_bake.py -- site). export/fire/TD_Fire_lay.json has the meshes and, under "places", where the
#  couplings and the branch go.
#
#      blender -b --factory-startup -P blender/td_fire_site_lay.py
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_kit as Q  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Vector, Z, bpy, fillet  # noqa: E402

OUT = os.environ.get("TD_FIRE_OUT") or os.path.join(L.ROOT, "export", "fire")
ORIGIN = (5900.0, 300.0, 0.0)
KERB_N, KERB_S = 300.0, 1100.0

# ------------------------------------------------------------------ the ground
G = None
P_ = os.path.join(L.ROOT, "export", "fire", "TD_Edge_Ground.json")
if os.path.exists(P_):
    with open(P_) as _f:
        G = json.load(_f)


def flat(x, y):
    """Where nothing was measured: the instanced pavements and the road."""
    return 15.0 if -10.0 <= y < KERB_N or y > KERB_S else 0.0


def cell(i, j):
    if G and 0 <= i < G["nx"] and 0 <= j < G["ny"]:
        z = G["z"][j * G["nx"] + i]
        if z is not None:
            return z
    return None


def ground(x, y):
    if G is None:
        return flat(x, y)
    u, v = (x - G["x0"]) / G["step"], (y - G["y0"]) / G["step"]
    i, j = math.floor(u), math.floor(v)
    f, g = u - i, v - j
    s = w = 0.0
    for a, b, k in ((i, j, (1 - f) * (1 - g)), (i + 1, j, f * (1 - g)), (i, j + 1, (1 - f) * g), (i + 1, j + 1, f * g)):
        z = cell(a, b)
        if z is None:
            z = flat(G["x0"] + a * G["step"], G["y0"] + b * G["step"])
        s += z * k
        w += k
    return s / w


def resample(P, step):
    """Points every step cm along a polyline."""
    out, left = [P[0].copy()], step
    for a, b in zip(P, P[1:]):
        l = (b - a).length
        t = left
        while t <= l:
            out.append(a.lerp(b, t / l))
            t += step
        left = t - l
    if (out[-1] - P[-1]).length > step * 0.3:
        out.append(P[-1].copy())
    return out


def laid(pts, r, bend, step=5.0, wob=0.0, wave=130.0, reach=26.0, seed=0.0):
    """A line lying on the ground through the plan points pts (cm): corners rounded to bend, a wandering of wob cm, the height an upper
    envelope of the ground within reach, so that it spans cracks and climbs kerbs in a curve."""
    P = resample([Vector((p.x, p.y, 0.0)) for p in fillet([(x, y, 0.0) for x, y in pts], bend, 9)], step)
    if wob:
        n = len(P)
        for i in range(1, n - 1):
            t = (P[min(i + 1, n - 1)] - P[i - 1]).normalized()
            e = min(1.0, i / 12.0, (n - 1 - i) / 12.0)
            P[i] = P[i] + Vector((-t.y, t.x, 0.0)) * e * wob * (math.sin(i * step / wave * TAU + seed) + 0.5 * math.sin(i * step / wave * TAU * 2.3 + 1.7 * seed + 0.6))
    g = [max(ground(p.x, p.y), ground(p.x + r, p.y), ground(p.x - r, p.y), ground(p.x, p.y + r), ground(p.x, p.y - r)) for p in P]
    n, k = len(P), max(1, int(reach / step))
    hi = [max(g[max(0, i - k):i + k + 1]) for i in range(n)]
    lo = [min(hi[max(0, i - k):i + k + 1]) for i in range(n)]                # closed: dips narrower than 2 x reach are bridged
    z = lo[:]
    for _ in range(3):
        z = [(z[max(0, i - 1)] + 2 * z[i] + z[min(n - 1, i + 1)]) / 4 for i in range(n)]
        z = [max(a, b) for a, b in zip(z, g)]
    for i in range(n):
        P[i].z = z[i] + r * 0.94
    return P


def bezier(a, ta, b, tb, step=4.0):
    """From a leaving along ta to b arriving along tb (their lengths are how far each end reaches), evenly spaced."""
    a, ta, b, tb = (Vector(v) for v in (a, ta, b, tb))
    p1, p2 = a + ta, b - tb
    Q_ = [a * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + b * t ** 3 for t in [i / 60 for i in range(61)]]
    return resample(Q_, step)


def ribbon_tube(K, mat, P, r, seg, repeat, u0=0.0, squash=1.0):
    """A tube along P (Unreal cm) with UVs of its own: u along it, v once round from the underside. Metres about ORIGIN, Blender's axes."""
    C = [Vector(((p.x - ORIGIN[0]) / 100.0, -(p.y - ORIGIN[1]) / 100.0, (p.z - ORIGIN[2]) / 100.0)) for p in P]
    r = r / 100.0
    n, vs, u = len(C), [], []
    s = u0
    for i, p in enumerate(C):
        if i:
            s += (p - C[i - 1]).length
        u.append(s / repeat)
        t = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized()
        side = t.cross(Z)
        side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
        up = side.cross(t).normalized()
        for k in range(seg + 1):
            a = TAU * k / seg
            h = -math.cos(a) * r
            vs.append(p + side * math.sin(a) * r * (2.0 - squash) + up * (max(h, -r * 0.90) * squash))
    fs, us = [], []
    m = seg + 1
    for i in range(n - 1):
        for k in range(seg):
            a, b = i * m + k, i * m + k + 1
            c, d = (i + 1) * m + k + 1, (i + 1) * m + k
            fs.append((a, d, c, b))
            us.append(((u[i], k / seg), (u[i + 1], k / seg), (u[i + 1], (k + 1) / seg), (u[i], (k + 1) / seg)))
    q = [C[1] - C[0]]
    A, B, D_ = (vs[k] for k in fs[seg // 4][:3])                             # turned the right way out, whichever way the path runs
    if ((B - A).cross(D_ - A)).dot((A + B + D_) / 3 - C[0]) < 0:
        fs = [f[::-1] for f in fs]
        us = [w[::-1] for w in us]
    K.add(vs, fs, mat, uvs=us)
    return s


def place(P, i, r_scale=1.0):
    """Where an actor goes that sits on the line at point i with its x axis along it."""
    n = len(P)
    t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
    return {"at": [round(v, 2) for v in P[i]], "yaw": round(math.degrees(math.atan2(t.y, t.x)), 2), "pitch": round(math.degrees(math.asin(max(-1, min(1, t.z)))), 2), "scale": r_scale}


# ------------------------------------------------------------------ the lines (Unreal cm). The level script places what they join
STANDPIPE = dict(at=(5128.0, 236.0), yaw=35.0)
ENGINE = (6040.0, 480.0)                                                    # nose +X; its own frame is Blender metres, left +Y
INLET = (-3.80, 0.235, 1.020)                                               # the collecting head's coupling in the engine's frame, the hose arrives along +X
OUTLET = (-3.80, -0.330, 1.020)                                             # the delivery in use
GENERATOR = dict(at=(6652.0, 356.0), yaw=196.0)
REEL = dict(at=(6668.0, 196.0), yaw=74.0)


def spun(at, yaw, p, z):
    a = math.radians(yaw)
    return Vector((at[0] + p[0] * math.cos(a) - p[1] * math.sin(a), at[1] + p[0] * math.sin(a) + p[1] * math.cos(a), z + p[2]))


def pose():
    """The engine on the sagged road: a plane through the ground under its four wheels, as an Unreal pitch and roll (degrees)."""
    fa, ra, half = 275.0, -165.0, 107.0
    f = [ground(ENGINE[0] + fa, ENGINE[1] + s * half) for s in (-1, 1)]
    r = [ground(ENGINE[0] + ra, ENGINE[1] + s * half) for s in (-1, 1)]
    zf, zr = sum(f) / 2, sum(r) / 2
    slope = (zf - zr) / (fa - ra)
    side = (f[1] + r[1] - f[0] - r[0]) / 2 / (2 * half)                       # rising towards +Y, the offside
    return {"at": [ENGINE[0], ENGINE[1], round(zr - ra * slope, 2)], "pitch": round(math.degrees(math.atan(slope)), 3), "roll": round(-math.degrees(math.atan(side)), 3), "wheels": [round(v, 1) for v in f + r]}


POSE = pose()


def on_engine(p):
    """A point of the engine's frame (Blender metres, left +Y) in Unreal cm, the engine leaning as it stands."""
    x, y, z = 100 * p[0], -100 * p[1], 100 * p[2]
    a, b = math.radians(POSE["pitch"]), math.radians(POSE["roll"])
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    X_, Y_, Z_ = Vector((ca, 0, sa)), Vector((sb * sa, cb, -sb * ca)), Vector((-cb * sa, sb, cb * ca))      # Unreal's axes for yaw 0
    return Vector(POSE["at"]) + X_ * x + Y_ * y + Z_ * z


def supply():
    r = 3.5
    o = spun(STANDPIPE["at"], STANDPIPE["yaw"], (31.5, 0.0, 87.0), ground(*STANDPIPE["at"]))
    a = math.radians(STANDPIPE["yaw"])
    d = Vector((0.82 * math.cos(a), 0.82 * math.sin(a), -0.57))
    plan = [(5232, 322), (5290, 356), (5352, 400), (5414, 380), (5462, 352), (5516, 366), (5548, 412), (5560, 452)]
    P = laid(plan, r, 46.0, 5.0, 2.2, 150.0, seed=0.7)
    e = on_engine(INLET)
    t0 = (P[1] - P[0]).normalized()
    up = bezier(o, d * 52.0, P[0], Vector((t0.x, t0.y, 0)) * 55.0)
    t1 = (P[-1] - P[-2]).normalized()
    end = bezier(P[-1], Vector((t1.x, t1.y, 0)).normalized() * 34.0, e, Vector((1, 0, 0)) * 46.0)
    return up[:-1] + P + end[1:], r


def jet():
    r = 2.45
    e = on_engine(OUTLET)
    plan = [(5572, 588), (5600, 668), (5700, 700), (5850, 664), (6010, 690), (6170, 716), (6330, 676), (6480, 700), (6590, 640), (6612, 520), (6560, 420), (6536, 318), (6562, 226), (6600, 120), (6572, 24),
            (6500, -40), (6438, -20), (6430, 60), (6490, 96), (6540, 40), (6528, -90), (6480, -170)]
    P = laid(plan, r, 40.0, 4.0, 3.0, 120.0, seed=2.1)
    t0 = (P[1] - P[0]).normalized()
    down = bezier(e, Vector((-1, 0, 0)) * 44.0, P[0], Vector((t0.x, t0.y, 0)) * 48.0)
    return down[:-1] + P, r


def lead_tower():
    return laid([(5424, -560), (5432, -502), (5490, -476), (5556, -500), (5618, -470), (5640, -424), (5676, -410)], 0.75, 14.0, 3.0, 3.0, 46.0, 9.0, 1.0), 0.75


def lead_flood():
    """From the generator's plug to the drum and from the drum over the pavement and the verge to the foot of flood 2."""
    g = GENERATOR
    p0 = spun(g["at"], g["yaw"], (2.9, 41.0, 41.0), ground(*g["at"]))
    a = laid([(6628, 300), (6650, 268), (6700, 250), (6722, 214), (6700, 176)], 0.75, 12.0, 3.0, 2.2, 40.0, 9.0, 0.4)
    first = bezier(p0, Vector((0, -10, -26)), a[0], Vector((a[1].x - a[0].x, a[1].y - a[0].y, 0)).normalized() * 16.0, 2.5)
    b = laid([(6640, 188), (6618, 150), (6650, 96), (6712, 64), (6716, -10), (6668, -58), (6676, -120), (6688, -168)], 0.75, 16.0, 3.0, 2.6, 52.0, 9.0, 3.0)
    return [first[:-1] + a, b], 0.75


def tape(k):
    """A length of the police's tape from (0, 0, 0) along +X to (l, 0, drop): slack, turned over once, bellied by the wind."""
    l, drop, sag, belly, twist, s0 = ((4.55, -0.15, 0.24, 0.10, PI, 0.0), (4.55, 0.15, 0.30, -0.12, -PI, 0.7), (3.40, 0.0, 0.17, 0.07, 0.0, 0.3), (3.40, 0.0, 0.21, -0.08, PI, 0.9))[k]
    n = int(l / 0.055)
    pts = []
    for i in range(n + 1):
        t = i / n
        q = 4 * t * (1 - t)
        fl = math.sin(t * PI) ** 0.6
        pts.append(Vector((l * t, belly * q + fl * (0.030 * math.sin(t * 19 + k * 2) + 0.012 * math.sin(t * 47 + k)), drop * t - sag * q + 0.010 * fl * math.sin(t * 27 + 1.3 * k))))
    def across(t):
        fl = math.sin(t * PI) ** 0.5
        a = 0.40 * fl * math.sin(t * 15 + 1.1 * k) + 0.22 * fl * math.sin(t * 33 + k) + twist * soft(0.0, 0.16, t - (0.40, 0.56, 0.5, 0.45)[k]) - 1.6 * belly * fl
        return Vector((0, math.sin(a), math.cos(a)))
    def fn(K):
        Q.strip(K, pts, across, 0.075, s0=s0, mat="M_Fire_TapeLong")
    return fn


# ------------------------------------------------------------------ the fire service's tape
POSTS = {  # line by line, post by post (Unreal cm, 3 m apart), and whether the last end hangs loose
    "RimWest": ([(6004, -770), (5742, -916), (5480, -1062)], False),
    "RimEast": ([(6446, -588), (6722, -470)], True),
    "Road": ([(6985, 48), (6985, 348), (6985, 648), (6985, 948), (6985, 1248)], False),
}
HANGS = [  # span by span: how deep it sags, how far the wind pushes it, where it turns over and which way
    (0.22, 0.07, 0.36, 1.0), (0.29, 0.03, 0.63, -1.0), (0.20, 0.10, 0.55, 1.0), (0.25, -0.05, 0.31, -1.0), (0.19, 0.06, 0.66, 1.0), (0.31, 0.04, 0.44, -1.0), (0.23, -0.08, 0.58, 1.0)]


def soft(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3.0 - 2.0 * x)


def ribbon(K, pts, across, width, fold, s0, mat, repeat=1.20):
    """A band with the tape's own UVs (u along it, 1 per repeat metres; v across), as wide as width(t) and folded fold(t) metres deep
    along its middle. Both faces are built, so the words read right from either side."""
    n, row, us, s = len(pts), [], [], s0
    for i, p in enumerate(pts):
        t = i / (n - 1)
        if i:
            s += (pts[i] - pts[i - 1]).length
        us.append(s / repeat)
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = across(t)
        a = (a - d * a.dot(d)).normalized()
        m = d.cross(a)
        row.append([(p + a * width(t) * (v - 0.5) + m * fold(t) * (1.0 - (2.0 * v - 1.0) ** 2), m) for v in (0.0, 1 / 3, 2 / 3, 1.0)])
    for side in (1.0, -1.0):
        vs = [q + m * (0.0003 * side) for r in row for q, m in r]
        fs, uv = [], []
        for i in range(n - 1):
            for j in range(3):
                a, b, c, d = 4 * i + j, 4 * (i + 1) + j, 4 * (i + 1) + j + 1, 4 * i + j + 1
                v0, v1, u0, u1 = j / 3, (j + 1) / 3, us[i] * side, us[i + 1] * side
                q, w = (a, b, c, d), ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
                fs.append(q if side > 0 else q[::-1])
                uv.append(w if side > 0 else w[::-1])
        K.add(vs, fs, mat, uvs=uv)


def fire_tape(k, l, drop):
    """One length from the knot at (0, 0, 0.965) to the next post's, l metres on and drop metres higher: wet, slack and turned over once."""
    sag, belly, turn, way = HANGS[k % len(HANGS)]
    n = int(l / 0.045)
    x0, x1 = 0.02, l - 0.02
    pts = []
    for i in range(n + 1):
        t = i / n
        q = 4 * t * (1 - t)
        fl = math.sin(t * PI) ** 0.6
        pts.append(Vector((x0 + (x1 - x0) * t, belly * q + fl * (0.022 * math.sin(t * 16 + k * 2.1) + 0.010 * math.sin(t * 39 + k)),
                           0.965 + drop * t - sag * q + 0.008 * fl * math.sin(t * 21 + 1.3 * k))))

    def across(t):
        fl = math.sin(t * PI) ** 0.5
        a = 0.36 * fl * math.sin(t * 12 + 1.1 * k) + 0.18 * fl * math.sin(t * 27 + k) + way * PI * soft(turn - 0.10, turn + 0.10, t) - 1.5 * belly * fl
        return Vector((0, math.sin(a), math.cos(a)))

    def width(t):                                                                  # gathered where it is tied, pulled narrow where it turns
        ends = soft(0.0, 0.055, t) * soft(0.0, 0.055, 1.0 - t)
        return 0.075 * (0.38 + 0.62 * ends) * (1.0 - 0.16 * math.exp(-((t - turn) / 0.05) ** 2))

    def fold(t):
        ends = soft(0.0, 0.10, t) * soft(0.0, 0.10, 1.0 - t)
        return 0.013 * (1.0 - ends) + 0.004 * math.sin(t * 9 + k)

    def fn(K):
        ribbon(K, pts, across, width, fold, 0.41 * k, "M_Fire_TapeWind")
    return fn


# the two sheets with the kit on them, as they lie: mesh, its source, place, yaw (Unreal), how far it stays clear of the ground (cm)
SHEETS = {"SM_Edge_KitSheet": ("SM_Rescue_KitSheet", (5598.0, -196.0), -7.0, 1.2), "SM_Edge_ToolSheet": ("SM_Rescue_ToolDump", (6806.0, 176.0), -84.0, 0.8)}


def draped(name):
    """A sheet that was built and baked flat, with everything on it, let down onto the measured ground: each point keeps its height over the
    sheet and gets the ground's under it, the highest within a hand's width so that no bump comes through. The origin stays at the
    height of the ground at its place."""
    import numpy as np
    src, (x0, y0), yaw, clear = SHEETS[name]
    path = os.path.join(OUT, src + ".fbx")
    if not os.path.exists(path):
        return None, 0.0
    have = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in have]
    ob = next(o for o in new if o.type == 'MESH' and not o.name.startswith("UCX"))
    for o in new:
        if o is not ob and o.type == 'MESH':
            bpy.data.objects.remove(o)
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = L.Matrix.Identity(4)
    n = len(ob.data.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    a = math.radians(yaw)
    ux, uy = co[:, 0] * 100.0, -co[:, 1] * 100.0                                   # Unreal's axes, cm
    wx, wy = x0 + ux * math.cos(a) - uy * math.sin(a), y0 + ux * math.sin(a) + uy * math.cos(a)
    # the ground on a fine grid round it: the highest within 8 cm, then smoothed as a heavy sheet smooths it
    st = 4.0
    gx, gy = np.arange(wx.min() - 24, wx.max() + 28, st), np.arange(wy.min() - 24, wy.max() + 28, st)
    g = np.array([[ground(x, y) for x in gx] for y in gy])
    k = 2
    pad = np.pad(g, k, mode="edge")
    hi = np.max([pad[k + j:k + j + g.shape[0], k + i:k + i + g.shape[1]] for j in range(-k, k + 1) for i in range(-k, k + 1)], axis=0)
    sm = hi.copy()
    for _ in range(4):
        q = np.pad(sm, 1, mode="edge")
        sm = np.maximum((q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 2 * sm) / 6.0, g)
    u, v = (wx - gx[0]) / st, (wy - gy[0]) / st
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, h = u - i, v - j
    z = sm[j, i] * (1 - f) * (1 - h) + sm[j, i + 1] * f * (1 - h) + sm[j + 1, i] * (1 - f) * h + sm[j + 1, i + 1] * f * h
    base = ground(x0, y0)
    co[:, 2] += (z - base + clear) / 100.0
    ob.data.vertices.foreach_set("co", co.reshape(-1).astype(np.float32))
    ob.data.update()
    ob.name = ob.data.name = name
    for sl in ob.material_slots:                                                  # the second import's M_Fire_Site.001 is the first one's M_Fire_Site
        sl.material = bpy.data.materials[sl.material.name.split(".")[0]]
    return ob, base


def main():
    L.clear()
    os.makedirs(OUT, exist_ok=True)
    kits, places = {}, {}
    K = Kit()
    P, r = supply()
    ribbon_tube(K, "M_Fire_HoseYellow", P, r, 18, 1.20)
    kits["SM_Edge_HoseSupply"] = K
    n = len(P)
    places["SupplyCoupling"] = place(P, int(n * 0.56))
    places["InletCoupling"] = dict(place(P, n - 1), at=[round(v, 2) for v in on_engine((INLET[0] - 0.035, INLET[1], INLET[2]))], yaw=0.0, pitch=0.0)
    K = Kit()
    P, r = jet()
    ribbon_tube(K, "M_Fire_HoseYellow", P, r, 14, 1.20 * 2.45 / 3.5, 0.45)
    kits["SM_Edge_HoseJet"] = K
    n = len(P)
    places["JetCoupling"] = place(P, int(n * 0.47), 0.7)
    places["OutletCoupling"] = dict(place(P, 0), at=[round(v, 2) for v in on_engine((OUTLET[0] - 0.02, OUTLET[1], OUTLET[2]))], yaw=180.0, pitch=0.0, scale=0.7)
    e = P[-1]
    t = (P[-1] - P[-3]).normalized()
    places["Branch"] = dict(place(P, n - 1), at=[round(v, 2) for v in e + t * 8.0])
    K = Kit()
    P, r = lead_tower()
    ribbon_tube(K, "M_Fire_Lead", P, r, 8, 0.30)
    kits["SM_Edge_LeadTower"] = K
    K = Kit()
    Ps, r = lead_flood()
    for P in Ps:
        ribbon_tube(K, "M_Fire_Lead", P, r, 8, 0.30)
    kits["SM_Edge_LeadFlood"] = K
    for k in range(4):
        K = Kit()
        tape(k)(K)
        kits["SM_Edge_PoliceTape_%d" % k] = K
    lines, k = {}, 0
    for line, (at, loose) in POSTS.items():
        z = [ground(*p) for p in at]
        lines[line] = {"posts": [[p[0], p[1], round(h, 2)] for p, h in zip(at, z)], "loose": loose, "tapes": []}
        for i in range(len(at) - 1):
            (ax, ay), (bx, by) = at[i], at[i + 1]
            K = Kit()
            fire_tape(k, math.hypot(bx - ax, by - ay) / 100.0, (z[i + 1] - z[i]) / 100.0)(K)
            kits["SM_Edge_FireTape_%d" % k] = K
            lines[line]["tapes"].append({"mesh": "SM_Edge_FireTape_%d" % k, "at": [ax, ay, round(z[i], 2)], "yaw": round(math.degrees(math.atan2(by - ay, bx - ax)), 3)})
            k += 1
    man = {"what": "lay", "lines": lines, "origin": ORIGIN, "sets": [], "meshes": {}, "sockets": {}, "places": places,
           "engine": POSE, "standpipe": STANDPIPE, "generator": GENERATOR, "reel": REEL, "measured": G is not None}
    for name, K in kits.items():
        obs = K.objects(name, lambda m: bpy.data.materials.get(m) or bpy.data.materials.new(m), lambda s, f: "all")
        ob = L.finish(obs["all"], 60.0)
        ob.name = ob.data.name = name
        ob.data.attributes.remove(ob.data.attributes["td"])
        L.export([ob], os.path.join(OUT, name + ".fbx"))
        lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
        man["meshes"][name] = {"tris": L.tris(ob), "slots": [s.material.name for s in ob.material_slots], "hulls": 0, "size": [round(b - a, 2) for a, b in zip(lo, hi)]}
    man["sheets"] = {}
    for name, (src, at, yaw, _) in SHEETS.items():
        ob, base = draped(name)
        if ob is None:
            continue
        L.export([ob], os.path.join(OUT, name + ".fbx"))
        man["meshes"][name] = {"tris": L.tris(ob), "slots": [s.material.name.split(".")[0] for s in ob.material_slots], "hulls": 0, "size": [round(v, 2) for v in ob.dimensions]}
        man["sheets"][name] = {"at": [at[0], at[1], round(base, 2)], "yaw": yaw}
    with open(os.path.join(OUT, "TD_Fire_lay.json"), "w") as fh:
        json.dump(man, fh, indent=1)
    print("@@JSON@@" + json.dumps({k: man[k] for k in ("meshes", "places", "measured", "engine", "sheets")}))


if __name__ == "__main__":
    main()
