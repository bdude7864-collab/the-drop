"""THE DROP - mission 4.1 "Last Supplies": L_M4_LastSupplies, the crypt and the shaft of 3.1 once more, with what they could borrow for the dive on its floor and three loads that go down.

  q.ue("unreal/Python/td_ue_supplies.py", tag="[TD supplies]", who="lead", level=True, env={"TD_SUPPLIES": "level"}, timeout=1200)

TD_SUPPLIES: level (the default) makes the level the way 3.1 does; stand: only what stands in it. Places are metres in the frame of 3.1 (unreal/Setup/SPEC_M41_LastSupplies.md). Models of this
mission come from td_ue_supplies41_gear.py; what does not exist yet is a plain stand-in of the right size.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_STORY37_NO_RUN"] = "1"
import td_ue_story37 as Y  # noqa: E402

B = Y.B
F, L, S, C, E, V, R, W = B.F, B.L, B.S, B.C, B.E, B.V, B.R, B.W
eal, eas, les, mel, tools = B.eal, B.eas, B.les, B.mel, B.tools
TAG = "[TD supplies]"
LEVEL = "/Game/TheDrop/Maps/L_M4_LastSupplies"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = B.TAG = W.TAG = Y.TAG = TAG
E.MARK = "TD_M41"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = B.LEVEL = Y.LEVEL = LEVEL
at, spot, log, piece, PLAY = B.at, B.spot, B.log, B.piece, B.PLAY
P = "/Game/TheDrop/Props/"
NEW, MATS, TEX = P + "Supplies41/SM_Supplies41_", P + "Supplies41/Materials", P + "Supplies41/Textures"
CAVE = Y.CAVE
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "export", "supplies41"))
GREY, WHITE, BLACK, CANVAS, RED, YELLOW, IRON, RUST = (96, 100, 102), (196, 196, 190), (24, 24, 26), (92, 66, 42), (120, 34, 26), (168, 128, 30), (62, 58, 54), (84, 48, 32)
FOOT = -118.0
SHEET = (-3.6, 0.0, 0.0)


def lying(size, colour, end=None):
    """A long thing on its side, along x."""
    out = [(size, (0.0, 0.0, 0.5 * size[2]), colour)]
    if end:
        out.append(((0.05, 0.5 * size[1], 0.5 * size[2]), (0.5 * size[0] + 0.025, 0.0, 0.5 * size[2]), end))
    return out


# in the order of TD::Dive::Item: the mesh, a stand-in, where they lie on the floor (x, y, yaw), where on the sheet
KIT = [("Small", lying((0.64, 0.14, 0.14), WHITE, BLACK), [(-3.98 + 0.21 * i, 1.42, 90.0 + (3.0, -2.0, 1.0, -4.0)[i]) for i in range(4)], [(-3.80 + 0.19 * i, 0.42, 90.0) for i in range(4)]),
       ("Large", lying((0.62, 0.178, 0.178), GREY, BLACK), [(-4.76 + 0.25 * i, 1.42, 90.0 + (-2.0, 4.0, -1.0)[i]) for i in range(3)], [(-4.55 + 0.24 * i, 0.42, 90.0) for i in range(3)]),
       ("Oxygen", lying((0.34, 0.10, 0.10), WHITE, BLACK), [(-3.08 + 0.16 * i, 1.30, 90.0 + (5.0, -3.0, 2.0, -6.0)[i]) for i in range(4)], [(-3.00 + 0.13 * i, 0.28, 90.0) for i in range(4)]),
       ("Lime", lying((0.19, 0.19, 0.27), WHITE), [(-4.74 + 0.25 * i, -1.36 - 0.05 * (i % 2), (10.0, -24.0, 38.0, 4.0)[i]) for i in range(4)], [(-4.52 + 0.23 * i, -0.18, 8.0 * i) for i in range(4)]),
       ("Reel", lying((0.24, 0.16, 0.12), BLACK), [(-3.66 + 0.24 * i, -1.38 + 0.04 * (i % 2), (30.0, -50.0, 80.0, 12.0, -20.0)[i]) for i in range(5)], [(-3.50 + 0.23 * i, -0.18, 70.0 + 6.0 * i) for i in range(5)]),
       ("Lamps", lying((0.24, 0.12, 0.06), BLACK), [(-5.03, -0.78 + 0.24 * i, (20.0, -12.0, 34.0, 4.0)[i]) for i in range(4)], [(-4.48 + 0.24 * i, -0.60, 90.0) for i in range(4)]),
       ("Mask", lying((0.17, 0.16, 0.10), BLACK), [(-5.02, 0.28 + 0.25 * i, (-15.0, 28.0, -40.0, 8.0)[i]) for i in range(4)], [(-3.36 + 0.25 * i, -0.60, 0.0) for i in range(4)])]
SAID = ("a small cylinder", "a large cylinder", "oxygen", "a tub of lime", "a reel of line", "two lamps", "a mask")


def new(name, label, p, stand_in, yaw=0.0, **kw):
    return piece(NEW, name, label, p, yaw=yaw, stand_in=stand_in, **kw)


# ------------------------------------------------------------------ a wet line on wood
def wet():
    path = TEX + "/T_Supplies41_Draw"
    src = os.path.join(SRC, "T_Supplies41_Draw.png")
    if os.path.exists(src):
        stamp = str(int(os.path.getmtime(src)))
        t = eal.load_asset(path) if eal.does_asset_exist(path) else None
        if t is None or eal.get_metadata_tag(t, "TD_SourceStamp") != stamp:
            task = unreal.AssetImportTask()
            for k, v in dict(filename=src, destination_path=TEX, destination_name="T_Supplies41_Draw", replace_existing=True, automated=True, save=False).items():
                task.set_editor_property(k, v)
            tools.import_asset_tasks([task])
            t = eal.load_asset(path)
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
            eal.save_loaded_asset(t, False)

    def build(m):
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -900, 0)
        t.set_editor_property("texture", eal.load_asset(path))
        t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        drawn = B.param(m, unreal.MaterialExpressionScalarParameter, "Drawn", 0.0, -900, 300)
        c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 0)
        c.set_editor_property("code", "return Wet * step(When, D * 1.01 - 0.004) * step(0.001, D) * 0.88;")
        c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        pins = []
        for k in ("Wet", "When", "D"):
            i = unreal.CustomInput()
            i.set_editor_property("input_name", k)
            pins.append(i)
        c.set_editor_property("inputs", pins)
        for e, out, pin in ((t, "R", "Wet"), (t, "G", "When"), (drawn, "", "D")):
            if not mel.connect_material_expressions(e, out, c, pin):
                unreal.log_warning("%s wet line: %s is not connected" % (TAG, pin))
        dark = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -200)
        dark.set_editor_property("constant", unreal.LinearColor(0.012, 0.007, 0.004, 1.0))
        rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200)
        rough.set_editor_property("r", 0.16)
        mel.connect_material_property(dark, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(c, "", unreal.MaterialProperty.MP_OPACITY)
    B.MATS = MATS
    return B.material("M_Supplies41_Wet", "wet4", build) if eal.does_asset_exist(path) else None


def drawing():
    m = wet()
    if m is None:
        return None
    # whoever stands before the table looks at the wall: the river comes from his left. A decal's U runs along its own z, its V along its y.
    a = E.put(unreal.DecalActor, "Drawing", at(1.74, -3.86, Y.TOP), (0.0, 0.0, 0.0), B.THINGS)
    a.set_actor_rotation(R(roll=0.0, pitch=-90.0, yaw=0.0), False)
    a.decal.set_editor_property("decal_size", V(6.0, 27.0, 54.0))
    a.decal.set_decal_material(m)
    a.decal.set_editor_property("sort_order", 3)
    return a


# ------------------------------------------------------------------ who
def people():
    if eal.does_asset_exist(CAVE + "SKM_TheoCave_Kit"):
        E.OUTFIT["Theo"] = dict(kit=CAVE + ("SKM_TheoCrypt_Kit" if eal.does_asset_exist(CAVE + "SKM_TheoCrypt_Kit") else "SKM_TheoCave_Kit"), idle=CAVE + "AS_TD_Theo_Crutches")
    who = {}
    for name, p, yaw, says in (("Lena", (0.62, -3.36, 0.0), -10.0, "Dr Lena Ward"), ("Priya", (2.78, -3.02, 0.0), -160.0, "Dr Priya Shah"), ("Ruiz", (-0.10, -2.86, 0.0), -30.0, "Ruiz"),
                               ("Theo", (2.95, -2.15, 0.0), -128.0, "Theo Mercer"), ("Moss", (4.55, -3.35, 0.0), 178.0, "Moss")):
        if not eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (name, name)):
            B.MISSING.add(name)
            continue
        a = S.person(name, name, at(*p), yaw, says)
        if a is not None:
            a.set_folder_path("Door/People")
            who[name] = a
    return who


# ------------------------------------------------------------------ the crypt
def kit():
    things, spots, kinds, places, yaws = [], [], [], [], []
    for k, (name, shape, homes, there) in enumerate(KIT):
        for i, (h, q) in enumerate(zip(homes, there)):
            a = new(name, "Kit_%s_%d" % (name, i), (h[0], h[1], 0.004), shape, yaw=h[2], loose=True, collide=False)
            things.append(a)
            kinds.append(k)
            places.append(V(q[0], q[1], 0.004))
            yaws.append(q[2])
            long = shape[0][0]
            half = (0.5 * 100.0 * long[1] + 2.5, 0.5 * 100.0 * long[0], 9.0) if name in ("Small", "Large", "Oxygen") else (0.5 * 100.0 * long[0] + 1.0, 0.5 * 100.0 * long[0] + 1.0, 11.0)
            spots.append(spot("Kit_%s_%d" % (name, i), SAID[k], "Lay on the sheet", (h[0], h[1], 0.09), 0.0, half))
    return things, spots, kinds, places, yaws


def crypt():
    Y.crypt()
    for a in eas.get_all_level_actors():          # night again
        if a.get_actor_label().startswith("Slit_"):
            a.get_component_by_class(unreal.LightComponent).set_intensity(70.0)
            a.get_component_by_class(unreal.LightComponent).set_editor_property("temperature", 6800.0)
    wall = new("Bell", "Bell", (5.36, -2.45, 1.86), (((0.03, 0.16, 0.30), (0.015, 0.0, 0.0), WHITE), ((0.05, 0.23, 0.23), (0.09, 0.0, 0.0), WHITE)), yaw=180.0, loose=True, collide=False)
    W.onto(wall, (5.30, -2.45, 1.86), 180.0, 0.0, turns=False)
    if eal.does_asset_exist(NEW + "Bell_Hammer"):
        q = wall.get_actor_location()
        new("Bell_Hammer", "Bell_Hammer", ((q.x - F.ZERO.x) / 100.0 - 0.032, (q.y - F.ZERO.y) / 100.0 + 0.108, (q.z - F.ZERO.z) / 100.0 - 0.115), (), yaw=180.0, loose=True, collide=False)
    new("Sheet", "Sheet", SHEET, (((2.3, 1.7, 0.012), (0.0, 0.0, 0.006), CANVAS),), yaw=0.0, collide=False)
    for i, (x, y, yaw) in enumerate(((-2.12, -0.62, 200.0), (-2.05, -1.02, 172.0))):
        new("Set", "Set_%d" % i, (x, y, 0.0), (((0.17, 0.32, 0.62), (0.0, 0.0, 0.31), (120, 122, 124)), ((0.10, 0.30, 0.08), (0.10, 0.0, 0.60), BLACK)), yaw=yaw)
    # a lantern on the floor, for whoever has to see what lies there
    if eal.does_asset_exist(B.CRYPT + "Lamp"):
        again = piece(B.CRYPT, "Lamp", "Lamp_3", (-5.10 - 3.75, -1.42 + 3.95, -0.76), loose=True, collide=False)
        again.static_mesh_component.set_cast_shadow(False)
        again.static_mesh_component.set_default_custom_primitive_data_float(0, 2100.0)
        S.lamp("Floor_Lamp", at(-5.10, -1.42, 0.30), 420.0, 3300.0, 1000.0, to=again, size=6.0)
    S.lamp("Sheet_Lamp", at(-3.6, 0.0, 2.72), 330.0, 3500.0, 900.0, size=9.0)


# ------------------------------------------------------------------ the foot of the shaft
def wire(foot, top):
    """One metre of wire, as long as it has to be."""
    a, b = V(*at(*foot)), V(*at(*top))
    w = new("Wire", "Wire", foot, (((0.004, 0.004, 1.0), (0.0, 0.0, 0.5), IRON),), loose=False, collide=False)
    w.set_actor_rotation(unreal.MathLibrary.make_rot_from_z(b - a), False)
    long = (b - a).length() / 100.0
    s = w.get_actor_scale3d()
    w.set_actor_scale3d(V(s.x, s.y, s.z * long))
    return w


def foot():
    beams, board = B.shaft()
    for a in beams:                               # these came down in 3.1
        eas.destroy_actor(a)
    spread = lambda p: (p.get_actor_location().x - F.ZERO.x) / 100.0      # noqa: E731
    y = -0.78
    high = FOOT + 1.57                            # so that the grip hangs at 1.15 m
    frame = W.onto(new("Pull_Frame", "Pull_Frame", (0.12, y, high), (((0.03, 0.09, 0.50), (0.015, 0.0, 0.0), RUST), ((0.08, 0.03, 0.03), (0.06, 0.0, 0.17), RUST), ((0.08, 0.03, 0.03), (0.06, 0.0, -0.17), RUST)), collide=False),
                   (0.12, y, high), 0.0, 0.0, turns=False)
    x = spread(frame) + 0.075                     # the axis of its two eyes
    handle = new("Pull_Handle", "Pull_Handle", (x, y, high - 0.42), (((0.022, 0.13, 0.022), (0.0, 0.0, -0.05), IRON), ((0.02, 0.02, 0.35), (0.0, 0.0, 0.20), IRON)), loose=True, collide=False)
    wire((x, y, high + 0.016), (x - B.LEAN * 104.0, y, -14.2))
    W.onto(new("Code", "Code", (0.12, -0.24, FOOT + 1.62), (((0.012, 0.42, 0.56), (0.006, 0.0, 0.0), (188, 186, 174)),), collide=False), (0.12, -0.24, FOOT + 1.62), 0.0, 0.055, turns=False)
    pull = spot("Pull", "the handle", "Pull", (x + 0.02, y, high - 0.42), 0.0, (10.0, 12.0, 13.0))
    loads = []
    for n, name, colour, high, wide in ((3, "Bag_3", RED, 1.12, 0.42), (4, "Bag_4", YELLOW, 1.12, 0.42), (5, "Bundle_5", GREY, 1.25, 0.40)):
        a = new(name, "Load_%d" % n, (0.65, 0.0, FOOT + 24.0 + n), (((wide, wide, high - 0.20), (0.0, 0.0, -0.20 - 0.5 * (high - 0.20)), colour), ((0.03, 0.10, 0.20), (0.0, 0.0, -0.10), BLACK)), loose=True, collide=True)
        loads.append(a)
    small = S.lamp("Load_Lamp", at(0.65, 0.0, FOOT + 26.0), 320.0, 4200.0, 2200.0, size=2.0)
    glows = C.piece("/Engine/BasicShapes/Sphere", "Load_Glow", at(0.65, 0.0, FOOT + 26.0), R(), B.THINGS, scale=(0.07, 0.07, 0.09), mats={0: E.glow_material("M_Supplies41_LoadLamp", (255, 224, 178), 22000.0)}, collide=False, loose=True)
    glows.static_mesh_component.set_cast_shadow(False)
    tin = new("Tin", "Tin", (1.1, -0.2, FOOT + 0.015), (((0.24, 0.24, 0.08), (0.0, 0.0, 0.04), RED), ((0.05, 0.22, 0.002), (0.0, 0.0, 0.081), WHITE)), yaw=-62.0, loose=True, collide=False)
    # nine heads round the mouth: as big as a lamp has to be to be seen from here at all
    glow = E.glow_material("M_Supplies41_HeadLamp", (236, 242, 255), 160000.0)
    lamps = []
    for i in range(9):
        w = math.radians(12.0 + 40.0 * i + (5.0, -4.0, 2.0, 7.0, -6.0, 0.0, 4.0, -3.0, 1.0)[i])
        r = 0.60 + 0.05 * (i % 3)
        a = C.piece("/Engine/BasicShapes/Sphere", "Mouth_%d" % i, at(r * math.cos(w), r * math.sin(w), -0.52 + 0.06 * (i % 2)), R(), B.THINGS, scale=(0.26, 0.26, 0.10), mats={0: glow}, collide=False, loose=True)
        a.static_mesh_component.set_cast_shadow(False)
        lamps.append(a)
    down = S.lamp("Mouth_Light", at(0.25, 0.10, -0.35), 8000.0, 5600.0, 15000.0, cls=unreal.SpotLight, rot=(0.0, -90.0, 0.0), outer=9.0, size=30.0)
    if eal.does_asset_exist(B.CRYPT + "Lamp"):
        again = piece(B.CRYPT, "Lamp", "Lamp_4", (4.35 - 3.75, -1.30 + 3.95, FOOT - 0.76), loose=True, collide=False)
        again.static_mesh_component.set_cast_shadow(False)
        again.static_mesh_component.set_default_custom_primitive_data_float(0, 2100.0)
        S.lamp("Landing_Lamp", at(4.35, -1.30, FOOT + 0.30), 460.0, 3200.0, 1100.0, to=again, size=6.0)
    hook = spot("Hook", "the load", "Unhook", (0.65, 0.0, FOOT + 1.05), 0.7, (24.0, 24.0, 34.0))
    lid = spot("Tin", "the lid", "Read", (1.1, -0.2, FOOT + 0.09), 0.0, (15.0, 15.0, 8.0))
    return loads, (small, glows), handle, pull, hook, tin, lid, lamps, down


def stand():
    for a in eas.get_all_level_actors():
        if (E.mine(a) or "TD_M31" in [str(t) for t in a.tags]) and str(a.get_folder_path()).split("/")[0] in ("Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_41", at(1.62, -2.55, 1.0), (0.0, 0.0, -90.0), PLAY)
    crypt()
    who = people()
    if who.get("Theo") is not None and eal.does_asset_exist(CAVE + "AS_TD_Theo_Crutches"):
        Y.crutches(who["Theo"])
    things, kit_spots, kinds, places, yaws = kit()
    loads, small, handle, pull, hook, tin, lid, lamps, down = foot()
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    m = E.put(unreal.TDMissionSupplies, "Mission_41", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, kit=things, kit_spots=kit_spots, kit_is=kinds, kit_places=places, kit_yaws=yaws, lena_by_sheet=V(-2.02, 0.52, 0.0), lena_by_sheet_yaw=184.0,
            ask_spot=spot("Ask", "Lena", "Ask", (-2.16, 0.52, 1.34), 0.3, (20.0, 24.0, 28.0)), plate_a=by.get("Plate_A"), plate_b=by.get("Plate_B"), start_at=V(1.62, -2.55, 0.0), sheet_at=V(*SHEET),
            load_three=loads[0], load_four=loads[1], load_five=loads[2], load_rests=[V(3.25, 1.45, FOOT), V(4.55, 1.40, FOOT), V(5.2, 0.9, FOOT)], load_lamp=small[0], load_glow=small[1], pull_handle=handle, pull_spot=pull, hook_spot=hook,
            tin=tin, tin_spot=lid, mouth_lamps=lamps, mouth_light=down)
    pic = drawing()
    if pic is not None:
        E.props(m, drawing=pic)
    if who.get("Lena") is not None:
        E.props(m, lena=who["Lena"])
    if who.get("Priya") is not None:
        E.props(m, priya=who["Priya"])
    log("%d things laid on the rock, moved %.2f to %.2f m" % (len(W.MOVED), min(W.MOVED or [0.0]) / 100.0, max(W.MOVED or [0.0]) / 100.0))
    log("mission placed: %s, %d things; stand-ins for: %s" % (", ".join(sorted(who)), len(things), ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_SUPPLIES", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_SUPPLIES_NO_RUN") != "1":
    main()
