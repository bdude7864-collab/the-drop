"""THE DROP - rock and timber of mission 2.5 "Bad Air": the drift behind the stopping of 1894, its timber sets, its rails, the collar of the Number 3 Winze.

  python3 blender/under25/td_under25_drift.py Walk Drift Timber Rails       writes export/under25; unreal/Python/td_ue_under25_drift.py brings it into the engine

The way it goes: unreal/Setup/M25_Drift.json, a point every 25 cm of t. Metres in Unreal's own directions, x = s along the old street, y = q across it, z = u up, from points[0] on.
Everything hollow is one field (how far a place is from the rock, positive in the open) out of which the surface is cut; the helpers come from blender/under24/td_under24_rock.py.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.environ.get("TD_UNDER25_OUT", os.path.join(ROOT, "export", "under25"))
os.environ["TD_UNDER24_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "under24")]

import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402,F401
from scipy.spatial import cKDTree  # noqa: E402

import td_under24_rock as R  # noqa: E402
from td_under24_rock import F, G, H, V3, f_, rot, sm, unit  # noqa: E402,F401

rng = np.random.default_rng
TAU = 2 * math.pi
with open(os.path.join(ROOT, "unreal", "Setup", "M25_Drift.json"), encoding="utf-8") as _f:
    _P = np.array(json.load(_f)["points"], float)
T0, T1, HALF = 0.45, 52.6, 0.875                                     # it begins inside the yard's reveal, which ends at t 0.8; its end; half its width
WIDE, CROSS, NICHE, WINZE = (37.5, 46.0, 1.05), 40.0, 42.5, 50.0      # the passing place (from, to, how much wider on the left), the cross-cut on the right, the niche on the left, the winze
SMALL, WALL_AT, BEHIND = 0.875, 0.875 + 3.0, 3.0                      # the cross-cut: half its width, where the brick stands from the drift's middle, how much tunnel lies behind it


def _line():
    """The middle line every 5 cm of t, a little longer than the drift at both ends: t, x, y, z, and the way it goes."""
    t = np.arange(-1.0, 54.01, 0.05)
    x, y, z = (np.interp(t, _P[:, 0], _P[:, k] - _P[0, k]) for k in (1, 2, 3))
    a = np.radians(np.interp(t, _P[:, 0], np.degrees(np.unwrap(np.radians(_P[:, 4])))))
    d = np.stack([np.cos(a), np.sin(a)], 1)
    for e, i in ((t < 0, np.searchsorted(t, 0.0)), (t > _P[-1, 0], np.searchsorted(t, _P[-1, 0]))):
        x[e], y[e] = x[i] + (t[e] - t[i]) * d[i, 0], y[i] + (t[e] - t[i]) * d[i, 1]
        z[e], d[e] = z[i], d[i]
    return t, np.stack([x, y, z], 1), d


LT, LP, LD = _line()
_TREE = cKDTree(LP[:, :2])


def along(x, y):
    """For places seen from above: t, how far to the right of the middle line (as one walks in), the floor's height there."""
    q = np.stack([np.asarray(x, float).ravel(), np.asarray(y, float).ravel()], 1)
    _, i = _TREE.query(q)
    e = q - LP[i, :2]
    f = (e * LD[i]).sum(1)                                           # what is left along the line
    t = LT[i] + f
    right = np.stack([-LD[i, 1], LD[i, 0]], 1)
    return t.reshape(np.shape(x)), (e * right).sum(1).reshape(np.shape(x)), np.interp(t, LT, LP[:, 2]).reshape(np.shape(x))


def at(t):
    """The middle line at t: the place, the way on, the way to the right."""
    p = np.array([np.interp(t, LT, LP[:, k]) for k in range(3)])
    i = np.abs(LT - t).argmin()
    return p, LD[i], np.array([-LD[i, 1], LD[i, 0]])


def wide(t):
    """How much wider it is on the left."""
    return WIDE[2] * sm(WIDE[0] - 0.7, WIDE[0] + 0.5, t) * sm(WIDE[1] + 0.7, WIDE[1] - 0.5, t)


