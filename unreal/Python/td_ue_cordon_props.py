"""THE DROP - the things of mission 1.8, "Cordon": the old bolt with its tag and the mud over it, Eli's own anchor, the spanner, the board with the names, Mr Okafor's stall, the
hoarding and its gate, the flowers at the fence, the hard hat.

  q.ue("unreal/Python/td_ue_cordon_props.py", tag="[TD cordon]", who="cordon", timeout=900)                 imports what is newer than its asset
  TD_CORDON=SM_Cordon_Board,Board does only the meshes and the texture sets named; TD_CORDON=all does everything again.

Models and textures come out of blender/cordon (Linux side) into export/cordon. Another script can say `import td_ue_cordon_props as C; C.assets()`.
"""
import os
import sys
import time
import traceback

import unreal

TAG = "[TD cordon]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "cordon")
DEST = "/Game/TheDrop/Props/Cordon"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_CORDON", "").split(",") if s]

# texture set: (kind of material, how much rain it takes)
SETS = {"Bolt": ("Baked", 0.0), "BoltB": ("Baked", 0.0), "Mud": ("Baked", 0.0), "Own": ("Baked", 0.0), "Spanner": ("Baked", 0.0), "Board": ("Baked", 0.6), "Stall": ("Baked", 0.4), "Cloth": ("Baked", 0.4),
        "Hoarding": ("Baked", 1.0), "Flowers": ("Leaf", 0.7), "Film": ("Film", 0.0), "Hat": ("Baked", 0.5)}
# mesh: (collision: none, box or shape; the shape is the mesh itself)
MESHES = {"SM_Cordon_Bolt_Tag": "none", "SM_Cordon_Bolt_B": "none", "SM_Cordon_Bolt_C": "none", "SM_Cordon_Mud_A": "none", "SM_Cordon_Mud_B": "none", "SM_Cordon_Mud_C": "none",
          "SM_Cordon_Own_Stud": "none", "SM_Cordon_Own_Hanger": "none", "SM_Cordon_Own_Kara": "none", "SM_Cordon_Spanner": "none", "SM_Cordon_Board": "shape", "SM_Cordon_Stall": "shape",
          "SM_Cordon_Hoarding_A": "shape", "SM_Cordon_Hoarding_B": "shape", "SM_Cordon_Gate_L": "shape", "SM_Cordon_Gate_R": "shape", "SM_Cordon_Flowers_A": "none",
          "SM_Cordon_Flowers_B": "none", "SM_Cordon_Flowers_C": "none", "SM_Cordon_Fence": "shape", "SM_Cordon_HardHat": "none"}
SHARP = ("Bolt", "Own")                                                      # seen from ten centimetres, and by scene captures: these textures are always there in full
FINE = ("Bolt", "Mud", "Own", "Spanner", "HardHat")                          # small things seen from close by: their points are kept to a hundredth of a millimetre

# Points for the camera, in the mesh's own frame (cm): where they are, and which way their X looks. Tag: the middle of the struck letters, X straight out of the lettered face. Eye: the middle of
# the bright groove on the eye's upper edge, X a view of it from the front and a little above, so that the groove and the plate over it both show. (blender/cordon/td_cordon_bolt.py knows them.)
SOCKETS = {"SM_Cordon_Bolt_Tag": {"Tag": ((0.956, 2.726, -3.554), (0.985, 0.121, -0.122)), "Eye": ((0.982, -1.272, -1.498), (0.903, 0.343, 0.258))}}

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S, C = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def stale(path, src):
    return "all" in ONLY or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


