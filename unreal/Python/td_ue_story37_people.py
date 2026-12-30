"""THE DROP - the people who stop at Mr Okafor's stall in 3.7 and look at the small telly: SM_Story37_Person_A to _H, static meshes without a skeleton (blender/crowd), and the material that lets them live.

  q.ue("unreal/Python/td_ue_story37_people.py", tag="[TD crowd]", who="lead", level=False, env={"TD_PAIRS": "AB,CD"}, timeout=1200)

The first four are in: A a woman of about sixty, B a man of about thirty-five, C films with her phone, D holds an umbrella. E to H stand written in blender/crowd/people37.py and have not been made yet.

From export/story37/. Makes /Game/TheDrop/Props/Story37/People/: T_Story37_People_<pair>_{BC,N,ORM} (two people share a texture; the blue channel of ORM is no metal but the mask of coat and hat),
M_Story37_Person and for each of them MI_Story37_Person_<letter>.

M_Story37_Person moves their vertices: they shift their weight, breathe, move their heads a little, each out of step with the others (it goes by where they stand). Numbers of the instances:
  Speaks 0 to 1      the head moves as it does when somebody says something; a dynamic instance turns it up while the line runs
  SwayCm 0.9, SwaySpeed 0.55, BreathCm 0.30, NodDegrees 2.0, HeadZ (where the neck bends, cm, measured for each mesh)
Custom primitive data of the component (0 changes nothing): index 0 = CoatHue, how far round the colour circle, 0 to 1; index 1 = CoatBrightness, -0.8 nearly black, 0 as painted, 1 twice as bright.
Meshes may be mirrored (scale -1 in x or y) and scaled by a few per cent. TD_MASTER=1 builds the material anew, TD_ONLY=materials leaves meshes and textures alone, TD_STAGE=1 puts them on /Game/TheDrop/Dev/L_Dev_Cast at y -1500 and beyond.
"""
import json
import os
import traceback

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "story37"), "/Game/TheDrop/Props/Story37/People"
ONLY = os.environ.get("TD_ONLY", "")
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal
HLSL = """
// P: place in the mesh, cm, x forward; V: red head, green sway, blue breath
float T = Time * SwaySpeed;
float3 O = 0;
float2 S = float2(sin(T * 0.83 + Phase) + 0.5 * sin(T * 1.71 + Phase * 2.3), cos(T * 0.61 + Phase * 1.7) + 0.4 * sin(T * 1.37 + Phase));
O.xy += S * SwayCm * V.g;
O += N * (BreathCm * V.b * sin(T * 2.7 + Phase));
float Nod = 0.35 * sin(T * 1.9 + Phase * 3.0) + Speaks * (0.75 * sin(Time * 4.7 + Phase) + 0.45 * sin(Time * 7.9 + 1.0));
float Turn = 0.9 * sin(T * 0.41 + Phase * 1.3) + Speaks * 1.1 * sin(Time * 2.3 + Phase);
Nod *= NodDegrees * 0.01745 * V.r;
Turn *= NodDegrees * 0.01745 * V.r;
O.x += Nod * (P.z - HeadZ);
O.z -= Nod * P.x;
O.x -= Turn * P.y;
O.y += Turn * P.x;
return O;
"""
TINT = """
// Hue in turns, brightness as a share; only where the mask is
float3 K = float3(0.57735, 0.57735, 0.57735);
float A = Hue * 6.28318;
float3 R = C * cos(A) + cross(K, C) * sin(A) + K * dot(K, C) * (1.0 - cos(A));
R = max(R, 0.0) * max(1.0 + Bright, 0.05);
return lerp(C, R, saturate(M));
"""


def log(m):
    unreal.log("[TD crowd] " + str(m))


def bring(path, folder, name, options=None):
    t = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", folder), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property("options", options)
    tools.import_asset_tasks([t])
    return eal.load_asset(folder + "/" + name)


