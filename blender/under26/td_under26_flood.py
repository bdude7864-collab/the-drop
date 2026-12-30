"""THE DROP - rock and timber of mission 2.6 "Flood Pulse": the pump house of 1889, the level to Number Three Winze, the east heading before and after the flood, the gantry, drift wood.

  python3 blender/under26/td_under26_flood.py Walk Rock Lime Wood Drift       writes export/under26; unreal/Python/td_ue_under26_rock.py brings it into the engine

Metres in the mission's own frame (unreal/Setup/SPEC_M26_FloodPulse.md): x along the chamber, y across it, z up, origin in the middle of the pump house's floor; the same directions as in Unreal.
Everything hollow is one field (how far a place is from the rock, positive in the open) out of which the surface is cut. The helpers come from blender/under24/td_under24_rock.py and
blender/under25/td_under25_drift.py.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.environ.get("TD_UNDER26_OUT", os.path.join(ROOT, "export", "under26"))
os.environ["TD_UNDER25_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "under25")]

import numpy as np  # noqa: E402

import td_under25_drift as D  # noqa: E402
from td_under25_drift import F, G, H, R, V3, f_, rot, sm, unit  # noqa: E402,F401

rng = np.random.default_rng
TAU = 2 * math.pi
HX, HY, SPRING, CROWN = 6.5, 3.4, 3.6, 5.9                            # the pump house: half its length and width, where the vault begins, its height
LOFT = (-0.6, 5.0, 4.8, 3.95, 6.0)                                   # the valve loft: from x to x, its back wall, floor, roof
SUMP, KERB = (4.6, -1.6, 0.8, -3.0), (1.04, 0.16)                    # the sump: middle, half its side, its bottom; its kerb: half the outer side, how high
LEVEL = (-26.4, 0.6, 1.0, 2.1, 0.7)                                  # the level: its west end, its middle line, half its width, its height, its floor at the west end
WINZE = (-28.8, -26.4, -0.4, 1.6, 0.7, 7.7)                          # the foot of the shaft
HEAD = (13.5, 0.4, 0.95, 2.0, -1.2)                                  # the east heading: its end, middle line, half its width, its height, its floor at the end
WEST, EAST = -6.90, 6.90                                             # here the pump house ends and the level and the heading begin; a timber set stands over both joints
SETS = [-6.93, -8.70, -10.50, -12.30, -14.10, -15.90, -17.70, -19.50, -21.30, -23.10, -24.90]      # the level's timber sets
BENCH = (2.95, 4.65, 4.00, 4.26, 4.38)                               # in the loft: from x to x, from y to y, its top


def level_floor(x):
    return LEVEL[4] * np.clip((-HX - x) / (-HX - LEVEL[0]), 0, 1)


def head_floor(x):
    return HEAD[4] * np.clip((x - HX) / (HEAD[0] - HX), 0, 1)


def room(x, y, z, kerb=True, low=0.0):
    """The chamber: straight walls, an elliptical vault, and round the sump its kerb. low: so far under the floor it goes on (the seen floor is made of flags)."""
    up = np.maximum(z - SPRING, 0)
    r = np.sqrt((y / HY) ** 2 + (up / (CROWN - SPRING)) ** 2)
    arch = np.hypot(y, up) * (1 / np.maximum(r, 1e-3) - 1)
    d = np.minimum(np.minimum(HX - np.abs(x), np.where(up > 0, np.where(r < 1e-3, 2.0, arch), HY - np.abs(y))), z + low)
    m = np.maximum(np.abs(x - SUMP[0]), np.abs(y - SUMP[1]))
    if kerb:
        d = np.minimum(d, np.maximum(np.maximum(m - KERB[0], z - KERB[1]), SUMP[2] - m))
    return np.maximum(d, np.minimum(np.minimum(SUMP[2] - m, z - SUMP[3]), 0.3 - z))


def loft(x, y, z):
    """The recess in the north wall. Its roof runs out into the vault, so that a man who stands on the ladder's last rung has room for his head."""
    k = (x - 0.5 * (LOFT[0] + LOFT[1])) / (0.5 * (LOFT[1] - LOFT[0]))
    roof = np.where(y > 2.6, LOFT[4], CROWN + (LOFT[4] - CROWN) * sm(0, 2.6, y)) - 0.35 * np.abs(np.clip(k, -1.2, 1.2)) ** 8
    side = np.minimum(np.minimum(x - LOFT[0], LOFT[1] - x), roof - z)
    back = np.minimum(np.minimum(LOFT[2] - y, y - (HY - 0.02)), z - LOFT[3])
    front = np.minimum(np.minimum(HY + 0.02 - y, y), z - SPRING + 0.3)
    return np.minimum(side, np.maximum(back, front))


def level(x, y, z, over=0.0, low=0.0):
    k = (y - LEVEL[1]) / LEVEL[2]
    h = z - level_floor(x)
    head = LEVEL[3] + over - 0.42 * np.abs(np.clip(k, -1.3, 1.3)) ** 3.8
    d = np.minimum(np.minimum(LEVEL[2] - 0.05 * np.clip(h, 0, 1.8) - np.abs(y - LEVEL[1]), head - h), h + low)
    return np.minimum(d, np.minimum(x - LEVEL[0] + 0.3, -HX + 0.2 - x))


def winze(x, y, z):
    return np.minimum(np.minimum(np.minimum(x - WINZE[0], WINZE[1] - x), np.minimum(y - WINZE[2], WINZE[3] - y)), np.minimum(z - WINZE[4], 9.0 - z))


def heading(x, y, z, shut, over=0.0, rough=None):
    """The heading: 0.4 m of it always open; shut: a plug of mud from there on; open: washed out, with a hole at the end."""
    k = (y - HEAD[1]) / HEAD[2]
    h = z - head_floor(x)
    head = HEAD[3] + over - 0.40 * np.abs(np.clip(k, -1.3, 1.3)) ** 3.8
    d = np.minimum(np.minimum(HEAD[2] - 0.05 * np.clip(h, 0, 1.8) - np.abs(y - HEAD[1]), head - h), h)
    if shut:
        n = 0.0 if rough is None else rough
        return np.minimum(d, np.minimum(x - HX + 0.2, EAST + 0.10 + 0.42 * np.clip(h, 0, 2.2) + n - x))
    d = np.minimum(d, np.minimum(x - HX + 0.2, HEAD[0] - x))
    return np.maximum(d, np.minimum(np.minimum(hole(y, h) + (0.10 if rough is None else 0.0), h), x - HEAD[0] + 0.4))      # what one bumps into is wider than what one sees: nothing there may catch a shoulder


def hole(y, h):
    """What the water broke through the heading's end: upright and ragged, a metre wide, as high as a man. The gap of mission 2.7 begins with the same outline."""
    a = np.arctan2(h - 1.0, y - HEAD[1] - 0.05)
    edge = 0.90 + 0.07 * np.sin(3 * a + 0.7) + 0.05 * np.sin(7 * a + 2.0) + 0.03 * np.sin(13 * a)
    return edge - np.hypot((y - HEAD[1] - 0.05) * 1.50, (h - 1.0) * 0.80)


def field(x, y, z, shut=False, rough=None, over=0.0, plain=True):
    """Metres from the rock, positive in the open. rough is added at walls and roofs: positive is deeper into the rock."""
    n = 0.0 if rough is None else rough
    hall = np.maximum(room(x, y, z, kerb=plain, low=0.0 if plain else 0.09), loft(x, y, z)) + n
    if rough is not None:                                            # floors stay where one walks on them
        flat = np.where((y > HY - 0.02) & (z > SPRING), z - LOFT[3], z + 0.09)
        m = np.maximum(np.abs(x - SUMP[0]), np.abs(y - SUMP[1]))
        hall = np.where(m < SUMP[2] + 0.25, np.minimum(hall, np.maximum(z + 0.09, SUMP[2] + 0.10 - m)), np.minimum(hall, flat + 0.012 * np.clip(n / 0.05, -1, 1)))
    low = 0.0 if rough is None else DRAIN[2] * np.exp(-((y - DRAIN[0] - 0.016 * np.sin(1.7 * x) - 0.010 * np.sin(4.3 * x + 1.0)) / (DRAIN[1] + 0.014 * np.sin(2.9 * x + 0.5) + 0.010 * np.sin(7.1 * x))) ** 4) * sm(-7.0, -7.4, x) * (x > LEVEL[0])      # the drain: dug with a shovel, not drawn with a ruler
    ways = np.maximum(level(x, y, z, over, low), heading(x, y, z, shut, over, None if rough is None else 3.0 * n)) + 0.8 * n
    if rough is not None:
        f = np.where(x < 0, level_floor(x), head_floor(x))
        f = f - low
        if not shut:                                                 # the flood left its silt in waves
            f = f + 0.017 * sm(7.2, 8.4, x) * np.sin(TAU * (x + 0.10 * np.sin(2.6 * y + 0.8 * x)) / 0.36) * (1 + 0.6 * np.sin(1.7 * x))
        ways = np.minimum(ways, z - f + 0.25 * n)
    return np.maximum(np.maximum(hall, ways), winze(x, y, z) + 0.5 * n)


def cut(box, step, shut=False, rough=None, over=0.0, plain=True):
    """The surface in this box (x, x, y, y, z, z) in a right handed count of the mission's metres; it looks into the open."""
    from skimage import measure
    ax = [np.arange(math.floor(a / step), math.ceil(b / step) + 1) * step for a, b in (box[:2], box[2:4], box[4:])]
    g = np.empty([len(a) for a in ax], F)
    for i in range(0, len(ax[0]), 8):
        X, Y, Z = np.meshgrid(ax[0][i:i + 8], ax[1], ax[2], indexing="ij")
        v = field(X, Y, Z, shut, None, over, plain)
        if rough is not None:
            q = np.abs(v) < 0.30
            P = np.stack([X[q], Y[q], Z[q]], -1)
            v[q] = field(P[:, 0], P[:, 1], P[:, 2], shut, rough(P), over, plain)
        g[i:i + 8] = v
    V, T, _, _ = measure.marching_cubes(g, 0.0)
    V = V * step + [a[0] for a in ax]
    c = V[T].mean(1)
    n = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    f = lambda P: field(P[:, 0], P[:, 1], P[:, 2], shut, None, over, plain)      # noqa: E731
    if (f(c + 0.05 * n) - f(c - 0.05 * n) > 0).mean() < 0.5:
        T = T[:, ::-1]
    return V, T


