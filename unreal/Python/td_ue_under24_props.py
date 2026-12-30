"""THE DROP - what stands and lies in Old Low Bank (mission 2.4), part B of unreal/Setup/SPEC_M24_OldLowBank.md: the pit office and its door, desk, slope, report book, blotter, plan and furniture, the
lamp room's boards and shed, the chapel's rail, pews and harmonium.

  q.ue("unreal/Python/td_ue_under24_props.py", tag="[TD under24]", who="garage", timeout=900)              imports what is newer than its asset
  TD_UNDER24=SM_Under24_Desk,Desk does only the meshes and the texture sets named; TD_UNDER24=all does everything again; TD_UNDER24=master writes the materials again.

Models and textures come out of blender/under24 (Linux side) into export/under24. +y is the side one looks at; the desk, the slope, the book and the pad are read from -y, where the clerk sits. The
materials' masters are those of the old street (td_ue_under23_street.py), but for M_Under24_Walls, which lays the mud on brick, plaster and boards by height. Another script can say
`import td_ue_under24_props as P; P.assets()`.
"""
import os
import sys
import time
import traceback

import unreal

TAG = "[TD under24]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "under24")
DEST = "/Game/TheDrop/Props/Under24"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_UNDER24", "").split(",") if s]

OLD = "/Game/TheDrop/Props/Under23"                                             # the street above: its masters and its brick
SETS = ("Blotter", "ReportA", "ReportB", "Plan", "Rail", "Plaster", "Dado", "Floor", "Office", "OfficeDoor", "Desk", "Room", "Shelf", "Zinc", "Lamps", "Chapel")            # Kit, Front, Iron, Pit, Tub, Stop and Door belong to td_ue_under24_rock.py
WALLS = {"Brick": (0.62, 0.68, 0.74), "Plaster": (1.0, 1.0, 1.0), "Dado": (1.0, 1.0, 1.0), "Zinc": (1.0, 1.0, 1.0)}                    # which of them take the mud by height, and how much of their colour is left
MESHES = {"SM_Under24_" + n: k for n, k in [("Office", "boxes"), ("OfficeDoor", "boxes"), ("Desk", "boxes"), ("Slope", "none"), ("Report_A", "none"), ("Report_B", "none"), ("Blotter", "none"),
          ("Rail", "boxes"), ("Plan", "none"), ("Chair", "boxes"), ("Shelf", "boxes"), ("PlanChest", "boxes"), ("Safe", "boxes"), ("Clock", "none"), ("TallyBoard", "boxes"), ("Tally", "none"),
          ("Slate", "none"), ("LampShelf", "boxes"), ("LampShed", "boxes"), ("Pew_A", "boxes"), ("Pew_B", "boxes"), ("Harmonium", "boxes"), ("HymnBoard", "none"), ("Candles", "none")]}
FINE = ("Report", "Blotter", "Slope", "Rail", "Tally", "Candles", "Clock", "Plan", "Slate", "Harmonium")       # seen from close by: their points are kept to a hundredth of a millimetre
SOCKETS = {"SM_Under24_Office": {"Hook": ((160.0, -300.0, 213.0), (0.0, 1.0, 0.0))}}
# what stops a body, cm: the lowest and the highest corner of each box
BOXES = {"SM_Under24_Office": [((-240, -34, 0), (-47.5, 0, 340)), ((47.5, -34, 0), (440, 0, 340)), ((-47.5, -34, 205), (47.5, 0, 340)), ((-240, -520, 0), (440, -490, 340)), ((-240, -520, 0), (-210, 0, 340)),
                               ((410, -520, 0), (440, 0, 340)), ((-240, -520, -20), (440, 7, 0)), ((-240, -520, 290), (440, 0, 340)), ((375, -330, 0), (410, -190, 290)), ((-210, -490, 0), (-125, -400, 290)),
                               ((-210, -490, 0), (-75, -345, 105)), ((-210, -490, 0), (-20, -315, 26))],
         "SM_Under24_OfficeDoor": [((0, -2.2, 0), (93, 2.2, 203))], "SM_Under24_Desk": [((-80, -42.5, 0), (80, 42.5, 76))], "SM_Under24_Rail": [((-170, -7.5, 0), (170, 7.5, 88))],
         "SM_Under24_Chair": [((-22, -20, 0), (22, 23, 46)), ((-24, -26, 46), (24, -15, 90))], "SM_Under24_Shelf": [((-91, -16, 0), (91, 17, 200))], "SM_Under24_PlanChest": [((-55, -40, 0), (55, 40, 90))],
         "SM_Under24_Safe": [((-30, -30, 0), (30, 24, 90)), ((-54, 22, 0), (-24, 80, 90))], "SM_Under24_TallyBoard": [((-81, -10, 0), (81, 4, 205))], "SM_Under24_LampShelf": [((-120, 0, 0), (120, 26, 166))],
         "SM_Under24_LampShed": [((-201, -345, 0), (-188, 0, 240)), ((188, -345, 0), (201, 0, 240)), ((-201, -345, 0), (201, -328, 240)), ((-212, -357, 240), (212, 15, 274))],
         "SM_Under24_Pew_A": [((-115, -23.5, 0), (115, 23.5, 46)), ((-115, -31, 46), (115, -12, 93))], "SM_Under24_Pew_B": [((-115, -22.5, 0), (115, 22.5, 45)), ((-115, -22.5, 45), (115, -12, 86))],
         "SM_Under24_Harmonium": [((-58, -27.5, 0), (58, 27.5, 77)), ((-59, -27.5, 77), (59, 19, 120))]}

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S, C = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType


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
def textures():
    todo = []
    for s, k in [(s, k) for s in SETS for k in ("BC", "N", "ORM")]:
        n = "T_Under24_%s_%s" % (s, k)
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
def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def link(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        warn("no link to " + to)


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        link(node, pin, c, n)
    return c


def finish(m, wires):
    for node, pin, prop in wires:
        if not mel.connect_material_property(node, pin, prop):
            warn("%s: cannot wire %s" % (m.get_name(), prop))
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), st.num_pixel_shader_instructions, st.num_samplers))
    return m


