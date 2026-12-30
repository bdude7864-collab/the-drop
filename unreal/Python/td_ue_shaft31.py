"""THE DROP - brings the ventilation shaft of mission 3.1 into the project: export/shaft31 (blender/shaft31/td_shaft31.py) -> /Game/TheDrop/Props/Shaft31.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_shaft31.py", "[TD shaft31]", who, {"TD_ONLY": "Master,Lining,Upper"})

TD_ONLY picks by the beginning of the name: Master (the painted bricks, M_Shaft31_Brick, M_Shaft31_Rock), Set (the baked sets of timber and iron, M_Shaft31_Baked), Lining, Upper, Refuge, Lower, Landing, Bunton, Ladder, Board, Soot, Stud.
A seen piece carries its _Walk shape as complex collision, the beams simple boxes. All pieces of the shaft stand at one place: the middle of its mouth on the crypt floor; the beams have their origin in their middle.
"""
import os
import re
import traceback

import unreal

TAG = "[TD shaft31]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "shaft31"), "/Game/TheDrop/Props/Shaft31"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
HOLE, U24, MUD = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_", "/Game/TheDrop/Props/Under24/Textures/T_Under24_", "/Game/TheDrop/Props/River27/Textures/T_River27_Mud"
LIME_MEAN, GRIT_MEAN = 0.3377, 0.2057                                   # how bright those two tiles are on the average, linear
WALKED = ("Lining", "Upper", "Refuge", "Lower", "Landing")
PIECES = WALKED + tuple("Bunton_" + k for k in "ABCDEF") + ("Ladder", "Board", "Soot", "Stud")
SLOTS = {"Brick": "M_Shaft31_Brick", "Rock": "M_Shaft31_Rock"}           # everything else: MI_Shaft31_<slot>, a baked set
SETS = {"Beam": TEX + "/T_Shaft31_Beam_", "Pit": TEX + "/T_Shaft31_Pit_", "Board": TEX + "/T_Shaft31_Board_", "Rails": "/Game/TheDrop/Props/Under26/Textures/T_Under26_Rails_"}
WHOLE = [((-10, -133, -8), (10, 133, 8))]
# what stops a body, cm: the lowest and the highest corner of each box
BOXES = {"Bunton_A": WHOLE, "Bunton_B": [((-10, -133, -9), (10, 133, 8))], "Bunton_C": [((-10, -133, -10), (10, -60, 8)), ((-10, -60, -18), (10, 60, 1)), ((-10, 60, -10), (10, 133, 8))],
         "Bunton_D": [((-10, -133, -9), (10, 21, 8)), ((-10, 103, -8), (10, 133, 8))], "Bunton_E": [((-10, -133, -8), (10, -88, 8)), ((-10, 103, -8), (10, 133, 8))],
         "Bunton_F": [((-10, -133, -8), (10, -103, 8)), ((-10, 77, -8), (10, 133, 8))], "Board": [((-2, -58, -30), (2, 58, 30))]}
