"""THE DROP - the car park in Keel Street, half of which went down with the road: the base of Acts 1 and 2.

  q.ue("unreal/Python/td_ue_garage.py", tag="[TD garage]", who="garage", level=True, timeout=900)      imports what is newer than its asset, builds L_Dev_Garage
  TD_GARAGE=assets   only the assets     TD_GARAGE=level   only the level     TD_GARAGE_ONLY=Deck_C,Floor,...   those again (all: everything; master: the materials' graphs)

Another script says `import td_ue_garage as GA; GA.assets(); d = GA.place((x, y, z), yaw)`: that sets the whole car park into the level that is open. (x, y, z) in cm is the
middle of deck C's torn edge, on its floor; yaw is the way out over the hole. Deck B's floor, which is the yard's height at the back, lies 285 cm lower, deck A's 570 cm.
put: a function put(cls, label, loc, rot=(roll, pitch, yaw), folder=..., tags=...) that returns the actor, for a level that marks its actors in its own way.

Frame of everything in here: metres, X out over the hole, Y to the right of somebody who looks that way, Z up. Meshes come out of blender/garage into export/garage.
"""
import math
import os
import sys
import time
import traceback
import types

import unreal

TAG = "[TD garage]"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "garage")
DEST = "/Game/TheDrop/Environment/Garage"
MESH, MATS, TEX = DEST + "/Meshes", DEST + "/Materials", DEST + "/Textures"
LEVEL = "/Game/TheDrop/Maps/Dev/L_Dev_Garage"
MARK = "TD_Garage"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_GARAGE_ONLY", "").split(",") if s]
MODE = os.environ.get("TD_GARAGE", "")
STOREY = 2.85

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def named(name):
    return any(s == "all" or s in name for s in ONLY)


def stale(path, src):
    return named(path.rsplit("/", 1)[-1]) or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


# ------------------------------------------------------------------ meshes
SOFT = ("Bars", "EdgeRope", "Lime", "Litter", "Joint", "Spikes", "Chalk", "Tags", "Pegs", "StairLamp", "Rubble", "Drops")                  # nobody bumps into these
SLOTS = {}                                                      # slot of a mesh -> material; td_ue_garage_materials.py fills it


def material(slot):
    p = SLOTS.get(slot, "MI_Garage_" + slot)
    for q in ((p,) if p.startswith("/") else (MATS + "/" + p, MATS + "/" + p.replace("MI_", "M_", 1))):
        if eal.does_asset_exist(q):
            return eal.load_asset(q)
    grey = {"Bar": "/Game/TheDrop/Materials/HC/M_HC_RebarTorn", "Broken": "/Game/TheDrop/Materials/HC/M_HC_BrokenCore"}
    q = grey.get(slot, "/Game/TheDrop/Materials/HC/M_HC_Concrete")
    return eal.load_asset(q)


def fbx(raw=False):
    """raw: the drops, whose corners all lie at one place until their material moves them."""
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    if raw:
        props(ui.get_editor_property("static_mesh_import_data"), remove_degenerates=False, build_nanite=False)
    return ui


def meshes():
    files = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Garage_") and f.endswith(".fbx"))
    todo = [n for n in files if (not ONLY or named(n)) and stale(MESH + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if todo:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
        if prev:
            unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
        tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), MESH, n, fbx("Drops" in n)) for n in todo])
        if prev:
            unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    for n in files:
        s = eal.load_asset(MESH + "/" + n) if eal.does_asset_exist(MESH + "/" + n) else None
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        changed = n in todo
        clear = False
        for i, k in enumerate(s.get_editor_property("static_materials")):
            slot = str(k.get_editor_property("material_slot_name"))
            m = material(slot)
            clear |= slot in ("Glass", "Drops")
            if m is not None and k.get_editor_property("material_interface") != m:
                s.set_material(i, m)
                changed = True
        if n in todo:
            body = s.get_editor_property("body_setup")
            if body:
                soft = any(k in n for k in SOFT)
                props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_DEFAULT if soft else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            ns = s.get_editor_property("nanite_settings")
            props(ns, enabled=not clear, position_precision=6, normal_precision=11, fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=0.5)
            s.set_editor_property("nanite_settings", ns)
            if "Drops" in n:                                         # they fall out of the box that their starting places fill
                props(s, negative_bounds_extension=unreal.Vector(60.0, 60.0, 3700.0), positive_bounds_extension=unreal.Vector(60.0, 60.0, 30.0))
        if changed:
            eal.save_loaded_asset(s, False)
        if n in todo:
            b = s.get_bounding_box()
            log("%s: %d triangles, (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm" % (n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))
    log("%d meshes" % len(todo))


