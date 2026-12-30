# ==========================================================================
#  THE DROP  -  Graybridge Fire Department's RESCUE 1 (Blender 5.3): a custom-cab heavy rescue pumper, the vehicle of
#  mission 1.2 "The Edge". Eli builds his first two-point anchor on it, so its tow eyes, steps, rails and pump panel are
#  made to be looked at from 30 cm. An original design: no maker's name, badge or copied model.
#
#  Real proportions: 9.6 m over the bumper and tailboard, 2.5 m wide, 3.2 m over the light bar, wheelbase 5.6 m, 22.5-inch
#  wheels with duals at the back. Built the way they are: a flat-faced tilt cab in one shell with its four doors, a pump
#  house with the operator's panel on the left and preconnected hose lying across it, a body of roll-shutter compartments
#  (left 2 and right 1 stand open), hose bed, ladders on the right side, a tailboard, everything on two frame rails that
#  end in the four tow eyes.
#
#      blender -b --factory-startup -P blender/td_fire_engine.py -- [--stats] [--save] [--render <prefix>]
#      blender -b --factory-startup -P blender/td_fire_bake.py -- engine     bakes and exports it
#
#  Axes in metres: nose +X, left (driver's) side +Y, the origin on the ground under the middle of the vehicle.
#  Three meshes: SM_FireEngine, SM_FireEngine_Glass (translucent, so not Nanite) and SM_FireEngine_Mast (the light mast,
#  raised, its origin at its foot; MAST_AT is where it stands). ANCHORS are the four tow eyes.
#
#  NOT FOR THE MISSIONS YET. On 21 December 2026 the owner decided that the game is British, so this American engine stays in the
#  development level (L_Dev_FireEngine) only. The export in export/fire was baked before the helmets in its lockers became
#  British ones, so the script and the textures no longer match: a new "engine" bake (about six minutes) must come before any
#  new export. What the British appliance needs, worked out but not built:
#    Size     8.2 m long, 2.5 m wide, 3.2 m over the ladder, wheelbase 4.4 m: bumper face at x 4.10, front axle 2.75, rear axle
#             -1.65, back of the body -3.98, rear step -4.12. The wheels, tyres, lockers with their contents, hoses, suction, tools,
#             chocks, mast, surfaces and wear can all be kept; pump_panel can be turned to the back with a frame in front of side(1, 1.225).
#    Cab      from x 1.22 to 4.02 and z 0.98 to 2.80, all red, front corners of 24 cm radius; doors x 2.80 to 3.80 and 1.36 to 2.56 cut by
#             the wheel arch; one windscreen 2.18 m wide from z 1.61 to 2.52; a black grille with two blue lamps under it; right-hand
#             drive (the wheel at y -0.63); big black mirrors on both sides, a kerb mirror and a front mirror on the nearside.
#    Bumper   z 0.34 to 0.99, black plastic up to 0.66 and painted above it, wrapping round to the wheel arch with two steps let into
#             each side; headlamps at y 0.875; openings with hanging covers for the towing eyes, Anchor_FL and Anchor_FR at
#             (4.165, +-0.43, 0.52); the plate GR12 FRS in white between them, in yellow at the back; FIRE mirrored above it.
#    Body     x 1.10 to -3.98, z 0.52 to 2.50, four shutters a side; the band from z 1.30 to 1.56 in yellow and red blocks of 47 cm
#             between silver lines, over cab, posts and shutter slats; GRAYBRIDGE FIRE & RESCUE SERVICE above the shutters, crest() on the
#             front doors, RESCUE 1 on the crew doors, R1 on the cab roof; red and yellow chevrons round the pump locker.
#    Lamps    blue only (roof bar, grille, corners, body, rear beacons), amber hazards, white scene lights; no red or white flashers.
#    Roof     the 13.5 m ladder in three sections with its two stabilising poles on a gantry, a triple-extension ladder, hard suction.
#    To leave out: the bumper's hose tray, bell, siren and horns, the chrome, the side pump house, crosslays, deck gun and hose bed.
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
from td_fire_lib import (PI, TAU, Kit, Matrix, Vector, X, Y, Z, arc, bpy, circle, clip, fillet, front, inset, move, rear, rrect,  # noqa: E402
                         side, top, turn)

CAB_X1, CAB_X0, CAB_Y = 4.25, 1.00, 1.22      # the cab's face, its back wall, half its width
CAB_Z0, BELT, ROOF_Z, ROOF_R = 0.62, 1.45, 2.62, 0.10
RF, BOW, RAKE0 = 0.16, 0.035, 1.50            # the front corners' radius, the face's bow, where the windscreen's rake starts
FA, RA, WZ, TR = 2.50, -3.10, 0.535, 0.540    # axles, wheel centre height, tyre radius
FLOOR = 1.17
PUMP_X1, PUMP_X0 = 0.93, -0.25
BODY_X1, BODY_X0, BODY_Y = -0.28, -4.40, 1.25
BODY_Z0, BODY_Z1 = 0.52, 2.60
TAIL_X = -4.80
FRAME_Y = 0.43
STEER = 12.0                                  # degrees, front wheels turned a little to the left
MAST_AT = (1.28, 0.62, 2.93)
ANCHORS = {"Anchor_FL": (4.875, FRAME_Y, 0.425), "Anchor_FR": (4.875, -FRAME_Y, 0.425),
           "Anchor_RL": (-4.875, FRAME_Y, 0.425), "Anchor_RR": (-4.875, -FRAME_Y, 0.425)}
LENS = ("M_Fire_LensRed", "M_Fire_LensBlue", "M_Fire_LensWhite", "M_Fire_LensAmber", "M_Fire_LensHead", "M_Fire_LensTail",
        "M_Fire_LensWork", "M_Fire_LensScene", "M_Fire_LensMarker", "M_Fire_LensReverse")
RED, BLUE, WHITE, AMBER, HEAD, TAIL, WORK, SCENE, MARKER, REVERSE = LENS      # ATDEmergencyLights pulses the first four; the rest burn or do not


MESHES = ["SM_FireEngine", "SM_FireEngine_Glass", "SM_FireEngine_Mast"]
FBX = MESHES
SIZES = {"Body": 4096, "Metal": 4096, "Gear": 4096, "Wheel": 4096}
OFFSET = {"SM_FireEngine_Mast": MAST_AT}      # built round its own foot, baked and looked at where it stands
DROP = ("Hose", "Suction", "Undercoat", "BlackSteel")     # hidden faces of these are deleted: the inside of a hose load, blocks
TOGETHER = True                               # the whole vehicle stands there while each set bakes: parts shade each other


def P2(pts, r, n=5):
    """A closed 2D outline with its corners rounded."""
    return [(p.x, p.y) for p in fillet([(a, b, 0.0) for a, b in pts], r, n, True)]


# ------------------------------------------------------------------ the cab's surface
def rake(z):
    return 0.0 if z <= RAKE0 else 0.135 * (z - RAKE0) / 1.05


def front_x(y, z, off=0.0):
    hy, r = CAB_Y - off, max(RF - off, 0.01)
    x1 = CAB_X1 - rake(z) - off - BOW * (y / CAB_Y) ** 2
    d = abs(y) - (hy - r)
    return x1 if d <= 0 else x1 - r + math.sqrt(max(r * r - d * d, 0.0))


def cab_ring(z, ins=0.0):
    hy, rf, rb = CAB_Y - ins, max(RF - ins, 0.02), max(0.04 - ins, 0.01)
    x1, xb = CAB_X1 - rake(z) - ins, CAB_X0 + ins
    out = []
    def bowed(x, y):
        out.append((x - BOW * (y / CAB_Y) ** 2, y, z))
    for i in range(3):
        a = PI + PI / 2 * i / 2
        out.append((xb + rb + rb * math.cos(a), -hy + rb + rb * math.sin(a), z))
    for i in range(9):
        a = -PI / 2 + PI / 2 * i / 8
        bowed(x1 - rf + rf * math.cos(a), -hy + rf + rf * math.sin(a))
    for i in range(1, 12):
        bowed(x1, -(hy - rf) + 2 * (hy - rf) * i / 12)
    for i in range(9):
        a = PI / 2 * i / 8
        bowed(x1 - rf + rf * math.cos(a), hy - rf + rf * math.sin(a))
    for i in range(3):
        a = PI / 2 + PI / 2 * i / 2
        out.append((xb + rb + rb * math.cos(a), hy - rb + rb * math.sin(a), z))
    return out


def arch_cut(x_edge, z_low, r, sgn):
    """The arc where a door's lower corner clears the wheel arch: from the sill up to the door's edge x_edge."""
    a0 = math.asin((z_low - WZ) / r)
    a1 = math.acos((x_edge - FA) * sgn / r)
    return [(FA + sgn * r * math.cos(a0 + (a1 - a0) * i / 8), WZ + r * math.sin(a0 + (a1 - a0) * i / 8)) for i in range(9)]


DOOR_F = [(4.02, 0.66), (4.07, 0.71), (4.07, 2.48), (4.02, 2.53), (3.11, 2.53), (3.06, 2.48)] + arch_cut(3.06, 0.66, 0.71, 1)[::-1]
DOOR_R = arch_cut(1.94, 0.66, 0.71, -1) + [(1.94, 2.48), (1.89, 2.53), (1.15, 2.53), (1.10, 2.48), (1.10, 0.71), (1.15, 0.66)]
WIN_F = P2([(3.17, 1.68), (3.52, 1.68), (3.68, 1.53), (3.97, 1.53), (3.97, 2.42), (3.17, 2.42)], 0.06)
WIN_M = rrect(2.20, 1.68, 2.84, 2.42, 0.07)
WIN_R = rrect(1.20, 1.68, 1.84, 2.42, 0.07)
WIN_W = rrect(-1.075, 1.60, 1.075, 2.50, 0.09, 6)


def cab_shell(K):
    A = Kit()
    rings = [cab_ring(z) for z in (CAB_Z0, 1.05, RAKE0, 2.05, ROOF_Z)]
    for i in range(1, 7):
        t = PI / 2 * i / 6
        rings.append(cab_ring(ROOF_Z + ROOF_R * math.sin(t), ROOF_R * (1 - math.cos(t))))
    A.loft("p", rings)
    ob = L.solid(A)
    cut = []
    def c(fn):
        q = Kit()
        fn(q)
        s = L.solid(q)
        bm = L.bmesh.new()
        bm.from_mesh(s.data)
        L.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(s.data)
        bm.free()
        cut.append(s)
    c(lambda q: q.loft("p", [cab_ring(z, 0.045) for z in (FLOOR, RAKE0, 2.66)]))
    for w in (WIN_F, WIN_M, WIN_R):
        c(lambda q: q.loft("p", [[(x, y, z) for x, z in w] for y in (1.6, -1.6)]))
    c(lambda q: q.loft("p", [[(x, y, z) for y, z in WIN_W] for x in (3.6, 4.7)]))
    for s in (1, -1):
        c(lambda q: q.lathe("p", (FA, s * 0.70, WZ), (0, s, 0), [(0, 0), (0.62, 0), (0.62, 0.8), (0, 0.8)], 48))
        for d in (DOOR_F, DOOR_R):
            def groove(q, s=s, d=d):
                with q.at(side(s, CAB_Y + 0.04)):
                    lp = [(-s * x, z) for x, z in d]
                    lp = lp if L.area2(lp) > 0 else lp[::-1]
                    q.plate("p", lp, [inset(lp, 0.007)], t=0.053, b=0.0, back=True)
            c(groove)
    L.carve(ob, cut)
    me = ob.data
    bm = L.bmesh.new()
    bm.from_mesh(me)
    L.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    L.bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.4), verts=bm.verts, edges=bm.edges)
    L.bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, BELT), plane_no=(0, 0, 1))
    ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38) and max(v.co.z for v in e.verts) > CAB_Z0 + 0.001]
    L.bmesh.ops.bevel(bm, geom=ed, offset=0.0026, offset_type='OFFSET', segments=1, affect='EDGES', clamp_overlap=True, profile=0.5)
    bm.to_mesh(me)
    bm.free()
    def surf(p, n):
        if math.hypot(p.x - FA, p.z - WZ) < 0.6215 and abs(p.y) < 1.212:
            return "Undercoat"
        if p.z < CAB_Z0 + 0.002 and n.z < -0.9:
            return "Undercoat"
        if p.z > FLOOR - 0.01 and abs(p.y) < CAB_Y - 0.040 and CAB_X0 + 0.04 < p.x < front_x(p.y, p.z, 0.0) - 0.040 and p.z < 2.67:
            return "Trim"
        return "PaintWhite" if p.z > BELT else "PaintRed"
    mats = [surf(p.center, p.normal) for p in me.polygons]
    for inside in (False, True):
        ids = [i for i, m in enumerate(mats) if (m == "Trim") == inside]
        with K.use("Gear" if inside else "Body", 0.35 if inside else 1.0):
            K.add([v.co.copy() for v in me.vertices], [tuple(me.polygons[i].vertices) for i in ids], [mats[i] for i in ids])
    bpy.data.objects.remove(ob)


def lamp(K, w, h, lens, nx=4, ny=2, bezel="Chrome", d=0.012):
    """A surface-mounted warning light in the current frame: a bezel, a dark reflector and the LEDs' lenses."""
    K.plate(bezel, rrect(-w / 2 - 0.012, -h / 2 - 0.012, w / 2 + 0.012, h / 2 + 0.012, 0.012, 2), [rrect(-w / 2, -h / 2, w / 2, h / 2, 0.0)],
            t=d + 0.006, b=0.003, lift=d + 0.006)
    K.sheet("PlasticBlack", rrect(-w / 2, -h / 2, w / 2, h / 2), 0.003)
    cw, ch = w / nx, h / ny
    for i in range(nx):
        for j in range(ny):
            cx, cy = -w / 2 + (i + 0.5) * cw, -h / 2 + (j + 0.5) * ch
            a, b = cw * 0.44, ch * 0.44
            vs = [(cx - a, cy - b, 0.004), (cx + a, cy - b, 0.004), (cx + a, cy + b, 0.004), (cx - a, cy + b, 0.004),
                  (cx - a * 0.6, cy - b * 0.6, 0.010), (cx + a * 0.6, cy - b * 0.6, 0.010), (cx + a * 0.6, cy + b * 0.6, 0.010), (cx - a * 0.6, cy + b * 0.6, 0.010)]
            K.add(vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], lens)


def rail(K, a, b, out, r=0.016, mat="Rail", stub=0.07, flange="Chrome"):
    """A grab rail from a to b standing off along out, on two round feet."""
    a, b, o = Vector(a), Vector(b), Vector(out).normalized()
    K.tube(mat, [a, a + o * stub, b + o * stub, b], r, 10, bend=0.035, n=5, caps=False)
    for p in (a, b):
        K.lathe(flange, p, o, [(0.034, 0), (0.034, 0.004), (0.028, 0.009), (r, 0.011)], 14)
        t = o.orthogonal().normalized()
        for k in (0, 2.094, 4.189):
            q = Matrix.Rotation(k, 3, o) @ t
            K.bolt("Steel", p + q * 0.026 + o * 0.005, o, 0.0045, 0.0035)


def cab_details(K):
    pane = K.glass
    for s in (1, -1):
        lx = lambda x: -s * x
        M = side(s, CAB_Y)
        with K.at(M):
            with K.use("Metal"):
                for w in (WIN_F, WIN_M, WIN_R):
                    K.tube("Rubber", [(lx(x), z, 0.0) for x, z in inset(w, 0.002)], 0.011, 6, closed=True, sy=0.6)
                # paddle handles at the doors' rear edges: a dished plate, the paddle in it, a lock below
                for x in (3.165, 1.20):
                    with K.at(move(lx(x + 0.055), 1.33, 0.0)):
                        K.plate("Chrome", rrect(-0.075, -0.05, 0.075, 0.05, 0.02), [rrect(-0.06, -0.034, 0.06, 0.036, 0.012)], t=0.008, b=0.003, lift=0.008)
                        K.sheet("PlasticBlack", rrect(-0.06, -0.034, 0.06, 0.036, 0.012), 0.0012)
                        K.box("Chrome", (-0.052, -0.012, 0.010), (0.052, 0.030, 0.019), 0.004)
                        K.lathe("Chrome", (0.0, -0.07, 0), Z, [(0.013, 0), (0.012, 0.004), (0, 0.004)], 10)
                rail(K, (lx(2.97), 1.26, 0), (lx(2.97), 2.20, 0), Z)
                rail(K, (lx(2.05), 1.26, 0), (lx(2.05), 2.20, 0), Z)
                # hinges on the doors' front edges
                for x in (4.085, 1.957):
                    for z in (0.95 if x > 3 else 1.02, 1.50, 2.30):
                        K.cyl("Stainless", (lx(x), z - 0.05, 0.004), (lx(x), z + 0.05, 0.004), 0.009, 8, 0.002)
            # reflective stripe with its gold edges, the department's name on the doors, the company on the panel between
            for x0, x1 in ((3.075, 4.06), (1.11, 1.925)):
                K.sheet("ReflWhite", rrect(lx(x0), 1.075, lx(x1), 1.185), 0.0006)
                for z in (1.062, 1.193):
                    K.sheet("GoldLeaf", rrect(lx(x0), z, lx(x1), z + 0.006), 0.0006)
            with K.use(td=1.7):
                with K.at(move(lx(3.60), 1.375, 0)):
                    K.text("GoldLeaf", "GRAYBRIDGE", 0.074, squeeze=1.15, space=1.12)
                with K.at(move(lx(3.60), 1.262, 0)):
                    K.text("GoldLeaf", "FIRE DEPARTMENT", 0.044, squeeze=1.15, space=1.16, res=2)
                with K.at(move(lx(2.51), 1.345, 0)):
                    K.text("GoldLeaf", "RESCUE 1", 0.125, squeeze=1.12, space=1.08)
            K.sheet("GoldLeaf", rrect(lx(1.03), BELT - 0.004, lx(4.05), BELT + 0.004), 0.0005)
            with K.use("Metal"):
                for x, col in ((3.62, RED if s > 0 else BLUE), (1.52, RED if s > 0 else BLUE)):
                    with K.at(move(lx(x), 2.575 - 0.0, 0)):
                        lamp(K, 0.17, 0.058, col, 5, 2, d=0.010)
        # the wheel arch's polished trim
        with K.use("Metal"):
            K.lathe("Stainless", (FA, s * (CAB_Y - 0.012), WZ), (0, s, 0), [(0.690, 0.0), (0.688, 0.022), (0.676, 0.028), (0.630, 0.026), (0.615, 0.018), (0.612, -0.02)][::-1],
                    40, 187.0 if s > 0 else 7.0, 353.0 if s > 0 else 173.0, ref=X)
        # glass, 14 mm in from the skin
        for w in (WIN_F, WIN_M, WIN_R):
            with pane.at(side(s, CAB_Y - 0.014)):
                pane.sheet("M_Fire_Glass", [(lx(x), z) for x, z in w] if w is not WIN_F else [(lx(3.17), 1.53), (lx(3.97), 1.53), (lx(3.97), 2.42), (lx(3.17), 2.42)])
    # the windscreen follows the face's bow
    ys = [-1.10 + 2.20 * i / 20 for i in range(21)]
    zs = [1.585 + 0.93 * i / 6 for i in range(7)]
    vs = [(front_x(y, z, 0.014), y, z) for z in zs for y in ys]
    pane.add(vs, [(j * 21 + i, j * 21 + i + 1, (j + 1) * 21 + i + 1, (j + 1) * 21 + i) for j in range(6) for i in range(20)], "M_Fire_Glass")
    with K.use("Metal"):
        K.tube("Rubber", [(front_x(y, z) + 0.001, y, z) for y, z in inset(WIN_W, 0.004)], 0.013, 6, closed=True)


