"""THE DROP - two ropes tied to each other for the great pitch: a double fisherman's, each end wound twice round the other rope and pulled through itself.

  python3 blender/cathedral34/td_joining_knot.py        writes export/cathedral34/SM_Gear_JoiningKnot.fbx

Metres, z along the rope, the knot's middle in the origin: ten millimetres of white rope from above, nine of a red one from below.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_cathedral34_things as T  # noqa: E402
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402


def tube(bm, points, r, n=14):
    P = np.asarray(points, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    m = max(12, int(s[-1] / 0.0022))
    u = np.linspace(0, s[-1], m)
    P = np.stack([np.interp(u, s, P[:, k]) for k in range(3)], 1)
    for _ in range(3):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    a = np.cross(d[0], [0.3, 0.9, 0.2])
    rings, uv = [], bm.loops.layers.uv.verify()
    for i in range(m):
        a = a - d[i] * (a @ d[i])
        a /= np.linalg.norm(a)
        b = np.cross(d[i], a)
        rings.append([bm.verts.new(P[i] + r * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b)) for k in range(n)])
    for i in range(m - 1):
        for k in range(n):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
            f.smooth = True
            for loop, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                loop[uv].uv = (kk / n, u[min(ii, m - 1)] / 0.05)
    for ring, turn in ((rings[0], -1), (rings[-1], 1)):
        c = bm.verts.new(sum((v.co for v in ring), ring[0].co * 0) / n)
        for k in range(n):
            q = (c, ring[k], ring[(k + 1) % n])
            bm.faces.new(q[::turn])


def barrel(side, r, R, turns, long_):
    """One half: the rope comes along the axis from its own side, runs through the other half, turns back and is wound round both."""
    s = side
    x0 = 0.0052
    pts = [(-s * x0 * 0.4, 0, s * 0.105), (-s * x0, 0, s * 0.060), (-s * x0, 0.0, s * 0.012), (-s * x0, 0.0, -s * 0.010)]
    z0, z1 = -s * (0.014 + long_), -s * 0.014
    pts += [(-s * x0 * 1.0, 0.0, z0 + s * 0.006)]
    k = 46
    for i in range(k + 1):                                           # back over both ropes, turn by turn
        a = math.pi * (1.0 if s > 0 else 0.0) + s * 2 * math.pi * turns * i / k
        grow = min(1.0, i / 5.0)
        pts.append((R * grow * math.cos(a) + (1 - grow) * -s * x0, R * grow * math.sin(a), z0 + (z1 - z0) * i / k))
    tail = pts[-1]
    pts += [(tail[0] * 0.55, tail[1] * 0.55, z0 * 0.45 + z1 * 0.55), (s * 0.004, 0.0085, z0 * 0.9 + z1 * 0.1), (s * 0.010, 0.0145, z0 - s * 0.022), (s * 0.020, 0.019, z0 - s * 0.048), (s * 0.024, 0.026, z0 - s * 0.075)]
    return pts


t = T.Thing("SM_Gear_JoiningKnot")
for side, r, mat in ((1, 0.0050, "Rope"), (-1, 0.0045, "Tape")):
    bm = bmesh.new()
    tube(bm, barrel(side, r, 0.0125, 3.0, 0.030), r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = t.add(bm, mat)
    ob.modifiers.clear()
# the script of the things lays its own UVs when there are none: here the rope has them already
t.write()
