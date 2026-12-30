"""THE DROP - brings the land of mission 3.3 "Finding Lena" into the project: export/cabin33 (blender/cabin33/td_cabin33_land.py) -> /Game/TheDrop/Props/Cabin33.

  q.ue("unreal/Python/td_ue_cabin33_land.py", tag="[TD land33]", who="lead", env={"TD_ONLY": "Master,Bank"})

TD_ONLY picks by the beginning of the name: Master (M_Cabin33_Ground, M_Cabin33_Blade and their instances), Bank, Reed, Tuft, Sward. Both materials have Frost (0 to 1): four degrees below, no wind, the
first sun for two weeks. The ground is laid from the place in the mesh; the mesh's colour says: red hollow or edge, green wet, blue trodden, alpha how much frost has stayed. A blade's colour: red how
far along it, green its own chance, blue what it is (0 grass, a quarter stem, a half leaf, 1 plume), alpha frost.
"""
import os
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "td_ue_river27_rock.py"), encoding="utf-8") as f:
    code = f.read()
K = {"__file__": os.path.join(HERE, "td_ue_river27_rock.py"), "__name__": "td_ue_river27_rock"}
exec(compile(code[:code.rindex("\ntry:\n    main()")], "td_ue_river27_rock.py", "exec"), K)      # its helpers, without its main

TAG = K["TAG"] = "[TD land33]"
SRC = K["SRC"] = os.path.join(K["ROOT"], "export", "cabin33")
DEST = K["DEST"] = "/Game/TheDrop/Props/Cabin33"
MATS = DEST + "/Materials"
RIM = "/Game/TheDrop/Environment/Rim/Textures/T_Rim_"
PIECES = ("Bank", "Reed_A", "Reed_B", "Reed_C", "Reed_D", "Tuft_A", "Tuft_B", "Tuft_C", "Sward_A", "Sward_B")
eal, mel, tools, props, log, wanted, link = (K[k] for k in ("eal", "mel", "tools", "props", "log", "wanted", "link"))
MP = unreal.MaterialProperty