def texture(name):
    kind, path = name.rsplit("_", 1)[-1], DEST + "/" + name
    x = bring(os.path.join(SRC, name + ".png"), DEST, name) if ONLY != "materials" or not eal.does_asset_exist(path) else eal.load_asset(path)
    x.set_editor_property("srgb", kind == "BC")
    x.set_editor_property("compression_settings", {"N": unreal.TextureCompressionSettings.TC_NORMALMAP, "ORM": unreal.TextureCompressionSettings.TC_MASKS}.get(kind, unreal.TextureCompressionSettings.TC_DEFAULT))
    eal.save_loaded_asset(x, False)
    return x


def master(tx):
    path = DEST + "/M_Story37_Person"
    if eal.does_asset_exist(path) and os.environ.get("TD_MASTER") != "1":
        return eal.load_asset(path)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Story37_Person", DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", True)

    def node(cls, x, y, **kw):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            n.set_editor_property(k, v)
        return n

    def number(name, value, x, y, index=None):
        n = node(E.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value)
        if index is not None:
            n.set_editor_property("use_custom_primitive_data", True)
            n.set_editor_property("primitive_data_index", index)
        return n

    def custom(code, inputs, x, y, title):
        n = node(E.MaterialExpressionCustom, x, y, code=code, output_type=E.CustomMaterialOutputType.CMOT_FLOAT3, description=title)
        ins = []
        for k in inputs:
            i = E.CustomInput()
            i.set_editor_property("input_name", k)
            ins.append(i)
        n.set_editor_property("inputs", ins)
        for k, (src, pin) in inputs.items():
            if not mel.connect_material_expressions(src, pin, n, k):
                unreal.log_error("[TD crowd] %s: %s not joined" % (title, k))
        return n

    s = {}
    for i, (k, t) in enumerate((("BC", E.MaterialSamplerType.SAMPLERTYPE_COLOR), ("N", E.MaterialSamplerType.SAMPLERTYPE_NORMAL), ("ORM", E.MaterialSamplerType.SAMPLERTYPE_MASKS))):
        s[k] = node(E.MaterialExpressionTextureSampleParameter2D, -900, i * 260, parameter_name=k, texture=tx[k], sampler_type=t)
    hue, bright = number("CoatHue", 0.0, -900, 800, 0), number("CoatBrightness", 0.0, -900, 900, 1)
    tint = custom(TINT, {"C": (s["BC"], "RGB"), "M": (s["ORM"], "B"), "Hue": (hue, ""), "Bright": (bright, "")}, -480, 0, "coat")
    P = E.MaterialProperty
    mel.connect_material_property(tint, "", P.MP_BASE_COLOR)
    mel.connect_material_property(s["N"], "RGB", P.MP_NORMAL)
    mel.connect_material_property(s["ORM"], "R", P.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s["ORM"], "G", P.MP_ROUGHNESS)
    mel.connect_material_property(number("Specular", 0.28, -480, 420), "", P.MP_SPECULAR)
    place, normal, colour, time = node(E.MaterialExpressionPreSkinnedPosition, -1300, 1100), node(E.MaterialExpressionPreSkinnedNormal, -1300, 1200), node(E.MaterialExpressionVertexColor, -1300, 1300), node(E.MaterialExpressionTime, -1300, 1420)
    where = node(E.MaterialExpressionObjectPositionWS, -1700, 1520)
    scale, times, part = node(E.MaterialExpressionConstant3Vector, -1700, 1620, constant=unreal.LinearColor(0.0137, 0.0219, 0.0, 0.0)), node(E.MaterialExpressionMultiply, -1580, 1520), node(E.MaterialExpressionFrac, -1440, 1520)       # the fraction is a plain number, the place in the world is not
    mel.connect_material_expressions(where, "", times, "A")
    mel.connect_material_expressions(scale, "", times, "B")
    mel.connect_material_expressions(times, "", part, "")
    phase = node(E.MaterialExpressionCustom, -1300, 1520, code="return (X.x + X.y) * 6.28318;", output_type=E.CustomMaterialOutputType.CMOT_FLOAT1, description="out of step")
    i = E.CustomInput()
    i.set_editor_property("input_name", "X")
    phase.set_editor_property("inputs", [i])
    mel.connect_material_expressions(part, "", phase, "X")
    ins = {"P": (place, ""), "N": (normal, ""), "V": (colour, ""), "Time": (time, ""), "Phase": (phase, "")}
    for j, (k, v) in enumerate((("Speaks", 0.0), ("SwayCm", 0.9), ("SwaySpeed", 0.55), ("BreathCm", 0.30), ("NodDegrees", 2.0), ("HeadZ", 152.0))):
        ins[k] = (number(k, v, -1300, 1640 + 90 * j), "")
    moves = custom(HLSL, ins, -860, 1200, "they breathe and shift their weight")
    world = node(E.MaterialExpressionTransform, -480, 1200, transform_source_type=E.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=E.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    mel.connect_material_expressions(moves, "", world, "")
    mel.connect_material_property(world, "", P.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("M_Story37_Person: %d pixel and %d vertex instructions, %d samplers" % (st.num_pixel_shader_instructions, st.num_vertex_shader_instructions, st.num_samplers))
    return m


def person(letter, mat, head):
    name = "SM_Story37_Person_" + letter
    path = DEST + "/MI_Story37_Person_" + letter
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Story37_Person_" + letter, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, mat[0])
    for k, t in mat[1].items():
        mel.set_material_instance_texture_parameter_value(i, k, t)
    mel.set_material_instance_scalar_parameter_value(i, "HeadZ", head)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    if ONLY == "materials":
        return
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH), ("import_materials", False), ("import_textures", False), ("import_animations", False), ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)):
        d.set_editor_property(k, v)
    mesh = bring(os.path.join(SRC, name + ".fbx"), DEST, name, ui)
    mesh.set_material(0, i)
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    o = unreal.StaticMeshReductionOptions()
    o.set_editor_property("auto_compute_lod_screen_size", False)
    steps = []
    for share, size in ((1.0, 1.0), (0.45, 0.30), (0.18, 0.12)):
        q = unreal.StaticMeshReductionSettings()
        q.set_editor_property("percent_triangles", share)
        q.set_editor_property("screen_size", size)
        steps.append(q)
    o.set_editor_property("reduction_settings", steps)
    n = ed.set_lods(mesh, o)
    ed.remove_collisions(mesh)
    ed.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.CAPSULE)
    eal.save_loaded_asset(mesh, False)
    b = mesh.get_bounding_box()
    log("%s: %d triangles, %d levels, colours %s, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, neck at %.0f" % (name, mesh.get_num_triangles(0), n, ed.has_vertex_colors(mesh), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, head))


