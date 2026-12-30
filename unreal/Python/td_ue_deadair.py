"""THE DROP - mission 1.5's level, L_M1_DeadAir: the edge and the shelf of mission 1.4 after the bus has gone, Moss at his mast, the place where it went over, and the mission.

    TD_AIR=stick,level (default both); glass: only the pieces of glass, scattered again. The level is made new each time from the functions of td_ue_bus41.py, so what changes there changes here as well.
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

E, F, H = B.E, B.F, B.H
TAG = "[TD deadair]"
E.TAG = F.TAG = H.TAG = B.TAG = TAG
E.MARK = "TD_M15"
E.LEVEL = B.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M1_DeadAir"
V, eal, eas, les, mel = unreal.Vector, B.eal, B.eas, B.les, B.mel
PLACE = "DeadAir/Play"
MOSS = ((6398.0, -560.0), 158.0)          # where Ruiz stood in 1.4
MAST = (6466.0, -452.0)                   # beside him, away from the edge
AISLE = B.AISLE


def stick():
    """The light stick (blender/td_light_stick.py): two of the lens material's instances, lit."""
    lens = eal.load_asset(F.MAT_DIR + "/M_Fire_Lens")
    for n, c, glow in (("Stick", (0.20, 1.0, 0.045), 110.0), ("StickEnd", (0.16, 0.80, 0.05), 14.0)):
        mi = F.instance("M_Fire_Lens" + n, lens)
        mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(c[0], c[1], c[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Glow", glow)
        mel.set_material_instance_scalar_parameter_value(mi, "Lights", 0.0)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    F.DIRS["stick"] = B.RESCUE
    F.meshes("stick", {"what": "stick", "sets": [], "sockets": {}, "meshes": {"SM_Light_Stick": {"tris": 1100, "slots": ["M_Fire_LensStick", "M_Fire_LensStickEnd"], "hulls": 0, "size": [0.017, 0.017, 0.15]}}})


SCRAPE = """
float2 P = UV.yx;      // a decal's V runs along its Y, and that is the way the bus went
float o = 0.0;
for (int i = 0; i < 56; i++)
{
    float a = frac(sin(i * 12.9898 + 3.1) * 43758.5453), b = frac(sin(i * 78.233 + 1.7) * 24634.6345), c = frac(sin(i * 37.719 + 9.2) * 9173.137);
    float mid = lerp(0.05, 0.95, a) + 0.004 * (b - 0.5) * sin(P.x * 3.1 + 6.28 * c) + 0.02 * (c - 0.5) * P.x;
    float wide = 0.0005 + 0.0034 * b * b * b;
    float l = smoothstep(wide * 1.3, wide * 0.4, abs(P.y - mid));
    float s = 0.7 * c, e = s + 0.08 + 0.5 * frac(b * 7.31);
    l *= smoothstep(s, s + 0.02, P.x) * smoothstep(e, e - 0.05, P.x) * (0.15 + 0.45 * a);
    o = max(o, l);
}
return saturate(o * saturate(N * 2.4 - 0.45));
"""


def scrape_material():
    """What the bus's underside left on the road it slid over: straight scratches, a few millimetres wide."""
    folder, name = B.DIR + "/Materials", "M_Bus41_Scratch"
    if eal.does_asset_exist(folder + "/" + name):
        return eal.load_asset(folder + "/" + name)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    P = unreal.MaterialProperty
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    n = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -900, 250)
    for k, v in (("scale", 0.35), ("levels", 4), ("output_min", 0.0), ("output_max", 1.0)):
        n.set_editor_property(k, v)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 100)
    c.set_editor_property("code", SCRAPE)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    pins = []
    for k in ("UV", "N"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        pins.append(i)
    c.set_editor_property("inputs", pins)
    mel.connect_material_expressions(uv, "", c, "UV")
    mel.connect_material_expressions(n, "", c, "N")
    mel.connect_material_property(c, "", P.MP_OPACITY)
    col = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -150)
    col.set_editor_property("constant", unreal.LinearColor(0.40, 0.385, 0.35, 1.0))
    mel.connect_material_property(col, "", P.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 350)
    r.set_editor_property("r", 0.93)
    mel.connect_material_property(r, "", P.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def rim():
    """The edge at night as in 1.4; Moss has come over with his mast, Ruiz is at her table."""
    mats = {"sodium": E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0), "face": E.glow_material("M_Edge_Flood", E.FLOOD, 90.0), "amber": E.glow_material("M_Edge_Amber", E.AMBER, 20.0),
            "red": E.glow_material("M_Edge_StandInRed", (120, 12, 10), 0.0), "steel": E.glow_material("M_Edge_Steel", (150, 152, 150), 0.0)}
    E.night(mats["sodium"])
    place, to, _, cone = E.FLOODS[1]
    E.FLOODS[1] = (place, to, 2200.0, cone)                         # Moss stands 5 m in front of it: with all of its light his face was a white patch
    E.floods(mats["face"], mats["steel"])
    E.vehicles(mats)
    new = []
    for l, w, at, yaw, name, first in E.PEOPLE:
        if l == "Moss":
            at, yaw, first = MOSS[0] + (0.0,), MOSS[1], "M15_Moss_01"
        new.append((l, w, at, yaw, name, "" if l == "Captain" else first))
    E.PEOPLE = new
    folk = E.people()
    E.SITE.dress(vars(E))
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label() == "AnchorKit":
            eas.destroy_actor(a)
    return folk


