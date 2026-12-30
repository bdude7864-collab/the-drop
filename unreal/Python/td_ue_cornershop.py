"""THE DROP - mission 1.7's level, L_M1_CornerShop: the piece of Dalton Street that lies 90 m down in the hole, the water at its lower end, and Mr Okafor's
corner shop beyond it.

    TD_CORNER=assets,water,level (default assets,level): the meshes, the water's material, the level.

  q.ue("unreal/Python/td_ue_cornershop.py", tag="[TD corner]", who="lead", level=True, env={"TD_CORNER": "level"}, timeout=1200)

The street, its footway before the shop and the rubble come from blender/td_dalton_drop.py, the shop from blender/shop (td_ue_shop.py puts it here), the night
from td_ue_edge.py through td_ue_bus41.py. Two frames, both in metres:
  D(s, q, up)   s down the street from the end below the rope, q to the right, up from the road: it falls by 4.5 degrees
  S(x, y, z)    the shop's own, as in Blender: x into the shop, y to the left, z up from its floor: it leans back by 7 degrees
"""
import json
import math
import os
import random
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_BUS41_NO_RUN"] = os.environ["TD_UE_L2_DUST_NO_RUN"] = "1"
import td_ue_bus41 as B  # noqa: E402
import td_ue_ring  # noqa: E402

E, F, H = B.E, B.F, B.H
TAG = "[TD corner]"
E.TAG = F.TAG = H.TAG = B.TAG = TAG
E.MARK = "TD_M17"
E.LEVEL = B.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M1_CornerShop"
V, R, M, eal, eas, les = unreal.Vector, unreal.Rotator, unreal.MathLibrary, B.eal, B.eas, B.les
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "dalton").replace("\\", "/")
DIR = "/Game/TheDrop/Environment/Dalton"
CUT, CITY, FRONTS = "/Game/TheDrop/Environment/Collapse/Materials/", "/Game/TheDrop/City/Meshes/", "/Game/TheDrop/City/Fronts/"
PLANE = "/Engine/BasicShapes/Plane"

DATA = json.load(open(SRC + "/TD_Dalton_Drop.json")) if os.path.exists(SRC + "/TD_Dalton_Drop.json") else None
FR = DATA["frame"] if DATA else None


def basis():
    a, r, phi, th = FR["along"], FR["right"], math.radians(FR["phi"]), math.radians(FR["theta"])
    p0 = V(*FR["p0"])
    d = dict(o=p0, a=V(a[0] * math.cos(phi), a[1] * math.cos(phi), -math.sin(phi)), r=V(r[0], r[1], 0.0), u=V(a[0] * math.sin(phi), a[1] * math.sin(phi), math.cos(phi)))
    # the shop's floor at its front wall: over the footway (2.25 m from the fold), a step up
    fold = p0 + d["a"] * (100.0 * FR["long"])
    s0 = V(fold.x + a[0] * 225.0, fold.y + a[1] * 225.0, fold.z + 48.7)
    s = dict(o=s0, x=V(a[0] * math.cos(th), a[1] * math.cos(th), math.sin(th)), y=V(-r[0], -r[1], 0.0), u=V(-a[0] * math.sin(th), -a[1] * math.sin(th), math.cos(th)))
    return d, s


if FR:
    DB, SB = basis()
    WATER = FR["fold"] + 97.0                                    # cm: 0.97 m deep where the street folds, knee-deep at the shop's door


def D(s, q, up=0.0):
    p = DB["o"] + DB["a"] * (100.0 * s) + DB["r"] * (100.0 * q) + DB["u"] * (100.0 * up)
    return (p.x, p.y, p.z)


def S(x, y, z):
    p = SB["o"] + SB["x"] * (100.0 * x) + SB["y"] * (100.0 * y) + SB["u"] * (100.0 * z)
    return (p.x, p.y, p.z)


def turn(yaw=0.0, pitch=0.0, roll=0.0):
    """A thing on the street: yaw 0 looks down it, + turns to the right. Lies as the street lies."""
    base = M.make_rot_from_xz(DB["a"], DB["u"])
    return M.compose_rotators(R(roll=roll, pitch=pitch, yaw=yaw), base)


def in_shop(p):
    """A place in the level, in the shop's frame (metres)."""
    d = p - SB["o"]
    return tuple(0.01 * M.dot_vector_vector(d, SB[k]) for k in ("x", "y", "u"))


def shop_turn(roll=0.0, pitch=0.0, yaw=0.0):
    """Blender's roll, pitch, yaw in the shop's frame."""
    base = M.make_rot_from_xz(SB["x"], SB["u"])
    return M.compose_rotators(R(roll=roll, pitch=-pitch, yaw=-yaw), base)


def piece(path, label, at, rot=None, folder="Dalton/Street", tags=(), scale=1.0, mats=None, collide=True, loose=False):
    a = E.mesh(path, label, at, 0.0, folder, tags, scale, mats, collide)
    if a is None:
        unreal.log_warning("%s %s is not there" % (TAG, path))
        return None
    if rot is not None:
        a.set_actor_rotation(rot, False)
    if loose:
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return a


def bounds(path):
    b = eal.load_asset(path).get_bounding_box()
    return b.min, b.max


