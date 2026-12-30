"""THE DROP - M0 import script for Unreal Editor (UE 5.8).

Run in the editor: Tools -> Execute Python Script -> pick this file.
(Needs the "Python Editor Script Plugin"; see Setup/README_M0_Setup.md.)

Imports everything Blender exported under SOURCE_ROOT into /Game/TheDrop:
  HalloranCourt/SM_HC_*.fbx        -> /Game/TheDrop/Environment/HalloranCourt/Meshes   (Nanite, simple collision)
  TD_M0_RopeLab.fbx                -> /Game/TheDrop/Environment/RopeLab                (one mesh, world placement,
                                                                                         complex-as-simple collision)
  Cast/SK_<Name>.fbx               -> /Game/TheDrop/Characters/<Name>/SK_<Name>        (own skeleton each)
  Cast/Anim/A_<Name>_<Clip>.fbx    -> /Game/TheDrop/Characters/<Name>/Anims/           (bound to SK_<Name>'s skeleton)
  TD_M0_RopeLab_anchors.json       -> TargetPoints in /Game/TheDrop/Maps/L_M0_RopeLab  (+ mesh, PlayerStart, sky/sun)
  HC_Building_layout.json +
  HC_Hanging_layout.json           -> StaticMeshActors in /Game/TheDrop/Maps/L_HalloranCourt

Re-runnable: assets are replaced; a file whose size+mtime+SETTINGS_VERSION match the stamp on the asset is skipped
(set FORCE_REIMPORT = True to re-import everything). Actors this script placed carry the tag TD_AutoPlaced and
are deleted and re-placed on every run; anything you add to the levels by hand is left alone.
"""
import json
import math
import os
import re
import time

try:
    import unreal  # only exists inside the editor (the tests inject a mock)
except ImportError:  # pragma: no cover
    unreal = None

# ----------------------------------------------------------------------------- settings
SOURCE_ROOT = r"C:/THE_DROP\export"
GAME_ROOT = "/Game/TheDrop"
FORCE_REIMPORT = False          # True: ignore the size+mtime stamp and re-import every file
SETTINGS_VERSION = 3            # bump when import settings change: every file re-imports once
                                # v2: convert scene units (v1 imported Blender metres as cm, 100x too small)
                                # v3: also push that setting onto the import data stored on existing meshes
DO_IMPORT = True                # False: only rebuild the two levels from the JSON files
DO_LEVELS = True
USE_LEGACY_FBX = True           # try to route scripted FBX import through the legacy importer for this run
ROPELAB_NANITE = False          # rope lab keeps exact complex collision; turn on later if wanted (see README)

CAST = ["Carrick", "Eli", "Lena", "Moss", "Priya", "Ruiz", "Theo"]
CLIPS = ["Idle", "Walk", "Run", "Crouch", "Climb", "Rappel", "Swing", "Ascend", "ClipIn"]
ONE_SHOT_CLIPS = {"ClipIn"}

# Kit pieces with openings: simple (box) collision would block doors/windows, so these use the
# render mesh as collision ("complex as simple"). Everything else gets generated simple collision.
COMPLEX_COLLISION_PIECES = {
    "SM_HC_Wall_Window", "SM_HC_Wall_BalconyDoor", "SM_HC_Wall_Entrance", "SM_HC_Balcony",
    "SM_HC_Floor_Broken_A", "SM_HC_Floor_Broken_B", "SM_HC_Floor_Broken_C",
    "SM_HC_Wall_Solid_Broken_Hi", "SM_HC_Wall_Solid_Broken_Lo",
}

ENV_MESH_DIR = GAME_ROOT + "/Environment/HalloranCourt/Meshes"
ROPELAB_DIR = GAME_ROOT + "/Environment/RopeLab"
CHAR_DIR = GAME_ROOT + "/Characters"
MAPS_DIR = GAME_ROOT + "/Maps"
LEVEL_ROPELAB = MAPS_DIR + "/L_M0_RopeLab"
LEVEL_HC = MAPS_DIR + "/L_HalloranCourt"

AUTO_TAG = "TD_AutoPlaced"
STAMP_TAG = "TD_SourceStamp"
LEGACY_FBX_CVAR = "Interchange.FeatureFlags.Import.FBX"   # 0 = legacy FBX importer, 1 = Interchange

# Rope lab spawn: the green ground pad in td_m0_ropelab.py (x -1..1, y -15..-13, top z 0.04 m),
# facing the tower at the origin. PlayerStart is placed 1 m above the pad (capsule half height ~92 cm).
ROPELAB_SPAWN_BLENDER_M = (0.0, -14.0, 0.04)


def log(*args):
    msg = "[TD import] " + " ".join(str(a) for a in args)
    if unreal is not None:
        unreal.log(msg)
    else:  # pragma: no cover
        print(msg)


def warn(*args):
    msg = "[TD import] WARNING " + " ".join(str(a) for a in args)
    if unreal is not None:
        unreal.log_warning(msg)
    else:  # pragma: no cover
        print(msg)


