#!/usr/bin/env python3
"""Comprehensive Psychiatric Services - TMS "Sunrise" growth ad (exactly 7.000 s, 30 fps).

One renderer, one plan per talent: both versions share every frame of script, timing, text and
layout; the plan only says where the talent's moments are in their clip.

Usage:
  python3 render.py plans/woman.json deliverables/TMS_Sunrise_A_Woman --aspect 16x9 --music build/music.wav
      -> <prefix>_16x9_7s_Sound.mp4 and <prefix>_16x9_7s_Silent.mp4
  python3 render.py plans/woman.json build/s --aspect 16x9 --stills 1,2.8,4.3,6.5 [--guides]
  --guides draws the logo-slot guides (storyboard only, never in a deliverable)
"""
import argparse, json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, DUR = 30, 7.0
N = int(round(DUR * FPS))  # 210 frames

NAVY = (0, 22, 66)          # #001642
PINK = (254, 210, 210)      # #FED2D2
YELLOW = (255, 248, 178)    # #FFF8B2
WHITE = (255, 255, 255)

# ---- timeline (seconds) -------------------------------------------------------------------------
T_HOOK, T_PAY, T_WIDE, T_END = 0.0, 1.6, 2.8, 5.0   # benefit beat lengthened to 2.2 s
XF = 0.24          # cross-dissolve length between shots
XF_END = 0.30      # dissolve into the end card

# ---- layouts --------------------------------------------------------------------------------------
LAYOUTS = {
    # Landscape, like the existing Comprehensive video ads. Title-safe margins ~7%.
    '16x9': dict(
        size=(1920, 1080), text_cx=640, scrim=(640, 520, 300),
        hook_lines=['Non-Drug', 'Depression', 'Treatment'], hook_maxw=860, hook_start=128,
        pay_maxw=860, pay_start=132,
        panel_l1=['Drug-free, FDA-cleared TMS therapy for depression.'], panel_fs=58, panel_maxw=1500, panel_cx=960,
        arch=(1210, 120, 1730, 960),
        logo_slots=[(150, 120, 530, 260), (590, 120, 970, 260)],
        head=['See if TMS Therapy', 'is right for you.'], head_x=150, head_cy=470, head_start=96,
        button=(150, 680, 790, 800), button_fs=58,
        grad=(0.55, 0.45), vig=(0.80, 0.75)),
    # Vertical Reels. Safe area ~ y 250-1500, keep clear of the right UI column.
    '9x16': dict(
        size=(1080, 1920), text_cx=540, scrim=None,
        hook_lines=['Non-Drug', 'Depression', 'Treatment'], hook_maxw=760, hook_start=124,
        pay_maxw=760, pay_start=124,
        panel_l1=['Drug-free, FDA-cleared', 'TMS therapy for depression.'], panel_fs=60, panel_maxw=840, panel_cx=540,
        arch=(548, 560, 985, 1250),
        logo_slots=[(90, 300, 500, 470), (580, 300, 990, 470)],
        head=['See if', 'TMS Therapy', 'is right', 'for you.'], head_x=90, head_cy=None, head_start=80,
        button=(120, 1320, 960, 1440), button_fs=56,
        grad=(0.85, 0.15), vig=(0.75, 0.72)),
}
L = None
W = H = None


def set_layout(aspect):
    global L, W, H, VIG
    L = LAYOUTS[aspect]
    W, H = L['size']
    VIG = make_vignette()


def font(weight, size):
    return ImageFont.truetype(os.path.join(HERE, 'fonts', f'Poppins-{weight}.ttf'), size)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---- footage ------------------------------------------------------------------------------------
