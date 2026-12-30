"""THE DROP - mission 3.1 "The Back Door": the crypt of St. Brendan's as a building: walls, vaults, floor, stair, pillars, and the stone ring round the mouth of the shaft.
python3 blender/crypt31/td_crypt31_build.py [Shell Vault Floor Pillars Pillar_Cracked Ring Plate_A Tomb ...]          writes export/crypt31/SM_Crypt31_*.fbx, each with its _Walk shape

Metres in the mission's own frame, which is Unreal's: x to the east, y to the south, z up, the middle of the shaft's mouth on the floor at the origin (unreal/Setup/SPEC_M31_TheBackDoor.md).
Surfaces repeat every 2.4 m (td_crypt31_tiles.py). What is special about a place stands in the colours of the points: red how far the upper layer (whitewash, dirt) has gone, green how damp it is,
blue how sooty, alpha how open.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "crypt31")))
os.environ["TD_KIT_PREFIX"] = "Crypt31"
for d in ("below22", "under23"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402
from scipy.spatial import Delaunay  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import F, G, fbm, rot, sm, unit  # noqa: E402
from td_crypt31_tiles import stone_height  # noqa: E402

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
TILE = 2.4
X, Y = (-9.0, -5.4, -1.8, 1.8, 5.4), (-5.2, -1.8, 1.8, 5.2)          # the lines of pillars and walls
HALF, SPRING, RISE = 0.31, 1.70, (1.20, 1.35, 1.20)                  # half a pillar; where the vaults begin; how high they go in the north aisle, the nave, the south aisle
DOOR = (2.75, 4.05)                                                  # the stair's opening in the west wall
SLITS = (-3.6, 0.0)
STEPS, RUN, UP, FIRST = 14, 0.28, 0.19, -9.34


# ------------------------------------------------------------------ parts and files
def nz(P, cell, seed, oct_=4, gain=0.5):
    P = np.asarray(P)
    return fbm((P.reshape(-1, 3) * 1000).astype(F), cell * 1000, seed, oct_, gain).reshape(P.shape[:-1]).astype(float)


def corner(V, T, smooth):
    P = V[T]
    f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    acc = np.zeros_like(V)
    for k in range(3):
        np.add.at(acc, T[:, k], f)
    n, fn = unit(acc)[T], unit(f)[:, None]
    return np.where((n * fn).sum(2, keepdims=True) > math.cos(math.radians(smooth)), n, fn)


def part(V, T, uv, col, mat, smooth=45.0):
    """V: points (n, 3) in metres; T: triangles that look into the room by the rule of the right hand; uv: tiles, by point or by corner; col: by point."""
    V, T, uv = np.asarray(V, float), np.asarray(T, int), np.asarray(uv, float)
    uv = uv[T] if uv.ndim == 2 else uv
    P = V[T]
    ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-9
    T, uv = T[ok], uv[ok]
    V = V * [1000.0, -1000.0, 1000.0]                                # the script's frame is right-handed
    T, uv = T[:, ::-1], uv[:, ::-1]
    return dict(V=V, T=T, N=corner(V, T, smooth), uv=uv, col=np.clip(col, 0, 1), mat=mat)


def lattice(nu, nv, keep=None, turn=None):
    """The triangles of a grid. turn: quads cut along their other diagonal."""
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a, b, c, d = (i * nv + j).ravel(), ((i + 1) * nv + j).ravel(), ((i + 1) * nv + j + 1).ravel(), (i * nv + j + 1).ravel()
    t = np.zeros(len(a), bool) if turn is None else np.asarray(turn).ravel()
    k = np.ones(len(a), bool) if keep is None else np.asarray(keep).ravel()
    one = np.where(t[:, None], np.stack([a, b, d], 1), np.stack([a, b, c], 1))[k]
    two = np.where(t[:, None], np.stack([b, c, d], 1), np.stack([a, c, d], 1))[k]
    return np.concatenate([one, two])


def facing(V, T, to):
    """Turns all triangles of a sheet if they look away from the point `to` (or along minus the direction, if it is given as ("dir", d))."""
    P = V[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    d = np.asarray(to[1], float) if isinstance(to[0], str) else np.asarray(to, float) - P.mean(1)
    return T if (n * d).sum() > 0 else T[:, ::-1]


def normals(P, to):
    n = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    d = np.broadcast_to(np.asarray(to[1], float), P.shape) if isinstance(to[0], str) else np.asarray(to, float) - P
    return n * np.where((n * d).sum() > 0, 1.0, -1.0)


def sheet(P, uv, col, mat, to, smooth=45.0, keep=None, turn=None):
    V = P.reshape(-1, 3)
    T = facing(V, lattice(*P.shape[:2], keep, turn), to)
    return part(V, T, uv.reshape(-1, 2), col.reshape(-1, 4), mat, smooth)


def write(name, parts):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = np.cumsum([0] + [len(p["V"]) for p in parts])
    V, T = np.concatenate([p["V"] for p in parts]) * 0.001, np.concatenate([p["T"] + k for p, k in zip(parts, o)]).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate([p["uv"].reshape(-1, 2) for p in parts]).astype(F).ravel())
    if any("sky" in p for p in parts):                               # a second set, for whoever has something to say in it (blender/cabin33)
        me.uv_layers.new(name="Sky").data.foreach_set("uv", np.concatenate([p.get("sky", np.zeros((len(p["V"]), 2)))[p["T"]].reshape(-1, 2) for p in parts]).astype(F).ravel())
    me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", np.concatenate([p["col"][p["T"]].reshape(-1, 4) for p in parts]).astype(F).ravel())
    mats = list(dict.fromkeys(p["mat"] for p in parts))
    for m in mats:
        me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", np.concatenate([np.full(len(p["T"]), mats.index(p["mat"])) for p in parts]).astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(np.concatenate([p["N"].reshape(-1, 3) for p in parts]).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    f = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR", path_mode="STRIP")
    lo, hi = V.min(0), V.max(0)
    print("%s: %d triangles, %s, x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f m, %.1f MB" % (name, len(T), mats, lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2], os.path.getsize(f) / 1e6), flush=True)


# ------------------------------------------------------------------ what time has done to it
def colours(P, gone=0.36, foot=1.0, arris=0.0, ao=1.0):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    n1, n2 = nz(P, 1.5, 71), nz(P, 0.42, 72)
    low = sm(1.05 + 0.75 * n1, 0.10, z)                              # damp rises out of the ground
    leak = sm(0.24, 0.50, nz(P * [1, 1, 0.22], 0.85, 73, 3)) * sm(6.5, 2.5, np.hypot(x + 7.5, y - 4.0) * 0.8)                         # and has come down by the stair
    damp = np.clip(foot * low * (0.85 + 0.6 * n2) + 0.6 * leak, 0, 1)
    r = np.hypot(x, y)
    soot = sm(6.2, 0.4, r + 0.9 * n1) * sm(1.45, 2.85, z + 0.35 * n1) * (0.55 + 0.45 * sm(3.4, 0.8, r))                               # it was a chimney for thirty years
    soot = np.clip(1.15 * soot + 0.22 * sm(2.8, 1.0, r) + 0.10 * n2, 0, 1)
    off = np.clip(gone + 0.52 * n1 + 0.30 * n2 + 0.26 * low * sm(0.02, 0.30, z) + 0.30 * leak + arris, 0, 1)
    return np.stack([off, damp, soot, np.broadcast_to(np.clip(ao * (0.60 + 0.40 * sm(0.0, 0.22, z)), 0, 1), x.shape)], -1)


# ------------------------------------------------------------------ vaults
def bay(i, j):
    """One groined bay: two barrels that go through each other. Its sheet reaches to the middle of the lines on all four sides."""
    xc, yc = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
    a, b, h = (X[i + 1] - X[i]) / 2 - HALF, (Y[j + 1] - Y[j]) / 2 - HALF, RISE[j]
    flue = i == 2 and j == 1                                         # over the shaft: where the bad air went up into the tower
    q = np.linspace(-PI / 2, PI / 2, 185 if flue else 97)

    def side(half):
        s = np.concatenate([[-half - HALF, -half - HALF / 2], half * np.sin(q), [half + HALF / 2, half + HALF]])
        up = np.concatenate([[0, 0], h * np.cos(q), [0, 0]])
        return s, up, np.concatenate([[0], np.cumsum(np.hypot(np.diff(s), np.diff(up)))])
    (xs, hx, lx), (ys, hy, ly) = side(a), side(b)
    P = np.stack([np.broadcast_to((xc + xs)[:, None], (len(xs), len(ys))), np.broadcast_to((yc + ys)[None], (len(xs), len(ys))), SPRING + np.maximum(hx[:, None], hy[None])], -1)
    N = normals(P, (xc, yc, SPRING))
    d = 0.015 * nz(P, 0.75, 80, 3) + 0.006 * nz(P, 0.24, 81, 3)
    col = colours(P, 0.30, 0.0)
    r = np.hypot(P[..., 0], P[..., 1])
    if flue:
        d = d - 0.10 * sm(0.65, 0.57, r) + 0.022 * sm(0.62, 0.68, r) * sm(0.92, 0.85, r) - 0.012 * np.exp(-((np.mod(np.arctan2(P[..., 1], P[..., 0]) / TAU * 14, 1) - 0.5) / 0.035) ** 2) * sm(0.63, 0.66, r) * sm(0.90, 0.87, r)
        col[..., 2] = np.maximum(col[..., 2], sm(0.66, 0.58, r))
        col[..., 0] = np.maximum(col[..., 0], 0.9 * sm(0.58, 0.68, r) * sm(0.96, 0.85, r))
    P = P + N * d[..., None]
    mx, my = (hx[1:] + hx[:-1]) / 2, (hy[1:] + hy[:-1]) / 2
    one = mx[:, None] > my[None]                                     # which of the two barrels the place belongs to
    turn = ((xs[1:] + xs[:-1])[:, None] * (ys[1:] + ys[:-1])[None]) > 0
    U1 = np.stack([np.broadcast_to(P[..., 1], P.shape[:2]), np.broadcast_to(lx[:, None], P.shape[:2])], -1) / TILE
    U2 = np.stack([np.broadcast_to(P[..., 0], P.shape[:2]), np.broadcast_to(ly[None], P.shape[:2])], -1) / TILE + [0.37, 0.21]
    at = (xc, yc, SPRING)
    full = facing(P.reshape(-1, 3), lattice(*P.shape[:2]), at) is not None
    return [sheet(P, U, col, "Wall", at, 38.0, k & full, ~turn) for U, k in ((U1, one), (U2, ~one))]


def rib(along_x, line, lo, hi, h):
    """An arch of cut stone under the seam of two bays. along_x: it spans from one x to another, at the y called line."""
    c, b = (lo + hi) / 2, (hi - lo) / 2 - HALF
    q = np.linspace(-PI / 2, PI / 2, 600)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(b * np.sin(q)), np.diff(h * np.cos(q))))])
    n = int(round(s[-1] / 0.29))
    step = s[-1] / n
    r = rng(int(abs(line * 100) + abs(lo * 10) + along_x * 7))
    one = np.array([0.0, 0.004, 0.011, 0.028, 0.075, 0.13, step - 0.13, step - 0.075, step - 0.028, step - 0.011, step - 0.004])
    rows = np.concatenate([k * step + one for k in range(n)] + [[s[-1]]])
    stone = np.minimum((rows / step + 1e-6).astype(int), n - 1)
    away = np.minimum(rows - stone * step, (stone + 1) * step - rows)
    e = np.interp(rows, s, q)
    M = np.stack([c + b * np.sin(e), SPRING + h * np.cos(e)], 1)
    I = -unit(np.stack([np.sin(e) / b, np.cos(e) / h], 1))
    M, I = np.concatenate([[M[0] - [0, 0.05]], M, [M[-1] - [0, 0.05]]]), np.concatenate([[I[0]], I, [I[-1]]])                         # a little stilted: its feet stand in the caps
    rows, away, stone = np.concatenate([[-0.05], rows, [rows[-1] + 0.05]]), np.concatenate([[1], away, [1]]), np.concatenate([[0], stone, [n - 1]])
    w, p, ch = 0.20, 0.062, 0.024
    prof = np.array([(-w, -0.26), (-w, -0.10), (-w, 0.0), (-w, p - ch), (-w + ch * 0.3, p - ch * 0.3), (-w + ch, p), (-0.11, p), (-0.04, p), (0.04, p), (0.11, p), (w - ch, p), (w - ch * 0.3, p - ch * 0.3), (w, p - ch), (w, 0.0), (w, -0.10), (w, -0.26)])
    edge = np.array([0, 0, 0.2, 1, 1, 0.7, 0, 0, 0, 0, 0.7, 1, 1, 0.2, 0, 0])
    sunk = 0.011 * sm(0.012, 0.0, away)[:, None]
    A_ = prof[None, :, 0] * (1 - sunk * 3)
    B_ = prof[None, :, 1] - sunk * (prof[None, :, 1] > -0.05) + r.normal(0, 0.0022, n)[stone][:, None]
    mid = np.stack([M[:, 0], M[:, 1]], 1)[:, None] + I[:, None] * B_[..., None]
    P = np.stack([mid[..., 0], line + A_, mid[..., 1]] if along_x else [line + A_, mid[..., 0], mid[..., 1]], -1)
    bite = 0.020 * sm(0.12, 0.45, nz(P, 0.13, 83, 3)) * edge[None]
    P = P - bite[..., None] * unit(np.stack([0 * mid[..., 0], np.broadcast_to(np.sign(prof[None, :, 0]), mid.shape[:2]), 0 * mid[..., 0]] if along_x else [np.broadcast_to(np.sign(prof[None, :, 0]), mid.shape[:2]), 0 * mid[..., 0], 0 * mid[..., 0]], -1) * 0.7
                                      + (np.stack([I[:, 0], 0 * I[:, 0], I[:, 1]], 1) if along_x else np.stack([0 * I[:, 0], I[:, 0], I[:, 1]], 1))[:, None])
    col = colours(P, 0.34, 0.0, (0.30 * edge[None] + 0.22 * sm(0.03, 0.0, away)[:, None]) * np.clip(0.35 + 2.4 * nz(P, 0.33, 82, 4), 0, 1.3))
    v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    uv = np.stack([np.broadcast_to(rows[:, None], P.shape[:2]), np.broadcast_to(v[None] + line * 0.31, P.shape[:2])], -1) / TILE
    at = (c, line, SPRING - 0.5) if along_x else (line, c, SPRING - 0.5)
    return sheet(P, uv, col, "Pier", at, 34.0)


def vault():
    out = [p for i in range(4) for j in range(3) for p in bay(i, j)]
    for j in range(3):                                               # across the nave and the aisles, at every line of pillars
        out += [rib(False, x, Y[j], Y[j + 1], RISE[j]) for x in X]
    for i in range(4):                                               # and from pillar to pillar along it
        out += [rib(True, y, X[i], X[i + 1], 1.20) for y in Y]
    for i in range(4):                                               # the nave is higher than the arches at its sides: what stands between them
        for y, s in ((-1.8 + HALF, 1), (1.8 - HALF, -1)):
            xc, a = (X[i] + X[i + 1]) / 2, 1.8 - HALF
            q = np.linspace(-PI / 2, PI / 2, 97)
            P = np.stack([np.stack([xc + a * np.sin(q), 0 * q + y - 0.02 * s, SPRING + k * np.cos(q)], -1) for k in np.linspace(1.10, 1.37, 7)], 1)
            out.append(sheet(P, P[..., [0, 2]] / TILE, colours(P, 0.3, 0.0), "Wall", ("dir", (0, s, 0))))
    return out


# ------------------------------------------------------------------ walls
def top_of(s, lines, rises):
    z = np.full(s.shape, SPRING)
    for k in range(len(lines) - 1):
        c, a = (lines[k] + lines[k + 1]) / 2, (lines[k + 1] - lines[k]) / 2 - HALF
        z = np.maximum(z, np.where(np.abs(s - c) < a, SPRING + rises[k] * np.sqrt(np.clip(1 - ((s - c) / a) ** 2, 0, 1)), SPRING))
    return z


def arched(a, b, z0, spring, n=22):
    """The outline of an opening with a round head, from the foot of one jamb over the top to the foot of the other."""
    c, r = (a + b) / 2, (b - a) / 2
    up = np.arange(z0, spring - 0.01, 0.024)
    e = np.linspace(PI, 0, n)
    return np.concatenate([np.stack([0 * up + a, up], 1), np.stack([c + r * np.cos(e), spring + r * np.sin(e)], 1), np.stack([0 * up + b, up[::-1]], 1)])


def inside(P, q):
    n = np.zeros(len(P), int)
    for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
        if y0 != y1:
            n += ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0) + x0)
    return n % 2 == 1


def wall(put, lo, hi, lines, rises, holes, shift, inward):
    """put(s, z, d): a place on the wall, d metres in front of it."""
    g = 0.0295
    s, z = np.meshgrid(np.arange(lo - 0.02, hi + 0.03, g), np.arange(-0.05, 3.12, g * 0.866), indexing="ij")
    s = s + (np.arange(s.shape[1]) % 2)[None] * g / 2
    Q = np.stack([s.ravel(), z.ravel()], 1)
    Q = Q[Q[:, 1] < top_of(Q[:, 0], lines, rises) + 0.05]
    d = np.full(len(Q), 9.0)
    for h in holes:
        d = np.minimum(d, np.sqrt(((Q[:, None] - h[None]) ** 2).sum(-1)).min(1))
        d[inside(Q, h)] = 0
    Q = np.concatenate([Q[d > 0.016], *holes])
    d = np.concatenate([d[d > 0.016]] + [np.zeros(len(h)) for h in holes])
    T = Delaunay(Q).simplices
    M = Q[T].mean(1)
    keep = (np.linalg.norm(Q[T] - np.roll(Q[T], 1, 1), axis=2).max(1) < 0.12)
    for h in holes:
        keep &= ~inside(M, h)
    T = T[keep]
    P = put(Q[:, 0], Q[:, 1], 0 * Q[:, 0])
    uv = (Q + shift) / TILE
    h = stone_height(uv[:, 0] * 2400, uv[:, 1] * 2400) * 0.00095 + 0.020 * nz(P, 1.2, 84, 3) + 0.004 * nz(P, 0.2, 85, 3)
    quoin = sm(0.17, 0.145, d + 0.02 * np.sin(Q[:, 1] * TAU / 0.6)) if holes else 0 * d                                               # round the openings lies cut stone
    h = h * (1 - quoin) + quoin * (0.010 - 0.012 * np.exp(-((np.mod(Q[:, 1] / 0.30, 1) - 0.5) / 0.03) ** 2) - 0.010 * sm(0.012, 0.0, d))
    P = put(Q[:, 0], Q[:, 1], h)
    near = np.min([np.abs(Q[:, 0] - k) for k in lines], 0) - HALF
    col = colours(P, 0.36, 1.0, 0.30 * quoin, 0.72 + 0.28 * sm(0.0, 0.25, near))
    return part(P, facing(P, T, ("dir", inward)), uv, col, "Wall", 50.0)


def loft(rows, uv, col_gone, mat, to, foot=1.0, smooth=45.0):
    P = np.stack(rows, 0)
    N = normals(P, to)
    P = P + N * (0.010 * nz(P, 0.5, 86, 3) + 0.004 * nz(P, 0.16, 87, 3))[..., None]
    return sheet(P, uv, colours(P, col_gone, foot), mat, to, smooth)


def climb(x):
    """The line on which the noses of the steps lie."""
    return np.clip((FIRST - x) / RUN, 0, STEPS) * UP


def shell():
    out = []
    hole = arched(DOOR[0], DOOR[1], -0.06, 1.55)
    slits = [arched(c - 0.21, c + 0.21, 1.74, 2.34, 16) for c in SLITS]
    out.append(wall(lambda s, z, d: np.stack([-9.0 + d, s, z], -1), -5.2, 5.2, Y, RISE, [hole], (0.3, 0.0), (1, 0, 0)))
    out.append(wall(lambda s, z, d: np.stack([5.4 - d, s, z], -1), -5.2, 5.2, Y, RISE, [], (1.1, 0.7), (-1, 0, 0)))
    out.append(wall(lambda s, z, d: np.stack([s, 5.2 - d, z], -1), -9.0, 5.4, X, (1.2,) * 4, slits, (0.7, 1.2), (0, -1, 0)))
    out.append(wall(lambda s, z, d: np.stack([s, -5.2 + d, z], -1), -9.0, 5.4, X, (1.2,) * 4, [], (1.9, 0.4), (0, 1, 0)))
    for h, c in zip(slits, SLITS):                                   # the slits narrow to a hand's breadth
        small = np.stack([c + (h[:, 0] - c) * 0.36, 1.95 + (h[:, 1] - 1.74) * 0.72], 1)
        t = np.linspace(0, 1, 16)
        out.append(loft([np.stack([(1 - k) * h[:, 0] + k * small[:, 0], np.full(len(h), 5.2 + 0.62 * k), (1 - k) * h[:, 1] + k * small[:, 1]], 1) for k in t],
                        np.stack([np.broadcast_to(t[:, None] * 0.62, (16, len(h))), np.broadcast_to(np.linspace(0, 1.6, len(h))[None], (16, len(h)))], -1) / TILE, 0.45, "Wall", (c, 5.3, 2.05), 0.0))
        e = np.linspace(-0.21, 0.21, 12)
        sill = np.stack([np.stack([c + e * (1 - 0.64 * k), np.full(12, 5.2 + 0.62 * k), np.full(12, 1.74 + 0.21 * k)], 1) for k in t])
        out.append(sheet(sill, sill[..., :2] / TILE, colours(sill, 0.7, 0.0), "Wall", ("dir", (0, -0.4, 1))))
        P = np.array([[c - 0.09, 5.80, 1.9], [c + 0.09, 5.80, 1.9], [c + 0.09, 5.80, 2.65], [c - 0.09, 5.80, 2.65]])
        out.append(part(P, facing(P, np.array([[0, 1, 2], [0, 2, 3]]), ("dir", (0, -1, 0))), 0 * P[:, :2], np.tile([1, 0, 1, 0.2], (4, 1)), "Wall"))
    # the stair: a barrel that climbs with it
    xs = np.concatenate([np.linspace(-9.0, FIRST + 0.02, 14), np.arange(FIRST - 0.02, FIRST - RUN * STEPS - 1.0, -0.055)])
    rows = [np.stack([np.full(len(hole), x), hole[:, 0], hole[:, 1] + climb(x)], 1) for x in xs]
    rows = [np.concatenate([[r[0] - [0, 0, 0.35]], r, [r[-1] - [0, 0, 0.35]]]) for r in rows]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows[0], axis=0), axis=1))])
    mid = 0.5 * (DOOR[0] + DOOR[1])
    P = np.stack(rows)
    N = unit(np.stack([0 * P[..., 0], mid - P[..., 1], np.where(P[..., 2] > 1.55 + climb(P[..., 0]), 1.55 + climb(P[..., 0]) - P[..., 2], 0)], -1))
    P = P + N * ((0.012 * nz(P, 0.6, 88, 3) + 0.005 * nz(P, 0.18, 89, 3)) * sm(-9.02, -9.15, P[..., 0]))[..., None]
    col = colours(np.stack([P[..., 0], P[..., 1], P[..., 2] - climb(P[..., 0])], -1), 0.40, 1.0)
    out.append(sheet(P, np.stack([np.broadcast_to(-xs[:, None], P.shape[:2]), np.broadcast_to(s[None], P.shape[:2])], -1) / TILE, col, "Wall", (np.mean(xs), mid, 1.0 + climb(np.mean(xs))), 50.0))
    # its steps, trodden hollow
    ys = np.linspace(DOOR[0] - 0.03, DOOR[1] + 0.03, 34)
    line, k_ = [(-8.98, -0.004)], [0]
    for k in range(STEPS):
        x, z = FIRST - RUN * k, UP * k
        line += [(x + 0.012, z), (x + 0.004, z + 0.02), (x, z + 0.09), (x + 0.002, z + UP - 0.040), (x - 0.002, z + UP - 0.018), (x - 0.010, z + UP - 0.006), (x - 0.026, z + UP), (x - 0.09, z + UP), (x - 0.17, z + UP), (x - 0.24, z + UP)]
        k_ += [k] * 10
    line += [(FIRST - RUN * STEPS, UP * STEPS), (FIRST - RUN * STEPS - 1.0, UP * STEPS)]
    line, k_ = np.array(line), np.array(k_ + [STEPS, STEPS])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    P = np.stack([np.broadcast_to(line[:, None, 0], (len(line), 34)), np.broadcast_to(ys[None], (len(line), 34)), np.broadcast_to(line[:, None, 1], (len(line), 34))], -1).copy()
    tread = np.concatenate([[0], np.tile([0, 0, 0.0, 0.5, 0.9, 1.0, 1.0, 0.9, 0.6, 0.3], STEPS), [0.3, 0.1]])
    worn = np.exp(-((ys - mid - 0.06) / 0.34) ** 2)
    P[..., 2] -= 0.026 * tread[:, None] * worn[None]
    P[..., 0] -= 0.012 * np.concatenate([[0], np.tile([0, 0, 0, 0.6, 1.0, 0.6, 0, 0, 0, 0], STEPS), [0, 0]])[:, None] * worn[None]
    P += (0.003 * nz(P, 0.2, 90, 3))[..., None]
    col = colours(P, 0.80, 0.0)
    col[..., 0] = np.clip(0.55 + 0.5 * worn[None] + 0.4 * nz(P, 0.3, 91, 3) - 0.35 * (tread[:, None] < 0.2), 0, 1)
    col[..., 1], col[..., 2], col[..., 3] = 0.35 + 0.4 * nz(P, 0.7, 92, 3), 0, 0.55 + 0.45 * tread[:, None]
    out.append(sheet(P, np.stack([np.broadcast_to(s[:, None], P.shape[:2]), np.broadcast_to(ys[None], P.shape[:2])], -1) / TILE, col, "Floor", ("dir", (0.7, 0, 1)), 34.0))
    e = FIRST - RUN * STEPS - 0.97
    P = np.stack([np.stack([np.full(9, e), np.linspace(DOOR[0] - 0.05, DOOR[1] + 0.05, 9), np.full(9, z)], 1) for z in np.linspace(UP * STEPS - 0.05, UP * STEPS + 2.3, 9)])
    out.append(sheet(P, P[..., 1:] / TILE, np.concatenate([np.tile([0.4, 0.2], (9, 9, 1)), np.tile([0.85, 0.5], (9, 9, 1))], -1), "Wall", ("dir", (1, 0, 0))))
    # half pillars where the arches come down on the walls
    G_, uv, col, N = column(80, 0.036)
    for x in X:
        for y in Y:
            if x in (X[0], X[-1]) or y in (Y[0], Y[-1]):
                P = G_ + [x, y, 0]
                ins = (P[..., 0] > X[0] - 0.05) & (P[..., 0] < X[-1] + 0.05) & (P[..., 1] > Y[0] - 0.05) & (P[..., 1] < Y[-1] + 0.05)
                keep = ins[1:, 1:] | ins[:-1, 1:] | ins[1:, :-1] | ins[:-1, :-1]
                c = colours(P, 0.40, 0.75, col[..., 0] - 0.40)
                out.append(sheet(P, uv + [x * 0.37, y * 0.23], c, "Pier", (x, y, 0.8), 34.0, keep))
                out[-1] = flipped(out[-1], (x, y))
    return out


def flipped(p, c):
    """A pillar looks away from its own middle."""
    V = p["V"] * [0.001, -0.001, 0.001]
    P = V[p["T"]]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    d = P.mean(1) - [c[0], c[1], 0]
    d[:, 2] = 0
    if (n * d).sum() < 0:                                            # in the mirrored frame the reversed winding is the right one
        return p
    p["T"], p["uv"] = p["T"][:, ::-1], p["uv"][:, ::-1]
    p["N"] = corner(p["V"], p["T"], 34.0)
    return p


# ------------------------------------------------------------------ pillars
DRUMS = (0.20, 0.515, 0.86, 1.195, 1.55)


def column(nu, g, crack=None, seed=5):
    """The skin of a pillar round the origin: (round it, up it). Eight sides, a square foot, a plain cap."""
    r = rng(seed)
    prof = [(0.0, 0.405, 0.56), (0.05, 0.405, 0.56), (0.105, 0.405, 0.56), (0.125, 0.400, 0.55), (0.135, 0.390, 0.53), (0.165, 0.355, 0.43), (0.190, 0.322, 0.335), (0.20, 0.312, 0.312)]
    for a, b in zip(DRUMS[:-1], DRUMS[1:]):
        m = max(3, int(round((b - a - 0.05) / g)))
        prof += [(a + d, 0.31 - s, 0.31 - s) for d, s in ((0.0, 0.007), (0.003, 0.006), (0.008, 0.002), (0.018, 0.0))] + [(z, 0.31, 0.31) for z in np.linspace(a + 0.025, b - 0.025, m)] + [(b - d, 0.31 - s, 0.31 - s) for d, s in ((0.018, 0.0), (0.008, 0.002), (0.003, 0.006))]
    prof += [(1.55, 0.303, 0.303), (1.556, 0.318, 0.325), (1.575, 0.330, 0.36), (1.61, 0.372, 0.46), (1.628, 0.395, 0.53), (1.636, 0.402, 0.555), (1.66, 0.404, 0.56), (1.688, 0.404, 0.56), (1.698, 0.398, 0.55), (1.70, 0.390, 0.54), (1.70, 0.25, 0.35), (1.70, 0.02, 0.02)]
    prof = np.array(prof)
    z = prof[:, 0]
    th = np.linspace(0, TAU, nu + 1) + PI / 2                        # the seam looks to the south
    if crack is not None:                                            # points crowd round the crack
        for c in (PI / 4, PI / 4 + PI):
            d = np.mod(th - c + PI, TAU) - PI
            th = th - 0.86 * d * np.exp(-(d / 0.16) ** 2)
    near = np.abs(np.mod(th / (TAU / 8), 1) - 0.5) * TAU / 8         # how far from an arris
    nu = len(th) - 1
    th = th + 0.35 * (np.round(th / (TAU / 8) - 0.5) + 0.5 - th / (TAU / 8)) * TAU / 8 * np.exp(-(near / 0.12) ** 2)                 # rows of points gather at the arrises
    TH = np.broadcast_to(th[:, None], (nu + 1, len(z))).copy()
    drum = np.clip(np.searchsorted(DRUMS, z, "right") - 1, 0, 3)
    twist = np.where((z > 0.2) & (z < 1.55), r.normal(0, 0.006, 4)[drum], 0)
    if crack is not None:
        TH = crack(TH, z)
    inv = 0
    for k in range(8):
        h = prof[:, 1] if k % 2 == 0 else prof[:, 2]
        inv = inv + (np.clip(np.cos(TH - twist[None] - k * TAU / 8), 0, None) / h[None]) ** 56
    R = inv ** (-1 / 56)
    out = np.stack([np.cos(TH), np.sin(TH), 0 * TH], -1)
    P = out * R[..., None] + np.stack([0 * z, 0 * z, z], 1)[None]
    arris = np.exp(-(near / 0.045) ** 2)[:, None] * np.where((z > 1.58) | (z < 0.14), 0, 1)[None] + np.exp(-((np.mod(th / (TAU / 4), 1) - 0.5) * TAU / 4 / 0.06) ** 2)[:, None] * np.where((z > 1.60) | (z < 0.15), 1, 0)[None]
    body = np.where(z < 1.699, 1.0, 0.0)[None]
    d = (0.0035 * nz(P, 0.30, seed + 90, 3) + 0.0018 * nz(P, 0.07, seed + 91, 3)) - 0.026 * arris * sm(0.10, 0.45, nz(P, 0.11, seed + 92, 3)) - 0.010 * sm(0.25, 0.5, nz(P, 0.08, seed + 93, 3)) * sm(0.5, 0.1, z)[None]
    P = P + out * (d * body)[..., None]
    joint = np.min([np.abs(z - q) for q in DRUMS], 0)
    patchy = np.clip(0.25 + 2.6 * nz(P, 0.30, seed + 94, 4), 0, 1.4)     # neither every edge nor every joint has lost its white
    col = colours(P, 0.38, 0.75, (0.34 * arris + 0.20 * np.exp(-(joint / 0.02) ** 2)[None]) * patchy + 0.22 * sm(0.4, 1.0, z)[None] * sm(1.5, 1.2, z)[None])
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(prof[:, 1]), np.diff(z)))])
    uv = np.stack([np.broadcast_to((th - PI / 2)[:, None] * 0.327, TH.shape), np.broadcast_to(s[None], TH.shape)], -1) / TILE
    return P, uv, col, out


PLACES = [(x, y) for x in X[1:-1] for y in Y[1:-1] if (x, y) != (X[1], Y[1])]           # five that ring; the sixth is cracked


def pillars():
    out = []
    for k, (x, y) in enumerate(PLACES):
        P, uv, col, _ = column(152, 0.016, None, 5 + k)
        c = colours(P + [x, y, 0], 0.38, 0.75)
        c[..., 0], c[..., 3] = np.clip(col[..., 0] + 0.7 * (c[..., 0] - 0.40), 0, 1), col[..., 3]
        out.append(flipped(sheet(P + [x, y, 0], uv + [0.21 * k, 0.37 * k], c, "Pier", (x, y, 0.8), 34.0), (x, y)))
    return out


def crack_line(z, seed):
    """How far, in radians, a crack has wandered from where it started."""
    r = rng(seed)
    k = np.concatenate([[0], np.cumsum(r.uniform(0.05, 0.15, 24))])
    v = np.cumsum(r.normal(0, 0.075, 25))
    v = (v - v.mean()) * 0.8
    return np.interp(z, k, np.clip(v, -0.26, 0.26))


def cracked():
    """A crack goes right through it from the cap to the foot. On the side that looks to the south-east somebody has once laid a strip of glass over it, to see whether it moves. The glass is broken."""
    at = (PI / 4, PI / 4 + PI)

    def lead(TH, z):
        for c, s in zip(at, (31, 47)):                               # columns that follow the crack
            d = np.mod(TH - c + PI, TAU) - PI
            TH = TH + crack_line(z, s)[None] * np.exp(-(d / 0.42) ** 2)
        return TH
    P, uv, col, out = column(336, 0.011, lead)
    th = uv[:, 0, 0] * TILE / 0.327 + PI / 2
    z = P[0, :, 2]
    way = [np.mod(th - c + PI, TAU) - PI for c in at]
    half = (way[0] > 0) & (way[0] < PI)                              # this half has sunk three millimetres and come out four
    body = sm(0.02, 0.05, z) * sm(1.695, 1.68, z)
    P = P + (out * [0.004] + [0, 0, -0.003]) * (half[:, None] * body[None])[..., None]
    for d, s in zip(way, (3, 4)):
        w = 0.0034 + 0.0014 * np.sin(z * 9 + s) + 0.0022 * sm(0.9, 1.5, z)                                                            # half its width, metres along the skin
        a = np.abs(d)[:, None] * 0.327
        deep = sm(w[None] + 0.0016, w[None] * 0.4, a)
        chip = sm(0.035, 0.0, a) * sm(0.10, 0.40, nz(P, 0.06, 95 + s, 3)) * 0.013
        P = P - out * ((0.055 * deep + chip) * body[None])[..., None]
        col[..., 0] = np.clip(col[..., 0] + 0.65 * sm(0.045, 0.004, a) * np.clip(0.4 + 2.0 * nz(P, 0.12, 97 + s, 4), 0, 1.2) * body[None], 0, 1)
        col[..., 3] = np.clip(col[..., 3] * (1 - 0.9 * deep * body[None]), 0, 1)
        col[..., 2] = np.clip(col[..., 2] + 0.5 * deep * body[None], 0, 1)
    at = np.array([X[1], Y[1], 0.0])
    tell = tell_tale()
    tell["V"] = tell["V"] + at * [1000.0, -1000.0, 1000.0]
    return [flipped(sheet(P + at, uv, col, "Pier", at + [0, 0, 0.8], 50.0), at[:2]), tell]


def bits(m, name, size, paint):
    """Small things out of the workbench: bakes them and gives them back as a part for write()."""
    A = G.Atlas(m, size, size, gutter=4, far=60.0, rays=32, name=name)
    paint(A)
    A.r = np.clip(A.r, 0.08, 1.0)
    K.save(A, name)
    V, T = A.P.reshape(-1, 3), np.arange(3 * len(A.P)).reshape(-1, 3)
    return dict(V=V, T=T, N=A.N, uv=A.uv, col=np.tile([1.0, 0, 0, 1.0], (len(V), 1)), mat=name)


def tell_tale():
    m = G.Mesh()
    c = -310.0 * float(crack_line(np.array([1.22]), 31)[0])          # where the crack runs, to the reader's right
    n = np.array([math.cos(PI / 4), -math.sin(PI / 4), 0])           # the script's frame: y points the other way
    B = np.stack([[-n[1], n[0], 0], [0, 0, 1], n], 1)                # its own x to the reader's right, y up, z out of the stone
    at = n * 311.0 + [0, 0, 1220.0]
    r = rng(8)
    for s in (-1, 1):
        def dab(P, s=s):
            q = (P - [s * 48 + c, 0, 0]) / [27, 21, 11]
            return (np.linalg.norm(q, axis=1) - 1 + 0.22 * fbm(P.astype(F), 16, 7 + s, 3)) * 9
        k = G.Mesh()
        k.soft("plaster", dab, (s * 48 + c - 40, -32, -6), (s * 48 + c + 40, 32, 18), 1.6, 700, obj="_t", dens=1.0)
        m += k.moved(B, at)
        g = rot((0, 0, 1), s * r.uniform(1.0, 3.5)) @ rot((1, 0, 0), 4 * s)
        m.box("glass", (0, 0, 0), (71, 23, 3.0), 0.4, B @ g, at=at + B @ np.array([s * 37.5 + c, 0.5 * s, 9.0]), obj="_t", dens=1.6)
    return bits(m, "Tell", 512, paint_tell)


def paint_tell(A):
    p, l, q = A.p, A.l, A.on
    n2, n3 = fbm(p, 14, 2, 4), fbm(p, 2.0, 3, 4)
    A.lay(q("plaster") * 1.0, np.array([0.340, 0.325, 0.280], F) * (1 + 0.12 * n2 + 0.10 * n3)[:, None], 0.9)
    A.h += q("plaster") * (0.5 * n3 + 0.8 * n2)
    g = q("glass")
    A.lay(g * 1.0, np.array([0.115, 0.135, 0.120], F) * (1 + 0.06 * n2)[:, None], 0.16)
    A.lay(g * sm(-0.2, 0.4, n2 + 0.4 * n3) * 0.6, (0.150, 0.142, 0.118), 0.62)
    A.lay(g * sm(33.5, 35.3, np.abs(l[:, 0])) * 0.8, (0.260, 0.290, 0.265), 0.3)
    A.lay(sm(0.6, 0.2, A.ao) * 0.6, (0.050, 0.043, 0.032), 0.9)


# ------------------------------------------------------------------ the floor
def trodden(x, y):
    """How far the flags are worn down, 0 to 1: from the stair to the nave, along it and round the ring."""
    line = np.array([(-9.3, 3.4), (-7.6, 3.2), (-6.4, 1.0), (-4.0, 0.2), (-1.7, 0.1), (1.6, 0.1), (4.6, 0.0)])
    d = np.full(x.shape, 9.0)
    for a, b in zip(line[:-1], line[1:]):
        t = np.clip(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / ((b - a) ** 2).sum(), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1])))
    return np.maximum(np.exp(-(d / 0.62) ** 2), 0.8 * np.exp(-((np.hypot(x, y) - 1.35) / 0.30) ** 2))


def dirt_at(x, y):
    """How far a place is from walls and pillars."""
    d = np.minimum(np.minimum(x + 9.0, 5.4 - x), np.minimum(y + 5.2, 5.2 - y))
    for a in X:
        for b in Y:
            d = np.minimum(d, np.hypot(x - a, y - b) - 0.40)
    return np.minimum(d, np.maximum(np.hypot(x, y) - 1.10, 0))


def flags():
    r = rng(21)
    out = []
    ys = [-5.26]
    while ys[-1] < 5.2:
        ys.append(ys[-1] + r.uniform(0.46, 0.74))
    for a, b in zip(ys[:-1], ys[1:]):
        xs = [-9.06 - r.uniform(0, 0.5)]
        while xs[-1] < 5.4:
            xs.append(xs[-1] + r.uniform(0.52, 1.12))
        for c, d in zip(xs[:-1], xs[1:]):
            q = np.array([[c, a], [d, a], [d, b], [c, b]]) + r.normal(0, 0.004, (4, 2))
            if r.random() < 0.11 and d - c > 0.6:                    # broken in two
                u, v = r.uniform(0.35, 0.65), r.uniform(0.35, 0.65)
                e, f = q[0] + (q[1] - q[0]) * u, q[3] + (q[2] - q[3]) * v
                out += [(np.array([q[0], e, f, q[3]]), r.normal(0, 0.0035, 3)), (np.array([e, q[1], q[2], f]), r.normal(0, 0.0035, 3))]
            else:
                out.append((q, r.normal(0, 0.0026, 3)))
    return out


def ground():
    out, r = [], rng(22)
    all_ = flags()
    mended = {int(np.argmin([np.hypot(*(q.mean(0) - p)) for q, _ in all_])) for p in ((-3.3, 2.7), (-7.2, 0.6), (3.0, -1.0))}           # three are of cement
    for number, (q, tilt) in enumerate(all_):
        tone, moist = (r.uniform(0.50, 0.70), r.uniform(0.1, 0.4)) if r.random() < 0.17 else (r.uniform(0.84, 1.0), 0.0)               # and some are of darker stone
        lu, lv = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[3] - q[0])
        lines = []
        for n in (lu, lv):
            m = max(3, int(round((n - 0.12) / 0.075)))
            e = np.array([0.0, 0.003, 0.008, 0.016, 0.034])
            lines.append(np.concatenate([e, np.linspace(0.06, n - 0.06, m), (n - e)[::-1]]) / n)
        U, W = np.meshgrid(*lines, indexing="ij")
        gap = 0.0045
        U_, W_ = gap / lu + U * (1 - 2 * gap / lu), gap / lv + W * (1 - 2 * gap / lv)
        xy = ((1 - U_) * (1 - W_))[..., None] * q[0] + (U_ * (1 - W_))[..., None] * q[1] + (U_ * W_)[..., None] * q[2] + ((1 - U_) * W_)[..., None] * q[3]
        edge = np.minimum(np.minimum(U, 1 - U) * lu, np.minimum(W, 1 - W) * lv)
        P = np.concatenate([xy, 0 * xy[..., :1]], -1)
        n1 = nz(P, 0.38, 101, 3)
        wear = trodden(xy[..., 0], xy[..., 1])
        P[..., 2] = tilt[0] + tilt[1] * (2 * U - 1) + tilt[2] * (2 * W - 1) + 0.0035 * n1 - 0.017 * wear - 0.014 * (1 - np.clip(edge / (0.010 + 0.008 * wear), 0, 1)) ** 2 - 0.0035 * np.exp(-edge / 0.035) - 0.010 * sm(0.2, 0.5, nz(P, 0.12, 102, 3)) * np.exp(-edge / 0.05)
        near = dirt_at(xy[..., 0], xy[..., 1])
        n2 = nz(P, 0.9, 103, 4)
        gone = np.clip(0.80 + 0.30 * wear + 0.45 * n2 - 0.55 * np.exp(-near / 0.16) - 0.60 * np.exp(-edge / 0.012), 0, 1)
        damp = np.clip(moist + 0.75 * np.exp(-near / 0.45) * (0.6 + 0.8 * nz(P, 1.4, 104, 3)) * (np.hypot(xy[..., 0], xy[..., 1]) > 1.6) + 0.8 * sm(0.20, 0.42, nz(P, 1.1, 105, 4)) * (1 - wear), 0, 1)
        soot = np.clip(0.55 * sm(2.6, 1.0, np.hypot(xy[..., 0], xy[..., 1]) + 0.6 * n2) + 0.10 * wear + 0.65 * np.exp(-((xy[..., 0] - 2.7) ** 2 + (xy[..., 1] - 1.5) ** 2) / 0.45 ** 2) * (1 + n2), 0, 1)
        col = np.stack([gone, damp, soot, tone * (0.62 + 0.38 * sm(0.0, 0.30, near)) * (0.45 + 0.55 * np.clip(edge / 0.012, 0, 1))], -1)
        turn, shift = r.integers(0, 4), r.uniform(0, 1, 2)
        a = turn * PI / 2 + r.normal(0, 0.03)
        uv = np.stack([xy[..., 0] * math.cos(a) - xy[..., 1] * math.sin(a), xy[..., 0] * math.sin(a) + xy[..., 1] * math.cos(a)], -1) / TILE + shift
        mx = (xy[1:, 1:] + xy[:-1, :-1]) / 2
        keep = np.hypot(mx[..., 0], mx[..., 1]) > 0.95
        if keep.any():
            out.append(sheet(P, uv, col, "Cement" if number in mended else "Floor", ("dir", (0, 0, 1)), 40.0, keep))
    x, y = np.meshgrid(np.arange(-9.4, 5.5, 0.10), np.arange(-5.3, 5.31, 0.10), indexing="ij")
    P = np.stack([x, y, -0.0125 - 0.017 * trodden(x, y)], -1)
    mx = (P[1:, 1:, :2] + P[:-1, :-1, :2]) / 2
    out.append(sheet(P, P[..., :2] / TILE, np.tile([0.0, 0.25, 0.1, 0.45], x.shape + (1,)), "Floor", ("dir", (0, 0, 1)), 40.0, np.hypot(mx[..., 0], mx[..., 1]) > 0.95))
    return out


def ring():
    """The stone ring round the shaft: nine wedges, a rebate at its inner edge where the iron plate lies, and grooves that ropes have cut."""
    n, r = 9, rng(33)
    prof = np.array([(1.100, -0.03), (1.099, 0.004), (1.085, 0.040), (1.066, 0.080), (1.053, 0.103), (1.041, 0.115), (1.022, 0.120), (0.99, 0.120),      # it leans: a lamp overhead would only graze an upright side
                     (0.96, 0.120), (0.89, 0.120), (0.840, 0.120), (0.824, 0.119), (0.817, 0.114), (0.815, 0.104), (0.815, 0.088), (0.812, 0.085),
                     (0.79, 0.085), (0.772, 0.085), (0.760, 0.083), (0.752, 0.076), (0.750, 0.064), (0.750, 0.03), (0.750, -0.012)])
    a = np.array([0.0, 0.0035, 0.009, 0.02])
    cols, who = [], []
    cuts = np.linspace(0, TAU, n + 1)[:-1] + r.normal(0, 0.035, n) + 0.2
    cuts = np.concatenate([cuts, [cuts[0] + TAU]])
    for k in range(n):
        w = cuts[k + 1] - cuts[k]
        cols += list(cuts[k] + np.concatenate([a, np.linspace(0.05, w - 0.05, 20), (w - a)[::-1]]))
        who += [k] * 28
    cols, who = np.array(cols), np.array(who)
    away = np.minimum(cols - cuts[who], cuts[who + 1] - cols)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    e = np.stack([np.cos(cols), np.sin(cols), 0 * cols], -1)
    P = e[:, None] * prof[None, :, :1] + np.stack([0 * s, 0 * s, prof[:, 1]], 1)[None]
    open_ = sm(0.010, 0.0, away)[:, None]
    top = (prof[:, 1] > 0.03)[None] * 1.0
    P = P - e[:, None] * (open_ * 0.012 * (np.array([1.0 if q > 1.02 else -1.0 if q < 0.83 else 0.0 for q in prof[:, 0]]))[None])[..., None]
    P[..., 2] += -0.014 * open_ * top + (r.normal(0, 0.0025, n)[who][:, None] + 0.003 * nz(P, 0.22, 111, 3)) * top
    lip = np.exp(-((s - s[10]) / 0.03) ** 2)
    outer, inner = np.exp(-((prof[:, 0] - 1.045) / 0.02) ** 2), np.exp(-((prof[:, 0] - 0.756) / 0.012) ** 2)
    P -= (0.020 * sm(0.12, 0.45, nz(P, 0.10, 112, 3)) * (outer + 0.6 * lip)[None])[..., None] * (e[:, None] * 0.6 + [0, 0, 0.8])
    for g, w, d in ((3.02, 0.016, 0.020), (3.16, 0.012, 0.013), (0.45, 0.014, 0.012), (3.95, 0.013, 0.010)):                          # rope has run over its inner edge here
        k = np.exp(-(((np.mod(cols - g + PI, TAU) - PI) * 0.76) / w) ** 2)[:, None]
        P -= (d * k * inner[None])[..., None] * (-0.6 * e[:, None] + [0, 0, 0.8])
    n1 = nz(P, 0.4, 113, 3)
    lie = ((prof[:, 0] < 0.80) | (prof[:, 1] < 0.02))[None]
    col = np.stack([np.clip(0.92 + 0.35 * n1 - 0.55 * open_ - 0.35 * np.exp(-((prof[:, 1] - 0.0) / 0.03) ** 2)[None] * (prof[:, 0] > 1.0)[None], 0, 1), np.clip(0.05 + 0.2 * n1, 0, 1), np.clip(0.38 + 0.4 * lie + 0.3 * n1, 0, 1), 1 - 0.55 * open_ - 0.25 * lie], -1)
    uv = np.stack([np.broadcast_to(cols[:, None] * 0.93, P.shape[:2]), np.broadcast_to(s[None], P.shape[:2])], -1) / TILE + (r.uniform(0, 1, (n, 2))[who])[:, None]
    parts = []
    for k in range(n):                                               # each stone has its own piece of the tile
        q = np.where(who == k)[0]
        parts.append(sheet(P[q], uv[q], col[q], "Floor", ("dir", (0, 0, 1)), 38.0))
    return parts


# ------------------------------------------------------------------ what a body meets
def solid(q, z0, z1, hollow=False):
    """The sides and the top of a prism over a polygon; hollow: seen from within, and without a top."""
    q = np.asarray(q, float)
    n = len(q)
    V = np.concatenate([np.column_stack([q, np.full(n, z0)]), np.column_stack([q, np.full(n, z1)])])
    i = np.arange(n)
    T = np.concatenate([np.stack([i, (i + 1) % n, (i + 1) % n + n], 1), np.stack([i, (i + 1) % n + n, i + n], 1)])
    c = np.append(q.mean(0), 0)
    P = V[T]
    m = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    if ((m * (P.mean(1) - c) * [1, 1, 0]).sum() < 0) != hollow:
        T = T[:, ::-1]
    if not hollow:
        t = np.stack([np.full(n - 2, n), n + np.arange(1, n - 1), n + np.arange(2, n)], 1)
        T = np.concatenate([T, facing(V, t, ("dir", (0, 0, 1)))])
    return V, T


def walk(name, pieces):
    o = np.cumsum([0] + [len(v) for v, _ in pieces])
    V, T = np.concatenate([v for v, _ in pieces]), np.concatenate([t + k for (_, t), k in zip(pieces, o)])
    write("SM_Crypt31_%s_Walk" % name, [part(V, T, V[:, :2], np.tile([0.5, 0, 0, 1.0], (len(V), 1)), "Wall", 20.0)])


def quad(a, b, c, d, to):
    V = np.array([a, b, c, d], float)
    return V, facing(V, np.array([[0, 1, 2], [0, 2, 3]]), ("dir", to))


def eight(x, y, r):
    e = (np.arange(8) + 0.5) * TAU / 8
    return np.stack([x + r / math.cos(PI / 8) * np.cos(e), y + r / math.cos(PI / 8) * np.sin(e)], 1)


def walk_shell():
    h, (a, b) = 3.1, DOOR
    out = [quad((5.4, -5.2, -0.1), (5.4, 5.2, -0.1), (5.4, 5.2, h), (5.4, -5.2, h), (-1, 0, 0)), quad((-9, -5.2, -0.1), (5.4, -5.2, -0.1), (5.4, -5.2, h), (-9, -5.2, h), (0, 1, 0)), quad((-9, 5.2, -0.1), (5.4, 5.2, -0.1), (5.4, 5.2, h), (-9, 5.2, h), (0, -1, 0)),
           quad((-9, -5.2, -0.1), (-9, a, -0.1), (-9, a, h), (-9, -5.2, h), (1, 0, 0)), quad((-9, b, -0.1), (-9, 5.2, -0.1), (-9, 5.2, h), (-9, b, h), (1, 0, 0)), quad((-9, a, 2.2), (-9, b, 2.2), (-9, b, h), (-9, a, h), (1, 0, 0))]
    e, top = FIRST - RUN * STEPS, UP * STEPS
    for y, s in ((a, 1), (b, -1)):
        out.append(quad((-8.99, y, -0.1), (e - 0.97, y, top - 0.1), (e - 0.97, y, top + 2.3), (-8.99, y, 2.3), (0, s, 0)))
        out.append(quad((-8.99, y, -0.1), (e, y, -0.1), (e - 0.97, y, top), (-8.99, y, 0.5), (0, s, 0)))
    out.append(quad((-8.9, a, 0.0), (-8.9, b, 0.0), (FIRST, b, 0.0), (FIRST, a, 0.0), (0, 0, 1)))
    out.append(quad((FIRST + 0.14, a, 0.0), (FIRST + 0.14, b, 0.0), (e + RUN - 0.14, b, top), (e + RUN - 0.14, a, top), (0, 0, 1)))    # one walks up a ramp
    out.append(quad((e + RUN - 0.14, a, top), (e + RUN - 0.14, b, top), (e - 1.0, b, top), (e - 1.0, a, top), (0, 0, 1)))
    out.append(quad((e - 0.97, a, top - 0.1), (e - 0.97, b, top - 0.1), (e - 0.97, b, top + 2.3), (e - 0.97, a, top + 2.3), (1, 0, 0)))
    for x in X:
        for y in Y:
            if x in (X[0], X[-1]) or y in (Y[0], Y[-1]):
                out += [solid(eight(x, y, 0.31), -0.05, 1.7), solid([(x - 0.39, y - 0.39), (x + 0.39, y - 0.39), (x + 0.39, y + 0.39), (x - 0.39, y + 0.39)], -0.05, 0.14)]
    return out


def walk_floor():
    """The floor with a round hole, in strips that meet it."""
    n = 32
    e = np.linspace(0, TAU, n + 1)
    box = lambda a: np.array([math.cos(a), math.sin(a)]) * min(2.0 / max(abs(math.cos(a)), 1e-9), 2.0 / max(abs(math.sin(a)), 1e-9))    # noqa: E731
    out = [quad((0.95 * math.cos(p), 0.95 * math.sin(p), 0), (0.95 * math.cos(q), 0.95 * math.sin(q), 0), (*box(q), 0), (*box(p), 0), (0, 0, 1)) for p, q in zip(e[:-1], e[1:])]
    for x0, x1, y0, y1 in ((-9.1, -2, -5.3, 5.3), (2, 5.5, -5.3, 5.3), (-2, 2, -5.3, -2), (-2, 2, 2, 5.3)):
        out.append(quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (0, 0, 1)))
    return out


def walk_ring():
    e = np.linspace(0, TAU, 33)[:-1]
    V = np.concatenate([np.column_stack([r * np.cos(e), r * np.sin(e), np.full(32, z)]) for r, z in ((1.10, -0.03), (1.10, 0.105), (1.085, 0.12), (0.82, 0.12), (0.815, 0.085), (0.765, 0.085), (0.75, 0.07), (0.75, -0.02))])
    T = lattice(8, 32)
    i, j = np.arange(7), np.full(7, 31)
    a, b, c, d = i * 32 + j, (i + 1) * 32 + j, (i + 1) * 32, i * 32
    T = np.concatenate([T, np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return [(V, facing(V, T, ("dir", (0, 0, 1))))]


def walk_vault():
    out = []
    for i in range(4):
        for j in range(3):
            xc, yc, a, b = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2, (X[i + 1] - X[i]) / 2, (Y[j + 1] - Y[j]) / 2
            q = np.linspace(-PI / 2, PI / 2, 13)
            s = lambda half: (np.concatenate([[-half], (half - HALF) * np.sin(q), [half]]), np.concatenate([[0], RISE[j] * np.cos(q), [0]]))          # noqa: E731
            (xs, hx), (ys, hy) = s(a), s(b)
            V = np.stack([np.broadcast_to((xc + xs)[:, None], (15, 15)), np.broadcast_to((yc + ys)[None], (15, 15)), SPRING + np.maximum(hx[:, None], hy[None])], -1).reshape(-1, 3)
            out.append((V, facing(V, lattice(15, 15), (xc, yc, SPRING))))
    return out


def walk_pillar(places):
    out = []
    for x, y in places:
        q = [(x - 0.39, y - 0.39), (x + 0.39, y - 0.39), (x + 0.39, y + 0.39), (x - 0.39, y + 0.39)]
        out += [solid(eight(x, y, 0.31), -0.02, 1.62), solid(q, -0.02, 0.14), solid(q, 1.62, 1.70)]
    return out


def block_at(x0, x1, y0, y1, z0, z1):
    return solid([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def half_disc(side):
    """One half of the plate, from the hinge line: side -1 is the one to the north."""
    e = np.linspace(0, PI, 17)
    return [solid(np.stack([-0.80 + 0.798 * np.cos(e), side * 0.798 * np.sin(e)], 1), -0.013, 0.012)]


# what stands in the crypt and comes out of td_crypt31_gear.py: only what a body meets
THINGS = {"Plate_A": lambda: half_disc(-1), "Plate_B": lambda: half_disc(1), "Tomb": lambda: [block_at(-7.58, -5.42, -4.45, -3.45, 0, 0.655), block_at(-7.61, -5.39, -4.485, -3.415, 0.655, 0.752), block_at(-7.45, -5.50, -4.18, -3.72, 0.752, 0.92)],
          "Windlass": lambda: [block_at(-0.11, 0.11, y - 0.11, y + 0.11, 0, 1.86) for y in (-1.25, 1.25)] + [block_at(-0.12, 0.12, -1.47, 1.47, 1.83, 2.07)],
          "Table": lambda: [block_at(2.55, 4.05, -4.25, -3.55, 0.68, 0.76)] + [block_at(x - 0.05, x + 0.05, -4.2, -3.6, 0, 0.70) for x in (2.72, 3.88)], "Battery": lambda: [block_at(2.17, 2.43, -4.39, -4.21, 0, 0.21)],
          "Chairs": lambda: [block_at(x - 0.27, x + 0.27, y - 0.30, y + 0.30, 0, h) for x, y, h in ((-3.6, 4.5, 1.40), (-4.4, 4.48, 1.12), (-3.56, -4.5, 1.50))], "HymnBoard": lambda: [block_at(0.14, 0.66, 4.96, 5.18, 0, 0.92)],
          "Saint": lambda: [solid(eight(4.7, 4.3, 0.32), 0, 1.70)], "CarpetRoll": lambda: [block_at(-2.83, -2.57, 4.1, 5.1, 0, 0.27)], "Mower": lambda: [block_at(3.05, 4.15, 2.52, 3.28, 0, 0.40), block_at(3.10, 3.42, 2.66, 3.14, 0.40, 0.90)]}
ALL = {"Shell": (shell, walk_shell), "Vault": (vault, walk_vault), "Floor": (ground, walk_floor), "Pillars": (pillars, lambda: walk_pillar(PLACES)), "Pillar_Cracked": (cracked, lambda: walk_pillar([(X[1], Y[1])])), "Ring": (ring, walk_ring)}

if __name__ == "__main__":
    for n in sys.argv[1:] or [*ALL, *THINGS]:
        if n in THINGS:
            walk(n, THINGS[n]())
            continue
        write("SM_Crypt31_" + n, ALL[n][0]())
        walk(n, ALL[n][1]())
