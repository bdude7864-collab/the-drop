"""THE DROP - where the last looter on Dalton Street works (Layer 2), after blender/td_fire_bake.py -- scrap and blender/td_l2_prints.py.

  q.ue("unreal/Python/td_ue_l2_looter.py", tag="[TD l2 looter]", who="...", env={"TD_L2_LOOTER": "assets"}, level=False)
  q.ue("unreal/Python/td_ue_l2_looter.py", tag="[TD l2 looter]", who="...", env={"TD_L2_LOOTER": "level"})
  q.ue("unreal/Python/td_ue_l2_looter.py", tag="[TD l2 looter]", who="...", env={"TD_L2_LOOTER": "probe"})       measures the ground, changes nothing

  assets   export/fire/T_Fire_ScrapKit_* and the meshes of TD_Fire_scrap.json, export/L2/T_L2_Clay*_BC.png -> /Game/TheDrop/Environment/L2
  level    puts a sheet of hoarding on bricks under Looter_LastLight in L_L2_DaltonStreet, a second one on the slope in front of him, his work round him
           (tag TD_L2_LooterKit; a new run replaces it), and stands him on the boards. Run it again after td_ue_dalton.py, which puts him back on the
           bare ground.

The set piece is called "the last light": his head torch is the only light left on Dalton Street, and light is what the Glims come for. So the tripod lamp
lies there dead, its battery pulled out. Do not add a light here.

He kneels on his right knee facing the actor's forward, with the pipe across his left knee and the saw in his right hand. Places are given from him: metres
ahead of him, metres to his right, degrees clockwise from his view. Nothing lies parallel to anything.
"""
import json
import math
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_UE_FIRE_NO_RUN"] = "1"
import td_ue_fire_engine as F  # noqa: E402

TAG = "[TD l2 looter]"
F.TAG = TAG
ROOT, SRC = F.ROOT, F.SRC
L2 = "/Game/TheDrop/Environment/L2"
LEVEL = "/Game/TheDrop/Maps/L_L2_DaltonStreet"
LAYOUT = os.path.join(ROOT, "export", "L2", "TD_L2_Dalton_layout.json")
MARK, WHO = "TD_L2_LooterKit", "Looter_LastLight"
STAND = 95.0                                    # td_ue_dalton.py spawns him this far over the ground
SEEN_FROM = (1792.3, -1357.0, -8938.0)          # the eyes of a player who starts the set piece: Bus 41 has to hide him from there
DARK = "/Game/TheDrop/Props/FireEngine/Materials/M_Fire_LensScene"            # a lamp's face with nothing behind it
FLOOR = (0.06, -0.04, 97.0)                     # the sheet he kneels on, its long side across his view
SLOPE = (1.24, -0.46, 76.0)                     # the one in front of him, laid on the slope, its edge under the first
# mesh, ahead, right, turn, size, where it lies (floor, slope, ground), solid
THINGS = [
    ("SM_L2_Filings", 0.36, 0.13, 25.0, 1.0, "floor", False),
    ("SM_L2_PipeWrench", -0.30, 0.52, 128.0, 1.0, "floor", False),
    ("SM_L2_BoltCutters", 0.38, -0.66, 33.0, 1.0, "floor", False),
    ("SM_L2_StripCable", -0.08, -0.84, 205.0, 0.75, "floor", False),
    ("SM_L2_ScrapBag", -0.14, 0.94, 40.0, 1.0, "floor", True),
    ("SM_L2_CutCopper", 1.16, -0.50, 58.0, 1.0, "slope", False),
    ("SM_L2_GutBoiler", 1.04, 1.34, -62.0, 1.0, "ground", True),
    ("SM_L2_Holdall", -1.08, -1.12, 47.0, 1.0, "ground", True),
    ("SM_L2_LampPack", 1.02, -1.72, 160.0, 1.0, "ground", False),
]
LAMP = (2.05, -2.25, -158.0)                    # its feet; it has fallen on its back towards him
LAMP_X, LAMP_Z, LAMP_UP = (-0.2199, 0.0012, 0.9755), (-0.9755, 0.0010, -0.2199), 46.8       # how SM_L2_WorkLight lies on its two heads and one foot
CLAY = (("ClayPrints", 0.24, 0.50, -7.0, 1.60, 0.80), ("ClayKnee", 0.05, 0.07, 6.0, 0.80, 0.80))      # picture, ahead, right, turn, long, wide (metres)
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
V = unreal.Vector


def log(m):
    unreal.log("%s %s" % (TAG, m))