def field(x, y, z, rough=None, over=0.0):
    """Metres from the rock, positive in the open. rough(places) is added at walls and roof: positive is deeper into the rock. over: the roof so much higher."""
    t, l_, f = along(x, y)
    h = z - f
    n = 0.0 if rough is None else rough
    lean = 0.075 * np.clip(h / 1.6, 0, 1.2)                           # the walls lean in
    left, right = HALF + wide(t) - lean, HALF - lean
    k = np.where(l_ < 0, l_ / (HALF + wide(t)), l_ / HALF)
    head = 2.05 + over - 0.45 * np.abs(np.clip(k, -1.3, 1.3)) ** 3.6      # flat over the way, low at the sides
    mouth = sm(1.9, 0.8, t)                                          # at the stopping it is as large as the opening in the yard's wall
    head = head + mouth * (2.17 - head)
    left, right = left + mouth * (0.99 - left), right + mouth * (0.99 - right)
    main = np.minimum(np.minimum(np.minimum(l_ + left, right - l_), head - h) + n, np.minimum(t - 0.1, T1 - t))
    main = np.minimum(main, h)
    # the cross-cut, square to the drift
    p, d, r = at(CROSS)
    a = (x - p[0]) * r[0] + (y - p[1]) * r[1]
    b = (x - p[0]) * d[0] + (y - p[1]) * d[1]
    k = sm(0.5, 2.2, a)
    hc = z - (f * (1 - k) + p[2] * k)                                # its floor leaves the drift's own without a step
    end = WALL_AT + 0.34 + BEHIND
    fall = 1.95 * sm(end - 1.7, end - 0.1, a)                         # behind the brick the roof has come down
    s_ = SMALL + 0.50 * np.clip(1 - (a - 0.55) / 0.95, 0, 1) ** 2      # its mouth is wide and its corners are off: a man with a pack turns in here upright
    cross = np.minimum(np.minimum(s_ - 0.06 * np.clip(hc, 0, 1.6) - np.abs(b), 2.07 + over - 0.45 * np.abs(b / s_) ** 4 - hc) + n, np.minimum(np.minimum(a, end - a), hc - fall))
    # the niche in the left wall of the passing place
    p, d, r = at(NICHE)
    a = -((x - p[0]) * r[0] + (y - p[1]) * r[1])
    b = (x - p[0]) * d[0] + (y - p[1]) * d[1]
    hn = z - p[2] - 0.30
    niche = np.minimum(np.minimum(0.65 - np.abs(b), HALF + WIDE[2] + 0.90 - a), 1.40 - 0.10 * (b / 0.65) ** 2 - hn) + 0.6 * n
    niche = np.minimum(np.minimum(niche, hn), a - 0.8)
    # the winze
    p, d, r = at(WINZE)
    a = (x - p[0]) * r[0] + (y - p[1]) * r[1]
    b = (x - p[0]) * d[0] + (y - p[1]) * d[1]
    hole = np.minimum(np.minimum(0.85 - np.abs(a), 0.85 - np.abs(b)), p[2] + 0.6 - z)
    return np.maximum(np.maximum(main, cross), np.maximum(niche, hole)), t, l_, f


def surface(step, low=-3.4, rough=None, faces=None, over=0.0):
    """The rock's face, looking into the open, in metres. What lies at the mouth and in the winze under `low` is left open."""
    from skimage import measure
    lo, hi = LP.min(0) - [3.2, 3.2, 0], LP.max(0) + [3.2, 8.2, 2.4]
    p, _, r = at(CROSS)
    e = p[:2] + r * (WALL_AT + 0.34 + BEHIND + 0.4)
    lo[:2], hi[:2] = np.minimum(lo[:2], e - 1.2), np.maximum(np.minimum(hi[:2], LP.max(0)[:2] + 3.2), e + 1.2)
    ax = [np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step), np.arange(low, hi[2], step)]
    g = np.full([len(a) for a in ax], -1.0, F)
    X, Y = np.meshgrid(ax[0], ax[1], indexing="ij")
    d, _ = _TREE.query(np.stack([X.ravel(), Y.ravel()], 1))
    a = (X - p[0]) * r[0] + (Y - p[1]) * r[1]
    b = (X - p[0]) * r[1] - (Y - p[1]) * r[0]
    near = (d.reshape(X.shape) < 3.2) | ((a > 0) & (a < WALL_AT + 0.34 + BEHIND + 0.3) & (np.abs(b) < 1.3))
    i, j = np.nonzero(near)
    for k in range(0, len(i), 60000):
        ii, jj = i[k:k + 60000], j[k:k + 60000]
        x, y, z = (np.broadcast_to(v, (len(ii), len(ax[2]))) for v in (X[ii, jj][:, None], Y[ii, jj][:, None], ax[2][None]))
        v, *_ = field(x, y, z, None, over)
        if rough is not None:
            q = np.abs(v) < 0.22
            Q = np.stack([x[q], y[q], z[q]], -1)
            w = field(Q[:, 0], Q[:, 1], Q[:, 2], rough(Q), over)[0]
            v = v.copy()
            v[q] = w
        g[ii, jj] = v
    for c in range(2):
        for q in (0, -1):
            s = [slice(None)] * 3
            s[c] = q
            g[tuple(s)] = np.minimum(g[tuple(s)], -0.01)
    V, T, _, _ = measure.marching_cubes(g, 0.0)
    V = V * step + [a[0] for a in ax]
    c = V[T].mean(1)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    f = lambda P: field(P[:, 0], P[:, 1], P[:, 2], None, over)[0]      # noqa: E731
    up = unit(n)
    if (f(c + 0.03 * up) - f(c - 0.03 * up) > 0).mean() < 0.5:
        T = T[:, ::-1]
    if faces:
        V, T = thin(V, T, faces)
    t = along(V[T].mean(1)[:, 0], V[T].mean(1)[:, 1])[0]
    # lumps that hang free
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    T = T[~((t < T0) & (np.abs(V[T].mean(1)[:, 1]) < 1.6))]
    part = connected_components(coo_matrix((np.ones(2 * len(T)), (T[:, [0, 1]].ravel(), T[:, [1, 2]].ravel())), shape=(len(V), len(V))), directed=False)[1]
    T = T[part[T[:, 0]] == np.bincount(part[T[:, 0]]).argmax()]
    used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3)


