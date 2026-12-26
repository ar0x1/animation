# Architecture Reference (v2 compatibility entry point)

The controlling architecture is now documented in [`project-architecture.md`](project-architecture.md). Read it before modifying renderer code.

The key requirement is a deterministic, frame-addressable production pipeline with one master clock and a real 2.5D scene graph. Do not treat a Pillow-only full-frame drawing script as a production 2.5D renderer. Use Remotion for the episode timeline where appropriate, Three.js or Blender as the selected spatial scene renderer, code-authored SVG/Canvas character layers, and FFmpeg for packaging. Select one 3D render owner per shot.

Also read [`camera-and-2.5d.md`](camera-and-2.5d.md), [`animation-and-motion.md`](animation-and-motion.md), and [`rendering-and-qa.md`](rendering-and-qa.md).
