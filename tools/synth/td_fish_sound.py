"""THE DROP - what the home screen's fish says when it's poked: a synthesized stand-in, a wet double "bloop".

    python tools/synth/td_fish_sound.py export/audio
Writes S_TD_Fish.wav (0.6 s, 48 kHz mono 16-bit). To use another sound, replace that file with your own WAV (16-bit
PCM) and run unreal/Python/td_ue_home.py again.
"""
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def bubble(f0, f1, secs, decay):
    """A bubble: a sine whose pitch rises as it rings down."""
    n = int(SR * secs)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / secs) ** 0.6
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t / decay) * np.clip(t / 0.004, 0, 1)
    return np.sin(phase) * env


def main(out):
    x = np.zeros(int(SR * 0.6))
    for at, f0, f1, secs, decay, gain in ((0.02, 280.0, 760.0, 0.16, 0.050, 1.0), (0.17, 420.0, 1150.0, 0.12, 0.035, 0.7),
                                          (0.27, 620.0, 1500.0, 0.08, 0.022, 0.35)):
        b = bubble(f0, f1, secs, decay) * gain
        i = int(at * SR)
        x[i:i + b.size] += b
    # a breath of water behind it
    n = x.size
    t = np.arange(n) / SR
    hiss = rng.standard_normal(n)
    hiss = np.convolve(hiss, np.ones(24) / 24.0, mode="same")
    x += 0.05 * hiss * np.exp(-t / 0.12)
    x = x / np.abs(x).max() * 0.7                      # -3 dBFS peak
    with wave.open(out + "/S_TD_Fish.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
