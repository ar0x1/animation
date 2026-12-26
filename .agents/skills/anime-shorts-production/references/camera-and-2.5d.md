# Camera, Layout, and True 2.5D Scene Construction

## 1. Definition of acceptable 2.5D

A shot is 2.5D when flat or shallow 3D artwork is placed at real, intentional depth inside a coherent scene and viewed through a camera. The shot must demonstrate meaningful spatial separation, camera projection, perspective/parallax, occlusion, and lighting/shadow relationships.

Simply painting distant elements first and foreground elements last into one image is 2D compositing. It may be useful for an animatic, but it does not satisfy the production target.

## 2. Scene graph

Use stable, named nodes for:

- world/environment root;
- far background/sky/atmosphere;
- distant architecture/landscape;
- midground set pieces;
- floor/ground plane;
- character stage and props;
- foreground occluders;
- camera and target/focus object;
- motivated lights;
- scene-local and screen-space effects;
- title/captions/subtitles.

The same asset must keep a stable world position and scale when the camera changes. Do not manually slide each layer with unrelated constants to simulate camera motion.

## 3. Camera model

Choose orthographic or perspective projection for a reason. Orthographic is useful for graphic anime layouts and controlled plane parallax; perspective is useful when the scene needs strong spatial depth and lens language. Specify focal length or orthographic scale, camera target, near/far range, framing, focus distance, and clipping planes.

Author camera position and target as independent tracks. Use Bezier/Hermite/spline curves or explicit keyframes with tangent control. Check position, orientation, and focal length over time. A camera path should have:

- a dramatic purpose;
- clear start and end framing;
- controlled velocity and acceleration;
- a deliberate settle or motivated cut;
- no unintentional roll, micro-jitter, or sudden target drift.

## 4. Parallax and depth

- Assign real depth coordinates or depth layers to all spatial assets.
- Parallax should emerge from camera motion and depth, not arbitrary per-layer translation.
- For a 2D plane scene, use consistent camera projection and calculate displacement from depth.
- Use foreground objects to establish distance and create motivated occlusion.
- Preserve screen-space hierarchy: face, hands, and story-critical props cannot be obscured accidentally.
- Avoid z-fighting and nearly coplanar surfaces.
- Keep background detail and contrast lower with distance.

## 5. Layout and composition

Compose for 9:16 from the first storyboard frame. Design a vertical eye path; use negative space deliberately for text only where useful. Keep faces and hands away from UI-obstructed top/bottom edges. Use layered foreground framing where it adds depth, not as a permanent decorative frame.

For each shot record:

- shot size and camera angle;
- hero focal point;
- subject screen position and eyeline;
- leading room and headroom;
- near/mid/far layer positions;
- depth ordering and occlusion plan;
- lens/projection;
- focus plane and depth of field if used;
- camera path and speed profile;
- cut-in/cut-out continuity.

## 6. Lens and depth of field

Use lens choices to support story. A wider lens can exaggerate perspective and make a camera approach dynamic; a longer lens compresses space and can isolate a face. Do not apply shallow depth of field to everything. Eyes, mouth, and dialogue text must remain legible. Focus pulls must be frame-addressable and land at the right dramatic moment.

## 7. Lighting

Use motivated sources that exist in the scene: sun, moon, window, screen, lamp, sign, fire, vehicle lights, or magical source. Establish key, fill, rim, bounce, practicals, ambient occlusion/contact shadows, and atmosphere as needed. Keep direction and colour temperature consistent across adjacent shots unless the story causes a change.

Do not use a glow effect as a substitute for a light source or form shading. Glow, bloom, lens flare, and volumetrics should be restrained and tied to visible sources. Use shadows to describe volume, not to obscure the design.

## 8. Camera-motion acceptance

A fluid camera move is not merely an eased start/end. Review its motion curve and the rendered path:

- no sudden position/rotation jumps at cut boundaries;
- no unintended velocity spike or direction flip;
- no independent axis curves that create accidental wobble;
- no camera drift after the move is meant to settle;
- no focal target lag that makes the subject leave the frame;
- parallax consistent with scene depth;
- no excessive movement that causes discomfort or harms mobile readability.

Measure per-frame camera position/orientation deltas and, where possible, acceleration/jerk. Use those measurements as diagnostics, then review visually; numerical smoothness alone does not make a good shot.
