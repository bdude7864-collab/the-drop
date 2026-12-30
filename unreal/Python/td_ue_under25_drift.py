"""THE DROP - brings the rock and timber of mission 2.5 into the project: export/under25 (blender/under25/td_under25_drift.py) -> /Game/TheDrop/Props/Under25.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_under25_drift.py", "[TD drift25]", who, {"TD_ONLY": "Walk,Drift"})

TD_ONLY picks by the beginning of the name: Walk, Drift, Set_, Rails, WinzeTop; Set (all baked textures) or SetTimber and so on. SM_Under25_Drift_Walk is the plain shape one walks on and bumps
into; the seen drift carries it as its complex collision, and as long as there is no export/under25/SM_Under25_Drift.fbx it stands in for it. The rock wears MI_Under25_Rock, an instance of M_Under24_Rock.
"""
import json
import os
import traceback

import unreal

TAG = "[TD drift25]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "under25"), "/Game/TheDrop/Props/Under25"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WALKED = ("Drift",)
MESHES = WALKED + ("Set_A", "Set_B", "Set_C", "Rails", "WinzeTop")
SETS = ("Timber", "Rails", "Winze")                                  # baked sets: a slot has the name of its set
MORE = "/Game/TheDrop/Props/Under24/Materials/MI_Under24_"
OTHERS = {"Stop": MORE + "Stop", "Door": MORE + "Door"}
TIDE = -200.0                                                        # cm in the drift's own frame: so high the water stood in the dip, 0.60 m over its floor
NONE = ("Rails",)                                                    # nothing bumps into these
# what stops a body, cm, Unreal's directions: the lowest and the highest corner of each box
BOXES = {"SM_Under25_WinzeTop": [((-87, 85, 0), (87, 106, 40)), ((-87, -106, 0), (87, -85, 40)), ((-87, -85, 0), (-67, 85, 40)), ((67, -85, 0), (87, 85, 40)), ((-85, -10, 40), (-69, 10, 120)), ((69, -10, 40), (85, 10, 90))],
         "SM_Under25_Set_A": [((-81, -8, 0), (-65, 8, 198)), ((65, -8, 0), (81, 8, 198))]}
