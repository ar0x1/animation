# Motion fluency, body mechanics and cinematic camera

## 1. Separate the channels

Do not place every animated control on the same exposure cadence or interpolate everything with the same function.

| Channel | Suggested evaluation |
|---|---|
| Camera position/target/focal | Every output frame; continuous curve |
| Character root and major body arcs | Every frame for path; pose exposure chosen per action |
| Eyes, gaze, blinks | Often every frame |
| Mouth/visemes | Audio/phoneme timing |
| Hands and props | Every frame during precise interaction |
| Hair and loose cloth | Every frame or stable baked/analytic secondary motion |
| Background parallax/lighting | Every frame |
| Particles | Every frame from deterministic seed or baked cache |

Anime limited animation is a stylistic choice, not an excuse for accidental stutter. Use twos when the held drawing reads; use ones for fast hand/eye actions or transitions where twos look choppy. Camera and world-space movement remain smooth at the output cadence.

## 2. Key poses before interpolation

For each significant action author:
1. anticipation;
2. primary extreme/action pose;
3. breakdown(s) defining the movement path;
4. contact or reaction pose;
5. follow-through;
6. settle/recovery.

Pose should communicate intention with silhouette, centre of mass, head/eye direction, hand shape and support. Do not start with dozens of weak interpolated poses. Design 3–7 high-quality keys as needed, then build clear breakdowns and spacing between them.

## 3. Interpolation: avoid the stop-at-every-key problem

A smoothstep applied independently between every adjacent key often reaches zero velocity at each intermediate key. This creates a subtle brake/restart rhythm even when the intended action is continuous.

Use:
- cubic Hermite curves with shared tangents for C1 continuity;
- Bezier curves with explicit tangent handles;
- centripetal Catmull–Rom for spatial paths where appropriate;
- monotone/shape-preserving cubic interpolation for channels that must not overshoot;
- explicit hold segments for designed pauses;
- linear segments only for intentionally constant-speed or mechanical motion.

At each key, inspect position **and velocity**. A curve is not fluent merely because it is mathematically smooth; its acceleration and visual rhythm must fit the action. Do not overshoot an endpoint, foot contact or grip anchor. Split a motion where the action genuinely changes intent.

For continuous paths, evaluate the same path from absolute frame time. Do not simulate a path by accumulating deltas from the previous rendered frame.

## 4. Timing and spacing

- Use tighter frame spacing for fast movement and broader spacing for slow movement.
- Light objects accelerate quickly and settle lightly; heavier objects lag and settle more slowly.
- A fast glance can happen before the head moves; the head then follows the eyes.
- A torso turn transfers into shoulders, arms, head and loose hair with intentional offsets.
- Use slow-in/slow-out when motivated; do not apply generic ease-in-out to every key.
- A deliberate hold can be powerful. Make sure it reads as a pose, not a frozen render.
- Do not add frames or blur to conceal poor timing.

## 5. Body mechanics and contact

### Running/walking

Use a gait with explicit stance and swing phases. During stance, lock the planted foot in world space and move the body/root over it. During swing, lift the foot, clear the ground, arc it forward and land with a readable heel/sole contact. Match stride phase to actual root speed. Add pelvis rise/drop, side-to-side weight transfer, torso counter-rotation, arm counter-swing and head stabilization.

If the rig supports it, solve two-bone IK for the leg from hip to world-space ankle/foot target. Otherwise use a carefully fitted contact-aware gait and validate foot-slide visually. A sine-wave leg swing without contact constraints is not an acceptable final run cycle.

### Reach/catch/grab

The hand path must arc toward the target. The eyes/gaze lead the head and hand. Open fingers approach the prop, contact is established, fingers close around the correct grip anchor, and the prop inherits the hand transform. After contact, add a small physical reaction and secondary settle.

### Slip/leap/landing

Show loss of traction and change of support before the recovery. A leap needs compression/anticipation, takeoff push, airborne arc, reach, contact, and landing/recoil. Keep the centre of mass plausible, rotate limbs in arcs, and coordinate head/eye aim with the target. Avoid limbs moving independently without weight transfer.

## 6. Secondary motion

Use deterministic damped follow-through for hair puffs, strands, scarf, apron ties, sleeves, jewellery and hanging props. Derive the response from fixed initial state and frame, or bake a versioned cache. Do not use `Math.random()` or frame-order-dependent mutable springs. Stiffness and delay should depend on material/mass and attachment point. Do not animate every part continuously; stillness is also an acting choice.

## 7. Facial acting

Coordinate brows, lids, gaze, iris, jaw, mouth, head tilt, cheek tension and expression accents. Eye darts can lead a turn; blinks can mark thought or reaction but must not repeat on a mechanical timer. Mouth motion follows actual line timing/visemes when speaking. Silent faces still react through gaze, lids, brow, jaw and head pose.

## 8. Camera choreography

Treat camera as a character with intent. For each shot specify:
- lens/projection and sensor/framing assumptions;
- camera position and target as separate tracks;
- start/end composition and focal subject;
- speed profile, acceleration and deliberate settle;
- foreground parallax/occlusion behaviour;
- focus target and rack-focus timing if used;
- cut/match transition requirements.

Use motivated push, pull, truck, pan, tilt, orbit, crane, track or handheld drift. Do not combine every move. Keep the subject's face/hands/story prop inside a mobile-safe frame. Avoid excessive roll, arbitrary wobble and motion that makes the viewer lose the action.

## 9. Motion measurements and review

Measure per-frame:
- camera position and orientation delta;
- camera velocity, acceleration and unexpected jerk;
- subject root movement and screen-space movement;
- foot slip during planted phases;
- hand-to-prop grip error during contact;
- facial anchor-to-surface distance;
- duplicate/frozen frames and temporal flicker in fine lines.

These metrics flag likely problems; they do not determine artistic quality. Watch each motion at normal speed, half speed and frame-by-frame. Review the full MP4. A deliberate impact can have high acceleration; it should be intentional and readable, not automatically smoothed away.

## 10. Motion acceptance

Fail any unintentional foot sliding, prop drift, facial pop, camera jerk, frame stepping, hair jitter, broken arc, unreadable contact or generic looping idle. Fix key poses/constraints/curves at source. Do not hide flaws with motion blur or extra particles.
