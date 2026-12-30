"""THE DROP - mixes the sound of the cutscene from the same shots and cues the game plays (unreal/Python/td_ue_cutscene.py, td_cut_script.py), for
films of it, and says how loud each shot gets. The knocks of the things that slide in the kitchen come from a log of the game
(Log LogTemp Verbose, lines with [TD knock]).

    python mix_cut_sound.py <folder with td_ue_cutscene.py> <folder with the WAVs> out.wav [knocks.txt]
"""
import os
import sys
import types
import wave

import numpy as np

RATE = 44100
SRC, WAV, OUT = sys.argv[1:4]
KNOCKS = sys.argv[4] if len(sys.argv) > 4 else None


class Any:
    def __init__(self, *a, **k):
        self.__dict__.update(k)

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return Any()

    def __call__(self, *a, **k):
        return Any()

    __add__ = __sub__ = __mul__ = __radd__ = lambda s, o: Any()


class Names:
    def __getattr__(self, n):
        return n


unreal = types.ModuleType("unreal")
unreal.__getattr__ = lambda n: Names() if n == "TDCut" else (lambda *a, **k: Any())
sys.modules["unreal"] = unreal
sys.path.insert(0, SRC)
text = open(os.path.join(SRC, "td_ue_cutscene.py")).read()
C = types.ModuleType("cut")
C.__file__ = os.path.join(SRC, "td_ue_cutscene.py")
exec(compile(text[:text.index("def place(")], "td_ue_cutscene.py", "exec"), C.__dict__)
C.struct = lambda cls, **k: types.SimpleNamespace(**k)
C.eal = types.SimpleNamespace(load_asset=lambda p: p)
C.V = lambda *a: a
unreal.Text = lambda t: t
unreal.TDCut = Names()
C.camera = lambda tag: (Any(), Any(), 40.0, Any(), Any())
import td_cut_script as S  # noqa: E402

shots, cues = S.film(C, *C.kitchen())
begin, t = {}, 0.0
for s in shots:
    begin[s.name] = t
    t += s.seconds
total = t + 1.5
print("  ".join("%s %.1f" % (n, b) for n, b in begin.items()), " end %.1f" % t)


def load(name):
    with wave.open(os.path.join(WAV, name + ".wav"), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(np.float32) / 32768.0
        assert w.getframerate() == RATE or w.getframerate() == 48000, (name, w.getframerate())
        if w.getframerate() != RATE:
            n = int(len(x) * RATE / w.getframerate())
            x = np.stack([np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)
    return np.repeat(x, 2, 1) if x.shape[1] == 1 else x


mix = np.zeros((int(total * RATE), 2), np.float32)
ordered = sorted(cues, key=lambda c: begin[c.shot] + c.time)
playing = []
for c in ordered:
    at = begin[c.shot] + c.time
    if c.do == "SOUND":
        name = c.asset.rsplit("/", 1)[-1]
        x = load(name)
        if "Rain" in name or "Rumble" in name:
            x = np.tile(x, (int(total * RATE / len(x)) + 1, 1))
        e = np.ones(len(x), np.float32) * c.amount
        if c.seconds > 0:
            k = min(int(c.seconds * RATE), len(x))
            e[:k] *= np.linspace(0, 1, k)
        playing.append([c.tag, at, x, e])
    elif c.do == "HUSH":
        for p in playing:
            if (c.tag in ("", p[0])) and p[1] <= at:
                i = int((at - p[1]) * RATE)
                k = max(1, int(max(c.seconds, 0.05) * RATE))
                if i < len(p[3]):
                    ramp = np.linspace(1, 0, k)[:len(p[3]) - i]
                    p[3][i:i + len(ramp)] *= ramp
                    p[3][i + len(ramp):] = 0
for tag, at, x, e in playing:
    i = int(at * RATE)
    n = min(len(x), len(mix) - i)
    mix[i:i + n] += x[:n] * e[:n, None]
if KNOCKS:
    rng = np.random.default_rng(3)
    for line in open(KNOCKS):
        if "[TD knock]" not in line:
            continue
        sec, what, kind, hard = line.split("[TD knock]")[1].split()[:4]      # seconds since the things were let loose
        sec = float(sec) + begin["Tilt"] + 0.02
        if sec > begin["Roofs"]:
            continue                                                         # the picture is somewhere else by then
        name = "S_TD_Cut_%s_%s" % ("Break" if what == "breaks" else "Knock", kind)
        if not os.path.exists(os.path.join(WAV, name + ".wav")):
            continue
        x = load(name)
        p = rng.uniform(0.88, 1.14)
        x = np.stack([np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        i = int(sec * RATE)
        n = min(len(x), len(mix) - i)
        if n > 0:
            mix[i:i + n] += x[:n] * (0.75 if what == "breaks" else 0.5 * min(1.0, max(0.08, float(hard) / 420.0)))         # as in Scene/TDCutRoom
for s in shots:
    p = mix[int(begin[s.name] * RATE):int((begin[s.name] + s.seconds) * RATE)]
    print("%-7s peak %.2f  loudness %.3f  over 1.0: %.2f %%" % (s.name, np.abs(p).max(), np.sqrt((p ** 2).mean()), 100 * (np.abs(p) > 1).mean()))
k = np.abs(mix).max(1)
gain = np.minimum(1.0, 0.94 / np.maximum(k, 1e-6))              # a limiter: down at once, up slowly
w = int(0.004 * RATE)
gain = np.minimum.reduceat(gain, np.arange(0, len(gain), w))
g, out = 1.0, []
for v in gain:
    g = min(v, g + 0.004)
    out.append(g)
out = np.array(out)
out = np.minimum(out, np.append(out[1:], 1.0))
env = np.interp(np.arange(len(mix)), np.arange(len(out)) * w, out)
mix = np.clip(mix * env[:, None], -0.98, 0.98)
with wave.open(OUT, "wb") as f:
    f.setnchannels(2)
    f.setsampwidth(2)
    f.setframerate(RATE)
    f.writeframes((mix * 32767).astype("<i2").tobytes())
