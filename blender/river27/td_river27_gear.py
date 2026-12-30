"""THE DROP - the small things of mission 2.7 (The River), part B of unreal/Setup/SPEC_M27_TheRiver.md, and the flat grid of its water.
python3 blender/river27/td_river27_gear.py [Water Tag Digits Bolt Staff ...]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here; what hangs on a wall looks along +x in both. The workbench is
blender/garage/td_garage_lib.py, the kit blender/below22/td_below22_kit.py. The rock is another hand's; these textures are called T_River27G_*.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "river27")))
os.environ["TD_KIT_PREFIX"] = "River27G"
for d in ("below22", "under23", "under24", "under25", "under26"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, OTHER = {}, {}
SLOTS = {}                                                           # a part that has a material of its own
for part in ("survey", "camp"):
    if os.path.exists(os.path.join(HERE, "td_river27_%s.py" % part)):
        mod = __import__("td_river27_" + part)
        GROUPS.update(mod.GROUPS)
        OTHER.update(getattr(mod, "OTHER", {}))
        SLOTS.update(getattr(mod, "SLOTS", {}))
K.SLOTS.clear()
K.SLOTS.update(SLOTS)
K.TILES.clear()

if __name__ == "__main__":
    for g in sys.argv[1:] or [*OTHER, *GROUPS]:
        if g in OTHER:
            OTHER[g]()
            continue
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        A.a = np.clip(A.a, 0.0, 1.0)
        K.save(A, g)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M
