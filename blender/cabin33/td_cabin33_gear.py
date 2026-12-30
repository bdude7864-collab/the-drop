"""THE DROP - mission 3.3 "Finding Lena": the surfaces and the things that are painted as a whole, see unreal/Setup/SPEC_M33_FindingLena.md. What is built out of boards and concrete is in td_cabin33_build.py.
python3 blender/cabin33/td_cabin33_gear.py [Wood Tar Paint Zinc Rust Concrete Gravel Inside Small Cloth Map Slate Logs LabelSheet ChalkDigits]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here. The workbench is blender/garage/td_garage_lib.py, the kit
blender/below22/td_below22_kit.py. The textures are called T_Cabin33_*.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cabin33")))
os.environ["TD_KIT_PREFIX"] = "Cabin33"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, SLOTS, SHIFT = {}, {}, {}
for part in ("tiles", "small", "map", "chalk", "logs"):
    if os.path.exists(os.path.join(HERE, "td_cabin33_%s.py" % part)):
        mod = __import__("td_cabin33_" + part)
        GROUPS.update(mod.GROUPS)
        SLOTS.update(getattr(mod, "SLOTS", {}))
        SHIFT.update(getattr(mod, "SHIFT", {}))                   # what is made round the origin and set down elsewhere, or the rays that look for corners would lose their way
K.SLOTS.clear()
K.SLOTS.update(SLOTS)
K.TILES.clear()


def bake(g):
    make, paint, W, H, far, cut = GROUPS[g][:6]
    M = G.Mesh(cut=cut if far else 1e9)
    make(M)
    keep = G.pack
    if far == 0:                                                     # a tile fills its sheet to the last texel
        G.pack = lambda isl, W, H, gutter=0: [i.update(tex=i["UV"] / np.asarray(cut), mmpp=cut[0] / W) for i in isl] and W / cut[0]
    A = G.Atlas(M, W, H, gutter=4, rays=28, far=far or 50, name=g)
    G.pack = keep
    paint(A)
    A.r = np.clip(A.r, 0.05, 1.0)
    A.a = np.clip(A.a, 0.0, 1.0)
    K.save(A, g)
    return A, M


if __name__ == "__main__":
    for g in sys.argv[1:] or [*GROUPS, "LabelSheet", "ChalkDigits"]:
        if g == "LabelSheet":
            __import__("td_cabin33_map").label_sheet(K.OUT)
            continue
        if g == "ChalkDigits":
            __import__("td_cabin33_chalk").digits(K.OUT)
            continue
        A, M = bake(g)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                if o in SHIFT:
                    A.P[np.isin(A.isl, [k for k, i in enumerate(M.isl) if i["obj"] == o])] += np.asarray(SHIFT[o], A.P.dtype)
                K.export(A, o, g)
        if g == "Slate":
            __import__("td_cabin33_chalk").today(A)
        del A, M
