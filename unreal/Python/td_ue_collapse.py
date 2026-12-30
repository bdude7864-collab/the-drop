"""THE DROP - the level of the cutscene between mission 1.1 and 1.2: "Low Bank, 2:14 a.m.", the minute in which the ground goes.

  /Game/TheDrop/Maps/L_C_Collapse   night and rain as in L_M1_TheEdge, but before the fall: every street lamp burns, the windows
                                    have power, and nothing of the hole, the hanging block or the rescue is there. L_HalloranCourt
                                    (the city) is streamed in as an always-loaded sublevel and never saved from here.

Three of the cutscene's shots play here (the kitchen has a level of its own): 1 the street, 3 the road goes, 5 from the roofs. The
C++ that plays them (tag TD_CutActor, never touched here) finds what it moves by actor tags; the list is in SHOTS below.
Re-running replaces everything this script placed (tag TD_Collapse) and nothing else, and saves only L_C_Collapse. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_collapse.py -unattended

Unreal cm, X east, +Y south.
"""
import importlib
import json
import math
import os
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
KEEP = os.environ.get("TD_EDGE_NO_RUN")
os.environ["TD_EDGE_NO_RUN"] = "1"
import td_ue_edge as E  # noqa: E402

importlib.reload(E)
if KEEP is None:
    del os.environ["TD_EDGE_NO_RUN"]
LOOK = os.environ.get("TD_LOOK", "")                  # "road" or "far": builds L_C_Look instead, the same place without the film's player, that set shown, its clips playing at TD_PLAY
E.TAG, E.MARK, E.LEVEL = "[TD collapse]", "TD_Collapse", "/Game/TheDrop/Maps/" + ("L_C_Look" if LOOK else "L_C_Collapse")
TAG, MARK, LEVEL = E.TAG, E.MARK, E.LEVEL
log, asset, put, mesh, light, aim, props = E.log, E.asset, E.put, E.mesh, E.light, E.aim, E.props
eal, mel, MP, eas, les = E.eal, E.mel, E.MP, E.eas, E.les
ROOT = E.ROOT
HOLE = (7930.0, -3126.0)
OUT_FROM_X, OUT_RADIUS = E.POWER_CUT_X, 24000.0        # the same lamps are dark afterwards, in mission 1.2
SEEN_FROM_ABOVE = 42000.0
GROUPS = 12                                            # Cut_Lamp_01 .. 12: they go out in this order
BASE = "/Game/TheDrop/Environment/Collapse"
MATS, EXPORT = BASE + "/Materials", os.path.join(ROOT, "export", "collapse")
# the council's fence, its notices and the hazard signs come later; the broken ground, its rubble and what hangs in the hole are what the fall has made.
# The street lamps' columns go too, because one of them leans over the hole: this level sets them up again without it.
NOT_YET = list(E.NOT_YET) + ["SM_Rim_Edge_%02d" % i for i in range(8)] + ["SM_Hole_Crust_%d" % i for i in range(8)] + ["SM_Rim_Chunk_" + c for c in "ABCDEF"] + ["SM_Rim_Crumbs_" + c for c in "ABC"] + \
    ["SM_Rim_Slab_" + c for c in "ABCDEFGH"] + ["SM_Rim_PathSides", "SM_Rim_TurfLips", "SM_Rim_DrainPipe", "SM_Rim_LampFoot", "SM_Rim_Manhole", "SM_Rim_Cables", "SM_Rim_Packer",
                                                "SM_Rim_KneeRail_B", "SM_City_HangFooting", "SM_City_Lamp", "SM_TD_AmmoCan"]
FRONTS, ROOFS = "/Game/TheDrop/City/Fronts/Meshes/", "/Game/TheDrop/City/Roofs/"
PLANTS = "/Game/TheDrop/Environment/Plants/Meshes/"
CAR = "SM_City_CarHatch"
CVAR = "Interchange.FeatureFlags.Import.FBX"


def lamp_heads():
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as fh:
        layout = json.load(fh)
    out = []
    for b in layout["batches"].values():
        if b["mesh"] != "SM_City_Lamp":
            continue
        for (x, y, z, yaw, sc) in b["items"]:
            r = math.radians(yaw)
            out.append((x - 155.0 * math.sin(r), y + 155.0 * math.cos(r), z + 751.0, yaw))
    for (x, y, z, pitch, yaw, roll, sc) in estate_lamps():
        r = math.radians(yaw)
        out.append((x - 155.0 * math.sin(r), y + 155.0 * math.cos(r), z + 751.0, yaw))
    return out


def estate_lamps():
    with open(os.path.join(ROOT, "export", "rim", "TD_Rim_Estate.json")) as fh:
        return json.load(fh)["batches"]["SM_City_Lamp"]


def lamp_set(label, heads, glow, tags=()):
    act = put(unreal.TDInstancedSet, label, (0.0, 0.0, 0.0), folder="Collapse/Lamps", tags=tags)
    tb = unreal.TDInstanceBatch()
    tb.set_editor_property("mesh", asset("/Engine/BasicShapes/Cube"))
    for k, v in (("collision", False), ("cast_shadow", False), ("lumen_scene", False)):
        tb.set_editor_property(k, v)
    tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw),
                                                           scale=unreal.Vector(0.16, 0.42, 0.02)) for (x, y, z, yw) in heads])
    act.set_editor_property("batches", [tb])
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_material(0, glow)
    return act


