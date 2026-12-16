import sys; sys.path.insert(0, __file__.rsplit("/",1)[0])
import subprocess, sys
from common import *
out = sys.argv[1]
for i,(name,f,ss,cy) in enumerate(SHOTS):
    t = ss + 1.2
    for tag, vf in (("raw", crop(cy)), ("graded", crop(cy)+","+GRADE+","+GLOW)):
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(t),"-i",src(f),"-filter_complex",vf,"-frames:v","1",f"{out}/{i:02d}_{name}_{tag}.jpg"],check=True)
