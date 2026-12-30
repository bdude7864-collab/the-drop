# ==========================================================================
#  THE DROP  -  Layer 2 blockout: the Slump and the street below (Blender 5.3)
#  Design doc, Layer 2 (60-120 m): "A debris cone of road slabs, cars, trees and the night bus. One block of Dalton
#  Street dropped whole: cars still parked, a traffic light still blinking on its battery." Key places: Bus 41,
#  Mr. Okafor's corner shop. Looters: "on Layer 2 Eli finds their camp with the work lights still on and nobody
#  there. Later he watches from the dark as a Glim takes a looter who won't switch his light off, heard and not seen."
#
#  Here, at true depth (the street is z = 0, so depth wear in the kit materials is right):
#    - the debris cone, falling east from the shaft wall to a flooded hollow, strewn with slabs, rubble and trunks
#    - the shaft wall to the west: limestone in beds with soil and road on top, 90 m up to the street
#    - the dropped block of Dalton Street, in two pieces split by a crack, tilted on the cone: road, kerbs and
#      pavements, the north side standing (a terrace and Mr. Okafor's corner shop, placed in Unreal from the city's
#      own meshes), the south side fallen to rubble and wall stubs, a side street at the east end
#    - Bus 41 on its side below the block, between the looters' camp and where the last looter works
#    - props, each its own mesh: a tripod LED work light, an open-frame generator, a holdall, a folding chair,
#      a cool box, bolt cutters, a UK traffic signal
#
#  Blender axes, metres. The block is built flat in its own frame (street along X, north +Y) and set down by
#  BLOCK_A / BLOCK_B.
#
#      blender -b --factory-startup -P blender/td_l2_dalton.py -- [--preview review/td_l2_dalton.png] [--save]
#      blender -b --factory-startup -P blender/td_l2_dalton.py -- --ground        only the ground: SM_L2_Dalton and SM_L2_Water
#
#  Dec 22: the cone is cut fine where people walk, the shaft wall is laid in beds and blocks, road plates, lumps, pieces of wall and
#  trees are broken instead of boxes; nothing has moved. The bus, the signal and the camps now come from blender/td_fire_dalton.py and
#  td_fire_looters.py, with baked wear: use --ground here, or the plain ones come back over them.
#
#  Writes export/L2/SM_L2_*.fbx and export/L2/TD_L2_Dalton_layout.json (every placement in Unreal cm, with a quaternion;
#  unreal/Python/td_ue_dalton.py builds /Game/TheDrop/Maps/L_L2_DaltonStreet from them). Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy  # first: it brings bmesh with it when it runs as a module
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
EXPORT = os.path.join(BASE, "export", "L2")

DEPTH = 90.0                      # the block sits about 90 m under the street
ROAD_HALF = 3.65                  # a 7.3 m carriageway
PAVE = 2.0                        # pavement width
KERB_H = 0.12
SLAB_T = 1.4                      # road, sub-base and the ground they took with them
BLOCK_X0, BLOCK_X1, CRACK_X = -28.0, 28.0, -2.5
BLOCK_Y0, BLOCK_Y1 = -15.0, 18.5
SIDE_X0, SIDE_X1 = 16.5, 23.8     # the side street at the east end, running north

# where the two pieces lie: tilted down to the east and rolled a little, the east piece dropped further at the crack
BLOCK_A = Matrix.Translation((0.0, 0.0, -DEPTH + 1.6)) @ Euler((math.radians(2.5), math.radians(6.0), math.radians(12.0)), "XYZ").to_matrix().to_4x4()
BLOCK_B = BLOCK_A @ Matrix.Translation((CRACK_X, 0.0, -0.45)) @ Euler((math.radians(-1.2), math.radians(3.0), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation((-CRACK_X, 0.0, 0.0))

# name: colour, roughness, emission (Blender preview only; Unreal has its own materials by these slot names)
MATS = {
    "M_L2_Debris": ((0.17, 0.155, 0.135), 0.95, 0.0),
    "M_L2_Rock": ((0.36, 0.34, 0.30), 0.9, 0.0),
    "M_City_Soil": ((0.11, 0.085, 0.06), 0.95, 0.0),
    "M_REF_Asphalt": ((0.06, 0.06, 0.065), 0.85, 0.0),
    "M_City_Paving": ((0.33, 0.32, 0.30), 0.85, 0.0),
    "M_HC_Concrete": ((0.40, 0.39, 0.37), 0.9, 0.0),
    "M_HC_BrokenCore": ((0.30, 0.28, 0.25), 0.95, 0.0),
    "M_HC_Brick": ((0.30, 0.13, 0.08), 0.85, 0.0),
    "M_HC_Rebar": ((0.20, 0.10, 0.06), 0.7, 0.0),
    "M_City_LineWhite": ((0.70, 0.70, 0.68), 0.6, 0.0),
    "M_City_LineYellow": ((0.70, 0.55, 0.08), 0.6, 0.0),
    "M_City_Water": ((0.02, 0.025, 0.025), 0.05, 0.0),
    "M_L2_Wood": ((0.20, 0.13, 0.08), 0.85, 0.0),
    "M_L2_Timber": ((0.24, 0.17, 0.11), 0.85, 0.0),
    "M_L2_BusPaint": ((0.55, 0.06, 0.05), 0.35, 0.0),
    "M_L2_BusCream": ((0.70, 0.66, 0.55), 0.4, 0.0),
    "M_L2_BusGlass": ((0.015, 0.02, 0.02), 0.08, 0.0),
    "M_L2_BusDisplay": ((0.25, 0.12, 0.02), 0.5, 0.0),
    "M_City_Rubber": ((0.03, 0.03, 0.03), 0.8, 0.0),
    "M_L2_Black": ((0.025, 0.025, 0.028), 0.5, 0.0),
    "M_L2_Yellow": ((0.75, 0.55, 0.03), 0.45, 0.0),
    "M_L2_Alu": ((0.55, 0.56, 0.57), 0.35, 0.0),
    "M_L2_Red": ((0.50, 0.04, 0.03), 0.45, 0.0),
    "M_L2_Fabric": ((0.05, 0.06, 0.07), 0.9, 0.0),
    "M_L2_Canvas": ((0.12, 0.16, 0.10), 0.9, 0.0),
    "M_L2_LED": ((0.9, 0.95, 1.0), 0.2, 6.0),
    "M_L2_SigRed": ((0.35, 0.02, 0.01), 0.2, 0.0),
    "M_L2_SigAmber": ((0.45, 0.22, 0.01), 0.2, 0.0),
    "M_L2_SigGreen": ((0.01, 0.30, 0.12), 0.2, 0.0),
    "M_City_Galv": ((0.45, 0.46, 0.45), 0.5, 0.0),
    "M_L2_White": ((0.75, 0.75, 0.73), 0.6, 0.0),
}

rnd = random.Random(41)


# ------------------------------------------------------------------ helpers
def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        col, rough, emit = MATS[name]
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*col, 1.0)
        m.roughness = rough
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*col, 1.0)
            b.inputs["Emission Strength"].default_value = emit
    return m


def noise2(x, y, seed=0):
    """Smooth value noise in about -1..1 (a few octaves of sines; enough for rock and rubble)."""
    s = seed * 1.618
    return (0.50 * math.sin(x * 1.00 + s) * math.cos(y * 1.13 - s)
            + 0.25 * math.sin(x * 2.31 + y * 1.71 + 2 * s)
            + 0.15 * math.sin(x * 4.73 - y * 3.97 + 3 * s)
            + 0.10 * math.sin(x * 9.1 + y * 8.3 - s))


