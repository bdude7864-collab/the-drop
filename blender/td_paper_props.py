"""THE DROP - props for the papers and scavenging systems, exported for Unreal.

SM_TD_Paper    an A4 sheet (21 x 29.7 cm) that has been folded and has dried with a gentle curl: lying on a floor it
               touches at a few points, not everywhere. UVs cover the whole page image; the game scales the sheet's
               width to each page's proportions.
SM_TD_AmmoCan  a steel ammunition can of the kind cavers use for dry caches (30.5 x 15.5 x 19 cm): bevelled body,
               lid seam, pressed ribs, folded handle and the cam latch. Pivot at the bottom centre.

    python blender/td_paper_props.py -- --out export/props
"""
import math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(os.path.dirname(__file__), "..", "export", "props")
os.makedirs(OUT, exist_ok=True)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for me in list(bpy.data.meshes):
    bpy.data.meshes.remove(me)


def export(ob, name):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.abspath(os.path.join(OUT, name + ".fbx"))
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_tspace=False, bake_anim=False)
    print("wrote", path, len(ob.data.polygons), "faces", tuple(round(d, 3) for d in ob.dimensions))


def paper():
    W, H, NX, NY = 0.21, 0.297, 16, 22
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    verts = []
    for j in range(NY + 1):
        row = []
        for i in range(NX + 1):
            u, v = i / NX, j / NY
            x, y = (u - 0.5) * W, (v - 0.5) * H
            # dried curl across the width, the two old fold lines lifting, one corner dog-eared up
            z = 0.006 * ((u - 0.5) * 2) ** 2 + 0.0025 * math.exp(-((v - 0.333) / 0.03) ** 2) \
                + 0.002 * math.exp(-((v - 0.666) / 0.03) ** 2) + 0.012 * max(0.0, (u + v - 1.7) / 0.3) ** 2
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for j in range(NY):
        for i in range(NX):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uv].uv = (a / NX, b / NY)
    me = bpy.data.meshes.new("SM_TD_Paper")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(bpy.data.materials.new("M_TD_Paper"))
    ob = bpy.data.objects.new("SM_TD_Paper", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(bm, c, s, bevel=0.0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector((c[0] + v.co.x * s[0], c[1] + v.co.y * s[1], c[2] + v.co.z * s[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v in r["verts"] for v in e.verts)], offset=bevel,
                        segments=2, profile=0.5, affect='EDGES')
    return r


def ammo_can():
    L, Wd, H = 0.305, 0.155, 0.19
    bm = bmesh.new()
    box(bm, (0, 0, H * 0.43), (L, Wd, H * 0.86), bevel=0.006)                    # body
    box(bm, (0, 0, H * 0.93), (L + 0.006, Wd + 0.006, H * 0.14), bevel=0.004)    # lid, overlapping the body a little
    for z in (0.05, 0.11):                                                       # pressed ribs on the long sides
        box(bm, (0, 0, z), (L * 0.86, Wd + 0.004, 0.012), bevel=0.003)
    box(bm, (0, 0, H + 0.006), (0.12, 0.016, 0.008), bevel=0.003)                 # handle folded flat
    for x in (-0.07, 0.07):
        box(bm, (x, 0, H + 0.002), (0.014, 0.02, 0.008), bevel=0.002)             # handle brackets
    box(bm, (L / 2 + 0.008, 0, H * 0.8), (0.016, 0.06, 0.07), bevel=0.003)        # cam latch on the end
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_TD_AmmoCan")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("M_TD_AmmoCan"))
    ob = bpy.data.objects.new("SM_TD_AmmoCan", me)
    bpy.context.scene.collection.objects.link(ob)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    # UVs from a cube projection so a grime texture has somewhere to go
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for loop in f.loops:
            co = loop.vert.co
            a, b = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            loop[uv].uv = (a * 3 + 0.5, b * 3 + 0.5)
    bm.to_mesh(me); bm.free()
    return ob


export(paper(), "SM_TD_Paper")
# the tin is made by td_prop_ammocan.py now; ammo_can() above was its first, plain form and is no longer exported
