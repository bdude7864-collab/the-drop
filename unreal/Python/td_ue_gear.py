"""THE DROP - the rope gear you see in first person: hand ascender, descender, chest ascender.

Imports export/Gear/SM_Gear_*.fbx and their textures (made by blender/rope_gear) into /Game/TheDrop/Gear, with one material and one
instance each. Run it headless with the project closed, like the others in this folder:

  q.ue("unreal/Python/td_ue_gear.py", tag="[TD gear]", who="lead", timeout=900)
"""
import os

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Gear")
DEST = "/Game/TheDrop/Gear"
MATS = DEST + "/Materials"
MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
PIECES = ("HandAscender", "Descender", "Croll")
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S = unreal.MaterialProperty, unreal.MaterialSamplerType


def log(m):
    unreal.log("[TD gear] " + m)


def bring_in(name, ext, options=None):
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, name + ext)), ("destination_path", DEST if ext == ".fbx" else MATS), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property("options", options)
    tools.import_asset_tasks([t])
    return eal.load_asset((DEST if ext == ".fbx" else MATS) + "/" + name)


def texture(name, kind):
    if os.environ.get("TD_ONLY") == "materials" and eal.does_asset_exist(MATS + "/" + name):      # brought in a second time over themselves they took the editor down
        return eal.load_asset(MATS + "/" + name)
    t = bring_in(name, ".png")
    c = unreal.TextureCompressionSettings
    for k, v in (("srgb", kind == "BC"), ("compression_settings", {"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[kind]), ("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD)):
        t.set_editor_property(k, v)
    eal.save_loaded_asset(t, False)
    return t


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def custom(m, x, y, code, out, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=out)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        if not mel.connect_material_expressions(node, pin, c, n):
            unreal.log_error("[TD gear] no link to " + n)
    return c


# what the three nodes of the material do, by how each of them begins
CODE = {"return C": "return C * lerp(1.0, 0.62 / (1.0 + 0.9 * dot(C, 0.333)), O.b) * lerp(1.0, lerp(0.62, 0.95, O.b), saturate(W));   // the palest alloy is a dull grey: a karabiner in the beam was flat white",
        "float r": "float r = 0.45 + 0.52 * O.g; return lerp(r, max(r * 0.70, 0.36), saturate(W) * 0.8);   // rubbed, dusty metal: no mirror for the head lamp",
        "return 0": "return 0.30 * O.b;   // years of dust and rubbed anodising: bare metal would throw the head lamp straight back"}


def parent(first):
    """Worn metal, plastic and rubber in one: what is what stands in the textures. Rain leaves it darker where it is dirty, and shiny."""
    path = MATS + "/M_TD_Gear"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        nodes = [e for e in mel.get_material_expressions(m) if isinstance(e, unreal.MaterialExpressionCustom)]
        if os.environ.get("TD_ONLY") == "materials" and len(nodes) == len(CODE):
            # the game's classes load this material when the editor starts, and what is there from the start can not lose a node: the editor
            # goes down. What the nodes say can change
            for e in nodes:
                e.set_editor_property("code", next(v for k, v in CODE.items() if e.get_editor_property("code").startswith(k)))
            mel.recompile_material(m)
            log("M_TD_Gear: saved %s, what its nodes do is new" % eal.save_loaded_asset(m, False))
            return m
        for e in list(mel.get_material_expressions(m)):
            mel.delete_material_expression(m, e)
    else:
        m = tools.create_asset("M_TD_Gear", MATS, unreal.Material, unreal.MaterialFactoryNew())
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    w = ex(m, "CollectionParameter", -900, 900, collection=eal.load_asset(MPC), parameter_name="Wetness")
    f1, f3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    for node, pin, prop in ((custom(m, -400, 0, CODE["return C"], f3, C=(bc, "RGB"), O=(orm, "RGB"), W=(w, "")), "", P.MP_BASE_COLOR),
                            (custom(m, -400, 200, CODE["float r"], f1, O=(orm, "RGB"), W=(w, "")), "", P.MP_ROUGHNESS),
                            (custom(m, -400, 400, CODE["return 0"], f1, O=(orm, "RGB")), "", P.MP_METALLIC), (orm, "R", P.MP_AMBIENT_OCCLUSION), (n, "RGB", P.MP_NORMAL)):
        if not mel.connect_material_property(node, pin, prop):
            unreal.log_error("[TD gear] cannot wire %s" % prop)
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("M_TD_Gear: %d pixel instructions, %d samplers" % (st.num_pixel_shader_instructions, st.num_samplers))
    return m


def mesh(name, mat):
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    s = bring_in(name, ".fbx", ui)
    slots = [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("static_materials")]
    for i in range(len(slots)):
        s.set_material(i, mat)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: slots %s, wears %s, %d triangles, from %s to %s" % (name, slots, [m.get_name() for m in [s.get_material(i) for i in range(len(slots))]], s.get_num_triangles(0), b.min, b.max))


def main():
    tex = {n: {k: texture("T_Gear_%s_%s" % (n, k), k) for k in ("BC", "N", "ORM")} for n in PIECES}
    m = parent(tex[PIECES[0]])
    for n in PIECES:
        path = MATS + "/MI_Gear_" + n
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Gear_" + n, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        for k, p in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, p, tex[n][k])
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        if os.environ.get("TD_ONLY") != "materials":
            mesh("SM_Gear_" + n, i)
    log("done")


try:
    main()
finally:
    unreal.SystemLibrary.quit_editor()
