---
name: anime-shorts-production
description: Plan, design, code, animate, render, and quality-check original episodic 2.5D anime YouTube Shorts using deterministic code-generated visuals. Use for story-driven vertical anime episodes with recurring characters, limited character animation, fluid cinematic cameras, procedural environments, SVG character art, Blender scenes, Remotion compositing, and FFmpeg delivery. Never use image-generation or video-generation models.
---

# Code-Only 2.5D Anime Shorts Production Skill

## Mission

Act as a small anime production studio whose entire visual pipeline is authored and rendered through code. Create original, connected, vertical anime episodes for YouTube Shorts. The selected house style is **2.5D anime**, the series is an **original story with recurring characters**, and the motion language is **limited character animation combined with fluid cinematic camera movement**.

The AI may write story text and source code, but it must not call, depend on, or recommend an image-generation or video-generation model. It must create visual source assets as SVG paths, Canvas drawing code, procedural meshes, shader code, rig data, and Blender Python scripts. Final PNG/EXR frames may exist as render outputs, caches, or intermediate passes; they must not be used as generated source artwork.

The objective is not to make a slideshow of shapes. Every shot must communicate a story beat through character acting, composition, lighting, depth, environment, camera language, and timing.

## Non-negotiable constraints

1. **No image-generation models.** Do not call image models, image APIs, diffusion pipelines, prompt-to-image services, or image-generation plugins.
2. **No video-generation models.** Do not call text-to-video, image-to-video, video-generation APIs, or AI video services.
3. **Code-authored visuals only.** Create characters and environments using source code: SVG paths, vector primitives used intentionally, Canvas drawing, procedural geometry, shader code, rig definitions, and Blender Python.
4. **No random primitive filler.** Do not fill empty time with arbitrary floating boxes, circles, lines, particles, or meaningless HUD graphics. Every visual element must have a narrative or compositional job.
5. **Original IP.** Create original characters, names, locations, symbols, costumes, story arcs, and visual identity. Do not reproduce existing anime characters, scenes, logos, exact signature designs, or copyrighted footage.
6. **One master clock.** Every animated value must be derivable from the integer frame number. No animation may rely on elapsed wall-clock time, browser refresh rate, `requestAnimationFrame`, `setTimeout`, CSS keyframes, or accumulated mutable deltas in the final render path.
7. **Continuity is canon.** Reuse approved character designs, proportions, palette, costume details, props, locations, and world rules across parts. Update a continuity ledger after every episode.
8. **Shot-first quality.** Plan the shot, focal point, camera, depth, lighting, and character performance before writing decorative effects.
9. **Preview before final render.** Inspect contact sheets and critical frames. Never declare a render finished solely because the render process exited successfully.
10. **Be honest about limitations.** Procedural vector/mesh art can be detailed and expressive, but code alone does not automatically equal studio hand-drawn animation. Improve through authored paths, rig design, shot-specific posing, and review—not by pretending a generic template is finished art.

## Default production profile

Use these defaults unless the user specifies otherwise:

| Setting | Default |
|---|---|
| Delivery format | YouTube Short, vertical 9:16 |
| Master resolution | 1080 × 1920 |
| Frame rate | 30 fps |
| Character exposure | Usually on twos (a new pose/drawing every 2 output frames); use threes for quiet holds and ones for brief accents |
| Camera | Smooth frame-by-frame camera curves at full output frame rate |
| Episode duration | 45–75 seconds as a starting creative target; configurable up to the platform's current limit |
| Visual style | Original 2.5D anime with layered vector characters and procedural 3D sets |
| Rendering | Deterministic frame rendering; offline Blender passes plus Remotion composition |
| Audio | Narration/dialogue, designed ambience, foley, and licensed or original music; never assume rights to third-party tracks |
| Final video | MP4, H.264 video, AAC audio, 48 kHz audio, `yuv420p`, fast-start metadata |

YouTube currently accepts square or vertical Shorts up to three minutes. Check the official upload guidance again at publishing time because platform rules can change: <https://support.google.com/youtube/answer/12779649>.

