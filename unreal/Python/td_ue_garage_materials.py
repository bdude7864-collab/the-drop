"""THE DROP - the surfaces of the car park in Keel Street. Import it, don't run it: td_ue_garage.py calls make().

Four photographed concretes that lie in source/polyhaven (cast between boards, a painted floor, a floor worn down to its stones, a break), and over them the sheets that
blender/garage/td_garage_maps.py paints: where tyres went, what dripped, what was written. The photographs give the grain, the sheets say where; a sheet's soft edge is
cut by the grain, so that nothing looks sprayed. Wetness, Puddles and Rain of MPC_TD_Weather work it, and the deck is never quite dry.

Tube: Glow, 0 to 1, one instance a strip light. Everything else needs no hand.
"""
import hashlib
import os

import unreal

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
P, S, C = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
RIPPLE = "/Game/TheDrop/Weather/T_TD_RainRipple"
G = None

# texture: (file from the project's folder, kind, largest size)
PH = "source/polyhaven/"
TILES = {"Cast_BC": (PH + "concrete_wall_007/concrete_wall_007_diff_4k.jpg", "BC", 4096), "Cast_N": (PH + "concrete_wall_007/concrete_wall_007_nor_dx_4k.jpg", "N", 4096),
         "Coat_BC": (PH + "concrete_floor_worn_001/concrete_floor_worn_001_diff_4k.jpg", "BC", 2048), "Coat_N": (PH + "concrete_floor_worn_001/concrete_floor_worn_001_nor_dx_4k.jpg", "N", 2048),
         "Stone_BC": (PH + "gravel_embedded_concrete_02/gravel_embedded_concrete_02_diff_2k.jpg", "BC", 2048), "Stone_N": (PH + "gravel_embedded_concrete_02/gravel_embedded_concrete_02_nor_dx_2k.jpg", "N", 2048),
         "Break_BC": (PH + "rough_concrete/rough_concrete_diff_2k.jpg", "BC", 2048), "Break_N": (PH + "rough_concrete/rough_concrete_nor_dx_2k.jpg", "N", 2048)}
SHEETS = ("Floor_A", "Floor_B", "Ceiling", "Columns", "Ramp", "Grime")

NOISE = r"""
struct TDG
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float Grain(float2 m, float pix) { return N(m * 11.0) * 0.30 + lerp(N(m * 37.0), 0.5, saturate(pix * 30.0 - 0.3)) * 0.40 + lerp(N(m * 113.0), 0.5, saturate(pix * 90.0 - 0.3)) * 0.30; }
    float3 Nrm(float4 t, float k) { float2 a = (t.xy * 2.0 - 1.0) * k; return float3(a, sqrt(saturate(1.0 - dot(a, a)))); }
    float3 Grey(float3 c, float k) { return lerp(c, dot(c, float3(0.33, 0.45, 0.22)).xxx, k); }
};
TDG T;
float Pix = max(length(P3 - Cam), 1.0) * 0.01 * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);      // metres to a pixel
"""

WET = r"""
// ------------------------------------------------ rain and what stands on the deck. Open: how much rain gets here; Lv: the sheet's height of water, 0.5 the line of a full puddle
{
    float level = lerp(0.60, 0.47, saturate(max(Pud, 0.30)));
    float deep = Lv - level - (grain - 0.5) * 0.030 - (Hgt - 0.5) * 0.045 + (T.N(UV * 2.1 + 5.0) - 0.5) * 0.16 + (T.N(UV * 6.3) - 0.5) * 0.07;
    float pool = smoothstep(0.0, 0.030, deep), damp = smoothstep(level - 0.24, level - 0.01, Lv - (grain - 0.5) * 0.10);
    float film = saturate(Open * saturate(Wet) * 1.15 - (grain - 0.5) * 0.35 * (1.0 - Open));
    // wet concrete is no mirror: the water lies in patches, thin over the rough, so that a lamp breaks up in it
    float lies = T.N(UV * 1.3 + 9.0) * 0.6 + T.N(UV * 4.7 + 2.0) * 0.4 + (grain - 0.5) * 0.40;
    film *= lerp(0.62, 1.0, smoothstep(0.34, 0.60, lies));
    c *= lerp(1.0, 0.55, max(damp * 0.85, film));
    r = lerp(r, 0.50, damp * 0.6);
    r = lerp(r, lerp(0.52, 0.30, smoothstep(0.40, 0.72, lies)) - 0.06 * saturate(Hgt), film * 0.85);
    float2 rings = 0.0;
    float hits = saturate(Open * 1.4 * saturate(Rain)) + 0.55 * Drip;
    float dist = max(length(P3 - Cam), 1.0);
    [branch] if (hits > 0.01 && dist < 2200.0)
    {
#define TD_RING(tile, off, rate) { \
        float4 q = Texture2DSampleLevel(Rip, RipSampler, UV / (tile) + (off), max(0.0, log2(dist * 0.0113 / (tile)))); \
        float life = frac(q.a + Time * (rate)); \
        float on = step(frac(q.a * 7.31), hits * 0.8 + 0.05); \
        rings += (q.gb * 2.0 - 1.0) * (on * q.r * saturate(1.12 - life) * sin(clamp((life - 1.0 + q.r) * 9.0, 0.0, 3.0) * 3.14159)); }
        TD_RING(1.50, float2(0.00, 0.00), 1.9)
        TD_RING(1.17, float2(0.37, 0.71), 2.3)
        rings *= saturate((2200.0 - dist) / 1400.0);
    }
    c = lerp(c, c * 0.62 + float3(0.006, 0.005, 0.003), pool);
    r = lerp(r, 0.035 + 0.05 * saturate(Rain) * Open, pool);
    n = normalize(lerp(float3(n.xy * (1.0 - 0.4 * film), n.z), float3(rings * 0.40, 1.0), pool));
    sp = lerp(lerp(sp, 0.30, film), 0.28, pool);
}
"""

