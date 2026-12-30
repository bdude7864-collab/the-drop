"""THE DROP - the MetaHuman body as FBX, for Eli's first-person arms and for clothes made in Blender.

  q.ue("unreal/Python/td_ue_mh_export.py", tag="[TD mhx]", who="lead", env={"TD_MH": "/Game/TheDrop/Characters/MetaHumans/MHC_Eli"})

Shapes the character's body (TD_MH_BODY, a JSON of constraint name: value, as in td_ue_mh_review.py; or a JSON list of [name, constraints], which writes one
export/Cast/MH_<name>_Body.fbx for each and leaves the character as it was), spawns its editor actor, waits for the meshes and writes
export/Cast/MH_<name>_Body.fbx and _Head.fbx, the plain template body export/Cast/MH_Template_Body.fbx, and review/mh_export.json (components, materials,
textures, what the content folder of the plugin holds). Quits the editor by itself.
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "export", "Cast")
PATH = os.environ.get("TD_MH", "/Game/TheDrop/Characters/MetaHumans/MHC_Eli")
BODY = json.loads(os.environ.get("TD_MH_BODY", "{}"))
WAIT = float(os.environ.get("TD_MH_WAIT", "40"))
eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
info = {"notes": [], "t0": time.time()}


def log(m):
    unreal.log("[TD mhx] " + str(m))


def dump():
    with open(os.path.join(ROOT, "review", "mh_export.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, default=str)


def export(mesh, name):
    opts = unreal.FbxExportOption()
    for k, v in (("ascii", False), ("collision", False), ("level_of_detail", False), ("export_morph_targets", False)):
        opts.set_editor_property(k, v)
    task = unreal.AssetExportTask()
    path = os.path.join(OUT, name + ".fbx")
    for k, v in (("object", mesh), ("filename", path), ("exporter", unreal.SkeletalMeshExporterFBX()), ("options", opts), ("automated", True),
                 ("replace_identical", True), ("prompt", False)):
        task.set_editor_property(k, v)
    ok = unreal.Exporter.run_asset_export_task(task)
    log("%s -> %s ok=%s %d KB" % (mesh.get_path_name(), name, ok, os.path.getsize(path) // 1024 if os.path.exists(path) else 0))


def textures_of(mat):
    out = {}
    try:
        for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(mat):
            if isinstance(mat, unreal.MaterialInstanceDynamic):
                t = mat.get_texture_parameter_value(n)
            else:
                t = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mat, n)
            out[str(n)] = t.get_path_name() if t else None
    except Exception as e:
        out["error"] = repr(e)[:200]
    return out


def shape(c, body):
    by = {str(x.name): x for x in sub.get_body_constraints(character=c, scale_measurement_ranges_with_height=False)}
    for x in by.values():
        x.is_active = False
    for name, v in body.items():
        x = by[name]
        x.is_active = True
        if name in ("Fat", "Masculine/Feminine", "Muscularity"):
            x.target_measurement = x.min_measurement + (x.max_measurement - x.min_measurement) * max(0.0, min(1.0, v))
        else:
            x.target_measurement = max(x.min_measurement, min(x.max_measurement, v))
    sub.set_body_constraints(character=c, body_constraints=list(by.values()))
    sub.commit_body_state(character=c)
    log("body set: %s" % body)


def body_mesh(a):
    for m in a.get_components_by_class(unreal.SkeletalMeshComponent):
        if "body" in m.get_name().lower() and m.get_skeletal_mesh_asset() is not None:
            return m.get_skeletal_mesh_asset()
    return None


def begin():
    os.makedirs(OUT, exist_ok=True)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous(["/MetaHumanCharacter"], True)
    names = {}
    for d in reg.get_assets_by_path("/MetaHumanCharacter", True):
        names.setdefault(str(d.package_path), []).append("%s:%s" % (d.asset_name, d.asset_class_path.asset_name))
    info["content"] = {k: (len(v), v[:14]) for k, v in sorted(names.items())}
    dump()
    t = eal.load_asset("/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body")
    if t is not None:
        export(t, "MH_Template_Body")
    c = eal.load_asset(PATH) if eal.does_asset_exist(PATH) else None
    if c is None:
        pkg, name = PATH.rsplit("/", 1)
        c = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, pkg, unreal.MetaHumanCharacter, unreal.MetaHumanCharacterFactoryNew())
    if not sub.try_add_object_to_edit(character=c):
        raise RuntimeError("cannot edit " + PATH)
    if isinstance(BODY, dict) and BODY:
        shape(c, BODY)
    info["body"] = [[str(x.name), round(x.min_measurement, 1), round(x.max_measurement, 1), round(x.target_measurement, 1), x.is_active]
                    for x in sub.get_body_constraints(character=c, scale_measurement_ranges_with_height=False)]
    a = sub.spawn_meta_human_actor(c, True)
    log("actor %s" % (a.get_name() if a else None))
    return c, a


def finish(c, a):
    comps = []
    for m in a.get_components_by_class(unreal.SkeletalMeshComponent) if a else []:
        mesh = m.get_skeletal_mesh_asset()
        row = {"component": m.get_name(), "mesh": mesh.get_path_name() if mesh else None, "materials": []}
        for i in range(m.get_num_materials()):
            mat = m.get_material(i)
            row["materials"].append([mat.get_path_name() if mat else None, textures_of(mat) if mat else {}])
        comps.append(row)
        if mesh is not None:
            kind = "Head" if "face" in m.get_name().lower() else ("Body" if "body" in m.get_name().lower() else m.get_name())
            export(mesh, "MH_%s_%s" % (PATH.rsplit("_", 1)[-1], kind))
    info["components"] = comps
    dump()
    if os.environ.get("TD_MH_SAVE", "1") == "1":
        eal.save_loaded_asset(c)


state = {"t": time.time(), "last": 0.0, "go": None, "then": None}


BUSY = []


def tick(dt):
    """A slow load draws its progress bar, and that calls this again from inside itself: not twice at once."""
    if BUSY:
        return
    BUSY.append(1)
    try:
        step()
    finally:
        BUSY.clear()


def step():
    now = time.time()
    if now - state["last"] < 1.0:
        return
    state["last"] = now
    try:
        if state["go"] is None:
            if now - state["t"] > 8.0:
                state["go"] = begin()
                state["t"] = time.time()
            return
        if now - state["t"] < WAIT:
            return
        if state["then"] is not None:
            state["then"]()
            state["then"] = None
        if isinstance(BODY, list):
            if BODY:                                  # one shape a turn: the mesh follows on the next ticks
                name, body = BODY.pop(0)
                shape(state["go"][0], body)
                state["name"], state["t"] = name, time.time() - WAIT + 5.0
                state["then"] = lambda n=name: export(body_mesh(state["go"][1]), "MH_%s_Body" % n)
                return
        else:
            finish(*state["go"])
        log("done")
    except Exception:
        info["error"] = traceback.format_exc()
        dump()
        unreal.log_error("[TD mhx] " + info["error"])
    unreal.unregister_slate_post_tick_callback(handle)
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


unreal.EditorPythonScripting.set_keep_python_script_alive(True)      # else the editor closes as soon as this file has run
handle = unreal.register_slate_post_tick_callback(tick)