def thin(V, T, faces):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("c")
    me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new("c", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, faces / len(T))
    bpy.ops.object.modifier_apply(modifier="d")
    me = ob.data
    me.calc_loop_triangles()
    return np.array([v.co for v in me.vertices]), np.array([t.vertices for t in me.loop_triangles])


def part(V, T, mat="Rock", smooth=50.0, **k):
    """A part for H.write out of a surface in Unreal's metres whose triangles, counted in a right handed frame, look the right way."""
    c = V.astype(float)
    B = c * [1000.0, -1000.0, 1000.0]
    T = T[:, ::-1]                                                   # the mirror turns them round
    t, _, f = along(c[:, 0], c[:, 1])
    full = lambda v: np.broadcast_to(np.asarray(v, float), (len(V),))      # noqa: E731
    uv0 = np.stack([t, -c[:, 2]], -1)
    d = dict(V=B, T=T, N=H.corner(B, T, smooth), mat=mat)
    d["uv"] = [uv0[T], np.stack([full(k.get("kind", 2.0)), np.full(len(V), 0.37)], -1)[T], np.stack([full(k.get("pool", 0.0)), full(k.get("worn", 0.0))], -1)[T]]
    d["col"] = np.stack([full(k.get("cav", 0.95)), full(k.get("wet", 0.4)), full(k.get("mud", 0.0)), full(k.get("soot", 0.0))], -1)
    return d


def shaft(n=9, m=26, rough=0.0):
    """The winze below the floor: four walls and a black bottom, from 0.5 m under the edge down."""
    p, d, r = at(WINZE)
    parts = []
    w = 0.85
    for a, b in ((d, r), (r, d), (-d, r), (-r, d)):
        U, Z = np.meshgrid(np.linspace(-w, w, n), np.linspace(-0.35, -6.0, m))
        P = np.stack([p[0] + a[0] * w + b[0] * U, p[1] + a[1] * w + b[1] * U, p[2] + Z], -1)
        if rough:
            k = np.maximum(R.hewn(P, 95) + 0.02, 0) * np.clip((-0.35 - Z) / 0.3, 0, 1)
            P = P + np.array([a[0], a[1], 0]) * k[..., None]
        parts.append(R.sheet(P, lambda c, a=a: np.tile([-a[0], -a[1], 0], (len(c), 1)), kind=1.8, wet=0.6, soot=np.clip(sm(-0.6, -4.2, Z), 0, 1), uv0=np.stack([U, -Z], -1)))
    U, W = np.meshgrid(np.linspace(-0.95, 0.95, 3), np.linspace(-0.95, 0.95, 3))
    P = np.stack([p[0] + d[0] * U + r[0] * W, p[1] + d[1] * U + r[1] * W, 0 * U + p[2] - 5.95], -1)
    parts.append(R.sheet(P, lambda c: np.tile([0, 0, 1.0], (len(c), 1)), kind=4.0, wet=0.2, soot=1.0))
    return parts


def frame_boxes(m):
    """The brick at the cross-cut's end as plain boxes: a door's opening of 0.92 x 1.62 m, its sill 12 cm high."""
    p, d, r = at(CROSS)
    M = np.array([[d[0], r[0], 0], [d[1], r[1], 0], [0, 0, 1.0]])
    c = np.array([*(p[:2] + r * (WALL_AT + 0.17)), p[2]])
    for (x0, x1, z0, z1) in ((-1.15, -0.46, -0.1, 2.3), (0.46, 1.15, -0.1, 2.3), (-0.46, 0.46, 1.74, 2.3), (-0.46, 0.46, -0.1, 0.12)):
        m.box(c + M @ np.array([(x0 + x1) / 2, 0, (z0 + z1) / 2]), ((x1 - x0) / 2, 0.17, (z1 - z0) / 2), M)


def merged(parts):
    """Several parts of one material as one, for a mesh that is only bumped into."""
    return parts


