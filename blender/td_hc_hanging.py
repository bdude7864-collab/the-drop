# ==========================================================================
#  THE DROP  -  Halloran Court: damage pieces + the hanging block (Blender 5.3)
#  Run AFTER td_kit_halloran_court.py in the same file (needs the KIT_SM_HC_*
#  collections). Re-running wipes and rebuilds everything under
#  "TD_HalloranCourt_Hanging" and re-exports the damage pieces.
#
#  Damage pieces are made the way real damage happens, not as decoration:
#   - brick tears follow the mortar courses (stair-step cracks); the concrete
#     floor band breaks irregularly
#   - broken slabs show 12 mm rebar in a top and bottom layer, bent down
#     where the slab dropped
#   - fracture faces get their own material (crushed concrete / brick core)
#  The hanging block: the north half of Halloran Court fell into the void. The
#  rest leans 10 degrees back into the hole on its street-side footing: the rim
#  gave way under its back edge, so the back sank about a metre and the top
#  leans 3 m out over the void, while the front stays on the pavement. (It used
#  to pivot 26 degrees on the rim, which lifted the whole street side out of
#  the ground like a seesaw, and read as fake.)
# ==========================================================================
import bpy, bmesh, math, json, os, random
from mathutils import Vector, Matrix

ROOT = "TD_HalloranCourt_Hanging"
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
EXPORT_DIR = os.path.join(BASE_DIR, "export", "HalloranCourt")
EXPORT = True

BAY, STORY, SLAB, WALL_T = 3.0, 3.0, 0.25, 0.30
NX, NY, NS = 6, 4, 6
OX = 70.0              # the hanging set sits 70 m east of the intact building
HINGE_Y = 6.3          # rim edge under the building (where the north half broke away)
PIVOT_Y = 0.0          # the block leans on its street-side footing (pivot line along X)
TILT = -10.0           # degrees about X: the back sinks, the top leans north over the void
                       # (td_city_lowbank.HANG_TILT drops the ground and the crater's lip to match)
MASTERS = {}


def log(*a):
    print("[hanging]", *a)


# ------------------------------------------------------------------ materials
def _shader(name, color):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)
    nt = m.node_tree
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (400, 0)
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, b


