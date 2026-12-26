# QA — ep-001 "The Paper Crane Runaway" — full 3D version

Version: `renders/ep-001/final/ep-001-paper-crane-3d.mp4` (third render-style adaptation
of ep-001; identical master timeline, captions, cameras and soundtrack to the 2.5D
original and the flat 2D version — see `src/animation.py`, `src/audio.py`).

## Technical verification (on the encoded MP4)

- Duration: **20.00 s** exactly; 600 frames @ 30 fps (deterministic master clock).
- Video: H.264 High, yuv420p, **1080x1920**, 4676 kb/s (CRF 16), faststart.
- Audio: AAC-LC mono 48 kHz, 187 kb/s. Decoded-audio check: 20.00 s, peak 0.890,
  RMS 0.1280 — identical to the shared master soundtrack.
- Freeze/black scan (`freezedetect` −60 dB/d=1.5, `blackdetect`): **no frozen or
  black segments** — full motion throughout.
- Render: `src/render_3d.py` — custom smooth-shaded software 3D renderer (numpy +
  Numba JIT rasterizer, perspective-correct interpolation, per-pixel Lambert +
  Blinn-Phong, hemisphere ambient, exponential fog, procedural sky/sun, tile /
  window / seed procedural materials, blob shadows), 2x supersampling downscaled
  to 1080x1920. Numba kernel validated against the reference Python rasterizer
  (pixel-identical on most QA frames; ≤0.4% pixels differ by ≤7 levels on one
  parapet band, 16 edge pixels on one close-up).
- QA frames extracted from the encoded MP4 (f10/60 flap, f240 duck, f365 slip +
  splash, f432 catch, f490 laugh/sunflower, f555 nose-boop, f590 title) plus the
  contact sheet: all story beats present and readable.

## Scorecard (rubric 100, pass ≥90, zero critical failures)

| Category | Score | Notes |
|---|---|---|
| Story | 13/15 | Same authored beats/captions; hook, chase, slip, catch, payoff all read in 3D |
| Character | 14/20 | One consistent 3D Nia (volume rig, scrunchie buns, apron); face/expressions read; fingers chunky, chin/neck foreshortens oddly when head throws back (f60) |
| Acting | 19/25 | Shared pose-to-pose timeline; gaze/head tracking to crane preserved |
| Camera & depth | 13/15 | True 3D: real parallax/occlusion (pergola posts, hanging planter, trellis), depth fog layers |
| Environment | 8/10 | Rooftop garden, greenhouse, city layers, sunflower; roof slab coarse in close-ups, clouds blobby, floor tile pattern mostly lost at distance |
| Sound | 8/10 | Shared deterministic soundtrack, action-synced (flap, splash, whoa gliss, catch snap, boops) |
| Technical | 5/5 | Exact spec/duration, deterministic, no freeze/black |
| **Total** | **80/100** | **Zero critical failures** |

## Honest limitations

- Custom in-house renderer (not Blender): no soft shadows (blob shadows only),
  no true reflections, simplified materials; the terrace floor's tile/wet shader
  is largely superseded at most angles by the underlying ground plane.
- Stylized low-poly-adjacent character: chunky fingers, mint scrunchie bands
  read broad, chin/neck blob in extreme head-back frames.
- Below the ≥90 production bar for the same systemic reasons as the 2.5D/2D
  versions (renderer maturity, synthetic-only sound); improved over the 2.5D
  original (76/100) on camera/depth solidity.
