# ==========================================================================
#  THE DROP  -  Layer 2: the small stuff a street breaks into (Blender 5.3)
#  Drops stones, bricks, chips and low heaps of rubble onto the ground of blender/td_l2_dalton.py (export/L2/SM_L2_Dalton.fbx, so
#  they lie on what the game has) and writes where they are, in Unreal cm, to export/L2/TD_L2_Scatter.json. unreal/Python/td_ue_l2_surfaces.py
#  makes instanced sets of them from the pieces of the sinkhole (SM_Hole_Rock_*) and its rim (SM_Rim_Chunk_*, SM_Rim_Crumbs_*).
#    the cone      low heaps over the bare slope, stones up to knee height, bricks; thickest where slabs and walls lie
#    the ruins     the south side's fallen houses: heaps between the wall stubs, bricks everywhere
#    the street    a skirt of rubble that spilled out of the ruins over the pavement and thins out over the road, chips along the
#                  kerbs and the foot of the houses, a broken edge along the crack
#  Nothing stands higher than a shin where the player, the looter or the Glims walk, so nothing here collides. Clear of the start, both
#  camps, the slab that tips and the water.
#
#      blender -b --factory-startup -P blender/td_l2_scatter.py        after td_l2_dalton.py -- --ground
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy  # first: it brings mathutils with it when it runs as a module
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_l2_dalton as D  # noqa: E402

R = random.Random(2217)
SRC = os.path.join(D.EXPORT, "SM_L2_Dalton.fbx")
OUT = os.path.join(D.EXPORT, "TD_L2_Scatter.json")
WATER = -D.DEPTH - 12.45
# the pieces: longest side in cm, how deep each sits (share of its height), whether it may tumble any way up
STONES = {"SM_Hole_Rock_CobbleA": (106, 0.25, 1), "SM_Hole_Rock_CobbleB": (106, 0.25, 1), "SM_Hole_Rock_CobbleC": (106, 0.25, 1), "SM_Hole_Rock_ShardA": (95, 0.22, 1), "SM_Hole_Rock_ShardB": (95, 0.22, 1),
          "SM_Hole_Rock_SlabA": (102, 0.2, 0), "SM_Hole_Rock_SlabB": (96, 0.2, 0), "SM_Hole_Rock_BlockA": (99, 0.3, 1), "SM_Hole_Rock_BlockB": (101, 0.3, 1), "SM_Hole_Rock_BlockC": (99, 0.3, 1)}
PILES = ("SM_Hole_Rock_PileA", "SM_Hole_Rock_PileB")
BRICKS = ("SM_Hole_Rock_BrickA", "SM_Hole_Rock_BrickB", "SM_Hole_Rock_BrickC")
CHIPS = ("SM_Rim_Chunk_A", "SM_Rim_Chunk_B", "SM_Rim_Chunk_C", "SM_Rim_Chunk_D", "SM_Rim_Chunk_E", "SM_Rim_Chunk_F")
CRUMBS = ("SM_Rim_Crumbs_A", "SM_Rim_Crumbs_B", "SM_Rim_Crumbs_C")

put = {}
tree = mats = None


def load():
    global tree, mats
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=SRC)
    ob = next(o for o in bpy.data.objects if o.type == 'MESH')
    ob.data.transform(ob.matrix_world)
    me = ob.data
    me.calc_loop_triangles()
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
    mats = [me.materials[me.polygons[t.polygon_index].material_index].name.split(".")[0] for t in me.loop_triangles]


def drop(x, y, top=60.0):
    """What lies under (x, y): height, normal, surface."""
    h = tree.ray_cast(Vector((x, y, top)), Vector((0, 0, -1)))
    if h[0] is None:
        return None
    return h[0], h[1] if h[1].z > 0 else -h[1], mats[h[2]]


KEEP = []            # (x, y, r): stay out


def clear(x, y, r=0.0):
    return all((x - a) ** 2 + (y - b) ** 2 > (c + r) ** 2 for a, b, c in KEEP)


def put_down(mesh, p, n, yaw, scale, sink, lean=1.0, tumble=0.0, squash=1.0):
    """p: the point on the ground (m), n: its normal. Writes the placement in Unreal's axes."""
    up = Vector((0, 0, 1)).lerp(n, lean).normalized()
    x = Vector((math.cos(yaw), math.sin(yaw), 0))
    x = (x - up * x.dot(up)).normalized()
    y = up.cross(x)
    M = Matrix((x, y, up)).transposed()
    if tumble:
        ax = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized()
        M = Matrix.Rotation(tumble, 3, ax) @ M
    # Blender's right-handed frame as Unreal's left-handed one: y turns over
    F = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))
    U = F @ M @ F
    # Unreal's rotator from the frame: x axis gives pitch and yaw, the rest is roll
    ax_, ay_, az_ = U.col[0], U.col[1], U.col[2]
    pitch = math.degrees(math.atan2(ax_.z, math.hypot(ax_.x, ax_.y)))
    yw = math.degrees(math.atan2(ax_.y, ax_.x))
    cy, sy = math.cos(math.radians(yw)), math.sin(math.radians(yw))
    side = Vector((-sy, cy, 0))
    roll = math.degrees(math.atan2(-az_.dot(side), ay_.dot(side))) if abs(ay_.dot(side)) + abs(az_.dot(side)) > 1e-6 else 0.0
    q = p - n * sink
    put.setdefault(mesh, []).append([round(q.x * 100, 1), round(-q.y * 100, 1), round(q.z * 100, 1), round(pitch, 2), round(yw, 2), round(roll, 2), round(scale, 3), round(scale, 3), round(scale * squash, 3)])


