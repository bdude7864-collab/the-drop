"""THE DROP - mission 1.6's level, L_M1_Aftershock: the front of Halloran Court at night, its west balconies as they will lie, and the hollow under the
fallen stair where Theo Mercer lies.

    TD_AFTER=assets,level (default both). The night, the site and the people come from td_ue_edge.py through td_ue_bus41.py, as in 1.4 and 1.5.

  q.ue("unreal/Python/td_ue_aftershock.py", tag="[TD after]", who="lead", level=True, env={"TD_AFTER": "level"}, timeout=1200)

The hollow is a place of its own, 14 m under the street: H(u, v, w) in metres, u along the way in (0 at the gap), v towards the wall that still
stands (it is at 1.95), w up from the floor. The crawl between it and the gap outside is a pair of TDSqueeze.
"""
import math
import os
import random
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_BUS41_NO_RUN"] = "1"
import td_ue_bus41 as B  # noqa: E402

E, F = B.E, B.F
TAG = "[TD after]"
E.TAG = F.TAG = B.H.TAG = B.TAG = TAG
E.MARK = "TD_M16"
E.LEVEL = B.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M1_Aftershock"
V, R, eal, eas, les = unreal.Vector, unreal.Rotator, B.eal, B.eas, B.les
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
AFTER = "/Game/TheDrop/Environment/Aftershock"
HC, RIM, HOLE = "/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_", "/Game/TheDrop/Environment/Rim/Meshes/SM_Rim_", "/Game/TheDrop/Environment/Hole/Meshes/SM_Hole_Rock_"
HOME, HMAT, HCM = "/Game/TheDrop/Props/Home/Meshes/SM_Home_", "/Game/TheDrop/Props/Home/Materials/", "/Game/TheDrop/Materials/HC/"
COURT, KIT = "/Game/TheDrop/Environment/Court/Meshes/SM_Court_", B.RESCUE + "/SM_Rescue_"
CUBE = "/Engine/BasicShapes/Cube"
DOOR = (7760.0, 40.0)                     # the door of the Court, on the pavement
PLAYER = ((7420.0, 1060.0), -83.0)        # across the road from it
FALLS, BEFORE, LATER = "TD_M16_Falls", "TD_M16_Before", "TD_M16_After"
O = (7300.0, 1500.0, -1400.0)
WALL = 1.95


def H(u, v, w):
    return (O[0] + 100.0 * u, O[1] + 100.0 * v, O[2] + 100.0 * w)


