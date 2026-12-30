"""THE DROP - a MetaHuman's face mesh reaches down to the chest. Under a collar that part has to go, or it comes through the cloth when a shoulder moves.

  q.ue("unreal/Python/td_ue_face_cut.py", tag="[TD cut]", who="lead", level=False, env={"TD_NAMES": "Ruiz,Hale"}, timeout=1200)

The shared skin material gets a mask in the rest pose: skin above the plane z = TD_CutZ + TD_CutY * y stays (centimetres, the face looks along +y), and the neck
itself, within 7.4 cm of its axis, stays 8 cm deeper, for one can look into an open collar. The shared head instance becomes a masked one, and every person's
own face instance gets the plane 28 mm under the rim of the collar and the foot of the neck's axis. Run it again after td_ue_mh_build.py has built a person
anew; TD_REDO=1 makes the mask itself anew. The planes are measured on the finished clothes (blender/clothes).
The same bundle carries TD_Dust: plaster dust on the skin, lying in the rest pose so that it moves with the face (DUST, 0 to 1, face and hands), and TD_Grime:
soot and sweat rubbed into it (DIRT); TD_Spots: what years of sun left on forehead, nose, cheeks and the backs of the hands (SUN); and TD_InkAt, TD_InkU, TD_InkV: a small tattoo, the
sign of a survey station (INK: where its middle lies in the rest pose, the way up and the way across it, centimetres)."""
import json
import os

import unreal

BUILT = "/Game/TheDrop/Characters/MetaHumans/Built"
SKIN = BUILT + "/Common/Lookdev_UHM/Skin/Materials/M_skin_unified_baked"
HEAD = BUILT + "/Common/Lookdev_UHM/Skin/Materials/Baked/MI_Head_Baked_LOD0_VT"
PLANES = {"Eli": (156.84, -0.6207), "Ruiz": (155.45, -0.6274), "Hale": (160.34, -0.6185), "Osei": (157.70, -0.6207), "Moss": (149.71, -0.6193), "Ana": (138.80, -1.0), "Looter": (155.04, -0.6211),
          "Callum": (156.03, -0.6200), "Joyce": (131.99, -1.05), "Gareth": (154.06, -0.6200), "Okafor": (145.60, -0.5570), "Carrick": (154.20, -0.5570), "Lyle": (151.70, -0.6200), "Priya": (143.40, -0.5570),
          "Lena": (142.27, -0.6873), "Hana": (136.10, -0.7620), "Rigger": (160.85, -0.6206), "Theo": (152.10, -0.6124)}
NECKS = {"Eli": (151.3, -1.1), "Ruiz": (150.1, -1.5), "Hale": (154.5, -0.6), "Osei": (152.1, -0.9), "Moss": (144.3, -1.2), "Ana": (141.8, -2.1), "Looter": (149.5, -1.1),
         "Callum": (150.5, -1.2), "Joyce": (134.6, -2.2), "Gareth": (148.3, -0.6), "Okafor": (143.6, -1.5), "Carrick": (156.7, -0.9), "Lyle": (146.0, -1.0), "Priya": (139.0, -2.2), "Lena": (145.5, -2.4), "Hana": (139.0, -2.2), "Rigger": (156.7, -0.9), "Theo": (146.2, -0.4)}      # the first neck bone: z, y
DUST = {"Ana": 1.0, "Looter": 0.22, "Callum": 0.30, "Joyce": 0.22, "Gareth": 0.34}
DIRT = {"Looter": 0.80, "Callum": 0.18, "Gareth": 0.30}                                      # TD_Grime
SUN = {"Lena": 1.0, "Rigger": 0.45}
INK = {}
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "td_ink.json")):     # measured on the body: blender/clothes/ink_at.py
    INK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "td_ink.json"), encoding="utf8"))
