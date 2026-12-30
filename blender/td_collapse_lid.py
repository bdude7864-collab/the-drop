# ==========================================================================
#  THE DROP  -  the ground over the hole, for the last picture of the cutscene "Low Bank, 2:14 a.m." (Blender 5.3)
#  blender -b --factory-startup -P blender/td_collapse_lid.py [-- --out <folder>] [--blend <file>]
#
#  Seen from 55 m up and 140 m away: the piece of the estate that stood where the hole is, 60 m across, and how it goes.
#    SK_C_Lid.fbx    a ring that stays (it covers the broken band round the hole, which the cutscene's level hides) and some seventy
#                    plates of ground, 2.5 to 6 m thick, a bone each; and bones for what goes with them: Block (the eastern half of
#                    Halloran Court, which ends leaning back 10 degrees, as mission 1.2 finds it), RowA and RowB (a terrace)
#    TD_Collapse_Lid.json   what stands on it: lamps, cars, trees, houses, each with the bone it rides on (Unreal cm)
#  0 .. 0.8 s nothing; then the middle sinks, breaks, and the plates go from the middle outwards; all is down at 5.5 s. The motion is td_collapse_road.py's:
#  a plate that has lost its support turns about its outer edge, then falls free. World space, metres, x east, y north.
#  What the ground looks like (roads, lawns, bays) is drawn by the material from the place at rest: LID_HLSL in td_ue_collapse.py.
# ==========================================================================
import importlib.util
import json
import math
import os

import bpy  # noqa: F401 (mathutils comes with it)
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_collapse_road", os.path.join(HERE, "td_collapse_road.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
R.rng.seed(77)
R.jagged.__defaults__ = (0.55,)                    # broken lines get a point every half metre here
R.MID = np.array([79.0, 29.0])
rng, FPS, N, G = R.rng, R.FPS, int(R.SECONDS * R.FPS) + 1, 9.81
SAG, SAG_R = 3.0, 33.0
T0 = 1.05
TOP = 0.05
HINGE = Vector((79.3, 0.0, 0.0))
OUTER = 16.5                                       # how far the ring reaches out over the broken band


def rim(step=1.6):
    with open(os.path.join(R.ROOT, "export", "rim", "TD_Rim_Layout.json")) as fh:
        P = np.array([k[:2] for k in json.load(fh)["lips_m"]], float)
    c = np.array([79.3, 31.26])
    a = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
    r = np.hypot(*(P - c).T)
    o = np.argsort(a)
    a, r = a[o], r[o]
    n = int(round(2 * math.pi * r.mean() / step))
    t = np.linspace(-math.pi, math.pi, n, endpoint=False)
    rr = np.interp(t, np.concatenate([a - 2 * math.pi, a, a + 2 * math.pi]), np.concatenate([r, r, r]))
    rr = rr + 0.35 * R.noise(t * 5.0, 0.0, 0.0, 3) + 0.22 * R.noise(t * 17.0, 0.0, 0.0, 4)
    return c, t, rr


