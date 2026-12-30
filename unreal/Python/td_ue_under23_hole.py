"""THE DROP - the hole of mission 2.3 "Under the Pavement", from the road of Dalton Street down into the void under it. blender/under23/td_under23_hole.py makes the meshes.

  q.ue("unreal/Python/td_ue_under23_hole.py", tag="[TD hole23]", who="lead", level=True, env={"TD_PART": "street"}, timeout=900)      SM_Under23_Street and _Ground: the street with the opening cut out
  q.ue("unreal/Python/td_ue_under23_hole.py", tag="[TD hole23]", who="lead", level=False, env={"TD_PART": "props"}, timeout=1800)     everything out of export/under23. TD_ONLY=Rim,Shaft: only these

The first part opens L_M2_StreetBelow to see where the actor "Crack" lies, whose transform is the frame of all of it, and saves nothing but its two meshes.
"""
import math
import os
import sys
import traceback

import unreal

TAG = "[TD hole23]"
DEST = "/Game/TheDrop/Props/Under23"
LEVEL = "/Game/TheDrop/Maps/L_M2_StreetBelow"
eal = unreal.EditorAssetLibrary


def log(m):
    unreal.log("%s %s" % (TAG, m))


def outline(half_x, half_y, n=48):
    """The opening's irregular line, the same one as outline() in td_under23_hole.py: centimetres in the crack's own frame, Unreal's y (the other way round than Blender's)."""
    out = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** 2.7 + abs(s) ** 2.7) ** (-1.0 / 2.7)
        r *= 1.0 + 0.030 * math.sin(2 * a + 1.1) + 0.028 * math.sin(3 * a + 0.4) + 0.022 * math.sin(5 * a + 2.0) + 0.016 * math.sin(7 * a + 0.7)
        out.append((half_x * r * c, -half_y * r * s))
    return out