FLOOR = NOISE + r"""
float4 a = Texture2DSample(MA, MASampler, Map), b = Texture2DSample(MB, MBSampler, Map);
float grain = T.Grain(UV, Pix);
float big = T.N(UV / 3.3) * 0.6 + T.N(UV / 0.9 + 7.0) * 0.4;
// the coating: grey, trodden, scratched; two readings of one photograph, one of them turned, change places
float mixer = smoothstep(0.40, 0.60, T.N(UV / 1.9 + 3.0) + (grain - 0.5) * 0.15);
float3 c = lerp(Texture2DSample(CT, CTSampler, UV / 2.3).rgb, Texture2DSample(CT, CTSampler, float2(UV.y, -UV.x) / 2.9 + 0.31).rgb, mixer);
float3 n = T.Nrm(Texture2DSample(CN, CNSampler, UV / 2.3), 0.9 * (1.0 - 0.6 * mixer));
float r = 0.60 + 0.10 * big - 0.12 * a.r + (grain - 0.5) * 0.12;
c = T.Grey(c, 0.35) * float3(0.98, 1.0, 0.97) * lerp(0.70, 1.22, big) * (0.86 + 0.28 * grain);
// under it the slab, worn down to its stones: the coating goes first over the stones that stand highest
float3 g = Texture2DSample(GT, GTSampler, UV / 1.25).rgb;
float3 g2 = Texture2DSample(GT, GTSampler, float2(-UV.y, UV.x) / 1.55 + 0.17).rgb;
float gm = smoothstep(0.42, 0.58, T.N(UV / 1.1 + 11.0));
float gl = dot(lerp(g, g2, gm), 0.3333);
float w = a.r - 0.40 - (grain - 0.5) * 0.62 - (gl - 0.17) * 1.1;
float gone = saturate(w * 7.0 + 0.5);
float lip = saturate(1.0 - abs(w * 7.0) * 0.8) * saturate(1.0 - Pix * 160.0);
float3 st = T.Grey(lerp(g, g2, gm), 0.45) * float3(0.98, 0.98, 0.97) * lerp(0.75, 1.05, big);
c = lerp(c, st, gone) * (1.0 - 0.38 * lip * (1.0 - gone));
n = normalize(lerp(n, T.Nrm(Texture2DSample(GN, GNSampler, UV / 1.25), 0.85 * (1.0 - gm * 0.7)), gone));
r = lerp(r, 0.80 - 0.10 * saturate(a.r - 0.6), gone);
float Hgt = lerp(0.55, saturate(gl * 2.6), gone);
// repairs in another grey, trowelled and cut in with a saw
float pt = saturate(1.0 - 2.0 * b.a), isP = smoothstep(0.10, 0.16, pt);
float3 k = T.Grey(Texture2DSample(KT, KTSampler, UV / 2.7 + 0.4).rgb, 0.6);
c = lerp(c, k * lerp(0.42, 0.95, frac(pt * 3.7)) * (0.85 + 0.3 * grain), isP * 0.95);
c *= 1.0 - 0.55 * saturate(1.0 - abs(pt - 0.10) * 12.0) * isP * (1.0 - smoothstep(0.16, 0.3, pt));
r = lerp(r, 0.78, isP);
n = normalize(lerp(n, float3(n.xy * 0.35, n.z), isP));
// paint: two thin coats of white, one of yellow; it stays in the hollows and goes with the coating
float wp = saturate((a.b - 0.32 - (grain - 0.5) * 1.05) * 4.0) * (1.0 - 0.80 * gone) * 0.90;
float yp = saturate((saturate(b.a * 2.0 - 1.0) - 0.30 - (grain - 0.5) * 1.05) * 4.0) * (1.0 - 0.80 * gone) * 0.90;
c = lerp(c, float3(0.40, 0.39, 0.355) * (0.66 + 0.45 * grain) * lerp(0.68, 1.05, big), wp);
c = lerp(c, float3(0.36, 0.215, 0.030) * (0.70 + 0.45 * grain) * lerp(0.75, 1.05, big), yp);
r = lerp(r, 0.58, max(wp, yp));
// oil, rubber and gum
float oil = saturate(a.g * 1.15 - (grain - 0.5) * 0.35 * (1.0 - a.g)) * saturate(a.g * 9.0);
c = lerp(c, c * 0.16 + 0.004, oil * 0.92);
r = lerp(r, 0.46 + 0.2 * grain, saturate(oil * 1.3 - 0.45));
// silt along the walls and in the gullies, rust below the rail's feet, lime and pigeons
float si = saturate((b.b - 0.40 - (grain - 0.5) * 0.9 - (Hgt - 0.5) * 0.4) * 2.2) * 0.88;
c = lerp(c, float3(0.088, 0.072, 0.050) * (0.6 + 0.8 * grain), si);
r = lerp(r, 0.96, si);
n = normalize(float3(n.xy * (1.0 - 0.5 * si), n.z));
float ru = saturate(b.g * 1.25 - (grain - 0.5) * 0.7) * saturate(b.g * 9.0);
c = lerp(c, float3(0.150, 0.056, 0.020) * (0.55 + 0.9 * grain), ru * 0.80);
float li = saturate((b.r - 0.22 - (grain - 0.5) * 0.45) * 3.2);
c = lerp(c, float3(0.47, 0.46, 0.42) * (0.70 + 0.40 * grain), li * 0.90);
r = lerp(r, 0.86, li);
Hgt = lerp(Hgt, 1.0, li);
float sp = 0.32, Open = saturate(VC.g), Lv = a.a * Flat, Drip = saturate(Texture2DSampleLevel(MB, MBSampler, Map, 6.0).r * 26.0);
""" + WET + r"""
OutR = saturate(r);
OutN = n;
OutS = sp;
return c;
"""