# ------------------------------------------------------------------ assets
def assets():
    for name in ("SM_Dalton_Street", "SM_Dalton_Foot"):
        task, ui = unreal.AssetImportTask(), unreal.FbxImportUI()
        for k, v in (("import_materials", False), ("import_textures", False), ("import_mesh", True), ("import_as_skeletal", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH), ("automated_import_should_detect_type", False)):
            ui.set_editor_property(k, v)
        for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
            ui.static_mesh_import_data.set_editor_property(k, v)
        for k, v in (("filename", SRC + "/" + name + ".fbx"), ("destination_path", DIR), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
            task.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        m = eal.load_asset(DIR + "/" + name)
        for i, s in enumerate(m.get_editor_property("static_materials")):
            slot = str(s.get_editor_property("material_slot_name"))
            mat = eal.load_asset(CUT + slot)
            if mat is None:
                unreal.log_warning("%s %s: no material %s" % (TAG, name, slot))
            m.set_material(i, mat)
        m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(m, False)
        lo, hi = bounds(DIR + "/" + name)
        unreal.log("%s %s from %.0f %.0f %.0f to %.0f %.0f %.0f, %d triangles" % (TAG, name, lo.x, lo.y, lo.z, hi.x, hi.y, hi.z, m.get_num_triangles(0)))
    H.SRC, H.MESH = SRC, DIR
    H.meshes(["SM_Dalton_Ground"])
    milk()
    unreal.log("%s assets are in" % TAG)


NOISE_HLSL = r"""
struct FDW
{
	float Hash(float2 p) { p -= 289 * floor(p / 289); p = frac(p * float2(123.34, 345.45)); p += dot(p, p + 34.345); return frac(p.x * p.y); }      // small numbers first: far from the world's middle single precision runs out
	float2 Way(float2 i) { float a = 6.2832 * Hash(i); return float2(cos(a), sin(a)); }
	// slopes instead of heights at the corners, and every octave turned: no squares to be seen
	float Noise(float2 p)
	{
		float2 i = floor(p), f = frac(p), u = f * f * f * (f * (f * 6 - 15) + 10);
		float a = dot(Way(i), f), b = dot(Way(i + float2(1, 0)), f - float2(1, 0)), c = dot(Way(i + float2(0, 1)), f - float2(0, 1)), d = dot(Way(i + 1), f - 1);
		return 0.5 + 0.72 * lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
	}
	float Fbm(float2 p, int n) { float a = 0.5, r = 0; for (int k = 0; k < n; ++k) { r += a * Noise(p); p = float2(1.62 * p.x + 1.22 * p.y, 1.62 * p.y - 1.22 * p.x) + 17.7; a *= 0.5; } return r / 0.97; }
	float2 Wave(float2 p, float2 d, float len, float slope, float t) { float k = 6.2832 / len; return d * slope * cos(dot(p, d) * k + t * sqrt(981.0 * k)); }
} W;
"""

WATER_HLSL = NOISE_HLSL + r"""
// Flood water that has stood for an hour: nearly still, a slow shiver from the rock drips, drifts of brick dust and what floats on it.
float2 P = WP.xy;
float2 Bend = 26.0 * float2(W.Fbm(P / 210.0, 5), W.Fbm(P / 210.0 + 9.1, 5));
float2 Q = P + Bend;
float Calm = 0.35 + 0.65 * W.Noise(P / 340.0 + T * 0.013);
float2 S = W.Wave(Q, normalize(float2(0.8, 0.6)), 231.0, 0.0048, T) + W.Wave(Q, normalize(float2(-0.5, 0.86)), 147.0, 0.0046, T) + W.Wave(Q, normalize(float2(0.2, -0.98)), 83.0, 0.0050, T)
	+ W.Wave(Q, normalize(float2(-0.93, -0.36)), 47.0, 0.0046, T) + W.Wave(Q, normalize(float2(0.62, -0.78)), 29.0, 0.0040, T);
S *= Calm;
float Far = saturate(1 - length(Eye - WP) / 2600.0);
// a skin of dust: drawn out the way the water creeps, torn at its edges and full of small holes, with a thinner veil round it
float Px = 0.0011 * length(Eye - WP), Near = saturate(1 - 0.5 * Px);
float2 D = P / 100.0 + 0.10 * float2(sin(T * 0.05), cos(T * 0.041));
float2 Curl = float2(W.Fbm(D * 0.8 + 3.1, 5), W.Fbm(D * 0.8 + 11.7, 5));
float2 F = D + 0.9 * Curl;
float Film = W.Fbm(D * 0.5 + 2.2 * Curl, 5) - 0.640 + 0.80 * (W.Fbm(float2(1.6 * F.x + 0.6 * F.y, 6.5 * F.y - 2.4 * F.x), 5) - 0.5) + 0.42 * Near * (W.Fbm(P / 5.0, 4) - 0.5);
float Rim = 0.010 + 0.02 * Px;
float Holes = lerp(0.85, smoothstep(0.30, 0.40, 0.6 * W.Noise(P / 1.9 + float2(4.0 * Curl.x, 0)) + 0.4 * W.Noise(P / 0.8) + 0.9 * clamp(Film, 0.0, 0.2)), Near);
float Thin = 0.45 + 0.55 * smoothstep(0.28, 0.74, W.Fbm(float2(9.0 * F.x, 30.0 * F.y - 8.0 * F.x), 3));
float Veil = smoothstep(-0.13, 0.05, Film) * (0.4 + 0.6 * W.Fbm(P / 2.6, 3));
float Skin = max(smoothstep(-Rim, Rim, Film) * Holes * Thin, 0.30 * Veil);
// crumbs of wood, paper and leaf, no two alike
float2 G = P / 7.5 + 0.5 * Bend / 26.0, I = floor(G), L = frac(G) - 0.5;
float H = W.Hash(I + 5.3), Bit = 0;
if (H > 0.95 - 0.05 * smoothstep(-0.16, 0.08, Film))
{
	float2 O = (float2(W.Hash(I + 1.7), W.Hash(I + 8.9)) - 0.5) * 0.6, E = L - O + 0.11 * (float2(W.Noise(P / 0.9 + 31.0 * H), W.Noise(P / 0.9 + 77.7)) - 0.5);
	float A = W.Hash(I + 2.2) * 6.28, Big = W.Hash(I + 3.1);
	E = float2(E.x * cos(A) + E.y * sin(A), lerp(1.1, 3.6, W.Hash(I + 6.6)) * (E.y * cos(A) - E.x * sin(A)));
	Bit = smoothstep(0.17, 0.13, length(E) / (0.22 + 0.95 * Big * Big)) * Far;
}
OutOpacity = saturate(max(0.18 * Skin, Bit));
OutRough = lerp(0.045 + 0.03 * (1 - Far), 0.62, saturate(max(0.9 * Skin, Bit)));
OutNormal = normalize(float3(-S.x, -S.y, 1));
return lerp(float3(0.070, 0.056, 0.042), lerp(float3(0.034, 0.023, 0.014), float3(0.010, 0.009, 0.008), W.Hash(I + 9.4)), Bit) * lerp(0.7, 1.2, W.Noise(P / 3.0));
"""


def water_material():
    """Turbid water one can see into: the white line of the road shows through it where it is not deep."""
    m = H.fresh_material("M_Dalton_Water")
    H.prop(m, "tangent_space_normal", False)
    c = H.custom(m, WATER_HLSL, "TD water", ["WP", "Eye", "T"], [("OutOpacity", H.F1), ("OutRough", H.F1), ("OutNormal", H.F3)])
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -900, -200), c, "WP")
    H.link(H.ex(m, unreal.MaterialExpressionCameraPositionWS, -900, -100), c, "Eye")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -900, 0), c, "T")
    for pin, to in (("", H.MP.MP_BASE_COLOR), ("OutOpacity", H.MP.MP_OPACITY), ("OutRough", H.MP.MP_ROUGHNESS), ("OutNormal", H.MP.MP_NORMAL)):
        H.mel.connect_material_property(c, pin, to)
    H.mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -300, 260, r=0.255), "", H.MP.MP_SPECULAR)
    out = H.ex(m, unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 200, 420)
    names = [str(n) for n in H.mel.get_material_expression_input_names(out)]
    unreal.log("%s water pins: %s" % (TAG, names))
    for k, v in (("Scattering", (0.0040, 0.0034, 0.0025)), ("Absorption", (0.0042, 0.0050, 0.0074))):
        pin = next((n for n in names if n.replace(" ", "").startswith(k)), None)
        if pin is None:
            unreal.log_warning("%s water: no pin %s" % (TAG, k))
            continue
        H.link(H.ex(m, unreal.MaterialExpressionConstant3Vector, -100, 400, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0)), out, pin)
    H.prop(m, "shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)      # last: without the pins above it does not compile
    H.mel.recompile_material(m)
    path = DIR + "/M_Dalton_Water"
    if m.get_path_name().split(".")[0] != path:
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
        eal.rename_asset(m.get_path_name().split(".")[0], path)
    eal.save_asset(path, False)
    unreal.log("%s the water's material is in" % TAG)


SLATE_HLSL = NOISE_HLSL + r"""
// A Welsh slate off a roof: split in shallow steps, grey and blue, scratched where it slid, and the dust of the collapse on it as a film, with grain and not in clouds.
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


def slate_material(name, dusty):
    path = DIR + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    H.mel.delete_all_material_expressions(m)
    H.prop(m, "tangent_space_normal", False)
    c = H.custom(m, SLATE_HLSL, "TD slate", ["WP", "N", "Dusty"], [("OutRough", H.F1), ("OutNormal", H.F3)])
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -900, -200), c, "WP")
    H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -900, -100), c, "N")
    H.link(H.ex(m, unreal.MaterialExpressionConstant, -900, 0, r=dusty), c, "Dusty")
    for pin, to in (("", H.MP.MP_BASE_COLOR), ("OutRough", H.MP.MP_ROUGHNESS), ("OutNormal", H.MP.MP_NORMAL)):
        H.mel.connect_material_property(c, pin, to)
    H.mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    H.mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


def milk():
    looks = {"M_Dalton_Milk": ((0.66, 0.63, 0.56), 0.07, 0.0), "M_Dalton_Glass": ((0.10, 0.115, 0.11), 0.04, 0.0), "M_Dalton_Foil": ((0.72, 0.72, 0.74), 0.24, 1.0)}
    for k, v in looks.items():
        plain(k, *v)
    slate_material("M_Dalton_Slate", 0.36)
    slate_material("M_Dalton_SlateDust", 0.55)
    for name in ("SM_Dalton_Milk", "SM_Dalton_Slates"):
        task, ui = unreal.AssetImportTask(), unreal.FbxImportUI()
        for k, v in (("import_materials", False), ("import_textures", False), ("import_mesh", True), ("import_as_skeletal", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH), ("automated_import_should_detect_type", False)):
            ui.set_editor_property(k, v)
        ui.static_mesh_import_data.set_editor_property("combine_meshes", True)
        for k, v in (("filename", SRC + "/" + name + ".fbx"), ("destination_path", DIR), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
            task.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        m = eal.load_asset(DIR + "/" + name)
        for i, k in enumerate(m.get_editor_property("static_materials")):
            m.set_material(i, eal.load_asset(DIR + "/" + str(k.get_editor_property("material_slot_name"))))
        eal.save_loaded_asset(m, False)


# ------------------------------------------------------------------ the place
def street():
    base = M.make_rot_from_xz(DB["r"], DB["u"])                    # the mesh's x runs across the road, its -y down the street
    o = V(*D(0.0, 0.0, -0.045)) - M.greater_greater_vector_rotator(V(6100.0, 0.0, 0.0), base)
    piece(DIR + "/SM_Dalton_Street", "Dalton_Street", (o.x, o.y, o.z), base)
    foot = M.make_rot_from_xz(SB["y"] * -1.0, SB["u"])
    o = V(*S(-2.25, 0.0, -0.22)) - M.greater_greater_vector_rotator(V(6100.0, 0.0, 0.0), foot)
    piece(DIR + "/SM_Dalton_Foot", "Dalton_Foot", (o.x, o.y, o.z), foot)
    if E.mesh(DIR + "/SM_Dalton_Ground", "Dalton_Ground", (0.0, 0.0, 0.0), 0.0, "Dalton/Street") is None:
        raise RuntimeError("SM_Dalton_Ground is not imported")
    B.stones(E.put(unreal.TDInstancedSet, "Dalton_Rubble", (0.0, 0.0, 0.0), folder="Dalton/Street"), DATA)


def houses():
    """Four houses of the left side came down with the road; of the right side there is nothing left but bricks."""
    for i, (shell, front, s) in enumerate(((CITY + "SM_City_Terrace4", "SM_Front_Houses4_A", 13.4),)):
        lo, hi = bounds(shell)
        unreal.log("%s %s from %.0f %.0f %.0f to %.0f %.0f %.0f" % (TAG, shell.rsplit("/", 1)[-1], lo.x, lo.y, lo.z, hi.x, hi.y, hi.z))
        at = D(s - 0.005 * (lo.x + hi.x), -4.73, 0.10)
        piece(shell, "Dalton_Houses_%d" % i, at, turn(), "Dalton/Houses")
        path = next((a for a in eal.list_assets("/Game/TheDrop/City", recursive=True) if a.endswith("." + front)), None)
        piece(path.split(".")[0] if path else front, "Dalton_Fronts_%d" % i, at, turn(), "Dalton/Houses")


def lamp(label, s, q, on, lean=(0.0, 0.0), side=1.0):
    """side: 1 on the right footway, -1 on the left; its arm over the road."""
    rot = M.compose_rotators(R(roll=lean[1], pitch=lean[0], yaw=0.0), turn(180.0 if side > 0 else 0.0))
    a = piece(CITY + "SM_City_Lamp", label, D(s, q, 0.10), rot, "Dalton/Street")
    if not on or a is None:
        return a
    head = a.get_actor_transform().transform_location(V(0.0, 155.0, 751.0))
    piece("/Engine/BasicShapes/Cube", label + "_Head", (head.x, head.y, head.z), rot, "Dalton/Street", scale=(0.16, 0.42, 0.02), mats={0: E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0)}, collide=False)
    E.light(unreal.SpotLight, label + "_Light", (head.x, head.y, head.z - 7.0), (0.0, -90.0, 0.0), on, E.SODIUM, 2600.0, folder="Dalton/Lights", outer=74.0, inner=42.0, size=14.0, haze=1.6)
    return a


def plain(name, colour, rough, metal=0.0):
    """A material of one colour, for small things."""
    path = DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        H.mel.delete_all_material_expressions(m)
    else:
        m = None
    m = m or unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    c = H.ex(m, unreal.MaterialExpressionConstant3Vector, -400, 0, constant=unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
    H.mel.connect_material_property(c, "", H.MP.MP_BASE_COLOR)
    for v, to, y in ((rough, H.MP.MP_ROUGHNESS, 150), (metal, H.MP.MP_METALLIC, 250)):
        H.mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -400, y, r=v), "", to)
    H.mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)      # not saved with it, a packaged build shows the grey default
    H.mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def dust():
    """Limestone and brick dust on the houses and the cars, as on Layer 2's piece of this street: its dusty copies of the city's materials (td_ue_l2_dust.py)."""
    import td_ue_l2_dust as U
    n = plates = 0
    lost = set()
    for a in eas.get_all_level_actors():
        if not E.mine(a) or not a.get_actor_label().startswith(("Dalton_Houses", "Dalton_Fronts", "Dalton_Car", "Dalton_Bin", "Dalton_Lamp")):
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            sm = c.get_editor_property("static_mesh")
            for i in range(c.get_num_materials() if sm else 0):
                src = sm.get_material(i)
                if src is not None and src.get_name() == "WorldGridMaterial":
                    unreal.log("%s NO MATERIAL on %s, %s, slot %d" % (TAG, a.get_actor_label(), sm.get_name(), i))
                    continue
                if src is None or not U._city(src):
                    continue
                path = U.DUST_DIR + "/" + src.get_name() + "_Dust"
                if not eal.does_asset_exist(path):
                    made = U.dusty(src) if isinstance(src, unreal.Material) else U.dusty_instance(src, {})
                    if made is None:
                        lost.add(src.get_name())
                        continue
                m = eal.load_asset(path)
                if src.get_name() == "M_City_CarPlate":
                    m = U._plate(m, 3 + 7 * plates)
                    plates += 1
                c.set_material(i, m)
                n += 1
    unreal.log("%s dust on %d surfaces%s" % (TAG, n, ", none for " + ", ".join(sorted(lost)) if lost else ""))


def things():
    """What stood in the street at 2:14 in the morning."""
    lamp("Dalton_Lamp_1", 7.6, 3.35, 950.0, (1.5, -2.0))
    lamp("Dalton_Lamp_2", 21.4, 3.4, 0.0, (-9.0, 6.0))
    for label, m, s, q, yaw, tip in (("Car_1", "SM_City_CarHatch", 5.4, 1.75, 180.0, (0.0, 1.2)), ("Car_2", "SM_City_CarWagon", 12.9, -1.72, 1.5, (0.0, 0.0)), ("Car_3", "SM_City_CarMilano", 18.6, 1.78, 178.0, (0.0, -1.0)),
                                     ("Car_4", "SM_City_CarCarter", 22.9, -1.55, 13.0, (3.0, 5.0))):
        piece(CITY + m, "Dalton_" + label, D(s, q, 0.02), M.compose_rotators(R(roll=tip[1], pitch=tip[0], yaw=0.0), turn(yaw)), "Dalton/Street")
    for label, m, s, q, yaw, tip in (("Bin_1", "SM_City_WheelieBin", 4.1, -4.25, 90.0, (0.0, 0.0)), ("Bin_2", "SM_City_WheelieBin", 9.2, -4.3, 82.0, (0.0, 0.0)), ("Bin_3", "SM_City_WheelieBin", 14.9, -3.4, 40.0, (88.0, 0.0)),
                                     ("Bin_4", "SM_City_Bin", 10.9, 3.5, 0.0, (0.0, 3.0))):
        piece(CITY + m, "Dalton_" + label, D(s, q, 0.12 if tip[0] < 45 else 0.38), M.compose_rotators(R(roll=tip[1], pitch=tip[0], yaw=0.0), turn(yaw)), "Dalton/Street")


WET_HLSL = r"""
// Where the water has lapped: dark and shining up to an uneven line, drops of it higher.
struct FDS { float H(float2 p) { p = frac(p * float2(123.34, 345.45)); p += dot(p, p + 34.345); return frac(p.x * p.y); }
	float N(float2 p) { p = float2(0.8 * p.x + 0.6 * p.y, 0.8 * p.y - 0.6 * p.x); float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + 1), f.x), f.y); } } W;
