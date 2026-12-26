# Architecture Reference

## Recommended default: hybrid offline render + deterministic composite

Use one master timeline and a small number of specialized tools:

- **TypeScript/React:** orchestration, manifests, schema validation, reusable UI and 2D layers.
- **Remotion:** exact frame timeline, episode composition, subtitles, audio synchronization, and final video rendering.
- **SVG/Canvas:** code-authored 2D anime characters, expression layers, linework, graphic effects, and typography.
- **Blender Python:** code-authored 3D sets, props, camera rigs, light rigs, depth layers, and stylized 3D render passes.
- **FFmpeg:** final encoding, muxing, audio resampling, validation, and delivery derivatives.
- **Three.js (optional):** interactive 3D previews or a specific procedural effect that is better suited to web rendering. It is not required if Blender handles the 3D work.

Do not make both Blender and Three.js mandatory for every episode. Choose one final-render owner for each 3D shot. Prefer Blender for complex offline scenes and Three.js for browser-native effects or previews.

## Why the master clock is frame-based

A final frame must be a pure function of the episode manifest and frame index. This allows render workers to request frames out of order, retry frames, compare duplicate renders, and resume interrupted exports without changing motion. Remotion explicitly warns that CSS animations, transitions, and timers are not suitable as render-time animation drivers because frames can be rendered out of order or more than once.

Canonical time is an integer frame index. Seconds are only a planning convenience. Convert a time in seconds once with `Math.round(seconds * fps)` and store the result.

## Rendering sequence

1. Validate all series, character, location, episode, and shot manifests.
2. Compute the full episode frame range and verify scene/shot coverage.
3. Run Blender build scripts idempotently.
4. Render Blender shots/passes with explicit frame numbers and versioned caches.
5. Compose SVG/Canvas characters, Blender passes, effects, captions, and audio in Remotion.
6. Render a low-quality review version.
7. Produce contact sheets and inspect start/middle/end frames and all cut boundaries.
8. Fix defects and rerender only affected shots where possible.
9. Render the final master.
10. Use FFmpeg to produce and validate the delivery MP4.
11. Save a QA report and update the continuity ledger.

## Suggested package groups

Core packages (choose compatible stable versions and commit the lockfile):

- `react`, `react-dom`, `typescript`
- `remotion`, `@remotion/cli`
- `zod` or `ajv` for runtime manifest validation (choose one primary validator)
- `three` only when required by the selected preview/3D implementation
- `@types/three` when TypeScript needs it

External tools:

- Blender with Python API
- FFmpeg

Avoid adding a large library for a problem that can be represented as a small frame-evaluation function. Keep the animation math testable without rendering.

## Example scripts

Example `package.json` scripts (adapt to the repository and installed Remotion version):

```json
{
  "scripts": {
    "typecheck": "tsc --noEmit",
    "validate": "tsx scripts/validate.ts",
    "preview": "remotion studio src/index.ts",
    "render": "tsx scripts/render.ts",
    "qa": "tsx scripts/inspect-render.ts"
  }
}
```

Illustrative render invocation:

```bash
npx remotion render src/index.ts AnimeShort dist/episode-001-master.mp4
```

The exact CLI options can vary by Remotion version; confirm them against the installed version's CLI docs before hardcoding automation flags.

## Frame evaluation

All tracks should be evaluated by a common function such as:

```ts
export function evaluateEpisodeFrame(manifest: EpisodeManifest, frame: number) {
  const scene = findActiveScene(manifest.scenes, frame);
  const shot = scene ? findActiveShot(scene.shots, frame) : null;
  if (!scene || !shot) return { scene: null, shot: null };

  return {
    scene,
    shot,
    localFrame: frame - shot.startFrame,
    camera: evaluateCamera(shot.camera, frame),
    characters: shot.characterTracks.map((track) => evaluateCharacter(track, frame)),
    effects: shot.effects.map((effect) => evaluateEffect(effect, frame)),
  };
}
```

The helpers must be pure. The same input must always return the same output.

## Error handling

- Fail validation before launching Blender or Remotion if IDs, frame ranges, or references are invalid.
- Fail the shot if a required character revision or location cannot be resolved.
- Do not silently replace missing visual assets with random geometry.
- Provide a deliberate fallback only when one is defined in the manifest.
- Preserve logs, render command, package versions, Blender version, and asset revision hashes in the QA report.


## Remotion licensing note

Remotion is source-available but is governed by its own proprietary Remotion License; do not describe it as OSI-approved open-source software. Its current license FAQ says an individual may qualify for the Free License for personal or commercial use, and organizations/teams of up to three people may also qualify, subject to the terms. Recheck the current license before changing the workflow into a product or service that renders videos for other users: https://www.remotion.dev/docs/license/faq and https://www.remotion.dev/docs/terms.
