"""THE DROP - the wet line along Layer 2's flooded hollow. Where the still water meets the bank, the rubble and dust
are wet: darker and with a sheen for a hand's width above the water, fading out higher up, along a line that wanders a
little as wet stone does. Before, the bank met the water in a hard, dry edge.

The water fills the hollow up to one level, so anything at that height is at the water's edge (the bank, the slab
lying on it, a wheel standing in it): the wet line is a band in world height laid into Layer 2's own materials
(td_ue_dalton.py's NEW ones) and the dusty copies of the street's (td_ue_l2_dust.py) when they are made. Set WATER_Z
(cm) first; with it None, materials are made dry. (A decal would do it too, but this way the baked props are left alone.
Under Substrate, a deferred decal material must use a translucent blend mode, or it fails to compile.)
"""
import unreal

WATER_Z = None
# the band, in cm about the water: wet stone up to +8, dry again by +14 (wet stone has a clear upper edge), the line
# wandering by several cm
BAND = {"below": 12.0, "full": 8.0, "fade": 6.0, "wander": 8.0, "dark": 0.45, "rough": 0.35}

mel = unreal.MaterialEditingLibrary


def _ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def _wet(m, x, y):
    """0..1, how wet the surface is at this height. Plain nodes, so the world height keeps its precision this deep."""
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, x, y)
    z = _ex(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=False, g=False, b=True, a=False)
    mel.connect_material_expressions(wp, "", z, "")
    h0 = _ex(m, unreal.MaterialExpressionSubtract, x + 300, y, const_b=float(WATER_Z))
    mel.connect_material_expressions(z, "", h0, "A")
    n = _ex(m, unreal.MaterialExpressionNoise, x + 150, y + 150, scale=0.02, levels=2,
            output_min=-0.5 * BAND["wander"], output_max=0.5 * BAND["wander"], turbulence=False)
    h = _ex(m, unreal.MaterialExpressionAdd, x + 450, y)
    mel.connect_material_expressions(h0, "", h, "A")
    mel.connect_material_expressions(n, "", h, "B")
    up = _ex(m, unreal.MaterialExpressionSubtract, x + 600, y, const_b=BAND["full"])
    mel.connect_material_expressions(h, "", up, "A")
    upd = _ex(m, unreal.MaterialExpressionDivide, x + 750, y, const_b=BAND["fade"])
    mel.connect_material_expressions(up, "", upd, "A")
    dry = _ex(m, unreal.MaterialExpressionOneMinus, x + 900, y)
    mel.connect_material_expressions(upd, "", dry, "")
    a1 = _ex(m, unreal.MaterialExpressionSaturate, x + 1050, y)
    mel.connect_material_expressions(dry, "", a1, "")
    dn = _ex(m, unreal.MaterialExpressionAdd, x + 600, y + 150, const_b=BAND["below"])
    mel.connect_material_expressions(h, "", dn, "A")
    dnd = _ex(m, unreal.MaterialExpressionMultiply, x + 750, y + 150, const_b=0.25)
    mel.connect_material_expressions(dn, "", dnd, "A")
    a2 = _ex(m, unreal.MaterialExpressionSaturate, x + 900, y + 150)
    mel.connect_material_expressions(dnd, "", a2, "")
    wet = _ex(m, unreal.MaterialExpressionMultiply, x + 1200, y + 50)
    mel.connect_material_expressions(a1, "", wet, "A")
    mel.connect_material_expressions(a2, "", wet, "B")
    return wet


def wet_line(m, base, base_out, rough, rough_out, x=-3200, y=2300):
    """Lay the wet line over a material's colour and roughness; returns the (base, roughness) nodes to connect, or the
    ones given when WATER_Z is None. Wet stone is the same stone, darker, with a sheen."""
    if WATER_Z is None:
        return (base, base_out), (rough, rough_out)
    wet = _wet(m, x, y)
    dk = _ex(m, unreal.MaterialExpressionLinearInterpolate, x + 1400, y - 100, const_a=1.0, const_b=BAND["dark"])
    mel.connect_material_expressions(wet, "", dk, "Alpha")
    b = _ex(m, unreal.MaterialExpressionMultiply, x + 1600, y - 100)
    mel.connect_material_expressions(base, base_out, b, "A")
    mel.connect_material_expressions(dk, "", b, "B")
    sh = _ex(m, unreal.MaterialExpressionLinearInterpolate, x + 1400, y + 100, const_a=1.0, const_b=BAND["rough"])
    mel.connect_material_expressions(wet, "", sh, "Alpha")
    r = _ex(m, unreal.MaterialExpressionMultiply, x + 1600, y + 100)
    mel.connect_material_expressions(rough, rough_out, r, "A")
    mel.connect_material_expressions(sh, "", r, "B")
    return (b, ""), (r, "")