def cab_front(K):
    with K.use("Metal", 1.25):
        x0 = front_x(0.0, 1.1)
        # the grille: a stainless surround, dark mesh behind chromed bars, the company number on a plate
        with K.at(front(x0)):
            K.plate("Chrome", rrect(-0.50, 0.88, 0.50, 1.38, 0.06, 6), [rrect(-0.452, 0.928, 0.452, 1.332, 0.035, 5)], t=0.055, b=0.006, lift=0.048)
            K.sheet("Mesh", rrect(-0.46, 0.92, 0.46, 1.34), 0.002)
            for i in range(9):
                z = 0.958 + i * 0.0435
                K.box("Chrome", (-0.455, z - 0.011, 0.012), (0.455, z + 0.011, 0.036), 0.005)
            for y in (-0.24, 0.24):
                K.box("PlasticBlack", (y - 0.006, 0.925, 0.006), (y + 0.006, 1.335, 0.014), 0.0)
            K.lathe("Chrome", (0, 1.13, 0.030), Z, [(0.105, 0), (0.105, 0.012), (0.097, 0.018), (0.090, 0.014)], 40)
            K.lathe("PaintRed", (0, 1.13, 0.030), Z, [(0.090, 0.0135), (0, 0.0135)], 40)
            with K.at(move(0, 1.13, 0.0435)):
                K.text("GoldLeaf", "1", 0.082)
                with K.at(move(0, 0.0655, 0)):
                    K.text("GoldLeaf", "GRAYBRIDGE", 0.0155, font="Carlito-Bold.ttf", arc_r=0.066, space=1.35, res=1)
                with K.at(turn(180), move(0, 0.0655, 0)):
                    K.text("GoldLeaf", "F I R E   D E P T", 0.0120, font="Carlito-Bold.ttf", arc_r=0.066, space=1.2, res=1)
        # headlight clusters: a chromed housing with four windows, following the face's bow
        for s in (1, -1):
            y = s * 0.80
            with K.at(front(front_x(y, 1.13) - 0.004, y, 1.13), turn(-2.3 * s, 'Y')):
                cells = []
                for i in (0, 1):
                    cx = (-0.121 if i == 0 else 0.121)
                    cells += [(cx, 0.092, 0.198, 0.105), (cx, -0.058, 0.198, 0.150)]
                K.plate("Chrome", rrect(-0.262, -0.185, 0.262, 0.185, 0.05, 6), [rrect(c[0] - c[2] / 2, c[1] - c[3] / 2, c[0] + c[2] / 2, c[1] + c[3] / 2, 0.02) for c in cells],
                        t=0.062, b=0.008, lift=0.056)
                K.sheet("PlasticBlack", rrect(-0.25, -0.17, 0.25, 0.17), 0.006)
                for k, (cx, cy, w, h) in enumerate(cells):
                    outer = (cx * s > 0)
                    if cy > 0:                                   # above: the turn signal outboard, a warning light inboard
                        with K.at(move(cx, cy, 0.012)):
                            lamp(K, w - 0.03, h - 0.03, AMBER if outer else (RED if s > 0 else BLUE), 5, 3, bezel="PlasticBlack", d=0.006)
                    else:                                        # below: two sealed LED units
                        with K.at(move(cx, cy, 0.0)):
                            K.lathe("Chrome", (0, 0, 0.008), Z, [(0.071, 0.034), (0.066, 0.034), (0.052, 0.010), (0, 0.004)], 24)
                            for lx_, ly_, lr in ((0, 0.021, 0.030), (-0.030, -0.029, 0.021), (0.030, -0.029, 0.021)):
                                K.lathe("Chrome", (lx_, ly_, 0.012), Z, [(lr + 0.0045, 0.0), (lr + 0.0045, 0.014), (lr + 0.0015, 0.017), (lr, 0.012)], 20)
                                K.lathe(HEAD, (lx_, ly_, 0.012), Z, [(lr, 0.010), (lr * 0.78, 0.0155), (lr * 0.40, 0.0185), (0, 0.0195)], 20)
                            K.box("PlasticBlack", (-0.066, -0.006, 0.012), (0.066, 0.0, 0.034), 0.0015)
        # wipers parked along the foot of the windscreen
        for s in (1, -1):
            py, pz = s * 0.62, 1.565
            def on(y, z, out):
                return Vector((front_x(y, z) + out, y, z))
            K.lathe("PlasticBlack", on(py, pz, -0.004), X, [(0.026, 0), (0.026, 0.022), (0.018, 0.030), (0, 0.030)], 14)
            tip = on(s * 0.18, 1.690, 0.012)
            K.tube("PlasticBlack", [on(py, pz, 0.028), on(s * 0.40, 1.625, 0.030), tip], 0.0075, 6)
            K.tube("PlasticBlack", [on(py - s * 0.03, pz + 0.035, 0.022), on(s * 0.40, 1.655, 0.026), tip + Vector((0, 0, 0.012))], 0.005, 5)
            K.sweep("Rubber", [on(s * v, 1.655 + 0.035 * (1 - abs(v - 0.2) / 0.55), 0.004) for v in (-0.14, 0.0, 0.2, 0.4, 0.52)],
                    [(-0.004, 0.012), (-0.009, -0.002), (0.009, -0.002), (0.004, 0.012)][::-1])
            rail(K, on(s * 0.50, 1.505, 0), on(s * 0.86, 1.505, 0), X, 0.012, stub=0.055)
        # washer jets, and the clearance lights over the windscreen
        for y in (0.98, 0.17, 0.0, -0.17, -0.98):
            with K.at(front(front_x(y, 2.562), y, 2.562), turn(-7.0, 'X')):
                lamp(K, 0.075, 0.020, MARKER, 4, 1, bezel="PlasticBlack", d=0.006)
        with K.at(front(front_x(0.0, 1.475), 0.0, 1.418)):
            pass
    with K.use("Body", 1.6), K.at(front(front_x(0, 1.42) + 0.0005, 0.0, 1.5265)):
        K.text("ReflRed", "RESCUE 1", 0.075, squeeze=1.12, space=1.1)


def bumper(K):
    z0 = 0.63
    with K.use("Metal", 1.35):
        prof = [(-0.15, -0.045), (0.15, -0.045), (0.15, -0.012), (0.146, -0.003), (0.137, 0.0), (0.068, 0.0), (0.061, -0.008), (0.047, -0.008), (0.040, 0.0),
                (-0.040, 0.0), (-0.047, -0.008), (-0.061, -0.008), (-0.068, 0.0), (-0.137, 0.0), (-0.146, -0.003), (-0.15, -0.012)]
        path = [(3.98, -1.245, z0), (4.60, -1.245, z0), (4.80, -1.245, z0), (4.80, -1.05, z0), (4.80, 0.0, z0), (4.80, 1.05, z0), (4.80, 1.245, z0), (4.60, 1.245, z0), (3.98, 1.245, z0)]
        path = [Vector(path[0])] + fillet([path[0], (4.80, -1.245, z0), (4.80, 1.245, z0), path[-1]], 0.19, 9)[1:-1] + [Vector(path[-1])]
        K.sweep("Chrome", path, prof, up=(0, 0, 1))
        # the deck on it, with the hose tray let in
        out = [(4.235, -1.215), (4.60, -1.215)] + [(4.60 + 0.165 * math.sin(a), -1.05 - 0.165 * math.cos(a)) for a in [PI / 2 * i / 6 for i in range(1, 7)]]
        out += [(x, -y) for x, y in out[::-1]]
        with K.at(top(0.784)):
            K.plate("Tread", out, [rrect(4.36, -0.39, 4.70, 0.39, 0.02)], t=0.006, b=0.0015)
            for x, y in [(4.27, y) for y in (-1.15, -0.8, -0.45, 0.45, 0.8, 1.15)] + [(4.74, y) for y in (-0.95, -0.55, 0.0, 0.55, 0.95)]:
                K.bolt("Steel", (x, y, 0), Z, 0.008, 0.004)
        with K.at(top(0.780)):
            recess(K, "Alu", 4.36, -0.39, 4.70, 0.39, 0.24)
        for y in (-1.0, -0.43, 0.43, 1.0):                      # brackets back to the frame
            K.box("BlackSteel", (4.24, y - 0.02, 0.52), (4.755, y + 0.02, 0.74), 0.003)
        # flush in the face: the electronic siren's speaker, two warning lights at the corners
        with K.at(front(4.8005, 0.62, z0)):
            K.plate("Chrome", rrect(-0.095, -0.085, 0.095, 0.085, 0.02), [rrect(-0.078, -0.068, 0.078, 0.068, 0.012)], t=0.010, b=0.003, lift=0.010)
            K.sheet("PlasticBlack", rrect(-0.08, -0.07, 0.08, 0.07), 0.0015)
            for i in range(7):
                K.box("PlasticBlack", (-0.078, -0.060 + i * 0.020 - 0.004, 0.001), (0.078, -0.060 + i * 0.020 + 0.004, 0.008), 0.0015)
        for y, c in ((0.95, RED), (-0.95, BLUE)):
            with K.at(front(4.8005, y, z0)):
                lamp(K, 0.15, 0.062, c, 5, 2, d=0.010)
        # the mechanical siren: a chromed bullet on a pedestal
        with K.at(frame_x(4.33, 0.80, 0.925)):
            K.lathe("Chrome", (0, 0, 0), Z, [(0, -0.07), (0.05, -0.058), (0.088, -0.025), (0.103, 0.03), (0.105, 0.17), (0.122, 0.19), (0.130, 0.20), (0.130, 0.245), (0.120, 0.258), (0.108, 0.250), (0.104, 0.215)], 32)
            K.lathe("PlasticBlack", (0, 0, 0), Z, [(0.105, 0.216), (0, 0.216)], 32)
            K.lathe("Chrome", (0, 0, 0), Z, [(0.036, 0.215), (0.034, 0.250), (0.020, 0.262), (0, 0.265)], 20)
            for i in range(12):
                with K.at(turn(30 * i)):
                    K.box("Chrome", (0.030, -0.004, 0.226), (0.110, 0.004, 0.246), 0.0015)
        K.cyl("Chrome", (4.43, 0.80, 0.784), (4.43, 0.80, 0.84), 0.045, 18, 0.004)
        K.lathe("Chrome", (4.43, 0.80, 0.784), Z, [(0.075, 0), (0.075, 0.008), (0.06, 0.014), (0.045, 0.018)], 20)
        # a pair of air horns
        for k, y in enumerate((-0.68, -0.90)):
            Lh = 0.42 - 0.07 * k
            K.lathe("Chrome", (4.33, y, 0.900), X, [(0, -0.030), (0.030, -0.028), (0.043, -0.012), (0.043, 0.016), (0.022, 0.030), (0.018, 0.06), (0.021, Lh * 0.45), (0.029, Lh * 0.7), (0.045, Lh * 0.88), (0.080, Lh), (0.082, Lh + 0.004), (0.078, Lh + 0.004), (0.042, Lh * 0.88), (0.024, Lh * 0.7), (0, Lh * 0.6)], 24)
            for x in (4.36, 4.33 + Lh * 0.72):
                K.box("Chrome", (x - 0.012, y - 0.016, 0.784), (x + 0.012, y + 0.016, 0.885), 0.003)
    # the trash line in the tray: flat-folded hose, its nozzle on top, two straps over it
    with K.use("Gear", 1.1):
        h = 0.0
        for i in range(4):
            with K.at(frame_y(4.405 + 0.083 * i, -0.355, 0.548)):
                h = K.hose("HoseRed", 0.71, 0.076, 14, 0.0135, seed=i)
        # the working end thrown in on top of the load: a loose S of hose to its nozzle
        z = 0.548 + h + 0.006
        path = fillet([(4.40, -0.33, z), (4.62, -0.29, z), (4.64, -0.16, z + 0.012), (4.43, -0.10, z + 0.014), (4.42, 0.10, z + 0.013), (4.60, 0.15, z + 0.014), (4.63, 0.27, z + 0.004), (4.50, 0.32, z), (4.42, 0.25, z + 0.012), (4.50, 0.10, z + 0.028)], 0.055, 5)
        K.sweep("HoseRed", path, [(0.0065 * math.cos(TAU * i / 8), 0.037 * math.sin(TAU * i / 8)) for i in range(8)], up=(0, 0, 1))
        nozzle(K, Matrix.Translation((4.505, 0.06, z + 0.052)) @ turn(-98))
        for y in (-0.24, 0.24):
            K.sweep("WebBlack", [(4.352, y, 0.785), (4.37, y, 0.79), (4.45, y, 0.80 - 0.02), (4.61, y, 0.80 - 0.02), (4.69, y, 0.79), (4.708, y, 0.785)],
                    [(-0.025, -0.0015), (0.025, -0.0015), (0.025, 0.0015), (-0.025, 0.0015)], up=(0, 1, 0))
            with K.use("Metal"):
                K.cbox("Steel", (4.53, y, 0.7845), (0.05, 0.062, 0.006), 0.002)


def frame_x(x, y, z):
    """Local z runs forward (+X)."""
    return L.frame((x, y, z), Y, Z, X)


def frame_y(x, y, z):
    """Local x runs along +Y, z stays up."""
    return L.frame((x, y, z), Y, -X, Z)


def recess(K, mat, x0, y0, x1, y1, d, back=None):
    """The inside of a box let into the current plane: five faces looking in."""
    vs = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, -d), (x1, y0, -d), (x1, y1, -d), (x0, y1, -d)]
    K.add(vs, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [back or mat] + [mat] * 4)


def nozzle(K, M):
    """A fog nozzle with a pistol grip, along local x."""
    with K.use("Gear", 1.4), K.at(M):
        K.lathe("AluRed", (0, 0, 0), X, [(0, -0.03), (0.026, -0.03), (0.030, -0.02), (0.030, 0.02), (0.022, 0.03), (0.022, 0.09), (0.034, 0.10), (0.036, 0.15)], 18)
        K.lathe("Rubber", (0, 0, 0), X, [(0.036, 0.15), (0.043, 0.155), (0.044, 0.20), (0.040, 0.21), (0.028, 0.205), (0.024, 0.18), (0, 0.18)], 18)
        K.box("PlasticBlack", (0.03, -0.012, -0.12), (0.065, 0.012, -0.015), 0.005)
        K.tube("PlasticBlack", [(0.05, -0.034, 0.0), (0.02, -0.036, 0.05), (0.02, 0.036, 0.05), (0.05, 0.034, 0.0)], 0.006, 6, bend=0.015)


def slab(K, mat, loop, holes, t, b=0.004):
    """A thick plate in the current frame, chamfered on both faces and centred on z = 0."""
    with K.at(move(0, 0, t / 2)):
        K.plate(mat, loop, holes, t=t / 2, b=b)
    with K.at(move(0, 0, -t / 2), turn(180, 'Y')):
        K.plate(mat, [(-x, y) for x, y in loop], [[(-x, y) for x, y in h] for h in holes], t=t / 2, b=b)


