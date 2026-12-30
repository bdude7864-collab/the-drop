"""THE DROP - the ground around the hole in L_HalloranCourt: the broken edge with its dropped plates and the crust in section,
the estate's ground, the broken pavement on Halloran Road, and what stands, leans and hangs there. Run in this order:

  blender -b --factory-startup -P blender/td_rim_textures.py      (once: the T_Rim_* textures)
blender -b --factory-startup -P blender/td_rim_section.py       (once: T_Rim_Section, the ground in section)
  blender -b --factory-startup -P blender/td_rim_ground.py        (ground meshes and export/rim/TD_Rim_Layout.json)
  blender -b --factory-startup -P blender/td_rim_props.py         (loose pieces, cables)
  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_rim.py -unattended

It imports everything into /Game/TheDrop/Environment/Rim, takes the city's own ground, pavements and hole fence out of TD_City
(SM_City_Ground, SM_City_Slabs, SM_City_Heras: td_ue_city.py leaves them out too as long as the rim's meshes exist) and puts the
new ones in as actors in the folder Rim: one static mesh per ground piece, colliding with its own triangles, and two
TDInstancedSets, TD_Rim_Pieces for what lies round the hole and TD_Rim_Street for Low Bank's kerb stones and iron covers.
Running it again replaces its own actors and imports only meshes that have changed. TD_RIM_ONLY=assets makes materials and
meshes without touching a level, TD_RIM_ONLY=materials the materials only, TD_RIM_ONLY=crumbs gives the heaps of crumbs their places again, TD_RIM_ONLY=chunk
the lumps of concrete; every other run also places.
TD_RIM_MATS=M_Rim_Path,M_Rim_Soil
makes those again even if they are up to date, TD_RIM_MATS=all every one. TD_RIM_SKIP=TD_Rim_Floor leaves a set out of the level
(TD_Rim_Estate: garages, bin store, rails, benches, lamps; TD_Rim_Floor: the wreckage down in the hole).
"""
import hashlib
import importlib.util
import json
import os
import sys

import unreal

