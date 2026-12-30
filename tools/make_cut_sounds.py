"""THE DROP - the sounds of the cutscene "Low Bank, 2:14 a.m.": what trembles, slides and breaks in a kitchen, the road that cracks, the long
roar, the power that fails, and the sirens after it. All of it is worked out (struck china and glass from the way such things ring, the roar from
layers of falling mass), because there are no recordings yet; a real recording takes a file's place under the same name.

    python tools/make_cut_sounds.py [folder]      writes S_TD_Cut_*.wav (mono or stereo, 44.1 kHz) into export/audio
"""
import os
import sys
import wave

import numpy as np

RATE = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
rng = np.random.default_rng(214)


def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def band(x, low, high, slope=2.0):
    """Lets the frequencies between low and high through, with soft sides."""
    n = len(x)
    x = np.concatenate([x, np.zeros(4096)])             # room for what the filter spreads, or it comes back in at the end
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    g = np.ones_like(f)
    if low > 0:
        g *= 1 / (1 + (low / np.maximum(f, 1e-3)) ** (2 * slope))
    if high < RATE / 2:
        g *= 1 / (1 + (f / high) ** (2 * slope))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))[:n]


def noise(n):
    return rng.normal(size=n)


def brown(n):
    x = np.cumsum(noise(n))
    return band(x - np.linspace(x[0], x[-1], n), 18, 20000, 1.0) / 60.0


def room(x, seconds, bright, share, size=0.012):
    """The room round a sound: what comes back from its walls, darker the later it comes."""
    t = T(seconds)
    ir = noise(len(t)) * np.exp(-6.9 * t / seconds)
    ir = band(ir, 90, bright, 1.0) * (t > size)
    ir /= np.sqrt((ir ** 2).sum())
    n = len(x) + len(ir)
    wet = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    out = np.zeros(n)
    out[:len(x)] = x * (1 - 0.5 * share)
    return out + wet * share


def ring(freqs, seconds, decays, amps, length, click=0.35, hard=9000.0):
    """Something struck: it rings in its own frequencies, the high ones die first, and the blow itself is a short knock."""
    t = T(length)
    y = np.zeros(len(t))
    for f, d, a in zip(freqs, decays, amps):
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / (d * seconds))
    k = int(0.004 * RATE)
    y[:k] *= np.linspace(0, 1, k) ** 0.5
    knock = band(noise(len(t)) * np.exp(-t / 0.0022), 300, hard)
    y = y + click * knock * np.abs(y).max() / max(np.abs(knock).max(), 1e-9)
    k = len(t) // 5
    y[-k:] *= np.linspace(1, 0, k) ** 2                 # it may not be cut off while it still rings
    return y


def china(size=1.0, seconds=0.16, click=0.5):
    """Glazed earthenware: a plate or a mug. Its partials are not in tune with each other."""
    base = 1450 / size * rng.uniform(0.93, 1.07)
    f = base * np.array([1, 1.62, 2.31, 2.98, 3.71, 4.62, 5.4]) * rng.uniform(0.985, 1.015, 7)
    return ring(f, seconds, [1, .8, .62, .5, .38, .28, .2], [1, .8, .65, .5, .42, .3, .2], seconds * 5, click)


def tumbler(size=1.0, seconds=0.24, click=0.35):
    base = 2350 / size * rng.uniform(0.94, 1.06)
    f = base * np.array([1, 1.51, 2.32, 3.05, 4.1, 5.2]) * rng.uniform(0.99, 1.01, 6)
    return ring(f, seconds, [1, .85, .6, .45, .3, .2], [1, .55, .6, .35, .3, .2], seconds * 5, click, 12000)


def metal(size=1.0, seconds=0.45, click=0.3):
    base = 760 / size * rng.uniform(0.92, 1.08)
    f = base * np.array([1, 1.94, 2.73, 3.88, 4.95, 6.3, 7.9, 9.4]) * rng.uniform(0.98, 1.02, 8)
    return ring(f, seconds, [1, .9, .75, .7, .55, .45, .3, .25], [.6, .9, 1, .8, .7, .5, .4, .3], seconds * 4, click)


def wood(size=1.0, seconds=0.055, click=0.8):
    base = 210 / size * rng.uniform(0.9, 1.1)
    f = base * np.array([1, 1.7, 2.6, 3.9, 5.7]) * rng.uniform(0.97, 1.03, 5)
    return ring(f, seconds, [1.3, 1, .7, .5, .3], [1, .8, .6, .4, .25], seconds * 7, click, 3200)


