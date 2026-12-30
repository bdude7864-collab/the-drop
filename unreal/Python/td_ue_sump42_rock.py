"""THE DROP - brings the rock of mission 4.2 "The Sump" into the project: export/sump42 (blender/sump42) -> /Game/TheDrop/Props/Sump42.

  q.ue("unreal/Python/td_ue_sump42_rock.py", tag="[TD sump42]", who="garage", timeout=1200)          imports what is newer than its asset
  TD_SUMP42=Rock_03,Bank does only the meshes named, TD_SUMP42=Master only the material, TD_SUMP42=all everything again.

Only the rock: the diving things in the same folder belong to td_ue_sump42_dive.py.

Rock_00 to Rock_11, Bank and Shore have their origin in the frame of the mission (the water's edge at Camp 5, water at 0): all of them are placed at the level's origin, unturned.

M_Sump42_Rock is laid on in the passage's own directions, which every point carries (UV 0 along and across, UV 1 the height in the pile of beds and a code, UV 2 direction and slope): so the scallops
lie with the stream, the lines of the beds run on through every bend, and no wall is a mixture of two pictures. Parameters: Silt (0 to 1; between s 90 and 190 the points themselves lift it to 0.8),
Film (1: dried mud up to the line of the last high water, 1.4 m), Water (the height of the water in the mesh's own frame, cm; a great number: always under water), Tone, Crest (how much
the scallops stand out; at 1 their crests look like a net of light in the lamp).
Instances: MI_Sump42_Rock (passage), MI_Sump42_Bank, MI_Sump42_Shore, MI_Sump42_Flake (never any silt on it), MI_Sump42_Rubble.
"""
import os
import re
import traceback

import unreal

TAG = "[TD sump42]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "sump42"), "/Game/TheDrop/Props/Sump42"
MATS = DEST + "/Materials"
HOLE, RIVER = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_", "/Game/TheDrop/Props/River27/Textures/T_River27_"
LIME_MEAN, GRIT_MEAN = 0.3377, 0.2057                                   # how bright those two tiles are on the average, linear
ONLY = [s for s in os.environ.get("TD_SUMP42", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
WEARS = (("Bank", "MI_Sump42_Bank"), ("Shore", "MI_Sump42_Shore"), ("Rubble", "MI_Sump42_Rubble"), ("Flake", "MI_Sump42_Flake"), ("Shrimp", "M_Sump42_Shrimp"), ("Rock", "MI_Sump42_Rock"))
MINE = re.compile(r"(Rock_\d\d|Bank|Bank_Walk|Shore|Flake|Flake_B|Flake_C|Rubble|Shrimp)$")
WALK = {"SM_Sump42_Bank": "SM_Sump42_Bank_Walk"}                         # what a foot meets instead of the stones
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o, k, e))