float2 P = WP.xy + WP.z * float2(0.7, 0.4);
float Up = WP.z - Level;
float Edge = Reach * (0.35 + 0.9 * W.N(P / 61.0) + 0.35 * (W.N(P / 13.0) - 0.5) + 0.16 * (W.N(P / 3.7) - 0.5));
float Wet = (1 - smoothstep(Edge - 2.5, Edge + 1.2, Up)) * smoothstep(-60, -40, Up);
OutRough = 0.13;
return 0.92 * Wet;
"""


def wet_material():
    """A decal that wets whatever stands at the water's edge: street, kerbs, cars, the shop."""
    path = DIR + "/M_Dalton_Wet"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Dalton_Wet", DIR, unreal.Material, unreal.MaterialFactoryNew())
    H.prop(m, "blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    H.prop(m, "material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    c = H.custom(m, WET_HLSL, "TD wet", ["WP", "Level", "Reach"], [("OutRough", H.F1)])
    H.prop(c, "output_type", H.F1)
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -900, 0), c, "WP")
    H.link(H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 120, parameter_name="Level", default_value=WATER), c, "Level")
    H.link(H.ex(m, unreal.MaterialExpressionScalarParameter, -900, 220, parameter_name="Reach", default_value=15.0), c, "Reach")
    tint = H.ex(m, unreal.MaterialExpressionConstant3Vector, -300, -200, constant=unreal.LinearColor(0.012, 0.010, 0.008, 1.0))
    H.mel.connect_material_property(tint, "", H.MP.MP_BASE_COLOR)
    H.mel.connect_material_property(c, "OutRough", H.MP.MP_ROUGHNESS)
    half = H.ex(m, unreal.MaterialExpressionMultiply, -300, 0, const_b=0.62)
    H.link(c, half, "A")
    H.mel.connect_material_property(half, "", H.MP.MP_OPACITY)
    H.mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


