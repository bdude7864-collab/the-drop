"""THE DROP - the shops and houses of Low Bank as seen from the pavement (L_HalloranCourt's city). Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_fronts.py -unattended

It needs the pictures of blender/td_front_textures.py and td_front_displays.py and the meshes of blender/td_front_kit.py in
export/fronts. Everything goes to /Game/TheDrop/City/Fronts.

1. Materials. The terraces and shops of the city are instances of a few meshes, so their variety comes from the material:
   from the instance's own space it knows which house along the row it is on (HouseWidth, HouseOffset on the material
   instance), takes that house's place in the world, and turns it into eight numbers (HOUSE_B_HLSL; house_numbers() below is
   the same sum in Python). They pick bare, sooted or painted brick or render, its colours, how dirty it is, whether the
   gutter leaks, and the colours of frames, doors, sills and gutters, all changing exactly at the party walls. The dirt has
   its reasons: black crust and runs under each sill, soot under the eaves, splash and moss at the foot, a tide mark of
   salts, green where a gutter leaks. The shared M_HC_ materials of Halloran Court are not touched: the seven city meshes
   get M_Front_ versions instead (run this again after td_ue_city.py has re-imported them).
2. The dressing meshes: shopfronts with their signs, upper floors, and the houses' doors, pipes and boxes. A mesh is
   imported again only when its shape changed.
3. Placement: one TDInstancedSet, TD_Fronts. Halloran Road's rows near the start have a dressing of their own, everything else
   gets a variant, never the same one twice in a row. The layout's "far" batches get none.

TD_FRONTS_ONLY=materials, meshes, buildings or place does one step (several with commas); without it all of them run. The level
uses these assets, so in the job queue this goes in as a level job (level=True), or saving them fails while another editor
has the level open. MPC_TD_Weather's Gloom lights the lit shops, and its Blackout puts them out within about 220 m of
the hole (its HoleCentre, which a mission that moves the city sets).
"""
import json
import math
import os
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_CITY_NO_RUN"] = "1"
import td_ue_city as city  # noqa: E402
from td_ue_city import c1, c3, custom, ex, link  # noqa: E402

TAG = "[TD fronts]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "fronts")
DST = "/Game/TheDrop/City/Fronts"
MESHES, MATS, TEXS = DST + "/Meshes", DST + "/Materials", DST + "/Textures"
CITY_MESHES = "/Game/TheDrop/City/Meshes"
WEATHER = city.WEATHER_MPC
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()
F3, F1, F2, F4 = (unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                  unreal.CustomMaterialOutputType.CMOT_FLOAT4)

# mesh: house width, offset of the party walls, half the building, windows (from the nearer party wall), storeys, eaves... in the
# units of td_city_lowbank.terrace() and shops(). Kind 0 brick, 1 stucco. Par0 makes the first house from the left number 0.
FRONTS = {
    "SM_City_Terrace4": dict(HouseWidth=500, HouseOffset=0, HalfWidth=1000, Kind=0, FirstFloor=3.0, Storey=3.0, Storeys=1, WinA=0.7, WinB=1.85, Sill=0.8, Eaves=6.0, GroundWin=1, Par0=2),
    "SM_City_Terrace5": dict(HouseWidth=500, HouseOffset=250, HalfWidth=1250, Kind=0, FirstFloor=3.0, Storey=3.0, Storeys=1, WinA=0.7, WinB=1.85, Sill=0.8, Eaves=6.0, GroundWin=1, Par0=2),
    "SM_City_Terrace6": dict(HouseWidth=500, HouseOffset=0, HalfWidth=1500, Kind=0, FirstFloor=3.0, Storey=3.0, Storeys=1, WinA=0.7, WinB=1.85, Sill=0.8, Eaves=6.0, GroundWin=1, Par0=3),
    "SM_City_Terrace3R": dict(HouseWidth=600, HouseOffset=300, HalfWidth=900, Kind=1, FirstFloor=3.0, Storey=3.0, Storeys=2, WinA=0.7, WinB=1.85, Sill=0.8, Eaves=9.0, GroundWin=1, Par0=1),
    "SM_City_ShopRow4": dict(HouseWidth=600, HouseOffset=0, HalfWidth=1200, Kind=0, FirstFloor=4.0, Storey=3.0, Storeys=2, WinA=0.9, WinB=2.2, Sill=0.85, Eaves=10.0, GroundWin=0, Par0=2),
    "SM_City_ShopRow3": dict(HouseWidth=600, HouseOffset=300, HalfWidth=900, Kind=1, FirstFloor=4.0, Storey=3.0, Storeys=3, WinA=0.9, WinB=2.2, Sill=0.85, Eaves=13.0, GroundWin=0, Par0=1),
    "SM_City_ShopCorner": dict(HouseWidth=600, HouseOffset=0, HalfWidth=600, Kind=0, FirstFloor=4.0, Storey=3.0, Storeys=2, WinA=0.9, WinB=2.2, Sill=0.85, Eaves=10.0, GroundWin=0, Par0=1),
}


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def warn(msg):
    unreal.log_warning("%s %s" % (TAG, msg))


# ------------------------------------------------------------------ the house's own numbers, in HLSL and in Python
HOUSE_A_HLSL = r"""
// which house of the row this is: its middle on the ground (local cm), and where on its front we are (m from its left wall)
float x = clamp(LP.x, 2.0 - HalfW, HalfW - 2.0) + Off;
float i = floor(x / HW);
U = (x - i * HW) / 100.0;
Zl = LP.z / 100.0;
Par = fmod(i + Par0 + 8.0, 2.0);
Front = abs(LP.y) < 45.0 ? 1.0 : 0.0;
return float3((i + 0.5) * HW - Off, 0.0, 0.0);
"""
HOUSE_B_HLSL = r"""
// eight numbers 0..1 from the house's place in the city (the instanced set's own space, whole metres), integer arithmetic: the
// same in Python, and the same where a level streams the city in turned and moved
float3 m = HC / 100.0;
// (0.675 keeps every house of the layout at least a centimetre from a rounding edge)
int cx = (int)floor(m.x + 0.675), cy = (int)floor(m.y + 0.675);
uint h = ((uint)(cx + 8192) * 73856093u) ^ ((uint)(cy + 8192) * 19349663u);
h ^= h >> 13; h *= 1274126177u; h ^= h >> 16;
uint g = h * 2654435761u; g ^= g >> 15; g *= 2246822519u; g ^= g >> 13;
Q = float4(g & 1023u, (g >> 10) & 1023u, (g >> 20) & 1023u, ((g >> 5) ^ (h >> 7)) & 1023u) / 1023.0;
return float4(h & 1023u, (h >> 10) & 1023u, (h >> 20) & 1023u, ((h >> 5) ^ (g >> 9)) & 1023u) / 1023.0;
"""


def house_numbers(x, y):
    """The eight numbers of the house whose front's middle is at Unreal (x, y) cm."""
    M = 0xFFFFFFFF
    cx, cy = int(math.floor(x / 100.0 + 0.675)), int(math.floor(y / 100.0 + 0.675))
    h = (((cx + 8192) * 73856093) & M) ^ (((cy + 8192) * 19349663) & M)
    h ^= h >> 13
    h = (h * 1274126177) & M
    h ^= h >> 16
    g = (h * 2654435761) & M
    g ^= g >> 15
    g = (g * 2246822519) & M
    g ^= g >> 13
    a = (h & 1023, (h >> 10) & 1023, (h >> 20) & 1023, ((h >> 5) ^ (g >> 9)) & 1023, g & 1023, (g >> 10) & 1023, (g >> 20) & 1023, ((g >> 5) ^ (h >> 7)) & 1023)
    return [v / 1023.0 for v in a]


