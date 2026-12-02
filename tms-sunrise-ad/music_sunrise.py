#!/usr/bin/env python3
"""Original 7.0 s emotional-cinematic cue in the style of the client's Comprehensive ads:
muffled warm chords -> the sound "opens up" on the turn -> bright rising felt-piano ostinato -> deep sub hits
-> resolve with a bell sparkle. B-flat major. No samples or third-party audio.

Locked to the edit: 1.6 s eyes open / smile (filter opens, riser lands, ostinato starts),
2.8 s benefit (sub hit, ostinato climbs), 5.0 s end card (sub boom, Bb resolve + bell), fade by 7.0.
Usage: python3 music_sunrise.py out.wav"""
import sys, wave
import numpy as np

import os
SR = 48000
E = lambda k, d: float(os.environ.get(k, d))
DUR = E('CUE_DUR', 7.0)
n = int(SR * DUR)
t = np.arange(n) / SR
rng = np.random.default_rng(3)
T_TURN, T_BEN, T_MID, T_END = E('CUE_TURN', 1.6), E('CUE_BEN', 2.8), E('CUE_MID', 3.9), E('CUE_END', 5.0)
T_FLIP = E('CUE_FLIP', -1)  # optional sparkle bells (e.g. a number flip)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def onepole(x, cut):
    """One-pole low-pass; cut can be a scalar or a per-sample array (Hz)."""
    cut = np.broadcast_to(np.asarray(cut, float), x.shape)
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def add(bus, sig, start, pan=0.0, gain=1.0):
    i0 = int(start * SR)
    L = min(len(sig), n - i0)
    if L <= 0:
        return
    bus[i0:i0 + L, 0] += sig[:L] * gain * np.sqrt((1 - pan) / 2)
    bus[i0:i0 + L, 1] += sig[:L] * gain * np.sqrt((1 + pan) / 2)


# ---- instruments ----------------------------------------------------------------------------------
def felt_piano(m, vel=0.6, length=3.0, bright=1.0):
    """Soft felt piano: inharmonic partials, 3 slightly detuned strings, soft hammer, brightness that decays."""
    L = int(length * SR); tt = np.arange(L) / SR
    f0 = hz(m); B = 0.00035
    sig = np.zeros(L)
    for k in range(1, 11):
        fk = k * f0 * np.sqrt(1 + B * k * k)
        if fk > 12000:
            break
        amp = (1 / k ** 1.35) * (0.55 + 0.45 * vel * bright) ** (k - 1)
        dec = 0.9 + 0.55 * k + f0 / 900
        for det in (-0.7, 0.0, 0.8):
            ph = rng.uniform(0, 2 * np.pi)
            sig += amp / 3 * np.sin(2 * np.pi * fk * (1 + det / 1731) * tt + ph) * np.exp(-tt * dec)
    sig *= 1 - np.exp(-tt / 0.006)                      # felt: soft attack
    ham = rng.standard_normal(int(0.02 * SR)) * np.exp(-np.arange(int(0.02 * SR)) / (0.004 * SR))
    ham = np.convolve(ham, np.ones(24) / 24, 'same') * 0.08
    sig[:len(ham)] += ham
    sig[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))
    return sig * vel


def pad_voice(m, length):
    L = int(length * SR); tt = np.arange(L) / SR
    s = np.zeros(L)
    for det in (-6, 0, 7):  # cents
        f = hz(m) * 2 ** (det / 1200)
        ph = rng.uniform(0, 2 * np.pi)
        for k in range(1, 14):
            if k * f > 9000:
                break
            s += np.sin(2 * np.pi * k * f * tt + ph * k) / k
    return s / 3


def bell(m, vel=0.3, length=3.0):
    L = int(length * SR); tt = np.arange(L) / SR
    f = hz(m)
    idx = 2.2 * np.exp(-tt * 3)
    s = np.sin(2 * np.pi * f * tt + idx * np.sin(2 * np.pi * f * 3.5 * tt)) * np.exp(-tt * 1.6)
    s += 0.3 * np.sin(2 * np.pi * f * 2.0 * tt) * np.exp(-tt * 3.0)
    return s * (1 - np.exp(-tt / 0.002)) * vel


def sub_boom(vel=0.8, length=2.2):
    L = int(length * SR); tt = np.arange(L) / SR
    f = 38 + 34 * np.exp(-tt * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.9)
    s += 0.25 * np.sin(2 * np.pi * np.cumsum(f) * 2 / SR) * np.exp(-tt * 4)
    return s * (1 - np.exp(-tt / 0.004)) * vel


def riser(length, vel=0.2):
    """Soft reversed-swell: filtered noise + reversed piano shimmer, crescendo into the downbeat."""
    L = int(length * SR); tt = np.arange(L) / SR
    nz = rng.standard_normal(L)
    nz = onepole(onepole(nz, 400 + 5000 * (tt / length) ** 2), 6000)
    env = (tt / length) ** 2.4
    return nz * env * vel


# ---- arrangement (B-flat major) ---------------------------------------------------------------
Bb2, Eb3, F3, G3, Bb3 = 46, 51, 53, 55, 58
CH = {  # pad / block-chord voicings
    'Eb': [39, 51, 55, 58, 65],          # Eb add9 (Eb Bb G Bb F)
    'Bb': [46, 53, 58, 62, 65],          # Bb (Bb F Bb D F)
    'Gm': [43, 50, 55, 58, 65],          # Gm7 (G D G Bb F)
    'Eb7': [39, 51, 55, 62, 67],         # Ebmaj7 (Eb G D G)
    'BbE': [46, 53, 58, 62, 65, 70],     # Bb resolve
}
sections = [(0.0, T_TURN, 'Eb'), (T_TURN, T_BEN, 'Bb'), (T_BEN, T_MID, 'Gm'), (T_MID, T_END, 'Eb7'), (T_END, DUR, 'BbE')]