SPECKS = """struct F { float h(float3 q) { return frac(sin(dot(q, float3(127.1, 311.7, 74.7))) * 43758.5453); }
 float v(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
              lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } n;
float a = n.v(P * 0.23) * 0.45 + n.v(P * 0.95 + 7) * 0.33 + n.v(P * 4.3 + 3) * 0.22;
return D <= 0 ? 0 : saturate(D * (0.16 + saturate((a - 0.38) * 2.6) * 0.50 + step(0.88, n.v(P * 12.0)) * 0.34));"""
GRIME = SPECKS[:SPECKS.index("float a =")] + """float g = n.v(P * 0.42 + 11) * 0.5 + n.v(P * 1.7 + 5) * 0.3 + n.v(P * 6.1 + 2) * 0.2;
return D <= 0 ? 0 : saturate(D * (0.42 + 0.95 * g));"""      # soot and old sweat, rubbed in: it darkens the skin
# rgb: what the sun left darkens the skin by so much; a: how much blue-black ink there is
MARKS = """struct F { float h(float3 q) { return frac(sin(dot(q, float3(127.1, 311.7, 74.7))) * 43758.5453); }
 float v(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
              lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
 float spot(float3 q, float p)
 {
  float3 i = floor(q); float b = 0, e = 0.45 * (v(q * 7.0) - 0.5);
  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++)
  {
   float3 c = i + float3(x, y, z);
   if (h(c + 17.0) < p) b = max(b, smoothstep(1.0, 0.40, length(q - c - float3(h(c + 7.1), h(c + 3.7), h(c + 9.3))) / (0.14 + 0.30 * h(c + 5.3)) + e) * (0.55 + 0.45 * h(c + 2.2)));
  }
  return b;
 } } n;
float4 o = float4(1, 1, 1, 0);
[branch] if (A > 0)
{
 float w = A * saturate((P.y - 1.5) / 4.0);
 float big = n.spot(P / 0.95, 0.17 * w), small = n.spot(P / 0.38 + 31.0, 0.20 * w), mott = saturate((n.v(P * 0.55 + 3.0) * 0.6 + n.v(P * 1.9 + 8.0) * 0.4 - 0.46) * 3.0) * w;
 o.rgb = lerp(1.0, float3(0.62, 0.46, 0.35), 0.66 * big) * lerp(1.0, float3(0.70, 0.56, 0.45), 0.55 * small) * lerp(1.0, float3(0.94, 0.85, 0.78), 0.60 * mott);
}
[branch] if (K > 0)
{
 float3 d = P - I; float2 q = float2(dot(d, V), dot(d, U)) + 0.030 * (float2(n.v(P * 5.0), n.v(P * 5.0 + 9.0)) - 0.5) * 2.0;
 float side = dot(d, cross(U, V));                                  // only on the inside of the wrist
 float2 t = float2(abs(q.x), q.y + 0.404);                          // an equal-sided triangle, 14 mm, its point up
 float edge = max(dot(t - float2(0.70, 0.0), float2(0.8660, 0.5)), -t.y);
 float lines = min(abs(edge), length(q) - 0.045), ink = smoothstep(0.085, 0.030, lines) * (0.80 + 0.35 * (n.v(P * 11.0) - 0.5));
 o.a = K * saturate(max(ink, 0.24 * smoothstep(0.17, 0.03, lines))) * step(abs(side), 1.1);
}
return o;"""
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def log(m):
    unreal.log("[TD cut] " + str(m))


