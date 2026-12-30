"""THE DROP - the waterfall of mission 2.8 (L_M2_Pool): the river as it falls, the pool's face, the spray. blender/pool28/td_pool28_fall.py makes the meshes and the two pictures, here are their materials.

  q.ue("unreal/Python/td_ue_pool28_fall.py", tag="[TD pool28 fall]", who="garage", timeout=900)          imports what is newer than its asset
  TD_POOL28F=master writes the materials again, TD_POOL28F=all does everything again.

M_Pool28_Fall is a mask that is torn by a picture falling with the clock: closed and dark at the lip, white and in strings below; M_Pool28_Pool is black water with rings and with foam that opens into a net the
farther it has drifted; M_Pool28_Mist and M_Pool28_Drops are cards that turn to the eye. All of it is lit by lamps only. The scalar More (0.5) on M_Pool28_Fall says how much water comes.
"""
import os
import time
import traceback

import unreal

TAG = "[TD pool28 fall]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "pool28")
DEST = "/Game/TheDrop/Props/Pool28"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_POOL28F", "").split(",") if s]
MESHES = ("SM_Pool28_FallWater", "SM_Pool28_PoolWater", "SM_Pool28_Spray")
PICTURES = ("T_Pool28G_FallNoise", "T_Pool28G_Foam")

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S, C = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def wanted(*names):
    return not ONLY or "all" in ONLY or any(n in ONLY for n in names)


def stale(path, src):
    return "all" in ONLY or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


# ------------------------------------------------------------------ textures
def textures():
    todo = [n for n in PICTURES if os.path.exists(os.path.join(SRC, n + ".png")) and wanted(n) and stale(TEX + "/" + n, os.path.join(SRC, n + ".png"))]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n in todo])
    for n in todo:
        t = eal.load_asset(TEX + "/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_BC7, never_stream=True)
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))


# ------------------------------------------------------------------ materials
def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def link(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        warn("no link to " + to)


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        link(node, pin, c, n)
    return c


def finish(m, wires):
    for node, pin, prop in wires:
        if not mel.connect_material_property(node, pin, prop):
            warn("%s: cannot wire %s" % (m.get_name(), prop))
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), st.num_pixel_shader_instructions, st.num_samplers))
    return m


