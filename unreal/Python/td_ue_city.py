"""THE DROP - the Low Bank city around the sinkhole, set up in the editor (after the C++ module with World/ is built).

Headless:  UnrealEditor-Cmd.exe TheDrop.uproject -run=pythonscript -script="<repo>/unreal/Python/td_ue_city.py"
Or the Cmd box:  py "C:/THE_DROP/unreal/Python/td_ue_city.py"
Run blender/td_city_lowbank.py first: it writes export/city/*.fbx and TD_City_Layout.json.

1. Materials: the city's own in /Game/TheDrop/City/Materials (window glass with curtains and blinds, slate, paving,
   the strata of the hole, river water, crane paint, car paint picked per car, tyres, galvanised steel). Everything
   else uses the Halloran Court kit's textured materials (M_HC_*, M_REF_Asphalt), matched by slot name.
2. Meshes: export/city/SM_City_*.fbx -> /Game/TheDrop/City/Meshes, Nanite on. The ground, the slabs and the hole
   collide with their own triangles, so the hole is a hole; buildings, cars and fences get simple boxes.
3. L_HalloranCourt: one TDInstancedSet "TD_City" holding every placement (about 3200), TEMP_Ground removed, and a
   light height fog for distance haze.
Safe to run again: meshes and materials are replaced, TD_City is rebuilt in place. TD_CITY_ONLY=materials redoes
step 1 alone, TD_CITY_ONLY=fog just the haze down the hole,
TD_CITY_ONLY=place just the placements (after changing the layout or the batch settings).
TD_CITY_MESHES=<prefix>[,<prefix>...] re-imports only the meshes whose names start with one and keeps the placements (when a kit
mesh changed but the layout did not).
"""
import json, os, sys
import unreal

TAG = "[TD city]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
CVAR = "Interchange.FeatureFlags.Import.FBX"
COMPLEX = ("SM_City_Ground", "SM_City_Crater", "SM_City_Slabs")
# pieces of the city that another script has replaced: (its mesh, the city meshes to leave out once that mesh is in the project)
REPLACED = (("/Game/TheDrop/Environment/Rim/Meshes/SM_Rim_GroundFar", ("SM_City_Ground", "SM_City_Slabs", "SM_City_Heras")),    # td_ue_rim.py
            ("/Game/TheDrop/Environment/Hole/Meshes/SM_Hole_Floor", ("SM_City_Crater",)))                                         # td_ue_hole.py
NO_COLLISION = ("SM_City_River", "SM_City_Markings", "SM_City_Crane", "SM_City_Lamp", "SM_City_SkyGlass", "SM_City_SkySlab", "SM_City_SkyStone")

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


# ------------------------------------------------------------------ materials
def new_material(name):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        # delete_all_material_expressions leaves some nodes behind (it removes while it walks the list), and their
        # links to the material outputs with them: delete one by one until nothing is left
        for _ in range(8):
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
    else:
        m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    return m


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def c1(m, v, x, y):
    return ex(m, unreal.MaterialExpressionConstant, x, y, r=float(v))


def c3(m, v, x, y):
    return ex(m, unreal.MaterialExpressionConstant3Vector, x, y, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))


