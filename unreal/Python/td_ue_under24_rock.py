"""THE DROP - brings the rock and passages of mission 2.4 into the project: export/under24 (blender/under24/td_under24_rock.py) -> /Game/TheDrop/Props/Under24.

  tools/td_queue.py: q.ue(".../unreal/Python/td_ue_under24_rock.py", "[TD rock24]", who, {"TD_ONLY": "Yard,Tiles"})

TD_ONLY picks by the beginning of the name: Walk, Ginnel, Yard, Chapel, PitTop, Tub, Stopping, AirDoor, Tiles (the tiled textures and M_Under24_Rock), Master (the material
built again), Set (all baked textures) or SetKit, SetPit and so on.
SM_Under24_<X>_Walk are the plain shapes one walks on and bumps into (steps as a ramp); the seen mesh carries them as its complex collision. As long as there is no
export/under24/SM_Under24_<X>.fbx, the plain shape stands in for it.
"""
import os
import re
import traceback

import unreal

TAG = "[TD rock24]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "under24"), "/Game/TheDrop/Props/Under24"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WALKED = ("Ginnel", "Yard", "Chapel")
MESHES = WALKED + ("PitTop", "Tub", "Stopping", "AirDoor")
SETS = ("Kit", "Front", "Iron", "Pit", "Tub", "Stop", "Door")                                # baked sets: a slot has the name of its set
OTHERS = {"Ground": "/Game/TheDrop/Environment/Hole/Materials/M_Hole_Ground", "Brick": "/Game/TheDrop/Props/Under23/Materials/MI_Under23_Brick"}
TILED = ("Rock", "Pick", "Sett", "Muck")                             # 4 x 4 m each: colour and height, normal and roughness and occlusion
HOLE = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_"
LIFT = {"Rock": 0.0, "RockUp": 460.0}                                # slots of M_Under24_Rock: how far the mesh's own zero lies above the yard's floor, so that the beds run on from one mesh to the next
# what stops a body, cm, Unreal's directions: the lowest and the highest corner of each box
BOXES = {"SM_Under24_PitTop": [((-160, -160, 0), (160, 160, 45))] + [((x * 137 - 15, y * 137 - 15, 40), (x * 137 + 15, y * 137 + 15, h)) for x, y, h in ((-1, 1, 98), (1, 1, 76), (1, -1, 108), (-1, -1, 69))],
         "SM_Under24_Tub": [((-70, -40, 28), (70, 40, 95)), ((-55, -34, 0), (55, 34, 28))], "SM_Under24_AirDoor": [((0, -5, 0), (90, 0, 160))],
         "SM_Under24_Stopping": [((-120, -34, -15), (-46, 0, 245)), ((46, -34, -15), (120, 0, 245)), ((-46, -34, 174), (46, 0, 245)), ((-46, -34, -15), (46, 0, 12))]}
