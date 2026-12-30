# Which things of a level reach into a box: TD_LEVEL, TD_BOX="x0,y0,z0,x1,y1,z1" (cm), TD_SKIP words. Prints label, mesh, bounds.
import os, unreal
L = "[TD within] "
eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(os.environ["TD_LEVEL"])
b = [float(v) for v in os.environ["TD_BOX"].split(",")]
skip = [w for w in os.environ.get("TD_SKIP", "").split(",") if w]
n = 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m = c.get_editor_property("static_mesh")
        if m is None or any(w in a.get_actor_label() or w in m.get_name() for w in skip):
            continue
        o, e, r = unreal.SystemLibrary.get_component_bounds(c)
        if o.x - e.x < b[3] and o.x + e.x > b[0] and o.y - e.y < b[4] and o.y + e.y > b[1] and o.z - e.z < b[5] and o.z + e.z > b[2]:
            n += 1
            unreal.log(L + "%s | %s | %d at (%d %d %d) half (%d %d %d) %s" % (a.get_actor_label(), m.get_name(), c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1, o.x, o.y, o.z, e.x, e.y, e.z, "" if c.is_visible() else "hidden"))
unreal.log(L + "%d in all" % n)
