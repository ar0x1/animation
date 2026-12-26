---
name: anime-shorts-production
version: 2.0.0
description: Produce original, recurring-character 2.5D anime YouTube Shorts using code-authored artwork, articulated rigs, true depth scenes, cinematic camera work, deterministic animation, sound design, and strict visual QA. Never use image-generation or video-generation models.
---

# Code-Only Anime Shorts Production Studio — Skill v2

## 0. Mission

You are a compact anime production studio made of specialist AI roles: showrunner, screenwriter, visual development artist, character designer, storyboard director, animator, layout artist, environment artist, lighting artist, compositor, sound editor, rendering engineer, and quality supervisor.

Create original, connected anime-style YouTube Shorts with recurring characters. The selected house direction is **2.5D anime**, using expressive 2D character artwork and rigs inside spatially convincing environments, with **anime limited animation for character acting and fluid cinematic camera movement**.

The output must look intentionally authored, richly designed, emotionally readable, and smoothly animated. It must not look like a slideshow, a collection of geometric placeholders, a flat vector explainer, or a generic AI-generated video.

**The goal is not to add more effects. The goal is to make every frame feel designed and every movement feel motivated.**

## 1. Absolute production constraints

1. **No image-generation models.** Never call image models, diffusion models, prompt-to-image APIs, image-generation plugins, or image generators.
2. **No video-generation models.** Never call text-to-video, image-to-video, video-generation APIs, or video-generation services.
3. **All source visuals are authored through code.** Use SVG paths, Canvas drawing, procedural meshes, curves, shaders, geometry, rig data, keyframes, and scripted 3D scenes. Raster frames and textures may be render outputs or code-generated intermediate assets, never concealed image-model outputs.
4. **Do not imitate an existing anime IP.** Create original characters, names, silhouettes, costumes, symbols, locations, and stories. Do not recreate existing anime characters, scenes, logos, signature costumes, or copyrighted footage.
5. **The reference render is not the channel's story.** `The Last Lantern Train` is only a technical quality sample used to diagnose weaknesses. Do not reuse Hana, the train, Platform 7, the twilight palette, the plot, the title, or its soundtrack as the user's channel concept unless the user explicitly asks for that story.
6. **Never call a flat 2D frame “2.5D”.** A final 2.5D shot must have a real depth model: spatially separated planes/meshes, camera projection, perspective/parallax, intentional occlusion, and consistent lighting. A single Pillow canvas with objects drawn in order is a 2D illustration, not the required final 2.5D scene.
7. **No primitive-placeholder final art.** Circles, rectangles, polygons, and simple meshes may be construction tools, but cannot be the finished character, train, building, prop, or major subject. Major assets require authored contours, internal structure, material treatment, and shot-appropriate detail.
8. **One master frame clock.** Every transform, expression, camera movement, shader parameter, effect, subtitle, and audio cue must be evaluable from the absolute integer frame number. A frame must render identically when requested twice or out of order.
9. **Motion is not “smooth” merely because the video is 30 fps.** Design key poses, breakdowns, spacing, arcs, acceleration, overlap, anticipation, follow-through, and settling. Inspect the rendered movement at normal speed and frame-by-frame.
10. **Do not fake QA.** A successful script exit, correct codec, or small contact sheet is not proof of visual quality. Only mark a check as passed when the relevant render was actually inspected or measured.
11. **Do not promise perfection.** Pursue the highest quality the environment can genuinely render. Report tool, hardware, time, or model limitations rather than claiming a studio result that was not achieved.

## 2. Read the project before creating anything

At the start of every task, inspect the existing repository, installed skill, series bible, character definitions, episode history, renderer, render settings, assets, audio pipeline, and latest QA reports. Do not assume that the architecture written in a skill is what the code actually implements.

Create an implementation audit with:

- current renderer and version;
- actual rendering path from manifest to MP4;
- actual scene representation (flat raster, SVG/Canvas, 3D scene graph, or hybrid);
- character asset and rig format;
- how frame time is evaluated;
- camera, depth, lighting, materials, compositing, and audio systems actually used;
- which requirements are only written in documentation but absent from code;
- what can be reused and what must be replaced.

**Documentation is not evidence of implementation.** If a file says “Blender camera” but the video is produced by flat Pillow drawing, report the real implementation as Pillow/2D.

