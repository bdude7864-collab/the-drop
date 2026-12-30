# ==========================================================================
#  THE DROP  -  mission 1.1: where every piece of the Graybridge bridge goes.
#
#      python td_bridge_layout.py          (or blender -b -P; runs anywhere, no Blender needed)
#
#  Writes export/bridge/TD_Bridge_Layout.json: {"lamps": [[x, y, z] of every lantern], "batches": {mesh: [[x, y, z, yaw, pitch, scale_z],
#  ...]}} in Blender metres and degrees (yaw in Blender's turning sense; pitch is how far the piece's +X points up). unreal/Python/td_ue_graybridge.py places it, blender/td_bridge_preview.py shows it.
#  Panel points are every 6 m; the diagonals' feet are on the even ones (x 0, 12, 24 ...), their heads on the odd ones,
#  as in the grey-box. On the far side (-Y) every truss piece is turned half round.
# ==========================================================================
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_GB_OUT") or os.path.normpath(os.path.join(HERE, "..", "export", "bridge"))
PANEL = 6.0
TRUSS_Y = 9.6
DECK, WALK = 30.0, 30.18
N0, N1 = -13, 50            # panels: from x -78 (behind the near tower) to x 300, out over Low Bank
TOWER_X, MID_X, CABLE_TOP, CABLE_LOW = -63.0, 60.0, 78.0, 32.0
LAMPS_FAR = [-45.0 + 30.0 * k for k in range(12)]           # their heads hang over the lanes, 1.72 m in from the column
LAMPS_NEAR = [-31.2 + 30.0 * k for k in range(11)]
# British: traffic keeps left, so the lanes towards Low Bank (+X) are on Eli's side (+Y). His crew have closed the nearside one of the
# two for the van: a taper of cones for what comes from -X, a line along the lane line, a short taper out.
CONES = [(-27.0 + 2.6 * k, 6.85 - 0.49 * k) for k in range(8)] + [(-5.0 + 4.4 * k, 3.32 + 0.07 * (k % 3)) for k in range(6)] + [(19.6, 4.4), (21.4, 5.7)]
BARRIERS = [(-7.4, 5.4, 82.0), (17.6, 5.5, 95.0), (1.9, 8.55, 88.0), (14.6, 8.5, 93.0), (-67.6, 5.6, 90.0), (-67.4, 3.4, 92.0), (-67.7, 1.2, 88.0), (-67.5, -1.0, 90.0), (-67.6, -6.2, 91.0)]
# mesh, place, which way it is turned: their faces look to -Y, so -90 faces traffic from -X and 90 faces traffic from +X
SIGNS = [("SM_GB_SignWorks", -47.0, 7.95, -90.0), ("SM_GB_SignArrow", -27.9, 6.55, -88.0), ("SM_GB_SignArrow", -8.6, 4.0, -93.0), ("SM_GB_SignClosed", -66.6, -3.6, 90.0),
         ("SM_GB_SignWorks", 53.0, -7.95, 90.0)]


def cable_z(x):
    t = (x - MID_X) / (MID_X - TOWER_X)
    return CABLE_LOW + (CABLE_TOP - CABLE_LOW) * t * t


def cable_slope(x):
    return 2.0 * (CABLE_TOP - CABLE_LOW) * (x - MID_X) / (MID_X - TOWER_X) ** 2