RAMP = NOISE + r"""
float4 a = Texture2DSample(MA, MASampler, Map);
float grain = T.Grain(UV, Pix), big = T.N(UV / 3.1) * 0.6 + T.N(UV / 0.8 + 7.0) * 0.4;
float3 k = T.Grey(Texture2DSample(KT, KTSampler, UV / 3.0).rgb, 0.55) * lerp(0.62, 0.98, big);
float3 g = T.Grey(Texture2DSample(GT, GTSampler, UV / 1.25).rgb, 0.5) * lerp(0.75, 1.0, big);
float gl = dot(g, 0.3333), gone = saturate((a.r - 0.38 - (grain - 0.5) * 0.5 - (gl - 0.17)) * 5.0);
// grooves across it, tamped into the wet concrete every 45 mm so that wheels hold; the tracks have almost worn them away
float s = UV.x / 0.045 + (T.N(float2(UV.y * 1.7, UV.x * 0.4)) - 0.5) * 1.1, f = frac(s) - 0.5, far = saturate(1.0 - Pix * 55.0);
float depth = (1.0 - 0.80 * saturate(a.r * 1.1)) * far;
float gv = exp(-f * f * 26.0) * depth;
float3 c = lerp(k, g, gone) * (1.0 - 0.55 * gv) * (0.82 + 0.36 * grain) * 0.92;
float3 n = normalize(lerp(T.Nrm(Texture2DSample(KN, KNSampler, UV / 3.0), 0.8), T.Nrm(Texture2DSample(GN, GNSampler, UV / 1.25), 0.9), gone) + float3(f * exp(-f * f * 26.0) * 3.4 * depth, 0, 0));
float r = lerp(0.82, 0.76, gone), Hgt = saturate(1.0 - gv) * lerp(0.6, saturate(gl * 2.6), gone);
float wp = saturate((a.b - 0.30 - (grain - 0.5) * 0.7) * 5.0) * (1.0 - 0.7 * gone);
c = lerp(c, float3(0.47, 0.46, 0.42) * (0.70 + 0.42 * grain), wp);
float oil = saturate(a.g * 1.15 - (grain - 0.5) * 0.4);
c = lerp(c, c * 0.18 + 0.004, oil * 0.85);
// green where nobody drives and the rain never dries
float alg = saturate(a.a * 1.3 - 0.35 + (big - 0.5) * 0.8 - gone) * 0.6;
c = lerp(c, c * float3(0.52, 0.66, 0.36), alg);
float sp = 0.32, Open = saturate(VC.g), Lv = a.a * 0.96, Drip = 0.0;
""" + WET + r"""
OutR = saturate(r);
OutN = n;
OutS = sp;
return c;
"""

