"""THE DROP - mission 4.3 "DW-3": Lena's lunch box with the logger in it, the borehole camera.

  q.ue("unreal/Python/td_ue_lake43_props.py", tag="[TD lake43 props]", who="lead", env={"TD_LAKE": "box"})      parts: box, eye; without TD_LAKE all that has been exported

From export/lake43 (blender/lake43/td_lake43_box.py, td_lake43_eye.py) into Props/Lake43.
SM_Lake43_Box_Open: the origin is the middle of the display's glass, it looks along +z, its upper edge lies towards +x, the reader's right is +y. Slots: Box, Plastic, Glass (UV 0 to 1).
SM_Lake43_Wheel at (1.20, 7.55, -0.20), turns round its z. SM_Lake43_Button at (-2.70, 6.50, 0.00), goes down along -z by 0.15. SM_Lake43_Card at (-4.60, -1.40, -0.50), comes out along -x.
SM_Lake43_Box_Shut, SM_Lake43_Cord: the origin is the pipe's axis at the water.

M_Lake43_Plastic (slot Plastic): clear plastic gone yellow, translucent; Dense 1 how much of its own colour it has. M_Lake43_Display: Picture (1 paper, 0 ink), Backlight 0 to 1; MI_Lake43_Display is what
the glass wears until somebody gives it a picture.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_sump42_dive as W  # noqa: E402  the tools of the importer before

W.TAG = "[TD lake43 props]"
W.SRC, W.DEST = os.path.join(W.ROOT, "export", "lake43"), "/Game/TheDrop/Props/Lake43"
W.MATS, W.TEX = W.DEST + "/Materials", W.DEST + "/Textures"
WANT = [s for s in os.environ.get("TD_LAKE", "box,eye").split(",") if s]
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
P, S = unreal.MaterialProperty, unreal.MaterialSamplerType
FRESH = os.environ.get("TD_MASTER") == "1"
LEVEL = "/Game/TheDrop/Dev/L_Dev_Lake43"


def custom(m, code, names, x=-500, y=100, kind="FLOAT4"):
    c = W.node(m, "Custom", x, y, code=code, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_" + kind))
    ins = []
    for k in names:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    return c


def split(m, c):
    rgb, a = W.node(m, "ComponentMask", -250, 100, r=True, g=True, b=True, a=False), W.node(m, "ComponentMask", -250, 300, r=False, g=False, b=False, a=True)
    W.join(c, "", rgb, "")
    W.join(c, "", a, "")
    return rgb, a


def plastic(tx):
    path = W.MATS + "/M_Lake43_Plastic"
    if eal.does_asset_exist(path) and not FRESH:
        return eal.load_asset(path)
    m = W.fresh("M_Lake43_Plastic")
    W.props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False)
    bc = W.node(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=tx["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = W.node(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=tx["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = W.node(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=tx["Normal"], sampler_type=S.SAMPLERTYPE_NORMAL)
    d = W.node(m, "ScalarParameter", -900, 850, parameter_name="Dense", default_value=1.0)
    f = W.node(m, "Fresnel", -900, 950, exponent=3.0, base_reflect_fraction=0.0)
    c = custom(m, "return float4(C, saturate(A * Dense + (1 - A) * 0.45 * F));", ("C", "A", "Dense", "F"))
    for a, pin, to in ((bc, "RGB", "C"), (bc, "A", "A"), (d, "", "Dense"), (f, "", "F")):
        W.join(a, pin, c, to)
    rgb, a = split(m, c)
    os.environ["TD_LAMP_NO_RUN"] = "1"
    import td_ue_lamp_near as LN
    near = LN.share(m)                                                                     # his lamp gives the solid parts of the box this much and no more
    for what, to in ((rgb, P.MP_BASE_COLOR), (W.node(m, "Constant", -250, 600, r=0.45), P.MP_SPECULAR)):
        t = W.node(m, "Multiply", -80, 100)
        W.join(what, "", t, "A")
        W.join(near, "", t, "B")
        mel.connect_material_property(t, "", to)
    mel.connect_material_property(a, "", P.MP_OPACITY)
    mel.connect_material_property(orm, "G", P.MP_ROUGHNESS)
    mel.connect_material_property(n, "RGB", P.MP_NORMAL)
    return W.done(m)


def display():
    path = W.MATS + "/M_Lake43_Display"
    if not eal.does_asset_exist(path) or FRESH:
        m = W.fresh("M_Lake43_Display")
        t = W.node(m, "TextureSampleParameter2D", -900, 0, parameter_name="Picture", texture=eal.load_asset("/Engine/EngineResources/WhiteSquareTexture"), sampler_type=S.SAMPLERTYPE_COLOR)
        b = W.node(m, "ScalarParameter", -900, 300, parameter_name="Backlight", default_value=0.0)
        c = custom(m, "return lerp(float3(0.022, 0.026, 0.024), float3(0.165, 0.190, 0.130), T);", ("T",), kind="FLOAT3")
        W.join(t, "R", c, "T")
        e = custom(m, "return C * B * 2.2;", ("C", "B"), -200, 300, "FLOAT3")
        W.join(c, "", e, "C")
        W.join(b, "", e, "B")
        mel.connect_material_property(c, "", P.MP_BASE_COLOR)
        mel.connect_material_property(e, "", P.MP_EMISSIVE_COLOR)
        mel.connect_material_property(W.node(m, "Constant", -200, 500, r=0.38), "", P.MP_ROUGHNESS)
        W.done(m)
    return W.instance(W.MATS, "MI_Lake43_Display", eal.load_asset(path), {}, {"Backlight": 0.0})


def box():
    tx = W.three(W.TEX, W.SRC, "T_Lake43_Box", up=True)
    mats = {"Box": W.instance(W.MATS, "MI_Lake43_Box", eal.load_asset(W.HARD), tx), "Plastic": W.instance(W.MATS, "MI_Lake43_Plastic", plastic(tx), tx, {"Dense": 1.0}), "Glass": display()}
    for n in ("Box_Open", "Box_Shut", "Wheel", "Button", "Card", "Cord"):
        W.thing("SM_Lake43_" + n, mats, n == "Cord")


def stage():
    """A dark place with one lamp, everything where he would see it."""
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)

    def put(cls, at, rot=(0, 0, 0)):
        return eas.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))

    def lay(path, at, rot=(0, 0, 0), scale=None):
        if not eal.does_asset_exist(path):
            return
        a = put(unreal.StaticMeshActor, at, rot)
        a.static_mesh_component.set_static_mesh(eal.load_asset(path))
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if scale:
            a.set_actor_scale3d(unreal.Vector(*scale))
        return a

    def lamp(at, rot, cd, cone=38.0):
        l_ = put(unreal.SpotLight, at, rot).get_component_by_class(unreal.SpotLightComponent)
        l_.set_mobility(unreal.ComponentMobility.MOVABLE)
        W.props(l_, intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, outer_cone_angle=cone, inner_cone_angle=6.0, attenuation_radius=600.0, source_radius=1.2, light_color=unreal.Color(r=255, g=244, b=226, a=255))
    put(unreal.PlayerStart, (-300, 0, 120))
    k = put(unreal.SkyLight, (0, 0, 500)).get_component_by_class(unreal.SkyLightComponent)
    k.set_mobility(unreal.ComponentMobility.MOVABLE)
    W.props(k, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=eal.load_asset("/Engine/EngineResources/GrayTextureCube") or eal.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"), intensity=0.08)
    f = lay("/Engine/BasicShapes/Cube", (0, 0, -10), scale=(40, 60, 0.2))
    f.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
    # the open box stands on its edge before him: the glass looks at him, 38 cm away
    lay(W.DEST + "/SM_Lake43_Box_Open", (0, 0, 170), (90, 0, 0))
    for n, (x, y, z) in (("Wheel", (1.20, 7.55, -0.20)), ("Button", (-2.70, 6.50, 0.0)), ("Card", (-4.60, -1.40, -0.50))):
        lay(W.DEST + "/SM_Lake43_" + n, (-z, y, 170 + x), (90, 0, 0))
    lamp((-46, 4, 182), (-14, 0, 0), 2.5)
    # the shut one at the pipe
    for n in ("Box_Shut", "Cord"):
        lay(W.DEST + "/SM_Lake43_" + n, (0, 400, 120))
    c = lay("/Engine/BasicShapes/Cylinder", (0, 400, 150), scale=(0.406, 0.406, 3.0))
    c.static_mesh_component.set_material(0, eal.load_asset("/Game/TheDrop/Dev/M_Dev_Floor"))
    lamp((-150, 420, 190), (-30, -8, 0), 9.0)
    lay(W.DEST + "/SM_Lake43_Eye", (0, 800, 160), (0, 180, 0))
    lay(W.DEST + "/SM_Lake43_Cable", (1.0, 800, 188.6), (0, 180, 0))                # its place on the camera, which has been turned round
    lamp((-60, 790, 178), (-14, 9, 0), 1.6)
    W.log("stage saved %s" % les.save_current_level())


def main():
    if "box" in WANT:
        box()
    if "eye" in WANT and os.path.exists(os.path.join(W.SRC, "SM_Lake43_Eye.fbx")):
        import td_ue_lake43_eye
        td_ue_lake43_eye.build(W, custom, split)
    if os.environ.get("TD_STAGE") == "1":
        stage()
    W.log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
