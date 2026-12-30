"""THE DROP - the crypt of St. Brendan's and the things in it (mission 3.1), see unreal/Setup/SPEC_M31_TheBackDoor.md.

  q.ue("unreal/Python/td_ue_crypt31.py", tag="[TD crypt31]", who="garage", timeout=1200)          imports what is newer than its asset
  TD_CRYPT31=SM_Crypt31_Shell,Wash does only the meshes and the texture sets named; TD_CRYPT31=all does everything again; TD_CRYPT31=master writes the materials again.

Models and textures come out of blender/crypt31 (Linux side) into export/crypt31: whatever lies there is brought in. Materials: M_Crypt31_Layers lays an upper surface over a lower one by the colours of the
mesh's points (red: how far the upper one has gone, green: damp, blue: soot, alpha: how open); M_Crypt31_Paper is the strip of tissue, custom primitive data 0 bends it (degrees), 1 lets it flutter;
M_Crypt31_Glow shines with custom primitive data 0 (cd/m2), M_Crypt31_Flame by itself; all the rest wears M_Under25G_Gear. A mesh with a _Walk shape collides with that.
Another script can say `import td_ue_crypt31 as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD crypt31]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "crypt31")
DEST = "/Game/TheDrop/Props/Crypt31"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_CRYPT31", "").split(",") if s]

MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"                # three textures and nothing else
# slot: what lies above, what below; what colour is left on the lower one where the upper one has gone, and how much of it; how the lower one is dyed
LAYERS = {"Wall": ("Wash", "Stone", (0.70, 0.61, 0.49, 0.55), (1.0, 1.0, 1.0)), "Pier": ("Wash", "Flag", (0.70, 0.61, 0.49, 0.55), (1.05, 1.0, 0.92)), "Floor": ("Dirt", "Flag", (1.0, 1.0, 1.0, 0.0), (1.0, 1.0, 1.0)),
          "Cement": ("Dirt", "Wash", (1.0, 1.0, 1.0, 0.0), (0.60, 0.61, 0.62))}
TILES = ("Stone", "Wash", "Flag", "Dirt")
ROUGH = ("Shell", "Vault", "Floor", "Pillars", "Pillar_Cracked", "Ring")        # big: their points are kept to half a millimetre
FLAT = ("Paper", "TapeBlade")                                                               # no Nanite: light goes through it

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
def sets():
    return sorted(f[len("T_Crypt31_"):-len("_BC.png")] for f in os.listdir(SRC) if f.startswith("T_Crypt31_") and f.endswith("_BC.png"))


def textures():
    todo = []
    for s, k in [(s, k) for s in sets() for k in ("BC", "N", "ORM")]:
        n = "T_Crypt31_%s_%s" % (s, k)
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


def kept(name, made):
    """The material, if it is there and was made by this version of its recipe."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    return None


LAY = """// Vc: what time has done to the place: red how far the upper layer has gone, green damp, blue soot, Va how open. Tm.b, Tx.b, Ty.b: how early the upper layer comes off here, a texel to the right and one below
float far = 0.30 * (Big.b - 0.5) + Vc.r - 0.05, d = far - Tm.b;
float gone = smoothstep(0.0, 0.03, d), gx = smoothstep(0.0, 0.03, far - Tx.b), gy = smoothstep(0.0, 0.03, far - Ty.b);
float lip = smoothstep(-0.035, -0.006, d) * (1.0 - gone) * Keep;                                     // the broken edge of the lime is thin and bright
float3 c = lerp(Tc * (1.0 + 0.45 * lip), lerp(Uc * Tint, Tc * Stain, Keep), gone);                   // and on the stone a breath of it is left
c *= 1.0 - 0.50 * gone * smoothstep(0.065, 0.0, d);                                                  // the edge throws a shadow
float wet = saturate(Vc.g * 1.1 + (Big.b - 0.5) * 0.8 * saturate(4.0 * Vc.g));
c *= lerp(1.0, float3(0.47, 0.41, 0.31), wet) * (1.0 - 0.20 * exp(-pow((wet - 0.36) / 0.08, 2.0)) * float3(0.5, 0.8, 1.2));      // damp from below, with a brown line where it ends
float s = saturate(Vc.b * 1.15 + (Big.b - 0.5) * 1.2 * saturate(4.0 * Vc.b) * saturate(4.0 - 4.0 * Vc.b));
c = lerp(c, float3(0.0125, 0.0115, 0.0100), 0.985 * s) * lerp(0.30, 1.0, Va);
float trodden = (1.0 - saturate(2.0 * Keep)) * smoothstep(0.92, 1.0, Vc.r) * gone;                   // feet have polished the path
Rough = lerp(lerp(lerp(Tm.g, Um.g, gone) - 0.26 * trodden, 0.44, 0.8 * wet), 0.92, s);
Open = lerp(Tm.r, Um.r, gone) * Va;
float2 n = lerp(Tn.xy + 0.5 * Un.xy, Un.xy, gone) * (1.0 - 0.4 * trodden) + clamp(float2(gx - gone, gy - gone) * 1.3, -0.9, 0.9) * (1.0 - 0.7 * s);
Bump = normalize(float3(n, 1.0));
return c;"""


