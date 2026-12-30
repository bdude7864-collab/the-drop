"""THE DROP - the sounds of mission 4.2 "The Sump", all of them made here (no recordings).

    python tools/make_sump42_sounds.py [out_dir]          -> export/audio/sump42/S_TD_Sump42_*.wav, 48 kHz mono, 16 bit

A river that goes under a roof; seven things under a rubber glove; a breath that goes round; a string that hums, with a knot every five metres; pumps in a borehole two hundred metres away;
a cylinder that knocks against rock; bubbles, and what they fetch off the roof; and a room without walls. Under water little is left above 1.5 kHz, and what he hears best is himself.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, drop, hump, noise, put, ring, room, room_round, save, slow, t, water, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "sump42")
K.OUT["prefix"] = "S_TD_Sump42_"
BANK = dict(rt=1.1, bright=2400, long=1.4)
DEEP = dict(rt=1.5, bright=520, long=1.8)
LAKE = dict(rt=5.6, bright=1300, long=6.0)


def wet(x, top=1300):
    return band(x, None, top, 3)


def deep(x, share=0.22):
    return room(x, share, **DEEP)


def swell(sec, up, down):
    k = t(sec)
    return np.minimum(1, k / up) * np.minimum(1, (sec - k) / down)


def thud(sec, f, decay, soft=600):
    k = t(sec)
    x = np.sin(2 * np.pi * f * k * (1 - 0.12 * np.exp(-k / 0.05))) * np.exp(-k / decay)
    return x + 0.5 * band(noise(sec), None, soft) * np.exp(-k / (0.35 * decay)) * 3.0


def rubber(sec, lo=160, hi=900, squeaks=0):
    """Neoprene on neoprene: dull, a little sticky."""
    k = t(sec)
    grain = 0.55 + 0.45 * np.sin(2 * np.pi * (38 + 14 * np.sin(5 * k)) * k)
    x = band(noise(sec), lo, hi) * grain * np.sin(np.pi * np.clip(k / sec, 0, 1)) ** 0.7
    for _ in range(squeaks):
        n = R.uniform(0.05, 0.11)
        q = t(n)
        f = R.uniform(420, 700)
        put(x, np.sin(2 * np.pi * (f + 260 * q / n) * q) * np.sin(np.pi * q / n) ** 2, R.uniform(0.1, 0.7) * sec, 0.05)
    return x


def ticks(sec, times, f, decay, soft=2600):
    x = np.zeros(int(sec * SR))
    for at, loud in times:
        n = t(0.09)
        put(x, np.sin(2 * np.pi * f * n) * np.exp(-n / decay) + 0.7 * band(noise(0.09), 200, soft) * np.exp(-n / (0.6 * decay)), at, loud)
    return x


# ---- the bank
sec = 11.0
x = 0.8 * band_round(noise(sec), 180, 2600) * slow(sec, (3, 3 + 2, 2 * 3 + 1), 0.25) + 0.5 * band_round(noise(sec), 60, 260) * slow(sec, (5, 5 + 2, 2 * 5 + 1), 0.35)
for _ in range(34):                                                  # it swallows, under the lip of the rock
    n = R.uniform(0.12, 0.4)
    q = t(n)
    f = R.uniform(120, 330)
    around(x, np.sin(2 * np.pi * (f + 0.5 * f * q / n) * q) * np.sin(np.pi * q / n), R.uniform(0, sec), R.uniform(0.1, 0.55))
save("River", room_round(x, 0.25, **BANK), 0.34, loop=True)

x = np.zeros(int(0.9 * SR))
put(x, wood(0.10, 900, 0.012, 0.6), 0.02, 0.7)
put(x, thud(0.25, 170, 0.03, 1500), 0.02, 0.7)
put(x, ring(0.4, [(1310, 1.0), (2740, 0.4)], 0.10), 0.03, 0.10)      # the wire handle falls over
put(x, wood(0.06, 1500, 0.006, 0.6), 0.34, 0.3)
save("LampDown", room(x, 0.18, **BANK), 0.46)

sec = 3.6
x = 0.8 * np.concatenate([rubber(1.2, 200, 1800, 2), rubber(1.2, 160, 1300, 3), rubber(1.2, 200, 1500, 1)])
n = 0.9                                                              # the zip across his chest
q = t(n)
z = band(noise(n), 1500, 7000) * (np.sin(2 * np.pi * (70 + 70 * q) * q) > 0.2) * swell(n, 0.05, 0.1)
put(x, z, 1.35, 0.35)
put(x, thud(0.3, 150, 0.05, 700), 2.75, 0.5)
save("Suit", room(x, 0.10, **BANK), 0.30)

x = np.zeros(int(0.5 * SR)); put(x, rubber(0.28, 180, 1100, 1), 0.02); save("TouchRubber", room(x, 0.07, **BANK), 0.26)
x = np.zeros(int(0.6 * SR)); put(x, rubber(0.16, 180, 1100), 0.0, 0.6); put(x, ring(0.5, [(610, 1.0), (618, 0.6), (1650, 0.5), (3150, 0.2)], 0.16), 0.05, 0.6); save("TouchSteel", room(x, 0.12, **BANK), 0.30)
x = np.zeros(int(0.5 * SR)); put(x, rubber(0.14, 180, 1100), 0.0, 0.6); put(x, wood(0.07, 1250, 0.010, 0.6), 0.05, 0.7); put(x, wood(0.05, 1900, 0.006, 0.6), 0.11, 0.4); save("TouchPlastic", room(x, 0.08, **BANK), 0.28)

x = np.zeros(int(1.3 * SR))
for at, g in ((0.03, 1.0), (0.31, 0.85)):
    put(x, ring(0.4, [(238, 1.0), (391, 0.7), (702, 0.45), (1180, 0.25)], 0.09), at, g)
    put(x, thud(0.2, 130, 0.04, 1300), at, 0.7 * g)
save("Knocks", room(x, 0.14, **BANK), 0.46)

x = np.zeros(int(1.5 * SR))
put(x, bubbles(0.9, 60, 300, 1700, 0.8), 0.05)
put(x, band(noise(0.7), 200, 2400) * np.exp(-t(0.7) / 0.14), 0.02, 0.8)
top = np.linspace(1.0, 0.0, len(x)) ** 2
save("FaceIn", top * x + (1 - top) * wet(x, 700), 0.42)
x = np.zeros(int(2.0 * SR))
put(x, band(noise(0.8), 260, 3600) * np.exp(-t(0.8) / 0.2), 0.02, 0.7)
for _ in range(16): put(x, drop(R.uniform(700, 2100)), R.uniform(0.1, 1.5) ** 1.2, R.uniform(0.1, 0.5))
save("FaceOut", room(x, 0.22, **BANK), 0.40)

for name, big in (("SheGoes", 0.7), ("GoIn", 1.0)):
    sec = 3.4
    x = np.zeros(int(sec * SR))
    put(x, band(noise(1.6), 160, 2200) * swell(1.6, 0.25, 1.0), 0.05, 0.6 * big)
    put(x, bubbles(1.8, int(110 * big), 160, 1300, 0.8), 0.5, 0.7)
    for at in (1.2, 1.9, 2.6): put(x, band(noise(0.6), 200, 1200) * swell(0.6, 0.2, 0.35), at, 0.25)
    if name == "GoIn":                                               # and he with it: the world goes away
        away = np.clip((t(sec) - 0.9) / 0.8, 0, 1)[:len(x)]
        x = (1 - away) * x + away * 1.3 * wet(x, 480)
    save(name, room(x, 0.2, **BANK), 0.44)

# ---- under water
sec = 14.0
x = band_round(noise(sec), 28, 150) * slow(sec, (2, 2 + 2, 2 * 2 + 1), 0.35) + 0.30 * band_round(noise(sec), 150, 620) * slow(sec, (5, 5 + 2, 2 * 5 + 1), 0.4)
for _ in range(9): around(x, wet(ring(0.7, [(R.uniform(260, 520), 1.0)], 0.10), 700), R.uniform(0, sec), 0.05)
save("Deep", x, 0.26, loop=True)


def breath(sec, inward, i):
    k = t(sec)
    shape = np.sin(np.pi * np.clip(k / sec, 0, 1) ** (0.75 if inward else 0.6)) ** 1.2
    n = noise(sec)
    x = 0.8 * band(n, 260, 1500 if inward else 900) + 1.1 * band(n, 150, 240) + (0.9 if inward else 0.5) * band(n, 520, 640)    # two hoses with ribs
    ribs = 1 + 0.18 * np.sin(2 * np.pi * (88 + (9 if inward else -6) * k) * k)
    x = x * shape * ribs
    put(x, wood(0.05, 760 if inward else 540, 0.007, 0.5), 0.03, 0.22)                                                              # the flap of the valve
    put(x, wood(0.05, 610, 0.006, 0.5), sec - 0.10, 0.10)
    return x


for i in range(3):
    save("BreathIn_%d" % (i + 1), breath(1.75 + 0.18 * i, True, i), 0.22)
    save("BreathOut_%d" % (i + 1), breath(2.1 + 0.2 * i, False, i), 0.18)
x = np.zeros(int(0.9 * SR))
for at, f, g in ((0.02, 46, 1.0), (0.27, 58, 0.6)): put(x, thud(0.3, f, 0.06, 120), at, g)
save("Heart", x, 0.5)

for i in range(3):
    s = 1.5 + 0.15 * i
    k = t(s)
    x = band(noise(s), 40, 420) * np.exp(-((k - 0.45) / 0.22) ** 2) + 0.35 * band(noise(s), 200, 900) * np.exp(-((k - 0.55) / 0.3) ** 2)
    save("Kick_%d" % (i + 1), deep(x, 0.12), 0.24)

sec = 5.0                                                            # the string under his glove
k = t(sec)
x = band_round(noise(sec), 700, 2600) * slow(sec, (23, 31), 0.3) + 0.5 * band_round(noise(sec), 160, 420)
save("Slide", x, 0.16, loop=True)
save("Knot", ticks(0.4, ((0.02, 1.0), (0.055, 0.5)), 240, 0.012), 0.30)
x = np.zeros(int(1.4 * SR))
put(x, thud(0.4, 92, 0.07, 420), 0.02)
q = t(1.2)
put(x, np.sin(2 * np.pi * 61 * q + 0.8 * np.sin(2 * np.pi * 5.3 * q)) * np.exp(-q / 0.32), 0.05, 0.35)
save("Tie", deep(x), 0.36)
x = np.zeros(int(1.2 * SR)); put(x, rubber(0.5, 140, 760, 1), 0.02); put(x, ticks(0.2, ((0.02, 1.0),), 330, 0.012), 0.52, 0.6); put(x, rubber(0.3, 140, 700), 0.65, 0.7); save("Past", x, 0.26)
x = np.zeros(int(0.6 * SR)); put(x, rubber(0.18, 160, 900), 0.01); put(x, ticks(0.2, ((0.02, 1.0),), 210, 0.018), 0.12, 0.7); save("Take", x, 0.28)
x = np.zeros(int(1.0 * SR)); q = t(0.9); put(x, np.sin(2 * np.pi * 74 * q) * np.exp(-q / 0.22), 0.02, 0.6); put(x, rubber(0.14, 160, 800), 0.0, 0.5); save("LetGo", x, 0.24)

for i in range(3):                                                   # rock against the tin on his back, or his head
    x = np.zeros(int(1.4 * SR))
    f = (212, 176, 256)[i]
    put(x, ring(0.6, [(f, 1.0), (f * 1.67, 0.6), (f * 2.9, 0.3)], 0.07), 0.03, 0.8)
    put(x, thud(0.3, 88, 0.05, 700), 0.03, 0.8)
    s = 0.35 + 0.15 * i
    put(x, band(noise(s), 380, 2000) * (0.4 + 0.6 * (band(noise(s), None, 40) > 0)) * swell(s, 0.03, 0.2), 0.10, 0.30)
    save("Bump_%d" % (i + 1), deep(x), 0.42)

x = np.zeros(int(0.55 * SR)); put(x, rubber(0.42, 110, 620, 1), 0.02); put(x, thud(0.2, 62, 0.05, 200), 0.05, 0.5); save("Squeeze", x, 0.44)
q = t(1.5)
x = (np.sin(2 * np.pi * 54 * q + 1.6 * np.exp(-q / 0.1)) + 0.4 * np.sin(2 * np.pi * 109 * q)) * np.exp(-q / 0.26) + 0.8 * rubber(1.5, 200, 700) * np.exp(-q / 0.05)
save("Tug", deep(x, 0.15), 0.48)
x = np.zeros(int(0.9 * SR)); put(x, band(noise(0.8), 60, 520) * swell(0.8, 0.3, 0.45), 0.03); save("Sweep", x, 0.20)
x = np.zeros(int(0.9 * SR)); put(x, ticks(0.3, ((0.01, 1.0), (0.09, 0.5)), 190, 0.02), 0.03); q = t(0.8); put(x, np.sin(2 * np.pi * 66 * q) * np.exp(-q / 0.18), 0.04, 0.5); put(x, rubber(0.2, 160, 900), 0.16, 0.7); save("Find", x, 0.42)

# ---- his pumps, and what they do
sec = 12.0
k = t(sec)
x = sum(g * np.sin(2 * np.pi * f * k + p) for f, g, p in ((49.0, 1.0, 0.0), (98.0, 0.55, 1.0), (147.0, 0.22, 2.0), (24.5, 0.5, 0.4), (49.5, 0.55, 0.9)))
x = x * slow(sec, (6, 9), 0.2) + 0.35 * band_round(noise(sec), 60, 300)
save("Pumps", x, 0.44, loop=True)
sec = 9.0
x = band_round(noise(sec), 90, 1300) * slow(sec, (4, 4 + 2, 2 * 4 + 1), 0.35) + 0.6 * band_round(noise(sec), 30, 120) * slow(sec, (3, 3 + 2, 2 * 3 + 1), 0.4)
save("Rush", x, 0.34, loop=True)
sec = 7.0
k = t(sec)
x = band(noise(sec), 60, 700) * np.exp(-((k - 2.6) / 1.5) ** 2) + 0.5 * band(noise(sec), 500, 2400) * np.exp(-((k - 3.4) / 1.6) ** 2)     # it comes along the passage, and then it is there
for _ in range(60): put(x, ticks(0.09, ((0.0, 1.0),), R.uniform(500, 1600), 0.004), 2.0 + 3.6 * R.random(), R.uniform(0.02, 0.12))
save("Mud", deep(x, 0.25), 0.46)

# ---- somebody who does not move
for i, times in enumerate((((0.05, 1.0),), ((0.05, 0.7), (0.62, 1.0)), ((0.05, 0.9), (0.20, 0.4)))):
    x = np.zeros(int(2.4 * SR))
    for at, g in times: put(x, ring(1.0, [(318, 1.0), (322, 0.7), (846, 0.5), (1630, 0.16)], 0.24), at, g)
    save("Knocking_%d" % (i + 1), room(wet(x, 1100), 0.35, **DEEP), 0.40)
x = np.zeros(int(1.6 * SR)); put(x, thud(0.5, 58, 0.10, 260), 0.02); put(x, rubber(0.5, 120, 700, 1), 0.06, 0.8); put(x, wet(ring(0.6, [(318, 1.0), (846, 0.4)], 0.14), 1100), 0.10, 0.4); save("Meet", deep(x), 0.62)
x = np.zeros(int(1.2 * SR)); put(x, rubber(0.35, 180, 1300, 2), 0.02); put(x, ticks(0.3, ((0.01, 1.0), (0.05, 0.6)), 160, 0.02), 0.38, 0.9); save("HoseOut", x, 0.40)
for i in range(3):                                                   # open circuit: air, and then bubbles that go up and burst along the roof
    s_in, s_out = 1.15 - 0.1 * i, 2.0 + 0.2 * i
    x = np.zeros(int((s_in + s_out + 0.7) * SR))
    k = t(s_in)
    put(x, band(noise(s_in), 700, 4200) * np.sin(np.pi * k / s_in) ** 0.7 * (0.8 + 0.2 * np.sin(2 * np.pi * 31 * k)), 0.02, 0.6)
    put(x, bubbles(s_out, 150, 130, 900, 0.9), s_in + 0.05, 1.0)
    put(x, band(noise(s_out), 40, 260) * swell(s_out, 0.1, 0.9), s_in + 0.05, 0.7)
    save("Reg_%d" % (i + 1), wet(x, 3000), 0.46)
x = np.zeros(int(6.5 * SR))
for at, g in ((0.10, 0.8), (0.72, 0.5), (1.30, 1.0)): put(x, ticks(0.3, ((0.0, 1.0),), 120, 0.03, 1500), at, g)
put(x, thud(1.6, 34, 0.42, 160), 1.75, 1.3)                          # it has come to lie
put(x, band(noise(4.4), 40, 480) * np.exp(-t(4.4) / 1.1), 1.72, 1.0)
for _ in range(38): put(x, wet(ring(0.25, [(R.uniform(180, 700), 1.0)], 0.03), 900), 1.8 + R.exponential(0.8), R.uniform(0.05, 0.35))
save("Fall", deep(x[:int(6.5 * SR)], 0.3), 0.72)
q = t(1.8)
x = np.sin(2 * np.pi * (96 * q - 30 * q * q)) * np.exp(-q / 0.4) * 0.8 + 0.5 * rubber(1.8, 160, 600) * np.exp(-q / 0.15)
save("Slack", deep(x, 0.12), 0.36)
x = np.zeros(int(3.0 * SR))
put(x, ticks(1.2, [(0.05 + 0.085 * i, R.uniform(0.6, 1.0)) for i in range(11)], 520, 0.006), 0.02, 0.8)
for at in (1.35, 1.75, 2.15): put(x, rubber(0.32, 140, 800, 0), at, 0.8)
put(x, thud(0.3, 96, 0.05, 420), 2.55, 0.7)
save("TieReel", deep(x, 0.12), 0.38)
sec = 4.0
x = np.zeros(int(sec * SR))
for i in range(26): around(x, ticks(0.09, ((0.0, 1.0),), 470 + 60 * (i % 3), 0.005), i * sec / 26, R.uniform(0.5, 1.0))
save("ReelOut", x, 0.20, loop=True)
x = np.zeros(int(1.3 * SR)); put(x, rubber(0.6, 100, 560, 1), 0.02); put(x, thud(0.4, 50, 0.09, 160), 0.18, 0.8); put(x, rubber(0.4, 100, 560), 0.6, 0.7); save("PullLeg", x, 0.46)

# ---- the other side
sec = 5.0
x = np.zeros(int(sec * SR))
put(x, band(noise(1.6), 140, 3200) * np.exp(-t(1.6) / 0.35), 0.05, 1.0)
put(x, bubbles(1.0, 60, 200, 1500, 0.8), 0.1, 0.5)
for _ in range(26): put(x, drop(R.uniform(600, 2000)), 0.3 + R.exponential(0.7), R.uniform(0.1, 0.5))
save("Head", room(x[:int(sec * SR)], 0.42, **LAKE), 0.56)
sec = 16.0
x = np.zeros(int(sec * SR))
for _ in range(22):
    n = R.uniform(0.3, 0.8)
    q = t(n)
    f = R.uniform(170, 420)
    around(x, np.sin(2 * np.pi * (f + 0.35 * f * q / n) * q) * np.sin(np.pi * q / n) ** 2, R.uniform(0, sec), R.uniform(0.05, 0.3))
for at in (3.1, 9.7, 13.2): around(x, drop(R.uniform(900, 1500)), at, 0.7)
x = room_round(x, 0.55, **LAKE) + 0.10 * band_round(noise(sec), 30, 140)
save("Lake", x, 0.24, loop=True)
sec = 12.0
k = t(sec)
x = 0.9 * np.sin(2 * np.pi * 49.0 * k) + 0.4 * np.sin(2 * np.pi * 98.0 * k + 1.0) + 0.5 * band_round(noise(sec), 60, 240) * slow(sec, (4, 4 + 2, 2 * 4 + 1), 0.4)
for _ in range(20):
    n = R.uniform(0.15, 0.5)
    q = t(n)
    f = R.uniform(90, 210)
    around(x, np.sin(2 * np.pi * (f + 0.7 * f * q / n) * q) * np.sin(np.pi * q / n), R.uniform(0, sec), R.uniform(0.2, 0.7))
save("Pipe", room_round(x, 0.5, **LAKE), 0.34, loop=True)