class Clip:
    def __init__(self, path):
        self.path = path
        out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                              'stream=width,height', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout
        self.w, self.h = map(int, out.strip().split(',')[:2])
        self.cache = {}

    def frames(self, ss, dur):
        key = (round(ss, 3), round(dur, 3))
        if key not in self.cache:
            raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{max(ss, 0):.3f}', '-i', self.path, '-t', f'{dur + 0.2:.3f}',
                                  '-vf', f'fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            sz = self.w * self.h * 3
            self.cache[key] = [Image.frombuffer('RGB', (self.w, self.h), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        return self.cache[key]


def framed(img, cx, cy, fx, fy, z, out_w=None, out_h=None):
    """Cover-crop img to the output aspect at zoom z (1 = largest crop) so source point (cx, cy)
    lands at output fraction (fx, fy); clamped to the source."""
    out_w, out_h = out_w or W, out_h or H
    sw, sh = img.size
    ch = min(sh, sw * out_h / out_w) / max(z, 1.0)
    cw = ch * out_w / out_h
    x0 = min(max(cx - fx * cw, 0), sw - cw)
    y0 = min(max(cy - fy * ch, 0), sh - ch)
    return img.resize((out_w, out_h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vx, vy = L['vig']
    d = np.sqrt(((xx - W / 2) / (W * vx)) ** 2 + ((yy - H / 2) / (H * vy)) ** 2)
    return (1 - 0.16 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None]


VIG = None


def grade(img, flare=None, flare_amt=0.0, vig=True):
    """Warm golden-hour grade: gentle warmth, soft contrast, light vignette, optional sun bloom."""
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = a * np.array([1.035, 1.0, 0.94], np.float32)
    a = 0.5 + (a - 0.5) * 1.05
    if vig:
        a = a * VIG
    if flare is not None and flare_amt > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        fx, fy, r = flare
        g = np.exp(-(((xx - fx) ** 2 + (yy - fy) ** 2) / (2 * r * r)))[..., None]
        glow = g * np.array([1.0, 0.86, 0.62], np.float32) * flare_amt
        a = 1 - (1 - np.clip(a, 0, 1)) * (1 - glow)  # screen blend
    return np.clip(a, 0, 1)


# ---- typography ---------------------------------------------------------------------------------
def fit_size(lines, weight, max_w, start, lo=40):
    s = start
    while s > lo:
        f = font(weight, s)
        if max(f.getlength(t) for t in lines) <= max_w:
            return s
        s -= 2
    return lo


def text_block(lines, weight, size, color=WHITE, shadow=True, lh=1.12, hl_pad=(18, 4)):
    """lines: list of [(text, style)], style '' or 'hl' (navy on sunrise-yellow pill).
    Returns (RGBA layer centred on a W-wide canvas, hl boxes, font)."""
    f = font(weight, size)
    asc, desc = f.getmetrics()
    line_h = int(size * lh)
    pad = 40
    hh = line_h * len(lines) + pad * 2
    lay = Image.new('RGBA', (W, hh), (0, 0, 0, 0))
    txt = Image.new('RGBA', (W, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    hls = []
    for i, ln in enumerate(lines):
        total = sum(f.getlength(t) + (2 * hl_pad[0] if st == 'hl' else 0) for t, st in ln)
        x = (W - total) / 2
        y = pad + i * line_h + (line_h - (asc + desc)) / 2
        for t, st in ln:
            wdt = f.getlength(t)
            if st == 'hl':
                x += hl_pad[0]
                bb = f.getbbox(t)
                hls.append((x - hl_pad[0], y + bb[1] - hl_pad[1] - 6, x + wdt + hl_pad[0], y + bb[3] + hl_pad[1] + 8, t, x, y))
            else:
                d.text((x, y), t, font=f, fill=color + (255,))
            x += wdt + (hl_pad[0] if st == 'hl' else 0)
    if shadow:
        a = txt.split()[3]
        sh = Image.new('RGBA', txt.size, (40, 20, 5, 0))
        sh.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.70)))
        lay = Image.alpha_composite(lay, sh)
        sh2 = Image.new('RGBA', txt.size, (30, 15, 0, 0))
        sh2.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.35)))
        lay.alpha_composite(sh2, (0, 3))
    lay = Image.alpha_composite(lay, txt)
    return lay, hls, f


