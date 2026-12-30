"""THE DROP - mission 2.6's level, L_M2_FloodPulse: the foot of Number Three Winze, the level and the old steam pump house, 181 m down. Nothing of the town is in it.

  q.ue("unreal/Python/td_ue_floodpulse.py", tag="[TD flood]", who="lead", level=True, env={"TD_FLOOD": "level"}, timeout=1200)

TD_FLOOD: level (the default) saves L_M2_BadAir under the new name, takes everything out but what every night level needs, and places the mission; stand: only the mission's own
things, again; water: the water's material as well. Places are metres in the mission's frame: the middle of the pump house's floor, x along it, y across, z up
(unreal/Setup/SPEC_M26_FloodPulse.md), which is the engine's own frame, moved. What a mesh is not there for yet has a stand-in out of plain shapes; the log says which.
"""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_LOWBANK_NO_RUN"] = "1"
import td_ue_oldlowbank as L  # noqa: E402

S, C, E, V, R = L.S, L.C, L.E, L.V, L.R
eal, eas, les = L.eal, L.eas, L.les
mel, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
TAG = "[TD flood]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_BadAir", "/Game/TheDrop/Maps/L_M2_FloodPulse"
S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M26"
E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
S.PLAY = L.PLAY = PLAY = "Flood/Play"
S.THINGS = L.THINGS = THINGS = "Flood/Things"
S.LIGHTS = L.LIGHTS = "Flood/Lights"
P26 = "/Game/TheDrop/Props/Under26/SM_Under26_"
MATS = "/Game/TheDrop/Props/Under26/Materials"
ZERO = V(0.0, 0.0, -18100.0)
CUBE, MISSING = L.CUBE, L.MISSING
WOOD, IRON, YELLOW, RED, FOIL, TIN = L.WOOD, L.IRON, (150, 118, 40), (120, 34, 28), (190, 84, 30), (150, 152, 150)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def at(x, y, z=0.0):
    return (ZERO.x + 100.0 * x, ZERO.y + 100.0 * y, ZERO.z + 100.0 * z)


def put(name, label, p, yaw=0.0, stand_in=(), collide=True, loose=False, pitch=0.0, roll=0.0, scale=1.0, folder=None):
    """stand_in: [((size in m), (place in m in its own frame), colour)]."""
    rot, path = R(roll=roll, pitch=pitch, yaw=yaw), P26 + name
    folder = folder or THINGS
    if eal.does_asset_exist(path):
        return C.piece(path, label, at(*p), rot, folder, collide=collide, loose=loose, scale=scale)
    MISSING.add(name)
    root = None
    M = unreal.MathLibrary
    for i, (size, (x, y, z), colour) in enumerate(stand_in):
        q = V(*at(*p)) + M.get_forward_vector(rot) * (100.0 * x) + M.get_right_vector(rot) * (100.0 * y) + M.get_up_vector(rot) * (100.0 * z)
        a = C.piece(CUBE, "%s_%d" % (label, i), (q.x, q.y, q.z), rot, folder, scale=size, mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % colour, colour, 0.8)}, collide=collide, loose=loose or i > 0 or len(stand_in) > 1)
        if root is None:
            root = a
        else:
            a.attach_to_actor(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return root


def spot(label, name, verb, p, hold, half):
    a = E.put(unreal.TDMissionSpot, "Spot_" + label, at(*p), (0.0, 0.0, 0.0), PLAY)
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half))
    return a


