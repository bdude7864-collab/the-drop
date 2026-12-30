"""THE DROP - the broken door frame of mission 1.6: all that holds the second slab up. Origin on the floor in the middle of the opening; X through it, Y along it
(the high side at -Y), the head lies under the slab with its slope of 14 degrees. Uses the library of the home kit (vertex colour G = worn edges, UVs in metres).
  python3 td_frame.py <out.fbx>"""
import math, os, random, sys
for d in (os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), "/home/claude/work/rooms"):
    if os.path.exists(os.path.join(d, "td_home_lib.py")): sys.path.insert(0, d)
import bpy, bmesh
from mathutils import Matrix, Vector, noise
import td_home_lib as L
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rng = random.Random(16); p = L.P("SM_After_Frame", 3)
W, RAW = "MH_DoorPaint", "MH_WoodPine"
SLOPE = math.radians(14.0); HIGH = lambda y: 1.4665 - math.tan(SLOPE) * y          # the underside of the slab over this place

def board(c, s, m, X=None, bev=0.0022, worn=0.0, bow=0.0012, at=()):
    """A length of joinery, cut every 9 cm so that it can be a little out of true and its paint can go in patches. at: (point, radius, how much)."""
    fs = p.box(c, s, m, bev); ax = max(range(3), key=lambda k: s[k]); bm = p.bm
    no = Vector([1.0 if k == ax else 0.0 for k in range(3)]); n = max(1, int(s[ax] / 0.09)); fs = list(fs)
    def isle(fs):
        seen, st = set(), [v for f in fs for v in f.verts]
        while st:
            v = st.pop()
            if v in seen: continue
            seen.add(v); st += [e.other_vert(v) for e in v.link_edges]
        return seen
    for i in range(1, n):
        co = Vector(c); co[ax] += -s[ax] / 2 + s[ax] * i / n + rng.uniform(-0.01, 0.01)
        vs = isle(fs); fa = {f for v in vs for f in v.link_faces}; ed = {e for v in vs for e in v.link_edges}
        bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + list(fa), dist=1e-6, plane_co=co, plane_no=no)
        fs = list({f for v in isle([f for f in fa if f.is_valid]) for f in v.link_faces})
    vs = isle(fs); sd = rng.uniform(0, 90); side = [k for k in range(3) if k != ax]
    for v in vs:
        t = v.co[ax] * 1.7
        for k in side: v.co[k] += bow * 2.0 * noise.noise(Vector((t, sd + k * 9.0, 0.0)))
        g = worn + 0.55 * max(0.0, noise.noise(v.co * 7.0 + Vector((sd, 0, 0))) - 0.12)
        for q, r, k in at: g += k * max(0.0, 1.0 - (v.co - Vector(q)).length / r)
        for l in v.link_loops: o = l[p.col]; l[p.col] = (o[0], min(1.0, max(o[1] * 0.85, g)), o[2], 1.0)
    if X is not None: bmesh.ops.transform(bm, matrix=X, verts=list(vs))

def snapped(c, s, z, X, long=0.10, n=(3, 2), down=False):
    """Where a board broke: slivers of its raw inside, every one its own length."""
    for i in range(n[0]):
        for k in range(n[1]):
            a, b = s[0] / n[0], s[1] / n[1]; h = rng.uniform(0.25, 1.0) ** 1.6 * long + 0.012; sg = -1 if down else 1
            q = (c[0] - s[0] / 2 + a * (i + 0.5), c[1] - s[1] / 2 + b * (k + 0.5))
            p.box((0, 0, h / 2 - 0.004), (a * rng.uniform(0.7, 0.98), b * rng.uniform(0.7, 0.96), h), RAW, 0.0006, taper=rng.uniform(0.12, 0.5) if not down else 1.0,
                  mat=X @ L.T(q[0], q[1], z) @ L.rotx(rng.uniform(-5, 5)) @ L.roty(rng.uniform(-5, 5)) @ (Matrix.Rotation(math.pi, 4, "X") if down else Matrix.Identity(4)))

def nail(a, d, ln=0.04):
    a, d = Vector(a), Vector(d).normalized(); p.cyl(a, a + d * ln, 0.0013, "MH_Steel", 6); p.cyl(a + d * ln, a + d * (ln + 0.0012), 0.0032, "MH_Steel", 8)

