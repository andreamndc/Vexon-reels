"""Original upbeat, clean instrumental bed for the 3099 Iowa reel (synthesised, royalty-free)."""
import numpy as np, wave, sys
SR = 44100
BPM = 116.5
BEAT = 60 / BPM
BAR = 4 * BEAT
TOTAL = 33.0
N = int(TOTAL * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))

def env(n, a=0.003, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(1, int(a * SR)); e[:na] *= np.linspace(0, 1, na)
    return e

def lp(x, cutoff):
    # one-pole lowpass
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a) * x[i] + a * s; y[i] = s
    return y

def hp(x, cutoff): return x - lp(x, cutoff)

def mtof(m): return 440 * 2 ** ((m - 69) / 12)

# ---- instruments
def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 45 + 85 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.001, 0.16) * 0.9

CLAP_BASE = hp(rng.normal(0, 1, int(0.25 * SR)), 900)
def clap():
    n = len(CLAP_BASE); e = env(n, 0.001, 0.07)
    for k in (0.008, 0.016):  # flam
        e[int(k * SR):] += 0.6 * env(n - int(k * SR), 0.001, 0.05)
    return CLAP_BASE * e * 0.25

HAT_BASE = hp(rng.normal(0, 1, int(0.08 * SR)), 6000)
def hat(d=0.03): return HAT_BASE * env(len(HAT_BASE), 0.001, d) * 0.10

def pluck(m, dur=0.35, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = mtof(m)
    x = sum((1 / k) * np.sin(2 * np.pi * f * k * t + k) * np.exp(-t * k * 6 / bright) for k in range(1, 7))
    return x * env(n, 0.002, dur * 0.35)

def marimba(m, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = mtof(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 30) + 0.15 * np.sin(2 * np.pi * f * 10 * t) * np.exp(-t * 60)
    return x * env(n, 0.001, 0.18)

def bass(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = mtof(m)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)
    e = env(n, 0.004, dur * 0.9); r = int(0.02 * SR); e[-r:] *= np.linspace(1, 0, r)
    return x * e * 0.5

def pad(notes, dur):
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for m in notes:
        for det in (-0.08, 0.08):
            x += np.sin(2 * np.pi * mtof(m + det) * t)
    a = int(0.4 * SR); e = np.ones(n); e[:a] = np.linspace(0, 1, a); e[-a:] *= np.linspace(1, 0, a)
    return x * e / len(notes) * 0.18

# ---- harmony: Fmaj7 - Am7 - Dm7 - Bbmaj7 (I - iii - vi - IV in F)
CH = [(53, [65, 69, 72, 76]), (57, [64, 67, 69, 72]), (50, [62, 65, 69, 72]), (46, [62, 65, 70, 74])]
MEL = [  # (beat offset within 2 bars, midi) simple happy hook
    (0, 72), (0.5, 76), (1, 77), (1.5, 76), (2.5, 72), (3, 74),
    (4, 76), (4.5, 72), (5, 69), (6, 72), (6.5, 74), (7, 76)]

BREAK0, BREAK1 = 11.5 * BAR, 12.0 * BAR       # short drop before the CTA
END = 15 * BAR                                 # final chord hit (just after the VO)
print('bar', BAR, 'end hit', END)

nbars = 15
for b in range(nbars):
    t0 = b * BAR
    root, chord = CH[b % 4]
    in_break = BREAK0 <= t0 + 0.01 < BREAK1 or (BREAK0 <= t0 + 2 * BEAT < BREAK1)
    # pad all the way
    add(pad(chord, BAR + 0.3), t0, 1.0)
    for beat in range(4):
        tb = t0 + beat * BEAT
        brk = BREAK0 <= tb < BREAK1
        if not brk:
            add(kick(), tb, 0.72)
            if beat in (1, 3): add(clap(), tb, 0.9, 0.05)
            add(hat(), tb + BEAT / 2, 1.0, 0.3)
            for s in (0.25, 0.75): add(hat(0.012), tb + s * BEAT, 0.35, -0.3)
            # bass: root on beat, octave pop on the "and"
            add(bass(root - 12, BEAT * 0.45), tb, 1.0)
            add(bass(root, BEAT * 0.3), tb + BEAT / 2, 0.55)
        # offbeat chord stabs (kept in the break, filtered feel)
        for m in chord:
            add(pluck(m, 0.3, 0.6 if brk else 1.0), tb + BEAT / 2, 0.12 if not brk else 0.07, -0.25 + 0.15 * (m % 4))
    # melody from bar 2, odd pairs
    if 1 <= b and not (BREAK0 <= t0 < BREAK1):
        if b % 2 == 1:
            for off, m in MEL:
                tt = t0 + off * BEAT
                if tt < BREAK0 or tt >= BREAK1:
                    add(marimba(m), tt, 0.21, 0.2)
        else:
            for off, m in MEL[:6]:
                add(marimba(m + 12), t0 + off * BEAT, 0.07, -0.2)

# riser into the drop back
n = int((BREAK1 - BREAK0) * SR); t = np.arange(n) / SR
rise = hp(rng.normal(0, 1, n), 2000) * (t / t[-1]) ** 2 * 0.12
add(rise, BREAK0, 1.0)
# drop-back impact
add(kick(), BREAK1, 1.0)

# final chord: ring out over the logo slot
root, chord = CH[0]
add(bass(root - 12, 2.0), END, 1.2)
add(kick(), END, 0.9)
for m in chord + [chord[0] + 12]:
    add(pluck(m, 2.2, 3.0), END, 0.12, 0.1 * (m % 3 - 1))
add(pad(chord, TOTAL - END), END, 1.4)
add(marimba(84, 1.2), END, 0.12)

mix = np.stack([L, R], 1)
# gentle glue + fade tail
mix = np.tanh(mix * 1.3) / 1.3
fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() * 1.12
out = sys.argv[1] if len(sys.argv) > 1 else 'music.wav'
w = wave.open(out, 'w'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close(); print('wrote', out)
