# Next-run implementation prompt — 2.5D quality repair

You are working in my existing GitHub repository `https://github.com/ar0x1/animation`. Install/use the upgraded `anime-shorts-production` skill v3 in `.agents/skills/anime-shorts-production/`. Read `SKILL.md` and every reference in that folder before coding. Inspect the complete repository and the actual uploaded 2.5D reference output, then implement the source-level fixes below. Do not stop after rewriting instructions or producing a plan.

## Target decision — strict

- **Keep 2.5D only.** The selected target is `ep-001-paper-crane.mp4` and the corresponding `src/` 2.5D renderer, scene assets, character rig and animation timeline.
- The 2D and full-3D MP4s/contact sheets are comparison-only diagnostics. Do not generate new 2D or full-3D deliverable variants, do not maintain three renderer branches, and do not use them as the art direction.
- Preserve the current original 2.5D story/character data as a technical test fixture only. Do not assume `Nia of the Rooftop Garden` is my actual channel's long-term content unless I explicitly adopt it. Do not make up channel content. You may use the existing episode for character/renderer regression tests while keeping the production story gate intact.
- No image-generation or video-generation models. All visual assets and changes must be authored in code.

## Inspect the actual evidence first

Review all uploaded materials and repository files: the 2.5D, 2D and 3D comparison outputs; 2.5D contact sheet; `src/character.py`; `src/animation.py`; `src/engine3d.py`; `src/assets.py`; `src/render_episode.py`; `src/audio.py`; `characters/nia/character.json`; `series/style-guide.json`; episode manifest, script, storyboard, continuity and QA reports.

The visible defects to solve are not just “needs more detail”:
1. Face elements appear detached/float above the head and drift at three-quarter/profile angles.
2. Head, hair puffs, hairline, hands, limbs, garment panels and several props look faceted/blocky at close range.
3. Character anatomy/shape transitions and overlap need cleanup; hands and prop grips need readable construction.
4. Several actions feel mechanical or under-acted. Improve body mechanics, center-of-mass shifts, foot planting, reach/catch contact, facial acting, eye leads, overlap and follow-through.
5. Motion paths repeatedly slow or stop at intermediate keys. Inspect the actual `track()` easing logic before changing motion.
6. Camera movement needs continuous position and target curves, intentional acceleration/deceleration and settle, not key-to-key stop-start motion or random wobble.
7. The finale/action staging and frame composition should keep all story-critical characters/props visible and not crop key beats.
8. Add detailed, scene-motivated audio from appropriately licensed sources; do not use unlicensed anime/commercial music or sounds.

## Mandatory implementation work

Before editing manually, review the guarded patch helper at `scripts/apply_2_5d_source_repairs.py`. If and only if its exact source markers match the current repository, run it from the repository root and inspect the complete diff. Then run `scripts/test_2_5d_repairs.py`. The helper upgrades the surface-attached face mapping, selective tessellation and the continuous path evaluator; it is not a substitute for the remaining work below or for visual review. If any marker differs, stop and adapt the fix to the current source rather than forcing a textual patch.

### A. Facial attachment — highest priority

Replace the camera-facing `52%` face cheat-plane in `src/character.py` with a surface-conforming face coordinate system derived from the actual head mesh/ellipsoid. Every feature must be evaluated on the head surface plus a tiny controlled offset along the local surface normal. Maintain correct local tangent directions for eye/mouth discs and linework. Correct the orientation through yaw, pitch and roll. Facial elements must not float, intersect, pop, or slide when the head turns. Add unit/regression tests that sample front, three-quarter, profile, tilted and expressive poses.

### B. Geometry and silhouette refinement

Inspect every hero asset and use smooth authored curves/meshes with topology appropriate to its shape. Increase tessellation selectively where silhouette curvature or close-up detail requires it. Improve head rings, hair surface/locks, puffs, eyelids, hands/fingers, arm/leg tubes, torso/costume and important props. Use smooth shading where appropriate, and retain deliberately sharp anime/cel-shaded forms and origami folds where they are part of the design. Do not merely increase face count everywhere. Preserve topology quality, normals, clean intersections, line quality and stable detail at 1080×1920. Use adaptive detail by shot distance if necessary.

### C. Motion fluency and body mechanics