BOXES["SM_Under25_Set_B"] = BOXES["SM_Under25_Set_A"]
BOXES["SM_Under25_Set_C"] = [BOXES["SM_Under25_Set_A"][0], ((64, -26, 0), (80, -8, 80)), ((65, -14, 80), (81, 8, 198))]      # one leg leans
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def wanted(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_error("%s %s.%s: %s" % (TAG, o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def baked():
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    sets = [k for k in SETS if os.path.exists(os.path.join(SRC, "T_Under25_%s_BC.png" % k)) and wanted("Set" + k)]
    todo = [("T_Under25_%s_%s" % (k, x), x) for k in sets for x in ("BC", "N", "ORM")]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n, _ in todo])
    for n, x in todo:
        t = eal.load_asset(TEX + "/" + n)
        props(t, srgb=x == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[x], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if x == "N" else g.TEXTUREGROUP_WORLD)
        if x == "N":
            props(t, flip_green_channel=True)                          # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    for k in sets:
        path = MATS + "/MI_Under25_" + k
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under25_" + k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset("/Game/TheDrop/Props/Below22/Materials/M_Below22_Baked"))
        for x, q in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, q, eal.load_asset(TEX + "/T_Under25_%s_%s" % (k, x)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", 0.0)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    if sets:
        log("%d baked textures, sets %s" % (len(todo), sets))


def rock():
    """The rock of Low Bank (M_Under24_Rock) with the line that the water left in this drift."""
    path = MATS + "/MI_Under25_Rock"
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under25_Rock", MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, eal.load_asset("/Game/TheDrop/Props/Under24/Materials/M_Under24_Rock"))
    mel.set_material_instance_scalar_parameter_value(i, "Lift", 0.0)
    mel.set_material_instance_scalar_parameter_value(i, "Tide", TIDE)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)


def bring(names):
    """names: (asset, file)"""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n, f in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(f, DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def material(slot):
    for p in (OTHERS.get(slot), MATS + "/MI_Under25_" + slot):
        if p and eal.does_asset_exist(p):
            return eal.load_asset(p)
    unreal.log_error("%s nothing for slot %s" % (TAG, slot))
    return eal.load_asset(MORE + "Rock")


def finish(n, solid=None, nanite=True, flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, stray=None):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return None
    slots = [str(k.get_editor_property("material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
    for i, k in enumerate(slots):
        s.set_material(i, material(k))
    if solid is not None:
        props(s, complex_collision_mesh=solid)
    if flag == unreal.CollisionTraceFlag.CTF_USE_DEFAULT:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(s)
    if n in BOXES:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(s)
        body, elems = s.get_editor_property("body_setup"), []
        for a, b in BOXES[n]:
            k = unreal.KBoxElem()
            props(k, center=unreal.Vector(*[(u + v) * 0.5 for u, v in zip(a, b)]), rotation=unreal.Rotator(0.0, 0.0, 0.0), x=float(b[0] - a[0]), y=float(b[1] - a[1]), z=float(b[2] - a[2]))
            elems.append(k)
        agg = body.get_editor_property("agg_geom")
        agg.set_editor_property("box_elems", elems)
        body.set_editor_property("agg_geom", agg)
        flag = unreal.CollisionTraceFlag.CTF_USE_DEFAULT
    props(s.get_editor_property("body_setup"), collision_trace_flag=flag)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite,
        solid.get_name() if solid else "itself" if flag == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE else "simple shapes"))
    return s


def probe():
    """Sets the drift up far from everything and lets lines fall on it along the way of M25_Drift.json: how far the floor lies off that way, how much room there is over it."""
    with open(os.path.join(ROOT, "unreal", "Setup", "M25_Drift.json"), encoding="utf-8") as f:
        way = json.load(f)["points"]
    m = eal.load_asset(DEST + "/SM_Under25_Drift")
    if m is None or not wanted("Drift"):
        return
    sub, far = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.Vector(900000.0, 900000.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    a, off, room = sub.spawn_actor_from_object(m, far), [], []

    def line(p, q):
        hit = unreal.SystemLibrary.line_trace_single(w, p, q, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        return None if t is None else (t[4] if isinstance(t[4], unreal.Vector) else next(v for v in t if isinstance(v, unreal.Vector))).z
    for t, x, y, z, _ in way[4:]:
        p = far + unreal.Vector(*[100.0 * (v - o) for v, o in zip((x, y, z), way[0][1:4])])
        lo, hi = line(p + unreal.Vector(0, 0, 100), p - unreal.Vector(0, 0, 400)), line(p + unreal.Vector(0, 0, 100), p + unreal.Vector(0, 0, 400))
        if lo is None or lo < p.z - 50.0:
            off.append((round(t, 2), "hole"))
            continue
        if abs(lo - p.z) > 2.0:
            off.append((round(t, 2), round(lo - p.z, 1)))
        room.append(999.0 if hi is None else hi - lo)
    sub.destroy_actor(a)
    log("Drift: head room %.0f to %.0f cm; the floor lies off the way at %s" % (min(room), max(room), off or "no place"))


def main():
    baked()
    rock()
    names = []
    for k in WALKED:
        if wanted("Walk"):
            names.append(("SM_Under25_%s_Walk" % k, os.path.join(SRC, "SM_Under25_%s_Walk.fbx" % k)))
    for k in MESHES:
        f = os.path.join(SRC, "SM_Under25_%s.fbx" % k)
        if wanted(k) and (os.path.exists(f) or k in WALKED):
            names.append(("SM_Under25_" + k, f if os.path.exists(f) else f.replace(".fbx", "_Walk.fbx")))
    bring(names)
    for n, f in names:
        plain = f.endswith("_Walk.fbx")
        k = n[11:]
        solid = eal.load_asset("%s/%s_Walk" % (DEST, n)) if k in WALKED and not plain else None
        finish(n, solid, not plain, unreal.CollisionTraceFlag.CTF_USE_DEFAULT if k in NONE else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    probe()


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
