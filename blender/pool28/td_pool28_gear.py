"""THE DROP - the small things of mission 2.8 (Lena's Notes), see unreal/Setup/SPEC_M28_LenasNotes.md.
python3 blender/pool28/td_pool28_gear.py [Bag Note1 Note2 Note3 Shut Label ...]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here. The workbench is
blender/garage/td_garage_lib.py, the kit blender/below22/td_below22_kit.py. The rock is another hand's; these textures are called T_Pool28G_*.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "pool28")))
os.environ["TD_KIT_PREFIX"] = "Pool28G"
for d in ("below22", "under23", "under24", "under25", "under26", "river27"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, OTHER = {}, {}
SLOTS = {}                                                           # a part that has a material of its own
for part in ("notes", "things"):
    if os.path.exists(os.path.join(HERE, "td_pool28_%s.py" % part)):
        mod = __import__("td_pool28_" + part)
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
