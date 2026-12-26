# Render audit — Paper Crane 2.5D selection

## Scope

Reviewed the user's uploaded 2.5D render `ep-001-paper-crane.mp4`, the supplied 2.5D contact sheet (`image(4).webp`), the 2D and 3D comparison videos/contact sheets, and the matching repository source in `ar0x1/animation`. The 2D and 3D versions are comparison-only; this report's target is the 2.5D version.

## Technical facts

All three uploaded comparison videos are 20.000 seconds, 1080 × 1920, 30 fps, 600 frames, H.264. The selected 2.5D output is 12,710,182 bytes. Export specifications are not the primary quality problem.

## What works in the selected 2.5D render

- The story action is readable at a high level: crane wakes, Nia follows, slips/leaps, catches it, and the garden reveals another crane.
- The vertical 9:16 composition and warm morning-after-rain palette are coherent.
- The rooftop garden has several depth-bearing objects (pergola, pots, railing, plants, puddle, city background).
- The timeline has four deliberate dramatic beats, and the source project has a reusable character rig and deterministic frame evaluator.
- The paper crane has an appropriate origami fold language. Preserve its deliberate angular facets; do not smooth the paper into a generic bird.

## Visible defects from the supplied 2.5D frames/contact sheet

### Critical — facial features detach from the head

The close-up and profile/three-quarter frames show the eyes, brows, nose and mouth sitting proud of the face and shifting relative to the head. This is not solved by adding detail to the eyes. The face needs a surface-attached coordinate system and valid local normals. Test every facial control at front, three-quarter, profile, up/down pitch, head roll and compressed expressions.

### High — silhouette and geometry are faceted

Head, hair puffs, hairline, limb tubes and some costume/hand forms show visibly low tessellation at native portrait resolution. The current source uses low segment counts for cylindrical limbs and low ring counts for head/hair. Smooth shading alone will not repair the silhouette. Add controlled geometry where contours demand it, and use smooth normals only on surfaces intended to be smooth. Keep designed hard folds on origami and intentional cel-shaded planes.

### High — body and hand construction need refinement

Hands, fingers, wrists, shoulders, elbows, knees, ankles and clothing transitions need more coherent form and overlap. The character should not look assembled from disconnected tubes. Use joint volumes/overlap, silhouette checks, hand pose design, finger/thumb articulation and prop grip anchors. Garment folds must follow tension, gravity and body deformation.

### High — movement needs stronger mechanics

The motion has readable broad actions, but some locomotion and pose transitions feel mechanical. The run cycle is sinusoidal and the foot contacts need world-space locking/IK or a reliable contact-aware gait. The leap/catch needs clearer anticipation, hand reach path, finger close timing, reaction to contact and follow-through. Keep the camera smooth without hiding weak acting.

### High — path easing is too segmented

The repository's `track()` helper applies a smoothstep-style easing independently inside each key segment. At an intermediate key this can drive the derivative toward zero on both sides, producing visible hesitation. This affects root/camera/prop paths that should travel continuously. Replace continuous travel paths with C1-continuous cubic Hermite/Bezier curves or shape-preserving splines. Keep actual dramatic holds as explicit holds, not an accidental consequence of every key.

### Medium — final composition and crop

Review all character/prop interactions in the finale at phone size. The story-critical paper cranes, hands and sunflower reveal must remain in frame long enough to read. Check shot-4 push/arc and lower-third safe area against the second-crane reveal.

### Medium — environment/material detail

The scene has a good base but can better distinguish wet tile, painted wood, terracotta, leaves, cloth, skin, hair, paper and metal. Improve contact shadows, subtle reflections, material-specific highlights and architectural edge detail. Avoid adding noisy micro-texture that shimmers after downsampling.

### Medium — audio is action-rich but source-light

The current project has procedural music and synthesized foley. Preserve a coherent music motif, but add appropriately licensed recorded material where it noticeably improves paper flutter, wet footsteps, chain movement, splash droplets, prop contact, wind and rooftop ambience. Do not use unlicensed anime OSTs or ripped audio.

## Source-confirmed technical causes

1. `src/character.py` builds face features on a camera-facing cheat plane rotated by a fraction of the head-to-camera angle. The face origin is offset from the head centre by a fixed local depth. That approximation cannot conform to the curved ellipsoid through all head turns, which explains the visibly detached features. Replace it with a face-surface mapper that intersects each feature coordinate with the head surface and offsets it slightly along the surface normal.
2. `src/character.py` uses a small segment count in `tube_local`, a low azimuth count for head/hair meshes and a low segment count for the hair puffs. These counts are visible in close shots. Raise tessellation selectively and redesign topology; don't just apply smooth shading.
3. `src/animation.py` uses sine-based run motion and twos quantization for the body. It has meaningful story pose keys, but it needs better locomotion contact and channel-specific curves.
4. `src/engine3d.py` `track()` applies an easing function separately for each adjacent key pair. It is suitable for discrete transitions/pose beats, but not a default path interpolator for smooth continuous travel.
5. `src/engine3d.py` draws projected polygons ordered by average camera depth (painter's algorithm), not per-pixel depth. This can fail for intersecting geometry or polygons whose depth varies across the face. Keep scene geometry non-intersecting where possible; for high-complexity intersection cases, migrate the shot to a true depth-buffer renderer.
6. `src/render_episode.py` renders with a supersampling parameter, but supersampling only improves edge sampling; it cannot fix bad topology, incorrect facial attachment or wrong depth order.

## Repair order

1. Surface-conforming face placement and tests.
2. Head/hair silhouette and limb/hand mesh quality.
3. Joint/garment construction and hand/prop contacts.
4. Continuous path interpolation for root, camera and flying props.
5. Contact-aware foot mechanics and better action breakdowns.
6. Shot composition, object framing, lighting and materials.
7. Licensed sound library and mix.
8. Full motion QA and honest scorecard.

## Important interpretation

Do not respond to this audit by merely adding more particles, polygons everywhere, glow, motion blur, shake or more camera movement. Repair the source causes first. The objective is controlled 2.5D anime polish, not a low-poly 3D look or a flat 2D cutout look.
