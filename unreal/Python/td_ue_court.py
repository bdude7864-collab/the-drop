"""THE DROP - mission 1.3 "Halloran Court": the night level in and over the hanging block.

  /Game/TheDrop/Maps/L_M1_TheCourt   this level: night lights, the roof where Eli starts, what hangs and drips on the way down, the
                                     mission's spots, gas and wires and Ana's own things in flat 2A, the stretcher's line, the
                                     rope team at the rim. L_HalloranCourt (the city, the hole, the block and its flats) is
                                     streamed in as an always-loaded sublevel and never saved from here.

Two steps, chosen by TD_COURT (both without it):
  assets   (loads no level) export/court and export/fire/SM_Court_* -> /Game/TheDrop/Environment/Court, with their materials
  level    places everything. Re-running replaces what this script placed (tag TD_Court) and nothing else, and saves only L_M1_TheCourt

  q.ue("unreal/Python/td_ue_court.py", tag="[TD court]", who="...", env={"TD_COURT": "assets"}, level=False)
  q.ue("unreal/Python/td_ue_court.py", tag="[TD court]", who="...", env={"TD_COURT": "level"})

Needs, in this order: blender/td_fire_bake.py -- court, blender/td_court_textures.py, unreal/Python/td_ue_court_ground.py,
blender/td_court_pieces.py. It borrows its helpers and the street's lights, vehicles and people from td_ue_edge.py (mission 1.2)
and the rescue site from td_ue_edge_site.py. What the mission does is in unreal/Setup/SPEC_M13_HalloranCourt.md.

Places in the block are given in its own upright frame (metres: x along the street from its west corner, y north from the
street into the hole, z up) and turned into the world by B(): the block leans 10 degrees north about its street edge. Where things
are in Ana's flat comes from export/home/TD_Home_Layout.json, key "mission".

Ana lies on her back on the laminate, along the west wall: her hips at B(0.62, 5.76), her head to the south on a pillow, her legs
under the wardrobe. Her ATDPerson is laid on its back (pitch 80, yaw -90): the capsule lies along her and a mesh made standing
(feet at its origin, 0.90 m to the hips) comes to lie on the floor.
"""
import json
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
KEEP = os.environ.get("TD_EDGE_NO_RUN")
os.environ["TD_EDGE_NO_RUN"] = "1"
import importlib  # noqa: E402

import td_ue_edge as E  # noqa: E402

importlib.reload(E)
if KEEP is None:
    del os.environ["TD_EDGE_NO_RUN"]
E.TAG, E.MARK, E.LEVEL = "[TD court]", "TD_Court", "/Game/TheDrop/Maps/L_M1_TheCourt"
TAG, MARK, LEVEL = E.TAG, E.MARK, E.LEVEL
log, asset, put, mesh, light, aim, props = E.log, E.asset, E.put, E.mesh, E.light, E.aim, E.props
eal, mel, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
ROOT = E.ROOT
SRC = os.path.join(ROOT, "export", "court")
COURT = "/Game/TheDrop/Environment/Court"
TEX, MATS, MESH = COURT + "/Textures", COURT + "/Materials", COURT + "/Meshes"
HC = "/Game/TheDrop/Materials/HC/"
HOME = "/Game/TheDrop/Props/Home/"
KIT = E.RESCUE
SND = "/Game/TheDrop/Audio/Court/"
LEAN = math.radians(10.0)
BLOCK_X = 70.0                  # metres: the block's west corner in the city (HC_Hanging_layout.json, hinge_blender_m)
STOREY, BOARDS = 3.0, 0.25      # floor k's boards are at 3 k + 0.25
LAMINATE = 0.012


def B(x, y, z):
    """The block's own frame (m) -> the world (cm)."""
    return (100.0 * (BLOCK_X + x), -100.0 * (y * math.cos(LEAN) + z * math.sin(LEAN)), 100.0 * (-y * math.sin(LEAN) + z * math.cos(LEAN)))


def BD(x, y, z):
    """A direction in the block's frame -> the world."""
    return unreal.Vector(x, -(y * math.cos(LEAN) + z * math.sin(LEAN)), -y * math.sin(LEAN) + z * math.cos(LEAN))


F2 = 2 * STOREY + BOARDS
ROOF = 6 * STOREY + BOARDS
FLOOR2 = F2 + LAMINATE
START = (2.1, 3.2, ROOF)                  # where Eli stands on the roof
STACKS = ((2.0, 1.25), (9.0, 1.25), (16.0, 1.25))
ANCHOR = (2.0, 2.0, ROOF + 0.42)          # the karabiner of the two slings round the first stack
PROPS_AT = (4.34, 7.128, FLOOR2)          # Ana's two steel props with the timber across them
FLAT_END = (4.31, 7.228, 8.514)           # the karabiner in the strop round that timber
ANA = (0.62, 5.76, FLOOR2)                # the floor under her hips
ANA_KIT = "/Game/TheDrop/Characters/Ana/Kit/"
ANA_HUMAN = "/Game/TheDrop/Characters/MetaHumans/Built/Ana/BP_Ana.BP_Ana_C"
WALLS = ((0.31, -1), (6.23, 1), (6.37, -1), (12.23, 1), (12.37, -1), (17.69, 1))     # the faces of the gables and the party walls, and which way each looks away
SPOT = {}
HOLE_FLOODS = [  # from across the hole into the open flats: place, what they light, candela, half cone, colour
    (None, (7500.0, -950.0, 900.0), 14000.0, 27.0, E.FLOOD),                          # on the tower behind the rope team's tripod: export/court/TD_Court_Lay.json
    ((10750.0, -2900.0), (8300.0, -950.0, 1000.0), 9000.0, 24.0, (255, 214, 160)),
]


