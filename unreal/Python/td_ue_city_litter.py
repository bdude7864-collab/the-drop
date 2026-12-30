"""THE DROP - Low Bank's litter (L_HalloranCourt's city, the street's realism pass). What a town street collects: flattened
drinks cans, paper cups, a newspaper gone limp, crisp packets, washed into the gutters by the road gullies.
The pieces come from blender/td_city_litter.py; each lies at the gully's own height (the road, where the grate sits
flush), turned any way. Their print is drawn here, in the materials: made-up drinks, coffee, crisps and front pages, another one for each
piece (PerInstanceRandom), dirty, worn along the creases, dark and shiny when it rains. About half the litter bins have a piece or two
dropped round their foot, on the pavement's top (15 cm above the road; the layout sets the bins 15 cm into it). The bins' litter
has its own random numbers, so the gutters' stays as it was. They are instances in one actor, TD_Litter
(the city's own TDInstancedSet), with no collision and drawn only close to; re-running replaces them. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_litter.py -unattended

TD_LITTER_ONLY=assets makes the meshes and materials and leaves the level alone.
"""
import json
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_CITY_NO_RUN"] = "1"
import td_ue_city as city  # noqa: E402
from td_ue_city import custom, ex, link  # noqa: E402

TAG = "[TD litter]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
SEED = 2411
PAVE_Z = 15.0      # the pavement's top (the zebra's beacons stand on it at 15 cm)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

# UV: td_city_litter.py's print squares; VC: bare, worn, dark; R: the piece's own number; S: +1 on the outside of a sheet, -1 on its back
PRINT = r"""
struct TDPrint
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float In(float2 p, float2 a, float2 b, float w) { float2 d = min(p - a, b - p); return saturate(min(d.x, d.y) / max(w, 1e-5) + 0.5); }
    // a word nobody can read: letters of three by five strokes, n of them between 0 and 1
    float Word(float2 p, float n, float s, float w)
    {
        if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0) return 0.0;
        float2 q = float2(p.x * n, p.y), k = floor(q);
        float2 g = float2(frac(q.x) / 0.80, q.y);
        if (g.x > 1.0) return 0.0;
        float2 c = floor(g * float2(3.0, 5.0));
        float on = c.x == 0.0 ? 1.0 : step(c.x == 1.0 ? (fmod(c.y, 2.0) == 0.0 ? 0.25 : 0.93) : 0.42, H(float2(c.y + 7.0 * k.x, c.x + s * 13.0)));
        return lerp(on, 0.6, saturate(w * 3.0));
    }
    // lines of small print; pitch in the print's own units
    float Lines(float2 p, float pitch, float s, float w)
    {
        float k = floor(p.y / pitch), f = frac(p.y / pitch);
        float ink = smoothstep(0.30, 0.42, f) * smoothstep(0.98, 0.86, f) * step(0.24, N(float2(p.x / pitch * 0.55 + k * 17.3, k + s)));
        return lerp(ink * 0.85, 0.36, saturate(w / pitch * 1.6 - 0.25));
    }
};
TDPrint L;
#if PIXELSHADER
float2 px = max(abs(ddx(UV)), abs(ddy(UV)));
#else
float2 px = 0.004;
#endif
float w = min(max(px.x, px.y), 0.5);
float k = floor(frac(R * 7.13) * 5.999), s = floor(R * 997.0);
int ki = (int)k;
float3 c = 0.5;
OutRough = 0.5;
OutMetal = 0.0;
"""

