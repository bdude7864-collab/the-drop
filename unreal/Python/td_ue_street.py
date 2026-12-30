"""THE DROP - the last eyesores of the street, and the street's own iron: what the walk of December 22, 2026 found.

Headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_street.py -unattended

TD_STREET_ONLY names steps (commas); without it all of them run. None of them opens a level, but the level uses these assets, so in the
queue this is a level job (no level=False).
  iron    M_City_StreetPaint, M_City_StreetBlack, M_City_BinGold on the new lamp column, litter bin and bollard (blender/td_city_lowbank.py)
  cabinet the traffic signals' controller cabinet (blender/td_city_signal.py): painted steel, louvres, bills stuck to its back. Run it after
          td_ue_city_signals.py, which imports the same mesh with plain colours
  dull    how rough the plain-coloured signs, signals, shelters and poles are (a table, no import)
  site    the building site's concrete frame with galvanised posts, mesh panels and sheeting instead of yellow boxes
  cars    the parked cars: lacquer over flakes, road dirt, brake dust, dark glass with a cabin behind it, rubber seals and British number
          plates (blender/td_car_dress.py makes the meshes, blender/td_car_textures.py the plates and marks; materials in td_ue_city.py)
  road    the road paint's mesh (double yellows at the shops, a loading bay) and the cast-iron gullies; M_City_Iron, M_City_Void. The paint's and
          the slabs' materials are td_ue_city.py's, the tarmac's td_ue_textured_materials.py's: td_ue_rain.py's step "ground" makes all of them
  ghost   what the demolished house beside the newsagent left on the party wall (blender/td_ghost_house.py paints it): one sheet a finger's breadth
          before the bare gable, City_GhostHouse in the level's folder City. The only step that opens and saves the level; it runs only when it is named
  panes   M_TD_WindowGlass: a cleaner film on the flats' real panes, so the sun no longer draws the frame's saw-toothed shadow on them
Safe to run again. The meshes keep their places: td_ue_city.py's layout is not touched.
"""
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_CITY_NO_RUN"] = "1"
import td_ue_city as city  # noqa: E402

