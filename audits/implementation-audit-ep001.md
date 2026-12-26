# Implementation audit — ep-001 (pre-production, per SKILL §2)

Date: 2026-12-26. Skill: `anime-shorts-production` v2.0.0 (installed to
`~/.claude/skills/`, `~/.agents/skills/`, and repo-local `.agents/skills/`).

## Repository as found
- Only the skill package itself (`SKILL.md`, `references/`, `templates/`).
  No renderer, no series bible, no characters, no episodes, no prior QA.
  The "lantern-train" project described in the skill's diagnosis does not
  exist in this checkout, so nothing could be reused or migrated.

## Environment actually available (verified, not assumed)
- Node v22.22.3 / npm 10.9.8, Python 3.11.2, ImageMagick `convert`.
- **Absent:** FFmpeg (system), Pillow/numpy (system), any Chromium/Chrome,
  Blender, GPU/WebGL browser. Outbound network is restricted to
  github.com / npmjs / pypi, so a browser or Blender cannot be fetched.
- Installed into a local venv from PyPI: Pillow 13.0.0, numpy 2.4.6,
  imageio-ffmpeg (bundled ffmpeg 9.0.2 binary).

## Consequence for the preferred stack (SKILL §4)
Remotion + Three.js + headless Chromium cannot render in this sandbox
(no browser, and its download host is not reachable). Blender is likewise
unavailable. Per §4 "smallest coherent stack that can meet the visual
requirements" and §11.11 (report limitations honestly), ep-001 uses a
purpose-built **deterministic software 2.5D renderer** that implements the
same contracts the preferred stack would enforce:

- real scene graph with named nodes in metre world coordinates;
- perspective camera (position/target/focal keyframed per shot, evaluated
  from the absolute frame number — the one master clock, SKILL §1.8);
- spatially separated meshes/planes at real depths, camera projection,
  depth-sorted occlusion (painter's algorithm over 3D-projected faces —
  known limitation vs. a z-buffer/WebGL renderer, recorded in QA);
  Pillow is used **only as the polygon raster backend**, never as the
  scene representation (SKILL §1.6);
- per-face Lambert lighting from one motivated sun + sky ambient +
  distance fog (atmosphere), transparent pass for glass/puddles/glow;
- articulated character rig (named pivots, FK joints, facial controls)
  authored as layered Bézier planes at small depth offsets in the group;
- channel-specific exposure (camera/particles every frame, body on twos
  for acting runs, eyes/mouth on ones) — SKILL §7;
- procedural audio (music + action-synced foley) from the same cue sheet;
- FFmpeg (bundled) final encode + ffprobe-equivalent verification.

No image-generation or video-generation model is used anywhere (§1.1–1.3).
All artwork is code-authored Bézier/mesh geometry.

## Channel-content gate (SKILL §2, references/story-and-continuity.md §1)
No channel brief exists in the repo or conversation. The skill says to ask
one question in that case — but the user explicitly said **"Surprise me!"**,
so this episode invents a fresh original pilot series and records that
assumption here and in the series bible. The lantern-train sample
(characters, train, Platform 7, twilight palette, plot, title, soundtrack)
is deliberately **not** reused (§1.5).

## What will be delivered
1080×1920, 30 fps, 600 frames, 20.0 s, H.264 + AAC 48 kHz, with poster,
contact sheet, manifests, continuity update and an evidence-based QA report.
