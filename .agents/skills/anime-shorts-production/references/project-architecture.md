# Project Architecture and Deterministic Rendering

## 1. Preferred architecture

Use one master timeline and a limited number of specialist tools:

- TypeScript/React for manifests, schemas, orchestration, and 2D composition.
- Remotion for the frame-addressable episode timeline, sequence timing, audio, captions, rendering, and output management.
- Three.js for real 3D scene graph, camera projection, depth, materials, lights, custom shaders, and procedural effects.
- SVG/Canvas for code-authored character artwork and 2D effects. Characters become named articulated layers/planes in the 3D scene where needed.
- Blender Python optionally for complex scripted assets, rigged geometry, simulations, or offline passes. Do not use it for a shot already owned by Three.js unless a documented render-pass contract requires it.
- FFmpeg for final encode/mux/validation.

If an existing repo is already built around Blender or another capable 3D renderer, retain it rather than adding Three.js only for fashion. The acceptance requirement is real 2.5D depth and deterministic rendering, not a particular brand of tool.

## 2. Why the master clock matters

Remotion can render frames independently or out of order. Therefore animations must be pure functions of frame index. Remotion's own guidance warns against CSS animations, transitions, timers, and other stateful time sources because independently rendered frames can flicker or disagree.

Canonical time is an integer frame number. Seconds are planning notation only. Convert once with `Math.round(seconds * fps)` and store the frame index. Use start-inclusive/end-exclusive frame ranges.

## 3. Deterministic contract

`visualState = evaluateEpisode(manifest, frameNumber)` must return the same result for the same inputs.

- Use `useCurrentFrame()` and frame-derived interpolation in Remotion.
- Evaluate camera, character controls, object transforms, shaders, effects, captions, and audio from the same frame.
- Use stable seeds derived from episode/shot/effect IDs.
- Never use `Date.now()`, `performance.now()`, CSS keyframes, `requestAnimationFrame()` as an independent time base, `setInterval()`, or `setTimeout()` to determine final animation state.
- Avoid mutable accumulators and frame-order-dependent physics.
- Bake expensive simulations to versioned caches or solve from a fixed initial state deterministically.
- Await fonts, textures, SVGs, shaders, audio, and other assets before frame capture.
- Render frames out of order and compare repeated renders of the same frame.

Official references: Remotion interpolation https://www.remotion.dev/docs/interpolate and flickering guidance https://www.remotion.dev/docs/flickering.

## 4. Three.js scene evaluation

Build a scene graph with stable nodes and named IDs. Each frame evaluation should assign absolute transforms, not add deltas to old transforms. Use custom materials/shaders only where they provide a visible improvement. Three.js `ShaderMaterial` is for custom GLSL shaders with `WebGLRenderer`; verify that the renderer used by the project supports the chosen material. See https://threejs.org/docs/pages/ShaderMaterial.html.

For post-processing, keep a controlled pass order (render, outline if used, depth/atmosphere, selective bloom, colour grade, output). Do not stack many effects. See https://threejs.org/manual/pages/post-processing.html.

## 5. Remotion timeline

Remotion owns the final timeline when used. Use `Sequence` or an equivalent manifest-driven sequence and derive every value from `useCurrentFrame()`. Prefer the documented `renderMedia()` API for programmatic video rendering where compatible with the installed version: https://www.remotion.dev/docs/renderer/render-media.

## 6. Blender scripting

When Blender is selected, use Python scripts to create named collections, meshes/curves, materials, cameras, lights, and actions. Use explicit keyframes and tested interpolation modes. Ensure generation is idempotent: a second run must not duplicate scene objects. Render explicit frames or a controlled range, with stable settings and versioned caches. Current API references: https://docs.blender.org/api/current/ and https://docs.blender.org/api/dev/info_quickstart.html.

## 7. Manifest validation

Validate before render:

- unique IDs and resolved asset references;
- valid frame ranges and episode duration;
- no unintended overlaps/gaps between shots;
- character/prop/location IDs match current canon;
- camera keyframes are sorted and within shot ranges;
- all animation curves have valid endpoints and interpolation settings;
- audio cues and dialogue timing fit inside the episode;
- required source assets and fonts exist;
- effects use deterministic seeds;
- resolution, FPS, and output profile are explicit.

Fail early. Do not silently replace missing assets with random geometry.

## 8. Reusable asset and cache strategy

- Version character designs, rigs, locations, shaders, and materials.
- Cache by content hash/revision, shot ID, renderer version, and render settings.
- Invalidate a cache when its source dependencies change.
- Reuse stable character rigs and scene assets across episodes.
- Keep generated renders out of source directories.
- Preserve render logs, package versions, renderer version, settings, and source revision in the QA report.

## 9. Suggested repository layout

```text
series/
characters/<character-id>/
  character.json
  art/*.svg
  rig.ts
  poses.ts
  expressions.ts
locations/<location-id>/
  location.json
  build-scene.ts|py
episodes/ep-001/
  episode.json
  script.md
  storyboard.md
  continuity-update.json
  qa-report.json
src/
  timeline/ scene/ characters/ camera/ animation/ effects/ audio/ compositing/ schemas/
scripts/
  validate.* render-preview.* contact-sheet.* motion-qa.* package-video.*
renders/ep-001/
  preview/ intermediate/ final/
```

Do not create every folder until it is needed. Keep this shape adapted to the existing repository.

## 10. Example frame evaluator

```ts
export function evaluateFrame(manifest: EpisodeManifest, frame: number) {
  const shot = findShotAtFrame(manifest, frame);
  if (!shot) throw new Error(`No shot for frame ${frame}`);

  return {
    shot,
    camera: evaluateCamera(shot.camera, frame),
    characters: shot.characterTracks.map((track) => evaluateCharacter(track, frame)),
    props: shot.propTracks.map((track) => evaluateProp(track, frame)),
    effects: shot.effects.map((track) => evaluateEffect(track, frame)),
  };
}
```

No evaluator may depend on the order in which frames were requested.
