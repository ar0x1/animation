"""ep-002 "Storm Warden" renderer: 600 frames -> silent H.264 -> AAC mux.

Mirrors ep-001's proven pipeline (macro_block_size=8 keeps width exactly
1080; audio is the original synthesized mix from battle_audio.py, timed
from the same EVENT_LIST as the picture FX).
"""
from __future__ import annotations
import argparse, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import imageio
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image
import battle_timeline as bt
import battle_renderer as br

EP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "..", "episodes", "ep-002-storm-warden"))
FFMPEG = get_ffmpeg_exe()
FINAL = os.path.join(EP, "storm-warden_ep002.mp4")


def render_silent(out_mp4, scale=1.0):
    writer = imageio.get_writer(
        out_mp4, fps=getattr(bt, "FPS", 30), codec="libx264", quality=8,
        output_params=["-pix_fmt", "yuv420p"], macro_block_size=8,
        ffmpeg_log_level="error")
    t0 = time.time()
    for f in range(getattr(bt, 'FRAMES', 600)):
        img = br.render_frame(f)
        if scale != 1.0:
            img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        writer.append_data(np.asarray(img))
        if f % 60 == 59:
            print(f"  frame {f+1}/600  ({time.time()-t0:.0f}s)", flush=True)
    writer.close()
    print(f"silent pass done in {time.time()-t0:.0f}s")


def mux(video_in, wav, out_mp4):
    subprocess.run([FFMPEG, "-y", "-i", video_in, "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-ar", "48000", "-movflags", "+faststart", out_mp4],
                   check=True, capture_output=True)


def contact_sheet(out_png):
    frames = [0, 72, 120, 185, 248, 318, 405, 438, 512, 530, 560, 599]
    ims = [br.render_frame(f).resize((300, 533)) for f in frames]
    sheet = Image.new("RGB", (300 * 6 + 42, 533 * 2 + 12), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, (6 + (i % 6) * 306, 6 + (i // 6) * 539))
    sheet.save(out_png, quality=90)
    print("contact sheet:", out_png, "frames:", frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true", help="half scale, no audio mux")
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()
    os.makedirs(os.path.join(EP, "audio"), exist_ok=True)
    if not args.skip_video:
        silent = os.path.join(EP, "storm-warden_silent.mp4")
        render_silent(silent, scale=0.5 if args.draft else 1.0)
        if not args.draft:
            import battle_audio
            wav = os.path.join(EP, "audio", "mix.wav")
            battle_audio.main(wav)
            mux(silent, wav, FINAL)
            print("final:", FINAL)
            os.remove(silent)
    contact_sheet(os.path.join(EP, "contact-sheet.jpg"))
    poster = br.render_frame(520)
    poster.save(os.path.join(EP, "poster.jpg"), quality=90)
    print("poster: frame 520")


if __name__ == "__main__":
    main()
