# ==========================================================================
#  THE DROP  -  first-person suit sleeves and gloves (Blender 5.3)
#  Built over the template arms (export/Gear/SKM_Arms_Source.fbx, exported from
#  UE by unreal/Python/td_ue_export_arms.py) so they share the UE skeleton and
#  skin weights: the caving-suit sleeve (thick fabric with folds that bunch at
#  the elbow) and a rubber glove with a gauntlet cuff over the sleeve end.
#
#  Run headless:
#    blender -b --factory-startup --python blender/td_suit_arms.py
#  Writes export/Gear/SKM_SuitArms.fbx and blender/TD_SuitArms_v001.blend.
# ==========================================================================
import math
import os

import bmesh
import bpy
from mathutils import Vector, interpolate, noise
from mathutils.bvhtree import BVHTree

BASE = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
SRC = os.path.join(BASE, "export", "Gear", "SKM_Arms_Source.fbx")
OUT = os.path.join(BASE, "export", "Gear", "SKM_SuitArms.fbx")
BLEND = os.path.join(BASE, "blender", "TD_SuitArms_v001.blend")

HAND_KEYS = ("hand_", "thumb_", "index_", "middle_", "ring_", "pinky_")
ARM_KEYS = ("lowerarm", "upperarm", "elbow", "wrist")
SLEEVE_OFFSET = 0.011      # m: suit fabric stands off the arm
GLOVE_OFFSET = 0.0028      # m: rubber over the hand
CUFF_LEN = 0.07            # m: gauntlet cuff from the wrist back up the forearm, over the sleeve end
CUFF_EXTRA = 0.0135         # m: the cuff stands proud of the sleeve and its folds
FOLD_PITCH = 0.042         # m between fold rings
FOLD_DEPTH = 0.0032        # m
SLEEVE_VOXEL = 0.005       # m: remesh size fusing the sleeve into one skin
GLOVE_VOXEL = 0.002        # m: finer for the fingers (they stay apart in the template's rest pose)
SLEEVE_KEEP = 0.3          # share of the remeshed faces kept
GLOVE_KEEP = 0.18

MATERIALS = {
    "M_Suit_Sleeve": ((0.30, 0.11, 0.05), 0.0, 0.86),   # mud-stained orange-red Cordura
    "M_Suit_Glove": ((0.06, 0.065, 0.06), 0.0, 0.55),   # dark nitrile/PVC, a little sheen
}


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    col, metal, rough = MATERIALS[name]
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return m


def dominant_groups(ob):
    names = [g.name for g in ob.vertex_groups]
    best = []
    for v in ob.data.vertices:
        top, w = None, 0.0
        for g in v.groups:
            if g.weight > w:
                top, w = names[g.group], g.weight
        best.append(top or "")
    return best


