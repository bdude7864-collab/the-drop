"""THE DROP - M_TD_MuzzleFlame: the flame of a shot, drawn by the material on three crossed planes (Gear/TDPistolComponent).

  q.ue("unreal/Python/td_ue_muzzle_flame.py", tag="[TD flame]", who="lead", level=False)

A 9 mm flash is powder gas burning on in the air: white in the middle, orange at the rim, ragged, another shape each time (Seed). Across = 1 draws the
star one sees from behind the gun. Its brightness goes with the eye (EyeAdaptationInverse), so that it is the same flash by day and in the dark.
"""
import unreal

PATH, NAME = "/Game/TheDrop/Gear/Pistol/Materials", "M_TD_MuzzleFlame"
CODE = """struct N { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
 float v(float2 x) { float2 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1,0)), f.x), lerp(h(i + float2(0,1)), h(i + float2(1,1)), f.x), f.y); }
 float n(float2 x) { return 0.55 * v(x) + 0.30 * v(x * 2.3 + 5.1) + 0.15 * v(x * 5.1 + 9.7); } } q;
float a, core;
if (Across > 0.5) {
  float2 p = UV * 2 - 1; float r = length(p), t = atan2(p.y, p.x);
  float ray = 0.34 + 0.62 * pow(q.v(float2(t * 1.6 + S, S * 3.0)), 1.6) * (0.6 + 0.8 * q.n(float2(t * 4.0 + S * 2.0, r * 3.0)));
  core = saturate(1 - r / ray); a = pow(core, 1.35) * smoothstep(1.0, 0.75, r);
} else {
  float x = UV.x, y = (UV.y - 0.5) * 2; float n = q.n(float2(x * 4.0 - S * 3.0, y * 3.0 + S));
  float wide = lerp(0.22, 0.80, smoothstep(0.0, 0.38, x)) * (1 - smoothstep(0.38, 1.0, x + 0.30 * (n - 0.5)));
  core = saturate(1 - abs(y + 0.25 * (q.v(float2(x * 3.0 + S, S)) - 0.5) * x) / max(wide * (0.50 + 0.95 * n), 0.02));
  a = pow(core, 1.25) * smoothstep(0.0, 0.03, x) * smoothstep(1.0, 0.86, x);
}
float3 c = lerp(float3(1.0, 0.30, 0.05), lerp(float3(1.0, 0.62, 0.22), float3(1.0, 0.93, 0.78), saturate(core * 1.6 - 0.5)), saturate(core * 2.2));
return c * a * K;"""
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
try:
    full = PATH + "/" + NAME
    m = eal.load_asset(full) if eal.does_asset_exist(full) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):                      # delete_all_material_expressions can crash the editor: one by one
        left = list(mel.get_material_expressions(m))
        for e in left:
            mel.delete_material_expression(m, e)
        if not left:
            break
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)

    def ex(cls, x, y, **props):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    pins = {"UV": ex("TextureCoordinate", -900, 0), "S": ex("ScalarParameter", -900, 150, parameter_name="Seed", default_value=1.0),
            "Across": ex("ScalarParameter", -900, 300, parameter_name="Across", default_value=0.0), "K": ex("ScalarParameter", -900, 450, parameter_name="Power", default_value=26.0)}
    ins = []
    for k in pins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c = ex("Custom", -500, 0, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="the flame", inputs=ins)
    for k, e in pins.items():
        assert mel.connect_material_expressions(e, "", c, k), k
    eye = ex("EyeAdaptationInverse", -200, 0)
    ok = mel.connect_material_expressions(c, "", eye, "LightValue") or mel.connect_material_expressions(c, "", eye, "")
    unreal.log("[TD flame] eye pin %s, inputs %s" % (ok, mel.get_material_expression_input_names(eye)))
    assert mel.connect_material_property(eye if ok else c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.log("[TD flame] saved %s, %s" % (eal.save_loaded_asset(m, False), full))
except Exception as e:  # noqa: the editor must still quit
    import traceback
    unreal.log_error("[TD flame] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
