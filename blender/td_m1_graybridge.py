# ==========================================================================
#  THE DROP  -  mission 1.1, the Graybridge bridge: what the rope and the player touch, and the anchors (Blender 5.3)
#  "Night. Eli hangs on rope under the deck of the Graybridge bridge, checking bolts by flashlight. Moss is on
#  the radio from the truck. A deep rumble. The bridge cables hum." (design doc, 1.1: the tutorial on the bridge
#  job: descend, ascend and change over mid-rope.)
#
#  The bridge you see is the kit: td_bridge_kit.py (the riveted steel), td_bridge_deck.py (deck, railings, lamps, cables,
#  towers, services), td_bridge_dress.py (the crew's gear, marks, clutter), placed by td_bridge_layout.py. This script writes
#  the shell under it: flat boxes with the kit's outer faces and edges, never drawn, so the rope runs over clean edges exactly
#  where the flanges are and never catches on a rivet. The chords are solid boxes: a taut rope touches their flanges and
#  never the web between them.
#
#  Blender axes: X along the span (+X towards Low Bank), Y across (+Y is the side Eli works), Z up, metres, the deck at 30; the
#  city's streets are at 0 and its river at -4.5.
#
#      blender -b --factory-startup -P blender/td_m1_graybridge.py -- [--save]
#
#  Writes export/TD_M1_Graybridge.fbx and export/TD_M1_Graybridge_anchors.json (the RopeLab's format;
#  unreal/Python/td_ue_graybridge.py builds /Game/TheDrop/Maps/L_M1_Graybridge from them). Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys

import bpy
import bmesh  # noqa: after bpy, or it is not there when Blender runs as a module
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_bridge_layout as lay  # noqa: E402

BASE = os.path.normpath(os.path.join(HERE, ".."))
EXPORT = os.environ.get("TD_GB_SHELL_OUT") or os.path.join(BASE, "export")

DECK = 30.0          # top of the roadway above the streets
WALK = 30.18         # top of the walkways
HALF_W = 10.0        # deck half width (two lanes, two walkways)
TRUSS_Y = 9.6        # the stiffening trusses' centre lines
TRUSS_TOP = 29.55
TRUSS_BOT = 23.95
PANEL = 6.0
RIG_X = 8.4          # where Eli goes over: the rail bay between the posts at 7.2 and 9.6 is out, clear of the hangers at 6 and 12
GAP_X0, GAP_X1 = 7.2, 9.6
X0, X1 = -78.0, 300.0
WATER = -4.5
SLOT = "M_GB_Collision"
ANCHORS = []


class Shell:
    def __init__(self):
        self.bm = bmesh.new()

    def box(self, lo, hi):
        lo, hi = Vector(lo), Vector(hi)
        vs = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        bmesh.ops.scale(self.bm, vec=hi - lo, verts=vs)
        bmesh.ops.translate(self.bm, vec=(lo + hi) / 2, verts=vs)

    def beam(self, a, b, w, h):
        """A straight member from a to b, w wide (level, across it) and h deep."""
        a, b = Vector(a), Vector(b)
        d = b - a
        vs = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        bmesh.ops.scale(self.bm, vec=(d.length, w, h), verts=vs)
        bmesh.ops.transform(self.bm, matrix=Vector((1, 0, 0)).rotation_difference(d.normalized()).to_matrix().to_4x4(), verts=vs)
        bmesh.ops.translate(self.bm, vec=(a + b) / 2, verts=vs)


def anchor(name, pos, normal, kind, station):
    ANCHORS.append({"name": name, "type": kind, "station": station, "pos": pos, "normal": normal})


