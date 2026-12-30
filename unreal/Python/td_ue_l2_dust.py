"""THE DROP - the collapse's limestone dust on Layer 2's block of Dalton Street (the road, the pavements, the buildings
and the cars that came down with them). The block uses the city's own materials, which stay clean up on the surface, so
each one the block uses gets a dusty copy here (/Game/TheDrop/Environment/L2/Materials/Dust/<name>_Dust): the city
material's own graph with a dust layer laid over it. Everything in the level made of a city material uses the copies:
the block, and the street's own pieces (the paving, the walls); the baked props keep the dust they were baked with.

The dust lies on what faces up (the road, the kerbs, sills, car roofs and bonnets), in drifts a few metres across; between
them it is a film that the road shows through, thicker in the joints and cracks. It is a photograph of grit and small chips
(T_L2_Grit, tools/td_polyhaven.py's rocks_ground_09), brought to the colour the L2 props were baked with (tools/td_bake_props.py,
DUST_COL["l2"]) and laid from above in world space, with its own relief. An upright face keeps almost nothing: there it lies on the
bricks' upper edges (the normal map's own upward side) and in their joints (the material's own occlusion), more of it in some places than
in others, and a little has run down in soft streaks (the grunge out of plaster scans that the flats use). It takes the shine off and
covers metal. (Until Dec 22 it was one flat colour with blurred noise, and hid the street; then walls wore the grit's picture enlarged,
whose stones had hard outlines and read as camouflage paint.)

td_ue_dalton.py does this on a rebuild. To put it into the saved level without a rebuild, run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_l2_dust.py -unattended
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_l2_shore as tshore  # noqa: E402

TAG = "[TD dust]"
LEVEL = "/Game/TheDrop/Maps/L_L2_DaltonStreet"
DUST_DIR = "/Game/TheDrop/Environment/L2/Materials/Dust"
FOLDER = "L2/Block"
# the street's own materials: the city kit's and the textured kit (asphalt, brick, concrete) it shares with Halloran Court
STREET_ROOTS = ("/Game/TheDrop/City/", "/Game/TheDrop/Materials/HC/")
DUST = {"col": (0.40, 0.385, 0.35), "rough": 0.93}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

COVER_HLSL = r"""
// Pic: the grit at 2.9 m a tile, Far: the same at 14 m (both from above on what faces up, from the side on walls). Broad, Runs: soft stains and runs
// from a grunge mask. Base: the street's own colour here. Up: how far the mesh faces up, Nz: the same with its relief, Ao: its hollows. Returns the
// dust's colour and how much of it lies here.
float up = saturate((Up - 0.45) / 0.4);
float l = dot(Pic, 0.3333) / 0.18, m = dot(Far, 0.3333) / 0.18;
float b = dot(Base, float3(0.30, 0.59, 0.11));
// it lies in drifts, and between them as a film that is thicker on dark, coarse things; the street shows through that
float drift = smoothstep(0.88, 1.30, m + (l - 1.0) * 0.10);
float film = 0.40 + 0.24 * saturate((0.20 - b) * 4.0) + (m - 0.9) * 0.36 + (l - 1.0) * 0.10;
float top = up * lerp(clamp(film, 0.22, 0.76), 0.92, drift);
// an upright face: next to nothing on it (FILM: a breath, more of it on the cars), some on every small ledge and in the joints, soft streaks below them
float some = 0.25 + 1.15 * Broad.r;
float ledge = saturate((Nz - max(Up, 0.0) - 0.04) * 2.4);
float joint = saturate((0.96 - Ao) * 5.0);
float side = FILM * (1.0 + 1.6 * Broad.r) + some * (0.46 * ledge + 0.27 * joint) + 0.11 * smoothstep(0.30, 0.95, Runs.g) * Broad.r;
float3 g = lerp(l * 0.18, Pic, 0.45) * float3(1.04, 1.0, 0.94) / 0.18;
OutCover = saturate(max(top, min(side, 0.75) * (1.0 - up)));
return saturate(Col * lerp(0.92, lerp(0.60, 1.0, saturate(m * 0.8)), up) * lerp(1.0, g, 0.62 * up));
"""
GRIT = "/Game/TheDrop/Environment/L2/Textures/T_L2_Grit_"
GRUNGE = "/Game/TheDrop/Props/Home/Textures/T_Home_Ph_Grunge_M"          # red: broad soft stains, green: runs down a wall (blender/td_home_photo.py)


def _ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def _node(m, code, pins, width, x, y, name):
    """A custom node with one output, width numbers wide."""
    c = _ex(m, unreal.MaterialExpressionCustom, x, y, code=code, description=name, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % width))
    ins = []
    for n in pins:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    return c


def _input(m, prop):
    """(node, output name) wired into a material input, or (None, "")."""
    node = mel.get_material_property_input_node(m, prop)
    if node is None:
        return None, ""
    return node, str(mel.get_material_property_input_node_output_name(m, prop) or "")


class Pins:
    """Reads and wires a material's inputs: its own or, where it speaks through material attributes (the cars' lacquered paint, mat_car_pbr in
    td_ue_city.py), the pins of the MakeMaterialAttributes in front of its one input."""
    NAMES = {MP.MP_BASE_COLOR: "BaseColor", MP.MP_ROUGHNESS: "Roughness", MP.MP_METALLIC: "Metallic", MP.MP_NORMAL: "Normal", MP.MP_AMBIENT_OCCLUSION: "AmbientOcclusion"}
    FEED = {"Roughness": "OutRough", "Metallic": "OutMetal"}        # the output of "TD car body" that goes there; the API cannot say which one it is

    def __init__(self, m):
        self.m, self.att, self.ok = m, None, True
        if m.get_editor_property("use_material_attributes"):
            self.att = mel.get_material_property_input_node(m, MP.MP_MATERIAL_ATTRIBUTES)
            self.ok = isinstance(self.att, unreal.MaterialExpressionMakeMaterialAttributes)

    def pin(self, name):
        names = [str(n) for n in mel.get_material_expression_input_names(self.att)]
        node = dict(zip(names, mel.get_inputs_for_material_expression(self.m, self.att))).get(name)
        if node is None:
            return None, ""
        outs = [str(o.get_editor_property("output_name")) for o in node.get_editor_property("additional_outputs")] if isinstance(node, unreal.MaterialExpressionCustom) else []
        return node, self.FEED[name] if self.FEED.get(name) in outs else ""

    def get(self, prop):
        return _input(self.m, prop) if self.att is None else self.pin(self.NAMES[prop])

    def put(self, node, out, prop):
        ok = mel.connect_material_property(node, out, prop) if self.att is None else mel.connect_material_expressions(node, out, self.att, self.NAMES[prop])
        if not ok:
            unreal.log_warning("%s %s: could not wire %s" % (TAG, self.m.get_name(), self.NAMES[prop]))


def _lerp(m, a, a_out, b, alpha, x, y):
    lp = _ex(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    mel.connect_material_expressions(a, a_out, lp, "A")
    mel.connect_material_expressions(b, "", lp, "B")
    mel.connect_material_expressions(alpha, "", lp, "Alpha")
    return lp


# On the surface a parked car's colour comes from its number among the instances. Here each car is an actor of its own, so all of them would get the
# first colour of the palette (silver): the dusty copy asks for CarColour instead, and each car's instance has its own (tenths of the palette in
# td_ue_city.py: silver, black, white, navy, red, grey, green, blue, light grey, black).
CAR_COLOURS = (0.45, 0.35, 0.25, 0.75, 0.65, 0.15, 0.55, 0.05, 0.85)


def _own_colour(m):
    """The instance's random number replaced by the parameter CarColour."""
    every = list(mel.get_material_expressions(m))
    for e in every:
        if not isinstance(e, unreal.MaterialExpressionPerInstanceRandom):
            continue
        p = _ex(m, unreal.MaterialExpressionScalarParameter, -3000, 0, parameter_name="CarColour", default_value=0.05)
        for c in every:
            try:
                names, ins = mel.get_material_expression_input_names(c), mel.get_inputs_for_material_expression(m, c)
            except Exception:  # noqa: an expression without inputs
                continue
            for n, i in zip(names, ins):
                if i == e:
                    mel.connect_material_expressions(p, "", c, str(n))


