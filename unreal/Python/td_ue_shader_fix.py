"""THE DROP - small repairs to the code inside saved materials, without making them anew. The scripts that make them have the same text.

  q.ue("unreal/Python/td_ue_shader_fix.py", tag="[TD paint]", who="lead", level=False, env={"TD_FIX": "paint,slate"})

paint: the pack cars' own yellow showed as a line round the windows. The paint is found by the texture's metal-rough map, and in that map's small copies the
  edge between lacquer and black trim is neither. Whatever has a loud colour of its own on the bodywork is paint, too (td_ue_city.py, CAR_BODY_HLSL).
cars: the dust on the roofs of the parked cars and on the bins lay in spots like a leopard's. On smooth lacquer it is a film, thicker here and thinner there
  (td_ue_l2_dust.py, COVER_HLSL).
slate: the dust on the fallen slates lay in clouds and read as camouflage: a film now, with grain and scratches (td_ue_cornershop.py, SLATE_HLSL).
"""
import os

import unreal

mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
OLD = "float paint = saturate(max(UsePal, saturate((0.25 - MR.g) * 20.0) * saturate((0.10 - MR.b) * 30.0) * Body));"
NEW = OLD + "\nfloat most = max(T.r, max(T.g, T.b));\npaint = max(paint, saturate(((most - min(T.r, min(T.g, T.b))) / max(most, 0.02) - 0.35) * 5.0) * Body);     // the pack's own loud colour, at the edge of the trim"


def log(m):
    unreal.log("[TD paint] " + str(m))


def nodes(m):
    todo = [mel.get_material_property_input_node(m, p) for p in (MP.MP_MATERIAL_ATTRIBUTES, MP.MP_BASE_COLOR, MP.MP_ROUGHNESS)]
    seen = []
    while todo:
        e = todo.pop()
        if e and e not in seen:
            seen.append(e)
            todo += list(mel.get_inputs_for_material_expression(m, e))
    return seen


def fix(paths, change):
    for path in paths:
        m = eal.load_asset(path)
        if not m:
            log(path + ": not there")
            continue
        n = 0
        for e in nodes(m):
            if isinstance(e, unreal.MaterialExpressionCustom):
                code = str(e.get_editor_property("code"))
                new = change(code)
                if new != code:
                    e.set_editor_property("code", new)
                    n += 1
        if n:
            mel.recompile_material(m)
            eal.save_loaded_asset(m)
        log("%s: %d changed of %d nodes" % (path.split("/")[-1], n, len(nodes(m))))


SLATE_FROM = "// A Welsh slate off a roof"
SLATE = r"""// A Welsh slate off a roof: split in shallow steps, grey and blue, scratched where it slid, and the dust of the collapse on it as a film, with grain and not in clouds.
float2 P = WP.xy + WP.z * float2(0.31, 0.53);
float A = W.Fbm(P / 31.0, 3), B = W.Fbm(P / 4.2 + 7.0, 4), C = W.Noise(P / 0.35), Step = frac(4.0 * A + 0.5 * B);
float Lip = smoothstep(0.0, 0.05, Step) * (1 - smoothstep(0.93, 1.0, Step));
float Film = saturate(Dusty + 0.40 * (A - 0.5) + 0.55 * (B - 0.5) + 0.50 * (C - 0.5));
float Dust = lerp(0.30, 0.68, Film) * saturate(2.0 * N.z - 0.6);
float Scratch = smoothstep(0.80, 0.95, W.Noise(float2(dot(P, float2(0.8, 0.6)) / 0.16, dot(P, float2(-0.6, 0.8)) / 11.0)));
float3 Stone = lerp(float3(0.045, 0.049, 0.058), float3(0.098, 0.102, 0.112), saturate(0.25 + 0.8 * B)) * lerp(0.6, 1.0, Lip) + 0.05 * Scratch;
OutRough = lerp(0.50 + 0.2 * B, 0.94, Dust);
float2 Tilt = float2(W.Fbm((P + float2(0.6, 0)) / 4.2 + 7.0, 4), W.Fbm((P + float2(0, 0.6)) / 4.2 + 7.0, 4)) - B;
OutNormal = normalize(N - float3(Tilt * 0.7, 0));
return lerp(Stone, float3(0.205, 0.182, 0.155) * (0.80 + 0.28 * B + 0.16 * C), Dust * (1.0 - 0.5 * Scratch));
"""

DRIFT = "float drift = smoothstep(0.88, 1.30, m + (l - 1.0) * 0.10);"
EVEN = "float drift = smoothstep(0.62, 1.60, m + (l - 1.0) * 0.10);      // on smooth lacquer no drifts, a film that is thicker here and thinner there"
TOP = "lerp(clamp(film, 0.22, 0.76), 0.92, drift)"
COAT = "lerp(clamp(film, 0.58, 0.80), 0.90, drift)"

what = os.environ.get("TD_FIX", "").split(",")
if "cars" in what:
    fix(["/Game/TheDrop/Environment/L2/Materials/Dust/M_City_%s_Dust" % n for n in ("CarPBRRepaint", "CarPBR", "CarGlass", "Bin240")], lambda c: c.replace(DRIFT, EVEN).replace(TOP, COAT) if DRIFT in c else c)
if "paint" in what:
    fix(["/Game/TheDrop/City/Materials/M_City_CarPBRRepaint", "/Game/TheDrop/City/Materials/M_City_CarPBR", "/Game/TheDrop/Environment/L2/Materials/Dust/M_City_CarPBRRepaint_Dust",
         "/Game/TheDrop/Environment/L2/Materials/Dust/M_City_CarPBR_Dust"], lambda c: c.replace(OLD, NEW) if OLD in c and "loud colour" not in c else c)
if "slate" in what:
    fix(["/Game/TheDrop/Environment/Dalton/M_Dalton_Slate", "/Game/TheDrop/Environment/Dalton/M_Dalton_SlateDust"], lambda c: c[:c.index(SLATE_FROM)] + SLATE if SLATE_FROM in c else c)
log("done")
