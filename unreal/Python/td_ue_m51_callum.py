"""THE DROP - Callum for the rope (mission 5.1) into the project: the club's yellow suit with harness and gloves, the helmet with its strap shut and open, and seven loops.

  tools\\td ue unreal/Python/td_ue_m51_callum.py --tag "[TD people]" --no-level [--env TD_ONLY=loops | meshes | textures]

Made by blender/m51/td_m51_callum.py, td_m51_colour.py, td_m51_helmet.py and td_m51_loops.py; everything goes to /Game/TheDrop/Characters/Callum/Rope. What can be wrong with him is in the kit twice:
M_Callum_LegGood / LegBad, WaistGood / WaistBad (MI_Callum_Webbing) and GateShut / GateOpen (MI_Callum_Metal); whichever is not to be seen wears M_Callum_Nothing (ATDMissionPupil::ShowFault)."""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_ue_people as P  # noqa: E402

eal = unreal.EditorAssetLibrary
DEST, SRC = "/Game/TheDrop/Characters/Callum/Rope", os.path.join(P.ROOT, "export", "Callum", "Rope")
THEO = "/Game/TheDrop/Characters/Theo/Kit"
ONLY = [x for x in os.environ.get("TD_ONLY", "").split(",") if x]
LOOPS = ("Stands", "Walk", "Down", "Frozen", "Climbs", "Sits", "Works")


def twin(name, of):
    path = DEST + "/" + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(of, path)
        eal.save_asset(path, False)
    return eal.load_asset(path)


def main():
    kit = eal.load_asset("/Game/TheDrop/Characters/Fire/M_TD_FireKit")
    if not ONLY or "textures" in ONLY:
        for g in ("SuitTop", "SuitLegs", "SuitBoots"):
            tx = {k: P.texture(DEST, os.path.join(SRC, "T_Callum_%s_%s.png" % (g, k)), "T_Callum_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")}
            P.instance(DEST, "MI_Callum_" + g, kit, tx, WetAmount=0.06, Specular=0.36 if g == "SuitBoots" else 0.26)
    web, metal = twin("MI_Callum_Webbing", THEO + "/MI_Theo_Webbing"), twin("MI_Callum_Metal", THEO + "/MI_Theo_Metal")
    none = P.nothing(DEST, "M_Callum_Nothing")
    mats = {"M_Callum_" + g: eal.load_asset(DEST + "/MI_Callum_" + g) for g in ("SuitTop", "SuitLegs", "SuitBoots")}
    mats.update({"M_Callum_Webbing": web, "M_Callum_LegGood": web, "M_Callum_WaistGood": web, "M_Callum_LegBad": none, "M_Callum_WaistBad": none, "M_Callum_Metal": metal, "M_Callum_GateShut": metal, "M_Callum_GateOpen": none})
    mats["M_Eli_Gloves"] = eal.load_asset("/Game/TheDrop/Characters/Eli/Arms/M_Eli_Gloves")
    for g in ("Croll", "HandAscender", "Descender"):
        mats["M_Gear_" + g] = eal.load_asset(P.GEAR + "/MI_Gear_" + g)
    mats.update({"M_Theo_" + g: eal.load_asset(THEO + "/MI_Theo_" + g) for g in ("Helmet", "Webbing", "Metal", "Cap")})
    P.log("without a material: %s" % (", ".join(k for k, m in mats.items() if m is None) or "none"))
    if not ONLY or "meshes" in ONLY:
        P.clothes(DEST, SRC, "SKM_Callum_Rope", mats)
        for n in ("SM_Callum_Helmet", "SM_Callum_Helmet_Open"):
            P.hat(DEST, SRC, n, mats)
    if not ONLY or "loops" in ONLY:
        for way in LOOPS:
            P.stand(DEST, os.path.join(SRC, "AS_TD_Callum_%s.fbx" % way), "AS_TD_Callum_" + way)
    P.log("done: %s" % ", ".join(sorted(a.rsplit("/", 1)[-1].split(".")[0] for a in eal.list_assets(DEST, recursive=False))))


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("[TD people] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()