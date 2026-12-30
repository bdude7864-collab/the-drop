"""THE DROP - collectible papers and scavenging, set up in the editor (after the C++ module with Papers/ is built).

Headless:  UnrealEditor-Cmd.exe TheDrop.uproject -run=pythonscript -script="<repo>/unreal/Python/td_ue_papers.py"
Or the Cmd box:  py "C:/THE_DROP/unreal/Python/td_ue_papers.py"

1. Input: IA_Interact (E) and IA_Journal (J) mapped in IMC_Default; the Blueprint player gets both actions.
2. Pages: export/papers/T_TD_Paper_P01..P16.png -> /Game/TheDrop/Papers/Textures.
3. Props: SM_TD_Paper -> /Game/TheDrop/Papers, SM_TD_AmmoCan -> /Game/TheDrop/Props.
4. Materials: M_TD_Paper (page parameter "Paper", torn edges cut by its alpha, two-sided, matte) and M_TD_AmmoCan
   (chipped olive drab paint over steel).
5. Sounds: export/audio/papers/*.wav -> /Game/TheDrop/Audio/Papers.
6. Data: DT_TD_Papers from unreal/Data/TD_Papers.json (row struct TDPaperRow).
7. L_HalloranCourt: P01..P03 and two ammo cans on the ground near the player start (re-running moves them, never
   duplicates them).
Safe to run again. Set TD_PAPERS_ONLY=input to redo just step 1, =text for steps 2 and 6 (no level).
"""
import json, math, os
import unreal

TAG = "[TD papers]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PAGES = os.path.join(ROOT, "export", "papers")
PROPS = os.path.join(ROOT, "export", "props")
SOUNDS = os.path.join(ROOT, "export", "audio", "papers")
DATA = os.path.join(ROOT, "unreal", "Data", "TD_Papers.json")
PAPER_DIR = "/Game/TheDrop/Papers"
TEX_DIR = PAPER_DIR + "/Textures"
PROP_DIR = "/Game/TheDrop/Props"
SOUND_DIR = "/Game/TheDrop/Audio/Papers"
IA_DIR = "/Game/TheDrop/Input"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
CVAR = "Interchange.FeatureFlags.Import.FBX"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


# ------------------------------------------------------------------ input
def find_asset(name, class_name):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for data in reg.get_assets_by_path("/Game", recursive=True):
        if str(data.asset_name) == name and str(data.asset_class_path.asset_name) == class_name:
            return data.get_asset()
    return None


def input_action(name):
    path = IA_DIR + "/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    ia = tools.create_asset(name, IA_DIR, unreal.InputAction, unreal.InputAction_Factory())
    eal.save_loaded_asset(ia)
    log("created %s" % path)
    return ia


def make_key(name):
    key = unreal.Key()
    try:
        key.set_editor_property("key_name", name)
    except Exception:  # noqa
        key.import_text(name)
    return key


def mappings_of(imc):
    for path in (("default_key_mappings", "mappings"), ("mappings",)):
        try:
            value = imc
            for name in path:
                value = value.get_editor_property(name)
            if len(value) > 0 or path == ("mappings",):
                return list(value)
        except Exception:  # noqa
            continue
    return []


def map_keys(imc, ia, keys):
    for key_name in keys:
        n = sum(1 for m in mappings_of(imc) if m.get_editor_property("action") == ia
                and str(m.get_editor_property("key").get_editor_property("key_name")) == key_name)
        if n == 0:
            imc.map_key(ia, make_key(key_name))
            log("mapped %s to %s" % (key_name, ia.get_name()))


def setup_input():
    interact, journal = input_action("IA_Interact"), input_action("IA_Journal")
    imc = find_asset("IMC_Default", "InputMappingContext")
    if imc is None:
        unreal.log_warning("%s IMC_Default not found: map IA_Interact to E and IA_Journal to J by hand" % TAG)
    else:
        map_keys(imc, interact, ("E", "Gamepad_FaceButton_Left"))
        map_keys(imc, journal, ("J", "Gamepad_Special_Left"))
        eal.save_loaded_asset(imc, False)     # map_key doesn't mark the package dirty: save it anyway
    bp = find_asset("BP_FirstPersonCharacter", "Blueprint")
    if bp is not None:
        cdo = unreal.get_default_object(bp.generated_class())
        try:
            cdo.set_editor_property("interact_action", interact)
            cdo.set_editor_property("journal_action", journal)
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            eal.save_loaded_asset(bp, False)
            log("BP_FirstPersonCharacter: interact and journal actions set")
        except Exception as e:  # noqa
            unreal.log_warning("%s could not set the Blueprint's actions: %s" % (TAG, e))


# ------------------------------------------------------------------ assets
def import_file(path, dest_dir, name, options=None):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest_dir
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    if options is not None:
        task.options = options
    tools.import_asset_tasks([task])
    return eal.load_asset(dest_dir + "/" + name)


