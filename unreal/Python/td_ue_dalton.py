"""THE DROP - Layer 2 in Unreal: the dropped block of Dalton Street, the looters' camp, Bus 41, the last light.

Run in the editor (-ExecutePythonScript=...td_ue_dalton.py) after blender/td_l2_dalton.py and
tools/synth/td_l2_sounds.py export/audio:

  export/L2/SM_L2_*.fbx               -> /Game/TheDrop/Environment/L2/ (complex-as-simple collision)
  export/L2/TD_L2_Dalton_layout.json  every placement: props, the city's own buildings, lamps and parked cars, lights,
                                      the pistol's holdall, the looter, the Glim's way in, the set piece, the start
  export/audio/S_TD_L2_Generator.wav  -> /Game/TheDrop/Audio/L2/ (looping), the generator left running
  /Game/TheDrop/Maps/L_L2_DaltonStreet  night, 90 m down: a dim moon through the hole, dust in the air, the camp's
                                      two work lights, the traffic signal blinking amber on its battery (ATDBlinker)

The level is rebuilt each run (actors tagged TD_AutoPlaced are removed first). Afterwards run td_ue_l2_surfaces.py and td_ue_l2_camp.py for the
level again (env TD_L2_SURF=level, TD_L2_CAMP=level): the fronts of the houses, the small rubble and what lies about the looters' camp are theirs.
"""
import json
import math
import os
import sys

import unreal