BLACKOUT_HLSL = r"""
// the power cut round the hole: out within about 220 m of it, building by building, the edge ragged and soft
float hd = length(WPos.xy / 100.0 - HoleC.xy / 100.0);
float2 bc = floor(WPos.xy / 1800.0);
float bj = frac(sin(dot(bc, float2(12.9898, 78.233))) * 43758.5453);
float br = 270.0 * saturate(Blackout) - 60.0;          // it runs outwards as Blackout goes from 0 to 1
float off = 1.0 - smoothstep(br, br + 20.0, hd + (bj - 0.5) * 64.0);
"""
WALL_HLSL = r"""
float hw = HW / 100.0;
float hx = min(U, hw - U);
float z = Zl - 0.15;                                   // above the pavement
float big = G1.r, runs = saturate(G2.g * 0.65 + G1.g * 0.45), speck = G2.b, flake = G1.a;
float3 vc = VC.rgb * VC.rgb;
// ---- what the wall is: 0 bare brick, 1 painted brick, 2 render
float fin = 0.0;
if (Kind < 0.5) fin = R.x < 0.14 ? 2.0 : (R.x < 0.33 ? 1.0 : 0.0);
else fin = R.x < 0.78 ? 2.0 : (R.x < 0.90 ? 1.0 : 0.0);
const float3 pal[14] = { float3(0.60,0.59,0.55), float3(0.55,0.49,0.37), float3(0.40,0.41,0.41), float3(0.45,0.40,0.31), float3(0.63,0.62,0.58), float3(0.50,0.45,0.35),
                         float3(0.34,0.43,0.49), float3(0.30,0.35,0.27), float3(0.52,0.36,0.32), float3(0.46,0.33,0.16), float3(0.56,0.52,0.43), float3(0.15,0.19,0.23),
                         float3(0.33,0.16,0.10), float3(0.48,0.47,0.43) };
float3 coat = pal[(int)min(6.0, R.z * 7.0) * 2 + (int)(Par + 0.5)];                        // odd and even houses draw from different paints: never the same next door
if (max(VC.r, max(VC.g, VC.b)) > 0.03) { coat = vc; fin = VC.a > 0.65 ? 2.0 : 1.0; }
coat = lerp(coat, dot(coat, float3(0.33, 0.34, 0.33)) * float3(1.04, 1.0, 0.92), 0.24) * 0.74;      // a poor district: cheap paint, long ago
// ---- the bricks under it
float t = R.y;
float3 a, b, mo;
if (t < 0.44)      { a = float3(0.170,0.066,0.044); b = float3(0.272,0.120,0.080); mo = float3(0.260,0.232,0.190); }   // red
else if (t < 0.66) { a = float3(0.060,0.040,0.033); b = float3(0.135,0.078,0.058); mo = float3(0.095,0.086,0.076); }  // black with soot
else if (t < 0.86) { a = float3(0.105,0.052,0.042); b = float3(0.198,0.102,0.075); mo = float3(0.190,0.175,0.150); }     // plum
else               { a = float3(0.255,0.190,0.112); b = float3(0.370,0.290,0.184); mo = float3(0.270,0.246,0.208); }     // buff
float3 br = lerp(a, b, BM.b) * (0.45 + 1.1 * BM.r);
br *= frac(BM.b * 7.31) > 0.91 ? 0.42 : 1.0;                                          // a burnt brick here and there
float repoint = smoothstep(0.62, 0.68, big) * step(0.45, Q.z);                          // patches pointed again in hard grey cement
mo = lerp(mo, float3(0.40,0.39,0.37), repoint * 0.85);
float3 brick = lerp(br, mo * (0.6 + 0.8 * BM.r), BM.g);
float3 c = brick;
float rough = 0.92, na = 1.0;
float foot = exp(-max(z, 0.0) * 1.7);
if (fin > 1.5)
{
    // render: patched, crazed, blown off in places low down
    float gone = smoothstep(0.0, 0.03, flake - (1.0 - (0.03 + 0.12 * foot * step(0.5, Q.w) + 0.05 * step(0.8, Q.x)) * (0.15 + 1.7 * big * big)));
    float2 pc = float2(lerp(0.6, hw - 0.6, Q.y), lerp(1.0, 5.0, Q.z)), ps = float2(lerp(0.3, 1.1, Q.w), lerp(0.25, 0.9, Q.x));
    float2 pd = (abs(float2(U, z) - pc) - ps) + (big - 0.5) * 0.25;
    float mend = 1.0 - saturate(max(pd.x, pd.y) * 40.0);
    c = coat * (0.90 + 0.16 * big) * lerp(1.0, 0.80, mend * step(0.35, Q.y));
    c = lerp(c, brick * 0.9, gone);
    rough = 0.88; na = lerp(0.10, 1.0, gone);
}
else if (fin > 0.5)
{
    float gone = smoothstep(0.0, 0.03, flake - (1.0 - (0.03 + 0.12 * Q.w * Q.w + 0.22 * foot) * (0.15 + 1.7 * big * big)));   // in patches, most at the foot
    c = coat * (0.80 + 0.36 * BM.r) * (1.0 - 0.14 * BM.g);
    c = lerp(c, brick, gone);
    rough = lerp(0.62, 0.92, gone); na = lerp(0.8, 1.0, gone);
}
// ---- a hundred years of coal smoke, and what the rain has done with it
float soot = lerp(0.06, 0.62, R.w * R.w) * (0.40 + 0.80 * big) * lerp(0.9, 1.35, saturate((z - 2.5) / 6.0));
c *= lerp(1.0, 0.36, saturate(soot));
c *= 1.0 - 0.30 * runs * (0.35 + R.w * 0.8);
// black crust and runs under every sill
float below = 99.0;
for (int k = 0; k < 3; k++)
{
    float dz = First + k * SH + Sill - Zl;
    if (k < (int)(Storeys + 0.5) && dz > 0.0 && dz < below) below = dz;
}
float span = smoothstep(WA - 0.22, WA - 0.04, hx) * (1.0 - smoothstep(WB + 0.04, WB + 0.22, hx));
float ends = exp(-abs(hx - WA + 0.05) * 13.0) + exp(-abs(hx - WB - 0.05) * 13.0);
float st = (span * 0.50 * exp(-below * 2.4) + ends * 0.80 * exp(-below * 1.05)) * (0.30 + 1.0 * runs);
if (GW > 0.5)
{
    float g0 = lerp(1.95, 0.75, Par), g1 = lerp(4.25, 3.05, Par), gz = 0.85 - Zl;
    if (gz > 0.0)
        st += (step(g0 - 0.06, U) * step(U, g1 + 0.06) * 0.45 * exp(-gz * 3.0) + (exp(-abs(U - g0 + 0.05) * 13.0) + exp(-abs(U - g1 - 0.05) * 13.0)) * 0.7 * exp(-gz * 1.5)) * (0.3 + runs);
}
c = lerp(c, c * float3(0.24, 0.225, 0.21), saturate(st) * Front);
// under the eaves or the cornice it never gets washed; the parapet above streaks down from its coping
float e = Eaves - Zl;
c *= 1.0 - 0.55 * exp(-abs(e) * (e > 0.0 ? 2.6 : 5.0)) * (0.45 + 0.55 * big);
// splash at the foot, moss where it stays damp, a tide line of salts
float sp = saturate(1.05 - z / 0.55 + (big - 0.5) * 0.9);
c = lerp(c, c * 0.52 + float3(0.011, 0.011, 0.008), sp * 0.75);
c = lerp(c, float3(0.040, 0.055, 0.024), saturate(1.0 - z / 0.42 + speck * 0.6 - 0.45) * step(Q.x, 0.6) * 0.65);
float tide = (z - 0.90 - 0.45 * (big - 0.5)) / 0.13;
c = lerp(c, float3(0.44, 0.43, 0.40), exp(-tide * tide) * step(0.6, Q.y) * (0.15 + 0.45 * speck) * (fin < 1.5 ? 1.0 : 0.4));
// the gutter over this party wall leaks: a green stripe down beside the pipe
float leak = step(Q.x, 0.30) * exp(-(U / 0.34) * (U / 0.34)) * (0.30 + 0.75 * runs) * saturate(1.25 - abs(z - lerp(1.5, Eaves, Q.y)) / 3.4) * Front;
c = lerp(c, float3(0.032, 0.046, 0.018), saturate(leak) * 0.85);
c *= lerp(0.55, 1.0, saturate(hx / 0.014 + (1.0 - Front)));                              // the joint between two houses
// ---- wet
float w = saturate(Wet) * saturate(0.45 + 0.35 * runs + 0.4 * exp(-max(z, 0.0) * 0.9));
c *= lerp(1.0, fin > 0.5 ? 0.78 : 0.55, w);
OutRough = lerp(rough, 0.34, w * 0.75);
OutN = na;
return c;
"""
STONE_HLSL = r"""
// sills, lintels, plinths, copings, steps: bare or painted, one owner's choice per house
float big = G1.r, runs = G1.g, speck = G2.b;
const float3 pal[8] = { float3(0.36,0.32,0.255), float3(0.30,0.29,0.27), float3(0.58,0.57,0.53), float3(0.40,0.355,0.27), float3(0.115,0.105,0.10), float3(0.52,0.47,0.36), float3(0.30,0.28,0.25), float3(0.05,0.05,0.052) };
int i = (int)min(7.0, Q.y * 8.0);
float3 c = pal[i];
float painted = (i == 2 || i == 5 || i == 7) ? 1.0 : 0.0;
float gone = smoothstep(0.0, 0.03, G2.a - (1.0 - 0.10 - 0.18 * Q.w)) * painted;
c = lerp(c, float3(0.31, 0.29, 0.25), gone);
c *= 0.45 + 1.7 * CT.g;                                                                  // the stone's own grain and streaks
c *= 0.82 + 0.32 * big;
float up = saturate(Nz), dn = saturate(-Nz);
c = lerp(c, float3(0.145, 0.135, 0.105), up * (0.25 + 0.5 * big));                        // dirt lies on top
c = lerp(c, float3(0.10, 0.125, 0.045), up * smoothstep(0.35, 0.9, speck) * 0.6);         // lichen
c *= lerp(1.0, 0.30, dn * 0.9);                                                           // soot hangs under
c *= 1.0 - 0.45 * runs * (1.0 - up) * (0.4 + 0.6 * R.w);
float z = Zl - 0.15;
c = lerp(c, c * 0.55 + float3(0.012, 0.013, 0.008), saturate(1.0 - z / 0.40 + (big - 0.5) * 0.8) * 0.7);
float w = saturate(Wet) * lerp(0.55, 1.0, up);
c *= lerp(1.0, lerp(0.55, 0.8, painted), w);
OutRough = lerp(lerp(0.9, 0.66, painted * (1.0 - gone)), 0.36, w * 0.8);
return c;
"""
FRAME_HLSL = r"""
// window frames: the owner's colour, now and then one window repainted or left to go
float big = G1.r, speck = G2.b;
const float3 pal[8] = { float3(0.60,0.59,0.55), float3(0.54,0.48,0.35), float3(0.62,0.61,0.57), float3(0.045,0.024,0.013), float3(0.56,0.55,0.50), float3(0.028,0.055,0.038), float3(0.24,0.25,0.25), float3(0.022,0.022,0.024) };
float hw = HW / 100.0;
float cell = floor(Zl / 3.0) * 2.0 + step(hw * 0.5, U);
float own = frac(sin(cell * 12.9898 + R.x * 78.233) * 4758.5453);
float3 c = pal[(int)min(7.0, frac(Q.z + (own > 0.82 ? own * 3.0 : 0.0)) * 8.0)];
float worn = saturate(Q.w * 0.9 + (own < 0.18 ? 0.5 : 0.0));
float gone = smoothstep(0.0, 0.04, G2.a - (1.0 - 0.02 - 0.32 * worn * worn));
c = lerp(c, lerp(float3(0.27, 0.25, 0.22), float3(0.13, 0.095, 0.065), step(0.5, G1.a)), gone);
c *= 0.62 + 0.30 * big;
c *= 1.0 - 0.35 * G1.g * (0.4 + worn);
c = lerp(c, float3(0.10, 0.095, 0.08), saturate(Nz) * 0.6);
float w = saturate(Wet) * 0.6;
c *= lerp(1.0, 0.85, w);
OutRough = lerp(lerp(0.60, 0.88, gone) + 0.08 * (big - 0.5), 0.36, w);
return c;
"""
DOOR_HLSL = r"""
// doors, and the gutter along the eaves
float big = G1.r;
const float3 pal[12] = { float3(0.16,0.018,0.016), float3(0.012,0.035,0.022), float3(0.012,0.018,0.05), float3(0.013,0.013,0.014), float3(0.55,0.54,0.50), float3(0.09,0.012,0.03), float3(0.02,0.10,0.12),
                         float3(0.45,0.30,0.05), float3(0.10,0.045,0.02), float3(0.22,0.28,0.24), float3(0.05,0.13,0.24), float3(0.40,0.36,0.27) };
float3 c = pal[(int)min(11.0, Q.x * 12.0)];
if (Zl > Eaves - 0.25) c = Q.y < 0.55 ? float3(0.016,0.016,0.017) : (Q.y < 0.8 ? float3(0.09,0.095,0.10) : float3(0.48,0.48,0.46));
float gone = smoothstep(0.0, 0.04, G2.a - (1.0 - 0.02 - 0.18 * Q.w * Q.w));
c = lerp(c, Zl > Eaves - 0.25 ? float3(0.10, 0.042, 0.02) : float3(0.25, 0.23, 0.20), gone);
c *= 0.62 + 0.33 * big;
c *= 1.0 - 0.3 * G1.g;
float w = saturate(Wet) * 0.7;
c *= lerp(1.0, 0.85, w);
OutRough = lerp(lerp(0.60, 0.88, gone) + 0.10 * (big - 0.5), 0.34, w);
return c;
"""
PAINT_HLSL = r"""
// painted timber and metal of the dressings: vertex colour is the square root of the paint's own colour, alpha its wear
float3 base = VC.rgb * VC.rgb;
float wear = VC.a, big = G1.r, runs = saturate(G1.g * 0.7 + G2.g * 0.4);
float hi = max(base.r, max(base.g, base.b)), lo = min(base.r, min(base.g, base.b));
float metal = ((hi - lo) < 0.03 && hi < 0.42) ? 1.0 : 0.0;                               // the greys and blacks are iron and steel: they rust
float p = 0.006 + 0.17 * wear * wear;
float gone = smoothstep(0.0, 0.035, lerp(G1.a, G2.a, 0.4) * 0.92 + 0.08 * big - (1.0 - p * 1.25));
float3 under = metal > 0.5 ? float3(0.115, 0.045, 0.019) * (0.55 + 0.9 * G2.r) : lerp(float3(0.29, 0.27, 0.235), float3(0.15, 0.105, 0.068), step(0.5, G2.r));
float grey = dot(base, float3(0.33, 0.34, 0.33)) * 0.8 + 0.035;
float3 c = lerp(base, grey * float3(1.03, 1.0, 0.93), 0.16 + 0.26 * wear * big);          // dust and years of weather
c *= 0.62 + 0.30 * big;
c = lerp(c, under, gone);
c *= 1.0 - 0.38 * runs * (0.25 + 0.75 * wear);
float up = saturate(Nz), dn = saturate(-Nz), z = LP.z / 100.0 - 0.15;
c = lerp(c, float3(0.15, 0.142, 0.122), up * (0.20 + 0.45 * big));                         // dust and droppings on ledges
c *= lerp(1.0, 0.55, dn);
c = lerp(c, c * 0.52 + float3(0.012, 0.0115, 0.009), saturate(1.0 - z / 0.50 + (big - 0.5) * 0.9) * 0.65);
float w = saturate(Wet) * lerp(0.55, 1.0, up);
c *= lerp(1.0, 0.80, w);
// old paint is dull: it chalks, and dust sticks to it. Rain makes it shine again, but it runs off in streaks and leaves no mirror
OutRough = lerp(clamp(lerp(0.60, 0.90, max(gone, up * 0.8)) + (big - 0.5) * 0.16, 0.50, 0.95), 0.32, w * 0.8);
return c;
"""
SIGN_HLSL = BLACKOUT_HLSL + r"""
Glow = T.rgb * saturate(Lit) * (0.02 + 3.2 * saturate(Gloom)) * (1.0 - off);
float w = saturate(Wet) * 0.6;
OutRough = lerp(lerp(0.64, 0.50, saturate(Lit)), 0.32, w);
float grey = dot(T.rgb, float3(0.33, 0.34, 0.33));
return lerp(T.rgb, float3(grey, grey, grey * 0.94), 0.12) * lerp(0.84, 0.72, w);
"""
GLASS_HLSL = BLACKOUT_HLSL + r"""
float3 n = normalize(N);
float3 r = normalize(cross(n, float3(0.0, 0.0, 1.0)));
float3 d = -normalize(V);
float face = max(-dot(d, n), 0.10);
float2 dir = float2(dot(d, r), d.z) / face;
float2 p = float2(UV.x, 1.0 - UV.y);
float lit = saturate(VC.g), dirt = VC.b, i = floor(VC.r * 32.0 + 0.5);
float cm = 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);                     // the width of a pixel for each cm of distance
// where the look through the pane meets the goods, 30 cm behind it: their cell of the display atlas (4 x 4 cells of 4 x 2 m), one set beside the
// other and never mirrored, or the packets read backwards. The newsagent's covers (13) have a picture of their own, with twice the pixels
float2 g = p + dir * 0.30;
float2 at = float2(lerp(0.003, 0.997, frac(g.x / 4.0)), clamp(g.y / 2.0, 0.005, 0.995));
float fine = (Depth + 30.0) * cm * exp2(View.MaterialTextureMipBias);
float2 gx = float2(fine / face / 400.0, 0.0), gy2 = float2(0.0, fine / 200.0);
float4 Goods;
[branch] if (abs(i - 13.0) < 0.5)
    Goods = Texture2DSampleGrad(News, NewsSampler, float2(at.x, 1.0 - at.y), gx, gy2);
else
    Goods = Texture2DSampleGrad(Disp, DispSampler, float2(fmod(i, 4.0) + at.x, floor(i / 4.0) + 1.0 - at.y) / 4.0, gx / 4.0, gy2 / 4.0);
// the shop itself: a floor, a ceiling with its tubes, and 3.6 m in a back wall with the shop's own goods on it once more, out of focus
float Dp = 3.6, lo = -0.55, hi = 2.40;
float ty = dir.y < 0.0 ? (lo - p.y) / min(dir.y, -0.001) : (hi - p.y) / max(dir.y, 0.001);
float t = min(Dp, ty);
float2 h = p + dir * t;
float3 c;
float tube = 0.0, back = 0.0;
if (ty < Dp)
{
    if (dir.y < 0.0) c = float3(0.13, 0.10, 0.075) * (frac(h.x * 1.1) < 0.5 ? 1.0 : 0.82);
    else { c = float3(0.45, 0.45, 0.42); tube = smoothstep(0.10, 0.06, abs(frac(h.x / 1.8) - 0.5) * 1.8) * step(0.5, t); }
}
else
{
    float y = saturate((h.y - 0.10) / 2.05), px = (Depth + t * 100.0) * cm;                 // cm to a pixel at the wall; a texel is 0.2
    float4 sh = Texture2DSampleLevel(Disp, DispSampler, float2(fmod(i, 4.0) + lerp(0.012, 0.988, frac((h.x * 0.88 + 5.3) / 4.0)), floor(i / 4.0) + 1.0 - clamp(y, 0.012, 0.985)) / 4.0,
                                     max(log2(px / 0.2), 0.0) + 1.6);
    c = lerp(float3(0.115, 0.108, 0.098) * (0.85 + 0.3 * frac(h.x * 0.31)), sh.rgb * 0.62, sh.a * step(0.10, h.y) * step(h.y, 2.12));
    back = 1.0;
}
c *= lerp(0.24, 0.05, saturate(t / Dp));
float gy = p.y + dir.y * 0.30;
float a = Goods.a * step(0.0, gy) * step(gy, 1.98);
float3 light = float3(1.0, 0.93, 0.80);
// lit, the room behind is brighter than the side of the goods that looks at the street; what stands high in the window gets most of the light
Glow = (c * lerp(6.0, 17.0, back) + tube * 1.2) * (1.0 - a) + Goods.rgb * a * lerp(0.34, 0.80, saturate(gy / 1.7));
Glow *= light * lit * saturate(Gloom) * 2.6 * (1.0 - off);
c = lerp(c, Goods.rgb * 0.46, a) * (1.0 + 0.5 * lit);
// on the pane: dust along the foot and in the corners, whitewash or years of it when the shop has gone
float film = saturate(0.05 + 0.30 * exp(-max(p.y, 0.0) * 5.0) * (0.5 + big) + dirt * 0.9 * (0.35 + 0.65 * big));
film = saturate(film * (0.55 + 0.9 * runs));
c = dirt > 0.5 ? lerp(c, float3(0.40, 0.40, 0.375), saturate(film * 1.15)) : lerp(c, float3(0.27, 0.265, 0.245), film * 0.55);
Glow *= 1.0 - film * 0.7;
OutRough = 0.045 + film * 0.30;
return c;
"""


