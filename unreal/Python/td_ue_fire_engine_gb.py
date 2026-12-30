"""THE DROP - brings in the British fire engine and dresses it: /Game/TheDrop/Props/FireEngineGB/SM_FireEngineGB.

    q.ue("unreal/Python/td_ue_fire_engine_gb.py", tag="[TD gb]", who="lead", level=True)

The mesh comes from blender/td_fire_engine_gb.py. Its slots M_GB_* get instances of one material, M_GB_Worn: a colour, a gloss,
and road dirt that is thickest at the sills and thins out towards the roof. Its lamps are the rescue kit's M_Fire_Lens*
(/Game/TheDrop/Props/FireEngine/Materials); ATDEmergencyLights pulses the blue ones.
"""
import os
import traceback

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEST, NAME, TAG = "/Game/TheDrop/Props/FireEngineGB", "SM_FireEngineGB", "[TD gb]"
MATS, LENS = DEST + "/Materials", "/Game/TheDrop/Props/FireEngine/Materials/"
eal, mel, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()
# slot: colour (linear), roughness, metallic, how much dirt it takes
LOOK = {"M_GB_Red": ((0.33, 0.006, 0.005), 0.20, 0.0, 0.8), "M_GB_RedReflect": ((0.46, 0.012, 0.008), 0.34, 0.0, 0.7), "M_GB_Yellow": ((0.55, 0.62, 0.015), 0.34, 0.0, 0.7),
        "M_GB_White": ((0.66, 0.66, 0.63), 0.38, 0.0, 0.6), "M_GB_Black": ((0.012, 0.012, 0.013), 0.52, 0.0, 1.0), "M_GB_Rubber": ((0.010, 0.010, 0.010), 0.72, 0.0, 0.8),
        "M_GB_Tyre": ((0.011, 0.011, 0.012), 0.80, 0.0, 1.0), "M_GB_Glass": ((0.006, 0.009, 0.010), 0.05, 0.0, 0.25), "M_GB_Alu": ((0.42, 0.43, 0.44), 0.42, 1.0, 0.7),
        "M_GB_Chrome": ((0.62, 0.62, 0.62), 0.14, 1.0, 0.3), "M_GB_Steel": ((0.34, 0.34, 0.35), 0.48, 1.0, 1.0)}
BURNING = ("Head", "Tail", "Marker", "Scene")


def log(m):
    unreal.log("%s %s" % (TAG, m))


def master():
    path = MATS + "/M_GB_Worn"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_GB_Worn", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    for k in ("used_with_nanite", "used_with_instanced_static_meshes"):
        m.set_editor_property(k, True)

    def n(cls, x, y, **p):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in p.items():
            e.set_editor_property(k, v)
        return e

    def link(a, b, pin, out=""):
        assert mel.connect_material_expressions(a, out, b, pin), (a.get_name(), b.get_name(), pin)
    col = n("VectorParameter", -900, -300, parameter_name="Colour", default_value=unreal.LinearColor(0.5, 0.5, 0.5, 1))
    rough, metal, dirt = (n("ScalarParameter", -900, y, parameter_name=k, default_value=v) for k, y, v in (("Rough", 0, 0.4), ("Metal", 120, 0.0), ("Dirt", 240, 0.7)))
    c = n("Custom", -500, 200, description="road dirt", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
          code="float n = 0.55 * sin(P.x * 0.071 + 2.3 * sin(P.z * 0.053 + P.y * 0.021)) * sin(P.z * 0.097 + 1.7 * sin(P.x * 0.037)) + 0.45 * sin(P.x * 0.43 + 3.1 * sin(P.z * 0.31)) * sin(P.z * 0.51 + P.y * 0.4);\n"
               "float low = saturate(1.15 - P.z / 135.0);\n"
               "float run = saturate(sin(P.x * 0.9 + 2.0 * sin(P.x * 0.13)) - 0.72) * saturate(1.0 - abs(P.z - 150.0) / 130.0);\n"
               "return saturate((low * low * (0.75 + 0.5 * n) + 0.10 * (0.6 + n) + 0.35 * run) * D);")
    pins = []
    for k in ("P", "D"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        pins.append(i)
    c.set_editor_property("inputs", pins)
    pos = n("LocalPosition", -900, 360)
    link(pos, c, "P")
    link(dirt, c, "D")
    mud = n("Constant3Vector", -500, -120, constant=unreal.LinearColor(0.070, 0.062, 0.050, 1))
    bc, ro, me = n("LinearInterpolate", -200, -250), n("LinearInterpolate", -200, 0, const_b=0.78), n("LinearInterpolate", -200, 200, const_b=0.0)
    for a, l in ((col, bc), (rough, ro), (metal, me)):
        link(a, l, "A")
        link(c, l, "Alpha")
    link(mud, bc, "B")
    for a, p in ((bc, MP.MP_BASE_COLOR), (ro, MP.MP_ROUGHNESS), (me, MP.MP_METALLIC)):
        assert mel.connect_material_property(a, "", p)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def instances(m):
    out = {}
    for k, (col, ro, me, di) in LOOK.items():
        path = MATS + "/" + k
        mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, m)
        mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(*col, 1.0))
        for p, v in (("Rough", ro), ("Metal", me), ("Dirt", di)):
            mel.set_material_instance_scalar_parameter_value(mi, p, v)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        out[k] = mi
    return out


def main():
    inst = instances(master())
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("convert_scene_unit", True), ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True),
                 ("generate_lightmap_u_vs", False), ("build_nanite", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(ROOT, "export", "fire", NAME + ".fbx")), ("destination_path", DEST), ("destination_name", NAME), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
        t.set_editor_property(k, v)
    tools.import_asset_tasks([t])
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
    mesh = eal.load_asset(DEST + "/" + NAME)
    lost = []
    for i, s in enumerate(mesh.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name"))
        mat = inst.get(slot)
        if mat is None:
            n = slot.replace("M_Fire_Lens", "")
            mat = eal.load_asset(LENS + slot + ("_On" if n in BURNING else ""))
        if mat is None:
            lost.append(slot)
        else:
            mesh.set_material(i, mat)
    ns = mesh.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", ns)
    body = mesh.get_editor_property("body_setup")          # it never moves, so its own shape is its collision
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    b = mesh.get_bounding_box()
    log("%s: %d slots, no material for %s, collision %s, from %s to %s, saved %s" % (NAME, len(mesh.get_editor_property("static_materials")), lost, body.get_editor_property("collision_trace_flag"),
                                                                               [round(v) for v in b.min.to_tuple()], [round(v) for v in b.max.to_tuple()], eal.save_loaded_asset(mesh, False)))
    # mission 1.1's level: tell the night where the hole lies in it, so the windows round it go dark at the collapse
    if os.environ.get("TD_GB_HOLE"):
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level("/Game/TheDrop/Maps/L_M1_Graybridge")
        for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
            if isinstance(a, unreal.TDNightLevel):
                a.set_editor_property("hole_centre", unreal.Vector(10193.0, -32355.0, 0.0))
                a.set_editor_property("city_yaw", -117.5)
                log("%s knows the hole now; level saved %s" % (a.get_actor_label(), les.save_current_level()))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
