"""THE DROP - hair that shows below a helmet's rim, as cards: SM_<Name>_HelmetHair (blender/cast/helmet_hair.py cuts it from the cards that her MetaHuman has).

  q.ue("unreal/Python/td_ue_helmet_hair.py", tag="[TD helmet hair]", who="lead", level=False, env={"TD_HAIR": "out", "TD_NAMES": "Lena,Priya,Hana,Ruiz"})     cards, sheets and what the materials say -> review/q/helmet_hair/
  ... env={"TD_HAIR": "in", ...}                                                                                                                       the cut pieces -> Characters/<Name>/Kit/
"""
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_sump42_dive as W  # noqa: E402  the tools

W.TAG = "[TD helmet hair]"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
OUT = os.path.join(W.ROOT, "export", "HelmetHair")                                  # the cut pieces
RAW = os.path.join(W.ROOT, "review", "q", "helmet_hair")                            # what comes out of the engine to be cut: it is hers already and need not be kept twice
NAMES = [n for n in os.environ.get("TD_NAMES", "Lena").split(",") if n]


def export(asset, path, options=None):
    t = unreal.AssetExportTask()
    W.props(t, object=asset, filename=path, automated=True, prompt=False, replace_identical=True, options=options)
    ok = unreal.Exporter.run_asset_export_task(t)
    if not ok:
        W.warn("not exported: %s %s" % (asset.get_name(), [str(e) for e in t.get_editor_property("errors")][:3]))
    return ok


def about(m):
    """What a material instance says, up to its parent."""
    o = {"name": m.get_name(), "parents": []}
    p = m
    while isinstance(p, unreal.MaterialInstance):
        p = p.get_editor_property("parent")
        o["parents"].append(p.get_path_name() if p else None)
    b = m.get_base_material()
    o["blend"], o["model"], o["two"] = str(b.get_editor_property("blend_mode")), str(b.get_editor_property("shading_model")), b.get_editor_property("two_sided")
    o["scalar"] = {str(n): mel.get_material_instance_scalar_parameter_value(m, n) for n in mel.get_scalar_parameter_names(b)}
    o["vector"] = {str(n): list(mel.get_material_instance_vector_parameter_value(m, n).to_tuple()) for n in mel.get_vector_parameter_names(b)}
    o["texture"] = {str(n): (lambda t: t.get_path_name() if t else None)(mel.get_material_instance_texture_parameter_value(m, n)) for n in mel.get_texture_parameter_names(b)}
    o["switch"] = {str(n): mel.get_material_instance_static_switch_parameter_value(m, n) for n in mel.get_static_switch_parameter_names(b)}
    return o


