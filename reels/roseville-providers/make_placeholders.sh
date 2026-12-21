#!/usr/bin/env bash
# Makes labelled 9:16 placeholder clips (footage/<KEY>.mp4) for every source in plan.json, so the
# template renders before the real footage exists. Swap each one for the real clip (same file name),
# or point "sources" in plan.json at the real files, then set each shot's "ss" to the right moment.
# Usage: ./make_placeholders.sh            (needs ffmpeg + python3)
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p footage
FONT="../../vexon-reel-editor/assets/fonts/Outfit.ttf"
python3 - <<'PY' | while IFS='|' read -r key desc; do
import json; p = json.load(open('plan.json'))
for k, v in p['sources'].items(): print(f"{k}|{p.get('source_notes', {}).get(k, '')}")
PY
  out="footage/$key.mp4"; [[ -f "$out" ]] && { echo "keep $out"; continue; }
  ffmpeg -nostdin -v error -y -f lavfi -i "gradients=s=1080x1920:d=15:r=30:c0=0x0d1f3c:c1=0x24406e:c2=0x0d1f3c:speed=0.02:type=radial" \
    -vf "drawtext=fontfile=$FONT:text='$key':fontsize=96:fontcolor=0xc8a45c:x=(w-tw)/2:y=760,\
drawtext=fontfile=$FONT:text='$desc':fontsize=40:fontcolor=white:x=(w-tw)/2:y=900,\
drawtext=fontfile=$FONT:text='PLACEHOLDER  %{pts\:hms}':fontsize=34:fontcolor=white@0.6:x=(w-tw)/2:y=980,\
drawgrid=w=108:h=192:t=1:c=white@0.08" \
    -c:v libx264 -preset veryfast -crf 28 -pix_fmt yuv420p "$out"
  echo "made $out"
done
