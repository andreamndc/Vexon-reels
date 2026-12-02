#!/usr/bin/env python3
"""Original 7.0 s warm acoustic-guitar cue (Karplus-Strong plucked strings + soft shaker + low kick),
timed to the ad: 0-2 s calm picking -> 2 s lift on the smile (rhythm enters) -> 3.5 s motion -> 5 s resolve strum.
No samples or third-party audio. Usage: python3 music_guitar.py out.wav"""
import sys, wave
import numpy as np

SR, DUR = 48000, 7.0
n = int(SR * DUR)
t = np.arange(n) / SR
mix = np.zeros((n, 2))
rng = np.random.default_rng(11)
E8 = 1 / 3  # eighth note at 90 BPM


def T(x):
    """Map the cue's original beat grid (cuts at 2.0 / 3.5 / 5.0 s) onto the edit's cuts (1.6 / 2.8 / 5.0 s)."""
    if x <= 2.0:
        return x * 0.8
    if x <= 3.5:
        return 1.6 + (x - 2.0) * 0.8
    if x <= 5.0:
        return 2.8 + (x - 3.5) * (2.2 / 1.5)
    return x


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(m, start, vel=0.5, length=2.4, pan=0.0, bright=0.5):
    start = T(start)
    """Karplus-Strong string with a body-resonance tone filter."""
    i0 = int(start * SR); L = min(int(length * SR), n - i0)
    if L <= 0:
        return
    p = int(round(SR / hz(m)))
    buf = rng.uniform(-1, 1, p)
    # soften the excitation (pick position / brightness)
    for _ in range(int((1 - bright) * 4) + 1):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = np.empty(L)
    decay = 0.996 + 0.003 * min(1, (m - 40) / 40) * 0  # keep long sustain
    for k in range(L):
        v = buf[k % p]
        out[k] = v
        buf[k % p] = decay * 0.5 * (v + buf[(k + 1) % p])
    out -= np.convolve(out, np.ones(64) / 64, mode='same') * 0.0
    env = np.minimum(1, np.arange(L) / (0.002 * SR))
    env[-int(0.06 * SR):] *= np.linspace(1, 0, int(0.06 * SR))
    out *= env * vel
    mix[i0:i0 + L, 0] += out * (1 - pan) / 2 ** 0.5
    mix[i0:i0 + L, 1] += out * (1 + pan) / 2 ** 0.5


def strum(notes, start, vel=0.45, spread=0.018, length=2.6):
    for j, m in enumerate(notes):
        pluck(m, start + j * spread, vel * (0.85 + 0.15 * rng.random()), length, pan=(j - len(notes) / 2) * 0.12, bright=0.35)


def shaker(start, vel=0.05):
    start = T(start)
    i0 = int(start * SR); L = min(int(0.09 * SR), n - i0)
    if L <= 0:
        return
    s = rng.standard_normal(L)
    s = s - np.convolve(s, np.ones(6) / 6, mode='same')  # high-pass-ish
    s *= np.exp(-np.arange(L) / (0.025 * SR)) * vel
    mix[i0:i0 + L, 0] += s * 0.8; mix[i0:i0 + L, 1] += s


def kick(start, vel=0.35):
    start = T(start)
    i0 = int(start * SR); L = min(int(0.35 * SR), n - i0)
    if L <= 0:
        return
    tt = np.arange(L) / SR
    f = 50 + 70 * np.exp(-tt * 30)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * vel
    mix[i0:i0 + L] += s[:, None] * 0.7


# Key of G. Shapes (MIDI): G, D/F#, Em7, Cadd9, G
G_ = [43, 47, 50, 55, 59, 67]
D_ = [42, 50, 57, 62, 66]
Em = [40, 47, 52, 55, 62, 67]
C_ = [48, 52, 55, 62, 64]
pattern = [0, 3, 2, 4, 1, 3, 2, 4]  # travis-style index into the chord's notes (bass first)


def pick(chord, start, steps, vel=0.36):
    for i in range(steps):
        k = pattern[i % 8]
        m = chord[min(k, len(chord) - 1)] if k else chord[0]
        pluck(m, start + i * E8, vel * (1.15 if k == 0 else 1.0), 2.2, pan=(m - 55) / 30, bright=0.45)


# 0-2 s: calm - single fingerpicked G, sparse
pick(G_, 0.0, 6, 0.30)
# 2-3.5 s: lift on the smile - D/F# strum then picking, shaker + kick enter
strum(D_, 2.0, 0.40)
pick(D_, 2.0 + 2 * E8, 2, 0.30)
# 3.5-5 s: motion - Em7 -> Cadd9
strum(Em, 3.5, 0.38)
pick(Em, 3.5 + 2 * E8, 1, 0.30)
strum(C_, 4.33, 0.38)
pick(C_, 4.33 + 2 * E8, 1, 0.28)
# 5-7 s: resolve - full G strum, ring out, high melody notes
strum(G_, 5.0, 0.48, spread=0.022, length=2.0)
pluck(74, 5.67, 0.26, 1.33, 0.3); pluck(71, 6.0, 0.22, 1.0, 0.3)
for b in np.arange(2.0, 5.0, E8):
    shaker(b + E8 / 2, 0.035)
    shaker(b, 0.02)
for b in [2.0, 2.67, 3.5, 4.33, 5.0]:
    kick(b, 0.32)

# room reverb
ir_t = np.arange(int(1.2 * SR)) / SR
wet = np.zeros_like(mix)
for c in range(2):
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 4.0); ir[0] = 0
    m2 = 2 * n + len(ir)
    wet[:, c] = np.fft.irfft(np.fft.rfft(mix[:, c], m2) * np.fft.rfft(ir, m2))[:n] * 0.03
out = mix + wet
# gentle low-pass to warm the strings (one-pole)
a = np.exp(-2 * np.pi * 7000 / SR)
for c in range(2):
    y = np.empty(n); acc = 0.0
    x = out[:, c]
    for i in range(n):
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    out[:, c] = y
out *= np.minimum(1, t / 0.05)[:, None] * np.clip((DUR - t) / 0.6, 0, 1)[:, None]
out = np.tanh(out / np.max(np.abs(out)) * 1.3) * 0.85
pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(sys.argv[1])