def tow_eyes(K):
    """The four tow eyes: 28 mm plate bolted through the frame rails, running out under the bumper and the tailboard."""
    with K.use("Metal", 2.4):
        for name, (x, y, z) in ANCHORS.items():
            f = 1 if x > 0 else -1
            ex, ez, R = x, z, 0.066
            if f > 0:
                loop = [(ex - 0.62, ez + 0.20), (ex - 0.62, ez + 0.035), (ex - 0.30, ez - 0.045), (ex - 0.06, ez - 0.066)]
                tail = [(ex - 0.02, ez + 0.066), (ex - 0.16, ez + 0.075), (ex - 0.30, ez + 0.20)]
            else:                                             # behind, it stays under the tailboard till it reaches the frame
                loop = [(ex + 0.86, ez + 0.24), (ex + 0.86, ez + 0.06), (ex + 0.46, ez - 0.045), (ex + 0.06, ez - 0.066)]
                tail = [(ex + 0.02, ez + 0.066), (ex + 0.16, ez + 0.074), (ex + 0.50, ez + 0.076), (ex + 0.58, ez + 0.24)]
            loop += [(ex + f * R * math.sin(a), ez - R * math.cos(a)) for a in [PI * i / 20 for i in range(1, 20)]] + tail
            lp = [(-px, pz) for px, pz in loop]                     # side(+1) frame: local x is -X
            with K.at(side(1, y)):
                slab(K, "SteelWorn", lp, [circle(-ex, ez, 0.034, 40)], 0.028, 0.005)
                # a rubbed collar round the hole, both faces
                for q in (1, -1):
                    K.lathe("SteelBright", (-ex, ez, q * 0.0140), (0, 0, q), [(0.047, 0.0), (0.045, 0.0022), (0.036, 0.0022), (0.034, -0.002)], 40)
                for dx, dz in ((0.40, 0.155), (0.50, 0.155), (0.40, 0.085), (0.50, 0.085)) if f > 0 else ((0.64, 0.19), (0.76, 0.19), (0.68, 0.10), (0.78, 0.12), (0.30, 0.02), (0.38, 0.02)):
                    for q in (1, -1):
                        K.bolt("Steel", (-(ex - f * dx), ez + dz, q * 0.014), (0, 0, q), 0.015, 0.012)
                        K.lathe("Steel", (-(ex - f * dx), ez + dz, q * 0.014), (0, 0, q), [(0.021, 0), (0.021, 0.003), (0.015, 0.003)], 14)


def mirrors(K):
    with K.use("Metal"):
        for s in (1, -1):
            for z in (2.36, 1.66):
                K.tube("Rail", [(4.02, s * (CAB_Y - 0.01), z), (4.10, s * 1.40, z), (4.23, s * 1.47, z)], 0.012, 8, bend=0.05)
                with K.at(side(s, CAB_Y - 0.002)):
                    K.plate("Chrome", rrect(-s * 4.02 - 0.035, z - 0.045, -s * 4.02 + 0.035, z + 0.045, 0.012), t=0.008, b=0.003, lift=0.010)
            K.tube("Rail", [(4.23, s * 1.47, 1.60), (4.23, s * 1.47, 2.42)], 0.012, 8)
            with K.at(move(4.235, s * 1.565, 0), turn(-s * 9)):
                K.cbox("PlasticBlack", (0, 0, 2.125), (0.085, 0.225, 0.47), 0.022)
                K.cbox("PlasticBlack", (0, 0, 1.750), (0.085, 0.225, 0.215), 0.022)
                for z, h in ((2.125, 0.42), (1.750, 0.170)):
                    with K.at(rear(-0.0432, 0, z)):
                        K.plate("MirrorGlass", rrect(-0.093, -h / 2, 0.093, h / 2, 0.016), t=0.003, b=0.0015, lift=0.0)
            # a marker light on the head's back
            with K.at(move(4.235, s * 1.565, 0), turn(-s * 9), front(0.0425, 0, 2.20)):
                lamp(K, 0.075, 0.022, MARKER, 4, 1, bezel="PlasticBlack", d=0.005)


def roof(K):
    # the raised rear roof
    with K.use("Body", 0.6):
        rings = []
        for z, ins, xf in ((2.665, 0.0, 2.895), (2.86, 0.0, 2.74), (2.895, 0.010, 2.71), (2.92, 0.032, 2.675), (2.932, 0.062, 2.64)):
            lp = P2([(1.035 + ins, -1.10 + ins), (xf, -1.10 + ins), (xf, 1.10 - ins), (1.035 + ins, 1.10 - ins)], 0.10, 5)
            rings.append([(x, y, z) for x, y in lp])
        K.loft("PaintWhite", rings, caps=(False, True))
        with K.at(L.frame((3.16, 0.0, ROOF_Z + ROOF_R + 0.0006), -Y, X, Z)):
            K.text("PlasticBlack", "RESCUE 1", 0.30, edge=False, z=0.0, res=4, space=1.06, squeeze=1.1)
    with K.use("Metal", 0.9):
        # the light bar: an aluminium base on four feet, modules round it, red on the driver's side, blue on the other
        x0, x1, zb = 3.70, 3.98, 2.752
        for y in (-0.74, -0.25, 0.25, 0.74):
            K.box("Stainless", (x0 + 0.05, y - 0.03, 2.712), (x1 - 0.05, y + 0.03, zb + 0.002), 0.003)
        lp = [(x0, -0.80), (x0 + 0.07, -0.965), (x1 - 0.07, -0.965), (x1, -0.80), (x1, 0.80), (x1 - 0.07, 0.965), (x0 + 0.07, 0.965), (x0, 0.80)]
        with K.at(top(zb + 0.026)):
            K.plate("Alu", lp, t=0.026, b=0.004, back=True)
        ins_ = inset(lp, 0.016)
        K.loft("PlasticBlack", [[(x, y, z) for x, y in ins_] for z in (zb + 0.026, zb + 0.108)], caps=(False, False))
        with K.at(top(zb + 0.122)):
            K.plate("PlasticBlack", inset(lp, 0.004), t=0.014, b=0.006, back=True)
        cols = [RED, RED, WHITE, RED, RED, BLUE, BLUE, WHITE, BLUE, BLUE]
        for i, c in enumerate(cols):
            y = 0.72 - i * 0.16
            with K.at(front(x1 - 0.0155, y, zb + 0.067)):
                lamp(K, 0.138, 0.056, c, 6, 2, bezel="PlasticBlack", d=0.004)
            if i not in (4, 5):
                with K.at(rear(x0 + 0.0155, y, zb + 0.067)):
                    lamp(K, 0.138, 0.056, AMBER if c == WHITE else c, 6, 2, bezel="PlasticBlack", d=0.004)
        for s in (1, -1):
            c = RED if s > 0 else BLUE
            with K.at(side(s, 0.949, (x0 + x1) / 2, zb + 0.067)):
                lamp(K, 0.115, 0.056, c, 5, 2, bezel="PlasticBlack", d=0.004)
            for f in (1, -1):
                d = Vector((0.165, 0.07 * 1.0, 0)).normalized()
                xc = (x1 - 0.035 - 0.011) if f > 0 else (x0 + 0.035 + 0.011)
                n = Vector((f * d.x, s * d.y, 0))
                with K.at(L.frame((xc, s * (0.8825 - 0.006), zb + 0.067), Z.cross(n), Z, n)):
                    lamp(K, 0.125, 0.056, c, 5, 2, bezel="PlasticBlack", d=0.004)
        # scene lights along the raised roof's sides, and the roof's air conditioner
        for s in (1, -1):
            for x in (1.45, 2.20):
                with K.at(side(s, 1.099, x, 2.800)):
                    K.box("PlasticBlack", (-0.27, -0.052, 0.0), (0.27, 0.052, 0.022), 0.006)
                    with K.at(move(0, 0, 0.018)):
                        lamp(K, 0.48, 0.062, SCENE, 14, 2, bezel="Alu", d=0.006)
        K.box("PaintWhite", (1.72, -0.42, 2.93), (2.42, 0.42, 3.055), 0.025)
        for i in range(7):
            K.box("PlasticBlack", (2.418, -0.34 + i * 0.113 - 0.040, 2.965), (2.424, -0.34 + i * 0.113 + 0.040, 3.025), 0.001)
        for x, y, h in ((1.15, -0.85, 0.52), (1.15, -0.30, 0.42), (1.50, -0.70, 0.075)):
            K.lathe("PlasticBlack", (x, y, 2.931), Z, [(0.028, 0), (0.026, 0.018), (0.010, 0.030), (0.0035 if h > 0.1 else 0.03, 0.045), (0.0025 if h > 0.1 else 0.024, h), (0, h)], 10)


def seat(K, x, y, face=1, z=1.36):
    """An air-ride seat with a pocket for a breathing set in its back."""
    with K.use("Gear", 0.6), K.at(move(x, y, z), turn(0 if face > 0 else 180)):
        K.box("PlasticBlack", (-0.18, -0.20, -0.19), (0.18, 0.20, -0.02), 0.01)
        K.box("Vinyl", (-0.24, -0.25, -0.02), (0.26, 0.25, 0.10), 0.035)
        with K.at(move(-0.20, 0, 0.08), turn(-8, 'Y')):
            for s in (-1, 1):
                K.box("Vinyl", (-0.10, s * 0.25, 0.0), (0.05, s * 0.115, 0.62), 0.03)
            K.box("Vinyl", (-0.10, -0.13, 0.0), (0.02, 0.13, 0.20), 0.03)
            K.box("Vinyl", (-0.09, -0.15, 0.64), (0.045, 0.15, 0.82), 0.035)
            K.lathe("Bottle", (-0.02, 0, 0.16), Z, [(0, -0.02), (0.05, -0.01), (0.075, 0.03), (0.075, 0.40), (0.05, 0.45), (0.018, 0.46), (0.018, 0.50), (0, 0.50)], 14)
        K.sweep("WebRed", [(-0.14, 0.20, 0.70), (-0.08, 0.16, 0.55), (0.03, 0.0, 0.25), (0.08, -0.22, 0.12)], [(-0.024, -0.002), (0.024, -0.002), (0.024, 0.002), (-0.024, 0.002)], up=(0, 0.6, 1))


def interior(K):
    with K.use("Gear", 0.5):
        K.box("Trim", (2.55, -0.40, FLOOR - 0.01), (3.98, 0.40, 1.60), 0.05)                          # the engine tunnel
        K.box("PlasticBlack", (3.80, -1.165, 1.28), (4.12, 1.165, 1.555), 0.05)                      # the dash
        K.box("PlasticBlack", (3.72, 0.36, 1.48), (4.00, 0.90, 1.665), 0.045)                       # the driver's binnacle
        with K.at(rear(3.7195, 0.63, 1.575), turn(-12, 'X')):
            for x, r in ((-0.15, 0.05), (0.0, 0.065), (0.15, 0.05)):
                K.lathe("Chrome", (x, 0, 0.0), Z, [(r, 0), (r, 0.006), (r - 0.006, 0.008), (r - 0.008, 0.003)], 18)
                K.lathe("DialBlack", (x, 0, 0.0), Z, [(r - 0.008, 0.003), (0, 0.003)], 18)
        ctr, ax = Vector((3.60, 0.63, 1.70)), Vector((-0.62, 0, 0.78)).normalized()
        u = ax.cross(Y).normalized()
        K.tube("Vinyl", [ctr + (u * math.cos(TAU * i / 28) + Y * math.sin(TAU * i / 28)) * 0.225 for i in range(28)], 0.015, 7, closed=True)
        for a in (0.4, PI - 0.4, PI * 1.5):
            K.tube("PlasticBlack", [ctr - ax * 0.03, ctr + (Y * math.cos(a) + u * math.sin(a)) * 0.22], 0.012, 6, sy=0.6)
        K.lathe("PlasticBlack", ctr - ax * 0.05, ax, [(0.05, 0), (0.06, 0.02), (0.045, 0.045), (0, 0.05)], 16)
        K.cyl("PlasticBlack", ctr - ax * 0.05, ctr - ax * 0.40, 0.035, 10)
        K.box("PlasticBlack", (3.50, -0.16, 1.60), (3.80, 0.16, 1.66), 0.02)                         # radio and siren heads, the terminal
        with K.at(move(3.72, -0.05, 1.79), turn(-20, 'Z'), turn(-14, 'Y')):
            K.box("PlasticBlack", (-0.02, -0.15, -0.11), (0.02, 0.15, 0.11), 0.008)
            with K.at(rear(-0.0202, 0, 0)):
                K.sheet("Screen", rrect(-0.135, -0.092, 0.135, 0.095), 0.0004)
        K.cyl("PlasticBlack", (3.72, -0.05, 1.62), (3.72, -0.05, 1.72), 0.018, 8)
        for i in range(6):
            K.box("PlasticBlack", (3.795, -0.95 + i * 0.09, 1.42), (3.80, -0.95 + i * 0.09 + 0.07, 1.50), 0.002)
    seat(K, 3.28, 0.66)
    seat(K, 3.28, -0.66)
    seat(K, 2.42, 0.76, -1)
    seat(K, 2.42, -0.76, -1)
    for y in (-0.72, 0.0, 0.72):
        seat(K, 1.30, y)
    with K.use("Gear", 0.6):
        helmet(K, move(3.30, -0.62, 1.505), "HelmetRed", "4", 32)
        helmet(K, move(1.36, 0.02, 1.505), "HelmetYellow", "7", 32)
        K.tube("Rail", [(1.5, 0.55, 2.60), (3.3, 0.55, 2.60)], 0.014, 7)
        K.tube("Rail", [(1.5, -0.55, 2.60), (3.3, -0.55, 2.60)], 0.014, 7)
        with K.at(frame_down(2.4, 0.0, 2.655)):
            K.box("PlasticBlack", (-0.16, -0.06, 0.0), (0.16, 0.06, 0.02), 0.005)
            K.sheet(WORK, rrect(-0.14, -0.045, 0.14, 0.045), 0.0206)


def frame_down(x, y, z):
    return L.frame((x, y, z), X, -Y, -Z)


def crest(K, h):
    """The brigade's own badge, h high, in the current frame: an eight-pointed star, on it a shield with a bridge of two arches over water."""
    r = h / 2
    star = []
    for i in range(16):
        a = PI / 2 + TAU * i / 16
        q = r * (1.0 if i % 4 == 0 else 0.90 if i % 2 == 0 else 0.62)
        star.append((q * math.cos(a), q * math.sin(a)))
    K.sheet("ReflWhite", star, 0.0004)
    sh = lambda k: [(x * k * r, (y * k - 0.02) * r) for x, y in ((-0.46, 0.50), (0.46, 0.50), (0.46, -0.02), (0.36, -0.32), (0.18, -0.52), (0.0, -0.62), (-0.18, -0.52), (-0.36, -0.32), (-0.46, -0.02))]
    K.sheet("GoldLeaf", sh(1.0), 0.0008)
    K.sheet("LblRed", sh(0.90), 0.0012)
    b = 0.0016
    K.sheet("InkWhite", rrect(-0.38 * r, 0.10 * r, 0.38 * r, 0.20 * r), b)
    for cx in (-0.19, 0.19):
        o, n_ = [], 9
        for q in (0.19, 0.12):
            row = [(cx * r + q * r * math.cos(PI * k / (n_ - 1)), -0.10 * r + q * r * 1.12 * math.sin(PI * k / (n_ - 1))) for k in range(n_)]
            o += row if q == 0.19 else row[::-1]
        K.sheet("InkWhite", o, b)
    for k, y in enumerate((-0.17, -0.29)):
        w = 0.36 - 0.09 * k
        up = [(w * r * (-1 + 2 * i / 12), (y + 0.022 * math.sin(i * 1.57)) * r) for i in range(13)]
        K.sheet("LblBlue", [(x, yy - 0.028 * r) for x, yy in up] + [(x, yy + 0.028 * r) for x, yy in up[::-1]], b)


