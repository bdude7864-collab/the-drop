"""THE DROP - the sinkhole in Unreal: its textures, its ground material, the wall and floor meshes, what men had buried
round it, the fallen blocks, and all of it placed in L_HalloranCourt in place of the old SM_City_Crater.

First, in Blender: blender/td_hole_textures.py, td_hole_walls.py, td_hole_manmade.py and td_hole_rocks.py, each -- export. They
write export/hole. Then in the editor, through tools/td_queue.py, in two runs: the assets, which touch no level and may run
beside other jobs, and the placing:
    q.ue("unreal/Python/td_ue_hole.py", tag="[TD hole]", who="hole", level=False, env={"TD_HOLE_ONLY": "assets"}, timeout=1200)
    q.ue("unreal/Python/td_ue_hole.py", tag="[TD hole]", who="hole", env={"TD_HOLE_ONLY": "place"})
TD_HOLE_ONLY=<step>[,<step>...] runs some of: textures, material, meshes, manmade, rocks (these five are "assets"), place, probe,
crust (the soil under the street's broken edge: brings it in and places it, nothing else).
Default: assets and place. TD_HOLE_MESHES=<prefix>[,<prefix>] picks the meshes for the step meshes. A texture or mesh whose file
has not changed since it was imported is left alone.

1. textures: export/hole/textures/T_Hole_*.png -> /Game/TheDrop/Environment/Hole/Textures (BC7).
2. material: M_Hole_Things for what men made (colour and wear come with the mesh), M_Hole_Trickle for running water, M_Hole_Pool for standing, and
   M_Hole_Ground, one for everything that is earth or rock. It lays four grounds (made ground, clay, gravel,
   limestone) in world space from the three sides, by the kind of ground that the mesh carries (UV1.x), each bed of rock
   shifted by its own random number (UV1.y) so no tile repeats. Vertex colour: hollows, water, iron, black streaks. UV2:
   flowstone, clay partings. Rain reaches 15 m down (MPC_TD_Weather).
3. meshes: export/hole/SM_Hole_*.fbx -> /Game/TheDrop/Environment/Hole/Meshes: Nanite; collision is the fallback mesh
   itself, kept within about 4 cm of the full one, because the rope and the climber's feet trace against it.
4. place: actors "Hole_*" in the folder Hole, the instanced blocks in the actor TD_HoleRocks, and the SM_City_Crater batch
   taken out of TD_City (td_ue_city.py leaves it out as long as SM_Hole_Floor exists).
Safe to run again: assets are replaced, actors are looked up by label.
"""
import json
import math
import os

import unreal

TAG = "[TD hole]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")
SRC = ROOT + "/export/hole"
DIR = "/Game/TheDrop/Environment/Hole"
TEX, MATS, MESH = DIR + "/Textures", DIR + "/Materials", DIR + "/Meshes"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
SMALL = ("Bricks", "BrickA", "BrickB", "BrickC", "CobbleA", "CobbleB", "CobbleC", "PileA", "PileB")
THIN = ("Cables", "Roots", "Water", "Pool") + SMALL      # nothing bumps into these
ALWAYS, RESIDENT_KB = ("SM_Hole_Wall_", "SM_Hole_Floor", "SM_Hole_Crust_"), 4096      # wholly in memory at all times, some 1.5 MB each: whoever turns round quickly saw Nanite's coarsest
                             # version for a few frames, whose edges are up to 0.4 m off, with the sky between the pieces
FALLBACK_CM = 4.0            # how far the collision mesh may stray from the full one

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(*a):
    unreal.log("%s %s" % (TAG, " ".join(str(x) for x in a)))


def warn(*a):
    unreal.log_warning("%s %s" % (TAG, " ".join(str(x) for x in a)))


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def prop(o, name, value):
    try:
        o.set_editor_property(name, value)
        return True
    except Exception as e:  # noqa
        warn("%s.%s: %s" % (type(o).__name__, name, str(e)[:160]))
        return False


def import_file(path, dest, name, options=None, load=True):
    t = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", dest), ("destination_name", name), ("automated", True),
                 ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options is not None:
        t.set_editor_property("options", options)
    tools.import_asset_tasks([t])
    return eal.load_asset(dest + "/" + name) if load and eal.does_asset_exist(dest + "/" + name) else None


def stamp(path):
    st = os.stat(path)
    return "%d:%d" % (st.st_size, int(st.st_mtime))


def fresh(path, asset):
    """True when the asset was made from this very file (its size and time are kept as a tag on the asset)."""
    return eal.does_asset_exist(asset) and eal.get_metadata_tag(eal.load_asset(asset), "TD_SourceStamp") == stamp(path)