def only(V, T, keep):
    T = T[keep(V[T].mean(1))]
    used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3)


def flat(V, T, angle=1.0, faces=None):
    """The same shape with few triangles; the open edges stay as they are."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("c")
    me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new("c", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if faces:
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
        u, c = np.unique(e, axis=0, return_counts=True)
        rim = np.zeros(len(V))
        rim[np.unique(u[c == 1])] = 1
        for _ in range(3):
            for a, b in ((0, 1), (1, 0)):
                np.maximum.at(rim, u[:, a], 0.999 * rim[u[:, b]] * (rim[u[:, b]] > 0.99))
        w = ob.vertex_groups.new(name="rim")
        w.add([int(i) for i in np.nonzero(rim > 0)[0]], 1.0, "REPLACE")
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = min(1.0, faces / len(T))
        d.vertex_group, d.invert_vertex_group, d.vertex_group_factor = "rim", True, 1000.0
    else:
        d = ob.modifiers.new("d", "DECIMATE")
        d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(angle)
    bpy.ops.object.modifier_apply(modifier="d")
    me = ob.data
    me.calc_loop_triangles()
    return np.array([v.co for v in me.vertices]), np.array([t.vertices for t in me.loop_triangles])


def part(V, T, mat="Rock", smooth=50.0, **k):
    """A part for H.write out of a surface in the mission's metres."""
    B = np.asarray(V, float) * [1000.0, -1000.0, 1000.0]
    T = T[:, ::-1]                                                   # the mirror turns them round
    full = lambda v: np.broadcast_to(np.asarray(v, float), (len(V),))      # noqa: E731
    d = dict(V=B, T=T, N=H.corner(B, T, smooth), mat=mat)
    uv0 = k.get("uv0", np.stack([V[:, 0] + V[:, 1], -V[:, 2]], -1))
    d["uv"] = [uv0[T], np.stack([full(k.get("kind", 2.0)), np.full(len(V), 0.37)], -1)[T], np.stack([full(k.get("pool", 0.0)), full(k.get("worn", 0.0))], -1)[T]]
    d["col"] = np.stack([full(k.get("cav", 0.95)), full(k.get("wet", 0.4)), full(k.get("mud", 0.0)), full(k.get("soot", 0.0))], -1)
    return d


ROOM, WAY, END = (-7.3, 7.3, -3.9, 5.2, -3.2, 6.4), (-29.2, -6.5, -0.9, 2.1, -0.3, 8.4), (6.5, 14.2, -0.9, 1.7, -1.7, 2.6)


def pieces(step, **k):
    """The place in its three parts: the pump house, the level with the foot of the winze, the heading shut and open."""
    out = {}
    V, T = cut(ROOM, step, **k)
    out["PumpHouse"] = only(V, T, lambda c: (c[:, 0] > WEST) & (c[:, 0] < EAST))
    V, T = cut(WAY, step, **k)
    out["Level"] = only(V, T, lambda c: (c[:, 0] <= WEST) & (c[:, 2] < WINZE[5]))
    for n, s in (("Heading_Shut", True), ("Heading_Open", False)):
        V, T = cut(END, step, shut=s, **k)
        out[n] = only(V, T, lambda c: (c[:, 0] >= EAST) & (c[:, 0] < 14.05))
    return out


def boxes(m, name):
    """What is timber or iron, as plain boxes: middle, half its size."""
    if name == "PumpHouse":
        x0, x1, y0, y1, z = BENCH
        m.box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.025), ((x1 - x0) / 2, (y1 - y0) / 2, 0.025))
    legs = []
    if name == "Level":
        legs = [(x, LEVEL[1] + s * (LEVEL[2] - 0.13), float(level_floor(x)) + 0.95) for x in SETS for s in (-1, 1)]
    elif name.startswith("Heading"):
        legs = [(EAST + 0.03, HEAD[1] + s * (HEAD[2] - 0.13), 0.90) for s in (-1, 1)]
        if name.endswith("Open"):
            legs += [(8.70, -0.36, 0.55), (8.78, 1.16, 0.55), (10.58, -0.38, 0.25)]
    for x, y, z in legs:                                             # the legs of the timber sets
        m.box((x, y, z), (0.075, 0.075, 1.0))
    return m


GANTRY = (-5.8, -1.2, -3.3, -1.95, 2.35)                             # from x to x, from y to y, the top of its boards
STAIR = (-1.2, 0.9, -3.2, -2.4, 10)                                  # from x to x (its foot), from y to y, how many risers


def gantry_boxes(m):
    x0, x1, y0, y1, z = GANTRY
    m.box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.10), ((x1 - x0) / 2, (y1 - y0) / 2, 0.10))
    m.box((-4.9, -3.12, z + 0.44), (0.80, 0.14, 0.025))               # its bench
    for x in (x0 + 0.12, x0 + 2.3, x1 - 0.12):
        m.box((x, y1 - 0.09, z / 2 - 0.1), (0.08, 0.08, z / 2 - 0.1))
    a, b, c, d, n = STAIR
    for i in range(1, n):
        x = b - (b - a) * (i - 0.5) / n
        m.box((x, (c + d) / 2, z * i / n - 0.025), ((b - a) / n / 2 + 0.02, (d - c) / 2, 0.025))
    return m


def plain_part(m, mat="Rock"):
    B = np.array(m.P).reshape(-1, 3) * [1000.0, -1000.0, 1000.0]
    q = np.arange(len(B)).reshape(-1, 3)                             # Plain counts in Unreal's left handed frame already
    n = unit(np.cross(B[q[:, 1]] - B[q[:, 0]], B[q[:, 2]] - B[q[:, 0]]))
    z = np.zeros((len(q), 3, 2))
    return dict(V=B, T=q, N=np.repeat(n[:, None], 3, 1), uv=[z, z + [1.0, 0.37], z], col=np.tile([0.9, 0.3, 0, 0], (len(B), 1)), mat=mat)


def walk():
    """What one walks on and bumps into."""
    for n, (V, T) in pieces(0.10).items():
        V, T = flat(V, T, 1.5)
        parts = [part(V, T, smooth=20.0)]
        m = boxes(R.Plain(), n)
        if len(m.P):
            parts.append(plain_part(m))
        H.write("SM_Under26_%s_Walk" % n, parts)
    H.write("SM_Under26_Gantry_Walk", [plain_part(gantry_boxes(R.Plain()))])


# ------------------------------------------------------------------ the limewash: what is painted on the four walls (R how thick it lies, G what the water wrote, B rust, A soot)
PX, TOP, ROWS, WIDTH = 0.0036, 4.66, 1365, 4096                      # metres to a pixel; the upper edge of a strip; three strips one over the other: north, south, west and east side by side
PINS = [("N", -5.35, 2.35), ("N", -3.55, 2.95), ("N", -2.05, 2.30), ("N", 1.30, 2.62), ("N", 3.35, 2.45), ("N", 5.70, 2.86), ("S", -6.05, 3.05), ("S", -3.90, 3.42), ("S", -1.55, 3.05), ("S", 1.75, 2.42),
        ("S", 3.95, 3.10), ("S", 5.85, 2.52), ("W", -2.35, 2.75), ("W", 2.45, 2.55), ("E", -2.20, 2.90), ("E", 2.35, 2.62)]      # iron in the walls: which wall, how far along it, how high
LAMPS = [("N", -3.55, 2.95), ("S", 1.75, 2.42), ("W", 2.45, 2.55), ("E", -2.20, 2.90), ("N", 5.70, 2.86)]      # from these hung lamps
WINTERS = [(0.405, 0.50), (0.424, 0.70), (0.446, 0.55), (0.462, 0.95), (0.476, 0.45), (0.488, 0.75), (0.503, 1.00), (0.517, 0.50), (0.531, 0.85), (0.549, 0.60), (0.566, 0.95), (0.592, 0.35)]
FLOODS = [(1.322, 0.70), (1.349, 0.95), (1.384, 0.55)]
HIGHEST = [(3.402, 0.95)]


def lime_uv(c, n):
    """Which of the four walls a triangle belongs to by its middle and its way of looking, as a function of the place: its corner in the painting."""
    w = np.where(np.abs(n[:, 1]) * 1.15 > np.abs(n[:, 0]), np.where(c[:, 1] > 0, 0, 1), np.where(c[:, 0] < 0, 2, 3))

    def at(P):                                                       # P (k, 3, 3)
        a = np.where((w < 2)[:, None], P[..., 0] + 0.5 * WIDTH * PX, P[..., 1] + 0.25 * WIDTH * PX + (w == 3)[:, None] * 0.5 * WIDTH * PX) / (WIDTH * PX)
        b = (np.minimum(w, 2)[:, None] * ROWS + np.clip((TOP - P[..., 2]) / PX, 2, ROWS - 3)) / WIDTH
        return np.stack([a, 1 - b], -1)                              # the picture counts from above, Blender from below
    return w, at


def i_of(q, seed):
    """A number between 0 and 1 for every whole step of q."""
    return np.modf(np.abs(np.sin(np.floor(q) * 12.9898 + seed) * 43758.5453))[0]


def walls(k):
    """The strip k: the places of its pixels, how far along the wall, which wall."""
    a = (np.arange(WIDTH) + 0.5) * PX
    z = TOP - (np.arange(ROWS) + 0.5) * PX
    if k < 2:
        s, w = a - 0.5 * WIDTH * PX, np.full(WIDTH, k)
        x, y = s, np.full(WIDTH, HY if k == 0 else -HY)
    else:
        half = 0.5 * WIDTH * PX
        s, w = np.where(a < half, a, a - half) - 0.5 * half, np.where(a < half, 2, 3)
        x, y = np.where(w == 2, -HX, HX), s
    S, Z = np.meshgrid(s, z)
    P = np.stack([np.broadcast_to(x, S.shape), np.broadcast_to(y, S.shape), Z], -1).astype(F)
    return P, S.astype(F), Z.astype(F), np.broadcast_to(w, S.shape)


