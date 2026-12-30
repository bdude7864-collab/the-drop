"""THE DROP - Low Bank's signal-controlled crossroads (L_HalloranCourt's city, the street's realism pass): Halloran Road
meets the street at x -3000 (the nearest crossroads west of the player's start, its corners clear of the kerb
bollards). Traffic keeps left, so each corner's pole stands on the nearside just past its approach's stop line and
carries two heads back to back: the primary for traffic arriving there and the secondary for traffic from across the
junction. The two Halloran Road poles run one phase and the side street's poles the other, on a 47 s cycle with
the British sequence (red, red and amber, green, amber, then an all-red second between the roads): the signals keep
working for an empty street. A stop line on each approach and the controller cabinet on the north-east corner.
The pieces come from blender/td_city_signal.py. Every spot is checked against TD_City's street furniture and cars and
logged. Re-running replaces them. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_signals.py -unattended

Compass: X runs east; Unreal's +Y is south (TD_City_Layout.json flips the Blender layout's Y).
"""
import math
import os

import unreal

TAG = "[TD signals]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
FOLDER = "City/Signals"
PAVE_Z = 15.0      # the pavement's top (the zebra's beacons stand on it at 15 cm)
MESHES = ("SM_City_TrafficSignal", "SM_City_TrafficSignalPair", "SM_City_StopLine", "SM_City_SignalCabinet")
# (label, x, y, yaw, phase): phase 0 is Halloran Road (heads face east and west), 1 the side street (north and south)
POLES = (("Signal_NW", -3800.0, 245.0, 0.0, 0),     # eastbound primary, westbound secondary
         ("Signal_SE", -2200.0, 1155.0, 0.0, 0),    # westbound primary, eastbound secondary
         ("Signal_NE", -2545.0, -100.0, 90.0, 1),   # southbound primary, northbound secondary
         ("Signal_SW", -3455.0, 1500.0, 90.0, 1))   # northbound primary, southbound secondary
# (label, x, y, yaw): 9.5 m out from the junction's centre, across the nearside lane from the centre line to the kerb paint
LINES = (("StopLine_E", -3950.0, 520.0, 0.0), ("StopLine_W", -2050.0, 880.0, 0.0),
         ("StopLine_S", -2820.0, -250.0, 90.0), ("StopLine_N", -3180.0, 1650.0, 90.0))
CABINET = ("SignalCabinet", -2100.0, 30.0, 0.0)   # at the back of the pavement, its doors to the road
# name: (colour, roughness, metallic)
MATS = {
    "M_City_SignalPole": ((0.15, 0.16, 0.16), 0.64, 0.0),        # grey paint over galvanising
    "M_City_SignalBody": ((0.012, 0.012, 0.012), 0.58, 0.0),     # black polycarbonate
    "M_City_SignalBorder": ((0.70, 0.70, 0.68), 0.56, 0.0),       # the backing board's white border
    "M_City_SignalCabinet": ((0.30, 0.31, 0.30), 0.55, 0.0),
    "M_City_SignalPlinth": ((0.33, 0.32, 0.30), 0.92, 0.0),
}
# aspect: (index, lit colour, unlit lens)
LENSES = {"Red": (0, (1.0, 0.035, 0.012), (0.035, 0.007, 0.005)),
          "Amber": (1, (1.0, 0.36, 0.0), (0.035, 0.02, 0.004)),
          "Green": (2, (0.02, 0.9, 0.55), (0.006, 0.024, 0.018))}
CYCLE = r"""
float t = fmod(max(T, 0.0), 47.0);
float r, a, g;
if (Phase < 0.5) {   // Halloran Road: green 20 s, amber 3 s, red, then red and amber 2 s
    g = t < 20.0 ? 1.0 : 0.0;
    a = ((t >= 20.0 && t < 23.0) || t >= 45.0) ? 1.0 : 0.0;
    r = t >= 23.0 ? 1.0 : 0.0;
} else {             // the side street, after a second of all-red: red and amber 2 s, green 15 s, amber 3 s, red
    g = (t >= 26.0 && t < 41.0) ? 1.0 : 0.0;
    a = ((t >= 24.0 && t < 26.0) || (t >= 41.0 && t < 44.0)) ? 1.0 : 0.0;
    r = (t < 26.0 || t >= 44.0) ? 1.0 : 0.0;
}
return Aspect < 0.5 ? r : (Aspect < 1.5 ? a : g);
"""
CHECK = ("Lamp", "Bin", "Bollard", "Gully", "Beacon", "Car", "Van", "Heras", "Pump", "Cabin", "Bus")
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()