CAN = PRINT + r"""
float3 Hue[6] = { float3(0.34, 0.017, 0.020), float3(0.016, 0.045, 0.21), float3(0.020, 0.14, 0.045), float3(0.50, 0.51, 0.53), float3(0.016, 0.016, 0.019), float3(0.52, 0.155, 0.012) };
float3 Two[6] = { float3(0.62, 0.62, 0.60), float3(0.60, 0.61, 0.62), float3(0.60, 0.50, 0.06), float3(0.018, 0.05, 0.25), float3(0.42, 0.30, 0.10), float3(0.62, 0.61, 0.57) };
float3 alu = float3(0.74, 0.75, 0.77);
if (UV.x < 1.5)
{
    float2 p = UV;
    float wave = p.y - 0.50 - 0.10 * sin(6.2832 * (p.x + R * 3.0));
    float band = saturate((0.17 - abs(wave)) / max(w, 0.004) + 0.5), thin = saturate((0.016 - abs(abs(wave) - 0.225)) / max(w, 0.004) + 0.5);
    c = lerp(Hue[ki], Two[ki], max(band, thin));
    [loop] for (int i = 0; i < 2; i++)                            // its name, twice round the can, running along it
        c = lerp(c, Hue[ki] * 0.8, L.Word(float2((p.y - 0.10) / 0.80, frac(p.x - 0.5 * i + 0.02) / 0.16), 6.0, s, w) * band);
    c = lerp(c, Two[ki], L.Lines(float2(p.y, p.x), 0.020, s, w) * L.In(p, float2(0.30, 0.06), float2(0.44, 0.94), w) * (1.0 - band) * 0.8);
    float bar = L.In(p, float2(0.80, 0.08), float2(0.88, 0.34), w);
    c = lerp(c, lerp(float3(0.6, 0.6, 0.6), float3(0.02, 0.02, 0.02), lerp(step(0.45, L.H(float2(floor(p.y * 260.0), s))), 0.5, saturate(w * 200.0))), bar);
    OutRough = 0.30;
    OutMetal = 0.55;
    float worn = saturate(VC.g * 1.5 * (0.35 + L.N(P.xy * 1.7 + P.z)) - 0.25);
    c = lerp(c, alu, worn);
    OutMetal = lerp(OutMetal, 1.0, worn);
}
else
{   // the bare ends: the lid with its mouth and its ring, the foot with its dome
    c = alu;
    OutMetal = 1.0;
    OutRough = 0.34;
    float2 q = frac(UV) - 0.5;
    if (UV.x > 3.0)
    {
        float hole = length((q - float2(0.0, 0.18)) / float2(0.13, 0.10)), ring = abs(length((q - float2(0.0, -0.07)) / float2(0.075, 0.11)) - 1.0);
        if (length(q) < 0.36) c *= 0.86;
        c = lerp(c, float3(0.004, 0.004, 0.004), saturate((1.0 - hole) * 9.0));
        c *= 1.0 - 0.5 * saturate((0.24 - ring) * 8.0) * saturate((hole - 1.0) * 9.0);
    }
    else c *= lerp(0.55, 1.0, saturate(length(q) * 3.0));
}
"""

CUP = PRINT + r"""
float3 white = float3(0.58, 0.565, 0.53), craft = float3(0.29, 0.185, 0.105);
float3 ink = k < 1.5 ? float3(0.018, 0.085, 0.050) : k < 3.5 ? float3(0.20, 0.022, 0.022) : float3(0.030, 0.024, 0.020);
if (UV.x < 1.5)
{
    float2 p = UV;
    c = R < 0.62 ? white : ink;
    float3 mark = R < 0.62 ? ink : white;
    float2 q = float2((frac(p.x * 2.0 + 0.20) - 0.5) * 1.18, p.y - 0.55);              // a round badge with a word in it, front and back
    float d = length(q);
    c = lerp(c, mark, saturate((0.20 - d) / max(w, 0.004) + 0.5));
    c = lerp(c, R < 0.62 ? white : ink, L.Word((q + float2(0.13, 0.05)) / float2(0.26, 0.10), 4.0, s, w * 2.0));
    c = lerp(c, mark, saturate((0.010 - abs(p.y - 0.90)) / max(w, 0.004) + 0.5));
    if (frac(R * 3.7) < 0.45)                                                          // some still wear their sleeve
    {
        float sl = L.In(p, float2(-1.0, 0.27), float2(2.0, 0.76), w);
        float3 card = craft * lerp(0.82 + 0.30 * (0.5 + 0.5 * sin(p.x * 6.2832 * 62.0)), 0.97, saturate(px.x * 130.0));
        c = lerp(c, lerp(card, ink * 0.8, L.Word((q + float2(0.13, 0.05)) / float2(0.26, 0.10), 5.0, s + 3.0, w * 2.0)), sl);
    }
    OutRough = 0.62;
}
else if (UV.x < 4.0)
{   // the inside, with what was left in it
    float tide = saturate(VC.b * 1.3 + (L.N(UV * float2(9.0, 5.0)) - 0.5) * 0.5 - 0.15);
    c = lerp(white, float3(0.085, 0.036, 0.014), tide * 0.85);
    OutRough = 0.55;
}
else
{
    float2 q = frac(UV) - 0.5;
    c = frac(R * 5.1) < 0.5 ? float3(0.55, 0.55, 0.54) : float3(0.020, 0.020, 0.021);
    c = lerp(c, float3(0.003, 0.003, 0.003), saturate((1.0 - length((q - float2(0.0, 0.32)) / float2(0.075, 0.028))) * 6.0));
    OutRough = 0.34;
}
"""