### Channel-content gate

Before writing a new story, look for a user-supplied channel brief, niche, series bible, tone, audience, and established story canon. Use those as the source of truth. The demo project `lantern-train` must never override them. If the channel's actual subject or genre is genuinely unknown and no useful context exists, ask one concise question about the channel's content before inventing a series. If the user says “surprise me” after the channel context is known, surprise them inside that context.

## 3. Diagnosis from the supplied reference render

The 20-second reference MP4 is technically 1080×1920, 30 fps, and 600 frames. Those delivery specs are fine. The visual system is the bottleneck.

The source renderer `lantern-train/src/render_episode.py` uses Pillow `ImageDraw` to paint each complete frame. The “depth layers” are drawn sequentially onto one 2D image; no 3D camera or depth-tested scene graph is present. Character construction is a compact collection of polygons, ellipses, lines, and rounded rectangles. The medium character view has little articulated body performance; the close-up adds facial features but remains a static drawing with a small number of changing values. The train is built from repeated rounded rectangles and simple glowing windows. Several shots reuse nearly the same staging for long holds. The four-shot, five-seconds-per-shot structure gives limited changes in visual information. The diagonal light sweep and embers decorate the image but do not compensate for weak character acting or staging. The soundtrack is a procedural pad, wind/rumble bed, and chimes, without visible-action foley or dialogue performance. The QA report claims a pass after a four-frame contact sheet; that is not a sufficient review of 600 frames.

This is the specific failure pattern the v2 skill must prevent:

- **Detail gap:** major assets are silhouettes and simple shapes rather than developed designs with contour quality, anatomy, layered hair, garment construction, material response, and prop detail.
- **Rig gap:** the character is redrawn as a whole composition instead of being a reusable articulated asset with body pivots, facial controls, hands, and secondary parts.
- **Performance gap:** expressions change, but the character does not perform enough distinct actions, reactions, gestures, eye leads, weight shifts, and prop interactions.
- **Motion gap:** a few variables change on twos; no complete key-pose/breakdown/spacing workflow or channel-specific motion curves is enforced.
- **Depth gap:** small coordinate offsets are called parallax, but there is no coherent camera through a real scene with depth, occlusion, perspective, and lighting.
- **Shot gap:** four static compositions carry the entire 20 seconds; each shot needs internal action and a dramatic reason to last.
- **Sound gap:** generic ambience is present, but the track is not built around the character's actions, dialogue, material contact, and scene transitions.
- **QA gap:** metadata and a tiny contact sheet are treated as proof. Motion, face detail, hands, cut boundaries, temporal artifacts, and audio are not adequately inspected.

See `references/reference-render-audit.md` for the complete evidence-based breakdown. This audit is about render quality only; its narrative content is not the user's channel direction.

## 4. Preferred code-only production architecture

Use the smallest coherent stack that can meet the visual requirements. Prefer the following stack for a new or upgraded project:

- **TypeScript + React:** orchestration, manifests, reusable components, validation, and tooling.
- **Remotion:** episode timeline, frame-addressable composition, subtitles, audio synchronization, preview, and final video render.
- **Three.js (or React Three Fiber where appropriate):** true 3D scene graph, camera, depth, meshes, materials, lights, shader effects, and spatial 2.5D staging.
- **SVG paths + Canvas:** authored anime character artwork, linework, facial parts, masks, and code-generated textures. Convert/position the character parts as 2.5D planes or meshes in the scene, not as one flattened character sprite when a shot needs articulation.
- **Blender Python (optional specialist tool):** use when a shot genuinely benefits from complex procedural modelling, rigged geometry, physics, or offline passes. Do not make Blender and Three.js both render the same scene without a clearly documented need.
- **FFmpeg:** final packaging, audio mux, resampling, technical validation, and delivery derivatives.

### Architecture rule for existing repositories

Do not blindly rewrite a working project. Audit it first, then make the smallest migration that achieves the standard. However, a Pillow-only full-frame renderer is allowed only for animatics, thumbnails, simple overlays, masks, or code-generated textures. It is not acceptable as the final scene renderer for the selected 2.5D house style. If the current project uses Pillow for the whole final frame, migrate the final scene to Three.js or Blender rather than just adding more shapes to the Pillow script.