def pools(label, heads, tags=()):
    """What a lamp is from high up: a soft round of light on the road, 15 m across, and a point at its head. Only shot 5 shows them."""
    act = put(unreal.TDInstancedSet, label, (0.0, 0.0, 0.0), folder="Collapse/Lamps", tags=tuple(tags) + (FAR_SET,))
    tbs = []
    for m, rows in (("/Engine/BasicShapes/Plane", [(x, y, 17.0, 15.0) for x, y, z, yw in heads]), ("/Engine/BasicShapes/Sphere", [(x, y, z + 4.0, 0.42) for x, y, z, yw in heads])):
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", asset(m)), ("collision", False), ("cast_shadow", False), ("lumen_scene", False),
                     ("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(0.0, 0.0, 0.0), scale=unreal.Vector(s, s, 1.0 if s > 2.0 else s)) for x, y, z, s in rows])):
            tb.set_editor_property(k, v)
        tbs.append(tb)
    act.set_editor_property("batches", tbs)
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_material(0, asset(MATS + "/M_C_Pool") if c.get_editor_property("static_mesh").get_name() == "Plane" else asset(E.MATS + "/M_Edge_Sodium"))
    return far_only(act)


def lamps(glow):
    """Every lamp of the city burns. The ones that are dark in mission 1.2 are in twelve groups by their distance from the hole."""
    heads = lamp_heads()
    far = lambda h: math.hypot(h[0] - HOLE[0], h[1] - HOLE[1])
    out = sorted([h for h in heads if h[0] >= OUT_FROM_X and far(h) <= OUT_RADIUS], key=far)
    stay = [h for h in heads if h not in out]
    lamp_set("StreetLamps_Stay", stay, glow)
    pools("StreetLamps_Stay_Pools", stay)
    n = 0
    for g in range(GROUPS):
        rows = out[len(out) * g // GROUPS:len(out) * (g + 1) // GROUPS]
        t = "Cut_Lamp_%02d" % (g + 1)
        lamp_set(t, rows, glow, tags=(t,))
        pools(t + "_Pools", rows, (t,))
        for i, (x, y, z, yw) in enumerate(rows):
            light(unreal.SpotLight, "%s_Light_%d" % (t, i + 1), (x, y, z - 6.0), (0.0, -90.0, 0.0), 1300.0, E.SODIUM, 3200.0, folder="Collapse/Lamps", outer=72.0, inner=40.0,
                  shadows=False, size=14.0, haze=1.2, tags=(t,))
            n += 1
        log("%s: %d lamps, %.0f to %.0f m from the hole" % (t, len(rows), far(rows[0]) / 100.0, far(rows[-1]) / 100.0))
    near = sorted(stay, key=lambda h: math.hypot(h[0] - 1500.0, h[1] - 700.0))[:10]
    for i, (x, y, z, yw) in enumerate(near):
        light(unreal.SpotLight, "Sodium_Stay_%02d" % (i + 1), (x, y, z - 6.0), (0.0, -90.0, 0.0), 1300.0, E.SODIUM, 3200.0, folder="Collapse/Lamps", outer=72.0, inner=40.0,
              shadows=i < 4, size=14.0, haze=1.2)
    # the last picture looks over the roofs from high up: there a lamp is its pool on the road. These lights are only there for it
    wide = [h for h in stay if h not in near and far(h) < SEEN_FROM_ABOVE]
    for i, (x, y, z, yw) in enumerate(wide):
        far_only(light(unreal.SpotLight, "Sodium_Far_%03d" % (i + 1), (x, y, z - 6.0), (0.0, -90.0, 0.0), 1300.0, E.SODIUM, 2600.0, folder="Collapse/Lamps", outer=72.0, inner=40.0,
                       shadows=False, size=14.0, haze=0.0, tags=(FAR_SET,)))
    log("%d lamps burn, %d of them go out, %d real lights" % (len(heads), len(out), n + len(near) + len(wide)))


def columns():
    """The lamps' columns, all but the one that leans over the hole."""
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as fh:
        rows = [it for b in json.load(fh)["batches"].values() if b["mesh"] == "SM_City_Lamp" for it in b["items"]]
    rows += [(x, y, z, yaw, sc) for (x, y, z, pitch, yaw, roll, sc) in estate_lamps()]
    act = put(unreal.TDInstancedSet, "LampColumns", (0.0, 0.0, 0.0), folder="Collapse/Lamps")
    tb = unreal.TDInstanceBatch()
    tb.set_editor_property("mesh", asset(E.CM + "SM_City_Lamp"))
    tb.set_editor_property("collision", False)
    tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), scale=unreal.Vector(1.0, 1.0, sc))
                                          for (x, y, z, yaw, sc) in rows])
    act.set_editor_property("batches", [tb])
    act.rebuild()


DARKEST = float(os.environ.get("TD_EV", "-1.0"))         # EV100: the eye opens no further than for the last picture with its lamps on (measured there); when they go out, it is dark


def eye():
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label() == "NightEye":
            st = a.get_editor_property("settings")
            st.set_editor_property("override_auto_exposure_min_brightness", True)
            st.set_editor_property("auto_exposure_min_brightness", DARKEST)
            a.set_editor_property("settings", st)
            log("the eye stops at EV %.2f" % DARKEST)


def weather():
    n = put(unreal.TDNightLevel, "TD_Night", (4600.0, 0.0, 300.0), folder="Collapse/Gameplay")
    props(n, rain=1.0, wetness=0.95, puddles=0.8, gloom=1.0, night=1.0, blackout=0.0, hide_meshes=[unreal.Name(x) for x in NOT_YET])


# ------------------------------------------------------------------ the road that goes
PAINT_HLSL = r"""
// the road's paint, thirty years old: double yellow lines along both kerbs, a broken white line down the middle. P: the place it was laid in (cm)
struct TDPaint
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDPaint T;
float2 X = P.xy;
float pix = max(length(P - Cam), 1.0) * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float wob = (T.N(X / 37.0) - 0.5) * 1.2 + (T.N(X / 4.0) - 0.5) * 0.5;
float side = min(abs(X.x - 5820.0), abs(X.x - 6380.0)) + wob;
float yellow = max(saturate((3.2 - abs(side - 27.0)) / (0.35 + pix) + 0.5), saturate((3.2 - abs(side - 39.0)) / (0.35 + pix) + 0.5)) * step(5815.0, X.x) * step(X.x, 6385.0);
float along = frac((-X.y - 60.0) / 600.0) * 600.0;
float white = saturate((5.0 - abs(X.x - 6100.0 + wob)) / (0.35 + pix) + 0.5) * saturate((200.0 - abs(along - 200.0)) / (1.0 + pix));
float worn = T.N(X / 3.3) * 0.42 + T.N(X / 0.85) * 0.26 + T.N(X / 23.0 + 5.0) * 0.40;
float ok = saturate((0.70 - worn) * 5.0 + 0.10) * 0.92;
float grime = 0.62 + 0.45 * T.N(X / 61.0 + 9.0);
float3 c = lerp(Base, float3(0.43, 0.265, 0.040) * grime, yellow * ok);
c = lerp(c, float3(0.47, 0.455, 0.41) * grime, white * ok);
OutRough = lerp(Rough, 0.66, max(yellow, white) * ok);
return c;
"""
WATER_HLSL = r"""
// rain rings on standing water: P world cm, T seconds. Three grids of drops, each cell with its own beat
struct TDRing { float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); } };
TDRing R;
float2 n = 0.0;
[loop] for (int k = 0; k < 3; k++)
{
    float s = 13.0 + 7.0 * k;
    float2 g = P.xy / s + k * 3.7, i = floor(g);
    float t = frac(T * (0.9 + 0.13 * k) + R.H(i + 9.1 * k));
    float2 c = 0.25 + 0.5 * float2(R.H(i + 1.3), R.H(i + 7.7)), d = frac(g) - c;
    float r = length(d) * s, w = r - t * 9.0;
    n += d / max(length(d), 1e-3) * sin(w * 2.4) * exp(-w * w * 0.55) * (1.0 - t) * step(r, 0.45 * s);
}
return normalize(float3(n * 0.16 * saturate(Rain), 1.0));
"""


SPREAD = (("Lamp *= 1.0 - saturate(Blackout) * (1.0 - smoothstep(210.0, 230.0, hd + (bj - 0.5) * 64.0));",
           "float br = 270.0 * saturate(Blackout) - 60.0;\nLamp *= 1.0 - (1.0 - smoothstep(br, br + 20.0, hd + (bj - 0.5) * 64.0));"),
          ("float off = saturate(Blackout) * (1.0 - smoothstep(210.0, 230.0, hd + (bj - 0.5) * 64.0));",
           "float br = 270.0 * saturate(Blackout) - 60.0;\nfloat off = 1.0 - smoothstep(br, br + 20.0, hd + (bj - 0.5) * 64.0);"))