class Builder:
    """Parts go into one bmesh per material; UVs are box-projected in metres in the builder's own frame, then the
    frame's matrix is applied, so textures stay put on a tilted block."""
    def __init__(self, matrix=None):
        self.parts = {}
        self.matrix = matrix or Matrix.Identity(4)

    def bm(self, mat):
        if mat not in self.parts:
            self.parts[mat] = bmesh.new()
        return self.parts[mat]

    def _place(self, bm, vs, size, rot, at):
        bmesh.ops.scale(bm, vec=size, verts=vs)
        if rot is not None:
            bmesh.ops.transform(bm, matrix=rot.to_matrix().to_4x4() if isinstance(rot, (Euler, Quaternion)) else rot, verts=vs)
        bmesh.ops.translate(bm, vec=Vector(at), verts=vs)

    def box(self, mat, lo, hi, rot=None):
        lo, hi = Vector(lo), Vector(hi)
        bm = self.bm(mat)
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        if rot is None:
            self._place(bm, vs, hi - lo, None, (lo + hi) / 2)
        else:
            self._place(bm, vs, hi - lo, rot, (lo + hi) / 2)

    def cbox(self, mat, centre, size, rot=None):
        bm = self.bm(mat)
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        self._place(bm, vs, Vector(size), rot, centre)

    def rod(self, mat, a, b, r, segs=8, r2=None):
        a, b = Vector(a), Vector(b)
        d = b - a
        bm = self.bm(mat)
        vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=d.length)["verts"]
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=vs)
        bmesh.ops.translate(bm, vec=(a + b) / 2, verts=vs)

    def chunk(self, mat, centre, size, seed):
        """A broken lump of about size, turned any way: brick comes down as pieces of wall with their courses still on, concrete as
        lumps with flat, rough breaks. (Dec 22: they were boxes with their corners pushed about.)"""
        r = random.Random(seed)
        pushed = [r.uniform(-1, 1) for _ in range(24)]                   # the first version's draws, so that every lump lies as it did
        rot = Euler((r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.uniform(0, 6.28)))
        M = Matrix.Translation(centre) @ rot.to_matrix().to_4x4()
        if mat == "M_HC_Brick" and min(size) < 1.2:
            self.masonry(Matrix.Translation((0.0, 0.0, -0.14 * min(size))) @ M, size, r)         # flatter than the box was: let down onto the heap
        else:
            self.lump(mat, M, size, r)

    def lump(self, mat, M, size, r):
        """Broken concrete or stone: the hull of a few points in a squashed box, its faces cut finer and roughened, its edges crumbled."""
        t = bmesh.new()
        for _ in range(r.randint(11, 17)):
            v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            v = Vector([math.copysign(abs(c) ** 0.42, c) for c in v])
            t.verts.new((v.x * size[0] * 0.5, v.y * size[1] * 0.5, v.z * size[2] * 0.5))
        res = bmesh.ops.convex_hull(t, input=t.verts[:])
        bmesh.ops.delete(t, geom=[g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
        bmesh.ops.dissolve_limit(t, angle_limit=0.16, verts=t.verts[:], edges=t.edges[:])
        bmesh.ops.bevel(t, geom=t.edges[:] + t.verts[:], offset=min(size) * 0.045, segments=1, affect='EDGES')
        bmesh.ops.triangulate(t, faces=t.faces[:])
        big = max(size)
        for _ in range(3 if big > 0.9 else 2):
            es = [e for e in t.edges if e.calc_length() > max(0.09, big * 0.13)]
            if not es:
                break
            bmesh.ops.subdivide_edges(t, edges=es, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(t, faces=[f for f in t.faces if len(f.verts) > 3])
        t.normal_update()
        k, q = big * 0.028, r.uniform(0, 50)
        for v in t.verts:
            c = v.co
            v.co = c + v.normal * k * (noise2(c.x * 5.1 / big + q, c.y * 5.3 / big - q, 5) + 0.7 * noise2(c.y * 11.0 / big + q, c.z * 12.0 / big, 9))
        self._take(mat, t, M)

    def masonry(self, M, size, r):
        """A piece of brick wall: 215 mm thick or half that, its outline stepping from brick to brick, courses along its own x."""
        L_, H_ = max(size[0], size[1]), min(size[0], size[1])
        thick = 0.215 if min(size) > 0.30 else 0.1025
        cw, ch = 0.1125, 0.075                                             # half a brick, one course
        nx, nz = max(3, int(round(L_ / cw))), max(2, int(round(H_ / ch)))
        keep = set()
        lo_, hi_ = -0.75, 0.75                                             # its two broken sides wander from course to course
        for j in range(nz):
            y = abs((j + 0.5) / nz * 2 - 1)
            lo_ = max(-1.0, min(-0.25, lo_ + r.uniform(-0.34, 0.34)))
            hi_ = min(1.0, max(0.25, hi_ + r.uniform(-0.34, 0.34)))
            w = 1.0 - 0.45 * max(0.0, y - 0.6) / 0.4
            for i in range(nx):
                x = (i + 0.5) / nx * 2 - 1
                if lo_ * w <= x <= hi_ * w:
                    keep.add((i, j))
        for i, j in list(keep):                                            # no brick hangs by a corner
            if (i, j - 1) not in keep and (i, j + 1) not in keep and nz > 2:
                keep.discard((i, j))
        t = bmesh.new()
        vs = {}
        def vert(i, j, k):
            key = (i, j, k)
            if key not in vs:
                h = math.sin(i * 12.9898 + j * 78.233 + k * 37.719) * 43758.5453
                h -= math.floor(h)
                vs[key] = t.verts.new(((i - nx / 2) * cw + 0.012 * (h - 0.5), (k - 0.5) * thick, (j - nz / 2) * ch + 0.008 * ((h * 7.0) % 1.0 - 0.5)))
            return vs[key]
        for i, j in keep:
            t.faces.new((vert(i, j, 0), vert(i + 1, j, 0), vert(i + 1, j + 1, 0), vert(i, j + 1, 0)))
            t.faces.new((vert(i, j, 1), vert(i, j + 1, 1), vert(i + 1, j + 1, 1), vert(i + 1, j, 1)))
            for di, dj, p, q in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                if (i + di, j + dj) not in keep:
                    out = r.uniform(0.0, 0.03)                               # what is left of the next brick, or the mortar bed
                    a0, a1, b1, b0 = vert(p[0], p[1], 0), vert(q[0], q[1], 0), vert(q[0], q[1], 1), vert(p[0], p[1], 1)
                    t.faces.new((a1, a0, b0, b1))
        bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
        # the wall lies on its face more often than it stands: the courses' plane is turned down onto the lump's own flat side
        self._take("M_HC_Brick", t, M @ Matrix.Rotation(math.radians(90.0 if r.random() < 0.8 else 20.0), 4, 'X'))

    def wall(self, lo, hi, seed):
        """What still stands of a brick wall in the box lo..hi: broken off along its courses, highest where it met another wall."""
        lo, hi = Vector(lo), Vector(hi)
        along = 0 if hi.x - lo.x >= hi.y - lo.y else 1
        r = random.Random(seed)
        cw, ch = 0.1125, 0.075
        L_, T_, H_ = hi[along] - lo[along], hi[1 - along] - lo[1 - along], hi.z - lo.z
        n = max(2, int(round(L_ / cw)))
        top_ = max(2, int(round(H_ / ch)))
        hs, h = [], top_ - r.randint(0, 3)
        peak = r.choice((0.0, 1.0, r.random()))
        for i in range(n):
            want = top_ * (1.0 - 0.62 * abs((i + 0.5) / n - peak) ** 1.3) + 1.5 * noise2(i * 0.35, seed * 0.7, 3)
            if r.random() < 0.55:
                h += max(-6, min(3, int(round(want - h)))) if r.random() < 0.8 else r.randint(-2, 2)
            h = max(1, min(top_, h))
            hs.append(h)
        # windows and doors leave gaps down to a sill
        if L_ > 2.6 and top_ > 16 and r.random() < 0.7:
            w = int(round(r.uniform(0.9, 1.2) / cw))
            i0 = r.randint(3, max(4, n - w - 4))
            for i in range(i0, min(n - 3, i0 + w)):
                hs[i] = min(hs[i], 11)
        # nothing narrower than two and a half bricks stays standing on its own
        low = [min(hs[max(0, i - 2):i + 3]) for i in range(n)]
        hs = [min(h_, max(low[max(0, i - 2):i + 3])) for i, h_ in enumerate(hs)]
        # laid in stretcher bond, it breaks round whole bricks: every other course reaches half a brick further
        keep = set()
        for j in range(top_):
            for s in range(-(j % 2), n, 2):
                brick = [k for k in (s, s + 1) if 0 <= k < n]
                inside = sum(hs[k] > j for k in brick)
                if (inside == len(brick) or (inside and r.random() < 0.78)) and (j == 0 or any((k, j - 1) in keep for k in brick)):
                    keep.update((k, j) for k in brick)
        t = bmesh.new()
        step, vs = L_ / n, {}
        def vert(i, j, k):
            if (i, j, k) not in vs:
                h_ = math.sin(i * 12.9898 + j * 78.233 + k * 37.719 + seed) * 43758.5453
                h_ -= math.floor(h_)
                vs[(i, j, k)] = t.verts.new((i * step + (0.014 * (h_ - 0.5) if 0 < i < n else 0.0), k * T_, j * ch + (0.010 * ((h_ * 7.0) % 1.0 - 0.5) if j else 0.0)))
            return vs[(i, j, k)]
        for i, j in keep:
            t.faces.new((vert(i, j, 0), vert(i + 1, j, 0), vert(i + 1, j + 1, 0), vert(i, j + 1, 0)))
            t.faces.new((vert(i, j, 1), vert(i, j + 1, 1), vert(i + 1, j + 1, 1), vert(i + 1, j, 1)))
            for di, dj, p, q in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                if (i + di, j + dj) not in keep:
                    t.faces.new((vert(p[0], p[1], 0), vert(p[0], p[1], 1), vert(q[0], q[1], 1), vert(q[0], q[1], 0)))
        bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
        bmesh.ops.dissolve_limit(t, angle_limit=0.01, verts=t.verts[:], edges=t.edges[:], delimit={'NORMAL'})      # the two faces are flat: only the outline needs its points
        bmesh.ops.triangulate(t, faces=[f for f in t.faces if len(f.verts) > 4])
        # built along x from its own corner, so that the picture's courses start at its foot
        M = Matrix.Translation(lo) if along == 0 else Matrix.Translation((hi.x, lo.y, lo.z)) @ Matrix.Rotation(math.radians(90.0), 4, 'Z')
        self._take("M_HC_Brick", t, M, whole=True)

    def _take(self, mat, t, M, whole=False):
        """Moves a finished bmesh into this builder, its UVs projected in metres before it is turned, so that courses stay level on it."""
        bm = self.bm(mat)
        lay = bm.loops.layers.uv.get("own") or bm.loops.layers.uv.new("own")
        t.normal_update()
        t.verts.index_update()
        vs = [bm.verts.new(M @ v.co) for v in t.verts]
        off = (0.0, 0.0) if whole else (random.Random(len(bm.verts)).uniform(0, 7), random.Random(len(bm.verts) + 1).uniform(0, 7))
        if mat == "M_HC_Brick":
            off = (round(off[0] / 0.225) * 0.225, round(off[1] / 0.15) * 0.15)
        for f in t.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            u, v = [(1, 2), (0, 2), (0, 1)][ax]
            try:
                g = bm.faces.new([vs[x.index] for x in f.verts])
            except ValueError:
                continue
            for lp, x in zip(g.loops, f.verts):
                lp[lay].uv = (x.co[u] + off[0], x.co[v] + off[1])
            g.tag = True
        t.free()

    def plate(self, centre, size, rot, r):
        """A plate of road: its outline broken, asphalt on a base of concrete, the asphalt's edge set back here and there."""
        M = Matrix.Translation(centre) @ rot.to_matrix().to_4x4()
        n = 18
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, d = math.cos(a), math.sin(a)
            k = 1.0 / max(abs(c), abs(d)) ** 0.72                             # between a circle and a square
            pts.append((c * k * size[0] * 0.5 * r.uniform(0.80, 1.06), d * k * size[1] * 0.5 * r.uniform(0.80, 1.06)))
        h = size[2]
        ring = lambda s, z, j: [Vector((x * s + r.uniform(-j, j), y * s + r.uniform(-j, j), z + r.uniform(-j, j) * 0.35)) for x, y in pts]
        top, seam, seam2, mid, low = ring(0.985, h * 0.5, 0.0), ring(0.99, h * 0.5 - 0.055, 0.02), ring(1.01, h * 0.5 - 0.06, 0.03), ring(1.0, 0.0, 0.07), ring(0.86, -h * 0.5, 0.08)
        for mat, rings, cap in (("M_REF_Asphalt", (top, seam), "top"), ("M_HC_BrokenCore", (seam2, mid, low), "low")):
            t = bmesh.new()
            R = [[t.verts.new(p) for p in q] for q in rings]
            for a, b in zip(R, R[1:]):
                for i in range(n):
                    t.faces.new((b[i], b[(i + 1) % n], a[(i + 1) % n], a[i]))
            if cap == "top":
                t.faces.new(R[0])
            else:
                t.faces.new(R[-1][::-1])
                t.faces.new(R[0])
            bmesh.ops.triangulate(t, faces=t.faces[:])
            self._take(mat, t, M)

    def tree(self, a, b, rad, r):
        """A street tree that came down: the trunk bends and tapers, its limbs are torn off short, the bark goes round it (u) and along it (v)."""
        a, b = Vector(a), Vector(b)
        bm = self.bm("M_L2_Wood")
        lay = bm.loops.layers.uv.get("own") or bm.loops.layers.uv.new("own")
        def limb(p0, p1, r0, r1, seg, bend):
            d = p1 - p0
            l = d.length
            t = d.normalized()
            s = t.cross(Vector((0, 0, 1)))
            s = s.normalized() if s.length > 0.05 else Vector((1, 0, 0))
            u = t.cross(s).normalized()
            n = max(3, int(l / 0.45))
            q, f = r.uniform(0, 9), r.uniform(0.6, 1.4)
            rows = []
            for i in range(n + 1):
                k = i / n
                c = p0 + d * k + (s * math.sin(k * 3.1 * f + q) + u * math.cos(k * 2.3 + q)) * bend * l * 0.5 * math.sin(math.pi * min(1.0, k + 0.05))
                rr = r0 + (r1 - r0) * k
                rows.append([bm.verts.new(c + (s * math.cos(2 * math.pi * j / seg) + u * math.sin(2 * math.pi * j / seg)) * rr * (1 + 0.10 * math.sin(j * 2.4 + q) + 0.05 * math.sin(i * 1.9 + j))) for j in range(seg)])
            turns = max(1, round(2 * math.pi * r0 / 0.5))
            for i in range(n):
                for j in range(seg):
                    g = bm.faces.new((rows[i][j], rows[i][(j + 1) % seg], rows[i + 1][(j + 1) % seg], rows[i + 1][j]))
                    for lp, (uu, vv) in zip(g.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                        lp[lay].uv = (uu / seg * turns * 0.5, vv * l / n)
                    g.tag = g.smooth = True
            for row, e in ((rows[0][::-1], -1), (rows[-1], 1)):                    # splintered ends
                c = sum((v.co for v in row), Vector()) / seg + t * e * r0 * 0.4
                m = bm.verts.new(c)
                for j in range(seg):
                    g = bm.faces.new((row[j], row[(j + 1) % seg], m))
                    g.tag = True
                    for lp, uv_ in zip(g.loops, ((0, 0), (0.1, 0), (0.05, 0.2))):
                        lp[lay].uv = uv_
            return rows
        limb(a, b, rad, rad * 0.55, 11, 0.05)
        L_ = (b - a).length
        t = (b - a).normalized()
        for i in range(r.randint(5, 8)):
            k = r.uniform(0.35, 0.97)
            p = a + (b - a) * k
            w = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.1, 1.0))).normalized()
            w = (w + t * r.uniform(0.3, 0.9)).normalized()
            q = rad * (0.42 - 0.18 * k) * r.uniform(0.6, 1.1)
            l = r.uniform(0.35, 1.9) * (1.3 - 0.4 * k)
            rows = limb(p, p + w * l, q, q * 0.55, 7, 0.10)
            if l > 0.9 and r.random() < 0.7:
                e = p + w * l * 0.7
                limb(e, e + (w + Vector((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(-0.2, 0.6)))).normalized() * l * 0.55, q * 0.5, q * 0.22, 5, 0.12)

    def objects(self, prefix, smooth=()):
        obs = []
        for mat, bm in self.parts.items():
            uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
            bm.normal_update()
            own = bm.loops.layers.uv.get("own")
            uv = bm.loops.layers.uv["UVMap"]
            for f in bm.faces:
                if own is not None and f.tag:
                    for lp in f.loops:
                        lp[uv].uv = lp[own].uv
                    continue
                n = f.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                u, v = [(1, 2), (0, 2), (0, 1)][ax]
                for lp in f.loops:
                    lp[uv].uv = (lp.vert.co[u], lp.vert.co[v])
                f.smooth = mat in smooth
            if own is not None:
                bm.loops.layers.uv.remove(own)
            bmesh.ops.transform(bm, matrix=self.matrix, verts=bm.verts)
            me = bpy.data.meshes.new(prefix + "_" + mat)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(material(mat))
            ob = bpy.data.objects.new(prefix + "_" + mat, me)
            bpy.context.scene.collection.objects.link(ob)
            obs.append(ob)
        self.parts = {}
        return obs


def join(obs, name):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


# ------------------------------------------------------------------ the ground
def slab_top_world(M, x, y, z_local=0.0):
    return (M @ Vector((x, y, z_local))).z


def cone_z(x, y):
    """The debris cone: high against the shaft wall to the west, falling east, steeper toward the flooded hollow."""
    fall = 0.13 * x + 0.0016 * max(0.0, x - 20.0) ** 2
    return -DEPTH + 1.2 - fall - 0.04 * abs(y) + 1.6 * noise2(x / 9.0, y / 9.0, 3) + 0.5 * noise2(x / 2.7, y / 2.9, 7)


def block_local(x, y, z=None):
    """Where a world point is in a piece's own frame (A west of the crack, B east), and which piece it's over."""
    inv = BLOCK_A.inverted()
    p = inv @ Vector((x, y, -DEPTH if z is None else z))
    if p.x >= CRACK_X:
        p = BLOCK_B.inverted() @ Vector((x, y, -DEPTH if z is None else z))
        return p, BLOCK_B
    return p, BLOCK_A


def footprint_distance(px, py):
    """How far outside the block's footprint a block-frame point is (negative inside)."""
    dx = max(BLOCK_X0 - px, px - BLOCK_X1)
    dy = max(BLOCK_Y0 - py, py - BLOCK_Y1)
    return max(dx, dy)


def ground_z(x, y):
    """The surface you walk on outside the block: the cone, banked up against the block's edges."""
    z = cone_z(x, y)
    p, M = block_local(x, y)
    d = footprint_distance(p.x, p.y)
    if d < 0.0:
        return slab_top_world(M, p.x, p.y, -SLAB_T - 0.5)          # under the slab, out of sight
    if d < 7.0:
        # rubble banked against the edge: half a metre proud of the slab at the edge, the cone's own surface 7 m out
        top = slab_top_world(M, max(BLOCK_X0, min(BLOCK_X1, p.x)), max(BLOCK_Y0, min(BLOCK_Y1, p.y)), 0.0)
        w = (1.0 - d / 7.0) ** 1.6
        z = z * (1 - w) + (top + 0.5 * (1.0 - d / 7.0)) * w
    return z


FINE = (-50.0, 74.0, -46.0, 46.0)      # where people walk: x0, x1, y0, y1


def cone_detail(x, y, w):
    """What the 2 m grid leaves out: heaps and hollows a stride across, a few cm either way. mesh_ground() stays right within a hand's height."""
    return w * (0.045 * noise2(x * 2.3, y * 2.1, 13) + 0.030 * noise2(x * 5.1 + 3.0, y * 4.7, 17) + 0.05 * max(0.0, noise2(x * 0.9, y * 1.1, 23)) ** 2)


def build_cone(B):
    """The cone as one sheet: its shape on a 2 m grid (what everything is placed on), its surface cut to 40 cm where people walk."""
    bm = B.bm("M_L2_Debris")
    S, N = 2.0, 95
    H = {(i, j): ground_z(-70.0 + i * S, -95.0 + j * S) for i in range(N + 1) for j in range(N + 1)}
    k = 5
    vs = {}
    def vert(a, b):                                   # in steps of S / k
        if (a, b) not in vs:
            i, j = min(a // k, N - 1), min(b // k, N - 1)
            f, g = a / k - i, b / k - j
            z = H[i, j] * (1 - f) * (1 - g) + H[i + 1, j] * f * (1 - g) + H[i, j + 1] * (1 - f) * g + H[i + 1, j + 1] * f * g
            x, y = -70.0 + a * S / k, -95.0 + b * S / k
            edge = min(x - FINE[0], FINE[1] - x, y - FINE[2], FINE[3] - y)
            if edge > 0.0:
                z += cone_detail(x, y, min(1.0, edge / 3.0))
            vs[a, b] = bm.verts.new((x, y, z))
        return vs[a, b]
    for j in range(N):
        for i in range(N):
            x, y = -70.0 + i * S, -95.0 + j * S
            if x >= FINE[0] and x + S <= FINE[1] and y >= FINE[2] and y + S <= FINE[3]:
                for b in range(k):
                    for a in range(k):
                        A, C = i * k + a, j * k + b
                        bm.faces.new((vert(A, C), vert(A + 1, C), vert(A + 1, C + 1), vert(A, C + 1)))
            else:
                # a coarse cell; along the fine field it takes that field's points into its own edge, so no crack opens
                ring = [(i * k, j * k), (i * k + k, j * k), (i * k + k, j * k + k), (i * k, j * k + k)]
                out = []
                for (a0, b0), (a1, b1), (di, dj) in zip(ring, ring[1:] + ring[:1], ((0, -1), (1, 0), (0, 1), (-1, 0))):
                    x2, y2 = x + di * S, y + dj * S
                    fine = x2 >= FINE[0] and x2 + S <= FINE[1] and y2 >= FINE[2] and y2 + S <= FINE[3]
                    n = k if fine else 1
                    out += [vert(a0 + (a1 - a0) * q // n, b0 + (b1 - b0) * q // n) for q in range(n)]
                bm.faces.new(out)
    # the flooded hollow at the foot: still water under a scum of dust
    B.box("M_City_Water", (62.0, -95.0, -DEPTH - 12.62), (120.0, 95.0, -DEPTH - 12.6))


def build_wall(B):
    """The shaft wall: a 150 m arc to the west, limestone in beds a stride high, each broken into blocks that stand out or have
    gone, the soil and the street's own layers at the top, leaning out where the ground above has slumped. Fine up to 26 m over the cone,
    where a lamp reaches it, coarse above."""
    R, CX = 150.0, 85.0
    bm_r = B.bm("M_L2_Rock")
    a0, a1 = math.radians(140.0), math.radians(220.0)
    r = random.Random(1890)
    z0, z1 = -DEPTH - 16.0, 2.0
    beds, z = [], z0
    while z < z1:
        h = r.choice((0.45, 0.7, 0.95, 1.3, 1.8)) * r.uniform(0.8, 1.2)
        joints, s = [], r.uniform(0.0, 3.0)
        while s < 215.0:
            joints.append((s, r.gauss(0.0, 0.10) - (0.55 if r.random() < 0.07 else 0.0), r.uniform(-0.05, 0.05)))
            s += r.uniform(1.0, 4.2) * (0.6 + 0.4 * h)
        beds.append((z, z + h, r.uniform(-0.30, 0.38) + (0.55 if r.random() < 0.16 else 0.0), joints))
        z += h
    zs = [z0]
    while zs[-1] < z1 - 0.2:
        zs.append(zs[-1] + (0.24 if zs[-1] < -DEPTH + 26.0 else 1.6))
    import bisect
    starts = [[j[0] for j in b[3]] for b in beds]
    tops = [b[1] for b in beds]
    fine, coarse = 520, 130
    def point(a, z):
        k = min(bisect.bisect_right(tops, z), len(beds) - 1)
        lo, hi, out, joints = beds[k]
        s = (a - a0) * R
        q = max(0, bisect.bisect_right(starts[k], s) - 1)
        js, jo, jt = joints[q]
        nxt = joints[q + 1][0] if q + 1 < len(joints) else js + 3.0
        near = min(s - js, nxt - s)
        gap = 0.16 * max(0.0, 1.0 - near / 0.22) if near >= 0 else 0.0          # the joint is worn open
        seam = 0.22 * max(0.0, 1.0 - min(z - lo, hi - z) / 0.16)                 # and so is the bed's edge
        d = out + jo + jt * (s - js) - gap - seam
        d += 0.10 * noise2(s * 1.7, z * 2.1, 11) + 1.5 * noise2(s / 9.0, z / 7.0, 11)
        lean = 6.0 * ((z + 12.0) / 12.0) ** 2 if z > -12.0 else 0.0
        rr = R - d - lean
        return (CX + rr * math.cos(a), rr * math.sin(a), z)
    rows = []
    for z in zs:
        n = fine if z < -DEPTH + 26.0 else coarse
        rows.append([bm_r.verts.new(point(a0 + (a1 - a0) * i / n, z)) for i in range(n + 1)])
    for lo, hi in zip(rows, rows[1:]):
        if len(lo) == len(hi):
            for i in range(len(lo) - 1):
                bm_r.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
        else:
            m = (len(lo) - 1) // (len(hi) - 1)
            for i in range(len(hi) - 1):
                bm_r.faces.new([lo[i * m]] + [hi[i], hi[i + 1]] + [lo[i * m + q] for q in range(m, 0, -1)])


def build_debris(B):
    """Slabs of road, lumps of concrete and brick, trunks of street trees, strewn on the cone (not on the block)."""
    placed = 0
    for n in range(240):
        x, y = rnd.uniform(-55.0, 78.0), rnd.uniform(-80.0, 80.0)
        p, _ = block_local(x, y)
        if footprint_distance(p.x, p.y) < 1.5 or (30.0 < x < 52.0 and -2.0 < y < 26.0):   # clear of the block and the bus
            continue
        z = ground_z(x, y)
        kind = rnd.random()
        if kind < 0.18:      # a plate of road with its asphalt on
            sx, sy = rnd.uniform(2.5, 6.0), rnd.uniform(2.0, 4.5)
            rot = Euler((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.28)))
            B.plate((x, y, z + 0.22), (sx, sy, 0.50), rot, random.Random(n + 7000))
        elif kind < 0.30:    # a tree
            L = rnd.uniform(4.0, 8.0)
            h = rnd.uniform(0, 6.28)
            a = Vector((x, y, z + 0.25))
            B.tree(a, a + Vector((math.cos(h) * L, math.sin(h) * L, rnd.uniform(-0.5, 1.5))), rnd.uniform(0.12, 0.22), random.Random(n + 3000))
        elif kind < 0.62:
            s = rnd.uniform(0.5, 1.8)
            B.chunk("M_HC_BrokenCore", (x, y, z + 0.2 * s), (s * rnd.uniform(0.8, 1.6), s, s * 0.7), seed=n)
        else:
            s = rnd.uniform(0.3, 1.0)
            B.chunk("M_HC_Brick", (x, y, z + 0.15 * s), (s * 1.4, s, s * 0.6), seed=n + 1000)
        placed += 1
    return placed


# ------------------------------------------------------------------ the block
def jagged(B, mat, x0, x1, y0, y1, z0, z1, seed):
    """A slab whose edges are broken: the outline wanders, the core shows at the sides."""
    r = random.Random(seed)
    bm = B.bm(mat)
    pts = []
    for (ax, ay, bx, by, n) in ((x0, y0, x1, y0, 14), (x1, y0, x1, y1, 8), (x1, y1, x0, y1, 14), (x0, y1, x0, y0, 8)):
        for k in range(n):
            t = k / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            nx, ny = (by - ay), -(bx - ax)
            L = math.hypot(nx, ny) or 1.0
            j = r.uniform(-0.9, 0.7)
            pts.append((x + nx / L * j, y + ny / L * j))
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bot = [bm.verts.new((x + r.uniform(-0.4, 0.4), y + r.uniform(-0.4, 0.4), z0 + r.uniform(-0.3, 0.2))) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(len(pts)):
        k = (i + 1) % len(pts)
        bm.faces.new((top[i], top[k], bot[k], bot[i]))


def street(B, x0, x1, side_street=False):
    """Road, kerbs, pavements and markings on a piece, in its own frame (road top z = 0)."""
    inset = 0.7
    B.box("M_REF_Asphalt", (x0 + inset, -ROAD_HALF, -0.10), (x1 - inset, ROAD_HALF, 0.0))
    for s in (-1, 1):
        y0, y1 = sorted((s * ROAD_HALF, s * (ROAD_HALF + PAVE)))
        k0, k1 = (ROAD_HALF, ROAD_HALF + 0.15) if s > 0 else (-ROAD_HALF - 0.15, -ROAD_HALF)
        B.box("M_HC_Concrete", (x0 + inset, k0, -0.10), (x1 - inset, k1, KERB_H + 0.01))      # the kerb stones
        B.box("M_City_Paving", (x0 + inset, y0, -0.10), (x1 - inset, y1, KERB_H))
    # the centre line: 3 m dashes, 6 m gaps; double yellows by the north kerb
    x = x0 + inset + 1.0
    while x + 3.0 < x1 - inset:
        B.box("M_City_LineWhite", (x, -0.05, 0.0), (x + 3.0, 0.05, 0.006))
        x += 9.0
    for dy in (0.15, 0.40):
        B.box("M_City_LineYellow", (x0 + inset, ROAD_HALF - dy - 0.05, 0.0), (x1 - inset, ROAD_HALF - dy + 0.05, 0.006))
    if side_street:
        # the side street north at the east end, its kerbs and the give-way line across its mouth
        B.box("M_REF_Asphalt", (SIDE_X0, ROAD_HALF + PAVE - 0.3, -0.10), (SIDE_X1, BLOCK_Y1 - inset, 0.0))
        B.box("M_City_Paving", (SIDE_X1, ROAD_HALF, -0.10), (x1 - inset, BLOCK_Y1 - inset, KERB_H))
        # a margin of paving along the shop's gable, whose foot is at the height of the kerbs
        B.box("M_City_Paving", (SIDE_X0 - 0.10, ROAD_HALF + PAVE, -0.10), (SIDE_X0 + 0.34, BLOCK_Y1 - inset, KERB_H))
        B.box("M_HC_Concrete", (SIDE_X0 + 0.34, ROAD_HALF + PAVE, -0.10), (SIDE_X0 + 0.47, BLOCK_Y1 - inset, KERB_H + 0.004))
        for gx in range(int((SIDE_X1 - SIDE_X0) / 0.9)):
            B.box("M_City_LineWhite", (SIDE_X0 + 0.2 + gx * 0.9, ROAD_HALF + PAVE + 0.2, 0.0), (SIDE_X0 + 0.8 + gx * 0.9, ROAD_HALF + PAVE + 0.4, 0.006))


def south_ruin(B, x0, x1, seed):
    """The south side fell: brick stubs a storey or less high, floors stacked as rubble, a cellar opened up."""
    r = random.Random(seed)
    y_front = -(ROAD_HALF + PAVE)
    x = x0 + 1.0
    while x < x1 - 1.5:
        w = r.uniform(3.0, 6.0)
        h = r.choice((0.6, 1.2, 1.8, 2.6, 3.4)) * r.uniform(0.7, 1.0)
        k_ = seed * 1000 + int(x * 10)
        B.wall((x, y_front - 0.35, KERB_H), (min(x + w, x1 - 1.0), y_front, KERB_H + h), k_)
        if r.random() < 0.5:   # a party wall running back
            B.wall((x, y_front - r.uniform(3.0, 8.0), KERB_H), (x + 0.3, y_front - 0.35, KERB_H + h * r.uniform(0.5, 1.2)), k_ + 1)
        x += w + r.uniform(0.0, 1.5)
    for k in range(90):
        cx, cy = r.uniform(x0 + 1.0, x1 - 1.0), r.uniform(BLOCK_Y0 + 1.0, y_front - 0.6)
        s = r.uniform(0.4, 1.6)
        B.chunk(r.choice(("M_HC_Brick", "M_HC_Brick", "M_HC_BrokenCore")), (cx, cy, KERB_H + s * 0.3), (s * 1.3, s, s * 0.55), seed=seed * 100 + k)
    for k in range(6):    # floor slabs and joists in the heaps
        cx, cy = r.uniform(x0 + 2.0, x1 - 2.0), r.uniform(BLOCK_Y0 + 2.0, y_front - 2.0)
        B.cbox("M_L2_Timber", (cx, cy, KERB_H + 0.9), (r.uniform(3.0, 5.0), 0.22, 0.12), Euler((r.uniform(-0.4, 0.4), r.uniform(-0.6, 0.6), r.uniform(0, 3.14))))


def build_block(BA, BB):
    for B, x0, x1, side in ((BA, BLOCK_X0, CRACK_X, False), (BB, CRACK_X, BLOCK_X1, True)):
        jagged(B, "M_HC_BrokenCore", x0, x1, BLOCK_Y0, BLOCK_Y1, -SLAB_T, -0.1, seed=int(x0 * 10))
        street(B, x0, x1, side)
        south_ruin(B, x0, x1, seed=int(abs(x1) * 10) + 3)
        # the back yards behind the north side: soil and broken fences
        B.box("M_City_Soil", (x0 + 0.7, ROAD_HALF + PAVE + 9.0, -0.10), (min(x1 - 0.7, SIDE_X0) if side else x1 - 0.7, BLOCK_Y1 - 0.7, 0.05))
    # the house that stood in the gap east of the crack, down in a heap against the shop's west wall
    r = random.Random(77)
    for k in range(40):
        s_ = r.uniform(0.4, 1.4)
        BB.chunk(r.choice(("M_HC_Brick", "M_HC_Brick", "M_HC_BrokenCore")), (r.uniform(CRACK_X + 0.8, SIDE_X0 - 12.4), r.uniform(ROAD_HALF + PAVE + 0.5, BLOCK_Y1 - 1.0), KERB_H + s_ * 0.3),
                 (s_ * 1.3, s_, s_ * 0.55), seed=900 + k)
    BB.wall((SIDE_X0 - 12.6, ROAD_HALF + PAVE + 0.2, KERB_H), (SIDE_X0 - 12.3, ROAD_HALF + PAVE + 8.5, 2.6), 77)
    # rebar sticking out of the crack
    for k in range(9):
        y = -12.0 + k * 3.0
        BA.rod("M_HC_Rebar", (CRACK_X - 0.1, y, -0.5), (CRACK_X + 0.3, y + 0.2, -0.2), 0.012, segs=5)


# ------------------------------------------------------------------ the bus, the signal, the camp props
def bus(B):
    """A single-deck city bus, 11.6 x 2.55 x 3.0 m, built standing in its own frame (nose to +X, wheels on z = 0);
    the layout lays it on its side. Maroon and cream, dark glass, the destination dead: '41'."""
    L, W, H = 11.6, 2.55, 3.0
    B.box("M_L2_BusPaint", (-L / 2, -W / 2, 0.35), (L / 2, W / 2, 1.05))
    B.box("M_L2_BusCream", (-L / 2, -W / 2, 1.05), (L / 2, W / 2, 1.15))
    B.box("M_L2_BusPaint", (-L / 2, -W / 2, 2.55), (L / 2, W / 2, H))
    for s in (-1, 1):         # window bays and pillars along both sides
        x = -L / 2 + 0.4
        while x < L / 2 - 2.6:
            B.box("M_L2_BusGlass", (x, s * W / 2 - 0.02, 1.15), (x + 1.35, s * W / 2 + 0.02, 2.55))
            B.box("M_L2_BusPaint", (x + 1.35, s * W / 2 - 0.035, 1.15), (x + 1.5, s * W / 2 + 0.035, 2.55))
            x += 1.5
    B.box("M_L2_BusGlass", (L / 2 - 0.02, -W / 2 + 0.08, 1.0), (L / 2 + 0.03, W / 2 - 0.08, 2.5))   # windscreen
    B.box("M_L2_BusPaint", (L / 2 - 2.6, -W / 2 + 0.05, 1.15), (L / 2 - 0.2, W / 2 - 0.05, 2.55))    # the cab end
    B.box("M_L2_BusGlass", (L / 2 - 2.2, -W / 2 - 0.02, 1.05), (L / 2 - 1.1, -W / 2 + 0.02, 2.5))    # the door
    B.box("M_L2_Black", (L / 2 + 0.01, -0.9, 2.55), (L / 2 + 0.05, 0.9, 2.9))
    B.box("M_L2_BusGlass", (-L / 2 - 0.03, -W / 2 + 0.2, 1.4), (-L / 2 + 0.02, W / 2 - 0.2, 2.4))   # back window
    for xw in (L / 2 - 2.7, -L / 2 + 2.9):
        for s in (-1, 1):
            B.rod("M_City_Rubber", (xw, s * (W / 2 - 0.3), 0.5), (xw, s * (W / 2 + 0.02), 0.5), 0.5, segs=16)
            B.rod("M_City_Galv", (xw, s * (W / 2 + 0.02), 0.5), (xw, s * (W / 2 + 0.04), 0.5), 0.28, segs=12)
    B.box("M_L2_Black", (-L / 2, -W / 2 + 0.1, 0.25), (L / 2, W / 2 - 0.1, 0.36))
    # the route number on the dead display: a text mesh, joined in by the caller
    return (L / 2 + 0.055, 0.0, 2.72)


def text_mesh(txt, size, at, rot, mat):
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.active_object
    t.data.body = txt
    t.data.size = size
    t.data.align_x, t.data.align_y = 'CENTER', 'CENTER'
    t.data.extrude = 0.004
    bpy.ops.object.convert(target='MESH')
    t.data.materials.clear()
    t.data.materials.append(material(mat))
    t.rotation_euler = rot
    t.location = at
    return t


def work_light(B):
    """A tripod LED work light, 1.8 m: three splayed legs, a telescopic mast, a bar with two 50 W heads."""
    top = 1.62
    for k in range(3):
        a = k * 2.094 + 0.3
        B.rod("M_L2_Yellow", (0.0, 0.0, 0.62), (0.62 * math.cos(a), 0.62 * math.sin(a), 0.0), 0.016, segs=6)
        B.cbox("M_City_Rubber", (0.62 * math.cos(a), 0.62 * math.sin(a), 0.01), (0.05, 0.05, 0.02))
    B.rod("M_L2_Yellow", (0, 0, 0.55), (0, 0, 1.25), 0.024, segs=8)
    B.rod("M_L2_Alu", (0, 0, 1.25), (0, 0, top), 0.018, segs=8)
    B.box("M_L2_Black", (-0.03, -0.32, top - 0.02), (0.03, 0.32, top + 0.02))
    for s in (-1, 1):
        y = s * 0.2
        # each head: a black finned housing tipped down 15 degrees, a frosted LED face to +X
        rot = Euler((0.0, math.radians(15.0), 0.0))
        c = Vector((0.04, y, top + 0.05))
        B.cbox("M_L2_Black", c, (0.08, 0.26, 0.21), rot)
        B.cbox("M_L2_LED", c + rot.to_matrix() @ Vector((0.042, 0, 0)), (0.006, 0.23, 0.18), rot)
        B.cbox("M_L2_Yellow", c + Vector((-0.06, 0, 0.12)), (0.02, 0.2, 0.02))
    return Vector((0.09, 0.0, top + 0.03))          # where the light comes from


def generator(B):
    """An open-frame petrol generator, 2.8 kW class: tube frame, tank on top, engine one side, panel the other."""
    L, W, H = 0.60, 0.45, 0.46
    for (x, y) in ((-L / 2, -W / 2), (L / 2, -W / 2), (-L / 2, W / 2), (L / 2, W / 2)):
        B.rod("M_L2_Black", (x, y, 0.0), (x, y, H), 0.013, segs=6)
    for z in (0.02, H):
        for (a, b) in (((-L / 2, -W / 2), (L / 2, -W / 2)), ((-L / 2, W / 2), (L / 2, W / 2)), ((-L / 2, -W / 2), (-L / 2, W / 2)), ((L / 2, -W / 2), (L / 2, W / 2))):
            B.rod("M_L2_Black", (a[0], a[1], z), (b[0], b[1], z), 0.013, segs=6)
    B.box("M_L2_Red", (-0.22, -0.16, H - 0.02), (0.22, 0.16, H + 0.13))          # the tank
    B.rod("M_L2_Black", (0.1, 0.0, H + 0.13), (0.1, 0.0, H + 0.17), 0.035, segs=10)  # its cap
    B.box("M_L2_Black", (-0.24, -0.17, 0.05), (0.05, 0.17, 0.38))                 # engine
    B.rod("M_L2_Alu", (-0.27, -0.06, 0.24), (-0.27, 0.06, 0.24), 0.08, segs=12)    # recoil starter
    B.box("M_L2_Red", (0.06, -0.17, 0.05), (0.27, 0.17, 0.36))                    # alternator housing
    B.box("M_L2_Black", (0.27, -0.12, 0.12), (0.29, 0.12, 0.33))                  # panel: sockets, switch
    B.rod("M_L2_Alu", (-0.05, 0.19, 0.3), (0.2, 0.19, 0.3), 0.03, segs=8)          # muffler


def holdall(B):
    """A black nylon holdall, 70 x 34 x 30 cm, a bit slumped, with its two carry handles and a shoulder strap."""
    bm = B.bm("M_L2_Fabric")
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    for v in vs:
        v.co.z = (v.co.z + 0.5)
        if v.co.z > 0.5:
            v.co.x *= 0.92
            v.co.y *= 0.8
    bmesh.ops.scale(bm, vec=(0.70, 0.34, 0.30), verts=vs)
    for s in (-1, 1):
        B.rod("M_L2_Black", (-0.12, s * 0.06, 0.30), (-0.05, s * 0.06, 0.40), 0.012, segs=5)
        B.rod("M_L2_Black", (-0.05, s * 0.06, 0.40), (0.05, s * 0.06, 0.40), 0.012, segs=5)
        B.rod("M_L2_Black", (0.05, s * 0.06, 0.40), (0.12, s * 0.06, 0.30), 0.012, segs=5)
    B.box("M_L2_Alu", (-0.32, -0.005, 0.295), (0.32, 0.005, 0.305))                # the zip
    B.box("M_L2_Black", (-0.36, -0.03, 0.02), (-0.35, 0.03, 0.26))


def chair(B):
    """A folding camping chair: tube legs crossed, a sagging canvas seat and back, arm rests."""
    w, d = 0.52, 0.5
    for s in (-1, 1):
        B.rod("M_L2_Black", (-d / 2, s * w / 2, 0.0), (d / 2, s * w / 2, 0.45), 0.011, segs=6)
        B.rod("M_L2_Black", (d / 2, s * w / 2, 0.0), (-d / 2, s * w / 2, 0.85), 0.011, segs=6)
        B.rod("M_L2_Black", (-d / 2, s * w / 2, 0.62), (d / 2, s * w / 2, 0.62), 0.011, segs=6)
    B.box("M_L2_Canvas", (-d / 2 + 0.03, -w / 2, 0.38), (d / 2 - 0.03, w / 2, 0.42))
    B.cbox("M_L2_Canvas", (-d / 2 + 0.06, 0.0, 0.64), (0.03, w, 0.42), Euler((0.0, math.radians(-14.0), 0.0)))


def cool_box(B):
    B.box("M_L2_White", (-0.28, -0.19, 0.0), (0.28, 0.19, 0.32))
    B.box("M_L2_Canvas", (-0.29, -0.2, 0.32), (0.29, 0.2, 0.37))
    B.rod("M_L2_Black", (-0.2, 0.0, 0.37), (0.2, 0.0, 0.37), 0.015, segs=6)


def bolt_cutters(B):
    """900 mm bolt cutters lying flat: red handles, steel jaws."""
    for s in (-1, 1):
        B.rod("M_L2_Red", (-0.45, s * 0.05, 0.02), (0.15, s * 0.015, 0.02), 0.014, segs=6)
        B.rod("M_City_Galv", (0.15, s * 0.015, 0.02), (0.38, s * 0.004, 0.02), 0.016, segs=6)
    B.cbox("M_City_Galv", (0.42, 0.0, 0.02), (0.08, 0.04, 0.025))


def cowl(B, mat, x0, x1, z, r0=0.112, r1=0.12, n=12):
    """A signal hood: a half tube over the top of the lens, open underneath, from the backboard out to x1."""
    bm = B.bm(mat)
    rings = []
    for x in (x0, x1):
        drop = 0.0 if x == x0 else 0.012                     # the cowl's lip dips a little, as they do
        outer = [bm.verts.new((x, r1 * math.cos(math.pi * i / n), z - drop + r1 * math.sin(math.pi * i / n))) for i in range(n + 1)]
        inner = [bm.verts.new((x, r0 * math.cos(math.pi * i / n), z - drop + r0 * math.sin(math.pi * i / n))) for i in range(n + 1)]
        rings.append((outer, inner))
    (o0, i0), (o1, i1) = rings
    for i in range(n):
        bm.faces.new((o0[i], o0[i + 1], o1[i + 1], o1[i]))
        bm.faces.new((i0[i], i1[i], i1[i + 1], i0[i + 1]))
        bm.faces.new((o1[i], o1[i + 1], i1[i + 1], i1[i]))
        bm.faces.new((o0[i], i0[i], i0[i + 1], o0[i + 1]))
    for k in (0, n):
        bm.faces.new((o0[k], o1[k], i1[k], i0[k]))


def signal(B):
    """A UK three-aspect traffic signal: a grey pole, two heads back to back on a bracket, black with backboards
    edged in white, red over amber over green, hoods over each lens."""
    B.rod("M_City_Galv", (0, 0, 0), (0, 0, 3.4), 0.057, segs=10)
    B.rod("M_City_Galv", (0, 0, 0), (0, 0, 0.25), 0.09, segs=10)
    for s in (-1, 1):
        cx = s * 0.17
        B.box("M_L2_Black", (cx - 0.12, -0.17, 2.3), (cx + 0.12, 0.17, 3.3))         # head
        B.box("M_L2_White", (cx + s * 0.12, -0.31, 2.18), (cx + s * 0.125, 0.31, 3.42))  # backboard border
        B.box("M_L2_Black", (cx + s * 0.121, -0.29, 2.2), (cx + s * 0.13, 0.29, 3.4))
        for k, mat in enumerate(("M_L2_SigRed", "M_L2_SigAmber", "M_L2_SigGreen")):
            z = 3.05 - k * 0.31
            # the lens faces outward from the pole, on the backboard's face: -X on one head, +X on the other
            # (Dec 16: they were on the heads' inner faces, looking at each other across the gap)
            B.rod(mat, (cx + s * 0.13, 0.0, z), (cx + s * 0.15, 0.0, z), 0.1, segs=16)
            cowl(B, "M_L2_Black", cx + s * 0.13, cx + s * 0.31, z)                                         # its hood
    B.box("M_L2_Black", (-0.08, -0.07, 1.0), (0.08, 0.07, 1.2))                     # push-button unit


# ------------------------------------------------------------------ layout
def ue_xform(M, scale=1.0):
    """A Blender world matrix as Unreal: location in cm (Y flipped), quaternion (x, y, z, w) mirrored the same way."""
    loc, q, _ = M.decompose()
    return {"loc_cm": [round(loc.x * 100, 1), round(-loc.y * 100, 1), round(loc.z * 100, 1)],
            "quat": [round(-q.x, 6), round(q.y, 6), round(-q.z, 6), round(q.w, 6)], "scale": scale}


def ue_dir(v):
    return [round(v.x, 5), round(-v.y, 5), round(v.z, 5)]


def at_block(M, x, y, z, yaw_deg=0.0):
    return M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')


def on_ground(x, y, yaw_deg=0.0, dz=0.0):
    return Matrix.Translation((x, y, ground_z(x, y) + dz)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')


def mesh_ground(x, y):
    """The cone as the game has it: ground_z on build_cone's 2 m grid, bilinear between the vertices (within a few cm of
    either way its quads are split). Finer bumps in ground_z aren't in the mesh, so placing on ground_z can float or bury."""
    S = 2.0
    fi, fj = (x + 70.0) / S, (y + 95.0) / S
    i, j = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i, fj - j
    x0, y0 = -70.0 + i * S, -95.0 + j * S
    return (ground_z(x0, y0) * (1 - a) * (1 - b) + ground_z(x0 + S, y0) * a * (1 - b) + ground_z(x0, y0 + S) * (1 - a) * b
            + ground_z(x0 + S, y0 + S) * a * b)


def tip_slab(name, x, y, yaw_deg, back=1.4, front=1.8, width=2.0, thick=0.22, ridge=0.3):
    """A slab of the street lying across the rubble (World/TDTipSlab), balanced on a ridge at (x, y): its back end rests
    on the slope, its front end (yaw_deg, downhill) hangs over a dip. The ridge is raised until nothing pokes through the
    slab at rest; it tips until the front half first meets the rubble."""
    c, s_ = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def g(u, v):   # ground at u along the slab, v across it
        return mesh_ground(x + c * u - s_ * v, y + s_ * u + c * v)

    across = (-width * 0.45, 0.0, width * 0.45)
    backs = [(-back * k / 4.0, v) for k in range(1, 4) for v in across]   # its end rests on the ground: not checked
    fronts = [(front * k / 4.0, v) for k in range(1, 5) for v in across]
    g0 = max(g(0.0, v) for v in across)
    gb = max(g(-back, v) for v in across) - 0.05   # its end bedded a little into the rubble
    pz = g0 + ridge
    for _ in range(40):
        pitch = math.atan2(pz - gb, back)
        if all(g(u, v) <= pz + u * math.tan(pitch) - 0.02 for u, v in backs + fronts):
            break
        pz += 0.05
    pitch = math.atan2(pz - gb, back)
    down = max(math.atan2(g(u, v) - pz, u) for u, v in fronts)     # where the front half first meets the rubble
    tip = math.degrees(pitch - down)
    return dict(kind="tip", name=name, loc_cm=[round(x * 100.0, 1), round(-y * 100.0, 1), round(pz * 100.0, 1)],
                pitch=round(math.degrees(pitch), 2), yaw=round(-yaw_deg, 2), size_cm=[(back + front) * 100.0, width * 100.0,
                thick * 100.0], back_cm=back * 100.0, tip_deg=round(tip, 2), ridge_cm=round((pz - g0) * 100.0, 1))


def layout():
    L = {"level": "L_L2_DaltonStreet", "units": "Unreal cm; quat x, y, z, w", "depth_m": DEPTH, "meshes": [], "city": [],
         "lights": [], "actors": []}
    top = KERB_H
    north = ROAD_HALF + PAVE
    # the north side, from the city's own meshes (they face -Y, their origin at the front middle of the footprint)
    # a terrace of five west of the crack; east of it a gap where a house came down, then Mr. Okafor's corner shop
    # (the city's ShopCorner, 12 m wide) with its east wall on the side street
    for mesh, x, M in (("SM_City_Terrace5", -15.0, BLOCK_A), ("SM_City_ShopCorner", SIDE_X0 - 6.0, BLOCK_B)):
        L["city"].append(dict(mesh=mesh, **ue_xform(at_block(M, x, north, top)), tags=["TD_L2_Block"]))
    for mesh, x, y, yaw, M in (("SM_City_Lamp", -22.0, north, 0.0, BLOCK_A), ("SM_City_Lamp", 1.5, north, 0.0, BLOCK_B),
                               ("SM_City_Lamp", -6.0, -north, 180.0, BLOCK_A), ("SM_City_Bin", -10.0, north - 0.5, 0.0, BLOCK_A),
                               ("SM_City_Bin", 13.0, north - 0.5, 0.0, BLOCK_B), ("SM_City_Bollard", SIDE_X0 - 0.35, north - 0.35, 0.0, BLOCK_B),
                               ("SM_City_Bollard", SIDE_X1 + 0.35, north - 0.35, 0.0, BLOCK_B)):
        L["city"].append(dict(mesh=mesh, **ue_xform(at_block(M, x, y, top, yaw)), tags=["TD_L2_Block"]))
    # cars still parked: along the north kerb (nose east), two on the south, one shunted crooked by the crack
    cars = (("SM_City_CarHatch", -24.0, 2.6, 0.0, BLOCK_A), ("SM_City_CarSedan", -18.6, 2.6, 0.0, BLOCK_A),
            ("SM_City_CarWagon", -12.9, 2.6, 0.0, BLOCK_A), ("SM_City_CarCompact", -4.6, 2.3, 9.0, BLOCK_A),
            ("SM_City_CarMilano", 4.5, 2.6, 0.0, BLOCK_B), ("SM_City_CarSUV", 10.5, 2.6, 0.0, BLOCK_B),
            ("SM_City_CarMinivan", -20.0, -2.6, 180.0, BLOCK_A), ("SM_City_CarCarter", 1.5, -2.6, 186.0, BLOCK_B))
    for mesh, x, y, yaw, M in cars:
        L["city"].append(dict(mesh=mesh, **ue_xform(at_block(M, x, y, 0.0, yaw)), tags=["TD_L2_Block", "TD_L2_Car"]))
    # the traffic signal on the corner by the shop, blinking amber on its battery
    sig = at_block(BLOCK_B, SIDE_X0 - 0.4, ROAD_HALF + 0.45, top, 0.0)
    L["meshes"].append(dict(mesh="SM_L2_Signal", **ue_xform(sig), tags=["TD_Blink"]))
    for s in (-1, 1):
        p = sig @ Vector((s * 0.4, 0.0, 2.74))
        L["lights"].append(dict(kind="point", loc_cm=ue_xform(Matrix.Translation(p))["loc_cm"], lumens=60.0, color=[255, 150, 30],
                                radius_cm=900.0, tags=["TD_Blink"], name="Signal_Amber_%d" % (s + 1)))
    # the looters' camp in the side street, in the lee of the shop's east wall, lights still on, generator running
    camp = {}
    for name, mesh, x, y, yaw in (("WorkLight_1", "SM_L2_WorkLight", 17.6, 6.6, 35.0), ("WorkLight_2", "SM_L2_WorkLight", 23.2, 12.3, 215.0),
                                  ("Generator", "SM_L2_Generator", 23.0, 6.9, 80.0), ("Chair_1", "SM_L2_Chair", 19.6, 10.4, 160.0),
                                  ("Chair_2", "SM_L2_Chair", 21.2, 11.3, 230.0),
                                  ("BoltCutters", "SM_L2_BoltCutters", 18.6, 12.4, 75.0), ("Holdall_2", "SM_L2_Holdall", 22.4, 9.6, 115.0)):
        M = at_block(BLOCK_B, x, y, 0.0, yaw)
        camp[name] = M
        L["meshes"].append(dict(mesh=mesh, name=name, **ue_xform(M), tags=["TD_L2_Camp"]))
    for name in ("WorkLight_1", "WorkLight_2"):
        M = camp[name]
        src = M @ Vector((0.16, 0.0, 1.66))
        d = (M.to_3x3() @ Vector((math.cos(math.radians(15)), 0.0, -math.sin(math.radians(15))))).normalized()
        L["lights"].append(dict(kind="spot", name=name + "_Beam", loc_cm=ue_xform(Matrix.Translation(src))["loc_cm"], dir=ue_dir(d),
                                lumens=4500.0, color=[236, 242, 255], inner_deg=40.0, outer_deg=62.0, radius_cm=3500.0, tags=["TD_L2_Camp"]))
    hold = at_block(BLOCK_B, 20.2, 7.6, 0.0, 15.0)
    L["actors"].append(dict(kind="loot", name="Holdall_Pistol", mesh="SM_L2_Holdall", display="black holdall", pistol=True, rounds=7, **ue_xform(hold)))
    L["actors"].append(dict(kind="loot", name="CoolBox_Loot", mesh="SM_L2_CoolBox", display="cool box", pistol=False,
                            **ue_xform(at_block(BLOCK_B, 20.6, 9.0, 0.0, 20.0))))
    L["actors"].append(dict(kind="sound", name="GeneratorHum", sound="S_TD_L2_Generator", loc_cm=ue_xform(camp["Generator"])["loc_cm"], radius_cm=4000.0))
    # Bus 41 on its side below the block, across the slope, its roof toward the camp: it hides the man beyond it
    bus_at = Vector((41.5, 13.5, 0.0))
    bus_M = Matrix.Translation((bus_at.x, bus_at.y, ground_z(bus_at.x, bus_at.y) + 1.27)) @ Matrix.Rotation(math.radians(96.0), 4, 'Z') \
        @ Matrix.Rotation(math.radians(-90.0), 4, 'X') @ Matrix.Translation((0.0, 0.0, -1.275))
    L["meshes"].append(dict(mesh="SM_L2_Bus", name="Bus41", **ue_xform(bus_M), tags=["TD_L2_Bus"]))
    # the looter who won't switch his light off, working the far side of the bus; the Glim's way in from the hollow
    lx, ly = 50.5, 14.5
    L["actors"].append(dict(kind="looter", name="Looter_LastLight", **ue_xform(on_ground(lx, ly, 175.0, 0.0))))
    gx, gy = 66.0, -6.0
    L["actors"].append(dict(kind="glimfrom", name="GlimFrom", **ue_xform(on_ground(gx, gy, 120.0, 0.6))))
    # the set piece fires once you're at the camp
    trig = at_block(BLOCK_B, 20.5, 9.5, 1.0)
    L["actors"].append(dict(kind="setpiece", name="SetPiece_LastLight", half_cm=[700.0, 700.0, 300.0], delay_s=8.0, **ue_xform(trig)))
    # loose debris that can go (World/TDSlideZone): grit trickles first, then the slope pours down and takes you with it.
    # The bank of rubble against the block's east edge, below the camp, and the slope north of the bus; +X downhill.
    for name, (bx, by), half, yaw in (("Slide_EastBank", (31.5, 8.0), (400.0, 650.0, 300.0), 12.0),
                                      ("Slide_BusNorth", (39.0, 23.0), (500.0, 500.0, 300.0), 0.0)):
        x, y = (bx * math.cos(math.radians(12.0)) - by * math.sin(math.radians(12.0)), bx * math.sin(math.radians(12.0)) + by * math.cos(math.radians(12.0))) \
            if name == "Slide_EastBank" else (bx, by)
        L["actors"].append(dict(kind="slide", name=name, half_cm=list(half), **ue_xform(on_ground(x, y, yaw, 1.0))))
    # the flooded hollow at the foot of the cone: wade in, slower the deeper it gets, and no further than chest deep
    L["actors"].append(dict(kind="wade", name="Wade_Hollow", surface_cm=round((-DEPTH - 12.6) * 100, 1),
                            half_cm=[3200.0, 9600.0, 1300.0], loc_cm=[9300.0, 0.0, round((-DEPTH - 12.6) * 100 - 1250.0, 1)]))
    # sewer gas (H2S) lying on the flooded hollow's water: full strength to 60 cm above it, gone 2 m up; you smell it
    # and the detector alarms as you get down to the water's edge, and wading in puts your face in it
    L["actors"].append(dict(kind="gas", name="Gas_Hollow", floor_cm=round((-DEPTH - 12.6) * 100, 1), full_cm=60.0,
                            fade_cm=140.0, edge_cm=500.0, peak_ppm=300.0, half_cm=[3400.0, 9800.0, 800.0],
                            loc_cm=[9300.0, 0.0, round((-DEPTH - 12.6) * 100 + 400.0, 1)]))
    # a slab that tips, on the bank above the flooded hollow: it drops you toward the water
    L["actors"].append(tip_slab("Tip_Bank", 64.0, -28.0, -15.0))
    # Camp 1 (mission 2.2, "Build Camp 1"): the rescuers' kit bag, red lantern and bench on the terrace's pavement at the
    # block's west end, 35 m from the looters' white lights and out of their line; facing the road
    L["actors"].append(dict(kind="camp", name="Camp1", display="Camp 1, Dalton Street",
                            **ue_xform(at_block(BLOCK_A, -19.0, ROAD_HALF + 0.95, KERB_H, -90.0))))
    # where you come in: on the block's high west end, on the pavement, facing east down the street
    L["actors"].append(dict(kind="start", name="PlayerStart_Slump", **ue_xform(at_block(BLOCK_A, -25.0, -(ROAD_HALF + 1.0), top + 1.0, 0.0))))
    # far above: the night, through the hole 90 m up (a dim moon, the city's glow on the haze)
    L["lights"].append(dict(kind="moon", name="Moon", dir=ue_dir(Vector((0.35, 0.25, -1.0)).normalized()), lux=0.25, color=[175, 190, 255]))
    return L


# ------------------------------------------------------------------ export
def export_fbx(obs, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)


def tris(obs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)


def prop(name, fn, extra=None):
    B = Builder()
    ret = fn(B)
    obs = B.objects(name)
    if extra is not None:
        obs.append(extra(ret))
    ob = join(obs, name)
    return ob, ret


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(EXPORT, exist_ok=True)
    out = {"files": {}, "tris": {}}
    # the level: cone, wall, debris (world frame) and the two pieces of the block (their own frames)
    W = Builder()
    build_cone(W)
    build_wall(W)
    out["debris"] = build_debris(W)
    BA, BB = Builder(BLOCK_A), Builder(BLOCK_B)
    build_block(BA, BB)
    level = W.objects("L2W", smooth=("M_L2_Debris", "M_L2_Rock")) + BA.objects("L2A") + BB.objects("L2B")
    # the flooded hollow's water is its own mesh: you wade into it, so it has no collision in the game (Dec 16: it was a
    # section of the ground mesh, and you could walk across the top of it)
    water = [o for o in level if o.data.materials and o.data.materials[0].name == "M_City_Water"]
    level = [o for o in level if o not in water]
    for o in water:
        o.name = o.data.name = "SM_L2_Water"
        export_fbx([o], os.path.join(EXPORT, "SM_L2_Water.fbx"))
        out["tris"]["SM_L2_Water"] = tris([o])
        o.hide_set(True)
    lv = join(level, "SM_L2_Dalton")
    export_fbx([lv], os.path.join(EXPORT, "SM_L2_Dalton.fbx"))
    out["tris"]["SM_L2_Dalton"] = tris([lv])
    lv.hide_set(True)
    if "--ground" in argv:                     # the props and the layout stay as they are
        if "--save" in argv:
            bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index("--save") + 1])
        print("@@JSON@@" + json.dumps(out))
        return
    # the bus, with its number
    def bus_text(disp):
        return text_mesh("41", 0.26, disp, (math.radians(90), 0, math.radians(90)), "M_L2_BusDisplay")
    props = [("SM_L2_Bus", bus, bus_text), ("SM_L2_WorkLight", work_light, None), ("SM_L2_Generator", generator, None),
             ("SM_L2_Holdall", holdall, None), ("SM_L2_Chair", chair, None), ("SM_L2_CoolBox", cool_box, None),
             ("SM_L2_BoltCutters", bolt_cutters, None), ("SM_L2_Signal", signal, None)]
    made = {}
    for name, fn, extra in props:
        ob, _ = prop(name, fn, extra)
        export_fbx([ob], os.path.join(EXPORT, name + ".fbx"))
        out["tris"][name] = tris([ob])
        dims = ob.dimensions
        out["files"][name] = [round(dims.x, 2), round(dims.y, 2), round(dims.z, 2)]
        made[name] = ob
        ob.hide_set(True)
    L = layout()
    with open(os.path.join(EXPORT, "TD_L2_Dalton_layout.json"), "w") as fh:
        json.dump(L, fh, indent=1)
    out["layout"] = {k: len(v) for k, v in L.items() if isinstance(v, list)}
    if "--preview" in argv:
        p = argv[argv.index("--preview") + 1]
        out["preview"] = preview(p if os.path.isabs(p) else os.path.join(BASE, p), lv, made)
    if "--save" in argv:
        b = os.path.join(HERE, "TD_L2_Dalton_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=b)
        out["blend"] = b
    print("@@JSON@@" + json.dumps(out))


def preview(path, lv, made):
    """Workbench stills: the level from above the camp, and the props in a row."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = 'STUDIO', 'MATERIAL', True, True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cd = bpy.data.cameras.new("Cam")
    cd.lens, cd.clip_end = 24, 3000
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    w = bpy.data.worlds.new("W")
    w.color = (0.2, 0.22, 0.25)
    sc.world = w
    outs = []
    lv.hide_set(False)
    lv.hide_render = False
    shots = (("wide", (-40.0, -60.0, -50.0), (15.0, 5.0, -92.0)), ("camp", (6.0, 2.0, -84.0), (40.0, 14.0, -95.0)))
    for o in made.values():
        o.hide_render = True
    for tag, loc, target in shots:
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        p = path.replace(".png", "_%s.png" % tag)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        outs.append(p)
    lv.hide_render = True
    x = 0.0
    for name, o in made.items():
        o.hide_set(False)
        o.hide_render = False
        if name == "SM_L2_Bus":
            o.location = (0.0, 8.0, 0.0)
            continue
        o.location = (x, 0.0, 0.0)
        x += max(o.dimensions.x, 0.6) + 0.5
    cam.location = (x / 2, -9.0, 4.0)
    cam.rotation_euler = (Vector((x / 2, 3.0, 0.6)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = path.replace(".png", "_props.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    outs.append(p)
    return outs


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
