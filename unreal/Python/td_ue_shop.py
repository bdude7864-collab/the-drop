"""THE DROP - Mr Okafor's corner shop in the engine: textures, materials and meshes, and a function that stands the whole of it in a level.

  /Game/TheDrop/Environment/Shop/{Meshes,Materials,Textures}      from export/shop (blender/td_shop.py says what is made how)

For the mission's level script:
    import td_ue_shop as shop
    T = shop.frame(unreal.Vector(...), unreal.Rotator(...))        # where the frame's origin stands (cm): the shop's floor at the inner face of its front wall, X into the shop
    actors = shop.place(T, "M17", "Shop")                          # name -> actor; what an earlier place() put there under the same mark is taken away first
Any T(x, y, z, roll, pitch, yaw) will do that takes the frame's metres (Y to the left) and Unreal's own angles for the frame with its Y turned round, and returns (location, rotation).

Actor tags: every actor has the mark. What the mission moves is one movable actor each, tagged Shop_<name>: Shutter, Bell, Freezer, FreezerLid, Frozen_Peas, Frozen_Fish, Frozen_Ice, Frozen_Lamb, Hatch, LostBox, Phone, Handset, PhoneCord, Ledger, Crate_A, Crate_B, Jar_Mint, JarGlass_Mint, Float_00 to Float_44. Lights: Shop_Light_<name>. Goods: Shop_Goods, one ATDInstancedSet.

The water: every material of the shop knows the height of the two waters from MPC_Shop (Water: x the shop's, y the cellar's, both world Z in cm; Floor: the shop's floor as a plane; Front: its front wall as a plane, what lies before it
gets wet by the rain, MPC_TD_Weather's Wetness) and makes itself wet, dark and dirty by it.
place() sets both from the frame. Whoever lets the water rise sets Water there too (a Material Parameter Collection can be set while the game runs).

Steps, by the environment variable TD_SHOP (default "assets"):
  assets      textures, materials, meshes that are newer than their assets (TD_SHOP_FORCE=tex,mats,meshes or all does them again; TD_SHOP_ONLY=Freezer,... only these meshes)
  dev         builds /Game/TheDrop/Maps/Dev/L_Dev_Shop: the shop with its 7 degrees, two sheets of water, night
  tidy        deletes the shop's meshes and materials that this version no longer has and nothing refers to
  look        pictures of the dev level (TD_SHOP_VIEWS=door,counter,... ; TD_SHOP_LAMP=1 a head lamp; TD_SHOP_LIFT=1.25 the shutter up; TD_SHOP_LID=78 the freezer open;
              TD_SHOP_HATCH=104 the freezer gone and the hatch open; TD_SHOP_RING=1 the telephone rings; TD_SHOP_BIAS=-0.3 the exposure;
              TD_SHOP_LEVEL=/Game/... another level that has the shop, only looked at) to review/q/shop_<view>.png

  q.ue("unreal/Python/td_ue_shop.py", tag="[TD shop]", who="shop", env={"TD_SHOP": "assets,dev,look"}, level=True, timeout=1500)
"""
import json
import math
import os
import sys
import time
import traceback

import unreal

os.environ["TD_ROOMS_NO_RUN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_ue_rooms as H  # noqa: E402  (its helpers for materials and imports)
sys.path.insert(0, os.path.join(H.ROOT, "blender", "shop"))
import td_shop_data as D  # noqa: E402  (plain data)

TAG = "[TD shop]"
SRC = os.path.join(H.ROOT, "export", "shop")
DEST = "/Game/TheDrop/Environment/Shop"
TEX, MATS, MESH = DEST + "/Textures", DEST + "/Materials", DEST + "/Meshes"
MPC = DEST + "/MPC_Shop"
DEV = "/Game/TheDrop/Maps/Dev/L_Dev_Shop"
eal, mel, MP, tools = H.eal, H.mel, H.MP, H.tools
STEPS = [s for s in os.environ.get("TD_SHOP", "assets").split(",") if s]
FORCE = os.environ.get("TD_SHOP_FORCE", "").split(",")
ONLY = [s for s in os.environ.get("TD_SHOP_ONLY", "").split(",") if s]
WATER, WATER_CELLAR = (0.60, 0.60 / 4.3), (-2.45 + 0.45 + 3.6 * 0.45 / 3.7, 0.45 / 3.7)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_warning("%s %s" % (TAG, m))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name(), k, str(e).splitlines()[0][:160]))


def disk(path):
    return H.disk(path)


# ------------------------------------------------------------------ textures
def textures():
    src = os.path.join(SRC, "tex")
    todo = []
    for fn in sorted(os.listdir(src)):
        name, end = os.path.splitext(fn)
        if end != ".png" or not name.startswith("T_Shop_"):
            continue
        if not {"tex", "all"} & set(FORCE) and not H.stale(TEX + "/" + name, os.path.join(src, fn)):
            continue
        t = unreal.AssetImportTask()
        props(t, filename=os.path.join(src, fn), destination_path=TEX, destination_name=name, automated=True, replace_existing=True, save=False)
        todo.append(t)
    if todo:
        tools.import_asset_tasks(todo)
    CS = unreal.TextureCompressionSettings
    for t in todo:
        name = str(t.destination_name)
        tx = eal.load_asset(TEX + "/" + name)
        if tx is None:
            unreal.log_error("%s FAILED: texture %s" % (TAG, name))
            continue
        if name.endswith("_N"):
            props(tx, srgb=False, compression_settings=CS.TC_NORMALMAP, flip_green_channel=False)          # they come as DirectX already
        else:
            props(tx, srgb=True, compression_settings=CS.TC_DEFAULT)
        if name in ("T_Shop_Signs_BC", "T_Shop_Goods_BC"):                    # many small things to be read, all out of one picture: it is there at once and whole
            props(tx, never_stream=True)
        eal.save_loaded_asset(tx, False)
    log("%d textures" % len(todo))


def texture(key, end):
    if key.startswith("Shop:"):
        p = "%s/T_Shop_%s_%s" % (TEX, key[5:], end)
    elif key.startswith("HC:"):
        p = "/Game/TheDrop/Textures/HC/T_HC_%s_%s" % (key[3:], end)
    else:
        p = "%s/T_Home_%s_%s" % (H.TEX, key, end)
    t = eal.load_asset(p) if eal.does_asset_exist(p) else None
    if t is None:
        warn("no texture " + p)
    return t


# ------------------------------------------------------------------ materials
WET = r"""
// The two waters. Floor: the shop's floor as a plane (its normal, and how far it lies from the origin), so that dot(P, Floor.xyz) + Floor.w is the height over it in cm.
// Water: world Z of the shop's water and of the cellar's; z how much of the old tide lines shows; w nothing. P: this place, cm.
float hs = dot(P, Floor.xyz) + Floor.w;
float level = hs > -14.0 ? Water.x : Water.y;
float rag = (Gr.r - 0.45) * 9.0 + (G2.r - 0.45) * 4.0 + (Gr.b - 0.5) * 1.5;
float over = P.z - level;                                                 // cm over the water
float under = saturate(-over * 0.6);
float soak = saturate((3.0 + 13.0 * Drink + rag - over) * 0.30);           // it climbs into wood and card, and wets the rest by its lapping
float film = saturate((2.5 + rag * 0.35 - over) * 0.8);                    // where it still runs off
float tide = exp(-pow((over - 9.0 - 14.0 * Drink - rag * 0.7) / 1.6, 2.0)) * 0.75 + exp(-pow((over - 27.0 - rag * 0.5) / 1.0, 2.0)) * 0.40;
tide *= Water.z * step(0.0, over) * saturate((G2.r * 0.7 + Gr.r * 0.5 - 0.42) * 3.0);
"""

