"""THE DROP - what Mr Okafor has on him besides his clothes: the torch for his right fist and his reading glasses.

  q.ue("unreal/Python/td_ue_okafor_props.py", tag="[TD oprop]", who="people", level=False, env={"TD_WHAT": "torch,glasses"}, timeout=900)

torch: export/Okafor/Props/SM_Okafor_Torch.fbx (blender/props/okafor_torch.py) to /Game/TheDrop/Props/Shop/SM_Okafor_Torch. Its beam goes along +X and the origin is where the fist holds
it; the lens is a material of its own (M_Okafor_TorchLens, parameter Glow, 0 is off). The script logs its place on the bone hand_r, worked out from the hand at rest.
glasses: export/Okafor/Kit/SM_Okafor_Glasses.fbx (blender/cast/okafor_glasses.py) to /Game/TheDrop/Characters/Okafor/Kit, modelled where they sit: ATDPerson's Helmet.
glove: export/Joyce/Kit/SM_Joyce_Glove.fbx (blender/clothes/joyce_glove.py) to /Game/TheDrop/Props/Shop/SM_Joyce_Glove, her right one, empty, its palm down.
hair: his moustache and brows stay single hairs at every distance (in Built/Okafor/BP_Okafor, which is not in git).
"""
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_people as people  # noqa: E402

KIT, SHOP = "/Game/TheDrop/Characters/Okafor/Kit", "/Game/TheDrop/Props/Shop"
SRC = os.path.join(people.ROOT, "export", "Okafor")
GLOW = 90.0      # of the torch's lens while it burns
CLEAR = 0.035    # how rough the glass of his spectacles is: at 0.1 a lamp beside the eye laid a milky veil over it
eal, mel, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty


def log(m):
    unreal.log("[TD oprop] " + str(m))


def textures(folder, src, name):
    return {k: people.texture(folder, os.path.join(src, "T_%s_%s.png" % (name, k)), "T_%s_%s" % (name, k)) for k in ("BC", "N", "ORM")}


