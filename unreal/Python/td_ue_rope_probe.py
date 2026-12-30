# THE DROP - logs where the rope runs right now (anchor, pass points, climber) during Play.
#   py "C:/THE_DROP/unreal/Python/td_ue_rope_probe.py"
import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
rope = pawn.get_component_by_class(unreal.TDRopeComponent)
pts = rope.get_rope_points(1)
cap = pawn.get_component_by_class(unreal.CapsuleComponent)
loc = pawn.get_actor_location()
unreal.log("[TD probe] climber %s | capsule r %.0f | tension %.0f N | pitches above %d | rope %s"
           % ([round(v) for v in (loc.x, loc.y, loc.z)], cap.get_unscaled_capsule_radius(), rope.get_tension_newtons(),
              rope.get_pitches_above(), [[round(v) for v in (p.x, p.y, p.z)] for p in pts]))
hits = []
for d in (unreal.Vector(-1, 0, 0), unreal.Vector(1, 0, 0), unreal.Vector(0, -1, 0), unreal.Vector(0, 1, 0)):
    end = loc + d * 200.0
    hit = unreal.SystemLibrary.line_trace_single(world, loc, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn],
                                                 unreal.DrawDebugTrace.NONE, True)
    if hit is not None:
        t = hit.to_tuple()
        hits.append((round(d.x), round(d.y), bool(t[0]), round(t[3]) if t[0] else -1))
unreal.log("[TD probe] wall distance by direction (dx, dy, hit, cm): %s" % hits)
