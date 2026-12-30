"""THE DROP - mission 2.6: the water line in every material, and rock and timber of the pump house: export/under26 (blender/under26/td_under26_flood.py) -> /Game/TheDrop/Props/Under26.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_under26_rock.py", "[TD rock26]", who, {"TD_ONLY": "Water,Walk,PumpHouse"})

TD_ONLY picks by the beginning of the name: Water (all three masters, M_Under26_Baked, _Rock and _Lime), Master (only the rock and the limewash), Function (MF_Under26_Water, only by its name), Paint (the painted masks of the limewash), Walk, a mesh by its
name, Set (the baked timber).

MF_Under26_Water: BaseColor, Roughness, Specular, Normal (tangent space), AO (how open a place is; corners keep more silt) and Height (0 to 1, the grain that the silt sinks into) go in and come out
as they are after the flood; Cover says how much of it is silt. HighZ and LevelZ of MPC_Under26 are world centimetres, Mud goes from 0 to 1.
"""
import os
import re
import traceback

import unreal

TAG = "[TD rock26]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "under26"), "/Game/TheDrop/Props/Under26"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WALKED = ("PumpHouse", "Level", "Heading_Shut", "Heading_Open", "Gantry")
MESHES = WALKED + ("GantryGone", "Wood_A", "Wood_B", "Wood_C", "Barrel")
SETS = ("Gantry", "Drift", "Pit", "Rails")                                     # baked sets: a slot has the name of its set
BOXES = {"SM_Under26_GantryGone": [((-576, -212, 0), (-560, -196, 136)), ((-358, -212, 0), (-342, -196, 228)), ((-275, -188, 10), (-232, -158, 95))], "SM_Under26_Barrel": [((-25, -25, -40), (25, 25, 40))],
         "SM_Under26_Wood_A": [((-110, -11, -3), (100, 11, 3))], "SM_Under26_Wood_B": [((-90, -8, -7), (80, 8, 7))], "SM_Under26_Wood_C": [((-70, -7, -7), (70, 7, 7))]}                                                           # what stops a body, cm: the lowest and the highest corner of each box
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
HOLE = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_"
MUCK = "/Game/TheDrop/Props/Under24/Textures/T_Under24_Muck_BCH"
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


RUN = """
// the level's drain: clear water that hardly moves over grey sand, combed out along its way
float run_ = smoothstep(1.5, 1.8, pool);
[branch] if (run_ > 0.0)
{
    float2 k1 = float2(1.0 / 190.0, 1.0 / 71.0), k2 = float2(1.0 / 61.0, 1.0 / 29.0);
    float r1 = TMukC.SampleGrad(H.S, P.xy * k1, PX.xy * k1, PY.xy * k1).a, r2 = TMukC.SampleGrad(H.S, P.xy * k2 + 0.37, PX.xy * k2, PY.xy * k2).a;
    col = lerp(col, lerp(float3(0.0110, 0.0095, 0.0070), float3(0.0400, 0.0345, 0.0250), smoothstep(0.50, 0.85, 0.5 * r1 + 0.5 * r2)), run_);
    OutRough = lerp(OutRough, 0.06, run_);
    OutSpec = lerp(OutSpec, 0.50, run_);
    G = lerp(G, float3(0.55 * (r2 - 0.62), 0.85 * (r1 - 0.62), 0.0), run_);
    G -= H.N * dot(H.N, G);
}
"""


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("%s link failed: %s.%s to %s" % (TAG, a.get_name(), out, pin))


