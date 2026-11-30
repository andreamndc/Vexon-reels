"""Synthesized sound design for the GSD expansion animation (no third-party samples).

usage: python3 sfx.py full|map out.wav
Events are timed to the animation timeline in gsd.html.
"""
import sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def env_ad(n, a, d):
    """attack (s) then exponential decay with time constant d (s)."""
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    return att * np.exp(-np.maximum(t - a, 0) / d)


def bell(freq, dur=1.6, amp=0.22, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    partials = [(1, 1.0, 1.0), (2.0, 0.35 * bright, 0.55), (3.01, 0.16 * bright, 0.35), (4.17, 0.08 * bright, 0.22)]
    s = sum(g * np.sin(2 * np.pi * freq * r * t) * env_ad(n, 0.004, dur * k * 0.45) for r, g, k in partials)
    return amp * s


def onepole_sweep(x, f0, f1, mode='lp'):
    """time-varying one-pole filter, cutoff swept exponentially f0->f1."""
    n = len(x); fc = f0 * (f1 / f0) ** (np.arange(n) / n)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty(n); z = 0.0
    for i in range(n):
        z = (1 - a[i]) * x[i] + a[i] * z
        y[i] = z
    return y if mode == 'lp' else x - y


def whoosh(dur=0.55, f0=500, f1=4500, amp=0.32, peak=0.7):
    n = int(dur * SR); t = np.linspace(0, 1, n)
    noise = rng.standard_normal(n)
    bp = onepole_sweep(onepole_sweep(noise, f0 * 1.8, f1 * 1.8), f0 * 0.5, f1 * 0.5, 'hp')
    shape = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)
    return amp * bp / (np.abs(bp).max() + 1e-9) * shape


def pop(amp=0.35):
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 180 * np.exp(-t * 25) + 90
    ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * env_ad(n, 0.002, 0.035)


def pad(freqs, dur, amp=0.09, att=0.9, rel=0.8):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            s += np.sin(2 * np.pi * ff * t) + 0.25 * np.sin(2 * np.pi * 2 * ff * t) + 0.08 * np.sin(2 * np.pi * 3 * ff * t)
    e = np.clip(t / att, 0, 1) * np.clip((dur - t) / rel, 0, 1)
    e = e ** 1.5 * (1 + 0.04 * np.sin(2 * np.pi * 0.7 * t))
    return amp * s / len(freqs) * e


def shimmer(dur=1.0, amp=0.08):
    out = np.zeros(int(dur * SR))
    for i, f in enumerate([1760, 2217.46, 2637.02, 3520]):
        b = bell(f, 0.8, amp, 0.4); o = int(i * 0.06 * SR)
        out[o:o + len(b)] += b[:len(out) - o]
    return out


def reverb(x, mix=0.25):
    y = x.copy()
    for d, g in [(0.029, .5), (0.037, .45), (0.041, .42), (0.053, .38), (0.067, .33), (0.079, .3)]:
        k = int(d * SR); buf = np.zeros(len(x))
        buf[k:] = x[:-k]
        for _ in range(5):  # crude feedback comb tail
            buf[k:] += g * buf[:-k] * 0.6
        y += mix * g * buf / 3
    return y


A4, Cs5, E5, A5 = 440.0, 554.37, 659.26, 880.0


def build(kind):
    dur = 8.0 if kind == 'full' else 6.2
    L = np.zeros(int((dur + 0.6) * SR)); R = np.zeros_like(L)

    def add(sig, t, pan=0.0):
        o = int(t * SR); s = sig[:len(L) - o]
        L[o:o + len(s)] += s * np.sqrt((1 - pan) / 2) * 1.41
        R[o:o + len(s)] += s * np.sqrt((1 + pan) / 2) * 1.41

    # F1: soft low swell under the map fade-in, then California pop + chime
    add(pad([110, 164.81], 1.4, amp=0.07, att=0.5, rel=0.8), 0.0, 0)
    add(pop(0.30), 0.58, -0.45)
    add(bell(A4, 1.8, 0.20), 0.60, -0.45)
    # F2–F4: whoosh along each line, ascending chime on landing (pan follows west->east)
    for start, note, pan in [(1.0, Cs5, -0.1), (1.7, E5, 0.15), (2.4, A5, 0.45)]:
        add(whoosh(0.55), start, pan - 0.2)
        add(bell(note, 1.6, 0.18), start + 0.5, pan)
        add(pop(0.12), start + 0.5, pan)
    # F5: network pulse shimmer + soft chord
    add(shimmer(1.2, 0.07), 3.12, 0.1)
    add(bell(A4 / 2, 2.0, 0.10, 0.5), 3.1, 0)
    if kind == 'full':
        # F6: transition swoosh, warm resolving pad under the message, logo chime
        add(whoosh(0.6, 3000, 400, 0.18, 0.4), 4.05, 0)
        add(pad([220, 277.18, 329.63, 440], 3.9, amp=0.10, att=0.7, rel=1.2), 4.2, 0)
        add(pad([110], 3.9, amp=0.06, att=0.7, rel=1.2), 4.2, 0)
        add(bell(A5, 2.0, 0.11, 0.6), 5.45, 0.0)
        add(bell(E5 * 2, 1.5, 0.05, 0.4), 5.52, 0.2)
    else:
        # hold, then a gentle reverse swoosh back to the opening frame
        add(pad([220, 277.18, 329.63], 2.2, amp=0.05, att=0.6, rel=1.0), 3.6, 0)
        add(whoosh(0.6, 3000, 400, 0.14, 0.35), 5.6, 0)

    L, R = reverb(L), reverb(R)
    st = np.stack([L, R], 1)[:int(dur * SR)]
    fade = int(0.25 * SR); st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st *= 0.8 / np.abs(st).max()
    return (st * 32767).astype('<i2')


if __name__ == '__main__':
    kind, out = sys.argv[1], sys.argv[2]
    data = build(kind)
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
