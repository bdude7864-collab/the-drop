"""THE DROP - makes loading pictures from the game's own shots: the title top left, where every loading picture has it, on a corner that is dark enough.

    python tools/td_loading_art.py Street=<shot.png> Road=<shot.png>       writes export/ui/T_TD_Loading_<Name>.png (1920 x 1080)

Bring them in with tools\\td ue unreal/Python/td_ue_loading_screen.py --no-level. The widget (STDLoadingScreen) darkens the edges by itself, keeps this corner on
every shape of screen and writes the place at the bottom left: nothing that matters should be there in the shot.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "pylib"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FONT = os.path.join(ROOT, "TheDrop", "Content", "Slate", "Fonts", "Anton-Regular.ttf")


def title(im):
    a = np.asarray(im, dtype=np.float32) / 255.0
    y, x = np.mgrid[0:H, 0:W]
    corner = np.clip(1.0 - np.hypot(x / 1050.0, y / 520.0), 0.0, 1.0) ** 1.3          # soft, so that nobody sees where it ends
    a *= (1.0 - 0.72 * corner)[..., None]
    rng = np.random.default_rng(3)
    a += rng.uniform(-0.6, 0.6, a.shape) / 255.0                                       # against stripes in dark gradients
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT, 76)
    at = 96
    for letter in "THE DROP":
        d.text((at, 154), letter, font=font, fill=(238, 233, 222), anchor="ls")
        at += d.textlength(letter, font=font) + 6
    d.rectangle([96, 169, 160, 174], fill=(217, 111, 52))
    return im


for one in sys.argv[1:]:
    name, path = one.split("=", 1)
    im = Image.open(path).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    out = os.path.join(ROOT, "export", "ui", "T_TD_Loading_%s.png" % name)
    title(im).save(out)
    print(out, os.path.getsize(out) // 1024, "KB")
