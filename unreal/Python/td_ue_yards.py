"""THE DROP - Low Bank's back yards in the level: walls, gates, wings, paving, sheds, washing and junk.

Headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_yards.py -unattended

First, in Blender: td_yard_kit.py -- export; and, in plain Python: td_yard_plots.py (the plots) and td_yard_layout.py (what
stands on them). Run td_ue_roofs.py once before this: it makes the grunge texture, M_Roof_Prop and M_Yard_Brick, and this
script borrows its helpers. Then
1. export/yards/SM_Yard_*.fbx -> /Game/TheDrop/City/Yards (only files that changed);
2. M_Yard_Ground: flags, concrete, brick paving, earth, setts and gravel, laid out in the world, chosen by the mesh;
3. the actor TD_Yards from export/yards/TD_Yards_Placed.json. Safe to run again: it replaces, never adds twice.
TD_YARDS_ONLY=nolevel does steps 1 and 2 (it touches no level), =place step 3 and whatever mesh has changed.
TD_YARDS_WITH_ROOFS=1 does all of td_ue_roofs.py first, in the same editor.
"""
import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_ROOFS_NO_RUN"] = "1"
sys.modules.pop("td_ue_roofs", None)                        # the newest version, whatever ran in this editor before
import td_ue_roofs as R  # noqa: E402

del os.environ["TD_ROOFS_NO_RUN"]                          # td_ue_roofs.py may run after this in the same editor
R.TAG = TAG = "[TD yards]"
SRC = os.path.join(R.ROOT, "export", "yards")
DST = "/Game/TheDrop/City/Yards"
MATS = DST + "/Materials"
# nothing to bump into: thin, soft or hanging things
SOFT = ("Washing", "Rotary", "Pots", "Bikes", "Toys", "TableSet", "Barbecue", "Ladder")

