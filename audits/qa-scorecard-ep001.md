# QA Scorecard — ep-001 "The Paper Crane Runaway"

Full-motion QA performed on the **encoded MP4** (`renders/ep-001/final/ep-001-paper-crane.mp4`):
frames extracted from the encode at f5/60/180/240/330/360/420/470/510/550/590, contact sheet,
freeze/black scan (every 15th frame, mean-diff), and decoded-audio RMS checks at cue windows.

## Technical verification
- 1080×1920, 30 fps, 600 frames, **20.00 s** (ffmpeg metadata) ✓
- H.264 High, CRF 16 (~4.9 Mb/s video) + AAC-LC 48 kHz 192 kb/s, faststart ✓
- No black or frozen frames in scan ✓
- Audio cues present in decoded MP4 audio at splash (11.7 s), whoa (11.9–13 s),
  catch (14.4 s), laugh (15.6 s), boop (18.3 s) ✓

## Scores (skill rubric, 100 pts; pass ≥ 90, zero critical failures)
| Category | Score | Notes |
|---|---|---|
| Story / staging | 12 / 15 | Silent pantomime beats all legible (stir → flutter → chase/duck → slip → leap/catch → laugh → boop → grin). Sunflower dominates right edge f490–510. |
| Character | 13 / 20 | Consistent silhouette, palette, almond eyes w/ iris, hair buns + scalloped hairline. Hands still chunky; bib/strap patches read blocky in the f60 close-up. |
| Acting / motion | 19 / 25 | Slip-splash-whoa (f360) and leap-catch (f420) read strongly; duck, laugh, nose-pat, final grin all land. Body on twos, face on ones. |
| Camera / 2.5D depth | 12 / 15 | Real metre scene, four distinct shots, parallax + occlusions (pergola, pots, parapet). Shot 4 push-in crops the second-crane beat. |
| Environment / lighting | 7 / 10 | Cohesive morning-after-rain palette, wet tiles, puddle sparkle, fogged city. Slight sky banding (52-row gradient); city blocks are flat. |
| Sound / finishing | 8 / 10 | Every cue synced to its frame; music bed + foley verified in encode. All timbres are synthetic (no recorded foley/voice). |
| Technical export | 5 / 5 | Exact spec, deterministic re-render via `scripts/render_and_encode.sh`. |
| **Total** | **76 / 100** | **Target ≥90 not met; zero critical failures.** |

## Known limitations (honest)
1. Custom low-poly cel renderer (Pillow polygon backend) instead of Remotion/Three —
   sandbox has no Chromium; rationale in `audits/implementation-audit-ep001.md`.
2. No ink-outline pass; shading is banded Lambert only.
3. Face drawn on a 52%-turned cheat plane — features slide slightly in pure profile.
4. Torso bib/straps and hands are the weakest character elements in close-up.
5. Second tiny crane's wake (f540+) is small and partially cropped by the final push-in;
   catches the eye mainly around f545–565.
6. "Whoa" is a synthesized gliss, not a voice performance. No dialogue (by design).
7. Character turnaround SVGs (`characters/nia/art/`) not yet produced.

## Backlog (ranked by score impact)
1. Outline pass + bib/hands refinement on the torso/hand meshes (Character +5–7).
2. Slightly wider shot-4 final framing so both cranes share the last beat (Story/Camera +2–3).
3. Sky gradient dithering to remove banding (Environment +1).
4. Recorded foley layer under the synth bed (Sound +1).
5. Turnaround SVG sheet for the character contract.
