"""Render ep-001 frames: evaluate(frame) -> 3D scene -> PNG (deterministic)."""
import os, sys, math, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
from engine3d import Renderer, Camera, clamp, track, smooth, ease_out, vadd, vmul
from animation import seg
import assets as A
import animation as AN
import character as CH

BASE_W, BASE_H = 1080, 1920
FONT_BOLD = None
FONT_ITALIC = None
FONT_REG = None

def _fonts():
    global FONT_BOLD, FONT_ITALIC, FONT_REG
    if FONT_BOLD: return
    cands_b = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']
    cands_i = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf']
    cands_r = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf']
    def pick(cands, size):
        for c in cands:
            if os.path.exists(c):
                return ImageFont.truetype(c, size)
        return ImageFont.load_default()
    FONT_BOLD = pick(cands_b, 10); FONT_ITALIC = pick(cands_i, 10); FONT_REG = pick(cands_r, 10)

def font(kind, size):
    _fonts()
    base = {'bold': FONT_BOLD, 'italic': FONT_ITALIC, 'reg': FONT_REG}[kind]
    return base.font_variant(size=max(8, int(size)))

ENV = None
def get_env():
    global ENV
    if ENV is None:
        ENV = A.Environment()
    return ENV

def render_frame(frame, out_w=1080, out_h=1920, ss=2):
    env = get_env()
    ev = AN.evaluate_frame(frame)
    pose, rig, crane = ev['pose'], ev['rig'], ev['crane']
    (cpos, ctgt, focal) = ev['camera']
    cam = Camera(cpos, ctgt, focal_mm=focal, width=out_w, height=out_h, ss=ss)
    R = Renderer(cam)
    # sky/sun/clouds far layer
    env.draw_static(R)
    env.draw_clouds(R, frame)
    env.draw_sway_plants(R, frame)
    env.draw_hanging_planter(R, frame, AN.hanging_planter_angle(frame))
    # sunflower head (turns to look in shot 4)
    syaw, spitch, bloom = AN.sunflower_state(frame)
    env.draw_sunflower_head(R, env.sunflower_top, syaw, spitch, bloom)
    # second crane waking in pot
    if ev['crane2']:
        c2 = ev['crane2']
        A.draw_crane(R, c2['pos'], yaw=c2['yaw'], pitch=c2['pitch'], roll=c2['roll'],
                     flap_deg=c2['flap'], scale=c2['scale'], pattern=False)
    # Nia contact shadow on floor
    rx, ry, rz = pose['root']
    air = clamp((ry - 0.85) * 1.4, 0, 0.55)
    sh_alpha = int(105 - air * 110)
    if sh_alpha > 8:
        shrink = 1 - air * 0.35
        R.disc((rx - 0.10 - air*0.15, 0.018, rz - 0.07), (1, 0, 0), (0, 0, 1),
               0.36*shrink, 0.20*shrink, (34, 38, 50), seg=18, alpha=sh_alpha, flat=True)
    # hero character + crane (depth-sorted in renderer)
    CH.draw_character(R, pose, rig)
    A.draw_crane(R, crane['pos'], yaw=crane['yaw'], pitch=crane['pitch'], roll=crane['roll'],
                 flap_deg=crane['flap'], scale=crane['scale'])
    # splash droplets, ripples, pollen sparkle
    for (pos, r) in AN.splash_particles(frame):
        R.disc(pos, cam.right, cam.up, r, r, (196, 226, 244), seg=8, alpha=215, flat=True)
    for (cx, cz, rr, alpha) in AN.ripple_rings(frame):
        pts = [(cx + rr*1.5*math.cos(2*math.pi*i/22), 0.022, cz + rr*math.sin(2*math.pi*i/22)) for i in range(23)]
        R.line(pts, (235, 248, 255), 0.006, alpha=alpha)
    for (pos, r) in AN.pollen_particles(frame):
        tw = 0.5 + 0.5 * math.sin(frame * 0.25 + pos[0] * 7)
        R.disc(pos, cam.right, cam.up, r, r, (255, 238, 190), seg=6, alpha=int(60 + 110 * tw), flat=True)
    img = R.finish(bg=(111, 168, 216))
    if ss > 1 or (out_w, out_h) != (img.size[0], img.size[1]):
        img = img.resize((out_w, out_h), Image.LANCZOS)
    img = _draw_captions(img, frame, cam, ss)
    return img

def _text_layer(size, draw_fn):
    layer = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_fn(d)
    return layer