def assets():
    with open(os.path.join(SRC, "TD_Fire_scrap.json")) as f:
        man = json.load(f)
    F.textures(["ScrapKit"])
    mi = F.instance("M_Fire_ScrapKit", eal.load_asset(F.MAT_DIR + "/M_Fire_Worn"))
    for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
        mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_ScrapKit_" + t))
    for p, v in (("TreadAmt", 0.0), ("DetailAmt", 0.6), ("WetAmt", 0.4)):
        mel.set_material_instance_scalar_parameter_value(mi, p, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    F.DIRS["scrap"] = L2
    F.meshes("scrap", man)
    parent = eal.load_asset("/Game/TheDrop/Environment/Court/Materials/M_Court_DecalFlat")
    for n in ("ClayPrints", "ClayKnee"):
        png, name = os.path.join(ROOT, "export", "L2", "T_L2_%s_BC.png" % n), "T_L2_%s_BC" % n
        path = L2 + "/Textures/" + name
        if not F.current(png, path):
            t = F.run_import(png, L2 + "/Textures", name)
            F.put(t, "compression_settings", unreal.TextureCompressionSettings.TC_BC7)                  # the alpha is where the clay lies
            eal.save_loaded_asset(t)
        p = L2 + "/Materials/MI_L2_" + n
        m = eal.load_asset(p) if eal.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_L2_" + n, L2 + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(m, parent)
        mel.set_material_instance_texture_parameter_value(m, "BC", eal.load_asset(path))
        mel.set_material_instance_scalar_parameter_value(m, "Rough", 0.36)                              # it is still wet
        mel.update_material_instance(m)
        eal.save_loaded_asset(m)
    log("assets are in")


def ready():
    """Meshes are compiled in the background after loading and cannot be hit until they are done: asking for a number waits for each."""
    sms, seen = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem), set()
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is not None and m.get_path_name() not in seen:
                seen.add(m.get_path_name())
                sms.get_number_verts(m, 0)