ONLY = [s for s in os.environ.get("TD_ONLY", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def wanted(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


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


# As the file has them. UV1.x: 1 mudstone as it broke, 2 cut back with picks, 3 setts, 4 mud. UV1.y over 0.4: here water left a pale line (Tide: at which height). UV2:
# standing water, how worn it is, or below -0.5 how high over the floor (the half between, because Nanite rounds: a worn of 0 can come out a little below). Colour: open (1) or hollow (0), water, mud on it, soot (alpha). UV0: metres along the wall and down it
ROCK = """
float v1 = 1.0 - UV1.y, v2 = 1.0 - UV2.y;                           // Unreal turns V round when it imports
float kind = UV1.x, pale = saturate((v1 - 0.40) / 0.60), pool = UV2.x, worn = saturate(v2), foot = v2 < -0.25 ? -v2 - 0.5 : 100.0, cav = VC.r, wet = VC.g, mud = VC.b, soot = VA;
float up = H.N.z;
H.Shift = 0;
float2 far = float2(dot(P.xy, float2(0.8, 0.6)), P.z) / 2900.0, fdx = float2(dot(PX.xy, float2(0.8, 0.6)), PX.z) / 2900.0, fdy = float2(dot(PY.xy, float2(0.8, 0.6)), PY.z) / 2900.0;
float m1 = TMukC.SampleGrad(H.S, far, fdx, fdy).a, m2 = TPikC.SampleGrad(H.S, far * 2.77 + 0.31, fdx * 2.77, fdy * 2.77).a;
float macro = saturate(0.5 + (m1 - 0.5) * 0.8 + (m2 - 0.5) * 0.6);
float2 sx = float2(ddx(UV0.x) / 1.3, ddx(UV0.y) / 19.0), sy = float2(ddy(UV0.x) / 1.3, ddy(UV0.y) / 19.0);
float strk = TMukC.SampleGrad(H.S, float2(UV0.x / 1.3, UV0.y / 19.0), sx, sy).a;
float wk[4] = { saturate(1.0 - abs(kind - 1.0)), saturate(1.0 - abs(kind - 2.0)), saturate(1.0 - abs(kind - 3.0)), saturate(kind - 3.0) };
float4 C = 0, Q = 0, c, q; float3 G = 0, g; float sum = 1e-4, b;
[branch] if (wk[0] > 0.01) { H.Ground(TRokC, TRokN, 400.0, c, q, g); b = wk[0] * (0.2 + c.a); b *= b; C += c * b; Q += q * b; G += g * b; sum += b; }
[branch] if (wk[1] > 0.01) { H.Ground(TPikC, TPikN, 400.0, c, q, g); b = wk[1] * (0.2 + c.a); b *= b; C += c * b; Q += q * b; G += g * b; sum += b; }
[branch] if (wk[2] > 0.01) { H.Ground(TSetC, TSetN, 400.0, c, q, g); b = wk[2] * (0.2 + c.a); b *= b; C += c * b; Q += q * b; G += g * b; sum += b; }
[branch] if (wk[3] > 0.01) { H.Ground(TMukC, TMukN, 400.0, c, q, g); b = wk[3] * (0.2 + c.a); b *= b; C += c * b; Q += q * b; G += g * b; sum += b; }
C /= sum; Q /= sum; G /= sum;
// ironstone: rust and not brick. Its edges crumble, and where it is rich it is dark with a dry sheen
float crumb = TMukC.SampleGrad(H.S, far * 17.3 + 0.13, fdx * 17.3, fdy * 17.3).a;
float red = smoothstep(0.15, 0.36, (C.r - C.b) / (C.r + C.b + 1e-4)) * saturate(wk[0] + wk[1]), lum = dot(C.rgb, float3(0.30, 0.55, 0.15));
float keep = smoothstep(0.34, 0.56, crumb + 0.22 * (red - 0.6) + 0.25 * (C.a - 0.5)), rich = red * keep * smoothstep(0.62, 0.76, m2 + 0.5 * (crumb - 0.5));
C.rgb = lerp(C.rgb, lerp(lum * float3(0.84, 0.735, 0.63), lerp(float3(lum, lum, lum), C.rgb, 0.60) * 0.52, keep), red);
C.rgb = lerp(C.rgb, float3(0.024, 0.0165, 0.015), 0.85 * rich);
Q.z = lerp(Q.z, 0.40, 0.8 * rich);
float3 col = C.rgb * lerp(0.66, 1.22, macro);
float rough = Q.z, ao = Q.w, high = C.a;
// worn by feet and shoulders: the marks are gone, only the stone's own grain is left
G *= 1.0 - 0.86 * worn; ao = lerp(ao, 1.0, 0.8 * worn); high = lerp(high, 0.55, 0.6 * worn);
col = lerp(col, float3(0.080, 0.074, 0.066) * lerp(0.62, 1.25, macro) * lerp(0.85, 1.12, C.a), 0.78 * worn);
float close = saturate(1.0 - (Dist - 120.0) / 420.0);
[branch] if (close > 0.01)
{
    H.Ground(TGriC, TGriN, 80.0, c, q, g);
    G += g * close * 0.7;
    col *= lerp(1.0, 0.55 + 0.45 * c.g / 0.214, close * 0.7);
    rough = saturate(rough + (q.z - 0.5) * 0.25 * close);
}
// mud lies in what is low first, and on what looks up. Where the mesh says how high over the floor a place is (foot), the mud's edge on the wall is drawn here and not by the triangles
mud = max(mud, smoothstep(0.23, 0.07, foot + 0.17 * (strk - 0.5) + 0.12 * (0.5 - C.a) + 0.05 * (m2 - 0.5)));
float coat = smoothstep(-0.10, 0.16, mud * 1.25 - high * 0.85 - (1.0 - mud) * 0.12) * step(0.004, mud);
[branch] if (coat > 0.01 && wk[3] < 0.99)
{
    H.Shift = float2(0.21, 0.37);
    H.Ground(TMukC, TMukN, 400.0, c, q, g);
    H.Shift = 0;
    col = lerp(col, c.rgb * lerp(0.75, 1.15, macro), coat);
    rough = lerp(rough, q.z, coat); ao = lerp(ao, q.w, coat); G = lerp(G, g, coat * 0.8); high = lerp(high, 0.35 + 0.4 * c.a, coat);
}
// what the water left where it stood: lime and dried slurry, broken up by the stone under it
float e = P.z - Tide + 5.0 * (strk - 0.5) + 2.5 * (C.a - 0.5);      // a level line, if the instance says where the water stood (cm)
float at_ = Tide > 90000.0 ? 1.0 : max(exp(-e * e / 9.0), 0.55 * exp(-(e + 8.5) * (e + 8.5) / 4.0) + 0.30 * smoothstep(-34.0, -4.0, e) * step(e, 0.0));
float line_ = smoothstep(0.18, 0.75, pale * at_ * (0.75 + 0.7 * macro) + 0.40 * (high - 0.5) * pale);
col = lerp(col, float3(0.215, 0.190, 0.145) * lerp(0.75, 1.15, C.a), line_ * 0.80 * step(0.004, pale));
rough = lerp(rough, 0.92, line_ * step(0.004, pale));
float sm_ = saturate(soot * (0.6 + 0.8 * strk));
col = lerp(col, float3(0.0065, 0.006, 0.0055), sm_ * 0.92);
rough = lerp(rough, 0.93, sm_);
float wt = saturate(wet * (0.45 + 1.1 * strk));
col *= lerp(1.0, 0.56, wt);
rough = lerp(rough, 0.50 + 0.18 * high, wt * 0.8);
float hol = lerp(0.35, 1.0, smoothstep(0.05, 0.62, cav));
col *= lerp(1.0, hol, 0.8);
// what stands in the hollows of the floor: black and still, mud under it
float lake = smoothstep(0.0, 0.16, pool - high * 0.9) * step(0.004, pool) * saturate(up * 3.0 - 1.5);
col = lerp(col, col * 0.42 * float3(1.0, 0.95, 0.84), lake);
rough = lerp(rough, 0.17, lake);
G *= 1.0 - 0.96 * lake;
OutAO = saturate(ao * hol);
OutRough = saturate(rough);
OutSpec = 0.20 * (1.0 + 1.3 * rich) * saturate(ao * hol * 1.5 - 0.05) * lerp(1.0, 0.45, lake) * (1.0 - 0.9 * sm_);
G -= H.N * dot(H.N, G);
OutNormal = normalize(H.N + G * lerp(1.1, 0.8, wt));
return max(col * Tone, 0.002);
"""


def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("%s link failed: %s.%s to %s" % (TAG, a.get_name(), out, pin))


def tiled():
    todo = ["T_Under24_%s_%s" % (k, x) for k in TILED for x in ("BCH", "NRA") if os.path.exists(os.path.join(SRC, "T_Under24_%s_%s.png" % (k, x)))]
    todo = [n for n in todo if wanted("Tiles") or wanted("Tile" + n[10:14])]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n in todo])
    for n in todo:
        t = eal.load_asset(TEX + "/" + n)
        # always there in full: the streamer does not see how large a Custom node lays them, and left the rock a blur at arm's length (110 MB for the eight of them)
        props(t, srgb=n.endswith("BCH"), compression_settings=unreal.TextureCompressionSettings.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, never_stream=True)
        eal.save_loaded_asset(t, False)
    log("%d tiled textures" % len(todo))


def master():
    """The rock of Low Bank: four tiles laid from the sides and from above in the mesh's own space, with the hole's way of laying them (SIDES_HLSL of td_ue_hole.py)."""
    path = MATS + "/M_Under24_Rock"
    if not wanted("Master") and eal.does_asset_exist(path):
        return
    with open(os.path.join(ROOT, "unreal", "Python", "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Under24_Rock", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)
    ct, st = unreal.CustomMaterialOutputType, unreal.MaterialSamplerType
    tex = [(p + k, "%s/T_Under24_%s_%s" % (TEX, n, x)) for p, n in (("TRok", "Rock"), ("TPik", "Pick"), ("TSet", "Sett"), ("TMuk", "Muck")) for k, x in (("C", "BCH"), ("N", "NRA"))]
    tex += [("TGriC", HOLE + "Grit_BCH"), ("TGriN", HOLE + "Grit_NRA")]
    c = ex(m, "Custom", 0, 0, code=sides + ROCK, description="TD rock of Low Bank", output_type=ct.CMOT_FLOAT3)
    ins = []
    for n in ["P", "PX", "PY", "N", "Dist", "VC", "VA", "UV0", "UV1", "UV2", "Tone", "Tide"] + [k for k, _ in tex]:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    outs = []
    for n, t in (("OutRough", ct.CMOT_FLOAT1), ("OutAO", ct.CMOT_FLOAT1), ("OutSpec", ct.CMOT_FLOAT1), ("OutNormal", ct.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        outs.append(o)
    props(c, inputs=ins, additional_outputs=outs)
    ps, vs, vd = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    wp = ex(m, "WorldPosition", -1500, -600)
    lp = ex(m, "TransformPosition", -1300, -600, transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD, transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    lift = ex(m, "ScalarParameter", -1300, -480, parameter_name="Lift", default_value=0.0)
    mask = ex(m, "AppendVector", -1100, -480)
    zero = ex(m, "Constant2Vector", -1300, -400, r=0.0, g=0.0)
    link(zero, "", mask, "A")
    link(lift, "", mask, "B")
    at = ex(m, "Add", -900, -600)
    link(lp, "", at, "A")
    link(mask, "", at, "B")
    link(at, "", c, "P")
    for cls, pin, y in (("DDX", "PX", -520), ("DDY", "PY", -440)):      # how far a pixel is wide: asked of the place in the world and then turned, for asked of the turned place Nanite answers far too much
        d, t = ex(m, cls, -900, y), ex(m, "Transform", -650, y, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
        link(wp, "", d, "")
        link(d, "", t, "")
        link(t, "", c, pin)
    nl = ex(m, "Transform", -650, -360, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(ex(m, "VertexNormalWS", -900, -360), "", nl, "")
    link(nl, "", c, "N")
    dist = ex(m, "Distance", -650, -280)
    link(wp, "", dist, "A")
    link(ex(m, "CameraPositionWS", -900, -280), "", dist, "B")
    link(dist, "", c, "Dist")
    link(ex(m, "ScalarParameter", -650, 150, parameter_name="Tone", default_value=0.66), "", c, "Tone")
    link(ex(m, "ScalarParameter", -650, 180, parameter_name="Tide", default_value=100000.0), "", c, "Tide")
    vc = ex(m, "VertexColor", -650, -200)
    link(vc, "", c, "VC")
    link(vc, "A", c, "VA")
    for i in range(3):
        link(ex(m, "TextureCoordinate", -650, -100 + 80 * i, coordinate_index=i), "", c, "UV%d" % i)
    for i, (pin, name) in enumerate(tex):
        link(ex(m, "TextureObject", -650, 200 + 70 * i, texture=eal.load_asset(name), sampler_type=st.SAMPLERTYPE_COLOR if pin.endswith("C") else st.SAMPLERTYPE_LINEAR_COLOR), "", c, pin)
    out = ex(m, "Transform", 400, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    mp = unreal.MaterialProperty
    for a, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (c, "OutSpec", mp.MP_SPECULAR), (out, "", mp.MP_NORMAL)):
        if not mel.connect_material_property(a, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    for k, v in LIFT.items():
        path = MATS + "/MI_Under24_" + k
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under24_" + k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.set_material_instance_scalar_parameter_value(i, "Lift", v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    s = mel.get_statistics(m)
    log("M_Under24_Rock: %d pixel instructions, %d samplers" % (s.num_pixel_shader_instructions, s.num_samplers))


def baked():
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    sets = [k for k in SETS if os.path.exists(os.path.join(SRC, "T_Under24_%s_BC.png" % k)) and wanted("Set" + k)]
    todo = [("T_Under24_%s_%s" % (k, x), x) for k in sets for x in ("BC", "N", "ORM")]
    if todo:
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".png"), TEX, n) for n, _ in todo])
    for n, x in todo:
        t = eal.load_asset(TEX + "/" + n)
        props(t, srgb=x == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[x], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if x == "N" else g.TEXTUREGROUP_WORLD)
        if x == "N":
            props(t, flip_green_channel=True)                          # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    for k in sets:
        path = MATS + "/MI_Under24_" + k
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under24_" + k, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset("/Game/TheDrop/Props/Below22/Materials/M_Below22_Baked"))
        for x, q in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, q, eal.load_asset(TEX + "/T_Under24_%s_%s" % (k, x)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", 0.0)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    if sets:
        log("%d baked textures, sets %s" % (len(todo), sets))


def bring(names):
    """names: (asset, file)"""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n, f in names:
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(f, DEST, n, ui)])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def material(slot):
    for p in (OTHERS.get(slot), MATS + "/MI_Under24_" + slot, MATS + "/M_Under24_" + slot):
        if p and eal.does_asset_exist(p):
            return eal.load_asset(p)
    unreal.log_error("%s nothing for slot %s" % (TAG, slot))
    return eal.load_asset(OTHERS["Ground"])


def finish(n, solid=None, nanite=True, flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, stray=None):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return None
    slots = [str(k.get_editor_property("material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
    if n == "SM_Under24_Chapel" and "Ground" in slots:               # the plain shape's one slot stayed when the good mesh came in over it, and took the place of the front's
        mats = list(s.get_editor_property("static_materials"))
        i = slots.index("Ground")
        mats[i] = unreal.StaticMaterial(material_interface=material("Front"), material_slot_name="Front")
        s.set_editor_property("static_materials", mats)
        slots[i] = "Front"
    for i, k in enumerate(slots):
        s.set_material(i, material(k))
    if solid is not None:
        props(s, complex_collision_mesh=solid)
    if n in BOXES:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(s)
        body, elems = s.get_editor_property("body_setup"), []
        for a, b in BOXES[n]:
            k = unreal.KBoxElem()
            props(k, center=unreal.Vector(*[(u + v) * 0.5 for u, v in zip(a, b)]), rotation=unreal.Rotator(0.0, 0.0, 0.0), x=float(b[0] - a[0]), y=float(b[1] - a[1]), z=float(b[2] - a[2]))
            elems.append(k)
        agg = body.get_editor_property("agg_geom")
        agg.set_editor_property("box_elems", elems)
        body.set_editor_property("agg_geom", agg)
        flag = unreal.CollisionTraceFlag.CTF_USE_DEFAULT
    props(s.get_editor_property("body_setup"), collision_trace_flag=flag)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %s, %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite,
        solid.get_name() if solid else "itself" if flag == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE else "simple shapes"))
    return s


def probe():
    """Sets the three walked pieces up far from everything, lets lines fall on them and takes them away again: what a foot would meet, cm."""
    sub, far = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.Vector(900000.0, 900000.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for k, at in (("Ginnel", ((0, -300, 100, 0), (0, -1035, 0, -221), (30, -1300, -250, -396))), ("Yard", ((0, -300, 200, 0), (-600, -1500, 200, 0), (-295, -1140, 200, None))),
                  ("Chapel", ((0, -400, 200, 0), (150, -950, 200, 18), (0, -30, 100, 0))), ("PitTop", ((0, 0, 200, 45),)), ("Tub", ((0, 0, 300, 95),)), ("Stopping", ((0, -20, 150, 12), (80, -20, 400, 245))), ("AirDoor", ((45, -2.5, 300, 160),))):
        m = eal.load_asset(DEST + "/SM_Under24_" + k)
        if m is None or not wanted(k):
            continue
        a = sub.spawn_actor_from_object(m, far)
        said = []
        for x, y, z, want in at:
            p = far + unreal.Vector(x, y, z)
            hit = unreal.SystemLibrary.line_trace_single(w, p, p - unreal.Vector(0.0, 0.0, 700.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else None
            v = next((q for q in (t or ()) if isinstance(q, unreal.Vector)), None)
            z_ = None if t is None else (t[4] if isinstance(t[4], unreal.Vector) else v).z
            said.append("%d %d: %s (should be %s)" % (x, y, "nothing" if z_ is None else "%.0f" % z_, want))
        sub.destroy_actor(a)
        log("%s: %s" % (k, "; ".join(said)))


def main():
    tiled()
    if ONLY == [] or wanted("Master") or wanted("Tiles"):
        master()
    baked()
    names = []
    for k in WALKED:
        if wanted("Walk"):
            names.append(("SM_Under24_%s_Walk" % k, os.path.join(SRC, "SM_Under24_%s_Walk.fbx" % k)))
    for k in MESHES:
        f = os.path.join(SRC, "SM_Under24_%s.fbx" % k)
        if wanted(k) and (os.path.exists(f) or k in WALKED):
            names.append(("SM_Under24_" + k, f if os.path.exists(f) else f.replace(".fbx", "_Walk.fbx")))
    bring(names)
    for n, f in names:
        plain = f.endswith("_Walk.fbx")
        k = n[11:]
        solid = eal.load_asset("%s/%s_Walk" % (DEST, n)) if k in WALKED and not plain else None
        finish(n, solid, not plain)
    probe()


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
