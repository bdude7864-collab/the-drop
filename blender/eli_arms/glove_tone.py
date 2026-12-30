"""Second pass over the gloves' colour: the photographed leather brought a net of pale lines that read as cracks a hand's breadth from the eye.
Pale lines go back to the leather around them, the hide loses its orange, and the grey-black of aluminium and wet rope lies where the hands work."""
import sys
import cv2
import numpy as np


def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(h, w, cell, rng, octaves=3):
    o = np.zeros((h, w), np.float32); a = 1.0
    for _ in range(octaves):
        o += a * cv2.resize(rng.normal(size=(int(h / cell) + 3, int(w / cell) + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); a *= 0.55; cell = max(2.0, cell / 2.1)
    return o / o.std()


def tone(bc, orm, seed=5, lines=0.88):
    c = lin(bc[..., ::-1].astype(np.float32) / 255); h, w = c.shape[:2]; rng = np.random.default_rng(seed)
    leather = sstep(0.10, 0.22, cv2.GaussianBlur(c[..., 0], (0, 0), 14) - 0.3 * cv2.GaussianBlur(c[..., 2], (0, 0), 14))        # not the webbing, not the rubber
    for r, k in ((9, lines), (3.0, lines * 0.6)):                                                                              # long lines first, then what is left of the thin ones
        m = cv2.GaussianBlur(c, (0, 0), r); g = c.mean(2) / np.maximum(m.mean(2), 1e-4); over = np.maximum(g - 1.06, 0)
        c = c * (1 - (k * over / np.maximum(g, 1e-4) * leather)[..., None])
    m = cv2.GaussianBlur(c, (0, 0), 7)                                                                                         # the photograph's mottling, softer
    q = np.clip(c / np.maximum(m, 1e-4), 0.2, 3.0) ** 0.62; c = c * (1 - leather[..., None]) + m * q * leather[..., None]
    rough = orm[..., 1].astype(np.float32) / 255 if orm.shape[2] == 3 else orm.astype(np.float32) / 255
    held = sstep(0.60, 0.44, cv2.GaussianBlur(rough, (0, 0), 5)) * leather
    big, mid, fine = noise(h, w, 420, rng), noise(h, w, 110, rng), noise(h, w, 16, rng)
    g = (c @ np.float32([0.30, 0.59, 0.11]))[..., None]
    c = g + (c - g) * (1 - 0.22 * leather[..., None]); c *= 1 - leather[..., None] * np.float32([0.05, 0.04, 0.10]); c *= (1 - leather * (0.20 + 0.07 * np.tanh(big)))[..., None]
    grime = np.clip(0.62 * held * sstep(-1.2, 0.9, mid + 0.35 * fine) + 0.30 * sstep(0.2, 1.7, 0.7 * big + 0.6 * mid + 0.3 * fine), 0, 0.72) * leather
    c = c * (1 - grime[..., None]) + np.float32([0.050, 0.044, 0.038]) * (0.75 + 0.35 * g / max(float(g.mean()), 1e-4)) * grime[..., None]
    return (srgb(c) * 255).round().astype(np.uint8)[..., ::-1]


if __name__ == "__main__":
    src, orm, dst = sys.argv[1:4]
    a = cv2.imread(src); b = tone(a, cv2.imread(orm)[..., ::-1]); cv2.imwrite(dst, b, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    s = lambda q: cv2.resize(q, (1000, 1000), interpolation=cv2.INTER_AREA); z = (slice(700, 1300), slice(500, 1100)); y = (slice(1000, 1600), slice(2700, 3300))
    cv2.imwrite("/tmp/sh/gl.jpg", np.vstack([np.hstack([s(a[z]), s(b[z])]), np.hstack([s(a[y]), s(b[y])])]), [1, 88])