def link(a, b, pin, out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_warning("%s could not link %s -> %s.%s" % (TAG, a.get_name(), b.get_name(), pin))


def lerp(m, a, b, alpha, x, y):
    e = ex(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    link(a, e, "A")
    link(b, e, "B")
    link(alpha, e, "Alpha")
    return e


def op2(m, cls, a, b, x, y):
    e = ex(m, cls, x, y)
    link(a, e, "A")
    link(b, e, "B")
    return e


def ramp(m, src, at, sharp, x, y, out=""):
    """saturate((src - at) * sharp): 0 below at, 1 just above it."""
    s = ex(m, unreal.MaterialExpressionSubtract, x, y, const_b=float(at))
    mel.connect_material_expressions(src, out, s, "A")
    k = ex(m, unreal.MaterialExpressionMultiply, x + 140, y, const_b=float(sharp))
    link(s, k, "A")
    sat = ex(m, unreal.MaterialExpressionSaturate, x + 280, y)
    link(k, sat, "")
    return sat


def world_noise(m, scale, lo, hi, x, y, levels=3):
    return ex(m, unreal.MaterialExpressionNoise, x, y, scale=float(scale), levels=levels, output_min=float(lo), output_max=float(hi))


def finish(m, base, rough, metal=None, spec=None, rough_out=""):
    mel.connect_material_property(base, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(rough, rough_out, MP.MP_ROUGHNESS)
    if metal is not None:
        mel.connect_material_property(metal, "", MP.MP_METALLIC)
    if spec is not None:
        mel.connect_material_property(spec, "", MP.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"   # made by td_ue_textured_materials.py; TD_Weather sets it
CITY_WET_HLSL = r"""
// rain (as WET_HLSL in td_ue_textured_materials.py, all of it at the street): porous stone darkens and loses its
// roughness; standing water collects in broad patches on flat ground, mirror-smooth and darker
float up = saturate(Up);
float w = saturate(Wet) * lerp(0.4, 1.0, up);
float p = saturate(Pud) * saturate((Pn - (1.0 - 0.5 * saturate(Pud))) * 8.0) * pow(up, 16.0);
OutRough = lerp(lerp(Rough, 0.22, w * 0.85), 0.03, p);
return Base * lerp(1.0, 1.0 - 0.5 * Porosity, w) * lerp(1.0, 0.8, p);
"""


def wet_stage(m, base, rough, porosity, puddles, normal=None):
    """Base colour and roughness under the rain; returns (node, node): its main output and OutRough. Dry if the
    weather collection is not made yet. The paving slabs (puddles) get td_ue_rain.py's ground instead: water lying in the
    sunken slabs, rings on it, and a normal."""
    if not eal.does_asset_exist(WEATHER_MPC):
        unreal.log_warning("%s %s: no %s yet (run td_ue_textured_materials.py), left dry" % (TAG, m.get_name(), WEATHER_MPC))
        return base, rough
    if puddles:
        os.environ["TD_RAIN_NO_RUN"] = "1"
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import td_ue_rain
        upz = ex(m, unreal.MaterialExpressionComponentMask, -200, -520, r=False, g=False, b=True, a=False)
        link(ex(m, unreal.MaterialExpressionVertexNormalWS, -350, -520), upz, "")
        g = td_ue_rain.ground(m, base, rough, normal, upz, porosity, c1(m, 0.0, -200, -600), True, 0, -400)
        if g is not None:
            mel.connect_material_property(g, "OutN", MP.MP_NORMAL)
            return g, g
    wmpc = eal.load_asset(WEATHER_MPC)
    c = ex(m, unreal.MaterialExpressionCustom, 0, -400, code=CITY_WET_HLSL,
           output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="TD wet")
    ins = []
    for n in ("Base", "Rough", "Up", "Pn", "Wet", "Pud", "Porosity"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    co = unreal.CustomOutput()
    co.set_editor_property("output_name", "OutRough")
    co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c.set_editor_property("additional_outputs", [co])
    link(base, c, "Base")
    link(rough, c, "Rough")
    up = ex(m, unreal.MaterialExpressionComponentMask, -200, -520, r=False, g=False, b=True, a=False)
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -350, -520), up, "")
    link(up, c, "Up")
    link(world_noise(m, 0.004, 0.0, 1.0, -200, -600), c, "Pn")
    for pname, pin, y in (("Wetness", "Wet", -680), ("Puddles", "Pud", -750)):
        if pin == "Pud" and not puddles:
            link(c1(m, 0.0, -200, y), c, pin)
            continue
        link(ex(m, unreal.MaterialExpressionCollectionParameter, -200, y, collection=wmpc, parameter_name=pname), c, pin)
    link(c1(m, porosity, -200, -820), c, "Porosity")
    return c, c


CITY_ROOM_HLSL = r"""
// A room behind every city window (interior mapping in world space): rooms 3.2 m wide along the facade, a storey tall
// and 4.2 m deep, walls, floor and ceiling in perspective, a door or wardrobe on some back walls, darker deeper in and
// in the corners, lit only by the window (a few have a lamp on). Seed is the window's own random number.
// Seed is made exact again first: interpolated, it differs a little from pixel to pixel, and the hash below turned that
// into glitter in the lit rooms.
float Sd = floor(Seed * 255.0 + 0.5) / 255.0;
float3 P = WPos / 100.0;
float3 Nw = normalize(N);
float3 Upw = float3(0.0, 0.0, 1.0);
float3 Rw = cross(Upw, Nw);
Rw = dot(Rw, Rw) < 0.25 ? float3(1.0, 0.0, 0.0) : normalize(Rw);
float3 d = -normalize(V);
float3 dl = float3(dot(d, Rw), dot(d, Upw), max(-dot(d, Nw), 0.02));
float3 pl = float3(dot(P, Rw), P.z, 0.0);
float W = 3.2, H = 3.0, D = 4.2;
float cx = floor(pl.x / W);
float cy = floor((pl.y - 0.15) / H);
float3 lo = float3(cx * W, cy * H + 0.15, 0.0);
float3 hi = lo + float3(W, H - 0.3, D);
float tx = dl.x > 0.0 ? (hi.x - pl.x) / max(dl.x, 1e-4) : (lo.x - pl.x) / min(dl.x, -1e-4);
float ty = dl.y > 0.0 ? (hi.y - pl.y) / max(dl.y, 1e-4) : (lo.y - pl.y) / min(dl.y, -1e-4);
float tz = (hi.z - pl.z) / dl.z;
float t = min(tx, min(ty, tz));
float3 h = pl + dl * t;
float3 u = saturate((h - lo) / (hi - lo));
float r1 = frac(sin(dot(float2(cx, cy) + Sd * 17.0, float2(12.9898, 78.233))) * 43758.5453);
float r2 = frac(r1 * 7.13 + 0.31);
float3 wall = lerp(float3(0.42, 0.38, 0.31), float3(0.30, 0.33, 0.34), r1) * lerp(0.7, 1.0, r2);
float3 col = wall;
if (t == tz)
{
    col = wall * 0.85;
    float door = step(abs(u.x - lerp(0.2, 0.8, r2)), 0.12) * step(u.y, 0.72) * step(0.35, r1);
    col = lerp(col, float3(0.20, 0.14, 0.09), door);
}
else if (t == ty)
{
    col = dl.y < 0.0 ? float3(0.11, 0.075, 0.05) * lerp(0.8, 1.1, r2) : float3(0.55, 0.54, 0.50);
}
float ao = saturate(min(min(u.x, 1.0 - u.x), min(u.y, 1.0 - u.y)) * 6.0 + 0.35);
float fall = lerp(1.0, 0.35, saturate(h.z / D));
float lampOn = step(0.9, r2);
float tv = step(0.965, r1) * (1.0 - lampOn);
col *= lerp(float3(1.0, 1.0, 1.0), float3(1.9, 1.5, 1.05), lampOn);   // a lamp left on: warmer, brighter
// returned as the albedo seen through the glass (it is lit by the same light as the facade, so it holds up under any
// exposure): a room gets only a small share of the daylight, and that light passes the glass twice
// on a dark day (Gloom) the few lit rooms glow, warm against the cold street, and here and there a TV's restless blue
float fl = 0.55 + 0.45 * sin(Time * 23.0 + r1 * 40.0) * sin(Time * 7.3 + r2 * 13.0);
Lamp = (float3(1.0, 0.6, 0.28) * lampOn * 3.0 + float3(0.35, 0.5, 0.85) * tv * fl * 2.0) * ao * fall * Gloom;
// Blackout: the power is out within about 220 m of the hole, building by building, the edge ragged and soft
float hd = length(WPos.xy / 100.0 - HoleC.xy / 100.0);
float2 bc = floor(WPos.xy / 1800.0);
float bj = frac(sin(dot(bc, float2(12.9898, 78.233))) * 43758.5453);
float br = 270.0 * saturate(Blackout) - 60.0;                                                  // it runs outwards as Blackout goes from 0 to 1
Lamp *= 1.0 - (1.0 - smoothstep(br, br + 20.0, hd + (bj - 0.5) * 64.0));
return col * Brightness * ao * fall;
"""


def hole_node(m, x, y):
    """The hole's centre, for the power cut: from the weather collection, because a mission that streams the city in turned
    and moved sets it there; a plain parameter until the collection has it."""
    if eal.does_asset_exist(WEATHER_MPC):
        mpc = eal.load_asset(WEATHER_MPC)
        if any(str(v.get_editor_property("parameter_name")) == "HoleCentre" for v in mpc.get_editor_property("vector_parameters")):
            return ex(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=mpc, parameter_name="HoleCentre")
    return ex(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name="HoleCentre", default_value=unreal.LinearColor(7930.0, -3126.0, 0.0, 0.0))


CITY_CURTAIN_HLSL = r"""
// what hangs in a city window, from its own number: nothing (most), drawn curtains in folds, net curtains, a slatted blind.
// Cover is how much of the room it hides. The folds fade with distance, or they would shimmer.
float s = floor(Seed * 255.0 + 0.5) / 255.0;
float away = saturate(Depth / 5000.0);
float u = UV.x, z = 1.0 - UV.y;
float fold = lerp(0.5 + 0.5 * sin(u * 47.0 + 1.8 * sin(u * 11.3 + s * 9.0) + s * 40.0), 0.5, away);
float k = frac(s * 97.0);
Cover = 0.0;
float3 c = float3(0.0, 0.0, 0.0);
if (s >= 0.60 && s < 0.78)
{
    c = k < 0.3 ? float3(0.135, 0.112, 0.082) : (k < 0.5 ? float3(0.060, 0.075, 0.100) : (k < 0.68 ? float3(0.130, 0.040, 0.036) : (k < 0.84 ? float3(0.058, 0.078, 0.050) : float3(0.110, 0.100, 0.095))));
    c *= 0.45 + 0.95 * fold;
    Cover = 1.0;
}
else if (s >= 0.78 && s < 0.92)
{
    c = float3(0.235, 0.230, 0.212) * (0.72 + 0.42 * fold);
    Cover = 0.78;
}
else if (s >= 0.92)
{
    float slat = lerp(frac(z / 0.052), 0.5, saturate(Depth / 1800.0));
    c = (k < 0.5 ? float3(0.25, 0.24, 0.215) : float3(0.14, 0.145, 0.15)) * (0.55 + 0.7 * slat);
    Cover = 0.92;
}
return c;
"""


def mat_window():
    # glass with the room behind it; vertex colour R is one random number per window: four in ten have curtains, nets
    # or a blind (CITY_CURTAIN_HLSL). Everything behind the glass is seen at a fraction of its real
    # brightness (the light crosses the glass twice and a room gets only a share of the daylight), so the panes read
    # darker than the brick, with the sky and the street reflected in them, as real windows do.
    m = new_material("M_City_Window")
    vc = ex(m, unreal.MaterialExpressionVertexColor, -1200, 0)
    behind = custom(m, CITY_CURTAIN_HLSL, "TD city curtains", ("UV", "Seed", "Depth"), ("Cover",), -600, -100)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, -150), behind, "UV")
    link(ex(m, unreal.MaterialExpressionPixelDepth, -900, -50), behind, "Depth")
    mel.connect_material_expressions(vc, "R", behind, "Seed")
    # the room behind the glass (interior mapping); not seen where curtains or a blind are drawn
    room = ex(m, unreal.MaterialExpressionCustom, -500, 450, code=CITY_ROOM_HLSL,
              output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="TD city room")
    ins = []
    for n in ("WPos", "V", "N", "Seed", "Brightness", "Time", "Gloom", "Blackout", "HoleC"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    room.set_editor_property("inputs", ins)
    co = unreal.CustomOutput()
    co.set_editor_property("output_name", "Lamp")
    co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    room.set_editor_property("additional_outputs", [co])
    link(ex(m, unreal.MaterialExpressionTime, -900, 680), room, "Time")
    for i, pname in enumerate(("Gloom", "Blackout")):
        if eal.does_asset_exist(WEATHER_MPC):
            link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 750 + 70 * i, collection=eal.load_asset(WEATHER_MPC),
                    parameter_name=pname), room, pname)
        else:
            link(c1(m, 0.0, -900, 750 + 70 * i), room, pname)
    link(hole_node(m, -900, 900), room, "HoleC")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 400), room, "WPos")
    link(ex(m, unreal.MaterialExpressionCameraVectorWS, -900, 470), room, "V")
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 540), room, "N")
    mel.connect_material_expressions(vc, "R", room, "Seed")
    link(c1(m, 0.22, -900, 610), room, "Brightness")
    base = ex(m, unreal.MaterialExpressionLinearInterpolate, -200, -150)
    link(room, base, "A")
    link(behind, base, "B")
    link(behind, base, "Alpha", "Cover")
    k = ex(m, unreal.MaterialExpressionLinearInterpolate, -350, 560, const_a=1.0, const_b=0.4)   # dimmer through a curtain
    link(behind, k, "Alpha", "Cover")
    glow = ex(m, unreal.MaterialExpressionMultiply, -200, 500)
    mel.connect_material_expressions(room, "Lamp", glow, "A")
    link(k, glow, "B")
    mel.connect_material_property(glow, "", MP.MP_EMISSIVE_COLOR)
    rough = c1(m, 0.06, -200, 180)                                                      # the glass is in front either way
    return finish(m, base, rough, spec=c1(m, 0.5, -200, 300))                           # F0 0.04: plain glass


FASCIA_HLSL = r"""
// one paint colour per shop fascia, from the colours British shopfronts are painted: vertex colour R is the shop's own
// number, the instance's random number shifts it so the same terrace kit is painted differently down the street
float k = frac(R * 7.31 + I * 3.17);
int i = (int)floor(k * 10.0);
float3 c = float3(0.012, 0.012, 0.013);                      // black
if (i == 1) c = float3(0.028, 0.075, 0.045);                 // bottle green
else if (i == 2) c = float3(0.11, 0.02, 0.022);              // oxblood
else if (i == 3) c = float3(0.018, 0.03, 0.07);              // navy
else if (i == 4) c = float3(0.50, 0.46, 0.36);               // cream
else if (i == 5) c = float3(0.10, 0.125, 0.14);              // slate blue-grey
else if (i == 6) c = float3(0.30, 0.025, 0.018);             // pillar-box red
else if (i == 7) c = float3(0.58, 0.58, 0.55);               // white
else if (i == 8) c = float3(0.018, 0.07, 0.075);             // dark teal
else if (i == 9) c = float3(0.035, 0.035, 0.04);             // charcoal
return c;
"""


def mat_fascia():
    # painted timber shop fascias, one colour per shop, dulled and dirty from the street
    m = new_material("M_City_Fascia")
    paint = ex(m, unreal.MaterialExpressionCustom, -700, 0, code=FASCIA_HLSL,
               output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="TD fascia paint")
    ins = []
    for n in ("R", "I"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    paint.set_editor_property("inputs", ins)
    vc = ex(m, unreal.MaterialExpressionVertexColor, -1000, 0)
    mel.connect_material_expressions(vc, "R", paint, "R")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -1000, 120), paint, "I")
    dirt = world_noise(m, 0.012, 0.78, 1.04, -700, 160)
    base = op2(m, unreal.MaterialExpressionMultiply, paint, dirt, -400, 60)
    rough = world_noise(m, 0.02, 0.56, 0.74, -400, 220)
    return finish(m, base, rough, spec=c1(m, 0.5, -400, 320))


FRONTS = "/Game/TheDrop/City/Fronts/Materials/"        # td_ue_fronts.py makes the walls, frames, doors and stone of the shops and terraces
FRONT_SLOTS = {"M_HC_Brick": "MI_Front_Wall", "M_HC_Plaster": "MI_Front_Wall", "M_HC_Concrete": "MI_Front_Stone", "M_HC_FramePaint": "MI_Front_Frame",
               "M_HC_SteelPaint": "MI_Front_Door"}
ROOFS = "/Game/TheDrop/City/Roofs/Materials/"          # td_ue_roofs.py makes the slates and the roof felt, one instance per building


def from_roofs(name, stand_in):
    """A material that td_ue_roofs.py owns: what it made stays as it is (run that script again after changing wet_stage);
    a plain stand-in only until it has run."""
    path = MAT_DIR + "/" + name
    return eal.load_asset(path) if eal.does_asset_exist(path) else stand_in()