def plan():
    c, t, r = rim()
    pt = lambda i, k: c + (r[i % len(t)] + k) * np.array([math.cos(t[i % len(t)]), math.sin(t[i % len(t)])])
    hole = np.array([pt(i, 0.0) for i in range(len(t))])
    P = []
    m = 12
    for s in range(m):                             # the ring that stays, in twelve sectors
        ids = list(range(len(t) * s // m, len(t) * (s + 1) // m + 1))
        inner = [pt(i, 0.0) for i in ids]
        outer = [pt(i, OUTER) for i in ids[::3] + ([ids[-1]] if ids[-1] not in ids[::3] else [])]
        Q = np.array(inner + outer[::-1])
        P.append(R.Piece("Ring_%02d" % (s + 1), "ring", Q if R.area(Q) > 0 else Q[::-1], 7.0, True))
    size = lambda q: 13.0 + 1.9 * float(np.hypot(*(q - R.MID)))
    for i, Q in enumerate(R.shatter(hole, size, 0.06)):
        P.append(R.Piece("Plate_%02d" % (i + 1), "plate", Q, rng.uniform(2.6, 5.5)))
    return P


def solid(M, p):
    """A plate: flat top, a side of earth that breaks back with depth, a rough underside."""
    Q = p.poly
    out = []
    for a, b in zip(Q, np.roll(Q, -1, axis=0)):
        n = max(1, int(math.ceil(float(np.hypot(*(b - a))) / 0.8)))
        out += [a + (b - a) * (i / n) for i in range(n)]
    Q = np.array(out)
    n = len(Q)
    r = R.delaunay_2d_cdt([Vector(k) for k in Q], [], [list(range(n))], 1, 1e-6)
    V = np.array([tuple(k) for k in r[0]])
    M.add(np.column_stack([V, np.full(len(V), TOP)]), [tuple(f) for f in r[2]], 0, V * 0.01, [(0, 0, 1)] * len(V), p.name)
    a, b = np.roll(Q, 1, axis=0), np.roll(Q, -1, axis=0)
    e = b - a
    I = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.hypot(*e.T), 1e-9)[:, None]
    for _ in range(2):
        I = 0.25 * np.roll(I, 1, axis=0) + 0.5 * I + 0.25 * np.roll(I, -1, axis=0)
    lim = min(1.0, 0.30 * math.sqrt(abs(R.area(Q))) / 2.0)
    rows = [0.0, 0.10, 0.30] + list(np.arange(0.8, p.h + 0.01, 0.55))
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*(np.roll(Q, -1, axis=0) - Q).T))])
    ring = lambda k: np.concatenate([k, k[:1]])
    pts, uv = [], []
    for k, d in enumerate(rows):
        back = 0.0 if d < 0.05 else (0.05 if d < 0.2 else 0.12 + 0.30 * d ** 0.9)
        nz = 0.30 * R.noise(Q[:, 0] / 1.9, Q[:, 1] / 1.9, d / 1.1, 21) * min(1.0, d) + 0.16 * R.noise(Q[:, 0] / 0.7, Q[:, 1] / 0.7, d / 0.5, 22) * min(1.0, d * 2)
        q = Q + I * ((np.clip(back + nz, 0.0, None)) * lim)[:, None]
        pts.append(ring(np.column_stack([q, np.full(n, TOP - d)])))
        uv += [(k2 * 0.05, d * 0.05) for k2 in s]
    m = n + 1
    F = []
    for k in range(len(rows) - 1):
        for i in range(n):
            A, B, C, D = k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i
            F += [(A, D, C), (A, C, B)]
    M.add(np.concatenate(pts), F, 0, uv, None, p.name)
    if not p.stays:
        low = pts[-1][:-1]
        c = low.mean(0) - (0, 0, 0.9)
        M.add(np.vstack([low, c]), [(i, n, (i + 1) % n) for i in range(n)], 0, [(k[0] * 0.01, k[1] * 0.01) for k in np.vstack([low, c])], None, p.name)


def sink(t):
    return 0.12 * float(R.ease((t - 0.48) / 0.25)) + 0.33 * float(R.ease((t - 0.66) / 0.40)) + 0.55 * float(R.ease((t - 0.88) / 1.2))


def bowl(p):
    r = np.hypot(p[..., 0] - R.MID[0], p[..., 1] - R.MID[1]) / SAG_R
    return np.clip(1 - r * r, 0, None) ** 1.5


def leave(q):
    d = q - R.MID
    r = math.hypot(d[0], d[1])
    return T0 + 0.055 * r ** 1.12 + (0.40 if q[1] < 13.0 and 68.0 < q[0] < 91.0 else 0.0) + rng.uniform(-0.12, 0.16)


