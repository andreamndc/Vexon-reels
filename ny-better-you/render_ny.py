#!/usr/bin/env python3
"""Comprehensive Psychiatric Services - "New Year, Better You" (16:9, 1920x1080, 30 fps, exactly 8.000 s).

0.0-2.0  Silhouette at the window, city at dusk, real fireworks keyed into the sky.
         Outlined gold "2026" floats over the scene; the 6 flips to a 7 with a sparkle burst.   NEW YEAR, BETTER YOU
2.0-5.0  Close-up: she turns to camera and smiles. "2027" drifts back behind the text; headline builds
         line by line, "you." lands last in gold with a sparkle.   Start the new year / with care centered / around you.
5.0-6.0  Journal detail. CPS logo on its white circle slides in beside the text.
         California's Top Psychiatric Practice / Personalized psychiatric care across California.
6.0-8.0  Navy end card: softly blurred framed shot of her, sparkles twinkle, gold pill pops and holds.
         Book your appointment / psych-doctor.com

Usage:
  python3 render_ny.py out_prefix [--music cue.wav]      -> out_prefix_16x9_8s_Sound.mp4 / _Silent.mp4
  python3 render_ny.py build/s --stills 1.0,1.3,3.6,5.6,7.5
"""
import argparse, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 1920, 1080, 30, 8.0
N = int(round(DUR * FPS))

NAVY_TOP, NAVY_BOT = (11, 30, 64), (20, 46, 92)     # sampled from the static ad
GOLD = (242, 193, 78)                                # #F2C14E
WHITE = (255, 255, 255)
SOFT = (222, 228, 242)
PINK = (244, 168, 196)
TEAL = (120, 214, 206)

# Paced by copy: hook 1.5 s (4 words + flip) | headline 2.6 s (9 words, built) | brand 1.9 s (9 words) | end card 2.0 s
T1, T2, T3, T4 = 0.0, 1.5, 4.1, 6.0
XF = 0.30
FLIP = 0.80            # the 6 -> 7 flip

FOOT = os.path.join(HERE, 'footage')
SRC = dict(win='window_silhouette_1098930225.mov', close='closeup_smile_1022364673.mov',
           journal='journal_1099749393.mov', fw='fireworks_4234618945.mov')

SHOW_LOGO = False      # client adds the logo in post
TEXT_X = 1080          # left edge of the right-hand text column (shots 2-4)


def font(w, s):
    return ImageFont.truetype(os.path.join(HERE, 'fonts', f'Poppins-{w}.ttf'), s)


def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def back(x, s=1.7):
    x = min(1.0, max(0.0, x)); x -= 1; return x * x * ((s + 1) * x + s) + 1


def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return a + (b - a) * k


