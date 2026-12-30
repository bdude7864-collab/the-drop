"""THE DROP - Layer 2's camps with their aged, baked kit, in Unreal (after blender/td_fire_bake.py -- looters).

  q.ue("unreal/Python/td_ue_l2_camp.py", tag="[TD l2 camp]", who="...", env={"TD_L2_CAMP": "assets"}, level=False)
  q.ue("unreal/Python/td_ue_l2_camp.py", tag="[TD l2 camp]", who="...", env={"TD_L2_CAMP": "level"})        (both without TD_L2_CAMP)

  assets   export/fire/T_Fire_{L2Kit,CrewKit}_* and the meshes of TD_Fire_looters.json, each over the plain one of the same name:
             SM_L2_*         /Game/TheDrop/Environment/L2        the looters' camp on Dalton Street
             SM_TD_Camp_*    /Game/TheDrop/Props/Camp            the crew's camp (Camp/TDCamp, Inventory/TDWorkbenchActor)
             SM_TD_Radio_*   /Game/TheDrop/Props/Radio           the relay and the rim base (Radio/TDRadioStations)
           Lamps keep their old slots and materials: M_L2_LED, M_TD_Camp_Glass, M_TD_Radio_Lens.
  level    adds to L_L2_DaltonStreet what people leave round themselves (tag TD_L2_CampKit; a new run replaces it) and turns the first
           chair towards the stove. Run it again after td_ue_dalton.py, which rebuilds the level's own props.
"""
import json
import math
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_UE_FIRE_NO_RUN"] = "1"
import td_ue_fire_engine as F  # noqa: E402

TAG = "[TD l2 camp]"
F.TAG = TAG
ROOT, SRC = F.ROOT, F.SRC
L2 = "/Game/TheDrop/Environment/L2"
LEVEL = "/Game/TheDrop/Maps/L_L2_DaltonStreet"
LAYOUT = os.path.join(ROOT, "export", "L2", "TD_L2_Dalton_layout.json")
FOLDERS = {"SM_L2_": L2, "SM_TD_Camp_": "/Game/TheDrop/Props/Camp", "SM_TD_Radio_": "/Game/TheDrop/Props/Radio"}
LAMPS = {"M_L2_LED": L2 + "/Materials/M_L2_LED", "M_TD_Camp_Glass": "/Game/TheDrop/Props/Camp/Materials/M_TD_Camp_Glass", "M_TD_Radio_Lens": "/Game/TheDrop/Props/Radio/Materials/M_TD_Radio_Lens"}
MARK = "TD_L2_CampKit"
# in the block's own frame (blender/td_l2_dalton.py: metres, x east along Dalton Street, y north, z 0 on the road): mesh, x, y, yaw
THINGS = [
    ("SM_L2_GroundSheet", 20.45, 9.95, 6.0),
    ("SM_L2_Kitchen", 20.10, 9.72, 24.0),           # within reach of both chairs
    ("SM_L2_Bedroll", 17.45, 9.35, 86.0),           # against the shop's wall, head to the south
    ("SM_L2_Haul", 22.15, 8.10, -28.0),             # between the holdall and the generator, ready to go up
    ("SM_L2_JerryCan", 23.62, 7.62, 40.0),
]
TURN = {"Chair_1": (19.55, 10.62, -48.0), "Chair_2": (21.25, 11.05, 222.0)}
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def log(m):
    unreal.log("%s %s" % (TAG, m))


def assets():
    with open(os.path.join(SRC, "TD_Fire_looters.json")) as f:
        man = json.load(f)
    sets = {"L2Kit": (0.7, 0.4), "CrewKit": (0.8, 0.5)}
    F.textures(list(sets))
    worn = eal.load_asset(F.MAT_DIR + "/M_Fire_Worn")
    for s, (det, wet) in sets.items():
        mi = F.instance("M_Fire_" + s, worn)
        for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
            mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_%s_%s" % (s, t)))
        for p, v in (("TreadAmt", 0.0), ("DetailAmt", det), ("WetAmt", wet)):
            mel.set_material_instance_scalar_parameter_value(mi, p, v)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    for head, folder in FOLDERS.items():
        F.DIRS["looters"] = folder
        part = dict(man, meshes={k: v for k, v in man["meshes"].items() if k.startswith(head)})
        F.meshes("looters", part)
        for name in part["meshes"]:
            m = eal.load_asset(folder + "/" + name)
            if m is None:
                continue
            for i, s in enumerate(m.get_editor_property("static_materials")):
                slot = str(s.get_editor_property("material_slot_name"))
                if slot in LAMPS and eal.does_asset_exist(LAMPS[slot]):
                    m.set_material(i, eal.load_asset(LAMPS[slot]))
                    eal.save_loaded_asset(m, False)
    log("assets are in")


def level():
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    actors = eas.get_all_level_actors()
    old = [a for a in actors if MARK in [str(t) for t in a.tags]]
    if old:
        eas.destroy_actors(old)
    with open(LAYOUT) as f:
        lay = json.load(f)
    shop = next(c for c in lay["city"] if c["mesh"] == "SM_City_ShopCorner")          # it stands at x 10.5, y 5.65, z 0.12 of the block's frame
    q = shop["quat"]
    block = unreal.Transform(location=unreal.Vector(*shop["loc_cm"]), rotation=unreal.Quat(*q).rotator(), scale=unreal.Vector(1.0, 1.0, 1.0))

    def at(x, y, yaw, z=0.0):
        here = unreal.Transform(location=unreal.Vector(100.0 * (x - 10.5), -100.0 * (y - 5.65), 100.0 * (z - 0.12)), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-yaw), scale=unreal.Vector(1.0, 1.0, 1.0))
        return unreal.MathLibrary.compose_transforms(here, block)
    n = 0
    for mesh, x, y, yaw in THINGS:
        m = eal.load_asset(L2 + "/" + mesh)
        if m is None:
            unreal.log_warning("%s %s is not imported" % (TAG, mesh))
            continue
        t = at(x, y, yaw)
        a = eas.spawn_actor_from_object(m, t.translation, t.rotation.rotator())
        a.set_actor_label(mesh[6:] + "_Camp")
        a.set_folder_path("L2/Camp")
        a.set_editor_property("tags", [unreal.Name(MARK)])
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if mesh in ("SM_L2_GroundSheet", "SM_L2_Kitchen", "SM_L2_Bedroll"):
            c.set_collision_profile_name("NoCollision")
        n += 1
    turned = 0
    for a in actors:
        k = a.get_actor_label() if a not in old else ""
        if k in TURN:
            t = at(*TURN[k])
            a.set_actor_transform(t, False, True)
            turned += 1
    log("%d things put down, %d chairs turned, saved %s" % (n, turned, les.save_current_level()))


if not os.environ.get("TD_L2_CAMP_NO_RUN"):
    try:
        what = os.environ.get("TD_L2_CAMP", "assets,level").split(",")
        if "assets" in what:
            assets()
        if "level" in what:
            level()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