def telephone():
    """The cable that nobody has cut: from over the shop's sign along the houses and up out of the hole."""
    P = [S(-0.30, 2.55, 3.25), D(23.3, -4.80, 5.25), D(18.4, -4.84, 5.35), D(13.4, -4.84, 5.35), D(8.4, -4.84, 5.35), D(3.4, -4.80, 5.30), None]
    top = D(0.4, -5.2, 12.0)
    P[-1] = top
    sag = [0.55, 0.10, 0.12, 0.09, 0.11, 0.35]
    pts = []
    for (a, b), low in zip(zip(P, P[1:]), sag):
        n = 10
        pts += [tuple(a[i] + (b[i] - a[i]) * k / n - (400.0 * low * (k / n) * (1 - k / n) if i == 2 else 0.0) for i in range(3)) for k in range(n)]
    n = 26                                                                          # up the wall, never quite straight
    for k in range(n + 1):
        t = k / n
        pts.append((top[0] + 26.0 * math.sin(5.0 * t) * (1 - t) + 14.0 * math.sin(13.0 * t), top[1] + 22.0 * math.sin(3.7 * t + 0.4) * t, top[2] + (-10.0 - top[2]) * t))
    tf = []
    for a, b in zip(pts, pts[1:]):
        a, b = V(*a), V(*b)
        d = b - a
        long = max(d.length(), 0.1)
        tf.append(unreal.Transform(location=(a + b) * 0.5, rotation=M.make_rot_from_z(d), scale=V(0.013, 0.013, (long + 0.6) / 100.0)))
    act = E.put(unreal.TDInstancedSet, "Dalton_Telephone", (0.0, 0.0, 0.0), folder="Dalton/Street")
    tb = unreal.TDInstanceBatch()
    for k, v in (("mesh", eal.load_asset("/Engine/BasicShapes/Cylinder")), ("collision", False), ("cast_shadow", True), ("lumen_scene", False), ("transforms", tf)):
        tb.set_editor_property(k, v)
    act.set_editor_property("batches", [tb])
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_material(0, plain("M_Dalton_Cable", (0.012, 0.012, 0.013), 0.5))
    unreal.log("%s %d lengths of telephone cable" % (TAG, len(tf)))


