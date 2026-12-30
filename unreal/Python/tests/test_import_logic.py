"""Tests for td_ue_import.py with a mock `unreal` module.  Run:  python3 test_import_logic.py

Uses the real exported JSON files (DATA_DIR) and the exact FBX file list from the developer's PC
(created as empty files in a temp folder). Also does two full dry runs of main() against the mock
(legacy FBX path, then a re-run that must skip everything), and one run with Interchange forced.
"""
import importlib
import json
import math
import os
import shutil
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_DIR = os.path.dirname(HERE)
DATA_DIR = os.environ.get("TD_EXPORT_DATA", "/mnt/user-data/uploads/THE_DROP/export")

HC_FBX = ["SM_HC_Balcony", "SM_HC_Corner", "SM_HC_Debris_AsphaltSlab", "SM_HC_Door_Entrance", "SM_HC_Door_Sliding",
          "SM_HC_Floor", "SM_HC_Floor_Broken_A", "SM_HC_Floor_Broken_B", "SM_HC_Floor_Broken_C", "SM_HC_Parapet",
          "SM_HC_ParapetCorner", "SM_HC_Partition", "SM_HC_Rubble_Brick_A", "SM_HC_Rubble_Concrete_A",
          "SM_HC_Rubble_Concrete_B", "SM_HC_Rubble_Concrete_C", "SM_HC_Wall_BalconyDoor", "SM_HC_Wall_Entrance",
          "SM_HC_Wall_Solid", "SM_HC_Wall_Solid_Broken_Hi", "SM_HC_Wall_Solid_Broken_Lo", "SM_HC_Wall_Window",
          "SM_HC_Window_DH"]
CAST = ["Carrick", "Eli", "Lena", "Moss", "Priya", "Ruiz", "Theo"]
CLIPS = ["Idle", "Walk", "Run", "Crouch", "Climb", "Rappel", "Swing", "Ascend", "ClipIn"]


