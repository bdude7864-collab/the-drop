"""THE DROP - mission 1.2's rescue site: what a British fire service has spread out in its first hour, and where.

  q.ue("unreal/Python/td_ue_edge_site.py", tag="[TD site]", who="...", env={"TD_EDGE_SITE": "assets"}, level=False)    imports only
  q.ue("unreal/Python/td_ue_edge.py", tag="[TD", who="...")                                                          the level, with all this

Needs, in this order: blender/td_fire_bake.py -- site, the same -- bay and -- gb, blender/td_fire_site_tiles.py, unreal/Python/td_ue_edge_ground.py,
blender/td_fire_site_lay.py. assets() brings in the British engine with its baked surfaces
(/Game/TheDrop/Props/FireEngineGB), what is behind its two open shutters, the new kit (/Game/TheDrop/Props/Rescue), the hoses, leads and police tape that were
built to the ground (/Game/TheDrop/Environment/Edge/Meshes) and their materials; dress(E) is called by td_ue_edge.py, whose
helpers it uses (E is that module's namespace), so everything it places carries that script's tag and goes when it runs again.

Who put what where, and why (Unreal cm, x east, y south; the hole is to the north):
  - The engine stopped short of the hole, nose past the old service road, so that its front towing eyes face the edge and its
    body shields the pavement. Cones run down its road side.
  - Water first, because the gas main broke with the street: hydrant 1 is open at the kerb behind the engine, one yellow 70 mm
    line runs along the gutter to the pump, one 45 mm covering jet from the pump round the nose to the verge, its branch ready.
  - Light: the towed tower on the grass by the flats, tripod floods either side of the gap, the second one on a generator that
    stands downwind on the road, its drum and lead across the pavement.
  - The rope team works from the grass west of the service road: ropes and hardware laid out in rows on a blue salvage sheet,
    out of everybody's way, in the tower's light. Slings, karabiners and two ropes have gone to the command table and the edge.
  - Command post on the pavement by the open locker: table, plan, radios, the officer.
  - Rescue tools on a green sheet and cribbing by the hanging block's corner, for whoever has to shore it; the stretcher,
    the first aid bag and three helmets behind flood 2, on the way out.
  - The edge: a line sprayed two metres from the lip and FIRE SERVICE tape along the rim on both sides of it, so there is one gap
    where one may go near. Tape and barriers also close the pavement and the road under the hanging block.
  - The police hold the street at the zebra crossing: tape from beacon to beacon, two patrol cars in blue and yellow, the folding board. A cone lies where
    somebody ran into it.
The ground the player needs (x 5880 to 6380, y -640 to -60), the spots of the mission and the two legs of his anchor stay clear.
"""
import json
import math
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TAG = "[TD site]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "fire")
EDGE = "/Game/TheDrop/Environment/Edge"
KIT = "/Game/TheDrop/Props/Rescue/"
LAY = EDGE + "/Meshes"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def log(m):
    unreal.log("%s %s" % (TAG, m))


def fire():
    """td_ue_fire_engine.py as a module: its texture, material and mesh imports."""
    os.environ["TD_UE_FIRE_NO_RUN"] = "1"
    import td_ue_fire_engine as F
    F.TAG = TAG
    F.DIRS.update(site=KIT[:-1], bay=KIT[:-1], gb="/Game/TheDrop/Props/FireEngineGB", lay=LAY)
    return F


def manifest(what):
    with open(os.path.join(SRC, "TD_Fire_%s.json" % what)) as f:
        return json.load(f)