def lay(length, things):
    """Many sounds at their times into one."""
    y = np.zeros(int(length * RATE) + RATE * 3)
    for at, x in things:
        i = int(at * RATE)
        y[i:i + len(x)] += x[:max(0, len(y) - i)]
    return y[:int(length * RATE)]


def fall(t, a, b):
    """0 before a, 1 after b, soft."""
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def crash(kind, pieces, spread, size):
    """A plate or a glass that breaks: the blow, then its pieces, each ringing higher than the whole, dancing to rest."""
    things = [(0.0, kind(size, 0.05, 1.6) * 1.0)]
    n = int(0.05 * RATE)
    things.append((0.0, band(noise(n * 4) * np.exp(-T(0.2)[:n * 4] / 0.013), 1500, 15000) * 0.9))
    for _ in range(pieces):
        at = 0.004 + spread * rng.power(0.55) if rng.random() < 0.5 else rng.exponential(spread * 0.35)
        s = size * rng.uniform(0.16, 0.55)
        things.append((at, kind(s, rng.uniform(0.03, 0.09), 0.6) * rng.uniform(0.10, 0.5) * np.exp(-at / spread)))
    for _ in range(3):                                  # one or two shards rock for a moment
        at, gap, a = rng.uniform(0.12, 0.3), rng.uniform(0.05, 0.08), rng.uniform(0.10, 0.2)
        s = size * rng.uniform(0.3, 0.6)
        while gap > 0.008 and at < spread * 2.2:
            things.append((at, kind(s, 0.03, 0.8) * a))
            at += gap
            gap *= 0.84
            a *= 0.86
    return room(lay(spread * 2.6, things), 0.45, 5200, 0.30)


def rattle(length):
    """Crockery on a table that begins to tremble: a spoon in a mug, plates on each other, glass against glass."""
    t = T(length)
    grow = 0.10 + 0.90 * fall(t, 0.4, length - 1.2)
    things = []
    for kind, size, rate, loud in ((china, 0.62, 13.0, 0.55), (china, 1.15, 9.0, 0.5), (china, 1.35, 7.0, 0.42), (tumbler, 0.9, 10.5, 0.40), (metal, 0.42, 14.0, 0.18), (metal, 0.9, 6.0, 0.12)):
        voices = [kind(size, 0.045, 0.9) for _ in range(5)]
        at = rng.uniform(0.2, 1.0)
        while at < length - 0.1:
            g = grow[min(int(at * RATE), len(grow) - 1)]
            wave_ = 0.55 + 0.45 * np.sin(2 * np.pi * 0.7 * at + size * 9)
            if rng.random() < 0.25 + 0.75 * g:
                things.append((at, voices[rng.integers(5)] * loud * g * wave_ * rng.uniform(0.35, 1.0)))
            at += rng.exponential(0.55 / rate) + 0.45 / rate
    y = lay(length, things)
    body = brown(len(t)) * grow * 0.5
    window = band(noise(len(t)), 70, 210, 3) * grow * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 27 * t))) * 0.35      # panes in their frame
    out = room(y + band(body, 20, 90) + window, 0.5, 4500, 0.28)[:len(t)]
    return out * (1 - fall(t, length - 0.15, length))


def scrape(length):
    """Chairs and a table that slide over lino: they stick and slip."""
    t = T(length)
    push = fall(t, 0, 0.7) * (1 - fall(t, length - 0.7, length))
    y = np.zeros(len(t))
    for low, high, rate, loud in ((170, 700, 31, 0.9), (420, 1500, 47, 0.55), (90, 300, 19, 0.8)):
        slip = np.cumsum(rate * (1 + 0.35 * band(noise(len(t)), 0.3, 4, 1) * 30) / RATE)
        saw = 1 - (slip % 1.0)
        y += band(noise(len(t)) * saw ** 2, low, high) * loud * (0.55 + 0.45 * np.clip(band(noise(len(t)), 0.4, 3, 1) * 120, -1, 1))
    return room(y * push, 0.5, 3200, 0.25)[:len(t)]