def mat_slate():
    m = new_material("M_City_Slate")
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 100)
    v = ex(m, unreal.MaterialExpressionComponentMask, -1150, 100, r=False, g=True, b=False, a=False)
    link(tc, v, "")
    rows = ex(m, unreal.MaterialExpressionMultiply, -1000, 100, const_b=4.0)
    link(v, rows, "A")
    fr = ex(m, unreal.MaterialExpressionFrac, -880, 100)
    link(rows, fr, "")
    line = ramp(m, fr, 0.9, 25.0, -760, 100)
    dark = ex(m, unreal.MaterialExpressionOneMinus, -420, 100)
    k = ex(m, unreal.MaterialExpressionMultiply, -560, 100, const_b=0.45)
    link(line, k, "A")
    link(k, dark, "")
    n = world_noise(m, 0.02, 0.78, 1.15, -700, -150)
    base = op2(m, unreal.MaterialExpressionMultiply, c3(m, (0.085, 0.09, 0.10), -560, -260), n, -400, -200)
    base = op2(m, unreal.MaterialExpressionMultiply, base, dark, -250, -100)
    base, rough = wet_stage(m, base, c1(m, 0.55, -250, 150), 0.35, False)
    return finish(m, base, rough, spec=c1(m, 0.5, -250, 230), rough_out="OutRough" if rough is base else "")


def mat_paving():
    # 600 mm concrete slabs in world XY: joints, cracks, tarmac dabs, gum, green at the wall's foot (td_road_surface.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from td_road_surface import paving_stage
    m = new_material("M_City_Paving")
    s = paving_stage(m)
    mel.connect_material_property(s, "OutN", MP.MP_NORMAL)
    dry = ex(m, unreal.MaterialExpressionMultiply, -500, 120, const_b=1.0)
    link(s, dry, "A", "OutRough")
    base, rough = wet_stage(m, s, dry, 0.8, True, (s, "OutN"))
    return finish(m, base, rough, rough_out="OutRough" if rough is base else "")


def mat_soil():
    # the sides of the hole: fill and topsoil, yellow-brown clay, sandstone, then dark wet limestone below 35 m
    m = new_material("M_City_Soil")
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
    z = ex(m, unreal.MaterialExpressionComponentMask, -1450, 0, r=False, g=False, b=True, a=False)
    link(wp, z, "")
    d = ex(m, unreal.MaterialExpressionMultiply, -1300, 0, const_b=-0.01)
    link(z, d, "A")
    a1 = ramp(m, d, 1.5, 2.0, -1150, -200)
    a2 = ramp(m, d, 9.0, 0.5, -1150, 0)
    a3 = ramp(m, d, 35.0, 0.2, -1150, 200)
    col = lerp(m, c3(m, (0.085, 0.066, 0.05), -700, -420), c3(m, (0.21, 0.15, 0.095), -700, -340), a1, -520, -380)
    col = lerp(m, col, c3(m, (0.23, 0.215, 0.19), -520, -260), a2, -360, -320)
    col = lerp(m, col, c3(m, (0.11, 0.11, 0.12), -360, -200), a3, -200, -260)
    bands = ex(m, unreal.MaterialExpressionMultiply, -1150, 360, const_b=2.3)
    link(d, bands, "A")
    sn = ex(m, unreal.MaterialExpressionSine, -1000, 360)
    link(bands, sn, "")
    band = ex(m, unreal.MaterialExpressionConstantBiasScale, -880, 360, bias=11.5, scale=0.08)   # 0.84 .. 1.0
    link(sn, band, "")
    n = world_noise(m, 0.012, 0.75, 1.12, -880, 480)
    k = op2(m, unreal.MaterialExpressionMultiply, band, n, -700, 420)
    base = op2(m, unreal.MaterialExpressionMultiply, col, k, -120, -150)
    # wetter and darker all the way down: 150 m below the street the walls are nearly black
    dk = ramp(m, d, 0.0, 1.0 / 110.0, -1150, 600)
    deep = lerp(m, c1(m, 1.0, -360, 560), c1(m, 0.16, -360, 640), dk, -200, 600)
    base = op2(m, unreal.MaterialExpressionMultiply, base, deep, 40, -100)
    rough = lerp(m, c1(m, 0.92, -360, 300), c1(m, 0.45, -360, 380), a3, -150, 330)
    return finish(m, base, rough)


def mat_flat(name, color, rough, metal=0.0, spec=0.5):
    m = new_material(name)
    return finish(m, c3(m, color, -400, 0), c1(m, rough, -400, 150), c1(m, metal, -400, 230), c1(m, spec, -400, 310))


GALV_HLSL = r"""
// hot-dip zinc that has stood in the rain for years: grey in clouds a hand wide, chalky here and there, a freckle of rust
struct TDZinc
{
    float H(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
    float N(float3 p)
    {
        float3 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(lerp(H(i), H(i + float3(1, 0, 0)), f.x), lerp(H(i + float3(0, 1, 0)), H(i + float3(1, 1, 0)), f.x), f.y),
                    lerp(lerp(H(i + float3(0, 0, 1)), H(i + float3(1, 0, 1)), f.x), lerp(H(i + float3(0, 1, 1)), H(i + float3(1, 1, 1)), f.x), f.y), f.z);
    }
};
TDZinc Z;
float a = Z.N(P / 31.0), b = Z.N(P / 5.3 + 7.0), c = lerp(Z.N(P / 1.3 + 3.0), 0.5, saturate(length(P - Cam) / 1500.0));      // the finest of it only from near
float cloud = a * 0.45 + b * 0.35 + c * 0.20;
float chalk = saturate((cloud - 0.54) * 5.0), rust = saturate((b * 0.55 + c * 0.45 - 0.74) * 9.0);
float3 col = lerp(float3(0.27, 0.28, 0.29), float3(0.45, 0.455, 0.46), saturate(cloud * 1.6 - 0.3));
col = lerp(col, float3(0.29, 0.29, 0.28), chalk * 0.55);                                  // no brighter than the metal: in the sun it looked like peeling paint
col = lerp(col, float3(0.13, 0.058, 0.026), rust * 0.8);
float w = saturate(Wet);
OutMetal = 0.85 * (1.0 - 0.22 * chalk) * (1.0 - rust);
OutRough = lerp(lerp(lerp(0.50, 0.76, chalk), 0.86, rust), 0.30, w * 0.55);
return col * lerp(1.0, 0.80, w);
"""


def mat_galv():
    """Fences, posts, brackets, gutters' straps: whatever was dipped in zinc."""
    m = new_material("M_City_Galv")
    k = custom(m, GALV_HLSL, "TD old zinc", ("P", "Cam", "Wet"), ("OutRough", "OutMetal"), -500, 0)
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 0), k, "P")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -900, 100), k, "Cam")
    wet = eal.does_asset_exist(WEATHER_MPC)
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 200, collection=eal.load_asset(WEATHER_MPC), parameter_name="Wetness") if wet else c1(m, 0.0, -900, 200), k, "Wet")
    mel.connect_material_property(k, "OutMetal", MP.MP_METALLIC)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    return finish(m, k, k, rough_out="OutRough")


LINES = {"M_City_LineWhite": (0.62, 0.61, 0.58), "M_City_LineYellow": (0.54, 0.37, 0.055)}       # td_ue_rain.py makes them too
LINE_HLSL = r"""
// Road paint that has been driven on for years: thermoplastic, worn off the tops of the stones first, thin in patches, cracked across, grey
// with rubber. Where it has gone the photographed tarmac shows (T, and Low, the same blurred). No line has the same holes as the next.
struct TDLine
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDLine R;
float2 X = P.xy;
float pix = max(length(P - Cam), 1.0) * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float low = max(dot(Low, float3(0.3333, 0.3333, 0.3333)), 0.02), grain = dot(T, float3(0.3333, 0.3333, 0.3333)) / low;
float n1 = R.N(X / 95.0), n2 = R.N(X / 27.0 + 7.7), n3 = R.N(X / 6.0 + 3.1), n4 = R.N(X / 1.6);
float thin = 0.27 + 0.70 * (n1 - 0.40) + 0.46 * (n2 - 0.5) + 0.30 * (n3 - 0.5) + 0.20 * (n4 - 0.5) + 0.34 * (grain - 1.0);
float gone = saturate((thin - 0.40) / (0.09 + 0.10 * pix));
// it breaks across, every hand's width or so, and the pieces' edges crumble
float2 C = X / 11.0 + (float2(R.N(X / 14.0), R.N(X / 14.0 + 9.3)) - 0.5) * 1.6;
float cr = min(abs(frac(C.x) - 0.5), abs(frac(C.y * 0.63) - 0.5)) * 11.0;
gone = max(gone, saturate((0.05 + 0.22 * n3 - cr) / (0.05 + pix)) * saturate(0.35 / (0.15 + pix)) * step(0.42, n2));
float3 road = T * 0.106 / low;
float3 paint = Tint * (0.94 + 0.10 * (grain - 1.0)) * lerp(0.72, 1.0, n2) * lerp(float3(0.88, 0.87, 0.85), float3(1.0, 1.0, 1.0), n1);
paint = lerp(paint, float3(0.13, 0.125, 0.115), 0.16 + 0.22 * n1 * n3);
OutRough = lerp(0.68, 0.90, gone);
return lerp(paint, road, gone * 0.94);
"""