THING_HLSL = r"""
// THE DROP - the things in Mr Okafor's shop. Vc: r how open the spot is to the air, g an edge that rubs, b a number per part, a one minus rust, rot or damp.
// Gr: r broad stains, g runs, b speckle; G2 the same mask finer. P1: texture strength, roughness, metal, edge wear. P2: grime, dust, normal, paint (1: TexA is paint on bare wood).
// P3: how thirsty the stuff is, rime, -, -. TexA otherwise says how dull the picture is at this spot, 0.5 as a whole.
float Drink = P3.x;
""" + WET + r"""
// Front is the plane of the front wall, so that dot(P, Front.xyz) + Front.w is how far into the shop a place lies, in cm; before it, behind the house and on its roof one is outside
float deep = dot(P, Front.xyz) + Front.w;
float outside = saturate(max(max(-3.0 - deep, deep - 806.0), hs - 268.0) * 0.5);
float3 tint = lerp(Tint, Tint2, saturate(Rnd * 1.3 - 0.15));
float shade = 1.0 + (Vc.b - 0.5) * 0.14;
float paint = lerp(1.0, saturate(TexA * 1.15 - 0.05), P2.w);
float3 seen = lerp(float3(1.0, 1.0, 1.0), Tex, P1.x);
float3 base = lerp(Tex * float3(0.80, 0.74, 0.66), seen * tint, paint) * shade;
float ao = saturate((1.0 - Vc.r) * 1.5 * P2.x);
float dirt = saturate(ao + (Gr.r - 0.45) * 0.50 * P2.x + (Gr.g - 0.62) * 0.55 * P2.x * saturate(1.0 - abs(Nz) * 2.0));
base = lerp(base, base * float3(0.30, 0.24, 0.17), dirt);
// chips along the edges, each a finger's breadth wide, with a broken outline
float e = Vc.g * saturate((G2.r * 0.72 + Gr.b * 0.28 - (0.96 - 0.38 * P1.w)) * 9.0) * step(0.01, P1.w) * min(1.0, 0.45 + P1.w);
base = lerp(base, Edge, e);
// steel rusts: a brown bloom, then the scab, light at its rim and nearly black in its middle. Paint on wood does not rust: it lets go along the grain, and grey wood looks out
float wood = step(0.5, P2.w);
float r0 = 1.0 - Vc.a, some = saturate(r0 * 6.0 - 0.10);
float k = r0 * lerp(1.10, 0.92, wood) - 0.36 + some * lerp((Gr.r - 0.45) * 0.85 + (G2.r - 0.45) * 0.55 + (Gr.b - 0.5) * 0.24, (Gr.g - 0.5) * 0.95 + (G2.r - 0.45) * 0.50 + (Gr.b - 0.5) * 0.12, wood);
float bloom = saturate(k * 2.2) * 0.75, scab = saturate((k - 0.20) * lerp(8.0, 16.0, wood));
float3 ox = Rot * lerp(2.0, 0.55, saturate((k - 0.18) * 1.8)) * (0.42 + 0.78 * G2.r + 0.42 * Gr.b);
float3 bare = float3(0.128, 0.108, 0.085) * (0.45 + 0.95 * Gr.g) * (0.75 + 0.5 * G2.r);
base = lerp(base, base * lerp(lerp(float3(1.0, 1.0, 1.0), Rot * 3.4, 0.75), float3(0.66, 0.62, 0.55), wood), bloom);
base = lerp(base, float3(0.30, 0.285, 0.24), wood * saturate(1.0 - abs(k - 0.19) * 26.0) * 0.55);        // the undercoat along the rim
base = lerp(base, lerp(ox, bare, wood), scab);
// the plaster dust of the fall on what faces up, indoors
float film0 = 0.58 + (Gr.r - 0.45) * 0.18 + (G2.r - 0.45) * 0.15 + (Gr.b - 0.5) * 0.24 + (G2.b - 0.5) * 0.16;
float upward = saturate((Nz - 0.35) * 1.7) * P2.y * (1.0 - soak) * (1.0 - 0.8 * outside);
float dust = saturate(upward * saturate(film0));
base = lerp(base, float3(0.40, 0.37, 0.32), dust);
// rime, in the freezer: on what faces up, in the creases, in ferns over the rest
float rime = P3.y * saturate(saturate(Nz * 0.9) * 0.75 + (1.0 - Vc.r) * 0.9 + (G2.r - 0.40) * 1.7 + (Gr.b - 0.5) * 0.5);
base = lerp(base, float3(0.66, 0.71, 0.75), rime * 0.86);
float vary = (TexA > 0.985 || P2.w > 0.5 ? 0.0 : (TexA - 0.5) * 0.70) + (Gr.g - 0.5) * 0.18 + (G2.r - 0.45) * 0.10;
float rough = P1.y + max(vary, -0.13) + dirt * 0.14;
rough = lerp(0.86, rough, paint);
rough = lerp(rough, max(rough, 0.70), saturate(Gr.r * 1.2 - 0.22) * 0.55);
rough = lerp(lerp(lerp(rough, 0.92, scab), 0.95, dust), 0.74, rime);
float metal = P1.z * (1.0 - scab) * (1.0 - dust) * (1.0 - 0.6 * dirt) * (1.0 - rime);
// rain, on what stands in the street or on the roof
float rain = outside * saturate(Wet) * saturate(0.34 + 0.66 * saturate(Nz) + (Gr.g - 0.45) * 0.55 + (G2.r - 0.45) * 0.30);
base *= lerp(1.0, lerp(0.86, 0.56, Drink), rain);
rough = lerp(rough, lerp(0.14, 0.40, Drink), rain * 0.85);
// water
base = lerp(base, float3(0.105, 0.080, 0.052), saturate(tide) * 0.70);
base *= lerp(1.0, lerp(0.86, 0.50, Drink), soak);
base = lerp(base, base * float3(0.78, 0.74, 0.60) + float3(0.012, 0.010, 0.006), under * 0.8);
rough = lerp(rough, lerp(rough * 0.80, 0.34, 1.0 - Drink * 0.6), soak * 0.8);
rough = lerp(rough, 0.10, film * 0.85);
OutRough = clamp(rough, 0.04, 1.0);
OutMetal = metal;
OutFlat = P2.z * (1.0 - 0.6 * dust) * (1.0 - 0.5 * film);
OutSpec = 0.5 * lerp(1.0, 0.35, dirt * 0.6) * lerp(1.0, 0.6, 1.0 - Vc.r);
return base;
"""

LINING_HLSL = r"""
// THE DROP - the shop's walls, floors and ceilings. Vc: r a place that stayed fresh, g soot and grime, b damp, a how open the spot is. Wear: x worn away, y (stored upside down) dust.
float Drink = P1.z;
""" + WET + r"""
float3 t = Tex * Tint;
float3 old = t * Fade * 0.88;
float3 base = lerp(old, t * float3(1.05, 1.04, 1.02), saturate(Vc.r));
float soot = saturate(Vc.g * (0.45 + Gr.r) + (Gr.g - 0.62) * 0.14 + (G2.r - 0.45) * 0.12);
base = lerp(base, base * float3(0.20, 0.165, 0.13), soot);
float d0 = Vc.b + (Gr.r - 0.5) * 0.5 * step(0.02, Vc.b);
float wet = saturate((d0 - 0.42) * 9.0);
float ring = saturate(1.0 - abs(d0 - 0.46) * 13.0) * step(0.02, Vc.b);
base = lerp(base, base * float3(0.70, 0.60, 0.44), wet);
base = lerp(base, float3(0.16, 0.095, 0.045), ring * 0.62);
float k0 = Wear.x + (Gr.r - 0.5) * 0.9 + (G2.b - 0.5) * 0.35;
float torn = saturate((k0 - 0.62) * 16.0);
float lip = saturate(1.0 - abs(k0 - 0.62) * 22.0) * step(0.01, Wear.x);
torn *= step(0.01, Wear.x);
base = lerp(base, Raw * float3(0.60, 0.53, 0.44), torn);
base = lerp(base, float3(0.50, 0.46, 0.39), lip * 0.5);
float shut = 1.0 - Vc.a;
base *= lerp(1.0, 0.42, saturate(shut * 1.25));
float vary = (TexA > 0.985 ? 0.0 : (TexA - 0.5) * 0.85) + (Gr.g - 0.5) * 0.14 + (G2.r - 0.45) * 0.10;
float rough = P1.x + max(vary, -0.16);
rough = lerp(rough, max(rough, 0.78), saturate(Gr.r * 1.2 - 0.22) * 0.45);
rough = lerp(rough, 0.94, max(torn, soot * 0.45));
base = lerp(base, float3(0.105, 0.080, 0.052), saturate(tide) * 0.72);
base *= lerp(1.0, lerp(0.80, 0.50, Drink), soak);
base = lerp(base, base * float3(0.78, 0.74, 0.60) + float3(0.012, 0.010, 0.006), under * 0.8);
rough = lerp(rough, 0.42, soak * 0.75);
rough = lerp(rough, 0.09, film * 0.88);
OutRough = clamp(rough, 0.04, 1.0);
OutFlat = P1.y * (1.0 - 0.6 * film);
OutSpec = 0.5 * lerp(1.0, 0.4, saturate(soot + shut * 0.8));
return base;
"""

