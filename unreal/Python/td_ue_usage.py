"""THE DROP - usage flags of the materials.

A material that is drawn on a Nanite mesh, a skeletal mesh or one with morph targets needs the matching "used with" flag. In the editor
Unreal sets a missing flag by itself and says so in the log; in the packaged game the grey default material is drawn instead.
This looks through all meshes and levels of the game and, with TD_FIX=1, sets and saves the flags that are missing.

    TD_FIX=1        set and save (without it only the list)
    TD_LEVELS=0     do not open the levels (they take about four minutes)
    TD_ALL=1        every opaque or masked surface material gets the Nanite flag, whoever uses it: the C++ classes put materials
                    on meshes that no list in the content shows
    TD_COMPILE=a,b  also compile these materials again and print their numbers (0 instructions: it does not compile)
"""
import os

import unreal

ROOT = "/Game/TheDrop"
FIX = os.environ.get("TD_FIX") == "1"
MEL = unreal.MaterialEditingLibrary
USE = unreal.MaterialUsage
Registry = unreal.AssetRegistryHelpers.get_asset_registry()


def say(text):
	unreal.log("[TD usage] " + text)


def of_class(name, package="/Script/Engine"):
	path = unreal.TopLevelAssetPath(package, name)
	return [a for a in Registry.get_assets_by_class(path, True) if str(a.package_path).startswith(ROOT)]


def base(material):
	return material.get_base_material() if material else None


need = {}  # base material -> {usage: who asks for it}


def ask(material, usage, who):
	mat = base(material)
	if mat and str(mat.get_path_name()).startswith("/Game/"):
		need.setdefault(mat, {}).setdefault(usage, who)


nanite = set()
for data in of_class("StaticMesh"):
	if str(data.get_tag_value("NaniteEnabled") or "").lower() != "true":
		continue
	mesh = data.get_asset()
	if not mesh:
		continue
	nanite.add(mesh.get_path_name())
	for slot in mesh.get_editor_property("static_materials"):
		ask(slot.get_editor_property("material_interface"), USE.MATUSAGE_NANITE, mesh.get_name())

for data in of_class("SkeletalMesh"):
	mesh = data.get_asset()
	if not mesh:
		continue
	morphs = len(mesh.get_editor_property("morph_targets") or []) > 0
	for slot in mesh.get_editor_property("materials"):
		mat = slot.get_editor_property("material_interface")
		ask(mat, USE.MATUSAGE_SKELETAL_MESH, mesh.get_name())
		if morphs:
			ask(mat, USE.MATUSAGE_MORPH_TARGETS, mesh.get_name())

# Materials that a level puts on its Nanite meshes in place of the mesh's own.
levels = [str(d.package_name) for d in of_class("World") if "/Lab/" not in str(d.package_name) and "/Dev/" not in str(d.package_name)]
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
for path in levels if os.environ.get("TD_LEVELS", "1") == "1" else []:
	if not les.load_level(path):
		say("could not open " + path)
		continue
	count = 0
	for actor in sub.get_all_level_actors():
		for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
			mesh = comp.get_editor_property("static_mesh")
			if not mesh:
				continue
			kinds = []
			if mesh.get_path_name() in nanite:
				kinds.append(USE.MATUSAGE_NANITE)
			if isinstance(comp, unreal.InstancedStaticMeshComponent):
				kinds.append(USE.MATUSAGE_INSTANCED_STATIC_MESHES)
			if isinstance(comp, unreal.SplineMeshComponent):
				kinds.append(USE.MATUSAGE_SPLINE_MESH)
			for mat in comp.get_materials() if kinds else []:
				for kind in kinds:
					ask(mat, kind, path.split("/")[-1] + "/" + actor.get_actor_label())
			count += 1
	say("%s: %d mesh components" % (path, count))

if os.environ.get("TD_ALL") == "1":
	for data in of_class("Material"):
		mat = data.get_asset()
		if mat and mat.get_editor_property("material_domain") == unreal.MaterialDomain.MD_SURFACE and mat.get_editor_property("blend_mode") in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
			ask(mat, USE.MATUSAGE_NANITE, "all")

missing, see_through = [], []
for mat, uses in need.items():
	lack = [u for u in uses if not MEL.has_material_usage(mat, u)]
	if USE.MATUSAGE_NANITE in uses and mat.get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
		see_through.append((mat.get_path_name(), uses[USE.MATUSAGE_NANITE]))
		lack = [u for u in lack if u != USE.MATUSAGE_NANITE]
	if lack:
		missing.append((mat, lack, uses))

say("%d Nanite meshes, %d materials looked at, %d lack a flag, %d see-through ones on Nanite meshes" % (len(nanite), len(need), len(missing), len(see_through)))
for path, who in see_through:
	say("SEE-THROUGH on Nanite: %s (%s)" % (path, who))
for mat, lack, uses in missing:
	say("LACKS %s: %s (%s)" % (", ".join(str(u).split(".")[-1].split(":")[0].replace("MATUSAGE_", "") for u in lack), mat.get_path_name(), uses[lack[0]]))
	if FIX:
		for usage in lack:
			MEL.set_material_usage(mat, usage)
		MEL.recompile_material(mat)
		say("  saved: %s" % unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False))

for name in [n for n in os.environ.get("TD_COMPILE", "").split(",") if n]:
	mat = unreal.load_asset(name)
	if not mat:
		say("not found: " + name)
		continue
	MEL.recompile_material(mat)
	s = MEL.get_statistics(mat)
	say("COMPILE %s: pixel %d, vertex %d, samplers %d" % (name, s.num_pixel_shader_instructions, s.num_vertex_shader_instructions, s.num_samplers))
say("done")