# ------------------------------------------------------------------ textures
def textures():
    n = 0
    for fn in sorted(os.listdir(SRC + "/textures")):
        if not (fn.startswith("T_Hole_") and fn.endswith(".png")) or fresh(SRC + "/textures/" + fn, TEX + "/" + fn[:-4]):
            continue
        t = import_file(SRC + "/textures/" + fn, TEX, fn[:-4])
        if t is None:
            warn("no import:", fn)
            continue
        prop(t, "srgb", fn.endswith("_BCH.png"))
        prop(t, "compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        prop(t, "lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        eal.set_metadata_tag(t, "TD_SourceStamp", stamp(SRC + "/textures/" + fn))
        eal.save_loaded_asset(t, False)
        n += 1
    log("textures:", n, "new")


# ------------------------------------------------------------------ the ground material
SIDES_HLSL = r"""
// The ground of the sinkhole. Kind (made ground 1, clay 2, gravel 3, limestone 4) comes with the mesh; each ground is a
// pair of 4 m tiles laid from the three sides in world space. A ground or a side that hardly counts is not read at all.
struct TDHole
{
    float3 N, W, P, PX, PY;
    float2 Shift;
    SamplerState S;
    void Side(Texture2D TC, Texture2D TN, float2 uv, float2 dx, float2 dy, float3 T, float3 B, float w,
              inout float4 C, inout float4 Q, inout float3 G)
    {
        [branch] if (w > 0.015)
        {
            C += w * TC.SampleGrad(S, uv, dx, dy);
            float4 q = TN.SampleGrad(S, uv, dx, dy);
            float2 n = q.xy * 2.0 - 1.0;
            float nz = sqrt(saturate(1.0 - dot(n, n)));
            n /= max(nz, 0.25);
            G += w * (T * n.x + B * n.y);
            Q += w * q;
        }
    }
    void Ground(Texture2D TC, Texture2D TN, float cm, out float4 C, out float4 Q, out float3 G)
    {
        C = 0; Q = 0; G = 0;
        float k = 1.0 / cm;
        float3 p = P * k, dx = PX * k, dy = PY * k;
        float sx = N.x < 0 ? -1.0 : 1.0, sy = N.y < 0 ? 1.0 : -1.0;      // no side is a mirror picture of another
        Side(TC, TN, float2(sx * p.y, -p.z) + Shift, float2(sx * dx.y, -dx.z), float2(sx * dy.y, -dy.z), float3(0, sx, 0), float3(0, 0, -1), W.x, C, Q, G);
        Side(TC, TN, float2(sy * p.x + 0.37, -p.z) + Shift, float2(sy * dx.x, -dx.z), float2(sy * dy.x, -dy.z), float3(sy, 0, 0), float3(0, 0, -1), W.y, C, Q, G);
        Side(TC, TN, p.xy + Shift.yx, dx.xy, dy.xy, float3(1, 0, 0), float3(0, 1, 0), W.z, C, Q, G);
    }
};
TDHole H;
H.N = normalize(N);
H.S = View.MaterialTextureBilinearWrapedSampler;
H.P = P; H.PX = PX; H.PY = PY;
float3 w = pow(abs(H.N), 5.0);
w /= dot(w, 1.0);
w = max(w - 0.06, 0.0);
H.W = w / dot(w, 1.0);
"""
GROUND_HLSL = SIDES_HLSL + r"""
float depth = -P.z * 0.01;                                  // metres below the street
float hsh = frac(1.0 - UV1.y + Inst * 0.917);                // Inst: a number per fallen stone, 0 on the walls
float kind = UV1.x;
float cav = VC.r, wet = VC.g, iron = VC.b, black = VA;
float flow = UV2.x, marl = saturate((1.0 - UV2.y) * (Inst > 0.0 ? lerp(0.35, 1.7, frac(Inst * 7.7)) : 1.0));
float up = H.N.z;
// big slow changes of tone, from the rock tile read at 31 m and 11 m
float2 far = float2(dot(P.xy, float2(0.8, 0.6)), P.z) / 3100.0;
float2 fdx = float2(dot(PX.xy, float2(0.8, 0.6)), PX.z) / 3100.0, fdy = float2(dot(PY.xy, float2(0.8, 0.6)), PY.z) / 3100.0;
float4 m1 = TLimC.SampleGrad(H.S, far, fdx, fdy);
float4 m2 = TLimC.SampleGrad(H.S, far * 2.77 + 0.31, fdx * 2.77, fdy * 2.77);
float macro = saturate(0.5 + (m1.a - 0.5) * 0.9 + (m2.a - 0.5) * 0.7);
// streaks that run down the wall: the same tile drawn out from top to bottom
float2 suv = float2(UV0.x / 1.7, UV0.y / 26.0);
float2 sdx = float2(ddx(UV0.x) / 1.7, ddx(UV0.y) / 26.0), sdy = float2(ddy(UV0.x) / 1.7, ddy(UV0.y) / 26.0);
float strk = TLimC.SampleGrad(H.S, suv, sdx, sdy).a;

// In the wall one ground follows on another: 1 made ground, 2 clay, 3 gravel, 4 limestone. What has fallen on a shelf or the floor lies mixed: there made
// ground (1) goes over into gravel (0) and broken rock (-1) at once, without a band of clay round every patch.
float loose = saturate(1.0 - kind), broken = saturate(-kind);
float wRock = saturate(kind - 3.0) + broken, wGrav = saturate(1.0 - abs(kind - 3.0)) + loose - broken, wClay = saturate(1.0 - abs(kind - 2.0));
float wMade = saturate(2.0 - kind) - loose;
// earth, crumbs and small stones lie on every ledge of it; a stone that fell has shed them
float ledge = Inst > 0.0 ? 0.0 : smoothstep(0.50, 0.80, up + (macro - 0.5) * 0.25);
wGrav += wRock * ledge * 0.9;
wRock *= 1.0 - ledge * 0.9;

// Where two grounds meet, the higher of the two shows and only the last bit is mixed: their plain mean made the stones of both transparent.
float4 Cs[4], Qs[4], c, q, show = -9.0;
float3 Gs[4], g;
Cs[0] = Cs[1] = Cs[2] = Cs[3] = Qs[0] = Qs[1] = Qs[2] = Qs[3] = 0;
Gs[0] = Gs[1] = Gs[2] = Gs[3] = 0;
float3 deepTint = lerp(float3(1.0, 1.0, 1.0), float3(0.50, 0.53, 0.56), saturate((depth - 16.0) / 115.0));
[branch] if (wRock > 0.01)
{
    H.Shift = float2(hsh * 7.31, hsh * 4.77);
    H.Ground(TLimC, TLimN, 400.0, c, q, g);
    float t = frac(hsh * 5.3);
    c.rgb *= lerp(float3(0.90, 0.93, 0.98), float3(1.08, 1.0, 0.88), t) * lerp(0.80, 1.10, frac(hsh * 11.7)) * lerp(0.74, 1.12, macro) * deepTint;
    c.rgb = lerp(c.rgb, c.rgb * float3(0.55, 0.47, 0.36), marl * 0.85);
    Cs[0] = c; Qs[0] = q; Gs[0] = g; show.x = c.a + 1.8 * wRock;
}
H.Shift = float2(0.13, 0.41);
[branch] if (wGrav > 0.01)
{
    H.Ground(TGraC, TGraN, 400.0, c, q, g);
    c.rgb *= lerp(0.72, 1.1, macro) * lerp(1.0, 0.72, saturate((depth - 20.0) / 110.0));
    Cs[1] = c; Qs[1] = q; Gs[1] = g; show.y = c.a + 1.8 * wGrav;
}
[branch] if (wClay > 0.01)
{
    H.Ground(TClaC, TClaN, 400.0, c, q, g);
    c.rgb *= lerp(0.70, 1.18, macro);
    Cs[2] = c; Qs[2] = q; Gs[2] = g; show.z = c.a + 1.8 * wClay;
}
[branch] if (wMade > 0.01)
{
    H.Ground(TMadC, TMadN, 400.0, c, q, g);
    c.rgb *= lerp(0.70, 1.25, macro);
    Cs[3] = c; Qs[3] = q; Gs[3] = g; show.w = c.a + 1.8 * wMade;
}
show = max(show - max(max(show.x, show.y), max(show.z, show.w)) + 0.18, 0.0);
show /= dot(show, 1.0);
float4 C = Cs[0] * show.x + Cs[1] * show.y + Cs[2] * show.z + Cs[3] * show.w, Q = Qs[0] * show.x + Qs[1] * show.y + Qs[2] * show.z + Qs[3] * show.w;
float3 G = Gs[0] * show.x + Gs[1] * show.y + Gs[2] * show.z + Gs[3] * show.w;
float3 col = C.rgb;
float rough = Q.z, ao = Q.w;
// at arm's length: the grain of the stone
float dist = length(P - Eye);
float near = saturate(1.0 - (dist - 150.0) / 500.0);
[branch] if (near > 0.01)
{
    H.Shift = 0;
    H.Ground(TGriC, TGriN, 80.0, c, q, g);
    G += g * near * 0.85;
    col *= lerp(1.0, 0.55 + 0.9 * c.g / 0.214 * 0.5, near * 0.8);
    rough = saturate(rough + (q.z - 0.5) * 0.35 * near);
    ao *= lerp(1.0, 0.6 + 0.4 * q.w, near);
}
// flowstone: smooth curtains of lime over the rock
float fl = saturate(flow * 1.4 - 0.15 + (strk - 0.5) * 0.5) * saturate(kind - 3.0);
col = lerp(col, float3(0.47, 0.39, 0.275) * lerp(0.75, 1.12, strk) * lerp(1.0, 0.75, saturate(depth / 150.0)), fl * 0.85);
G *= 1.0 - 0.65 * fl;
rough = lerp(rough, 0.42, fl);
// what the water left: iron from the clay, black manganese and slime, and the water itself
float ir = saturate(iron * (0.35 + 1.1 * strk));
col = lerp(col, col * float3(0.95, 0.50, 0.20) + float3(0.045, 0.014, 0.0), ir * 0.85);
float bl = saturate(black * (0.25 + 1.3 * strk));
col = lerp(col, col * 0.16 + 0.004, bl * 0.9);
float seep = saturate(wet * (0.55 + 0.9 * strk) + 0.25 * bl);
seep *= lerp(1.0, 0.55, saturate(C.a * 1.6 - 0.9));         // the knobs dry first
float rain = saturate(Wet) * saturate(1.0 - depth / 15.0) * lerp(0.45, 1.0, saturate(up));
float wt = saturate(max(seep, rain));
col *= lerp(1.0, 0.52, wt);
rough = lerp(rough, lerp(0.34, 0.16, wt), wt * 0.88);
// hollows
float hol = lerp(0.42, 1.0, smoothstep(0.05, 0.62, cav));
col *= lerp(1.0, hol, 0.75);
OutAO = saturate(ao * hol);
OutRough = saturate(rough);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G * lerp(1.15, 0.8, wt * 0.6));
return max(col, 0.002);
"""


# everything that men left in it: the colour, roughness, rust and wet come with the mesh, the grain and the dirt from the tiles
THINGS_HLSL = SIDES_HLSL + r"""
H.Shift = 0;
float4 c, q, m, mq;
float3 g, mg, G;
H.Ground(TGriC, TGriN, 80.0, c, q, g);
H.Ground(TLimC, TLimN, 170.0, m, mq, mg);
G = g * 0.9 + mg * 0.25;
float grain = c.g / 0.214;
float dist = length(P - Eye), depth = -P.z * 0.01;
float3 col = VC.rgb * VC.rgb * (0.50 + 0.50 * grain) * (Inst > 0.0 ? lerp(0.62, 1.15, Inst) : 1.0);
float rough = VA, rust = UV1.x, wet = saturate(1.0 - UV1.y);
float patch = saturate(m.a * 1.7 - 0.45 + (grain - 1.0) * 0.35);
float3 rc = lerp(float3(0.040, 0.021, 0.014), float3(0.165, 0.060, 0.017), patch);
col = lerp(col, rc, saturate(rust * (0.45 + patch)));
rough = lerp(rough, 0.90, rust * patch * 0.7);
G *= 1.0 + rust * 0.8;
float mud = saturate((0.62 - m.a) * 2.4 + max(H.N.z, 0.0) * 0.45) * 0.62 * (1.0 - wet);
col = lerp(col, float3(0.098, 0.068, 0.042) * (0.55 + 0.45 * grain), mud);
rough = lerp(rough, 0.94, mud);
G *= 1.0 - 0.3 * mud;
[branch] if (dist < 260.0)
{
    float n = saturate((260.0 - dist) / 160.0);
    H.Shift = float2(0.37, 0.71);
    H.Ground(TGriC, TGriN, 26.0, c, q, g);
    G += g * 0.5 * n;
    col *= lerp(1.0, 0.7 + 0.3 * c.g / 0.214, n);
}
float rain = saturate(Wet) * saturate(1.0 - depth / 15.0) * lerp(0.35, 1.0, saturate(H.N.z));
float wt = saturate(max(wet, rain));
col *= lerp(1.0, 0.58, wt * saturate(rough * 1.2));
rough = lerp(rough, 0.16, wt * 0.85);
OutAO = saturate(q.w * 0.4 + 0.6);
OutRough = saturate(rough);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G * lerp(1.0, 0.45, wt));
return max(col, 0.002);
"""
# the water that stands on the floor: black, still, with limestone dust drifted on it
POOL_HLSL = r"""
SamplerState S = View.MaterialTextureBilinearWrapedSampler;
float2 a = P.xy / 640.0, b = P.xy / 170.0 + 0.3, d = P.xy / 70.0;
float s = TLimC.SampleGrad(S, a, PX.xy / 640.0, PY.xy / 640.0).a * 0.62 + TLimC.SampleGrad(S, b, PX.xy / 170.0, PY.xy / 170.0).a * 0.38;
s = saturate((s - 0.50) * 5.0);
float g = TGriC.SampleGrad(S, d, PX.xy / 70.0, PY.xy / 70.0).g / 0.214;
OutRough = lerp(0.035, 0.62, s * 0.9);
OutAO = 1.0;
OutNormal = normalize(float3((TGriN.SampleGrad(S, d, PX.xy / 70.0, PY.xy / 70.0).xy - 0.5) * 0.10 * s, 1.0));
return lerp(float3(0.008, 0.010, 0.009), float3(0.105, 0.097, 0.080) * (0.6 + 0.4 * g), s * 0.8) + 0.0 * (VC.r + VA + Wet + N.x + Eye.x + Inst);
"""
# Water that falls out of a broken pipe: a clear sheet at the lip that draws together into cords, and cords that break into drops the longer they fall.
# What left the pipe together stays together: every pattern goes by the moment it left (Left), so it is drawn out as the water gets faster.
TRICKLE_HLSL = r"""
struct TDTrickle
{
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
};
TDTrickle F;
// which pipe it is comes with the UV (0 to 1 across, and 2 more for every next one): how wide it runs there (cm) and how far it is drawn (m)
float Pipe = floor(UV0.x * 0.5 + 0.05), u = UV0.x - 2.0 * Pipe, s = max(1.0 - UV0.y, 0.0);
float Wide = (Pipe < 0.5 ? 26.0 : Pipe < 1.5 ? 7.0 : Pipe < 2.5 ? 16.0 : 5.0) * (1.0 + 0.10 * s), Long = Pipe < 0.5 ? 7.0 : Pipe < 1.5 ? 2.5 : Pipe < 2.5 ? 8.0 : 4.0;
float x = (u - 0.5) * Wide, Dot = max(fwidth(x), 0.01), Left = T - (sqrt(0.64 + 19.62 * s) - 0.8) / 9.81;
float Sum = 0.0, Lean = 0.0, q = x / 4.4 + 0.5, Breaks = smoothstep(0.15, 1.3, s);
for (int k = -1; k <= 1; k++)
{
    float c = floor(q) + k, r = F.H(float2(c + 40.0, Pipe));
    if (Wide > 8.0 && r < 0.22) { continue; }
    float Off = (q - c - 0.5 - 0.6 * (r - 0.5) - 0.75 * (F.N(float2(Left * 1.7, c * 3.1 + Pipe * 7.0)) - 0.5) * (0.3 + 0.7 * saturate(s))) * 4.4;
    float Thin = lerp(0.46, 0.22, saturate(s / 1.6)) * (0.45 + 1.1 * F.N(float2(Left * 23.0, c * 5.3 + Pipe))), Seen = max(Thin, 0.75 * Dot);
    float Runs = lerp(1.0, smoothstep(0.42, 0.66, F.N(float2(Left * 41.0, c * 9.7 + Pipe))), Breaks);
    float One = exp(-Off * Off / (Seen * Seen)) * Thin / Seen * Runs * (0.55 + 0.7 * r);
    Sum += One;
    Lean += One * clamp(Off / Seen, -1.5, 1.5);
}
// what the cords shed: single drops beside them, more of them further down
float2 d = float2(x / 1.3, Left * 29.0);
d.y += F.H(float2(floor(d.x) + 9.0, Pipe)) * 13.0;
float Drop = F.H(floor(d) + 71.0), In = (frac(d.x) - 0.5) * 1.3, Small = max(0.12, 0.75 * Dot);
float Shed = step(0.90, Drop) * exp(-In * In / (Small * Small)) * 0.12 / Small * smoothstep(0.0, 0.25, frac(d.y)) * (1.0 - smoothstep(0.35, 0.95, frac(d.y))) * smoothstep(0.3, 2.0, s);
float Sheet = exp(-s / 0.16) * (0.35 + 0.9 * F.N(float2(x * 0.55, Left * 11.0)));
float Thick = 1.15 * Sum + 0.9 * Shed + 0.45 * Sheet;
OutOpacity = 0.62 * (1.0 - exp(-Thick)) * smoothstep(0.0, 0.10, min(u, 1.0 - u)) * (1.0 - smoothstep(0.55 * Long, 0.97 * Long, s));
OutNormal = normalize(float3(0.8 * Lean + 0.5 * (F.N(float2(x * 1.3, Left * 31.0)) - 0.5), 0.4 * (F.N(float2(x * 0.7 + 9.0, Left * 27.0)) - 0.5), 1.0));
return lerp(float3(0.12, 0.13, 0.128), float3(0.36, 0.38, 0.375), saturate(Sum + Shed));
"""


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, pin, out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        warn("link failed: %s.%s -> %s" % (a.get_name(), out, pin))


def fresh_material(name):
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
        return m
    return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())