# ============================================================================= pure logic (tested)
class Job(object):
    """One FBX file to import."""

    def __init__(self, kind, src, dest_dir, name, character=None, clip=None):
        self.kind = kind            # 'static' | 'ropelab' | 'skeletal' | 'anim'
        self.src = src
        self.dest_dir = dest_dir
        self.name = name
        self.character = character
        self.clip = clip

    @property
    def asset_path(self):
        return self.dest_dir + "/" + self.name

    @property
    def expected_class(self):
        return {"static": "StaticMesh", "ropelab": "StaticMesh", "skeletal": "SkeletalMesh",
                "anim": "AnimSequence"}[self.kind]

    @property
    def looping(self):
        return self.clip not in ONE_SHOT_CLIPS

    def __repr__(self):
        return "Job(%s, %s)" % (self.kind, self.asset_path)


ANIM_RE = re.compile(r"^A_([A-Za-z0-9]+)_([A-Za-z0-9]+)\.fbx$", re.I)


def _files(folder, prefix, ext):
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder)
                  if f.lower().endswith(ext) and f.startswith(prefix) and os.path.isfile(os.path.join(folder, f)))


def discover(root):
    """Return (jobs, data_files, problems). Jobs are ordered so skeletons exist before their animations."""
    jobs, problems = [], []
    hc = os.path.join(root, "HalloranCourt")
    for f in _files(hc, "SM_HC_", ".fbx"):
        jobs.append(Job("static", os.path.join(hc, f), ENV_MESH_DIR, f[:-4]))
    rl = os.path.join(root, "TD_M0_RopeLab.fbx")
    if os.path.isfile(rl):
        jobs.append(Job("ropelab", rl, ROPELAB_DIR, "SM_TD_M0_RopeLab"))
    else:
        problems.append("missing TD_M0_RopeLab.fbx")
    cast_dir = os.path.join(root, "Cast")
    found_chars = []
    for f in _files(cast_dir, "SK_", ".fbx"):
        name = f[3:-4]
        if name not in CAST:
            problems.append("unknown character file %s (not in CAST)" % f)
        found_chars.append(name)
        jobs.append(Job("skeletal", os.path.join(cast_dir, f), CHAR_DIR + "/" + name, "SK_" + name, character=name))
    for name in CAST:
        if name not in found_chars:
            problems.append("missing Cast/SK_%s.fbx" % name)
    anim_dir = os.path.join(cast_dir, "Anim")
    seen = set()
    for f in _files(anim_dir, "A_", ".fbx"):
        m = ANIM_RE.match(f)
        if not m:
            problems.append("unrecognised anim file name %s" % f)
            continue
        name, clip = m.group(1), m.group(2)
        if name not in found_chars:
            problems.append("%s: no SK_%s.fbx to bind to" % (f, name))
            continue
        if clip not in CLIPS:
            problems.append("%s: unknown clip %s" % (f, clip))
        seen.add((name, clip))
        jobs.append(Job("anim", os.path.join(anim_dir, f), CHAR_DIR + "/" + name + "/Anims", f[:-4],
                        character=name, clip=clip))
    for name in found_chars:
        for clip in CLIPS:
            if (name, clip) not in seen:
                problems.append("missing Cast/Anim/A_%s_%s.fbx" % (name, clip))
    data = {
        "anchors": os.path.join(root, "TD_M0_RopeLab_anchors.json"),
        "building": os.path.join(hc, "HC_Building_layout.json"),
        "hanging": os.path.join(hc, "HC_Hanging_layout.json"),
    }
    for key, path in data.items():
        if not os.path.isfile(path):
            problems.append("missing %s" % path)
    return jobs, data, problems


def source_stamp(path):
    st = os.stat(path)
    return "%d:%d:v%d" % (st.st_size, int(st.st_mtime), SETTINGS_VERSION)


# ---------------------------------------------------------------- transform math (Blender -> Unreal)
# Blender: right-handed, Z up, metres.  Unreal: left-handed, Z up, centimetres.
# FBX exported -Z forward / Y up + UE "Convert Scene": Blender (x, y, z) m -> UE (100x, -100y, 100z) cm.
# Rotations: R_ue = S R_bl S with S = diag(1, -1, 1). The UE rotator is read from R_ue with FMatrix::Rotator().

def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mat_vec(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[1, 0, 0], [0, c, -s], [0, s, c]]


