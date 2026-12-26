# QA note — ep-001 flat-2D version

Second render of the same episode (same 600-frame clock, beats, captions and
procedural soundtrack) using a purpose-built 2D cel renderer (`src/render_2d.py`):
side-view staging, outlined flat shapes, parallax layers (sky/city/parapet/floor
with scroll factors 0–1.3), screen-space IK/FK posing.

Verified on the encoded `ep-001-paper-crane-2d.mp4`: 1080x1920, 30 fps, 20.00 s,
no freeze/black frames in sampled scan; beats checked in stills at
f10/60 (flutter reaction), f180/242 (run + planter duck), f330/360 (puddle slip,
whoa pop in frame), f420 (leap catch at hands), f490 (laugh, sunflower turned),
f550 (nose boop with sparkles, tiny crane awake in pot), f590 (grin + fitted title).

Known limits: crane wing reads thin at flap extremes in wide shots; run-cycle arm
contrast is low against the cream shirt (reads better in motion); apron flap +
waistband merge into one mustard panel in some poses. Overall the 2D version is
more legible than the 2.5D original at small sizes and fixes its cropped-title and
tiny-second-crane issues.
