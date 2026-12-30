"""THE DROP - a boot in gypsum: the print that somebody leaves on a floor where nobody has ever walked. One left sole; the right one is its mirror picture.

  python3 blender/cathedral34/td_print34_tex.py        writes export/cathedral34/T_Cathedral34_Print_N.png and T_Cathedral34_Print_M.png (red: how far pressed, green: the rim that was pushed up, alpha-free)

The picture is 15 cm wide and 36 cm long, the toe is up.
"""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_CATHEDRAL34_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cathedral34")))
os.makedirs(OUT, exist_ok=True)
W, H = 512, 1216
CM = W / 15.0
g = np.random.default_rng(34)
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = (x / CM - 7.5), (36.0 - y / CM) - 18.0                          # cm; toe at Y = +15.5, heel at -15.5


def noise(cell, seed):
    r = np.random.default_rng(seed).normal(size=(int(H / cell) + 3, int(W / cell) + 3)).astype(np.float32)
    return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)


# the outline of the sole: how wide it is on the inner and the outer side at every height
s = np.linspace(-15.6, 15.6, 40)
inner = np.interp(s, (-15.6, -14.5, -11, -6, -1, 5, 9.5, 13, 15.0, 15.6), (0.0, 2.3, 3.5, 3.1, 2.7, 4.3, 5.0, 4.2, 2.0, 0.0))
outer = np.interp(s, (-15.6, -14.5, -11, -6, -1, 5, 9.5, 13, 15.0, 15.6), (0.0, 2.3, 3.5, 3.7, 4.2, 4.9, 4.7, 3.4, 1.2, 0.0))
poly = np.concatenate([np.stack([inner, s], 1), np.stack([-outer, s], 1)[::-1]])
px = np.stack([(poly[:, 0] + 7.5) * CM, (36.0 - (poly[:, 1] + 18.0)) * CM], 1).round().astype(np.int32)
mask = np.zeros((H, W), np.uint8)
cv2.fillPoly(mask, [px], 255, cv2.LINE_AA)
mask = cv2.GaussianBlur(mask, (0, 0), 5)
sole = np.clip((mask.astype(np.float32) / 255 - 0.35) / 0.3, 0, 1)
inside = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / CM

lug = np.zeros((H, W), np.float32)                                     # what of the sole stands out and goes deep
for k in range(-8, 9):                                                 # bars across, bent like a bow
    c = k * 2.05 + 0.4
    if -7.2 < c < -2.6:                                                # under the arch there are none
        continue
    d = np.abs(Y - c - 0.030 * (X * X) * (1 if c > 0 else -1) + 0.10 * noise(60, 50 + k))
    lug = np.maximum(lug, np.clip((0.62 - d) / 0.18, 0, 1) * np.clip((np.abs(X - 0.1) - 0.45) / 0.25, 0, 1))
edge = np.clip((1.25 - inside) / 0.3, 0, 1) * (np.mod(Y + 40.0 + 0.5 * X, 2.05) > 0.55)
lug = np.maximum(lug, cv2.GaussianBlur(edge.astype(np.float32), (0, 0), 3))
star = np.clip((1.5 - np.hypot(X, Y - 7.8)) / 0.2, 0, 1) * np.clip((np.hypot(X, Y - 7.8) - 0.9) / 0.2, 0, 1)
lug = np.maximum(lug, star)
deep = sole * (0.45 + 0.55 * lug) * (0.92 + 0.10 * np.tanh((Y + 4) / 8))
deep *= 1 - 0.55 * np.exp(-((Y + 4.6) / 2.6) ** 2)                     # the arch hardly touches
crumbs = np.clip(noise(5, 7) - 1.1, 0, 1) * sole * 0.45 + np.clip(noise(11, 8) - 1.3, 0, 1) * sole * 0.6
deep = np.clip(deep - crumbs, 0, 1)
rim = np.clip(1 - np.abs(cv2.distanceTransform((mask < 128).astype(np.uint8), cv2.DIST_L2, 5) / CM - 0.45) / 0.75, 0, 1) * (mask < 128) * np.clip(0.55 + 0.5 * noise(34, 9) + 0.4 * noise(13, 10), 0, 1)
height = -deep * 1.0 + rim * 0.38 + 0.03 * noise(3, 11) * np.maximum(sole, rim)
height = cv2.GaussianBlur(height, (0, 0), 1.6)
gx, gy = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) / 8 * CM * 0.55, cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) / 8 * CM * 0.55
n = np.stack([-gx, -gy, np.ones_like(gx)], -1)                         # DirectX: green looks down the picture
n /= np.linalg.norm(n, axis=-1, keepdims=True)
cv2.imwrite(os.path.join(OUT, "T_Cathedral34_Print_N.png"), np.round((n[..., ::-1] * 0.5 + 0.5) * 255).astype(np.uint8))
m = np.stack([np.zeros_like(deep), cv2.GaussianBlur(rim.astype(np.float32), (0, 0), 1.5), cv2.GaussianBlur(np.maximum(deep, 0.25 * sole), (0, 0), 1.2)], -1)
cv2.imwrite(os.path.join(OUT, "T_Cathedral34_Print_M.png"), np.round(np.clip(m, 0, 1) * 255).astype(np.uint8))
print("print: deepest %.2f, rim %.2f" % (deep.max(), rim.max()))
