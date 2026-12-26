# Installation and use

## Install the skill

1. Back up the existing `.agents/skills/anime-shorts-production/` directory.
2. Replace it with the contents of this package, preserving the directory name `anime-shorts-production`.
3. Make sure the five `references/` files, `NEXT-RUN-PROMPT.md`, and `scripts/` are present.

## Apply the guarded source repair

Start from a clean Git working tree and commit/stash existing work. From the repository root run:

```bash
python .agents/skills/anime-shorts-production/scripts/apply_2_5d_source_repairs.py .
```

The script checks exact source markers and stops if the repository version differs. Review every changed line:

```bash
git diff -- src/engine3d.py src/animation.py src/character.py
```

Then run:

```bash
python -m py_compile src/engine3d.py src/animation.py src/character.py
python .agents/skills/anime-shorts-production/scripts/test_2_5d_repairs.py
```

These checks verify syntax, path determinism/continuity and the face-surface intersection math. They do **not** prove the resulting character looks good. Render face turnarounds and a short motion draft, inspect them, and revise the mesh/curves if needed.

## Audio manifest

Copy `templates/audio-source-manifest.json` to the project as `audio/sources.json`. Add only audio assets whose original source page and exact license have been checked. Then run:

```bash
python .agents/skills/anime-shorts-production/scripts/validate_audio_manifest.py audio/sources.json
```

The validator checks declared metadata only. It cannot establish that the source license claim is true; retain source-page evidence and inspect the exact recording.

## Run the next task

Give the coding agent `NEXT-RUN-PROMPT.md` after it has loaded `SKILL.md` and the reference files. The actual channel story premise must come from the user or existing canon; the Paper Crane episode remains a technical regression fixture, not an assumed channel direction.
