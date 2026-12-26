"""Render ep-001 to MP4 (silent picture pass), mux the synthesized mix,
and emit poster + contact sheet.  Frames are a pure function of the
integer frame number (renderer.render_frame), so re-renders are
deterministic; the pipe is written in frame order exactly once.
"""
from __future__ import annotations
import argparse, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image
import timeline as tl
import renderer

EP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                  "episodes", "ep-001-star-catcher")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def render_silent(out_mp4, scale=1.0):
    writer = imageio.get_writer(
        out_mp4, fps=tl.FPS, codec="libx264", quality=8,
        output_params=["-pix_fmt", "yuv420p"], macro_block_size=8, ffmpeg_log_level="error")
    t0 = time.time()
    for f in range(tl.FRAMES):
        img = renderer.render_frame(f)
        if scale != 1.0:
            img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        writer.append_data(np.asarray(img))
        if f % 60 == 59:
            print(f"  frame {f+1}/{tl.FRAMES}  ({time.time()-t0:.0f}s)", flush=True)
    writer.close()
    print(f"silent pass done in {time.time()-t0:.0f}s")


def mux(video_in, wav, out_mp4):
    subprocess.run([FFMPEG, "-y", "-i", video_in, "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-ar", "48000", "-movflags", "+faststart", out_mp4],
                   check=True, capture_output=True)


def contact_sheet(out_png):
    frames = [0, 60, 105, 118, 160, 220, 290, 360, 400, 433, 442, 470, 520, 599]
    ims = [renderer.render_frame(f).resize((300, 533)) for f in frames]
    sheet = Image.new("RGB", (300 * 7 + 48, 533 * 2 + 12), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, (6 + (i % 7) * 306, 6 + (i // 7) * 539))
    sheet.save(out_png)
    print("contact sheet:", out_png, "frames:", frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true", help="render at half scale, no audio mux")
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()
    os.makedirs(EP, exist_ok=True)
    if not args.skip_video:
        silent = os.path.join(EP, "star-catcher_silent.mp4")
        render_silent(silent, scale=0.5 if args.draft else 1.0)
        if not args.draft:
            wav = os.path.join(EP, "audio", "mix.wav")
            final = os.path.join(EP, "star-catcher_ep001.mp4")
            mux(silent, wav, final)
            print("final:", final)
    contact_sheet(os.path.join(EP, "contact-sheet.jpg"))
    poster = renderer.render_frame(560)
    poster.save(os.path.join(EP, "poster.jpg"), quality=90)
    print("poster: frame 560")


if __name__ == "__main__":
    main()