def walk():
    """What one walks on: no roughness, few triangles."""
    V, T = surface(0.10, low=-3.5, faces=26000)
    parts = [part(V, T)] + shaft(3, 3)
    m = R.Plain()
    frame_boxes(m)
    P = np.array(m.P)
    B = P.reshape(-1, 3) * [1000.0, -1000.0, 1000.0]
    q = np.arange(len(B)).reshape(-1, 3)
    n = unit(np.cross(B[q[:, 1]] - B[q[:, 0]], B[q[:, 2]] - B[q[:, 0]]))
    z = np.zeros((len(q), 3, 2))
    parts.append(dict(V=B, T=q, N=np.repeat(n[:, None], 3, 1), uv=[z, z + [1.0, 0.37], z], col=np.tile([0.9, 0.3, 0, 0], (len(B), 1)), mat="Rock"))
    H.write("SM_Under25_Drift_Walk", parts)
    # what is free over the floor's middle, and at the walls
    for x in np.arange(1.0, 52.1, 0.5):
        p, _, r = at(x)
        z = np.arange(0.05, 3.0, 0.01)
        v = field(np.full(len(z), p[0]), np.full(len(z), p[1]), p[2] + z)[0]
        if (z[v <= 0].min() if (v <= 0).any() else 9) < 2.02:
            print("   too low at t %.1f: %.2f" % (x, z[v <= 0].min()))


def rough(Q):
    """How a face looks that men have picked out: no line is straight, a bench here, a hollow there; never more than 2 cm into the way."""
    lay_ = np.mean([R.bed(Q[:, 2] + o)[0] for o in (-0.035, 0.0, 0.035)], 0)
    n = 0.036 + 0.034 * f_(Q, 1.25, 501, 3) + 0.020 * f_(Q, 0.40, 502, 3) + 0.009 * f_(Q, 0.14, 503, 2) - 0.16 * lay_
    return np.clip(n, -0.018, 0.16)


def iron(z):
    """Where a band of ironstone runs through at this height (1), as the picture on the rock has it."""
    q = (-np.asarray(z, float)) % 4.0
    out = np.zeros(np.shape(q))
    for a, (t, k, _) in zip(R.EDGES[:-1], R.BEDS):
        if k == "i":
            out = np.maximum(out, sm(-0.055, -0.01, q - a) * sm(0.26, 0.07, q - a - t))      # and what ran out of it
    return out


def drift():
    V, T = surface(0.052, rough=rough, faces=300000, over=0.08)      # the roof one sees is a little higher than the one one bumps into: the caps of the sets are let into it
    x, y, z = V.T
    t, l_, f = along(x, y)
    p, _, r = at(CROSS)
    a = (x - p[0]) * r[0] + (y - p[1]) * r[1]
    side = (np.abs(t - CROSS) < 1.3) & (a > HALF + 0.1)              # in the cross-cut
    f = np.where(side, p[2], f)
    h = z - f
    n1, n2, n3 = f_(V, 1.7, 511, 3), f_(V, 0.45, 512, 4), f_(V, 0.16, 513, 3)
    nz = np.zeros(len(V))
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for k in range(3):
        np.add.at(nz, T[:, k], fn[:, 2])
    q = np.zeros((len(V), 3))
    for k in range(3):
        np.add.at(q, T[:, k], fn)
    up = q[:, 2] / np.maximum(np.linalg.norm(q, axis=1), 1e-9)
    floor = sm(0.55, 0.85, up) * sm(0.20, 0.08, h)
    way = np.exp(-(l_ / 0.30) ** 2)
    kind = 2.0 - 0.95 * iron(z + 0.05 * n1 + 0.02 * n2) * sm(0.25, 0.45, h) - 0.75 * sm(0.18, 0.45, n1) * sm(1.35, 1.8, h)      # in the roof some of it fell and shows how it lies
    kind = np.clip(kind, 1, 2) * (1 - floor) + 4.0 * floor
    dip = sm(22.5, 24.2, t) * sm(30.5, 28.8, t)
    wet = np.clip(0.95 * sm(0.78, 0.45, h + 0.16 * n1 + 0.06 * n2) + 0.40 * sm(0.05, 0.5, f_(V * [1, 1, 0.2], 0.8, 514, 4)) + 0.10, 0, 1)
    mud = np.clip(0.50 * sm(0.65, 0.2, h) * sm(-0.1, 0.45, n2 + 0.4 * n1) + 0.5 * dip * sm(0.60, 0.30, h + 0.05 * n2), 0, 1)
    pool = floor * np.clip(1.15 * sm(23.2, 24.4, t) * sm(29.9, 28.7, t) + 0.55 * sm(0.15, 0.45, -n1 - 0.4 * n2) - 0.10 * way, 0, 1)
    soot = 0.32 * floor + 0.75 * sm(WALL_AT + 0.8, WALL_AT + 2.6, a) * side
    level = LP[:, 2].min() + 0.60                                    # so high the water stood once. The line itself is drawn by the material (Tide), here only where it is to be seen
    lime = sm(20.8, 22.6, t) * sm(32.0, 30.0, t) * sm(0.75, 0.45, np.abs(z - level)) * (1 - floor)
    d = part(V, T, kind=kind, wet=wet, mud=mud * (1 - 0.8 * floor), pool=pool, soot=np.clip(soot, 0, 1), cav=np.clip(0.80 + 0.35 * n3 + 0.2 * n2 - 0.25 * sm(1.5, 1.9, h), 0.1, 1))
    d["uv"][1] = np.stack([kind, 0.37 + lime * 0.63], -1)[d["T"]]
    d["uv"][2] = np.stack([pool, -np.clip(h, 0.0, 3.0) - 0.5], -1)[d["T"]]      # how high over the floor: the mud's edge comes from the material
    parts = [d] + shaft(13, 44, 1.0)
    # the brick at the cross-cut's end is the same as the stopping of 1894; its face looks to the drift
    c, s_ = -r[1], r[0]
    M = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.0]])
    S = np.diag([1.0, -1.0, 1.0])
    B = S @ M @ S
    o = np.array([*(p[:2] + r * WALL_AT), p[2]]) * [1000.0, -1000.0, 1000.0]
    for q in R.stopping_parts():
        parts.append(dict(q, V=q["V"] @ B.T + o, N=q["N"] @ B.T))
    print("   triangles: %s; the door of the cross-cut hangs like the stopping's: its wall at %s, yaw %.2f" % ([(k["mat"], len(k["T"])) for k in parts], (p[:2] + r * WALL_AT).round(3), math.degrees(math.atan2(s_, c))))
    H.write("SM_Under25_Drift", parts)