def layers():
    made = "4"
    m = kept("M_Crypt31_Layers", made)
    if m:
        return m
    m = fresh("M_Crypt31_Layers")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    uv = ex(m, "TextureCoordinate", -1700, 0)
    kind = {"BC": S.SAMPLERTYPE_COLOR, "N": S.SAMPLERTYPE_NORMAL, "ORM": S.SAMPLERTYPE_MASKS}

    def sample(layer, k, y, at=None):
        e = ex(m, "TextureSampleParameter2D", -1200, y, parameter_name=layer + k, texture=eal.load_asset("%s/T_Crypt31_%s_%s" % (TEX, "Wash" if layer == "Top" else "Stone", k)), sampler_type=kind[k])
        props(e, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        link(at or uv, "", e, "UVs")
        return e

    def moved(x, y, k=1.0, at=0):
        return custom(m, -1450, at, "return Uv * %g + float2(%g, %g);" % (k, x, y), C.CMOT_FLOAT2, Uv=(uv, ""))
    t = {k: sample("Top", k, 200 * i) for i, k in enumerate(("BC", "N", "ORM"))}
    u = {k: sample("Under", k, 700 + 200 * i) for i, k in enumerate(("BC", "N", "ORM"))}
    tx, ty, big = sample("Top", "ORM", 1300, moved(1.5 / 2048, 0, 1.0, 1300)), sample("Top", "ORM", 1500, moved(0, 1.5 / 2048, 1.0, 1500)), sample("Top", "ORM", 1700, moved(0.31, 0.17, 0.173, 1700))
    vc = ex(m, "VertexColor", -1200, 1900)
    stain = ex(m, "VectorParameter", -1200, 2050, parameter_name="Stain", default_value=unreal.LinearColor(0.70, 0.61, 0.49, 0.55))
    tint = ex(m, "VectorParameter", -1200, 2250, parameter_name="Tint", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    c = custom(m, -600, 300, LAY, f3, Vc=(vc, ""), Va=(vc, "A"), Tc=(t["BC"], "RGB"), Tn=(t["N"], "RGB"), Tm=(t["ORM"], "RGB"), Uc=(u["BC"], "RGB"), Un=(u["N"], "RGB"), Um=(u["ORM"], "RGB"),
               Tx=(tx, "RGB"), Ty=(ty, "RGB"), Big=(big, "RGB"), Stain=(stain, "RGB"), Keep=(stain, "A"), Tint=(tint, "RGB"))
    outs = []
    for n, k in (("Rough", f1), ("Open", f1), ("Bump", f3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=k)
        outs.append(o)
    props(c, additional_outputs=outs)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Rough", P.MP_ROUGHNESS), (c, "Open", P.MP_AMBIENT_OCCLUSION), (c, "Bump", P.MP_NORMAL), (custom(m, -300, 500, "return 0.36 * saturate(O * 1.4);", f1, O=(c, "Open")), "", P.MP_SPECULAR)])


BEND = """// a strip of tissue, 14 cm, that stands on its foot; L: place in it, cm. Bend: how far its tip has turned over towards +x, degrees; most of the bend lies near its foot. Flutter: 0 to 1
float t = saturate(L.z / 14.0), all = 1.0 - exp(-4.5), x = 0, z = 0, a = 0;
float shake = Flutter * (0.40 * sin(Now * 10.7 + 6.0 * t) + 0.28 * sin(Now * 17.9 + 11.0 * t + 1.3) + 0.16 * sin(Now * 31.0 + 17.0 * t));
for (int i = 0; i < 14; i++)
{
  float s = t * (i + 0.5) / 14.0;
  a = radians(Bend) * (1.0 - exp(-4.5 * s)) / all + shake * s * 1.7;
  x += sin(a) * t;
  z += cos(a) * t;
}
return float3(x + L.x * cos(a), L.y, z - L.x * sin(a)) - L;"""


HELD = """// thin paper: what falls on it comes back grey, some of it comes out on the other side. Within reach of the lamp on the head it would burn out white: what an eye does about that is done here
float near = lerp(0.30, 1.0, smoothstep(30.0, 170.0, Deep));
Through = Col * near * float3(0.95, 0.76, 0.54);
return Col * near;"""


def paper():
    made = "3"
    m = kept("M_Crypt31_Paper", made)
    if m:
        return m
    m = fresh("M_Crypt31_Paper")
    f3 = C.CMOT_FLOAT3
    props(m, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_Crypt31_Paper_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    n = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="Normal", texture=eal.load_asset(TEX + "/T_Crypt31_Paper_N"), sampler_type=S.SAMPLERTYPE_NORMAL)
    bend = ex(m, "ScalarParameter", -900, 600, parameter_name="Bend", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    flut = ex(m, "ScalarParameter", -900, 700, parameter_name="Flutter", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=1)
    off = custom(m, -500, 600, BEND, f3, L=(ex(m, "LocalPosition", -900, 800), ""), Bend=(bend, ""), Flutter=(flut, ""), Now=(ex(m, "Time", -900, 900), ""))
    src, way = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    world = ex(m, "Transform", -250, 600, transform_source_type=src.TRANSFORMSOURCE_LOCAL, transform_type=way.TRANSFORM_WORLD)
    link(off, "", world, "")
    eal.set_metadata_tag(m, "TDMadeOf", made)
    c = custom(m, -400, 150, HELD, f3, Col=(bc, "RGB"), Deep=(ex(m, "PixelDepth", -900, 450), ""))
    o = unreal.CustomOutput()
    props(o, output_name="Through", output_type=f3)
    props(c, additional_outputs=[o])
    return finish(m, [(c, "", P.MP_BASE_COLOR), (c, "Through", P.MP_SUBSURFACE_COLOR), (n, "RGB", P.MP_NORMAL),
                      (ex(m, "Constant", -400, 300, r=0.85), "", P.MP_ROUGHNESS), (ex(m, "Constant", -400, 380, r=0.2), "", P.MP_SPECULAR), (world, "", P.MP_WORLD_POSITION_OFFSET)])


def glow():
    """The glass of the battery lamp: it shines with custom primitive data 0, cd/m2."""
    made = "1"
    m = kept("M_Crypt31_Glow", made)
    if m:
        return m
    m = fresh("M_Crypt31_Glow")
    light = ex(m, "ScalarParameter", -900, 0, parameter_name="Luminance", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(ex(m, "Constant3Vector", -400, -200, constant=unreal.LinearColor(0.42, 0.40, 0.35, 0.0)), "", P.MP_BASE_COLOR), (ex(m, "Constant", -300, 100, r=0.35), "", P.MP_ROUGHNESS),
                      (custom(m, -300, 0, "return max(E, 0.0) * float3(1.0, 0.84, 0.62);", C.CMOT_FLOAT3, E=(light, "")), "", P.MP_EMISSIVE_COLOR)])


def blade():
    """The steel blade of the tape measure (blender/crypt31/td_crypt31_tape.py): only as much of it is to be seen as is out of its case, custom primitive data 0, in metres."""
    made = "2"
    m = kept("M_Crypt31_Blade", made)
    if m or not eal.does_asset_exist(TEX + "/T_Crypt31_Tape_BC"):
        return m
    m = fresh("M_Crypt31_Blade")
    props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True)
    out = ex(m, "ScalarParameter", -900, 400, parameter_name="Out", default_value=3.2, use_custom_primitive_data=True, primitive_data_index=0)
    far, side = ex(m, "TextureCoordinate", -900, 300, coordinate_index=1), ex(m, "TwoSidedSign", -900, 200)
    bc = ex(m, "TextureSample", -900, -200, texture=eal.load_asset(TEX + "/T_Crypt31_Tape_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSample", -900, 0, texture=eal.load_asset(TEX + "/T_Crypt31_Tape_ORM"), sampler_type=S.SAMPLERTYPE_MASKS)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(custom(m, -400, -200, "return Side > 0.0 ? C : float3(0.46, 0.29, 0.03);", C.CMOT_FLOAT3, Side=(side, ""), C=(bc, "RGB")), "", P.MP_BASE_COLOR), (orm, "G", P.MP_ROUGHNESS), (orm, "B", P.MP_METALLIC),
                      (custom(m, -400, 300, "return Far.x < Out ? 1.0 : 0.0;", C.CMOT_FLOAT1, Far=(far, ""), Out=(out, "")), "", P.MP_OPACITY_MASK)])


def flame():
    """The flames of the candles: they shine by themselves, bluish at the wick and yellow above, and flicker a little."""
    made = "1"
    m = kept("M_Crypt31_Flame", made)
    if m:
        return m
    m = fresh("M_Crypt31_Flame")
    props(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_nanite=True)
    here = ex(m, "WorldPosition", -900, 0)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(custom(m, -400, 0, "float2 c = floor(W.xy / 5.0); float p = dot(c, float2(3.1, 7.7)); return float3(1.0, 0.62, 0.26) * 2600.0 * (1.0 + 0.10 * sin(Now * 9.0 + p) + 0.07 * sin(Now * 23.0 + 2.0 * p));", C.CMOT_FLOAT3,
                              W=(here, ""), Now=(ex(m, "Time", -900, 200), "")), "", P.MP_EMISSIVE_COLOR)])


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


