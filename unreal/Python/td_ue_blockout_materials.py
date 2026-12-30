# THE DROP - value-correct blockout materials for the Halloran Court kit, with depth wear.
# Console:  py "C:/THE_DROP/unreal/Python/td_ue_blockout_materials.py"
#
# The FBX import skips materials (Blender's procedural shaders don't export), so the kit renders in the
# engine's white default material and the exposure blows out. Until the baked texture sets arrive (M1), each kit material
# gets a physically plausible colour, roughness and metalness, plus the game's core rule: surfaces get
# darker and rougher the deeper they sit below the street (world Z = 0), fully worn at the -650 m floor.
import unreal

TAG = "[TD blockout]"
FLOOR_CM = 65000.0
# name: (linear base colour, roughness, metallic)
LOOKS = {
    "M_HC_Brick": ((0.22, 0.075, 0.05), 0.85, 0.0),
    "M_HC_Concrete": ((0.30, 0.29, 0.27), 0.80, 0.0),
    "M_HC_Plaster": ((0.55, 0.52, 0.47), 0.90, 0.0),
    "M_HC_FramePaint": ((0.60, 0.58, 0.52), 0.50, 0.0),
    "M_HC_SteelPaint": ((0.05, 0.05, 0.05), 0.45, 0.0),
    "M_HC_Rebar": ((0.18, 0.08, 0.04), 0.75, 0.3),
    "M_HC_FoundationSoiled": ((0.20, 0.17, 0.13), 0.90, 0.0),
    "M_HC_BrokenCore": ((0.33, 0.31, 0.28), 0.95, 0.0),
    "M_HC_Glass": ((0.02, 0.025, 0.03), 0.05, 0.0),
    "M_REF_Asphalt": ((0.05, 0.05, 0.05), 0.90, 0.0),
    "M_REF_Soil": ((0.15, 0.11, 0.08), 1.00, 0.0),
}
GRIME = (0.045, 0.038, 0.03)   # what everything trends toward at the floor

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def const3(mat, rgb, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def const1(mat, v, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def build(mat, base, rough, metal):
    mel.delete_all_material_expressions(mat)
    # depth 0..1: 0 at the street, 1 at the floor
    wpos = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1200, 300)
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1000, 300)
    for ch, on in (("r", False), ("g", False), ("b", True), ("a", False)):
        mask.set_editor_property(ch, on)
    scale = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -800, 300)
    scale.set_editor_property("const_b", -1.0 / FLOOR_CM)
    depth = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -600, 300)
    ok = mel.connect_material_expressions(wpos, "", mask, "")
    ok = mel.connect_material_expressions(mask, "", scale, "A") and ok
    ok = mel.connect_material_expressions(scale, "", depth, "") and ok
    # wear: blend 70% of the way to grime at the floor
    wear = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 300)
    wear.set_editor_property("const_b", 0.7)
    ok = mel.connect_material_expressions(depth, "", wear, "A") and ok

    col = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -200, -100)
    ok = mel.connect_material_expressions(const3(mat, base, -500, -200), "", col, "A") and ok
    ok = mel.connect_material_expressions(const3(mat, GRIME, -500, -50), "", col, "B") and ok
    ok = mel.connect_material_expressions(wear, "", col, "Alpha") and ok
    mel.connect_material_property(col, "", MP.MP_BASE_COLOR)

    r = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -200, 120)
    ok = mel.connect_material_expressions(const1(mat, rough, -500, 100), "", r, "A") and ok
    ok = mel.connect_material_expressions(const1(mat, min(1.0, rough + 0.15), -500, 180), "", r, "B") and ok
    ok = mel.connect_material_expressions(depth, "", r, "Alpha") and ok
    mel.connect_material_property(r, "", MP.MP_ROUGHNESS)
    if metal > 0.0:
        mel.connect_material_property(const1(mat, metal, -200, 260), "", MP.MP_METALLIC)
    mel.recompile_material(mat)
    return ok


MAT_DIR = "/Game/TheDrop/Materials/HC"
tools = unreal.AssetToolsHelpers.get_asset_tools()
materials = {}
for name, (base, rough, metal) in sorted(LOOKS.items()):
    path = MAT_DIR + "/" + name
    tex = {"M_REF_Asphalt": "T_HC_Asphalt"}.get(name, "T_" + name[2:])   # as TEX_BASE in td_ue_textured_materials.py
    if eal.does_asset_exist("/Game/TheDrop/Textures/HC/%s_BC" % tex):
        # baked texture set exists: td_ue_textured_materials.py owns this material, don't flatten it
        materials[name] = eal.load_asset(path)
        continue
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    wired = build(mat, base, rough, metal)
    eal.save_asset(path)
    materials[name] = mat
    if not wired:
        unreal.log_warning("%s %s: some nodes did not connect" % (TAG, name))

# Put them on every kit mesh whose material slot carries the Blender material's name.
assigned, unmatched = 0, set()
for asset_path in eal.list_assets("/Game/TheDrop", recursive=True, include_folder=False):
    mesh = eal.load_asset(asset_path.split(".")[0])
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    changed = False
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        key = next((k for k in LOOKS if slot_name == k or slot_name.startswith(k + "_") or slot_name.startswith(k + ".")), None)
        if key is None:
            unmatched.add(slot_name)
            continue
        if mesh.get_material(i) != materials[key]:
            mesh.set_material(i, materials[key])
            changed = True
            assigned += 1
    if changed:
        eal.save_asset(asset_path.split(".")[0])
unreal.log("%s %d materials built in %s, %d mesh slots assigned; slots left as they were: %s"
           % (TAG, len(materials), MAT_DIR, assigned, ", ".join(sorted(unmatched)) or "none"))

# The street plane in the Halloran Court level is an engine plane with the white basic-shape material; make it asphalt.
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if world is not None and "HalloranCourt" in world.get_name():
    fixed = 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            m = comp.get_material(0)
            if m is not None and m.get_name() == "BasicShapeMaterial":
                comp.set_material(0, materials["M_REF_Asphalt"])
                fixed += 1
    if fixed:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("%s street surfaces set to asphalt: %d" % (TAG, fixed))
# Shader compiles can mark materials dirty again (usage flags); save everything that changed.
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
