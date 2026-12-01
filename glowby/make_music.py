#!/usr/bin/env python3
"""Synthesize original, royalty-free holiday arrangements of public-domain carols:
  jingle   - "Jingle Bells" (J. L. Pierpont, 1857), 4/4
  deck     - "Deck the Halls" (traditional Welsh), 4/4
  wewish   - "We Wish You a Merry Christmas" (traditional English), 3/4
Bells + bass + e-piano chords + sleigh bells + light reverb.
Usage: make_music.py out.wav [bpm=160] [total_seconds=12.5] [song=jingle]"""
import sys, wave
import numpy as np

SR = 44100
out = sys.argv[1]
BPM = float(sys.argv[2]) if len(sys.argv) > 2 else 160
TOTAL = float(sys.argv[3]) if len(sys.argv) > 3 else 12.5
SONG = sys.argv[4] if len(sys.argv) > 4 else 'jingle'
B = 60.0 / BPM
N = int(TOTAL * SR)
rng = np.random.default_rng(7)

def hz(n):  # note name -> frequency
    names = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}
    semis = names[n[0]] + (1 if '#' in n else 0) + 12 * (int(n[-1]) - 4)
    return 440.0 * 2 ** (semis / 12)

def add(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= len(buf): return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig)] += gain * sig