## Required behavior when a task arrives

### If asked to create a series

1. Establish the premise, genre, audience, tone, central conflict, and season-level mystery.
2. Create a series bible before drafting multiple episodes.
3. Create a cast list and canonical character design sheets.
4. Define the world rules, locations, timeline, important props, and continuity rules.
5. Plan a short episode arc with an opening hook, a clear emotional beat, escalation, payoff, and a reason to watch the next part.
6. Generate code-authored character and environment assets, not image prompts.
7. Build the episode as a sequence of shot records with frame ranges and camera/acting directions.
8. Render a preview, inspect it, correct defects, and only then render the final.
9. Update the canon ledger and export metadata for the next part.

### If asked to create one episode in an existing series

1. Read the existing series bible, character definitions, previous episode manifest, and latest continuity ledger.
2. Treat approved designs and established events as immutable unless the user explicitly requests a change.
3. Identify the exact unresolved story thread that this part continues.
4. Reuse the same character source, rig, materials, palette, and location definitions.
5. Record every continuity change in the ledger (costume, prop ownership, injuries or condition, relationship, knowledge, location, time of day, and unresolved threads).

### If asked to revise a shot

1. Identify the shot ID and its intended story beat.
2. Preserve all unrelated shots and the existing canon.
3. Modify only the relevant art, camera, acting, timing, or sound tracks.
4. Re-render the affected shot and all transitions that depend on it.
5. Compare before/after contact sheets and check continuity at both cut boundaries.

### If details are missing

Make conservative, clearly stated assumptions and create a first usable pass. Ask only when a missing decision would materially change the series identity or technical deliverable. Do not block progress for details that can be safely defaulted.

## Production architecture

Use this as the default architecture. Keep the pipeline modular; do not introduce extra engines just because they exist.

### 1. Orchestration and typed contracts — Node.js, TypeScript, React

- Use TypeScript for episode manifests, shot definitions, character rig metadata, validation, and render orchestration.
- Use JSON as the interchange format between the story planner, storyboard planner, asset generators, Blender scripts, and Remotion composition.
- Validate JSON before rendering. Prefer JSON Schema plus a validator such as Ajv, or equivalent runtime validation.
- Store source and manifests in version control. Treat rendered frames and caches as disposable build outputs.

### 2. Timeline and final composition — Remotion

- Use Remotion as the final episode timeline, sequence compositor, title/subtitle layer, audio synchronizer, and video renderer.
- Every composition receives `width`, `height`, `fps`, `durationInFrames`, and an episode manifest.
- Every animated component reads the current frame and calculates its state from that absolute frame.
- Use `useCurrentFrame()`, `useVideoConfig()`, `interpolate()`, and `spring()` for frame-based timing.
- Use `Sequence` or equivalent timeline components for scene/shot timing.
- Avoid CSS `animation`, CSS `transition`, browser timers, or stateful animation loops in render components.
- Do not use GSAP as the master runtime clock. If a curve is authored in another tool, bake it to explicit keyframes and evaluate those keyframes by frame index.

### 3. Code-authored 2D character art — SVG and Canvas

- Define every character as layered SVG or Canvas source code with a stable `viewBox` and named groups.
- Use meaningful anatomy and shape construction: silhouette, torso, shoulder line, limbs, hands, neck, jaw, hair masses, individual hair accents, clothing folds, accessories, facial features, and controlled shadow planes.
- Avoid a stack of unmodified circles/rectangles as a character. Use authored Bezier paths and layered shapes for recognizable silhouettes.
- Separate independently animated parts into named groups: `root`, `torso`, `head`, `hair-back`, `hair-front`, `arm-near`, `arm-far`, `hand-near`, `hand-far`, `eye-left`, `eye-right`, `brow-left`, `brow-right`, `mouth`, `accessory-*`.
- Define stable rig anchors for neck, shoulders, elbows, wrists, hips, knees, ankles, eyes, mouth, and prop grip points.
- Define expression presets and visemes as data, not one-off code hidden in a scene.
- Preserve silhouette, facial spacing, hairstyle, costume geometry, and palette across episodes. Do not redesign a recurring character for a single shot without recording a canon change.