def mat_line(name, color, rough):
    """Road paint (LINE_HLSL), under the same water as the asphalt round it (td_ue_rain.py's ground), so a puddle covers the line too."""
    os.environ["TD_RAIN_NO_RUN"] = "1"
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import td_ue_rain
    m = new_material(name)
    upz = ex(m, unreal.MaterialExpressionComponentMask, -600, 300, r=False, g=False, b=True, a=False)
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -750, 300), upz, "")
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -1700, 0)
    xy = ex(m, unreal.MaterialExpressionComponentMask, -1550, 0, r=True, g=True, b=False, a=False)
    link(wp, xy, "")
    uv = ex(m, unreal.MaterialExpressionMultiply, -1400, 0, const_b=1.0 / 400.0)                    # as the tile lies on the road itself
    link(xy, uv, "A")
    tar = eal.load_asset("/Game/TheDrop/Textures/HC/T_HC_Asphalt_BC")
    t = ex(m, unreal.MaterialExpressionTextureSample, -1200, -100, texture=tar, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    low = ex(m, unreal.MaterialExpressionTextureSample, -1200, 150, texture=tar, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
             mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=6)
    link(uv, t, "UVs")
    link(uv, low, "UVs")
    p = custom(m, LINE_HLSL, "TD road paint", ("T", "Low", "Tint", "P", "Cam"), ("OutRough",), -900, 0)
    link(t, p, "T", "RGB")
    link(low, p, "Low", "RGB")
    link(c3(m, color, -1200, 380), p, "Tint")
    link(wp, p, "P")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -1200, 480), p, "Cam")
    dry = ex(m, unreal.MaterialExpressionMultiply, -650, 120, const_b=float(rough) / 0.68)            # ground() takes a node's first output
    link(p, dry, "A", "OutRough")
    g = td_ue_rain.ground(m, p, dry, None, upz, 0.25, c1(m, 0.0, -600, 200), False, 0, 0)
    if g is None:
        return finish(m, p, dry)
    mel.connect_material_property(g, "OutN", MP.MP_NORMAL)
    return finish(m, g, g, spec=c1(m, 0.5, -200, 200), rough_out="OutRough")


def mat_noisy(name, a, b, scale, rough):
    m = new_material(name)
    n = world_noise(m, scale, 0.0, 1.0, -800, 0)
    base = lerp(m, c3(m, a, -600, -200), c3(m, b, -600, -100), n, -300, -150)
    return finish(m, base, c1(m, rough, -300, 150))


def mat_garden():
    # winter turf, mud and moss, from td_ue_plants.py (it owns the plants and their textures); two tones of noise until those are in
    try:
        import sys
        sys.path.insert(0, os.path.join(ROOT, "unreal", "Python"))
        os.environ["TD_PLANTS_NO_RUN"] = "1"
        import td_ue_plants
        return td_ue_plants.garden_material()
    except Exception as e:  # noqa
        unreal.log_warning("%s the garden's turf is not there yet (%s)" % (TAG, e))
        return mat_noisy("M_City_Garden", (0.05, 0.072, 0.028), (0.09, 0.075, 0.055), 0.01, 0.95)


def mat_carpaint():
    # one colour per parked car, from the colours you actually see on a British street
    m = new_material("M_City_CarPaint")
    r = ex(m, unreal.MaterialExpressionPerInstanceRandom, -1400, 0)
    cols = [(0.55, 0.56, 0.58), (0.012, 0.012, 0.013), (0.72, 0.72, 0.70), (0.02, 0.035, 0.10), (0.30, 0.02, 0.02),
            (0.15, 0.16, 0.17), (0.03, 0.06, 0.035), (0.06, 0.14, 0.33), (0.40, 0.40, 0.42), (0.012, 0.012, 0.013)]
    col = c3(m, cols[0], -1000, -400)
    for i, c in enumerate(cols[1:], 1):
        a = ramp(m, r, i / float(len(cols)), 2000.0, -1250, -400 + i * 90)
        col = lerp(m, col, c3(m, c, -850, -400 + i * 90), a, -650 + i * 40, -400 + i * 90)
    return finish(m, col, c1(m, 0.28, -300, 300), c1(m, 0.55, -300, 380), c1(m, 0.6, -300, 460))


CARS_DIR = "/Game/TheDrop/City/Cars"
CAR_PALETTE = [(0.55, 0.56, 0.58), (0.012, 0.012, 0.013), (0.72, 0.72, 0.70), (0.02, 0.035, 0.10), (0.30, 0.02, 0.02),
               (0.15, 0.16, 0.17), (0.03, 0.06, 0.035), (0.06, 0.14, 0.33), (0.40, 0.40, 0.42), (0.012, 0.012, 0.013)]


def car_texture(fname, kind, flip_green=False):
    """export/city/cars/<fname> -> CARS_DIR/Textures, re-imported only when the PNG changed."""
    src = os.path.join(CITY, "cars", fname)
    name = fname[:-4]
    path = CARS_DIR + "/Textures/" + name
    st = os.stat(src)
    stamp = "%d:%d:%s" % (st.st_size, int(st.st_mtime), kind)
    if eal.does_asset_exist(path):
        tex = eal.load_asset(path)
        if eal.get_metadata_tag(tex, "TD_SourceStamp") == stamp:
            return tex
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", CARS_DIR + "/Textures"), ("destination_name", name),
                 ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(path)
    if kind == "base":
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    elif kind == "mr":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    else:
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", bool(flip_green))      # glTF normals are OpenGL (+Y)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    eal.set_metadata_tag(tex, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    return tex


CAR_BODY_HLSL = r"""
// A parked car but for its panes: bodywork, trim, lamps (Kind 0) and wheels (Kind 1). Where the texture's own metal-rough map says lacquered
// (roughness 0.1, no metal), or everywhere with UsePal, the bodywork takes this car's colour: a base coat, with aluminium flake in the silvers,
// greys and some blues, under a clear coat. The painted-on shading of the texture is left out, only its shut lines stay.
// Dirt, in the car's own frame (cm, nose to +x, wheels on z = 0): the road's film climbs from the sills, rings the wheel arches, fans out
// behind each wheel and covers the tail; dust settles on what faces up, thicker near the hole; brake dust sits on the wheels, more in front.
const float3 W = float3(0.30, 0.59, 0.11);
const float3 PAL[10] = { float3(0.52, 0.53, 0.55), float3(0.010, 0.010, 0.011), float3(0.70, 0.70, 0.68), float3(0.011, 0.022, 0.062), float3(0.29, 0.016, 0.016),
                         float3(0.13, 0.14, 0.15), float3(0.020, 0.050, 0.028), float3(0.045, 0.115, 0.29), float3(0.38, 0.38, 0.40), float3(0.010, 0.010, 0.011) };
const float FLAKE[10] = { 0.62, 0.0, 0.0, 0.40, 0.0, 0.60, 0.0, 0.50, 0.62, 0.25 };
int k = (int)min(Rnd * 10.0, 9.0);
float gray = dot(T, W), low = dot(TLow, W);
float paint = saturate(max(UsePal, saturate((0.25 - MR.g) * 20.0) * saturate((0.10 - MR.b) * 30.0) * Body));
float most = max(T.r, max(T.g, T.b));
paint = max(paint, saturate(((most - min(T.r, min(T.g, T.b))) / max(most, 0.02) - 0.35) * 5.0) * Body);     // the pack's own loud colour, at the edge of the trim
float gap = saturate((0.74 - gray / max(low, 0.0015)) * 3.2) * (1.0 - UsePal);
float3 c = lerp(T * (gray < 0.05 ? 0.62 : 1.0), PAL[k] * (1.0 - 0.92 * gap), paint);              // plastic trim, black
float metal = lerp(MR.b * (1.0 - UsePal), FLAKE[k], paint), r = lerp(clamp(MR.g, 0.48, 0.95), FLAKE[k] > 0.1 ? 0.32 : 0.48, paint);       // plastic trim that has seen ten winters is grey and dull
float coat = paint * (1.0 - gap), age = frac(Rnd * 3.17), dirty = lerp(0.62, 1.0, frac(Rnd * 5.3));
OutCoatRough = 0.030 + 0.050 * M.r * (0.4 + 0.6 * age) + 0.018 * age;
float nearHole = 1.0 - saturate((length(WPos.xy - float2(%(hx).1f, %(hy).1f)) - %(near).1f) / %(span).1f);
float up = saturate((Nl.z - 0.35) / 0.55), side = saturate((abs(Nl.y) - 0.25) * 2.2), tail = saturate((-Nl.x - 0.25) * 2.2), nose = saturate((Nl.x - 0.45) * 2.0);
float2 pf = float2(L.x - Wheels.x, L.z - Wheels.z), pr = float2(L.x - Wheels.y, L.z - Wheels.z);
float2 w = dot(pf, pf) < dot(pr, pr) ? pf : pr;
float rad = length(w) / Wheels.w;
[branch] if (Kind > 0.5)
{
    // the wheel: a brown-black film of brake dust on the rim, thickest where the spokes meet it; the tyre grey with the road
    float rim = saturate((0.70 - rad) * 18.0), brake = lerp(0.14, 0.58, frac(Rnd * 9.1)) * (dot(pf, pf) < dot(pr, pr) ? 1.0 : 0.62);
    float film = saturate(brake * (0.55 + 0.70 * saturate(rad / 0.66) * (1.0 - saturate(gray * 2.2))) * (0.70 + 0.6 * M.b));
    float3 rimC = lerp(T * float3(1.0, 0.97, 0.92), float3(0.060, 0.047, 0.036) * (0.5 + 1.0 * saturate(gray * 2.0)), film * 0.92);
    float grime = saturate((0.30 + 0.55 * M.g) * dirty);
    float3 tyre = lerp(float3(0.017, 0.017, 0.018), float3(0.098, 0.088, 0.075), grime * 0.55);
    OutMetal = MR.b * rim * (1.0 - film * 0.85);
    OutRough = lerp(0.88, lerp(max(MR.g * 0.8, 0.40), 0.80, film), rim);
    OutCoat = 0.0;
    c = lerp(tyre, rimC, rim);
    c = lerp(c, c * 0.62, Wet);
    OutRough = lerp(OutRough, OutRough * 0.55, Wet);
    return c;
}
// the film up from the sill, with runs and splashes in its upper edge
float top = lerp(38.0, 74.0, dirty) + 34.0 * (M.g - 0.38) + 10.0 * (Blotch - 0.5);
float film = saturate((top - L.z) / 40.0);
film = film * (0.45 + 0.55 * film) * (side + 0.8 * nose + tail);
// round the arches and behind the wheels, as high as the tyre throws it
float ring = saturate(1.0 - (rad - 1.10) * 2.6) * side;
float back = -w.x - Wheels.w * 0.8;
float fan = saturate(back / 8.0) * exp(-max(back, 0.0) / 52.0) * saturate((Wheels.z + 26.0 + 0.25 * back + 36.0 * (M.g - 0.38) - L.z) / 24.0) * side;
float behind = tail * saturate((124.0 - L.z) / 90.0) * saturate((Wheels.y + 12.0 - L.x) / 24.0) * 0.62;      // the tail, not the backs of the mirrors
float road = saturate(max(max(film, 0.80 * ring), max(fan, behind)) * dirty * (0.62 + 1.15 * M.g));
float dust = saturate((lerp(0.02, 0.15, frac(Rnd * 13.7)) + 0.30 * nearHole * nearHole) * (0.05 + 0.95 * up * up) * (0.55 + 0.9 * M.b) * lerp(0.7, 1.2, Blotch) * lerp(0.55, 1.0, paint)) * (1.0 - 0.85 * Wet);
road *= 1.0 - 0.25 * Wet;
float d = saturate(road + dust);
float3 dc = lerp(float3(0.30, 0.282, 0.25), float3(0.082, 0.074, 0.063) * lerp(0.80, 1.20, M.b), saturate(road / max(d, 1e-3)));
dc *= 1.0 - 0.52 * Wet;
c = lerp(c, dc, d * 0.84);
OutMetal = metal * (1.0 - d);
OutRough = lerp(r, lerp(0.90, 0.35, Wet), saturate(d * 1.5));
// the film is matt and lies on the lacquer; a little dust only blurs it. Rain stands on it in beads
OutCoat = coat * saturate(1.0 - 1.25 * d);
OutCoatRough = saturate(OutCoatRough + 0.45 * d + Wet * (0.05 * M.a - 0.01));
return c;
"""

