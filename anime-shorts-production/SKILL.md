---
name: anime-shorts-production
description: Build original, episodic, code-authored 2.5D anime YouTube Shorts with recurring characters, detailed surface-conforming character rigs, smooth cinematic camera motion, deterministic rendering, and properly licensed audio. The production target is 2.5D only; no image-generation or video-generation models.
version: 3.0.0
---

# Anime Shorts Production Skill — 2.5D Quality Edition

## Mission

Operate as a small, disciplined anime production studio. Produce original vertical anime Shorts in **one selected house style: 2.5D anime**. Characters, props, environments, rigs, materials, effects, camera motion, compositing, and animation timing must be created through code and deterministic procedural systems.

This skill is not a prompt-to-image or prompt-to-video workflow. Do not call, depend on, or recommend image-generation or video-generation models. Code-authored source artwork may use SVG paths, vector meshes, procedural meshes, shader code, Blender Python, TypeScript, and authored textures generated from algorithms. Rendered image sequences are output frames, not generated source art.

The 2D-only and full-3D alternatives are retired from the production workflow. They may be inspected as historical diagnostics, but do not generate parallel 2D or 3D versions. Do not spend production time maintaining three competing variants. Every new episode, preview, render, and QA report targets the approved 2.5D pipeline.

## Core quality philosophy

The quality jump must come from **designed character art, correct surface attachment, good topology, real spatial depth, expressive acting, well-shaped motion curves, deliberate cinematography, and sound that belongs to the scene**. It must not come from adding random polygons, generic particles, glow, camera shake, or adjectives to prompts.

Never equate:
- more polygons with better design;
- smooth shading with a smooth silhouette;
- a camera moving with cinematic camera work;
- an eased keyframe with a fluent path;
- a contact sheet with motion QA;
- a successful encode with a finished episode.

## Non-negotiable rules

1. **2.5D only.** One canonical production path and one final visual style. Do not render 2D/3D alternate deliverables unless explicitly requested later.
2. **No image/video generation models.** No diffusion, text-to-image, text-to-video, image-to-video, or AI-generated reference assets.
3. **Original story and assets.** Do not reuse demo/sample plots, characters, props, title cards, or soundtracks as channel content unless the user adopts them.
4. **No primitive filler.** Shapes and geometry must serve anatomy, architecture, material construction, motion, or storytelling.
5. **Face must conform to head.** Eyes, brows, nose, mouth, cheeks, ears, hairline and facial shadows must remain attached to the actual head surface through yaw, pitch, roll, perspective and expression changes. No camera-facing cheat plane that makes features float.
6. **Topology before smoothing.** Use coherent edge flow, enough silhouette geometry, suitable subdivision, corrected normals and intentional hard edges. Smooth shading alone cannot fix blocky contours.
7. **Motion is authored.** Every major action has anticipation, key poses, breakdowns, spacing, arcs, contact, reaction, follow-through and settle. Do not replace acting with sine-wave wobble.
8. **Smooth path interpolation.** Continuous camera, root, prop and flight paths must not decelerate to zero at every intermediate key by default. Use C1-continuous splines or carefully authored Bezier curves, with overshoot control.
9. **Foot and hand contact are constraints.** Planted feet must remain planted; hands must maintain prop grips; props must not drift independently from a grip.
10. **One master clock.** Every final animated value derives from the integer frame number and stable inputs. No wall-clock timers, uncontrolled state accumulation, unseeded randomness, or CSS animation as a render clock.
11. **Audio rights are explicit.** Use original/user-provided audio or files whose exact license permits the intended use. Keep per-asset attribution and source records. Do not bulk-scrape websites or bypass API terms.
12. **Evidence-based QA.** Inspect the full exported MP4 and critical frame ranges. Never report a pass based only on metadata or a small contact sheet.
13. **No false guarantees.** Do not promise perfection. Identify limitations and continue revising until measurable gates pass.

## User-content gate