def _draw_captions(img, frame, cam, ss):
    W, H = img.size
    sc = W / 1080.0
    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # bottom-center italic foley captions
    for (f0, f1, txt) in AN.CAPTIONS:
        if f0 <= frame < f1 and not txt.startswith('whoa'):
            fade = clamp(min((frame-f0)/6, (f1-frame)/8, 1), 0, 1)
            a = int(225 * fade)
            fnt = font('italic', 30 * sc)
            tw = d.textlength(txt, font=fnt)
            x = (W - tw) / 2; y = H - 108 * sc
            d.rounded_rectangle([x-18*sc, y-6*sc, x+tw+18*sc, y+44*sc], radius=14*sc, fill=(20, 18, 28, int(150*fade)))
            d.text((x, y), txt, font=fnt, fill=(255, 250, 238, a))
    # whoa pop anchored to head (projected from world)
    if 351 <= frame < 394:
        ev = AN.evaluate_frame(frame) if False else None
        # head world recomputed cheaply from stored? use camera projection of approx head via pose raw
        pose = AN.pose_for_frame_raw(frame)
        pose = AN.head_look(frame, pose)
        rig = CH.compute_rig(pose)
        hw = rig['joints_world']['head_c']
        pr = cam.project(hw)
        if pr:
            hx = pr[0] / ss; hy = pr[1] / ss  # internal -> final image coords
            pop = ease_out(seg(frame, 351, 358)) * (1 + 0.10 * math.sin((frame-351) * 0.5))
            fade = clamp(min((frame-351)/5, (394-frame)/8, 1), 0, 1)
            txt = 'whoa—!'
            fnt = font('bold', 92 * sc * pop)
            tile = Image.new('RGBA', (520, 190), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile)
            td.text((18, 30), txt, font=fnt, fill=(255, 255, 255, int(255*fade)),
                    stroke_width=max(1, int(10*sc*pop)), stroke_fill=(43, 33, 53, int(255*fade)))
            tile = tile.rotate(-7, expand=True, resample=Image.BICUBIC)
            _pw = max(1, int(tile.size[0]*sc*pop)); _ph = max(1, int(tile.size[1]*sc*pop))
            tile = tile.resize((_pw, _ph), Image.LANCZOS)
            overlay.alpha_composite(tile, (int(hx + 30*sc), int(hy - 235*sc)))
    # end title
    if frame >= 552:
        fade = clamp((frame - 552) / 14, 0, 1)
        a = int(240 * fade)
        title = 'N I A   O F   T H E   R O O F T O P   G A R D E N'
        fnt = font('bold', 37 * sc)
        tw = d.textlength(title, font=fnt)
        x = (W - tw) / 2; y = H - 175 * sc
        d.text((x, y), title, font=fnt, fill=(255, 252, 244, a), stroke_width=max(1, int(5*sc)), stroke_fill=(30, 26, 40, int(200*fade)))
        sub = 'the paper crane runaway'
        fnt2 = font('italic', 31 * sc)
        tw2 = d.textlength(sub, font=fnt2)
        d.text(((W-tw2)/2, y + 58*sc), sub, font=fnt2, fill=(255, 240, 214, int(220*fade)),
               stroke_width=max(1, int(4*sc)), stroke_fill=(30, 26, 40, int(180*fade)))
    return Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')

def _render_range(args):
    (frames, outdir, out_w, out_h, ss) = args
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    for fr in frames:
        path = os.path.join(outdir, f'frame_{fr:04d}.png')
        if os.path.exists(path):
            continue
        img = render_frame(fr, out_w, out_h, ss)
        img.save(path)
    return (frames[0], frames[-1], time.time() - t0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', help='comma list, e.g. 10,60,180')
    ap.add_argument('--range', nargs=2, type=int, help='start end')
    ap.add_argument('--out', default='renders/ep-001/frames')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--height', type=int, default=1920)
    ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
    if a.frames:
        frames = [int(x) for x in a.frames.split(',')]
    elif a.range:
        frames = list(range(a.range[0], a.range[1]))
    else:
        frames = [10, 60, 180, 260, 340, 400, 480, 560]
    frames = sorted(set(frames))
    chunks = []
    if a.workers > 1 and len(frames) > 4:
        import multiprocessing as mp
        n = a.workers
        per = math.ceil(len(frames) / n)
        chunks = [frames[i:i+per] for i in range(0, len(frames), per)]
        with mp.Pool(n) as pool:
            res = pool.map(_render_range, [(c, a.out, a.width, a.height, a.ss) for c in chunks])
        print('done', res)
    else:
        print(_render_range((frames, a.out, a.width, a.height, a.ss)))

if __name__ == '__main__':
    main()