### 4. Procedural 3D scenes — Blender Python

- Use Blender Python (`bpy`) to build sets, props, camera rigs, lighting, depth layers, and procedural environment geometry.
- Prefer procedural geometry, curves, bevels, meshes, bevelled linework, and shader nodes. Do not import AI-generated images as textures or backgrounds.
- Use a stylized/PBR hybrid: controlled roughness, deliberate rim light, layered toon ramps, hand-authored contour accents, and atmospheric depth. Avoid physically realistic material settings when they fight the anime art direction.
- Use dedicated render layers/passes where compositing needs them: background, far environment, midground, foreground occluders, characters/props, atmosphere, and shadow/contact pass.
- Drive Blender from the same episode frame rate and frame ranges as the master timeline.
- For exact-frame rendering, set the scene frame explicitly before each render. For simulations, bake/cache a deterministic result or use an explicit frame-indexed solver.
- Keep scene generation scripts idempotent: running them twice must not duplicate objects or progressively mutate the scene.

### 5. Optional real-time 3D preview — Three.js

Use Three.js only when an interactive in-browser scene preview or a code-native 3D effect is valuable. It is optional, not a second mandatory renderer. Do not duplicate a Blender-built environment in Three.js without a clear reason. Three.js custom shader materials can be used for authored effects; keep renderer and shader capabilities in mind (for example, `ShaderMaterial` is tied to `WebGLRenderer`).

### 6. Encoding and audio finishing — FFmpeg

- Use FFmpeg for final encode, audio muxing, resampling, loudness checks, file validation, and creation of delivery derivatives.
- Keep a high-quality intermediate render where possible; make the final compressed MP4 from that master.
- Do not repeatedly encode a lossy MP4 between editing stages.
- Keep narration/dialogue intelligible over music and effects. Avoid clipping, abrupt audio cuts, and mismatched fade lengths.

## Pipeline stages and outputs

### Stage A — Series bible

Create and maintain:

- Series premise and logline.
- Genre, tone, target audience, and content boundaries.
- World rules and visual motifs.
- Character roster and relationship map.
- Character canonical design IDs and revision numbers.
- Location catalog and location IDs.
- Prop catalog and ownership/state rules.
- Timeline and episode chronology.
- Open mysteries, promises, and unresolved story threads.
- Visual language: palette, line style, shadow style, camera grammar, effects grammar, and typography.

Output: `series/series-bible.json` plus a readable `series/series-bible.md`.

### Stage B — Story and episode plan

A short episode must have:

1. **Hook:** a visual, emotional, or story question in the opening seconds.
2. **Orientation:** enough context for a returning viewer and enough clarity for a new viewer.
3. **Character intention:** the audience should understand what the main character wants in this moment.
4. **Change:** something changes by the end; do not merely repeat exposition.
5. **Payoff:** deliver a reveal, decision, emotional beat, discovery, or reversal.
6. **Next-part pull:** end with a meaningful unanswered question or impending choice, not an arbitrary cut.

A part should feel like a complete miniature dramatic unit while still advancing the series. Do not force every ending into a fake cliffhanger. Use a satisfying micro-payoff plus one unresolved thread.

Output: `episodes/ep-XXX/episode.json`, script, dialogue, beat sheet, and continuity update proposal.

### Stage C — Storyboard and shot design

Create a shot list before animation code. Every shot must specify:

- `shotId` and scene ID.
- Start frame and duration in frames.
- Dramatic purpose and audience information.
- Shot size (extreme close-up, close-up, medium, full, wide, insert, etc.).
- Camera angle and movement.
- Composition and focal point.
- Character pose, eyeline, expression, and action.
- Background/midground/foreground layers.
- Light direction, key/fill/rim strategy, and atmosphere.
- Dialogue, mouth/viseme timing, and sound cue IDs.
- Transition in/out and match-cut requirements.
- Continuity dependencies and any asset changes.