pad = np.zeros((n, 2))
for s0, s1, c in sections:
    a, b = max(0, s0 - 0.05), min(DUR, s1 + 0.25)
    L = int((b - a) * SR); tt = np.arange(L) / SR
    env = np.minimum(1, tt / 0.35) * np.minimum(1, (tt[-1] - tt) / 0.3 + 0.0)
    for j, m in enumerate(CH[c]):
        add(pad, pad_voice(m, b - a) * env * (0.45 if m < 45 else 0.55), a, pan=(j - 2) * 0.25)
# the "opening": pad low-passed and muffled before the turn, opens on the smile
cut = 380 + 2600 * np.clip((t - (T_TURN - 0.25)) / 0.7, 0, 1) ** 1.5 + 900 * np.clip((t - T_END) / 0.4, 0, 1)
for c in range(2):
    pad[:, c] = onepole(onepole(pad[:, c], cut), cut * 1.4)
pad *= 0.045

keys = np.zeros((n, 2))
# block chords: struck slow and soft (like the TMS sample), muffled at first
for st, c, v in [(0.0, 'Eb', 0.5), (0.8, 'Eb', 0.38), (T_TURN, 'Bb', 0.55), (T_BEN, 'Gm', 0.5), (T_MID, 'Eb7', 0.45), (T_END, 'BbE', 0.62)]:
    for j, m in enumerate(CH[c][1:]):
        add(keys, felt_piano(m, v * (0.9 if j == 0 else 0.7), 3.2, bright=0.6 if st < T_TURN else 1.0), st + j * 0.012, pan=(j - 2) * 0.18)
for c in range(2):
    keys[:, c] = onepole(keys[:, c], 700 + 6000 * np.clip((t - (T_TURN - 0.2)) / 0.5, 0, 1))

# bright felt-piano ostinato from the turn, climbing in register at the benefit (like the Ads_1 sample)
ost = np.zeros((n, 2))
STEP = 0.2 * 2  # 0.4 s per note
pat = {'Bb': [70, 74, 77, 74], 'Gm': [74, 77, 79, 82], 'Eb7': [74, 79, 82, 86]}
tt0 = T_TURN; i = 0
while tt0 < T_END - 0.05:
    c = 'Bb' if tt0 < T_BEN else ('Gm' if tt0 < T_MID else 'Eb7')
    m = pat[c][i % 4]
    v = 0.30 + 0.12 * (tt0 - T_TURN) / (T_END - T_TURN)
    add(ost, felt_piano(m, v, 1.8), tt0, pan=0.35 if i % 2 else -0.25)
    tt0 += STEP; i += 1
# end-card melody: resolve high and let it ring
for st, m, v in [(T_END, 86, 0.36), (T_END + 0.4, 82, 0.28), (T_END + 0.8, 77, 0.26), (T_END + 1.2, 74, 0.24)]:
    add(ost, felt_piano(m, v, 1.9), st, pan=0.2)

fx = np.zeros((n, 2))
add(fx, riser(0.9, 0.16), T_TURN - 0.9)
add(fx, riser(0.6, 0.10), T_END - 0.6)
add(fx, sub_boom(0.32), T_BEN)
add(fx, sub_boom(0.50), T_END)
add(fx, bell(94, 0.12, 2.0), T_END, pan=0.3)
if T_FLIP > 0:
    for j, m in enumerate([89, 94, 98]):
        add(fx, bell(m, 0.07, 1.6), T_FLIP + j * 0.06, pan=-0.4 + 0.4 * j)
add(fx, bell(89, 0.08, 1.8), T_END + 0.4, pan=-0.3)

music = pad + keys * 0.9 + ost * 0.8
for c in range(2):  # high-pass the musical parts at ~110 Hz so only the sub hits own the low end
    music[:, c] -= onepole(onepole(music[:, c], 110), 110)
dry = music + fx

# ---- stereo hall reverb (decorrelated, darkened noise IR, 25 ms pre-delay) ---------------------
ir_len = int(2.4 * SR); it = np.arange(ir_len) / SR
wet = np.zeros_like(dry)
for c in range(2):
    ir = rng.standard_normal(ir_len) * np.exp(-it * 2.6)
    ir = onepole(ir, 5000)
    ir[:int(0.025 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    N = 1 << int(np.ceil(np.log2(n + ir_len)))
    src = dry[:, c] - fx[:, c] * 0.7   # keep subs mostly dry
    wet[:, c] = np.fft.irfft(np.fft.rfft(src, N) * np.fft.rfft(ir, N))[:n]
out = dry + wet * 0.28

# master: gentle fade-in, fade-out over the last 0.7 s, soft limiting, ~ -18 dB RMS bed
out *= np.minimum(1, t / 0.08)[:, None] * np.clip((DUR - t) / 0.7, 0, 1)[:, None] ** 1.2
out /= np.max(np.abs(out))
out = np.tanh(out * 1.4) / np.tanh(1.4) * 0.84
pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(sys.argv[1])