def fresh(folder, name):
    """The material if it is there already, or a new one and True."""
    if eal.does_asset_exist(folder + "/" + name):
        return eal.load_asset(folder + "/" + name), False
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew()), True


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def lens_of_the_torch():
    m, new = fresh(SHOP, "M_Okafor_TorchLens")
    if not new:
        for e in mel.get_material_expressions(m):
            if isinstance(e, unreal.MaterialExpressionScalarParameter) and e.get_editor_property("default_value") != GLOW:
                e.set_editor_property("default_value", GLOW)
                mel.recompile_material(m)
                eal.save_loaded_asset(m, False)
        return m
    uv, glow = ex(m, "TextureCoordinate", -900, 0), ex(m, "ScalarParameter", -900, 200, parameter_name="Glow", default_value=GLOW)
    c = ex(m, "Custom", -600, 0, code="float r = length(UV - 0.5) * 2; float ring = 0.92 + 0.08 * sin(r * 60.0); return float3(1.0, 0.80, 0.52) * G * ring * (0.95 * exp(-r * r * 16.0) + 0.16 * exp(-r * r * 3.0) + 0.035);",
           output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for n in ("UV", "G"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        pins.append(i)
    c.set_editor_property("inputs", pins)
    assert mel.connect_material_expressions(uv, "", c, "UV") and mel.connect_material_expressions(glow, "", c, "G")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(ex(m, "Constant3Vector", -300, 200, constant=unreal.LinearColor(0.30, 0.29, 0.27, 1.0)), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(ex(m, "Constant", -300, 400, r=0.22), "", MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def lens_of_the_glasses():
    m, new = fresh(KIT, "M_Okafor_Lens")
    if not new:
        r = mel.get_material_property_input_node(m, MP.MP_ROUGHNESS)
        if abs(r.get_editor_property("r") - CLEAR) > 0.0001:
            r.set_editor_property("r", CLEAR)
            mel.recompile_material(m)
            log("glass %.3f, saved %s" % (CLEAR, eal.save_loaded_asset(m, False)))
        return m
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property("two_sided", False)
    f = ex(m, "Fresnel", -700, 200, exponent=4.0, base_reflect_fraction=0.04)
    o = ex(m, "Custom", -450, 200, code="return lerp(0.035, 0.34, saturate(F));", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    i = unreal.CustomInput()
    i.set_editor_property("input_name", "F")
    o.set_editor_property("inputs", [i])
    assert mel.connect_material_expressions(f, "", o, "F")
    mel.connect_material_property(o, "", MP.MP_OPACITY)
    mel.connect_material_property(ex(m, "Constant3Vector", -300, 0, constant=unreal.LinearColor(0.010, 0.011, 0.012, 1.0)), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(ex(m, "Constant", -300, 400, r=CLEAR), "", MP.MP_ROUGHNESS)
    mel.connect_material_property(ex(m, "Constant", -300, 500, r=0.75), "", MP.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def torch():
    src = os.path.join(SRC, "Props")
    cloth = eal.load_asset(people.DEST + "/M_TD_FireKit")
    mats = {"M_Okafor_Torch": people.instance(SHOP, "MI_Okafor_Torch", cloth, textures(SHOP, src, "Okafor_Torch"), Specular=0.40, WetAmount=0.10), "M_Okafor_TorchLens": lens_of_the_torch()}
    people.hat(SHOP, src, "SM_Okafor_Torch", mats, True)
    held()


def held():
    """Where the torch hangs on the bone: from its place in the hand at rest (Blender's metres, y backwards) to the bone's own frame."""
    h = json.load(open(os.path.join(SRC, "Props", "okafor_torch_hold.json"), encoding="utf-8"))["hold"]
    v = lambda c, k=1.0: unreal.Vector(h[0][c] * k, -h[1][c] * k, h[2][c] * k)
    at = unreal.Transform(location=v(3, 100.0), rotation=unreal.MathLibrary.make_rot_from_xz(v(0), v(2)))
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, 0))
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset(KIT + "/SKM_Okafor_Kit"))
    bone = c.get_socket_transform("hand_r", unreal.RelativeTransformSpace.RTS_COMPONENT)
    r = unreal.MathLibrary.make_relative_transform(at, bone)
    e = r.rotation.rotator()
    log("hand_r at rest %s; the torch on it: location (%.2f, %.2f, %.2f), rotator pitch %.2f yaw %.2f roll %.2f; its light comes out 10.7 cm along +X"
        % (bone.translation, r.translation.x, r.translation.y, r.translation.z, e.pitch, e.yaw, e.roll))
    json.dump({"location": [r.translation.x, r.translation.y, r.translation.z], "pitch_yaw_roll": [e.pitch, e.yaw, e.roll], "light_along_x": 10.7},
              open(os.path.join(people.ROOT, "review", "q", "okafor_torch.json"), "w"))
    unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(a)


def glasses():
    src = os.path.join(SRC, "Kit")
    cloth = eal.load_asset(people.DEST + "/M_TD_FireKit")
    mats = {"M_Okafor_Glasses": people.instance(KIT, "MI_Okafor_Glasses", cloth, textures(KIT, src, "Okafor_Glasses"), Specular=0.46, WetAmount=0.0, RoughBase=0.06), "M_Okafor_Lens": lens_of_the_glasses()}
    people.hat(KIT, src, "SM_Okafor_Glasses", mats)


def glove():
    """Joyce's other glove, the one in the box: her kit has its textures and its material already (td_ue_people.py, TD_NAMES=Joyce)."""
    people.hat(SHOP, os.path.join(people.ROOT, "export", "Joyce", "Kit"), "SM_Joyce_Glove", {"M_Joyce_Glove": eal.load_asset("/Game/TheDrop/Characters/Joyce/Kit/MI_Joyce_Glove")}, True)


def hair():
    """White hair on dark skin: from three metres on a MetaHuman wears cards and then a solid shell for its brows and moustache, which on him are white blobs that glow in the
    dark. His brows and his moustache stay single hairs at every distance, and his hair never becomes a shell. Run it again after td_ue_mh_build.py has built him anew."""
    path = people.BUILT + "/Okafor/BP_Okafor"
    bp = eal.load_asset(path)
    lib, data = unreal.SubobjectDataBlueprintFunctionLibrary, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    for h in data.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_object(lib.get_data(h))
        if isinstance(o, unreal.LODSyncComponent):
            m = o.get_editor_property("custom_lod_mapping")
            log("before: %s" % {str(k): list(v.get_editor_property("mapping")) for k, v in m.items()})
            for k in list(m.keys()):
                d = unreal.LODMappingData()
                d.set_editor_property("mapping", [1, 3, 4, 4] if str(k) == "Hair" else [1, 1, 1, 1])
                m[k] = d
            o.set_editor_property("custom_lod_mapping", m)
            log("now: %s" % {str(k): list(v.get_editor_property("mapping")) for k, v in o.get_editor_property("custom_lod_mapping").items()})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    log("saved %s" % eal.save_loaded_asset(bp, False))


if __name__ == "__main__":
    try:
        for what in os.environ.get("TD_WHAT", "torch,glasses").split(","):
            {"lens": lens_of_the_torch, "torch": torch, "held": held, "glasses": glasses, "clear": lens_of_the_glasses, "glove": glove, "hair": hair}[what]()
        log("done")
    except Exception:
        unreal.log_error("[TD oprop] FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