def fresh(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    return m


def kept(name, made):
    """The material, if it is there and was made by this version of its recipe."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    return None


FALL = """// Uv: metres along the lip, and (turned round on its way in) how long the water has been falling, seconds. How: how much goes over at this place, and which of the four curtains it is.
// The picture runs with the clock along the time of falling, so it is as slow at the lip and as fast below as water is
float t = 1.0 - Uv.y, k = 1.0 - How.y, x = Uv.x / 4.0 + 1.11 * k, run = frac(Now / 1.6), e = 0.006;
float4 a = Texture2DSample(Tex, TexSampler, float2(x, t / 1.6 - run));
float ax = Texture2DSample(Tex, TexSampler, float2(x + e, t / 1.6 - run)).r, ay = Texture2DSample(Tex, TexSampler, float2(x, t / 1.6 - run + 0.012)).r;
float thread = Texture2DSample(Tex, TexSampler, float2(1.7 * x + 0.31, 0.5 * t / 1.6 - frac(0.5 * Now / 1.6))).g;
float surge = Texture2DSample(Tex, TexSampler, float2(x + 0.13, t / 1.6 - run + 0.4)).b;
float age = saturate((t - 0.05) / 1.40);
float cover = 1.15 * How.x + 0.45 * (surge - 0.5) + 0.36 - 1.42 * pow(age, 0.60) + (More - 0.5);
float body = cover + 0.95 * (a.r - 0.5) + 0.60 * (thread - 0.5);
float solid = smoothstep(-0.06, 0.15, body) * smoothstep(0.0, 0.02, How.x);
float foam = saturate(0.06 + 2.6 * age + 1.1 * (a.r - 0.60) * smoothstep(0.02, 0.20, age) + 0.5 * smoothstep(0.35, 0.0, cover) * smoothstep(0.02, 0.10, age));
float2 px = floor(Parameters.SvPosition.xy) + 5.588238 * float(View.StateFrameIndexMod8);
float grain = frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715))));
Cut = solid - 0.94 * grain - 0.03 + 0.3333;
float3 white = float3(0.80, 0.84, 0.86) * lerp(0.58, 1.06, saturate(0.65 * a.r + 0.45 * thread));
Through = white * 0.55 * foam;
Rough = lerp(0.06, 0.72, foam);
float2 slope = float2(a.r - ax, a.r - ay) * float2(3.2, 1.6) + float2(0.9 * (thread - 0.5), 0.0) * (1.0 - foam);
Bump = normalize(float3(slope * lerp(1.0, 0.55, foam), 1.0));
return lerp(lerp(float3(0.0045, 0.0190, 0.0170), float3(0.0075, 0.0110, 0.0100), saturate(6.0 * age)), white, foam);"""

SWAY = """// the curtains billow the more the farther they have come, cm
float t = 1.0 - Uv.y, k = 1.0 - How.y;
float a = Texture2DSampleLevel(Tex, TexSampler, float2(Uv.x / 7.0 + k, 0.6 * t - frac(0.6 * Now)), 4.0).b, b = Texture2DSampleLevel(Tex, TexSampler, float2(Uv.x / 5.0 + 0.4 + k, 0.8 * t - frac(0.8 * Now)), 4.0).b;
return float3(34.0 * (a - 0.5) * t, 26.0 * (b - 0.5) * t, 0.0);"""

POOL = """// Uv: metres in the mission's frame. Far: how far from the line where the water strikes, metres, and the way along it. What floats here left the line `go` seconds ago
float2 p = float2(Uv.x, 1.0 - Uv.y);
float d = Far.x, along = 1.0 - Far.y, go = (d + 0.17 * d * d) / 1.35;
float2 q = float2(along / 3.4, go / 5.0 - frac(Now / 5.0));
float4 a = Texture2DSample(Tex, TexSampler, q), b = Texture2DSample(Tex, TexSampler, float2(q.x * 2.0 + 0.3, go / 2.5 - frac(Now / 2.5)));
float4 c = Texture2DSample(Tex, TexSampler, p / 4.6 + float2(0.02, 0.013) * Now);
float much = 1.45 * exp(-pow(d / 1.9, 1.5)) + 0.62 * (a.g - 0.42) * exp(-d / 4.5) + 0.20 * exp(-d / 6.0);
float solid = smoothstep(0.62, 0.95, much + 0.45 * (b.b - 0.5));                                                                      // white where it strikes
float net = saturate(max(a.r, 0.85 * b.r) * 1.15) * smoothstep(0.10, 0.52, much + 0.35 * (c.g - 0.5)) + 0.35 * smoothstep(0.70, 0.9, b.b) * smoothstep(0.05, 0.3, much);
float foam = saturate(max(solid, 0.92 * net));
float2 to = p - float2(3.05, clamp(p.y, -10.75, -1.20)), dir = to / max(length(to), 0.05);                                             // rings run out from it
float s1 = 0.036 * exp(-d / 6.0) * 6.2832 / 0.74 * cos(6.2832 * (d / 0.74 - frac(1.25 * Now)) + 3.0 * a.g), s2 = 0.017 * exp(-d / 7.5) * 6.2832 / 0.41 * cos(6.2832 * (d / 0.41 - frac(1.9 * Now)) + 5.0 * c.g);
float e = 0.012;
float2 r1 = p / 1.9 + float2(0.05, -0.04) * Now, r2 = p / 0.83 - float2(0.06, 0.05) * Now;
float h0 = Texture2DSample(Tex, TexSampler, r1).b, k0 = Texture2DSample(Tex, TexSampler, r2).g;
float2 rip = float2(Texture2DSample(Tex, TexSampler, r1 + float2(e, 0)).b - h0, Texture2DSample(Tex, TexSampler, r1 + float2(0, e)).b - h0) * 0.55 + float2(Texture2DSample(Tex, TexSampler, r2 + float2(e, 0)).g - k0, Texture2DSample(Tex, TexSampler, r2 + float2(0, e)).g - k0) * 0.9;
float2 slope = dir * (s1 + s2) + rip * (0.35 + 1.6 * exp(-d / 3.0));
Bump = normalize(float3(-slope * lerp(1.0, 0.5, foam), 1.0));
Rough = lerp(0.045, 0.80, foam);
return lerp(float3(0.0035, 0.0060, 0.0054), float3(0.78, 0.82, 0.83) * lerp(0.60, 1.05, saturate(0.5 * b.b + 0.6 * solid)), foam);"""

HEAVE = """// the pool heaves where it is struck and runs out in rings, cm
float2 p = float2(Uv.x, 1.0 - Uv.y);
float d = Far.x;
float a = Texture2DSampleLevel(Tex, TexSampler, p / 2.6 + float2(0.21, 0.13) * Now, 3.0).b, b = Texture2DSampleLevel(Tex, TexSampler, p / 4.1 - float2(0.12, 0.17) * Now, 3.0).g;
return float3(0.0, 0.0, 26.0 * exp(-pow(d / 1.3, 2.0)) * (0.35 + 1.5 * a * b * 2.0) + 3.6 * exp(-d / 6.0) * sin(6.2832 * (d / 0.74 - frac(1.25 * Now))) + 5.0 * (a - 0.5) * exp(-d / 4.0));"""

CLOUD = """// a card at its middle, turned to the eye. Big: how large, metres; a number of its own. L: its place, cm
float seed = 1.0 - Big.y, life = 3.4 + 2.8 * frac(7.31 * seed), t = frac(Now / life + seed), a = 6.2832 * seed + 0.9 * (frac(3.3 * seed) - 0.5) * t;
float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
float high = step(-880.0, L.z);
float3 drift = lerp(float3(70.0 + 190.0 * frac(3.7 * seed), 110.0 * (frac(5.1 * seed) - 0.5), 60.0 + 190.0 * frac(9.7 * seed)) * float3(t, t, t * (1.35 - 0.6 * t)), float3(60.0 * t, 30.0 * (frac(5.1 * seed) - 0.5) * t, -420.0 * t), high);
float s = 50.0 * Big.x * (0.55 + 0.80 * t);
return drift + (View.ViewRight * (cos(a) * c.x - sin(a) * c.y) + View.ViewUp * (sin(a) * c.x + cos(a) * c.y)) * s;"""

HAZE = """float seed = 1.0 - Big.y, life = 3.4 + 2.8 * frac(7.31 * seed), t = frac(Now / life + seed);
float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
float n = Texture2DSample(Tex, TexSampler, c * 0.24 + float2(3.1, 7.7) * seed + float2(0.011, 0.017) * Now).g, m = Texture2DSample(Tex, TexSampler, c * 0.55 + float2(5.3, 2.9) * seed - 0.02 * Now).g;
return Dense * smoothstep(1.0, 0.15, length(c)) * saturate(1.9 * n * (0.55 + 0.9 * m) - 0.42) * pow(sin(3.14159 * t), 0.8) * saturate((Deep - 70.0) / 160.0);"""

DROP = """// a drop on its way: those high up fall on from where they are, those by the pool are thrown up. Never thinner than two thirds of a pixel. Its card turns about the way it goes
float seed = 1.0 - Big.y, wide = -Big.x, low = step(L.z, -1015.0);
float life = lerp(0.62, 0.75, low) * (0.7 + 0.6 * frac(4.7 * seed)), t = frac(Now / life + 13.7 * seed) * life, turn = floor(Now / life + 13.7 * seed);
float2 r = frac(sin(float2(12.9898, 78.233) * (seed + 0.137 * fmod(turn, 97.0))) * 43758.5453) - 0.5;
float3 v0 = lerp(float3(180.0 + 160.0 * r.x, 60.0 * r.y, -sqrt(1962.0 * max(-L.z, 1.0))), float3(260.0 * r.x + 60.0, 260.0 * r.y, 220.0 + 260.0 * frac(6.1 * seed)), low);
float3 at = v0 * t + float3(0.0, 0.0, -490.5) * t * t, v = v0 + float3(0.0, 0.0, -981.0) * t;
float3 to = Here + at;                                                                                                              // from the eye
float far = length(to), pixel = 2.0 * far / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float w = max(0.17 * wide, 0.40 * pixel), len = max(0.0085 * length(v), 1.5 * w);
float3 A = normalize(v), side = normalize(cross(A, to));
float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
return at + side * c.x * w + A * c.y * len;"""

GLINT = """float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
float wide = -Big.x, pixel = 2.0 * Deep / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float shape = saturate(1.25 - dot(c, c)) * saturate(0.17 * wide / max(0.40 * pixel, 0.001) * 1.6);
float2 px = floor(Parameters.SvPosition.xy) + 5.588238 * float(View.StateFrameIndexMod8);
return shape - 0.94 * frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))) - 0.03 + 0.3333;"""

NOISE, FOAM = TEX + "/T_Pool28G_FallNoise", TEX + "/T_Pool28G_Foam"
f1, f2, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT2, C.CMOT_FLOAT3
FOLIAGE = unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE


def ground(m, picture):
    """What all of them begin with: the two sets of UVs, the clock, the picture."""
    return dict(Uv=(ex(m, "TextureCoordinate", -1700, 0), ""), two=(ex(m, "TextureCoordinate", -1700, 150, coordinate_index=1), ""), Now=(ex(m, "Time", -1700, 300), ""),
                Tex=(ex(m, "TextureObject", -1700, 450, texture=eal.load_asset(picture), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR), ""))


def extras(c, **kinds):
    outs = []
    for n, k in kinds.items():
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=k)
        outs.append(o)
    props(c, additional_outputs=outs)


def made_of(m, made):
    eal.set_metadata_tag(m, "TDMadeOf", made)


def fall_():
    made = "2"
    m = kept("M_Pool28_Fall", made)
    if m:
        return
    m = fresh("M_Pool28_Fall")
    g = ground(m, NOISE)
    two = g.pop("two")
    more = ex(m, "ScalarParameter", -1700, 600, parameter_name="More", default_value=0.5)
    c = custom(m, -900, 0, FALL, f3, How=two, More=(more, ""), **g)
    extras(c, Cut=f1, Rough=f1, Through=f3, Bump=f3)
    w = custom(m, -900, 600, SWAY, f3, How=two, **g)
    props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=FOLIAGE, two_sided=True, has_pixel_animation=True)
    made_of(m, made)
    finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Cut", P.MP_OPACITY_MASK), (c, "Rough", P.MP_ROUGHNESS), (c, "Through", P.MP_SUBSURFACE_COLOR), (c, "Bump", P.MP_NORMAL), (ex(m, "Constant", -400, 500, r=0.35), "", P.MP_SPECULAR), (w, "", P.MP_WORLD_POSITION_OFFSET)])


def pool_():
    made = "1"
    m = kept("M_Pool28_Pool", made)
    if m:
        return
    m = fresh("M_Pool28_Pool")
    g = ground(m, FOAM)
    two = g.pop("two")
    c = custom(m, -900, 0, POOL, f3, Far=two, **g)
    extras(c, Rough=f1, Bump=f3)
    w = custom(m, -900, 600, HEAVE, f3, Far=two, **g)
    props(m, tangent_space_normal=False, two_sided=True, has_pixel_animation=True)
    made_of(m, made)
    finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Rough", P.MP_ROUGHNESS), (c, "Bump", P.MP_NORMAL), (ex(m, "Constant", -400, 500, r=0.32), "", P.MP_SPECULAR), (w, "", P.MP_WORLD_POSITION_OFFSET)])


def mist_():
    made = "2"
    m = kept("M_Pool28_Mist", made)
    if m:
        return
    m = fresh("M_Pool28_Mist")
    g = ground(m, FOAM)
    two = g.pop("two")
    dense = ex(m, "ScalarParameter", -1700, 600, parameter_name="Dense", default_value=0.42)
    a = custom(m, -900, 0, HAZE, f1, Big=two, Dense=(dense, ""), Deep=(ex(m, "PixelDepth", -1700, 700), ""), **g)
    soft = ex(m, "DepthFade", -600, 0, fade_distance_default=70.0)
    if not any(mel.connect_material_expressions(a, "", soft, n) for n in ("InOpacity", "Opacity", "")):
        warn("no link into the depth fade")
    g.pop("Tex")
    w = custom(m, -900, 600, CLOUD, f3, Big=two, L=(ex(m, "LocalPosition", -1700, 800), ""), **g)
    props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    made_of(m, made)
    finish(m, [(ex(m, "Constant3Vector", -400, -200, constant=unreal.LinearColor(0.86, 0.90, 0.92, 0.0)), "", P.MP_BASE_COLOR), (soft, "", P.MP_OPACITY), (ex(m, "Constant", -400, 400, r=1.0), "", P.MP_ROUGHNESS), (ex(m, "Constant", -400, 500, r=0.0), "", P.MP_SPECULAR),
               (w, "", P.MP_WORLD_POSITION_OFFSET)])


def drops_():
    made = "1"
    m = kept("M_Pool28_Drops", made)
    if m:
        return
    m = fresh("M_Pool28_Drops")
    g = ground(m, FOAM)
    two = g.pop("two")
    g.pop("Tex")
    uv, now = g["Uv"], g["Now"]
    here = ex(m, "WorldPosition", -1700, 700)
    props(here, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
    w = custom(m, -900, 600, DROP, f3, Uv=uv, Big=two, Now=now, L=(ex(m, "LocalPosition", -1700, 800), ""), Here=(here, ""))
    a = custom(m, -900, 0, GLINT, f1, Uv=uv, Big=two, Deep=(ex(m, "PixelDepth", -1700, 900), ""))
    eye = ex(m, "CameraVectorWS", -900, 300)
    props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=FOLIAGE, two_sided=True, tangent_space_normal=False, has_pixel_animation=True)
    made_of(m, made)
    finish(m, [(ex(m, "Constant3Vector", -400, -200, constant=unreal.LinearColor(0.90, 0.93, 0.95, 0.0)), "", P.MP_BASE_COLOR), (ex(m, "Constant3Vector", -400, -100, constant=unreal.LinearColor(0.60, 0.63, 0.65, 0.0)), "", P.MP_SUBSURFACE_COLOR), (a, "", P.MP_OPACITY_MASK),
               (ex(m, "Constant", -400, 400, r=0.5), "", P.MP_ROUGHNESS), (eye, "", P.MP_NORMAL), (w, "", P.MP_WORLD_POSITION_OFFSET)])


def materials():
    for make in (fall_, pool_, mist_, drops_):
        make()


SLOT = {"Fall": MATS + "/M_Pool28_Fall", "Pool": MATS + "/M_Pool28_Pool", "Mist": MATS + "/M_Pool28_Mist", "Drops": MATS + "/M_Pool28_Drops"}


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    todo = [n for n in MESHES if os.path.exists(os.path.join(SRC, n + ".fbx")) and wanted(n) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if not todo:
        log("0 meshes")
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, fbx()) for n in todo])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    lods = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            if k in SLOT:
                s.set_material(i, eal.load_asset(SLOT[k]))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        b = lods.get_lod_build_settings(s, 0)                                   # the UVs are metres and seconds: half the bits would make them jump
        props(b, use_full_precision_u_vs=True, remove_degenerates=False)
        lods.set_lod_build_settings(s, 0, b)
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=False)
        s.set_editor_property("nanite_settings", ns)
        far = 420.0 if n.endswith("Spray") else 60.0                            # the materials carry the points away from where they lie
        props(s, positive_bounds_extension=unreal.Vector(far, far, far), negative_bounds_extension=unreal.Vector(far, far, far))
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_POOL28F_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
