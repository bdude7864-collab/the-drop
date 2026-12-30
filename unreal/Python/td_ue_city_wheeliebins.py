"""THE DROP - wheelie bins on Low Bank's pavements (L_HalloranCourt's city, the street's realism pass). Terraced houses
here open straight onto the pavement, so their bins live out front: about four houses in ten have one under the front
window, a few two side by side, most of them back to the wall with their handles and wheels to the kerb, as they were pulled in,
some the other way round, one in five too full to shut. The council gives out black and grey ones, green ones for garden waste, blue
for recycling and brown, one in three with a lid of another colour; they have stood in the sun and the splash of the road for years,
and most carry the number of their house in white paint. Only terraces whose front is on a street with a raised pavement get
them (the front's middle 7 m from a street's centre line, as td_city_lowbank lays them out), not the back lanes, and not the
layout's "far" batches. The two bins come from blender/td_city_wheeliebin.py, their numbers and dirt from
blender/td_city_wheeliebin_marks.py. One TDInstancedSet, TD_WheelieBins, with collision; re-running replaces it. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_wheeliebins.py -unattended

A terrace's Blender-local point (x, y, z) in metres is (100x, -100y, 100z) in its own Unreal frame, turned by the item's
yaw; its front faces Unreal-local +Y.
"""
import json
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_CITY_NO_RUN"] = "1"
import td_ue_city as city  # noqa: E402
from td_ue_city import custom, ex, link  # noqa: E402

TAG = "[TD wheelie bins]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
TEX_DIR = "/Game/TheDrop/City/Textures"
MESH, MARKS = "SM_City_WheelieBin", "T_City_WheelieBin_M"
SEED = 1240
SHARE, PAIR = 0.4, 0.25
TURNED, FULL = 0.28, 0.20                                          # how many stand front to the street, how many are too full to shut
PAVE_Z = 15.0
# mesh: (houses, house width), as td_city_lowbank.terrace() builds them
TERRACES = {"SM_City_Terrace4": (4, 5.0), "SM_City_Terrace5": (5, 5.0), "SM_City_Terrace6": (6, 5.0), "SM_City_Terrace3R": (3, 6.0)}
# street centre lines in Unreal cm, from td_city_lowbank's XS / YS / YF (Blender metres, Y flipped)
XS = sorted([-30.0 - 105.0 * k for k in range(7)] + [125.0 + 115.0 * k for k in range(6)])
YS = sorted([-7.0 - 95.0 * k for k in range(7)] + [95.0, 190.0])
YF = [310.0 + 100.0 * k for k in range(5)]
STREET_X = [x * 100.0 for x in XS]
STREET_Y = [-y * 100.0 for y in YS + YF]
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