# ------------------------------------------------------------------ timber and iron (millimetres, Blender's frame: y the other way round)
def bake(m, paint, name, w=4096, h=None, far=90.0):
    d = R.loose(m, paint, name, w, h or w, far)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k)), os.path.join(OUT, "T_Under25_%s_%s.png" % (name, k)))
    return d


def pitch_pine(A):
    """R.wood, and on it what is left of the bark, long cracks, a few knots, the flat scars of an axe, white mould in patches."""
    R.wood(A, 0.8, 0.35)
    w = A.on("prop", "cap", "beam", "collar", "leg", "sleeper", "plank", "post")
    log = A.on("prop", "leg")
    p, l = A.p, R.grain(A)
    n1, n2, n3 = fbm_(p, 170, 72), fbm_(p, 28, 73), fbm_(l * V3(0.16, 1, 1).astype(F), 7.0, 76)
    # fibres: long, and never quite parallel
    f = fbm_(l * V3(0.018, 1, 1).astype(F) + V3(0, 1, 1).astype(F) * (5.0 * fbm_(l * V3(1, 0.2, 0.2).astype(F), 380, 77, 2))[:, None], 5.0, 78, 4)
    A.h += w * 0.9 * f
    A.c *= (1 + w * 0.42 * f)[:, None]
    # bark that the axe left on the logs, in strips: ridged along them, nearly black
    k = log * sm(0.02, 0.16, fbm_(l * V3(0.10, 1, 1).astype(F), 95.0, 79, 3) + 0.35 * n3)
    ridge = 1 - np.abs(fbm_(l * V3(0.12, 1, 1).astype(F), 15.0, 80, 3)) * 2.2
    A.h += k * (3.2 + 3.0 * np.clip(ridge, -0.6, 1))
    A.lay(k * 0.85, np.array([0.0125, 0.0105, 0.0085], F) * (0.65 + 0.75 * np.clip(ridge, 0, 1))[:, None], 0.88)
    # an axe went over what is squared, and over the logs here and there: long flat chips
    a, b, i = G.cells((l * V3(0.24, 1, 1).astype(F)), 40.0, 71)
    scar = w * (1 - k) * ((i % 1.0) > np.where(log, 0.86, 0.76)) * sm(0.04, 0.16, b - a)
    A.h -= scar * (1.4 + 2.0 * (i * 7.3 % 1.0)) * (0.35 + 0.65 * a)
    A.lay(scar * 0.30, np.array([0.030, 0.0225, 0.0155], F) * (0.75 + 0.5 * (i * 3.7 % 1.0))[:, None] * (1 + 0.4 * f)[:, None], 0.76)
    # knots: a few dark eyes, the wood round them swollen
    a, b, i = G.cells((l * V3(0.30, 1, 1).astype(F)), 118.0, 81)
    q = a * 118.0 / 17.0 * (1 + 0.25 * n2)                            # 1 at the knot's edge; it is a little longer along the grain
    eye = w * ((i % 1.0) > 0.74)
    A.h += eye * 2.4 * np.exp(-((q - 1.1) / 0.55) ** 2) - eye * 1.5 * sm(0.55, 0.2, q)
    A.lay(eye * sm(1.15, 0.85, q) * 0.85, np.array([0.0085, 0.0062, 0.0046], F) * (1 + 0.5 * np.sin(q * 13.0))[:, None], 0.80)
    # drying cracks: one or two run nearly the whole piece
    c = np.abs(fbm_(l * V3(0.011, 1, 1).astype(F), 62.0, 82, 3))
    c = w * sm(0.028, 0.008, c) * sm(-0.12, 0.10, fbm_(l * V3(1, 0.05, 0.05).astype(F), 420.0, 83, 2))
    A.h -= c * 9.0
    A.lay(c * 0.95, (0.0030, 0.0024, 0.0020), 0.95)
    m_ = w * sm(0.45, 0.64, n1 + 0.35 * n2)
    A.lay(m_ * 0.75, np.array([0.215, 0.215, 0.195], F) * (1 + 0.25 * n2)[:, None], 0.96)      # mould: white, like wool
    A.h += m_ * (1.2 + 1.0 * n2)