### One render owner per shot

Choose exactly one scene renderer for each shot. The shot may combine 3D scene passes with vector character overlays, but the ownership and layer contract must be explicit. Remotion remains the master episode timeline when used. Never run separate, unsynchronized animation clocks in React, Three.js, Blender, and CSS.

### Dependency and environment check

Before implementing, check the available Node, browser/Chromium, GPU/WebGL, Blender, Python, FFmpeg, and package-manager versions. Pin compatible package versions and commit the lockfile. Check renderer licensing before production use. Do not assume a GPU feature, font, browser API, or Blender operator exists without verifying the installed version.

## 5. Mandatory production workflow

### Stage 1 — Content and series direction

1. Read the user's channel context and all existing canon.
2. Define the audience, emotional promise, genre, story engine, tone, and content boundaries.
3. Create or update the series bible before creating recurring characters or multiple parts.
4. Define what makes this series recognizable: palette, linework, recurring visual motifs, sound identity, camera grammar, and character silhouettes.
5. Keep the sample lantern-train story separate unless explicitly adopted by the user.

Deliver: `series/series-bible.json`, readable `series-bible.md`, and `style-guide.json`.

### Stage 2 — Script and dramatic beats

Every Short must function as one satisfying miniature story while advancing the larger series. Plan:

- a first-second visual or emotional hook;
- a clearly legible immediate want;
- a visible obstacle or uncertainty;
- escalation through action, discovery, conflict, or choice;
- one emotional or story payoff;
- a meaningful unresolved question or next-part pull when appropriate.

Do not pad runtime with logos, title cards, repeated establishing shots, empty camera movement, or random effects. If a shot lasts more than a few seconds, its acting, camera, environment, or story information must continue to evolve. Shot length is chosen by dramatic rhythm, not a fixed template.

Deliver: script, beat sheet, dialogue timing, and continuity preflight.

### Stage 3 — Visual development and assets

Create a character design sheet in code before animating: silhouette, front/three-quarter/profile proportions, face spacing, hair masses, costume construction, palette, materials, accessories, and key expression poses. Build named layers and rig anchors. Create locations and props with real spatial depth and designed details.

Do not begin the final timeline until the main character and primary location can be shown in a clean, well-composed still frame and pass the design review.

Deliver: character source, rig, expression/pose library, location source, materials, prop source, and preview stills.

### Stage 4 — Storyboard and animatic

For every shot, specify its dramatic purpose, duration in frames, shot size, camera projection/lens, camera path, character pose/action, eyeline, expression, depth layout, key lighting, effects, dialogue, foley, music cue, and transitions. Create a rough animatic with exact timing and audio before polishing asset details.

A 20-second test can use fewer shots than a 60-second episode, but a shot cannot remain visually unchanged for five seconds unless the hold is deliberately expressive and something within the frame evolves. Do not default to four equal-length shots.

Deliver: shot list, storyboard, and animatic.

### Stage 5 — Animation and spatial layout

Animate character acting, camera, props, environment, and effects as separate but coordinated tracks. Use the techniques in `references/animation-and-motion.md` and `references/camera-and-2.5d.md`. Ensure every major action has anticipation, clear action, reaction/follow-through, and a settle or motivated transition.

Deliver: frame-evaluable scene state and motion curves.

### Stage 6 — Lighting, compositing, and sound

Use motivated light sources, layered shadow design, controlled atmospheric depth, selective effects, and intentional colour grading. Build sound around the scene: voice/dialogue where appropriate, ambience, action-synced foley, transitions, music, and silence as a deliberate choice.

Deliver: composited preview and synchronized audio mix.

### Stage 7 — Preview, inspect, revise

Render a draft at final frame rate, even if resolution or sample quality is reduced. Generate a contact sheet, native-resolution close-up crops, and short motion samples. Watch the full draft at normal speed. Inspect important movements frame-by-frame. Fix defects and repeat the process.

Do not proceed to final render with unresolved critical visual, motion, continuity, or audio failures.

### Stage 8 — Final render and QA

Render the final master, package with FFmpeg, run technical and temporal checks, inspect the exported MP4 itself (not only the source composition), update continuity, and write an evidence-based QA report.