BRICK_HLSL = r"""
// THE DROP - the brick of the house over the shop: the bricks of the terraces opposite (BM: r tone inside a brick, g mortar, b a number per brick), laid by this wall's own metres, with
// less between one brick and the next, a thin light grid of mortar, and dirt that is metres wide: clouds, dark under the gutter and at the foot.
// Vc: g dirt the mesh knows of (0.25 is none), b how much of a gutter hangs over this wall, a how open the spot is. G1, G2: r clouds of about 4 and 2.5 m.
float z = (dot(P, Floor.xyz) + Floor.w) * 0.01;                                // metres over the shop's floor
float cloud = smoothstep(0.12, 0.88, G1.r * 0.62 + G2.r * 0.38);
float number = frac(BM.b * 7.31 + floor(G2.r * 3.0) * 0.37);
float3 br = lerp(BrickA, BrickB, 0.25 + 0.5 * BM.b) * (0.70 + 0.60 * BM.r) * (number > 0.94 ? 0.72 : 1.0);
float3 c = lerp(br, Mortar.rgb * (0.62 + 0.72 * BM.r), BM.g * 0.92);
float foot = exp(-max(z + 0.15, 0.0) / 0.70), eaves = exp(-abs(7.05 - z) / 1.10) * saturate(Vc.b);
float soot = Mortar.a + 0.46 * cloud + 0.70 * eaves * (0.6 + 0.5 * cloud) + 0.60 * foot * (0.5 + 0.7 * cloud) + max(Vc.g - 0.25, 0.0) * 0.55;
c = lerp(c, c * 0.27 + float3(0.0085, 0.0080, 0.0072), saturate(soot));           // soot takes the colour out as well
float moss = saturate(1.0 - (z + 0.2) / 0.75 + (cloud - 0.5) * 0.9);
c = lerp(c, float3(0.030, 0.040, 0.019), moss * 0.40);
float salt = (z - 1.05 - 0.7 * (G2.r - 0.5)) / 0.20;
c = lerp(c, float3(0.40, 0.385, 0.35), exp(-salt * salt) * 0.10 * (0.4 + 0.8 * BM.r));
c *= lerp(0.42, 1.0, Vc.a);
// rain, as on the houses opposite, and the water that stands at its foot
float over = P.z - Water.x;
float soak = saturate((26.0 + 30.0 * (G2.r - 0.5) - over) / 22.0), film = saturate((3.0 - over) * 0.5);
float w = max(saturate(Wet) * saturate(0.60 + 0.4 * exp(-max(z, 0.0) * 0.9)), soak);
c *= lerp(1.0, 0.55, w);
OutRough = lerp(lerp(0.92, 0.38, w * 0.75), 0.12, film * 0.8);
OutFlat = 1.0 - 0.6 * film;
OutSpec = 0.35;
return c;
"""

FLICKER_HLSL = r"""
// A tube that has had its day: on, with a tremble, and every few seconds it stumbles.
float t = Time;
float beat = frac(sin(floor(t * 11.0) * 12.9898) * 43758.5453);
float bout = smoothstep(0.80, 0.86, frac(sin(floor(t * 0.37) * 78.233) * 9631.77)) + smoothstep(0.93, 0.95, frac(t * 0.137));
float hum = 0.94 + 0.06 * sin(t * 71.0) * sin(t * 13.0);
return saturate(hum * (1.0 - saturate(bout) * step(0.42, beat) * 0.93));
"""


def collection():
    c = eal.load_asset(MPC) if eal.does_asset_exist(MPC) else tools.create_asset("MPC_Shop", DEST, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    ps = list(c.get_editor_property("vector_parameters"))
    known = {str(p.get_editor_property("parameter_name")) for p in ps}
    if len(known) == 3:
        return c
    for n, v in (("Floor", (0.0, 0.0, 1.0, 0.0)), ("Water", (-100000.0, -100000.0, 1.0, 0.0)), ("Front", (0.0, 0.0, 0.0, 100.0))):
        if n in known:
            continue
        p = unreal.CollectionVectorParameter()
        p.set_editor_property("parameter_name", n)
        p.set_editor_property("default_value", unreal.LinearColor(*v))
        ps.append(p)
    c.set_editor_property("vector_parameters", ps)
    eal.save_loaded_asset(c, False)
    return c


def flood(T, save=True):
    """Tells the materials where the shop's floor and its two waters lie."""
    def z(x, up):
        return T(x, 0.0, up, 0.0, 0.0, 0.0)[0]
    o, up, deep = z(0.0, 0.0), z(0.0, 1.0), z(1.0, 0.0)
    n, f = [unreal.Vector((q.x - o.x) / 100.0, (q.y - o.y) / 100.0, (q.z - o.z) / 100.0) for q in (up, deep)]
    d, e = [-(q.x * o.x + q.y * o.y + q.z * o.z) for q in (n, f)]
    x0 = (0.0, WATER[0]), (0.0, WATER_CELLAR[0])
    w = [z(x, h).z for x, h in x0]
    c = collection()
    ps = list(c.get_editor_property("vector_parameters"))
    for p in ps:
        k = str(p.get_editor_property("parameter_name"))
        if k == "Floor":
            p.set_editor_property("default_value", unreal.LinearColor(n.x, n.y, n.z, d))
        elif k == "Front":
            p.set_editor_property("default_value", unreal.LinearColor(f.x, f.y, f.z, e))
        elif k == "Water":
            p.set_editor_property("default_value", unreal.LinearColor(w[0], w[1], 1.0, 0.0))
    c.set_editor_property("vector_parameters", ps)
    if save:
        eal.save_loaded_asset(c, False)
    log("water at %.1f and %.1f cm" % tuple(w))
    return w


def fresh(name, cls=None, factory=None):
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())


def custom(m, code, inputs, outs, kind=3, x=-300, name="TD shop"):
    CT = unreal.CustomMaterialOutputType
    F = {1: CT.CMOT_FLOAT1, 2: CT.CMOT_FLOAT2, 3: CT.CMOT_FLOAT3, 4: CT.CMOT_FLOAT4}
    c = H.ex(m, unreal.MaterialExpressionCustom, x, 0, code=code, output_type=F[kind], description=name)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    ao = []
    for n, k in outs:
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", n)
        o.set_editor_property("output_type", F[k])
        ao.append(o)
    c.set_editor_property("additional_outputs", ao)
    return c


def common(m, c, g, g2):
    """The place, the waters and the two masks into the shader."""
    H.link(g, c, "Gr", "RGB")
    H.link(g2, c, "G2", "RGB")
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -1450, 1500), c, "P")
    col = collection()
    for i, n in enumerate(("Floor", "Water")):
        p = H.ex(m, unreal.MaterialExpressionCollectionParameter, -1100, 1600 + 120 * i, collection=col, parameter_name=n)
        H.link(p, c, n)


def wetness(m):
    """How wet the rain has made the city (TD_Weather sets it)."""
    sky = "/Game/TheDrop/Materials/MPC_TD_Weather"
    if eal.does_asset_exist(sky):
        return H.ex(m, unreal.MaterialExpressionCollectionParameter, -1100, 1960, collection=eal.load_asset(sky), parameter_name="Wetness")
    return H.ex(m, unreal.MaterialExpressionConstant, -1100, 1960, r=0.0)


def rgba(m, c, pin, y):
    """All four channels of the vertex colour."""
    v = H.ex(m, unreal.MaterialExpressionVertexColor, -1450, y)
    a = H.ex(m, unreal.MaterialExpressionAppendVector, -1200, y)
    if not mel.connect_material_expressions(v, "", a, "A"):
        warn("vertex colour")
    mel.connect_material_expressions(v, "A", a, "B")
    H.link(a, c, pin)


def finish(m):
    props(m, used_with_instanced_static_meshes=True, used_with_nanite=True)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


