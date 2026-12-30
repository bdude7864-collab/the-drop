"""THE DROP - mission 4.2 "The Sump": Dr Lena Ward as a cave diver, and what Eli wears on his chest.

  q.ue("unreal/Python/td_ue_sump42_dive.py", tag="[TD dive42]", who="lead", timeout=1500, env={"TD_DIVE": "kit,head,loops"})      parts: kit, head, loops, chest, slate; without TD_DIVE all of them

From export/Lena/Dive (blender/clothes: lena_dive.py, lena_hood.py, neogloves.py, dive_harness.py; blender/cast/idle.py dive_*) into Characters/Lena/Kit and Characters/Lena/Anims:
SKM_Lena_Dive, SKM_Lena_Fins, SKM_Lena_LoopIn, SKM_Lena_LoopDown (all follow her body through a leader pose) and A_Lena_Fins, FinsStill, Trouble, Facing, Floats, KneelsBank.
From export/sump42 (blender/sump42/td_sump42_dive.py ...) into Props/Sump42: SM_Sump42_*. The pieces of her head are written in the frame of the bone they hang on: fixed to that bone with no offset
and no turn they sit right. Dive_Helmet, Dive_Mask, Dive_LoopIn, Dive_Reg: head. Dive_LoopDown: spine_05.

M_Sump42_Glass (slot Glass): Clear 0.05 how much of the glass one sees, Scratches 0.5, Fog 0 to 1 for a mask that has misted over. M_Sump42_Lamp (slots Lamp, Green, Amber, Red): Colour, On (0 dark, 1 lit),
Strength 8 how much light On means, Glow for whatever lies between.
SM_Sump42_Slate, slot Writing: MI_Sump42_Slate_Ends and MI_Sump42_Slate_Ours, in Props/Sump42 itself; texture Writing, scalar Faded.
"""
import os
import traceback

import unreal

TAG = "[TD dive42]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, WEAR = os.path.join(ROOT, "export", "sump42"), os.path.join(ROOT, "export", "Lena", "Dive")
KIT, ANIMS, DEST = "/Game/TheDrop/Characters/Lena/Kit", "/Game/TheDrop/Characters/Lena/Anims", "/Game/TheDrop/Props/Sump42"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
BUILT = "/Game/TheDrop/Characters/MetaHumans/Built"
SKEL = BUILT + "/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel"
CLOTH, HARD = "/Game/TheDrop/Characters/Fire/M_TD_FireKit", "/Game/TheDrop/Gear/Materials/M_TD_Gear"
WANT = [s for s in os.environ.get("TD_DIVE", "kit,head,loops,chest,slate").split(",") if s]
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal
LOOPS = ("Fins", "FinsStill", "Trouble", "Facing", "Floats", "KneelsBank")
THINGS = (("/Game/TheDrop/Props/Supplies41/SM_Supplies41_Reel", "hand_r", (-20.03, -0.54, 0.57), (-1.58, 1.81, 78.99)),                # bone, place (cm), pitch, yaw, roll
          ("/Game/TheDrop/Props/Supplies41/SM_Supplies41_Small", "spine_03", (-16.04, -3.19, -17.35), (2.52, 9.28, 180.0)))
LOOK = {"Lena_DryTop": 0.20, "Lena_DryLegs": 0.20, "Lena_DryBoots": 0.24, "Lena_DryHood": 0.20, "Lena_DryGloves": 0.22, "Lena_DiveWeb": 0.16}


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s: %s" % (k, str(e)[:160]))


