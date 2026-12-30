"""THE DROP - oil stains under the parked cars of Low Bank (L_HalloranCourt's city), part of the street's realism pass:
what has dripped out of each car over the years, a dark, faintly glossy pool on the asphalt, its ragged edge showing
past the sills and wheels here and there. One deferred decal per car of export/city/TD_City_Layout.json, with the same
material as Layer 2's (M_L2_Oil, made by td_ue_dalton.py). The cars are instances in TD_City; the decal reaches only
15 cm up, so it darkens no more of them than their tyres' feet. Re-running replaces the stains. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_oil.py -unattended
"""
import json
import os

import unreal

TAG = "[TD city oil]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
LAYOUT = os.path.join(ROOT, "export", "city", "TD_City_Layout.json")
MESH_DIR = "/Game/TheDrop/City/Meshes"
OIL = "/Game/TheDrop/Environment/L2/Materials/M_L2_Oil"
PREFIX = "Oil_City_"
eal = unreal.EditorAssetLibrary


def main():
    if not eal.does_asset_exist(OIL):
        raise RuntimeError("no %s yet: run td_ue_dalton.py first" % OIL)
    mat = eal.load_asset(OIL)
    with open(LAYOUT) as f:
        layout = json.load(f)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(PREFIX):
            eas.destroy_actor(a)
    n = 0
    for key, b in sorted(layout["batches"].items()):
        if not b["mesh"].startswith("SM_City_Car") or key.endswith("|far"):
            continue
        mesh = eal.load_asset(MESH_DIR + "/" + b["mesh"]) if eal.does_asset_exist(MESH_DIR + "/" + b["mesh"]) else None
        if mesh is None:
            continue
        bb = mesh.get_bounding_box()
        hx, hy = (bb.max.x - bb.min.x) * 0.5, (bb.max.y - bb.min.y) * 0.5
        for (x, y, z, yaw, sz) in b["items"]:
            d = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z + 5.0), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=yaw))
            d.set_actor_label("%s%03d" % (PREFIX, n))
            d.set_folder_path("City/Oil")
            dc = d.get_editor_property("decal")
            dc.set_editor_property("decal_material", mat)
            dc.set_editor_property("decal_size", unreal.Vector(15.0, min(hx, hy) * 1.2, max(hx, hy) * 0.55))
            dc.set_editor_property("fade_screen_size", 0.02)   # hundreds of cars: a stain is only worth drawing close to
            n += 1
    ok = les.save_current_level()
    unreal.log("%s %d stain(s) under the cars; saved %s" % (TAG, n, ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
