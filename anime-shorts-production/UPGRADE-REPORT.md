# 2.5D quality upgrade report

## Requested direction

The user compared 2D, 2.5D and 3D versions, rejected 2D/full-3D as production targets, and selected 2.5D. This package therefore specifies one 2.5D production pipeline only.

## Uploaded-video inspection

All three supplied comparison MP4s were verified as 1080×1920, 30 fps, 20 seconds, 600 frames, H.264. The selected 2.5D file is technically valid as an MP4. Its visual defects are not caused by a wrong frame size or frame rate.

The selected contact sheet and frame samples show:
- facial features that appear detached from the face, especially in three-quarter/profile views;
- low-resolution/faceted contours on head, hair puffs and some limbs/hand forms;
- blocky transitions at wrists, elbows, torso/costume joins and hands;
- action that reads but needs more convincing weight transfer, foot planting, hand/prop contact and follow-through;
- a camera/prop path system whose per-segment easing can create repeated deceleration at intermediate keys;
- a scene that has useful spatial staging but needs more material variation and close-up polish.

The 2D and 3D outputs were inspected only as comparisons. They are not part of the new delivery target.

## Source-confirmed root causes

- `src/character.py` places facial features on a camera-facing cheat plane rather than the actual head surface.
- The 2.5D model uses relatively low tessellation for limbs, head, hair and puffs; smooth shading cannot change a visibly faceted silhouette.
- `src/engine3d.py`'s current `track()` applies easing per key segment. That is appropriate for isolated transitions but can stop at intermediate keys on continuous travel.
- `src/animation.py` quantizes some root position tracks to twos; camera and prop travel should be evaluated continuously at output frame cadence.
- The software renderer uses average-depth painter sorting rather than per-pixel depth testing, so intersecting geometry needs careful layout or a depth-buffered renderer.

## Deliverables in this package

- Versioned 2.5D-only `SKILL.md`.
- Source audit, mesh/face quality reference, motion/camera reference, 2.5D pipeline reference, audio sourcing/licensing reference and render QA reference.
- Improved `NEXT-RUN-PROMPT.md` with implementation requirements and explicit tests.
- Guarded patch script for face attachment, selective mesh tessellation, continuous spline interpolation and 30 fps root/camera paths.
- Regression test script for spline determinism/continuity and head-surface face attachment.
- Audio-source manifest template and conservative rights-metadata validator.

## What has not been done

- The patch script has not been run against the user's Git working tree.
- No new MP4 has been rendered or visually approved.
- No external audio files have been downloaded or claimed as licensed. The package specifies how to acquire and verify them.
- The GitHub main branch has not been modified. Branch creation was rejected by the connected GitHub integration, so this package is delivered for review/application rather than falsely claiming a repository push.