# ------------------------------------------------------------------ the water
WATER = r"""
struct TDFlood26
{
    // whole numbers: with fractions the cells get straight edges as soon as the clock has run for a while
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    // every octave turned against the one before it, or one sees the squares it is made of
    float2 Turn(float2 p) { return float2(0.80 * p.x - 0.60 * p.y, 0.60 * p.x + 0.80 * p.y); }
    float F(float2 p, int n)
    {
        float s = 0.0, a = 0.5, w = 0.0;
        for (int i = 0; i < n; i++) { s += a * N(p); w += a; p = Turn(p) * 2.07 + 11.3; a *= 0.5; }
        return s / w;
    }
    // metres in, metres out. Rough 0: it stands; 1: it comes through the mouth of the level
    float Swell(float2 x, float t, float r)
    {
        float a = N(Turn(x) * 0.9 - float2(t * (0.05 + 0.9 * r), t * (0.03 - 0.5 * r))) + 0.5 * N(x * 2.1 - float2(t * (0.10 + 2.2 * r), -t * 0.08)) + 0.25 * N(Turn(Turn(x)) * 4.9 + float2(-t * (0.12 + 2.4 * r), t * 0.35));
        return (a / 1.75 - 0.5) * (0.006 + 0.13 * r * r);
    }
    float Fine(float2 x, float t, float r)
    {
        return (0.6 * N(Turn(x) * 10.0 - float2(t * (0.22 + 3.2 * r), t * 0.17)) + 0.4 * N(x * 21.0 + float2(t * 0.25, -t * (0.24 + 1.4 * r)))) * (0.0011 + 0.011 * r);
    }
};
TDFlood26 W;
"""
FACE = WATER + r"""
float2 x = P.xy * 0.01;
float r = saturate(Rough), e = 0.018;
float h = W.Swell(x, T, r) + W.Fine(x, T, r);
float hx = W.Swell(x + float2(e, 0), T, r) + W.Fine(x + float2(e, 0), T, r);
float hy = W.Swell(x + float2(0, e), T, r) + W.Fine(x + float2(0, e), T, r);
float3 n = normalize(float3((h - hx) / e, (h - hy) / e, 1.0));
// foam lies in threads that the water pulls out along its way, closed in the middle, lace at the edges; a lot of it before the mouth of the level, a few left where it stands
float2 q = x - float2(T * (0.03 + 1.25 * r), 0.0);
q += 0.9 * (float2(W.F(q * 0.55 + 3.7, 3), W.F(q * 0.55 + 19.1, 3)) - 0.5);
float v = 1.0 - abs(2.0 * W.F(float2(q.x * 0.75, q.y * 1.9), 4) - 1.0);
float near = saturate(1.0 - length(x - Mouth.xy) / 5.5) * r;
float band = smoothstep(0.79 - 0.08 * r - 0.12 * near, 1.0 - 0.03 * near, v) * smoothstep(0.38, 0.64, W.F(q * 0.42 + 31.0, 3) + 0.30 * r);
float grain = W.N(q * 85.0);
float lace = smoothstep(0.66 - 0.46 * band, 0.90 - 0.36 * band, 0.58 * W.F(q * 7.0 + 2.0, 3) + 0.42 * W.F(W.Turn(q) * 26.0 + 9.0, 2));
float foam = band * lace * (0.40 + 0.60 * grain) * saturate(0.46 + 0.75 * r);
// what shoots over the sill is drawn out into streaks along its way
float2 down = x - float2(T * 4.5, 0.12 * W.N(x * 1.3));
float pulled = 0.55 * W.F(down * float2(0.9, 9.0), 3) + 0.45 * W.F(down * float2(3.6, 31.0) + 5.0, 3);
foam = max(foam, White * smoothstep(0.62 - 0.22 * White, 0.86 - 0.26 * White, pulled) * (0.35 + 0.65 * W.N(down * float2(20.0, 75.0))));
return float4(n * 0.5 + 0.5, saturate(foam));
"""
# water that comes out of a mine is full of silt: milky brown while it runs, darker where it stands and clears, in slow clouds; the crests are thin and let more light through
BODY = WATER + r"""
float2 x = P.xy * 0.01;
float r = saturate(Rough);
float cloud = W.F(x * 0.8 - float2(T * (0.02 + 0.9 * r), 0.0), 3) - 0.5, crest = W.Swell(x, T, r) / (0.006 + 0.13 * r * r);
return lerp(float3(0.046, 0.033, 0.021), float3(0.100, 0.071, 0.045), smoothstep(0.0, 0.6, r)) * (1.0 + 0.9 * cloud + 0.5 * crest);
"""
LIFT = WATER + r"""
float3 way = float3(0.0, 0.0, 100.0 * W.Swell(P.xy * 0.01, T, saturate(Rough)));
// the wave that runs in front of it all (Rim 2) is no smooth ball: it boils
if (Rim > 1.5)
{
    way += Nv * (42.0 * (W.F(float2(P.y * 0.021 + 3.0, P.z * 0.030 - T * 3.1), 3) - 0.42)) + float3(34.0 * (W.F(float2(P.y * 0.045, T * 2.3), 2) - 0.5), 0.0, 0.0);
}
return way;
"""

