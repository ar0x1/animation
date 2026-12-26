#!/usr/bin/env bash
# ep-001 deterministic production pipeline: frames -> audio -> MP4 -> QA assets
set -euo pipefail
cd "$(dirname "$0")/.."

PY=.venv/bin/python
FF=$($PY -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")
FRAMES=renders/ep-001/frames
FINAL=renders/ep-001/final
mkdir -p "$FINAL"

# 1) full-res frames (1080x1920, 2x supersample downscaled), deterministic per frame
$PY src/render_episode.py --range 0 600 --out "$FRAMES" --width 1080 --height 1920 --ss 2 --workers 2

# 2) procedural soundtrack (exactly 20.0 s, 48 kHz)
$PY src/audio.py

# 3) encode master MP4 (H.264, CRF 16, AAC 192k, faststart)
"$FF" -y -framerate 30 -start_number 0 -i "$FRAMES/frame_%04d.png" \
  -i renders/ep-001/audio/ep001.wav \
  -map 0:v -map 1:a -c:v libx264 -pix_fmt yuv420p -crf 16 -preset medium \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest \
  "$FINAL/ep-001-paper-crane.mp4"

# 4) poster (frame 60 hero) + contact sheet for QA
cp "$FRAMES/frame_0060.png" "$FINAL/poster.png"
"$FF" -y -i "$FINAL/ep-001-paper-crane.mp4" -vf "select='eq(n\,60)+eq(n\,180)+eq(n\,300)+eq(n\,420)+eq(n\,490)+eq(n\,565)',scale=270:480,tile=3x2" -frames:v 1 "$FINAL/contact-sheet.png"
echo "DONE: $FINAL/ep-001-paper-crane.mp4"
