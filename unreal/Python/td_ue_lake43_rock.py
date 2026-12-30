"""THE DROP - mission 4.3 "DW-3": brings the pipe, the lime on it, the roof over the lake and the shaft into the project: export/lake43 (blender/lake43) -> /Game/TheDrop/Props/Lake43.

  q.ue("unreal/Python/td_ue_lake43_rock.py", tag="[TD lake43]", who="garage", timeout=1200)          imports what is newer than its asset
  TD_LAKE43=Pipe,Rim_A does only the meshes and texture sets named, TD_LAKE43=Master only the materials, TD_LAKE43=all everything again.

Only what is named in MINE: the maps T_Lake43_Stars and T_Lake43_White and what the lake is looked at through belong to td_ue_lake_look.py.

M_Lake43_Lime: calcite, laid on in the mesh's own space, so that a plate that falls keeps its picture; the points say how deep they lie (red), how brown the rust has made them (green), where the crystals are (blue).
M_Lake43_Roof: the rock of M_Sump42_Rock without a passage to follow, and on it the lights of td_ue_lake_look.py (Stars, Lit, Frame, Glow as there). M_Lake43_Shaft is the same rock without lights.
"""
import os
import re
import traceback

import unreal

TAG = "[TD lake43]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "lake43"), "/Game/TheDrop/Props/Lake43"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
HOLE, RIVER = "/Game/TheDrop/Environment/Hole/Textures/T_Hole_", "/Game/TheDrop/Props/River27/Textures/T_River27_"
MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"          # three textures and nothing else
SETS = ("Pipe", "PipeFar", "Thin", "Clamp")
MINE = re.compile(r"(Pipe|Thin|Rim_[A-D]|Plate_[A-E]|Roof|Shaft|Skirt)$")
OWN = {"Lime": MATS + "/M_Lake43_Lime", "Roof": MATS + "/M_Lake43_Roof", "Shaft": MATS + "/M_Lake43_Shaft"}      # slots with a material that is no instance
ONLY = [s for s in os.environ.get("TD_LAKE43", "").split(",") if s]
CVAR = "Interchange.FeatureFlags.Import.FBX"
LIME_MEAN, GRIT_MEAN = 0.3377, 0.2057
eal, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def wanted(k, path, src):
    if "all" in ONLY or k in ONLY:
        return True
    return not ONLY and (not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path)))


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


def read(script, name):
    """A string of HLSL out of another script, so that both always say the same."""
    with open(os.path.join(ROOT, "unreal", "Python", script), encoding="utf-8") as f:
        m = re.search(r'^%s = (?:LIGHTS \+ )?r?"""(.*?)"""' % name, f.read(), re.S | re.M)
    if m is None:
        raise RuntimeError("no %s in %s" % (name, script))
    return m.group(1)


def textures():
    c, g, n_ = unreal.TextureCompressionSettings, unreal.TextureGroup, 0
    for s in SETS:
        for k in ("BC", "N", "ORM"):
            n = "T_Lake43_%s_%s" % (s, k)
            f = os.path.join(SRC, n + ".png")
            if not os.path.exists(f) or not wanted(s, TEX + "/" + n, f):
                continue
            tools.import_asset_tasks([task(f, TEX, n)])
            t = eal.load_asset(TEX + "/" + n)
            if t is None:
                warn("FAILED: texture " + n)
                continue
            props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
            if k == "N":
                props(t, flip_green_channel=True)                      # painted with green up, Unreal wants it down
            eal.save_loaded_asset(t, False)
            n_ += 1
        base = TEX + "/T_Lake43_" + s
        path = MATS + "/MI_Lake43_" + s
        if eal.does_asset_exist(base + "_BC") and (not eal.does_asset_exist(path) or "all" in ONLY or "Master" in ONLY):
            i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Lake43_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(i, eal.load_asset(MASTER))
            for p, k in (("BC", "BC"), ("ORM", "ORM"), ("Normal", "N")):
                mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(base + "_" + k))
            mel.update_material_instance(i)
            eal.save_loaded_asset(i, False)
    log("%d textures" % n_)