# ------------------------------------------------------------------ textures
def texture(name, kind):
    """kind: color, linear, normal. Imported again only when the picture changed."""
    src = os.path.join(SRC, name + ".png")
    path = TEXS + "/" + name
    if not os.path.exists(src):
        warn("no picture " + src)
        return eal.load_asset(path) if eal.does_asset_exist(path) else None
    st = os.stat(src)
    stamp = "%d:%d:%s" % (st.st_size, int(st.st_mtime), kind)
    if eal.does_asset_exist(path):
        tex_ = eal.load_asset(path)
        if eal.get_metadata_tag(tex_, "TD_SourceStamp") == stamp:
            return tex_
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", TEXS), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    tex_ = eal.load_asset(path)
    C, G = unreal.TextureCompressionSettings, unreal.TextureGroup
    tex_.set_editor_property("srgb", kind == "color")
    tex_.set_editor_property("compression_settings", C.TC_NORMALMAP if kind == "normal" else C.TC_BC7)
    tex_.set_editor_property("lod_group", G.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "normal" else G.TEXTUREGROUP_WORLD)
    if kind == "normal":
        tex_.set_editor_property("flip_green_channel", False)
    eal.set_metadata_tag(tex_, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    log("texture %s" % name)
    return tex_


# ------------------------------------------------------------------ material helpers
def new_material(name):
    path = MATS + "/" + name
    if not eal.does_asset_exist(path):
        return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    m = eal.load_asset(path)
    for _ in range(8):                        # delete_all_material_expressions leaves some behind
        left = list(mel.get_material_expressions(m))
        if not left:
            break
        for e in left:
            mel.delete_material_expression(m, e)
    return m


def enum(cls, *names):
    for n in names:
        if hasattr(cls, n):
            return getattr(cls, n)
    raise RuntimeError("%s has none of %s: %s" % (cls, names, [d for d in dir(cls) if d.isupper()]))


def transform(m, src, frm, to, x, y):
    e = ex(m, unreal.MaterialExpressionTransformPosition, x, y)
    S = unreal.MaterialPositionTransformSource
    names = {"instance": ("TRANSFORMPOSSOURCE_INSTANCE", "TRANSFORMPOSSOURCE_PARTICLE"), "world": ("TRANSFORMPOSSOURCE_WORLD",), "set": ("TRANSFORMPOSSOURCE_LOCAL",)}
    e.set_editor_property("transform_source_type", enum(S, *names[frm]))
    e.set_editor_property("transform_type", enum(S, *names[to]))
    link(src, e, "")
    return e


def scalar(m, name, v, x, y):
    return ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(v))