def materials():
    n, base, have = 0, eal.load_asset(MASTER), sets()
    for slot, (top, under, stain, tint) in LAYERS.items():
        if all(eal.does_asset_exist("%s/T_Crypt31_%s_BC" % (TEX, k)) for k in (top, under)):
            new = instance("MI_Crypt31_" + slot, layers(), **{a + k: "%s/T_Crypt31_%s_%s" % (TEX, t, k) for a, t in (("Top", top), ("Under", under)) for k in ("BC", "N", "ORM")})
            i, dyes = eal.load_asset(MATS + "/MI_Crypt31_" + slot), repr((stain, tint))
            if new or str(eal.get_metadata_tag(i, "TDMadeOf")) != dyes:
                mel.set_material_instance_vector_parameter_value(i, "Stain", unreal.LinearColor(*stain))
                mel.set_material_instance_vector_parameter_value(i, "Tint", unreal.LinearColor(*tint, 1.0))
                mel.update_material_instance(i)
                eal.set_metadata_tag(i, "TDMadeOf", dyes)
                eal.save_loaded_asset(i, False)
                new = 1
            n += new
    for s in have:
        tex = TEX + "/T_Crypt31_" + s
        if s not in TILES and s != "Paper" and eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_Crypt31_" + s, base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
    if "Paper" in have:
        paper()
    glow()
    flame()
    blade()
    log("%d material instances" % n)