# what stands upright, and what hangs overhead. Kind: 0 walls, 1 columns, 2 the ceiling
CAST = NOISE + r"""
float up = abs(Nl.z);
bool side = up < 0.55;
float2 q = UV, m = Map * float2(36.0, 18.0) - float2(32.0, 9.0);
bool turned = false;
float z = -UV.y, id = 0.0;
#if TD_KIND == 2
    id = floor((m.x + (VC.a > 0.5 && !side ? 0.0 : 0.3)) / 0.6);                       // every rib and every hollow came out of the mould on its own day
    float h1 = T.H(float2(id, 3.0)), h2 = T.H(float2(id, 9.0));
    if (side) q = float2(m.y + h1 * 7.0, UV.y + h2 * 5.0 + step(0.5, frac((m.x + 0.3) / 0.6)) * 1.7);
    else { q = float2(m.y + h1 * 7.0, m.x + h2 * 5.0); turned = true; }
#else
    float h1 = T.H(float2(floor(m.y * 0.2 + 20.0), 5.0)), h2 = 0.5;
    if (side) q.x += h1 * 5.0;
#endif
#if TD_KIND == 1
    q += floor(Map.x * 9.0) * float2(1.37, 0.61);
#endif
float grain = T.Grain(q, Pix);
float big = T.N(q / 1.7 + 3.0) * 0.6 + T.N(q / 0.45 + 7.0) * 0.4;
float4 gr = Texture2DSample(GR, GRSampler, side ? float2(q.x, UV.y) / 4.0 : q / 4.0);
// two readings of the photograph, the second mirrored, change places every metre or two, or one would see the tile
float other = smoothstep(0.40, 0.60, T.N(q / 1.45 + 17.0) + (grain - 0.5) * 0.25);
float2 q2 = float2(-q.x, q.y) / (Tile * 0.86) + float2(0.43, 0.29);
float3 t = lerp(Texture2DSample(KT, KTSampler, q / Tile).rgb, Texture2DSample(KT, KTSampler, q2).rgb, other);
float3 n = T.Nrm(Texture2DSample(KN, KNSampler, q / Tile), 1.0 - other), n2 = T.Nrm(Texture2DSample(KN, KNSampler, q2), other);
n = normalize(float3(n.x - n2.x, n.y + n2.y, 1.0));
if (turned) n.xy = n.yx;
float3 c = T.Grey(t, 0.62) * float3(0.99, 1.0, 1.0) * lerp(0.80, 1.14, big) * (0.88 + 0.24 * grain) * lerp(0.90, 1.08, h1) * Tint;
float r = 0.84 + 0.10 * (grain - 0.5) + 0.05 * big, sp = 0.30;
float Open = saturate(VC.g);
#if TD_KIND == 2
    float4 a = Texture2DSample(MA, MASampler, Map);
    float low = saturate(VC.a);
    // soot lies thickest on the undersides of the ribs, dust and webs in the hollows' corners
    float soot = saturate(a.a * 1.25 + 0.14 * low - 0.10 + (gr.g - 0.45) * 0.35);
    c *= lerp(1.20, 0.46, soot);
    c *= lerp(0.84, 1.0, low);
    float da = saturate(a.r * 1.25 - (grain - 0.5) * 0.35) * saturate(a.r * 9.0);
    c *= lerp(1.0, 0.44, da);
    r = lerp(r, 0.58, da * 0.8);
    float ru = saturate(a.b * 1.35 - (grain - 0.5) * 0.7) * saturate(a.b * 9.0);
    c = lerp(c, float3(0.170, 0.062, 0.020) * (0.5 + 0.9 * grain), ru * 0.85);
    float li = saturate((a.g - 0.18 - (grain - 0.5) * 0.45) * 2.6);
    c = lerp(c, float3(0.50, 0.485, 0.44) * (0.66 + 0.5 * grain), li * 0.86);
    r = lerp(r, 0.70, li);
#endif
#if TD_KIND != 2
    float foot = z - Foot;
    // repairs: another year's mortar, darker or paler, floated smooth
    float2 pc = floor(q / float2(2.35, 1.15) + 40.0), pd = abs(frac(q / float2(2.35, 1.15) + 40.0) - 0.5 - (float2(T.H(pc + 3.0), T.H(pc + 5.0)) - 0.5) * 0.3) * float2(2.35, 1.15) - lerp(0.10, 0.42, float2(T.H(pc + 7.0), T.H(pc + 9.0)));
    float mend = step(0.80, T.H(pc)) * smoothstep(0.014, -0.004, max(pd.x, pd.y) + (T.N(q * 7.0) - 0.5) * 0.11);
    c = lerp(c, T.Grey(c, 0.7) * (T.H(pc + 11.0) > 0.45 ? 0.66 : 1.20), mend * 0.85);
    n = normalize(float3(n.xy * (1.0 - 0.6 * mend), n.z));
    // a bar that lies too shallow: a line of rust and what bled out of it, downwards
    float bar = floor(q.x / 0.30), dx = abs(q.x - (bar + 0.5) * 0.30 + (T.N(float2(bar, z * 2.0)) - 0.5) * 0.03);
    float shallow = side ? step(0.90, T.H(float2(bar, 71.0))) : 0.0, here = smoothstep(0.55, 0.72, T.N(float2(bar * 3.7, z * 1.9))) * smoothstep(0.30, 0.55, T.N(float2(bar * 1.3, z * 9.0))), above = smoothstep(0.46, 0.70, T.N(float2(bar * 3.7, (z + 0.24) * 1.5)));
    float ruL = shallow * here * smoothstep(0.012, 0.002, dx + (grain - 0.5) * 0.012), bleed = shallow * above * exp(-dx / 0.026) * T.N(float2(q.x * 55.0, z * 2.5));
    c = lerp(c, c * float3(0.92, 0.55, 0.30), saturate(bleed * 1.1));
    c = lerp(c, float3(0.115, 0.050, 0.022) * (0.6 + 0.8 * grain), ruL * 0.80);
    // white runs under the joint with the deck: lime that the water brought
    float li = side ? smoothstep(0.42, 0.85, Texture2DSample(GR, GRSampler, float2(q.x * 0.55 + 0.7, UV.y * 0.30) / 4.0).r * 1.7) * smoothstep(Top - 1.35, Top - 0.05, z) * (0.35 + 0.65 * T.N(q * 0.8 + 3.0)) : 0.0;
    c = lerp(c, float3(0.50, 0.49, 0.455) * (0.75 + 0.35 * grain), saturate(li * 0.75));
    // what ran down from above and what splashed up from below; hands, shoulders and bags in between
    float runs = saturate(gr.r * 1.5 * smoothstep(Top - 1.5, Top - 0.05, z) + 0.45 * gr.r * Open);
    c *= lerp(1.0, 0.40, side ? runs : 0.0);
    float dirt = side ? smoothstep(0.55, 0.0, foot + (gr.g - 0.45) * 0.55) * 0.75 + 0.28 * smoothstep(0.60, 0.95, foot) * smoothstep(1.7, 1.1, foot) * gr.g : 0.25;
    dirt = max(dirt, side ? gr.a * smoothstep(0.75, 0.1, foot) * 0.6 : 0.0);
    c = lerp(c, c * float3(0.36, 0.33, 0.29), saturate(dirt));
    c = lerp(c, float3(0.02, 0.019, 0.018), gr.b * 0.55 * saturate(1.0 - Pix * 220.0));
    // bumpers: long black rubs at two heights
    float rub = side ? smoothstep(0.62, 0.80, T.N(float2(q.x * 0.55, z * 17.0 + 3.0)) * 0.7 + grain * 0.3) * exp(-pow((foot - 0.50) / 0.13, 2.0)) * Bumps : 0.0;
    c = lerp(c, float3(0.022, 0.021, 0.020), rub * 0.7);
    r = lerp(r, 0.62, rub);
#endif
#if TD_KIND == 1
    float4 a = Texture2DSample(MA, MASampler, Map);
    float ye = saturate((a.r - 0.30 - (grain - 0.5) * 0.85) * 4.5) * (1.0 - VC.b * 0.7), bl = saturate((a.g - 0.30 - (grain - 0.5) * 0.85) * 4.5) * (1.0 - VC.b * 0.7);
    ye *= Band;
    bl *= Band;
    c = lerp(c, float3(0.43, 0.255, 0.030) * (0.72 + 0.42 * grain) * lerp(0.72, 1.06, big) * lerp(1.0, 0.72, runs), ye * 0.96);
    c = lerp(c, float3(0.021, 0.021, 0.022) * (0.7 + 0.6 * grain), bl * 0.94);
    r = lerp(r, 0.55 + 0.15 * grain, max(ye, bl));
    n = normalize(float3(n.xy * (1.0 - 0.35 * max(ye, bl)), n.z));
    c = lerp(c, c * 0.24 + 0.004, saturate(a.b * 1.1 - (grain - 0.5) * 0.4) * 0.85);
    c *= lerp(1.0, 0.50, saturate(a.a * 1.15 - (grain - 0.5) * 0.3));
#endif
#if TD_KIND == 0
    // the stairs: gloss paint, green to the height of a shoulder and cream above, coming off where the wall is damp
    [branch] if (Paint > 0.01 && side)
    {
        float hold = saturate((0.62 + 0.55 * (big - 0.5) + 0.5 * (gr.g - 0.45) - runs * 0.4 - (grain - 0.5) * 0.35 - smoothstep(0.22, 0.0, foot) * 0.35) * 6.0 - 1.2) * Paint;
        float3 coat = foot < 1.28 + 0.004 * big ? float3(0.045, 0.125, 0.085) : float3(0.44, 0.40, 0.28);
        coat = abs(foot - 1.28) < 0.018 ? float3(0.02, 0.02, 0.02) : coat;
        c = lerp(c, coat * lerp(0.72, 1.08, big) * (1.0 - 0.45 * saturate(dirt) - 0.35 * runs), hold);
        r = lerp(r, 0.34 + 0.2 * grain, hold);
        n = normalize(float3(n.xy * (1.0 - 0.5 * hold), n.z));
    }
#endif
// algae and black mould where the rain gets to it
float moss = saturate(Open * 0.9 + (gr.g - 0.5) * 0.9 - 0.30 + (side ? 0.0 : 0.25));
c = lerp(c, c * float3(0.44, 0.52, 0.33), moss * 0.8);
float film = saturate(Open * saturate(Wet) * 1.1 - (grain - 0.5) * 0.4 * (1.0 - Open));
c *= lerp(1.0, 0.56, film);
r = lerp(r, 0.42, film * 0.8);
sp = lerp(sp, 0.45, film);
OutR = saturate(r);
OutN = n;
OutS = sp;
return c;
"""

