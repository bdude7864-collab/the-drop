"""THE DROP - the rain, synthesised: two stereo loops for TD_Weather rain. No recordings, nothing downloaded.

    python tools/synth/td_rain_sounds.py export/audio            (numpy only; Blender's Python will do)

  S_TD_Rain_Open.wav    steady rain in the open street, 28 s: single drops ticking on asphalt, sills and car roofs close by,
                        a few plopping in puddles, the crowd of drops round you, the far wash off the roofs, a gutter running
  S_TD_Rain_Under.wav   the same rain from under a roof, 28 s: drumming overhead, the street's wash with its top taken off,
                        heavy drips from the edge close by with the space round them, a downpipe running

Rain is not white noise. It is made here the way it is made outside: hundreds of thousands of separate impacts, each a short
click with the ring of what it hit, laid out at random times and strengths (a few are much louder than the rest), summed. Far
ones lose their top end to the air and to walls. Every layer is laid out and filtered round the loop (circular convolution), so the
end runs into the beginning without a seam. Levels: -23 LUFS (BS.1770), peaks under -3 dBFS.
"""
import os
import sys
import wave

import numpy as np

SR = 48000
SECS = 28
N = SR * SECS
F = np.fft.rfftfreq(N, 1.0 / SR)


def loop_noise(rng, gain):
    """Noise with the amplitude spectrum gain(f), exactly N long, so it loops; unit RMS."""
    spec = gain(np.maximum(F, 1.0)) * np.exp(2j * np.pi * rng.random(F.size))
    spec[0] = 0.0
    x = np.fft.irfft(spec, N)
    return x / (x.std() + 1e-12)


def slow(rng, lo, hi, depth_db):
    """A slow random gain round 1, looping: +- depth_db (two deviations)."""
    x = loop_noise(rng, lambda f: ((f >= lo) & (f <= hi)) / f)
    return 10.0 ** (np.clip(x, -2.2, 2.2) / 2.0 * depth_db / 20.0)


def band(f, lo, hi, order=1):
    return 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order)) / np.sqrt(1.0 + (f / hi) ** (2 * order))


def filt(x, gain):
    return np.fft.irfft(np.fft.rfft(x) * gain(np.maximum(F, 1.0)), N)


def scatter(rng, rate, kernels, spread=1.0, tail=1.1, centre=0.0, rate_gain=None):
    """Impacts at random times, `rate` a second, each with one of the kernels, a random strength (log-normal, `tail` wide)
    and a place between left and right. Returns (left, right)."""
    out = np.zeros((2, N))
    each = max(1, int(rate * SECS / len(kernels)))
    for k in kernels:
        at = rng.integers(0, N, each)
        if rate_gain is not None:                         # more of them in the gusts
            at = at[rng.random(each) < rate_gain[at] / rate_gain.max()]
        amp = np.exp(tail * rng.standard_normal(at.size) - 0.5 * tail * tail) * rng.choice([-1.0, 1.0], at.size)
        pan = np.clip(centre + spread * rng.uniform(-1.0, 1.0, at.size), -1.0, 1.0)
        kf = np.fft.rfft(k, N)
        for ch, g in ((0, np.sqrt(0.5 * (1.0 - pan))), (1, np.sqrt(0.5 * (1.0 + pan)))):
            imp = np.zeros(N)
            np.add.at(imp, at, amp * g)
            out[ch] += np.fft.irfft(np.fft.rfft(imp) * kf, N)
    return out


def tick(rng, f0, q_ms, noise_ms, bright, body):
    """One drop on something hard: a noisy click and the damped ring of what it hit."""
    n = int(SR * 0.030)
    t = np.arange(n) / SR
    c = rng.standard_normal(n) * np.exp(-t / (noise_ms * 0.001))
    s = np.fft.rfft(c)
    f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1.0)
    c = np.fft.irfft(s * band(f, bright * 0.35, bright * 1.6, 1), n)
    r = np.sin(2 * np.pi * f0 * t + rng.uniform(0, 6.28)) * np.exp(-t / (q_ms * 0.001))
    k = c / (np.abs(c).max() + 1e-9) + body * r
    k *= np.minimum(1.0, t / 0.00025) * np.clip((n / SR - t) / 0.004, 0.0, 1.0)
    return k / np.sqrt((k * k).sum())


def plop(rng, f0, ms, rise):
    """A drop into standing water: the bubble it traps rings, the pitch rising a little as it closes."""
    n = int(SR * max(0.05, ms * 0.007))
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f0 * (1.0 + rise * t / (ms * 0.001))) / SR
    k = np.sin(ph) * np.exp(-t / (ms * 0.001)) * np.minimum(1.0, t / 0.0012)
    k *= np.clip((n / SR - t) / 0.006, 0.0, 1.0)
    return k / np.sqrt((k * k).sum())