def masters():
    base, nrm = eal.load_asset(H.TEX + "/T_Home_Paint_BC"), eal.load_asset(H.TEX + "/T_Home_Weave_N")
    grunge, raw = eal.load_asset(H.TEX + "/T_Home_Ph_Grunge_M"), eal.load_asset(H.TEX + "/T_Home_Ph_Plaster_BC")
    # things
    m = fresh("M_Shop_Surface")
    tile = H.vec(m, "Tile", (1.0, 1.0, 0.0, 0.0), -700)
    uv = H.tiled(m, tile, -700)
    t, n = H.sampler(m, uv, "BC", base, H.COLOR, -700), H.sampler(m, uv, "N", nrm, H.NORMAL, -450)
    # the grime does not follow the pictures' UVs (an atlas has no metres): it is laid on from the world's three sides, and shifted for each instance
    rnd = H.ex(m, unreal.MaterialExpressionPerInstanceRandom, -2300, 200)
    lp, vn = H.ex(m, unreal.MaterialExpressionLocalPosition, -2300, -200), H.ex(m, unreal.MaterialExpressionVertexNormalWS, -2300, 60)
    ln = H.ex(m, unreal.MaterialExpressionTransform, -2150, 60, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    H.link(vn, ln, "")
    side = custom(m, "float3 a = abs(N); float2 q = a.z > max(a.x, a.y) ? P.xy : (a.x > a.y ? float2(P.y, -P.z) : float2(P.x, -P.z)); q = q * 0.0059 + R * float2(7.3, 3.1); Fine = float2(q.x * 1.9 + q.y * 0.9, q.y * 1.9 - q.x * 0.9) * 1.6; return q;", ("P", "N", "R"), (("Fine", 2),), 2, -1950, "TD shop side")
    H.link(lp, side, "P")
    H.link(ln, side, "N")
    H.link(rnd, side, "R")

    def mask(pin, y):
        s = H.ex(m, unreal.MaterialExpressionTextureSample, -1450, y, texture=grunge, sampler_type=H.MASKS, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        H.link(side, s, "UVs", pin)
        return s
    g, g2 = mask("", -150), mask("Fine", 50)
    c = custom(m, THING_HLSL, ("Tex", "TexA", "Gr", "G2", "Vc", "Rnd", "Nz", "Tint", "Tint2", "Edge", "Rot", "P1", "P2", "P3", "P", "Floor", "Water", "Front", "Wet"), (("OutRough", 1), ("OutMetal", 1), ("OutFlat", 1), ("OutSpec", 1)))
    H.link(t, c, "Tex", "RGB")
    H.link(t, c, "TexA", "A")
    rgba(m, c, "Vc", 100)
    H.link(rnd, c, "Rnd")
    nz = H.ex(m, unreal.MaterialExpressionComponentMask, -1300, 300, r=False, g=False, b=True, a=False)
    H.link(vn, nz, "")
    H.link(nz, c, "Nz")
    for i, (nm, v) in enumerate((("Tint", (0.5, 0.5, 0.5, 1)), ("Tint2", (0.5, 0.5, 0.5, 1)), ("Edge", (0.5, 0.5, 0.5, 1)), ("Rot", (0.13, 0.05, 0.02, 1)))):
        H.link(H.vec(m, nm, v, 380 + 130 * i), c, nm)
    for i, (nm, v) in enumerate((("P1", (1.0, 0.6, 0.0, 0.0)), ("P2", (0.7, 0.3, 0.0, 0.0)), ("P3", (0.5, 0.0, 0.0, 0.0)))):
        H.link4(m, H.vec(m, nm, v, 950 + 130 * i), c, nm, 950 + 130 * i)
    common(m, c, g, g2)
    H.link(H.ex(m, unreal.MaterialExpressionCollectionParameter, -1100, 1840, collection=collection(), parameter_name="Front"), c, "Front")
    H.link(wetness(m), c, "Wet")
    out(m, c, n)
    # walls, floors, ceilings
    m = fresh("M_Shop_Lining")
    tile = H.vec(m, "Tile", (1.0, 1.0, 0.0, 0.0), -700)
    grime = H.vec(m, "Grime", (0.476, 0.476, 0.0, 0.0), -300)               # the floor's UVs run once over the whole room: it needs its own scale here
    uv = H.tiled(m, tile, -700)
    t, n = H.sampler(m, uv, "BC", base, H.COLOR, -700), H.sampler(m, uv, "N", nrm, H.NORMAL, -450)
    gv = H.tiled(m, grime, -150)
    turned = custom(m, "return float2(U.x * 3.3 + U.y * 1.3, U.y * 3.3 - U.x * 1.3);", ("U",), (), 2, -1650, "TD shop turned")
    H.link(gv, turned, "U")
    g, g2 = H.sampler(m, gv, "", grunge, H.MASKS, -150, param=False), H.sampler(m, turned, "", grunge, H.MASKS, 50, param=False)
    r = H.sampler(m, H.tiled(m, 0.77, 250), "", raw, H.COLOR, 250, param=False)
    c = custom(m, LINING_HLSL, ("Tex", "TexA", "Gr", "G2", "Raw", "Vc", "Wear", "Tint", "Fade", "P1", "P", "Floor", "Water"), (("OutRough", 1), ("OutFlat", 1), ("OutSpec", 1)))
    H.link(t, c, "Tex", "RGB")
    H.link(t, c, "TexA", "A")
    H.link(r, c, "Raw", "RGB")
    rgba(m, c, "Vc", 420)
    H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1450, 520, coordinate_index=1), c, "Wear")
    H.link(H.vec(m, "Tint", (1, 1, 1, 1), 620), c, "Tint")
    H.link(H.vec(m, "Fade", (1, 1, 1, 1), 750), c, "Fade")
    H.link4(m, H.vec(m, "P1", (0.8, 0.0, 1.0, 0.0), 880), c, "P1", 880)
    common(m, c, g, g2)
    out(m, c, n, False)


def brick():
    """The house's walls, with the pictures of the terraces' brick (td_ue_fronts.py imports them)."""
    F = "/Game/TheDrop/City/Fronts/Textures/"
    pic = {k: eal.load_asset(F + k) if eal.does_asset_exist(F + k) else None for k in ("T_Front_Brick_M", "T_Front_Brick_N", "T_Front_Grime")}
    if None in pic.values():
        warn("no brick of the terraces: %s" % sorted(k for k, v in pic.items() if v is None))
        return
    m = fresh("M_Shop_Brick")
    LINEAR = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    uv = H.tiled(m, 1.0 / 2.7, -700)
    bm, bn = H.sampler(m, uv, "", pic["T_Front_Brick_M"], LINEAR, -700, param=False), H.sampler(m, uv, "", pic["T_Front_Brick_N"], H.NORMAL, -450, param=False)
    near = H.tiled(m, 1.0, 0)

    def cloud(code, y):
        k = custom(m, "return %s;" % code, ("U",), (), 2, -1650, "TD shop clouds")
        H.link(near, k, "U")
        s = H.sampler(m, k, "", pic["T_Front_Grime"], LINEAR, y, param=False)
        props(s, mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_BIAS, const_mip_value=4)          # soft: no edge in it is sharper than two bricks
        return s
    g1, g2 = cloud("U / 13.0 + float2(0.31, 0.12)", -150), cloud("float2(U.x * 0.8 - U.y * 0.6, U.y * 0.8 + U.x * 0.6) / 7.7 + float2(0.0, 0.4)", 50)
    c = custom(m, BRICK_HLSL, ("BM", "G1", "G2", "Vc", "BrickA", "BrickB", "Mortar", "P", "Floor", "Water", "Wet"), (("OutRough", 1), ("OutFlat", 1), ("OutSpec", 1)))
    for t, pin in ((bm, "BM"), (g1, "G1"), (g2, "G2")):
        H.link(t, c, pin, "RGBA" if pin == "BM" else "RGB")
    rgba(m, c, "Vc", 420)
    H.link(H.vec(m, "BrickA", (0.17, 0.066, 0.044, 1), 620), c, "BrickA")
    H.link(H.vec(m, "BrickB", (0.272, 0.12, 0.08, 1), 750), c, "BrickB")
    H.link4(m, H.vec(m, "Mortar", (0.235, 0.21, 0.172, 0.24), 880), c, "Mortar", 880)
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -1450, 1500), c, "P")
    for i, n in enumerate(("Floor", "Water")):
        H.link(H.ex(m, unreal.MaterialExpressionCollectionParameter, -1100, 1600 + 120 * i, collection=collection(), parameter_name=n), c, n)
    H.link(wetness(m), c, "Wet")
    out(m, c, bn, False)


def out(m, c, n, metal=True):
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "OutSpec", MP.MP_SPECULAR)
    if metal:
        mel.connect_material_property(c, "OutMetal", MP.MP_METALLIC)
    H.bent(m, n, (c, "OutFlat"), -450)
    finish(m)
    log(m.get_name() + " built")