WATER_HLSL = """
// What a flood leaves on a surface. Under HighZ it is dark and wet. Silt lies on what looks up; on walls it is a thin broken film, thicker in the grain and in corners, and a few single threads run down
#define RND(i, j, k) frac(abs(sin((i) * 12.9898 + (j) * 78.233 + (k) * 37.719) * 43758.5453))
float3 n = normalize(N), a = abs(n);
bool flat_ = a.z > max(a.x, a.y);
float2 at = flat_ ? P.xy : (a.x > a.y ? float2(P.y, -P.z) : float2(P.x, -P.z));
float2 dx = flat_ ? PX.xy : (a.x > a.y ? float2(PX.y, -PX.z) : float2(PX.x, -PX.z)), dy = flat_ ? PY.xy : (a.x > a.y ? float2(PY.y, -PY.z) : float2(PY.x, -PY.z));
OutRough = Rough; OutSpec = Spec; OutNormal = Normal; Cover = 0.0;
float3 col = Col;
[branch] if (P.z < HighZ + 40.0)
{
    SamplerState S = View.MaterialTextureBilinearWrapedSampler;
    float grain = T.SampleGrad(S, at / 140.0, dx / 140.0, dy / 140.0).a, big = T.SampleGrad(S, at / 730.0 + 0.37, dx / 730.0, dy / 730.0).a;
    float d = HighZ + 6.0 * (grain - 0.62) + 5.0 * (big - 0.62) - P.z;    // cm under the line, which is never a ruled one
    float wet = smoothstep(-1.5, 2.5, d), damp = 0.45 * smoothstep(-11.0, 0.0, d);
    float fresh = smoothstep(4.0, -1.0, P.z - LevelZ);                  // where it stands, and a hand over that
    float ledge = smoothstep(0.30, 0.82, n.z + 0.30 * (grain - 0.62));
    float sink = smoothstep(0.62, 0.30, Height), haze = smoothstep(0.60, 0.80, big + 0.35 * (grain - 0.62));
    float thread = 0.0;                                                 // each in a cell of its own: how wide the cells are, how high, how many of them have one
    [branch] if (!flat_ && n.z > -0.55)
    {
        for (int k = 1; k < 3; k++)
        {
            float w = k == 1 ? 13.0 : 7.0, high = k == 1 ? 118.0 : 61.0, share = k == 1 ? 0.20 : 0.12;
            float c = at.x / w + 0.9 * (big - 0.62) + 0.10 * (grain - 0.62), i = floor(c);
            float s = at.y / high + RND(i, 0.0, k), j = floor(s), t = s - j, b = RND(i, j, k + 5.0);
            float off = abs(c - i - 0.5 - 0.45 * (b - 0.5) - 0.07 * sin(at.y / 9.0 + 6.3 * b));
            float q = saturate((t - 0.12 * b) / (0.18 + 0.62 * RND(i, j, k + 7.0)));
            float wd = (0.10 + 0.05 * b) * (1.0 - 0.65 * q) * (0.75 + 0.7 * (grain - 0.4));
            thread = max(thread, step(RND(i, j, k + 3.0), share) * smoothstep(wd, wd * 0.45, off) * smoothstep(0.0, 0.02, t - 0.12 * b) * smoothstep(1.0, 0.72, q));
        }
    }
    float film = ledge * (0.62 + 0.75 * big) + (1.0 - ledge) * (0.40 * sink * smoothstep(0.45, 0.75, big) + 0.42 * haze * smoothstep(0.45, 0.80, grain) + 0.80 * thread + 0.04);
    film += 0.55 * saturate((0.60 - AO) * 1.8) * smoothstep(0.50, 0.75, big);
    film += 0.75 * exp(-(d - 1.6) * (d - 1.6) / 2.2) * smoothstep(0.38, 0.70, grain) * (1.0 - ledge);      // what swam on it lies along the line
    Cover = wet * saturate(Mud) * smoothstep(0.22, 0.72, film + 0.55 * (0.5 - Height) * film);
    col *= lerp(1.0, 0.50, max(wet, damp));
    OutRough = lerp(OutRough, min(OutRough, 0.46), max(wet, damp));
    float3 silt = float3(0.061, 0.045, 0.0300) * (0.72 + 0.55 * grain) * lerp(1.0, 0.80, fresh);
    col = lerp(col, silt, Cover * 0.92);
    OutRough = lerp(OutRough, lerp(0.58, 0.44, smoothstep(0.55, 0.80, grain)), Cover);
    OutRough = lerp(OutRough, 0.24, fresh * 0.75);
    OutSpec = lerp(OutSpec, 0.30 * saturate(AO * 1.5), wet * 0.8);
    OutNormal = normalize(lerp(Normal, float3(0.0, 0.0, 1.0), Cover * 0.72));
}
#undef RND
return col;
"""