TAG = "[TD rim]"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "rim")
BASE = "/Game/TheDrop/Environment/Rim"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
HC = "/Game/TheDrop/Textures/HC/"
TAKES = ("SM_City_Ground", "SM_City_Slabs", "SM_City_Heras")
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def private(name, guard):
    """Another script of this folder as a module of our own: other scripts in the same editor keep theirs as it is."""
    old = os.environ.get(guard)
    os.environ[guard] = "1"
    try:
        spec = importlib.util.spec_from_file_location(name + "_for_rim", os.path.join(HERE, name + ".py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        if old is None:
            os.environ.pop(guard, None)
        else:
            os.environ[guard] = old
    return m


C = vars(private("td_ue_city", "TD_CITY_NO_RUN"))                   # the city script's helpers, without running it
RAIN = private("td_ue_rain", "TD_RAIN_NO_RUN")
ROAD = private("td_road_surface", "TD_ROAD_NO_RUN")
LAWN = private("td_lawn_surface", "TD_LAWN_NO_RUN")
C["MAT_DIR"], C["MESH_DIR"], C["TAG"] = BASE + "/Materials", BASE + "/Meshes", TAG
ex, c1, c3, link, lerp, op2, ramp, world_noise, custom = (C[k] for k in ("ex", "c1", "c3", "link", "lerp", "op2", "ramp", "world_noise", "custom"))


# ------------------------------------------------------------------ textures
def texture(name):
    """T_Rim_<X>_BC, _N or _ORM, imported again only when the PNG changed."""
    path, src = BASE + "/Textures/" + name, os.path.join(SRC, name + ".png")
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    if eal.does_asset_exist(path):
        t = eal.load_asset(path)
        if eal.get_metadata_tag(t, "TD_SourceStamp") == stamp:
            return t
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", BASE + "/Textures"), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = eal.load_asset(path)
    kind = name.rsplit("_", 1)[1]
    t.set_editor_property("srgb", kind == "BC")
    t.set_editor_property("compression_settings", {"BC": unreal.TextureCompressionSettings.TC_DEFAULT, "ORM": unreal.TextureCompressionSettings.TC_MASKS,
                                                   "N": unreal.TextureCompressionSettings.TC_NORMALMAP}[kind])
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD)
    if kind == "N":
        t.set_editor_property("flip_green_channel", False)
    eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    return t


# ------------------------------------------------------------------ materials
class Set:
    """A texture set sampled at one tiling: bc, rough (in ORM's green), n."""

    def __init__(self, m, base, uv, x, y):
        get = (lambda k: eal.load_asset(HC + base + "_" + k)) if base.startswith("T_HC_") else (lambda k: texture(base + "_" + k))
        T = unreal.MaterialSamplerType
        self.bc = ex(m, unreal.MaterialExpressionTextureSample, x, y, texture=get("BC"), sampler_type=T.SAMPLERTYPE_COLOR)
        self.orm = ex(m, unreal.MaterialExpressionTextureSample, x, y + 260, texture=get("ORM"), sampler_type=T.SAMPLERTYPE_MASKS)
        self.n = ex(m, unreal.MaterialExpressionTextureSample, x, y + 520, texture=get("N"), sampler_type=T.SAMPLERTYPE_NORMAL)
        for t in (self.bc, self.orm, self.n):
            link(uv, t, "UVs")


def coords(m, world, tile, x, y):
    """Texture coordinates for a tile of so many metres: laid from above in world space, or from UVs in metres."""
    if world:
        xy = ex(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=True, g=True, b=False, a=False)
        link(ex(m, unreal.MaterialExpressionWorldPosition, x, y), xy, "")
        k = ex(m, unreal.MaterialExpressionMultiply, x + 300, y, const_b=1.0 / (100.0 * tile))
        link(xy, k, "A")
        return k
    return ex(m, unreal.MaterialExpressionTextureCoordinate, x, y, u_tiling=1.0 / tile, v_tiling=1.0 / tile)


BLEND_HLSL = r"""
// soil lies in the low places first: K is how much there is, S its own tone (light clods stand proud)
float s = dot(SoilC, float3(0.3333, 0.3333, 0.3333));
float t = saturate((K * 1.35 - 0.35 + (s - 0.075) * 3.2 + (Nz - 0.5) * 0.7) * 2.6 + 0.12);
t *= step(0.004, K);
Mask = t;
OutRough = lerp(Rough, SoilR, t);
return lerp(Base, SoilC * lerp(1.15, 0.9, saturate(K)), t);
"""
JOINT_HLSL = r"""
// a path cast in 1.8 m bays: a struck joint between them, dirt and moss in it, each bay its own tone
float a = (Way > 0.5 ? P.x : P.y) / 180.0;
float b = floor(a), f = abs(frac(a) - 0.5);
float h = frac(sin(b * 12.9898 + (Way > 0.5 ? 3.1 : 7.7)) * 43758.5453);
float j = saturate((f - 0.4955) * 700.0) , edge = saturate((f - 0.455) * 24.0);
if (abs(P.x - 2690.0) < 97.0 && abs(P.y + 1465.0) < 92.0) { j = 0.0; edge = 0.0; h = 0.6; }      // where two paths cross, one bay without a joint
Mask = j;
float3 c = Base * lerp(0.78, 1.10, h) * lerp(1.0, 0.72, edge * Nz);
return lerp(c, float3(0.030, 0.032, 0.018), j * 0.9);
"""


EDGE_HLSL = r"""
// how much soil lies on a path: what the mesh says (R), and what the lawns on both sides have pushed over its edges in sixty years.
// The paths are td_rim_ground.py's REGIONS, drawn on under the road or path that they run into, for there is no lawn at that end. Moss: the outermost of it
struct TDEdge
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDEdge E;
const float4 Paths[8] = { float4(-400, -1550, 5700, -1380), float4(2600, -1465, 2780, 400), float4(2600, -3770, 2780, -1465), float4(10400, -6860, 10580, 400),
                          float4(-400, -7400, 11200, -7220), float4(6400, -7310, 6580, -6600), float4(-940, -6860, -760, -2970), float4(1800, -7530, 2780, -6600) };
float e = -1000.0, k = 0.0;
[loop] for (int i = 0; i < 8; i++)
    e = max(e, min(min(P.x - Paths[i].x, Paths[i].z - P.x), min(P.y - Paths[i].y, Paths[i].w - P.y)));
Moss = 0.0;
[branch] if (e < 30.0)
{
    float a = E.N(P.xy / 83.0), b = E.N(P.xy / 23.0 + 5.3), c = E.N(P.xy / 5.1 + 2.7) * 0.65 + E.N(P.xy / 1.7 + 9.1) * 0.35;
    float w = 0.5 + 17.0 * a * a + 9.0 * (b - 0.4);
    k = saturate((w - e) / 6.0 + (c - 0.5) * 1.1);
    Moss = saturate((0.75 * w + 3.0 * b - e) / 5.0 + (c - 0.5) * 1.4);
}
return max(R, k);
"""


CRAZE_HLSL = r"""
// near the edge the crust has bent and its surface is crazed: a coarse net of cracks, closer in a finer one inside it.
// K is how much (the vertex colour's blue)
float3 c = Base;
OutRough = Rough;
[branch] if (K > 0.03)
{
    float dist = max(length(P - Cam), 1.0);
    float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
    float2 warp = (Flow - 0.5) * 26.0;
    [loop] for (int s = 0; s < 2; s++)
    {
        float size = s == 0 ? 52.0 : 14.0;
        float2 X = (P.xy + warp * (s == 0 ? 1.0 : 0.35)) / size;
        float2 i = floor(X), f = X - i, mr = 0.0;
        float md = 8.0;
        int a, b;
        [loop] for (a = -1; a <= 1; a++) [loop] for (b = -1; b <= 1; b++)
        {
            float2 g = float2(a, b), h = i + g;
            float2 r = g + 0.08 + 0.84 * frac(sin(float2(dot(h, float2(127.1, 311.7)), dot(h, float2(269.5, 183.3)))) * 43758.5453) - f;
            float d = dot(r, r);
            if (d < md) { md = d; mr = r; }
        }
        md = 8.0;
        [loop] for (a = -1; a <= 1; a++) [loop] for (b = -1; b <= 1; b++)
        {
            float2 g = float2(a, b), h = i + g;
            float2 r = g + 0.08 + 0.84 * frac(sin(float2(dot(h, float2(127.1, 311.7)), dot(h, float2(269.5, 183.3)))) * 43758.5453) - f;
            float2 q = r - mr;
            if (dot(q, q) > 1e-4) md = min(md, dot(0.5 * (mr + r), normalize(q)));
        }
        float on = saturate((K - (s == 0 ? 0.16 : 0.62)) * 3.2);
        float w = (s == 0 ? 0.42 : 0.20) * on;
        float l = saturate((w + 0.45 * pix - md * size) / (0.16 + pix)) * on * saturate(1.6 * w / (w + 0.6 * pix));
        c = lerp(c, float3(0.016, 0.015, 0.014), l * 0.88);
        OutRough = lerp(OutRough, 0.95, l);
    }
}
return c;
"""


YARD_HLSL = r"""
// the estate's own asphalt, north of the blocks (the streets have their tracks and trenches from road_stage): forty winters have greyed it in patches,
// tyres have darkened the bays of td_rim_ground.py's BAYS, the paver's lanes are sealed with bitumen, and where engines stood their oil has gone in
struct TDYard
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    // the oil of one parking place: X from where the engine stands, cm; s its own number. A few drops, some run together, in a dark bloom
    float Oil(float2 X, float s)
    {
        float a = 0.42 * H(float2(s, 6.6)) * exp(-dot(X, X) / 1500.0) * (0.55 + 0.9 * N(X * 0.07 + s));
        float grain = (N(X * 0.5) - 0.5) * 3.0, lobe = N(X * 0.13 + s) - 0.5;
        [loop] for (int i = 0; i < 7; i++)
        {
            float2 at = (float2(H(float2(s, i)), H(float2(i, s + 3.7))) - 0.5) * float2(100.0, 66.0) * (i < 3 ? 0.45 : 1.0);
            float r = 2.5 + 17.0 * pow(H(float2(s + 1.3, i + 9.1)), 3.0);
            float d = length(X - at) + lobe * r * 1.2 + grain;
            a = max(a, saturate((r - d) / (r * 0.6 + 1.0)) * (0.45 + 0.55 * H(float2(i * 2.3, s))));
        }
        return a;
    }
};
TDYard Y;
float3 c = Base;
OutRough = Rough;
[branch] if (P.y < -1580.0 && P.y > -7100.0 && P.x > -2400.0 && P.x < 10900.0)
{
    float2 X = P.xy;
    float v = -P.y, oil = 0.0, tyre = 0.0;
    float tone = 0.50 * Y.N(X / 710.0) + 0.32 * Y.N(X / 230.0 + 7.3) + 0.18 * Y.N(X / 64.0 + 3.1);
    c *= 0.64 + 0.62 * tone;
    const float3 Bays[7] = { float3(1020, 3390, 7), float3(2320, 3424, 7), float3(2820, 3583, 2), float3(2820, 4183, 4), float3(3960, 3440, 7), float3(4460, 3440, 7), float3(5560, 3440, 8) };
    [loop] for (int b = 0; b < 7; b++)
    {
        float k = (v - Bays[b].y) / 240.0, i = floor(k);
        if (X.x > Bays[b].x && X.x < Bays[b].x + 500.0 && i >= 0.0 && i < Bays[b].z)
        {
            float s = floor(Y.H(float2(i + Bays[b].x * 0.01, Bays[b].x * 0.017)) * 911.0);
            float dy = (k - i - 0.5) * 240.0 + (Y.H(float2(s, 5.5)) - 0.5) * 30.0;
            bool far = b == 2 || b == 3 || b == 5 || b == 6;                 // the end where the engine is
            float mid = (Y.H(float2(s, 2.2)) < 0.8) == far ? 375.0 : 125.0;
            if (Y.H(float2(s, 8.8)) < 0.85) oil = Y.Oil(float2(X.x - Bays[b].x - mid, dy), s);
            float q = (abs(dy) - 72.0) / 15.0;
            tyre = exp(-q * q) * (0.4 + 0.6 * Y.N(X / 90.0));
        }
    }
    if (X.x < 1520.0 && v < 3370.0)                                          // the garage court: anywhere
    {
        float2 g = floor(X / 260.0);
        float s = floor(Y.H(g) * 877.0);
        if (Y.H(float2(s, 4.4)) < 0.45) oil = Y.Oil((X / 260.0 - g - 0.5) * 260.0, s);
    }
    float wob = (Y.N(float2(X.x / 330.0, 2.2)) - 0.5) * 9.0, lane = (v + wob) / 392.0;
    float seam = abs(frac(lane) - 0.5) * 392.0;
    seam = saturate((1.3 - seam) / 1.6 + 0.3) * saturate((Y.N(float2(X.x / 210.0, floor(lane))) * 0.7 + Y.N(float2(X.x / 23.0, floor(lane) + 3.0)) * 0.3 - 0.30) * 2.6);
    c *= 1.0 - 0.18 * tyre;
    c = lerp(c, float3(0.024, 0.023, 0.022), seam * 0.62);
    c = lerp(c, float3(0.017, 0.015, 0.013), oil * 0.80);
    OutRough = lerp(lerp(OutRough, 0.72, seam), 0.58, oil * 0.8);
    // what the rain leaves along the kerbs. The first four are td_rim_ground.py's roads here, the others join them, for there is no kerb between
    const float4 Yards[7] = { float4(-830, -3370, 1520, -1640), float4(1520, -6460, 2320, -2430), float4(1020, -5730, 6200, -3370), float4(-2300, -7000, 10800, -6460),
                              float4(1030, -3470, 1510, -3270), float4(1420, -3360, 1620, -2440), float4(1530, -6560, 2310, -6360) };
    float e = -1000.0;
    [loop] for (int r = 0; r < 7; r++)
        e = max(e, min(min(X.x - Yards[r].x, Yards[r].z - X.x), min(X.y - Yards[r].y, Yards[r].w - X.y)));
    [branch] if (e < 90.0)
    {
        float silt = saturate((6.0 + 62.0 * Y.N(X / 190.0 + 5.0) * Y.N(X / 67.0 + 2.0) - e) / 22.0 + (Y.N(X / 6.0) - 0.5) * 0.7);
        c = lerp(c, float3(0.050, 0.044, 0.034) * (0.7 + 0.6 * Y.N(X / 2.3)), silt * 0.66);
        OutRough = lerp(OutRough, 0.94, silt);
    }
}
return c;
"""


def close(m, base, rough, normal=None, metal=None, wet=(0.7, True), rough_out="", mask=None, normal_out="RGB", dull=False):
    # rough_out and normal_out name the outputs of the nodes that come in
    """The last step of every material here: rain, then the outputs. Ground that can hold water gets td_ue_rain.py's puddles."""
    g = None
    if wet and wet[1]:
        up = ex(m, unreal.MaterialExpressionComponentMask, 150, 700, r=False, g=False, b=True, a=False)
        link(ex(m, unreal.MaterialExpressionVertexNormalWS, 0, 700), up, "")
        sz = ex(m, unreal.MaterialExpressionCollectionParameter, 0, 800, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_World"), parameter_name="SurfaceZ")
        g = RAIN.ground(m, base, (rough, rough_out), (normal, normal_out) if normal is not None else None, up, wet[0], sz, False, 500, -200)
    if g is not None:
        base, rough, rough_out, normal, normal_out = g, g, "OutRough", g, "OutN"
    elif wet:
        base, rough = C["wet_stage"](m, base, rough if not rough_out else pick(m, rough, rough_out), wet[0], False)[:2]
        rough_out = "OutRough"
    mel.connect_material_property(base, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(rough, rough_out, MP.MP_ROUGHNESS)
    if normal is not None:
        mel.connect_material_property(normal, normal_out, MP.MP_NORMAL)
    if metal is not None:
        mel.connect_material_property(metal, "", MP.MP_METALLIC)
    if dull:                                                            # soil and broken stone: no sheen at grazing angles
        mel.connect_material_property(c1(m, 0.15, 300, 900), "", MP.MP_SPECULAR)
    if mask is not None:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mel.connect_material_property(mask, "", MP.MP_OPACITY_MASK)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def pick(m, node, out):
    """A plain pass-through of one named output, for helpers that link an expression's first output."""
    k = ex(m, unreal.MaterialExpressionMultiply, 0, 900, const_b=1.0)
    link(node, k, "A", out)
    return k


def rough_of(m, s, x, y):
    k = ex(m, unreal.MaterialExpressionMultiply, x, y, const_b=1.0)
    link(s.orm, k, "A", "G")
    return k


def vertex(m, ch, x, y):
    k = ex(m, unreal.MaterialExpressionMultiply, x, y, const_b=1.0)
    link(ex(m, unreal.MaterialExpressionVertexColor, x - 200, y), k, "A", ch)
    return k


def nblend(m, a, b, k, kout, x, y):
    e = ex(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    link(a, e, "A", "RGB")
    link(b, e, "B", "RGB")
    link(k, e, "Alpha", kout)
    return e


def soiled(m, base, rough, n, world, amount, noise_scale=0.03, x=-300, y=-300):
    """Soil over a surface by an amount (the vertex colour's red)."""
    s = Set(m, "T_Rim_Soil", coords(m, world, 2.5, x - 1100, y + 700), x - 700, y + 600)
    nz = world_noise(m, noise_scale, 0.0, 1.0, x - 300, y + 900, levels=2)
    b = custom(m, BLEND_HLSL, "TD soil over", ("Base", "Rough", "SoilC", "SoilR", "K", "Nz"), ("OutRough", "Mask"), x, y)
    link(base[0], b, "Base", base[1])
    link(rough[0], b, "Rough", rough[1])
    link(s.bc, b, "SoilC", "RGB")
    link(s.orm, b, "SoilR", "G")
    link(amount, b, "K")
    link(nz, b, "Nz")
    return b, nblend(m, n, s.n, b, "Mask", x + 250, y + 500)


def asphalt(name, world):
    m = C["new_material"](name)
    uv = coords(m, world, 4.0, -2300, 0)
    s = Set(m, "T_HC_Asphalt", uv, -1900, -200)
    pos = None
    if not world:                                                       # a loose plate: no streets on it
        pos = c3(m, (0.0, 0.0, 500.0), -1600, 400)
    r = ROAD.road_stage(m, s.bc, s.orm, -1500, -300, "RGB", "G", pos, uv)
    if world:
        k = custom(m, CRAZE_HLSL, "TD crazed crust", ("Base", "Rough", "P", "Cam", "K", "Flow"), ("OutRough",), -1200, -300)
        link(r, k, "Base")
        link(r, k, "Rough", "OutRough")
        link(ex(m, unreal.MaterialExpressionWorldPosition, -1500, -560), k, "P")
        link(ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, -640), k, "Cam")
        link(vertex(m, "B", -1400, -720), k, "K")
        flow = ex(m, unreal.MaterialExpressionAppendVector, -1400, -860)
        link(world_noise(m, 0.03, 0.0, 1.0, -1650, -860, levels=2), flow, "A")
        link(world_noise(m, 0.041, 0.0, 1.0, -1650, -960, levels=2), flow, "B")
        link(flow, k, "Flow")
        r = custom(m, YARD_HLSL, "TD car park", ("Base", "Rough", "P"), ("OutRough",), -900, -520)
        link(k, r, "Base")
        link(k, r, "Rough", "OutRough")
        link(ex(m, unreal.MaterialExpressionWorldPosition, -1100, -700), r, "P")
    b, n = soiled(m, (r, ""), (r, "OutRough"), s.n, world, vertex(m, "R", -900, 200))
    return close(m, b, b, n, wet=(0.85, world), rough_out="OutRough", normal_out="")


def grass(name, world):
    """The estate's lawns: td_lawn_surface.py, bare where the vertex colour's red says so (td_rim_ground.py: desire lines, tree pits, the edge).
    A loose sod shows the same turf by its own UVs."""
    m = C["new_material"](name)
    if world:
        c = LAWN.lawn_stage(m, (ex(m, unreal.MaterialExpressionVertexColor, -1500, 300), "R"), -900, 0)
        mel.connect_material_property(c, "OutSpec", MP.MP_SPECULAR)
        return close(m, c, c, c, wet=None, rough_out="OutRough", normal_out="OutN")
    s = Set(m, "T_HC_TurfA", coords(m, world, 2.0, -2300, 0), -1900, -200)
    col = ex(m, unreal.MaterialExpressionMultiply, -1300, -400)
    link(s.bc, col, "A", "RGB")
    link(c3(m, (0.58, 0.70, 0.74), -1500, -500), col, "B")
    b, n = soiled(m, (col, ""), (s.orm, "G"), s.n, world, vertex(m, "R", -900, 200))
    return close(m, b, b, n, wet=(0.55, False), rough_out="OutRough", normal_out="")


def earth(name):
    """The bare earth round the hole: the lawns' own mud (td_lawn_surface.py), all of it. T_Rim_Soil laid from above looked like cobbles there, seen
    flat along the ground."""
    m = C["new_material"](name)
    c = LAWN.lawn_stage(m, c1(m, 1.0, -1500, 300), -900, 0)
    mel.connect_material_property(c, "OutSpec", MP.MP_SPECULAR)
    return close(m, c, c, c, wet=None, rough_out="OutRough", normal_out="OutN")


def path(name, world):
    m = C["new_material"](name)
    s = Set(m, "T_Rim_Flag", coords(m, world, 1.6, -2300, 0), -1900, -200)
    big = op2(m, unreal.MaterialExpressionMultiply, world_noise(m, 0.006, 0.52, 0.90, -1900, -560, levels=3), world_noise(m, 0.037, 0.80, 1.08, -1900, -460, levels=3), -1700, -500)
    col = ex(m, unreal.MaterialExpressionMultiply, -1300, -400)      # sixty winters old: darker than new concrete, and in patches
    link(s.bc, col, "A", "RGB")
    link(big, col, "B")
    base = (col, "")
    if world:
        j = custom(m, JOINT_HLSL, "TD path bays", ("Base", "P", "Way", "Nz"), ("Mask",), -1050, -420)
        link(col, j, "Base")
        link(ex(m, unreal.MaterialExpressionWorldPosition, -1300, -200), j, "P")
        link(vertex(m, "G", -1200, -60), j, "Way")
        link(world_noise(m, 0.05, 0.2, 1.0, -1300, 60, levels=2), j, "Nz")
        base = (j, "")
    soil = vertex(m, "R", -900, 200)
    if world:
        k = custom(m, EDGE_HLSL, "TD path edges", ("P", "R"), ("Moss",), -640, 260, unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 320), k, "P")
        link(soil, k, "R")
        soil = k
    b, n = soiled(m, base, (s.orm, "G"), s.n, world, soil)
    col = b
    if world:                                                            # soil that has lain there for years is green
        col = custom(m, "return lerp(Base, float3(0.047, 0.060, 0.021) * (0.45 + 9.0 * dot(Base, float3(0.33, 0.34, 0.33))), saturate(Moss * Mask) * 0.72);", "TD path moss", ("Base", "Moss", "Mask"), (), -60, -420)
        link(b, col, "Base")
        link(soil, col, "Moss", "Moss")
        link(b, col, "Mask", "Mask")
    mel.connect_material_property(c1(m, 0.22, 300, 900), "", MP.MP_SPECULAR)      # its pores drink the rain: wet, it goes dark and only half shines
    close(m, col, b, n, wet=(0.95, world), rough_out="OutRough", normal_out="")
    g = mel.get_material_property_input_node(m, MP.MP_ROUGHNESS)      # and seen flat along the ground it is no mirror, but for the water lying on it
    k = custom(m, "return lerp(max(R, 0.46), R, saturate((0.11 - R) * 25.0));", "TD brushed concrete, wet", ("R",), (), 900, 600, unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    link(g, k, "R", mel.get_material_property_input_node_output_name(m, MP.MP_ROUGHNESS))
    mel.connect_material_property(k, "", MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def plain(name, base, tile, world, tint=(1.0, 1.0, 1.0), wet=(0.6, False), vary=(0.75, 1.15), scale=0.008, uv0=False):
    """A texture set, a tint, and slow variation in world space."""
    m = C["new_material"](name)
    uv = ex(m, unreal.MaterialExpressionTextureCoordinate, -2300, 0) if uv0 else coords(m, world, tile, -2300, 0)
    s = Set(m, base, uv, -1900, -200)
    k = world_noise(m, scale, vary[0], vary[1], -1500, -500, levels=2)
    t = op2(m, unreal.MaterialExpressionMultiply, c3(m, tint, -1500, -380), k, -1250, -420)
    col = ex(m, unreal.MaterialExpressionMultiply, -1050, -300)
    link(s.bc, col, "A", "RGB")
    link(t, col, "B")
    return close(m, col, rough_of(m, s, -1050, 0), s.n, wet=wet, dull=base.startswith("T_Rim_"))


def solid(name, a, b, rough, metal=0.0, scale=0.05, wet=None):
    m = C["new_material"](name)
    col = lerp(m, c3(m, a, -700, -300), c3(m, b, -700, -200), world_noise(m, scale, 0.0, 1.0, -900, -100, levels=3), -450, -250)
    return close(m, col, c1(m, rough, -450, 100), metal=c1(m, metal, -450, 200), wet=wet)


TIMBER_HLSL = r"""
// softwood that has stood outside for forty winters: bleached grey, grained and split along its length, green where it stays damp.
// UV: metres, v along the grain (td_rim_estate.py's grain())
struct TDTimber
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDTimber T;
float2 X = UV * 100.0 + float2(floor(Rnd * 61.0) * 13.0, floor(Rnd * 23.0) * 31.0);                 // no two posts alike
float pix = max(length(ddx(X)), length(ddy(X)));                                                    // cm a pixel: the fine grain fades before it flickers
float warp = T.N(X / float2(3.7, 33.0)) * 2.0 + T.N(X / float2(1.6, 12.0) + 4.0) * 0.5;
float ring = T.N(float2((X.x + warp) * 1.9, X.y / 52.0)), fine = lerp(T.N(float2(X.x * 8.5 + warp * 2.0, X.y / 11.0)), 0.5, saturate(pix * 5.0 - 0.2));
float2 A = float2((X.x + warp * 0.6) * 0.8 + 11.0, X.y / 57.0);                                      // splits: thin lines that run with the grain, 0 to 2 mm wide
float g1 = T.N(A), g2 = T.N(A + float2(0.2, 0.0));
float split = saturate((0.20 * saturate(T.N(X / float2(5.0, 19.0) + 31.0) * 2.8 - 1.15) - abs(g1 - 0.5) / max(abs(g2 - g1) * 4.0, 0.16)) / max(0.07, pix)) * saturate(1.4 - pix * 1.5);
float t = ring * 0.62 + fine * 0.38, brown = saturate(T.N(X / float2(9.0, 47.0) + 3.0) * 2.4 - 1.05);
float3 c = lerp(float3(0.066, 0.060, 0.050), float3(0.180, 0.167, 0.142), t);
c = lerp(c, c * float3(1.18, 0.92, 0.66), brown * 0.55);
float damp = saturate(T.N(X / float2(5.0, 17.0) + 20.0) * 1.6 - 0.55) * lerp(0.30, 0.85, saturate(0.5 - 0.7 * Nw.y));       // the north side
damp = max(damp, saturate((22.0 - P.z) / 30.0 + T.N(X / 4.0) * 0.5 - 0.35));                        // and the foot
c = lerp(c, float3(0.046, 0.055, 0.024), damp * 0.72);
c *= 1.0 - 0.84 * split;
float w = saturate(Wet);
OutRough = lerp(lerp(0.88, 0.95, damp), 0.42, w * 0.7);
return c * lerp(1.0, 0.52, w);
"""


def timber(name):
    m = C["new_material"](name)
    k = custom(m, TIMBER_HLSL, "TD old timber", ("UV", "P", "Nw", "Rnd", "Wet"), ("OutRough",), -500, 0)
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), k, "UV")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 120), k, "P")
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 240), k, "Nw")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 340), k, "Rnd")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 440, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Wetness"), k, "Wet")
    mel.connect_material_property(c1(m, 0.20, -300, 300), "", MP.MP_SPECULAR)
    return close(m, k, k, wet=None, rough_out="OutRough")


