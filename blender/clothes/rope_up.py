"""python3 rope_up.py : the same kit while she climbs: the ascender is in her right hand, its cord runs down to a loop of webbing under both boots. The pieces are written so that they are right in
AS_TD_Lena_Climbs (cast/loops45.py: hand and feet keep their directions there and go up and down together); in any other pose they are not. -> out/lenar_{upasc,upcord,mudwebu}.pkl"""
import sys, os, pickle, numpy as np
sys.path[:0] = ["/home/claude/work/cast", "/home/claude/work/cloth", "/home/claude/work/hands", "/home/claude/work/gear"]
FBX = "/home/claude/work/cast/MH_Lena_Body.fbx"; sys.argv = ["loops45.py", FBX, "climbs"]; import loops45 as L
os.chdir("/home/claude/work/cloth"); from gear_light import lighten
Q = pickle.load(open("out/lenar_mudweb0.pkl", "rb")); names = Q["names"]; t0 = 0.55; _, G, T, _ = L.solve(t0); O, zf = L.PLACES["ascender"].copy(), L.PLACES["feet"][2]; ix = {n: i for i, n in enumerate(names)}
def back(P, W):
    """Where a point has to lie at rest so that its bones carry it to P."""
    P = np.asarray(P, float); out = np.zeros_like(P); use = [n for n in names if W[:, ix[n]].max() > 1e-6]
    A = np.zeros((len(P), 3, 3)); c = np.zeros((len(P), 3))
    for n in use: w = W[:, ix[n]]; A += w[:, None, None] * G[n][None]; c += w[:, None] * T[n][None]
    print("worst determinant %.2f" % np.abs(np.linalg.det(A)).min()); return np.linalg.solve(A, (P - c)[..., None])[..., 0]
def on(n, **k):
    W = np.zeros((n, len(names)))
    for a, w in k.items(): W[:, ix[a]] = w
    return W
# the ascender: its own rope along z, x to the climber; hers is held in the right hand, so it is the mirror image
M = np.column_stack([[0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0]]); D = pickle.load(open("/home/claude/work/gear/out_HandAscender.pkl", "rb")); full = sum(len(p["T"]) for p in D["parts"]); parts = []
for p in D["parts"]:
    q = min(1.0, 12000 / full); v, t, c = lighten(p["V"].astype(float) / 1000, np.asarray(p["T"]), p["UV"][p["T"]].astype(float), np.asarray(p["N"], float), q) if q < 0.9 else (p["V"] / 1000, p["T"], p["UV"][p["T"]]); v = v @ M.T + O; W = on(len(v), hand_r=1.0); parts.append(dict(V=back(v, W), T=np.asarray(t)[:, ::-1], UV=np.asarray(c)[:, ::-1], W=W))
pickle.dump(dict(parts=parts, names=names, name="Gear_HandAscender", density=1), open("out/lenar_upasc.pkl", "wb"), protocol=4)
nz = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def tube(P, r, seg, W, u=(0.76, 0.99)):
    P = np.asarray(P, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); a = nz(np.cross(t[0], [0.31, 0.77, 0.55])); A = [a]
    for i in range(1, len(P)): a = A[-1] - (A[-1] @ t[i]) * t[i]; A.append(nz(a))
    A = np.array(A); B = np.cross(t, A); g = np.linspace(0, 2 * np.pi, seg + 1); V = (P[:, None] + r * (np.cos(g)[None, :, None] * A[:, None] + np.sin(g)[None, :, None] * B[:, None])).reshape(-1, 3); m = seg + 1
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); UV = np.stack(np.meshgrid(np.linspace(u[0], u[1], m), l / (2 * np.pi * r) * (u[1] - u[0])), -1).reshape(-1, 2); F = []
    for i in range(len(P) - 1):
        for k in range(seg): q = i * m + k; F += [(q, q + m, q + 1), (q + 1, q + m, q + m + 1)]
    F = np.array(F); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = np.repeat(P, m, 0)[F].mean(1); F = F if (n * (V[F].mean(1) - c)).sum() > 0 else F[:, ::-1]; W = np.repeat(W, m, 0); return dict(V=back(V, W), T=F, UV=UV[F], W=W)