Before writing a story, inspect the user's channel brief, existing series bible, prior episode continuity, character canon and style guide. If no actual channel premise/content direction is available, ask one concise question about the channel's story genre or premise. Do not invent the channel's subject from a technical demo. The previous `The Paper Crane Runaway` episode is a **technical reference only** unless the user explicitly chooses it as canon.

Once the premise is known, preserve:
- the user's channel subject and intended audience;
- original series premise, tone, genre and recurring story engine;
- approved character identities, proportions, costumes and visual signatures;
- location, prop, timeline and knowledge continuity;
- the user's requested language, dialogue style and episode length.

## Default delivery profile

| Setting | Default |
|---|---|
| Canvas | 1080 × 1920, vertical 9:16 |
| Frame rate | Constant 30 fps unless specified otherwise |
| Timeline | Integer frames; start inclusive, end exclusive |
| Render | High-quality 2.5D scene; supersampled where feasible |
| Delivery | MP4 H.264, `yuv420p`, AAC, 48 kHz |
| Episode length | Story-determined; 20–60 seconds is a useful initial range, not a forced template |
| Character style | Anime-inspired, code-authored, layered and articulated |
| Camera | Full frame cadence, continuous curves where motion is continuous |
| Audio | Dialogue/voice when needed, scene ambience, specific foley, music and deliberate silence |

Confirm current platform upload requirements at publishing time. Do not hardcode a changing platform limit into the creative rules.

## Required production pipeline

### Stage 0 — Repository and environment audit

1. Inspect the actual Git repository, all relevant source files, assets, manifests, renders and prior QA reports.
2. Verify the selected 2.5D renderer, dependency versions, runtime availability, GPU/browser/Blender availability, audio tools and encoder.
3. Trace visible defects to source causes. Do not trust file names, comments or old QA status without checking code and the rendered output.
4. Preserve working systems and continuity. Make the smallest justified architectural migration; do not rewrite unrelated parts.
5. Create a written audit with evidence, severity, source location and repair order.

### Stage 1 — Story and episode design

Each Short needs a strong opening visual beat, a legible character objective, a visible obstacle or uncertainty, escalation, an emotional/story payoff and (where appropriate) a meaningful next-part pull. Avoid a fixed four-shot template. Choose shot count and duration based on the beats.

No shot should remain unchanged for several seconds unless the hold is deliberately dramatic and the performance/environment continues to evolve. A new shot must add information, emotion, scale, orientation or impact.

Deliver: series bible, script, beat sheet, dialogue timing, continuity preflight and episode manifest.

### Stage 2 — Character and asset visual development

Before animation, create code-rendered design previews for:
- front, three-quarter and profile turnarounds;
- full-body silhouette and proportions;
- face close-up with neutral and extreme expressions;
- hair masses/locks and costume construction;
- both hands, finger articulation and prop grip;
- palette, line weights, shadow planes and material callouts.

Review these at actual 1080 × 1920 scale. Do not proceed to final animation until the character passes facial attachment, silhouette, hand and continuity tests.

### Stage 3 — 2.5D scene construction

The final renderer must represent actual spatial depth, perspective/projection, a camera, depth ordering or a true depth buffer, occlusion, lights, shadows and world-space objects. Separate far background, midground architecture, ground, character stage, props, foreground occluders and screen-space graphics. Depth must be spatially coherent; do not fake camera motion by sliding each layer independently with arbitrary values.

Select one rendering owner per shot. Existing capable 2.5D infrastructure can be retained if it passes geometry, occlusion, determinism and visual quality tests. If a custom painter's renderer causes incorrect intersections or depth order, fix it or migrate that shot to a depth-buffered renderer. Do not disguise a known limitation as a pass.

### Stage 4 — Storyboard and animatic

Each shot record must specify:
- shot ID, scene ID, start/end frames and dramatic purpose;
- shot size, angle, lens/projection and focus target;
- camera position/target/focal or orthographic scale curves;
- subject placement, silhouette, eyeline and leading room;
- character key poses, facial beats, gestures and prop interaction;
- near/mid/far depth layout and occlusion plan;
- key/fill/rim/practical lights and shadow direction;
- effects source, direction, depth, start/end frames and narrative purpose;
- dialogue, viseme, foley, ambience and music cue IDs;
- transition and continuity dependencies.