os.environ["TD_UE_IMPORT_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_import as tdi  # noqa: E402
os.environ["TD_UE_L2_DUST_NO_RUN"] = "1"
import td_ue_l2_dust as tdust  # noqa: E402
import td_ue_l2_shore as tshore  # noqa: E402

TAG = "[TD dalton]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "L2")
LAYOUT = os.path.join(SRC, "TD_L2_Dalton_layout.json")
DIR = "/Game/TheDrop/Environment/L2"
MAT_DIR = DIR + "/Materials"
AUDIO_DIR = "/Game/TheDrop/Audio/L2"
CITY_DIR = "/Game/TheDrop/City/Meshes"
LEVEL = tdi.MAPS_DIR + "/L_L2_DaltonStreet"
CVAR = "Interchange.FeatureFlags.Import.FBX"
MESHES = ("SM_L2_Dalton", "SM_L2_Bus", "SM_L2_WorkLight", "SM_L2_Generator", "SM_L2_Holdall", "SM_L2_Chair",
          "SM_L2_CoolBox", "SM_L2_BoltCutters", "SM_L2_Signal", "SM_L2_Water", "SM_L2_TipSlab", "SM_L2_TinBox")
# new materials: colour, roughness, metallic, glow (a Glow parameter when > 0), world-noise variation (0 none)
NEW = {
    "M_L2_Debris": ((0.16, 0.145, 0.125), 0.95, 0.0, 0.0, 0.45),
    "M_L2_Rock": ((0.34, 0.32, 0.285), 0.88, 0.0, 0.0, 0.35),
    "M_L2_Wood": ((0.19, 0.125, 0.075), 0.85, 0.0, 0.0, 0.25),
    "M_L2_BusPaint": ((0.42, 0.045, 0.035), 0.32, 0.0, 0.0, 0.0),
    "M_L2_BusCream": ((0.62, 0.58, 0.48), 0.38, 0.0, 0.0, 0.0),
    "M_L2_BusGlass": ((0.012, 0.016, 0.017), 0.05, 0.0, 0.0, 0.0),
    "M_L2_BusDisplay": ((0.22, 0.10, 0.02), 0.5, 0.0, 0.0, 0.0),
    "M_L2_Black": ((0.022, 0.022, 0.025), 0.55, 0.0, 0.0, 0.0),
    "M_L2_Yellow": ((0.62, 0.42, 0.02), 0.45, 0.0, 0.0, 0.0),
    "M_L2_Alu": ((0.55, 0.56, 0.57), 0.35, 1.0, 0.0, 0.0),
    "M_L2_Red": ((0.42, 0.035, 0.025), 0.45, 0.0, 0.0, 0.0),
    "M_L2_Tin": ((0.20, 0.16, 0.12), 0.55, 0.6, 0.0, 0.5),   # 1890s tinplate gone dark, rust coming through
    "M_L2_Fabric": ((0.035, 0.04, 0.045), 0.9, 0.0, 0.0, 0.0),
    "M_L2_Canvas": ((0.10, 0.13, 0.08), 0.9, 0.0, 0.0, 0.0),
    "M_L2_White": ((0.62, 0.62, 0.60), 0.6, 0.0, 0.0, 0.0),
    "M_L2_LED": ((0.92, 0.96, 1.0), 0.2, 0.0, 40.0, 0.0),
    "M_L2_SigRed": ((0.35, 0.02, 0.01), 0.15, 0.0, 0.0001, 0.0),
    "M_L2_SigAmber": ((1.0, 0.45, 0.02), 0.15, 0.0, 0.0001, 0.0),
    "M_L2_SigGreen": ((0.01, 0.30, 0.12), 0.15, 0.0, 0.0001, 0.0),
}
SOUND = "S_TD_L2_Generator"
TRICKLE = "S_TD_L2_Trickle"          # the grit a slope sheds before it goes (World/TDSlideZone finds it by path)
GAS_ALARM = "S_TD_GasAlarm"          # the H2S detector's beep (Body/TDGasMonitorComponent finds it by path)
WADES = ["S_TD_Wade_%02d" % i for i in range(1, 5)]   # steps through water (the footsteps find them by name)
STEPS_DIR = "/Game/TheDrop/Audio/Footsteps"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
done = []


def log(msg):
    unreal.log("%s %s" % (TAG, msg))
    done.append(msg)


def existing_materials():
    """Every M_ material under /Game/TheDrop by name: the kit's and the city's, which the FBX slots name."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    out = {}
    for a in reg.get_assets_by_path("/Game/TheDrop", recursive=True):
        n = str(a.asset_name)
        if n.startswith("M_") and str(a.asset_class_path.asset_name) == "Material":
            out.setdefault(n, str(a.package_name))
    return out


# Layer 2's two papers (unreal/Data/TD_Papers.json, "Where"): (id, where, yaw). Where is a point (UE x, y cm) traced down
# onto what is there, or an actor traced down onto its top. The company notice lies "under the pavement": at the crack
# where the block broke in two, on the north pavement. Michael Doyle's diary, from "a miner's tin box", is on the
# looters' cool box with the rest of their haul (no tin box yet). Not on the cone: traced onto it where the looter digs,
# it could not be seen in the game (it seems to end up under the rubble's surface there).
PAPERS = (("P04", (-278.0, -403.0), 102.0), ("P05", "CoolBox_Loot", 35.0))


def material(name, spec):
    path = MAT_DIR + "/" + name
    col, rough, metal, glow, vary = spec
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("could not make " + path)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -900, 0)
    c.set_editor_property("constant", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    base = c
    if vary > 0.0:
        # metre-scale tone and colour changes in world space: rubble and rock never one flat colour
        n = mel.create_material_expression(mat, unreal.MaterialExpressionNoise, -900, 200)
        n.set_editor_property("scale", 0.004)
        n.set_editor_property("levels", 4)
        n.set_editor_property("output_min", 1.0 - vary)
        n.set_editor_property("output_max", 1.0 + vary * 0.4)
        n.set_editor_property("turbulence", False)
        mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -600, 100)
        mel.connect_material_expressions(c, "", mul, "A")
        mel.connect_material_expressions(n, "", mul, "B")
        base = mul
    rk = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -600, 400)
    rk.set_editor_property("r", rough)
    # the wet line where the hollow's water meets whatever stands at its edge (td_ue_l2_shore.py)
    (b2, b2o), (r2, r2o) = tshore.wet_line(mat, base, "", rk, "")
    mel.connect_material_property(b2, b2o, MP.MP_BASE_COLOR)
    mel.connect_material_property(r2, r2o, MP.MP_ROUGHNESS)
    mk = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -600, 500)
    mk.set_editor_property("r", metal)
    mel.connect_material_property(mk, "", MP.MP_METALLIC)
    if glow > 0.0:
        g = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 650)
        g.set_editor_property("parameter_name", "Glow")
        g.set_editor_property("default_value", glow)
        lit = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -600, 650)
        mel.connect_material_expressions(c, "", lit, "A")
        mel.connect_material_expressions(g, "", lit, "B")
        mel.connect_material_property(lit, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def import_mesh(name):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("build_nanite", name == "SM_L2_Dalton"),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    if eal.does_asset_exist(DIR + "/" + name):
        eal.delete_asset(DIR + "/" + name)
    task = unreal.AssetImportTask()
    task.filename = os.path.join(SRC, name + ".fbx")
    task.destination_path = DIR
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    if not eal.does_asset_exist(DIR + "/" + name):
        return None
    mesh = eal.load_asset(DIR + "/" + name)
    mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    return mesh


def import_sound():
    wav = os.path.join(ROOT, "export", "audio", SOUND + ".wav")
    if not os.path.exists(wav):
        log("sound missing: run tools/synth/td_l2_sounds.py export/audio")
        return None
    task = unreal.AssetImportTask()
    task.filename = wav
    task.destination_path = AUDIO_DIR
    task.destination_name = SOUND
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    if not eal.does_asset_exist(AUDIO_DIR + "/" + SOUND):
        return None
    s = eal.load_asset(AUDIO_DIR + "/" + SOUND)
    tdi._set(s, "looping", True, "generator sound")
    eal.save_loaded_asset(s)
    return s


def import_trickle():
    for name, synth in ((GAS_ALARM, "td_l2_gas_sounds.py"), (TRICKLE, "td_l2_slide_sounds.py")):
        wav = os.path.join(ROOT, "export", "audio", name + ".wav")
        if not os.path.exists(wav):
            log("sound missing: run tools/synth/%s export/audio" % synth)
            continue
        task = unreal.AssetImportTask()
        task.filename = wav
        task.destination_path = AUDIO_DIR
        task.destination_name = name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tools.import_asset_tasks([task])
    return eal.load_asset(AUDIO_DIR + "/" + TRICKLE) if eal.does_asset_exist(AUDIO_DIR + "/" + TRICKLE) else None


def import_wades():
    """tools/synth/td_l2_wade_sounds.py's steps through water, beside the ground's own steps."""
    tasks = []
    for name in WADES:
        wav = os.path.join(ROOT, "export", "audio", name + ".wav")
        if not os.path.exists(wav):
            log("sound missing: run tools/synth/td_l2_wade_sounds.py export/audio")
            return
        task = unreal.AssetImportTask()
        task.filename = wav
        task.destination_path = STEPS_DIR
        task.destination_name = name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
    tools.import_asset_tasks(tasks)
    log("wade steps: %d" % sum(1 for n in WADES if eal.does_asset_exist(STEPS_DIR + "/" + n)))


def xform(item):
    q = item["quat"]
    r = unreal.Quat(q[0], q[1], q[2], q[3]).rotator()
    return tuple(item["loc_cm"]), (r.roll, r.pitch, r.yaw)


def rot_from_dir(d):
    r = unreal.MathLibrary.make_rot_from_x(unreal.Vector(d[0], d[1], d[2]))
    return (r.roll, r.pitch, r.yaw)


def lights(b, L):
    made = []
    for li in L["lights"]:
        tags = tuple(li.get("tags", ()))
        if li["kind"] == "moon":
            a = b.spawn_class(unreal.DirectionalLight, li["name"], (0, 0, 2000), rot_from_dir(li["dir"]), "Lighting")
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_editor_property("intensity", li["lux"])
            c.set_editor_property("light_color", unreal.Color(r=li["color"][0], g=li["color"][1], b=li["color"][2], a=255))
            tdi._set(c, "atmosphere_sun_light", True, "moon")
        elif li["kind"] == "spot":
            a = b.spawn_class(unreal.SpotLight, li["name"], tuple(li["loc_cm"]), rot_from_dir(li["dir"]), "Lighting", tags)
            c = a.get_component_by_class(unreal.SpotLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            tdi._set(c, "intensity_units", unreal.LightUnits.LUMENS, "spot")
            c.set_editor_property("intensity", li["lumens"])
            c.set_editor_property("light_color", unreal.Color(r=li["color"][0], g=li["color"][1], b=li["color"][2], a=255))
            c.set_editor_property("inner_cone_angle", li["inner_deg"] / 2.0)
            c.set_editor_property("outer_cone_angle", li["outer_deg"] / 2.0)
            c.set_editor_property("attenuation_radius", li["radius_cm"])
            c.set_editor_property("source_radius", 12.0)
            tdi._set(c, "use_temperature", True, "spot")
            tdi._set(c, "temperature", 5600.0, "spot")
            tdi._set(c, "volumetric_scattering_intensity", 0.35, "spot")
        else:
            a = b.spawn_class(unreal.PointLight, li["name"], tuple(li["loc_cm"]), folder="Lighting", tags=tags)
            c = a.get_component_by_class(unreal.PointLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            tdi._set(c, "intensity_units", unreal.LightUnits.LUMENS, "point")
            c.set_editor_property("intensity", li["lumens"])
            c.set_editor_property("light_color", unreal.Color(r=li["color"][0], g=li["color"][1], b=li["color"][2], a=255))
            c.set_editor_property("attenuation_radius", li["radius_cm"])
            c.set_editor_property("source_radius", 8.0)
        made.append(li["name"])
    sky = b.spawn_class(unreal.SkyLight, "SkyLight", (0, 0, 1000), folder="Lighting")
    s = sky.get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    tdi._set(s, "real_time_capture", True, "SkyLight")
    s.set_editor_property("intensity", 0.06)
    b.spawn_class(unreal.SkyAtmosphere, "SkyAtmosphere", (0, 0, 0), folder="Lighting")
    fog = b.spawn_class(unreal.ExponentialHeightFog, "Dust", (0, 0, -9000.0), folder="Lighting")
    f = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    tdi._set(f, "fog_density", 0.018, "fog")
    tdi._set(f, "fog_height_falloff", 0.08, "fog")
    tdi._set(f, "enable_volumetric_fog", True, "fog")
    tdi._set(f, "volumetric_fog_extinction_scale", 0.8, "fog")
    tdi._set(f, "fog_inscattering_luminance", unreal.LinearColor(0.012, 0.012, 0.014, 1.0), "fog")
    return made


# clear water is near black (what little comes back is the murk under it); the dust film is limestone dust, greyed by the
# wet. Drifts are drawn out along the hollow (the air in the shaft moves north-south), softened at their edges.
WATER = {"clear": (0.0065, 0.0075, 0.0070), "scum": (0.050, 0.047, 0.041), "rough": (0.02, 0.7), "cover": 0.58,
         "edge": 4.0, "stretch": (1.0, 0.3, 1.0)}


def water_material():
    """M_L2_Water: still, near-black water with a scum of limestone dust lying on it in drifts - metres across, broken up
    at a hand's width, matt where it lies and glassy between. (The city's M_City_Water stays the river's.)"""
    name = "M_L2_Water"
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())

    def ex(cls, x, y, **props):
        e = mel.create_material_expression(mat, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    wp = ex(unreal.MaterialExpressionWorldPosition, -2000, 0)
    st = ex(unreal.MaterialExpressionConstant3Vector, -2000, 120, constant=unreal.LinearColor(*WATER["stretch"], 1.0))
    pos = ex(unreal.MaterialExpressionMultiply, -1750, 50)
    mel.connect_material_expressions(wp, "", pos, "A")
    mel.connect_material_expressions(st, "", pos, "B")
    drift = ex(unreal.MaterialExpressionNoise, -1500, 0, scale=0.0025, levels=3, output_min=0.0, output_max=1.0, turbulence=False)
    mel.connect_material_expressions(pos, "", drift, "Position")
    fine = ex(unreal.MaterialExpressionNoise, -1500, 250, scale=0.025, levels=2, output_min=0.0, output_max=1.0, turbulence=False)
    mix = ex(unreal.MaterialExpressionLinearInterpolate, -1200, 100, const_alpha=0.3)
    mel.connect_material_expressions(drift, "", mix, "A")
    mel.connect_material_expressions(fine, "", mix, "B")
    off = ex(unreal.MaterialExpressionSubtract, -1000, 100, const_b=WATER["cover"])
    mel.connect_material_expressions(mix, "", off, "A")
    edge = ex(unreal.MaterialExpressionMultiply, -850, 100, const_b=WATER["edge"])
    mel.connect_material_expressions(off, "", edge, "A")
    mask = ex(unreal.MaterialExpressionSaturate, -700, 100)
    mel.connect_material_expressions(edge, "", mask, "")
    clear = ex(unreal.MaterialExpressionConstant3Vector, -700, -150, constant=unreal.LinearColor(*WATER["clear"], 1.0))
    scum = ex(unreal.MaterialExpressionConstant3Vector, -700, -50, constant=unreal.LinearColor(*WATER["scum"], 1.0))
    col = ex(unreal.MaterialExpressionLinearInterpolate, -450, -100)
    mel.connect_material_expressions(clear, "", col, "A")
    mel.connect_material_expressions(scum, "", col, "B")
    mel.connect_material_expressions(mask, "", col, "Alpha")
    mel.connect_material_property(col, "", MP.MP_BASE_COLOR)
    rough = ex(unreal.MaterialExpressionLinearInterpolate, -450, 150, const_a=WATER["rough"][0], const_b=WATER["rough"][1])
    mel.connect_material_expressions(mask, "", rough, "Alpha")
    mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def water(b, mesh):
    """The flooded hollow's water: you wade into it (World/TDWadeZone), so it blocks nothing."""
    a = b.spawn_mesh(mesh, "Dalton_Water", (0, 0, 0), (0, 0, 0), 1.0, "L2")
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("cast_shadow", False)
    c.set_material(0, water_material())
    return a


def exposure(b):
    """Layer 2 is dark but for the camp's two work lights. Metered on the whole frame, the eye opened up for the dark and
    burnt the camp's street white; metered on the brightest part, as an eye does when it looks at a light, the lit
    ground keeps its texture and the dark around it stays dark. The camera's own floor (TD_DarkEV) still applies.
    td_ue_dalton_exposure.py adds the same volume to the saved level without rebuilding it."""
    v = b.spawn_class(unreal.PostProcessVolume, "L2_Exposure", (0.0, 0.0, -9000.0), folder="Lighting")
    tdi._set(v, "unbound", True, "exposure")
    s = v.get_editor_property("settings")
    for k, val in (("override_auto_exposure_low_percent", True), ("auto_exposure_low_percent", EXPOSURE["low"]),
                   ("override_auto_exposure_high_percent", True), ("auto_exposure_high_percent", EXPOSURE["high"]),
                   ("override_auto_exposure_bias", True), ("auto_exposure_bias", EXPOSURE["bias"])):
        tdi._set(s, k, val, "exposure settings")
    v.set_editor_property("settings", s)
    return v


EXPOSURE = {"low": 70.0, "high": 97.0, "bias": -0.3}


OIL_HLSL = r"""
// a pool of engine oil soaked into the dust, spreading from the middle, its edge eaten into by the grit
float2 p = UV * 2.0 - 1.0;
float d = length(p * float2(1.0, 1.25)) + (N - 0.5) * 0.45;
return saturate((0.8 - d) * 3.0) * lerp(0.75, 1.0, N);
"""


def oil_material():
    """M_L2_Oil: what dripped out of the parked cars when the street came down - a dark, faintly glossy pool soaked into
    the dust under each. A deferred decal; under Substrate it must use a translucent blend mode or it fails to compile."""
    name = "M_L2_Oil"
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)   # first, or the domain change compiles it opaque
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    n = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -900, 150)
    for k, v in (("scale", 0.08), ("levels", 3), ("output_min", 0.0), ("output_max", 1.0), ("turbulence", False)):
        n.set_editor_property(k, v)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -600, 50)
    c.set_editor_property("code", OIL_HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ins = []
    for nm in ("UV", "N"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    mel.connect_material_expressions(uv, "", c, "UV")
    mel.connect_material_expressions(n, "", c, "N")
    col = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, -200)
    col.set_editor_property("constant", unreal.LinearColor(0.018, 0.016, 0.014, 1.0))
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, -100)
    rough.set_editor_property("r", 0.3)
    mel.connect_material_property(col, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "", MP.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def oil(b, cars):
    """A pool of oil on the ground under each parked car (the cars themselves take none of it)."""
    mat = oil_material()
    n = 0
    for car in cars:
        o, e = car.get_actor_bounds(False)
        for c in car.get_components_by_class(unreal.StaticMeshComponent):
            c.set_editor_property("receives_decals", False)
        yaw = car.get_actor_rotation().yaw
        d = b.spawn_class(unreal.DecalActor, "Oil_" + car.get_actor_label(), (o.x, o.y, o.z - e.z + 25.0), (0.0, -90.0, yaw), "L2/Block")
        dc = d.get_editor_property("decal")
        dc.set_editor_property("decal_material", mat)
        # deep enough for the street's tilt under a whole car; spread under it, its ragged edge out past the sills here and there
        dc.set_editor_property("decal_size", unreal.Vector(55.0, min(e.y, e.x) * 1.2, max(e.x, e.y) * 0.55))
        dc.set_editor_property("fade_screen_size", 0.0)
        n += 1
    return n


def papers(b, actors):
    """Layer 2's papers (PAPERS), each traced down onto what is under it and laid flat on it."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    placed = []
    for ident, where, yaw in PAPERS:
        fwd = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0)
        if isinstance(where, str):   # flat on top of a prop (a trace can catch a handle or an edge and stand it up)
            on = actors.get(where)
            if on is None:
                log("paper %s: no %s to lie on" % (ident, where))
                continue
            o, e = on.get_actor_bounds(False)
            g, nrm = unreal.Vector(o.x, o.y, o.z + e.z), unreal.Vector(0.0, 0.0, 1.0)
        else:
            x, y = where
            hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, -8000.0), unreal.Vector(x, y, -11000.0),
                                                         unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],   # what you see
                                                         unreal.DrawDebugTrace.NONE, True)
            if not hit:
                log("paper %s: nothing under %.0f, %.0f" % (ident, x, y))
                continue
            t = hit.to_tuple()
            g, nrm = t[5], t[7]
        a = b.spawn_class(unreal.TDPaperPickup, "TD_Paper_" + ident, (g.x + nrm.x * 0.3, g.y + nrm.y * 0.3, g.z + nrm.z * 0.3),
                          (0.0, 0.0, yaw), "L2/Papers")
        a.set_actor_rotation(unreal.MathLibrary.make_rot_from_zx(nrm, fwd), False)   # lying flat on what is under it
        tdi._set(a, "paper_id", ident, "paper")
        placed.append("%s at %.0f, %.0f, %.0f" % (ident, g.x, g.y, g.z))
    return placed


def main():
    if not os.path.exists(LAYOUT):
        log("export missing: run blender/td_l2_dalton.py first")
        return
    with open(LAYOUT) as fh:
        L = json.load(fh)
    tshore.WATER_Z = next((float(it["surface_cm"]) for it in L["actors"] if it.get("kind") == "wade"), None)
    have = existing_materials()
    # the ground, the rock and the wood are photographs now (td_ue_l2_surfaces.py): what it made is kept
    photo = [k for k in ("M_L2_Debris", "M_L2_Rock", "M_L2_Wood") if eal.does_asset_exist(DIR + "/Textures/T_L2_Debris_BC") and eal.does_asset_exist(MAT_DIR + "/" + k)]
    mats = {k: material(k, v) for k, v in NEW.items() if k not in photo}
    for n, p in have.items():
        mats.setdefault(n, None)
    sound = import_sound()
    import_trickle()
    import_wades()
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(None, "%s 0" % CVAR)
    meshes, missing = {}, set()
    for name in MESHES:
        # a prop with a baked texture set (td_bake_props.py --set l2, td_ue_baked.py) keeps it: re-importing the flat
        # export over it would undo the bake. Re-bake after changing a prop's shape.
        # The same goes for the ones aged with the fire service's kit (blender/td_fire_dalton.py, td_fire_looters.py) and for the ground
        # that td_ue_l2_surfaces.py brings in with its own collision.
        baked = [os.path.join(ROOT, "export", "Baked", "L2", name + ".fbx"), os.path.join(ROOT, "export", "fire", name + ".fbx")]
        if (any(os.path.exists(p) for p in baked) or (photo and name == "SM_L2_Dalton")) and eal.does_asset_exist(DIR + "/" + name):
            meshes[name] = eal.load_asset(DIR + "/" + name)
            log("%s: baked, kept" % name)
            continue
        m = import_mesh(name)
        if m is None:
            log("import FAILED: " + name)
            continue
        for i, slot in enumerate(m.get_editor_property("static_materials")):
            sn = str(slot.get_editor_property("material_slot_name"))
            mat = mats.get(sn) or (eal.load_asset(have[sn]) if sn in have else None)
            if mat is None:
                key = next((k for k in list(NEW) + list(have) if sn.startswith(k)), None)
                mat = mats.get(key) if key in NEW else (eal.load_asset(have[key]) if key else None)
            if mat is not None:
                m.set_material(i, mat)
            else:
                missing.add(sn)
        eal.save_loaded_asset(m)
        meshes[name] = m
    if prev:
        unreal.SystemLibrary.execute_console_command(None, "%s %s" % (CVAR, prev))
    log("meshes: %s; slots with no material: %s" % (", ".join(meshes), ", ".join(sorted(missing)) or "none"))

    b = tdi.LevelBuilder()
    b.open_or_create(LEVEL)
    lights(b, L)
    exposure(b)
    b.spawn_mesh(meshes["SM_L2_Dalton"], "Dalton_Ground", (0, 0, 0), (0, 0, 0), 1.0, "L2")
    if "SM_L2_Water" in meshes:
        water(b, meshes["SM_L2_Water"])
    n_props = 0
    for item in L["meshes"]:
        if item["mesh"] not in meshes:
            continue
        loc, rot = xform(item)
        b.spawn_mesh(meshes[item["mesh"]], item.get("name", item["mesh"]), loc, rot, 1.0, "L2/Props", tuple(item.get("tags", ())))
        n_props += 1
    n_city, no_city, cars = 0, set(), []
    for item in L["city"]:
        path = CITY_DIR + "/" + item["mesh"]
        if not eal.does_asset_exist(path):
            no_city.add(item["mesh"])
            continue
        loc, rot = xform(item)
        placed = b.spawn_mesh(eal.load_asset(path), item["mesh"], loc, rot, 1.0, "L2/Block", tuple(item.get("tags", ())))
        if any(k in item["mesh"].lower() for k in ("car", "van")):
            cars.append(placed)
        n_city += 1
    actors = {}
    for item in L["actors"]:
        loc, rot = xform(item) if "quat" in item else (tuple(item["loc_cm"]), (0.0, 0.0, 0.0))
        k = item["kind"]
        if k == "loot":
            a = b.spawn_class(unreal.TDLootContainer, item["name"], loc, rot, "L2/Camp")
            comp = a.get_editor_property("mesh")
            if item.get("mesh") in meshes:
                comp.set_static_mesh(meshes[item["mesh"]])
            tdi._set(a, "display_name", unreal.Text(item["display"]), "loot")
            if item.get("pistol"):
                tdi._set(a, "holds_pistol", True, "loot")
                tdi._set(a, "pistol_rounds", int(item.get("rounds", 7)), "loot")
        elif k == "sound":
            a = b.spawn_class(unreal.AmbientSound, item["name"], loc, folder="L2/Camp")
            ac = a.get_component_by_class(unreal.AudioComponent)
            if sound is not None:
                ac.set_editor_property("sound", sound)
            tdi._set(ac, "override_attenuation", True, "sound")
            att = ac.get_editor_property("attenuation_overrides")
            tdi._set(att, "falloff_distance", item["radius_cm"], "sound")
            tdi._set(att, "attenuation_shape_extents", unreal.Vector(300.0, 0.0, 0.0), "sound")
            ac.set_editor_property("attenuation_overrides", att)
            tdi._set(ac, "volume_multiplier", 0.7, "sound")
        elif k == "looter":
            a = b.spawn_class(unreal.TDLooter, item["name"], (loc[0], loc[1], loc[2] + 95.0), rot, "L2/Set piece")
            tdi._set(a, "glims_take_him", True, "looter")
        elif k == "glimfrom":
            a = b.spawn_class(unreal.TargetPoint, item["name"], loc, rot, "L2/Set piece")
        elif k == "setpiece":
            a = b.spawn_class(unreal.TDSetPieceTaken, item["name"], loc, rot, "L2/Set piece")
            tdi._set(a, "trigger_half_extent", unreal.Vector(*item["half_cm"]), "set piece")
            tdi._set(a, "delay_seconds", float(item["delay_s"]), "set piece")
        elif k == "camp":
            a = b.spawn_class(unreal.TDCamp, item["name"], (loc[0], loc[1], loc[2] + 2.0), rot, "L2/Camps")
            tdi._set(a, "camp_name", unreal.Text(item["display"]), "camp")
            tdi._set(a, "with_bench", True, "camp")
        elif k == "gas":
            a = b.spawn_class(unreal.TDGasZone, item["name"], loc, (0.0, 0.0, 0.0), "L2/Hazards")
            tdi._set(a, "trigger_half_extent", unreal.Vector(*item["half_cm"]), "gas")
            for key, prop in (("floor_cm", "floor_z"), ("full_cm", "full_height"), ("fade_cm", "fade_height"),
                              ("edge_cm", "edge_fade"), ("peak_ppm", "peak_ppm")):
                tdi._set(a, prop, float(item[key]), "gas")
        elif k == "tip":
            a = b.spawn_class(unreal.TDTipSlab, item["name"], loc, (0.0, item["pitch"], item["yaw"]), "L2/Hazards")
            slab = eal.load_asset(DIR + "/SM_L2_TipSlab") if eal.does_asset_exist(DIR + "/SM_L2_TipSlab") else None
            if slab is not None:   # broken pavement (blender/td_l2_slab.py), with a box to stand on
                sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
                if sms.get_simple_collision_count(slab) == 0:
                    sms.add_simple_collisions(slab, unreal.ScriptCollisionShapeType.BOX)
                    eal.save_loaded_asset(slab)
                tdi._set(a, "slab_mesh", slab, "tip")
            tdi._set(a, "slab_size", unreal.Vector(*item["size_cm"]), "tip")
            tdi._set(a, "back_length", float(item["back_cm"]), "tip")
            tdi._set(a, "tip_degrees", float(item["tip_deg"]), "tip")
            try:
                a.rerun_construction_scripts()   # size and offset the slab under the new values
            except AttributeError:
                pass
        elif k == "wade":
            a = b.spawn_class(unreal.TDWadeZone, item["name"], loc, (0.0, 0.0, 0.0), "L2/Hazards")
            tdi._set(a, "trigger_half_extent", unreal.Vector(*item["half_cm"]), "wade")
            tdi._set(a, "surface_z", float(item["surface_cm"]), "wade")
        elif k == "slide":
            a = b.spawn_class(unreal.TDSlideZone, item["name"], loc, rot, "L2/Hazards")
            tdi._set(a, "trigger_half_extent", unreal.Vector(*item["half_cm"]), "slide")
        elif k == "start":
            a = b.spawn_class(unreal.PlayerStart, item["name"], loc, (0.0, 0.0, rot[2]), "Gameplay")
        else:
            continue
        actors[item["name"]] = a
    sp = actors.get("SetPiece_LastLight")
    if sp is not None:
        tdi._set(sp, "looter", actors.get("Looter_LastLight"), "set piece")
        tdi._set(sp, "glim_from", actors.get("GlimFrom"), "set piece")
    log("papers: " + "; ".join(papers(b, actors)))
    log("oil: under %d of the block's cars" % oil(b, cars))
    box = actors.get("CoolBox_Loot")
    if box is not None and "SM_L2_TinBox" in meshes:   # the tin box the diary came out of, open beside it
        o, e = box.get_actor_bounds(False)
        b.spawn_mesh(meshes["SM_L2_TinBox"], "TinBox_Doyle", (o.x - 25.0, o.y + 17.0, o.z + e.z + 0.05), (0.0, 0.0, 196.0), 1.0,
                     "L2/Props")
    bl = b.spawn_class(unreal.TDBlinker, "Signal_Blinker", (0, 0, 0), folder="L2/Block")
    tdi._set(bl, "slot", unreal.Name("M_L2_SigAmber"), "blinker")
    # a navmesh for the Glim: over the cone and the block (built at run time)
    vol = b.spawn_class(unreal.NavMeshBoundsVolume, "TD_NavBounds", (2500.0, 0.0, -9500.0), folder="Gameplay")
    _, brush = vol.get_actor_bounds(False)
    if brush.x > 1.0:
        vol.set_actor_scale3d(unreal.Vector(9000.0 / brush.x, 8000.0 / brush.y, 2500.0 / brush.z))
    # the collapse's limestone dust on the block and the street's pieces: dusty copies of the city's materials
    nd, kd, sd = tdust.dust_level(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    log("dust: %d actor(s) on %d dusty material(s)%s" % (nd, kd, (" (left clean: %s)" % ", ".join(sd)) if sd else ""))
    b.save(LEVEL)
    log("level %s: %d props, %d city meshes%s, %d lights, actors %s, saved %s" % (
        LEVEL, n_props, n_city, (" (missing %s)" % ", ".join(sorted(no_city))) if no_city else "", len(L["lights"]),
        ", ".join(sorted(actors)), b.rows[-1]["status"]))


if not os.environ.get("TD_UE_DALTON_NO_RUN"):   # set when imported for its helpers (td_ue_dalton_water.py)
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.log("%s done: %s" % (TAG, " | ".join(done) or "nothing"))
        unreal.SystemLibrary.quit_editor()
