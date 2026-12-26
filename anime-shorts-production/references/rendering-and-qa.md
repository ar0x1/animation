# Rendering and QA Reference

## Output profile

Default delivery profile:

- Canvas: 1080 × 1920
- Aspect ratio: 9:16
- Frame rate: 30 fps constant frame rate
- Container: MP4
- Video: H.264
- Pixel format: `yuv420p`
- Audio: AAC, 48 kHz
- Metadata: fast-start (`+faststart`)

The user may choose another resolution or frame rate. Recalculate every shot duration from the selected FPS and keep Blender, Remotion, and audio timing aligned.

## Suggested render stages

### 1. Validate manifests

Check:

- unique IDs
- valid character and location references
- positive frame durations
- all shot ranges within their scene range
- scene ranges within episode duration
- no unintended shot overlaps or gaps
- dialogue and audio cue ranges inside episode duration
- each recurring character references an approved design revision
- every procedural effect has a stable seed

### 2. Build Blender scenes

- Rebuild scene data idempotently.
- Clear only objects owned by the generated scene collection.
- Create materials and objects from stable IDs.
- Set frame start/end and FPS from episode manifest.
- Set render resolution and output color management explicitly.
- Set an explicit frame before each one-frame render or render a contiguous cached range.
- Save render profiles and script logs.

### 3. Preview render

Use reduced resolution/samples and render representative frames:

- first frame of each shot
- middle frame of each shot
- final frame of each shot
- frames immediately before and after every cut
- dialogue frames with significant mouth shapes
- frames with overlapping foreground layers
- frames with fast camera movement or effects

Make a contact sheet for quick review. Also inspect full-size close-ups for faces, hands, typography, and fine linework.

### 4. Visual QA checklist

Mark each item pass/fail and record affected shot IDs.

**Story and continuity**
- [ ] The opening hook is visible quickly.
- [ ] The immediate objective and obstacle are understandable.
- [ ] Each shot contributes new information or emotion.
- [ ] The part delivers a micro-payoff and a meaningful next-part pull.
- [ ] Character knowledge, props, costume, and location remain consistent.

**Character quality**
- [ ] Silhouette and proportions match the approved design.
- [ ] Eyes, brows, mouth, and gaze read at phone size.
- [ ] Hands and prop grips are readable.
- [ ] Joint overlaps have no visible gaps.
- [ ] Hair/clothing secondary motion is motivated and controlled.
- [ ] Expressions change through the whole face, not only the mouth.

**2.5D and camera**
- [ ] Depth layers are distinct and coherent.
- [ ] Parallax follows camera movement logically.
- [ ] Camera movement supports the dramatic beat.
- [ ] No camera jitter, accidental crop, unwanted clipping, or seasick motion.
- [ ] Foreground occlusion does not hide critical action.

**Rendering**
- [ ] No flicker, popping, z-fighting, missing layers, or broken shader output.
- [ ] No unintended black frames or duplicated frames.
- [ ] Re-rendering the same frame produces the same result within the chosen tolerance.
- [ ] All assets and fonts load before frame capture.
- [ ] Scene cuts and transitions do not produce one-frame gaps.

**Audio and captions**
- [ ] Dialogue is intelligible.
- [ ] Mouth motion matches line timing where applicable.
- [ ] Music does not mask dialogue.
- [ ] No clipping, pops, or abrupt truncation.
- [ ] Captions match the script and stay inside the vertical safe region.

**Export**
- [ ] Expected resolution, aspect ratio, duration, and FPS.
- [ ] H.264 video and AAC audio where requested.
- [ ] Audio sample rate is 48 kHz.
- [ ] MP4 is playable from start to finish.
- [ ] Final file has no black tail or missing audio tail.

Do not mark a checklist item as passed unless it was actually inspected or measured.

## Example FFmpeg final packaging command

Use this only when the input is already a finished master that needs a delivery encode. Replace filenames as needed.

```bash
ffmpeg -i episode-master.mov \
  -c:v libx264 -preset medium -crf 18 \
  -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart \
  episode-final.mp4
```

Do not force `-r 30` if the selected production profile uses another FPS. Confirm source frame rate before encoding.

## Useful automated checks

The QA script may use FFmpeg filters such as `blackdetect` and `silencedetect`, `ffprobe` metadata inspection, and frame extraction. Automated checks supplement human review; they cannot decide whether acting, composition, or story clarity is good.

Example metadata inspection:

```bash
ffprobe -v error \
  -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels \
  -of json episode-final.mp4
```

Example black-frame scan:

```bash
ffmpeg -i episode-final.mp4 -vf "blackdetect=d=0.08:pix_th=0.10" -an -f null -
```

Thresholds are starting points. Review false positives such as intentional fades or a deliberately dark opening.

## Repeatability test

Render a small set of frames twice in separate processes. Compare pixel output or a perceptual image hash. If the output differs unexpectedly, inspect:

- unseeded random values
- dependence on mutable state or frame order
- physics caches not versioned or fully baked
- asynchronous font/asset loading
- time-based CSS or JS animation
- GPU driver or shader compilation differences

A small numerical difference may be acceptable across different hardware, but the scene must not visibly flicker or change composition.

## Delivery package

Recommended structure:

```text
dist/ep-001/
├── episode-001.mp4
├── episode-001.srt          # if captions are requested
├── poster.svg               # code-authored poster, if requested
├── episode-manifest.json
├── continuity-update.json
└── qa-report.json
```

The source tree and render cache should remain separate from this delivery folder.


## Publishing handoff

Before uploading, verify the title, description, audience selection, visibility, captions, and rights for every audio/visual asset. YouTube's help page currently notes that creators aged 13–17 have private as the default upload privacy setting; do not assume a new upload is public. Review the visibility setting deliberately and follow the platform's current requirements: https://support.google.com/youtube/answer/12779649.