def cracks(length):
    """Asphalt and concrete that part: sharp reports, dull blows under them, grit that trickles after."""
    t = T(length)
    things = []
    for at, loud in ((0.05, 0.55), (0.42, 0.35), (0.62, 0.8), (1.05, 0.5), (1.18, 1.0), (1.72, 0.7), (2.35, 0.9), (2.43, 0.6), (2.95, 1.0)):
        if at > length - 0.3:
            break
        s = T(0.7)
        snap = band(noise(len(s)) * np.exp(-s / 0.006), 500, 9000) * 1.0
        tear = band(noise(len(s)) * np.exp(-s / 0.07) * (rng.random(len(s)) < 0.02) * 9, 700, 7000)
        thump = np.sin(2 * np.pi * (62 * s - 24 * s * s)) * np.exp(-s / 0.13) * 1.1
        things.append((at, (snap + 0.35 * tear + thump) * loud))
    for _ in range(int(length * 90)):
        at = rng.uniform(0.3, length - 0.05)
        s = T(0.02)
        things.append((at, band(noise(len(s)) * np.exp(-s / 0.002), 1200, 8000) * rng.uniform(0.01, 0.10) * fall(np.array([at]), 0.2, length * 0.8)[0]))
    low = band(brown(len(t)), 22, 120) * fall(t, 0.2, length) * 1.3
    return room(lay(length, things) + low, 1.6, 2600, 0.42)


def roar(length):
    """A city block that goes down: it begins as something felt, opens into the roar, and rolls away for a long time."""
    out = []
    for side in range(2):
        t = T(length)
        shape = 0.25 * fall(t, 0, 2.2) + 0.75 * fall(t, 2.0, 4.2)
        shape *= np.exp(-np.clip(t - 7.5, 0, None) / 3.4)
        deep = band(brown(len(t)), 17, 75) * 2.3
        body = band(noise(len(t)), 60, 420, 1.2) * 0.55 * fall(t, 1.6, 4.4)
        grit = band(noise(len(t)), 500, 5200, 1.0) * 0.16 * fall(t, 2.6, 5.0) * np.exp(-np.clip(t - 6.0, 0, None) / 2.6)
        flutter = 1 + 0.5 * np.clip(band(noise(len(t)), 1.5, 9, 1.5) * 40, -1, 1)
        things = []
        for _ in range(70):                             # floors, walls and cars that land
            at = 2.2 + 6.5 * rng.beta(1.6, 2.6)
            s = T(1.1)
            f0 = rng.uniform(34, 95)
            hit = np.sin(2 * np.pi * (f0 * s - 0.22 * f0 * s * s)) * np.exp(-s / rng.uniform(0.08, 0.26)) + band(noise(len(s)) * np.exp(-s / rng.uniform(0.02, 0.10)), 120, rng.uniform(900, 4200)) * 0.8
            things.append((at, hit * rng.uniform(0.15, 0.9) * (0.06 + 0.94 * fall(np.array([at]), 2.2, 4.6)[0])))
        for _ in range(16):                             # steel and glass in it
            things.append((rng.uniform(2.8, 7.8), metal(rng.uniform(1.2, 3.4), rng.uniform(0.3, 0.9), 0.4) * rng.uniform(0.02, 0.07)))
        y = (deep + (body + grit) * flutter) * shape + lay(length, things) * 0.55
        out.append(room(y, 3.6, 1500, 0.5, 0.05)[:len(t)] * (1 - fall(t, length - 2.0, length)))
    return np.stack(out, 1)


def siren(length, low, high, cycle, start, near, seed):
    """One siren far away behind houses: only what gets round the corners."""
    t = T(length)
    q = np.random.default_rng(seed)
    w = (t % cycle) / cycle
    sweep = np.where(w < 0.42, w / 0.42, 1 - (w - 0.42) / 0.58)
    f = low * (high / low) ** (sweep ** 0.8) * (1 + 0.006 * np.sin(2 * np.pi * 0.05 * t + seed))
    ph = 2 * np.pi * np.cumsum(f) / RATE
    y = sum(np.sin(k * ph) / k ** 1.1 for k in (1, 2, 3, 4, 5))
    drift = 0.6 + 0.4 * np.sin(2 * np.pi * t / q.uniform(7, 13) + q.uniform(0, 6))
    y = band(y, 260, 700 + 1500 * near, 1.2) * drift * near * fall(t, start, start + 2.5)
    return room(y, 2.8, 1300, 0.75, 0.06)[:len(t)]