def mpc(m, name, x, y):
    return ex(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=eal.load_asset(WEATHER), parameter_name=name)


def tex(m, t, uv, kind, x, y):
    S = unreal.MaterialSamplerType
    e = ex(m, unreal.MaterialExpressionTextureSample, x, y, texture=t,
           sampler_type={"color": S.SAMPLERTYPE_COLOR, "linear": S.SAMPLERTYPE_LINEAR_COLOR, "normal": S.SAMPLERTYPE_NORMAL}[kind])
    if uv is not None:
        link(uv, e, "UVs")
    return e


def wire(node, **srcs):
    for pin, s in srcs.items():
        if isinstance(s, tuple):
            link(s[0], node, pin, s[1])
        else:
            link(s, node, pin)


def outputs(c, **kinds):
    """Extra outputs of a custom node, each with its type."""
    outs = []
    for n, k in kinds.items():
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", k)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    return c


def finish(m, base, rough, normal=None, emissive=None, spec=None, mask=None):
    mel.connect_material_property(base[0], base[1], MP.MP_BASE_COLOR)
    mel.connect_material_property(rough[0], rough[1], MP.MP_ROUGHNESS)
    if normal is not None:
        mel.connect_material_property(normal[0], normal[1], MP.MP_NORMAL)
    if emissive is not None:
        mel.connect_material_property(emissive[0], emissive[1], MP.MP_EMISSIVE_COLOR)
    if spec is not None:
        mel.connect_material_property(spec[0], spec[1], MP.MP_SPECULAR)
    if mask is not None:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mel.connect_material_property(mask[0], mask[1], MP.MP_OPACITY_MASK)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    mel.recompile_material(m)
    save(m)
    return m