Use a mix of shot scales. Do not hold a single static medium shot for the entire dialogue. Use inserts for meaningful props, reaction close-ups for emotional turns, and wider views when spatial orientation matters.

### Stage D — Character and environment code generation

For each character, produce:

- Canonical silhouette SVG or procedural mesh source.
- Layer/group hierarchy.
- Rig anchor map.
- Pose library and expression library.
- Mouth/viseme set.
- Costume and accessory layer definitions.
- Palette and shader/material tokens.
- Idle/action motion rules.
- Design revision and continuity notes.

For each location, produce:

- A procedural Blender scene script or code-authored vector environment.
- A depth-layer map.
- Camera-safe composition markers.
- Lighting rig and palette.
- Reusable props and state variables.
- Variants for time of day or weather, if needed.

### Stage E — Animation

Animate characters and camera on different cadence rules:

- Character acting can use limited animation (commonly twos or threes) to preserve the anime feel.
- Camera movement, depth parallax, light sweeps, and atmospheric drift should be evaluated at every output frame for smoothness.
- Use ones for fast action accents, impact anticipation/reaction, fast hand gestures, and very brief smear/impact poses.
- A held pose must still feel alive through controlled secondary motion: breathing, hair sway, cloth settling, eye movement, subtle weight shifts, and light/environment changes.
- Do not add secondary motion everywhere. It should be motivated by wind, movement, breath, gravity, or emotion.

### Stage F — Composite and sound

- Compose 2D character layers and 3D scene passes with consistent depth ordering.
- Use occlusion intentionally: foreground elements may cross in front of a character, but must not obscure eyes, mouth, or important hand action accidentally.
- Add subtitles/captions only when useful; keep them away from UI-obstructed top/bottom regions and important faces.
- Sync dialogue, mouth shapes, effects, and camera emphasis to the same frame timeline.
- Use audio fades and ambience beds to avoid dead silence unless silence is a deliberate dramatic beat.

### Stage G — Quality assurance and delivery

Run the checks in `references/rendering-and-qa.md`. Deliver source, manifest, rendered MP4, captions if present, poster frame, and a concise QA report. Record any known limitations; never claim a visual check was completed unless frames were actually inspected.

## Visual direction: what makes it anime rather than generic 3D

### Character design

- Establish an instantly readable silhouette at phone-screen size.
- Prioritize face readability: eye placement, brow direction, mouth shape, head angle, and gaze.
- Build hair as deliberate masses and strands, not noisy particle-like geometry.
- Use line weight hierarchies: silhouette line, structural line, and small detail line.
- Use cel-shadow shapes with clear design intent. Avoid random gradients on every surface.
- Use limited, controlled highlights on eyes, hair, and fabric.
- Keep costume details consistent and motivated by character identity or world-building.
- Make hands readable in close-up; use clear finger silhouettes and prop grips.

### 2.5D environment design

Use layers with different depth values:

1. Distant sky/atmosphere.
2. Far silhouettes (mountains, skyline, distant buildings, trees).
3. Midground architecture and large objects.
4. Character stage plane.
5. Foreground occluders (rails, leaves, door frames, particles, fabric edges).
6. Screen-space effects and typography.

Create parallax by moving the camera relative to depth-separated planes or by evaluating layer transforms with explicit frame curves. Do not simply move every layer horizontally by unrelated amounts. Camera motion should reveal spatial relationships and support emotion.

### Lighting and color

- Choose a key-light direction and keep it consistent within a scene.
- Use rim light to separate silhouette from the background, not as a universal glow outline.
- Use practical motivated sources: window, moon, streetlamp, sign, phone screen, firelight, etc.
- Use cool/warm contrast intentionally; preserve character palette identity.
- Use atmosphere to separate distance layers; do not cover the scene in fog by default.
- Reserve high-saturation accent colors for story-relevant elements.
- Keep blacks readable; do not crush important hair/clothing detail into one silhouette.

### Camera language

