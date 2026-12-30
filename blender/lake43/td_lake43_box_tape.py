"""THE DROP - 4.3: the tape on the lid of Lena's lunch box, painted again.

  tools\\td model blender/lake43/td_lake43_box_tape.py

It was as black as the rubber is when it comes off the roll, and in his lamp, beside a cream-coloured lid, the taped corner looked cut out of the box. Tape that has been
handled for eighteen months is grey: chalk from her fingers sits in it, the edges of the turns are worn pale and silt lies in the steps between them.
The box is painted by td_lake43_box.py, which needs packages that this laptop does not have. This one needs only Blender's own: it finds the tape's patch by its triangles
(15 steps along the rim, 17 across it) and paints nothing else. It starts from the picture that it kept the first time (*_raw.png), so it can be run again.
"""
import os
import shutil
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(HERE, "export", "lake43")
TRIS = 15 * 17 * 2


def pixels(path, linear):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    if linear:
        a[..., :3] = np.where(a[..., :3] <= 0.04045, a[..., :3] / 12.92, ((a[..., :3] + 0.055) / 1.055) ** 2.4)
    return a


def save(path, a, srgb):
    b = a.copy()
    if srgb:
        c = np.clip(b[..., :3], 0, 1)
        b[..., :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    h, w = b.shape[:2]
    im = bpy.data.images.new("out", w, h, alpha=True, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.clip(b, 0, 1).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()


def patch(fbx, bc):
    """The tape's triangles in the picture: a mask, with four pixels round it for the smaller sizes of the texture."""
    h, w = bc.shape[:2]
    bpy.ops.import_scene.fbx(filepath=fbx)
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    me = ob.data
    me.calc_loop_triangles()
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", T)
    T = T.reshape(-1, 3)
    key = np.round(uv * 16384).astype(np.int64)
    _, ids = np.unique(key[:, 0] * 100000 + key[:, 1], return_inverse=True)
    parent = np.arange(ids.max() + 1)

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in ids[T]:
        parent[root(b)] = root(a)
        parent[root(c)] = root(a)
    isl = np.array([root(a) for a in ids[T[:, 0]]])
    k, n = np.unique(isl, return_counts=True)
    hits = [uv[T[isl == i]].reshape(-1, 2) * [w, h] for i, m in zip(k, n) if m == TRIS]
    dark = [float(bc[tuple(np.clip(u.astype(int), 0, [w - 1, h - 1]).T[::-1])][:, :3].mean()) for u in hits]
    assert hits and min(dark) < 0.03, "no dark patch has %d triangles: %s" % (TRIS, dark)
    u = hits[int(np.argmin(dark))]                                                      # a few others have as many, and none of them is black
    lo, hi = np.floor(u.min(0)).astype(int) - 4, np.ceil(u.max(0)).astype(int) + 4
    return lo, hi


def noise(shape, cell, seed):
    """Smooth value noise between -1 and 1, its cells `cell` pixels wide."""
    rng = np.random.default_rng(seed)
    y, x = np.meshgrid(np.arange(shape[0]) / cell, np.arange(shape[1]) / cell, indexing="ij")
    g = rng.uniform(-1, 1, (int(shape[0] / cell) + 3, int(shape[1] / cell) + 3))
    i, j = y.astype(int), x.astype(int)
    f, e = y - i, x - j
    f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e)
    return (g[i, j] * (1 - f) + g[i + 1, j] * f) * (1 - e) + (g[i, j + 1] * (1 - f) + g[i + 1, j + 1] * f) * e


def fbm(shape, cell, seed, octaves=4):
    return sum(noise(shape, max(cell / 2 ** i, 1.5), seed + i) / 1.8 ** i for i in range(octaves)) / 1.7


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("BC", "ORM"):
        p = os.path.join(OUT, "T_Lake43_Box_%s.png" % name)
        if not os.path.exists(p[:-4] + "_raw.png"):
            shutil.copyfile(p, p[:-4] + "_raw.png")
    bc = pixels(os.path.join(OUT, "T_Lake43_Box_BC_raw.png"), True)
    orm = pixels(os.path.join(OUT, "T_Lake43_Box_ORM_raw.png"), False)
    lo, hi = patch(os.path.join(OUT, "SM_Lake43_Box_Open.fbx"), bc)
    at = (slice(lo[1], hi[1]), slice(lo[0], hi[0]))
    old = bc[at][..., :3].copy()
    shape = old.shape[:2]
    lum = old.mean(-1)
    # what is no tape in that rectangle (the pale plastic of the neighbour) keeps its paint
    tape = 1.0 - sm(0.075, 0.095, lum)
    broad, mid, fine = fbm(shape, 170, 1), fbm(shape, 46, 11), fbm(shape, 7, 21, 3)
    # the old picture has the edge of every turn as a thin line brighter than its surroundings: that is where the worn edge and the silt go
    soft = lum.copy()
    for _ in range(3):
        soft = (soft + np.roll(soft, 6, 0) + np.roll(soft, -6, 0) + np.roll(soft, 6, 1) + np.roll(soft, -6, 1)) / 5
    line = sm(0.0012, 0.0060, lum - soft)
    new = np.array([0.046, 0.045, 0.044], np.float32) * (1 + 0.16 * mid + 0.10 * fine)[..., None]
    chalk = np.clip(0.20 + 0.42 * sm(-0.25, 0.75, broad + 0.55 * mid) + 0.16 * fine, 0, 0.75)
    new += (np.array([0.148, 0.139, 0.118], np.float32) - new) * chalk[..., None]
    worn = np.clip(line * (0.62 + 0.5 * mid), 0, 0.9)
    new += (np.array([0.235, 0.222, 0.190], np.float32) - new) * worn[..., None]
    silt = np.clip(np.roll(line, -4, 0) * (0.55 - 0.5 * mid), 0, 0.8) * (1 - line)
    new += (np.array([0.020, 0.018, 0.015], np.float32) - new) * silt[..., None]
    bc[at][..., :3][...] = old * (1 - tape[..., None]) + new * tape[..., None]
    rough = orm[at][..., 1]
    orm[at][..., 1] = rough * (1 - tape) + np.clip(0.70 + 0.16 * chalk + 0.05 * mid, 0, 0.95) * tape
    save(os.path.join(OUT, "T_Lake43_Box_BC.png"), bc, True)
    save(os.path.join(OUT, "T_Lake43_Box_ORM.png"), orm, False)
    print("[tape] painted", lo, hi, "mean before %.4f, now %.4f" % (lum.mean(), bc[at][..., :3].mean()))


main()