# ------------------------------------------------------------------ assets
def tape_long(F):
    """The barrier tape's material for a length of any size: Print is the tape's picture, Span its length in cm between its two ends."""
    path = F.MAT_DIR + "/M_Fire_TapeSpan"
    if not eal.does_asset_exist(path):
        m = F.fresh("M_Fire_TapeSpan")
        for k in ("used_with_instanced_static_meshes", "used_with_nanite"):
            F.put(m, k, True)
        t = F.sampler(m, "Print", F.tex("T_Fire_TapePolice"), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -700, 0)
        F.out(m, t, ("RGB",), MP.MP_BASE_COLOR)
        dry = F.ex(m, unreal.MaterialExpressionLinearInterpolate, -300, 200, const_a=0.34, const_b=0.12)
        F.link(F.wetness(m, -600, 250), dry, "Alpha")
        F.out(m, dry, ("",), MP.MP_ROUGHNESS)
        S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
        c = F.custom(m, F.WIND_HLSL.replace("P.x / 300.0", "P.x / Span"), ("P", "O", "T", "AY", "AZ", "Amt", "Span"), (), -300, 500, "TD tape in the wind, any length")
        F.link(F.ex(m, unreal.MaterialExpressionLocalPosition, -900, 450), c, "P")
        F.link(F.ex(m, unreal.MaterialExpressionObjectPositionWS, -900, 550), c, "O")
        F.link(F.ex(m, unreal.MaterialExpressionTime, -900, 650), c, "T")
        for i, (pin, v) in enumerate((("AY", (0, 1, 0)), ("AZ", (0, 0, 1)))):
            k = F.ex(m, unreal.MaterialExpressionConstant3Vector, -1100, 750 + 100 * i, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))
            F.link(F.direction(m, k, S.TRANSFORMSOURCE_LOCAL, T.TRANSFORM_WORLD, -1100, 750 + 100 * i), c, pin)
        F.link(F.scalar(m, "Flutter", 1.0, -900, 950), c, "Amt")
        F.link(F.scalar(m, "Span", 400.0, -900, 1050), c, "Span")
        F.out(m, c, ("", "return"), MP.MP_WORLD_POSITION_OFFSET)
        mel.recompile_material(m)
        eal.save_loaded_asset(m)
    m = eal.load_asset(path)
    for name, span, flutter in (("M_Fire_TapeLong", 340.0, 1.0), ("M_Fire_TapeLong455", 455.0, 1.25), ("M_Fire_TapePolice", 400.0, 0.0)):
        mi = F.instance(name, m)
        mel.set_material_instance_texture_parameter_value(mi, "Print", F.tex("T_Fire_TapePolice"))
        mel.set_material_instance_scalar_parameter_value(mi, "Span", span)
        mel.set_material_instance_scalar_parameter_value(mi, "Flutter", flutter)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)


def edge_line(F):
    """The sprayed line as a decal. Under Substrate a decal must be translucent before it becomes one."""
    path = EDGE + "/Materials/M_Edge_SprayLine"
    if eal.does_asset_exist(path):
        return
    m = F.tools.create_asset("M_Edge_SprayLine", EDGE + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    t = F.sampler(m, "Print", F.tex("T_Fire_EdgeLine"), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -600, 0)
    F.out(m, t, ("RGB",), MP.MP_BASE_COLOR)
    F.out(m, t, ("A",), MP.MP_OPACITY)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant, -300, 200, r=0.55), ("",), MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)


CAR_MATS = "/Game/TheDrop/City/Cars/Materials/"
WORD_UV_HLSL = r"""
// where the word POLICE sits, 92 by 23 cm: on both front doors, read from the kerb, and on the bonnet, read from in front (P, N: the car's own space, cm)
float2 side = float2(N.y < 0 ? (98.0 - P.x) / 92.0 : (P.x - 6.0) / 92.0, (77.0 - P.z) / 23.0);
float2 lid = float2((46.0 - P.y) / 92.0, (P.x - 128.0) / 23.0);
return N.z > 0.62 ? lid : side;
"""
LIVERY_HLSL = r"""
// a British patrol car: white, two rows of blue and yellow blocks along its sides, red and yellow chevrons on its back. Only over the paint:
// what is dark in the car's own picture (trim, gaps, shadow) stays as it is
float lum = dot(Base, float3(0.30, 0.59, 0.11));
float paint = smoothstep(0.10, 0.24, lum);
float side = smoothstep(0.50, 0.62, abs(N.y));
float3 blue = float3(0.008, 0.050, 0.360), yel = float3(0.600, 0.680, 0.016), red = float3(0.480, 0.012, 0.010);
float3 c = float3(0.700, 0.715, 0.710);
float in_band = step(43.0, P.z) * step(P.z, 85.0) * side;
float blocks = frac((floor((P.z - 43.0) / 21.0) + floor((P.x + 1000.0) / 39.0)) * 0.5) > 0.25 ? 1.0 : 0.0;
float door = step(4.0, P.x) * step(P.x, 100.0);
c = lerp(c, lerp(yel, blue, blocks), in_band * (1.0 - door));
float2 q = abs(W.xy - 0.5);
float on = step(max(q.x, q.y), 0.5) * max(in_band * door, step(0.62, N.z) * step(90.0, P.x));
c = lerp(c, blue, on * T);
float back = smoothstep(0.50, 0.62, -N.x) * step(P.z, 90.0) * step(P.x, -120.0);
c = lerp(c, frac((abs(P.y) + P.z) / 27.0) > 0.5 ? red : yel, back);
return lerp(Base, c * clamp(lum / 0.50, 0.72, 1.06), paint);
"""