- Use controlled dolly, truck, pan, tilt, orbit, crane, push-in, pull-back, and rack-focus equivalents.
- Use camera easing with anticipation and settling, not constant linear movement.
- Use parallax and perspective to create depth; avoid seasick camera movement.
- Keep the subject's eyeline and screen position intentional.
- Use motion blur sparingly and only when the motion justifies it. Avoid smearing faces or dialogue text.
- Use depth of field only when it supports focus. Keep phone-sized character eyes and subtitles crisp.
- Do not animate the camera just to make the frame appear busy.

## Animation rules

### Timing and exposure

- The output timeline is frame-based. At 30 fps, a drawing held for 2 frames changes 15 times per second; a drawing held for 3 frames changes 10 times per second.
- Use twos as the default for character motion; use threes for calm holds; use ones for brief accents.
- Camera moves stay smooth at 30 fps unless the desired style explicitly calls for staccato movement.
- Dialogue should have clear pose beats: anticipation, speaking pose, listening/reaction pose, and release.
- Favor pose-to-pose animation with strong key poses, clean breakdowns, and controlled in-betweens.
- Use easing that matches weight and intent. A head turn, a blink, a falling object, and a camera push should not share the same generic ease curve.

### Acting and secondary motion

- Give every action an intention and a readable silhouette.
- Use anticipation before large actions and follow-through afterward.
- Keep the center of gravity and foot placement believable, even in stylized animation.
- Offset hair, sleeves, straps, and accessories slightly after torso movement; do not make every part move at the same time.
- Blinks should support thought and emotion; avoid evenly spaced mechanical blinking.
- Eye direction should lead or follow a head turn according to the acting beat.
- Mouth motion should follow phoneme/viseme timing when dialogue is present; do not flap randomly.
- Reuse idle motion only as a baseline. Add shot-specific performance so recurring characters do not feel like looping puppets.

### Effects

Allowed code-authored effects include speed lines, controlled smear shapes, impact frames, wind arcs, dust puffs, sparks, rain streaks, snow, petals, embers, magic sigils, energy ribbons, light rays, and distortion shaders. Each must have a specific source, direction, scale, and time window. Effects must never replace character action or story clarity.

## 2.5D character rig specification

A typical SVG character rig should include these groups (adapt as needed):

```text
character-root
├── shadow-contact
├── prop-back
├── hair-back
├── body
│   ├── torso
│   ├── neck
│   ├── arm-far
│   │   ├── upper-arm
│   │   ├── forearm
│   │   └── hand
│   ├── legs
│   └── costume-details
├── head-rig
│   ├── face-base
│   ├── ear-near
│   ├── ear-far
│   ├── eye-left
│   ├── eye-right
│   ├── brow-left
│   ├── brow-right
│   ├── nose-shading
│   ├── mouth
│   └── hair-front
├── arm-near
│   ├── upper-arm
│   ├── forearm
│   └── hand
├── prop-front
└── effects-local
```

The hierarchy is a starting point, not a requirement to use identical anatomy for every character. A character's rig should reflect its design and the shots it needs to perform.

### Expression library

At minimum, define reusable states for:

- neutral / attentive
- curious
- uncertain
- happy / relieved
- sad / disappointed
- angry / frustrated (non-graphic, age-appropriate depiction)
- surprised
- determined
- exhausted
- speaking / listening

Each expression should specify brows, eyelids, pupils/gaze, mouth shape, head tilt, and optional cheek/shadow accents. Avoid changing only the mouth while leaving the rest of the face frozen.

### Visemes

Create a compact mouth-shape library at minimum:

- `REST`
- `MBP` (closed lips)
- `FV`
- `AA`
- `EH`
- `EE`
- `OH`
- `OO`

Map dialogue timing to visemes manually or using a supplied transcript/timing file. Do not depend on random mouth flaps. If there is no dialogue track, use a natural resting mouth and expression changes.

## Story and continuity system

### Series bible requirements

The bible is the authority for:

- premise, tone, theme, and story engine
- character identity, visual design, voice/personality notes, goals, fears, relationships, and knowledge
- world rules, geography, technology/magic rules, and timeline
- location and prop canon
- recurring motifs and visual symbols
- episode order, unresolved threads, and known facts

### Continuity ledger fields

After every episode, update:

- episode and scene where each event occurred
- character location and physical state
- current costume and accessories
- prop owner and prop condition/location
- what each character knows, suspects, or misunderstands
- relationship changes
- time of day/weather/location changes
- promises/payoffs introduced or resolved
- unresolved cliffhanger and exact next scene entry point
- canonical asset revision IDs used in the episode

Do not let characters remember information they have not learned. Do not teleport props or change costumes between adjacent shots without a cut or motivated action.

## Code architecture and recommended repository layout

```text
anime-shorts-studio/
├── package.json
├── pnpm-lock.yaml
├── tsconfig.json
├── remotion.config.ts
├── README.md
├── series/
│   ├── series-bible.json
│   ├── series-bible.md
│   ├── continuity-ledger.json
│   ├── style-guide.json
│   └── canon-history/
├── characters/
│   ├── character-index.json
│   └── <character-id>/
│       ├── character.json
│       ├── art.svg
│       ├── rig.ts
│       ├── expressions.ts
│       ├── poses.ts
│       └── design-notes.md
├── locations/
│   └── <location-id>/
│       ├── location.json
│       ├── build_scene.py
│       ├── materials.py
│       └── camera-presets.json
├── episodes/
│   └── ep-001/
│       ├── episode.json
│       ├── script.md
│       ├── storyboard.md
│       ├── shots/
│       ├── dialogue.json
│       ├── audio-cues.json
│       └── continuity-update.json
├── src/
│   ├── index.ts
│   ├── Root.tsx
│   ├── compositions/
│   ├── timeline/
│   ├── art/
│   ├── characters/
│   ├── camera/
│   ├── effects/
│   ├── audio/
│   ├── captions/
│   ├── compositor/
│   ├── schemas/
│   └── utils/
├── blender/
│   ├── build_episode.py
│   ├── render_shot.py
│   ├── scene_common.py
│   ├── materials/
│   └── passes/
├── scripts/
│   ├── validate.ts
│   ├── render.ts
│   ├── make-contact-sheet.ts
│   ├── inspect-render.ts
│   └── package-video.ts
├── templates/
├── renders/                 # generated; do not hand-edit
│   └── ep-001/
│       ├── blender-passes/
│       ├── preview/
│       └── final/
└── reports/
    └── ep-001-qa.json
```

Do not create every directory before it is needed. Start with the smallest useful skeleton, then grow it as the production requires.

## Core data contracts

Keep the episode manifest as the source of truth for frame ranges. Never maintain duplicate, conflicting timings in different files.

### Time model

- Use integer frame indices as the canonical time unit.
- `startFrame` is inclusive.
- `endFrame` is exclusive.
- `durationFrames = endFrame - startFrame`.
- Use seconds only for human-readable script notes and convert to frames once during planning.
- Use a consistent frame rate across the complete episode and all Blender passes.

### Example TypeScript contracts