# ------------------------------------------------------------------ materials
LIME = """
float4 c, q; float3 g, g2;
H.Shift = 0;
H.Ground(TGriC, TGriN, 34.0, c, q, g);
float a = c.g / GritMean;
H.Shift = float2(0.31, 0.77);
H.Ground(TGriC, TGriN, 9.0, c, q, g2);
float b = c.g / GritMean;
H.Shift = float2(0.17, 0.42);
float3 gl;
H.Ground(TLimC, TLimN, 60.0, c, q, gl);
float l = dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean;
float close = saturate(1.0 - (Dist - 60.0) / 300.0), deep = VC.r, rust = VC.g, crystal = VC.b;
// cream, whiter where it breaks, brown where it sits on the steel
float3 col = lerp(float3(0.470, 0.415, 0.315), float3(0.600, 0.565, 0.480), smoothstep(0.35, 0.85, deep + 0.25 * (a - 1.0)));
col = lerp(col, float3(0.640, 0.625, 0.570), 0.7 * crystal);
col = lerp(col, float3(0.225, 0.118, 0.050), saturate(rust * (0.55 + 0.6 * a)));
col = lerp(col, float3(0.300, 0.262, 0.200), 0.35 * smoothstep(0.9, 1.35, l) * (1.0 - crystal));
col *= lerp(1.0, 0.70 + 0.30 * b, close) * lerp(0.75, 1.08, saturate(0.5 * a)) * lerp(0.35, 1.0, smoothstep(0.0, 0.55, deep)) * Tone;
float3 G = g * 0.8 + g2 * (0.9 + 0.8 * crystal) * close + gl * 0.35;
G -= H.N * dot(H.N, G);
// here and there a face of a crystal looks at the lamp
float spark = crystal * close * smoothstep(1.55, 1.95, b);
OutRough = clamp(0.88 - 0.55 * spark, 0.25, 1.0);
OutSpec = lerp(0.35, 0.8, spark);
OutAO = saturate(0.25 + 0.95 * deep);
OutNormal = normalize(H.N + G);
return max(col, 0.002);
"""
LEVEL = """
// the mesh's own directions: x, y, up
float3 Es = float3(1.0, 0.0, 0.0), Eu = float3(0.0, 1.0, 0.0), Ev = float3(0.0, 0.0, 1.0), NLn = normalize(NL), N = NLn, P = PL, PX = QX, PY = QY;
float2 UV1 = float2(P.z * 0.01, 0.0);
"""


# twenty metres away the grey and the black of the sump would be patches like a painted tent: here they come and go softly
SEEN_FROM_AFAR = (("0.80 * smoothstep(0.50, 0.74, m2)", "0.55 * smoothstep(0.30, 0.95, m2)"), ("smoothstep(0.45, 0.80, m1)", "smoothstep(0.25, 1.0, m1)"), ("mn = smoothstep(0.38, 0.86, black", "mn = 0.75 * smoothstep(0.25, 1.15, black"),
                  # there is no passage to follow: the lines of the beds run on whatever way a wall looks, the roof has its own noise, and there is no chert
                  ("float2 far = float2(P.x, 0.75 * (P.y + P.z)), fx = float2(PX.x, 0.75 * (PX.y + PX.z)), fy = float2(PY.x, 0.75 * (PY.y + PY.z));",
                   "float2 far = P.xy + float2(0.35, 0.45) * P.z, fx = PX.xy + float2(0.35, 0.45) * PX.z, fy = PY.xy + float2(0.35, 0.45) * PY.z, On = float2(0.8, 0.6);"),
                  ("float2(P.x / 2400.0, P.z / 210.0), float2(PX.x / 2400.0, PX.z / 210.0), float2(PY.x / 2400.0, PY.z / 210.0)",
                   "float2(dot(P.xy, On) / 2400.0, P.z / 210.0), float2(dot(PX.xy, On) / 2400.0, PX.z / 210.0), float2(dot(PY.xy, On) / 2400.0, PY.z / 210.0)"),
                  ("float2(P.x / 1200.0 + 0.4, P.z / 48.0), float2(PX.x / 1200.0, PX.z / 48.0), float2(PY.x / 1200.0, PY.z / 48.0)",
                   "float2(dot(P.xy, On) / 1200.0 + 0.4, P.z / 48.0), float2(dot(PX.xy, On) / 1200.0, PX.z / 48.0), float2(dot(PY.xy, On) / 1200.0, PY.z / 48.0)"),
                  ("Chert[3] = { float2(44.5, 2.6), float2(102.0, 3.0), float2(-74.0, 2.4) }", "Chert[3] = { float2(-1.0e6, 2.6), float2(-1.0e6, 3.0), float2(-1.0e6, 2.4) }"))


def link(a, out, b, pin):
    if not mel.connect_material_expressions(a, out, b, pin):
        warn("link failed: %s.%s to %s" % (a.get_name(), out, pin))


