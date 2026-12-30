"""THE DROP - read-only survey of L_HalloranCourt before the city goes in (what is where, how big, what lights it)."""
import unreal
from collections import Counter

TAG = "[TD survey]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level(LEVEL)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
log("actors %d" % len(actors))
log("classes %s" % Counter(a.get_class().get_name() for a in actors).most_common(30))
lo, hi = [1e18] * 3, [-1e18] * 3
for a in actors:
    cls = a.get_class().get_name()
    label = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    loc = a.get_actor_location()
    big = max(e.x, e.y, e.z) > 400
    if cls not in ("StaticMeshActor",) or big or any(k in label.lower() for k in ("sink", "hole", "rim", "court", "build", "block", "fog", "sky", "sun")):
        mesh = ""
        if cls == "StaticMeshActor":
            sm = a.static_mesh_component.static_mesh
            mesh = sm.get_path_name() if sm else ""
        log("%-34s %-26s loc(%d %d %d) ext(%d %d %d) %s" % (label[:34], cls[:26], loc.x, loc.y, loc.z, e.x, e.y, e.z, mesh))
    if e.x < 50000 and e.y < 50000:
        for i, (c, x) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[i], hi[i] = min(lo[i], c - x), max(hi[i], c + x)
log("bounds min %s max %s" % ([round(v) for v in lo], [round(v) for v in hi]))
meshes = Counter()
for a in actors:
    if a.get_class().get_name() == "StaticMeshActor" and a.static_mesh_component.static_mesh:
        meshes[a.static_mesh_component.static_mesh.get_path_name().rsplit("/", 1)[0]] += 1
log("mesh folders %s" % meshes.most_common(20))
reg = unreal.AssetRegistryHelpers.get_asset_registry()
folders = Counter()
for d in reg.get_assets_by_path("/Game/TheDrop", recursive=True):
    folders[str(d.package_path)] += 1
log("content %s" % sorted(folders.items()))
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
try:
    log("world partition %s" % (w.get_world_partition() is not None))
except Exception as ex:  # noqa
    log("world partition ? %s" % ex)
log("done")