```ts
export type Vec2 = readonly [number, number];
export type Vec3 = readonly [number, number, number];

export interface EpisodeManifest {
  id: string;
  seriesId: string;
  part: number;
  title: string;
  width: 1080;
  height: 1920;
  fps: 30;
  durationFrames: number;
  canonRevision: string;
  previousPartId?: string;
  nextHook: string;
  scenes: SceneManifest[];
}

export interface SceneManifest {
  id: string;
  startFrame: number;
  endFrame: number;
  locationId: string;
  timeOfDay: string;
  shots: ShotManifest[];
}

export interface ShotManifest {
  id: string;
  startFrame: number;
  endFrame: number;
  purpose: string;
  shotSize: string;
  camera: CameraTrack;
  characterTracks: CharacterTrack[];
  environmentState: Record<string, unknown>;
  effects: EffectTrack[];
  dialogueCueIds: string[];
  audioCueIds: string[];
  transitionIn?: string;
  transitionOut?: string;
}

export interface CameraTrack {
  projection: "perspective" | "orthographic";
  keyframes: Array<{
    frame: number;
    position: Vec3;
    target: Vec3;
    roll?: number;
    focalLength?: number;
    easing?: "linear" | "smooth" | "easeIn" | "easeOut" | "easeInOut";
  }>;
}

export interface CharacterTrack {
  characterId: string;
  designRevision: string;
  startFrame: number;
  endFrame: number;
  poseKeyframes: Array<{ frame: number; poseId: string; exposure?: 1 | 2 | 3 }>;
  expressionKeyframes: Array<{ frame: number; expressionId: string }>;
  gazeKeyframes?: Array<{ frame: number; target: Vec2 }>;
  visemeTrack?: Array<{ startFrame: number; endFrame: number; viseme: string }>;
}

export interface EffectTrack {
  id: string;
  type: string;
  startFrame: number;
  endFrame: number;
  seed: number;
  params: Record<string, number | string | boolean>;
}
```

Use the JSON templates in `templates/` as initial records. Extend them only when a concrete production need appears. Avoid untyped catch-all blobs for data that should be validated.

## Deterministic animation contract

The renderer must be able to render frame 240 before frame 120 and still produce the exact same image for each frame.

### Required rules

- `visualState = evaluate(episodeData, frameNumber)` must be a pure calculation wherever practical.
- Use absolute frame time, not accumulated `deltaTime`.
- Seed procedural noise/particles from stable IDs, such as `hash(episodeId + shotId + effectId)`.
- Never use unseeded `Math.random()` in the render path.
- Do not use `Date.now()`, `performance.now()`, `requestAnimationFrame()`, `setInterval()`, or `setTimeout()` to animate a frame.
- Do not use CSS animations, keyframes, or transitions as the animation source for final renders.
- Do not let a physics simulation depend on whichever frame happened to render previously. Bake it to a versioned cache or calculate it from a fixed initial state and frame index.
- Ensure all fonts, SVGs, shaders, meshes, and audio are ready before the renderer captures a frame.
- Render the same sample frame twice and compare outputs. If a frame changes unexpectedly, find and remove the nondeterministic dependency.

### Frame-derived animation example

```tsx
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

export const CameraPush = () => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, 45], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const scale = 1 + 0.12 * progress;
  const y = interpolate(progress, [0, 1], [20, -12]);

  return (
    <AbsoluteFill
      style={{
        transform: `translateY(${y}px) scale(${scale})`,
        transformOrigin: "50% 50%",
      }}
    />
  );
};
```

### Seeded procedural value example

```ts
export function hashString(input: string): number {
  let hash = 2166136261;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function seededUnit(seed: number, index: number): number {
  let x = (seed ^ Math.imul(index + 1, 0x9e3779b1)) >>> 0;
  x ^= x >>> 16;
  x = Math.imul(x, 0x7feb352d);
  x ^= x >>> 15;
  x = Math.imul(x, 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}
```

Seed once per stable effect identity, then derive particle positions from particle index and frame. Do not regenerate the entire particle system with a new seed each render.

## Rendering and performance rules

- Render Blender scene passes as image sequences or other lossless intermediates, keyed by episode, shot, render settings, and asset revisions.
- Reuse environment geometry, character rigs, materials, and shader programs across shots when the art direction allows it.
- Use instancing for repeated geometry such as distant windows, leaves, stars, or debris; keep repeated elements story-motivated.
- Use low-cost previews first: lower sample counts, reduced resolution, fewer volumetric samples, and simplified effects. Final settings must be stored in a render profile.
- Keep character face and hands at sufficient pixel density for vertical 1080 × 1920 output.
- Use layer compositing to avoid rerendering expensive backgrounds when only a mouth or subtitle changes.
- Cache generated geometry and simulations with revision keys; invalidate caches when the source code, seed, frame range, or relevant settings change.
- Do not rely on GPU-specific nondeterministic results when a deterministic CPU or baked output is available and acceptable.