def glow(name, colour, strength, flicker, sign=False):
    """A lamp's face, or a printed sign with a lamp behind it: Glow is its switch."""
    m = fresh(name)
    k = H.ex(m, unreal.MaterialExpressionMultiply, -300, 0)
    if sign:
        t = H.ex(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=texture("Shop:Signs", "BC"), sampler_type=H.COLOR)
        H.link(t, k, "A", "RGB")
        mel.connect_material_property(t, "RGB", MP.MP_BASE_COLOR)
        amount = H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 260, parameter_name="Glow", default_value=strength)
        H.link(amount, k, "B")
    else:
        v = [(q / 255.0) ** 2.2 * strength for q in colour]
        H.link(H.ex(m, unreal.MaterialExpressionConstant3Vector, -900, 0, constant=unreal.LinearColor(*v, 1.0)), k, "A")
        amount = H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 260, parameter_name="Glow", default_value=1.0)
        if flicker:
            f = custom(m, FLICKER_HLSL, ("Time",), (), 1, -700, "TD shop flicker")
            H.link(H.ex(m, unreal.MaterialExpressionTime, -950, 360), f, "Time")
            q = H.ex(m, unreal.MaterialExpressionMultiply, -500, 260)
            H.link(amount, q, "A")
            H.link(f, q, "B")
            amount = q
        if name.endswith("Curtain"):                                          # cloth with a lamp behind it: brighter where it faces one, and round the lamp
            f = custom(m, "float n = saturate(abs(dot(N, V))); return (0.20 + 0.80 * n * n * n) * (0.45 + 0.75 * exp(-pow((UV.y - 0.35) / 0.45, 2.0)));", ("N", "V", "UV"), (), 1, -700, "TD shop curtain")
            H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -950, 360), f, "N")
            H.link(H.ex(m, unreal.MaterialExpressionCameraVectorWS, -950, 440), f, "V")
            H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -950, 520), f, "UV")
            q = H.ex(m, unreal.MaterialExpressionMultiply, -500, 260)
            H.link(amount, q, "A")
            H.link(f, q, "B")
            amount = q
        H.link(amount, k, "B")
        b = 0.55 if strength == 0 else 0.35
        mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant3Vector, -900, 500, constant=unreal.LinearColor(b, b, b, 1.0)), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -900, 620, r=0.32), "", MP.MP_ROUGHNESS)
    finish(m)


def lightfunction():
    m = fresh("MLF_Shop_Flicker")
    props(m, material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    f = custom(m, FLICKER_HLSL, ("Time",), (), 1, -500, "TD shop flicker")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -800, 0), f, "Time")
    mel.connect_material_property(f, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


GLASS_HLSL = r"""
// Old glass: clear where hands wiped it, a film of grease and dust elsewhere, thicker towards the edges of the grime mask. Dirty: how much of it.
float a = saturate((Gr.r - 0.30) * 1.3) * 0.55 + saturate((Gr.g - 0.50) * 1.6) * 0.35 + saturate((Gr.b - 0.72) * 3.0) * 0.4;
float f = pow(1.0 - saturate(abs(dot(N, V))), 4.0);
Cover = saturate(0.035 + a * Dirty * 0.42 + f * 0.40);
Dull = lerp(0.05, 0.55, saturate(a * Dirty * 1.3));
return lerp(float3(0.02, 0.025, 0.025), float3(0.20, 0.185, 0.155), saturate(a * Dirty * 1.6));
"""


def glasses():
    grunge = eal.load_asset(H.TEX + "/T_Home_Ph_Grunge_M")
    for name, dirty, scale in (("M_Shop_Glass", 0.35, 1.2), ("M_Shop_JarGlass", 0.30, 4.0), ("M_Shop_PaneDirty", 1.0, 0.9)):
        m = fresh(name)
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False)
        s = H.ex(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=grunge, sampler_type=H.MASKS)
        H.link(H.tiled(m, scale, 0), s, "UVs")
        c = custom(m, GLASS_HLSL, ("Gr", "N", "V", "Dirty"), (("Cover", 1), ("Dull", 1)), 3, -400, "TD shop glass")
        H.link(s, c, "Gr", "RGB")
        H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 250), c, "N")
        H.link(H.ex(m, unreal.MaterialExpressionCameraVectorWS, -900, 350), c, "V")
        H.link(H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 450, parameter_name="Dirty", default_value=dirty), c, "Dirty")
        mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
        mel.connect_material_property(c, "Cover", MP.MP_OPACITY)
        mel.connect_material_property(c, "Dull", MP.MP_ROUGHNESS)
        mel.recompile_material(m)
        eal.save_loaded_asset(m, False)


def printed(name, unlit=0.0, cut=False):
    """The signs' atlas as it is: the phone's screen (dark or lit), the painted words (cut out by their alpha)."""
    m = fresh(name)
    t = H.ex(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=texture("Shop:Signs", "BC"), sampler_type=H.COLOR)
    if unlit:                                                                # the phone's mesh has the dark screen's place in the atlas; the lit one lies beside it
        import td_shop_cells as C
        a, b = C.uv("phone_off"), C.uv("phone_on")
        k = custom(m, "return U + float2(%.10f, %.10f);" % (b[0] - a[0], a[1] - b[1]), ("U",), (), 2, -1200, "TD shop the lit screen")
        H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1500, 0), k, "U")
        H.link(k, t, "UVs")
    if cut:
        props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=0.45, two_sided=True)
        k = H.ex(m, unreal.MaterialExpressionMultiply, -500, 0, const_b=0.72)
        H.link(t, k, "A", "RGB")
        mel.connect_material_property(k, "", MP.MP_BASE_COLOR)
        mel.connect_material_property(t, "A", MP.MP_OPACITY_MASK)
        mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -900, 300, r=0.82), "", MP.MP_ROUGHNESS)
    else:
        mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant3Vector, -900, 200, constant=unreal.LinearColor(0.006, 0.006, 0.008, 1.0)) if unlit else t, "" if unlit else "RGB", MP.MP_BASE_COLOR)
        mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -900, 300, r=0.13), "", MP.MP_ROUGHNESS)
        if unlit:
            k = H.ex(m, unreal.MaterialExpressionMultiply, -500, 0)
            H.link(t, k, "A", "RGB")
            H.link(H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 420, parameter_name="Glow", default_value=unlit), k, "B")
            mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    finish(m)


def instance(name, parent, done, d):
    path = MATS + "/" + name
    want = json.dumps(d, sort_keys=True) + "|3"
    if done.get(name) == want and os.path.exists(disk(path)) and not {"mats", "all"} & set(FORCE):
        return False
    done[name] = want
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset(MATS + "/" + parent))
    s = d.get("s", 0.53)
    su, sv = (s if isinstance(s, (tuple, list)) else (s, s)) if s else (1.0, 1.0)

    def vec(n, v):
        mel.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(*v))
    if parent == "M_Shop_Brick":
        vec("BrickA", (*d["a"], 1.0))
        vec("BrickB", (*d["b"], 1.0))
        vec("Mortar", (*d["mortar"], d["soot"]))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        return True
    vec("Tile", (1.0 / su, 1.0 / sv, 0.0, 0.0))
    for p, k, end in (("BC", "t", "BC"), ("N", "n", "N")):
        if d.get(k):
            tx = texture(d[k], end)
            if tx:
                mel.set_material_instance_texture_parameter_value(mi, p, tx)
    vec("Tint", (*H.lin(d.get("c", "#ffffff")), 1.0))
    if parent == "M_Shop_Surface":
        vec("Tint2", (*H.lin(d.get("c2", d.get("c", "#ffffff"))), 1.0))
        e, amt = d.get("e", ("#808080", 0.0))
        vec("Edge", (*H.lin(e), 1.0))
        vec("Rot", (*H.lin(d.get("x", "#4f3728")), 1.0))
        vec("P1", (d.get("k", 1.0), d["r"], d.get("m", 0.0), amt))
        vec("P2", (d.get("d", 0.7), min(0.9, 1.6 * d.get("u", 0.25)), 1.0 if d.get("n") else 0.0, float(d.get("p", 0))))
        vec("P3", (d.get("w", 0.5), d.get("z", 0.0), 0.0, 0.0))
    else:
        vec("Fade", (*H.lin(d.get("f", "#ffffff")), 1.0))
        vec("P1", (d.get("g", 0.82), 1.0 if d.get("n") else 0.0, d.get("w", 1.0), 0.0))
        vec("Grime", (0.476 * 8.0, 0.476 * 5.2, 0, 0) if not s else (0.476, 0.476, 0, 0))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return True


