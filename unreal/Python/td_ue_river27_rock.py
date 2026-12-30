"""THE DROP - brings the rock of mission 2.7 "The River" into the project: export/river27 (blender/river27/td_river27_rock.py) -> /Game/TheDrop/Props/River27.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_river27_rock.py", "[TD rock27]", who, {"TD_ONLY": "Master,Gallery"})

TD_ONLY picks by the beginning of the name: Master (the tiles of scallops and of clay, M_River27_Rock, MI_River27_Rock, MI_River27_Pool), Pool (puts the last one on the rock of mission 2.8), Gallery (with _Far, _Roof, _Bed), Camp3, PitchHead, Gap, ShellPassage, Spike (with SpikeTop),
Stump, Boulder. A seen piece carries its _Walk shape as complex collision.

M_River27_Rock lays everything from the place in the world: scallops in three sizes, cream stone, grey clay in the hollows up to ClayZ, wet and shining under WetZ (both world centimetres; the water
stands at -30100). Crest: how much the crests between the scallops stand out; where lamps are strong and water moves they look like light that it throws up, so the pool of mission 2.8 has little
of them and instead veins of calcite (Vein): few, thin, sharp, broken off, along the joints. The mesh says only: UV1.x 1 rock, up to 2 scallops as small as a hand, 3 sand, 4 the river's bed; UV2.x a face that broke today; colour: edge or hollow, water that runs down, clay, dark.
"""
import os
import re
import traceback

import unreal

TAG = "[TD rock27]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "river27"), "/Game/TheDrop/Props/River27"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
HOLE = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_"
LIME_MEAN, GRIT_MEAN = 0.3377, 0.2057                                   # how bright those two tiles are on the average, linear
WATER = -30100.0                                                     # where the river stands, world cm
PIECES = ("Gallery", "Gallery_Far", "Gallery_Roof", "Gallery_Bed", "Camp3", "PitchHead", "Gap", "ShellPassage", "Spike", "Stump", "SpikeTop", "Boulder_A", "Boulder_B", "Boulder_C")
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


RESIDENT = 0                                                         # kB of a Nanite mesh that are always there


def log(m):
    unreal.log("%s %s" % (TAG, m))


