# ==========================================================================
#  THE DROP  -  the British fire engine's surfaces for the bake (Blender 5.3)
#  blender/td_fire_engine_gb.py builds the engine with plain surfaces (M_GB_*). This turns each face into one of the fire
#  service's aged surfaces of blender/td_fire_bake.py by its colour, its place and the way it looks: paint that is chipped at the nose and
#  the sills, road film behind the wheels, soot-grey roller shutters, scuffed steps, grime in every seam. Three texture sets:
#    GBPaint   red paint, the reflective bands and chevrons, lettering       GBMetal   shutters, steps, ladders, plastic, glass
#    GBWheel   tyres and hubs
#  Texture space goes where the player walks: the nearside and the back; the roof and the far side make do with less.
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- gb        bakes and exports SM_FireEngineGB
# ==========================================================================
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_engine_gb as B  # noqa: E402
import td_fire_lib as L  # noqa: E402
from td_fire_lib import Kit, Vector  # noqa: E402

VEHICLE = True
PLACE = dict(FA=B.FA, RA=B.RA, WZ=B.WZ, BACK=(-3.90, -4.02))          # where the wheels throw up dirt and where the back begins
SURF = {
    "FluoYellow": ((0.56, 0.60, 0.018), 0.40, 0.0, "film", 0.60, 0.2, 0.0),          # edge wear 0: the film is a sheet of no thickness, all of it
    "BandRed": ((0.50, 0.012, 0.010), 0.40, 0.0, "film", 0.60, 0.2, 0.0),              # would count as an edge
    "CabGlass": ((0.008, 0.011, 0.012), 0.05, 0.0, "glass", 0.30, 0.20, 0.0),
    "RailYellow": ((0.58, 0.46, 0.015), 0.36, 0.0, "blackworn", 0.50, 0.25, 0.8),
}
PAINT = {"PaintRed", "BandRed", "FluoYellow", "ReflWhite", "LblWhite", "Ink"}


def by_wheel(x, y, z):
    return abs(y) > 0.55 and any((x - w) ** 2 + (z - B.WZ) ** 2 < 0.52 ** 2 for w in (B.FA, B.RA))


def surface(m, c, n):
    x, y, z = c
    if m.startswith("M_Fire_"):
        return m
    k = m[5:]
    if k == "Red":
        return "PaintRed"
    if k == "RedReflect":
        return "BandRed" if abs(n.y) > 0.98 or n.x < -0.98 else "PaintRed"
    if k == "Yellow":
        if by_wheel(x, y, z) and z < 1.0:
            return "RailYellow"
        return "FluoYellow" if abs(n.y) > 0.98 or n.x < -0.98 or n.x > 0.98 else "RailYellow"
    if k == "White":
        return "LblWhite" if x > 4.1 else "ReflWhite"
    if k == "Black":
        if x > 4.133 or x < -4.137:
            return "Ink"
        return "Undercoat" if z < 1.25 and abs(y) < 1.235 and -4.0 < x < 3.35 else "PlasticBlack"
    if k == "Alu":
        return "LadderAlu" if z > 2.5 else ("Alu" if z < 0.56 else "Shutter")
    if k == "Steel":
        return "HubSteel" if by_wheel(x, y, z) else "Steel"
    return {"Rubber": "Rubber", "Tyre": "Tyre", "Glass": "CabGlass", "Chrome": "Chrome"}[k]


def weight(f, c, n):
    """How much texture a face gets: 1 where the player stands beside it."""
    x, y, z = c
    if f in ("Undercoat", "Rubber") or n.z < -0.7:
        return 0.10
    if n.z > 0.7 and z > 2.3:
        return 0.12
    if f == "LadderAlu":
        return 0.25
    if x < -3.9:
        return 1.0
    if y < -0.9:
        return 0.42
    if x > 3.8:
        return 0.75
    return 1.0


def kits():
    ob = B.build()
    me = ob.data
    groups = {}
    for q in me.polygons:
        c, n = q.center, q.normal
        m = me.materials[q.material_index].name.split(".")[0]
        f = surface(m, c, n)
        s = "GBWheel" if f in ("Tyre", "HubSteel") or (by_wheel(*c) and f in ("Undercoat", "RailYellow") and abs(c.y) > 0.6) else ("GBPaint" if f in PAINT else "GBMetal")
        w = 1.0 if s == "GBWheel" and c.y > 0 else (0.45 if s == "GBWheel" else weight(f, c, n))
        groups.setdefault((s, w), []).append((tuple(q.vertices), f))
    K = Kit()
    for (s, w), lst in sorted(groups.items()):
        ids = {}
        faces = [tuple(ids.setdefault(v, len(ids)) for v in vs) for vs, _ in lst]
        with K.use(s, w):
            K.add([me.vertices[v].co.copy() for v in ids], faces, [f for _, f in lst])
    n = sum(len(q.vertices) - 2 for q in me.polygons)
    L.bpy.data.objects.remove(ob)
    for m in list(L.bpy.data.materials):                                 # the plain ones would stand in for the aged ones of the same name
        L.bpy.data.materials.remove(m)
    return [("SM_FireEngineGB", K)], {"SM_FireEngineGB": n}


MESHES = ["SM_FireEngineGB"]
FBX = MESHES
SIZES = {"GBPaint": 4096, "GBMetal": 4096, "GBWheel": 2048}
OFFSET = {}
DROP = ()
TOGETHER = True
VIEWS = {"near": ((3.6, 6.4, 1.75), (0.8, 0.4, 1.40), 32), "back": ((-7.6, 1.9, 1.75), (-3.2, 0.1, 1.35), 32), "nose": ((7.6, 2.6, 1.75), (3.4, 0.2, 1.20), 34), "sill": ((0.9, 3.0, 1.10), (-0.6, 1.1, 0.95), 32),
         "door": ((3.9, 3.0, 1.70), (2.9, 1.1, 1.45), 32), "wheel": ((3.9, 2.6, 0.9), (2.75, 1.1, 0.60), 36), "tail": ((-5.4, 1.9, 1.5), (-4.0, 0.9, 1.25), 32), "roof": ((4.8, 4.8, 4.6), (-0.6, 0, 2.3), 32)}


def arrange(obs):
    pass


def sockets():
    return {}


def hulls(name):
    return [(tuple(c - s / 2 for c, s in zip(q, z)), tuple(c + s / 2 for c, s in zip(q, z))) for q, z in B.collision()]


if __name__ == "__main__":
    ks, counts = kits()
    K = ks[0][1]
    use = {}
    for s, f in zip(K.fs, K.fm):
        use.setdefault(s, {}).setdefault(f, 0)
        use[s][f] += 1
    print("@@JSON@@" + json.dumps({"tris": counts, "faces": use}))
