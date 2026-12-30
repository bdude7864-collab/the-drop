"""THE DROP - water that has come where it does not belong, for mission 4.5: on the white floor, down the steps, along the old street.

  q.ue("unreal/Python/td_ue_up_look.py", tag="[TD up look]", who="lead", timeout=600)

/Game/TheDrop/Props/Up45: M_Up45_Water, brown water one can see into where it is shallow (single layer water), that runs along Way and is white round Foot; its instances MI_Up45_Floor, _Street,
_Yard and _Steps. The waves lift it where it lies on a sheet of its own (SM_Up45_Sheet_*, Lift 1). M_Up45_Fall: water that falls and is as fast as it would be after so many metres; Front: nothing under it yet (world height, cm); Amount: how much of it. MI_Up45_Riser: over one step.
"""
import math
import os
import traceback

import unreal

TAG, DIR = "[TD up look]", "/Game/TheDrop/Props/Up45"
eal, mel, X = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal
tools = unreal.AssetToolsHelpers.get_asset_tools()
FLOAT1, FLOAT2, FLOAT3, FLOAT4 = (getattr(X.CustomMaterialOutputType, "CMOT_FLOAT%d" % n) for n in (1, 2, 3, 4))
MP = X.MaterialProperty

WATER = r"""
struct TDUp45
{
    // in whole numbers: a hash made of fractions differs from itself where the compiler works a cell out in two ways, and every lump gets a straight edge
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    // every octave turned against the one before it, or one sees the squares it is made of
    float2 Turn(float2 p) { return float2(0.80 * p.x - 0.60 * p.y, 0.60 * p.x + 0.80 * p.y); }
    float F(float2 p, int n)
    {
        float s = 0.0, a = 0.5, w = 0.0;
        for (int i = 0; i < n; i++) { s += a * N(p); w += a; p = Turn(p) * 2.07 + 11.3; a *= 0.5; }
        return s / w;
    }
    // metres in, metres out. Rough 0: it stands; 1: it comes through the mouth of the level
    float Swell(float2 x, float t, float r)
    {
        // the faster it is the more it is drawn out the way it runs, and the fewer lumps no bigger than a fist it has
        float fast = smoothstep(0.45, 1.0, r);
        x.x *= 1.0 - 0.62 * fast;
        float a = N(Turn(x) * 0.9 - float2(t * (0.05 + 0.9 * r), t * (0.03 - 0.5 * r))) + 0.5 * N(x * 2.1 - float2(t * (0.10 + 2.2 * r), -t * 0.08)) + (0.25 - 0.17 * fast) * N(x * float2(4.6, 5.3) + float2(-t * (0.12 + 2.4 * r), t * 0.35));
        return (a / 1.75 - 0.5) * (0.006 + 0.13 * r * r);
    }
    // short waves of eighteen lengths, sharp on top, that ride on it: their height, and how steeply they stand. Each of them pushes the shorter ones a little towards its own top;
    // px: what is no longer than that cannot be seen
    float3 Waves(float2 x, float t, float r, float px)
    {
        float2 m = x - float2(1.25 * r * t, 0.0);
        float calm = 0.40 + 1.10 * smoothstep(0.30, 0.70, F(m * float2(0.55, 0.75) + 51.0, 2)), lam = 1.25, much = 0.150 * smoothstep(0.0, 0.62, r) + 0.018;
        float3 s = 0.0;
        for (int i = 0; i < 18; i++)
        {
            if (3.0 * px > 1.25 * lam) { break; }
            float2 d = normalize(float2(cos(2.39996 * i + 0.6), 0.75 * sin(2.39996 * i + 0.6)));
            float k = 6.28318 / lam, u = k * dot(d, m) + sqrt(9.81 * k) * 0.8 * t + 1.7 * i * i, e = exp(1.6 * (sin(u) - 1.0));
            float a = much * saturate(1.25 - 3.0 * px / lam) * (i < 4 ? 1.0 : calm), g = 1.6 * e * cos(u) * a;
            s += float3(a * e / k, g * d);
            m -= d * (g * lam * 0.40);
            lam *= 0.79;
        }
        return s;
    }
};
TDUp45 W;
// metres, with x the way it runs
float2 d = normalize(Way.xy + float2(1e-5, 0.0));
float2 g = (P.xy - Foot.xy) * 0.01;
float2 x = float2(dot(g, d), dot(g, float2(-d.y, d.x)));
float r = saturate(Rough);
"""
# what the face of it does, tried out without the engine first (the same sums in numpy, a lamp at the eye)
FACE = WATER + r"""
float e = 0.018, px = 0.01 * sqrt(max(length(DDX(P.xy)) * length(DDY(P.xy)), 1e-8));
float h = W.Swell(x, T, r), hx = W.Swell(x + float2(e, 0), T, r), hy = W.Swell(x + float2(0, e), T, r);
float2 slope = float2((h - hx) / e, (h - hy) / e) - W.Waves(x, T, r, px).yz;
float away = length(g);
// rings that run out from where it comes down
float ring = Falls * exp(-away / 9.0) * 0.012;
float2 out2 = g / max(away, 0.05);
slope += float2(dot(out2, d), dot(out2, float2(-d.y, d.x))) * ring * 9.0 * cos(away * 9.0 - T * 7.5 + 2.6 * W.N(g * 0.8));
float2 back = d * slope.x + float2(-d.y, d.x) * slope.y;
// Lean: the sine of how steeply the whole of it lies, down the way it runs
float3 n = normalize(float3(back, 1.0) + float3(d * Lean, sqrt(max(0.05, 1.0 - Lean * Lean)) - 1.0));
float2 q = x - float2(T * (0.03 + 1.25 * r) * Speed, 0.0);
// it winds a little on its way, and what floats on it winds with it
float2 o = q + float2(0.70, 0.55) * (float2(W.F(q * 0.6 + 3.7, 2), W.F(q * 0.6 + 19.1, 2)) - 0.5) + 0.10 * (float2(W.N(q * 3.3 + 5.0), W.N(q * 3.3 + 23.0)) - 0.5);
o.y += 0.22 * (W.N(q * 1.2 + 61.0) - 0.5);
// single bubbles only where an eye can still tell them apart
float close = saturate((520.0 - Depth) / 380.0), near = saturate(1.0 - away / 6.0) * Falls;
float grain = lerp(0.62, 0.22 + 1.6 * W.N(W.Turn(o) * 26.0) * W.N(o * 47.0 + 3.0), close);
// rafts of foam, drawn out the way it runs and full of holes
float cells = W.F(o * float2(4.5, 7.5), 3), web = 1.0 - abs(2.0 * W.F(o * float2(2.6, 5.2) + 9.0, 4) - 1.0), raft = W.F(o * float2(0.42, 1.25) + 31.0, 4);
float foam = smoothstep(0.55 - 0.05 * r - 0.42 * near, 0.80 - 0.05 * r - 0.25 * near, raft) * (0.30 * smoothstep(0.35, 0.62, cells) + 0.75 * smoothstep(0.70, 0.95, web)) * grain;
// threads of it between them, a finger wide, none longer than a stride and all of them broken
float thread = W.F(o * float2(1.3, 27.0) + 7.0, 3), breaks = smoothstep(0.46, 0.68, W.F(o * float2(2.6, 4.4) + 40.0, 3));
foam = max(foam, White * smoothstep(0.57, 0.76, thread) * breaks * (0.10 + 0.90 * smoothstep(0.34, 0.66, W.F(o * float2(15.0, 64.0) + 5.0, 2))) * grain * 1.1);
// and where it breaks: on top of the steepest of it, trailing behind
float top = h / (0.006 + 0.13 * r * r) + 0.5;
foam = max(foam, White * smoothstep(0.55, 1.0, r) * smoothstep(0.50, 0.78, top + 0.55 * (cells - 0.5)) * (0.25 + 0.75 * smoothstep(0.45, 0.90, web)) * (0.35 + 0.95 * grain));
if (Deep > 0.01)
{
    // down a flight of steps: it boils where it comes down from the one above, and runs clear to the next edge
    float s = (x.x - From) / Deep;
    float below = frac(s) * Deep;
    float lump = W.F(float2(x.y * 7.0, floor(s) * 7.31 + T * 2.3), 3);
    float boil = exp(-below / (0.015 + 0.115 * lump * lump * 2.0)) * smoothstep(0.30, 0.62, 0.55 * lump + 0.45 * W.N(float2(x.y * 38.0 + floor(s) * 3.7, below * 34.0 - T * 9.0)));
    foam = max(foam * 0.8, White * boil * (0.50 + 0.50 * lerp(0.5, W.N(float2(x.y * 120.0, below * 90.0 - T * 21.0)), close)));
}
// what looks away from the eye lies behind what looks at it
n = normalize(n + V * max(0.0, 0.14 - dot(n, V)));
return float4(n * 0.5 + 0.5, saturate(foam));
"""
MURK = WATER + r"""
// the mud in water that stands or creeps is not stirred in evenly: clouds of it, drawn out along the way it runs. A flood is one brown
float2 q = x - float2(T * (0.03 + 1.1 * r) * Speed, 0.0);
float cloud = 0.62 * W.F(q * float2(0.55, 1.5) + 3.0, 3) + 0.38 * W.F(q * float2(1.9, 4.6) + 11.0, 3);
return Murk * (1.0 + lerp(1.0, 0.36, smoothstep(0.08, 0.45, r)) * (1.2 * smoothstep(0.30, 0.68, cloud) - 0.75));
"""
LITTER = WATER + r"""
// what it has picked up on its way: straw, twigs, crumbs of bark. How much of this spot one of them covers, and which it is
float2 q = x - float2(T * (0.03 + 1.25 * r) * Speed, 0.0), best = 0.0;
float px = max(0.01 * sqrt(length(DDX(P.xy)) * length(DDY(P.xy))), 1e-4);
for (int k = 0; k < 2; k++)
{
    float c = k == 0 ? 0.50 : 0.19;
    float2 u = (k == 0 ? q : W.Turn(q)) / c, i = floor(u);
    if (W.H(i + float2(71 + 100 * k, 0)) < (k == 0 ? 0.36 : 0.40) * Litter)
    {
        float2 f = (u - i - 0.25 - 0.5 * float2(W.H(i + float2(5, 3 + k)), W.H(i + float2(9, 13 + k)))) * c;
        float an = 6.2832 * W.H(i + float2(17, k)) + 0.4 * sin(0.7 * T + 20.0 * W.H(i + float2(2, 0)));
        float2 v = float2(cos(an) * f.x + sin(an) * f.y, cos(an) * f.y - sin(an) * f.x);
        float s = W.H(i + float2(41, 0)), w = W.H(i + float2(57, 0)), ln = k == 0 ? 0.025 + 0.075 * s * s : 0.006 + 0.016 * s, wd = k == 0 ? 0.0022 + 0.0075 * w * w : 0.003 + 0.005 * w;
        v.y += (W.H(i + float2(31, 0)) - 0.5) * 5.0 * v.x * v.x;
        float off = length(float2(max(abs(v.x) - ln, 0.0), v.y)) - wd * (1.0 - 0.6 * saturate(abs(v.x) / ln)), m = saturate(0.5 - off / px) * saturate(2.2 * wd / px);
        if (m > best.x) { best = float2(m, W.H(i + float2(83, 0))); }
    }
}
return best;
"""
COLOUR = r"""
float3 wood = Lit.y < 0.62 ? float3(0.034, 0.023, 0.014) : Lit.y < 0.93 ? float3(0.20, 0.155, 0.085) : float3(0.42, 0.41, 0.37);
// The light goes in, is thrown about by the mud and comes out again: no wave throws a shade on that (what is left of it here is for the eye), and the flatter one looks at it the less goes in and comes
// out. Shaded like something solid it was a desert of pale dunes.
float3 lies = float3(normalize(Way.xy + float2(1e-5, 0.0)) * Lean, sqrt(max(0.05, 1.0 - Lean * Lean)));
float up = saturate(dot(lies, V)), get = 0.98 * (1.0 - pow(1.0 - up, 5.0)), on = max(Foam, Lit.x);
float even = min(0.62 * (up + 0.10) / (saturate(dot(N, V)) + 0.10) + 0.38, 3.0);
return lerp(lerp(Brown.rgb, Froth.rgb, Foam), wood, Lit.x) * even * lerp(get * get, 1.0, on);
"""
# only a sheet with corners enough (SM_Up45_Sheet_*) may be lifted: a plane has four, and would rock
LIFT = WATER + r"""
return float3(0.0, 0.0, Lift > 0.0 ? 100.0 * Lift * (W.Swell(x, T, r) + W.Waves(x, T, r, 0.22).x) : 0.0);
"""
FALL = r"""
struct TDFall45
{
    // in whole numbers: the compiler may work out (i + 1) * k in one cell another way than i * k in the next, and a hash made of fractions then differs from itself: every lump had a straight edge
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
    // one lump of water after another in each lane: dense and round in front, drawn out behind into spray
    float Lumps(float2 q, float Few)
    {
        float Sum = 0.0, C0 = floor(q.x);
        for (int k = -1; k <= 1; k++)
        {
            float c = C0 + k, y = q.y + H(float2(c, 3.1)) * 7.3, j = floor(y), v = y - j, r = H(float2(c + 11.0, j));
            float x = q.x - c - 0.5 - 0.9 * (H(float2(j + 5.0, c)) - 0.5) + (0.10 + 0.55 * v) * (N(float2(q.x * 1.7 + j * 3.0, y * 7.0)) - 0.5);
            float w = lerp(0.13, 0.46, sqrt(v));
            Sum += smoothstep(Few, Few + 0.25, r) * smoothstep(0.0, 0.10 + 0.10 * r, v) * (1.0 - smoothstep(0.45, 1.0, v)) * exp(-1.7 * v) * exp(-x * x / (w * w * 0.4)) * (0.5 + 0.8 * r);
        }
        return Sum;
    }
};
TDFall45 F;
// how long the water that is here has been falling: under 41 m it is no longer getting faster
float Down = max(0.0, (Top - P.z) * 0.01);
float Age = Down < 41.2 ? sqrt(Down / 4.9) : 2.9 + (Down - 41.2) / 28.4;
float Left = Steady > 0.0 ? T + P.z * 0.01 / Steady : T - Age;
float Wide = 1.0 + 0.030 * Down, Root = sqrt(Wide);
bool Strip = Span > 0.0;                // a strip that always faces the eye: across it goes by its own width, and it opens as it falls
float Across = Strip ? (UV.x - 0.5) * Span + Seed * 311.0 : dot(P.xy, float2(0.83, 0.56));
Across += 7.0 * Wide * (F.N(float2(Across * 0.010 / Wide, Left * 0.7)) - 0.5);
// what left the sill together arrives together: heavy moments and thin ones
float Gust = 0.6 * F.N(float2(Across * 0.030 / Wide, Left * 1.3)) + 0.4 * F.N(float2(Across * 0.085 / Wide + 4.0, Left * 2.9));
// lumps like comets, big ones and what they shed; the drops are as long as an eye draws them out, at the top it is still one sheet
float Big = F.Lumps(float2(Across / (32.0 * Root), Left * 3.0), 0.30), Mid = F.Lumps(float2(Across / (13.0 * Root) + 31.0, Left * 7.5), 0.22), Small = F.Lumps(float2(Across / (6.0 * Root) + 77.0, Left * 17.0), 0.18);
float Fine = 0.5 * F.N(float2(Across * 0.35, Left * 36.0)) + 0.5 * F.N(float2(Across * 0.9 + 9.0, Left * 72.0));
float Edge = UV.x * 2.0 - 1.0;
// the strip is WIDER times as wide as the body of the water: the rest is for the drops that have come off it
if (Strip) { Edge = WIDER * Edge / lerp(0.45, 1.0, saturate(Down / 50.0)) + 0.70 * (F.N(float2(Left * 2.3, Seed * 3.7)) - 0.5) + 0.60 * (F.N(float2(Left * 9.0, Seed * 5.1 + Edge * 1.5)) - 0.5); }
float Mask = pow(saturate(1.0 - Edge * Edge), 1.5);
float Loose = (0.05 * Gust + 0.95 * Big + 0.80 * Mid + 0.55 * Small) * (0.20 + 1.6 * Fine) * (0.35 + 1.3 * Gust);
float Thick = lerp(Loose, (0.5 + 0.9 * Fine) * (0.5 + 0.9 * Gust), exp(-Down / 6.0)) * Mask * lerp(0.5, 2.0, saturate(Amount));
if (Strip)
{
    // single drops far out on both sides, more of them the longer it has been falling
    float Stray = 0.55 * F.Lumps(float2(Across / (9.0 * Root) + 131.0, Left * 11.0), 0.62) + 0.50 * F.Lumps(float2(Across / (4.5 * Root) + 177.0, Left * 23.0), 0.70);
    Thick += 0.8 * Stray * (0.20 + 1.6 * Fine) * exp(-1.1 * Edge * Edge) * saturate(Down / 25.0) * lerp(0.5, 1.5, saturate(Amount));
    // over the sill it is as clear as glass, and it turns white only as it breaks up
    Thick *= lerp(0.05, 1.0, smoothstep(0.5, 20.0, Down));
    Thick *= smoothstep(0.0, 0.14, min(UV.x, 1.0 - UV.x)) * smoothstep(-130.0, 260.0, Top - P.z) * smoothstep(0.0, 130.0, P.z - Foot);       // out of the dark at the sill, and into its own spray at the foot
}
return P.z < Front + 160.0 * F.N(float2(Across * 0.05, 3.0)) ? 0.0 : 1.0 - exp(-Thick);
""".replace("WIDER", "1.7")          # td_ue_up_falls.py and td_ue_up_floor.py make the strips so much wider