def assets():
    t0 = time.time()
    import td_ue_garage_materials as M
    M.make(types.SimpleNamespace(**globals()))                       # run as a script this file is no module
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


# ------------------------------------------------------------------ the place
COLUMNS = {7: (-6.0, 7.75), 8: (-6.0, -7.75), 9: (-13.5, 7.75), 10: (-13.5, -7.75), 11: (-21.0, 7.75), 12: (-21.0, -7.75), 13: (-28.5, 7.75), 14: (-28.5, -7.75)}
EDGE = [(-1.0, -7.95), (-1.0, -6.3), (-1.05, -4.6), (-1.0, -2.9), (-1.15, -1.2), (-1.2, 0.5), (-1.45, 2.1), (-2.5, 3.7), (-2.8, 5.3), (-2.7, 6.8), (-2.3, 7.95)]      # cones and rope, x and y
ROWS, STRIPS = (-3.4, 3.4), [-28.9 + 3.75 * i for i in range(8)]           # strip lights: two rows along the lane, two to a side in each of the four bays
STRIP_Z = 2.20
DEAD, LUMEN = (2, 0), 1000.0                                               # "the third tube does not" (third on the left, counted from the ramp); a tired tube of 58 W
# places: x, y, z in metres and which way one looks there
PLACES = {"ramp_foot": (-50.8, 0.0, -STOREY, 0.0), "ramp_top": (-31.2, 0.0, 0.0, 0.0), "table": (-5.6, 0.0, 0.0, 0.0), "shelf": (-8.3, 7.55, 0.0, 90.0), "van": (-24.6, -5.35, 0.0, 90.0),
          "mast": (-2.4, -8.125, 1.10, -90.0), "evidence": (-9.95, 5.4, 1.45, 180.0), "door": (-26.6, 6.05, 0.0, 180.0), "priya": (-33.6, 1.2, -STOREY, 180.0), "clip_in": (-1.2, 0.0, 0.0, 0.0),
          "pay": (-26.35, 4.86, 0.0, 180.0), "barrier": (-52.4, 0.0, -STOREY, 0.0)}
PEGS = [(-9.93, -7.10 + 0.50 * i, 1.72, 180.0) for i in range(5)]           # five hooks on the short wall at the left, as one sees it from the table

# whole pieces: mesh, x, y, z, yaw, (roll, pitch)
PIECES = ([("Deck_C", 0, 0, 0, 0), ("Bars_C", 0, 0, 0, 0), ("Deck_D", 0, 0, STOREY, 0), ("Bars_D", 0, 0, STOREY, 0), ("Deck_B", 0, 0, -STOREY, 0), ("Bars_B", 0, 0, -STOREY, 0),
           ("Deck_B", 0.9, 0, -2 * STOREY, 0, "A"), ("Bars_B", 0.9, 0, -2 * STOREY, 0, "A"), ("Flap", 0, 0, 0, 0), ("Parapet_L", 0, 0, 0, 0), ("Parapet_R", 0, 0, 0, 0),
           ("Parapet_L", 0.5, 0, STOREY, 0, "D"), ("Parapet_R", 0.5, 0, STOREY, 0, "D"), ("Parapet_L", 1.1, 0, -STOREY, 0, "B"), ("Parapet_R", 2.2, 0, -STOREY, 0, "B"),
           ("Wall_Ropes", 0, 0, 0, 0), ("Wall_Evidence", 0, 0, 0, 0), ("Ramp", 0, 0, 0, 0), ("Stairs", 0, 0, 0, 0), ("Rear", 0, 0, 0, 0)]
          + [("Column_%02d" % n, x, y, 0, 0) for n, (x, y) in COLUMNS.items()]
          + [("Column_%02d" % (7 + (n + 3) % 8), x, y, -STOREY, 180, "B") for n, (x, y) in COLUMNS.items()]
          + [("Column_%02d" % (7 + (n + 5) % 8), x + 0.9, y, -2 * STOREY, 180, "A") for n, (x, y) in COLUMNS.items()])