def materials():
    import hashlib
    note = os.path.join(SRC, "TD_Shop_assets.json")
    done = {}
    if os.path.exists(note):
        with open(note) as f:
            done = json.load(f)
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        src = f.read()
    code = hashlib.sha1(src[src.index("WET = r"):src.index("CLEAR = set(")].encode("utf-8")).hexdigest() + json.dumps([D.GLOWS, D.LIT], sort_keys=True)
    if done.get("masters") != code or not os.path.exists(disk(MATS + "/M_Shop_Lining")) or {"mats", "all"} & set(FORCE):
        collection()
        masters()
        brick()
        for n, (c, k, fl) in D.GLOWS.items():
            glow(n, c, k, fl)
        for n, k in D.LIT.items():
            glow(n, (255, 255, 255), k, False, True)
        lightfunction()
        glasses()
        printed("M_Shop_PhoneScreen")
        printed("M_Shop_PhoneScreen_On", 52.0)              # cd/m2 of its white: to be read with a head lamp on it, and no floodlight in the dark
        printed("M_Shop_LostWords", cut=True)
        done["masters"] = code
    n = sum(instance(k, parent, done, d) for parent, table in (("M_Shop_Surface", D.THINGS), ("M_Shop_Lining", D.LININGS), ("M_Shop_Brick", D.BRICKS)) for k, d in table.items())
    with open(note, "w") as f:
        json.dump(done, f, indent=0, sort_keys=True)
    log("%d material instances set" % n)


# ------------------------------------------------------------------ meshes
CLEAR = set(D.CLEAR)                                                            # a mesh with glass in it cannot be Nanite. The box with its cut out words can, and must: carried before the head lamp it filled the shadow map's list for other meshes
NO_HIT = ("Good_", "Spill_", "Cracks", "Coats", "Calendar", "Noticeboard", "Clock", "Bell", "Bulb", "TubeLit", "TubeDead", "PhoneCord", "JarGlass", "Jar_", "Phone", "Ledger", "Handset", "Charity", "BarBox", "Lamp", "Mop", "Crumbs", "FallenBoard", "Flask", "Scales", "Wireless", "CardRack", "Blanket", "PaperRack", "Papers")


NO_SHADOW = ("Cracks", "HouseCracks", "JarGlass", "WindowGlass", "FridgeGlass", "Bulb", "TubeLit")          # glass, thin skins, and the lamps that hold a light


def solid(name):
    return not name[8:].startswith(NO_HIT)