def sirens(length):
    t = T(length)
    plan = ((640, 1480, 4.6, 0.4, 0.42, 1), (690, 1390, 0.42, 4.6, 0.30, 2), (610, 1520, 5.3, 7.0, 0.55, 3), (660, 1420, 4.1, 9.8, 0.36, 4))
    left = sum(siren(length, *p) * (0.75 if i % 2 else 0.35) for i, p in enumerate(plan))
    right = sum(siren(length, *p) * (0.35 if i % 2 else 0.75) for i, p in enumerate(plan))
    return np.stack([left, right], 1) * (1 - fall(t, length - 1.5, length))[:, None]


def alarm(length):
    """A parked car's alarm down the street, its horn twice a second and a half."""
    t = T(length)
    on = ((t % 0.72) < 0.38).astype(float)
    on = band(on, 0, 60, 1)
    y = sum(a * np.sign(np.sin(2 * np.pi * f * t)) for f, a in ((415, 0.5), (523, 0.45)))
    y = band(y, 350, 2600, 1.5) * on
    return room(y, 1.7, 1900, 0.6, 0.03)[:len(t)] * (1 - fall(t, length - 0.4, length))


def power(length):
    """The street's power fails: the hum sags, contactors drop out, silence."""
    t = T(length)
    sag = 1 - 0.55 * fall(t, 0.5, 2.1)
    ph = 2 * np.pi * np.cumsum(50 * sag) / RATE
    hum = sum(np.sin(k * ph) * a for k, a in ((1, .5), (2, 1), (4, .5), (6, .3), (8, .18), (12, .1))) * (1 - fall(t, 1.2, 2.3)) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 9 * t + 2 * np.sin(5 * t))))
    things = [(a, (band(noise(4000) * np.exp(-T(0.2)[:4000] / 0.004), 250, 5200) + 0.8 * np.sin(2 * np.pi * 110 * T(0.2)[:4000]) * np.exp(-T(0.2)[:4000] / 0.03)) * l)
              for a, l in ((0.12, .5), (0.31, .35), (0.74, .6), (1.02, .8), (1.10, .5), (1.95, 1.0))]
    return room(band(hum, 40, 1500) * 0.32 + lay(length, things), 1.2, 2200, 0.35)[:len(t)]


def save(name, y, peak=0.8, squash=1.0):
    y = np.asarray(y, float)
    y = y / np.percentile(np.abs(y), 99.93)
    y = np.tanh(y * squash) / np.tanh(squash)
    y *= peak / np.abs(y).max()
    k = int(0.004 * RATE)
    e = np.ones(len(y))
    e[-k:] = np.linspace(1, 0, k)
    y = y * (e if y.ndim == 1 else e[:, None])
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1 if y.ndim == 1 else 2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print("%-26s %5.2f s  loudness %.3f" % (name, len(y) / RATE, float(np.sqrt((y ** 2).mean()))))


def main():
    save("S_TD_Cut_Knock_China", room(china(1.0, 0.10, 0.9), 0.35, 4200, 0.22), 0.75)
    save("S_TD_Cut_Knock_Glass", room(tumbler(1.0, 0.16, 0.7), 0.35, 5200, 0.22), 0.7)
    save("S_TD_Cut_Knock_Metal", room(metal(1.0, 0.35, 0.8), 0.4, 4200, 0.22), 0.7)
    save("S_TD_Cut_Knock_Wood", room(wood(1.0), 0.35, 2600, 0.25), 0.85)
    s = T(0.3)
    save("S_TD_Cut_Knock_Soft", room(band(noise(len(s)) * np.exp(-s / 0.03), 60, 520) + np.sin(2 * np.pi * 88 * s) * np.exp(-s / 0.05), 0.3, 1200, 0.15), 0.6)
    save("S_TD_Cut_Break_China", crash(china, 46, 0.62, 1.1), 0.9, 1.4)
    save("S_TD_Cut_Break_Glass", crash(tumbler, 60, 0.75, 1.0), 0.85, 1.4)
    save("S_TD_Cut_Rattle", rattle(9.0), 0.75, 1.2)
    save("S_TD_Cut_Scrape", scrape(4.5), 0.7)
    save("S_TD_Cut_Cracks", cracks(4.2), 0.92, 1.6)
    save("S_TD_Cut_Roar", roar(17.0), 0.95, 1.8)
    save("S_TD_Cut_Sirens", sirens(16.0), 0.5)
    save("S_TD_Cut_Alarm", alarm(9.0), 0.45)
    save("S_TD_Cut_Power", power(3.0), 0.75)


if __name__ == "__main__":
    main()
