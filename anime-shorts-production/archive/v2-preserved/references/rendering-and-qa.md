# Rendering, Motion QA, and Delivery Gates

## 1. Default output profile

- 1080×1920 vertical 9:16;
- constant 30 fps unless the user asks for another rate;
- H.264 MP4, `yuv420p`, AAC audio at 48 kHz;
- preserve a high-quality intermediate before lossy delivery encoding;
- render vector edges and fine linework at sufficient internal resolution; supersample when needed.

Check current YouTube upload requirements before publishing. Do not assume delivery format guarantees platform eligibility.

## 2. Render stages

1. Validate series, character, location, episode, shot, camera, animation, and audio manifests.
2. Build or update scene assets idempotently.
3. Render a still design review for each hero character, prop, and important location.
4. Render an animatic at final frame rate with timing and audio.
5. Render a draft at reduced samples/resolution but full timing and cadence.
6. Create contact sheets with at least: every shot's first/middle/last frame, every key pose, every major expression, all cut boundaries, every prop contact, and all high-motion segments.
7. Create native-resolution crops for eyes, mouth, hands, prop grips, fine linework, and important text.
8. Watch the draft at normal speed and inspect high-motion sections frame-by-frame.
9. Record defects, fix source/curves/assets, and render again.
10. Render the final master, package with FFmpeg, then inspect the actual MP4 from start to end.
11. Update continuity and save the QA report.

A contact sheet is an overview, not a replacement for playback or frame-by-frame inspection.

## 3. Critical-failure conditions

Any of these makes the render fail regardless of numeric score:

- unapproved content or copying a reference story/character/IP;
- use of image/video generation models;
- “2.5D” claimed while the final shot is actually a single flat drawing with no real depth model;
- major character or environment assets remain placeholder primitives;
- character identity, anatomy, costume, or prop ownership changes accidentally;
- main action cannot be understood;
- visible joint gaps, broken anatomy, floating props, sliding feet, incorrect contact, or severe clipping;
- unintended camera jitter, frame stepping, popping, flicker, or frame-order dependence;
- lip sync or audio timing is visibly/audibly wrong where present;
- any missing/black/frozen frames not intentionally designed;
- audio clipping, broken track, missing ending, or accidental silence;
- final MP4 metadata or playback does not match the requested output.

## 4. Weighted review rubric (100 points)

Score only with concrete evidence and list shot IDs for deductions.

| Category | Weight | What is reviewed |
|---|---:|---|
| Story and staging | 15 | hook, goal, clarity, escalation, payoff, shot purpose |
| Character art and consistency | 20 | design, anatomy, face, hands, costume, linework, detail, continuity |
| Character acting and motion | 25 | key poses, timing, spacing, arcs, anticipation, follow-through, contact, facial acting |
| Camera and 2.5D depth | 15 | projection, depth, parallax, perspective, occlusion, camera path |
| Environment, lighting, materials | 10 | spatial detail, material identity, motivated light, shadows, colour |
| Sound and finishing | 10 | dialogue/foley/music mix, sync, captions, visual grade |
| Technical export and stability | 5 | metadata, frame integrity, deterministic output, encode quality |

Target ≥90/100 and zero critical failures. If a category is weak, fix the source, not the score. The rubric is a review aid, not a substitute for watching the video.

## 5. Motion QA measurements

Use automated measurements to find suspicious sections. They do not decide artistic quality by themselves.

### Frame integrity

- Count decoded frames and compare with expected duration × FPS.
- Check for unintended duplicate/frozen runs.
- Detect black frames and one-frame flashes.
- Compare repeated renders of the same frame.

### Motion consistency

For camera and tracked subjects, compute per-frame position/rotation/scale deltas. Inspect velocity, acceleration, and jerk for unexpected spikes. Use optical flow or tracked points to find abrupt discontinuities. Do not force every motion to have low jerk; impacts and deliberate snap actions may be sharp. Flag unexpected spikes and review them.

### Flicker

Inspect temporal luminance and colour changes in static regions and fine lines. Watch for aliasing shimmer, unstable shadows, shader noise, particle popping, z-fighting, and random texture changes. A high-detail still that flickers during playback is not acceptable.

### Performance

Track whether the character has new pose/face/gesture information across the shot. Detect long static intervals, then review them: a deliberate hold is acceptable; an unintentional frozen puppet is not. Do not enforce arbitrary “change every frame” rules.

## 6. Visual review at three scales

1. **Mobile scale:** view at actual phone-sized 9:16. Are the story, face, hands, and captions readable?
2. **Native resolution:** inspect full 1080×1920 frames for path quality, linework, material detail, occlusion, aliasing, and composition.
3. **Motion scale:** watch normal speed, half speed, and frame-by-frame around action, transitions, facial changes, and prop contacts.

Review all shots, not only one representative frame. At minimum inspect the first/middle/last frames of every shot and every key pose; inspect every frame of short critical actions if defects are suspected.

## 7. QA evidence report

The report must include:

- input revision and output path;
- renderer and dependency versions;
- resolution, FPS, frame count, duration, codecs, sample rate;
- checks actually run and their measured results;
- inspected frame numbers/contact sheet/crops;
- motion segments watched and defects found;
- each defect, shot ID, fix applied, and re-render evidence;
- weighted scores with rationale;
- unresolved limitations and final pass/fail.

Never set `visualContactSheetInspected: true` when only a filename exists. Never set `motionReviewed: true` when the MP4 was not played or inspected. No “pass” with unresolved critical failures.

## 8. FFmpeg packaging and checks

Use the installed FFmpeg version and inspect its help/docs before relying on flags. Typical delivery packaging from a mastered intermediate:

```bash
ffmpeg -i episode-master.mov \
  -c:v libx264 -preset slow -crf 17 \
  -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart \
  episode-final.mp4
```

Do not force `-r 30` when the approved episode profile uses another FPS. Do not encode a lossy MP4 repeatedly between editing stages.

Metadata inspection:

```bash
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,pix_fmt,sample_rate,channels \
  -of json episode-final.mp4
```

Additional checks may include FFmpeg `blackdetect`, `freezedetect`, audio loudness analysis, waveform review, and decoding the entire MP4. Interpret automated flags in context; intentional black holds are not defects.

## 9. Final delivery package

```text
dist/ep-001/
  episode-001.mp4
  episode-001.srt            # when captions are used
  poster.png                 # code-rendered still
  contact-sheet.jpg
  episode-manifest.json
  continuity-update.json
  qa-report.json
```

Keep source code and caches outside the final delivery folder.