TILES = [("TLim", "Limestone"), ("TGra", "Gravel"), ("TCla", "Clay"), ("TMad", "Made"), ("TGri", "Grit")]


def custom(m, code, name, inputs, outputs):
    """A Custom node; outputs: [(name, CMOT type)] beside the main one."""
    c = ex(m, unreal.MaterialExpressionCustom, 0, 0, code=code, description=name, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", t)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    return c


def tile_inputs(tiles):
    return [(p + k, "T_Hole_%s_%s" % (n, s)) for p, n in tiles for k, s in (("C", "BCH"), ("N", "NRA"))]


def wire_tiles(m, c, tex):
    for i, (pin, name) in enumerate(tex):
        t = eal.load_asset(TEX + "/" + name)
        st = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if name.endswith("BCH") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
        link(ex(m, unreal.MaterialExpressionTextureObject, -650, 280 + 70 * i, texture=t, sampler_type=st), c, pin)


F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def world_material(name, code, tiles, uvs):
    """An opaque material whose Custom node lays its tiles in world space and gives a world-space normal."""
    m = fresh_material(name)
    prop(m, "tangent_space_normal", False)
    tex = tile_inputs(tiles)
    c = custom(m, code, "TD " + name, ["P", "PX", "PY", "N", "Eye", "VC", "VA", "Inst"] + ["UV%d" % i for i in uvs] + ["Wet"] + [t[0] for t in tex],
               [("OutRough", F1), ("OutAO", F1), ("OutNormal", F3)])
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -900, -600)
    link(wp, c, "P")
    for cls, pin, y in ((unreal.MaterialExpressionDDX, "PX", -520), (unreal.MaterialExpressionDDY, "PY", -440)):
        d = ex(m, cls, -650, y)
        link(wp, d, "")
        link(d, c, pin)
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -650, -360), c, "N")
    link(ex(m, unreal.MaterialExpressionCameraPositionWS, -650, -280), c, "Eye")
    vc = ex(m, unreal.MaterialExpressionVertexColor, -650, -200)
    link(vc, c, "VC")
    link(vc, c, "VA", "A")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -650, -120), c, "Inst")
    for i in uvs:
        link(ex(m, unreal.MaterialExpressionTextureCoordinate, -650, -40 + 80 * i, coordinate_index=i), c, "UV%d" % i)
    if eal.does_asset_exist(WEATHER):
        link(ex(m, unreal.MaterialExpressionCollectionParameter, -650, 200, collection=eal.load_asset(WEATHER), parameter_name="Wetness"), c, "Wet")
    else:
        link(ex(m, unreal.MaterialExpressionConstant, -650, 200, r=0.0), c, "Wet")
    wire_tiles(m, c, tex)
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "OutAO", MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(c, "OutNormal", MP.MP_NORMAL)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        try:
            mel.set_material_usage(m, u)
        except Exception as e:  # noqa
            warn("usage", u, e)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("material", name)
    return m


