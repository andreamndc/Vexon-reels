import sys; sys.path.insert(0, __file__.rsplit("/",1)[0])
import subprocess, glob
from common import *
W, out = sys.argv[1], sys.argv[2]
shots = sorted(glob.glob(f"{W}/shots/*.mp4"))
inputs, f = [], []
for s in shots: inputs += ["-i", s]
# shot 0 split into body (after XF) and head (first XF s, played last so the loop is seamless)
f.append(f"[0:v]split[h0][b0];[b0]trim=start={XF},setpts=PTS-STARTPTS[s0];[h0]trim=end={XF},setpts=PTS-STARTPTS[tail]")
labels = ["s0"] + [f"{i}:v" for i in range(1, len(shots))] + ["tail"]
lens = [SHOW]*len(shots) + [XF]
cur, t = labels[0], lens[0]
for k in range(1, len(labels)):
    off = t - XF
    nxt = f"x{k}"
    f.append(f"[{cur}][{labels[k]}]xfade=transition=fade:duration={XF}:offset={off:.4f}[{nxt}]")
    cur, t = nxt, off + lens[k]
f.append(f"[{cur}]format=yuv420p[v]")
print("duration", t)
subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*inputs,"-filter_complex",";".join(f),"-map","[v]","-an",
                "-c:v","libx264","-crf","12","-preset","slow",out],check=True)
