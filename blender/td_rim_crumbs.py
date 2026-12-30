"""THE DROP - the rim: no crumb lies on air. The heaps of crumbs (SM_Rim_Crumbs_A to C) were strewn along the edge and the cracks by their middle alone,
so of some of them half the stones hung over the hole, and all of them lay level on ground that is not. Each is moved away from the hole until its
stones have ground under them, at most 1.2 m, and laid on the slope that it finds there; one that finds no ground within that goes. Everything else in the layout stays as it is.

  tools\\td model blender/td_rim_crumbs.py                 changes export/rim/TD_Rim_Layout.json
  tools\\td ue unreal/Python/td_ue_rim.py --tag "[TD rim]" --env TD_RIM_ONLY=crumbs         and brings it into the level
"""
import importlib.util
import json
import math
import os

import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_rim_props", os.path.join(HERE, "td_rim_props.py"))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
R = K.R
PATH = os.path.join(R.OUT, "TD_Rim_Layout.json")


def heap(seed):
    """The middle and the underside of each stone of a heap, in its own frame."""
    v, out = K.crumbs(seed), []
    for c in clusters(v):
        out.append((sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c), min(p[2] for p in c), max(p[2] for p in c)))
    return np.array(out)


def clusters(P):
    """The stones of a heap: hulls that share no point with each other."""
    at, of = {}, {}

    def root(i):
        while of[i] != i:
            of[i] = of[of[i]]
            i = of[i]
        return i
    for f in P.f:
        ids = [at.setdefault(tuple(round(q, 5) for q in P.v[i]), len(at)) for i in f]
        for i in ids:
            of.setdefault(i, i)
        for i in ids[1:]:
            of[root(i)] = root(ids[0])
    out = {}
    for p, i in at.items():
        out.setdefault(root(i), []).append(p)
    return list(out.values())


def main():
    with open(PATH) as f:
        text = f.read()
    lay = json.loads(text)
    compact = json.dumps(lay) == text
    surf = R.finished()[2]
    moved = gone = 0
    was, now = [], []
    for i, k in enumerate("ABC"):
        stones, rows, name = heap(40 + i), [], "SM_Rim_Crumbs_" + k

        def lies(x, y, yaw, s):
            """The heap laid on the ground's own slope at a place: share of its stones without ground, the plane's normal and height, how far each stone
            then hovers. Its stones follow the ground no closer than that, so it sits as deep as lets nine of ten touch."""
            c, d = math.cos(-math.radians(yaw)), math.sin(-math.radians(yaw))
            px, py = s * (stones[:, 0] * c - stones[:, 1] * d), s * (stones[:, 0] * d + stones[:, 1] * c)
            g = np.array([np.nan if q is None else q for q in (surf.z(x + u, y + v) for u, v in zip(px, py))])
            mid = surf.z(x, y)
            if mid is None:
                return 1.0, None, None, None
            on = np.isfinite(g) & (g > mid - 0.45)
            if on.sum() < 20:
                return 1.0, None, None, None
            A = np.stack([px, py, np.ones(len(px))], 1)
            w = on.astype(float)
            for _ in range(6):                                              # what lies in a crack does not tilt the rest
                q = np.linalg.lstsq(A * w[:, None], np.where(on, g, 0) * w, rcond=None)[0]
                off = np.abs(A @ q - np.where(on, g, 0))
                w = on / (1 + (off / 0.02) ** 2)
            tilt = math.hypot(q[0], q[1])
            if tilt > 0.7:
                q[:2] *= 0.7 / tilt
            hover = A @ q + s * stones[:, 2] - g
            q[2] -= min(0.035, max(0.0, np.percentile(hover[on], 88)))
            hover = np.where(on, A @ q + s * stones[:, 2] - g, 1.0)
            return float((hover > 0.02).mean()), Vector((-q[0], -q[1], 1.0)).normalized(), float(q[2]), hover

        for X, Y, Z, pitch, yaw, roll, s in lay["batches"][name]:
            x, y, z = X / 100, -Y / 100, Z / 100
            r = math.hypot(x - R.CX, y - R.CY)
            ox, oy = (x - R.CX) / r, (y - R.CY) / r
            if pitch == roll == 0:
                c, d = math.cos(-math.radians(yaw)), math.sin(-math.radians(yaw))
                for u, v, low, _ in stones:
                    g = surf.z(x + s * (u * c - v * d), y + s * (u * d + v * c))
                    was.append(1.0 if g is None else z + s * low - g)
            best = None
            for j in range(0, 13):
                a, n, h, hover = lies(x + ox * 0.1 * j, y + oy * 0.1 * j, yaw, s)
                if n is not None and (best is None or a + 0.01 * j < best[0] + 0.01 * best[1]):
                    best = (a, j, n, h, hover)
                if a <= 0.05:
                    break
            if best is None or best[0] > 0.22:
                gone += 1
                continue
            _, j, n, h, hover = best
            now += hover.tolist()
            moved += j > 0
            fwd = (math.cos(-math.radians(yaw)), math.sin(-math.radians(yaw)), 0.0)
            rows.append(R.ue_tf((x + ox * 0.1 * j, y + oy * 0.1 * j, h), R.frame(Vector(fwd) - n * n.dot(Vector(fwd)), n), s))
        print("%s: %d of %d stay" % (name, len(rows), len(lay["batches"][name])))
        lay["batches"][name] = rows
    with open(PATH, "w", newline="") as f:
        f.write(json.dumps(lay))
    q = lambda a: "none" if not a else "%.0f %% over 1 cm, %.0f %% over 2 cm, %.0f %% over 5 cm" % tuple(100 * (np.array(a) > h).mean() for h in (0.01, 0.02, 0.05))
    print("[TD crumbs] %d moved, %d gone; stones above the ground before: %s; now: %s; the layout's form is %s" % (moved, gone, q(was), q(now), "the same" if compact else "NEW"))


main()
