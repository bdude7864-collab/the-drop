"""THE DROP - a small dark stage to look at one of our people on, in the game itself: /Game/TheDrop/Dev/L_Dev_People. Mr Okafor stands, sits on two milk crates with his book,
and walks up and down; beside him stand his clothes alone, at rest (y 650), in four moments of the walk (850 to 1180) and frightened (1350), with the torch in the fist; on a crate at y 1600 lies Joyce's glove.
Nothing in it belongs to a mission.

  q.ue("unreal/Python/td_ue_people_stage.py", tag="[TD stage]", who="people", level=True, timeout=600)
  q.views([("okafor_face", (-60, 0, 152, 0, 0, 0))], who="people", level="/Game/TheDrop/Dev/L_Dev_People", before=["TD_Lamp white"])

He stands at 0, 0 and looks along -X; the seat is at 0, 300, the walk goes from 0, -250 to 0, -650 and back. TD_LIT=1 adds a soft even light.
"""
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_people as people  # noqa: E402

LEVEL = "/Game/TheDrop/Dev/L_Dev_People"
SHOP = "/Game/TheDrop/Props/Shop/"
eas, eal = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
CUBE = eal.load_asset("/Engine/BasicShapes/Cube")


def log(m):
    unreal.log("[TD stage] " + str(m))


def put(cls, loc, yaw=0.0, pitch=0.0, label=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    if label:
        a.set_actor_label(label)
    return a


def paint(name, colour, rough):
    """A dull plain material: the stage must not lend its colour to anybody."""
    folder = "/Game/TheDrop/Dev"
    if eal.does_asset_exist(folder + "/" + name):
        return eal.load_asset(folder + "/" + name)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    lib = unreal.MaterialEditingLibrary
    c = lib.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(*colour, 1.0))
    r = lib.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200)
    r.set_editor_property("r", rough)
    lib.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    lib.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def box(loc, size, mat, yaw=0.0, roll=0.0, pitch=0.0):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    a.static_mesh_component.set_static_mesh(CUBE)
    a.static_mesh_component.set_material(0, mat)
    a.set_actor_scale3d(unreal.Vector(*[s / 100.0 for s in size]))
    return a


def him(at, yaw, sits, way=None, label=""):
    p = put(unreal.TDPerson, (at[0], at[1], at[2] + (62.0 if sits else 90.0)), yaw, label=label)
    for k, v in dict(people.okafor(sits), person_name="Mr Okafor", sits=sits, faces_player=False).items():
        try:
            p.set_editor_property(k, v)
        except Exception as e:  # noqa
            log("%s: %s" % (k, str(e)[:120]))
    if way:
        stops = []
        for x, y, wait in way:
            s = unreal.TDPersonStop()
            s.set_editor_property("at", unreal.Vector2D(x, y))
            s.set_editor_property("wait", wait)
            stops.append(s)
        p.set_editor_property("way", stops)
        p.set_editor_property("pace", 75.0)
    return p


def frozen(at, clip, second, moving=False):
    """Only his clothes and hands, in one moment of a loop, with the torch on the bone hand_r where the game puts it."""
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(*at), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset("/Game/TheDrop/Characters/Okafor/Kit/SKM_Okafor_Kit"))
    c.override_animation_data(eal.load_asset(clip), True, moving, second, 1.0 if moving else 0.0)
    where = os.path.join(people.ROOT, "review", "q", "okafor_torch.json")
    if os.path.exists(where) and eal.does_asset_exist(SHOP + "SM_Okafor_Torch"):
        h = json.load(open(where, encoding="utf-8"))
        t = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator())
        k = t.static_mesh_component
        k.set_mobility(unreal.ComponentMobility.MOVABLE)
        k.set_static_mesh(eal.load_asset(SHOP + "SM_Okafor_Torch"))
        k.set_collision_profile_name("NoCollision")
        rule = unreal.AttachmentRule.SNAP_TO_TARGET
        t.attach_to_component(c, "hand_r", rule, rule, rule, False)
        p, y, r = h["pitch_yaw_roll"]
        t.set_actor_relative_location(unreal.Vector(*h["location"]), False, False)
        t.set_actor_relative_rotation(unreal.Rotator(roll=r, pitch=p, yaw=y), False, False)
    return a


try:
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)
    dull, dark, blue, red = paint("M_Dev_Floor", (0.10, 0.10, 0.098), 0.85), paint("M_Dev_Wall", (0.055, 0.055, 0.056), 0.9), paint("M_Dev_Crate", (0.02, 0.05, 0.14), 0.6), paint("M_Dev_Book", (0.09, 0.02, 0.02), 0.7)
    box((0, 0, -10), (3000, 3000, 20), dull)
    box((420, 0, 200), (20, 2400, 440), dark)
    put(unreal.PlayerStart, (-600, 0, 100))
    for loc, cd, col, r in (((-250, -300, 420), 5.0, (170, 190, 255), 60.0), ((250, 420, 380), 3.0, (255, 214, 170), 60.0)):
        c = put(unreal.PointLight, loc).get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", cd * (12.0 if os.environ.get("TD_LIT") == "1" else 1.0)), ("light_color", unreal.Color(r=col[0], g=col[1], b=col[2], a=255)), ("attenuation_radius", 2500.0), ("source_radius", r)):
            c.set_editor_property(k, v)
    pp = put(unreal.PostProcessVolume, (0, 0, 100))
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (("auto_exposure_bias", -0.6), ("auto_exposure_low_percent", 60.0), ("auto_exposure_high_percent", 96.0)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)
    him((0, 0, 0), 180.0, False, label="Stands")
    s = him((0, 300, 0), 180.0, True, label="Sits")
    him((0, -250, 0), -90.0, False, [(0, -650, 0.0), (0, -250, 0.0)], label="Walks")
    for z in (16.5, 49.5):
        box((3, 300, z), (34, 34, 32.6), blue)
    b = [float(x) for x in os.environ.get("TD_BOOK", "").split(",") if x]            # where the book lies in his own space: x ahead, y to his right, z up, degrees it leans
    if b:
        a = box((-b[0], 300 - b[1], b[2]), (30.0, 21.5, 3.2), red, 180.0, 0.0, b[3])
    KIT = "/Game/TheDrop/Characters/Okafor/Kit/AS_TD_Okafor_"
    frozen((0, 650, 0), KIT + "Idle", 0.4)
    for i in range(4):                                            # the left foot comes down, he stands on it, the right one comes down, he stands on that
        frozen((0, 850 + 110 * i, 0), KIT + "Walk", 1.174 + 0.4 * i)
    frozen((0, 1350, 0), KIT + "Scared", 5.0)
    if eal.does_asset_exist(SHOP + "SM_Joyce_Glove"):                # the glove from the box, on a crate of its own
        box((0, 1600, 16.5), (34, 34, 32.6), dull)
        g = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 1600, 33), unreal.Rotator(roll=0.0, pitch=0.0, yaw=70.0))
        g.static_mesh_component.set_static_mesh(eal.load_asset(SHOP + "SM_Joyce_Glove"))
    log("saved %s, %d actors" % (les.save_current_level(), len(eas.get_all_level_actors())))
except Exception:
    unreal.log_error("[TD stage] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