def room(rng, x, secs, bright, wet):
    """The space round it: a short diffuse tail, looping."""
    out = []
    n = int(SR * secs * 1.6)
    t = np.arange(n) / SR
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-6.9 * t / secs) * np.minimum(1.0, t / 0.004)
        h = np.fft.rfft(ir, N) * band(np.maximum(F, 1.0), 180.0, bright, 1)
        y = np.fft.irfft(np.fft.rfft(x[ch] * 0.75 + x[1 - ch] * 0.25) * h, N)
        out.append(x[ch] + wet * y / (np.sqrt((ir * ir).sum()) + 1e-9))
    return np.array(out)


def rms(x):
    return np.sqrt((x * x).mean()) + 1e-12


def at_level(x, db):
    return x * (10.0 ** (db / 20.0) / rms(x))


def lufs(x):
    """Integrated loudness (BS.1770-4) of a stereo loop."""
    def biquad(b, a):
        z = np.exp(-2j * np.pi * F / SR)
        return (b[0] + b[1] * z + b[2] * z * z) / (1.0 + a[0] * z + a[1] * z * z)
    h = biquad((1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, 0.73248077421585))
    h = h * biquad((1.0, -2.0, 1.0), (-1.99004745483398, 0.99007225036621))
    p = sum(np.fft.irfft(np.fft.rfft(c) * h, N) ** 2 for c in x)
    c = np.concatenate([[0.0], np.cumsum(np.concatenate([p, p[:int(0.4 * SR)]]))])
    s = np.arange(0, N, int(0.1 * SR))
    b = (c[s + int(0.4 * SR)] - c[s]) / int(0.4 * SR)
    b = b[-0.691 + 10 * np.log10(b + 1e-20) > -70.0]
    gate = -0.691 + 10 * np.log10(b.mean()) - 10.0
    return -0.691 + 10 * np.log10(b[-0.691 + 10 * np.log10(b + 1e-20) > gate].mean())


def master(x, target=-23.0, ceiling=0.70):
    for _ in range(3):
        x = x * 10.0 ** ((target - lufs(x)) / 20.0)
        over = np.abs(x) > 0.5 * ceiling
        knee = 0.5 * ceiling
        x = np.where(over, np.sign(x) * (knee + (ceiling - knee) * np.tanh((np.abs(x) - knee) / (ceiling - knee))), x)
    return x


def octaves(x):
    s = np.abs(np.fft.rfft(x.mean(axis=0))) ** 2
    out = {}
    for c in (63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000):
        m = (F >= c / 1.41421) & (F < c * 1.41421)
        out[c] = 10 * np.log10(s[m].sum() + 1e-20)
    top = max(out.values())
    return {k: round(float(v - top), 1) for k, v in out.items()}


def crowd(rng):
    """The drops within 20 m: too many to count, still grainy."""
    ks = [tick(rng, rng.uniform(1400, 5200), rng.uniform(0.8, 2.2), rng.uniform(0.5, 1.6), rng.uniform(2600, 6800), rng.uniform(0.1, 0.5))
          for _ in range(26)]
    return scatter(rng, 5200, ks, 1.0, 1.05)


def gutter(rng, rate, lo, hi, centre):
    """Water running in a gutter: a stream of bubbles that comes and goes, over the rush of the water itself."""
    pulse = slow(rng, 0.4, 5.0, 7.0)
    ks = [plop(rng, np.exp(rng.uniform(np.log(lo), np.log(hi))), rng.uniform(7, 24), rng.uniform(-0.02, 0.10)) for _ in range(30)]
    x = scatter(rng, rate, ks, 0.25, 0.8, centre, pulse)
    rush = loop_noise(rng, lambda f: band(f, lo * 0.7, hi * 1.3, 2)) * slow(rng, 0.3, 3.0, 3.0)
    return at_level(x, 0.0) + 0.55 * rush[None, :] * np.array([[np.sqrt(0.5 * (1 - centre))], [np.sqrt(0.5 * (1 + centre))]])


def open_street():
    rng = np.random.default_rng(1212)
    gust = slow(rng, 0.04, 0.35, 2.2)
    # far: every roof and road for a hundred metres round, its top end lost in the air
    far = np.array([loop_noise(rng, lambda f: band(f, 170.0, 1500.0, 1) * f ** -0.38) for _ in range(2)]) * slow(rng, 0.03, 0.2, 1.6)
    low = np.array([loop_noise(rng, lambda f: band(f, 45.0, 190.0, 2) * f ** -0.5) for _ in range(2)])
    near = crowd(rng) * gust
    # single drops close by: asphalt and slabs (dry, dark), a sill, a car roof (a small tin tock)
    hard = [tick(rng, rng.uniform(900, 2600), rng.uniform(1.0, 3.0), rng.uniform(0.8, 2.4), rng.uniform(1900, 5200), rng.uniform(0.2, 0.7))
            for _ in range(18)]
    tin = [tick(rng, rng.uniform(420, 980), rng.uniform(5.0, 11.0), rng.uniform(0.6, 1.2), rng.uniform(1800, 3600), rng.uniform(0.9, 1.6))
           for _ in range(7)]
    wet = [plop(rng, rng.uniform(1100, 3600), rng.uniform(5, 13), rng.uniform(0.02, 0.16)) for _ in range(14)]
    close = at_level(scatter(rng, 95, hard, 1.0, 1.0), 0.0)
    cars = at_level(scatter(rng, 9, tin, 0.35, 0.7, 0.55), 0.0)
    pools = at_level(scatter(rng, 13, wet, 0.9, 0.8), 0.0)
    run = at_level(gutter(rng, 46, 420, 1500, -0.55), 0.0)
    mix = (at_level(far, -3.0) + at_level(low, -13.0) + at_level(near, -5.5) + 10 ** (-13.5 / 20) * close * gust
           + 10 ** (-24.0 / 20) * cars + 10 ** (-21.5 / 20) * pools + 10 ** (-18.5 / 20) * run)
    mix = room(rng, mix, 0.55, 3800.0, 0.10)
    return master(np.array([filt(c, lambda f: 1.0 / np.sqrt(1.0 + (f / 11500.0) ** 4)) for c in mix]))


