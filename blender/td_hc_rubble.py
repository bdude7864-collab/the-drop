# ==========================================================================
#  THE DROP  -  the building kit's four stones, as real lumps (Blender 5.3)
#    SM_HC_Rubble_Concrete_A, _B, _C   pieces of a floor slab: old smooth faces above and below, broken ones with their pebbles between them, bars
#                                      sticking out. Slots M_HC_BrokenCore, M_HC_Concrete, M_HC_Rebar
#    SM_HC_Rubble_Brick_A              a lump of brickwork, its bricks in their bond, broken at the outside. Slots M_HC_Brick, M_HC_BrokenCore
#  They take the names, the size and the origin of the plain hulls that blender/td_hc_hanging.py made for the kit until 22 December 2026 (the same
#  random numbers, so the same outline); that hull stays with them as their collision (UCX_). blender/TD_Kit_HalloranCourt_v004.blend still holds the
#  plain ones and is not touched: this script is the source of the four from now on. Do not export those four from the kit again.
#  UVs are metres. Writes export/HalloranCourt/SM_HC_Rubble_*.fbx; unreal/Python/td_ue_hc_rubble.py brings them in.
#
#      blender -b --factory-startup -P blender/td_hc_rubble.py -- [--look <folder>]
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
import td_court_pieces as P  # noqa: E402  (its small tools: build, tube, curve, export)

P.OUT = os.environ.get("TD_RUBBLE_OUT") or os.path.join(P.ROOT, "export", "HalloranCourt")
TAU = math.tau


def fbm(p, s, o=4):
    return sum(mnoise.noise(p * s * 2 ** k) * 0.5 ** k for k in range(o))


AREA = []                       # of the faces of the stone made last