def fresh(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    return m


MUD = """// the mud on a wall by its height, the same coat and lines that blender/under24/td_under24_chapel.py lays on timber
float3 p = L * 10.0;
float t = (p.x + p.y) * 0.00214;
float tide = Tide + 12.0 * sin(t + 1.1) + 7.0 * sin(3.1 * t + 0.4) + 4.0 * sin(8.3 * t + 2.0);
float3 n = 0; float2 q[3]; q[0] = float2(p.x + p.y, p.z) / 70.0; q[1] = float2(p.x + p.y, p.z) / 9.0; q[2] = float2((p.x + p.y) / 460.0, p.z / 110.0 + 7.3);
for (int k = 0; k < 3; k++) { float a = 0.5; for (int o = 0; o < 3; o++) { float2 i = floor(q[k]), f = frac(q[k]); f = f * f * (3 - 2 * f);
  float4 h = frac(sin(float4(dot(i, float2(127.1, 311.7)), dot(i + float2(1, 0), float2(127.1, 311.7)), dot(i + float2(0, 1), float2(127.1, 311.7)), dot(i + 1, float2(127.1, 311.7)))) * 43758.545);
  n[k] += a * (lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y) * 2 - 1); q[k] = q[k] * 2.07 + 3.1; a *= 0.5; } }
float hz = p.z - tide + 3.5 * n.x + 1.2 * n.y;                       // water stands level: its marks are only as uneven as the wall that soaked them up
float coat = smoothstep(12, -12, hz + 5.0 * n.y) * saturate(0.80 + 0.45 * n.x + 0.3 * smoothstep(-60, -400, hz));
float3 mud = float3(0.066, 0.052, 0.036) * (1 + 0.35 * n.x + 0.28 * n.y);
mud = lerp(mud, float3(0.120, 0.099, 0.072) * (1 + 0.3 * n.x), 0.5 * smoothstep(-220, -10, hz + 40 * n.x));
float3 c = lerp(Col * Tone, float3(0.059, 0.047, 0.032), (hz > 0) * smoothstep(420, 0, hz) * saturate(0.30 + 0.6 * n.x) * 0.5);
c = lerp(c, mud, coat);
float3 g = float3(hz - 4, hz + 52, hz + 104) / float3(4, 4, 5);
float3 e = exp(-g * g) * float3(0.85, 0.40, 0.30) * saturate(float3(0.80, 0.45, 0.35) + float3(0.7, 1.5, -1.5) * n.z);        // each line comes and goes by itself
c = lerp(c, float3(0.205, 0.170, 0.125), max(e.x, max(e.y, e.z)));
return float4(c, max(coat, e.x));"""


def walls_master():
    """A tile that repeats over a wall, with the mud laid on by height."""
    path, made = MATS + "/M_Under24_Walls", "2"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_Under24_Walls")
    f1, f3, f4 = C.CMOT_FLOAT1, C.CMOT_FLOAT3, C.CMOT_FLOAT4
    first = {k: eal.load_asset(OLD + "/Textures/T_Under23_Brick_" + k) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    at = ex(m, "TransformPosition", -900, 900, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(ex(m, "WorldPosition", -1100, 900), "", at, "")
    tide = ex(m, "ScalarParameter", -900, 1100, parameter_name="Tide", default_value=600.0)
    tone = ex(m, "VectorParameter", -900, 1200, parameter_name="Tone", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    mud = custom(m, -600, 0, MUD, f4, Col=(bc, "RGB"), L=(at, ""), Tide=(tide, ""), Tone=(tone, "RGB"))
    return finish(m, [
        (custom(m, -300, 0, "return M.rgb;", f3, M=(mud, "")), "", P.MP_BASE_COLOR), (custom(m, -300, 200, "return lerp(lerp(O.g, 1.0, 0.30), 0.52, M.a);", f1, O=(orm, "RGB"), M=(mud, "")), "", P.MP_ROUGHNESS),
        (custom(m, -300, 400, "return 0.4 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR),
        (custom(m, -300, 600, "return normalize(lerp(N, float3(0, 0, 1), 0.72 * M.a));", f3, N=(n, "RGB"), M=(mud, "")), "", P.MP_NORMAL), (orm, "R", P.MP_AMBIENT_OCCLUSION)])


def materials():
    n = 0
    plain, pane = eal.load_asset(OLD + "/Materials/M_Under23_Baked"), eal.load_asset(OLD + "/Materials/M_Under23_Glass")
    if plain is None or pane is None:
        raise RuntimeError("the old street's masters are missing: run td_ue_under23_street.py first")
    todo = [(s, walls_master() if s in WALLS else plain, TEX + "/T_Under24_" + s) for s in SETS] + [("Brick", walls_master(), OLD + "/Textures/T_Under23_Brick"), ("Office_Glass", pane, TEX + "/T_Under24_Office")]
    for s, base, tex in todo:
        path = MATS + "/MI_Under24_" + s
        if not eal.does_asset_exist(tex + "_BC") or (eal.does_asset_exist(path) and not (ONLY and wanted(s, "master")) and eal.load_asset(path).get_editor_property("parent") == base):
            continue
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under24_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        for k, p in (("BC", "BC"), ("ORM", "ORM")) + (() if base == pane else (("N", "Normal"),)):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset("%s_%s" % (tex, k)))
        if s in WALLS:
            mel.set_material_instance_vector_parameter_value(i, "Tone", unreal.LinearColor(*WALLS[s], 1.0))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    log("%d material instances" % n)


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui


def meshes():
    todo = [n for n in MESHES if os.path.exists(os.path.join(SRC, n + ".fbx")) and wanted(n) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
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
        slots = [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("static_materials")]
        clear = False
        for i, k in enumerate(slots):
            k = k.split(".")[0]
            mi = MATS + "/MI_Under24_" + (slots[0].split(".")[0] + "_Glass" if k == "Glass" else k)
            if eal.does_asset_exist(mi):
                s.set_material(i, eal.load_asset(mi))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
            clear |= k == "Glass"
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if MESHES[n] == "boxes" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not clear, position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def slots():
    """A mesh that comes in again keeps the slot names it had. What its file calls them now decides which material belongs there."""
    for n in MESHES:
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        table, changed = s.get_editor_property("static_materials"), False
        for i, k in enumerate(table):
            name = str(k.get_editor_property("imported_material_slot_name")).split(".")[0]
            first = str(table[0].get_editor_property("imported_material_slot_name")).split(".")[0]
            mi = MATS + "/MI_Under24_" + (first + "_Glass" if name == "Glass" else name)
            if not eal.does_asset_exist(mi):
                warn("%s: nothing for its slot %s" % (n, name))
                continue
            now = s.get_material(i)
            if now is None or now.get_path_name().split(".")[0] != mi:
                s.set_material(i, eal.load_asset(mi))
                changed = True
                log("%s: slot %d gets %s, it had %s" % (n, i, mi.split("/")[-1], now.get_name() if now else None))
        if changed:
            eal.save_loaded_asset(s, False)


def sockets():
    for n, points in SOCKETS.items():
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        changed = False
        for name, (at, out) in points.items():
            at, turn = unreal.Vector(*at), unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*out), unreal.Vector(0.0, 0.0, 1.0))
            k = s.find_socket(name)
            if k is not None and k.get_editor_property("relative_location").is_near_equal(at, 0.001) and k.get_editor_property("relative_rotation").is_near_equal(turn, 0.01):
                continue
            if k is None:
                k = unreal.new_object(unreal.StaticMeshSocket, s)
                k.set_editor_property("socket_name", name)
                s.add_socket(k)
            props(k, relative_location=at, relative_rotation=turn)
            changed = True
            log("%s: socket %s at %s, X looks to %s" % (n, name, at, out))
        if changed:
            eal.save_loaded_asset(s, False)


def walls():
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n, boxes in BOXES.items():
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        body = s.get_editor_property("body_setup")
        agg = body.get_editor_property("agg_geom")
        if len(agg.get_editor_property("box_elems")) != len(boxes):
            ed.remove_collisions(s)
            body = s.get_editor_property("body_setup")
            agg = body.get_editor_property("agg_geom")
            out = []
            for lo, hi in boxes:
                e = unreal.KBoxElem()
                props(e, center=unreal.Vector(*[0.5 * (a + b) for a, b in zip(lo, hi)]), x=float(hi[0] - lo[0]), y=float(hi[1] - lo[1]), z=float(hi[2] - lo[2]))
                out.append(e)
            props(agg, box_elems=out)
            props(body, agg_geom=agg, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            eal.save_loaded_asset(s, False)
        log("%s: %d boxes to walk into" % (n, ed.get_simple_collision_count(s)))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    slots()
    sockets()
    walls()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_UNDER24_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
