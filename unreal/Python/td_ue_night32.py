"""THE DROP - brings the rock of mission 3.2 "Night Work" into the project: export/night32 (blender/night32/td_night32.py) -> /Game/TheDrop/Props/Night32.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_night32.py", "[TD night32]", who, {"TD_ONLY": "Master,Shelf"})

TD_ONLY picks by the beginning of the name: Master (M_Night32_Rock and its instances for the shelf, the level and the heading), Shelf (or Shelf_A ...), Level, Heading.
All pieces stand at one place, the frame's origin: where the level comes out into the hole. A seen piece carries its _Walk shape as complex collision.
"""
import os
import re
import traceback

import unreal

TAG = "[TD night32]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "night32"), "/Game/TheDrop/Props/Night32"
MATS = DEST + "/Materials"
HOLE, U24, MUD = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_", "/Game/TheDrop/Props/Under24/Textures/T_Under24_", "/Game/TheDrop/Props/River27/Textures/T_River27_Mud"
LIME_MEAN, GRIT_MEAN = 0.3377, 0.2057                                   # how bright those two tiles are on the average, linear
PIECES = ("Shelf_A", "Shelf_B", "Shelf_C", "Shelf_D", "Level", "Heading")
TIMBER = "/Game/TheDrop/Props/Shaft31/Materials/MI_Shaft31_"            # the timber and the iron are those of mission 3.1
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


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


# the shelf follows a circle of 60 m: the shader works along it, out from it and up, so that no picture turns with it; the heading stands askew
FRAME = """
float3 es_ = float3(cos(Turn), sin(Turn), 0.0), eo_ = float3(-sin(Turn), cos(Turn), 0.0);
if (Bends > 0.5)
{
    float2 c_ = float2(P.x, 6000.0 - P.y);
    float l_ = length(c_), a_ = atan2(c_.x, c_.y), k_ = 6000.0 / l_;
    es_ = float3(cos(a_), sin(a_), 0.0); eo_ = float3(-sin(a_), cos(a_), 0.0);
    PX = float3(dot(PX, es_) * k_, dot(PX, eo_), PX.z);
    PY = float3(dot(PY, es_) * k_, dot(PY, eo_), PY.z);
    P = float3(a_ * 6000.0, 6000.0 - l_, P.z);
}
else
{
    PX = float3(dot(PX, es_), dot(PX, eo_), PX.z);
    PY = float3(dot(PY, es_), dot(PY, eo_), PY.z);
    P = float3(dot(P, es_), dot(P, eo_), P.z);
}
N = float3(dot(N, es_), dot(N, eo_), N.z);
"""

SHELL = """
// one tile laid from the three sides: rg its relief, ba what else it says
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
H.Shift = 0;
TDShell L;
L.N = H.N; L.W = H.W; L.P = P; L.PX = PX; L.PY = PY; L.S = H.S;
// along the shelf, and up the wall or in over the floor; in the levels it goes by the side that a place shows
float2 u_ = float2(P.x / 785.0, P.z - P.y), ux_ = float2(PX.x / 785.0, PX.z - PX.y), uy_ = float2(PY.x / 785.0, PY.z - PY.y);
if (Bends < 0.5)
{
    float3 an_ = abs(N);
    int s_ = an_.z > 0.7 ? 2 : an_.x > an_.y ? 0 : 1;
    u_ = s_ == 2 ? float2(P.x / 785.0, P.y) : s_ == 0 ? float2(P.y / 785.0, P.z) : float2(P.x / 785.0, P.z);
    ux_ = s_ == 2 ? float2(PX.x / 785.0, PX.y) : s_ == 0 ? float2(PX.y / 785.0, PX.z) : float2(PX.x / 785.0, PX.z);
    uy_ = s_ == 2 ? float2(PY.x / 785.0, PY.y) : s_ == 0 ? float2(PY.y / 785.0, PY.z) : float2(PY.x / 785.0, PY.z);
}
#define SPOTS(k, cm, o, o2) TMud.SampleGrad(H.S, float2(u_.x * (k) + (o), u_.y / (cm) + (o2)), float2(ux_.x * (k), ux_.y / (cm)), float2(uy_.x * (k), uy_.y / (cm))).a
"""

