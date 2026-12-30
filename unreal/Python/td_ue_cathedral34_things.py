"""THE DROP - brings the things of mission 3.4 into the project: export/cathedral34/SM_Cathedral34_Drone, _Rotor, _Mat (blender/cathedral34/td_cathedral34_things.py), and the joining knot of the rope
(blender/cathedral34/td_joining_knot.py -> /Game/TheDrop/Gear/SM_Gear_JoiningKnot).

  q.ue("unreal/Python/td_ue_cathedral34_things.py", tag="[TD things34]", who="lead")
"""
import os
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "td_ue_river27_rock.py"), encoding="utf-8") as f:
    code = f.read()
K = {"__file__": os.path.join(HERE, "td_ue_river27_rock.py"), "__name__": "td_ue_river27_rock"}
exec(compile(code[:code.rindex("\ntry:\n    main()")], "td_ue_river27_rock.py", "exec"), K)      # its helpers, without its main

TAG = K["TAG"] = "[TD things34]"
SRC = K["SRC"] = os.path.join(K["ROOT"], "export", "cathedral34")
DEST = "/Game/TheDrop/Props/Cathedral34"
MATS = DEST + "/Materials"
GEAR = "/Game/TheDrop/Gear"
eal, mel, tools, props, log, link = (K[k] for k in ("eal", "mel", "tools", "props", "log", "link"))
MP = unreal.MaterialProperty

# plastic and foam that has been underground: grain, rubbed edges are not needed at this size, dust and mud in patches laid from the place in the mesh
SMALL = """
float2 a = abs(N.x) > max(abs(N.y), abs(N.z)) ? P.yz : abs(N.y) > abs(N.z) ? P.xz : P.xy;
float3 g = Texture2DSample(TGri, TGriSampler, a / 9.0).rgb;
float m1 = Texture2DSample(TMud, TGriSampler, a / 41.0 + 0.3).a, m2 = Texture2DSample(TMud, TGriSampler, a / 13.0 + 0.7).a, grit = g.g / 0.2057;
float3 col = Colour.rgb * lerp(0.82, 1.12, saturate(grit * 0.6)) * lerp(0.86, 1.06, smoothstep(0.45, 0.80, m1));
float dirt = Dirt * smoothstep(0.52, 0.80, m1 * 0.6 + m2 * 0.4 + 0.10 * saturate(N.z));
col = lerp(col, float3(0.150, 0.118, 0.082) * lerp(0.7, 1.2, saturate(grit * 0.6)), dirt);
OutRough = clamp(lerp(Rough + 0.14 * (m2 - 0.6), 0.92, dirt), 0.05, 1.0);
OutN = N;
[branch] if (Film > 0.01)
{
    // a sleeping mat: the skin that the rollers left on the foam, a dimple at every centimetre, and dust as a film over all of it: thin where somebody lay, thick to the rim and in the creases of the roll
    float2 k = P.xy / 1.05;
    k.x += 0.5 * (abs(floor(k.y)) % 2.0);
    float2 d = frac(k) - 0.5;
    float near_ = saturate(1.6 - Dist / 260.0), bowl = saturate(1.0 - dot(d, d) / 0.15), rim = saturate(1.0 - min(27.0 - abs(P.y), 84.0 - abs(P.x)) / 10.0);
    float crease = pow(saturate(-sin(6.28318 * P.x / 21.0 + 4.8713)), 8.0), ly = P.y / 13.0, lx = (P.x + 8.0) / 60.0, lain = exp(-ly * ly - lx * lx * lx * lx);
    float film = saturate(0.56 + 0.42 * (m1 - 0.62) + 0.22 * (m2 - 0.62) + 0.26 * rim + 0.14 * crease - 0.16 * lain + 0.14 * (saturate(grit * 0.6) - 0.6));
    float3 foam = Colour.rgb * lerp(0.80, 1.10, saturate(grit * 0.6)) * lerp(1.0, 0.62, bowl * near_ * 0.6) * (1.0 - 0.35 * crease);
    col = lerp(foam, float3(0.176, 0.146, 0.108) * lerp(0.78, 1.12, saturate(grit * 0.6)), film * lerp(1.0, 0.80 + 0.35 * bowl, near_));
    OutRough = lerp(0.72, 0.95, film);
    if (N.z > 0.4) OutN = normalize(N + float3(d * (bowl > 0.0 ? 1.5 : 0.0), 0.0) * near_ * (1.0 - 0.35 * film));
}
return max(col, 0.002);
"""