def house(m):
    """The nodes that know the house: node A with U Zl Par Front, node B with R and Q."""
    lp = transform(m, ex(m, unreal.MaterialExpressionWorldPosition, -2600, 0), "world", "instance", -2400, 0)
    a = custom(m, HOUSE_A_HLSL, "TD house", ("LP", "HW", "Off", "HalfW", "Par0"), (), -2100, 0, F3)
    outputs(a, U=F1, Zl=F1, Par=F1, Front=F1)
    wire(a, LP=lp, HW=scalar(m, "HouseWidth", 500, -2400, 150), Off=scalar(m, "HouseOffset", 0, -2400, 220), HalfW=scalar(m, "HalfWidth", 1000, -2400, 290),
         Par0=scalar(m, "Par0", 2, -2400, 360))
    b = custom(m, HOUSE_B_HLSL, "TD house numbers", ("HC",), (), -1650, 0, F4)
    outputs(b, Q=F4)
    link(transform(m, a, "instance", "set", -1850, 0), b, "HC")
    return a, b


def grime(m, g, uv, y):
    """The dirt picture twice: once in 3.3 m (blotches, flakes) and once in 1.1 m."""
    out = []
    for i, k in enumerate((3.3, 1.1)):
        s = ex(m, unreal.MaterialExpressionMultiply, -1150, y + 220 * i, const_b=1.0 / k)
        link(uv, s, "A")
        out.append(tex(m, g, s, "linear", -950, y + 220 * i))
    return out


def rgba(t):
    return (t, "RGBA")


def nz(m, x, y):
    e = ex(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=False, g=False, b=True, a=False)
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, x, y), e, "")
    return e


def vcol(m, x, y):
    """The vertex colour node, and the same with its alpha as one float4."""
    v = ex(m, unreal.MaterialExpressionVertexColor, x, y)
    a = ex(m, unreal.MaterialExpressionAppendVector, x + 200, y)
    link(v, a, "A", "")
    link(v, a, "B", "A")
    return v, a


def place_uv(m, code, desc, x, y, **srcs):
    c = custom(m, code, desc, list(srcs), (), x, y, F2)
    wire(c, **srcs)
    return c


# ------------------------------------------------------------------ the materials
def mat_wall(T):
    m = new_material("M_Front_Wall")
    a, b = house(m)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1900, 500)
    # the courses do not run through from house to house: each starts somewhere else
    uv = place_uv(m, "return float2(UV.x / 2.7 + Q.x * 7.0, UV.y / 2.7 + Q.y * 0.37);", "TD brick place", -1400, 500, UV=tc, Q=(b, "Q"))
    guv = place_uv(m, "return UV + Q.zw * 5.0;", "TD dirt place", -1400, 700, UV=tc, Q=(b, "Q"))
    bm, bn = tex(m, T["brick"], uv, "linear", -950, 300), tex(m, T["brick_n"], uv, "normal", -950, 1150)
    g1, g2 = grime(m, T["grime"], guv, 600)
    vc, va = vcol(m, -1400, 950)
    c = custom(m, WALL_HLSL, "TD front wall", ("R", "Q", "U", "Zl", "Par", "Front", "BM", "G1", "G2", "VC", "HW", "Kind", "First", "SH", "Storeys", "WA", "WB", "Sill", "Eaves", "GW", "Wet"), (), -400, 0, F3)
    outputs(c, OutRough=F1, OutN=F1)
    wire(c, R=b, Q=(b, "Q"), U=(a, "U"), Zl=(a, "Zl"), Par=(a, "Par"), Front=(a, "Front"), BM=rgba(bm), G1=rgba(g1), G2=rgba(g2), VC=va)
    for i, (pin, name, v) in enumerate((("HW", "HouseWidth", 500), ("Kind", "Kind", 0), ("First", "FirstFloor", 3), ("SH", "Storey", 3), ("Storeys", "Storeys", 1), ("WA", "WinA", 0.7),
                                        ("WB", "WinB", 1.85), ("Sill", "Sill", 0.8), ("Eaves", "Eaves", 6), ("GW", "GroundWin", 1))):
        link(scalar(m, name, v, -800, -900 + 70 * i), c, pin)
    link(mpc(m, "Wetness", -800, -150), c, "Wet")
    n = ex(m, unreal.MaterialExpressionLinearInterpolate, -100, 900)
    wire(n, A=c3(m, (0.0, 0.0, 1.0), -300, 900), B=(bn, "RGB"), Alpha=(c, "OutN"))
    return finish(m, (c, ""), (c, "OutRough"), (n, ""), spec=(c1(m, 0.35, -100, 400), ""))


def mat_house_part(name, code, T, stone=False):
    """Stone, frames and doors: the house's numbers, the dirt picture, and one custom node."""
    m = new_material(name)
    a, b = house(m)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1900, 500)
    g1, g2 = grime(m, T["grime"], tc, 600)
    c = custom(m, code, "TD " + name, ["R", "Q", "U", "Zl", "G1", "G2", "HW", "Eaves", "Nz", "Wet"] + (["CT"] if stone else []), (), -400, 0, F3)
    outputs(c, OutRough=F1)
    wire(c, R=b, Q=(b, "Q"), U=(a, "U"), Zl=(a, "Zl"), G1=rgba(g1), G2=rgba(g2), HW=scalar(m, "HouseWidth", 500, -800, -300), Eaves=scalar(m, "Eaves", 6, -800, -230),
         Nz=nz(m, -900, -500), Wet=mpc(m, "Wetness", -800, -150))
    nrm = None
    if stone:
        s = ex(m, unreal.MaterialExpressionMultiply, -1150, 1100, const_b=0.25)
        link(tc, s, "A")
        link(tex(m, eal.load_asset("/Game/TheDrop/Textures/HC/T_HC_Concrete_BC"), s, "color", -950, 1100), c, "CT", "RGB")
        nrm = (tex(m, eal.load_asset("/Game/TheDrop/Textures/HC/T_HC_Concrete_N"), s, "normal", -950, 1350), "RGB")
    return finish(m, (c, ""), (c, "OutRough"), nrm)


