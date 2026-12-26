"""2.5D scene renderer: layered planes in a real perspective projector.

Every element is anchored in world space (x along rooftop, y down,
z depth; camera at z=-dist).  Projection scale = FOCAL/(dist+z), so
parallax, occlusion and foreground speed all derive from depth --
layers are never slid by arbitrary amounts (skill 2.5D pipeline).
The character is a code-authored sprite (character.py) placed at z=0;
the paper star is drawn as crisp origami facets (deliberate hard
edges for paper, per mesh skill), with a streamed ribbon trail.
"""
from __future__ import annotations
import math, random
import numpy as np
from PIL import Image, ImageDraw
import timeline as tl
import character as ch

W, H = tl.W, tl.H
INK = ch.INK
GY = tl.GROUND_Y

# ------------------------------------------------------------ seeded world
_rng = random.Random(20261226)
BUILDINGS = []
_x = -250
while _x < 3700:
    _bw = _rng.randint(100, 230)
    BUILDINGS.append((_x, _bw, _rng.randint(150, 520), _rng.choice(
        [(92, 102, 140), (104, 110, 150), (82, 94, 128), (116, 118, 156)])))
    _x += _bw + _rng.randint(6, 40)
WINDOWS = []
for (bx, bw, bh, _c) in BUILDINGS:
    for _ in range(bw * bh // 2600):
        WINDOWS.append((bx + _rng.randint(8, bw - 8), 1210 - bh + _rng.randint(10, bh - 12),
                        _rng.random() < 0.45))
HILLS = [(-300 + i * 150, 1165 - (55 * math.sin(i * 0.7) + 34 * math.sin(i * 1.9 + 2))) for i in range(28)]
CLOUDS = []
for _ in range(8):
    CLOUDS.append((_rng.randint(-100, 3500), _rng.randint(170, 430),
                   [( _rng.randint(-150, 150), _rng.randint(-24, 24), _rng.randint(50, 130)) for _ in range(5)]))
PUDDLES = []
for _px in (260, 640, 1080, 1520, 1980, 2380, 2720, 3050, 3360):
    PUDDLES.append((_px + _rng.randint(-60, 60), _rng.randint(-140, 240),
                    _rng.randint(95, 185), _rng.randint(38, 78)))
PLANTS = []
for _px in range(120, 3500, 210):
    if _rng.random() < 0.25:
        continue
    PLANTS.append((_px + _rng.randint(-40, 40), 210, _rng.randint(0, 360)))
STAINS = [(_rng.randint(0, 3400), _rng.randint(30, 95), _rng.randint(10, 26)) for _ in range(26)]
BIRDS = [(i * 1130 + 300, 400 + i * 66) for i in range(3)]
LEAVES = [(_rng.randint(0, 3400), _rng.randint(700, 1250), _rng.randint(0, 360)) for _ in range(9)]


def _glow_sprite(size=256, warm=(255, 196, 96)):
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - d, 0, 1) ** 2.4
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = warm
    arr[..., 3] = (a * 205).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


GLOW = _glow_sprite()


def _sky():
    top = np.array([84, 138, 170]); mid = np.array([152, 192, 206])
    low = np.array([247, 201, 139]); hor = np.array([255, 217, 168])
    yy = np.linspace(0, 1, H)[:, None]
    img = np.zeros((H, W, 3), np.uint8)
    for i in range(H):
        t = i / H
        if t < 0.45:
            c = top * (1 - t / 0.45) + mid * (t / 0.45)
        elif t < 0.72:
            c = mid * (1 - (t - 0.45) / 0.27) + low * ((t - 0.45) / 0.27)
        else:
            c = low * (1 - (t - 0.72) / 0.28) + hor * ((t - 0.72) / 0.28)
        img[i, :, :] = c
    return Image.fromarray(img, "RGB")


SKY = _sky()


def P3(dr_img_pt, cam):
    (cx, cy, dist), = [cam]
    return dr_img_pt


