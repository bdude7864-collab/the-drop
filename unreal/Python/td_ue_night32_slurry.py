"""THE DROP - what the drill of mission 3.2 brings with it: grey slurry that runs out round the edge of the hole, breaks up on its way down, jumps where it lands and spreads over the floor.

  tools\\td ue unreal/Python/td_ue_night32_slurry.py --tag "[TD slurry]" --no-level

Brings in SM_Night32_Slurry (blender/night32/td_night32_things.py slurry) and makes M_Night32_Slurry with a child for each of its slots. TDMissionNightWork moves three numbers in them: Amount, how much of
it still runs (1 while it drills), Spread, how far the puddle has got, and Glow, the lamp at the upper end of the hole.
"""
import os
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "td_ue_up_look.py"), encoding="utf-8") as f:
    code = f.read()
U = {"__file__": os.path.join(HERE, "td_ue_up_look.py"), "__name__": "td_ue_up_look"}
exec(compile(code[:code.index("\ndef water():")], "td_ue_up_look.py", "exec"), U)              # its helpers, without the water
with open(os.path.join(HERE, "td_ue_river27_rock.py"), encoding="utf-8") as f:
    code = f.read()
K = {"__file__": os.path.join(HERE, "td_ue_river27_rock.py"), "__name__": "td_ue_river27_rock"}
exec(compile(code[:code.rindex("\ntry:\n    main()")], "td_ue_river27_rock.py", "exec"), K)      # and what brings a mesh in

TAG = K["TAG"] = "[TD slurry]"
DEST = K["DEST"] = "/Game/TheDrop/Props/Night32"
MATS = U["DIR"] = DEST + "/Materials"
eal, mel, X, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal, unreal.MaterialProperty
F1, F3, F4 = U["FLOAT1"], U["FLOAT3"], U["FLOAT4"]