def spread():
    """The power cut runs outwards from the hole as Blackout goes from 0 to 1; until Dec 22 every window within 220 m faded at once. The source
    lines are in td_ue_city.py and td_ue_fronts.py; this puts them into the materials that are there already."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    n = 0
    for folder in ("/Game/TheDrop/City/Materials", "/Game/TheDrop/City/Fronts", "/Game/TheDrop/Environment", "/Game/TheDrop/Materials"):
        for d in reg.get_assets_by_path(folder, recursive=True):
            if str(d.asset_class_path.asset_name) != "Material":
                continue
            m = d.get_asset()
            hit = False
            for e in mel.get_material_expressions(m):
                if not isinstance(e, unreal.MaterialExpressionCustom):
                    continue
                code = str(e.get_editor_property("code"))
                new = code.replace("\r\n", "\n")
                for a, b in SPREAD:
                    new = new.replace(a, b)
                if new != code.replace("\r\n", "\n"):
                    e.set_editor_property("code", new)
                    hit = True
            if hit:
                mel.recompile_material(m)
                eal.save_loaded_asset(m, False)
                n += 1
                log("the power cut spreads in " + str(d.package_name))
    log("%d materials changed" % n)


def rim():
    """td_ue_rim.py's materials, without running it; what they make goes into this level's own folder."""
    os.environ["TD_RIM_NO_RUN"] = "1"
    R = importlib.import_module("td_ue_rim")
    R.C["MAT_DIR"] = MATS
    return R


def rest(R, m, x, y):
    """The place a point of a skinned mesh had before anything moved, in cm: textures stay on their piece."""
    p = R.ex(m, unreal.MaterialExpressionPreSkinnedPosition, x - 250, y)
    v = R.ex(m, unreal.MaterialExpressionVertexInterpolator, x, y)
    R.link(p, v, "")
    return v


def asphalt(R):
    """The estate's asphalt (td_ue_rim.py) with its place taken from before the fall, and its paint."""
    ex, link = R.ex, R.link
    m = R.C["new_material"]("M_C_Asphalt")
    P = rest(R, m, -2600, 0)
    xy = ex(m, unreal.MaterialExpressionComponentMask, -2450, 0, r=True, g=True, b=False, a=False)
    link(P, xy, "")
    uv = ex(m, unreal.MaterialExpressionMultiply, -2300, 0, const_b=1.0 / 400.0)
    link(xy, uv, "A")
    s = R.Set(m, "T_HC_Asphalt", uv, -1900, -200)
    r = R.ROAD.road_stage(m, s.bc, s.orm, -1500, -300, "RGB", "G", P, uv)
    k = R.custom(m, PAINT_HLSL, "TD road paint", ("Base", "Rough", "P", "Cam"), ("OutRough",), -900, -300)
    link(r, k, "Base")
    link(r, k, "Rough", "OutRough")
    link(P, k, "P")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -1200, -80), k, "Cam")
    R.close(m, k, k, s.n, wet=(0.85, True), rough_out="OutRough")
    for e in mel.get_material_expressions(m):                       # the puddles stay on their piece as well
        if isinstance(e, unreal.MaterialExpressionCustom) and str(e.get_editor_property("description")) == "TD wet ground":
            link(P, e, "P")
    return m


def water(R):
    ex, link = R.ex, R.link
    m = R.C["new_material"]("M_C_Water")
    n = R.custom(m, WATER_HLSL, "TD rain rings", ("P", "T", "Rain"), (), -500, 200)
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 200), n, "P")
    link(ex(m, unreal.MaterialExpressionTime, -900, 300), n, "T")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 400, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Rain"), n, "Rain")
    return R.close(m, R.c3(m, (0.011, 0.009, 0.007), -500, -200), R.c1(m, 0.045, -500, 0), n, wet=None, normal_out="")


PUDDLE_HLSL = r"""
// where the water stands: an uneven round, thin at its edge. UV: the decal's square
struct TDPud
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDPud T;
float2 q = (UV - 0.5) * 2.0;
float2 X = P.xy;
float n = T.N(X / 58.0) * 0.55 + T.N(X / 21.0) * 0.28 + T.N(X / 7.0) * 0.12 + T.N(X / 2.2) * 0.05;
return smoothstep(0.0, 0.13, 0.93 - length(q) - (n - 0.42) * 1.25) * 0.93;
"""