def lime_strip(k):
    P, S, Z, w = walls(k)
    one = lambda cell, seed, o=3: f_(np.stack([S[0], 0 * S[0] + 7.7 * w[0], 0 * S[0] + 3.3 * seed], -1), cell, 640 + seed, o)[None]      # noqa: E731      a wavering along the wall
    big, mid, fine = f_(P, 1.5, 601, 4), f_(P, 0.40, 602, 5), f_(P, 0.085, 603, 4)
    q = P + 0.03 * np.stack([mid, big, fine], -1)
    a1, b1, i1 = (v.reshape(S.shape) for v in G.cells(q.reshape(-1, 3), 0.150, 604))
    i2 = G.cells(q.reshape(-1, 3), 0.052, 605)[2].reshape(S.shape)
    chips = 0.28 * (i1 % 1.0 - 0.5) + 0.15 * (i2 % 1.0 - 0.5)        # it comes off in angular flakes, large and small
    m_ = 0.13 * i_of(S / 0.13, 17) - 0.065                           # every stroke of the brush ends where the arm ended
    over = 4.10 + 0.10 * one(1.1, 1) + 1.2 * m_ + 0.05 * one(0.05, 2)      # so high the brush reached; over that only splashes
    cover = 0.71 + 0.46 * big + 0.30 * mid + chips + 0.05 * fine
    cover -= 0.40 * sm(0.50, 0.14, Z + 0.12 * mid) + 0.14 * np.exp(-((Z - 1.30) / 0.10) ** 2) + 0.05 * sm(1.5, 0.8, Z)
    cover -= 0.9 * sm(-0.14, 0.14, Z - over + 0.08 * f_(P * [2.5, 2.5, 0.16], 0.09, 606, 4) + 0.05 * mid)
    drop = G.cells((P * [1, 1, 0.55]).reshape(-1, 3).astype(F), 0.16, 607)
    d_, n_ = drop[0].reshape(S.shape), drop[2].reshape(S.shape) % 1.0
    cover = np.maximum(cover, 0.62 * (Z > over) * (n_ > 0.80) * (d_ * 0.16 < 0.012 + 0.03 * (n_ - 0.8)))      # splashes from the brush
    # men and tubs have rubbed it off at the openings
    for wall, m, half, top in ((2, LEVEL[1], LEVEL[2], LEVEL[3]), (3, HEAD[1], HEAD[2], HEAD[3])):
        d = np.hypot(np.maximum(np.abs(S - m) - half, 0), np.maximum(Z - top, 0))
        cover -= (w == wall) * 0.55 * sm(0.42, 0.05, d + 0.10 * mid)
    # what the water wrote
    down = f_(P * [1, 1, 0.045], 0.030, 608, 3)                      # threads that run down
    brown = np.zeros_like(S)

    def line(z0, a, seed, blur, veil, run):
        nonlocal brown
        h = z0 + 0.0130 * one(2.1, 3) + 0.0100 * one(0.55, seed) + 0.0075 * one(0.13, seed + 40) + 0.0040 * one(0.035, seed + 80, 2)
        dz = Z - h - 0.004 * fine
        i = a * np.clip(0.60 + 0.95 * one(0.9, seed + 120) + 0.55 * one(0.16, seed + 160) + 0.5 * mid, 0.05, 1.2)
        v = np.where(dz > 0, np.exp(-(np.maximum(dz, 0) / 0.0042) ** 2), 0.78 * np.exp(np.minimum(dz, 0) / blur) + veil * np.exp(np.minimum(dz, 0) / 0.11) * (0.6 + 0.8 * sm(-0.2, 0.4, mid)))
        v = np.maximum(v, (dz < 0) * run * sm(0.10, 0.34, down) * np.exp(np.minimum(dz, 0) / 0.16))
        brown = 1 - (1 - brown) * (1 - np.clip(i * v, 0, 1))
    for j, (z0, a) in enumerate(WINTERS):
        line(z0, a, 10 + j, 0.0075, 0.16, 0.35)
    for j, (z0, a) in enumerate(FLOODS):
        line(z0, a, 24 + j, 0.0090, 0.20, 0.50)
    line(*HIGHEST[0], 30, 0.0050, 0.12, 0.30)
    brown = 1 - (1 - brown) * (1 - np.clip(0.22 * sm(0.60, 0.50, Z + 0.04 * mid) + 0.34 * sm(0.48, 0.10, Z + 0.10 * mid) + 0.13 * sm(1.36, 1.0, Z + 0.05 * mid) * (0.7 + mid) + 0.05 * sm(3.42, 3.0, Z), 0, 1))
    # rust from every pin, soot over every lamp
    rust, soot = np.zeros_like(S), 0.10 * sm(3.2, 4.4, Z) * (1 + big)
    r = rng(609 + k)
    for wall, a, h in PINS:
        on = w == "NSWE".index(wall)
        if not on.any():
            continue
        x, y = S - a, Z - h
        d = np.hypot(x, y)
        cover -= on * 0.75 * np.exp(-(d / 0.055) ** 2) * (1 + mid)
        long = r.uniform(0.7, 2.1)
        for j in range(3):                                           # one broad run and two threads
            o, wd = (0.0, 0.018) if j == 0 else (r.uniform(-0.03, 0.03), 0.006)
            path = o + 0.030 * f_(np.stack([0 * Z[:, :1] + a, 0 * Z[:, :1] + j, Z[:, :1]], -1), 0.35, 610 + j, 3)
            below = np.clip(-y, 0, None)
            v = (y < 0.004) * np.exp(-((x - path * sm(0, 0.25, below)) / (wd * (1 + 0.8 * below))) ** 2) * np.exp(-below / (long * (1.0 if j == 0 else 0.6))) * (0.75 + 0.6 * down)
            rust = np.maximum(rust, on * np.clip(v, 0, 1))
        rust = np.maximum(rust, on * 0.9 * np.exp(-(d / 0.030) ** 2))
        if (wall, a, h) in LAMPS:
            up = y - 0.10
            x = x + 0.05 * f_(P, 0.5, 630, 2) * np.clip(up, 0, 1)
            v = (up > -0.05) * np.exp(-np.abs(x / (0.09 + 0.24 * np.clip(up, 0, None) ** 0.8)) ** 1.6) * (1.10 * np.exp(-np.clip(up, 0, None) / 2.6)) * sm(-0.05, 0.12, up)
            soot = np.maximum(soot, on * np.clip(v * (0.85 + 0.5 * mid), 0, 1))
    im = np.stack([np.clip(cover, 0, 1), np.clip(brown, 0, 1), np.clip(rust, 0, 1), np.clip(soot, 0, 1)], -1)
    return (im * 255 + 0.5).astype(np.uint8)


def lime():
    im = np.concatenate([lime_strip(k) for k in range(3)] + [np.zeros((1, WIDTH, 4), np.uint8)])[:WIDTH]
    R.cv2.imwrite(os.path.join(OUT, "T_Under26_Lime_M.png"), im[..., [2, 1, 0, 3]])
    print("   limewash: %s, covered %.2f, brown %.2f" % (im.shape, (im[:4095, :, 0] > 127).mean(), im[:4095, :, 1].mean() / 255), flush=True)


# ------------------------------------------------------------------ the good surface
DRAIN = (-0.035, 0.115, 0.13)                                        # between the posts and the sleepers: its middle line, half its width, how deep


def rough(Q):
    """Metres deeper into the rock: faces cut by hand, nearly flat where the limewash is, broken in the vault. Never more than 3 cm into the room."""
    x, y, z = Q.T
    lay_ = np.mean([R.bed(z + o)[0] for o in (-0.035, 0.0, 0.035)], 0)
    hall = np.abs(x) < 6.8
    vault = sm(3.3, 4.5, z) * hall
    h = z - np.where(x < 0, level_floor(x), head_floor(x))
    roof = np.where(hall, sm(4.5, 5.3, z), sm(1.40, 1.75, h) * (h < 2.9))      # a roof runs along a bed: where it crossed from one into the next, steps with ragged edges stood in it, and a lamp below made black holes of them
    n = 0.030 + (0.028 * f_(Q, 1.25, 621, 3) + 0.019 * f_(Q, 0.42, 622, 3) + 0.009 * f_(Q, 0.15, 623, 2)) * (1 - 0.35 * roof * ~hall) - 0.10 * lay_ * (1 + 0.6 * vault) * (1 - 0.94 * roof)
    if vault.any():
        a = G.cells((Q * [1.0, 1.0, 1.7]).astype(F), 0.62, 624)[2] % 1.0
        n = n + vault * (0.10 * np.abs(f_(Q, 1.9, 625, 3)) + (0.085 - 0.045 * roof) * (a - 0.35))
    n = n * (1 - 0.55 * np.exp(-((x + 0.5) / 0.6) ** 2) * (y > 3.0) * (z < 5.0))      # behind the ladder and the gauge board it is straight
    return np.clip(n, -0.030, 0.24)


def slope(V, T):
    """How much every point looks up."""
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    q = np.zeros((len(V), 3))
    for k in range(3):
        np.add.at(q, T[:, k], fn)
    return q[:, 2] / np.maximum(np.linalg.norm(q, axis=1), 1e-9)


def share(d, m, mat, more=None):
    """Some triangles of a part as a part of another material; the normals stay, so that no seam shows."""
    T = d["T"][m]
    used, inv = np.unique(T, return_inverse=True)
    out = dict(V=d["V"][used], T=inv.reshape(-1, 3), N=d["N"][m], uv=[u[m] for u in d["uv"]] + ([more] if more is not None else []), col=d["col"][used], mat=mat)
    return out


def block(c, half, seed, mat="Rock", r=0.018, step=0.05, turn=0.0, **k):
    """A stone cut by hand: middle, half its size, metres."""
    c, h = np.asarray(c, float), np.asarray(half, float)
    parts = []
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        q = [np.unique(np.concatenate([[-h[w], -h[w] + 0.35 * r, -h[w] + r], np.linspace(-h[w] + r, h[w] - r, max(2, int(2 * h[w] / step))), [h[w] - r, h[w] - 0.35 * r, h[w]]])) for w in (u, v)]
        A, B = np.meshgrid(*q, indexing="ij")
        for sg in (-1, 1):
            P = np.zeros(A.shape + (3,))
            P[..., a], P[..., u], P[..., v] = sg * h[a], A, B
            core = np.clip(P, -(h - r), h - r)
            e = P - core
            P = core + r * unit(e) * np.minimum(1, np.linalg.norm(e, axis=-1, keepdims=True) / r * 1.0)
            w = P + c + seed * 1.7
            P = P + unit(P - core + 1e-9) * (0.006 * f_(w, 0.30, 651, 3) + 0.0035 * f_(w, 0.07, 652, 3) - 0.010 * sm(0.25, 0.6, f_(w, 0.11, 653, 2)))[..., None]
            t = math.radians(turn)
            P = np.stack([P[..., 0] * math.cos(t) - P[..., 1] * math.sin(t), P[..., 0] * math.sin(t) + P[..., 1] * math.cos(t), P[..., 2]], -1) + c
            look = np.zeros(3)
            look[a] = sg
            look = np.array([look[0] * math.cos(t) - look[1] * math.sin(t), look[0] * math.sin(t) + look[1] * math.cos(t), look[2]])
            parts.append(R.sheet(P, lambda m, look=look: np.tile(look, (len(m), 1)), mat=mat, smooth=50, **k))
    return parts


