# Audio, Compositing, and Finishing

## 1. Sound is part of the animation

Do not generate a generic soundtrack and lay it over the whole Short without reference to the events. Build a cue sheet from the storyboard. Sound should establish place, sell materials and weight, reinforce action, and control the emotional rhythm.

## 2. Audio layers

Use only what serves the scene:

- dialogue or narration, with a recorded or appropriately licensed voice when required;
- location ambience (room tone, wind, city, forest, machine, crowd, etc.);
- specific foley (steps, cloth, hand contact, props, doors, mechanisms, impacts);
- designed transitions and accents;
- music bed and thematic motifs;
- deliberate silence or reduced ambience for emphasis.

All audio must be original, user-provided, or licensed for the intended use. Do not use unlicensed anime music, commercial songs, or sound effects copied from media.

## 3. Dialogue and lip sync

Create line timing with start/end frames and pauses. Identify the actual syllable/phoneme beats that matter; map to a compact viseme set. Avoid mouth movement when the character is silent unless the face is breathing or reacting for a clear reason. Keep the vocal performance, expression, head movement, gaze, and body posture coherent.

Music must not mask dialogue. Use automation/ducking around important words and pauses.

## 4. Foley sync

Every visible contact that matters should have a matching sound cue near the contact frame: footstep, hand contact, prop pickup, fabric movement, door latch, object landing, wind gust, etc. Do not add a loud sound simply because an effect appears. The sound should describe the physical event.

## 5. Mix and export

- Mix dialogue, ambience, foley, and music separately before final master.
- Leave headroom; avoid clipping and harsh limiter pumping.
- Inspect true peak and loudness. A practical web-video starting target is around -14 to -16 LUFS integrated with true peak no higher than about -1 dBTP, then adjust for the content and actual platform workflow.
- Use consistent sample rate, preferably 48 kHz for video production.
- Avoid hard cuts at the audio boundaries unless intentional. Use short fades, room tone, or a designed transition.
- Check stereo compatibility and ensure the story still works on phone speakers.

## 6. Visual finishing

- Composite in a consistent colour space and avoid double tone mapping.
- Apply colour grading to unify layers; do not crush hair, dark fabric, or night scenes into featureless black.
- Use bloom, grain, chromatic aberration, vignette, and motion blur sparingly. They cannot hide weak modelling or animation.
- Keep text crisp and high contrast at mobile size.
- Render captions from the same frame clock as dialogue; maintain safe margins and readable line breaks.
- Supersample vector edges or render at a higher internal resolution when needed, then downsample with a high-quality filter.
- Check fine line stability, aliasing, flicker, colour banding, and compression damage in the exported MP4.
