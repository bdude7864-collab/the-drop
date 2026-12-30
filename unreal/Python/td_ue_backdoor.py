"""THE DROP - mission 3.1 "The Back Door": L_M3_BackDoor, the crypt of St. Brendan's and the shaft under it. Its models are the ones of Crypt31 and Shaft31.

  q.ue("unreal/Python/td_ue_backdoor.py", tag="[TD backdoor]", who="lead", level=True, env={"TD_BACKDOOR": "level"}, timeout=1200)

TD_BACKDOOR: level (the default) saves the river's level under the new name, takes everything out but what every night level needs, and places the mission; stand: only the mission's own things.
Places are metres in the mission's frame: the middle of the shaft's mouth on the crypt floor, x to the altar, y to the south, z up (unreal/Setup/SPEC_M31_TheBackDoor.md).
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_RIVER_NO_RUN"] = "1"
import td_ue_river as W  # noqa: E402

F, L, S, C, E, V, R = W.F, W.L, W.S, W.C, W.E, W.V, W.R
eal, eas, les, mel, tools = W.eal, W.eas, W.les, W.mel, W.tools
TAG = "[TD backdoor]"
LEVEL = "/Game/TheDrop/Maps/L_M3_BackDoor"
F.FROM = "/Game/TheDrop/Maps/L_M2_River"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M31"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
F.PLAY = S.PLAY = L.PLAY = PLAY = "Door/Play"
F.THINGS = S.THINGS = L.THINGS = THINGS = "Door/Things"
S.LIGHTS = L.LIGHTS = "Door/Lights"
P27 = "/Game/TheDrop/Props/River27/SM_River27_"
CRYPT, SHAFT = "/Game/TheDrop/Props/Crypt31/SM_Crypt31_", "/Game/TheDrop/Props/Shaft31/SM_Shaft31_"
MATS = "/Game/TheDrop/Props/Shaft31/Materials"
ZERO, CUBE, MISSING, at, put, spot, log = F.ZERO, F.CUBE, F.MISSING, F.at, F.put, F.spot, F.log
STONE, WHITE, FLAG, BRICK, ROCK, OAK, IRON, RAG = (126, 118, 104), (160, 154, 140), (92, 88, 82), (74, 44, 36), (70, 64, 56), (44, 32, 24), (70, 46, 34), (92, 40, 36)
LEAN = 0.012                          # so far the shaft goes to the east for every metre down
LOOSE = ((-20.0, "A"), (-32.0, "B"), (-38.0, "C"), (-50.0, "D"), (-56.0, "A"))
STUBS = ((-26.0, "E"), (-44.0, "F"))
FAST = ((-80.0, "B"), (-86.0, "C"), (-92.0, "D"), (-98.0, "A"), (-104.0, "B"), (-110.0, "C"))
# hollow, good, shaken under the lining; good and shaken in the refuge: where, and which way out of the rock
PLACES = (((1.32, -0.55, -16.2), 180.0), ((1.34, 0.15, -16.9), 180.0), ((1.32, 0.72, -16.5), 180.0), ((2.55, -0.45, -71.75), 90.0), ((2.96, 0.10, -71.7), 180.0))
POINT, LIP = (-1.35, -0.45, 0.0), (-0.74, -0.25, 0.14)
FIRE = "/Game/TheDrop/Characters/Fire/Ruiz/"
OWN = "/Game/TheDrop/Characters/Ruiz/Kit/"
# she is suspended: her own clothes, as soon as there are any
E.OUTFIT["Ruiz"] = dict(kit=OWN + "SKM_Ruiz_Kit", idle=OWN + "AS_TD_Ruiz_Idle") if eal.does_asset_exist(OWN + "SKM_Ruiz_Kit") else dict(kit=FIRE + "SKM_Fire_Ruiz", idle=FIRE + "AS_TD_Officer_Idle")


def piece(of, name, label, p, **kw):
    F.P26 = of
    return put(name, label, p, **kw)


def furniture(name, p, **kw):
    """Built at its place; a stand-in is put there."""
    return piece(CRYPT, name, name, (0.0, 0.0, 0.0) if eal.does_asset_exist(CRYPT + name) else p, **kw)


# ------------------------------------------------------------------ dust
DUST = r"""
struct TDDust31
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
};
TDDust31 T;
float2 p = float2((UV.x - 0.5) * 18.0, (UV.y - 0.114) * 44.0);      // cm from the hole, y down
float n = T.N(p * float2(1.3, 0.24) + 3.0), m = T.N(p * 0.9 + 17.0), k = T.N(p * float2(3.4, 1.9) + 41.0);
float len = 2.0 + 31.0 * A, wide = 1.1 + 2.0 * A + 0.075 * max(p.y, 0.0) + 3.0 * (n - 0.5) * A;
float x = p.x + 2.4 * (T.N(float2(p.y * 0.13, 2.0)) - 0.5) * saturate(p.y / 9.0);
// it runs down in a fan, thick under the hole, and further down only where the rock holds it
float run = smoothstep(wide, wide * 0.15, abs(x)) * smoothstep(-0.8, 0.6, p.y) * smoothstep(len, len * 0.2, p.y + 9.0 * (m - 0.5));
run *= lerp(1.0, smoothstep(0.30, 0.66, k), saturate(p.y / 12.0));
float round = smoothstep(1.0 + 2.6 * A, 0.7, length(p) + 1.6 * (m - 0.5));
float crumb = lerp(1.0, smoothstep(0.40, 0.56, T.N(p * 4.1)), G);
float hole = smoothstep(0.66, 0.50, length(p)) * step(0.02, A);
float o = saturate(max(max(run, round) * saturate(2.4 * A) * crumb * (0.60 + 0.5 * k), hole));
return float4(lerp(C.rgb * (0.80 + 0.34 * T.N(p * 3.1 + 5.0)), float3(0.012, 0.010, 0.009), hole), o);
"""


def material(name, kind, build):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    if eal.get_metadata_tag(m, "TD_Made") == str(hash(kind) & 0xffffff):
        return m
    mel.delete_all_material_expressions(m)
    build(m)
    mel.recompile_material(m)
    eal.set_metadata_tag(m, "TD_Made", str(hash(kind) & 0xffffff))
    eal.save_loaded_asset(m, False)
    return m


def param(m, cls, name, value, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    return e


def dust():
    def build(m):
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        pins = []
        for k in ("UV", "C", "A", "G"):
            i = unreal.CustomInput()
            i.set_editor_property("input_name", k)
            pins.append(i)
        c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
        c.set_editor_property("code", DUST)
        c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
        c.set_editor_property("inputs", pins)
        uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -800, -200)
        for e, out, pin in ((uv, "", "UV"), (param(m, unreal.MaterialExpressionVectorParameter, "Colour", unreal.LinearColor(0.8, 0.75, 0.6, 1.0), -800, -80), "RGBA", "C"),
                            (param(m, unreal.MaterialExpressionScalarParameter, "Amount", 0.0, -800, 80), "", "A"), (param(m, unreal.MaterialExpressionScalarParameter, "Grain", 0.0, -800, 200), "", "G")):
            if not mel.connect_material_expressions(e, out, c, pin):
                unreal.log_warning("%s dust: %s is not connected" % (TAG, pin))
        rgb = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, -60)
        a = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 60)
        for e, on in ((rgb, "rgb"), (a, "a")):
            for k in "rgba":
                e.set_editor_property(k, k in on)
            mel.connect_material_expressions(c, "", e, "")
        rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -150, 180)
        rough.set_editor_property("r", 0.96)
        mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(a, "", unreal.MaterialProperty.MP_OPACITY)
        mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    return material("M_Shaft31_Dust", DUST + "2", build)


def grain():
    def build(m):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        c = mel.create_material_expression(m, unreal.MaterialExpressionPerInstanceCustomData3Vector, -400, 0)
        r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 160)
        r.set_editor_property("r", 0.95)
        mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    return material("M_Shaft31_Grain", "grain1", build)


# ------------------------------------------------------------------ stand-ins for what is not there yet
def walls(top, foot, half_x, half_y, colour, step=4.0, but=None):
    """Four walls round the leaning axis; but: leaves out the east wall between these two depths."""
    out, z = [], top
    while z > foot + 0.01:
        h = min(step, z - foot)
        m, x = z - 0.5 * h, LEAN * -(z - 0.5 * h)
        if not (but and m < but[0] and m > but[1]):
            out.append(((0.5, 2.0 * half_y + 1.0, h), (x + half_x + 0.25, 0.0, m), colour))
        out += [((0.5, 2.0 * half_y + 1.0, h), (x - half_x - 0.25, 0.0, m), colour), ((2.0 * half_x, 0.5, h), (x, half_y + 0.25, m), colour), ((2.0 * half_x, 0.5, h), (x, -half_y - 0.25, m), colour)]
        z -= h
    return out


def crypt():
    floor = [((8.25, 10.4, 0.5), (-4.875, 0.0, -0.25), FLAG), ((4.65, 10.4, 0.5), (3.075, 0.0, -0.25), FLAG), ((1.5, 4.45, 0.5), (0.0, -2.975, -0.25), FLAG), ((1.5, 4.45, 0.5), (0.0, 2.975, -0.25), FLAG)]
    piece(CRYPT, "Shell", "Shell", (0.0, 0.0, 0.0), stand_in=floor + [((0.4, 7.9, 3.4), (-9.2, -1.4, 1.7), STONE), ((0.4, 1.1, 3.4), (-9.2, 4.65, 1.7), STONE), ((0.4, 1.4, 1.2), (-9.2, 3.4, 2.8), STONE), ((0.4, 10.4, 3.4), (5.6, 0.0, 1.7), STONE),
        ((15.0, 0.4, 3.4), (-1.8, 5.4, 1.7), STONE), ((15.0, 0.4, 3.4), (-1.8, -5.4, 1.7), STONE), ((15.0, 11.0, 0.4), (-1.8, 0.0, 3.25), WHITE)])
    for n in ("Vault", "Floor"):
        if eal.does_asset_exist(CRYPT + n):
            piece(CRYPT, n, n, (0.0, 0.0, 0.0))
    piece(CRYPT, "Pillars", "Pillars", (0.0, 0.0, 0.0), stand_in=[((0.60, 0.60, 3.1), (x, y, 1.5), STONE) for x in (-5.4, -1.8, 1.8) for y in (-1.8, 1.8) if (x, y) != (-5.4, -1.8)])
    piece(CRYPT, "Pillar_Cracked", "Pillar_Cracked", (0.0, 0.0, 0.0), stand_in=(((0.60, 0.60, 3.1), (-5.4, -1.8, 1.5), (118, 106, 92)),))
    piece(CRYPT, "Ring", "Ring", (0.0, 0.0, 0.0), stand_in=(((0.30, 2.0, 0.12), (-0.90, 0.0, 0.06), STONE), ((0.30, 2.0, 0.12), (0.90, 0.0, 0.06), STONE), ((1.5, 0.30, 0.12), (0.0, -0.90, 0.06), STONE), ((1.5, 0.30, 0.12), (0.0, 0.90, 0.06), STONE)))
    plates = [piece(CRYPT, "Plate_" + k, "Plate_" + k, (0.80, 0.0, 0.10), loose=True, stand_in=(((1.58, 0.78, 0.03), (-0.79, y, 0.015), IRON), ((0.12, 0.12, 0.03), (-1.25, y, 0.045), IRON))) for k, y in (("A", -0.40), ("B", 0.40))]
    piece(CRYPT, "Windlass", "Windlass", (0.0, 0.0, 0.0), stand_in=(((0.22, 0.22, 2.05), (0.0, -1.25, 1.02), OAK), ((0.22, 0.22, 2.05), (0.0, 1.25, 1.02), OAK), ((0.24, 2.9, 0.24), (0.0, 0.0, 1.95), OAK)))
    piece(CRYPT, "WallRing", "WallRing", (-8.95, -0.4, 1.15), loose=True, stand_in=(((0.03, 0.16, 0.16), (0.03, 0.0, -0.05), IRON),))
    piece(CRYPT, "Tomb", "Tomb", (0.0, 0.0, 0.0), stand_in=(((2.1, 0.95, 0.80), (-6.5, -3.95, 0.40), WHITE), ((1.7, 0.45, 0.22), (-6.5, -3.95, 0.90), WHITE)))
    sling = piece(CRYPT, "TombSling", "TombSling", (0.0, 0.0, 0.0), loose=True, collide=False, stand_in=(((0.02, 1.0, 0.04), (-5.43, -3.95, 0.62), (180, 170, 150)), ((2.12, 0.02, 0.04), (-6.5, -3.46, 0.62), (180, 170, 150)), ((2.12, 0.02, 0.04), (-6.5, -4.44, 0.62), (180, 170, 150))))
    carpet = piece(CRYPT, "Carpet", "Carpet", LIP, yaw=18.0, loose=True, collide=False, stand_in=(((0.80, 0.55, 0.02), (-0.36, 0.0, 0.0), RAG), ((0.02, 0.55, 0.50), (0.05, 0.0, -0.25), RAG)))
    paper = piece(CRYPT, "Paper", "Paper", (0.02, -0.735, 0.125), loose=True, collide=False, stand_in=(((0.003, 0.02, 0.14), (0.0, 0.0, 0.07), (226, 224, 216)),))
    bar = piece(CRYPT, "Crowbar", "Crowbar", (-0.85, 1.35, 0.02), yaw=24.0, loose=True, collide=False, stand_in=(((0.75, 0.025, 0.025), (0.0, 0.0, 0.0), IRON),))
    furniture("Table", (3.3, -3.9, 0.0), stand_in=(((1.5, 0.7, 0.04), (0.0, 0.0, 0.74), OAK), ((0.05, 0.6, 0.72), (-0.65, 0.0, 0.36), OAK), ((0.05, 0.6, 0.72), (0.65, 0.0, 0.36), OAK)))
    furniture("Battery", (2.3, -4.3, 0.0), stand_in=(((0.26, 0.18, 0.2), (0.0, 0.0, 0.1), (30, 30, 32)),))
    lantern = furniture("Lamp", (3.75, -3.95, 0.76), loose=True, collide=False, stand_in=(((0.12, 0.12, 0.24), (0.0, 0.0, 0.12), (190, 180, 150)),))
    lantern.static_mesh_component.set_cast_shadow(False)
    lantern.static_mesh_component.set_default_custom_primitive_data_float(0, 2500.0)      # the glass, cd/m2
    S.lamp("Moss_Lamp", at(3.75, -3.95, 1.04), 900.0, 3000.0, 1500.0, to=lantern, size=5.0)
    furniture("Chairs", (0.0, 0.0, 0.0), stand_in=(((0.5, 0.5, 1.5), (-3.6, 4.5, 0.75), OAK), ((0.5, 0.5, 1.2), (-4.4, 4.5, 0.6), OAK), ((0.5, 0.5, 1.6), (-3.6, -4.5, 0.8), OAK)))
    for n, p, size in (("HymnBoard", (0.4, 4.9, 0.0), (0.5, 0.06, 0.9)), ("Saint", (4.7, 4.3, 0.0), (0.5, 0.5, 1.7)), ("CarpetRoll", (-2.7, 4.6, 0.0), (0.3, 1.0, 0.3)), ("Mower", (3.6, 2.9, 0.0), (0.9, 0.5, 0.9))):
        furniture(n, p, stand_in=((size, (0.0, 0.0, 0.5 * size[2]), STONE if n == "Saint" else OAK),))
    furniture("Candles", (2.7, 1.5, 0.0), collide=False, stand_in=(((0.3, 0.3, 1.1), (0.0, 0.0, 0.55), IRON),))
    S.lamp("Candle_Light", at(2.7, 1.5, 1.28), 110.0, 1900.0, 700.0, size=5.0)
    # a town that has its lights on again somewhere: two slits, and hardly anything through them
    for i, x in enumerate((-3.6, 0.0)):
        S.lamp("Slit_%d" % i, at(x, 5.0, 2.45), 70.0, 6800.0, 600.0, cls=unreal.SpotLight, rot=(0.0, -42.0, -90.0), outer=44.0, size=12.0)
    return plates, sling, carpet, paper, bar


def shaft():
    zero = (0.0, 0.0, 0.0)
    piece(SHAFT, "Lining", "Lining", zero, stand_in=walls(-0.5, -14.0, 1.15, 1.15, BRICK))
    piece(SHAFT, "Upper", "Upper", zero, stand_in=walls(-14.0, -62.0, 1.30, 1.10, ROCK))
    x = LEAN * 72.0 + 1.30
    piece(SHAFT, "Refuge", "Refuge", zero, stand_in=walls(-62.0, -70.0, 1.30, 1.10, ROCK) + walls(-74.0, -82.0, 1.30, 1.10, ROCK) + walls(-70.0, -74.0, 1.30, 1.10, ROCK, but=(-70.0, -74.0)) +
          [((0.5, 3.2, 1.1), (x + 0.25, 0.0, -70.55), ROCK), ((0.5, 3.2, 1.0), (x + 0.25, 0.0, -73.5), ROCK), ((0.5, 1.15, 1.9), (x + 0.25, -1.025, -72.05), ROCK), ((0.5, 1.15, 1.9), (x + 0.25, 1.025, -72.05), ROCK),
           ((1.2, 0.3, 2.1), (x + 0.6, -0.60, -72.05), ROCK), ((1.2, 0.3, 2.1), (x + 0.6, 0.60, -72.05), ROCK), ((0.3, 1.4, 2.1), (x + 0.95, 0.0, -72.05), ROCK), ((1.2, 1.4, 0.3), (x + 0.6, 0.0, -73.15), ROCK), ((1.2, 1.4, 0.3), (x + 0.6, 0.0, -70.95), ROCK)])
    piece(SHAFT, "Lower", "Lower", zero, stand_in=walls(-82.0, -115.4, 1.30, 1.10, ROCK))
    piece(SHAFT, "Landing", "Landing", zero, stand_in=(((9.0, 4.6, 0.5), (4.2, 0.0, -118.25), FLAG), ((0.5, 4.6, 2.8), (-0.2, 0.0, -116.7), ROCK), ((9.0, 0.5, 2.8), (4.2, 2.25, -116.7), ROCK), ((9.0, 0.5, 2.8), (4.2, -2.25, -116.7), ROCK),
        ((6.0, 4.6, 0.4), (5.8, 0.0, -115.2), ROCK), ((0.5, 4.6, 2.8), (8.9, 0.0, -116.7), (6, 6, 6)), ((0.08, 0.06, 0.08), (2.0, 0.3, -117.96), IRON)))
    board = piece(SHAFT, "Board", "Board", (3.4, 1.80, -116.45), yaw=-90.0, collide=False, loose=True, stand_in=(((0.03, 1.0, 0.6), (0.0, 0.0, 0.0), OAK),))
    piece(SHAFT, "Ladder", "Ladder", zero, collide=False, stand_in=[((0.05, 0.05, 6.0), (LEAN * (17.0 + 6.0 * i) - 1.22, 0.55 + 0.4 * k, -(17.0 + 6.0 * i)), OAK) for i in range(4) for k in (0, 1)])

    def beam(z, k, label, loose):
        q = (LEAN * -z - 0.10, 0.0, z)
        block = ((0.20, 2.6, 0.16), (0.0, 0.0, 0.0), OAK) if label != "Stub" else ((0.20, 0.7, 0.16), (0.0, -0.95, 0.0), OAK)
        return piece(SHAFT, "Bunton_" + k, "%s_%d" % (label, -z), q, yaw=180.0 if label == "Loose" and z < -52.0 else 0.0, loose=loose, collide=False, stand_in=(block,))
    beams = [beam(z, k, "Loose", True) for z, k in LOOSE]
    for z, k in STUBS:
        beam(z, k, "Stub", False)
    for z, k in FAST:
        beam(z, k, "Fast", False)
    return beams, board


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_31", at(-8.1, 3.4, 1.0), (0.0, 0.0, -22.0), PLAY)
    plates, sling, carpet, paper, bar = crypt()
    beams, board = shaft()
    people = []
    for label, who, p, yaw, name in (("Priya", "Priya", (0.95, -1.45, 0.0), 122.0, "Dr Priya Shah"), ("Ruiz", "Ruiz", (-0.55, 2.0, 0.0), -75.0, "Ruiz"), ("Moss", "Moss", (3.0, -3.05, 0.0), 136.0, "Moss")):
        a = S.person(label, who, at(*p), yaw, name)
        if a is not None:
            a.set_folder_path("Door/People")
        people.append(a)

    # the places in the rock, each where the rock really is
    bolts, taps, works = [], [], []
    names = ("Hollow", "Good", "Shaken", "In_Good", "In_Shaken")
    for n, (p, yaw) in zip(names, PLACES):
        b = W.onto(piece(CRYPT, "Bolt", "Bolt_" + n, p, yaw=yaw, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.07), (0.02, 0.0, -0.01), IRON),)) if eal.does_asset_exist(CRYPT + "Bolt") else
                   piece(P27, "Bolt", "Bolt_" + n, p, yaw=yaw, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.07), (0.02, 0.0, -0.01), IRON),)), p, yaw, 0.0, turns=False)
        q, f = b.get_actor_location(), unreal.MathLibrary.get_forward_vector(b.get_actor_rotation())
        q = [(q.x - ZERO.x) * 0.01 + 0.06 * f.x, (q.y - ZERO.y) * 0.01 + 0.06 * f.y, (q.z - ZERO.z) * 0.01]
        bolts.append(b)
        half = (6.0, 10.0, 7.5) if abs(f.x) > 0.5 else (10.0, 6.0, 7.5)
        taps.append(spot("Tap_" + n, "the rock", "Knock on", (q[0], q[1], q[2] + 0.13), 0.12, half))
        works.append(spot("Work_" + n, "here", "Drill", (q[0], q[1], q[2] - 0.05), 0.3, half))
    tag = piece(P27, "Tag", "Tag_00", (1.34, 0.42, -17.0), yaw=180.0, collide=False, loose=True, stand_in=(((0.004, 0.024, 0.024), (0.0, 0.0, 0.0), (150, 152, 150)),))
    tag.static_mesh_component.set_default_custom_primitive_data_float(0, 0.0)
    W.onto(tag, (1.34, 0.42, -17.0), 180.0)
    soot = W.onto(piece(SHAFT, "Soot", "Soot", (1.34, 0.42, -17.0), yaw=180.0, collide=False, loose=True, stand_in=(((0.02, 0.07, 0.07), (0.0, 0.0, 0.0), (10, 9, 8)),)), (1.34, 0.42, -17.0), 180.0, 0.012)
    W.onto(piece(SHAFT, "Stud", "Stud", (1.34, 0.42, -17.14), yaw=180.0, collide=False, loose=True, stand_in=(((0.05, 0.012, 0.012), (0.02, 0.0, 0.0), IRON),)), (1.34, 0.42, -17.14), 180.0, 0.0)

    who = (("Beam", "the beam", (0.0, 0.86, 1.95), (16.0, 26.0, 9.0), 0.24), ("Wall_Ring", "the ring", (-8.86, -0.4, 1.12), (12.0, 14.0, 9.0), 0.22), ("Cracked", "the pillar", (-5.4, -1.8, 1.32), (38.0, 38.0, 12.0), 0.32),
           ("Pillar", "the pillar", (-5.4, 1.8, 1.32), (38.0, 38.0, 12.0), 0.32), ("Tomb", "the tomb", (-6.55, -3.60, 0.86), (40.0, 22.0, 10.0), 0.30))
    knock = [spot("Knock_" + n, name, "Knock on", p, 0.12, half) for n, name, p, half, _ in who]
    # the tomb's sling is tied at its end, not under the place where he knocks
    tie = [spot("Sling_" + n, name, "A sling round", (-5.50, -3.62, 0.60) if n == "Tomb" else (p[0], p[1], p[2] - down), 2.4, (18.0, 28.0, 20.0) if n == "Tomb" else half) for n, name, p, half, down in who]
    anchors = []
    for label, p, wrap in (("Anchor_Pillar", (-5.4, 1.8, 0.80), 33.0), ("Anchor_Tomb", (-5.42, -3.95, 0.62), 0.0)):
        a = E.put(unreal.TDAnchorSpot, label, at(*p), (0.0, 0.0, 0.0), PLAY)
        E.props(a, spot_name=label[7:], group=label[7:], good=True, wrap_radius_cm=wrap, box_half=V(4.0, 4.0, 4.0))
        anchors.append(a)
    hammer = piece(CRYPT, "Hammer", "Hammer", (3.0, -4.05, 0.80), loose=True, collide=False, stand_in=(((0.03, 0.03, 0.26), (0.0, 0.0, 0.10), OAK), ((0.14, 0.05, 0.05), (0.0, 0.0, 0.22), IRON)))
    drill = piece(CRYPT, "Drill", "Drill", (2.8, -4.05, 0.80), loose=True, collide=False, stand_in=(((0.12, 0.010, 0.010), (-0.06, 0.0, 0.0), IRON), ((0.20, 0.07, 0.08), (-0.22, 0.0, 0.0), (170, 120, 20)), ((0.04, 0.04, 0.14), (-0.28, 0.0, -0.10), (30, 30, 32))))
    tissue = eal.load_asset(CRYPT + "Paper") if eal.does_asset_exist(CRYPT + "Paper") else None
    m = E.put(unreal.TDMissionBackDoor, "Mission_31", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, priya=people[0], ruiz=people[1], moss=people[2], plate_a=plates[0], plate_b=plates[1], bar=bar, paper=paper, carpet=carpet, tomb_sling=sling, ring_spot=spot("Ring", "the ring", "Lift", (-0.45, -0.38, 0.18), 2.6, (18.0, 18.0, 9.0)),
            stone_spot=spot("Stone", "a stone", "Let go of", (-0.52, 0.42, 0.30), 0.2, (20.0, 20.0, 14.0)), knock_spots=knock, sling_spots=tie, pillar_anchor=anchors[0], tomb_anchor=anchors[1],
            point_spot=spot("Point", "the two together", "Tie", (POINT[0], POINT[1], 0.22), 2.8, (24.0, 24.0, 18.0)), pad_spot=spot("Pad", "the carpet over the edge", "Lay", (-0.85, -0.28, 0.24), 1.3, (22.0, 22.0, 14.0)), point=V(*POINT), lip=V(*LIP),
            across_spot=spot("Across", "to the far side", "Swing", (1.24, 0.10, -16.65), 0.5, (8.0, 60.0, 60.0)), tap_spots=taps, work_spots=works, bolts=bolts, soot=soot, beams=beams, stands_on=1,
            stand_spot=spot("Stand", "the beam", "Stand on", (LEAN * 32.0 - 0.10, 0.0, -31.88), 0.5, (14.0, 42.0, 12.0)), hole_spot=spot("Hole", "into the hole in the wall", "Swing", (2.06, 0.0, -72.1), 0.4, (10.0, 40.0, 80.0)),
            over_spot=spot("Over", "the rope over it", "Hang", (2.55, -0.39, -71.78), 2.0, (12.0, 8.0, 12.0)), out_spot=spot("Out", "onto the rope", "Back", (1.80, 0.0, -71.9), 0.4, (10.0, 30.0, 60.0)),
            board_spot=spot("Board", "the board", "Read", (3.4, 1.70, -116.45), 0.4, (52.0, 10.0, 36.0)), hammer=hammer, drill=drill, tissue=tissue, dust_paint=dust(), grain_mesh=unreal.load_asset("/Engine/BasicShapes/Sphere"), grain_paint=grain())
    log("%d things laid on the rock, moved %.2f to %.2f m" % (len(W.MOVED), min(W.MOVED or [0.0]) / 100.0, max(W.MOVED or [0.0]) / 100.0))
    log("mission placed: Priya %s, Ruiz %s, Moss %s, board %s; stand-ins for: %s" % (people[0] is not None, people[1] is not None, people[2] is not None, board is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_BACKDOOR", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_BACKDOOR_NO_RUN") != "1":
    main()