def stone(c, half, seed, **k):
    """A stone as it broke: a few flat faces, their edges a little knocked."""
    from scipy.spatial import ConvexHull
    q = rng(int(seed * 1000))
    P = unit(q.normal(size=(17, 3))) * np.asarray(half, float) * (0.78 + 0.42 * q.random((17, 1)))
    T = ConvexHull(P).simplices
    out = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * P[T].mean(1)).sum(1) < 0
    T[out] = T[out][:, ::-1]
    for _ in range(3):
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        m = inv.reshape(3, -1).T + len(P)
        P = np.concatenate([P, 0.5 * (P[u[:, 0]] + P[u[:, 1]])])
        T = np.concatenate([np.stack([T[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], T[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], T[:, 2]], 1), m])
    P = P * (1 + 0.075 * f_(P + 13.0 * seed, 0.11, 655, 3) + 0.030 * f_(P + 13.0 * seed, 0.035, 656, 2))[:, None]
    return [part(P + np.asarray(c, float), T, smooth=42.0, **k)]


def busy(x, y):
    """Where feet went (1): from the level's mouth past the pump to the ladder, to the stair and to the heading."""
    d = np.full(np.shape(x), 9.0)
    for a, b in (((-6.5, 0.6), (-1.6, 1.4)), ((-1.6, 1.4), (-0.2, 2.8)), ((-1.6, 1.4), (3.2, 1.4)), ((3.2, 1.4), (6.6, 0.4)), ((-4.6, 0.7), (-1.0, -1.6)), ((-1.0, -1.6), (1.3, -2.8))):
        a, b = np.array(a), np.array(b)
        t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) ** 2).sum(), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]))
    return np.exp(-(d / 0.42) ** 2)


def floor():
    """Flags of sandstone and over them, in every joint and corner, a skin of dry mud."""
    parts, r = [], rng(660)
    y, row = -HY - 0.10, 0
    sump = lambda c: (np.maximum(np.abs(c[:, 0] - SUMP[0]), np.abs(c[:, 1] - SUMP[1])) > SUMP[2] + 0.06) & (np.abs(c[:, 0]) < EAST - 0.02)      # noqa: E731
    while y < HY + 0.05:
        b = r.uniform(0.52, 0.68)
        x = -HX - 0.35 - r.uniform(0, 0.5)
        while x < HX + 0.3:
            a = r.uniform(0.60, 1.15)
            g = 0.007
            u = np.unique(np.concatenate([[0, 0.006, 0.018], np.linspace(0.05, a - 2 * g - 0.05, max(3, int(a / 0.085))), [a - 2 * g - 0.018, a - 2 * g - 0.006, a - 2 * g]]))
            v = np.unique(np.concatenate([[0, 0.006, 0.018], np.linspace(0.05, b - 2 * g - 0.05, max(3, int(b / 0.085))), [b - 2 * g - 0.018, b - 2 * g - 0.006, b - 2 * g]]))
            A, B = np.meshgrid(u, v, indexing="ij")
            e = np.minimum(np.minimum(A, a - 2 * g - A), np.minimum(B, b - 2 * g - B))
            seed = row * 37 + int(x * 100)
            X, Y = x + g + A, y + g + B
            P = np.stack([X, Y, 0 * X], -1)
            z = r.normal(-0.001, 0.0035) + r.normal(0, 0.004) * (A / a - 0.5) + r.normal(0, 0.004) * (B / b - 0.5) + 0.0035 * f_(P + seed, 0.35, 661, 3) - 0.030 * np.sqrt(np.clip(1 - e / 0.016, 0, 1)) * (e < 0.016)
            z = z - 0.007 * busy(X, Y) * np.clip(e / 0.10, 0, 1)      # hollow where they walked
            if r.random() < 0.05:                                    # a corner is gone
                z = z - 0.05 * sm(0.24, 0.20, np.hypot(A - (a if r.random() < 0.5 else 0), B - (b if r.random() < 0.5 else 0)) + 0.05 * f_(P, 0.08, 662, 3))
            jx, jy = 0.004 * f_(P + 3, 0.10, 663, 2), 0.004 * f_(P + 9, 0.10, 664, 2)
            P = np.stack([X + jx, Y + jy, z], -1)
            parts.append(R.sheet(P, lambda c: np.tile([0, 0, 1.0], (len(c), 1)), kind=1.0, wet=0.12, worn=0.62 + 0.25 * busy(X, Y), cav=np.clip(0.55 + e / 0.03 * 0.4, 0, 0.95), uv0=np.stack([X, Y], -1), keep=sump, smooth=50))
            x += a
        y += b
        row += 1
    X, Y = np.meshgrid(np.arange(-HX - 0.35, HX + 0.36, 0.045), np.arange(-HY - 0.15, HY + 0.16, 0.045), indexing="ij")
    P = np.stack([X, Y, 0 * X], -1)
    wall = np.minimum(HX - np.abs(X), HY - np.abs(Y))
    kerb = np.maximum(np.abs(X - SUMP[0]), np.abs(Y - SUMP[1])) - KERB[0]
    n1, n2, n3 = f_(P, 1.4, 671, 3), f_(P, 0.34, 672, 4), f_(P, 0.09, 673, 3)
    b_ = busy(X, Y)
    Z = -0.004 + 0.010 * n1 + 0.006 * n2 + 0.0022 * n3 - 0.010 * b_ + 0.034 * np.exp(-np.clip(wall, 0, 9) / 0.22) + 0.020 * np.exp(-np.clip(kerb, 0, 9) / 0.12)
    parts.append(R.sheet(np.stack([X, Y, Z], -1), lambda c: np.tile([0, 0, 1.0], (len(c), 1)), kind=4.0, wet=np.clip(0.10 + 0.25 * sm(0.1, 0.5, -n1), 0, 1), cav=0.95, uv0=np.stack([X, Y], -1), keep=sump, smooth=60))
    # the kerb: ten stones round the hole, one with a corner off
    a, h = KERB[0], KERB[1]
    w = 0.5 * (a - SUMP[2] + 0.02)
    for s_ in (-1, 1):
        for x0, x1 in ((-a, -0.36), (-0.36, 0.42), (0.42, a)):
            parts += block((SUMP[0] + 0.5 * (x0 + x1), SUMP[1] + s_ * (a - w), 0.5 * h - 0.05 + r.normal(0, 0.003)), (0.5 * (x1 - x0) - 0.005, w, 0.5 * h + 0.05), 11 + 3 * s_ + x0, kind=1.0, worn=0.55, wet=0.2)
        for y0, y1 in ((-a + 2 * w, 0.05), (0.05, a - 2 * w)):
            parts += block((SUMP[0] + s_ * (a - w), SUMP[1] + 0.5 * (y0 + y1), 0.5 * h - 0.05 + r.normal(0, 0.003)), (w, 0.5 * (y1 - y0) - 0.005, 0.5 * h + 0.05), 23 + 3 * s_ + y0, kind=1.0, worn=0.55, wet=0.2)
    return parts


def pump_house(V, T):
    x, y, z = V.T
    up = slope(V, T)
    n1, n2, n3 = f_(V, 1.7, 511, 3), f_(V, 0.45, 512, 4), f_(V, 0.16, 513, 3)
    in_loft = (y > HY + 0.02) & (z > 3.8) & (x > LOFT[0] - 0.05) & (x < LOFT[1] + 0.05)
    h = np.where(in_loft, z - LOFT[3], z)
    vault = sm(3.9, 4.8, z)
    fl = sm(0.55, 0.85, up) * sm(0.20, 0.08, h) * in_loft
    kind = 2.0 - vault * (0.95 * D.iron(z + 0.05 * n1 + 0.02 * n2) + 0.80 * sm(-0.05, 0.25, n1 + 0.4 * n2))
    wet = np.clip(0.10 + 0.55 * sm(0.25, 0.55, f_(V * [1, 1, 0.2], 0.9, 514, 4)) * sm(2.0, 4.0, z) + 0.6 * (z < -0.2), 0, 1)
    soot = np.clip(0.55 * np.exp(-(((x - 3.4) / 0.9) ** 2 + ((y - 4.0) / 0.7) ** 2)) * sm(4.9, 5.9, z) + 0.30 * sm(5.0, 5.8, z) * sm(-0.2, 0.4, n1) + sm(-1.2, -2.7, z), 0, 1)      # under the lamp's hook; the sump is black below
    d = part(V, T, kind=np.clip(kind, 1, 2) * (1 - fl) + 1.6 * fl, wet=wet, mud=0.35 * fl * sm(-0.1, 0.4, n2 + 0.5 * n1), worn=0.45 * fl, soot=soot, cav=np.clip(0.80 + 0.35 * n3 + 0.2 * n2 - 0.15 * vault, 0.1, 1))
    # one code everywhere: where a mesh goes from "so high over the floor" to "so worn", the value between them says "on the floor", and a line of mud follows the triangles
    d["uv"][2] = np.stack([0 * z, -np.where(z < -0.05, 3.0, np.clip(h, 0, 3)) - 0.5], -1)[T[:, ::-1]]
    c, n = V[T].mean(1), unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    west, east = (np.abs(c[:, 1] - LEVEL[1]) < LEVEL[2] + 0.02) & (c[:, 2] < LEVEL[3] + 0.02) & (c[:, 0] < -HX - 0.05), (np.abs(c[:, 1] - HEAD[1]) < HEAD[2] + 0.02) & (c[:, 2] < HEAD[3] + 0.02) & (c[:, 0] > HX + 0.05)
    limed = (c[:, 2] < 4.60) & (c[:, 2] > -0.12) & (np.abs(n[:, 2]) < 0.80) & (np.abs(c[:, 0]) < HX + 0.30) & (np.abs(c[:, 1]) < HY + 0.30) & ~west & ~east
    limed &= ~((c[:, 1] > HY + 0.06) & (c[:, 2] > 3.75) & (c[:, 0] > LOFT[0] - 0.05) & (c[:, 0] < LOFT[1] + 0.05)) & ~(np.maximum(np.abs(c[:, 0] - SUMP[0]), np.abs(c[:, 1] - SUMP[1])) < SUMP[2] + 0.2)
    w, at = lime_uv(c[limed], n[limed])
    Q = V[T[:, ::-1][limed]]                                          # the corners in the order that part() gave them
    return [share(d, ~limed, "Rock"), share(d, limed, "Lime", at(Q))] + floor()