def police_paint(F):
    """The city's car paint with a patrol car's livery laid over its colour, and the two police cars' own instances of it."""
    parent = eal.load_asset("/Game/TheDrop/City/Materials/M_City_CarPBRRepaint")
    if parent is None:
        log("no car paint to paint over")
        return
    os.environ["TD_UE_L2_DUST_NO_RUN"] = "1"
    from td_ue_l2_dust import Pins                                         # the lacquered paint speaks through material attributes
    if Pins(parent).get(MP.MP_BASE_COLOR)[0] is None:                      # looked up before the old copy goes
        raise RuntimeError("the car paint has no colour to paint over")
    path = EDGE + "/Materials/M_Edge_PolicePaint"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = eal.duplicate_asset(parent.get_path_name().split(".")[0], path)
    pins = Pins(m)
    node, pin = pins.get(MP.MP_BASE_COLOR)
    S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    x = -3200
    P = F.ex(m, unreal.MaterialExpressionLocalPosition, x, 1200)
    N = F.direction(m, F.ex(m, unreal.MaterialExpressionVertexNormalWS, x, 1350), S.TRANSFORMSOURCE_WORLD, T.TRANSFORM_LOCAL, x, 1350)
    uv = F.custom(m, WORD_UV_HLSL, ("P", "N"), (), x + 500, 1200, "TD where the word sits")
    uv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    F.link(P, uv, "P")
    F.link(N, uv, "N")
    t = F.sampler(m, "Word", F.tex("T_Edge_PoliceWord"), unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, x + 800, 1200, uv)
    c = F.custom(m, LIVERY_HLSL, ("Base", "P", "N", "W", "T"), (), x + 1200, 1000, "TD patrol car")
    F.link(node, c, "Base", pin)
    for a_, k, o in ((P, "P", ""), (N, "N", ""), (uv, "W", ""), (t, "T", "R")):
        F.link(a_, c, k, o)
    pins.put(c, "", MP.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    for k in ("5", "8"):                                                     # the sedan's paint and the estate car's
        src, dst = CAR_MATS + "MI_Pack_Body_" + k, EDGE + "/Materials/MI_Edge_Police_" + k
        if eal.does_asset_exist(dst):
            eal.delete_asset(dst)
        mi = eal.duplicate_asset(src, dst)
        mel.set_material_instance_parent(mi, m)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)


def livery(car):
    """Puts the patrol car's paint on a police car that td_ue_edge.py has placed."""
    c = car.get_component_by_class(unreal.StaticMeshComponent)
    for i in range(c.get_num_materials()):
        n = c.get_material(i).get_name() if c.get_material(i) is not None else ""
        path = EDGE + "/Materials/MI_Edge_Police_" + n.rsplit("_", 1)[-1]
        if n.startswith("MI_Pack_Body_") and eal.does_asset_exist(path):
            c.set_material(i, eal.load_asset(path))