def trapdoor(poly, q, tr, thick, slow=1.0):
    """Frame by frame: sinks with the bowl, loses its support at tr, turns about its outer edge, falls."""
    A = np.column_stack([poly - q, np.ones(len(poly))])
    s, *_ = np.linalg.lstsq(A, -SAG * bowl(poly), rcond=None)
    dz, sl = float(s[2]), np.array([s[0], s[1]])
    d = q - R.MID
    r = float(np.hypot(*d))
    u = d / max(r, 1e-6)
    ex = (poly - q) @ u
    ro, ri = float(ex.max()), float(-ex.min())
    c0 = Vector((q[0], q[1], 0.0))
    piv = Vector((q[0] + u[0] * ro * 0.88, q[1] + u[1] * ro * 0.88, -0.4 * thick))
    axis = Vector((u[1], -u[0], 0.0))
    L = max(0.88 * ro + ri, 3.0)
    off = rng.uniform(0.28, 0.62) if r > 6.0 else rng.uniform(0.02, 0.10)
    th, om, free, held = 0.0, rng.uniform(0.03, 0.12), None, None
    spin = Vector((rng.gauss(0, 0.10), rng.gauss(0, 0.10), rng.gauss(0, 0.06)))
    wob = Vector((rng.gauss(0, 0.012), rng.gauss(0, 0.012), 0.0))
    out, sub = [], 4
    dt = 1.0 / (FPS * sub)
    for f in range(N):
        t = f / FPS
        k = sink(min(t, tr) if held is not None else t)
        w = Vector((sl[1] * k + wob.x * k, -(sl[0] * k + wob.y * k), 0.0))
        a = Matrix.Translation(c0 + Vector((0, 0, dz * k)))
        if w.length > 1e-6:
            a = a @ Matrix.Rotation(w.length, 4, w.normalized())
        a = a @ Matrix.Translation(-c0)
        if t > tr:
            if held is None:
                held = a.copy()
            for _ in range(sub):
                if free is None:
                    om += slow * 1.5 * G / L * math.cos(th) * dt
                    th += om * dt
                    if th > off:
                        pv = held @ piv
                        X = Matrix.Translation(pv) @ Matrix.Rotation(th, 4, axis) @ Matrix.Translation(-pv) @ held
                        c = X @ c0
                        free = [X, c, (axis * om).cross(c - pv), axis * om + spin, 0.0]
                else:
                    free[4] += dt
            if free is None:
                pv = held @ piv
                a = Matrix.Translation(pv) @ Matrix.Rotation(th, 4, axis) @ Matrix.Translation(-pv) @ held
            else:
                X, c, v, w, s2 = free
                a = Matrix.Translation(c + v * s2 + Vector((0, 0, -0.5 * G * s2 * s2))) @ Matrix.Rotation(w.length * s2, 4, w.normalized()) @ Matrix.Translation(-c) @ X
        out.append(a)
    return out


