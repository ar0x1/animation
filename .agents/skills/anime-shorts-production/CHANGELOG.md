# Changelog

## v3.0.0 — 2.5D quality repair

- Locked the production workflow to the user's selected 2.5D style; 2D and full-3D variants are comparison-only.
- Added a source-level audit of the supplied Paper Crane 2.5D output and the matching renderer/rig/animation code.
- Added face-surface attachment requirements and a guarded source patch replacing the old camera-facing face cheat-plane with an ellipsoid surface mapper.
- Added mesh/character construction standards and selective tessellation improvements for head, hair, hair puffs, torso and limb tubes.
- Added deterministic C1 Hermite path interpolation and upgrades to continuous root, crane and camera travel paths.
- Added motion regression tests for path determinism/continuity and face-shell attachment.
- Added specific guidance for body mechanics, foot contact, grip constraints and cinematic camera QA.
- Added a lawful audio discovery/licensing workflow, attribution manifest and metadata validator.
- Tightened final QA so a contact sheet or successful export cannot be treated as proof of animation quality.

## Known boundary

The package includes source repair tooling and implementation requirements. It does not contain a newly rendered final episode, nor does it claim the source repair script has been run against the GitHub repository. Run it on a clean working tree, review the diff, then render and inspect the result.