def custom(m, code, desc, inputs, outputs, x, y, out_type=None):
    """A Custom node with named inputs and extra float outputs."""
    c = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, description=desc,
           output_type=out_type or unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    return c


def hole_centre():
    try:
        with open(os.path.join(CITY, "TD_City_Layout.json")) as fh:
            c = json.load(fh)["hole"]["center_cm"]
        return float(c[0]), float(c[1])
    except Exception as e:  # noqa
        unreal.log_warning("%s no hole centre for the car dust (%s): dust is the same everywhere" % (TAG, e))
        return 1.0e7, 1.0e7


def car_frame(m, x, y):
    """Where on the car (cm, nose to +x, wheels on z = 0), which way it faces and where the camera is, in the car's own frame, and the
    world position: four nodes."""
    S, V, W = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    wp = ex(m, unreal.MaterialExpressionWorldPosition, x, y)
    out = []
    for i, src in enumerate((wp, ex(m, unreal.MaterialExpressionCameraPositionWS, x, y + 220))):
        tp = ex(m, unreal.MaterialExpressionTransformPosition, x + 220, y + 220 * i)
        tp.set_editor_property("transform_source_type", S.TRANSFORMPOSSOURCE_WORLD)
        tp.set_editor_property("transform_type", getattr(S, "TRANSFORMPOSSOURCE_INSTANCE", S.TRANSFORMPOSSOURCE_LOCAL))
        link(src, tp, "")
        out.append(tp)
    tn = ex(m, unreal.MaterialExpressionTransform, x + 220, y + 110)
    tn.set_editor_property("transform_source_type", V.TRANSFORMSOURCE_WORLD)
    tn.set_editor_property("transform_type", getattr(W, "TRANSFORM_INSTANCE", W.TRANSFORM_LOCAL))
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, x, y + 110), tn, "")
    return out[0], tn, out[1], wp


CAR_UV_HLSL = r"""
// the marks texture laid over the car, 1.5 m to the tile, from above, from the side or from the end; no two cars alike
float2 uv = abs(Nl.z) > 0.62 ? L.xy : (abs(Nl.x) > 0.68 ? L.yz : L.xz);
return uv * float2(1.0, -1.0) / 150.0 + float2(frac(Rnd * 17.3), frac(Rnd * 29.7));
"""


