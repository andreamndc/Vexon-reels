#!/usr/bin/env bash
# Rebuild every Version A deliverable: 16:9 + 9:16 with text, 16:9 without text; Piano / Guitar / Silent audio.
# Usage: ./build_all.sh [plan=plans/woman.json] [prefix=deliverables/TMS_Sunrise_A_Woman]
set -euo pipefail
cd "$(dirname "$0")"
PLAN="${1:-plans/woman.json}"; PRE="${2:-deliverables/TMS_Sunrise_A_Woman}"
mkdir -p build deliverables
python3 music.py build/music.wav
python3 music_guitar.py build/music_guitar.wav
run() { python3 render.py "$PLAN" "$PRE" --music build/music.wav "$@" | grep -v '^frame' || true; }
run --aspect 16x9
run --aspect 9x16
run --aspect 16x9 --clean
for v in 16x9_7s 9x16_7s 16x9_7s_NoText; do
  mv -f "${PRE}_${v}_Sound.mp4" "${PRE}_${v}_Sound_Piano.mp4"
  ffmpeg -v error -y -i "${PRE}_${v}_Silent.mp4" -i build/music_guitar.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k \
    -af "volume=1.5dB,alimiter=limit=0.89,apad,atrim=0:7" -t 7 -movflags +faststart "${PRE}_${v}_Sound_Guitar.mp4"
done
ffmpeg -v error -y -i build/music.wav -c:a libmp3lame -b:a 256k deliverables/music_piano_7s.mp3
ffmpeg -v error -y -i build/music_guitar.wav -c:a libmp3lame -b:a 256k deliverables/music_guitar_7s.mp3
for f in "${PRE}"_*.mp4; do echo "$f $(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,nb_read_frames:format=duration -of csv=p=0 "$f" | tr '\n' ' ')"; done