PAPER = PRINT + r"""
float3 stock = float3(0.40, 0.385, 0.345);
float2 p = float2(frac(UV.x), 1.0 - UV.y);                                             // from the top
bool front = UV.x < 1.5 && S > 0.0;
float e = front ? s : s + 41.0, inks = 0.0;
float3 col = float3(0.022, 0.022, 0.024);
float a = w;
if (front)
{
    float3 red = frac(R * 2.3) < 0.55 ? float3(0.34, 0.014, 0.018) : float3(0.016, 0.040, 0.15);
    c = lerp(stock, red, L.In(p, float2(0.05, 0.035), float2(0.62, 0.135), a) * 0.95);
    c = lerp(c, stock * 1.15, L.Word((p - float2(0.075, 0.055)) / float2(0.52, 0.062), 7.0, e, a * 6.0));
    inks = L.Word((p - float2(0.05, 0.175)) / float2(0.88, 0.082), 9.0, e + 1.0, a * 5.0);
    inks = max(inks, L.Word((p - float2(0.05, 0.275)) / float2(0.72, 0.082), 7.0, e + 2.0, a * 5.0));
    float2 q = p - float2(0.05, 0.39);
    float pic = L.In(p, float2(0.05, 0.39), float2(0.63, 0.74), a);
    float grey = 0.08 + 0.75 * saturate(L.N(q * 7.0 + e) * 0.7 + L.N(q * 19.0 + e) * 0.35 + (q.y < 0.14 ? 0.25 : -0.18));
    inks = lerp(inks, 1.0 - grey, pic);
    inks = max(inks, L.Lines(p, 0.0135, e, a) * max(L.In(p, float2(0.67, 0.39), float2(0.95, 0.955), a), max(L.In(p, float2(0.05, 0.775), float2(0.33, 0.955), a), L.In(p, float2(0.355, 0.775), float2(0.63, 0.955), a))));
}
else
{
    c = stock;
    inks = L.Word((p - float2(0.05, 0.05)) / float2(0.80, 0.050), 14.0, e, a * 9.0);
    float cols = 0.0;
    [loop] for (int i = 0; i < 4; i++)
        cols = max(cols, L.In(p, float2(0.05 + 0.2275 * i, 0.13), float2(0.255 + 0.2275 * i, 0.955), a));
    float2 at = float2(0.05 + 0.2275 * floor(L.H(float2(e, 3.0)) * 2.99), 0.20 + 0.35 * L.H(float2(e, 5.0)));
    float pic = L.In(p, at, at + float2(0.4325, 0.26), a);
    float grey = 0.10 + 0.7 * saturate(L.N((p - at) * 8.0 + e) * 0.7 + L.N((p - at) * 21.0 + e) * 0.35);
    inks = lerp(max(inks, L.Lines(p, 0.0135, e, a) * cols), 1.0 - grey, pic);
}
c = lerp(c, col, inks * 0.86);
c = lerp(c, c * 1.12 + 0.012, VC.g * 0.5);                                             // rubbed along the folds
c *= lerp(1.0, 0.60, Wet * saturate(0.55 + L.N(P.xy * 0.13)));                       // soaked through, the ground's dark shows
OutRough = 0.88;
"""