def small():
    ct = unreal.CustomMaterialOutputType
    path = MATS + "/M_Cathedral34_Small"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Cathedral34_Small", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, used_with_nanite=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    vs, vd, tp, st = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialPositionTransformSource, unreal.MaterialSamplerType
    lp = ex("TransformPosition", -900, -300, transform_source_type=tp.TRANSFORMPOSSOURCE_WORLD, transform_type=tp.TRANSFORMPOSSOURCE_LOCAL)
    link(ex("WorldPosition", -1100, -300), "", lp, "")
    nl = ex("Transform", -900, -200, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(ex("VertexNormalWS", -1100, -200), "", nl, "")
    colour = ex("VectorParameter", -900, 0, parameter_name="Colour", default_value=unreal.LinearColor(0.1, 0.1, 0.1, 1.0))
    ins = {"P": (lp, ""), "N": (nl, ""), "Colour": (colour, "")}
    for i, (k, v) in enumerate((("Rough", 0.5), ("Dirt", 0.35), ("Film", 0.0))):
        ins[k] = (ex("ScalarParameter", -900, 180 + 50 * i, parameter_name=k, default_value=v), "")
    ins["Dist"] = (ex("PixelDepth", -900, 330), "")
    for i, (pin, at, kind) in enumerate((("TGri", K["HOLE"] + "Grit_BCH", st.SAMPLERTYPE_COLOR), ("TMud", "/Game/TheDrop/Props/River27/Textures/T_River27_Mud", st.SAMPLERTYPE_LINEAR_COLOR))):
        ins[pin] = (ex("TextureObject", -900, 360 + 80 * i, texture=eal.load_asset(at), sampler_type=kind), "")
    c = ex("Custom", -400, 0, code=SMALL, description="TD small things", output_type=ct.CMOT_FLOAT3)
    a = []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    o, o2 = unreal.CustomOutput(), unreal.CustomOutput()
    props(o, output_name="OutRough", output_type=ct.CMOT_FLOAT1)
    props(o2, output_name="OutN", output_type=ct.CMOT_FLOAT3)
    props(c, inputs=a, additional_outputs=[o, o2])
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    props(m, tangent_space_normal=False)
    nw = ex("Transform", -100, 120, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutN", nw, "")
    metal = ex("ScalarParameter", -400, 260, parameter_name="Metal", default_value=0.0)
    glow = ex("Multiply", -400, 360)
    link(colour, "", glow, "A")
    link(ex("ScalarParameter", -600, 420, parameter_name="Glow", default_value=0.0), "", glow, "B")
    for e, p, k in ((c, "", MP.MP_BASE_COLOR), (c, "OutRough", MP.MP_ROUGHNESS), (metal, "", MP.MP_METALLIC), (glow, "", MP.MP_EMISSIVE_COLOR), (nw, "", MP.MP_NORMAL)):
        if not mel.connect_material_property(e, p, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    out = {}
    for name, rgb, kw in (("Shell", (0.125, 0.128, 0.130), dict(Rough=0.48, Dirt=0.45)), ("Dark", (0.014, 0.014, 0.015), dict(Rough=0.42, Dirt=0.30)), ("Metal", (0.42, 0.42, 0.43), dict(Rough=0.38, Dirt=0.35, Metal=1.0)),
                          ("Glass", (0.004, 0.004, 0.006), dict(Rough=0.08, Dirt=0.0)), ("Lamp", (1.0, 0.90, 0.74), dict(Rough=0.3, Dirt=0.0, Glow=60.0)), ("Light", (0.04, 1.0, 0.16), dict(Rough=0.4, Dirt=0.0, Glow=6.0)),
                          ("Red", (0.55, 0.018, 0.012), dict(Rough=0.45, Dirt=0.2)), ("Tape", (0.62, 0.150, 0.016), dict(Rough=0.40, Dirt=0.40)), ("Foam", (0.040, 0.062, 0.043), dict(Rough=0.90, Dirt=0.85, Film=1.0))):
        path = MATS + "/MI_Cathedral34_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Cathedral34_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.set_material_instance_vector_parameter_value(i, "Colour", unreal.LinearColor(*rgb, 1.0))
        for k, v in kw.items():
            mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        out[name] = i
    return out


def prints():
    """A boot in the gypsum, as a decal: the crust is broken and pressed grey, a rim of crumbs stands round it. One picture, laid as it is and as in a mirror."""
    for n in ("T_Cathedral34_Print_N", "T_Cathedral34_Print_M"):
        f = os.path.join(SRC, n + ".png")
        if not os.path.exists(f):
            return
        tools.import_asset_tasks([K["task"](f, DEST + "/Textures", n)])
        x = eal.load_asset(DEST + "/Textures/" + n)
        props(x, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP if n.endswith("_N") else unreal.TextureCompressionSettings.TC_MASKS)
        eal.save_loaded_asset(x, False)
    path = MATS + "/M_Cathedral34_Print"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Cathedral34_Print", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    ct, st = unreal.CustomMaterialOutputType, unreal.MaterialSamplerType
    ins = {"UV": (ex("TextureCoordinate", -900, 0), ""), "Mirror": (ex("ScalarParameter", -900, 90, parameter_name="Mirror", default_value=0.0), ""),
           "TN": (ex("TextureObject", -900, 180, texture=eal.load_asset(DEST + "/Textures/T_Cathedral34_Print_N"), sampler_type=st.SAMPLERTYPE_NORMAL), ""),
           "TM": (ex("TextureObject", -900, 270, texture=eal.load_asset(DEST + "/Textures/T_Cathedral34_Print_M"), sampler_type=st.SAMPLERTYPE_MASKS), "")}
    c = ex("Custom", -400, 0, output_type=ct.CMOT_FLOAT3, description="TD boot in gypsum", code="""
float2 uv = float2(Mirror > 0.5 ? 1.0 - UV.x : UV.x, UV.y);
float3 n = Texture2DSample(TN, TNSampler, uv).xyz * 2.0 - 1.0;
n.z = sqrt(saturate(1.0 - dot(n.xy, n.xy)));
if (Mirror > 0.5) n.x = -n.x;
float3 m = Texture2DSample(TM, TMSampler, uv).rgb;
OutNormal = normalize(float3(n.xy * 1.5, n.z));
OutOpacity = saturate(m.r * 1.5 + m.g * 0.85);
return lerp(float3(0.62, 0.60, 0.555), float3(0.255, 0.240, 0.205), saturate(m.r * 1.15));
""")
    a = []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    outs = []
    for n, t in (("OutNormal", ct.CMOT_FLOAT3), ("OutOpacity", ct.CMOT_FLOAT1)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        outs.append(o)
    props(c, inputs=a, additional_outputs=outs)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    for e, o, k in ((c, "", MP.MP_BASE_COLOR), (c, "OutNormal", MP.MP_NORMAL), (c, "OutOpacity", MP.MP_OPACITY), (ex("Constant", -400, 300, r=0.9), "", MP.MP_ROUGHNESS)):
        if not mel.connect_material_property(e, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    for name, v in (("L", 0.0), ("R", 1.0)):
        path = MATS + "/MI_Cathedral34_Print" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Cathedral34_Print" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.set_material_instance_scalar_parameter_value(i, "Mirror", v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    log("boot prints: left and right")


def bring(dest, name, looks):
    f = os.path.join(SRC, name + ".fbx")
    if not os.path.exists(f):
        return
    K["DEST"] = dest
    K["bring"]([(name, f)])
    s = eal.load_asset(dest + "/" + name)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + name)
        return
    slots = [str(m.material_slot_name) for m in s.get_editor_property("static_materials")]
    for i, n in enumerate(slots):
        k = n.split(".")[0]
        if k in looks:
            s.set_material(i, looks[k])
        else:
            unreal.log_warning("%s %s: nothing for the slot %s" % (TAG, name, n))
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (name, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


try:
    prints()
    looks = small()
    for n in ("Drone", "Rotor", "Mat"):
        bring(DEST, "SM_Cathedral34_" + n, looks)
    rope = "/Game/TheDrop/Materials/M_TD_Rope"
    looks["Rope"] = eal.load_asset(rope) if eal.does_asset_exist(rope) else looks["Tape"]
    bring(GEAR, "SM_Gear_JoiningKnot", looks)
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
