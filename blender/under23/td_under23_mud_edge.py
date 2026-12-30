"""THE DROP - 2.3: the edge of the dried mud on the beam. Writes into the exported mesh, as vertex colour, how far each point is from the edge of the skin.

The skin is modelled with a thin edge, but one even brown up to the last millimetre looks like a sheet of paper cut out with scissors. With this the material
(M_Under23_Mud, unreal/Python/td_ue_under23_hole.py) lets it break up into flakes and dust and shows the timber between them.
Red: 0 at the edge, 1 from REACH on inwards. Runs with Blender alone (numpy, no scipy), after td_under23_hole.py has written the mesh:

    blender -b --factory-startup -P blender/under23/td_under23_mud_edge.py
"""
import os

import bpy
import numpy as np

SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "under23", "SM_Under23_BeamMud.fbx"))
REACH = 0.055                                                        # metres

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=SRC)
ob = next(o for o in bpy.data.objects if o.type == "MESH")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
P = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", P)
P = P.reshape(-1, 3)
vi = np.empty(len(me.loops), int)
me.loops.foreach_get("vertex_index", vi)
# every triangle has corners of its own: weld them by their place to find the edges that only one triangle has
_, weld = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True)
weld = weld.ravel()
T = weld[vi].reshape(-1, 3)
E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
E = E[E[:, 0] != E[:, 1]]
u, n = np.unique(E, axis=0, return_counts=True)
rim = u[n == 1]
at = np.zeros((weld.max() + 1, 3))
at[weld] = P
a, b = at[rim[:, 0]], at[rim[:, 1]]
R = np.concatenate([a, b, (a + b) / 2])
d = np.full(len(at), 1e9)
for i in range(0, len(at), 512):
    d[i:i + 512] = np.sqrt(((at[i:i + 512, None] - R[None]) ** 2).sum(-1)).min(1)
share = np.clip(d / REACH, 0, 1)[weld][vi]
for c in list(me.color_attributes):
    me.color_attributes.remove(c)
c = me.color_attributes.new("Edge", "BYTE_COLOR", "CORNER")
# written as sRGB bytes and read as such by the engine without a conversion: so store what the byte shall be
rgba = np.stack([share, share, share, np.ones_like(share)], 1).astype(np.float32)
c.data.foreach_set("color_srgb", rgba.ravel())
bpy.ops.export_scene.fbx(filepath=SRC, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP", colors_type="SRGB")
print("mud: %d triangles, %d pieces of rim, box %s to %s m, %.0f %% of it within the edge" % (len(T), len(rim), P.min(0).round(3), P.max(0).round(3), 100 * (share < 1).mean()))