def mat_fracture():
    """Crushed concrete with brick fragments: Voronoi cells mixed by value."""
    m, nt, b = _shader("M_HC_BrokenCore", (0.42, 0.36, 0.32))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 0)
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.location = (-700, 100)
    vo.inputs["Scale"].default_value = 9.0
    L(tc.outputs["Object"], vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-400, 100)
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.30, 0.29, 0.27, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.55, (0.52, 0.50, 0.46, 1.0)
    e = cr.elements.new(0.80); e.color = (0.33, 0.13, 0.08, 1.0)
    e = cr.elements.new(0.95); e.color = (0.45, 0.43, 0.40, 1.0)
    L(vo.outputs["Color"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-400, -250)
    n.inputs["Scale"].default_value = 40.0
    n.inputs["Detail"].default_value = 10.0
    L(tc.outputs["Object"], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (100, -250)
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.01
    L(n.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_rebar():
    m, nt, b = _shader("M_HC_Rebar", (0.22, 0.11, 0.06))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, 0)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-550, 0)
    n.inputs["Scale"].default_value = 30.0
    L(tc.outputs["Object"], n.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.location = (-250, 0)
    mix.inputs[6].default_value = (0.16, 0.08, 0.045, 1.0)
    mix.inputs[7].default_value = (0.36, 0.16, 0.06, 1.0)
    L(n.outputs["Fac"], mix.inputs[0]); L(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Metallic"].default_value = 0.3
    return m


def mat_soil():
    m, nt, b = _shader("M_REF_Soil", (0.20, 0.15, 0.11))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, 0)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-550, 0)
    n.inputs["Scale"].default_value = 0.6
    n.inputs["Detail"].default_value = 8.0
    L(tc.outputs["Object"], n.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.location = (-250, 0)
    mix.inputs[6].default_value = (0.13, 0.095, 0.07, 1.0)
    mix.inputs[7].default_value = (0.30, 0.24, 0.18, 1.0)
    L(n.outputs["Fac"], mix.inputs[0])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.location = (-550, -300)
    wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs["Scale"].default_value = 0.12
    wv.inputs["Distortion"].default_value = 10.0
    wv.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], wv.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMix"); st.data_type = 'RGBA'; st.location = (0, -100)
    st.blend_type = 'MULTIPLY'
    st.inputs[7].default_value = (0.72, 0.66, 0.58, 1.0)
    L(wv.outputs["Fac"], st.inputs[0]); L(mix.outputs[2], st.inputs[6])
    L(st.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    return m


def mat_foundation():
    """Below-grade concrete: mud-stained, heavier toward the bottom (it was in the ground)."""
    m, nt, b = _shader("M_HC_FoundationSoiled", (0.30, 0.27, 0.23))
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1100, 0)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-800, 150)
    n.inputs["Scale"].default_value = 1.5
    n.inputs["Detail"].default_value = 8.0
    L(tc.outputs["Object"], n.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-800, -150)
    L(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-600, -150)
    mr.inputs["From Min"].default_value = -3.2
    mr.inputs["From Max"].default_value = 0.0
    mr.inputs["To Min"].default_value = 0.75
    mr.inputs["To Max"].default_value = 0.0
    L(sep.outputs["Z"], mr.inputs["Value"])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = 'ADD'; add.use_clamp = True; add.location = (-400, 0)
    L(n.outputs["Fac"], add.inputs[0]); L(mr.outputs["Result"], add.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.location = (-200, 0)
    mix.inputs[6].default_value = (0.36, 0.34, 0.31, 1.0)
    mix.inputs[7].default_value = (0.13, 0.10, 0.075, 1.0)
    L(add.outputs[0], mix.inputs[0]); L(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    return m


# ------------------------------------------------------------------ helpers
def world_uvs(me):
    """Real-world box projection (1 UV unit = 1 m), same convention as the kit."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in poly.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                uv.data[li].uv = ((c.y if n.x > 0 else -c.y), c.z)
            elif ax == 1:
                uv.data[li].uv = ((-c.x if n.y > 0 else c.x), c.z)
            else:
                uv.data[li].uv = (c.x, c.y)


def prism(name, poly2d, plane, lo, hi, mat):
    """Closed prism from a 2D polygon (counter-clockwise) in plane 'xy' (extruded
    along z) or 'xz' (extruded along y)."""
    bm = bmesh.new()

    def p3(a, b, d):
        return (a, b, d) if plane == "xy" else (a, d, b)
    bot = [bm.verts.new(p3(a, b, lo)) for a, b in poly2d]
    top = [bm.verts.new(p3(a, b, hi)) for a, b in poly2d]
    bm.faces.new(bot)
    bm.faces.new(top)
    n = len(poly2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def boolean_cut(name, base_mesh, cutter, coll_tmp):
    """Exact boolean DIFFERENCE; returns a new mesh, fracture faces keep the cutter's material."""
    ob = bpy.data.objects.new(name + "_tmp", base_mesh.copy())
    coll_tmp.objects.link(ob)
    coll_tmp.objects.link(cutter)
    mod = ob.modifiers.new("Break", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter
    mod.material_mode = 'TRANSFER'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.name = name
    tmp_meshes = [ob.data, cutter.data]
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.objects.remove(cutter, do_unlink=True)
    for d in tmp_meshes:
        if d.users == 0:
            bpy.data.meshes.remove(d)
    return me


def finish_master(name, me, masters):
    world_uvs(me)
    me.shade_flat()
    ob = bpy.data.objects.new(name, me)
    c = bpy.data.collections.new("KIT_" + name)
    masters.children.link(c)
    c.objects.link(ob)
    MASTERS[name] = c
    return ob


def jag_line(rng, a0, a1, step, base, amp, quant_step=None, quant=0.0):
    """Jagged polyline samples (a, b): b wanders around `base`. With quant_step,
    b moves in steps of `quant` at every `quant_step` along a (masonry courses)."""
    pts, b, a = [], base, a0
    while a <= a1 + 1e-6:
        if quant_step:
            b += rng.choice((-1, 0, 0, 1)) * quant
        else:
            b += rng.uniform(-amp, amp) * 0.6
        b = max(base - amp, min(base + amp, b))
        pts.append((a, b))
        a += quant_step or step
    return pts


# ------------------------------------------------------------------ damage pieces
def break_line(rng, a0, a1, base, amp):
    """Concrete break: uneven steps, drifting depth, occasional chunks broken out."""
    pts, a = [], a0
    b = base + rng.uniform(-amp, amp) * 0.5
    while a < a1 - 1e-6:
        pts.append((a, b))
        a += rng.uniform(0.12, 0.45)
        b += rng.gauss(0.0, 0.16) + (base - b) * 0.15
        if rng.random() < 0.12:
            b += rng.choice((-1, 1)) * rng.uniform(0.25, 0.5)
        b = max(base - amp, min(base + amp, b))
    pts.append((a1, b))
    return pts


def floor_broken(M, masters, tmp, seed, name):
    rng = random.Random(seed)
    base = bpy.data.objects["SM_HC_Floor"].data
    line = break_line(rng, -0.5, 3.5, 1.7, 0.6)                  # break runs across X
    poly = line + [(3.5, 4.0), (-0.5, 4.0)]
    cut = prism("CUT_floor", poly, "xy", -0.5, 0.75, M["core"])
    me = boolean_cut(name, base, cut, tmp)
    # rebar: two layers, every 0.2 m, poking out of the break, some bent down
    bm = bmesh.new()
    bm.from_mesh(me)
    me.materials.append(M["rebar"])
    ri = len(me.materials) - 1

    def bar(a, b, r=0.006):
        d = Vector(b) - Vector(a)
        mat = Matrix.Translation((Vector(a) + Vector(b)) / 2) @ \
            Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=6,
                                    radius1=r, radius2=r, depth=d.length, matrix=mat)
        faces = {f for v in res["verts"] for f in v.link_faces}
        for f in faces:
            f.material_index = ri

    def edge_y(x):
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(xb - xa, 1e-6)
        return line[-1][1]

    x = 0.1
    while x < 2.95:
        for z in (0.05, 0.20):
            y0 = edge_y(x)
            out = rng.uniform(0.15, 0.6)
            p0 = (x, y0 - 0.15, z)
            p1 = (x, y0 + out * 0.5, z)
            bar(p0, p1)
            droop = rng.uniform(0.0, 1.0)
            ang = math.radians(rng.uniform(15, 70)) if droop > 0.35 else math.radians(rng.uniform(-5, 10))
            p2 = (x + rng.uniform(-0.05, 0.05), p1[1] + out * 0.5 * math.cos(ang), z - out * 0.5 * math.sin(ang))
            bar((p1[0], p1[1] - 0.01, p1[2]), p2)
        x += 0.2
    bm.to_mesh(me)
    bm.free()
    return finish_master(name, me, masters)


def wall_broken(M, masters, tmp, side, seed):
    """Solid wall torn at one end along a stair-step crack that follows the brick
    courses; the concrete floor band breaks irregularly. side 'hi' loses the +X
    end, 'lo' the -X end (so both side facades tear on their void side)."""
    rng = random.Random(seed)
    base = bpy.data.objects["SM_HC_Wall_Solid"].data
    course = 3.0 / 45.0
    edge = [(x, z) for z, x in jag_line(rng, -0.5, SLAB, 0.08, 1.9, 0.35)]
    x, z = edge[-1][0], SLAB
    while z <= STORY + 0.5:
        x = max(0.9, min(2.7, x + rng.choice((-0.1, 0.0, 0.1, 0.1))))
        edge += [(x, z), (x, z + course)]
        z += course
    clean = [edge[0]]
    for q in edge[1:]:
        if abs(q[0] - clean[-1][0]) > 1e-6 or abs(q[1] - clean[-1][1]) > 1e-6:
            clean.append(q)
    if side == "hi":
        poly = [(3.5, -0.5)] + clean + [(3.5, clean[-1][1])]
    else:
        poly = [(-0.5, -0.5)] + [(3.0 - a, b) for a, b in clean] + [(-0.5, clean[-1][1])]
    cut = prism("CUT_wall", poly, "xz", -0.5, 0.8, M["core"])
    name = "SM_HC_Wall_Solid_Broken_" + side.capitalize()
    return finish_master(name, boolean_cut(name, base, cut, tmp), masters)


def rubble(name, M, mat, masters, seed, size):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(18):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        v *= rng.uniform(0.75, 1.0)
        bm.verts.new((v.x * size[0], v.y * size[1], v.z * size[2]))
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, -zmin), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return finish_master(name, me, masters)


def partition(M, masters):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(BAY, 0.12, STORY - SLAB), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(BAY / 2, 0.06, (STORY - SLAB) / 2), verts=bm.verts)
    me = bpy.data.meshes.new("SM_HC_Partition")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials["M_HC_Plaster"])
    return finish_master("SM_HC_Partition", me, masters)


