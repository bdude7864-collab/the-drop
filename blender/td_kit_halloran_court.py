# ==========================================================================
#  THE DROP  -  Halloran Court modular kit v1  (Blender 5.3)
#  Run with Alt+P. Re-running wipes and rebuilds everything under
#  "TD_HalloranCourt", re-exports every kit piece and the building layout.
#
#  Kit metrics (locked first, everything snaps to them):
#    bay 3.0 m wide, story 3.0 m floor-to-floor, slab 0.25 m, outside wall 0.30 m
#    window 1.2 x 1.5 m on a 0.9 m sill, balcony door 1.8 x 2.2 m,
#    entrance 1.6 x 2.4 m, balcony rail 1.07 m high, balusters every 0.10 m
#  Pivot: bottom-left corner of the outside face. The facade runs along +X,
#  the wall is 0.30 m thick toward +Y, and the outside faces -Y.
#  Every module is a closed, thick solid: Unreal's Lumen lighting and collision
#  both behave best that way. Bevels are driven by edge weights, so openings,
#  sills and copings get rounded edges while module joints stay perfectly flush.
#  UVs are real-world (1 UV unit = 1 m) and the brick pattern divides 3 m
#  exactly, so brick runs on seamlessly from module to module and round corners.
#  Masters live in excluded collections; the building is collection instances.
# ==========================================================================
import bpy, math, json, os
from mathutils import Vector

ROOT = "TD_HalloranCourt"
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
BLEND_DIR = os.path.join(BASE_DIR, "blender")
EXPORT_DIR = os.path.join(BASE_DIR, "export", "HalloranCourt")
SAVE_IF_UNTITLED = True
EXPORT = True

BAY, STORY, SLAB, WALL_T = 3.0, 3.0, 0.25, 0.30
NX, NY, NS = 6, 4, 6          # bays along the front, bays along the sides, stories
PIECES = {}                   # piece name -> master collection
ORDER = []                    # piece names in build order


def log(*a):
    print("[halloran]", *a)


# ------------------------------------------------------------------ materials
def _shader(name, viewport):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (viewport[0], viewport[1], viewport[2], 1.0)
    nt = m.node_tree
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (600, 0)
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, b


