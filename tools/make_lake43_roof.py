# THE DROP - mission 4.3: the roof over the lake as a map of heights, and the lights that hang from it. Both come from here, so that what glows sits where the rock has an edge.
# Writes T_Lake43_Height.png (16 bit, 0 = -4 m, 65535 = +28 m over the water) and T_Lake43_Stars.png (R: how bright, G: when it dares again, 0 to 1, B: how green).
# The map: x -84 to 56 m from left to right, y -37 to 33 m from top to bottom; the pipe stands at 0, 0.
import sys, numpy as np
from scipy import ndimage as nd
import cv2
OUT = sys.argv[1] if len(sys.argv) > 1 else "tex"
X0, X1, Y0, Y1 = -84.0, 56.0, -37.0, 33.0
W, H = 2048, 1024
R = np.random.default_rng(43)
x = np.linspace(X0, X1, W, endpoint=False) + (X1 - X0) / W / 2
y = np.linspace(Y0, Y1, H, endpoint=False) + (Y1 - Y0) / H / 2
X, Y = np.meshgrid(x, y)

def noise(size, seed, w=W, h=H):
    """Smooth noise with a grain of about size metres, -1 to 1."""
    g = np.random.default_rng(seed).normal(size=(max(4, int(70 / size) + 3), max(4, int(140 / size) + 3))).astype(np.float32)
    n = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
    return n / (np.abs(n).max() + 1e-6)

# ---- the shape
wob = 0.05 * noise(22, 1) + 0.03 * noise(8, 2)
r = np.sqrt(((X + 14) / 70) ** 2 + ((Y + 2) / 35) ** 2) + wob
dome = 15.5 + 8.5 * np.clip(1 - r ** 2, 0, 1) ** 0.7 + 2.2 * noise(18, 3) + 0.9 * noise(6, 4)
# two sets of joints, along which the water has eaten its way up
for ang, gap, off, deep in ((0.42, 17.0, 3.0, 2.6), (1.93, 23.0, 8.0, 1.9)):
    u = X * np.cos(ang) + Y * np.sin(ang) + 2.2 * noise(14, int(ang * 100)) + off
    d = np.abs((u + gap / 2) % gap - gap / 2)
    dome += deep * np.exp(-(d / 0.85) ** 2) * np.clip(0.55 + 0.9 * noise(11, int(ang * 100) + 1), 0, 1)
# it breaks off along the beds
bed = 0.95
t = (dome + 0.35 * noise(30, 9)) / bed
f = t - np.floor(t)
roof = (np.floor(t) + np.clip((f - 0.72) / 0.28, 0, 1) ** 2 * (3 - 2 * np.clip((f - 0.72) / 0.28, 0, 1))) * bed
roof += 0.10 * noise(1.6, 12) + 0.05 * noise(0.7, 13)
# and comes down into the water all round
edge = np.clip((0.985 - r) / 0.085, 0, 1)
height = -3.5 + (roof + 3.5) * edge ** 0.42
height = np.where(r > 0.985, -3.5, height).astype(np.float32)

# ---- the lights
px = (X1 - X0) / W
gy, gx = np.gradient(nd.gaussian_filter(height, 1.2), px)
steep = np.clip(np.hypot(gx, gy) / 2.2, 0, 1)
far = np.hypot(X, Y)
dens = np.clip((height - 6.0) / 9.0, 0, 1) ** 1.3                        # they have come down after the water, and have not got to the bottom yet
clump = np.clip(0.55 + 0.75 * noise(5.0, 21) + 0.55 * noise(1.7, 22), 0, 1.6) ** 2
dens *= (0.25 + clump) * (1.0 + 3.0 * steep)
dens *= np.clip(0.85 + 1.4 * noise(16, 23), 0.05, 1.5)                    # and there are poor parts of the town
ring = np.clip((far - 3.3) / 0.5, 0, 1) * (1 + 3.2 * np.exp(-((far - 5.2) / 2.6) ** 2))
dens *= ring
for cx, cy, rad in ((-52, 9, 3.6), (22, -17, 2.8), (-28, -21, 2.4)):       # where it drips
    dens *= np.clip((np.hypot((X - cx) * 0.6, Y - cy) - rad * (0.8 + 0.4 * noise(3, abs(int(cx))))) / 1.4, 0.0, 1)
p = dens / dens.sum()
N = 34000
pick = R.choice(W * H, size=int(N * 1.35), p=p.ravel())
sx = x[pick % W] + R.uniform(-0.5, 0.5, pick.size) * px
sy = y[pick // W] + R.uniform(-0.5, 0.5, pick.size) * px
cell = {}
keep = []
for i in range(pick.size):                                                 # no two closer than a hand
    k = (int(sx[i] // 0.09), int(sy[i] // 0.09))
    if k in cell: continue
    cell[k] = i; keep.append(i)
    if len(keep) >= N: break
sx, sy = sx[keep], sy[keep]
n = sx.size
SW, SH = 4096, 2048
s = (X1 - X0) / SW
U, V = (sx - X0) / s, (sy - Y0) / s
bright = np.clip(np.exp(R.normal(-1.25, 0.68, n)), 0.07, 1.0)              # many faint ones, a few that one could read by
size = 0.55 + 0.45 * bright
when = np.clip(R.beta(1.7, 1.5, n), 0.02, 0.98)
green = R.uniform(0, 1, n)
img = np.zeros((SH, SW, 3), np.float32)
near = np.full((SH, SW), 1e9, np.float32)
for i in range(n):
    u0, v0 = int(U[i]), int(V[i])
    for v in range(max(0, v0 - 4), min(SH, v0 + 5)):
        for u in range(max(0, u0 - 4), min(SW, u0 + 5)):
            d2 = (u + 0.5 - U[i]) ** 2 + (v + 0.5 - V[i]) ** 2
            a = bright[i] * np.exp(-d2 / (2 * size[i] ** 2))
            if a > img[v, u, 0]: img[v, u, 0] = a
            if d2 < near[v, u]: near[v, u] = d2; img[v, u, 1] = when[i]; img[v, u, 2] = green[i]
cv2.imwrite(OUT + "/T_Lake43_Height.png", np.clip((height + 4.0) / 32.0 * 65535, 0, 65535).astype(np.uint16))
cv2.imwrite(OUT + "/T_Lake43_Stars.png", np.clip(img[:, :, ::-1] * 255 + 0.5, 0, 255).astype(np.uint8))
print("roof from %.1f to %.1f m, middle %.1f; %d lights; at the pipe none within %.1f m; lit share %.4f" % (height[r < 0.7].min(), height.max(), np.median(height[r < 0.8]), n, np.hypot(sx, sy).min(), img[:, :, 0].mean()))
