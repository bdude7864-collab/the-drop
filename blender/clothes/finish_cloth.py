"""THE DROP - finishes the painted textures of a garment: takes down the grain that a weave leaves when its threads are finer than the texels (the cloth looks like felt), and brings the folds out.

    tools\\td model blender/clothes/finish_cloth.py export/Priya/Kit/T_Priya_Trousers grain=0.3 folds=1.8 crease=2.6 wear=0.55

<name>_BC, _N and _ORM.png are changed in place; as they were they stay beside them once as <name>_*_raw.png, and every run begins from those. The leg runs along the picture's rows.
grain   how much of the finest detail stays (1 = all of it)
folds   how much deeper the folds that are there become
crease  height of new creases in millimetres: across the leg, most of them over the boot and behind the knee
wear    how much paler a ridge and how much darker a hollow is
mm      millimetres a texel (0.6 for two legs in 2048 texels)
"""
import os
import shutil
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from td_hole_shape import fbm, gnoise, smooth  # noqa: E402


def read(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()


def write(path, a, srgb):
    h, w = a.shape[:2]
    im = bpy.data.images.new("TMP_out", w, h, alpha=True, float_buffer=False)
    im.alpha_mode = "CHANNEL_PACKED"
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32)[::-1].ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    bpy.data.images.remove(im)


def soft(a, r):
    """A mean over a window of about r texels, three times over: close to a bell curve."""
    k = max(1, int(round(r)))
    for _ in range(3):
        for ax in (0, 1):
            p = np.concatenate([np.repeat(np.take(a, [0], ax), k + 1, ax), a, np.repeat(np.take(a, [-1], ax), k, ax)], ax).astype(np.float64)
            c, n = np.cumsum(p, ax), a.shape[ax]
            a = ((np.take(c, range(2 * k + 1, 2 * k + 1 + n), ax) - np.take(c, range(0, n), ax)) / (2 * k + 1)).astype(np.float32)
    return a


def main(base, grain=0.3, folds=1.8, crease=2.6, wear=0.55, mm=0.6):
    pic = {}
    for k in ("BC", "N", "ORM"):
        path, raw = "%s_%s.png" % (base, k), "%s_%s_raw.png" % (base, k)
        if not os.path.exists(raw):
            shutil.copyfile(path, raw)
        pic[k] = read(raw)
    bc, n, orm = pic["BC"], pic["N"], pic["ORM"]
    h, w = bc.shape[:2]
    # the grain: only small differences are taken down, a seam or a zip stays as sharp as it is
    low = soft(bc[..., :3], 3)
    d = bc[..., :3] - low
    keep = smooth(0.05, 0.16, np.abs(d).max(-1))[..., None]
    col = low + d * (grain + (1 - grain) * keep)
    # the folds: slopes of the relief, x along the picture and y down it
    xy = np.clip(n[..., :2] * 2 - 1, -0.98, 0.98)
    s = xy / np.sqrt(np.maximum(1 - (xy ** 2).sum(-1, keepdims=True), 0.04))
    s_low = np.stack([soft(s[..., 0], 2), soft(s[..., 1], 2)], -1)
    fine = s - s_low
    big = s_low * folds
    # new creases: ridges that run across the leg and a little aslant, in patches
    v, u = np.meshgrid(np.arange(h, dtype=np.float32) * mm, np.arange(w, dtype=np.float32) * mm, indexing="ij")
    wx, wy = 16 * fbm(u / 130, v / 130, 3, 3), 16 * fbm(u / 130, v / 130, 4, 3)
    a, b = u + wx + 0.34 * v, v + wy
    r = 1 - np.abs(fbm(a / 46, b / 150, 5, 2))
    r2 = 1 - np.abs(gnoise((u - 0.5 * v + wy) / 19, (v + wx) / 70, 6))
    where = smooth(-0.05, 0.45, fbm(u / 230, v / 170, 7, 2))
    hgt = crease * where * (np.clip(r, 0, 1) ** 5 + 0.22 * np.clip(r2, 0, 1) ** 6)
    hgt = soft(hgt.astype(np.float32), 2)
    dy, dx = np.gradient(hgt, mm)
    big = big + np.stack([-dx, -dy], -1).astype(np.float32)
    long_ = np.sqrt((big ** 2).sum(-1, keepdims=True))
    big = big / (1 + 0.6 * np.maximum(long_ - 0.45, 0))
    out = big + fine * (grain + 0.15)
    k = 1 / np.sqrt(1 + (out ** 2).sum(-1))
    n[..., 0], n[..., 1], n[..., 2] = out[..., 0] * k * 0.5 + 0.5, out[..., 1] * k * 0.5 + 0.5, k * 0.5 + 0.5
    # what stands out is rubbed pale, what lies deep keeps its colour and the dirt
    bend = np.zeros((h, w), np.float32)
    for r_, share in ((3, 0.45), (9, 0.55)):
        sx, sy = soft(big[..., 0], r_), soft(big[..., 1], r_)
        c = np.gradient(sx, axis=1) + np.gradient(sy, axis=0)
        bend += share * c / max(float(np.percentile(np.abs(c), 90)), 1e-6)
    bend = np.clip(bend, -1.6, 1.6)
    up, down = np.clip(bend, 0, None), np.clip(-bend, 0, None)
    grey = col.mean(-1, keepdims=True)
    col = col * (1 + wear * (0.085 * up - 0.145 * down))[..., None]
    col = col + (grey * 1.04 - col) * (0.12 * wear * up)[..., None]
    tone = 1 + wear * 0.055 * fbm(u / 240, v / 200, 8, 3)
    bc[..., :3] = np.clip(col * tone[..., None], 0, 1)
    orm[..., 0] = orm[..., 0] * (1 - 0.30 * wear * np.clip(down, 0, 1))
    orm[..., 1] = np.clip(soft(orm[..., 1], 2) + 0.03 * down - 0.04 * up, 0, 1)
    write(base + "_BC.png", bc, True)
    write(base + "_N.png", n, False)
    write(base + "_ORM.png", orm, False)
    print("[cloth] %s: %d x %d, grain %.2f, folds %.1f, creases %.1f mm" % (os.path.basename(base), w, h, grain, folds, crease), flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    opts = {k: float(v) for k, v in (x.split("=") for x in args if "=" in x)}
    for name in [x for x in args if "=" not in x and not x.endswith(".py")]:
        main(os.path.abspath(name), **opts)