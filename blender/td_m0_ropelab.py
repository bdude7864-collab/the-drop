# ==========================================================================
#  THE DROP  -  M0 Rope Lab gray-box  (Blender 5.3)
#  Run with Alt+P. Re-running wipes and rebuilds everything under "TD_RopeLab"
#  and re-exports the FBX + anchor list for Unreal.
#
#  Gray-box rules used here (senior blockout habits):
#   - real meters, 1 Blender unit = 1 m, nothing scaled or rotated at object level
#   - one convex box per piece, so Unreal's auto collision matches each piece exactly
#   - pieces overlap 2-5 cm instead of meeting face to face: no coplanar faces,
#     no z-fighting, no light leaks
#   - origins at the bottom-center of every piece
#   - naming: SM_GB_* (export), REF_* / LGT_* / CAM_* (helpers, never exported)
#  Colour code: gray = structure, orange = bolt anchor, red = rope-rub hazard,
#  green = spawn pad, blue-gray = natural anchor / prop, brown = bad anchor
#  (breaks under load), blue = water, yellow = 1.8 m scale figure.
# ==========================================================================
import bpy, bmesh, math, json, os
from mathutils import Vector

ROOT = "TD_RopeLab"
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
BLEND_DIR = os.path.join(BASE_DIR, "blender")
EXPORT_DIR = os.path.join(BASE_DIR, "export")
FBX_NAME = "TD_M0_RopeLab.fbx"
ANCHORS_NAME = "TD_M0_RopeLab_anchors.json"
SAVE_IF_UNTITLED = True     # first run in a new file saves TD_M0_RopeLab_v###.blend
EXPORT = True               # writes the FBX + anchor JSON every run

ANCHORS = []    # names of anchor marker objects, in build order
NATURAL = []    # names of natural / breakable anchor objects


def log(*a):
    print("[ropelab]", *a)


# ------------------------------------------------------------------ materials
# name: (base color, roughness, world-space 1 m checker, emission strength)
PALETTE = {
    "M_GB_Floor":     ((0.46, 0.46, 0.46), 0.85, True, 0.0),
    "M_GB_Wall":      ((0.34, 0.34, 0.35), 0.85, True, 0.0),
    "M_GB_Anchor":    ((1.00, 0.40, 0.02), 0.40, False, 1.5),
    "M_GB_Hazard":    ((0.80, 0.04, 0.03), 0.60, False, 0.3),
    "M_GB_Safe":      ((0.08, 0.55, 0.18), 0.60, False, 0.2),
    "M_GB_Water":     ((0.03, 0.18, 0.50), 0.08, False, 0.0),
    "M_GB_Prop":      ((0.28, 0.38, 0.50), 0.50, False, 0.0),
    "M_GB_Breakable": ((0.32, 0.18, 0.07), 0.90, False, 0.0),
    "M_REF_Scale":    ((0.95, 0.72, 0.10), 0.50, False, 0.3),
    "M_REF_Label":    ((0.95, 0.95, 0.95), 0.50, False, 2.0),
}