# ------------------------------------------------------------------ assets
FELT_HLSL = r"""
// old mineral felt, photographed. Vc: r a lapped seam or dirt gathered along the parapet, g where the deck has sunk and water stands, b the strip
float wet = saturate(Wet);
float3 b = BC * lerp(0.80, 1.18, frac(Vc.b * 7.31)) * lerp(0.86, 1.10, Broad.r);
b *= lerp(1.0, 0.52, saturate(Vc.r));
float pud = saturate((Vc.g * 1.15 + (Broad.r - 0.5) * 0.45 - 0.28) * 5.0) * saturate(wet * 1.4 - 0.2);
b *= lerp(1.0, 0.60, wet * 0.9) * lerp(1.0, 0.72, pud);
float ro = lerp(Rough, Rough * 0.66, wet * 0.85);
OutRough = clamp(lerp(ro, 0.06, pud), 0.04, 1.0);
OutBase = b;
return normalize(lerp(float3(N.xy, max(N.z, 0.2)), float3(0.0, 0.0, 1.0), pud));
"""
ROPE_HLSL = r"""
// a braided sheath: two sets of strands across each other, a darker fleck now and then. U: u once round, v metres
float2 g = float2(U.x * 8.0 + U.y * 92.0, U.x * 8.0 - U.y * 92.0);
float2 f = abs(frac(g) - 0.5) * 2.0;
float h = 1.0 - min(f.x, f.y);
float fleck = step(0.84, frac(sin(floor(g.x) * 12.99 + 4.0) * 437.5));
float3 b = Vc.rgb * lerp(0.55, 1.05, h) * lerp(1.0, 0.45, fleck);
OutRough = lerp(0.88, 0.60, saturate(Wet));
return b * lerp(1.0, 0.58, saturate(Wet));
"""
THIN_HLSL = r"""
// a rope never gets thinner than about one pixel: across the hole it would break up into dots
float pix = length(Cam - WP) * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
return N * max(0.0, 0.62 * pix - R);
"""
DRIP_HLSL = r"""
// three drops, one after the other: each swells under the ceiling, falls and is gone at the floor (Fall, cm). LP: the mesh's own space
float P = 1.7 + 0.9 * frac(O.x * 0.0131 + O.y * 0.0217);
float t = frac(T / (3.0 * P) + Vc.r + O.x * 0.0037) * 3.0 * P;
float f = max(0.0, t - P * 0.93);
float d = 490.0 * f * f, v = 980.0 * f;
float s = d > Fall ? 0.0 : lerp(0.25, 1.0, smoothstep(0.0, 0.9, t / P));
return float3(LP.xy * (s - 1.0), LP.z * (s * (1.0 + v * 0.0160) - 1.0) - min(d, Fall));
"""

def instance(name, parent, tex=(), scalars=(), vectors=(), folder=MATS):
    p = folder + "/" + name
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in tex:
        mel.set_material_instance_texture_parameter_value(mi, k, v)
    for k, v in scalars:
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in vectors:
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return mi


def textures(F):
    n = 0
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".png"):
            continue
        name, png = fn[:-4], os.path.join(SRC, fn)
        if F.current(png, TEX + "/" + name):
            continue
        t = F.run_import(png, TEX, name)
        if name.endswith("_N"):
            F.put(t, "srgb", False)
            F.put(t, "compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            F.put(t, "flip_green_channel", True)
        else:
            F.put(t, "compression_settings", unreal.TextureCompressionSettings.TC_BC7)          # its alpha is a shape or a roughness
        eal.save_loaded_asset(t)
        n += 1
    log("%d textures of the court imported" % n)


def materials(F):
    ST = unreal.MaterialSamplerType
    T = lambda n: eal.load_asset(TEX + "/T_Court_" + n)
    grunge = eal.load_asset(HOME + "Textures/T_Home_Ph_Grunge_M")

    def done(m, *usage):
        for k in usage:
            F.put(m, k, True)
        mel.recompile_material(m)
        eal.save_loaded_asset(m)
        return m

    def tiled(m, size, x, y):
        return F.ex(m, unreal.MaterialExpressionTextureCoordinate, x, y, coordinate_index=0, u_tiling=1.0 / size, v_tiling=1.0 / size)
    # ---- the baked kit: dry in the flats, wet on the roof and where it hangs out over the hole
    worn = eal.load_asset(F.MAT_DIR + "/M_Fire_Worn")
    for name, wet in (("M_Fire_CourtKit", 0.0), ("M_Fire_CourtKit_Wet", 0.85)):
        instance(name, worn, [(p, F.tex("T_Fire_CourtKit_" + t)) for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N"))],
                 [("TreadAmt", 0.0), ("DetailAmt", 0.6), ("WetAmt", wet)], folder=F.MAT_DIR)
    # ---- the roof's felt
    m = F.fresh("M_Court_Felt", MATS)
    c = F.custom(m, FELT_HLSL, ("BC", "Rough", "N", "Broad", "Vc", "Wet"), (("OutBase", 3), ("OutRough", 1)), -300, 0, "TD roof felt")
    bc = F.sampler(m, "BC", T("Felt_BC"), ST.SAMPLERTYPE_COLOR, -900, -300, tiled(m, 2.2, -1200, -300))
    F.link(bc, c, "BC", "RGB")
    F.link(bc, c, "Rough", "A")
    F.link(F.sampler(m, "N", T("Felt_N"), ST.SAMPLERTYPE_NORMAL, -900, 0, tiled(m, 2.2, -1200, 0)), c, "N", "RGB")
    F.link(F.sampler(m, "Broad", grunge, ST.SAMPLERTYPE_MASKS, -900, 300, tiled(m, 3.7, -1200, 300)), c, "Broad", "RGB")
    F.link(F.ex(m, unreal.MaterialExpressionVertexColor, -900, 550), c, "Vc")
    F.link(F.wetness(m, -900, 700), c, "Wet")
    F.out(m, c, ("OutBase",), MP.MP_BASE_COLOR)
    F.out(m, c, ("OutRough",), MP.MP_ROUGHNESS)
    F.out(m, c, ("return", ""), MP.MP_NORMAL)
    done(m, "used_with_nanite", "used_with_instanced_static_meshes")
    # ---- ropes
    m = F.fresh("M_Court_Rope", MATS)
    c = F.custom(m, ROPE_HLSL, ("U", "Vc", "Wet"), (("OutRough", 1),), -300, 0, "TD rope")
    F.link(F.ex(m, unreal.MaterialExpressionTextureCoordinate, -700, 0), c, "U")
    F.link(F.ex(m, unreal.MaterialExpressionVertexColor, -700, 150), c, "Vc")
    F.link(F.wetness(m, -700, 300), c, "Wet")
    F.out(m, c, ("return", ""), MP.MP_BASE_COLOR)
    F.out(m, c, ("OutRough",), MP.MP_ROUGHNESS)
    c = F.custom(m, THIN_HLSL, ("Cam", "WP", "N", "R"), (), -300, 400, "TD rope, never thinner than a pixel")
    F.link(F.ex(m, unreal.MaterialExpressionCameraPositionWS, -700, 400), c, "Cam")
    F.link(F.ex(m, unreal.MaterialExpressionWorldPosition, -700, 500), c, "WP")
    F.link(F.ex(m, unreal.MaterialExpressionVertexNormalWS, -700, 600), c, "N")
    F.link(F.scalar(m, "Radius", 0.45, -700, 700), c, "R")
    F.out(m, c, ("return", ""), MP.MP_WORLD_POSITION_OFFSET)
    done(m)
    # ---- the dummy
    m = F.fresh("M_Court_Dummy", MATS)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant3Vector, -300, 0, constant=unreal.LinearColor(0.20, 0.20, 0.205, 1.0)), ("",), MP.MP_BASE_COLOR)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant, -300, 150, r=0.92), ("",), MP.MP_ROUGHNESS)
    done(m, "used_with_skeletal_mesh")
    # ---- decals: under Substrate one must be translucent before it becomes a decal
    for name, bent in (("M_Court_Decal", True), ("M_Court_DecalFlat", False)):
        if eal.does_asset_exist(MATS + "/" + name):
            m = F.fresh(name, MATS)
        else:
            m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
            m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        t = F.sampler(m, "BC", T("CrackWall_BC" if bent else "Damp_BC"), ST.SAMPLERTYPE_COLOR, -900, 0)
        k = F.ex(m, unreal.MaterialExpressionMultiply, -400, 0)
        F.link(t, k, "A", "RGB")
        F.link(F.ex(m, unreal.MaterialExpressionVectorParameter, -700, -250, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1)), k, "B")
        F.out(m, k, ("",), MP.MP_BASE_COLOR)
        k = F.ex(m, unreal.MaterialExpressionMultiply, -400, 200)
        F.link(t, k, "A", "A")
        F.link(F.scalar(m, "Amount", 1.0, -700, 250), k, "B")
        F.out(m, k, ("",), MP.MP_OPACITY)
        F.out(m, F.scalar(m, "Rough", 0.92, -400, 350), ("",), MP.MP_ROUGHNESS)
        if bent:
            F.out(m, F.sampler(m, "N", T("CrackWall_N"), ST.SAMPLERTYPE_NORMAL, -900, 400), ("RGB",), MP.MP_NORMAL)
        done(m)
        for s in ("CrackWall", "CrackCeil", "CrackStar") if bent else ("Damp", "Runs", "Hands"):
            instance("MI_Court_" + s, m, [("BC", T(s + "_BC"))] + ([("N", T(s + "_N"))] if bent else []))
    # ---- a drop that falls
    m = F.fresh("M_Court_Drip", MATS)
    c = F.custom(m, DRIP_HLSL, ("LP", "O", "Vc", "T", "Fall"), (), -300, 200, "TD a drop inside")
    F.link(F.ex(m, unreal.MaterialExpressionLocalPosition, -700, 100), c, "LP")
    F.link(F.ex(m, unreal.MaterialExpressionObjectPositionWS, -700, 200), c, "O")
    F.link(F.ex(m, unreal.MaterialExpressionVertexColor, -700, 300), c, "Vc")
    F.link(F.ex(m, unreal.MaterialExpressionTime, -700, 400), c, "T")
    F.link(F.scalar(m, "Fall", 276.0, -700, 500), c, "Fall")
    F.out(m, c, ("return", ""), MP.MP_WORLD_POSITION_OFFSET)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant3Vector, -300, -150, constant=unreal.LinearColor(0.02, 0.02, 0.02, 1.0)), ("",), MP.MP_BASE_COLOR)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant, -300, 0, r=0.05), ("",), MP.MP_ROUGHNESS)
    done(m)
    log("materials are in")