def skin():
    m = eal.load_asset(SKIN)
    root = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
    if isinstance(root, unreal.MaterialExpressionMakeMaterialAttributes):
        if os.environ.get("TD_REDO") != "1":
            log("the skin material has its mask already")
            return
        whole = root                                              # what the bundle was before it was opened
        for e in mel.get_material_expressions(m):
            if isinstance(e, unreal.MaterialExpressionBreakMaterialAttributes) and e.get_editor_property("material_expression_editor_y") == 3000:
                root = mel.get_inputs_for_material_expression(m, e)[0]
                mel.delete_material_expression(m, e)
                break
        mel.delete_material_expression(m, whole)

    def ex(cls, x, y, **props):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e
    for e in list(mel.get_material_expressions(m)):              # from an earlier try
        if isinstance(e, unreal.MaterialExpressionScalarParameter) and str(e.get_editor_property("parameter_name")).startswith("TD_"):
            mel.delete_material_expression(m, e)
    at = ex("PreSkinnedPosition", -900, 3000)
    z = ex("ScalarParameter", -900, 3100, parameter_name="TD_CutZ", default_value=-1000.0, group="TheDrop")
    y = ex("ScalarParameter", -900, 3200, parameter_name="TD_CutY", default_value=0.0, group="TheDrop")
    nz = ex("ScalarParameter", -900, 3300, parameter_name="TD_CutNeckZ", default_value=0.0, group="TheDrop")
    ny = ex("ScalarParameter", -900, 3400, parameter_name="TD_CutNeckY", default_value=0.0, group="TheDrop")
    c = ex("Custom", -600, 3000, code="float d = P.z - (Z + Y * P.y); float r = length(float2(P.x, P.y - (NY + 0.21 * (P.z - NZ)))); return max(d, min(7.4 - r, d + 8.0));",
           output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    pins = []
    for n in ("P", "Z", "Y", "NZ", "NY"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        pins.append(i)
    c.set_editor_property("inputs", pins)
    for node, pin in ((at, "P"), (z, "Z"), (y, "Y"), (nz, "NZ"), (ny, "NY")):
        assert mel.connect_material_expressions(node, "", c, pin), pin
    v = ex("VertexInterpolator", -350, 3000)                      # the rest position exists in the vertex shader only
    names = [str(n) for n in mel.get_material_expression_input_names(v)]
    assert mel.connect_material_expressions(c, "", v, names[0] if names else ""), names
    k = ex("Custom", -150, 3000, code="return D > 0 ? 1 : 0;", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    i = unreal.CustomInput()
    i.set_editor_property("input_name", "D")
    k.set_editor_property("inputs", [i])
    assert mel.connect_material_expressions(v, "", k, "D")
    # the material hands all its results over in one bundle: opened, the mask put in, tied up again
    out = mel.get_material_property_input_node_output_name(m, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
    apart, whole = ex("BreakMaterialAttributes", 100, 3000), ex("MakeMaterialAttributes", 500, 3000)
    names = [str(n) for n in mel.get_material_expression_input_names(apart)]
    assert mel.connect_material_expressions(root, out, apart, names[0] if names else ""), (out, names)
    lost = [n for n in [str(n) for n in mel.get_material_expression_input_names(whole)] if n != "OpacityMask" and not mel.connect_material_expressions(apart, n, whole, n)]

    def custom(x, y, code, out, **pins):
        e = ex("Custom", x, y, code=code, output_type=out)
        ins = []
        for n in pins:
            i = unreal.CustomInput()
            i.set_editor_property("input_name", n)
            ins.append(i)
        e.set_editor_property("inputs", ins)
        for n, (node, pin) in pins.items():
            assert mel.connect_material_expressions(node, pin, e, n), n
        return e
    rest = ex("VertexInterpolator", -350, 3500)
    assert mel.connect_material_expressions(at, "", rest, names_of(rest)[0] if names_of(rest) else "")
    amount = ex("ScalarParameter", -350, 3600, parameter_name="TD_Dust", default_value=0.0, group="TheDrop")
    d = custom(-100, 3500, SPECKS, unreal.CustomMaterialOutputType.CMOT_FLOAT1, P=(rest, ""), D=(amount, ""))
    rubbed = ex("ScalarParameter", -350, 3700, parameter_name="TD_Grime", default_value=0.0, group="TheDrop")
    s = custom(-100, 3650, GRIME, unreal.CustomMaterialOutputType.CMOT_FLOAT1, P=(rest, ""), D=(rubbed, ""))
    sun = ex("ScalarParameter", -350, 3800, parameter_name="TD_Spots", default_value=0.0, group="TheDrop")
    at_, up_, across = (ex("VectorParameter", -350, 3900 + 200 * i, parameter_name=n, default_value=unreal.LinearColor(*v), group="TheDrop") for i, (n, v) in enumerate((("TD_InkAt", (0, 0, 0, 0)), ("TD_InkU", (0, 0, 1, 0)), ("TD_InkV", (1, 0, 0, 0)))))
    marks = custom(0, 3850, MARKS, unreal.CustomMaterialOutputType.CMOT_FLOAT4, P=(rest, ""), A=(sun, ""), I=(at_, ""), K=(at_, "A"), U=(up_, ""), V=(across, ""))
    bc = custom(250, 3400, "return lerp(lerp(C * K.rgb, float3(0.016, 0.024, 0.036), K.a * 0.80) * lerp(1.0, float3(0.34, 0.33, 0.33), S), float3(0.40, 0.37, 0.33), M * 0.85);", unreal.CustomMaterialOutputType.CMOT_FLOAT3, C=(apart, "BaseColor"), M=(d, ""), S=(s, ""), K=(marks, ""))
    ro = custom(250, 3500, "return lerp(R, 0.92, max(M, S * 0.45));", unreal.CustomMaterialOutputType.CMOT_FLOAT1, R=(apart, "Roughness"), M=(d, ""), S=(s, ""))
    assert mel.connect_material_expressions(bc, "", whole, "BaseColor") and mel.connect_material_expressions(ro, "", whole, "Roughness")
    assert mel.connect_material_expressions(k, "", whole, "OpacityMask")
    assert mel.connect_material_property(whole, "", unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
    log("handed on all but %s" % lost)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("mask added to %s" % m.get_name())


def names_of(e):
    return [str(n) for n in mel.get_material_expression_input_names(e)]


def head():
    i = eal.load_asset(HEAD)
    o = i.get_editor_property("base_property_overrides")
    o.set_editor_property("override_blend_mode", True)
    o.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    i.set_editor_property("base_property_overrides", o)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    log("%s blend %s" % (i.get_name(), i.get_editor_property("base_property_overrides").get_editor_property("blend_mode")))


try:
    skin()
    head()
    for who in [n for n in os.environ.get("TD_NAMES", ",".join(PLANES)).split(",") if n]:
        path = "%s/%s/Face/Materials/MI_Face_Skin_Baked_LOD1_VT" % (BUILT, who)
        i = eal.load_asset(path)
        if i is None:
            log("%s has no face yet" % who)
            continue
        for k, v in zip(("TD_CutZ", "TD_CutY", "TD_CutNeckZ", "TD_CutNeckY"), PLANES[who] + NECKS[who]):
            mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.set_material_instance_scalar_parameter_value(i, "TD_Dust", DUST.get(who, 0.0))
        mel.set_material_instance_scalar_parameter_value(i, "TD_Grime", DIRT.get(who, 0.0))
        mel.set_material_instance_scalar_parameter_value(i, "TD_Spots", SUN.get(who, 0.0))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        hands = eal.load_asset("%s/%s/Body/Materials/MI_Body_Baked_VT" % (BUILT, who))
        if hands is not None and (who in DUST or who in SUN or who in INK):
            mel.set_material_instance_scalar_parameter_value(hands, "TD_Dust", DUST.get(who, 0.0))
            mel.set_material_instance_scalar_parameter_value(hands, "TD_Grime", DIRT.get(who, 0.0))
            mel.set_material_instance_scalar_parameter_value(hands, "TD_Spots", SUN.get(who, 0.0))
            for k, v in INK.get(who, {}).items():
                mel.set_material_instance_vector_parameter_value(hands, k, unreal.LinearColor(*v))
            mel.update_material_instance(hands)
            eal.save_loaded_asset(hands, False)
        got = [round(mel.get_material_instance_scalar_parameter_value(i, k), 3) for k in ("TD_CutZ", "TD_CutY")]
        for low in ("LOD3", "LOD5to7"):
            j = eal.load_asset("%s/%s/Face/Materials/MI_Face_Skin_Baked_%s_VT" % (BUILT, who, low))
            if j is not None:
                mel.update_material_instance(j)
                got.append(round(mel.get_material_instance_scalar_parameter_value(j, "TD_CutZ"), 3))
        log("%s: %s" % (who, got))
    log("done")
except Exception as e:  # noqa: the editor must still quit
    import traceback
    unreal.log_error("[TD cut] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