def trickle_material():
    m = fresh_material("M_Hole_Trickle")
    prop(m, "blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    prop(m, "translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    prop(m, "two_sided", True)
    c = custom(m, TRICKLE_HLSL, "TD trickle", ["UV0", "T"], [("OutOpacity", F1), ("OutNormal", F3)])
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -650, -40, coordinate_index=0), c, "UV0")
    link(ex(m, unreal.MaterialExpressionTime, -650, 60), c, "T")
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutOpacity", MP.MP_OPACITY)
    mel.connect_material_property(c, "OutNormal", MP.MP_NORMAL)
    mel.connect_material_property(ex(m, unreal.MaterialExpressionConstant, -200, 300, r=0.06), "", MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("material M_Hole_Trickle: now td_ue_clear.py with TD_CLEAR=near, or his lamp burns it white from close by")


def materials():
    world_material("M_Hole_Ground", GROUND_HLSL, TILES, (0, 1, 2))
    world_material("M_Hole_Things", THINGS_HLSL, [t for t in TILES if t[0] in ("TLim", "TGri")], (1,))
    world_material("M_Hole_Pool", POOL_HLSL, [t for t in TILES if t[0] in ("TLim", "TGri")], ())
    trickle_material()


# ------------------------------------------------------------------ meshes
def mesh_options(collides=False):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", True), ("import_as_skeletal", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("generate_lightmap_u_vs", False), ("auto_generate_collision", collides), ("build_nanite", True),
                 ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        prop(d, k, v)
    return ui


class legacy_fbx:
    """The old FBX importer, whose options we know, for the time of a with block."""
    def __enter__(self):
        try:
            self.prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
        except Exception:  # noqa
            self.prev = ""
        if self.prev:
            unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)

    def __exit__(self, *a):
        if self.prev:
            unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, self.prev))