def cellar_water():
    """It comes through the cellar's wall as well, and lies deepest at the front."""
    z = S(0.0, 0.0, -1.5622)[2]                                              # as the shop's own layout has it: it ends near X 7.3
    c = S(5.8, 0.25, -2.45)
    p = piece(PLANE, "Cellar_Water", (c[0], c[1], z), R(roll=0.0, pitch=0.0, yaw=-54.0), "Dalton/Water", scale=(4.5, 4.28, 1.0), mats={0: eal.load_asset(DIR + "/M_Dalton_Water")}, collide=False)
    p.static_mesh_component.set_cast_shadow(False)
    a = E.put(unreal.TDWadeZone, "Cellar_Wade", (c[0], c[1], z), (0.0, 0.0, -54.0), "Dalton/Water")
    E.props(a, trigger_half_extent=V(225.0, 214.0, 75.0), surface_z=z, max_depth=90.0)


def shore():
    """The wet edge all round, and the breath that lies over cold water."""
    c = D(20.0, 0.0)
    a = E.put(unreal.DecalActor, "Dalton_Shore", (c[0], c[1], WATER + 20.0), (0.0, -90.0, 0.0), "Dalton/Water")
    k = a.get_component_by_class(unreal.DecalComponent)
    k.set_editor_property("decal_size", V(90.0, 2600.0, 2600.0))
    k.set_decal_material(eal.load_asset(DIR + "/M_Dalton_Wet"))
    c = D(23.0, 0.5)
    f = E.put(unreal.LocalFogVolume, "Dalton_Mist", (c[0], c[1], WATER + 10.0), folder="Dalton/Water")
    f.set_actor_scale3d(V(30.0, 30.0, 3.2))
    v = f.get_component_by_class(unreal.LocalFogVolumeComponent)
    for name, val in (("radial_fog_extinction", 0.0), ("height_fog_extinction", 0.55), ("height_fog_falloff", 900.0), ("height_fog_offset", 0.0), ("fog_phase_g", 0.35), ("fog_albedo", unreal.LinearColor(0.82, 0.86, 0.9, 1.0))):
        try:
            v.set_editor_property(name, val)
        except Exception as e:  # noqa: a renamed setting must not stop the level
            unreal.log_warning("%s mist %s: %s" % (TAG, name, e))