CLOTH_HLSL = r"""
// Cloth out of the lost flats after some weeks in the rubble. UV: metres on the sheet itself (td_rim_rags.py), so that weave, stripes and hems go with
// the folds; the import turns V round. Size: the sheet in cm, and which it is: 0 a curtain, 1 a bath towel, 2 a bed sheet.
struct TDCloth
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float Slub(float2 X) { return 0.5 * N(float2(X.x * 7.0, X.y * 0.30)) + 0.5 * N(float2(X.x * 0.30, X.y * 7.0) + 9.0); }        // threads that are thicker in places
    float Loops(float2 X) { return 0.62 * N(X * 4.6) + 0.38 * N(X * 9.7 + 3.0); }
    float Line(float d, float half_, float pix) { return saturate((half_ - abs(d)) / max(0.03, pix) + 0.5) * saturate(half_ * 3.0 / max(half_ * 3.0, pix)); }
};
TDCloth C;
float2 X = float2(UV.x, 1.0 - UV.y) * 100.0;
float pix = max(length(ddx(X)), length(ddy(X))), fine = saturate(1.6 - pix * 9.0);                    // cm a pixel: what is finer fades before it flickers
float slub = lerp(0.5, C.Slub(X), saturate(1.8 - pix * 8.0)), hem = min(X.x, min(X.y, Size.y - X.y));
float3 c;
float2 slope = 0.0;
float rough = 0.94;
if (Size.z < 0.5)
{
    // furnishing cotton of the eighties: wine red and old rose in stripes, gold threads beside them, a flower in every second one
    float s = X.x / 6.5, k = frac(s) - 0.5, odd = step(1.0, fmod(s, 2.0));
    float3 wine = float3(0.128, 0.024, 0.030), rose = float3(0.260, 0.150, 0.112), gold = float3(0.330, 0.225, 0.095), leaf = float3(0.050, 0.070, 0.038);
    c = lerp(wine, rose, odd);
    c = lerp(c, gold, 0.75 * C.Line((abs(k) - 0.42) * 6.5, 0.10, pix));
    c = lerp(c, gold, 0.55 * C.Line((abs(k) - 0.35) * 6.5, 0.05, pix));
    float2 q = float2(k * 6.5, (frac(X.y / 9.0 + 0.5 * step(2.0, fmod(s, 4.0))) - 0.5) * 9.0);
    float r = length(q), a = atan2(q.y, q.x + 1e-4);
    float stem = C.Line(q.x - 0.35 * sin(q.y * 1.1), 0.07, pix) * step(q.y, -0.6) * step(-3.7, q.y);
    float2 l1 = float2(dot(q - float2(0.62, -2.2), float2(0.80, 0.60)), dot(q - float2(0.62, -2.2), float2(-0.60, 0.80)));
    float2 l2 = float2(dot(q - float2(-0.62, -2.9), float2(-0.80, 0.60)), dot(q - float2(-0.62, -2.9), float2(0.60, 0.80)));
    float leaves = max(saturate((1.0 - length(l1 / float2(0.75, 0.27))) * 4.0), saturate((1.0 - length(l2 / float2(0.75, 0.27))) * 4.0));
    float bloom = saturate((0.98 + 0.27 * cos(a * 5.0) - r) / max(0.08, pix)), heart = saturate((0.34 - r) / max(0.08, pix));
    float inner = saturate((0.62 + 0.14 * cos(a * 5.0 + 3.1) - r) / max(0.10, pix));
    c = lerp(c, leaf, odd * max(stem, leaves) * 0.85);
    c = lerp(lerp(lerp(c, wine, odd * bloom), wine * 1.9 + 0.02, odd * inner * 0.6), gold, odd * heart * 0.9);
    float sun = saturate(C.N(float2(X.x / 8.5, X.y / 90.0) + 2.0) * 1.9 - 0.65);                       // bleached where a pleat stood to the window
    c = lerp(c, dot(c, float3(0.35, 0.45, 0.20)) * float3(1.55, 1.42, 1.22) + 0.02, sun * 0.55);
    c *= 0.80 + 0.40 * slub;
}
else if (Size.z < 1.5)
{
    // terry: loops of two millimetres, wet and lying down in tufts, worn thin in places; at either end a flat woven border with two pale stripes
    float end = min(X.x, Size.x - X.x), flat_ = saturate((end - 6.0) * 6.0) * saturate((10.5 - end) * 6.0);
    float loops = lerp(0.5, C.Loops(X), fine), thin = saturate(C.N(X / 11.0 + 7.0) * 2.2 - 1.0);
    float tuft = lerp(0.5, C.N(X / float2(0.55, 0.85) + 0.8 * C.N(X * 0.9)), saturate(1.6 - pix * 3.0));
    c = lerp(float3(0.052, 0.082, 0.134), float3(0.098, 0.134, 0.182), 0.65 * C.N(X / 17.0 + 21.0) + 0.35 * thin);
    c *= lerp(lerp(0.78, 1.20, loops) * lerp(0.84, 1.14, tuft), 0.86 + 0.30 * slub, flat_);
    c = lerp(c, float3(0.330, 0.325, 0.290) * (0.80 + 0.4 * slub), max(C.Line(end - 7.0, 0.42, pix), C.Line(end - 9.5, 0.42, pix)));
    float2 e = float2(0.07, 0.0);
    slope = (1.0 - flat_) * fine * 0.036 * (float2(C.Loops(X + e.xy), C.Loops(X + e.yx)) - C.Loops(X)) / 0.07;
    hem = min(hem, Size.x - X.x);
    rough = 0.97;
}
else
{
    // a cream sheet that has been washed for twenty years, its blue double stripe nearly gone
    float s = (frac(X.y / 5.6) - 0.5) * 5.6;
    c = float3(0.330, 0.300, 0.240) * (0.88 + 0.24 * slub);
    float worn = 0.35 + 0.65 * C.N(X / float2(31.0, 13.0) + 12.0);
    c = lerp(c, float3(0.130, 0.170, 0.235), worn * 0.80 * max(C.Line(s - 0.5, 0.17, pix), C.Line(s + 0.5, 0.17, pix)));
}
float seam = C.Line(hem - 1.9, 0.07, pix);                                                             // the hem's stitching
c *= 1.0 - 0.35 * seam * saturate(1.4 - pix * 3.0);
// silt: soaked up from what it lies on, dried with a dark edge, and splashed by the rain
float m = C.N(X / 27.0 + floor(Rnd * 37.0)) * 0.50 + C.N(X / 8.3 + 5.0) * 0.32 + C.N(X / 2.4 + 9.0) * 0.18 + 0.13 * (0.55 - Nw.z);
float mud = smoothstep(0.46, 0.63, m), rim = (m - 0.455) / 0.014, tide = exp(-rim * rim) * (0.4 + 0.6 * C.N(X / 6.0 + 15.0));
float3 silt = lerp(float3(0.066, 0.048, 0.032), float3(0.128, 0.098, 0.066), 0.6 * C.N(X / 3.3 + 40.0) + 0.4 * C.N(X / 0.7 + 4.0));
float2 g = X / 2.6, gi = floor(g), gp = g - gi - 0.5 - 0.5 * (float2(C.H(gi + 7.0), C.H(gi + 11.0)) - 0.5);
float big = C.H(gi + 3.0), splash = saturate((0.03 + 0.17 * big * big * big - length(gp)) / max(0.02, pix / 2.6)) * step(0.45, C.H(gi + 17.0)) * saturate(1.5 - pix * 2.0);
c = lerp(c, c * float3(0.60, 0.54, 0.45), tide * 0.65);
c = lerp(c, silt, saturate(mud * 0.88 + splash * 0.75) * lerp(1.0, 0.80 + 0.35 * slub, fine));
slope *= 1.0 - 0.6 * mud;
// it never dries down there
float w = saturate(0.35 + 0.65 * Wet);
OutRough = lerp(rough, 0.60, w * lerp(0.55, 0.85, mud));
OutN = normalize(float3(-slope, 1.0));
return c * lerp(1.0, 0.52, w);
"""


