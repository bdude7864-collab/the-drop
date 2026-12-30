"""THE DROP - the building kit's four stones as real lumps, and its broken floors with real bars, under their old names.

  q.ue("unreal/Python/td_ue_hc_rubble.py", tag="[TD rubble]", who="...", level=False)                                    the stones
  q.ue("unreal/Python/td_ue_hc_rubble.py", tag="[TD rubble]", who="...", level=False, env={"TD_RUBBLE": "floors"})       the floors

export/HalloranCourt/SM_HC_Rubble_Concrete_A, _B, _C and _Brick_A.fbx (blender/td_hc_rubble.py) -> /Game/TheDrop/Environment/HalloranCourt/Meshes,
Nanite, in the kit's own materials, the plain stone each of them had been until 22 December 2026 as its one collision hull. Same names, same size, same
origin: no level has to be opened or saved for it. TD_FIRE_FORCE=1 imports them again even if they are up to date.
To have the plain ones back: git checkout of those four .uasset and .fbx files from before.

export/HalloranCourt/SM_HC_Floor_Broken_A, _B and _C.fbx (blender/td_hc_rebar.py) likewise: the slabs are the kit's own, their bars are new and wear
M_HC_RebarTorn (td_ue_textured_materials.py, TD_TEXTURED_ONLY=M_HC_RebarTorn, before this). People walk on them: they keep the collision they had.

export/HalloranCourt/SM_HC_Wall_Solid_Broken_Hi and _Lo.fbx (blender/td_hc_ledge.py, env TD_RUBBLE=walls) likewise: the torn gables' bare tops carry broken
courses of brick instead of a flat plate. They keep the collision they had.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_UE_FIRE_NO_RUN"] = "1"
import td_ue_fire_engine as F  # noqa: E402  (its importer and its mesh options)

TAG = "[TD rubble]"
F.TAG = TAG
SRC = os.path.join(F.ROOT, "export", "HalloranCourt")
DST = "/Game/TheDrop/Environment/HalloranCourt/Meshes"
MATS = "/Game/TheDrop/Materials/HC/"
NAMES = ("SM_HC_Rubble_Concrete_A", "SM_HC_Rubble_Concrete_B", "SM_HC_Rubble_Concrete_C", "SM_HC_Rubble_Brick_A")
FLOORS = ("SM_HC_Floor_Broken_A", "SM_HC_Floor_Broken_B", "SM_HC_Floor_Broken_C")
WALLS = ("SM_HC_Wall_Solid_Broken_Lo", "SM_HC_Wall_Solid_Broken_Hi")
WEARS = {"M_HC_Rebar": "M_HC_RebarTorn"}                # on the floors: slot -> another material
WALL_WEARS = {"M_HC_BrokenCore": "M_HC_BrokenBrick"}    # on the gables' torn walls (as in td_ue_textured_materials.py, SLOTS)
eal = unreal.EditorAssetLibrary


def box(mesh):
    b = mesh.get_bounding_box()
    return tuple(round(v) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def solid(sms, mesh):
    """How a mesh is solid: simple shapes, hulls, and what stands in for what."""
    return sms.get_simple_collision_count(mesh), sms.get_convex_collision_count(mesh), mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")


def main():
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    floors, walls = os.environ.get("TD_RUBBLE") == "floors", os.environ.get("TD_RUBBLE") == "walls"
    if floors and not eal.does_asset_exist(MATS + "M_HC_RebarTorn"):
        raise RuntimeError("M_HC_RebarTorn is not there yet: run td_ue_textured_materials.py first")
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(F.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s 0" % F.CVAR)
    blank = False
    for name in FLOORS if floors else WALLS if walls else NAMES:
        path, fbx = DST + "/" + name, os.path.join(SRC, name + ".fbx")
        if F.current(fbx, path) and not (floors and (not sms.has_vertex_colors(eal.load_asset(path)) or sms.get_convex_collision_count(eal.load_asset(path)))):
            F.log("unchanged: " + name)
            continue
        was = box(eal.load_asset(path)) if eal.does_asset_exist(path) else None
        if was and floors:                                 # over an old asset the importer goes by what is noted in that one, and the kit had no colours
            told = eal.load_asset(path).get_editor_property("asset_import_data")
            if isinstance(told, unreal.FbxStaticMeshImportData):
                told.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        held = solid(sms, eal.load_asset(path)) if was and (floors or walls) else None
        if floors and held and held[2] != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
            unreal.log_error("%s FAILED: %s is solid in another way than expected (%s simple, %s hulls, %s); left as it is" % (TAG, name, *held))
            continue
        if was and not (floors or walls):                  # over the old one it would keep its slots and its hull. The floors keep both on purpose
            if not blank:                                  # with a level loaded that uses it, the delete would empty those places in it
                unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
                blank = True
            eal.delete_asset(path)
        how = F.mesh_options()
        if floors:                                         # the bars carry their colour in their points
            how.get_editor_property("static_mesh_import_data").set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        me = F.run_import(fbx, DST, name, how)
        if me is None:
            unreal.log_error("%s FAILED: %s" % (TAG, name))
            continue
        slots = list(me.get_editor_property("static_materials"))
        for s in slots:
            n = str(s.get_editor_property("material_slot_name")).split(".")[0]
            s.set_editor_property("material_interface", eal.load_asset(MATS + (WEARS.get(n, n) if floors else WALL_WEARS.get(n, n) if walls else n)))
        me.set_editor_property("static_materials", slots)
        ns = me.get_editor_property("nanite_settings")
        F.put(ns, "enabled", True)
        if floors:                                         # what one walks on is the fallback mesh: keep all of it
            F.put(ns, "fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
            F.put(ns, "fallback_percent_triangles", 1.0)
            sms.remove_collisions(me)                      # every import over an old asset adds the file's hull once more
            sms.add_simple_collisions(me, unreal.ScriptCollisionShapeType.BOX)                   # the box the kit gave it (nothing asks for it while the mesh itself is solid)
            me.get_editor_property("body_setup").set_editor_property("collision_trace_flag", held[2] if held else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if walls and held:                                 # what they were solid with stays; if the mesh itself is, all of it counts
            if held[2] == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
                F.put(ns, "fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
                F.put(ns, "fallback_percent_triangles", 1.0)
            me.get_editor_property("body_setup").set_editor_property("collision_trace_flag", held[2])
            if held[0] and not sms.get_simple_collision_count(me):
                sms.add_simple_collisions(me, unreal.ScriptCollisionShapeType.BOX)
        me.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(me, False)
        F.log("%s: box %s, was %s; %d hull, slots %s" % (name, box(me), was, sms.get_convex_collision_count(me), [s.get_editor_property("material_interface").get_name() for s in slots]))
        if walls:
            F.log("%s: solid %s, was %s" % (name, solid(sms, me), held))
        if floors:
            F.log("%s: solid %s, was %s; its points carry colours: %s" % (name, solid(sms, me), held, sms.has_vertex_colors(me)))
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s %s" % (F.CVAR, prev))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