TAG = "[TD street]"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
USES = (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def flagged(m):
    """Nanite and instancing, or it draws as a grey grid in the game."""
    for u in USES:
        mel.set_material_usage(m, u)
    mel.recompile_material(m)
    s = mel.get_statistics(m)
    log("%s: %d pixel instructions" % (m.get_name(), s.get_editor_property("num_pixel_shader_instructions")))
    eal.save_loaded_asset(m, False)
    return m


def right_slots(mesh, name):
    """A mesh that is imported over itself keeps its old slots' names; what the file calls them is kept beside. Take the file's names, so
    that this script and td_ue_city.py find the right materials."""
    sms, changed = list(mesh.get_editor_property("static_materials")), []
    for sm in sms:
        old, new = (str(sm.get_editor_property(k)) for k in ("material_slot_name", "imported_material_slot_name"))
        if new not in ("None", "", old):
            sm.set_editor_property("material_slot_name", new)
            changed.append("%s is %s" % (old, new))
    if changed:
        mesh.set_editor_property("static_materials", sms)
        log("%s: slot %s" % (name, ", ".join(changed)))


def new_import(name):
    """A mesh that another script brought in with other settings keeps them when it is imported over itself (metres for centimetres), so it is
    deleted first. The level finds it again by its path."""
    path = city.MESH_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mesh = city.import_mesh(os.path.join(city.CITY, name + ".fbx"), name)
    b = mesh.get_bounding_box()
    size = [round(getattr(b.max, k) - getattr(b.min, k)) for k in "xyz"]
    log("%s: %s cm" % (name, " x ".join(str(q) for q in size)))
    if max(size) < 20:
        raise RuntimeError("%s came in without its unit" % name)
    return mesh


def meshes(names, made, get=None):
    """Imports the city meshes again; every slot gets its material: what was made just now, else what the project has."""
    mats = dict(made)
    for folder in ("/Game/TheDrop/City/Materials", "/Game/TheDrop/Materials/HC"):
        for path in eal.list_assets(folder, recursive=False):
            name = str(path).rsplit(".", 1)[-1]
            if name not in mats:
                mats[name] = eal.load_asset(str(path).split(".")[0])
    for name in names:
        mesh = get(name) if get else city.import_mesh(os.path.join(city.CITY, name + ".fbx"), name)
        if mesh is None:
            unreal.log_warning("%s could not import %s" % (TAG, name))
            continue
        right_slots(mesh, name)
        city.setup_mesh(mesh, name, mats)
        log("%s: %d triangles, slots %s" % (name, mesh.get_num_triangles(0), [str(s.get_editor_property("material_slot_name")) for s in mesh.get_editor_property("static_materials")]))


def iron():
    made = {"M_City_StreetPaint": city.mat_street_iron("M_City_StreetPaint", foot=15.0), "M_City_StreetBlack": city.mat_street_iron("M_City_StreetBlack", (0.020, 0.020, 0.022), foot=15.0),
            "M_City_BinGold": city.mat_flat("M_City_BinGold", (0.30, 0.19, 0.055), 0.60, 0.0, 0.5)}
    for m in made.values():
        flagged(m)
    meshes(("SM_City_Lamp", "SM_City_Bin", "SM_City_Bollard"), made)


def site():
    made = {"M_City_SitePaint": city.mat_worn("M_City_SitePaint", (0.285, 0.185, 0.042), (0.115, 0.092, 0.062), 0.72, much=0.52),
            "M_City_SiteBlue": city.mat_worn("M_City_SiteBlue", (0.060, 0.098, 0.150), (0.105, 0.092, 0.075), 0.72, much=0.45),
            "M_City_SiteSheet": city.mat_worn("M_City_SiteSheet", (0.40, 0.395, 0.36), (0.23, 0.22, 0.19), 0.62, scale=0.008, much=0.5)}
    for m in made.values():
        flagged(m)
    meshes(("SM_City_Frame12",), made)


def cabinet():
    """The signal controller at the estate's corner (blender/td_city_signal.py): photographed painted steel instead of a pale box."""
    HC = "/Game/TheDrop/Materials/HC/M_HC_Concrete"
    made = {"M_City_SignalCabinet": flagged(city.mat_street_iron("M_City_SignalCabinet", (0.092, 0.114, 0.098), foot=12.0)), "M_City_SignalPlinth": eal.load_asset(HC),
            "M_Front_Prints": eal.load_asset("/Game/TheDrop/City/Fronts/Materials/M_Front_Prints")}
    meshes(("SM_City_SignalCabinet",), made, new_import)


CARS = ["SM_City_Car" + n for n in ("Wagon", "Minivan", "Sedan", "Hatch", "Compact", "SUV", "Milano", "Carter")]


def cars():
    made = city.car_materials()
    for m in made.values():
        if isinstance(m, unreal.Material):
            flagged(m)
    if not os.environ.get("TD_STREET_NO_MESHES"):
        meshes(CARS, made)


def road():
    made = {"M_City_Iron": city.mat_iron(), "M_City_Void": city.mat_flat("M_City_Void", (0.0025, 0.0025, 0.0025), 0.95, 0.0, 0.1)}
    for m in made.values():
        flagged(m)
    meshes(("SM_City_Markings", "SM_City_Gully"), made)


GHOST = "/Game/TheDrop/City/Textures/T_City_GhostHouse_"
GABLE = (-507.0, 1400.0, 1200.0, 1000.0)                      # the gable of SM_City_ShopRow3: its x, where it starts at the street, metres of picture across and up, cm
GHOST_HLSL = r"""
// the picture hangs in the world, not on the sheet's own UVs; tangent-space normals turned into the wall's: the wall looks towards -x
float2 uv = float2((P.y - %.1f) / %.1f, 1.0 - P.z / %.1f);
float4 c = Texture2DSample(BC, BCSampler, uv);
float3 n = Texture2DSample(NM, NMSampler, uv).rgb * 2.0 - 1.0;
n.z = sqrt(saturate(1.0 - dot(n.xy, n.xy)));
OutN = normalize(float3(-n.z, n.x, -n.y));
OutRough = Texture2DSample(ORM, ORMSampler, uv).g;
OutMask = c.a - InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8) * 0.92 + 0.46;      // soft stains by dither, 0.5 is the edge
return c.rgb;
""" % (GABLE[1], GABLE[2], GABLE[3])


def ghost():
    src = os.path.join(city.ROOT, "export", "city", "ghost")
    tex = {}
    for kind, comp, srgb in (("BC", "TC_BC7", True), ("N", "TC_NORMALMAP", False), ("ORM", "TC_MASKS", False)):
        path, name = GHOST + kind, "T_City_GhostHouse_" + kind
        png = os.path.join(src, name + ".png")
        stamp = "%d:%d" % (os.stat(png).st_size, int(os.stat(png).st_mtime))
        if not (eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp):
            task = unreal.AssetImportTask()
            for k, v in (("filename", png), ("destination_path", GHOST.rsplit("/", 1)[0]), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
                task.set_editor_property(k, v)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            t = eal.load_asset(path)
            for k, v in (("srgb", srgb), ("compression_settings", getattr(unreal.TextureCompressionSettings, comp)), ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)):
                t.set_editor_property(k, v)
            eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
            eal.save_loaded_asset(t, False)
        tex[kind] = eal.load_asset(path)
    m = city.new_material("M_City_GhostHouse")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("tangent_space_normal", False)
    F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    c = city.custom(m, GHOST_HLSL, "TD ghost house", ("P", "BC", "NM", "ORM"), ("OutRough", "OutMask", "OutN"), -600, 0)
    outs = list(c.get_editor_property("additional_outputs"))
    outs[2].set_editor_property("output_type", F3)
    c.set_editor_property("additional_outputs", outs)
    ST = unreal.MaterialSamplerType
    city.link(city.ex(m, unreal.MaterialExpressionWorldPosition, -900, 0), c, "P")
    for i, (pin, kind, st) in enumerate((("BC", "BC", ST.SAMPLERTYPE_COLOR), ("NM", "N", ST.SAMPLERTYPE_NORMAL), ("ORM", "ORM", ST.SAMPLERTYPE_MASKS))):
        city.link(city.ex(m, unreal.MaterialExpressionTextureObject, -900, 150 + 200 * i, texture=tex[kind], sampler_type=st), c, pin)
    dry = city.ex(m, unreal.MaterialExpressionMultiply, -350, 150, const_b=1.0)
    city.link(c, dry, "A", "OutRough")
    base, rough = city.wet_stage(m, c, dry, 0.8, False)
    mel.connect_material_property(c, "OutMask", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_property(c, "OutN", unreal.MaterialProperty.MP_NORMAL)
    city.finish(m, base, rough, rough_out="OutRough" if rough is base else "")
    log("M_City_GhostHouse: %d pixel instructions" % mel.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level("/Game/TheDrop/Maps/L_HalloranCourt"):
        raise RuntimeError("could not load the level")
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "City_GhostHouse":
            eas.destroy_actor(a)
    a = eas.spawn_actor_from_object(eal.load_asset("/Engine/BasicShapes/Plane"), unreal.Vector(GABLE[0] - 1.2, GABLE[1] + GABLE[2] / 2, GABLE[3] / 2), unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))
    a.set_actor_label("City_GhostHouse")
    a.set_folder_path("City")
    a.set_actor_scale3d(unreal.Vector(GABLE[3] / 100.0, GABLE[2] / 100.0, 1.0))
    k = a.static_mesh_component
    k.set_mobility(unreal.ComponentMobility.STATIC)
    k.set_material(0, m)
    k.set_collision_profile_name("NoCollision")
    k.set_editor_property("cast_shadow", False)
    up, out = a.get_actor_forward_vector(), a.get_actor_up_vector()
    log("City_GhostHouse: up %.2f %.2f %.2f, looks %.2f %.2f %.2f; saved %s" % (up.x, up.y, up.z, out.x, out.y, out.z, les.save_current_level()))


def panes():
    os.environ["TD_GLASS_NO_RUN"] = "1"
    import td_ue_glass_place
    td_ue_glass_place.make_window_glass()
    log("M_TD_WindowGlass made again")


# roughness of the plain-coloured materials that td_ue_city_signals.py, td_ue_city_busstops.py and td_ue_city.py make: used paint and plastic are dull
DULL = {"M_City_SignalPole": 0.64, "M_City_SignalBody": 0.58, "M_City_SignalBorder": 0.56, "M_City_ShelterSteel": 0.60, "M_City_SignWhite": 0.58, "M_City_SignRed": 0.58,
        "M_City_SignBlack": 0.58, "M_City_Beacon": 0.42, "M_City_Galv": 0.58, "M_City_Crane": 0.62, "M_City_BinGold": 0.60}


def dull():
    """Sets those numbers in the assets as they are; no mesh and no level is touched."""
    for name, r in DULL.items():
        path = "/Game/TheDrop/City/Materials/" + name
        m = eal.load_asset(path) if eal.does_asset_exist(path) else None
        e = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_ROUGHNESS) if m else None
        if not isinstance(e, unreal.MaterialExpressionConstant):
            unreal.log_warning("%s %s: its roughness is no plain number (%s), left alone" % (TAG, name, type(e).__name__))
            continue
        old = e.get_editor_property("r")
        if abs(old - r) > 0.004:
            e.set_editor_property("r", r)
            mel.recompile_material(m)
            eal.save_loaded_asset(m, False)
            log("%s: roughness %.2f, was %.2f" % (name, r, old))


STEPS = {"dull": dull, "cars": cars, "iron": iron, "cabinet": cabinet, "site": site, "road": road, "panes": panes, "ghost": ghost}


def main():
    want = [s for s in os.environ.get("TD_STREET_ONLY", "").split(",") if s] or [s for s in STEPS if s != "ghost"]
    for s in want:
        STEPS[s]()
    log("done: " + ", ".join(want))


if not os.environ.get("TD_STREET_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