def collection():
    path = MATS + "/MPC_Under26"
    c = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MPC_Under26", MATS, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    ps = list(c.get_editor_property("scalar_parameters"))
    known = {str(p.get_editor_property("parameter_name")) for p in ps}
    for n, v in (("HighZ", -1000000.0), ("LevelZ", -1000000.0), ("Mud", 0.0)):
        if n not in known:
            p = unreal.CollectionScalarParameter()
            props(p, parameter_name=n, default_value=v)
            ps.append(p)
    c.set_editor_property("scalar_parameters", ps)
    eal.save_loaded_asset(c, False)
    return c


def custom(new, x, y, code, ins, outs, desc):
    """A Custom node: ins {name: (expression, pin)}, outs [(name, type)]."""
    ct = unreal.CustomMaterialOutputType
    c = new("Custom", x, y, code=code, description=desc, output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, t in outs:
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type={1: ct.CMOT_FLOAT1, 3: ct.CMOT_FLOAT3}[t])
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    return c


def over(new, pins, x, y):
    """The water over what pins bring (Col, Rough, Spec, Normal, AO, Height: expression and pin). Straight in the material and not through MF_Under26_Water: when the function is built again its pins
    get new numbers, and whoever calls it loses his wires without a word."""
    mpc, ins = collection(), dict(pins)
    if "Normal" not in ins:
        ins["Normal"] = (new("Constant3Vector", x - 500, y + 320, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0)), "")
    if "Height" not in ins:
        ins["Height"] = (new("Constant", x - 500, y + 400, r=0.5), "")
    wp = new("WorldPosition", x - 700, y + 480)
    ins["P"] = (wp, "")
    for cls, pin, dy in (("DDX", "PX", 540), ("DDY", "PY", 600)):
        d = new(cls, x - 500, y + dy)
        link(wp, "", d, "")
        ins[pin] = (d, "")
    ins["N"] = (new("VertexNormalWS", x - 500, y + 660), "")
    for i, n in enumerate(("HighZ", "LevelZ", "Mud")):
        ins[n] = (new("CollectionParameter", x - 500, y + 720 + 60 * i, collection=mpc, parameter_name=n), "")
    ins["T"] = (new("TextureObject", x - 500, y + 920, texture=eal.load_asset(MUCK), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), "")
    return custom(new, x, y, WATER_HLSL, ins, [("OutRough", 1), ("OutSpec", 1), ("OutNormal", 3), ("Cover", 1)], "TD water line of mission 2.6")