def water():
    """The main that broke: it stands where the street folds, and in the shop."""
    c = D(26.5, 0.0)
    mat = eal.load_asset(DIR + "/M_Dalton_Water")
    if eal.does_asset_exist(DIR + "/SM_Dalton_Milk"):
        a, b = V(*D(4.74, -4.56, 1.0)), V(*D(4.74, -4.56, -0.3))                  # on the step of the first house
        hit = unreal.SystemLibrary.line_trace_single(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit is not None else None
        at = t[4] if t and t[0] else V(*D(4.74, -4.56, 0.26))
        unreal.log("%s the milk stands %.0f cm over the road" % (TAG, M.dot_vector_vector(at - V(*D(4.74, -4.56, 0.0)), DB["u"])))
        piece(DIR + "/SM_Dalton_Milk", "Dalton_Milk", (at.x, at.y, at.z), R(roll=0.0, pitch=0.0, yaw=20.0), "Dalton/Street")
    p = piece(PLANE, "Dalton_Water", (c[0], c[1], WATER), R(roll=0.0, pitch=0.0, yaw=-54.0), "Dalton/Water", ("TD_M17_Water",), scale=(38.0, 24.0, 1.0), mats={0: mat}, collide=False, loose=True)
    z = E.put(unreal.TDWadeZone, "Dalton_Wade", (c[0], c[1], WATER - 100.0), (0.0, 0.0, -54.0), "Dalton/Water")
    E.props(z, trigger_half_extent=V(2100.0, 1300.0, 420.0), surface_z=WATER, max_depth=142.0)
    p.static_mesh_component.set_cast_shadow(False)
    return z, p


def night():
    sodium = E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0)
    E.night(sodium)
    E.floods(E.glow_material("M_Edge_Flood", E.FLOOD, 90.0), E.glow_material("M_Edge_Steel", (150, 152, 150), 0.0))
    # down here nothing of the street up there gives any light
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label().startswith("Sodium_"):
            eas.destroy_actor(a)


def shop():
    """name -> actor of everything that moves or is used in it."""
    os.environ["TD_SHOP_NO_RUN"] = "1"
    try:
        import td_ue_shop as K
    except ImportError:
        unreal.log_warning("%s the shop is not there yet: cubes stand in for it" % TAG)
        return stand_in()
    K.TAG = TAG
    # its materials know the heights of the two waters by their place in the shop's frame
    up = lambda z: (z - S(0, 0, 0)[2]) / (100.0 * SB["u"].z)                      # noqa: E731
    K.WATER = (up(WATER),) + tuple(K.WATER[1:])
    r = K.place(K.frame(V(*S(0, 0, 0)), shop_turn()), E.MARK, "Dalton/Shop")
    for a in r.values():
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            c.set_editor_property("receives_decals", False)                      # they wet themselves
    if r.get("Shutter") is not None:
        r["ShutterDoor"] = r["Shutter"]
    sign = r.get("Light_Fascia")
    if sign is not None:                                                          # it is what one walks towards: to be seen from the other end of the street
        c = sign.get_component_by_class(unreal.SpotLightComponent)
        c.set_editor_property("intensity", 2900.0)
        c.set_editor_property("attenuation_radius", 1500.0)
        c.set_editor_property("volumetric_scattering_intensity", 2.4)
    glove = eal.load_asset(HELD + "SM_Joyce_Glove") if eal.does_asset_exist(HELD + "SM_Joyce_Glove") else None
    if glove is not None and r.get("LostBox") is not None:
        g = K.layout()["places"]["glove"]
        r["Glove"] = piece(HELD + "SM_Joyce_Glove", "Joyce_Glove", S(*g), shop_turn(0.0, 0.0, 35.0), "Dalton/Shop", collide=False, loose=True)
    return r


def cube(label, x0, x1, y0, y1, z0, z1, loose=False, pivot=None):
    """A block of the stand-in, in the shop's frame; pivot: where its origin is to be (it is a cube with its own origin in the middle, so it hangs on an empty actor)."""
    a = piece("/Engine/BasicShapes/Cube", "Shop_" + label, S((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), shop_turn(), "Dalton/Shop", ("Shop_" + label,), scale=(x1 - x0, y1 - y0, z1 - z0), loose=loose)
    return a


def stand_in():
    """The shop as grey blocks with its real sizes (SHOP.md), so that the mission can be tried before the shop is finished."""
    r = {}
    # floor with the hatch in it, walls, front with its door, ceiling
    for i, k in enumerate(((-0.02, 5.95, -2.6, 2.6), (6.75, 8.0, -2.6, 2.6), (5.95, 6.75, -2.6, 0.5), (5.95, 6.75, 1.3, 2.6))):
        cube("Floor_%d" % i, k[0], k[1], k[2], k[3], -0.2, 0.0)
    cube("WallL", -0.3, 8.2, 2.6, 2.85, -2.6, 2.7)
    cube("WallR", -0.3, 8.2, -2.85, -2.6, -2.6, 2.7)
    cube("Back", 8.0, 8.25, -2.6, 2.6, -2.6, 2.7)
    cube("Front_1", -0.3, 0.0, -0.775, 2.6, -0.4, 2.7)
    cube("Front_2", -0.3, 0.0, -2.6, -1.725, -0.4, 2.7)
    cube("Front_3", -0.3, 0.0, -1.725, -0.775, 2.05, 2.7)
    cube("Ceiling", -0.3, 8.2, -2.8, 2.8, 2.65, 2.8)
    cube("CellarFloor", 3.6, 8.0, -1.9, 2.4, -2.65, -2.45)
    cube("CellarL", 3.4, 8.0, 2.4, 2.6, -2.65, -0.2)
    cube("CellarR", 3.4, 8.0, -2.1, -1.9, -2.65, -0.2)
    cube("CellarF", 3.4, 3.6, -1.9, 2.4, -2.65, -0.2)
    r["ShutterDoor"] = cube("ShutterDoor", -0.20, -0.16, -1.725, -0.775, 0.0, 2.05, True)
    r["Bell"] = cube("Bell", 0.08, 0.14, -1.28, -1.22, 2.10, 2.18, True)
    r["Freezer"] = cube("Freezer", 6.0, 6.7, 0.25, 1.55, 0.0, 0.80, True)
    r["FreezerLid"] = cube("FreezerLid", 6.0, 6.7, 0.25, 1.55, 0.81, 0.88, True)
    for i, k in enumerate(("Peas", "Fish", "Ice", "Lamb")):
        r["Frozen_" + k] = cube("Frozen_" + k, 6.1, 6.6, 0.35 + 0.3 * i, 0.6 + 0.3 * i, 0.5, 0.79, True)
    r["Hatch"] = cube("Hatch", 5.95, 6.75, 0.5, 1.3, -0.05, 0.0, True)
    r["LostBox"] = cube("LostBox", 6.45, 6.95, -1.45, -1.09, -2.45, -2.17, True)
    r["Phone"] = cube("Phone", 6.65, 6.72, -1.30, -1.15, -2.17, -2.16, True)
    E.light(unreal.PointLight, "Shop_Tube", S(3.2, -0.2, 2.45), (0.0, 0.0, 0.0), 90.0, (235, 240, 225), 900.0, folder="Dalton/Shop", size=4.0)
    E.light(unreal.PointLight, "Shop_Bulb", S(6.4, 0.2, -0.6), (0.0, 0.0, 0.0), 22.0, (255, 190, 120), 700.0, folder="Dalton/Shop", size=3.0)
    return r


def level():
    E.open_level()
    night()
    street()
    houses()
    things()
    dust()
    zone, plane = water()
    telephone()
    piece("/Game/TheDrop/Props/Camp/SM_TD_Camp_KitBag", "Dalton_KitBag", D(0.15, 2.05, 0.0), turn(200.0), "Dalton/Street")
    cellar_water()
    shore()
    td_ue_ring.ring(E, TAG, -9350.0, -7700.0, "Dalton/Ring", skip=(124.5, 7.5))
    play(shop(), zone, plane)
    n = len([a for a in eas.get_all_level_actors() if E.mine(a) and E.MARK in [str(t) for t in a.tags]])
    unreal.log("%s %d actors; saved %s" % (TAG, n, les.save_current_level()))


# ------------------------------------------------------------------ the mission
KIT = "/Game/TheDrop/Characters/Okafor/Kit/"
HELD, SHOP = "/Game/TheDrop/Props/Shop/", "/Game/TheDrop/Environment/Shop/"
WET = SHOP + "MPC_Shop"
SEAT, STEPS_FOOT = (7.22, -0.95, -2.45), (7.42, 0.90, -2.45)            # where he sits, and where one stands at the foot of the steps
LINE, OWN = (1.5, -1.15), (0.5, 1.45)                                   # the winch line, and Eli's own rope


def spot(label, name, verb, at, hold, half, turn_=None, **kw):
    a = E.put(unreal.TDMissionSpot, "Spot_" + label, at, folder="Dalton/Play")
    if turn_ is not None:
        a.set_actor_rotation(turn_, False)
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half), **kw)
    return a