def cloth(name, kind, a, b):
    """A sheet of a by b metres on its UV0: kind 0 a curtain, 1 a bath towel, 2 a bed sheet."""
    m = C["new_material"](name)
    m.set_editor_property("two_sided", True)
    k = custom(m, CLOTH_HLSL, "TD cloth in the rubble", ("UV", "Size", "Nw", "Rnd", "Wet"), ("OutRough", "OutN"), -500, 0)
    n = unreal.CustomOutput()                                           # a new one: what the array hands out is a copy, and a normal of one number is black
    n.set_editor_property("output_name", "OutN")
    n.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    k.set_editor_property("additional_outputs", [k.get_editor_property("additional_outputs")[0], n])
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), k, "UV")
    link(c3(m, (a * 100.0, b * 100.0, float(kind)), -900, 120), k, "Size")
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 240), k, "Nw")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 340), k, "Rnd")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 440, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Wetness"), k, "Wet")
    mel.connect_material_property(c1(m, 0.22, -300, 300), "", MP.MP_SPECULAR)
    return close(m, k, k, k, wet=None, rough_out="OutRough", normal_out="OutN")


DOOR_HLSL = r"""
// an up-and-over door of the seventies: paint bleached in patches, runs down its ribs, splashed and rusting at the foot
struct TDDoor
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDDoor D;
float2 X = float2(P.x + P.y, P.z);
float n1 = D.N(X / 57.0), n2 = D.N(X / 13.0 + 4.0) * 0.65 + D.N(X / 3.7 + 9.0) * 0.35, run = D.N(float2(X.x / 3.5, X.y / 75.0));
float3 c = lerp(A, B, saturate(n1 * 1.7 - 0.35)) * (0.88 + 0.20 * n2);
c *= 1.0 - 0.34 * saturate((run - 0.52) * 3.0) * (0.5 + 0.5 * n1);
float foot = saturate((26.0 - P.z) / 26.0 + (n2 - 0.5) * 1.0);
float rust = saturate((n2 * 0.6 + run * 0.4 - 0.57) * 8.0) * saturate((52.0 - P.z) / 52.0 + 0.10);
c = lerp(c, float3(0.085, 0.068, 0.048), foot * 0.62);
c = lerp(c, float3(0.115, 0.042, 0.017) * (0.7 + 0.6 * run), rust * 0.85);
float w = saturate(Wet);
OutRough = lerp(lerp(0.52, 0.90, max(foot * 0.6, rust)), 0.24, w * 0.55);
return c * lerp(1.0, 0.86, w);
"""


