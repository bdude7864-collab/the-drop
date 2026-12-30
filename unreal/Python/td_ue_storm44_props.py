"""THE DROP - mission 4.4 "Storm": the telephone on the wall, a sleeping bag in its sack, a first aid pouch, batteries in a freezer bag.

  q.ue("unreal/Python/td_ue_storm44_props.py", tag="[TD storm44 props]", who="lead")

From export/storm44 (blender/storm44/td_storm44_props.py) into Props/Storm44. SM_Storm44_Phone: the origin is the middle of its back, it faces +x. SM_Storm44_SleepingBag, _Aid, _Batteries stand on z 0.
Slots: Set (MI_Storm44_Set), Bag (MI_Storm44_Bag, the clear film, an instance of M_Lake43_Plastic: Dense).
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_lake43_props as L  # noqa: E402  the clear plastic
import td_ue_sump42_dive as W  # noqa: E402  the tools

eal = unreal.EditorAssetLibrary
LEVEL = "/Game/TheDrop/Dev/L_Dev_Storm44"


def aim(to):
    W.TAG = "[TD storm44 props]"
    W.SRC, W.DEST = os.path.join(W.ROOT, "export", to.lower()), "/Game/TheDrop/Props/" + to
    W.MATS, W.TEX = W.DEST + "/Materials", W.DEST + "/Textures"


def main():
    aim("Storm44")
    tx = W.three(W.TEX, W.SRC, "T_Storm44_Set", up=True)
    clear = eal.load_asset("/Game/TheDrop/Props/Lake43/Materials/M_Lake43_Plastic")
    if clear is None:
        aim("Lake43")
        clear = L.plastic(W.have(W.TEX, "T_Lake43_Box"))
        aim("Storm44")
    mats = {"Set": W.instance(W.MATS, "MI_Storm44_Set", eal.load_asset(W.HARD), tx), "Bag": W.instance(W.MATS, "MI_Storm44_Bag", clear, tx, {"Dense": 1.0})}
    for n in ("Phone", "SleepingBag", "Aid", "Batteries"):
        W.thing("SM_Storm44_" + n, mats, n != "Batteries")
    if os.environ.get("TD_STAGE") == "1":
        stage()
    W.log("done")


def stage():
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)

    def put(cls, at, rot=(0, 0, 0)):
        return eas.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))

    def lay(path, at, rot=(0, 0, 0), scale=None, mat=None):
        a = put(unreal.StaticMeshActor, at, rot)
        a.static_mesh_component.set_static_mesh(eal.load_asset(path))
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if scale:
            a.set_actor_scale3d(unreal.Vector(*scale))
        if mat:
            a.static_mesh_component.set_material(0, eal.load_asset(mat))
        return a

    def lamp(at, rot, cd):
        c = put(unreal.SpotLight, at, rot).get_component_by_class(unreal.SpotLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        W.props(c, intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, outer_cone_angle=40.0, inner_cone_angle=6.0, attenuation_radius=600.0, source_radius=1.2, light_color=unreal.Color(r=255, g=244, b=226, a=255))
    put(unreal.PlayerStart, (-300, 0, 120))
    k = put(unreal.SkyLight, (0, 0, 500)).get_component_by_class(unreal.SkyLightComponent)
    k.set_mobility(unreal.ComponentMobility.MOVABLE)
    W.props(k, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=eal.load_asset("/Engine/EngineResources/GrayTextureCube") or eal.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"), intensity=0.08)
    floor = "/Game/TheDrop/Dev/M_Dev_Floor"
    lay("/Engine/BasicShapes/Cube", (0, 300, -10), scale=(40, 60, 0.2), mat=floor)
    # everything looks at him: he stands at x -80 and looks along +x, so their fronts are turned to -x
    lay("/Engine/BasicShapes/Cube", (10, 0, 150), scale=(0.2, 2, 3), mat=floor)
    lay(W.DEST + "/SM_Storm44_Phone", (0, 0, 150), (0, 180, 0))
    lamp((-84, 6, 172), (-14, -3, 0), 22.0)
    for i, n in enumerate(("SleepingBag", "Aid", "Batteries")):
        y = 200.0 * (i + 1)
        lay("/Engine/BasicShapes/Cube", (0, y, 40), scale=(0.8, 1.2, 0.8), mat=floor)
        lay(W.DEST + "/SM_Storm44_" + n, (0, y, 80), (0, 160 if n != "Batteries" else -8, 0))
        lamp((-66, y + 5, 146), (-42, -4, 0), 16.0)
    W.log("stage saved %s" % les.save_current_level())


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
