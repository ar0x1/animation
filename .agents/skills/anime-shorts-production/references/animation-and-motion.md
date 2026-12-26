# Character Animation, Timing, and Motion Fluency

## 1. Animation is planned, not improvised by adding sine waves

Every action needs a clear intention, key poses, breakdowns, spacing, path, timing, and recovery. Do not treat a list of independently oscillating transforms as character acting. Start with story poses and silhouette readability, then build transitions and secondary motion.

For each major action, author:

1. anticipation pose;
2. main action pose/extreme;
3. one or more breakdown poses that define the path and weight;
4. reaction pose for the character and/or environment;
5. follow-through and settle pose.

For micro-actions (blink, glance, breath, finger movement), use the same logic at a smaller scale.

## 2. Channel-specific cadence

The final output may be 30 fps, while character drawings use anime exposure holds. Do not quantize every channel together.

| Channel | Cadence guidance |
|---|---|
| Camera | Every output frame; continuous curves |
| Environment parallax | Every output frame |
| Main body acting | Ones or twos depending on speed and intent |
| Head/eyes | Often ones for gaze changes and blinks; twos for broader turns |
| Mouth/visemes | Driven by phoneme timing; use sufficient updates to match speech |
| Hands/props | Ones for fast interaction; do not let prop lag behind the grip |
| Hair/clothing | Mixed exposures with delayed follow-through |
| Particles/light/smoke | Every output frame or stable, baked simulation |

On twos is a style choice, not a universal performance rule. If twos make an action stutter, use ones or add meaningful breakdowns. A held pose is allowed when the acting is intentionally held.

## 3. Timing and spacing

Think in frame numbers. For each moving channel, plot or inspect position/rotation/scale versus frame. Equal frame spacing between positions creates constant speed; varying spacing communicates acceleration and weight.

- Quick actions use tightly timed anticipation and a decisive action path.
- Heavy objects accelerate and decelerate differently from light objects.
- A character's head, shoulders, hips, hands, and accessories should not all begin and stop simultaneously.
- Use ease-in/ease-out only when motivated. Avoid applying the same generic smoothstep to every action.
- Use overshoot only for a springy, elastic, or deliberately exaggerated response. A human head should not bounce like a rubber ball.
- Preserve intentional holds. Do not smooth away all sharp anime timing.

## 4. Arcs and path quality

Hands, heads, eyes, hair tips, props, and camera moves generally travel along purposeful arcs. Straight-line translation is appropriate for mechanical slides or stylized graphic movement, not as the default for all character movement.

For important trajectories:

- define start, apex, and arrival points;
- check the path in screen space and character space;
- avoid sudden direction changes without a key pose;
- ensure a hand reaches the target before closing around it;
- ensure feet meet the ground and preserve contact during planted phases;
- make eye direction lead or follow the head according to intention.

## 5. Overlap and follow-through

Use a motion hierarchy. The center of mass/body initiates; chest and shoulders respond; head and hands may lead or lag based on intent; loose hair, scarf, sleeves, ribbons, and accessories follow later and settle after the body stops. The delay must be tailored to mass and stiffness.

For procedural secondary motion, use a deterministic damped spring or baked keyframes. The solver must derive state from a fixed initial state and frame index, not from whichever frame was rendered previously. Avoid unseeded noise and constant independent waving.

## 6. Weight, balance, and contact

- Track the character's center of gravity over the support foot/feet.
- When weight shifts, show it in hips, torso, shoulders, and head.
- Planted feet should not slide unless the action is a deliberate slide.
- A character gripping a prop must maintain hand contact and consistent object orientation.
- Props have weight, inertia, and a defined pivot. Do not animate them as floating screen elements.
- Clothing folds respond to compressed joints, stretch, and gravity.
- Landings, turns, stops, and impacts need a readable transfer of force.

## 7. Facial acting

A facial change is a coordinated performance, not just swapping a mouth icon. Expressions should coordinate:

- brow position, angle, and tension;
- upper/lower eyelids and eye openness;
- iris/pupil direction and eye focus;
- mouth shape and jaw opening;
- head tilt and neck tension;
- cheek, blush, wrinkle, or shadow accents when stylistically appropriate.

Blinks must be intentional. Avoid evenly repeating the same blink interval. A blink can mark thought, surprise, fatigue, or a transition in attention. Eye darts can precede a head turn. A character should not stare directly forward through every line.

For dialogue, create a viseme library and timing track. Minimum mouth set: REST, MBP, FV, AA, EH, EE, OH, OO, plus expressive open/smile/frown variants. Time mouth shapes against the actual audio/transcript. Do not generate random mouth flaps.

## 8. Camera and character are separate performances

The camera must not be used to hide a static character. If a shot is emotionally important, animate the character's gaze, posture, breathing, hands, and expression even if the camera holds. Conversely, a dynamic camera is not a substitute for a clear action path.

## 9. Transition and impact craft

Use match-on-action, match-on-eyeline, sound bridges, shape matches, motivated whip pans, or deliberate hard cuts. Impacts may use one-frame accents, smear shapes, perspective push, brief camera shake, or a designed flash, but never stack all effects by default. Keep the subject readable.

## 10. Motion review checklist

Watch the sequence at normal speed, half speed, and frame-by-frame. Check:

- Is the intended action understood without narration?
- Does anticipation prepare the viewer?
- Is the path clear and does it follow an arc where appropriate?
- Does spacing convey speed and mass?
- Does the movement accelerate and decelerate plausibly?
- Do body parts overlap and follow through with distinct timing?
- Are feet, hands, and props in contact when they should be?
- Do facial expressions and eyelines change at meaningful beats?
- Does any part pop, jitter, slide, float, or snap?
- Is the motion cadence intentional rather than accidentally choppy?

If the movement fails, fix its key poses and curves. Do not simply increase FPS or add motion blur.