GROUND_HLSL = r"""
// What lies underfoot behind the houses, by the mesh's own number (UV2.x): 0 stone flags, 1 poured concrete, 2 brick
// paving, 3 trodden earth, 4 setts in the back lanes (laid across the lane, a channel down the middle, patched with
// asphalt), 5 gravel. All of it uneven, stained and green where nobody walks.
int kind = (int)(TS.x + 0.5);
float2 p = kind == 4 ? PL.xy * 0.01 : WPos.xy * 0.01;
float cloud = GA.g, clump = GA.a, broad = GC.g, grain = GB.r, fine = GB.a;
float h0 = frac(sin(Rnd * 312.71 + 0.7) * 43758.5453);
float wob = (GB.g - 0.5) * 0.02;
float3 base = float3(0.16, 0.15, 0.135);
float rough = 0.92, joint = 0.0;
float2 tilt = float2(0.0, 0.0);
if (kind == 0 || kind == 2)
{
    float rh = kind == 0 ? 0.60 : 0.075, rw = kind == 0 ? 0.75 : 0.225;
    float2 q = kind == 2 && h0 > 0.5 ? p.yx : p;
    float row = floor(q.y / rh);
    float r1 = frac(sin(row * 78.233 + 3.1) * 43758.5453);
    float sh = kind == 0 ? r1 * 5.0 : 0.5 * fmod(abs(row), 2.0) * rw;
    float w = kind == 0 ? lerp(0.55, 0.95, r1) : rw;
    float col = floor((q.x + sh) / w);
    float2 f = float2(q.x + sh - col * w, q.y - row * rh);
    float a = frac(sin(dot(float2(col, row), float2(12.9898, 78.233))) * 43758.5453), b = frac(a * 57.3 + 0.17), c = frac(a * 131.7 + 0.61);
    float e = min(min(f.x, w - f.x), min(f.y, rh - f.y)) + wob * (kind == 0 ? 0.6 : 0.2);
    joint = 1.0 - smoothstep(kind == 0 ? 0.004 : 0.003, kind == 0 ? 0.014 : 0.008, e);
    if (kind == 0) base = lerp(float3(0.150, 0.140, 0.118), float3(0.205, 0.195, 0.175), a) * (c > 0.90 ? 0.72 : 1.0);
    else base = lerp(float3(0.115, 0.055, 0.040), float3(0.165, 0.085, 0.060), a) * (c > 0.85 ? 0.65 : 1.0);
    if (kind == 0 && b > 0.86)
    {   // this one is cracked across
        float cr = abs((f.x - w * 0.5) * 0.8 + (f.y - rh * 0.5) * (c - 0.5) * 2.0 + wob * 1.8);
        joint = max(joint, 1.0 - smoothstep(0.001, 0.006, cr));
    }
    tilt = (float2(a, b) - 0.5) * (kind == 0 ? 0.05 : 0.09);
    base *= lerp(0.80, 1.14, cloud) * lerp(0.92, 1.08, grain);
}
else if (kind == 1)
{   // bays of about 2.4 m, trowelled, crazed and stained
    float2 q = p + (h0 - 0.5) * 3.0, c = floor(q / 2.4), f = q - c * 2.4;
    float a = frac(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453);
    float e = min(min(f.x, 2.4 - f.x), min(f.y, 2.4 - f.y)) + wob * 0.5;
    joint = 1.0 - smoothstep(0.004, 0.014, e);
    base = lerp(float3(0.165, 0.158, 0.143), float3(0.215, 0.208, 0.19), a) * lerp(0.70, 1.15, cloud) * lerp(0.93, 1.07, grain);
    float crack = 1.0 - smoothstep(0.0, 0.010, abs(GC.g - 0.5 + (GA.g - 0.5) * 0.10));                      // along one level of the clouds
    joint = max(joint, crack * step(0.55, a) * 0.9);
    float oil = smoothstep(0.80, 0.93, GC.a * 0.6 + broad * 0.45) * step(0.5, h0);
    base = lerp(base, float3(0.022, 0.020, 0.018), oil * 0.7);
    rough = lerp(0.90, 0.55, oil);
}
else if (kind == 3)
{
    base = lerp(float3(0.070, 0.052, 0.036), float3(0.115, 0.092, 0.066), cloud) * lerp(0.75, 1.2, grain);
    base = lerp(base, float3(0.20, 0.185, 0.16), smoothstep(0.93, 0.98, fine) * 0.8);                      // small stones
    rough = 0.96;
    tilt = (float2(GB.g, GB.b) - 0.5) * 0.35;
}
else if (kind == 4)
{
    float rw = 0.115, row = floor(p.x / rw), r1 = frac(sin(row * 41.7) * 4375.85);
    float len = 0.20, col = floor((p.y + r1 * len) / len);
    float2 f = float2(p.x - row * rw, p.y + r1 * len - col * len);
    float a = frac(sin(dot(float2(col, row), float2(12.9898, 78.233)) + h0 * 40.0) * 43758.5453), b = frac(a * 57.3 + 0.17);
    float e = min(min(f.x, rw - f.x), min(f.y, len - f.y)) + wob * 0.25;
    joint = 1.0 - smoothstep(0.004, 0.013, e);
    base = lerp(float3(0.085, 0.082, 0.080), float3(0.165, 0.155, 0.14), a) * (b > 0.88 ? float3(1.15, 0.92, 0.78) : float3(1.0, 1.0, 1.0));
    base *= lerp(0.80, 1.12, cloud) * lerp(0.92, 1.08, grain);
    tilt = float2((f.x / rw - 0.5) * 0.42, (f.y / len - 0.5) * 0.28) + (float2(a, b) - 0.5) * 0.10;        // worn round
    rough = lerp(0.62, 0.80, b);
    // asphalt where somebody has dug the lane up and not put the setts back
    float dug = smoothstep(0.60, 0.63, broad * 0.75 + h0 * 0.28 + (GA.g - 0.5) * 0.10);
    float3 tar = float3(0.045, 0.045, 0.047) * lerp(0.7, 1.5, grain);
    base = lerp(base, tar, dug);
    joint *= 1.0 - dug;
    tilt *= 1.0 - dug;
    rough = lerp(rough, 0.92, dug);
    float gut = 1.0 - smoothstep(0.10, 0.30, abs(p.y));                                                    // black silt in the channel
    base = lerp(base, float3(0.030, 0.027, 0.022), gut * 0.65);
}
else
{
    float s = smoothstep(0.15, 0.75, grain);
    base = lerp(float3(0.060, 0.055, 0.047), lerp(float3(0.20, 0.185, 0.155), float3(0.26, 0.25, 0.235), fine), s) * lerp(0.80, 1.15, cloud);
    tilt = (float2(grain, fine) - 0.5) * 0.55;
}
base *= VC;
base = lerp(base, float3(0.030, 0.027, 0.022), joint * 0.85);
// dirt in the corners; moss and algae in the joints, along the edges and in broad patches that never dry
float dirt = saturate((1.0 - Sky) * 1.1 + smoothstep(0.55, 0.9, broad) * 0.25);
base = lerp(base, float3(0.045, 0.040, 0.031), dirt * 0.5);
float green = smoothstep(0.82, 1.06, clump * 0.52 + joint * 0.30 + (1.0 - Sky) * 0.45 + (broad - 0.5) * 0.65 + (h0 - 0.5) * 0.30 + (kind == 3 ? 0.12 : 0.0));
base = lerp(base, lerp(float3(0.034, 0.048, 0.015), float3(0.085, 0.095, 0.030), fine), green * 0.82);
OutRough = lerp(rough, 0.96, max(green, joint * 0.8));
OutN = normalize(float3(tilt.x * (1.0 - green), tilt.y * (1.0 - green), 1.0));
return base;
"""


