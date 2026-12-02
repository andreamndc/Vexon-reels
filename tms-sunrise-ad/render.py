#!/usr/bin/env python3
"""Comprehensive Psychiatric Services - TMS "Sunrise" growth ad (9:16, exactly 7.000 s).

One renderer, one plan per talent: both versions share every frame of script, timing, text and
layout; the plan only says where the talent's moments are in their clip.

Usage:
  python3 render.py plans/woman.json out.mp4                 # full render (210 frames, silent AAC)
  python3 render.py plans/woman.json out --stills 1,2.8,4.3,6.5  # PNG spot checks
  python3 render.py plans/woman.json out.mp4 --music track.wav  # optional licensed music
  add --guides to draw the logo-slot guides (storyboard only, never in a deliverable)
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 1080, 1920, 30, 7.0
N = int(round(DUR * FPS))  # 210 frames

NAVY = (0, 22, 66)          # #001642
PINK = (254, 210, 210)      # #FED2D2
YELLOW = (255, 248, 178)    # #FFF8B2
WHITE = (255, 255, 255)

# ---- timeline (seconds) -------------------------------------------------------------------------
T_HOOK, T_PAY, T_WIDE, T_END = 0.0, 2.0, 3.5, 5.0
XF = 0.24          # cross-dissolve length between shots
XF_END = 0.30      # dissolve into the end card

# ---- layout (px, 1080x1920; Reels safe area ~ y 250-1500, keep clear of right UI column) --------
TEXT_MAXW = 860
ARCH = (548, 560, 985, 1250)        # x0, y0, x1, y1 of the arched photo frame
LOGO_SLOTS = [(90, 300, 500, 470), (580, 300, 990, 470)]  # for the client's Comprehensive / NeuroStar logos
BUTTON = (120, 1320, 960, 1440)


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
            raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{ss:.3f}', '-i', self.path, '-t', f'{dur + 0.2:.3f}',
                                  '-vf', f'fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            n = len(raw) // (self.w * self.h * 3)
            self.cache[key] = [Image.frombuffer('RGB', (self.w, self.h), raw[i * self.w * self.h * 3:(i + 1) * self.w * self.h * 3])
                               for i in range(n)]
        return self.cache[key]


def framed(img, cx, cy, fx, fy, z, out_w=W, out_h=H):
    """Cover-crop img to out aspect at zoom z (1 = full source height) so source point (cx, cy)
    lands at output fraction (fx, fy); clamped to the source."""
    sw, sh = img.size
    ch = min(sh, sw * out_h / out_w) / max(z, 1.0)
    cw = ch * out_w / out_h
    x0 = min(max(cx - fx * cw, 0), sw - cw)
    y0 = min(max(cy - fy * ch, 0), sh - ch)
    return img.resize((out_w, out_h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
    return (1 - 0.16 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None]


VIG = make_vignette()


def grade(img, flare=None, flare_amt=0.0):
    """Warm golden-hour grade: gentle warmth, soft contrast, light vignette, optional sun bloom."""
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = a * np.array([1.035, 1.0, 0.94], np.float32)
    a = 0.5 + (a - 0.5) * 1.05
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
        if max(f.getlength(''.join(t for t, _ in ln)) for ln in lines) <= max_w:
            return s
        s -= 2
    return lo


def text_block(lines, weight, size, color=WHITE, shadow=True, lh=1.12, hl_pad=(18, 4)):
    """lines: list of [(text, style)], style '' or 'hl' (navy on sunrise-yellow pill).
    Returns (RGBA layer, list of hl boxes) centred horizontally on a W-wide canvas."""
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


def hl_layer(box, f, size):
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
    """Soft warm-dark band behind white text, for readability on bright sunrise skies."""
    yy = np.arange(H, dtype=np.float32)
    g = np.exp(-((yy - cy) ** 2) / (2 * (half_h * 0.75) ** 2))
    return (1 - strength * g)[:, None, None]


# ---- build static graphics ----------------------------------------------------------------------
def build_graphics(guides=False):
    G = {}
    # Hook
    hook_lines = [[('Non-Drug', '')], [('Depression', '')], [('Treatment', '')]]
    s = fit_size(hook_lines, 'ExtraBold', 760, 124)
    G['hook'], _, _ = text_block(hook_lines, 'ExtraBold', s, lh=1.08)
    G['hook_size'] = s
    # Payoff: "Better days start HERE." - HERE on a yellow pill, navy type
    pay_lines = [[('Better days', '')], [('start ', ''), ('HERE', 'hl'), ('.', '')]]
    s = fit_size([[('Better days', '')], [('start HERE.', '')]], 'ExtraBold', TEXT_MAXW - 100, 124)
    G['pay'], hls, f = text_block(pay_lines, 'ExtraBold', s)
    G['pay_hl'] = hl_layer(hls[0], f, s)
    # Benefit panel: soft white panel, navy text
    l1 = ['Drug-free, FDA-cleared', 'TMS therapy for depression.']
    l2 = 'Covered by most insurances.'
    fs = 60
    f1, f2 = font('SemiBold', fs), font('Bold', fs)
    while max(max(f1.getlength(t) for t in l1), f2.getlength(l2)) > 840:
        fs -= 2; f1, f2 = font('SemiBold', fs), font('Bold', fs)
    lh = int(fs * 1.28)
    pw = int(max(max(f1.getlength(t) for t in l1), f2.getlength(l2))) + 110
    ph = lh * 3 + 34 + 90
    pan = Image.new('RGBA', (pw + 80, ph + 80), (0, 0, 0, 0))
    sh = Image.new('RGBA', pan.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, 40 + pw, 50 + ph), radius=40, fill=(70, 35, 0, 80))
    pan = Image.alpha_composite(pan, sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(pan)
    d.rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=40, fill=(255, 255, 255, 236))
    y = 40 + 45
    for t in l1:
        d.text((40 + pw / 2, y + lh / 2), t, font=f1, fill=NAVY + (255,), anchor='mm'); y += lh
    y += 14
    d.line((40 + pw / 2 - 60, y, 40 + pw / 2 + 60, y), fill=(254, 190, 190, 255), width=5)
    y += 20
    d.text((40 + pw / 2, y + lh / 2), l2, font=f2, fill=NAVY + (255,), anchor='mm')
    G['panel'] = pan
    G['panel_fs'] = fs
    # End card base: pink -> yellow sunrise gradient (top-left pink, bottom-right yellow)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tgrad = np.clip((yy / H) * 0.85 + (xx / W) * 0.15, 0, 1)[..., None]
    tgrad = smoothstep_arr(tgrad)
    base = np.array(PINK, np.float32) * (1 - tgrad) + np.array(YELLOW, np.float32) * tgrad
    G['card'] = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
    # Arch mask + frame
    x0, y0, x1, y1 = ARCH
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
    head = ['See if', 'TMS Therapy', 'is right', 'for you.']
    hs = 80
    fh = font('ExtraBold', hs)
    while max(fh.getlength(t) for t in head) > x0 - 90 - 48:
        hs -= 2; fh = font('ExtraBold', hs)
    G['head_lines'], G['head_font'], G['head_size'] = head, fh, hs
    bx0, by0, bx1, by1 = BUTTON
    btn = Image.new('RGBA', (bx1 - bx0 + 80, by1 - by0 + 80), (0, 0, 0, 0))
    sh = Image.new('RGBA', btn.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, 40 + bx1 - bx0, 50 + by1 - by0), radius=(by1 - by0) // 2, fill=(0, 22, 66, 110))
    btn = Image.alpha_composite(btn, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(btn)
    d.rounded_rectangle((40, 40, 40 + bx1 - bx0, 40 + by1 - by0), radius=(by1 - by0) // 2, fill=NAVY + (255,))
    d.text((40 + (bx1 - bx0) / 2, 40 + (by1 - by0) / 2 + 2), 'psych-doctor.com', font=font('SemiBold', 56), fill=WHITE + (255,), anchor='mm')
    G['button'] = btn
    if guides:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        for (a, b, c, e), name in zip(LOGO_SLOTS, ['COMPREHENSIVE LOGO', 'NEUROSTAR LOGO']):
            for k in range(a, c, 24):
                gd.line((k, b, min(k + 12, c), b), fill=NAVY + (150,), width=3); gd.line((k, e, min(k + 12, c), e), fill=NAVY + (150,), width=3)
            for k in range(b, e, 24):
                gd.line((a, k, a, min(k + 12, e)), fill=NAVY + (150,), width=3); gd.line((c, k, c, min(k + 12, e)), fill=NAVY + (150,), width=3)
            gd.text(((a + c) / 2, (b + e) / 2), name, font=font('Medium', 26), fill=NAVY + (170,), anchor='mm')
        G['guides'] = gl
    return G


def smoothstep_arr(x):
    return x * x * (3 - 2 * x)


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
    amt = fl[3] * (0.75 + 0.25 * np.sin(p * np.pi)) if fl else 0
    return grade(out, fl[:3] if fl else None, amt)


def end_card(G, clip, plan, t, guides):
    te = t - T_END
    card = G['card'].copy()
    x0, y0, x1, y1 = ARCH
    aw, ah = x1 - x0, y1 - y0
    # arch photo: live footage, slow push-in
    sp = plan['endcard']
    fr = clip.frames(sp['ss'], 2.2)
    img = fr[min(len(fr) - 1, max(0, int(round(max(te, 0) * FPS))))]
    z = sp['z'][0] + (sp['z'][1] - sp['z'][0]) * min(1, max(te, 0) / 2)
    ph = framed(img, sp['cx'], sp['cy'], sp['fx'], sp['fy'], z, aw, ah)
    ph = Image.fromarray((grade_small(ph) * 255).astype(np.uint8)).convert('RGBA')
    ph.putalpha(G['arch_mask'])
    a_in = ease((te + 0.05) / 0.40)
    dy = (1 - a_in) * 40
    paste(card, G['arch_frame'], x0 - 12 - 40, y0 - 12 - 40 + dy, a_in)
    paste(card, ph, x0, y0 + dy, a_in)
    # headline: left column, vertically centred on the arch
    fh, hs = G['head_font'], G['head_size']
    lh = int(hs * 1.18)
    ty = (y0 + y1) / 2 - lh * len(G['head_lines']) / 2 + 30
    for i, ln in enumerate(G['head_lines']):
        a = ease((te - 0.08 - i * 0.06) / 0.32)
        lay = Image.new('RGBA', (int(fh.getlength(ln)) + 10, lh + 20), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((0, 4), ln, font=fh, fill=NAVY + (255,))
        paste(card, lay, 90, ty + i * lh + (1 - a) * 24, a)
    # button
    a = ease((te - 0.25) / 0.30)
    bx0, by0, _, _ = BUTTON
    paste(card, G['button'], bx0 - 40, by0 - 40, a, 0.92 + 0.08 * a)
    if guides:
        card.alpha_composite(G['guides'])
    return np.asarray(card.convert('RGB'), dtype=np.float32) / 255.0


def grade_small(img):
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = a * np.array([1.035, 1.0, 0.94], np.float32)
    return np.clip(0.5 + (a - 0.5) * 1.05, 0, 1)


def render_frame(G, clip, plan, t, guides=False):
    S = plan['shots']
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
            img = mix(img, end_card(G, clip, plan, t, guides), t, T_END, XF_END)
    else:
        img = end_card(G, clip, plan, t, guides)

    # readability scrims under white type (fade with their text)
    def vis(t_in, t_out, fin=0.0, fout=0.12):
        if t < t_in or t > t_out:
            return 0.0
        a = 1.0 if fin == 0 else smooth((t - t_in) / fin)
        return a * smooth((t_out - t) / fout)

    a_hook = vis(-1, T_PAY + 0.02, 0, 0.14)
    a_pay = vis(T_PAY + 0.02, T_WIDE + 0.03, 0.16, 0.12)
    hook_y, pay_y = plan['text_y']['hook'], plan['text_y']['payoff']
    if a_hook > 0:
        img = img * (1 - (1 - scrim(hook_y, 230, 0.32)) * a_hook)
    if a_pay > 0:
        img = img * (1 - (1 - scrim(pay_y, 260, 0.32)) * a_pay)

    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

    # --- type ---
    if a_hook > 0:  # on screen from frame 0; tiny settle
        sc = 1.0 + 0.03 * (1 - ease(t / 0.35))
        L = G['hook']
        paste(out, L, 0, hook_y - L.size[1] / 2, a_hook, sc)
    if a_pay > 0:
        L = G['pay']
        top = pay_y - L.size[1] / 2 + (1 - ease((t - T_PAY) / 0.25)) * 26
        paste(out, L, 0, top, a_pay)
        hlL, (hx, hy) = G['pay_hl']
        k = ease((t - T_PAY - 0.20) / 0.22)       # "HERE" pops in on its own beat
        if k > 0:
            paste(out, hlL, hx, top + hy, a_pay * min(1, k * 1.6), 0.82 + 0.18 * k + 0.05 * np.sin(np.pi * k))
    a_pan = vis(T_WIDE + 0.06, T_END + 0.02, 0.22, 0.16)
    if a_pan > 0:
        P = G['panel']
        py = plan['text_y']['panel'] - P.size[1] / 2 + (1 - ease((t - T_WIDE - 0.06) / 0.3)) * 36
        paste(out, P, (W - P.size[0]) / 2, py, a_pan)
    return out.convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan'); ap.add_argument('out')
    ap.add_argument('--stills'); ap.add_argument('--music'); ap.add_argument('--music-offset', type=float, default=0)
    ap.add_argument('--guides', action='store_true')
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    src = plan['src'] if os.path.isabs(plan['src']) else os.path.join(os.path.dirname(os.path.abspath(a.plan)), plan['src'])
    clip = Clip(src)
    G = build_graphics(a.guides)
    if a.stills:
        for s in a.stills.split(','):
            t = float(s)
            p = f'{a.out}_{t:05.2f}.png'
            render_frame(G, clip, plan, t, a.guides).save(p); print(p)
        return
    tmp = a.out + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                            '-r', str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(N):
        enc.stdin.write(render_frame(G, clip, plan, i / FPS, a.guides).tobytes())
        if i % 30 == 0:
            print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); enc.wait()
    V = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-profile:v', 'high']
    if a.music:
        aud = ['-ss', str(a.music_offset), '-i', a.music]
        af = ['-af', f'apad,atrim=0:{DUR},afade=t=in:d=0.3,afade=t=out:st={DUR - 0.8}:d=0.8,volume=0.8']
    else:
        aud = ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
        af = ['-af', f'atrim=0:{DUR}']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp] + aud + ['-map', '0:v', '-map', '1:a'] + V +
                   ['-c:a', 'aac', '-b:a', '192k'] + af + ['-t', f'{DUR}', '-movflags', '+faststart', a.out], check=True)
    os.remove(tmp)
    print(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                          'stream=nb_read_frames:format=duration', '-of', 'compact', a.out], capture_output=True, text=True).stdout)


if __name__ == '__main__':
    main()
