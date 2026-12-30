"""THE DROP - what stands where in a level: writes review/q/where_<TD_NAME>.json. Changes nothing.

  q.ue("unreal/Python/td_ue_where.py", tag="[TD where]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_HalloranCourt", "TD_NAME": "hole",
       "TD_LIKE": "Hole|Road|Kerb"}, timeout=600)

One entry an actor whose label or mesh matches TD_LIKE (a regular expression, any case) and that touches TD_BOX=x0,y0,z0,x1,y1,z1 (cm, optional):
label, class, mesh, place, turn (roll, pitch, yaw), scale, bounds, tags. An instanced set gives its meshes and how many of each.
TD_INST=1: the instances themselves whose mesh matches and whose place lies in TD_BOX, as mesh -> [[x, y, z, roll, pitch, yaw, sx, sy, sz], ...], under "instances".
"""
import json
import os
import re

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
like = re.compile(os.environ.get("TD_LIKE", "."), re.I)
box = [float(x) for x in os.environ["TD_BOX"].split(",")] if os.environ.get("TD_BOX") else None
each = os.environ.get("TD_INST") == "1"
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ["TD_LEVEL"])
r = lambda v: [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
out, inst = [], {}
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    names, count = [], {}
    for c in comps:
        m = c.get_editor_property("static_mesh")
        if m is None:
            continue
        n = m.get_path_name().split(".")[0]
        names.append(n)
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            count[n] = count.get(n, 0) + c.get_instance_count()
            if each and like.search(n):
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    t = t[-1] if isinstance(t, tuple) else t
                    p, q, s = t.translation, t.rotation.rotator(), t.scale3d
                    if box is None or (box[0] <= p.x <= box[3] and box[1] <= p.y <= box[4] and box[2] <= p.z <= box[5]):
                        inst.setdefault(n, []).append([round(x, 2) for x in (p.x, p.y, p.z, q.roll, q.pitch, q.yaw, s.x, s.y, s.z)])
    if not like.search(" ".join([a.get_actor_label()] + names)):
        continue
    mid, half = a.get_actor_bounds(False)
    lo, hi = mid - half, mid + half
    if box and (hi.x < box[0] or hi.y < box[1] or hi.z < box[2] or lo.x > box[3] or lo.y > box[4] or lo.z > box[5]):
        continue
    t = a.get_actor_rotation()
    out.append(dict(label=a.get_actor_label(), cls=a.get_class().get_name(), mesh=sorted(set(names)), n=count, at=r(a.get_actor_location()), turn=[round(t.roll, 2), round(t.pitch, 2), round(t.yaw, 2)],
                    scale=r(a.get_actor_scale3d()), lo=r(lo), hi=r(hi), tags=[str(x) for x in a.tags]))
f = os.path.join(ROOT, "review", "q", "where_%s.json" % os.environ.get("TD_NAME", "x"))
json.dump(dict(actors=out, instances=inst) if each else out, open(f, "w", encoding="utf8"), indent=0)
unreal.log("[TD where] %d actors, %d instances in %s" % (len(out), sum(len(v) for v in inst.values()), f))
unreal.SystemLibrary.quit_editor()
