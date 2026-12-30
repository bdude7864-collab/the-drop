"""Mission 4.2, the bank: the stone at the edge on which Eli puts the lamp.

td_sump42_bank.py made it as a block with six straight sides and a top as level as a table. With a lamp on it, it was a cream-coloured
hexagon cut out of paper. A stone the size of a tray that a river has turned over a few times has lost its corners, one side of it has
come off along a bed, its top is uneven, and the light of a lamp that stands on it runs over all that at a flat angle. Only this one
stone is changed, straight in the exported file; it stays level where the lamp stands, and within what a foot meets there.

  blender -b --factory-startup -P blender/sump42/td_sump42_lampstone.py -- [--dry] [picture.png]
  tools\\td ue unreal/Python/td_ue_sump42_rock.py --tag "[TD sump42]" --no-level --env TD_SUMP42=Bank

It can run again on its own result: what it finds is made round once more, so take a fresh export from td_sump42_bank.py first.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "river27")]
import td_fbx  # noqa: E402

PATH = os.path.normpath(os.path.join(HERE, "..", "..", "export", "sump42", "SM_Sump42_Bank.fbx"))
SLAB = np.array([-0.45, 1.15, 0.14])                                 # as in td_sump42_bank.py, with Blender's y: its middle, and how high its top is


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(P, size, seed):                                            # as in td_river27_mudline.py: smooth, between -1 and 1
    p = P / size + seed * 17.31
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        c = i + o
        h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
        h = ((h ^ h >> 15) * 2246822519) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 3266489917) & 0xFFFFFFFF
        out = out + ((h ^ h >> 16) & 0xFFFFFFFF) / 0xFFFFFFFF * np.prod(np.where(o, f, 1 - f), 1)
    return 2 * out - 1


def the_stone(V, T):
    """The corners of the stone: of all that hangs together near the place, the part that lies right under the lamp."""
    near = np.hypot(V[:, 0] - SLAB[0], V[:, 1] - SLAB[1]) < 0.42
    t = T[near[T].all(1)]
    label = np.arange(len(V))
    while True:
        low = label[t].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, t[:, k], low)
        if (new == label).all():
            break
        label = new
    top = near & (np.hypot(V[:, 0] - SLAB[0], V[:, 1] - SLAB[1]) < 0.09) & (np.abs(V[:, 2] - SLAB[2]) < 0.012)
    names, many = np.unique(label[top], return_counts=True)
    return near & (label == names[many.argmax()])


def shape(P):
    """P: from the middle of its top, metres."""
    a, r = np.arctan2(P[:, 1], P[:, 0]), np.hypot(P[:, 0], P[:, 1])
    n = 96
    b = ((a + math.pi) / (2 * math.pi) * n).astype(int) % n
    was = np.zeros(n)
    np.maximum.at(was, b, r)
    was = np.array([was[[(k + j) % n for j in (-1, 0, 1)]].max() for k in range(n)])
    x = (a + math.pi) / (2 * math.pi) * n - 0.5
    i = np.floor(x).astype(int)
    rim = was[i % n] * (1 - (x - i)) + was[(i + 1) % n] * (x - i)
    q = np.clip(r / rim, 0, 1)
    # an egg with a flat side and a dent, never wider than the block was
    egg = 0.268 / np.sqrt((np.cos(a - 0.15) / 1.0) ** 2 + (np.sin(a - 0.15) / 0.78) ** 2)
    egg *= 1 + 0.050 * np.cos(2 * a + 1.3) + 0.045 * np.cos(3 * a + 0.4) + 0.028 * np.cos(5 * a + 2.1) + 0.018 * np.cos(8 * a + 0.7)
    egg *= 1 + 0.030 * noise(np.stack([np.cos(a), np.sin(a), 0 * a], 1) * 0.3, 0.07, 3)
    egg = np.minimum(egg, rim + 0.012)
    out = P.copy()
    out[:, 0], out[:, 1] = np.cos(a) * q * egg, np.sin(a) * q * egg
    up = sm(-0.075, -0.015, P[:, 2])                                 # the underside stays as it is
    flat = np.stack([out[:, 0], out[:, 1], 0 * a], 1)
    free = sm(0.20, 0.46, q)                                         # where the lamp stands it is level
    z = free * (0.0085 * noise(flat, 0.115, 11) + 0.0052 * noise(flat, 0.047, 12) + 0.0024 * noise(flat, 0.024, 13))
    z = z - 0.034 * sm(0.52, 1.02, q) ** 1.5                         # the rim is worn away
    # on one side a bed of it has come off: a step as high as a thumb is wide, with a crooked edge
    off = flat[:, 0] * math.cos(-2.3) + flat[:, 1] * math.sin(-2.3)
    z = z - 0.021 * sm(0.118, 0.134, off + 0.020 * noise(flat, 0.09, 21) + 0.007 * noise(flat, 0.03, 22))
    off = flat[:, 0] * math.cos(0.7) + flat[:, 1] * math.sin(0.7)
    z = z - 0.009 * sm(0.150, 0.162, off + 0.022 * noise(flat, 0.08, 31))
    # a few pits, as raindrops leave them in mud, but older
    pit = noise(flat, 0.031, 41)
    z = z - 0.0045 * free * sm(0.52, 0.80, pit)
    out[:, 2] = P[:, 2] + up * z
    return out, q


def uv_layer(g, k):
    return [e for e in g.elems if e.id == b"LayerElementUV"][k]


def main():
    root, version, g = td_fbx.read(PATH)
    V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    on = the_stone(V, T)
    mine = on[T].all(1)
    P = V[on] - SLAB
    new, q = shape(P)
    V2 = V.copy()
    V2[on] = new + SLAB
    # normals of the new shape, round over the edges
    t = T[mine]
    f = np.cross(V2[t[:, 1]] - V2[t[:, 0]], V2[t[:, 2]] - V2[t[:, 0]])
    N = np.stack([np.bincount(t.ravel(), np.repeat(f[:, k], 3), len(V)) for k in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    corners = np.repeat(mine, 3)
    n_old, ni = td_fbx.get(g, b"Normals", 3, b"LayerElementNormal").astype(float), td_fbx.get(g, b"NormalsIndex", 0, b"LayerElementNormal").copy()
    side = np.sign((n_old[ni[corners]] * N[T.ravel()[corners]]).sum(1).mean())
    n_new = np.vstack([n_old, N[T.ravel()[corners]] * side])
    ni[corners] = len(n_old) + np.arange(corners.sum())
    print("[TD lampstone] %d corners of %d, %d triangles; %.2f x %.2f m, top from %.3f to %.3f; its faces look %s" % (
        on.sum(), len(V), mine.sum(), np.ptp(new[:, 0]), np.ptp(new[:, 1]), V2[on][:, 2].min(), V2[on][:, 2].max(), "out" if side > 0 else "in, by the file's own rule"))
    # what kind of stone (UV 1, the second number, turned round): greyer than the pebbles, in clouds
    e = uv_layer(g, 1)
    uv, ix = np.array(td_fbx.kid(e, b"UV").props[0]).reshape(-1, 2), np.array(td_fbx.kid(e, b"UVIndex").props[0])
    was = 1.0 - uv[ix[corners], 1]
    print("[TD lampstone] kind %.2f to %.2f before" % (was.min(), was.max()))
    kind = 1.40 + 0.085 * noise(V2, 0.09, 51)[T.ravel()[corners]]
    more = np.stack([uv[ix[corners], 0], 1.0 - kind], 1)
    ix = ix.copy()
    ix[corners] = len(uv) + np.arange(corners.sum())
    if "--dry" not in sys.argv:
        td_fbx.put(g, b"Vertices", V2)
        td_fbx.put(g, b"Normals", n_new, b"LayerElementNormal")
        td_fbx.put(g, b"NormalsIndex", ni, b"LayerElementNormal")
        td_fbx.put(e, b"UV", np.vstack([uv, more]))
        td_fbx.put(e, b"UVIndex", ix)
        # hollow or open: darker at the rim and where the bed has come off
        c, ci = td_fbx.get(g, b"Colors", 4, b"LayerElementColor"), td_fbx.get(g, b"ColorIndex", 0, b"LayerElementColor")
        rim = np.zeros(len(V))
        rim[on] = q
        k = c[ci[corners]].copy()
        k[:, 0] = np.clip(k[:, 0] * (0.86 - 0.36 * sm(0.70, 1.0, rim[T.ravel()[corners]])) * (1 + 0.16 * noise(V2, 0.055, 61)[T.ravel()[corners]]), 0.05, 1)
        ci = ci.copy()
        ci[corners] = len(c) + np.arange(corners.sum())
        td_fbx.put(g, b"Colors", np.vstack([c, k]), b"LayerElementColor")
        td_fbx.put(g, b"ColorIndex", ci, b"LayerElementColor")
        td_fbx.write(PATH, root, version)
        print("[TD lampstone] written")
    out = [a for a in sys.argv if a.endswith(".png")]
    if out:
        sys.path.insert(0, os.path.join(HERE, "..", "eli_arms"))
        import bpy
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
        idx = np.full(len(V), -1)
        idx[on] = np.arange(on.sum())
        me = bpy.data.meshes.new("s")
        me.from_pydata(V2[on].tolist(), [], (idx[t] if side > 0 else idx[t][:, ::-1]).tolist())
        me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
        m = bpy.data.materials.new("m")
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.16, 0.15, 0.135, 1), 0.8
        me.materials.append(m)
        s = bpy.context.scene
        s.collection.objects.link(bpy.data.objects.new("s", me))
        l = bpy.data.lights.new("k", "POINT")
        l.energy, l.shadow_soft_size, l.color = 2.2, 0.03, (1.0, 0.62, 0.30)
        lo = bpy.data.objects.new("k", l)
        lo.location = SLAB + [0, 0, 0.13]
        s.collection.objects.link(lo)
        cam = bpy.data.cameras.new("c")
        cam.lens = 50
        co = bpy.data.objects.new("c", cam)
        co.location = SLAB + [-1.0, 0.25, 0.9]
        from mathutils import Vector
        co.rotation_euler = (Vector(SLAB) - co.location).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(co)
        s.camera = co
        s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 24, True
        s.render.resolution_x, s.render.resolution_y, s.render.filepath = 900, 600, out[0]
        bpy.ops.render.render(write_still=True)


main()
