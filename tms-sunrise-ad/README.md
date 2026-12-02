# TMS Sunrise: 7 s growth ad (Comprehensive Psychiatric Services)

Vertical 9:16, 1080×1920, 30 fps, **exactly 7.000 s**. One renderer, one plan per talent, so A and B share script, timing, text and layout.

| Time | Beat | On-screen text |
|---|---|---|
| 0:00–0:02 | Hook: close-up, eyes closed facing the sun, push-in | Non-Drug Depression Treatment |
| 0:02–0:03.5 | Payoff: eyes open, genuine smile | Better days start **HERE**. |
| 0:03.5–0:05 | Benefit: wider shot, sun bloom, white panel | Drug-free, FDA-cleared TMS therapy for depression. / Covered by most insurances. |
| 0:05–0:07 | End card: #FED2D2→#FFF8B2 gradient, arched photo (talent right), navy button | See if TMS Therapy is right for you. / psych-doctor.com |

```bash
python3 render.py plans/woman.json deliverables/TMS_Sunrise_A_Woman_7s.mp4
python3 render.py plans/woman.json build/s --stills 1,2.8,4.3,6.5 --guides   # spot checks with logo-slot guides
```

- Footage is licensed Shutterstock and is not committed. Put it in `footage/`.
- **Logos:** the client places the official Comprehensive and NeuroStar logos in the empty top band of the end card. The slots are x 90–500 and 580–990, y 300–470 (run with `--guides` to see them).
- **Audio:** exported with a silent track. Use `--music file.wav` to add a licensed track.
- **Font:** Poppins (OFL, `fonts/`).
