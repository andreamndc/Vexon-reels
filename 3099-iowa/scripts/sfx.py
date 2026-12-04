"""Subtle sound-design layer (no music): soft pops, airy whooshes, camera shutter for Polaroids, letter ticks, end chime."""
import numpy as np, wave
SR = 48000; T = 33.0; N = int(T * SR)
L = np.zeros(N); R = np.zeros(N); rng = np.random.default_rng(1)

src = open('render_iowa.py').read(); i = src.index('CUES = ['); j = src.index(']', src.index("'chime')")) + 1
CUES = eval(src[i + 7:j])
CUES += [(8.05 + k * 0.06, 'tick') for k, c in enumerate('3099 IOWA') if c != ' ']

def onepole(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for k in range(len(x)): s = (1 - a) * x[k] + a * s; y[k] = s
    return y

def pop():
    n = int(0.07 * SR); t = np.arange(n) / SR
    f = 320 + 520 * np.exp(-t / 0.012)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.018) * 0.55

def tick():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.004) * 0.25

def whoosh():
    n = int(0.42 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n)
    lo = onepole(x, 2500); band = lo - onepole(lo, 300)
    return band * np.sin(np.pi * t / t[-1]) ** 3 * 0.9

def shutter():
    n = int(0.12 * SR); out = np.zeros(n)
    for off, g in ((0, 1.0), (0.05, 0.7)):
        m = int(0.018 * SR); t = np.arange(m) / SR
        c = rng.normal(0, 1, m); c = c - onepole(c, 1500)
        st = int(off * SR); out[st:st + m] += c * np.exp(-t / 0.004) * g
    return out * 0.6

def chime():
    n = int(1.8 * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1046.5, 1.0, 0.7), (1568.0, 0.5, 0.5), (2093.0, 0.25, 0.3)))
    att = int(0.004 * SR); x[:att] *= np.linspace(0, 1, att)
    return x * 0.35

BANK = {'pop': (pop(), 0, 0.0), 'tick': (tick(), 0, 0.0), 'shutter': (shutter(), 0, 0.0), 'chime': (chime(), 0, 0.0)}
WH = whoosh()
for tc, kind in CUES:
    if kind == 'whoosh':
        sig, lead = WH, 0.2
        pan = np.linspace(-0.6, 0.6, len(sig))
    else:
        sig, lead = BANK[kind][0], 0.0
        pan = np.zeros(len(sig))
    st = max(0, int((tc - lead) * SR)); e = min(N, st + len(sig)); s = sig[:e - st]; p = pan[:e - st]
    L[st:e] += s * np.sqrt(0.5 * (1 - p)); R[st:e] += s * np.sqrt(0.5 * (1 + p))

mix = np.stack([L, R], 1); mix /= np.abs(mix).max() * 1.12
w = wave.open('work/sfx.wav', 'w'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close(); print(len(CUES), 'cues')