def mat_ground(G):
    m = R.material("M_Yard_Ground", MATS)
    u = unreal
    ga, gb, gc = R.tex(m, G, R.world_uv(m, 2.3, y=-300), y=-300), R.tex(m, G, R.world_uv(m, 0.55, y=-50), y=-50), R.tex(m, G, R.world_uv(m, 9.0, y=200), y=200)
    vc = R.ex(m, u.MaterialExpressionVertexColor, -1400, 350)
    c = R.node(m, GROUND_HLSL, "TD yard ground",
               {"WPos": R.ex(m, u.MaterialExpressionWorldPosition, -900, 500), "PL": R.local_position(m), "VC": vc, "Sky": (vc, "A"), "TS": R.uv(m, 1.0, 2, -1400, 500),
                "Rnd": R.ex(m, u.MaterialExpressionPerInstanceRandom, -900, 850), "GA": (ga, "RGBA"), "GB": (gb, "RGBA"), "GC": (gc, "RGBA")},
               (("OutRough", R.OUTT.CMOT_FLOAT1), ("OutN", R.OUTT.CMOT_FLOAT3)))
    return R.finish(m, c, R.pick(m, c, "OutRough"), 0.7, True, normal=(c, "OutN"))


def main():
    only = os.environ.get("TD_YARDS_ONLY", "").lower()
    both = bool(os.environ.get("TD_YARDS_WITH_ROOFS"))
    if both:
        R.TAG = "[TD roofs]"
        R.main()
        R.TAG = TAG
    names = [n[:-4] for n in sorted(os.listdir(SRC)) if n.startswith("SM_Yard_") and n.endswith(".fbx")]
    mats = R.load_materials()
    if not all(mats.values()):
        raise RuntimeError("run td_ue_roofs.py first: it makes %s" % [k for k, v in mats.items() if not v])
    ground = MATS + "/M_Yard_Ground"
    mats["M_Yard_Ground"] = R.eal.load_asset(ground) if only == "place" and R.eal.does_asset_exist(ground) else mat_ground(R.grunge())
    mats["M_City_Window"] = R.eal.load_asset(R.CITY_MATS + "/M_City_Window")
    meshes = R.import_meshes(SRC, DST, names, mats, collide=[n for n in names if not any(s in n for s in SOFT)])
    if only == "nolevel":
        R.log("done (level untouched)")
        return
    with open(os.path.join(SRC, "TD_Yards_Placed.json")) as f:
        placed = json.load(f)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not both and not les.load_level(R.LEVEL):           # td_ue_roofs.py has just opened and saved it
        raise RuntimeError("could not load " + R.LEVEL)
    R.place("TD_Yards", placed, meshes)
    R.log("saved %s; done" % les.save_current_level())


if not os.environ.get("TD_YARDS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
