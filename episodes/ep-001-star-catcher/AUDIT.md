# Stage-0 audit (2026-12-26) — repo state before this episode

Evidence inspected: repository tree, `anime-shorts-production/` package
(SKILL.md v3.1.0, all 6 references, templates/, scripts/), git log
(single commit `1595b63` "Add files via upload").

Findings:
1. The repo contained ONLY the uploaded skill package. There was no
   `src/`, no prior renderer, characters, or renders — the `src/engine3d.py`
   etc. named in `NEXT-RUN-PROMPT.md` belong to the author's earlier
   project and are absent here. The guarded repair script's exact markers
   therefore cannot match; per INSTALL.md ("stops if the repository
   version differs") it was NOT run. Its intended fixes were instead
   implemented directly in the new source (below).
2. Skill installation: copied the package to
   `.agents/skills/anime-shorts-production/` per INSTALL.md (original
   upload folder preserved).
3. Toolchain in sandbox: Python 3.11, no Pillow/NumPy/ffmpeg initially;
   installed Pillow, NumPy, imageio + imageio-ffmpeg (bundled ffmpeg)
   from PyPI. No Blender/GPU renderer available.

Repairs implemented in new `src/` (adapted to this repo, per skill order):
- Face surface attachment: ellipsoid head, features solved on surface +
  normal offset, true support-point silhouette (fixes the "52% cheat
  plane" defect class). `src/character.py` `Head`.
- Continuous paths: uniform Catmull-Rom (C1) for camera/root/star;
  designed holds via keyed tracks with clamps. `src/timeline.py`
  `catmull_scalar/catmull2` (equivalent role to the guarded
  `track_spline` patch).
- Contact constraints: distance-locked gait with world-constant stance
  feet; IK hand targets for can set-down and star catch/cradle with
  measured grip errors reported in `qa-report.json`.
- Determinism: every value is a pure function of integer frame
  (seeded RNG only, fixed seeds); no wall-clock or accumulated state.

User-content gate: the user said "Surprise me!" — an explicit delegation
of premise. An original episode was created (NOT the Paper Crane demo,
which the skill reserves as a technical fixture). Series canon is marked
provisional pending user adoption.