ROCK = """
// one tile of scallops, laid from the three sides; turn -1 lays its mirror picture, so that two layers never fall together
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
};
TDShell L;
L.N = H.N; L.W = H.W; L.P = P; L.PX = PX; L.PY = PY; L.S = H.S;
float code = UV1.y, lift = code < 0.95 ? saturate(code / 0.9) : 0.0, fresh = saturate(-code), river = code > 0.97 && code < 2.02 ? 1.0 : 0.0, tint = saturate(code - 1.0), wood = smoothstep(2.4, 2.6, code);
float cav = VC.r, laid = VC.g, gravel = VC.b, black = VA, up = normalize(NW).z, z = PL.z - Water, px = max(length(PX), length(PY)), beds = 1.0 - H.W.z;
// noise that knows no direction; walls and roof share one picture of it, so that nothing begins at an edge
float2 far = float2(P.x, 0.75 * (P.y + P.z)), fx = float2(PX.x, 0.75 * (PX.y + PX.z)), fy = float2(PY.x, 0.75 * (PY.y + PY.z));
float m1 = TMud.SampleGrad(H.S, far / 2400.0, fx / 2400.0, fy / 2400.0).a;
float m2 = TMud.SampleGrad(H.S, far / 1200.0 + float2(0.31, 0.217), fx / 1200.0, fy / 1200.0).a;
float n7 = TMud.SampleGrad(H.S, far / 600.0 + float2(0.17, 0.119), fx / 600.0, fy / 600.0).a;
// the lines of the beds
float strk = TMud.SampleGrad(H.S, float2(P.x / 2400.0, P.z / 210.0), float2(PX.x / 2400.0, PX.z / 210.0), float2(PY.x / 2400.0, PY.z / 210.0)).a;
float thin = TMud.SampleGrad(H.S, float2(P.x / 1200.0 + 0.4, P.z / 48.0), float2(PX.x / 1200.0, PX.z / 48.0), float2(PY.x / 1200.0, PY.z / 48.0)).a;
// scallops as long as a finger and as long as a hand
float2 Qa, Qb, Qc; float3 Ga, Gb, Gc;
L.Lay(TShl, 120.0, 0.0, 1.0, Qa, Ga);
L.Lay(TShl, 200.0, float2(0.37, 0.61), -1.0, Qb, Gb);
L.Lay(TShl, 48.0, float2(0.13, 0.77), -1.0, Qc, Gc);
float b = smoothstep(0.50, 0.76, n7 + 0.30 * (Qb.x - Qa.x));
float h = lerp(Qa.x, Qb.x, b), ao = lerp(Qa.y, Qb.y, b);
float3 G = lerp(Ga, Gb, b);
h = 0.78 * h + 0.22 * Qc.x;
ao *= lerp(1.0, Qc.y, 0.4);
G = (G * 0.95 + Gc * 0.35) * Crest * lerp(0.35, 1.0, smoothstep(0.42, 0.72, m2));
float close = saturate(1.0 - (Dist - 150.0) / 500.0), near_ = saturate(1.0 - (Dist - 90.0) / 300.0);
float4 c, q; float3 g;
H.Shift = 0;
H.Ground(TLimC, TLimN, 400.0, c, q, g);
float lum = clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.45, 1.6), lum2 = 1.0, grit = 1.0;
G += g * 0.45;
float3 gg = 0;
[branch] if (close > 0.01)
{
    H.Ground(TGriC, TGriN, 80.0, c, q, g);
    grit = lerp(1.0, c.g / GritMean, close);
    gg = g * close;
    G += gg * 0.8;
}
[branch] if (near_ > 0.01)
{
    H.Shift = float2(0.30, 0.70);
    H.Ground(TLimC, TLimN, 100.0, c, q, g);
    H.Shift = 0;
    lum2 = lerp(1.0, clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.5, 1.6), near_);
    G += g * 0.6 * near_;
}
// the stone: buff, in places grey, darker and lighter bed by bed
float3 col = lerp(float3(0.400, 0.345, 0.255), float3(0.300, 0.262, 0.196), smoothstep(0.45, 0.80, m1));
col = lerp(col, float3(0.215, 0.205, 0.182), 0.80 * smoothstep(0.50, 0.74, m2));
col *= lerp(1.0, lerp(0.66, 1.16, smoothstep(0.40, 0.78, strk)), beds) * lerp(1.0, 0.62, beds * 0.8 * smoothstep(0.71, 0.80, thin));
col *= lerp(1.0, 0.62 + 0.38 * grit, close * 0.8) * lerp(0.42, 1.0, 0.6 * lum + 0.4) * lerp(1.0, lum2, 0.45) * lerp(1.0, lerp(0.72, 1.08, smoothstep(0.08, 0.75, h)), Crest) * lerp(0.52, 1.06, smoothstep(0.18, 0.72, cav));
// chert: strings of black lumps in three of the beds, each with a pale skin
static const float2 Chert[3] = { float2(44.5, 2.6), float2(102.0, 3.0), float2(-74.0, 2.4) };
float chert = 0.0, bulge = 0.0;
[branch] if (river + wood + gravel < 0.5)
{
    for (int i = 0; i < 3; i++)
    {
        float d = P.z - Chert[i].x - 5.0 * (n7 - 0.6);
        [branch] if (abs(d) < 14.0)
        {
            float w = TMud.SampleGrad(H.S, float2(P.x / 600.0 + 0.37 * i, P.y / 600.0 + 0.13 * i + 0.5), PX.xy / 600.0, PY.xy / 600.0).a, on = smoothstep(0.62, 0.74, w), th = Chert[i].y * (0.25 + 0.95 * on) * step(0.02, on) * smoothstep(0.15, 0.55, beds);
            float e = abs(d) - 1.6 * (h - 0.5);
            [branch] if (th > 0.4)
            {
                chert = max(chert, saturate((th - e) / max(px, 0.25) + 0.5));
                bulge += e < th ? 0.85 * clamp(d / th, -1.0, 1.0) * beds : 0.0;
                float r = (e - th) / 0.55;
                col *= 1.0 + 0.30 * exp(-r * r) * beds * saturate(1.2 / max(px, 0.3));
            }
        }
    }
}
// manganese: a soot of its own on what hangs over, darkest in the hollows
float mn = smoothstep(0.38, 0.86, black + (n7 - 0.6) + 0.35 * (m2 - 0.6) + 0.30 * (0.5 - h) + 0.18 * (strk - 0.6)) * smoothstep(0.35, -0.15, H.N.z);
col = lerp(col, float3(0.030, 0.027, 0.024) * (0.6 + 0.5 * grit), max(chert * 0.94, mn * 0.72));
G.z += clamp(bulge, -1.0, 1.0);
// a face that broke today
col = lerp(col, float3(0.47, 0.43, 0.36) * (0.75 + 0.3 * lum), fresh);
// brown silt on what looks up, a film of it on the rest
float sil = saturate(Silt + (0.8 - Silt) * lift * step(0.001, Silt));
float s = smoothstep(0.92 - 0.78 * sil, 1.12 - 0.62 * sil, up + 0.55 * (n7 - 0.6) + 0.30 * (m2 - 0.6) + 0.16 * (0.5 - h) + 0.30 * (0.5 - cav));
s = max(s, laid * smoothstep(0.25, 0.60, up) * (1.0 - wood));
s = max(s, 0.42 * sil * smoothstep(-0.35, 0.75, up) * (0.6 + 0.8 * (1.0 - h)));
float2 Qm; float3 Gm;
L.Lay(TMud, 300.0, float2(0.21, 0.37), 1.0, Qm, Gm);
float3 brown = float3(0.128, 0.103, 0.073) * (0.62 + 0.42 * Qm.x + 0.18 * grit);
col = lerp(col, brown, s * 0.95);
G = lerp(G, Gm * 0.6 + gg * 0.25, s * 0.92);
// gravel of the river
[branch] if (gravel > 0.01)
{
    H.Ground(TGraC, TGraN, 240.0, c, q, g);
    float w = smoothstep(0.35, 0.65, gravel + 0.5 * (c.a - 0.5));
    col = lerp(col, lerp(dot(c.rgb, float3(0.30, 0.55, 0.15)), c.rgb, 0.72) * 0.86, w);
    G = lerp(G, g * 1.1, w);
}
// a stone that the river has rolled, and wood
[branch] if (river > 0.5)
{
    float3 r = lerp(float3(0.310, 0.262, 0.188), float3(0.185, 0.180, 0.165), smoothstep(0.10, 0.50, tint));
    r = lerp(r, float3(0.205, 0.135, 0.098), smoothstep(0.80, 0.82, tint) * smoothstep(0.91, 0.90, tint));
    r = lerp(r, float3(0.070, 0.066, 0.060), smoothstep(0.92, 0.93, tint));
    r *= lerp(0.6, 1.0, 0.5 * lum2 + 0.5 * lum) * lerp(0.55, 1.05, smoothstep(0.1, 0.8, cav)) * lerp(1.0, 0.7 + 0.3 * grit, close);
    col = lerp(r, brown, 0.35 * smoothstep(0.35, 1.0, up + 0.5 * (n7 - 0.6)));
    G *= 0.30;
}
col = lerp(col, float3(0.115, 0.088, 0.060) * (0.55 + 0.6 * laid + 0.2 * grit), wood);
// what the high water has left: dried mud up to a line
float mark = z + 16.0 * (n7 - 0.6) + 9.0 * (m2 - 0.6) + 4.0 * (h - 0.5), rim = (mark - 133.0) / 7.0;
float film = Film * smoothstep(142.0, 136.0, mark) * smoothstep(6.0, 30.0, z) * (0.34 + 0.42 * smoothstep(0.45, 0.72, n7 + 0.25 * (0.5 - h)) + 0.35 * exp(-rim * rim) + 0.25 * smoothstep(0.0, 0.6, up));
film = clamp(film * (1.0 - gravel) * (1.0 - river) * (1.0 - wood), 0.0, 0.92);
col = lerp(col, float3(0.186, 0.148, 0.104) * (0.62 + 0.42 * Qm.x + 0.18 * grit), film);
G = lerp(G, G * 0.55 + Gm * 0.25, film);
// water: a hand's breadth above it the rock is wet; under it nothing shines
float line_ = z + 10.0 * (n7 - 0.6) + 6.0 * (m2 - 0.6), wet = smoothstep(17.0, 9.0, line_), under = smoothstep(1.0, -1.5, z);
col *= lerp(1.0, 0.62, max(wet, under));
// where the world ends there is no light: the openings at the back of the bank, the sides and the top of the cliff
col *= smoothstep(0.0, 0.085, cav);
OutRough = lerp(lerp(0.90, 0.52, wet), 0.85, under);
OutSpec = lerp(lerp(0.30, 0.42, wet), 0.12, under) * saturate(ao * 1.4 - 0.1);
OutAO = saturate(ao * lerp(0.35, 1.0, smoothstep(0.10, 0.60, cav)));
G -= H.N * dot(H.N, G);
G *= min(1.0, 1.2 / max(length(G), 0.001));
OutNormal = normalize(NLn + Es * G.x + Eu * G.y + Ev * G.z);
return max(col * Tone, 0.002);
"""
FRAME = """
// the passage's own directions in the mesh's frame: along it, to the right, up
float sa, ca, sb, cb;
sincos(UV2.x, sa, ca);
sincos(UV2.y, sb, cb);
float3 Es = float3(cb * ca, cb * sa, sb), Eu = float3(-sa, ca, 0.0), Ev = cross(Es, Eu), NLn = normalize(NL);
float3 N = float3(dot(NLn, Es), dot(NLn, Eu), dot(NLn, Ev)), P = PQ * 100.0, PX = QX * 100.0, PY = QY * 100.0;
"""


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        warn("link failed: %s.%s to %s" % (a.get_name(), out, pin))