# The piece that pours out of the level (Rim 1) ends in fingers and not in a hem: at its sides, at its toe, and where it is about to go under what stands in the room (Water: that height)
EDGE = WATER + r"""
if (Rim < 0.5) { return 1.0; }
if (Rim > 1.5)                     // the wave in front: its outline is torn, from wherever one looks
{
    float2 q = float2(P.y * 0.01, P.z * 0.01 - T * 1.9);
    return 0.3333 + 3.2 * abs(dot(Nv, V)) - 1.15 * (0.6 * W.F(q * 9.0, 3) + 0.4 * W.F(q * 31.0 + 5.1, 2));
}
float side = 1.0 - abs(2.0 * UV.y - 1.0), along = UV.x;
float2 run = float2(along * 2.6 - T * 2.4, UV.y * 2.6);
float fingers = 0.62 * W.F(run * float2(1.3, 8.0), 3) + 0.38 * W.F(run * float2(3.4, 21.0) + 3.7, 2);
float hold = min(side * lerp(14.0, 5.0, saturate(along * 2.0)), (1.0 - along) * 5.0);
float over = (P.z - Water) * 0.2 + 0.15;
return 0.3333 + min(hold, lerp(9.0, over, smoothstep(0.30, 0.45, along))) - 0.95 * fingers;
"""


