# ==========================================================================
#  THE DROP  -  mission 1.3's larger and simpler pieces, with tiling materials instead of a bake (Blender 5.3)
#    SK_Court_AnaDummy   the grey dummy in Ana's place: on her back, head on a cushion, one forearm over her eyes, the other hand at the heating
#                        pipe. She is exported the way a standing person is (feet at the origin, facing Blender's -Y, 0.90 m from the feet to the hips,
#                        her back 11 cm behind the origin), so that ATDPerson, laid on its back, puts her on the floor; one bone
#    SM_Court_Felt       the roof's covering: mineral felt in 0.92 m strips with lapped seams, blisters, a torn north edge that follows the broken slab
#                        (measured: export/home/TD_Court_Ground.json) and hangs over it in rags. In the block's own frame, origin at its west corner.
#                        Vertex colour: r seam and dirt, g puddle, b number of the strip
#    SM_Court_Stack      the chimney stack's brickwork and its concrete cap, 0.98 x 0.46 x 1.42 m, origin at the middle of its foot
#    SM_Court_RimRopes   what holds the rope team's tripod: a stay to the light tower's drawbar, one to three pickets driven into the ground, and the slack of
#                        the line in a heap. Origin at the tripod's foot. Built to the measured ground
#    SM_Court_ThrowLine  the line they threw across: over the flat's floor, over the torn edge and down across the hole to them. Origin at its end in the flat
#                        (block frame 5.02, 7.66 m); it goes when the player pulls it in. Both ropes take their colour from the vertices, UV u round, v metres
#    SM_Court_Drip       three drops that fall by their material (vertex colour r: which drop)
#    SM_Court_FuseOn, SM_Court_FuseOff   the red lever of the fuse board's main switch, up and down: the mission shows one, then the other. Origin as
#                        the home kit's FuseBoard_A
#    SM_Court_Sag_*      pieces of a floor slab that broke out of the torn edge and hang on their bars, with boards, parquet, lino or carpet still on them.
#                        Origin as the kit's slab piece's; UV1 the wear of their floor covering and ceiling paint (unreal/Python/td_ue_rooms.py)
#  UVs are metres. Writes export/court/*.fbx, and export/court/TD_Court_Lay.json: where the tripod, the tower and the two ropes stand (Unreal cm).
#
#      blender -b --factory-startup -P blender/td_court_pieces.py -- [--only sags,felt] [--look <folder>]
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector, kdtree
from mathutils import noise as mnoise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.environ.get("TD_COURT_OUT") or os.path.join(ROOT, "export", "court")
GROUND = os.environ.get("TD_COURT_GROUND") or os.path.join(ROOT, "export", "home", "TD_Court_Ground.json")
TAU, PI = math.tau, math.pi
ROOF = 18.25                    # the slab's top in the block's own frame


def mat(name, col=(0.5, 0.5, 0.5)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1.0)
    return m


def build(name, V, F, U, M, mats, C=None, smooth=40.0):
    """V points, F faces, U uv per corner, M material number per face, C colour per vertex."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", M)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for f in U for p in f for c in p])
    if C is not None:
        a = me.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
        a.data.foreach_set("color", [x for c in C for x in (*c, 1.0)])
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
    return ob


def export(obs, name, skeletal=False):
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.data.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={'MESH', 'ARMATURE'} if skeletal else {'MESH'}, mesh_smooth_type='OFF' if skeletal else 'FACE',
                             use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False, colors_type='LINEAR', use_tspace=False, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y')


def noise(x, y, s):
    def h(i, j):
        v = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
        return v - math.floor(v)
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


# ------------------------------------------------------------------ the dummy
def dummy():
    """Soft shapes put together, melted into one skin and smoothed: a person's size and weight on the floor, nobody's face."""
    parts = []

    def ball(c, r, rot=None):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
        m = Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*r, 1.0))
        bm.transform(m)
        me = bpy.data.meshes.new("p")
        bm.to_mesh(me)
        bm.free()
        parts.append(me)

    def limb(a, b, ra, rb, n=7):
        a, b = Vector(a), Vector(b)
        for i in range(n + 1):
            t = i / n
            r = ra + (rb - ra) * t
            ball(a.lerp(b, t), (r, r, r))
    for k in range(15):                                                    # the trunk as one form under loose clothes: hips, belly, ribs, shoulders
        u = k / 14
        x = 0.06 - 0.56 * u
        w = 0.182 - 0.020 * math.sin(PI * min(1.0, u * 1.25)) + 0.010 * max(0.0, u - 0.75) * 4
        h = 0.104 + 0.016 * math.sin(PI * (0.15 + 0.80 * u)) ** 2
        ball((x, 0.0, h), (0.095, w, h))
    ball((-0.50, 0.00, 0.118), (0.070, 0.192, 0.082))                      # shoulders
    limb((-0.55, 0.0, 0.130), (-0.655, -0.005, 0.158), 0.058, 0.052, 4)    # neck
    ball((-0.755, -0.010, 0.182), (0.112, 0.080, 0.096))                   # head on the cushion
    ball((-0.700, -0.012, 0.215), (0.050, 0.056, 0.060))                   # jaw and face
    ball((-0.880, 0.020, 0.150), (0.050, 0.058, 0.046))                    # her hair's knot
    # right arm (away from the wall): up over the eyes; left arm along the wall to the pipe
    limb((-0.495, -0.175, 0.125), (-0.560, -0.300, 0.255), 0.048, 0.040)
    limb((-0.560, -0.300, 0.255), (-0.740, -0.100, 0.315), 0.039, 0.028)
    limb((-0.745, -0.090, 0.315), (-0.795, 0.055, 0.298), 0.030, 0.020, 5)
    limb((-0.495, 0.170, 0.115), (-0.250, 0.232, 0.078), 0.047, 0.040)
    limb((-0.250, 0.232, 0.078), (-0.025, 0.232, 0.120), 0.038, 0.027)
    limb((-0.015, 0.232, 0.124), (0.060, 0.240, 0.158), 0.030, 0.020, 5)
    for s, k in ((1, 0.0), (-1, 0.03)):                                    # legs: flat under the wardrobe
        limb((0.05, s * 0.088, 0.104), (0.45, s * 0.108 + k, 0.078), 0.100, 0.074)
        limb((0.45, s * 0.108 + k, 0.078), (0.76, s * 0.095 + k, 0.062), 0.072, 0.056)
        limb((0.79, s * 0.095 + k, 0.044), (0.835, s * 0.140 + k, 0.150), 0.036, 0.026, 5)
    obs = [bpy.data.objects.new("p%d" % i, me) for i, me in enumerate(parts)]
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
    for o in bpy.data.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = "SK_Court_AnaDummy"
    r = ob.modifiers.new("melt", 'REMESH')
    r.mode, r.voxel_size = 'VOXEL', 0.011
    s = ob.modifiers.new("soft", 'SMOOTH')
    s.factor, s.iterations = 0.5, 14
    d = ob.modifiers.new("less", 'DECIMATE')
    d.ratio = 0.30
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    for v in me.vertices:                                                  # her weight: nothing goes through the floor or the wall
        v.co.z = max(0.003, v.co.z)
        v.co.y = min(v.co.y, 0.300)
    me.materials.clear()
    me.materials.append(mat("M_Court_Dummy", (0.36, 0.36, 0.36)))
    me.transform(Matrix(((0, 1, 0, 0), (0, 0, -1, 0.11), (-1, 0, 0, 0.90), (0, 0, 0, 1))))      # lying -> standing: head (-x) up, belly (+z) forward
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (c.x, c.z)
    me.shade_smooth()
    ar = bpy.data.armatures.new("Root")
    ao = bpy.data.objects.new("Root", ar)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    b = ar.edit_bones.new("root")
    b.head, b.tail = (0, 0, 0), (0, 0, 0.2)
    bpy.ops.object.mode_set(mode='OBJECT')
    g = ob.vertex_groups.new(name="root")
    g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    ob.parent = ao
    ob.modifiers.new("Armature", 'ARMATURE').object = ao
    export([ao, ob], "SK_Court_AnaDummy", True)
    return ob


# ------------------------------------------------------------------ the roof's covering
def roof_edge():
    """How far north the slab's top reaches, for x every 10 cm, holes bridged and smoothed a little."""
    with open(GROUND) as f:
        e = json.load(f)["edge"]["6"]
    v = [q if q is not None and q > 6.9 else None for q in e]
    out = []
    for i in range(len(v)):
        near = [(abs(k - i), v[k]) for k in range(len(v)) if v[k] is not None]
        out.append(v[i] if v[i] is not None else min(near)[1])
    return out