def proj(cam, x, y, z):
    (cx, cy, dist) = cam
    sc = tl.FOCAL / (dist + z)
    return (W / 2 + (x - cx) * sc, H / 2 + (y - cy) * sc)


def scale_at(cam, z):
    return tl.FOCAL / (cam[2] + z)


def poly3(dr, cam, pts3, fill, outline=None, width=3):
    pts = [proj(cam, x, y, z) for (x, y, z) in pts3]
    dr.polygon(pts, fill=fill, outline=outline, width=width if outline else 1)


def line3(dr, cam, pts3, fill, width=4):
    dr.line([proj(cam, x, y, z) for (x, y, z) in pts3], fill=fill, width=width, joint="curve")


def ellipse3(dr, cam, cx, cy, cz, rx, ry, fill, outline=None, width=3, n=20):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        pts.append(proj(cam, cx + rx * math.cos(t), cy + ry * math.sin(t), cz))
    dr.polygon(pts, fill=fill, outline=outline, width=width if outline else 1)


def ground_ellipse_pts(cam, cx, cz, rx, rz, n=22):
    return [proj(cam, cx + rx * math.cos(2 * math.pi * i / n), GY,
                 cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ------------------------------------------------------------ prop: watering can
def draw_can(dr, cam, pos, tilt_deg):
    cx, cy = pos[0], pos[1]
    a = math.radians(tilt_deg)
    def L(dx, dy):
        return (cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a), 0)
    body = [L(-52, 52), L(38, 52), L(48, -26), L(-36, -34)]
    poly3(dr, cam, body, (58, 128, 178, 255), outline=INK, width=4)
    poly3(dr, cam, [L(-36, -34), L(48, -26), L(44, -44), L(-30, -50)], (86, 158, 202, 255), outline=INK, width=3)
    # spout to the right-down + rose head
    line3(dr, cam, [L(26, 14), L(100, 48)], (58, 128, 178, 255), width=17)
    ellipse3(dr, cam, *(lambda q: (q[0], q[1], 0)) (L(108, 52)), 20, 12, (86, 158, 202, 255), outline=INK, width=3)
    # handle arc (grip point at top centre)
    arc = [L(-34 + 68 * t, -38 - 30 * math.sin(math.pi * t)) for t in [i / 10 for i in range(11)]]
    line3(dr, cam, arc, (40, 105, 150, 255), width=7)
    # water drops when held tilted early (opening beat)
    return


# ------------------------------------------------------------ star prop
def draw_star(dr, cam, f, main_img):
    sx, sy = tl.star_pos(f)
    # ribbon trail (streamers sample the star's own past path)
    for k, col, wd in ((1, (255, 107, 87, 255), 9), (2, (42, 161, 152, 255), 7)):
        pts = []
        for j in range(0, 7):
            px, py = tl.star_pos(max(0, f - j * 4 - k * 3))
            pts.append(proj(cam, px - 6, py + 34 + j * 3, 0))
        dr.line(pts, fill=col, width=wd, joint="curve")
    # glow (on overlay, soft)
    burst = 0.0
    if f > tl.CATCH_FRAME:
        burst = 1.9 * math.exp(-(f - tl.CATCH_FRAME) / 22.0)
    elif f > 400:
        burst = 0.45 * tl.ramp(f, 400, 442)
    gs = int(300 * (1.0 + burst) * scale_at(cam, 0))
    if gs > 8:
        g = GLOW.resize((gs, gs), Image.LANCZOS)
        gx, gy = proj(cam, sx, sy, 0)
        main_img.paste(g, (int(gx - gs / 2), int(gy - gs / 2)), g)
    # origami star: crisp facets (intentional hard edges for paper)
    if f < tl.CATCH_FRAME:
        vx = tl.star_pos(min(599, f + 2))[0] - tl.star_pos(max(0, f - 2))[0]
        vy = tl.star_pos(min(599, f + 2))[1] - tl.star_pos(max(0, f - 2))[1]
        heading = math.degrees(math.atan2(vy, vx)) if (vx or vy) else 0
        spin = tl.ramp(f, 72, 150) * 26
        ang = heading * 0.35 + spin - 90
        w = tl.ramp(f, tl.CATCH_FRAME - 30, tl.CATCH_FRAME)
        ang = ang * (1 - w) + (-90) * w
    else:
        w = tl.ramp(f, tl.CATCH_FRAME, tl.CATCH_FRAME + 45)
        ang = -90 + 18 * math.sin((f - tl.CATCH_FRAME) * 0.05) * math.exp(-(f - tl.CATCH_FRAME) / 40.0)
        ang = lerp_angle(-72, ang, w)
    R = 54.0
    pts = []
    for i in range(10):
        rr = R if i % 2 == 0 else R * 0.46
        aa = math.radians(ang + i * 36)
        pts.append(proj(cam, sx + rr * math.cos(aa), sy + rr * math.sin(aa), 0))
    cx, cy = proj(cam, sx, sy, 0)
    for i in range(10):
        facet = (255, 214, 120, 255) if i % 2 == 0 else (252, 176, 84, 255)
        if i in (7, 8, 9):
            facet = (240, 150, 66, 255)
        dr.polygon([(cx, cy), pts[i], pts[(i + 1) % 10]], fill=facet)
    dr.polygon(pts, outline=INK, width=4)
    # top loop (grip anchor)
    lx, ly = proj(cam, sx, sy - 58, 0)
    dr.ellipse([lx - 11 * scale_at(cam, 0), ly - 13 * scale_at(cam, 0),
                lx + 11 * scale_at(cam, 0), ly + 13 * scale_at(cam, 0)],
               outline=(224, 84, 66, 255), width=5)
    # sparkle trail (pre-catch)
    if f < tl.CATCH_FRAME:
        for k in range(1, 6):
            px, py = tl.star_pos(max(0, f - k * 5))
            qx, qy = proj(cam, px, py, 0)
            s = (15 - k * 2) * scale_at(cam, 0) * (0.7 + 0.3 * math.sin(f * 0.4 + k))
            if s > 2:
                dr.line([(qx - s, qy), (qx + s, qy)], fill=(255, 226, 150, 210), width=3)
                dr.line([(qx, qy - s), (qx, qy + s)], fill=(255, 226, 150, 210), width=3)
    # catch burst particles (analytic, seeded directions)
    if tl.CATCH_FRAME <= f < tl.CATCH_FRAME + 85:
        t = f - tl.CATCH_FRAME
        rr = random.Random(99)
        ox, oy = tl.star_pos(tl.CATCH_FRAME)
        for i in range(18):
            th = rr.uniform(0, 2 * math.pi); sp = rr.uniform(1.2, 4.2)
            dist = sp * t * math.exp(-t / 46.0) * 2.4
            px = ox + math.cos(th) * dist
            py = oy + math.sin(th) * dist * 0.8 + 0.012 * t * t
            qx, qy = proj(cam, px, py, 0)
            s = max(1.5, (5 - t * 0.04)) * scale_at(cam, 0)
            dr.ellipse([qx - s, qy - s, qx + s, qy + s], fill=(255, 214, 110, 235))


def lerp_angle(a, b, w):
    d = (b - a + 180) % 360 - 180
    return a + d * w


# ------------------------------------------------------------ scene pieces
def draw_clothesline(dr, cam, f):
    z = 150
    for px in (1000, 1470):
        line3(dr, cam, [(px, GY, z), (px, 558, z)], (70, 64, 84, 255), width=7)
        line3(dr, cam, [(px - 26, GY - 240, z), (px + 26, GY - 240, z)], (70, 64, 84, 255), width=5)
    # sag curve through (1000,558)-(1235,613)-(1470,558)
    def sag(x):
        t = (x - 1000) / 470.0
        return 558 + 55 * (1 - (2 * t - 1) ** 2)
    pts = [(1000 + i * 47, sag(1000 + i * 47), z) for i in range(11)]
    line3(dr, cam, pts, (58, 52, 72, 255), width=3)
    # hanging towel (waves with gust)
    g = tl.gust_envelope(f)
    tx = 1330
    sway = math.sin(f * 0.16) * 9 * g
    towel = [(tx, sag(tx), z), (tx + 96, sag(tx + 96), z),
             (tx + 96 + sway, sag(tx + 96) + 118, z), (tx + sway, sag(tx) + 118, z)]
    poly3(dr, cam, towel, (120, 190, 196, 255), outline=(52, 70, 84, 255), width=3)
    # star string while hanging
    if f < 84:
        sx, sy = tl.star_pos(f)
        line3(dr, cam, [(1122, sag(1122), z), (sx, sy - 58, 0)], (90, 70, 60, 255), width=3)


def draw_plant(dr, cam, x, z, seed, f):
    sway = tl.gust_envelope(f) * 7 * math.sin(f * 0.11 + seed)
    pot = [(x - 26, GY, z), (x + 26, GY, z), (x + 31, GY - 44, z), (x - 31, GY - 44, z)]
    poly3(dr, cam, pot, (184, 102, 72, 255), outline=(80, 50, 44, 255), width=3)
    rng = random.Random(seed)
    for i in range(6):
        ang = math.radians(-70 + i * 27 + sway + rng.uniform(-6, 6))
        ln = rng.uniform(52, 86)
        tip = (x + math.cos(ang) * ln * 0.55, GY - 44 - abs(math.sin(ang)) * ln - rng.uniform(0, 16))
        ex, ey = proj(cam, tip[0], tip[1], z)
        sc = scale_at(cam, z)
        dr.ellipse([ex - 15 * sc, ey - 26 * sc, ex + 15 * sc, ey + 26 * sc],
                   fill=(86, 138, 96, 255), outline=(44, 78, 58, 255), width=2)


def draw_water_tank(dr, cam):
    x, z = 2080, 240
    poly3(dr, cam, [(x - 88, GY, z), (x + 88, GY, z), (x + 88, 1060, z), (x - 88, 1060, z)],
          (126, 140, 158, 255), outline=(58, 66, 86, 255), width=4)
    ellipse3(dr, cam, x, 1060, z, 88, 24, (150, 164, 182, 255), outline=(58, 66, 86, 255), width=4)
    ellipse3(dr, cam, x, 1128, z, 52, 15, (104, 118, 140, 255), outline=(58, 66, 86, 255), width=3)
    for yy in (1160, 1230, 1300):
        line3(dr, cam, [(x - 88, yy, z), (x + 88, yy, z)], (96, 108, 130, 255), width=4)
    line3(dr, cam, [(x + 88, 1090, z), (x + 88, GY, z)], (70, 80, 100, 255), width=6)


def draw_hut(dr, cam, f):
    x, z = 430, 300
    poly3(dr, cam, [(x - 150, GY, z), (x + 150, GY, z), (x + 150, 1130, z), (x - 150, 1130, z)],
          (168, 124, 94, 255), outline=(84, 62, 50, 255), width=4)
    poly3(dr, cam, [(x - 175, 1130, z), (x + 175, 1130, z), (x + 60, 1022, z), (x - 90, 1022, z)],
          (120, 84, 72, 255), outline=(70, 48, 44, 255), width=4)
    win_on = 0.75 + 0.25 * math.sin(f * 0.01)
    poly3(dr, cam, [(x - 70, 1210, z), (x - 6, 1210, z), (x - 6, 1152, z), (x - 70, 1152, z)],
          (255, 196, 110, 255), outline=(84, 62, 50, 255), width=3)
    poly3(dr, cam, [(x + 50, 1240, z), (x + 112, 1240, z), (x + 112, 1170, z), (x + 50, 1170, z)],
          (96, 116, 132, 255), outline=(84, 62, 50, 255), width=3)


def render_frame(f):
    cam_xy, _d = tl.camera_at(f)
    cam = (cam_xy[0], cam_xy[1], _d)
    (cx, cy, dist) = cam
    img = SKY.copy()
    dr = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    pose = tl.pose_at(f)
    g = tl.gust_envelope(f)

    # sun glow (world-anchored, far plane)
    sun = proj(cam, 2650, 430, 2500)
    gs = int(520 * scale_at(cam, 2500))
    if gs > 8:
        im = GLOW.resize((gs, gs), Image.LANCZOS)
        overlay.paste(im, (int(sun[0] - gs / 2), int(sun[1] - gs / 2)), im)
    # clouds
    for (wx, wy, blobs) in CLOUDS:
        for (dx, dy, r) in blobs:
            ex, ey = proj(cam, wx + dx, wy + dy, 2400)
            s = scale_at(cam, 2400)
            dr.ellipse([ex - r * s, ey - r * 0.32 * s, ex + r * s, ey + r * 0.32 * s],
                       fill=(246, 232, 212, 255))
            dr.ellipse([ex - r * 0.8 * s, ey - r * 0.42 * s, ex + r * 0.8 * s, ey + r * 0.12 * s],
                       fill=(250, 238, 222, 255))
    # birds
    for i, (bx0, by) in enumerate(BIRDS):
        bx = 3200 - ((f * 2 + i * 1050) % 3600)
        byy = by + 18 * math.sin(f * 0.05 + i * 2)
        qx, qy = proj(cam, bx, byy, 1900)
        s = scale_at(cam, 1900)
        flap = 7 * s * math.sin(f * 0.35 + i)
        dr.line([(qx - 17 * s, qy - flap), (qx, qy), (qx + 17 * s, qy - flap)],
                fill=(52, 56, 84, 255), width=max(2, int(3 * s)))
    # far buildings (z=1500) + windows
    for (bx, bw, bh, col) in BUILDINGS:
        x0, y0 = proj(cam, bx, 1210 - bh, 1500)
        x1, y1 = proj(cam, bx + bw, 1210, 1500)
        if x1 < -50 or x0 > W + 50:
            continue
        dr.rectangle([x0, y0, x1, y1], fill=col + (255,))
        dr.rectangle([x0, y0, x1, y0 + 5 * scale_at(cam, 1500)], fill=(150, 158, 190, 255))
    for (wx, wy, lit) in WINDOWS:
        qx, qy = proj(cam, wx, wy, 1500)
        if -10 < qx < W + 10 and -10 < qy < H + 10:
            s = scale_at(cam, 1500)
            dr.rectangle([qx, qy, qx + 5 * s, qy + 7 * s],
                         fill=(255, 205, 120, 255) if lit else (70, 80, 112, 255))
    # hills (z=950)
    hpts = [proj(cam, x, y, 950) for (x, y) in HILLS]
    hpts += [proj(cam, 3900, GY, 950), proj(cam, -400, GY, 950)]
    dr.polygon(hpts, fill=(110, 140, 138, 255))
    # mid rooftops (z=-160 blocks behind-left/right)
    for (mx, mw, mh, col) in ((-260, 520, 300, (150, 128, 118, 255)), (2950, 700, 360, (146, 122, 116, 255))):
        x0, y0 = proj(cam, mx, GY - mh, -160)
        x1, y1 = proj(cam, mx + mw, GY, -160)
        dr.rectangle([x0, y0, x1, y1], fill=col)
        dr.rectangle([x0, y0, x1, y0 + 10], fill=(178, 156, 140, 255))
    # parapet back wall (z=330)
    poly3(dr, cam, [(-300, GY, 330), (3650, GY, 330), (3650, 1245, 330), (-300, 1245, 330)],
          (196, 138, 104, 255), outline=(120, 84, 64, 255), width=3)
    poly3(dr, cam, [(-300, 1245, 330), (3650, 1245, 330), (3650, 1272, 330), (-300, 1272, 330)],
          (222, 172, 132, 255))
    for (sx_, sw, sl) in STAINS:
        x0, y0 = proj(cam, sx_, 1272, 330); x1, y1 = proj(cam, sx_ + sw, 1272 + sl, 330)
        dr.rectangle([x0, y0, x1, y1], fill=(176, 120, 92, 255))
    draw_hut(dr, cam, f)
    draw_water_tank(dr, cam)
    # antenna near leap zone
    line3(dr, cam, [(3150, GY, 250), (3150, 1010, 250)], (66, 62, 80, 255), width=5)
    for ay in (1060, 1120, 1180):
        line3(dr, cam, [(3092, ay, 250), (3208, ay, 250)], (66, 62, 80, 255), width=4)
    if tl.shot_at(f) == 1:
        draw_clothesline(dr, cam, f)
    else:
        # line remains in S2/S3 background (poles pass through frame)
        draw_clothesline(dr, cam, f)
    for (px, pz, seed) in PLANTS:
        qx, _ = proj(cam, px, GY, pz)
        if -160 < qx < W + 160:
            draw_plant(dr, cam, px, pz, seed, f)
    # ground plane (wet tiles): back z=+380; front edge rides the camera
    # near plane (170 units ahead of it) so the plane always fills the
    # frame bottom at any dolly distance -- an infinite-plane clip.
    zf = -dist + 170
    poly3(dr, cam, [(-350, GY, 380), (3700, GY, 380), (3700, GY, zf), (-350, GY, zf)],
          (128, 106, 114, 255))
    _bounds = [zf]
    _v = zf + 160
    while _v < 380:
        _bounds.append(_v); _v += 160
    _bounds.append(380)
    for _i in range(len(_bounds) - 1):
        _za, _zb = _bounds[_i], _bounds[_i + 1]
        c = (112, 92, 102, 255) if (_i % 2 == 0) else (140, 116, 124, 255)
        poly3(dr, cam, [(-350, GY, _zb), (3700, GY, _zb), (3700, GY, _za), (-350, GY, _za)], c)
        line3(dr, cam, [(-350, GY, _za), (3700, GY, _za)], (92, 74, 86, 255), width=3)
    for gx in range(-180, 3601, 180):
        line3(dr, cam, [(gx, GY, 380), (gx, GY, zf)], (92, 74, 86, 255), width=3)
    # puddles (reflections of sky) + contact ripples
    for (px, pz, rx, rz) in PUDDLES:
        pts = ground_ellipse_pts(cam, px, pz, rx, rz)
        dr.polygon(pts, fill=(146, 166, 182, 255), outline=(104, 98, 110, 255), width=2)
        pts2 = ground_ellipse_pts(cam, px - rx * 0.18, pz, rx * 0.45, rz * 0.42)
        dr.polygon(pts2, fill=(168, 186, 196, 255))
    # contact shadow under character (shrinks/fades with air height)
    air = pose["air"]
    sh_rx = max(70.0, 185 - air * 0.35)
    sh_a = int(max(35, 118 - air * 0.3))
    od.polygon(ground_ellipse_pts(cam, pose["root_x"] + 12, 0, sh_rx, 54),
               fill=(46, 36, 58, sh_a))
    # splashes at foot contacts (analytic droplets)
    for (cf, _nm, fx) in tl.foot_contacts():
        t = f - cf
        if 0 <= t <= 15:
            rng = random.Random(cf * 13 + 7)
            for i in range(7):
                vx = rng.uniform(-2.6, 2.6); vy = rng.uniform(2.2, 5.2)
                px = fx + vx * t; py = GY - (vy * t - 0.55 * t * t) - 4
                if py > GY - 2:
                    continue
                qx, qy = proj(cam, px, min(py, GY - 3), 0)
                s = scale_at(cam, 0)
                dr.ellipse([qx - 3 * s, qy - 4 * s, qx + 3 * s, qy + 4 * s], fill=(206, 226, 232, 255))
            # expanding ripple ring on ground plane
            rr = 14 + t * 9
            od.line(ground_ellipse_pts(cam, fx, 0, rr, rr * 0.34) + [proj(cam, fx + rr, GY, 0)],
                    fill=(220, 232, 236, max(0, 170 - t * 12)), width=3, joint="curve")
    # wind-blown leaves
    for i, (lx0, ly0, ph) in enumerate(LEAVES):
        lx = (lx0 + f * (1.4 + g * 3.2) + 60 * math.sin(f * 0.05 + ph)) % 3600 - 100
        ly = ly0 + 34 * math.sin(f * 0.07 + ph * 2)
        qx, qy = proj(cam, lx, ly, -60)
        s = scale_at(cam, -60) * (0.5 + g * 0.7)
        if s > 0.4:
            dr.ellipse([qx - 9 * s, qy - 5 * s, qx + 9 * s, qy + 5 * s],
                       fill=(196, 140, 76, int(120 + 110 * g)), outline=(140, 96, 52, 200), width=1)
    # watering can (behind character sprite so the hand grips over it)
    canx, cany, tilt, _st = tl.watering_can_pos(f, pose)
    draw_can(dr, cam, (canx, cany), tilt)
    # star glow under character is handled in draw_star overlay call below;
    # character sprite at z=0
    sprite, anchor, dw, dh = ch.draw_character(pose)
    sc0 = scale_at(cam, 0)
    nw, nh = max(2, int(sprite.width * sc0 / ch.SS)), max(2, int(sprite.height * sc0 / ch.SS))
    sprite_r = sprite.resize((nw, nh), Image.LANCZOS)
    gx, gy = proj(cam, pose["root_x"], GY, 0)
    ax, ay = anchor[0] * sc0 / ch.SS, anchor[1] * sc0 / ch.SS
    img.paste(sprite_r, (int(gx - ax), int(gy - ay)), sprite_r)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    dr = ImageDraw.Draw(img)
    # star + ribbon (front layer; glow pasted under its facets)
    draw_star(dr, cam, f, img)
    dr = ImageDraw.Draw(img)
    # foreground string lights (z=-520, near camera: large, fast parallax)
    fy_base = cy - 405
    pts = []
    for i in range(15):
        wx = cx - 950 + i * 136
        wy = fy_base + 54 * (1 - ((i - 7) / 7.0) ** 2)
        pts.append(proj(cam, wx, wy, -520))
    dr.line(pts, fill=(52, 46, 66, 255), width=4)
    for i, (qx, qy) in enumerate(pts):
        if i % 2 == 0:
            s = scale_at(cam, -520)
            ly = qy + 30 * s
            dr.line([(qx, qy), (qx, ly)], fill=(52, 46, 66, 255), width=3)
            gs2 = int(64 * s)
            bulb = GLOW.resize((gs2, gs2), Image.LANCZOS)
            img.paste(bulb, (int(qx - gs2 / 2), int(ly - gs2 / 2)), bulb)
            dr.ellipse([qx - 7 * s, ly - 7 * s, qx + 7 * s, ly + 7 * s], fill=(255, 220, 140, 255), outline=(120, 86, 40, 255))
        dr = ImageDraw.Draw(img)
    # foreground leaves, bottom-left occluder (camera-relative, gust sway)
    sway = math.sin(f * 0.09) * 8 * g
    for i, (lx, ly, rx, ry) in enumerate([(30, 1900, 150, 66), (120, 1930, 180, 76), (210, 1880, 130, 58), (70, 1810, 110, 50)]):
        dr.ellipse([lx - rx, ly - ry + sway * (i - 1), lx + rx, ly + ry + sway * (i - 1)],
                   fill=(38, 84, 74, 255), outline=(24, 58, 52, 255), width=3)
    return img
