"""THE DROP - a stage by daylight for the loops of 4.5 and 4.3: /Game/TheDrop/Dev/L_Dev_Up45. Everybody 3 m from the next along +y, looking along +x. Called by td_ue_up45_loops.py with TD_STAGE=1.
Plain actors: each mesh plays its loop by itself, the head's mesh hangs on the head bone as it is at rest."""
import math

import unreal

eas, eal = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LEVEL, CHARS, BUILT = "/Game/TheDrop/Dev/L_Dev_Up45", "/Game/TheDrop/Characters/", "/Game/TheDrop/Characters/MetaHumans/Built/"
KIT = CHARS + "Lena/Kit/"
WHO = (("Climbs", "Lena", KIT + "SKM_Lena_Kit_Rope_Up", KIT + "AS_TD_Lena_Climbs", 150), ("Hangs", "Lena", KIT + "SKM_Lena_Kit_Rope", KIT + "AS_TD_Lena_Hangs", 60), ("Hoists", "Lena", KIT + "SKM_Lena_Kit_Rope", KIT + "AS_TD_Lena_Hoists", 60),
       ("HoldsOut", "Lena", KIT + "SKM_Lena_Kit_Rope", KIT + "AS_TD_Lena_HoldsOut", 0), ("Walk", "Lena", KIT + "SKM_Lena_Kit_Rope", KIT + "AS_TD_Lena_Walk", 0), ("Leans", "Ruiz", CHARS + "Ruiz/Kit/SKM_Ruiz_Kit", CHARS + "Ruiz/Kit/AS_TD_Ruiz_Leans", 0),
       ("Hauls", "Hale", CHARS + "Fire/Hale/SKM_Fire_Hale", CHARS + "Fire/Hale/AS_TD_Hale_Crew_Hauls", 0), ("Backs", "Lena", KIT + "SKM_Lena_Dive", CHARS + "Lena/Anims/A_Lena_Backs", 120), ("Hugs", "Lena", KIT + "SKM_Lena_Dive", CHARS + "Lena/Anims/A_Lena_Hugs", 160),
       ("Holds", "Lena", KIT + "SKM_Lena_Dive", CHARS + "Lena/Anims/A_Lena_Holds", 160), ("Points", "Lena", KIT + "SKM_Lena_Dive", CHARS + "Lena/Anims/A_Lena_Points", 160))


def put(cls, loc, yaw=0.0, pitch=0.0, roll=0.0):
    return eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))


def body(mesh, loop, at):
    a = put(unreal.SkeletalMeshActor, at, -90.0)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset(mesh))
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    d = c.get_editor_property("animation_data")
    d.set_editor_property("anim_to_play", eal.load_asset(loop))
    d.set_editor_property("saved_looping", True)
    d.set_editor_property("saved_playing", True)
    c.set_editor_property("animation_data", d)
    c.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    return a


def face(who, on, at):
    path = BUILT + "%s/Face/SKM_MHC_%s_FaceMesh" % (who, who)
    if not eal.does_asset_exist(path):
        return
    snap = unreal.AttachmentRule.SNAP_TO_TARGET
    a = put(unreal.SkeletalMeshActor, at)
    f = a.skeletal_mesh_component
    f.set_skeletal_mesh_asset(eal.load_asset(path))
    f.set_editor_property("disable_post_process_blueprint", True)                        # it would look for a body to follow and find none
    i = f.get_socket_transform("head", unreal.RelativeTransformSpace.RTS_COMPONENT).inverse()
    a.attach_to_component(on.skeletal_mesh_component, "head", snap, snap, unreal.AttachmentRule.KEEP_WORLD, False)
    a.set_actor_relative_location(unreal.Vector(i.translation.x, i.translation.y, i.translation.z), False, False)
    a.set_actor_relative_rotation(i.rotation.rotator(), False, False)


def rod(a, b, thick, mat="/Game/TheDrop/Dev/M_Dev_Floor"):
    d = [q - p for p, q in zip(a, b)]
    long = math.sqrt(sum(v * v for v in d))
    r = put(unreal.StaticMeshActor, [(p + q) / 2 for p, q in zip(a, b)], yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.asin(d[2] / long)) - 90.0)
    c = r.static_mesh_component
    c.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cylinder"))
    c.set_material(0, eal.load_asset(mat))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    r.set_actor_scale3d(unreal.Vector(thick / 100.0, thick / 100.0, long / 100.0))


def build(log):
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)
    put(unreal.PlayerStart, (-300, 0, 120))
    sun = put(unreal.DirectionalLight, (0, 0, 500), yaw=-60.0, pitch=-38.0).get_component_by_class(unreal.DirectionalLightComponent)
    sun.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=6.0, light_color=unreal.Color(r=255, g=247, b=238, a=255), light_source_angle=0.8, atmosphere_sun_light=True).items():
        sun.set_editor_property(k, v)
    put(unreal.SkyAtmosphere, (0, 0, 0))
    sky = put(unreal.SkyLight, (0, 0, 600)).get_component_by_class(unreal.SkyLightComponent)
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.set_editor_property("real_time_capture", True)
    f = put(unreal.StaticMeshActor, (0, 1500, -10))
    f.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cube"))
    f.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
    f.set_actor_scale3d(unreal.Vector(30, 50, 0.2))
    for i, (n, who, kit, loop, z) in enumerate(WHO):
        if not (eal.does_asset_exist(kit) and eal.does_asset_exist(loop)):
            continue
        y = 300.0 * i
        face(who, body(kit, loop, (0, y, z)), (0, y, z))
        if n == "Climbs":
            rod((28, y, 5), (28, y, 560), 1.1)
        if n == "Hangs":
            rod((3.0, y, z + 108.5), (43.5, y, z + 198.0), 1.0)
            w = put(unreal.StaticMeshActor, (45 + 10, y, 150))
            w.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cube"))
            w.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
            w.set_actor_scale3d(unreal.Vector(0.2, 1.0, 3.0))
        if n == "Hugs":
            rod((31 + 0.0, y, 5), (31, y, 400), 40.6)
    log("stage saved %s" % les.save_current_level())