PACKET = PRINT + r"""
float3 Hue[6] = { float3(0.40, 0.018, 0.020), float3(0.020, 0.075, 0.33), float3(0.022, 0.19, 0.055), float3(0.50, 0.30, 0.015), float3(0.27, 0.025, 0.19), float3(0.030, 0.23, 0.30) };
float3 foil = float3(0.62, 0.63, 0.65);
if (S < 0.0)
{
    c = foil;
    OutMetal = 1.0;
    OutRough = 0.36;
}
else
{
    float2 p = float2(frac(UV.x), UV.y);
    float3 pale = float3(0.60, 0.575, 0.48);
    c = Hue[ki] * lerp(1.15, 0.75, p.y);
    if (UV.x < 1.5)
    {
        float2 q = (p - float2(0.5, 0.66)) / float2(0.40, 0.15);
        q.y += 0.25 * q.x;
        float d = length(q);
        c = lerp(c, pale, saturate((1.0 - d) / max(w * 4.0, 0.02) + 0.5));
        c = lerp(c, Hue[ki] * 0.7, L.Word((q + float2(0.72, 0.42)) / float2(1.44, 0.84), 6.0, s, w * 6.0));
        c = lerp(c, pale * float3(1.0, 0.80, 0.25), saturate((0.035 - abs(d - 1.16)) / max(w * 4.0, 0.02) + 0.5));
        // a heap of crisps
        float2 g = p * float2(5.5, 7.5), i = floor(g);
        float best = 1.0, tone = 0.0;
        [loop] for (int y = -1; y <= 1; y++)
            [loop] for (int x = -1; x <= 1; x++)
            {
                float2 j = i + float2(x, y), o = float2(L.H(j + s), L.H(j + s + 5.0));
                float2 v = (j + o - g) * float2(1.0, 1.35);
                float l = length(v);
                if (l < best) { best = l; tone = L.H(j + s + 9.0); }
            }
        float heap = saturate((0.40 + 0.10 * L.N(float2(p.x * 6.0, s)) - p.y - 0.25 * abs(p.x - 0.5)) * 40.0) * step(0.075, p.y);
        c = lerp(c, lerp(float3(0.50, 0.29, 0.065), float3(0.62, 0.43, 0.13), tone) * lerp(1.05, 0.45, saturate(best * 1.3)), heap);
        c = lerp(c, pale, L.Word((p - float2(0.12, 0.865)) / float2(0.55, 0.035), 11.0, s + 2.0, w * 9.0) * 0.9);
    }
    else
    {
        c = lerp(c, pale, L.In(p, float2(0.12, 0.16), float2(0.88, 0.80), w));
        c = lerp(c, float3(0.03, 0.03, 0.03), L.Lines(p, 0.021, s, w) * L.In(p, float2(0.16, 0.19), float2(0.84, 0.77), w));
    }
    // the sealed end: pressed in fine lines
    float rib = 0.5 + 0.5 * sin(UV.x * 6.2832 * 58.0);
    c = lerp(c, lerp(c, foil, 0.45) * lerp(0.72 + 0.45 * rib, 0.95, saturate(px.x * 150.0)), VC.r);
    float worn = saturate(VC.g * (0.4 + L.N(P.xy * 2.1)) - 0.45);
    c = lerp(c, foil * 0.9, worn * 0.7);
    OutRough = 0.27;
    OutMetal = 0.12 + 0.5 * worn;
}
"""

DIRT = r"""
// the road's film on all of it, thick where it lies; rain washes some off and darkens the rest
float dirt = saturate(0.30 + 0.75 * (L.N(P.xy * 0.45 + P.z * 0.3) * 0.6 + L.N(P.xy * 1.9) * 0.4 - 0.28)) * (0.55 + 0.45 * frac(R * 3.1));
c = lerp(c, float3(0.070, 0.060, 0.047) * lerp(1.0, 0.5, Wet), dirt * 0.62);
OutMetal *= 1.0 - dirt * 0.8;
OutRough = lerp(lerp(OutRough, 0.86, dirt), 0.20 + 0.25 * dirt, Wet * 0.75);
return c;
"""
# per piece: its material and what is printed on it
PIECES = {
    "SM_City_LitterCan": ("M_City_LitterCan", CAN + DIRT),
    "SM_City_LitterCup": ("M_City_LitterCup", CUP + DIRT),
    "SM_City_LitterPaper": ("M_City_LitterPaper", PAPER + DIRT),
    "SM_City_LitterPacket": ("M_City_LitterFoil", PACKET + DIRT),
}


def import_mesh(name):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(CITY, name + ".fbx")
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False),
                 ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None