def door(name, a, b):
    m = C["new_material"](name)
    k = custom(m, DOOR_HLSL, "TD garage door", ("A", "B", "P", "Wet"), ("OutRough",), -500, 0)
    link(c3(m, a, -900, 0), k, "A")
    link(c3(m, b, -900, 120), k, "B")
    link(ex(m, unreal.MaterialExpressionWorldPosition, -900, 240), k, "P")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 340, collection=eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather"), parameter_name="Wetness"), k, "Wet")
    mel.connect_material_property(c1(m, 0.35, -300, 300), "", MP.MP_SPECULAR)
    return close(m, k, k, wet=None, rough_out="OutRough")


def paint(name):
    """Thirty-year-old bay lines: greyed white, worn through wherever wheels turn."""
    m = C["new_material"](name)
    fine = world_noise(m, 0.16, 0.0, 1.0, -1300, 0, levels=4)
    wear = world_noise(m, 0.012, -0.30, 0.42, -1300, 200, levels=2)
    s = ex(m, unreal.MaterialExpressionAdd, -1050, 80)
    link(fine, s, "A")
    link(wear, s, "B")
    mask = ramp(m, s, 0.32, 5.0, -900, 80)
    dirt = world_noise(m, 0.03, 0.45, 1.0, -1300, -250, levels=3)
    col = op2(m, unreal.MaterialExpressionMultiply, c3(m, (0.42, 0.41, 0.38), -1050, -350), dirt, -800, -300)
    return close(m, col, c1(m, 0.72, -500, 100), wet=(0.5, True), mask=mask)


DUST_HLSL = r"""
// what came down with it lies on all that fell: earth and stone dust, thick on whatever faces up, a film with runs in it on whatever stands,
// in the colours that td_ue_hole.py gives the mud down there. Which way a surface faces is read from its own slope on the screen
struct TDDust
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDDust D;
float3 q = cross(ddx(P), ddy(P));
float up = abs(q.z) / max(length(q), 1e-5);
float n1 = D.N(P.xy / 130.0), n2 = D.N(P.xy / 37.0 + 5.0), n3 = D.N(P.xy / 8.0 + 2.0);
float top = smoothstep(0.30, 0.78, up + (n2 - 0.5) * 0.4);
float side = abs(q.x) > abs(q.y) ? P.y : P.x;
float run = D.N(float2(side / 6.0, P.z / 75.0)) * 0.6 + D.N(float2(side / 19.0 + 4.0, P.z / 160.0)) * 0.4;
float a = lerp(0.18 + 0.66 * run, 0.62 + 0.36 * n1, top) * (0.74 + 0.42 * n3);
a *= 1.0 - 0.5 * smoothstep(0.70, 0.88, D.N(P.xy / 240.0 + 11.0));           // washed by what drips from above
float car = 1e6;
CARS
[loop] for (int i = 0; i < COUNT; i++) car = min(car, length(P.xy - Cars[i]));
a = max(a, (0.52 + 0.36 * top) * (0.86 + 0.26 * n3) * (1.0 - smoothstep(165.0, 240.0, car)));      // most of all on the cars: white paint shows through less
a *= lerp(1.0, top, saturate((length(P.xy - float2(8010.0, -3200.0)) - 2150.0) / 300.0));      // the hole's walls keep their own face
a *= saturate((P.z + 14994.0) / 6.0) * saturate((-13020.0 - P.z) / 150.0);    // not on the water, and nothing above the heap
a *= saturate((length(P - Cam) - 95.0) / 40.0);                              // the player's own hands and tools stay out of it
float dry = saturate((P.z + 14998.0) / 45.0);                                // a hand above the water everything is soaked
float3 c = lerp(float3(0.082, 0.058, 0.037), float3(0.150, 0.128, 0.098), saturate(n2 * 1.3 - 0.35) * top) * (0.72 + 0.5 * n3);
OutRough = lerp(0.34, 0.93, dry);
OutAlpha = saturate(a);
return c * lerp(0.5, 1.0, dry);
"""


