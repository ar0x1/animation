# ep-002 "Storm Warden" — production audit

Built with the `anime-shorts-production` skill (installed at
`.agents/skills/anime-shorts-production`), following ep-001's proven
pipeline. All art code-authored in Pillow; no image/video generation
models; deterministic pure-function-of-frame timeline (600 frames);
original synthesized audio only.

## Source files
- `src/battle_timeline.py` — choreography: Hermite root/air/hip/lean
  paths, world-space `step_track` feet/hands for both fighters, star
  charge, orb flights, rain intensity, lightning flashes, authored
  camera jolts, 3-shot camera keys, and the shared `EVENT_LIST`
  (drives picture FX *and* audio cues so they cannot drift).
- `src/battle_character.py` — Mira (battle variant) and Storm Warden
  rigs reusing `character.Head` (ellipsoid, surface-attached clipped
  features), IK limbs, warden helm/crest/pauldrons/cape/core-gem,
  energy blade (length/glow from timeline functions).
- `src/battle_renderer.py` — storm arena layers + effects: afterimage
  ghosts from state history, speed lines, orb trails/deflect bursts,
  slash crescents, ground wave, shield dome (RGBA overlay), cracks,
  rain, lightning bolts/flash wash, clash shockwave.
- `src/battle_audio.py` — 140 BPM Am–F–C–G synth score, rain bed from
  `rain_intensity`, thunder at LIGHTNING frames, EVENT_LIST foley.
- `src/render_battle.py` — silent pass (`macro_block_size=8` for exact
  1080 width) + AAC mux + contact sheet/poster.

## Skill-repair note
The skill's `apply_2_5d_source_repairs.py` targets pre-existing source
markers (absent here, as recorded for ep-001). Its intent — surface-
attached clipped faces, C1 time-aware Hermite paths, selective detail —
is implemented directly in the fresh source.

## Verification (evidence from the exported MP4, see qa-report.json)
- ffprobe: 1080×1920, 30 fps, 20.00 s, H.264 High yuv420p + AAC 48 kHz.
- framemd5 decode: 600 frames, 0 consecutive duplicates.
- volumedetect: mean −20.5 dBFS, max −0.6 dBFS.
- Decoded frames inspected: f0/72/165/185/248/318/438/512/520/599.
- Determinism: audio sha identical across rebuilds; frames are pure
  functions of index (seeded RNG only).
- Two full renders: the second after a numeric framing scan caught the
  f160–166 shot-cut crop; also fixed RGB-alpha ignores (shield/flash/
  wash now on a composited overlay).
- Audio manifest validated with the skill's
  `validate_audio_manifest.py` (see qa-report).