def stone(x, y, size, lean=0.8, low=False):
    """A stone size metres long."""
    h = drop(x, y)
    if h is None or h[0].z < WATER or h[1].z < 0.55 or not clear(x, y, size * 0.5):
        return
    m = R.choice(list(STONES))
    long_, sit, any_ = STONES[m]
    s = size * 100.0 / long_
    put_down(m, h[0], h[1], R.uniform(0, 6.28), s, -size * (0.22 - 0.5 * sit * 0.55), lean, R.uniform(0, 3.1) if any_ and not low else R.uniform(0, 0.25))


def brick(x, y):
    h = drop(x, y)
    if h is None or h[0].z < WATER or h[1].z < 0.4 or not clear(x, y, 0.15):
        return
    flat = R.random() < 0.72
    put_down(R.choice(BRICKS), h[0], h[1], R.uniform(0, 6.28), R.uniform(0.92, 1.04), -0.026 if flat else -0.045, 1.0, 0.0 if flat else R.uniform(0.4, 1.5))


def chip(x, y, size):
    h = drop(x, y)
    if h is None or h[0].z < WATER or h[1].z < 0.5 or not clear(x, y, 0.1):
        return
    put_down(R.choice(CHIPS), h[0], h[1], R.uniform(0, 6.28), size, -0.01, 1.0, R.uniform(0, 3.1) if size < 0.6 else 0.0)


def pile(x, y, scale, sink=0.05, squash=1.0):
    h = drop(x, y)
    if h is None or h[0].z < WATER or h[1].z < 0.6 or not clear(x, y, scale * 0.95):
        return
    # it lies on the mean of the ground under it, not on one bump
    hs = [drop(x + scale * 0.7 * math.cos(a), y + scale * 0.7 * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)]
    if any(q is None or abs(q[0].z - h[0].z) > 0.75 * scale for q in hs):
        return
    n = sum((q[1] for q in hs), h[1].copy()).normalized()
    put_down(R.choice(PILES), h[0], n, R.uniform(0, 6.28), scale, sink * scale, 1.0, 0.0, squash)


def local(M, x, y):
    p = M @ Vector((x, y, 0.0))
    return p.x, p.y


def piece(x):
    return D.BLOCK_A if x < D.CRACK_X else D.BLOCK_B


def outside(x, y):
    p, _ = D.block_local(x, y)
    return D.footprint_distance(p.x, p.y)


