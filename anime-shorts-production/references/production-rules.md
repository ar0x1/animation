# Production Rules Reference

## A. Story rules for episodic Shorts

### The short-form dramatic unit

Every part must work both as an installment and as a small story unit:

- Open with a question, decision, striking event, or emotional contradiction.
- Establish who wants what in this scene.
- Make the obstacle visible, not merely explained.
- Escalate through an action, discovery, misunderstanding, or choice.
- Pay off at least one promise introduced in the part.
- Leave one meaningful thread unresolved to pull viewers into the next part.

Avoid opening with long exposition, logo animation, or a cast roll. Make the first shot do story work.

### Continuity writing

Before writing dialogue, check what each character knows at that point in the story. Dialogue must reflect that knowledge. Keep character voice distinct through word choice, sentence length, humor, and emotional restraint. Avoid making every character speak in the same explanatory voice.

A recap, when needed, should be visual or short. A returning viewer should recognize continuity; a new viewer should still understand the immediate stakes.

## B. Character design rules

### Silhouette first

A character should remain recognizable as a small dark silhouette. Test the design at a thumbnail scale. Distinguish characters using posture, proportions, hair shape, costume outline, and one or two signature details—not a pile of tiny accessories.

### SVG construction

- Use a consistent `viewBox` and stable part IDs.
- Prefer Bezier paths for body contours, hair masses, folds, and facial shapes.
- Use shape overlap to create clean cel-shaded forms.
- Keep line joins and caps consistent.
- Use line-weight tiers: silhouette, structural, detail.
- Use clipping/masks sparingly and name them clearly.
- Separate eyes, brows, pupils, mouth, and head rotation into independent groups.
- Avoid accidental seams at joints by overlapping parts behind the pivot.

### Rig design

Each joint requires a pivot anchor. A rig should support the shot list, not just look neat in a file. For example, a speaking close-up needs head turns, eye direction, brows, eyelids, and visemes; a running shot needs torso lean, arm swing, leg rhythm, hair follow-through, and foot contact.

Build poses before adding in-betweens. A readable key pose is more valuable than many weak intermediate frames.

## C. Limited animation rules

### Exposure cadence

At 30 fps output:

- **On ones:** one drawing/pose state per output frame; use selectively for very fast motion or sharp accents.
- **On twos:** one state for two output frames; default character cadence.
- **On threes:** one state for three output frames; use for calm holds or restrained dialogue.

The output video remains 30 fps. Character drawing cadence and camera cadence are separate controls.

### Avoid puppet stiffness

A character on twos must still perform. Change the pose for meaningful beats: weight shifts, breathing, head angle, hand shape, gaze, facial expression, and posture. Use subtle secondary motion only when motivated. Do not loop a single idle cycle under every scene.

### Action readability

Design action in clear phases:

1. anticipation
2. main action
3. reaction/follow-through
4. settle or transition

Use smear drawings or impact frames only for a few frames and only where they improve readability. Do not turn every movement into speed lines and flashes.

## D. Camera and 2.5D depth rules

### Depth map

A typical composition may use:

- distant background at far depth
- midground architecture at medium depth
- character plane near the stage depth
- foreground occluders nearer to camera
- screen-space graphics at the final composite plane

Keep layer scale, camera perspective, and motion mathematically consistent. Objects at different depths should exhibit parallax according to the camera move. Avoid manually dragging layers in unrelated directions.

### Camera curves

- Animate position and target separately.
- Use smooth interpolation for camera motion, but do not smooth away intentional starts/stops.
- Use a soft settle at the end of dolly/pan moves.
- Use short moves with clear dramatic purpose.
- Keep the character's face inside a readable region during portrait framing.
- Do not let foreground geometry accidentally cover the focal point.

### Shot grammar

- Establishing wide: orient the viewer and show spatial relationships.
- Medium: communicate body language and interaction.
- Close-up: communicate emotion and decision.
- Extreme close-up: focus on eyes, fingers, or a meaningful object.
- Insert: reveal evidence, a clue, or a story-critical prop.
- Reaction: show the result of information or action.

Use motivated cuts. Match a movement, gaze direction, shape, or sound when transitioning between shots.

## E. Light and materials

### Lighting setup

Use a deliberate key/fill/rim strategy. Add practical sources that belong in the environment. Maintain direction continuity across adjacent angles. Use shadow shapes to reinforce form and mood.

### Stylized material rules

- Skin: clean value groups, subtle warm/cool variation, controlled highlights.
- Hair: large grouped masses plus a few directional highlight shapes.
- Fabric: folds follow tension and gravity; avoid random noise.
- Metal: sharper reflected value changes, controlled highlight bands.
- Glass: clear silhouette/refraction cues; avoid making it indistinguishable from plastic.
- Backgrounds: reduce contrast and detail with distance to support focus.

Do not apply a glossy PBR material to everything. Anime design depends on selective simplification.

## F. Effects discipline

Every effect must have:

- a source (wind, motion, light, magic, impact, environment)
- a direction
- a start/end frame
- a scale and depth
- a color/value relationship to the scene
- a reason to be visible

Use fewer, better effects. Particles should reveal motion, weather, energy, or depth—not merely fill negative space.

## G. Sound rules

- Dialogue must be intelligible on phone speakers.
- Keep music below dialogue and duck it when a line matters.
- Use ambience to establish place and emotional temperature.
- Use foley to reinforce visible actions: clothing movement, footsteps, prop handling, door movement, wind, etc.
- Align important sound accents to frame events.
- Avoid clipping, abrupt truncation, or a sound effect that begins before its visual source without intention.
- Use only original or properly licensed music and SFX.

## H. Vertical composition rules

- Compose for 9:16 from the beginning; do not crop a landscape storyboard as an afterthought.
- Keep faces, hands, clues, and key text away from extreme edges.
- Prefer one dominant focal point per shot.
- Make dialogue captions readable at phone size and keep them clear of the face and action.
- Avoid tiny paragraphs; use short captions and line breaks that match spoken rhythm.
- Test the episode at actual phone aspect ratio and at reduced preview size.
