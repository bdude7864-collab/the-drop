"""THE DROP - TV aerials and satellite dishes on Low Bank's terraces (L_HalloranCourt's city, the street's realism pass, roof clutter). The
terraces (SM_City_Terrace3R/4/5/6, td_city_lowbank.py) have a chimney stack on every party wall and at each end, on the
ridge; about six houses in ten have an aerial mast lashed to one of their two stacks, mostly on its back face, its foot
10 cm above the ridge and its top 1.3 m above the stack. Every aerial points the same way give or take a few degrees,
as real ones do, at the transmitter (BEARING). About one house in five also has a satellite dish, on the party-wall
strip between its first-floor windows (4.7 m up), and only on a wall (front or back) that faces within 60 degrees of
the satellite in the south-south-east (DISH_YAW), so the dishes all aim one way and never through a house. Only the
near terraces get them (the layout's "far" batches don't). The mast and dish come from blender/td_city_aerial.py and
blender/td_city_dish.py. They are instances in one actor, TD_Aerials (the city's TDInstancedSet), with no collision;
re-running replaces them. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_aerials.py -unattended

The layout is in Unreal space (cm, Y flipped from Blender); a terrace's Blender-local point (x, y, z) in metres is
(100x, -100y, 100z) in its own frame, turned by the item's yaw.
"""
import json
import math
import os
import random

import unreal

TAG = "[TD aerials]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
MESH = "SM_City_Aerial"
DISH = "SM_City_Dish"
SEED = 3107
BEARING = 140.0      # Unreal yaw the aerials face (south-west): the transmitter is out past the river
SHARE = 0.6
DISH_SHARE = 0.2
DISH_YAW = 55.0     # Unreal yaw of compass bearing 145 (SSE): +X is east, +Y south
DISH_Z = 4.7
# mesh: (houses, house width, depth, eaves height, roof rise), all in metres as td_city_lowbank.terrace() builds them
TERRACES = {"SM_City_Terrace4": (4, 5.0, 9.0, 6.0, 2.5), "SM_City_Terrace5": (5, 5.0, 9.0, 6.0, 2.5),
            "SM_City_Terrace6": (6, 5.0, 9.0, 6.0, 2.5), "SM_City_Terrace3R": (3, 6.0, 10.0, 9.0, 2.9)}
eal = unreal.EditorAssetLibrary


def import_mesh(name):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(CITY, name + ".fbx")
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False)):
        d.set_editor_property(k, v)
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None


def ensure_instanced(m):
    """Flag a material for instanced meshes and save it. A game run can't add the flag itself, so without it every
    instance draws with the engine's grey default material."""
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        unreal.MaterialEditingLibrary.recompile_material(m)
        eal.save_loaded_asset(m)


def masts(layout, rng):
    """(x, y, z, yaw) of each aerial's foot, in Unreal space."""
    out = []
    for key, b in sorted(layout["batches"].items()):
        spec = TERRACES.get(b["mesh"])
        if spec is None or key.endswith("|far"):
            continue
        n, hw, D, H, rise = spec
        W, ym, R = n * hw, D / 2.0, H + rise
        for (x, y, z, yaw, sz) in b["items"]:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for i in range(n):
                if rng.random() >= SHARE:
                    continue
                cx = -W / 2 + (i + rng.choice((0, 1))) * hw                 # this house's left or right stack
                a, bb = max(-W / 2, cx - 0.36), min(W / 2, cx + 0.36)
                lx = (a + bb) / 2 + rng.uniform(-0.12, 0.12)
                ly = ym + (0.83 if rng.random() < 0.75 else -0.83)            # back face mostly, else the front
                lz = R + 0.1
                ux, uy, uz = lx * 100.0 * sz, -ly * 100.0 * sz, lz * 100.0 * sz
                out.append((x + ux * c - uy * s, y + ux * s + uy * c, z + uz, BEARING + rng.uniform(-5.0, 5.0)))
    return out


def dishes(layout, rng):
    """(x, y, z, yaw) of each dish's wall plate, in Unreal space."""
    out = []
    sx, sy = math.cos(math.radians(DISH_YAW)), math.sin(math.radians(DISH_YAW))
    for key, b in sorted(layout["batches"].items()):
        spec = TERRACES.get(b["mesh"])
        if spec is None or key.endswith("|far"):
            continue
        n, hw, D, H, rise = spec
        W = n * hw
        for (x, y, z, yaw, sz) in b["items"]:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            # the front's outward normal is Unreal-local +Y, the back's -Y
            walls = [(ly, nrm) for ly, nrm in ((-0.01, (-s, c)), (D + 0.01, (s, -c))) if nrm[0] * sx + nrm[1] * sy > 0.5]
            if not walls:
                continue
            ly = walls[0][0]
            for i in range(n):
                if rng.random() >= DISH_SHARE:
                    continue
                edge = rng.choice((0, 1))
                lx = -W / 2 + (i + edge) * hw + (0.35 if edge == 0 else -0.35)    # on the party-wall strip, inside the house
                ux, uy, uz = lx * 100.0 * sz, -ly * 100.0 * sz, DISH_Z * 100.0 * sz
                out.append((x + ux * c - uy * s, y + ux * s + uy * c, z + uz, DISH_YAW + rng.uniform(-3.0, 3.0)))
    return out


def main():
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    meshes = {}
    for name in (MESH, DISH):
        mesh = import_mesh(name)
        if mesh is None:
            raise RuntimeError("could not import " + name)
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            slot = str(sm.get_editor_property("material_slot_name"))
            for n in ("M_City_Galv", "M_City_SignalBody", "M_City_SignWhite"):
                if slot.startswith(n):
                    m = eal.load_asset(MAT_DIR + "/" + n)
                    if m is None:
                        raise RuntimeError("no " + n)
                    ensure_instanced(m)
                    mesh.set_material(i, m)
        eal.save_loaded_asset(mesh)
        meshes[name] = mesh
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TD_Aerials":
            eas.destroy_actor(a)
    pts = masts(layout, random.Random(SEED))
    dpts = dishes(layout, random.Random(SEED + 1))

    def tfs(ps):
        return [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw),
                                 scale=unreal.Vector(1.0, 1.0, 1.0)) for (x, y, z, yaw) in ps]
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label("TD_Aerials")
    act.set_folder_path("City")
    batches = []
    for name, ps, cull in ((MESH, pts, 25000.0), (DISH, dpts, 12000.0)):
        tb = unreal.TDInstanceBatch()
        tb.set_editor_property("mesh", meshes[name])
        tb.set_editor_property("collision", False)
        tb.set_editor_property("cull_distance", cull)
        tb.set_editor_property("transforms", tfs(ps))
        batches.append(tb)
    act.set_editor_property("batches", batches)
    act.rebuild()
    near = sorted(pts, key=lambda p: math.hypot(p[0] - 780.0, p[1] - 160.0))[:3]
    unreal.log("%s nearest to the start: %s" % (TAG, ["(%.0f, %.0f, %.0f)" % p[:3] for p in near]))
    ok = les.save_current_level()
    neard = sorted(dpts, key=lambda p: math.hypot(p[0] - 780.0, p[1] - 160.0))[:3]
    unreal.log("%s dishes nearest to the start: %s" % (TAG, ["(%.0f, %.0f, %.0f)" % p[:3] for p in neard]))
    unreal.log("%s %d aerials on the terraces' stacks, %d dishes on their walls; saved %s" % (TAG, len(pts), len(dpts), ok))


if not os.environ.get("TD_AERIALS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