def under_roof():
    rng = np.random.default_rng(2121)
    # the street's wash, round the corner and through the doorway
    far = np.array([loop_noise(rng, lambda f: band(f, 130.0, 900.0, 1) * f ** -0.55) for _ in range(2)]) * slow(rng, 0.03, 0.25, 2.0)
    street = np.array([filt(c, lambda f: 1.0 / np.sqrt(1.0 + (f / 1500.0) ** 3)) for c in crowd(rng)])
    # overhead: the same drops on a slab or a felt roof, heard through it as a soft drumming
    thud = [tick(rng, rng.uniform(170, 620), rng.uniform(4.0, 11.0), rng.uniform(1.0, 2.5), rng.uniform(420, 1100), rng.uniform(0.8, 1.8))
            for _ in range(22)]
    drum = scatter(rng, 900, thud, 0.9, 0.9) * slow(rng, 0.05, 0.4, 1.6)
    # the edge: heavy drips, a few steady ones that keep their own time
    drip = [plop(rng, rng.uniform(700, 2100), rng.uniform(9, 24), rng.uniform(0.04, 0.22)) for _ in range(9)]
    slap = [tick(rng, rng.uniform(600, 1700), rng.uniform(2.0, 5.0), rng.uniform(1.5, 3.5), rng.uniform(1500, 3800), rng.uniform(0.4, 1.0))
            for _ in range(9)]
    edge = 0.9 * scatter(rng, 2.6, drip, 0.8, 0.5) + 0.8 * scatter(rng, 4.4, slap, 0.9, 0.5)
    for beats, pan, k in ((23, -0.5, drip[0]), (17, 0.35, slap[2]), (31, 0.7, drip[4])):   # whole numbers of beats in the loop
        at = ((np.arange(beats) + 0.10 * rng.uniform(-1, 1, beats)) * N / beats).astype(int) % N
        imp = np.zeros(N)
        np.add.at(imp, at, rng.uniform(0.8, 1.6, beats))
        y = np.fft.irfft(np.fft.rfft(imp) * np.fft.rfft(k, N), N)
        edge += np.array([y * np.sqrt(0.5 * (1 - pan)), y * np.sqrt(0.5 * (1 + pan))])
    pipe = gutter(rng, 38, 260, 900, 0.6)
    mix = (at_level(far, -3.0) + at_level(street, -9.5) + at_level(drum, -6.0) + 10 ** (-20.0 / 20) * at_level(pipe, 0.0))
    mix = room(rng, mix, 0.7, 1900.0, 0.18)
    mix = mix + room(rng, at_level(edge, -15.0), 0.9, 3400.0, 0.55)
    return master(np.array([filt(c, lambda f: 1.0 / np.sqrt(1.0 + (f / 8000.0) ** 4)) for c in mix]))


def seam(x):
    """The jump over the loop point against the usual step from one sample to the next (about 1 when there is no click)."""
    d = np.abs(np.diff(x, axis=1))
    return round(float(np.abs(x[:, 0] - x[:, -1]).max() / (d.mean() * 2.5)), 2)


def write(path, x):
    rng = np.random.default_rng(5)
    d = np.round(np.clip(x, -1, 1) * 32767.0 + rng.uniform(-0.5, 0.5, x.shape) + rng.uniform(-0.5, 0.5, x.shape)).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.T.tobytes())


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, make in (("S_TD_Rain_Open", open_street), ("S_TD_Rain_Under", under_roof)):
        x = make()
        write(os.path.join(out, name + ".wav"), x)
        print("%s: %d s, %.1f LUFS, peak %.1f dBFS, seam %.2f, octaves %s" % (
            name, SECS, lufs(x), 20 * np.log10(np.abs(x).max()), seam(x), octaves(x)))


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(args[-1] if args and "--" not in sys.argv else os.path.join(here, "..", "..", "export", "audio"))
