"""Writes unreal/Python/td_ue_kitchen_glass.py from the shader text beside this file (glass.hlsl, trace.hlsl).
Change the glass there, look at it with test.cpp, then run: python3 tools/kitchen_glass/td_glass_module.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
g = open(os.path.join(HERE, "glass.hlsl")).read()
t = open(os.path.join(HERE, "trace.hlsl")).read()
t=t.replace("#ifdef PHOTON\n	PHOTON(o, d, w)\n#endif\n","")
t=t[t.index("{\n"):]
head='''"""THE DROP - the glass of water on Ana's table (cutscene "Low Bank, 2:14 a.m."): its materials, for td_ue_kitchen_set.py.

M_Cut_Glass       a tumbler drawn by following every ray through glass, water and air; what a ray sees at its end comes from T_Cut_Around_HDR, a round
                  picture of the kitchen (cd/m2) taken from where the glass stands. Exact for the table and the walls, and there is no sorting and no noise.
M_Cut_GlassWater  the same with water in it (Fill 1): the hull that is drawn over the empty glass until it is spilt. Shake 0 to 1: rings on the water.
M_Cut_MugGlaze, M_Cut_Steel   what glaze and steel beside it mirror, looked up in the same picture.
M_Cut_Caustic     the lamp's light through glass and water on the table: T_Cut_Caustic_M, how much more or less light there is, calm and in two moments
                  of trembling, laid over the table by multiplying.