class Sheet:
    """A material that is laid on in the mesh's own space, with everything that its nodes of HLSL may ask for."""

    def __init__(self, name, scalars, pictures, **settings):
        path = MATS + "/" + name
        self.m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
        mel.delete_all_material_expressions(self.m)
        props(self.m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True, **settings)
        vs, vd = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
        i = self.ins = {}
        wp = self.ex("WorldPosition", -1480, -500)
        lp = self.ex("TransformPosition", -1280, -500, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(wp, "", lp, "")
        i["PW"], i["PL"] = (wp, ""), (lp, "")
        for cls, pin, y in (("DDX", "QX", -420), ("DDY", "QY", -340)):
            d, t = self.ex(cls, -1080, y), self.ex("Transform", -880, y, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
            link(wp, "", d, "")
            link(d, "", t, "")
            i[pin] = (t, "")
        nw = self.ex("VertexNormalWS", -1480, -260)
        nl = self.ex("Transform", -1280, -260, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
        link(nw, "", nl, "")
        i["NW"], i["NL"] = (nw, ""), (nl, "")
        dist = self.ex("Distance", -1280, -180)
        link(wp, "", dist, "A")
        link(self.ex("CameraPositionWS", -1480, -180), "", dist, "B")
        i["Dist"] = (dist, "")
        vc = self.ex("VertexColor", -1280, -100)
        i["VC"], i["VA"] = (vc, ""), (vc, "A")
        for k, (n, v) in enumerate(scalars.items()):
            i[n] = (self.ex("ScalarParameter", -1280, 20 + 50 * k, parameter_name=n, default_value=v), "")
        st = unreal.MaterialSamplerType
        for k, (n, at) in enumerate(pictures.items()):
            i[n] = (self.ex("TextureObject", -1280, 420 + 70 * k, texture=eal.load_asset(at), sampler_type=st.SAMPLERTYPE_COLOR if at.endswith("BCH") else st.SAMPLERTYPE_LINEAR_COLOR), "")

    def ex(self, cls, x, y, **kw):
        e = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e

    def node(self, code, what, asks, outs=(), x=0, y=0):
        ct = unreal.CustomMaterialOutputType
        c = self.ex("Custom", x, y, code=code, description=what, output_type=ct.CMOT_FLOAT3)
        a, b = [], []
        for n in asks:
            k = unreal.CustomInput()
            k.set_editor_property("input_name", n)
            a.append(k)
        for n, w in outs:
            o = unreal.CustomOutput()
            props(o, output_name=n, output_type=getattr(ct, "CMOT_FLOAT%d" % w))
            b.append(o)
        props(c, inputs=a, additional_outputs=b)
        for n in asks:
            link(*asks[n], c, n)
        return c

    def surface(self, c):
        """The usual five pins off a node with OutRough, OutAO, OutSpec and OutNormal (in the mesh's space)."""
        mp = unreal.MaterialProperty
        out = self.ex("Transform", 300, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(c, "OutNormal", out, "")
        for e, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutSpec", mp.MP_SPECULAR), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (out, "", mp.MP_NORMAL)):
            if not mel.connect_material_property(e, o, k):
                warn("%s: cannot wire %s" % (self.m.get_name(), k))

    def done(self):
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m, False)
        s = mel.get_statistics(self.m)
        log("%s: %d pixel instructions, %d samplers" % (self.m.get_name(), s.num_pixel_shader_instructions, s.num_samplers))


OUTS = (("OutRough", 1), ("OutAO", 1), ("OutSpec", 1), ("OutNormal", 3))
HERE = "float3 P = PL, PX = QX, PY = QY, N = normalize(NL);\n"


def lime():
    s = Sheet("M_Lake43_Lime", {"Tone": 0.36, "LimeMean": LIME_MEAN, "GritMean": GRIT_MEAN}, {"TGriC": HOLE + "Grit_BCH", "TGriN": HOLE + "Grit_NRA", "TLimC": HOLE + "Limestone_BCH", "TLimN": HOLE + "Limestone_NRA"})
    ask = {k: v for k, v in s.ins.items() if k not in ("PW", "NW", "VA")}
    s.surface(s.node(HERE + read("td_ue_hole.py", "SIDES_HLSL") + LIME, "TD lime that has grown on steel", ask, OUTS))
    s.done()


HANG = """// the lights come from a map that is seen from above: on an upright face each of them would run down as a streak. They hang from what looks down, and well clear of the water
return E * smoothstep(0.55, 0.80, -normalize(N).z) * smoothstep(250.0, 450.0, P.z - Frame.z);"""


def rock(name, lights):
    """The rock of the sump, as it hangs over the lake."""
    pictures = {"TShl": RIVER + "Shell", "TMud": RIVER + "Mud"}
    for a, b in (("Lim", "Limestone"), ("Gri", "Grit"), ("Gra", "Gravel")):
        pictures["T%sC" % a], pictures["T%sN" % a] = HOLE + b + "_BCH", HOLE + b + "_NRA"
    s = Sheet(name, {"Silt": 0.05, "Film": 0.0, "Water": -100000.0, "Tone": 0.60, "Crest": 0.70, "LimeMean": LIME_MEAN, "GritMean": GRIT_MEAN}, pictures)
    ask = {k: v for k, v in s.ins.items() if k != "PW"}
    code = read("td_ue_sump42_rock.py", "ROCK")
    for a, b in SEEN_FROM_AFAR:
        if code.count(a) != 1:
            raise RuntimeError("the rock of the sump has changed: " + a)
        code = code.replace(a, b)
    code = LEVEL + read("td_ue_hole.py", "SIDES_HLSL") + code
    s.surface(s.node(code, "TD limestone over the lake", ask, OUTS))
    if lights:
        st = unreal.MaterialSamplerType
        frame = s.ex("VectorParameter", -900, 1200, parameter_name="Frame", default_value=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        xyz = s.ex("ComponentMask", -700, 1200, r=True, g=True, b=True, a=False)
        link(frame, "", xyz, "")
        ask = {"P": s.ins["PW"], "Frame": (xyz, ""), "Time": (s.ex("Time", -900, 1300), ""), "Glow": (s.ex("ScalarParameter", -900, 1360, parameter_name="Glow", default_value=1.0), ""),
               "Stars": (s.ex("TextureObjectParameter", -900, 1420, parameter_name="Stars", texture=eal.load_asset(DEST + "/T_Lake43_Stars"), sampler_type=st.SAMPLERTYPE_LINEAR_COLOR), ""),
               "Lit": (s.ex("TextureObjectParameter", -900, 1520, parameter_name="Lit", texture=eal.load_asset(DEST + "/T_Lake43_White"), sampler_type=st.SAMPLERTYPE_LINEAR_GRAYSCALE), "")}
        e = s.node(read("td_ue_lake_look.py", "LIGHTS") + read("td_ue_lake_look.py", "ROOF"), "TD the lights on the roof", ask, (), 0, 1300)
        e = s.node(HANG, "TD only where they can hang", {"E": (e, ""), "P": s.ins["PW"], "N": s.ins["NW"], "Frame": (xyz, "")}, (), 300, 1300)
        if not mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            warn("cannot wire the lights")
    s.done()


def materials(names):
    for slot, make in (("Lime", lime), ("Roof", lambda: rock("M_Lake43_Roof", True)), ("Shaft", lambda: rock("M_Lake43_Shaft", False))):
        need = any(n.startswith({"Lime": ("Rim", "Plate"), "Roof": ("Roof", "Skirt"), "Shaft": ("Shaft",)}[slot]) for n in names)
        if "all" in ONLY or "Master" in ONLY or slot in ONLY or "Lights" in ONLY and slot == "Roof" or need and not eal.does_asset_exist(OWN[slot]):
            make()


# ------------------------------------------------------------------ meshes
def meshes(names):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for k in names:
        n = "SM_Lake43_" + k
        ui = unreal.FbxImportUI()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, ui)])
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(q.get_editor_property("imported_material_slot_name")).split(".")[0] for q in s.get_editor_property("static_materials")]
        for i, q in enumerate(slots):
            path = OWN.get(q, MATS + "/MI_Lake43_" + q)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, q))
        falls, body = k.startswith("Plate"), s.get_editor_property("body_setup")
        if falls:                                                    # a hull, so that a plate can fall as a body
            ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            ed.remove_collisions(s)
            ed.add_simple_collisions(s, unreal.ScriptCollisionShapeType.NDOP18)
            props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        else:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=not falls)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm, %.1f MB" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, os.path.getsize(disk(DEST + "/" + n)) / 1e6))
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def main():
    names = []
    for f in sorted(os.listdir(SRC)):
        k = f[len("SM_Lake43_"):-4]
        if f.startswith("SM_Lake43_") and f.endswith(".fbx") and MINE.match(k) and wanted(k, DEST + "/SM_Lake43_" + k, os.path.join(SRC, f)):
            names.append(k)
    textures()
    materials(names)
    meshes(names)


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
