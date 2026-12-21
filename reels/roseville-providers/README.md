# Golden State Dermatology · Roseville providers reel (template)

A 35-second, 9:16 reel featuring Dr. Josephine Hai, MD, and Alex, PA-C. It's cut to **"Luxurious" by TATANX**,
the sound on the reference TikTok.

- `plan.json` is the whole edit. Every cut, text line and graphic is set there.
- `storyboard.png` is the storyboard.
- `footage/` holds labelled placeholder clips until the real footage is in.

## Music sync
| | |
|---|---|
| Tempo | **96 BPM**, measured from the track (steady, no drift) |
| 1 beat | 0.625 s |
| 1 bar | 2.5 s |
| Reel length | 14 bars = **35.0 s** |
| First downbeat in the song | **0.55 s** |

The reel is exported **silent**. In TikTok/Instagram, add "Luxurious" and trim its start to **0.55 s**, so the
song's first downbeat lands on frame 1. Every cut, flash and text slam then lands on a beat. If a
business account can't use the track, choose any ~96 BPM track from the Commercial Music Library and
start it on a downbeat.

## Beat map (brief → bars)
Each scene is snapped to the nearest bar line, so scene changes always fall on a downbeat.

| Scene | Brief | Template | Bars | Shots (source key) |
|---|---|---|---|---|
| 1. Hook | 0–4 s | **0–5 s** | 2 | EXTERIOR (1 bar) → *whip* WALK (2 beats) → QUICK (2 beats). "Looking for / expert / dermatology care / in Roseville?" slams in on beats 1-2-3-4. |
| 2. Providers | 4–12 s | **5–12.5 s** | 3 | *flash* HAI_EXAM → *whip* HAI_CHART → *whip* ALEX_CONSULT, one bar each. The headline holds all 3 bars. The name tags "Dr. Josephine Hai · MD" and "Alex · PA-C" slide in on beat 2. |
| 3. Comprehensive care | 12–23 s | **12.5–22.5 s** | 4 | *flash* SKIN_EXAM → *zoom punch* DERMATOSCOPE (0.8x, "DERMOSCOPY" brackets). Then 4 half-bar cuts, each with a gold service label: Medical dermatology / Skin cancer evaluations / Diagnosis & treatment / Personalized treatment plans. |
| 4. Availability + CTA | 23–35 s | **22.5–35 s** | 5 | *flash* SMILES → *whip* CLINIC_WIDE (availability line, 2 bars) → *zoom punch* TEAM (CTA, 2 bars, 0.8x) → navy end slot with logo + booking info (1 bar). |

Brand: navy `#0d1f3c` and gold `#c8a45c`. Cinzel and Outfit (OFL) stand in for Trajan Pro and TT Chocolates. To use
the licensed fonts, drop the `.ttf`/`.otf` files into `vexon-reel-editor/assets/fonts/` and change
`title_font`/`subtitle_font`. Change the hex values in `brand_colors` if the brand sheet gives exact ones.

## Using the template
1. Make placeholders (already done; rerun if `footage/` is empty):
   ```bash
   ./make_placeholders.sh
   ```
2. Drop in real clips. Either save each one as `footage/<KEY>.mp4` (replacing the placeholder), or point
   `sources` at the real files. `source_notes` says what each key should show. Then set each shot's
   `ss` (start second) to the right moment, and `cx`/`cy` to reframe horizontal footage.
3. Fill in the open items in `plan.json`:
   - the end slot's `[booking link or phone]`;
   - the logo: add `assets/logo.png`, or leave it out and add the logo in-app;
   - the DERMOSCOPY bracket `box`. Read its coordinates off `grid_frame.sh` once the close-up is in.
4. Storyboard, spot-check, render, finalize:
   ```bash
   python3 ../../vexon-reel-editor/scripts/storyboard.py plan.json storyboard.png
   ```
   ```bash
   python3 ../../vexon-reel-editor/scripts/render_reel.py plan.json out/s --stills 3.0,8.0,19.0,30.0
   ```
   ```bash
   python3 ../../vexon-reel-editor/scripts/render_reel.py plan.json out/render.mp4
   ```
   ```bash
   ../../vexon-reel-editor/scripts/finalize.sh out/render.mp4 out/GSD_Roseville_Providers.mp4
   ```

## Copy (verbatim from the brief)
- "Looking for expert dermatology care in Roseville?"
- "Experienced providers. Personalized care."
- "Comprehensive care for your skin."
- "Expert dermatology care with excellent appointment availability." The brief's comma before "with" was dropped.
- "Now scheduling at Golden State Dermatology in Roseville."

## Renderer additions for this reel
These live in `vexon-reel-editor/scripts/render_reel.py` and are all optional, so older plans render unchanged.
- `lower`: provider name tag (a gold bar, the name in the title font and credentials in gold).
- `label`: a centred gold chip with navy text, used for the services run.
- End slot `end_lines` + `logo`: booking text and an optional logo image on the solid end slot.
- `look.shake`: scales the shake/RGB-split on cuts. This reel uses 0.35, calmer than VEXON's, to suit a medical brand.
