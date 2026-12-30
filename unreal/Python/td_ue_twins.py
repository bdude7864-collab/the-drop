"""THE DROP - what stands twice in a level, and which stand-ins were forgotten in it. Changes nothing.

  tools\\td ue unreal/Python/td_ue_twins.py --tag "[TD twins]" --no-level                        all the levels of the missions
  tools\\td ue unreal/Python/td_ue_twins.py --tag "[TD twins]" --no-level --env TD_LEVELS=L_M2_Edge;L_M4_Lake

Found on 28 December 2026: in 2.8 a plain block still stood in the middle of the modelled slab, because the level script had cleaned another folder than the one it built in.
Two things count as twins when they have the same mesh (or are the same kind of light, spot or person) within four centimetres and are turned the same way.
A stand-in is a block of the engine's that can be seen and still wears a plain colour (/Game/TheDrop/Dev/) or the engine's own grey.
"""
import collections
import os
import traceback

import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal = unreal.EditorAssetLibrary
MAPS = "/Game/TheDrop/Maps/"
SKIP = ("L_M0_RopeLab", "L_HalloranCourt")
PLAIN = ("/Game/TheDrop/Dev/", "/Engine/BasicShapes/BasicShapeMaterial", "/Engine/EngineMaterials/")
KINDS = (unreal.StaticMeshActor, unreal.Light, unreal.TDMissionSpot, unreal.TDPerson, unreal.SkeletalMeshActor, unreal.DecalActor)


def log(m):
    unreal.log("[TD twins] " + str(m))


def mesh_of(a):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            continue
        m = c.get_editor_property("static_mesh")
        if m:
            return m.get_path_name().split(".")[0], c
    return "", None


def look(name):
    les.load_level(MAPS + name)
    seen, plain = collections.defaultdict(list), []
    for a in eas.get_all_level_actors():
        if not isinstance(a, KINDS):
            continue
        p, r = a.get_actor_location(), a.get_actor_rotation()
        mesh, c = mesh_of(a)
        kind = mesh or a.get_class().get_name()
        if isinstance(a, unreal.TDMissionSpot):
            kind += " " + str(a.get_editor_property("spot_id"))
        turn = tuple(int(round(v / 2.0)) % 180 for v in (r.roll, r.pitch, r.yaw))
        seen[(kind, turn)].append((p, a))
        if mesh.startswith("/Engine/BasicShapes/") and not a.get_editor_property("hidden") and c.get_editor_property("visible") and not c.get_editor_property("hidden_in_game"):
            mats = [m.get_path_name() for m in c.get_materials() if m]
            if not mats or any(m.startswith(PLAIN) for m in mats):
                o, e = a.get_actor_bounds(False)
                plain.append((8.0 * e.x * e.y * e.z / 1e6, a, 2.0 * e.x, 2.0 * e.y, 2.0 * e.z, mats[0].split("/")[-1].split(".")[0] if mats else "-"))
    twins = []
    for (kind, turn), many in seen.items():
        many.sort(key=lambda q: q[0].x)
        for i, (p, a) in enumerate(many):
            for q, b in many[i + 1:]:
                if q.x - p.x > 4.0:
                    break
                if abs(q.y - p.y) < 4.0 and abs(q.z - p.z) < 4.0:
                    s, t = a.get_actor_scale3d(), b.get_actor_scale3d()
                    if max(abs(s.x - t.x), abs(s.y - t.y), abs(s.z - t.z)) < 0.02:
                        twins.append((kind.split("/")[-1], a, b))
    log("%s: %d twins, %d stand-ins" % (name, len(twins), len(plain)))
    for kind, a, b in twins[:14]:
        log("  twice %s: %s (%s) and %s (%s)" % (kind, a.get_actor_label(), a.get_folder_path(), b.get_actor_label(), b.get_folder_path()))
    for v, a, x, y, z, m in sorted(plain, key=lambda q: -q[0])[:10]:
        p = a.get_actor_location()
        log("  plain %s (%s) %.0f x %.0f x %.0f cm at %.0f %.0f %.0f, %s" % (a.get_actor_label(), a.get_folder_path(), x, y, z, p.x, p.y, p.z, m))


try:
    names = [n for n in os.environ.get("TD_LEVELS", "").split(";") if n] or sorted(n.split("/")[-1].split(".")[0] for n in eal.list_assets(MAPS, False) if n.split("/")[-1].startswith("L_"))
    for n in names:
        if n not in SKIP:
            look(n)
    log("done")
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("[TD twins] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
