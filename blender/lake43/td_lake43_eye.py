"""THE DROP - mission 4.3 "DW-3": the borehole camera that Owen Carrick lets down through the thin pipe, and its cable.
python3 td_lake43_eye.py        writes export/lake43/SM_Lake43_Eye.fbx, SM_Lake43_Cable.fbx, T_Lake43_Eye_* (2048) and T_Lake43_Cable_* (256 x 2048, one metre of cable, repeats)

Millimetres. Eye: the origin is the middle of the lens, it looks along +x; the housing stands upright on an axis 10 mm behind the lens (x -10, y 0), 44 mm thick, 310 long, from z -22 to +288. Inside the pipe
(53 mm clear) its springs are at the wall. Slots: Eye (its own sheet), Lamp (24 small lamps round the lens), Dome (the glass). Cable: the origin is its lower end, it goes straight up for 20 m; it belongs at
(-10, 0, 286) of the camera. Slot Cable, a mark every metre.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["TD_BELOW22_OUT"] = os.path.normpath(os.path.join(HERE, "..", "..", "export", "lake43"))
sys.path.insert(0, os.path.join(HERE, "..", "sump42"))
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import td_sump42_dive as D  # noqa: E402
from td_sump42_dive import AXIS, F, G, K, PI, SILT, TAU, V3, fbm, rot, sm, spline, strap  # noqa: E402

K.PREFIX = "Lake43"
rng = np.random.default_rng
AX = V3(-10, 0, 0)                                                                    # the housing's axis
LIME = np.array([0.370, 0.352, 0.305], F)


def eye(m):
    k = dict(obj="Eye")
    up = rot((0, 0, 1), 180)                                                            # the seams lie behind
    lathe = lambda part, prof, n=44, **q: m.lathe(part, prof, n, up, AX, **{**k, "smooth": 32, **q})                                       # noqa: E731
    # from the dome upwards
    lathe("steel", [(18.4, 26.0), (21.5, 26.0), (22.0, 26.6), (22.0, 34.6), (21.6, 35.2), (20.4, 35.2)], dens=1.6)
    for a in np.arange(3) * TAU / 3 + 0.5:                                              # three flats for a spanner, a hole in each
        m.lathe("dark", [(1.5, 0.1), (0.01, 0.1)], 12, np.column_stack([V3(-math.sin(a), math.cos(a), 0), V3(0, 0, 1), V3(math.cos(a), math.sin(a), 0)]), AX + V3(22 * math.cos(a), 22 * math.sin(a), 30.6), dens=1.2, **k)
    lathe("rubber", [(20.4, 35.2), (21.3, 35.7), (21.5, 36.5), (21.3, 37.3), (20.4, 37.8)], dens=1.2, smooth=60)
    lathe("steel", [(20.4, 37.8), (21.6, 37.8), (22.0, 38.3), (22.0, 66.5), (21.6, 67.0), (20.6, 67.0)], dens=1.2)
    lathe("plastic", [(20.6, 67.0), (22.0, 67.2), (22.0, 69.8), (20.8, 70.0)], dens=1.2)
    lathe("brass", [(20.8, 70.0), (22.3, 70.1), (22.6, 70.6), (22.6, 78.4), (22.3, 78.9), (20.8, 79.0)], dens=1.5)
    lathe("plastic", [(20.8, 79.0), (22.0, 79.2), (22.0, 81.8), (20.6, 82.0)], dens=1.2)
    lathe("steel", [(20.6, 82.0), (21.6, 82.0), (22.0, 82.5), (22.0, 150.0), (22.0, 206.0), (22.0, 261.0), (21.4, 263.0), (15.6, 275.0), (11.4, 279.4), (10.2, 280.0)], dens=1.0)
    lathe("steel", [(10.2, 279.8), (10.8, 280.2), (10.8, 286.4), (9.6, 287.6), (5.0, 288.0), (4.2, 288.0)], 6, dens=1.2, smooth=20)
    lathe("rubber", [(6.4, 287.6), (6.6, 288.6), (5.6, 293.0), (4.9, 300.0), (4.4, 306.0), (4.05, 306.4)], 18, dens=1.0, smooth=60)
    # two collars and the springs between them
    for z, h in ((117.0, 13.0), (226.0, 13.0)):
        lathe("steel", [(22.0, z), (23.0, z + 0.2), (23.4, z + 0.8), (23.4, z + h - 0.8), (23.0, z + h - 0.2), (22.0, z + h)], dens=1.4)
        for a in np.arange(4) * TAU / 4:
            M = np.column_stack([V3(-math.sin(a), math.cos(a), 0), V3(0, 0, 1), V3(math.cos(a), math.sin(a), 0)])
            m.lathe("screw", [(2.5, -0.3), (2.5, 0.5), (2.1, 0.8), (1.25, 0.8), (1.25, -0.2), (0.01, -0.2)], 14, M, AX + V3(23.4 * math.cos(a), 23.4 * math.sin(a), z + h / 2), dens=1.6, smooth=40, **k)
    s = np.linspace(0, 1, 26)
    for a in np.arange(4) * TAU / 4 + PI / 4:
        r = 23.75 + 2.35 * np.sin(PI * np.clip((s - 0.06) / 0.88, 0, 1)) ** 0.8
        P = AX + np.column_stack([r * math.cos(a), r * math.sin(a), 118.5 + s * 119.0])
        strap(m, "Eye", "spring", P, V3(-math.sin(a), math.cos(a), 0), 6.5, 0.7, 1.4)
    # what is under the glass: the camera's head in its fork
    X = AXIS["+x"]
    k2 = dict(obj="Eye")
    m.lathe("head", [(0.01, -13.5), (12.0, -13.5), (16.2, -10.5), (17.2, -7.0), (17.2, 5.6), (16.8, 6.2), (16.3, 6.2), (16.3, 5.4)], 40, X, AX, dens=1.8, smooth=34, **k2)
    m.lathe("board", [(16.3, 5.4), (8.8, 5.4)], 40, X, AX, dens=3.0, **k2)
    m.lathe("head", [(8.8, 5.4), (8.8, 8.2), (8.3, 8.8), (7.5, 8.8), (7.1, 8.2), (6.9, 7.2)], 36, X, AX, dens=2.8, smooth=34, **k2)
    m.lathe("lens", [(6.9, 7.4), (5.6, 8.5), (3.8, 9.4), (1.9, 9.88), (0.01, 10.0)], 30, X, AX, dens=2.6, smooth=70, **k2)
    for i in range(24):
        a = TAU * (i + 0.5) / 24
        m.lathe("led", [(1.15, 0.0), (1.15, 0.7), (0.85, 1.15), (0.01, 1.35)], 9, X, AX + V3(5.35, 12.5 * math.cos(a), 12.5 * math.sin(a)), dens=1.6, smooth=70, **k2)
        m.lathe("solder", [(1.75, 0.0), (1.7, 0.25), (1.1, 0.3)], 8, X, AX + V3(5.36, 12.5 * math.cos(a), 12.5 * math.sin(a)), dens=1.2, smooth=70, **k2)
    for sy in (-1, 1):
        K.bx(m, "Eye", "fork", AX + V3(-3.6, sy * 18.6 - 0.8, -3.6), AX + V3(3.6, sy * 18.6 + 0.8, 27.0), 0.5, dens=1.4)
        m.lathe("screw", [(2.6, 0.0), (2.6, 0.7), (2.1, 1.0), (1.2, 1.0), (1.2, 0.2), (0.01, 0.2)], 14, AXIS["+y"] if sy > 0 else AXIS["-y"], AX + V3(0, sy * 19.35, 0), dens=1.4, smooth=40, **k2)
    m.lathe("dark", [(19.6, 26.2), (0.01, 26.2)][::-1], 36, up, AX, dens=0.7, **k2)
    m.lathe("motor", [(5.0, 14.5), (5.4, 15.0), (5.4, 26.4)][::1], 22, up, AX + V3(-9.5, 6.0, 0), dens=1.2, smooth=34, **k2)
    m.lathe("motor", [(0.01, 14.5), (5.0, 14.5)], 22, up, AX + V3(-9.5, 6.0, 0), dens=1.2, **k2)
    q = np.array([(-13.4, -5, 4), (-16.8, -5, 9), (-16.4, -5, 16), (-13.0, -5, 21), (-10.5, -4, 26.3)], float) + AX
    strap(m, "Eye", "ribbon", spline(q, 24), V3(0, 1, 0), 7.5, 0.35, 1.4)
    # the glass
    a = np.linspace(-PI / 2, 0, 15)
    lathe("dome", [(max(21.6 * math.cos(b), 0.01), 21.6 * math.sin(b)) for b in a] + [(21.6, 13.0), (21.6, 26.2)], 48, dens=1.0, smooth=70)


def cable(long=20000.0, step=400.0):
    """20 m of it. One turn round is u 0 to 1, a metre is v 1."""
    r = rng(8)
    z = np.arange(0, long + 1, step)
    n = 12
    a = np.linspace(0, TAU, n + 1)
    w = np.column_stack([1.3 * np.sin(z / 610) + r.normal(0, 0.25, len(z)), 1.3 * np.cos(z / 740) + r.normal(0, 0.25, len(z))]) * sm(0, 900, z)[:, None]
    V = np.stack([w[:, None, 0] + 4.0 * np.cos(a)[None], w[:, None, 1] + 4.0 * np.sin(a)[None], np.broadcast_to(z[:, None], (len(z), n + 1))], -1) / 1000
    N = np.stack([np.broadcast_to(np.cos(a)[None], V.shape[:2]), np.broadcast_to(np.sin(a)[None], V.shape[:2]), 0 * V[..., 0]], -1)
    U = np.stack([np.broadcast_to(a[None] / TAU, V.shape[:2]), np.broadcast_to(z[:, None] / 1000, V.shape[:2])], -1)
    T = []
    for i in range(len(z) - 1):
        for j in range(n):
            q = i * (n + 1) + j
            T += [(q, q + 1, q + n + 2), (q, q + n + 2, q + n + 1)]
    T = np.array(T)
    me = bpy.data.meshes.new("SM_Lake43_Cable")
    me.from_pydata(V.reshape(-1, 3).tolist(), [], T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.reshape(-1, 2)[T].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(N.reshape(-1, 3)[T].reshape(-1, 3).tolist())
    me.materials.append(bpy.data.materials.new("Cable"))
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.data.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, me.name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    print("SM_Lake43_Cable: %d triangles" % len(T))
    # its skin: yellow, handled, a black band every metre
    w_, h_ = 256, 2048
    x, y = np.meshgrid((np.arange(w_) + 0.5) / w_, (np.arange(h_) + 0.5) / h_)
    p = np.stack([np.cos(x * TAU) * 4, np.sin(x * TAU) * 4, y * 1000], -1).reshape(-1, 3)
    n1, n2, n3 = (fbm(p, c, s, 3).reshape(x.shape) for c, s in ((160.0, 1), (19.0, 2), (1.6, 3)))
    c = np.array([0.270, 0.158, 0.014], F) * (1 + 0.06 * n1 + 0.05 * n2)[..., None]
    lay = lambda c, m_, col: c + (np.asarray(col, F) - c) * np.clip(m_, 0, 1)[..., None]                                                    # noqa: E731
    mm = (1 - y) * 1000                                                                 # the picture's lower edge is v 0
    band = np.maximum(sm(13.0, 12.0, np.abs(mm - 40)), sm(3.0, 2.2, np.abs(mm - 62)))
    c = lay(c, band * np.clip(0.93 + 0.25 * n2, 0, 1), (0.014, 0.014, 0.015))
    s_ = np.zeros((h_, w_), np.uint8)
    q = rng(3)
    for _ in range(420):
        a0, b0, le = q.uniform(0, w_), q.uniform(0, h_), math.exp(q.uniform(1.5, 5.2))
        cv2.line(s_, (int(a0), int(b0)), (int(a0 + q.normal(0, 3)), int(b0 + le)), int(255 * q.uniform(0.2, 0.9)), 1, cv2.LINE_AA)
    s_ = s_.astype(F) / 255
    c = lay(c, s_ * 0.55, (0.150, 0.100, 0.040))
    c = lay(c, sm(-0.1, 0.9, n1 + 0.7 * n2 + 0.3 * n3) * 0.55, SILT * 0.75)
    ro = np.clip(0.50 + 0.08 * n2 + 0.15 * sm(-0.1, 0.9, n1 + 0.7 * n2) + 0.12 * s_, 0.2, 1)
    h = -0.05 * s_ + 0.03 * n2 + 0.01 * n3
    dx, dy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 * (w_ / 25.1), cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 * 2.048
    nn = np.stack([-dx, dy, np.ones_like(h)], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    for k_, im in (("BC", G.to_srgb(np.clip(c, 0, 1))), ("ORM", np.stack([np.ones_like(ro), ro, 0 * ro], -1)), ("N", nn * 0.5 + 0.5)):
        cv2.imwrite(os.path.join(K.OUT, "T_Lake43_Cable_%s.png" % k_), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)[..., ::-1])


def look(im, x, y):
    x, y = np.asarray(x, F), np.asarray(y, F)
    n = -len(x) % 8192
    a = cv2.remap(im.astype(F), np.pad(x, (0, n), constant_values=-9).reshape(-1, 8192), np.pad(y, (0, n), constant_values=-9).reshape(-1, 8192), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return a.reshape(-1)[:len(x)]


def paint(A):
    p, l, q, nn = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 70, 1, 4), fbm(p, 12, 2, 5), fbm(p, 1.1, 3, 4)
    s1, s3 = A.lines(5, 2600, (3, 40), 1.0, 0.4, bright=(0.15, 0.9)), A.lines(7, 2400, (1.5, 8), 1.0, 0.8)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    full = np.ones(A.k, F)
    z = p[:, 2]
    th = np.arctan2(p[:, 1] - AX[1], p[:, 0] - AX[0])
    A.lay(full, (0.018, 0.018, 0.019), 0.7)
    st = q("steel", "spring", "screw")
    grain = fbm(np.column_stack([th * 22 * 5.0, z * 0.12, 0 * z]), 2.2, 9, 3)             # turned on a lathe, then dragged along pipes: fine rings, long scars
    A.lay(st * full, one(0.165, 0.163, 0.156) * (1 + 0.06 * n2 + 0.04 * grain)[:, None], 0.43 + 0.05 * n2, 0.96)
    A.h += q("steel") * 0.012 * np.sin(z * TAU / 0.8)
    scar = np.zeros(A.k, F)
    r = rng(6)
    for i in range(120):                                                                # down the pipe and up again, a hundred times
        a0, z0, le, w_ = r.uniform(-PI, PI), r.uniform(-10, 270), math.exp(r.uniform(2.0, 4.8)), r.uniform(0.10, 0.34)
        d = np.abs((th - a0 - 0.0006 * r.normal() * (z - z0) + PI) % TAU - PI) * 22
        scar = np.maximum(scar, sm(w_ * 1.4, w_ * 0.4, d) * sm(0, 4, z - z0) * sm(0, 6, z0 + le - z) * r.uniform(0.3, 1.0))
    A.lay(st * np.clip(scar + 0.5 * s1 + 0.3 * s3, 0, 1) * 0.75, (0.290, 0.286, 0.275), 0.50, 0.95)
    A.h -= st * (0.05 * scar + 0.02 * s1)
    ring = q("steel") * sm(0.30, 0.10, np.abs(z - 150.0))
    A.lay(ring * 0.9, (0.012, 0.012, 0.012), 0.9, 0.0)
    A.h -= ring * 0.5
    px = 24
    im = Image.new("L", (90 * px, 26 * px), 0)
    dr = ImageDraw.Draw(im)
    f = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/%s.ttf" % n, int(s * px))                                         # noqa: E731
    dr.text((45 * px, 6 * px), "BHC 44", font=f("DejaVuSans-Bold", 7.0), fill=255, anchor="mm")
    dr.text((45 * px, 14 * px), "No. 0317", font=f("DejaVuSansMono", 4.4), fill=255, anchor="mm")
    dr.text((45 * px, 20.5 * px), "500 m  /  50 bar", font=f("DejaVuSansMono", 3.6), fill=255, anchor="mm")
    im = np.asarray(im, F) / 255
    u = ((th + PI / 2 + PI) % TAU - PI) * 22                                             # it reads on the side that a man on her right sees, upright
    v = np.where(q("steel") & (z > 155) & (z < 215), look(im, (u + 45) * px, (198 - z) * px), 0)
    A.lay(sm(0.3, 0.7, v) * np.clip(0.8 + 0.4 * n2 - scar, 0, 1), (0.060, 0.058, 0.054), 0.75, 0.3)
    A.h -= 0.06 * sm(0.3, 0.7, v)
    br = q("brass")
    A.lay(br * full, one(0.240, 0.150, 0.058) * (1 + 0.1 * n2)[:, None], 0.44, 0.95)
    A.lay(br * sm(0.05, 0.5, n2 + 0.4 * n3) * 0.6, (0.090, 0.110, 0.065), 0.8, 0.1)
    A.lay(q("rubber", "plastic") * full, one(0.019, 0.019, 0.020) * (1 + 0.1 * n2)[:, None], 0.66)
    A.lay(q("plastic") * np.clip(0.6 * s1 + 0.6 * edge + scar, 0, 1) * 0.5, (0.085, 0.083, 0.078), 0.75)
    hd = q("head", "fork", "motor")
    A.lay(hd * full, one(0.030, 0.030, 0.032) * (1 + 0.06 * n2)[:, None], 0.46, 0.4)
    A.lay(hd * edge * 0.5, (0.130, 0.128, 0.122), 0.5, 0.6)
    A.lay(q("motor") * full, (0.240, 0.238, 0.230), 0.4, 0.9)
    bo = q("board")
    A.lay(bo * full, one(0.200, 0.204, 0.198) * (1 + 0.03 * n2)[:, None], 0.55)
    A.lay(q("solder") * full, (0.330, 0.330, 0.330), 0.35, 0.9)
    A.lay(q("lens") * full, (0.0065, 0.0055, 0.0125), 0.05)
    A.lay(q("led") * full, (0.500, 0.480, 0.360), 0.30)
    A.lay(q("ribbon") * full, one(0.300, 0.115, 0.020) * (0.8 + 0.3 * (np.sin(l[:, 1] * TAU / 0.8) > 0))[:, None], 0.45)
    A.lay(q("dark") * full, (0.006, 0.006, 0.006), 0.95)
    g = q("dome")
    A.lay(g * full, (0.60, 0.62, 0.61), 0.09)
    A.lay(g * np.clip(0.5 * s1 + 0.7 * s3 * sm(-0.2, 0.5, n1), 0, 1) * 0.8, (0.70, 0.70, 0.69), 0.45)
    # mud: thin where it has been wiped with a thumb, thick behind the collars and in every groove
    out = q("steel", "brass", "rubber", "plastic", "spring", "screw")
    A.lay(out * sm(0.80, 0.35, A.ao + 0.12 * n2) * 0.85, SILT * 0.55, 0.95, 0.0)
    mud = out * np.clip(sm(-0.05, 0.55, n1 + 0.8 * n2 + 0.35 * n3 - 0.6 * scar) * (0.35 + 0.5 * sm(200, 40, z)) + 0.8 * sm(0.45, 0.75, fbm(p, 26, 13, 4) + 0.2 * n3), 0, 1)
    A.lay(mud * 0.85, SILT * (0.85 + 0.12 * n2)[:, None], 0.94, 0.0)
    A.h += mud * (0.10 + 0.08 * n3)
    A.lay(g * sm(0.62, 0.85, fbm(p, 9, 15, 4) + 0.15 * n3) * 0.6, SILT, 0.6)
    A.r = np.clip(A.r, 0.05, 1)


SLOTS = dict(led="Lamp", dome="Dome")


def main():
    M = G.Mesh(cut=300)
    eye(M)
    for i in M.isl:                                                                     # everything is seen from outside its own axis: nothing may be inside out
        if i["part"] in ("steel", "brass", "dome", "plastic") and np.abs(i["P"][..., 2]).max() > 30:
            c, n = i["P"].mean(1) - AX, np.cross(i["P"][:, 1] - i["P"][:, 0], i["P"][:, 2] - i["P"][:, 0])
            assert (n[:, :2] * c[:, :2]).sum() + (n[:, 2] * (c[:, 2] > 262)).sum() > 0, i["part"]
    size = int(os.environ.get("TD_SIZE", "2048"))
    A = G.Atlas(M, size, size, gutter=4, rays=40, far=16.0, name="Eye")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(SLOTS)
    K.save(A, "Eye")
    D.export(A, "Eye", "Eye", "SM_Lake43_Eye")
    cable()


if __name__ == "__main__":
    main()
