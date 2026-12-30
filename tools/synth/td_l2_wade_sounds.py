# THE DROP - Layer 2: steps through still water (the flooded hollow at the foot of the debris cone, World/TDWadeZone).
#   python tools/synth/td_l2_wade_sounds.py <out dir>  ->  S_TD_Wade_01..04.wav (0.75 s, 48 kHz, mono, 16 bit)
# One leg pushing through: the low rush of water shoved aside, a slap as the shin breaks the surface, and the drip and
# bubble of what runs back. The footsteps play them in place of the ground's own steps while you're in it, lower and
# louder the deeper it gets. Seeded, so they're the same each run.
import os
import sys
import wave

import numpy as np

SR = 48000
DUR = 0.75


def band(x, lo, hi):
    """Band-limit by FFT, with soft edges a quarter-octave wide."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    m = np.clip((f - lo * 0.84) / (lo * 0.16), 0.0, 1.0) * np.clip((hi * 1.19 - f) / (hi * 0.19), 0.0, 1.0)
    return np.fft.irfft(X * m, len(x))


def bubble(n, at, f0, tau, rise, amp):
    """A small bubble: a decaying tone whose pitch climbs as it closes (Minnaert)."""
    out = np.zeros(n)
    i = int(at * SR)
    L = min(n - i, int(SR * tau * 6.0))
    if L <= 0:
        return out
    t = np.arange(L) / SR
    f = f0 * (1.0 + rise * t / tau)
    out[i:i + L] = amp * np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau) * np.clip(t / 0.0008, 0.0, 1.0)
    return out


def wade(seed):
    rng = np.random.default_rng(seed)
    n = int(SR * DUR)
    t = np.arange(n) / SR
    # the push: water shoved aside, swelling as the leg comes through and dying away
    p0 = rng.uniform(0.02, 0.06)
    push_env = np.clip((t - p0) / 0.16, 0.0, 1.0) ** 1.5 * np.exp(-np.clip(t - p0 - 0.16, 0.0, None) / 0.14)
    push = band(rng.normal(0.0, 1.0, n), 120.0, 900.0) * push_env * 0.9
    push += band(rng.normal(0.0, 1.0, n), 900.0, 2600.0) * push_env * 0.22
    # the slap where the shin breaks the surface
    s0 = p0 + rng.uniform(0.12, 0.2)
    slap_env = np.where(t >= s0, np.exp(-(t - s0) / 0.025), 0.0) * np.clip((t - s0) / 0.003, 0.0, 1.0)
    slap = band(rng.normal(0.0, 1.0, n), 700.0, 6500.0) * slap_env * 0.55
    # what runs back: bubbles and drips, thinning out
    drips = np.zeros(n)
    for _ in range(int(rng.integers(9, 15))):
        at = s0 + rng.exponential(0.12)
        if at > DUR - 0.05:
            continue
        drips += bubble(n, at, rng.uniform(380.0, 1500.0), rng.uniform(0.006, 0.022), rng.uniform(0.15, 0.5),
                        rng.uniform(0.05, 0.22) * np.exp(-(at - s0) / 0.25))
    x = push + slap + drips
    x = np.tanh(x * 1.6) / 1.6
    fade = np.clip((DUR - t) / 0.08, 0.0, 1.0)
    x *= fade
    x *= 0.12 / max(np.sqrt(np.mean(x ** 2)), 1e-9)       # RMS about -18 dBFS
    return np.clip(x, -0.98, 0.98)


def write(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767.0).astype("<i2").tobytes())


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for k, seed in enumerate((4101, 4117, 4133, 4159), 1):
        x = wade(seed)
        p = os.path.join(out, "S_TD_Wade_%02d.wav" % k)
        write(p, x)
        print("%s  peak %.2f  rms %.3f" % (p, np.max(np.abs(x)), np.sqrt(np.mean(x ** 2))))


if __name__ == "__main__":
    main()
