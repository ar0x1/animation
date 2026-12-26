# Code-Only 2.5D Anime Shorts Production Skill

This bundle contains a reusable agent skill for creating original episodic anime YouTube Shorts entirely through code-authored visuals.

## Contents

- `SKILL.md` — primary skill instructions and non-negotiable production rules.
- `references/architecture.md` — recommended technical stack, render pipeline, and deterministic timing architecture.
- `references/production-rules.md` — story, character, animation, camera, lighting, effects, sound, and vertical composition rules.
- `references/rendering-and-qa.md` — delivery profile, rendering stages, visual QA, export, and repeatability checks.
- `templates/` — initial JSON records for the series bible, characters, episodes, and continuity updates.

## Core decisions

- 2.5D anime style.
- Original ongoing story with recurring characters.
- Limited character animation plus fluid camera movement.
- Code-authored SVG/Canvas characters and procedural Blender environments.
- Remotion owns the frame-accurate timeline and final composition.
- FFmpeg handles final packaging.
- No image-generation or video-generation models.

Read `SKILL.md` first. Then use the references and templates as needed.
