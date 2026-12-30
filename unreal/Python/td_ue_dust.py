"""THE DROP - M_TD_Dust: the dust that something throws up, as a cloud that rolls. It is a material for the engine's volume fog, so every lamp that throws shadows into the fog shines into it.

UTDDustComponent puts it on a plain ball for each cloud and tells it where the middle is, how large it has got, how old it is and how thick. The ball only says where to look: what is
drawn are billows with creases between them, and they lie in the shade of what hangs over them. The local fog volumes that stood there before are drawn from 10 m on and are smooth.

    tools/td ue unreal/Python/td_ue_dust.py --tag "[TD dust]" --no-level
"""
import unreal

PATH, NAME = "/Game/TheDrop/Fx", "M_TD_Dust"
CODE = r"""
struct TDDust
{
    float H(float3 p) { uint3 q = uint3(int3(p)) * uint3(1597334673u, 3812015801u, 2798796415u); uint n = (q.x ^ q.y ^ q.z) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float3 p)
    {
        float3 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(lerp(H(i), H(i + float3(1, 0, 0)), f.x), lerp(H(i + float3(0, 1, 0)), H(i + float3(1, 1, 0)), f.x), f.y),
                    lerp(lerp(H(i + float3(0, 0, 1)), H(i + float3(1, 0, 1)), f.x), lerp(H(i + float3(0, 1, 1)), H(i + float3(1, 1, 1)), f.x), f.y), f.z);
    }
    // p: metres in the cloud, which grow with it; q: -1 to 1 in its ellipsoid
    float Thick(float3 p, float3 q, float Age)
    {
        float r = length(q);
        if (r > 0.999) { return 0.0; }
        float3 s = p + (float3(N(p * 0.45), N(p * 0.45 + 31.4), N(p * 0.45 + 57.9)) - 0.5) * 1.9 - float3(0.0, 0.0, 0.28 * Age);
        float b = 0.55 * abs(2.0 * N(s * 0.75) - 1.0) + 0.30 * abs(2.0 * N(s * 1.8 + 5.3) - 1.0) + 0.15 * N(s * 4.1 + 9.1);
        // the rim is eaten away by the billows, and inside it is thin between them: whoever stands in it sees them roll past
        return smoothstep(0.0, 0.9, (1.0 - r) * 1.7 + (b - 0.37) * 1.7 - 0.12) * smoothstep(1.0, 0.86, r) * lerp(0.22, 1.0, smoothstep(0.24, 0.50, b));
    }
};
TDDust D;
Ext = 0.0;
float3 m = (W - Mid.xyz) * 0.01, q = m * 100.0 / max(Size.xyz, 1.0);
float3 p = m / max(Grown, 0.1) + frac(Mid.w * float3(0.731, 0.417, 0.913)) * 40.0 + 100.0;
float t = D.Thick(p, q, Size.w);
if (t < 0.002) { return 0.0; }
// what hangs over it takes its light
float3 up = float3(0.20, 0.12, 0.60);
float over = D.Thick(p + up / max(Grown, 0.1), q + up * 100.0 / max(Size.xyz, 1.0), Size.w);
Ext = Dens * t;
return Col * lerp(1.0, 0.32, saturate(over * (0.35 + 0.65 * saturate(Dens))));
"""
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def main():
    full = PATH + "/" + NAME
    m = eal.load_asset(full) if eal.does_asset_exist(full) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):
        left = list(mel.get_material_expressions(m))
        for e in left:
            mel.delete_material_expression(m, e)
        if not left:
            break
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)                    # first: a volume that is not additive is an error
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_VOLUME)
    pins = ("W", "Mid", "Size", "Dens", "Grown", "Col")
    ins = []
    for k in pins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    o = unreal.CustomOutput()
    o.set_editor_property("output_name", "Ext")
    o.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    for k, v in (("code", CODE), ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3), ("description", "billows of dust"), ("inputs", ins), ("additional_outputs", [o])):
        c.set_editor_property(k, v)
    assert mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -800, 0), "", c, "W")
    # limestone dust with a lot of soot and brick in it: paler than this it is a white wall in the floodlights
    for n, (k, v) in enumerate((("Mid", (0.0, 0.0, 0.0, 0.0)), ("Size", (300.0, 300.0, 200.0, 1.0)), ("Col", (0.48, 0.455, 0.41, 1.0)))):
        e = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, 160 + 220 * n)
        e.set_editor_property("parameter_name", k)
        e.set_editor_property("default_value", unreal.LinearColor(*v))
        assert mel.connect_material_expressions(e, "RGBA" if k != "Col" else "", c, k), k
    for n, (k, v) in enumerate((("Dens", 0.5), ("Grown", 1.0))):
        e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, 860 + 120 * n)
        e.set_editor_property("parameter_name", k)
        e.set_editor_property("default_value", v)
        assert mel.connect_material_expressions(e, "", c, k), k
    P = unreal.MaterialProperty
    assert mel.connect_material_property(c, "", P.MP_BASE_COLOR)
    assert mel.connect_material_property(c, "Ext", P.MP_SUBSURFACE_COLOR)
    mel.recompile_material(m)
    unreal.log("[TD dust] saved %s, domain %s, %s" % (eal.save_loaded_asset(m, False), m.get_editor_property("material_domain"), mel.get_statistics(m)))


try:
    main()
    unreal.log("[TD dust] done")
except Exception as e:  # noqa: the editor must still quit
    import traceback
    unreal.log_error("[TD dust] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
