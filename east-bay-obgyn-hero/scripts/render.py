import sys; sys.path.insert(0, __file__.rsplit("/",1)[0])
import subprocess, os
from common import *
W = sys.argv[1]; os.makedirs(f"{W}/shots", exist_ok=True)
FPS = 30
n = len(SHOTS)
files = []
for i,(name,f,ss,cy) in enumerate(SHOTS):
    # first shot is rendered with extra length: its first XF seconds become the loop tail
    show = SHOW + (XF if i == 0 else 0)
    need = show*SPEED + 0.1
    zoom_from, zoom_to = (1.0, 1.06) if i % 2 == 0 else (1.06, 1.0)   # alternate push-in / pull-out
    z = f"({zoom_from}+({zoom_to}-{zoom_from})*t/{show})"
    vf = (f"setpts=(PTS-STARTPTS)/{SPEED},fps={FPS},{crop(cy)},{GRADE},{GLOW},"
          f"scale=w='trunc(1920*{z}/2)*2':h='trunc(1080*{z}/2)*2':eval=frame:flags=bicubic,"
          f"crop=1920:1080:(iw-1920)/2:(ih-1080)/2,setsar=1,format=yuv420p")
    out = f"{W}/shots/{i:02d}_{name}.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(ss),"-t",f"{need:.3f}","-i",src(f),"-an",
                    "-filter_complex",vf,"-frames:v",str(round(show*FPS)),"-c:v","libx264","-crf","12","-preset","fast",out],check=True)
    print("rendered", out, flush=True)
