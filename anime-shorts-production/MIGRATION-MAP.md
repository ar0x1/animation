# v2 → v3.1 migration and preservation map

## Nothing from v2 was silently discarded in this bundle

The complete 20-file v2 package is preserved byte-for-byte under `archive/v2-preserved/`. It is archival only; the active instructions are the root `SKILL.md`, root `NEXT-RUN-PROMPT.md`, and v3.1 references.

## Restored as active starter templates

The six v2 JSON templates are restored under `templates/`: `character.json`, `continuity-update.json`, `episode.json`, `qa-report.json`, `series-bible.json`, and `shot.json`. The v3 `audio-source-manifest.json` remains alongside them. These are starter templates and must be extended/validated against v3.1 requirements.

## Active v3.1 references supersede older documents

| v2 document | Active v3.1 source of truth |
|---|---|
| `references/animation-and-motion.md` | `references/motion-fluency-and-camera.md` |
| `references/camera-and-2.5d.md` | `references/2.5d-pipeline.md` and `references/motion-fluency-and-camera.md` |
| `references/visual-development.md` | `references/mesh-face-and-character-quality.md` and `references/2.5d-pipeline.md` |
| `references/audio-and-finishing.md` | `references/audio-sourcing-and-licensing.md` and active `SKILL.md` |
| `references/reference-render-audit.md` | `references/paper-crane-render-audit.md` |
| `references/rendering-and-qa.md` | active `references/rendering-and-qa.md` (expanded v3 version) |
| `references/story-and-continuity.md` | active `SKILL.md` and episode/continuity templates |
| `references/project-architecture.md` and `references/architecture.md` | `references/2.5d-pipeline.md` and active `SKILL.md` |
| `references/production-rules.md` | active `SKILL.md` and focused v3 references |
| `SKILL.md`, `README.md`, `NEXT-RUN-PROMPT.md` | corresponding files at package root |
| `audits/README.md` | `references/paper-crane-render-audit.md` and `UPGRADE-REPORT.md` |

## File count

- v2 archive: 20 original files, preserved unchanged.
- active v3 package: all existing v3 files retained.
- restored active starter templates: 6 JSON files, plus the v3 audio manifest.
- additional v3.1 documentation: `MIGRATION-MAP.md`, this file, and template/archive readmes.

The archive intentionally duplicates some current material. It exists for historical traceability and must not be mistaken for the active skill.