def found(name):
    """A material by its slot name: the hole's own, the kit's, the city's."""
    for d in (MATS, "/Game/TheDrop/Materials/HC", "/Game/TheDrop/City/Materials"):
        if eal.does_asset_exist(d + "/" + name):
            return eal.load_asset(d + "/" + name)
    return None


def setup(mesh, name, exact, nanite=True, stray=FALLBACK_CM):
    """Materials by slot name, Nanite, and (exact) collision with the mesh's own triangles. Every change of a mesh's
    property builds it again (10 s for a piece of wall), so nothing is set that is right already, and the Nanite settings
    go in unapplied just before the materials."""
    sms, missing, dirty = list(mesh.get_editor_property("static_materials")), [], False
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name"))
        mat = found(slot)
        if mat is None:
            missing.append(slot)
        elif sm.get_editor_property("material_interface") != mat:
            sm.set_editor_property("material_interface", mat)
            dirty = True
    ns = mesh.get_editor_property("nanite_settings")
    want = {"enabled": nanite}
    if name.startswith(ALWAYS):
        want["target_minimum_residency_in_kb"] = RESIDENT_KB
    if exact:
        box = mesh.get_bounding_box()
        size = box.max - box.min
        area = max(size.x * size.y, size.x * size.z, size.y * size.z)    # the wall's own surface is about its largest side
        want["fallback_relative_error"] = round(stray / (0.01 * math.sqrt(2.0 * max(area, 1.0))), 3)
        if hasattr(unreal, "NaniteFallbackTarget"):
            want["fallback_target"] = unreal.NaniteFallbackTarget.RELATIVE_ERROR
    new = False
    for k, v in want.items():
        have = ns.get_editor_property(k)
        if (abs(have - v) > 0.01 * abs(v)) if isinstance(v, float) else have != v:
            new = prop(ns, k, v) or new
    if new:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, ns, False)
    if new or dirty:
        mesh.set_editor_property("static_materials", sms)   # this builds it, once
    if exact:
        bs = mesh.get_editor_property("body_setup")
        if bs.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
            prop(bs, "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if missing:
        warn(name, "has no material for", missing)
    return new or dirty


def meshes(prefixes, stray=FALLBACK_CM):
    """Imports first, then the settings, then saving: the editor builds the meshes side by side meanwhile."""
    names, again, built, tris, same = [], [], 0, 0, 0
    with legacy_fbx():
        for fn in sorted(os.listdir(SRC)):
            if fn.endswith(".fbx") and fn.startswith(tuple(prefixes)):
                if fresh(SRC + "/" + fn, MESH + "/" + fn[:-4]):
                    same += 1
                    again += [fn[:-4]] if fn.startswith(ALWAYS) else []      # its settings may be older than this script
                    continue
                import_file(SRC + "/" + fn, MESH, fn[:-4], mesh_options(), load=False)
                names.append(fn[:-4])
    loaded = []
    for name in names + again:
        mesh = eal.load_asset(MESH + "/" + name) if eal.does_asset_exist(MESH + "/" + name) else None
        if mesh is None:
            warn("no import:", name)
            continue
        new = setup(mesh, name, not name.endswith(THIN), not name.endswith(("Water", "Pool")), stray)
        built += new
        if new or name in names:
            loaded.append(mesh)
    for mesh in loaded:
        eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp(SRC + "/" + mesh.get_name() + ".fbx"))
        eal.save_loaded_asset(mesh, False)
        tris += mesh.get_num_triangles(0)
    log("meshes:", len(loaded), "of", prefixes, "unchanged:", same, "built again:", built, "fallback triangles:", tris)