def pieces(F):
    """The pieces of blender/td_court_pieces.py: static ones by the old importer, the dummy as a skeletal mesh."""
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(F.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s 0" % F.CVAR)
    default = {"Finish": HOME + "Materials/MF_Boards", "Ceiling": HOME + "Materials/MC_White"}      # each place has its own (sagging())
    slots = lambda n: asset(MATS + "/" + n) or asset(HC + n) or (asset(default[n]) if n in default else asset(HOME + "Materials/" + n) if n.startswith("MH_") else None)
    for fn in sorted(os.listdir(SRC)):
        name, fbx = fn[:-4], os.path.join(SRC, fn)
        path = MESH + "/" + name
        if not fn.endswith(".fbx") or F.current(fbx, path):
            continue
        if name.startswith("SK_"):
            ui = unreal.FbxImportUI()
            for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", True), ("import_materials", False), ("import_textures", False),
                         ("import_animations", False), ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)):
                F.put(ui, k, v)
            sk = F.run_import(fbx, MESH, name, ui)
            mm = list(sk.get_editor_property("materials"))
            for s in mm:
                s.set_editor_property("material_interface", slots(str(s.get_editor_property("material_slot_name")).split(".")[0]))
            sk.set_editor_property("materials", mm)
            eal.save_loaded_asset(sk, False)
            if sk.get_editor_property("skeleton") is not None:
                eal.save_loaded_asset(sk.get_editor_property("skeleton"), False)
            b = sk.get_bounds().box_extent
            log("%s: skeletal, half its size %.0f x %.0f x %.0f cm" % (name, b.x, b.y, b.z))
            continue
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
        o = F.mesh_options()
        o.get_editor_property("static_mesh_import_data").set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        me = F.run_import(fbx, MESH, name, o)
        if me is None:
            unreal.log_error("%s FAILED: mesh %s" % (TAG, name))
            continue
        sm = list(me.get_editor_property("static_materials"))
        for s in sm:
            n = str(s.get_editor_property("material_slot_name")).split(".")[0]
            if slots(n) is None:
                unreal.log_warning("%s %s has no material for %s" % (TAG, name, n))
            s.set_editor_property("material_interface", slots(n))
        me.set_editor_property("static_materials", sm)
        if name in ("SM_Court_Felt", "SM_Court_Stack") or name.startswith("SM_Court_Sag"):
            ns = me.get_editor_property("nanite_settings")
            F.put(ns, "enabled", True)
            me.set_editor_property("nanite_settings", ns)
            body = me.get_editor_property("body_setup")
            if body is not None and name != "SM_Court_Felt":
                body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if name == "SM_Court_Drip":                                            # it falls out of its own box
            me.set_editor_property("negative_bounds_extension", unreal.Vector(2.0, 2.0, 300.0))
        eal.save_loaded_asset(me, False)
        b = me.get_bounding_box()
        d = b.max - b.min
        log("%s: %.0f x %.0f x %.0f cm" % (name, d.x, d.y, d.z))
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s %s" % (F.CVAR, prev))


def assets():
    F = E.SITE.fire()
    F.TAG = TAG
    F.DIRS["court"] = MESH
    F.textures(["CourtKit"])
    textures(F)
    materials(F)
    with open(os.path.join(F.SRC, "TD_Fire_court.json")) as f:
        F.meshes("court", json.load(f))
    pieces(F)
    log("assets are in")


# ------------------------------------------------------------------ helpers for the block's own frame
def turned(yaw):
    """A mesh that stands in the leaning block, its X turned by yaw degrees (seen from above, against the clock) from the street's direction."""
    a = math.radians(yaw)
    return unreal.MathLibrary.make_rot_from_xz(BD(math.cos(a), math.sin(a), 0.0), BD(0.0, 0.0, 1.0))