# ---- footage ------------------------------------------------------------------------------------
class Clip:
    def __init__(self, name):
        self.path = os.path.join(FOOT, SRC[name])
        o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                            '-of', 'csv=p=0', self.path], capture_output=True, text=True).stdout
        self.w, self.h = map(int, o.strip().split(',')[:2]); self.cache = {}

    def frame(self, ss, dur, k):
        key = (ss, dur)
        if key not in self.cache:
            raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{ss:.3f}', '-i', self.path, '-t', f'{dur + 0.3:.3f}',
                                  '-vf', f'fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            sz = self.w * self.h * 3
            self.cache[key] = [Image.frombuffer('RGB', (self.w, self.h), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        fr = self.cache[key]
        return fr[min(len(fr) - 1, max(0, int(round(k * FPS))))]


def framed(img, cx, cy, fx, fy, z, ow=W, oh=H):
    sw, sh = img.size
    ch = min(sh, sw * oh / ow) / max(z, 1.0); cw = ch * ow / oh
    x0 = min(max(cx - fx * cw, 0), sw - cw); y0 = min(max(cy - fy * ch, 0), sh - ch)
    return img.resize((ow, oh), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def arr(img):
    return np.asarray(img, dtype=np.float32) / 255.0


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.30 * np.clip(np.sqrt(((XX - W / 2) / (W * 0.62)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2) - 0.4, 0, 1) ** 1.4)[..., None]


def grade(a, warm=1.0, expo=1.0, sat=1.0, contrast=1.06):
    a = a * expo
    a = a * np.array([1 + 0.04 * warm, 1.0, 1 - 0.05 * warm], np.float32)
    g = a.mean(2, keepdims=True); a = g + (a - g) * sat
    a = 0.5 + (a - 0.5) * contrast
    return np.clip(a * VIG, 0, 1)


def unsharp(img, r=2, amt=0.6):
    b = img.filter(ImageFilter.GaussianBlur(r))
    a, bb = arr(img), arr(b)
    return Image.fromarray((np.clip(a + (a - bb) * amt, 0, 1) * 255).astype(np.uint8))


# ---- graphics -----------------------------------------------------------------------------------
def outline_text(text, size, stroke=4, color=GOLD, weight='Medium', tracking=0):
    f = font(weight, size)
    wdt = int(sum(f.getlength(c) for c in text) + tracking * (len(text) - 1)) + 40
    hh = int(size * 1.25) + 40
    A = Image.new('L', (wdt, hh), 0); B = Image.new('L', (wdt, hh), 0)
    da, db = ImageDraw.Draw(A), ImageDraw.Draw(B)
    x = 20
    for c in text:
        da.text((x, 20), c, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
        db.text((x, 20), c, font=f, fill=255)
        x += f.getlength(c) + tracking
    m = np.clip(np.asarray(A, np.int16) - np.asarray(B, np.int16), 0, 255).astype(np.uint8)
    lay = Image.new('RGBA', (wdt, hh), color + (0,)); lay.putalpha(Image.fromarray(m))
    return lay


def digit_outline(ch, size, stroke=4):
    return outline_text(ch, size, stroke)


def star4(r, color, glow=True):
    """Four-point sparkle like the static ad."""
    s = int(r * 2 + 40); im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); c = s / 2
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
    d = ImageDraw.Draw(im); d.polygon(pts, fill=color + (255,))
    if glow:
        g = Image.new('RGBA', im.size, color + (0,))
        g.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(r * 0.35)).point(lambda v: int(v * 0.8)))
        im = Image.alpha_composite(g, im)
    return im


def paste(base, lay, x, y, a=1.0, sc=1.0, rot=0.0, sx=1.0):
    if a <= 0.003 or sc <= 0.01:
        return
    if sc != 1.0 or sx != 1.0:
        w, h = lay.size; nw, nh = max(1, int(w * sc * sx)), max(1, int(h * sc))
        lay = lay.resize((nw, nh), Image.LANCZOS); x += (w - nw) / 2; y += (h - nh) / 2
    if rot:
        w, h = lay.size; lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
        x -= (lay.size[0] - w) / 2; y -= (lay.size[1] - h) / 2
    if a < 1:
        lay = lay.copy(); lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
    base.alpha_composite(lay, (int(round(x)), int(round(y))))


def shadowed(lay, r=12, op=0.55, dy=4):
    sh = Image.new('RGBA', lay.size, (4, 10, 30, 0))
    sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * op)))
    out = Image.new('RGBA', lay.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, dy)); out.alpha_composite(lay)
    return out