def assets():
    F = fire()
    # name of the baked set: how strongly hairlines show, how wet it gets
    sets = {"Site": (0.8, 0.9), "Bay": (0.7, 0.35), "GBPaint": (0.8, 1.0), "GBMetal": (0.9, 1.0), "GBWheel": (0.5, 0.9), "HoseYellow": (0.35, 0.9), "Lead": (0.2, 1.0)}
    F.textures(list(sets))
    for name in ("T_Fire_TapePolice", "T_Fire_EdgeLine", "T_Edge_PoliceWord"):
        png = os.path.join(SRC, name + ".png")
        if not F.current(png, F.TEX_DIR + "/" + name):
            t = F.run_import(png, F.TEX_DIR, name)
            if name == "T_Edge_PoliceWord":
                F.put(t, "srgb", False)
            eal.save_loaded_asset(t)
    F.lens()
    police_paint(F)
    worn = eal.load_asset(F.MAT_DIR + "/M_Fire_Worn")
    for s, (det, wet) in sets.items():
        mi = F.instance("M_Fire_" + s, worn)
        for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
            mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_%s_%s" % (s, t)))
        for p, v in (("TreadAmt", 0.0), ("DetailAmt", det), ("WetAmt", wet)):
            mel.set_material_instance_scalar_parameter_value(mi, p, v)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    tape_long(F)
    edge_line(F)
    for what in ("site", "bay", "gb", "lay"):
        if os.path.exists(os.path.join(SRC, "TD_Fire_%s.json" % what)):
            F.meshes(what, manifest(what))
        else:
            log("not built yet: " + what)
    for k in (0, 1):                                              # the two long lengths flutter over their own span
        m = eal.load_asset("%s/SM_Edge_PoliceTape_%d" % (LAY, k))
        if m is not None:
            m.set_material(0, eal.load_asset(F.MAT_DIR + "/M_Fire_TapeLong455"))
            eal.save_loaded_asset(m, False)
    log("assets are in")


# ------------------------------------------------------------------ the ground, as td_ue_edge_ground.py measured it
class Ground:
    def __init__(self):
        p = os.path.join(SRC, "TD_Edge_Ground.json")
        self.g = json.load(open(p)) if os.path.exists(p) else None

    @staticmethod
    def flat(x, y):
        return 15.0 if -10.0 <= y < 300.0 or y > 1100.0 else 0.0

    def z(self, x, y):
        g = self.g
        if g:
            i, j = int(round((x - g["x0"]) / g["step"])), int(round((y - g["y0"]) / g["step"]))
            if 0 <= i < g["nx"] and 0 <= j < g["ny"]:
                v = g["z"][j * g["nx"] + i]
                if v is not None:
                    return v
        return self.flat(x, y)

    def tilt(self, x, y, yaw, l, w):
        """Height, pitch and roll of a thing l by w that lies on the ground: a plane through the heights under it, touching its highest."""
        a = math.radians(yaw)
        P = []
        for u in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for v in (-0.5, 0.0, 0.5):
                px, py = u * l, v * w
                P.append((px, py, self.z(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))))
        n = len(P)
        sx, sy, zm = sum(p[0] * p[0] for p in P), sum(p[1] * p[1] for p in P), sum(p[2] for p in P) / n
        gx, gy = sum(p[0] * (p[2] - zm) for p in P) / sx, sum(p[1] * (p[2] - zm) for p in P) / sy
        lift = max(p[2] - (zm + gx * p[0] + gy * p[1]) for p in P)
        return zm + 0.35 * lift, math.degrees(math.atan(gx)), -math.degrees(math.atan(gy))


def engine_pose():
    """How the engine stands on the sagged road: {"at", "pitch", "roll"}, worked out by blender/td_fire_site_lay.py, which led the hoses to it."""
    p = os.path.join(SRC, "TD_Fire_lay.json")
    return manifest("lay").get("engine", {}) if os.path.exists(p) else {}


# ------------------------------------------------------------------ the layout
CONES = [  # along the engine's road side, round the hydrant, before the tape across the road: x, y, yaw
    (5436, 668, 12), (5618, 742, 55), (5872, 770, 31), (6130, 762, 74), (6392, 778, 5), (6668, 610, 40), (5062, 316, 20), (5196, 196, 63), (6838, 420, 15), (6846, 772, 48)]
FALLEN = (5262.0, 604.0, 38.0)                                                   # the cone somebody ran into, on its side


