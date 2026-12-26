# Mesh, face attachment and character construction standard

## 1. Geometry quality is more than polygon count

A convincing character mesh needs:
- a clean, intentional silhouette at final 1080 × 1920 output;
- coherent topology around joints, eyes, mouth, hairline and clothing seams;
- consistent winding and outward normals;
- no accidental non-manifold edges, zero-area faces, self-intersections or z-fighting;
- a deliberate distinction between smooth organic forms and hard cel-shaded planes;
- stable detail that does not shimmer between frames.

Do not subdivide every object equally. Allocate geometry according to silhouette curvature, deformation and camera proximity. Hero faces/hands/hair in close-ups deserve more geometry than distant background props. Repeated objects can use instancing only after the source object is designed properly.

## 2. Blockiness repair checklist

For organic shapes such as head, cheeks, neck, limbs, fingers, hair puffs and leaves:
1. Inspect the silhouette, not only the shading.
2. Increase contour sampling/mesh tessellation where curvature is visibly faceted.
3. Use smooth normals on genuinely smooth surfaces.
4. Use Catmull-Clark subdivision or an equivalent carefully controlled surface refinement where the base topology supports it.
5. Add support loops/creases or preserve selected hard edges so the design does not become mushy.
6. Recalculate/check normals and winding.
7. Re-check joint intersections after deformation.
8. Render close-up stills at final resolution; don't judge only from a small preview.

Smooth shading interpolates normals but does not alter the geometry silhouette. Subdivision changes geometry; it is not a substitute for clean edge flow. In Blender, use subdivision for the shape and smooth/auto-smooth shading for normal behaviour as separate decisions. Official Blender documentation explains this distinction and the role of support loops/creases: https://docs.blender.org/manual/en/4.5/modeling/modifiers/generate/subdivision_surface.html and https://docs.blender.org/manual/en/4.5/scene_layout/object/editing/shading.html.

## 3. Face attachment — hard requirement

Never place eyes/brows/nose/mouth on a fixed camera-facing plane when the head rotates. Features must live in head-local coordinates and conform to the surface.

For an ellipsoidal head with semi-axes `rx(y)` and `rz(y)`, a face coordinate `(x,y)` defines a point on the front surface by solving the intersection of the head-local viewing ray with the ellipsoid. The resulting surface normal is proportional to `(x/rx², y-term from profile, z/rz²)`; normalize it, transform it through the head frame and offset each feature by a tiny controlled depth. For a custom head mesh, use barycentric surface attachment, UV coordinates, shrinkwrap, or a stable face-rig surface rather than a cheat plane.

Required feature groups:
- face base / cheek / jaw / chin;
- near/far ear anchors;
- upper and lower lids;
- eye whites, iris, pupils, catchlights and gaze pivots;
- brows with independent lift, angle and compression;
- nose bridge/tip/shadow;
- mouth line, jaw pivot, inner mouth, teeth/tongue when visible;
- blush/creases/freckles as surface-attached overlays;
- hairline, bangs and side locks that occlude the face in the correct order.

### Face regression tests

Render the same character at:
- front neutral;
- three-quarter left and right;
- near profile both directions;
- chin up and chin down;
- head roll left/right;
- blink, squint, wide-eye surprise, smile, frown and open-mouth expression.

At every sample inspect:
- features remain on the skin surface;
- pupils stay inside the visible eye aperture;
- lids clip/cover the iris correctly;
- brows don't float above the forehead;
- mouth follows the jaw and does not slip onto the chin;
- hair correctly occludes brow/forehead;
- no feature changes size or spacing unexpectedly when the camera moves.

Automated tests should measure the distance between each facial feature anchor and the head surface (tolerance set in character-local units) and compare feature positions to the expected surface normal. Visual review is still mandatory.

## 4. Character silhouette and anatomy

Build a recognisable character, not an assemblage of disconnected tubes. The rig should provide:
- pelvis/hips, lower spine, chest, shoulders and neck;
- head/skull/jaw with controlled head orientation;
- near/far upper arm, elbow, forearm, wrist, palm, thumb and fingers;
- thigh, knee, shin, ankle and foot/toe;
- hair-back, hair masses, bangs/locks and selected loose strands;
- costume layers and secondary attachments.

Place pivots inside joints. Overlap meshes/planes enough to avoid visible gaps through the motion range. Add joint forms (elbow/knee transitions, wrists, shoulders, knuckles) where framing requires them. Avoid a single cylinder ending at another cylinder with a visible seam.

## 5. Hands and prop interaction

Hands are high-salience assets. Create a dedicated hand-pose set: relaxed, open reach, grasp, precision pinch, support, release, protective/expressive gesture. Give fingers distinct phalanges and controlled curl/spread. Preserve thumb opposition. In close-up, include knuckle planes, nail/crease hints where the style calls for them.

For every prop interaction define a stable grip anchor and contact state. The prop should inherit hand transform during a grip, then transition to world-space motion only at a designed release frame. Verify grip/contact from multiple camera angles. No floating prop, intersecting fingers, or object sliding through the palm.

## 6. Hair and costume

Hair should be built from deliberate masses, locks and clumps with directional flow. Use a stable silhouette plus a small number of secondary strands. Do not turn hair into random spikes or a noisy mesh. Secondary motion should have delayed response and damping tied to head acceleration and wind.

Fabric folds follow compression, stretch, gravity and points of attachment. Create seams, cuffs, collars, hems, pockets, straps and fasteners with consistent construction. Avoid flat panels that break at joints. Separate the garment into layers only where needed for overlap and deformation.

## 7. Surface/material detail

Add detail where it reads at final output scale:
- skin: controlled warm/cool shadow planes, subtle highlights;
- hair: layered value masses and specular ribbons;
- cloth: broad folds, seams, tension creases, edge thickness;
- paper: fold lines, edge thickness, subtle fibre/roughness, crisp fold facets;
- painted wood/metal: edge bevels, wear in story-motivated areas, different roughness;
- terracotta: rim thickness, subtle irregularity, warm roughness;
- wet tile: planar reflections, puddle edges, highlight breakup;
- leaves: leaf midrib, curvature and varied orientation, not identical flat discs.

Keep texture stable over time. Fine procedural noise must be object-space or baked so it doesn't crawl with the camera.

## 8. Level-of-detail and render performance

Use high detail for close-ups and simplified but silhouette-correct geometry for wide shots. LOD transitions must be cross-faded or chosen outside visible cuts; do not pop detail in the middle of a shot. Cache static geometry/materials. Do not increase subdivision levels without profiling; geometry cost grows quickly. Record preview/final subdivision settings.

## 9. Acceptance gate

A character asset fails if any key face feature floats, the silhouette is faceted in a close-up, a joint opens, a hand cannot hold its prop, or identity drifts between angles. A high polygon count does not override any of these failures.