def gap(label, name, at, outside, inside, eyes, half, seconds):
    """A squeeze in the shop's frame (metres, Blender's axes)."""
    a = E.put(unreal.TDSqueeze, "Gap_" + label, S(*at), folder="Dalton/Play")
    a.set_actor_rotation(shop_turn(), False)
    rel = lambda p: V(100.0 * (p[0] - at[0]), -100.0 * (p[1] - at[1]), 100.0 * (p[2] - at[2]))      # noqa: E731
    E.props(a, gap_name=name, outside_feet=rel(outside), inside_feet=rel(inside), eyes=[rel(p) for p in eyes], box_half=V(*half), seconds=seconds)
    return a


def okafor():
    at = S(*SEAT)
    to = S(*STEPS_FOOT)
    yaw = math.degrees(math.atan2(to[1] - at[1], to[0] - at[0]))
    p = E.put(unreal.TDPerson, "MrOkafor", (at[0], at[1], at[2] + 62.0), (0.0, 0.0, yaw), "Dalton/Play")
    E.props(p, person_name="Mr Okafor", sits=True, faces_player=False)
    if eal.does_asset_exist(KIT + "SKM_Okafor_Kit"):
        import td_ue_people as P
        E.props(p, **P.okafor())
    else:
        unreal.log_warning("%s Mr Okafor is not dressed yet" % TAG)
    return p


