"""THE DROP - a lamp behind a lot of mud, for mission 4.4: M_Storm44_Smudge, what he swims at, and M_Storm44_Glow, the same from above on the water.

  q.ue("unreal/Python/td_ue_storm_look.py", tag="[TD storm look]", who="lead", timeout=600)

Both are additive, soft and uneven like silt that drifts through a light; Bright is set by ATDMissionStorm (scene light, before exposure).
"""
import traceback

import unreal

TAG, DIR = "[TD storm look]", "/Game/TheDrop/Props/Storm44"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
X = unreal

SOFT = r"""
struct TDStorm44
{
    // whole numbers: with fractions the compiler gives the two sides of a cell's edge different values, and the glow was cut off by a straight line
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
};
TDStorm44 W;
float2 M = (UV - 0.5) * 2.0;
float2 Push = float2(W.N(M * 2.1 + float2(0.23, 0.11) * Time), W.N(M * 2.1 + 9.0 - float2(0.17, 0.21) * Time)) - 0.5;
float R = length(M + 0.34 * Push);
float Soft = exp(-R * R * 5.2) + 0.55 * exp(-R * R * 34.0);
float Silt = 0.62 + 0.76 * W.N(M * 3.4 + float2(0.31, -0.19) * Time) * W.N(M * 6.8 - float2(0.12, 0.27) * Time);
return Bright * Soft * Silt * smoothstep(1.0, 0.72, length(M)) * lerp(float3(1.0, 0.50, 0.15), float3(1.0, 0.33, 0.07), saturate(R));
"""


def make(name, over):
    path = DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, DIR, X.Material, X.MaterialFactoryNew())
    for k, v in dict(blend_mode=X.BlendMode.BLEND_ADDITIVE, shading_model=X.MaterialShadingModel.MSM_UNLIT, two_sided=True, disable_depth_test=over, enable_responsive_aa=True).items():
        m.set_editor_property(k, v)
    n = mel.create_material_expression(m, X.MaterialExpressionCustom, -300, 0)
    n.set_editor_property("code", SOFT)
    n.set_editor_property("output_type", X.CustomMaterialOutputType.CMOT_FLOAT3)
    ways = []
    for k in ("UV", "Time", "Bright"):
        i = X.CustomInput()
        i.set_editor_property("input_name", k)
        ways.append(i)
    n.set_editor_property("inputs", ways)
    b = mel.create_material_expression(m, X.MaterialExpressionScalarParameter, -700, 200)
    b.set_editor_property("parameter_name", "Bright")
    b.set_editor_property("default_value", 6.0)
    for k, src in (("UV", mel.create_material_expression(m, X.MaterialExpressionTextureCoordinate, -700, 0)), ("Time", mel.create_material_expression(m, X.MaterialExpressionTime, -700, 100)), ("Bright", b)):
        if not mel.connect_material_expressions(src, "", n, k):
            raise RuntimeError(k)
    mel.connect_material_property(n, "", X.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


try:
    make("M_Storm44_Smudge", True)
    make("M_Storm44_Glow", False)
    unreal.log("%s made both" % TAG)
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
unreal.SystemLibrary.quit_editor()
