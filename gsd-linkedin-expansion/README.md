
## Map-only cuts
- `gsd-expansion-map-only.gif`: 16:9, 6.2 s loop. Built with `MAP_ONLY=1 node render.js frames 20`
- `gsd-expansion-map-only-4x5.gif`: 1080×1350 (4:5), 6.2 s loop. Built with:
  `W=1080 H=1350 VB=-18,-30,456,570 FADE=402,60 UTLABEL=above MAP_ONLY=1 node render.js frames 20`

## Versions with sound (16:9, 1920×1080 MP4, 30 fps)
- `gsd-local-expertise-bigger-vision-16x9-sound.mp4`: full post, 8.0 s
- `gsd-expansion-map-only-16x9-sound.mp4`: map only, 6.2 s

Every sound is synthesized in `source/sfx.py`; there are no third-party samples. The sounds are a soft swell and a pop with a chime when California appears, a whoosh along each line with a rising chime (A major arpeggio) on each landing, a shimmer on the network pulse, and a warm resolving chord under the message with a chime on the logo. Loudness is about −14 LUFS with a −1.9 dBFS peak.
```bash
DSF=1.6 node render.js frames 30            # add MAP_ONLY=1 for the map cut
python3 sfx.py full out.wav                 # or: map
ffmpeg -framerate 30 -i frames/f%04d.png -i out.wav -c:v libx264 -pix_fmt yuv420p -crf 17 -c:a aac -b:a 192k -shortest out.mp4
```