def import_pages():
    n = 0
    for f in sorted(os.listdir(PAGES)):
        if not f.lower().endswith(".png"):
            continue
        name = os.path.splitext(f)[0]
        tex = import_file(os.path.join(PAGES, f), TEX_DIR, name)
        if tex is None:
            continue
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        eal.save_loaded_asset(tex)
        n += 1
    log("%d pages imported" % n)


def import_mesh(fbx, dest_dir, name):
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", True), ("import_as_skeletal", False), ("import_animations", False),
                 ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False),
                 ("convert_scene_unit", True), ("generate_lightmap_u_vs", False), ("auto_generate_collision", True),
                 ("build_nanite", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    mesh = import_file(fbx, dest_dir, name, ui)
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    return mesh


def material(path_dir, name):
    path = path_dir + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, path_dir, unreal.Material, unreal.MaterialFactoryNew())
    return m


def expr(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def const(m, v, x, y):
    if isinstance(v, (tuple, list)):
        return expr(m, unreal.MaterialExpressionConstant3Vector, x, y, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))
    return expr(m, unreal.MaterialExpressionConstant, x, y, r=float(v))


def paper_material():
    m = material(PAPER_DIR, "M_TD_Paper")
    m.set_editor_property("two_sided", True)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    tex = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name="Paper")
    tex.set_editor_property("texture", eal.load_asset(TEX_DIR + "/T_TD_Paper_P01"))
    # The back of the sheet is plain paper: TwoSidedSign is 1 on the front, -1 behind.
    sign = expr(m, unreal.MaterialExpressionTwoSidedSign, -900, 260)
    front = expr(m, unreal.MaterialExpressionConstantBiasScale, -700, 260, bias=1.0, scale=0.5)
    mel.connect_material_expressions(sign, "", front, "")
    back = const(m, (0.62, 0.58, 0.50), -700, 140)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 60)
    mel.connect_material_expressions(back, "", lerp, "A")
    mel.connect_material_expressions(tex, "RGB", lerp, "B")
    mel.connect_material_expressions(front, "", lerp, "Alpha")
    dim = expr(m, unreal.MaterialExpressionMultiply, -250, 60)          # a page under a lamp, not a lightbox
    mel.connect_material_expressions(lerp, "", dim, "A")
    mel.connect_material_expressions(const(m, 0.82, -450, 200), "", dim, "B")
    mel.connect_material_property(dim, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.86, -250, 220), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.3, -250, 300), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def can_material():
    m = material(PROP_DIR, "M_TD_AmmoCan")
    # Chipped olive drab: paint where the noise is high, bare dark steel (metallic) where it has worn through.
    pos = expr(m, unreal.MaterialExpressionWorldPosition, -1100, 0)
    scale = expr(m, unreal.MaterialExpressionMultiply, -950, 0)
    mel.connect_material_expressions(pos, "", scale, "A")
    mel.connect_material_expressions(const(m, 0.08, -1100, 120), "", scale, "B")
    noise = expr(m, unreal.MaterialExpressionNoise, -800, 0, scale=1.0, levels=4, output_min=0.0, output_max=1.0)
    mel.connect_material_expressions(scale, "", noise, "Position")
    chip = expr(m, unreal.MaterialExpressionSmoothStep, -600, 0)
    mel.connect_material_expressions(const(m, 0.70, -800, 140), "", chip, "Min")
    mel.connect_material_expressions(const(m, 0.78, -800, 200), "", chip, "Max")
    mel.connect_material_expressions(noise, "", chip, "Value")
    color = expr(m, unreal.MaterialExpressionLinearInterpolate, -400, -80)
    mel.connect_material_expressions(const(m, (0.105, 0.112, 0.068), -600, -160), "", color, "A")   # olive drab
    mel.connect_material_expressions(const(m, (0.20, 0.19, 0.18), -600, -100), "", color, "B")      # worn steel
    mel.connect_material_expressions(chip, "", color, "Alpha")
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    metal = expr(m, unreal.MaterialExpressionLinearInterpolate, -400, 100)
    mel.connect_material_expressions(const(m, 0.0, -600, 260), "", metal, "A")
    mel.connect_material_expressions(const(m, 0.9, -600, 320), "", metal, "B")
    mel.connect_material_expressions(chip, "", metal, "Alpha")
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    rough = expr(m, unreal.MaterialExpressionLinearInterpolate, -400, 260)
    mel.connect_material_expressions(const(m, 0.62, -600, 400), "", rough, "A")
    mel.connect_material_expressions(const(m, 0.42, -600, 460), "", rough, "B")
    mel.connect_material_expressions(chip, "", rough, "Alpha")
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def import_sounds():
    n = 0
    for f in sorted(os.listdir(SOUNDS)):
        if f.lower().endswith(".wav"):
            s = import_file(os.path.join(SOUNDS, f), SOUND_DIR, os.path.splitext(f)[0])
            if s is not None:
                eal.save_loaded_asset(s)
                n += 1
    log("%d sounds imported" % n)