# seams of ironstone: how high their middle lies, how thick they are (m); the same list as in td_night32.py
SEAMS = [(-13.1, 0.35), (-9.4, 0.60), (-5.2, 0.25), (-2.3, 0.18), (1.42, 0.16), (3.55, 0.42), (6.9, 0.22), (10.3, 0.75), (14.6, 0.28), (18.2, 0.50), (22.7, 0.24), (26.4, 0.65)]
ROCK = """
const float2 SEAM[%d] = { %s };                                       // m: middle, thickness
float pick = saturate(UV1.x - 1.0), fresh = UV2.x, cav = VC.r, ledge = VC.b, z = P.z;
float n1 = SPOTS(0.6, 1400.0, 0.0, 0.0), n2 = SPOTS(3.0, 260.0, 0.31, 0.0), n3 = SPOTS(14.0, 61.0, 0.17, 0.0), s1 = SPOTS(2.0, 3300.0, 0.40, 0.0), s2 = SPOTS(6.0, 1700.0, 0.70, 0.30), s3 = SPOTS(1.1, 4700.0, 0.20, 0.60);
float close = saturate(1.0 - (Dist - 80.0) / 420.0), near_ = saturate(1.0 - (Dist - 60.0) / 220.0);
float4 c, q, qn; float3 g, gg, G, lg;
H.Ground(TGriC, TGriN, 60.0, c, q, gg);
float grit = c.g / GritMean;
// the picture of the rock comes round every 4 m: from one turn to the next it lies elsewhere, and most of its thin red beds are grey
float lift = floor(z / 400.0), f = frac(-z / 400.0) * 4.0, j = step(0.75, f) + step(2.1, f) + step(2.9, f);
H.P = P + float3(400.0 * frac(lift * 0.6180), 400.0 * frac(lift * 0.3710 + 0.3), 0.0);
H.Ground(TRokC, TRokN, 400.0, c, qn, G);
float lum = dot(c.rgb, float3(0.30, 0.55, 0.15)), red = smoothstep(0.15, 0.36, (c.r - c.b) / (c.r + c.b + 1e-4)), keep = step(0.72, frac(sin((lift * 4.0 + j) * 12.9898) * 43758.5453)), h = c.a, hr = c.a, k = 0.0;
float3 col = lerp(c.rgb, lum * float3(1.02, 0.98, 0.88), red * (1.0 - keep));
col = lerp(col, lerp(float3(lum, lum, lum), c.rgb, 0.72) * 0.62, red * keep);
[branch] if (pick > 0.02)
{
    H.Ground(TPikC, TPikN, 400.0, c, q, g);
    k = smoothstep(0.35, 0.65, pick + 0.5 * (c.a - hr));
    col = lerp(col, dot(c.rgb, float3(0.30, 0.55, 0.15)) * float3(1.0, 0.97, 0.88), k);
    G = lerp(G, g * 0.8, k);
    h = lerp(h, c.a, k);
}
H.P = P;
H.Shift = float2(0.30, 0.70);
H.Ground(TLimC, TLimN, 110.0, c, q, lg);
H.Shift = 0;
float l2 = clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.5, 1.6);
G += gg * close * 0.8 + lg * near_ * 0.5;
col *= lerp(1.0, 0.58 + 0.42 * grit, close * 0.8) * lerp(1.0, pow(l2, 0.8), near_ * 0.7) * lerp(0.62, 1.30, smoothstep(0.40, 0.85, 0.6 * n1 + 0.4 * n2)) * 1.05;
// seams of ironstone that swell and pinch out, and the rust that ran down from them
float iron = 0.0, run = 0.0, wave = 9.0 * (n3 - 0.62) + 7.0 * (n2 - 0.62) + 5.0 * (hr - 0.5), dip = z + 0.018 * P.x;
for (int i = 0; i < %d; i++)
{
    float a = SEAM[i].x, ln = clamp(0.55 + 0.60 * sin(P.x * 0.0027 + 5.1 * a) + 0.35 * sin(P.x * 0.0071 + 2.3 * a), 0.0, 1.25), half_ = 50.0 * SEAM[i].y * ln;
    float d = abs(dip - 100.0 * a + wave) - half_, under = 100.0 * a - half_ - dip;
    iron = max(iron, smoothstep(1.5, -1.5, d) * smoothstep(0.02, 0.12, ln));
    run = max(run, smoothstep(-2.0, 12.0, under) * exp(-max(under, 0.0) / (120.0 + 230.0 * frac(a * 7.31))) * smoothstep(0.1, 0.6, ln));
}
float3 ore = lerp(float3(0.066, 0.036, 0.022), float3(0.034, 0.024, 0.020), smoothstep(0.42, 0.70, 0.55 * n3 + 0.45 * (1.0 - hr))) * (0.45 + 0.55 * l2) * (0.5 + 0.5 * grit);
col = lerp(col, ore, iron);
G = G * (1.0 - 0.4 * iron) + lg * 0.7 * iron;
col = lerp(col, float3(0.070, 0.036, 0.019) * (0.5 + 0.5 * grit), 0.60 * run * smoothstep(0.52, 0.80, 0.55 * s1 + 0.45 * s2 + 0.10 * (n3 - 0.62)));
// black stripes, where water comes down all the year; not where it was cut, not where it fell a while ago
float ink = smoothstep(0.60, 0.78, 0.5 * s1 + 0.5 * s3 + 0.22 * (n2 - 0.62) + 0.12 * (n3 - 0.62)) * smoothstep(0.75, 0.35, H.N.z) * (1.0 - 0.8 * k) * (1.0 - 0.55 * fresh) * Ink;
col = lerp(col, float3(0.0165, 0.0160, 0.0145) * (0.6 + 0.4 * grit), ink * 0.82);
col *= 1.0 + 0.20 * fresh;
// a floor: trodden mud and grit with small stones in it, and no beds
float tread = smoothstep(0.72, 0.95, ledge + 0.25 * (n3 - 0.62)) * smoothstep(0.55, 0.80, H.N.z), low_ = 0.0;
[branch] if (tread > 0.02)
{
    H.Ground(TMucC, TMucN, 230.0, c, q, g);
    float3 mud = lerp(dot(c.rgb, 0.3333), c.rgb, 0.8) * lerp(0.70, 1.25, smoothstep(0.45, 0.80, 0.5 * n1 + 0.5 * n2)) * lerp(1.0, 0.60 + 0.40 * grit, close * 0.7) * 0.8;
    col = lerp(col, mud, tread);
    G = lerp(G, g + gg * close * 0.5, tread);
    qn.w = lerp(qn.w, q.w, tread);
    low_ = tread * smoothstep(0.62, 0.80, n2 + 0.2 * step(c.a, 0.45));
}
// it rains: water runs down in broad stripes, stands in the mud and hangs on every edge, and that is what a lamp finds
float wet = saturate(smoothstep(0.60, 0.82, s2 + 0.25 * (n2 - 0.62) + Wet) + Edges * smoothstep(0.66, 0.86, cav) + low_);
col *= lerp(0.86, 0.55, wet);
float ao = saturate(qn.w);
OutSpec = lerp(0.34, 0.50, wet) * saturate(ao * 1.4 - 0.2);
OutAO = saturate(ao * lerp(0.40, 1.0, smoothstep(0.10, 0.65, cav)));
OutRough = clamp(lerp(0.62, 0.24, wet), 0.08, 1.0);
G -= H.N * dot(H.N, G);
float3 n_ = normalize(H.N + G * lerp(1.05, 0.62, wet));
OutNormal = es_ * n_.x + eo_ * n_.y + float3(0.0, 0.0, n_.z);
return max(col * Tone, 0.0015);
""" % (len(SEAMS), ", ".join("float2(%.2f, %.2f)" % q for q in SEAMS), len(SEAMS))


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("%s link failed: %s.%s to %s" % (TAG, a.get_name(), out, pin))


