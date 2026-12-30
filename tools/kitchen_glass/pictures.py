"""THE DROP - pictures for the glass of water on Ana's table (needs numpy, Pillow; "around" needs Blender's bpy).

  python3 pictures.py around <render.exr> <around.raw>       Blender's round picture of the kitchen as raw floats for test.cpp
  python3 pictures.py caustic <light.raw> <T_Cut_Caustic_M.png>
  python3 pictures.py look <view.raw> <out.png>              a picture of a view, with roughly the engine's tone curve

The round picture itself, export/cut/tex/T_Cut_Around_HDR.exr, is a render of the set from 6 cm over the glass's foot, without the glass, its water,
its light and the steam: equirectangular, 2048 x 1024, looking north (+Y in Blender), in cd/m2, with the lights of td_ue_kitchen_set.py
(a lamp of x candela is a Blender lamp of 4 pi x watts, a rectangle of light one of pi x). Move the lamp, the table or the glass, and make both again.
"""
import sys

import numpy as np


def load(p):
    f = open(p, "rb")
    w, h = np.fromfile(f, np.int32, 2)
    return np.fromfile(f, np.float32).reshape(h, w, 3)


def around(src, dst):
    import bpy
    im = bpy.data.images.load(src)
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    with open(dst, "wb") as f:
        np.array([w, h], np.int32).tofile(f)
        px.reshape(h, w, im.channels)[::-1, :, :3].astype(np.float32).tofile(f)


def caustic(src, dst):
    """Smooths the grain of the photons, fades to 1 at the border, stores the root of a quarter."""
    from PIL import Image
    a = load(src)
    h, w = a.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    g = np.exp(-2 * (np.pi * 1.1) ** 2 * (fx * fx + fy * fy))
    b = np.stack([np.real(np.fft.ifft2(np.fft.fft2(a[..., i]) * g)) for i in range(3)], -1)
    y, x = np.mgrid[0:h, 0:w] / (h - 1.0)
    e = np.clip(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) / 0.06, 0, 1)
    e = e * e * (3 - 2 * e)
    b = np.clip(1 + (b - 1) * e[..., None], 0, 4)
    Image.fromarray((np.sqrt(b / 4) * 255 + 0.5).astype(np.uint8)).save(dst)


def look(src, dst, ev=5.0):
    from PIL import Image
    x = load(src) / (1.2 * 2 ** ev) * 0.75
    y = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1) ** (1 / 2.2)
    Image.fromarray((y * 255).astype(np.uint8)).save(dst)


if __name__ == "__main__":
    {"around": around, "caustic": caustic, "look": look}[sys.argv[1]](*sys.argv[2:4])
