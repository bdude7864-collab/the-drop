"""THE DROP - the splint of mission 1.6: two battens at a shin, held by three turns of duct tape. Origin in the middle of the shin, Z along it, the shin 0.115 m thick.
  python3 td_splint.py <out.fbx>"""
import math, random, sys
import bpy, bmesh
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rng = random.Random(4); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
def quad(vs, mat, uvs):
    f = bm.faces.new(vs); f.material_index = mat; f.smooth = mat == 1
    for l, t in zip(f.loops, uvs): l[uv].uv = t
def batten(x, y, turn, length, up):
    """A roofing batten, 50 x 19 mm, sawn: its edges are not quite straight."""
    n, w, t = 10, 0.050, 0.019; c, s = math.cos(turn), math.sin(turn); rows = []
    for i in range(n + 1):
        z = -length / 2 + length * i / n + up; b = rng.uniform(-0.0008, 0.0008)
        rows.append([bm.verts.new((x + c * (u * w / 2 + b) - s * v * t / 2, y + s * (u * w / 2 + b) + c * v * t / 2, z + (rng.uniform(-0.002, 0.002) if i in (0, n) else 0))) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    d = (0, w, w + t, 2 * w + t, 2 * w + 2 * t)
    for i in range(n):
        for k in range(4): quad((rows[i][k], rows[i][(k + 1) % 4], rows[i + 1][(k + 1) % 4], rows[i + 1][k]), 0, ((d[k] * 2, i / n * length * 2), (d[k + 1] * 2, i / n * length * 2), (d[k + 1] * 2, (i + 1) / n * length * 2), (d[k] * 2, (i + 1) / n * length * 2)))
    quad(rows[0][::-1], 0, ((0, 0), (w, 0), (w, t), (0, t))); quad(rows[-1], 0, ((0, 0), (w, 0), (w, t), (0, t)))
batten(0.078, 0.004, math.pi / 2 + 0.10, 0.46, 0.01); batten(-0.077, -0.006, math.pi / 2 - 0.07, 0.43, -0.02)
def wrap(z, tilt, wide):
    """A turn and a half of tape round leg and battens: flat where it spans, tight at the battens' edges."""
    n = 44; rows = []
    for j, zz in enumerate((-wide / 2, -wide / 6, wide / 6, wide / 2)):
        r = []
        for i in range(n):
            a = 2 * math.pi * i / n; rx, ry = 0.0905, 0.066; k = 1 / ((abs(math.cos(a)) / rx) ** 3.0 + (abs(math.sin(a)) / ry) ** 3.0) ** (1 / 3.0); k += rng.uniform(-0.0007, 0.0007) + (0.0008 if j in (0, 3) else 0)
            r.append(bm.verts.new((k * math.cos(a), k * math.sin(a), z + zz + tilt * math.cos(a) + rng.uniform(-0.0006, 0.0006))))
        rows.append(r)
    for j in range(3):
        for i in range(n): i2 = (i + 1) % n; quad((rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i]), 1, ((i * 0.02, j / 3 * 0.1), ((i + 1) * 0.02, j / 3 * 0.1), ((i + 1) * 0.02, (j + 1) / 3 * 0.1), (i * 0.02, (j + 1) / 3 * 0.1)))
    for j, up in ((0, -1), (3, 1)):      # its edge has a thickness: one sees it from the side
        inner = [bm.verts.new((v.co.x * 0.982, v.co.y * 0.978, v.co.z)) for v in rows[j]]
        for i in range(n):
            i2 = (i + 1) % n; q = (rows[j][i], inner[i], inner[i2], rows[j][i2]); quad(q if up < 0 else q[::-1], 1, ((0, 0), (0, 0.01), (0.02, 0.01), (0.02, 0)))
wrap(0.155, 0.006, 0.048); wrap(0.118, -0.004, 0.048); wrap(-0.135, 0.005, 0.050)
me = bpy.data.meshes.new("SM_After_Splint"); bm.to_mesh(me); o = bpy.data.objects.new("SM_After_Splint", me); bpy.context.scene.collection.objects.link(o)
for m in ("M_After_Wood", "M_After_Tape"): me.materials.append(bpy.data.materials.new(m))
o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.export_scene.fbx(filepath=sys.argv[-1], use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
print("splint", len(me.polygons), "faces", [round(x, 3) for x in o.dimensions])