def dusty(src):
    """The dusty copy of a city material (made again from the city one, so it follows any change to it)."""
    name = src.get_name() + "_Dust"
    path = DUST_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = eal.duplicate_asset(src.get_path_name().split(".")[0], path)
    if m is None:
        raise RuntimeError("could not copy " + src.get_name())
    pins = Pins(m)
    if not pins.ok:                                        # attributes that come from somewhere else: no colour to lay the dust over
        eal.delete_asset(path)
        return None
    if "Car" in src.get_name():
        _own_colour(m)
    x = -2600
    base, base_out = pins.get(MP.MP_BASE_COLOR)
    if base is None:
        base, base_out = _ex(m, unreal.MaterialExpressionConstant3Vector, x + 450, 900,
                             constant=unreal.LinearColor(0.5, 0.5, 0.5, 1.0)), ""
    # the grit's picture from above, near and far, and how much of it lies here
    vn = _ex(m, unreal.MaterialExpressionVertexNormalWS, x, 1400)
    upz = _ex(m, unreal.MaterialExpressionComponentMask, x + 200, 1400, r=False, g=False, b=True, a=False)
    mel.connect_material_expressions(vn, "", upz, "")
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, x, 1550)
    pics = {}
    # on cars and street furniture only the fine grit stayed lying: the same picture, read smaller
    k = 0.30 if "Car" in src.get_name() else 0.5 if src.get_name() in ("M_City_StreetBlack", "M_City_StreetPaint", "M_City_BinGold") else 1.0
    pick = "float3 a = abs(N); float2 q = a.z > 0.55 ? P.xy : (a.x > a.y ? P.yz : P.xz); "        # from above, or square on to the wall
    for i, (key, code, t, blur) in enumerate((("Pic", pick + "return q / %.1f;" % (290.0 * k), "BC", 0), ("Far", pick + "return q / %.1f;" % (1430.0 * k ** 0.5), "BC", 0),
                                              ("N", "return P.xy / %.1f;" % (290.0 * k), "N", 0),
                                              ("Broad", "float3 a = abs(N); return float2((a.x > a.y ? P.y : P.x) / 710.0, P.z / 590.0);", "M", 1),
                                              ("Runs", "float3 a = abs(N); return float2((a.x > a.y ? P.y : P.x) / 260.0, -P.z / 1300.0);", "M", 1))):
        uv = _node(m, code, ("P", "N"), 2, x + 300, 1550 + 200 * i, "TD dust picture")
        mel.connect_material_expressions(wp, "", uv, "P")
        mel.connect_material_expressions(vn, "", uv, "N")
        more = dict(mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_BIAS, const_mip_value=blur) if blur else {}
        kind = {"N": "NORMAL", "M": "MASKS"}.get(t, "COLOR")
        pics[key] = _ex(m, unreal.MaterialExpressionTextureSample, x + 450, 1550 + 200 * i, texture=eal.load_asset(GRUNGE if t == "M" else GRIT + t),
                        sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind), **more)
        mel.connect_material_expressions(uv, "", pics[key], "UVs")
    # the surface's own relief and hollows: how far each spot of it faces up, and the joints
    nrm, nrm_out = pins.get(MP.MP_NORMAL)
    own = m.get_editor_property("tangent_space_normal")
    relief, relief_out = (vn, "") if nrm is None else (nrm, nrm_out)
    if nrm is not None and own:
        relief, relief_out = _ex(m, unreal.MaterialExpressionTransform, x + 200, 2900, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT,
                                 transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD), ""
        mel.connect_material_expressions(nrm, nrm_out, relief, "")
    rz = _ex(m, unreal.MaterialExpressionComponentMask, x + 450, 2900, r=False, g=False, b=True, a=False)
    mel.connect_material_expressions(relief, relief_out, rz, "")
    hollow, hollow_out = pins.get(MP.MP_AMBIENT_OCCLUSION)
    if hollow is None:
        hollow, hollow_out = _ex(m, unreal.MaterialExpressionConstant, x + 450, 3000, r=1.0), ""
    film = "0.110" if "Car" in src.get_name() else "0.025"                      # smooth paint has no ledges, but it holds a thin even film all over
    cover = COVER_HLSL
    if "Car" in src.get_name() or "Bin240" in src.get_name():                   # no drifts on smooth lacquer, a film that is thicker here and thinner there
        cover = cover.replace("smoothstep(0.88, 1.30, m", "smoothstep(0.62, 1.60, m").replace("clamp(film, 0.22, 0.76), 0.92", "clamp(film, 0.58, 0.80), 0.90")
    lay = _ex(m, unreal.MaterialExpressionCustom, x + 800, 1500, code=cover.replace("FILM: ", "").replace("FILM", film),
              output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="TD dust cover")
    ins = []
    for n in ("Up", "Nz", "Ao", "Pic", "Far", "Broad", "Runs", "Base", "Col"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    lay.set_editor_property("inputs", ins)
    co = unreal.CustomOutput()
    co.set_editor_property("output_name", "OutCover")
    co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    lay.set_editor_property("additional_outputs", [co])
    tint = _ex(m, unreal.MaterialExpressionConstant3Vector, x + 450, 1000, constant=unreal.LinearColor(*DUST["col"], 1.0))
    for pin, node, o in (("Up", upz, ""), ("Nz", rz, ""), ("Ao", hollow, hollow_out), ("Pic", pics["Pic"], "RGB"), ("Far", pics["Far"], "RGB"), ("Broad", pics["Broad"], "RGB"),
                         ("Runs", pics["Runs"], "RGB"), ("Base", base, base_out), ("Col", tint, "")):
        if not mel.connect_material_expressions(node, o, lay, pin):
            unreal.log_warning("%s %s: the dust's %s is not wired" % (TAG, name, pin))
    cov = _ex(m, unreal.MaterialExpressionMultiply, x + 1050, 1650, const_b=1.0)        # the cover as a node of its own, so that _lerp can use it
    mel.connect_material_expressions(lay, "OutCover", cov, "A")
    col = _ex(m, unreal.MaterialExpressionMultiply, x + 1050, 1500, const_b=1.0)
    if not mel.connect_material_expressions(lay, "return", col, "A"):
        mel.connect_material_expressions(lay, "", col, "A")
    dusty_base = _lerp(m, base, base_out, col, cov, x + 1250, 900)
    rough, rough_out = pins.get(MP.MP_ROUGHNESS)
    if rough is None:
        rough, rough_out = _ex(m, unreal.MaterialExpressionConstant, x + 450, 1100, r=0.5), ""
    dr = _ex(m, unreal.MaterialExpressionConstant, x + 450, 1200, r=DUST["rough"])
    dusty_rough = _lerp(m, rough, rough_out, dr, cov, x + 800, 1100)
    # wet where it stands at the edge of the hollow's water (td_ue_l2_shore.py; dry with no water level set)
    (b2, b2o), (r2, r2o) = tshore.wet_line(m, dusty_base, "", dusty_rough, "", x, 2300)
    pins.put(b2, b2o, MP.MP_BASE_COLOR)
    pins.put(r2, r2o, MP.MP_ROUGHNESS)
    metal, metal_out = pins.get(MP.MP_METALLIC)
    if metal is not None:
        zero = _ex(m, unreal.MaterialExpressionConstant, x + 450, 1300, r=0.0)
        pins.put(_lerp(m, metal, metal_out, zero, cov, x + 800, 1300), "", MP.MP_METALLIC)
    if pins.att is not None:                               # no lacquer shows through the dust
        coat, coat_out = pins.pin("ClearCoat")
        if coat is not None:
            none = _ex(m, unreal.MaterialExpressionConstant, x + 450, 1350, r=0.0)
            mel.connect_material_expressions(_lerp(m, coat, coat_out, none, cov, x + 800, 1350), "", pins.att, "ClearCoat")
    # the grit's relief, laid on the surface's own normal in world space, then into the space this material speaks
    # (gentler with the distance: a lamp that looks along the ground turned every far slope of it black)
    rel = _node(m, "return normalize(Nw + float3(N.xy * lerp(0.75, 0.22, saturate((Dist - 200.0) / 800.0)), 0.0) * saturate(Nw.z * 1.4 - 0.2));", ("Nw", "N", "Dist"), 3,
                x + 1050, 1900, "TD grit relief")
    mel.connect_material_expressions(vn, "", rel, "Nw")
    mel.connect_material_expressions(pics["N"], "RGB", rel, "N")
    mel.connect_material_expressions(_ex(m, unreal.MaterialExpressionPixelDepth, x + 850, 1980), "", rel, "Dist")
    if own:
        t = _ex(m, unreal.MaterialExpressionTransform, x + 1250, 1900, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
        mel.connect_material_expressions(rel, "", t, "")
        rel = t
    if nrm is None:
        nrm, nrm_out = (_ex(m, unreal.MaterialExpressionConstant3Vector, x + 1050, 2050, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0)), "") if own else (vn, "")
    pins.put(_lerp(m, nrm, nrm_out, rel, cov, x + 1450, 1900), "", MP.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def dusty_instance(mi, made):
    """A copy of a material instance (the cars') on the dusty copy of its parent material, or None."""
    parent = mi.get_editor_property("parent")
    if not isinstance(parent, unreal.Material):   # an instance of an instance: left clean
        return None
    key = parent.get_path_name()
    if key not in made:
        made[key] = dusty(parent)
    if made[key] is None:
        return None
    path = DUST_DIR + "/" + mi.get_name() + "_Dust"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    d = eal.duplicate_asset(mi.get_path_name().split(".")[0], path)
    mel.set_material_instance_parent(d, made[key])
    if "CarColour" in [str(n) for n in mel.get_scalar_parameter_names(made[key])]:
        mel.set_material_instance_scalar_parameter_value(d, "CarColour", CAR_COLOURS[sum(1 for k in made if "/MI_" in k) % len(CAR_COLOURS)])
        mel.update_material_instance(d)
    eal.save_loaded_asset(d)
    return d


def _plate(dust, n):
    """The number plates' dusty material with the n-th of the 18 registrations that td_ue_city.py's mat_car_plate can show. Up on the surface a car's
    number among the instances picks one; down here every car would carry the first."""
    path = "%s/%s_%02d" % (DUST_DIR, dust.get_name(), n % 18 + 1)
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        path.rsplit("/", 1)[1], DUST_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, dust)
    mel.set_material_instance_scalar_parameter_value(mi, "CarColour", (n % 18 + 0.5) / (18.0 * 97.31))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return mi


def _city(mat):
    return mat.get_path_name().startswith(STREET_ROOTS)


def dust_level(actors):
    """Lay the dust on everything in Layer 2 made of the city's materials: the block (FOLDER) and the street's own
    pieces (the paving, the walls). The baked props keep their own dust. Returns (meshes, materials, skipped)."""
    made, n, skipped, plates = {}, 0, set(), 0
    for a in actors:
        in_block = str(a.get_folder_path()) == FOLDER
        hit = False
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            sm = c.get_editor_property("static_mesh")
            if sm is None:
                continue
            for i in range(c.get_num_materials()):
                src = sm.get_material(i)   # the mesh's own slot, so a second run copies the city's material afresh
                if in_block and (src is None or src.get_name() == "WorldGridMaterial"):
                    unreal.log_warning("%s no material in slot %d of %s (%s)" % (TAG, i, sm.get_name(), a.get_actor_label()))
                    continue
                if src is None or not (in_block or _city(src)):
                    continue
                key = src.get_path_name()
                if key not in made:
                    if isinstance(src, unreal.Material):
                        made[key] = dusty(src)
                    elif isinstance(src, unreal.MaterialInstanceConstant):
                        made[key] = dusty_instance(src, made)
                    else:
                        made[key] = None
                if made[key] is None:
                    skipped.add(src.get_name())
                    continue
                if src.get_name() == "M_City_CarPlate":
                    c.set_material(i, _plate(made[key], 5 + 7 * plates))
                    plates += 1
                else:
                    c.set_material(i, made[key])
                hit = True
        n += 1 if hit else 0
    return n, sum(1 for v in made.values() if v is not None), sorted(skipped)


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    every = acts.get_all_level_actors()
    wade = next((a for a in every if isinstance(a, unreal.TDWadeZone)), None)
    tshore.WATER_Z = float(wade.get_editor_property("surface_z")) if wade is not None else None
    n, k, skipped = dust_level(every)
    ok = les.save_current_level()
    unreal.log("%s %d actor(s) on %d dusty material(s)%s; saved %s" % (
        TAG, n, k, (" (instances left clean: %s)" % ", ".join(skipped)) if skipped else "", ok))


if not os.environ.get("TD_UE_L2_DUST_NO_RUN"):   # set when td_ue_dalton.py imports it
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