# R is the bin's own random number; T holds the marks (red: 4 x 4 house numbers, green: dirt, blue: scratches, alpha: the council's stamp)
BIN_HLSL = r"""
float3 r = frac(R * float3(57.31, 113.7, 271.9) + float3(0.13, 0.61, 0.37));
float lid = VC.r > 0.2 && VC.r < 0.5 ? 1.0 : 0.0, black = VC.r > 0.5 && VC.r < 0.85 ? 1.0 : 0.0, sack = VC.r > 0.85 ? 1.0 : 0.0;
float3 tub = r.x < 0.38 ? float3(0.020, 0.020, 0.022) : r.x < 0.54 ? float3(0.066, 0.069, 0.072) : r.x < 0.74 ? float3(0.018, 0.043, 0.026) : r.x < 0.87 ? float3(0.017, 0.036, 0.082) : float3(0.066, 0.040, 0.025);
float3 cap = r.y < 0.66 ? tub : r.y < 0.78 ? float3(0.020, 0.050, 0.029) : r.y < 0.90 ? float3(0.018, 0.040, 0.095) : float3(0.082, 0.016, 0.021);
float3 c = lerp(tub, cap, lid);
// years in the sun: chalky and pale, most of all on top
float age = 0.25 + 0.75 * r.z, up = saturate(N.z);
c = lerp(c, c * 0.75 + dot(c, 0.3333) * 0.85 + 0.016, age * (0.22 + 0.55 * up));
c = lerp(c, float3(0.022, 0.022, 0.022), black);
c = lerp(c, float3(0.008, 0.008, 0.009), sack);
float2 at = UV + frac(R * float2(311.7, 183.3));
float4 m = Texture2DSample(T, TSampler, at);
float scratch = saturate(m.b * (0.55 + VC.b) + VC.b * 0.16) * (1.0 - sack);
c = lerp(c, c * 1.9 + 0.022, scratch * 0.75);
// the house's number, and the council's stamp
float2 q = UV1;
float k = floor(frac(R * 431.7) * 16.0);
float2 cell = float2(fmod(k, 4.0), floor(k / 4.0));
float paint = q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0 ? Texture2DSample(T, TSampler, (q + cell) * 0.25).r : 0.0;
float foil = q.x > 2.0 && q.x < 3.0 && q.y > 0.0 && q.y < 0.5 ? Texture2DSample(T, TSampler, float2(q.x - 2.0, q.y)).a : 0.0;
c = lerp(c, float3(0.52, 0.52, 0.48), paint * 0.92);
c = lerp(c, float3(0.34, 0.34, 0.32), foil * (0.35 + 0.5 * (1.0 - age)));
// dirt: splash at the foot, a grey film with runs in it, dust where water stands
float big = Texture2DSample(T, TSampler, at * 0.31 + 0.4).g;
float d = saturate((m.g * 0.9 + big * 0.8) * (0.25 + 1.35 * VC.g) * (0.45 + 0.75 * age)) * (1.0 - 0.6 * sack);
c = lerp(c, float3(0.105, 0.089, 0.066) * lerp(1.0, 0.55, Wet), d * 0.78);
c *= 1.0 - 0.30 * saturate(VC.g * 1.6 - 0.9);
float rough = lerp(lerp(0.50 + 0.14 * age, 0.34, sack), 0.82, max(d, black));
rough = lerp(rough, 0.70, scratch * 0.5);
OutRough = lerp(rough, 0.16 + 0.35 * d, Wet * (0.30 + 0.60 * up + 0.25 * m.g));
return c * lerp(1.0, 0.80, Wet);
"""


def import_mesh(name):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(CITY, name + ".fbx")
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True), ("generate_lightmap_u_vs", False),
                 ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None
    if mesh is not None:
        ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        b = ed.get_lod_build_settings(mesh, 0)                    # an asset keeps its old wish for light-map UVs, and they would lie over UV1
        b.set_editor_property("generate_lightmap_u_vs", False)
        ed.set_lod_build_settings(mesh, 0, b)
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", ns)
    return mesh


def marks():
    task = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(CITY, MARKS + ".png")), ("destination_path", TEX_DIR), ("destination_name", MARKS), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = eal.load_asset(TEX_DIR + "/" + MARKS)
    t.set_editor_property("srgb", False)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    eal.save_loaded_asset(t)
    return t


def material(name, tex, own):
    """own: for the bins of td_city_wheeliebin.py, whose mesh says what is lid, wheel or number. Without it the same old plastic for anything else
    that wears it (the estate's big four-wheeled bins)."""
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):                                        # one call leaves some behind
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    F3, F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1
    c = custom(m, BIN_HLSL, "TD wheelie bin", ("T", "UV", "UV1", "VC", "N", "R", "Wet"), (), -400, 0, F3)
    o = unreal.CustomOutput()
    o.set_editor_property("output_name", "OutRough")
    o.set_editor_property("output_type", F1)
    c.set_editor_property("additional_outputs", [o])
    link(ex(m, unreal.MaterialExpressionTextureObject, -900, 0, texture=tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), c, "T")
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 200), c, "UV")
    if own:
        link(ex(m, unreal.MaterialExpressionTextureCoordinate, -900, 280, coordinate_index=1), c, "UV1")
        link(ex(m, unreal.MaterialExpressionVertexColor, -900, 380), c, "VC")
    else:
        link(ex(m, unreal.MaterialExpressionConstant2Vector, -900, 280, r=-1.0, g=-1.0), c, "UV1")
        link(ex(m, unreal.MaterialExpressionConstant3Vector, -900, 380, constant=unreal.LinearColor(0.0, 0.42, 0.10, 1.0)), c, "VC")
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 540), c, "N")
    link(ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 620), c, "R")
    link(ex(m, unreal.MaterialExpressionCollectionParameter, -900, 700, collection=eal.load_asset(city.WEATHER_MPC), parameter_name="Wetness"), c, "Wet")
    s = ex(m, unreal.MaterialExpressionConstant, -200, 300)
    s.set_editor_property("r", 0.40)
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(s, "", MP.MP_SPECULAR)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def on_street(x, y, yaw):
    """True if the point 7 m out in front of this front (x, y) is on a street's centre line."""
    px, py = x - 700.0 * math.sin(math.radians(yaw)), y + 700.0 * math.cos(math.radians(yaw))
    return any(abs(px - sx) < 60.0 for sx in STREET_X) or any(abs(py - sy) < 60.0 for sy in STREET_Y)


