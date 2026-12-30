"""THE DROP - who or what stands too close to somebody: q.ue("unreal/Python/td_ue_near.py", tag="[TD near]", who="lead", env={"TD_NEAR": "L_M4_Rim|Theo,Hana|120"}, level=True)

For each person (by label; * is everybody) the meshes whose box reaches into a column of 28 cm round them, between 10 cm and 1.8 m over their feet, and those
whose middle is nearer than the given number of centimetres; with the place as seen from the person: forward, right, up.
"""
import os
import traceback

import unreal

TAG = "[TD near]"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def main():
    for job in os.environ["TD_NEAR"].split(";"):
        level, names, reach = job.split("|")
        if not les.load_level("/Game/TheDrop/Maps/" + level):
            raise RuntimeError("no level " + level)
        every = eas.get_all_level_actors()
        folk = [a for a in every if isinstance(a, unreal.TDPerson) and (names == "*" or a.get_actor_label() in names.split(","))]
        things = []
        for a in every:
            if isinstance(a, unreal.StaticMeshActor):
                m = a.static_mesh_component.static_mesh
                if m is not None:
                    o, e = a.get_actor_bounds(False)
                    if max(e.x, e.y, e.z) < 900.0:
                        things.append((a, o, e))
        for p in folk:
            q, t = p.get_actor_location(), p.get_actor_transform()
            out = []
            for a, o, e in things:
                dx, dy = max(abs(o.x - q.x) - e.x, 0.0), max(abs(o.y - q.y) - e.y, 0.0)
                gap = (dx * dx + dy * dy) ** 0.5
                if gap < 28.0 and o.z + e.z > q.z - 80.0 and o.z - e.z < q.z + 90.0 or unreal.Vector(o.x - q.x, o.y - q.y, 0.0).length() < float(reach):
                    r = unreal.MathLibrary.inverse_transform_location(t, o)
                    out.append((gap, "%s (%s) %.0f %.0f %.0f, box %.0f %.0f %.0f, gap %.0f" % (a.get_actor_label(), a.static_mesh_component.static_mesh.get_name(), r.x, r.y, r.z, 2 * e.x, 2 * e.y, 2 * e.z, gap)))
            unreal.log("%s %s, %s at %.0f %.0f %.0f: %s" % (TAG, level, p.get_actor_label(), q.x, q.y, q.z, "; ".join(x for _, x in sorted(out)[:9]) or "nothing"))


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
unreal.SystemLibrary.quit_editor()