def make_material(name, color, rough, checker, emit):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)   # Solid-mode viewport colour
    m.roughness = rough
    nt = m.node_tree
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    if not checker:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        return m
    # world-space 1 m checker: floor(x)+floor(y)+floor(z), mod 2 -> two greys.
    # Reads scale at a glance in Blender; in Unreal swap in a world-grid material.
    L = nt.links.new
    geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-900, 0)
    off = nt.nodes.new("ShaderNodeVectorMath"); off.operation = 'ADD'; off.location = (-720, 0)
    off.inputs[1].default_value = (0.001, 0.001, 0.001)
    flo = nt.nodes.new("ShaderNodeVectorMath"); flo.operation = 'FLOOR'; flo.location = (-540, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-360, 0)
    a1 = nt.nodes.new("ShaderNodeMath"); a1.operation = 'ADD'; a1.location = (-180, 80)
    a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = 'ADD'; a2.location = (0, 80)
    md = nt.nodes.new("ShaderNodeMath"); md.operation = 'FLOORED_MODULO'; md.location = (0, -80)
    md.inputs[1].default_value = 2.0
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.location = (150, 0)
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1.0)
    mix.inputs[7].default_value = (color[0] * 0.8, color[1] * 0.8, color[2] * 0.8, 1.0)
    L(geo.outputs["Position"], off.inputs[0]); L(off.outputs[0], flo.inputs[0])
    L(flo.outputs[0], sep.inputs[0])
    L(sep.outputs[0], a1.inputs[0]); L(sep.outputs[1], a1.inputs[1])
    L(a1.outputs[0], a2.inputs[0]); L(sep.outputs[2], a2.inputs[1])
    L(a2.outputs[0], md.inputs[0]); L(md.outputs[0], mix.inputs[0])
    L(mix.outputs[2], bsdf.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ scene plumbing
def get_coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children:
        parent.children.link(c)
    return c


def _remove_data(d):
    try:
        if d is None or d.users:
            return
        for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
            if d.name in coll and coll[d.name] == d:
                coll.remove(d)
                return
    except ReferenceError:
        pass


def wipe():
    """Remove only what this script built (everything under ROOT)."""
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
    """Drop the default Cube/Light/Camera, but only in a brand-new untitled file."""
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


# ------------------------------------------------------------------ mesh builders
def finish(name, bm, mats, coll, loc, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mat in mats:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    return ob


def _new_bm():
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def box(name, x0, x1, y0, y1, z0, z1, mat, coll, top=None):
    """Axis-aligned box from min/max corners, origin at bottom-center.
    top: optional second material for the upward face (e.g. a hazard edge)."""
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    bm = _new_bm()
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, sz / 2.0), verts=bm.verts)
    mats = [mat]
    if top is not None:
        mats.append(top)
        for f in bm.faces:
            f.normal_update()
            if f.normal.z > 0.9:
                f.material_index = 1
    return finish(name, bm, mats, coll, ((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0))


def cylinder(name, x, y, z0, h, r, mat, coll, segs=16):
    bm = _new_bm()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=segs,
                          radius1=r, radius2=r, depth=h, calc_uvs=True)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, h / 2.0), verts=bm.verts)
    return finish(name, bm, [mat], coll, (x, y, z0))


def boulder(name, x, y, z_bottom, r, scale, mat, coll):
    bm = _new_bm()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, calc_uvs=True)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -zmin), verts=bm.verts)
    return finish(name, bm, [mat], coll, (x, y, z_bottom))


def anchor(name, pos, normal, kind, station, mat, coll):
    """Bolt marker: 12 cm wide, 18 cm proud of the surface, 2 cm sunk into it,
    pointing along the surface normal (rotation baked into the mesh)."""
    n = Vector(normal).normalized()
    bm = _new_bm()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=12,
                          radius1=0.06, radius2=0.06, depth=0.2, calc_uvs=True)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.08), verts=bm.verts)
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(n).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    ob = finish("SM_GB_Anchor_" + name, bm, [mat], coll, tuple(pos))
    ob["td_type"] = kind
    ob["td_station"] = station
    ob["td_normal"] = [n.x, n.y, n.z]
    ANCHORS.append(ob.name)
    return ob


def natural(ob, kind, station):
    ob["td_type"] = kind
    ob["td_station"] = station
    NATURAL.append(ob.name)
    return ob