def car_marks(m, L, Nl, rnd, x, y):
    uv = custom(m, CAR_UV_HLSL, "TD car marks uv", ("L", "Nl", "Rnd"), (), x, y, unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    for n, pin in ((L, "L"), (Nl, "Nl"), (rnd, "Rnd")):
        link(n, uv, pin)
    t = ex(m, unreal.MaterialExpressionTextureSample, x + 200, y, texture=car_texture("T_City_CarMarks.png", "mr"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv, t, "UVs")
    return t


def car_wet(m, x, y):
    """The weather's Wetness, or nothing if there is no weather collection yet."""
    if not eal.does_asset_exist(WEATHER_MPC):
        return c1(m, 0.0, x, y)
    return ex(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=eal.load_asset(WEATHER_MPC), parameter_name="Wetness")


CAR_GLASS_HLSL = r"""
// A parked car's glass. The panes are opaque (Nanite), so what lies behind them is worked out here: the ray goes on through the pane into a
// cabin made of the car's own measures (Cab0: windscreen, foot x z and head x z; Cab1: rear window; Cab2: sides, half width and height at foot
// and head; Cab3: the pillars and the ends of the side windows; cm). It ends at a seat, the wheel (on the right), the dark floor, the lining, or
// at one of the other windows, which show the grey light of the street beyond. All of it dim: the mirror on top is what one sees first.
struct TDCabin
{
    float Ell(float3 p, float3 d, float3 c, float3 r)
    {
        float3 o = (p - c) / r, v = d / r;
        float a = dot(v, v), b = dot(o, v), q = b * b - a * (dot(o, o) - 1.0);
        return (q < 0.0 || b > 0.0) ? 1e5 : (-b - sqrt(q)) / a;
    }
};
TDCabin C;
float3 d = normalize(L - Cl), p = L;
float zb = Cab2.y, zt = Cab2.w, m = (Cab2.z - Cab2.x) / max(zt - zb, 1.0);
float s = d.y > 0.0 ? 1.0 : -1.0;
float ts = (s * (Cab2.x + m * (p.z - zb)) - p.y) / (abs(d.y - s * m * d.z) < 1e-4 ? 1e-4 : d.y - s * m * d.z);
float4 E = d.x > 0.0 ? Cab0 : Cab1;
float k = (E.z - E.x) / max(E.w - E.y, 1.0);
float te = (E.x + k * (p.z - E.y) - p.x) / (abs(d.x - k * d.z) < 1e-4 ? 1e-4 : d.x - k * d.z);
float tz = (d.z < 0.0 ? zb - 14.0 - p.z : zt + 3.0 - p.z) / (abs(d.z) < 1e-4 ? 1e-4 : d.z);
ts = ts > 1.0 ? ts : 1e5;
te = te > 1.0 ? te : 1e5;
tz = tz > 0.5 ? tz : 1e5;
float t = min(min(ts, te), tz);
float3 q = p + d * t;
float hi = saturate((q.z - zb) / max(zt - zb, 1.0));
float3 street = float3(0.036, 0.040, 0.044) * lerp(0.70, 1.45, hi);
float3 c = float3(0.0045, 0.0045, 0.005);                                                      // the floor, the doors
if (t == tz)
    c = d.z > 0.0 ? float3(0.018, 0.0175, 0.0165) : ((q.x > lerp(Cab0.z, Cab0.x, 0.30)) ? float3(0.009, 0.009, 0.009) : c);     // lining; dashboard
else if (t == ts)
{
    float open = saturate((q.z - zb - 2.0) * 0.8) * saturate((zt - 4.0 - q.z) * 0.8) * saturate((q.x - Cab3.z - 6.0) * 0.5) * saturate((Cab3.w - 4.0 - 1.1 * (q.z - zb) - q.x) * 0.5);
    open *= saturate((abs(q.x - Cab3.x) - 4.5) * 0.8) * saturate((abs(q.x - Cab3.y) - 5.5) * 0.8);
    c = lerp(c, street, open);
}
else
    c = lerp(c, street, saturate((q.z - E.y - 3.0) * 0.6) * saturate((E.w - 4.0 - q.z) * 0.6) * saturate((Cab2.x - 9.0 - abs(q.y)) * 0.4));
// two front seats with headrests, the back seat; the driver sits on the right
float xs = lerp(Cab0.z, Cab3.x > -400.0 ? Cab3.x : Cab0.z - 60.0, 0.72), xr = max(Cab1.z + 22.0, xs - 92.0);
float3 hit = float3(0.0, 0.0, 1.0);
float tn = 1e5;
[unroll] for (int i = 0; i < 5; i++)
{
    float y = i < 2 ? -36.0 : 36.0;
    float3 cc = i == 4 ? float3(xr, 0.0, zb - 9.0) : ((i & 1) ? float3(xs - 10.0, y, zb + 15.0) : float3(xs - 4.0, y, zb - 22.0));
    float3 rr = i == 4 ? float3(11.0, 58.0, 20.0) : ((i & 1) ? float3(5.0, 13.0, 9.0) : float3(9.0, 25.0, 32.0));
    float te2 = C.Ell(p, d, cc, rr);
    if (te2 < tn) { tn = te2; hit = (p + d * te2 - cc) / (rr * rr); }
}
if (tn < t)
{
    float3 cloth = frac(Rnd * 6.7) > 0.6 ? float3(0.019, 0.018, 0.017) : float3(0.010, 0.010, 0.0115);
    c = cloth * (0.45 + 0.75 * saturate(normalize(hit).z));
    t = tn;
}
float3 wn = normalize(float3(-0.90, 0.0, 0.44)), wc = float3(lerp(Cab0.z, Cab0.x, 0.10), 36.0, zb - 3.0);
float tw = dot(wc - p, wn) / (abs(dot(d, wn)) < 1e-4 ? 1e-4 : dot(d, wn));
if (tw > 0.0 && tw < t)
    c = lerp(c, float3(0.006, 0.006, 0.006), saturate(2.2 - abs(length(p + d * tw - wc) - 17.5)));
c *= (L.x < Cab3.x && frac(Rnd * 3.7) > 0.62) ? 0.22 : 0.72;                                    // green-grey glass; some have dark panes behind
c *= float3(0.44, 0.50, 0.53);                                                                 // the pane stands in the sun, the cabin behind it does not
// the dust: thin, gathered along the foot of the panes and in what the wipers do not reach; the back window gets the road's spray
float up = saturate((Nl.z - 0.12) / 0.50);
float nearHole = 1.0 - saturate((length(WPos.xy - float2(%(hx).1f, %(hy).1f)) - %(near).1f) / %(span).1f);
float amount = (lerp(0.12, 0.60, frac(Rnd * 13.7)) + 0.35 * nearHole * nearHole) * (1.0 - 0.8 * Wet);
float mott = lerp(0.65, 1.25, Blotch) * (0.6 + 0.8 * M.b);
float f = 0.006 + 0.026 * amount * (0.35 + 0.65 * up) * mott;
float foot = saturate((zb + 14.0 - L.z) / 14.0);
f += 0.15 * amount * foot * foot * mott;
if (Nl.x > 0.28 && up > 0.05)
{
    float2 g = float2(L.y, (L.z - Cab0.y - 4.0) / max(Nl.x, 0.3));                               // on the windscreen: across, and up along the glass
    float2 q1 = g - float2(-10.0, -5.0), q2 = g - float2(44.0, -5.0);
    float r1 = length(q1), r2 = length(q2);
    float in1 = saturate((56.0 - r1) * 0.7) * saturate((r1 - 6.0) * 0.12) * saturate((q1.y + 1.0) * 0.5);
    float in2 = saturate((52.0 - r2) * 0.7) * saturate((r2 - 6.0) * 0.12) * saturate((q2.y + 1.0) * 0.5);
    float wiped = max(in1, in2);
    float line_ = max(in1 * saturate(1.0 - abs(r1 - 54.5) * 0.9) * (1.0 - in2), in2 * saturate(1.0 - abs(r2 - 50.5) * 0.9) * (1.0 - in1));       // the ridge each blade pushed up
    float streak = 0.5 + 0.5 * sin((in1 > in2 ? r1 : r2) * 2.9 + 7.0 * Blotch);
    f = lerp(f + 0.13 * amount * mott, f * 0.45 + 0.014 * amount * streak * streak, wiped) + 0.09 * amount * line_;
    // a resident's permit inside the corner
    float2 pt = g - float2(-Cab2.x + 24.0, 7.0);
    if (frac(Rnd * 11.3) < 0.55 && abs(pt.x) < 5.2 && abs(pt.y) < 3.7)
        c = abs(pt.y - 2.4) < 0.9 ? float3(0.05, 0.11, 0.26) : float3(0.34, 0.35, 0.34) * (frac(pt.y * 0.9) < 0.28 && abs(pt.x) < 4.0 ? 0.45 : 1.0);
}
else if (Nl.x < -0.28)
    f += 0.11 * amount * mott * (0.5 + M.g);
else
    f += 0.030 * amount * mott * saturate((M.g - 0.35) * 2.0);
f = saturate(f);
OutRough = lerp(0.012, 0.38, saturate(f * 1.4 - 0.02)) + 0.05 * Wet * M.a;                       // a thin film dims the mirror, it does not blur it
return lerp(c, float3(0.20, 0.19, 0.172), f);
"""


def mat_car_glass():
    """Car glass, opaque so the cars stay Nanite: see CAR_GLASS_HLSL. The cabin's measures are parameters, one instance per model."""
    m = new_material("M_City_CarGlass")
    hx, hy = hole_centre()
    L, Nl, Cl, wp = car_frame(m, -1200, 0)
    rnd = ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 460)
    M = car_marks(m, L, Nl, rnd, -700, 560)
    c = custom(m, CAR_GLASS_HLSL % {"hx": hx, "hy": hy, "near": 3000.0, "span": 11000.0}, "TD car glass",
               ("L", "Nl", "Cl", "WPos", "Rnd", "Blotch", "M", "Wet", "Cab0", "Cab1", "Cab2", "Cab3"), ("OutRough",), 250, -300)
    blotch = world_noise(m, 0.03, 0.0, 1.0, -400, 340, levels=2)
    blotch.set_editor_property("turbulence", False)
    for n, pin in ((L, "L"), (Nl, "Nl"), (Cl, "Cl"), (wp, "WPos"), (rnd, "Rnd"), (blotch, "Blotch"), (car_wet(m, -400, 700), "Wet")):
        link(n, c, pin)
    link(M, c, "M", "RGBA")
    for i, v in enumerate(CABIN):
        pr = ex(m, unreal.MaterialExpressionVectorParameter, -400, 800 + 200 * i, parameter_name="Cab%d" % i, default_value=unreal.LinearColor(*v))
        link(pr, c, "Cab%d" % i, "RGBA")
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c1(m, 0.0, 500, 0), "", MP.MP_METALLIC)
    mel.connect_material_property(c1(m, 0.45, 500, 80), "", MP.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


CAR_PLATE_HLSL = r"""
// A British number plate: one of the 18 registrations of T_City_CarPlates per car, white in front, yellow behind.
float i = floor(min(frac(Rnd * 97.31) * 18.0, 17.0));
return float2((fmod(i, 2.0) + clamp(UV.x, 0.002, 0.998)) * 0.5, (floor(i * 0.5) + clamp(UV.y, 0.004, 0.996)) / 9.0);
"""
CAR_PLATE_FACE_HLSL = r"""
float3 c = L.x > 0.0 ? float3(0.70, 0.70, 0.67) : float3(0.74, 0.49, 0.015);
c = lerp(c, float3(0.008, 0.045, 0.30), T.g);
c = lerp(c, float3(0.012, 0.012, 0.013), T.r);
c = lerp(c, float3(0.62, 0.62, 0.60), T.b * 0.8);
float dirt = saturate((0.05 + 0.30 * frac(Rnd * 5.3)) * (0.3 + 1.2 * M.g)) * (1.0 - 0.3 * Wet);
OutRough = lerp(0.16, 0.75, saturate(dirt * 2.0));
return lerp(c, float3(0.135, 0.120, 0.100), dirt);
"""


def mat_car_plate():
    m = new_material("M_City_CarPlate")
    L, Nl, Cl, wp = car_frame(m, -1400, 0)
    rnd = ex(m, unreal.MaterialExpressionPerInstanceRandom, -1100, 460)
    uv = custom(m, CAR_PLATE_HLSL, "TD car plate uv", ("UV", "Rnd"), (), -800, -200, unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, -200), uv, "UV")
    link(rnd, uv, "Rnd")
    t = ex(m, unreal.MaterialExpressionTextureSample, -500, -200, texture=car_texture("T_City_CarPlates.png", "mr"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv, t, "UVs")
    c = custom(m, CAR_PLATE_FACE_HLSL, "TD car plate", ("T", "L", "Rnd", "M", "Wet"), ("OutRough",), 0, 0)
    link(t, c, "T", "RGB")
    link(car_marks(m, L, Nl, rnd, -700, 560), c, "M", "RGBA")
    for n, pin in ((L, "L"), (rnd, "Rnd"), (car_wet(m, -400, 700), "Wet")):
        link(n, c, pin)
    return finish(m, c, c, rough_out="OutRough")


# the estate's measures; every model's own come from export/city/cars/cars.json (blender/td_car_dress.py)
CABIN = ((101.0, 90.0, 20.0, 129.0), (-210.0, 91.0, -173.0, 126.0), (77.0, 90.0, 60.0, 126.0), (-30.0, -105.0, -190.0, 56.0))
WHEELS = (134.0, -130.0, 30.4, 30.4)


STREET_IRON_HLSL = r"""
// Painted street iron. T: the painted-steel tile, whose own mean is about 0.032; it lends its runs, blisters and chips to any colour.
// The foot: dirt splashed up to the knee, and where the paint meets the ground it has rusted through.
float3 rel = T / 0.032;
float grey = dot(rel, float3(0.3333, 0.3333, 0.3333));
float3 paint = Tint;
if (Mixed > 0.5)                                                           // the council's columns: green-grey, grey, a few black
{
    float k = frac(Rnd * 5.71);
    paint = k < 0.58 ? float3(0.048, 0.058, 0.050) : (k < 0.86 ? float3(0.125, 0.130, 0.130) : float3(0.022, 0.022, 0.024));
}
float3 c = paint * lerp(grey.xxx, rel, 0.5);
c = lerp(c, T, saturate((grey - 1.9) * 1.2));                              // a chip is primer whatever the colour round it
float h = L.z - Foot;
float wob = grey * 0.5 + 0.5 * frac(sin(dot(floor(L.xy * 0.35), float2(12.9898, 78.233))) * 43758.5453);
float splash = exp(-max(h, 0.0) / 24.0) * (0.30 + 0.35 * wob);
c = lerp(c, float3(0.078, 0.069, 0.056), saturate(splash));
float rust = saturate((exp(-max(h, 0.0) / 5.5) - 0.42 + 0.30 * (wob - 0.6)) * 3.0);
c = lerp(c, float3(0.095, 0.052, 0.030) * (0.5 + 0.6 * grey), rust * 0.8);
OutRough = saturate(lerp(Rough + 0.10, 0.92, max(splash, rust)));
return c;
"""


def mat_street_iron(name, tint=None, foot=0.0):
    """Lamp columns, bins, bollards: thick old paint from the photographed steel tile in one colour (or, without a tint, one of the
    council's colours per column), dirty and rusty at the foot. foot: how high above its origin the thing leaves the ground, cm."""
    m = new_material(name)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0, u_tiling=0.25, v_tiling=0.25)
    t = {}
    for i, (k, s) in enumerate((("BC", "COLOR"), ("ORM", "MASKS"), ("N", "NORMAL"))):
        t[k] = ex(m, unreal.MaterialExpressionTextureSample, -1000, 250 * i, texture=eal.load_asset("/Game/TheDrop/Textures/HC/T_HC_SteelPaint_" + k),
                  sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + s))
        link(tc, t[k], "UVs")
    c = custom(m, STREET_IRON_HLSL, "TD street iron", ("T", "Rough", "Tint", "Mixed", "Rnd", "L", "Foot"), ("OutRough",), -500, 0)
    link(t["BC"], c, "T", "RGB")
    link(t["ORM"], c, "Rough", "G")
    link(c3(m, tint or (0.05, 0.05, 0.05), -800, -300), c, "Tint")
    link(c1(m, 0.0 if tint else 1.0, -800, -220), c, "Mixed")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -800, -140), c, "Rnd")
    link(c1(m, foot, -800, -60), c, "Foot")
    S = unreal.MaterialPositionTransformSource
    tp = ex(m, unreal.MaterialExpressionTransformPosition, -800, 760)
    tp.set_editor_property("transform_source_type", S.TRANSFORMPOSSOURCE_WORLD)
    tp.set_editor_property("transform_type", getattr(S, "TRANSFORMPOSSOURCE_INSTANCE", S.TRANSFORMPOSSOURCE_LOCAL))
    link(ex(m, unreal.MaterialExpressionWorldPosition, -1000, 760), tp, "")
    link(tp, c, "L")
    mel.connect_material_property(t["N"], "RGB", MP.MP_NORMAL)
    dry = ex(m, unreal.MaterialExpressionMultiply, -250, 120, const_b=1.0)      # wet_stage takes a node's first output
    link(c, dry, "A", "OutRough")
    base, rough = wet_stage(m, c, dry, 0.10, False)
    return finish(m, base, rough, rough_out="OutRough")