def felt():
    """A coarse sheet for the roof and a fine one along its torn edge, which laps over the first by a hand's breadth like the next strip would."""
    rg = random.Random(4)
    edge = roof_edge()
    x0, x1, y0 = 0.31, 17.69, 0.31                                         # the parapets' inner faces
    strip = 0.92                                                           # the rolls run east to west, the upper laps the lower: water runs north
    V, F, U, C = [], [], [], []
    blis = [(rg.uniform(0.6, 17.4), rg.uniform(0.6, 7.6), rg.uniform(0.10, 0.34), rg.uniform(0.012, 0.034)) for _ in range(46)]
    rips = [(rg.uniform(0.6, 17.4), rg.uniform(0.10, 0.42), rg.uniform(0.010, 0.050), rg.uniform(-0.25, 0.25)) for _ in range(30)]      # where, how deep, how wide at the mouth, its slant

    def over(x):
        return edge[min(len(edge) - 1, max(0, int(round(x / 0.1))))]

    def stop(x, fine=True):
        """Where the felt ends: short of the slab's edge or over it, torn along and across the rolls. Without the fine tears: its rough course."""
        a = min(len(edge) - 2, max(0, int(x / 0.1)))
        e = min(edge[max(0, a - 1):a + 3])
        t = noise(x * 1.35, 3.0, 5)
        if not fine:
            return e - 0.16 + 0.55 * (t - 0.5)
        return e - 0.16 + 0.55 * (t - 0.5) + 0.13 * (noise(x * 7.0, 1.0, 6) - 0.5) + 0.050 * (noise(x * 19.0, 2.0, 16) - 0.5) + 0.026 * (noise(x * 47.0, 4.0, 17) - 0.5) + 0.012 * (noise(x * 110.0, 5.0, 18) - 0.5)

    def height(x, y, u):
        z = 0.0055 + 0.0042 * (1.0 if u < 0.09 else 0.0)                   # double thick where it laps
        z += 0.0045 * noise(x * 2.1, y * 2.1, 7) + 0.0030 * noise(x * 6.0, y * 1.3, 8)
        for bx, by, br, bh in blis:
            d = math.hypot(x - bx, (y - by) * 1.3) / br
            if d < 1.0:
                z += bh * (1 - d * d) ** 1.6
        up = max(0.0, 1.0 - (y - y0) / 0.16, 1.0 - (x - x0) / 0.16, 1.0 - (x1 - x) / 0.16)
        return z + 0.150 * up ** 2                                         # dressed up against the parapet

    def add(x, y, s, lift=0.0, curl=0.0):
        k = int((y - y0) / strip)
        u = (y - y0) / strip - k
        z = height(x, y, u) + lift
        e = over(x)
        yy = y
        if y > e - 0.02:                                                   # over the broken edge it hangs, plumb in a block that leans
            h = y - (e - 0.02)
            yy = e + 0.02 + h * 0.10
            z -= h * 0.95
        else:
            z += curl
        V.append((x, yy, ROOF + z))
        seam = math.exp(-((u * strip - 0.083) / 0.022) ** 2) if k > 0 else 0.0
        dirt = max(0.0, 1.0 - (y - y0) / 0.8) * 0.7 + 0.5 * max(0.0, 1.0 - (x - x0) / 0.6) + 0.5 * max(0.0, 1.0 - (x1 - x) / 0.6)
        pud = max(0.0, min(1.0, (noise(x * 0.62, y * 0.9, 12) - 0.60) * 5.0))
        C.append((min(1.0, max(seam, dirt * (0.5 + 0.8 * noise(x * 3, y * 3, 13)))), pud, (k * 0.37) % 1.0))
        return len(V) - 1
    def smooth(x):
        return min(stop(x + 0.06 * k, False) for k in range(-4, 5)) - 0.10
    # ---- the sheet, up to a hand's breadth or two short of the tear
    d = 0.115
    nx, ny = int((x1 - x0) / d), int((max(edge) + 0.4 - y0) / d)
    idx = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + j * d
            s = smooth(x) - 0.34
            if y <= s + d:
                idx[(i, j)] = add(x, min(y, s), s)
    for j in range(ny):
        for i in range(nx):
            q = [a for a in (idx.get(p) for p in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))) if a is not None]
            if len(q) >= 3:
                F.append(q)
    # ---- its torn edge: every 13 mm along, with rips, curled up here and hanging there
    nx, nr = int((x1 - x0) / 0.013), 16
    cols = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        s, inner = stop(x), smooth(x) - 0.50
        row = []
        for r in range(nr + 1):
            t = (r / nr) ** 0.8                                            # rows lie closer towards the tear
            y = inner + (s - inner) * t
            near = t * t
            curl = 0.060 * near * max(0.0, noise(x * 2.6, 0.0, 9) - 0.18) + 0.016 * near * noise(x * 9.0, 0.0, 19)
            gone = False
            for rx, depth, w, sl in rips:
                back = s - y                                               # how far from the tear
                if back < depth:
                    c = rx + sl * back
                    half = w * (1.0 - back / depth)
                    dd = abs(x - c)
                    if dd < half:
                        gone = True
                    curl += 0.013 * (1.0 - back / depth) * math.exp(-((dd - half) / 0.045) ** 2)
            row.append((add(x, y, s, -0.0040 + 0.0058 * min(1.0, t * 7.0), curl), gone))
        cols.append(row)
    for a, b in zip(cols, cols[1:]):
        for r in range(nr):
            if not (a[r][1] or b[r][1] or a[r + 1][1] or b[r + 1][1]):
                q = (a[r][0], b[r][0], b[r + 1][0], a[r + 1][0])
                if max((Vector(V[m]) - Vector(V[n])).length for m in q for n in q) < 0.45:
                    F.append(q)
    U = [[(V[a][0], V[a][1]) for a in q] for q in F]
    ob = build("SM_Court_Felt", V, F, U, [0] * len(F), [mat("M_Court_Felt", (0.05, 0.05, 0.052))], C, 50.0)
    m = ob.modifiers.new("t", 'SOLIDIFY')
    m.thickness, m.offset = 0.0045, -1.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    export([ob], "SM_Court_Felt")
    return ob


