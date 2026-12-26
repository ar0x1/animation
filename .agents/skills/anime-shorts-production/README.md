# Code-Only Anime Shorts Production Studio — v2

This package contains a production skill for creating original episodic 2.5D anime YouTube Shorts entirely through code-authored visuals. It explicitly prohibits image-generation and video-generation models.

## What's new in v2

The prior 20-second reference render was inspected alongside its actual renderer, episode manifest, character definition, soundtrack generator, storyboard, and QA report. The video was 1080×1920 at 30 fps, but its final frames were drawn with Pillow primitives onto one flat 2D canvas. The supposed depth layers were not a true 3D scene; the character had no complete articulated rig; the four five-second shots had limited acting and repeated staging; and its QA report relied on a four-frame contact sheet.

Version 2 directly prevents those shortcuts. It requires an implementation audit, true depth-based scene construction, richer code-authored character design, articulated character controls, intentional pose-to-pose animation, mixed exposure cadence, fluid frame-based camera paths, action-specific sound, full-motion review, and evidence-backed QA.

The lantern-train project is used only as a rendering-quality diagnostic. Its premise, characters, locations, and visuals are not the user's channel content and must not be copied into a new series unless explicitly requested.

## Contents

- `SKILL.md` — the controlling production instructions.
- `references/` — detailed story, visual, animation, camera, audio, architecture, QA, and sample-render audit guidance.
- `templates/` — JSON contracts for a series bible, character, episode, shot, continuity update, and QA report.
- `audits/` — space for future measured render reviews.

Read `SKILL.md` first. It routes the agent to the relevant reference documents and templates.