def inside(path, label, p, yaw=0.0, folder="Court/Flat", **k):
    """A piece in the block's frame, leaning with it. A bare name is one of the court's own pieces."""
    a = mesh(path if "/" in path else MESH + "/" + path, label, B(*p), 0.0, folder, **k)
    if a is None:
        unreal.log_warning("%s %s is not imported" % (TAG, path))
        return None
    a.set_actor_rotation(turned(yaw), False)
    return a


def wet(a):
    """The rain's side of the baked kit's material."""
    c, m = a.get_component_by_class(unreal.StaticMeshComponent), asset("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_CourtKit_Wet")
    i = c.get_material_index("M_Fire_CourtKit")
    if i >= 0 and m is not None:
        c.set_material(i, m)
    return a


def hang(name, label, p, yaw):
    """What hangs plumb from a torn ceiling and swings when the block creeps (ATDCourtCreep finds the tag)."""
    a = mesh(MESH + "/" + name, label, B(*p), yaw, "Court/Hanging", tags=("TD_HangsFree",), collide=False)
    if a is not None:
        a.get_component_by_class(unreal.StaticMeshComponent).set_mobility(unreal.ComponentMobility.MOVABLE)
        wet(a)
    return a


DECALS = [0]


def decal(name, p, into, foot, w, h, deep=3.0, sort=2):
    """A decal on a face of the block: p its middle, into the face, foot where the picture's foot points (all in the block's frame), w x h metres. It
    reaches deep cm to either side of the face, so pipes and cupboards before the wall stay clean."""
    m = asset(MATS + "/MI_Court_" + name)
    if m is None:
        return None
    DECALS[0] += 1
    a = put(unreal.DecalActor, "Decal_%s_%02d" % (name, DECALS[0]), B(*p), folder="Court/Decals")
    a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xy(BD(*into), BD(*foot)), False)
    c = a.get_editor_property("decal")
    c.set_editor_property("decal_material", m)
    c.set_editor_property("decal_size", unreal.Vector(deep, 50.0 * h, 50.0 * w))
    c.set_editor_property("sort_order", sort)
    return a


def wall_decal(name, x, away, y, z, w, h, deep=2.5, **k):
    """On a face that looks along x: away +1 if the wall lies to the east of its face."""
    return decal(name, (x, y, z), (away, 0, 0), (0, 0, -1), w, h, deep=deep, **k)


def floor_decal(name, x, y, k_, w, h, yaw=0.0, **k):
    a = math.radians(yaw)
    return decal(name, (x, y, STOREY * k_ + BOARDS + LAMINATE), (0, 0, -1), (math.sin(a), -math.cos(a), 0), w, h, **k)


def ceil_decal(name, x, y, k_, w, h, yaw=0.0, **k):
    a = math.radians(yaw)
    return decal(name, (x, y, STOREY * (k_ + 1) - 0.005), (0, 0, 1), (-math.sin(a), math.cos(a), 0), w, h, **k)


class Rim:
    """The heights along the hole's west rim (td_ue_court_ground.py), with the same manners as td_ue_edge_site.Ground."""
    def __init__(self, data):
        self.g = data

    def z(self, x, y):
        g = self.g
        i, j = int(round((x - g["x0"]) / g["step"])), int(round((y - g["y0"]) / g["step"]))
        v = g["z"][j * g["nx"] + i] if 0 <= i < g["nx"] and 0 <= j < g["ny"] else None
        return -30.0 if v is None else v

    def tilt(self, *a):
        return E.SITE.Ground.tilt(self, *a)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def edge_y(data, k, x):
    """How far north floor k's slab reaches at x (metres), holes bridged by their neighbours."""
    e = data["edge"][str(k)]
    i = max(0, min(len(e) - 1, int(round(x / 0.1))))
    near = [q for q in e[max(0, i - 3):i + 4] if q is not None and q > 6.9]
    return sum(near) / len(near) if near else 7.9


# ------------------------------------------------------------------ the rope team across the hole
def lights(mats, lay):
    E.night(mats["sodium"])
    E.floods(mats["face"], mats["steel"])
    G = Rim(read("export", "home", "TD_Court_Ground.json"))
    for i, (at, to, cd, cone, col) in enumerate(HOLE_FLOODS):
        x, y = at or lay["tower"]["at"][:2]
        z = lay["tower"]["at"][2] if at is None else E.ground(x, y, -20.0)
        yaw = math.degrees(math.atan2(to[1] - y, to[0] - x)) if at else lay["tower"]["yaw"]
        t = mesh(KIT + "SM_Rescue_LightTower", "HoleFlood_%d" % (i + 1), (x, y, z), yaw, "Court/Rim")
        E.lens_on(t, "Scene")
        a = math.radians(yaw)
        p = (x + 104.0 * math.cos(a), y + 104.0 * math.sin(a), z + 718.0)
        light(unreal.SpotLight, "HoleFlood_%d_Light" % (i + 1), p, aim(p, to), cd, col, 9000.0, "Court/Rim", outer=cone, size=26.0, haze=1.0)
    return G


def rim(lay, G):
    """The rope team where the ground still holds, straight across from Ana's kitchen: the tripod with its stays, the light tower behind it, their kit."""
    F = "Court/Rim"
    R = lay["tripod"]
    a = mesh(KIT + "SM_Rescue_Tripod", "Rim_Tripod", R["at"], 0.0, F)
    y = math.radians(R["yaw"])
    a.set_actor_rotation(unreal.MathLibrary.make_rot_from_zx(unreal.Vector(*R["up"]), unreal.Vector(math.cos(y), math.sin(y), 0.0)), False)
    mesh(MESH + "/SM_Court_RimRopes", "Rim_Ropes", R["at"], 0.0, F, collide=False)
    rx, ry = R["at"][:2]

    def lie(name, label, x, y, yaw, size=None, **k):
        z, p, r = G.tilt(x, y, yaw, *size) if size else (G.z(x, y), 0.0, 0.0)
        o = mesh(KIT + name, label, (x, y, z), yaw, F, **k)
        if o is not None and size:
            o.set_actor_rotation(unreal.Rotator(roll=r, pitch=p, yaw=yaw), False)
        return o
    lie("SM_Rescue_KitSheet", "Rim_KitSheet", 5310.0, -2290.0, 74.0, (260, 187), collide=False)
    for i, (n, x, y, w) in enumerate((("Red", 5400, -2196, 30), ("Yellow", 5436, -2176, 200), ("Blue", 5236, -2412, 115))):
        lie("SM_Rescue_RopeBag_" + n, "Rim_RopeBag_%d" % (i + 1), x, y, w)
    lie("SM_Rescue_TraumaBag", "Rim_TraumaBag", 5372.0, -2660.0, 24.0, (60, 36))
    lie("SM_Rescue_Stretcher_Ground", "Rim_Stretcher", 5120.0, -2360.0, 12.0, (215, 64))
    lie("SM_Rescue_Helmets", "Rim_Helmets", 5200.0, -2230.0, 160.0, (60, 60))
    lie("SM_Rescue_Generator", "Rim_Generator", 5010.0, -2560.0, 205.0, (90, 75))
    lie("SM_Rescue_CribStack", "Rim_Cribs", 5060.0, -2210.0, 21.0, (54, 54))
    for i, (x, y, w) in enumerate(((5600, -2680, 10), (5470, -2760, 40), (5660, -2300, 75), (5570, -2130, 22))):
        lie("SM_Rescue_Cone", "Rim_Cone_%d" % (i + 1), x, y, w, (30, 30))
    # a tripod flood lights the ground they work on
    x, y = 5330.0, -2070.0
    z, to = G.z(x, y), (rx - 60.0, ry - 40.0, -20.0)
    r = aim((x, y, z + 237.0), to)
    s = mesh(KIT + "SM_Rescue_Floodlight", "Rim_Flood", (x, y, z), r[2], F)
    E.lens_on(s, "Scene")
    b = math.radians(r[2])
    light(unreal.SpotLight, "Rim_Flood_Light", (x + 16.0 * math.cos(b), y + 16.0 * math.sin(b), z + 237.0), r, 2600.0, E.FLOOD, 2600.0, F, outer=44.0, size=16.0, haze=1.0)


