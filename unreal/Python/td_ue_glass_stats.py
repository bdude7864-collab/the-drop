# THE DROP - storey and sash layout of the placed window panes (editor):
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_stats.py"
import collections
import unreal

TAG = "[TD glass stats]"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
panes = [a for a in actors if isinstance(a, unreal.TDBreakableGlass)]
bottoms = collections.Counter(int(round(p.get_actor_location().z / 10.0)) * 10 for p in panes)
sizes = collections.Counter((int(round(p.width_cm)), int(round(p.height_cm))) for p in panes)
yaws = collections.Counter(int(round(p.get_actor_rotation().yaw)) for p in panes)
unreal.log("%s %d panes | bottoms (cm: count) %s" % (TAG, len(panes), sorted(bottoms.items())))
unreal.log("%s sizes (w x h cm: count) %s | yaws %s" % (TAG, sorted(sizes.items()), sorted(yaws.items())))
# one window column: panes within 30 cm of the first pane's x and y
p0 = panes[0].get_actor_location()
col = sorted([p for p in panes if abs(p.get_actor_location().x - p0.x) < 30 and abs(p.get_actor_location().y - p0.y) < 30],
             key=lambda p: p.get_actor_location().z)
unreal.log("%s column at (%.0f, %.0f): %s" % (TAG, p0.x, p0.y, [(int(p.get_actor_location().z), int(p.height_cm)) for p in col]))