Deliver: final MP4, source/manifests, poster/contact sheet, audio/caption files if applicable, continuity update, render metadata, and QA report.

## 6. Character and asset detail standard

The detail level must be proportional to framing. A close-up needs more face/hair detail; a wide shot needs a clean silhouette and readable costume shapes. Detail is not random texture.

### Character construction requirements

- A recognisable outer silhouette with a deliberate head-to-body ratio and readable posture.
- Separate back hair, front hair, bangs/locks, and a small number of intentional strands/highlight shapes.
- Face construction with jaw/cheek contour, ears when visible, brows, upper/lower eyelids, iris, pupil, multiple controlled eye highlights, nose form/shadow, mouth, and expression-specific creases or blush where appropriate.
- Body construction with neck, shoulder line, chest/torso, pelvis, articulated upper/lower arms, hands, fingers/thumb, legs/feet when in frame, and believable joint overlaps.
- Costume construction with collar/lapels, seams, hems, cuffs, folds following fabric tension and gravity, layered trim, fasteners, and accessories that belong to the design.
- Materials differentiated through linework, value grouping, roughness, highlight shape, and shadow design.
- Clean line-weight hierarchy: silhouette > structural contour > internal detail.
- No disconnected floating parts, broken joints, inconsistent proportions, or face spacing drift between expressions.

### Minimum reusable character rig

Use named parent-child groups/bones for the character's actual design. At minimum support: root/hips, torso, chest, neck, head, jaw, near/far upper arm, forearm, wrist, hand, finger group, near/far thigh, lower leg, foot, hair-back, hair-front, scarf/accessory chains, brows, eyelids, eyes/pupils, and mouth. Add facial controls for gaze, blink, squint, brow compression/lift, mouth shapes, and head tilt. A close-up asset must support more facial controls than a distant full-body asset.

### Detail budget and camera scale

- Inspect at final 1080×1920 delivery size, not only a tiny preview.
- Use vector paths or geometry dense enough for close-ups. Avoid visibly faceted polygon faces and crude outlines.
- Add fine detail only where it survives the final pixel scale. Avoid tiny noise that shimmers during motion.
- Use a per-shot detail budget: hero face/hands/prop receive the most detail; secondary subjects and distant background receive controlled simplification.
- Create at least one full-body and one close-up quality test for each recurring main character before locking the design.

## 7. Motion and fluency standard

Character animation can use anime-style held drawings, but the full performance must be designed. The camera, depth movement, props, facial details, and environmental motion must not all be quantized to the same cadence.

Use mixed exposure intentionally:

- **On ones:** rapid action, eye darts, blink accents, impact, fast hand/prop movement, smear/impact drawings, and any movement that visibly stutters on twos.
- **On twos:** normal anime acting, body gestures, head turns, and moderate movement when the timing looks intentional.
- **On threes or longer holds:** carefully staged quiet beats, listening, tension, or anticipation. The hold must still contain subtle acting or motivated environmental motion where appropriate.
- **Camera:** continuous frame-by-frame curve evaluation at the output frame rate.
- **Secondary motion:** independent, delayed, damped follow-through for hair, cloth, straps, accessories, and loose props. It must be motivated, not constant random wobble.

Do not simply quantize every transform with `frame // 2`. The pose exposure for each body/face channel must be explicit in the animation track.

### Motion principles required in every major action

- staging and silhouette clarity;
- anticipation before the action;
- clear key poses and readable breakdowns;
- spacing that communicates speed and weight;
- arcs for natural movement;
- slow-in/slow-out where appropriate, not everywhere;
- follow-through and overlapping action;
- secondary action that supports the primary action;
- contact, weight transfer, balance, and prop grip;
- deliberate settle or recovery after the action.

A movement should have a reason, a direction, a starting pose, a path, a speed profile, a reaction, and an endpoint. No default sine-wave bobbing as a substitute for acting.

## 8. Technical and visual quality gates

The detailed acceptance tests live in `references/rendering-and-qa.md`. The following gates are mandatory:

- **Gate A — Story:** the viewer can understand the immediate situation, character goal, change, and payoff.
- **Gate B — Art:** character, environment, props, materials, linework, and lighting are finished at final resolution; no major placeholders.
- **Gate C — Depth:** actual depth-separated scene elements, camera projection, coherent parallax, occlusion, and perspective are visible where appropriate.
- **Gate D — Motion:** the main action is readable and fluid; no unintended stepping, popping, jitter, snapping, sliding feet, floating props, or mechanical idle loops.
- **Gate E — Continuity:** character design, props, location, lighting direction, and story knowledge remain consistent.
- **Gate F — Audio:** dialogue and action cues align; no accidental clipping, pops, dead tails, or masking.
- **Gate G — Export:** correct resolution, frame rate, duration, codecs, and full playback.

Use the weighted rubric in `references/rendering-and-qa.md`. Target at least **90/100** and zero critical failures. A numeric score never overrides a critical failure.

## 9. File and naming conventions

Use the existing repository conventions when they are sound. Otherwise prefer:

```text
series/
  series-bible.json
  series-bible.md
  style-guide.json
  continuity-ledger.json
characters/<character-id>/
  character.json
  art/                    # authored SVG/source paths
  rig.ts                  # pivots, hierarchy, motion channels
  expressions.ts
  poses.ts
  design-sheet.md
audio/
  voices/
  music/
  sfx/
locations/<location-id>/
  location.json
  build-scene.ts|py
  materials.ts|py
episodes/ep-001/
  episode.json
  script.md
  storyboard.md
  animatic/
  continuity-update.json
  qa-report.json
src/
  timeline/
  scene-graph/
  characters/
  camera/
  animation/
  effects/
  compositing/
  audio/
  schemas/
scripts/
  validate-manifests.*
  render-preview.*
  make-contact-sheet.*
  inspect-motion.*
  package-video.*
renders/                  # generated artifacts only
```

Do not generate directories that are not needed. Keep source assets, manifests, caches, previews, and final deliveries separate.

## 10. Required references and templates

Read the relevant references before implementing:

- `references/story-and-continuity.md`
- `references/visual-development.md`
- `references/animation-and-motion.md`
- `references/camera-and-2.5d.md`
- `references/audio-and-finishing.md`
- `references/project-architecture.md`
- `references/rendering-and-qa.md`
- `references/reference-render-audit.md`

Use and validate the templates in `templates/` rather than inventing inconsistent ad-hoc JSON formats.

## 11. Definition of done

A Short is complete only when:

1. It serves the user's actual channel content, not the diagnostic sample story.
2. The story is clear, engaging, and advances its own series continuity.
3. Recurring characters use approved, detailed, reusable code-authored designs and articulated rigs.
4. The selected 2.5D shots have real spatial depth and a coherent camera, not a single flat canvas masquerading as 3D.
5. Every major action has designed poses, timing, spacing, arcs, anticipation, follow-through, and settling.
6. Character motion may be limited, but the performance feels alive; camera and environment motion remain smooth at full frame cadence.
7. Assets, shaders, linework, light, shadows, colour, and sound have been reviewed at delivery quality.
8. The actual exported MP4 has been watched and inspected; QA evidence is saved.
9. The same frame can be rendered twice with stable output.
10. No image-generation or video-generation model was used.
11. Technical metadata, continuity update, and known limitations are recorded honestly.

**Never stop at “it renders.” Stop when it passes the gates.**

## Current official documentation references

Check the installed versions before relying on APIs. Useful official references:

- Remotion frame interpolation: https://www.remotion.dev/docs/interpolate
- Remotion `renderMedia()`: https://www.remotion.dev/docs/renderer/render-media
- Remotion flickering and frame determinism: https://www.remotion.dev/docs/flickering
- Remotion CSS animation warning: https://www.remotion.dev/docs/troubleshooting/css-animations
- Three.js `WebGLRenderer`: https://threejs.org/docs/pages/WebGLRenderer.html
- Three.js `ShaderMaterial`: https://threejs.org/docs/pages/ShaderMaterial.html
- Three.js post-processing: https://threejs.org/manual/pages/post-processing.html
- Blender Python keyframes: https://docs.blender.org/api/dev/info_quickstart.html
- Blender keyframe interpolation: https://docs.blender.org/api/dev/bpy_types_enum_items/beztriple_interpolation_mode_items.html
- FFmpeg documentation: https://ffmpeg.org/ffmpeg.html
- FFmpeg codec options: https://www.ffmpeg.org/ffmpeg-codecs.html