def play(got, zone, plane):
    p = D(1.0, 0.35)
    E.put(unreal.PlayerStart, "Start_17", (p[0], p[1], p[2] + 100.0), (0.0, 0.0, -54.0), "Dalton/Play")
    base = {}
    for i, (cls, label) in enumerate((("TDNightLevel", "TD_Night"), ("TDRopeTestHarness", "TD_Rope"))):
        base[cls] = E.put(getattr(unreal, cls), label, D(1.0, 0.0, 4.0 + i), folder="Dalton/Play")
    base["TDRopeTestHarness"].set_editor_property("show_readout", False)
    had = [str(n) for n in base["TDNightLevel"].get_editor_property("hide_meshes")]
    E.props(base["TDNightLevel"], hide_meshes=[unreal.Name(n) for n in had + [k for k in E.NOT_YET if k not in had]])
    him = okafor()
    st = shop_turn()
    BOX = got["LostBox"].get_actor_transform() if got.get("LostBox") is not None else None
    BOX = in_shop(BOX.translation) if BOX is not None else (7.6, -0.3, -2.118)
    under = gap("Shutter", "the shutter", (-0.05, -1.25, 0.95), (-1.0, -1.25, -0.12), (0.90, -1.15, 0.0), [(-0.40, -1.25, 1.02), (0.05, -1.25, 0.96), (0.50, -1.25, 1.06)], (20.0, 48.0, 42.0), 3.2)
    steps = gap("Hatch", "the cellar steps", (6.35, 0.90, -0.45), (6.30, -0.05, 0.0), STEPS_FOOT, [(6.30, 0.42, 1.05), (6.30, 0.80, 0.30), (6.50, 0.90, -0.45), (6.90, 0.90, -0.85)], (40.0, 40.0, 61.0), 3.6)
    s = {"lift": spot("Lift", "the shutter", "Lift", S(-0.22, -1.25, 0.42), 3.4, (16.0, 46.0, 40.0), st),
         "shove": spot("Shove", "the freezer", "Push off the hatch", S(6.35, 0.90, 0.50), 1.8, (38.0, 68.0, 42.0), st),
         "open_hatch": spot("OpenHatch", "the hatch", "Open", S(6.35, 0.90, 0.12), 1.3, (44.0, 44.0, 16.0), st),
         "take_box": spot("TakeBox", "the box", "Take", S(*BOX[:2], BOX[2] + 0.16), 1.2, (24.0, 30.0, 22.0), st)}
    names = (("Peas", "the peas"), ("Fish", "the fish fingers"), ("Ice", "the ice cream"), ("Lamb", "the lamb"))
    frozen = []
    for k, name in names:
        if got.get("Frozen_" + k) is not None:
            a = got["Frozen_" + k]
            a.set_editor_property("tags", list(a.tags) + [unreal.Name("TD_M17_" + k)])
        frozen.append(spot("Frozen_" + k, name, "Take out", S(6.35, 0.90, 0.78), 1.5, (40.0, 68.0, 24.0), st, hide_tag="TD_M17_" + k))
    line, own = D(*LINE), D(*OWN)
    s["clip_him"] = spot("ClipHim", "Mr Okafor", "Clip in", (line[0], line[1], line[2] + 105.0), 1.6, (34.0, 34.0, 46.0))
    s["clip_self"] = spot("ClipSelf", "your own rope", "Clip in", (own[0], own[1], own[2] + 110.0), 1.4, (22.0, 22.0, 60.0))
    for k in ("Freezer", "FreezerLid", "ShutterDoor", "Hatch", "LostBox", "Phone", "Bell"):
        if got.get(k) is None:
            unreal.log_warning("%s the shop has no %s" % (TAG, k))
    hang = lambda a, b: a.attach_to_actor(b, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False) if a is not None and b is not None else None      # noqa: E731
    for k in ("Phone", "Glove", "LostWords"):
        hang(got.get(k), got.get("LostBox"))
    for k in ("Peas", "Fish", "Ice", "Lamb"):
        hang(got.get("Frozen_" + k), got.get("Freezer"))
    # what he takes out stands on the dry floor at the back
    freezer = in_shop(got["Freezer"].get_actor_location()) if got.get("Freezer") is not None else (6.35, 0.9, 0.0)
    out = []
    for i, (x, y, turn_) in enumerate(((7.25, -1.05, 12.0), (7.05, -1.45, -20.0), (7.45, -1.60, 8.0), (6.75, -1.75, 34.0))):
        a = got.get("Frozen_" + names[i][0])
        low = 0.0
        if a is not None:
            o, e = a.get_actor_bounds(False)
            low = in_shop(o)[2] - e.z / 100.0 - freezer[2]
            mid = in_shop(o)
            x, y = x - (mid[0] - freezer[0]), y - (mid[1] - freezer[1])
        out.append(unreal.Transform(V(*S(x, y, -low + 0.01)), shop_turn(0.0, 0.0, 0.0), V(1.0, 1.0, 1.0)))
    m = E.put(unreal.TDMissionShop, "Mission_17", D(1.0, 0.0, 3.0), folder="Dalton/Play")
    indoors = [got[k] for k in ("Light_Tube", "Light_Fridge", "Light_FridgeIn") if got.get(k) is not None]
    for a in eas.get_all_level_actors():
        c = a.get_component_by_class(unreal.StaticMeshComponent) if E.mine(a) else None
        mesh = c.get_editor_property("static_mesh") if c else None
        if mesh and mesh.get_name() in ("SM_Shop_TubeLit", "SM_Shop_FridgeTube"):
            indoors.append(a)
    unreal.log("%s dark behind the shut shutter: %s" % (TAG, [a.get_actor_label() for a in indoors]))
    rings = [D(a, b) for a, b in ((16.2, 1.9), (20.8, 2.2), (20.4, -1.8), (25.0, -2.3), (24.4, 2.0), (15.4, -1.8), (18.2, -2.5), (22.2, 1.5))]
    E.props(m, okafor=him, water=zone, water_planes=[plane], floats=[a for k, a in sorted(got.items()) if k.startswith("Float") and "Shop_Float_cellar" not in [str(t) for t in a.tags]], floats_below=[a for k, a in sorted(got.items()) if "Shop_Float_cellar" in [str(t) for t in a.tags]],
            frozen_things=[got.get("Frozen_" + k) for k, _ in names], frozen_out=out, wet_by=eal.load_asset(WET) if eal.does_asset_exist(WET) else None,
            lid_open=R(roll=0.0, pitch=-78.0, yaw=0.0), hatch_open=R(roll=0.0, pitch=-104.0, yaw=0.0),
            stand_loop=eal.load_asset(KIT + "AS_TD_Okafor_Idle"), hang_loop=eal.load_asset("/Game/TheDrop/Characters/Okafor/Sit/AS_TD_Okafor_Sit"), torch_mesh=eal.load_asset(HELD + "SM_Okafor_Torch"),
            torch_on_hand=unreal.Transform(V(-8.24, 3.26, 1.26), R(roll=57.80, pitch=69.16, yaw=-149.93), V(1.0, 1.0, 1.0)), torch_lens=V(10.7, 0.0, 0.0), phone_on=eal.load_asset(SHOP + "Materials/M_Shop_PhoneScreen_On") if eal.does_asset_exist(SHOP + "Materials/M_Shop_PhoneScreen_On") else None, under=under, steps=steps, frozen=frozen, shop_frame=unreal.Transform(V(*S(0, 0, 0)), st),
            shutter=got.get("ShutterDoor"), indoors=indoors, bell=got.get("Bell"), freezer=got.get("Freezer"), freezer_lid=got.get("FreezerLid"), hatch=got.get("Hatch"), box=got.get("LostBox"), phone=got.get("Phone"),
            up_at=V(*S(7.30, -0.10, 0.0)), out_at=V(*S(-1.25, 0.25, -0.12)), line_at=V(*line), own_at=V(*own), box_at=V(*D(LINE[0] + 0.55, LINE[1] - 0.5, 0.0)), rim_z=-20.0,
            ring_places=[unreal.Vector2D(r[0], r[1]) for r in rings], street_at=V(*D(0.0, 0.0)), street_along=DB["a"], **s)
    unreal.log("%s he stands at %s, the water at %.0f, the shop's floor at %.0f, Mr Okafor at %s" % (TAG, [round(v) for v in p], WATER, S(0, 0, 0)[2], him.get_actor_location()))


if not os.environ.get("TD_CORNER_NO_RUN"):
    try:
        what = os.environ.get("TD_CORNER", "assets,level").split(",")
        if "assets" in what:
            assets()
        if "milk" in what:
            milk()
        if "water" in what or ("level" in what and not eal.does_asset_exist(DIR + "/M_Dalton_Water")):
            water_material()
        if "water" in what or "wet" in what or ("level" in what and not eal.does_asset_exist(DIR + "/M_Dalton_Wet")):
            wet_material()
        if "level" in what:
            level()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