def function():
    """The same as a material function, for whoever wants it in a graph of his own."""
    mpc = collection()
    path = MATS + "/MF_Under26_Water"
    f = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MF_Under26_Water", MATS, unreal.MaterialFunction, unreal.MaterialFunctionFactoryNew())
    mel.delete_all_material_expressions_in_function(f)
    props(f, description="What the flood of mission 2.6 leaves on a surface: wet and dark under MPC_Under26.HighZ, silt on what looks up by Mud", expose_to_library=True)

    def new(cls, x, y, **kw):
        e = mel.create_material_expression_in_function(f, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    it, ins = unreal.FunctionInputType, {}
    for i, (n, pin, t, v) in enumerate((("BaseColor", "Col", it.FUNCTION_INPUT_VECTOR3, (0.18, 0.18, 0.18)), ("Roughness", "Rough", it.FUNCTION_INPUT_SCALAR, (0.8, 0, 0)), ("Specular", "Spec", it.FUNCTION_INPUT_SCALAR, (0.5, 0, 0)),
                                        ("Normal", "Normal", it.FUNCTION_INPUT_VECTOR3, (0, 0, 1)), ("AO", "AO", it.FUNCTION_INPUT_SCALAR, (1, 0, 0)), ("Height", "Height", it.FUNCTION_INPUT_SCALAR, (0.5, 0, 0)))):
        e = new("FunctionInput", -1200, -500 + 130 * i, input_name=n, input_type=t, sort_priority=i, use_preview_value_as_default=True)
        q = e.get_editor_property("preview_value")                   # what counts when nothing is connected
        for k, a in zip("xyzw", v + (0.0,)):
            q.set_editor_property(k, float(a))
        props(e, preview_value=q)
        ins[pin] = (e, "")
    wp = new("WorldPosition", -1200, 320)
    ins["P"] = (wp, "")
    for cls, pin, y in (("DDX", "PX", 400), ("DDY", "PY", 480)):
        d = new(cls, -950, y)
        link(wp, "", d, "")
        ins[pin] = (d, "")
    ins["N"] = (new("VertexNormalWS", -1200, 560), "")
    for i, n in enumerate(("HighZ", "LevelZ", "Mud")):
        ins[n] = (new("CollectionParameter", -1200, 640 + 90 * i, collection=mpc, parameter_name=n), "")
    ins["T"] = (new("TextureObject", -1200, 920, texture=eal.load_asset(MUCK), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), "")
    c = custom(new, -400, 0, WATER_HLSL, ins, [("OutRough", 1), ("OutSpec", 1), ("OutNormal", 3), ("Cover", 1)], "TD water line of mission 2.6")
    for i, (n, pin) in enumerate((("BaseColor", ""), ("Roughness", "OutRough"), ("Specular", "OutSpec"), ("Normal", "OutNormal"), ("Cover", "Cover"))):
        o = new("FunctionOutput", 100, 140 * i, output_name=n, sort_priority=i)
        link(c, pin, o, "")
    mel.update_material_function(f, None)
    eal.save_loaded_asset(f, False)
    log("MF_Under26_Water")


def water():
    """M_Under26_Baked: M_Below22_Baked's three textures with the water over them."""
    path = MATS + "/M_Under26_Baked"
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Under26_Baked", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    st, mp = unreal.MaterialSamplerType, unreal.MaterialProperty
    first = "/Game/TheDrop/Props/Under25/Textures/T_Under25_Timber_"
    bc = ex("TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=eal.load_asset(first + "BC"), sampler_type=st.SAMPLERTYPE_COLOR)
    orm = ex("TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=eal.load_asset(first + "ORM"), sampler_type=st.SAMPLERTYPE_MASKS)
    n = ex("TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=eal.load_asset(first + "N"), sampler_type=st.SAMPLERTYPE_NORMAL)
    sp = custom(ex, -560, 300, "return (0.5 * saturate(O.r * 1.6 - 0.1)).xxx;      // a hollow does not shine", {"O": (orm, "RGB")}, [], "how much it shines")
    one = ex("ComponentMask", -380, 300, r=True, g=False, b=False, a=False)
    link(sp, "", one, "")
    call = over(ex, {"Col": (bc, "RGB"), "Rough": (orm, "G"), "Spec": (one, ""), "Normal": (n, "RGB"), "AO": (orm, "R")}, 0, 0)
    metal = custom(ex, 100, 500, "return (M * (1.0 - Cover)).xxx;", {"M": (orm, "B"), "Cover": (call, "Cover")}, [], "silt is no metal")
    one = ex("ComponentMask", 300, 500, r=True, g=False, b=False, a=False)
    link(metal, "", one, "")
    for a, o, k in ((call, "", mp.MP_BASE_COLOR), (call, "OutRough", mp.MP_ROUGHNESS), (call, "OutSpec", mp.MP_SPECULAR), (call, "OutNormal", mp.MP_NORMAL), (orm, "R", mp.MP_AMBIENT_OCCLUSION), (one, "", mp.MP_METALLIC)):
        if not mel.connect_material_property(a, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    s = mel.get_statistics(m)
    log("M_Under26_Baked: %d pixel instructions" % s.num_pixel_shader_instructions)


# what a hundred years left of the limewash. L (T_Under26_Lime_M, painted for the four walls of the pump house): how thick it lies, what the water wrote on it, rust, soot over the lamps
LIME = """
// how far a pixel reaches on the painting (1474.56 cm wide) comes from the place itself: asked of UV3 it is far too much along the edge to the bare rock, and a white line ran there
bool along = abs(H.N.x) > abs(H.N.y);
float4 L = TLim.SampleGrad(H.S, UV3, float2(along ? PX.y : PX.x, PX.z) / 1474.56, float2(along ? PY.y : PY.x, PY.z) / 1474.56);
float lies = L.r + 0.26 * (crumb - 0.62) + 0.10 * (C.a - 0.62);
float lim = smoothstep(0.47, 0.53, lies), thin = smoothstep(0.26, 0.50, lies), chip = exp(-pow((lies - 0.49) / 0.022, 2.0));
float3 white = lerp(float3(0.36, 0.34, 0.285), float3(0.235, 0.215, 0.17), saturate(1.25 - macro * 1.1)) * (0.80 + 0.32 * crumb + 0.12 * (C.a - 0.6));
white *= lerp(1.0, 0.78, smoothstep(0.60, 0.90, strk) * smoothstep(0.45, 0.75, m2 + 0.4 * (crumb - 0.6)));
col = lerp(col, white, max(lim, 0.22 * thin)) * (1.0 - 0.45 * chip);
rough = lerp(rough, 0.92, lim);
G *= lerp(1.0, 0.42, lim);
ao = lerp(ao, 1.0, 0.60 * lim);
float tide = saturate(L.g * (0.62 + 0.62 * crumb));
col *= lerp(float3(1.0, 1.0, 1.0), float3(0.56, 0.40, 0.25), saturate(tide * 1.7));
col = lerp(col, float3(0.036, 0.0225, 0.0130), smoothstep(0.45, 0.95, tide) * 0.88);
float ran = saturate(L.b * (0.55 + 0.75 * crumb));
col = lerp(col, float3(0.130, 0.043, 0.014) * (0.6 + 0.6 * crumb), ran * 0.88);
rough = lerp(rough, 0.95, ran);
soot = max(soot, L.a);
"""


def rock_master(name, lime):
    """M_Under24_Rock with the water of this mission over it; lime: and the painted limewash under that."""
    path = MATS + "/" + name
    here = os.path.join(ROOT, "unreal", "Python")
    with open(os.path.join(here, "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    with open(os.path.join(here, "td_ue_under24_rock.py"), encoding="utf-8") as f:
        body = re.search(r'ROCK = """(.*?)"""', f.read(), re.S).group(1)
    mark = "// mud lies in what is low first"
    if body.count(mark) != 1:
        unreal.log_error(TAG + " FAILED: the rock's code has changed, no place for the limewash")
        return
    if lime:
        body = body.replace(mark, LIME + mark)
    body = body.replace("OutAO = ", "OutHigh = high;\nOutAO = ").replace("OutNormal = ", RUN + "OutNormal = ")
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    ps, vs, vd = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    st, mp = unreal.MaterialSamplerType, unreal.MaterialProperty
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
    vn = ex("VertexNormalWS", -900, -360)
    nl = ex("Transform", -650, -360, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(vn, "", nl, "")
    ins["N"] = (nl, "")
    dist = ex("Distance", -650, -280)
    link(wp, "", dist, "A")
    link(ex("CameraPositionWS", -900, -280), "", dist, "B")
    ins["Dist"] = (dist, "")
    ins["Tone"] = (ex("ScalarParameter", -650, 150, parameter_name="Tone", default_value=0.66), "")
    ins["Tide"] = (ex("ScalarParameter", -650, 180, parameter_name="Tide", default_value=100000.0), "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i in range(4 if lime else 3):
        ins["UV%d" % i] = (ex("TextureCoordinate", -650, -100 + 60 * i, coordinate_index=i), "")
    r24 = "/Game/TheDrop/Props/Under24/Textures/T_Under24_"
    tex = [(p + k, "%s%s_%s" % (r24, n, x)) for p, n in (("TRok", "Rock"), ("TPik", "Pick"), ("TSet", "Sett"), ("TMuk", "Muck")) for k, x in (("C", "BCH"), ("N", "NRA"))]
    tex += [("TGri" + k, HOLE + "Grit_" + x) for k, x in (("C", "BCH"), ("N", "NRA"))]
    for i, (pin, at) in enumerate(tex):
        ins[pin] = (ex("TextureObject", -650, 260 + 70 * i, texture=eal.load_asset(at), sampler_type=st.SAMPLERTYPE_COLOR if pin.endswith("C") else st.SAMPLERTYPE_LINEAR_COLOR), "")
    if lime:
        ins["TLim"] = (ex("TextureObject", -650, 960, texture=eal.load_asset(TEX + "/T_Under26_Lime_M"), sampler_type=st.SAMPLERTYPE_LINEAR_COLOR), "")
    c = custom(ex, 0, 0, sides + body, ins, [("OutRough", 1), ("OutAO", 1), ("OutSpec", 1), ("OutHigh", 1), ("OutNormal", 3)], "TD rock of Low Bank" + (", limewashed" if lime else ""))
    out = ex("Transform", 300, 400, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    call = over(ex, {"Col": (c, ""), "Rough": (c, "OutRough"), "Spec": (c, "OutSpec"), "AO": (c, "OutAO"), "Height": (c, "OutHigh")}, 1100, 0)
    n = custom(ex, 1400, 400, "return normalize(lerp(N, V, Cover * 0.72));      // silt lies smooth", {"N": (out, ""), "V": (vn, ""), "Cover": (call, "Cover")}, [], "smooth under the silt")
    for a, o, k in ((call, "", mp.MP_BASE_COLOR), (call, "OutRough", mp.MP_ROUGHNESS), (call, "OutSpec", mp.MP_SPECULAR), (n, "", mp.MP_NORMAL), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION)):
        if not mel.connect_material_property(a, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    s = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (name, s.num_pixel_shader_instructions, s.num_samplers))


def paint():
    n = "T_Under26_Lime_M"
    if os.path.exists(os.path.join(SRC, n + ".png")):
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n)])
        t = eal.load_asset(TEX + "/" + n)
        # always there in full: the streamer does not see how large a Custom node lays it
        props(t, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, never_stream=True)
        eal.save_loaded_asset(t, False)
        log("the limewash's painting is in")


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def baked():
    """The painted timber: M_Under26_Baked with its own three textures."""
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    sets = [k for k in SETS if os.path.exists(os.path.join(SRC, "T_Under26_%s_BC.png" % k)) and wanted("Set" + k)]
    todo = [("T_Under26_%s_%s" % (k, x), x) for k in sets for x in ("BC", "N", "ORM")]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n, _ in todo])
    for n, x in todo:
        t = eal.load_asset(TEX + "/" + n)
        props(t, srgb=x == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[x], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if x == "N" else g.TEXTUREGROUP_WORLD)
        if x == "N":
            props(t, flip_green_channel=True)                          # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    for k in sets:
        path = MATS + "/MI_Under26_" + k
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under26_" + k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset(MATS + "/M_Under26_Baked"))
        for x, q in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, q, eal.load_asset(TEX + "/T_Under26_%s_%s" % (k, x)))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    if sets:
        log("%d baked textures, sets %s" % (len(todo), sets))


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


def material(slot):
    for p in (MATS + "/MI_Under26_" + slot, MATS + "/M_Under26_" + slot):
        if eal.does_asset_exist(p):
            return eal.load_asset(p)
    if slot not in ("Rock", "Lime", "Level"):
        unreal.log_error("%s nothing for slot %s" % (TAG, slot))
    return eal.load_asset("/Game/TheDrop/Props/Under24/Materials/MI_Under24_Rock")


def finish(n, solid=None, nanite=True):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    slots = [str(k.get_editor_property("material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
    for i, k in enumerate(slots):
        s.set_material(i, material(k))
    props(s, complex_collision_mesh=solid)
    flag = unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if n in BOXES:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(s)
        body, elems = s.get_editor_property("body_setup"), []
        for a, b in BOXES[n]:
            k = unreal.KBoxElem()
            props(k, center=unreal.Vector(*[(u + v) * 0.5 for u, v in zip(a, b)]), rotation=unreal.Rotator(0.0, 0.0, 0.0), x=float(b[0] - a[0]), y=float(b[1] - a[1]), z=float(b[2] - a[2]))
            elems.append(k)
        agg = body.get_editor_property("agg_geom")
        agg.set_editor_property("box_elems", elems)
        body.set_editor_property("agg_geom", agg)
        flag = unreal.CollisionTraceFlag.CTF_USE_DEFAULT
    props(s.get_editor_property("body_setup"), collision_trace_flag=flag)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite, target_minimum_residency_in_kb=RESIDENT if nanite else 0)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite,
        solid.get_name() if solid else "simple shapes" if n in BOXES else "itself"))


# where a foot should stand, cm: x, y, from which height the line falls, the floor
FEET = {"PumpHouse": ((-200, 30, 100, 0), (550, 150, 100, 0), (460, -160, 100, -300), (552, -160, 100, 16), (200, 350, 500, 395), (340, 413, 500, 438)), "Level": ((-1600, 60, 120, 33), (-2760, 60, 200, 70)),
        "Heading_Open": ((1000, 40, 80, -60),), "Heading_Shut": ((695, 40, 60, -7),), "Gantry": ((-400, -240, 300, 235), (-490, -312, 340, 281), (-15, -280, 200, 141))}


def probe():
    """Sets the walked pieces up far from everything, lets lines fall on them and takes them away again."""
    sub, far = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.Vector(900000.0, 900000.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for k, at in FEET.items():
        m = eal.load_asset(DEST + "/SM_Under26_" + k)
        if m is None or not (wanted(k) or wanted("Walk")):
            continue
        a, said = sub.spawn_actor_from_object(m, far), []
        for x, y, z, want in at:
            p = far + unreal.Vector(x, y, z)
            hit = unreal.SystemLibrary.line_trace_single(w, p, p - unreal.Vector(0.0, 0.0, 700.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else None
            v = next((q for q in (t or ()) if isinstance(q, unreal.Vector)), None)
            z_ = None if t is None else (t[4] if isinstance(t[4], unreal.Vector) else v).z
            said.append("%s%d %d: %s, want %d" % ("" if z_ is not None and abs(z_ - want) < 3 else "OFF ", x, y, "nothing" if z_ is None else "%.0f" % z_, want))
        sub.destroy_actor(a)
        log("%s: %s" % (k, "; ".join(said)))


def resident():
    """So much of every Nanite mesh stays in memory. Else the first seconds show it coarse, and the lamp's shadow pages keep black fields of that."""
    for k in MESHES:
        s = eal.load_asset("%s/SM_Under26_%s" % (DEST, k)) if eal.does_asset_exist("%s/SM_Under26_%s" % (DEST, k)) else None
        if s is None:
            continue
        ns = s.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            continue
        props(ns, target_minimum_residency_in_kb=RESIDENT)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        log("SM_Under26_%s: %d kB stay in memory" % (k, s.get_editor_property("nanite_settings").get_editor_property("target_minimum_residency_in_kb")))


def main():
    if "Resident" in ONLY:
        resident()
    if "Function" in ONLY:
        function()
    if wanted("Water"):
        water()
    if wanted("Paint"):
        paint()
    if wanted("Master") or wanted("Water"):
        rock_master("M_Under26_Rock", False)
        rock_master("M_Under26_Lime", True)
        path = MATS + "/MI_Under26_Level"                            # the level's rock knows the line of every winter, 0.52 m over the pump house's floor
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under26_Level", MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset(MATS + "/M_Under26_Rock"))
        mel.set_material_instance_scalar_parameter_value(i, "Tide", 52.0)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    baked()
    names = []
    for k in WALKED:
        f = os.path.join(SRC, "SM_Under26_%s_Walk.fbx" % k)
        if (wanted("Walk") or wanted(k)) and os.path.exists(f):
            names.append(("SM_Under26_%s_Walk" % k, f))
    for k in MESHES:
        f = os.path.join(SRC, "SM_Under26_%s.fbx" % k)
        plain = f.replace(".fbx", "_Walk.fbx")
        if (wanted(k) or (wanted("Walk") and k in WALKED and not eal.does_asset_exist(DEST + "/SM_Under26_" + k))) and (os.path.exists(f) or (k in WALKED and os.path.exists(plain))):
            names.append(("SM_Under26_" + k, f if os.path.exists(f) else plain))
    bring(names)
    for n, f in names:
        plain, k = f.endswith("_Walk.fbx"), n[11:]
        finish(n, eal.load_asset("%s/%s_Walk" % (DEST, n)) if k in WALKED and not plain else None, not plain)
    if names:
        probe()


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
