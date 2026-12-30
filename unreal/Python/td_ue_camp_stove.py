"""THE DROP - the camp's gas stove in Unreal: its flame, then the baked mesh (after blender/td_bake_props.py --set stove).

M_TD_Camp_Flame: small blue flames, light added to what is behind them, brighter along their middle, never quite still.
Everything else is unreal/Python/td_ue_baked.py with the set "stove". Camp/TDCamp puts the stove beside the kit bag.
"""
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = "/Game/TheDrop/Props/Camp/Materials"
NAME = "M_TD_Camp_Flame"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def flame():
    if eal.does_asset_exist(FOLDER + "/" + NAME):
        return
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    node = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    code = node(unreal.MaterialExpressionCustom, -400, 0)
    code.set_editor_property("code", "float up = saturate((P.z - 1.5) / 1.9);\n"
                             "float core = pow(saturate(1.0 - F), 1.6);\n"
                             "float flick = 0.86 + 0.14 * sin(T * 31.0 + P.x * 9.0) * sin(T * 47.0 + P.y * 11.0);\n"
                             "float3 low = float3(0.05, 0.30, 1.0), high = float3(0.10, 0.10, 0.75);\n"
                             "return lerp(low, high, up) * core * lerp(1.0, 0.25, up) * flick * 7.0;")
    code.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    names = []
    for n in ("P", "F", "T"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        names.append(i)
    code.set_editor_property("inputs", names)
    here = node(unreal.MaterialExpressionWorldPosition, -900, -100)
    base = node(unreal.MaterialExpressionObjectPositionWS, -900, 40)
    sub = node(unreal.MaterialExpressionSubtract, -700, -60)
    mel.connect_material_expressions(here, "", sub, "A")
    mel.connect_material_expressions(base, "", sub, "B")
    ok = [mel.connect_material_expressions(sub, "", code, "P"),
          mel.connect_material_expressions(node(unreal.MaterialExpressionFresnel, -700, 120), "", code, "F"),
          mel.connect_material_expressions(node(unreal.MaterialExpressionTime, -700, 260), "", code, "T")]
    mel.connect_material_property(code, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    unreal.log("[TD stove] flame made, inputs %s" % ok)


flame()
os.environ["TD_BAKED_SET"] = "stove"
path = os.path.join(HERE, "td_ue_baked.py")
exec(compile(open(path, encoding="utf8").read(), path, "exec"), {"__file__": path, "__name__": "__main__"})
