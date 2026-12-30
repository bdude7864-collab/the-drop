"""The core of the white ring as it comes out of the tube in 3.5: whole and wet. (SM_Story37_Core, the one they look at in 3.7, has been sawn
and rubbed smooth on one side.) Runs inside Blender and needs nothing else:

  tools\\td model blender/crypt31/td_crypt31_core.py        (then unreal/Python/td_ue_crypt31.py with TD_CRYPT31=Core,SM_Crypt31_Core)

It lies along +x like the other one, 26 mm thick and 112 long, the middle is the origin: +x is the skin of the wall, -x the end that broke off
in the rock. Bands lie across it, except in the last 30 mm before the skin: there the stone is plain, and what is to be seen in it is for 3.7.
Writes SM_Crypt31_Core.fbx and T_Crypt31_Core_BC, _N (green up) and _ORM into export/crypt31.
"""
import os
import struct
import zlib

import bpy
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "export", "crypt31")
NAME, TAU = "SM_Crypt31_Core", 2 * np.pi
RAD, HALF = 13.0, 56.0                                                 # mm
SIZE, SIDE = 1024, 744                                                 # pixels of the sheet; its first rows are the round side, below them the two ends
X0, X1 = -HALF - 4.0, HALF + 1.5                                       # what of the axis the sheet shows
EDGE = 20                                                              # rows that are there twice, so that the seam closes
DISC = 13.6                                                            # half the side of an end's square, mm


