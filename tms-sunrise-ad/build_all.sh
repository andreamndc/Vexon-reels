#!/usr/bin/env bash
# Rebuild every Version A deliverable: 16:9 + 9:16 with text, 16:9 without text; Piano / Guitar / Silent audio.
# Usage: ./build_all.sh [plan=plans/woman.json] [prefix=deliverables/TMS_Sunrise_A_Woman]
set -euo pipefail
cd "$(dirname "$0")"
PLAN="${1:-plans/woman.json}"; PRE="${2:-deliverables/TMS_Sunrise_A_Woman}"
mkdir -p build deliverables
python3 music_sunrise.py build/music_sunrise.wav
run() { python3 render.py "$PLAN" "$PRE" --music build/music_sunrise.wav "$@" | grep -v '^frame' || true; }
run --aspect 16x9
run --aspect 9x16
run --aspect 16x9 --clean
for v in 16x9_7s 9x16_7s 16x9_7s_NoText; do
  mv -f "${PRE}_${v}_Sound.mp4" "${PRE}_${v}_Sound_Cinematic.mp4"
done
ffmpeg -v error -y -i build/music_sunrise.wav -c:a libmp3lame -b:a 256k deliverables/music_cinematic_7s.mp3
for f in "${PRE}"_*.mp4; do echo "$f $(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,nb_read_frames:format=duration -of csv=p=0 "$f" | tr '\n' ' ')"; done