def scale_figure(name, x, y, z, mat, coll):
    """1.8 m capsule (Unreal's mannequin is 180 cm). Helper only, never exported."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.22)
    for v in bm.verts:
        if v.co.z > 1e-4:
            v.co.z += 0.68
        elif v.co.z < -1e-4:
            v.co.z -= 0.68
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.9), verts=bm.verts)
    return finish(name, bm, [mat], coll, (x, y, z), smooth=True)


def label(name, text, loc, facing, mat, coll, size=1.2):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = 0.03
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    rz = {"S": 0.0, "E": math.pi / 2.0, "N": math.pi, "W": -math.pi / 2.0}[facing]
    ob.rotation_euler = (math.pi / 2.0, 0.0, rz)
    ob.location = loc
    ob.visible_shadow = False
    coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ the level
def build(M, C):
    W, F = M["M_GB_Wall"], M["M_GB_Floor"]
    A, H, S = M["M_GB_Anchor"], M["M_GB_Hazard"], M["M_GB_Safe"]
    P, B, WA = M["M_GB_Prop"], M["M_GB_Breakable"], M["M_GB_Water"]

    # Ground: 120 x 120 m, with a 12 m wide river channel crossing north-south
    g = C["GB_Ground"]
    box("SM_GB_Ground_West", -60, 12, -60, 60, -5, 0, F, g)
    box("SM_GB_Ground_East", 24, 60, -60, 60, -5, 0, F, g)
    box("SM_GB_Channel_Floor", 11.9, 24.1, -59.95, 59.95, -4.9, -4.0, F, g)
    box("SM_GB_Channel_Water", 11.95, 24.05, -59.9, 59.9, -4.05, -1.2, WA, g)

    # Main tower: 12 x 12 m core, 50 m deck with a 2 m cantilever to the north
    t = C["GB_Tower"]
    # the one exception to the overlap rule: the core meets the deck underside exactly, so no core edge sits buried
    # inside the deck where a rope trace starting in the deck could wrap on it (the faces meeting here are never seen)
    box("SM_GB_Tower_Core", -6, 6, -6, 6, -0.2, 49.0, W, t)
    box("SM_GB_Tower_Deck", -6.02, 6.02, -6.02, 8.0, 49.0, 50.0, F, t)

    s = C["GB_Stations"]
    # S2 (east): red rub lip 16 m below the deck; rebelay bolts on its outer face
    box("SM_GB_S2_RubLip", 5.95, 6.8, -1.5, 1.5, 33.6, 34.0, H, s)
    # S3 (south): buttress the rope rubs on (red top face); deviation bolt to the side
    box("SM_GB_S3_Buttress", -0.6, 0.6, -7.5, -5.95, 10.0, 26.0, W, s, top=H)
    # S4 (west): 0.45 m traverse ledge at 12 m, bolts at chest height every 3 m
    box("SM_GB_S4_TraverseLedge", -6.45, -5.95, -5.98, 5.98, 11.6, 12.0, W, s)
    # S5 (east, low): tyrolean balcony at 20 m facing tower B across the river
    box("SM_GB_S5_Balcony", 5.95, 8.0, -5.98, -2.0, 19.5, 20.0, W, s)
    # S7 (deck): natural anchors and one bad anchor
    natural(box("SM_GB_S7_ConcretePillar", -4.3, -3.7, 3.7, 4.3, 49.95, 51.2, P, s), "natural", "S7 Natural anchors")
    natural(box("SM_GB_S7_BeamPost_A", 0.875, 1.125, -3.125, -2.875, 49.95, 50.65, P, s), "natural", "S7 Natural anchors")
    natural(box("SM_GB_S7_BeamPost_B", 3.875, 4.125, -3.125, -2.875, 49.95, 50.65, P, s), "natural", "S7 Natural anchors")
    natural(box("SM_GB_S7_SteelBeam", 0.6, 4.4, -3.15, -2.85, 50.6, 50.9, P, s), "natural", "S7 Natural anchors")
    natural(boulder("SM_GB_S7_Boulder", -3.2, -3.2, 49.85, 0.9, (1.25, 1.0, 0.8), P, s), "natural", "S7 Natural anchors")
    natural(box("SM_GB_S7_RottenTimber", 2.0, 5.0, 3.0, 3.3, 49.95, 50.25, B, s), "breakable", "S7 Natural anchors")
    # spawn pads
    box("SM_GB_Spawn_Deck", -1, 1, 1, 3, 49.98, 50.04, S, s)
    box("SM_GB_Spawn_Ground", -1, 1, -15, -13, -0.02, 0.04, S, s)
    box("SM_GB_Spawn_Rim", -31, -29, -1, 1, 14.98, 15.04, S, s)

    # S5: tower B, 25 m across the river channel
    ty = C["GB_Tyrolean"]
    box("SM_GB_S5_TowerB", 30, 38, -8, 0, -0.2, 20.0, W, ty)

    # S6: the Rim - 15 m street-level edge with vehicle and lamppost anchors, haul below
    r = C["GB_RimStation"]
    box("SM_GB_S6_Cliff", -40, -18, -10, 10, -0.2, 15.0, W, r)
    box("SM_GB_S6_EdgeCurb", -18.3, -18.02, -9.98, 9.98, 14.95, 15.15, H, r)
    natural(box("SM_GB_S6_FireEngine", -25.5, -23.0, -5.0, 5.0, 14.95, 18.2, P, r), "natural", "S6 Rim + haul")
    natural(box("SM_GB_S6_Car", -23.6, -21.8, -9.6, -5.1, 14.95, 16.45, P, r), "natural", "S6 Rim + haul")
    natural(cylinder("SM_GB_S6_LampPole", -19.2, 8.0, 14.95, 7.05, 0.12, P, r), "natural", "S6 Rim + haul")
    box("SM_GB_S6_LampArm", -20.8, -19.2, 7.92, 8.08, 21.7, 21.86, P, r)
    box("SM_GB_S6_LampHead", -21.1, -20.5, 7.85, 8.15, 21.5, 21.75, P, r)
    box("SM_GB_S6_Stretcher", -16.8, -14.8, -0.3, 0.3, -0.02, 0.18, P, r)

    # Bolt anchors
    a = C["GB_Anchors"]
    up, east, west, south = (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, -1, 0)
    st1, st2, st3 = "S1 Free hang / knot pass", "S2 Rub lip + rebelay", "S3 Buttress + deviation"
    st4, st5, st6 = "S4 Traverse", "S5 Tyrolean", "S6 Rim + haul"
    anchor("S1_Top_A", (-0.6, 7.6, 50.0), up, "bolt", st1, A, a)
    anchor("S1_Top_B", (0.6, 7.6, 50.0), up, "bolt", st1, A, a)
    anchor("S2_Top_A", (5.6, -0.6, 50.0), up, "bolt", st2, A, a)
    anchor("S2_Top_B", (5.6, 0.6, 50.0), up, "bolt", st2, A, a)
    anchor("S2_Rebelay_A", (6.8, -0.6, 33.8), east, "rebelay", st2, A, a)
    anchor("S2_Rebelay_B", (6.8, 0.6, 33.8), east, "rebelay", st2, A, a)
    anchor("S3_Top_A", (-0.6, -5.6, 50.0), up, "bolt", st3, A, a)
    anchor("S3_Top_B", (0.6, -5.6, 50.0), up, "bolt", st3, A, a)
    anchor("S3_Deviation", (3.0, -6.0, 28.0), south, "deviation", st3, A, a)
    anchor("S4_Top_A", (-5.6, -0.6, 50.0), up, "bolt", st4, A, a)
    anchor("S4_Top_B", (-5.6, 0.6, 50.0), up, "bolt", st4, A, a)
    for i, y in enumerate((-4.5, -1.5, 1.5, 4.5)):
        anchor("S4_Traverse_%d" % (i + 1), (-6.0, y, 13.2), west, "traverse", st4, A, a)
    anchor("S5_TowerA_A", (6.0, -4.6, 21.4), east, "tyrolean", st5, A, a)
    anchor("S5_TowerA_B", (6.0, -3.4, 21.4), east, "tyrolean", st5, A, a)
    anchor("S5_TowerB_A", (30.6, -4.6, 20.0), up, "tyrolean", st5, A, a)
    anchor("S5_TowerB_B", (30.6, -3.4, 20.0), up, "tyrolean", st5, A, a)
    anchor("S6_Haul_A", (-19.0, -0.6, 15.0), up, "haul", st6, A, a)
    anchor("S6_Haul_B", (-19.0, 0.6, 15.0), up, "haul", st6, A, a)

    # Helpers: 1.8 m scale figures and station labels (never exported)
    rf, rl = C["REF_Scale"], C["REF_Labels"]
    RS, RL = M["M_REF_Scale"], M["M_REF_Label"]
    scale_figure("REF_Figure_Ground", 0.0, 12.5, 0.0, RS, rf)
    scale_figure("REF_Figure_Deck", 0.0, 2.0, 50.04, RS, rf)
    scale_figure("REF_Figure_Ledge", -6.2, 3.0, 12.0, RS, rf)
    scale_figure("REF_Figure_Balcony", 7.0, -3.0, 20.0, RS, rf)
    scale_figure("REF_Figure_TowerB", 34.0, -4.0, 20.0, RS, rf)
    scale_figure("REF_Figure_Rim", -30.0, 0.0, 15.04, RS, rf)
    label("REF_Label_S1", "S1  FREE HANG 50 m / KNOT PASS", (0.0, 14.0, 3.5), "N", RL, rl)
    label("REF_Label_S2", "S2  RUB LIP + REBELAY", (10.5, 0.0, 34.5), "E", RL, rl)
    label("REF_Label_S3", "S3  BUTTRESS + DEVIATION", (0.0, -11.0, 27.0), "S", RL, rl)
    label("REF_Label_S4", "S4  TRAVERSE LEDGE", (-10.5, 0.0, 14.0), "W", RL, rl)
    label("REF_Label_S5", "S5  TYROLEAN 25 m", (18.0, -4.0, 23.0), "S", RL, rl)
    label("REF_Label_S6", "S6  RIM ANCHORS + HAUL 15 m", (-29.0, -12.5, 20.5), "S", RL, rl)
    label("REF_Label_S7", "S7  NATURAL + BAD ANCHORS", (0.0, -9.0, 54.5), "S", RL, rl)


def review_rig(coll):
    scene = bpy.context.scene
    sun_d = bpy.data.lights.new("LGT_Sun", 'SUN')
    sun_d.energy = 4.0
    sun_d.angle = math.radians(2.0)
    sun = bpy.data.objects.new("LGT_Sun", sun_d)
    sun.rotation_euler = (math.radians(48.0), 0.0, math.radians(38.0))
    coll.objects.link(sun)
    cam_d = bpy.data.cameras.new("CAM_Review")
    cam_d.lens = 28.0
    cam_d.clip_end = 2000.0
    cam = bpy.data.objects.new("CAM_Review", cam_d)
    cam.location = (70.0, -82.0, 56.0)
    cam.rotation_euler = (Vector((-2.0, -1.0, 17.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cam)
    scene.camera = cam
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    nt = w.node_tree
    if nt is None:
        w.use_nodes = True
        nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None)
    if bg is not None:
        bg.inputs[0].default_value = (0.42, 0.48, 0.56, 1.0)
        bg.inputs[1].default_value = 0.9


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
                    sp.shading.color_type = 'MATERIAL'      # Solid mode: gray-box colours
                    sp.shading.type = 'MATERIAL'            # Material Preview: shows the 1 m checker
                    sp.shading.use_scene_lights = True
                    sp.shading.use_scene_world = True
                    sp.clip_end = 2000.0


# ------------------------------------------------------------------ output
def export_fbx(objs):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    vl = bpy.context.view_layer
    vl.update()
    for o in bpy.context.scene.objects:
        if o is not None and o.select_get():
            o.select_set(False)
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]
    path = os.path.join(EXPORT_DIR, FBX_NAME)
    res = bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
        mesh_smooth_type='FACE', use_triangles=True, use_tspace=True, add_leaf_bones=False,
        use_custom_props=False, bake_anim=False, path_mode='AUTO')
    for o in objs:
        o.select_set(False)
    return path, res


def export_anchors():
    rows = []
    for name in ANCHORS:
        ob = bpy.data.objects[name]
        p, n = ob.location, ob["td_normal"]
        rows.append({
            "name": name, "type": ob["td_type"], "station": ob["td_station"],
            "blender_m": [round(p.x, 3), round(p.y, 3), round(p.z, 3)],
            "blender_normal": [round(n[0], 3), round(n[1], 3), round(n[2], 3)],
            "ue_cm": [round(p.x * 100, 1), round(-p.y * 100, 1), round(p.z * 100, 1)],
            "ue_normal": [round(n[0], 3), round(-n[1], 3), round(n[2], 3)],
        })
    for name in NATURAL:
        ob = bpy.data.objects[name]
        p, d = ob.location, ob.dimensions
        rows.append({
            "name": name, "type": ob["td_type"], "station": ob["td_station"],
            "blender_m": [round(p.x, 3), round(p.y, 3), round(p.z, 3)],
            "size_m": [round(d.x, 3), round(d.y, 3), round(d.z, 3)],
            "ue_cm": [round(p.x * 100, 1), round(-p.y * 100, 1), round(p.z * 100, 1)],
        })
    data = {
        "level": "TD_M0_RopeLab",
        "units": "blender_m = meters, Blender axes. ue_cm = centimeters, Unreal axes "
                 "(assumes the FBX import maps Blender Y to Unreal -Y; check one anchor against its SM_GB_Anchor actor).",
        "position_is": "bolt: the point on the surface; natural/breakable: bottom-center of the object",
        "anchors": rows,
    }
    path = os.path.join(EXPORT_DIR, ANCHORS_NAME)
    with open(path, "w") as fh:
        json.dump(data, fh, indent=2)
    return path, len(rows)


def save_if_untitled():
    if bpy.data.filepath or not SAVE_IF_UNTITLED:
        return bpy.data.filepath or None
    os.makedirs(BLEND_DIR, exist_ok=True)
    v = 1
    while os.path.exists(os.path.join(BLEND_DIR, "TD_M0_RopeLab_v%03d.blend" % v)):
        v += 1
    path = os.path.join(BLEND_DIR, "TD_M0_RopeLab_v%03d.blend" % v)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def main():
    ANCHORS.clear()
    NATURAL.clear()
    remove_startup_defaults()
    wipe()
    scene = bpy.context.scene
    us = scene.unit_settings
    us.system, us.scale_length, us.length_unit = 'METRIC', 1.0, 'METERS'
    M = {n: make_material(n, *v) for n, v in PALETTE.items()}
    root = get_coll(ROOT, scene.collection)
    C = {k: get_coll(k, root) for k in (
        "GB_Ground", "GB_Tower", "GB_Stations", "GB_Tyrolean", "GB_RimStation",
        "GB_Anchors", "REF_Scale", "REF_Labels", "LGT_Review")}
    build(M, C)
    review_rig(C["LGT_Review"])
    try:
        viewport_setup()
    except Exception as e:
        log("viewport setup skipped:", e)
    export_objs = [o for k, c in C.items() if k.startswith("GB_") for o in c.objects if o.type == 'MESH']
    tris = 0
    for o in export_objs:
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    report = {"export_objects": len(export_objs), "anchors": len(ANCHORS),
              "natural_anchors": len(NATURAL), "tris": tris}
    if EXPORT:
        fbx, res = export_fbx(export_objs)
        js, n = export_anchors()
        report.update(fbx=fbx, fbx_result=list(res), fbx_bytes=os.path.getsize(fbx),
                      anchors_json=js, anchor_rows=n)
    report["blend"] = save_if_untitled()
    log(report)
    return report


if __name__ == "__main__":
    main()