def mat_paint(T):
    m = new_material("M_Front_Paint")
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1900, 500)
    # every building gets its own patch of dirt: moved by where it stands in the city
    origin = transform(m, c3(m, (0.0, 0.0, 0.0), -2100, 620), "instance", "set", -1900, 620)
    uv = place_uv(m, "return UV * 1.7 + P.xy * 0.00137;", "TD paint place", -1500, 500, UV=tc, P=origin)
    g1, g2 = grime(m, T["grime"], uv, 600)
    vc, va = vcol(m, -1400, 950)
    c = custom(m, PAINT_HLSL, "TD paint", ("VC", "G1", "G2", "Nz", "LP", "Wet"), (), -400, 0, F3)
    outputs(c, OutRough=F1)
    wire(c, VC=va, G1=rgba(g1), G2=rgba(g2), Nz=nz(m, -900, -500), LP=transform(m, ex(m, unreal.MaterialExpressionWorldPosition, -1100, -400), "world", "instance", -900, -400), Wet=mpc(m, "Wetness", -800, -150))
    return finish(m, (c, ""), (c, "OutRough"))


def power(m, c, x, y):
    """The pins that BLACKOUT_HLSL and the evening lights need."""
    wire(c, WPos=ex(m, unreal.MaterialExpressionWorldPosition, x, y), Blackout=mpc(m, "Blackout", x, y + 260), Gloom=mpc(m, "Gloom", x, y + 330), HoleC=city.hole_node(m, x, y + 70))


def mat_signs(T):
    m = new_material("M_Front_Signs")
    c = custom(m, SIGN_HLSL, "TD sign", ("T", "Lit", "Wet", "WPos", "HoleC", "Blackout", "Gloom"), (), -400, 0, F3)
    outputs(c, Glow=F3, OutRough=F1)
    wire(c, T=rgba(tex(m, T["signs"], None, "color", -900, 0)), Lit=(ex(m, unreal.MaterialExpressionVertexColor, -900, 300), "R"), Wet=mpc(m, "Wetness", -800, 450))
    power(m, c, -900, 550)
    return finish(m, (c, ""), (c, "OutRough"), emissive=(c, "Glow"))


def mat_prints(T):
    m = new_material("M_Front_Prints")
    t = tex(m, T["prints"], None, "color", -900, 0)
    mask = (t, "A")
    fn = eal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA")
    if fn is not None:
        dith = ex(m, unreal.MaterialExpressionMaterialFunctionCall, -500, 200)
        dith.set_material_function(fn)
        if mel.connect_material_expressions(t, "A", dith, "Alpha Threshold"):
            mask = (dith, "")
        else:
            warn("the dither function has no pin Alpha Threshold: plain mask")
    return finish(m, (t, "RGB"), (c1(m, 0.72, -500, 400), ""), mask=mask)


def mat_estate(T):
    """T_Front_Estate's plates, papers and salts, cut out; soft edges by dithering, like the prints. Its dirt has mat_glaze()."""
    m = new_material("M_Front_Estate")
    t = tex(m, T["estate"], None, "color", -900, 0)
    mask = (t, "A")
    fn = eal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA")
    if fn is not None:
        dith = ex(m, unreal.MaterialExpressionMaterialFunctionCall, -500, 300)
        dith.set_material_function(fn)
        if mel.connect_material_expressions(t, "A", dith, "Alpha Threshold"):
            mask = (dith, "")
    c = custom(m, "OutRough = lerp(0.84, 0.58, Wet); return T * lerp(1.0, 0.62, Wet);", "TD estate dirt", ("T", "Wet"), (), -500, 0, F3)
    outputs(c, OutRough=F1)
    wire(c, T=(t, "RGB"), Wet=mpc(m, "Wetness", -900, 300))
    return finish(m, (c, ""), (c, "OutRough"), spec=(c1(m, 0.25, -300, 240), ""), mask=mask)


def mat_glaze(T):
    """The same sheet's dirt as a glaze: it multiplies the wall behind it, so it is lit and shaded like the wall, and has no grain."""
    m = new_material("M_Front_Dirt")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    try:
        m.set_editor_property("translucency_pass", unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    except Exception as e:  # noqa
        warn("glaze: %s" % e)
    t = tex(m, T["estate"], None, "color", -900, 0)
    c = custom(m, "return lerp(float3(1.0, 1.0, 1.0), max(saturate(T / 0.16), 0.05), 1.0 - pow(1.0 - saturate(A), 1.7));", "TD glaze", ("T", "A"), (), -500, 0, F3)
    wire(c, T=(t, "RGB"), A=(t, "A"))
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.recompile_material(m)
    save(m)
    return m


def mat_gable(T):
    """A gable end's old signs, papered rooms and weather, one glaze for the whole wall (T_Front_Gables: white leaves it as it is)."""
    m = new_material("M_Front_Gable")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    try:
        m.set_editor_property("translucency_pass", unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    except Exception as e:  # noqa
        warn("gable: %s" % e)
    mel.connect_material_property(tex(m, T["gables"], None, "color", -500, 0), "RGB", MP.MP_EMISSIVE_COLOR)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.recompile_material(m)
    save(m)
    return m


PANE_HLSL = r"""
// a sheet of clear plastic or toughened glass and the dirt on it (the cells pane0, pane1 of T_Front_Estate)
float a = saturate(A);
OutRough = lerp(0.05, 0.62, saturate(a * 2.5));
Cover = max(0.09, a * 0.85);
return lerp(float3(0.02, 0.025, 0.025), T, saturate(a * 3.0));
"""


def mat_pane(T):
    m = new_material("M_Front_Pane")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property("two_sided", True)
    t = tex(m, T["estate"], None, "color", -900, 0)
    c = custom(m, PANE_HLSL, "TD pane", ("T", "A"), (), -500, 0, F3)
    outputs(c, OutRough=F1, Cover=F1)
    wire(c, T=(t, "RGB"), A=(t, "A"))
    for prop, out in ((MP.MP_BASE_COLOR, ""), (MP.MP_ROUGHNESS, "OutRough"), (MP.MP_OPACITY, "Cover")):
        if not mel.connect_material_property(c, out, prop):
            warn("pane: %s is not connected" % out)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.recompile_material(m)
    save(m)
    return m


def mat_glass(T):
    m = new_material("M_Front_Glass")
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1900, 0)
    v, n = ex(m, unreal.MaterialExpressionCameraVectorWS, -1900, 100), ex(m, unreal.MaterialExpressionVertexNormalWS, -1900, 200)
    vc, va = vcol(m, -1900, 300)
    g1, g2 = grime(m, T["grime"], tc, 700)
    c = custom(m, GLASS_HLSL, "TD shop window", ("UV", "V", "N", "VC", "News", "big", "runs", "Depth", "WPos", "HoleC", "Blackout", "Gloom", "Disp"), (), -400, 0, F3)
    outputs(c, Glow=F3, OutRough=F1)
    S = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    wire(c, UV=tc, V=v, N=n, VC=va, big=(g1, "R"), runs=(g1, "G"), Depth=ex(m, unreal.MaterialExpressionPixelDepth, -900, 500),
         News=ex(m, unreal.MaterialExpressionTextureObject, -1150, 260, texture=T["news"], sampler_type=S), Disp=ex(m, unreal.MaterialExpressionTextureObject, -1150, 520, texture=T["displays"], sampler_type=S))
    power(m, c, -900, 1200)
    return finish(m, (c, ""), (c, "OutRough"), emissive=(c, "Glow"), spec=(c1(m, 0.5, -200, 300), ""))


def mat_covers(T):
    """The newsagent's papers: ink on paper, a little faded, damp at the edges when it rains."""
    m = new_material("M_Front_Covers")
    t = tex(m, T["covers"], ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 0), "color", -700, 0)
    c = custom(m, "float g = dot(T, float3(0.33, 0.34, 0.33)); return lerp(T, g.xxx * float3(1.0, 0.98, 0.92), 0.12) * lerp(0.86, 0.66, Wet);", "TD papers", ("T", "Wet"), (), -350, 0, F3)
    wire(c, T=(t, "RGB"), Wet=mpc(m, "Wetness", -700, 300))
    return finish(m, (c, ""), (c1(m, 0.62, -350, 200), ""), spec=(c1(m, 0.3, -350, 280), ""))