BROKEN = NOISE + r"""
// a break: grey paste, stones that broke with it and holes where others came out, and a bloom of rust round the bars
float grain = T.Grain(UV, Pix), big = T.N(UV / 0.7 + 3.0) * 0.6 + T.N(UV / 0.21 + 7.0) * 0.4;
float3 a = T.Grey(Texture2DSample(CT, CTSampler, UV / 0.95).rgb, 0.60), g = T.Grey(Texture2DSample(GT, GTSampler, UV / 0.72 + 0.3).rgb, 0.35);
float st = saturate((0.5 - abs(frac(dot(g, 3.7) * 1.3) - 0.5)) * 2.0);
float3 c = lerp(a * 0.86, g * 1.25, 0.55) * lerp(0.72, 1.12, big) * (0.75 + 0.5 * grain);
float3 n = normalize(T.Nrm(Texture2DSample(CN, CNSampler, UV / 0.95), 1.0) + float3(T.Nrm(Texture2DSample(GN, GNSampler, UV / 0.72 + 0.3), 1.0).xy, 0.0));
float ru = saturate((T.N(UV / 0.33 + 21.0) * 0.7 + grain * 0.3 - 0.60) * 3.0);
c = lerp(c, float3(0.20, 0.085, 0.034) * (0.6 + 0.8 * grain), ru * 0.45);
c *= lerp(0.72, 1.0, saturate(Nw.z * 0.5 + 0.9));
float Open = saturate(max(VC.g, 0.15)), film = saturate(Open * saturate(Wet) * 1.1);
c *= lerp(1.0, 0.55, film);
OutR = lerp(0.92, 0.50, film * 0.8);
OutN = n;
OutS = lerp(0.25, 0.42, film) + st * 0.0;
return c;
"""

STEEL = NOISE + r"""
// painted, galvanised or bare steel out of the damp: a thin coat, dirt in runs, chips that rust, brown runs under them
float grain = T.Grain(UV * 1.7, Pix * 1.7), big = T.N(UV / 0.9 + 3.0) * 0.6 + T.N(UV / 0.22 + 7.0) * 0.4;
float4 gr = Texture2DSample(GR, GRSampler, UV / 2.0 + 0.2);
float3 rb = Texture2DSample(CT, CTSampler, UV * 1.4).rgb;
float3 c = Colour * lerp(0.72, 1.12, big) * (0.86 + 0.28 * grain);
c *= 1.0 + Flake * (T.H(floor(UV * 95.0 + 4.0 * T.N(UV * 60.0))) - 0.5) * 0.35 * saturate(1.0 - Pix * 90.0);
float r = Rough + 0.14 * (grain - 0.5) + 0.10 * gr.g, me = Metal, sp = 0.45;
float dirt = saturate(gr.r * 1.1 + (gr.g - 0.42) * 0.9) * Dirt;
c = lerp(c, float3(0.045, 0.040, 0.033), dirt);
r = lerp(r, 0.88, dirt);
me *= 1.0 - dirt;
float w = T.N(UV * 6.3 + 5.0) * 0.45 + T.N(UV * 21.0) * 0.25 + grain * 0.30 + (big - 0.5) * 0.5;
float ru = saturate((w - lerp(1.15, 0.30, Rust)) * 7.0);
c = lerp(c, rb * float3(1.0, 0.92, 0.85) * (0.6 + 0.8 * grain), ru);
c = lerp(c, float3(0.15, 0.058, 0.022), saturate((w - lerp(1.15, 0.30, Rust) + 0.13) * 5.0) * (1.0 - ru) * 0.45);
r = lerp(r, 0.90, ru);
me *= 1.0 - ru;
sp = lerp(sp, 0.25, max(ru, dirt));
float3 n = normalize(float3(T.Nrm(Texture2DSample(CN, CNSampler, UV * 1.4), 0.9).xy * ru + (float2(T.N(UV * 70.0), T.N(UV * 70.0 + 9.0)) - 0.5) * 0.05, 1.0));
float film = saturate(saturate(VC.g) * saturate(Wet));
c *= lerp(1.0, 0.70, film * max(ru, dirt));
r = lerp(r, 0.22, film * 0.7);
OutR = saturate(r);
OutN = n;
OutS = sp;
OutM = me;
return c;
"""

BAKED = r"""
// everything stands in three textures; the rain makes it darker and smoother
float3 c = Texture2DSample(CT, CTSampler, UV).rgb;
float3 o = Texture2DSample(OT, OTSampler, UV).rgb;
float2 a = Texture2DSample(CN, CNSampler, UV).xy * 2.0 - 1.0;
float w = saturate(Wet * Out);
OutR = lerp(o.g, max(0.12, o.g * 0.45), w * 0.8);
OutN = float3(a, sqrt(saturate(1.0 - dot(a, a))));
OutS = 0.5 * saturate(o.r * 1.6 - 0.1);
OutM = o.b;
return c * lerp(1.0, lerp(0.62, 0.95, o.b), w) * lerp(0.55, 1.0, o.r);
"""

LIME = NOISE + r"""
// lime that came out of the concrete with the water: chalk white, yellow where iron came with it, wet at its tips
float grain = T.Grain(UV * 3.0, Pix * 3.0), big = T.N(UV * 9.0) * 0.6 + T.N(UV * 31.0) * 0.4;
float3 c = lerp(float3(0.60, 0.585, 0.54), float3(0.42, 0.33, 0.20), saturate(big * 1.6 - 0.75)) * (0.80 + 0.35 * grain);
OutR = lerp(0.62, 0.30, saturate(big + 0.2));
OutS = 0.5;
return c;
"""