# ============================================================================= mock unreal
def build_mock():
    u = types.ModuleType("unreal")
    u.LOG = []
    u.log = lambda m: u.LOG.append(("log", m))
    u.log_warning = lambda m: u.LOG.append(("warn", m))
    u.log_error = lambda m: u.LOG.append(("error", m))

    class Obj(object):
        """Property bag with UE-style editor property access."""
        _class = "Object"

        def __init__(self, **kw):
            self.__dict__["_p"] = dict(kw)

        def set_editor_property(self, k, v):
            self._p[k] = v

        def get_editor_property(self, k):
            if k not in self._p:
                raise AttributeError("%s has no property %s" % (self._class, k))
            return self._p[k]

        def __getattr__(self, k):
            if k.startswith("_"):
                raise AttributeError(k)
            if k in self._p:
                return self._p[k]
            raise AttributeError(k)

        def __setattr__(self, k, v):
            self._p[k] = v

        def get_class(self):
            n = self._class
            return types.SimpleNamespace(get_name=lambda: n)

    u.Obj = Obj

    class Enum(object):
        def __init__(self, name, members):
            for m in members:
                setattr(self, m, "%s.%s" % (name, m))

    u.FBXImportType = Enum("FBXImportType", ["FBXIT_STATIC_MESH", "FBXIT_SKELETAL_MESH", "FBXIT_ANIMATION"])
    u.FBXNormalImportMethod = Enum("FBXNormalImportMethod", ["FBXNIM_IMPORT_NORMALS",
                                                             "FBXNIM_IMPORT_NORMALS_AND_TANGENTS"])
    u.FBXAnimationLengthImportType = Enum("FBXAnimationLengthImportType", ["FBXALIT_EXPORTED_TIME"])
    u.CollisionTraceFlag = Enum("CollisionTraceFlag", ["CTF_USE_DEFAULT", "CTF_USE_COMPLEX_AS_SIMPLE"])
    u.ScriptingCollisionShapeType = Enum("ScriptingCollisionShapeType", ["BOX"])
    u.ComponentMobility = Enum("ComponentMobility", ["MOVABLE", "STATIC"])
    u.InterchangeForceMeshType = Enum("InterchangeForceMeshType", ["IFMT_STATIC_MESH", "IFMT_SKELETAL_MESH"])

    class FbxImportUI(Obj):
        _class = "FbxImportUI"

        def __init__(self):
            Obj.__init__(self, skeleton=None, static_mesh_import_data=Obj(), skeletal_mesh_import_data=Obj(),
                         anim_sequence_import_data=Obj())

    u.FbxImportUI = FbxImportUI

    class InterchangeGenericAssetsPipeline(Obj):
        _class = "InterchangeGenericAssetsPipeline"

        def __init__(self):
            Obj.__init__(self, material_pipeline=Obj(texture_pipeline=Obj()), common_meshes_properties=Obj(),
                         mesh_pipeline=Obj(), animation_pipeline=Obj(),
                         common_skeletal_meshes_and_animations_properties=Obj(skeleton=None))

    u.InterchangeGenericAssetsPipeline = InterchangeGenericAssetsPipeline

    class Asset(Obj):
        def __init__(self, cls, path, **kw):
            Obj.__init__(self, **kw)
            self.__dict__["_class"] = cls
            self.__dict__["_path"] = path
            self.__dict__["meta"] = {}

        def get_path_name(self):
            return self._path + "." + self._path.rsplit("/", 1)[1]

        def get_name(self):
            return self._path.rsplit("/", 1)[1]

    class AssetSubsystem(object):
        def __init__(self):
            self.assets = {"/Engine/BasicShapes/Cube": Asset("StaticMesh", "/Engine/BasicShapes/Cube")}
            self.saved = 0

        def does_asset_exist(self, p):
            return p.split(".")[0] in self.assets

        def load_asset(self, p):
            return self.assets.get(p.split(".")[0])

        def make_directory(self, p):
            return True

        def set_metadata_tag(self, a, k, v):
            a.meta[k] = v

        def get_metadata_tag(self, a, k):
            return a.meta.get(k, "")

        def save_loaded_asset(self, a, only_if_dirty=True):
            self.saved += 1
            return True

        def rename_asset(self, src, dst):
            a = self.assets.pop(src)
            a.__dict__["_path"] = dst
            self.assets[dst] = a
            return True

        def delete_asset(self, p):
            return self.assets.pop(p, None) is not None

    EAS = AssetSubsystem()
    u.EAS = EAS
    u.INTERCHANGE_NAMES = False      # True: name anims after the FBX take, like Interchange may

    class AssetImportTask(Obj):
        _class = "AssetImportTask"

        def __init__(self):
            Obj.__init__(self, imported_object_paths=[])

    u.AssetImportTask = AssetImportTask
    u.IMPORTS = []

    def import_asset_tasks(tasks):
        for t in tasks:
            o = t.options
            dest, name = t.destination_path, t.destination_name
            u.IMPORTS.append((t.filename, type(o).__name__))
            if isinstance(o, FbxImportUI):
                kind = {u.FBXImportType.FBXIT_STATIC_MESH: "StaticMesh",
                        u.FBXImportType.FBXIT_SKELETAL_MESH: "SkeletalMesh",
                        u.FBXImportType.FBXIT_ANIMATION: "AnimSequence"}[o.mesh_type_to_import]
                skel = o.skeleton
                assert o.import_materials is False
            else:
                c = o.common_skeletal_meshes_and_animations_properties
                if c._p.get("import_only_animations"):
                    kind = "AnimSequence"
                elif o.common_meshes_properties.force_all_mesh_as_type == "InterchangeForceMeshType.IFMT_SKELETAL_MESH":
                    kind = "SkeletalMesh"
                else:
                    kind = "StaticMesh"
                skel = c.skeleton
            if kind == "AnimSequence" and u.INTERCHANGE_NAMES:
                name = "Armature_" + name.rsplit("_", 1)[1]
            path = dest + "/" + name
            if kind == "StaticMesh":
                a = Asset(kind, path, nanite_settings=Obj(enabled=False), body_setup=Obj(collision_trace_flag=None))
            elif kind == "SkeletalMesh":
                if skel is None:
                    skel = Asset("Skeleton", path + "_Skeleton")
                    EAS.assets[skel._path] = skel
                a = Asset(kind, path, skeleton=skel)
            else:
                if skel is None:
                    raise RuntimeError("anim import without skeleton")
                a = Asset(kind, path, skeleton=skel)
            old = EAS.assets.get(path)
            if old is not None:
                a.meta.update(old.meta)
            EAS.assets[path] = a
            t.imported_object_paths = [a.get_path_name()]

    u.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: types.SimpleNamespace(
        import_asset_tasks=import_asset_tasks))

    class SMES(object):
        def get_simple_collision_count(self, m):
            return m._p.get("simple", 0)

        def add_simple_collisions(self, m, shape):
            m._p["simple"] = m._p.get("simple", 0) + 1
            return 0

    CVARS = {"Interchange.FeatureFlags.Import.FBX": "1"}
    u.CVARS = CVARS

    def cvar_get(name):
        return CVARS.get(name, "")

    def exec_cmd(world, cmd, player=None):
        k, v = cmd.split(" ", 1)
        if k in CVARS:
            CVARS[k] = v

    u.SystemLibrary = types.SimpleNamespace(get_console_variable_string_value=cvar_get,
                                            execute_console_command=exec_cmd)

    class Vector(object):
        def __init__(self, x=0.0, y=0.0, z=0.0):
            self.x, self.y, self.z = x, y, z

    class Rotator(object):
        def __init__(self, roll=0.0, pitch=0.0, yaw=0.0):
            self.roll, self.pitch, self.yaw = roll, pitch, yaw

    u.Vector, u.Rotator = Vector, Rotator
    u.Name = str

    class Actor(Obj):
        def __init__(self, cls, loc, rot, mesh=None):
            Obj.__init__(self, tags=[])
            self.__dict__["_class"] = cls
            self.__dict__["loc"], self.__dict__["rot"], self.__dict__["mesh"] = loc, rot, mesh
            self.__dict__["label"], self.__dict__["folder"], self.__dict__["scale"] = "", "", None

        def set_actor_label(self, s):
            self.__dict__["label"] = s

        def set_folder_path(self, s):
            self.__dict__["folder"] = s

        def set_actor_scale3d(self, v):
            self.__dict__["scale"] = v

        def get_component_by_class(self, c):
            return Obj(mobility=None)

    # component mobility setter on the bag
    Obj.set_mobility = lambda self, m: self._p.__setitem__("mobility", m)

    class ActorSubsystem(object):
        def __init__(self):
            self.levels = {}
            self.current = None

        @property
        def actors(self):
            return self.levels[self.current]

        def spawn_actor_from_class(self, cls, loc, rot):
            a = Actor(cls.__name__, loc, rot)
            self.actors.append(a)
            return a

        def spawn_actor_from_object(self, obj, loc, rot):
            a = Actor("StaticMeshActor", loc, rot, obj)
            self.actors.append(a)
            return a

        def get_all_level_actors(self):
            return list(self.actors)

        def destroy_actors(self, lst):
            for a in lst:
                self.actors.remove(a)
            return True

    ACTS = ActorSubsystem()
    u.ACTS = ACTS

    class LevelSubsystem(object):
        def new_level(self, p):
            ACTS.levels[p] = []
            ACTS.current = p
            EAS.assets[p] = Asset("World", p)
            return True

        def load_level(self, p):
            ACTS.current = p
            return p in ACTS.levels

        def save_current_level(self):
            return True

    for cname in ("DirectionalLight", "SkyLight", "SkyAtmosphere", "PlayerStart", "TargetPoint",
                  "DirectionalLightComponent", "SkyLightComponent"):
        setattr(u, cname, type(cname, (object,), {}))
    subs = {"EditorAssetSubsystem": EAS, "EditorActorSubsystem": ACTS, "LevelEditorSubsystem": LevelSubsystem(),
            "StaticMeshEditorSubsystem": SMES(),
            "UnrealEditorSubsystem": types.SimpleNamespace(get_editor_world=lambda: None)}
    for cname in subs:
        setattr(u, cname, type(cname, (object,), {}))
    u.get_editor_subsystem = lambda cls: subs[cls.__name__]

    class ScopedSlowTask(object):
        def __init__(self, n, msg=""):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def make_dialog(self, b=False):
            pass

        def enter_progress_frame(self, n=1, desc=""):
            pass

        def should_cancel(self):
            return False

    u.ScopedSlowTask = ScopedSlowTask
    return u


