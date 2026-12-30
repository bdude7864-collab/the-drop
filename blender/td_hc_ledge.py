# ==========================================================================
#  THE DROP  -  the top of the hanging block's torn gable walls (Blender 5.3)
#    SM_HC_Wall_Solid_Broken_Hi, _Lo   the kit's own wall pieces, their outline untouched. Each storey's wall is broken further back than the one under it, so
#                                      a strip of the lower one's top lay bare: a flat, clean plate of concrete, 30 cm wide and up to 92 cm long. It is a bed
#                                      of mortar and torn courses of brick now, more of them towards the wall that still stands (slot M_HC_BrokenCore, which
#                                      wears M_HC_BrokenBrick on these two)
#  Reads export/HalloranCourt/SM_HC_Wall_Solid_Broken_*.fbx as the kit wrote them and writes the file again; a file that has its courses already is left alone.
#  unreal/Python/td_ue_hc_rubble.py brings them in (TD_RUBBLE=walls). UVs are metres.
#
#      blender -b --factory-startup -P blender/td_hc_ledge.py -- [--look <folder>]
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils import noise as mnoise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_court_pieces as P  # noqa: E402  (its small tools: build, export)

SRC = os.environ.get("TD_LEDGE_SRC") or os.path.join(P.ROOT, "export", "HalloranCourt")
P.OUT = os.environ.get("TD_LEDGE_OUT") or SRC
TOP, THICK = 3.0, 0.3
BARE = {"Lo": (0.497, 1.45, 1), "Hi": (1.94, 2.259, -1)}                   # from where to where the top lies bare; towards which end the wall above stands


def brick(rg, at, dims, turn, broken):
    """One brick, its corners knocked off and, if broken, part of it gone: points and faces."""
    bm = bmesh.new()
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    for v in vs:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    for k in range(rg.choice((2, 3, 4)) + (2 if broken else 0)):
        big = broken and k < 2
        n = Vector((rg.gauss(0, 1), rg.gauss(0, 0.7), rg.gauss(0.5, 0.7))).normalized() if big else Vector([rg.choice((-1, 1)) * rg.uniform(0.35, 1.0) for _ in range(3)]).normalized()
        reach = 0.5 * sum(abs(n[a]) * dims[a] for a in range(3))
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        cut = bmesh.ops.bisect_plane(bm, geom=geo, plane_co=n * reach * (rg.uniform(0.15, 0.6) if big else rg.uniform(0.80, 0.94)), plane_no=n, clear_outer=True)["geom_cut"]
        rim = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
        if rim:
            bmesh.ops.holes_fill(bm, edges=rim, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    X = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Rotation(rg.gauss(0, 0.02), 4, 'X') @ Matrix.Rotation(rg.gauss(0, 0.02), 4, 'Y')
    bm.verts.index_update()
    out = [X @ v.co for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return out


def flat_uv(pts, shift=(0.0, 0.0)):
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    a = max(range(3), key=lambda i: abs(n[i]))
    return [((p.y if a == 0 else p.x) + shift[0], (p.y if a == 2 else p.z) + shift[1]) for p in pts]


def wall(v):
    name = "SM_HC_Wall_Solid_Broken_" + v
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, name + ".fbx"))
    old = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
    me, mw = old.data, old.matrix_world.copy()
    names = [m.name.split(".")[0] for m in me.materials]
    core, plate = names.index("M_HC_BrokenCore"), names.index("M_HC_Concrete")
    uv = me.uv_layers[0].data
    V, F, U, M, gone = [mw @ q.co for q in me.vertices], [], [], [], 0
    for f in me.polygons:
        if f.material_index == plate and all(V[k].z > TOP - 0.001 for k in f.vertices):
            gone += 1
            continue
        F.append(tuple(f.vertices))
        U.append([tuple(uv[k].uv) for k in f.loop_indices])
        M.append(f.material_index)
    lo, hi = min(q.x for q in V), max(q.x for q in V if q.z > TOP - 0.001)
    bpy.data.objects.remove(old)
    if gone != 2:
        return None, dict(left=name + ": its top is not the kit's plate, left alone", faces=gone)
    a, b, way = BARE[v]
    rg = random.Random(ord(v[0]))

    def quad(pts, slot, shift=(0.0, 0.0)):
        n0 = len(V)
        V.extend(pts)
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).z < 0:
            pts = pts[::-1]
            F.append((n0 + 3, n0 + 2, n0 + 1, n0))
        else:
            F.append((n0, n0 + 1, n0 + 2, n0 + 3))
        U.append(flat_uv(pts, shift))
        M.append(slot)
    if way > 0:                                                            # what the wall above stands on stays as it was
        quad([Vector((b, 0, TOP)), Vector((hi, 0, TOP)), Vector((hi, THICK, TOP)), Vector((b, THICK, TOP))], plate)
    else:
        quad([Vector((lo, 0, TOP)), Vector((a, 0, TOP)), Vector((a, THICK, TOP)), Vector((lo, THICK, TOP))], plate)
    nx, ny = max(8, round((b - a) / 0.028)), 11                            # the bed: mortar with dents and ridges, its rim where the wall's faces end
    at = lambda i, j: Vector((a + (b - a) * i / nx, THICK * j / ny, TOP + (0.0 if i in (0, nx) or j in (0, ny) else
                              0.004 + 0.011 * mnoise.noise(Vector((i * 0.55, j * 0.6, 3.1))) + 0.008 * mnoise.noise(Vector((i * 1.7, j * 1.9, 8.4))))))
    for i in range(nx):
        for j in range(ny):
            quad([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], core)
    count = 0
    for c in range(3):                                                     # the courses that are left, three bricks deep, fewer the higher and the further out
        for w, y in enumerate((0.052, 0.150, 0.248)):
            x = a - 0.225 * rg.random()
            while x < b + 0.05:
                mid = x + 0.1075
                near = (mid - a) / (b - a) if way > 0 else (b - mid) / (b - a)            # 0 at the torn end, 1 where the wall goes on
                if a + 0.05 < mid < b + 0.02 and rg.random() < (0.62 + 0.40 * near, 1.25 * near - 0.12, 1.5 * near - 0.75)[c]:
                    cut = rg.random() < 0.72 - 0.35 * near
                    pts, fs = brick(rg, Vector((mid + rg.gauss(0, 0.004), y + rg.gauss(0, 0.003), TOP + 0.010 + 0.0325 + 0.075 * c)), (0.213, 0.094, 0.065), rg.gauss(0, 0.035), cut)
                    n0, shift = len(V), (rg.random(), rg.random())
                    V.extend(pts)
                    for f in fs:
                        F.append(tuple(n0 + k for k in f))
                        U.append(flat_uv([pts[k] for k in f], shift))
                        M.append(core)
                    count += 1
                x += 0.225
    ob = P.build(name, V, F, U, M, [P.mat(m) for m in names], None, 24.0)
    P.export([ob], name)
    ob.data.calc_loop_triangles()
    return ob, dict(tris=len(ob.data.loop_triangles), bricks=count, box=[[round(fn(q.co[k] for q in ob.data.vertices), 3) for k in range(3)] for fn in (min, max)], slots=names)


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    made = {}
    for v in ("Lo", "Hi"):
        ob, made["SM_HC_Wall_Solid_Broken_" + v] = wall(v)
    print("@@JSON@@" + json.dumps(made))
    if "--look" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(argv[argv.index("--look") + 1], "hc_ledge.blend"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