# ------------------------------------------------------------------ level
def actors():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return eas, {a.get_actor_label(): a for a in eas.get_all_level_actors()}


def put(eas, have, label, mesh, collide=True, shadow=True, folder="Hole"):
    a = have.get(label)
    if a is None:
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        a.set_actor_label(label)
    a.set_folder_path(folder)
    a.set_actor_location_and_rotation(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), False, True)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("BlockAll" if collide else "NoCollision")
    c.set_cast_shadow(shadow)
    return a


def place():
    need = ["SM_Hole_Wall_%s%d" % (b, k) for b in "ABCD" for k in range(8)] + ["SM_Hole_Floor"]
    lack = [n for n in need if not eal.does_asset_exist(MESH + "/" + n)]
    if lack:                                                # half a hole is worse than the old one
        raise RuntimeError("not placed, these meshes are not imported: %s" % ", ".join(lack))
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(LEVEL)
    eas, have = actors()
    want = {}
    for path in eal.list_assets(MESH, recursive=False):
        name = path.split("/")[-1].split(".")[0]
        if name.startswith(("SM_Hole_Wall_", "SM_Hole_Floor", "SM_Hole_Pool", "SM_Hole_Man_", "SM_Hole_Crust_")):
            want["Hole_" + name[len("SM_Hole_"):]] = eal.load_asset(MESH + "/" + name)
    for label, mesh in want.items():
        put(eas, have, label, mesh, collide=not label.endswith(THIN), shadow=not label.endswith("Water"))
    gone = [l for l in have if l.startswith("Hole_") and l not in want]
    for l in gone:
        eas.destroy_actor(have[l])
    city = have.get("TD_City")
    if city is not None and "Hole_Floor" in want:
        bs = list(city.get_editor_property("batches"))
        keep = [b for b in bs if b.get_editor_property("mesh") is None or b.get_editor_property("mesh").get_name() != "SM_City_Crater"]
        if len(keep) != len(bs):
            city.set_editor_property("batches", keep)
            city.rebuild()
            log("took SM_City_Crater out of TD_City")
    rocks(eas, have)
    les.save_current_level()
    log("placed", len(want), "removed", len(gone))


