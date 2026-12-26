# ep-001 "Star-Catcher" — storyboard (3 shots, one continuous world)

World: rooftop terrace along +x (stage units). Ground plane y=1400 (z=0
character plane). Camera: perspective FOCAL=1400 px, position/target via
Catmull-Rom splines evaluated per frame (clear of stop-at-every-key
easing). Layers by depth: sky/sun/clouds z≈2400–2500 · far city z=1500 ·
hills z=950 · parapet/hut/tank z=240–330 · clothesline/plants z=150–210 ·
character+star+can z=0 · string lights z=-520 · ground plane z=+380→near.

## Shot 001 (f0–149) — "The escape" — wide, slow push-in
- Frame: Mira left-of-centre at x≈760 watering; star on line at right
  third (pivot 1122,598); hut left, city behind parapet.
- Beats: gust f48 → star pendulum swing → eyes lead head (gaze track) →
  string release f72 (pendulum→flight blend f66–84) → star exits
  top-right ~f112 → bend & set-down can f95–118 (lean 64°, hip dip,
  IK hand to handle path) → straighten/turn f118–139.
- Acting keys: eye_open 1.0→1.3 (surprise), brow_raise ↑, mouth opens;
  head_yaw 26°→60° tracking the star.

## Shot 002 (f150–359) — "The chase" — tracking medium-wide
- Cut on movement into full stride. Camera tracks midpoint(runner, star)
  and dollies 1560→1230 as the gap closes 887→370 (motivated push-in).
- Gait: stride 305u locked to root distance; stance foot world X constant
  (zero skate by construction); swing foot arcs +74u; pelvis bob coupled
  to stride phase (not idle sine). Arms counter-swing gait-coupled.
  Secondary: twin-tail + backpack lag from sampled pose history.
- Splash droplets + ground ripples spawn at each foot-plant frame
  (`foot_contacts()`), shared with the audio foley.

## Shot 003 (f360–599) — "Catch and present" — crouch→leap→hold, push-in
- Crouch anticipation f360–399 (adjustment step f352–392, hips 332→210,
  arms back, head up pitch −26°).
- Takeoff f400, parabola apex f433 (+228u), legs tuck (feet up to +260u),
  near arm IK-blends to the star ribbon anchor f408–442.
- Catch f442: hand meets anchor (grip error 12.8u = designed finger-wrap
  offset, constant thereafter). Spark burst 18 analytic particles.
- Landing f466: feet plant (±), hip absorbs to 228 by f486, rises to 326
  by f540. Far hand IK joins star base from f515 (two-hand cradle).
- Hold: star presented at chest-right, glow pulse on catch decay;
  happy closed-eye smile f530–566 (eye_open 0.12), blush ↑, final
  eye-open to viewer f586. Camera settles (dist 945) — no freeze: push
  and star pulse continue to f599.

Transitions: hard cuts at f150 (on eyeline/movement) and f360 (on action).
No shot is static for >1 s without evolving performance/camera.
