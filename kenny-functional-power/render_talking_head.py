#!/usr/bin/env python3
"""VEXON talking-head reel renderer (Dr. Kenny Spielvogel, "Functional power").

Applies the vexon-reel-editor house style (grade, grain, Oswald/Public Sans, cream + orange-box key words,
slam/flicker hook title, white flash / whip / punch transitions with shake + RGB split) to a single
talking-head source, with synced closed captions, a name/credential pop-up and jump cuts on pauses.

Usage:
  render_talking_head.py edit.json out.mp4
  render_talking_head.py edit.json stills_prefix --stills 1.0,7.0
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

E = json.load(open(sys.argv[1])); OUT = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(sys.argv[1]))
STILLS = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')] if '--stills' in sys.argv else None
W, H, FPS = 1080, 1920, 30
BEAT = 60 / E['bpm']
def P(p): return p if os.path.isabs(p) else os.path.join(HERE, p)
SRC = P(E['source']); FONTS = P(E['fonts_dir'])

def hex2rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
ORANGE, CREAM, NAVY = hex2rgb('#ff7a1a'), hex2rgb('#fbf7ef'), hex2rgb('#0b1525')
COL = {'orange': ORANGE, 'cream': CREAM, 'navy': NAVY}

_fc = {}
def font(kind, size):
    k = (kind, size)
    if k not in _fc:
        path, wt = {'title': ('Oswald.ttf', 650), 'title_bold': ('Oswald.ttf', 700), 'sub': ('PublicSans.ttf', 800),
                    'sub_medium': ('PublicSans.ttf', 600), 'sub_light': ('PublicSans.ttf', 300),
                    'serif': ('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf', None)}[kind]
        f = ImageFont.truetype(path if path.startswith('/') else os.path.join(FONTS, path), size)
        if wt:
            try: f.set_variation_by_axes([wt])
            except Exception: pass
        _fc[k] = f
    return _fc[k]

def clamp(x): return min(max(x, 0.0), 1.0)
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- timeline (segments of the source)
SEGS = E['segments']; t = 0.0
for s in SEGS:
    s['dur'] = s['out'] - s['in'] if 'in' in s else s['dur']; s['t0'] = t; t += s['dur']; s['t1'] = t
TOTAL = t
def seg_at(t):
    for k, s in enumerate(SEGS):
        if s['t0'] <= t < s['t1']: return k
    return len(SEGS) - 1
def out_time(src_t):
    for s in SEGS:
        if 'in' in s and s['in'] <= src_t <= s['out'] + 1e-6: return s['t0'] + src_t - s['in']
    return None

GRADE = ("eq=contrast=1.10:brightness=-0.02:saturation=0.88,"
         "colorbalance=rs=-0.04:bs=0.06:rm=0.03:bm=-0.02:rh=0.08:gh=0.02:bh=-0.07,vignette=angle=PI/4.5")

class Reader:
    def __init__(self): self.p = None; self.n = -1; self.last = None; self.start_t = None
    def open(self, src_t):
        if self.p: self.p.kill()
        self.p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-ss', f'{src_t:.4f}', '-i', SRC, '-an', '-vf',
                                   f'fps={FPS},scale={W}:{H},{GRADE}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE)
        self.start_t = src_t; self.n = -1
    def frame(self, src_t):
        want = int(round((src_t - (self.start_t or 0)) * FPS))
        if self.p is None or want < self.n or want - self.n > 90:
            self.open(src_t); want = 0
        while self.n < want:
            b = self.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3); self.n += 1
        return self.last if self.last is not None else np.zeros((H, W, 3), np.uint8)
RD = Reader()

ANCHOR = E.get('zoom_anchor', [540, 600])
def zoom_at(t):
    k = seg_at(t); s = SEGS[k]; lt = t - s['t0']
    z0, z1 = s.get('z', [1.0, 1.0]); z = z0 + (z1 - z0) * easeio(lt / s['dur'])
    for p in E.get('punches', []):              # emphasis punch-ins: snap in, ease back out
        d = t - p['t']
        if 0 <= d < p.get('hold', 1.2):
            a = p.get('amt', 0.08); z *= 1 + a * (ease(d / 0.08) if d < 0.08 else 1 - easeio((d - 0.08) / (p.get('hold', 1.2) - 0.08)))
    ph = ((t - E['drop']) % (2 * BEAT)) / BEAT  # subtle beat pulse after the drop
    if t > E['drop'] and s.get('src', True): z *= 1 + E.get('pulse', 0.01) * math.exp(-ph * 5)
    return z

def footage(t, extra_blur=0, zmul=1.0):
    k = seg_at(t); s = SEGS[k]
    if 'in' not in s: return np.zeros((H, W, 3), np.float32) + np.array(COL[s.get('fill', 'navy')], np.float32), 1
    img = Image.fromarray(RD.frame(s['in'] + t - s['t0']) if not STILLS else frame_still(s['in'] + t - s['t0']))
    z = zoom_at(t) * zmul
    if abs(z - 1) > 1e-3:
        ax, ay = ANCHOR; cw, ch = W / z, H / z
        x0 = min(max(ax - ax / z, 0), W - cw); y0 = min(max(ay - ay / z, 0), H - ch)
        img = img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    if extra_blur > 0.5: img = img.filter(ImageFilter.GaussianBlur(extra_blur))
    return np.asarray(img, np.float32), z

def frame_still(src_t):
    b = subprocess.run(['ffmpeg', '-v', 'quiet', '-ss', f'{src_t:.4f}', '-i', SRC, '-frames:v', '1', '-vf',
                        f'scale={W}:{H},{GRADE}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(H, W, 3)

def hblur(a, amt):
    if amt < 2: return a
    out = np.zeros_like(a)
    for j in range(7): out += np.roll(a, int((j - 3) * amt / 7), axis=1)
    return out / 7
def shift(a, dx):
    dx = int(dx); out = np.zeros_like(a)
    if 0 <= dx < W: out[:, dx:] = a[:, :W - dx]
    elif -W < dx < 0: out[:, :W + dx] = a[:, -dx:]
    return out
def band(cy, hgt, strength):
    ys = np.arange(H)
    return (np.clip(1 - np.abs(ys - cy) / hgt, 0, 1) ** 1.5 * strength).astype(np.float32)[:, None, None]

# ---------------------------------------------------------------- captions
CAPS = []
for c in E['captions']:
    a, b = out_time(c['start']), out_time(c['end'])
    hl = [h.lower() for h in c.get('highlight', [])]
    words = c['text'].split()
    flags = [False] * len(words)
    for h in hl:                                 # mark contiguous phrase matches
        hw = h.split()
        for i in range(len(words) - len(hw) + 1):
            if [w.lower().strip('.,?!…') for w in words[i:i + len(hw)]] == hw:
                for j in range(i, i + len(hw)): flags[j] = True
    CAPS.append(dict(c, t0=a, t1=b, words=list(zip(words, flags))))
for i, c in enumerate(CAPS):                     # hold each caption until the next one (if gap is short)
    if i + 1 < len(CAPS) and CAPS[i + 1]['t0'] - c['t1'] < 0.6: c['t1'] = CAPS[i + 1]['t0']
    else: c['t1'] += 0.25

CAP_Y = E.get('caption_y', 1330); CAP_SIZE = E.get('caption_size', 80)
def layout(words, fnt, maxw):
    lines, cur = [], []; sp = fnt.getlength(' ')
    for w in words:
        test = cur + [w]
        if sum(fnt.getlength(x[0]) for x in test) + sp * (len(test) - 1) > maxw and cur: lines.append(cur); cur = [w]
        else: cur = test
    if cur: lines.append(cur)
    return lines

def caption(layer, c, t):
    lt = t - c['t0']; span = c['t1'] - c['t0']
    fnt = font('title', CAP_SIZE); maxw = 900
    lines = layout(c['words'], fnt, maxw); n0 = len(lines); mw = maxw
    while n0 > 1 and mw > 300 and len(layout(c['words'], fnt, mw - 10)) == n0: mw -= 10   # balance lines
    lines = layout(c['words'], fnt, mw)
    lh = int(CAP_SIZE * 1.18); y0 = CAP_Y - lh * len(lines) / 2; sp = fnt.getlength(' ')
    rin = ease(lt / 0.16); rout = ease((lt - (span - 3 / FPS)) / (3 / FPS))
    for li, line in enumerate(lines):
        lw = sum(fnt.getlength(w) for w, _ in line) + sp * (len(line) - 1)
        x = (W - lw) / 2; CH = int(CAP_SIZE * 1.6)
        lc = Image.new('RGBA', (W, CH), (0, 0, 0, 0)); ld = ImageDraw.Draw(lc)
        r = ease((lt - li * 0.05) / 0.18)
        for w, hl in line:
            ww = fnt.getlength(w)
            br = ease((lt - 0.12) / 0.2) if hl else 0
            if br > 0:
                core = w.rstrip('.,?!…'); bw = fnt.getlength(core); bb = fnt.getbbox(core)
                trail_l = fnt.getlength(w) - bw
                ld.rectangle((x - 10, 8 + bb[1] - 9, x - 10 + (bw + 20) * br, 8 + bb[3] + 9), fill=ORANGE + (255,))
                m = Image.new('L', lc.size, 0); ImageDraw.Draw(m).rectangle((x - 10, 0, x - 10 + (bw + 20) * br, CH), fill=255)
                ld.text((x, 8), w, font=fnt, fill=CREAM + (255,))
                nv = Image.new('RGBA', lc.size, (0, 0, 0, 0)); ImageDraw.Draw(nv).text((x, 8), core, font=fnt, fill=NAVY + (255,))
                lc.paste(nv, (0, 0), Image.composite(nv, Image.new('RGBA', lc.size, (0, 0, 0, 0)), m).getchannel('A'))
            else:
                ld.text((x, 8), w, font=fnt, fill=CREAM + (255,))
            x += ww + sp
        off = (1 - r) * 34
        a = clamp(r) * (1 - rout)
        if a <= 0: continue
        if a < 1: lc.putalpha(lc.getchannel('A').point(lambda v: int(v * a)))
        layer.alpha_composite(lc, (0, int(y0 + li * lh - 8 + off)))

# ---------------------------------------------------------------- name / credential pop-up
FLICK = ['serif', 'sub_light', 'title', 'serif', 'sub']
def name_card(layer, nc, t):
    lt = t - nc['t']; span = nc['dur']
    if lt < 0 or lt > span: return
    out = ease((lt - (span - 0.3)) / 0.3)
    x0, y = nc.get('x', 72), nc.get('y', 1050)
    d = ImageDraw.Draw(layer)
    # orange accent bar grows down
    br = ease(lt / 0.25); bar_h = 150
    d.rectangle((x0, y, x0 + 10, y + bar_h * br), fill=ORANGE + (int(255 * (1 - out)),))
    # name: slams in with the house font flicker, then locks to Oswald bold
    bt = lt - 0.12
    if bt > 0:
        fi = int(bt * FPS); kind = FLICK[(fi // 2) % len(FLICK)] if fi < 8 else 'title_bold'
        sz = int(nc.get('name_size', 84) * (1.0 if kind == 'title_bold' else 0.84))
        f = font(kind, sz); txt = nc['name']
        c = Image.new('RGBA', (int(f.getlength(txt) + 20), int(sz * 1.45)), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((0, 0), txt, font=f, fill=CREAM + (255,))
        sc = 1 + 0.35 * (1 - ease(bt / 0.16))
        if sc > 1.01: c = c.resize((int(c.width * sc), int(c.height * sc)), Image.BICUBIC)
        a = clamp(bt / 0.06) * (1 - out)
        mask_w = int(c.width * (1 - out))
        c = c.crop((0, 0, max(1, mask_w), c.height)) if out > 0 else c
        if a < 1: c.putalpha(c.getchannel('A').point(lambda v: int(v * a)))
        layer.alpha_composite(c, (x0 + 34, int(y - 6 - (c.height - sz * 1.45) / 2)))
    # credential: orange tag wipes in, navy text
    ct = lt - 0.55
    if ct > 0:
        f = font('sub', nc.get('cred_size', 38)); txt = nc['cred']; tw = f.getlength(txt)
        r = ease(ct / 0.3) * (1 - out); bw = (tw + 40) * r
        ty = y + 112
        d.rectangle((x0 + 34, ty, x0 + 34 + bw, ty + 64), fill=ORANGE + (255,))
        tl = Image.new('RGBA', (int(tw + 40), 64), (0, 0, 0, 0))
        ImageDraw.Draw(tl).text((20, 7), txt, font=f, fill=NAVY + (255,))
        tl = tl.crop((0, 0, max(1, int(bw)), 64))
        layer.alpha_composite(tl, (x0 + 34, ty))

def hook_title(layer, words, t):
    span = E['hook']['end']; lt = t
    out = ease((lt - (span - 4 / FPS)) / (4 / FPS))
    for wd in words:
        bt = lt - wd['t']
        if bt < 0: continue
        fi = int(bt * FPS); kind = FLICK[(fi // 2) % len(FLICK)] if fi < 8 else 'title'
        sz = int(wd['size'] * (1.0 if kind == 'title' else 0.82))
        f = font(kind, sz); tw = f.getlength(wd['text'])
        sc = 1 + 0.6 * (1 - ease(bt / 0.16))
        c = Image.new('RGBA', (int(tw + 40), int(sz * 1.5)), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((20, 0), wd['text'], font=f, fill=COL[wd.get('color', 'cream')] + (int(255 * clamp(bt / 0.08) * (1 - out)),))
        if sc > 1.01: c = c.resize((int(c.width * sc), int(c.height * sc)), Image.BICUBIC)
        layer.alpha_composite(c, (int((W - c.width) / 2), int(wd['y'] - c.height / 2)))

# ---------------------------------------------------------------- frame
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 6, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1) for _ in range(6)]

def render(fi):
    t = fi / FPS; k = seg_at(t); s = SEGS[k]; lt = t - s['t0']; fr = lt * FPS
    tin = s.get('tin', 'cut')
    # punch transition into a segment: start zoomed+blurred, settle
    zm, bl = 1.0, 0
    if tin == 'punch' and fr < 6: r = 1 - fr / 6; zm = 1 + 0.18 * r * r; bl = 10 * r
    nxt = SEGS[k + 1] if k + 1 < len(SEGS) else None
    if nxt and nxt.get('tin') == 'punch':
        r = (lt - (s['dur'] - 4 / FPS)) / (4 / FPS)
        if r > 0: zm *= 1 + 0.22 * r * r; bl = max(bl, 10 * r)
    arr, z = footage(t, bl, zm)
    if tin == 'whip' and fr < 7:
        prev, _ = footage(s['t0'] - 1 / FPS)
        r = ease(fr / 7); off = int(-r * W); b = 150 * (1 - r) + 20
        arr = shift(hblur(prev, b), off) + shift(hblur(arr, b * (1 - r)), off + W)

    hitr = max(0, 1 - fr / 6) if tin in ('flash', 'whip', 'punch', 'hit') and 'in' in s else 0
    for p in E.get('punches', []):
        d = (t - p['t']) * FPS
        if 0 <= d < 4: hitr = max(hitr, 0.5 * (1 - d / 4))
    if hitr > 0:
        rr = random.Random(fi); dx = int(rr.uniform(-1, 1) * 18 * hitr); dy = int(rr.uniform(-1, 1) * 18 * hitr)
        arr = np.roll(arr, (dy, dx), axis=(0, 1)); spx = int(12 * hitr)
        if spx: arr = arr.copy(); arr[..., 0] = np.roll(arr[..., 0], spx, 1); arr[..., 2] = np.roll(arr[..., 2], -spx, 1)

    if 'in' in s:
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if t < E['hook']['end']:
            bf = min(1, t / 0.25) * min(1, (E['hook']['end'] - t) / 0.2)
            arr = arr * (1 - band(E['hook'].get('band_y', 960), 520, 0.5) * bf)
            hook_title(layer, E['hook']['words'], t)
        nc = E['name_card']
        if nc['t'] <= t <= nc['t'] + nc['dur']:
            bf = min(1, (t - nc['t']) / 0.25) * min(1, (nc['t'] + nc['dur'] - t) / 0.25)
            arr = arr * (1 - band(nc.get('y', 1050) + 80, 260, 0.35) * bf)
            name_card(layer, nc, t)
        cur = [c for c in CAPS if c['t0'] <= t < c['t1']]
        if cur:
            arr = arr * (1 - band(CAP_Y, 300, 0.45))
            caption(layer, cur[0], t)
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sh.putalpha(layer.getchannel('A').filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, int(v * 1.1))))
        la = np.asarray(Image.alpha_composite(sh, layer), np.float32); al = la[..., 3:4] / 255
        arr = arr * (1 - al) + la[..., :3] * al

    fl = 0
    if tin == 'flash': fl = max(fl, 1 - lt / (6 / FPS))
    if nxt and nxt.get('tin') == 'flash':
        r = (lt - (s['dur'] - 3 / FPS)) / (3 / FPS)
        if r > 0: fl = max(fl, r ** 1.5)
    fl *= s.get('flash_amt', 1.0) if tin == 'flash' else (nxt.get('flash_amt', 1.0) if nxt else 1.0)
    if fl > 0: arr = arr * (1 + 2.2 * fl) + 255 * 0.55 * fl
    arr = arr + GRAIN[fi % 6]
    return np.clip(arr, 0, 255).astype(np.uint8)

if STILLS:
    for ts in STILLS: Image.fromarray(render(int(round(ts * FPS)))).save(f'{OUT}_{ts:05.2f}.png')
    sys.exit()
NF = int(round(TOTAL * FPS)); print(f'timeline {TOTAL:.2f}s, {NF} frames')
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                        '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
for fi in range(NF):
    enc.stdin.write(render(fi).tobytes())
    if fi % 150 == 0: print(f'{fi / FPS:.1f}s', flush=True)
enc.stdin.close(); enc.wait(); print('done', OUT)