def out(name):
    home = "%s/%s/Grooms" % (W.BUILT, name)
    os.makedirs(RAW, exist_ok=True)
    say, all_ = {}, [str(p).split(".")[0] for p in eal.list_assets(home, recursive=True)]
    cards = [p for p in all_ if p.split("/")[-1].startswith("Hair_") and "_CardsMesh_" in p]
    ui = unreal.FbxExportOption()
    W.props(ui, ascii=False, collision=False, level_of_detail=False, vertex_color=True)
    for p in cards:
        m = eal.load_asset(p)
        n = p.split("/")[-1]
        b = m.get_bounding_box()
        say[n] = dict(tris=m.get_num_triangles(0), uvs=m.get_num_uv_channels(0) if hasattr(m, "get_num_uv_channels") else None, box=[b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z], slots=[(str(k.get_editor_property("material_slot_name")), k.get_editor_property("material_interface").get_path_name() if k.get_editor_property("material_interface") else None) for k in m.get_editor_property("static_materials")])
        export(m, os.path.join(RAW, "%s_%s.fbx" % (name, n)), ui)
    for p in [p for p in all_ if "/Textures/" in p and p.split("/")[-1].startswith("Hair_")]:
        t = eal.load_asset(p)
        n = p.split("/")[-1]
        say[n] = dict(size=[t.blueprint_get_size_x(), t.blueprint_get_size_y()], kind=str(t.get_editor_property("compression_settings")), srgb=t.get_editor_property("srgb"))
        export(t, os.path.join(RAW, "%s_%s.png" % (name, n)))
    for p in [p for p in all_ if p.split("/")[-1].startswith("MI_WI_Hair_")]:
        try:
            say[p.split("/")[-1]] = about(eal.load_asset(p))
        except Exception as e:  # noqa
            say[p.split("/")[-1]] = str(e)[:300]
    for p in all_:
        g = eal.load_asset(p)
        if isinstance(g, unreal.GroomAsset) and p.split("/")[-1].startswith(("Hair_", "GroomAsset_0")):
            o = {}
            for k in ("hair_groups_cards", "hair_groups_lod", "hair_groups_materials", "hair_groups_info"):
                try:
                    o[k] = [x.export_text()[:1500] for x in g.get_editor_property(k)]
                except Exception as e:  # noqa
                    o[k] = str(e)[:160]
            say["groom " + p.split("/")[-1]] = o
    f = eal.load_asset("%s/%s/Face/SKM_MHC_%s_FaceMesh" % (W.BUILT, name, name))
    try:
        pose = unreal.AnimPoseExtensions.get_reference_pose(f.get_editor_property("skeleton"))
        say["head of the skeleton"] = str(unreal.AnimPoseExtensions.get_ref_bone_pose(pose, "head", unreal.AnimPoseSpaces.WORLD).translation)
    except Exception as e:  # noqa
        say["head of the skeleton"] = str(e)[:160]
    json.dump(say, open(os.path.join(RAW, name + "_says.json"), "w"), indent=1, default=str)
    W.log("%s: %d card meshes, %s" % (name, len(cards), {k: v["tris"] for k, v in say.items() if isinstance(v, dict) and "tris" in v}))


def dump(path, name):
    """The graph of a material or of a function, so that one can read it: what every node is, and what hangs on its inputs."""
    m = eal.load_asset(path)
    all_ = [e for e in unreal.ObjectIterator(unreal.MaterialExpression) if e.get_outer() == m]
    o = {}
    for e in all_:
        d = {"class": e.get_class().get_name().replace("MaterialExpression", "")}
        for k in ("parameter_name", "default_value", "code", "material_function", "input_name", "output_name", "desc", "texture", "r", "constant", "name", "const_exponent", "const_a", "const_b", "coordinate_index"):
            try:
                v = e.get_editor_property(k)
                d[k] = v.get_path_name() if isinstance(v, unreal.Object) else str(v)[:400]
            except Exception:  # noqa: not every node has it
                pass
        try:
            names, nodes = list(mel.get_material_expression_input_names(e)), list(mel.get_inputs_for_material_expression(m, e))
            d["in"] = [(str(names[i]) if i < len(names) else str(i), x.get_name() if x else None, str(mel.get_input_node_output_name_for_material_expression(e, x)) if x else None) for i, x in enumerate(nodes)]
        except Exception as x:  # noqa
            d["in"] = str(x)[:200]
        o[e.get_name()] = d
    if isinstance(m, unreal.Material):
        o["OUT"] = {}
        for p in ("BASE_COLOR", "METALLIC", "SPECULAR", "ROUGHNESS", "ANISOTROPY", "EMISSIVE_COLOR", "OPACITY", "OPACITY_MASK", "NORMAL", "TANGENT", "WORLD_POSITION_OFFSET", "SUBSURFACE_COLOR", "CUSTOM_DATA0", "CUSTOM_DATA1", "AMBIENT_OCCLUSION", "PIXEL_DEPTH_OFFSET", "SHADING_MODEL", "MATERIAL_ATTRIBUTES"):
            q = getattr(unreal.MaterialProperty, "MP_" + p, None)
            x = mel.get_material_property_input_node(m, q) if q is not None else None
            if x is not None:
                o["OUT"][p] = (x.get_name(), str(mel.get_material_property_input_node_output_name(m, q)))
    json.dump(o, open(os.path.join(RAW, name + "_graph.json"), "w"), indent=0, default=str)
    W.log("%s: %d nodes, functions %s" % (path, len(all_), sorted({d["material_function"] for d in o.values() if "material_function" in d})[:12]))
    return o