def floor_dust(name):
    """The decal over the wreckage on the hole's floor (place() puts one box over all of it)."""
    m = C["new_material"](name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)      # before the domain (Substrate)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    with open(os.path.join(SRC, "TD_Rim_Floor.json")) as f:      # raise its number in REV when the cars are moved
        cars = [q for k, v in sorted(json.load(f)["batches"].items()) if "Floor_Car_" in k for q in v]
    code = DUST_HLSL.replace("CARS", "const float2 Cars[%d] = { %s };" % (len(cars), ", ".join("float2(%.0f, %.0f)" % (q[0], q[1]) for q in cars))).replace("COUNT", str(len(cars)))
    k = custom(m, code, "TD floor dust", ("P", "Cam"), ("OutRough", "OutAlpha"), -500, 0)
    link(ex(m, unreal.MaterialExpressionWorldPosition, -800, 0), k, "P")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -800, 120), k, "Cam")
    mel.connect_material_property(k, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(k, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(k, "OutAlpha", MP.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def oil(name, colour, rough, thin):
    """A stain on the ground: a masked patch. thin: rubber, broken up by noise; else it is not drawn."""
    m = C["new_material"](name)
    fine = world_noise(m, 0.11, 0.0, 1.0, -1300, 0, levels=3)
    if thin:
        k = ramp(m, fine, 0.44, 4.0, -900, 80)
    else:
        k = c1(m, 0.0, -900, 80)                                  # the blots of SM_Rim_Paint looked like ink: the oil is in YARD_HLSL now, soft and in the bays
    col = op2(m, unreal.MaterialExpressionMultiply, c3(m, colour, -900, -300), world_noise(m, 0.05, 0.6, 1.5, -1100, -250, levels=2), -650, -260)
    return close(m, col, c1(m, rough, -500, 100), wet=(0.3, True), mask=k)


REV = {"M_Rim_Soil": 3, "M_Rim_Timber": 2, "M_Rim_Grass": 6, "M_Rim_GrassUV": 3, "M_Rim_Asphalt": 8, "M_Rim_Oil": 2, "M_Rim_FloorDust": 3, "M_Rim_Veneer": 2, "M_Rim_Door_A": 2, "M_Rim_Door_B": 2, "M_Rim_Door_C": 2, "M_Rim_Door_D": 2, "M_Rim_WaterBlue": 2, "M_Rim_GasYellow": 2, "M_Rim_DuctOrange": 2, "M_Rim_AsphaltUV": 4, "M_Rim_Path": 6, "M_Rim_PathUV": 4, "M_Rim_Kerb": 2}      # raise a number to have that material made again


def make_materials(want=()):
    """The materials that are missing, whose number in REV went up, or that want names. One takes 3 to 8 s: each is compiled
    for all the meshes that wear it."""
    todo = {
        "M_Rim_Oil": lambda: oil("M_Rim_Oil", (0.028, 0.026, 0.024), 0.55, False), "M_Rim_Rubber": lambda: oil("M_Rim_Rubber", (0.022, 0.021, 0.021), 0.80, True),
        "M_Rim_Timber": lambda: timber("M_Rim_Timber"),
        "M_Rim_Veneer": lambda: solid("M_Rim_Veneer", (0.105, 0.070, 0.042), (0.165, 0.120, 0.078), 0.72, scale=0.04),
        "M_Rim_Mattress": lambda: solid("M_Rim_Mattress", (0.30, 0.275, 0.23), (0.17, 0.135, 0.095), 0.92, scale=0.02),
        "M_Rim_Cloth_A": lambda: cloth("M_Rim_Cloth_A", 0, 1.05, 1.15),
        "M_Rim_Cloth_B": lambda: cloth("M_Rim_Cloth_B", 1, 1.22, 0.68),
        "M_Rim_Cloth_C": lambda: cloth("M_Rim_Cloth_C", 2, 1.40, 0.98),
        "M_Rim_Card": lambda: solid("M_Rim_Card", (0.20, 0.135, 0.075), (0.27, 0.19, 0.11), 0.9, scale=0.03),
        "M_Rim_Door_A": lambda: door("M_Rim_Door_A", (0.030, 0.085, 0.060), (0.055, 0.11, 0.085)),
        "M_Rim_Door_B": lambda: door("M_Rim_Door_B", (0.045, 0.075, 0.13), (0.085, 0.115, 0.16)),
        "M_Rim_Door_C": lambda: door("M_Rim_Door_C", (0.17, 0.045, 0.030), (0.22, 0.085, 0.055)),
        "M_Rim_Door_D": lambda: door("M_Rim_Door_D", (0.27, 0.27, 0.25), (0.36, 0.355, 0.33)),
        "M_Rim_Asphalt": lambda: asphalt("M_Rim_Asphalt", True), "M_Rim_AsphaltUV": lambda: asphalt("M_Rim_AsphaltUV", False),
        "M_Rim_Grass": lambda: grass("M_Rim_Grass", True), "M_Rim_GrassUV": lambda: grass("M_Rim_GrassUV", False),
        "M_Rim_Path": lambda: path("M_Rim_Path", True), "M_Rim_PathUV": lambda: path("M_Rim_PathUV", False),
        "M_Rim_Soil": lambda: earth("M_Rim_Soil"), "M_Rim_SoilUV": lambda: plain("M_Rim_SoilUV", "T_Rim_Soil", 2.5, False),
        "M_Rim_SubBaseUV": lambda: plain("M_Rim_SubBaseUV", "T_Rim_Stone", 1.2, False),
        "M_Rim_Section": lambda: plain("M_Rim_Section", "T_Rim_Section", 1.0, False, vary=(0.70, 1.15), scale=0.004, uv0=True),
        "M_Rim_Kerb": lambda: plain("M_Rim_Kerb", "T_Rim_Flag", 1.6, False, tint=(0.74, 0.73, 0.71), wet=(0.6, False), vary=(0.62, 1.1), scale=0.02),
        "M_Rim_Paint": lambda: paint("M_Rim_Paint"),
        "M_Rim_FloorDust": lambda: floor_dust("M_Rim_FloorDust"),
        "M_Rim_Iron": lambda: solid("M_Rim_Iron", (0.028, 0.026, 0.025), (0.085, 0.052, 0.034), 0.58, 0.55, 0.09, (0.3, False)),
        "M_Rim_Clay": lambda: solid("M_Rim_Clay", (0.20, 0.082, 0.045), (0.11, 0.058, 0.038), 0.46, 0.0, 0.06),
        "M_Rim_WireGreen": lambda: solid("M_Rim_WireGreen", (0.05, 0.13, 0.03), (0.16, 0.15, 0.03), 0.5),
        "M_Rim_DuctOrange": lambda: solid("M_Rim_DuctOrange", (0.25, 0.082, 0.028), (0.14, 0.066, 0.036), 0.70),
        "M_Rim_GasYellow": lambda: solid("M_Rim_GasYellow", (0.33, 0.215, 0.034), (0.21, 0.145, 0.050), 0.66),
        "M_Rim_WaterBlue": lambda: solid("M_Rim_WaterBlue", (0.028, 0.082, 0.205), (0.060, 0.088, 0.130), 0.66),
        "M_Rim_Root": lambda: solid("M_Rim_Root", (0.10, 0.07, 0.042), (0.17, 0.125, 0.075), 0.85),
    }
    made = {}
    for name, make in todo.items():
        asset, rev = BASE + "/Materials/" + name, str(REV.get(name, 1))              # not called path: that is a function above
        old = (eal.get_metadata_tag(eal.load_asset(asset), "TD_Rev") or "1") if eal.does_asset_exist(asset) else ""
        if want == ("all",) or name in want or old != rev:
            made[name] = make()
            eal.set_metadata_tag(made[name], "TD_Rev", rev)
            eal.save_loaded_asset(made[name], False)
    return made


def all_materials():
    """Ours, the city's and the kit's by name: what the slots of our meshes may ask for."""
    out = {}
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for folder in ("/Game/TheDrop/City/Cars", "/Game/TheDrop/Materials/HC", "/Game/TheDrop/City/Materials", BASE + "/Materials"):
        for d in reg.get_assets_by_path(folder, recursive=True):
            name = str(d.asset_name)
            out[name] = d
            if name.startswith("MI_"):                          # the cars' slots are called after the FBX's materials
                out["MC_" + name[3:]] = d
    for name in list(out):
        if name.startswith("MC_") and ("Glass" in name and "Lights" not in name or name.endswith("Transperent")):
            out[name] = out.get("M_City_CarGlass", out[name])
    for i in ("", "_1", "_2", "_5", "_7", "_8"):
        out.setdefault("MC_Pack_Glass" + i, out.get("M_City_CarGlass"))
    return out


# ------------------------------------------------------------------ meshes
LETTERED = ("SM_Rim_Sign_",)             # words that stand half a millimetre proud: Nanite takes them for flat and drops half the strokes from 4 m on


def letters():
    """Signs that came in as Nanite meshes before LETTERED was known."""
    for name in ("Danger", "Footpath", "FootpathFrame", "Road", "BallGames"):
        mesh = eal.load_asset(BASE + "/Meshes/SM_Rim_Sign_" + name)
        ns = mesh.get_editor_property("nanite_settings") if mesh else None
        if ns is not None and ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False)
            mesh.set_editor_property("nanite_settings", ns)
            eal.save_loaded_asset(mesh, False)
            log("%s: no Nanite, %d triangles" % (mesh.get_name(), mesh.get_num_triangles(0)))


def import_mesh(name, world_piece, mats):
    task = unreal.AssetImportTask()
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False), ("auto_generate_collision", False),
                 ("one_convex_hull_per_ucx", True), ("build_nanite", True), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    for k, v in (("filename", os.path.join(SRC, name + ".fbx")), ("destination_path", BASE + "/Meshes"), ("destination_name", name), ("automated", True), ("replace_existing", True),
                 ("save", False), ("options", ui)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = eal.load_asset(BASE + "/Meshes/" + name)
    if mesh is None:
        raise RuntimeError("could not import " + name)
    sms, missing = list(mesh.get_editor_property("static_materials")), []
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name"))
        got = mats.get(slot)
        if got is None:
            missing.append(slot)
            continue
        sm.set_editor_property("material_interface", got.get_asset() if hasattr(got, "get_asset") else got)
    mesh.set_editor_property("static_materials", sms)
    ns = mesh.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", not name.startswith(LETTERED))
    if world_piece:                                   # feet and ropes meet the fallback mesh: keep every triangle of it
        for k, v in (("fallback_target", getattr(unreal, "NaniteFallbackTarget", None) and unreal.NaniteFallbackTarget.PERCENT_TRIANGLES), ("fallback_percent_triangles", 1.0),
                     ("fallback_relative_error", 0.0)):
            try:
                if v is not None:
                    ns.set_editor_property(k, v)
            except Exception as e:  # noqa
                log("%s: %s" % (k, e))
    mesh.set_editor_property("nanite_settings", ns)
    bs = mesh.get_editor_property("body_setup")
    if world_piece and bs is not None:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh, False)
    if missing:
        unreal.log_warning("%s %s: no material for slots %s" % (TAG, name, missing))
    return mesh


def fence():
    """The council's fence panel. Its mesh is the city's (blender/td_city_lowbank.py -- only=SM_City_Heras); it comes in again here when that FBX has
    changed, with a thin box for the wire and one for each foot: a box round the whole thing would be 70 cm thick."""
    name = "SM_City_Heras"
    src, path_ = os.path.join(ROOT, "export", "city", name + ".fbx"), "/Game/TheDrop/City/Meshes/" + name
    with open(src, "rb") as f:
        stamp = hashlib.md5(f.read()).hexdigest()
    if eal.does_asset_exist(path_) and eal.get_metadata_tag(eal.load_asset(path_), "TD_SourceStamp") == stamp:
        return
    city = private("td_ue_city", "TD_CITY_NO_RUN")
    mesh = city.import_mesh(src, name)
    city.setup_mesh(mesh, name, {"M_City_Galv": eal.load_asset("/Game/TheDrop/City/Materials/M_City_Galv"), "M_HC_Concrete": eal.load_asset("/Game/TheDrop/Materials/HC/M_HC_Concrete")})
    ns = mesh.get_editor_property("nanite_settings")                      # wire: thinned out by Nanite it would be gone from ten metres on
    for k, v in (("shape_preservation", getattr(getattr(unreal, "NaniteShapePreservation", None), "PRESERVE_AREA", None)), ("preserve_area", True)):
        try:
            if v is not None:
                ns.set_editor_property(k, v)
                break
        except Exception:  # noqa: the older name
            pass
    mesh.set_editor_property("nanite_settings", ns)
    boxes = []
    for x, y, z, a, b, c in ((0, 0, 101, 351, 5, 202), (175, 0, 7, 23, 70, 14), (-173, 0, 6, 20, 62, 12)):
        box = unreal.KBoxElem()
        for key, v in (("center", unreal.Vector(x, y, z)), ("x", float(a)), ("y", float(b)), ("z", float(c))):
            box.set_editor_property(key, v)
        boxes.append(box)
    try:
        bs = mesh.get_editor_property("body_setup")
        agg = bs.get_editor_property("agg_geom")
        agg.set_editor_property("convex_elems", [])
        agg.set_editor_property("box_elems", boxes)
        bs.set_editor_property("agg_geom", agg)
        log("the fence: %d triangles, %d collision boxes" % (mesh.get_num_triangles(0), len(bs.get_editor_property("agg_geom").get_editor_property("box_elems"))))
    except Exception as e:  # noqa: then it keeps the box round all of it
        unreal.log_warning("%s %s: no boxes of its own (%s)" % (TAG, name, e))
    eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp)
    eal.save_loaded_asset(mesh, False)