def fbm_(p, cell, seed, o=4):
    return R.fbm(p, cell, seed, o)


def timber():
    """Three sets for the drift and the collar of the winze, baked together."""
    m = G.Mesh()
    r = rng(112)
    legs = [R.round_wood("leg", 2090.0, 72 + 3 * i, 21 + i, taper=0.08) for i in range(4)]
    caps = [R.squared("cap", (1760.0, 168.0, 150.0), 31), R.squared("cap", (1740.0, 160.0, 154.0), 32)]
    half = [R.squared("cap", (900.0, 166.0, 150.0), 33 + i, 12) for i in range(2)]
    wedge = R.squared("beam", (240.0, 95.0, 46.0), 36, 6)
    for q in legs + caps + half + [wedge]:
        m += q
    UNDER = 1980.0                                                   # the cap's lower side: a man of 1.92 m walks under it; its ends go into the rock

    def lay_(lib, a, b, obj, roll=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        m.copies(lib, R.turned(a, b) @ rot((1, 0, 0), roll), 0.5 * (a + b), obj=obj)

    def foot(x, y, obj, k, top=(None, None), roll=0.0):
        """A leg from under the floor to the cap."""
        tx, ty = (x if top[0] is None else top[0]), (y if top[1] is None else top[1])
        lay_(legs[k], (x, y, UNDER - 2086.0), (tx, ty, UNDER + 4), obj, roll)
    a = "SM_Under25_Set_A"
    foot(-730, 4, a, 0, (-722, 0), 20)
    foot(732, -6, a, 1, (722, 0), 140)
    lay_(caps[0], (-880, 0, UNDER + 75), (880, 0, UNDER + 79), a)
    for x in (-790.0, 780.0):                                        # driven in over the cap, to the rock
        lay_(wedge, (x - 50, -60, UNDER + 172), (x + 20, 170, UNDER + 166), a, 6)
    b = "SM_Under25_Set_B"
    foot(-728, 0, b, 2, (-716, 6), 60)
    foot(726, 8, b, 3, (720, 0), 250)
    q = np.array([18.0, 0, UNDER + 50.0])                             # the cap has split in the middle and hangs there, to 1.95 m
    R_ = [((-880, 0, UNDER + 80), q + [-8, 0, 0]), ((880, 4, UNDER + 82), q + [14, 0, 4])]
    for k, (e, c) in enumerate(R_):
        e, c = np.asarray(e, float), np.asarray(c, float)
        lay_(half[k], c + unit(e - c) * 895, c, b, 180 * k)
        R.splinters(m, c, R.turned(e, c), 74, 61 + k, b, k=16, long=(40, 170))
    lay_(wedge, (-850, -10, UNDER - 24), (-612, 6, UNDER - 14), b, 0)
    lay_(wedge, (690, -120, UNDER + 176), (760, 110, UNDER + 168), b, 0)
    c = "SM_Under25_Set_C"
    foot(-734, -10, c, 1, (-724, 0), 200)
    foot(714, 175, c, 2, (742, -16), 330)                            # its foot has been pushed out of the way by the floor
    lay_(caps[1], (-872, 6, UNDER + 88), (872, -18, UNDER + 66), c, 180)
    lay_(wedge, (640, -40, UNDER - 24), (850, -20, UNDER - 6), c, 0)
    # the winze: x to the right as one walks in, +y back to where one comes from (Blender: -y)
    o = "SM_Under25_WinzeTop"
    across = [R.squared("collar", (1730.0, 205.0, 200.0), 41 + i, 18) for i in range(2)]
    side = [R.squared("collar", (2120.0, 190.0, 200.0), 43 + i, 20) for i in range(2)]
    near = R.squared("sleeper", (1730.0, 205.0, 200.0), 45, 40)      # the only sleeper here: that is how paint() knows it
    for q in across + side + [near]:
        m += q
    for k, y in enumerate((-955.0, 955.0)):
        lay_(across[k], (-865, y, 100), (865, y + r.normal(0, 4), 98), o)
    for k, x in enumerate((-765.0, 765.0)):
        lay_(side[k], (x, -1060, 98), (x + r.normal(0, 4), 1060, 100), o, 90)
    lay_(near, (-865, -955, 298), (865, -953, 300), o)
    lay_(across[1], (865, 956, 299), (-865, 953, 297), o, 180)
    for k, x in enumerate((-765.0, 765.0)):
        lay_(side[1 - k], (x, 1058, 300), (x, -1058, 298), o, 90)
    for k, (x, top) in enumerate(((-770.0, 1240.0), (772.0, 930.0))):      # what carried the windlass: one post still has the seat of the barrel, the other one broke off
        L = G.Mesh()

        def seat(P, x=x, top=top, k=k):
            w = lambda c_, j: R.fbm(np.asarray(P, F).reshape(-1, 3), c_, 90 + 7 * k + j, 3).reshape(P.shape[:-1])      # noqa: E731
            D = np.stack([5 * w(420, 0) + 2 * w(90, 1), 5 * w(420, 2) + 2 * w(90, 3), 0 * P[..., 0]], -1)
            if k == 0:
                D[..., 2] = -np.where(P[..., 2] > top - 40, 62 * np.sqrt(np.clip(1 - (P[..., 1] / 66.0) ** 2, 0, 1)), 0)
            else:
                D[..., 2] = np.where(P[..., 2] > top - 40, 60 * w(60, 4) + 40 * w(24, 5) - 0.30 * P[..., 1], 0)
            return P + D
        m.box("post", (x, 0, top / 2 - 60), (150, 190, top + 120), r=12, seg=2, n=(4, 12, 22), deform=seat, obj=o, smooth=45)
        if k:
            R.splinters(m, np.array([x, 0, top - 20]), R.turned((x, 0, 0), (x, 0, top)), 66, 71, o, k=14, long=(30, 190))
    for x in (-330.0, 60.0):                                         # a ladder went down here: two stubs of it, one rung
        m.box("post", (x, 842, -330), (62, 46, 1640), r=6, seg=1, n=(1, 1, 18), deform=lambda P, x=x: P + np.stack([4 * R.fbm(np.asarray(P, F).reshape(-1, 3), 300, 81, 3).reshape(P.shape[:-1]), 0 * P[..., 0],
              np.where(P[..., 2] < -1000, 70 * R.fbm(np.asarray(P, F).reshape(-1, 3), 40, 82, 3).reshape(P.shape[:-1]), 0)], -1), obj=o, smooth=45)
    m.tube("prop", np.stack([np.linspace(-352, 82, 10), np.full(10, 838.0) + 3 * np.sin(np.arange(10)), 168 - 5 * np.sin(np.linspace(0, math.pi, 10))], 1), 17.0, n=9, obj=o, smooth=60)
    for x in (-330.0, 60.0):
        m.lathe("bolt", [(0.1, 7), (9, 6), (13, 2), (13, -3)], n=6, M=rot((1, 0, 0), 90), at=(x, 818, 300), obj=o, smooth=40)

    def paint(A):
        pitch_pine(A)
        p, l = A.p, A.l                                              # l: the place in the beam itself, x along it, y towards the hole, z up
        q = np.abs(l[:, 0] - 95.0 - 0.05 * l[:, 1] - 2.5 * fbm_(l, 90, 74))      # where a rope ran over the edge: smooth, narrow, not old
        k = A.on("sleeper") * np.clip(sm(88, 97, l[:, 2]) * sm(-103, -60, l[:, 1]) + sm(88, 99, l[:, 1]) * sm(-60, 40, l[:, 2]), 0, 1)
        deeper = 0.45 + 0.75 * sm(10, 100, l[:, 1])
        A.h -= k * 9.0 * deeper * np.clip(1 - (q / 6.0) ** 2, 0, 1)
        A.h += k * 0.9 * np.exp(-((q - 8.0) / 2.0) ** 2)
        A.lay(k * sm(8.0, 4.0, q) * 0.92, np.array([0.120, 0.088, 0.058], F) * (1 + 0.15 * fbm_(l, 12, 75))[:, None], 0.44)
        A.ao = np.where(k * sm(8.0, 4.0, q) > 0.5, 0.72, A.ao)
        deep = sm(-150, -900, p[:, 2]) * (np.abs(p[:, 0]) < 500) * (p[:, 1] > 500)
        A.c *= (1 - 0.9 * deep)[:, None]
    d = bake(m, paint, "Timber", 4096, 4096)
    for n in (a, b, c, o):
        H.write(n, [d[n]])


RUN = (0.6, 48.6, 33.0)                                              # the rails: from, to, where a joint has come up


def place(P, t0, side, long, lift=0.0, wob=0.0, seed=0):
    """Bends a piece that lies along x (from 0 on) into the way: millimetres in Blender's frame."""
    t = t0 + np.clip(P[:, 0], -40, long * 1000 + 40) / 1000
    c = np.stack([np.interp(t, LT, LP[:, k]) for k in range(3)], 1) * 1000
    a = np.unwrap(np.arctan2(LD[:, 1], LD[:, 0]))
    a = np.interp(t, LT, a)
    right = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    w = side + wob * np.sin(t * 1.9 + seed) + 0.6 * wob * np.sin(t * 5.3 + 2 * seed)
    q = c + right * (w - P[:, 1])[:, None]
    q[:, 2] += P[:, 2] + lift * np.exp(-((t - RUN[2]) / 0.42) ** 2) + 0.5 * wob * np.sin(t * 2.7 + 3 * seed)
    return q * [1, -1, 1]


def rails():
    """Two light rails on sleepers that have sunk into the mud, along the drift's own line."""
    m = G.Mesh()
    o = "SM_Under25_Rails"
    r = rng(48)
    lib = []
    prof = [(x * 0.82, z * 0.80) for x, z in R.RAIL]
    keep, R.RAIL[:] = list(R.RAIL), prof
    for k in range(2):                                               # two lengths of 3 m, each in two strips
        L = G.Mesh()
        L.seat = V3(0, 0, 0)
        i0 = len(L.isl)
        for h in range(2):
            R.rail(L, (20000.0 + 1500 * h, 4000.0 * k, 0), (20000.0 + 1500 * (h + 1), 4000.0 * k, 0), "_lib", n=11, wob=0.0)
        R.outwards(L, i0)
        L.seat = V3(20000.0, 4000.0 * k, 0)
        m += L
        lib.append(L)
    R.RAIL[:] = keep
    sleep = [R.squared("sleeper", (940.0, 150.0, 96.0), 51 + i, 10) for i in range(3)]
    plate = G.Mesh()
    plate.seat = V3(0, 16000, 0)
    plate.box("strap", plate.seat, (260, 9, 34), r=2, n=(4, 1, 1), obj="_lib")
    spike = G.Mesh()
    spike.seat = V3(0, 17000, 0)
    spike.box("bolt", spike.seat + V3(0, 0, 4), (16, 24, 13), r=3, obj="_lib")
    for q in sleep + [plate, spike]:
        m += q
    joints = [RUN[0], 3.0] + [3.0 * k for k in range(2, 17)] + [RUN[1]]
    for s_, side in ((-1, -315.0), (1, 315.0)):
        for i, (a, b) in enumerate(zip(joints[:-1], joints[1:])):
            L = lib[int(r.integers(0, 2))]
            up = 62.0 * ((abs(b - RUN[2]) < 0.01) and s_ < 0)        # the left one's end has come up
            sd, wob = r.uniform(0, 6), 2.5

            def bend(P, a=a, b=b, up=up, sd=sd, side=side):
                q = P.copy()
                q[:, 0] *= (b - a - 0.008) / 3.0
                return place(q + [0, 0, 12.0], a, side + (up > 0) * 10 * np.exp(-((a + q[:, 0] / 1000 - RUN[2]) / 0.3) ** 2), b - a, up, 2.5, sd)
            m.copies(L, bend=bend, obj=o)
            if 0 < i and not (abs(a - RUN[2]) < 0.01 and s_ < 0):
                for e in (-9.0, 9.0):
                    m.copies(plate, bend=lambda P, a=a, e=e, side=side: place(P + [0, e, 30.0], a, side, 1.0), obj=o)
    t = RUN[0] + 0.25
    while t < RUN[1]:
        k, yaw, dz = int(r.integers(0, 3)), r.normal(0, 0.035), r.normal(-34, 7)
        M = rot((0, 0, 1), 90 + math.degrees(yaw))
        off = r.normal(0, 22)
        m.copies(sleep[k], bend=lambda P, t=t, M=M, dz=dz, off=off: place((P @ M.T) * [1, 1, 1] + [0, 0, dz], t, off, 0.4), obj=o)
        for s_ in (-1, 1):
            for e in (-1, 1):
                if r.random() < 0.85:
                    m.copies(spike, bend=lambda P, t=t, s_=s_, e=e: place(P + [0, e * 34.0, 15.0], t + 0.02 * e, 315.0 * s_, 0.4), obj=o)
        t += 0.80 + r.normal(0, 0.03)

    def paint(A):
        R.wood(A, 0.9, 0.9)
        p = A.p
        n1, n2 = fbm_(p, 330, 91), fbm_(p, 40, 92)
        fe = A.on("rail")
        top = fe * sm(0.80, 0.95, A.n[:, 2]) * (A.l[:, 2] * 0 + 1)
        A.lay(top * sm(-0.2, 0.3, n1) * 0.35, np.array([0.050, 0.032, 0.022], F), 0.62, 0.3)      # tubs ran here last in 1894, somebody's boots since
    d = bake(m, paint, "Rails", 2048, 2048)[o]
    H.write(o, [d])


if __name__ == "__main__":
    import time
    os.makedirs(OUT, exist_ok=True)
    for what in sys.argv[1:]:
        t0 = time.time()
        {"Walk": walk, "Drift": drift, "Timber": timber, "Rails": rails}[what]()
        print("%s done in %.0f s" % (what, time.time() - t0), flush=True)
