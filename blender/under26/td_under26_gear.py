"""THE DROP - the pump and the small things of mission 2.6 (Flood Pulse), part B of unreal/Setup/SPEC_M26_FloodPulse.md.
python3 blender/under26/td_under26_gear.py [Water Ladder Bags Pump ...]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y, north in this mission, is -y here. The workbench is blender/garage/td_garage_lib.py,
the kit blender/below22/td_below22_kit.py. The rock and the timber beside it are another hand's; these textures are called T_Under26G_*. What the water has done to a thing today is not in them: the material
function MF_Under26_Water lays that on in the engine.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under26")))
os.environ["TD_KIT_PREFIX"] = "Under26G"
for d in ("below22", "under23", "under24", "under25"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, OTHER = {}, {}
for part in ("bags", "pump", "small"):
    if os.path.exists(os.path.join(HERE, "td_under26_%s.py" % part)):
        mod = __import__("td_under26_" + part)
        GROUPS.update(mod.GROUPS)
        OTHER.update(getattr(mod, "OTHER", {}))                      # decals and flat grids: they need no sheet
K.SLOTS.clear()
K.TILES.clear()
for part in ("bags", "pump", "small"):
    if "td_under26_" + part in sys.modules:
        K.TILES.update(getattr(sys.modules["td_under26_" + part], "TILES", {}))

if __name__ == "__main__":
    for g in sys.argv[1:] or [*OTHER, *GROUPS]:
        if g in OTHER:
            OTHER[g]()
            continue
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        A = G.Atlas(M, W, H, gutter=3 if W * H > 9e6 else 4, rays=32, far=far, name=g)
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        clear = (A.a < 0.999).any()
        A.a = np.clip(A.a, 0.0, 1.0)
        K.save(A, g, alpha=clear)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M
