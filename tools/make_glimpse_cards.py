# ==========================================================================
#  THE DROP  -  loading-screen creature glimpses: grade the Blender renders
#  (blender/td_glimpse_shots.py) so they read as something half-seen through
#  a head-lamp-lit, high-ISO eye: crushed blacks, grain heaviest in the dark,
#  lens fringing at the edges, vignette, and a darker lower-left for the text.
#
#  python3 tools/make_glimpse_cards.py RENDER_DIR [OUT_DIR]
#  reads TD_Glimpse_<Name>.png, writes T_TD_Loading_Glimpse_<Name>.png
# ==========================================================================
import os, sys
import numpy as np
from PIL import Image, ImageFilter

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "ui")


def grade(img, seed):
    rng = np.random.default_rng(seed)
    img = img.convert("RGB").filter(ImageFilter.GaussianBlur(0.5))
    a = np.asarray(img, np.float32) / 255.0
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    r2 = nx * nx + ny * ny
    for c, sgn in ((0, 1), (2, -1)):                                  # lateral fringing grows to the edges
        sh = (sgn * 2.5 * r2).astype(np.float32)
        cols = np.clip(xx + sh * np.sign(nx), 0, w - 1).astype(int)
        a[..., c] = a[yy, cols, c]
    a = np.clip((a - 0.012) / 0.988, 0, 1) ** 1.06                    # crush the blacks
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 0.5 + 0.5).clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),
                   np.float32) / 255.0 - 0.5
    a += (g * (0.05 + 0.10 * (1 - lum)))[..., None] * np.array([1.0, 0.96, 1.06], np.float32)
    a *= (1 - 0.5 * np.clip(r2 * 0.55, 0, 1))[..., None]                # vignette
    corner = np.clip(1 - ((xx / w) * 1.2 + (1 - yy / h) * 1.6), 0, 1)  # lower-left stays dark for the caption
    a *= (1 - 0.55 * corner)[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


os.makedirs(OUT, exist_ok=True)
for i, name in enumerate(sorted(f for f in os.listdir(SRC) if f.startswith("TD_Glimpse_") and f.endswith(".png"))):
    tag = name[len("TD_Glimpse_"):-4]
    out = os.path.join(OUT, "T_TD_Loading_Glimpse_%s.png" % tag)
    grade(Image.open(os.path.join(SRC, name)), 77 + i).save(out, optimize=True)
    print("wrote", out)