def material(name, code):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):                                        # one call leaves some behind
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    F3, F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1
    c = custom(m, code, "TD " + name[7:].lower(), ("UV", "VC", "R", "S", "P", "Wet"), (), -400, 0, F3)
    outs = []
    for n in ("OutRough", "OutMetal"):
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", n)
        o.set_editor_property("output_type", F1)
        outs.append(o)
    c.set_editor_property("additional_outputs", outs)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), c, "UV")
    link(ex(m, unreal.MaterialExpressionVertexColor, -900, 100), c, "VC")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 220), c, "R")
    link(ex(m, unreal.MaterialExpressionTwoSidedSign, -900, 300), c, "S")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 380), c, "P")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 460, collection=eal.load_asset(city.WEATHER_MPC), parameter_name="Wetness"), c, "Wet")
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "OutMetal", MP.MP_METALLIC)
    m.set_editor_property("two_sided", True)                      # paper that curls, a packet torn open
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def spots(layout, rng):
    """(x, y, z) where litter has come to rest: in the gutter by about two gullies in three, along the kerb's line."""
    out = []
    for key, b in layout["batches"].items():
        if b["mesh"] != "SM_City_Gully":
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            if rng.random() < 0.65:
                for _ in range(rng.choice((1, 1, 2, 3))):
                    a = math.radians(yaw)
                    along, across = rng.uniform(-90.0, 90.0), rng.uniform(-12.0, 12.0)
                    out.append((x + along * math.cos(a) - across * math.sin(a), y + along * math.sin(a) + across * math.cos(a), z))
    return out


def bin_spots(layout, rng):
    """(x, y, z) round the foot of about half the litter bins: what missed, or blew off the top of a full one."""
    out = []
    for key, b in layout["batches"].items():
        if b["mesh"] != "SM_City_Bin":
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            if rng.random() < 0.55:
                for _ in range(rng.choice((1, 1, 2))):
                    a, r = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(40.0, 75.0)   # clear of its plinth (30 cm round)
                    out.append((x + r * math.cos(a), y + r * math.sin(a), PAVE_Z))
    return out


def drift_spots(rng):
    """(x, y, z) along both kerbs of the street in front of Halloran Court, where missions 1.1 and 1.2 walk: what the wind has blown along the gutter,
    a piece every few metres and here and there three together; and what lies on the pavement by the bus shelter."""
    out = []
    for y, side in ((332.0, 1.0), (1068.0, -1.0)):
        x = -2300.0
        while x < 11800.0:
            for _ in range(rng.choice((1, 1, 1, 1, 2, 3))):
                out.append((x + rng.uniform(-70.0, 70.0), y + side * rng.uniform(-9.0, 14.0), 0.0))
            x += rng.uniform(420.0, 1500.0)
    for _ in range(4):
        out.append((rng.uniform(1130.0, 1580.0), rng.uniform(178.0, 268.0), PAVE_Z))
    return out


def lay(layout):
    """{mesh: [(x, y, z, yaw)]}"""
    rng = random.Random(SEED)
    weights = (("SM_City_LitterCan", 0.3), ("SM_City_LitterCup", 0.25), ("SM_City_LitterPaper", 0.2), ("SM_City_LitterPacket", 0.25))
    per = {n: [] for n in PIECES}
    for (x, y, z) in spots(layout, rng) + bin_spots(layout, random.Random(SEED + 1)) + drift_spots(random.Random(SEED + 2)):
        r, acc = rng.random(), 0.0
        name = weights[-1][0]
        for n, wgt in weights:
            acc += wgt
            if r < acc:
                name = n
                break
        per[name].append((x, y, z + 0.2, rng.uniform(0.0, 360.0)))
    return per


def main():
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    meshes = {}
    for name, (mname, code) in PIECES.items():
        mesh = import_mesh(name)
        if mesh is None:
            raise RuntimeError("could not import " + name)
        mesh.set_material(0, material(mname, code))
        eal.save_loaded_asset(mesh)
        meshes[name] = mesh
    if os.environ.get("TD_LITTER_ONLY") == "assets":
        unreal.log("%s meshes and materials done; the level untouched" % TAG)
        return
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TD_Litter":
            eas.destroy_actor(a)
    per = lay(layout)
    litter = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    litter.set_actor_label("TD_Litter")
    litter.set_folder_path("City")
    batches = []
    for name, tfs in per.items():
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", meshes[name])
        tb.set_editor_property("collision", False)
        tb.set_editor_property("cull_distance", 3500.0)
        for k, v in (("cast_shadow", True), ("lumen_scene", False)):     # without a shadow they seemed to hang over the ground
            try:
                tb.set_editor_property(k, v)
            except Exception:  # noqa
                pass
        tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), scale=unreal.Vector(1.0, 1.0, 1.0))
                                              for (x, y, z, yaw) in tfs])
        batches.append(tb)
    litter.set_editor_property("batches", batches)
    litter.rebuild()
    ok = les.save_current_level()
    unreal.log("%s %s in the gutters and round the bins; saved %s" % (TAG, ", ".join("%d %s" % (len(v), k[14:]) for k, v in per.items()), ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