OPEN = ("Soot", "Stud")                                                 # nobody bumps into them
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def wanted(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_error("%s %s.%s: %s" % (TAG, o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


SHELL = """
// one tile laid from the three sides: rg its relief, ba what else it says
struct TDShell
{
    float3 N, W, P, PX, PY; SamplerState S;
    void Side(Texture2D T, float2 uv, float2 dx, float2 dy, float3 A, float3 B, float w, inout float2 Q, inout float3 G)
    {
        [branch] if (w > 0.015)
        {
            float4 q = T.SampleGrad(S, uv, dx, dy);
            float2 n = q.xy * 2.0 - 1.0;
            n /= max(sqrt(saturate(1.0 - dot(n, n))), 0.25);
            G += w * (A * n.x + B * n.y);
            Q += w * q.zw;
        }
    }
    void Lay(Texture2D T, float cm, float2 shift, float turn, out float2 Q, out float3 G)
    {
        Q = 0; G = 0;
        float3 p = P / cm, dx = PX / cm, dy = PY / cm;
        float sx = (N.x < 0 ? -1.0 : 1.0) * turn, sy = (N.y < 0 ? 1.0 : -1.0) * turn;
        Side(T, float2(sx * p.y, -p.z) + shift, float2(sx * dx.y, -dx.z), float2(sx * dy.y, -dy.z), float3(0, sx, 0), float3(0, 0, -1), W.x, Q, G);
        Side(T, float2(sy * p.x + 0.37, -p.z) + shift, float2(sy * dx.x, -dx.z), float2(sy * dy.x, -dy.z), float3(sy, 0, 0), float3(0, 0, -1), W.y, Q, G);
        Side(T, float2(turn * p.x, p.y) + shift.yx, float2(turn * dx.x, dx.y), float2(turn * dy.x, dy.y), float3(turn, 0, 0), float3(0, 1, 0), W.z, Q, G);
    }
};
H.Shift = 0;
OutMetal = 0.0;
TDShell L;
L.N = H.N; L.W = H.W; L.P = P; L.PX = PX; L.PY = PY; L.S = H.S;
// where a place lies: round the shaft (0 to 1 from the east over the south) and along it (cm; on a floor the way from the axis counts too), and what both do from pixel to pixel
float2 r_ = float2(P.x + 0.012 * P.z, P.y), rx_ = float2(PX.x + 0.012 * PX.z, PX.y), ry_ = float2(PY.x + 0.012 * PY.z, PY.y);
float rr_ = max(dot(r_, r_), 1.0), rl_ = sqrt(rr_);
float2 u_ = float2(atan2(r_.y, r_.x) / 6.2831853, P.z + rl_), ux_ = float2((r_.x * rx_.y - r_.y * rx_.x) / (rr_ * 6.2831853), PX.z + dot(r_, rx_) / rl_), uy_ = float2((r_.x * ry_.y - r_.y * ry_.x) / (rr_ * 6.2831853), PY.z + dot(r_, ry_) / rl_);
if (FLAT)                                                            // away from the shaft and on iron it goes by the side that a place shows
{
    float3 an_ = abs(N);
    int a_ = an_.z > 0.7 ? 2 : an_.x > an_.y ? 0 : 1;
    u_ = a_ == 2 ? float2(P.x / 785.0, P.y) : a_ == 0 ? float2(P.y / 785.0, P.z) : float2(P.x / 785.0, P.z);
    ux_ = a_ == 2 ? float2(PX.x / 785.0, PX.y) : a_ == 0 ? float2(PX.y / 785.0, PX.z) : float2(PX.x / 785.0, PX.z);
    uy_ = a_ == 2 ? float2(PY.x / 785.0, PY.y) : a_ == 0 ? float2(PY.y / 785.0, PY.z) : float2(PY.x / 785.0, PY.z);
}
#define ROUND2(k, cm, o, o2) TMud.SampleGrad(H.S, float2(u_.x * (k) + (o), u_.y / (cm) + (o2)), float2(ux_.x * (k), ux_.y / (cm)), float2(uy_.x * (k), uy_.y / (cm)))
#define ROUND(k, cm, o) ROUND2(k, cm, o, 0.0)
"""

BRICK = """
float kind = UV1.x, tone = UV1.y, proud = UV2.x, cav = VC.r, z = P.z;
int k_ = (int)floor(kind + 0.5);                                     // 1 brick, 2 mortar, 3 dressed stone, 4 iron, 5 root, 6 black water, 7 soot by itself, 8 steel
float n1 = ROUND(2.0, 361.0, 0.0).a, n2 = ROUND(7.0, 103.0, 0.31).a, n3 = ROUND(29.0, 25.0, 0.17).a, s1 = ROUND(5.0, 2300.0, 0.40).a, s2 = ROUND2(13.0, 900.0, 0.7, 0.3).a;
float close = saturate(1.0 - (Dist - 60.0) / 240.0);
float4 c, q; float3 g, gg, mg, G; float2 Qm;
H.Ground(TGriC, TGriN, 40.0, c, q, gg);
float grit = c.g / GritMean;
L.Lay(TMud, 60.0, 0.0, 1.0, Qm, mg);
float3 col; float rough, ao = 1.0, h = Qm.x;
[branch] if (k_ == 1)
{
    // its own picture: 0.05 cm to a pixel, so that the steps of the picture follow from those of the place
    float s_ = max(length(PX), length(PY)) / 204.8;
    c = TBrC.SampleGrad(H.S, UV0, float2(s_, 0.0), float2(0.0, s_));
    q = TBrN.SampleGrad(H.S, UV0, float2(s_, 0.0), float2(0.0, s_));
    float2 n = q.xy * 2.0 - 1.0;
    n /= max(sqrt(saturate(1.0 - dot(n, n))), 0.25);
    float3 Nw = normalize(float3(-r_, 0.0));
    G = float3(Nw.y, -Nw.x, 0.0) * n.x - float3(0.0, 0.0, 1.0) * n.y + gg * close * 0.55;
    col = lerp(dot(c.rgb, 0.3333), c.rgb, 0.86) * (0.52 + 0.36 * tone) * lerp(1.0, 0.62 + 0.38 * grit, close * 0.7);
    rough = q.z; ao = q.w; h = c.a;
}
else if (k_ == 2) { col = float3(0.150, 0.130, 0.098) * (0.45 + 0.55 * grit) * (0.75 + 0.5 * Qm.x); G = mg * 1.6 + gg; rough = 0.93; }
else if (k_ == 3)
{
    float3 g2;
    H.Ground(TLimC, TLimN, 300.0, c, q, g);
    float lum = clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.5, 1.6);
    H.Shift = float2(0.30, 0.70);
    H.Ground(TLimC, TLimN, 90.0, c, q, g2);
    H.Shift = 0;
    col = float3(0.235, 0.212, 0.165) * lum * (0.6 + 0.4 * grit); G = g + g2 * 0.7 + gg * 0.6; rough = 0.88;
}
else if (k_ == 4) { col = lerp(float3(0.040, 0.020, 0.011), float3(0.150, 0.060, 0.021), smoothstep(0.45, 0.80, 0.6 * n3 + 0.4 * n2)) * (0.5 + 0.5 * grit); G = mg + gg * 1.1; rough = 0.82; }
else if (k_ == 8) { col = float3(0.400, 0.390, 0.370) * (0.55 + 0.45 * grit); G = gg * 0.12; rough = 0.40 + 0.15 * grit; }
else { col = float3(0.040, 0.028, 0.018) * (0.6 + 0.4 * grit) * (0.7 + 0.6 * tone); G = gg * 0.6; rough = 0.85; }
// soot of a hundred years: matt and black; it came off where something rubbed, where water ran and where a brick lost its skin
float s = Soot + 1.00 * (n1 - 0.62) + 0.85 * (n2 - 0.62) + 0.45 * (n3 - 0.62) - 0.45 * proud - 0.50 * smoothstep(0.72, 0.88, s1) + 0.35 * (1.0 - cav) - 0.45 * (h - 0.5);
s += k_ == 1 ? 0.26 * (tone - 0.5) : k_ == 5 ? -0.50 : k_ == 4 ? -0.26 : k_ == 3 ? -0.25 * smoothstep(-40.0, 0.0, z) : k_ == 7 ? 1.0 : k_ == 8 ? -0.60 : 0.0;
float cover = smoothstep(0.38, 0.74, s), thick = smoothstep(0.75, 1.15, s);
col = lerp(col, float3(0.0135, 0.0122, 0.0110) * (0.55 + 0.45 * grit) * (1.25 - 0.5 * thick), cover * 0.965);
G = G * (1.0 - 0.45 * thick) + mg * (0.35 * thick);
rough = lerp(rough, 0.96, cover);
// lime that came through with the water, and the water itself
float salt = smoothstep(0.80, 0.95, s2 + 0.40 * (n2 - 0.62) + 0.30 * (n3 - 0.62)) * smoothstep(0.60, 0.80, n1);
col = lerp(col, float3(0.170, 0.156, 0.128) * (0.6 + 0.4 * grit), salt * 0.45 * (0.4 + 0.6 * h));
float wet = smoothstep(0.72, 0.86, s1 + 0.18 * (n2 - 0.62));
col *= lerp(1.0, 0.55, wet);
rough = lerp(rough, 0.40, wet);
OutSpec = lerp(0.22, 0.42, wet) * saturate(ao * 1.4 - 0.2);
OutMetal = k_ == 8 ? 1.0 - cover : 0.0;
OutAO = saturate(ao * lerp(0.35, 1.0, smoothstep(0.05, 0.70, cav)));
OutRough = clamp(rough, 0.08, 1.0);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G * lerp(1.0, 0.7, wet));
[branch] if (k_ == 6)
{
    // black water: still, with dust and a few flakes of soot swimming on it
    float swims = smoothstep(0.70, 0.92, Qm.x + 0.30 * (grit - 1.0));
    OutRough = lerp(0.06, 0.70, swims);
    OutSpec = lerp(0.50, 0.25, swims);
    OutAO = 1.0;
    OutNormal = normalize(H.N + float3(mg.xy * 0.035, 0.0));
    return lerp(float3(0.0030, 0.0028, 0.0024), float3(0.030, 0.026, 0.021), swims);
}
return max(col * Tone, 0.0015);
"""


# seams of ironstone: how high their middle lies, how thick they are (m); the same list as in td_shaft31.py
SEAMS = [(-16.20, 0.36), (-22.90, 0.22), (-29.40, 0.45), (-36.70, 0.18), (-41.20, 0.30), (-47.70, 0.65), (-53.30, 0.20), (-58.80, 0.35), (-65.10, 0.25), (-70.60, 0.40), (-77.30, 0.20), (-83.40, 0.50), (-90.20, 0.22),
         (-96.80, 0.35), (-103.50, 0.80), (-111.00, 0.30), (-115.60, 0.20)]
ROCK = """
const float2 SEAM[%d] = { %s };                                       // cm: middle, thickness
float pick = saturate(UV1.x - 1.0), cav = VC.r, ledge = VC.b, z = P.z, deep = -z / 100.0;
float n1 = ROUND(2.0, 900.0, 0.0).a, n2 = ROUND(6.0, 260.0, 0.31).a, n3 = ROUND(23.0, 61.0, 0.17).a, s1 = ROUND(4.0, 2900.0, 0.40).a, s2 = ROUND2(11.0, 1300.0, 0.7, 0.3).a;
float close = saturate(1.0 - (Dist - 80.0) / 420.0), near_ = saturate(1.0 - (Dist - 60.0) / 220.0);
float4 c, q, qn; float3 g, gg, G, lg;
H.Ground(TGriC, TGriN, 60.0, c, q, gg);
float grit = c.g / GritMean;
// the picture of the rock comes round every 4 m: from one turn to the next it lies elsewhere, and most of its thin red beds are grey
float lift = floor(z / 400.0), f = frac(-z / 400.0) * 4.0, j = step(0.75, f) + step(2.1, f) + step(2.9, f);
H.P = P + float3(400.0 * frac(lift * 0.6180), 400.0 * frac(lift * 0.3710 + 0.3), 0.0);
H.Ground(TRokC, TRokN, 400.0, c, qn, G);
float lum = dot(c.rgb, float3(0.30, 0.55, 0.15)), red = smoothstep(0.15, 0.36, (c.r - c.b) / (c.r + c.b + 1e-4)), keep = step(0.72, frac(sin((lift * 4.0 + j) * 12.9898) * 43758.5453)), h = c.a, hr = c.a;
float3 col = lerp(c.rgb, lum * float3(1.02, 0.98, 0.88), red * (1.0 - keep));
col = lerp(col, lerp(float3(lum, lum, lum), c.rgb, 0.72) * 0.62, red * keep);
[branch] if (pick > 0.02)
{
    H.Ground(TPikC, TPikN, 400.0, c, q, g);
    float k = smoothstep(0.35, 0.65, pick + 0.5 * (c.a - hr));
    col = lerp(col, dot(c.rgb, float3(0.30, 0.55, 0.15)) * float3(1.0, 0.97, 0.88), k);
    G = lerp(G, g * 0.8, k);
    h = lerp(h, c.a, k);
}
H.P = P;
H.Shift = float2(0.30, 0.70);
H.Ground(TLimC, TLimN, 110.0, c, q, lg);
H.Shift = 0;
float l2 = clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.5, 1.6);
G += gg * close * 0.8 + lg * near_ * 0.5;
col *= lerp(1.0, 0.58 + 0.42 * grit, close * 0.8) * lerp(1.0, pow(l2, 0.8), near_ * 0.7) * lerp(0.62, 1.30, smoothstep(0.40, 0.85, 0.6 * n1 + 0.4 * n2)) * 1.10;
// seams of ironstone, and the rust that ran down from them
float iron = 0.0, run = 0.0, wave = 9.0 * (n3 - 0.62) + 7.0 * (n2 - 0.62) + 5.0 * (hr - 0.5);
for (int i = 0; i < %d; i++)
{
    float d = abs(z - SEAM[i].x + wave) - 0.5 * SEAM[i].y, under = SEAM[i].x - 0.5 * SEAM[i].y - z;
    iron = max(iron, smoothstep(1.5, -1.5, d));
    run = max(run, smoothstep(-2.0, 12.0, under) * exp(-max(under, 0.0) / (90.0 + 170.0 * frac(SEAM[i].x * 0.0731))));
}
float3 ore = lerp(float3(0.098, 0.046, 0.025), float3(0.044, 0.027, 0.022), smoothstep(0.50, 0.78, 0.55 * n3 + 0.45 * (1.0 - hr))) * (0.45 + 0.55 * l2) * (0.5 + 0.5 * grit);
col = lerp(col, ore, iron);
G = G * (1.0 - 0.4 * iron) + lg * 0.7 * iron;
col = lerp(col, float3(0.092, 0.040, 0.018) * (0.5 + 0.5 * grit), 0.72 * run * smoothstep(0.52, 0.80, 0.55 * s1 + 0.45 * s2 + 0.10 * (n3 - 0.62)));
// soot: thick under the lining, washed off lower down; on what looks down, not on ledges
float s = lerp(lerp(0.98, 0.62, smoothstep(14.0, 34.0, deep)), 0.40, smoothstep(40.0, 85.0, deep)) + Soot + 1.05 * (n1 - 0.62) + 0.75 * (n2 - 0.62) + 0.35 * (n3 - 0.62)
        + 0.30 * smoothstep(-0.2, -0.7, H.N.z) - 0.45 * smoothstep(0.72, 0.88, s1) + 0.30 * (0.6 - cav) - 0.45 * (h - 0.5) - 0.25 * iron;
float cover = smoothstep(0.40, 0.80, s);
col = lerp(col, float3(0.0140, 0.0126, 0.0112) * (0.5 + 0.5 * grit), cover * 0.95);
// dust and small stones on what looks up
float dust = ledge * smoothstep(0.30, 0.62, 0.5 * n2 + 0.5 * n3 + 0.25 * (1.0 - cav));
col = lerp(col, float3(0.074, 0.061, 0.045) * (0.45 + 0.55 * grit) * (0.8 + 0.3 * n3), dust * 0.8);
G = G * (1.0 - 0.6 * dust) + gg * 0.6 * dust * close;
// a floor: trodden mud and grit with small stones in it, and no beds
float tread = smoothstep(0.72, 0.95, ledge + 0.25 * (n3 - 0.62)) * smoothstep(0.55, 0.80, H.N.z);
[branch] if (tread > 0.02)
{
    H.Ground(TMucC, TMucN, 230.0, c, q, g);
    float3 mud = lerp(dot(c.rgb, 0.3333), c.rgb, 0.8) * lerp(0.70, 1.25, smoothstep(0.45, 0.80, 0.5 * n1 + 0.5 * n2)) * lerp(1.0, 0.60 + 0.40 * grit, close * 0.7);
    col = lerp(col, mud, tread);
    G = lerp(G, g + gg * close * 0.5, tread);
    qn.w = lerp(qn.w, q.w, tread);
}
float wet = smoothstep(0.74, 0.88, s1 + 0.16 * smoothstep(50.0, 100.0, deep) + 0.18 * (n2 - 0.62) + Wet);
col *= lerp(1.0, 0.55, wet);
float salt = smoothstep(0.80, 0.94, s2 + 0.35 * (n2 - 0.62)) * smoothstep(30.0, 70.0, deep) * smoothstep(0.55, 0.75, n1);
col = lerp(col, float3(0.260, 0.240, 0.200) * (0.7 + 0.3 * grit), salt * 0.55);
float ao = saturate(qn.w);
OutSpec = lerp(0.26, 0.44, wet) * saturate(ao * 1.4 - 0.2);
OutAO = saturate(ao * lerp(0.40, 1.0, smoothstep(0.10, 0.65, cav)));
OutRough = clamp(lerp(lerp(0.90, 0.96, cover), 0.36, wet), 0.08, 1.0);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G * lerp(1.05, 0.8, wet));
return max(col * Tone, 0.0015);
""" % (len(SEAMS), ", ".join("float2(%.1f, %.1f)" % (100 * a, 100 * b) for a, b in SEAMS), len(SEAMS))


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("%s link failed: %s.%s to %s" % (TAG, a.get_name(), out, pin))


def picture(n, srgb, stream=False):
    f = os.path.join(SRC, n + ".png")
    if not os.path.exists(f):
        return
    tools.import_asset_tasks([task(f, TEX, n)])
    t = eal.load_asset(TEX + "/" + n)
    # always there in full: the streamer does not see how large a Custom node lays it
    props(t, srgb=srgb, compression_settings=unreal.TextureCompressionSettings.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, never_stream=not stream)
    eal.save_loaded_asset(t, False)


def master(name, code, about, scalars, pictures, flat, uvs=3):
    """A master that works in the piece's own space: P its place, PX and PY its steps from pixel to pixel, N; pictures: (pin, asset, colour); flat: where the shaft's round does not count."""
    path = MATS + "/" + name
    with open(os.path.join(ROOT, "unreal", "Python", "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    vs, vd, st, mp, ct = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.MaterialProperty, unreal.CustomMaterialOutputType
    ps = unreal.MaterialPositionTransformSource
    ins = {}
    wp = ex("WorldPosition", -1500, -600)
    lp = ex("TransformPosition", -1300, -600, transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD, transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["P"] = (lp, "")
    for cls, pin, y in (("DDX", "PX", -520), ("DDY", "PY", -440)):
        d, t = ex(cls, -900, y), ex("Transform", -650, y, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
        link(wp, "", d, "")
        link(d, "", t, "")
        ins[pin] = (t, "")
    nl = ex("Transform", -650, -360, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(ex("VertexNormalWS", -900, -360), "", nl, "")
    ins["N"] = (nl, "")
    dist = ex("Distance", -650, -280)
    link(wp, "", dist, "A")
    link(ex("CameraPositionWS", -900, -280), "", dist, "B")
    ins["Dist"] = (dist, "")
    for i, (k, v) in enumerate(scalars):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i in range(uvs):
        ins["UV%d" % i] = (ex("TextureCoordinate", -650, -120 + 60 * i, coordinate_index=i), "")
    for i, (pin, at, colour) in enumerate(pictures):
        t = eal.load_asset(at)
        if t is None:
            unreal.log_error("%s FAILED: no picture %s" % (TAG, at))
        ins[pin] = (ex("TextureObject", -650, 400 + 70 * i, texture=t, sampler_type=st.SAMPLERTYPE_COLOR if colour else st.SAMPLERTYPE_LINEAR_COLOR), "")
    c = ex("Custom", 0, 0, code=sides + SHELL.replace("FLAT", flat) + code, description=about, output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, t in (("OutRough", ct.CMOT_FLOAT1), ("OutAO", ct.CMOT_FLOAT1), ("OutSpec", ct.CMOT_FLOAT1), ("OutMetal", ct.CMOT_FLOAT1), ("OutNormal", ct.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    out = ex("Transform", 300, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    for e, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutSpec", mp.MP_SPECULAR), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (c, "OutMetal", mp.MP_METALLIC), (out, "", mp.MP_NORMAL)):
        if not mel.connect_material_property(e, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    s = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (name, s.num_pixel_shader_instructions, s.num_samplers))


def baked():
    """M_Shaft31_Baked and an instance for every set of three pictures that lies in export/shaft31; the rails take the pictures of mission 2.6."""
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for k, at in SETS.items():
        for x in ("BC", "N", "ORM"):
            n = "T_Shaft31_%s_%s" % (k, x)
            f = os.path.join(SRC, n + ".png")
            if not at.startswith(TEX) or not os.path.exists(f) or not (wanted("Set") or wanted("Set" + k)):
                continue
            tools.import_asset_tasks([task(f, TEX, n)])
            t = eal.load_asset(TEX + "/" + n)
            props(t, srgb=x == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[x], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if x == "N" else g.TEXTUREGROUP_WORLD)
            if x == "N":
                props(t, flip_green_channel=True)                      # painted with green up, Unreal wants it down
            eal.save_loaded_asset(t, False)
    path = MATS + "/M_Shaft31_Baked"
    if not eal.does_asset_exist(path):
        m = tools.create_asset("M_Shaft31_Baked", MATS, unreal.Material, unreal.MaterialFactoryNew())
        props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
        st, mp = unreal.MaterialSamplerType, unreal.MaterialProperty

        def ex(cls, x, y, **kw):
            e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
            props(e, **kw)
            return e
        first = "/Game/TheDrop/Props/Under25/Textures/T_Under25_Timber_"
        bc = ex("TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=eal.load_asset(first + "BC"), sampler_type=st.SAMPLERTYPE_COLOR)
        orm = ex("TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=eal.load_asset(first + "ORM"), sampler_type=st.SAMPLERTYPE_MASKS)
        n = ex("TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=eal.load_asset(first + "N"), sampler_type=st.SAMPLERTYPE_NORMAL)
        col = ex("Multiply", -400, 0)
        link(bc, "RGB", col, "A")
        link(ex("ScalarParameter", -700, 160, parameter_name="Tone", default_value=1.0), "", col, "B")
        spec = ex("Multiply", -400, 300, const_b=0.5)                  # a hollow does not shine
        link(orm, "R", spec, "A")
        for a, o, k in ((col, "", mp.MP_BASE_COLOR), (orm, "G", mp.MP_ROUGHNESS), (spec, "", mp.MP_SPECULAR), (n, "RGB", mp.MP_NORMAL), (orm, "R", mp.MP_AMBIENT_OCCLUSION), (orm, "B", mp.MP_METALLIC)):
            if not mel.connect_material_property(a, o, k):
                unreal.log_error("%s cannot wire %s" % (TAG, k))
        mel.recompile_material(m)
        eal.save_loaded_asset(m, False)
        log("M_Shaft31_Baked: %d pixel instructions" % mel.get_statistics(m).num_pixel_shader_instructions)
    done = []
    for k, at in SETS.items():
        if not all(eal.does_asset_exist(at + x) for x in ("BC", "N", "ORM")):
            continue
        n = "MI_Shaft31_" + k
        i = eal.load_asset(MATS + "/" + n) if eal.does_asset_exist(MATS + "/" + n) else tools.create_asset(n, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset(path))
        for x, q in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, q, eal.load_asset(at + x))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        done.append(k)
    log("baked sets: %s" % done)


def masters():
    picture("T_Shaft31_Brick_BCH", True)
    picture("T_Shaft31_Brick_NRA", False)
    ground = [("TMud", MUD, False), ("TGriC", HOLE + "Grit_BCH", True), ("TGriN", HOLE + "Grit_NRA", False), ("TLimC", HOLE + "Limestone_BCH", True), ("TLimN", HOLE + "Limestone_NRA", False)]
    master("M_Shaft31_Brick", BRICK, "TD brick lining of the shaft", (("Tone", 1.0), ("Soot", 0.93), ("LimeMean", LIME_MEAN), ("GritMean", GRIT_MEAN)),
           ground + [("TBrC", TEX + "/T_Shaft31_Brick_BCH", True), ("TBrN", TEX + "/T_Shaft31_Brick_NRA", False)], "UV1.x > 3.5")
    master("M_Shaft31_Rock", ROCK, "TD rock of the ventilation shaft", (("Tone", 1.0), ("Soot", 0.0), ("Wet", 0.0), ("LimeMean", LIME_MEAN), ("GritMean", GRIT_MEAN)),
           ground + [("TRokC", U24 + "Rock_BCH", True), ("TRokN", U24 + "Rock_NRA", False), ("TPikC", U24 + "Pick_BCH", True), ("TPikN", U24 + "Pick_NRA", False), ("TMucC", U24 + "Muck_BCH", True), ("TMucN", U24 + "Muck_NRA", False)], "P.z < -11400.0 && P.x > 300.0")


def bring(names):
    """names: (asset, file)"""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n, f in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(f, DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def finish(n, solid=None, nanite=True):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    slots = []
    for i, k in enumerate(s.get_editor_property("static_materials")):
        slot = str(k.get_editor_property("imported_material_slot_name"))
        at = MATS + "/" + SLOTS.get(slot, "MI_Shaft31_" + slot)
        if not eal.does_asset_exist(at):
            unreal.log_error("%s nothing for slot %s" % (TAG, slot))
            at = MATS + "/M_Shaft31_Brick"
        s.set_material(i, eal.load_asset(at))
        slots.append(slot)
    props(s, complex_collision_mesh=solid)
    flag, short = unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, n.replace("SM_Shaft31_", "")
    if short in BOXES or short in OPEN:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(s)
        body, elems = s.get_editor_property("body_setup"), []
        for a, b in BOXES.get(short, ()):
            k = unreal.KBoxElem()
            props(k, center=unreal.Vector(*[(u + v) * 0.5 for u, v in zip(a, b)]), rotation=unreal.Rotator(0.0, 0.0, 0.0), x=float(b[0] - a[0]), y=float(b[1] - a[1]), z=float(b[2] - a[2]))
            elems.append(k)
        agg = body.get_editor_property("agg_geom")
        agg.set_editor_property("box_elems", elems)
        body.set_editor_property("agg_geom", agg)
        flag = unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if short in OPEN else unreal.CollisionTraceFlag.CTF_USE_DEFAULT
    props(s.get_editor_property("body_setup"), collision_trace_flag=flag)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite,
                                                                                                 solid.get_name() if solid else "simple boxes" if short in BOXES else "nothing" if short in OPEN else "itself"))


def main():
    if wanted("Master"):
        masters()
    if any(wanted(k) for k in ["Set"] + ["Set" + k for k in SETS]):
        baked()
    names = []
    for k in PIECES:
        for n in (k + "_Walk", k):
            f = os.path.join(SRC, "SM_Shaft31_%s.fbx" % n)
            if wanted(k) and os.path.exists(f):
                names.append(("SM_Shaft31_" + n, f))
    bring(names)
    for n, _ in names:
        walk, solid = n.endswith("_Walk"), "%s/%s_Walk" % (DEST, n)
        finish(n, eal.load_asset(solid) if not walk and eal.does_asset_exist(solid) else None, not walk)


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