KIOSK_HLSL = r"""
// The panes of the telephone kiosk: eight lights high, a narrow one each side of a broad one. Clear, with dirt in every corner, a
// greasy bloom at shoulder height, old paste where cards have been, names scratched in; and two or three panes are gone.
float2 p = UV;
float row = floor((p.y - 0.46) / 0.185), fy = frac((p.y - 0.46) / 0.185) * 0.185;
float col = p.x < 0.20 ? 0.0 : (p.x < 0.70 ? 1.0 : 2.0);
float x0 = p.x < 0.20 ? 0.09 : (p.x < 0.70 ? 0.20 : 0.70), x1 = p.x < 0.20 ? 0.20 : (p.x < 0.70 ? 0.70 : 0.81);
float2 e = float2(min(p.x - x0, x1 - p.x), min(fy, 0.185 - fy));
float id = frac(sin(dot(float3(row, col, VC.r * 8.0), float3(12.9898, 78.233, 37.719))) * 43758.5453);
float gone = step(id, 0.09);
float corner = exp(-max(e.x, 0.0) * 55.0) + exp(-max(e.y, 0.0) * 55.0) + 1.3 * exp(-length(e) * 40.0) + 0.9 * exp(-max(fy, 0.0) * 32.0);
float dirt = saturate(0.035 + 0.20 * corner * (0.4 + big) + 0.10 * runs * runs + 0.10 * smoothstep(0.62, 0.72, big) * step(0.8, p.y));
float paste = step(0.72, id) * smoothstep(0.004, 0.0, max(abs(p.x - 0.5 * (x0 + x1)) - 0.035, abs(fy - 0.09) - 0.05)) * smoothstep(0.42, 0.60, speck + 0.3 * big);
dirt = saturate(dirt + 0.55 * paste) * (1.0 - gone);
OutRough = saturate(0.06 + 0.9 * dirt);
OutSpec = 0.5 * (1.0 - gone);
Cover = max(dirt, 0.03 * (1.0 - gone));
return lerp(float3(0.20, 0.20, 0.18), float3(0.50, 0.49, 0.45), paste) * lerp(0.8, 1.1, big);
"""


def mat_kiosk(T):
    m = new_material("M_Front_Kiosk")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property("two_sided", True)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1500, 0)
    vc, _ = vcol(m, -1500, 300)
    g = tex(m, T["grime"], tc, "linear", -1100, 300)
    c = custom(m, KIOSK_HLSL, "TD kiosk panes", ("UV", "VC", "big", "runs", "speck"), (), -500, 0, F3)
    outputs(c, OutRough=F1, OutSpec=F1, Cover=F1)
    wire(c, UV=tc, VC=(vc, ""), big=(g, "R"), runs=(g, "G"), speck=(g, "B"))
    for prop, out in ((MP.MP_BASE_COLOR, ""), (MP.MP_ROUGHNESS, "OutRough"), (MP.MP_SPECULAR, "OutSpec"), (MP.MP_OPACITY, "Cover")):
        if not mel.connect_material_property(c, out, prop):
            warn("kiosk: %s is not connected" % out)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.recompile_material(m)
    save(m)
    return m


def instance(name, parent, params):
    path = MATS + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in params.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    mel.update_material_instance(mi)
    save(mi)
    return mi


def make_materials():
    T = {"brick": texture("T_Front_Brick_M", "linear"), "brick_n": texture("T_Front_Brick_N", "normal"), "grime": texture("T_Front_Grime", "linear"),
         "signs": texture("T_Front_Signs", "color"), "prints": texture("T_Front_Prints", "color"), "displays": texture("T_Front_Displays", "color"),
         "news": texture("T_Front_DisplayNews", "color"), "covers": texture("T_Front_Covers", "color"), "estate": texture("T_Front_Estate", "color"),
         "gables": texture("T_Front_Gables", "color")}
    pick = [p for p in os.environ.get("TD_FRONTS_MATS", "").split(",") if p]          # e.g. M_Front_Wall: only that one
    makers = {"M_Front_Wall": lambda: mat_wall(T), "M_Front_Stone": lambda: mat_house_part("M_Front_Stone", STONE_HLSL, T, True), "M_Front_Frame": lambda: mat_house_part("M_Front_Frame", FRAME_HLSL, T),
              "M_Front_Door": lambda: mat_house_part("M_Front_Door", DOOR_HLSL, T), "M_Front_Paint": lambda: mat_paint(T), "M_Front_Signs": lambda: mat_signs(T),
              "M_Front_Prints": lambda: mat_prints(T), "M_Front_Glass": lambda: mat_glass(T), "M_Front_Covers": lambda: mat_covers(T), "M_Front_Kiosk": lambda: mat_kiosk(T),
              "M_Front_Estate": lambda: mat_estate(T), "M_Front_Dirt": lambda: mat_glaze(T), "M_Front_Pane": lambda: mat_pane(T),
              "M_Front_Gable": lambda: mat_gable(T)}
    for name, make in makers.items():
        if not pick or name in pick:
            make()
    if not pick or "M_City_Window" in pick:
        city.mat_window()                     # curtains, one steady room per pane, the power cut
        w = eal.load_asset(city.MAT_DIR + "/M_City_Window")
        for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
            mel.set_material_usage(w, u)
        log("window saved: %s" % save(w))
    parents = {k: eal.load_asset(MATS + "/M_Front_" + k) for k in ("Wall", "Stone", "Frame", "Door")}
    for mesh, p in FRONTS.items():
        short = mesh.replace("SM_City_", "")
        instance("MI_Front_Wall_" + short, parents["Wall"], p)
        if p["Kind"]:
            instance("MI_Front_Stack_" + short, parents["Wall"], dict(p, Kind=0))     # their chimneys are brick all the same
        q = {k: p[k] for k in ("HouseWidth", "HouseOffset", "HalfWidth", "Par0", "Eaves")}
        for kind in ("Stone", "Frame", "Door"):
            instance("MI_Front_%s_%s" % (kind, short), parents[kind], q)
    log("materials made: %s" % (pick or sorted(makers)))


# ------------------------------------------------------------------ meshes
def slot_material(slot, base):
    """The material for a slot of a building or a dressing. base: the city mesh whose rows of houses it belongs to."""
    if slot in ("M_Front_Paint", "M_Front_Signs", "M_Front_Prints", "M_Front_Glass", "M_Front_Covers", "M_Front_Kiosk", "M_Front_Estate", "M_Front_Dirt", "M_Front_Pane", "M_Front_Gable"):
        return eal.load_asset(MATS + "/" + slot)
    if slot.startswith("M_City_"):
        return eal.load_asset(city.MAT_DIR + "/" + slot)
    if base not in FRONTS:                    # the kiosk and the pillar box belong to no house
        return eal.load_asset("/Game/TheDrop/Materials/HC/M_HC_Concrete") if slot == "M_Front_Stone" else None
    short = base.replace("SM_City_", "")
    stucco = FRONTS[base]["Kind"]
    table = {"M_HC_Brick": "MI_Front_%s_%s" % ("Stack" if stucco else "Wall", short), "M_HC_Plaster": "MI_Front_Wall_" + short, "M_Front_Wall": "MI_Front_Wall_" + short,
             "M_HC_Concrete": "MI_Front_Stone_" + short, "M_Front_Stone": "MI_Front_Stone_" + short, "M_HC_FramePaint": "MI_Front_Frame_" + short, "M_HC_SteelPaint": "MI_Front_Door_" + short}
    return eal.load_asset(MATS + "/" + table[slot]) if slot in table else None