# ------------------------------------------------------------------ assembly
def hanging_building(coll, pivot, layout):
    L, D = NX * BAY + 2 * WALL_T, NY * BAY + 2 * WALL_T
    px, py = pivot.location.x, pivot.location.y

    def inst(piece, loc, rot):
        src = MASTERS.get(piece) or bpy.data.collections["KIT_" + piece]
        e = bpy.data.objects.new("H_" + piece[6:], None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = src
        e.empty_display_size = 0.2
        coll.objects.link(e)
        e.parent = pivot
        e.location = (OX + loc[0] - px, loc[1] - py, loc[2])
        e.rotation_euler = (0.0, 0.0, math.radians(rot))
        layout.append({"piece": piece, "local_m": [round(v, 3) for v in loc], "rot_z_deg": rot})

    def wall(kind, loc, rot):
        if kind == "window":
            inst("SM_HC_Wall_Window", loc, rot); inst("SM_HC_Window_DH", loc, rot)
        elif kind == "balcony":
            inst("SM_HC_Wall_BalconyDoor", loc, rot); inst("SM_HC_Door_Sliding", loc, rot)
            inst("SM_HC_Balcony", loc, rot)
        elif kind == "entrance":
            inst("SM_HC_Wall_Entrance", loc, rot); inst("SM_HC_Door_Entrance", loc, rot)
        else:
            inst(kind, loc, rot)

    keep_rows = 2            # side bays j = 0, 1 survive; j = 2 is torn; j = 3 fell
    for k in range(NS):
        z = k * STORY
        for i in range(NX):
            kind = ("entrance" if i == 2 else "window") if k == 0 else ("balcony" if i in (1, 4) else "window")
            wall(kind, (WALL_T + i * BAY, 0.0, z), 0)
        for j in range(keep_rows):
            kind = "window" if j == 0 else "SM_HC_Wall_Solid"
            wall(kind, (L, WALL_T + j * BAY, z), 90)
            wall(kind, (0.0, WALL_T + (j + 1) * BAY, z), 270)
        j = keep_rows
        inst("SM_HC_Wall_Solid_Broken_Hi", (L, WALL_T + j * BAY, z), 90)
        inst("SM_HC_Wall_Solid_Broken_Lo", (0.0, WALL_T + (j + 1) * BAY, z), 270)
        inst("SM_HC_Corner", (0, 0, z), 0)
        inst("SM_HC_Corner", (L, 0, z), 90)
        for xw in (6.3, 12.3):                                   # apartment partitions
            for jj in range(keep_rows):
                inst("SM_HC_Partition", (xw + 0.06, WALL_T + jj * BAY, z + SLAB), 90)
    for k in range(NS + 1):
        for i in range(NX):
            for j in range(keep_rows):
                inst("SM_HC_Floor", (WALL_T + i * BAY, WALL_T + j * BAY, k * STORY), 0)
            inst("SM_HC_Floor_Broken_" + "ABC"[(i * 7 + k * 5) % 3],
                 (WALL_T + i * BAY, WALL_T + keep_rows * BAY, k * STORY), 0)
    zr = NS * STORY
    for i in range(NX):
        inst("SM_HC_Parapet", (WALL_T + i * BAY, 0.0, zr), 0)
    for j in range(keep_rows):
        inst("SM_HC_Parapet", (L, WALL_T + j * BAY, zr), 90)
        inst("SM_HC_Parapet", (0.0, WALL_T + (j + 1) * BAY, zr), 270)
    inst("SM_HC_ParapetCorner", (0, 0, zr), 0)
    inst("SM_HC_ParapetCorner", (L, 0, zr), 90)
    return L, D


def interior_debris(coll, pivot, rng, L, layout):
    px, py = pivot.location.x, pivot.location.y
    names = [k for k in MASTERS if k.startswith("SM_HC_Rubble")]
    for k in range(NS + 1):
        for i in range(8):
            x = rng.uniform(0.7, L - 0.7)
            y = max(0.7, 7.1 - abs(rng.gauss(0.0, 2.4)))
            z = k * STORY + SLAB - 0.03
            piece = rng.choice(names)
            e = bpy.data.objects.new("H_Debris_%d_%02d" % (k, i), None)
            e.instance_type = 'COLLECTION'
            e.instance_collection = MASTERS[piece]
            coll.objects.link(e)
            e.parent = pivot
            e.location = (OX + x - px, y - py, z)
            rot = (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, 6.28))
            e.rotation_euler = rot
            sc = rng.uniform(0.35, 0.8)
            e.scale = (sc, sc, sc)
            layout.append({"piece": piece, "local_m": [round(x, 3), round(y, 3), round(z, 3)],
                           "rot_xyz_deg": [round(math.degrees(r), 1) for r in rot], "scale": round(sc, 3)})