def wanted(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_error("%s %s.%s: %s" % (TAG, o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


ROCK = """
// scallops: one tile, laid from the three sides; turn -1 lays its mirror picture, so that two layers never fall together
struct TDShell
{
    float3 N, W, P, PX, PY; SamplerState S;
    void Side(Texture2D T, float2 uv, float2 dx, float2 dy, float3 A, float3 B, float w, inout float2 Q, inout float3 G)
    {
        [branch] if (w > 0.015)
        {
            float4 q = T.SampleGrad(S, uv, dx, dy);
            float2 n = q.xy * 2.0 - 1.0;
            n /= max(sqrt(saturate(1.0 - dot(n, n))), 0.25);
            G += w * (A * n.x + B * n.y);
            Q += w * q.zw;
        }
    }
    void Lay(Texture2D T, float cm, float2 shift, float turn, out float2 Q, out float3 G)
    {
        Q = 0; G = 0;
        float3 p = P / cm, dx = PX / cm, dy = PY / cm;
        float sx = (N.x < 0 ? -1.0 : 1.0) * turn, sy = (N.y < 0 ? 1.0 : -1.0) * turn;
        Side(T, float2(sx * p.y, -p.z) + shift, float2(sx * dx.y, -dx.z), float2(sx * dy.y, -dy.z), float3(0, sx, 0), float3(0, 0, -1), W.x, Q, G);
        Side(T, float2(sy * p.x + 0.37, -p.z) + shift, float2(sy * dx.x, -dx.z), float2(sy * dy.x, -dy.z), float3(sy, 0, 0), float3(0, 0, -1), W.y, Q, G);
        Side(T, float2(turn * p.x, p.y) + shift.yx, float2(turn * dx.x, dx.y), float2(turn * dy.x, dy.y), float3(turn, 0, 0), float3(0, 1, 0), W.z, Q, G);
    }
    // a stain laid from two sides: a for the wall, b for the ground, w says how much of b. Where the rock turns over from one to the other the two fade into each other; a switch there cut the stains off along a line
    float Two(Texture2D T, float2 a, float2 ax, float2 ay, float2 b, float2 bx, float2 by, float w)
    {
        float r = 0.0;
        [branch] if (w < 0.995) r += (1.0 - w) * T.SampleGrad(S, a, ax, ay).a;
        [branch] if (w > 0.005) r += w * T.SampleGrad(S, b, bx, by).a;
        return r;
    }
};
TDShell L;
L.N = H.N; L.W = H.W; L.P = P; L.PX = PX; L.PY = PY; L.S = H.S;
float kind = UV1.x, fresh = saturate(UV2.x), cav = VC.r, runs = VC.g, mud = VC.b, dark = VA, z = P.z;
float level_ = smoothstep(0.60, 0.80, abs(H.N.z)), along = smoothstep(0.38, 0.62, abs(H.N.x) / (abs(H.N.x) + abs(H.N.y) + 0.0001));
float2 far = float2(dot(P.xy, float2(0.8, 0.6)), z), fx = float2(dot(PX.xy, float2(0.8, 0.6)), PX.z), fy = float2(dot(PY.xy, float2(0.8, 0.6)), PY.z);
float m1 = L.Two(TMud, far / 2900.0, fx / 2900.0, fy / 2900.0, P.xy / 2900.0, PX.xy / 2900.0, PY.xy / 2900.0, level_);
float m2 = L.Two(TMud, far / 1050.0 + 0.31, fx / 1050.0, fy / 1050.0, P.xy / 1050.0 + 0.31, PX.xy / 1050.0, PY.xy / 1050.0, level_);
float n7 = L.Two(TMud, far / 730.0 + 0.17, fx / 730.0, fy / 730.0, P.xy / 730.0 + 0.17, PX.xy / 730.0, PY.xy / 730.0, level_);
float2 d1 = float2(1.0 / 170.0, -1.0 / 2100.0);
float strk = m2;
[branch] if (level_ < 0.995) strk = lerp(L.Two(TMud, P.xz * d1, PX.xz * d1, PY.xz * d1, P.yz * d1, PX.yz * d1, PY.yz * d1, along), m2, level_);
float2 Qa, Qb, Qc; float3 Ga, Gb, Gc;
L.Lay(TShl, 256.0, 0.0, 1.0, Qa, Ga);
L.Lay(TShl, 371.0, float2(0.37, 0.61), -1.0, Qb, Gb);
float b = smoothstep(0.50, 0.76, n7 + 0.30 * (Qb.x - Qa.x));
float h = lerp(Qa.x, Qb.x, b), ao = lerp(Qa.y, Qb.y, b);
float3 G = lerp(Ga, Gb, b);
G *= Crest;
float tiny = kind < 2.2 ? saturate(kind - 1.0) : 0.0, t = max(tiny, 0.30);
L.Lay(TShl, 88.0, float2(0.13, 0.77), -1.0, Qc, Gc);
G = G * (1.0 - 0.55 * tiny) + Gc * (t * 0.9 * Crest);
h = lerp(h, 0.45 * h + 0.55 * Qc.x, t);
ao *= lerp(1.0, Qc.y, t * 0.8);
G *= lerp(0.45, 1.10, smoothstep(0.40, 0.74, m2)) * lerp(1.0, 0.70, smoothstep(700.0, 1500.0, z - Water));
float4 c, q; float3 g;
H.Shift = 0;
H.Ground(TLimC, TLimN, 400.0, c, q, g);
float lum = clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.55, 1.5);
// from a few steps away stone is still stone: its pits and its veins, and not only the clouds of colour in it
float steps = Grain * saturate(1.0 - (Dist - 900.0) / 1500.0), veined = 1.0;
G += g * (0.25 + 0.65 * steps);
[branch] if (steps > 0.01)
{
    veined = pow(clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.35, 1.8), 1.5);
    H.Shift = float2(0.53, 0.19);
    H.Ground(TLimC, TLimN, 170.0, c, q, g);
    H.Shift = 0;
    G += g * 0.55 * steps;
    veined *= pow(clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.4, 1.7), 0.9);
}
H.Ground(TGriC, TGriN, 80.0, c, q, g);
float grit = lerp(1.0, c.g / GritMean, saturate(1.0 - (Dist - 400.0) / 900.0)), close = saturate(1.0 - (Dist - 150.0) / 500.0), near_ = saturate(1.0 - (Dist - 90.0) / 300.0), fine = lerp(1.0, 0.60 + 0.40 * grit, close * 0.8);
float3 gg = g;
G += gg * close * 0.90;
// at arm's length the stone is rough: pits as small as a thumbnail, and its grain once more
[branch] if (near_ > 0.01)
{
    float2 Qd; float3 Gd;
    L.Lay(TShl, 27.0, float2(0.71, 0.19), 1.0, Qd, Gd);
    H.Shift = float2(0.30, 0.70);
    H.Ground(TLimC, TLimN, 115.0, c, q, g);
    H.Shift = 0;
    G += (Gd * 0.45 * Crest + g * 0.60) * near_;
    fine *= lerp(1.0, (0.68 + 0.60 * Qd.x) * pow(clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.5, 1.6), 0.8), near_ * 0.8);
}
// the stone: cream, in places grey, rust where water has run
float3 col = lerp(float3(0.375, 0.315, 0.230), float3(0.285, 0.240, 0.175), smoothstep(0.45, 0.80, m1));
col = lerp(col, float3(0.205, 0.187, 0.158), 0.75 * smoothstep(0.58, 0.80, m2 + 0.25 * (strk - 0.6)));
col = lerp(col, float3(0.245, 0.150, 0.074), 0.55 * smoothstep(0.68, 0.88, strk) * smoothstep(0.45, 0.70, n7));
col *= fine * lerp(0.55, 1.0, 0.5 * lum + 0.5) * lerp(0.90, lerp(0.70, 1.08, smoothstep(0.10, 0.75, h)), Crest) * lerp(0.62, 1.05, smoothstep(0.20, 0.75, cav));
col *= lerp(1.0, clamp(veined, 0.35, 1.7), steps);
// grey clay in the hollows as high as the last flood stood, and on what is level
float line_ = z + 85.0 * (n7 - 0.62) + 45.0 * (m2 - 0.62) + 22.0 * (strk - 0.62), below = smoothstep(ClayZ + 14.0, ClayZ - 10.0, line_);
float clay = below * smoothstep(0.78, 0.26, 0.75 * h + 0.45 * (cav - 0.55) + 0.75 * (m2 - 0.62) + 0.55 * (n7 - 0.62) + 0.08);
clay = max(clay, smoothstep(0.02, 0.30, mud * 1.25 - h * 0.55));
float rim = (line_ - ClayZ + 6.0) / 9.0;
clay = max(clay, 0.55 * below * exp(-rim * rim));
float sand = kind < 3.5 ? saturate(kind - 2.0) : 0.0;
float2 Qm = 0.5; float3 Gm = 0;                                     // its own relief: soft lumps, and craters where water drips
[branch] if (max(clay, sand) > 0.01) L.Lay(TMud, 330.0, float2(0.21, 0.37), 1.0, Qm, Gm);
col = lerp(col, float3(0.098, 0.088, 0.071) * (0.50 + 0.28 * Qm.x + 0.36 * grit), clay * 0.93);
G = lerp(G, Gm * 0.9 + gg * close * 0.3, clay * 0.88);
col = lerp(col, float3(0.225, 0.176, 0.112) * (0.62 + 0.26 * Qm.x + 0.42 * grit), sand);
G = lerp(G, Gm * 0.45 + gg * close * 0.5, sand * 0.95);
// veins of calcite in the joints: two families of steep planes; each vein is broken into lengths that stand a finger's breadth beside each other, and many lengths are missing
float vein = 0.0;
[branch] if (Vein > 0.01)
{
    for (int k = 0; k < 2; k++)
    {
        float3 J = k == 0 ? float3(0.927, 0.342, 0.151) : float3(-0.259, 0.951, -0.169), A1 = normalize(cross(J, float3(0.0, 0.0, 1.0))), A2 = cross(J, A1);
        float a_ = dot(P, A1), b_ = dot(P, A2), d_ = dot(P, J) + 3.5 * sin(a_ * 0.021 + 1.3 * k) + 2.0 * sin(b_ * 0.034 + 0.7) + 0.5 * sin(a_ * 0.19 + b_ * 0.07);
        float room = 250.0 + 90.0 * k, i_ = floor(d_ / room), r1 = frac(sin(i_ * 12.9898 + k * 37.7) * 43758.5453), r2 = frac(r1 * 71.31 + 0.37), r3 = frac(r1 * 313.7 + 0.11);
        float s_ = (b_ + 0.35 * a_ + 140.0 * r3) / (55.0 + 80.0 * r2), n_ = floor(s_), e_ = abs(frac(s_) - 0.5) * 2.0, q1 = frac(sin(n_ * 78.233 + i_ * 19.19 + k * 5.1) * 43758.5453), q2 = frac(q1 * 91.7 + 0.21);
        float half_ = (0.12 + 0.60 * r3 * q2) * smoothstep(1.0, 0.55, e_ + 0.25 * (Qc.x - 0.5)) * step(r1, 0.72) * step(0.34, q1), wide_ = max(abs(dot(PX, J)) + abs(dot(PY, J)), 0.04);
        float off_ = abs(d_ - (i_ + 0.2 + 0.6 * r2) * room - 2.4 * (q2 - 0.5));
        vein = max(vein, saturate((half_ - off_) / wide_ + 0.5) * saturate(half_ * 2.0 / wide_) * step(0.03, half_));
    }
    vein *= Vein * (1.0 - 0.9 * max(clay, sand));
    col = lerp(col, float3(0.365, 0.335, 0.280) * fine, vein * 0.85);
    G *= 1.0 - 0.7 * vein;
}
// wet
float wet = smoothstep(WetZ + 110.0, WetZ - 90.0, z + 150.0 * (n7 - 0.62) + 90.0 * (m2 - 0.62) + 60.0 * (strk - 0.62));
wet = max(wet, 0.70 * runs * smoothstep(0.45, 0.75, strk)) * (1.0 - 0.9 * sand);
float splash = smoothstep(140.0, 15.0, z - Water + 60.0 * (n7 - 0.62));
float rough = lerp(lerp(0.88, 0.62, clay), lerp(0.36, 0.46, clay), wet);
rough = lerp(rough, 0.20, splash * 0.8 * (1.0 - 0.6 * clay) * wet) + (0.5 - Qm.x) * 0.22 * clay;
col *= lerp(1.0, 0.50, wet);
col *= lerp(1.0, 0.58, splash * wet);                                // what the river keeps wet is darker still
OutSpec = lerp(0.35, 0.55, wet) * saturate(ao * 1.4 - 0.1);
// a face that broke today
col = lerp(col, float3(0.46, 0.42, 0.345) * (0.8 + 0.3 * lum), fresh);
rough = lerp(rough, 0.90, fresh);
col = lerp(col, 0.004, dark * 0.95);
rough = lerp(rough, 0.95, dark);
OutSpec *= 1.0 - 0.96 * dark;
OutAO = saturate(ao * lerp(0.55, 1.0, smoothstep(0.15, 0.70, cav)));
OutRough = clamp(rough, 0.06, 1.0);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G);
return max(col * Tone, 0.002);
"""


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("%s link failed: %s.%s to %s" % (TAG, a.get_name(), out, pin))


def master():
    for n in ("T_River27_Shell", "T_River27_Mud"):
        if not os.path.exists(os.path.join(SRC, n + ".png")):
            continue
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n)])
        t = eal.load_asset(TEX + "/" + n)
        # always there in full: the streamer does not see how large a Custom node lays it
        props(t, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, never_stream=True)
        eal.save_loaded_asset(t, False)
    path = MATS + "/M_River27_Rock"
    with open(os.path.join(ROOT, "unreal", "Python", "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_River27_Rock", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    vs, vd, st, mp, ct = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.MaterialProperty, unreal.CustomMaterialOutputType
    ins = {}
    # places in the mesh's own space, so that a boulder keeps its picture when it is turned; heights over the water come from the world
    wp = ex("WorldPosition", -1500, -600)
    lp = ex("TransformPosition", -1300, -600, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["PL"] = (lp, "")
    ins["PW"] = (wp, "")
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
    for i, (k, v) in enumerate((("Tone", 0.70), ("WetZ", WATER + 400.0), ("ClayZ", WATER + 420.0), ("Water", WATER), ("LimeMean", LIME_MEAN), ("GritMean", GRIT_MEAN), ("Crest", 1.0), ("Vein", 0.0), ("Grain", 0.0))):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i in (1, 2):
        ins["UV%d" % i] = (ex("TextureCoordinate", -650, -120 + 60 * i, coordinate_index=i), "")
    for i, (pin, at, colour) in enumerate((("TShl", TEX + "/T_River27_Shell", False), ("TMud", TEX + "/T_River27_Mud", False), ("TLimC", HOLE + "Limestone_BCH", True), ("TLimN", HOLE + "Limestone_NRA", False), ("TGriC", HOLE + "Grit_BCH", True), ("TGriN", HOLE + "Grit_NRA", False))):
        ins[pin] = (ex("TextureObject", -650, 400 + 70 * i, texture=eal.load_asset(at), sampler_type=st.SAMPLERTYPE_COLOR if colour else st.SAMPLERTYPE_LINEAR_COLOR), "")
    # SIDES_HLSL wants P; the heights in ROCK are the world's
    code = "float3 P = PL;\n" + sides + ROCK.replace("z = P.z;", "z = PW.z;")
    c = ex("Custom", 0, 0, code=code, description="TD limestone of the river cave", output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, t in (("OutRough", ct.CMOT_FLOAT1), ("OutAO", ct.CMOT_FLOAT1), ("OutSpec", ct.CMOT_FLOAT1), ("OutNormal", ct.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    out = ex("Transform", 300, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    for e, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutSpec", mp.MP_SPECULAR), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (out, "", mp.MP_NORMAL)):
        if not mel.connect_material_property(e, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    for n, q in (("MI_River27_Rock", dict(Crest=0.55, Grain=0.6, Vein=0.4)), ("MI_River27_Pool", dict(Crest=0.36, Vein=1.0))):
        path = MATS + "/" + n
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(n, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        for k, v in q.items():
            mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    s = mel.get_statistics(m)
    log("M_River27_Rock: %d pixel instructions, %d samplers" % (s.num_pixel_shader_instructions, s.num_samplers))


def bring(names):
    """names: (asset, file)"""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n, f in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(f, DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def finish(n, solid=None, nanite=True):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    rock = eal.load_asset(MATS + "/MI_River27_Rock")
    for i in range(len(s.get_editor_property("static_materials"))):
        s.set_material(i, rock)
    props(s, complex_collision_mesh=solid)
    props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite, target_minimum_residency_in_kb=RESIDENT if nanite else 0)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite, solid.get_name() if solid else "itself"))


# where a foot should stand, cm in the piece's own frame: x, y, from which height the line falls, the floor
FEET = {"Gallery": ((-320, -260, 200, 90), (-410, -260, 200, 90), (-900, -175, 200, 90), (-260, -175, 200, 90)), "Gallery_Far": ((-430, 1130, 300, 140), (-310, 1210, 300, 140), (360, 1200, 300, 140)),
        "Camp3": ((720, 1580, 700, 600), (940, 1740, 700, 600), (1380, 1470, 700, 600)), "PitchHead": ((-220, 0, 5400, 5300), (-1460, 0, 5400, 5300)), "Gap": ((1550, 68, -40, -137),), "ShellPassage": ((1860, 95, -80, -201), (3300, 253, -520, -657))}


def probe():
    sub, far = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.Vector(900000.0, 900000.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for k, at in FEET.items():
        m = eal.load_asset(DEST + "/SM_River27_" + k)
        if m is None or not wanted(k):
            continue
        a, said = sub.spawn_actor_from_object(m, far), []
        for x, y, z, want in at:
            p = far + unreal.Vector(x, y, z)
            hit = unreal.SystemLibrary.line_trace_single(w, p, p - unreal.Vector(0.0, 0.0, 500.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else None
            v = next((q for q in (t or ()) if isinstance(q, unreal.Vector)), None)
            z_ = None if t is None else (t[4] if isinstance(t[4], unreal.Vector) else v).z
            said.append("%s%d %d: %s, want %d" % ("" if z_ is not None and abs(z_ - want) < 9 else "OFF ", x, y, "nothing" if z_ is None else "%.0f" % z_, want))
        sub.destroy_actor(a)
        log("%s: %s" % (k, "; ".join(said)))


def resident():
    """So much of every mesh stays in memory. Else the first seconds show it coarse, and the lamp's shadow pages keep black fields of that."""
    for k in PIECES:
        s = eal.load_asset("%s/SM_River27_%s" % (DEST, k)) if eal.does_asset_exist("%s/SM_River27_%s" % (DEST, k)) else None
        if s is None:
            continue
        ns = s.get_editor_property("nanite_settings")
        props(ns, target_minimum_residency_in_kb=RESIDENT)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        log("SM_River27_%s: %d kB stay in memory" % (k, s.get_editor_property("nanite_settings").get_editor_property("target_minimum_residency_in_kb")))


def pool():
    """The rock of mission 2.8 wears this master too: with few crests, and with veins."""
    home, was, new = "/Game/TheDrop/Props/Pool28", MATS + "/MI_River27_Rock", eal.load_asset(MATS + "/MI_River27_Pool")
    for p in eal.list_assets(home, recursive=True):
        s = eal.load_asset(str(p).split(".")[0])
        if not isinstance(s, unreal.StaticMesh):
            continue
        at = [i for i, k in enumerate(s.get_editor_property("static_materials")) if k.get_editor_property("material_interface") and k.get_editor_property("material_interface").get_path_name().split(".")[0] in (was, MATS + "/MI_River27_Pool")]
        for i in at:
            s.set_material(i, new)
        if at:
            eal.save_loaded_asset(s, False)
            log("%s wears MI_River27_Pool" % s.get_name())


def main():
    if "Resident" in ONLY:
        resident()
    if wanted("Master"):
        master()
    if "Pool" in ONLY:
        pool()
    names = []
    for k in PIECES:
        for n in (k + "_Walk", k):
            f = os.path.join(SRC, "SM_River27_%s.fbx" % n)
            if wanted(k) and os.path.exists(f):
                names.append(("SM_River27_" + n, f))
    bring(names)
    for n, _ in names:
        plain = n.endswith("_Walk")
        finish(n, None if plain else eal.load_asset("%s/%s_Walk" % (DEST, n)), not plain)
    if names:
        probe()


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