def import_mesh(name):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(CITY, name + ".fbx")
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False),
                 ("one_convex_hull_per_ucx", True)):
        d.set_editor_property(k, v)
    task.options = ui
    tools.import_asset_tasks([task])
    return eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None


def fresh(name, cls, factory):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, cls, factory)


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def material(name, colour, rough, metal):
    m = fresh(name, unreal.Material, unreal.MaterialFactoryNew())
    c = ex(m, unreal.MaterialExpressionConstant3Vector, -600, 0, constant=unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
    dirt = ex(m, unreal.MaterialExpressionNoise, -600, -200, scale=0.03, levels=3, output_min=0.8, output_max=1.0, turbulence=False)
    base = ex(m, unreal.MaterialExpressionMultiply, -400, 0)
    mel.connect_material_expressions(c, "", base, "A")
    mel.connect_material_expressions(dirt, "", base, "B")
    mel.connect_material_property(base, "", MP.MP_BASE_COLOR)
    for prop, v, y in ((MP.MP_ROUGHNESS, rough, 150), (MP.MP_METALLIC, metal, 220)):
        mel.connect_material_property(ex(m, unreal.MaterialExpressionConstant, -400, y, r=v), "", prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def lens_parent():
    """One lens of a signal head: dark tinted glass when off; when on, its colour at Intensity, timed by CYCLE."""
    m = fresh("M_City_SignalLens", unreal.Material, unreal.MaterialFactoryNew())
    time = ex(m, unreal.MaterialExpressionTime, -1100, 0)
    off = ex(m, unreal.MaterialExpressionScalarParameter, -1100, 100, parameter_name="Offset", default_value=0.0)
    t = ex(m, unreal.MaterialExpressionAdd, -900, 0)
    mel.connect_material_expressions(time, "", t, "A")
    mel.connect_material_expressions(off, "", t, "B")
    phase = ex(m, unreal.MaterialExpressionScalarParameter, -1100, 200, parameter_name="Phase", default_value=0.0)
    aspect = ex(m, unreal.MaterialExpressionScalarParameter, -1100, 300, parameter_name="Aspect", default_value=0.0)
    cus = ex(m, unreal.MaterialExpressionCustom, -700, 100, code=CYCLE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ins = []
    for n in ("T", "Phase", "Aspect"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    cus.set_editor_property("inputs", ins)
    for src, pin in ((t, "T"), (phase, "Phase"), (aspect, "Aspect")):
        mel.connect_material_expressions(src, "", cus, pin)
    lit = ex(m, unreal.MaterialExpressionVectorParameter, -700, -250, parameter_name="LitColour",
             default_value=unreal.LinearColor(1.0, 0.035, 0.012, 1.0))
    dark = ex(m, unreal.MaterialExpressionVectorParameter, -700, -450, parameter_name="DarkColour",
              default_value=unreal.LinearColor(0.035, 0.007, 0.005, 1.0))
    inten = ex(m, unreal.MaterialExpressionScalarParameter, -700, 300, parameter_name="Intensity", default_value=60.0)
    lit_on = ex(m, unreal.MaterialExpressionMultiply, -450, -150)
    mel.connect_material_expressions(lit, "", lit_on, "A")
    mel.connect_material_expressions(cus, "", lit_on, "B")
    glow = ex(m, unreal.MaterialExpressionMultiply, -250, -50)
    mel.connect_material_expressions(lit_on, "", glow, "A")
    mel.connect_material_expressions(inten, "", glow, "B")
    mel.connect_material_property(glow, "", MP.MP_EMISSIVE_COLOR)
    half = ex(m, unreal.MaterialExpressionMultiply, -450, -350, const_b=0.5)
    mel.connect_material_expressions(lit, "", half, "A")
    base = ex(m, unreal.MaterialExpressionLinearInterpolate, -250, -350)
    mel.connect_material_expressions(dark, "", base, "A")
    mel.connect_material_expressions(half, "", base, "B")
    mel.connect_material_expressions(cus, "", base, "Alpha")
    mel.connect_material_property(base, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(ex(m, unreal.MaterialExpressionConstant, -250, 150, r=0.16), "", MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def lens_instances(parent):
    """MI_City_SignalLens<aspect>_<A|B>: the three aspects for each of the two phases."""
    out = {}
    for colour, (idx, lit, dark) in LENSES.items():
        for phase, suffix in ((0, "A"), (1, "B")):
            mi = fresh("MI_City_SignalLens%s_%s" % (colour, suffix), unreal.MaterialInstanceConstant,
                       unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mi, parent)
            mel.set_material_instance_scalar_parameter_value(mi, "Aspect", float(idx))
            mel.set_material_instance_scalar_parameter_value(mi, "Phase", float(phase))
            mel.set_material_instance_vector_parameter_value(mi, "LitColour", unreal.LinearColor(lit[0], lit[1], lit[2], 1.0))
            mel.set_material_instance_vector_parameter_value(mi, "DarkColour", unreal.LinearColor(dark[0], dark[1], dark[2], 1.0))
            eal.save_loaded_asset(mi)
            out[(colour, phase)] = mi
    return out


def slot_names(mesh):
    return [str(sm.get_editor_property("material_slot_name")) for sm in mesh.get_editor_property("static_materials")]


def lens_of(slot):
    return next((c for c in LENSES if slot.startswith("M_City_SignalLens" + c)), None)


def street_furniture(eas):
    """(mesh name, x, y) of TD_City's small pieces, for the clearance check."""
    pts = []
    for a in eas.get_all_level_actors():
        if a.get_actor_label() != "TD_City":
            continue
        for b in a.get_editor_property("batches"):
            mesh = b.get_editor_property("mesh")
            name = mesh.get_name() if mesh else ""
            if any(k in name for k in CHECK):
                for tf in b.get_editor_property("transforms"):
                    loc = tf.translation
                    pts.append((name, loc.x, loc.y))
    return pts


def main():
    mats = {n: material(n, *spec) for n, spec in MATS.items()}
    lens = lens_instances(lens_parent())
    line_white = eal.load_asset(MAT_DIR + "/M_City_LineWhite")
    if line_white is None:
        raise RuntimeError("no M_City_LineWhite (td_ue_city.py makes it)")
    meshes = {}
    for name in MESHES:
        mesh = import_mesh(name)
        if mesh is None:
            raise RuntimeError("could not import " + name)
        for i, slot in enumerate(slot_names(mesh)):
            c = lens_of(slot)
            key = next((n for n in mats if slot.startswith(n)), None)
            if c is not None:
                mesh.set_material(i, lens[(c, 0)])
            elif key is not None:
                mesh.set_material(i, mats[key])
            elif slot.startswith("M_City_LineWhite"):
                mesh.set_material(i, line_white)
        eal.save_loaded_asset(mesh)
        meshes[name] = mesh
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    labels = {p[0] for p in POLES} | {l[0] for l in LINES} | {CABINET[0]}
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in labels:
            eas.destroy_actor(a)
    furniture = street_furniture(eas)

    def spawn(label, mesh, x, y, z, yaw):
        a = eas.spawn_actor_from_object(meshes[mesh], unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.set_actor_label(label)
        a.set_folder_path(FOLDER)
        near = min(((math.hypot(px - x, py - y), n) for (n, px, py) in furniture), default=(1e9, ""))
        (unreal.log_warning if near[0] < 90.0 else unreal.log)("%s %s at (%.0f, %.0f): nearest %s %.0f cm" % (TAG, label, x, y, near[1], near[0]))
        return a

    for label, x, y, yaw, phase in POLES:
        a = spawn(label, "SM_City_TrafficSignalPair", x, y, PAVE_Z, yaw)
        if phase:
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            for i, slot in enumerate(slot_names(meshes["SM_City_TrafficSignalPair"])):
                c = lens_of(slot)
                if c is not None:
                    comp.set_material(i, lens[(c, phase)])
    for label, x, y, yaw in LINES:
        a = spawn(label, "SM_City_StopLine", x, y, 0.0, yaw)
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        comp.set_editor_property("cast_shadow", False)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    spawn(CABINET[0], "SM_City_SignalCabinet", CABINET[1], CABINET[2], PAVE_Z, CABINET[3])
    ok = les.save_current_level()
    unreal.log("%s %d poles, %d stop lines and the cabinet placed; saved %s" % (TAG, len(POLES), len(LINES), ok))


if not os.environ.get("TD_SIGNALS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
