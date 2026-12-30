"""THE DROP - mission 4.3: what Eli's own hands wear under water. The arms of the first person stay the mesh they are (export/Eli/SKM_EliArms.fbx); these are other pictures for its slots.
python3 td_lake43_gloves.py        writes export/lake43/T_Dive_Glove_*, T_Dive_Sleeve_* (2048, for the slots M_Eli_Gloves and M_Eli_Sleeves) and T_Dive_Neo_* (512, repeats, for the bare fingertips of the slot
M_Eli_Skin, which have the UVs of his body)

Gloves of 5 mm neoprene, black, their palms coated grey and worn; sleeves of a black membrane dry suit. The big folds come out of the pictures that the arms wear now, everything fine is new.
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

import td_sump42_dive as D  # noqa: E402,F401
from td_sump42_dive import F, G, K, SILT, TAU, fbm, sm, unit  # noqa: E402

ELI = os.environ.get("TD_ELI", os.path.normpath(os.path.join(HERE, "..", "..", "export", "Eli")))
W = 2048
TINT = np.array([0.46, 0.47, 0.60], F)                                                 # M_Eli_Gloves multiplies its picture by this (td_ue_eli_arms.py)


def arms():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ELI, "SKM_EliArms.fbx"))
    o = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    m = o.data
    m.calc_loop_triangles()
    V = np.array([o.matrix_world @ v.co for v in m.vertices]) * 1000
    T, L, S = (np.array([getattr(t, k) for t in m.loop_triangles]) for k in ("vertices", "loops", "material_index"))
    U = np.array([d.uv for d in m.uv_layers[0].data])[L]
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    a = next(a for a in bpy.data.objects if a.type == "ARMATURE")
    return V[T], unit(N)[T], U, S, [s.name.split(".")[0] for s in o.material_slots], {b.name: np.array(a.matrix_world @ b.head_local) * 1000 for b in a.data.bones}


def sheet(P, N, U):
    """Place and normal of every texel."""
    a, b, t = np.zeros((W * W, 3), F), np.zeros((W * W, 3), F), np.empty(W * W, np.int32)
    uv, p, n = (np.ascontiguousarray(x, F) for x in (U, P, N))
    G.R.raster(G._p(uv), G._p(p), G._p(n), len(p), W, W, G.cf(2.0), G._p(a), G._p(b), G._p(t))
    i = np.where(t >= 0)[0]
    return i, a[i], unit(b[i]).astype(F)


def old(name, kind):
    im = cv2.imread(os.path.join(ELI, "T_Eli_%s_%s.png" % (name, kind)), cv2.IMREAD_COLOR)[..., ::-1]
    return cv2.resize(im, (W, W), interpolation=cv2.INTER_AREA).astype(F) / 255


def spread(im, i):
    from scipy import ndimage
    b = np.ones(W * W, bool)
    b[i] = False
    k = ndimage.distance_transform_edt(b.reshape(W, W), return_distances=False, return_indices=True)
    return im[k[0], k[1]]


def full(i, v, fill=0.0):
    o = np.full((W * W,) + v.shape[1:], fill, F)
    o[i] = v
    return o.reshape((W, W) + v.shape[1:])


def write(name, c, ao, r, n, i=None):
    """n: x, y, z with green the way the arms' pictures have it."""
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    for k, im in (("BC", G.to_srgb(np.clip(c, 0, 1))), ("ORM", np.stack([ao, np.clip(r, 0.05, 1), 0 * r], -1)), ("N", n * 0.5 + 0.5)):
        im = spread(im, i) if i is not None else im
        cv2.imwrite(os.path.join(K.OUT, "T_Dive_%s_%s.png" % (name, k)), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)[..., ::-1])


def bumps(h, mm):
    """A height in millimetres as a tilt; mm: how large a texel is."""
    dx, dy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 / mm, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 / mm
    return np.stack([-dx, -dy], -1)


def lay(c, m, col):
    return c + (np.asarray(col, F) - c) * np.clip(m, 0, 1)[..., None]


def folds(name, px, much):
    n = old(name, "N") * 2 - 1
    return np.stack([cv2.GaussianBlur(n[..., k], (0, 0), px) for k in (0, 1)], -1) * much