def mat_worn(name, paint, bare, rough, metal=0.0, scale=0.02, much=0.45):
    """Painted steel that has stood outside for years: the paint, and where it has gone chalky, rusty or dirty."""
    m = new_material(name)
    n = world_noise(m, scale, 0.0, 1.0, -900, 0, levels=3)
    k = ramp(m, n, 1.0 - much, 3.0, -700, 0)
    base = lerp(m, c3(m, paint, -300, -200), c3(m, bare, -300, -120), k, -120, -160)
    return finish(m, base, c1(m, rough, -300, 100), c1(m, metal, -300, 180), c1(m, 0.4, -300, 260))


def mat_iron():
    """Bare cast iron in the road, brown-black, polished where wheels go over it (the gullies)."""
    return mat_worn("M_City_Iron", (0.050, 0.043, 0.037), (0.095, 0.074, 0.056), 0.58, scale=0.06, much=0.45)


def mat_car_pbr(bc0, mr0, name="M_City_CarPBR", coated=False):
    """The Sketchfab cars' bodywork, trim, lamps and wheels, opaque so they stay Nanite: CAR_BODY_HLSL. coated: under a clear coat (bodywork
    and lamps), through the material attributes, because the clear coat's own two pins cannot be reached from the editor's Python."""
    m = new_material(name)
    hx, hy = hole_centre()
    L, Nl, Cl, wp = car_frame(m, -1700, 300)
    rnd = ex(m, unreal.MaterialExpressionPerInstanceRandom, -1400, 760)
    tbc = ex(m, unreal.MaterialExpressionTextureSampleParameter2D, -1200, -300, parameter_name="BaseColorTex", texture=bc0, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    low = ex(m, unreal.MaterialExpressionTextureSampleParameter2D, -1200, -60, parameter_name="BaseColorTex", texture=bc0, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
             mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_BIAS, const_mip_value=4)
    tmr = ex(m, unreal.MaterialExpressionTextureSampleParameter2D, -1200, 180, parameter_name="MetalRoughTex", texture=mr0, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    blotch = world_noise(m, 0.012, 0.0, 1.0, -1000, 860, levels=2)
    blotch.set_editor_property("turbulence", False)
    c = custom(m, CAR_BODY_HLSL % {"hx": hx, "hy": hy, "near": 3000.0, "span": 11000.0}, "TD car body",
               ("T", "TLow", "MR", "M", "L", "Nl", "WPos", "Rnd", "Blotch", "Wet", "UsePal", "Body", "Kind", "Wheels"),
               ("OutRough", "OutMetal", "OutCoat", "OutCoatRough"), -300, 0)
    for n, pin in ((L, "L"), (Nl, "Nl"), (wp, "WPos"), (rnd, "Rnd"), (blotch, "Blotch"), (car_wet(m, -1000, 960), "Wet")):
        link(n, c, pin)
    for n, pin in ((tbc, "T"), (low, "TLow"), (tmr, "MR")):
        link(n, c, pin, "RGB")
    link(car_marks(m, L, Nl, rnd, -1000, 1060), c, "M", "RGBA")
    for i, (pin, par) in enumerate((("UsePal", "UsePalette"), ("Body", "RecolorPaint"), ("Kind", "Kind"))):
        link(ex(m, unreal.MaterialExpressionScalarParameter, -700, 400 + 90 * i, parameter_name=par, default_value=0.0), c, pin)
    link(ex(m, unreal.MaterialExpressionVectorParameter, -700, 700, parameter_name="Wheels", default_value=unreal.LinearColor(*WHEELS)), c, "Wheels", "RGBA")
    if coated:
        a = ex(m, unreal.MaterialExpressionMakeMaterialAttributes, 300, 0)
        lamp = ex(m, unreal.MaterialExpressionScalarParameter, -100, 500, parameter_name="Lamp", default_value=0.0)     # a lens is all lacquer
        coat = ex(m, unreal.MaterialExpressionMax, 100, 400)
        link(c, coat, "A", "OutCoat")
        link(lamp, coat, "B")
        for pin, out in (("BaseColor", ""), ("Metallic", "OutMetal"), ("Roughness", "OutRough"), ("ClearCoatRoughness", "OutCoatRough")):
            link(c, a, pin, out)
        link(coat, a, "ClearCoat")
        link(c1(m, 0.5, 100, 520), a, "Specular")
        m.set_editor_property("use_material_attributes", True)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT)
        if not mel.connect_material_property(a, "", MP.MP_MATERIAL_ATTRIBUTES):
            unreal.log_warning("%s %s: the material attributes are not connected" % (TAG, name))
        mel.recompile_material(m)
        eal.save_loaded_asset(m)
        return m
    m.set_editor_property("use_material_attributes", False)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "OutMetal", MP.MP_METALLIC)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def car_materials():
    """export/city/cars/cars.json (td_cars_sketchfab.py, td_car_dress.py) -> one material instance per car material, by slot name."""
    path = os.path.join(CITY, "cars", "cars.json")
    if not os.path.exists(path):
        return {}
    with open(path) as fh:
        data = json.load(fh)
    info = data["materials"]
    of = {s: c for c in data["cars"].values() for s in c.get("materials", [])}                     # the model that wears a material
    texs = {}
    for name, m in info.items():
        for kind in ("base", "mr"):
            fn = m.get(kind)
            if fn and (fn, kind) not in texs:
                texs[(fn, kind)] = car_texture(fn, kind)
    first = {k: next(t for (fn, kk), t in texs.items() if kk == k) for k in ("base", "mr")}
    master, coated, glass = mat_car_pbr(first["base"], first["mr"]), mat_car_pbr(first["base"], first["mr"], "M_City_CarPBRRepaint", True), mat_car_glass()
    out = {"M_City_CarPBR": master, "M_City_CarPBRRepaint": coated, "M_City_CarGlass": glass, "M_City_CarPlate": mat_car_plate(),
           "M_City_CarSeal": mat_flat("M_City_CarSeal", (0.0065, 0.0065, 0.0065), 0.68, 0.0, 0.25)}
    for name, m in info.items():
        if name not in of:                                                                         # badges and plates that the dressed cars have lost
            continue
        car = of[name]
        body, lamp = name.startswith("MC_Pack_Body"), m["kind"] == "pbr" and ("Optics" in name or "Lights_and_Glass" in name)
        mname = "MI_" + name[3:]
        mpath = CARS_DIR + "/Materials/" + mname
        mic = eal.load_asset(mpath) if eal.does_asset_exist(mpath) else tools.create_asset(
            mname, CARS_DIR + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.clear_all_material_instance_parameters(mic)
        if m["kind"] == "glass":
            mel.set_material_instance_parent(mic, glass)
            cab = car.get("cabin") or sum((list(v) for v in CABIN), [])
            for i in range(4):
                mel.set_material_instance_vector_parameter_value(mic, "Cab%d" % i, unreal.LinearColor(*cab[4 * i:4 * i + 4]))
        else:
            mel.set_material_instance_parent(mic, coated if body or lamp or m["kind"] == "paint" else master)
            mel.set_material_instance_texture_parameter_value(mic, "BaseColorTex", texs[(m["base"], "base")])
            mel.set_material_instance_texture_parameter_value(mic, "MetalRoughTex", texs[(m["mr"], "mr")])
            mel.set_material_instance_scalar_parameter_value(mic, "UsePalette", 1.0 if m["kind"] == "paint" else 0.0)
            mel.set_material_instance_scalar_parameter_value(mic, "RecolorPaint", 1.0 if body else 0.0)
            mel.set_material_instance_scalar_parameter_value(mic, "Kind", 1.0 if "Whe" in name or "Tire" in name else 0.0)
            if body or lamp or m["kind"] == "paint":
                mel.set_material_instance_scalar_parameter_value(mic, "Lamp", 1.0 if lamp else 0.0)
            mel.set_material_instance_vector_parameter_value(mic, "Wheels", unreal.LinearColor(*(car.get("wheels") or WHEELS)))
        mel.update_material_instance(mic)
        eal.save_loaded_asset(mic)
        out[name] = mic
    log("car materials: %d (%d textures)" % (len(out), len(texs)))
    return out


def make_materials():
    made = {
        "M_City_Window": mat_window(), "M_City_Fascia": mat_fascia(), "M_City_Slate": from_roofs("M_City_Slate", mat_slate), "M_City_Paving": mat_paving(), "M_City_Soil": mat_soil(),
        "M_City_Water": mat_flat("M_City_Water", (0.014, 0.022, 0.02), 0.04, 0.0, 1.0),
        "M_City_Crane": mat_flat("M_City_Crane", (0.72, 0.50, 0.035), 0.62, 0.1),
        "M_City_Rubber": mat_flat("M_City_Rubber", (0.022, 0.022, 0.022), 0.85),
        "M_City_Galv": mat_galv(),
        "M_City_StreetPaint": mat_street_iron("M_City_StreetPaint", foot=15.0),          # the columns stand 15 cm deep in the pavement
        "M_City_StreetBlack": mat_street_iron("M_City_StreetBlack", (0.020, 0.020, 0.022), foot=15.0),
        "M_City_BinGold": mat_flat("M_City_BinGold", (0.30, 0.19, 0.055), 0.60, 0.0, 0.5),
        "M_City_Iron": mat_iron(), "M_City_Void": mat_flat("M_City_Void", (0.0025, 0.0025, 0.0025), 0.95, 0.0, 0.1),
        "M_City_SitePaint": mat_worn("M_City_SitePaint", (0.285, 0.185, 0.042), (0.115, 0.092, 0.062), 0.72, much=0.52),        # hire-stock edge protection, once yellow
        "M_City_SiteBlue": mat_worn("M_City_SiteBlue", (0.060, 0.098, 0.150), (0.105, 0.092, 0.075), 0.72, much=0.45),
        "M_City_SiteSheet": mat_worn("M_City_SiteSheet", (0.40, 0.395, 0.36), (0.23, 0.22, 0.19), 0.62, scale=0.008, much=0.5),
        "M_City_TailLight": mat_flat("M_City_TailLight", (0.30, 0.012, 0.014), 0.25, 0.0, 0.7),
        "M_City_LineWhite": mat_line("M_City_LineWhite", LINES["M_City_LineWhite"], 0.6),
        "M_City_LineYellow": mat_line("M_City_LineYellow", LINES["M_City_LineYellow"], 0.6),
        "M_City_Beacon": mat_flat("M_City_Beacon", (0.85, 0.36, 0.03), 0.42, 0.0, 0.5),
        "M_City_CarPaint": mat_carpaint(),
        "M_City_RoofFelt": from_roofs("M_City_RoofFelt", lambda: mat_noisy("M_City_RoofFelt", (0.035, 0.035, 0.038), (0.075, 0.072, 0.07), 0.02, 0.9)),
        "M_City_Garden": mat_garden(),
    }
    made.update(car_materials())
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for data in reg.get_assets_by_path("/Game/TheDrop/Materials", recursive=True):
        name = str(data.asset_name)
        if name.startswith(("M_HC_", "M_REF_")) and name not in made:
            made[name] = data.get_asset()
    # instanced Nanite meshes only draw materials flagged for both; without the flags the game shows the grey grid
    usages = (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    for name, mat in made.items():
        if not isinstance(mat, unreal.Material):
            continue
        changed = False
        for u in usages:
            try:
                changed = bool(mel.set_material_usage(mat, u)) or changed
            except Exception as e:  # noqa
                unreal.log_warning("%s %s usage %s: %s" % (TAG, name, u, e))
        if changed:
            mel.recompile_material(mat)
        eal.save_loaded_asset(mat, False)
    log("materials: %s" % sorted(made))
    return made


# ------------------------------------------------------------------ meshes
def import_mesh(fbx, name):
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", True), ("import_as_skeletal", False), ("import_animations", False),
                 ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False),
                 ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                 ("auto_generate_collision", name not in COMPLEX and name not in NO_COLLISION),
                 ("build_nanite", True), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    task = unreal.AssetImportTask()
    task.filename = fbx
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    return eal.load_asset(MESH_DIR + "/" + name)


def setup_mesh(mesh, name, mats):
    # every slot in one change: each property change on a mesh rebuilds it (distance field and all)
    missing = []
    sms = list(mesh.get_editor_property("static_materials"))
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name"))
        mat = mats.get(slot)
        front = FRONTS + FRONT_SLOTS.get(slot, "none") + "_" + name[8:]
        if slot in FRONT_SLOTS and eal.does_asset_exist(front):    # shops and terraces: each house its own brick and paint (td_ue_fronts.py)
            mat = eal.load_asset(front)
        own = ROOFS + {"M_City_Slate": "MI_Slate_", "M_City_RoofFelt": "MI_RoofFelt_"}.get(slot, "none") + name[8:]
        if eal.does_asset_exist(own):                      # this building's own roof
            mat = eal.load_asset(own)
        if mat is None:
            missing.append(slot)
            continue
        sm.set_editor_property("material_interface", mat)
    mesh.set_editor_property("static_materials", sms)
    try:
        ns = mesh.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            mesh.set_editor_property("nanite_settings", ns)
    except Exception as e:  # noqa
        unreal.log_warning("%s %s nanite: %s" % (TAG, name, e))
    if name in COMPLEX:
        try:
            bs = mesh.get_editor_property("body_setup")
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s complex collision: %s" % (TAG, name, e))
    eal.save_loaded_asset(mesh, False)
    if missing:
        unreal.log_warning("%s %s: no material for slots %s" % (TAG, name, missing))


# ------------------------------------------------------------------ level
def hole_fog(eas, layout):
    """A thin, dark haze down the hole, so its 150 m read as depth and the floor is only half seen. Thin on purpose:
    the sun lights fog, so a thick volume reads as a grey lid instead of depth."""
    centre = layout.get("hole", {}).get("center_cm", [7930.0, -3126.0])
    depth_cm = 100.0 * float(layout.get("hole", {}).get("depth_m", 150.0))
    if not hasattr(unreal, "LocalFogVolume"):
        return
    lfv = None
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "Fog_HoleDepth":
            lfv = a
    if lfv is None:
        lfv = eas.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        lfv.set_actor_label("Fog_HoleDepth")
    lfv.set_actor_location(unreal.Vector(centre[0], centre[1], -depth_cm * 0.62), False, False)
    lfv.set_actor_scale3d(unreal.Vector(30.0, 30.0, depth_cm / 100.0 * 0.5))
    comp = lfv.get_component_by_class(unreal.LocalFogVolumeComponent)
    for k, v in (("radial_fog_extinction", 0.018), ("height_fog_extinction", 0.03), ("height_fog_falloff", 0.6),
                 ("fog_albedo", unreal.LinearColor(0.012, 0.013, 0.015, 1.0)), ("fog_emissive", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))):
        try:
            comp.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s hole fog %s: %s" % (TAG, k, e))
    log("hole fog: centre %s, %.0f m down" % ([round(c) for c in centre], depth_cm * 0.0062))


