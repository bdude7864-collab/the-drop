"""THE DROP - mission 4.3: the borehole camera and its cable, for td_ue_lake43_props.py (TD_LAKE=eye).
SM_Lake43_Eye: the origin is the middle of the lens, it looks along +x; slots Eye, Lamp (MI_Lake43_Lamp: scalar Glow, how bright its 24 small lamps are; Colour), Dome (MI_Lake43_Dome).
SM_Lake43_Cable: 20 m straight up from its lower end, which belongs at (-1.0, 0, 28.6) of the camera; slot Cable, a black band every metre."""
import unreal

eal = unreal.EditorAssetLibrary
OLD = "/Game/TheDrop/Props/Sump42/Materials/"


def build(W, custom, split):
    hard = eal.load_asset(W.HARD)
    tx, tc = W.three(W.TEX, W.SRC, "T_Lake43_Eye", up=True), W.three(W.TEX, W.SRC, "T_Lake43_Cable", up=True)
    lamp = W.instance(W.MATS, "MI_Lake43_Lamp", eal.load_asset(OLD + "M_Sump42_Lamp"), {}, {"On": 0.0, "Glow": 0.0}, {"Colour": (0.84, 0.92, 1.0, 1), "Body": (0.42, 0.40, 0.30, 1)})
    dome = W.instance(W.MATS, "MI_Lake43_Dome", eal.load_asset(OLD + "M_Sump42_Glass"), {"ORM": tx["ORM"]}, {"Clear": 0.05, "Scratches": 0.6, "Fog": 0.0})
    W.thing("SM_Lake43_Eye", {"Eye": W.instance(W.MATS, "MI_Lake43_Eye", hard, tx), "Lamp": lamp, "Dome": dome}, False)
    W.thing("SM_Lake43_Cable", {"Cable": W.instance(W.MATS, "MI_Lake43_Cable", hard, tc)}, False)
