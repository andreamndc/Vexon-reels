#!/usr/bin/env python3
"""Glowby holiday reel renderer: plan JSON -> finished 1080x1920 Instagram Reel.
ffmpeg decodes/grades/retimes the clips; Python composites snow, twinkles, flash transitions and
animated serif captions (white fill, red outline, colour emoji), then encodes with the music track.
Usage: render_glowby.py plan.json out.mp4 [--stills 1.0,8.5]
       render_glowby.py plan.json cover.png --cover   (plan "cover": {"t": sec, "captions": [...]})"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

plan_path, out = sys.argv[1], sys.argv[2]
stills = [float(s) for s in sys.argv[sys.argv.index('--stills') + 1].split(',')] if '--stills' in sys.argv else None
P = json.load(open(plan_path))
COVER = '--cover' in sys.argv
if COVER:   # one still at cover.t with the cover captions fully shown
    stills = [P['cover']['t']]
    P['captions'] = [dict(c, start=-10, end=1e9, fade_out=0) for c in P['cover']['captions']]
base = os.path.dirname(os.path.abspath(plan_path))
W, H = P.get('size', [1080, 1920]); FPS = P.get('fps', 30)
rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
STY = P['text_style']
FONT = rel(STY['font']); EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'

def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

# ---------- 1. base video via ffmpeg ----------
segs = P['segments']; ins, parts = [], []
for i, s in enumerate(segs):
    ins += ['-ss', str(s['ss']), '-t', str(s['to'] - s['ss']), '-i', rel(P['sources'][s['src']])]
    parts.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{s.get('speed', 1)},"
                 + ("" if s.get('interp') else f"fps={FPS},")
                 + (f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1," if s.get('interp') else "") + f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v{i}]")
g = P.get('grade', {})
fc = ';'.join(parts) + ';' + ''.join(f'[v{i}]' for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0," \
     f"eq=contrast={g.get('contrast',1.05)}:saturation={g.get('saturation',1.12)}:brightness={g.get('brightness',0)}," \
     f"colorbalance=rs={g.get('warm',.04)}:bs={-g.get('warm',.04)}:rh={g.get('warm',.04)/2}:bh={-g.get('warm',.04)/2}," \
     f"vignette=PI/5,format=rgb24[out]"
durs = [(s['to'] - s['ss']) / s.get('speed', 1) for s in segs]
cuts = np.cumsum(durs)[:-1].tolist(); TOTAL = float(sum(durs)); NF = int(round(TOTAL * FPS))
dec = subprocess.Popen(['ffmpeg', '-v', 'error', *ins, '-filter_complex', fc, '-map', '[out]',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)

# ---------- 2. text sprites ----------
def render_emoji(ch, h):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new('RGBA', (160, 160)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)

def is_emoji(w): return any(ord(c) > 0x2600 for c in w)

def word_sprite(word, size):
    """One word: white serif fill, thick red outline, soft drop shadow."""
    f = ImageFont.truetype(FONT, size); sw = max(3, int(size * STY.get('outline', 0.085)))
    if is_emoji(word):
        core = render_emoji(word, int(size * 0.95))
        pad = sw * 3; im = Image.new('RGBA', (core.width + 2*pad, int(size*1.3) + 2*pad))
        im.alpha_composite(core, (pad, pad + int(size * 0.12))); return im
    asc, desc = f.getmetrics(); tw = int(f.getlength(word)); pad = sw * 3
    im = Image.new('RGBA', (tw + 2*pad, asc + desc + 2*pad))
    d = ImageDraw.Draw(im)
    d.text((pad, pad), word, font=f, fill=hexrgb(STY['fill']) + (255,), stroke_width=sw,
           stroke_fill=hexrgb(STY['outline_color']) + (255,))
    # soft shadow underneath
    a = np.array(im)[..., 3]
    sh = Image.fromarray(a).filter(ImageFilter.GaussianBlur(size * 0.08))
    shadow = Image.new('RGBA', im.size, (40, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    out_im = Image.new('RGBA', (im.width, im.height + int(size*0.06)))
    out_im.alpha_composite(shadow, (0, int(size * 0.06))); out_im.alpha_composite(im, (0, 0))
    return out_im

def layout(cap):
    """-> list of (sprite np.float32 RGBA, x, y, word_index)."""
    size = cap['size']; lines = cap['lines']; lh = int(size * cap.get('leading', 1.12))
    space = int(size * 0.26); items = []; wi = 0
    y0 = cap['y'] - lh * len(lines) / 2
    for li, line in enumerate(lines):
        sprites = [word_sprite(w, size) for w in line.split(' ')]
        pad = max(3, int(size * STY.get('outline', 0.085))) * 3
        widths = [s.width - 2*pad for s in sprites]
        x = (W - (sum(widths) + space * (len(sprites) - 1))) / 2
        for s, w in zip(sprites, widths):
            items.append((np.asarray(s, np.float32) / 255, int(x - pad), int(y0 + li*lh - pad), wi))
            x += w + space; wi += 1
    return items

caps = [(c, layout(c)) for c in P['captions']]

def comp(frame, spr, x, y, alpha=1.0):
    h, w = spr.shape[:2]; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]; a = s[..., 3:4] * alpha
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a

def ease_out_back(t, k=1.7): t = min(max(t, 0), 1) - 1; return 1 + (k + 1) * t**3 + k * t**2

def draw_caption(frame, cap, items, t):
    t0, t1 = cap['start'], cap['end']
    if t < t0 or t > t1 + 0.01: return
    out_a = min(1, (t1 - t) / cap.get('fade_out', 0.25)) if cap.get('fade_out', 0.25) > 0 else 1
    stag = cap.get('stagger', 0.08); anim = cap.get('anim', 'rise')
    for spr, x, y, wi in items:
        lt = (t - t0 - wi * stag) / 0.35
        if lt <= 0: continue
        a = min(1, lt * 1.6) * out_a
        if anim == 'pop':
            sc = max(0.05, ease_out_back(lt))
            if abs(sc - 1) > 0.01:
                h, w = spr.shape[:2]; nw, nh = max(1, int(w*sc)), max(1, int(h*sc))
                im = Image.fromarray((spr * 255).astype(np.uint8)).resize((nw, nh), Image.BILINEAR)
                comp(frame, np.asarray(im, np.float32) / 255, x + (w - nw)//2, y + (h - nh)//2, a); continue
            comp(frame, spr, x, y, a)
        else:
            dy = int(40 * (1 - ease_out_back(lt, 1.2)))
            comp(frame, spr, x, y + dy, a)

# ---------- 3. snow + twinkles ----------
rng = np.random.default_rng(3)
def disc(r, blur):
    n = int(r * 2 + blur * 4 + 4); yy, xx = np.mgrid[:n, :n] - (n - 1) / 2
    d = np.sqrt(xx**2 + yy**2); a = np.clip((r + blur - d) / (2 * blur + 1e-3), 0, 1)
    s = np.ones((n, n, 4), np.float32); s[..., 3] = a; return s
SN = P.get('snow', {}); NS = SN.get('count', 0)
flakes = [dict(x=rng.uniform(0, W), y=rng.uniform(-H, H), r=r, v=40 + r*22 + rng.uniform(0, 30),
               sw=rng.uniform(10, 35), ph=rng.uniform(0, 6.3), fq=rng.uniform(.4, 1.1),
               a=SN.get('opacity', .8) * rng.uniform(.45, 1), spr=disc(r, .6 + r * .25))
          for r in rng.choice([2, 2.5, 3, 4, 5, 7], NS, p=[.25, .22, .2, .15, .1, .08])]

def star(n=90):
    yy, xx = np.mgrid[:n, :n] - (n - 1) / 2; ax, ay = np.abs(xx) + 1, np.abs(yy) + 1
    a = np.clip(1.6 / (ax * ay / 6 + 0.3) * np.exp(-(xx**2 + yy**2) / (n * n / 9)), 0, 1)
    a = np.maximum(a, np.exp(-(xx**2 + yy**2) / 30))
    s = np.ones((n, n, 4), np.float32); s[..., :3] = hexrgb('#fff4d6'); s[..., :3] /= 255; s[..., 3] = a; return s
STAR = star()
tw = []
for z in P.get('twinkles', []):
    for k in range(z['count']):
        tw.append(dict(t=rng.uniform(z['start'], z['end'] - 0.6), x=rng.uniform(*z['x']), y=rng.uniform(*z['y']),
                       s=rng.uniform(.35, .9)))

def draw_fx(frame, t):
    for f in flakes:
        y = (f['y'] + f['v'] * t) % (H + 40) - 20
        x = (f['x'] + f['sw'] * np.sin(f['fq'] * t * 6.28 + f['ph'])) % W
        comp(frame, f['spr'], int(x), int(y), f['a'])
    for s in tw:
        lt = (t - s['t']) / 0.6
        if 0 < lt < 1:
            k = np.sin(np.pi * lt); n = max(4, int(90 * s['s'] * k))
            im = Image.fromarray((STAR * 255).astype(np.uint8)).resize((n, n), Image.BILINEAR)
            comp(frame, np.asarray(im, np.float32) / 255, int(s['x'] - n/2), int(s['y'] - n/2), k)
    # warm flash on transitions
    for c in cuts:
        d = abs(t - c)
        if d < 0.22:
            a = 0.85 * (1 - d / 0.22) ** 1.5
            frame[:] = frame * (1 - a) + np.array(hexrgb('#fff3e0'), np.float32) / 255 * a

# ---------- 4. render loop ----------
want = None if stills is None else {int(round(s * FPS)) for s in stills}
if stills is None:
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
        '-r', str(FPS), '-i', '-', '-i', rel(P['music']), '-map', '0:v', '-map', '1:a',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '16M', '-bufsize', '32M',
        '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-c:a', 'aac', '-b:a', '192k', '-shortest',
        '-movflags', '+faststart', out], stdin=subprocess.PIPE)
fsz = W * H * 3
for i in range(NF):
    raw = dec.stdout.read(fsz)
    if len(raw) < fsz: break
    if want is not None and i not in want: continue
    t = i / FPS
    fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    draw_fx(fr, t)
    for cap, items in caps: draw_caption(fr, cap, items, t)
    b = (np.clip(fr, 0, 1) * 255 + .5).astype(np.uint8)
    if want is not None:
        fn = out if COVER else f'{out}_{t:05.2f}.png'; Image.fromarray(b).save(fn); print(fn)
    else: enc.stdin.write(b.tobytes())
dec.stdout.close(); dec.wait()
if stills is None: enc.stdin.close(); enc.wait(); print(out, f'{TOTAL:.2f}s', NF, 'frames')