def stone(seed, size):
    """The building kit's own plain stone (blender/td_hc_hanging.py, rubble): a hull round 18 points, its foot at z 0. Returns its planes and itself."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(18):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(0.75, 1.0)
        bm.verts.new((v.x * size[0], v.y * size[1], v.z * size[2]))
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, -zmin), verts=bm.verts)
    planes = [(f.normal.copy(), f.normal.dot(f.verts[0].co)) for f in bm.faces]
    AREA[:] = [f.calc_area() for f in bm.faces]
    me = bpy.data.meshes.new("hull")
    bm.to_mesh(me)
    bm.free()
    return planes, me, rng


def skin(me, voxel):
    """An even net of points over a closed mesh."""
    ob = bpy.data.objects.new("hull", me)
    bpy.context.scene.collection.objects.link(ob)
    r = ob.modifiers.new("r", 'REMESH')
    r.mode, r.voxel_size = 'VOXEL', voxel
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    return out


def box_uv(V, vs):
    nn = (V[vs[1]] - V[vs[0]]).cross(V[vs[2]] - V[vs[0]])
    a = max(range(3), key=lambda i: abs(nn[i]))
    return [((V[i].y, V[i].z) if a == 0 else (V[i].x, V[i].z) if a == 1 else (V[i].x, V[i].y)) for i in vs]


def lump(name, seed, size, bars):
    """A piece of the slab: old smooth faces above and below, broken ones between them, its bars sticking out."""
    planes, me, rng = stone(seed, size)
    me = skin(me, 0.0155)
    old = [False] * len(planes)                                            # one face each was the floor's top and its underside: the largest that lie about level
    for sg in (1, -1):
        level = [(AREA[i], i) for i, (pn, _) in enumerate(planes) if pn.z * sg > 0.80]
        if level:
            old[max(level)[1]] = True
    big = (size[0] * size[1] * size[2]) ** (1 / 3) / 0.60                  # a large piece broke along larger faces
    o = Vector((seed * 3.1, seed * 1.7, 0.0))

    def torn(q):
        """Concrete breaks along small planes that meet at edges, coarse ones and finer ones on them: how far the break lies in or out (metres)."""
        h = 0.0
        for f, amp in ((3.1 / big, 0.050 * big), (8.5 / big, 0.016 * big)):
            d, c = mnoise.voronoi(q * f)
            two = [mnoise.noise_vector(e * 5.17 + Vector((3.3, 1.1, 7.7))).dot(q * f - e) * 1.6 + 0.55 * mnoise.noise(e * 9.1) for e in c[:2]]
            k = min(1.0, (d[1] - d[0]) / 0.20)                             # not steeper than the net of points can show
            h += amp * (two[0] * (0.5 + 0.5 * k) + two[1] * (0.5 - 0.5 * k))
        return max(-0.075 * big, min(0.026 * big, h))
    V, smooth = [], []
    for v in me.vertices:
        p, n = v.co, v.normal
        gap = [d - pn.dot(p) for pn, d in planes]
        flat = old[min(range(len(gap)), key=lambda k: gap[k])]
        edge = max(0.0, 1.0 - min(g for g, f in zip(gap, old) if not f) / 0.05)          # how near the break is
        q = p + o
        rough = 0.004 + torn(q) + 0.012 * fbm(q + Vector((9, 0, 0)), 8.0) + 0.010 * max(0.0, 0.62 - mnoise.cell_vector(q * 34.0).x) * (0.5 + 0.5 * mnoise.noise(q * 34.0))
        plain = 0.009 + 0.0015 * fbm(q, 14.0)
        k = 0.0 if not flat else max(0.0, min(1.0, 1.25 - 1.1 * edge * (0.75 + 1.5 * fbm(q, 9.0)) - 2.2 * max(0.0, fbm(q, 4.0) - 0.42)))      # chipped along it, spalled here and there
        V.append(p + n * (rough * (1 - k) + plain * k))
        smooth.append(k)
    F, U, M = [], [], []
    for f in me.polygons:
        vs = list(f.vertices)
        uv = dict(zip(vs, box_uv(V, vs)))
        for t, m in P.patch(vs, [smooth[i] for i in vs]):
            F.append(t)
            U.append([uv[i] for i in t])
            M.append(m)
    C = [(min(1.0, 0.45 + 2.2 * max(0.0, v.z)), 0.0, 0.5) for v in V]
    h = max(v.z for v in V)
    for b in range(bars):                                                  # bent when it tore
        a = rng.uniform(0, TAU)
        z = h * rng.uniform(0.35, 0.62)
        d = Vector((math.cos(a), math.sin(a), 0))
        t = min((pd - pn.z * z) / pn.dot(d) for pn, pd in planes if pn.dot(d) > 0.05)
        s0 = d * (t - 0.10) + Vector((0, 0, z))
        l = rng.uniform(0.10, 0.34)
        side = d.cross(Vector((0, 0, 1))) * rng.uniform(-0.6, 0.6)
        way = P.curve([s0, s0 + d * 0.10, s0 + d * (0.10 + 0.5 * l) + side * l * 0.3, s0 + d * (0.10 + 0.85 * l) + side * l * 0.9 + Vector((0, 0, rng.uniform(-0.5, 0.5) * l))], 0.03)
        nf = len(F)
        P.tube(way, 0.0062, (1.0, 0.0, 0.5), n=8, V=V, F=F, U=U, C=C)
        M += [2] * (len(F) - nf)
    return P.build(name, V, F, U, M, [P.mat(m) for m in ("M_HC_BrokenCore", "M_HC_Concrete", "M_HC_Rebar")], C, 34.0)


def brickwork(name, seed, size):
    """A lump of a brick wall: the bricks in their bond that lay inside the stone's hull, those at its outside broken where the hull cuts them, mortar on and
    between them."""
    planes, hull, rng = stone(seed, size)
    turn = Matrix.Rotation(rng.uniform(0, TAU), 3, 'Z') @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 3, 'X') @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, 'Y')
    c = sum((v.co for v in hull.vertices), Vector()) / len(hull.vertices)
    inv = turn.transposed()
    parts = []

    def cut(lo, hi, m, eps, shrink):
        """A box in the wall's own frame, cut by the hull's planes (moved in by shrink), its broken faces uneven."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector([(lo[a] + hi[a]) / 2 + v.co[a] * (hi[a] - lo[a]) for a in range(3)])
            v.co = turn @ v.co + c
        for pn, d in planes:
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=pn * (d - shrink), plane_no=pn, clear_outer=True, dist=1e-5)
            e = [x for x in r["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
            if not bm.verts:
                break
            if e:
                bmesh.ops.holes_fill(bm, edges=e, sides=0)
        if len(bm.verts) < 4 or bm.calc_volume() < 2.0e-5:
            bm.free()
            return
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        me = bpy.data.meshes.new("b")
        bm.to_mesh(me)
        bm.free()
        parts.append((me, m, eps, (lo, hi)))
    L, W, H, J = 0.215, 0.1025, 0.065, 0.010
    R = max(size) * 1.1
    for k in range(int(-R / (H + J)) - 1, int(R / (H + J)) + 2):
        for r in range(int(-R / (W + J)) - 1, int(R / (W + J)) + 2):
            for i in range(int(-R / (L + J)) - 1, int(R / (L + J)) + 2):
                x = i * (L + J) + (0.5 * (L + J) if (k + r) % 2 else 0.0)
                y, z = r * (W + J), k * (H + J)
                cut((x, y, z), (x + L, y + W, z + H), 0, 0.0040, 0.004 + rng.uniform(0, 0.030))
    cut((-R, -R, -R), (R, R, R), 1, 0.0050, 0.026)                          # the mortar between them: the same lump, a little smaller
    V, F, U, M, C = [], [], [], [], []
    for me, m, eps, (lo, hi) in parts:
        sk = skin(me, 0.0085 if m == 0 else 0.017)
        o = len(V)
        q0 = Vector((rng.uniform(0, 9), rng.uniform(0, 9), 0))
        for v in sk.vertices:
            V.append(v.co + v.normal * (eps * (fbm(v.co + q0, 22.0) + 0.6 * mnoise.noise((v.co + q0) * 60.0)) - 0.001))
            C.append((min(1.0, 0.45 + 2.2 * max(0.0, v.co.z)), 0.0, 0.5))
        for f in sk.polygons:
            vs = [o + i for i in f.vertices]
            F.append(vs)
            if m == 0:                                                     # its own brick in the brick picture's bond: a stretcher seen from any side
                loc = [inv @ (V[i] - c) - Vector(lo) for i in vs]
                nn = (loc[1] - loc[0]).cross(loc[2] - loc[0])
                a = max(range(3), key=lambda t: abs(nn[t]))
                su, sv = 0.2222 * int(q0.x * 1.9) + 0.012, 0.075 * (2 * int(q0.y * 0.44) + 1) + 0.0085      # one of its 68 lowest stretchers
                U.append([(su + (p.y if a == 0 else p.x) * 0.9, sv + (p.y * 0.54 if a == 2 else p.z * 0.85)) for p in loc])
            else:
                U.append(box_uv(V, vs))
            M.append(m)
    low = min(v.z for v in V) + 0.012                                      # it lies on its lowest corners, a little sunk in
    V = [v - Vector((0, 0, low)) for v in V]
    return P.build(name, V, F, U, M, [P.mat(m) for m in ("M_HC_Brick", "M_HC_BrokenCore")], C, 40.0)


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    made = {}
    for name, seed, size, bars in (("Concrete_A", 21, (0.9, 0.7, 0.35), 3), ("Concrete_B", 22, (0.5, 0.45, 0.3), 2), ("Concrete_C", 23, (1.4, 0.9, 0.25), 5), ("Brick_A", 24, (0.45, 0.35, 0.3), 0)):
        full = "SM_HC_Rubble_" + name
        ob = lump(full, seed, size, bars) if bars else brickwork(full, seed, size)
        hull = bpy.data.objects.new("UCX_%s_00" % full, stone(seed, size)[1])
        bpy.context.scene.collection.objects.link(hull)
        P.export([ob, hull], full)
        ob.data.calc_loop_triangles()
        box = lambda o: [[round(f(v.co[a] for v in o.data.vertices), 3) for a in range(3)] for f in (min, max)]
        made[full] = dict(tris=len(ob.data.loop_triangles), box=box(ob), hull=box(hull))
        hull.hide_render = True
    print("@@JSON@@" + json.dumps(made))
    if "--look" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(argv[argv.index("--look") + 1], "hc_rubble.blend"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