def way_part(V, T, shut):
    """Level and headings: rock, a floor of mud with a drain, and in the headings what the flood left."""
    x, y, z = V.T
    up = slope(V, T)
    n1, n2, n3 = f_(V, 1.7, 511, 3), f_(V, 0.45, 512, 4), f_(V, 0.16, 513, 3)
    f = np.where(x < 0, np.where(x < LEVEL[0], WINZE[4], level_floor(x)), head_floor(x))
    h = z - f
    fl = sm(0.55, 0.85, up) * sm(0.25, 0.10, h)
    kind = 2.0 - 0.95 * D.iron(z + 0.05 * n1 + 0.02 * n2) * sm(0.25, 0.45, h) - 0.75 * sm(0.18, 0.45, n1) * sm(1.35, 1.8, h)
    plug = np.zeros(len(V))
    if shut is True:                                                 # all that fills it: mud and stones
        plug = sm(EAST + 0.02, EAST + 0.10, x) * (np.abs(y - HEAD[1]) < HEAD[2] + 0.1) * sm(-0.9, -0.2, -np.abs(up - 0.4) + 0.2)
    kind = np.clip(kind, 1, 2) * (1 - fl) + 4.0 * fl
    kind = kind * (1 - plug) + 4.0 * plug
    drain = np.exp(-((y - DRAIN[0]) / DRAIN[1]) ** 4) * (x < 0) * (x > LEVEL[0]) * fl
    wet = np.clip(0.70 * sm(0.55, 0.20, h + 0.16 * n1 + 0.06 * n2) + 0.45 * sm(0.05, 0.5, f_(V * [1, 1, 0.2], 0.8, 514, 4)) + 0.10 + 0.4 * (x < LEVEL[0]), 0, 1)
    pool = np.clip(fl * 0.55 * sm(0.2, 0.5, -n1 - 0.4 * n2) * (x < 0) + 1.2 * drain * sm(-0.05, -0.09, h), 0, 1)
    d = part(V, T, kind=kind, wet=wet, mud=np.clip(0.5 * sm(0.65, 0.2, h) * sm(-0.1, 0.45, n2 + 0.4 * n1), 0, 1) * (1 - fl), pool=pool,
             soot=np.clip(0.30 * fl + sm(4.5, 7.4, z) + (0.35 * sm(13.6, 14.05, x) if shut is False else 0), 0, 1), cav=np.clip(0.80 + 0.35 * n3 + 0.2 * n2 - 0.25 * sm(1.5, 1.9, h) * (z < 2.9), 0.1, 1), mat="Level" if x.mean() < 0 else "Rock")
    pale = (x < 0) * sm(0.35, 0.15, np.abs(z - 0.52)) * (1 - fl) * sm(-24.0, -21.0, x)
    d["uv"][1] = np.stack([kind, 0.37 + 0.63 * pale], -1)[T[:, ::-1]]
    d["uv"][2] = np.stack([pool, -np.clip(h, 0, 3) - 0.5], -1)[T[:, ::-1]]
    return [d] + ([stream()] if x.mean() < 0 else [])


def stream():
    """The water in the level's drain: clear and hardly moving, a hand under the floor. UV2.x over 1.5 tells the shader."""
    X, Y = np.meshgrid(np.arange(-26.32, -7.40, 0.12), np.linspace(-0.165, 0.165, 9) + DRAIN[0], indexing="ij")
    Z = level_floor(X) - 0.062 + 0.0015 * np.sin(9.0 * X + 25.0 * Y) + 0.001 * np.sin(23.0 * X - 14.0 * Y)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    n = X.shape[1]
    a = (np.arange(X.shape[0] - 1)[:, None] * n + np.arange(n - 1)).ravel()
    T = np.concatenate([np.stack([a, a + n, a + 1], -1), np.stack([a + 1, a + n, a + n + 1], -1)])
    d = part(V, T, kind=4.0, wet=0.0, mud=0.0, pool=2.0, soot=0.0, cav=1.0, mat="Level")
    d["uv"][1] = np.tile([4.0, 0.37], (len(T), 3, 1))
    d["uv"][2] = np.tile([2.0, -0.5], (len(T), 3, 1))
    return d


def rock():
    P = pieces(0.052, rough=rough, over=0.08, plain=False)
    for n, (V, T) in P.items():
        print("   %s: %d triangles as cut" % (n, len(T)), flush=True)
        most = dict(PumpHouse=205000, Level=190000).get(n, 90000)
        if len(T) > most:
            V, T = flat(V, T, faces=most)
        if n == "PumpHouse":
            parts = pump_house(V, T)
        else:
            parts = way_part(V, T, {"Heading_Shut": True, "Heading_Open": False}.get(n))
        if n == "Heading_Shut":                                      # stones in the plug
            q = rng(890)
            for k in range(22):
                h = 1.75 * (k + q.random()) / 22
                y = HEAD[1] + q.uniform(-0.78, 0.78) * (1 - 0.25 * (h > 1.4))
                a = np.sort(q.uniform(0.07, 0.20, 3))[::-1] * (1.15 - 0.3 * h / 1.8)
                c = (EAST + 0.13 + 0.42 * h + q.uniform(0.0, 0.05), y, float(head_floor(7.1)) + h)
                parts += stone(c, a if q.random() < 0.5 else a[[1, 0, 2]], 31.0 + 1.9 * k, kind=1.0 + 0.7 * q.random(), wet=0.15, mud=0.42, cav=0.85)
        for k in {"PumpHouse": ("house",), "Level": ("level", "rails"), "Heading_Shut": ("shut",), "Heading_Open": ("open",)}[n]:      # timber and iron: Drift, Pit and Rails leave it there
            f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_%s.npz" % k)
            if os.path.exists(f):
                with np.load(f) as q:
                    parts.append(dict(V=q["V"], T=q["T"], N=q["N"], uv=[q["uv"]], mat=str(q["mat"])))
            else:
                print("   no %s yet" % f)
        H.write("SM_Under26_" + n, parts)


# ------------------------------------------------------------------ timber and iron (millimetres, Blender's frame: y the other way round)
def bake(m, paint, name, w=4096, h=None, far=90.0):
    d = R.loose(m, paint, name, w, h or w, far)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k)), os.path.join(OUT, "T_Under26_%s_%s.png" % (name, k)))
    return d


def lay(m, lib, a, b, obj, roll=0.0):
    """Sets a piece of the pattern book down from a to b (metres, the mission's frame)."""
    a, b = R.low(*a), R.low(*b)
    m.copies(lib, R.turned(a, b) @ rot((1, 0, 0), roll), 0.5 * (a + b), obj=obj)


def post(m, x, y, z0, z1, size, obj, seed, broken=0.0, part="post"):
    """A squared post that stands; broken: how ragged its upper end is, mm."""
    def bend(P):
        w = lambda c, j: R.fbm(np.asarray(P, F).reshape(-1, 3) + 777.0 * seed, c, 90 + j, 3).reshape(P.shape[:-1])      # noqa: E731
        D_ = np.stack([5 * w(420, 0) + 2 * w(90, 1), 5 * w(420, 2) + 2 * w(90, 3), 0 * P[..., 0]], -1)
        if broken:
            D_[..., 2] = np.where(P[..., 2] > 1000 * z1 - 60, broken * (0.7 * w(60, 4) + 0.5 * w(22, 5)) - 0.4 * broken * (P[..., 0] - 1000 * x) / size, 0)
        return P + D_
    h = 1000 * (z1 - z0)
    m.box(part, (1000 * x, -1000 * y, 500 * (z0 + z1)), (size, size, h), r=9, seg=2, n=(4, 4, max(3, int(h / 95))), deform=bend, obj=obj, smooth=45)
    if broken:
        c = np.array([1000 * x, -1000 * y, 1000 * z1 - 20])
        R.splinters(m, c, R.turned((0, 0, 0), (0, 0, 1)), 0.42 * size, 700 + seed, obj, k=12, long=(20, 1.6 * broken))


def bolt(m, x, y, z, obj, M=None, r=13):
    """The nut of a bolt; without M it looks north, into the room."""
    m.lathe("bolt", [(0.1, 9), (0.7 * r, 8), (r, 3), (r, -3), (1.9 * r, -3), (1.9 * r, -7)], n=6, M=rot((1, 0, 0), 90) if M is None else M, at=R.low(x, y, z), obj=obj, smooth=40)


def bracket(m, x, y, z, obj, reach=0.42):
    """A forged bracket: its plate on the wall behind y, its arm to the north under z."""
    c = lambda a, b, h: (1000 * a, -1000 * b, 1000 * h)      # noqa: E731
    m.box("strap", c(x, y + 0.5 * reach, z - 0.008), (62, 1000 * reach, 14), r=2.5, seg=1, n=(1, 6, 1), obj=obj, smooth=40)
    m.box("strap", c(x, y + 0.010, z - 0.20), (62, 14, 400), r=2.5, seg=1, n=(1, 1, 6), obj=obj, smooth=40)
    m.tube("rod", np.stack([np.full(7, 1000 * x), -1000 * (y + np.linspace(0.012, reach - 0.05, 7)), 1000 * (z - 0.34 + 0.325 * np.linspace(0, 1, 7) ** 0.8)], 1), 11.0, n=8, obj=obj, smooth=60)
    for h in (0.07, 0.33):
        bolt(m, x, y + 0.017, z - h, obj, r=10)