def wrecks():
    """The three crushed cars wear their old paint without its lacquer: a clear coat takes no decal, and they shone white under the dust."""
    parent = eal.load_asset("/Game/TheDrop/City/Materials/M_City_CarPBR")
    for c in "ABC":
        mesh = eal.load_asset(BASE + "/Meshes/SM_Rim_Floor_Car_" + c)
        if mesh is None or parent is None:
            continue
        changed = 0
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            slot, old = str(sm.get_editor_property("material_slot_name")), sm.get_editor_property("material_interface")
            if not slot.startswith(("MC_Pack_Body", "MC_Pack_Optics")) or old is None or old.get_name().startswith("MI_Rim_Wreck"):
                continue
            name = "MI_Rim_Wreck" + slot[7:]
            path_ = BASE + "/Materials/" + name
            mic = eal.load_asset(path_) if eal.does_asset_exist(path_) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                name, BASE + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mic, parent)
            for k in ("BaseColorTex", "MetalRoughTex"):
                mel.set_material_instance_texture_parameter_value(mic, k, mel.get_material_instance_texture_parameter_value(old, k))
            for k in ("UsePalette", "RecolorPaint", "Kind"):
                mel.set_material_instance_scalar_parameter_value(mic, k, mel.get_material_instance_scalar_parameter_value(old, k))
            mel.set_material_instance_vector_parameter_value(mic, "Wheels", mel.get_material_instance_vector_parameter_value(old, "Wheels"))
            mel.update_material_instance(mic)
            eal.save_loaded_asset(mic, False)
            mesh.set_material(i, mic)
            changed += 1
        if changed:
            eal.save_loaded_asset(mesh, False)
            log("%s: %d slots without lacquer" % (mesh.get_name(), changed))


# ------------------------------------------------------------------ the level
SMALL = {"SM_Rim_Crumbs": 5000.0, "SM_Rim_Chunk": 9000.0, "SM_Rim_KerbWide": 16000.0, "SM_Rim_Cover": 7000.0, "SM_Rim_Stopcock": 3500.0}       # cull distances
SOFT = ("SM_Rim_Crumbs", "SM_Rim_Chunk", "SM_Rim_DrainPipe", "SM_Rim_LampFoot", "SM_Rim_KerbWide", "SM_Rim_Cover", "SM_Rim_Stopcock", "SM_City_Lamp")      # no collision


def dry(batches):
    """The wreckage on the hole's floor without the few pieces that would lie in its standing water (TD_Hole_Floor.json knows where that is)."""
    p = os.path.join(ROOT, "export", "hole", "TD_Hole_Floor.json")
    if not os.path.exists(p):
        return batches
    with open(p) as f:
        d = json.load(f)
    at = {(round(x), round(y)): z for x, y, z in d["points"]}
    out = {k: [q for q in v if at.get((round(q[0] / 100.0), round(-q[1] / 100.0)), 0.0) > d["water_z"] + 0.03] for k, v in batches.items()}
    log("the hole's floor: %d of %d pieces left out, they would lie in the water" % (sum(map(len, batches.values())) - sum(map(len, out.values())), sum(map(len, batches.values()))))
    return out


def place(lay):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    city = None
    for a in eas.get_all_level_actors():
        label = a.get_actor_label()
        if label.startswith("TD_Rim_"):
            eas.destroy_actor(a)
        elif label == "TD_City":
            city = a
    took = []
    keep = []
    for b in city.get_editor_property("batches"):
        mesh = b.get_editor_property("mesh")
        name = mesh.get_name() if mesh else ""
        if name in TAKES:
            took.append(name)
        else:
            keep.append(b)
    if took:
        city.set_editor_property("batches", keep)
        city.rebuild()
    log("TD_City: took out %s, %d batches stay" % (took or "nothing (done before)", len(keep)))
    more, skip = [], os.environ.get("TD_RIM_SKIP", "").split(",")
    for fn in ("TD_Rim_Estate.json", "TD_Rim_Floor.json"):
        if os.path.exists(os.path.join(SRC, fn)) and fn[:-5] not in skip:
            with open(os.path.join(SRC, fn)) as f:
                more.append((fn[:-5], json.load(f)))
            if fn == "TD_Rim_Floor.json":
                more[-1][1]["batches"] = dry(more[-1][1]["batches"])
    for name in lay["world"] + ["SM_Rim_Cables"] + [w for _, d in more for w in d.get("world", [])]:
        mesh = eal.load_asset(BASE + "/Meshes/" + name)
        if mesh is None:
            unreal.log_warning("%s no mesh %s" % (TAG, name))
            continue
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        a.set_actor_label("TD_Rim_" + name[7:])
        a.set_folder_path("Rim")
        smc = a.static_mesh_component
        smc.set_static_mesh(mesh)
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        if name in ("SM_Rim_Paint", "SM_Rim_Cables", "SM_Rim_WashingLines", "SM_Rim_Swings", "SM_Rim_PathSides", "SM_Rim_TurfLips") or name.startswith("SM_Rim_Floor"):
            smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            if name == "SM_Rim_Paint":
                smc.set_editor_property("cast_shadow", False)
    n = pieces(eas, "TD_Rim_Pieces", lay["batches"]) + pieces(eas, "TD_Rim_Street", lay.get("street", {}))
    for label, d in more:
        n += pieces(eas, label, d["batches"])
        if label == "TD_Rim_Floor":
            a = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(8010, -3200, -14050), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
            a.set_actor_label("TD_Rim_FloorDust")
            a.set_folder_path("Rim")
            k = a.get_component_by_class(unreal.DecalComponent)
            k.set_editor_property("decal_size", unreal.Vector(1050.0, 2750.0, 2750.0))
            k.set_decal_material(eal.load_asset(BASE + "/Materials/M_Rim_FloorDust"))
            k.set_editor_property("fade_screen_size", 0.0)
    settle(eas)
    ok = les.save_current_level()
    log("%d ground pieces, %d instances; saved %s" % (len(lay["world"]), n, ok))