def scratches(seed, n, long, bright=(0.2, 0.9)):
    r = np.random.default_rng(seed)
    s = np.zeros((W, W), np.uint8)
    for _ in range(n):
        x, y, a, le = r.uniform(0, W), r.uniform(0, W), r.uniform(0, TAU), math.exp(r.uniform(math.log(long[0]), math.log(long[1])))
        cv2.line(s, (int(x), int(y)), (int(x + le * math.cos(a)), int(y + le * math.sin(a))), int(255 * r.uniform(*bright)), 1, cv2.LINE_AA)
    return s.astype(F) / 255


def glove(P, N, U, B):
    i, p, n = sheet(P, N, U)
    pal = np.zeros(len(i), F)
    for sd, sg in (("l", 1), ("r", -1)):
        f, a = B["middle_01_" + sd] - B["hand_" + sd], B["index_01_" + sd] - B["pinky_01_" + sd]
        k = (p[:, 0] * sg) > 0
        v = unit(np.cross(f, a) * sg)
        pal[k] = n[k] @ v.astype(F)
    n1, n2, n3 = fbm(p, 40, 1, 4), fbm(p, 9, 2, 4), fbm(p, 1.1, 3, 3)
    mm = 0.36
    A, X1, X2, X3 = (full(i, v) for v in (pal, n1, n2, n3))
    A = spread(A, i)
    palm = sm(0.22, 0.30, A)
    neo = np.array([0.0125, 0.0130, 0.0140], F)
    c = np.broadcast_to(neo, (W, W, 3)) * (1 + 0.10 * X2 + 0.10 * X3)[..., None]
    c = lay(c, sm(-0.1, 0.8, X1 + 0.7 * X2 + 0.3 * X3) * 0.30, (0.036, 0.036, 0.037))                                                          # the nylon on it has gone grey
    y, x = np.mgrid[0:W, 0:W].astype(F)
    dot = sm(0.62, 0.40, np.hypot((x / 8.4 + 0.5 * (np.floor(y / 7.3) % 2)) % 1 - 0.5, (y / 7.3) % 1 - 0.5) * 2)                                 # small printed knobs, worn off where he grips
    grey = np.array([0.074, 0.074, 0.072], F) * (1 + 0.10 * X1 + 0.10 * X2)[..., None]
    worn = sm(-0.10, 0.55, X1 + 0.8 * X2 + 0.35 * X3 + 0.9 * sm(0.70, 0.97, A) - 0.35)
    g = lay(grey, worn * 0.75, (0.128, 0.126, 0.120))
    g = lay(g, dot * (1 - worn) * 0.70, (0.030, 0.030, 0.030))
    c = lay(c, palm, 0) + g * palm[..., None]
    seam = np.exp(-((A - 0.26) / 0.055) ** 2)
    c = lay(c, seam * 0.7, (0.010, 0.010, 0.011))
    s = scratches(4, 5200, (4, 60))
    c = lay(c, s * 0.40 * (0.4 + 0.6 * palm), (0.105, 0.102, 0.095))
    ao = old("Gloves", "ORM")[..., 0]
    ao = cv2.GaussianBlur(ao, (0, 0), 2.0)
    c = lay(c, sm(0.80, 0.45, ao + 0.10 * X2) * 0.45, SILT * 0.35)
    r = 0.90 + 0.03 * X2 - 0.06 * palm * (1 - worn) * dot
    h = 0.05 * X3 + 0.10 * palm * dot * (1 - worn) + 0.30 * seam - 0.03 * s + 0.05 * X2
    t = folds("Gloves", 3.2, 0.85) + bumps(h, mm) * [1, 1]
    write("Glove", c / TINT, ao, r, np.concatenate([t, np.ones((W, W, 1), F)], -1), i)
    print("glove: %.0f%% of the sheet, %.0f%% palm" % (100 * len(i) / W / W, 100 * (pal > 0.26).mean()))