def build(S):
    # the slab, the walkways and their edge: the lip Eli goes over
    S.box((X0, -HALF_W, DECK - 0.30), (X1, HALF_W, DECK - 0.08))
    S.box((X0, -7.2, DECK - 0.08), (X1, 7.2, DECK))
    for s in (-1, 1):
        y0, y1 = sorted((s * 7.2, s * HALF_W))
        S.box((X0, y0, DECK - 0.08), (X1, y1, WALK))
    # under it: stringers, floor beams
    for y, h in ((-8.35, 0.45), (-6.0, 0.58), (-2.0, 0.58), (2.0, 0.58), (6.0, 0.58), (8.35, 0.45)):
        S.box((X0, y - 0.11, DECK - 0.30 - h), (X1, y + 0.11, DECK - 0.30))
    n0, n1 = int(X0 / PANEL), int(X1 / PANEL)
    for n in range(n0, n1 + 1):
        S.box((n * PANEL - 0.11, -9.4, 28.55), (n * PANEL + 0.11, 9.4, DECK - 0.30))
    # the trusses: chords over their flanges, posts, diagonals between the nodes' centres, gussets inside the webs
    mb, mt = TRUSS_BOT + 0.275, TRUSS_TOP - 0.275
    for s in (-1, 1):
        y = s * TRUSS_Y
        S.box((X0, y - 0.32, TRUSS_TOP - 0.55), (X1, y + 0.32, TRUSS_TOP))
        S.box((X0, y - 0.32, TRUSS_BOT), (X1, y + 0.32, TRUSS_BOT + 0.55))
        for n in range(n0, n1 + 1):
            x, foot = n * PANEL, n % 2 == 0
            S.box((x - 0.095, y - 0.20, TRUSS_BOT + 0.55), (x + 0.095, y + 0.20, TRUSS_TOP - 0.55))
            w, h = (0.74, 25.16) if foot else (0.30, 25.02)
            S.box((x - w, y - 0.215, TRUSS_BOT + 0.55), (x + w, y + 0.215, h))
            w, h = (0.30, 28.48) if foot else (0.74, 28.34)
            S.box((x - w, y - 0.215, h), (x + w, y + 0.215, TRUSS_TOP - 0.55))
            if n < n1:
                S.beam((x, y, mb if foot else mt), (x + PANEL, y, mt if foot else mb), 0.40, 0.30)
    # bottom laterals
    for n in range(n0, n1):
        x = n * PANEL
        for s in (-1, 1):
            S.beam((x + 0.45, -s * 9.3, 24.17), (x + PANEL - 0.45, s * 9.3, 24.17), 0.19, 0.12)
    # the gantry (floor, toe boards and rails), the services
    S.box((X0, 7.25, 24.82), (X1, 8.05, 24.95))
    for y in (7.25, 8.05):
        for h in (0.55, 1.05):
            S.box((X0, y - 0.02, 24.95 + h - 0.02), (X1, y + 0.02, 24.95 + h + 0.02))
    S.box((X0, 7.58, 27.80), (X1, 8.90, 28.19))
    # railings: posts every 2.4 m, the top rail, the panel of bars; one bay is out on Eli's side
    for s in (-1, 1):
        y = s * (HALF_W - 0.12)
        k = -7
        while -60.0 + 2.4 * k <= X1:
            x = -60.0 + 2.4 * k
            S.box((x - 0.05, y - 0.05, WALK), (x + 0.05, y + 0.05, DECK + 1.25))
            k += 1
        for a, b in ([(X0, X1)] if s < 0 else [(X0, GAP_X0), (GAP_X1, X1)]):
            S.box((a, y - 0.06, DECK + 1.20), (b, y + 0.06, DECK + 1.30))
            S.box((a, y - 0.025, DECK + 0.27), (b, y + 0.025, DECK + 1.20))
    S.box((4.28, 7.50, WALK), (6.58, 8.62, WALK + 0.17))                             # the panel they took out
    # lamps, hangers, cones, barriers, the tool box, the bags
    for x, y in [(x, -9.32) for x in lay.LAMPS_FAR] + [(x, 9.32) for x in lay.LAMPS_NEAR]:
        S.box((x - 0.13, y - 0.13, WALK), (x + 0.13, y + 0.13, WALK + 7.0))
    for n in range(-9, 30):
        x = n * PANEL
        for s in (-1, 1):
            S.box((x - 0.14, s * TRUSS_Y - 0.035, TRUSS_TOP), (x + 0.14, s * TRUSS_Y + 0.035, min(36.0, lay.cable_z(x))))
    for x, y in lay.CONES:
        S.box((x - 0.12, y - 0.12, DECK), (x + 0.12, y + 0.12, DECK + 0.6))
    for x, y, yaw in lay.BARRIERS:
        z = WALK if y > 7.2 else DECK
        c, q = math.cos(math.radians(yaw)) * 0.85, math.sin(math.radians(yaw)) * 0.85
        S.beam((x - c, y - q, z + 0.48), (x + c, y + q, z + 0.48), 0.10, 0.90)
    for mesh, x, y, yaw in lay.SIGNS:
        z = WALK if abs(y) > 7.2 else DECK
        w = 1.05 if mesh.endswith("Closed") else 0.38
        S.box((x - 0.35, y - w, z), (x + 0.35, y + w, z + 1.1))
    S.box((10.45, 8.35, WALK), (10.97, 8.62, WALK + 0.25))
    S.box((6.88, 9.11, WALK), (7.16, 9.39, WALK + 0.5))
    S.box((10.01, 9.28, WALK), (10.29, 9.56, WALK + 0.5))
    # towers and piers
    for tx in (lay.TOWER_X, 2 * lay.MID_X - lay.TOWER_X):
        S.box((tx - 5.0, -14.0, -6.0), (tx + 5.0, 14.0, 20.0))
        for s in (-1, 1):
            S.box((tx - 1.40, s * TRUSS_Y - 1.40, 20.0), (tx + 1.40, s * TRUSS_Y + 1.40, 60.0))
        S.box((tx - 1.0, -TRUSS_Y, 21.5), (tx + 1.0, TRUSS_Y, 23.5))
    # the painters' sheeting shuts the near end, a wall nobody sees the far end; the river stops a fall
    S.box((-70.4, -12.0, 22.0), (-69.8, 12.0, 38.0))
    S.box((288.0, -HALF_W, DECK), (288.5, HALF_W, DECK + 4.0))
    S.box((-300.0, -300.0, WATER - 1.0), (300.0, 300.0, WATER))
    # anchors: two bolts on the walkway by the rail where Eli rigs (the job's own fixings), and a rebelay eye on the
    # bottom chord for the way on under the deck. In the walkway, half a metre back from the edge, so the rope runs over
    # the edge (a lip to climb over on the way back) and hangs clear of the truss.
    st = "1.1 Bridge inspection"
    anchor("GB_Rig_A", (RIG_X - 0.4, HALF_W - 0.5, WALK), (0, 0, 1), "bolt", st)
    anchor("GB_Rig_B", (RIG_X + 0.4, HALF_W - 0.5, WALK), (0, 0, 1), "bolt", st)
    anchor("GB_Chord_Rebelay", (RIG_X + 0.5, TRUSS_Y + 0.32, TRUSS_BOT + 0.28), (0, 1, 0), "rebelay", st)


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    S = Shell()
    build(S)
    me = bpy.data.meshes.new("GB_Shell")
    S.bm.to_mesh(me)
    S.bm.free()
    me.materials.append(bpy.data.materials.new(SLOT))
    ob = bpy.data.objects.new("GB_Shell", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(EXPORT, exist_ok=True)
    fbx = os.path.join(EXPORT, "TD_M1_Graybridge.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    rows = [{"name": a["name"], "type": a["type"], "station": a["station"],
             "blender_m": [round(v, 3) for v in a["pos"]], "blender_normal": list(a["normal"]),
             "ue_cm": [round(a["pos"][0] * 100, 1), round(-a["pos"][1] * 100, 1), round(a["pos"][2] * 100, 1)]} for a in ANCHORS]
    js = os.path.join(EXPORT, "TD_M1_Graybridge_anchors.json")
    with open(js, "w") as fh:
        json.dump({"level": "TD_M1_Graybridge", "units": "blender_m metres in Blender axes; ue_cm centimetres in Unreal axes",
                   "spawn_blender_m": [RIG_X, HALF_W - 0.9, WALK],
                   "hang_blender_m": [RIG_X, HALF_W + 0.45, DECK - 1.45],
                   "van_blender_m": [RIG_X - 4.8, 5.6, DECK], "anchors": rows}, fh, indent=2)
    out = {"fbx": fbx, "anchors": js, "tris": sum(len(p.vertices) - 2 for p in me.polygons)}
    if "--save" in argv:
        b = os.path.join(HERE, "TD_M1_Graybridge_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=b)
        out["blend"] = b
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
