"""THE DROP - brings Eli's first-person arms into the project: gloves, sleeves, watch and bare fingertips on the MetaHuman's own bones.

  q.ue("unreal/Python/td_ue_eli_arms.py", tag="[TD arms]", who="lead", timeout=900)

From export/Eli/ (made by blender/td_eli_arms.py): SKM_EliArms.fbx and T_Eli_*.png. Makes /Game/TheDrop/Characters/Eli/Arms/ with M_Eli_Cloth (gloves
and sleeves are instances of it; both darken and shine in the rain with MPC_TD_Weather's Wetness), M_Eli_Skin, and M_Eli_Watch, whose digits are drawn in
the material and run with the game's clock from the parameter StartSeconds. TD_ARMS_ONLY=materials leaves textures and mesh alone; TD_ARMS_ONLY=mesh
brings in the mesh alone, with the materials that are there; TD_ARMS_ONLY=look the gloves' colour (toned by blender/eli_arms/glove_tone.py) and the skin.
"""
import os

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Eli")
DEST = "/Game/TheDrop/Characters/Eli/Arms"
MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
ONLY = os.environ.get("TD_ARMS_ONLY", "")
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
S = unreal.MaterialSamplerType


def log(m):
    unreal.log("[TD arms] " + str(m))


def texture(name):
    if ONLY != "materials":
        t = unreal.AssetImportTask()
        for k, v in (("filename", os.path.join(SRC, name + ".png")), ("destination_path", DEST), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
            t.set_editor_property(k, v)
        tools.import_asset_tasks([t])
    x = eal.load_asset(DEST + "/" + name)
    kind = name.rsplit("_", 1)[-1]
    x.set_editor_property("srgb", kind == "BC")
    x.set_editor_property("compression_settings", {"N": unreal.TextureCompressionSettings.TC_NORMALMAP, "ORM": unreal.TextureCompressionSettings.TC_MASKS}.get(kind, unreal.TextureCompressionSettings.TC_DEFAULT))
    x.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    eal.save_loaded_asset(x, False)
    return x


def material(name, model=None):
    path = DEST + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):                                            # delete_all_material_expressions can crash the editor: one by one
        left = list(mel.get_material_expressions(m))
        if not left:
            break
        for e in left:
            mel.delete_material_expression(m, e)
    m.set_editor_property("used_with_skeletal_mesh", True)
    if model is not None:
        m.set_editor_property("shading_model", model)
    return m


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, pin="", out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_error("[TD arms] no link %s.%s -> %s.%s" % (a.get_name(), out, b.get_name(), pin))
    return b


def custom(m, x, y, code, out, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=out)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, src in inputs.items():
        node, pin = src if isinstance(src, tuple) else (src, "")
        link(node, c, n, pin)
    return c


def put(m, node, prop, out=""):
    if not mel.connect_material_property(node, out, prop):
        unreal.log_error("[TD arms] cannot wire %s" % prop)


def done(m):
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), st.num_pixel_shader_instructions, st.num_samplers))
    return m


F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def scalar(m, name, v, x, y):
    return ex(m, "ScalarParameter", x, y, parameter_name=name, default_value=v)


def wet(m, x, y):
    return ex(m, "CollectionParameter", x, y, collection=eal.load_asset(MPC), parameter_name="Wetness")