# ------------------------------------------------------------------ textures
def textures():
    todo = []
    for s in SETS:
        for k in ("BC", "N", "ORM"):
            f = os.path.join(SRC, "T_Cordon_%s_%s.png" % (s, k))
            if os.path.exists(f) and (not ONLY or s in ONLY or "all" in ONLY) and stale(TEX + "/T_Cordon_%s_%s" % (s, k), f):
                todo.append((f, "T_Cordon_%s_%s" % (s, k), k))
    if todo:
        tools.import_asset_tasks([task(f, TEX, n) for f, n, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for f, n, k in todo:
        t = eal.load_asset(TEX + "/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        props(t, never_stream=n.split("_")[2] in SHARP)
        if k == "N":
            props(t, flip_green_channel=True)                                 # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))
    for s in SHARP:
        for k in ("BC", "N", "ORM"):
            path = TEX + "/T_Cordon_%s_%s" % (s, k)
            t = eal.load_asset(path) if eal.does_asset_exist(path) else None
            if t is not None and not t.get_editor_property("never_stream"):
                props(t, never_stream=True)
                eal.save_loaded_asset(t, False)
                log(path + " is always loaded in full now")


# ------------------------------------------------------------------ materials
def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def link(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        warn("no link to " + to)


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        link(node, pin, c, n)
    return c


def master(kind):
    """Baked: everything stands in three textures. Leaf: the same, seen from both sides, and light comes through. Film: cellophane and plastic sleeves."""
    path = MATS + "/M_Cordon_" + kind
    if eal.does_asset_exist(path) and "master" not in ONLY:
        return eal.load_asset(path)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Cordon_" + kind, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    first = {k: eal.load_asset(TEX + "/T_Cordon_Bolt_" + k) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    wet = ex(m, "CollectionParameter", -900, 900, collection=eal.load_asset(WEATHER), parameter_name="Wetness")
    rain = ex(m, "ScalarParameter", -900, 1000, parameter_name="Rain", default_value=0.0)
    w = ex(m, "Multiply", -700, 950)
    link(wet, "", w, "A")
    link(rain, "", w, "B")
    done = [(custom(m, -400, 0, "return Col * lerp(1.0, lerp(0.62, 0.95, O.b), saturate(W));", f3, Col=(bc, "RGB"), O=(orm, "RGB"), W=(w, "")), "", P.MP_BASE_COLOR),
            (custom(m, -400, 200, "return lerp(O.g, max(O.g * 0.45, 0.12), saturate(W) * 0.8);", f1, O=(orm, "RGB"), W=(w, "")), "", P.MP_ROUGHNESS),
            (orm, "B", P.MP_METALLIC), (orm, "R", P.MP_AMBIENT_OCCLUSION), (n, "RGB", P.MP_NORMAL)]
    if kind == "Baked":
        # a hollow does not shine: the painted occlusion takes the reflection away as well
        done.append((custom(m, -400, 420, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR))
        props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
    if kind == "Leaf":
        props(m, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, used_with_nanite=True, used_with_instanced_static_meshes=True)
        done.append((custom(m, -400, 600, "return Col * 0.30 * (1 - O.b);", f3, Col=(bc, "RGB"), O=(orm, "RGB")), "", P.MP_SUBSURFACE_COLOR))
    if kind == "Film":
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        done.append((bc, "A", P.MP_OPACITY))
    for node, pin, prop in done:
        if not mel.connect_material_property(node, pin, prop):
            warn("cannot wire %s" % prop)
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), st.num_pixel_shader_instructions, st.num_samplers))
    return m


def materials():
    n = 0
    for s, (kind, rain) in SETS.items():
        if not eal.does_asset_exist(TEX + "/T_Cordon_%s_BC" % s):
            continue
        path = MATS + "/MI_Cordon_" + s
        if eal.does_asset_exist(path) and not (ONLY and (s in ONLY or "all" in ONLY or "master" in ONLY)):
            continue
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Cordon_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, master(kind))
        for k, p in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(TEX + "/T_Cordon_%s_%s" % (s, k)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", rain)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    log("%d material instances" % n)


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui


def meshes():
    todo = [n for n in MESHES if os.path.exists(os.path.join(SRC, n + ".fbx")) and (not ONLY or n in ONLY or "all" in ONLY) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if not todo:
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, fbx()) for n in todo])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("static_materials")]
        clear = False
        for i, k in enumerate(slots):
            mi = MATS + "/MI_Cordon_" + k.replace("M_Cordon_", "")
            if eal.does_asset_exist(mi):
                s.set_material(i, eal.load_asset(mi))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
            clear |= k == "M_Cordon_Film"
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if MESHES[n] == "shape" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not clear, position_precision=10 if fine else 5, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def lods():
    """The flowers have cellophane in them and cannot be Nanite meshes: they get two coarser versions for farther away."""
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in ("SM_Cordon_Flowers_A", "SM_Cordon_Flowers_B", "SM_Cordon_Flowers_C"):
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None or s.get_num_lods() > 1:
            continue
        o, rows = unreal.StaticMeshReductionOptions(), []
        for share, screen in ((1.0, 1.0), (0.45, 0.22), (0.16, 0.07)):
            r = unreal.StaticMeshReductionSettings()
            props(r, percent_triangles=share, screen_size=screen)
            rows.append(r)
        props(o, auto_compute_lod_screen_size=False, reduction_settings=rows)
        ed.set_lods_with_notification(s, o, True)
        eal.save_loaded_asset(s, False)
        log("%s: %s triangles in %d steps" % (n, [s.get_num_triangles(i) for i in range(s.get_num_lods())], s.get_num_lods()))


def sockets():
    for n, points in SOCKETS.items():
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        changed = False
        for name, (at, out) in points.items():
            at, turn = unreal.Vector(*at), unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*out), unreal.Vector(0.0, 0.0, 1.0))
            k = s.find_socket(name)
            if k is not None and k.get_editor_property("relative_location").is_near_equal(at, 0.001) and k.get_editor_property("relative_rotation").is_near_equal(turn, 0.01):
                continue
            if k is None:
                k = unreal.new_object(unreal.StaticMeshSocket, s)
                k.set_editor_property("socket_name", name)
                s.add_socket(k)
            props(k, relative_location=at, relative_rotation=turn)
            changed = True
            log("%s: socket %s at %s, X looks to %s" % (n, name, at, out))
        if changed:
            eal.save_loaded_asset(s, False)


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    lods()
    sockets()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_CORDON_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