def build():
    b = {}

    def put(mesh, x, y=0.0, z=0.0, yaw=0.0, pitch=0.0, sz=1.0):
        b.setdefault(mesh, []).append([round(x, 3), round(y, 3), round(z, 3), round(yaw, 2), round(pitch, 2), round(sz, 4)])

    for n in range(N0, N1):
        x = n * PANEL
        up = n % 2 == 0                                         # the diagonal climbs from the foot at x to the head at x + 6
        for side in (1, -1):
            ox, yaw = (x, 0.0) if side > 0 else (x + PANEL, 180.0)
            y = side * TRUSS_Y
            put("SM_GB_ChordBot_B" if n % 3 == 1 else "SM_GB_ChordBot_A", ox, y, 0, yaw)
            put("SM_GB_ChordTop_B" if n % 3 == 2 else "SM_GB_ChordTop_A", ox, y, 0, yaw)
            put("SM_GB_DiagUp" if up == (side > 0) else "SM_GB_DiagDown", ox, y, 0, yaw)
        put("SM_GB_Stringers", x)
        put("SM_GB_Laterals", x)
    for n in range(N0, N1 + 1):
        x = n * PANEL
        for side in (1, -1):
            yaw = 0.0 if side > 0 else 180.0
            y = side * TRUSS_Y
            put("SM_GB_Post", x, y, 0, yaw)
            put("SM_GB_GussetMajorBot" if n % 2 == 0 else "SM_GB_GussetMinorBot", x, y, 0, yaw)
            put("SM_GB_GussetMinorTop" if n % 2 == 0 else "SM_GB_GussetMajorTop", x, y, 0, yaw)
        put("SM_GB_FloorBeam", x)

    # ---- the deck and what stands on it
    for n in range(N0, N1):
        x = n * PANEL
        put("SM_GB_SlabRig" if n == 1 else "SM_GB_Slab", x)     # the bay Eli goes over has a broken edge
        put("SM_GB_Gantry", x)
        put("SM_GB_Services", x)
    for x in (-60.0, 18.0, 180.0):
        put("SM_GB_ExpJoint", x)
    for k in range(-7, 150):                                    # railing bays of 2.4 m; the one at 7.2 is out on Eli's side
        x = -60.0 + 2.4 * k
        put("SM_GB_RailPost" if k == 28 else "SM_GB_Rail", x)
        put("SM_GB_Rail", x + 2.4, 0, 0, 180.0)
    for x in LAMPS_FAR:
        put("SM_GB_Lamp", x, -9.32)
    for x in LAMPS_NEAR:
        put("SM_GB_Lamp", x, 9.32, 0, 180.0)

    # ---- cables, hangers, towers
    for side in (1, -1):
        y = side * TRUSS_Y
        put("SM_GB_MainCable", 0.0, y)
        for n in range(-9, 30):
            x = n * PANEL
            z = cable_z(x)
            put("SM_GB_CableBand", x, y, z, 0.0, math.degrees(math.atan(cable_slope(x))))
            if z > 33.2:
                put("SM_GB_HangerFoot", x, y)
                put("SM_GB_HangerRope", x, y, 32.58, sz=z - 32.58)
            else:
                put("SM_GB_HangerRope", x, y, 29.5, sz=z - 29.5)
    for x in (TOWER_X, 2 * MID_X - TOWER_X):
        put("SM_GB_Tower", x)
        put("SM_GB_Pier", x)
    put("SM_GB_Sheeting", 0.0)

    # ---- the job: cones and barriers round the van, and across the walkway either side of the open bay
    for x, y in CONES:
        put("SM_GB_Cone", x, y, DECK, 37.0 * x % 90)
    for x, y, yaw in BARRIERS:
        put("SM_GB_Barrier", x, y, WALK if y > 7.2 else DECK, yaw)
    for mesh, x, y, yaw in SIGNS:
        put(mesh, x, y, WALK if abs(y) > 7.2 else DECK, yaw)
    put("SM_GB_SignWeak", LAMPS_NEAR[0], 9.32, WALK, -90.0)     # the weight limit, one for each direction, on the lamp columns
    put("SM_GB_SignWeak", LAMPS_FAR[3], -9.32, WALK, 90.0)
    put("SM_GB_Dress", 0.0)
    return b


def main():
    b = build()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "TD_Bridge_Layout.json"), "w") as f:
        json.dump({"note": "made by blender/td_bridge_layout.py: Blender metres and degrees; [x, y, z, yaw, nose-up pitch, scale z]",
                   "lamps": [[x, -7.6, 37.85] for x in LAMPS_FAR] + [[x, 7.6, 37.85] for x in LAMPS_NEAR], "batches": b}, f)
    return {k: len(v) for k, v in b.items()}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(main()))