WHOLE = ("Pipes", "Rails", "EdgeRope", "Pegs", "ColumnBars", "StairLamp", "StairGlass", "Lime", "Joint", "Spikes", "Chalk", "Tags", "CarBars", "Rubble", "Watchers", "Letters", "Drops")      # modelled where they stand
# things with their own origin: mesh, x, y, z, turn, (roll, pitch), label
THINGS = [("StairDoor", -26.6, 6.05, 0.0, 0.0, (0, 0), "StairDoor"), ("PayMachine", -26.6, 4.86, 0.0, 0.0, (0, 0), "PayMachine"), ("Barrier", -52.2, -2.95, -STOREY, 0.0, (0, 0), "Barrier"),
          ("HeightBar", -53.3, 0.0, -STOREY, 180.0, (0, 0), "HeightBar"), ("Sign_Tariff", -54.0, 4.1, -STOREY + 0.9, 172.0, (0, 0), "Sign_Tariff"), ("Sign_Level", -10.2, 5.45, 1.02, 180.0, (0, 0), "Sign_Level"),
          ("Sign_WayOut", -28.7, 4.2, 1.70, -90.0, (0, 0), "Sign_WayOut"), ("Sign_Engine", -26.6, 7.32, 1.32, 0.0, (0, 0), "Sign_Engine"), ("Sign_Danger", -1.06, -3.75, 0.045, 181.0, (0, -3), "Sign_Danger_1"),
          ("Sign_Danger", -1.36, 1.30, 0.03, 171.0, (3, -4), "Sign_Danger_2"), ("Trolley", -26.9, -6.75, 0.26, 24.0, (97, 0), "Trolley")]
CITY = "/Game/TheDrop/City/Meshes/SM_City_"
# what others have made: the car that went over and stayed, nose down on deck B's edge, its back axle behind the bars of ours; what the wind brings
LEAF = "/Game/TheDrop/Environment/Plants/Meshes/SM_Plant_Leaves"
FOUND = ([(CITY + "CarMilano", 1.32, -5.35, -1.03, 5.0, (3.0, -66.0), "Car", 1.0)]
         + [(LEAF + k, x, y, 0.004, t, (0.0, 0.0), "Leaves_%d" % i, s) for i, (k, x, y, t, s) in enumerate((
             ("WallA", -29.6, -8.05, 0, 1.0), ("GutterA", -27.3, -8.05, 0, 0.8), ("WallA", -22.2, -8.05, 0, 0.7), ("GutterA", -18.6, 8.05, 180, 0.9), ("WallA", -15.2, -8.05, 0, 0.6), ("WallA", -11.6, 8.05, 180, 0.9),
             ("GutterA", -8.6, -8.05, 0, 0.7), ("WallA", -4.6, 8.05, 180, 1.0), ("Few", -29.9, 3.2, 40, 0.7), ("Few", -24.7, -5.6, 110, 0.8), ("Few", -9.0, -6.4, 200, 0.6), ("Few", -17.6, 6.4, 300, 0.7),
             ("Few", -3.2, 5.4, 15, 0.8), ("A", -30.0, -6.9, 70, 0.6), ("Few", -10.9, 6.6, 0, 0.6)))]
         + [(CITY + "Litter" + k, x, y, z, t, rp, "Litter_%d" % i, s) for i, (k, x, y, z, t, rp, s) in enumerate((
             ("Can", -13.55, 1.92, 0.002, 63, (0, 0), (1.15, 1.25, 0.20)), ("Can", -21.9, -7.55, 0.0, 140, (0, 0), 1.0), ("Can", -30.6, 3.85, 0.0, 20, (0, 0), 1.0), ("Cup", -27.0, 4.55, 0.0, 75, (0, 0), 1.0),
             ("Cup", -14.6, 7.55, 0.0, 210, (0, 0), (1.0, 1.0, 0.45)), ("Packet", -23.0, 7.35, 0.0, 10, (0, 0), 1.0), ("Packet", -10.55, -5.3, 0.0, 95, (0, 0), 1.0), ("Paper", -16.3, -6.9, 0.002, 33, (0, 0), 1.0),
             ("Paper", -28.0, 2.6, 0.002, 120, (0, 0), 0.8), ("Packet", -4.9, 7.6, 0.0, 250, (0, 0), 1.0), ("Can", -9.3, 7.5, 0.0, 300, (0, 0), 1.0)))])