def _grime(nt, tc, x, y):
    """Blotches plus thin vertical rain streaks, 0..0.55 (UV in meters)."""
    L = nt.links.new
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (x, y)
    mp.inputs["Scale"].default_value = (9.0, 0.35, 1.0)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.location = (x + 200, y)
    n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 3.0
    L(mp.outputs["Vector"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.location = (x + 200, y - 220)
    n2.inputs["Scale"].default_value = 0.7
    n2.inputs["Detail"].default_value = 4.0
    L(tc.outputs["UV"], n2.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'; mx.location = (x + 400, y - 100)
    L(n1.outputs["Fac"], mx.inputs[0]); L(n2.outputs["Fac"], mx.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (x + 600, y - 100)
    mr.inputs["From Min"].default_value = 0.52
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 0.55
    L(mx.outputs[0], mr.inputs["Value"])
    return mr.outputs["Result"]


def _multiply(nt, fac, col_socket, tint, x, y):
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.location = (x, y)
    nt.links.new(fac, mul.inputs[0])
    nt.links.new(col_socket, mul.inputs[6])
    mul.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
    return mul.outputs[2]


def mat_brick():
    m, nt, b = _shader("M_HC_Brick", (0.30, 0.12, 0.08))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1300, 0)
    br = nt.nodes.new("ShaderNodeTexBrick"); br.location = (-800, 250)
    br.offset, br.offset_frequency, br.squash, br.squash_frequency = 0.5, 2, 1.0, 2
    br.inputs["Color1"].default_value = (0.25, 0.085, 0.05, 1.0)
    br.inputs["Color2"].default_value = (0.34, 0.135, 0.075, 1.0)
    br.inputs["Mortar"].default_value = (0.40, 0.385, 0.36, 1.0)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.01
    br.inputs["Mortar Smooth"].default_value = 0.15
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 0.2           # 15 bricks per 3 m bay
    br.inputs["Row Height"].default_value = 3.0 / 45.0     # 45 courses per 3 m story
    L(tc.outputs["UV"], br.inputs["Vector"])
    g = _grime(nt, tc, -1100, -300)
    L(_multiply(nt, g, br.outputs["Color"], (0.55, 0.52, 0.48), 250, 150), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.location = (100, -350)
    inv.inputs[0].default_value = 1.0
    L(br.outputs["Fac"], inv.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (350, -350)
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.004
    L(inv.outputs[0], bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_concrete():
    m, nt, b = _shader("M_HC_Concrete", (0.50, 0.49, 0.47))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1300, 0)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-800, 250)
    n.inputs["Scale"].default_value = 3.0
    n.inputs["Detail"].default_value = 6.0
    L(tc.outputs["UV"], n.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeMix"); cr.data_type = 'RGBA'; cr.location = (-500, 250)
    cr.inputs[6].default_value = (0.45, 0.44, 0.42, 1.0)
    cr.inputs[7].default_value = (0.58, 0.57, 0.54, 1.0)
    L(n.outputs["Fac"], cr.inputs[0])
    g = _grime(nt, tc, -1100, -300)
    L(_multiply(nt, g, cr.outputs[2], (0.60, 0.58, 0.55), 250, 150), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    f = nt.nodes.new("ShaderNodeTexNoise"); f.location = (-100, -400)
    f.inputs["Scale"].default_value = 60.0
    f.inputs["Detail"].default_value = 8.0
    L(tc.outputs["UV"], f.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (350, -350)
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.002
    L(f.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_flat(name, color, rough, metal=0.0):
    m, nt, b = _shader(name, color)
    b.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def mat_glass():
    m, nt, b = _shader("M_HC_Glass", (0.55, 0.65, 0.68))
    b.inputs["Base Color"].default_value = (0.92, 0.96, 0.96, 1.0)
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Transmission Weight"].default_value = 1.0
    return m


class Mats:
    pass


def make_materials():
    M = Mats()
    M.brick, M.concrete = mat_brick(), mat_concrete()
    M.plaster = mat_flat("M_HC_Plaster", (0.72, 0.70, 0.66), 0.9)
    M.frame = mat_flat("M_HC_FramePaint", (0.80, 0.79, 0.76), 0.35)
    M.glass = mat_glass()
    M.steel = mat_flat("M_HC_SteelPaint", (0.03, 0.045, 0.04), 0.45)
    M.asphalt = mat_flat("M_REF_Asphalt", (0.06, 0.06, 0.065), 0.95)
    M.scale = mat_flat("M_REF_Scale", (0.95, 0.72, 0.10), 0.5)
    return M


# ------------------------------------------------------------------ mesh building
class Part:
    """Collects quads with a material index per face. Vertices are welded by
    position inside one island only, so separate details never fuse."""

    def __init__(self):
        self.co, self.faces, self.mats, self._idx = [], [], [], {}

    def island(self):
        self._idx = {}

    def v(self, p):
        k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        i = self._idx.get(k)
        if i is None:
            i = len(self.co)
            self._idx[k] = i
            self.co.append(k)
        return i

    def quad(self, pts, mat):
        self.faces.append([self.v(p) for p in pts])
        self.mats.append(mat)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip=""):
        """Closed box with outward normals; skip e.g. "-z +z" leaves those faces out."""
        self.island()
        faces = {
            "-y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "+y": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
            "-x": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "-z": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
            "+z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        }
        sk = skip.split()
        for key, pts in faces.items():
            if key not in sk:
                self.quad(pts, mat(key) if callable(mat) else mat)

    def column(self, x0, x1, y0, y1, zs, mat_fn):
        """Closed box whose side faces are split at the heights in zs."""
        self.island()
        for j in range(len(zs) - 1):
            za, zb = zs[j], zs[j + 1]
            m = mat_fn(za, zb)
            self.quad([(x0, y0, za), (x1, y0, za), (x1, y0, zb), (x0, y0, zb)], m)
            self.quad([(x0, y1, za), (x0, y1, zb), (x1, y1, zb), (x1, y1, za)], m)
            self.quad([(x0, y0, za), (x0, y0, zb), (x0, y1, zb), (x0, y1, za)], m)
            self.quad([(x1, y0, za), (x1, y1, za), (x1, y1, zb), (x1, y0, zb)], m)
        self.quad([(x0, y0, zs[0]), (x0, y1, zs[0]), (x1, y1, zs[0]), (x1, y0, zs[0])], mat_fn(zs[0], zs[1]))
        self.quad([(x0, y0, zs[-1]), (x1, y0, zs[-1]), (x1, y1, zs[-1]), (x0, y1, zs[-1])], mat_fn(zs[-2], zs[-1]))

    def extrude(self, prof, edge_mats, x0, x1, cap_mat):
        """Closed prism along X from a cross-section [(y, z), ...] listed clockwise
        (Y right, Z up); edge_mats gives the material of each profile edge."""
        self.island()
        n = len(prof)
        for i in range(n):
            (ya, za), (yb, zb) = prof[i], prof[(i + 1) % n]
            self.quad([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], edge_mats[i])
        self.faces.append([self.v((x0, y, z)) for (y, z) in prof])
        self.mats.append(cap_mat)
        self.faces.append([self.v((x1, y, z)) for (y, z) in reversed(prof)])
        self.mats.append(cap_mat)

    def grid(self, xs, zs, y0, y1, holes, front, back, reveal, outer=False):
        """A slab in the XZ plane from y0 (front, faces -Y) to y1 (back, faces +Y),
        split at xs/zs. Cells in `holes` are open with reveal faces around them.
        outer=True also closes the outside perimeter."""
        self.island()
        nx, nz = len(xs) - 1, len(zs) - 1
        for i in range(nx):
            for j in range(nz):
                xa, xb, za, zb = xs[i], xs[i + 1], zs[j], zs[j + 1]
                if (i, j) in holes:
                    self.quad([(xa, y0, za), (xb, y0, za), (xb, y1, za), (xa, y1, za)], reveal)
                    self.quad([(xa, y0, zb), (xa, y1, zb), (xb, y1, zb), (xb, y0, zb)], reveal)
                    self.quad([(xa, y0, za), (xa, y1, za), (xa, y1, zb), (xa, y0, zb)], reveal)
                    self.quad([(xb, y0, za), (xb, y0, zb), (xb, y1, zb), (xb, y1, za)], reveal)
                    continue
                mf = front(xa, xb, za, zb) if callable(front) else front
                self.quad([(xa, y0, za), (xb, y0, za), (xb, y0, zb), (xa, y0, zb)], mf)
                self.quad([(xa, y1, za), (xa, y1, zb), (xb, y1, zb), (xb, y1, za)], back)
                if outer:
                    if i == 0:
                        self.quad([(xa, y0, za), (xa, y0, zb), (xa, y1, zb), (xa, y1, za)], reveal)
                    if i == nx - 1:
                        self.quad([(xb, y0, za), (xb, y1, za), (xb, y1, zb), (xb, y0, zb)], reveal)
                    if j == 0:
                        self.quad([(xa, y0, za), (xa, y1, za), (xb, y1, za), (xb, y0, za)], reveal)
                    if j == nz - 1:
                        self.quad([(xa, y0, zb), (xb, y0, zb), (xb, y1, zb), (xa, y1, zb)], reveal)

    def build(self, name, mats, coll, bevel=0.0, segs=2, uv_off=None, keep_flush=()):
        """keep_flush: planes like ('x', 0.0) whose edges never get bevelled
        (module joints), so neighbouring pieces meet without a groove."""
        import bmesh
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.co, [], self.faces)
        me.update()
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mats)
        bm = bmesh.new()
        bm.from_mesh(me)
        bw = bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
        lim = math.radians(30.0)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_face_angle(0.0) <= lim:
                continue
            flush = any(all(abs(v.co["xyz".index(ax)] - val) < 1e-4 for v in e.verts)
                        for ax, val in keep_flush)
            if bevel > 0 and not flush:
                e[bw] = 1.0
            else:
                e.smooth = False
        bm.to_mesh(me)
        bm.free()
        uv = me.uv_layers.new(name="UVMap")
        uv_off = uv_off or {}
        for poly in me.polygons:
            n = poly.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            key = ("+" if n[ax] > 0 else "-") + "xyz"[ax]
            du, dv = uv_off.get(key, (0.0, 0.0))
            for li in poly.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                if ax == 0:
                    u, w = (c.y if n.x > 0 else -c.y), c.z
                elif ax == 1:
                    u, w = (-c.x if n.y > 0 else c.x), c.z
                else:
                    u, w = c.x, c.y
                uv.data[li].uv = (u + du, w + dv)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        if bevel > 0:
            bv = ob.modifiers.new("Bevel", 'BEVEL')
            bv.width, bv.segments = bevel, segs
            bv.limit_method = 'WEIGHT'
            bv.use_clamp_overlap = True
        wn = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        return ob


def facade_mat(lintel=None):
    """Front faces: concrete for the floor-slab band and the lintel, brick elsewhere."""
    def f(xa, xb, za, zb):
        if zb <= SLAB + 1e-6:
            return 1
        if lintel and xa >= lintel[0] - 1e-6 and xb <= lintel[1] + 1e-6 \
                and za >= lintel[2] - 1e-6 and zb <= lintel[3] + 1e-6:
            return 1
        return 0
    return f


# ------------------------------------------------------------------ kit pieces
def register(ob, masters):
    c = bpy.data.collections.new("KIT_" + ob.name)
    masters.children.link(c)
    for uc in list(ob.users_collection):
        uc.objects.unlink(ob)
    c.objects.link(ob)
    PIECES[ob.name] = c
    ORDER.append(ob.name)
    return ob


def build_kit(M, masters):
    WALLM = [M.brick, M.concrete, M.plaster]     # 0 brick, 1 concrete, 2 plaster
    BRICKM = [M.brick, M.concrete]
    WALL_JOINTS = (("x", 0.0), ("x", BAY), ("z", 0.0), ("z", STORY))
    band = lambda za, zb: 1 if zb <= SLAB + 1e-6 else 0
    tmp = masters

    # solid wall
    p = Part()
    p.grid([0, BAY], [0, SLAB, STORY], 0, WALL_T, set(), facade_mat(), 2, 1, outer=True)
    register(p.build("SM_HC_Wall_Solid", WALLM, tmp, bevel=0.01, keep_flush=WALL_JOINTS), masters)

    # window wall: 1.2 x 1.5 m opening, 0.9 m sill, concrete lintel, precast sill
    p = Part()
    p.grid([0, 0.75, 0.9, 2.1, 2.25, BAY], [0, SLAB, 1.15, 2.65, 2.80, STORY], 0, WALL_T,
           {(2, 2)}, facade_mat((0.75, 2.25, 2.65, 2.80)), 2, 1, outer=True)
    p.box(0.84, 2.16, -0.06, 0.125, 1.09, 1.16, 1)
    register(p.build("SM_HC_Wall_Window", WALLM, tmp, bevel=0.01, keep_flush=WALL_JOINTS), masters)

    # balcony door wall: 1.8 x 2.2 m opening at floor level
    p = Part()
    p.grid([0, 0.45, 0.6, 2.4, 2.55, BAY], [0, SLAB, 2.45, 2.60, STORY], 0, WALL_T,
           {(2, 1)}, facade_mat((0.45, 2.55, 2.45, 2.60)), 2, 1, outer=True)
    register(p.build("SM_HC_Wall_BalconyDoor", WALLM, tmp, bevel=0.01, keep_flush=WALL_JOINTS), masters)

    # entrance wall: 1.6 x 2.4 m opening
    p = Part()
    p.grid([0, 0.55, 0.7, 2.3, 2.45, BAY], [0, SLAB, 2.65, 2.85, STORY], 0, WALL_T,
           {(2, 1)}, facade_mat((0.55, 2.45, 2.65, 2.85)), 2, 1, outer=True)
    register(p.build("SM_HC_Wall_Entrance", WALLM, tmp, bevel=0.01, keep_flush=WALL_JOINTS), masters)

    # outside corner column (closed), UVs offset so the brick bond wraps the corner
    p = Part()
    p.column(0, WALL_T, 0, WALL_T, [0, SLAB, STORY], band)
    register(p.build("SM_HC_Corner", BRICKM, tmp, bevel=0.01,
                     uv_off={"-y": (BAY - WALL_T, 0.0), "-x": (WALL_T, 0.0)},
                     keep_flush=(("x", WALL_T), ("y", WALL_T), ("z", 0.0), ("z", STORY))), masters)

    # floor tile 3 x 3 m: floor on top, ceiling below
    p = Part()
    p.box(0, BAY, 0, BAY, 0, SLAB, lambda k: 1 if k == "-z" else 0)
    register(p.build("SM_HC_Floor", [M.concrete, M.plaster], tmp), masters)

    # parapet 1.0 m with a precast coping that overhangs 5 cm outside
    p = Part()
    prof = [(0, 0), (0, SLAB), (0, 0.99), (-0.05, 0.99), (-0.05, 1.08), (WALL_T + 0.03, 1.08),
            (WALL_T + 0.03, 0.99), (WALL_T, 0.99), (WALL_T, 0)]
    p.extrude(prof, [1, 0, 1, 1, 1, 1, 1, 0, 1], 0, BAY, 0)
    register(p.build("SM_HC_Parapet", BRICKM, tmp, bevel=0.01,
                     keep_flush=(("x", 0.0), ("x", BAY), ("z", 0.0))), masters)

    p = Part()
    p.column(0, WALL_T, 0, WALL_T, [0, SLAB, 1.0], band)
    p.box(-0.05, WALL_T + 0.01, -0.05, WALL_T + 0.01, 0.985, 1.085, 1)   # corner cap sits 5 mm proud
    register(p.build("SM_HC_ParapetCorner", BRICKM, tmp, bevel=0.01,
                     uv_off={"-y": (BAY - WALL_T, 0.0), "-x": (WALL_T, 0.0)},
                     keep_flush=(("x", WALL_T), ("y", WALL_T), ("z", 0.0))), masters)

    # double-hung window: frame set 12 cm back from the brick, two staggered sashes
    p = Part()
    fw = 0.06
    p.grid([0.89, 0.89 + fw, 2.11 - fw, 2.11], [1.14, 1.14 + fw, 2.66 - fw, 2.66], 0.12, 0.19,
           {(1, 1)}, 0, 0, 0)
    sw = 0.05
    for z0, z1, y0, y1 in ((1.195, 1.93, 0.158, 0.188), (1.89, 2.605, 0.125, 0.152)):
        p.grid([0.945, 0.945 + sw, 2.055 - sw, 2.055], [z0, z0 + sw, z1 - sw, z1], y0, y1,
               {(1, 1)}, 0, 0, 0, outer=True)
        gy = (y0 + y1) / 2.0
        p.box(0.945 + sw - 0.005, 2.055 - sw + 0.005, gy - 0.006, gy + 0.006,
              z0 + sw - 0.005, z1 - sw + 0.005, 1)
    register(p.build("SM_HC_Window_DH", [M.frame, M.glass], tmp, bevel=0.003), masters)

    # sliding balcony door: frame plus two staggered glass panels and a handle
    p = Part()
    p.grid([0.59, 0.59 + fw, 2.41 - fw, 2.41], [0.24, 0.24 + fw, 2.46 - fw, 2.46], 0.12, 0.19,
           {(1, 1)}, 0, 0, 0)
    pw = 0.06
    for x0, x1, y0, y1 in ((0.645, 1.55, 0.158, 0.188), (1.45, 2.355, 0.125, 0.152)):
        p.grid([x0, x0 + pw, x1 - pw, x1], [0.295, 0.295 + pw, 2.405 - pw, 2.405], y0, y1,
               {(1, 1)}, 0, 0, 0, outer=True)
        gy = (y0 + y1) / 2.0
        p.box(x0 + pw - 0.005, x1 - pw + 0.005, gy - 0.006, gy + 0.006, 0.35, 2.35, 1)
    p.box(1.50, 1.53, 0.185, 0.21, 1.00, 1.20, 0)
    register(p.build("SM_HC_Door_Sliding", [M.frame, M.glass], tmp, bevel=0.003), masters)

    # entrance: steel frame with a low threshold, two glazed leaves with pull bars
    p = Part()
    p.grid([0.69, 0.77, 2.23, 2.31], [0.24, 0.27, 2.58, 2.66], 0.10, 0.20, {(1, 1)}, 0, 0, 0)
    for x0, x1, bar in ((0.765, 1.498, 1.40), (1.502, 2.235, 1.575)):
        p.grid([x0, x0 + 0.10, x1 - 0.10, x1], [0.265, 0.60, 2.485, 2.585], 0.13, 0.175,
               {(1, 1)}, 0, 0, 0, outer=True)
        p.box(x0 + 0.095, x1 - 0.095, 0.1465, 0.1585, 0.595, 2.49, 1)
        p.box(bar, bar + 0.025, 0.07, 0.095, 0.95, 1.55, 0)
        for zz in (1.0, 1.47):
            p.box(bar + 0.002, bar + 0.023, 0.09, 0.135, zz, zz + 0.03, 0)
    register(p.build("SM_HC_Door_Entrance", [M.steel, M.glass], tmp, bevel=0.003), masters)

    # balcony: cantilevered slab, steel rail at 1.07 m, balusters every 0.10 m
    p = Part()
    p.box(0, BAY, -1.4, 0.02, 0.02, 0.20, 0)
    for px, py in ((0.05, -1.35), (1.5, -1.35), (2.95, -1.35), (0.05, -0.06), (2.95, -0.06)):
        p.box(px - 0.025, px + 0.025, py - 0.025, py + 0.025, 0.18, 1.29, 1, skip="-z")
    for za, zb in ((0.30, 0.34), (1.22, 1.26)):
        p.box(0.07, 2.93, -1.37, -1.33, za, zb, 1, skip="-x +x")
        p.box(0.03, 0.07, -1.35, 0.02, za, zb, 1, skip="-y +y")
        p.box(2.93, 2.97, -1.35, 0.02, za, zb, 1, skip="-y +y")
    x = 0.17
    while x < 2.86:
        if abs(x - 1.5) > 0.06:
            p.box(x - 0.008, x + 0.008, -1.358, -1.342, 0.33, 1.23, 1, skip="-z +z")
        x += 0.10
    y = -1.23
    while y < -0.10:
        for bx in (0.05, 2.95):
            p.box(bx - 0.008, bx + 0.008, y - 0.008, y + 0.008, 0.33, 1.23, 1, skip="-z +z")
        y += 0.10
    register(p.build("SM_HC_Balcony", [M.concrete, M.steel], tmp, bevel=0.003), masters)


# ------------------------------------------------------------------ assembly
def assemble(coll, layout):
    counts = {}
    L, D = NX * BAY + 2 * WALL_T, NY * BAY + 2 * WALL_T

    def inst(piece, loc, rot):
        counts[piece] = counts.get(piece, 0) + 1
        e = bpy.data.objects.new("%s_%03d" % (piece[3:], counts[piece]), None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = PIECES[piece]
        e.empty_display_size = 0.25
        e.location = loc
        e.rotation_euler = (0.0, 0.0, math.radians(rot))
        coll.objects.link(e)
        layout.append({"piece": piece, "blender_m": [round(v, 3) for v in loc], "rot_z_deg": rot,
                       "ue_cm": [round(loc[0] * 100, 1), round(-loc[1] * 100, 1), round(loc[2] * 100, 1)],
                       "ue_yaw_deg": (-rot) % 360})

    def opening(kind, loc, rot):
        if kind == "window":
            inst("SM_HC_Wall_Window", loc, rot); inst("SM_HC_Window_DH", loc, rot)
        elif kind == "balcony":
            inst("SM_HC_Wall_BalconyDoor", loc, rot); inst("SM_HC_Door_Sliding", loc, rot)
            inst("SM_HC_Balcony", loc, rot)
        elif kind == "entrance":
            inst("SM_HC_Wall_Entrance", loc, rot); inst("SM_HC_Door_Entrance", loc, rot)
        else:
            inst("SM_HC_Wall_Solid", loc, rot)

    for k in range(NS):
        z = k * STORY
        for i in range(NX):                                   # south front, outside -Y
            if k == 0:
                kind = "entrance" if i == 2 else "window"
            else:
                kind = "balcony" if i in (1, 4) else "window"
            opening(kind, (WALL_T + i * BAY, 0.0, z), 0)
        for j in range(NY):                                   # east, outside +X
            opening("window" if j in (0, NY - 1) else "solid", (L, WALL_T + j * BAY, z), 90)
        for i in range(NX):                                   # north back, outside +Y
            opening("window", (L - WALL_T - i * BAY, D, z), 180)
        for j in range(NY):                                   # west, outside -X
            opening("window" if j in (0, NY - 1) else "solid", (0.0, D - WALL_T - j * BAY, z), 270)
        for loc, rot in (((0, 0, z), 0), ((L, 0, z), 90), ((L, D, z), 180), ((0, D, z), 270)):
            inst("SM_HC_Corner", loc, rot)
    for k in range(NS + 1):                                   # floor plates incl. the roof
        for i in range(NX):
            for j in range(NY):
                inst("SM_HC_Floor", (WALL_T + i * BAY, WALL_T + j * BAY, k * STORY), 0)
    zr = NS * STORY                                           # roof parapet
    for i in range(NX):
        inst("SM_HC_Parapet", (WALL_T + i * BAY, 0.0, zr), 0)
        inst("SM_HC_Parapet", (L - WALL_T - i * BAY, D, zr), 180)
    for j in range(NY):
        inst("SM_HC_Parapet", (L, WALL_T + j * BAY, zr), 90)
        inst("SM_HC_Parapet", (0.0, D - WALL_T - j * BAY, zr), 270)
    for loc, rot in (((0, 0, zr), 0), ((L, 0, zr), 90), ((L, D, zr), 180), ((0, D, zr), 270)):
        inst("SM_HC_ParapetCorner", loc, rot)
    return counts, (L, D)


SHEET = [  # x position on the kit sheet, pieces shown together there
    (0.0, ["SM_HC_Wall_Solid"]),
    (4.0, ["SM_HC_Wall_Window", "SM_HC_Window_DH"]),
    (8.0, ["SM_HC_Wall_BalconyDoor", "SM_HC_Door_Sliding", "SM_HC_Balcony"]),
    (12.0, ["SM_HC_Wall_Entrance", "SM_HC_Door_Entrance"]),
    (16.0, ["SM_HC_Corner"]),
    (17.5, ["SM_HC_Parapet"]),
    (21.5, ["SM_HC_ParapetCorner"]),
    (23.0, ["SM_HC_Floor"]),
]


def kit_sheet(coll):
    for x, names in SHEET:
        for name in names:
            e = bpy.data.objects.new("Sheet_" + name[3:], None)
            e.instance_type = 'COLLECTION'
            e.instance_collection = PIECES[name]
            e.empty_display_size = 0.25
            e.location = (x, -30.0, 0.0)
            coll.objects.link(e)


# ------------------------------------------------------------------ look-dev helpers
def ref_box(name, x0, x1, y0, y1, z0, z1, mat, coll):
    p = Part()
    p.box(x0, x1, y0, y1, z0, z1, 0)
    ob = p.build(name, [mat], coll)
    ob.modifiers.clear()
    return ob


def figure(name, loc, mat, coll):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.22)
    for v in bm.verts:
        if v.co.z > 1e-4:
            v.co.z += 0.68
        elif v.co.z < -1e-4:
            v.co.z -= 0.68
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.9), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    return ob


def camera(name, loc, target, lens, coll):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 1000.0
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(ob)
    return ob


def lookdev(M, ref, lgt, size):
    L, D = size
    ref_box("REF_Street", -40, 60, -45, 50, -0.35, -0.15, M.asphalt, ref)
    ref_box("REF_Sidewalk", -4, L + 4, -4, D + 4, -0.15, 0.0, M.concrete, ref)
    figure("REF_Figure", (7.5, -1.6, 0.0), M.scale, ref)
    sd = bpy.data.lights.new("LGT_Sun", 'SUN')
    sd.energy = 3.5
    sd.angle = math.radians(1.5)
    sd.color = (1.0, 0.9, 0.78)
    sun = bpy.data.objects.new("LGT_Sun", sd)
    sun.rotation_euler = (math.radians(62.0), 0.0, math.radians(-38.0))
    lgt.objects.link(sun)
    scene = bpy.context.scene
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    nt = w.node_tree
    if nt is None:
        w.use_nodes = True
        nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None)
    if bg is not None:
        bg.inputs[0].default_value = (0.36, 0.47, 0.66, 1.0)
        bg.inputs[1].default_value = 0.8
    street = camera("CAM_HC_Street", (-13.0, -20.0, 1.7), (8.5, 4.0, 8.5), 22.0, lgt)
    camera("CAM_HC_Detail", (9.6, -6.8, 5.2), (4.8, -0.6, 7.2), 35.0, lgt)
    camera("CAM_HC_KitSheet", (13.0, -56.0, 7.0), (13.0, -30.5, 1.3), 30.0, lgt)
    scene.camera = street


# ------------------------------------------------------------------ plumbing
def _remove_data(d):
    try:
        if d is None or d.users:
            return
        for coll in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
            if d.name in coll and coll[d.name] == d:
                coll.remove(d)
                return
    except ReferenceError:
        pass


def wipe():
    root = bpy.data.collections.get(ROOT)
    if root is None:
        return
    colls = [root] + list(root.children_recursive)
    datas = []
    for c in colls:
        for ob in list(c.objects):
            datas.append(ob.data)
            bpy.data.objects.remove(ob, do_unlink=True)
    for d in datas:
        _remove_data(d)
    for c in reversed(colls):
        bpy.data.collections.remove(c)


def remove_startup_defaults():
    if bpy.data.filepath:
        return
    c = bpy.data.collections.get("Collection")
    if c is None or c.children:
        return
    if sorted(o.name for o in c.objects) != ["Camera", "Cube", "Light"]:
        return
    for ob in list(c.objects):
        d = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        _remove_data(d)
    bpy.data.collections.remove(c)


def get_coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children:
        parent.children.link(c)
    return c


def layer_coll(name, lc=None):
    lc = lc or bpy.context.view_layer.layer_collection
    if lc.name == name:
        return lc
    for ch in lc.children:
        r = layer_coll(name, ch)
        if r is not None:
            return r
    return None


def viewport_setup():
    wm = bpy.context.window_manager
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.color_type = 'MATERIAL'
                    sp.shading.type = 'MATERIAL'
                    sp.shading.use_scene_lights = True
                    sp.shading.use_scene_world = True
                    sp.clip_end = 1000.0


def render_setup():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 128
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.refresh_devices()
        if any(d.type == 'OPTIX' for d in prefs.devices):
            prefs.compute_device_type = 'OPTIX'
            for d in prefs.devices:
                d.use = d.type == 'OPTIX'
            sc.cycles.device = 'GPU'
    except Exception as e:
        log("GPU setup skipped:", e)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = 'AgX'


def export_pieces():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    lc = layer_coll("KIT_HC_Masters")
    lc.exclude = False
    vl = bpy.context.view_layer
    vl.update()
    written = []
    for name in ORDER:
        ob = bpy.data.objects[name]
        for o in bpy.context.scene.objects:
            if o is not None and o.select_get():
                o.select_set(False)
        ob.select_set(True)
        vl.objects.active = ob
        path = os.path.join(EXPORT_DIR, name + ".fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True,
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
            mesh_smooth_type='FACE', use_triangles=True, use_tspace=True, add_leaf_bones=False,
            use_custom_props=False, bake_anim=False, path_mode='AUTO')
        ob.select_set(False)
        written.append((name, os.path.getsize(path)))
    lc.exclude = True
    vl.update()
    return written


def piece_tris():
    dg = bpy.context.evaluated_depsgraph_get()
    lc = layer_coll("KIT_HC_Masters")
    lc.exclude = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for name in ORDER:
        ob = bpy.data.objects[name]
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        out[name] = sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    lc.exclude = True
    bpy.context.view_layer.update()
    return out


def save_if_untitled():
    if bpy.data.filepath or not SAVE_IF_UNTITLED:
        return bpy.data.filepath or None
    os.makedirs(BLEND_DIR, exist_ok=True)
    v = 1
    while os.path.exists(os.path.join(BLEND_DIR, "TD_Kit_HalloranCourt_v%03d.blend" % v)):
        v += 1
    path = os.path.join(BLEND_DIR, "TD_Kit_HalloranCourt_v%03d.blend" % v)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def main():
    PIECES.clear()
    ORDER.clear()
    remove_startup_defaults()
    wipe()
    scene = bpy.context.scene
    us = scene.unit_settings
    us.system, us.scale_length, us.length_unit = 'METRIC', 1.0, 'METERS'
    M = make_materials()
    root = get_coll(ROOT, scene.collection)
    masters = get_coll("KIT_HC_Masters", root)
    asm = get_coll("ASM_HalloranCourt", root)
    sheet = get_coll("KIT_HC_Sheet", root)
    ref = get_coll("REF_HC", root)
    lgt = get_coll("LGT_HC", root)
    build_kit(M, masters)
    layer_coll("KIT_HC_Masters").exclude = True
    layout = []
    counts, size = assemble(asm, layout)
    kit_sheet(sheet)
    lookdev(M, ref, lgt, size)
    render_setup()
    try:
        viewport_setup()
    except Exception as e:
        log("viewport setup skipped:", e)
    tris = piece_tris()
    building_tris = sum(tris[k] * n for k, n in counts.items())
    report = {"pieces": len(ORDER), "piece_tris": tris, "instances": len(layout),
              "building_tris": building_tris, "footprint_m": [round(size[0], 2), round(size[1], 2)],
              "height_m": NS * STORY + 1.08}
    if EXPORT:
        files = export_pieces()
        lp = os.path.join(EXPORT_DIR, "HC_Building_layout.json")
        with open(lp, "w") as fh:
            json.dump({"building": "Halloran Court", "metrics_m": {"bay": BAY, "story": STORY, "slab": SLAB,
                       "wall": WALL_T}, "axes": "ue_cm assumes the FBX import maps Blender Y to Unreal -Y; "
                       "ue_yaw_deg = -Blender Z rotation. Check one piece against the Blender file.",
                       "instances": layout}, fh, indent=1)
        report.update(export_dir=EXPORT_DIR, fbx_files=len(files), fbx_bytes=sum(b for _, b in files), layout=lp)
    report["blend"] = save_if_untitled()
    log(report)
    return report


if __name__ == "__main__":
    main()