def region_copy(src, keep, name):
    """A copy of src (same skin weights and armature) keeping only faces whose vertices are all in keep."""
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = ob.data.name = name
    src.users_collection[0].objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(keep[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.clear()
    return ob


def bone_frames(arm):
    """World-space head and unit axis of every bone, by name."""
    mw = arm.matrix_world
    out = {}
    for b in arm.data.bones:
        h = mw @ b.head_local
        # Unreal bones point along X, which the importer doesn't map to the tail: aim each bone at its children
        # (the average of them, for a hand: the knuckles), skipping twist and corrective helpers
        kids = [c for c in b.children if "twist" not in c.name and "corrective" not in c.name]
        if kids:
            t = sum((mw @ c.head_local for c in kids), Vector((0.0, 0.0, 0.0))) / len(kids)
        else:
            t = mw @ b.tail_local
        out[b.name] = (h, (t - h).normalized(), (t - h).length)
    return out

def side_chain(group):
    """Each arm fuses on its own (one sleeve, one glove per side): fusing per finger left ridges at the knuckles."""
    return group[-2:]


def fuse_shell(ob, voxel, keep, chain_of):
    """Rebuild a region as closed skins. The template arm is plates over inner joint pieces, and offset copies of them
    left gaps that the inner pieces showed through once posed. Each chain (here: each side) is cut out, capped,
    voxel-remeshed into one surface and thinned out; its skin weights come from the nearest point of the original
    surface of the same chain (up to 4 bones)."""
    scale = ob.matrix_world.to_scale().x or 1.0
    names = [g.name for g in ob.vertex_groups]
    src = ob.data
    dom = []
    for v in src.vertices:
        top, w = "", 0.0
        for g in v.groups:
            if g.weight > w:
                top, w = names[g.group], g.weight
        dom.append(chain_of(top) if top else "")
    verts, faces, weights = [], [], []
    for chain in sorted(set(dom) - {""}):
        piece = src.copy()
        bm = bmesh.new()
        bm.from_mesh(piece)
        drop = [f for f in bm.faces if not any(dom[v.index] == chain for v in f.verts)]
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        wbm = bm.copy()                                   # the chain's own original surface, for its weights
        bmesh.ops.triangulate(wbm, faces=wbm.faces[:])
        wbm.faces.ensure_lookup_table()
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.to_mesh(piece)
        bm.free()
        tmp = bpy.data.objects.new("fuse_tmp", piece)
        bpy.context.scene.collection.objects.link(tmp)
        rem = tmp.modifiers.new("Fuse", "REMESH")
        rem.mode = "VOXEL"
        rem.voxel_size = voxel / scale
        rem.adaptivity = 0.0
        tmp.modifiers.new("Thin", "DECIMATE").ratio = keep
        fused = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(piece)
        # the remesh leaves a few crumbs of voxels where pieces nearly touched: keep only real surfaces
        fbm = bmesh.new()
        fbm.from_mesh(fused)
        seen, crumbs = set(), []
        for v in fbm.verts:
            if v in seen:
                continue
            island, stack = [], [v]
            seen.add(v)
            while stack:
                x = stack.pop()
                island.append(x)
                for e in x.link_edges:
                    o = e.other_vert(x)
                    if o not in seen:
                        seen.add(o)
                        stack.append(o)
            if len(island) < 64:
                crumbs += island
        bmesh.ops.delete(fbm, geom=crumbs, context="VERTS")
        deform = wbm.verts.layers.deform.active
        tree = BVHTree.FromBMesh(wbm)
        fbm.verts.index_update()
        base = len(verts)
        for v in fbm.verts:
            loc, _, idx, _ = tree.find_nearest(v.co)
            tri = wbm.faces[idx].verts
            acc = {}
            for vert, bw in zip(tri, interpolate.poly_3d_calc([x.co for x in tri], loc)):
                for g, gw in vert[deform].items():
                    acc[g] = acc.get(g, 0.0) + bw * gw
            top = sorted(((g, w) for g, w in acc.items() if w > 1e-4), key=lambda gw: -gw[1])[:4]
            total = sum(w for _, w in top) or 1.0
            verts.append(v.co.copy())
            weights.append([(g, w / total) for g, w in top])
        faces += [[base + v.index for v in f.verts] for f in fbm.faces]
        fbm.free()
        wbm.free()
        bpy.data.meshes.remove(fused)
    me = bpy.data.meshes.new(ob.name)
    me.from_pydata(verts, [], faces)
    me.validate()
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    for n in names:   # group names live on the mesh: same names, same order, on the new one
        ob.vertex_groups.new(name=n)
    for i, vw in enumerate(weights):
        for g, w in vw:
            ob.vertex_groups[g].add([i], w, "REPLACE")
    # box-projected UVs (the suit shaders are procedural; this keeps a valid channel for later texture work)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        ax = max(range(3), key=lambda k: abs(poly.normal[k]))
        a, b = [k for k in range(3) if k != ax]
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co * scale
            uv.data[li].uv = (co[a] * 4.0, co[b] * 4.0)


def offset_surface(ob, frames, base, folds, wrist_cuff):
    """Push every vertex out along its normal (world metres), with fold rings along its bone and a cuff at the wrist."""
    me = ob.data
    names = [g.name for g in ob.vertex_groups]
    mw = ob.matrix_world
    scale = mw.to_scale().x or 1.0
    me.update()
    hands = {k: v for k, v in frames.items() if k.startswith("hand_")}
    custom = me.attributes.get("custom_normal")   # imported split normals would not follow the new surface
    if custom is not None:
        me.attributes.remove(custom)
    # Offsets are worked out per position, not per vertex: the mesh splits vertices along UV seams and hard edges,
    # and pushing each copy along its own normal tore the surface into spikes.
    acc = {}
    per_vertex = []
    for v in me.vertices:
        top, w = "", 0.0
        for g in v.groups:
            if g.weight > w:
                top, w = names[g.group], g.weight
        p = mw @ v.co
        d = base
        if folds and top in frames:
            h, axis, length = frames[top]
            t = (p - h).dot(axis)
            elbow = 1.0 + 1.2 * math.exp(-((t - 0.0) / 0.06) ** 2) if top.startswith("lowerarm") else 1.0
            n = noise.noise(p * 30.0)
            fade = 1.0
            side = "hand_l" if top.endswith("_l") else "hand_r"
            if top.startswith("lowerarm") and side in hands:
                hh, haxis, _ = hands[side]
                fade = min(1.0, max(0.0, (-(p - hh).dot(haxis) - CUFF_LEN) / 0.03))   # flat under the glove cuff
            d += fade * FOLD_DEPTH * elbow * (0.6 + 0.4 * n) * math.sin(2 * math.pi * t / FOLD_PITCH + 3.0 * noise.noise(p * 8.0))
            d += fade * 0.0008 * noise.noise(p * 40.0)   # fabric lumps
        if wrist_cuff:
            side = "hand_l" if top.endswith("_l") else "hand_r"
            if side in hands:
                h, axis, _ = hands[side]
                back = -(p - h).dot(axis)     # how far up the forearm from the wrist joint
                if -0.01 < back < CUFF_LEN:
                    d += CUFF_EXTRA * min(1.0, (CUFF_LEN - back) / 0.01)
        key = (round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3))
        sn, sd, c = acc.get(key, (Vector((0.0, 0.0, 0.0)), 0.0, 0))
        acc[key] = (sn + v.normal, sd + d, c + 1)
        per_vertex.append(key)
    for v, key in zip(me.vertices, per_vertex):
        sn, sd, c = acc[key]
        v.co = v.co + sn.normalized() * (sd / c / scale)
    for poly in me.polygons:
        poly.use_smooth = True
    me.update()


def main():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    bpy.ops.import_scene.fbx(filepath=SRC, automatic_bone_orientation=False, ignore_leaf_bones=False,
                             primary_bone_axis="Y", secondary_bone_axis="X")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    # Blender's importer turned the root bone into the armature object: name it root so Unreal reads it back as the
    # single root bone (named Armature it is skipped, leaving pelvis, ik_*_root, interaction... as five roots)
    arm.name = "root"
    groups = dominant_groups(body)
    is_hand = [any(g.startswith(k) for k in HAND_KEYS) for g in groups]
    # arm: any arm, elbow or wrist bone, correctives included (startswith left holes where a corrective led)
    is_arm = [(not h) and any(k in g for k in ARM_KEYS) for g, h in zip(groups, is_hand)]
    frames = bone_frames(arm)

    sleeve = region_copy(body, is_arm, "SuitSleeve")
    fuse_shell(sleeve, SLEEVE_VOXEL, SLEEVE_KEEP, side_chain)
    sleeve.data.materials.append(material("M_Suit_Sleeve"))
    offset_surface(sleeve, frames, SLEEVE_OFFSET, folds=True, wrist_cuff=False)

    glove_keep = [h or (a and g.startswith("lowerarm")) for h, a, g in zip(is_hand, is_arm, groups)]
    glove = region_copy(body, glove_keep, "SuitGlove")
    # the glove's forearm part is only the cuff: drop forearm faces further than the cuff from the wrist
    bm = bmesh.new()
    bm.from_mesh(glove.data)
    names = [g.name for g in glove.vertex_groups]
    deform = bm.verts.layers.deform.active
    mw = glove.matrix_world
    far = []
    for f in bm.faces:
        for vtx in f.verts:
            dv = vtx[deform]
            top = names[max(dv.items(), key=lambda kv: kv[1])[0]] if dv else ""
            if top.startswith("lowerarm"):
                side = "hand_l" if top.endswith("_l") else "hand_r"
                h, axis, _ = frames[side]
                if -((mw @ vtx.co) - h).dot(axis) > CUFF_LEN:
                    far.append(f)
                    break
    bmesh.ops.delete(bm, geom=far, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(glove.data)
    bm.free()
    fuse_shell(glove, GLOVE_VOXEL, GLOVE_KEEP, side_chain)
    glove.data.materials.append(material("M_Suit_Glove"))
    offset_surface(glove, frames, GLOVE_OFFSET, folds=False, wrist_cuff=True)

    body.hide_set(True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, sleeve, glove):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    res = bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                                   primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="NULL", bake_anim=False,
                                   use_armature_deform_only=False, mesh_smooth_type="FACE", apply_unit_scale=True)
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (sleeve, glove)}
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[suit]", {"fbx": list(res), "tris": tris, "bones": len(arm.data.bones), "hand_len_m": round(arm.data.bones["hand_l"].length * arm.matrix_world.to_scale().x, 3), "arm_scale": tuple(round(s, 3) for s in arm.matrix_world.to_scale()),
                     "dims_m": tuple(round(d, 3) for d in glove.dimensions)})


main()