def block_motion():
    """Halloran Court's eastern half: it shivers, its back goes down with the ground, it tips over its street side, hits something and hangs."""
    out = []
    for f in range(N):
        t = f / FPS
        lean = 0.5 * float(R.ease((t - 1.6) / 0.6)) + 1.1 * float(R.ease((t - 2.3) / 0.6)) + 9.9 * float(R.ease((t - 2.75) / 2.6)) ** 1.5
        if t > 5.35:
            lean += -1.0 * math.exp(-2.2 * (t - 5.35)) * math.sin(5.2 * (t - 5.35))
        drop = 0.30 * float(R.ease((t - 2.3) / 0.45)) + 0.75 * float(R.ease((t - 3.5) / 1.4))
        roll = 0.7 * float(R.ease((t - 3.0) / 2.0))
        out.append(Matrix.Translation(HINGE + Vector((0, 0, -drop))) @ Matrix.Rotation(math.radians(-lean), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Y') @ Matrix.Translation(-HINGE))
    return out


def ue(x, y, z=0.0):
    return [round(100 * x, 1), round(-100 * y, 1), round(100 * z, 1)]


def build():
    P = plan()
    M = R.Mesh()
    bones, ways = [("Root", Vector((0, 0, 0)))], {"Root": [Matrix.Identity(4)] * N}
    for p in P:
        p.q = R.centre(p.poly)
        p.tr = 1e9 if p.stays else leave(p.q)
        bones.append((p.name, Vector((p.q[0], p.q[1], 0.0))))
        ways[p.name] = [Matrix.Identity(4)] * N if p.stays else trapdoor(p.poly, p.q, p.tr, p.h)
        solid(M, p)
    on = lambda x, y: next((p.name for p in P if R.inside(p.poly, (x, y))), "Root")
    things = []
    # the terrace: two rows of old houses on the street that ran past the car park, each goes as one
    for name, x, houses, mesh, goes in (("RowA", 71.0, 4, "SM_City_Terrace4", 2.0), ("RowB", 94.5, 5, "SM_City_Terrace5", 2.45)):
        w = houses * 2.5
        poly = np.array([(x - w, 41.0), (x + w, 41.0), (x + w, 50.0), (x - w, 50.0)])
        q = np.array([x, 45.5])
        bones.append((name, Vector((x, 45.5, 0.0))))
        ways[name] = trapdoor(poly, q, goes, 3.0, 0.9)
        things.append(dict(kind="house", mesh=mesh, at=ue(x, 41.0, TOP), yaw=0.0, bone=name))
    bones.append(("Block", HINGE.copy()))
    ways["Block"] = block_motion()
    things.append(dict(kind="block", mesh="SM_City_Flats6", at=ue(HINGE.x, 0.0, 0.0), yaw=0.0, bone="Block"))
    # its lamps: the one of the third shot, three along the street, two behind it, and one on the path in the middle, which goes first (only in the fifth shot)
    for x, y, yaw in ((64.3, 12.7, 90.0), (68.0, 39.7, 0.0), (83.5, 39.7, 0.0), (99.0, 39.7, 0.0), (76.0, 58.0, 0.0), (96.0, 58.5, 0.0), (81.1, 27.0, 90.0)):
        things.append(dict(kind="lamp", mesh="SM_City_Lamp", at=ue(x, y, TOP), yaw=yaw, bone=on(x, y), far=x == 81.1))
    kinds = ("CarHatch", "CarSedan", "CarMilano", "CarWagon", "CarCompact", "CarSUV", "CarMinivan")
    cars = [(x, 34.9, 180.0) for x in (66.5, 72.6, 78.0, 88.4, 94.6, 101.0)] + [(x, 38.1, 0.0) for x in (75.0, 91.5, 104.0)] + [(58.1, y, 0.0) for y in (35.6, 40.4, 42.8, 47.6, 50.0)] + [(59.2, 11.5, -90.0)]
    for x, y, yaw in cars:
        things.append(dict(kind="car", mesh="SM_City_" + rng.choice(kinds), at=ue(x + rng.uniform(-0.3, 0.3), y, TOP), yaw=yaw + rng.uniform(-2, 2), bone=on(x, y)))
    for i, (x, y) in enumerate(((69.5, 21.5), (88.5, 20.0), (97.0, 28.0), (74.0, 28.5), (84.0, 55.5), (66.5, 56.0))):
        things.append(dict(kind="tree", mesh="SM_Plant_PlaneEstate" + "AB"[i % 2], at=ue(x, y, TOP), yaw=rng.uniform(0, 360), bone=on(x, y)))
    return P, M, bones, ways, things


def main():
    P, M, bones, ways, things = build()
    info = {"plates": sum(not p.stays for p in P), "bones": len(bones), "tris": len(M.f), "things": len(things), "first": round(min(p.tr for p in P), 2), "last": round(max(p.tr for p in P if not p.stays), 2)}
    if "--dry" not in R.ARGS:
        os.makedirs(R.OUT, exist_ok=True)
        ob, rig = R.to_blender(M, bones, ways, N, "SK_C_Lid", "AS_C_LidFall", ["M_C_Lid"])
        if "--blend" in R.ARGS:
            bpy.ops.wm.save_as_mainfile(filepath=R.ARGS[R.ARGS.index("--blend") + 1])
        info["fbx"] = R.export(ob, rig, os.path.join(R.OUT, "SK_C_Lid.fbx"))
        with open(os.path.join(R.OUT, "TD_Collapse_Lid.json"), "w") as fh:
            json.dump({"note": "What stands on the ground over the hole (Unreal cm) and the bone of SK_C_Lid it rides on. Written by blender/td_collapse_lid.py", "things": things}, fh, indent=1)
    print("@@JSON@@" + json.dumps(info))
    return P, M, bones, ways, things


if __name__ == "__main__":
    main()
