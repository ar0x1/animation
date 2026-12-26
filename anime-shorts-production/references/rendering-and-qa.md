# Rendering and quality assurance gates

## Render stages

1. Validate all manifests and asset references.
2. Render character design sheets and primary location/prop stills.
3. Render a timed animatic with rough audio.
4. Render a full-timing draft at reduced sampling if required.
5. Create a contact sheet containing every shot's first/middle/last frames, every key pose, every expression extreme, contact event, camera transition and cut boundary.
6. Create 100% resolution crops for face, eyes, hairline, hands, props, costume seams and typography.
7. Watch the complete draft at normal speed; repeat key actions at half speed and frame-by-frame.
8. Record defects with exact frame ranges and source causes; repair and rerender.
9. Render the final master, encode once for delivery, and inspect the actual exported MP4 end-to-end.
10. Listen to the complete exported audio and verify the license manifest.
11. Update continuity and generate an evidence-based QA report.

A contact sheet is only a still-image overview. It cannot establish animation fluency.

## Critical failures — automatic fail

- wrong content direction or accidental reuse of the diagnostic story as channel canon;
- output includes 2D-only or full-3D alternatives instead of the selected 2.5D deliverable;
- image/video generation model used;
- face feature floats, slides, intersects or changes scale unexpectedly;
- visible faceted silhouette on a hero close-up;
- broken anatomy, joint gaps, finger collisions, invalid hand/prop grip;
- planted foot sliding, character skating or floating without a motivated action;
- prop drift during grip or object intersection;
- unintended camera jerk, stepping, jitter, focal target jump or crop of key action;
- visible z-fighting, wrong occlusion, flicker, temporal shimmer or frame-order dependence;
- unlicensed or unverifiable audio;
- missing/black/frozen frames, corrupted MP4, incorrect timing or broken audio tail;
- a QA claim that is not supported by recorded inspection or measurements.

## Weighted rubric (100 points)

| Category | Weight |
|---|---:|
| Story, staging and shot progression | 10 |
| Character design, topology, face and hands | 20 |
| Acting, mechanics, timing and motion fluency | 25 |
| 2.5D depth, camera and composition | 15 |
| Environment, materials, lighting and detail | 10 |
| Audio, sound design and finishing | 10 |
| Technical stability, export and reproducibility | 10 |

Target 90/100 or above and zero critical failures. The rubric does not replace visual review. Every deduction must cite shot ID/frame range and evidence.

## Automated checks

### Video integrity

- decoded frame count equals `durationFrames`;
- constant frame rate and expected resolution;
- no unintended duplicate/frozen frames;
- no unexpected black frames or single-frame flashes;
- repeated renders of chosen frame numbers are stable;
- audio duration, channels and sample rate are correct.

### Geometry and face

- no degenerate triangles/zero-area faces;
- normals and winding are consistent;
- silhouette curvature meets target in hero close-ups;
- feature anchors stay within tolerance of the head surface;
- pupils remain inside lids across expression range;
- no joint gap or mesh intersection in key poses;
- grip anchor distance stays under the prop-contact tolerance.

### Motion

- camera position/orientation deltas have no unexplained spike;
- track velocity across adjacent keys is continuous except for intentional holds/impacts;
- stance-foot world position remains within contact tolerance;
- prop follows the hand during grip;
- no sudden expression/rig pop at shot boundaries;
- frame-difference/flicker analysis flags are visually reviewed.

Do not force every movement to have low jerk. Impacts and fast accents can be sharp. Review the context.

### Audio

- no clipping or unexpected silence;
- cues align to the event frames;
- music does not mask dialogue/foley;
- asset license records are complete and all sources were verified;
- attribution text is produced when required.

## Inspection evidence

The QA report must list:
- input commit/source revision and renderer/dependency versions;
- final output path, dimensions, FPS, frame count, duration and codecs;
- sample frame IDs and all inspected crop paths;
- motion sections watched (frame/time ranges);
- automated checks actually run and measured results;
- audio listening/rights review performed;
- each defect, source cause, patch and retest evidence;
- scores and deductions;
- unresolved limitations;
- pass/fail status.

Never set `motionReviewed=true` without watching the motion. Never set `audioRightsVerified=true` without checking every source. Never mark pass while a critical issue remains.