def bell(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for r, a, d in [(1, 1, 2.2), (2.0, .45, 3.5), (3.0, .22, 5), (4.16, .14, 7), (5.43, .07, 9)]:
        s += a * np.sin(2 * np.pi * f * r * t) * np.exp(-d * t)
    att = np.minimum(1, t / 0.004)
    return s * att

def epiano(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2*np.pi*f*t + 0.6*np.sin(2*np.pi*f*t)*np.exp(-6*t))
    return s * np.exp(-3.5 * t) * np.minimum(1, t / 0.006)

def bass(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2*np.pi*f*t) + 0.3*np.sin(4*np.pi*f*t)
    return s * np.exp(-4 * t) * np.minimum(1, t / 0.005)

def jingle(dur=0.25):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    x = np.diff(np.diff(np.concatenate([[0, 0], x])))      # crude high-pass -> shimmery
    t = np.arange(n) / SR
    # several tiny bell "clinks" in the shake
    for _ in range(5):
        f = rng.uniform(5000, 9000); o = rng.uniform(0, 0.03)
        x += 3*np.sin(2*np.pi*f*t) * np.exp(-60*np.maximum(t-o, 0)) * (t > o)
    return x * np.exp(-18 * t) * np.minimum(1, t / 0.002)

L = np.zeros(N); R = np.zeros(N)
def addst(start, sig, g, pan=0.0):
    add(L, start, sig, g * (1 - pan) / 1.0 if pan > 0 else g)
    add(R, start, sig, g * (1 + pan) if pan < 0 else g)

SONGS = {
  # Chorus, second ending so it resolves on C.
  'jingle': dict(meter=4, pickup=0, chords=['C','C','C','C','F','C','G7','C'], mel=[
    ('E5',1),('E5',1),('E5',2), ('E5',1),('E5',1),('E5',2), ('E5',1),('G5',1),('C5',1.5),('D5',.5),
    ('E5',4), ('F5',1),('F5',1),('F5',1.5),('F5',.5), ('F5',1),('E5',1),('E5',1),('E5',.5),('E5',.5),
    ('G5',1),('G5',1),('F5',1),('D5',1), ('C5',4)]),
  'deck': dict(meter=4, pickup=0, chords=['C','C','G7','C','C','C','G7','C'], mel=[
    ('G5',1.5),('F5',.5),('E5',1),('D5',1), ('C5',1),('D5',1),('E5',1),('C5',1),
    ('D5',.5),('E5',.5),('F5',.5),('D5',.5),('E5',1.5),('D5',.5), ('C5',1),('B4',1),('C5',2),
    ('G5',1.5),('F5',.5),('E5',1),('D5',1), ('C5',1),('D5',1),('E5',1),('C5',1),
    ('D5',.5),('E5',.5),('F5',.5),('D5',.5),('E5',1.5),('D5',.5), ('C5',1),('B4',1),('C5',2)]),
  'wewish': dict(meter=3, pickup=1, chords=['C','F','D7','G','E7','F','G7','C'], mel=[
    ('G4',1), ('C5',1),('C5',.5),('D5',.5),('C5',.5),('B4',.5), ('A4',1),('A4',1),('A4',1),
    ('D5',1),('D5',.5),('E5',.5),('D5',.5),('C5',.5), ('B4',1),('G4',1),('G4',1),
    ('E5',1),('E5',.5),('F5',.5),('E5',.5),('D5',.5), ('C5',1),('A4',1),('G4',.5),('G4',.5),
    ('A4',1),('D5',1),('B4',1), ('C5',3)]),
}
S = SONGS[SONG]; M = S['meter']; PU = S['pickup']
beat = 0.0
for n, d in S['mel']:
    f = hz(n)
    addst(beat*B, bell(f, min(d*B+1.2, 3)), 0.30, 0.15)
    addst(beat*B, bell(f*2, min(d*B+0.6, 2)), 0.07, -0.2)   # glockenspiel sparkle an octave up
    beat += d

tri = {'C': ['C4','E4','G4'], 'F': ['F3','A3','C4'], 'G7': ['G3','B3','D4','F4'], 'G': ['G3','B3','D4'],
       'D7': ['D4','F#4','A3','C4'], 'E7': ['E3','G#3','B3','D4']}
root = {'C': ('C3','G2'), 'F': ('F2','C3'), 'G7': ('G2','D3'), 'G': ('G2','D3'), 'D7': ('D3','A2'), 'E7': ('E2','B2')}
if PU:  # sleigh-bell shake under the pickup
    addst(0, jingle(PU*B), 0.08)
for bar, ch in enumerate(S['chords']):
    t0 = (PU + bar * M) * B
    last = bar == len(S['chords']) - 1
    if M == 4:   # oom-pah: bass on 1 & 3, chords on 2 & 4
        bass_beats, chord_beats = ([0] if last else [0, 2]), ([0] if last else [1, 3])
    else:        # waltz: bass on 1, chords on 2 & 3
        bass_beats, chord_beats = [0], ([0] if last else [1, 2])
    for k, bb in enumerate(bass_beats):
        addst(t0 + bb*B, bass(hz(root[ch][k % 2]), 2.5 if last else 2*B + .2), 0.32)
    for k in chord_beats:
        for n in tri[ch]:
            addst(t0 + k*B, epiano(hz(n), 3 if last else B + .3), 0.09, 0.3)
    if not last:
        for e in range(2*M):   # sleigh bells on 8ths, accents on the backbeats
            g = 0.10 if (e in (2, 6) if M == 4 else e in (0,)) else 0.05
            addst(t0 + e*B/2, jingle(), g, -0.4 if e % 2 else 0.4)
    else:
        addst(t0, jingle(0.6), 0.12)

# light stereo reverb (FFT convolution with decaying noise)
irn = int(1.4 * SR); ti = np.arange(irn) / SR
for ch, seed in ((L, 1), (R, 2)):
    ir = np.random.default_rng(seed).standard_normal(irn) * np.exp(-4.5 * ti) * 0.012
    wet = np.fft.irfft(np.fft.rfft(ch, N + irn) * np.fft.rfft(ir, N + irn))[:N]
    ch += wet
fade = np.ones(N); fl = int(0.9 * SR); fade[-fl:] = np.linspace(1, 0, fl) ** 2
st = np.stack([L * fade, R * fade], 1)
st = st / np.max(np.abs(st)) * 0.89
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes())
print(out, SONG, f"{TOTAL}s @ {BPM} BPM")