def ledge_top(fr, ear):
    """The rock ledge at 36.5 m beside the rope: a hand's width and a half from its edge, where the box ends up when somebody on the rope holds it out (Z)."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    T, NO = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, unreal.DrawDebugTrace.NONE

    def ground(t, n):
        x, y, _ = fr.at(t, n, 0.0)
        h = unreal.SystemLibrary.line_trace_single(world, V(x, y, -3530.0), V(x, y, -4050.0), T, True, [], NO, True)
        p = h.to_tuple() if h is not None else None
        return p[4].z if p is not None and p[0] and -3700.0 < p[4].z < -3620.0 and p[6].z > 0.7 else None

    def sees(a, b):
        h = unreal.SystemLibrary.line_trace_single(world, a, b, T, True, [], NO, True)
        return h is None or not h.to_tuple()[0]

    best = None
    for i in range(-4, 5):
        t, rim = 0.05 + 0.1 * i, None
        for j in range(8, 34):
            if ground(t, 0.05 * j) is not None:
                rim = 0.05 * j
        if rim is None:
            continue
        z = ground(t, rim - 0.30)
        if z is None:
            continue
        x, y, _ = fr.at(t, rim - 0.30, 0.0)
        a = V(x, y, z + 82.5)
        ok = sees(a, V(*ear)) or sees(a + V(0.0, 0.0, 60.0), V(*ear))
        unreal.log("%s the ledge at t %.2f: its edge at n %.2f, z %.0f, the shelf's ear %s" % (TAG, t, rim, z, "in sight" if ok else "hidden"))
        if ok and (best is None or abs(t - 0.05) < abs(best[0] - 0.05)):
            best = (t, rim - 0.30, z)
    return best


def tongue(fr, lip, ground, long_=323.0, tilt=21.0):
    """A slab of the road, a third of it past the lip. Gives its outer end (x, y, z of the top, n) and how much it slopes."""
    run = long_ * math.cos(math.radians(tilt)) / 100.0
    out_, in_ = lip + 0.22, lip + 0.22 - run
    z_in = max(ground(AISLE + d, in_ + 0.25) for d in (-0.6, 0.0, 0.6)) + 9.0
    z_out = z_in - long_ * math.sin(math.radians(tilt))
    m = B.solid(B.RIM + "SM_Rim_Slab_C")
    a = E.put(unreal.StaticMeshActor, "DeadAir_Tongue", fr.at(AISLE, in_, z_in), (0.0, 0.0, 0.0), "DeadAir/Traces")
    a.static_mesh_component.set_static_mesh(m)
    x = V(fr.n[0] * math.cos(math.radians(tilt)), fr.n[1] * math.cos(math.radians(tilt)), -math.sin(math.radians(tilt)))
    turn = unreal.MathLibrary.make_rot_from_xy(x, V(fr.t[0], fr.t[1], 0.0))
    a.set_actor_rotation(turn, False)
    b = m.get_bounding_box()
    mid = unreal.MathLibrary.transform_direction(unreal.Transform(rotation=turn), V((b.min.x + b.max.x) / 2.0, (b.min.y + b.max.y) / 2.0, b.max.z))
    c = fr.at(AISLE, (in_ + out_) / 2.0, (z_in + z_out) / 2.0)
    a.set_actor_location(V(c[0] - mid.x, c[1] - mid.y, c[2] - mid.z), False, False)
    # rubble that holds its inner end down
    for i, (what, dt, dn, yaw) in enumerate((("Chunk_A", -0.55, 0.10, 20.0), ("Chunk_C", 0.45, 0.02, 75.0), ("Chunk_D", 0.02, -0.16, 140.0), ("Kerb_B", -0.95, 0.62, 78.0), ("Chunk_B", 0.98, 0.45, 210.0), ("Chunk_F", 0.72, 0.88, 300.0))):
        s = B.solid(B.RIM + "SM_Rim_" + what)
        t, n = AISLE + dt, in_ + dn
        z = max(ground(t, n) or z_in, z_in - max(0.0, dn) * 100.0 * math.tan(math.radians(tilt)) if abs(dt) < 0.86 else -1.0e5)
        k = E.put(unreal.StaticMeshActor, "DeadAir_Hold_%d" % i, fr.at(t, n, z - s.get_bounding_box().min.z - 4.0), (6.0 * (i % 3) - 6.0, -12.0, yaw), "DeadAir/Traces")
        k.static_mesh_component.set_static_mesh(s)
    unreal.log("%s the tongue of road from n %.2f (z %.0f) to %.2f (z %.0f), the ground under its end %.0f" % (TAG, in_, z_in, out_, z_out, ground(AISLE, lip - 0.1) or 0.0))
    x_, y_, _ = fr.at(AISLE, out_, 0.0)
    return (x_, y_, z_out, out_), tilt


def glass(fr, world):
    """Where the bus's tail lay. The dice are Python's own: a RandomStream handed over from here never moves on, and until 28 December 2026 all 46 pieces lay in one spot."""
    rnd, n = random.Random(41), 0
    names = ["SM_Cut_Shard_S%d" % i for i in range(1, 17)] + ["SM_Cut_Shard_%d" % i for i in range(1, 9)]
    for i in range(46):
        t, q = AISLE + rnd.uniform(-1.25, 1.25), 2.7 + 2.6 * rnd.random() ** 2
        mesh = E.asset("/Game/TheDrop/Environment/Cut/Meshes/" + rnd.choice(names))
        x, y, _ = fr.at(t, q, 0.0)
        h = unreal.SystemLibrary.line_trace_single(world, V(x, y, -5480.0), V(x, y, -6100.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if mesh is None or h is None or not h.to_tuple()[0]:
            continue
        p = h.to_tuple()
        s = E.put(unreal.StaticMeshActor, "DeadAir_Glass_%02d" % i, (p[4].x, p[4].y, p[4].z + 0.4), (0.0, 0.0, 0.0), "DeadAir/Traces")
        s.static_mesh_component.set_static_mesh(mesh)
        s.static_mesh_component.set_collision_profile_name("NoCollision")
        size = mesh.get_bounding_box().max - mesh.get_bounding_box().min
        k = rnd.uniform(2.0, 9.0) / max(size.x, size.y, size.z, 0.1)
        flat = min((size.x, "x"), (size.y, "y"), (size.z, "z"))[1]
        yaw = rnd.uniform(0.0, 360.0)
        side = V(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0)
        s.set_actor_rotation({"x": unreal.MathLibrary.make_rot_from_xy, "y": unreal.MathLibrary.make_rot_from_yx, "z": unreal.MathLibrary.make_rot_from_zx}[flat](p[6], side), False)
        s.set_actor_scale3d(V(k, k, k))
        n += 1
    return n


def play(fr):
    need = [n for n in ("TDMissionAir", "TDRadioBase", "TDLightStick") if getattr(unreal, n, None) is None]
    if need:
        raise RuntimeError("not built yet: " + ", ".join(need))
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    out, along = V(fr.n[0], fr.n[1], 0.0), V(fr.t[0], fr.t[1], 0.0)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    def ground(t, n):
        """The shelf there; None past its edge."""
        x, y, _ = fr.at(t, n, 0.0)
        h = unreal.SystemLibrary.line_trace_single(world, V(x, y, -5480.0), V(x, y, -6420.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        p = h.to_tuple() if h is not None else None
        return p[4].z if p is not None and p[0] else None

    z = E.GROUND.z(*MAST)
    mast = E.put(unreal.TDRadioBase, "Mast", (MAST[0], MAST[1], z + 150.0), (0.0, 0.0, 40.0), PLACE)

    def spot(label, name, at, verb, what, hold, half):
        a = E.put(unreal.TDMissionSpot, "DeadAir_" + label, at, folder=PLACE)
        E.props(a, spot_id=name, verb=verb, spot_name=what, hold_seconds=hold, box_half=V(*half), enabled=False)
        return a

    # the lip: the last ground there is on the line the bus went
    n = 9.0
    while n < 14.0 and all(ground(AISLE + d, n + 0.1) is not None for d in (-0.4, 0.0, 0.4)):
        n += 0.1
    # the last piece of road: it sticks out over the edge, and from its end he can look straight down
    end, tilt = tongue(fr, n, ground)
    top = lambda q: end[2] + (end[3] - q) * 100.0 * math.tan(math.radians(tilt))
    over = fr.at(AISLE, end[3] - 0.55, top(end[3] - 0.55))
    light = spot("Spot_Light", "Light", fr.at(AISLE, end[3] - 0.10, top(end[3] - 0.10) + 62.0), "Toss", "a light", 0.6, (80, 80, 66))
    foot = fr.at(0.03, 1.6, B.drop(fr, 0.03, 1.6))
    ride = spot("Spot_Ride", "Ride", (foot[0], foot[1], foot[2] + 128.0), "Clip in", "and call it", 1.0, (26, 26, 80))
    ear = fr.at(-5.0, 9.0, ground(-5.0, 9.0) + 160.0)
    wall = fr.at(AISLE + 0.72, 1.45, B.drop(fr, AISLE + 0.72, 1.45))
    ledge = ledge_top(fr, ear)
    if ledge is None:
        raise RuntimeError("no place for the box on the ledge")
    corners = [fr.at(t, n_, 0.0) for t in (-10.0, 3.0) for n_ in (-0.6, 14.0)]
    box = unreal.Box(V(min(q[0] for q in corners), min(q[1] for q in corners), -6420.0), V(max(q[0] for q in corners), max(q[1] for q in corners), -5520.0))
    m = E.put(unreal.TDMissionAir, "DeadAir_Mission", fr.at(0.0, 6.0, -5400.0), folder=PLACE)
    E.props(m, moss=by.get("Moss"), light_spot=light, ride_up=ride, lip_z=-20.0, shelf=box, shelf_ear=V(*ear), over_at=V(*over), wall_at=V(*wall), out_of_wall=out, taken_to=V(-along.x, -along.y, 0.0),
            ledge_at=V(*fr.at(ledge[0], ledge[1], ledge[2])))

    # what the bus left: scratches on the last piece of road, and glass where its tail lay
    a, b = fr.at(AISLE, end[3] - 3.3, top(end[3] - 3.3)), (end[0], end[1], end[2])
    mid, long_ = [(a[i] + b[i]) / 2.0 for i in range(3)], math.dist(a, b)
    pitch, yaw = math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    d = E.put(unreal.DecalActor, "DeadAir_Scrape", mid, (0.0, 0.0, 0.0), "DeadAir/Traces")
    # a decal looks along its own X: down into the ground, its picture's U along the bus's way
    way = V(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normal()
    right = unreal.MathLibrary.get_right_vector(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    turn = unreal.MathLibrary.make_rot_from_xy(unreal.MathLibrary.cross_vector_vector(right, way), way)
    d.set_actor_rotation(turn, False)
    d.decal.set_editor_property("decal_size", V(30.0, long_ / 2.0, 100.0))
    d.set_decal_material(scrape_material())
    n_glass = glass(fr, world)
    log = unreal.log
    log("%s the lip at n %.1f; over at %s, light %s, ear %s, wall %s, the ledge t %.2f n %.2f z %.0f, scrape %.1f m at pitch %.0f, %d pieces of glass, mast z %.0f, Moss %s" % (
        TAG, n, [round(q) for q in over], [round(q, 0) for q in fr.at(AISLE, n + 0.05, 0.0)[:2]], [round(q) for q in ear], [round(q) for q in wall], ledge[0], ledge[1], ledge[2], long_ / 100.0, pitch, n_glass, z, by.get("Moss") is not None))
    # what each of the two ledges would do for the box
    for name, at in (("upper", fr.at(2.0, 3.2, -2330.0 + 150.0)), ("lower", fr.at(ledge[0], ledge[1], ledge[2] + 142.5))):
        h = unreal.SystemLibrary.line_trace_single(world, V(*at), V(*ear), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        p = h.to_tuple() if h is not None else None
        log("%s from the %s ledge the shelf's ear is %s" % (TAG, name, "in sight" if p is None or not p[0] else "hidden by %s at %s" % (p[9].get_actor_label() if p[9] else "?", p[4])))
    return mast


def level():
    data = B.frame()
    fr = B.Frame(data)
    E.open_level()
    folk = rim()
    B.shelf(fr, data)
    B.ledges(fr)
    B.rope()
    B.mission(fr, folk)
    import td_ue_ring
    td_ue_ring.ring(E, TAG, -6500.0, -5250.0, skip=(123.5, 6.5))
    n = len([a for a in eas.get_all_level_actors() if E.mine(a) and E.MARK in [str(t) for t in a.tags]])
    unreal.log("%s %d actors; saved %s" % (TAG, n, les.save_current_level()))


def again():
    """What stands on the ground, placed once more in the saved level: in a level that has only just been made the rubble's instances cannot be hit yet."""
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    fr = B.Frame(B.frame())
    eas.destroy_actors([a for a in eas.get_all_level_actors() if E.mine(a) and (str(a.get_folder_path()).startswith("DeadAir/") or a.get_actor_label() == "Bus41_StepUp")])
    B.step_up(fr)
    play(fr)
    unreal.log("%s placed again; saved %s" % (TAG, les.save_current_level()))


if not os.environ.get("TD_AIR_NO_RUN"):
    try:
        what = os.environ.get("TD_AIR", "stick,level").split(",")
        if "stick" in what:
            stick()
        if "level" in what:
            level()
        if "level" in what or "play" in what:
            again()
        if "glass" in what:                                                                # only that, in the saved level
            les.load_level(LEVEL)
            eas.destroy_actors([a for a in eas.get_all_level_actors() if a.get_actor_label().startswith("DeadAir_Glass_")])
            n = glass(B.Frame(B.frame()), unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world())
            unreal.log("%s %d pieces of glass; saved %s" % (TAG, n, les.save_current_level()))
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