RUNS = r"""
struct TDSlurry
{
    // in whole numbers, see M_Up45_Fall: a hash made of fractions differs from itself across an edge
    float H(float2 p) { uint2 q = uint2(int2(floor(p + 0.01))) * uint2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n = (n ^ (n >> 15)) * 2246822519u; return float(n >> 8) / 16777215.0; }
    float N(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
    // when it left the hole, what is now at this height: it falls faster and faster, and so it is drawn out
    float Left(float z, float T) { float d = max(0.0, 2.10 - z); return T - (sqrt(0.4225 + 19.62 * d) - 0.65) / 9.81; }
    float Gust(float lane, float t) { return 0.55 * N(float2(lane * 17.3 + 1.0, t * 2.3)) + 0.45 * N(float2(lane * 5.7 + 40.0, t * 7.1)); }
    float Much(float lane, float t, float Amount) { return Amount * (lane < 0.5 ? 1.15 : 0.99 - 0.07 * lane) + 0.5 * (Gust(lane, t) - 0.5); }
    float Lump(float lane, float b, float t) { return 0.65 * N(float2(b * 1.7 + lane * 9.0, t * 11.0)) + 0.35 * N(float2(b * 3.6 + lane * 23.0, t * 29.0)); }
    float Pool(float2 p, float T, float Amount)
    {
        float2 g = p - float2(0.060, 0.050);
        float r = length(g);
        float ring = sin(36.0 * r - 12.0 * T + 1.6 * N(g * 9.0 + 4.0)) * exp(-r / 0.21) * saturate(r / 0.05);
        return 0.0042 * Amount * ring + 0.0042 * N(p * 8.0 + 3.0) + 0.0016 * N(p * 27.0 + 11.0);
    }
};
TDSlurry S;
"""
# what is there of it, and how it is dented: the mask, two slopes, and a shade
FACE = RUNS + r"""
if (Kind > 3.5) { return float4(1.0, 0.0, 0.0, S.N(UV * 60.0)); }                                      // the crust and the hole stand still
if (Kind > 2.5)
{
    // splash: how far round, how far out
    float q = UV.x * 34.0, L = floor(q), x = frac(q) - 0.5;
    float y = T * (2.6 + 1.2 * S.H(float2(L, 5.0))) - 0.9 * UV.y + 9.0 * S.H(float2(L, 3.0)), j = floor(y), v = frac(y) - 0.5;
    float r = S.H(float2(L + 7.0, j)), w = 0.05 + 0.10 * S.H(float2(L, j + 31.0));
    x -= 0.6 * (S.H(float2(L + 3.0, j)) - 0.5);
    float d = length(float2(x / w, v / 0.055));
    return float4(r < 0.42 * Amount + 0.03 && d < 1.0 ? 1.0 : 0.0, 0.0, 0.0, 0.5);
}
if (Kind > 1.5)
{
    float e = 0.006, h = S.Pool(UV, T, Amount);
    float2 warp = float2(S.N(UV * 2.1 + 5.0), S.N(UV * 2.1 + 17.0)) - 0.5;
    float swirl = 0.6 * S.N((UV + 0.35 * warp) * 5.0 - T * 0.02 * Amount) + 0.4 * S.N((UV + 0.5 * warp) * 17.0);
    return float4(1.0, (h - S.Pool(UV + float2(e, 0.0), T, Amount)) / e, (h - S.Pool(UV + float2(0.0, e), T, Amount)) / e, swirl);
}
float lane = floor(UV.x + 1e-3), a = saturate(UV.x - lane), t = S.Left(UV.y, T), Down = saturate((2.10 - UV.y) / 2.1);
if (Kind > 0.5)
{
    // drops: at this speed an eye sees each of them as a short thread
    float q = a * 38.0, L = floor(q) + 50.0 * lane, x = frac(q) - 0.5;
    float y = t * (4.0 + 2.5 * S.H(float2(L, 5.0))) + 9.0 * S.H(float2(L, 3.0)), j = floor(y), v = frac(y) - 0.5;
    float r = S.H(float2(L + 7.0, j)), w = 0.05 + 0.13 * S.H(float2(L, j + 31.0));
    x -= 0.6 * (S.H(float2(L + 3.0, j)) - 0.5);
    float d = length(float2(x / w, v / (0.016 + 0.018 * r)));
    return float4(r < (0.30 - 0.12 * lane) * Amount + 0.015 && d < 1.0 ? 1.0 : 0.0, 0.0, 0.0, 0.5);
}
float b = abs(2.0 * a - 1.0), C = S.Much(lane, t, Amount), Rag = S.N(float2(b * 3.0 + lane * 13.0, t * 21.0));
float There = (C - 0.16) - Down * Down * 1.35 * (1.0 - Rag) * max(C, 0.0);
float h = S.Lump(lane, b, t), e = 0.004;
float ha = S.Lump(lane, abs(2.0 * frac(a + 0.03) - 1.0), t), hz = S.Lump(lane, b, t + e);
return float4(saturate(There * 14.0 + 0.5), (h - ha) * 1.5, (h - hz) * 0.9, h);
"""
# strands swell and shrink with what runs in them; the puddle grows out from where it lands
MOVES = RUNS + r"""
if (Kind > 0.5) { return float3(0.0, 0.0, 0.0); }
float lane = floor(UV.x + 1e-3), a = saturate(UV.x - lane), t = S.Left(UV.y, T), Down = saturate((2.10 - UV.y) / 2.1);
float R = lane < 0.5 ? 3.4 : 1.3, C = S.Much(lane, t, Amount);
return N * R * (clamp(0.30 + 0.62 * C, 0.30, 1.15) - 1.0 + (0.25 + 0.55 * Down) * (S.Lump(lane, abs(2.0 * a - 1.0), t) - 0.5));
"""
GROWS = """if (Kind < 1.5 || Kind > 2.5) { return float3(0.0, 0.0, 0.0); }
float k = clamp(Spread, 0.05, 1.0);
return float3((L.xy - float2(6.0, 5.0)) * (k - 1.0), L.z > 0.0 ? L.z * (sqrt(k) - 1.0) : 0.0);"""


