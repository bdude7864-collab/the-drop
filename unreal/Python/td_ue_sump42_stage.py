"""THE DROP - a stage by daylight to look at the divers of 4.2: /Game/TheDrop/Dev/L_Dev_Dive. She swims at (0, 0, 200), faces somebody at (0, 1500, 200), kneels at (0, -1500, 0), is in trouble at (0, 3000, 200) and
floats at (0, 4500, 200). Called by td_ue_sump42_dive.py with TD_STAGE=1. Plain actors: each mesh plays the loop by itself, the head's mesh hangs on the head bone as it is at rest."""
import unreal

eas, eal = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LEVEL, LENA, PROPS = "/Game/TheDrop/Dev/L_Dev_Dive", "/Game/TheDrop/Characters/Lena/", "/Game/TheDrop/Props/Sump42/SM_Sump42_"
FACE = "/Game/TheDrop/Characters/MetaHumans/Built/Lena/Face/SKM_MHC_Lena_FaceMesh"


def put(cls, loc, yaw=0.0, pitch=0.0):
    return eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def body(mesh, loop, at, yaw):
    a = put(unreal.SkeletalMeshActor, at, yaw - 90.0)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset(mesh))
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    d = c.get_editor_property("animation_data")
    d.set_editor_property("anim_to_play", eal.load_asset(LENA + "Anims/A_Lena_" + loop))
    d.set_editor_property("saved_looping", True)
    d.set_editor_property("saved_playing", True)
    c.set_editor_property("animation_data", d)
    c.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    return a


def diver(loop, at, yaw, log, bank=False, reel=False):
    k = body(LENA + "Kit/SKM_Lena_Dive", loop, at, yaw)
    for n in (("SKM_Lena_LoopDown",) if bank else ("SKM_Lena_Fins", "SKM_Lena_LoopIn")):
        body(LENA + "Kit/" + n, loop, at, yaw)
    c = k.skeletal_mesh_component
    snap = unreal.AttachmentRule.SNAP_TO_TARGET

    def hang(actor, bone, loc=None, rot=None):
        actor.attach_to_component(c, bone, snap, snap, unreal.AttachmentRule.KEEP_WORLD, False)
        if loc is not None:
            actor.set_actor_relative_location(unreal.Vector(*loc), False, False)
            actor.set_actor_relative_rotation(rot, False, False)
    for n in (("Dive_Helmet",) if bank else ("Dive_Helmet", "Dive_Mask")):
        a = put(unreal.StaticMeshActor, at)
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.static_mesh_component.set_static_mesh(eal.load_asset(PROPS + n))
        hang(a, "head")
    if eal.does_asset_exist(FACE):
        a = put(unreal.SkeletalMeshActor, at)
        f = a.skeletal_mesh_component
        f.set_skeletal_mesh_asset(eal.load_asset(FACE))
        f.set_editor_property("disable_post_process_blueprint", True)                    # it would look for a body to follow and find none
        t = f.get_socket_transform("head", unreal.RelativeTransformSpace.RTS_COMPONENT)
        i = t.inverse()
        hang(a, "head", (i.translation.x, i.translation.y, i.translation.z), i.rotation.rotator())
        log("her head at rest: %s, %s" % (t.translation, t.rotation.rotator()))
    else:
        log("no face at " + FACE)
    if reel:
        for path, bone, loc, rot in reel:
            a = put(unreal.StaticMeshActor, at)
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            a.static_mesh_component.set_static_mesh(eal.load_asset(path))
            hang(a, bone, loc, unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))


def build(log, things=()):
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)
    put(unreal.PlayerStart, (-700, 0, 200))
    sun = put(unreal.DirectionalLight, (0, 0, 500), yaw=-150.0, pitch=-38.0).get_component_by_class(unreal.DirectionalLightComponent)
    sun.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=6.0, light_color=unreal.Color(r=255, g=247, b=238, a=255), light_source_angle=0.8, atmosphere_sun_light=True).items():
        sun.set_editor_property(k, v)
    put(unreal.SkyAtmosphere, (0, 0, 0))
    sky = put(unreal.SkyLight, (0, 0, 600)).get_component_by_class(unreal.SkyLightComponent)
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.set_editor_property("real_time_capture", True)
    f = put(unreal.StaticMeshActor, (0, 0, -10))
    f.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cube"))
    f.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
    f.set_actor_scale3d(unreal.Vector(30, 140, 0.2))
    diver("Fins", (0, 0, 200), 0.0, log, reel=things)
    diver("Facing", (0, 1500, 200), 0.0, log)
    diver("KneelsBank", (0, -1500, 0), 0.0, log, bank=True)
    diver("Trouble", (0, 3000, 200), 0.0, log, reel=things[1:])
    diver("Floats", (0, 4500, 200), 0.0, log)
    # what Eli sees of himself, his eyes at (0, -3000, 170); slates and marker at (0, -4200, 150)
    def lay(name, at, mat=None, yaw=0.0):
        if not eal.does_asset_exist(PROPS + name):
            return
        a = put(unreal.StaticMeshActor, at, yaw)
        a.static_mesh_component.set_static_mesh(eal.load_asset(PROPS + name))
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if mat:
            a.static_mesh_component.set_material(1, eal.load_asset(PROPS.rsplit("/", 1)[0] + "/" + mat))
    for y, more in ((-3000, ()),):
        for n in ("Chest_Suit", "Chest_Loop", "Chest_Handset", "Chest_Bottle", "Chest_Reg", "Chest_Reel") + more:
            lay(n, (0, y, 170))
    lay("Slate", (0, -4190, 155), "MI_Sump42_Slate_Ends")
    lay("Slate", (0, -4210, 155), "MI_Sump42_Slate_Ours")
    lay("Marker", (4, -4200, 146), yaw=-90.0)
    log("stage saved %s, %d actors" % (les.save_current_level(), len(eas.get_all_level_actors())))