def master(name, code, about, scalars, pictures, uvs=3):
    """A master that works in the piece's own space: P its place, PX and PY its steps from pixel to pixel, N; pictures: (pin, asset, colour)."""
    path = MATS + "/" + name
    with open(os.path.join(ROOT, "unreal", "Python", "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    vs, vd, st, mp, ct = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.MaterialProperty, unreal.CustomMaterialOutputType
    ps = unreal.MaterialPositionTransformSource
    ins = {}
    wp = ex("WorldPosition", -1500, -600)
    lp = ex("TransformPosition", -1300, -600, transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD, transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["P"] = (lp, "")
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
    for i, (k, v) in enumerate(scalars):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i in range(uvs):
        ins["UV%d" % i] = (ex("TextureCoordinate", -650, -120 + 60 * i, coordinate_index=i), "")
    for i, (pin, at, colour) in enumerate(pictures):
        t = eal.load_asset(at)
        if t is None:
            unreal.log_error("%s FAILED: no picture %s" % (TAG, at))
        ins[pin] = (ex("TextureObject", -650, 400 + 70 * i, texture=t, sampler_type=st.SAMPLERTYPE_COLOR if colour else st.SAMPLERTYPE_LINEAR_COLOR), "")
    c = ex("Custom", 0, 0, code=FRAME + sides + SHELL + code, description=about, output_type=ct.CMOT_FLOAT3)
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
    s = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (name, s.num_pixel_shader_instructions, s.num_samplers))


def masters():
    master("M_Night32_Rock", ROCK, "TD wet rock in the wall of the hole", (("Bends", 1.0), ("Turn", 0.0), ("Tone", 1.0), ("Wet", 0.10), ("Edges", 0.75), ("Ink", 1.0), ("LimeMean", LIME_MEAN), ("GritMean", GRIT_MEAN)),
           [("TMud", MUD, False), ("TGriC", HOLE + "Grit_BCH", True), ("TGriN", HOLE + "Grit_NRA", False), ("TLimC", HOLE + "Limestone_BCH", True), ("TLimN", HOLE + "Limestone_NRA", False), ("TRokC", U24 + "Rock_BCH", True),
            ("TRokN", U24 + "Rock_NRA", False), ("TPikC", U24 + "Pick_BCH", True), ("TPikN", U24 + "Pick_NRA", False), ("TMucC", U24 + "Muck_BCH", True), ("TMucN", U24 + "Muck_NRA", False)])
    for k, q in (("Shelf", {}), ("Level", dict(Bends=0.0, Wet=-0.02, Edges=0.35, Ink=0.35)), ("Heading", dict(Bends=0.0, Turn=1.2, Wet=-0.06, Edges=0.25, Ink=0.25))):
        n = "MI_Night32_" + k
        i = eal.load_asset(MATS + "/" + n) if eal.does_asset_exist(MATS + "/" + n) else tools.create_asset(n, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset(MATS + "/M_Night32_Rock"))
        for p, v in q.items():
            mel.set_material_instance_scalar_parameter_value(i, p, v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)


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
    slots = []
    for i, k in enumerate(s.get_editor_property("static_materials")):
        slot = str(k.get_editor_property("imported_material_slot_name"))
        at = MATS + "/MI_Night32_" + n.split("_")[2] if slot == "Rock" else TIMBER.replace("MI_", "M_") + slot if slot == "Brick" else TIMBER + slot
        if not eal.does_asset_exist(at):
            unreal.log_error("%s nothing for slot %s" % (TAG, slot))
            at = MATS + "/MI_Night32_Shelf"
        s.set_material(i, eal.load_asset(at))
        slots.append(slot)
    props(s, complex_collision_mesh=solid)
    props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite,
                                                                                                 solid.get_name() if solid else "itself"))


def main():
    if wanted("Master"):
        masters()
    names = []
    for k in PIECES:
        for n in (k + "_Walk", k):
            f = os.path.join(SRC, "SM_Night32_%s.fbx" % n)
            if wanted(k) and os.path.exists(f):
                names.append(("SM_Night32_" + n, f))
    bring(names)
    for n, _ in names:
        walk, solid = n.endswith("_Walk"), "%s/%s_Walk" % (DEST, n)
        finish(n, eal.load_asset(solid) if not walk and eal.does_asset_exist(solid) else None, not walk)


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
