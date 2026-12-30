"""THE DROP - the cabin by the river, the drain, the jetty and what stands about there (mission 3.3), see unreal/Setup/SPEC_M33_FindingLena.md.

  q.ue("unreal/Python/td_ue_cabin33.py", tag="[TD cabin33]", who="garage", timeout=1200)          imports what is newer than its asset
  TD_CABIN33=SM_Cabin33_Cabin,Wood does only the meshes and the texture sets named; TD_CABIN33=all does everything again; TD_CABIN33=master writes the materials again.

Models and textures come out of blender/cabin33 (Linux side) into export/cabin33: whatever lies there is brought in. Materials: M_Cabin33_Layers lays an upper surface over a lower one by the colours of the
mesh's points (red: how far the upper one has gone, green: damp or slime, blue: soot, or rust that has run down, alpha: how open); M_Cabin33_Gear wears three pictures of its own. Both have the scalar Frost
(0 to 1): hoar frost on whatever looks up and sees the sky (the second UVs of the layered things, the occlusion of the others). Rime is how readily a surface takes it. M_Cabin33_Glass is for panes,
M_Cabin33_Fire for what burns behind the slots of the stove; M_Cabin33_Label is a jam label on which custom primitive data 0 stands as a number in pencil (nought: none);
M_Cabin33_Today is the eighth row of the slate, on which the mean, the depth and the temperature of custom primitive data 0, 1 and 2 stand in chalk (nothing while the mean is nought). A mesh with a _Walk shape collides with that.
Another script can say `import td_ue_cabin33 as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD cabin33]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "cabin33")
DEST = "/Game/TheDrop/Props/Cabin33"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_CABIN33", "").split(",") if s]

# slot: what lies above, what below; how the lower one is dyed; how damp darkens it, what blue paints; softness of the edge between the two, its bright lip, its shadow, metal above, how wet looks, how readily it takes frost; Grey: wood that sun and rain have had
LAYERS = {
    "Tar": ("Tar", "Wood", (0.92, 0.92, 0.92), (0.30, 0.34, 0.22), (0.012, 0.011, 0.010), dict(Soft=0.22, Lip=0.0, Cast=0.0, MetalTop=0.0, Wet=0.62, Rime=1.0, Grey=1.0)),
    "New": ("Tar", "Wood", (1.08, 0.94, 0.74), (0.30, 0.34, 0.22), (0.012, 0.011, 0.010), dict(Soft=0.22, Lip=0.0, Cast=0.0, MetalTop=0.0, Wet=0.62, Rime=1.0, Grey=0.35)),
    "Inner": ("Tar", "Wood", (0.64, 0.48, 0.345), (0.55, 0.50, 0.44), (0.012, 0.011, 0.010), dict(Soft=0.22, Lip=0.0, Cast=0.0, MetalTop=0.0, Wet=0.60, Rime=0.0)),
    "Paint": ("Paint", "Wood", (1.0, 1.0, 1.0), (0.45, 0.48, 0.36), (0.012, 0.011, 0.010), dict(Soft=0.05, Lip=0.30, Cast=0.35, MetalTop=0.0, Wet=0.60, Rime=1.0, Grey=0.7)),
    "Tin": ("Zinc", "Rust", (1.0, 1.0, 1.0), (0.50, 0.50, 0.40), (0.150, 0.062, 0.025), dict(Soft=0.10, Lip=0.0, Cast=0.15, MetalTop=0.45, Wet=0.50, Rime=0.62)),
    "Concrete": ("Concrete", "Gravel", (1.0, 1.0, 1.0), (0.20, 0.23, 0.12), (0.165, 0.070, 0.028), dict(Soft=0.03, Lip=0.25, Cast=0.45, MetalTop=0.0, Wet=0.30, Rime=1.0)),
}
TILES = ("Wood", "Tar", "Paint", "Zinc", "Rust", "Concrete", "Gravel")
WARM = ("Inside", "Map")                                                              # sets that are indoors: no frost
ROUGH = ("Cabin", "Room", "Channel", "Wall", "Jetty", "Punt")                           # big: their points are kept to a sixth of a millimetre
FLAT = ("Panes",)                                                               # no Nanite: one looks through them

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
def sets():
    return sorted(f[len("T_Cabin33_"):-len("_BC.png")] for f in os.listdir(SRC) if f.startswith("T_Cabin33_") and f.endswith("_BC.png"))


def textures():
    todo = []
    for s, k in [(s, k) for s in sets() for k in ("BC", "N", "ORM")]:
        n = "T_Cabin33_%s_%s" % (s, k)
        f = os.path.join(SRC, n + ".png")
        if os.path.exists(f) and wanted(s) and stale(TEX + "/" + n, f):
            todo.append((f, n, k))
    for n, k in (("LabelSheet", "BC"), ("ChalkDigits", "ORM")):
        f = os.path.join(SRC, "T_Cabin33_%s.png" % n)
        if os.path.exists(f) and wanted(n) and stale(TEX + "/T_Cabin33_" + n, f):
            todo.append((f, "T_Cabin33_" + n, k))
    if todo:
        tools.import_asset_tasks([task(f, TEX, n) for f, n, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for f, n, k in todo:
        t = eal.load_asset(TEX + "/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        if k == "N":
            props(t, flip_green_channel=True)                                 # painted with green up, Unreal wants it down
        if n in ("T_Cabin33_LabelSheet", "T_Cabin33_ChalkDigits", "T_Cabin33_Map_BC", "T_Cabin33_Slate_BC"):
            props(t, never_stream=True)                                       # they are read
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


LAY = """// Vc: what time has done to the place: red how far the upper layer has gone, green damp, blue soot or rust, Va how open. Tm.b, Tx.b, Ty.b: how early the upper layer comes off here, a texel to the right and one below
float far = 0.24 * (Big.b - 0.5) + Vc.r - 0.05, d = far - Tm.b, w = max(Soft, 0.02);
float gone = smoothstep(0.0, w, d), gx = smoothstep(0.0, w, far - Tx.b), gy = smoothstep(0.0, w, far - Ty.b);
float lip = smoothstep(-0.040, -0.006, d) * (1.0 - gone) * Lip;
float3 wood = Uc * Tint;                                                                             // under the open sky it has gone to silver, where it was sheltered it is still brown
float mark = 1.0 - Sky.y;                                                                            // on its way in the second of a pair of UVs is turned round
float pale = saturate(mark - 10.0), l = dot(wood, float3(0.30, 0.59, 0.11));
wood = lerp(wood, lerp(wood * float3(0.84, 0.71, 0.56), lerp(l.xxx, wood, 0.22) * float3(0.91, 1.0, 1.12), smoothstep(0.025, 0.15, Sky.x)) * (0.70 + 0.60 * Big.b), Grey);
wood = lerp(wood, 1.42 * l * float3(1.02, 1.0, 0.95), 0.8 * pale);
float3 below = float3(1.64, 2.66, 3.74) - W.z * 0.01, off = mark / (0.0040 + 0.026 * saturate(below));        // and the rain has drawn a line down from every nail
float3 drip = exp(-off * off) * exp(-max(below, 0.0) / 0.24) * step(0.0, below);
float line_ = step(abs(mark), 1.0) * max(drip.x, max(drip.y, drip.z)) * saturate(0.45 + 1.1 * Um.b);
float3 coat = lerp(Tc, dot(Tc, float3(0.30, 0.59, 0.11)) * float3(0.93, 1.0, 1.08), 0.7 * Grey);
float3 c = lerp(coat * (1.0 + lip), wood * lerp(1.0, float3(0.34, 0.27, 0.22), 0.88 * line_), gone) * (1.0 - Cast * gone * smoothstep(0.075, 0.0, d));
float damp = saturate(Vc.g * 1.1 + (Big.b - 0.5) * 0.7 * saturate(4.0 * Vc.g));
c *= lerp(1.0, Damp, damp);
float run = saturate(Vc.b * 1.15 + (Um.b - 0.5) * 0.9 * saturate(4.0 * Vc.b) * saturate(4.0 - 4.0 * Vc.b));
c = lerp(c, Run * (0.65 + 0.7 * Um.b), 0.92 * run) * lerp(0.35, 1.0, Va);
float2 n = lerp(Tn.xy + 0.4 * Un.xy, Un.xy, gone) + clamp(float2(gx - gone, gy - gone) * 1.2 * saturate(Lip * 4.0), -0.8, 0.8);
Bump = normalize(float3(n, 1.0));
float up = normalize(mul(Bump, (float3x3)Parameters.TangentToWorld)).z;                               // hoar frost: on what looks up and sees the sky, first where it is rough
float f = saturate(Frost * Rime) * saturate((up + 0.55 * (Tm.b - 0.5) + 0.5 * (Big.b - 0.5) - 0.32) / 0.42) * smoothstep(0.14, 0.55, Sky.x) * (1.0 - 0.6 * run);
c = lerp(c, float3(0.61, 0.66, 0.72), 0.80 * f);
Rough = lerp(lerp(lerp(Tm.g, Um.g, gone), Wet, 0.8 * damp), 0.88, max(f, run));
Metal = MetalTop * (1.0 - gone) * (1.0 - f) * (1.0 - run);
Open = lerp(Tm.r, Um.r, gone) * Va;
return c;"""

GEAR = """float up = normalize(mul(N, (float3x3)Parameters.TangentToWorld)).z;
float f = saturate(Frost * Rime) * saturate((up + 0.55 * (Big.b - 0.5) - 0.32) / 0.42) * smoothstep(0.30, 0.75, O.r);
Rough = lerp(O.g, 0.88, f);
Metal = O.b * (1.0 - f);
return lerp(Col, float3(0.61, 0.66, 0.72), 0.80 * f);"""


def number(m, name, value, y):
    return ex(m, "ScalarParameter", -1200, y, parameter_name=name, default_value=value)


def extras(c, **kinds):
    outs = []
    for n, k in kinds.items():
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=k)
        outs.append(o)
    props(c, additional_outputs=outs)


KIND = {"BC": S.SAMPLERTYPE_COLOR, "N": S.SAMPLERTYPE_NORMAL, "ORM": S.SAMPLERTYPE_MASKS}


def layers():
    made = "4"
    m = kept("M_Cabin33_Layers", made)
    if m:
        return m
    m = fresh("M_Cabin33_Layers")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    uv, sky = ex(m, "TextureCoordinate", -1700, 0), ex(m, "TextureCoordinate", -1700, 200, coordinate_index=1)

    def sample(layer, k, y, at=None):
        e = ex(m, "TextureSampleParameter2D", -1200, y, parameter_name=layer + k, texture=eal.load_asset("%s/T_Cabin33_%s_%s" % (TEX, "Tar" if layer == "Top" else "Wood", k)), sampler_type=KIND[k])
        props(e, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        link(at or uv, "", e, "UVs")
        return e

    def moved(x, y, k=1.0, at=0):
        return custom(m, -1450, at, "return Uv * %g + float2(%g, %g);" % (k, x, y), C.CMOT_FLOAT2, Uv=(uv, ""))
    t = {k: sample("Top", k, 200 * i) for i, k in enumerate(("BC", "N", "ORM"))}
    u = {k: sample("Under", k, 700 + 200 * i) for i, k in enumerate(("BC", "N", "ORM"))}
    tx, ty, big = sample("Top", "ORM", 1300, moved(1.5 / 2048, 0, 1.0, 1300)), sample("Top", "ORM", 1500, moved(0, 1.5 / 2048, 1.0, 1500)), sample("Top", "ORM", 1700, moved(0.31, 0.17, 0.173, 1700))
    vc = ex(m, "VertexColor", -1200, 1900)
    dye = {n: ex(m, "VectorParameter", -1200, 2050 + 200 * i, parameter_name=n, default_value=unreal.LinearColor(*v, 1.0)) for i, (n, v) in enumerate((("Tint", (1.0, 1.0, 1.0)), ("Damp", (0.42, 0.44, 0.32)), ("Run", (0.012, 0.011, 0.010))))}
    num = {n: number(m, n, v, 2700 + 100 * i) for i, (n, v) in enumerate(dict(Frost=0.6, Rime=1.0, Soft=0.22, Lip=0.0, Cast=0.0, MetalTop=0.0, Wet=0.6, Grey=0.0).items())}
    c = custom(m, -600, 300, LAY, f3, Vc=(vc, ""), Va=(vc, "A"), Tc=(t["BC"], "RGB"), Tn=(t["N"], "RGB"), Tm=(t["ORM"], "RGB"), Uc=(u["BC"], "RGB"), Un=(u["N"], "RGB"), Um=(u["ORM"], "RGB"),
               Tx=(tx, "RGB"), Ty=(ty, "RGB"), Big=(big, "RGB"), Sky=(sky, ""), W=(ex(m, "WorldPosition", -1700, 400), ""), **{n: (e, "RGB") for n, e in dye.items()}, **{n: (e, "") for n, e in num.items()})
    extras(c, Rough=f1, Metal=f1, Open=f1, Bump=f3)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Rough", P.MP_ROUGHNESS), (c, "Metal", P.MP_METALLIC), (c, "Open", P.MP_AMBIENT_OCCLUSION), (c, "Bump", P.MP_NORMAL), (custom(m, -300, 500, "return 0.42 * saturate(O * 1.4);", f1, O=(c, "Open")), "", P.MP_SPECULAR)])


def gear():
    """Three pictures and the frost."""
    made = "1"
    m = kept("M_Cabin33_Gear", made)
    if m:
        return m
    m = fresh("M_Cabin33_Gear")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    first = next(s for s in sets() if s not in TILES and eal.does_asset_exist("%s/T_Cabin33_%s_BC" % (TEX, s)))
    t = {k: ex(m, "TextureSampleParameter2D", -1200, 300 * i, parameter_name={"N": "Normal"}.get(k, k), texture=eal.load_asset("%s/T_Cabin33_%s_%s" % (TEX, first, k)), sampler_type=KIND[k]) for i, k in enumerate(("BC", "N", "ORM"))}
    here = ex(m, "WorldPosition", -1700, 900)
    big = ex(m, "TextureSample", -1200, 900, texture=eal.load_asset(TEX + "/T_Cabin33_Concrete_ORM"), sampler_type=KIND["ORM"])
    link(custom(m, -1450, 900, "return (W.xy + W.zz * float2(0.7, 0.4)) / 90.0;", C.CMOT_FLOAT2, W=(here, "")), "", big, "UVs")
    c = custom(m, -600, 300, GEAR, f3, Col=(t["BC"], "RGB"), N=(t["N"], "RGB"), O=(t["ORM"], "RGB"), Big=(big, "RGB"), Frost=(number(m, "Frost", 0.6, 1200), ""), Rime=(number(m, "Rime", 1.0, 1300), ""))
    extras(c, Rough=f1, Metal=f1)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Rough", P.MP_ROUGHNESS), (c, "Metal", P.MP_METALLIC), (t["ORM"], "R", P.MP_AMBIENT_OCCLUSION), (t["N"], "RGB", P.MP_NORMAL),
                      (custom(m, -300, 500, "return 0.45 * saturate(O.r * 1.5);", f1, O=(t["ORM"], "RGB")), "", P.MP_SPECULAR)])


def glass():
    """Old panes: a film of dirt, frost that has grown in from the edges."""
    made = "2"
    m = kept("M_Cabin33_Glass", made)
    if m:
        return m
    m = fresh("M_Cabin33_Glass")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    uv, here = ex(m, "TextureCoordinate", -1700, 0), ex(m, "WorldPosition", -1700, 300)
    big = ex(m, "TextureSample", -1200, 300, texture=eal.load_asset(TEX + "/T_Cabin33_Concrete_ORM"), sampler_type=KIND["ORM"])
    link(custom(m, -1450, 300, "return W.xz / 70.0;", C.CMOT_FLOAT2, W=(here, "")), "", big, "UVs")
    c = custom(m, -700, 200, "float2 e = min(Uv, 1.0 - Uv); float ice = Frost / 0.6 * smoothstep(0.075, 0.0, min(e.x, e.y) - 0.26 * (Big.b - 0.46)); Ice = saturate(ice); Thick = saturate(0.06 + 0.11 * Big.b + 0.48 * Ice); return lerp(float3(0.060, 0.057, 0.048), float3(0.40, 0.44, 0.49), Ice);", f3,
               Uv=(uv, ""), Big=(big, "RGB"), Frost=(number(m, "Frost", 0.6, 600), ""))
    extras(c, Ice=f1, Thick=f1)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Thick", P.MP_OPACITY), (custom(m, -300, 400, "return lerp(0.10, 0.75, I);", f1, I=(c, "Ice")), "", P.MP_ROUGHNESS), (ex(m, "Constant", -300, 500, r=0.35), "", P.MP_SPECULAR)])


def fire():
    """What glows behind the slots of the stove: embers that breathe."""
    made = "2"
    m = kept("M_Cabin33_Fire", made)
    if m:
        return m
    m = fresh("M_Cabin33_Fire")
    props(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_nanite=True)
    here = ex(m, "WorldPosition", -900, 0)
    big = ex(m, "TextureSample", -900, 200, texture=eal.load_asset(TEX + "/T_Cabin33_Concrete_ORM"), sampler_type=KIND["ORM"])
    now = ex(m, "Time", -1300, 300)
    link(custom(m, -1100, 200, "return W.xz / 45.0 + float2(0.0, -0.05 * Now);", C.CMOT_FLOAT2, W=(here, ""), Now=(now, "")), "", big, "UVs")
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(custom(m, -400, 0, "float k = saturate(0.35 + 1.6 * (Big.b - 0.35)) * (1.0 + 0.12 * sin(Now * 7.3) + 0.09 * sin(Now * 17.1 + 1.0)); return lerp(float3(1.0, 0.27, 0.045), float3(1.0, 0.55, 0.18), k) * (30.0 + 260.0 * k * k);", C.CMOT_FLOAT3,
                              Big=(big, "RGB"), Now=(now, "")), "", P.MP_EMISSIVE_COLOR)])


LABEL = """// Uv: the label, 0 to 1 from its upper left corner. The sheet has ten texels to a millimetre: the print of 55 x 45 on the left, the digits in cells of 9.2 x 12.8 on the right, five in a row
float2 mm = Uv * float2(55.0, 45.0), px = 1.0 / float2(102.4, 51.2), gx = ddx(mm) * px, gy = ddy(mm) * px;
float3 c = Texture2DSampleGrad(Tex, TexSampler, mm * px, gx, gy).rgb;
float n = round(Number), two = n > 9.5 ? 1.0 : 0.0, ink = 1.0;
for (int i = 0; i < 2; i++)
{
  if (n < 0.5 || (i == 0 && two < 0.5)) { continue; }
  float d = i == 0 ? floor(n / 10.0) : fmod(n, 10.0);
  float3 h = frac(sin(float3(12.99, 78.23, 37.72) * (n + 1.0) + 5.17 * i) * 43758.5453) - 0.5;              // no two are written alike
  float2 at = (mm - float2(27.5 + two * (i == 0 ? -4.5 : 4.5), 25.5) - h.xy * float2(1.2, 1.6)) / 1.3 + float2(4.6, 6.4);
  if (at.x > 0.1 && at.y > 0.1 && at.x < 9.1 && at.y < 12.7)
  {
    ink = min(ink, Texture2DSampleGrad(Tex, TexSampler, (float2(56.2 + 9.2 * fmod(d, 5.0), 1.0 + 14.0 * floor(d / 5.0)) + at) * px, gx / 1.3, gy / 1.3).g);
  }
}
return c * lerp(0.09, 1.0, ink);"""


def label():
    made = "1"
    m = kept("M_Cabin33_Label", made)
    if m:
        return m
    if not eal.does_asset_exist(TEX + "/T_Cabin33_LabelSheet"):
        return None
    m = fresh("M_Cabin33_Label")
    tex = ex(m, "TextureObject", -900, 0, texture=eal.load_asset(TEX + "/T_Cabin33_LabelSheet"), sampler_type=S.SAMPLERTYPE_COLOR)
    number = ex(m, "ScalarParameter", -900, 200, parameter_name="Number", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    c = custom(m, -500, 0, LABEL, C.CMOT_FLOAT3, Uv=(ex(m, "TextureCoordinate", -900, 300), ""), Tex=(tex, ""), Number=(number, ""))
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (ex(m, "Constant", -300, 200, r=0.86), "", P.MP_ROUGHNESS), (ex(m, "Constant", -300, 300, r=0.25), "", P.MP_SPECULAR)])


TODAY = """// Mm: millimetres from the left edge of the slate, and up from the feet of the row. The digits lie five in a row in cells of 20.4 x 25.6, ten texels to a millimetre
static const float Wide[10] = { 0.66, 0.36, 0.68, 0.62, 0.66, 0.62, 0.60, 0.60, 0.62, 0.60 };
float ink = 0.0, v[3] = { Mean, Depth, Warm }, x0[3] = { 236.0, 296.0, 332.0 };
float2 px = 1.0 / float2(102.4, 51.2), gx = ddx(Mm) * px * float2(1.0, -1.0), gy = ddy(Mm) * px * float2(1.0, -1.0);
if (Mean > 0.05)
{
  for (int k = 0; k < 3; k++)
  {
    float n = k == 1 ? round(v[k]) * 10.0 : round(v[k] * 10.0), x = x0[k];
    for (int i = 0; i < (k == 1 ? 2 : 3); i++)
    {
      float d = i == 0 ? floor(n / 100.0) : i == 1 ? fmod(floor(n / 10.0), 10.0) : fmod(n, 10.0);
      if (i == 0 && d < 0.5) { continue; }
      if (i == 2)
      {
        ink = max(ink, 0.9 * smoothstep(1.75, 0.75, length((Mm - float2(x + 1.9, 0.9)) * float2(1.0, 0.9))));                     // the point
        x += 6.1;
      }
      float2 at = float2(Mm.x - x + 4.0, 21.0 - Mm.y);
      if (at.x > 0.2 && at.y > 0.2 && at.x < 20.2 && at.y < 25.4)
      {
        ink = max(ink, Texture2DSampleGrad(Tex, TexSampler, (float2(20.4 * fmod(d, 5.0), 25.6 * floor(d / 5.0)) + at) * px, gx, gy).r);
      }
      x += (Wide[int(d)] + 0.10) * 18.0;
    }
  }
  float2 r = (Mm - float2(254.0, 8.4)) / float2(27.0, 15.5);                                                                       // she has put a ring round the mean
  float a = atan2(r.y, r.x), off = abs(length(r) - 1.0 - 0.035 * sin(2.0 * a + 1.0)) * 20.0;
  ink = max(ink, 0.92 * smoothstep(1.35, 0.55, off + 1.5 * (Grain.b - 0.42)));
}
ink = saturate(ink * (0.86 + 0.3 * Grain.b));
Rough = lerp(O.g, 0.95, ink);
return lerp(Col, float3(0.560, 0.555, 0.530), 0.96 * ink);"""


def today():
    made = "2"
    m = kept("M_Cabin33_Today", made)
    if m:
        return m
    if not all(eal.does_asset_exist(TEX + "/T_Cabin33_" + k) for k in ("ChalkDigits", "Slate_BC")):
        return None
    m = fresh("M_Cabin33_Today")
    t = {k: ex(m, "TextureSampleParameter2D", -1200, 300 * i, parameter_name={"N": "Normal"}.get(k, k), texture=eal.load_asset("%s/T_Cabin33_Slate_%s" % (TEX, k)), sampler_type=KIND[k]) for i, k in enumerate(("BC", "N", "ORM"))}
    tex = ex(m, "TextureObject", -1200, 1000, texture=eal.load_asset(TEX + "/T_Cabin33_ChalkDigits"), sampler_type=S.SAMPLERTYPE_MASKS)
    mm = custom(m, -1500, 1100, "return float2(Uv.x, 1.0 - Uv.y);", C.CMOT_FLOAT2, Uv=(ex(m, "TextureCoordinate", -1700, 1100, coordinate_index=1), ""))        # the second of a pair of UVs comes in turned round
    grain = ex(m, "TextureSample", -1200, 1250, texture=eal.load_asset(TEX + "/T_Cabin33_Concrete_ORM"), sampler_type=KIND["ORM"])
    link(custom(m, -1450, 1250, "return Mm / 260.0;", C.CMOT_FLOAT2, Mm=(mm, "")), "", grain, "UVs")
    num = {n: (ex(m, "ScalarParameter", -1200, 1500 + 100 * i, parameter_name=n, default_value=0.0, use_custom_primitive_data=True, primitive_data_index=i), "") for i, n in enumerate(("Mean", "Depth", "Warm"))}
    c = custom(m, -600, 300, TODAY, C.CMOT_FLOAT3, Col=(t["BC"], "RGB"), O=(t["ORM"], "RGB"), Mm=(mm, ""), Tex=(tex, ""), Grain=(grain, "RGB"), **num)
    extras(c, Rough=C.CMOT_FLOAT1)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Rough", P.MP_ROUGHNESS), (t["ORM"], "R", P.MP_AMBIENT_OCCLUSION), (t["N"], "RGB", P.MP_NORMAL), (ex(m, "Constant", -300, 500, r=0.3), "", P.MP_SPECULAR)])


def chalk():
    made = "1"
    m = kept("M_Cabin33_Chalk", made)
    if m:
        return m
    m = fresh("M_Cabin33_Chalk")
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(ex(m, "Constant3Vector", -400, 0, constant=unreal.LinearColor(0.52, 0.51, 0.47, 0.0)), "", P.MP_BASE_COLOR), (ex(m, "Constant", -300, 100, r=0.95), "", P.MP_ROUGHNESS)])


def instance(name, base, **pictures):
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1], "master")) and eal.load_asset(path).get_editor_property("parent") == base:
        return 0
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, base)
    for p, t in pictures.items():
        mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(t))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return 1


def materials():
    n, have = 0, sets()
    for slot, (top, under, tint, damp, run, numbers) in LAYERS.items():
        if all(eal.does_asset_exist("%s/T_Cabin33_%s_BC" % (TEX, k)) for k in (top, under)):
            new = instance("MI_Cabin33_" + slot, layers(), **{a + k: "%s/T_Cabin33_%s_%s" % (TEX, t, k) for a, t in (("Top", top), ("Under", under)) for k in ("BC", "N", "ORM")})
            i, dyes = eal.load_asset(MATS + "/MI_Cabin33_" + slot), repr((tint, damp, run, numbers))
            if new or str(eal.get_metadata_tag(i, "TDMadeOf")) != dyes:
                for k, v in (("Tint", tint), ("Damp", damp), ("Run", run)):
                    mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v, 1.0))
                for k, v in numbers.items():
                    mel.set_material_instance_scalar_parameter_value(i, k, v)
                mel.update_material_instance(i)
                eal.set_metadata_tag(i, "TDMadeOf", dyes)
                eal.save_loaded_asset(i, False)
                new = 1
            n += new
    for s in have:
        tex = TEX + "/T_Cabin33_" + s
        if s not in TILES and eal.does_asset_exist(tex + "_BC"):
            if instance("MI_Cabin33_" + s, gear(), BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N"):
                i = eal.load_asset(MATS + "/MI_Cabin33_" + s)
                mel.set_material_instance_scalar_parameter_value(i, "Rime", 0.0 if s in WARM else 1.0)
                mel.update_material_instance(i)
                eal.save_loaded_asset(i, False)
                n += 1
    tex = TEX + "/T_Cabin33_Small"
    if eal.does_asset_exist(tex + "_BC") and instance("MI_Cabin33_Warm", gear(), BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N"):               # the helmet hangs indoors
        i = eal.load_asset(MATS + "/MI_Cabin33_Warm")
        mel.set_material_instance_scalar_parameter_value(i, "Rime", 0.0)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    for make in (glass, fire, chalk, label, today):
        make()
    log("%d material instances" % n)


OWN = {"Glass": MATS + "/M_Cabin33_Glass", "Fire": MATS + "/M_Cabin33_Fire", "Chalk": MATS + "/M_Cabin33_Chalk", "Label": MATS + "/M_Cabin33_Label", "Today": MATS + "/M_Cabin33_Today"}       # slots with a material that is no instance


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    names = sorted((f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Cabin33_") and f.endswith(".fbx")), key=lambda n: (not n.endswith("_Walk"), n))                 # the shapes one walks on come first
    todo = [n for n in names if wanted(n, n.replace("_Walk", "")) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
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
    flags, lods = unreal.CollisionTraceFlag, unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            path = OWN.get(k, MATS + "/MI_Cabin33_" + k)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        shape, solid = n.endswith("_Walk"), None
        if not shape and eal.does_asset_exist("%s/%s_Walk" % (DEST, n)):
            solid = eal.load_asset("%s/%s_Walk" % (DEST, n))
            props(s, complex_collision_mesh=solid)
        props(s.get_editor_property("body_setup"), collision_trace_flag=flags.CTF_USE_COMPLEX_AS_SIMPLE if shape or solid else flags.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        big = any(n == "SM_Cabin33_" + k for k in ROUGH)
        props(ns, enabled=not shape and not any(k in n for k in FLAT), position_precision=6 if big else 10, normal_precision=10 if big else 14)
        if big:                                                                 # what the light bounces off must not be too coarse
            props(ns, fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=0.12)
        s.set_editor_property("nanite_settings", ns)
        if n in ("SM_Cabin33_Cabin", "SM_Cabin33_Room", "SM_Cabin33_Inside"):    # a house with an inside: the bounced light needs more views of it than a thing gets
            b = lods.get_lod_build_settings(s, 0)
            if b.get_editor_property("max_lumen_mesh_cards") != 32:
                props(b, max_lumen_mesh_cards=32)
                lods.set_lod_build_settings(s, 0, b)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm%s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, ", walks on its own shape" if solid else ""))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_CABIN33_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
