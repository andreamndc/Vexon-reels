# St. George Grand Opening promo reel

9:16, **22.0 s**, cut on the beat of the TikTok sound @cfab.com/video/7680984290540211489
(~130 BPM, beat 0.461 s; cuts every 2 beats from 2.17 s, bass drop 9.55 s, music resolves ~20.5 s).
The song is copyrighted and is **not** in the file: the export has a silent track, so add the sound in-app at 0:00.

- `out/StGeorge_GrandOpening_v7_clean.mp4`: no text
- `out/StGeorge_GrandOpening_v7_text.mp4`: with event text. Text never sits over a slot, so footage dropped into a slot won't cover it.

## Empty slots (lay your footage over these)

| Slot | Time (s) | Length | Content |
|---|---|---|---|
| 1 | 3.09 – 4.01 | 0.92 s | Clinic b-roll |
| 2 | 4.01 – 4.93 | 0.92 s | Clinic b-roll |
| 3 | 4.93 – 5.86 | 0.92 s | Doctor + patient |
| 4 | 15.08 – 16.00 | 0.92 s | Doctor + patient |
| 5 | 16.00 – 16.92 | 0.92 s | Clinic b-roll |

## Shot list

| Time (s) | Shot | Text (text version) |
|---|---|---|
| 0 – 2.17 | Exterior (v2: ribbon removed) | YOU'RE INVITED / Grand Opening / ST. GEORGE |
| 2.17 – 3.09 | Window sign | (same) |
| 3.09 – 5.86 | Slots 1–3 | none |
| 5.86 – 6.78 | Dr. Brooks with a young patient | THURSDAY / JANUARY 7 / 11 AM – 4 PM |
| 6.78 – 9.55 | Provider card (2.77 s): Dr. Daren Brooks on top, then Trent Kenworthy, FNP-C | names |
| 9.55 – 11.39 | Bass drop: Dr. Brooks at the kids' table, reception | FREE SKIN CHECKS |
| 11.39 – 14.16 | Chamber showcase photo, chamber lunch, table | RIBBON CUTTING AT 12 PM, with the St. George Area Chamber of Commerce |
| 14.16 – 15.08 | 2×2 grid popping on 8th notes | none |
| 15.08 – 16.92 | Slots 4–5 | none |
| 16.92 – 17.84 | Dr. Brooks with patient | PRIZES & RAFFLES / MOCKTAILS & BITES |
| 17.84 – 19.69 | Exterior, quick hits | RSVP BY MONDAY, JAN. 4 / 435.680.3376 |
| 19.69 – 22.0 | Navy end card (space for the logo) | Grand Opening, date, ribbon cutting, address, RSVP |

Render: `python3 render.py <media_dir> out/StGeorge_GrandOpening_vN` (see the docstring for the media files).

v3: all zoom-ins, zoom-outs, drifts and zoom kicks on cuts removed: every shot holds a static frame.
v4: Dr. Brooks headshot replaced with the supplied full-res photo (assets/brooks_headshot.jpg; put it in the media dir).
v5: provider card order swapped - Dr. Brooks on top (slides in first), Trent below.
v6: provider card on screen 1.84 s (7.70-9.55, was 0.92 s); it replaces the exam-room shot, so nothing else moves.
v7: provider card on screen 2.77 s (6.78-9.55); the hallway photo after the kids shot was removed to make room.
