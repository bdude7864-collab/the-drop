"""THE DROP - mission 4.3 "DW-3": L_M4_Lake, a lake without walls, a roof full of small lights, and Carrick's pipe.

  q.ue("unreal/Python/td_ue_lake.py", tag="[TD lake]", who="lead", level=True, env={"TD_LAKE": "level"}, timeout=1200)

TD_LAKE: level (the default) makes the level anew; stand: only what stands in it. Places are metres in the mission's own frame (unreal/Setup/SPEC_M43_DW3.md): the middle of the pipe is the origin,
the water stands at 0, the thin pipe at x 0.55. Rock and pipe are td_ue_lake43_rock.py's, box, camera and Lena's loops td_ue_lake43_props.py's, water and lights td_ue_lake_look.py's; what does not
exist yet is a plain stand-in.
"""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_SUPPLIES_NO_RUN"] = "1"
import td_ue_supplies as U  # noqa: E402

Y, B = U.Y, U.B
F, L, S, C, E, V, R, W = B.F, B.L, B.S, B.C, B.E, B.V, B.R, B.W
eal, eas, les, mel, tools = B.eal, B.eas, B.les, B.mel, B.tools
TAG = "[TD lake]"
LEVEL = "/Game/TheDrop/Maps/L_M4_Lake"
for M in (F, S, E, S.B, C, L.U, L, B, W, Y, U):
    M.TAG = TAG
E.MARK = "TD_M43"
for M in (F, E, S.B, C, S, L.U, L, B, Y, U):
    M.LEVEL = LEVEL
at, log, piece, PLAY = B.at, B.log, B.piece, B.PLAY
P = "/Game/TheDrop/Props/"
OWN, NEW = P + "Lake43/", P + "Lake43/SM_Lake43_"
LENA = "/Game/TheDrop/Characters/Lena/"
WHITE, STEEL, LIME, YELLOW = (196, 196, 190), (62, 44, 34), (188, 182, 164), (168, 128, 30)
START = (-38.0, -20.0)
MIDDLE, SIZE = (-14.0, -2.0), (140.0, 70.0)
FIRST, STEP = 2.46, 2.86                                        # m: where the water stood when they last changed the oil, and the time before


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def new(name, label, p, stand_in=(), yaw=0.0, **kw):
    return piece(NEW, name, label, p, yaw=yaw, stand_in=stand_in, **kw)


def lake():
    """Water and roof: what shows the lights."""
    shows = []
    plane = "/Engine/BasicShapes/Plane"
    water = C.piece(plane, "Lake", at(MIDDLE[0], MIDDLE[1], 0.0), R(), "Lake/Water", scale=(160.0, 90.0, 1.0), mats={0: there(OWN + "M_Lake43_Water")}, collide=False, loose=True)
    water.static_mesh_component.set_cast_shadow(False)
    shows.append(water)
    if there(NEW + "Roof"):
        roof = C.piece(NEW + "Roof", "Roof", at(0.0, 0.0, 0.0), R(), "Lake/Rock", collide=False, loose=True)
    else:
        roof = C.piece(plane, "Roof", at(MIDDLE[0], MIDDLE[1], 21.0), R(), "Lake/Rock", scale=(SIZE[0], SIZE[1], 1.0), mats={0: there(OWN + "M_Lake43_Lights")}, collide=False, loose=True)
        B.MISSING.add("Roof")
    roof.static_mesh_component.set_cast_shadow(False)
    shows.append(roof)
    if there(NEW + "Shaft"):
        C.piece(NEW + "Shaft", "Shaft", at(0.0, 0.0, 0.0), R(), "Lake/Rock", collide=False)
    return water, shows


def pipe():
    round_ = "/Engine/BasicShapes/Cylinder"
    if there(NEW + "Pipe"):
        C.piece(NEW + "Pipe", "Pipe", at(0.0, 0.0, 0.0), R(), "Lake/Pipe", collide=False)
    else:
        C.piece(round_, "Pipe", at(0.0, 0.0, 12.5), R(), "Lake/Pipe", scale=(0.406, 0.406, 43.0), mats={0: S.B.flat(STEEL) if hasattr(S.B, "flat") else None} if hasattr(S.B, "flat") else None, collide=False)
        B.MISSING.add("Pipe")
    if there(NEW + "Thin"):
        C.piece(NEW + "Thin", "Thin", at(0.0, 0.0, 0.0), R(), "Lake/Pipe", collide=False)
    else:
        C.piece(round_, "Thin", at(0.55, 0.0, 17.8), R(), "Lake/Pipe", scale=(0.06, 0.06, 32.4), collide=False)
        B.MISSING.add("Thin")
    collars = []
    for i in range(11):
        n = "Rim_" + "ABCD"[(i * 3 + i // 4) % 4]
        collars.append(new(n, "Collar_%02d" % i, (0.0, 0.0, FIRST + STEP * i), (((0.62, 0.62, 0.05), (0.0, 0.0, 0.025), LIME),), yaw=137.0 * i, loose=True, collide=False))
    box = new("Box_Shut", "Box", (0.0, 0.0, 0.0), (((0.16, 0.23, 0.07), (-0.36, 0.0, 0.05), WHITE),), yaw=78.0 + 180.0, loose=True, collide=False)
    new("Cord", "Cord", (0.0, 0.0, 0.0), (((0.50, 0.50, 0.01), (0.0, 0.0, 0.01), YELLOW),), yaw=78.0 + 180.0, collide=False)
    return collars, box


def people():
    dive = LENA + "Kit/SKM_Lena_Dive"
    if there(dive):
        E.OUTFIT["Lena"] = dict(kit=dive, idle=LENA + "Kit/AS_TD_Lena_Idle", hide=["Hair"])
    a = S.person("Lena", "Lena", at(START[0] + 1.25, START[1] + 0.85, -0.1), 0.0, "Dr Lena Ward")
    if a is not None:
        a.set_folder_path("Lake/People")
    return a


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Lake", "Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_43", at(START[0], START[1], 1.2), (0.0, 0.0, 0.0), PLAY)
    water, shows = lake()
    collars, box = pipe()
    lena = people()
    m = E.put(unreal.TDMissionLake, "Mission_43", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, start_at=V(START[0], START[1], 0.0), lights=shows, water=water, collars=collars, box=box, box_at=78.0, glass_look=there(OWN + "M_Lake43_Glass"),
            map_middle=unreal.Vector2D(*MIDDLE), map_size=unreal.Vector2D(*SIZE))
    if lena is not None:
        E.props(m, lena=lena)
    loops = {k: there(LENA + "Anims/A_Lena_" + n) for k, n in (("floats", "Floats"), ("backs", "Backs"), ("hugs", "Hugs"), ("holds", "Holds"))}
    E.props(m, **{k: v for k, v in loops.items() if v is not None})
    log("mission placed: Lena %s, %d collars, loops %s; stand-ins for: %s" % ("there" if lena else "missing", len(collars), ", ".join(k for k, v in loops.items() if v) or "none", ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_LAKE", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_LAKE_NO_RUN") != "1":
    main()