def foundation(M, coll, pivot, L):
    """Concrete foundation and basement wall, sunk with the block; its back shows over the hole."""
    px, py = pivot.location.x, pivot.location.y
    ob = prism("REF_HC_Foundation", [(0, 0), (L, 0), (L, 7.3), (0, 7.3)], "xy", -3.2, 0.0,
               mat_foundation())
    coll.objects.link(ob)
    ob.parent = pivot
    ob.location = (OX - px, -py, 0.0)
    world_uvs(ob.data)
    return ob


def rim(M, coll, rng):
    """Street block ending in a jagged rim; soil face drops 45 m into the void."""
    edge = []
    x = OX + 110.0
    while x >= OX - 45.0:
        under = OX - 2.0 <= x <= OX + 21.0
        y = HINGE_Y + (rng.uniform(-0.25, 0.35) if under else 2.0 * math.sin(x * 0.07) + rng.uniform(-1.5, 1.5))
        edge.append((x, y))
        x -= 1.5
    poly = [(OX - 45.0, -45.0), (OX + 110.0, -45.0)] + edge
    ground = prism("REF_HC_Rim", poly, "xy", -45.0, -0.15, M["soil"])
    me = ground.data
    erode_cliff(me)
    me.materials.append(bpy.data.materials["M_REF_Asphalt"])
    for p in me.polygons:
        if p.normal.z > 0.9:
            p.material_index = 1
    world_uvs(me)
    coll.objects.link(ground)
    floor = prism("REF_HC_VoidFloor", [(OX - 50, -45), (OX + 130, -45), (OX + 130, 160), (OX - 50, 160)], "xy",
                  -47.0, -45.0, M["core"])
    coll.objects.link(floor)
    return ground


