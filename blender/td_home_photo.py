# ==========================================================================
#  THE DROP  -  the photographed surfaces of the hanging block's flats, instead of the drawn ones of td_home_textures.py
#  Takes scans from Poly Haven (CC0; tools/td_polyhaven.py puts them into source/polyhaven, listed in SOURCES.md there) and makes the
#  textures that blender/td_home_data.py names T_Home_Ph_<name>:
#    ..._BC.png   colour. What is tinted in the game (wood, paint, plaster, cloth) is brought to an even grey-white of the brightness the
#                 drawn texture had, so that every room keeps its colours; the alpha says how much duller (over 0.5) or smoother (under it)
#                 than the surface's own roughness each spot is, from the scan's roughness and from wear
#    ..._N.png    its normal map, OpenGL (+Y), as td_ue_rooms.py expects
#    T_Home_Ph_Grunge_M.png   R broad stains, G runs down the wall, B speckle: patterns out of the plaster scans, with the spread of values
#                 the drawn T_Home_Grunge_M had, so that the shaders' limits still fit
#
#      python blender/td_home_photo.py [<source/polyhaven> <export/home/tex> [<name> ...]]        needs numpy, scipy and Pillow
# ==========================================================================
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = sys.argv[1] if len(sys.argv) > 2 else os.path.join(ROOT, "source", "polyhaven")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "export", "home", "tex")
PICK = sys.argv[3:]
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


# ------------------------------------------------------------------ helpers
def lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