def dress(E):
    """Everything this file is about, with td_ue_edge.py's own helpers."""
    mesh, put, light, tag_, G = E["mesh"], E["put"], E["light"], E["tag"], Ground()
    F = "Edge/Site"
    man = manifest("lay")
    n0 = [0]

    def spot(name, label, x, y, yaw=0.0, z=None, tilt=None, folder=F, **k):
        """A piece of kit on the ground. tilt: its length and width, so that it lies on the slope."""
        p = r = 0.0
        if tilt:
            z, p, r = G.tilt(x, y, yaw, *tilt)
        elif z is None:
            z = G.z(x, y)
        a = mesh((KIT if name.startswith("SM_Rescue") else LAY + "/") + name, label, (x, y, z), yaw, folder, **k)
        if a is None:
            unreal.log_warning("%s %s is not imported" % (TAG, name))
            return None
        if tilt:
            a.set_actor_rotation(unreal.Rotator(roll=r, pitch=p, yaw=yaw), False)
        n0[0] += 1
        return a

    # the command post
    spot("SM_Rescue_CommandTable", "CommandTable", 6060, 120, 0.0)
    top = G.z(6060, 120) + 74.0
    kit = spot("SM_Rescue_AnchorKit", "AnchorKit", 6052, 122, 7.0, z=top + 0.4, tags=("TD_AnchorKit",), collide=False)
    # the edge roller appears where the mission has it set: along the way into the hole
    x, y, z = E["ROLLER"]
    r = spot("SM_Rescue_EdgeRoller", "EdgeRoller", x, y, -72.0, z=z + 1.5, tags=("TD_EdgeRoller",), collide=False)

    # water
    sp = man["standpipe"]
    spot("SM_Rescue_Standpipe", "Standpipe", sp["at"][0], sp["at"][1], sp["yaw"])
    ox, oy, oz = man["origin"]
    for m in ("SM_Edge_HoseSupply", "SM_Edge_HoseJet", "SM_Edge_LeadFlood", "SM_Edge_LeadTower"):
        spot(m, m[8:], ox, oy, 0.0, z=oz, collide=False)
    for label, p in man["places"].items():
        a = spot("SM_Rescue_Branch" if label == "Branch" else "SM_Rescue_Coupling", label, p["at"][0], p["at"][1], p["yaw"], z=p["at"][2], collide=False, scale=p["scale"])
        if a is not None:
            a.set_actor_rotation(unreal.Rotator(roll=(8.0 if label == "Branch" else 25.0), pitch=p["pitch"], yaw=p["yaw"]), False)

    # power
    g = man["generator"]
    spot("SM_Rescue_Generator", "Generator", g["at"][0], g["at"][1], g["yaw"])
    g = man["reel"]
    spot("SM_Rescue_CableReel", "CableDrum", g["at"][0], g["at"][1], g["yaw"])

    # the rope team's sheet on the grass, the bags at its end; the tools and the timber by the hanging block; the way out for the casualty
    for m, src in (("SM_Edge_KitSheet", "SM_Rescue_KitSheet"), ("SM_Edge_ToolSheet", "SM_Rescue_ToolDump")):       # let down onto the ground they lie on
        g = man["sheets"][m]
        spot(m, m[8:], g["at"][0], g["at"][1], g["yaw"], z=g["at"][2], collide=False)
    for m, x, y, w in (("Red", 5782, -322, 25), ("Blue", 5742, -352, 160), ("Yellow", 5466, -92, 250)):
        spot("SM_Rescue_RopeBag_" + m, "RopeBag_" + m, x, y, w)
    spot("SM_Rescue_CribStack", "Cribs", 6930, 60, 12.0)
    for i, (x, y, w) in enumerate(((6862, 34, 74), (6884, 12, 41), (6930, 126, -20))):
        spot("SM_Rescue_Crib", "Crib_%d" % (i + 1), x, y, w)
    spot("SM_Rescue_Stretcher_Ground", "Stretcher", 6556, -258, 62.0, tilt=(215, 64))
    spot("SM_Rescue_TraumaBag", "TraumaBag", 6488, -168, 130.0, tilt=(60, 36))
    spot("SM_Rescue_Helmets", "Helmets", 6610, -108, 20.0, tilt=(60, 60))
    spot("SM_Rescue_ThrowBag", "ThrowLine", 5786, -640, 140.0, tilt=(100, 60), collide=False)
    spot("SM_Rescue_TapeReel", "TapeReel", 6664, -404, 200.0, tilt=(50, 40), collide=False)

    # cones, one of them on its side: it rests on the edge of its base and on its tip
    for i, (x, y, w) in enumerate(CONES):
        spot("SM_Rescue_Cone", "Cone_%d" % (i + 1), x, y, w)
    x, y, w = FALLEN
    a = spot("SM_Rescue_Cone", "Cone_Fallen", x, y, w, z=G.z(x, y) + 17.6)
    if a is not None:
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-(90.0 + 12.9), yaw=w), False)

    # the fire service's tape: blender/td_fire_site_lay.py has the posts and one length for each two of them, hung over the measured ground
    for line, v in man["lines"].items():
        for i, (x, y, z) in enumerate(v["posts"]):
            spot("SM_Rescue_TapePost", "%s_Post_%d" % (line, i + 1), x, y, 47.0 * i, z=z)
        for i, t in enumerate(v["tapes"]):
            spot(t["mesh"], "%s_Tape_%d" % (line, i + 1), t["at"][0], t["at"][1], t["yaw"], z=t["at"][2], collide=False)
        if v["loose"]:
            spot("SM_Rescue_TapeTail", line + "_Tail", v["posts"][-1][0], v["posts"][-1][1], 25.0, collide=False)
    for i, (y, w) in enumerate(((130, 88.0),)):                                    # a barrier across the pavement under the leaning balconies
        spot("SM_Rescue_Barrier", "Barrier_%d" % (i + 1), 6948, y, w)

    # the police: tape from beacon to beacon by way of a post in the middle of the road, the board to the west of it
    blue = eal.load_asset("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_TapePolice")
    n, s, mid = (3190.0, 245.0), (3190.0, 1155.0), (3206.0, 700.0)
    p = spot("SM_Rescue_TapePost", "Police_Post", mid[0], mid[1], 0.0, z=0.0)
    if p is not None and blue is not None:
        c = p.get_component_by_class(unreal.StaticMeshComponent)
        i = c.get_material_index("M_Fire_Tape")
        if i >= 0:
            c.set_material(i, blue)
    h = 112.0
    spot("SM_Edge_PoliceTape_0", "Police_Tape_N", n[0], n[1], math.degrees(math.atan2(mid[1] - n[1], mid[0] - n[0])), z=h, collide=False)
    spot("SM_Edge_PoliceTape_1", "Police_Tape_S", mid[0], mid[1], math.degrees(math.atan2(s[1] - mid[1], s[0] - mid[0])), z=h - 15.0, collide=False)
    spot("SM_Rescue_PoliceSign", "Police_Board", 3052, 742, 176.0, z=0.0)
    for i, (x, y, w) in enumerate(((3226, 392, 30), (3230, 560, 66), (3236, 872, 12), (3222, 1010, 50))):
        spot("SM_Rescue_Cone", "Police_Cone_%d" % (i + 1), x, y, w, z=0.0)

    # the line on the ground, two metres from the lip and parallel to it
    dm = eal.load_asset(EDGE + "/Materials/M_Edge_SprayLine")
    if dm is not None:
        (x0, y0, _), (x1, y1, _) = E["LIP"]
        ux, uy = (x1 - x0), (y1 - y0)
        l = math.hypot(ux, uy)
        ux, uy = ux / l, uy / l
        nx, ny = uy, -ux                                                     # into the hole
        mx, my = (x0 + x1) / 2 - nx * 205.0, (y0 + y1) / 2 - ny * 205.0
        # a decal looks along its x axis, its picture's right is z and its foot is y: right along the lip, the foot away from the hole
        q = unreal.MathLibrary.make_rot_from_xy(unreal.Vector(0, 0, -1), unreal.Vector(-nx, -ny, 0))
        a = put(unreal.DecalActor, "EdgeLine", (mx, my, G.z(mx, my) + 5.0), folder=F)
        a.set_actor_rotation(q, False)
        c = a.get_editor_property("decal")
        c.set_editor_property("decal_material", dm)
        c.set_editor_property("decal_size", unreal.Vector(45.0, 70.0, 280.0))
        c.set_editor_property("sort_order", 5)
        n0[0] += 1
    log("%d pieces of kit on the ground (measured: %s)" % (n0[0], G.g is not None))


if __name__ == "__main__" and not os.environ.get("TD_EDGE_SITE_NO_RUN"):
    try:
        assets()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