def make():
    m = U["fresh"]("M_Night32_Slurry")
    for k, v in dict(blend_mode=X.BlendMode.BLEND_MASKED, two_sided=True, has_pixel_animation=True, dithered_lod_transition=False).items():
        m.set_editor_property(k, v)
    ex, number, vector, custom, out, blend = U["maker"](m)
    uv, time = ex(X.MaterialExpressionTextureCoordinate, -1500, 0), ex(X.MaterialExpressionTime, -1500, 80)
    kind, amount, spread, glow = number("Kind", 0.0, 160), number("Amount", 1.0, 240), number("Spread", 1.0, 320), number("Glow", 0.0, 400)
    dark, light = vector("Dark", (0.062, 0.061, 0.056, 1.0), 480), vector("Light", (0.108, 0.105, 0.097, 1.0), 660)
    face = custom(FACE, F4, -1000, 0, {"UV": uv, "T": time, "Kind": kind, "Amount": amount})
    out(custom("return V.x;", F1, -560, -80, {"V": face}), MP.MP_OPACITY_MASK)
    out(custom("return normalize(float3(V.y, V.z, 1.0));", F3, -560, 40, {"V": face}), MP.MP_NORMAL)
    out(custom("float g = frac(sin(dot(floor(UV * 420.0), float2(12.9898, 78.233))) * 43758.5453); return lerp(Dark.rgb, Light.rgb, smoothstep(0.30, 0.70, V.w)) * (Kind > 1.5 ? 0.86 + 0.28 * g : 1.0);", F3, -560, 160,
               {"V": face, "UV": uv, "Dark": dark, "Light": light, "Kind": kind}), MP.MP_BASE_COLOR)
    out(custom("return Kind > 4.5 ? 0.95 : Kind > 3.5 ? 0.62 : Kind > 1.5 && Kind < 2.5 ? lerp(0.13, 0.36, smoothstep(0.35, 0.75, V.w)) : 0.16;", F1, -560, 320, {"V": face, "Kind": kind}), MP.MP_ROUGHNESS)
    out(custom("float r = length(UV); return Kind > 4.5 ? Glow * float3(0.86, 0.94, 1.0) * smoothstep(0.013, 0.006, r) : float3(0.0, 0.0, 0.0);", F3, -560, 480, {"UV": uv, "Glow": glow, "Kind": kind}), MP.MP_EMISSIVE_COLOR)
    moves = custom(MOVES, F3, -1000, 800, {"UV": uv, "T": time, "Kind": kind, "Amount": amount, "N": ex(X.MaterialExpressionVertexNormalWS, -1500, 900)})
    grows = custom(GROWS, F3, -1200, 1000, {"L": ex(X.MaterialExpressionLocalPosition, -1500, 1000), "Kind": kind, "Spread": spread})
    turned = ex(X.MaterialExpressionTransform, -900, 1000, transform_source_type=X.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=X.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    both = ex(X.MaterialExpressionAdd, -560, 900)
    for a, b, pin in ((grows, turned, ""), (moves, both, "A"), (turned, both, "B")):
        if not mel.connect_material_expressions(a, "", b, pin):
            raise RuntimeError("the way of the puddle")
    out(both, MP.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def main():
    m = make()
    looks = {}
    for name, kind, more in (("Stream", 0.0, {}), ("Drops", 1.0, {}), ("Slurry", 2.0, {}), ("Splash", 3.0, {}), ("Crust", 4.0, {}), ("Hole", 5.0, {"Dark": (0.004, 0.004, 0.004), "Light": (0.007, 0.007, 0.006)})):
        path = MATS + "/MI_Night32S_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_Night32S_" + name, MATS, X.MaterialInstanceConstant, X.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.set_material_instance_scalar_parameter_value(i, "Kind", kind)
        for k, v in more.items():
            mel.set_material_instance_vector_parameter_value(i, k, X.LinearColor(v[0], v[1], v[2], 1.0))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        looks[name] = i
    K["bring"]([("SM_Night32_Slurry", os.path.join(K["ROOT"], "export", "night32", "SM_Night32_Slurry.fbx"))])
    s = eal.load_asset(DEST + "/SM_Night32_Slurry")
    slots = [str(q.material_slot_name) for q in s.get_editor_property("static_materials")]
    for i, k in enumerate(slots):
        s.set_material(i, looks[k.split(".")[0]])
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    K["log"]("slurry: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm" % (slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


try:
    main()
    K["log"]("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()