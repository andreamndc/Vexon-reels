#!/usr/bin/env python3
"""3099 Iowa reel renderer (9:16, 30 fps). Usage:
   render_iowa.py out.mp4                # full render (silent video)
   render_iowa.py prefix --stills 1,5,9  # PNG stills
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
STILLS = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')] if '--stills' in sys.argv else None
W, H, FPS = 1080, 1920, 30
U = '/root/.claude/uploads/fe7b4215-6d2b-5879-934b-7875de13f21b/'
IMG = '/tmp/claude-0/-home-user-Vexon-reels/fe7b4215-6d2b-5879-934b-7875de13f21b/images/'
FD = '/tmp/claude-0/s/608325911664/scratchpad/fonts/'
SRC = {
    'hook': U + '1378a209-IMG_3052.MOV', 'aerial': U + '545f9f3e-3099_iowa_clip.mp4',
    'pool': U + '65e65ed9-IMG_2178.mp4', 'gym': U + 'd3e94753-IMG_3021.MOV', 'lounge': U + 'a29ceb19-IMG_3003.mp4',
    'dog': U + 'ad11facc-IMG_2203.mp4', 'cta': U + 'cb869074-IMG_3043.mp4', 'apt': U + 'bf9d70c4-IMG_3040.mp4',
}
OLIVE, SLATE, WHITE, BLACK = (0x47, 0x55, 0x37), (0x5c, 0x78, 0x8a), (255, 255, 255), (0, 0, 0)
SHADOW = (16, 24, 30)

def F(name, size): return ImageFont.truetype(FD + name, size)
SANS_B, SANS_M, SERIF = 'jost-700.ttf', 'jost-500.ttf', 'young-serif-400.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
if not os.path.exists(EMOJI):
    EMOJI = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Color Emoji'], capture_output=True, text=True).stdout

# ------------------------------------------------------------------ timeline (seconds, synced to trimmed VO)
SHOTS = [
    dict(name='hook',   src='hook',   ss=0.0, t0=0.00,  t1=3.40,  z=(1.00, 1.07)),
    dict(name='problem',src='aerial', ss=0.0, t0=3.40,  t1=7.65,  z=(1.00, 1.08), tin='whip'),
    dict(name='meet',   src='pool',   ss=0.0, t0=7.65,  t1=11.80, z=(1.00, 1.10), tin='zoom'),
    dict(name='apts',   src='apt',    ss=0.3, t0=11.80, t1=15.25, z=(1.00, 1.06), tin='whip'),
    dict(name='pool',   src='pool',   ss=4.6, t0=15.25, t1=16.25, z=(1.28, 1.36), cx=0.78, tin='pop'),
    dict(name='gym',    src='gym',    ss=0.2, t0=16.25, t1=17.45, z=(1.05, 1.12), tin='pop'),
    dict(name='cowork', src='lounge', ss=0.6, t0=17.45, t1=18.65, z=(1.05, 1.12), tin='pop'),
    dict(name='dog',    src='dog',    ss=0.4, t0=18.65, t1=21.35, z=(1.02, 1.12), tin='pop'),
    dict(name='shop',   src='aerial', ss=5.0, t0=21.35, t1=23.80, z=(1.06, 1.14), tin='whip'),
    dict(name='cta',    src='cta',    ss=0.0, t0=23.80, t1=30.85, z=(1.00, 1.10), tin='zoom'),
    dict(name='end',    src=None,     t0=30.85, t1=33.00, tin='fade'),
]
TOTAL = SHOTS[-1]['t1']
SFX = []  # (time, kind) for the audio mix

# ------------------------------------------------------------------ helpers
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, c=1.9): x = clamp(x); return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

GRADE = "eq=contrast=1.05:brightness=0.01:saturation=1.06,colorbalance=rh=0.03:bh=-0.03:rs=-0.01:bs=0.02"

class Reader:
    def __init__(self, s): self.s = s; self.p = None; self.n = 0; self.last = None
    def start(self, at):
        s = self.s; nfr = int(round((s['t1'] - s['t0']) * FPS)) + 4; cx = s.get('cx', 0.5)
        vf = (f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*0.5,{GRADE}")
        self.p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-ss', f"{s['ss'] + at / FPS:.3f}", '-i', SRC[s['src']], '-an',
                                   '-vf', vf, '-frames:v', str(nfr), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE)
        self.n = at; self.base = at
    def frame(self, i):
        if self.p is None or i < self.base: self.start(i if STILLS else 0)
        while self.n <= i:
            b = self.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3); self.n += 1
        if self.last is None: self.last = np.zeros((H, W, 3), np.uint8)
        return self.last

READERS = [Reader(s) if s.get('src') else None for s in SHOTS]

def zoomed(img, z, cxy=(0.5, 0.5)):
    if abs(z - 1) < 1e-3: return img
    cw, ch = W / z, H / z; x0 = (W - cw) * cxy[0]; y0 = (H - ch) * cxy[1]
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

# ------------------------------------------------------------------ photos
LIVING = Image.open(IMG + '1.png').convert('RGB')
FOOS = Image.open(IMG + '2.png').convert('RGB')

def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    r = img.resize((int(img.width * s + 1), int(img.height * s + 1)), Image.LANCZOS)
    x, y = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((x, y, x + w, y + h))

APT_BG = cover(LIVING, W, H).filter(ImageFilter.GaussianBlur(28))
APT_BG = Image.blend(APT_BG, Image.new('RGB', (W, H), OLIVE), 0.35)

def rounded(img, r):
    m = Image.new('L', (img.width * 2, img.height * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), r * 2, fill=255)
    out = img.convert('RGBA'); out.putalpha(m.resize(img.size, Image.LANCZOS)); return out

APT_CARD = rounded(cover(LIVING, 860, 1040).filter(ImageFilter.UnsharpMask(2, 60, 2)), 34)

def polaroid(photo, caption, pw=470):
    ph = int(pw * 1.08); pad = 26; bottom = 120
    card = Image.new('RGBA', (pw + 2 * pad, ph + pad + bottom), (250, 249, 245, 255))
    card.paste(cover(photo, pw, ph).filter(ImageFilter.UnsharpMask(2, 50, 2)), (pad, pad))
    d = ImageDraw.Draw(card); f = F(SERIF, 52)
    tw = f.getlength(caption)
    d.text(((card.width - tw) / 2, pad + ph + 26), caption, font=f, fill=SLATE)
    return card

POL1 = polaroid(FOOS, 'lifestyle')
POL2 = polaroid(LIVING, 'a space you love')

# ------------------------------------------------------------------ text / graphic elements
_cache = {}
def text_img(txt, font, size, fill=WHITE, shadow=True, track=0):
    key = (txt, font, size, fill, shadow, track)
    if key in _cache: return _cache[key]
    f = F(font, size)
    if track:
        widths = [f.getlength(c) + track for c in txt]; tw = sum(widths) - track
    else: tw = f.getlength(txt)
    asc, desc = f.getmetrics(); pad = 40
    im = Image.new('RGBA', (int(tw + 2 * pad), asc + desc + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if track:
        x = pad
        for c, w in zip(txt, widths): d.text((x, pad), c, font=f, fill=fill); x += w
    else: d.text((pad, pad), txt, font=f, fill=fill)
    if shadow:
        a = im.getchannel('A')
        glow = Image.new('RGBA', im.size, SHADOW + (0,)); glow.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.75)))
        glow2 = Image.new('RGBA', im.size, SHADOW + (0,)); glow2.putalpha(a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.35)))
        im = Image.alpha_composite(Image.alpha_composite(glow, glow2), im)
    _cache[key] = im; return im

def emoji_img(ch, size):
    key = ('emoji', ch, size)
    if key in _cache: return _cache[key]
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    bb = im.getbbox(); im = im.crop(bb) if bb else im
    s = size / max(im.size); im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    _cache[key] = im; return im

def pill(label, emoji=None, size=50, bg=OLIVE, fg=WHITE, padx=40, pady=22):
    key = ('pill', label, emoji, size, bg, fg)
    if key in _cache: return _cache[key]
    f = F(SANS_B, size); tw = f.getlength(label); asc, desc = f.getmetrics()
    ew = int(size * 1.15) if emoji else 0; gap = 18 if emoji else 0
    w = int(padx * 2 + ew + gap + tw); h = int(size * 1.0 + pady * 2)
    sh = 30
    im = Image.new('RGBA', (w + 2 * sh, h + 2 * sh), (0, 0, 0, 0))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((sh, sh + 8, sh + w, sh + h + 8), h // 2, fill=110)
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0)); shadow.putalpha(m.filter(ImageFilter.GaussianBlur(12)))
    im = Image.alpha_composite(im, shadow)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((sh, sh, sh + w, sh + h), h // 2, fill=bg + (255,))
    x = sh + padx
    if emoji:
        e = emoji_img(emoji, ew); im.alpha_composite(e, (int(x), int(sh + (h - e.height) / 2))); x += ew + gap
    bb = f.getbbox(label)
    d.text((x, sh + (h - (bb[3] + bb[1])) / 2), label, font=f, fill=fg)
    _cache[key] = im; return im

def place(layer, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    layer.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def pop_in(t, t_in, t_out=None, dur=0.38):
    """(scale, alpha) for a springy entrance and a quick exit."""
    if t < t_in: return 0, 0
    s = back((t - t_in) / dur); a = clamp((t - t_in) / 0.12)
    if t_out is not None and t > t_out - 0.18:
        r = ease((t - (t_out - 0.18)) / 0.18); s *= 1 - 0.25 * r; a *= 1 - r
    return 0.4 + 0.6 * s, a

def rise_in(layer, im, cx, cy, t, t_in, t_out, dist=50, dur=0.45):
    if t < t_in: return
    r = ease((t - t_in) / dur); a = clamp((t - t_in) / 0.25)
    if t_out is not None and t > t_out - 0.2: a *= 1 - ease((t - (t_out - 0.2)) / 0.2)
    place(layer, im, cx, cy + (1 - r) * dist, 1.0, a)

def words_in(layer, words, font, size, cx, cy, t, t_in, step, t_out, fill=WHITE):
    """Serif line revealed word by word (each word rises + fades)."""
    f = F(font, size); sp = f.getlength(' ')
    ims = [text_img(w, font, size, fill) for w in words]
    widths = [f.getlength(w) for w in words]; total = sum(widths) + sp * (len(words) - 1)
    x = cx - total / 2
    for i, (im, w) in enumerate(zip(ims, widths)):
        rise_in(layer, im, x + w / 2, cy, t, t_in + i * step, t_out, dist=26, dur=0.35)
        x += w + sp

def lines_in(layer, lines, font, size, cx, cy, t, t_in, step, t_out, lh=1.15, fill=WHITE):
    for li, ln in enumerate(lines):
        words_in(layer, ln.split(), font, size, cx, cy + li * size * lh, t, t_in + li * len(ln.split()) * step, step, t_out, fill)

# ------------------------------------------------------------------ per-shot graphics (all inside IG safe zone: x 70-950, y 260-1300)
def g_hook(L, t, s):
    sc, a = pop_in(t, 0.15, s['t1'] + 0.05)
    place(L, text_img('POV:', SANS_B, 118), 540, 430, sc, a)
    lines_in(L, ['you can finally stop', 'apartment hunting'], SERIF, 74, 540, 560, t, 0.45, 0.11, s['t1'] + 0.05)

def g_problem(L, t, s):
    # location pin drops on the aerial, then two Polaroids pop up (synced to "lifestyle" / "a space you love")
    tp = 4.55
    if t >= tp:
        drop = ease((t - tp) / 0.35); a = clamp((t - tp) / 0.15)
        bounce = math.sin(clamp((t - tp - 0.35) / 0.3) * math.pi) * 14
        place(L, emoji_img('📍', 120), 540, 545 - (1 - drop) * 160 - bounce, 1, a)
        if t > tp + 0.25:
            sc, aa = pop_in(t, tp + 0.25)
            place(L, pill('LOCATION', None, 44, WHITE, OLIVE, 36, 18), 540, 410, sc, aa)
        # ripple
        rr = (t - tp - 0.3) % 1.2
        if t > tp + 0.3:
            d = ImageDraw.Draw(L); rad = 20 + 110 * ease(rr / 1.2); al = int(200 * (1 - rr / 1.2))
            d.ellipse((540 - rad, 610 - rad * 0.4, 540 + rad, 610 + rad * 0.4), outline=WHITE + (al,), width=5)
    for pol, t_in, cx, cy, rot0, rot1 in ((POL1, 5.40, 335, 1030, -22, -7), (POL2, 6.25, 745, 965, 20, 6)):
        if t < t_in: continue
        r = (t - t_in) / 0.5
        sc = 0.80 * (0.3 + 0.7 * back(r, 2.2)); a = clamp((t - t_in) / 0.1)
        rot = rot0 + (rot1 - rot0) * ease(r)
        # soft drop shadow
        sh = Image.new('RGBA', pol.size, (0, 0, 0, 0)); sh.putalpha(Image.new('L', pol.size, 120))
        place(L, sh.filter(ImageFilter.GaussianBlur(1)), cx + 14, cy + 22, sc, a * 0.45, rot)
        place(L, pol, cx, cy - (1 - ease(r)) * 120, sc, a, rot)

POL_SHADOW = {}
def g_meet(L, t, s):
    rise_in(L, text_img('Meet', SERIF, 84), 540, 380, t, 7.78, s['t1'])
    # 3099 IOWA: letters spring up one by one
    txt = '3099 IOWA'; f = F(SANS_B, 140); x = 540 - (f.getlength(txt) + 6 * (len(txt) - 1)) / 2
    for i, c in enumerate(txt):
        w = f.getlength(c)
        if c != ' ':
            ti = 8.05 + i * 0.06
            if t >= ti:
                sc, a = pop_in(t, ti, s['t1'], 0.32)
                place(L, text_img(c, SANS_B, 140), x + w / 2, 515 - (1 - ease((t - ti) / 0.3)) * 40, sc, a)
        x += w + 6
    if t >= 10.1:
        sc, a = pop_in(t, 10.1, s['t1'])
        place(L, pill('RIVERSIDE, CA', '📍', 44, SLATE), 540, 680, sc, a)
        SFX.append((10.1, 'pop'))

def g_apts(L, t, s):
    lt = t - s['t0']
    rise_in(L, text_img('Modern apartments', SERIF, 78), 540, 330, t, 11.95, s['t1'])
    # chips: STUDIO  ->  3 BEDROOM
    sc, a = pop_in(t, 12.75, s['t1'])
    place(L, pill('STUDIO', None, 46, WHITE, OLIVE, 36, 18), 300, 455, sc, a)
    if t > 13.3:
        r = ease((t - 13.3) / 0.45); d = ImageDraw.Draw(L); al = int(255 * clamp((s['t1'] - t) / 0.18))
        x0, x1 = 420, 420 + 150 * r
        for xx in range(int(x0), int(x1), 22): d.ellipse((xx - 5, 450, xx + 5, 460), fill=WHITE + (al,))
        if r > 0.95: d.polygon([(x1 + 4, 455), (x1 - 14, 443), (x1 - 14, 467)], fill=WHITE + (al,))
    sc, a = pop_in(t, 13.85, s['t1'])
    place(L, pill('3 BEDROOM', None, 46, OLIVE, WHITE, 36, 18), 745, 455, sc, a)

FEATURES = {'pool': ('POOL', '🏊', 15.33), 'gym': ('FITNESS CENTER', '🏋️', 16.3), 'cowork': ('CO-WORKING SPACES', '💻', 17.5),
            'dog': ('DOG PARK & DOG WASH', '🐾', 18.75)}
def g_feature(L, t, s):
    label, em, ti = FEATURES[s['name']]
    sc, a = pop_in(t, ti, s['t1'] + 0.02, 0.32)
    place(L, pill(label, em, 56, OLIVE), 540, 420, sc, a)
    # progress dots: which amenity we're on
    keys = list(FEATURES); k = keys.index(s['name'])
    d = ImageDraw.Draw(L)
    for i in range(len(keys)):
        x = 540 + (i - 1.5) * 34; on = i <= k
        d.ellipse((x - 8, 520 - 8, x + 8, 520 + 8), fill=(WHITE if on else (255, 255, 255)) + ((240 if on else 90),))

def g_shop(L, t, s):
    sc, a = pop_in(t, 21.5, s['t1'])
    place(L, pill('SHOPPING NEARBY', '🛍️', 52, OLIVE), 540, 420, sc, a)
    words_in(L, 'just a short walk away'.split(), SERIF, 66, 540, 540, t, 22.65, 0.09, s['t1'])
    # dotted walking route from the bottom-left to the plaza with a walker
    if t > 21.75:
        r = ease((t - 21.75) / 1.3); al = clamp((s['t1'] - t) / 0.2)
        P0, P1, P2 = np.array([180, 1240]), np.array([300, 820]), np.array([640, 900])
        def bz(u): return (1 - u) ** 2 * P0 + 2 * u * (1 - u) * P1 + u * u * P2
        d = ImageDraw.Draw(L); n = 26
        for i in range(int(n * r) + 1):
            p = bz(i / n); d.ellipse((p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7), fill=WHITE + (int(235 * al),))
        p = bz(r); place(L, emoji_img('🚶', 110), p[0], p[1] - 66, 1, al)
        if r > 0.98: place(L, emoji_img('📍', 110), P2[0], P2[1] - 60, 1, al)

def g_cta(L, t, s):
    t_mid = 25.65
    rise_in(L, text_img('Your next chapter', SERIF, 84), 540, 400, t, 23.9, t_mid + 0.1)
    if t < t_mid + 0.1:
        txt = 'STARTS HERE'
        sc, a = pop_in(t, 24.55, t_mid + 0.1)
        place(L, text_img(txt, SANS_B, 132, track=6), 540, 530, sc, a)
    # part 2
    words_in(L, 'Explore available apartments'.split(), SERIF, 60, 540, 390, t, 25.82, 0.1, s['t1'] + 0.2)
    if t >= 26.9:
        sc, a = pop_in(t, 26.9, s['t1'] + 0.2)
        pulse = 1 + 0.03 * math.sin(max(0, t - 27.4) * 2 * math.pi / 1.0) * (t > 27.4)
        place(L, pill('SCHEDULE YOUR TOUR', '📅', 54, OLIVE, WHITE, 48, 28), 540, 530, sc * pulse, a)
    if t >= 28.7:
        words_in(L, 'today at 3099 Iowa'.split(), SERIF, 66, 540, 665, t, 28.7, 0.12, s['t1'] + 0.2)

GFX = {'hook': g_hook, 'problem': g_problem, 'meet': g_meet, 'apts': g_apts, 'pool': g_feature, 'gym': g_feature,
       'cowork': g_feature, 'dog': g_feature, 'shop': g_shop, 'cta': g_cta}

# ------------------------------------------------------------------ frame assembly
def base_image(k, t):
    s = SHOTS[k]; lt = t - s['t0']; dur = s['t1'] - s['t0']
    if s['name'] == 'end':
        return Image.new('RGB', (W, H), OLIVE)
    if s['name'] == 'apts' and not s.get('src'):
        z = 1.0 + 0.06 * easeio(lt / dur)
        img = zoomed(APT_BG, 1.08 + 0.04 * lt / dur).copy()
        cz = 0.93 + 0.07 * easeio(lt / dur)
        r = ease(lt / 0.45)
        place_card = APT_CARD.resize((int(APT_CARD.width * cz), int(APT_CARD.height * cz)), Image.BICUBIC)
        shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sm = Image.new('L', (W, H), 0)
        cx, cy = W // 2, 1020 + int((1 - r) * 80)
        ImageDraw.Draw(sm).rounded_rectangle((cx - place_card.width // 2 + 10, cy - place_card.height // 2 + 30,
                                               cx + place_card.width // 2 - 10, cy + place_card.height // 2 + 30), 40, fill=140)
        shadow.putalpha(sm.filter(ImageFilter.GaussianBlur(30)))
        img = img.convert('RGBA'); img.alpha_composite(shadow)
        img.alpha_composite(place_card, (cx - place_card.width // 2, cy - place_card.height // 2))
        return img.convert('RGB')
    fr = int(round(lt * FPS))
    img = Image.fromarray(READERS[k].frame(fr))
    z0, z1 = s.get('z', (1, 1)); z = z0 + (z1 - z0) * easeio(lt / dur)
    return zoomed(img, z, (s.get('cx', 0.5) if z0 > 1.2 else 0.5, 0.5))

def hblur(a, amt):
    if amt < 2: return a
    out = np.zeros_like(a)
    for j in range(7): out += np.roll(a, int((j - 3) * amt / 7), axis=1)
    return out / 7

def shot_at(t):
    for k, s in enumerate(SHOTS):
        if s['t0'] <= t < s['t1']: return k
    return len(SHOTS) - 1

def graphics(k, t):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s = SHOTS[k]
    if s['name'] in GFX: GFX[s['name']](L, t, s)
    return L

def composite(k, t):
    img = base_image(k, t).convert('RGBA')
    s = SHOTS[k]
    if s['name'] != 'end' and not (s['name'] == 'apts' and not s.get('src')):
        # soft top gradient for text legibility
        img.alpha_composite(TOPGRAD)
    img.alpha_composite(graphics(k, t))
    return np.asarray(img.convert('RGB'), np.float32)

g = np.clip(1 - np.arange(H) / 900, 0, 1) ** 1.6 * 0.38
TOPGRAD = Image.fromarray(np.dstack([np.full((H, W), SHADOW[i], np.uint8) for i in range(3)] + [np.repeat((g * 255).astype(np.uint8)[:, None], W, 1)]), 'RGBA')

def render_frame(fi):
    t = fi / FPS; k = shot_at(t); s = SHOTS[k]; lt = t - s['t0']
    arr = composite(k, t)
    tin = s.get('tin')
    if tin and k > 0:
        def prev(): return composite(k - 1, s['t0'] - 1 / FPS)
        if tin == 'whip' and lt < 0.24:
            r = ease(lt / 0.24); off = int(-r * W); blur = 140 * (1 - r) + 10
            A = hblur(prev(), blur); B = hblur(arr, blur * (1 - r))
            out = np.zeros_like(arr); o = -off  # 0..W
            if o < W: out[:, :W - o] = A[:, o:]
            if o > 0: out[:, W - o:] = B[:, :o]
            arr = out
        elif tin == 'zoom' and lt < 0.3:
            r = ease(lt / 0.3)
            P = Image.fromarray(prev().astype(np.uint8)); P = zoomed(P, 1 + 0.5 * r).filter(ImageFilter.GaussianBlur(12 * r))
            N = Image.fromarray(arr.astype(np.uint8)); N = zoomed(N, 1.3 - 0.3 * r).filter(ImageFilter.GaussianBlur(12 * (1 - r)))
            arr = np.asarray(P, np.float32) * (1 - r) + np.asarray(N, np.float32) * r
        elif tin == 'pop' and lt < 0.2:
            r = ease(lt / 0.2)
            N = zoomed(Image.fromarray(arr.astype(np.uint8)), 1.12 - 0.12 * r)
            arr = np.asarray(N, np.float32) + 70 * (1 - r)
        elif tin == 'fade' and lt < 0.7:
            r = easeio(lt / 0.7); arr = prev() * (1 - r) + arr * r
    return np.clip(arr, 0, 255).astype(np.uint8)

# sound-effect cue list (deterministic; the graphics above also append, but we keep a clean list here)
CUES = [(0.15, 'pop'), (3.40, 'whoosh'), (4.55, 'pop'), (5.40, 'shutter'), (6.25, 'shutter'), (7.65, 'whoosh'), (8.05, 'pop'), (10.1, 'pop'),
        (11.80, 'whoosh'), (12.75, 'pop'), (13.85, 'pop'), (15.33, 'pop'), (16.3, 'pop'), (17.5, 'pop'), (18.75, 'pop'),
        (21.35, 'whoosh'), (21.5, 'pop'), (23.80, 'whoosh'), (24.55, 'pop'), (26.9, 'pop'), (30.95, 'chime')]

if __name__ == '__main__':
    if STILLS:
        for ts in STILLS:
            Image.fromarray(render_frame(int(round(ts * FPS)))).save(f'{OUT}_{ts:05.2f}.png')
            for r in READERS:
                if r: r.p = None
        sys.exit()
    json.dump(CUES, open(os.path.splitext(OUT)[0] + '_cues.json', 'w'))
    NF = int(round(TOTAL * FPS))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    for fi in range(NF):
        enc.stdin.write(render_frame(fi).tobytes())
        if fi % 60 == 0: print(f'{fi / FPS:.1f}s', flush=True)
    enc.stdin.close(); enc.wait(); print('done', OUT)