def people(G):
    """Ruiz and Moss at the tripod, in the clothes td_ue_edge.py gives them."""
    was = E.GROUND, E.PEOPLE
    E.GROUND = G
    E.PEOPLE = [("Captain", "Ruiz", (5592.0, -2326.0, 0.0), 39.0, "Watch Manager Ruiz", ""), ("Moss", "Moss", (5480.0, -2590.0, 0.0), 41.0, "Moss", "")]
    try:
        return E.people()
    finally:
        E.GROUND, E.PEOPLE = was


# ------------------------------------------------------------------ the roof
def roof(data):
    F = "Court/Roof"
    x, y, z = B(*START)
    put(unreal.PlayerStart, "PlayerStart_Court", (x, y, z + 100.0), (0.0, 0.0, -90.0), "Court/Gameplay")
    inside("SM_Court_Felt", "Roof_Felt", (0.0, 0.0, 0.0), 0.0, F, collide=False)
    for i, (sx, sy) in enumerate(STACKS):
        inside("SM_Court_Stack", "Roof_Stack_%d" % (i + 1), (sx, sy, ROOF), 0.0, F)
        a = inside("SM_Court_Pots", "Roof_Pots_%d" % (i + 1), (sx, sy, ROOF + 1.385), 180.0 * (i == 1), F, collide=False)
        if a is not None:
            wet(a)
    # the anchor: two slings round the first stack, their karabiner where the rope starts
    a = inside("SM_Court_Sling", "Court_RoofAnchor", ANCHOR, 180.0, "Court/Gameplay", tags=("TD_Anchor",), collide=False)
    if a is None:
        put(unreal.TargetPoint, "Court_RoofAnchor", B(*ANCHOR), folder="Court/Gameplay", tags=("TD_Anchor",))
    for n, p, w, c in (("Aerials", (2.35, 0.904, ROOF), 0.0, False), ("Vent", (5.6, 2.4, ROOF), 20.0, True), ("Vent", (10.4, 2.2, ROOF), 200.0, True), ("Vent", (14.9, 3.0, ROOF), 95.0, True),
                       ("Hatch", (8.2, 3.4, ROOF), 8.0, True), ("Bucket", (7.3, 4.3, ROOF), 40.0, False)):
        a = inside("SM_Court_" + n, "Roof_%s_%.0f" % (n, p[0]), p, w, F, collide=c)
        if a is not None:
            wet(a)
    # the light the platform's crew left him: it shows the way from the stack to the edge
    x, y, to = 0.95, 4.30, (2.25, 7.20, ROOF + 0.10)
    a = math.atan2(to[1] - y, to[0] - x)
    t = inside(KIT + "SM_Rescue_Floodlight", "Roof_Flood", (x, y, ROOF + 0.012), math.degrees(a), F)
    E.lens_on(t, "Scene")
    p = B(x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), ROOF + 2.37)
    light(unreal.SpotLight, "Roof_Flood_Light", p, aim(p, B(*to)), 1000.0, E.FLOOD, 1700.0, F, outer=56.0, inner=20.0, size=16.0, haze=1.0)
    # his own kit by the stack, and the roller where the rope goes over
    inside(KIT + "SM_Rescue_RopeBag_Red", "Roof_RopeBag", (3.02, 1.72, ROOF + 0.01), 35.0, F)
    inside(KIT + "SM_Rescue_ThrowBag", "Roof_LooseLine", (3.15, 2.75, ROOF + 0.015), 60.0, F, collide=False)
    e = edge_y(data, 6, ANCHOR[0])
    inside(KIT + "SM_Rescue_EdgeRoller", "Roof_EdgeRoller", (ANCHOR[0], e - 0.02, ROOF + 0.02), 90.0, F, collide=False)


# pieces of floor that hang on their bars where the kit's broken edge A leaves a bay (floor k, third i of the block: (i + 2 k) % 3 == 0): what covers
# them and what paint the ceiling below had. The one over Ana's small room is left out, the stretcher's line runs close by there.
SAGS = (("Boards_A", 4, 1, "MF_Boards", "MC_Nicotine"), ("Soft", 1, 1, "MF_LinoCheck", "MC_Nicotine"), ("Tiles", 3, 3, "MF_Parquet", "MC_White"),
        ("Soft", 4, 4, "MF_Axminster", "MC_Chip"), ("Boards_B", 1, 4, "MF_Boards", "MC_White"))


def sagging():
    for n, k, i, top, under in SAGS:
        a = inside("SM_Court_Sag_" + n, "Sag_%d%s" % (k, "AABBCC"[i]), (0.3 + 3.0 * i, 6.3, STOREY * k), 0.0, "Court/Sagging")
        if a is None:
            continue
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        for slot, m in (("Finish", top), ("Ceiling", under)):
            j, m = c.get_material_index(slot), asset(HOME + "Materials/" + m)
            if j >= 0 and m is not None:
                c.set_material(j, m)


