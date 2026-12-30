"""THE DROP - mission 4.1 "Last Supplies": what goes down the shaft of 3.1 on a rope, the bell, the pull and the board with the code, and the kit that lies on the floor of the crypt.
python3 blender/supplies41/td_supplies41_gear.py [Bags Gas Iron Bell Code Kit Sheet Set Tin]          writes export/supplies41/SM_Supplies41_*.fbx and T_Supplies41_*.png

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here. The workbench is blender/garage/td_garage_lib.py, the kit
blender/below22/td_below22_kit.py. td_supplies41_bags.py has the two bags, _gas.py the cylinders and the bundle, _iron.py the pull, the bell and the board, _kit.py what lies on the floor.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "supplies41")))
os.environ["TD_KIT_PREFIX"] = "Supplies41"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31", "story37"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, SLOTS = {}, {}
for part in ("bags", "gas", "iron", "kit"):
    if os.path.exists(os.path.join(HERE, "td_supplies41_%s.py" % part)):
        mod = __import__("td_supplies41_" + part)
        GROUPS.update(mod.GROUPS)
        SLOTS.update(getattr(mod, "SLOTS", {}))
K.SLOTS.clear()
K.SLOTS.update(SLOTS)
K.TILES.clear()


def main():
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        keep = G.pack
        if len(GROUPS[g]) > 6:                                       # a page that lies in its texture as it is: this says where
            G.pack = GROUPS[g][6]
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        G.pack = keep
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        K.save(A, g)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M


if __name__ == "__main__":
    main()