GROUND = """
struct TDLand
{
    SamplerState S; float3 P, PX, PY; float steep; bool along;
    float4 Get(Texture2D T, float cm, float2 shift)
    {
        float4 a = T.SampleGrad(S, P.xy / cm + shift, PX.xy / cm, PY.xy / cm);
        [branch] if (steep > 0.02)
        {
            float2 q = float2(along ? P.y : P.x, -P.z), qx = float2(along ? PX.y : PX.x, -PX.z), qy = float2(along ? PY.y : PY.x, -PY.z);
            a = lerp(a, T.SampleGrad(S, q / cm + shift, qx / cm, qy / cm), steep);
        }
        return a;
    }
};
TDLand L;
L.S = TGraCSampler; L.P = PL; L.PX = PX; L.PY = PY; L.steep = saturate((0.72 - N.z) * 3.5); L.along = abs(N.x) > abs(N.y);
float cav = VC.r, wet = VC.g, trod = VC.b, stays = VA;
float n1 = TMud.SampleGrad(TGraCSampler, PL.xy / 2300.0, PX.xy / 2300.0, PY.xy / 2300.0).a, n2 = TMud.SampleGrad(TGraCSampler, PL.xy / 620.0 + 0.31, PX.xy / 620.0, PY.xy / 620.0).a, n3 = TMud.SampleGrad(TGraCSampler, PL.xy / 150.0 + 0.17, PX.xy / 150.0, PY.xy / 150.0).a;
float close = saturate(1.0 - (Dist - 200.0) / 700.0);
float3 g = L.Get(TGraC, 170.0, 0.0).rgb, g2 = L.Get(TGraC, 61.0, 0.37).rgb, s = L.Get(TSoiC, 230.0, 0.13).rgb;
float lg = dot(g, float3(0.30, 0.55, 0.15)) / 0.105, lg2 = dot(g2, float3(0.30, 0.55, 0.15)) / 0.105, ls = dot(s, float3(0.30, 0.55, 0.15)) / 0.085;
lg = lerp(lg, lg * lg2, 0.6 * close);
// last year's grass, bleached, in places still green at the root
float3 dead = lerp(float3(0.155, 0.112, 0.056), float3(0.098, 0.082, 0.040), smoothstep(0.50, 0.78, n2));
dead = lerp(dead, float3(0.070, 0.074, 0.030), 0.55 * smoothstep(0.66, 0.84, n1 + 0.3 * (n3 - 0.6)));
float3 grass = dead * clamp(lg, 0.25, 2.2);
float3 peat = float3(0.052, 0.040, 0.029) * clamp(ls, 0.45, 1.9);
float bare = saturate(1.25 * trod * (0.55 + 0.9 * n3) + 0.9 * wet + 0.55 * smoothstep(0.70, 0.86, n3 * 0.7 + n2 * 0.4 - 0.1) + L.steep);
float3 col = lerp(grass, peat, bare) * lerp(0.62, 1.08, smoothstep(0.15, 0.75, cav));
float rough = lerp(0.95, 0.88, bare);
// by the water it is mud that shines
float mudw = smoothstep(0.35, 0.95, wet + 0.35 * (n2 - 0.6));
col *= lerp(1.0, 0.55, mudw);
rough = lerp(rough, lerp(0.26, 0.60, smoothstep(0.45, 0.78, n3)), mudw);
// hoar frost: on blades and clods first, none where feet have been this morning
float grain = lerp(clamp(lg, 0.0, 2.0) * 0.42, clamp(ls, 0.0, 2.0) * 0.40, bare);
float f = Frost * smoothstep(0.42, 0.95, stays * 0.85 + 0.55 * (grain - 0.40) + 0.7 * (n2 - 0.62) + 0.35 * (n3 - 0.62)) * saturate(N.z * 1.8 - 0.6);
col = lerp(col, float3(0.60, 0.635, 0.69) * (0.62 + 0.42 * grain), f * 0.80);
rough = lerp(rough, 0.70, f);
// the hollows of the path hold ice
float ice = smoothstep(0.50, 0.42, n3 * 0.65 + n2 * 0.35 - 0.10 * trod) * smoothstep(0.35, 0.75, trod) * (1.0 - mudw) * saturate((N.z - 0.96) * 40.0);
col = lerp(col, float3(0.135, 0.140, 0.145) * (0.6 + 0.7 * n3), ice * 0.85);
rough = lerp(rough, 0.10 + 0.25 * grain, ice);
OutSpec = lerp(0.28, 0.5, max(ice, mudw));
float3 ng = L.Get(TGraN, 170.0, 0.0).xyz * 2.0 - 1.0, ns = L.Get(TSoiN, 230.0, 0.13).xyz * 2.0 - 1.0, ng2 = L.Get(TGraN, 61.0, 0.37).xyz * 2.0 - 1.0;
float2 t = lerp(ng.xy + ng2.xy * close, ns.xy * 1.2, bare) * (1.0 - 0.85 * ice);
float3 G = L.steep > 0.5 ? (L.along ? float3(0, t.x, -t.y) : float3(t.x, 0, -t.y)) : float3(t, 0);
G -= N * dot(N, G);
OutNormal = normalize(N + G * 0.9);
OutRough = clamp(rough, 0.05, 1.0);
OutAO = lerp(0.55, 1.0, smoothstep(0.1, 0.65, cav));
return max(col * Tone, 0.002);
"""

BLADE = """
float u = VC.r, hue = saturate(VC.g * 0.7 + 0.3 * Own), kind = VC.b, stays = VA;
float3 grass = lerp(float3(0.330, 0.245, 0.120), float3(0.170, 0.150, 0.062), smoothstep(0.35, 0.95, hue)), stem = lerp(float3(0.430, 0.325, 0.170), float3(0.300, 0.205, 0.100), hue), plume = lerp(float3(0.300, 0.235, 0.170), float3(0.205, 0.150, 0.105), hue);
float3 col = kind < 0.15 ? grass * lerp(0.50, 1.10, u) : kind < 0.75 ? stem * lerp(0.62, 1.05, u) : plume;
float f = Frost * smoothstep(0.46, 1.05, stays + 0.28 * (Own - 0.5) + 0.35 * (hue - 0.5));
col = lerp(col, float3(0.66, 0.69, 0.74), f * 0.85);
OutRough = lerp(0.72, 0.60, f);
OutSub = lerp(col * float3(1.05, 0.92, 0.62), float3(0.42, 0.44, 0.48), f) * Through;
return max(col * Tone, 0.002);
"""


def custom(m, ex, hlsl, name, ins, outs):
    ct = unreal.CustomMaterialOutputType
    c = ex("Custom", 0, 0, code=hlsl, description=name, output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, t in outs:
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    return c


def fresh(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    return m, ex


def wired(m, pairs):
    for e, o, k in pairs:
        if not mel.connect_material_property(e, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    s = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), s.num_pixel_shader_instructions, s.num_samplers))


def instance(m, name, **kw):
    path = MATS + "/" + name
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, m)
    for k, v in kw.items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)