def way_down(data):
    """What hangs, drips and cracks along the torn floors, past which he comes down."""
    sagging()
    for i, (n, x, k, yaw) in enumerate((
            ("Flex_A", 3.35, 5, 20), ("Laths", 4.65, 5, 4), ("Flex_C", 0.85, 5, 130), ("Conduit", 1.05, 4, 40), ("Flex_B", 5.25, 4, 12), ("Laths", 3.55, 3, -6), ("Pendant", 4.85, 3, 70), ("Flex_C", 0.75, 3, 80),
            ("Flex_C", 5.72, 2, 15), ("Flex_A", 0.72, 1, 0), ("Laths", 4.05, 1, 5), ("Conduit", 5.55, 0, 220),
            ("Flex_B", 7.7, 5, 0), ("Laths", 9.4, 5, 3), ("Flex_A", 11.1, 4, 60), ("Pendant", 8.6, 4, 15), ("Conduit", 7.2, 3, 170), ("Flex_C", 10.6, 2, 30), ("Laths", 8.2, 2, -4), ("Flex_B", 11.3, 1, 10),
            ("Laths", 13.6, 5, 2), ("Flex_A", 15.8, 4, 10), ("Conduit", 13.1, 3, 25), ("Flex_B", 16.4, 3, -8), ("Pendant", 14.7, 2, 0), ("Flex_C", 16.9, 1, 45))):
        hang("SM_Court_" + n, "Hangs_%02d_%s" % (i + 1, n), (x, edge_y(data, k + 1, x) - 0.16, STOREY * (k + 1) + 0.01), yaw)
    hang("SM_Court_Aerial", "Hangs_AerialLead", (2.95, edge_y(data, 6, 2.95) + 0.05, ROOF + 0.02), 0)
    # water has come through every ceiling, and every flat is tearing where the floor is gone; Ana's own flat is done by hand below
    rg = random.Random(1303)
    for k in range(6):
        for bay, (x0, x1) in enumerate(((0.31, 6.23), (6.37, 12.23), (12.37, 17.69))):
            if (k, bay) == (2, 0):
                continue
            e = edge_y(data, k + 1, (x0 + x1) / 2)
            ceil_decal("CrackCeil", rg.uniform(x0 + 1.9, x1 - 1.9), e - rg.uniform(0.75, 1.15), k, 3.2, 0.8, rg.choice((0, 180)) + rg.uniform(-9, 9))
            ceil_decal("Damp", rg.uniform(x0 + 0.9, x1 - 0.9), e - rg.uniform(1.3, 2.4), k, rg.uniform(1.2, 1.9), rg.uniform(1.1, 1.7), rg.uniform(0, 360), sort=1)
            floor_decal("CrackCeil", rg.uniform(x0 + 1.7, x1 - 1.7), edge_y(data, k, (x0 + x1) / 2) - rg.uniform(0.7, 1.2), k, 3.2, 0.7, rg.choice((0, 180)) + rg.uniform(-10, 10))      # the floors sag and split
            for x, away in ((x0, -1), (x1, 1)):
                if rg.random() < 0.62:
                    wall_decal("CrackWall", x, away, edge_y(data, k, x) - rg.uniform(0.85, 1.3), STOREY * k + 1.62, 1.2, 2.4)
                if rg.random() < 0.72:
                    wall_decal("Runs", x, away, edge_y(data, k + 1, x) - rg.uniform(0.45, 0.9), STOREY * (k + 1) - 0.86, 0.85, 1.7, sort=1)


# ------------------------------------------------------------------ Ana's flat
def spot(cls, label, sid, verb, name, p, hold, half=(35.0, 35.0, 35.0), **kw):
    """p in the block's frame. The middle of a spot must be in the open: the player's eye looks for it."""
    s = put(cls, "Spot_" + label, B(*p), folder="Court/Gameplay")
    props(s, spot_id=sid, verb=verb, spot_name=name, hold_seconds=hold, box_half=unreal.Vector(*half), **kw)
    return s


def flat(data):
    out = {}
    m2 = data["mission"]
    cls = getattr(unreal, "TDPerson", None)
    if cls is not None:
        at = B(ANA[0], ANA[1], ANA[2] + 0.11)
        a = put(cls, "Ana", at, folder="Court/People")
        a.set_actor_location_and_rotation(unreal.Vector(*at), unreal.Rotator(roll=0.0, pitch=80.0, yaw=-90.0), False, False)
        who = dict(person_name="Ana Kowalczyk", talk_first="M13_Ana_01", faces_player=False)
        kit, human = asset(ANA_KIT + "SKM_Ana_Kit"), unreal.load_object(None, ANA_HUMAN)
        if kit is not None and human is not None:
            props(a, human=human, kit=kit, idle=asset(ANA_KIT + "AS_TD_Ana_Idle"), helmet=None, hidden_under_helmet=[], mesh=None, **who)
        else:                                                                  # a grey figure in her place until the MetaHuman is there
            props(a, mesh=asset(MESH + "/SK_Court_AnaDummy"), **who)
        log("Ana is %s" % ("the MetaHuman in her own clothes" if kit is not None and human is not None else "the grey dummy"))
        out["ana"] = a
    ms = getattr(unreal, "TDMissionSpot", None)
    if ms is not None:
        out["gas_cock"] = spot(ms, "GasCock", "GasCock", "Shut", "Gas cock", (3.81, 4.40, 7.562), 1.2, (22.0, 20.0, 22.0))
        out["fuse_board"] = spot(ms, "FuseBoard", "FuseBoard", "Switch off", "Fuse board", (4.22, 4.02, 7.90), 0.8, (26.0, 18.0, 28.0), hide_tag="TD_FuseOn", reveal_tag="TD_FuseOff")
        out["block"] = spot(ms, "Block", "Block", "Set", "Wooden block", (1.12, 5.80, FLOOR2 + 0.20), 2.0, (38.0, 32.0, 28.0), reveal_tag="TD_AnaBlock")
        out["wardrobe"] = spot(ms, "Wardrobe", "Wardrobe", "Lift", "Wardrobe", (1.36, 5.86, FLOOR2 + 0.44), 4.0, (55.0, 24.0, 36.0))
        out["pull_clear"] = spot(ms, "PullClear", "PullClear", "Pull clear", "Ana", (1.06, 5.20, FLOOR2 + 0.36), 2.5, (72.0, 62.0, 36.0))
        out["throw_line"] = spot(ms, "ThrowLine", "ThrowLine", "Pull in", "Line from the rope team", (5.02, 7.66, FLOOR2 + 0.24), 2.0, (50.0, 45.0, 28.0), hide_tag="TD_ThrowLine")
        out["strap_in"] = spot(ms, "StrapIn", "StrapIn", "Strap in", "Ana", (4.31, 7.55, FLOOR2 + 0.95), 4.0, (105.0, 60.0, 60.0))
        out["ride_out"] = spot(ms, "RideOut", "RideOut", "Clip on", "The line", (4.31, 7.40, FLOOR2 + 1.85), 1.0, (75.0, 55.0, 60.0))
    for n in ("On", "Off"):                                                    # the main switch's red lever: up until he has switched off, then down
        inside("SM_Court_Fuse" + n, "Flat_Fuse" + n, (4.22, 4.136, 7.81), 0.0, tags=("TD_Fuse" + n,), collide=False)
    # the block of timber appears where he sets it; the line they threw goes when he has pulled it in
    b = m2["block"]["at"]
    x, y = b[0] / 100.0 - BLOCK_X, -(b[1] / 100.0) * math.cos(LEAN) - (b[2] / 100.0) * math.sin(LEAN)
    inside(KIT + "SM_Rescue_Crib", "Ana_Block", (x, y + 0.10, FLOOR2), 88.0, tags=("TD_AnaBlock",))
    inside(KIT + "SM_Rescue_ThrowBag", "Flat_ThrowBag", (4.98, 7.60, FLOOR2 + 0.005), 118.0, tags=("TD_ThrowLine",), collide=False)
    mesh(MESH + "/SM_Court_ThrowLine", "Flat_ThrowLine", read("export", "court", "TD_Court_Lay.json")["throw"], 0.0, "Court/Flat", tags=("TD_ThrowLine",), collide=False)
    an = getattr(unreal, "TDAnchorSpot", None)
    if an is not None:
        names = {"column": ("Concrete column", 21.8), "upstand": ("Concrete upstand", 0.0), "radiator": ("Radiator", 0.0), "sink_unit": ("Kitchen unit", 0.0)}
        for d in m2["anchors"]:
            name, radius = names[d["name"]]
            at = B(2.75, 7.42, FLOOR2 + 0.90) if d["name"] == "upstand" else d["at"]          # round the bars that stand out of its top
            a = put(an, "Anchor_" + d["name"], at, folder="Court/Gameplay")
            a.set_actor_rotation(turned(0.0), False)
            props(a, spot_name=name, group=d["name"], good=d["good"], verdict=d["verdict"], wrap_radius_cm=radius, box_half=unreal.Vector(30.0, 30.0, 34.0))
    return out