def boxes(name, parts, mats, C=None):
    """Boxes with metre UVs: (material number, lo, hi, bevel)."""
    V, F, U, M = [], [], [], []
    for m, lo, hi, b in parts:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector([(lo[a] + hi[a]) / 2 + v.co[a] * (hi[a] - lo[a]) for a in range(3)])
        if b:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=2, affect='EDGES', profile=0.6)
        bm.verts.index_update()
        bm.normal_update()
        o = len(V)
        V += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            F.append([o + v.index for v in f.verts])
            n = f.normal
            a = max(range(3), key=lambda k: abs(n[k]))
            U.append([((v.co.x if a != 0 else v.co.y) + (0.115 if a == 0 else 0.0), v.co.z if a != 2 else v.co.y) for v in f.verts])
            M.append(m)
        bm.free()
    return build(name, V, F, U, M, mats)


def stack():
    w, d, h = 0.98, 0.46, 1.30
    ob = boxes("SM_Court_Stack", [(0, (-w / 2, -d / 2, -0.05), (w / 2, d / 2, h), 0.004), (0, (-w / 2 - 0.03, -d / 2 - 0.03, h - 0.225), (w / 2 + 0.03, d / 2 + 0.03, h - 0.075), 0.004),
                                  (1, (-w / 2 - 0.055, -d / 2 - 0.055, h - 0.002), (w / 2 + 0.055, d / 2 + 0.055, h + 0.085), 0.010)], [mat("M_HC_Brick"), mat("M_HC_Concrete")])
    export([ob], "SM_Court_Stack")
    return ob


# ------------------------------------------------------------------ the rope team's side of the hole
LEAN, BLOCK_X = math.radians(10.0), 70.0
RIG = (5530.0, -2440.0)         # the tripod: both its front feet a step from the lip
FLAT_END = (4.31, 7.228, 8.514)
TOWER_BACK, DRAWBAR = 560.0, 215.0
PICKETS = (5160.0, -2520.0)


def B(x, y, z):
    return Vector((100.0 * (BLOCK_X + x), -100.0 * (y * math.cos(LEAN) + z * math.sin(LEAN)), 100.0 * (-y * math.sin(LEAN) + z * math.cos(LEAN))))


class Rim:
    def __init__(self):
        with open(GROUND) as f:
            self.g = json.load(f)

    def z(self, x, y):
        g = self.g
        i, j = int(round((x - g["x0"]) / g["step"])), int(round((y - g["y0"]) / g["step"]))
        v = g["z"][j * g["nx"] + i] if 0 <= i < g["nx"] and 0 <= j < g["ny"] else None
        return -30.0 if v is None else v