def sleeve(P, N, U):
    i, p, n = sheet(P, N, U)
    n1, n2, n3 = (spread(full(i, v), i) for v in (fbm(p, 90, 11, 4), fbm(p, 15, 12, 4), fbm(p, 1.4, 13, 3)))
    y, x = np.mgrid[0:W, 0:W].astype(F) / W
    c = np.array([0.0150, 0.0152, 0.0165], F) * (1 + 0.10 * n1 + 0.08 * n2 + 0.05 * n3)[..., None]
    q = np.stack([x * W, y * W, 0 * x], -1).reshape(-1, 3)
    cr = np.zeros((W, W), F)                                                            # membrane cloth breaks into small flat faces between sharp folds
    for cell, amp, sd in ((66.0, 1.0, 21), (37.0, 0.62, 22), (19.0, 0.34, 23)):
        cr += amp * np.abs(fbm(q, cell, sd, 2)).reshape(W, W)
    high = cv2.GaussianBlur(cr, (0, 0), 2.0)
    high = sm(0.55, 1.5, (high - high.mean()) / high.std() + 0.25 * n3)                  # rubbed grey where it stands up
    c = lay(c, high * sm(-0.3, 0.7, n1 + 0.5 * n2) * 0.35, (0.055, 0.055, 0.055))
    c = lay(c, sm(0.0, 0.9, n1 + 0.7 * n2 + 0.2 * n3) * 0.35, SILT * 0.38)
    s = scratches(6, 3600, (5, 90))
    c = lay(c, s * 0.35, (0.070, 0.069, 0.066))
    pad = np.maximum(*(sm(0.004, 0.0, np.maximum(np.abs(x - u) - 0.040, np.abs(y - v) - 0.125)) for u, v in ((0.125, 0.368), (0.625, 0.358))))      # over the elbow a second layer, ribbed
    rib = np.sin(y * W * TAU / 9.0)
    c = lay(c, pad * 0.85, np.array([0.030, 0.030, 0.031], F))
    c = lay(c, pad * sm(0.2, 0.9, rib) * sm(-0.3, 0.6, n1 + n2) * 0.6, (0.075, 0.074, 0.070))
    tape = np.maximum(sm(0.0035, 0.0025, np.abs(x - 0.247)), sm(0.0035, 0.0025, np.abs(x - 0.747))) * (y < 0.67)                                  # the taped seam
    c = lay(c, tape * 0.6, (0.026, 0.026, 0.028))
    cuff = sm(0.655, 0.675, y)                                                          # what shows inside the cuffs: the neoprene of the seal
    c = lay(c, cuff, np.array([0.0125, 0.0130, 0.0140], F))
    ao = cv2.GaussianBlur(old("Sleeves", "ORM")[..., 0], (0, 0), 2.0)
    r = 0.72 + 0.05 * n2 + 0.10 * pad + 0.16 * cuff + 0.06 * s
    h = (1 - cuff) * 0.75 * cr + pad * 0.10 * rib + 0.25 * tape + 0.02 * n3
    t = folds("Sleeves", 7.0, 0.9) + bumps(cv2.GaussianBlur(h.astype(F), (0, 0), 0.8), 0.42)
    write("Sleeve", c, ao, r, np.concatenate([t, np.ones((W, W, 1), F)], -1), i)
    print("sleeve: %.0f%% of the sheet" % (100 * len(i) / W / W))


def neoprene():
    """A patch that repeats, for the fingertips."""
    w = 512
    f = np.fft.fftfreq(w)
    k = f[:, None] ** 2 + f[None] ** 2
    r = np.random.default_rng(9)

    def field(cell):
        g = np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(w, w))) * np.exp(-2 * (np.pi * cell * 0.45) ** 2 * k)))
        return (g / g.std()).astype(F)
    a, b, d = field(70), field(16), field(2.2)
    c = np.array([0.0135, 0.0140, 0.0150], F) * (1 + 0.10 * b + 0.10 * d)[..., None]
    c = lay(c, sm(-0.2, 1.4, a + 0.6 * b) * 0.45, (0.050, 0.050, 0.050))
    h = 0.05 * d + 0.05 * b
    t = np.concatenate([bumps(np.tile(h, (3, 3)), 0.3)[w:2 * w, w:2 * w], np.ones((w, w, 1), F)], -1)
    write("Neo", c / TINT, np.ones((w, w), F), 0.90 + 0.03 * b, t)


def main():
    P, N, U, S, names, B = arms()
    k = S == names.index("M_Eli_Gloves")
    glove(P[k], N[k], U[k], B)
    k = S == names.index("M_Eli_Sleeves")
    sleeve(P[k], N[k], U[k])
    neoprene()


if __name__ == "__main__":
    main()
