#!/usr/bin/env python3
"""Original, royalty-free instrumental bed for the reel (synthesised here, no samples, no copyrighted music).
120 BPM, A minor (Am-F-C-G). Filtered build-up, then the drop lands exactly on the section flash.

Usage: make_music.py out.wav total_seconds drop_at_seconds
"""
import sys, numpy as np
from scipy.signal import butter, sosfilt

OUT, TOTAL, DROP = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
SR = 44100; BPM = 120; B = 60 / BPM
N = int(TOTAL * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def put(buf, at, sig, g=1.0):
    i = int(at * SR)
    if i >= N or i + len(sig) <= 0: return
    s = sig[max(0, -i):]; i = max(0, i); s = s[:N - i]; buf[i:i + len(s)] += g * s
def both(at, sig, g=1.0, pan=0.0):
    put(L, at, sig, g * (1 - max(0, pan))); put(R, at, sig, g * (1 + min(0, pan)))
def nf(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, d, det=0.0):
    t = np.arange(int(d * SR)) / SR; out = 0
    for dd in (-det, 0, det):
        out = out + 2 * ((t * f * (1 + dd)) % 1) - 1
    return out / 3

# beat grid aligned so beat 0 of the drop == DROP
def beat_t(k): return DROP + k * B
first = -int(DROP / B) - 1

# ---- drums
kt = np.arange(int(0.38 * SR)) / SR
KICK = np.sin(2 * np.pi * (45 * kt + (150 - 45) / 18 * (1 - np.exp(-18 * kt)))) * np.exp(-kt * 9)
KICK += 0.3 * np.exp(-kt * 300) * rng.normal(0, 1, len(kt)); KICK = np.tanh(KICK * 1.6)
ct = np.arange(int(0.25 * SR)) / SR
CLAP = bp(rng.normal(0, 1, len(ct)), 900, 3500) * (np.exp(-ct * 22) + 0.6 * np.exp(-((ct - 0.012) * 400) ** 2))
ht = np.arange(int(0.06 * SR)) / SR
HAT = hp(rng.normal(0, 1, len(ht)), 7000) * np.exp(-ht * 70)
OHAT = hp(rng.normal(0, 1, int(0.2 * SR)), 6500) * np.exp(-np.arange(int(0.2 * SR)) / SR * 18)

CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
ROOTS = [33, 29, 36, 31]

# sidechain envelope (pump) from kicks after the drop
pump = np.ones(N)
for k in range(0, int((TOTAL - DROP) / B) + 1):
    i = int(beat_t(k) * SR); seg = np.arange(int(B * SR))
    e = 1 - 0.55 * np.exp(-seg / SR * 9); j = min(N, i + len(e)); pump[i:j] = np.minimum(pump[i:j], e[:j - i])

pad_L = np.zeros(N); pad_R = np.zeros(N); arp = np.zeros(N); bass = np.zeros(N)
for k in range(first, int((TOTAL - DROP) / B) + 2):
    t0 = beat_t(k)
    if t0 > TOTAL: break
    bar = (k // 4) % 4
    post = t0 >= DROP - 1e-6
    # pad: one chord per bar
    if k % 4 == 0:
        for m in CHORDS[bar]:
            for o, pan in ((0, -0.4), (12, 0.4)):
                s = saw(nf(m + o), 4 * B, 0.006) * np.minimum(1, np.arange(int(4 * B * SR)) / (0.08 * SR))
                s *= np.minimum(1, (4 * B - np.arange(len(s)) / SR) / 0.1)
                put(pad_L if pan < 0 else pad_R, t0, s, 0.09)
    # 16th-note pluck arp
    for q in range(4):
        tt = t0 + q * B / 4; ch = CHORDS[bar]; m = ch[(k * 4 + q) % 3] + 12 * (1 + (q == 3))
        d = int(0.22 * SR); a = saw(nf(m), 0.22, 0.003) * np.exp(-np.arange(d) / SR * 16)
        put(arp, tt, a, 0.11)
    if post:
        both(t0, KICK, 0.85)
        if k % 2 == 1: both(t0, CLAP, 0.42)
        for q in range(4): both(t0 + q * B / 4, HAT, 0.16 if q % 2 else 0.09, pan=0.25)
        if True: both(t0 + B / 2, OHAT, 0.08, pan=-0.2)
        # bass 8ths
        for q in range(2):
            m = ROOTS[bar] + (12 if (k * 2 + q) % 4 == 3 else 0); d = B / 2
            s = saw(nf(m), d, 0.004) + 0.6 * np.sin(2 * np.pi * nf(m) * np.arange(int(d * SR)) / SR)
            s *= np.exp(-np.arange(len(s)) / SR * 3) * np.minimum(1, (d - np.arange(len(s)) / SR) / 0.01)
            put(bass, t0 + q * d, s, 0.32)
    else:
        if (k % 4) == 0: both(t0, KICK, 0.45)  # sparse heartbeat-free pulse in the build

# filter sweep on arp + pad during the build
t = np.arange(N) / SR
build = np.clip(t / DROP, 0, 1)
def sweep(x, lo, hi):
    out = np.zeros_like(x); blk = 2048
    for i in range(0, N, blk):
        c = lo * (hi / lo) ** (build[i] if t[i] < DROP else 1)
        out[i:i + blk] = lp(x[max(0, i - 4096):i + blk], c)[-len(x[i:i + blk]):]
    return out
arp = sweep(arp, 500, 5000); pad_L = sweep(pad_L, 400, 3200); pad_R = sweep(pad_R, 400, 3200)
bass = lp(bass, 900)
# stereo ping-pong delay on arp (dotted 8th)
dl = int(0.75 * B * SR); aL = arp.copy(); aR = arp.copy()
aR[dl:] += 0.35 * arp[:-dl]; aL[2 * dl:] += 0.22 * arp[:-2 * dl]
# riser into the drop
rs = np.clip((t - (DROP - 2.0)) / 2.0, 0, 1) * (t < DROP)
riser = hp(rng.normal(0, 1, N), 2000) * rs ** 2 * 0.12

L += (pad_L + 0.6 * pad_R + aL + bass) * pump + riser
R += (pad_R + 0.6 * pad_L + aR + bass) * pump + riser
# downlifter / crash on the drop
cr = hp(rng.normal(0, 1, int(2.5 * SR)), 4000) * np.exp(-np.arange(int(2.5 * SR)) / SR * 1.6)
both(DROP, cr, 0.12)

mix = np.stack([L, R], 1)
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
mix /= np.abs(mix).max() * 1.12
import wave
w = wave.open(OUT, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print('wrote', OUT)
