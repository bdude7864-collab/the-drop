"""THE DROP - M_L2_Ripple: the ring a wading step sends across still water (World/TDWadeZone spawns them).

A translucent, lit, glassy plane that is only there in a ring: the ring's slope bends the surface normal, so it shows
the way real ripples do at night, as the head lamp's highlight sliding round it. The ring grows and dies with the
instance's Age (0..1). Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_l2_ripple.py -unattended
"""
import unreal

TAG = "[TD ripple]"
PATH = "/Game/TheDrop/Environment/L2/Materials"
NAME = "M_L2_Ripple"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

# One ring is a short packet of crests that runs out from the step, spreads and dies away. The
# packet sits at radius R (UV units: the plane's half-width is 1), its crests a little apart.
_PACKET = r"""
float2 p = UV * 2.0 - 1.0;
float d = length(p);
float R = 0.12 + 0.82 * Age;
float s = (d - R) / (0.08 + 0.10 * Age);
float fade = (1.0 - Age) * (1.0 - Age);
float env = exp(-s * s) * fade * saturate((1.0 - d) * 8.0) * saturate(d * 5.0);
float ph = (d - R) / (0.05 + 0.03 * Age) * 6.2832;
"""

RING = _PACKET + r"""
float slope = env * cos(ph);
float2 dir = d > 1e-4 ? p / d : float2(0.0, 0.0);
return normalize(float3(-dir * slope, 1.0));
"""

# Alpha composite: what the crests reflect is added at full strength, the opacity only dims the
# water under them a little in the troughs.
MASK = _PACKET + r"""
return env * (0.35 + 0.25 * sin(ph));
"""

# Alpha composite adds the surface's own light wherever it is drawn, so the reflection is kept to
# the rings; between them the plane adds nothing and its square never shows.
SPEC = _PACKET + r"""
return saturate(env * 3.0) * 0.8;
"""


def custom(mat, code, out_type, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code)
    c.set_editor_property("output_type", out_type)
    ins = []
    for n in ("UV", "Age"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    return c


def main():
    if eal.does_asset_exist(PATH + "/" + NAME):
        eal.delete_asset(PATH + "/" + NAME)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    mat.set_editor_property("two_sided", False)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    age = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 150)
    age.set_editor_property("parameter_name", "Age")
    age.set_editor_property("default_value", 0.0)
    ring = custom(mat, RING, unreal.CustomMaterialOutputType.CMOT_FLOAT3, -500, 0)
    mask = custom(mat, MASK, unreal.CustomMaterialOutputType.CMOT_FLOAT1, -500, 200)
    spec = custom(mat, SPEC, unreal.CustomMaterialOutputType.CMOT_FLOAT1, -500, 400)
    for c in (ring, mask, spec):
        mel.connect_material_expressions(uv, "", c, "UV")
        mel.connect_material_expressions(age, "", c, "Age")
    col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -200)
    col.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, -100)
    rough.set_editor_property("r", 0.15)
    mel.connect_material_property(col, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
    mel.connect_material_property(ring, "", MP.MP_NORMAL)
    mel.connect_material_property(mask, "", MP.MP_OPACITY)
    mel.connect_material_property(spec, "", MP.MP_SPECULAR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    unreal.log("%s %s saved" % (TAG, NAME))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
