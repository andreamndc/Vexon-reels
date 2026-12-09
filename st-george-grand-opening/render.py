"""St. George Grand Opening promo reel - 9:16, 22.0 s.

Cuts sit on the beat grid of the reference TikTok sound (@cfab.com 7680984290540211489, ~130 BPM,
beat = 0.461 s, first beat 0.325 s; the reference cuts every 2 beats from 2.17 s, bass drop at 9.55 s).
The video is exported WITHOUT the song (copyrighted) - add the sound in-app at 0:00.

Five shots are left as labelled SLOTS (dark slates showing slot number, content type and time range)
for the editor to lay their own footage over, so the cuts stay on the beat.
Text appears only over shots we rendered (never over a slot), so dropped-in footage never hides it.

Usage: python3 render.py <media_dir> <out_prefix> [--stills t1,t2,...]
<media_dir> holds: exterior/window_sign/hallway/exam_room/reception.jpg (St. George shoot),
chamber_providers.jpg, chamber_table.jpg, invite.png, kids_bed.mov, kids_table.mov, chamber_lunch.mov"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, TOTAL = 1080, 1920, 30, 22.0
MEDIA, OUT = sys.argv[1], sys.argv[2]
STILLS = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')] if '--stills' in sys.argv else None
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'grand-opening', 'fonts')
SCRIPT, SERIF = os.path.join(FONTS, 'GreatVibes-Regular.ttf'), os.path.join(FONTS, 'Cinzel-VariableFont.ttf')
NAVY, GOLD, SLATE = (16, 36, 78), (214, 166, 52), (28, 31, 38)

BEAT, PHASE = 0.461, 0.325
def b(k): return round(PHASE + k * BEAT, 3)          # b(4) = 2.169 = first cut of the reference

def P(name, z=(1.0, 1.06), c=(.5, .5), c1=None): return dict(k='p', name=name, z=z, c=c, c1=c1 or c)
def V(name, ss, z=(1.0, 1.05), c=(.5, .5)): return dict(k='v', name=name, ss=ss, z=z, c=c, c1=c)
def SLOT(n, label): return dict(k='slot', n=n, label=label)

SHOTS = [  # (t0, t1, spec)
    (0.0,   b(4),  dict(k='ribbon', p=P('exterior', (1.0, 1.10), (.45, .55)))),  # gold ribbon, snipped on b(3)
    (b(4),  b(6),  P('window_sign', (1.08, 1.0), (.5, .5))),
    (b(6),  b(8),  SLOT(1, 'CLINIC B-ROLL')),
    (b(8),  b(10), SLOT(2, 'CLINIC B-ROLL')),
    (b(10), b(12), SLOT(3, 'DOCTOR + PATIENT')),
    (b(12), b(14), V('kids_bed', 0.2, (1.0, 1.06), (.5, .45))),                 # Dr. Brooks with a young patient
    (b(14), b(16), P('hallway', (1.25, 1.35), (.45, .5))),
    (b(16), b(18), P('exam_room', (1.0, 1.06), (.62, .55), (.64, .55))),
    (b(18), b(20), dict(k='providers')),                                         # headshots slide in on b18 / b19
    (b(20), b(22), V('kids_table', 0.3, (1.12, 1.05), (.55, .5))),             # bass drop: punch out
    (b(22), b(24), P('reception', (1.0, 1.06), (.5, .55))),
    (b(24), b(26), P('chamber_providers', (1.0, 1.05), (.5, .48))),            # providers at the Chamber showcase
    (b(26), b(28), V('chamber_lunch', 2.5, (1.0, 1.04), (.5, .5))),
    (b(28), b(30), P('chamber_table', (1.0, 1.06), (.5, .45))),
    (b(30), b(32), dict(k='grid', ps=[P('exterior', (1.0, 1.04), (.45, .55)), P('reception', (1.0, 1.04)),
                                      P('hallway', (1.0, 1.04)), P('exam_room', (1.0, 1.04), (.62, .55))])),
    (b(32), b(34), SLOT(4, 'DOCTOR + PATIENT')),
    (b(34), b(36), SLOT(5, 'CLINIC B-ROLL')),
    (b(36), b(38), V('kids_bed', 5.5, (1.05, 1.1), (.5, .45))),
    (b(38), b(40), P('exterior', (1.0, 1.10), (.42, .55), (.45, .55))),
    (b(40), b(41), P('window_sign', (1.25, 1.3), (.5, .5))),
    (b(41), b(42), P('chamber_providers', (1.25, 1.3), (.5, .42))),
    (b(42), TOTAL, dict(k='end')),                                                # music resolves ~20.5 s
]
FLASH = [b(4), b(20)]      # white flash after the snip and on the bass drop
PUNCH = {b(12), b(14), b(16), b(22), b(24), b(26), b(28), b(36), b(38), b(40), b(41)}   # small zoom kick on the cut

TEXT = [  # (t0, t1, [(text, font, size, colour)], centre y)
    (0.15, b(6), [("YOU'RE INVITED", SERIF, 50, 'w'), ('Grand Opening', SCRIPT, 200, 'g'), ('ST. GEORGE', SERIF, 58, 'w')], 560),
    (b(12), b(18), [('THURSDAY', SERIF, 64, 'w'), ('JANUARY 7', SERIF, 104, 'w'), ('11 AM – 4 PM', SERIF, 64, 'g')], 1380),
    (b(20), b(24), [('FREE', SERIF, 70, 'w'), ('SKIN CHECKS', SERIF, 96, 'w'), ('book yours today', SCRIPT, 110, 'g')], 1380),
    (b(24), b(30), [('RIBBON CUTTING', SERIF, 84, 'w'), ('AT 12 PM', SERIF, 84, 'w'),
                    ('with the St. George Area', SCRIPT, 84, 'g'), ('Chamber of Commerce', SCRIPT, 84, 'g')], 1420),
    (b(36), b(38), [('PRIZES & RAFFLES', SERIF, 70, 'w'), ('MOCKTAILS & BITES', SERIF, 70, 'w')], 1380),
    (b(38), b(42), [('RSVP BY', SERIF, 58, 'w'), ('MONDAY, JAN. 4', SERIF, 84, 'w'), ('435.680.3376', SERIF, 64, 'g')], 1380),
    (b(42) + 0.1, TOTAL, [('Grand Opening', SCRIPT, 190, 'g'), ('THURSDAY, JANUARY 7', SERIF, 58, 'w'),
                          ('11 AM – 4 PM', SERIF, 58, 'w'), ('Ribbon cutting at 12 PM', SCRIPT, 92, 'g'),
                          ('230 N 1680 E, SUITE N', SERIF, 40, 'w'), ('ST. GEORGE, UTAH', SERIF, 40, 'w'),
                          ('RSVP  435.680.3376', SERIF, 48, 'w')], 1090),
]
NAMES = [('TRENT KENWORTHY', 'FNP-C', b(18), 0.40), ('DR. DAREN BROOKS', 'DERMATOLOGIST', b(19), 0.60)]

# ---------------------------------------------------------------------------------------------
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def eout(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3

_photos, _clips = {}, {}
def photo(name):
    if name not in _photos:
        path = next(os.path.join(MEDIA, f) for f in os.listdir(MEDIA) if os.path.splitext(f)[0] == name)
        im = Image.open(path).convert('RGB'); s = 2400 / max(im.size)
        _photos[name] = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return _photos[name]

def clip(name, ss, n):
    k = (name, ss, n)
    if k not in _clips:
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(ss), '-t', str(n / FPS + 0.3), '-i', os.path.join(MEDIA, name + '.mov'),
               '-vf', f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
        a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.uint8).reshape(-1, H, W, 3)
        if len(a) < n: a = np.concatenate([a, np.repeat(a[-1:], n - len(a), 0)])
        _clips[k] = a[:n]
    return _clips[k]

def crop(img, w, h, z, cx, cy):
    a = w / h
    bw, bh = (img.height * a, img.height) if img.width / img.height > a else (img.width, img.width / a)
    cw, ch = bw / z, bh / z
    x0 = min(max(cx * img.width - cw / 2, 0), img.width - cw); y0 = min(max(cy * img.height - ch / 2, 0), img.height - ch)
    return img.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

def view(spec, t0, t1, t, w=W, h=H, kick=1.0):
    u = ease((t - t0) / (t1 - t0)); z = (spec['z'][0] + (spec['z'][1] - spec['z'][0]) * u) * kick
    cx = spec['c'][0] + (spec['c1'][0] - spec['c'][0]) * u; cy = spec['c'][1] + (spec['c1'][1] - spec['c'][1]) * u
    if spec['k'] == 'v':
        n = int(round((t1 - t0) * FPS)) + 2
        img = Image.fromarray(clip(spec['name'], spec['ss'], n)[min(int((t - t0) * FPS), n - 1)])
    else:
        img = photo(spec['name'])
    return crop(img, w, h, z, cx, cy)

_fonts = {}
def font(path, size):
    if (path, size) not in _fonts:
        f = ImageFont.truetype(path, size)
        if path == SERIF: f.set_variation_by_name('Bold')
        _fonts[path, size] = f
    return _fonts[path, size]

# --- ribbon ------------------------------------------------------------------------------------
RY, RH = 1180, 120
def ribbon_layer():
    """Gold satin ribbon across the frame, with a gentle wave and satin shading, as an RGBA image."""
    y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
    yc = RY + 14 * np.sin(x / W * 2 * math.pi * 1.1 + 0.6)
    v = (y - yc) / (RH / 2)                                         # -1..1 across the ribbon
    inside = np.abs(v) <= 1
    shade = 0.62 + 0.38 * np.cos(v * 1.4) + 0.22 * np.exp(-((v + 0.35) / 0.18) ** 2)   # satin highlight
    shade = shade * (0.93 + 0.07 * np.sin(x / 37.0 + v * 2))
    rgb = np.clip(np.array(GOLD, float)[None, None, :] * shade[..., None], 0, 255)
    edge = np.clip((1 - np.abs(v)) * RH / 3, 0, 1)                 # antialiased edges
    alpha = np.where(inside, edge, 0) * 255
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA')
_ribbon = None
def ribbon(img, t):
    global _ribbon
    if _ribbon is None: _ribbon = ribbon_layer()
    snip = b(3); base = img.convert('RGBA')
    if t < snip:
        return Image.alpha_composite(base, _ribbon).convert('RGB')
    p = (t - snip) / (b(4) - snip); ang = 75 * p ** 1.6
    left, right = _ribbon.copy(), _ribbon.copy()
    ImageDraw.Draw(left).rectangle((W // 2, 0, W, H), fill=(0, 0, 0, 0))
    ImageDraw.Draw(right).rectangle((0, 0, W // 2, H), fill=(0, 0, 0, 0))
    base = Image.alpha_composite(base, left.rotate(-ang, Image.BICUBIC, center=(0, RY)))
    base = Image.alpha_composite(base, right.rotate(ang, Image.BICUBIC, center=(W, RY)))
    g = max(0, 1 - p / 0.5)                                         # glint where it was cut
    if g > 0:
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        r = 40 + 160 * p
        ImageDraw.Draw(glow).ellipse((W / 2 - r, RY - r, W / 2 + r, RY + r), fill=(255, 245, 215, int(230 * g)))
        base = Image.alpha_composite(base, glow.filter(ImageFilter.GaussianBlur(30)))
    return base.convert('RGB')

# --- provider card -------------------------------------------------------------------------------
HEADS = {'trent': (40, 385, 390, 735), 'brooks': (330, 420, 680, 770)}   # boxes on the invite (1080 x 1350)
D = 470
_heads = {}
PY = (560, 1210)                       # disc centres; names sit under each disc
def head(name):
    if name not in _heads:
        sq = photo_raw('invite').crop(HEADS[name]).resize((D, D), Image.LANCZOS)
        m = Image.new('L', (D * 4, D * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, D * 4 - 1, D * 4 - 1), fill=255)
        disc = Image.new('RGBA', (D + 24, D + 24), (0, 0, 0, 0))
        ImageDraw.Draw(disc).ellipse((0, 0, D + 23, D + 23), fill=GOLD + (255,))
        disc.paste(sq, (12, 12), m.resize((D, D), Image.LANCZOS))
        _heads[name] = disc
    return _heads[name]
_raw = {}
def photo_raw(name):
    if name not in _raw: _raw[name] = Image.open(os.path.join(MEDIA, name + '.png')).convert('RGB')
    return _raw[name]

def backdrop():
    """Navy card with thin gold waves, echoing the invite."""
    img = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(img)
    for k, (y0, amp) in enumerate([(190, 40), (1760, 50)]):
        pts = [(x, y0 + amp * math.sin(x / W * 2 * math.pi + k)) for x in range(-10, W + 11, 6)]
        d.line(pts, fill=GOLD, width=5)
    return img
_back = None
def providers(t0, t):
    global _back
    if _back is None: _back = backdrop()
    img = _back.copy()
    for (name, cx, cy, start, side) in [('trent', 0.38, PY[0], b(18), -1), ('brooks', 0.62, PY[1], b(19), 1)]:
        u = eout((t - start) / 0.28)
        if t < start: continue
        disc = head(name); x = int(cx * W - disc.width / 2 + side * (1 - u) * W); y = int(cy - disc.height / 2)
        img.paste(disc, (x, y), disc)
    return img

# --- slots, grid, end card ------------------------------------------------------------------------
def slot(spec, t0, t1):
    img = Image.new('RGB', (W, H), SLATE); d = ImageDraw.Draw(img)
    for x in range(-H, W, 90): d.line((x, H, x + H, 0), fill=(36, 40, 49), width=28)
    d.rectangle((40, 40, W - 41, H - 41), outline=GOLD, width=6)
    d.text((W / 2, 760), f'SLOT {spec["n"]}', font=font(SERIF, 150), anchor='mm', fill=(255, 255, 255))
    d.text((W / 2, 920), spec['label'], font=font(SERIF, 64), anchor='mm', fill=GOLD)
    d.text((W / 2, 1080), f'{t0:.2f} s  -  {t1:.2f} s', font=font(SERIF, 56), anchor='mm', fill=(225, 225, 225))
    d.text((W / 2, 1160), f'{t1 - t0:.2f} s  /  2 beats', font=font(SERIF, 44), anchor='mm', fill=(160, 160, 170))
    return img

def grid(spec, t0, t1, t):
    out = Image.new('RGB', (W, H), NAVY); g = 10; pw, ph = (W - g) // 2, (H - g) // 2
    for j, sub in enumerate(spec['ps']):
        if t - t0 < j * BEAT / 2: continue                      # panels pop in on 8th notes
        out.paste(view(sub, t0, t1, t, pw, ph), ((j % 2) * (pw + g), (j // 2) * (ph + g)))
    return out

_endbg = None
def endcard(t0, t):
    global _endbg
    if _endbg is None:
        bg = crop(photo('exterior'), W, H, 1.05, .45, .55).filter(ImageFilter.GaussianBlur(18))
        _endbg = Image.blend(bg, Image.new('RGB', (W, H), NAVY), 0.82)
        d = ImageDraw.Draw(_endbg)
        pts = [(x, 1760 + 45 * math.sin(x / W * 2 * math.pi + 1)) for x in range(-10, W + 11, 6)]
        d.line(pts, fill=GOLD, width=6)
    a = ease((t - t0) / 0.3)
    return _endbg.copy() if a >= 1 else Image.blend(crop(photo('chamber_providers'), W, H, 1.3, .5, .42), _endbg, a)

def picture(t):
    i = next(j for j, s in enumerate(SHOTS) if s[0] <= t < s[1]) if t < TOTAL else len(SHOTS) - 1
    t0, t1, s = SHOTS[i]
    kick = 1 + 0.05 * math.exp(-(t - t0) / 0.09) if t0 in PUNCH else 1.0
    k = s['k']
    if k == 'ribbon': img = ribbon(view(s['p'], t0, t1, t), t)
    elif k == 'slot': img = slot(s, t0, t1)
    elif k == 'providers': img = providers(t0, t)
    elif k == 'grid': img = grid(s, t0, t1, t)
    elif k == 'end': img = endcard(t0, t)
    else: img = view(s, t0, t1, t, kick=kick)
    for f in FLASH:
        if 0 <= t - f < 0.2 and k != 'slot':
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.8 * (1 - (t - f) / 0.2))
    return img

def text_block(img, lines, cy, a, rise):
    hts = [int(s * (0.95 if f == SCRIPT else 1.3)) for _, f, s, _ in lines]
    y = cy - sum(hts) / 2 + rise
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ds, df = ImageDraw.Draw(sh), ImageDraw.Draw(fg)
    for (txt, f, s, col), hh in zip(lines, hts):
        fnt = font(f, s); c = GOLD if col == 'g' else (255, 255, 255)
        st = 0 if f == SCRIPT else max(2, s // 24)
        ds.text((W / 2 + 3, y + hh / 2 + 5), txt, font=fnt, anchor='mm', fill=(6, 16, 40, int(220 * a)),
                stroke_width=st + 5, stroke_fill=(6, 16, 40, int(220 * a)))
        df.text((W / 2, y + hh / 2), txt, font=fnt, anchor='mm', fill=c + (int(255 * a),),
                stroke_width=st, stroke_fill=(12, 28, 66, int(255 * a)))
        y += hh
    img = Image.alpha_composite(img.convert('RGBA'), sh.filter(ImageFilter.GaussianBlur(10)))
    return Image.alpha_composite(img, fg).convert('RGB')

def overlay(img, t):
    for t0, t1, lines, cy in TEXT:
        if t0 <= t < t1:
            a_in = ease((t - t0) / 0.25); a_out = ease((t1 - t) / 0.2) if t1 < TOTAL else 1
            img = text_block(img, lines, cy, a_in * a_out, (1 - a_in) * 30)
    for name, role, start, y in NAMES:
        if start <= t < b(20):
            a = ease((t - start - 0.12) / 0.25) * ease((b(20) - t) / 0.15)
            cy = PY[0 if name.startswith('TRENT') else 1] + D // 2 + 78
            img = text_block(img, [(name, SERIF, 52, 'w'), (role, SERIF, 38, 'g')], cy, a, 0)
    return img

GRADE = 'eq=contrast=1.05:saturation=1.05,colorbalance=rm=0.015:bm=-0.02,vignette=PI/8'
def encoder(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                             '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                             '-vf', GRADE, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow',
                             '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-t', str(TOTAL),
                             '-movflags', '+faststart', path], stdin=subprocess.PIPE)

if __name__ == '__main__':
    if STILLS:
        for t in STILLS:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-i', '-',
                            '-vf', GRADE, f'{OUT}_{t:05.2f}.png'], input=overlay(picture(t), t).tobytes(), check=True)
        sys.exit()
    clean, text = encoder(f'{OUT}_clean.mp4'), encoder(f'{OUT}_text.mp4')
    for f in range(int(round(TOTAL * FPS))):
        t = f / FPS; img = picture(t)
        clean.stdin.write(img.tobytes()); text.stdin.write(overlay(img, t).tobytes())
        if f % 150 == 0: print(f'{t:.0f}s', flush=True)
    for e in (clean, text): e.stdin.close(); e.wait()
    print('done')