def street():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    crack = next(a for a in actors if a.get_actor_label().split(" ")[-1].endswith("Crack") and isinstance(a, unreal.StaticMeshActor) and "Plate" not in a.get_actor_label())
    frame = crack.get_actor_transform()
    log("the crack %s at %s, turned %s, scale %s" % (crack.get_actor_label(), frame.translation, frame.rotation.rotator(), frame.scale3d))
    prims, bools, utils, q = unreal.GeometryScript_Primitives, unreal.GeometryScript_MeshBooleans, unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries
    tool = unreal.DynamicMesh()
    line = outline(108.5, 93.5)
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(line, line[1:] + line[:1])) < 0:
        line.reverse()                                                 # the prism is a solid only if its line goes round to the left
    prims.append_simple_extrude_polygon(tool, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(location=[0.0, 0.0, -900.0]), [unreal.Vector2D(*p) for p in line], 1000.0)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for name in ("Street", "Ground"):
        who = [a for a in actors if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh is not None and a.static_mesh_component.static_mesh.get_name() == "SM_Dalton_" + name]
        old = who[0].static_mesh_component.static_mesh
        log("%s: %d actor(s) wear %s, the first is %s at %s" % (name, len(who), old.get_path_name(), who[0].get_actor_label(), who[0].get_actor_transform().translation))
        path = "%s/SM_Under23_%s" % (DEST, name)
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
        new = eal.duplicate_asset(old.get_path_name().split(".")[0], path)
        dyn = unreal.DynamicMesh()
        utils.copy_mesh_from_static_mesh(old, dyn, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0))
        before = int(q.get_num_triangle_i_ds(dyn))
        bools.apply_mesh_boolean(dyn, who[0].get_actor_transform(), tool, frame, unreal.GeometryScriptBooleanOperation.TRIM_INSIDE, unreal.GeometryScriptMeshBooleanOptions(fill_holes=False, simplify_output=False))
        after = int(q.get_num_triangle_i_ds(dyn))
        o = unreal.GeometryScriptCopyMeshToAssetOptions(enable_recompute_normals=False, enable_recompute_tangents=False, replace_materials=False, emit_transaction=False)
        utils.copy_mesh_to_static_mesh(dyn, new, o, unreal.GeometryScriptMeshWriteLOD(write_hi_res_source=False, lod_index=0))
        a, b = old.get_bounding_box(), new.get_bounding_box()
        slots = [(str(x.material_slot_name), x.material_interface.get_name() if x.material_interface else None) for x in new.static_materials]
        same = slots == [(str(x.material_slot_name), x.material_interface.get_name() if x.material_interface else None) for x in old.static_materials]
        log("SM_Under23_%s: %d triangles, were %d; box %s to %s, was %s to %s; %d slots, the same: %s; Nanite %s; collision %s; saved %s" % (name, after, before, b.min, b.max, a.min, a.max, len(slots), same,
            new.get_editor_property("nanite_settings").get_editor_property("enabled"), new.get_editor_property("body_setup").get_editor_property("collision_trace_flag"), eal.save_loaded_asset(new, False)))
        for w in who:
            w.static_mesh_component.set_static_mesh(new)               # in this session only, for the lines below: the level is not saved
    for x, y in [(0.0, 0.0)] + [p for r in (0.55, 0.97) for p in outline(108.5 * r, 93.5 * r, 8)] + outline(125.0, 110.0, 6):
        p = unreal.MathLibrary.transform_location(frame, unreal.Vector(x, y, 0.0))
        z, seen = p.z + 150.0, []
        for _ in range(12):
            hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(p.x, p.y, z), unreal.Vector(p.x, p.y, -12000.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
            if hit is None:
                break
            t = hit.to_tuple()
            who = next((v for v in t if isinstance(v, unreal.Actor)), None)
            at = t[4] if isinstance(t[4], unreal.Vector) else t[5]
            seen.append("%.0f %s" % (at.z, who.get_actor_label() if who else "?"))
            z = at.z - 2.0
        log("down at %.0f %.0f of the crack (%.0f %.0f, from %.0f): %s" % (x, y, p.x, p.y, p.z, "; ".join(seen) or "nothing"))


# ------------------------------------------------------------------ what comes out of export/under23
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "under23")
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
SETS = ("Rim", "Shaft", "Bits", "Beam", "Mud")                       # baked sets; the slot of a mesh has the name of its set. Slot Ground: the hole's own rock and fill
SHAPE = ("SM_Under23_Shaft", "SM_Under23_Cave")                      # their collision is the mesh itself
BOXES = ("SM_Under23_Rim", "SM_Under23_Slab_1", "SM_Under23_Slab_2", "SM_Under23_Slab_3", "SM_Under23_Slab_4")
MESHES = SHAPE + BOXES + ("SM_Under23_Beam", "SM_Under23_BeamMud", "SM_Under23_BeamEnd")
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
mel, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_error("%s %s.%s: %s" % (TAG, o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def wanted(name):
    return not ONLY or any(name.replace("SM_Under23_", "").startswith(o) for o in ONLY)


MUD = """// Edge: 0 at the rim of the skin, 1 from 5 cm inwards (blender/under23/td_under23_mud_edge.py). Near the rim it breaks along its own cracks and into flakes; between them one sees the timber.
float whole = saturate((dot(C, 0.3333) - 0.012) / 0.045), grain = saturate((N - 0.012) / 0.04);
Damp = lerp(0.55, 1.0, smoothstep(0.02, 0.75, Edge + 0.25 * (grain - 0.5)));
return smoothstep(0.30, 0.62, Edge * 1.9 + 0.38 * whole + 0.34 * grain - 0.10);"""


def mud_material():
    """The dried mud over the figures on the beam: it thins out to flakes and dust instead of ending like a sheet of paper."""
    path, p = MATS + "/M_Under23_Mud", unreal.MaterialProperty
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Under23_Mud", MATS, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):                                                # one by one: delete_all_material_expressions can crash the editor
        left = list(mel.get_material_expressions(m))
        for e in left:
            mel.delete_material_expression(m, e)
        if not left:
            break
    props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, dither_opacity_mask=True, opacity_mask_clip_value=0.33)

    def ex(kind, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + kind), x, y)
        props(e, **kw)
        return e

    st = unreal.MaterialSamplerType
    pic = lambda n, x, y, s: ex("TextureSample", x, y, texture=eal.load_asset(TEX + "/T_Under23_Mud_" + n), sampler_type=s)  # noqa: E731
    bc, nm, orm = pic("BC", -900, 0, st.SAMPLERTYPE_COLOR), pic("N", -900, 260, st.SAMPLERTYPE_NORMAL), pic("ORM", -900, 520, st.SAMPLERTYPE_MASKS)
    fine = pic("BC", -900, 780, st.SAMPLERTYPE_COLOR)
    mel.connect_material_expressions(ex("TextureCoordinate", -1150, 780, u_tiling=5.3, v_tiling=2.65), "", fine, "UVs")
    edge = ex("VertexColor", -900, 1040)
    c = ex("Custom", -500, 500, code=MUD, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description="frayed edge")
    pins = []
    for n in ("C", "N", "Edge"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        pins.append(i)
    c.set_editor_property("inputs", pins)
    out = unreal.CustomOutput()
    props(out, output_name="Damp", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c.set_editor_property("additional_outputs", [out])
    tone = ex("Multiply", -250, 0)
    ok = [mel.connect_material_expressions(a, o, b, i) for a, o, b, i in ((bc, "RGB", c, "C"), (fine, "G", c, "N"), (edge, "R", c, "Edge"), (bc, "RGB", tone, "A"), (c, "Damp", tone, "B"))]
    ok += [mel.connect_material_property(a, o, q) for a, o, q in ((tone, "", p.MP_BASE_COLOR), (nm, "RGB", p.MP_NORMAL), (orm, "R", p.MP_AMBIENT_OCCLUSION), (orm, "G", p.MP_ROUGHNESS), (c, "return", p.MP_OPACITY_MASK))]
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("M_Under23_Mud: wires %s" % ("all there" if all(ok) else ok))
    return m


def things():
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    sets = [k for k in SETS if os.path.exists(os.path.join(SRC, "T_Under23_%s_BC.png" % k)) and (wanted(k) or (k == "Bits" and wanted("Shaft")) or (k == "Mud" and wanted("Beam")))]
    todo = [("T_Under23_%s_%s" % (k, x), x) for k in sets for x in ("BC", "N", "ORM")]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n, _ in todo])
    for n, x in todo:
        t = eal.load_asset(TEX + "/" + n)
        props(t, srgb=x == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[x], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if x == "N" else g.TEXTUREGROUP_WORLD)
        if x == "N":
            props(t, flip_green_channel=True)                          # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    baked = eal.load_asset("/Game/TheDrop/Props/Below22/Materials/M_Below22_Baked")
    for k in sets:
        path = MATS + "/MI_Under23_" + k
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under23_" + k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, baked)
        for x, q in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, q, eal.load_asset(TEX + "/T_Under23_%s_%s" % (k, x)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", 0.0)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    log("%d textures, sets %s" % (len(todo), sets))
    names = [n for n in MESHES if wanted(n) and os.path.exists(os.path.join(SRC, n + ".fbx"))]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    ground = eal.load_asset("/Game/TheDrop/Environment/Hole/Materials/M_Hole_Ground")
    mud = mud_material() if "SM_Under23_BeamMud" in names else None
    for n in names:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            unreal.log_error(TAG + " FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            m = ground if k == "Ground" else mud if k == "Mud" else eal.load_asset(MATS + "/MI_Under23_" + k)
            if m is None:
                unreal.log_error("%s %s: nothing for its slot %s" % (TAG, n, k))
            else:
                s.set_material(i, m)
        flags = unreal.CollisionTraceFlag
        props(s.get_editor_property("body_setup"), collision_trace_flag=flags.CTF_USE_COMPLEX_AS_SIMPLE if n in SHAPE else flags.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=n not in SHAPE)                              # the shaft and the cave are walked in and climbed in: what one sees is what one touches
        s.set_editor_property("nanite_settings", ns)
        if n in BOXES:
            boxes(s, n)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, saved" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def boxes(s, n):
    """Simple shapes: one box for a slab; for the rim eight round the opening."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(s)
    b = s.get_bounding_box()
    want = []
    if n.endswith("Rim"):
        for i in range(8):
            a = math.radians(45.0 * i)
            x, y = (95.0 + 22.0) * math.cos(a), (75.0 + 22.0) * math.sin(a)
            if i % 2:
                x, y = x * 1.18, y * 1.18
            want.append(((x, y, -14.0), (34.0 if i % 4 == 0 else 84.0, 34.0 if i % 4 == 2 else 84.0, 25.0) if i % 2 == 0 else (52.0, 52.0, 25.0), 0.0 if i % 2 == 0 else 45.0))
    else:
        c, e = b.get_center() if hasattr(b, "get_center") else (b.min + b.max) * 0.5, b.max - b.min
        want.append(((c.x, c.y, c.z), (e.x * 0.94, e.y * 0.94, e.z * 0.80), 0.0))
    body = s.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    elems = []
    for at, size, yaw in want:
        k = unreal.KBoxElem()
        props(k, center=unreal.Vector(*at), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), x=size[0], y=size[1], z=size[2])
        elems.append(k)
    agg.set_editor_property("box_elems", elems)
    body.set_editor_property("agg_geom", agg)
    log("%s: %d boxes to bump into" % (n, sub.get_simple_collision_count(s)))


try:
    if os.environ.get("TD_PART", "props") == "street":
        street()
    else:
        things()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
