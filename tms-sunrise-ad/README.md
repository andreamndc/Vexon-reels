# TMS Sunrise: 7 s growth ad (Comprehensive Psychiatric Services)

**16:9 (1920×1080)** primary, 9:16 (1080×1920) also exported; 30 fps, **exactly 7.000 s**. Each comes as `_Sound` (original music) and `_Silent`. One renderer, one plan per talent, so A and B share script, timing, text and layout.

| Time | Beat | On-screen text |
|---|---|---|
| 0:00–0:01.6 | Hook: close-up, eyes closed facing the sun, push-in | Non-Drug Depression Treatment |
| 0:01.6–0:02.8 | Payoff: eyes open, genuine smile | Better days start **HERE**. |
| 0:02.8–0:05 | Benefit (lengthened to 2.2 s): wider shot, sun bloom, white panel | Drug-free, FDA-cleared TMS therapy for depression. / Covered by most insurances. |
| 0:05–0:07 | End card: #FED2D2→#FFF8B2 gradient, arched photo (talent right), navy button | See if TMS Therapy is right for you. / psych-doctor.com |

```bash
./build_all.sh                      # rebuilds every Version A export (music, 16:9, 9:16, no-text)
python3 music.py build/music.wav
python3 render.py plans/woman.json deliverables/TMS_Sunrise_A_Woman --aspect 16x9 --music build/music.wav   # -> _16x9_7s_Sound / _Silent
python3 render.py plans/woman.json build/s --aspect 16x9 --stills 1,2.8,4.3,6.5 --guides   # spot checks with logo-slot guides
```

- Footage is licensed Shutterstock and is not committed. Put it in `footage/`.
- **Logos:** the client places the official Comprehensive and NeuroStar logos in the empty top band of the end card. In 16:9 the slots are x 150–530 and 590–970, y 120–260. In 9:16 they are x 90–500 and 580–990, y 300–470. Run with `--guides` to see them.
- **Audio:** two original 7 s cues, no samples: `music.py` (piano and pad) and `music_guitar.py` (fingerpicked acoustic guitar with a light shaker). Exports are `_Sound_Piano`, `_Sound_Guitar` and `_Silent`, and the MP3s are in `deliverables/`.
- **No-text version:** `--clean` renders the picture with no on-screen text, white panel, button or text shading. The end card keeps only the gradient and the arched photo.
- **Font:** Poppins (OFL, `fonts/`).
