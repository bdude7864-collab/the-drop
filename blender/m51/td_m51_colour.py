"""THE DROP - the suit that Callum has on in 5.1: the same make and the same twenty years as Theo's, but it was yellow once. What is oxblood in Theo's textures becomes ochre; tape, mud, print
and the pale weave where it is rubbed through stay as they are.  python blender/m51/td_m51_colour.py   (needs tools/pylib)"""
import os
import shutil
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pylib"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402

SRC, OUT = os.path.join(ROOT, "export", "Theo", "Cave"), os.path.join(ROOT, "export", "Callum", "Rope")
OX, OCHRE, DIRT = np.float32([0.1180, 0.0275, 0.0205]), np.float32([0.250, 0.150, 0.042]), np.float32([0.105, 0.078, 0.052])


def linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def coded(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


os.makedirs(OUT, exist_ok=True)
for a, b in (("CaveTop", "SuitTop"), ("CaveLegs", "SuitLegs"), ("CaveBoots", "SuitBoots")):
    for k in ("N", "ORM") + (("BC",) if a == "CaveBoots" else ()):
        shutil.copyfile(os.path.join(SRC, "T_Theo_%s_%s.png" % (a, k)), os.path.join(OUT, "T_Callum_%s_%s.png" % (b, k)))
    if a == "CaveBoots":
        continue
    x = cv2.imread(os.path.join(SRC, "T_Theo_%s_BC.png" % a), cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32) / 255
    c = linear(x)
    lum = c @ np.float32([0.2126, 0.7152, 0.0722])
    red = np.clip((c[..., 0] - 0.5 * (c[..., 1] + c[..., 2])) / np.maximum(c[..., 0], 1e-4), 0, 1)
    m = np.clip((red - 0.46) / 0.22, 0, 1)      # the cloth has more than 0.7 of it, the pale weave and the mud less than 0.5
    m = m * m * (3 - 2 * m)
    ox = OX @ np.float32([0.2126, 0.7152, 0.0722])
    much = np.clip(lum / ox, 0.15, 5.0) ** 0.86                                                         # its lights and darks, but a yellow cloth has less of them than a dark red one
    new = OCHRE * much[..., None]
    # yellow shows what red hides: a grey film in the hollows and along the lower edges
    film = np.clip(0.10 + (1.10 - much) * 0.62, 0.05, 0.55)[..., None]
    new = new * (1 - film) + DIRT * film
    # where it is doubled at knees, elbows and shoulders it was grey, not another red
    rest = np.clip((red - 0.30) / 0.14, 0, 1)[..., None] * 0.80
    grey = c * (1 - rest) + (lum[..., None] * np.float32([1.10, 1.00, 0.80])) * rest
    out = grey * (1 - m[..., None]) + new * m[..., None]
    cv2.imwrite(os.path.join(OUT, "T_Callum_%s_BC.png" % b), (np.clip(coded(out), 0, 1) * 255 + 0.5).astype(np.uint8)[:, :, ::-1])
    print(b, x.shape, "changed %.0f %%" % (100 * m.mean()))
    if "look" in sys.argv:
        new8 = cv2.imread(os.path.join(OUT, "T_Callum_%s_BC.png" % b))
        old8 = cv2.imread(os.path.join(SRC, "T_Theo_%s_BC.png" % a))
        cv2.imwrite(os.path.join(ROOT, "review", "q", "m51_tex_%s.jpg" % b), cv2.resize(np.hstack([old8, new8]), (1300, 650), interpolation=cv2.INTER_AREA))