"""THE DROP - M_TD_LampNear and M_TD_LampHands: the light functions of the head lamp and of what it throws back on his hands. They keep what the lamp hits at arm's length
from burning out, and leave the hands lit.

Real light grows with the inverse square of the distance: the rope in the middle of the beam, 40 cm off, would get forty times the light of a wall
2.5 m away, while the gloves below it stand in the beam's weak rim. So the lamp is held back by how much light arrives, not by distance: the first
material knows the beam (the fit below is TD_HeadLamp.ies to within a few percent), works out the light E that a point would get, in units of the
beam's middle at 1 m, and bends it so that it never passes a cap: share = 1 / sqrt(1 + (E / cap)^2). Within arm's reach the cap is NEAR, where people
stand to talk (1.4 to 1.8 m) it is TALK, so that a face keeps its colours, from 3.2 m on it is FAR, where a wall still shows the pool of the beam. The rope
gets little more light than a wall at 2.5 m, the gloves nearly all of theirs.

Those caps are right where walls stand around him. On a rope in the great hole nothing is lit but what he holds, the eye opens for the black beyond, and gloves and rope were
white. So near things get no more light than the eye, as far as it is open, can take: ARM and FACE are lux times exposure (View.PreExposure), so 3.2 on a brown glove gives
about twice middle grey whatever the scene; from 2 m on they may take more, four times as much at 6 m. So the lamp need not go dark altogether because somebody stands near,
and what lies behind them can still be seen. The lamp tells how strong it is just now (Candela). A picture taken by a scene capture has no eye (exposure 1): there the old caps stay.
UTDHeadLampComponent puts them on the beam and on the glow, and sets Candela.
The lamp itself goes down to a twentieth for a face before it (TD_LampFace). NEAR, TALK and FAR are shares of the full lamp (FULL): when it is low they rise by as much, or his own
hands would be dimmed twice.
Translucent things get no light function at all: beside a dim instrument the clear plastic of Lena's lunch box (4.3) shone like a lamp. Their materials take the same share off
their own colour: share(m) makes the node, and MPC_TD_Lamp tells it what the lamp is doing (Candela is 1 while it is off).

    tools/td ue unreal/Python/td_ue_lamp_near.py --tag "[TD lamp]" --no-level        TD_LAMP_NO_RUN=1: only the functions, for another script
"""
import os

import unreal

PATH, NEAR, TALK, FAR, FULL = "/Game/TheDrop/Gear", 0.065, 0.28, 0.75, 2880.0
ARM, FACE, GLOW = 3.2, 6.0, 0.5
BEAM = """float3 lamp = C + (View.ViewForward * 2.0 + View.ViewUp * 10.0);   // where UTDHeadLampComponent puts it
float3 d = W - lamp;
float r2 = max(dot(d, d) * 0.0001, 0.01);                            // square metres
float a = degrees(acos(clamp(dot(normalize(d), View.ViewForward), -1.0, 1.0)));
float beam = 0.43 * exp(-0.0742 * a) + 0.57 * exp(-a * a / 47.3);
float s = sqrt(r2), arm = smoothstep(0.6, 1.4, s), room = smoothstep(1.8, 3.2, s);
float cap = lerp(lerp(%.3f, %.3f, arm), %.3f, room) * max(1.0, %.1f / I);
float eye = View.PreExposure;
if (abs(eye - 1.0) > 1e-5) { cap = min(cap, lerp(A, T, arm) * (1.0 + 3.0 * smoothstep(2.0, 6.0, s)) / (eye * I)); }
float e = beam / r2 / cap;
return 1.0 / sqrt(1.0 + e * e);""" % (NEAR, TALK, FAR, FULL)
HANDS = """float eye = View.PreExposure;                                        // the glow stands 1.2 m behind his hands
return abs(eye - 1.0) > 1e-5 ? min(1.0, %.2f * 1.5 / (eye * I)) : 1.0;""" % GLOW
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def make(name, code, pins, numbers):
    full = PATH + "/" + name
    m = eal.load_asset(full) if eal.does_asset_exist(full) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, PATH, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):                                            # delete_all_material_expressions can crash the editor: one by one
        left = list(mel.get_material_expressions(m))
        for e in left:
            mel.delete_material_expression(m, e)
        if not left:
            break
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    ins = []
    for k in pins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    for k, v in (("code", code), ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("description", "keeps the near field in check"), ("inputs", ins)):
        c.set_editor_property(k, v)
    for n, (pin, k, v) in enumerate(numbers):                     # UTDHeadLampComponent sets them
        p = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 320 + 100 * n)
        p.set_editor_property("parameter_name", k)
        p.set_editor_property("default_value", v)
        assert mel.connect_material_expressions(p, "", c, pin)
    if "W" in pins:
        assert mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -700, 0), "", c, "W")
        assert mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -700, 160), "", c, "C")
    assert mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.log("[TD lamp] %s: saved %s, domain %s" % (name, eal.save_loaded_asset(m, False), m.get_editor_property("material_domain")))


def numbers():
    """What the lamp is doing just now, for materials that it lights without its light function."""
    full = PATH + "/MPC_TD_Lamp"
    c = eal.load_asset(full) if eal.does_asset_exist(full) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MPC_TD_Lamp", PATH, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    have = [str(p.get_editor_property("parameter_name")) for p in c.get_editor_property("scalar_parameters")]
    if have != ["Candela", "Arm", "Talk"]:
        out = []
        for k, v in (("Candela", 1.0), ("Arm", ARM), ("Talk", FACE)):
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", k)
            p.set_editor_property("default_value", v)
            out.append(p)
        c.set_editor_property("scalar_parameters", out)
        unreal.log("[TD lamp] MPC_TD_Lamp: saved %s" % eal.save_loaded_asset(c, False))
    return c


def share(m, x=-900, y=1100):
    """A node in the material m: which share of the lamp's light a near place may keep, 0 to 1."""
    ins = []
    for k in "WCIAT":
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    n = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    for k, v in (("code", BEAM), ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("description", "what the lamp's light function does for solid things"), ("inputs", ins)):
        n.set_editor_property(k, v)
    assert mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, x - 300, y), "", n, "W")
    assert mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, x - 300, y + 120), "", n, "C")
    for q, (pin, k) in enumerate((("I", "Candela"), ("A", "Arm"), ("T", "Talk"))):
        p = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x - 300, y + 240 + 100 * q)
        p.set_editor_property("collection", numbers())
        p.set_editor_property("parameter_name", k)
        assert mel.connect_material_expressions(p, "", n, pin)
    return n


if os.environ.get("TD_LAMP_NO_RUN") != "1":
    try:
        make("M_TD_LampNear", BEAM, "WCIAT", (("I", "Candela", FULL), ("A", "Arm", ARM), ("T", "Talk", FACE)))
        make("M_TD_LampHands", HANDS, "I", (("I", "Candela", 98.0),))
        numbers()
        unreal.log("[TD lamp] done")
    except Exception as e:  # noqa: the editor must still quit
        import traceback
        unreal.log_error("[TD lamp] FAILED: %s\n%s" % (e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
