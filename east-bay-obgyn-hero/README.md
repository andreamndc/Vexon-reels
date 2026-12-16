# East Bay OBGYN: website hero video (v1)

A silent, seamlessly looping 16:9 b-roll hero, 24.2 s long.

| File | Use |
|---|---|
| `EastBayOBGYN_Hero_1920x1080.mp4` | Main file for desktop (H.264, about 9 MB) |
| `EastBayOBGYN_Hero_1920x1080.webm` | Smaller VP9 alternative for modern browsers |
| `EastBayOBGYN_Hero_1280x720_mobile.mp4` | Lighter version for phones |
| `EastBayOBGYN_Hero_poster.jpg` | First frame, shown while the video loads |

## Shot order
1. Doctor walking past the "east bay obgyn" logo wall
2. Close-up of the embroidered logo on the lab coat
3. Walking up to Exam Room 1
4. Entering and greeting the patient
5. Consult with the anatomy model
6. At the desk, facing the camera
7. At the desk, wide shot with the window
8. Consult: doctor smiling with the patient
9. Walking down the bright hallway, which loops back to shot 1

## Treatment
- Every shot is cropped from vertical phone footage to a 16:9 frame.
- Gentle 0.8× slow motion.
- Each shot alternates between a slow push-in and a slow pull-out.
- Shots join with 0.8 s dissolves.
- Grade: brighter, slightly lower contrast and saturation, warm highlights, a lifted black point and a soft highlight glow, for an airy, clean-clinic look.

## Embed
```html
<video autoplay muted loop playsinline preload="auto" poster="EastBayOBGYN_Hero_poster.jpg">
  <source src="EastBayOBGYN_Hero_1920x1080.webm" type="video/webm">
  <source src="EastBayOBGYN_Hero_1920x1080.mp4" type="video/mp4">
</video>
```

## Re-render
`scripts/plan.py` holds the shot list: clip, start time and vertical crop position. Put the original clips in `footage/`, then run:
```bash
python3 scripts/render.py WORKDIR && python3 scripts/assemble.py WORKDIR master.mp4
```