# cracks in deck D that weep (blender/garage/td_garage_maps.py): for whoever lets drops fall there
WEEP = [(-17.25, -6.6, -17.25, -2.2), (-17.25, 0.6, -17.25, 3.1), (-11.9, 0.9, -11.3, 3.2), (-23.1, -5.2, -23.6, -2.4), (-4.0, -6.7, -4.6, -4.1), (-7.6, 4.2, -7.1, 6.6), (-28.6, -2.2, -28.0, 0.3), (-14.4, 5.0, -14.1, 6.7)]
GULLIES = [(-9.3, -6.35), (-24.9, -6.1), (-17.95, 6.2)]


def there(at, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def f(x, y, z=0.0):
        return (at[0] + 100.0 * (c * x - s * y), at[1] + 100.0 * (s * x + c * y), at[2] + 100.0 * z)
    return f


def place(at=(0.0, 0.0, 0.0), yaw=0.0, put=None, folder="Garage", yard=False):
    """Sets the car park into the open level. Returns world places as (x, y, z, yaw) in cm and degrees, and the actors the game has to work."""
    w = there(at, yaw)

    def own(cls, label, loc, rot=(0.0, 0.0, 0.0), folder=folder, tags=()):
        a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        a.set_actor_label(label)
        a.set_folder_path(folder)
        a.tags = [unreal.Name(t) for t in (MARK,) + tuple(tags)]
        return a
    put = put or own

    def mesh(m, label, x, y, z=0.0, turn=0.0, rp=(0.0, 0.0), sub="", tags=(), scale=None, collide=True):
        s = m if not isinstance(m, str) else eal.load_asset(m if m.startswith("/") else MESH + "/SM_Garage_" + m) if eal.does_asset_exist(m if m.startswith("/") else MESH + "/SM_Garage_" + m) else None
        if s is None:
            log("not there yet: %s" % m)
            return None
        a = put(unreal.StaticMeshActor, label, w(x, y, z), (rp[0], rp[1], yaw + turn), folder=folder + sub, tags=tags)
        c = a.static_mesh_component
        c.set_static_mesh(s)
        if scale:
            a.set_actor_scale3d(unreal.Vector(*scale))
        if not collide or (isinstance(m, str) and any(k in m for k in SOFT)):
            c.set_collision_profile_name("NoCollision")
        return a
    out = {}
    bare = eal.load_asset(MATS + "/MI_Garage_ColumnBare") if eal.does_asset_exist(MATS + "/MI_Garage_ColumnBare") else None
    for p in PIECES:
        a = mesh(p[0], "Garage_" + p[0] + ("_" + p[5] if len(p) > 5 else ""), *p[1:5], sub="/Concrete")
        if a is not None and bare is not None and p[0].startswith("Column") and len(p) > 5:
            for i, k in enumerate(a.static_mesh_component.static_mesh.get_editor_property("static_materials")):
                if str(k.get_editor_property("material_slot_name")) == "Column":
                    a.static_mesh_component.set_material(i, bare)
    for n in WHOLE:
        out[n] = mesh(n, "Garage_" + n, 0, 0, sub="/Things")
        if n in ("Drops", "StairGlass") and out[n] is not None:
            out[n].static_mesh_component.set_cast_shadow(False)
    for m, x, y, z, turn, rp, label in THINGS:
        out[label] = mesh(m, "Garage_" + label, x, y, z, turn, rp, "/Things")
    for m, x, y, z, turn, rp, label, k in FOUND:
        out[label] = mesh(m, "Garage_" + label, x, y, z, turn, rp, "/Things", scale=None if k == 1.0 else k if isinstance(k, tuple) else (k, k, k), collide=label == "Car")
    out["drips"] = [w(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 2.62) for x0, y0, x1, y1 in WEEP for t in (0.15, 0.4, 0.62, 0.88)]
    for i, (x, y) in enumerate(GULLIES):
        mesh("Gully", "Garage_Gully_%d" % i, x, y, 0.0, 4.0 * i, sub="/Things", collide=False)
    for label, at_, lumen, reach in (("Garage_StairLamp_Light", (-26.44, 6.05, 2.15), 26.0, 420.0), ("Garage_StairLamp_Inside", (-28.10, 6.2, 2.08), 34.0, 520.0)):      # they run off a battery of their own
        q = put(unreal.PointLight, label, w(*at_), (0.0, 0.0, yaw), folder=folder + "/Lights", tags=("GarageStairLamp",))
        c = q.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        props(c, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, light_color=unreal.Color(r=60, g=255, b=120, a=255), attenuation_radius=reach, source_radius=5.0, cast_shadows=True)
    # a column of the lost corner hangs on its bars from deck D's beam
    mesh("Column_06", "Garage_Column_06_hanging", 1.62, -7.90, -0.36, 6.0, (-5.0, 8.0), "/Concrete")
    # the lights, bay by bay from the ramp to the edge: the battens glow (their own material instances: Glow), the lamps light
    out["lights"], out["lamps"] = [[] for _ in range(4)], [[] for _ in range(4)]
    for i, x in enumerate(STRIPS):
        for r, y in enumerate(ROWS):
            hung = (i, r) == (5, 1)
            a = mesh("Strip_Hung" if hung else "Strip", "Garage_Strip_%d%s" % (i + 1, "LR"[r]), x, y, STRIP_Z, 180.0 * ((i + r) % 2), sub="/Lights", tags=("GarageStrip", "GarageBay%d" % (i // 2 + 1)))
            if a is None:
                continue
            out["lights"][i // 2].append(a)
            a.static_mesh_component.set_cast_shadow(False)          # the lamp burns inside its tube
            own_glow = MATS + "/MI_Garage_Tube_%d%s" % (i + 1, "LR"[r])
            if eal.does_asset_exist(own_glow):
                a.static_mesh_component.set_material(1, eal.load_asset(own_glow))
            if (i, r) == DEAD:
                continue
            q = put(unreal.PointLight, "Garage_Lamp_%d%s" % (i + 1, "LR"[r]), w(x - (0.05 if hung else 0.0), y, STRIP_Z - (0.40 if hung else 0.087)), (0.0, 90.0, yaw), folder=folder + "/Lights",
                    tags=("GarageLamp", "GarageBay%d" % (i // 2 + 1)))
            c = q.point_light_component                             # pitched up: a long source lies along the lamp's own Z
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            props(c, intensity_units=unreal.LightUnits.LUMENS, intensity=LUMEN * (0.8 + 0.13 * ((i * 5 + r * 3) % 4)), light_color=unreal.Color(r=245, g=250, b=236, a=255), attenuation_radius=1050.0,
                  source_length=140.0, source_radius=1.9, soft_source_radius=6.0, cast_shadows=True, volumetric_scattering_intensity=0.6)
            c.set_visibility(False)                                  # dead until the van's inverter feeds them: set Glow, make the lamp visible
            out["lamps"][i // 2].append(q)
    # nobody goes over the edge: walls one cannot see along the line of cones. Whoever goes down on a rope takes them away (tag GarageEdgeWall)
    out["edge_walls"] = []
    cube, clear = eal.load_asset("/Engine/BasicShapes/Cube"), eal.load_asset("/Game/TheDrop/Materials/M_TD_Invisible")
    for i, ((xa, ya), (xb, yb)) in enumerate(zip(EDGE[:-1], EDGE[1:])):
        L, t = math.hypot(xb - xa, yb - ya), math.degrees(math.atan2(yb - ya, xb - xa))
        a = mesh(cube, "Garage_EdgeWall_%d" % i, (xa + xb) / 2 + 0.12, (ya + yb) / 2, 1.2, t, sub="/Edge", tags=("GarageEdgeWall",), scale=(L + 0.1, 0.1, 2.4))
        a.static_mesh_component.set_material(0, clear)
        a.static_mesh_component.set_collision_profile_name("InvisibleWall")
        a.static_mesh_component.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
        out["edge_walls"].append(a)
    for i, y in enumerate((-8.13, 8.13)):                            # and nobody climbs over the parapets, rope or no rope
        a = mesh(cube, "Garage_SideWall_%d" % i, -16.2, y, 1.72, sub="/Edge", tags=("GarageSideWall",), scale=(30.0, 0.12, 1.2))
        a.static_mesh_component.set_material(0, clear)
        a.static_mesh_component.set_collision_profile_name("InvisibleWall")
        a.static_mesh_component.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
    for i, (x, y) in enumerate(EDGE[1:-1]):
        mesh("/Game/TheDrop/Props/Rescue/SM_Rescue_Cone", "Garage_Cone_%d" % i, x, y, 0.0, 37.0 * i, sub="/Edge")
    out["edge"] = [w(x, y) for x, y in EDGE]
    for k, (x, y, z, t) in PLACES.items():
        out[k] = w(x, y, z) + ((yaw + t) % 360.0,)
    out["ropes"] = [w(x, y, z) + ((yaw + t) % 360.0,) for x, y, z, t in PEGS]
    if yard:
        mesh("/Engine/BasicShapes/Cube", "Garage_Yard", -48.0, 0.0, -STOREY - 0.1, sub="/Yard", scale=(33.6, 40.0, 0.2))
    log("placed at %s, yaw %.0f" % (at, yaw))
    return out


# ------------------------------------------------------------------ the dev level
def level():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        eas.destroy_actors([a for a in eas.get_all_level_actors() if MARK in [str(t) for t in a.tags]])
    else:
        les.new_level(LEVEL)
    d = place((0.0, 0.0, 0.0), 0.0, yard=True)
    dusk()
    if os.environ.get("TD_GARAGE_SIZES"):
        for p in os.environ["TD_GARAGE_SIZES"].split(","):
            s = eal.load_asset(p) if eal.does_asset_exist(p) else None
            if s is not None:
                b = s.get_bounding_box()
                log("size %s (%.0f %.0f %.0f) to (%.0f %.0f %.0f)" % (p.rsplit("/", 1)[-1], b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))
    les.save_current_level()
    log({k: v for k, v in d.items() if isinstance(v, tuple)})
    return d


def dusk():
    """An overcast evening in the rain: the city's own rain cloud on its dome, no sun, a little mist. TD_Dusk holds the weather (td_ue_look.py with TD_AS_PLAYED=1 reads it)."""
    def one(cls, label, loc=(0, 0, 3000), rot=(0, 0, 0)):
        a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        a.set_actor_label(label)
        a.set_folder_path("Dusk")
        a.tags = [unreal.Name(MARK)]
        return a
    dome = one(unreal.StaticMeshActor, "DuskDome", (0, 0, 0))
    c = dome.static_mesh_component
    c.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Sphere"))
    c.set_material(0, eal.load_asset("/Game/TheDrop/Weather/M_TD_OvercastSky"))
    dome.set_actor_scale3d(unreal.Vector(60000.0, 60000.0, 60000.0))
    c.set_collision_profile_name("NoCollision")
    c.set_cast_shadow(False)
    one(unreal.SkyAtmosphere, "DuskAir")
    s = one(unreal.SkyLight, "DuskSky").get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    props(s, real_time_capture=True, intensity=1.0, light_color=unreal.Color(r=214, g=228, b=255, a=255), lower_hemisphere_is_black=True)
    f = one(unreal.ExponentialHeightFog, "DuskFog", (0, 0, -3000)).get_component_by_class(unreal.ExponentialHeightFogComponent)
    props(f, fog_density=0.018, fog_height_falloff=0.012, fog_max_opacity=0.96, fog_inscattering_luminance=unreal.LinearColor(0.42, 0.48, 0.56, 1.0),
          sky_atmosphere_ambient_contribution_color_scale=unreal.LinearColor(0, 0, 0, 1), directional_inscattering_luminance=unreal.LinearColor(0, 0, 0, 1))
    n = one(unreal.TDNightLevel, "TD_Dusk")
    props(n, rain=0.8, wetness=0.9, puddles=0.7, gloom=1.0, night=0.0, blackout=0.0)
    eye = one(unreal.PostProcessVolume, "DuskEye")
    eye.set_editor_property("unbound", True)
    st = eye.get_editor_property("settings")
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM), ("auto_exposure_bias", -0.6), ("auto_exposure_low_percent", 20.0), ("auto_exposure_high_percent", 90.0),
                 ("auto_exposure_min_brightness", -3.0), ("auto_exposure_max_brightness", 8.0)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    eye.set_editor_property("settings", st)


if __name__ == "__main__" or os.environ.get("TD_GARAGE_RUN") == "1":
    try:
        if MODE != "level":
            assets()
        if MODE != "assets":
            level()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