def material(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    return m


def maker(m):
    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    return ex


def custom(ex, code, what, ins, outs, x=0, y=0):
    """A node of HLSL with its wires."""
    ct = unreal.CustomMaterialOutputType
    c = ex("Custom", x, y, code=code, description=what, output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, w in outs:
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=getattr(ct, "CMOT_FLOAT%d" % w))
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    return c


def master():
    with open(os.path.join(ROOT, "unreal", "Python", "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = material("M_Sump42_Rock")
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)
    ex = maker(m)
    vs, vd, st, mp = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.MaterialProperty
    ins = {}
    uv = [ex("TextureCoordinate", -1700, -700 + 90 * i, coordinate_index=i) for i in range(3)]
    ins["UV1"], ins["UV2"] = (uv[1], ""), (uv[2], "")
    first = ex("ComponentMask", -1480, -610, r=True, g=False, b=False, a=False)
    link(uv[1], "", first, "")
    place = ex("AppendVector", -1280, -700)
    link(uv[0], "", place, "A")
    link(first, "", place, "B")
    ins["PQ"] = (place, "")
    for cls, pin, y in (("DDX", "QX", -640), ("DDY", "QY", -560)):
        d = ex(cls, -1000, y)
        link(place, "", d, "")
        ins[pin] = (d, "")
    wp = ex("WorldPosition", -1480, -400)
    lp = ex("TransformPosition", -1280, -400, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["PL"] = (lp, "")
    nw = ex("VertexNormalWS", -1480, -300)
    nl = ex("Transform", -1280, -300, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(nw, "", nl, "")
    ins["NW"], ins["NL"] = (nw, ""), (nl, "")
    dist = ex("Distance", -1280, -200)
    link(wp, "", dist, "A")
    link(ex("CameraPositionWS", -1480, -200), "", dist, "B")
    ins["Dist"] = (dist, "")
    vc = ex("VertexColor", -1280, -100)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i, (k, v) in enumerate((("Silt", 0.32), ("Film", 0.0), ("Water", 0.0), ("Tone", 0.60), ("Crest", 0.70), ("LimeMean", LIME_MEAN), ("GritMean", GRIT_MEAN))):
        ins[k] = (ex("ScalarParameter", -1280, 20 + 50 * i, parameter_name=k, default_value=v), "")
    for i, (pin, at, colour) in enumerate((("TShl", RIVER + "Shell", False), ("TMud", RIVER + "Mud", False), ("TLimC", HOLE + "Limestone_BCH", True), ("TLimN", HOLE + "Limestone_NRA", False), ("TGriC", HOLE + "Grit_BCH", True),
                                           ("TGriN", HOLE + "Grit_NRA", False), ("TGraC", HOLE + "Gravel_BCH", True), ("TGraN", HOLE + "Gravel_NRA", False))):
        ins[pin] = (ex("TextureObject", -1280, 420 + 70 * i, texture=eal.load_asset(at), sampler_type=st.SAMPLERTYPE_COLOR if colour else st.SAMPLERTYPE_LINEAR_COLOR), "")
    c = custom(ex, FRAME + sides + ROCK, "TD limestone that a river has worn", ins, (("OutRough", 1), ("OutAO", 1), ("OutSpec", 1), ("OutNormal", 3)))
    out = ex("Transform", 300, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    for e, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutSpec", mp.MP_SPECULAR), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (out, "", mp.MP_NORMAL)):
        if not mel.connect_material_property(e, o, k):
            warn("cannot wire %s" % k)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    never = -100000.0                                                # no height of the water at all: MI_Sump42_Flake and _Rubble are always under it
    for n, v in (("MI_Sump42_Rock", {}), ("MI_Sump42_Bank", dict(Silt=0.22, Film=1.0)), ("MI_Sump42_Shore", dict(Silt=0.26)), ("MI_Sump42_Flake", dict(Silt=0.0, Water=-never, Crest=0.45)), ("MI_Sump42_Rubble", dict(Silt=0.62, Water=-never, Crest=0.45))):
        path = MATS + "/" + n
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(n, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        for k, x in v.items():
            mel.set_material_instance_scalar_parameter_value(i, k, x)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    s = mel.get_statistics(m)
    log("M_Sump42_Rock: %d pixel instructions, %d samplers" % (s.num_pixel_shader_instructions, s.num_samplers))


def shrimp():
    """White and waxy, light goes through it; the gut shows as a brown line, thin parts take the colour of the ground."""
    m = material("M_Sump42_Shrimp")
    props(m, shading_model=unreal.MaterialShadingModel.MSM_SUBSURFACE)
    ex, mp = maker(m), unreal.MaterialProperty
    vc = ex("VertexColor", -900, 0)
    a = ex("Constant3Vector", -900, -300, constant=unreal.LinearColor(0.66, 0.62, 0.54, 1.0))
    b = ex("Constant3Vector", -900, -200, constant=unreal.LinearColor(0.30, 0.19, 0.09, 1.0))
    c = ex("Constant3Vector", -900, -100, constant=unreal.LinearColor(0.40, 0.36, 0.29, 1.0))
    col = custom(ex, "return lerp(lerp(A, C, 0.45 * T), B, 0.75 * R);", "TD a shrimp that has never seen light", {"A": (a, ""), "B": (b, ""), "C": (c, ""), "R": (vc, "R"), "T": (vc, "G")}, (), -500, -200)
    for e, k in ((col, mp.MP_BASE_COLOR), (ex("Constant3Vector", -500, 0, constant=unreal.LinearColor(0.80, 0.72, 0.58, 1.0)), mp.MP_SUBSURFACE_COLOR), (ex("Constant", -500, 120, r=0.42), mp.MP_ROUGHNESS),
                 (ex("Constant", -500, 180, r=0.30), mp.MP_SPECULAR), (ex("Constant", -500, 240, r=0.28), mp.MP_OPACITY)):
        if not mel.connect_material_property(e, "", k):
            warn("cannot wire %s" % k)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def bring(names):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def finish(n):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        warn("FAILED: mesh " + n)
        return
    plain = n.endswith("_Walk")
    wears = next(m for k, m in WEARS if n[len("SM_Sump42_"):].startswith(k))
    mat = eal.load_asset(MATS + "/" + wears) if eal.does_asset_exist(MATS + "/" + wears) else None
    if mat is None:
        warn("%s has no material %s" % (n, wears))
    for i in range(len(s.get_editor_property("static_materials"))):
        s.set_material(i, mat)
    if n in WALK:
        props(s, complex_collision_mesh=eal.load_asset(DEST + "/" + WALK[n]))
    if "Flake" in n:                                                 # these fall: a box, so that they can do it as bodies too
        ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        ed.remove_collisions(s)
        ed.add_simple_collisions(s, unreal.ScriptCollisionShapeType.BOX)
        props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    elif "Shrimp" not in n:
        props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=not plain and "Shrimp" not in n)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, %.1f MB, wears %s" % (n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, os.path.getsize(disk(DEST + "/" + n)) / 1e6, wears))


def probe():
    """Does a foot stand on the bank, and does a hand find the bottom of the pool where he puts his face in? x, y, the height that is wanted, how exactly (cm)."""
    n = DEST + "/SM_Sump42_Bank"
    if not eal.does_asset_exist(n):
        return
    sub, far = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.Vector(900000.0, 900000.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    a, said = sub.spawn_actor_from_object(eal.load_asset(n), far), []
    for x, y, want, by in ((-700, -90, 49, 9), (-400, 0, 30, 9), (-100, 60, 9, 7), (-45, -115, 14, 2), (42, -25, -23, 5), (-300, 330, -60, 9)):
        p = far + unreal.Vector(x, y, 95.0)
        hit = unreal.SystemLibrary.line_trace_single(w, p, p - unreal.Vector(0.0, 0.0, 400.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        z = None if t is None else next(q for q in ([t[4]] if isinstance(t[4], unreal.Vector) else list(t)) if isinstance(q, unreal.Vector)).z
        said.append("%s(%d %d) %s" % ("" if z is not None and abs(z - want) <= by else "OFF ", x, y, "nothing" if z is None else "%.0f" % z))
    sub.destroy_actor(a)
    log("the bank's ground: " + ", ".join(said))


def main():
    every = "all" in ONLY
    if every or "Master" in ONLY or not eal.does_asset_exist(MATS + "/M_Sump42_Rock"):
        master()
    if every or "Master" in ONLY or not eal.does_asset_exist(MATS + "/M_Sump42_Shrimp"):
        shrimp()
    names = []
    for f in sorted(os.listdir(SRC)):
        n = f[:-4]
        if not (f.startswith("SM_Sump42_") and f.endswith(".fbx")):
            continue
        k = n[len("SM_Sump42_"):]
        if not MINE.match(k):                                         # others put their things of this mission into the same folder
            continue
        old = not eal.does_asset_exist(DEST + "/" + n) or os.path.getmtime(os.path.join(SRC, f)) > os.path.getmtime(disk(DEST + "/" + n))
        if every or (k in ONLY if ONLY else old):
            names.append(n)
    names.sort(key=lambda n: not n.endswith("_Walk"))                  # first what others stand on
    for n in names:
        bring([n])
        finish(n)
    if any("Bank" in n for n in names):
        probe()


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
