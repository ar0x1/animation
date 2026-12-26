# Package contents

```text
anime-shorts-production-v3/
├── SKILL.md
├── NEXT-RUN-PROMPT.md
├── INSTALL.md
├── README.md
├── CHANGELOG.md
├── UPGRADE-REPORT.md
├── references/
│   ├── paper-crane-render-audit.md
│   ├── mesh-face-and-character-quality.md
│   ├── motion-fluency-and-camera.md
│   ├── audio-sourcing-and-licensing.md
│   ├── 2.5d-pipeline.md
│   └── rendering-and-qa.md
├── scripts/
│   ├── apply_2_5d_source_repairs.py
│   ├── test_2_5d_repairs.py
│   └── validate_audio_manifest.py
└── templates/
    └── audio-source-manifest.json
```

The source patch script is intentionally guarded and must run against a clean working tree. Test output and visual review are required before calling the animation repaired.