def meshes(lay):
    names = sorted(n for n in lay["meshes"] if not ONLY or n[8:] in ONLY)
    force = {"meshes", "all"} & set(FORCE)
    todo = [n for n in names if force or ONLY or H.stale(MESH + "/" + n, os.path.join(SRC, n + ".fbx"))]
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(H.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(H.world(), "%s 0" % H.CVAR)
    t0 = time.time()
    tasks = []
    for n in todo:
        if eal.does_asset_exist(MESH + "/" + n):                              # an import over the old one keeps its old slots and hulls
            eal.delete_asset(MESH + "/" + n)
        t = H.fbx_task(n)
        props(t, filename=os.path.join(SRC, n + ".fbx"), destination_path=MESH)
        nan = not any(s in CLEAR for s in lay["meshes"][n])
        t.get_editor_property("options").get_editor_property("static_mesh_import_data").set_editor_property("build_nanite", nan)
        tasks.append(t)
    for i in range(0, len(tasks), 40):
        tools.import_asset_tasks(tasks[i:i + 40])
    if prev:
        unreal.SystemLibrary.execute_console_command(H.world(), "%s %s" % (H.CVAR, prev))
    lost, new = set(), set(todo)
    for n in names:                                                           # every mesh, not only the new ones: a slot whose material came later must not keep the grey stand-in
        m = eal.load_asset(MESH + "/" + n) if eal.does_asset_exist(MESH + "/" + n) else None
        if m is None:
            unreal.log_error("%s FAILED: mesh %s" % (TAG, n))
            continue
        sms, turned = list(m.get_editor_property("static_materials")), n in new
        for sm in sms:
            slot = str(sm.get_editor_property("material_slot_name")).split(".")[0]
            path = MATS + "/" + slot
            if not eal.does_asset_exist(path):
                lost.add(slot)
                continue
            now = sm.get_editor_property("material_interface")
            if now is None or now.get_name() != slot:
                sm.set_editor_property("material_interface", eal.load_asset(path))
                turned = True
        if not turned:
            continue
        m.set_editor_property("static_materials", sms)
        ns = m.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", not any(s in CLEAR for s in lay["meshes"][n]))
        m.set_editor_property("nanite_settings", ns)
        b = m.get_editor_property("body_setup")
        if b and solid(n):
            b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(m, False)
    log("%d of %d meshes imported in %.0f s; no material for %s" % (len(todo), len(names), time.time() - t0, sorted(lost)))


def layout():
    with open(os.path.join(SRC, "TD_Shop_layout.json")) as f:
        return json.load(f)


def assets():
    textures()
    materials()
    meshes(layout())


def tidy():
    """Takes away assets of the shop that an earlier version had and nothing uses any more."""
    lay = layout()
    keep = {MESH + "/" + n for n in lay["meshes"]} | {MATS + "/" + n for n in list(D.THINGS) + list(D.LININGS) + list(D.BRICKS) + list(D.GLOWS) + list(D.LIT) + list(D.CLEAR) + list(D.OWN) + ["M_Shop_Surface", "M_Shop_Lining", "M_Shop_Brick", "MLF_Shop_Flicker"]}
    for folder in (MESH, MATS):
        for p in eal.list_assets(folder, False, False):
            p = str(p).split(".")[0]
            if p not in keep:
                used = [str(r) for r in eal.find_package_referencers_for_asset(p, True)]
                log("%s: %s" % (p.split("/")[-1], "still used by %s" % used[:3] if used else "away %s" % eal.delete_asset(p)))


# ------------------------------------------------------------------ in a level
def frame(location, rotation=None, tilt=7.0):
    """The transform T for place(): the frame's origin at location (cm), turned by rotation. Without a rotation it stands along the world's axes with its front down by tilt."""
    r = rotation if rotation is not None else unreal.Rotator(roll=0.0, pitch=tilt, yaw=0.0)
    base = unreal.Transform(location=location, rotation=r, scale=unreal.Vector(1.0, 1.0, 1.0))

    def T(x, y, z, roll=0.0, pitch=0.0, yaw=0.0):
        t = unreal.MathLibrary.compose_transforms(unreal.Transform(location=unreal.Vector(100.0 * x, -100.0 * y, 100.0 * z), rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=unreal.Vector(1.0, 1.0, 1.0)), base)
        return t.translation, t.rotation.rotator()
    return T


def clear(mark):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    gone = [a for a in eas.get_all_level_actors() if unreal.Name(mark) in list(a.tags) and unreal.Name("Shop") in list(a.tags)]
    if gone:
        eas.destroy_actors(gone)
    return len(gone)


def place(T, mark, folder, save_water=True, goods=True):
    """Stands the whole shop in the open level. Returns {name: actor}."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    lay = layout()
    clear(mark)
    made, lost = {}, []

    def mesh(n):
        p = (H.MESH if n.startswith("SM_Home_") else MESH) + "/" + n
        m = eal.load_asset(p) if eal.does_asset_exist(p) else None
        if m is None and n not in lost:
            lost.append(n)
        return m

    def dress(a, label, tags=()):
        a.set_actor_label("Shop_" + label)
        a.set_folder_path(folder)
        a.tags = [unreal.Name(mark), unreal.Name("Shop")] + [unreal.Name(t) for t in tags]
        made[label] = a
        return a

    def stand(e, label, move):
        m = mesh(e["mesh"])
        if m is None:
            return None
        loc, rot = T(e["x"], e["y"], e["z"], e["roll"], e["pitch"], e["yaw"])
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE if move else unreal.ComponentMobility.STATIC)
        c.set_static_mesh(m)
        c.set_collision_profile_name(("BlockAllDynamic" if move else "BlockAll") if solid(e["mesh"]) else "NoCollision")
        s = e.get("scale", 1.0)
        if s != 1.0:
            a.set_actor_scale3d(unreal.Vector(s, s, s))
        if e["mesh"][8:] in NO_SHADOW:
            c.set_cast_shadow(False)
        return dress(a, label, ("Shop_" + label,) if move else ())
    n = {}
    for e in lay["static"]:
        k = e.get("actor")
        if k:
            stand(e, k, True)
            continue
        short = e["mesh"][8:]
        n[short] = n.get(short, 0) + 1
        stand(e, short if n[short] == 1 else "%s_%d" % (short, n[short]), False)
    for e in lay["float"]:
        a = stand(e, e["name"], True)
        if a:
            a.tags = list(a.tags) + [unreal.Name("Shop_Float"), unreal.Name("Shop_Float_" + e["water"])]
    if goods:
        sets = {}
        for e in lay["goods"]:
            sets.setdefault(e["set"], {}).setdefault(e["mesh"], []).append(e)
        for s, by in sorted(sets.items()):
            o, r = T(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
            act = eas.spawn_actor_from_class(unreal.TDInstancedSet, o, r)
            batches = []
            for k, L in sorted(by.items()):
                m = mesh(k)
                if m is None:
                    continue
                b = unreal.TDInstanceBatch()
                # the set stands in the shop's frame, so its things keep their own numbers
                tf = [unreal.Transform(location=unreal.Vector(100.0 * e["x"], -100.0 * e["y"], 100.0 * e["z"]), rotation=unreal.Rotator(roll=e["roll"], pitch=e["pitch"], yaw=e["yaw"]), scale=unreal.Vector(1.0, 1.0, 1.0)) for e in L]
                for q, v in (("mesh", m), ("collision", False), ("cull_distance", 3500.0), ("cast_shadow", True), ("lumen_scene", k.startswith("SM_Shop_Good_Case")), ("transforms", tf)):
                    b.set_editor_property(q, v)
                batches.append(b)
            act.set_editor_property("batches", batches)
            act.rebuild()
            dress(act, "Goods" if s == "shop" else "Goods_" + s, ("Shop_Goods",))
    lights(T, lay, dress, eas)
    flood(T, save_water)
    log("%d actors, %d goods; missing %s" % (len(made), len(lay["goods"]), lost))
    return made


def lights(T, lay, dress, eas):
    U = unreal
    for d in lay["lights"]:
        at, _ = T(*d["at"], 0.0, 0.0, 0.0)
        rot = U.Rotator(roll=0.0, pitch=-90.0, yaw=0.0)
        if "to" in d:
            rot = U.MathLibrary.find_look_at_rotation(at, T(*d["to"], 0.0, 0.0, 0.0)[0])
        if d["kind"] == "tube":                                               # the length of a point light's source lies along its own Z
            x, y, z = d["along"]
            o, e = T(0, 0, 0, 0, 0, 0)[0], T(x, y, z, 0, 0, 0)[0]
            rot = U.MathLibrary.make_rot_from_z(U.Vector(e.x - o.x, e.y - o.y, e.z - o.z))
        cls, comp = {"rect": (U.RectLight, U.RectLightComponent), "point": (U.PointLight, U.PointLightComponent), "tube": (U.PointLight, U.PointLightComponent), "spot": (U.SpotLight, U.SpotLightComponent)}[d["kind"]]
        a = eas.spawn_actor_from_class(cls, at, rot)
        c = a.get_component_by_class(comp)
        c.set_mobility(U.ComponentMobility.MOVABLE)
        props(c, intensity_units=U.LightUnits.LUMENS, intensity=float(d["lumens"]), light_color=U.Color(r=d["colour"][0], g=d["colour"][1], b=d["colour"][2], a=255), attenuation_radius=100.0 * d["radius"], cast_shadows=bool(d["shadow"]), use_temperature=False)
        if d["kind"] == "rect":
            props(c, source_width=100.0 * d["size"][0], source_height=100.0 * d["size"][1])
        elif d["kind"] == "spot":
            props(c, inner_cone_angle=float(d["cone"][0]), outer_cone_angle=float(d["cone"][1]), source_radius=100.0 * d["size"][0])
        else:
            props(c, source_radius=100.0 * d["size"][0], source_length=100.0 * d["size"][1])
        if d.get("flicker"):
            props(c, light_function_material=eal.load_asset(MATS + "/MLF_Shop_Flicker"))
        dress(a, "Light_" + d["name"], ("Shop_Light_" + d["name"],) + (("Shop_Flicker",) if d.get("flicker") else ()))


# ------------------------------------------------------------------ the dev level
ORIGIN = (0.0, 0.0, 0.0)


def dev_frame():
    return frame(unreal.Vector(*ORIGIN))


def dev():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(DEV):
        les.load_level(DEV)
        for a in eas.get_all_level_actors():
            if not isinstance(a, (unreal.WorldSettings, unreal.Brush)):
                eas.destroy_actor(a)
    else:
        les.new_level(DEV)
    T = dev_frame()
    made = place(T, "Dev", "Shop", save_water=not eal.does_asset_exist("/Game/TheDrop/Maps/L_M1_CornerShop"))
    # two sheets of water, only so that the pictures show where it stands: the mission has its own
    water = "/Game/TheDrop/Environment/L2/Materials/M_L2_Water"
    plane = eal.load_asset("/Engine/BasicShapes/Plane")
    wm = eal.load_asset(water) if eal.does_asset_exist(water) else None
    for name, x0, x1, y0, y1, (h, k) in (("Shop", -7.0, 4.32, -6.0, 6.0, WATER), ("Cellar", 3.6, 7.32, -1.9, 2.4, WATER_CELLAR)):
        z = T((x0 + x1) / 2, (y0 + y1) / 2, h - k * (x0 + x1) / 2, 0.0, 0.0, 0.0)[0]
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, z, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.static_mesh_component.set_static_mesh(plane)
        a.static_mesh_component.set_collision_profile_name("NoCollision")
        a.static_mesh_component.set_cast_shadow(False)
        if wm:
            a.static_mesh_component.set_material(0, wm)
        a.set_actor_scale3d(unreal.Vector(x1 - x0, y1 - y0, 1.0))
        a.set_actor_label("Dev_Water_" + name)
    eas.spawn_actor_from_class(unreal.PlayerStart, T(1.35, -1.15, 1.05, 0.0, 0.0, 0.0)[0], unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))          # to walk about in it, and for tools/td_frametime.py
    sky = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(roll=0.0, pitch=-48.0, yaw=30.0))
    props(sky.get_component_by_class(unreal.DirectionalLightComponent), intensity=0.02, light_color=unreal.Color(r=150, g=180, b=255, a=255))
    pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")                                    # as in L_L2_DaltonStreet: the eye goes by the brightest part of what it sees
    for k, v in (("auto_exposure_low_percent", 70.0), ("auto_exposure_high_percent", 97.0), ("auto_exposure_bias", -0.3)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)
    les.save_current_level()
    log("L_Dev_Shop: %d actors" % len(made))


VIEWS = {     # eye, what it looks at (frame), field of view
    "street": ((-4.4, -0.9, 1.75), (0.0, -0.1, 1.55), 75), "crawl": ((-0.8, -1.25, 0.95), (3.0, -0.9, 0.80), 85), "door": ((0.30, -1.20, 1.62), (6.2, 0.1, 0.95), 85), "counter": ((1.3, -0.72, 1.60), (6.5, -1.30, 1.05), 80), "till": ((3.35, -0.55, 1.62), (3.1, -2.5, 1.20), 85),
    "jars": ((3.75, -0.95, 1.62), (3.95, -2.5, 1.45), 55), "fridge": ((4.7, -0.75, 1.60), (5.75, -2.6, 1.05), 75), "left": ((2.2, 1.35, 1.60), (4.4, 2.5, 0.9), 85), "back": ((7.5, -0.45, 1.66), (1.2, 0.3, 0.75), 85), "freezer": ((5.35, 0.90, 1.65), (6.5, 0.9, 0.55), 75),
    "infreezer": ((5.72, 0.90, 1.55), (6.42, 0.90, 0.45), 80), "hatch": ((5.45, 0.90, 1.55), (6.62, 0.90, -0.7), 75), "corner": ((5.4, 0.2, 1.62), (7.9, 1.6, 0.9), 80), "cellar": ((7.50, 0.95, -0.85), (4.6, -0.6, -1.9), 85), "seat": ((6.25, 0.55, -0.95), (7.45, -1.1, -1.85), 75),
    "house": ((-9.0, -2.2, 1.6), (0.0, 0.0, 3.4), 60), "side": ((-3.0, 10.5, 2.6), (3.4, 2.5, 3.4), 65), "boxtop": ((7.28, -0.10, -1.50), (7.60, -0.31, -1.92), 45), "phone": ((7.25, -0.02, -1.62), (7.52, -0.20, -1.90), 32), "tel": ((6.95, -0.75, -1.10), (6.72, -1.9, -1.45), 60), "ledger": ((7.35, -1.25, -1.62), (7.68, -1.50, -2.10), 45),
    "scales": ((3.45, -0.95, 1.45), (3.42, -1.62, 0.98), 50), "bell": ((0.62, -1.05, 1.80), (0.10, -1.25, 2.16), 45), "doorin": ((1.35, -0.75, 1.55), (0.35, -1.62, 1.35), 65), "bay": ((-2.6, -1.9, 1.45), (-0.3, -2.0, 1.20), 55), "window": ((2.9, -0.4, 1.6), (0.0, 0.6, 1.0), 85),
    "box": ((7.10, 0.18, -1.35), (7.60, -0.32, -2.05), 60), "dry": ((4.3, -0.6, 1.62), (5.2, 1.9, 0.35), 85), "slide": ((0.9, -0.2, 1.7), (3.6, 1.6, 0.7), 85), "ceil": ((2.2, -1.0, 1.5), (1.3, 1.6, 2.65), 80), "top": ((3.5, -1.0, 1.65), (3.0, -2.2, 0.95), 80),
    "leak": ((-0.6, -1.25, 0.80), (2.6, -0.2, 2.4), 60), "before": ((-3.2, -2.2, 1.7), (-0.5, -1.0, 0.1), 65), "leakwin": ((-0.7, 0.8, 0.9), (2.6, -0.2, 2.4), 60),          # with the shutter down: no light may come through
    "spill": ((4.45, -0.95, 1.30), (5.40, -0.58, 0.0), 60), "jam": ((5.60, 1.25, 0.85), (5.08, 0.86, 0.0), 55), "penne": ((4.70, 0.85, 0.95), (5.25, 1.62, 0.0), 55),
    "gable": ((4.2, -10.5, 1.7), (4.2, -3.0, 2.7), 75), "gable6": ((3.0, -8.6, 1.7), (4.4, -3.0, 1.9), 65), "rear": ((16.4, 0.3, 1.7), (8.3, 0.1, 2.9), 70), "quoin": ((13.2, -9.4, 1.8), (8.3, -3.0, 2.5), 65),
    "racks": ((6.4, -0.95, -0.95), (4.4, 1.9, -1.7), 85), "above": ((3.9, 0.0, 9.0), (4.0, 0.0, 0.0), 60),
}
S = {"i": 0, "n": 0, "cap": None, "lamp": None, "t0": 0.0}


def look():
    """Takes the pictures over the next ticks; the editor quits after the last one."""
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    level = os.environ.get("TD_SHOP_LEVEL", DEV)
    if "dev" not in STEPS or level != DEV:
        les.load_level(level)
    if level == DEV:
        T = dev_frame()
        flood(T, save=False)
    else:                                                                    # the shop as it stands in a mission; nothing is saved there
        a = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "Shop_Floor")
        T = frame(a.get_actor_location(), a.get_actor_rotation())
    lift, lid, open_ = float(os.environ.get("TD_SHOP_LIFT", "1.25")), float(os.environ.get("TD_SHOP_LID", "0")), float(os.environ.get("TD_SHOP_HATCH", "0"))
    lay = {e.get("actor"): e for e in layout()["static"] if e.get("actor")}
    acts = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    if lift and "Shop_Shutter" in acts:
        e = lay["Shutter"]
        acts["Shop_Shutter"].set_actor_location(T(e["x"], e["y"], e["z"] + lift, 0, 0, 0)[0], False, False)
    if lid:
        e = lay["FreezerLid"]
        acts["Shop_FreezerLid"].set_actor_rotation(T(e["x"], e["y"], e["z"], 0.0, -lid, 0.0)[1], False)
    if open_:                                                               # the freezer gone from the hatch, the hatch open
        for k in ("Freezer", "FreezerLid", "Frozen_Peas", "Frozen_Fish", "Frozen_Ice", "Frozen_Lamb"):
            acts["Shop_" + k].add_actor_world_offset(unreal.Vector(0, 0, 900), False, False)
        e = lay["Hatch"]
        acts["Shop_Hatch"].set_actor_rotation(T(e["x"], e["y"], e["z"], 0.0, -open_, 0.0)[1], False)
    if os.environ.get("TD_SHOP_RING") == "1":                               # the telephone from the box as it looks when the shop rings
        acts["Shop_Phone"].static_mesh_component.set_material_by_name("M_Shop_PhoneScreen", eal.load_asset(MATS + "/M_Shop_PhoneScreen_On"))
    for k, a in acts.items():                                                 # what the lamps are really set to
        if k.startswith("Shop_Light_"):
            c = a.get_component_by_class(unreal.LocalLightComponent)
            f = a.get_actor_forward_vector()
            log("%s %s at %s looks (%.2f %.2f %.2f) %.0f %s radius %.0f visible %s function %s" % (k, type(c).__name__, [round(v) for v in a.get_actor_location().to_tuple()], f.x, f.y, f.z, c.get_editor_property("intensity"), c.get_editor_property("intensity_units"), c.get_editor_property("attenuation_radius"),
                                                                                    c.is_visible(), c.get_editor_property("light_function_material")))
            if os.environ.get("TD_SHOP_PLAIN") == "1":
                c.set_light_function_material(None)
    S["names"] = [v for v in os.environ.get("TD_SHOP_VIEWS", "door,counter,back,cellar").split(",") if v in VIEWS]
    S["T"], S["eas"], S["t0"] = T, eas, time.time()
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    S["w"], S["rt"] = w, unreal.RenderingLibrary.create_render_target2d(w, 1600, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1))
    for k in ("r.Shadow.Virtual.SMRT.RayCountLocal 16", "r.Shadow.Virtual.SMRT.SamplesPerRayLocal 8",                                   # no temporal filter smooths a single picture
              "r.Streaming.PoolSize 4000", "r.Streaming.Boost 6"):             # textures come for the window's camera, which stands where the picture is taken
        unreal.SystemLibrary.execute_console_command(w, k)
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    S["cb"] = unreal.register_slate_post_tick_callback(step)


def aim(name):
    e, t, fov = VIEWS[name]
    a, b = S["T"](*e, 0, 0, 0)[0], S["T"](*t, 0, 0, 0)[0]
    r = unreal.MathLibrary.find_look_at_rotation(a, b)
    if S["cap"] is None:
        S["cap"] = S["eas"].spawn_actor_from_class(unreal.SceneCapture2D, a, r)
        if os.environ.get("TD_SHOP_LAMP", "1") == "1":
            S["lamp"] = S["eas"].spawn_actor_from_class(unreal.SpotLight, a, r)
            c = S["lamp"].get_component_by_class(unreal.SpotLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            props(c, intensity_units=unreal.LightUnits.CANDELAS, intensity=420.0, outer_cone_angle=38.0, inner_cone_angle=9.0, attenuation_radius=4000.0, source_radius=1.4)
    S["cap"].set_actor_location_and_rotation(a, r, False, False)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(a, r)
    if S["lamp"]:
        S["lamp"].set_actor_location_and_rotation(a, r, False, False)
        S["lamp"].add_actor_world_offset(unreal.Vector(0, 0, 9), False, False)
    k = S["cap"].get_component_by_class(unreal.SceneCaptureComponent2D)
    props(k, fov_angle=float(fov), texture_target=S["rt"], capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, capture_every_frame=True, always_persist_rendering_state=True)
    p = k.get_editor_property("post_process_settings")
    p.set_editor_property("override_auto_exposure_bias", True)
    p.set_editor_property("auto_exposure_bias", float(os.environ.get("TD_SHOP_BIAS", "-0.3")))
    for q, v in (("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN), ("reflection_method", unreal.ReflectionMethod.LUMEN)):
        p.set_editor_property("override_" + q, True)
        p.set_editor_property(q, v)
    k.set_editor_property("post_process_settings", p)


def step(_):
    try:
        if S["i"] >= len(S["names"]) or time.time() - S["t0"] > 780:
            log("%d pictures" % S["i"])
            return end()
        if S["n"] == 0:
            aim(S["names"][S["i"]])
        S["n"] += 1
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
        last = 70 if S["i"] else 150                                          # the light needs some frames to gather
        if S["n"] == last - 50:
            unreal.AutomationLibrary.finish_loading_before_screenshot()
        if S["n"] > last - 50:
            S["cap"].get_component_by_class(unreal.SceneCaptureComponent2D).capture_scene()
        if S["n"] >= last:
            unreal.RenderingLibrary.export_render_target(S["w"], S["rt"], os.path.join(H.ROOT, "review", "q"), "shop_%s.png" % S["names"][S["i"]])
            S["i"], S["n"] = S["i"] + 1, 0
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
        end()


def end():
    unreal.unregister_slate_post_tick_callback(S["cb"])
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


if __name__ == "__main__" or os.environ.get("TD_SHOP_RUN") == "1":
    go_on = False
    try:
        t_ = time.time()
        if "assets" in STEPS:
            assets()
        if "tidy" in STEPS:
            tidy()
        if "dev" in STEPS:
            dev()
        if "look" in STEPS:
            look()
            go_on = True
        log("steps %s in %.0f s" % (STEPS, time.time() - t_))
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        if not go_on:
            unreal.SystemLibrary.quit_editor()
