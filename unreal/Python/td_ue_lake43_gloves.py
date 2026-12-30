"""THE DROP - mission 4.3: black neoprene gloves and the sleeves of a dry suit for the arms of the first person.

  q.ue("unreal/Python/td_ue_lake43_gloves.py", tag="[TD lake43 gloves]", who="lead")

From export/lake43 (blender/lake43/td_lake43_gloves.py) into Characters/Eli/Arms. The arms (SKM_EliArms) keep their mesh; under water their slots wear:
slot M_Eli_Gloves: MI_Dive_Glove; slot M_Eli_Sleeves: MI_Dive_Sleeve; slot M_Eli_Skin (the fingertips that look out of the right glove): MI_Dive_Tips. The slot M_Eli_Watch can stay as it is.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_sump42_dive as W  # noqa: E402  the tools

W.TAG = "[TD lake43 gloves]"
SRC, ARMS = os.path.join(W.ROOT, "export", "lake43"), "/Game/TheDrop/Characters/Eli/Arms"
eal = unreal.EditorAssetLibrary


def stage():
    """The arms in their new clothes, a lamp at the back of the right hand and one at its palm: /Game/TheDrop/Dev/L_Dev_Lake43, at y 1200."""
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    level = "/Game/TheDrop/Dev/L_Dev_Lake43"
    if not eal.does_asset_exist(level):
        return
    les.load_level(level)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("Gloves"):
            eas.destroy_actor(a)
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 1200, 0), unreal.Rotator())
    a.set_actor_label("Gloves_Arms")
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset(ARMS + "/SKM_EliArms"))
    wear = {"M_Eli_Gloves": "MI_Dive_Glove", "M_Eli_Sleeves": "MI_Dive_Sleeve", "M_Eli_Skin": "MI_Dive_Tips"}
    for i, n in enumerate(c.get_material_slot_names()):
        if str(n) in wear:
            c.set_material(i, eal.load_asset(ARMS + "/" + wear[str(n)]))
    for k, (at, rot) in enumerate((((-102, 1246, 134), (-28, -28)), ((-8, 1246, 88), (12, -153)))):
        b = eas.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(*at), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=0))
        b.set_actor_label("Gloves_Lamp%d" % k)
        q = b.get_component_by_class(unreal.SpotLightComponent)
        q.set_mobility(unreal.ComponentMobility.MOVABLE)
        W.props(q, intensity_units=unreal.LightUnits.CANDELAS, intensity=1.2, outer_cone_angle=34.0, inner_cone_angle=6.0, attenuation_radius=300.0, source_radius=1.2, light_color=unreal.Color(r=255, g=244, b=226, a=255))
    W.log("stage saved %s" % les.save_current_level())


def main():
    glove, sleeve = eal.load_asset(ARMS + "/M_Eli_Gloves"), eal.load_asset(ARMS + "/M_Eli_Sleeves")
    W.instance(ARMS, "MI_Dive_Glove", glove, W.three(ARMS, SRC, "T_Dive_Glove", person=True), {"Specular": 0.14})
    W.instance(ARMS, "MI_Dive_Tips", glove, W.three(ARMS, SRC, "T_Dive_Neo", person=True), {"Specular": 0.12})
    W.instance(ARMS, "MI_Dive_Sleeve", sleeve, W.three(ARMS, SRC, "T_Dive_Sleeve", person=True), {"Specular": 0.26, "DetailStrength": 0.15, "DetailTile": 4.0})
    s = eal.load_asset(ARMS + "/SKM_EliArms")
    W.log("slots of the arms: %s" % [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("materials")])
    if os.environ.get("TD_STAGE") == "1":
        stage()
    W.log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