def helmet(K, M, mat, front_no="1", n=64):
    """A British structural helmet: a smooth shell down over the ears and the nape with a low comb from brow to back, a short peak, the dark visor
    down, a black edge, reflective flashes at the sides, the brigade's badge, a torch in its clip and the neck cloth; an officer's is white with a band."""
    with K.at(M):
        ax, ay, top_ = 0.149, 0.121, 0.128
        def rim(a):
            c = math.cos(a)
            return -0.031 + 0.060 * max(0.0, c) ** 2.0 - 0.012 * max(0.0, -c) ** 1.5
        def at(a, z, off=0.0):
            q = max(0.0, 1 - (max(z, 0.0) / top_) ** 2.25) ** (1 / 2.05) if z > 0 else 1 - 0.05 * (z / 0.044) ** 2
            x, y = ax * q * math.cos(a), ay * q * math.sin(a)
            nn = Vector((x / ax ** 2, y / ay ** 2, max(z, 0.0) / top_ ** 2 * 1.1)).normalized()
            return Vector((x, y, z)) + nn * off
        angs = [TAU * i / n for i in range(n)]
        levels = (0.0, 0.10, 0.24, 0.40, 0.56, 0.71, 0.84, 0.93, 0.985)
        def ring(k, off=0.0):
            return [at(a, rim(a) + (top_ - rim(a)) * k, off) for a in angs]
        def peak(dz, out):
            return [at(a, rim(a)) + Vector((math.cos(a), math.sin(a) * 0.8, -0.18)) * out * max(0.0, math.cos(a)) ** 2.5 + Vector((0, 0, dz)) for a in angs]
        K.loft(mat, [peak(-0.0035, 0.024), peak(0.0, 0.024), peak(0.0005, 0.010)] + [ring(k) for k in levels[1:]], caps=(False, True))
        K.loft("HelmetBlack", [peak(-0.0035, 0.0), ring(0.24, -0.005), ring(0.56, -0.005), ring(0.93, -0.005)], caps=(False, True), flip=True)
        K.tube("HelmetBlack", peak(-0.002, 0.024)[::max(1, n // 32)], 0.0036, 6, closed=True)
        m = 14                                                                   # the comb
        rows = []
        for i in range(m + 1):
            t = PI * (0.13 + 0.80 * i / m)
            z = top_ * max(0.0, math.sin(t)) ** 0.92
            p = at(0.0 if t < PI / 2 else PI, min(z, top_ * 0.999))
            nn = Vector((math.cos(t) * 0.9, 0, math.sin(t))).normalized()
            q = min(1.0, i / 1.5, (m - i) / 1.5)
            rows.append([p + Vector((0, y, 0)) + nn * (h * q - (0.004 if h <= 0 else 0.0)) for y, h in ((-0.030, -0.003), (-0.025, 0.0035), (-0.018, 0.0065), (0.018, 0.0065), (0.025, 0.0035), (0.030, -0.003))])
        K.loft(mat, rows, closed=False, caps=(False, False))
        va = [math.radians(-72 + 144 * i / 16) for i in range(17)]                # the visor, down
        vis = lambda a, z, k: at(a, min(z, rim(a) + 0.006), -0.0035) + Vector((0.010 * math.cos(a) ** 2 * k, 0, 0))
        K.loft("Screen", [[vis(a, z, k) for a in va] for z, k in ((-0.041, 1.0), (-0.018, 0.9), (0.006, 0.7), (0.030, 0.0))], closed=False, caps=(False, False))
        K.tube("HelmetBlack", [vis(a, -0.041, 1.0) for a in va], 0.0022, 5)
        for s in (1, -1):
            K.lathe("HelmetBlack", at(s * 1.42, 0.006, -0.002), (0.1, s, 0.05), [(0.021, 0), (0.021, 0.006), (0.016, 0.010), (0, 0.010)], 18)
            sa = [s * math.radians(112 + 44 * i / 8) for i in range(9)]           # reflective flash towards the back
            for z0, z1 in ((0.022, 0.044),):
                g = [[at(a + s * 0.10 * (z - z0) / (z1 - z0), z, 0.0011) for a in sa] for z in (z0, (z0 + z1) / 2, z1)]
                K.loft("ReflWhite", g if s > 0 else [r_[::-1] for r_ in g], closed=False, caps=(False, False))
        if mat == "HelmetWhite":
            K.loft("HelmetBlack", [[at(a, max(z, rim(a) + 0.006), 0.0010) for a in angs] for z in (0.050, 0.0625)], caps=(False, False))
        with K.use(td=1.5), K.at(front(at(0.0, 0.066).x + 0.0075, 0, 0.066), turn(-27, 'X')):
            crest(K, 0.052)
        t0 = at(1.72, 0.030) + Vector((0, 0.014, 0))                              # the torch in its clip, on her left
        K.lathe("PlasticBlack", t0 - X * 0.055, X, [(0, 0), (0.0115, 0.0), (0.0125, 0.004), (0.0125, 0.082), (0.0165, 0.094), (0.0165, 0.112), (0.0145, 0.114), (0.0135, 0.108), (0, 0.106)], 14)
        K.box("HelmetBlack", t0 + Vector((-0.020, -0.018, -0.008)), t0 + Vector((0.006, 0.004, 0.0150)), 0.003)
        ca = [math.radians(118 + 124 * i / 20) for i in range(21)]                # the neck cloth
        K.loft("WebBlack", [[at(a, -0.034, -0.003) + Vector((math.cos(a), math.sin(a) * 0.9, 0)) * (d * (1 + 0.10 * math.sin(i * 1.9))) + Vector((0, 0, h + 0.0035 * math.sin(i * 1.3) * (d > 0.02))) for i, a in enumerate(ca)] for d, h in ((0.052, -0.0035), (0.030, 0.0), (0.008, 0.0035), (0.0, 0.010))], closed=False, caps=(False, False))
        K.lathe("HelmetBlack", at(PI, -0.012, -0.002), (-1, 0, 0), [(0.013, 0), (0.013, 0.006), (0.010, 0.009), (0, 0.009)], 14)


# ------------------------------------------------------------------ pump house
def gauge(K, r, dial="DialWhite", needle=-40.0, big=False, unit="PSI"):
    """A pressure gauge in the current frame: rolled bezel, dial with ticks and figures, needle."""
    K.lathe("Chrome", (0, 0, 0), Z, [(r + 0.010, 0), (r + 0.010, 0.010), (r + 0.004, 0.017), (r, 0.015), (r - 0.002, 0.004)], 44 if big else 34)
    K.lathe(dial, (0, 0, 0), Z, [(r - 0.001, 0.0045), (0, 0.0045)], 44 if big else 34)
    ink = "Ink" if dial == "DialWhite" else "InkWhite"
    n = 40 if big else 20
    for i in range(n + 1):
        a = math.radians(225 - 270 * i / n)
        long = i % (5 if big else 4) == 0
        r0, r1, w = r * (0.74 if long else 0.80), r * 0.88, r * (0.018 if long else 0.010)
        d, q = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        K.add([d * r0 - q * w + Z * 0.0051, d * r1 - q * w + Z * 0.0051, d * r1 + q * w + Z * 0.0051, d * r0 + q * w + Z * 0.0051], [(0, 1, 2, 3)], ink)
    if big:
        for i, t in enumerate(("0", "50", "100", "150", "200", "300", "400", "500", "600")):
            a = math.radians(225 - 270 * i / 8)
            with K.at(move(math.cos(a) * r * 0.60, math.sin(a) * r * 0.60, 0.0051)):
                K.text(ink, t, r * 0.11, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
    with K.at(move(0, -r * 0.42, 0.0051)):
        K.text(ink, unit, r * 0.13, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
    with K.at(move(0, 0, 0.007), turn(needle)):
        K.add([(-r * 0.22, -r * 0.03, 0), (r * 0.80, -r * 0.006, 0), (r * 0.80, r * 0.006, 0), (-r * 0.22, r * 0.03, 0)], [(0, 1, 2, 3)], "NeedleRed" if dial != "DialWhite" else "Ink")
    K.lathe("PlasticBlack", (0, 0, 0.005), Z, [(r * 0.09, 0), (r * 0.08, 0.004), (0, 0.005)], 10)


def tag(K, x, y, w, h, col, s, dy=0.0):
    """An engraved label plate: a coloured laminate with its words."""
    with K.at(move(x, y, 0)):
        K.plate(col, rrect(-w / 2, -h / 2, w / 2, h / 2, 0.003, 2), t=0.0025, b=0.0006, lift=0.0025)
        ink = "Ink" if col in ("LblWhite", "LblYellow") else "InkWhite"
        rows = s.split("|")
        rh = h / (len(rows) + 0.6)
        for i, t in enumerate(rows):
            with K.at(move(0, ((len(rows) - 1) / 2 - i) * rh, 0.0026)):
                K.text(ink, t, rh * 0.58, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0, fit=w * 0.9)


def pull(K, x, y, out, col, s):
    """A push-pull valve handle: escutcheon, rod, T-grip, and the label over it."""
    with K.at(move(x, y, 0)):
        K.lathe("Chrome", (0, 0, 0), Z, [(0.021, 0), (0.021, 0.005), (0.015, 0.011), (0.0085, 0.012)], 14)
        K.cyl("Rail", (0, 0, 0.0), (0, 0, out), 0.0065, 8)
        K.cyl("Chrome", (0, 0, out - 0.006), (0, 0, out + 0.012), 0.013, 10, 0.003)
        K.cyl("Chrome", (-0.040, 0, out + 0.006), (0.040, 0, out + 0.006), 0.0095, 10, 0.003)
        for q in (-1, 1):
            K.cyl("PlasticBlack", (q * 0.018, 0, out + 0.006), (q * 0.0425, 0, out + 0.006), 0.0118, 10, 0.003)
    tag(K, x, y + 0.048, 0.088, 0.034, col, s)


def chain(K, a, b, sag=0.05, n=16):
    """A light chain hanging between two points: alternate links."""
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / n) + Vector((0, -sag * 4 * (i / n) * (1 - i / n), 0)) for i in range(n + 1)]
    for i in range(n):
        c, d = (pts[i] + pts[i + 1]) / 2, (pts[i + 1] - pts[i])
        l = d.length * 0.68
        d.normalize()
        w = Vector((0, 0, 1)) if i % 2 else d.cross(Vector((0, 0, 1))).normalized()
        K.tube("Chrome", [c - d * l + w * 0, c - d * l * 0.5 + w * 0.0035, c + d * l * 0.5 + w * 0.0035, c + d * l, c + d * l * 0.5 - w * 0.0035, c - d * l * 0.5 - w * 0.0035], 0.0012, 4, closed=True)


def outlet(K, r, cap=True, down=30.0, lugs=2, storz=False, mat="Chrome"):
    """A threaded outlet in the current frame with its cap on and the cap's chain: 2.5 inch at r = 0.043, 6 inch at 0.095."""
    seg = 28 if r > 0.06 else 20
    K.lathe("Chrome", (0, 0, 0), Z, [(r * 1.75, 0), (r * 1.75, 0.008), (r * 1.66, 0.012), (r * 1.18, 0.014)], seg)
    for i in range(6):
        a = TAU * i / 6 + 0.3
        K.bolt("Steel", (math.cos(a) * r * 1.46, math.sin(a) * r * 1.46, 0.012), Z, r * 0.13, r * 0.10)
    t = math.radians(down)
    ax = Vector((0, -math.sin(t), math.cos(t)))
    neck = Vector((0, 0, 0.014))
    elbow = neck + Vector((0, 0, r * 0.35))
    K.tube(mat, [neck, elbow, elbow + ax * r * 0.8], r * 1.12, seg - 6, bend=r * 0.5, n=3, caps=False)
    o = elbow + ax * r * 0.55
    K.lathe("Chrome", o, ax, [(r * 1.12, 0), (r * 1.30, 0.004), (r * 1.30, r * 0.22), (r * 1.16, r * 0.26), (r * 1.10, r * 0.40)], seg)
    if not cap:
        return
    c = o + ax * r * 0.42
    if storz:
        K.lathe("AluRed", c, ax, [(r * 1.10, 0), (r * 1.32, 0.004), (r * 1.34, r * 0.34), (r * 1.22, r * 0.42), (r * 0.9, r * 0.45), (r * 0.8, r * 0.38), (0, r * 0.38)], seg)
    else:
        K.lathe("Chrome", c, ax, [(r * 1.10, 0), (r * 1.27, 0.003), (r * 1.27, r * 0.36), (r * 1.18, r * 0.44), (r * 0.7, r * 0.50), (0, r * 0.55)], seg)
    sd = Vector((1, 0, 0))
    up = ax.cross(sd)
    for i in range(lugs):
        a = TAU * i / lugs + (0.0 if lugs == 2 else 0.4)
        d = sd * math.cos(a) + up * math.sin(a)
        ln = r * (0.62 if r < 0.06 else 0.75)
        if storz:
            ln *= 0.45
        p = c + ax * r * 0.2 + d * r * 1.2
        K.tube("AluRed" if storz else "Chrome", [p, p + d * ln * 0.5 + ax * r * 0.10, p + d * ln + ax * r * 0.14], r * 0.17, 8, sy=0.75)
    if r < 0.06:
        chain(K, (r * 1.55, r * 0.6, 0.014), c + ax * r * 0.55 + sd * r * 0.2 + up * 0.0, 0.05, 14)


def pump_panel(K):
    with K.use("Metal", 0.5):
        K.box("BlackSteel", (PUMP_X0, -1.12, 0.62), (PUMP_X1, 1.12, 2.10), 0.0)
    for s in (1, -1):
        lx = lambda x: -s * x
        xa, xb = PUMP_X1 - 0.02, PUMP_X0 + 0.02
        with K.at(side(s, 1.225)), K.use("Metal", 1.9):
            K.plate("Stainless", rrect(lx(xa), 0.60, lx(xb), 2.07, 0.008), t=0.10, b=0.0025)
            for i in range(9):
                x = xa - 0.022 - i * (xa - xb - 0.044) / 8
                for z in (0.618, 2.052):
                    K.rivet("Steel", (lx(x), z, 0), Z, 0.0055, 0.003)
            for i in range(1, 9):
                for x in (xa - 0.022, xb + 0.022):
                    K.rivet("Steel", (lx(x), 0.618 + i * 1.434 / 9, 0), Z, 0.0055, 0.003)
            # the hood over the panel, its work light under the lip
            K.box("Stainless", (lx(xa), 2.055, 0.0), (lx(xb), 2.075, 0.115), 0.004)
            K.box("Stainless", (lx(xa), 2.015, 0.105), (lx(xb), 2.070, 0.115), 0.003)
            K.box(WORK, (lx(xa - 0.10), 2.046, 0.040), (lx(xb + 0.10), 2.054, 0.075), 0.002)
        with K.at(side(s, 1.225)), K.use("Metal", 2.3):
            if s > 0:
                K.plate("PanelBlack", rrect(lx(0.875), 1.575, lx(-0.195), 2.005, 0.012), t=0.006, b=0.0015, lift=0.006)
                Mz = move(0, 0, 0.006)
                with K.at(Mz):
                    for x, z, r, nd in ((0.42, 1.868, 0.080, 120.0), (0.20, 1.868, 0.080, 150.0)):
                        with K.at(move(lx(x), z, 0)):
                            gauge(K, r, needle=nd, big=True)
                    tag(K, lx(0.42), 1.985 - 0.012, 0.13, 0.022, "LblWhite", "INTAKE")
                    tag(K, lx(0.20), 1.985 - 0.012, 0.13, 0.022, "LblWhite", "DISCHARGE")
                    for i, (c, t) in enumerate((("LblRed", "XLAY 1"), ("LblYellow", "XLAY 2"), ("LblWhite", "FRONT"), ("LblBlue", "NO. 1"), ("LblGreen", "NO. 2"), ("LblOrange", "DECK GUN"), ("LblRed", "REAR"))):
                        x = 0.800 - i * 0.153
                        with K.at(move(lx(x), 1.690, 0)):
                            gauge(K, 0.044, needle=(200.0, 190, 225, 170, 225, 225, 215)[i], unit="PSI")
                        tag(K, lx(x), 1.612, 0.085, 0.024, c, t)
                    # the engine governor: a screen, buttons, a knob; and the tank's level lights
                    with K.at(move(lx(0.705), 1.862, 0)):
                        K.box("PlasticBlack", (-0.095, -0.105, 0), (0.095, 0.105, 0.022), 0.006)
                        K.sheet("Screen", rrect(-0.072, 0.0, 0.072, 0.085, 0.004), 0.0224)
                        for i in range(4):
                            K.box("LblWhite", (-0.066 + i * 0.036, -0.045, 0.02), (-0.066 + i * 0.036 + 0.026, -0.022, 0.0265), 0.002)
                        K.lathe("PlasticBlack", (0, -0.073, 0.02), Z, [(0.022, 0), (0.020, 0.016), (0, 0.017)], 16)
                    with K.at(move(lx(-0.035), 1.862, 0)):
                        K.box("PlasticBlack", (-0.055, -0.105, 0), (0.055, 0.105, 0.018), 0.006)
                        for i, c in enumerate(("LblGreen", "LblBlue", "LblOrange", "LblRed")):
                            K.lathe(c, (-0.02, 0.068 - i * 0.043, 0.018), Z, [(0.011, 0), (0.009, 0.004), (0, 0.005)], 12)
                            with K.at(move(0.020, 0.068 - i * 0.043, 0.0184)):
                                K.text("InkWhite", ("FULL", "3/4", "1/2", "1/4")[i], 0.009, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
                    K.lathe("Chrome", (lx(-0.150), 1.90, 0), Z, [(0.016, 0), (0.015, 0.006), (0.006, 0.007), (0.006, 0.02), (0.004, 0.03), (0, 0.031)], 12)
                    K.lathe("LblRed", (lx(-0.150), 1.83, 0), Z, [(0.018, 0), (0.017, 0.012), (0, 0.014)], 14)
                names = (("LblRed", "XLAY|NO. 1"), ("LblYellow", "XLAY|NO. 2"), ("LblWhite", "FRONT|JUMP"), ("LblBlue", "NO. 1|DISCH."), ("LblGreen", "NO. 2|DISCH."),
                         ("LblOrange", "DECK|GUN"), ("LblRed", "REAR|DISCH."), ("LblWhite", "TANK|TO PUMP"), ("LblWhite", "TANK|FILL"))
                for i, (c, t) in enumerate(names):
                    pull(K, lx(0.815 - i * 0.119), 1.425, (0.050, 0.095, 0.050, 0.118, 0.050, 0.050, 0.050, 0.128, 0.064)[i], c, t)
                for x, z in ((0.70, 1.150), (-0.070, 1.150)):
                    with K.at(move(lx(x), z, 0)):
                        outlet(K, 0.043)
                tag(K, lx(0.70), 1.262, 0.13, 0.034, "LblBlue", "NO. 1 DISCHARGE")
                tag(K, lx(-0.070), 1.262, 0.13, 0.034, "LblGreen", "NO. 2 DISCHARGE")
                with K.at(move(lx(0.315), 1.020, 0)):
                    outlet(K, 0.095, down=0.0, lugs=2)
                tag(K, lx(0.315), 1.225, 0.16, 0.034, "LblWhite", "PUMP INTAKE")
                with K.at(move(lx(-0.070), 0.850, 0)):
                    outlet(K, 0.040, down=0.0, lugs=2)
                tag(K, lx(-0.070), 0.945, 0.12, 0.028, "LblWhite", "AUX. INTAKE")
                for i in range(6):
                    x = 0.835 - i * 0.052
                    K.lathe("Chrome", (lx(x), 0.700, 0), Z, [(0.012, 0), (0.012, 0.004), (0.005, 0.005), (0.005, 0.028), (0.013, 0.030), (0.013, 0.040), (0, 0.042)], 10)
                    tag(K, lx(x), 0.733, 0.044, 0.018, "LblWhite", "DRAIN")
                with K.at(move(lx(0.70), 0.86, 0)):
                    K.plate("LblWhite", rrect(-0.085, -0.055, 0.085, 0.055, 0.003), t=0.002, b=0.0005, lift=0.002)
                    for i, t in enumerate(("PUMP RATING", "1500 G.P.M. AT 150 P.S.I.", "1000 G.P.M. AT 200 P.S.I.", "750 G.P.M. AT 250 P.S.I.", "TANK 750 GALLONS")):
                        with K.at(move(0, 0.038 - i * 0.019, 0.0022)):
                            K.text("Ink", t, 0.0078, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
            else:
                for x, z in ((0.76, 1.150), (-0.095, 1.150)):
                    with K.at(move(lx(x), z, 0)):
                        outlet(K, 0.043)
                tag(K, lx(0.76), 1.262, 0.13, 0.034, "LblOrange", "NO. 3 DISCHARGE")
                tag(K, lx(-0.095), 1.262, 0.13, 0.034, "LblGreen", "NO. 4 DISCHARGE")
                with K.at(move(lx(0.10), 0.940, 0)):
                    outlet(K, 0.095, down=0.0, lugs=2)
                tag(K, lx(0.10), 1.140, 0.16, 0.034, "LblWhite", "PUMP INTAKE")
                with K.at(move(lx(0.52), 1.010, 0)):
                    outlet(K, 0.070, down=30.0, lugs=2, storz=True)
                tag(K, lx(0.52), 1.225, 0.16, 0.034, "LblYellow", "LARGE DIAMETER")
                for x0, x1 in ((0.86, 0.345), (0.315, -0.185)):     # access doors with D-ring latches and louvres
                    K.plate("Stainless", rrect(lx(x0), 1.40, lx(x1), 2.00, 0.015), t=0.006, b=0.002, lift=0.006)
                    xm = (x0 + x1) / 2
                    for z in (1.50, 1.90):
                        with K.at(move(lx(x1 + 0.05), z, 0.006)):
                            K.lathe("Chrome", (0, 0, 0), Z, [(0.036, 0), (0.036, 0.004), (0.030, 0.007), (0.024, 0.003), (0, 0.003)], 20)
                            K.tube("Chrome", [(0.017 * math.cos(a), 0.017 * math.sin(a), 0.006) for a in [TAU * i / 12 for i in range(12)]], 0.003, 5, closed=True)
                    for i in range(6):
                        z = 1.60 + i * 0.040
                        K.box("Stainless", (lx(xm - 0.12), z, 0.004), (lx(xm + 0.12), z + 0.024, 0.016), 0.006)
            # the step along the pump house
        with K.use("Metal", 1.3):
            K.box("Tread", (PUMP_X0 + 0.01, s * 0.96, 0.462), (PUMP_X1 - 0.01, s * 1.250, 0.492), 0.004)
            K.box("Tread", (PUMP_X0 + 0.01, s * 1.10, 0.49), (PUMP_X1 - 0.01, s * 1.112, 0.605), 0.002)
            for x in (PUMP_X0 + 0.12, PUMP_X1 - 0.12):
                K.box("BlackSteel", (x - 0.03, s * 0.46, 0.41), (x + 0.03, s * 1.20, 0.462), 0.004)


def crosslays(K):
    """Three attack lines lying across the pump house, ready to pull off either side, and the deck gun over them."""
    z0, z1 = 2.10, 2.56
    lanes = ((0.735, "HoseYellow"), (0.34, "HoseRed"), (-0.055, "HoseBlue"))
    for s in (1, -1):
        with K.at(side(s, 1.215)), K.use("Metal"):
            K.plate("Stainless", rrect(-s * 0.91, z0, -s * -0.23, z1, 0.01), [rrect(-s * (x + 0.165), z0 + 0.045, -s * (x - 0.165), z1 - 0.05, 0.02) for x, _ in lanes], t=0.035, b=0.003)
            for x, _ in lanes:
                for q in (1, -1):                                 # crossed straps keep the hose in
                    a, b = Vector((-s * (x - 0.16 * q), z1 - 0.03, 0.004)), Vector((-s * (x + 0.16 * q), z0 + 0.025, 0.004))
                    m = (a + b) / 2 + Vector((0, 0, 0.018 + 0.003 * q))
                    K.sweep("WebBlack", [a, m, b], [(-0.019, -0.0012), (0.019, -0.0012), (0.019, 0.0012), (-0.019, 0.0012)], up=Vector((1, q * s * 0.0, 0)))
                    for p in (a, b):
                        K.bolt("Steel", p, Z, 0.011, 0.004)
    with K.use("Metal", 0.7):
        K.box("Alu", (-0.23, -1.18, z0), (0.91, 1.18, z0 + 0.04), 0.0, skip="z-")
        for x in (0.5375, 0.1425):
            K.box("Alu", (x - 0.006, -1.18, z0 + 0.04), (x + 0.006, 1.18, z1 - 0.02), 0.001)
        with K.at(top(z1 + 0.006)):
            K.plate("Tread", rrect(-0.23, -1.21, 0.91, 1.21, 0.01), t=0.006, b=0.0015)
        # the deck gun
        c = Vector((0.34, 0.0, z1 + 0.006))
        K.lathe("AluRed", c, Z, [(0.125, 0), (0.125, 0.014), (0.115, 0.020), (0.065, 0.022), (0.060, 0.10), (0.075, 0.105), (0.075, 0.17), (0.060, 0.175), (0.060, 0.20)], 28)
        for i in range(8):
            a = TAU * i / 8
            K.bolt("Steel", c + Vector((math.cos(a) * 0.098, math.sin(a) * 0.098, 0.016)), Z, 0.010, 0.008)
        for s in (1, -1):                                          # the waterway splits round the elbow and comes back
            K.tube("AluRed", [c + Vector((0, 0, 0.18)), c + Vector((-0.02, s * 0.085, 0.24)), c + Vector((-0.06, s * 0.105, 0.33)), c + Vector((-0.02, s * 0.07, 0.42)), c + Vector((-0.075, 0.0, 0.44))], 0.034, 10, bend=0.05, n=3)
        K.lathe("AluRed", c + Vector((-0.10, 0, 0.44)), Vector((-0.985, 0, 0.17)), [(0, -0.03), (0.055, -0.02), (0.058, 0.04), (0.050, 0.07), (0.046, 0.40), (0.052, 0.42), (0.052, 0.45)], 24)
        K.lathe("PlasticBlack", c + Vector((-0.10, 0, 0.44)), Vector((-0.985, 0, 0.17)), [(0.052, 0.45), (0.070, 0.47), (0.074, 0.60), (0.066, 0.62), (0.050, 0.61), (0.044, 0.55), (0, 0.55)], 24)
        K.lathe("PlasticBlack", c + Vector((0.075, 0, 0.30)), X, [(0.07, 0), (0.078, 0.006), (0.07, 0.012), (0.012, 0.012), (0.012, -0.10)], 20)
    with K.use("Gear", 0.9):
        for k, (x, m) in enumerate(lanes):
            for j in range(3):
                with K.at(frame_y(x - 0.105 + 0.105 * j, -1.165, z0 + 0.04)):
                    K.hose(m, 2.33, 0.094, 19 - (j + k) % 3, 0.0152, seed=10 + 3 * k + j, slack=0.009, bend=4)
        nozzle(K, Matrix.Translation((0.72, 1.06, z0 + 0.375)) @ turn(96))
        nozzle(K, Matrix.Translation((0.35, -1.05, z0 + 0.375)) @ turn(-100))


# ------------------------------------------------------------------ body
LEFT = [(-0.36, -1.32, 0.62, 2.28), (-1.44, -2.38, 0.62, 2.28), (-2.50, -3.70, 1.31, 2.28), (-3.82, -4.33, 0.62, 2.28)]
RIGHT = [(-0.36, -1.32, 0.62, 1.74), (-1.44, -2.38, 0.62, 1.74), (-2.50, -3.70, 1.31, 1.74), (-3.82, -4.33, 0.62, 1.74)]
OPEN = {(1, 1), (-1, 0)}                     # left 2: the rope kit; right 1: tools on their mounts


def shutter(K, x0, x1, z0, z1, stripe=None):
    """A roll-up shutter in the current frame: satin slats, its bottom rail with a lift bar, side rails."""
    w = x1 - x0
    pitch = 0.0317
    n = int((z1 - z0 - 0.062) / pitch)
    zb = z1 - n * pitch
    for i in range(n):
        z = zb + i * pitch
        m = "ReflWhite" if stripe and stripe[0] <= z + pitch / 2 <= stripe[1] else "Shutter"
        a, b = x0 + 0.022, x1 - 0.022
        pr = [(z, -0.0045), (z + 0.0035, 0.0), (z + pitch * 0.5, 0.0016), (z + pitch - 0.0035, 0.0), (z + pitch, -0.0045)]
        vs = [(x, p, q) for p, q in pr for x in (a, b)]
        K.add(vs, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(4)], m)
    K.box("Alu", (x0 + 0.022, z0, -0.012), (x1 - 0.022, zb, 0.007), 0.003)
    K.tube("Rail", [(x0 + 0.06, z0 + 0.032, 0.0), (x0 + 0.06, z0 + 0.032, 0.036), (x1 - 0.06, z0 + 0.032, 0.036), (x1 - 0.06, z0 + 0.032, 0.0)], 0.0095, 8, bend=0.018, n=3, caps=False)
    for x in (x0, x1 - 0.022):
        K.box("Alu", (x, z0, -0.02), (x + 0.022, z1, 0.012), 0.002)


def body(K):
    for s in (1, -1):
        lx = lambda x: -s * x
        doors = LEFT if s > 0 else RIGHT
        ztop = BODY_Z1 if s > 0 else 1.80
        r = 0.645
        a0 = math.asin((BODY_Z0 - WZ) / r)
        out = [(BODY_X1, BODY_Z0)] + [(RA + r * math.cos(a0 + (PI - 2 * a0) * i / 32), WZ + r * math.sin(a0 + (PI - 2 * a0) * i / 32)) for i in range(33)]
        out += [(BODY_X0, BODY_Z0), (BODY_X0, ztop), (BODY_X1, ztop)]
        with K.at(side(s, BODY_Y)):
            with K.use("Body", 1.0):
                K.plate("PaintRed", [(lx(x), z) for x, z in out], [rrect(lx(d[0]), d[2], lx(d[1]), d[3], 0.004, 1) for d in doors], t=0.045, b=0.0035)
            for i, d in enumerate(doors):
                a, b = sorted((lx(d[0]), lx(d[1])))
                if (s, i) in OPEN:
                    with K.use("Gear", 0.9), K.at(move(0, 0, -0.044)):
                        recess(K, "Spatter", a, d[2], b, d[3], 0.62)
                    with K.use("Metal"), K.at(move(0, 0, -0.030)):
                        for x in (a, b - 0.022):
                            K.box("Alu", (x, d[2], -0.02), (x + 0.022, d[3], 0.012), 0.002)
                        K.box("Alu", (a + 0.022, d[3] - 0.085, -0.012), (b - 0.022, d[3] - 0.022, 0.007), 0.003)
                        K.tube("Rail", [(a + 0.06, d[3] - 0.052, 0), (a + 0.06, d[3] - 0.052, 0.036), (b - 0.06, d[3] - 0.052, 0.036), (b - 0.06, d[3] - 0.052, 0)], 0.0095, 8, bend=0.018, n=3, caps=False)
                        K.box("Alu", (a + 0.01, d[3] - 0.17, -0.24), (b - 0.01, d[3] - 0.005, -0.03), 0.02)       # the shutter, rolled up
                        for x in (a + 0.034, b - 0.034):
                            K.box(WORK, (x - 0.006, d[2] + 0.10, -0.055), (x + 0.006, d[3] - 0.22, -0.045), 0.002)
                else:
                    with K.use("Body", 0.85), K.at(move(0, 0, -0.026)):
                        shutter(K, a, b, d[2], d[3], (1.07, 1.19))
                with K.use("Metal"):                                       # a drip rail over each door, a scuff plate on its sill
                    K.box("Alu", (a - 0.01, d[3] + 0.008, 0.0), (b + 0.01, d[3] + 0.026, 0.022), 0.003)
                    K.box("Stainless", (a, d[2] - 0.022, -0.02), (b, d[2] + 0.002, 0.003), 0.0015)
            with K.use("Metal"):
                for x0, x1 in ((BODY_X1 - 0.005, RA + r + 0.03), (RA - r - 0.03, BODY_X0 + 0.005)):     # rub rails
                    a, b = sorted((lx(x0), lx(x1)))
                    K.box("Alu", (a, BODY_Z0 - 0.02, 0.0), (b, BODY_Z0 + 0.045, 0.028), 0.006)
                    K.box("PlasticBlack", (a + 0.02, BODY_Z0 + 0.0, 0.0255), (b - 0.02, BODY_Z0 + 0.025, 0.0292), 0.0)
                for x, c in ((-0.33, MARKER), (-2.40, MARKER), (-4.36, TAIL)):
                    with K.at(move(lx(x), BODY_Z0 + 0.0125, 0.0290)):
                        lamp(K, 0.055, 0.018, c, 3, 1, bezel="PlasticBlack", d=0.003)
                K.lathe("Stainless", (lx(RA), WZ, -0.012), Z, [(0.706, 0.0), (0.704, 0.022), (0.694, 0.028), (0.655, 0.026), (0.640, 0.018), (0.637, -0.03)][::-1], 40, 0.0, 180.0, ref=X)
            # posts between the doors carry the stripe on; the header carries the department's name
            for x0, x1 in ((-0.285, -0.355), (-1.325, -1.435)):
                a, b = sorted((lx(x0), lx(x1)))
                K.sheet("ReflWhite", rrect(a, 1.075, b, 1.185), 0.0006)
            if s > 0:
                with K.use(td=1.5), K.at(move(lx(-2.34), 2.44, 0)):
                    K.text("GoldLeaf", "GRAYBRIDGE FIRE DEPT.", 0.155, squeeze=1.18, space=1.12, align='CENTER')
                for z in (2.325, 2.548):
                    K.sheet("GoldLeaf", rrect(lx(-0.33), z, lx(-4.35), z + 0.007), 0.0005)
            with K.use("Metal"):
                for x in (-0.62, -4.08) if s > 0 else ():
                    with K.at(move(lx(x), 2.44, 0.0)):
                        lamp(K, 0.19, 0.082, RED, 6, 3, d=0.012)
        with K.use("Metal", 0.4):                                         # wheel well, black inside
            K.lathe("Undercoat", (RA, s * 0.55, WZ), (0, s, 0), [(0.640, 0), (0.640, 0.70 - 0.045)], 32, 174 if s > 0 else -6, 366 if s > 0 else 186, ref=X, flip=True)
            K.lathe("Undercoat", (RA, s * 0.55, WZ), (0, s, 0), [(0.64, 0), (0, 0)], 32, 174 if s > 0 else -6, 366 if s > 0 else 186, ref=X, flip=True)
            K.box("Undercoat", (BODY_X0 + 0.01, s * 0.55, BODY_Z0 - 0.0), (RA - 0.64, s * (BODY_Y - 0.03), BODY_Z0 + 0.02), 0.0)
            K.box("Undercoat", (RA + 0.64, s * 0.55, BODY_Z0 - 0.0), (BODY_X1 - 0.01, s * (BODY_Y - 0.03), BODY_Z0 + 0.02), 0.0)
        with K.use("Body", 0.6):                                          # the body's front bulkhead beside the pump house
            with K.at(front(BODY_X1)):
                K.plate("PaintRed", rrect(s * 0.55, BODY_Z0, s * BODY_Y, ztop, 0.004, 1), t=0.03, b=0.003)
    # ladders' ledge on the right, the catwalk over the left compartments, the hose bed between
    with K.use("Metal", 0.8):
        with K.at(top(1.806)):
            K.plate("Tread", rrect(BODY_X0, -1.248, BODY_X1, -0.93, 0.004, 1), t=0.02, b=0.002)
        with K.at(top(BODY_Z1 + 0.006)):
            K.plate("Tread", rrect(BODY_X0, 0.70, BODY_X1, 1.248, 0.004, 1), t=0.02, b=0.002)
        K.box("Alu", (BODY_X0, 0.692, 1.86), (BODY_X1, 0.704, BODY_Z1 + 0.012), 0.002)
        K.box("Alu", (BODY_X0 + 0.02, -0.92, 1.86), (BODY_X1, 0.70, 1.885), 0.0)
        for y in (-0.38, 0.18):
            K.box("Alu", (BODY_X0 + 0.06, y - 0.005, 1.885), (-1.26, y + 0.005, 2.52), 0.002)
        K.box("Tread", (-1.26, -0.92, 1.88), (BODY_X1 + 0.02, 0.692, 2.565), 0.004)                      # the dunnage box's lid ahead of the hose
    with K.use("Body", 0.8):
        with K.at(side(-1, 0.945)):
            K.plate("PaintRed", rrect(BODY_X0, 1.80, BODY_X1, BODY_Z1, 0.004, 1), t=0.025, b=0.003, back=True)
        K.box("PaintRed", (BODY_X0, -0.95, BODY_Z1 - 0.03), (BODY_X1, -0.905, BODY_Z1 + 0.012), 0.004)
    with K.use("Gear", 0.8):                                              # the hose load
        n = 0
        for y, w, m, lay, t in ((0.555, 0.205, "HoseYellow", 25, 0.0182), (0.315, 0.205, "HoseYellow", 24, 0.0182),
                                (0.112, 0.118, "HoseWhite", 33, 0.0142), (-0.018, 0.118, "HoseWhite", 32, 0.0142), (-0.148, 0.118, "HoseWhite", 33, 0.0142), (-0.285, 0.118, "HoseWhite", 31, 0.0142),
                                (-0.452, 0.118, "HoseBlue", 29, 0.0142), (-0.582, 0.118, "HoseBlue", 30, 0.0142), (-0.712, 0.118, "HoseRed", 28, 0.0142), (-0.842, 0.118, "HoseRed", 29, 0.0142)):
            with K.at(L.frame((-1.30, y, 1.886), (-1, 0, 0), (0, -1, 0), Z)):
                K.hose(m, 3.02, w, lay, t, seed=100 + n, slack=0.012, bend=4)
            n += 1
        for x in (-4.36,):                                              # webbing over the bed's open end
            for y0, y1 in ((-0.90, 0.68), (0.68, -0.90)):
                K.sweep("WebBlack", [(x - 0.004, y0, 2.50), (x - 0.03, (y0 + y1) / 2, 2.20), (x - 0.004, y1, 1.92)], [(-0.024, -0.0015), (0.024, -0.0015), (0.024, 0.0015), (-0.024, 0.0015)], up=(0, 0, 1))
        K.sweep("WebBlack", [(-4.364, -0.90, 2.22), (-4.392, -0.1, 2.20), (-4.364, 0.68, 2.22)], [(-0.024, -0.0015), (0.024, -0.0015), (0.024, 0.0015), (-0.024, 0.0015)], up=(0, 0, 1))


def rear_end(K):
    r_y = BODY_Y
    with K.use("Body", 1.0):
        with K.at(rear(BODY_X0)):                                          # local x is -Y
            K.plate("PaintRed", rrect(-r_y, BODY_Z0, r_y, 1.87, 0.005, 1), [rrect(-0.47, 0.72, 0.47, 1.66, 0.01, 1)], t=0.045, b=0.0035)
            for s in (1, -1):
                K.plate("PaintRed", rrect(s * r_y, 1.87, s * 0.93 if s > 0 else -0.70, BODY_Z1, 0.004, 1), t=0.045, b=0.0035)
            with K.at(move(0, 0, -0.026)):
                shutter(K, -0.47, 0.47, 0.72, 1.66)
            # retroreflective chevrons, 15 cm bands running up to the middle, red and yellow by turns
            band = 0.15 * math.sqrt(2)
            zones = [(-r_y + 0.02, -0.505, BODY_Z0 + 0.02, 1.84), (0.505, r_y - 0.02, BODY_Z0 + 0.02, 1.84), (-0.505, 0.0, 1.695, 1.84), (0.0, 0.505, 1.695, 1.84),
                     (-0.505, 0.0, BODY_Z0 + 0.02, 0.69), (0.0, 0.505, BODY_Z0 + 0.02, 0.69)]
            for x0, x1, z0, z1 in zones:
                sg = 1.0 if (x0 + x1) > 0 else -1.0                          # z + sg * x = const runs down and outwards
                for i in range(-20, 40):
                    lo = i * band
                    p = clip(rrect(x0, z0, x1, z1), sg, 1.0, lo)
                    p = clip(p, -sg, -1.0, -(lo + band)) if len(p) > 2 else p
                    if len(p) > 2 and abs(L.area2(p)) > 1e-6:
                        K.sheet("ReflRed" if i % 2 else "ReflYellow", p, 0.0007)
            with K.use(td=1.5):
                pass
        with K.use("Metal", 1.3), K.at(rear(BODY_X0)):
            K.box("Alu", (-0.49, 1.668, 0.0), (0.49, 1.686, 0.024), 0.003)
            K.box("Stainless", (-0.47, 0.698, -0.02), (0.47, 0.722, 0.004), 0.0015)
            for s in (1, -1):
                # tail lights: stop, turn, reverse in one chromed column, a warning light over them
                K.plate("Chrome", rrect(s * 1.045 - 0.088, 0.98, s * 1.045 + 0.088, 1.62, 0.02), [rrect(s * 1.045 - 0.068, z - 0.06, s * 1.045 + 0.068, z + 0.06, 0.01) for z in (1.06, 1.22, 1.38, 1.54)], t=0.022, b=0.005, lift=0.022)
                for z, c in ((1.06, REVERSE), (1.22, AMBER), (1.38, TAIL), (1.54, RED if s < 0 else BLUE)):
                    with K.at(move(s * 1.045, z, 0.002)):
                        lamp(K, 0.118, 0.100, c, 5, 5, bezel="PlasticBlack", d=0.004)
                rail(K, (s * 0.86, 0.86, 0), (s * 0.86, 1.80, 0), Z, 0.017, stub=0.075)
                # folding steps up to the hose bed
                for z in (0.90, 1.24, 1.56):
                    with K.at(move(s * 0.70, z, 0.0)):
                        K.box("Chrome", (-0.105, -0.055, 0.0), (0.105, 0.0, 0.012), 0.003)
                        K.box("Tread", (-0.095, -0.030, 0.010), (0.095, -0.008, 0.165), 0.004)
                with K.at(move(s * 1.09 if s > 0 else -0.985, 2.28, 0)):           # scene lights either side of the bed
                    K.box("PlasticBlack", (-0.115, -0.115, 0.0), (0.115, 0.115, 0.03), 0.01)
                    with K.at(move(0, 0, 0.026)):
                        lamp(K, 0.19, 0.19, SCENE, 6, 6, bezel="Alu", d=0.008)
            rail(K, (-0.62, 1.915, 0), (0.62, 1.915, 0), Z, 0.017, stub=0.085)
            K.box("PlasticBlack", (-0.62, 1.772 - 0.03, 0.0), (0.62, 1.772 + 0.03, 0.03), 0.006)       # the arrow board
            for i in range(8):
                with K.at(move(-0.525 + i * 0.15, 1.772, 0.026)):
                    lamp(K, 0.118, 0.034, AMBER, 5, 2, bezel="PlasticBlack", d=0.004)
    with K.use("Metal", 1.5):
        # the tailboard: diamond plate on two outriggers, its nose rolled over
        with K.at(top(0.560)):
            K.plate("Tread", P2([(BODY_X0 + 0.01, -1.235), (BODY_X0 + 0.01, 1.235), (TAIL_X, 1.235), (TAIL_X, -1.235)], 0.05, 5), t=0.052, b=0.006)
        K.box("Alu", (TAIL_X - 0.004, -1.17, 0.495), (TAIL_X + 0.02, 1.17, 0.522), 0.005)
        for y in (-1.0, -0.43, 0.43, 1.0):
            K.box("BlackSteel", (TAIL_X + 0.03, y - 0.03, 0.44), (BODY_X0 + 0.3, y + 0.03, 0.509), 0.004)
        for y in (-1.10, -0.70, 0.70, 1.10):
            with K.at(rear(TAIL_X - 0.0035, y, 0.5345)):
                lamp(K, 0.09, 0.020, TAIL, 5, 1, bezel="PlasticBlack", d=0.003)
        for y in (-0.62, 0.62):                                                # step lights in the board
            with K.at(top(0.560, BODY_X0 - 0.05, y)):
                lamp(K, 0.03, 0.09, WORK, 1, 4, bezel="PlasticBlack", d=0.0025)
    # beacons on the rear corners
    with K.use("Metal"):
        for s in (1, -1):
            c = Vector((-4.23, 1.08 if s > 0 else -0.93, BODY_Z1 + 0.012))
            K.lathe("Alu", c, Z, [(0.115, 0), (0.115, 0.012), (0.098, 0.022), (0.098, 0.050)], 28)
            lens = RED if s > 0 else BLUE
            K.lathe(lens, c, Z, [(0.095, 0.050), (0.092, 0.165), (0.080, 0.190), (0.050, 0.205), (0, 0.208)], 28, mod=lambda i, r, h: (0.0016 if i % 2 else 0.0) if h < 0.17 else 0.0)
            K.lathe("Chrome", c, Z, [(0.100, 0.046), (0.100, 0.056), (0.094, 0.058)], 28)


def ladders(K):
    """On edge in brackets along the right side: the two sections of a 24-foot extension ladder, a roof ladder outside."""
    with K.use("Gear", 1.0):
        x0, x1 = -4.28, -0.36
        for k, (y, z0, xa, xb) in enumerate(((-0.992, 1.845, x0, x1), (-1.062, 1.865, x0 + 0.10, x1), (-1.150, 1.845, x0 - 0.02, x1 - 0.12))):
            H = 0.50 - 0.045 * (k == 1)
            for z in (z0, z0 + H):
                K.box("LadderAlu", (xa, y - 0.022, z), (xb, y + 0.022, z + 0.062), 0.006)
                if k == 2:
                    K.box("PlasticBlack", (xa - 0.012, y - 0.026, z - 0.004), (xa + 0.05, y + 0.026, z + 0.066), 0.006)
            n = int((xb - xa - 0.3) / 0.3556)
            for i in range(n + 1):
                x = xa + 0.22 + i * 0.3556
                K.cyl("LadderAlu", (x, y, z0 + 0.06), (x, y, z0 + H + 0.004), 0.0165, 10, caps=(0, 0))
                for z in (z0 + 0.062, z0 + H):
                    K.lathe("LadderAlu", (x, y, z), (0, 0, 1 if z < z0 + 0.1 else -1), [(0.026, 0), (0.024, 0.006), (0.0165, 0.012)], 10)
            if k == 2:
                for z in (z0 + 0.03, z0 + H + 0.03):                       # the roof hooks, folded in
                    K.tube("Steel", [(xb - 0.02, y, z), (xb + 0.05, y, z), (xb + 0.05, y, z + (0.13 if z < 2 else -0.13)), (xb - 0.05, y, z + (0.13 if z < 2 else -0.13))], 0.011, 8, bend=0.03)
        with K.use(td=1.6), K.at(side(-1, 1.150 + 0.022, -2.30, 1.845 + 0.50 + 0.031)):
            K.text("Ink", "GRAYBRIDGE F.D.   RESCUE 1", 0.036, space=1.2)
    with K.use("Metal"):
        for x in (-0.95, -3.75):
            K.box("Stainless", (x - 0.03, -1.20, 1.806), (x + 0.03, -0.95, 1.842), 0.004)
            K.box("Stainless", (x - 0.03, -1.215, 1.806), (x + 0.03, -1.200, 1.93), 0.003)
            K.tube("Stainless", [(x, -0.95, 2.47), (x, -1.20, 2.47), (x, -1.215, 2.44), (x, -1.215, 2.33)], 0.010, 8, bend=0.02)
            K.lathe("PlasticBlack", (x, -1.215, 2.33), (0, 0, -1), [(0.020, 0), (0.022, 0.02), (0.016, 0.05), (0, 0.052)], 12)


def suction(K):
    """Two lengths of hard suction hose in trays along the left of the hose bed."""
    with K.use("Gear", 0.8):
        for k, (y, z) in enumerate(((1.13, 2.715), (0.90, 2.715))):
            x0, x1 = -4.02 if k else -3.98, -0.90
            n = 44
            pr = []
            for i in range(n):
                h = (x1 - x0) * i / n
                pr += [(0.082, h), (0.090, h + 0.019), (0.090, h + 0.040), (0.082, h + 0.059)]
            K.lathe("SuctionBlack", (x0, y, z), X, pr + [(0.082, x1 - x0)], 12)
            with K.use("Metal"):
                for x, d in ((x0, -1), (x1, 1)):
                    K.lathe("Chrome", (x, y, z), (d, 0, 0), [(0.083, -0.09), (0.094, -0.085), (0.094, 0.0), (0.108, 0.004), (0.108, 0.060), (0.098, 0.066), (0.080, 0.066), (0.074, 0.02), (0, 0.02)], 24)
                    for a in (0.5, 2.6, 4.7):
                        o = Vector((x + d * 0.032, y + math.cos(a) * 0.106, z + math.sin(a) * 0.106))
                        K.box("Chrome", (o.x - 0.012, o.y - 0.012, o.z - 0.012), (o.x + 0.012, o.y + 0.012, o.z + 0.012), 0.003)
        with K.use("Metal"):
            for x in (-1.35, -2.45, -3.55):
                K.box("Alu", (x - 0.025, 0.78, BODY_Z1 + 0.006), (x + 0.025, 1.24, BODY_Z1 + 0.032), 0.003)
                K.box("Alu", (x - 0.025, 1.222, BODY_Z1 + 0.03), (x + 0.025, 1.234, BODY_Z1 + 0.10), 0.002)
        for x in (-1.35, -3.55):
            K.sweep("WebBlack", [(x, 1.232, 2.64)] + [(x, 1.13 + 0.094 * math.cos(a), 2.715 + 0.094 * math.sin(a)) for a in [PI * 0.02 + PI * 0.5 * i / 5 for i in range(6)]]
                    + [(x, 0.90 + 0.094 * math.cos(a), 2.715 + 0.094 * math.sin(a)) for a in [PI * 0.5 + PI * 0.5 * i / 5 for i in range(6)]] + [(x, 0.79, 2.64)],
                    [(-0.022, -0.0015), (0.022, -0.0015), (0.022, 0.0015), (-0.022, 0.0015)][::-1], up=(1, 0, 0))


# ------------------------------------------------------------------ what is in the open compartments
def rope_bag(K, M, mat, h=0.52, r=0.135, rope="RopeWhite", num=None):
    """A rope bag standing up, stuffed with rope: a slumped, lumpy cylinder, its mouth gathered by a drawcord into a frill, webbing
    and a carrying handle, the rope's end hanging out."""
    rg = K.rng
    ph = rg.random() * 6
    lean = (rg.uniform(-0.02, 0.02), rg.uniform(-0.02, 0.02))
    with K.at(M, turn(rg.uniform(-3, 3), 'X')):
        n = 32
        prof = [(0.86, 0.0), (0.98, 0.012), (1.02, 0.05), (0.985, 0.17), (1.02, 0.30), (0.975, 0.44), (1.015, 0.57), (0.97, 0.70), (0.99, 0.78), (0.90, 0.845), (0.62, 0.885), (0.36, 0.905),
                (0.27, 0.925), (0.30, 0.95), (0.44, 0.985), (0.47, 1.00), (0.40, 0.985), (0.20, 0.94), (0.0, 0.93)]
        rings = []
        for q, z in prof:
            row = []
            for i in range(n):
                a = TAU * i / n
                sq = 1.0 + 0.030 * math.cos(4 * a)                                          # rope pushes it a little square
                lump = 0.020 * math.sin(2 * a + ph + z * 9) + 0.015 * math.sin(5 * a - ph + z * 17) + 0.008 * math.sin(9 * a + 31 * z)
                pleat = (0.085 if i % 2 else -0.085) * max(0.0, min(1.0, (z - 0.80) / 0.08)) * (1.0 if z < 0.96 else 1.4)
                rr = r * q * (sq + lump * (1.0 if 0.03 < z < 0.86 else 0.3) + pleat)
                row.append((rr * math.cos(a) + lean[0] * z, rr * math.sin(a) + lean[1] * z, h * z + (0.006 * math.sin(3 * a + ph) if z > 0.75 else 0.0)))
            rings.append(row)
        K.loft(mat, rings, caps=(True, False))
        K.tube("RopeWhite", [(math.cos(TAU * i / 14) * r * 0.30 + lean[0], math.sin(TAU * i / 14) * r * 0.30 + lean[1], h * 0.925) for i in range(14)], 0.0032, 5, closed=True)
        for a in (0.6, 3.75):
            K.sweep("WebBlack", [(math.cos(a) * r * k, math.sin(a) * r * k, z * h) for k, z in ((1.0, 0.02), (1.055, 0.08), (1.045, 0.3), (1.05, 0.55), (1.04, 0.77))], [(-0.019, -0.0015), (0.019, -0.0015), (0.019, 0.0015), (-0.019, 0.0015)], up=(-math.sin(a), math.cos(a), 0))
        for z in (0.18, 0.66):
            K.lathe("WebBlack", (0, 0, z * h), Z, [(r * 1.025, -0.019), (r * 1.05, -0.016), (r * 1.05, 0.016), (r * 1.025, 0.019)], n, mod=lambda i, q, zz, z=z: r * (0.030 * math.cos(4 * TAU * i / n) + 0.020 * math.sin(2 * TAU * i / n + ph + z * 9)))
        a = 0.6                                                                          # the handle, a loop of webbing standing off the side
        K.sweep("WebBlack", [(math.cos(a) * r * k, math.sin(a) * r * k, z * h) for k, z in ((1.05, 0.66), (1.22, 0.60), (1.30, 0.48), (1.24, 0.36), (1.05, 0.29))], [(-0.015, -0.002), (0.015, -0.002), (0.015, 0.002), (-0.015, 0.002)], up=(-math.sin(a), math.cos(a), 0))
        K.tube(rope, [(0.0, 0.01, h * 0.93), (0.015, 0.02, h * 1.03), (0.05, 0.035, h * 1.05), (r * 0.98, 0.05, h * 0.93), (r * 1.13, 0.055, h * 0.70), (r * 1.10, 0.075, h * 0.52)], 0.0056, 7, bend=0.03)
        if num:
            with K.at(L.frame((r * 1.045, 0, h * 0.43), Y, Z, X)):
                K.plate("LblWhite", rrect(-0.050, -0.040, 0.050, 0.040, 0.006), t=0.006, b=0.0008, lift=0.004)
                with K.at(move(0, 0, 0.0042)):
                    K.text("Ink", num, 0.040, edge=False, res=2, z=0.0)


def cribbing(K, M, rows=4, across=3, l=0.46):
    """Timber cribbing stacked crosswise: 4x4s with their ends painted."""
    rg = K.rng
    with K.at(M):
        for j in range(rows):
            for i in range(across):
                o = -l / 2 + 0.05 + (l - 0.10) * i / (across - 1)
                q = rg.uniform(-0.008, 0.008)
                z = 0.0905 * j
                if j % 2 == 0:
                    K.box("Crib", (-l / 2 + q, o - 0.045, z), (l / 2 + q, o + 0.045, z + 0.09), 0.005)
                    for sx in (-1, 1):
                        K.box("LblYellow", (sx * l / 2 + q - 0.0008, o - 0.041, z + 0.004), (sx * l / 2 + q + 0.0008, o + 0.041, z + 0.086), 0.0)
                else:
                    K.box("Crib", (o - 0.045, -l / 2 + q, z), (o + 0.045, l / 2 + q, z + 0.09), 0.005)


def carabiner(K, M, mat="Alu", s=1.0):
    with K.at(M):
        K.tube(mat, [(0, 0.055 * s, 0), (0.026 * s, 0.045 * s, 0), (0.030 * s, 0.0, 0), (0.022 * s, -0.048 * s, 0), (0, -0.055 * s, 0), (-0.020 * s, -0.048 * s, 0), (-0.022 * s, 0.045 * s, 0)], 0.0052 * s, 7, closed=True, bend=0.014 * s, n=3)
        K.cyl("Steel", (-0.0215 * s, -0.018 * s, 0), (-0.022 * s, 0.022 * s, 0), 0.0078 * s, 8, 0.001)


def basket_half(K, M, foot=False):
    """Half of a take-apart rescue stretcher basket (1.05 m): a moulded orange shell on a tube frame."""
    with K.at(M):
        n, m = 14, 11
        rings, inner = [], []
        for j in range(n + 1):
            t = j / n
            w = 0.305 * (1.0 if not foot else 1.0 - 0.20 * t) * (1 - 0.42 * max(0.0, t - 0.78) ** 2 * 18 * 0.35)
            d = 0.185 * (1 - max(0.0, t - 0.86) ** 2 * 26)
            row, r2 = [], []
            for i in range(m + 1):
                a = PI * i / m
                c, s = math.cos(a), math.sin(a)
                q = 0.72
                x = w * math.copysign(abs(c) ** q, c)
                z = -d * abs(s) ** 0.62
                row.append((x, t * 1.04, z))
                r2.append((x * 0.985, t * 1.04, z * 0.965 + 0.004))
            rings.append(row)
            inner.append(r2)
        K.loft("LitterOrange", rings, closed=False, caps=(False, False), flip=True)
        K.loft("LitterOrange", inner, closed=False, caps=(False, False))
        edge = [Vector(r[0]) for r in rings] + [Vector(p) for p in rings[-1][1:-1]] * 0 + [Vector(r[-1]) for r in rings[::-1]]
        K.tube("LadderAlu", fillet(edge, 0.10, 6), 0.0125, 8)
        for t in (0.10, 0.36, 0.62):
            j = int(t * n)
            K.tube("LadderAlu", [Vector(p) * 1.0 + Vector((0, 0, -0.008)) for p in rings[j]], 0.009, 7)
        for y in (0.22, 0.62):
            K.sweep("WebRed", [(-0.30, y, 0.012), (-0.12, y + 0.02, -0.04), (0.08, y - 0.01, -0.06), (0.30, y, 0.012)], [(-0.024, -0.0015), (0.024, -0.0015), (0.024, 0.0015), (-0.024, 0.0015)], up=(0, 1, 0))


def compartments(K):
    # left 2: the rope kit. Seen from the kerb: a shelf across the middle, bags under it, hardware hung on the back wall
    x0, x1, z0, z1 = LEFT[1]
    y0, y1 = BODY_Y - 0.044, BODY_Y - 0.044 - 0.62
    with K.use("Gear", 1.15):
        zs = 1.36
        K.box("Spatter", (x1 + 0.002, y1 + 0.002, zs - 0.03), (x0 - 0.002, y0 - 0.06, zs), 0.004)
        K.box("Alu", (x1 + 0.002, y0 - 0.075, zs - 0.03), (x0 - 0.002, y0 - 0.06, zs + 0.045), 0.003)
        for i, (m, rp, n) in enumerate((("BagRed", "RopeWhite", "1"), ("BagBlue", "RopeBlue", "2"), ("BagYellow", "RopeRed", "3"))):
            rope_bag(K, move(x0 - 0.17 - 0.295 * i, y0 - 0.22 - 0.02 * (i % 2), z0 + 0.004) @ turn(90 + 9 * (i - 1)), m, 0.56 - 0.03 * i, 0.128, rp, n)
        rope_bag(K, move(x0 - 0.32, y0 - 0.48, z0 + 0.004) @ turn(80), "BagBlack", 0.50, 0.12, "RopeWhite")
        rope_bag(K, move(x0 - 0.62, y0 - 0.48, z0 + 0.004) @ turn(100), "BagRed", 0.52, 0.12, "RopeWhite")
        cribbing(K, move(x0 - 0.27, y0 - 0.33, zs + 0.001), 4, 4, 0.44)
        helmet(K, move(x0 - 0.67, y0 - 0.265, zs + 0.043) @ turn(78), "HelmetWhite", "1", 40)
        helmet(K, move(x0 - 0.745, y0 - 0.475, zs + 0.043) @ turn(120), "HelmetRed", "4", 32)
        # hung along the header: a coil of slings and a bunch of carabiners each side, an edge roller's chain
        with K.at(side(1, y1 + 0.004)):
            pass
        hook = Vector((x0 - 0.10, y0 - 0.60, zs + 0.70))
        K.box("Steel", (x1 + 0.03, y1 + 0.004, zs + 0.53), (x0 - 0.03, y1 + 0.016, zs + 0.56), 0.002)
        for i in range(9):
            x = x0 - 0.52 - 0.045 * i
            K.tube("Steel", [(x, y1 + 0.014, zs + 0.545), (x, y1 + 0.055, zs + 0.540), (x, y1 + 0.058, zs + 0.558)], 0.0035, 6, bend=0.008)
            if i < 5:
                for q in range(2):
                    carabiner(K, move(x, y1 + 0.036 + 0.014 * q, zs + 0.488) @ turn(90 + 8 * (q - 0.5), 'Z') @ turn(90, 'X') @ turn(3 * (i - 2), 'Z'), "AluRed" if (i + q) % 3 == 0 else "Alu")
            else:
                m = ("WebRed", "WebBlack", "WebYellow", "WebRed")[i - 5]
                for q in range(2):
                    K.sweep(m, [(x, y1 + 0.040 + 0.006 * q, zs + 0.540), (x + 0.018, y1 + 0.045 + 0.006 * q, zs + 0.29), (x + 0.010, y1 + 0.05 + 0.006 * q, zs + 0.25 - 0.02 * i), (x - 0.012, y1 + 0.046 + 0.006 * q, zs + 0.29), (x - 0.002, y1 + 0.040 + 0.006 * q, zs + 0.540)],
                            [(-0.012, -0.0015), (0.012, -0.0015), (0.012, 0.0015), (-0.012, 0.0015)], up=(0, 1, 0))
    # right 1: the basket's two halves standing at the back, the hydraulic tools on their mounts, a saw
    x0, x1, z0, z1 = RIGHT[0]
    y0, y1 = -(BODY_Y - 0.044), -(BODY_Y - 0.044 - 0.62)
    with K.use("Gear", 1.15):
        for k in range(2):                       # standing on end, open side out, one nested in the other
            basket_half(K, L.frame((x0 - 0.335 - 0.012 * k, y1 - 0.200 - 0.080 * k, z0 + 0.010), X, Z, -Y), foot=bool(k))
        spreader(K, move(x0 - 0.80, y0 + 0.17, z0 + 0.02))
        cutoff_saw(K, move(x0 - 0.30, y0 + 0.19, z0 + 0.01))
        for i, (x, m) in enumerate(((x1 + 0.06, "ToolYellow"), (x1 + 0.11, "Steel"))):          # a flat-head axe and a Halligan bar clamped upright
            K.cyl(m, (x, y0 + 0.36, z0 + 0.03), (x, y0 + 0.36, z0 + 0.86), 0.0155, 10, 0.003)
        K.box("ToolRed", (x1 + 0.035, y0 + 0.28, z0 + 0.80), (x1 + 0.085, y0 + 0.47, z0 + 0.93), 0.008)
        K.box("Steel", (x1 + 0.098, y0 + 0.30, z0 + 0.86), (x1 + 0.122, y0 + 0.37, z0 + 0.885), 0.003)
        K.tube("Steel", [(x1 + 0.11, y0 + 0.36, z0 + 0.86), (x1 + 0.11, y0 + 0.36, z0 + 0.90), (x1 + 0.11, y0 + 0.50, z0 + 0.93)], 0.012, 8, sy=0.6, bend=0.02)
        for z in (z0 + 0.25, z0 + 0.62):
            K.box("PlasticBlack", (x1 + 0.03, y0 + 0.335, z), (x1 + 0.145, y0 + 0.39, z + 0.035), 0.006)


def spreader(K, M):
    """A battery rescue spreader standing on its tips: two arms, the body, a loop handle, the battery."""
    with K.at(M):
        for s in (1, -1):
            with K.at(L.frame((0, 0, 0), X, Z, -Y)):
                slab(K, "Steel", P2([(s * 0.012, 0.0), (s * 0.055, 0.02), (s * 0.095, 0.20), (s * 0.070, 0.32), (s * 0.018, 0.34), (s * 0.028, 0.20)], 0.014, 3), [], 0.040, 0.004)
        K.box("ToolRed", (-0.075, -0.055, 0.31), (0.075, 0.055, 0.42), 0.012)
        K.lathe("ToolRed", (0, 0, 0.42), Z, [(0.066, 0), (0.066, 0.17), (0.055, 0.19), (0.055, 0.22)], 22)
        K.lathe("PlasticBlack", (0, 0, 0.64), Z, [(0.055, 0), (0.060, 0.02), (0.060, 0.12), (0.045, 0.14), (0, 0.14)], 20)
        K.box("PlasticBlack", (0.045, -0.045, 0.56), (0.125, 0.045, 0.74), 0.012)
        K.tube("Rubber", [(-0.07, 0, 0.40), (-0.16, 0, 0.44), (-0.17, 0, 0.58), (-0.07, 0, 0.60)], 0.013, 8, bend=0.05)
        with K.at(L.frame((0, -0.0665, 0.50), X, Z, (0, -1, 0))):
            K.sheet("LblYellow", rrect(-0.03, -0.035, 0.03, 0.035, 0.004), 0.0)


def cutoff_saw(K, M):
    """A rescue saw: guard and disc ahead, engine housing, the front loop handle."""
    with K.at(M):
        K.lathe("Steel", (0.12, -0.03, 0.19), Y, [(0, -0.002), (0.152, -0.002), (0.152, 0.002), (0, 0.002)], 36)
        K.lathe("Alu", (0.12, -0.03, 0.19), Y, [(0, -0.012), (0.045, -0.012), (0.045, 0.012), (0, 0.012)], 18)
        K.lathe("ToolRed", (0.12, -0.03, 0.19), Y, [(0.120, 0.026), (0.168, 0.026), (0.172, 0.022), (0.172, -0.022), (0.168, -0.026), (0.120, -0.026)][::-1], 20, 20, 190, ref=Z)
        K.box("ToolRed", (-0.30, -0.075, 0.03), (-0.05, 0.10, 0.23), 0.03)
        K.box("PlasticBlack", (-0.42, -0.03, 0.10), (-0.28, 0.03, 0.15), 0.012)
        K.box("PlasticBlack", (-0.26, 0.095, 0.08), (-0.10, 0.112, 0.19), 0.006)
        K.tube("Rubber", [(-0.08, -0.09, 0.05), (-0.06, -0.10, 0.27), (-0.06, 0.10, 0.27), (-0.08, 0.11, 0.05)], 0.0125, 8, bend=0.05)
        K.box("Alu", (-0.06, -0.045, 0.14), (0.12, -0.012, 0.21), 0.006)


# ------------------------------------------------------------------ under it all
def chassis(K):
    with K.use("Metal", 0.55):
        for s in (1, -1):
            pr = [(-0.13, -0.04), (0.13, -0.04), (0.13, 0.04), (0.122, 0.04), (0.122, -0.032), (-0.122, -0.032), (-0.122, 0.04), (-0.13, 0.04)]
            K.sweep("BlackSteel", [(4.20, s * FRAME_Y, 0.75), (-4.36, s * FRAME_Y, 0.75)], pr if s > 0 else [(a, -b) for a, b in pr][::-1], up=(0, 0, 1))
        for x in (4.12, 1.4, 0.6, -0.9, -2.0, -4.0):
            K.box("BlackSteel", (x - 0.05, -FRAME_Y, 0.66), (x + 0.05, FRAME_Y, 0.84), 0.0)
        K.box("BlackSteel", (3.1, -0.36, 0.42), (4.2, 0.36, 0.72), 0.03)                                # sump, gearbox
        K.cyl("BlackSteel", (3.1, 0, 0.60), (1.2, 0, 0.58), 0.17, 14)
        K.cyl("BlackSteel", (1.2, 0, 0.58), (RA + 0.25, 0, 0.55), 0.055, 12)
        # axles: a dropped beam in front, a banjo housing behind
        K.tube("BlackSteel", [(FA, -0.98, WZ), (FA, -0.72, WZ), (FA, -0.60, 0.42), (FA, 0.60, 0.42), (FA, 0.72, WZ), (FA, 0.98, WZ)], 0.055, 8, bend=0.08)
        K.cyl("BlackSteel", (RA, -0.98, WZ), (RA, 0.98, WZ), 0.075, 14)
        K.lathe("BlackSteel", (RA + 0.24, 0, WZ), (-1, 0, 0), [(0, -0.05), (0.07, -0.04), (0.09, 0.05), (0.20, 0.12), (0.225, 0.24), (0.20, 0.36), (0.10, 0.42), (0, 0.43)], 20)
        for x, y, n in ((FA, 0.43, 3), (RA, 0.50, 7)):
            for s in (1, -1):
                for i in range(n):
                    l = 0.72 - i * 0.075
                    K.box("BlackSteel", (x - l, s * y - 0.04, 0.615 - i * 0.013 + (0.05 if n > 3 else 0.0)), (x + l, s * y + 0.04, 0.627 - i * 0.013 + (0.05 if n > 3 else 0.0)), 0.0)
                K.cyl("BlackSteel", (x - 0.22, s * (y + 0.09), 0.52), (x - 0.30, s * (y - 0.02), 0.86), 0.035, 10)
        # air tanks and the fuel tank under the body, the silencer and its tail pipe out ahead of the right rear wheel
        for y in (0.62, 0.86):
            K.lathe("BlackSteel", (-0.45, y, 0.42), (-1, 0, 0), [(0, 0), (0.08, 0.01), (0.115, 0.05), (0.115, 0.75), (0.08, 0.79), (0, 0.80)], 18)
        K.box("BlackSteel", (-4.10, -0.36, 0.36), (-3.80, 0.36, 0.64), 0.05)
        K.lathe("Exhaust", (0.55, -0.78, 0.40), (-1, 0, 0), [(0.05, -0.30), (0.05, 0.0), (0.13, 0.03), (0.13, 1.00), (0.05, 1.03), (0.05, 1.25)], 20)
        K.tube("Exhaust", [(-0.66, -0.78, 0.40), (-1.90, -0.80, 0.40), (-2.10, -1.02, 0.38), (-2.10, -1.24, 0.37)], 0.052, 14, bend=0.12, n=5, caps=False)
        # mud flaps behind the wheels
        for x, ya, yb in ((1.72, 0.90, 1.215), (-3.80, 0.60, 1.235)):
            for s in (1, -1):
                K.box("Rubber", (x - 0.004, s * ya, 0.20), (x + 0.004, s * yb, 0.62), 0.002)
                K.box("Stainless", (x - 0.008, s * ya, 0.20), (x + 0.008, s * yb, 0.235), 0.002)
    # cab steps
    with K.use("Metal", 1.5):
        for s in (1, -1):
            for xa, xb in ((3.21, 4.00), (1.06, 1.80)):
                K.box("Tread", (xa, s * 0.93, 0.405), (xb, s * 1.232, 0.432), 0.004)
                K.box("Tread", (xa, s * 1.035, 0.430), (xb, s * 1.045, 0.622), 0.002)
                for x in (xa, xb - 0.010):
                    with K.at(side(s, 0, x + 0.005, 0) @ turn(90, 'Y')):
                        pass
                    K.box("Alu", (x, s * 0.93, 0.405), (x + 0.010, s * 1.225, 0.622), 0.002)
                K.box("Alu", (xa, s * 1.226, 0.402), (xb, s * 1.238, 0.436), 0.003)
                with K.at(side(s, 1.0452, (xa + xb) / 2, 0.545)):
                    lamp(K, 0.11, 0.028, WORK, 6, 1, bezel="PlasticBlack", d=0.003)


def tyre(K, drive=False, plain=False):
    """A 315/80R22.5 (or the drive axle's 11R22.5) standing in its own frame: axis z outwards, z = 0 the middle of the tread.
    The steer tyre has straight ribs, the drive tyre open shoulder lugs (plain: the inner twins, which nobody sees)."""
    w = 0.140 if drive else 0.157
    R = TR - (0.006 if drive else 0.0)
    wall = [(0.287, w - 0.022), (0.300, w - 0.012), (0.315, w - 0.008), (0.341, w - 0.002), (0.343, w + 0.0025), (0.347, w + 0.0025), (0.349, w - 0.001),
            (0.400, w + 0.002), (0.448, w - 0.005), (0.450, w - 0.002), (0.454, w - 0.0025), (0.456, w - 0.007), (0.480, w - 0.013), (R - 0.026, w - 0.022)]
    if plain:
        wall = [(0.287, w - 0.022), (0.315, w - 0.008), (0.400, w + 0.002), (0.475, w - 0.011), (R - 0.026, w - 0.022)]
    grooves = (-0.082, -0.027, 0.027, 0.082) if not drive else (-0.060, 0.0, 0.060)
    tread = [(R - 0.026, -(w - 0.022)), (R - 0.008, -(w - 0.030)), (R - 0.001, -(w - 0.042))]
    for g in grooves:
        tread += [(R, g - 0.0075), (R - 0.014, g - 0.0045), (R - 0.014, g + 0.0045), (R, g + 0.0075)]
    tread += [(R - 0.001, w - 0.042), (R - 0.008, w - 0.030), (R - 0.026, w - 0.022)]
    n = 36 if plain else 52
    K.lathe("Tyre", (0, 0, 0), Z, [(r, -z) for r, z in (wall if not plain else wall)], n)
    K.lathe("Tyre", (0, 0, 0), Z, wall[::-1], n)
    if drive and not plain:
        lug, angs = 42, []
        for i in range(lug):
            angs += [(i + q) * 360.0 / lug for q in (0.0, 0.05, 0.27, 0.32)]
        K.lathe("Tyre", (0, 0, 0), Z, tread, angs=angs, mod=lambda i, r, h: -0.013 if (i % 4 in (1, 2) and abs(h) > 0.066 and r > R - 0.012) else 0.0)
    else:
        K.lathe("Tyre", (0, 0, 0), Z, tread, n)
    if plain:
        return
    with K.use(td=1.2):
        for word, a in (("315/80R22.5" if not drive else "11R22.5", 40.0), ("TUBELESS", 220.0)):
            with K.at(turn(a), move(0, 0.400, w + 0.0018)):
                K.text("Tyre", word, 0.022, z=0.0016, font="Carlito-Bold.ttf", arc_r=0.40, space=1.3, res=1)


def rim(K, front_=True):
    """An aluminium disc wheel, hub-piloted: ten hand holes, ten nuts. Convex on the front axle, dished on the drive axle."""
    f = 0.157 - 0.022 if front_ else 0.140 - 0.022
    d = f - 0.030 if front_ else f - 0.185                                   # the disc's face
    K.lathe("RimAlu", (0, 0, 0), Z, [(0.292, -f), (0.300, -f - 0.012), (0.303, -f - 0.006), (0.288, -f + 0.018), (0.272, -f + 0.03), (0.258, -0.03), (0.258, 0.03), (0.272, f - 0.03), (0.288, f - 0.018), (0.303, f + 0.006), (0.300, f + 0.012), (0.292, f + 0.010),
                                      (0.283, f - 0.012), (0.262, f - 0.028), (0.250, d + 0.004 if not front_ else f - 0.034)], 48)
    n = 10
    z1 = d if not front_ else f - 0.034
    outer = [(0.252 * math.cos(TAU * i / 60), 0.252 * math.sin(TAU * i / 60)) for i in range(60)]
    holes = [circle(0.196 * math.cos(TAU * (i + 0.5) / n), 0.196 * math.sin(TAU * (i + 0.5) / n), 0.0265, 14) for i in range(n)]
    with K.at(move(0, 0, z1)):
        K.plate("RimAlu", outer, holes + [circle(0, 0, 0.1105, 32)], t=0.020, b=0.004)
        for i in range(n):
            a = TAU * i / n
            p = (0.1428 * math.cos(a), 0.1428 * math.sin(a), 0.0)
            K.lathe("HubSteel", p, Z, [(0.024, 0), (0.024, 0.004), (0.0205, 0.005)], 16)
            K.bolt("HubSteel", (p[0], p[1], 0.004), Z, 0.0205, 0.022, turn=a * 57.3 + 7 * i)
            K.cyl("HubSteel", (p[0], p[1], 0.02), (p[0], p[1], 0.040), 0.0105, 9, 0.002)
        if front_:                                                               # the oil-filled hub cap
            K.lathe("RimAlu", (0, 0, -0.03), Z, [(0.110, 0.0), (0.110, 0.052), (0.100, 0.060), (0.084, 0.064), (0.080, 0.105), (0.072, 0.112), (0.045, 0.114), (0.040, 0.108), (0, 0.108)], 36)
            for i in range(6):
                a = TAU * i / 6 + 0.2
                K.bolt("HubSteel", (0.092 * math.cos(a), 0.092 * math.sin(a), 0.032), Z, 0.007, 0.005)
        else:                                                                    # the axle shaft's flange
            K.lathe("HubSteel", (0, 0, -0.03), Z, [(0.110, 0.0), (0.110, 0.085), (0.104, 0.092), (0.086, 0.094), (0.082, 0.108), (0.074, 0.113), (0, 0.115)], 36)
            for i in range(8):
                a = TAU * i / 8
                K.bolt("HubSteel", (0.090 * math.cos(a) * 1.0, 0.090 * math.sin(a), 0.064), Z, 0.008, 0.012)
    K.lathe("Undercoat", (0, 0, 0), Z, [(0.25, z1 - 0.05), (0, z1 - 0.05)], 24)                    # what shows through the hand holes
    a = 0.55
    K.tube("Steel", [(0.262 * math.cos(a), 0.262 * math.sin(a), f - 0.04), (0.255 * math.cos(a), 0.255 * math.sin(a), f + 0.0), (0.225 * math.cos(a), 0.225 * math.sin(a), f + 0.012)], 0.004, 6, bend=0.01)


def wheels(K):
    with K.use("Wheel", 1.0):
        for s in (1, -1):
            with K.at(move(FA, s * 1.045, WZ), turn(STEER), L.frame((0, 0, 0), (-s, 0, 0), Z, (0, s, 0)), turn(17 if s > 0 else -40)):
                tyre(K)
                rim(K)
            for k, (y, out) in enumerate(((1.085, True), (0.760, False))):
                with K.at(move(RA, s * y, WZ - 0.003), L.frame((0, 0, 0), (-s, 0, 0), Z, (0, s, 0)), turn(25 + 40 * k * s)):
                    tyre(K, True, plain=not out)
                    if out:
                        rim(K, False)


def chocks(K):
    """Parked beside a hole: a pair of wheel chocks at the left rear and the right front wheel, kicked home against the tyres."""
    with K.use("Gear", 1.3):
        for xc, y, r in ((RA, 1.085, TR - 0.006), (FA, -1.045, TR)):
            for f in (1, -1):
                face = [(f * d, r - math.sqrt(r * r - d * d) + 0.002) for d in (0.255, 0.285, 0.315, 0.345, 0.375, 0.405, 0.425)]
                lp = [(f * 0.215, 0.004), (f * 0.225, 0.036)] + face + [(f * 0.455, 0.212), (f * 0.480, 0.196), (f * 0.565, 0.040), (f * 0.570, 0.004)]
                w = 0.105
                with K.at(L.frame((xc, y, 0.0), X, Z, -Y)):
                    for z in (w, -w):                                          # two cheeks, the ribbed face and the back between them
                        with K.at(move(0, 0, z)):
                            slab(K, "ChockYellow", lp, [circle(f * 0.440, 0.085, 0.034, 16)], 0.014, 0.003)
                    for i in range(len(face) - 1):
                        (xa, za), (xb, zb) = face[i], face[i + 1]
                        c = Vector(((xa + xb) / 2, (za + zb) / 2 - 0.012, 0))
                        a = math.atan2(zb - za, xb - xa)
                        K.cbox("ChockYellow", c, (math.hypot(xb - xa, zb - za) * 0.80, 0.014, 2 * w - 0.012), 0.003, rot=Matrix.Rotation(a, 3, 'Z'))
                    K.box("Rubber", (min(lp[0][0], lp[-1][0]), 0.0, -w - 0.006), (max(lp[0][0], lp[-1][0]), 0.010, w + 0.006), 0.002)
                    K.cbox("ChockYellow", (f * 0.520, 0.110, 0), (0.012, 0.165, 2 * w - 0.012), 0.003, rot=Matrix.Rotation(f * 0.50, 3, 'Z'))
                    K.tube("RopeWhite", [(f * 0.535, 0.075, w * 0.5), (f * 0.600, 0.045, w * 0.45), (f * 0.640, 0.012, 0.01), (f * 0.600, 0.040, -w * 0.45), (f * 0.535, 0.075, -w * 0.5)], 0.0055, 7, bend=0.03)


# ------------------------------------------------------------------ the light mast, its own mesh
def mast(K):
    """A telescopic light mast run up over the cab: base and pivot, five aluminium stages, a bar with six floods tipped down."""
    with K.use("Gear", 1.0):
        K.box("Alu", (-0.16, -0.11, 0.0), (0.16, 0.11, 0.03), 0.004)
        for y in (-0.075, 0.075):
            with K.at(side(1, y)):
                slab(K, "Alu", P2([(-0.11, 0.02), (0.11, 0.02), (0.06, 0.24), (-0.06, 0.24)], 0.03, 4), [], 0.012, 0.002)
        K.cyl("Steel", (0, -0.10, 0.19), (0, 0.10, 0.19), 0.016, 12, 0.003)
        K.cyl("PlasticBlack", (-0.13, -0.045, 0.03), (-0.13, -0.045, 0.24), 0.035, 14, 0.004)
        z = 0.06
        for i in range(5):
            r = 0.052 - i * 0.0075
            l = (0.62, 0.55, 0.52, 0.50, 0.48)[i]
            K.cyl("LadderAlu", (0, 0, z), (0, 0, z + l), r, 18, 0.002)
            K.lathe("PlasticBlack", (0, 0, z + l - 0.035), Z, [(r, 0), (r + 0.008, 0.002), (r + 0.008, 0.033), (r - 0.006, 0.037)], 18)
            z += l - 0.03
        # the coiled cable round the stages
        turns, h0, h1 = 30, 0.70, z - 0.10
        K.tube("Rubber", [(math.cos(TAU * i / 10) * 0.064, math.sin(TAU * i / 10) * 0.064, h0 + (h1 - h0) * (i / (turns * 10.0)) ** 1.0) for i in range(turns * 10)], 0.0045, 5)
        K.lathe("PlasticBlack", (0, 0, z - 0.02), Z, [(0, 0), (0.05, 0), (0.05, 0.10), (0.03, 0.12), (0, 0.12)], 16)
        zb = z + 0.06
        K.cyl("Alu", (0, -0.66, zb), (0, 0.66, zb), 0.022, 14, 0.003)
        for k, y in enumerate((-0.52, 0.0, 0.52)):
            for j, dz in enumerate((-0.155, 0.155)):
                with K.at(move(0.055, y, zb + dz), turn(24, 'Y')):
                    K.box("Alu", (-0.035, -0.215, -0.125), (0.030, 0.215, 0.125), 0.010)
                    for i in range(9):
                        K.box("Alu", (-0.066, -0.200 + i * 0.05 - 0.004, -0.11), (-0.034, -0.200 + i * 0.05 + 0.004, 0.11), 0.001)
                    with K.at(front(0.0285)):
                        lamp(K, 0.385, 0.200, SCENE, 9, 5, bezel="PlasticBlack", d=0.006)
                K.box("Steel", (-0.02, y - 0.04, zb + min(dz, 0) - 0.0), (0.02, y + 0.04, zb + max(dz, 0)), 0.003)


def core(K):
    """Dark blocks inside, so nothing shows through under the body."""
    with K.use("Metal", 0.25):
        K.box("Undercoat", (RA + 0.64, -0.54, 0.80), (BODY_X1 - 0.02, 0.54, 1.86), 0.0, skip="z+")
        K.box("Undercoat", (BODY_X0 + 0.05, -0.54, 0.80), (RA + 0.64, 0.54, 1.86), 0.0, skip="z+")


def build(parts=None):
    """The engine as Kits: (opaque, glass, mast)."""
    K = Kit()
    K.glass = Kit()
    steps = [cab_shell, cab_details, cab_front, bumper, tow_eyes, mirrors, roof, interior, pump_panel, crosslays, body, rear_end, ladders, suction, compartments, chassis, core, wheels, chocks]
    counts = {}
    for fn in steps:
        if parts and fn.__name__ not in parts:
            continue
        n = sum(len(f) - 2 for f in K.f)
        fn(K)
        counts[fn.__name__] = sum(len(f) - 2 for f in K.f) - n
    M = Kit()
    mast(M)
    counts["mast"] = sum(len(f) - 2 for f in M.f)
    return K, K.glass, M, counts


def collision():
    """Boxes that follow the shape: bumper, cab (stepped back over the wheels), steps, pump house, body, tailboard, wheels."""
    b = [((4.24, -1.25, 0.48), (4.80, 1.25, 0.784)), ((CAB_X0, -CAB_Y, 1.16), (4.235, CAB_Y, 2.72)), ((1.03, -1.10, 2.72), (2.80, 1.10, 2.93)),
         ((3.13, -CAB_Y, 0.62), (4.235, CAB_Y, 1.16)), ((CAB_X0, -CAB_Y, 0.62), (1.87, CAB_Y, 1.16)), ((1.87, -0.68, 0.30), (3.13, 0.68, 1.16)),
         ((3.70, -0.965, 2.72), (3.98, 0.965, 2.874)),
         ((PUMP_X0, -1.225, 0.605), (PUMP_X1, 1.225, 2.56)), ((PUMP_X0, -0.95, 0.30), (PUMP_X1, 0.95, 0.605)),
         ((-2.455, 0.60, 0.52), (BODY_X1, BODY_Y, 0.62)), ((-2.455, -BODY_Y, 0.52), (BODY_X1, -0.60, 0.62)),
         ((BODY_X0, -BODY_Y, 0.52), (-3.745, BODY_Y, 1.80)), ((-3.745, -BODY_Y, 1.18), (-2.455, BODY_Y, 1.80)),
         ((-1.38, 0.0, 0.62), (BODY_X1, BODY_Y, 2.606)), ((-2.455, 0.0, 0.62), (-1.38, 0.62, 2.606)), ((-2.455, 0.62, 2.20), (-1.38, BODY_Y, 2.606)),
         ((-2.455, -BODY_Y, 0.62), (-1.38, 0.0, 1.80)), ((-1.38, -0.62, 0.62), (BODY_X1, 0.0, 1.80)), ((-1.38, -BODY_Y, 1.66), (BODY_X1, -0.62, 1.80)),
         ((BODY_X0, -0.95, 1.80), (-0.28, BODY_Y, 2.606)), ((-4.30, -1.18, 1.84), (-0.36, -0.95, 2.41)),
         ((TAIL_X, -1.235, 0.44), (BODY_X0, 1.235, 0.560)), ((-4.6, -0.55, 0.36), (3.13, 0.55, 0.62)),
         ((-4.02, 0.80, 2.606), (-0.85, 1.23, 2.81))]
    for s in (1, -1):
        for xa, xb in ((3.21, 4.00), (1.06, 1.80)):
            b.append(((xa, s * 0.93, 0.405), (xb, s * 1.235, 0.432)))
        b.append(((PUMP_X0 + 0.01, s * 0.96, 0.462), (PUMP_X1 - 0.01, s * 1.25, 0.492)))
        b.append(((FA - 0.40, s * 0.87, 0.0), (FA + 0.40, s * 1.22, 1.06)))
        b.append(((RA - 0.40, s * 0.60, 0.0), (RA + 0.40, s * 1.23, 1.06)))
        b.append(((4.19, s * 1.44, 1.62), (4.29, s * 1.69, 2.38)))
    for x, y, z in ANCHORS.values():
        f = 1 if x > 0 else -1
        b.append(((x - f * 0.62, y - 0.014, z - 0.066), (x + f * 0.066, y + 0.014, z + 0.07)))
    return b


def kits():
    """For td_fire_bake.py: what to unwrap, bake and export."""
    K, G, M, counts = build()
    return [("SM_FireEngine", K), ("SM_FireEngine_Glass", G), ("SM_FireEngine_Mast", M)], counts


def arrange(obs):
    for o in obs:
        if o.name.startswith("SM_FireEngine_Mast"):
            o.location = MAST_AT


def sockets():
    """For the game, per mesh: name: (x, y, z, yaw) in metres and degrees, X pointing where the thing faces."""
    eng = {k: (*v, 0.0 if v[0] > 0 else 180.0) for k, v in ANCHORS.items()}
    eng.update({"Mast": (*MAST_AT, 0.0), "Light_HeadL": (4.33, 0.80, 1.07, 0.0), "Light_HeadR": (4.33, -0.80, 1.07, 0.0),
                "Light_BarL": (4.06, 0.45, 2.90, 0.0), "Light_BarR": (4.06, -0.45, 2.90, 0.0),
                "Light_BeaconL": (-4.23, 1.08, 2.92, 180.0), "Light_BeaconR": (-4.23, -0.93, 2.92, 180.0),
                "Light_SceneL": (1.82, 1.20, 2.80, 90.0), "Light_SceneR": (1.82, -1.20, 2.80, -90.0), "Light_SceneRear": (-4.56, 0.0, 2.28, 180.0),
                "Light_Panel": (0.34, 1.36, 2.03, -90.0), "Light_Cab": (2.40, 0.0, 2.50, 0.0), "Light_CompL": (-1.91, 1.02, 2.02, 90.0), "Light_CompR": (-0.84, -1.02, 1.50, -90.0),
                "Stand_Panel": (0.34, 1.95, 0.0, -90.0), "Stand_Tailboard": (-4.60, 0.0, 0.56, 0.0), "Siren": (4.58, 0.80, 0.925, 0.0), "Exhaust": (-2.10, -1.26, 0.37, -90.0)})
    return {"SM_FireEngine": eng}


def hulls(name):
    if name == "SM_FireEngine":
        return collision()
    if name == "SM_FireEngine_Mast":
        return [((-0.16, -0.11, 0.0), (0.16, 0.11, 0.24)), ((-0.06, -0.06, 0.24), (0.06, 0.06, 2.7))]
    return []


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    L.clear()
    K, G, M, counts = build()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(len(f) - 2 for f in K.f), "glass": sum(len(f) - 2 for f in G.f)}))