def lay():
    """The tripod on its three feet, the tower behind it in line with the pull: Unreal cm."""
    G = Rim()
    end = B(*FLAT_END)
    a = math.atan2(end.y - RIG[1], end.x - RIG[0])                         # the way of the line; the tripod opens towards it
    yaw = math.degrees(a) - 90.0
    feet = []
    for k in (90, 210, 330):
        b = math.radians(-k + yaw)
        x, y = RIG[0] + 87.5 * math.cos(b), RIG[1] + 87.5 * math.sin(b)
        feet.append(Vector((x, y, G.z(x, y))))
    n = (feet[1] - feet[0]).cross(feet[2] - feet[0]).normalized()
    n = n if n.z > 0 else -n
    at = Vector((*RIG, sum(f.z for f in feet) / 3.0))
    head = at + n * 208.0
    u = Vector((math.cos(a), math.sin(a), 0.0))
    t = Vector((*RIG, 0.0)) - u * TOWER_BACK
    t.z = sum(G.z(t.x + dx, t.y + dy) for dx in (-80, 0, 80) for dy in (-80, 0, 80)) / 9.0
    bar = t + u * DRAWBAR
    bar.z = t.z + 46.0
    return dict(tripod=dict(at=list(at), up=list(n), yaw=yaw), head=list(head), tower=dict(at=list(t), yaw=math.degrees(a)), drawbar=list(bar), flat_end=list(end), way=list(u)), G


def tube(P, r, col, n=7, V=None, F=None, U=None, C=None, v0=0.0):
    """A rope along points in metres."""
    ring, up, v = [], Vector((0, 0, 1)), v0
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        q = (up - t * up.dot(t))
        if q.length < 0.05:
            q = Vector((1, 0, 0)) - t * t.x
        q.normalize()
        up, w = q, t.cross(q)
        v += (p - P[i - 1]).length if i else 0.0
        o = len(V)
        for k in range(n + 1):
            a = TAU * k / n
            V.append(p + (q * math.cos(a) + w * math.sin(a)) * r)
            C.append(col)
        ring.append((o, v))
    for (a, va), (b, vb) in zip(ring, ring[1:]):
        for k in range(n):
            F.append((a + k, a + k + 1, b + k + 1, b + k))
            U.append([(k / n, va), ((k + 1) / n, va), ((k + 1) / n, vb), (k / n, vb)])


