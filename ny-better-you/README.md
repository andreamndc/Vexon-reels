# CPS: "New Year, Better You" (16:9, exactly 8.000 s)

1920×1080, 30 fps. Each scene's length is paced to its copy: hook 1.5 s, headline 2.6 s, brand 1.9 s, end card 2.0 s. Styled after the static display ad: navy gradient, gold #F2C14E, Poppins, outlined "2027", four-point sparkles, and the gold pill CTA.

| Time | Picture | On-screen text |
|---|---|---|
| 0:00–0:01.5 | Silhouette at the window at dusk. Real fireworks are keyed into the sky only. Outlined gold "2026" flips to "2027" with a sparkle burst. | NEW YEAR, BETTER YOU |
| 0:01.5–0:04.1 | Close-up: she turns to camera and smiles. "2027" drifts behind the copy. | Start the new year / with care centered / around ***you.*** (built line by line) |
| 0:04.1–0:06 | Journal detail with a night-lamp grade. The CPS logo circle slides in. | California's Top Psychiatric Practice · Personalized psychiatric care across California. |
| 0:06–0:08 | Navy end card with a softly blurred framed shot. Sparkles twinkle and the pill pops and holds. There is no confetti. | Book your appointment · psych-doctor.com |

```bash
CUE_DUR=8 CUE_TURN=1.5 CUE_BEN=2.45 CUE_MID=4.1 CUE_END=6.0 CUE_FLIP=0.92 python3 music_cue.py build/music_ny.wav
python3 render_ny.py deliverables/CPS_NewYear_BetterYou --music build/music_ny.wav   # -> _16x9_8s_Sound / _Silent
python3 render_ny.py build/s --stills 1,1.6,3.8,5.6,7.6
```

- **Footage:** licensed Shutterstock clips, not committed (`footage/`): 1098930225 (window), 4234618945 (fireworks), 1022364673 (close-up), 1099749393 (journal). 34990951 (mug) is unused.
- **Logo:** not in the video; the client places the official CPS logo themselves. The slot is a 128×128 px circle with its top-left corner at **x 1080, y 250**, on screen from **0:04.1 to the end** (journal shot and end card), immediately left of "California's Top Psychiatric Practice". Set `SHOW_LOGO = True` in `render_ny.py` to burn in `assets/cps_logo_from_ad.png` instead.
- **Music:** `music_cue.py` is the same original cinematic cue as the TMS ad, re-timed to this edit, with bells on the 6→7 flip.