def her_things():
    """What she put there: she is a structural engineer who slept beside a crack gauge, and propped her own kitchen ceiling."""
    F = "Court/Flat"
    inside("SM_Court_PropFrame", "Ana_Props", PROPS_AT, 0.0, F, scale=(1.0, 1.0, 0.992))
    inside("SM_Court_PropLoose", "Ana_PropFallen", (3.02, 6.75, FLOOR2), 94.0, F, collide=False)
    inside("SM_Court_HeatPipes", "Ana_HeatingPipes", (0.312, 5.84, FLOOR2), 90.0, F, collide=False)
    inside("SM_Court_Spoon", "Ana_Spoon", (0.42, 5.92, FLOOR2), 70.0, F, collide=False)
    inside(HOME + "Meshes/SM_Home_Cushion_A_Teal", "Ana_Cushion", (0.60, 5.00, FLOOR2 - 0.02), 11.0, F, collide=False)      # off the sofa
    inside("SM_Court_Phone", "Ana_Phone", (1.02, 5.66, FLOOR2), 25.0, F, collide=False)
    inside("SM_Court_Notes", "Ana_Notes", (1.17, 5.31, FLOOR2), 38.0, F, collide=False)
    t = inside("SM_Court_Torch", "Ana_Torch", (1.10, 4.76, FLOOR2), 124.0, F, collide=False)
    E.lens_on(t, "Work")
    a = math.radians(124.0)                                                    # it lies pointing at the wall over her: the only light she has
    p, to = B(1.10 + 0.15 * math.cos(a), 4.76 + 0.15 * math.sin(a), FLOOR2 + 0.035), B(1.10 + 1.2 * math.cos(a), 4.76 + 1.2 * math.sin(a), FLOOR2 + 0.24)
    light(unreal.SpotLight, "Ana_Torch_Light", p, aim(p, to), 42.0, (255, 214, 158), 520.0, "Court/Lights", outer=30.0, inner=9.0, size=1.6, haze=0.6)
    # the crack she was measuring, and what has torn since
    wall_decal("CrackWall", 0.31, -1, 5.30, FLOOR2 + 1.44, 1.2, 2.4)
    wall_decal("CrackWall", 2.81, -1, 6.98, FLOOR2 + 1.44, 1.2, 2.4)
    wall_decal("CrackStar", 6.23, 1, 6.62, FLOOR2 + 1.95, 0.8, 0.8)
    decal("CrackStar", (3.02, 4.26, FLOOR2 + 2.24), (0, -1, 0), (0, 0, -1), 0.9, 0.9, deep=2.0)
    ceil_decal("CrackCeil", 4.40, 7.30, 2, 3.2, 0.8, 4.0)
    ceil_decal("CrackCeil", 4.55, 5.55, 2, 2.8, 0.7, 171.0)
    ceil_decal("CrackCeil", 2.6, 2.2, 2, 3.2, 0.8, 84.0)
    floor_decal("CrackCeil", 4.55, 7.62, 2, 3.2, 0.7, 176.0)
    ceil_decal("Damp", 5.35, 6.55, 2, 1.7, 1.5, 40.0, sort=1)
    ceil_decal("Damp", 1.15, 4.95, 2, 1.4, 1.2, 200.0, sort=1)
    ceil_decal("Damp", 1.6, 1.3, 2, 1.8, 1.6, 110.0, sort=1)
    wall_decal("Runs", 0.31, -1, 6.9, 8.14, 0.85, 1.7, sort=1)
    wall_decal("Runs", 6.23, 1, 6.05, 8.14, 0.8, 1.6, sort=1)
    decal("Runs", (1.35, 4.26, 8.14), (0, -1, 0), (0, 0, -1), 0.8, 1.6, sort=1)
    # three places drip; a drop falls plumb, so in a leaning flat it lands 0.48 m further north than it leaves the ceiling
    for i, (x, y) in enumerate(((5.08, 6.62), (1.72, 4.72), (3.60, 2.05))):
        decal("Damp", (x + 0.05, y + 0.52, FLOOR2), (0, 0, -1), (0, 1, 0), 1.2, 1.0, deep=3.0, sort=1)
        a = mesh(MESH + "/SM_Court_Drip", "Flat_Drip_%d" % (i + 1), B(x, y, 9.0 - 0.012), 0.0, "Court/Weather", collide=False)
    # hands and a sleeve have slid over the dust on the wardrobe's back. The box reaches higher than the board lies, because it is lifted later
    decal("Hands", (1.32, 6.36, 6.815 + 0.06), (0, 0, -1), (0, -1, 0), 1.86, 0.78, deep=14.0, sort=3)


def dummy():
    """The dress form in the dressmaker's flat (3B) that looks like somebody standing there: the mission asks for a thing tagged TD_Dummy at its chest."""
    a = mesh("/Engine/BasicShapes/Cube", "Dummy_Chest", B(11.05, 7.39, 10.50), 0.0, "Court/Gameplay", tags=("TD_Dummy",), scale=0.02, mats={0: asset("/Game/TheDrop/Materials/M_TD_Invisible")}, collide=False)
    a.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("cast_shadow", False)