def crust():
    """The soil that hangs under the street's broken edge (blender/td_rim_ground.py -- crust), without touching anything else. The film before the fall
    (L_C_Collapse) leaves it out, as it does the edge itself."""
    meshes(["SM_Hole_Crust_"])
    les, names = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), ["SM_Hole_Crust_%d" % k for k in range(8)]
    les.load_level(LEVEL)
    eas, have = actors()
    for n in names:
        put(eas, have, "Hole_" + n[len("SM_Hole_"):], eal.load_asset(MESH + "/" + n))
    log("placed", len(names), "saved", les.save_current_level())
    les.load_level("/Game/TheDrop/Maps/L_C_Collapse")
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if isinstance(a, unreal.TDNightLevel):
            had = [str(x) for x in a.get_editor_property("hide_meshes")]
            a.set_editor_property("hide_meshes", [unreal.Name(x) for x in had + [n for n in names if n not in had]])
            log("L_C_Collapse leaves out", len(a.get_editor_property("hide_meshes")), "meshes, before", len(had), "saved", les.save_current_level())


def rocks(eas, have):
    """The fallen blocks: export/hole/TD_Hole_Rocks.json, one instanced set."""
    path = SRC + "/TD_Hole_Rocks.json"
    if not os.path.exists(path):
        return
    data = json.load(open(path))
    act = have.get("TD_HoleRocks")
    if act is None:
        act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        act.set_actor_label("TD_HoleRocks")
    act.set_folder_path("Hole")
    batches, total = [], 0
    for b in data["batches"]:
        if not eal.does_asset_exist(MESH + "/" + b["mesh"]):
            warn("no mesh", b["mesh"])
            continue
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", eal.load_asset(MESH + "/" + b["mesh"]))
        tb.set_editor_property("collision", bool(b["collision"]))
        tb.set_editor_property("cull_distance", float(b.get("cull", 0)))
        tb.set_editor_property("cast_shadow", bool(b.get("shadow", True)))
        tb.set_editor_property("lumen_scene", bool(b.get("lumen", True)))
        tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(i[0], i[1], i[2]), rotation=unreal.Rotator(i[3], i[4], i[5]),
                                                               scale=unreal.Vector(i[6], i[7], i[8])) for i in b["items"]])
        batches.append(tb)
        total += len(b["items"])
    act.set_editor_property("batches", batches)
    act.rebuild()
    log("rocks:", total, "in", len(batches), "batches")