def ground(x, y, guess=0.0):
    """The street there: what somebody would stand on."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    h = unreal.SystemLibrary.line_trace_single(w, V(x, y, 130.0), V(x, y, -90.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    p = h.to_tuple() if h is not None else None
    return p[4].z if p is not None and p[0] else guess


def piece(path, label, at, rot=(0.0, 0.0, 0.0), folder="After/Hollow", tags=(), scale=1.0, mats=None, collide=True, loose=False):
    """rot: roll, pitch, yaw. loose: it is moved while the game runs."""
    a = E.mesh(path, label, at, 0.0, folder, tags, scale, mats, collide)
    if a is None:
        unreal.log_warning("%s %s is not there" % (TAG, path))
        return None
    a.set_actor_rotation(R(roll=rot[0], pitch=rot[1], yaw=rot[2]), False)
    if loose:
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return a


def spot(label, name, verb, at, hold, half, **kw):
    a = E.put(unreal.TDMissionSpot, "After_" + label, at, folder="After/Play")
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half), **kw)
    return a


# ------------------------------------------------------------------ once
def assets():
    """The splint and the door frame (blender/after/td_splint.py, td_frame.py)."""
    slots = {"M_After_Wood": "MH_WoodPine", "M_After_Tape": "MH_FabGrey"}
    F.DIRS["after"] = AFTER
    for name in ("SM_After_Splint", "SM_After_Frame"):
        task, ui = unreal.AssetImportTask(), unreal.FbxImportUI()
        for k, v in (("import_materials", False), ("import_textures", False), ("import_mesh", True), ("import_as_skeletal", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH), ("automated_import_should_detect_type", False)):
            ui.set_editor_property(k, v)
        for k, v in (("combine_meshes", True), ("one_convex_hull_per_ucx", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)):
            ui.static_mesh_import_data.set_editor_property(k, v)
        if name == "SM_After_Frame":      # written by the home kit's library: read the way that kit is read
            for k, v in (("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True)):
                ui.static_mesh_import_data.set_editor_property(k, v)
        for k, v in (("filename", os.path.join(ROOT, "export", "after", name + ".fbx")), ("destination_path", AFTER), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
            task.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        m = eal.load_asset(AFTER + "/" + name)
        for i, s in enumerate(m.get_editor_property("static_materials")):
            slot = str(s.get_editor_property("material_slot_name"))
            m.set_material(i, eal.load_asset(HMAT + slots.get(slot, slot)))
        eal.save_loaded_asset(m)
        b = m.get_bounding_box()
        unreal.log("%s %s is %.0f x %.0f x %.0f cm, %d materials, %d triangles" % (TAG, name, b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z, len(m.get_editor_property("static_materials")),
                                                                                          m.get_num_triangles(0)))


# ------------------------------------------------------------------ the street
def street():
    mats = {"sodium": E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0), "face": E.glow_material("M_Edge_Flood", E.FLOOD, 90.0), "amber": E.glow_material("M_Edge_Amber", E.AMBER, 20.0),
            "red": E.glow_material("M_Edge_StandInRed", (120, 12, 10), 0.0), "steel": E.glow_material("M_Edge_Steel", (150, 152, 150), 0.0)}
    E.FLOODS = [E.FLOODS[0], ((9150.0, 420.0), (7640.0, -40.0, 520.0), 6400.0, 27.0), ((6990.0, 930.0), (7620.0, -20.0, 330.0), 3000.0, 38.0)]
    E.night(mats["sodium"])
    E.floods(mats["face"], mats["steel"])
    E.vehicles(mats)
    E.WAYS.clear()
    E.PEOPLE = [("Captain", "Ruiz", (7105.0, 700.0, 0.0), -42.0, "Watch Manager Ruiz", ""), ("Moss", "Moss", (6398.0, -560.0, 0.0), 40.0, "Moss", ""),
                ("Crew_Pump", "Hale", (8170.0, 640.0, 0.0), -128.0, "Firefighter Hale", ""), ("Crew_Cordon", "Osei", (8085.0, 745.0, 0.0), -140.0, "Firefighter Osei", "")]
    folk = E.people()
    E.SITE.dress(vars(E))
    x, y = PLAYER[0]
    E.put(unreal.PlayerStart, "PlayerStart_After", (x, y, ground(x, y) + 98.0), (0.0, 0.0, PLAYER[1]), "After/Play")
    got = {}
    for cls, label, at in (("TDNightLevel", "TD_Night", (4600.0, 0.0, 300.0)), ("TDEmergencyLights", "TD_Beacons", (4700.0, 0.0, 300.0)), ("TDRopeTestHarness", "TD_Rope", (4800.0, 0.0, 300.0))):
        got[cls] = E.put(getattr(unreal, cls), label, at, folder="After/Play")
    got["TDRopeTestHarness"].set_editor_property("show_readout", False)
    had = [str(n) for n in got["TDNightLevel"].get_editor_property("hide_meshes")]
    E.props(got["TDNightLevel"], hide_meshes=[unreal.Name(n) for n in had + [k for k in E.NOT_YET if k not in had]])
    mx, my = 6466.0, -452.0
    E.put(unreal.TDRadioBase, "Mast", (mx, my, E.GROUND.z(mx, my) + 150.0), (0.0, 0.0, 40.0), "After/Play")
    # tape across the pavement, so that nobody stands where it is going to come down
    for i in range(5):
        tx = 7005.0 + 299.0 * i
        z = ground(tx, 415.0)
        piece(KIT + "TapePost", "Tape_Post_%d" % i, (tx, 415.0, z), (0.0, 0.0, 30.0 * i), "After/Street", (BEFORE,), loose=True)
        if i < 4:
            piece(KIT + "Tape_" + "ABCA"[i], "Tape_%d" % i, (tx, 415.0, z), (0.0, 0.0, 0.0), "After/Street", (BEFORE,), collide=False, loose=True)
    wall = piece(CUBE, "Tape_Stop", (7570.0, 425.0, 120.0), (0.0, 0.0, 0.0), "After/Street", (BEFORE,), scale=(12.4, 0.12, 3.0), loose=True)
    wall.set_actor_hidden_in_game(True)
    return folk


def heap():
    """How the balconies of the west column lie, and what they have brought with them. Everything here falls into its place while the game runs (tag TD_M16_Falls), or is
    there once the dust has come over it (TD_M16_After)."""
    g = ground(7480.0, 260.0)
    bal = HC + "Balcony"
    # the lowest leans against the wall over the window: under it one gets in. The others came down on and in front of it
    ends = [((7336.0, 12.0, g + 205.0), (51.0, 0.0, 2.0)), ((7302.0, 236.0, g + 30.0), (13.0, 5.0, -15.0)), ((7768.0, 305.0, g + 92.0), (171.0, -4.0, 172.0)), ((7452.0, 372.0, g + 58.0), (24.0, -11.0, 27.0)), ((7655.0, 150.0, g + 126.0), (57.0, 9.0, -34.0))]
    out = []
    for i, (at, rot) in enumerate(ends):
        out.append(unreal.Transform(V(*at), R(roll=rot[0], pitch=rot[1], yaw=rot[2])))
        if os.environ.get("TD_AFTER_SHOW"):
            piece(bal, "Show_Balcony_%d" % i, at, rot, "After/Show")
    rng = random.Random(162)
    n = [0]

    def clear(x, y):
        """The way to the gap stays free."""
        return not (x < 7352.0 and y < 205.0) and not (7330.0 < x < 7480.0 and y < 96.0)

    def drop(path, x, y, up, rot, scale=1.0, falls=True):
        n[0] += 1
        solid = B.solid(path)
        a = piece(path, "Heap_%03d" % n[0], (x, y, ground(x, y) + up), rot, "After/Heap", (FALLS if falls else LATER,), scale, None, True, True)
        if a is not None and solid is not None:
            a.static_mesh_component.set_static_mesh(solid)
        return a

    # what lies underneath: bricks, mortar and plaster in a flat cone, seen when the dust thins
    for x, y, up, s in ((7455.0, 225.0, 4.0, 1.0), (7590.0, 185.0, 12.0, 1.15), (7725.0, 245.0, 8.0, 1.1), (7520.0, 345.0, 2.0, 1.0), (7660.0, 372.0, 2.0, 0.95), (7840.0, 175.0, 2.0, 0.95), (7385.0, 335.0, 0.0, 0.8), (7575.0, 262.0, 30.0, 1.0), (7690.0, 160.0, 28.0, 0.95)):
        drop(HOLE + "Bricks", x, y, up, (rng.uniform(-7, 7), rng.uniform(-7, 7), rng.uniform(0, 360)), s, False)
    for x, y, up, s in ((7480.0, 285.0, 10.0, 1.5), (7640.0, 280.0, 22.0, 1.7), (7780.0, 330.0, 4.0, 1.5), (7560.0, 400.0, 0.0, 1.4), (7905.0, 230.0, 0.0, 1.3), (7345.0, 300.0, 0.0, 1.1)):
        drop(HOME + "Debris_Heap", x, y, up, (rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(0, 360)), s, False)
    for i in range(9):
        x, y = rng.uniform(7120.0, 8080.0), rng.uniform(300.0, 560.0)
        drop(RIM + "Crumbs_" + rng.choice("ABC"), x, y, 0.6, (0.0, 0.0, rng.uniform(0, 360)), rng.uniform(1.0, 1.7), False)
    # what one sees coming: the big pieces first, then what fills the gaps
    big = [("Floor_Broken_A", 7575.0, 175.0, 46.0, 0.52), ("Floor_Broken_B", 7500.0, 128.0, 30.0, 0.40), ("Floor_Broken_C", 7700.0, 215.0, 44.0, 0.46), ("Floor_Broken_B", 7625.0, 300.0, 42.0, 0.34), ("Floor_Broken_A", 7770.0, 120.0, 22.0, 0.42),
           ("Floor_Broken_C", 7462.0, 268.0, 30.0, 0.30), ("Floor_Broken_B", 7880.0, 245.0, 14.0, 0.36), ("Rubble_Brick_A", 7540.0, 260.0, 44.0, 1.0), ("Rubble_Brick_A", 7680.0, 90.0, 34.0, 1.1), ("Rubble_Brick_A", 7400.0, 300.0, 12.0, 0.9),
           ("Rubble_Brick_A", 7800.0, 330.0, 14.0, 1.0), ("Rubble_Brick_A", 7625.0, 395.0, 16.0, 1.05), ("Floor_Broken_A", 7365.0, 388.0, 8.0, 0.24), ("Rubble_Brick_A", 7930.0, 130.0, 2.0, 0.95), ("Floor_Broken_C", 7945.0, 335.0, 6.0, 0.26), ("WallStub", 7590.0, 95.0, 34.0, 1.0)]
    for what, x, y, up, s in big:
        if what == "WallStub":
            drop(HOME + "WallStub_RC", x, y, up, (72.0, 14.0, 130.0), s)
            continue
        yaw = rng.uniform(0, 360)
        c = math.radians(yaw)
        # a slab's origin is at its corner: it is set by its middle
        dx, dy = (150.0 * s, -135.0 * s) if "Floor" in what else (0.0, 0.0)
        drop(HC + what, x - dx * math.cos(c) + dy * math.sin(c), y - dx * math.sin(c) - dy * math.cos(c), up, (rng.uniform(-22, 22), rng.uniform(-22, 22), yaw), (s, s, min(1.0, s * 1.7)) if "Floor" in what else s)
    # a sash that came out of its hole, face down in the gutter
    drop(HC + "Window_DH", 8010.0, 400.0, -6.0, (-84.0, 2.0, 214.0), 0.9)
    drop(HOME + "Radiator_A", 7485.0, 440.0, 4.0, (84.0, 0.0, 118.0))
    drop(HOME + "Airer_A", 7800.0, 445.0, 2.0, (0.0, 78.0, 40.0))
    drop(HOME + "HousePlant_A", 7410.0, 448.0, 2.0, (96.0, 0.0, 14.0))
    for i in range(34):
        a, r = rng.uniform(0.0, math.pi), abs(rng.gauss(0.0, 0.55))
        x, y = 7610.0 + 420.0 * min(r + 0.2, 1.25) * math.cos(a), 110.0 + 400.0 * min(r + 0.12, 1.15) * math.sin(a)
        if not clear(x, y):
            continue
        near = max(0.0, 1.0 - math.hypot((x - 7610.0) / 420.0, (y - 110.0) / 400.0))
        what = rng.choice((HOLE + "BrickA", HOLE + "BrickB", RIM + "Chunk_A", RIM + "Chunk_B", RIM + "Chunk_E", RIM + "Chunk_F", HOLE + "BrickA", HOLE + "BrickC", HOME + "Debris_Board", HOME + "Debris_Board_B"))
        drop(what, x, y, 3.0 + 52.0 * near + rng.uniform(-3, 3), (rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(0, 360)), rng.uniform(0.9, 1.5) if "Rock" in what else 1.0)
    unreal.log("%s %d pieces in the heap, the pavement at %.0f" % (TAG, n[0], g))
    return out, g


# ------------------------------------------------------------------ the hollow
def hollow():
    rng = random.Random(61)
    dark, lobby, ceil, quarry = eal.load_asset(HCM + "M_HC_BrokenCore"), eal.load_asset(HMAT + "MW_PaintLobby"), eal.load_asset(HMAT + "MC_Nicotine"), eal.load_asset(HMAT + "MF_Quarry")
    # the dark round it: nothing of the street or the sky comes in
    for l, at, s in (("Top", H(5.2, -0.4, 3.75), (13.0, 7.4, 0.5)), ("Under", H(5.2, -0.4, -0.62), (13.0, 7.4, 0.6)), ("Left", H(5.2, -3.1, 1.4), (13.0, 0.5, 5.2)), ("Right", H(5.2, 2.62, 1.4), (13.0, 0.5, 5.2)),
                     ("Near", H(-1.55, -0.4, 1.4), (0.5, 7.4, 5.2)), ("Far", H(11.4, -0.4, 1.4), (0.5, 7.4, 5.2))):
        piece(CUBE, "Hollow_Dark_" + l, at, scale=s, mats={0: dark})
    for i in range(4):
        for j in range(2):
            piece(HC + "Floor", "Hollow_Floor_%d%d" % (i, j), H(-0.9 + 3.0 * i, 2.1 - 3.0 * j, -0.25), mats={0: quarry})
    for i in range(4):
        piece(HC + "Partition", "Hollow_Wall_%d" % i, H(-0.9 + 3.0 * i, WALL + 0.12, 0.0), mats={0: lobby})
    # the ceiling that came down, in four pieces: held up by the wall on one side, by what it fell on at the other. The third is the one over him
    slabs = {}

    def fallen(label, kind, u, high, lean, back=False, loose=False):
        """A piece of floor, its high edge at the wall. u: where its broken edge begins; that edge looks towards the way in, or away from it (back)."""
        at, yaw, p = (H(u, WALL - 0.02, high), 90.0, lean) if back else (H(u, WALL - 0.02, high), -90.0, -lean)
        if back:      # its far corner is the origin then: down along the slope
            at = H(u, WALL - 0.02 - 3.0 * math.cos(math.radians(lean)), high - 3.0 * math.sin(math.radians(lean)))
        a = piece(HC + "Floor_Broken_" + kind, "Hollow_Slab_" + label, at, (0.0, p, yaw), mats={1: ceil}, loose=loose, collide=False)
        # its own hull reaches down to the ends of the bent bars: he is stopped by the slab itself
        c = a.get_actor_transform().transform_location(V(150.0, -108.0, 12.5))
        s = piece(CUBE, "Hollow_Stop_" + label, (c.x, c.y, c.z), (0.0, p, yaw), scale=(3.0, 2.16, 0.25))
        s.set_actor_hidden_in_game(True)
        return a

    # held up by the wall on one side, by what they fell on at the other. C is the one over him
    fallen("A", "A", 2.35, 2.36, 27.0)
    slabs["B"] = fallen("B", "B", 5.05, 1.70, 14.0)
    fallen("B2", "C", 3.30, 1.685, 14.0, True)
    slabs["C"] = fallen("C", "C", 8.45, 2.30, 24.0, False, True)
    fallen("D", "A", 11.0, 1.74, 27.0)
    for i, (u, w, s) in enumerate(((2.45, 2.18, 0.36), (5.62, 1.98, 0.30), (8.42, 2.06, 0.32))):
        piece(HOME + "Ceiling_Hanging", "Hollow_Laths_%d" % i, H(u, 1.02, w), (0.0, 0.0, 90.0), scale=(0.75, 0.75, s), collide=False)
    # the low side: what it fell on
    low = [("B", 0.6, -1.0, 0.30, 25, 0.5), ("br", 1.5, -0.55, 0.0, 40, 1.0), ("A", 2.5, -0.95, 0.28, 200, 0.46), ("br", 3.4, -0.62, 0.0, 120, 0.95), ("C", 4.3, -0.95, 0.22, 75, 0.42), ("br", 5.0, -0.95, 0.10, 95, 1.1), ("B", 5.9, -1.0, 0.30, 300, 0.48), ("br", 6.7, -0.72, 0.0, 15, 1.0),
           ("A", 7.6, -1.05, 0.34, 250, 0.5), ("br", 8.6, -0.35, 0.0, 160, 1.05), ("C", 9.3, -0.4, 0.30, 60, 0.5), ("br", 9.5, 0.55, 0.0, 200, 1.0), ("B", 10.0, 1.1, 0.42, 30, 0.55), ("br", 9.75, 1.6, 0.0, 280, 1.0), ("br", 10.1, 0.9, 0.55, 80, 1.1),
           ("C", -0.75, 0.1, 0.36, 80, 0.42), ("br", -0.6, 1.78, 0.0, 10, 0.9), ("br", -0.75, 0.42, 0.52, 77, 1.0), ("A", -0.9, 1.1, 1.30, 95, 0.40), ("br", -0.95, 1.55, 0.95, 140, 0.9)]
    for i, (what, u, v, w, yaw, s) in enumerate(low):
        tip = (rng.uniform(-16, 16), rng.uniform(-16, 16), yaw)
        if what == "br":
            piece(HC + "Rubble_Brick_A", "Hollow_Low_%02d" % i, H(u, v, w), tip, scale=s)
        else:
            c = math.radians(yaw)
            dx, dy = 1.5 * s, -1.35 * s
            piece(HC + "Floor_Broken_" + what, "Hollow_Low_%02d" % i, H(u - dx * math.cos(c) + dy * math.sin(c), v - dx * math.sin(c) - dy * math.cos(c), w), tip, scale=(s, s, 0.8))
    for i, (u, v, w, s) in enumerate(((1.0, -0.75, 0.08, 1.0), (3.0, -0.85, 0.06, 0.95), (5.6, -0.85, 0.06, 1.0), (7.2, -0.75, 0.05, 1.0), (9.2, 0.2, 0.08, 1.05), (9.9, 1.2, 0.12, 0.9))):
        piece(HOLE + "Bricks", "Hollow_Bricks_%d" % i, H(u, v, w), (rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(0, 360)), scale=s)
    for i in range(46):
        u, v = rng.uniform(-0.2, 10.0), -0.55 + abs(rng.gauss(0.0, 0.42))
        what = rng.choice((HOLE + "BrickA", HOLE + "BrickB", HOLE + "BrickC", RIM + "Chunk_E", HOLE + "BrickA", RIM + "Chunk_F"))
        if v > 0.75 or (6.4 < u < 8.6 and v > 0.05):
            continue
        piece(what, "Hollow_Bit_%02d" % i, H(u, v, 0.045), (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)), scale=rng.uniform(0.8, 1.1), collide=False)
    for i, (what, u, v, w, yaw) in enumerate((("Debris_Crumbs", 1.7, 0.9, 0.004, 20), ("Debris_Crumbs_B", 3.6, 0.6, 0.004, 100), ("Debris_Crumbs", 5.6, 0.8, 0.004, 185), ("Debris_Crumbs_B", 7.4, 0.5, 0.004, 40), ("Debris_Chunks", 2.7, 0.15, 0.0, 70), ("Debris_Chunks", 5.9, -0.05, 0.0, 210),
                                               ("Debris_Heap", 9.1, 0.95, 0.0, 100), ("Debris_Heap", 0.2, -0.35, 0.0, 10), ("Debris_Board", 1.15, 0.32, 0.05, 130), ("Debris_Board_B", 4.0, 1.7, 0.02, 15), ("Insulation_A", 3.1, -0.25, 0.1, 60))):
        piece(HOME + what, "Hollow_Dust_%02d" % i, H(u, v, w), (0.0, 0.0, yaw), collide=False)
    # what was in the stairwell
    piece(HOME + "Mailboxes_A", "Hollow_Mail", H(1.72, WALL - 0.02, 1.02), (0.0, 6.0, 180.0))
    piece(HOME + "Bicycle_A", "Hollow_Bicycle", H(2.05, 0.02, 0.24), (74.0, 0.0, 78.0))
    piece(HOME + "Pram_A", "Hollow_Pram", H(5.0, -0.42, 0.02), (0.0, 0.0, 120.0), scale=0.82)
    piece(HOME + "Noticeboard_A", "Hollow_Notices", H(5.65, WALL - 0.03, 0.92), (0.0, -11.0, 180.0))
    piece(HOME + "Extinguisher_A", "Hollow_Extinguisher", H(4.0, WALL - 0.02, 0.35), (0.0, 0.0, 180.0))
    piece(HOME + "Shoes_Child", "Hollow_Shoes", H(1.25, 1.62, 0.004), (0.0, 0.0, 60.0), collide=False)
    piece(HOME + "Cables_A", "Hollow_Cable_A", H(4.25, 0.72, 1.40), (0.0, 0.0, 30.0), scale=(1, 1, 0.42), collide=False)
    piece(HOME + "Cables_C", "Hollow_Cable_C", H(6.35, 0.30, 1.62), (0.0, 0.0, 140.0), scale=(1, 1, 0.5), collide=False)
    piece(RIM + "Floor_Rebar_B", "Hollow_Rebar", H(9.4, -0.1, 0.35), (0.0, 0.0, 30.0), scale=0.72, collide=False)
    piece(RIM + "Floor_Splinters_B", "Hollow_Splinters", H(6.3, -0.95, 0.2), (0.0, 0.0, 200.0), scale=0.7, collide=False)
    # the door frame that does its job: it stands askew under the second slab, its door flat on the floor beyond
    piece(AFTER + "/SM_After_Frame", "Hollow_Frame", H(4.55, 1.06, 0.0), collide=False)
    for l, v, high in (("L", 0.555, 1.30), ("R", 1.565, 1.54)):      # its two posts stop him, its head does not
        piece(CUBE, "Hollow_Stop_Post" + l, H(4.55, v, high / 2), scale=(0.12, 0.08, high)).set_actor_hidden_in_game(True)
    piece(HOME + "Door_A", "Hollow_Door", H(5.0, -0.18, 0.10), (86.0, 0.0, 12.0), scale=0.98, collide=False)      # he goes over it on his knees
    # and what is on his leg
    piece(HC + "Floor_Broken_B", "Hollow_OnHim", H(9.42, 1.86, 0.52), (0.0, -7.0, -96.0), scale=(0.42, 0.42, 0.75))
    fog = E.put(unreal.LocalFogVolume, "Hollow_Dust", H(5.0, 0.4, 1.1), folder="After/Hollow")
    fog.set_actor_scale3d(V(3.4, 1.4, 1.1))
    c = fog.get_component_by_class(unreal.LocalFogVolumeComponent)
    for k, v in (("radial_fog_extinction", 0.16), ("height_fog_extinction", 0.0), ("fog_phase_g", 0.3), ("fog_albedo", unreal.LinearColor(0.80, 0.76, 0.70, 1.0))):
        try:
            c.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s fog %s: %s" % (TAG, k, e))
    return slabs


def theo():
    """On his back, his head towards the way in, his shins under a piece of the landing."""
    kit = "/Game/TheDrop/Characters/Theo/Kit/"
    a = E.put(unreal.TDPerson, "Theo", H(7.58, 1.22, 0.16), folder="After/People")
    a.set_actor_location_and_rotation(V(*H(7.58, 1.22, 0.16)), R(roll=0.0, pitch=88.0, yaw=0.0), False, False)
    human = unreal.load_object(None, "/Game/TheDrop/Characters/MetaHumans/Built/Theo/BP_Theo.BP_Theo_C")
    a.get_component_by_class(unreal.TDHumanComponent).set_editor_property("no_shoulders", True)      # he lies with his arms forward
    E.props(a, human=human, kit=E.asset(kit + "SKM_Theo_Kit"), helmet=E.asset(kit + "SM_Theo_Helmet"), hidden_under_helmet=[], idle=E.asset("/Game/TheDrop/Characters/Ana/Kit/AS_TD_Ana_Idle"), person_name="Theo", talk_first="None", faces_player=False)
    # his own lamp, on his helmet, at the slab over his feet
    l = E.light(unreal.SpotLight, "Theo_Lamp", H(6.80, 1.22, 0.42), (0.0, 38.0, -8.0), 26.0, (255, 226, 186), 520.0, folder="After/People", outer=44.0, inner=12.0, size=2.0, haze=1.6)
    l.attach_to_actor(a, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    s = piece(AFTER + "/SM_After_Splint", "Theo_Splint", H(8.20, 1.32, 0.13), (0.0, 90.0, 0.0), "After/People", ("TD_M16_Splint",), collide=False, loose=True)
    s.set_actor_hidden_in_game(True)
    s.attach_to_actor(a, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return a


def play(folk, slabs, ends, g):
    t = theo()
    loose = piece(COURT + "PropLoose", "Prop_Loose", H(7.35, 0.18, 0.09), (0.0, 0.0, 7.0), "After/Hollow", ("TD_M16_LooseProp",), loose=True)
    bent = piece(COURT + "PropLoose", "Prop_Bent", H(8.95, 0.02, 0.48), (0.0, 33.0, 58.0), "After/Hollow")
    prop = piece(COURT + "PropLoose", "Prop_Standing", H(8.02, 0.72, 0.845), (0.0, 90.0, 0.0), "After/Hollow", scale=(0.93, 1.0, 1.0), loose=True)
    sled = piece(KIT + "Stretcher_Ground", "Sled", H(7.0, 1.10, 0.02), (0.0, 0.0, 180.0), "After/Hollow", loose=True, collide=False)
    s = {}
    s["stand"] = spot("Stand", "the prop", "Stand up", H(7.35, 0.30, 0.22), 1.6, (70.0, 24.0, 20.0), hide_tag="TD_M16_LooseProp")
    s["collar"] = spot("Collar", "the collar", "Wind", H(8.02, 0.66, 0.92), 1.0, (20.0, 20.0, 46.0), holds_on=True)
    s["pull_clear"] = spot("PullClear", "Theo", "Pull clear", H(6.95, 1.18, 0.34), 2.6, (34.0, 40.0, 26.0))
    s["splint"] = spot("Splint", "his leg", "Splint", H(7.45, 1.18, 0.30), 4.2, (40.0, 40.0, 24.0), reveal_tag="TD_M16_Splint")
    s["strap"] = spot("Strap", "Theo", "Strap in", H(6.6, 1.05, 0.40), 3.0, (60.0, 44.0, 26.0))
    s["lift"] = spot("Lift", "the stretcher", "Lift over", H(6.30, 1.08, 0.42), 1.6, (56.0, 40.0, 32.0))      # at the end where he is: he lifts, they pull
    call = spot("Call", "the stretcher", "Pull!", H(7.95, 1.10, 0.36), 1.0, (34.0, 34.0, 30.0), holds_on=True)
    call.attach_to_actor(sled, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    s["call"] = call
    outer = E.put(unreal.TDSqueeze, "Gap_Out", (7362.0, 52.0, g + 82.0), folder="After/Play")
    E.props(outer, gap_name="the gap under the balcony", outside_feet=V(-132.0, 84.0, -82.0), inside_feet=V(120.0, -30.0, -82.0), eyes=[V(-62.0, 38.0, -4.0), V(6.0, 2.0, -14.0), V(74.0, -20.0, -18.0)], box_half=V(34.0, 40.0, 54.0), seconds=5.0)
    inner = E.put(unreal.TDSqueeze, "Gap_In", H(0.35, 1.05, 0.72), folder="After/Play")
    E.props(inner, gap_name="the gap", outside_feet=V(105.0, 25.0, -72.0), inside_feet=V(-120.0, 0.0, -72.0), eyes=[V(35.0, 8.0, 12.0), V(-45.0, 0.0, -4.0)], box_half=V(30.0, 52.0, 56.0), seconds=5.0)
    outer.set_editor_property("other", inner)
    inner.set_editor_property("other", outer)
    knock = E.put(unreal.TDCallPoint, "Knocker", (7470.0, -120.0, g + 60.0), folder="After/Play")
    E.props(knock, call_id="Theo", hear_metres=26.0, answer=E.asset("/Game/TheDrop/Audio/Court/S_TD_Knock_Pipe"))
    m = E.put(unreal.TDMissionAftershock, "Mission_16", (4900.0, 0.0, 300.0), folder="After/Play")
    way = [H(7.0, 1.10, 0.02), H(5.6, 1.06, 0.02), H(3.2, 1.08, 0.02), H(1.2, 1.05, 0.02), H(-1.0, 1.02, 0.02)]
    sx, sy = 7960.0, 560.0
    E.props(m, theo=t, gap_out=outer, gap_in=inner, knocker=knock, slab=slabs["C"], prop=prop, sled=sled, door_at=V(DOOR[0], DOOR[1], ground(*DOOR)), hollow=unreal.Box(V(*H(-1.2, -2.6, -0.4)), V(*H(10.8, 2.2, 3.2))),
            balconies=unreal.Box(V(7300.0, -900.0, 150.0), V(7360.0, 100.0, 1900.0)), balcony_ends=ends, clear_by=V(-72.0, 0.0, 0.0), on_sled=unreal.Transform(V(0.0, 0.0, 33.0), R(roll=0.0, pitch=88.0, yaw=180.0)),
            way=[V(*p) for p in way], catches_at=132.0, sled_outside=unreal.Transform(V(sx, sy, ground(sx, sy) + 1.0), R(roll=0.0, pitch=0.0, yaw=155.0)), safe_at=V(PLAYER[0][0], PLAYER[0][1], ground(*PLAYER[0])), **s)
    unreal.log("%s the mission is in: Theo %s, door at %.0f, the slab over him from %.2f m" % (TAG, t.get_actor_location(), ground(*DOOR), 2.30))


def level():
    E.open_level()
    street()
    ends, g = heap()
    slabs = hollow()
    play(None, slabs, ends, g)
    n = len([a for a in eas.get_all_level_actors() if E.mine(a) and E.MARK in [str(t) for t in a.tags]])
    unreal.log("%s %d actors; saved %s" % (TAG, n, les.save_current_level()))


if not os.environ.get("TD_AFTER_NO_RUN"):
    try:
        what = os.environ.get("TD_AFTER", "assets,level").split(",")
        if "assets" in what:
            assets()
        if "level" in what:
            level()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
