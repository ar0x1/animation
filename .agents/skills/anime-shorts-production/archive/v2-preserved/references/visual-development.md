# Visual Development and Code-Authored Art Direction

## 1. Design before animation

Do not jump from a sentence prompt directly into animation code. Create a visual development pass for the main character, primary location, hero prop, palette, line style, shadow language, material language, and camera grammar. Review still frames before rigging.

The approved design sheet should include front, three-quarter, profile, full-body silhouette, face close-up, key expressions, costume callouts, palette swatches, and one pose that demonstrates the character's personality. These are generated as code-rendered previews, not image-model outputs.

## 2. Character design principles

- Build a recognisable silhouette using proportions, posture, head shape, hair masses, and costume outline.
- Avoid generic anime defaults. Give each character specific facial proportions, eye construction, hair rhythm, costume logic, body language, and a limited set of signature motifs.
- Separate the outer contour from internal construction. The silhouette must read at thumbnail size; internal detail must survive close-up.
- Use purposeful asymmetry where appropriate. Small differences in hair locks, accessories, costume layers, and posture can create identity.
- Do not add random ornaments just to increase detail. Every accessory should support identity, world, profession, or story.

## 3. Required visual layers for a hero character

Adapt to framing, but the source design should support:

### Head and face

- skull/head base, cheek and jaw contour, ears where visible, neck connection;
- back hair, top hair mass, separate bang/lock groups, selected individual strands, controlled highlight planes;
- brows with independent lift/tilt/compression;
- upper/lower eyelids, eye whites, iris, pupil, catchlights, and gaze direction;
- nose bridge/plane and nostril or shadow treatment appropriate to style;
- mouth shape/line, jaw movement, and expression-specific cheek/crease details;
- eye and mouth alignment that remains stable when the head rotates.

### Torso and costume

- shoulder and chest volume, torso/pelvis connection, neck/shoulder silhouette;
- near/far arm, upper arm, forearm, wrist, palm, fingers and thumb;
- leg/foot shapes when visible; clear knee/ankle construction;
- layered garment panels, collar, lapel, cuffs, hems, seams, closures, trim, folds, stitching, and fabric thickness cues;
- hair, scarf, jacket tails, straps, ribbons, jewellery, and other loose elements as independent secondary-motion groups.

### Props

Props used in an action need a real construction model. A held object must have thickness, grip points, visible edges, material-specific surfaces, and enough geometry to survive close-up. Hand-to-prop contact must be believable; no floating lanterns, phones, weapons, or tools unless the story explicitly establishes levitation.

## 4. Linework and shape quality

- Establish at least three controlled line-weight tiers: silhouette, structural, and fine detail.
- Use smooth authored Bezier curves and stable joins/caps. Avoid visibly jagged contours and polygonal face silhouettes.
- Use path organisation and semantic IDs. Do not dump hundreds of anonymous paths into one SVG.
- Keep overlaps clean at joints. Hide seams behind the upper layer and preserve contour continuity through the range of motion.
- Use internal contour lines selectively to explain form, not to texture every surface.
- Avoid uniform black strokes around every shape. Vary line weight and colour according to depth, light, and importance.

## 5. Colour, value, and material language

Create a palette system with named tokens: base, shadow, highlight, reflected light, accent, and outline. The same token set must be reused across poses and episodes.

- Skin: coherent warm/cool value planes; restrained blush and specular highlights.
- Hair: large dark/light masses, directional highlight ribbons, subtle value separation between locks.
- Cloth: folds follow tension, gravity, stitching, and joint compression; highlight should follow fabric type.
- Metal: crisp reflected bands, bevel highlights, dark occlusion, and a readable silhouette.
- Glass: transmission/refraction cues, edge highlights, reflections, and visible thickness; do not make it look like plain plastic.
- Wood/paper/stone: different grain, edge, roughness, and value behaviour. Keep detail authored and stable, not noisy.
- Skin/hair/fabric are not all glossy PBR. Stylized anime materials need selective simplification.

## 6. Depth and environment detailing

Build each location with intentional spatial zones:

- far environment: sky, distant buildings/mountains, atmosphere, horizon cues;
- mid environment: architecture, structures, streets, furniture, vehicles, trees, signage, or story-relevant set dressing;
- character stage: ground plane, contact shadows, cast shadows, interaction props;
- foreground: frame edges, rails, leaves, doorway, fabric, rain, or other motivated occluders;
- screen space: captions and compositing effects only when they belong in screen space.

A location should have architectural logic: scale, perspective, repeated construction details, joints, supports, windows, doors, trim, material variation, and functional lighting. Do not represent a train, building, room, or vehicle as a few generic boxes. Large forms may begin as boxes, but they must be developed into designed assets before final render.

## 7. Detail hierarchy

At any moment, the viewer should know where to look. Allocate detail according to importance:

1. hero face/eyes and active hands/prop;
2. primary character silhouette and costume;
3. story-critical location and object;
4. secondary character or environment;
5. distant background and atmospheric texture.

Use contrast, edge density, saturation, sharpness, and lighting to guide attention. Distant detail should be lower contrast and may be simplified. Fine detail that flickers at phone scale is worse than no detail.

## 8. Still-frame signoff

Before animation begins, render and inspect:

- full-body character at final output resolution;
- portrait close-up at final output resolution;
- hands holding each important prop;
- the primary location from the main shot angle;
- one frame with foreground occlusion and depth;
- one frame under the scene's key lighting.

Reject if the face is generic, the silhouette is weak, the hand/prop grip is unclear, the environment lacks construction logic, or the lighting destroys important detail. Revise source paths/meshes instead of adding a blur or glow to hide defects.