def rot_y(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def euler_xyz(deg_xyz):
    """Blender Euler mode 'XYZ' (X applied first): R = Rz @ Ry @ Rx."""
    return mat_mul(rot_z(deg_xyz[2]), mat_mul(rot_y(deg_xyz[1]), rot_x(deg_xyz[0])))


S_FLIP = [[1, 0, 0], [0, -1, 0], [0, 0, 1]]


def bl_to_ue_loc(p_m):
    return [100.0 * p_m[0], -100.0 * p_m[1], 100.0 * p_m[2]]


def bl_to_ue_matrix(r_bl):
    return mat_mul(S_FLIP, mat_mul(r_bl, S_FLIP))


def ue_matrix_to_rotator(r):
    """Column-vector rotation matrix (UE axes) -> (roll, pitch, yaw) degrees, as FMatrix::Rotator() does it.
    UE stores row vectors, so UE's row 0 (X axis) is our column 0."""
    x_axis = [r[0][0], r[1][0], r[2][0]]
    y_axis = [r[0][1], r[1][1], r[2][1]]
    z_axis = [r[0][2], r[1][2], r[2][2]]
    pitch = math.degrees(math.atan2(x_axis[2], math.hypot(x_axis[0], x_axis[1])))
    yaw = math.degrees(math.atan2(x_axis[1], x_axis[0]))
    sy, cy = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    sy_axis = [-sy, cy, 0.0]          # Y axis of FRotationMatrix(pitch, yaw, roll=0)
    roll = math.degrees(math.atan2(sum(a * b for a, b in zip(z_axis, sy_axis)),
                                   sum(a * b for a, b in zip(y_axis, sy_axis))))
    return roll, pitch, yaw


def bl_to_ue_transform(loc_m, r_bl, scale=1.0):
    """Blender world transform -> (UE location cm, (roll, pitch, yaw) deg, uniform scale)."""
    return bl_to_ue_loc(loc_m), ue_matrix_to_rotator(bl_to_ue_matrix(r_bl)), scale


def building_placements(layout):
    """HC_Building_layout.json (td_kit_halloran_court.assemble): world loc, rotation about Z only."""
    out = []
    for inst in layout["instances"]:
        r = rot_z(inst["rot_z_deg"])
        loc, rot, sc = bl_to_ue_transform(inst["blender_m"], r, 1.0)
        out.append({"piece": inst["piece"], "loc": loc, "rot": rot, "scale": sc, "group": "Building"})
    return out


def hanging_placements(layout):
    """HC_Hanging_layout.json (td_hc_hanging.hanging_building / interior_debris).
    Each instance is a child of PIV_HC_Hinge (at hinge_blender_m, rotated tilt_about_x_deg about X) with
    parent-inverse = identity and child location (OX + local_x - hinge_x, local_y - hinge_y, local_z), where
    OX == hinge_x. So: world = hinge + Rx(tilt) @ ((hinge_x + lx, ly, lz) - hinge), R = Rx(tilt) @ R_child."""
    hinge = layout["hinge_blender_m"]
    tilt = rot_x(layout["tilt_about_x_deg"])
    out = []
    for inst in layout["instances"]:
        lx, ly, lz = inst["local_m"]
        child_loc = [hinge[0] + lx - hinge[0], ly - hinge[1], lz]
        world = [h + d for h, d in zip(hinge, mat_vec(tilt, child_loc))]
        if "rot_xyz_deg" in inst:
            r_child = euler_xyz(inst["rot_xyz_deg"])
        else:
            r_child = rot_z(inst.get("rot_z_deg", 0.0))
        loc, rot, sc = bl_to_ue_transform(world, mat_mul(tilt, r_child), float(inst.get("scale", 1.0)))
        group = "Debris" if "rot_xyz_deg" in inst else "Hanging"
        out.append({"piece": inst["piece"], "loc": loc, "rot": rot, "scale": sc, "group": group})
    return out


def hinge_placement(layout):
    loc, rot, _ = bl_to_ue_transform(layout["hinge_blender_m"], rot_x(layout["tilt_about_x_deg"]))
    return {"loc": loc, "rot": rot}


def anchor_placements(data):
    """TD_M0_RopeLab_anchors.json -> TargetPoint specs. Bolts face along their surface normal (actor X axis)."""
    out = []
    for a in data["anchors"]:
        loc = bl_to_ue_loc(a["blender_m"])
        n = a.get("blender_normal")
        rot = (0.0, 0.0, 0.0)
        if n:
            nu = [n[0], -n[1], n[2]]
            rot = (0.0, math.degrees(math.atan2(nu[2], math.hypot(nu[0], nu[1]))),
                   math.degrees(math.atan2(nu[1], nu[0])) if math.hypot(nu[0], nu[1]) > 1e-6 else 0.0)
        out.append({"label": a["name"], "loc": loc, "rot": rot,
                    "tags": ["TD_Anchor", a.get("type", "unknown"), a.get("station", "")]})
    return out


def format_summary(rows):
    """rows: dicts with category, name, status, cls, note. Returns the printable table."""
    heads = ("Category", "Asset", "Status", "Class", "Note")
    keys = ("category", "name", "status", "cls", "note")
    table = [heads] + [tuple(str(r.get(k, "")) for k in keys) for r in rows]
    widths = [min(60, max(len(t[i]) for t in table)) for i in range(len(heads))]
    lines = []
    for n, t in enumerate(table):
        lines.append("  ".join(t[i][:widths[i]].ljust(widths[i]) for i in range(len(heads))).rstrip())
        if n == 0:
            lines.append("  ".join("-" * w for w in widths))
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    lines.append("")
    lines.append("TOTAL %d: " % len(rows) + ", ".join("%s %d" % (k, counts[k]) for k in sorted(counts)))
    return "\n".join(lines)


# ============================================================================= Unreal side
def _sub(cls_name):
    return unreal.get_editor_subsystem(getattr(unreal, cls_name))


def _set(obj, prop, value, label=""):
    """Set an editor property; log (not raise) if this engine version does not have it."""
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as e:  # noqa
        warn("could not set %s.%s (%s)" % (label or type(obj).__name__, prop, e))
        return False


def _set_path(root, dotted, value):
    obj = root
    parts = dotted.split(".")
    try:
        for p in parts[:-1]:
            obj = obj.get_editor_property(p)
    except Exception as e:  # noqa
        warn("interchange option %s not found (%s)" % (dotted, e))
        return False
    return _set(obj, parts[-1], value, ".".join(parts[:-1]))


def _enum(enum_name, member):
    """unreal.<enum_name>.<member>, or None (logged) if this engine version renamed it."""
    try:
        return getattr(getattr(unreal, enum_name), member)
    except AttributeError:
        warn("enum %s.%s not found in this engine version" % (enum_name, member))
        return None


def _class_name(asset):
    try:
        return asset.get_class().get_name()
    except Exception:  # noqa
        return type(asset).__name__


# ----------------------------------------------------------------------------- import path selection
class ImportPath(object):
    def __init__(self):
        self.mode = "interchange"
        self.previous = None
        self.world = None

    def _world(self):
        try:
            return _sub("UnrealEditorSubsystem").get_editor_world()
        except Exception:  # noqa
            return None

    def read(self):
        """'' if the variable does not exist. Falls back to the int getter on engines without the string one
        (then a missing variable reads '0'; the log line 'Failed to find console variable' tells you)."""
        lib = unreal.SystemLibrary
        try:
            return str(lib.get_console_variable_string_value(LEGACY_FBX_CVAR) or "")
        except AttributeError:
            return str(lib.get_console_variable_int_value(LEGACY_FBX_CVAR))

    def begin(self):
        self.previous = self.read()
        if not self.previous:
            log("console variable %s not found in this engine: FBX goes through INTERCHANGE "
                "(legacy FbxImportUI options do not apply; using an Interchange pipeline instead)" % LEGACY_FBX_CVAR)
            self.mode = "interchange"
            return self.mode
        if USE_LEGACY_FBX:
            unreal.SystemLibrary.execute_console_command(self._world(), "%s 0" % LEGACY_FBX_CVAR)
        now = self.read()
        self.mode = "legacy" if now.strip().lower() in ("0", "false") else "interchange"
        log("FBX import path for this run: %s (%s was %s, now %s)" % (self.mode.upper(), LEGACY_FBX_CVAR,
                                                                     self.previous, now))
        return self.mode

    def end(self):
        if self.previous:
            unreal.SystemLibrary.execute_console_command(self._world(), "%s %s" % (LEGACY_FBX_CVAR, self.previous))
            log("restored %s to %s" % (LEGACY_FBX_CVAR, self.read() or self.previous))


# ----------------------------------------------------------------------------- import options
def legacy_options(job, skeleton=None):
    ui = unreal.FbxImportUI()
    _set(ui, "automated_import_should_detect_type", False)
    _set(ui, "import_materials", False)      # Blender materials are procedural; rebuilt in UE later
    _set(ui, "import_textures", False)
    if job.kind in ("static", "ropelab"):
        _set(ui, "import_mesh", True)
        _set(ui, "import_as_skeletal", False)
        _set(ui, "import_animations", False)
        _set(ui, "create_physics_asset", False)
        _set(ui, "mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        _set(ui, "original_import_type", unreal.FBXImportType.FBXIT_STATIC_MESH)
        d = ui.get_editor_property("static_mesh_import_data")
        _set(d, "combine_meshes", True)
        _set(d, "convert_scene", True)
        _set(d, "force_front_x_axis", False)
        _set(d, "convert_scene_unit", True)      # Blender FBX is in metres: convert to cm
        _set(d, "transform_vertex_to_absolute", True)    # rope lab keeps its world placement
        _set(d, "bake_pivot_in_vertex", False)
        _set(d, "generate_lightmap_u_vs", False)         # Lumen: no baked lightmaps
        _set(d, "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        _set(d, "auto_generate_collision", job.kind == "static")
        _set(d, "build_nanite", job.kind == "static" or ROPELAB_NANITE)
    elif job.kind == "skeletal":
        _set(ui, "import_mesh", True)
        _set(ui, "import_as_skeletal", True)
        _set(ui, "import_animations", False)
        _set(ui, "create_physics_asset", True)
        _set(ui, "mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        _set(ui, "original_import_type", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        if skeleton is not None:                          # re-import: keep the same skeleton
            _set(ui, "skeleton", skeleton)
        d = ui.get_editor_property("skeletal_mesh_import_data")
        _set(d, "convert_scene", True)
        _set(d, "force_front_x_axis", False)
        _set(d, "convert_scene_unit", True)      # Blender FBX is in metres: convert to cm
        _set(d, "use_t0_as_ref_pose", False)
        _set(d, "import_morph_targets", True)
        _set(d, "update_skeleton_reference_pose", False)
        _set(d, "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    else:  # anim
        _set(ui, "import_mesh", False)
        _set(ui, "import_as_skeletal", True)
        _set(ui, "import_animations", True)
        _set(ui, "create_physics_asset", False)
        _set(ui, "mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        _set(ui, "original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
        _set(ui, "skeleton", skeleton)
        d = ui.get_editor_property("anim_sequence_import_data")
        _set(d, "convert_scene", True)
        _set(d, "force_front_x_axis", False)
        _set(d, "convert_scene_unit", True)      # Blender FBX is in metres: convert to cm
        _set(d, "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        _set(d, "import_bone_tracks", True)
        _set(d, "remove_redundant_keys", False)
        _set(d, "import_meshes_in_bone_hierarchy", False)
    return ui


def interchange_options(job, skeleton=None):
    """Best-effort Interchange pipeline with the same intent. Property names are from UE 5.3-5.6;
    anything missing in 5.8 is logged and skipped (check the log on the first run)."""
    p = unreal.InterchangeGenericAssetsPipeline()
    _set_path(p, "material_pipeline.import_materials", False)
    _set_path(p, "material_pipeline.texture_pipeline.import_textures", False)
    if job.kind in ("static", "ropelab"):
        _set_path(p, "common_meshes_properties.force_all_mesh_as_type",
                  _enum("InterchangeForceMeshType", "IFMT_STATIC_MESH"))
        _set_path(p, "mesh_pipeline.import_static_meshes", True)
        _set_path(p, "mesh_pipeline.combine_static_meshes", True)
        _set_path(p, "mesh_pipeline.build_nanite", job.kind == "static" or ROPELAB_NANITE)
        _set_path(p, "mesh_pipeline.collision", job.kind == "static")
        _set_path(p, "animation_pipeline.import_animations", False)
        _set_path(p, "common_meshes_properties.bake_meshes", True)
    elif job.kind == "skeletal":
        _set_path(p, "common_meshes_properties.force_all_mesh_as_type",
                  _enum("InterchangeForceMeshType", "IFMT_SKELETAL_MESH"))
        _set_path(p, "mesh_pipeline.import_skeletal_meshes", True)
        _set_path(p, "mesh_pipeline.create_physics_asset", True)
        _set_path(p, "animation_pipeline.import_animations", False)
        if skeleton is not None:
            _set_path(p, "common_skeletal_meshes_and_animations_properties.skeleton", skeleton)
    else:
        _set_path(p, "common_skeletal_meshes_and_animations_properties.import_only_animations", True)
        _set_path(p, "common_skeletal_meshes_and_animations_properties.skeleton", skeleton)
        _set_path(p, "animation_pipeline.import_animations", True)
        _set_path(p, "mesh_pipeline.import_skeletal_meshes", False)
        _set_path(p, "mesh_pipeline.import_static_meshes", False)
    return p


# ----------------------------------------------------------------------------- per-file import
class Importer(object):
    def __init__(self, path_mode):
        self.mode = path_mode
        self.eas = _sub("EditorAssetSubsystem")
        self.tools = unreal.AssetToolsHelpers.get_asset_tools()
        self.rows = []

    def row(self, job, status, cls="", note=""):
        self.rows.append({"category": job.kind, "name": job.asset_path, "status": status, "cls": cls, "note": note})

    def load(self, path):
        if self.eas.does_asset_exist(path):
            return self.eas.load_asset(path)
        return None

    def skeleton_for(self, character):
        sk = self.load("%s/%s/SK_%s" % (CHAR_DIR, character, character))
        if sk is None:
            return None
        try:
            skel = sk.get_editor_property("skeleton")
            if skel is not None:
                return skel
        except Exception:  # noqa
            pass
        return self.load("%s/%s/SK_%s_Skeleton" % (CHAR_DIR, character, character))

    def is_unchanged(self, job):
        if FORCE_REIMPORT:
            return False
        asset = self.load(job.asset_path)
        if asset is None:
            return False
        try:
            return self.eas.get_metadata_tag(asset, STAMP_TAG) == source_stamp(job.src)
        except Exception:  # noqa
            return False

    def run(self, job):
        try:
            if self.is_unchanged(job):
                self.row(job, "skipped", job.expected_class, "unchanged since last import")
                return
            skeleton = None
            if job.kind == "anim":
                skeleton = self.skeleton_for(job.character)
                if skeleton is None:
                    raise RuntimeError("no skeleton for %s (did SK_%s import?)" % (job.character, job.character))
            elif job.kind == "skeletal":
                if self.load(job.asset_path) is not None:
                    # Re-import after the file or the settings changed: rebuild this character from scratch,
                    # so the skeleton's reference pose matches the new mesh (its anims re-import right after).
                    try:
                        self.eas.delete_directory(CHAR_DIR + "/" + job.character)
                        log("rebuilding %s from scratch" % job.character)
                    except Exception as e:  # noqa
                        warn("could not clear %s before re-import: %s" % (job.character, e))
                skeleton = self.skeleton_for(job.character)    # None on first import -> new skeleton
            if job.kind in ("static", "ropelab"):
                self.sync_stored_import_data(job)
            task = unreal.AssetImportTask()
            task.set_editor_property("filename", job.src)
            task.set_editor_property("destination_path", job.dest_dir)
            task.set_editor_property("destination_name", job.name)
            task.set_editor_property("replace_existing", True)
            task.set_editor_property("automated", True)
            task.set_editor_property("save", False)
            if self.mode == "legacy":
                task.set_editor_property("options", legacy_options(job, skeleton))
            else:
                task.set_editor_property("options", interchange_options(job, skeleton))
            self.tools.import_asset_tasks([task])
            asset = self.adopt(job, task)
            note = self.post_process(job, asset, skeleton)
            self.eas.set_metadata_tag(asset, STAMP_TAG, source_stamp(job.src))
            self.eas.save_loaded_asset(asset, False)
            self.row(job, "imported", _class_name(asset), note)
        except Exception as e:  # one bad file must not stop the rest
            warn("FAILED %s: %s" % (job.src, e))
            self.row(job, "FAILED", "", str(e)[:120])

    def sync_stored_import_data(self, job):
        """Re-importing over an existing mesh reuses the import settings stored on that mesh, not the task's
        options. Push the settings that changed onto the stored copy first (unit conversion since v2)."""
        asset = self.load(job.asset_path)
        if asset is None:
            return
        try:
            data = asset.get_editor_property("asset_import_data")
        except Exception:  # noqa
            data = None
        if data is not None:
            _set(data, "convert_scene_unit", True, "stored import data")

    def adopt(self, job, task):
        """Find the imported asset; Interchange may name it after the FBX node, so rename it if needed."""
        asset = self.load(job.asset_path)
        if asset is not None and _class_name(asset) == job.expected_class:
            return asset
        paths = []
        try:
            paths = list(task.get_editor_property("imported_object_paths") or [])
        except Exception:  # noqa
            pass
        for p in paths:
            obj = self.load(p.split(".")[0])
            if obj is not None and _class_name(obj) == job.expected_class:
                pkg = p.split(".")[0]
                if pkg != job.asset_path:
                    if self.eas.does_asset_exist(job.asset_path):
                        self.eas.delete_asset(job.asset_path)
                    self.eas.rename_asset(pkg, job.asset_path)
                    log("renamed %s -> %s" % (pkg, job.asset_path))
                return self.load(job.asset_path)
        got = ", ".join(paths) or "nothing"
        raise RuntimeError("expected %s at %s, import produced %s" % (job.expected_class, job.asset_path, got))

    def post_process(self, job, asset, skeleton):
        cls = _class_name(asset)
        if cls != job.expected_class:
            raise RuntimeError("%s is a %s, expected %s" % (job.asset_path, cls, job.expected_class))
        notes = []
        if job.kind in ("static", "ropelab"):
            notes.append(self.static_mesh_setup(job, asset))
        elif job.kind == "skeletal":
            skel = asset.get_editor_property("skeleton")
            if skel is None:
                raise RuntimeError("skeletal mesh has no skeleton")
            notes.append("skeleton " + skel.get_name())
        else:
            skel = asset.get_editor_property("skeleton")
            want = skeleton.get_path_name() if skeleton is not None else "?"
            have = skel.get_path_name() if skel is not None else "None"
            if have != want:
                raise RuntimeError("anim bound to %s, expected %s" % (have, want))
            _set(asset, "loop", job.looping, "AnimSequence")    # sequence-player default; property name: check
            self.eas.set_metadata_tag(asset, "TD_Loop", "1" if job.looping else "0")
            notes.append(("loop" if job.looping else "one-shot") + ", " + skel.get_name())
        return "; ".join(n for n in notes if n)

    def static_mesh_setup(self, job, mesh):
        notes = []
        try:
            ns = mesh.get_editor_property("nanite_settings")
            want = job.kind == "static" or ROPELAB_NANITE
            if bool(ns.get_editor_property("enabled")) != want:
                ns.set_editor_property("enabled", want)
                mesh.set_editor_property("nanite_settings", ns)
            notes.append("nanite" if want else "no nanite")
        except Exception as e:  # noqa
            notes.append("nanite: check (%s)" % e)
        complex_as_simple = job.kind == "ropelab" or job.name in COMPLEX_COLLISION_PIECES
        if job.kind == "static":
            sme = None
            try:
                sme = _sub("StaticMeshEditorSubsystem")
            except Exception:  # noqa
                pass
            lib = sme or getattr(unreal, "EditorStaticMeshLibrary", None)
            try:
                if lib is not None:
                    # Fresh box every import, so a re-import at a new scale never keeps an old box.
                    if lib.get_simple_collision_count(mesh) > 0 and hasattr(lib, "remove_collisions"):
                        lib.remove_collisions(mesh)
                    lib.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.BOX)
                    notes.append("box collision")
            except Exception as e:  # noqa
                notes.append("simple collision: check (%s)" % e)
        try:
            bs = mesh.get_editor_property("body_setup")
            flag = (unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if complex_as_simple
                    else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
            bs.set_editor_property("collision_trace_flag", flag)
            if complex_as_simple:
                notes.append("complex-as-simple")
        except Exception as e:  # noqa
            notes.append("collision flag: check (%s)" % e)
        return ", ".join(notes)


# ----------------------------------------------------------------------------- levels
class LevelBuilder(object):
    def __init__(self):
        self.les = _sub("LevelEditorSubsystem")
        self.acts = _sub("EditorActorSubsystem")
        self.eas = _sub("EditorAssetSubsystem")
        self.rows = []

    def open_or_create(self, path):
        if self.eas.does_asset_exist(path):
            if not self.les.load_level(path):
                raise RuntimeError("could not load %s" % path)
            old = [a for a in self.acts.get_all_level_actors() if AUTO_TAG in [str(t) for t in a.tags]]
            if old:
                self.acts.destroy_actors(old)
            log("%s: opened, removed %d auto-placed actors" % (path, len(old)))
        else:
            try:
                ok = self.les.new_level(path)
            except TypeError:                       # newer signature: (asset_path, is_partitioned_world)
                ok = self.les.new_level(path, False)
            if not ok:
                raise RuntimeError("could not create %s" % path)
            log("%s: created" % path)

    def spawn_class(self, cls, label, loc, rot=(0.0, 0.0, 0.0), folder="", tags=()):
        a = self.acts.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1],
                                                                                     yaw=rot[2]))
        return self._finish(a, label, folder, tags)

    def spawn_mesh(self, mesh, label, loc, rot, scale, folder, tags=()):
        a = self.acts.spawn_actor_from_object(mesh, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1],
                                                                                       yaw=rot[2]))
        if abs(scale - 1.0) > 1e-6:
            a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        return self._finish(a, label, folder, tags)

    def _finish(self, actor, label, folder, tags):
        if actor is None:
            raise RuntimeError("spawn failed for %s" % label)
        actor.set_actor_label(label)
        if folder:
            actor.set_folder_path(folder)
        actor.set_editor_property("tags", [unreal.Name(t) for t in (AUTO_TAG,) + tuple(tags) if t])
        return actor

    def lighting(self):
        sun = self.spawn_class(unreal.DirectionalLight, "Sun", (0, 0, 2000), (0.0, -40.0, -30.0), "Lighting")
        try:
            comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
            _set(comp, "atmosphere_sun_light", True, "DirectionalLightComponent")
            comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        except Exception as e:  # noqa
            warn("sun setup: %s" % e)
        sky = self.spawn_class(unreal.SkyLight, "SkyLight", (0, 0, 2000), folder="Lighting")
        try:
            comp = sky.get_component_by_class(unreal.SkyLightComponent)
            comp.set_mobility(unreal.ComponentMobility.MOVABLE)
            _set(comp, "real_time_capture", True, "SkyLightComponent")
        except Exception as e:  # noqa
            warn("sky light setup: %s" % e)
        self.spawn_class(unreal.SkyAtmosphere, "SkyAtmosphere", (0, 0, 0), folder="Lighting")

    def save(self, path):
        ok = self.les.save_current_level()
        self.rows.append({"category": "level", "name": path, "status": "saved" if ok else "FAILED",
                          "cls": "World", "note": ""})

    def rope_lab(self, anchors_json):
        self.open_or_create(LEVEL_ROPELAB)
        self.lighting()
        mesh = self.eas.load_asset(ROPELAB_DIR + "/SM_TD_M0_RopeLab") if self.eas.does_asset_exist(
            ROPELAB_DIR + "/SM_TD_M0_RopeLab") else None
        if mesh is not None:
            self.spawn_mesh(mesh, "SM_TD_M0_RopeLab", (0, 0, 0), (0, 0, 0), 1.0, "RopeLab")
        else:
            warn("rope lab mesh missing; level has anchors only")
        spawn = bl_to_ue_loc(ROPELAB_SPAWN_BLENDER_M)
        self.spawn_class(unreal.PlayerStart, "PlayerStart_Ground", (spawn[0], spawn[1], spawn[2] + 100.0),
                         (0.0, 0.0, -90.0), "Gameplay")    # yaw -90 = facing Blender +Y = the tower
        with open(anchors_json, "r") as fh:
            data = json.load(fh)
        n = 0
        for a in anchor_placements(data):
            self.spawn_class(unreal.TargetPoint, a["label"], a["loc"], a["rot"], "Anchors/" + a["tags"][1],
                             a["tags"])
            n += 1
        log("rope lab: %d anchors" % n)
        harness = getattr(unreal, "TDRopeTestHarness", None)   # C++ class from Source/TheDrop/Rope
        if harness is not None:
            self.spawn_class(harness, "TD_RopeTestHarness", (spawn[0], spawn[1], spawn[2] + 300.0), folder="Gameplay")
            log("rope lab: test harness placed (R clip in, E descend, F climb, X unclip)")
        self.save(LEVEL_ROPELAB)

    def halloran(self, building_json, hanging_json):
        self.open_or_create(LEVEL_HC)
        self.lighting()
        with open(building_json, "r") as fh:
            building = json.load(fh)
        with open(hanging_json, "r") as fh:
            hanging = json.load(fh)
        specs = building_placements(building) + hanging_placements(hanging)
        meshes, missing = {}, set()
        counts = {}
        with unreal.ScopedSlowTask(len(specs), "Placing Halloran Court") as task:
            task.make_dialog(True)
            for s in specs:
                task.enter_progress_frame(1)
                if s["piece"] not in meshes:
                    p = ENV_MESH_DIR + "/" + s["piece"]
                    meshes[s["piece"]] = self.eas.load_asset(p) if self.eas.does_asset_exist(p) else None
                mesh = meshes[s["piece"]]
                if mesh is None:
                    missing.add(s["piece"])
                    continue
                counts[s["group"]] = counts.get(s["group"], 0) + 1
                label = "%s_%s_%03d" % (s["group"], s["piece"][6:], counts[s["group"]])
                self.spawn_mesh(mesh, label, s["loc"], s["rot"], s["scale"], "HalloranCourt/" + s["group"],
                                ("TD_HC_" + s["group"],))
        # Placeholder ground (engine cube, 60 x 40 m, top at z=0) so the street PlayerStart does not fall.
        # The hanging set at x = +70 m sits over the void on purpose. Delete when the real street is in.
        cube = self.eas.load_asset("/Engine/BasicShapes/Cube")
        if cube is not None:
            g = self.spawn_mesh(cube, "TEMP_Ground", (1000.0, 0.0, -5.0), (0, 0, 0), 1.0, "HalloranCourt")
            g.set_actor_scale3d(unreal.Vector(60.0, 40.0, 0.1))
        h = hinge_placement(hanging)
        self.spawn_class(unreal.TargetPoint, "PIV_HC_Hinge", h["loc"], h["rot"], "HalloranCourt",
                         ("TD_HC_Hinge",))
        # on the north pavement by Halloran Court's entrance, looking down the road (td_ue_spawn.py): no car parks there
        self.spawn_class(unreal.PlayerStart, "PlayerStart_Street", (780.0, 160.0, 115.0), (0.0, 0.0, -3.7),
                         "Gameplay")
        for p in sorted(missing):
            warn("L_HalloranCourt: mesh %s not imported, its instances were skipped" % p)
        log("Halloran Court: placed %s" % counts)
        self.save(LEVEL_HC)


# ----------------------------------------------------------------------------- main
def main(source_root=None):
    root = source_root or SOURCE_ROOT
    t0 = time.time()
    log("source: %s" % root)
    jobs, data, problems = discover(root)
    for p in problems:
        warn(p)
    log("found %d FBX files (%s)" % (len(jobs), ", ".join("%s %d" % (k, sum(1 for j in jobs if j.kind == k))
                                                           for k in ("static", "ropelab", "skeletal", "anim"))))
    for d in (ENV_MESH_DIR, ROPELAB_DIR, CHAR_DIR, MAPS_DIR):
        _sub("EditorAssetSubsystem").make_directory(d)
    rows = []
    path = ImportPath()
    try:
        if DO_IMPORT:
            mode = path.begin() if USE_LEGACY_FBX else "interchange"
            imp = Importer(mode)
            with unreal.ScopedSlowTask(len(jobs), "THE DROP: importing FBX") as slow:
                slow.make_dialog(True)
                for job in jobs:   # order: kit, rope lab, characters, then their anims
                    if slow.should_cancel():
                        warn("cancelled by user")
                        break
                    slow.enter_progress_frame(1, job.name)
                    imp.run(job)
            rows += imp.rows
    finally:
        path.end()
    if DO_LEVELS:
        lb = LevelBuilder()
        for name, fn in (("L_M0_RopeLab", lambda: lb.rope_lab(data["anchors"])),
                         ("L_HalloranCourt", lambda: lb.halloran(data["building"], data["hanging"]))):
            try:
                fn()
            except Exception as e:  # noqa
                warn("level %s FAILED: %s" % (name, e))
                lb.rows.append({"category": "level", "name": name, "status": "FAILED", "cls": "World",
                                "note": str(e)[:120]})
        rows += lb.rows
    try:   # importing a skeletal mesh also creates its skeleton and physics asset: save those too
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        log("saved every new or changed asset and level")
    except Exception as e:  # noqa
        warn("could not save everything (%s): use File > Save All" % e)
    for p in problems:
        rows.append({"category": "discovery", "name": p, "status": "WARNING", "cls": "", "note": ""})
    summary = format_summary(rows)
    log("SUMMARY (%.0f s, FBX path: %s)\n%s" % (time.time() - t0, path.mode.upper(), summary))
    return rows


def _running_as_commandlet():
    """True under UnrealEditor-Cmd -run=pythonscript: actors can't be spawned there, and a run would save the levels
    with their placed actors removed (it emptied L_HalloranCourt once, Dec 8)."""
    lib = getattr(unreal, "SystemLibrary", None) if unreal is not None else None
    get_cmd = getattr(lib, "get_command_line", None)
    try:
        return bool(get_cmd) and "-run=pythonscript" in str(get_cmd()).lower()
    except Exception:  # pragma: no cover
        return False


if not os.environ.get("TD_UE_IMPORT_NO_RUN"):
    if _running_as_commandlet():
        print("[TD import] ERROR: run this in the editor (Tools -> Execute Python Script), not as a commandlet. Nothing done.")
    else:
        main()