def srgb(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def scan(name, m, size, turn=0):
    """One map of a scan as floats 0..1, size pixels square, turned by quarter turns."""
    f = sorted(glob.glob(os.path.join(SRC, name, "%s_%s_*.jpg" % (name, m))))[0]
    a = np.asarray(Image.open(f).convert("RGB").resize((size, size), Image.LANCZOS), np.float32) / 255.0
    return np.rot90(a, turn).copy()


def normal(name, size, turn=0, strength=1.0):
    """The scan's normal map (DirectX) as OpenGL, turned with the picture."""
    n = scan(name, "nor_dx", size, turn) * 2.0 - 1.0
    x, y, z = n[..., 0], -n[..., 1], n[..., 2]
    for _ in range(turn % 4):                                   # a quarter turn against the clock takes the vectors with it
        x, y = -y, x
    return pack_n(x * strength, y * strength, z)


def pack_n(x, y, z):
    z = np.maximum(z, 0.05)
    k = 1.0 / np.sqrt(x * x + y * y + z * z)
    return np.stack([x * k, y * k, z * k], -1) * 0.5 + 0.5


def blur(a, s):
    return ndi.gaussian_filter(a, (s, s) + (0,) * (a.ndim - 2), mode="wrap")


def zed(a):
    return (a - a.mean()) / (a.std() + 1e-6)


def lum(a):
    return a @ LUM


def neutral(c, mean, contrast=1.0, hue=0.35, even=0.5, wide=0.12):
    """A scan's linear colour as a multiplier: its brightness about `mean`, its hue mostly gone, its widest light and dark evened out."""
    l = lum(c)
    size = l.shape[0]
    low = blur(l, size * wide)
    l2 = l / (low / low.mean()) ** even
    r = np.maximum(l2 / l2.mean(), 0.02) ** contrast
    h = (c / np.maximum(l, 1e-4)[..., None])
    h = (h / h.mean((0, 1))) ** hue
    out = r[..., None] * h
    out = out / lum(out).mean() * mean
    return np.minimum(out, 1.0)


def toned(c, mean, sat=1.0, even=0.4):
    """A scan's own colour at another brightness; mean: linear brightness."""
    l = lum(c)
    low = blur(l, l.shape[0] * 0.12)
    c = c / ((low / low.mean()) ** even)[..., None]
    l = lum(c)[..., None]
    c = l + (c - l) * sat
    return np.clip(c / lum(c).mean() * mean, 0.0, 1.0)


def scuffs(size, n, seed, long=0.10, width=1.0, bunch=9):
    """Scratches of furniture and shoes: thin, slightly bent, in bunches, wrapped round the edges. 0..1"""
    r = np.random.default_rng(seed)
    k = 2
    im = Image.new("L", (size * k, size * k), 0)
    d = ImageDraw.Draw(im)
    for _ in range(max(1, n // bunch)):
        cx, cy, a = r.random() * size * k, r.random() * size * k, r.random() * np.pi
        for _ in range(int(r.integers(1, 2 * bunch))):
            x, y = cx + r.normal() * size * k * 0.03, cy + r.normal() * size * k * 0.03
            b, l = a + r.normal() * 0.18, size * k * long * (0.2 + r.random() ** 2)
            bend = r.normal() * 0.35
            pts = [(x + np.cos(b + bend * t) * l * (t - 0.5), y + np.sin(b + bend * t) * l * (t - 0.5)) for t in np.linspace(0, 1, 9)]
            v = int(60 + 195 * r.random())
            for ox in (-size * k, 0, size * k):
                for oy in (-size * k, 0, size * k):
                    d.line([(px + ox, py + oy) for px, py in pts], fill=v, width=max(1, int(round(width * k * (0.5 + r.random())))))
    return np.asarray(im.resize((size, size), Image.LANCZOS), np.float32) / 255.0


def dull(rough, amount=0.13, patches=None, patch=0.0, marks=None, mark=0.0):
    """The alpha: 0.5 is the surface's own roughness."""
    a = 0.5 + amount * np.clip(zed(rough), -3, 3)
    if patches is not None:
        a = a + patch * np.clip(zed(patches), -2.2, 2.2)
    if marks is not None:
        a = a + mark * marks
    return np.clip(a, 0.03, 0.95)                                # 1.0 is kept for "no roughness here"


def fit(a, like):
    """a with the values of `like` in a's own order, so that its spread is the same."""
    o = np.argsort(a, axis=None, kind="stable")
    v = np.sort(like, axis=None)
    if v.size != a.size:
        v = np.interp(np.linspace(0, 1, a.size), np.linspace(0, 1, v.size), v)
    out = np.empty(a.size, np.float32)
    out[o] = v
    return out.reshape(a.shape)


def save(name, rgb, alpha=None):
    a = (np.clip(rgb, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    if alpha is not None:
        a = np.dstack([a, (alpha * 255.0 + 0.5).astype(np.uint8)])
    p = os.path.join(OUT, "T_Home_Ph_" + name + ".png")
    Image.fromarray(a).save(p, optimize=False, compress_level=6)
    print("%-22s %4d  mean %s  %5.1f MB" % (name, a.shape[0], a.reshape(-1, a.shape[2]).mean(0).round(0), os.path.getsize(p) / 1e6), flush=True)


# ------------------------------------------------------------------ the surfaces
def stains(size):
    """Broad soft patches out of a scan of a stained plaster wall."""
    l = lum(lin(scan("white_plaster_02", "diff", size)))
    return blur(l, size / 170.0) - blur(l, size / 5.0)


def laminate():
    s = 2048
    c = lin(scan("laminate_floor_02", "diff", s, 1))
    st = stains(s)
    w = np.clip(zed(st) * 0.5, 0, 1)                             # where feet and mops have dulled it, it is a little greyer too
    sc = scuffs(s, 420, 5, 0.09, 0.9)
    out = toned(c, 0.165, 0.92)
    out = out * (1.0 - 0.16 * w)[..., None]
    out = out + (np.array([0.40, 0.36, 0.30]) - out) * (0.20 * sc)[..., None]
    save("Laminate_BC", srgb(out), dull(scan("laminate_floor_02", "arm", s, 1)[..., 1], 0.09, st, 0.17, sc, 0.30))
    save("Laminate_N", normal("laminate_floor_02", s, 1, 1.2))


def boards():
    s = 2048
    c = lin(scan("wood_floor_worn", "diff", s, 1))
    st, sc = stains(s), scuffs(s, 520, 8, 0.07, 1.0)
    out = toned(c, 0.21, 0.70)
    out = out * (1.0 - 0.22 * np.clip(zed(st) * 0.5, 0, 1))[..., None]
    out = out + (np.array([0.42, 0.37, 0.30]) - out) * (0.22 * sc)[..., None]
    save("Boards_BC", srgb(out), dull(scan("wood_floor_worn", "arm", s, 1)[..., 1], 0.12, st, 0.15, sc, 0.25))
    save("Boards_N", normal("wood_floor_worn", s, 1, 1.1))


def herringbone():
    s = 2048
    c = lin(scan("herringbone_parquet", "diff", s))
    st, sc = stains(s), scuffs(s, 600, 12, 0.05, 0.8)
    out = toned(c, 0.12, 0.9)
    out = out + (np.array([0.36, 0.30, 0.23]) - out) * (0.20 * sc)[..., None]
    save("Herringbone_BC", srgb(out), dull(scan("herringbone_parquet", "arm", s)[..., 1], 0.10, st, 0.17, sc, 0.28))
    save("Herringbone_N", normal("herringbone_parquet", s, 0, 1.0))


def veneer(name, src, turn, contrast):
    s = 2048
    c = lin(scan(src, "diff", s, turn))
    st, sc = stains(s), scuffs(s, 260, 21 + turn, 0.12, 0.7)
    save(name + "_BC", srgb(neutral(c, 0.70, contrast, 0.35)), dull(scan(src, "arm", s, turn)[..., 1], 0.10, st, 0.14, sc, 0.25))
    save(name + "_N", normal(src, s, turn, 1.0))


def wall():
    s = 2048
    c = lin(scan("painted_plaster_wall", "diff", s))
    save("Wall_BC", srgb(neutral(c, 0.68, 1.0, 0.5, 0.35)), dull(scan("painted_plaster_wall", "arm", s)[..., 1], 0.10, stains(s), 0.06))
    save("Wall_N", normal("painted_plaster_wall", s, 0, 1.2))


def paper():
    """The faint tooth of paper and roller paint, for wallpapers."""
    save("Paper_N", normal("beige_wall_001", 1024, 0, 1.3))


def smudge():
    """Painted wood, enamel, plastic: next to nothing in the colour, a good deal in the shine: wiped, touched, scratched."""
    s = 2048
    c = lum(lin(scan("beige_wall_001", "diff", s)))
    p = lum(lin(scan("white_plaster_02", "diff", s)))
    st, sc = stains(s), scuffs(s, 380, 33, 0.10, 0.7)
    l = 1.0 + 0.030 * np.clip(zed(c - blur(c, 12)), -3, 3) + 0.050 * np.clip(zed(st), -2.5, 2.0) + 0.020 * np.clip(zed(p - blur(p, 5)), -3, 1.5) - 0.06 * sc
    tint = np.array([1.0, 0.985, 0.955]) ** np.clip(-zed(st), 0, 2)[..., None]
    out = np.clip(l, 0.3, 1.3)[..., None] * tint
    save("Smudge_BC", srgb(np.minimum(out / lum(out).mean() * 0.69, 1.0)), dull(scan("beige_wall_001", "arm", s)[..., 1], 0.06, st, 0.17, sc, 0.33))


def plaster():
    s = 2048
    c = lin(scan("white_plaster_02", "diff", s))
    n = neutral(c, 0.40, 1.25, 0.25, 0.4)
    save("Plaster_BC", srgb(n * np.array([1.10, 0.985, 0.86])), dull(scan("white_plaster_02", "arm", s)[..., 1], 0.12))      # gypsum: a little pink
    save("Plaster_N", normal("white_plaster_02", s, 0, 1.4))


def concrete():
    s = 2048
    c = lin(scan("concrete_wall_008", "diff", s))
    save("Concrete_BC", srgb(neutral(c, 0.42, 1.35, 0.5, 0.3)), dull(scan("concrete_wall_008", "arm", s)[..., 1], 0.12, stains(s), 0.06))
    save("Concrete_N", normal("concrete_wall_008", s, 0, 1.3))


def fracture():
    """The core of broken concrete: the relief of hacked concrete, with the stones of an aggregate showing."""
    s = 2048
    a = lin(scan("rough_concrete", "diff", s))
    g = lin(scan("gravel_embedded_concrete_02", "diff", s))
    core = neutral(a, 1.0, 1.15, 0.6, 0.6)
    l = lum(g)
    stone = np.clip((blur(l, 10) - l) / l.std() * 0.9, 0.0, 1.0)
    out = core * 0.30 * np.array([1.03, 1.0, 0.93]) * (1.0 - 0.55 * stone)[..., None]
    big = lum(lin(scan("tarred_gravel", "diff", s)))
    chips = np.clip((big - blur(big, 14)) / big.std() * 0.55 - 0.5, 0, 1)                    # pale chips of limestone
    out = out + (np.array([0.50, 0.47, 0.41]) - out) * (0.7 * chips)[..., None]
    save("Fracture_BC", srgb(out), dull(scan("rough_concrete", "arm", s)[..., 1], 0.10))
    save("Fracture_N", normal("rough_concrete", s, 0, 1.25))


def cloth(name, src, mean, contrast, size=1024, strength=1.0, hue=0.0):
    c = lin(scan(src, "diff", size))
    save(name + "_BC", srgb(neutral(c, mean, contrast, hue, 0.8)), dull(scan(src, "arm", size)[..., 1], 0.10))
    save(name + "_N", normal(src, size, 0, strength))


def carpet():
    s = 1024
    c = lin(scan("dirty_carpet", "diff", s))
    l = lum(c)
    row = ndi.gaussian_filter1d(l.mean(1), 6, mode="wrap")                                       # its yellow threads run across: take the rows' own brightness out
    l = l / (row / row.mean())[:, None]
    out = (np.maximum(l / l.mean(), 0.03) ** 0.75)
    out = np.minimum(out / out.mean() * 0.36, 1.0)
    save("Carpet_BC", srgb(np.repeat(out[..., None], 3, 2)), dull(scan("dirty_carpet", "arm", s)[..., 1], 0.08))
    save("Carpet_N", normal("dirty_carpet", s, 0, 1.0))


def leather():
    s = 1024
    f = lambda a: seamless(a, 0.395, 0.03)
    c = f(lin(scan("fabric_leather_02", "diff", s)))
    r = f(scan("fabric_leather_02", "arm", s))[..., 1]
    n = f(scan("fabric_leather_02", "nor_dx", s)) * 2 - 1
    save("Leather_BC", srgb(neutral(c, 0.66, 1.1, 0.3, 0.3)), dull(r, 0.15))
    save("Leather_N", pack_n(n[..., 0] * 1.2, -n[..., 1] * 1.2, n[..., 2]))


def seamless(a, at, w):
    """Covers a seam that runs down the picture at x = at with what lies beside it."""
    s = a.shape[1]
    x = (np.arange(s) / s - at + 0.5) % 1.0 - 0.5
    k = np.clip(1.5 - np.abs(x) / w, 0, 1)[None, :, None]
    return a * (1 - k) + np.roll(a, int(s * 0.31), 1) * k


def grunge():
    s = 2048
    old = np.asarray(Image.open(os.path.join(ROOT, "export", "home", "tex", "T_Home_Grunge_M.png") if os.path.exists(os.path.join(ROOT, "export", "home", "tex", "T_Home_Grunge_M.png"))
                                else os.path.join(OUT, "T_Home_Grunge_M.png")).convert("RGB"), np.float32) / 255.0
    p = lum(lin(scan("white_plaster_02", "diff", s)))
    w = lum(lin(scan("painted_plaster_wall", "diff", s)))
    broad = zed(blur(p, 34) - blur(p, 420)) + 0.7 * zed(blur(w, 28) - blur(w, 300)) + 0.10 * zed(blur(p, 1.5) - blur(p, 12))      # soft: on a white door a hard-edged stain reads as mud
    runs = zed(ndi.gaussian_filter(w - blur(w, 60), (70, 2.0), mode="wrap")) + 0.35 * zed(ndi.gaussian_filter(p - blur(p, 30), (26, 1.0), mode="wrap"))
    speck = zed(blur(p, 1.2) - blur(p, 14)) + 0.5 * zed(blur(w, 1.0) - blur(w, 9))
    save("Grunge_M", np.dstack([fit(broad, old[..., 0]), fit(runs, old[..., 1]), fit(speck, old[..., 2])]))


ALL = {
    "Laminate": laminate, "Boards": boards, "Herringbone": herringbone,
    "Oak": lambda: veneer("Oak", "oak_veneer_01", 0, 1.5), "Teak": lambda: veneer("Teak", "teak_veneer", 1, 1.25),
    "Wall": wall, "Paper": paper, "Smudge": smudge, "Plaster": plaster, "Concrete": concrete, "Fracture": fracture,
    "Hessian": lambda: cloth("Hessian", "hessian_380", 0.60, 1.3), "Linen": lambda: cloth("Linen", "rough_linen", 0.66, 1.3),
    "Terry": lambda: cloth("Terry", "terry_cloth", 0.55, 0.9), "Carpet": carpet, "Leather": leather, "Grunge": grunge,
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, fn in ALL.items():
        if not PICK or k in PICK:
            fn()
