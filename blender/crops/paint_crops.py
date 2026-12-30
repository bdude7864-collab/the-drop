#!/usr/bin/env python3
"""Paints stubble and shaved hair on the skins of the built people (td_ue_hair_cards.py writes both out and brings the result back in).
   python3 paint_crops.py <folder>     reads skin_<Name>.png and mask_<Groom>.png, writes painted_<Name>.png
The masks: red and green are the slope of the hair, blue its mass, alpha the single hairs."""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

# who wears what, and in which colours (sRGB): most hairs, and the share of a second colour, grey among brown
WEARS = {
    "Hale": (("Beard_S_Stubble", (74, 52, 36), (120, 92, 66), 0.25, 0.85), ("Hair_S_BuzzCut", (66, 47, 33), (104, 80, 58), 0.25, 1.0)),
    "Osei": (("Beard_S_Stubble", (16, 13, 12), (30, 26, 24), 0.2, 0.9), ("Mustache_S_Stubble", (16, 13, 12), (30, 26, 24), 0.2, 0.9), ("Hair_S_360Waves", (15, 12, 11), (30, 25, 22), 0.2, 1.0)),
    "Theo": (("Hair_S_BaldingStubble", (120, 108, 96), (190, 184, 176), 0.5, 0.95),),
    "Lyle": (("Beard_S_Stubble", (112, 102, 92), (176, 170, 162), 0.5, 0.8), ("Mustache_S_Stubble", (112, 102, 92), (176, 170, 162), 0.5, 0.8)),
    "Gareth": (("Beard_S_Stubble", (78, 58, 42), (120, 98, 76), 0.25, 0.85), ("Mustache_S_Stubble", (78, 58, 42), (120, 98, 76), 0.25, 0.85)),
    "Looter": (("Beard_M_Stubble", (52, 38, 28), (90, 70, 54), 0.25, 0.9), ("Hair_S_BuzzCut", (48, 36, 27), (84, 66, 50), 0.25, 1.0), ("Mustache_M_Stubble", (52, 38, 28), (90, 70, 54), 0.25, 0.9)),
    "Rigger": (("Hair_S_BuzzCut", (60, 46, 34), (100, 80, 60), 0.25, 1.0),),
}


def linear(x):
    x = np.asarray(x, np.float32) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return (np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055) * 255.0 + 0.5).astype(np.uint8)


def blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0


def paint(folder, who, wears):
    skin = Image.open(os.path.join(folder, "skin_%s.png" % who)).convert("RGB")
    out = linear(np.asarray(skin))
    rng = np.random.default_rng(sum(map(ord, who)))
    for name, most, some, share, strength in wears:
        m = np.asarray(Image.open(os.path.join(folder, "mask_%s.png" % name)).convert("RGBA").resize(skin.size, Image.LANCZOS), np.float32) / 255.0
        hair, mass = m[..., 3], m[..., 2]
        # patches of one and of the other colour, as large as a few hairs
        n = np.asarray(Image.fromarray((rng.random((skin.size[1] // 5, skin.size[0] // 5)) * 255).astype(np.uint8)).resize(skin.size, Image.BICUBIC), np.float32) / 255.0
        k = np.clip((share - n) * 6.0 + 0.5, 0.0, 1.0)[..., None]
        colour = linear(most) * (1 - k) + linear(some) * k
        # what stands under and between the hairs is darker: the roots in the skin and the shade of their neighbours
        under = np.clip(blur(np.maximum(hair, 0.6 * mass), 3.0) * 1.35, 0.0, 1.0)[..., None] * (0.62 if "Hair" in name else 0.42) * strength
        out = out * (1 - under) + (0.55 * colour + 0.45 * out * 0.55) * under
        over = np.clip(hair * 1.25, 0.0, 1.0)[..., None] * strength
        out = out * (1 - over) + colour * over
    Image.fromarray(srgb(out)).save(os.path.join(folder, "painted_%s.png" % who))


if __name__ == "__main__":
    where = sys.argv[1]
    for who, wears in WEARS.items():
        if os.path.exists(os.path.join(where, "skin_%s.png" % who)):
            paint(where, who, wears)
            print("painted", who)