def hl_layer(box, f):
    x0, y0, x1, y1, t, tx, ty = box
    lay = Image.new('RGBA', (int(x1 - x0) + 60, int(y1 - y0) + 60), (0, 0, 0, 0))
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 34, 30 + x1 - x0, 34 + y1 - y0), radius=22, fill=(60, 30, 0, 90))
    lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((30, 30, 30 + x1 - x0, 30 + y1 - y0), radius=22, fill=YELLOW + (255,))
    d.text((30 + tx - x0, 30 + ty - y0), t, font=f, fill=NAVY + (255,))
    return lay, (x0 - 30, y0 - 30)


def paste(base, layer, x, y, alpha=1.0, scale=1.0):
    if alpha <= 0:
        return
    if scale != 1.0:
        w, h = layer.size
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        layer = layer.resize((nw, nh), Image.LANCZOS)
        x, y = x + (w - nw) / 2, y + (h - nh) / 2
    if alpha < 1:
        layer = layer.copy()
        layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    base.alpha_composite(layer, (int(round(x)), int(round(y))))


def scrim(cy, half_h, strength):
    """Soft warm-dark shading behind white text, for readability on bright sunrise skies:
    a full-width band (vertical) or a soft ellipse around the text column (landscape)."""
    if L['scrim'] is None:
        yy = np.arange(H, dtype=np.float32)
        g = np.exp(-((yy - cy) ** 2) / (2 * (half_h * 0.75) ** 2))
        return (1 - strength * g)[:, None, None]
    cx, rx, ry = L['scrim']
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) / 1.2)
    return (1 - strength * g)[..., None]