def water_material():
    name, path, made = "M_Under26_Flood", MATS + "/M_Under26_Flood", "4"
    if eal.does_asset_exist(path) and os.environ.get("TD_FLOOD") != "flood" and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    # filled anew and not made anew: the level points to it
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("tangent_space_normal", False)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("has_pixel_animation", True)                # it moves inside its own face: what the picture remembers of it must not be dragged into threads
    X = unreal

    def ex(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def custom(code, out, x, y, inputs):
        n = ex(X.MaterialExpressionCustom, x, y, code=code, output_type=out, description="TD flood")
        ways = []
        for k in inputs:
            i = X.CustomInput()
            i.set_editor_property("input_name", k)
            ways.append(i)
        n.set_editor_property("inputs", ways)
        for k, src in inputs.items():
            if not mel.connect_material_expressions(src, "", n, k):
                raise RuntimeError("the water's material: " + k)
        return n
    pos = ex(X.MaterialExpressionWorldPosition, -1400, 0)
    still = ex(X.MaterialExpressionWorldPosition, -1400, 420, world_position_shader_offset=X.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    clock = ex(X.MaterialExpressionTime, -1400, 120)
    rough = ex(X.MaterialExpressionScalarParameter, -1400, 220, parameter_name="Rough", default_value=0.05)
    mouth = ex(X.MaterialExpressionConstant3Vector, -1400, 320, constant=X.LinearColor(-6.5, 0.6, 0.0, 0.0))
    white = ex(X.MaterialExpressionScalarParameter, -1400, 520, parameter_name="White", default_value=0.0)
    face = custom(FACE, X.CustomMaterialOutputType.CMOT_FLOAT4, -1000, 0, {"P": still, "T": clock, "Rough": rough, "Mouth": mouth, "White": white})
    rim = ex(X.MaterialExpressionScalarParameter, -1400, 620, parameter_name="Rim", default_value=0.0)
    turned = ex(X.MaterialExpressionVertexNormalWS, -1400, 920)
    lift = custom(LIFT, X.CustomMaterialOutputType.CMOT_FLOAT3, -1000, 420, {"P": still, "T": clock, "Rough": rough, "Rim": rim, "Nv": turned})
    rgb = ex(X.MaterialExpressionComponentMask, -760, -60, r=True, g=True, b=True, a=False)
    foam = ex(X.MaterialExpressionComponentMask, -760, 100, r=False, g=False, b=False, a=True)
    mel.connect_material_expressions(face, "", rgb, "")
    mel.connect_material_expressions(face, "", foam, "")
    two = ex(X.MaterialExpressionMultiply, -600, -60, const_b=2.0)
    one = ex(X.MaterialExpressionSubtract, -460, -60, const_b=1.0)
    mel.connect_material_expressions(rgb, "", two, "A")
    mel.connect_material_expressions(two, "", one, "A")
    mel.connect_material_property(one, "", X.MaterialProperty.MP_NORMAL)

    def blend(a, b, y, prop, under=None):
        cls = X.MaterialExpressionConstant3Vector if isinstance(a, tuple) else X.MaterialExpressionConstant
        kw = (lambda c: dict(constant=X.LinearColor(c[0], c[1], c[2], 1.0))) if isinstance(a, tuple) else (lambda c: dict(r=c))
        p, q = under or ex(cls, -520, y, **kw(a)), ex(cls, -520, y + 80, **kw(b))
        n = ex(X.MaterialExpressionLinearInterpolate, -280, y)
        mel.connect_material_expressions(p, "", n, "A")
        mel.connect_material_expressions(q, "", n, "B")
        mel.connect_material_expressions(foam, "", n, "Alpha")
        mel.connect_material_property(n, "", prop)
    body = custom(BODY, X.CustomMaterialOutputType.CMOT_FLOAT3, -1000, 640, {"P": still, "T": clock, "Rough": rough})
    blend((0.1, 0.1, 0.1), (0.31, 0.27, 0.215), 200, X.MaterialProperty.MP_BASE_COLOR, under=body)
    blend(0.075, 0.62, 400, X.MaterialProperty.MP_ROUGHNESS)
    blend(0.26, 0.20, 560, X.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(lift, "", X.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    stands = ex(X.MaterialExpressionScalarParameter, -1400, 720, parameter_name="Water", default_value=-1000000.0)
    uv = ex(X.MaterialExpressionTextureCoordinate, -1400, 820)
    eye = ex(X.MaterialExpressionCameraVectorWS, -1400, 1020)
    edge = custom(EDGE, X.CustomMaterialOutputType.CMOT_FLOAT1, -1000, 820, {"P": pos, "T": clock, "UV": uv, "Rim": rim, "Water": stands, "Nv": turned, "V": eye})
    mel.connect_material_property(edge, "", X.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


FALL = r"""
struct TDFall26
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
};
TDFall26 F;
// threads that fall, faster the lower they are; Amount: how much of the round is water
// the round of the engine's cylinder has no use for its V: by the place then
float2 a = float2((P.x + 0.7 * P.y) * 0.16 + 1.2 * F.N(float2(P.x * 0.03, P.z * 0.006 + T * 1.1)), P.z * 0.026 + T * 15.0);
float s = 0.44 * F.N(a) + 0.34 * F.N(a * float2(2.7, 2.1) + 7.1) + 0.22 * F.N(a * float2(6.3, 4.2) + 3.3);
return s - (0.72 - 0.30 * Amount);
"""


def fall_material():
    name, path = "M_Under26_Fall", MATS + "/M_Under26_Fall"
    if eal.does_asset_exist(path) and "water" not in os.environ.get("TD_FLOOD", ""):
        old = eal.load_asset(path)
        if old.get_editor_property("has_pixel_animation"):            # else it is an older one
            return old
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("has_pixel_animation", True)                # it moves inside its own face: what the picture remembers of it must not be dragged into threads
    X = unreal
    uv = mel.create_material_expression(m, X.MaterialExpressionWorldPosition, -900, 0)
    clock = mel.create_material_expression(m, X.MaterialExpressionTime, -900, 100)
    amount = mel.create_material_expression(m, X.MaterialExpressionScalarParameter, -900, 200)
    amount.set_editor_property("parameter_name", "Amount")
    amount.set_editor_property("default_value", 0.5)
    n = mel.create_material_expression(m, X.MaterialExpressionCustom, -600, 0)
    n.set_editor_property("code", FALL)
    n.set_editor_property("output_type", X.CustomMaterialOutputType.CMOT_FLOAT1)
    ways = []
    for k in ("P", "T", "Amount"):
        i = X.CustomInput()
        i.set_editor_property("input_name", k)
        ways.append(i)
    n.set_editor_property("inputs", ways)
    for k, src in (("P", uv), ("T", clock), ("Amount", amount)):
        if not mel.connect_material_expressions(src, "", n, k):
            raise RuntimeError("the fall's material: " + k)
    half = mel.create_material_expression(m, X.MaterialExpressionAdd, -360, 0)
    half.set_editor_property("const_b", 0.3333)
    mel.connect_material_expressions(n, "", half, "A")
    mel.connect_material_property(half, "", X.MaterialProperty.MP_OPACITY_MASK)
    c = mel.create_material_expression(m, X.MaterialExpressionConstant3Vector, -360, -200)
    c.set_editor_property("constant", X.LinearColor(0.055, 0.046, 0.036, 1.0))
    mel.connect_material_property(c, "", X.MaterialProperty.MP_BASE_COLOR)
    for v, prop, y in ((0.16, X.MaterialProperty.MP_ROUGHNESS, 120), (0.35, X.MaterialProperty.MP_SPECULAR, 200)):
        k = mel.create_material_expression(m, X.MaterialExpressionConstant, -360, y)
        k.set_editor_property("r", v)
        mel.connect_material_property(k, "", prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


# ------------------------------------------------------------------ the level
def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    keep, gone, left = ("TD_Night", "TD_Rope", "NightEye"), 0, []
    for a in eas.get_all_level_actors():
        if not E.mine(a) or isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        if a.get_actor_label() in keep or isinstance(a, unreal.PostProcessVolume):
            left.append(a.get_actor_label())
            continue
        eas.destroy_actor(a)
        gone += 1
    L.eye()
    log("%d actors out; left: %s" % (gone, ", ".join(left)))


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("Flood/"):
            eas.destroy_actor(a)
    LIME, ROCK = (150, 146, 130), (92, 86, 78)
    E.put(unreal.PlayerStart, "Start_26", at(-27.3, 0.75, 1.75), (0.0, 0.0, 4.0), PLAY)
    priya = S.person("Priya", "Priya", at(-25.4, 0.05, 0.67), 150.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("Flood/People")

    # the rock
    room = put("PumpHouse", "PumpHouse", (0.0, 0.0, 0.0), stand_in=(((13.0, 6.8, 0.2), (0.0, 0.0, -0.1), ROCK), ((5.9, 0.5, 5.9), (-3.55, 3.65, 2.95), LIME), ((5.6, 1.7, 3.95), (2.2, 3.95, 1.975), LIME), ((5.6, 0.3, 2.05), (2.2, 4.95, 4.97), LIME),
               ((5.6, 1.9, 0.3), (2.2, 4.0, 6.15), LIME), ((1.5, 0.5, 5.9), (5.75, 3.65, 2.95), LIME), ((13.0, 0.5, 5.9), (0.0, -3.65, 2.95), LIME), ((0.5, 3.0, 5.9), (-6.75, -1.9, 2.95), LIME), ((0.5, 1.8, 5.9), (-6.75, 2.5, 2.95), LIME),
               ((0.5, 2.0, 3.8), (-6.75, 0.6, 4.0), LIME), ((0.5, 2.85, 5.9), (6.75, -1.975, 2.95), LIME), ((0.5, 2.05, 5.9), (6.75, 2.375, 2.95), LIME), ((0.5, 1.9, 3.9), (6.75, 0.4, 3.95), LIME), ((13.0, 7.0, 0.3), (0.0, 0.0, 6.05), LIME)))
    put("Level", "Level", (0.0, 0.0, 0.0), stand_in=(((20.2, 2.0, 0.2), (-16.4, 0.6, 0.25), ROCK), ((20.2, 0.3, 2.9), (-16.4, -0.55, 1.4), ROCK), ((20.2, 0.3, 2.9), (-16.4, 1.75, 1.4), ROCK), ((20.2, 2.6, 0.3), (-16.4, 0.6, 2.9), ROCK),
        ((2.8, 2.6, 0.2), (-27.6, 0.6, 0.6), ROCK), ((0.3, 2.6, 7.0), (-28.95, 0.6, 4.1), ROCK), ((2.8, 0.3, 7.0), (-27.6, -0.55, 4.1), ROCK), ((2.8, 0.3, 7.0), (-27.6, 1.75, 4.1), ROCK)))
    shut = put("Heading_Shut", "Heading_Shut", (0.0, 0.0, 0.0), stand_in=(((0.6, 1.9, 2.0), (7.4, 0.4, 0.9), ROCK), ((7.0, 1.9, 0.2), (10.0, 0.4, -0.7), ROCK)))
    opened = put("Heading_Open", "Heading_Open", (0.0, 0.0, 0.0), stand_in=(((7.0, 1.9, 0.2), (10.0, 0.4, -0.7), ROCK),))
    gantry = put("Gantry", "Gantry", (0.0, 0.0, 0.0), stand_in=[((4.6, 1.35, 0.1), (-3.5, -2.625, 2.30), WOOD)] + [((0.30, 0.8, 0.06), (0.75 - 0.27 * i, -2.8, 0.26 + 0.26 * i), WOOD) for i in range(8)] + [((0.16, 0.16, 2.3), (x, -2.05, 1.15), WOOD) for x in (-5.6, -3.5, -1.4)] + [((1.6, 0.3, 0.45), (-3.6, -3.1, 2.57), WOOD)])
    ruin = put("GantryGone", "GantryGone", (0.0, 0.0, 0.0), stand_in=(((0.16, 0.16, 1.4), (-5.6, -2.05, 0.7), WOOD), ((0.16, 0.16, 2.3), (-3.5, -2.05, 1.15), WOOD)))
    floats = [put("Barrel", "Barrel", (3.0, 1.9, 0.5), loose=True, collide=False, stand_in=(((0.55, 0.55, 0.8), (0.0, 0.0, 0.0), WOOD),))]
    floats += [put("Wood_" + k, "Wood_%s_%d" % (k, i), (2.0 + i, -2.0, 0.3), loose=True, collide=False, stand_in=(((2.2 - 0.4 * i, 0.22, 0.08), (0.0, 0.0, 0.0), WOOD),)) for i, k in enumerate(("A", "B", "C", "A", "B"))]

    # what men have put there
    put("Pump", "Pump", (1.0, -0.6, 0.0), stand_in=(((3.4, 1.2, 0.35), (0.0, 0.0, 0.17), IRON), ((1.2, 1.2, 0.8), (-1.0, 0.0, 0.9), WOOD), ((1.1, 1.2, 0.9), (1.0, 0.0, 0.95), IRON), ((0.6, 0.6, 1.0), (1.0, 0.0, 1.8), IRON)))
    put("RisingMain", "RisingMain", (0.0, 0.0, 0.0), collide=False, stand_in=(((6.4, 0.22, 0.22), (1.9, 4.45, 4.5), IRON), ((0.22, 0.22, 4.4), (4.0, 3.2, 2.2), IRON)))
    put("SteamPipe", "SteamPipe", (0.0, 0.0, 0.0), collide=False, stand_in=(((6.6, 0.26, 0.26), (-3.2, -3.22, 2.75), (120, 112, 96)),))
    put("Ladder", "Ladder", (-0.15, 3.30, 0.0), collide=False, stand_in=[((0.05, 0.05, 4.8), (x, 0.0, 2.5), IRON) for x in (-0.21, 0.21)] + [((0.42, 0.03, 0.03), (0.0, 0.0, 0.3 + 0.28 * i), IRON) for i in range(16) if i != 6])
    put("GaugeBoard", "GaugeBoard", (-0.95, 3.38, 0.0), collide=False, stand_in=(((0.24, 0.04, 4.1), (0.0, -0.02, 2.05), IRON),))
    put("Tuft", "Tuft", (-3.9, -3.14, 2.90), collide=False, stand_in=(((0.4, 0.2, 0.16), (0.0, 0.0, 0.08), YELLOW),))
    scratch = MATS + "/MI_Under26_Scratch"
    if eal.does_asset_exist(scratch):
        a = E.put(unreal.DecalActor, "Scratch", at(-0.56, 3.36, 3.52), (0.0, 0.0, 90.0), THINGS)
        a.decal.set_editor_property("decal_material", eal.load_asset(scratch))
        a.decal.set_editor_property("decal_size", V(14.0, 37.0, 11.5))
    else:
        MISSING.add("MI_Under26_Scratch")
    chalk = None
    if eal.does_asset_exist(MATS + "/MI_Under26_Chalk"):
        chalk = E.put(unreal.DecalActor, "Chalk", at(-0.55, 3.33, 3.72), (0.0, 0.0, 90.0), THINGS)
        chalk.decal.set_editor_property("decal_material", eal.load_asset(MATS + "/MI_Under26_Chalk"))
        chalk.decal.set_editor_property("decal_size", V(14.0, 11.0, 1.8))
    else:
        MISSING.add("MI_Under26_Chalk")
    stop = C.piece(CUBE, "Heading_End", at(13.6, 0.4, 0.4), R(roll=0.0, pitch=0.0, yaw=0.0), PLAY, scale=(0.3, 3.0, 4.0), collide=True)       # behind the hole there is nothing yet
    stop.set_actor_hidden_in_game(True)
    stop.set_is_temporarily_hidden_in_editor(True)
    rope = C.piece("/Engine/BasicShapes/Cylinder", "Rope", at(-27.75, 0.35, 4.3), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.0105, 0.0105, 7.0), mats={0: S.paint("M_Flood_Rope", (150, 140, 120), 0.85)}, collide=False)
    rope.static_mesh_component.set_cast_shadow(False)
    bags = [put("BagCamp", "BagCamp", (-27.0, -0.12, 0.70), yaw=20.0, loose=True, collide=False, stand_in=(((0.28, 0.28, 0.62), (0.0, 0.0, 0.31), YELLOW),)),
            put("BagRope", "BagRope", (-26.75, 1.32, 0.70), yaw=-50.0, loose=True, collide=False, stand_in=(((0.28, 0.28, 0.62), (0.0, 0.0, 0.31), RED),))]
    foil = put("FoilBag", "FoilBag", (1.95, 4.35, 3.95), loose=True, collide=False, stand_in=(((1.5, 0.08, 0.9), (0.0, 0.40, 0.45), FOIL), ((0.08, 0.8, 0.9), (-0.75, 0.0, 0.45), FOIL), ((0.08, 0.8, 0.9), (0.75, 0.0, 0.45), FOIL)))
    tin = put("Tin", "Tin", (1.80, 3.72, 3.95), loose=True, collide=False, stand_in=(((0.09, 0.09, 0.07), (0.0, 0.0, 0.13), TIN),))

    # the water
    face = put("Water", "Water", (0.0, 0.0, -1.0), loose=True, collide=False, stand_in=(((42.6, 8.6, 0.01), (-7.7, 0.7, -0.005), (30, 22, 16)),))
    face.static_mesh_component.set_cast_shadow(False)
    if "Water" not in MISSING:
        face.static_mesh_component.set_material(0, water_material())
        fall_material()
        os.environ["TD_FLOOD"] = os.environ.get("TD_FLOOD", "").replace("water", "")                 # made once is enough
    wade = E.put(unreal.TDWadeZone, "Wade", at(-7.5, 0.6, 2.0), (0.0, 0.0, 0.0), "Flood/Water")
    E.props(wade, trigger_half_extent=V(2300.0, 700.0, 500.0), surface_z=ZERO.z - 100000.0, max_depth=400.0)

    # the play
    sp = dict(
        lines_spot=spot("Lines", "the brown lines on the wall", "Look at", (-3.3, 3.36, 0.55), 0.8, (70.0, 10.0, 26.0)),
        packet_spot=spot("Packet", "what hangs behind the pipe", "Look at", (-3.9, -3.10, 2.96), 0.8, (28.0, 16.0, 18.0)),
        scratch_spot=spot("Scratch", "what somebody has cut into the wall", "Read", (-0.75, 3.34, 2.85), 0.9, (45.0, 10.0, 75.0)),
        bag_spots=[spot("Bag_Camp", "the camp bag", "Take", (-27.0, -0.12, 1.03), 0.5, (24.0, 24.0, 38.0)), spot("Bag_Rope", "the rope bag", "Take", (-26.75, 1.32, 1.03), 0.5, (24.0, 24.0, 38.0))],
        hand_spot=spot("Hand_Up", "the bag to her", "Hand", (0.45, 3.02, 1.60), 0.9, (34.0, 16.0, 50.0)),
        ladder_spot=spot("Ladder", "the ladder", "Climb", (-0.15, 3.22, 1.45), 1.0, (26.0, 10.0, 60.0)),
        together_spot=spot("Together", "the foil bag", "Get into", (1.95, 4.40, 4.35), 1.4, (62.0, 34.0, 34.0)),
        pipe_spot=spot("Pipe", "the bags on the pipe", "Hang", (3.30, 4.36, 4.62), 1.2, (60.0, 18.0, 26.0)),
        chalk_spot=spot("Chalk", "a line where the water stands", "Draw", (-0.36, 3.42, 3.98), 1.0, (22.0, 22.0, 18.0)),
        stub_spot=spot("Stub", "the stub", "Light", (1.80, 3.72, 4.02), 0.9, (16.0, 16.0, 14.0)),
        tin_spot=spot("Tin", "some water", "Warm", (1.80, 3.72, 4.10), 1.4, (16.0, 16.0, 14.0)),
        answer_spot=spot("Answer", "", "Answer", (1.80, 2.90, 5.00), 0.35, (9.0, 9.0, 9.0)),
        opening_spot=spot("Opening", "where it went", "Look", (7.6, 0.4, 0.75), 0.8, (30.0, 80.0, 70.0)))
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    m = E.put(unreal.TDMissionFlood, "Mission_26", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, priya=priya, her_stand=E.asset(kit + "Idle"), her_sit=E.asset(kit + "Sit"), bags=bags, foil_bag=foil, chalk=chalk, tin=tin, flame_glow=E.glow_material("M_Under_Flame", (255, 158, 62), 34.0), water=face, wade=wade, water_paint=water_material(), fall_paint=fall_material(),
            lines=eal.load_asset(MATS + "/MPC_Under26") if eal.does_asset_exist(MATS + "/MPC_Under26") else None, floats=[f for f in floats if f is not None], gantry=gantry, gantry_gone=ruin, shut=shut, open=opened, **sp)
    log("mission placed: Priya %s, room %s; stand-ins for: %s" % (priya is not None, room is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if os.environ.get("TD_FLOOD") == "flood":                    # only what the water looks like
            st = mel.get_statistics(water_material())
            log("the flood has %d pixel instructions" % st.num_pixel_shader_instructions)
            return
        if "level" in os.environ.get("TD_FLOOD", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_FLOOD_NO_RUN") != "1":
    main()