def place(meshes, layout):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(LEVEL)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    city = None
    for a in eas.get_all_level_actors():
        label = a.get_actor_label()
        if label == "TEMP_Ground":
            eas.destroy_actor(a)
            log("removed TEMP_Ground")
        elif label == "TD_City":
            city = a
    if city is None:
        city = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        city.set_actor_label("TD_City")
    batches = []
    total = 0
    replaced = {n for mark, names in REPLACED if eal.does_asset_exist(mark) for n in names}
    for key, b in sorted(layout["batches"].items()):
        if b["mesh"] in replaced:
            continue
        mesh = meshes.get(b["mesh"])
        if mesh is None:
            unreal.log_warning("%s no mesh %s" % (TAG, b["mesh"]))
            continue
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", mesh)
        tb.set_editor_property("collision", bool(b["collision"]) and b["mesh"] not in NO_COLLISION)
        tb.set_editor_property("cull_distance", float(b["cull"]))
        if key.endswith("|far") or b["mesh"] == "SM_City_Markings":
            # the far districts and the skyline: no shadows and out of Lumen's scene, they sit in the haze anyway;
            # the road paint lies on the street and needs neither
            for k, v in (("cast_shadow", False), ("lumen_scene", False)):
                try:
                    tb.set_editor_property(k, v)
                except Exception as e:  # noqa
                    unreal.log_warning("%s %s: %s" % (TAG, k, e))
        tfs = []
        for (x, y, z, yaw, sz) in b["items"]:
            tfs.append(unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(0.0, 0.0, yaw),
                                        scale=unreal.Vector(1.0, 1.0, sz)))
        tb.set_editor_property("transforms", tfs)
        batches.append(tb)
        total += len(tfs)
    city.set_editor_property("batches", batches)
    city.rebuild()
    # distance haze: the city fades into the air instead of ending
    fog = None
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.ExponentialHeightFog):
            fog = a
    if fog is None:
        fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -200), unreal.Rotator(0, 0, 0))
        fog.set_actor_label("Fog_CityHaze")
        comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        for k, v in (("fog_density", 0.006), ("fog_height_falloff", 0.06), ("start_distance", 12000.0), ("fog_max_opacity", 0.92)):
            try:
                comp.set_editor_property(k, v)
            except Exception as e:  # noqa
                unreal.log_warning("%s fog %s: %s" % (TAG, k, e))
    hole_fog(eas, layout)
    les.save_current_level()
    log("TD_City: %d batches, %d instances (%d in components)" % (len(batches), total, city.num_instances()))


def main():
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    if os.environ.get("TD_CITY_ONLY", "").lower() == "fog":   # quick re-run: the haze down the hole only
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level(LEVEL)
        hole_fog(unreal.get_editor_subsystem(unreal.EditorActorSubsystem), layout)
        les.save_current_level()
        log("done (fog only)")
        return
    if os.environ.get("TD_CITY_ONLY", "").lower() == "place":   # quick re-run: the placements only, meshes as imported
        meshes = {}
        for fn in sorted(os.listdir(CITY)):
            if fn.startswith("SM_City_") and fn.endswith(".fbx") and eal.does_asset_exist(MESH_DIR + "/" + fn[:-4]):
                meshes[fn[:-4]] = eal.load_asset(MESH_DIR + "/" + fn[:-4])
        place(meshes, layout)
        log("done (placement only)")
        return
    mats = make_materials()
    if os.environ.get("TD_CITY_ONLY", "").lower() == "materials":   # quick re-run: materials and their usage flags only
        log("done (materials only)")
        return
    pick = [x for x in os.environ.get("TD_CITY_MESHES", "").split(",") if x]   # e.g. SM_City_Shop: just those, placements kept
    meshes = {}
    for fn in sorted(os.listdir(CITY)):
        if not (fn.startswith("SM_City_") and fn.endswith(".fbx")):
            continue
        if pick and not fn.startswith(tuple(pick)):
            continue
        name = fn[:-4]
        mesh = import_mesh(os.path.join(CITY, fn), name)
        if mesh is None:
            unreal.log_warning("%s import failed: %s" % (TAG, fn))
            continue
        setup_mesh(mesh, name, mats)
        meshes[name] = mesh
    log("%d meshes imported" % len(meshes))
    if pick:
        log("done (meshes %s only, placements kept)" % ", ".join(p + "*" for p in pick))
        return
    b = meshes.get("SM_City_Ground")
    if b is not None:
        bs = b.get_editor_property("body_setup")
        log("ground collision: %s" % bs.get_editor_property("collision_trace_flag"))
    place(meshes, layout)
    log("done")


if not os.environ.get("TD_CITY_NO_RUN"):   # set by a script that only wants the materials or helpers
    main()
