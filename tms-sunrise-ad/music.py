#!/usr/bin/env python3
"""Original 7.0 s warm piano + pad cue, timed to the ad's beats (no samples, no third-party audio).
0-2 s calm (soft pad, sparse notes) -> 2 s lift on the smile -> 3.5 s gentle motion -> 5 s resolve on the end card.
Usage: python3 music.py out.wav"""
import sys, wave
import numpy as np

SR, DUR = 48000, 7.0
n = int(SR * DUR)
t = np.arange(n) / SR
mix = np.zeros((n, 2))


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


def piano(m, start, length=2.2, vel=0.5, pan=0.0):
    start = T(start)
    i0 = int(start * SR); L = min(int(length * SR), n - i0)
    if L <= 0:
        return
    tt = np.arange(L) / SR
    f = hz(m)
    sig = np.zeros(L)
    for k, a in enumerate([1.0, 0.42, 0.20, 0.10, 0.05], 1):
        sig += a * np.sin(2 * np.pi * f * k * tt * (1 + 0.0004 * k)) * np.exp(-tt * (1.6 + 0.9 * k))
    sig *= np.minimum(1, tt / 0.006) * vel
    sig[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    mix[i0:i0 + L, 0] += sig * (1 - pan) / 2 ** 0.5
    mix[i0:i0 + L, 1] += sig * (1 + pan) / 2 ** 0.5


def pad(notes, start, end, vel=0.10):
    start = T(start)
    end = T(end)
    i0, i1 = int(start * SR), min(n, int(end * SR))
    tt = np.arange(i1 - i0) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, (tt[-1] - tt) / 0.5 + 0.02)
    for m in notes:
        for det, side in [(-0.12, 0), (0.12, 1)]:
            f = hz(m) * 2 ** (det / 1200 * 100 / 12)
            s = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)) * env * vel
            mix[i0:i1, side] += s


# Key of D major. Chords: Dadd9 (calm) | G/D (lift on smile) | Bm7 -> Aadd4 (benefit) | D (resolve)
D, G, Bm, A = 50, 55, 59, 57
pad([D, D + 7, D + 14, D + 16], 0.0, 2.15, 0.07)          # D A E F#
pad([D, G + 7, G + 12, G + 16], 2.0, 3.65, 0.08)           # D D G B
pad([47, Bm + 3, Bm + 7, Bm + 10], 3.5, 4.3, 0.08)        # B D F# A
pad([45, A + 4, A + 7, A + 12], 4.25, 5.15, 0.08)         # A C# E A
pad([38, D + 7, D + 12, D + 16, D + 19], 5.0, 7.0, 0.09)  # D resolve

# piano: sparse at first, flowing 8ths (90 BPM -> 0.333 s) after the smile
calm = [(0.05, 74, .34), (0.72, 78, .26), (1.38, 76, .28)]
lift = [(2.0, 79, .46), (2.0, 67, .30), (2.33, 74, .30), (2.67, 78, .32), (3.0, 83, .34), (3.33, 81, .30)]
move = [(3.5, 78, .40), (3.5, 59, .30), (3.83, 74, .28), (4.17, 76, .30), (4.5, 76, .36), (4.5, 57, .28), (4.83, 73, .30)]
res = [(5.0, 74, .50), (5.0, 62, .34), (5.0, 50, .30), (5.33, 78, .32), (5.67, 81, .32), (6.0, 86, .30)]
for s, m, v in calm + lift + move + res:
    piano(m, s, 2.6 if s >= 5 else 1.9, v, pan=((m - 72) / 24))

# small room reverb (decaying-noise convolution)
rng = np.random.default_rng(7)
ir_t = np.arange(int(1.6 * SR)) / SR
wet = np.zeros_like(mix)
for c in range(2):
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 3.2)
    ir[0] = 0
    wet[:, c] = np.fft.irfft(np.fft.rfft(mix[:, c], 2 * n + len(ir)) * np.fft.rfft(ir, 2 * n + len(ir)))[:n] * 0.035
out = mix + wet
# fades: in 0.15 s, out over the last 0.6 s so nothing is cut at 7.0
out *= np.minimum(1, t / 0.15)[:, None] * np.clip((DUR - t) / 0.6, 0, 1)[:, None]
out = np.tanh(out / np.max(np.abs(out)) * 1.2) * 0.85
pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(sys.argv[1])