def cliff_recede(x, z):
    from mathutils import noise
    d = -z
    if d < 1.6:
        return 0.15 + 0.5 * d                      # base course undercut right under the asphalt
    n1 = noise.noise(Vector((x * 0.11, 3.7, z * 0.09)))
    n2 = noise.noise(Vector((x * 0.6, 9.1, z * 0.5)))
    band = math.sin(d * 0.55 + 2.0 * noise.noise(Vector((x * 0.03, 1.3, d * 0.05))))
    hard = 0.7 if band > 0.55 else 0.0             # harder layers stand out as ledges
    return max(0.0, 0.9 + 0.8 * n1 + 0.35 * n2 - hard)


def erode_cliff(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    tall = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0
            and min(v.co.y for v in e.verts) > -44.0]
    bmesh.ops.subdivide_edges(bm, edges=tall, cuts=40)
    for v in bm.verts:
        if v.co.y > -44.0 and -44.9 < v.co.z < -0.2:
            v.co.y -= cliff_recede(v.co.x, v.co.z)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = abs(f.normal.z) < 0.7
    bm.to_mesh(me)
    bm.free()


def scatter_rubble(coll, rng, n, area, zfn, tag):
    names = [k for k in MASTERS if k.startswith("SM_HC_Rubble")]
    for i in range(n):
        x = rng.uniform(area[0], area[1])
        y = rng.uniform(area[2], area[3])
        e = bpy.data.objects.new("Rubble_%s_%03d" % (tag, i), None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = MASTERS[rng.choice(names)]
        e.location = (x, y, zfn(x, y))
        e.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28))
        s = rng.uniform(0.5, 1.6)
        e.scale = (s, s, s)
        coll.objects.link(e)