LAID_FLAT = ("SM_City_Car", "SM_City_Van", "SM_City_Bin", "SM_City_Lamp", "SM_City_Bollard", "SM_City_Beacon", "SM_City_Gully", "SM_City_Litter", "SM_City_WheelieBin", "SM_City_Sign20")


def settle(eas):
    """What other scripts put on a flat street goes down with it where it has sunk towards the hole (TD_Sag.json, as in td_ue_plants.py): a bin, a lamp,
    a car and some litter hung up to 8 cm in the air. Only heights that are still the flat street's, 0 or 15, so that a second run changes nothing."""
    p = os.path.join(ROOT, "export", "plants", "TD_Sag.json")
    if not os.path.exists(p):
        return
    with open(p) as f:
        g = json.load(f)

    def at(a, x, y):
        u, v = (x - g["x0"]) / g["step"], (y - g["y0"]) / g["step"]
        i, j, w = int(u), int(v), g["n"]
        if not (0 <= u < w - 1 and 0 <= v < w - 1):
            return None
        q = [k for k in (a[j * w + i], a[j * w + i + 1], a[(j + 1) * w + i], a[(j + 1) * w + i + 1]) if k is not None]
        if len(q) < 4:
            return sum(q) / len(q) if q else None
        u, v = u - i, v - j
        return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v
    for act in eas.get_all_level_actors():
        if not isinstance(act, unreal.TDInstancedSet) or act.get_actor_label().startswith("TD_Rim_"):
            continue
        batches, moved = [], []
        for b in act.get_editor_property("batches"):
            mesh = b.get_editor_property("mesh")
            if mesh and mesh.get_name().startswith(LAID_FLAT):
                ts, n = [], len(moved)
                tol, least = (1.2, -2.0) if "Litter" in mesh.get_name() else (0.05, -0.5)      # paper lies a few millimetres up
                for t in b.get_editor_property("transforms"):
                    q = t.translation
                    if min(abs(q.z), abs(q.z - 15.0)) < tol:
                        h = at(g["pave"], q.x, q.y) if 0.0 < q.y < 300.0 else None
                        d = h - 15.0 if h is not None else at(g["road"], q.x, q.y)
                        if d is not None and d < least:
                            t = unreal.Transform(location=unreal.Vector(q.x, q.y, q.z + d), rotation=t.rotation.rotator(), scale=t.scale3d)
                            moved.append((mesh.get_name()[8:], round(d, 1)))
                    ts.append(t)
                if len(moved) > n:
                    b.set_editor_property("transforms", ts)
            batches.append(b)
        if moved:
            act.set_editor_property("batches", batches)
            act.rebuild()
            log("%s: %d went down with the street, %s at most" % (act.get_actor_label(), len(moved), min(moved, key=lambda q: q[1])))


def spots(items):
    return [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=r, pitch=p, yaw=w), scale=unreal.Vector(s, s, s)) for (x, y, z, p, w, r, s) in items]


def crumbs(lay, lead):
    """New places for the heaps of crumbs (blender/td_rim_crumbs.py) or the lumps of concrete, and nothing else."""
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    act = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "TD_Rim_Pieces")
    batches, was, now = list(act.get_editor_property("batches")), 0, 0
    for b in batches:
        mesh = b.get_editor_property("mesh")
        if mesh and mesh.get_name().startswith(lead):
            items = lay["batches"][mesh.get_name()]
            was, now = was + len(b.get_editor_property("transforms")), now + len(items)
            b.set_editor_property("transforms", spots(items))
    act.set_editor_property("batches", batches)
    act.rebuild()
    log("%s: %d, before %d; saved %s" % (lead, now, was, les.save_current_level()))


def pieces(eas, label, table):
    """One TDInstancedSet from a table of mesh name -> placements."""
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label(label)
    act.set_folder_path("Rim")
    batches, n = [], 0
    for name, items in sorted(table.items()):
        folder = "/Game/TheDrop/City/Meshes/" if name.startswith("SM_City_") else "/Game/TheDrop/Environment/HalloranCourt/Meshes/" if name.startswith("SM_HC_") else BASE + "/Meshes/"
        mesh = eal.load_asset(folder + name)
        if mesh is None:
            unreal.log_warning("%s no mesh %s" % (TAG, name))
            continue
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", mesh)
        tb.set_editor_property("collision", not name.startswith(SOFT))
        tb.set_editor_property("cull_distance", next((d for k, d in SMALL.items() if name.startswith(k)), 0.0))
        if name.startswith(("SM_Rim_Crumbs", "SM_Rim_Cover", "SM_Rim_Stopcock")):
            tb.set_editor_property("lumen_scene", False)
        tb.set_editor_property("transforms", spots(items))
        batches.append(tb)
        n += len(items)
    act.set_editor_property("batches", batches)
    act.rebuild()
    log("%s: %d batches, %d instances" % (label, len(batches), n))
    return n


def streets():
    """The street's own two materials, made again by the scripts that own them, with td_road_surface.py's newest version."""
    old = {k: os.environ.get(k) for k in ("TD_TEXTURED_ONLY", "TD_RAIN_NO_RUN")}
    try:
        os.environ["TD_TEXTURED_ONLY"] = "M_REF_Asphalt"
        private("td_ue_textured_materials", "TD_RAIN_NO_RUN")              # does its work when it is loaded
        private("td_ue_city", "TD_CITY_NO_RUN").mat_paving()
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    for path in ("/Game/TheDrop/Materials/HC/M_REF_Asphalt", "/Game/TheDrop/City/Materials/M_City_Paving"):
        m = eal.load_asset(path)
        for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
            mel.set_material_usage(m, u)
        mel.recompile_material(m)
        eal.save_loaded_asset(m, False)
    log("street materials: M_REF_Asphalt, M_City_Paving")


def main():
    only = os.environ.get("TD_RIM_ONLY", "").lower()
    with open(os.path.join(SRC, "TD_Rim_Layout.json")) as f:
        lay = json.load(f)
    if only in ("crumbs", "chunk"):
        return crumbs(lay, "SM_Rim_" + only.capitalize())
    # whatever is missing or has changed comes first, also before placing
    if lay:
        made = make_materials(tuple(q for q in os.environ.get("TD_RIM_MATS", "").split(",") if q))
        log("materials made: %s" % (", ".join(sorted(made)) or "none, all up to date"))
        if only == "materials":
            return
        with open(os.path.join(SRC, "TD_Rim_Stamps.json")) as f:
            stamps = json.load(f)
        mats, n, same = all_materials(), 0, 0
        for name, stamp in sorted(stamps.items()):
            path = BASE + "/Meshes/" + name
            if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
                same += 1
                continue
            if not os.path.exists(os.path.join(SRC, name + ".fbx")):
                continue
            mesh = import_mesh(name, name in lay["world"], mats)
            eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp)
            eal.save_loaded_asset(mesh, False)
            n += 1
        log("%d meshes imported, %d unchanged" % (n, same))
        wrecks()
        letters()
        flag, mark = "/Game/TheDrop/City/Materials/M_City_Paving", "4"
        if eal.get_metadata_tag(eal.load_asset(flag), "TD_RoadRev") != mark:
            streets()
            m = eal.load_asset(flag)
            eal.set_metadata_tag(m, "TD_RoadRev", mark)
            eal.save_loaded_asset(m, False)
        zinc, mark = eal.load_asset("/Game/TheDrop/City/Materials/M_City_Galv"), "3"        # the fence's, the posts' and the signs' own steel
        if zinc and eal.get_metadata_tag(zinc, "TD_GalvRev") != mark:
            m = private("td_ue_city", "TD_CITY_NO_RUN").mat_galv()
            eal.set_metadata_tag(m, "TD_GalvRev", mark)
            eal.save_loaded_asset(m, False)
            log("M_City_Galv made again")
        fence()
        if only == "assets":
            return
    place(lay)


if not os.environ.get("TD_RIM_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