Glow 0 to 1 takes the lamp's light out of all three. The pictures belong to this kitchen: move the lamp, the table or the glass, and they have to be
made again (tools/kitchen_glass). The same shader text was tested as C++ against Cycles' own glass before it came here.
"""
import unreal

'''
body='GLASS_HLSL = r"""\n'+g+'TumblerCode Code;\nfloat3 Sum = float3(0.0, 0.0, 0.0);\n#define ENV(uv, lod) Around.SampleLevel(AroundSampler, uv, lod).rgb\nfloat3 Px = ddx(Place), Py = ddy(Place);\nfor (int k = 0; k < 4; ++k)\n{\n	float3 P = Place + Px * ((k & 1) ? 0.25 : -0.25) + Py * ((k & 2) ? 0.25 : -0.25);\n'+"\n".join(("	"+l if l else l) for l in t.rstrip("\n").split("\n"))+'\n}\n#undef ENV\nreturn Sum * 0.25 * Gain * Glow;\n"""\n'
tail='''
CAUSTIC_HLSL = r"""
// red: calm; green and blue: two moments of the trembling. Stored as the root of a quarter of the light.
float2 q = UV;
float3 a = Map.SampleLevel(MapSampler, q, 0).rgb;
float s = 0.5 + 0.5 * sin(Time * 47.0);
float shaken = lerp(a.g * a.g, a.b * a.b, s);
float v = 4.0 * lerp(a.r * a.r, shaken, saturate(Shake * 1.2) * 0.85);
return lerp(1.0, v, saturate(Glow) * Share).xxx;
"""


GLAZE_HLSL = r"""
// What a glazed mug or a polished spoon on this table mirrors, from the same round picture: clean where the engine's own reflections are grain at
// this size. Rel: this place from the thing's own, cm; From: where that stands, from the glass's foot, metres. Lod: how dull. F0: 0.04 glaze, more for metal.
@@STRUCT@@TumblerCode Code;
float3 d = normalize(See);
float3 n = normalize(Nrm);
float c = saturate(-dot(d, n));
float2 uv = Code.Look(Rel * 0.01 + From.xyz, normalize(reflect(d, n)));
float3 e = Around.SampleLevel(AroundSampler, uv, Lod).rgb;
float f = F0 + (1.0 - F0) * pow(1.0 - c, 5.0);
f *= dot(n.xy, Rel.xy) < 0.0 ? Inside : 1.0;                         // in the mug its own walls are in the way,
f *= Inside < 0.99 ? smoothstep(0.1, 1.8, Rel.z) : 1.0;              // and under its foot the table's own shadow
return e * Tint.rgb * f * Gain * Glow;
"""
GAIN = 1.7          # the picture is Cycles' light; so much brighter is the same table in the engine


def glaze(K, name, base, tint, f0, lod, inside, stands):
    H, mel, MP = K.H, K.mel, K.MP
    m = K.fresh(name)
    c = K.custom(m, GLAZE_HLSL, ("Rel", "See", "Nrm", "Around", "From", "Lod", "F0", "Inside", "Tint", "Gain", "Glow"), (), name="TD glaze")
    here = H.ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    for other, pin, y in ((unreal.MaterialExpressionActorPositionWS, "Rel", 0), (unreal.MaterialExpressionCameraPositionWS, "See", 120)):
        k = H.ex(m, unreal.MaterialExpressionSubtract, -1200, y)
        H.link(here, k, "A")
        H.link(H.ex(m, other, -1500, y + 60), k, "B")
        H.link(k, c, pin)
    H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -1200, 260), c, "Nrm")
    H.link(K.tex_object(m, "T_Cut_Around_HDR", 360), c, "Around")
    H.link(K.colour(m, stands, 480), c, "From")
    for pin, v, y in (("Lod", lod, 560), ("F0", f0, 640), ("Inside", inside, 720)):
        H.link(K.number(m, v, y), c, pin)
    H.link(K.colour(m, tint, 800), c, "Tint")
    H.link(K.scalar(m, "Gain", GAIN, 880), c, "Gain")
    H.link(K.scalar(m, "Glow", 1.0, 960), c, "Glow")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(K.colour(m, base, 1040), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(K.number(m, 0.95, 1120), "", MP.MP_ROUGHNESS)
    mel.connect_material_property(K.number(m, 0.0, 1200), "", MP.MP_SPECULAR)
    K.ready(m)


def build(K):
    """K: the module td_ue_kitchen_set, whose helpers it uses."""
    H, mel, MP, eal = K.H, K.mel, K.MP, K.eal
    for name, fill in (("M_Cut_Glass", 0.0), ("M_Cut_GlassWater", 1.0)):
        m = K.fresh(name)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        c = K.custom(m, GLASS_HLSL, ("Place", "Eye", "Nrm", "Around", "Fill", "Shake", "Time", "Gain", "Glow"), (), name="TD tumbler")

        def metres(src, y):
            k = H.ex(m, unreal.MaterialExpressionMultiply, -800, y, const_b=0.01)
            H.link(src, k, "A")
            return k
        H.link(metres(K.local_position(m, 0), 0), c, "Place")
        eye = H.ex(m, unreal.MaterialExpressionTransformPosition, -950, 150, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        H.link(H.ex(m, unreal.MaterialExpressionCameraPositionWS, -1200, 150), eye, "")
        H.link(metres(eye, 150), c, "Eye")
        n = H.ex(m, unreal.MaterialExpressionTransform, -950, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -1200, 300), n, "")
        nn = H.ex(m, unreal.MaterialExpressionNormalize, -800, 300)
        H.link(n, nn, "")
        H.link(nn, c, "Nrm")
        H.link(K.tex_object(m, "T_Cut_Around_HDR", 420), c, "Around")
        H.link(K.scalar(m, "Fill", fill, 560), c, "Fill")
        H.link(K.scalar(m, "Shake", 0.0, 640), c, "Shake")
        H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 720), c, "Time")
        H.link(K.scalar(m, "Gain", GAIN, 800), c, "Gain")
        H.link(K.scalar(m, "Glow", 1.0, 880), c, "Glow")
        mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
        K.ready(m)
    m = K.fresh("M_Cut_Caustic")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    K.props(m, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    c = K.custom(m, CAUSTIC_HLSL, ("UV", "Map", "Time", "Shake", "Glow", "Share"), (), name="TD caustic")
    H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, 0), c, "UV")
    H.link(K.tex_object(m, "T_Cut_Caustic_M", 100), c, "Map")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 250), c, "Time")
    H.link(K.scalar(m, "Shake", 0.0, 350), c, "Shake")
    H.link(K.scalar(m, "Glow", 1.0, 450), c, "Glow")
    H.link(K.scalar(m, "Share", 0.86, 550), c, "Share")               # the rest is light that comes from the walls
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    K.ready(m)
    mug = (0.140, -0.070, 0.0)                                             # from the glass's foot, y to the south
    glaze(K, "M_Cut_MugGlaze", (0.021, 0.090, 0.092), (1.0, 1.0, 1.0), 0.045, 1.2, 0.30, mug)
    glaze(K, "M_Cut_Steel", (0.150, 0.142, 0.130), (0.98, 0.95, 0.90), 0.66, 2.4, 1.0, mug)
    K.log("the glass, its water and its light, the mug's glaze and the spoon")
'''
open(os.path.join(ROOT, "unreal", "Python", "td_ue_kitchen_glass.py"), "w").write(head+body+tail.replace('@@STRUCT@@',g))
