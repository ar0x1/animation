# ep-002 "Storm Warden" — storyboard (3 shots, 600 frames)

Delivery: 1080×1920, 30 fps constant, 20.00 s. All camera paths analytic
(Hermite keys, evaluated per frame) — see `src/battle_timeline.py`
CAMERA_KEYS. Cuts at f150 and f450.

## Shot 1 — "Descent & landing" (f0–149, wide)
- **Camera:** (0:(1420,975,1680) → 72:(1445,970,1560) → 149:(1470,965,1420)) slow push-in, perspective FOCAL 1400. Landing jolt authored at f72.
- **Action:** Warden descends from air 560u (f0) to a three-point landing at f72; glowing cracks + dust burst. Mira (left third) tracks it, star held high then guarded at chest. Blade ignites f92–122 (hand glow ramps). Lightning bolts + flash wash f35, f98.
- **Read:** scale contrast — Warden 1.22× Mira's stature, cape mass against her small bright silhouette.

## Shot 2 — "The exchange" (f150–449, medium-wide action)
- **Camera:** tracking keys following the clash point: (150:(1450,992,1500) → 170:(1500,998,1340) → 190:(1395,1005,1200) → 230:(1450,1000,1150) → 280:(1400,995,1100) → 340:(1460,1002,1060) → 400:(1540,1012,1090) → 449:(1520,1012,1110)). Jolt impulses at f185 (dash), f318/f330 (hits), f438 (shield).
- **Beats:** dash-slash whiff f185 (ghost sprites sampled from state history + speed lines) → orb volley f228/248/268→hits 248/268/288 (deflect bursts) → punch blocked f318 → elbow f330 (+lightning f330) → kick whiff f348 → Warden leap + overhead f380/405 → ground wave travels x≈1640→1365 f404–440 → Mira shield dome f408–468, ripple + crack overlay after f438.
- **Feet:** both fighters use world-space step tracks (`step_track`): feet plant during strikes, slide only inside authored dash/leap windows.

## Shot 3 — "Clash & calm" (f450–599, medium → wide calm)
- **Camera:** (450:(1520,1005,1100) → 490:(1585,965,1020) → 512:(1640,950,980) clash push → 545:(1610,972,960) → 599:(1580,962,935)) slow settle. Clash jolt f512.
- **Beats:** star charge 1.3→3.0 (f450–512, glow scales, ribbon trail) → Mira dive (air peak 232u f495) → **clash f512**: burst (42 sparks), twin shockwave rings (f512–552), 2-frame white flash, gold cracks → hero landing f528 → Warden bow + blade retract f545–575, `glow` decays 2.2→0.55 → rain intensity 1.0→0.22, dawn sun shaft f540+.
- **End frame:** Mira center-left smiling, star lowered but lit; Warden bowed right; wet tiles reflecting.
