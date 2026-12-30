"""THE DROP - breath that shows in the cold: its wisps and the two materials that Body/TDBreathMist puts on them.

/Game/TheDrop/Fx/T_TD_Breath_M     four wisps in one picture (export/breath, painted by a script)
/Game/TheDrop/Fx/M_TD_Breath       other people's: lit by what lights them, through the light volume of translucency
/Game/TheDrop/Fx/M_TD_Breath_Own   Eli's: before his eyes, in the light of his own lamp (the code says how bright: Light)
Both are thin: they fade where they touch something, and close to the eye.
"""
import os

import unreal

TAG = "[TD mist]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FX = "/Game/TheDrop/Fx"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def texture():
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(ROOT, "export", "breath", "T_TD_Breath_M.png")), ("destination_path", FX), ("destination_name", "T_TD_Breath_M"),
                 ("replace_existing", True), ("automated", True), ("save", True)):
        t.set_editor_property(k, v)
    tools.import_asset_tasks([t])
    tex = eal.load_asset(FX + "/T_TD_Breath_M")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    eal.save_loaded_asset(tex)
    return tex


def material(name, own, tex):
    path = FX + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, FX, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    if own:
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    else:
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    node = lambda cls, x, y: mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)

    def scalar(n, v, x, y):
        e = node("ScalarParameter", x, y)
        e.set_editor_property("parameter_name", n)
        e.set_editor_property("default_value", v)
        return e

    uv = node("Custom", -900, 0)
    uv.set_editor_property("code", "return (UV + float2(fmod(C, 2.0), floor(C / 2.0))) * 0.5;")
    uv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    ins = []
    for n in ("UV", "C"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    uv.set_editor_property("inputs", ins)
    ok = [mel.connect_material_expressions(node("TextureCoordinate", -1150, 0), "", uv, "UV"), mel.connect_material_expressions(scalar("Cell", 0.0, -1150, 120), "", uv, "C")]
    s = node("TextureSample", -650, 0)
    s.set_editor_property("texture", tex)
    s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    ok.append(mel.connect_material_expressions(uv, "", s, "UVs"))
    thin = node("Custom", -300, 150)
    thin.set_editor_property("code", "return saturate(T * A * %s * saturate((Z - 9.0) / 22.0));" % ("0.20" if own else "0.18"))                # three wisps lie over each other: with 0.34 they hid the face they came from
    thin.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ins = []
    for n in ("T", "A", "Z"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    thin.set_editor_property("inputs", ins)
    ok += [mel.connect_material_expressions(s, "R", thin, "T"), mel.connect_material_expressions(scalar("Alpha", 1.0, -650, 260), "", thin, "A"),
           mel.connect_material_expressions(node("PixelDepth", -650, 360), "", thin, "Z")]
    fade = node("DepthFade", -80, 150)
    fade.set_editor_property("fade_distance_default", 9.0)
    ok.append(mel.connect_material_expressions(thin, "", fade, "Opacity") or mel.connect_material_expressions(thin, "", fade, "InOpacity"))
    mel.connect_material_property(fade, "", unreal.MaterialProperty.MP_OPACITY)
    light = node("VectorParameter", -300, -160)
    light.set_editor_property("parameter_name", "Light")
    light.set_editor_property("default_value", unreal.LinearColor(0.86, 0.89, 0.92, 1.0))
    if own:
        mel.connect_material_property(light, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mel.connect_material_property(light, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(scalar("Rough", 1.0, -300, -40), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    unreal.log("%s %s made, links %s" % (TAG, name, ok))


t = texture()
material("M_TD_Breath", False, t)
material("M_TD_Breath_Own", True, t)
unreal.SystemLibrary.quit_editor()