GLASS = NOISE + r"""
// old wired glass: a square mesh of 12.5 mm in it, a crack, and the dirt of fifty years, thickest at the bead
float2 g = abs(frac(UV / 0.0125) - 0.5) * 0.0125;
float d = 0.00625 - max(g.x, g.y);
float wire = saturate((0.00032 + Pix * 0.5 - d) / max(Pix, 0.0001)) * saturate(0.0007 / max(Pix, 0.0007) + 0.12);
float n = T.N(UV * 7.0) * 0.6 + T.N(UV * 29.0) * 0.4;
float2 e = min(UV - float2(0.50, 0.78), float2(0.762, 1.782) - UV);
float dirt = saturate(0.22 + 0.45 * n + 0.8 * smoothstep(0.05, 0.0, min(e.x, e.y)));
float2 q = UV - float2(0.655, 1.12);
float an = atan2(q.y, q.x) / 6.28318 + 0.5, rr = length(q);
float crack = 0.0;
[loop] for (int i = 0; i < 9; i++)                                   // somebody's elbow: runs of all lengths that wander off, and bits of a ring between them
{
    float h = T.H(float2(i, 3.0)), at = (i + 0.7 * h) / 9.0 + 0.016 * (T.N(float2(rr * 26.0, i * 5.0)) - 0.5);
    float da = abs(frac(an - at + 0.5) - 0.5) * 6.28318 * rr;
    crack = max(crack, saturate((0.0006 + Pix * 0.35 - da) / max(Pix, 0.0003)) * step(rr, 0.05 + 0.30 * T.H(float2(i, 9.0)) * T.H(float2(i, 11.0))));
}
float ring = abs(rr - 0.045 - 0.010 * T.N(float2(an * 9.0, 2.0)));
crack = max(crack, saturate((0.0005 + Pix * 0.35 - ring) / max(Pix, 0.0003)) * step(0.45, T.N(float2(an * 7.0, 5.0))));
OutO = saturate(dirt * 0.55 + wire * 0.8 + crack * 0.6);
OutR = lerp(0.10, 0.55, dirt);
return lerp(float3(0.11, 0.105, 0.09), float3(0.05, 0.05, 0.05), wire) + crack * 0.35;
"""

CHALK = NOISE + r"""
float a = Texture2DSample(CT, CTSampler, UV).r, grain = T.Grain(UV * float2(4.5, 8.0), Pix);
OutO = saturate((a * 1.25 - 0.16 - (grain - 0.42) * 0.62) * 3.0);
OutR = 0.95;
return float3(0.62, 0.62, 0.60);
"""

TAGS = NOISE + r"""
float4 a = Texture2DSample(CT, CTSampler, UV);
float grain = T.Grain(UV * float2(1.6, 0.8), Pix);
OutO = saturate((a.a - 0.22 - (grain - 0.5) * 0.75) * 4.0);
OutR = 0.62;
return a.rgb * a.rgb * (0.75 + 0.45 * grain) + 0.006;
"""

TUBE = NOISE + r"""
// a fluorescent tube: UV.x runs along it. Its ends blacken with age, dust lies on it, and what is dead still looks like milk glass
float e = min(UV.x, 1.0 - UV.x), grain = T.Grain(UV * float2(1.5, 1.0), Pix);
float burnt = smoothstep(0.02 + 0.10 * Old, 0.0, e - 0.012 * grain);
float dust = saturate(0.30 + 0.5 * T.N(UV * float2(9.0, 3.0)) + 0.35 * Nw.z);
float3 c = lerp(float3(0.62, 0.63, 0.60), float3(0.10, 0.085, 0.07), burnt * 0.85);
c = lerp(c, float3(0.16, 0.145, 0.12), dust * 0.55);
OutR = lerp(0.22, 0.75, dust);
float fall = lerp(1.0, 0.72, smoothstep(0.10, 0.0, e)) * (1.0 - burnt * 0.92) * (1.0 - 0.35 * dust);
float3 col = lerp(float3(1.0, 0.42, 0.13), Hue, smoothstep(0.03, 0.35, Glow));       // a tube that starts glows at its ends first, and reddish
fall *= lerp(smoothstep(0.16, 0.0, e), 1.0, smoothstep(0.05, 0.30, Glow));
OutE = col * fall * Power * saturate(Glow);
return c;
"""


def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    G.props(e, **kw)
    return e