Inspect all root, camera and prop curves. Implement a C1-continuous cubic Hermite/Bezier or shape-preserving spline evaluator for continuous paths. Do not apply a stop-at-every-key smoothstep independently to every segment. Preserve intentional holds and sharp action accents. Prevent unwanted spline overshoot on monotonic tracks. Use channel-specific cadence: eyes/hands/props/fast actions on ones where needed; body on twos only where it reads; camera and spatial paths evaluated at every output frame.

Improve the run/duck/slip/leap/catch/landing performance with strong key poses and breakdowns, correct weight transfer, counter-rotation, arcs, foot contact/IK or world-space foot locks, planted-foot anti-skate, reach timing, grip closure and prop attachment. Make hair, puffs, apron ties and loose cloth follow through with deterministic delayed/damped motion. No generic sine-wave idle to fake life.

### D. Cinematic camera and 2.5D staging

Keep real 2.5D depth and the single selected renderer path. Refine spatial layout, foreground occlusion, lens, focus, camera target and projection. Camera paths must be continuous, motivated and readable in vertical framing. Measure position/orientation velocity, acceleration and unexpected jerk; flag and visually inspect spikes. Keep face/hands/story-critical prop inside safe framing. Avoid seasick movement, unnecessary camera shake, fake parallax and camera motion that merely hides weak character acting.

### E. Materials, lighting and environments

Refine materials so paper, cloth, hair, skin, painted metal, wood, tile, wet surfaces, leaves and glass read differently. Add detail that survives final output pixels. Use proper contact/cast shadows, AO where useful, stable reflections, motivated key/fill/rim/practical light, atmosphere and colour hierarchy. Fix banding, aliasing and shimmering. Do not bury geometry defects under bloom, grain, blur or glow.

### F. Licensed audio source library

Create an audio discovery and rights workflow. Search for action-specific sounds (paper wing flutter, light footsteps on tile, cloth movement, pot/chain creak, wet slip/splash, droplets, paper landing, bird chirp, rooftop morning ambience and a fitting original/appropriately licensed music bed). Prefer CC0 or clear CC BY assets whose exact file license supports the intended use. Verify the license on the originating asset page, author, title, source URL, exact license/version, attribution text, download date and checksum. Save these in `audio/sources.json` and keep the actual source file locally.

Do not “scrape every website.” Use permitted search/API endpoints and respect rate limits/terms. Openverse explicitly warns that its displayed license metadata must be verified at the source. Freesound's free API is limited to non-commercial use unless separately licensed; do not use its API for a commercial workflow without permission. Reject NC content for monetized/commercial use, reject unclear rights, and do not edit ND content. If a sound is unsuitable, synthesize an original substitute. Never download or use anime OSTs, commercial songs or ripped media audio.

### G. Robust render and QA

Create a design review, animatic, draft and final render. Inspect:
- face crops through all head angles and expressions;
- hands, fingers and every prop contact;
- hair/clothing silhouettes in motion;
- all key poses, action transitions and shot boundaries;
- every critical camera move at normal speed, half speed and frame-by-frame;
- full episode from the exported MP4, not only source frames;
- the full audio mix on headphones and phone-speaker emulation if available.

Run frame count, frame duplicate/freeze, black-frame, flicker/temporal shimmer, audio peak/loudness, sync and metadata checks. Compare repeated renders of the same frame. Every defect must have a shot ID, frame range, source cause, repair, and retest result. QA is fail until all critical failures are fixed. Target 90/100 or above with zero critical failures.

## Deliverables

1. Updated `.agents/skills/anime-shorts-production/` including the v3 skill and reference docs.
2. Actual repaired 2.5D source code (not documentation-only), tests and render scripts.
3. Updated character/rig and motion data, if the repairs require it.
4. Verified audio-source manifest and attribution notes.
5. Updated episode/staging data and a real 2.5D draft/final MP4 if the environment supports it.
6. Full contact sheet, detail crops, motion-QA results, `qa-report.json` and continuity update.
7. A concise change report and an honest list of anything not rendered or not verified.

Before coding, save a baseline audit. Work in a new Git branch; do not force-push or overwrite `main`. Run the available tests and a representative render after each major fix. Do not declare success because the code compiles. Do not claim perfect results. Do not stop at a polished prompt: implement the changes in the actual project.
