"""THE DROP - a hook for td_ue_look.py (TD_HOOK=td_ue_under23_look): asks for the textures of the old street and of Old Low Bank in full before each picture. The editor's captures do not tell the texture
streamer where they look from, so signs and boards came out blurred there; in the game they are sharp. The first picture of a run may still be blurred.

TD_DECAL=material:x,y,z,wide,high throws a decal there onto what stands behind it (it looks to +y), sizes in cm.

TD_SIDE=side_pad:x,y,z,lumens;side_rail:... stands a small lantern there for the views of these names, and puts the head lamp out for them: that is how pressed paper and scratched oak are read.

TD_HIDE=SM_One,SM_Two takes every piece with these meshes out of the pictures.

TD_DATA=mesh:first,second;... is the custom primitive data of every piece with that mesh (the number and the light of a tag, say).
"""
import os

import unreal

TEX = ("/Game/TheDrop/Props/Under23/Textures", "/Game/TheDrop/Props/Under24/Textures", "/Game/TheDrop/Props/Under25/Textures", "/Game/TheDrop/Props/Under26/Textures", "/Game/TheDrop/Props/River27/Textures",
       "/Game/TheDrop/Props/Pool28/Textures", "/Game/TheDrop/Props/Crypt31/Textures", "/Game/TheDrop/Props/Night32/Textures", "/Game/TheDrop/Props/Cabin33/Textures",
       "/Game/TheDrop/Props/Story37/Textures", "/Game/TheDrop/Props/Supplies41/Textures", "/Game/TheDrop/Environment/Hole/Textures", "/Game/TheDrop/Props/Lake43/Textures", "/Game/TheDrop/Props/Up45/Textures", "/Game/TheDrop/Props/Day46/Textures")
S = {"lantern": None}
SIDE = {v.split(":")[0]: [float(k) for k in v.split(":")[1].split(",")] for v in os.environ.get("TD_SIDE", "").split(";") if v}


def textures():
    n = 0
    for path in [a for d in TEX if unreal.EditorAssetLibrary.does_directory_exist(d) for a in unreal.EditorAssetLibrary.list_assets(d, recursive=True)]:
        t = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(t, unreal.Texture2D):
            t.set_force_mip_levels_to_be_resident(120.0, 0)
            n += 1
    return n


def lights(view):
    side = view in SIDE
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.SpotLight):
            c = a.get_component_by_class(unreal.SpotLightComponent)
            if abs(c.get_editor_property("intensity") - 420.0) < 0.5 and abs(c.get_editor_property("inner_cone_angle") - 9.0) < 0.1:      # the head lamp of td_ue_look.py
                c.set_visibility(not side)
    if side and S["lantern"] is None:
        S["lantern"] = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        c = S["lantern"].get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k, v in (("intensity_units", unreal.LightUnits.LUMENS), ("attenuation_radius", 1900.0), ("source_radius", 4.0), ("use_temperature", True), ("temperature", 3000.0)):
            c.set_editor_property(k, v)
    if S["lantern"] is not None:
        c = S["lantern"].get_component_by_class(unreal.PointLightComponent)
        c.set_visibility(side)
        if side:
            S["lantern"].set_actor_location(unreal.Vector(*SIDE[view][:3]), False, False)
            c.set_editor_property("intensity", SIDE[view][3])


def decal():
    name, at = os.environ["TD_DECAL"].split(":")
    x, y, z, wide, high = [float(k) for k in at.split(",")]
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0.0, -1.0, 0.0), unreal.Vector(0.0, 0.0, 1.0)), False)
    a.decal.set_editor_property("decal_material", unreal.EditorAssetLibrary.load_asset(name))
    a.decal.set_editor_property("decal_size", unreal.Vector(16.0, wide / 2, high / 2))


def data():
    want = {v.split(":")[0]: [float(k) for k in v.split(":")[1].split(",")] for v in os.environ["TD_DATA"].split(";") if v}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            for i, v in enumerate(want.get(m.get_name(), ()) if m else ()):
                c.set_custom_primitive_data_float(i, v)


def hide():
    out, n = os.environ["TD_HIDE"].split(","), 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m and m.get_name() in out:
                c.set_visibility(False)
                n += 1
    unreal.log("[TD look] %d pieces hidden" % n)


def before(view):
    if os.environ.get("TD_HIDE") and not S.get("hide"):
        S["hide"] = True
        hide()
    if os.environ.get("TD_DATA") and not S.get("data"):
        S["data"] = True
        data()
    if os.environ.get("TD_DECAL") and not S.get("decal"):
        S["decal"] = True
        decal()
    n = textures()
    if SIDE:
        lights(view)
    unreal.log("[TD look] %s: %d textures asked for in full" % (view, n))