def grey(A, tide=False):
    """Timber that the water has had every winter: grey, the soft wood washed out between the hard, cracked along the grain, brown where iron sits in it. tide: stains at the heights of the old lines."""
    p, l = A.p, R.grain(A)
    st = A.on("stave")
    l = np.where(st[:, None], np.stack([l[:, 2], l[:, 1] * np.cos(l[:, 0]), l[:, 1] * np.sin(l[:, 0])], -1), l).astype(F)
    w = A.on("plank", "beam", "post", "prop", "leg", "stave", "head", "split")
    fe = A.on("strap", "bolt", "rod", "hoop")
    f = lambda q, c, k, o=4: R.fbm(np.asarray(q, F), c, 700 + k, o)      # noqa: E731
    n1, n2, n3 = f(p, 430, 1), f(p, 62, 2), f(p, 8, 3)
    along = lambda a: l * V3(a, 1, 1).astype(F)      # noqa: E731
    wave = V3(0, 1, 1).astype(F) * (9.0 * f(l * V3(1, 0.25, 0.25).astype(F), 420, 4, 2))[:, None]
    ring = f(along(0.010) + wave, 9.0, 5, 3)
    hard = sm(-0.22, 0.30, ring)
    fib = f(along(0.022) + wave, 2.4, 6, 3)
    A.h += w * (2.6 * (hard - 0.5) + 0.55 * fib + 0.4 * n2)
    c = np.array([0.026, 0.0225, 0.0180], F) + (np.array([0.098, 0.089, 0.075], F) - np.array([0.026, 0.0225, 0.0180], F)) * np.clip(0.34 + 0.40 * hard + 0.20 * fib + 0.30 * n2 + 0.25 * n1, 0, 1)[:, None]
    A.lay(w * 1.0, c * (1 + 0.30 * n1 + 0.12 * n3)[:, None], 0.88)
    A.lay(w * sm(0.10, 0.55, n1 + 0.5 * n2) * 0.45, np.array([0.040, 0.031, 0.022], F) * (1 + 0.4 * fib)[:, None], 0.86)      # not all of it is bleached
    a, b, i = G.cells(along(0.30), 135.0, 781)                       # knots
    q = a * 135.0 / 17.0 * (1 + 0.25 * n2)
    eye = w * ((i % 1.0) > 0.76)
    A.h += eye * 2.6 * np.exp(-((q - 1.1) / 0.55) ** 2) - eye * 1.2 * sm(0.55, 0.2, q)
    A.lay(eye * sm(1.2, 0.85, q) * 0.8, np.array([0.020, 0.0145, 0.0100], F) * (1 + 0.5 * np.sin(q * 13.0))[:, None], 0.84)
    k = np.abs(f(along(0.010), 60.0, 7, 3))                          # cracks
    k = w * sm(0.030, 0.008, k) * sm(-0.10, 0.12, f(l * V3(1, 0.05, 0.05).astype(F), 430.0, 8, 2))
    A.h -= k * 8.0
    A.lay(k * 0.95, (0.0042, 0.0034, 0.0027), 0.95)
    A.lay(A.on("split") * 0.75, np.array([0.115, 0.088, 0.060], F) * (1 + 0.4 * fib)[:, None], 0.88)      # where it broke it is not grey
    if tide:
        z = p[:, 2] + 9.0 * f(p * V3(1, 1, 0.15).astype(F), 60, 9, 3) + 5.0 * n3
        s_ = A.on("post") * w
        band = 0.55 * sm(620, 480, z) + 0.8 * np.exp(-((z - 500) / 14.0) ** 2) + 0.7 * np.exp(-((z - 1350) / 11.0) ** 2) + 0.18 * sm(1350, 1000, z)
        A.lay(s_ * np.clip(band, 0, 0.9), np.array([0.038, 0.0245, 0.0145], F) * (1 + 0.3 * n2)[:, None], 0.88)
    A.lay(fe * 1.0, np.array([0.042, 0.024, 0.016], F) * (1 + 0.4 * n2 + 0.35 * n3)[:, None], 0.86, 0.15)
    A.lay(fe * sm(-0.15, 0.35, n1 + 0.7 * n2) * 0.9, np.array([0.105, 0.044, 0.018], F) * (1 + 0.45 * n2 + 0.3 * n3)[:, None], 0.94, 0.0)
    A.h += fe * (0.6 * n2 + 0.4 * n3 + 1.1 * sm(0.1, 0.5, n2))
    A.ao = np.where(w, 0.55 + 0.45 * A.ao, A.ao)                     # a board that is not quite flat shades itself in single triangles
    A.lay(sm(0.62, 0.22, A.ao) * 0.65, (0.010, 0.0085, 0.0070), 0.95, 0.0)
    A.lay(w * sm(0.15, 0.6, n1 + 0.6 * n2 + 0.5 * (0.6 - A.ao)) * (0.20 + 0.35 * np.clip(A.n[:, 2], 0, 1)), np.array(R.MUD, F) * 1.2 * (1 + 0.3 * n2)[:, None], 0.90, 0.0)      # dry silt of last winter
    A.ao = A.ao * np.where(w, 0.62, 0.85)