def save(asset):
    """Saves an asset, trying again for a while if another editor has its file open just now."""
    for i in range(3):
        if eal.save_loaded_asset(asset, False):
            return True
        time.sleep(2.0)
    warn("could not save " + asset.get_name())
    return False


def set_slots(mesh, base, only=None):
    """Puts the materials on; returns True if any slot changed."""
    sms = list(mesh.get_editor_property("static_materials"))
    missing, changed = [], False
    for sm in sms:
        slot, new = str(sm.get_editor_property("material_slot_name")), str(sm.get_editor_property("imported_material_slot_name"))
        if new not in ("None", "", slot):                        # a mesh imported over itself keeps its old slots' names; the file's are kept beside
            sm.set_editor_property("material_slot_name", new)
            slot, changed = new, True
        if only and slot not in only:
            continue
        mat = slot_material(slot, base)
        if mat is None:
            missing.append(slot)
            continue
        now = sm.get_editor_property("material_interface")
        if now is None or now.get_path_name() != mat.get_path_name():
            sm.set_editor_property("material_interface", mat)
            changed = True
    if changed:
        mesh.set_editor_property("static_materials", sms)
    if missing:
        warn("%s: no material for %s" % (mesh.get_name(), missing))
    return changed


def import_mesh(name, base):
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(city.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(city.world(), "%s 0" % city.CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_animations", False), ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                 ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True), ("build_nanite", True), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("option %s: %s" % (k, e))
    task = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, name + ".fbx")), ("destination_path", MESHES), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(city.world(), "%s %s" % (city.CVAR, prev))
    mesh = eal.load_asset(MESHES + "/" + name) if eal.does_asset_exist(MESHES + "/" + name) else None
    if mesh is None:
        warn("could not import " + name)
        return None
    set_slots(mesh, base)
    ns = mesh.get_editor_property("nanite_settings")
    want = base not in ("world", "street") and not name.endswith("_Dirt")    # the house numbers are one thin mesh a kilometre wide: Nanite would round their places; it cannot draw what is see-through
    if ns.get_editor_property("enabled") != want:
        ns.set_editor_property("enabled", want)
        mesh.set_editor_property("nanite_settings", ns)
    return mesh


def make_meshes(kit):
    n = 0
    for name, k in sorted(kit.items()):
        path = MESHES + "/" + name
        stamp = k["hash"]                     # of the shape itself: an FBX has the time of day in it
        if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
            if set_slots(eal.load_asset(path), k["base"]):
                save(eal.load_asset(path))
            continue
        mesh = import_mesh(name, k["base"])
        if mesh is not None:
            eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp)
            save(mesh)
            n += 1
    log("%d dressings imported of %d" % (n, len(kit)))


def dress_buildings():
    """The city's own seven meshes get the front materials on their walls, frames, doors, sills and windows."""
    n = 0
    for base in FRONTS:
        mesh = eal.load_asset(CITY_MESHES + "/" + base)
        if set_slots(mesh, base, ("M_HC_Brick", "M_HC_Plaster", "M_HC_Concrete", "M_HC_FramePaint", "M_HC_SteelPaint", "M_City_Window")):
            save(mesh)
            n += 1
    log("%d of the city's meshes changed" % n)


# ------------------------------------------------------------------ placement
def choose(layout, kit):
    """{dressing mesh: [(x, y, z, yaw)]}: the hero rows at their own places, variants everywhere else, never two alike in a row."""
    variants, hero = {}, {}
    out, last = {}, {}
    for name, k in sorted(kit.items()):
        if name.endswith("_Dirt"):            # goes wherever its block goes (below)
            continue
        if k["base"] == "world":
            out[name] = [(0.0, 0.0, 0.0, 0.0)]
        elif k["base"] == "street":           # stands on the pavement, 15 cm up
            out[name] = [(k["at"][0], k["at"][1], 15.0, k["at"][2])]
        elif k["base"] == "court":            # Halloran Court's halves, which are not in the city's layout
            out[name] = [(k["at"][0], k["at"][1], 0.0, k["at"][2])]
        elif k["at"]:
            hero[(k["base"], round(k["at"][0]), round(k["at"][1]))] = name
        else:
            variants.setdefault(k["base"], []).append(name)
    for key, b in sorted(layout["batches"].items()):
        base = b["mesh"]
        if key.endswith("|far") or (base not in FRONTS and base not in variants and not any(h[0] == base for h in hero)):
            continue
        # walk each street side in order, so neighbours are really neighbours
        items = sorted(b["items"], key=lambda q: (round(q[3]) % 360, round(q[1] if round(q[3]) % 180 == 0 else q[0]), q[0] if round(q[3]) % 180 == 0 else q[1]))
        for (x, y, z, yaw, sz) in items:
            name = hero.get((base, round(x), round(y)))
            if name is None:
                vs = variants.get(base)
                if not vs:
                    continue
                i = int(house_numbers(x, y)[5] * 997) % len(vs)
                side = (base, round(yaw) % 360, round(y if round(yaw) % 180 == 0 else x))
                if len(vs) > 1 and last.get(side) == i:
                    i = (i + 1) % len(vs)
                last[side] = i
                name = vs[i]
            out.setdefault(name, []).append((x, y, z, yaw))
    out.update({name + "_Dirt": items for name, items in out.items() if name + "_Dirt" in kit})
    return out


def place(kit):
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as f:
        layout = json.load(f)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in ("TD_Fronts", "BusShelter_N", "BusShelter_S", "BusFlag_N", "BusFlag_S"):      # the stops are td_front_stop.py's now
            eas.destroy_actor(a)
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label("TD_Fronts")
    act.set_folder_path("City")
    batches, total, tris = [], 0, 0
    for name, items in sorted(choose(layout, kit).items()):
        mesh = eal.load_asset(MESHES + "/" + name)
        if mesh is None:
            warn("no mesh " + name)
            continue
        shop = kit[name]["base"].startswith(("SM_City_Shop", "street"))
        world = kit[name]["base"] == "world"
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", mesh), ("collision", shop), ("cull_distance", 0.0 if world else 45000.0 if shop else 22000.0), ("cast_shadow", not world and not name.endswith("_Dirt")), ("lumen_scene", False)):
            tb.set_editor_property(k, v)
        tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), scale=unreal.Vector(1.0, 1.0, 1.0))
                                              for (x, y, z, yaw) in items])
        batches.append(tb)
        total += len(items)
        tris += len(items) * kit[name]["tris"]
    act.set_editor_property("batches", batches)
    act.rebuild()
    ok = les.save_current_level()
    log("TD_Fronts: %d dressings in %d batches, %.1f M triangles before Nanite; saved %s" % (total, len(batches), tris / 1e6, ok))


def main():
    with open(os.path.join(SRC, "TD_Fronts_Kit.json")) as f:
        kit = json.load(f)
    only = [s for s in os.environ.get("TD_FRONTS_ONLY", "materials,meshes,buildings,place").split(",") if s]
    if "materials" in only:
        make_materials()
    if "meshes" in only:
        make_meshes(kit)
    if "buildings" in only:
        dress_buildings()
    if "place" in only:
        place(kit)
    log("done: " + ", ".join(only))


if not os.environ.get("TD_FRONTS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