def text_lay(runs, size, pad=30):
    """runs: [(text, weight, color)] on one line."""
    fs = [font(w, size) for _, w, _ in runs]
    wdt = int(sum(f.getlength(t) for f, (t, _, _) in zip(fs, runs))) + pad * 2 + 10
    lay = Image.new('RGBA', (wdt, int(size * 1.45) + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x = pad
    for f, (t, _, c) in zip(fs, runs):
        d.text((x, pad), t, font=f, fill=c + (255,)); x += f.getlength(t)
    return shadowed(lay)


def build():
    G = {}
    # 2026 / 2027 outlined numerals
    G['num_size'] = 330
    G['digits'] = {c: digit_outline(c, G['num_size'], 6) for c in '0267'}
    f = font('Medium', G['num_size'])
    G['adv'] = {c: f.getlength(c) for c in '0267'}
    G['label'] = text_lay([('NEW YEAR, BETTER YOU', 'Bold', GOLD)], 70)
    G['label_track'] = None
    # headline lines
    hs = 76
    G['h1'] = text_lay([('Start the new year', 'Bold', WHITE)], hs)
    G['h2'] = text_lay([('with care centered', 'Bold', WHITE)], hs)
    G['h3a'] = text_lay([('around ', 'Bold', WHITE)], hs)
    G['h3b'] = text_lay([('you.', 'BoldItalic', GOLD)], hs)
    G['h3a_w'] = font('Bold', hs).getlength('around ')
    G['hs'] = hs
    # logo row
    logo = Image.open(os.path.join(HERE, 'assets', 'cps_logo_from_ad.png')).convert('RGB')
    D = 128
    circ = Image.new('RGBA', (D + 40, D + 40), (0, 0, 0, 0))
    sh = Image.new('L', circ.size, 0); ImageDraw.Draw(sh).ellipse((20, 24, 20 + D, 24 + D), fill=150)
    circ.putalpha(sh.filter(ImageFilter.GaussianBlur(9)))
    circ = Image.merge('RGBA', (*Image.new('RGB', circ.size, (3, 8, 25)).split(), circ.split()[3]))
    disc = Image.new('RGBA', (D, D), (0, 0, 0, 0)); ImageDraw.Draw(disc).ellipse((0, 0, D - 1, D - 1), fill=WHITE + (255,))
    circ.alpha_composite(disc, (20, 20))
    li = logo.resize((int(D * 0.80), int(D * 0.80)), Image.LANCZOS)
    m = Image.new('L', li.size, 0); ImageDraw.Draw(m).ellipse((0, 0, li.size[0] - 1, li.size[1] - 1), fill=255)
    li = li.convert('RGBA'); li.putalpha(m)
    circ.alpha_composite(li, (20 + (D - li.size[0]) // 2, 20 + (D - li.size[1]) // 2))
    G['logo'] = circ; G['logo_D'] = D
    G['tag'] = text_lay([('California’s Top', 'SemiBold', WHITE)], 44)
    G['tag2'] = text_lay([('Psychiatric Practice', 'SemiBold', WHITE)], 44)
    G['sub1'] = text_lay([('Personalized psychiatric care', 'Regular', SOFT)], 46)
    G['sub2'] = text_lay([('across California.', 'Regular', SOFT)], 46)
    # gold pill
    bw, bh = 640, 116
    pill = Image.new('RGBA', (bw + 60, bh + 60), (0, 0, 0, 0))
    s2 = Image.new('L', pill.size, 0); ImageDraw.Draw(s2).rounded_rectangle((30, 38, 30 + bw, 38 + bh), radius=bh // 2, fill=140)
    pill = Image.merge('RGBA', (*Image.new('RGB', pill.size, (2, 8, 24)).split(), s2.filter(ImageFilter.GaussianBlur(14))))
    d = ImageDraw.Draw(pill); d.rounded_rectangle((30, 30, 30 + bw, 30 + bh), radius=bh // 2, fill=GOLD + (255,))
    d.text((30 + bw / 2, 30 + bh / 2 + 2), 'Book your appointment', font=font('SemiBold', 46), fill=(14, 28, 58, 255), anchor='mm')
    G['pill'] = pill
    G['url'] = text_lay([('psych-doctor.com', 'SemiBold', WHITE)], 50)
    # end-card background: navy gradient with a warm glow top-right (as the static ad)
    tg = np.clip(YY / H * 0.8 + XX / W * 0.2, 0, 1)[..., None]
    bg = np.array(NAVY_TOP, np.float32) * (1 - tg) + np.array(NAVY_BOT, np.float32) * tg
    glow = np.exp(-(((XX - W * 0.95) / 700) ** 2 + ((YY + 80) / 420) ** 2))[..., None]
    bg = bg * (1 - 0.35 * glow) + np.array([62, 66, 74], np.float32) * 0.35 * glow
    G['bg'] = bg / 255.0
    G['stars'] = {(r, c): star4(r, c) for r in (14, 22, 30, 44) for c in (GOLD, PINK, WHITE)}
    return G


# ---- particles ------------------------------------------------------------------------------------
rng = np.random.default_rng(2027)
BURST = [dict(ang=rng.uniform(0, 2 * np.pi), sp=rng.uniform(160, 520), r=int(rng.choice([14, 22, 30])),
              c=[GOLD, GOLD, WHITE, PINK][rng.integers(0, 4)], life=rng.uniform(0.45, 0.85)) for _ in range(26)]
CONF = []
for i in range(46):
    while True:
        x1 = rng.uniform(TEXT_X - 160, W - 40) if i % 3 else rng.uniform(60, W - 60)
        y1 = rng.uniform(60, H - 50)
        in_copy = TEXT_X - 90 < x1 < W - 20 and 200 < y1 < 740
        in_photo = 110 < x1 < 910 and 110 < y1 < 970
        if not in_copy and not (in_photo and rng.random() < 0.7):
            break
    CONF.append(dict(x1=x1, y1=y1, x0=x1 + rng.uniform(-80, 80), y0=y1 - rng.uniform(380, 900), rot0=rng.uniform(0, 360),
                     rot1=rng.uniform(0, 360), kind=rng.choice(['rect', 'rect', 'dot', 'star']), c=[GOLD, PINK, TEAL, WHITE][i % 4],
                     d=rng.uniform(0.0, 0.35), dur=rng.uniform(0.9, 1.4), sz=rng.uniform(0.7, 1.3)))


def confetti(card, t):
    te = t - T4
    for p in CONF:
        k = (te - p['d']) / p['dur']
        if k <= 0:
            continue
        e = ease(k)
        x = lerp(p['x0'], p['x1'], e); y = lerp(p['y0'], p['y1'], e)
        # keep the text column clear: fade pieces that land on the copy
        a = min(1, k * 4)
        if a <= 0.02:
            continue
        rot = lerp(p['rot0'], p['rot1'], e)
        if p['kind'] == 'rect':
            w_, h_ = int(10 * p['sz']), int(24 * p['sz'])
            im = Image.new('RGBA', (w_ + 4, h_ + 4), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((2, 2, w_ + 2, h_ + 2), 3, fill=p['c'] + (255,))
            paste(card, im, x, y, a, 1.0, rot)
        elif p['kind'] == 'dot':
            r = int(6 * p['sz']); im = Image.new('RGBA', (2 * r + 2, 2 * r + 2), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((1, 1, 2 * r, 2 * r), fill=p['c'] + (255,))
            paste(card, im, x, y, a)
        else:
            st = G_GLOBAL['stars'][(14, GOLD if p['c'] in (GOLD, TEAL) else PINK)]
            paste(card, st, x - st.size[0] / 2, y - st.size[1] / 2, a, 1.0 + 0.15 * math.sin(te * 6 + p['x1']))


# ---- layers per shot ------------------------------------------------------------------------------
def numerals(out, G, t):
    """'2026' -> flip -> '2027'; floats over shot 1, then drifts behind the headline and dims."""
    k = smooth((t - (T2 - 0.25)) / 0.8)                    # move to background over the cut
    x0, y0, sc0, a0 = 120, 330, 1.0, 1.0
    x1, y1, sc1, a1 = 1030, 250, 1.02, 0.22
    x, y, sc = lerp(x0, x1, k), lerp(y0, y1, k), lerp(sc0, sc1, k)
    a = lerp(a0, a1, k) * (0.55 + 0.45 * ease(t / 0.3)) * (1 - smooth((t - (T3 - 0.15)) / 0.3))
    if t < 0.0 or a <= 0:
        return
    fl = 1.0 + 0.012 * math.sin(t * 2.2)                   # gentle float
    yy = y + 8 * math.sin(t * 1.7)
    cx = x
    for i, c in enumerate('2026'):
        lay = G['digits'][c]; adv = G['adv'][c] * sc
        if i == 3:
            p = (t - FLIP) / 0.30
            if p < 0.5:
                sx = max(0.0, 1 - ease(p * 2)) if p > 0 else 1.0; ch = '6'
            else:
                sx = ease((p - 0.5) * 2); ch = '7'
            lay = G['digits'][ch]
            paste(out, lay, cx - 20 * sc, yy - 20 * sc, a, sc * fl, 0, max(0.001, sx))
            G['_flip_c'] = (cx + adv / 2, yy + G['num_size'] * 0.62 * sc)
        else:
            paste(out, lay, cx - 20 * sc, yy - 20 * sc, a, sc * fl)
        cx += adv + 6 * sc


def sparkle_burst(out, G, t, c0, t0, scale=1.0):
    te = t - t0
    if te < 0 or te > 1.0:
        return
    cx, cy = c0
    for p in BURST:
        if te > p['life']:
            continue
        k = te / p['life']
        d = p['sp'] * ease(k) * 0.75 * scale
        x = cx + d * math.cos(p['ang']); y = cy + d * math.sin(p['ang']) + 40 * k * k
        st = G['stars'][(p['r'], p['c'])]
        s = (1 - k) * (0.6 + 0.6 * math.sin(k * math.pi)) * scale
        paste(out, st, x - st.size[0] / 2, y - st.size[1] / 2, min(1, (1 - k) * 1.5), max(0.05, s), k * 90)


def shot1(C, t):
    img = C['win'].frame(4.0, 2.4, t + XF)
    z = 1.02 + 0.06 * (t / (T2 + XF))
    base = arr(framed(img, 1180, 540, 0.62, 0.5, z))
    # real fireworks keyed into the bright sky only (silhouette and buildings stay in front)
    fw = arr(C['fw'].frame(1.6, 2.4, t + XF).resize((W, H), Image.LANCZOS))
    layer = np.zeros_like(base); oy = 170
    layer[0:H - oy] = fw[oy:]
    lum = base.mean(2, keepdims=True)
    sky = np.clip((lum - 0.10) / 0.12, 0, 1) * np.clip((690 - YY[..., None]) / 120, 0, 1)
    base = 1 - (1 - base) * (1 - np.clip(layer * 1.05, 0, 1) * sky)
    return grade(base, warm=-0.2, expo=1.04, sat=1.08)


def shot2(C, t, k_extra=0.0):
    img = C['close'].frame(1.0, 3.4, t - T2 + XF)
    z = 1.0 + 0.05 * ((t - T2) / (T3 - T2))
    a = grade(arr(unsharp(framed(img, 260, 230, 0.27, 0.42, z), 2, 0.5)), warm=0.6, expo=1.08, sat=1.02)
    return a


def shot3(C, t):
    img = C['journal'].frame(6.0, 2.6, t - T3 + XF)
    z = 1.08 + 0.06 * ((t - T3) / (T4 - T3))
    a = arr(framed(img, 640, 560, 0.36, 0.52, z))
    # night-lamp grade for the daylight desk: darker, warm, cool shadows
    a = a ** 1.45 * np.array([1.0, 0.9, 0.78], np.float32) * 0.82 + np.array([0.0, 0.01, 0.04], np.float32)
    return grade(a, warm=0.6, expo=1.0, sat=0.95)


def navy_side(a, strength=0.86, x0=860, x1=1260):
    """Navy gradient on the right for the text column (brand panel), fading into the footage."""
    k = np.clip((XX - x0) / (x1 - x0), 0, 1)[..., None]; k = k * k * (3 - 2 * k) * strength
    nav = np.array(NAVY_TOP, np.float32)[None, None] / 255.0 * (1 - YY[..., None] / H) + np.array(NAVY_BOT, np.float32)[None, None] / 255.0 * (YY[..., None] / H)
    return a * (1 - k) + nav * k


def end_card(C, G, t):
    te = t - T4
    bg = G['bg'].copy()
    out = Image.fromarray((bg * 255).astype(np.uint8)).convert('RGBA')
    # faint outlined 2027 bottom-right, as in the static ad
    x = 1020; sc = 1.0
    for c in '2027':
        paste(out, G['digits'][c], x, 720, 0.20, sc); x += G['adv'][c] * sc + 6
    # softly blurred framed shot of her on the left
    fw_, fh_ = 760, 820
    a_in = ease((te + 0.05) / 0.45)
    img = C['close'].frame(4.0, 2.4, max(0.0, te))
    ph = framed(img, 250, 230, 0.42, 0.40, 1.15, fw_, fh_).filter(ImageFilter.GaussianBlur(5))
    ph = Image.fromarray((grade(arr(ph), warm=0.6, expo=1.05)[:, :, :] * 255 if False else (np.clip(arr(ph) * np.array([1.03, 1.0, 0.96]) * 1.03, 0, 1) * 255)).astype(np.uint8)).convert('RGBA')
    m = Image.new('L', (fw_, fh_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, fw_ - 1, fh_ - 1), radius=44, fill=255); ph.putalpha(m)
    fx0, fy0 = 130, 130 + (1 - a_in) * 30
    sh = Image.new('RGBA', (fw_ + 80, fh_ + 80), (2, 6, 20, 0)); sm = Image.new('L', sh.size, 0)
    ImageDraw.Draw(sm).rounded_rectangle((40, 52, 40 + fw_, 52 + fh_), radius=44, fill=170); sh.putalpha(sm.filter(ImageFilter.GaussianBlur(22)))
    paste(out, sh, fx0 - 40, fy0 - 40, a_in)
    paste(out, ph, fx0, fy0, a_in)
    bd = Image.new('RGBA', (fw_ + 8, fh_ + 8), (0, 0, 0, 0)); ImageDraw.Draw(bd).rounded_rectangle((0, 0, fw_ + 7, fh_ + 7), radius=48, outline=GOLD + (200,), width=3)
    paste(out, bd, fx0 - 4, fy0 - 4, a_in * 0.9)
    return out


def logo_row(out, G, t, x, y, t0, a=1.0):
    k = ease((t - t0) / 0.35)
    if k <= 0:
        return
    # logo circle left out on purpose: the client places the official CPS logo in this slot
    # (128 x 128 px circle, top-left at x, y; see README)
    if SHOW_LOGO:
        paste(out, G['logo'], x - 20 + (1 - k) * 60, y - 20, a * k)
    k2 = ease((t - t0 - 0.08) / 0.35)
    tx = x + G['logo_D'] + 20 - 30 + (1 - k2) * 60
    paste(out, G['tag'], tx, y + G['logo_D'] / 2 - 62 - 30, a * k2)
    paste(out, G['tag2'], tx, y + G['logo_D'] / 2 - 2 - 30, a * k2)


def render(C, G, t):
    def mix(a, b, tc, d=XF):
        k = smooth((t - (tc - d / 2)) / d); return a * (1 - k) + b * k

    # picture
    if t < T2 + XF / 2:
        img = shot1(C, t)
        if t > T2 - XF / 2:
            img = mix(img, navy_side(shot2(C, t), smooth((t - T2 + XF / 2) / 0.6) * 0.86), T2)
    elif t < T3 + XF / 2:
        img = navy_side(shot2(C, t), smooth((t - T2 + XF / 2) / 0.6) * 0.86)
        if t > T3 - XF / 2:
            img = mix(img, navy_side(shot3(C, t), 0.9), T3)
    elif t < T4 + XF / 2:
        img = navy_side(shot3(C, t), 0.9)
        if t > T4 - XF / 2:
            img = mix(img, arr(end_card(C, G, t).convert('RGB')), T4)
    else:
        img = None
    if img is None:
        out = end_card(C, G, t)
    else:
        out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

    # numerals + flip burst (shot 1 -> drift behind headline in shot 2)
    numerals(out, G, t)
    if '_flip_c' in G and T1 <= t < T2 + 0.3:
        sparkle_burst(out, G, t, G['_flip_c'], FLIP + 0.12, 1.0)

    # shot 1 label
    a = (0.6 + 0.4 * ease(t / 0.25)) * (1 - smooth((t - (T2 - 0.2)) / 0.3))   # readable from frame 1
    if a > 0:
        paste(out, G['label'], 100, 170 + (1 - ease(t / 0.4)) * 20, a)

    # shot 2 headline, line by line; "you." lands last in gold with a sparkle
    if T2 <= t < T3 + 0.2:
        aout = 1 - smooth((t - (T3 - 0.12)) / 0.24)
        hs = G['hs']; lh = int(hs * 1.22); top = 540 - lh * 1.5 - 30
        for i, (key, t0) in enumerate([('h1', T2 + 0.20), ('h2', T2 + 0.44), ('h3a', T2 + 0.68)]):
            k = ease((t - t0) / 0.4)
            paste(out, G[key], TEXT_X - 30, top + i * lh + (1 - k) * 28, k * aout)
        k = (t - (T2 + 0.95)) / 0.35
        if k > 0:
            paste(out, G['h3b'], TEXT_X - 30 + G['h3a_w'], top + 2 * lh + (1 - ease(k)) * 10, min(1, k * 2) * aout, 0.7 + 0.3 * back(k))
            sx = TEXT_X + G['h3a_w'] + font('BoldItalic', hs).getlength('you.') + 10
            sparkle_burst(out, G, t, (sx, top + 2 * lh + 40), T2 + 1.10, 0.45)
            st = G['stars'][(22, GOLD)]
            tw = 0.85 + 0.15 * math.sin((t - T2) * 5)
            paste(out, st, sx - st.size[0] / 2 + 6, top + 2 * lh + 6, ease((t - T2 - 1.15) / 0.3) * aout, tw)

    # shot 3: logo row slides in beside the text, then the supporting line
    if T3 - 0.1 <= t < T4 + 0.25:
        aout = 1 - smooth((t - (T4 - 0.05)) / 0.25)
        k = ease((t - T3 - 0.20) / 0.35)
        paste(out, G['sub1'], TEXT_X - 30, 450 + (1 - k) * 20, k * aout)
        paste(out, G['sub2'], TEXT_X - 30, 514 + (1 - k) * 20, k * aout)
    if t >= T3 - 0.1:   # logo row slides in on shot 3 and stays, same place, through the end card
        logo_row(out, G, t, TEXT_X, 250, T3 + 0.02)

    # end card: logo row, confetti settles, gold pill pops and holds, url
    if t >= T4 - XF / 2:
        ka = smooth((t - (T4 - XF / 2)) / XF)
        k = (t - (T4 + 0.25)) / 0.4
        if k > 0:
            paste(out, G['pill'], TEXT_X - 30, 470, min(1, k * 2.5), 0.6 + 0.4 * back(k, 2.2))
        k = ease((t - (T4 + 0.45)) / 0.35)
        paste(out, G['url'], TEXT_X - 30, 640 + (1 - k) * 16, k)
        # a few twinkling sparkles like the static ad
        for (sx, sy, r, c, ph) in [(1780, 150, 30, GOLD, 0), (1650, 210, 14, PINK, 1.3), (900, 820, 22, GOLD, 2.1), (1840, 820, 14, PINK, 0.7)]:
            st = G['stars'][(r, c)]
            paste(out, st, sx - st.size[0] / 2, sy - st.size[1] / 2, ease((t - T4 - 0.2) / 0.4), 0.85 + 0.15 * math.sin(t * 4 + ph))
    return out.convert('RGB')


G_GLOBAL = None


def main():
    global G_GLOBAL
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--stills'); ap.add_argument('--music')
    a = ap.parse_args()
    C = {k: Clip(k) for k in SRC}
    G = build(); G_GLOBAL = G
    if a.stills:
        for s in a.stills.split(','):
            p = f'{a.out}_{float(s):05.2f}.png'; render(C, G, float(s)).save(p); print(p)
        return
    tmp = a.out + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    # the flip centre is computed while drawing numerals; render in order
    for i in range(N):
        enc.stdin.write(render(C, G, i / FPS).tobytes())
        if i % 30 == 0:
            print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); enc.wait()
    V = ['-vf', 'setsar=1', '-aspect', '16:9', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
         '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', str(FPS)]
    outs = [('Silent', ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo'], f'atrim=0:{DUR}')]
    if a.music:
        outs.insert(0, ('Sound', ['-i', a.music], f'apad,atrim=0:{DUR}'))
    for tag, aud, af in outs:
        o = f'{a.out}_16x9_8s_{tag}.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp] + aud + ['-map', '0:v', '-map', '1:a'] + V +
                       ['-c:a', 'aac', '-b:a', '192k', '-af', af, '-t', f'{DUR}', '-movflags', '+faststart', o], check=True)
        print(o, subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                                 'stream=width,height,display_aspect_ratio,nb_read_frames:format=duration', '-of', 'compact', o],
                                capture_output=True, text=True).stdout.replace('\n', ' '))
    os.remove(tmp)


if __name__ == '__main__':
    main()
