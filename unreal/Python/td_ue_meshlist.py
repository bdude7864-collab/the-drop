"""THE DROP - every static mesh of the game with its size, for whoever dresses a level: review/q/meshlist.json ({path: [x, y, z in cm, triangles, Nanite, lowest z]})."""
import json
import os

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
reg = unreal.AssetRegistryHelpers.get_asset_registry()
out = {}
for d in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh"), True):
	p = str(d.package_name)
	if not p.startswith("/Game/TheDrop/") or "/MetaHumans/" in p:
		continue
	m = d.get_asset()
	if m is None:
		continue
	b = m.get_bounding_box()
	s = b.max - b.min
	out[p[len("/Game/TheDrop/"):]] = [round(s.x), round(s.y), round(s.z), m.get_num_triangles(0), str(d.get_tag_value("NaniteEnabled")), round(b.min.z)]
json.dump(out, open(os.path.join(ROOT, "review", "q", "meshlist.json"), "w"))
unreal.log("[TD list] %d meshes" % len(out))