OWN = {"Paper": MATS + "/M_Crypt31_Paper", "Glass": MATS + "/M_Crypt31_Glow", "Flame": MATS + "/M_Crypt31_Flame", "Blade": MATS + "/M_Crypt31_Blade"}    # slots with a material that is no instance


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    names = sorted((f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Crypt31_") and f.endswith(".fbx")), key=lambda n: (not n.endswith("_Walk"), n))                 # the shapes one walks on come first
    todo = [n for n in names if wanted(n, n.replace("_Walk", "")) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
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
    flags = unreal.CollisionTraceFlag
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            path = OWN.get(k, MATS + "/MI_Crypt31_" + k)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        shape, solid = n.endswith("_Walk"), None
        if not shape and eal.does_asset_exist("%s/%s_Walk" % (DEST, n)):
            solid = eal.load_asset("%s/%s_Walk" % (DEST, n))
            props(s, complex_collision_mesh=solid)
        props(s.get_editor_property("body_setup"), collision_trace_flag=flags.CTF_USE_COMPLEX_AS_SIMPLE if shape or solid else flags.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        big = any(n == "SM_Crypt31_" + k for k in ROUGH)
        props(ns, enabled=not shape and not any(k in n for k in FLAT), position_precision=6 if big else 10, normal_precision=10 if big else 14)
        if big:                                                                 # what the light bounces off must not be too coarse
            props(ns, fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=0.08)
        s.set_editor_property("nanite_settings", ns)
        if n == "SM_Crypt31_Paper":
            props(s, positive_bounds_extension=unreal.Vector(16.0, 6.0, 4.0), negative_bounds_extension=unreal.Vector(16.0, 6.0, 16.0))           # wherever it bends to
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm%s" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, ", walks on its own shape" if solid else ""))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_CRYPT31_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