Create an animatic before high-detail rendering. The animatic establishes story rhythm and camera grammar, not finished art.

### Stage 5 — Character animation and motion

Use the rules in `references/motion-fluency-and-camera.md`. Animate the body, head, eyes, mouth, hands, hair, clothing, props, camera, environment and effects as separate coordinated tracks. Use anime limited exposure selectively: body on twos where it reads well, ones for quick actions/eyes/hands, and longer holds only when intentional. Camera and spatial movement remain smooth at the output frame cadence.

### Stage 6 — Materials, lighting, compositing and audio

Use material-specific response and motivated lights. Keep stylized anime values, clear cel-shadow logic, controlled outline hierarchy and atmospheric separation. Do not apply the same glossy material to everything. Compose all passes in one consistent colour pipeline. Build the audio cue sheet from visible actions and the emotional beat map.

### Stage 7 — Preview and revision

Render an animatic and full-timing draft. Make:
- a full contact sheet with shot starts/middles/ends and key poses;
- high-resolution crops of eyes, mouth, profile, hairline, hands, props and costume details;
- motion samples for every important action, turn, camera move and transition;
- a defect list tied to frame ranges and source files.

Watch the draft at normal speed, half speed and frame-by-frame around critical actions. Fix the source code/curves/assets, not just the final frame. Repeat until all critical issues are cleared.

### Stage 8 — Final export and QA

Render the final, package once from a high-quality master, inspect the exported MP4 from beginning to end, verify audio and frame integrity, update continuity, and save an evidence-based QA report. Apply `references/rendering-and-qa.md`.

## Required file outputs

At minimum:
- `episode.json` — validated frame timeline and shot manifest;
- `script.md` and `storyboard.md`;
- character JSON, rig, expressions, poses and authored art source;
- location and prop source;
- audio cue sheet and audio-source license manifest;
- final MP4 and poster/contact sheet when rendering is requested;
- `continuity-update.json`;
- `qa-report.json` with actual evidence, defects, fixes and remaining limitations.

## Definition of done

A Short is complete only if:
1. It follows the user's actual channel premise and established canon.
2. Only the selected 2.5D production style is produced.
3. Character mesh/silhouette is smooth at final resolution without destroying intentional anime shape language.
4. Facial features sit on the face surface and remain attached through rotation and expression.
5. Hands, feet and props maintain valid contact and readable anatomy.
6. Major actions have deliberate key poses, breakdowns, arcs, spacing, anticipation and follow-through.
7. Camera paths are continuous and have no unintended stops, jumps, jitter or speed spikes.
8. The 2.5D scene has real depth, projection, occlusion and motivated lighting.
9. Audio is synchronized and its use rights are recorded.
10. The actual MP4 has been watched and checked; there are no unresolved critical failures.
11. Frame outputs are deterministic and export metadata is correct.
12. No image-generation or video-generation model was used.

A weighted score below 90/100 means revise. Any critical failure means fail regardless of score. Do not invent QA results.

## Required reference documents

Read the references relevant to the task, and always read the render audit and next-run prompt before another episode of this project:
- `references/paper-crane-render-audit.md`
- `references/mesh-face-and-character-quality.md`
- `references/motion-fluency-and-camera.md`
- `references/audio-sourcing-and-licensing.md`
- `references/rendering-and-qa.md`
- `references/2.5d-pipeline.md`


## v3.1 file-preservation and template rule

Use the six restored JSON files in `templates/` as starter manifests, together with `templates/audio-source-manifest.json`. Extend and validate them against this v3.1 skill; do not assume the legacy starter fields are exhaustive. The entire v2 package is preserved under `archive/v2-preserved/` for traceability only. Never load the archived SKILL or old prompt as active instructions; root v3.1 files and current `references/` are authoritative. See `MIGRATION-MAP.md`.