def load_script(mock):
    sys.modules["unreal"] = mock
    os.environ["TD_UE_IMPORT_NO_RUN"] = "1"
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    if "td_ue_import" in sys.modules:
        return importlib.reload(sys.modules["td_ue_import"])
    return importlib.import_module("td_ue_import")


def make_export_tree():
    root = tempfile.mkdtemp(prefix="td_export_")
    os.makedirs(os.path.join(root, "HalloranCourt"))
    os.makedirs(os.path.join(root, "Cast", "Anim"))
    open(os.path.join(root, "TD_M0_RopeLab.fbx"), "w").close()
    shutil.copy(os.path.join(DATA_DIR, "TD_M0_RopeLab_anchors.json"), root)
    for f in ("HC_Building_layout.json", "HC_Hanging_layout.json"):
        shutil.copy(os.path.join(DATA_DIR, "HalloranCourt", f), os.path.join(root, "HalloranCourt"))
    for n in HC_FBX:
        open(os.path.join(root, "HalloranCourt", n + ".fbx"), "w").close()
    for c in CAST:
        open(os.path.join(root, "Cast", "SK_%s.fbx" % c), "w").close()
        for clip in CLIPS:
            open(os.path.join(root, "Cast", "Anim", "A_%s_%s.fbx" % (c, clip)), "w").close()
    return root