def puddle(R):
    """Rain that stands on the road, laid over it as a decal: a dark mirror with rings."""
    ex, link = R.ex, R.link
    m = R.C["new_material"]("M_C_Puddle")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    P = ex(m, unreal.MaterialExpressionWorldPosition, -900, 200)
    a = R.custom(m, PUDDLE_HLSL, "TD puddle", ("UV", "P"), (), -500, 0, unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), a, "UV")
    link(P, a, "P")
    n = R.custom(m, WATER_HLSL, "TD rain rings", ("P", "T", "Rain"), (), -500, 300)
    link(P, n, "P")
    link(ex(m, unreal.MaterialExpressionTime, -900, 300), n, "T")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 400, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Rain"), n, "Rain")
    mel.connect_material_property(R.c3(m, (0.013, 0.011, 0.009), -500, -200), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(R.c1(m, 0.035, -500, -100), "", MP.MP_ROUGHNESS)
    mel.connect_material_property(n, "", MP.MP_NORMAL)
    mel.connect_material_property(a, "", MP.MP_OPACITY)
    mel.recompile_material(m)
    return m


def blink(R):
    """An indicator's lens: on and off, one and a half times a second, while its actor is shown."""
    ex, link = R.ex, R.link
    m = R.C["new_material"]("M_C_Blink")
    t = ex(m, unreal.MaterialExpressionTime, -900, 0)
    k = R.custom(m, "return float3(1.0, 0.33, 0.02) * 60.0 * smoothstep(0.02, 0.10, frac(T * 1.45)) * (1.0 - smoothstep(0.50, 0.60, frac(T * 1.45)));", "TD blink", ("T",), (), -500, 0)
    link(t, k, "T")
    mel.connect_material_property(R.c3(m, (0.35, 0.12, 0.02), -500, -200), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    f = R.C["new_material"]("M_C_BlinkLight")
    f.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    t = ex(f, unreal.MaterialExpressionTime, -900, 0)
    k = R.custom(f, "return smoothstep(0.02, 0.10, frac(T * 1.45)) * (1.0 - smoothstep(0.50, 0.60, frac(T * 1.45)));", "TD blink", ("T",), (), -500, 0, unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    link(t, k, "T")
    mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(f)
    eal.save_loaded_asset(f, False)


DUST_HLSL = r"""
// one cloud on its square: a soft lump of billows that turn over slowly. Its age comes from its size (Vc.b: the size at which it is gone,
// Unit cm at 1), so it fades in and thins out by itself. Vc.r: its own number, Vc.g: how thick it is
struct TDCloud
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float F(float2 p) { return N(p) * 0.50 + N(p * 2.03 + 7.1) * 0.27 + N(p * 4.1 + 3.3) * 0.15 + N(p * 8.3 + 1.7) * 0.08; }
};
TDCloud C;
float size = 0.5 * (length(ddx(P)) / max(length(ddx(UV)), 1e-6) + length(ddy(P)) / max(length(ddy(UV)), 1e-6));      // cm
float age = size / max(Vc.b * Unit, 1.0);
float2 X = UV * 2.6 + Vc.r * 61.0;
float2 w = float2(C.F(X * 0.9 + T * float2(0.05, -0.11)), C.F(X * 0.9 + 19.7 + T * float2(-0.07, -0.09)));
float2 at = X + (w - 0.5) * 1.9 + T * float2(0.02, -0.06);
float n = C.F(at), n2 = C.F(at + ToL * 0.23);                  // the billow's side that looks at the light thins out towards it
float r = length(UV - 0.5) * 2.0;
float a = saturate((1.02 - r - (0.62 - n) * 1.5) * 1.35);
a *= saturate((1.0 - r) * 3.5);
a *= smoothstep(0.06, 0.26, age) * (1.0 - smoothstep(0.72, 1.0, age)) * Vc.g * Thick;
Shade = lerp(0.42, 1.55, saturate(0.5 + (n - n2) * 2.6)) * lerp(0.80, 1.15, n);
return saturate(a * saturate((Depth - 25.0) / 140.0));
"""
DUST_FAR_HLSL = r"""
// Dust of earth, plaster and brick, 15 to 30 m across a cloud, seen from 150 m at night: dense, soft, dull. Each square is shaded as a round lump:
// Tu and Tv are its sides in the world, so that its top faces the sky wherever the square has turned to. Its age comes from its size, as in DUST_HLSL
struct TDCloud
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float G(float2 p) { return N(p) * 0.70 + N(p * 2.07 + 7.1) * 0.30; }
};
TDCloud C;
float2 ux = ddx(UV), uy = ddy(UV);
float3 px = ddx(P), py = ddy(P);
float det = ux.x * uy.y - uy.x * ux.y;
det = abs(det) < 1e-12 ? 1e-12 : det;
float3 Tu = (px * uy.y - py * ux.y) / det, Tv = (py * ux.x - px * uy.x) / det;
float size = max(length(Tu), 1.0);                               // cm
Tu /= size;
Tv /= max(length(Tv), 1.0);
float3 Nc = normalize(cross(Tu, Tv));
Nc *= dot(Nc, Cam - P) < 0.0 ? -1.0 : 1.0;
float age = size / max(Vc.b * Unit, 1.0);
float2 q = (UV - 0.5) * 2.0;
float2 X = UV * 2.0 + Vc.r * 61.0 + T * float2(0.025, -0.060);
X += (float2(C.N(X * 0.8 + 3.0), C.N(X * 0.8 + 23.7)) - 0.5) * 0.6;
float g = C.G(X), gx = C.G(X + float2(0.16, 0.0)) - g, gy = C.G(X + float2(0.0, 0.16)) - g;
float fine = C.N(X * 5.1 + 1.7) * 0.6 + C.N(X * 11.0) * 0.4;
float r = length(q);
float a = saturate((1.0 - r - (0.55 - g) * 0.9 - (0.5 - fine) * 0.16) * 2.7) * saturate((1.0 - r) * 3.0);
Alpha = saturate(a * smoothstep(0.06, 0.24, age) * (1.0 - smoothstep(0.74, 1.0, age)) * Vc.g * Thick);
float3 n = normalize(float3(q * 1.05 - float2(gx, gy) * 3.6, sqrt(saturate(1.05 - r * r)) + 0.12));
float3 W = normalize(Tu * n.x + Tv * n.y + Nc * n.z);
// the low cloud over the city from above; and, until their street is dark too, the lamps that stand round it, on its foot and its outer side only
float up = 0.5 + 0.5 * W.z, h = saturate((P.z - 100.0) / 4500.0);
float sky = lerp(0.14, 1.32, up * up) * lerp(0.72, 1.0, h) * lerp(0.80, 1.10, g) * lerp(0.94, 1.05, fine);
float2 off = (P.xy - float2(7900.0, -3000.0)) / 2800.0;
float d = length(off), burn = 1.0 - smoothstep(0.13, 0.84, Blackout);
float rim = pow(saturate(dot(W, normalize(float3(off / max(d, 0.01), -0.25))) * 0.6 + 0.4), 2.0) * exp(-max(P.z, 0.0) / 1300.0) * smoothstep(0.35, 1.1, d) * burn;
return float3(1.0, 0.83, 0.64) * Sky * sky + float3(1.0, 0.56, 0.26) * Lamp * rim;
"""


LID_HLSL = r"""
// the estate as it was where the hole is now, drawn from the place at rest (P, cm): roads, lawns, paths, the car park's bays; under the top, earth
struct TDLid
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    // inside a rectangle: how far from its edge (m)
    float In(float2 p, float x0, float x1, float y0, float y1) { return min(min(p.x - x0, x1 - p.x), min(p.y - y0, y1 - p.y)); }
};
TDLid L;
float2 q = float2(P.x, -P.y) / 100.0;                          // metres, east and north
float pix = max(length(P - Cam), 1.0) * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x) / 100.0;
float road = max(max(L.In(q, 58.2, 63.8, -1.0, 36.0), L.In(q, 10.2, 64.5, 33.7, 57.3)), max(L.In(q, 62.0, 106.0, 33.7, 39.2), max(L.In(q, -23.0, 108.0, 64.6, 70.0), L.In(q, -23.0, 129.0, -11.0, -3.0))));
float path = max(max(L.In(q, 78.4, 80.2, 12.4, 33.7), L.In(q, 104.0, 105.8, 0.0, 64.6)), max(L.In(q, 66.0, 106.0, 39.2, 41.0), max(L.In(q, -4.0, 57.0, 13.8, 15.5), L.In(q, 63.9, 65.7, -1.0, 33.7))));
float pave = max(L.In(q, -23.0, 129.0, -3.0, 0.0), L.In(q, -23.0, 129.0, -14.0, -11.0));
float n1 = L.N(q / 7.3), n2 = L.N(q / 2.1 + 5.0), n3 = L.N(q / 0.45 + 9.0);
float3 c = lerp(float3(0.014, 0.017, 0.007), float3(0.034, 0.033, 0.015), n1 * 0.6 + n2 * 0.4) * (0.75 + 0.5 * n3);      // winter grass
float r = 0.86;
float w = saturate(Wet);
float pa = saturate(max(path, pave) / (0.5 * pix) + 0.5);
c = lerp(c, float3(0.115, 0.108, 0.098) * (0.7 + 0.5 * n2) * lerp(1.0, 0.45, w), pa);
r = lerp(r, lerp(0.85, 0.50, w), pa);
float ro = saturate(road / (0.5 * pix) + 0.5);
float3 tar = float3(0.050, 0.049, 0.047) * (0.72 + 0.5 * n1) * (0.85 + 0.3 * n3) * lerp(1.0, 0.45, w);
// bays: white lines 2.4 m apart along both sides of the car park's last aisle; a broken line down the roads
float bay = step(0.0, L.In(q, 55.4, 60.8, 34.4, 53.8)) * saturate((0.06 - abs(frac((q.y - 34.4) / 2.4 + 0.5) - 0.5) * 2.4) / (0.5 * pix) + 0.5) * saturate(0.14 / pix);
float mid = max(step(0.0, L.In(q, 64.0, 104.0, 36.2, 36.8)) * saturate((0.05 - abs(q.y - 36.45)) / (0.5 * pix) + 0.5) * step(frac(q.x / 6.0), 0.5), step(0.0, L.In(q, -23.0, 129.0, -7.3, -6.7)) * saturate((0.05 - abs(q.y + 7.0)) / (0.5 * pix) + 0.5) * step(frac(q.x / 6.0), 0.66));
tar = lerp(tar, float3(0.30, 0.29, 0.26), max(bay, mid) * saturate(0.12 / pix) * 0.8);
c = lerp(c, tar, ro);
r = lerp(r, lerp(0.88, lerp(0.34, 0.10, saturate((n1 * 0.6 + n2 * 0.4 - 0.62) * 9.0) * saturate(Pud * 2.0)), w), ro);
float edge = saturate((0.10 - abs(road)) / (0.5 * pix) + 0.5) * saturate(0.2 / pix);
c = lerp(c, float3(0.10, 0.095, 0.088), edge * 0.7);          // kerbs
float d = -P.z / 100.0;                                        // under the top
if (d > 0.02)
{
    float l = d + (L.N(q / 3.1) - 0.5) * 0.7;
    float3 e = l < 0.35 ? float3(0.028, 0.026, 0.024) : (l < 1.3 ? float3(0.036, 0.024, 0.015) : (frac(l * 0.9) < 0.3 ? float3(0.050, 0.030, 0.017) : float3(0.082, 0.047, 0.024)));
    c = e * (0.6 + 0.8 * L.N(float2(q.x + q.y, d * 2.0) / 0.35));
    r = 0.80;
}
OutRough = r;
return c;
"""


def lid(R, name="M_C_Lid", still=False):
    ex, link = R.ex, R.link
    m = R.C["new_material"](name)
    k = R.custom(m, LID_HLSL, "TD estate from above", ("P", "Cam", "Wet", "Pud"), ("OutRough",), -500, 0)
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 0) if still else rest(R, m, -900, 0), k, "P")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -900, 120), k, "Cam")
    for i, (pin, name) in enumerate((("Wet", "Wetness"), ("Pud", "Puddles"))):
        link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 220 + 90 * i, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name=name), k, pin)
    return R.close(m, k, k, wet=None, rough_out="OutRough")


