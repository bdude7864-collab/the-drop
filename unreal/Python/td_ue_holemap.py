"""THE DROP - the sinkhole in numbers: what its meshes are and how deep it is, metre by metre, for whoever plans a level in it.

    TD_BOX=5000,10900,-6100,-100  TD_STEP=250  TD_TOP=-300 (cm: where the measuring lines start)  TD_LIST=1 (the meshes too)
"""
import os

import unreal


def say(text):
	unreal.log("[TD hole] " + text)


x0, x1, y0, y1 = [float(v) for v in os.environ.get("TD_BOX", "5000,10900,-6100,-100").split(",")]
step, top = float(os.environ.get("TD_STEP", "250")), float(os.environ.get("TD_TOP", "-300"))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ.get("TD_LEVEL", "/Game/TheDrop/Maps/L_HalloranCourt"))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if os.environ.get("TD_LIST", "1") == "1":
	for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
		for c in a.get_components_by_class(unreal.StaticMeshComponent):
			m = c.get_editor_property("static_mesh")
			if m and m.get_name().startswith("SM_Hole_") and "_Rock_" not in m.get_name():
				o, e = a.get_actor_bounds(False)
				say("%s at %.0f,%.0f,%.0f  x %.0f..%.0f  y %.0f..%.0f  z %.0f..%.0f" % (m.get_name(), *a.get_actor_location().to_tuple(), o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z))
rows, cols = int((x1 - x0) // step), int((y1 - y0) // step)
say("rows: X, columns: Y from %.0f, %.0f cm each; metres below the street, ## nothing hit" % (y0, step))
for r in range(rows):
	line = []
	for c in range(cols):
		x, y = x0 + (r + 0.5) * step, y0 + (c + 0.5) * step
		hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, -30000.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
		t = hit.to_tuple() if hit else None
		line.append(" ##" if t is None else " <<" if t[1] else "%3d" % round(-t[4].z / 100.0))      # <<: the line starts inside something
	say("%6.0f %s" % (x0 + (r + 0.5) * step, "".join(line)))
bus = unreal.load_asset("/Game/TheDrop/Environment/L2/SM_L2_Bus")
b = bus.get_bounding_box()
say("bus: %s .. %s, slots %s" % (b.min.to_tuple(), b.max.to_tuple(), [str(s.get_editor_property("material_slot_name")) for s in bus.get_editor_property("static_materials")]))
say("done")
