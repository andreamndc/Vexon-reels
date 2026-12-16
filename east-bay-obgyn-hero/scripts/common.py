import glob, sys
sys.path.insert(0, __file__.rsplit('/',1)[0])
from plan import *
def src(prefix): return glob.glob(f"{U}/{prefix}*.mov")[0]
def crop(cy):
    # displayed frame is 1080x1920; take a 1080x608 16:9 band centred on cy
    y = int(round(min(max(cy*1920 - 304, 0), 1920-608)))
    return f"crop=1080:608:0:{y},scale=1920:1080:flags=lanczos,unsharp=5:5:0.5:5:5:0.0"
# bright, airy, warm "clean clinic" look
GRADE = ("eq=brightness=0.035:contrast=0.94:saturation=0.90:gamma=1.10,"
         "colorbalance=rs=-0.02:bs=0.03:rm=0.03:bm=-0.02:rh=0.03:gh=0.01:bh=-0.03,"
         "curves=master='0/0.025 0.5/0.55 1/0.98'")
GLOW = "split[a][b];[b]gblur=sigma=18,eq=brightness=0.02[g];[a][g]blend=all_mode=screen:all_opacity=0.12"
