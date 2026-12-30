"""THE DROP - the sounds of mission 4.5 "The Way Back Up", all of them made here (no recordings).

    python tools/make_up45_sounds.py [out_dir]          -> export/audio/up45/S_TD_Up45_*.wav, 48 kHz mono, 16 bit

A river that comes over a sill and falls a hundred and forty metres; a bolt that turns; the street under the street with a river in it and a harmonium that nobody plays; a winch, and a morning.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, around, band, band_round, bubbles, drop, noise, put, ring, room, room_round, save, t, wood

HERE = os.path.dirname(os.path.abspath(__file__))
K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "up45")
K.OUT["prefix"] = "S_TD_Up45_"
os.makedirs(K.OUT["dir"], exist_ok=True)
HALL = dict(rt=5.5, bright=1900, long=6.0)
SHAFT = dict(rt=2.2, bright=2200, long=2.6)
STREET = dict(rt=1.0, bright=2600, long=1.3)
CHAPEL = dict(rt=1.7, bright=2300, long=2.2)
AIR = dict(rt=0.5, bright=3000, long=0.7)


def breathes(sec, n, depth):
    return K.slow(sec, (n, 2 * n + 1), depth)


def swell(sec, up, down):
    n = int(sec * SR)
    k = np.arange(n) / SR
    return np.clip(k / up, 0, 1) * np.clip((sec - k) / down, 0, 1)


def thud(sec, f, decay, top=900):
    k = t(sec)
    return np.sin(2 * np.pi * f * (1 + 0.25 * np.exp(-k / 0.02)) * k) * np.exp(-k / decay) + 0.4 * band(noise(sec), 60, top) * np.exp(-k / (0.5 * decay))


def tick(sec, f, decay):
    return band(noise(sec), f * 0.6, min(f * 1.7, 20000)) * np.exp(-t(sec) / decay)


def roar(sec, parts):
    """Falling water: bands of noise that breathe each at its own pace. parts: (low, high, loud, turns, depth)."""
    return sum(a * band_round(noise(sec), lo, hi) * breathes(sec, n, d) for lo, hi, a, n, d in parts)


def voice(sec, notes, vowels, breath=0.12):
    """Somebody shouts from far away: a buzz through two formants. notes: (s, Hz), vowels: (s, F1, F2)."""
    k = t(sec)
    f = np.interp(k, [n[0] for n in notes], [n[1] for n in notes]) * (1 + 0.010 * np.sin(2 * np.pi * 5.4 * k))
    phase = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros(len(k))
    f1, f2 = np.interp(k, [v[0] for v in vowels], [v[1] for v in vowels]), np.interp(k, [v[0] for v in vowels], [v[2] for v in vowels])
    for h in range(1, 22):
        g = h * f
        a = np.exp(-((g - f1) / 130.0) ** 2) + 0.55 * np.exp(-((g - f2) / 170.0) ** 2) + 0.10 * np.exp(-((g - 2700.0) / 320.0) ** 2)
        out += a * np.sin(h * phase) / (0.6 + 0.1 * h)
    return out + breath * band(noise(sec), 500, 3000)


# ---- the white floor
x = np.zeros(int(0.9 * SR))
put(x, ring(0.5, ((2900, 1.0), (4350, 0.6), (6100, 0.35)), 0.05), 0.02, 0.6)
put(x, tick(0.05, 5200, 0.006), 0.0, 0.9)
put(x, ring(0.4, ((3300, 1.0), (5200, 0.5)), 0.04), 0.31, 0.5)
save("SheClips", room(x, 0.22, **HALL), 0.40)
x = np.zeros(int(1.1 * SR))
put(x, band(noise(0.30), 700, 4200) * swell(0.30, 0.03, 0.2), 0.0, 0.7)
put(x, thud(0.2, 120, 0.04, 700), 0.26, 0.5)
put(x, tick(0.04, 3600, 0.008), 0.30, 0.5)
save("SheClimbs", room(x, 0.20, **HALL), 0.34)
x = np.zeros(int(2.4 * SR))
for i, at in enumerate((0.0, 0.7, 1.25)):
    put(x, band(noise(0.5), 160, 900) * swell(0.5, 0.05, 0.4), at, 0.7 - 0.2 * i)
save("Still", room(x, 0.15, **HALL), 0.24)
# it is heard long before it is there: under everything, and it does not get any nearer
sec = 11.0
k = t(sec)
x = 1.2 * band(noise(sec), 28, 90) * np.clip(k / 4.5, 0, 1) ** 1.6 + 0.8 * band(noise(sec), 90, 420) * np.clip((k - 1.5) / 5.0, 0, 1) ** 1.4 + 0.30 * band(noise(sec), 420, 2600) * np.clip((k - 4.0) / 5.0, 0, 1) ** 2
x *= (0.8 + 0.2 * np.sin(2 * np.pi * 0.9 * k + np.sin(2 * np.pi * 0.31 * k))) * np.clip((sec - k) / 2.6, 0, 1)
save("Train", room(x, 0.45, **HALL), 0.80)
save("Fall_Top", room_round(roar(8.0, ((60, 240, 0.8, 3, 0.25), (240, 1100, 1.0, 5, 0.22), (1100, 5200, 0.55, 9, 0.30))), 0.30, **HALL), 0.60, loop=True)
sec = 9.0
x = roar(sec, ((45, 180, 1.0, 3, 0.35), (180, 900, 0.9, 7, 0.30), (900, 7500, 0.75, 14, 0.40)))
for i in range(46):                                                  # it arrives in handfuls
    around(x, band(noise(0.35), 300, 5200) * np.exp(-t(0.35) / 0.09), K.R.uniform(0, sec), K.R.uniform(0.3, 1.1))
save("Fall_Foot", room_round(x, 0.35, **HALL), 0.72, loop=True)
sec = 7.0
x = 0.5 * band_round(noise(sec), 220, 1300) * breathes(sec, 4, 0.7) + 0.6 * bubbles(sec, 90, 380, 1300, 0.5)
save("Lap", room_round(x, 0.25, **SHAFT), 0.34, loop=True)

# ---- the bolt
for i in range(3):
    sec = 0.62
    k = t(sec)
    rub = (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (23 + 6 * i) * k + 2.4 * np.sin(2 * np.pi * 3.1 * k)))) * band(noise(sec), 900, 5200)
    x = rub * swell(sec, 0.08, 0.2) + 0.35 * band(noise(sec), 2400, 9000) * swell(sec, 0.05, 0.4)
    put(x, ring(0.3, ((1900 + 210 * i, 1.0), (3140, 0.4)), 0.03), 0.4, 0.25)
    save("Grit_%d" % (i + 1), room(x, 0.18, **SHAFT), 0.44)
x = np.zeros(int(1.6 * SR))
for i in range(4):
    put(x, ring(0.3, ((2350, 1.0), (3890, 0.6), (5600, 0.3)), 0.035), 0.27 * i, 0.7)
    put(x, thud(0.12, 240, 0.02, 1600), 0.27 * i, 0.5)
put(x, tick(0.05, 3000, 0.01), 1.25, 0.6)
save("BoltSet", room(x, 0.22, **SHAFT), 0.56)
x = np.zeros(int(1.7 * SR))
for at, a in ((0.0, 0.8), (0.45, 0.6), (0.95, 0.9)):
    put(x, band(noise(0.32), 260, 2100) * swell(0.32, 0.03, 0.22), at, a)
put(x, ring(0.35, ((2700, 1.0), (4200, 0.5)), 0.045), 1.22, 0.45)
save("SlingSet", room(x, 0.18, **SHAFT), 0.46)
sec = 2.0
save("Webbing", room_round(band_round(noise(sec), 300, 1900) * (0.55 + 0.45 * np.sin(2 * np.pi * 3 * t(sec)) ** 2), 0.12, **SHAFT), 0.34, loop=True)
x = np.zeros(int(1.5 * SR))
put(x, thud(0.35, 95, 0.07, 1500), 0.0, 1.2)
put(x, ring(0.5, ((1750, 1.0), (2980, 0.8), (4700, 0.5)), 0.07), 0.0, 0.8)
for i in range(7):
    put(x, tick(0.06, K.R.uniform(900, 3200), 0.012), 0.05 + 0.09 * i + K.R.uniform(0, 0.05), 0.5 - 0.05 * i)
put(x, ring(0.4, ((2150, 1.0), (3600, 0.6)), 0.05), 0.42, 0.35)
put(x, ring(0.4, ((2250, 1.0), (3750, 0.6)), 0.05), 0.95, 0.16)
save("BoltComes", room(x, 0.35, **HALL), 0.78)
x = np.zeros(int(1.0 * SR))
put(x, thud(0.4, 70, 0.10, 600), 0.0, 0.8)
put(x, band(noise(0.6), 300, 2600) * np.exp(-t(0.6) / 0.12), 0.02, 0.6)
put(x, drop(420, 0.10), 0.16, 0.4)
save("BoltLands", room(x, 0.70, **HALL), 0.34)
save("Far", room(0.5 * band(noise(0.6), 300, 1200) * swell(0.6, 0.1, 0.4), 0.8, **HALL), 0.10)

# ---- the chapel and the steps
sec = 5.2
k = t(sec)
x = np.zeros(len(k))
# three reeds that have been wet for a hundred years, and a bellows that fills with water
for f, a, wrong in ((130.8, 1.0, 0.994), (164.8, 0.7, 1.007), (196.0, 0.8, 0.989), (261.6, 0.35, 1.011)):
    bend = f * wrong * (1.0 - 0.035 * np.clip((k - 3.2) / 2.0, 0, 1))
    p = 2 * np.pi * np.cumsum(bend * (1 + 0.004 * np.sin(2 * np.pi * 2.1 * k + f))) / SR
    x += a * sum(np.sin(h * p) / h ** 1.15 for h in range(1, 9))
x *= np.clip(k / 0.9, 0, 1) ** 1.5 * np.clip((sec - k) / 1.7, 0, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * k + 1.0))
x += 0.35 * band(noise(sec), 300, 2200) * swell(sec, 0.6, 1.2)
gurgle = bubbles(sec, 46, 140, 520, 0.8, (0.03, 0.09))
x = 0.30 * x + 0.5 * gurgle * np.clip((k - 1.8) / 1.5, 0, 1)
save("Chord", room(x, 0.40, **CHAPEL), 0.62)
sec = 4.6
k = t(sec)
x = 0.8 * band(noise(sec), 90, 700) * np.clip(k / 1.6, 0, 1) * np.clip((sec - k) / 1.8, 0, 1) + bubbles(sec, 90, 160, 760, 0.9, (0.02, 0.07)) * np.clip(k / 1.0, 0, 1) * np.clip((sec - k) / 1.4, 0, 1)
save("Wells", room(x, 0.35, **CHAPEL), 0.60)
save("Steps_Roar", room_round(roar(8.0, ((60, 260, 0.8, 5, 0.3), (260, 1300, 1.0, 11, 0.3), (1300, 7000, 0.8, 17, 0.35))), 0.22, **STREET), 0.66, loop=True)
sec = 9.0
x = roar(sec, ((40, 170, 1.0, 4, 0.35), (170, 800, 0.9, 7, 0.3), (800, 3600, 0.35, 13, 0.4))) + 0.5 * bubbles(sec, 60, 200, 800, 0.6)
save("Street_Roar", room_round(x, 0.25, **STREET), 0.58, loop=True)
sec = 3.0
k = t(sec)
x = 1.1 * band(noise(sec), 40, 200) * np.clip(k / 1.6, 0, 1) ** 2 + 0.9 * band(noise(sec), 200, 1500) * np.clip((k - 0.5) / 1.3, 0, 1) ** 2 + 0.6 * band(noise(sec), 1500, 7000) * np.clip((k - 1.0) / 0.8, 0, 1) ** 2
x *= np.clip((sec - k) / 1.1, 0, 1)
for at in (0.35, 0.72, 1.0, 1.22):
    put(x, wood(0.4, 160 + 60 * at, 0.06), at, 0.5)
save("Surge_Comes", room(x, 0.30, **STREET), 0.74)
sec = 2.2
k = t(sec)
x = 1.3 * band(noise(sec), 50, 420) * np.exp(-k / 0.5) + 1.0 * band(noise(sec), 420, 6500) * np.exp(-k / 0.55) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * k))
put(x, thud(0.5, 62, 0.13, 900), 0.0, 1.4)
save("Surge_Hits", room(x, 0.18, **STREET), 0.82)
sec = 2.6
k = t(sec)
x = 1.2 * band(noise(sec), 50, 700) * swell(sec, 0.05, 1.6) + 0.9 * bubbles(sec, 80, 180, 900, 0.9, (0.02, 0.08))
for at in (0.1, 0.42, 0.9):
    put(x, thud(0.4, 74, 0.09, 700), at, 0.9)
save("Swept", room(x, 0.12, **STREET), 0.80)
for i, f in enumerate((112, 146)):
    x = np.zeros(int(1.3 * SR))
    for at, a in ((0.0, 1.0), (0.42 + 0.1 * i, 0.6), (0.71, 0.35)):
        put(x, wood(0.5, f, 0.07, 0.7), at, a)
        put(x, wood(0.3, 2.9 * f, 0.03, 0.4), at + 0.012, 0.4 * a)
    save("Knock_%d" % (i + 1), room(x, 0.30, **STREET), 0.52)
sec = 4.0
save("Stove", room_round(0.6 * band_round(noise(sec), 500, 4200) * breathes(sec, 9, 0.15) + 0.5 * band_round(noise(sec), 90, 300), 0.08, **CHAPEL), 0.22, loop=True)
x = np.zeros(int(1.2 * SR))
put(x, thud(0.3, 150, 0.04, 2600), 0.0, 1.0)
put(x, band(noise(0.25), 700, 6000) * np.exp(-t(0.25) / 0.03), 0.0, 0.9)
put(x, thud(0.3, 210, 0.03, 2600), 0.19, 0.5)
put(x, band(noise(0.5), 300, 4200) * np.exp(-t(0.5) / 0.09), 0.36, 0.6)
save("Stone", room(x, 0.16, **STREET), 0.72)

# ---- the edge
x = voice(1.3, ((0, 165), (0.18, 232), (0.55, 214), (1.0, 176), (1.3, 150)), ((0, 480, 1500), (0.25, 690, 1180), (0.6, 520, 880), (1.3, 420, 800)))
x *= np.interp(t(1.3), (0, 0.06, 0.8, 1.3), (0, 1, 0.75, 0))
save("Echo", room(band(x, 250, 2100), 0.62, rt=1.9, bright=1700, long=2.3), 0.40)
sec = 1.7
k = t(sec)
f = np.interp(k, (0, 0.8, 1.7), (30, 92, 96))
p = 2 * np.pi * np.cumsum(f) / SR
x = sum(np.sin(h * p) / h for h in range(1, 7)) * np.clip(k / 0.2, 0, 1) * np.clip((sec - k) / 0.4, 0, 1) + 0.4 * band(noise(sec), 700, 3600) * np.clip(k / 0.8, 0, 1) * np.clip((sec - k) / 0.4, 0, 1)
put(x, thud(0.2, 130, 0.03, 2200), 0.0, 1.2)
save("Winch_Starts", room(x, 0.12, **AIR), 0.50)
sec = 4.0
k = t(sec)
x = sum(a * np.sin(2 * np.pi * f * k + 0.8 * np.sin(2 * np.pi * m * k)) for f, a, m in ((96, 1.0, 3), (192, 0.7, 5), (288, 0.45, 2), (576, 0.25, 7), (864, 0.18, 4))) + 0.35 * band_round(noise(sec), 900, 4200) * (0.6 + 0.4 * np.sin(2 * np.pi * 12 * k))
for i in range(8):
    around(x, tick(0.05, 2600, 0.008), 0.5 * i + 0.02, 0.8)
save("Winch", room_round(x, 0.10, **AIR), 0.44, loop=True)
x = np.zeros(int(0.8 * SR))
put(x, tick(0.05, 5600, 0.005), 0.0, 1.0)
put(x, ring(0.5, ((2480, 1.0), (3720, 0.7), (5900, 0.4)), 0.06), 0.01, 0.7)
put(x, tick(0.05, 4300, 0.007), 0.16, 1.1)
put(x, ring(0.4, ((2900, 1.0), (4550, 0.5)), 0.05), 0.17, 0.6)
save("Karabiner", room(x, 0.10, **AIR), 0.56)
x = np.zeros(int(1.6 * SR))
for at, a in ((0.0, 0.8), (0.24, 1.0), (0.6, 0.7), (0.95, 0.5)):
    put(x, thud(0.25, 105, 0.04, 900), at, 0.7 * a)
    put(x, band(noise(0.35), 400, 3400) * swell(0.35, 0.03, 0.25), at, 0.6 * a)
save("Hands", room(x, 0.08, **AIR), 0.52)
sec = 14.0
x = 0.5 * band_round(noise(sec), 90, 420) * breathes(sec, 3, 0.5) + 0.22 * band_round(noise(sec), 420, 1800) * breathes(sec, 5, 0.6)
for i in range(60):                                                  # everything drips
    around(x, drop(K.R.uniform(700, 2300), K.R.uniform(0.02, 0.05)), K.R.uniform(0, sec), K.R.uniform(0.03, 0.22))
for i in range(9):                                                   # and one blackbird does not care
    at, base = K.R.uniform(0, sec), K.R.uniform(2100, 2900)
    for j in range(int(K.R.uniform(3, 7))):
        n = 0.09 + 0.05 * K.R.uniform(0, 1)
        kk = t(n)
        g = base * (1 + 0.16 * np.sin(2 * np.pi * K.R.uniform(4, 11) * kk + j))
        around(x, np.sin(2 * np.pi * np.cumsum(g) / SR) * np.sin(np.pi * kk / n) ** 2, at + 0.15 * j, 0.11)
save("Dawn", room_round(x, 0.22, rt=1.6, bright=3200, long=2.0), 0.36, loop=True)
sec = 8.0
x = 0.8 * band_round(noise(sec), 160, 900) * breathes(sec, 4, 0.3) + 0.35 * band_round(noise(sec), 900, 4200)
save("Hole_Rain", room_round(x, 0.5, **HALL), 0.36, loop=True)
sec = 4.0
k = t(sec)
x = sum(a * np.sin(2 * np.pi * f * k + 1.1 * np.sin(2 * np.pi * m * k)) for f, a, m in ((27.5, 0.9, 2), (55, 1.0, 3), (82.5, 0.7, 5), (110, 0.55, 4), (165, 0.3, 7), (220, 0.18, 6)))
x = x * (0.85 + 0.15 * np.sin(2 * np.pi * 9 * k)) + 0.4 * band_round(noise(sec), 180, 1500)
save("Engine", room_round(x, 0.12, **AIR), 0.42, loop=True)
sec = 10.0
x = 0.25 * band_round(noise(sec), 200, 900) * breathes(sec, 4, 0.4)
for i in range(34):                                                  # people who do not say anything: coats, feet, a cough, a shutter
    at = K.R.uniform(0, sec)
    if i % 4 == 0:
        around(x, tick(0.05, 3800, 0.006), at, 0.5)
        around(x, tick(0.05, 3100, 0.008), at + 0.07, 0.4)
    elif i % 7 == 0:
        around(x, band(noise(0.22), 350, 1900) * np.exp(-t(0.22) / 0.05), at, 0.6)
    else:
        around(x, band(noise(0.35), 500, 4200) * swell(0.35, 0.08, 0.25), at, 0.28)
save("Crowd", room_round(x, 0.10, **AIR), 0.34, loop=True)
print("%d sounds in %s" % (len([f for f in os.listdir(K.OUT["dir"]) if f.endswith(".wav")]), K.OUT["dir"]))