def jamb(y, lean, stud, lock):
    s = 1 if y > 0 else -1; top = HIGH(y) - 0.030; X = L.T(0, y, 0) @ L.rotx(lean[0]) @ L.roty(lean[1]); body = top - 0.05
    board((0, 0, body / 2), (0.100, 0.024, body), W, X, at=(((0, 0, 0.06), 0.28, 0.75), ((0, -s * 0.012, 0.98), 0.17, 0.9 if lock else 0.2), ((0, 0, body), 0.12, 0.9)))
    snapped((0, 0), (0.098, 0.022), body, X, 0.062, (5, 2))
    board((0.018, -s * 0.0175, body * 0.49), (0.034, 0.011, body * 0.98), W, X, 0.0015, 0.05, at=(((0.018, 0, 0.98), 0.15, 0.6),))        # the stop
    for x, ln in ((-1, body * 0.985), (1, body * (0.62 if lock else 0.93))):                                                                    # its architraves; one has broken off half way
        board((x * 0.0570, s * 0.0225, ln / 2), (0.013, 0.056, ln), W, X, 0.0022, 0.03, at=(((x * 0.057, 0, 0.05), 0.25, 0.7), ((x * 0.057, 0, ln), 0.10, 1.0)))
        board((x * 0.0600, s * 0.0430, ln / 2), (0.019, 0.013, ln), W, X, 0.0045, 0.05)
        if ln < body * 0.9: snapped((x * 0.057, s * 0.0225), (0.012, 0.054), ln, X, 0.09, (1, 5))
    board((-0.004, s * 0.0385, stud / 2), (0.075, 0.046, stud), RAW, X, 0.0012, 0.0, 0.002)                                                   # the stud it was nailed to
    snapped((-0.004, s * 0.0385), (0.073, 0.044), stud, X, 0.13, (5, 3))
    for z in (0.22, 0.66, 1.08):
        if z < stud - 0.05: nail(X @ Vector((-0.02 + 0.03 * rng.random(), s * 0.0605, z)), X.to_3x3() @ Vector((0.1, s, 0.15)), 0.012 + 0.02 * rng.random())
    if lock:                                                                                                                                       # the strike, torn half out
        S = X @ L.T(-0.022, -s * 0.0135, 0.985) @ L.rotx(-s * 7.0)
        p.box((0, 0, 0), (0.024, 0.0016, 0.112), "MH_Brass", 0.0006, mat=S); p.box((0, -s * 0.0011, 0.004), (0.013, 0.0008, 0.034), "MH_BlackMetal", 0, mat=S)
        for z in (-0.045, 0.045): p.cyl((0, 0, z), (0, -s * 0.0016, z), 0.0034, "MH_Steel", 8, mat=S)
        snapped((-0.036, -s * 0.0128), (0.022, 0.003), 0.90, X, 0.16, (3, 1))
    else:
        for z, a in ((0.20, 0.0), (1.06, 24.0)):                                                                                                   # the hinges; the upper one hangs by a screw
            S = X @ L.T(-0.036, -s * 0.0132, z) @ L.roty(a)
            p.box((0, 0, 0), (0.030, 0.0018, 0.078), "MH_Steel", 0.0006, mat=S); p.cyl((-0.017, -s * 0.003, -0.039), (-0.017, -s * 0.003, 0.039), 0.0048, "MH_Steel", 10, mat=S, rim=0.001)
            for zz in (-0.028, 0.0, 0.028): p.cyl((0.003, 0, zz), (0.003, -s * 0.0017, zz), 0.0032, "MH_BlackMetal", 8, mat=S)
jamb(0.49, (0.9, 2.6), 0.98, False)
jamb(-0.49, (1.3, -1.8), 1.24, True)
# the head: it lies under the slab and hands the load down to both of them
X = L.T(0, 0.0, HIGH(0.0)) @ L.rotx(-14.0) @ L.rotz(1.6); T = L.T
board((0, -0.01, -0.0125), (0.100, 1.085, 0.024), W, X, at=(((0, 0.53, 0), 0.14, 1.0), ((0, -0.54, 0), 0.14, 1.0)))
Y = X @ Matrix.Rotation(-math.pi / 2, 4, "X"); snapped((0, 0.0125), (0.098, 0.022), 0.531, X @ L.T(0, 0, 0) @ Matrix.Rotation(-math.pi / 2, 4, "X"), 0.08, (5, 2))
board((0.018, -0.005, -0.030), (0.034, 0.93, 0.011), W, X, 0.0015, 0.05)
board((-0.0570, -0.02, -0.0095), (0.013, 1.02, 0.056), W, X, 0.0022, 0.03, at=(((-0.057, 0.4, 0), 0.2, 0.6),)); board((-0.0600, -0.02, 0.0110), (0.019, 1.02, 0.013), W, X, 0.0045, 0.05)
for y in (-0.36, -0.05, 0.30): nail(X @ Vector((0.050, y, -0.008)), X.to_3x3() @ Vector((1, 0.2 * rng.uniform(-1, 1), -0.2)), 0.02)      # its other architrave is gone, the pins are not
# ... it is on the floor
F = L.T(0.33, 0.10, 0.0068) @ L.rotz(9.0)
board((0, 0, 0), (0.056, 0.78, 0.013), W, F, 0.0022, 0.05, at=(((0, 0.38, 0), 0.12, 1.0), ((0, -0.38, 0), 0.12, 1.0)))
for y in (-0.27, 0.02, 0.29): nail(F @ Vector((0.004, y, 0.004)), F.to_3x3() @ Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1)), 0.024)
snapped((0, 0), (0.054, 0.012), 0.385, F @ Matrix.Rotation(-math.pi / 2, 4, "X"), 0.09, (5, 1))
# the threshold
board((0, 0, 0.0085), (0.108, 0.90, 0.017), "MH_WoodOak", None, 0.005, 0.12, at=(((-0.03, 0.0, 0.017), 0.34, 0.5),))
p.box((0.020, 0.0, 0.0185), (0.016, 0.86, 0.005), "MH_Alu", 0.0016)
p.cube_col((0, 0.505, 0.65), (0.13, 0.085, 1.30)); p.cube_col((0, -0.505, 0.77), (0.13, 0.085, 1.54)); p.cube_col((0, 0, 0.0085), (0.108, 0.90, 0.017))
ob = p.done(ao=24, ao_dist=0.30)
out = os.path.abspath(sys.argv[-1]); L.export(ob, out)
print("frame", L.tris(ob), "tris", [round(x, 3) for x in ob.dimensions], [m.name for m in ob.data.materials])
if "--save" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=out.replace(".fbx", ".blend"))