def link(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        G.warn("no link to " + to)


def custom(m, code, kind, inputs, outs=()):
    c = ex(m, "Custom", -300, 0, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    more = []
    for n, k in outs:
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", n)
        o.set_editor_property("output_type", k)
        more.append(o)
    c.set_editor_property("additional_outputs", more)
    for n, (node, pin) in inputs.items():
        link(node, pin, c, n)
    return c


def same(asset, what):
    """Whether the asset was made from exactly this; if not, that is noted on it, and the caller makes it again."""
    h = hashlib.md5(("2" + what).encode()).hexdigest()
    if eal.get_metadata_tag(asset, "TDMadeOf") == h:
        return True
    eal.set_metadata_tag(asset, "TDMadeOf", h)
    return False


def tex(name):
    return eal.load_asset(name if name.startswith("/") else G.TEX + "/T_Garage_" + name)


def master(name, code, maps, scalars=(), vectors=(), outs=("OutR", "OutN", "OutS"), **kw):
    """maps: input -> texture; the inputs every surface gets: UV (metres), Map, VC, Nw, P3, Cam, Time and the weather."""
    path = G.MATS + "/M_Garage_" + name
    here = eal.does_asset_exist(path)
    m = eal.load_asset(path) if here else G.tools.create_asset("M_Garage_" + name, G.MATS, unreal.Material, unreal.MaterialFactoryNew())
    if same(m, repr((code, sorted(dict(maps).items()), sorted(dict(scalars).items()), sorted(dict(vectors).items()), outs, sorted(map(str, kw.items()))))) and not G.named("master"):
        return m
    mel.delete_all_material_expressions(m)
    G.props(m, used_with_nanite=True, used_with_instanced_static_meshes=True, **kw)
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    mpc = eal.load_asset(WEATHER)
    ins = {"UV": (ex(m, "TextureCoordinate", -1200, 0, coordinate_index=0), ""), "Map": (ex(m, "TextureCoordinate", -1200, 100, coordinate_index=1), ""), "VC": (None, ""), "Nw": (ex(m, "VertexNormalWS", -1200, 300), ""),
           "P3": (ex(m, "WorldPosition", -1200, 400), ""), "Cam": (ex(m, "CameraPositionWS", -1200, 500), ""), "Time": (ex(m, "Time", -1200, 600), "")}
    # the normal in the piece's own frame: the flap of deck D hangs on its side, and its ribs are ribs all the same
    own = ex(m, "Transform", -1000, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    link(ins["Nw"][0], "", own, "")
    ins["Nl"] = (own, "")
    v = ex(m, "VertexColor", -1400, 200)
    rgba = custom(m, "return float4(RGB, A);", C.CMOT_FLOAT4, {"RGB": (v, ""), "A": (v, "A")})
    ins["VC"] = (rgba, "")
    for i, (k, w) in enumerate((("Wet", "Wetness"), ("Pud", "Puddles"), ("Rain", "Rain"))):
        ins[k] = (ex(m, "CollectionParameter", -1200, 700 + 90 * i, collection=mpc, parameter_name=w), "")
    for i, (k, t) in enumerate(maps.items()):
        a = tex(t)
        kind = {unreal.TextureCompressionSettings.TC_NORMALMAP: S.SAMPLERTYPE_NORMAL, unreal.TextureCompressionSettings.TC_MASKS: S.SAMPLERTYPE_MASKS}.get(a.get_editor_property("compression_settings"))
        if kind is None:
            kind = S.SAMPLERTYPE_COLOR if a.get_editor_property("srgb") else S.SAMPLERTYPE_LINEAR_COLOR
        ins[k] = (ex(m, "TextureObjectParameter", -900, 90 * i, parameter_name=k, texture=a, sampler_type=kind), "")
    for i, (k, d) in enumerate(dict(scalars).items()):
        ins[k] = (ex(m, "ScalarParameter", -600, 90 * i, parameter_name=k, default_value=d), "")
    for i, (k, d) in enumerate(dict(vectors).items()):
        ins[k] = (ex(m, "VectorParameter", -600, 600 + 90 * i, parameter_name=k, default_value=unreal.LinearColor(*d, 1.0)), "")
    c = custom(m, code, f3, ins, [(o, f3 if o in ("OutN", "OutE") else f1) for o in outs])
    to = {"OutR": P.MP_ROUGHNESS, "OutN": P.MP_NORMAL, "OutS": P.MP_SPECULAR, "OutM": P.MP_METALLIC, "OutE": P.MP_EMISSIVE_COLOR, "OutO": P.MP_OPACITY if kw.get("blend_mode") == unreal.BlendMode.BLEND_TRANSLUCENT else P.MP_OPACITY_MASK}
    for node, pin, prop in [(c, "", P.MP_BASE_COLOR)] + [(c, o, to[o]) for o in outs]:
        if not mel.connect_material_property(node, pin, prop):
            G.warn("%s: cannot wire %s" % (name, prop))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    G.log("M_Garage_%s: %d pixel instructions, %d samplers" % (name, st.num_pixel_shader_instructions, st.num_samplers))
    return m


def instance(slot, parent, scalars=(), vectors=(), maps=()):
    path = G.MATS + "/MI_Garage_" + slot
    here = eal.does_asset_exist(path)
    i = eal.load_asset(path) if here else G.tools.create_asset("MI_Garage_" + slot, G.MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if same(i, repr((parent.get_name(), sorted(dict(scalars).items()), sorted(dict(vectors).items()), sorted(dict(maps).items())))) and not G.named("instances"):
        return
    mel.set_material_instance_parent(i, parent)
    for k, v in dict(scalars).items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in dict(vectors).items():
        mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v, 1.0))
    for k, v in dict(maps).items():
        mel.set_material_instance_texture_parameter_value(i, k, tex(v))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)


def textures():
    todo = []
    for n, (f, k, size) in TILES.items():
        todo.append((os.path.join(G.ROOT, f), n, k, size))
    for n in SHEETS + tuple(f[len("T_Garage_"):-4] for f in os.listdir(G.SRC) if f.startswith("T_Garage_") and f.endswith((".png",)) and f[len("T_Garage_"):-4] not in SHEETS):
        k = "BC" if n.endswith("_BC") else "NG" if n.endswith("_N") else "ORM" if n.endswith("_ORM") else "SHEET"
        todo.append((os.path.join(G.SRC, "T_Garage_%s.png" % n), n, k, 8192))
    todo = [t for t in todo if os.path.exists(t[0]) and G.stale(G.TEX + "/T_Garage_" + t[1], t[0]) and (not G.ONLY or G.named("T_Garage_" + t[1]) or not eal.does_asset_exist(G.TEX + "/T_Garage_" + t[1]))]
    if todo:
        G.tools.import_asset_tasks([G.task(f, G.TEX, "T_Garage_" + n) for f, n, _, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for f, n, k, size in todo:
        t = tex(n)
        if t is None:
            G.warn("FAILED: texture " + n)
            continue
        G.props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "NG": c.TC_NORMALMAP, "ORM": c.TC_MASKS, "SHEET": c.TC_BC7}[k],
                lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k in ("N", "NG") else g.TEXTUREGROUP_WORLD, max_texture_size=size)
        if k == "NG":
            G.props(t, flip_green_channel=True)
        eal.save_loaded_asset(t, False)
    G.log("%d textures" % len(todo))


STEELS = {  # slot: colour, rough, metal, dirt, rust, flake
    "Rail": ((0.27, 0.275, 0.27), 0.56, 0.45, 0.80, 0.50, 1.0), "Batten": ((0.50, 0.50, 0.46), 0.45, 0.0, 0.50, 0.24, 0.0), "Trunking": ((0.33, 0.34, 0.34), 0.50, 0.35, 0.55, 0.28, 0.8),
    "Board": ((0.17, 0.19, 0.19), 0.42, 0.0, 0.35, 0.22, 0.0), "Socket": ((0.018, 0.060, 0.21), 0.40, 0.0, 0.40, 0.0, 0.0), "CastIron": ((0.060, 0.064, 0.062), 0.60, 0.0, 0.40, 0.46, 0.0),
    "Steel": ((0.055, 0.12, 0.085), 0.40, 0.0, 0.35, 0.30, 0.0), "Shutter": ((0.050, 0.105, 0.085), 0.50, 0.0, 0.60, 0.42, 0.0), "Cable": ((0.022, 0.022, 0.022), 0.60, 0.0, 0.45, 0.0, 0.0),
    "Letters": ((0.40, 0.385, 0.33), 0.48, 0.0, 0.70, 0.46, 0.0), "Mirror": ((0.62, 0.63, 0.62), 0.07, 1.0, 0.30, 0.0, 0.0), "Rubber": ((0.024, 0.024, 0.025), 0.78, 0.0, 0.55, 0.0, 0.0), "RedPlastic": ((0.33, 0.022, 0.018), 0.42, 0.0, 0.40, 0.0, 0.0), "Hole": ((0.002, 0.002, 0.002), 0.95, 0.0, 0.0, 0.0, 0.0)}


def make(garage):
    global G
    G = garage
    textures()
    m = master("Floor", FLOOR, {"MA": "Floor_A", "MB": "Floor_B", "CT": "Coat_BC", "CN": "Coat_N", "GT": "Stone_BC", "GN": "Stone_N", "KT": "Cast_BC", "Rip": RIPPLE}, {"Flat": 1.0})
    instance("Floor", m)
    instance("Floor2", m, {"Flat": 0.0})                             # nothing stands on a deck that hangs on its side
    m = master("Ramp", RAMP, {"MA": "Ramp", "KT": "Cast_BC", "KN": "Cast_N", "GT": "Stone_BC", "GN": "Stone_N", "Rip": RIPPLE})
    instance("Ramp", m)
    base = {"KT": "Cast_BC", "KN": "Cast_N", "GR": "Grime"}
    s = {"Tile": 3.6, "Top": 1.10, "Foot": 0.0, "Bumps": 0.6}
    m = master("Wall", "#define TD_KIND 0\n" + CAST, base, dict(s, Paint=0.0), {"Tint": (1.0, 1.0, 1.0)})
    instance("Wall", m)
    instance("Stair", m, {"Paint": 1.0, "Top": 2.7, "Bumps": 0.0})
    m = master("Column", "#define TD_KIND 1\n" + CAST, dict(base, MA="Columns"), dict(s, Top=2.2, Bumps=1.0, Band=1.0), {"Tint": (1.0, 1.0, 1.0)})
    instance("Column", m)
    instance("ColumnBare", m, {"Band": 0.0})                      # decks A and B: the letters on the sheet are deck C's
    m = master("Ceiling", "#define TD_KIND 2\n" + CAST, dict(base, MA="Ceiling"), s, {"Tint": (1.0, 1.0, 1.0)})
    instance("Ceiling", m)
    m = master("Broken", BROKEN, {"CT": "Break_BC", "CN": "Break_N", "GT": "Stone_BC", "GN": "Stone_N"})
    instance("Broken", m)
    gb = "/Game/TheDrop/Environment/Graybridge/Textures/T_GB_Rust_"
    m = master("Steel", STEEL, {"GR": "Grime", "CT": gb + "BC", "CN": gb + "N"}, {"Rough": 0.5, "Metal": 0.0, "Dirt": 0.4, "Rust": 0.3, "Flake": 0.0}, {"Colour": (0.3, 0.3, 0.3)}, ("OutR", "OutN", "OutS", "OutM"))
    for k, (col, ro, me, di, ru, fl) in STEELS.items():
        instance(k, m, {"Rough": ro, "Metal": me, "Dirt": di, "Rust": ru, "Flake": fl}, {"Colour": col})
    m = master("Tube", TUBE, {}, {"Glow": 1.0, "Power": 26.0, "Old": 0.35}, {"Hue": (0.97, 1.0, 0.94)}, ("OutR", "OutE"))
    instance("Tube", m)
    instance("LampGreen", m, {"Old": 0.0, "Power": 2.2}, {"Hue": (0.05, 1.0, 0.28)})
    for i in range(8):
        for r in "LR":
            instance("Tube_%d%s" % (i + 1, r), m, {"Old": 0.10 + 0.9 * ((i * 7 + (r == "R") * 5) % 9) / 9.0, "Glow": 1.0})                 # full: the mission turns them down at its start
    for k in ("Props", "Signs"):
        if tex(k + "_BC") is not None:
            m = master("Baked", BAKED, {"CT": "Props_BC", "OT": "Props_ORM", "CN": "Props_N"}, {"Out": 0.6}, (), ("OutR", "OutN", "OutS", "OutM"))
            instance(k, m, {"Out": 0.25 if k == "Props" else 0.9}, (), {"CT": k + "_BC", "OT": k + "_ORM", "CN": k + "_N"})
    instance("Lime", master("Lime", LIME, {}, (), (), ("OutR", "OutS")))
    instance("Glass", master("Glass", GLASS, {}, (), (), ("OutR", "OutO"), blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
                             translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING))
    if tex("Chalk") is not None:
        instance("Chalk", master("Chalk", CHALK, {"CT": "Chalk"}, (), (), ("OutR", "OutO"), blend_mode=unreal.BlendMode.BLEND_MASKED, dither_opacity_mask=True))
    if tex("Tags") is not None:
        instance("Tags", master("Tags", TAGS, {"CT": "Tags"}, (), (), ("OutR", "OutO"), blend_mode=unreal.BlendMode.BLEND_MASKED, dither_opacity_mask=True))
    G.SLOTS.update({"Bar": "/Game/TheDrop/Materials/HC/M_HC_RebarTorn", "Rope": "/Game/TheDrop/Materials/M_TD_Rope", "Drops": "/Game/TheDrop/Weather/M_TD_RainDrips"})