def main():
    load()
    lay = json.load(open(os.path.join(D.EXPORT, "TD_L2_Dalton_layout.json")))
    for a in lay["actors"]:
        l = a.get("loc_cm")
        r = {"start": 1.6, "camp": 2.6, "tip": 2.6, "loot": 0.5}.get(a["kind"], 0.0)
        if l and r:
            KEEP.append((l[0] / 100.0, -l[1] / 100.0, r))
    for m in lay["meshes"]:
        KEEP.append((m["loc_cm"][0] / 100.0, -m["loc_cm"][1] / 100.0, 0.55 if m["mesh"] != "SM_L2_Bus" else 0.0))
    for x, y, r in ((20.45, 9.95, 2.3), (17.45, 9.35, 1.1)):                        # the looters' sheet and bed
        KEEP.append((*local(D.BLOCK_B, x, y), r))
    x0, x1, y0, y1 = D.FINE
    # ---- the cone
    st = 1.9
    for i in range(int((x1 - x0) / st)):
        for j in range(int((y1 - y0) / st)):
            x, y = x0 + (i + R.random()) * st, y0 + (j + R.random()) * st
            d = outside(x, y)
            if d < 0.6:
                continue
            k = 0.62 + 0.38 * D.noise2(x * 0.23, y * 0.21, 31)
            if R.random() < k * (0.95 if d < 14 else 0.75):
                pile(x, y, R.uniform(0.75, 1.35), R.uniform(0.02, 0.09), R.uniform(0.55, 1.0))
    for _ in range(5200):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        d = outside(x, y)
        if d < 0.3 or R.random() > (0.95 if d < 12 else 0.6):
            continue
        z = R.random()
        stone(x, y, 0.07 + 0.30 * z ** 4)
    for _ in range(700):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if outside(x, y) > 0.3:
            brick(x, y)
    # ---- the ruins on the south side, and what spilled out of them
    yf = -(D.ROAD_HALF + D.PAVE)
    for _ in range(330):
        x, y = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1), R.uniform(D.BLOCK_Y0 + 0.8, yf - 0.5)
        pile(*local(piece(x), x, y), R.uniform(0.55, 1.05), 0.03, R.uniform(0.6, 1.1))
    for _ in range(1500):
        x, y = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1), R.uniform(D.BLOCK_Y0 + 0.6, yf + 0.2)
        (brick if R.random() < 0.62 else (lambda a, b: stone(a, b, 0.06 + 0.22 * R.random() ** 3)))(*local(piece(x), x, y))
    for _ in range(1900):
        x = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1)
        y = yf + 0.1 + abs(R.gauss(0.0, 1.15))
        if y > D.ROAD_HALF - 0.3:
            continue
        q = local(piece(x), x, y)
        k = R.random()
        if k < 0.30:
            brick(*q)
        elif k < 0.70:
            chip(*q, R.uniform(0.35, 1.0))
        else:
            stone(*q, 0.035 + 0.14 * R.random() ** 3)
    # ---- the street: along the houses' feet, the kerbs, the crack, and here and there
    north = D.ROAD_HALF + D.PAVE
    for _ in range(620):
        x = R.uniform(D.BLOCK_X0 + 1, D.SIDE_X0 - 0.3)
        y = north - abs(R.gauss(0.0, 0.33)) - 0.03
        q = local(piece(x), x, y)
        k = R.random()
        chip(*q, R.uniform(0.25, 0.8)) if k < 0.72 else (brick(*q) if k < 0.80 else stone(*q, R.uniform(0.03, 0.09)))
    for _ in range(420):
        x = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1)
        y = R.choice((-1, 1)) * (D.ROAD_HALF - abs(R.gauss(0.0, 0.16)) - 0.02)
        chip(*local(piece(x), x, y), R.uniform(0.25, 0.7))
    for _ in range(460):
        x = D.CRACK_X + R.gauss(0.0, 0.8)
        y = R.uniform(yf, north)
        q = local(piece(x), x, y)
        chip(*q, R.uniform(0.35, 1.0)) if R.random() < 0.7 else stone(*q, 0.04 + 0.16 * R.random() ** 3)
    for _ in range(520):
        x, y = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1), R.uniform(-D.ROAD_HALF, D.ROAD_HALF)
        chip(*local(piece(x), x, y), R.uniform(0.18, 0.6))
    for _ in range(150):                                                                    # the side street, round the looters' camp
        x, y = R.uniform(D.SIDE_X0, D.BLOCK_X1 - 1), R.uniform(north, D.BLOCK_Y1 - 1)
        chip(*local(D.BLOCK_B, x, y), R.uniform(0.18, 0.6))
    # crumbs: thin spreads of grit, where the rest is thickest
    for _ in range(260):
        x = R.uniform(D.BLOCK_X0 + 1, D.BLOCK_X1 - 1)
        y = R.choice((yf + abs(R.gauss(0, 1.3)), north - abs(R.gauss(0, 0.5)) - 0.4, R.choice((-1, 1)) * (D.ROAD_HALF - 0.5)))
        h = drop(*local(piece(x), x, y))
        if h is not None and clear(h[0].x, h[0].y, 0.4) and h[1].z > 0.8:
            put_down(R.choice(CRUMBS), h[0], h[1], R.uniform(0, 6.28), R.uniform(0.8, 1.3), 0.0, 1.0)
    far = {"SM_Rim_Chunk": 4500, "SM_Rim_Crumbs": 3500, "SM_Hole_Rock_Brick": 6500, "SM_Hole_Rock_Pile": 0}
    batches = []
    for m, items in sorted(put.items()):
        c = next((v for k, v in far.items() if m.startswith(k)), None)
        if c is None:                                              # stones: the small ones go sooner
            for lab, sel, cull in (("small", [i for i in items if i[6] < 0.16], 5000), ("big", [i for i in items if i[6] >= 0.16], 0)):
                if sel:
                    batches.append(dict(mesh=m, cull=cull, items=sel))
        else:
            batches.append(dict(mesh=m, cull=c, items=items))
    with open(OUT, "w") as f:
        json.dump({"units": "Unreal cm; pitch, yaw, roll; scale", "batches": batches}, f)
    print("@@JSON@@" + json.dumps({"instances": sum(len(b["items"]) for b in batches), "by": {b["mesh"] + "/%d" % b["cull"]: len(b["items"]) for b in batches}}))


if __name__ == "__main__":
    main()