def fresh(name):
    path = DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        # one call does not always take all of them, and a second output for the water's body is one too many
        for _ in range(6):
            left = mel.get_num_material_expressions(m)
            if left == 0:
                break
            mel.delete_all_material_expressions(m)
        if mel.get_num_material_expressions(m) > 0:
            raise RuntimeError("%s keeps %d of its nodes" % (name, mel.get_num_material_expressions(m)))
        return m
    return tools.create_asset(name, DIR, X.Material, X.MaterialFactoryNew())


def maker(m):
    def ex(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def number(name, value, y):
        return ex(X.MaterialExpressionScalarParameter, -1500, y, parameter_name=name, default_value=value)

    def vector(name, value, y):
        return ex(X.MaterialExpressionVectorParameter, -1500, y, parameter_name=name, default_value=X.LinearColor(*value))

    def custom(code, out, x, y, inputs):
        n = ex(X.MaterialExpressionCustom, x, y, code=code, output_type=out, description="TD up")
        ways = []
        for k in inputs:
            i = X.CustomInput()
            i.set_editor_property("input_name", k)
            ways.append(i)
        n.set_editor_property("inputs", ways)
        for k, src in inputs.items():
            if not mel.connect_material_expressions(src, "", n, k):
                raise RuntimeError("input " + k)
        return n

    def out(src, prop):
        if not mel.connect_material_property(src, "", prop):
            raise RuntimeError("output %s" % prop)

    def blend(a, b, by, y, prop):
        colour = isinstance(a, tuple)
        cls = X.MaterialExpressionConstant3Vector if colour else X.MaterialExpressionConstant
        kw = (lambda c: dict(constant=X.LinearColor(c[0], c[1], c[2], 1.0))) if colour else (lambda c: dict(r=c))
        p, q, n = ex(cls, -520, y, **kw(a)), ex(cls, -520, y + 80, **kw(b)), ex(X.MaterialExpressionLinearInterpolate, -280, y)
        for src, pin in ((p, "A"), (q, "B"), (by, "Alpha")):
            mel.connect_material_expressions(src, "", n, pin)
        out(n, prop)
    return ex, number, vector, custom, out, blend


def water():
    m = fresh("M_Up45_Water")
    for k, v in dict(blend_mode=X.BlendMode.BLEND_OPAQUE, shading_model=X.MaterialShadingModel.MSM_SINGLE_LAYER_WATER, tangent_space_normal=False, two_sided=False, has_pixel_animation=True).items():
        m.set_editor_property(k, v)
    ex, number, vector, custom, out, blend = maker(m)
    # where a corner would be if nothing lifted it: the waves are worked out there
    still = ex(X.MaterialExpressionWorldPosition, -1900, 0, world_position_shader_offset=X.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    clock, depth = ex(X.MaterialExpressionTime, -1900, 100), ex(X.MaterialExpressionPixelDepth, -1900, 180)
    runs = {"P": still, "T": clock, "Rough": number("Rough", 0.12, 200), "Way": vector("Way", (1.0, 0.0, 0.0, 0.0), 520), "Foot": vector("Foot", (0.0, 0.0, 0.0, 0.0), 680)}
    speed = number("Speed", 1.0, 360)
    lean, eye = number("Lean", 0.0, 1180), ex(X.MaterialExpressionCameraVectorWS, -1900, 260)
    face = custom(FACE, FLOAT4, -1000, 0, dict(runs, V=eye, White=number("White", 0.0, 280), Speed=speed, Falls=number("Falls", 0.0, 440), Deep=number("Deep", 0.0, 840), From=number("From", 0.0, 920), Depth=depth, Lean=lean))
    rgb, foam = ex(X.MaterialExpressionComponentMask, -760, -60, r=True, g=True, b=True, a=False), ex(X.MaterialExpressionComponentMask, -760, 100, r=False, g=False, b=False, a=True)
    for n in (rgb, foam):
        mel.connect_material_expressions(face, "", n, "")
    two, one = ex(X.MaterialExpressionMultiply, -600, -60, const_b=2.0), ex(X.MaterialExpressionSubtract, -460, -60, const_b=1.0)
    mel.connect_material_expressions(rgb, "", two, "A")
    mel.connect_material_expressions(two, "", one, "A")
    out(one, MP.MP_NORMAL)
    lit = custom(LITTER, FLOAT2, -1000, 260, dict(runs, Speed=speed, Litter=number("Litter", 0.0, 1260)))
    covers, cover = ex(X.MaterialExpressionComponentMask, -760, 260, r=True, g=False, b=False, a=False), ex(X.MaterialExpressionMax, -600, 260)
    mel.connect_material_expressions(lit, "", covers, "")
    mel.connect_material_expressions(foam, "", cover, "A")
    mel.connect_material_expressions(covers, "", cover, "B")
    # a lamp does not light the inside of this kind of water, only its face: Murk is how much of the mud in it the lamp finds. Brown is as dark as a river after rain is, foam five times as light
    out(custom(COLOUR, FLOAT3, -500, 200, {"Foam": foam, "Lit": lit, "N": one, "V": eye, "Way": runs["Way"], "Lean": lean, "Brown": vector("Brown", (0.021, 0.0142, 0.0082, 1.0), 1340),
                                         "Froth": vector("Froth", (0.112, 0.099, 0.079, 1.0), 1420)}), MP.MP_BASE_COLOR)
    blend(0.06, 0.62, cover, 400, MP.MP_ROUGHNESS)
    blend(0.255, 0.20, cover, 560, MP.MP_SPECULAR)
    much = ex(X.MaterialExpressionLinearInterpolate, -280, 640, const_b=1.0)
    mel.connect_material_expressions(custom(MURK, FLOAT1, -1000, 700, dict(runs, Speed=speed, Murk=number("Murk", 0.1, 1100))), "", much, "A")
    mel.connect_material_expressions(cover, "", much, "Alpha")
    out(much, MP.MP_OPACITY)
    out(custom(LIFT, FLOAT3, -1000, 1000, dict(runs, Lift=number("Lift", 0.0, 1500))), MP.MP_WORLD_POSITION_OFFSET)
    body = ex(X.MaterialExpressionSingleLayerWaterMaterialOutput, 0, 500)
    # what a river that has been through a town does to light, per centimetre
    for pin, c in (("Scattering Coefficients", (0.0085, 0.0058, 0.0032)), ("Absorption Coefficients", (0.012, 0.026, 0.058))):
        k = ex(X.MaterialExpressionConstant3Vector, -280, 720, constant=X.LinearColor(c[0], c[1], c[2], 1.0))
        if not mel.connect_material_expressions(k, "", body, pin):
            names = list(mel.get_material_expression_input_names(body))
            pin2 = next((n for n in names if n.replace(" ", "").lower().startswith(pin.replace(" ", "").lower()[:10])), None)
            if pin2 is None or not mel.connect_material_expressions(k, "", body, pin2):
                raise RuntimeError("the water's body: %s of %s" % (pin, names))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def sheets():
    """One metre by one, with corners enough to be lifted by waves at the size they are laid out in: td_ue_up_street.py stretches them."""
    for name, across, along in (("Street", 350, 64), ("Yard", 130, 147), ("Gulp", 14, 96)):
        path = "%s/SM_Up45_Sheet_%s" % (DIR, name)
        s = eal.load_asset(path) if eal.does_asset_exist(path) else eal.duplicate_asset("/Engine/BasicShapes/Plane", path)
        d = unreal.DynamicMesh()
        unreal.GeometryScript_Primitives.append_rectangle_xy(d, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 100.0, 100.0, across, along)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(d, s, unreal.GeometryScriptCopyMeshToAssetOptions(enable_recompute_normals=False, enable_recompute_tangents=False, replace_materials=False, emit_transaction=False),
                                                                  unreal.GeometryScriptMeshWriteLOD(write_hi_res_source=False, lod_index=0))
        for k in ("positive_bounds_extension", "negative_bounds_extension"):
            s.set_editor_property(k, unreal.Vector(0.0, 0.0, 30.0))
        b = s.get_bounding_box()
        unreal.log("%s sheet %s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f), saved %s" % (TAG, name, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, eal.save_loaded_asset(s, False)))


def fall():
    m = fresh("M_Up45_Fall")
    # lit where the lamp meets it, and let through everywhere else: covering a share of the pixels looked like cloth
    for k, v in dict(blend_mode=X.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=X.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=True, has_pixel_animation=True, dithered_lod_transition=False).items():
        m.set_editor_property(k, v)
    ex, number, vector, custom, out, blend = maker(m)
    n = custom(FALL, FLOAT1, -900, 0, {"P": ex(X.MaterialExpressionWorldPosition, -1500, 0), "T": ex(X.MaterialExpressionTime, -1500, 100), "UV": ex(X.MaterialExpressionTextureCoordinate, -1500, 180), "Amount": number("Amount", 0.6, 260),
                                       "Front": number("Front", -1.0e7, 340), "Top": number("Top", -30100.0, 420), "Steady": number("Steady", 0.0, 500),
                                       "Span": number("Span", 0.0, 580), "Seed": number("Seed", 0.0, 660), "Foot": number("Foot", -1.0e7, 740)})
    out(n, MP.MP_OPACITY)
    # strips that turn round their own middle line towards the eye: sheets that stand across each other show where they meet
    here = ex(X.MaterialExpressionLocalPosition, -2100, 900)
    far = ex(X.MaterialExpressionTransform, -1700, 900, transform_source_type=X.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=X.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    flat = custom("return float3(L.x, 0.0, 0.0);", X.CustomMaterialOutputType.CMOT_FLOAT3, -1900, 900, {"L": here})
    if not mel.connect_material_expressions(flat, "", far, ""):
        raise RuntimeError("the way out from the middle line")
    face = custom("""float2 d = normalize(P.xy - S.xy + float2(1e-3, 0.0));
return (float3(-d.y, d.x, 0.0) * length(S) * (L.x < 0.0 ? -1.0 : 1.0) - S) * (Span > 0.0 ? 1.0 : 0.0);""", X.CustomMaterialOutputType.CMOT_FLOAT3, -900, 900,
                  {"P": ex(X.MaterialExpressionWorldPosition, -1500, 1000, world_position_shader_offset=X.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), "S": far, "L": here, "Span": number("Span", 0.0, 1100)})
    out(face, MP.MP_WORLD_POSITION_OFFSET)
    out(ex(X.MaterialExpressionConstant3Vector, -360, -200, constant=X.LinearColor(0.42, 0.37, 0.30, 1.0)), MP.MP_BASE_COLOR)
    # spray throws light back at whoever holds the lamp, whichever way the sheet stands
    m.set_editor_property("tangent_space_normal", False)
    out(ex(X.MaterialExpressionCameraVectorWS, -360, -320), MP.MP_NORMAL)
    for v, prop, y in ((0.90, MP.MP_ROUGHNESS, 120), (0.10, MP.MP_SPECULAR, 200)):
        out(ex(X.MaterialExpressionConstant, -360, y, r=v), prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def child(name, of, numbers, vectors=None):
    path = DIR + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, DIR, X.MaterialInstanceConstant, X.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, of)
    for k, v in numbers.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, X.LinearColor(*v))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)


def main():
    w, f = water(), fall() if "fall" in os.environ.get("TD_LOOK", "fall") else eal.load_asset(DIR + "/M_Up45_Fall")
    sheets()
    along = (math.cos(math.radians(-54.0)), math.sin(math.radians(-54.0)))
    down = (along[1], -along[0])                                        # away from the street, towards the yard
    zero = (7279.114, -1661.463, -10690.135)
    # the foot of the fall in the great room: metres (3.2, -3.4) of a frame whose origin is the world's
    child("MI_Up45_Floor", w, dict(Murk=0.10, Rough=0.06, White=0.0, Speed=0.4, Falls=0.8), dict(Way=(0.6, 0.8, 0.0, 0.0), Foot=(320.0, -340.0, 0.0, 0.0), Brown=(0.100, 0.076, 0.051, 1.0), Froth=(0.34, 0.31, 0.26, 1.0)))
    child("MI_Up45_Street", w, dict(Murk=0.95, Rough=0.55, White=0.36, Speed=1.0, Falls=0.0, Litter=1.0, Lift=1.0), dict(Way=(along[0], along[1], 0.0, 0.0), Foot=(zero[0], zero[1], 0.0, 0.0)))
    mouth = [zero[i] + along[i] * 2615.0 + down[i] * 1540.0 for i in (0, 1)]
    child("MI_Up45_Yard", w, dict(Murk=0.75, Rough=0.16, White=0.12, Speed=0.8, Falls=0.8, Litter=0.7, Lift=1.0), dict(Way=(down[0], down[1], 0.0, 0.0), Foot=(mouth[0], mouth[1], 0.0, 0.0)))
    child("MI_Up45_Steps", w, dict(Murk=0.60, Rough=0.75, White=0.70, Litter=0.3, Speed=1.1, Falls=0.0, Deep=(15.4 - 8.4) / 24.0, From=8.4 - 15.4), dict(Way=(down[0], down[1], 0.0, 0.0), Foot=(mouth[0], mouth[1], 0.0, 0.0)))
    # the gulp that comes down the steps: brown, steep, and white on top where it breaks
    child("MI_Up45_Gulp", w, dict(Murk=0.95, Rough=1.0, White=1.0, Speed=1.5, Falls=0.0, Lean=0.549, Litter=0.5, Lift=1.0), dict(Way=(down[0], down[1], 0.0, 0.0), Foot=(mouth[0], mouth[1], 0.0, 0.0)))
    child("MI_Up45_Riser", f, dict(Amount=0.3, Steady=2.2))
    child("MI_Up45_Fall", f, dict(Amount=0.3, Steady=0.0, Top=-30130.0))
    for i, wide in enumerate((255.0, 374.0, 493.0)):
        child("MI_Up45_Fall_%d" % i, f, dict(Amount=0.3, Steady=0.0, Top=-30130.0, Span=wide, Seed=1.0 + i, Foot=-43980.0))
    unreal.log("%s made: water, fall, 10 instances" % TAG)


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
unreal.SystemLibrary.quit_editor()