def gas_and_wire(m2):
    out = {}
    lean = unreal.Rotator(roll=-10.0, pitch=0.0, yaw=0.0)
    z = getattr(unreal, "TDFlammableZone", None)
    if z is not None:
        for key, p, half, kw in (("Kitchen", (4.5, 5.9), (175.0, 175.0, 135.0), {}), ("SmallRoom", (1.5, 5.9), (125.0, 175.0, 135.0), dict(room_share=0.6, follow_zone="Kitchen")),
                                 ("FrontRoom", (3.2, 2.2), (300.0, 195.0, 135.0), dict(room_share=0.1, follow_zone="Kitchen"))):
            a = put(z, "Gas_" + key, B(p[0], p[1], F2 + 1.35), folder="Court/Gameplay")
            a.set_actor_rotation(lean, False)
            props(a, zone_id=key, box_half=unreal.Vector(*half), **kw)
            out.setdefault("kitchen", a)
    w = getattr(unreal, "TDLiveWire", None)
    if w is not None:
        a = put(w, "LiveWire", m2["cables"]["at"], folder="Court/Gameplay")
        props(a, zone_id="Kitchen", safe_dir=unreal.Vector(0.0, 1.0, 0.0))
        out["wire"] = a
    hiss = asset(SND + "S_TD_Gas_Hiss")
    if hiss is not None:
        h = put(unreal.AmbientSound, "GasHiss", m2["gas_break"]["at"], folder="Court/Sound", tags=("TD_GasHiss",))
        c = h.get_component_by_class(unreal.AudioComponent)
        c.set_editor_property("sound", hiss)
        c.set_editor_property("override_attenuation", True)
        att = c.get_editor_property("attenuation_overrides")
        att.set_editor_property("falloff_distance", 900.0)
        c.set_editor_property("attenuation_overrides", att)
        c.set_editor_property("volume_multiplier", 0.5)
    return out


def mission(data, lay, folk, bits):
    got = {}
    for cls, label, loc in (("TDNightLevel", "TD_Night", (6600.0, 0.0, 300.0)), ("TDEmergencyLights", "TD_Beacons", (6700.0, 0.0, 300.0)),
                            ("TDRopeTestHarness", "TD_Rope", (6800.0, 0.0, 300.0)), ("TDCourtCreep", "TD_Creep", B(9.0, 5.0, 9.0)), ("TDMissionCourt", "TD_Mission_1_3", (6900.0, 0.0, 300.0))):
        c = getattr(unreal, cls, None)
        if c is not None:
            got[cls] = put(c, label, loc, folder="Court/Gameplay")
    if "TDRopeTestHarness" in got:
        got["TDRopeTestHarness"].set_editor_property("show_readout", False)
    if "TDNightLevel" in got:                                                  # the council's fence and its danger notices are of the next day, here as in mission 1.2
        had = [str(n) for n in got["TDNightLevel"].get_editor_property("hide_meshes")]
        props(got["TDNightLevel"], hide_meshes=[unreal.Name(n) for n in had + [k for k in E.NOT_YET if k not in had]])
    line = None
    c = getattr(unreal, "TDStretcherLine", None)
    if c is not None:
        end = B(*FLAT_END)
        line = put(c, "StretcherLine", end, folder="Court/Gameplay")
        props(line, flat_end=unreal.Vector(*end), rim_end=unreal.Vector(*lay["head"]), sag_cm=25.0, rubs=[0.11, 0.17],
              empty=asset(KIT + "SM_Rescue_Stretcher"), loaded=asset(KIT + "SM_Rescue_Stretcher_Loaded"))
    c = getattr(unreal, "TDCallPoint", None)
    if c is not None:
        k = put(c, "Call_Ana", B(0.42, 5.88, FLOOR2 + 0.35), folder="Court/Gameplay")
        props(k, call_id="Ana", hear_metres=22.0, answer=asset(SND + "S_TD_Knock_Pipe"), enabled=True)
    m = got.get("TDMissionCourt")
    if m is not None:
        # its middle is free floor and 97 cm over it: the mission sends him there when he has to be somewhere safe in the flat
        box = unreal.Box(min=unreal.Vector(7030.0, -917.0, 498.0), max=unreal.Vector(7640.0, -335.0, 748.0))
        torn = [data["torn_edge"]["%dA" % k] for k in range(6)]
        props(m, ana=folk.get("ana"), kitchen=bits.get("kitchen"), wire=bits.get("wire"), line=line, creep=got.get("TDCourtCreep"), floor_z=[t[2] for t in torn], floor_edge_y=[t[1] for t in torn], flat=box,
              **{k: folk.get(k) for k in ("gas_cock", "fuse_board", "block", "wardrobe", "pull_clear", "throw_line", "strap_in", "ride_out")})
    log("mission actors: %s" % ", ".join(sorted(got)))


def level():
    world = E.open_level()
    m = read("export", "home", "TD_Home_Layout.json")["mission"]
    ground, lay = read("export", "home", "TD_Court_Ground.json"), read("export", "court", "TD_Court_Lay.json")
    data = dict(edge=ground["edge"], torn_edge=m["torn_edge"], mission=m["2A"])
    mats = {"sodium": E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0), "face": E.glow_material("M_Edge_Flood", E.FLOOD, 90.0),
            "amber": E.glow_material("M_Edge_Amber", E.AMBER, 20.0), "red": E.glow_material("M_Edge_StandInRed", (120, 12, 10), 0.0),
            "steel": E.glow_material("M_Edge_Steel", (150, 152, 150), 0.0)}
    G = lights(mats, lay)
    E.vehicles(mats)
    E.SITE.dress(vars(E))                                                      # the site of mission 1.2, an hour later
    gone = [a for a in E.eas.get_all_level_actors() if E.mine(a) and a.get_actor_label() in ("AnchorKit",)]
    E.eas.destroy_actors(gone)                                                 # the anchor kit has been used up
    rim(lay, G)
    people(G)
    roof(data)
    way_down(data)
    folk = flat(data)
    her_things()
    dummy()
    mission(data, lay, folk, gas_and_wire(data["mission"]))
    # the wardrobe is an actor of the city's level: the mission finds it by its tag, TD_AnaWardrobe
    n = len([a for a in E.eas.get_all_level_actors() if E.mine(a) and MARK in [str(t) for t in a.tags]])
    log("%d actors, %d of them decals; saved %s; world %s" % (n, DECALS[0], E.les.save_current_level(), world.get_name()))


def main():
    steps = os.environ.get("TD_COURT", "assets,level").split(",")
    if "assets" in steps:
        assets()
    if "level" in steps:
        level()


if not os.environ.get("TD_COURT_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