def curve(P, step=0.03):
    """Points on a smooth line through P."""
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        n = max(2, int((c - b).length / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


WHITE, ORANGE, STEEL = (0.62, 0.60, 0.54), (0.72, 0.20, 0.03), (0.16, 0.13, 0.11)


def ropes():
    d, G = lay()
    m = lambda p, o: Vector(((p[0] - o[0]) / 100.0, -(p[1] - o[1]) / 100.0, (p[2] - o[2]) / 100.0))      # Unreal cm -> Blender m from an origin
    rg = random.Random(9)
    # ---- the tripod's stays
    o = Vector(d["tripod"]["at"])
    V, F, U, C = [], [], [], []
    k = dict(V=V, F=F, U=U, C=C)
    head, bar = m(d["head"], o), m(d["drawbar"], o)

    def stay(a, b, col):
        t = (b - a).normalized()
        s = t.cross(Vector((0, 0, 1))).normalized()
        P = [a.lerp(b, i / 24) - Vector((0, 0, 0.035 * 4 * (i / 24) * (1 - i / 24))) for i in range(25)]
        tube(P, 0.0055, col, **k)
        w = t.cross(s)
        for e, dr in ((a, 1), (b, -1)):                                    # an eye at each end, its knot, and the tail
            c = e + t * dr * 0.10
            tube([c + (t * math.cos(q) * 0.10 + s * math.sin(q) * 0.035) for q in [TAU * j / 18 for j in range(19)]], 0.0055, col, **k)
            kn = e + t * dr * 0.24
            tube([kn + t * dr * 0.010 * (j / 6 - 2) + (s * math.cos(j * 1.05) + w * math.sin(j * 1.05)) * 0.0125 for j in range(26)], 0.0055, col, **k)
            tube(curve([kn + t * dr * 0.05, kn + t * dr * 0.10 + s * 0.04 - Vector((0, 0, 0.05)), kn + t * dr * 0.12 + s * 0.05 - Vector((0, 0, 0.22))]), 0.0055, col, **k)
        c, f = a.lerp(b, 0.55), b - t * 0.30                               # the tackle that tightened it: two more falls of the rope
        for y in (0.022, -0.022):
            tube([c + s * y, f + s * y * 1.6], 0.0055, col, **k)
        for e in (c, f):
            tube([e + s * 0.030 * math.cos(q) + t * 0.030 * math.sin(q) for q in [TAU * j / 14 for j in range(15)]], 0.011, STEEL, **k)
    stay(head, bar, WHITE)
    pk = Vector((PICKETS[0], PICKETS[1], G.z(*PICKETS)))
    away = Vector((PICKETS[0] - RIG[0], PICKETS[1] - RIG[1], 0)).normalized()
    top = []
    for i in range(3):                                                     # three steel pickets one behind the other, each leaning back, lashed head to foot
        q = pk + away * 62.0 * i
        q.z = G.z(q.x, q.y)
        hi = q + away * 16.0 + Vector((0, 0, 62.0 - 8.0 * i))
        P = [m(q - away * 2.0 - Vector((0, 0, 12.0)), o), m(hi, o)]
        tube([P[0].lerp(P[1], j / 3) for j in range(4)], 0.0145, STEEL, n=8, **k)
        tube([P[1] + (P[1] - P[0]).normalized() * h for h in (-0.004, 0.0, 0.0005)], 0.019, STEEL, n=8, **k)
        top.append((q, hi))
    for i in range(2):
        a, b = top[i][1] - Vector((0, 0, 9.0)), top[i + 1][0] + Vector((0, 0, 7.0))
        for j in (-1, 0, 1):
            tube([m(a, o) + Vector((0, 0, 0.012 * j)), m(b, o) + Vector((0, 0, 0.012 * j))], 0.0045, ORANGE, **k)
    stay(head, m(pk + Vector((0, 0, 14.0)), o), WHITE)
    P, c = [], Vector((RIG[0] - 72.0, RIG[1] - 96.0, 0.0))                 # the slack, flaked down behind the tripod
    for i in range(300):
        q = i * 0.23
        r = 24.0 + 9.0 * math.sin(i * 0.043) + rg.uniform(-0.8, 0.8)
        x, y = c.x + r * math.cos(q) * 1.25, c.y + r * math.sin(q)
        P.append(m(Vector((x, y, G.z(c.x, c.y) + 1.2 + 6.0 * (i / 300) * max(0.0, math.sin(q * 0.5 + 1)))), o))
    tube(curve(P[::2], 0.05), 0.0055, WHITE, **k)
    ob = build("SM_Court_RimRopes", V, F, U, [0] * len(F), [mat("M_Court_Rope")], C, 60.0)
    export([ob], "SM_Court_RimRopes")
    # ---- the line they threw
    F2 = 6.262
    o = B(5.02, 7.66, F2)
    V, F, U, C = [], [], [], []
    k = dict(V=V, F=F, U=U, C=C)
    flat = [(5.02, 7.66, 0.045), (5.06, 7.72, 0.02), (4.96, 7.83, 0.008), (5.05, 7.95, 0.008), (5.10, 8.06, 0.010), (5.09, 8.16, 0.016), (5.09, 8.26, 0.024), (5.09, 8.38, 0.020)]
    P = curve([m(B(x, y, F2 + z), o) for x, y, z in flat], 0.02)
    a, b = P[-1], m(Vector((RIG[0] + 34.0, RIG[1] - 24.0, G.z(RIG[0] + 34.0, RIG[1] - 24.0) + 4.0)), o)
    for i in range(1, 61):
        t = i / 60
        P.append(a.lerp(b, t) - Vector((0, 0, 1.15 * 4 * t * (1 - t))))
    e = P[-1]
    P += [e + Vector((-0.10 * j, 0.05 * j + 0.05 * math.sin(j * 1.7), -0.005)) for j in range(1, 9)]
    tube(P, 0.0040, ORANGE, n=6, **k)
    ob = build("SM_Court_ThrowLine", V, F, U, [0] * len(F), [mat("M_Court_Rope")], C, 60.0)
    export([ob], "SM_Court_ThrowLine")
    d["throw"] = list(o)
    with open(os.path.join(OUT, "TD_Court_Lay.json"), "w") as f:
        json.dump(d, f, indent=1)
    print("lay", json.dumps(d))
    return ob


def drip():
    """Three drops one over the other's place; the material lets each fall in its own time. r: 0, 1/3, 2/3."""
    V, F, U, M, C = [], [], [], [], []
    for k in range(3):
        o, n, m = len(V), 8, 6
        for j in range(m + 1):
            t = j / m
            for i in range(n):
                a = TAU * i / n
                r = 0.0028 * math.sin(PI * t) ** 0.8 * (1.15 - 0.55 * t) if 0 < j < m else 0.00001
                V.append((r * math.cos(a), r * math.sin(a), 0.0105 * (t - 0.42)))
                C.append((k / 3.0, t, 0.0))
        for j in range(m):
            for i in range(n):
                q = (o + j * n + i, o + j * n + (i + 1) % n, o + (j + 1) * n + (i + 1) % n, o + (j + 1) * n + i)
                F.append(q)
                U.append([((p - o) % n / n, (p - o) // n / m) for p in q])
                M.append(0)
    ob = build("SM_Court_Drip", V, F, U, M, [mat("M_Court_Drip")], C, 180.0)
    export([ob], "SM_Court_Drip")
    return ob


# ------------------------------------------------------------------ floors that have given way
def fuse():
    """The main switch's lever in its two places: a red paddle that stands out of its slot, tilted up or down, with a ridge for the thumb."""
    sys.path.insert(0, HERE)
    import td_home_lib as L
    out = []
    for name, sg in (("SM_Court_FuseOn", 1), ("SM_Court_FuseOff", -1)):
        p = L.P(name)
        x, y, z = 0.158, -0.088, 0.030                                      # its axle, inside the block
        X = L.T(x, y, z) @ L.rotx(-26 * sg)
        p.box((0, -0.016, 0), (0.0200, 0.034, 0.0130), "MH_PlasticRed", 0.0025, 3, mat=X)
        p.box((0, -0.0345, 0), (0.0300, 0.0075, 0.0170), "MH_PlasticRed", 0.0030, 3, mat=X)
        for i in range(3):
            p.box((0, -0.0386, -0.0045 + 0.0045 * i), (0.0240, 0.0012, 0.0016), "MH_PlasticRed", 0.0004, 1, mat=X)
        ob = p.done(0)
        export([ob], name)
        out.append(ob)
    return out


def fbm(p, s, o=4):
    return sum(mnoise.noise(p * s * 2 ** k) * 0.5 ** k for k in range(o))


def patch(vs, k):
    """Where an old smooth face ends in a net of quads: [(corners, 1 old or 0 broken)]. A quad with three old corners loses the fourth, so that the line does not run
    in steps."""
    old = [q > 0.5 for q in k]
    if len(vs) == 4 and sum(old) == 3:
        i = old.index(False)
        return [([vs[i - 1], vs[i], vs[(i + 1) % 4]], 0), ([vs[(i + 1) % 4], vs[(i + 2) % 4], vs[i - 1]], 1)]
    return [(list(vs), int(sum(k) / len(k) > 0.5 and sum(old) > 1))]


def sag(name, seed, tilt, twist, kind):
    """The piece of a floor slab that broke out of the torn edge and hangs on its bars: it fills the bay of the kit's broken floor A (td_home_data.py, FLOOR_BREAK),
    0.72 to 2.58 m along it, has dropped by tilt degrees about its broken root and leans a little to one side. Origin as the slab piece's: x along the street,
    y 6.30 m north of the block's corner, z the slab's underside. kind: what is still stuck on top of it - boards, tiles (parquet) or soft (lino, carpet).
    Slots M_HC_BrokenCore, M_HC_Concrete, M_HC_Rebar, Finish (the room's floor covering, UV1 its wear) and Ceiling (the paint of the ceiling below)."""
    import td_home_data as D
    rg = random.Random(seed)
    so = Vector((seed * 3.7, seed * 1.3, 0.0))
    line = D.FLOOR_BREAK["A"]
    X0, X1, T = 0.72, 2.58, 0.25

    def root(x):                                                           # where the floor it hangs on ends
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if x <= xb:
                return ya + (yb - ya) * (x - xa) / max(xb - xa, 1e-6)
        return line[-1][1]

    def n1(x, s, o=0.0):
        return mnoise.noise(Vector((x * s, seed * 5.1 + o, 0.3)))

    def near(x):
        return root(x) + 0.085 + 0.05 * n1(x, 2.6, 1) + 0.035 * n1(x, 9.0, 2) + 0.014 * n1(x, 27.0, 3)

    def far(x):
        return 2.16 + 0.20 * n1(x, 1.25, 4) + 0.09 * n1(x, 4.3, 5) + 0.04 * n1(x, 13.0, 6) - 0.10 * abs(2 * (x - X0) / (X1 - X0) - 1) ** 3
    st = 0.016
    n = int((X1 - X0) / st)
    ring = [(X0 + (X1 - X0) * i / n, near(X0 + (X1 - X0) * i / n)) for i in range(n + 1)]
    m = int((far(X1) - near(X1)) / st)
    ring += [(X1 + 0.10 * n1(j / m, 1.6, 7) + 0.03 * n1(j / m, 7.0, 8), near(X1) + (far(X1) - near(X1)) * j / m) for j in range(1, m)]
    ring += [(X1 + (X0 - X1) * i / n, far(X1 + (X0 - X1) * i / n)) for i in range(n + 1)]
    m = int((far(X0) - near(X0)) / st)
    ring += [(X0 + 0.10 * n1(j / m, 1.6, 9) + 0.03 * n1(j / m, 7.0, 10), far(X0) + (near(X0) - far(X0)) * j / m) for j in range(1, m)]
    kd = kdtree.KDTree(len(ring))
    for i, (x, y) in enumerate(ring):
        kd.insert((x, y, 0.0), i)
    kd.balance()

    def inside(x, y):
        c = False
        for (xa, ya), (xb, yb) in zip(ring, ring[1:] + ring[:1]):
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                c = not c
        return c

    def off(x, y):
        """How far a point lies inside its outline."""
        d = kd.find((x, y, 0.0))[2]
        return d if inside(x, y) else -d
    axis = Vector((0.0, min(root(X0 + 0.1 * i) for i in range(19)) + 0.02, 0.0))
    turn = Matrix.Rotation(math.radians(-tilt), 3, 'X') @ Matrix.Rotation(math.radians(twist), 3, 'Y')
    mid = Vector((1.65, 0.0, 0.0))

    def hung(p):
        return turn @ (p - axis - mid) + axis + mid + Vector((0.0, 0.015, -0.02))
    down = Vector((0.0, math.sin(LEAN), -math.cos(LEAN)))
    V, F, U, W, M, C = [], [], [], [], [], []
    # ---- the concrete: old smooth faces, chipped along the breaks, and the breaks themselves
    bm = bmesh.new()
    lo, hi = [bm.verts.new((x, y, 0.004)) for x, y in ring], [bm.verts.new((x, y, T - 0.004)) for x, y in ring]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:], ngon_method='EAR_CLIP')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("slab")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("slab", me)
    bpy.context.scene.collection.objects.link(ob)
    r = ob.modifiers.new("r", 'REMESH')
    r.mode, r.voxel_size = 'VOXEL', 0.0195
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    flat = []
    for v in me.vertices:
        p, nn = v.co, v.normal
        d = kd.find((p.x, p.y, 0.0))[2]
        q = p + so
        lay = 0.05 * max(0.0, min(1.0, (p.z - 0.17) / 0.05)) * (0.4 + max(0.0, fbm(q, 3.0)))         # the screed broke back further than the slab
        edge = max(0.0, 1.0 - (d - lay * 0.3) / 0.055)
        k = 0.0 if abs(nn.z) < 0.6 else max(0.0, min(1.0, 1.25 - 1.1 * edge * (0.75 + 1.5 * fbm(q, 9.0)) - 2.2 * max(0.0, fbm(q, 3.4) - 0.46)))
        rough = 0.008 + 0.030 * max(0.0, fbm(q, 2.6)) + 0.018 * max(0.0, fbm(q + Vector((9, 0, 0)), 8.0)) + 0.010 * max(0.0, 0.62 - mnoise.cell_vector(q * 34.0).x) * (0.5 + 0.5 * mnoise.noise(q * 34.0))
        out = nn * ((rough - 0.030) * (1 - k) + (0.002 + 0.0012 * fbm(q, 14.0)) * k)
        if k < 0.5 and lay and nn.xy.length > 0.3:
            out -= Vector((nn.x, nn.y, 0.0)).normalized() * lay
        V.append(hung(p + out))
        C.append((0.62, 0.0, 0.5))
        flat.append(k)
    for f in me.polygons:
        vs = list(f.vertices)
        nn = f.normal
        a = max(range(3), key=lambda i: abs(nn[i]))
        for t, m in patch(vs, [flat[i] for i in vs]):
            co = [me.vertices[i].co for i in t]
            F.append(t)
            U.append([(c.y, c.z) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y) for c in co])
            W.append([(0.0, 1.0)] * len(t))
            M.append(m)

    def drape(x):
        """How far the lino or carpet hangs over the far edge."""
        return max(0.0, 0.26 + 0.42 * n1(x, 1.9, 21) + 0.10 * n1(x, 8.0, 22)) if kind == "soft" else 0.0
    # ---- its bars: across the crack they still hold it; at the far edge they stick out, bent
    def bar(way):
        nf = len(F)
        tube(curve(way, 0.035), 0.0062, (1.0, 0.0, 0.5), n=8, V=V, F=F, U=U, C=C)
        W.extend([[(0.0, 1.0)] * 4] * (len(F) - nf))
        M.extend([2] * (len(F) - nf))
    for i in range(10):
        x = X0 + 0.05 + 0.195 * i
        for z in (0.045, 0.20):
            if rg.random() < 0.86:
                e = root(x)
                a, b = Vector((x, e - 0.14, z)), Vector((x, e - 0.02, z))
                c, d = hung(Vector((x + rg.uniform(-0.01, 0.01), near(x) + 0.05, z))), hung(Vector((x, near(x) + 0.16, z)))
                h = b.lerp(c, 0.5) + Vector((rg.uniform(-0.012, 0.012), 0.0, rg.uniform(-0.012, 0.006)))
                bar([a, b, h, c, d])
            if rg.random() < 0.46 and drape(x) < 0.05:
                o = far(x)
                l, side, dr = rg.uniform(0.05, 0.44) * rg.choice((0.5, 1.0, 1.0)), rg.uniform(-0.6, 0.6), rg.uniform(-0.5, 1.2)
                s = [Vector((x, o - 0.10, z)), Vector((x, o + 0.03, z))]
                s += [Vector((x + side * l * u * u * 0.6, o + 0.03 + l * u * math.cos(dr * u), z - l * u * math.sin(dr * u) * 0.8)) for u in (0.4, 0.75, 1.0)]
                bar([hung(q) for q in s])
    for i in range(5):                                                      # the cross bars, at both sides
        y = 1.42 + 0.2 * i
        for x, w in ((X0, -1), (X1, 1)):
            if rg.random() < 0.6 and near(x) + 0.08 < y < far(x) - 0.08:
                l, dr = rg.uniform(0.07, 0.30), rg.uniform(-0.3, 1.0)
                bar([hung(Vector((x - w * 0.10, y, 0.06))), hung(Vector((x + w * 0.04, y, 0.06))), hung(Vector((x + w * (0.04 + l * 0.6), y + 0.02, 0.06 - 0.3 * l * dr))), hung(Vector((x + w * (0.04 + l * 0.9), y + 0.05, 0.06 - 0.8 * l * dr)))])

    # ---- thin things on it: a grid of points with two faces
    def sheet(P, uv, ws, cs, m, th, normal, keep=None):
        """P rows of points (None where there is nothing); keep(i, j) says which of its meshes there are."""
        ix = {}
        for i, row in enumerate(P):
            for j, p in enumerate(row):
                if p is not None:
                    nn = normal(i, j)
                    ix[(i, j)] = len(V)
                    V.extend((p + nn * th, p))
                    C.extend((cs[i][j], cs[i][j]))
        quads = [[(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)] for i in range(len(P) - 1) for j in range(len(P[0]) - 1)]
        quads = [q for q in quads if all(k in ix for k in q) and (keep is None or keep(*q[0]))]
        count = {}
        for q in quads:
            for a, b in zip(q, q[1:] + q[:1]):
                count[(a, b)] = 1
        up = None
        for q in quads:
            a, b, c = (V[ix[k]] for k in q[:3])
            if up is None:
                up = (b - a).cross(c - a).dot(normal(*q[0])) > 0
            top = [ix[k] for k in q]
            for f, o in ((top, 0), ([k + 1 for k in top][::-1], 1)):
                g = f if up else f[::-1]
                kk = q if (o == 0) == up else q[::-1]
                F.append(g)
                U.append([uv[i][j] for i, j in kk])
                W.append([ws[i][j] for i, j in kk])
                M.append(m)
            for a, b in zip(q, q[1:] + q[:1]):
                if (b, a) not in count:                                     # its rim
                    g = [ix[a], ix[a] + 1, ix[b] + 1, ix[b]]
                    F.append(g if up else g[::-1])
                    kk = [a, a, b, b]
                    U.append([uv[i][j] for i, j in (kk if up else kk[::-1])])
                    W.append([(ws[i][j][0], ws[i][j][1]) for i, j in (kk if up else kk[::-1])])
                    M.append(m)
    N = turn @ Vector((0, 0, 1))
    if kind == "boards":
        x = X0 - 0.06
        while x < X1 + 0.05:
            w = 0.183
            if rg.random() < 0.87:
                a, b, lift = rg.uniform(-0.06, 0.16), rg.choice((rg.uniform(-0.45, -0.05), rg.uniform(0.0, 0.32), rg.uniform(0.0, 0.32))), rg.choice((0.0, 0.0, rg.uniform(0.0, 0.05)))
                o = rg.uniform(0, 50)
                ys = near(min(max(x + w / 2, X0), X1)) + a
                ye = far(min(max(x + w / 2, X0), X1)) + b
                if ye - ys < 0.30:
                    x += w
                    continue
                skew = rg.uniform(-0.012, 0.012)
                P, uv, ws, cs = [], [], [], []
                nx, ny = 15, 16
                for i in range(nx + 1):
                    u = i / nx
                    j0, j1 = ((q * mnoise.noise(Vector((u * 3, o, e))) + 1.6 * q * max(0.0, mnoise.noise(Vector((u * 9, o, e + 3)))) + 0.7 * q * abs(mnoise.noise(Vector((u * 31, o, e + 5))))) for q, e in ((0.040, 0), (0.060, 9)))      # split along the grain
                    row, r1, r2, r3 = [], [], [], []
                    for j in range(ny + 1):
                        t = j / ny
                        y = (ys + j0) * (1 - t) + (ye - j1) * t
                        z = T + 0.003 + lift * t * t + 0.0025 * math.sin(PI * u)
                        row.append(hung(Vector((x + 0.0015 + (w - 0.003) * u + skew * t, y, z))))
                        r1.append((x + w * u + seed * 0.61, y))
                        r2.append((max(0.0, 1.0 - min(t, 1 - t) * (ye - ys) / 0.05) * 0.9, 1.0 - min(1.0, 0.45 + 0.3 * (1 - t))))
                        r3.append((0.0, 0.25 + 0.2 * mnoise.noise(Vector((x * 2, y * 2, 5))), 0.0))
                    P.append(row); uv.append(r1); ws.append(r2); cs.append(r3)
                sheet(P, uv, ws, cs, 3, 0.019, lambda i, j: N)
            x += w
    elif kind == "tiles":                                                  # blocks of 25 by 12.5 cm that came off by the piece
        hx, hy = 0.125, 0.0625
        there = {}

        def tile(i, j):
            c = (i // 2, j // 2)
            if c not in there:
                xs, ys = [X0 - 0.10 + (c[0] + u) * 2 * hx for u in (0, 0.5, 1)], [1.0 + (c[1] + u) * 2 * hy for u in (0, 0.5, 1)]
                there[c] = min(off(x, y) for x in xs for y in ys) > 0.012 and mnoise.noise(Vector((c[0] * 1.7 + seed, c[1] * 1.1, 2.0))) < 0.24
            return there[c]
        nx, ny = int(2.1 / hx), int(1.5 / hy)
        P = [[hung(Vector((X0 - 0.10 + i * hx, 1.0 + j * hy, T + 0.004))) for j in range(ny + 1)] for i in range(nx + 1)]
        uv = [[(X0 - 0.10 + i * hx + seed * 0.61, 1.0 + j * hy) for j in range(ny + 1)] for i in range(nx + 1)]
        ws = [[(0.0, 0.42 + 0.2 * mnoise.noise(Vector((i * 0.3, j * 0.2, seed)))) for j in range(ny + 1)] for i in range(nx + 1)]
        cs = [[(0.0, 0.22 + 0.2 * mnoise.noise(Vector((i * 0.25, j * 0.12, 5))), 0.0) for j in range(ny + 1)] for i in range(nx + 1)]
        sheet(P, uv, ws, cs, 3, 0.013, lambda i, j: N, tile)
    else:
        d = 0.030
        nx = int((X1 - X0 + 0.24) / d)
        hangs = [drape(X0 - 0.12 + i * d) for i in range(nx + 1)]
        ny = int(1.35 / d)
        nh = 16
        P, uv, ws, cs = [], [], [], []
        for i in range(nx + 1):
            x = X0 - 0.12 + i * d
            xx = min(max(x, X0), X1)
            e0, e1 = near(xx) + 0.03 + 0.10 * max(0.0, n1(x, 3.0, 23)), far(xx) - 0.012
            row, r1, r2, r3 = [], [], [], []
            for j in range(ny + nh + 1):
                if j <= ny:
                    y = e0 + (e1 - e0) * j / ny
                    p = Vector((x, y, T + 0.004 + 0.010 * max(0.0, fbm(Vector((x, y, seed)), 3.0))))
                    curl = max(0.0, 1.0 - (y - e0) / 0.16)                  # torn at the crack, it curls up there
                    p.z += 0.05 * curl * curl * max(0.0, 0.4 + n1(x, 2.0, 25))
                    row.append(None if off(x, y) < -0.05 else hung(p))
                    t = 0.0
                else:                                                      # over the lip and down, plumb in a block that leans
                    s = hangs[i] * (j - ny) / nh
                    q = hung(Vector((x, e1 + 0.030, T - 0.012)))
                    y = e1 + 0.03 + s
                    wob = 0.03 * math.sin(x * 7.0 + 2.0 * math.sin(x * 2.1 + seed) + s * 3.0) * min(1.0, s / 0.2)
                    row.append(None if hangs[i] < 0.03 or off(xx, e1 - 0.03) < 0 else q + down * s + Vector((0.2 * wob, wob + 0.012, 0.0)))
                    t = 0.8 * max(0.0, 1.0 - (hangs[i] - s) / 0.05)
                r1.append((x + seed * 0.61, y))
                r2.append((t, 1.0 - min(1.0, 0.55 if j <= ny else 0.35)))
                r3.append((0.0, 0.20 + 0.18 * mnoise.noise(Vector((x * 2, y * 2, 5))), 0.0))
            P.append(row); uv.append(r1); ws.append(r2); cs.append(r3)
        sheet(P, uv, ws, cs, 3, 0.004, lambda i, j: N if j <= ny else Vector((0.0, 1.0, 0.1)))
    # ---- below it the ceiling's paint, flaked off along the breaks
    d = 0.040
    P, uv, ws, cs = [], [], [], []
    for i in range(int((X1 - X0 + 0.2) / d) + 1):
        x = X0 - 0.10 + i * d
        row, r1, r2, r3 = [], [], [], []
        for j in range(int(1.4 / d) + 1):
            y = 1.05 + j * d
            o = off(x, y)
            row.append(hung(Vector((x, y, -0.0032))) if o > 0.030 + 0.020 * mnoise.noise(Vector((x * 9, y * 9, seed))) else None)
            r1.append((x, y))
            r2.append((min(1.0, max(0.0, 1.0 - (o - 0.02) / 0.17)), 1.0 - 0.2))
            r3.append((0.0, 0.22 + 0.2 * mnoise.noise(Vector((x * 2, y * 2, 8))), max(0.0, 0.75 * mnoise.noise(Vector((x * 1.4 + seed, y * 1.4, 3))) + 0.15)))
        P.append(row); uv.append(r1); ws.append(r2); cs.append(r3)
    sheet(P, uv, ws, cs, 4, 0.0022, lambda i, j: -N)
    ob = build(name, V, F, U, M, [mat(m) for m in ("M_HC_BrokenCore", "M_HC_Concrete", "M_HC_Rebar", "Finish", "Ceiling")], C, 36.0)
    ob.data.uv_layers.new(name="Wear").data.foreach_set("uv", [c for f in W for p in f for c in p])
    ob.data.uv_layers.active_index = 0
    export([ob], name)
    return ob


def sags():
    return [sag(*a) for a in (("SM_Court_Sag_Boards_A", 3, 21.0, 2.5, "boards"), ("SM_Court_Sag_Boards_B", 8, 31.0, -3.5, "boards"), ("SM_Court_Sag_Soft", 5, 25.0, -2.0, "soft"), ("SM_Court_Sag_Tiles", 6, 17.0, 3.0, "tiles"))]


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    made = {}
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    for fn in (dummy, felt, stack, ropes, drip, fuse, sags):
        if only and fn.__name__ not in only:
            continue
        got = fn()
        for ob in got if isinstance(got, list) else [got]:
            ob.data.calc_loop_triangles()
            made[ob.name] = [len(ob.data.loop_triangles), [round(v, 2) for v in ob.dimensions]]
    print("@@JSON@@" + json.dumps(made))
    if "--look" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(argv[argv.index("--look") + 1], "court_pieces.blend"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
