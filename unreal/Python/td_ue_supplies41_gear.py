"""THE DROP - the things of mission 4.1 "Last Supplies": the loads for the shaft, the bell, the pull, the board with the code, the kit on the floor of the crypt.

  q.ue("unreal/Python/td_ue_supplies41_gear.py", tag="[TD supplies41]", who="garage", timeout=900)          imports what is newer than its asset
  TD_SUPPLIES41=SM_Supplies41_Bell,Iron does only the meshes and the texture sets named; TD_SUPPLIES41=all does everything again.

Models and textures come out of blender/supplies41/td_supplies41_gear.py (Linux side) into export/supplies41: whatever lies there is brought in. The master is M_Under25G_Gear. M_Supplies41_Wire is twisted
wire that is laid on by the height in the world and the way the surface looks: SM_Supplies41_Wire can be scaled along z as far as one likes.
Another script can say `import td_ue_supplies41_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD supplies41]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "supplies41")
DEST = "/Game/TheDrop/Props/Supplies41"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_SUPPLIES41", "").split(",") if s]

MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"                # three textures and nothing else
OWN = {"Wire": MATS + "/M_Supplies41_Wire"}                                      # slots with a material that is no instance
PLAIN = ("Wire",)                                                               # no Nanite

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def wanted(*names):
    return not ONLY or "all" in ONLY or any(n in ONLY for n in names)


def stale(path, src):
    return "all" in ONLY or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


# ------------------------------------------------------------------ textures
def sets():
    return sorted(f[len("T_Supplies41_"):-len("_BC.png")] for f in os.listdir(SRC) if f.startswith("T_Supplies41_") and f.endswith("_BC.png"))


def textures():
    todo = []
    for s, k in [(s, k) for s in sets() for k in ("BC", "N", "ORM")]:
        n = "T_Supplies41_%s_%s" % (s, k)
        f = os.path.join(SRC, n + ".png")
        if os.path.exists(f) and wanted(s) and stale(TEX + "/" + n, f):
            todo.append((f, n, k))
    if todo:
        tools.import_asset_tasks([task(f, TEX, n) for f, n, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for f, n, k in todo:
        t = eal.load_asset(TEX + "/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        if k == "N":
            props(t, flip_green_channel=True)                                 # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))


# ------------------------------------------------------------------ materials
def instance(name, base, **pictures):
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1], "master")) and eal.load_asset(path).get_editor_property("parent") == base:
        return 0
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, base)
    for p, t in pictures.items():
        mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(t))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return 1


def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        if not mel.connect_material_expressions(node, pin, c, n):
            warn("no link to " + n)
    return c


WIRE = """// six strands round a heart, a turn in 2.6 cm. N: which way the surface looks, Z: how high it is in the world, cm; the wire stands upright
float u = 6.0 * atan2(N.y, N.x) / 6.2832 + Z / 2.6, f = frac(u) - 0.5, near = saturate(1.0 - 1.4 * max(fwidth(Z) / 2.6, 0.0) * 6.0);
float round = sqrt(saturate(1.0 - 3.9 * f * f)), slope = -0.030 * 3.9 * f / max(round, 0.35) * near;
float3 up = float3(0.0, 0.0, 1.0), side = normalize(cross(up, N) + 1e-5);
Bump = normalize(N - side * slope * 4.8 - up * slope * 0.40);
float2 p = float2(Z * 0.11, floor(u) * 0.0 + 3.7);
float a = frac(sin(floor(p.x) * 12.9898) * 43758.5453), b = frac(sin((floor(p.x) + 1.0) * 12.9898) * 43758.5453), k = frac(p.x);
float c = frac(sin(floor(p.x * 7.3) * 78.233) * 24634.6345), d = frac(sin((floor(p.x * 7.3) + 1.0) * 78.233) * 24634.6345), m = frac(p.x * 7.3);
float rust = saturate(1.5 * (0.62 * lerp(a, b, k * k * (3.0 - 2.0 * k)) + 0.38 * lerp(c, d, m * m * (3.0 - 2.0 * m))) - 0.28);
float gap = lerp(1.0, lerp(0.35, 1.0, round), near);
Rough = lerp(0.50, 0.86, rust);
Metal = 0.75 * (1.0 - rust);
return lerp(float3(0.215, 0.208, 0.196), float3(0.098, 0.046, 0.022), rust) * gap;"""


def fresh(name, made):
    """An empty material, or nothing if it is there and was made by this version of its recipe."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1])) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return None
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return m


def finish(m, wires):
    for node, pin, prop in wires:
        if not mel.connect_material_property(node, pin, prop):
            warn("%s: cannot wire %s" % (m.get_name(), prop))
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions" % (m.get_name(), st.num_pixel_shader_instructions))


def wire():
    p, k = unreal.MaterialProperty, unreal.CustomMaterialOutputType
    m = fresh("M_Supplies41_Wire", "1")
    if not m:
        return
    props(m, used_with_nanite=True, tangent_space_normal=False)
    z = ex(m, "ComponentMask", -900, 200, r=False, g=False, b=True, a=False)
    if not mel.connect_material_expressions(ex(m, "WorldPosition", -1200, 200), "", z, ""):
        warn("no link to the height")
    c = custom(m, -600, 0, WIRE, k.CMOT_FLOAT3, N=(ex(m, "VertexNormalWS", -900, 0), ""), Z=(z, ""))
    outs = []
    for n, t in (("Rough", k.CMOT_FLOAT1), ("Metal", k.CMOT_FLOAT1), ("Bump", k.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        outs.append(o)
    props(c, additional_outputs=outs)
    finish(m, [(c, "", p.MP_BASE_COLOR), (c, "Rough", p.MP_ROUGHNESS), (c, "Metal", p.MP_METALLIC), (c, "Bump", p.MP_NORMAL)])


def materials():
    n, base = 0, eal.load_asset(MASTER)
    for s in sets():
        tex = TEX + "/T_Supplies41_" + s
        if eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_Supplies41_" + s, base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
    log("%d material instances" % n)
    wire()


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    names = sorted((f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Supplies41_") and f.endswith(".fbx")))
    todo = [n for n in names if wanted(n) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if not todo:
        log("0 meshes")
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, fbx()) for n in todo])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            path = OWN.get(k, MATS + "/MI_Supplies41_" + k)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=n[len("SM_Supplies41_"):] not in PLAIN, position_precision=10, normal_precision=14)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_SUPPLIES41_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