def band(P, S, w, th, W, u=(0.505, 0.745)):
    """Webbing along P, S: the direction of its width."""
    P, S = np.asarray(P, float), np.asarray(S, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); S = S - (S * t).sum(1, keepdims=True) * t; S /= np.linalg.norm(S, axis=1, keepdims=True); N = np.cross(t, S)
    ring = [(-w / 2, -th / 2), (w / 2, -th / 2), (w / 2, th / 2), (-w / 2, th / 2), (-w / 2, -th / 2)]; us = [u[0], u[1], u[1], u[0], u[0]]; V = np.stack([P + S * a + N * b for a, b in ring], 1).reshape(-1, 3); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / w * (u[1] - u[0]); UV = np.stack([np.tile(us, len(P)), np.repeat(l, 5)], 1); F = []
    for i in range(len(P) - 1):
        for k in range(4): q = i * 5 + k; F += [(q, q + 5, q + 1), (q + 1, q + 5, q + 6)]
    F = np.array(F); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = np.repeat(P, 5, 0)[F].mean(1); F = F if (n * (V[F].mean(1) - c)).sum() > 0 else F[:, ::-1]; W = np.repeat(W, 5, 0); return dict(V=back(V, W), T=F, UV=UV[F], W=W)
def smooth(P, n):
    from scipy.interpolate import splev, splprep
    tck, _ = splprep(np.asarray(P, float).T, s=0, k=3); return np.stack(splev(np.linspace(0, 1, n), tck), 1)
eye = O + M @ np.array([-0.009, -0.032, -0.170]); K = np.array([0.0, -0.272, zf + 0.215]); web = []
s = np.linspace(0, 1, 26); P = eye + (K - eye) * s[:, None]; P[:, 0] += 0.004 * np.sin(s * 9); W = on(26, hand_r=1 - s); W[:, ix["foot_r"]] = s / 2; W[:, ix["foot_l"]] = s / 2; web.append(tube(P, 0.0031, 9, W))
a = np.linspace(0, 2 * np.pi, 21); q = np.stack([eye[0] + 0.012 * np.cos(a), eye[1] + 0.003 * np.sin(a), eye[2] + 0.004 + 0.015 * np.sin(a)], 1); web.append(tube(q, 0.0031, 8, on(21, hand_r=1.0)))       # through its eye, and a knot below
for c_, hi, bones in ((eye - [0, 0, 0.030], 0.030, dict(hand_r=1.0)), (K + [0, 0, 0.012], 0.036, dict(foot_r=0.5, foot_l=0.5))):
    a = np.linspace(0, 8 * np.pi, 50); q = np.stack([c_[0] + 0.0052 * np.cos(a), c_[1] + 0.0052 * np.sin(a), c_[2] + (a / a[-1] - 0.5) * hi], 1); web.append(tube(q, 0.0030, 7, on(50, **bones)))
so = zf - 0.089; y = -0.290                                                                       # under the arch of both boots
P = smooth([K, (0.040, y + 0.012, zf + 0.130), (0.100, y, zf + 0.020), (0.112, y, zf - 0.050), (0.098, y, so - 0.002), (0.055, y, so - 0.006), (0.0, y, so - 0.003), (-0.055, y, so - 0.006), (-0.098, y, so - 0.002), (-0.112, y, zf - 0.050), (-0.100, y, zf + 0.020), (-0.040, y + 0.012, zf + 0.130), K], 70)
wl = np.clip(0.5 + P[:, 0] / 0.06, 0, 1); W = on(70); W[:, ix["foot_l"]] = wl; W[:, ix["foot_r"]] = 1 - wl; web.append(band(P, np.tile([0, 1.0, 0], (70, 1)), 0.025, 0.0032, W))
Q["parts"] = Q["parts"] + web; pickle.dump(Q, open("out/lenar_mudwebu.pkl", "wb"), protocol=4); print("ascender %d, webbing %d triangles" % (sum(len(p["T"]) for p in parts), sum(len(p["T"]) for p in web)))