# ============================================================================= UE rotator math (independent)
def ue_rotator_rows(roll, pitch, yaw):
    """FRotationMatrix(FRotator(pitch, yaw, roll)) exactly as in UE (row-vector convention: v' = v * M)."""
    sp, cp = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))
    sy, cy = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    sr, cr = math.sin(math.radians(roll)), math.cos(math.radians(roll))
    return [[cp * cy, cp * sy, sp],
            [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp],
            [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]]


def ue_rotate_vector(rot, v):
    m = ue_rotator_rows(*rot)
    return [sum(v[i] * m[i][j] for i in range(3)) for j in range(3)]


def close(a, b, tol=1e-6):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


# ============================================================================= tests
class TestImportLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mock = build_mock()
        cls.m = load_script(cls.mock)
        cls.root = make_export_tree()
        with open(os.path.join(DATA_DIR, "HalloranCourt", "HC_Building_layout.json")) as fh:
            cls.building = json.load(fh)
        with open(os.path.join(DATA_DIR, "HalloranCourt", "HC_Hanging_layout.json")) as fh:
            cls.hanging = json.load(fh)
        with open(os.path.join(DATA_DIR, "TD_M0_RopeLab_anchors.json")) as fh:
            cls.anchors = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    # ---- discovery and destinations
    def test_discovery_counts(self):
        jobs, data, problems = self.m.discover(self.root)
        kinds = {}
        for j in jobs:
            kinds[j.kind] = kinds.get(j.kind, 0) + 1
        self.assertEqual(kinds, {"static": 23, "ropelab": 1, "skeletal": 7, "anim": 63})
        self.assertEqual(problems, [])
        self.assertTrue(all(os.path.isfile(p) for p in data.values()))

    def test_order_skeletons_before_anims(self):
        jobs, _, _ = self.m.discover(self.root)
        last_sk = max(i for i, j in enumerate(jobs) if j.kind == "skeletal")
        first_anim = min(i for i, j in enumerate(jobs) if j.kind == "anim")
        self.assertLess(last_sk, first_anim)

    def test_destination_paths(self):
        jobs, _, _ = self.m.discover(self.root)
        by = {os.path.basename(j.src): j for j in jobs}
        self.assertEqual(by["SM_HC_Wall_Window.fbx"].asset_path,
                         "/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Wall_Window")
        self.assertEqual(by["TD_M0_RopeLab.fbx"].asset_path, "/Game/TheDrop/Environment/RopeLab/SM_TD_M0_RopeLab")
        self.assertEqual(by["SK_Priya.fbx"].asset_path, "/Game/TheDrop/Characters/Priya/SK_Priya")
        a = by["A_Theo_ClipIn.fbx"]
        self.assertEqual(a.asset_path, "/Game/TheDrop/Characters/Theo/Anims/A_Theo_ClipIn")
        self.assertEqual((a.character, a.clip, a.looping, a.expected_class), ("Theo", "ClipIn", False, "AnimSequence"))
        self.assertTrue(by["A_Moss_Walk.fbx"].looping)
        self.assertEqual(sum(1 for j in jobs if j.kind == "anim" and not j.looping), 7)

    def test_discovery_reports_missing(self):
        tmp = make_export_tree()
        try:
            os.remove(os.path.join(tmp, "Cast", "Anim", "A_Eli_Swing.fbx"))
            os.remove(os.path.join(tmp, "Cast", "SK_Ruiz.fbx"))
            _, _, problems = self.m.discover(tmp)
            joined = "\n".join(problems)
            self.assertIn("A_Eli_Swing", joined)
            self.assertIn("SK_Ruiz", joined)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_layout_pieces_have_fbx(self):
        pieces = {i["piece"] for i in self.building["instances"] + self.hanging["instances"]}
        self.assertEqual(sorted(pieces - set(HC_FBX)), [])

    # ---- JSON parsing
    def test_parse_layouts_and_anchors(self):
        b = self.m.building_placements(self.building)
        h = self.m.hanging_placements(self.hanging)
        a = self.m.anchor_placements(self.anchors)
        self.assertEqual((len(b), len(h), len(a)), (442, 360, 30))
        self.assertEqual(sum(1 for s in h if s["group"] == "Debris"), 56)
        self.assertEqual(a[0]["label"], "SM_GB_Anchor_S1_Top_A")
        self.assertEqual(a[0]["tags"], ["TD_Anchor", "bolt", "S1 Free hang / knot pass"])
        for spec, src in zip(a, self.anchors["anchors"]):
            self.assertTrue(close(spec["loc"], src["ue_cm"], 0.06), (spec, src))

    def test_building_matches_blender_precomputed_ue(self):
        """td_kit_halloran_court wrote ue_cm / ue_yaw_deg next to each instance; ours must agree."""
        for spec, src in zip(self.m.building_placements(self.building), self.building["instances"]):
            self.assertTrue(close(spec["loc"], src["ue_cm"], 0.06), (spec, src))
            roll, pitch, yaw = spec["rot"]
            self.assertAlmostEqual(roll, 0.0, places=6)
            self.assertAlmostEqual(pitch, 0.0, places=6)
            self.assertAlmostEqual((yaw - src["ue_yaw_deg"] + 180.0) % 360.0 - 180.0, 0.0, places=6)

    # ---- transform math
    def _check_axes(self, r_bl, rot):
        for e in ([1, 0, 0], [0, 1, 0], [0, 0, 1]):
            bl = self.m.mat_vec(r_bl, e)
            mapped = [bl[0], -bl[1], bl[2]]                     # S * (R_bl e)
            ue = ue_rotate_vector(rot, [e[0], -e[1], e[2]])     # UE rotator applied to S e
            self.assertTrue(close(mapped, ue, 1e-9), (e, mapped, ue, rot))

    def test_rotator_axes_building(self):
        for inst, spec in zip(self.building["instances"], self.m.building_placements(self.building)):
            self._check_axes(self.m.rot_z(inst["rot_z_deg"]), spec["rot"])

    def test_rotator_axes_hanging_and_positions(self):
        hinge = self.hanging["hinge_blender_m"]
        tilt = self.m.rot_x(self.hanging["tilt_about_x_deg"])
        for inst, spec in zip(self.hanging["instances"], self.m.hanging_placements(self.hanging)):
            if "rot_xyz_deg" in inst:
                r_child = self.m.euler_xyz(inst["rot_xyz_deg"])
            else:
                r_child = self.m.rot_z(inst["rot_z_deg"])
            self._check_axes(self.m.mat_mul(tilt, r_child), spec["rot"])
            # a mesh vertex at Blender local v lands at the same UE point both ways
            v = [0.7, -0.4, 1.3]
            sc = spec["scale"]
            child = [inst["local_m"][0], inst["local_m"][1] - hinge[1], inst["local_m"][2]]
            world_bl = [h + d for h, d in zip(hinge, self.m.mat_vec(tilt, [c + w for c, w in zip(
                child, self.m.mat_vec(r_child, [sc * x for x in v]))]))]
            expect = [100 * world_bl[0], -100 * world_bl[1], 100 * world_bl[2]]
            local_ue = [100 * sc * v[0], -100 * sc * v[1], 100 * sc * v[2]]
            got = [l + d for l, d in zip(spec["loc"], ue_rotate_vector(spec["rot"], local_ue))]
            self.assertTrue(close(expect, got, 1e-6), (expect, got))

    def test_hanging_known_values(self):
        # Since Dec 7 the block leans 10 deg back into the hole on its street-side footing (pivot at y = 0), so the
        # first front wall piece stays on the street instead of lifting out of it.
        h = self.m.hanging_placements(self.hanging)[0]       # SM_HC_Wall_Window at local (0.3, 0, 0)
        self.assertTrue(close(h["loc"], [7030.0, 0.0, 0.0], 1e-6), h)
        # Blender -10 deg about X -> UE roll -10 (the S flip and UE's left-handed roll sign cancel out).
        self.assertAlmostEqual(h["rot"][0], -10.0, places=6)
        top = ue_rotate_vector(h["rot"], [0.0, 0.0, 1800.0])  # building top leans north = Blender +Y = UE -Y
        self.assertTrue(close(top, [0.0, -1800 * math.sin(math.radians(10)), 1800 * math.cos(math.radians(10))]))
        hp = self.m.hinge_placement(self.hanging)
        self.assertTrue(close(hp["loc"], [7000.0, 0.0, 0.0]))
        # nothing of the block's street side is above the street: the lowest front piece sits at z = 0
        fronts = [s for s, i in zip(self.m.hanging_placements(self.hanging), self.hanging["instances"])
                  if abs(i["local_m"][1]) < 1e-6 and abs(i["local_m"][2]) < 1e-6]
        self.assertTrue(fronts and all(abs(s["loc"][2]) < 1e-6 for s in fronts))

    def test_random_rotations_roundtrip(self):
        import random
        rng = random.Random(3)
        for _ in range(500):
            e = [rng.uniform(-180, 180), rng.uniform(-89, 89), rng.uniform(-180, 180)]
            r = self.m.euler_xyz(e)
            _, rot, _ = self.m.bl_to_ue_transform([0, 0, 0], r)
            self._check_axes(r, rot)

    def test_z_rotation_becomes_negative_yaw(self):
        for theta in (0, 30, 90, 135, 180, 270):
            _, rot, _ = self.m.bl_to_ue_transform([1, 2, 3], self.m.rot_z(theta))
            self.assertAlmostEqual((rot[2] + theta + 180) % 360 - 180, 0.0, places=6)
        loc, _, _ = self.m.bl_to_ue_transform([1, 2, 3], self.m.rot_z(0))
        self.assertEqual(loc, [100.0, -200.0, 300.0])

    # ---- summary
    def test_summary_table(self):
        rows = [{"category": "static", "name": "/Game/A", "status": "imported", "cls": "StaticMesh", "note": "nanite"},
                {"category": "anim", "name": "/Game/B", "status": "FAILED", "cls": "", "note": "boom"},
                {"category": "anim", "name": "/Game/C", "status": "imported", "cls": "AnimSequence", "note": ""}]
        s = self.m.format_summary(rows)
        lines = s.splitlines()
        self.assertTrue(lines[0].startswith("Category"))
        self.assertTrue(set(lines[1].replace(" ", "")) == {"-"})
        self.assertIn("TOTAL 3: FAILED 1, imported 2", s)

    # ---- full dry runs against the mock
    def test_zz_main_dry_run_legacy_then_rerun(self):
        u = self.mock
        rows = self.m.main(self.root)
        imported = [r for r in rows if r["status"] == "imported"]
        self.assertEqual(len(imported), 94, [r for r in rows if r["status"] != "imported"])
        self.assertEqual([r for r in rows if r["status"] == "FAILED"], [])
        self.assertTrue(all(t == "FbxImportUI" for _, t in u.IMPORTS))
        self.assertEqual(u.CVARS["Interchange.FeatureFlags.Import.FBX"], "1")     # restored
        a = u.EAS.assets["/Game/TheDrop/Characters/Lena/Anims/A_Lena_Run"]
        self.assertEqual(a.skeleton._path, "/Game/TheDrop/Characters/Lena/SK_Lena_Skeleton")
        self.assertEqual(a.meta["TD_Loop"], "1")
        self.assertEqual(u.EAS.assets["/Game/TheDrop/Characters/Lena/Anims/A_Lena_ClipIn"].meta["TD_Loop"], "0")
        rl = u.EAS.assets["/Game/TheDrop/Environment/RopeLab/SM_TD_M0_RopeLab"]
        self.assertEqual(rl.body_setup.collision_trace_flag, "CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE")
        wall = u.EAS.assets["/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Wall_Solid"]
        self.assertTrue(wall.nanite_settings.enabled)
        hc = u.ACTS.levels["/Game/TheDrop/Maps/L_HalloranCourt"]
        lab = u.ACTS.levels["/Game/TheDrop/Maps/L_M0_RopeLab"]
        self.assertEqual(sum(1 for x in hc if x.label.startswith(("Building_", "Hanging_", "Debris_"))), 802)
        self.assertEqual(sum(1 for x in lab if x._class == "TargetPoint"), 30)
        self.assertEqual({x._class for x in lab}, {"DirectionalLight", "SkyLight", "SkyAtmosphere", "PlayerStart",
                                                   "TargetPoint", "StaticMeshActor"})
        n_hc, n_lab = len(hc), len(lab)
        # re-run: unchanged files are skipped, levels rebuilt without duplicates
        u.IMPORTS[:] = []
        rows2 = self.m.main(self.root)
        self.assertEqual(sum(1 for r in rows2 if r["status"] == "skipped"), 94)
        self.assertEqual(u.IMPORTS, [])
        self.assertEqual((len(u.ACTS.levels["/Game/TheDrop/Maps/L_HalloranCourt"]),
                          len(u.ACTS.levels["/Game/TheDrop/Maps/L_M0_RopeLab"])), (n_hc, n_lab))
        print("\n" + self.m.format_summary(rows2[-5:]))

    def test_zz_main_interchange_fallback(self):
        """CVar missing (legacy importer gone): Interchange pipeline options + rename of take-named anims."""
        u = build_mock()
        m = load_script(u)
        try:
            del u.CVARS["Interchange.FeatureFlags.Import.FBX"]
            u.INTERCHANGE_NAMES = True
            rows = m.main(self.root)
            self.assertEqual(sum(1 for r in rows if r["status"] == "imported"), 94,
                             [r for r in rows if r["status"] != "imported"][:5])
            self.assertTrue(all(t == "InterchangeGenericAssetsPipeline" for _, t in u.IMPORTS))
            self.assertIn("/Game/TheDrop/Characters/Eli/Anims/A_Eli_Swing", u.EAS.assets)
            self.assertTrue(any("INTERCHANGE" in msg for _, msg in u.LOG))
        finally:
            type(self).m = load_script(self.mock)


if __name__ == "__main__":
    unittest.main(verbosity=2)