def noise(p, seed):
    """Smooth noise of points (n, 3), about -1 to 1."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(p))
    for k in range(8):
        c = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        q = (i + c).astype(np.uint64)
        h = (q[:, 0] * np.uint64(73856093)) ^ (q[:, 1] * np.uint64(19349663)) ^ (q[:, 2] * np.uint64(83492791)) ^ np.uint64(seed * 2654435761 % 2 ** 32)
        h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177) & np.uint64(0xFFFFFFFF)
        h = h ^ (h >> np.uint64(16))
        w = np.where(c, f, 1 - f).prod(1)
        out += w * ((h & np.uint64(0xFFFF)).astype(float) / 32767.5 - 1)
    return out


def fbm(p, size, seed, octaves=4):
    out, a, s = np.zeros(len(p)), 1.0, 0.0
    for k in range(octaves):
        out += a * noise(p / size * 2.0 ** k + 17.3 * k, seed + k)
        s, a = s + a, a * 0.5
    return 1.6 * out / s


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cells(p, size, seed):
    """A number for each facet: the nearest of points strewn one to a box."""
    q = p / size
    i = np.floor(q)
    best, who = np.full(len(p), 1e9), np.zeros(len(p))
    for k in range(27):
        c = i + np.array([k % 3 - 1, k // 3 % 3 - 1, k // 9 - 1])
        at = c + 0.5 + 0.45 * np.stack([noise(c * 7.13 + 0.37, seed + j) for j in range(3)], 1)
        d = ((q - at) ** 2).sum(1)
        n = noise(c * 5.77 + 0.21, seed + 5)
        near = d < best
        best, who = np.where(near, d, best), np.where(near, n, who)
    return who


def broken(y, z):
    p = np.stack([0 * y, y, z], -1).reshape(-1, 3).astype(float)
    return (-HALF + 2.6 + 0.26 * p[:, 1] + 2.6 * fbm(p, 15, 3, 3) + 0.7 * fbm(p, 3.6, 4, 3) + 0.9 * cells(p, 4.6, 5)).reshape(y.shape)


def skin(y, z):
    p = np.stack([0 * y, y, z], -1).reshape(-1, 3).astype(float)
    return (HALF - 0.9 + 0.8 * fbm(p, 7, 8, 3) + 0.5 * np.abs(fbm(p, 2.4, 9, 2))).reshape(y.shape)


def side_uv(x, t):
    return (x - X0) / (X1 - X0), 1 - (EDGE + t / TAU * (SIDE - 2 * EDGE)) / SIZE


def end_uv(which, a, b):
    s = SIZE - SIDE
    return (which * s + (a / DISC + 1) * 0.5 * s) / SIZE, 1 - (SIDE + (1 - b / DISC) * 0.5 * s) / SIZE


def sheet(P, uv, out):
    """Two triangles to every square of a lattice, turned so that their front looks along `out`."""
    h, w = P.shape[:2]
    i = np.arange(h * w).reshape(h, w)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    V, W, O = P.reshape(-1, 3), uv.reshape(-1, 2), out.reshape(-1, 3)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    keep = np.linalg.norm(n, axis=1) > 1e-9
    T, n = T[keep], n[keep]
    turn = (n * O[T].mean(1)).sum(1) < 0
    T[turn] = T[turn][:, ::-1]
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, T[:, k], np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    return V, T, W, N


def shape():
    parts = []
    t, u = np.meshgrid(np.linspace(0, TAU, 97), np.linspace(0, 1, 120), indexing="ij")
    y, z = RAD * np.sin(t), RAD * np.cos(t)
    x = broken(y, z) * (1 - u) + skin(y, z) * u
    r = 1 + (0.07 * np.sin(x * TAU / 23 + 1) + 0.05 * np.sin(2 * t + x * 0.13)) / RAD
    V, T, W, N = sheet(np.stack([x, y * r, z * r], -1), np.stack(side_uv(x, t), -1), np.stack([0 * x, y, z], -1))
    N = N.reshape(97, 120, 3)
    N[0] = N[-1] = N[0] + N[-1]                                       # the seam
    parts.append((V, T, W, N.reshape(-1, 3)))
    f, t = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, TAU, 97), indexing="ij")
    y, z = f * RAD * np.sin(t), f * RAD * np.cos(t)
    for which, fn, way in ((0, broken, -1), (1, skin, 1)):
        rim = 1 + (0.07 * np.sin(fn(y[-1], z[-1]) * TAU / 23 + 1) + 0.05 * np.sin(2 * t[-1] + fn(y[-1], z[-1]) * 0.13)) / RAD
        P = np.stack([fn(y, z), y * (1 + (rim - 1) * f), z * (1 + (rim - 1) * f)], -1)
        V, T, W, N = sheet(P, np.stack(end_uv(which, y, z), -1), np.stack([0 * y + way, 0 * y, 0 * y], -1))
        N = N.reshape(26, 97, 3)
        N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]
        N[0] = N[0].sum(0)
        parts.append((V, T, W, N.reshape(-1, 3)))
    return parts


def bands(s, seed=35):
    """The colour of the stone at s millimetres along the core: layer upon layer, each with a colour of its own."""
    r = np.random.default_rng(seed)
    kinds = [((0.60, 0.565, 0.485), 0.30, 1.7), ((0.500, 0.430, 0.315), 0.28, 1.9), ((0.385, 0.265, 0.135), 0.17, 1.0), ((0.300, 0.205, 0.115), 0.08, 0.8), ((0.165, 0.098, 0.050), 0.10, 0.42),
             ((0.390, 0.365, 0.320), 0.07, 1.4)]
    at, colour, x, last = [], [], -90.0, -1
    while x < 90:
        k = r.choice(len(kinds), p=[q[1] for q in kinds])
        if k == last:
            continue
        w = kinds[k][2] * np.exp(r.normal(0, 0.55))
        at.append(x)
        colour.append(np.array(kinds[k][0]) * (1 + r.normal(0, 0.07)))
        x, last = x + w, k
    at, colour = np.array(at), np.array(colour)
    i = np.clip(np.searchsorted(at, s) - 1, 1, len(at) - 1)
    k = step(0.0, 0.16, s - at[i])[:, None]                             # each begins sharply on the one below
    return colour[i - 1] * (1 - k) + colour[i] * k


def paint(p, which):
    """Colour, height in mm, roughness and shade at points (n, 3) of the surface. which: 0 round side, 1 broken end, 2 skin."""
    x, y, z = p.T
    n1, n2, n3 = fbm(p, 30, 1), fbm(p, 8, 2), fbm(p, 0.9, 3, 3)
    s = x + 0.115 * y + 0.06 * z + 0.95 * fbm(p, 17, 11, 3) + 0.16 * fbm(p, 2.6, 12, 3)
    old = step(HALF - 27.0, HALF - 35.0, x)
    B = bands(s)
    q = np.stack([s, 0 * s, 0 * s], 1)
    B *= (1 + 0.16 * fbm(q, 0.55, 14, 3) + 0.05 * n2 + 0.05 * n3)[:, None]
    plain = np.array([0.585, 0.560, 0.500]) * (1 + 0.05 * n1 + 0.04 * n2 + 0.05 * fbm(q, 2.2, 15, 2))[:, None]
    C = plain * (1 - old[:, None]) + B * old[:, None]
    glass = step(0.25, 0.60, fbm(p, 2.4, 21, 3) + 0.3 * n2)               # clear crystals
    C = C * (1 - 0.22 * glass[:, None])
    C = C ** 1.10 * 0.80                                                  # wet
    H, R = 0.012 * n3, 0.20 + 0.05 * n2 + 0.04 * glass
    if which == 0:
        a = np.arctan2(y, z) / TAU
        turn = np.mod((x - 2.4 * a) / 2.4 + 0.10 * n1, 1.0)               # the crown went round and round
        groove = np.exp(-((turn - 0.5) / 0.085) ** 2) * np.clip(0.45 + 0.7 * n2 + 0.5 * n1, 0, 1) + 0.45 * np.exp(-((np.mod(3 * turn, 1.0) - 0.5) / 0.15) ** 2) * np.clip(0.35 + n1, 0, 1)
        H = H - 0.075 * groove
        C = C * (1 - 0.20 * groove[:, None])
        streak = fbm(np.stack([x * 1.0, y * 0.16, z * 0.16], 1), 2.2, 31, 4)
        mud = step(0.42, 0.75, streak + 0.35 * n2) + 0.7 * step(0.55, 0.95, groove + 0.5 * n2)   # the grey paste of the drilling, what the water left of it
        mud = np.clip(mud, 0, 1) * 0.62
        C = C * (1 - mud[:, None]) + np.array([0.385, 0.365, 0.325]) * mud[:, None]
        R = R + 0.30 * mud
        lo, hi = x - broken(y, z), skin(y, z) - x
        chip = step(0.30, 0.62, fbm(p, 2.4, 41, 4) + 0.55 * step(2.2, 0.0, np.minimum(lo, hi)) - 0.12)
        H = H - chip * (0.17 + 0.10 * n3)
        C = C * (1 + 0.16 * chip[:, None])
        R = R + 0.16 * chip
        shade = 1 - 0.25 * groove - 0.12 * chip
    else:
        f = cells(p, 1.5, 43)
        H = H + (0.26 if which == 1 else 0.10) * f
        R = R + 0.07 * f
        shade = 0.92 + 0.06 * f
        if which == 2:                                                    # what the lake has left on the wall
            C = C * 0.75 + 0.25 * np.array([0.330, 0.290, 0.225])
            stain = step(0.0, 0.5, n2 + 0.4 * n1) * 0.55
            C = C * (1 - stain[:, None]) + np.array([0.215, 0.170, 0.110]) * stain[:, None]
            R = R + 0.12
    return np.clip(C, 0.01, 0.8), H, np.clip(R, 0.12, 0.9), np.clip(shade, 0, 1)


def png(path, a):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = a.shape[:2]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def pictures():
    row, col = np.meshgrid(np.arange(SIZE) + 0.5, np.arange(SIZE) + 0.5, indexing="ij")
    C, R, O, N = np.full((SIZE, SIZE, 3), 0.4), np.full((SIZE, SIZE), 0.4), np.ones((SIZE, SIZE)), np.zeros((SIZE, SIZE, 3))
    N[..., 2] = 1
    s = SIZE - SIDE
    for which, box in ((0, (0, SIDE, 0, SIZE)), (1, (SIDE, SIZE, 0, s)), (2, (SIDE, SIZE, s, 2 * s))):
        at = np.s_[box[0]:box[1], box[2]:box[3]]
        v, u = row[at], col[at]
        if which == 0:
            x, t = X0 + u / SIZE * (X1 - X0), (v - EDGE) / (SIDE - 2 * EDGE) * TAU
            p, mm = np.stack([x, RAD * np.sin(t), RAD * np.cos(t)], -1), ((X1 - X0) / SIZE, TAU * RAD / (SIDE - 2 * EDGE))
        else:
            y, z = ((u - box[2]) / s * 2 - 1) * DISC, (1 - (v - SIDE) / s * 2) * DISC
            k = np.minimum(1, RAD / np.maximum(np.hypot(y, z), 1e-6))     # beyond the rim the rim's own colour
            p, mm = np.stack([(broken, skin)[which - 1](y * k, z * k), y * k, z * k], -1), (2 * DISC / s, 2 * DISC / s)
        c, h, r, o = paint(p.reshape(-1, 3), which)
        C[at], R[at], O[at] = c.reshape(u.shape + (3,)), r.reshape(u.shape), o.reshape(u.shape)
        gy, gx = np.gradient(h.reshape(u.shape))
        n = np.stack([-gx / mm[0], gy / mm[1], np.ones(u.shape)], -1)     # green up: rows go down
        N[at] = n / np.linalg.norm(n, axis=-1, keepdims=True)
    os.makedirs(OUT, exist_ok=True)
    srgb = np.where(C <= 0.0031308, 12.92 * C, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - 0.055)
    png(os.path.join(OUT, "T_Crypt31_Core_BC.png"), srgb)
    png(os.path.join(OUT, "T_Crypt31_Core_N.png"), N * 0.5 + 0.5)
    png(os.path.join(OUT, "T_Crypt31_Core_ORM.png"), np.stack([O, R, 0 * R], -1))
    print("[TD core] colour %.3f in the middle, roughness %.2f, slope up to %.2f" % (C[:SIDE].mean(), R[:SIDE].mean(), np.percentile(np.hypot(N[..., 0], N[..., 1]), 99.5)))


def main():
    pictures()
    parts = shape()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = np.cumsum([0] + [len(q[0]) for q in parts])
    V, T = np.concatenate([q[0] for q in parts]) * 0.001, np.concatenate([q[1] + k for q, k in zip(parts, o)])
    W, N = np.concatenate([q[2] for q in parts]), np.concatenate([q[3] for q in parts])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    me = bpy.data.meshes.new(NAME)
    me.from_pydata(V.tolist(), [], T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", W[T].astype(np.float32).ravel())
    me.materials.append(bpy.data.materials.new("Core"))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(N[T].reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(NAME, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, NAME + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR", path_mode="STRIP")
    print("[TD core] %s: %d triangles, x %.1f to %.1f mm" % (NAME, len(T), V[:, 0].min() * 1000, V[:, 0].max() * 1000))


if __name__ == "__main__":
    main()