# ---- build static graphics ----------------------------------------------------------------------
def build_graphics(guides=False):
    G = {}
    # Hook
    s = fit_size(L['hook_lines'], 'ExtraBold', L['hook_maxw'], L['hook_start'])
    G['hook'], _, _ = text_block([[(t, '')] for t in L['hook_lines']], 'ExtraBold', s, lh=1.08)
    # Payoff: "Better days start HERE." - HERE on a yellow pill, navy type
    pay_lines = [[('Better days', '')], [('start ', ''), ('HERE', 'hl'), ('.', '')]]
    s = fit_size(['Better days', 'start HERE.'], 'ExtraBold', L['pay_maxw'], L['pay_start'])
    G['pay'], hls, f = text_block(pay_lines, 'ExtraBold', s)
    G['pay_hl'] = hl_layer(hls[0], f)
    # Benefit panel: soft white panel, navy text
    l1, l2 = L['panel_l1'], 'Covered by most insurances.'
    fs = L['panel_fs']
    f1, f2 = font('SemiBold', fs), font('Bold', fs)
    while max(max(f1.getlength(t) for t in l1), f2.getlength(l2)) > L['panel_maxw']:
        fs -= 2; f1, f2 = font('SemiBold', fs), font('Bold', fs)
    lh = int(fs * 1.28)
    pw = int(max(max(f1.getlength(t) for t in l1), f2.getlength(l2))) + 110
    ph = lh * (len(l1) + 1) + 22 + 90
    pan = Image.new('RGBA', (pw + 80, ph + 80), (0, 0, 0, 0))
    sh = Image.new('RGBA', pan.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, 40 + pw, 50 + ph), radius=40, fill=(70, 35, 0, 80))
    pan = Image.alpha_composite(pan, sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(pan)
    d.rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=40, fill=(255, 255, 255, 236))
    y = 40 + 45
    for t in l1:
        d.text((40 + pw / 2, y + lh / 2), t, font=f1, fill=NAVY + (255,), anchor='mm'); y += lh
    y += 22
    d.text((40 + pw / 2, y + lh / 2), l2, font=f2, fill=NAVY + (255,), anchor='mm')
    G['panel'] = pan
    # End card base: soft pink -> yellow sunrise gradient
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    gy, gx = L['grad']
    tg = np.clip((yy / H) * gy + (xx / W) * gx, 0, 1)[..., None]
    tg = tg * tg * (3 - 2 * tg)
    base = np.array(PINK, np.float32) * (1 - tg) + np.array(YELLOW, np.float32) * tg
    G['card'] = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
    # Arch mask + white frame with soft shadow
    x0, y0, x1, y1 = L['arch']
    aw, ah = x1 - x0, y1 - y0
    m = Image.new('L', (aw, ah), 0)
    md = ImageDraw.Draw(m)
    md.ellipse((0, 0, aw - 1, aw - 1), fill=255)
    md.rectangle((0, aw // 2, aw - 1, ah - 1), fill=255)
    G['arch_mask'] = m
    bw = 12
    fr = Image.new('RGBA', (aw + 2 * bw + 80, ah + 2 * bw + 80), (0, 0, 0, 0))
    mm = Image.new('L', (aw + 2 * bw, ah + 2 * bw), 0)
    ImageDraw.Draw(mm).ellipse((0, 0, aw + 2 * bw - 1, aw + 2 * bw - 1), fill=255)
    ImageDraw.Draw(mm).rectangle((0, (aw + 2 * bw) // 2, aw + 2 * bw - 1, ah + 2 * bw - 1), fill=255)
    shadow = Image.new('RGBA', fr.size, (120, 60, 40, 0))
    sm = Image.new('L', fr.size, 0); sm.paste(mm, (40, 52))
    shadow.putalpha(sm.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.35)))
    fr = Image.alpha_composite(fr, shadow)
    white = Image.new('RGBA', mm.size, WHITE + (255,)); white.putalpha(mm)
    fr.alpha_composite(white, (40, 40))
    G['arch_frame'] = fr
    # Headline (left column) + CTA button
    head = L['head']
    hs = L['head_start']
    fh = font('ExtraBold', hs)
    while max(fh.getlength(t) for t in head) > x0 - L['head_x'] - 48:
        hs -= 2; fh = font('ExtraBold', hs)
    G['head_font'], G['head_size'] = fh, hs
    bx0, by0, bx1, by1 = L['button']
    btn = Image.new('RGBA', (bx1 - bx0 + 80, by1 - by0 + 80), (0, 0, 0, 0))
    sh = Image.new('RGBA', btn.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, 40 + bx1 - bx0, 50 + by1 - by0), radius=(by1 - by0) // 2, fill=(0, 22, 66, 110))
    btn = Image.alpha_composite(btn, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(btn)
    d.rounded_rectangle((40, 40, 40 + bx1 - bx0, 40 + by1 - by0), radius=(by1 - by0) // 2, fill=NAVY + (255,))
    d.text((40 + (bx1 - bx0) / 2, 40 + (by1 - by0) / 2 + 2), 'psych-doctor.com', font=font('SemiBold', L['button_fs']), fill=WHITE + (255,), anchor='mm')
    G['button'] = btn
    if guides:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        for (a, b, c, e), name in zip(L['logo_slots'], ['COMPREHENSIVE LOGO', 'NEUROSTAR LOGO']):
            for k in range(a, c, 24):
                gd.line((k, b, min(k + 12, c), b), fill=NAVY + (150,), width=3); gd.line((k, e, min(k + 12, c), e), fill=NAVY + (150,), width=3)
            for k in range(b, e, 24):
                gd.line((a, k, a, min(k + 12, e)), fill=NAVY + (150,), width=3); gd.line((c, k, c, min(k + 12, e)), fill=NAVY + (150,), width=3)
            gd.text(((a + c) / 2, (b + e) / 2), name, font=font('Medium', 26), fill=NAVY + (170,), anchor='mm')
        G['guides'] = gl
    return G


# ---- frame composition --------------------------------------------------------------------------
def shot_frame(clip, sh, t, t0):
    """Graded frame of a shot at global time t (shot starts at t0)."""
    fr = clip.frames(sh['ss'] - XF, sh['len'] + 2 * XF)
    k = (t - t0) * sh.get('speed', 1.0) + XF
    img = fr[min(len(fr) - 1, max(0, int(round(k * FPS))))]
    p = (t - t0) / sh['len']
    z = sh['z'][0] + (sh['z'][1] - sh['z'][0]) * p
    out = framed(img, sh['cx'], sh['cy'], sh['fx'], sh['fy'], z)
    fl = sh.get('flare')
    amt = fl[3] * (0.75 + 0.25 * np.sin(np.clip(p, 0, 1) * np.pi)) if fl else 0
    return grade(out, fl[:3] if fl else None, amt)


def end_card(G, clip, P, t, guides, clean=False):
    te = t - T_END
    card = G['card'].copy()
    x0, y0, x1, y1 = L['arch']
    aw, ah = x1 - x0, y1 - y0
    # arch photo: live footage, slow push-in
    sp = P['endcard']
    fr = clip.frames(sp['ss'], 2.2)
    img = fr[min(len(fr) - 1, max(0, int(round(max(te, 0) * FPS))))]
    z = sp['z'][0] + (sp['z'][1] - sp['z'][0]) * min(1, max(te, 0) / 2)
    ph = framed(img, sp['cx'], sp['cy'], sp['fx'], sp['fy'], z, aw, ah)
    ph = Image.fromarray((grade(ph, vig=False) * 255).astype(np.uint8)).convert('RGBA')
    ph.putalpha(G['arch_mask'])
    a_in = ease((te + 0.05) / 0.40)
    dy = (1 - a_in) * 40
    paste(card, G['arch_frame'], x0 - 12 - 40, y0 - 12 - 40 + dy, a_in)
    paste(card, ph, x0, y0 + dy, a_in)
    if clean:  # text-free plate: gradient + arched photo only
        return np.asarray(card.convert('RGB'), dtype=np.float32) / 255.0
    # headline: left column
    fh, hs = G['head_font'], G['head_size']
    lh = int(hs * 1.18)
    cy = L['head_cy'] if L['head_cy'] else (y0 + y1) / 2 + 30
    ty = cy - lh * len(L['head']) / 2
    for i, ln in enumerate(L['head']):
        a = ease((te - 0.08 - i * 0.06) / 0.32)
        lay = Image.new('RGBA', (int(fh.getlength(ln)) + 10, lh + 20), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((0, 4), ln, font=fh, fill=NAVY + (255,))
        paste(card, lay, L['head_x'], ty + i * lh + (1 - a) * 24, a)
    # button
    a = ease((te - 0.25) / 0.30)
    bx0, by0, _, _ = L['button']
    paste(card, G['button'], bx0 - 40, by0 - 40, a, 0.92 + 0.08 * a)
    if guides:
        card.alpha_composite(G['guides'])
    return np.asarray(card.convert('RGB'), dtype=np.float32) / 255.0


def render_frame(G, clip, P, t, guides=False, clean=False):
    S = P['shots']
    hook, pay, wide = S['hook'], S['payoff'], S['wide']
    hook['len'], pay['len'], wide['len'] = T_PAY - T_HOOK, T_WIDE - T_PAY, T_END - T_WIDE

    def mix(a, b, t, tc, d):
        k = smooth((t - (tc - d / 2)) / d)
        return a if k <= 0 else b if k >= 1 else a * (1 - k) + b * k

    # --- picture ---
    if t < T_PAY + XF / 2:
        img = shot_frame(clip, hook, t, T_HOOK)
        if t > T_PAY - XF / 2:
            img = mix(img, shot_frame(clip, pay, t, T_PAY), t, T_PAY, XF)
    elif t < T_WIDE + XF / 2:
        img = shot_frame(clip, pay, t, T_PAY)
        if t > T_WIDE - XF / 2:
            img = mix(img, shot_frame(clip, wide, t, T_WIDE), t, T_WIDE, XF)
    elif t < T_END + XF_END / 2:
        img = shot_frame(clip, wide, t, T_WIDE)
        if t > T_END - XF_END / 2:
            img = mix(img, end_card(G, clip, P, t, guides, clean), t, T_END, XF_END)
    else:
        img = end_card(G, clip, P, t, guides, clean)

    def vis(t_in, t_out, fin=0.0, fout=0.12):
        if t < t_in or t > t_out:
            return 0.0
        a = 1.0 if fin == 0 else smooth((t - t_in) / fin)
        return a * smooth((t_out - t) / fout)

    if clean:
        return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    a_hook = vis(-1, T_PAY + 0.02, 0, 0.14)
    a_pay = vis(T_PAY + 0.02, T_WIDE + 0.03, 0.16, 0.12)
    ty = P['text_y']
    if a_hook > 0:
        img = img * (1 - (1 - scrim(ty['hook'], 230, 0.32)) * a_hook)
    if a_pay > 0:
        img = img * (1 - (1 - scrim(ty['payoff'], 260, 0.32)) * a_pay)

    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    ox = L['text_cx'] - W / 2   # text blocks are centred on a W-wide canvas

    # --- type ---
    if a_hook > 0:  # on screen from frame 0; tiny settle
        sc = 1.0 + 0.03 * (1 - ease(t / 0.35))
        Lh = G['hook']
        paste(out, Lh, ox, ty['hook'] - Lh.size[1] / 2, a_hook, sc)
    if a_pay > 0:
        Lp = G['pay']
        top = ty['payoff'] - Lp.size[1] / 2 + (1 - ease((t - T_PAY) / 0.25)) * 26
        paste(out, Lp, ox, top, a_pay)
        hlL, (hx, hy) = G['pay_hl']
        k = ease((t - T_PAY - 0.20) / 0.22)       # "HERE" pops in on its own beat
        if k > 0:
            paste(out, hlL, ox + hx, top + hy, a_pay * min(1, k * 1.6), 0.82 + 0.18 * k + 0.05 * np.sin(np.pi * k))
    a_pan = vis(T_WIDE + 0.06, T_END + 0.02, 0.22, 0.16)
    if a_pan > 0:
        Pn = G['panel']
        py = ty['panel'] - Pn.size[1] / 2 + (1 - ease((t - T_WIDE - 0.06) / 0.3)) * 36
        paste(out, Pn, L['panel_cx'] - Pn.size[0] / 2, py, a_pan)
    return out.convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan'); ap.add_argument('out')
    ap.add_argument('--aspect', default='16x9', choices=list(LAYOUTS))
    ap.add_argument('--stills'); ap.add_argument('--music')
    ap.add_argument('--guides', action='store_true')
    ap.add_argument('--clean', action='store_true', help='no text, panel, button or text scrims')
    a = ap.parse_args()
    set_layout(a.aspect)
    plan = json.load(open(a.plan))
    P = plan['layouts'][a.aspect]
    src = plan['src'] if os.path.isabs(plan['src']) else os.path.join(os.path.dirname(os.path.abspath(a.plan)), plan['src'])
    clip = Clip(src)
    G = build_graphics(a.guides)
    if a.stills:
        for s in a.stills.split(','):
            t = float(s)
            p = f'{a.out}_{t:05.2f}.png'
            render_frame(G, clip, P, t, a.guides, a.clean).save(p); print(p)
        return
    tmp = a.out + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(N):
        enc.stdin.write(render_frame(G, clip, P, i / FPS, a.guides, a.clean).tobytes())
        if i % 30 == 0:
            print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); enc.wait()
    dar = '16:9' if W > H else '9:16'
    V = ['-vf', 'setsar=1', '-aspect', dar, '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '16M', '-bufsize', '32M',
         '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', str(FPS)]
    outs = [('Silent', ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo'], f'atrim=0:{DUR}')]
    if a.music:
        outs.insert(0, ('Sound', ['-i', a.music], f'apad,atrim=0:{DUR}'))
    for tag, aud, af in outs:
        out = f'{a.out}_{a.aspect}_7s_{"NoText_" if a.clean else ""}{tag}.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp] + aud + ['-map', '0:v', '-map', '1:a'] + V +
                       ['-c:a', 'aac', '-b:a', '192k', '-af', af, '-t', f'{DUR}', '-movflags', '+faststart', out], check=True)
        print(out, subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,display_aspect_ratio,nb_read_frames:format=duration', '-of', 'compact', out],
                                  capture_output=True, text=True).stdout.replace('\n', ' '))
    os.remove(tmp)


if __name__ == '__main__':
    main()