def level(write):
    les, eas, ml = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.MathLibrary
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    old = [a for a in eas.get_all_level_actors() if MARK in [str(t) for t in a.tags]]
    if old and write:
        eas.destroy_actors(old)
        old = []
    ready()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    him = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == WHO), None)
    if him is None:
        raise RuntimeError(WHO + " is not in the level")
    with open(LAYOUT) as f:
        item = next(i for i in json.load(f)["actors"] if i["name"] == WHO)
    P = V(*item["loc_cm"])
    yaw = unreal.Quat(*item["quat"]).rotator().yaw
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))         # ahead; to his right is (-fy, fx)

    def trace(a, b, skip=()):
        hit = unreal.SystemLibrary.line_trace_single(world, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [him] + list(skip) + old, unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit is not None else (False,)
        return t if t[0] else None

    def xy(ahead, right):
        return P.x + 100.0 * (fx * ahead - fy * right), P.y + 100.0 * (fy * ahead + fx * right)

    def ground(ahead, right):
        x, y = xy(ahead, right)
        t = trace(V(x, y, P.z + 250.0), V(x, y, P.z - 300.0))
        return t[4].z if t else P.z
    for i in range(9):
        a = -1.2 + 0.4 * i
        log("ground %.1f m ahead, from 1.6 m left to 1.6 m right (cm): %s" % (a, [round(ground(a, -1.6 + 0.4 * j) - P.z) for j in range(9)]))
    if not write:
        return

    def plane(a, r, da, dr, turn, n=5):
        """The ground under a piece of da x dr metres as a plane: its height over the middle (cm, world) and its normal."""
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        S = []
        for i in range(n):
            for j in range(n):
                u, w = da * (i / (n - 1) - 0.5), dr * (j / (n - 1) - 0.5)
                S.append((a + c * u - s * w, r + s * u + c * w))
        H = [ground(*q) for q in S]
        ma, mr, mh = (sum(q) / len(S) for q in ([p[0] for p in S], [p[1] for p in S], H))
        aa, ar, rr, ah, rh = 0.0, 0.0, 0.0, 0.0, 0.0
        for (p, q), h in zip(S, H):
            p, q, h = p - ma, q - mr, (h - mh) / 100.0
            aa, ar, rr, ah, rh = aa + p * p, ar + p * q, rr + q * q, ah + p * h, rh + q * h
        d = aa * rr - ar * ar
        ga, gr = (ah * rr - rh * ar) / d, (rh * aa - ah * ar) / d
        nrm = ml.normal(V(-(ga * fx - gr * fy), -(ga * fy + gr * fx), 1.0))
        return mh, nrm, lambda p, q: mh + 100.0 * (ga * (p - ma) + gr * (q - mr))

    def facing(turn, nrm=V(0, 0, 1)):
        a = math.radians(yaw + turn)
        return ml.make_rot_from_zx(nrm, V(math.cos(a), math.sin(a), 0.0))
    made = []

    def down(mesh, label, at, rot, solid, size=1.0):
        m = eal.load_asset(L2 + "/" + mesh)
        if m is None:
            unreal.log_warning("%s %s is not imported" % (TAG, mesh))
            return None
        a = eas.spawn_actor_from_object(m, V(*at), rot)
        a.set_actor_label(label)
        a.set_folder_path("L2/Looter")
        a.set_editor_property("tags", [unreal.Name(MARK)])
        if size != 1.0:
            a.set_actor_scale3d(V(size, size, size))
        if not solid:
            a.get_component_by_class(unreal.StaticMeshComponent).set_collision_profile_name("NoCollision")
        made.append(a)
        return a
    # ---- the sheet he kneels on: level, clear of the ground under him; the slope runs in over its far corner
    under = [ground(-0.60 + 0.115 * i, -0.38 + 0.19 * j) for i in range(11) for j in range(5)]
    top = max(under) + 2.0
    log("the boards lie %.0f cm over his old place, up to %.0f cm over the ground at their back" % (top - P.z, top - ground(-0.5, -1.1)))
    lean = ml.normal(V(0.007 * fx + 0.006 * fy, 0.007 * fy - 0.006 * fx, 1.0))                 # not quite level
    down("SM_L2_KneelBoard", "Looter_Board_1", (*xy(FLOOR[0], FLOOR[1]), top - 20.0), facing(FLOOR[2], lean), True)
    h, slope, on_slope = plane(SLOPE[0], SLOPE[1], 2.3, 1.1, SLOPE[2])
    x, y = xy(SLOPE[0], SLOPE[1])
    down("SM_L2_KneelBoard", "Looter_Board_2", (x - 14.5 * slope.x, y - 14.5 * slope.y, h - 14.5 * slope.z), facing(SLOPE[2], slope), True)       # its face 5.5 cm over the ground's mean
    for mesh, a, r, t, size, where, solid in THINGS:
        x, y = xy(a, r)
        if where == "floor":
            z, n = top + 0.15, lean
        elif where == "slope":
            z, n = on_slope(a, r) + 5.8, slope
        else:
            z, n, _ = plane(a, r, 0.6, 0.6, t, 4)
            z += 1.0
        rot = facing(t, n)
        if mesh == "SM_L2_ScrapBag":                                           # it leans against nothing much
            rot = ml.compose_rotators(unreal.Rotator(roll=4.0, pitch=-3.0, yaw=0.0), rot)
        down(mesh, "Looter_" + mesh[6:], (x, y, z), rot, solid, size)
    # ---- the lamp, dead, on its back
    a, r, t = LAMP
    z, n, _ = plane(a - 0.55, r + 0.45, 1.7, 0.8, t, 5)
    x, y = xy(a, r)
    lamp = down("SM_L2_WorkLight", "Looter_DeadLamp", (x, y, ground(a, r) + LAMP_UP - 3.0), ml.compose_rotators(ml.make_rot_from_xz(V(*LAMP_X), V(*LAMP_Z)), facing(t, n)), True)
    if lamp is not None:
        c = lamp.get_component_by_class(unreal.StaticMeshComponent)
        i, dark = c.get_material_index("M_L2_LED"), eal.load_asset(DARK) if eal.does_asset_exist(DARK) else None
        if i >= 0 and dark is not None:
            c.set_material(i, dark)
        log("the lamp's faces: slot %d now %s" % (i, dark.get_name() if dark else "unchanged"))
    # ---- clay off his boots
    for n, a, r, t, long_, wide in CLAY:
        m = eal.load_asset(L2 + "/Materials/MI_L2_" + n)
        q = math.radians(yaw + t + 90.0)                                       # the picture's foot is on his right, its right edge ahead
        d = eas.spawn_actor_from_class(unreal.DecalActor, V(*xy(a, r), top))
        d.set_actor_rotation(ml.make_rot_from_xy(V(0, 0, -1), V(math.cos(q), math.sin(q), 0.0)), False)
        d.set_actor_label("Looter_" + n)
        d.set_folder_path("L2/Looter")
        d.set_editor_property("tags", [unreal.Name(MARK)])
        c = d.get_editor_property("decal")
        c.set_editor_property("decal_material", m)
        c.set_editor_property("decal_size", V(7.0, 50.0 * wide, 50.0 * long_))
        c.set_editor_property("sort_order", 3)
        made.append(d)
    him.set_actor_location(V(P.x, P.y, top + STAND), False, True)
    ready()
    for name, z in (("head", top + 180.0), ("knees", top + 40.0)):
        t = trace(V(*SEEN_FROM), V(P.x, P.y, z), made)
        m = t[10].get_editor_property("static_mesh") if t and isinstance(t[10], unreal.StaticMeshComponent) else None
        log("from the set piece's place his %s: %s" % (name, "hidden by %s, %.0f cm before him" % (m.get_name() if m else "something", (t[4] - V(P.x, P.y, z)).length()) if t else "IN SIGHT"))
    log("%d things put down; he stands at (%.0f, %.0f, %.0f); saved %s" % (len(made), P.x, P.y, top + STAND, les.save_current_level()))


if not os.environ.get("TD_L2_LOOTER_NO_RUN"):
    try:
        what = os.environ.get("TD_L2_LOOTER", "probe").split(",")
        if "assets" in what:
            assets()
        if "level" in what or "probe" in what:
            level("level" in what)
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