def probe():
    """How far the collision is from the shape, by rays from the middle of the hole; and what the meshes weigh."""
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
    pts = json.load(open(SRC + "/TD_Hole_Probe.json"))
    import statistics
    out = []
    for k, (o, d, r) in enumerate(pts["rays"]):
        a, b = unreal.Vector(*o), unreal.Vector(o[0] + d[0] * 5000, o[1] + d[1] * 5000, o[2] + d[2] * 5000)
        h = unreal.SystemLibrary.line_trace_single(world(), a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if h is None:
            out.append(None)
            continue
        t = h.to_tuple()
        out.append(t[3] - r)
        if abs(out[-1]) > 12.0:
            log("probe: off by %.0f cm at depth %.2f m, yaw %.1f" % (out[-1], -o[2] / 100.0, math.degrees(math.atan2(d[1], d[0]))))
    hit = [x for x in out if x is not None]
    log("probe: %d rays, %d hit, off by median %.1f cm, 95%% within %.1f, worst %.1f" % (
        len(out), len(hit), statistics.median(abs(x) for x in hit) if hit else -1,
        sorted(abs(x) for x in hit)[int(len(hit) * 0.95)] if hit else -1, max((abs(x) for x in hit), default=-1)))


def main():
    only = [x for x in os.environ.get("TD_HOLE_ONLY", "").lower().split(",") if x] or ["textures", "material", "meshes", "manmade", "rocks", "place"]
    if "assets" in only:
        only += ["textures", "material", "meshes", "manmade", "rocks"]
    pick = [x for x in os.environ.get("TD_HOLE_MESHES", "").split(",") if x]
    for d in (DIR, TEX, MATS, MESH):
        if not eal.does_directory_exist(d):
            eal.make_directory(d)
    if "textures" in only:
        textures()
    if "material" in only:
        materials()
    if "trickle" in only:
        trickle_material()
    if "meshes" in only:
        meshes(pick or ["SM_Hole_Wall_", "SM_Hole_Floor", "SM_Hole_Pool"])
    if "manmade" in only:
        meshes(["SM_Hole_Man_"])
    if "rocks" in only:
        meshes(["SM_Hole_Rock_"], 1.5)                      # they are scaled up to four times
    if "place" in only:
        place()
    if "crust" in only:
        crust()
    if "probe" in only:
        probe()
    log("done:", ",".join(only))


if not os.environ.get("TD_HOLE_NO_RUN"):
    try:
        main()
    except Exception:  # noqa
        import traceback
        for line in traceback.format_exc().splitlines():
            unreal.log_error("%s FAILED %s" % (TAG, line))
    finally:
        unreal.SystemLibrary.quit_editor()