def cloth(name, t, part, detail, wet_dark, specular, tint=(1.0, 1.0, 1.0), dry=(0.0, 1.0), wet_rough=0.66):
    """One material each for the gloves and the sleeves."""
    m = material(name)
    tx = lambda k: t["T_Eli_%s_%s" % (part, k)]
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=tx("BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=tx("ORM"), sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=tx("N"), sampler_type=S.SAMPLERTYPE_NORMAL)
    normal = (n, "RGB")
    if detail:
        uv = link(ex(m, "TextureCoordinate", -1500, 900), ex(m, "Multiply", -1200, 900), "A")
        link(scalar(m, "DetailTile", 2.67, -1500, 1000), uv, "B")
        d = ex(m, "TextureSampleParameter2D", -900, 900, parameter_name="DetailNormal", texture=t["T_Eli_Weave_N"], sampler_type=S.SAMPLERTYPE_NORMAL)
        link(uv, d, "UVs")
        normal = (custom(m, -400, 600, "return normalize(float3(N.xy + D.xy * K, N.z));", F3, N=(n, "RGB"), D=(d, "RGB"), K=scalar(m, "DetailStrength", detail, -700, 1000)), "")
    w = custom(m, -1100, 1200, "return saturate(W * K);", F1, W=wet(m, -1400, 1200), K=scalar(m, "WetAmount", 1.0, -1400, 1300))
    put(m, custom(m, -400, 0, "// wet cloth and leather are darker and a little richer\nfloat3 c = C * T; float g = dot(c, float3(0.3, 0.59, 0.11)); return lerp(c, lerp(g.xxx, c, 1.15) * D, W);", F3, C=(bc, "RGB"), T=ex(m, "VectorParameter", -700, 100, parameter_name="Tint", default_value=unreal.LinearColor(*tint, 1.0)), W=w, D=scalar(m, "WetDark", wet_dark, -700, 200)), P.MP_BASE_COLOR)
    put(m, custom(m, -400, 300, "float r = saturate(%.3f + %.3f * R); return lerp(r, r * %.3f, W);" % (dry[0], dry[1], wet_rough), F1, R=(orm, "G"), W=w), P.MP_ROUGHNESS)
    put(m, normal[0], P.MP_NORMAL, normal[1])
    put(m, orm, P.MP_AMBIENT_OCCLUSION, "R")
    put(m, scalar(m, "Specular", specular, -400, 800), P.MP_SPECULAR)
    return done(m)


SKIN = """struct Q {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  // the nearest border between small irregular cells: the fine net of lines in skin
  float net(float3 p) { float3 i = floor(p), f = frac(p); float a = 9, b = 9;
    for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) { float3 g = float3(x, y, z);
      float3 o = g + float3(h(i + g), h(i + g + 7.7), h(i + g + 3.1)) - f; float d = dot(o, o); if (d < a) { b = a; a = d; } else if (d < b) b = d; }
    return sqrt(b) - sqrt(a); }
} q;
float fine = smoothstep(0.0, 0.16, q.net(P * 9.0 + q.n(P * 4.0)));                 // cells of about 1 mm
float ridge = abs(q.n(P * float3(3.1, 15.0, 3.1) + 11.0) + 0.45 * q.n(P * float3(7.0, 29.0, 7.0)) - 0.72);
float folds = lerp(1.0, smoothstep(0.0, 0.22, ridge), smoothstep(0.35, 0.75, q.n(P * 1.3 + 2.0)));   // short fine creases across the finger, here and there
float height = lerp(1.0, fine, 0.40) * lerp(1.0, folds, 0.42);
return float3(height, q.n(P * 1.7 + 5.0), q.n(P * 14.0));"""


def skin():
    """Eli's own fingertips, with the skin that the MetaHuman build baked for him. Vertex colour red = dirt under and round the nails and in the
    prints, green = scrapes."""
    baked = "/Game/TheDrop/Characters/MetaHumans/Built/Eli/Body/Baked/T_Body_%s_VT"
    m = material("M_Eli_Skin", unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)
    m.set_editor_property("subsurface_profile", eal.load_asset("/MetaHumanCharacter/Lookdev_UHM/Skin/Materials/SSP_skin_unified"))
    uv = custom(m, -1200, 0, "return UV - float2(1.0, 0.0);", unreal.CustomMaterialOutputType.CMOT_FLOAT2, UV=ex(m, "TextureCoordinate", -1400, 0))
    tex = {}
    for i, (k, kind) in enumerate((("BC", "SAMPLERTYPE_VIRTUAL_COLOR"), ("N", "SAMPLERTYPE_VIRTUAL_NORMAL"), ("SRMF", "SAMPLERTYPE_VIRTUAL_MASKS"))):
        t = eal.load_asset(baked % k)
        if k == "SRMF" and str(t.get_editor_property("compression_settings")).find("MASKS") < 0:
            kind = "SAMPLERTYPE_VIRTUAL_COLOR" if t.get_editor_property("srgb") else "SAMPLERTYPE_VIRTUAL_LINEAR_COLOR"
        tex[k] = link(uv, ex(m, "TextureSample", -900, 300 * i, texture=t, sampler_type=getattr(S, kind)), "UVs")
        log("skin %s: %s, srgb %s" % (k, t.get_editor_property("compression_settings"), t.get_editor_property("srgb")))
    v = ex(m, "VertexColor", -900, 900)
    w = wet(m, -900, 1000)
    # A working hand in November: paler and less even than the bake, with dirt that stays in the creases and dry, dull skin. The bake is too soft this
    # close to the eye, so the creases across the fingers and the grain of the skin are added here (SKIN gives height, blotches and grain).
    pos = ex(m, "VertexInterpolator", -1200, 1300)      # the place on the hand before it bends, so the lines move with the skin
    link(ex(m, "PreSkinnedPosition", -1400, 1300), pos)
    sk = custom(m, -900, 1200, SKIN, F3, P=pos)
    put(m, custom(m, -400, 0, """float grey = dot(A, float3(0.30, 0.59, 0.11));
float3 c = lerp(grey * float3(1.12, 0.97, 0.80), A, 0.45) * float3(0.60, 0.66, 0.66);        // cold hands: less red than the bake, for the light that goes through the skin brings its own
c *= lerp(float3(1.0, 1.0, 1.0), float3(1.08, 0.88, 0.84), saturate(K.g * 1.3 - 0.35));
c = lerp(c, A * float3(1.02, 0.60, 0.56), saturate(G) * 0.55);
float dirt = saturate(R * 0.75 + (1.0 - K.r) * 0.40 + saturate(K.b - 0.60) * 0.7 + smoothstep(0.38, 0.74, K.g) * 0.50);      // rust and rope dust: in the lines, and in smudges
return lerp(c, float3(0.046, 0.033, 0.025), dirt * 0.62);""", F3, A=(tex["BC"], "RGB"), R=(v, "R"), G=(v, "G"), K=sk), P.MP_BASE_COLOR)
    put(m, custom(m, -400, 300, "return lerp(lerp(max(A.g, 0.56) + 0.10 * K.b, 0.82, saturate(R)), 0.46, saturate(W) * 0.6);", F1, A=(tex["SRMF"], "RGB"), R=(v, "R"), K=sk, W=w), P.MP_ROUGHNESS)
    put(m, custom(m, -400, 450, "return lerp(0.5, 0.28, saturate(R)) * lerp(0.55, 1.0, K.r);", F1, R=(v, "R"), K=sk), P.MP_SPECULAR)
    put(m, custom(m, -400, 600, """float3 dx = ddx(P), dy = ddy(P); float2 ux = ddx(UV), uy = ddy(UV); float hx = ddx(K.r), hy = ddy(K.r);
float3 n = normalize(cross(dx, dy) + 1e-9), r1 = cross(dy, n), r2 = cross(n, dx); float det = dot(dx, r1);
float3 grad = sign(det) * (hx * r1 + hy * r2) / max(abs(det), 1e-9);                              // how the height rises, per centimetre
float du = ux.x * uy.y - ux.y * uy.x; du = abs(du) > 1e-14 ? sign(du) : 1.0;
float3 t = normalize((dx * uy.y - dy * ux.y) * du + 1e-9), b = normalize((dy * ux.x - dx * uy.x) * du + 1e-9);
float2 slope = clamp(float2(dot(grad, t), dot(grad, b)) * 0.007, -0.55, 0.55);
return normalize(float3(N.xy - slope, N.z));""", F3, N=(tex["N"], "RGB"), K=sk, UV=ex(m, "TextureCoordinate", -700, 700), P=pos), P.MP_NORMAL)
    return done(m)


LCD = """struct Q {
  float seg(float2 p, float2 a, float2 b) { float2 d = b - a; return length(p - a - d * saturate(dot(p - a, d) / dot(d, d))); }
  float digit(float2 p, int n, float2 s) {
    int m = n < 1 ? 63 : n < 2 ? 6 : n < 3 ? 91 : n < 4 ? 79 : n < 5 ? 102 : n < 6 ? 109 : n < 7 ? 125 : n < 8 ? 7 : n < 9 ? 127 : 111;
    float g = 0.07 * s.y, h = s.y * 0.5; float d = 99;
    if (m & 1) d = min(d, seg(p, float2(g, s.y), float2(s.x - g, s.y)));
    if (m & 2) d = min(d, seg(p, float2(s.x, s.y - g), float2(s.x, h + g)));
    if (m & 4) d = min(d, seg(p, float2(s.x, h - g), float2(s.x, g)));
    if (m & 8) d = min(d, seg(p, float2(g, 0), float2(s.x - g, 0)));
    if (m & 16) d = min(d, seg(p, float2(0, h - g), float2(0, g)));
    if (m & 32) d = min(d, seg(p, float2(0, s.y - g), float2(0, h + g)));
    if (m & 64) d = min(d, seg(p, float2(g, h), float2(s.x - g, h)));
    return d;
  }
  float face(float2 p, int t) {
    p.x -= p.y * 0.07; int s = t % 60, mi = (t / 60) % 60, h = (t / 3600) % 24; float2 b = float2(2.5, 5.4), k = float2(1.75, 3.6); float d = 99;
    if (h > 9) d = min(d, digit(p - float2(1.3, 1.9), h / 10, b));
    d = min(d, digit(p - float2(5.1, 1.9), h % 10, b));
    d = min(d, min(length(p - float2(8.75, 3.4)), length(p - float2(8.75, 5.8))) + 0.12);
    d = min(d, digit(p - float2(9.9, 1.9), mi / 10, b)); d = min(d, digit(p - float2(13.7, 1.9), mi % 10, b));
    d -= 0.36; float e = min(digit(p - float2(17.8, 1.9), s / 10, k), digit(p - float2(20.6, 1.9), s % 10, k)) - 0.25;
    return min(d, e);
  }
} q;
float2 p = float2((UV.x - 2.0) * 24.4, (1.0 - UV.y) * 10.2); int t = (int)Sec % 86400; float a = max(fwidth(p.x) * 0.7, 0.03);
float ink = 1 - smoothstep(-a, a, q.face(p, t)); float shade = 1 - smoothstep(-0.12 - a, 0.22 + a, q.face(p + float2(0.28, 0.30), t));
float rim = smoothstep(0.0, 1.1, min(min(p.x, 24.4 - p.x), min(p.y, 10.2 - p.y)));
float3 back = float3(0.175, 0.200, 0.150) * lerp(0.72, 1.0, rim) * (1 - 0.30 * shade);
return lerp(back, float3(0.012, 0.014, 0.012), ink * 0.93);"""


def watch(t):
    m = material("M_Eli_Watch")
    uv = ex(m, "TextureCoordinate", -1300, 0)
    bc = ex(m, "TextureSample", -900, 0, texture=t["T_Eli_Watch_BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSample", -900, 300, texture=t["T_Eli_Watch_ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSample", -900, 600, texture=t["T_Eli_Watch_N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    sec = link(ex(m, "Time", -1300, 900), ex(m, "Add", -1100, 900), "A")
    link(scalar(m, "StartSeconds", 34872.0, -1300, 1000), sec, "B")
    lcd = custom(m, -900, 900, LCD, F3, UV=uv, Sec=sec)
    on = custom(m, -900, 1100, "return step(1.5, UV.x);", F1, UV=uv)
    w = wet(m, -900, 1200)
    put(m, custom(m, -400, 0, "return lerp(A, B, S);", F3, A=(bc, "RGB"), B=lcd, S=on), P.MP_BASE_COLOR)
    # the strap and the case are resin that has been rubbed on rock for a year: dull, with only a trace of sheen
    put(m, custom(m, -400, 300, "float r = 0.50 + 0.42 * R; return lerp(lerp(r, r * 0.84, W), 0.09, S);", F1, R=(orm, "G"), W=w, S=on), P.MP_ROUGHNESS)
    put(m, custom(m, -400, 450, "return lerp(0.24, 0.5, S);", F1, S=on), P.MP_SPECULAR)
    put(m, custom(m, -400, 600, "return lerp(N, float3(0, 0, 1), S);", F3, N=(n, "RGB"), S=on), P.MP_NORMAL)
    return done(m)


def mesh(mats):
    if ONLY != "materials":
        ui = unreal.FbxImportUI()
        for k, v in (("import_mesh", True), ("import_as_skeletal", True), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH), ("import_materials", False), ("import_textures", False), ("import_animations", False), ("create_physics_asset", False)):
            ui.set_editor_property(k, v)
        old = DEST + "/SKM_EliArms_Skeleton"
        if eal.does_asset_exist(old):
            ui.set_editor_property("skeleton", eal.load_asset(old))
        sk = ui.skeletal_mesh_import_data
        sk.set_editor_property("import_morph_targets", False)
        sk.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        sk.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        t = unreal.AssetImportTask()
        for k, v in (("filename", os.path.join(SRC, "SKM_EliArms.fbx")), ("destination_path", DEST), ("destination_name", "SKM_EliArms"), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
            t.set_editor_property(k, v)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")      # the old importer leaves Blender's armature node out of the bones
        try:
            tools.import_asset_tasks([t])
        finally:
            unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 1")
    s = eal.load_asset(DEST + "/SKM_EliArms")
    slots = s.get_editor_property("materials")
    names = []
    for i in range(len(slots)):
        k = slots[i]                                                  # a copy: it has to go back into the array
        n = str(k.get_editor_property("material_slot_name"))
        names.append(n)
        for want, mat in mats.items():
            if n.startswith(want):
                k.set_editor_property("material_interface", mat)
        slots[i] = k
    s.set_editor_property("materials", slots)
    back = [(str(k.get_editor_property("material_slot_name")), k.get_editor_property("material_interface").get_name() if k.get_editor_property("material_interface") else None) for k in s.get_editor_property("materials")]
    log("wearing %s" % back)
    eal.save_loaded_asset(s, False)
    skel = s.get_editor_property("skeleton")
    eal.save_loaded_asset(skel, False)
    b = s.get_bounds()
    log("mesh: slots %s, skeleton %s, centre %s, half size %s" % (names, skel.get_name(), b.origin, b.box_extent))


def main():
    if ONLY == "look":                                               # the gloves' colour and the skin's material, nothing else
        texture("T_Eli_Gloves_BC")
        eal.save_asset(DEST + "/T_Eli_Gloves_BC", False)
        skin()
        log("done")
        return
    if ONLY == "mesh":
        mesh({n: eal.load_asset(DEST + "/" + n) for n in ("M_Eli_Gloves", "M_Eli_Sleeves", "M_Eli_Skin", "M_Eli_Watch")})
        log("done")
        return
    t = {n: texture(n) for n in ["T_Eli_%s_%s" % (a, b) for a in ("Gloves", "Sleeves", "Watch") for b in ("BC", "N", "ORM")] + ["T_Eli_Weave_N"]}
    mesh({"M_Eli_Gloves": cloth("M_Eli_Gloves", t, "Gloves", 0.0, 0.55, 0.16, (0.66, 0.60, 0.70), (0.74, 0.26), 0.90), "M_Eli_Sleeves": cloth("M_Eli_Sleeves", t, "Sleeves", 0.55, 0.55, 0.26, wet_rough=0.80), "M_Eli_Skin": skin(), "M_Eli_Watch": watch(t)})
    for old in ("MI_Eli_Gloves", "MI_Eli_Sleeves", "M_Eli_Cloth"):      # what an earlier version of this script made
        if eal.does_asset_exist(DEST + "/" + old):
            eal.delete_asset(DEST + "/" + old)
    log("done")


try:
    main()
finally:
    unreal.SystemLibrary.quit_editor()