def graphs(_):
    """The hair material of the MetaHumans and the functions in it."""
    seen, todo = set(), ["/Game/TheDrop/Characters/MetaHumans/Built/Common/Materials/M_hair_v4"]
    while todo:
        p = todo.pop().split(".")[0]
        if p in seen or not p.startswith("/Game"):
            continue
        seen.add(p)
        todo += [d["material_function"] for d in dump(p, p.split("/")[-1]).values() if "material_function" in d]


# ------------------------------------------------------------------ into the engine
HAIR = "/Game/TheDrop/Characters/HelmetHair"
SOURCE = "/Game/TheDrop/Characters/MetaHumans/Built/Common/Materials/M_hair_v4"
SHARED = W.BUILT + "/Common/Optional/Grooms/GroomAssets/Hair/%s/%s_CardsAtlas_%s"      # sheets that several heads have in common
MADE = []
SCATTER = {}                                                                        # found by trial: 0 is what her cards on the bare head have
SCREEN = (1.0, 0.16, 0.06)                                                          # how much of the picture's height the head fills when a level of detail takes over


def nodes(m):
    return [e for e in unreal.ObjectIterator(unreal.MaterialExpression) if e.get_outer() == m]


def master():
    """The hair material of the MetaHumans for a plain mesh. What it asks of a strand (HairAttributes: nothing answers there outside of a groom) comes from the sheets of the cards instead: coverage,
    depth and seed from the one, direction and way along the strand from the other. All else in it is as it was, so that hair under a helmet has the colour and the light of hair without one."""
    path = HAIR + "/M_TD_HelmetHair"
    if eal.does_asset_exist(path):
        if os.environ.get("TD_MASTER") != "1" or MADE:                               # once a run is enough: the pieces before it wear it already
            return eal.load_asset(path)
        eal.delete_asset(path)
    MADE.append(path)
    m = eal.duplicate_asset(SOURCE, path)
    all_ = nodes(m)
    old = [e for e in all_ if isinstance(e, unreal.MaterialExpressionHairAttributes)][0]

    def new(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        W.props(e, **kw)
        return e
    lena = W.BUILT + "/Lena/Grooms/Textures/Hair_S_BrushCut_CardsAtlas_"
    linear = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    a = new("TextureSampleParameter2D", -4600, 0, parameter_name="HH_Attribute", texture=eal.load_asset(lena + "Attribute"), sampler_type=linear)
    t = new("TextureSampleParameter2D", -4600, 300, parameter_name="HH_Tangent", texture=eal.load_asset(lena + "Tangent"), sampler_type=linear)
    c = new("Custom", -4350, 300, code="return normalize(T * 2.0 - 1.0 + float3(0, 1e-4, 0));", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    i = unreal.CustomInput()
    i.set_editor_property("input_name", "T")
    c.set_editor_property("inputs", [i])
    w = new("Transform", -4150, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    uv = new("TextureCoordinate", -4600, 600, coordinate_index=0)
    length = new("ScalarParameter", -4600, 700, parameter_name="HH_Length", default_value=3.0)
    half = new("Constant", -4600, 800, r=0.5)
    none = new("Constant", -4600, 880, r=0.0)
    one = new("Constant3Vector", -4600, 960, constant=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    mel.connect_material_expressions(t, "RGB", c, "T")
    mel.connect_material_expressions(c, "", w, "")
    give = {"Tangent": (w, ""), "U": (t, "A"), "V": (half, ""), "Root UV": (uv, ""), "Group Index": (none, ""), "Length": (length, ""), "BaseColor": (one, ""), "Depth": (a, "G"), "Seed": (a, "B"), "Coverage": (a, "R")}
    done = []
    for e in all_:
        names, ins = [str(x) for x in mel.get_material_expression_input_names(e)], list(mel.get_inputs_for_material_expression(m, e))
        for k, x in enumerate(ins):
            if x == old:
                n = names[k] if k < len(names) else ""
                asked = "Root UV" if n == "RootUVs" else str(mel.get_input_node_output_name_for_material_expression(e, x))
                src, pin = give[asked]
                ok = mel.connect_material_expressions(src, pin, e, "" if n == "None" else n)
                done.append((e.get_name().replace("MaterialExpression", ""), n, asked, ok))
    left = [e.get_name() for e in all_ for x in mel.get_inputs_for_material_expression(m, e) if x == old]
    W.log("the master: %d places rewired, not connected %s, still asking the strand %s" % (len(done), [d for d in done if not d[3]], left))
    # HH_Scatter: light that wanders from strand to strand. HH_Dither: 1 dissolves the strands' edges as the cards of a groom do, 0 cuts them out hard. HH_Shadow: 0 casts none, for the helmet's falls
    # there already, and the cards would throw theirs on each other and on her neck
    out = [e for e in all_ if isinstance(e, unreal.MaterialExpressionSetMaterialAttributes) and "Opacity Mask" in [str(x) for x in mel.get_material_expression_input_names(e)] and "Pixel Depth Offset" in [str(x) for x in mel.get_material_expression_input_names(e)]][0]
    ins = dict(zip([str(x) for x in mel.get_material_expression_input_names(out)], mel.get_inputs_for_material_expression(m, out)))
    dither = ins["Opacity Mask"]
    share = [x for x in mel.get_inputs_for_material_expression(m, dither) if x][0]
    scatter = new("ScalarParameter", -400, -300, parameter_name="HH_Scatter", default_value=0.0)
    soft, casts = new("ScalarParameter", -800, 800, parameter_name="HH_Dither", default_value=1.0), new("ScalarParameter", -800, 900, parameter_name="HH_Shadow", default_value=0.0)
    edge, dark, shade = new("LinearInterpolate", -550, 700), new("Multiply", -550, 880), new("ShadowReplace", -300, 700)
    more = [mel.connect_material_expressions(*x) for x in ((scatter, "", out, "Scatter or Metallic"), (share, "", edge, "A"), (dither, "Result", edge, "B"), (soft, "", edge, "Alpha"), (share, "", dark, "A"), (casts, "", dark, "B"),
                                                           (edge, "", shade, "Default"), (dark, "", shade, "Shadow"), (shade, "", out, "Opacity Mask"))]
    W.log("scatter, mask and shadow: %s, the mask was %s of %s" % (more, dither.get_name(), share.get_name()))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    W.log("the master: %d pixel instructions, %d samplers" % (st.num_pixel_shader_instructions, st.num_samplers))
    return m


def skin_of(name, parent):
    """Her own card material, number for number, on the new master."""
    home = "%s/%s/Grooms" % (W.BUILT, name)
    was = [eal.load_asset(str(p).split(".")[0]) for p in eal.list_assets(home, recursive=False) if "/MI_WI_Hair_" in str(p) and str(p).split(".")[0].endswith("_Hair_Cards")][0]
    path = "/Game/TheDrop/Characters/%s/Kit/MI_%s_HelmetHair" % (name, name)
    i = eal.load_asset(path) if eal.does_asset_exist(path) else W.tools.create_asset(path.rsplit("/", 1)[1], path.rsplit("/", 1)[0], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent)
    b = was.get_base_material()
    for n in mel.get_scalar_parameter_names(b):
        mel.set_material_instance_scalar_parameter_value(i, n, mel.get_material_instance_scalar_parameter_value(was, n))
    for n in mel.get_vector_parameter_names(b):
        mel.set_material_instance_vector_parameter_value(i, n, mel.get_material_instance_vector_parameter_value(was, n))
    for n in mel.get_texture_parameter_names(b):
        t = mel.get_material_instance_texture_parameter_value(was, n)
        if t is not None:
            mel.set_material_instance_texture_parameter_value(i, n, t)
    for n in mel.get_static_switch_parameter_names(b):
        mel.set_material_instance_static_switch_parameter_value(i, n, mel.get_material_instance_static_switch_parameter_value(was, n))
    cut = was.get_name()[len("MI_WI_"):-len("_Hair_Cards")]                          # Hair_S_LowPonytail
    sheet = "%s/Textures/%s_CardsAtlas_" % (home, cut)
    for n in ("Attribute", "Tangent"):
        t = eal.load_asset(sheet + n) if eal.does_asset_exist(sheet + n) else eal.load_asset(SHARED % (cut, cut, n))
        mel.set_material_instance_texture_parameter_value(i, "HH_" + n, t)
    mel.set_material_instance_scalar_parameter_value(i, "PixelDepthOffset", 0.0)       # pressed flat it lies nearer to the skin than the offset is deep
    mel.set_material_instance_scalar_parameter_value(i, "HH_Scatter", SCATTER.get(name, 0.0))
    try:
        i.set_editor_property("base_property_overrides", was.get_editor_property("base_property_overrides"))
    except Exception as e:  # noqa
        W.log("no overrides: %s" % str(e)[:120])
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return i


def bring(name):
    nm = "SM_%s_HelmetHair" % name
    folder = "/Game/TheDrop/Characters/%s/Kit" % name
    files = [f for f in (os.path.join(OUT, "%s_LOD%d.fbx" % (nm, k)) for k in range(4)) if os.path.exists(f)]
    look = skin_of(name, master())
    if eal.does_asset_exist(folder + "/" + nm):
        eal.delete_asset(folder + "/" + nm)
    ui = unreal.FbxImportUI()
    W.props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    W.props(ui.static_mesh_import_data, combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    m = W.bring(files[0], folder, nm, ui)
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    got = [ed.import_lod(m, k, f) for k, f in enumerate(files) if k]
    for k in range(len(m.get_editor_property("static_materials"))):
        m.set_material(k, look)
    try:
        ed.set_lod_screen_sizes(m, list(SCREEN[:m.get_num_lods()]))
    except Exception as e:  # noqa
        W.log("screen sizes: %s" % str(e)[:160])
    eal.save_loaded_asset(m, False)
    b = m.get_bounding_box()
    W.log("%s: levels %s of %s triangles, imported %s, slots %d wear %s, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (nm, m.get_num_lods(), [m.get_num_triangles(k) for k in range(m.get_num_lods())], got, len(m.get_editor_property("static_materials")), look.get_name(),
          b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def stage(_):
    """/Game/TheDrop/Dev/L_Dev_HelmetHair: each of them with the rope helmet and, two metres to her left, without it. They look along -x, at y 0, 400, 800, 1200; a dim room, so that the player's lamp does the work."""
    level, chars = "/Game/TheDrop/Dev/L_Dev_HelmetHair", "/Game/TheDrop/Characters/"
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(level):
        les.load_level(level)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(level)

    def put(cls, at, yaw=0.0, pitch=0.0):
        return eas.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))

    def box(at, size):
        a = put(unreal.StaticMeshActor, at)
        a.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cube"))
        a.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
        a.set_actor_scale3d(unreal.Vector(*[x / 100.0 for x in size]))
    box((0, 600, -10), (3000, 4000, 20))
    box((160, 600, 150), (20, 4000, 300))
    put(unreal.PlayerStart, (-500, 0, 100))
    k = put(unreal.SkyLight, (0, 0, 500)).get_component_by_class(unreal.SkyLightComponent)
    k.set_mobility(unreal.ComponentMobility.MOVABLE)
    W.props(k, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=eal.load_asset("/Engine/EngineResources/GrayTextureCube"), intensity=1.0)
    for i, n in enumerate(("Lena", "Priya", "Hana", "Ruiz")):
        for bare in (0, 1):
            p = put(unreal.TDPerson, (0, 400 * i + 200 * bare, 90), 180.0)
            p.set_actor_label(n + (" bare" if bare else ""))
            W.props(p, human=unreal.load_object(None, "%s/%s/BP_%s.BP_%s_C" % (W.BUILT, n, n, n)), kit=eal.load_asset(chars + "%s/Kit/SKM_%s_Kit" % (n, n)), idle=eal.load_asset(chars + "%s/Kit/AS_TD_%s_Idle" % (n, n)), person_name=n, faces_player=False)
            if not bare:
                W.props(p, hidden_under_helmet=[unreal.Name("Hair")], hat=eal.load_asset(chars + "Eli/Kit/SM_Eli_Helmet"), hat_of=eal.load_asset(W.BUILT + "/Eli/Face/SKM_MHC_Eli_FaceMesh"), hat_size=0.97)
    W.log("stage saved %s" % les.save_current_level())


TRY = [dict(HH_Scatter=0.0), dict(HH_Scatter=0.07), dict(HH_Scatter=0.0, SpecEdge=0.3, SpecFront=0.3), dict(HH_Scatter=0.0, HH_Shadow=1.0), dict(HH_Scatter=0.07, HH_Shadow=1.0)]
EYE = {"Lena": 164.0, "Priya": 156.0, "Hana": 156.0, "Ruiz": 170.0}


def trial(_):
    """On the same stage, a row for each of them at x 0, -400, -800 and -1200: at y -100 the person herself, bare and without an idle, then along -y from -250 bald heads that wear the piece, each with other
    numbers in its material (TRY). All stand the same way and each has a lamp of its own behind, where the camera goes, so that the light on the piece can be held against the light on her own cards
    (TD_Strands 0, TD_Mist 0, TD_Lamp off: the player's lamp goes easy on people's faces, and a bald head is nobody)."""
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level("/Game/TheDrop/Dev/L_Dev_HelmetHair")
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("try "):
            eas.destroy_actor(a)
    for r, n in enumerate(("Lena", "Priya", "Hana", "Ruiz")):
        kit, x = "/Game/TheDrop/Characters/%s/Kit/" % n, -400 * r
        p = eas.spawn_actor_from_class(unreal.TDPerson, unreal.Vector(x, -100, 90), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
        p.set_actor_label("try person " + n)
        W.props(p, human=unreal.load_object(None, "%s/%s/BP_%s.BP_%s_C" % (W.BUILT, n, n, n)), kit=eal.load_asset(kit + "SKM_%s_Kit" % n), person_name=n, faces_player=False)
        for y in [-100] + [-250 - 150 * k for k in range(len(TRY))]:
            f = eas.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x + 48, y + 10, EYE[n] + 3), unreal.Rotator(roll=0.0, pitch=-6.0, yaw=192.0))
            f.set_actor_label("try lamp %s %d" % (n, y))
            c = f.get_component_by_class(unreal.SpotLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            W.props(c, intensity_units=unreal.LightUnits.CANDELAS, attenuation_radius=140.0, inner_cone_angle=30.0, outer_cone_angle=55.0, source_radius=1.0)
            c.set_intensity(40.0)
        for k, say in enumerate(TRY):
            at, way = unreal.Vector(x, -250 - 150 * k, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0)
            head = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, at, way)
            head.skeletal_mesh_component.set_skinned_asset_and_update(eal.load_asset("%s/%s/Face/SKM_MHC_%s_FaceMesh" % (W.BUILT, n, n)))
            hair = eas.spawn_actor_from_class(unreal.StaticMeshActor, at, way)
            hair.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            hair.static_mesh_component.set_static_mesh(eal.load_asset(kit + "SM_%s_HelmetHair" % n))
            i = unreal.new_object(unreal.MaterialInstanceConstant, outer=hair, name="MI_try_%d" % k)
            mel.set_material_instance_parent(i, eal.load_asset(kit + "MI_%s_HelmetHair" % n))
            for w, v in say.items():
                mel.set_material_instance_scalar_parameter_value(i, w, v)
            mel.update_material_instance(i)
            hair.static_mesh_component.set_material(0, i)
            head.set_actor_label("try head %s %d" % (n, k))
            hair.set_actor_label("try hair %s %d" % (n, k))
    W.log("trials %s, saved %s" % (TRY, les.save_current_level()))


def main():
    for job in os.environ.get("TD_HAIR", "out").split(","):
        for n in NAMES if job not in ("stage", "try", "graph") else NAMES[:1]:
            try:
                {"out": out, "graph": graphs, "in": bring, "stage": stage, "try": trial}[job](n)
            except Exception:  # noqa: one that fails must not stop the others
                W.warn("%s %s FAILED %s" % (job, n, traceback.format_exc()))
    W.log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
