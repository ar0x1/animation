# Reference Render Audit — The Last Lantern Train

## Scope and evidence

This review uses the uploaded `the-last-lantern-train.mp4` and the matching source files in `ar0x1/animation/lantern-train`. The MP4 is 20.0 seconds, 1080×1920, H.264, 30 fps, and 600 frames. The repository source renderer is `lantern-train/src/render_episode.py`; supporting evidence includes `episode.json`, `storyboard.md`, `script.md`, `character.json`, `generate_audio.py`, `series-bible.json`, and `qa-report.json`.

This audit evaluates production quality only. It does **not** establish the user's channel topic or approve `The Last Lantern Train` as the user's series.

## What works

- Correct vertical 9:16 composition and 30 fps export.
- Stable, coherent twilight palette and readable high-level premise.
- The moon, warm lantern colour, and teal scarf create a simple visual motif.
- The renderer uses deterministic frame-indexed values and seeded procedural element placement in several systems.
- There is an understandable broad sequence: establish location, introduce character, close-up reaction, train pass.
- A soundtrack is present and rendered to the requested duration.

These are useful foundations. They do not make the result production-grade.

## Confirmed limitations in source and output

### 1. Renderer is a flat 2D raster painter

`render_episode.py` imports Pillow `Image`, `ImageDraw`, and `ImageFilter`. Each shot creates a single `Image` and draws the background, character, train, and effects onto it. The output has no scene graph with 3D coordinates, no camera object, no perspective projection, no depth buffer, and no depth-tested occlusion. The small coordinate changes in selected functions are not a real camera moving through a spatial set.

**Required change:** final 2.5D shots must use real depth-separated scene nodes/planes/meshes with a coherent camera and projection. Pillow can remain for previews, generated masks, or small 2D overlays, not for the complete final scene.

### 2. Character art is underdeveloped for close-up and recurring use

`draw_hana_medium()` builds the figure from a small number of polygons, ellipses, rectangles, and lines. The body has a skirt, blouse, jacket panels, head shape, scarf, simple arm line, hand circle, and a lantern. Hair is one back polygon plus a front crown polygon. There is no full anatomy model, detailed fingers, independent elbows/wrists, shoulder/hip structure, garment seam/fold construction, or complete reusable pose library. `draw_hana_closeup()` adds eyes and facial accents, but it still constructs a fixed face with limited shape variations.

**Required change:** code-authored character source must be layered and semantic, with proper contours, head/face controls, detailed hair groups, garment construction, articulated joints, hands/fingers, prop grips, and versioned pose/expression libraries. Make separate close-up and full-body quality checks.

### 3. Rigging and acting are not developed

There is no full character skeleton or rig evaluator. Most of the character is drawn as a complete figure in a single function. The main performance is a small change in gaze/alertness, a close-up mouth change, scarf/hair oscillation, and a raised-lantern value. The body does not go through a sequence of clear action poses, breakdowns, weight shifts, and reactions.

**Required change:** create an articulated rig with independent pivots and facial controls. Design the action in key poses first; add breakdowns, overlap, contact, anticipation, follow-through, and settling.

### 4. Character cadence is applied as a simple global frame quantization

The main character functions receive `f2 = (frame // 2) * 2`. This means their values update on twos, even when some channels (eyes, small hand motion, prop contact) would benefit from ones. There is no explicit per-channel exposure track. The camera is intended to remain at 30 fps, but the actual shot code has only a small number of direct transforms; it does not implement the described camera choreography as a real camera path.

**Required change:** define independent exposure/timing tracks for body, head, eyes, mouth, hands, props, hair, and camera. Use ones for fast actions and micro-acting, twos where an anime hold reads well, and longer holds only as deliberate acting choices. Camera and depth motion remain frame-smooth.

### 5. Scene complexity and object design are too low

The sky is one gradient; mountains are simple sampled wave polygons; mist is a series of blurred ellipses; station rails/canopy are simple flat shapes; the train is repeated rounded rectangles with four simple glowing windows. The result has little architectural construction, perspective, material variation, or depth interaction. Its repeated details look procedural rather than designed.

**Required change:** hero assets must have authored structure, silhouette, edge detail, materials, internal design, and spatial logic. Use instancing for repetition only after designing a quality source asset. Include foreground/midground/background separation and actual occlusion.

### 6. Shots have limited internal progression

`episode.json` divides the 600 frames into four 150-frame shots. The storyboard names four broad compositions: wide, medium, close-up, wide. The close-up occupies five seconds and the final train pass occupies five seconds. The script explains the intended story, but the render does not provide enough shot changes, character actions, prop interactions, or visible story information to sustain those holds.

**Required change:** choose shot lengths by dramatic beats. A shot that lasts more than a few seconds must evolve through acting, camera, environment, or story information. Use inserts, reactions, eyeline changes, prop interaction, and motivated transitions where they improve clarity.

### 7. Effects decorate more than they explain

The close-up includes repeated speed lines and a broad diagonal light sweep. The finale has seeded embers. The effects have limited physical connection to the character or environment. The image could use fewer effects and more physical interaction, lighting response, and material detail.

**Required change:** every effect needs a visible source, direction, depth, timing, and narrative role. A light sweep should correspond to a moving source and affect face/hair/prop materials consistently. Particles should respond to wind, movement, heat, or another established force.

### 8. Audio is atmospheric but not performance-driven

`generate_audio.py` creates a synth pad, wind, train rumble, and bell chimes. It contains no dialogue, no character vocal performance, and no foley cues for visible movement or prop contact. That may suit a deliberate silent mood piece, but it is not enough as a default story-production policy.

**Required change:** create a shot-synced cue sheet. Use dialogue/voiceover when the story needs it, plus specific foley for movement and objects, location ambience, music, and intentional silence. Mix based on story priority.

### 9. QA claims exceed the evidence

The current `qa-report.json` says the contact sheet was inspected, but `render_episode.py` stores only four selected frames (60, 225, 375, 520) in a four-panel image. That does not verify all 600 frames, character anatomy, motion continuity, cut boundaries, hand/prop contact, or the actual MP4 playback. The report's `status: pass` therefore overstates the available evidence.

**Required change:** produce a full contact sheet plus native-resolution detail crops and motion samples; watch the complete exported MP4; inspect key actions frame-by-frame; run frame-integrity, duplicate/freeze, flicker, and metadata checks; record defects and repairs before marking pass.

## Priority order for the next production run

1. Replace the flat final renderer with a real 2.5D scene graph and camera.
2. Redesign the hero character as a detailed, reusable articulated code asset.
3. Build shot-specific poses and facial/hand acting; do not reuse one idle pose.
4. Rebuild the primary environment and hero props with spatial structure and material response.
5. Rewrite the storyboard around the user's actual channel content and more purposeful shot progression.
6. Animate with mixed per-channel cadence, arcs, anticipation, follow-through, weight, contact, and smooth camera paths.
7. Rebuild audio around visible actions and story beats.
8. Use full motion QA and honest evidence before final export.

## Non-negotiable interpretation

Do not “improve” this demo by merely adding more stars, more glow, more rectangles, more random particles, more text, or more camera shake. The next quality jump must come from stronger original design, real depth, articulated acting, spatially motivated lighting, and better motion craft.