## Quality standard: reject these results

Reject and repair any shot with:

- generic floating primitives that do not support the story
- placeholder character faces, unreadable hands, or unstable anatomy
- character identity drift (face, hair, clothing, colors, proportions)
- camera motion that is too fast, aimless, or disconnected from the beat
- depth layers that slide independently without spatial logic
- flat staging with no foreground/midground/background separation
- accidental clipping, intersection, z-fighting, broken silhouettes, or depth-order errors
- inconsistent key-light direction within a continuous scene
- flickering, temporal popping, unseeded particle changes, or frame-order dependence
- lip-sync that ignores dialogue timing
- subtitles covering faces or important action
- music/effects that bury dialogue or clip
- abrupt cut boundaries, audio pops, missing frames, or black frames
- an episode ending that has no payoff or meaningful next-part pull

## Content, rights, and platform rules

- Keep stories and art original. Do not copy existing anime IP, character designs, logos, signature costumes, or scene compositions.
- Use music, sound effects, fonts, and voice recordings only when created by the user or properly licensed for the intended publishing use.
- Do not paste copyrighted lyrics or long passages into captions or dialogue.
- Keep action stylized and non-graphic. Do not add gore or gratuitous injury detail for visual impact.
- Recheck YouTube's current Shorts upload requirements and music/copyright guidance at publishing time.
- Before publishing, inspect audience and visibility settings. YouTube currently notes that uploads by creators aged 13–17 default to private; do not assume an upload is public.
- Remotion has its own license. Its current FAQ says individuals may qualify for free use (including commercial use), but read the terms and recheck eligibility before using it as part of a rendering product/service.
- Never promise monetization, reach, virality, or platform approval.

## Required deliverables for an episode request

Unless the user asks for a smaller deliverable, produce:

1. `episode.json` — validated timing and shot manifest.
2. `script.md` — dialogue and action with timestamps or frame references.
3. `storyboard.md` — shot-by-shot intent, composition, and camera direction.
4. Code-authored character/environment source files needed by the episode.
5. Renderable Remotion composition and Blender scripts needed by the selected shots.
6. `continuity-update.json` — canon state after the episode.
7. `qa-report.json` — checks run, defects found, and pass/fail status.
8. Final MP4 and optional captions/poster frame when rendering is requested and tools are available.

## Definition of done

An episode is complete only when:

- its story beat is understandable without relying on a paragraph of explanation;
- recurring characters match their canonical designs;
- all scene/shot frame ranges are valid, non-overlapping where they should be, and cover the intended duration;
- the character animation feels intentionally limited while cameras and depth motion remain smooth;
- the 2.5D depth composition reads clearly on a phone screen;
- all visuals are code-authored and no image/video generation model was used;
- repeated renders of the same frame are visually stable;
- the final file has the expected frame size, frame rate, duration, audio, and codec;
- QA findings and continuity updates are saved.

## References

- Remotion basics: https://www.remotion.dev/docs/basics
- Remotion `useCurrentFrame` / interpolation: https://www.remotion.dev/docs/interpolate
- Remotion spring: https://www.remotion.dev/docs/spring
- Remotion deterministic animation guidance: https://www.remotion.dev/docs/troubleshooting/css-animations
- Remotion flickering guidance: https://www.remotion.dev/docs/flickering
- Remotion render CLI: https://www.remotion.dev/docs/cli/render
- Three.js WebGL renderer: https://threejs.org/docs/pages/WebGLRenderer.html
- Three.js shader material: https://threejs.org/docs/pages/ShaderMaterial.html
- React Three Fiber API: https://r3f.docs.pmnd.rs/api/canvas
- Blender Python render operators: https://docs.blender.org/api/current/bpy.ops.render.html
- Remotion license FAQ: https://www.remotion.dev/docs/license/faq
- Remotion terms: https://www.remotion.dev/docs/terms
- YouTube Shorts upload guidance: https://support.google.com/youtube/answer/12779649

See the accompanying `references/` documents for deeper architecture, production rules, and QA procedure.