def stage():
    """The four in a row on the cast's little stage, and two of them again, mirrored and in other coats, to look at."""
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level("/Game/TheDrop/Dev/L_Dev_Cast")
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("Story37_"):
            eas.destroy_actor(a)
    for i, (letter, mirrored, hue, bright) in enumerate((("A", 1, 0, 0), ("B", 1, 0, 0), ("C", 1, 0, 0), ("D", 1, 0, 0), ("B", -1, 0.45, 0.9), ("C", -1, 0.5, -0.45))):
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, -1500 - 95 * i, 0), unreal.Rotator(0, 0, 0))
        a.set_actor_label("Story37_%d_%s" % (i, letter))
        a.set_actor_scale3d(unreal.Vector(1, mirrored, 1))
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_static_mesh(eal.load_asset(DEST + "/SM_Story37_Person_" + letter))
        c.set_default_custom_primitive_data_float(0, hue)
        c.set_default_custom_primitive_data_float(1, bright)
    log("stage saved %s" % les.save_current_level())


try:
    heads = json.load(open(os.path.join(SRC, "people.json"), encoding="utf8"))
    for pair in [p for p in os.environ.get("TD_PAIRS", "AB,CD").split(",") if p]:
        tx = {k: texture("T_Story37_People_%s_%s" % (pair, k)) for k in ("BC", "N", "ORM")}
        m = master(tx)
        os.environ["TD_MASTER"] = "0"
        for letter in pair:
            person(letter, (m, tx), float(heads[letter]))
    if os.environ.get("TD_STAGE") == "1":
        stage()
    log("done")
except Exception:
    unreal.log_error("[TD crowd] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