def bring(path, folder, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=path, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if options:                                                                     # the old importer keeps the bones as they are
        unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        tools.import_asset_tasks([t])
    finally:
        if options:
            unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 1")
    x = eal.load_asset(folder + "/" + name)
    if x is None:
        raise RuntimeError("%s was not imported" % name)
    return x


def texture(folder, src, name, up=False, person=False):
    """up: painted with green up, Unreal wants it down."""
    kind = name.rsplit("_", 1)[-1]
    f, disk = os.path.join(src, name + ".png"), os.path.join(ROOT, "TheDrop", "Content", folder[len("/Game/"):], name + ".uasset")
    if os.path.exists(disk) and os.path.getmtime(disk) > os.path.getmtime(f) and os.environ.get("TD_TEXTURES") != "1":
        return eal.load_asset(folder + "/" + name)
    x = bring(f, folder, name)
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    group = (g.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind == "N" else g.TEXTUREGROUP_CHARACTER) if person else (g.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else g.TEXTUREGROUP_WORLD)
    props(x, srgb=kind not in ("N", "ORM"), compression_settings={"N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}.get(kind, c.TC_BC7 if not person else c.TC_DEFAULT), lod_group=group)
    if kind == "N" and up:
        props(x, flip_green_channel=True)
    eal.save_loaded_asset(x, False)
    return x


def instance(folder, name, parent, tx, numbers=(), colours=()):
    path = folder + "/" + name
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent)
    for k, t in tx.items():
        mel.set_material_instance_texture_parameter_value(i, k, t)
    for k, v in dict(numbers).items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in dict(colours).items():
        mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return i


def three(folder, src, stem, **k):
    return {p: texture(folder, src, "%s_%s" % (stem, s), **k) for p, s in (("BC", "BC"), ("ORM", "ORM"), ("Normal", "N"))}


def have(folder, stem):
    return {p: eal.load_asset("%s/%s_%s" % (folder, stem, s)) for p, s in (("BC", "BC"), ("ORM", "ORM"), ("Normal", "N"))}


def node(m, cls, x, y, **kw):
    n = mel.create_material_expression(m, getattr(E, "MaterialExpression" + cls), x, y)
    props(n, **kw)
    return n


def join(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        warn("no link to %s" % to)


def fresh(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    return m


def done(m):
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("%s: %d pixel instructions" % (m.get_name(), mel.get_statistics(m).num_pixel_shader_instructions))
    return m


def glass():
    """Clear glass that has been put down on rock often enough."""
    if eal.does_asset_exist(MATS + "/M_Sump42_Glass") and os.environ.get("TD_MASTER") != "1":
        return eal.load_asset(MATS + "/M_Sump42_Glass")
    m = fresh("M_Sump42_Glass")
    props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False, used_with_skeletal_mesh=True)
    t = node(m, "TextureSampleParameter2D", -900, 200, parameter_name="ORM", texture=eal.load_asset(TEX + "/T_Sump42_Dive_ORM"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    n = {k: node(m, "ScalarParameter", -900, 420 + 90 * i, parameter_name=k, default_value=v) for i, (k, v) in enumerate((("Clear", 0.05), ("Scratches", 0.5), ("Fog", 0.0)))}
    c = node(m, "Custom", -500, 200, code="float s = saturate((R - 0.13) * 2.4) * Scratches; return float4(lerp(float3(0.012, 0.016, 0.016) + 0.30 * s, float3(0.42, 0.45, 0.45), Fog), saturate(Clear + 0.55 * s + 0.50 * Fog));", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    ins = []
    for k in ("R", "Clear", "Scratches", "Fog"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    join(t, "G", c, "R")
    for k in n:
        join(n[k], "", c, k)
    P = unreal.MaterialProperty
    rgb, a = node(m, "ComponentMask", -250, 120, r=True, g=True, b=True, a=False), node(m, "ComponentMask", -250, 300, r=False, g=False, b=False, a=True)
    join(c, "", rgb, "")
    join(c, "", a, "")
    mel.connect_material_property(rgb, "", P.MP_BASE_COLOR)
    mel.connect_material_property(a, "", P.MP_OPACITY)
    r = node(m, "LinearInterpolate", -250, 480, const_a=0.07, const_b=0.60)
    join(n["Fog"], "", r, "Alpha")
    mel.connect_material_property(r, "", P.MP_ROUGHNESS)
    mel.connect_material_property(node(m, "Constant", -250, 600, r=0.5), "", P.MP_SPECULAR)
    return done(m)


def lamp():
    if eal.does_asset_exist(MATS + "/M_Sump42_Lamp") and os.environ.get("TD_MASTER") != "1":
        return eal.load_asset(MATS + "/M_Sump42_Lamp")
    m = fresh("M_Sump42_Lamp")
    P = unreal.MaterialProperty
    col, glow = node(m, "VectorParameter", -700, 200, parameter_name="Colour", default_value=unreal.LinearColor(1.0, 0.92, 0.78, 1)), node(m, "ScalarParameter", -700, 420, parameter_name="Glow", default_value=0.0)
    body = node(m, "VectorParameter", -700, 0, parameter_name="Body", default_value=unreal.LinearColor(0.30, 0.30, 0.28, 1))
    lit, much = node(m, "ScalarParameter", -700, 520, parameter_name="On", default_value=0.0), node(m, "ScalarParameter", -700, 620, parameter_name="Strength", default_value=8.0)
    y, z, x = node(m, "Multiply", -540, 560), node(m, "Add", -470, 440), node(m, "Multiply", -400, 300)
    join(lit, "", y, "A")
    join(much, "", y, "B")
    join(glow, "", z, "A")
    join(y, "", z, "B")
    join(col, "", x, "A")
    join(z, "", x, "B")
    mel.connect_material_property(body, "", P.MP_BASE_COLOR)
    mel.connect_material_property(x, "", P.MP_EMISSIVE_COLOR)
    mel.connect_material_property(node(m, "Constant", -400, 500, r=0.18), "", P.MP_ROUGHNESS)
    props(m, used_with_nanite=True, used_with_skeletal_mesh=True)
    return done(m)


def wear(mesh, mats, prop, slot, iface):
    slots = mesh.get_editor_property(prop)
    for i in range(len(slots)):
        k = slots[i]
        n = str(k.get_editor_property(slot)).split(".")[0]
        if n in mats:
            k.set_editor_property(iface, mats[n])
        else:
            warn("%s: nothing for its slot %s" % (mesh.get_name(), n))
        slots[i] = k
    mesh.set_editor_property(prop, slots)
    return [str(k.get_editor_property(slot)) for k in mesh.get_editor_property(prop)]


def garment(name, mats, folder=KIT, src=WEAR):
    ui = unreal.FbxImportUI()
    props(ui, import_materials=False, import_textures=False, create_physics_asset=False, automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, import_animations=False, skeleton=eal.load_asset(SKEL))
    props(ui.skeletal_mesh_import_data, import_morph_targets=False, update_skeleton_reference_pose=False, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    m = bring(os.path.join(src, name + ".fbx"), folder, name, ui)
    slots = wear(m, mats, "materials", "material_slot_name", "material_interface")
    ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    ed.regenerate_lod(m, 4, False, False)
    eal.save_loaded_asset(m, False)
    log("%s: slots %s, %d levels of detail" % (name, slots, ed.get_lod_count(m)))


def loop(name):
    ui = unreal.FbxImportUI()
    props(ui, import_materials=False, import_textures=False, create_physics_asset=False, automated_import_should_detect_type=False, import_mesh=False, import_as_skeletal=True,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, import_animations=True, skeleton=eal.load_asset(SKEL))
    props(ui.anim_sequence_import_data, import_bone_tracks=True, import_custom_attribute=False)
    s = bring(os.path.join(WEAR, name + ".fbx"), ANIMS, name, ui)
    props(s, retarget_source_asset=eal.load_asset(KIT + "/SKM_Lena_Dive"))          # whose bones it was made for
    eal.save_loaded_asset(s, False)
    log("%s: %.2f s" % (name, s.get_play_length()))


def thing(name, mats, nanite=True):
    old = eal.load_asset(DEST + "/" + name) if eal.does_asset_exist(DEST + "/" + name) else None
    if old is not None and any(str(k.get_editor_property("imported_material_slot_name")).split(".")[0] not in mats for k in old.get_editor_property("static_materials")):
        eal.delete_asset(DEST + "/" + name)                                         # an import over it would keep slots that are gone
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    m = bring(os.path.join(SRC, name + ".fbx"), DEST, name, ui)
    slots = wear(m, mats, "static_materials", "imported_material_slot_name", "material_interface")
    ns = m.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    m.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(m, False)
    b = m.get_bounding_box()
    log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (name, slots, m.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def bones():
    """Where the bones are that things hang on, as the engine has them: to be held against what blender/sump42 says."""
    try:
        pose = unreal.AnimPoseExtensions.get_reference_pose(eal.load_asset(SKEL))
        for n in ("head", "spine_05", "spine_03", "hand_r"):
            t = unreal.AnimPoseExtensions.get_ref_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD)
            log("bone %s: x axis %s, y axis %s" % (n, t.rotation.get_axis_x(), t.rotation.get_axis_y()))
    except Exception as e:  # noqa
        log("no reference pose: %s" % str(e)[:200])


def shine():
    """Every slot name of the hard pieces and what it wears."""
    tx = have(TEX, "T_Sump42_Dive")
    dive = instance(MATS, "MI_Sump42_Dive", eal.load_asset(HARD), tx)
    o = {"Dive": dive, "Glass": glass(), "Lamp": instance(MATS, "MI_Sump42_Lamp", lamp(), {})}
    return o


def chest(m):
    """What Eli sees of himself. One frame for all of it: the origin is the point between his eyes, x ahead, y to the right, z up."""
    cloth, hard = eal.load_asset(CLOTH), eal.load_asset(HARD)
    own = instance(MATS, "MI_Sump42_Chest", hard, three(TEX, SRC, "T_Sump42_Chest", up=True))
    mats = {"M_" + g: instance(MATS, "MI_Sump42_" + g, cloth, three(TEX, SRC, "T_" + g, person=True), {"WetAmount": 0.0, "Specular": 0.20}) for g in ("Eli_DryTop", "Eli_DryLegs")}
    mats["M_Lena_DiveWeb"], mats["M_Eli_Metal"] = eal.load_asset(KIT + "/MI_Lena_DiveWeb"), eal.load_asset("/Game/TheDrop/Characters/Eli/Kit/MI_Eli_Metal")
    mats["Chest"] = own                                                             # the seal in his collar
    thing("SM_Sump42_Chest_Suit", mats, False)
    on = {k: instance(MATS, "MI_Sump42_" + k, lamp(), {}, {"On": 0.0}, {"Colour": c, "Body": b}) for k, c, b in (
        ("Green", (0.05, 1.0, 0.12, 1), (0.030, 0.170, 0.050, 1)), ("Amber", (1.0, 0.36, 0.02, 1), (0.330, 0.150, 0.015, 1)), ("Red", (1.0, 0.035, 0.02, 1), (0.260, 0.018, 0.012, 1)))}
    slots = dict(on, Chest=own, Glass=glass())
    for n in ("Loop", "Handset", "Bottle", "Reg", "Reel"):
        thing("SM_Sump42_Chest_" + n, slots, n != "Handset")


def slate():
    """The slate's face has a material of its own, M_Sump42_Slate: what is written on it is the texture Writing (white on black, how much graphite), Faded 0 to 1 rubs it off."""
    hand = instance(MATS, "MI_Sump42_Hand", eal.load_asset(HARD), three(TEX, SRC, "T_Sump42_Hand", up=True))
    tx = three(TEX, SRC, "T_Sump42_Slate", up=True)
    words = {}
    for w in ("Ends", "Ours"):
        x = texture(TEX, SRC, "T_Sump42_Slate_" + w)
        props(x, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_GRAYSCALE)
        eal.save_loaded_asset(x, False)
        words[w] = x
    path = MATS + "/M_Sump42_Slate"
    if not eal.does_asset_exist(path) or os.environ.get("TD_MASTER") == "1":
        m = fresh("M_Sump42_Slate")
        P, T = unreal.MaterialProperty, unreal.MaterialSamplerType
        bc = node(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=tx["BC"], sampler_type=T.SAMPLERTYPE_COLOR)
        orm = node(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=tx["ORM"], sampler_type=T.SAMPLERTYPE_MASKS)
        n = node(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=tx["Normal"], sampler_type=T.SAMPLERTYPE_NORMAL)
        wr = node(m, "TextureSampleParameter2D", -900, 900, parameter_name="Writing", texture=words["Ends"], sampler_type=T.SAMPLERTYPE_LINEAR_GRAYSCALE)
        fade = node(m, "ScalarParameter", -900, 1150, parameter_name="Faded", default_value=0.0)
        c = node(m, "Custom", -500, 100, code="float w = saturate(W * 1.05) * 0.94 * (1.0 - 0.85 * Faded); return float4(lerp(C, float3(0.058, 0.058, 0.062), w), lerp(R, 0.66, w));", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4)
        ins = []
        for k in ("W", "C", "R", "Faded"):
            i = unreal.CustomInput()
            i.set_editor_property("input_name", k)
            ins.append(i)
        c.set_editor_property("inputs", ins)
        for a, pin, to in ((wr, "R", "W"), (bc, "RGB", "C"), (orm, "G", "R"), (fade, "", "Faded")):
            join(a, pin, c, to)
        rgb, a = node(m, "ComponentMask", -250, 100, r=True, g=True, b=True, a=False), node(m, "ComponentMask", -250, 300, r=False, g=False, b=False, a=True)
        join(c, "", rgb, "")
        join(c, "", a, "")
        mel.connect_material_property(rgb, "", P.MP_BASE_COLOR)
        mel.connect_material_property(a, "", P.MP_ROUGHNESS)
        mel.connect_material_property(n, "RGB", P.MP_NORMAL)
        mel.connect_material_property(orm, "R", P.MP_AMBIENT_OCCLUSION)
        props(m, used_with_nanite=True)
        done(m)
    base = eal.load_asset(path)
    ends = instance(DEST, "MI_Sump42_Slate_Ends", base, dict(tx, Writing=words["Ends"]))
    instance(DEST, "MI_Sump42_Slate_Ours", base, dict(tx, Writing=words["Ours"]))
    for n in ("Slate", "Marker"):
        thing("SM_Sump42_" + n, {"Hand": hand, "Writing": ends})


def main():
    hard = eal.load_asset(HARD)
    if any(k in WANT for k in ("kit", "head")):
        if "head" in WANT or not eal.does_asset_exist(TEX + "/T_Sump42_Dive_BC"):
            three(TEX, SRC, "T_Sump42_Dive", up=True)
    m = shine() if eal.does_asset_exist(TEX + "/T_Sump42_Dive_BC") else {}
    if "kit" in WANT:
        cloth = eal.load_asset(CLOTH)
        mats = {"M_" + g: instance(KIT, "MI_" + g, cloth, three(KIT, WEAR, "T_" + g, person=True), {"WetAmount": 0.0, "Specular": s}) for g, s in LOOK.items()}
        mats["M_Eli_Metal"] = eal.load_asset("/Game/TheDrop/Characters/Eli/Kit/MI_Eli_Metal")
        mats["M_Sump42_Dive"] = m["Dive"]
        mats["M_Supplies41_Set"] = instance(KIT, "MI_Lena_DiveSet", hard, have("/Game/TheDrop/Props/Supplies41/Textures", "T_Supplies41_Set"))
        for n in ("SKM_Lena_Dive", "SKM_Lena_Fins", "SKM_Lena_LoopIn", "SKM_Lena_LoopDown"):
            garment(n, mats)
        bones()
    if "head" in WANT:
        for n in ("Dive_Helmet", "Dive_Mask", "Dive_LoopIn", "Dive_LoopDown", "Dive_Reg"):
            thing("SM_Sump42_" + n, m, n != "Dive_Mask")
    if "loops" in WANT:
        for n in LOOPS:
            loop("A_Lena_" + n)
    if "chest" in WANT:
        chest(m)
    if "slate" in WANT:
        slate()
    for old in ("/SM_Sump42_Chest_Mask", "/Materials/MI_Sump42_Slate_Ends", "/Materials/MI_Sump42_Slate_Ours"):                              # names of the first try
        if eal.does_asset_exist(DEST + old):
            eal.delete_asset(DEST + old)
    if os.environ.get("TD_STAGE") == "1":
        import sys
        sys.path.insert(0, os.path.join(ROOT, "unreal", "Python"))
        import td_ue_sump42_stage as stage
        stage.build(log, THINGS)
    log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