def asphalt_slab(M, masters, seed):
    """Irregular 12 cm asphalt slab: asphalt top/bottom, crushed-core sides."""
    rng = random.Random(seed)
    k = 7
    poly = [(math.cos(a) * r * 0.75, math.sin(a) * r * 0.5) for a, r in
            [(2 * math.pi * i / k + rng.uniform(-0.2, 0.2), rng.uniform(0.75, 1.0)) for i in range(k)]]
    ob = prism("SM_HC_Debris_AsphaltSlab", poly, "xy", 0.0, 0.12, bpy.data.materials["M_REF_Asphalt"])
    me = ob.data
    me.materials.append(M["core"])
    for p in me.polygons:
        if abs(p.normal.z) < 0.5:
            p.material_index = 1
    bpy.data.objects.remove(ob, do_unlink=True)
    return finish_master("SM_HC_Debris_AsphaltSlab", me, masters)


def heave(coll, rng, L):
    """Pavement pried up where the foundation tore out of the street."""
    x = OX - 0.6
    i = 0
    while x < OX + L + 0.6:
        e = bpy.data.objects.new("Heave_%03d" % i, None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = MASTERS["SM_HC_Debris_AsphaltSlab"]
        e.location = (x, -1.05 + rng.uniform(-0.25, 0.1), -0.2)
        e.rotation_euler = (math.radians(rng.uniform(12, 38)), math.radians(rng.uniform(-8, 8)),
                            math.radians(rng.uniform(-12, 12)))
        coll.objects.link(e)
        x += rng.uniform(0.9, 1.4)
        i += 1


SHOTS = {"Drone": ("CAM_Hang_Drone", "LGT_Hang_Sun"), "Street": ("CAM_Hang_Street", "LGT_Sun")}
HIDE_FOR_SHOTS = ("ASM_HalloranCourt", "KIT_HC_Sheet", "REF_HC")


def render_shots(version="v001", shots=("Drone", "Street"), samples=128, pct=100):
    """Look-dev stills of the hanging set. Each shot has its own sun; the intact
    building and kit sheet are hidden while rendering, then everything is restored."""
    sc = bpy.context.scene
    out_dir = os.path.join(BASE_DIR, "renders")
    os.makedirs(out_dir, exist_ok=True)
    suns = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    keep = {"cam": sc.camera, "samples": sc.cycles.samples, "pct": sc.render.resolution_percentage,
            "fp": sc.render.filepath, "suns": {o.name: o.hide_render for o in suns}, "colls": {}}
    for n in HIDE_FOR_SHOTS:
        c = bpy.data.collections.get(n)
        if c is not None:
            keep["colls"][n] = c.hide_render
            c.hide_render = True
    sc.cycles.samples = samples
    sc.render.resolution_percentage = pct
    files = []
    try:
        for shot in shots:
            cam, sun = SHOTS[shot]
            for o in suns:
                o.hide_render = (o.name != sun)
            sc.camera = bpy.data.objects[cam]
            path = os.path.join(out_dir, "HC_Hang_%s_%s.png" % (version, shot))
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            files.append(path)
    finally:
        sc.camera, sc.cycles.samples = keep["cam"], keep["samples"]
        sc.render.resolution_percentage, sc.render.filepath = keep["pct"], keep["fp"]
        for o in suns:
            o.hide_render = keep["suns"][o.name]
        for n, v in keep["colls"].items():
            bpy.data.collections[n].hide_render = v
    return files


def camera(name, loc, target, lens, coll):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 2000.0
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ plumbing
def layer_coll(name, lc=None):
    lc = lc or bpy.context.view_layer.layer_collection
    if lc.name == name:
        return lc
    for ch in lc.children:
        r = layer_coll(name, ch)
        if r is not None:
            return r
    return None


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
        try:
            if d is not None and d.users == 0:
                for pool in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
                    if d.name in pool and pool[d.name] == d:
                        pool.remove(d)
                        break
        except ReferenceError:
            pass
    for c in reversed(colls):
        bpy.data.collections.remove(c)


def export_masters():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    lc = layer_coll("KIT_HC_DamageMasters")
    lc.exclude = False
    vl = bpy.context.view_layer
    vl.update()
    out = []
    for name in MASTERS:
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
        out.append((name, os.path.getsize(path)))
    lc.exclude = True
    vl.update()
    return out


def main():
    MASTERS.clear()
    if "KIT_SM_HC_Floor" not in bpy.data.collections:
        raise RuntimeError("Run td_kit_halloran_court.py first (the kit pieces are missing).")
    wipe()
    scene = bpy.context.scene
    root = bpy.data.collections.new(ROOT)
    scene.collection.children.link(root)
    masters = bpy.data.collections.new("KIT_HC_DamageMasters"); root.children.link(masters)
    tmp = bpy.data.collections.new("TMP_HC_Boolean"); root.children.link(tmp)
    asm = bpy.data.collections.new("ASM_HC_Hanging"); root.children.link(asm)
    ref = bpy.data.collections.new("REF_HC_Rim"); root.children.link(ref)
    lgt = bpy.data.collections.new("LGT_HC_Hanging"); root.children.link(lgt)
    M = {"core": mat_fracture(), "rebar": mat_rebar(), "soil": mat_soil()}

    for v, seed in (("A", 3), ("B", 4), ("C", 5)):
        floor_broken(M, masters, tmp, seed, "SM_HC_Floor_Broken_" + v)
    wall_broken(M, masters, tmp, "hi", seed=11)
    wall_broken(M, masters, tmp, "lo", seed=12)
    conc, brick = bpy.data.materials["M_HC_Concrete"], bpy.data.materials["M_HC_Brick"]
    rubble("SM_HC_Rubble_Concrete_A", M, conc, masters, 21, (0.9, 0.7, 0.35))
    rubble("SM_HC_Rubble_Concrete_B", M, conc, masters, 22, (0.5, 0.45, 0.3))
    rubble("SM_HC_Rubble_Concrete_C", M, M["core"], masters, 23, (1.4, 0.9, 0.25))
    rubble("SM_HC_Rubble_Brick_A", M, brick, masters, 24, (0.45, 0.35, 0.3))
    asphalt_slab(M, masters, 31)
    partition(M, masters)
    bpy.data.collections.remove(tmp)
    layer_coll("KIT_HC_DamageMasters").exclude = True

    pivot = bpy.data.objects.new("PIV_HC_Hinge", None)
    pivot.empty_display_type = 'ARROWS'
    pivot.empty_display_size = 3.0
    pivot.location = (OX, PIVOT_Y, 0.0)
    asm.objects.link(pivot)
    layout = []
    L, D = hanging_building(asm, pivot, layout)
    foundation(M, asm, pivot, L)
    interior_debris(asm, pivot, random.Random(9), L, layout)
    pivot.rotation_euler = (math.radians(TILT), 0.0, 0.0)

    rng = random.Random(7)
    rim(M, ref, rng)
    scatter_rubble(ref, rng, 40, (OX - 6, OX + L + 6, -6.0, -1.3), lambda x, y: -0.2, "Street")
    scatter_rubble(ref, rng, 12, (OX - 8, OX - 1.0, -1.0, HINGE_Y - 0.6), lambda x, y: -0.2, "West")
    scatter_rubble(ref, rng, 12, (OX + L + 1.0, OX + L + 8, -1.0, HINGE_Y - 0.6), lambda x, y: -0.2, "East")

    sd = bpy.data.lights.new("LGT_Hang_Sun", 'SUN')
    sd.energy = 2.2
    sd.angle = math.radians(3.0)
    sd.color = (1.0, 0.93, 0.85)
    sun = bpy.data.objects.new("LGT_Hang_Sun", sd)
    sun.rotation_euler = (math.radians(55.0), 0.0, math.radians(150.0))
    sun.hide_render = True          # per-shot sun: render_shots() switches it on
    lgt.objects.link(sun)
    camera("CAM_Hang_Drone", (OX + 42.0, 46.0, 16.0), (OX + 9.5, 9.0, 5.5), 30.0, lgt)
    camera("CAM_Hang_Street", (OX - 16.0, -26.0, 1.7), (OX + 9.0, 6.0, 9.0), 22.0, lgt)
    scene.camera = bpy.data.objects["CAM_Hang_Drone"]

    vl = bpy.context.view_layer
    vl.update()
    report = {"damage_masters": list(MASTERS), "instances": len(layout), "tilt_deg": TILT}
    tris = {}
    lc = layer_coll("KIT_HC_DamageMasters")
    lc.exclude = False
    vl.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for name in MASTERS:
        ev = bpy.data.objects[name].evaluated_get(dg)
        me = ev.to_mesh()
        tris[name] = sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    lc.exclude = True
    vl.update()
    report["tris"] = tris
    if EXPORT:
        stale = os.path.join(EXPORT_DIR, "SM_HC_Floor_Broken.fbx")      # replaced by _A/_B/_C
        if os.path.exists(stale):
            os.remove(stale)
        files = export_masters()
        lp = os.path.join(EXPORT_DIR, "HC_Hanging_layout.json")
        with open(lp, "w") as fh:
            json.dump({"setpiece": "Halloran Court, hanging", "hinge_blender_m": [OX, PIVOT_Y, 0.0],
                       "tilt_about_x_deg": TILT, "note": "local_m is relative to the building origin before "
                       "the tilt; apply the hinge rotation in Unreal (pivot actor) to match.",
                       "instances": layout}, fh, indent=1)
        report.update(fbx_files=len(files), fbx_bytes=sum(b for _, b in files), layout=lp)
    log(report)
    return report


if __name__ == "__main__":
    main()
