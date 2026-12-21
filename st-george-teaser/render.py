#!/usr/bin/env python3
"""Render the St. George teaser from plan.json (timing taken from the reference TikTok template).

  python3 render.py out.mp4               full render, silent audio track
  python3 render.py out.mp4 --no-text     same edit with no text, labels or text shading
  python3 render.py sheet.png --sheet     storyboard: one frame per shot
  python3 render.py prefix --stills 5.2,9 single frames

To use real footage: put the file in clips/ and set "file" (and "ss", the start second) in plan.json.
A slot whose "file" is null renders as a labelled placeholder.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, 'plan.json')))
W, H = P['size']; FPS = P['fps']; SHOTS = P['shots']; END = P['end']
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
C = {k: rgb(v) for k, v in P['colors'].items()}
for i, s in enumerate(SHOTS):
    s['f0'] = round(s['t'] * FPS); s['f1'] = round((SHOTS[i + 1]['t'] if i + 1 < len(SHOTS) else END) * FPS)
NF = round(END * FPS)
NOTEXT = '--no-text' in sys.argv
TITLE, TITLE_B, SUB, SUB_B = 'Cinzel-Black.ttf', 'Cinzel-Bold.ttf', 'Outfit-Medium.ttf', 'Outfit-ExtraBold.ttf'
_f = {}
def font(n, s):
    if (n, s) not in _f: _f[n, s] = ImageFont.truetype(os.path.join(HERE, 'fonts', n), s)
    return _f[n, s]
def fit(n, text, maxw, cap):
    s = cap
    while max(font(n, s).getlength(l) for l in text.split('\n')) > maxw: s -= 2
    return font(n, s)
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3

# ---- footage / placeholders
_ph, _rd = {}, {}
def placeholder(key, w):
    if (key, w) not in _ph:
        g = np.linspace(0, 1, H)[:, None, None]; r = np.linspace(-1, 1, w)[None, :, None]
        a = np.array([44, 84, 134]) * (1 - g) + np.array([14, 34, 68]) * g
        a = a * (1 - 0.25 * r ** 2)
        im = Image.fromarray(np.broadcast_to(a, (H, w, 3)).astype(np.uint8).copy()); d = ImageDraw.Draw(im)
        if NOTEXT: _ph[key, w] = im; return im
        d.rectangle((26, 26, w - 26, H - 26), outline=C['gold'], width=3)
        lab = P['clips'][key]['label']
        d.multiline_text((w / 2, 520), 'CLIP:\n' + lab, font=fit(SUB, lab, w - 90, 46), fill=(190, 206, 228), anchor='mm', align='center', spacing=14)
        _ph[key, w] = im
    return _ph[key, w]
def footage(key, n, w):
    c = P['clips'][key]
    if not c.get('file'): return placeholder(key, w).copy()
    r = _rd.get((key, w))
    if r is None or n < r['n'] - 1:
        if r: r['p'].kill()
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-ss', str(c.get('ss', 0) + n / FPS), '-i', os.path.join(HERE, 'clips', c['file']),
            '-an', '-vf', f"fps={FPS},scale={w}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{H}:(iw-{w})*{c.get('cx', .5)}:(ih-{H})/2,"
            "eq=contrast=1.08:saturation=0.95", '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        r = _rd[key, w] = {'p': p, 'n': n, 'im': None}
    while r['n'] <= n:
        b = r['p'].stdout.read(w * H * 3)
        if len(b) < w * H * 3:
            if r['im'] is None: sys.exit(f"no frames from clip '{key}': check file/ss in plan.json")
            break  # clip shorter than its slot: hold last frame
        r['im'] = Image.frombytes('RGB', (w, H), b); r['n'] += 1
    return r['im'].copy()
def zoom(im, z):
    w, h = im.size; dx, dy = w * (1 - 1 / z) / 2, h * (1 - 1 / z) / 2
    return im.resize((w, h), Image.BICUBIC, box=(dx, dy, w - dx, h - dy))
ys = np.arange(H)
SCRIM = (1 - 0.62 * np.clip(1 - np.abs(ys - 1060) / 520, 0, 1) ** 0.8)[:, None, None]
def scrim(im): return im if NOTEXT else Image.fromarray((np.asarray(im, np.float32) * SCRIM).astype(np.uint8))

# ---- text
CY = 1060   # one centre line for every card and caption, so text never jumps between cuts
def block(im, text, sub, fill, over):
    if NOTEXT: return im
    f = fit(TITLE, text, 900, 150); lines = text.split('\n'); lh = f.size * 1.12
    L = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    y = CY - lh * (len(lines) - 1) / 2
    for i, l in enumerate(lines): d.text((W / 2, y + i * lh), l, font=f, fill=fill + (255,), anchor='mm')
    if sub: d.text((W / 2, y + (len(lines) - 1) * lh + f.size * .62 + 58), sub, font=font(SUB_B, 62), fill=C['gold'] + (255,), anchor='mm')
    return lay(im, L, over)
def lay(im, L, shadow=True):
    im = im.convert('RGBA')
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(12)))
        im.alpha_composite(sh)
    im.alpha_composite(L); return im.convert('RGB')
def end_title(im, T, n):
    """Reference end title: headline rolls like a slot machine, decelerating; other lines type on."""
    t = n / FPS; bh = 380
    roll = Image.new('RGBA', (W, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(roll)
    f = fit(TITLE, T['solid'], 900, 170)
    d.text((W / 2, 95), T['solid'], font=f, fill=C['light'] + (255,), anchor='mm')
    d.text((W / 2, 285), T['outline'], font=f, fill=(0, 0, 0, 0), stroke_width=4, stroke_fill=C['light'] + (255,), anchor='mm')
    a = np.asarray(roll, np.float32).copy(); a[..., :3] *= a[..., 3:] / 255
    p = min(t / 1.1, 1); pos = 4 * (1 - (1 - p) ** 3) * bh; vel = 4 * 3 * (1 - p) ** 2 / 1.1 * bh / FPS
    k = max(1, int(min(vel, 200) / 6)); acc = sum(np.roll(a, int(-pos + vel * j / k), 0) for j in range(k)) / k
    acc[..., :3] = np.where(acc[..., 3:] > 0, acc[..., :3] * 255 / np.maximum(acc[..., 3:], 1), 0)
    acc[..., 3] *= min(t / .25, 1)
    L = Image.new('RGBA', im.size, (0, 0, 0, 0))
    L.paste(Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), 'RGBA'), (0, CY - bh // 2)); d = ImageDraw.Draw(L)
    for txt, f, y, col, t0 in ((T['script'], fit(TITLE_B, T['script'], 880, 60), CY - bh / 2 - 45, C['gold'], .15),
                               (T['sub'], fit(SUB_B, T['sub'], 880, 72), CY + bh / 2 + 55, C['light'], .25)):
        m = int(len(txt) * min(max((t - t0) / .75, 0), 1))
        d.text((W / 2 - f.getlength(txt) / 2, y), txt[:m], font=f, fill=col + (255,), anchor='lm')
    return lay(im, L)
def leak(im, r):
    x = np.linspace(0, 1, W)[None, :, None]; y = np.linspace(0, 1, H)[:, None, None]
    g = np.exp(-((x + .25 * y - (r * 1.9 - .3)) / .33) ** 2) * math.sin(math.pi * r) * .75
    a = np.asarray(im, np.float32) / 255; c = np.array([1.0, .74, .32])
    return Image.fromarray((255 * (1 - (1 - a) * (1 - g * c))).astype(np.uint8))

def frame(fi):
    s = next(x for x in SHOTS if x['f0'] <= fi < x['f1']); n = fi - s['f0']; q = n / (s['f1'] - s['f0'])
    if 'bg' in s:
        im = Image.new('RGB', (W, H), C[s['bg']])
        return block(im, s['text'], s.get('sub'), C['light'] if s['bg'] == 'navy' else C['navy'], False) if s.get('text') else im
    if 'panels' in s:
        im = Image.new('RGB', (W, H), C['navy']); pw = W // 3
        for i, (key, t, _) in enumerate(s['panels']):
            m = fi - round(t * FPS)
            if m >= 0: im.paste(zoom(footage(key, m, pw), 1.02 + .05 * q), (i * pw, 0))
        if NOTEXT: return im
        im = scrim(im); L = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        f = fit(TITLE, '\n'.join(x[2] for x in s['panels']), pw - 36, 110)
        for i, (_, t, w) in enumerate(s['panels']):
            if fi >= round(t * FPS): d.text((i * pw + pw / 2, CY), w, font=f, fill=C['light'] + (255,), anchor='mm')
        return lay(im, L)
    im = zoom(footage(s['clip'], n, W), 1.02 + .06 * q)
    if 'bw_at' in s and fi >= round(s['bw_at'] * FPS): im = im.convert('L').convert('RGB')
    im = scrim(im)
    if s.get('text'): im = block(im, s['text'], s.get('sub'), C['light'], True)
    if 'title' in s and not NOTEXT: im = end_title(im, s['title'], n)
    for a, b in P['leaks']:
        if a <= fi / FPS < b: im = leak(im, (fi / FPS - a) / (b - a))
    return im

out = sys.argv[1]
if '--stills' in sys.argv:
    for t in sys.argv[-1].split(','): frame(round(float(t) * FPS)).save(f'{out}_{t}.png')
elif '--sheet' in sys.argv:
    S = [s for s in SHOTS if 'ref' in s]; cw, ch, cols = 300, 533, 7; rows = -(-len(S) // cols)
    sh = Image.new('RGB', (cols * (cw + 20) + 20, rows * (ch + 100) + 20), (245, 243, 238)); d = ImageDraw.Draw(sh)
    for i, s in enumerate(S):
        x, y = 20 + i % cols * (cw + 20), 20 + i // cols * (ch + 100)
        sh.paste(frame(s['f1'] - 2).resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x, y + ch + 8), f"{i + 1}.  {s['t']:.1f}–{s['f1'] / FPS:.1f}s", font=font(SUB_B, 24), fill=C['navy'])
        d.text((x, y + ch + 40), 'Template: ' + s['ref'], font=fit(SUB, 'Template: ' + s['ref'], cw, 20), fill=(90, 90, 90))
    sh.save(out)
else:
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for fi in range(NF): e.stdin.write(frame(fi).tobytes())
    e.stdin.close(); sys.exit(e.wait())