POOL_HLSL = r"""
// the light of one street lamp on the wet ground, as seen from high up: strongest under the lamp, soft to nothing at the card's edge
struct TDPool
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDPool T;
float r = saturate(length(UV - 0.5) * 2.0);
float a = pow(1.0 - r, 2.1) + 0.55 * exp(-r * r * 60.0);
return float3(1.0, 0.36, 0.075) * a * Glow * (0.65 + 0.7 * T.N(P.xy / 170.0));
"""


def pool(R):
    ex, link = R.ex, R.link
    m = R.C["new_material"]("M_C_Pool")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    k = R.custom(m, POOL_HLSL, "TD pool of light", ("UV", "P", "Glow"), (), -500, 0)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), k, "UV")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 120), k, "P")
    link(ex(m, unreal.MaterialExpressionScalarParameter, -900, 240, parameter_name="Glow", default_value=0.85), k, "Glow")
    fade = ex(m, unreal.MaterialExpressionDepthFade, -300, 200, fade_distance_default=60.0)
    mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(fade, "", MP.MP_OPACITY)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    mel.recompile_material(m)
    return m


def dust(R, name, unit, thick, far_):
    ex, link, custom = R.ex, R.link, R.custom
    F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    m = R.C["new_material"](name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    if far_:
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        k = custom(m, DUST_FAR_HLSL, "TD dust over the roofs", ("UV", "Vc", "P", "Cam", "T", "Unit", "Thick", "Blackout", "Lamp", "Sky"), ("Alpha",), -700, 0, F3)
        link(ex(m, unreal.MaterialExpressionCameraPositionWS, -1200, 180), k, "Cam")
        link(ex(m, unreal.MaterialExpressionCollectionParameter, -1200, 660, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Blackout"), k, "Blackout")
        link(ex(m, unreal.MaterialExpressionScalarParameter, -1200, 740, parameter_name="Lamp", default_value=0.12), k, "Lamp")
        link(ex(m, unreal.MaterialExpressionScalarParameter, -1200, 820, parameter_name="Sky", default_value=0.070), k, "Sky")
    else:
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
        k = custom(m, DUST_HLSL, "TD dust cloud", ("UV", "Vc", "P", "T", "Depth", "Unit", "Thick", "ToL"), ("Shade",), -700, 0, F1)
        # where the lamp above the road is, on the square (v grows downwards)
        link(ex(m, unreal.MaterialExpressionConstant2Vector, -1200, 660, r=-0.35, g=-0.90), k, "ToL")
        link(ex(m, unreal.MaterialExpressionPixelDepth, -1200, 420), k, "Depth")
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -1200, 0), k, "UV")
    link(ex(m, unreal.MaterialExpressionVertexColor, -1200, 100), k, "Vc")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -1200, 260), k, "P")
    link(ex(m, unreal.MaterialExpressionTime, -1200, 340), k, "T")
    link(R.c1(m, unit, -1200, 500), k, "Unit")
    link(ex(m, unreal.MaterialExpressionScalarParameter, -1200, 580, parameter_name="Thick", default_value=thick), k, "Thick")
    fade = ex(m, unreal.MaterialExpressionDepthFade, -300, 200, fade_distance_default=900.0 if far_ else 110.0)
    pin = "Opacity" if "Opacity" in [str(n) for n in mel.get_material_expression_input_names(fade)] else "InOpacity"
    link(k, fade, pin, "Alpha") if far_ else link(k, fade, pin)
    mel.connect_material_property(fade, "", MP.MP_OPACITY)
    if far_:
        mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    else:
        c = ex(m, unreal.MaterialExpressionMultiply, -300, -300)
        link(R.c3(m, (0.30, 0.262, 0.212), -700, -300), c, "A")
        link(k, c, "B", "Shade")
        mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
        mel.connect_material_property(R.c1(m, 1.0, -300, -100), "", MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    return m


REV = {"M_C_Dust": 2, "M_C_DustFar": 7, "M_C_Lid": 2, "M_C_Pool": 2}                                                            # raise a number to have that material made again


def materials():
    R = rim()
    make = {"M_C_Asphalt": lambda: asphalt(R), "M_C_Water": lambda: water(R),
            "M_C_Section": lambda: R.plain("M_C_Section", "T_Rim_Section", 1.0, False, vary=(0.70, 1.15), scale=0.004, uv0=True),
            "M_C_Kerb": lambda: R.plain("M_C_Kerb", "T_Rim_Flag", 1.6, False, tint=(0.74, 0.73, 0.71), wet=(0.6, False), vary=(0.62, 1.1), scale=0.02),
            "M_C_Flag": lambda: R.path("M_C_Flag", False), "M_C_Turf": lambda: R.grass("M_C_Turf", False),
            "M_C_Soil": lambda: R.plain("M_C_Soil", "T_Rim_Soil", 2.5, False),
            "M_C_Iron": lambda: R.solid("M_C_Iron", (0.028, 0.026, 0.025), (0.085, 0.052, 0.034), 0.58, 0.55, 0.09, (0.3, False)),
            "M_C_Cable": lambda: R.solid("M_C_Cable", (0.010, 0.010, 0.010), (0.022, 0.021, 0.020), 0.45, wet=(0.1, False)),
            "M_C_Crack": lambda: R.solid("M_C_Crack", (0.003, 0.003, 0.003), (0.007, 0.006, 0.005), 0.95),
            "M_C_Brick": lambda: R.solid("M_C_Brick", (0.150, 0.052, 0.033), (0.085, 0.045, 0.034), 0.86, scale=0.09, wet=(0.6, False)),
            "M_C_Stone": lambda: R.solid("M_C_Stone", (0.150, 0.130, 0.100), (0.080, 0.066, 0.050), 0.88, scale=0.06, wet=(0.5, False)),
            "M_C_Lid": lambda: lid(R), "M_C_LidStill": lambda: lid(R, "M_C_LidStill", True), "M_C_Pool": lambda: pool(R),
            "M_C_Dust": lambda: dust(R, "M_C_Dust", 1000.0, 0.62, False), "M_C_DustFar": lambda: dust(R, "M_C_DustFar", 10000.0, 1.0, True)}
    make["M_C_Puddle"] = lambda: puddle(R)
    for name, fn in make.items():
        path, rev = MATS + "/" + name, str(REV.get(name, 1))
        if eal.does_asset_exist(path) and (eal.get_metadata_tag(eal.load_asset(path), "TD_Rev") or "") == rev:
            continue
        m = fn()
        if name not in ("M_C_Puddle", "M_C_Pool", "M_C_LidStill"):
            mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
            mel.recompile_material(m)
        eal.set_metadata_tag(m, "TD_Rev", rev)
        eal.save_loaded_asset(m, False)
        log("made " + name)
    if not eal.does_asset_exist(MATS + "/M_C_BlinkLight"):
        blink(R)
        log("made M_C_Blink")


def fbx(path, name, skeleton=None):
    """A skeletal mesh with its skeleton, or (with a skeleton) the clip in the same file."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(world, "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    kind = unreal.FBXImportType.FBXIT_ANIMATION if skeleton else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", skeleton is None), ("import_as_skeletal", True),
                 ("import_animations", skeleton is not None), ("create_physics_asset", False), ("mesh_type_to_import", kind)) + ((("skeleton", skeleton),) if skeleton else ()):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("anim_sequence_import_data" if skeleton else "skeletal_mesh_import_data")
    for k, v in ((("convert_scene", True), ("convert_scene_unit", True), ("import_bone_tracks", True), ("remove_redundant_keys", False)) if skeleton else
                 (("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("import_morph_targets", False), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                  ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa: a renamed option must not stop the import
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    task = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", BASE), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world, "%s %s" % (CVAR, prev))
    return asset(BASE + "/" + name)


def poses(name, clip):
    """The clip's first frame must be the pose the mesh was made in; if it is turned or scaled, the mesh stands somewhere else and nobody sees it."""
    X, W = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD
    a, m = asset(BASE + "/" + clip), asset(BASE + "/" + name)
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property("optional_skeletal_mesh", m)
    p = X.get_anim_pose_at_time(a, 0.0, o)
    names = [str(n) for n in X.get_bone_names(p)]
    for n in names[:1] + names[1:2] + names[-1:]:
        t, r = X.get_bone_pose(p, n, W), X.get_ref_bone_pose(p, n, W)
        off = (t.translation - r.translation).length()
        if off > 1.0 or abs(t.scale3d.x - r.scale3d.x) > 1e-3 and "Dust" not in name and "Far" not in name:
            unreal.log_warning("%s %s %s: the clip begins %.1f cm from the place at rest, scale %.3f against %.3f" % (TAG, name, n, off, t.scale3d.x, r.scale3d.x))


def bring(name, clip, src):
    """Brings in <src>.fbx as the skeletal mesh name and the clip, and puts our materials on its slots."""
    path = os.path.join(EXPORT, src + ".fbx")
    stamp = "%d:%d" % (os.stat(path).st_size, int(os.stat(path).st_mtime))
    old = asset(BASE + "/" + name)
    if old is not None and asset(BASE + "/" + clip) is not None and eal.get_metadata_tag(old, "TD_SourceStamp") == stamp and not os.environ.get("TD_FORCE"):
        log("%s is up to date" % name)
        return
    m = fbx(path, name)
    if m is None:
        raise RuntimeError("could not import " + path)
    slots = []
    ms = list(m.get_editor_property("materials"))
    for s in ms:
        n = str(s.get_editor_property("material_slot_name"))
        mat = asset(MATS + "/" + n)
        if mat is not None:
            s.set_editor_property("material_interface", mat)
        slots.append((n, mat is not None))
    m.set_editor_property("materials", ms)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    try:                                                            # the pieces lie 60 m from the middle of the world: half-size texture coordinates would jump by centimetres
        b = sub.get_lod_build_settings(m, 0)
        b.set_editor_property("use_full_precision_u_vs", True)
        b.set_editor_property("recompute_normals", False)
        sub.set_lod_build_settings(m, 0, b)
    except Exception as e:  # noqa
        unreal.log_warning("%s build settings: %s" % (TAG, e))
    eal.set_metadata_tag(m, "TD_SourceStamp", stamp)
    for i in range(6):                                              # a big file: now and then another program still holds it
        if eal.save_loaded_asset(m, False):
            break
        log("could not save %s, try %d" % (name, i + 2))
        time.sleep(1.5)
    else:
        raise RuntimeError("could not save " + name)
    sk = m.get_editor_property("skeleton")
    eal.save_loaded_asset(sk, False)
    a = fbx(path, clip, sk)
    if not isinstance(a, unreal.AnimSequence):
        raise RuntimeError("no clip in %s: %s" % (path, a))
    eal.save_loaded_asset(a, False)
    b = m.get_bounds()
    log("%s: slots %s; middle %s, half size %s; %s %.2f s" % (name, slots, b.origin, b.box_extent, clip, a.get_play_length()))
    poses(name, clip)


ROAD_SET, FAR_SET = "Cut_RoadSet", "Cut_FarSet"      # everything of shot 3, everything of shot 5 (hidden until then): their grounds lie in the same place


def far_only(a):
    a.set_actor_hidden_in_game(LOOK != "far")
    return a


def skinned(name, clip, label, tags=()):
    """An actor that stands still in the clip's first frame until somebody plays it (TD_PLAY=<rate>: it plays by itself, for a look at it)."""
    a = put(unreal.SkeletalMeshActor, label, (0.0, 0.0, 0.0), folder="Collapse/Road", tags=tags)
    c = a.get_component_by_class(unreal.SkeletalMeshComponent)
    c.set_skinned_asset_and_update(asset(BASE + "/" + name))
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    d = c.get_editor_property("animation_data")
    rate = float(os.environ.get("TD_PLAY", "0"))
    for k, v in (("anim_to_play", asset(BASE + "/" + clip)), ("saved_looping", False), ("saved_playing", rate > 0.0), ("saved_position", 0.0), ("saved_play_rate", rate or 1.0)):
        d.set_editor_property(k, v)
    c.set_editor_property("animation_data", d)
    for k, v in (("bounds_scale", 3.0), ("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)):
        c.set_editor_property(k, v)
    c.set_collision_profile_name("NoCollision")
    return a, c


def ride(actor, comp, bone):
    actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actor.attach_to_component(comp, unreal.Name(bone), unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)


def road(glow):
    with open(os.path.join(EXPORT, "TD_Collapse_Road.json")) as fh:
        lay = json.load(fh)
    F = "Collapse/Road"
    a, c = skinned("SK_C_Road", "AS_C_RoadFall", "Cut_Road", ("Cut_Road", ROAD_SET))
    x, y, z = lay["lamp"]
    col = mesh(E.CM + "SM_City_Lamp", "Cut_RoadLamp", (x, y, z), 90.0, F, collide=False, tags=("Cut_RoadLamp", ROAD_SET))
    head = mesh("/Engine/BasicShapes/Cube", "Cut_RoadLamp_Glow", (x - 155.0, y, z + 751.0), 90.0, F, tags=("Cut_RoadLampLight", ROAD_SET), scale=(0.16, 0.42, 0.02), mats={0: glow}, collide=False)
    head.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("cast_shadow", False)
    li = light(unreal.SpotLight, "Cut_RoadLamp_Light", (x - 155.0, y, z + 742.0), (0.0, -90.0, 0.0), 1500.0, E.SODIUM, 3200.0, folder=F, outer=74.0, inner=42.0, size=10.0, haze=1.6, tags=("Cut_RoadLampLight", ROAD_SET))
    for k in (col, head, li):
        ride(k, c, "Lamp")
    x, y, z = lay["car"]
    car = mesh(E.CM + CAR, "Cut_RoadCar", (x, y, z), -90.0, F, collide=False, tags=("Cut_RoadCar", ROAD_SET))
    ride(car, c, "Car")
    b = car.get_component_by_class(unreal.StaticMeshComponent).static_mesh.get_bounding_box()
    log("%s: %s to %s" % (CAR, b.min, b.max))
    lf = asset(MATS + "/M_C_BlinkLight")
    for i, (u, v, w) in enumerate(((b.min.x + 14.0, b.min.y + 14.0, 78.0), (b.min.x + 14.0, b.max.y - 14.0, 78.0), (b.max.x - 16.0, b.min.y + 16.0, 66.0), (b.max.x - 16.0, b.max.y - 16.0, 66.0))):
        p = (x + v, y - u, z + w)                                   # the car's nose looks north: its x is -y here
        far = -26.0 if u < 0 else 26.0
        k = light(unreal.PointLight, "Cut_RoadAlarm_%d" % (i + 1), (p[0], p[1] - far, p[2]), (0.0, 0.0, 0.0), 26.0, (255, 118, 10), 520.0, folder=F, size=3.0, haze=2.0, shadows=False, tags=("Cut_RoadAlarm",))
        if lf is not None:
            k.get_component_by_class(unreal.LightComponent).set_editor_property("light_function_material", lf)
        ride(k, c, "Car")
    return a


PUDDLES = [((3085.0, 545.0), 12.0, 190.0, 105.0), ((2790.0, 415.0), -8.0, 150.0, 62.0)]      # middle, yaw, half length, half width: where the first shot looks


def street():
    """Shot 1: rain that stands on the crossing, and the one place where somebody could be waiting: the bus shelter with its light on."""
    F = "Collapse/Street"
    m = asset(MATS + "/M_C_Puddle")
    for i, ((x, y), yaw, a, b) in enumerate(PUDDLES):
        d = put(unreal.DecalActor, "Puddle_%d" % (i + 1), (x, y, 2.0), (0.0, -90.0, yaw), F)
        c = d.get_component_by_class(unreal.DecalComponent)
        c.set_editor_property("decal_size", unreal.Vector(14.0, b, a))
        c.set_decal_material(m)
    tube = E.glow_material("M_Edge_Flood", E.FLOOD, 90.0)
    t = mesh("/Engine/BasicShapes/Cube", "ShelterTube", (1350.0, 84.0, 223.0), 0.0, F, scale=(1.18, 0.05, 0.025), mats={0: tube}, collide=False)
    t.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("cast_shadow", False)
    light(unreal.SpotLight, "ShelterLight", (1350.0, 84.0, 219.0), (0.0, -90.0, 0.0), 210.0, (226, 240, 255), 900.0, folder=F, outer=80.0, inner=60.0, size=30.0, haze=0.8)


def clouds():
    a, c = skinned("SK_C_Dust", "AS_C_Dust", "Cut_Dust3", ("Cut_Dust3", ROAD_SET))
    c.set_editor_property("cast_shadow", False)
    a, c = skinned("SK_C_Far", "AS_C_Far", "Cut_Far_Dust", ("Cut_Far", FAR_SET))
    c.set_editor_property("cast_shadow", False)
    a.set_folder_path("Collapse/Roofs")
    far_only(a)


STILL = ((69.0, 112.0, -1.0, 62.0), (5.0, 69.0, 24.0, 62.0), (5.0, 48.0, 13.0, 24.0))      # metres east and north: round the third shot's own ground, over the hole


def backdrop(glow):
    """Shot 3: the estate goes on behind the road that goes, as whole as in shot 5. Nothing of it moves."""
    F, m = "Collapse/Road", asset(MATS + "/M_C_LidStill")
    for i, (x0, x1, y0, y1) in enumerate(STILL):
        p = mesh("/Engine/BasicShapes/Plane", "Still_Ground_%d" % (i + 1), (50.0 * (x0 + x1), -50.0 * (y0 + y1), 2.0), 0.0, F, tags=(ROAD_SET,), scale=(x1 - x0, y1 - y0, 1.0), mats={0: m}, collide=False)
        p.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("cast_shadow", False)
    with open(os.path.join(EXPORT, "TD_Collapse_Lid.json")) as fh:
        things = json.load(fh)["things"]
    k = 0
    for i, t in enumerate(things):
        (x, y, z), yaw = t["at"], t["yaw"]
        if t["kind"] == "block" or t.get("far") or 4800.0 < x < 6900.0 and y > -2400.0:
            continue
        k += 1
        mesh((PLANTS if t["kind"] == "tree" else E.CM) + t["mesh"], "Still_%s_%02d" % (t["kind"], i), (x, y, z), yaw, F, tags=(ROAD_SET,), collide=False)
        if t["kind"] == "lamp":
            r = math.radians(yaw)
            hx, hy = x - 155.0 * math.sin(r), y + 155.0 * math.cos(r)
            mesh("/Engine/BasicShapes/Cube", "Still_lamp_%02d_Glow" % i, (hx, hy, z + 751.0), yaw, F, tags=(ROAD_SET,), scale=(0.16, 0.42, 0.02), mats={0: glow}, collide=False)
            light(unreal.SpotLight, "Still_lamp_%02d_Light" % i, (hx, hy, z + 744.0), (0.0, -90.0, 0.0), 1300.0, E.SODIUM, 3200.0, folder=F, outer=72.0, inner=40.0, shadows=False, size=14.0, haze=1.0,
                  tags=(ROAD_SET,))
    log("behind the road: %d grounds, %d things" % (len(STILL), k))


SKY_CD = float(os.environ.get("TD_SKY", "36000"))        # candela, from 250 m up: about half a lux on the ground


def lid_set(glow):
    """Shot 5: the ground that lay over the hole, whole, with what stood on it, each thing on the plate it goes down with."""
    F = "Collapse/Roofs"
    a, c = skinned("SK_C_Lid", "AS_C_LidFall", "Cut_Far_Lid", ("Cut_Far", FAR_SET))
    a.set_folder_path(F)
    far_only(a)
    with open(os.path.join(EXPORT, "TD_Collapse_Lid.json")) as fh:
        things = json.load(fh)["things"]
    where = {"tree": PLANTS}
    n = {}
    for t in things:
        n[t["kind"]] = i = n.get(t["kind"], 0) + 1
        (x, y, z), yaw, label = t["at"], t["yaw"], "Lid_%s_%02d" % (t["kind"], i)
        own = [mesh(where.get(t["kind"], E.CM) + t["mesh"], label, (x, y, z), yaw, F, tags=(FAR_SET,), collide=False)]
        if t["kind"] == "block":
            own += [mesh(p, "%s_%s" % (label, k), (x, y, z), yaw, F, tags=(FAR_SET,), collide=False)
                    for k, p in (("Front", FRONTS + "SM_Front_Flats6_B"), ("Dirt", FRONTS + "SM_Front_Flats6_B_Dirt"), ("Roof", ROOFS + "SM_Roof_Set_Flats6"))]
        if t["kind"] == "lamp":
            r = math.radians(yaw)
            hx, hy = x - 155.0 * math.sin(r), y + 155.0 * math.cos(r)
            lit = ("Cut_Lamp_Lid", FAR_SET)                         # they go down burning
            g = mesh("/Engine/BasicShapes/Sphere", label + "_Glow", (hx, hy, z + 755.0), yaw, F, tags=lit, scale=0.42, mats={0: glow}, collide=False)
            card = mesh("/Engine/BasicShapes/Plane", label + "_Pool", (hx, hy, z + 14.0), 0.0, F, tags=lit, scale=(15.0, 15.0, 1.0), mats={0: asset(MATS + "/M_C_Pool")}, collide=False)
            for o in (g, card):
                o.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("cast_shadow", False)
            own += [g, card, light(unreal.SpotLight, label + "_Light", (hx, hy, z + 744.0), (0.0, -90.0, 0.0), 1300.0, E.SODIUM, 3200.0, folder=F, outer=72.0, inner=40.0, shadows=False, size=14.0, haze=1.0,
                             tags=lit)]
        for o in own:
            if o is None:
                unreal.log_warning("%s missing: %s" % (TAG, t["mesh"]))
                continue
            ride(o, c, t["bone"])
            far_only(o)
    # the clouds over a city at night are never black: weak and cold, from above and behind the camera's left, so that what tips over is seen after its lamps are out
    at, to = unreal.Vector(12500.0, 4500.0, 24000.0), unreal.Vector(8300.0, -2400.0, 0.0)
    k = light(unreal.SpotLight, "Lid_NightSky", (at.x, at.y, at.z), (0.0, 0.0, 0.0), SKY_CD, (176, 204, 255), 90000.0, folder=F, outer=50.0, inner=30.0, shadows=False, size=2000.0, haze=0.0, tags=(FAR_SET,))
    k.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(at, to), False)
    far_only(k)
    log("on the lid: %s" % n)


def probe():
    """What stands in the city's level, for choosing what to hide: a list in review/q (never committed)."""
    rows = []
    for a in eas.get_all_level_actors():
        if E.mine(a):
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is None:
                continue
            o, e = a.get_actor_bounds(False)
            n = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1
            rows.append([a.get_actor_label(), str(a.get_folder_path()), m.get_name(), n, [round(v) for v in (o.x, o.y, o.z)], [round(v) for v in (e.x, e.y, e.z)],
                         [str(s.get_name()) if s else "" for s in c.get_materials()]])
    with open(os.path.join(ROOT, "review", "q", "street_probe.json"), "w") as fh:
        json.dump(rows, fh)
    log("probe: %d rows" % len(rows))


def only_assets():
    if not eal.does_directory_exist(MATS):
        eal.make_directory(MATS)
    materials()
    want = os.environ.get("TD_ASSETS", "Road,Dust,Far,Lid").split(",")
    for name, clip in (("Road", "AS_C_RoadFall"), ("Dust", "AS_C_Dust"), ("Far", "AS_C_Far"), ("Lid", "AS_C_LidFall")):
        if name in want:
            bring("SK_C_" + name, clip, "SK_C_" + name)


def main():
    if os.environ.get("TD_ONLY") == "spread":
        spread()
        return
    if os.environ.get("TD_ONLY") == "assets":                       # no level is opened: this may run beside somebody else's job
        only_assets()
        return
    E.open_level()
    glow = E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0)
    E.night(glow)                                       # the sky's glow, the haze and the eye; its lamps are the ones after the fall, so they go again
    eas.destroy_actors([a for a in eas.get_all_level_actors() if E.mine(a) and (a.get_actor_label() == "StreetLamps_Lit" or a.get_actor_label().startswith("Sodium_"))])
    eye()
    lamps(glow)
    columns()
    street()
    weather()
    if asset(BASE + "/SK_C_Road") is not None:
        road(glow)
        clouds()
        backdrop(glow)
        lid_set(glow)
    put(unreal.PlayerStart, "PlayerStart_Collapse", (3600.0, 160.0, 110.0), folder="Collapse/Gameplay")
    if os.environ.get("TD_ONLY") == "probe":
        probe()
    mine = [a for a in eas.get_all_level_actors() if E.mine(a) and MARK in [str(t) for t in a.tags]]
    if LOOK == "far":
        for a in mine:
            if ROAD_SET in [str(t) for t in a.tags]:
                a.set_actor_hidden_in_game(True)
    log("%d actors; saved %s" % (len(mine), les.save_current_level()))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
