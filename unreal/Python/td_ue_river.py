"""THE DROP - mission 2.7's level, L_M2_River: the gap behind the pump house, the passage with the numbers, the pitch, the Roaring Gallery and Camp 3. Nothing of the town is in it.

  q.ue("unreal/Python/td_ue_river.py", tag="[TD river]", who="lead", level=True, env={"TD_RIVER": "level"}, timeout=1200)

TD_RIVER: level (the default) saves L_M2_FloodPulse under the new name, takes everything out but what every night level needs, and places the mission; stand: only the mission's own
things, again; water: the river's material as well. Places are metres in the mission's frame: on the water straight under the pitch, x downstream, y to the far bank, z up
(unreal/Setup/SPEC_M27_TheRiver.md). The passage behind the gap keeps the frame of 2.6 and lies PART1 away. What a mesh is not there for yet has a stand-in; the log says which.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_FLOOD_NO_RUN"] = "1"
import td_ue_floodpulse as F  # noqa: E402

L, S, C, E, V, R = F.L, F.S, F.C, F.E, F.V, F.R
eal, eas, les, mel, tools = F.eal, F.eas, F.les, F.mel, F.tools
TAG = "[TD river]"
LEVEL = "/Game/TheDrop/Maps/L_M2_River"
F.FROM = "/Game/TheDrop/Maps/L_M2_FloodPulse"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M27"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
F.PLAY = S.PLAY = L.PLAY = PLAY = "River/Play"
F.THINGS = S.THINGS = L.THINGS = THINGS = "River/Things"
S.LIGHTS = L.LIGHTS = "River/Lights"
F.P26 = "/Game/TheDrop/Props/River27/SM_River27_"
P28 = "/Game/TheDrop/Props/Pool28/SM_Pool28_"
P26 = "/Game/TheDrop/Props/Under26/SM_Under26_"
MATS = "/Game/TheDrop/Props/River27/Materials"
F.ZERO = ZERO = V(0.0, 0.0, -30100.0)
PART1 = (-220.0, 0.0, 119.0)
CUBE, MISSING, at, put, spot, log = F.CUBE, F.MISSING, F.at, F.put, F.spot, F.log
ROCK, CLAY, WET, WOOD, IRON, TIN, YELLOW, RED = (158, 148, 128), (120, 110, 94), (112, 104, 90), F.WOOD, F.IRON, F.TIN, F.YELLOW, F.RED

# the way: number, place, where it looks (yaw), in part 1 or not. What is painted on them: 1 to 4, then 23 and so on
WAY = [(1, (17.9, -1.05, 0.05), 90.0, True), (2, (25.5, 2.55, -2.6), -90.0, True), (3, (33.0, 0.55, -5.2), 90.0, True), (4, (40.5, 4.45, -7.5), -90.0, True), (23, (-8.0, 1.12, 54.5), -90.0, False),
       (24, (-2.95, -1.45, 14.9), 60.0, False), (25, (-3.2, -6.35, 2.4), 90.0, False), (26, (-4.62, -2.0, 2.2), 20.0, False), (27, (-3.4, 12.92, 2.6), -90.0, False), (28, (3.2, 13.15, 3.4), -90.0, False)]


def wall():
    """The forty-four that are only seen from the camp: up and down the near wall, each in sight of the next, as a survey is."""
    import random
    r, out = random.Random(27), []
    for i in range(44):
        u = i / 43.0
        x = 1.5 + 44.0 * u + r.uniform(-0.6, 0.6)
        z = 2.2 + 7.0 * abs(((i * 0.618) % 1.0) - 0.5) * 2.0 + 5.0 * u * r.random()
        out.append((29 + i, (x, -6.32 - 0.6 * (z > 6.0), z), 90.0 + r.uniform(-18.0, 18.0), False))
    return out


RIVER = F.WATER.replace("TDFlood26", "TDRiver27") + r"""
float2 x = P.xy * 0.01 - Origin.xy;
// one speed for all of it: were it faster in the middle, what floats on it would be drawn out into stripes, the longer the more
const float u = 2.2;
// stones in its bed: before each of them it heaps up, behind them stand waves as long as the water is fast (6.28 u u / g)
float3 B[6] = { float3(-19.0, 5.0, 0.8), float3(-9.0, 3.2, 1.0), float3(-2.5, 6.4, 0.9), float3(4.5, 2.8, 1.1), float3(11.0, 5.6, 0.9), float3(19.5, 3.4, 1.0) };
float e = 0.03, white = 0.0;
float3 h = 0.0;
for (int k = 0; k < 3; k++)
{
    float2 y = x + float2(k == 1 ? e : 0.0, k == 2 ? e : 0.0);
    float s = 0.0;
    for (int i = 0; i < 6; i++)
    {
        float2 d = y - B[i].xy;
        d.y += 0.22 * sin(d.x * 0.9 + T * 0.7);
        float wake = exp(-pow(d.y / (0.8 + 0.16 * max(d.x, 0.0)), 2.0));
        float train = step(0.0, d.x) * exp(-d.x / 5.5) * cos(6.2832 * d.x / 3.1 - 0.5);
        float pillow = exp(-dot(d + float2(0.9, 0.0), d + float2(0.9, 0.0)) * 1.4);
        s += B[i].z * wake * (0.30 * train) + 0.17 * pillow * B[i].z;
        if (k == 0) { white = max(white, wake * (0.62 * smoothstep(0.25, 0.95, train) + 0.80 * step(-0.3, d.x) * exp(-max(d.x, 0.0) / 1.1))); }
    }
    float2 m = y - float2(u * T, 0.0);
    s += 0.17 * (W.F(m * float2(0.8, 1.2) + float2(0.0, 0.35 * T), 4) - 0.5) + 0.050 * W.N(W.Turn(y) * 2.6 - float2(4.2 * T, 0.9 * T));
    s += 0.016 * W.N(y * 8.0 - float2(13.0 * T, 1.1 * T)) + 0.005 * W.N(W.Turn(y) * 23.0 - float2(20.0 * T, 0.0));
    if (k == 0) { h.x = s; } else if (k == 1) { h.y = s; } else { h.z = s; }
}
if (Lift > 0.5) { return float4(0.0, 0.0, 100.0 * h.x, 0.0); }
float3 n = normalize(float3((h.x - h.y) / e, (h.x - h.z) / e, 1.0));
// foam: born where the waves break, drawn out downstream, gone after a few metres
float2 q = x - float2(u * T, 0.0);
q += 0.8 * (float2(W.F(q * 0.6 + 3.7, 3), W.F(q * 0.6 + 19.1, 3)) - 0.5);
// where it lies, a lace of bubbles, and the grain of it (looked at first in a picture made without the engine: work/m27/river_preview.cpp)
float lace = smoothstep(0.74, 0.96, 1.0 - abs(2.0 * W.F(float2(q.x * 1.5, q.y * 3.1), 4) - 1.0));
float cells = W.F(q * float2(5.0, 8.0), 3);
float fine = 0.35 + 1.43 * W.N(W.Turn(q) * 26.0) * W.N(q * 47.0 + 3.0);
float edge = saturate(1.0 - (x.y + 1.0) / 0.5) + saturate(1.0 - (9.6 - x.y) / 0.5);
float patches = smoothstep(0.50, 0.74, W.F(float2(q.x * 0.34, q.y * 0.95), 4) + 0.42 * white + 0.16 * edge);
float foam = patches * (0.22 * smoothstep(0.35, 0.62, cells) + 0.70 * lace) * fine;
foam = max(foam, smoothstep(0.30, 0.95, white * (0.15 + 1.35 * cells)) * (0.22 + 0.60 * fine + 0.25 * lace));
return float4(n * 0.5 + 0.5, saturate(foam));
"""


def river_material():
    name, path = "M_River27_Water", MATS + "/M_River27_Water"
    if eal.does_asset_exist(path) and "water" not in os.environ.get("TD_RIVER", ""):
        old = eal.load_asset(path)
        if old.get_editor_property("has_pixel_animation"):            # else it is an older one
            return old
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("tangent_space_normal", False)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("has_pixel_animation", True)                # it moves inside its own face: what the picture remembers of it must not be dragged into threads
    X = unreal

    def ex(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n
    still = ex(X.MaterialExpressionWorldPosition, -1400, 0, world_position_shader_offset=X.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    clock = ex(X.MaterialExpressionTime, -1400, 120)
    origin = ex(X.MaterialExpressionVectorParameter, -1400, 220, parameter_name="Origin", default_value=X.LinearColor(ZERO.x * 0.01, ZERO.y * 0.01, 0.0, 0.0))

    def custom(lift, out, y):
        n = ex(X.MaterialExpressionCustom, -1000, y, code=RIVER, output_type=X.CustomMaterialOutputType.CMOT_FLOAT4, description="TD river")
        flag = ex(X.MaterialExpressionConstant, -1200, y + 160, r=lift)
        ways = []
        for k in ("P", "T", "Origin", "Lift"):
            i = X.CustomInput()
            i.set_editor_property("input_name", k)
            ways.append(i)
        n.set_editor_property("inputs", ways)
        for k, src in (("P", still), ("T", clock), ("Origin", origin), ("Lift", flag)):
            if not mel.connect_material_expressions(src, "", n, k):
                raise RuntimeError("the river's material: " + k)
        rgb = ex(X.MaterialExpressionComponentMask, -760, y, r=True, g=True, b=True, a=False)
        mel.connect_material_expressions(n, "", rgb, "")
        return n, rgb
    face, rgb = custom(0.0, None, 0)
    _, up = custom(1.0, None, 420)
    foam = ex(X.MaterialExpressionComponentMask, -760, 100, r=False, g=False, b=False, a=True)
    mel.connect_material_expressions(face, "", foam, "")
    two = ex(X.MaterialExpressionMultiply, -600, -60, const_b=2.0)
    one = ex(X.MaterialExpressionSubtract, -460, -60, const_b=1.0)
    mel.connect_material_expressions(rgb, "", two, "A")
    mel.connect_material_expressions(two, "", one, "A")
    mel.connect_material_property(one, "", X.MaterialProperty.MP_NORMAL)

    def blend(a, b, y, prop):
        cls = X.MaterialExpressionConstant3Vector if isinstance(a, tuple) else X.MaterialExpressionConstant
        kw = (lambda c: dict(constant=X.LinearColor(c[0], c[1], c[2], 1.0))) if isinstance(a, tuple) else (lambda c: dict(r=c))
        p, q = ex(cls, -520, y, **kw(a)), ex(cls, -520, y + 80, **kw(b))
        n = ex(X.MaterialExpressionLinearInterpolate, -280, y)
        mel.connect_material_expressions(p, "", n, "A")
        mel.connect_material_expressions(q, "", n, "B")
        mel.connect_material_expressions(foam, "", n, "Alpha")
        mel.connect_material_property(n, "", prop)
    blend((0.0065, 0.0200, 0.0195), (0.40, 0.435, 0.43), 200, X.MaterialProperty.MP_BASE_COLOR)       # cold blue-green over pale stone, and air in it
    blend(0.06, 0.70, 400, X.MaterialProperty.MP_ROUGHNESS)
    blend(0.26, 0.22, 560, X.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(up, "", X.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def p1(x, y, z):
    return (PART1[0] + x, PART1[1] + y, PART1[2] + z)


def onto(a, p, yaw, out=0.010, turns=True):
    """Moves a thing that sits on the rock at p (metres), looking along yaw, to where the rock really is there, and lays it flat on it."""
    if a is None:
        return a
    n = unreal.MathLibrary.get_forward_vector(R(roll=0.0, pitch=0.0, yaw=yaw))
    c = V(*at(*p))
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(w, c + n * 80.0, c - n * 80.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [a], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit is not None else None
    if not t or not t[0]:
        log("no rock behind %s" % a.get_actor_label())
        return a
    m = t[7] if n.dot(t[7]) > 0.5 else n
    b = V(t[5].x, t[5].y, t[5].z) + n * (100.0 * out)
    a.set_actor_location(b, False, False)
    if turns:
        a.set_actor_rotation(R(roll=0.0, pitch=math.degrees(math.asin(max(-0.6, min(0.6, m.z)))), yaw=math.degrees(math.atan2(m.y, m.x))), False)
    MOVED.append((b - c).dot(n))
    return a


MOVED = []


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and (str(a.get_folder_path()).startswith("River/") or str(a.get_folder_path()).startswith("Flood/")):
            eas.destroy_actor(a)
    E.put(unreal.PlayerStart, "Start_27", at(*p1(11.2, 0.4, 0.15)), (0.0, 0.0, 0.0), PLAY)
    priya = S.person("Priya", "Priya", at(*p1(10.0, 0.0, -0.95)), 0.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("River/People")

    # part 1: the heading as 2.6 left it, the gap, the passage
    if eal.does_asset_exist(P26 + "Heading_Open"):
        C.piece(P26 + "Heading_Open", "Heading_Open", at(*p1(0.0, 0.0, 0.0)), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, collide=True)
    else:
        MISSING.add("Heading_Open")
    shut = C.piece(CUBE, "Heading_Back", at(*p1(6.4, 0.4, 1.0)), R(roll=0.0, pitch=0.0, yaw=0.0), PLAY, scale=(0.3, 3.0, 4.0), collide=True)         # the pump house is another level
    shut.set_actor_hidden_in_game(True)
    shut.set_is_temporarily_hidden_in_editor(True)
    tube = []
    for i in range(8):
        x0, x1 = 17.0 + 3.6 * i, 17.0 + 3.6 * (i + 1)
        z = -1.5 - 7.6 * (0.5 * (x0 + x1) - 17.0) / 24.0
        y = 0.75 + 1.75 * min(1.0, i / 6.0)
        tube += [((3.9, 4.0, 0.3), (0.5 * (x0 + x1), y, z - 0.15), CLAY), ((3.9, 0.3, 3.2), (0.5 * (x0 + x1), y - 2.0, z + 1.5), ROCK), ((3.9, 0.3, 3.2), (0.5 * (x0 + x1), y + 2.0, z + 1.5), ROCK), ((3.9, 4.0, 0.3), (0.5 * (x0 + x1), y, z + 3.1), ROCK)]
    put("Gap", "Gap", p1(0.0, 0.0, 0.0), stand_in=(((3.6, 1.0, 0.3), (15.3, 0.45, -1.5), CLAY), ((3.6, 0.3, 2.2), (15.3, -0.15, -0.3), ROCK), ((3.6, 0.3, 2.2), (15.3, 1.05, -0.3), ROCK), ((3.6, 1.5, 0.3), (15.3, 0.45, 0.75), ROCK)))
    put("ShellPassage", "ShellPassage", p1(0.0, 0.0, 0.0), stand_in=tube)

    # part 2: the last passage, the shaft, the gallery, the camp
    put("PitchHead", "PitchHead", (0.0, 0.0, 0.0), stand_in=(((15.0, 2.2, 0.3), (-9.0, 0.0, 52.85), CLAY), ((16.5, 0.3, 3.4), (-8.2, 1.25, 54.5), ROCK), ((16.5, 0.3, 3.4), (-8.2, -1.25, 54.5), ROCK), ((0.3, 2.6, 3.4), (-16.6, 0.0, 54.5), ROCK),
        ((18.5, 2.8, 0.3), (-7.2, 0.0, 56.3), ROCK), ((0.4, 2.8, 15.0), (2.0, 0.0, 48.6), ROCK), ((0.4, 2.8, 11.8), (-1.75, 0.0, 46.8), ROCK), ((3.6, 0.4, 15.0), (0.2, 1.4, 48.6), ROCK), ((3.6, 0.4, 15.0), (0.2, -1.4, 48.6), ROCK)))
    far = [((80.0, 0.6, 42.0), (6.0, 13.9, 21.0 + 9.0), ROCK), ((36.4, 0.6, 9.0), (-15.8, 13.6, 4.5), ROCK), ((34.0, 0.6, 9.0), (32.0, 13.6, 4.5), ROCK)]
    put("Gallery", "Gallery", (0.0, 0.0, 0.0), stand_in=(((80.0, 0.6, 42.0), (6.0, -7.4, 21.0), ROCK), ((10.5, 5.5, 3.9), (-6.75, -3.75, -1.05), CLAY), ((5.0, 5.4, 10.0), (-0.5, -3.7, 18.0), ROCK), ((0.7, 0.9, 3.0), (-2.75, -2.2, 14.2), ROCK),
        ((0.8, 0.8, 3.0), (-5.0, -2.0, 2.3), ROCK)))
    put("Gallery_Far", "Gallery_Far", (0.0, 0.0, 0.0), stand_in=[((13.0, 3.5, 4.4), (-2.5, 11.35, -0.8), CLAY)] + far)
    put("Gallery_Bed", "Gallery_Bed", (0.0, 0.0, 0.0), stand_in=(((80.0, 24.0, 0.6), (6.0, 3.0, -3.3), WET),))
    put("Gallery_Roof", "Gallery_Roof", (0.0, 0.0, 0.0), stand_in=(((80.0, 22.0, 0.6), (6.0, 3.0, 44.0), ROCK),))
    put("Camp3", "Camp3", (0.0, 0.0, 0.0), stand_in=(((10.0, 7.0, 0.4), (10.5, 17.0, 5.8), YELLOW), ((3.0, 2.6, 0.4), (2.6, 12.9, 1.2), CLAY), *[((0.9, 2.2, 0.5), (3.6 + 0.3 * i, 13.3 + 0.24 * i, 1.57 + 0.42 * i), CLAY) for i in range(11)], ((10.0, 0.4, 3.4), (10.5, 20.5, 7.6), ROCK),
        ((0.4, 7.0, 3.4), (15.6, 17.0, 7.6), ROCK), ((6.6, 0.4, 3.4), (9.6, 13.9, 7.6), ROCK), ((10.5, 7.4, 0.4), (10.5, 17.0, 9.3), ROCK)))
    spike = put("Spike", "Spike", (-5.0, 10.6, 1.4), loose=True, stand_in=(((0.35, 0.4, 1.75), (0.0, 0.0, 0.87), ROCK),))
    stump = put("Stump", "Stump", (-5.0, 10.6, 1.4), loose=True, stand_in=(((0.45, 0.5, 1.28), (0.0, 0.0, 0.64), ROCK),))
    for i, (x, y, s) in enumerate(((-19.0, 5.0, 0.8), (-9.0, 3.2, 1.0), (-2.5, 6.4, 0.9), (4.5, 2.8, 1.1), (11.0, 5.6, 0.9), (19.5, 3.4, 1.0))):
        put("Boulder_%s" % "ABC"[i % 3], "Boulder_%d" % i, (x, y, -0.55), yaw=73.0 * i, scale=s, stand_in=(((1.5, 1.2, 1.1), (0.0, 0.0, 0.0), WET),))

    # what people have left, and what they bring
    numbers = []
    for n, p, yaw, first in WAY + wall():
        q = p1(*p) if first else p
        a = put("Tag", "Tag_%02d" % n, q, yaw=yaw, collide=False, loose=True, stand_in=(((0.004, 0.024, 0.024), (0.0, 0.0, 0.0), TIN),))
        a.static_mesh_component.set_cast_shadow(False)
        a.static_mesh_component.set_default_custom_primitive_data_float(0, float(n))
        a.static_mesh_component.set_default_custom_primitive_data_float(1, 0.0)
        numbers.append(onto(a, q, yaw))
    head = C.piece(CUBE, "Anchor_Pitch", at(-0.35, 0.0, 55.15), R(roll=0.0, pitch=0.0, yaw=0.0), PLAY, scale=(0.05, 0.05, 0.05), collide=False)
    # It is only a place. The rope hangs from two bolts, one in each wall over the edge, with a loop to each of them (ATDMissionRiver draws the rope).
    head.set_actor_hidden_in_game(True)
    eyes = []
    for k, y, yaw in (("Left", -0.95, 90.0), ("Right", 0.93, -90.0)):
        p = (-0.10, y, 55.78)
        b = onto(put("Bolt", "Bolt_Pitch" + k, p, yaw=yaw, collide=False, stand_in=(((0.06, 0.04, 0.08), (0.0, 0.0, 0.0), IRON),)), p, yaw, 0.0)
        eye = unreal.MathLibrary.transform_location(b.get_actor_transform(), V(2.2, 1.7, -2.0))
        back = unreal.MathLibrary.normal(head.get_actor_location() - eye)
        to = eye + back * 9.0
        if eal.does_asset_exist(P28 + "Krab"):
            C.piece(P28 + "Krab", "Krab_Pitch" + k, (to.x, to.y, to.z), unreal.MathLibrary.make_rot_from_zx(back, b.get_actor_forward_vector()), THINGS, collide=False)
        eyes.append(to)
    rib = onto(put("Bolt", "Bolt_Rib", (-2.6, -1.72, 14.6), yaw=60.0, collide=False, stand_in=(((0.06, 0.04, 0.08), (0.0, 0.0, 0.0), IRON),)), (-2.6, -1.72, 14.6), 60.0, 0.007)     # the rock one sees stands a little before the one he touches: its plate lay in it
    anchor = E.ANCHOR_TAG if hasattr(E, "ANCHOR_TAG") else "TD_Anchor"
    head.tags = list(head.tags) + [anchor]
    rib.tags = list(rib.tags) + [anchor, "deviation"]
    loose = onto(put("Bolt", "Bolt_Loose", (-6.2, 12.88, 3.0), yaw=-90.0, collide=False, loose=True, stand_in=(((0.06, 0.04, 0.08), (0.0, 0.0, 0.0), IRON),)), (-6.2, 12.88, 3.0), -90.0, 0.0)
    onto(put("Bolt", "Bolt_Good", (-4.1, 12.88, 3.1), yaw=-90.0, collide=False, stand_in=(((0.06, 0.04, 0.08), (0.0, 0.0, 0.0), IRON),)), (-4.1, 12.88, 3.1), -90.0, 0.0)
    put("Twigs", "Twigs", (-8.0, -6.45, 3.5), yaw=90.0, collide=False, stand_in=(((0.8, 0.3, 0.3), (0.0, 0.0, 0.0), WOOD),))
    staff = put("Staff", "Staff", (-9.0, -1.12, -0.62), loose=True, collide=False, stand_in=(((0.04, 0.02, 2.0), (0.0, 0.0, 1.0), YELLOW),))
    bags = [C.piece(P26 + "BagCamp" if eal.does_asset_exist(P26 + "BagCamp") else CUBE, "Bag_1", at(-3.6, -2.8, 0.92), R(roll=0.0, pitch=0.0, yaw=40.0), THINGS, collide=False, loose=True, scale=1.0 if eal.does_asset_exist(P26 + "BagCamp") else (0.28, 0.28, 0.6)),
            C.piece(P26 + "BagRope" if eal.does_asset_exist(P26 + "BagRope") else CUBE, "Bag_2", at(-6.6, -3.4, 0.92), R(roll=0.0, pitch=0.0, yaw=-70.0), THINGS, collide=False, loose=True, scale=1.0 if eal.does_asset_exist(P26 + "BagRope") else (0.28, 0.28, 0.6))]
    camp = [put("GroundSheet", "GroundSheet", (9.4, 17.4, 6.0), loose=True, collide=False, stand_in=(((2.2, 1.6, 0.02), (0.0, 0.0, 0.01), F.FOIL),)),
            put("Stove", "Stove", (11.4, 16.2, 6.0), loose=True, collide=False, stand_in=(((0.14, 0.14, 0.18), (0.0, 0.0, 0.09), TIN),)),
            put("WashingLine", "WashingLine", (8.0, 19.2, 7.7), loose=True, collide=False, stand_in=(((3.0, 0.02, 0.4), (0.0, 0.0, -0.2), RED),)),
            put("Lantern", "Lantern", (13.1, 14.3, 7.7), loose=True, collide=False, stand_in=(((0.12, 0.12, 0.2), (0.0, 0.0, -0.1), YELLOW),))]

    knot = put("Loop", "Loop", (-4.2, -1.9, 1.6), loose=True, collide=False, stand_in=(((0.12, 0.12, 0.2), (0.0, 0.0, -0.2), RED),))
    wheel = put("Pulley", "Pulley", (-5.0, -1.4, 3.2), loose=True, collide=False, stand_in=(((0.10, 0.03, 0.10), (0.0, 0.0, 0.0), IRON),))

    # the water
    face = put("Water", "Water", (0.0, 0.0, 0.0), collide=False, loose=True, stand_in=(((80.0, 10.9, 0.01), (6.0, 4.3, -0.005), (30, 52, 50)),))
    face.static_mesh_component.set_cast_shadow(False)
    face.static_mesh_component.set_material(0, river_material())
    os.environ["TD_RIVER"] = os.environ.get("TD_RIVER", "").replace("water", "")
    wade = E.put(unreal.TDWadeZone, "Wade", at(6.0, 4.3, 0.0), (0.0, 0.0, 0.0), "River/Water")
    E.props(wade, trigger_half_extent=V(4000.0, 540.0, 300.0), surface_z=ZERO.z, max_depth=300.0)

    # the play
    sp = dict(
        twigs_spot=spot("Twigs", "what the water has left up there", "Look at", (-7.6, -6.2, 3.3), 0.8, (70.0, 30.0, 60.0)),
        staff_spot=spot("Staff", "the staff into the crack", "Put", (-8.9, -1.35, 1.0), 1.0, (30.0, 24.0, 30.0)),
        throw_spot=spot("Throw", "the loop: the longer you hold, the farther", "Throw", (-3.9, -1.5, 2.4), 1.3, (9.0, 9.0, 9.0)),
        haul_spot=spot("Haul", "the line in", "Haul", (-4.55, -2.0, 1.95), 1.0, (16.0, 16.0, 16.0)),
        let_spot=spot("Let", "some of it out", "Let", (-5.45, -2.45, 1.95), 1.0, (14.0, 14.0, 14.0)),
        bag_spot=spot("Bag", "a bag out to the middle", "Send", (-3.6, -2.8, 1.25), 0.8, (24.0, 24.0, 36.0)),
        on_spot=spot("On", "onto the line", "Clip", (-5.0, -1.45, 3.0), 1.2, (18.0, 18.0, 20.0)),
        turn_spot=spot("Bolt_Turns", "the bolt on the left", "Try", (-6.2, 12.8, 3.0), 1.2, (14.0, 10.0, 14.0)),
        bolt_spot=spot("Bolt_Holds", "the other bolt", "Try", (-4.1, 12.8, 3.1), 1.2, (14.0, 10.0, 14.0)),
        thread_spot=spot("Thread", "the hole through the rock", "Try", (-2.6, 12.6, 2.7), 1.4, (18.0, 12.0, 18.0)),
        move_spot=spot("Move", "the line to the bolt and the hole", "Tie", (-3.35, 12.7, 2.3), 1.8, (26.0, 12.0, 14.0)),
        camp_spots=[spot("Camp_Sheet", "the ground sheet", "Lay out", (9.4, 17.4, 6.15), 1.2, (60.0, 50.0, 14.0)), spot("Camp_Stove", "the stove", "Light", (11.4, 16.2, 6.2), 1.4, (20.0, 20.0, 20.0)),
                    spot("Camp_Line", "a washing line", "Put up", (8.0, 19.2, 7.6), 1.4, (90.0, 12.0, 20.0)), spot("Camp_Lantern", "the lantern", "Hang up", (13.1, 14.3, 7.7), 1.0, (18.0, 18.0, 20.0))],
        read_spot=spot("Read", "the staff on the other bank", "Read", (13.8, 13.7, 7.4), 1.0, (70.0, 14.0, 40.0)))
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    rope = "/Game/TheDrop/Materials/M_TD_Rope"
    m = E.put(unreal.TDMissionRiver, "Mission_27", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, priya=priya, her_stand=E.asset(kit + "Idle"), her_sit=E.asset(kit + "Sit"), part1=V(*PART1), numbers=numbers, tags_on_the_way=len(WAY), rib_bolt=rib, pitch_head=head, pitch_eyes=eyes, staff=staff, spike=spike, stump=stump, bags=bags, loose_bolt=loose, knot=knot, wheel=wheel,
            camp_things=camp, rope_paint=eal.load_asset(rope) if eal.does_asset_exist(rope) else S.paint("M_Flood_Rope", (150, 140, 120), 0.85), **sp)
    log("%d things laid on the rock, moved %.2f to %.2f m" % (len(MOVED), min(MOVED or [0.0]) / 100.0, max(MOVED or [0.0]) / 100.0))
    log("mission placed: Priya %s, %d tags; stand-ins for: %s" % (priya is not None, len(numbers), ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_RIVER", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_RIVER_NO_RUN") != "1":
    main()
