"""St. George 'whole family' reel - SLOT TEMPLATE, 9:16, 25.0 s.

Every shot is an empty, labelled slot (section, slot number, suggested footage, on-screen text, time range)
for the editor to lay their own footage over. Cuts sit on the strongest kick hits of the TikTok sound
@alec_koff_music/video/7700347396345089301 (~114 BPM, bar = 2.104 s; kicks per bar at +0.68, +1.33, +2.10 s;
the track lifts at 15.4 s). The export is silent - add the sound in-app starting at 0:00.

Usage: python3 render.py <out.mp4> [--stills t1,t2,...]"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, TOTAL = 1080, 1920, 30, 25.0
OUT = sys.argv[1]
STILLS = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')] if '--stills' in sys.argv else None
SERIF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'grand-opening', 'fonts', 'Cinzel-VariableFont.ttf')

SECTIONS = [  # (name, on-screen text, colour, [(t1, suggested footage), ...]) - each slot ends at t1
    ('1  HOOK', 'Looking for a dermatologist in St. George?', (196, 120, 58),
     [(2.80, 'Exterior clinic shot'), (4.90, 'Welcoming clinic entrance')]),
    ('2  LOCATION', 'Your local dermatology team is here for you.', (46, 125, 140),
     [(6.33, 'Clinic interior'), (7.64, 'Reception'), (9.11, 'Facility b-roll')]),
    ('3  WHOLE FAMILY', 'Dermatology for the WHOLE family.', (70, 92, 170),
     [(11.22, 'Dr. Brooks'), (13.32, 'Trent, FNP-C'), (15.41, 'Provider / clinical b-roll')]),
    ('4  AVAILABILITY', 'Excellent appointment availability!', (122, 76, 150),
     [(16.85, 'Provider with patient'), (18.18, 'Treatment room b-roll'), (19.63, 'Provider with patient'),
      (21.73, 'Team footage')]),
    ('5  CLOSING', 'Convenient dermatology care, close to home.', (52, 130, 84),
     [(TOTAL, 'Team shot / smiling provider')]),
]
SLOTS, t0, n = [], 0.0, 1
for name, text, col, items in SECTIONS:
    for t1, what in items:
        SLOTS.append(dict(n=n, t0=t0, t1=t1, sec=name, text=text, col=col, what=what)); t0, n = t1, n + 1

_f = {}
def font(size):
    if size not in _f:
        _f[size] = ImageFont.truetype(SERIF, size); _f[size].set_variation_by_name('Bold')
    return _f[size]

def wrap(d, txt, size, maxw):
    lines, cur = [], ''
    for w in txt.split():
        if d.textlength((cur + ' ' + w).strip(), font=font(size)) > maxw and cur: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return lines + [cur]

_cache = {}
def slate(s):
    if s['n'] in _cache: return _cache[s['n']]
    c = s['col']; dark = tuple(int(v * 0.22) + 12 for v in c)
    img = Image.new('RGB', (W, H), dark); d = ImageDraw.Draw(img)
    for x in range(-H, W, 90): d.line((x, H, x + H, 0), fill=tuple(int(v * 0.30) + 14 for v in c), width=28)
    d.rectangle((40, 40, W - 41, H - 41), outline=c, width=8)
    d.rectangle((40, 40, W - 41, 190), fill=c)
    d.text((W / 2, 115), s['sec'], font=font(64), anchor='mm', fill=(255, 255, 255))
    d.text((W / 2, 700), f'SLOT {s["n"]}', font=font(170), anchor='mm', fill=(255, 255, 255))
    y = 860
    for line in wrap(d, s['what'].upper(), 64, W - 160):
        d.text((W / 2, y), line, font=font(64), anchor='mm', fill=tuple((v + 255 * 2) // 3 for v in c)); y += 80
    d.text((W / 2, y + 60), f'{s["t0"]:.2f} s  -  {s["t1"]:.2f} s', font=font(58), anchor='mm', fill=(235, 235, 235))
    d.text((W / 2, y + 135), f'{s["t1"] - s["t0"]:.2f} s', font=font(46), anchor='mm', fill=(170, 170, 180))
    y = 1500
    d.text((W / 2, y), 'TEXT FOR THIS SECTION', font=font(34), anchor='mm', fill=(170, 170, 180)); y += 70
    for line in wrap(d, f'"{s["text"]}"', 50, W - 180):
        d.text((W / 2, y), line, font=font(50), anchor='mm', fill=(255, 255, 255)); y += 66
    _cache[s['n']] = img
    return img

def picture(t):
    return slate(next((s for s in SLOTS if s['t0'] <= t < s['t1']), SLOTS[-1]))

if __name__ == '__main__':
    if STILLS:
        for t in STILLS: picture(t).save(f'{OUT}_{t:05.2f}.png')
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
                          '-shortest', '-t', str(TOTAL), '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for f in range(int(round(TOTAL * FPS))): p.stdin.write(picture(f / FPS).tobytes())
    p.stdin.close(); p.wait()
    for s in SLOTS: print(f"| {s['n']} | {s['sec'][3:].title()} | {s['t0']:.2f} – {s['t1']:.2f} | {s['t1']-s['t0']:.2f} s | {s['what']} |")