def data_table():
    path = PAPER_DIR + "/DT_TD_Papers"
    if eal.does_asset_exist(path):
        dt = eal.load_asset(path)
    else:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", unreal.TDPaperRow.static_struct())
        dt = tools.create_asset("DT_TD_Papers", PAPER_DIR, unreal.DataTable, factory)
    ok = unreal.DataTableFunctionLibrary.fill_data_table_from_json_file(dt, DATA)
    eal.save_loaded_asset(dt)
    log("DT_TD_Papers filled from JSON: %s, %d rows" % (ok, len(unreal.DataTableFunctionLibrary.get_data_table_row_names(dt))))
    return dt


# ------------------------------------------------------------------ Halloran Court
def drop_to_ground(w, x, y, z_from, ignore):
    start, end = unreal.Vector(x, y, z_from), unreal.Vector(x, y, z_from - 800.0)
    hit = unreal.SystemLibrary.line_trace_single(w, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignore,
                                                 unreal.DrawDebugTrace.NONE, True)
    if not hit:
        return None
    t = hit.to_tuple()
    return t[5]   # impact point


def place_level():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(LEVEL)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    w = world()
    actors = eas.get_all_level_actors()
    for a in actors:   # re-running replaces what this script placed
        if a.get_actor_label().startswith(("TD_Paper_", "TD_Cache_")):
            eas.destroy_actor(a)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if not starts:
        unreal.log_warning("%s no PlayerStart in %s" % (TAG, LEVEL))
        return []
    s = starts[0]
    o, yaw = s.get_actor_location(), s.get_actor_rotation().yaw
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    rx, ry = -fy, fx
    # (what, id, metres ahead, metres to the right, yaw offset)
    spots = (("paper", "P01", 1.6, 0.35, 20.0), ("paper", "P02", 3.2, -1.4, -35.0), ("paper", "P03", 4.6, 1.8, 70.0),
             ("can", "A", 2.6, 1.6, 15.0), ("can", "B", 5.4, -2.2, -60.0))
    placed = []
    for kind, ident, ahead, right, dyaw in spots:
        x, y = o.x + fx * ahead * 100 + rx * right * 100, o.y + fy * ahead * 100 + ry * right * 100
        ground = drop_to_ground(w, x, y, o.z + 150.0, [])
        if ground is None:
            unreal.log_warning("%s no ground under %s %s" % (TAG, kind, ident))
            continue
        rot = unreal.Rotator(0.0, 0.0, yaw + dyaw)        # Rotator(roll, pitch, yaw)
        if kind == "paper":
            a = eas.spawn_actor_from_class(unreal.TDPaperPickup, unreal.Vector(ground.x, ground.y, ground.z + 0.3), rot)
            a.set_editor_property("paper_id", ident)
            a.set_actor_label("TD_Paper_%s" % ident)
        else:
            a = eas.spawn_actor_from_class(unreal.TDLootContainer, unreal.Vector(ground.x, ground.y, ground.z + 0.1), rot)
            a.set_actor_label("TD_Cache_%s" % ident)
        a.rerun_construction_scripts() if hasattr(a, "rerun_construction_scripts") else None
        placed.append((a.get_actor_label(), round(ground.x), round(ground.y), round(ground.z)))
    les.save_current_level()
    log("start %s yaw %.0f; placed %s" % ([round(o.x), round(o.y), round(o.z)], yaw, placed))
    return placed


def main():
    setup_input()
    import_pages()
    paper = import_mesh(os.path.join(PROPS, "SM_TD_Paper.fbx"), PAPER_DIR, "SM_TD_Paper")
    pm = paper_material()                                    # the tin (SM_TD_AmmoCan) has its own script now: td_ue_ammocan.py
    for mesh, mat in ((paper, pm),):
        if mesh is not None:
            mesh.set_material(0, mat)
            eal.save_loaded_asset(mesh)
            b = mesh.get_bounding_box()
            log("%s bounds %s .. %s" % (mesh.get_name(), b.min, b.max))
    import_sounds()
    data_table()
    place_level()
    log("done")


if os.environ.get("TD_PAPERS_ONLY", "").lower() == "input":   # quick re-run: key mappings and Blueprint actions only
    setup_input()
    log("done (input only)")
elif os.environ.get("TD_PAPERS_ONLY", "").lower() == "text":  # the pages and the table only, no level: after a change of wording
    import_pages()
    data_table()
    log("done (text only)")
else:
    main()
