# Anime Shorts Production v3 — 2.5D Quality Upgrade

A code-only production skill for original episodic 2.5D anime Shorts. It retires the parallel 2D/full-3D variant workflow and focuses on the user's selected 2.5D pipeline.

## Install

Replace the existing `anime-shorts-production` skill directory with this directory. Keep the same skill directory name so existing agent integrations can continue resolving it.

## Before the next run

1. Read `SKILL.md` and all five reference files.
2. Apply the source-level repairs identified in `references/paper-crane-render-audit.md`.
3. Use `NEXT-RUN-PROMPT.md` as the next agent task.
4. Verify audio licenses per `references/audio-sourcing-and-licensing.md`.
5. Do not mark QA complete until the full exported MP4 is inspected.

This package improves the instructions and includes a source audit and implementation standards. It does not itself render a finished episode.

## v3.1 preservation update

This release restores all six v2 JSON starter templates, retains the v3 audio-source manifest, and includes the complete original 20-file v2 package under `archive/v2-preserved/` for traceability. The active v3.1 guidance remains at the package root. See `MIGRATION-MAP.md` before installing.