def master():
    vs, vd, st, ct, tp = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType, unreal.MaterialPositionTransformSource
    m, ex = fresh("M_Cabin33_Ground")
    props(m, tangent_space_normal=False, used_with_nanite=True)
    ins = {}
    wp = ex("WorldPosition", -1500, -600)
    lp = ex("TransformPosition", -1300, -600, transform_source_type=tp.TRANSFORMPOSSOURCE_WORLD, transform_type=tp.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["PL"] = (lp, "")
    for cls, pin, y in (("DDX", "PX", -520), ("DDY", "PY", -440)):
        d, t = ex(cls, -900, y), ex("Transform", -650, y, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
        link(wp, "", d, "")
        link(d, "", t, "")
        ins[pin] = (t, "")
    nl = ex("Transform", -650, -360, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(ex("VertexNormalWS", -900, -360), "", nl, "")
    ins["N"] = (nl, "")
    dist = ex("Distance", -650, -280)
    link(wp, "", dist, "A")
    link(ex("CameraPositionWS", -900, -280), "", dist, "B")
    ins["Dist"] = (dist, "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i, (k, v) in enumerate((("Tone", 1.0), ("Frost", 0.8))):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    for i, (pin, at, kind) in enumerate((("TGraC", RIM + "Grass_BC", st.SAMPLERTYPE_COLOR), ("TGraN", RIM + "Grass_N", st.SAMPLERTYPE_NORMAL), ("TSoiC", RIM + "Soil_BC", st.SAMPLERTYPE_COLOR), ("TSoiN", RIM + "Soil_N", st.SAMPLERTYPE_NORMAL),
                                         ("TMud", "/Game/TheDrop/Props/River27/Textures/T_River27_Mud", st.SAMPLERTYPE_LINEAR_COLOR))):
        ins[pin] = (ex("TextureObject", -650, 300 + 70 * i, texture=eal.load_asset(at), sampler_type=kind), "")
    # a normal map keeps two channels only: the third is not needed here
    c = custom(m, ex, GROUND, "TD frozen river land", ins, (("OutRough", ct.CMOT_FLOAT1), ("OutAO", ct.CMOT_FLOAT1), ("OutSpec", ct.CMOT_FLOAT1), ("OutNormal", ct.CMOT_FLOAT3)))
    out = ex("Transform", 300, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    wired(m, ((c, "", MP.MP_BASE_COLOR), (c, "OutRough", MP.MP_ROUGHNESS), (c, "OutSpec", MP.MP_SPECULAR), (c, "OutAO", MP.MP_AMBIENT_OCCLUSION), (out, "", MP.MP_NORMAL)))
    instance(m, "MI_Cabin33_Ground")

    m, ex = fresh("M_Cabin33_Blade")
    props(m, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, used_with_nanite=True, used_with_instanced_static_meshes=True)
    vc = ex("VertexColor", -650, -200)
    ins = {"VC": (vc, ""), "VA": (vc, "A"), "Own": (ex("PerInstanceRandom", -650, -80), "")}
    for i, (k, v) in enumerate((("Tone", 1.0), ("Frost", 0.8), ("Through", 0.55))):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    c = custom(m, ex, BLADE, "TD frozen blades", ins, (("OutRough", ct.CMOT_FLOAT1), ("OutSub", ct.CMOT_FLOAT3)))
    wired(m, ((c, "", MP.MP_BASE_COLOR), (c, "OutRough", MP.MP_ROUGHNESS), (c, "OutSub", MP.MP_SUBSURFACE_COLOR), (ex("Constant", -200, 260, r=0.22), "", MP.MP_SPECULAR)))
    instance(m, "MI_Cabin33_Blade")


def finish(n, solid=None, nanite=True):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    land = "Bank" in n
    look = eal.load_asset(MATS + ("/MI_Cabin33_Ground" if land else "/MI_Cabin33_Blade"))
    for i in range(len(s.get_editor_property("static_materials"))):
        s.set_material(i, look)
    if land:
        props(s, complex_collision_mesh=solid)
        props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    if nanite and not land:
        for k, v in (("shape_preservation", getattr(getattr(unreal, "NaniteShapePreservation", None), "PRESERVE_AREA", None)), ("preserve_area", True)):
            try:
                ns.set_editor_property(k, v)
                break
            except Exception:  # noqa: one of the two names is this engine's
                pass
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm" % (n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def main():
    if wanted("Master"):
        master()
    names = []
    for k in PIECES:
        for n in (k + "_Walk", k):
            f = os.path.join(SRC, "SM_Cabin33_%s.fbx" % n)
            if wanted(k) and os.path.exists(f):
                names.append(("SM_Cabin33_" + n, f))
    K["bring"](names)
    for n, _ in names:
        plain, walk = n.endswith("_Walk"), "%s/%s_Walk" % (DEST, n)
        finish(n, None if plain or not eal.does_asset_exist(walk) else eal.load_asset(walk), not plain)


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
