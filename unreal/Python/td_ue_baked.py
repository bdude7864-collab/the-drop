"""THE DROP - the props with their baked textures, in Unreal (after blender/td_bake_props.py).

Run headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="...td_ue_baked.py" -unattended
(the set comes from the TD_BAKED_SET environment variable: camp, pistol, lights, radio or l2; default camp)

  export/Baked/<Set>/T_<mesh>_{BC,ORM,N}.png -> <folder>/Textures/   (ORM and N linear; N flipped to DirectX)
  export/Baked/<Set>/<mesh>.fbx              -> <folder>/<mesh>       (over the flat-colour mesh: same asset path)
  /Game/TheDrop/Materials/M_TD_Baked         one master: BaseColor, ORM (R occlusion, G roughness, B metallic), Normal
  <folder>/Materials/MI_<mesh>               its instance with the mesh's textures

The glowing slots (M_TD_Camp_Glass, M_TD_Pistol_Dot, the lenses) keep the material assets they already had, so
the game still finds and lights them by name.
"""
import os

import unreal

TAG = "[TD baked]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SETS = {
    "camp": ("Camp", "/Game/TheDrop/Props/Camp", ("SM_TD_Camp_KitBag", "SM_TD_Camp_Lantern", "SM_TD_Camp_Workbench"),
             {"SM_TD_Camp_KitBag", "SM_TD_Camp_Workbench"}),
    "stove": ("Stove", "/Game/TheDrop/Props/Camp", ("SM_TD_Camp_Stove",), set()),          # run td_ue_camp_stove.py: it makes the flame first
    "roofbox": ("RoofBox", "/Game/TheDrop/Props/FireEngineGB", ("SM_TD_RoofBox",), {"SM_TD_RoofBox"}),
    "pistol": ("Pistol", "/Game/TheDrop/Gear/Pistol", ("SM_TD_Pistol", "SM_TD_Pistol_Slide", "SM_TD_Pistol_Mag"), set()),
    "lights": ("Lights", "/Game/TheDrop/Props/Lights", ("SM_TD_Light_RedFlare", "SM_TD_Light_Lure", "SM_TD_Light_RescueFlare"),
               {"SM_TD_Light_RedFlare", "SM_TD_Light_Lure", "SM_TD_Light_RescueFlare"}),
    "radio": ("Radio", "/Game/TheDrop/Props/Radio", ("SM_TD_Radio_Relay", "SM_TD_Radio_Base"), set()),
    # Layer 2's props: their collision is the mesh itself (complex as simple), as td_ue_dalton.py imports them
    "l2": ("L2", "/Game/TheDrop/Environment/L2", ("SM_L2_WorkLight", "SM_L2_Generator", "SM_L2_Holdall", "SM_L2_Chair",
                                                  "SM_L2_CoolBox", "SM_L2_BoltCutters", "SM_L2_Signal", "SM_L2_Bus"), set()),
}
COMPLEX = {"l2"}
MASTER = "/Game/TheDrop/Materials/M_TD_Baked"
CVAR = "Interchange.FeatureFlags.Import.FBX"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def task(filename, dest, name, options=None):
    t = unreal.AssetImportTask()
    t.filename = filename
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    if options is not None:
        t.options = options
    tools.import_asset_tasks([t])
    path = dest + "/" + name
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def texture(png, dest, kind):
    name = os.path.splitext(os.path.basename(png))[0]
    tex = task(png, dest, name)
    if tex is None:
        unreal.log_warning("%s %s didn't import" % (TAG, png))
        return None
    if kind == "N":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", True)        # Blender bakes OpenGL (+Y), Unreal wants DirectX
    elif kind == "ORM":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex)
    return tex


def master(defaults):
    if eal.does_asset_exist(MASTER):
        return eal.load_asset(MASTER)                       # delete it to have it rebuilt
    folder, name = MASTER.rsplit("/", 1)
    mat = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    def param(pname, sampler, tex, y):
        e = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -600, y)
        e.set_editor_property("parameter_name", pname)
        e.set_editor_property("sampler_type", sampler)
        e.set_editor_property("texture", tex)
        return e
    bc = param("BaseColor", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, defaults["BC"], -300)
    orm = param("ORM", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, defaults["ORM"], 0)
    nrm = param("Normal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, defaults["N"], 300)
    mel.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    done.append("M_TD_Baked")
    return mat


def instance(name, folder, parent, tex):
    path = folder + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for pname, kind in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
        mel.set_material_instance_texture_parameter_value(mi, pname, tex[kind])
    eal.save_loaded_asset(mi)
    return mi


def mesh_options(collides):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("auto_generate_collision", collides), ("generate_lightmap_u_vs", False), ("build_nanite", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    return ui


def main():
    which = os.environ.get("TD_BAKED_SET", "camp").lower()
    sub, folder, meshes, colliding = SETS[which]
    src = os.path.join(ROOT, "export", "Baked", sub)
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    parent = None
    for name in meshes:
        fbx = os.path.join(src, name + ".fbx")
        if not os.path.exists(fbx):
            unreal.log_warning("%s %s is missing: run blender/td_bake_props.py --set %s" % (TAG, fbx, which))
            continue
        tex = {k: texture(os.path.join(src, "T_%s_%s.png" % (name, k)), folder + "/Textures", k) for k in ("BC", "ORM", "N")}
        if any(v is None for v in tex.values()):
            continue
        parent = parent or master(tex)
        mi = instance("MI_" + name, folder + "/Materials", parent, tex)
        # a fresh import, not a reimport: a reimport keeps the old mesh's material slots, and the baked mesh has
        # one slot (plus its glow slots) where the flat one had several. Same path, so the C++ that loads it is unchanged.
        if eal.does_asset_exist(folder + "/" + name):
            eal.delete_asset(folder + "/" + name)
        mesh = task(fbx, folder, name, mesh_options(name in colliding))
        if mesh is None:
            unreal.log_warning("%s %s didn't import" % (TAG, name))
            continue
        slots = []
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            sname = str(slot.get_editor_property("material_slot_name"))
            if sname.endswith("_Baked"):
                mat = mi
            else:
                own = folder + "/Materials/" + sname
                mat = eal.load_asset(own) if eal.does_asset_exist(own) else None
            if mat is not None:
                mesh.set_material(i, mat)
            slots.append("%s=%s" % (sname, mat.get_name() if mat else "?"))
        if which in COMPLEX:
            mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(mesh)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        done.append("%s: %s; %.1f x %.1f x %.1f cm" % (name, ", ".join(slots), size.x, size.y, size.z))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))


main()
unreal.log("%s %s" % (TAG, "; ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