def spots(layout, rng):
    out = []
    for key, b in sorted(layout["batches"].items()):
        spec = TERRACES.get(b["mesh"])
        if spec is None or key.endswith("|far"):
            continue
        n, hw = spec
        W = n * hw
        for (x, y, z, yaw, sz) in b["items"]:
            if not on_street(x, y, yaw):
                continue
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for i in range(n):
                if rng.random() >= SHARE:
                    continue
                hx = -W / 2 + i * hw
                wx = (hx + 0.75, hx + 3.05) if i % 2 == 1 else (hx + 1.95, hx + 4.25)    # under the front window
                xs = [(wx[0] + wx[1]) / 2 + rng.uniform(-0.3, 0.3)]
                if rng.random() < PAIR:
                    xs.append(xs[0] + 0.64)
                for lx in xs:
                    ux, uy = lx * 100.0, 42.0                         # 42 cm out from the wall, Unreal-local +Y
                    out.append((x + ux * c - uy * s, y + ux * s + uy * c, z + PAVE_Z, yaw + 180.0 + rng.uniform(-6.0, 6.0)))
    return out


def main():
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    tex = marks()
    body = material("M_City_Bin240", tex, True)
    material("M_City_WheelieBin", tex, False)
    meshes = []
    for name in (MESH, MESH + "_Full"):
        mesh = import_mesh(name)
        if mesh is None:
            raise RuntimeError("could not import " + name)
        for i in range(len(mesh.get_editor_property("static_materials"))):
            mesh.set_material(i, body)
        eal.save_loaded_asset(mesh)
        meshes.append(mesh)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TD_WheelieBins":
            eas.destroy_actor(a)
    pts = spots(layout, random.Random(SEED))
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label("TD_WheelieBins")
    act.set_folder_path("City")
    rng, sets = random.Random(SEED + 85), ([], [])                    # its own numbers: the places stay as they are
    for (x, y, z, yw) in pts:
        turn = 180.0 if rng.random() < TURNED else 0.0
        sets[1 if rng.random() < FULL else 0].append(unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw + turn + rng.uniform(-3.0, 3.0)), scale=unreal.Vector(1.0, 1.0, 1.0)))
    batches = []
    for mesh, ts in zip(meshes, sets):
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", mesh)
        tb.set_editor_property("collision", True)
        tb.set_editor_property("cull_distance", 9000.0)
        tb.set_editor_property("transforms", ts)
        batches.append(tb)
    act.set_editor_property("batches", batches)
    act.rebuild()
    near = sorted(pts, key=lambda p: math.hypot(p[0] - 780.0, p[1] - 160.0))[:3]
    unreal.log("%s nearest to the start: %s" % (TAG, ["(%.0f, %.0f, yaw %.0f)" % (p[0], p[1], p[3]) for p in near]))
    ok = les.save_current_level()
    unreal.log("%s %d bins outside the terraces, %d of them too full; saved %s" % (TAG, len(pts), len(sets[1]), ok))


if not os.environ.get("TD_WHEELIEBINS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
