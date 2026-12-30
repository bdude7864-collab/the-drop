"""THE DROP - mission 4.5: Dr Lena Ward dressed for the rope, and the loops of the people at the hole.

  q.ue("unreal/Python/td_ue_up45_loops.py", tag="[TD up45 loops]", who="lead", env={"TD_ROPE": "kit,Climbs,Hangs"})      parts: kit, or the name of a loop; without TD_ROPE all that has been exported

From export/Lena/Rope (blender/clothes/rope_lena.py, rope_up.py, webtex_rope.py; blender/cast/loops45.py) into Characters/Lena/Kit:
SKM_Lena_Kit_Rope: her clothes with a sit harness over them, maillon, croll, chest strap, two cow's tails clipped back to the belt, the hand ascender and its foot loop hanging at her right side.
SKM_Lena_Kit_Rope_Up: the same, but the ascender is in her right hand and its cord runs to the loop under her boots: only for AS_TD_Lena_Climbs, in any other pose cord and ascender are nowhere sensible.
Both follow her body through a leader pose as SKM_Lena_Kit does. All loops are on the MetaHuman's skeleton: AS_TD_Lena_* beside the kit, A_Lena_Backs, _Hugs, _Holds and _Points (4.3) in
Characters/Lena/Anims, AS_TD_Ruiz_Leans in Ruiz/Kit, AS_TD_Hale_Crew_Hauls in Fire/Hale.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_sump42_dive as W  # noqa: E402  the tools of the importer before

W.TAG = "[TD up45 loops]"
SRC = os.path.join(W.ROOT, "export", "Lena", "Rope")
CHARS = "/Game/TheDrop/Characters"
KIT, GEAR = CHARS + "/Lena/Kit", "/Game/TheDrop/Gear/Materials"
MEN = {"AS_TD_Ruiz_Leans": (CHARS + "/Ruiz/Kit", "SKM_Ruiz_Kit"), "AS_TD_Hale_Crew_Hauls": (CHARS + "/Fire/Hale", "SKM_Fire_Hale")}
LAKE = ("A_Lena_Backs", "A_Lena_Hugs", "A_Lena_Holds", "A_Lena_Points")
eal = unreal.EditorAssetLibrary
WANT = [s for s in os.environ.get("TD_ROPE", "").split(",") if s]


def kit():
    cloth = eal.load_asset(W.CLOTH)
    mats = {"M_Lena_" + g: eal.load_asset(KIT + "/MI_Lena_" + g) for g in ("Jacket", "Jumper", "Trousers", "Boots")}
    for g, s in (("Lena_Webbing", 0.16), ("Lena_MudWebbing", 0.10), ("Lena_RopeMetal", 0.40), ("Lena_Maillon", 0.45)):
        mats["M_" + g] = W.instance(KIT, "MI_" + g, cloth, W.three(KIT, SRC, "T_" + g, person=True), {"WetAmount": 0.0, "Specular": s})
    for g in ("Croll", "HandAscender"):
        mats["M_Gear_" + g] = eal.load_asset(GEAR + "/MI_Gear_" + g)
    mats["M_Skin"] = eal.load_asset(W.BUILT + "/Lena/Body/Materials/MI_Body_Baked_VT")
    for k, m in mats.items():
        if m is None:
            W.warn("no material for %s" % k)
    for n in ("SKM_Lena_Kit_Rope", "SKM_Lena_Kit_Rope_Up"):
        W.garment(n, mats, KIT, SRC)


def loop(name):
    folder, worn = MEN.get(name, (KIT, "SKM_Lena_Kit"))
    if name in LAKE:                                                                 # her loops in the water lie with the others of 4.2
        folder, worn = W.ANIMS, "SKM_Lena_Dive"
    body = (KIT if name not in MEN else folder) + "/" + worn
    rate = 40 if name.endswith("_Climbs") else 30
    ui = unreal.FbxImportUI()
    W.props(ui, import_materials=False, import_textures=False, create_physics_asset=False, automated_import_should_detect_type=False, import_mesh=False, import_as_skeletal=True,
            mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, import_animations=True, skeleton=eal.load_asset(W.SKEL if name not in MEN else eal.load_asset(body).get_editor_property("skeleton").get_path_name()))
    W.props(ui.anim_sequence_import_data, import_bone_tracks=True, import_custom_attribute=False, use_default_sample_rate=False, custom_sample_rate=rate)
    s = W.bring(os.path.join(SRC, name + ".fbx"), folder, name, ui)
    W.props(s, retarget_source_asset=eal.load_asset(body))
    eal.save_loaded_asset(s, False)
    W.log("%s/%s: %.3f s on %s" % (folder, name, s.get_play_length(), s.get_editor_property("skeleton").get_name()))


def main():
    if not WANT or "kit" in WANT:
        kit()
    for n in ["AS_TD_Lena_" + k for k in ("Climbs", "Hangs", "Hoists", "HoldsOut", "Walk")] + list(LAKE) + list(MEN):
        if (not WANT or any(n.endswith("_" + w) for w in WANT)) and os.path.exists(os.path.join(SRC, n + ".fbx")):
            loop(n)
    if os.environ.get("TD_STAGE") == "1":
        import td_ue_up45_stage
        td_ue_up45_stage.build(W.log)
    W.log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
