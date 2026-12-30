"""THE DROP - a small stage by daylight, to look at the people of chapter three in the game itself: /Game/TheDrop/Dev/L_Dev_Cast. Lena stands (0, 0) and sits (0, 250); Theo sits at a wall (0, 500),
hangs on a rope (0, 800), lies (0, 1150) and stands on crutches (0, 1500); the man on the rope hangs at (0, -300);
Hana Lee stands (0, -600), sits (0, -900) and speaks into her microphone (0, -1200). They all look along -X, and the sun stands high to their right. Nothing in it belongs to a mission.

  q.ue("unreal/Python/td_ue_cast_stage.py", tag="[TD stage]", who="cast", level=True, timeout=600)
  q.views([("lena_face", (-64.6, -7.1, 89.8, 2.8, 14.0, 0))], who="cast", level="/Game/TheDrop/Dev/L_Dev_Cast")      the eye is 64 cm above the z that is given here
"""
import os
import traceback

import unreal

LEVEL, WHO, BUILT = "/Game/TheDrop/Dev/L_Dev_Cast", "/Game/TheDrop/Characters/", "/Game/TheDrop/Characters/MetaHumans/Built/"
eas, eal = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
CUBE, ROD = eal.load_asset("/Engine/BasicShapes/Cube"), eal.load_asset("/Engine/BasicShapes/Cylinder")


def log(m):
    unreal.log("[TD stage] " + str(m))


def put(cls, loc, yaw=0.0, pitch=0.0, label=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    if label:
        a.set_actor_label(label)
    return a


def box(loc, size, mat, mesh=None):
    a = put(unreal.StaticMeshActor, loc)
    a.static_mesh_component.set_static_mesh(mesh or CUBE)
    a.static_mesh_component.set_material(0, mat)
    a.set_actor_scale3d(unreal.Vector(*[s / 100.0 for s in size]))
    return a


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            log("%s: %s" % (k, str(e)[:140]))


def one(label, at, human, kit, idle, helmet=None, hide=(), sits=False, **kw):
    """Somebody in the clothes and the loop that are asked for, if they are there."""
    bp = BUILT + "%s/BP_%s" % (human, human)
    kit = kit if kit.startswith("/") else WHO + kit
    if not (eal.does_asset_exist(bp) and eal.does_asset_exist(kit) and eal.does_asset_exist(WHO + idle)):
        log("%s is not there yet" % label)
        return None
    p = put(unreal.TDPerson, (at[0], at[1], at[2] + (62.0 if sits else 90.0)), 180.0, label=label)
    props(p, human=unreal.load_object(None, "%s.BP_%s_C" % (bp, human)), kit=eal.load_asset(kit), idle=eal.load_asset(WHO + idle), helmet=eal.load_asset(WHO + helmet) if helmet else None,
          hidden_under_helmet=[unreal.Name(n) for n in hide], person_name=label, sits=sits, faces_player=False, **kw)
    return p


def on_air(kit):
    """Hana Lee's kit with the microphone instead of the cup, for this stage only: in the missions the actor exchanges the materials of those slots."""
    path, wears = "/Game/TheDrop/Dev/SKM_Dev_HanaMic", {"M_Hana_Cup": "M_Hana_Nothing", "M_Hana_Mic": "MI_Hana_Things", "M_Hana_MicSign": "MI_Hana_Sign"}
    if not eal.does_asset_exist(WHO + kit):
        return kit
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = eal.duplicate_asset(WHO + kit, path)
    slots = m.get_editor_property("materials")
    for i in range(len(slots)):
        k = slots[i]
        n = str(k.get_editor_property("material_slot_name"))
        if n in wears:
            k.set_editor_property("material_interface", eal.load_asset(WHO + "Hana/Kit/" + wears[n]))
            slots[i] = k
    m.set_editor_property("materials", slots)
    eal.save_loaded_asset(m, False)
    return path


try:
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)
    dull, dark, rope = [eal.load_asset("/Game/TheDrop/Dev/" + n) for n in ("M_Dev_Floor", "M_Dev_Wall", "M_Dev_Book")]
    box((0, 500, -10), (4000, 4000, 20), dull)
    put(unreal.PlayerStart, (-700, 0, 100))
    sun = put(unreal.DirectionalLight, (0, 0, 500), yaw=-60.0, pitch=-35.0).get_component_by_class(unreal.DirectionalLightComponent)
    sun.set_mobility(unreal.ComponentMobility.MOVABLE)
    props(sun, intensity=7.0, light_color=unreal.Color(r=255, g=246, b=236, a=255), light_source_angle=0.6, atmosphere_sun_light=True)
    put(unreal.SkyAtmosphere, (0, 0, 0))
    sky = put(unreal.SkyLight, (0, 0, 300)).get_component_by_class(unreal.SkyLightComponent)
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    props(sky, real_time_capture=True, intensity=1.0)
    cave, theo = "Theo/Kit/SKM_TheoCave_Kit", "Theo/Kit/AS_TD_Theo_"
    hat = dict(helmet="Theo/Kit/SM_TheoCave_Helmet", hide=("Hair",))
    one("Lena stands", (0, 0, 0), "Lena", "Lena/Kit/SKM_Lena_Kit", "Lena/Kit/AS_TD_Lena_Idle")
    one("Lena sits", (0, 250, 0), "Lena", "Lena/Kit/SKM_Lena_Kit", "Lena/Kit/AS_TD_Lena_Sit", sits=True)
    box((8, 250, 20), (40, 40, 40), dark)
    one("Theo sits", (0, 500, 0), "Theo", cave, theo + "SitWall", sits=True, **hat)
    box((34, 500, 100), (10, 260, 200), dark)
    one("Theo hangs", (0, 800, 40), "Theo", cave, theo + "Hang", **hat)
    box((-26, 800, 40 + 108 + 150), (1.1, 1.1, 300), rope, ROD)
    one("Theo lies", (0, 1150, 0), "Theo", cave, theo + "Lie", **hat)
    one("Theo on crutches", (0, 1500, 0), "Theo", cave, theo + "Crutches", **hat)
    one("Rigger", (0, -300, 40), "Rigger", "Rigger/Kit/SKM_Rigger_Kit", "Rigger/Kit/AS_TD_Rigger_Hang", hat=eal.load_asset(WHO + "Eli/Kit/SM_Eli_Helmet"),
        hat_of=eal.load_asset(BUILT + "Eli/Face/SKM_MHC_Eli_FaceMesh"), hat_size=1.0)
    box((-19.6, -300, 40 + 119 + 150), (1.1, 1.1, 300), rope, ROD)
    red = "Hana/Kit/SKM_Hana_Kit"
    one("Hana stands", (0, -600, 0), "Hana", red, "Hana/Kit/AS_TD_Hana_Idle")
    one("Hana sits", (0, -900, 0), "Hana", red, "Hana/Kit/AS_TD_Hana_Sit", sits=True)
    box((8, -900, 22.5), (40, 40, 45), dark)
    one("Hana speaks", (0, -1200, 0), "Hana", on_air(red), "Hana/Kit/AS_TD_Hana_Mic")
    log("saved %s, %d actors" % (les.save_current_level(), len(eas.get_all_level_actors())))
except Exception:
    unreal.log_error("[TD stage] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