def nails(A, part, x, y, r=5.5):
    """Heads of nails in boards: at x from the middle along the board, y across it, and what ran out of them along the grain."""
    l = A.l
    w = A.on(part) * (np.abs(l[:, 2]) > 18)
    n = R.fbm(A.p, 14, 791, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            dx, dy = l[:, 0] - sx * x, l[:, 1] - sy * y
            d = np.hypot(dx, dy)
            A.lay(w * 0.75 * np.exp(-(dy / (7.0 + 3 * n)) ** 2) * np.exp(-np.abs(dx) / 55.0), np.array([0.045, 0.022, 0.011], F), 0.90)
            A.lay(w * sm(r + 1, r - 0.6, d), np.array([0.060, 0.028, 0.014], F) * (1 + 0.5 * n)[:, None], 0.90, 0.1)
            A.h += w * (1.2 * sm(r + 1, r - 1, d) - 1.6 * np.exp(-((d - r - 1.4) / 1.3) ** 2))


BEARERS = (-2.04, -3.24)                                             # the two beams that carry the gantry's boards
POSTS = (-5.68, -3.50, -1.32)


def gantry():
    m = G.Mesh()
    r = rng(820)
    x0, x1, y0, y1, top = GANTRY
    o, g = "SM_Under26_Gantry", "SM_Under26_GantryGone"
    boards = [R.squared("plank", (1385.0, 212.0 + 6 * k, 45.0), 40 + k, 16) for k in range(6)]
    front, back = R.squared("beam", (4740.0, 150.0, 180.0), 48, 46), R.squared("beam", (4700.0, 112.0, 170.0), 50, 46)      # two seeds apart: each lies in a place of its own
    brace, string = R.squared("beam", (780.0, 95.0, 92.0), 52, 9), [R.squared("beam", (3170.0, 52.0, 235.0), 53 + k, 32) for k in range(2)]
    tread = [R.squared("plank", (748.0, 206.0, 44.0), 56 + k, 9) for k in range(4)]
    seat, half = R.squared("plank", (1610.0, 282.0, 50.0), 61, 18), R.squared("beam", (2330.0, 150.0, 180.0), 62, 24)
    for q in boards + [front, back, brace] + string + tread + [seat, half]:
        m += q
    under = top - 0.045                                              # the boards lie on this
    lay(m, front, (x0 - 0.05, BEARERS[0], under - 0.09), (x1 + 0.05, BEARERS[0], under - 0.093), o)
    lay(m, back, (x0 - 0.05, BEARERS[1], under - 0.085), (x1 + 0.05, BEARERS[1], under - 0.085), o, 180)
    for k, x in enumerate(POSTS):
        post(m, x, BEARERS[0] + 0.004, -0.10, under - 0.172, 158.0, o, 30 + k)
        for s_ in (-1, 1):
            if (k, s_) not in ((0, -1), (2, 1)):
                lay(m, brace, (x + s_ * 0.05, BEARERS[0], under - 0.70), (x + s_ * 0.56, BEARERS[0], under - 0.17), o, 180 * k)
        for z in (under - 0.05, under - 0.13):
            bolt(m, x + 0.03 * (z > under - 0.1) - 0.015, BEARERS[0] + 0.082, z, o)
        for q in (o, g):
            bracket(m, x + 0.12, -HY - 0.004, under - 0.172, q, 0.30)
    x, k = x0 + 0.004, 0
    while x < x1 - 0.05:
        b = int(r.integers(0, 6))
        wide = 0.212 + 0.006 * b
        g_ = r.uniform(0.005, 0.013)
        wide_ = min(wide, x1 - x + 0.02)
        lay(m, boards[b], (x + 0.5 * wide_, y0 - 0.010 + r.normal(0, 0.006), top - 0.0225 + r.normal(0, 0.0018)), (x + 0.5 * wide_, y1 + 0.012 + r.normal(0, 0.012), top - 0.0225 + r.normal(0, 0.0018)), o, 180 * int(r.integers(0, 2)) + r.normal(0, 0.5))
        x += wide + g_
        k += 1
    a, b, c, d, n = STAIR
    slope_ = np.array([b - a, 0, -top])
    e = slope_ / np.linalg.norm(slope_)
    for k, y in enumerate((c + 0.028, d - 0.028)):
        mid = np.array([0.5 * (a + b), y, 0.5 * top - 0.035])
        lay(m, string[k], mid - e * 1.525, mid + e * 1.625, o)
    for i in range(1, n):
        x = b - (b - a) * (i - 0.5) / n
        lay(m, tread[i % 4], (x + r.normal(0, 0.002), c + 0.026, top * i / n - 0.022 + r.normal(0, 0.002)), (x + r.normal(0, 0.002), d - 0.026, top * i / n - 0.022 + r.normal(0, 0.002)), o, 180 * (i % 2))
    lay(m, seat, (-5.705, -3.12, top + 0.440), (-4.095, -3.125, top + 0.438), o)
    for k, x in enumerate((-5.48, -4.32)):
        q = R.squared("post", (40.0, 250.0, 420.0), 64 + k, 2)
        for i in q.isl:
            m.isl.append(dict(i, P=i["P"] - q.seat + R.low(x, -3.12, top + 0.205), obj=o))
    for k, x in enumerate((-5.70, -2.65)):                           # of the handrail two stumps are left
        post(m, x, -1.985, top - 0.16, top + (0.17, 0.26)[k], 78.0, o, 70 + k, broken=55.0)
    # after the flood
    post(m, POSTS[0], BEARERS[0], -0.10, 1.36, 158.0, g, 74, broken=130.0)
    post(m, POSTS[1], BEARERS[0], -0.10, under - 0.03, 158.0, g, 75)
    a = np.array([POSTS[1] - 0.10, BEARERS[0] + 0.156, 2.23])
    e = unit(np.array([0.52, 0.09, -0.84]))
    lay(m, half, a, a + e * 2.33, g, 8)
    q = R.low(*(a + e * 2.31))
    R.splinters(m, q, R.turned(R.low(*a), q), 76, 77, g, k=16, long=(60, 240))
    for z in (2.10, 2.02):
        bolt(m, POSTS[1] - 0.02, BEARERS[0] + 0.236, z, g)

    def paint(A):
        grey(A, True)
        nails(A, "plank", 600, 62)
    d = bake(m, paint, "Gantry")
    for q in (o, g):
        H.write(q, [d[q]])


def staves(m, obj):
    """A barrel, closed at both ends, its middle at the origin."""
    h, n = 402.0, 72
    z = np.concatenate([[-h, -h + 3], np.linspace(-h + 12, h - 12, 17), [h - 3, h]])
    bulge = lambda z: 226.0 + 50.0 * (1 - (z / h) ** 2)      # noqa: E731
    out = np.stack([bulge(z) - np.array([2.5] + [0.0] * (len(z) - 2) + [2.5]), z], 1)
    m.lathe("stave", out, n=n, obj=obj, smooth=40)
    for s_ in (-1, 1):
        rim = [(bulge(h) - 2.5, s_ * h), (bulge(h) - 19.0, s_ * h), (bulge(h) - 22.0, s_ * (h - 32.0))]
        m.lathe("head", rim if s_ > 0 else rim[::-1], n=n, obj=obj, smooth=30)
        face = [(bulge(h) - 20.0, s_ * (h - 31.0)), (110.0, s_ * (h - 30.0)), (0.5, s_ * (h - 30.0))]
        m.lathe("head", face if s_ > 0 else face[::-1], n=n, obj=obj, smooth=30)
        for z0, wide in ((h - 34.0, 40.0), (h - 122.0, 36.0), (h - 260.0, 36.0)):
            a, b = z0 - wide / 2, z0 + wide / 2
            q = [(bulge(v) + e, v) for v, e in ((a, 0.0), (a, 3.0), (z0, 3.4), (b, 3.0), (b, 0.0))]
            q = [(r_, s_ * v) for r_, v in q]
            m.lathe("hoop", q if s_ > 0 else q[::-1], n=n, obj=obj, smooth=30)


def drift_wood():
    """What the water carries, and the few things of timber and iron in the pump house itself."""
    m = G.Mesh()
    r = rng(840)
    staves(m, "SM_Under26_Barrel")
    o = "SM_Under26_Wood_A"
    m += (lib := R.squared("plank", (2040.0, 222.0, 56.0), 80, 26))
    lay(m, lib, (-1.10, 0, 0), (0.94, 0, 0.004), o)
    R.splinters(m, R.low(0.90, 0.01, 0.004), R.turned((0, 0, 0), (1, 0, 0)), 62, 81, o, k=22, long=(60, 260))
    o = "SM_Under26_Wood_B"
    m += (lib := R.squared("beam", (1640.0, 164.0, 142.0), 82, 20))
    lay(m, lib, (-0.90, 0, 0), (0.74, 0, 0), o)
    R.splinters(m, R.low(0.71, 0, 0), R.turned((0, 0, 0), (1, 0, 0)), 66, 83, o, k=20, long=(50, 230))
    m.box("strap", (-640, 0, 0), (58, 172, 150), r=2.5, seg=1, n=(1, 6, 6), obj=o, smooth=40)
    bolt(m, -0.40, 0.083, 0.01, o)
    o = "SM_Under26_Wood_C"
    m += (lib := R.round_wood("leg", 1400.0, 74.0, 84, taper=0.10))
    lay(m, lib, (-0.70, 0, 0), (0.70, 0.0, 0.0), o)
    # the loft: a bench of one plank, what is left of the handrail, the lamp's hook
    o = "house"
    x0, x1, y0, y1, z = BENCH
    m += (lib := R.squared("plank", (1700.0, 262.0, 50.0), 85, 20))
    lay(m, lib, (x0, 0.5 * (y0 + y1), z - 0.026), (x1, 0.5 * (y0 + y1) + 0.004, z - 0.024), o)
    for k, x in enumerate((x0 + 0.24, x1 - 0.27)):
        q = R.squared("post", (44.0, 236.0, 392.0), 86 + k, 2)
        for i in q.isl:
            m.isl.append(dict(i, P=i["P"] - q.seat + R.low(x, 0.5 * (y0 + y1), LOFT[3] + 0.185), obj=o))
    for k, (x, h) in enumerate(((0.62, 0.14), (1.96, 0.42), (3.42, 0.09), (4.72, 0.23))):
        post(m, x, HY + 0.075, LOFT[3] - 0.10, LOFT[3] + h, 82.0, o, 88 + k, broken=60.0)
    c = np.array([3400.0, -4000.0, 5850.0])
    a = np.linspace(-0.5 * math.pi, 1.15 * math.pi, 15)              # an eye bolt out of the roof, bent open
    path = np.concatenate([[c + [0, 0, 190], c + [0, 0, 120], c + [2, 0, 70]], c + np.stack([34 * np.cos(a[::-1]), 0 * a, 34 * np.sin(a[::-1])], 1)])
    m.tube("rod", path, 7.5, n=10, obj=o, smooth=60)
    m.lathe("strap", [(8, 0), (34, 0), (36, 3), (36, 8), (8, 9)], n=14, at=c + [0, 0, 128], obj=o, smooth=40)
    for k, (wall, a, h) in enumerate(PINS):                          # square iron, driven in, hammered flat at the end
        out = dict(N=(0, -1), S=(0, 1), W=(1, 0), E=(-1, 0))[wall]
        x, y = (a, HY if wall == "N" else -HY) if wall in "NS" else (-HX if wall == "W" else HX, a)
        x, y = x + r.normal(0, 0.002), y
        lamp = (wall, a, h) in LAMPS
        L = 0.145 if lamp else r.uniform(0.07, 0.12)
        p0, p1 = np.array([x - 0.10 * out[0], y - 0.10 * out[1], h]), np.array([x + L * out[0], y + L * out[1], h + r.uniform(-0.012, 0.006)])
        P = np.stack([p0 + (p1 - p0) * t for t in np.linspace(0, 1, 6)])
        if lamp:                                                     # turned up at the end: a lamp hung there
            e = np.array([out[0], out[1], 0.0])
            P = np.concatenate([P[:-1], [p1 + e * 0.012 + [0, 0, 0.008], p1 + e * 0.018 + [0, 0, 0.030], p1 + e * 0.014 + [0, 0, 0.052]]])
        m.tube("rod", P * [1000.0, -1000.0, 1000.0], np.linspace(9.5, 7.5, len(P)), n=6, obj=o, smooth=35)

    def paint(A):
        grey(A)
        p = A.p
        st = A.on("stave", "head")
        l = A.l
        q = l[:, 0] / TAU * 18
        gap = np.abs(q - np.round(q)) * TAU / 18 * l[:, 1]            # joints between the staves; the heads are of boards
        gap = np.where(A.on("head"), np.abs(p[:, 0] / 92.0 - np.round(p[:, 0] / 92.0)) * 92.0, gap)
        A.h -= st * 3.0 * sm(3.2, 0.6, gap)
        A.lay(st * sm(2.6, 0.8, gap) * 0.8, (0.006, 0.005, 0.004), 0.95)
        A.c *= (1 + st * 0.30 * (np.sin(np.floor(np.where(A.on("head"), p[:, 0] / 92.0 + 0.5, q)) * 12.9898) * 43758.5453 % 1.0 - 0.5))[:, None]
    d = bake(m, paint, "Drift")
    np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_house.npz"), V=d["house"]["V"], T=d["house"]["T"], N=d["house"]["N"], uv=d["house"]["uv"][0], mat="Drift")
    for q in ("Barrel", "Wood_A", "Wood_B", "Wood_C"):
        H.write("SM_Under26_" + q, [d["SM_Under26_" + q]])


RINGS = [(3.02, 0.0), (4.45, 0.012), (5.90, -0.010), (7.30, 0.006)]      # frames of the shaft's lining: how high, how far out of place


def pit():
    """Timber sets for the level and the headings, the lining of the shaft with what is left of its ladders, the timbers in the plug and the ones that the flood left leaning."""
    m = G.Mesh()
    r = rng(860)
    legs = [R.round_wood("leg", 2240.0, 78 + 4 * i, 101 + i, taper=0.08) for i in range(4)]
    caps = [R.squared("cap", (2060.0, 172.0, 152.0), 111 + i) for i in range(2)]
    wedge = R.squared("beam", (240.0, 95.0, 46.0), 115, 6)
    lag = [R.squared("plank", (1840.0, 150.0 + 14 * i, 40.0), 120 + i, 9) for i in range(3)]
    side = [R.squared("beam", (2440.0, 168.0, 160.0), 124 + i, 22) for i in range(2)]
    short = R.squared("beam", (2080.0, 164.0, 158.0), 127, 20)
    lining = [R.squared("plank", (1420.0, 232.0 + 8 * i, 42.0), 130 + i, 6) for i in range(6)]
    stile, rung = R.squared("beam", (3300.0, 92.0, 58.0), 137, 24), R.round_wood("prop", 470.0, 19.0, 138, taper=0.02, n=8, seg=6)
    crook = [R.round_wood("leg", 1550.0, 74.0, 141, taper=0.12), R.squared("beam", (1300.0, 150.0, 140.0), 142, 14), R.squared("plank", (1450.0, 190.0, 45.0), 143, 14)]
    for q in legs + caps + [wedge] + lag + side + [short] + lining + [stile, rung] + crook:
        m += q

    def pit_set(x, floor_, y, half, o, n, lean=0.0, cap=True):
        """Two legs and a cap across the way at x; its lower side is 1.98 m over the floor or more."""
        under = floor_ + 1.985
        a, b = legs[n % 4], legs[(n + 1 + n // 3) % 4]
        for s_, q in ((-1, a), (1, b)):
            y0, y1 = y + s_ * (half - 0.115) + r.normal(0, 0.008), y + s_ * (half - 0.165) + r.normal(0, 0.006)
            lay(m, q, (x + r.normal(0, 0.015) + lean, y0, under - 2.236), (x + r.normal(0, 0.01), y1, under + 0.004), o, 80 * n + 40 * s_)
        if cap:
            d = r.normal(0, 0.006)
            lay(m, caps[n % 2], (x, y - half - 0.02, under + 0.076 + d), (x, y + half + 0.02, under + 0.076 - d), o, 180 * (n % 2))
            for s_ in (-1, 1):
                if r.random() < 0.7:
                    lay(m, wedge, (x - 0.06, y + s_ * (half - 0.16), under + 0.172), (x + 0.17, y + s_ * (half - 0.10), under + 0.166), o, 6)
    o = "level"
    for n, x in enumerate(SETS):
        pit_set(x, float(level_floor(x)), LEVEL[1], LEVEL[2], o, n)
    for k in range(3):                                               # boards behind the legs, where the rock did not hold
        x = SETS[5] + 0.02 * k
        z = float(level_floor(x)) + 0.62 + 0.36 * k
        lay(m, lag[k], (SETS[5] + 0.03, LEVEL[1] + LEVEL[2] - 0.025 - 0.03 * k, z), (SETS[4] - 0.02, LEVEL[1] + LEVEL[2] - 0.03 - 0.03 * k, z + 0.012), o, 90)
    for k in range(3):
        x = SETS[8] + 0.02 * k
        z = float(level_floor(x)) + 0.70 + 0.40 * k
        lay(m, lag[(k + 1) % 3], (SETS[8] + 0.02, LEVEL[1] - LEVEL[2] + 0.03 + 0.028 * k, z), (SETS[7] - 0.03, LEVEL[1] - LEVEL[2] + 0.028 + 0.028 * k, z - 0.014), o, 90)
    # the shaft: frames of squared timber, and behind them upright boards; under the first frame the rock stands bare
    x0, x1, y0, y1 = WINZE[:4]
    for k, (z, off) in enumerate(RINGS):
        for s_, y in ((-1, y0 + 0.095), (1, y1 - 0.095)):
            lay(m, side[k % 2], (x0 - 0.02, y + off, z), (x1 + 0.02, y + off, z + 0.004 * s_), o, 90 * k)
        for s_, x in ((-1, x0 + 0.095), (1, x1 - 0.095)):
            lay(m, short, (x + off, y0 - 0.02, z + 0.004), (x + off, y1 + 0.02, z), o, 90 * k + 90 * (s_ > 0))
    for k in range(3):
        za, zb = RINGS[k][0], RINGS[k][0] + 1.42
        for wall in range(4):
            a, b = ((x0, x1), (x0, x1), (y0, y1), (y0, y1))[wall]
            t = a + 0.03
            while t < b - 0.10:
                j = int(r.integers(0, 6))
                w = 0.232 + 0.008 * j
                if r.random() > 0.10:                                # one here and there has gone
                    u = t + 0.5 * w
                    d = 0.012 + r.uniform(0, 0.010)
                    p = ((u, y0 + d), (u, y1 - d), (x0 + d, u), (x1 - d, u))[wall]
                    e = r.normal(0, 0.010, 2)
                    p0, p1 = np.array([p[0], p[1], za + r.uniform(-0.05, 0.02)]), np.array([p[0] + (e[0] if wall < 2 else 0), p[1] + (e[0] if wall > 1 else 0), zb + r.uniform(-0.03, 0.05)])
                    a_, b_ = R.low(*p0), R.low(*p1)
                    x_ = unit(b_ - a_)
                    out = np.array([[0, -1, 0], [0, 1, 0], [1, 0, 0], [-1, 0, 0]], float)[wall] * [1, 1, 1]      # Blender's frame: the board's face looks into the shaft
                    y_ = unit(np.cross(out, x_))
                    m.copies(lining[j], np.stack([x_, y_, np.cross(x_, y_)], 1), 0.5 * (a_ + b_), obj=o)
                t += w + r.uniform(0.004, 0.014)
    # of the ladders one hangs in the shaft from the second frame, two rungs are left in it
    for k, y in enumerate((0.26, 0.68)):
        lay(m, stile, (x0 + 0.235 + 0.05 * k, y, 3.35 + 0.32 * k), (x0 + 0.215, y - 0.02, 6.62 + 0.32 * k), o, 90)
    for z in (4.42, 5.06, 5.97):
        lay(m, rung, (x0 + 0.232, 0.24, z), (x0 + 0.240, 0.70, z + 0.012), o)
    # the headings: a set over the joint; then what the plug holds, and what the water left of it
    pit_set(EAST + 0.03, float(head_floor(EAST + 0.03)), HEAD[1], HEAD[2], "shut", 2)
    for a, b, k, roll in (((6.98, 0.95, 0.10), (7.55, -0.42, 1.18), 0, 20), ((7.02, -0.35, 0.55), (7.62, 1.02, 1.62), 1, 35), ((6.92, 0.10, 0.28), (7.75, 0.95, 0.72), 2, 60), ((7.18, 0.42, 1.22), (8.10, -0.30, 1.90), 2, 10)):
        lay(m, crook[k], a, b, "shut", roll)
    pit_set(EAST + 0.03, float(head_floor(EAST + 0.03)), HEAD[1], HEAD[2], "open", 2)
    f = lambda x: float(head_floor(x))      # noqa: E731
    lay(m, legs[1], (8.62, -0.40, f(8.6) - 0.20), (8.95, -0.16, f(8.9) + 1.98), "open", 50)      # two sets stand yet, but neither upright
    lay(m, legs[2], (8.72, 1.18, f(8.7) - 0.22), (8.92, 1.10, f(8.9) + 2.00), "open", 130)
    lay(m, caps[1], (8.99, -0.62, f(8.9) + 2.035), (8.88, 1.40, f(8.9) + 2.075), "open", 4)
    lay(m, legs[3], (10.62, -0.42, f(10.6) - 0.20), (10.45, -0.30, f(10.5) + 1.95), "open", 220)
    lay(m, legs[0], (10.30, 1.24, f(10.3) + 0.07), (12.52, 1.02, f(12.5) + 0.10), "open", 20)      # this one lies along the wall, the way beside it is free
    lay(m, caps[0], (10.50, -0.44, f(10.5) + 2.03), (11.82, -0.30, f(11.8) + 0.36), "open", 12)      # its cap hangs down the other wall by one end
    lay(m, crook[2], (11.9, -0.34, f(11.9) + 0.05), (13.3, -0.16, f(13.3) + 0.12), "open", 8)

    def paint(A):
        D.pitch_pine(A)
    d = bake(m, paint, "Pit")
    for q in ("level", "shut", "open"):
        np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_%s.npz" % q), V=d[q]["V"], T=d[q]["T"], N=d[q]["N"], uv=d[q]["uv"][0], mat="Pit")
        print("   %s: %d triangles of timber" % (q, len(d[q]["T"])))


def rails():
    """The level's rails, narrow gauge, on sleepers in the mud; they end a little inside the pump house."""
    m = G.Mesh()
    r = rng(880)
    o = "rails"
    a, b = -6.92, -26.1
    z = lambda x: float(level_floor(x)) + 0.030      # noqa: E731
    for k, s_ in enumerate((-1, 1)):
        y = LEVEL[1] + s_ * 0.255
        joints = np.linspace(a, b, 5)
        for i in range(4):
            q0, q1 = joints[i], joints[i + 1]
            drop = 0.012 * r.normal()
            R.rail(m, R.low(q0 - 0.004, y + 0.006 * r.normal(), z(q0) + drop), R.low(q1 + 0.004, y + 0.006 * r.normal(), z(q1) - drop), o, n=34, wob=5.0, seed=10 * k + i)
            if i:
                for e in (-1, 1):
                    m.box("strap", R.low(q0, y + e * 0.017, z(q0) + 0.030), (330, 9, 26), r=2, seg=1, n=(4, 1, 1), obj=o, smooth=40)
    sleep = [R.squared("sleeper", (880.0 + 40 * i, 150.0 + 8 * i, 92.0), 150 + i, 12) for i in range(3)]
    spike = G.Mesh()
    spike.seat = V3(60000, 0, 0)
    spike.box("bolt", spike.seat + V3(0, 0, 0), (26, 20, 16), r=4, seg=1, obj="_lib", smooth=40)
    for q in sleep + [spike]:
        m += q
    x = a - 0.35
    while x > b + 0.2:
        k = int(r.integers(0, 3))
        d = r.normal(0, 0.03)
        lay(m, sleep[k], (x - d, LEVEL[1] - 0.45, z(x) - 0.043 + r.normal(-0.006, 0.006)), (x + d, LEVEL[1] + 0.45, z(x) - 0.043 + r.normal(-0.006, 0.006)), o, 180 * int(r.integers(0, 2)))
        for s_ in (-1, 1):
            for e in (-1, 1):
                if r.random() < 0.85:
                    m.copies(spike, rot((0, 0, 1), r.uniform(-20, 20)), R.low(x + 0.02 * e, LEVEL[1] + s_ * 0.255 + e * 0.037, z(x) + 0.009), obj=o)
        x -= 0.78 + r.normal(0, 0.03)

    def paint(A):
        R.wood(A, 0.9, 0.9)
        n1 = R.fbm(A.p, 330, 891, 3)
        top = A.on("rail") * sm(0.80, 0.95, A.n[:, 2])
        A.lay(top * sm(-0.2, 0.3, n1) * 0.30, np.array([0.050, 0.032, 0.022], F), 0.66, 0.2)
    d = bake(m, paint, "Rails", 2048, 2048)[o]
    np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_rails.npz"), V=d["V"], T=d["T"], N=d["N"], uv=d["uv"][0], mat="Rails")
    print("   rails: %d triangles" % len(d["T"]))


if __name__ == "__main__":
    import time
    H.OUT = OUT
    os.makedirs(OUT, exist_ok=True)
    todo = dict(Walk=walk, Lime=lime, Rock=rock, Gantry=gantry, Drift=drift_wood, Pit=pit, Rails=rails)
    for k in sys.argv[1:]:
        t0 = time.time()
        todo[k]()
        print(k, "done in %.0f s" % (time.time() - t0), flush=True)
