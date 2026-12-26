"""ep-002 battle scene renderer: storm rooftop arena + effects.

Layered 2.5D perspective (same projector doctrine as ep-001), plus the
action-effects stack: afterimage ghosts on dashes, speed lines, orb
volleys with deflect bursts, a star-shield dome, a ground wave, slash
crescents, cracks, rain, authored lightning flashes and the finale
shockwave.  Every effect position is an analytic function of the frame
(EVENTS shared with audio), so the whole shot stays deterministic.
"""
from __future__ import annotations
import math, random
import numpy as np
from PIL import Image, ImageDraw
import timeline as tl
import battle_timeline as bt
import battle_character as bc
import character as ch
from renderer import GLOW  # radial glow sprite

W, H = tl.W, tl.H
GY = tl.GROUND_Y
INK = ch.INK
_rng = random.Random(777)

BUILDINGS = []
_x = -250
while _x < 3700:
    _bw = _rng.randint(100, 230)
    BUILDINGS.append((_x, _bw, _rng.randint(170, 540), _rng.choice(
        [(52, 58, 84), (60, 66, 96), (46, 52, 76)])))
    _x += _bw + _rng.randint(6, 40)
WINDOWS = []
for (bx, bw, bh, _c) in BUILDINGS:
    for _ in range(bw * bh // 3200):
        WINDOWS.append((bx + _rng.randint(8, bw - 8), 1210 - bh + _rng.randint(10, bh - 12)))
HILLS = [(-300 + i * 150, 1175 - (48 * math.sin(i * 0.8) + 30 * math.sin(i * 2.1 + 1))) for i in range(28)]
CLOUDS = [(_rng.randint(-100, 3500), _rng.randint(120, 420),
           [(_rng.randint(-180, 180), _rng.randint(-26, 26), _rng.randint(70, 170)) for _ in range(5)])
          for _ in range(9)]
PUDDLES = [(px + _rng.randint(-50, 50), _rng.randint(-120, 220), _rng.randint(100, 190), _rng.randint(40, 80))
           for px in (300, 720, 1150, 1600, 2050, 2500, 2950, 3300)]
RAIN = []
for i in range(180):
    r = random.Random(1000 + i)
    RAIN.append((r.uniform(0, W + 200), r.uniform(0, H + 100), r.uniform(26, 44), r.uniform(16, 34), r.uniform(90, 200)))
LEAVES = [(_rng.randint(0, 3400), _rng.randint(650, 1250), _rng.randint(0, 360)) for _ in range(10)]
CRACK_SEEDS = {72: (2180, 101), 512: (1800, 202)}


def _sky():
    top = np.array([38, 48, 74]); mid = np.array([72, 90, 118]); low = np.array([122, 126, 138])
    img = np.zeros((H, W, 3), np.uint8)
    for i in range(H):
        t = i / H
        if t < 0.5:
            c = top * (1 - t / 0.5) + mid * (t / 0.5)
        else:
            c = mid * (1 - (t - 0.5) / 0.5) + low * ((t - 0.5) / 0.5)
        img[i, :, :] = c
    return Image.fromarray(img, "RGB")


SKY = _sky()


def proj(cam, x, y, z):
    (cx, cy, dist) = cam
    sc = tl.FOCAL / (dist + z)
    return (W / 2 + (x - cx) * sc, H / 2 + (y - cy) * sc)


def scale_at(cam, z):
    return tl.FOCAL / (cam[2] + z)


def poly3(dr, cam, pts3, fill, outline=None, width=3):
    dr.polygon([proj(cam, x, y, z) for (x, y, z) in pts3], fill=fill, outline=outline,
               width=width if outline else 1)


def line3(dr, cam, pts3, fill, width=4):
    dr.line([proj(cam, x, y, z) for (x, y, z) in pts3], fill=fill, width=width, joint="curve")


def ground_pts(cam, cx, cz, rx, rz, n=22):
    return [proj(cam, cx + rx * math.cos(2 * math.pi * i / n), GY, cz + rz * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def burst(dr, cam, f, ev_frame, ox, oy, palette, count=14, speed=4.2, life=16, size=5.0):
    t = f - ev_frame
    if t < 0 or t > life:
        return
    rr = random.Random(ev_frame * 31 + 7)
    fade = 1 - t / life
    for i in range(count):
        th = rr.uniform(0, 2 * math.pi); sp = rr.uniform(0.35, 1.0) * speed
        dist = sp * t * (1 - t / (life * 1.6)) * 2.2
        px = ox + math.cos(th) * dist
        py = oy + math.sin(th) * dist * 0.75 + 0.03 * t * t
        qx, qy = proj(cam, px, py, 0)
        s = max(1.2, size * fade) * scale_at(cam, 0)
        col = palette[i % len(palette)]
        dr.ellipse([qx - s, qy - s * 0.7, qx + s, qy + s * 0.7], fill=col)
        if t < 6:  # streak back toward origin
            dr.line([(qx, qy), (proj(cam, ox + math.cos(th) * dist * 0.55,
                                      oy + math.sin(th) * dist * 0.41, 0)[0],
                               proj(cam, ox + math.cos(th) * dist * 0.55,
                                      oy + math.sin(th) * dist * 0.41, 0)[1])],
                    fill=col, width=max(1, int(2.5 * scale_at(cam, 0))))


def slash_arc(dr, cam, f, ev_frame, ox, oy, angle0, sweep, color, R=170):
    t = f - ev_frame
    if t < 0 or t > 13:
        return
    p = t / 13.0
    a0 = angle0 + sweep * p
    a1 = a0 + sweep * 0.55
    fade = int(230 * (1 - p))
    pts_o, pts_i = [], []
    for k in range(9):
        a = math.radians(a0 + (a1 - a0) * k / 8)
        pts_o.append(proj(cam, ox + R * math.cos(a), oy + R * math.sin(a), 0))
        pts_i.append(proj(cam, ox + (R * 0.62) * math.cos(a), oy + (R * 0.62) * math.sin(a), 0))
    dr.polygon(pts_o + pts_i[::-1], fill=color[:3] + (fade,))


def tint_ghost(sprite, color, amax):
    arr = np.asarray(sprite).astype(np.float32)
    a = arr[..., 3]
    out = np.zeros_like(arr)
    out[..., 0], out[..., 1], out[..., 2] = color
    out[..., 3] = a * (amax / 255.0)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def paste_fighter(img, st, kind, cam, ghost_of=None):
    """Draw (or ghost) a fighter sprite at its projected ground point."""
    if ghost_of is not None:
        st = ghost_of
    sprite, anchor, dw, dh = bc.draw_figher(st, kind)
    if st["facing"] < 0:
        sprite = sprite.transpose(Image.FLIP_LEFT_RIGHT)
        anchor = (sprite.width - anchor[0], anchor[1])
    sc0 = scale_at(cam, 0)
    nw = max(2, int(sprite.width * sc0 / bc.SS)); nh = max(2, int(sprite.height * sc0 / bc.SS))
    sprite_r = sprite.resize((nw, nh), Image.LANCZOS)
    if ghost_of is not None:
        sprite_r = tint_ghost(sprite_r, (70, 130, 175) if kind == "warden" else (190, 145, 70),
                              72 if ghost_of["frame"] >= st["frame"] - 3 else 34)
    gx, gy = proj(cam, st["root_x"], GY, 0)
    ax, ay = anchor[0] * sc0 / bc.SS, anchor[1] * sc0 / bc.SS
    img.paste(sprite_r, (int(gx - ax), int(gy - ay)), sprite_r)


def draw_star(dr, cam, f, main_img):
    sx, sy = bt.star_pos(f)
    charge = bt.star_charge(f)
    # ribbon trail from the star's own history
    for k, col, wd in ((1, (255, 107, 87, 255), 9), (2, (42, 161, 152, 255), 7)):
        pts = [proj(cam, bt.star_pos(max(0, f - j * 4 - k * 3))[0] - 6,
                    bt.star_pos(max(0, f - j * 4 - k * 3))[1] + 34 + j * 3, 0) for j in range(7)]
        dr.line(pts, fill=col, width=wd, joint="curve")
    # glow
    burst_g = 1.6 * math.exp(-max(0, f - 512) / 26.0) if f >= 512 else 0.0
    gs = int(280 * (0.7 + 0.22 * charge + burst_g) * scale_at(cam, 0))
    if gs > 8:
        g = GLOW.resize((gs, gs), Image.LANCZOS)
        gx, gy = proj(cam, sx, sy, 0)
        main_img.paste(g, (int(gx - gs / 2), int(gy - gs / 2)), g)
    ang = -90 + (f - 468) * 13.0 if 468 <= f <= 512 else -90 + 14 * math.sin(f * 0.03)
    if f > 512:
        ang = -90 + 20 * math.exp(-(f - 512) / 30.0) * math.sin((f - 512) * 0.2)
    R = 52 * (0.85 + 0.16 * charge)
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
    lx, ly = proj(cam, sx, sy - 58 * (R / 52), 0)
    dr.ellipse([lx - 11 * scale_at(cam, 0), ly - 13 * scale_at(cam, 0),
                lx + 11 * scale_at(cam, 0), ly + 13 * scale_at(cam, 0)],
               outline=(224, 84, 66, 255), width=5)


def draw_orbs(dr, cam, f, main_img):
    for (launch, hit, target) in bt.ORBS:
        if not (launch <= f <= hit):
            continue
        t = (f - launch) / max(1, hit - launch)
        sx, sy = bt.star_pos(launch)
        px = sx + (target[0] - sx) * t
        py = sy + (target[1] - sy) * t - 26 * math.sin(math.pi * t)
        # trail
        for k in range(1, 5):
            tt = max(0.0, t - k * 0.09)
            tx = sx + (target[0] - sx) * tt; ty = sy + (target[1] - sy) * tt - 26 * math.sin(math.pi * tt)
            qx, qy = proj(cam, tx, ty, 0)
            s = max(2.0, 9 - k * 1.8) * scale_at(cam, 0)
            dr.ellipse([qx - s, qy - s, qx + s, qy + s], fill=(255, 200, 110, 200))
        qx, qy = proj(cam, px, py, 0)
        gs = int(90 * scale_at(cam, 0))
        g = GLOW.resize((gs, gs), Image.LANCZOS)
        main_img.paste(g, (int(qx - gs / 2), int(qy - gs / 2)), g)
        s = 13 * scale_at(cam, 0)
        dr.ellipse([qx - s, qy - s, qx + s, qy + s], fill=(255, 238, 190, 255), outline=(200, 120, 40, 255), width=3)


def draw_shield(img, cam, f, hero_st):
    if not (408 <= f <= 468):
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hx, hy = hero_st["hand_near_world"]
    cx, cyy = hx + 35, hy - 25
    grow = tl.ramp(f, 408, 424)
    R = (60 + grow * 155) * (1 + 0.03 * math.sin(f * 0.5))
    qx, qy = proj(cam, cx, cyy, 0)
    rs = R * scale_at(cam, 0)
    # dome fill (translucent) + rim
    dr.ellipse([qx - rs, qy - rs * 0.92, qx + rs * 1.25, qy + rs * 0.92], fill=(120, 210, 255, 30))
    dr.arc([qx - rs, qy - rs * 0.92, qx + rs * 1.25, qy + rs * 0.92], start=-115, end=115,
           fill=(170, 235, 255, 200), width=max(3, int(5 * scale_at(cam, 0))))
    # impact ripple after the ground wave hits
    if f >= bt.SHIELD_HIT:
        t = f - bt.SHIELD_HIT
        rr = rs * (0.55 + t * 0.045)
        if t < 22:
            dr.ellipse([qx + rs * 0.25 - rr * 0.4, qy - rr * 0.5, qx + rs * 0.25 + rr * 0.4, qy + rr * 0.5],
                       outline=(220, 248, 255, max(0, int(220 - t * 10))), width=4)
    # cracks as the dome fails (f450+)
    if f >= 450:
        rrng = random.Random(42)
        a = min(1.0, (f - 450) / 14.0)
        for i in range(6):
            ang = rrng.uniform(-1.2, 1.2)
            x1 = cx + 150 * math.sin(ang) + 60; y1 = cyy - 150 * math.cos(ang) * 0.8
            x2 = cx + 230 * math.sin(ang * 1.4) + 90; y2 = cyy - 210 * math.cos(ang * 1.4) * 0.8
            p1 = proj(cam, x1, y1, 0); p2 = proj(cam, x2, y2, 0)
            dr.line([p1, p2], fill=(235, 250, 255, int(200 * a)), width=3)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_wave(dr, cam, f):
    if not (404 <= f <= 440):
        return
    t = (f - 404) / 36.0
    wx = 1590 + (1365 - 1590) * t
    hgt = 170 + 170 * math.sin(math.pi * min(1, t * 1.15)) + 10 * math.sin(f * 0.9)
    pts_top = []
    for k in range(7):
        px = wx + (k - 3) * 34
        py = GY - hgt * (1 - abs(k - 3) / 3.4) - 14 * math.sin(f * 0.7 + k * 1.7)
        pts_top.append(proj(cam, px, py, 0))
    pts = pts_top + [proj(cam, wx + 130, GY, 0), proj(cam, wx - 130, GY, 0)]
    dr.polygon(pts, fill=(150, 220, 255, 235), outline=(70, 140, 210, 255), width=3)
    for (fx, fy) in pts_top[1:-1]:
        s = scale_at(cam, 0)
        dr.ellipse([fx - 20 * s, fy - 12 * s, fx + 20 * s, fy + 12 * s], fill=(225, 246, 255, 220))
    burst(dr, cam, f, 404 + int(t * 30), wx, GY - 40, [(200, 240, 255, 255), (140, 210, 255, 255)],
          count=4, speed=2.0, life=8, size=4)


def draw_cracks(dr, cam, f, ox, seed_key, start, life=170, color=(120, 220, 255)):
    t = f - start
    if t < 0 or t > life:
        return
    rr = random.Random(seed_key)
    alpha = int(200 * max(0.25, 1 - t / life))
    for b in range(6):
        ang = rr.uniform(-2.6, -0.5) if b % 2 else rr.uniform(0.5, 2.6)
        ln = rr.uniform(120, 380)
        px, pz = ox, 0
        pts = [proj(cam, px, GY, pz)]
        for s in range(4):
            px += math.cos(ang + rr.uniform(-0.4, 0.4)) * ln / 4
            pz += math.sin(ang + rr.uniform(-0.3, 0.3)) * ln / 4 * 0.5
            pts.append(proj(cam, px, GY, pz))
        dr.line(pts, fill=color + (alpha,), width=3)


def render_frame(f):
    (cx, cy), dist = bt.camera_at(f)
    cam = (cx, cy, dist)
    img = SKY.copy()
    dr = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    hero = bt.hero_state(f)
    ward = bt.warden_state(f)
    flash = bt.lightning_flash(f)
    rain_i = bt.rain_intensity(f)
    gust = tl.gust_envelope(f)

    # storm clouds (drifting dark masses)
    for ci, (wx, wy, blobs) in enumerate(CLOUDS):
        dx = ((f * (2 + ci % 3)) % 700) - 350
        for (ox, oy, r) in blobs:
            ex, ey = proj(cam, wx + ox + dx, wy + oy, 2400)
            s = scale_at(cam, 2400)
            dr.ellipse([ex - r * s, ey - r * 0.42 * s, ex + r * s, ey + r * 0.30 * s], fill=(58, 66, 88, 255))
            dr.ellipse([ex - r * 0.72 * s, ey - r * 0.58 * s, ex + r * 0.72 * s, ey + r * 0.08 * s], fill=(70, 78, 102, 255))
    # lightning bolts on flash frames
    for lf in bt.LIGHTNING:
        if lf <= f <= lf + 2:
            rr = random.Random(lf)
            bx = rr.uniform(cx - 500, cx + 900); by = rr.uniform(180, 320)
            pts = [(bx, by, 2300)]
            x, y = bx, by
            for s2 in range(6):
                x += rr.uniform(-90, 130); y += rr.uniform(90, 150)
                pts.append((x, y, 2300))
            line3(dr, cam, pts, (230, 245, 255, 255), width=7)
            line3(dr, cam, pts, (255, 255, 255, 255), width=3)
            bx2 = bx + rr.uniform(-200, 200)
            pts2 = [(bx, by + 240, 2300), (bx2, by + 380, 2300), (bx2 + rr.uniform(-80, 80), by + 480, 2300)]
            # branch only when bolt is on-screen-ish
            line3(dr, cam, pts2, (220, 240, 255, 220), width=4)
    # far city + hills
    for (bx, bw, bh, col) in BUILDINGS:
        x0, y0 = proj(cam, bx, 1210 - bh, 1500); x1, y1 = proj(cam, bx + bw, 1210, 1500)
        if x1 < -60 or x0 > W + 60:
            continue
        dr.rectangle([x0, y0, x1, y1], fill=col + (255,))
    for (wx, wy) in WINDOWS:
        qx, qy = proj(cam, wx, wy, 1500)
        if -10 < qx < W + 10 and -10 < qy < H + 10:
            s = scale_at(cam, 1500)
            dr.rectangle([qx, qy, qx + 4 * s, qy + 6 * s], fill=(255, 196, 110, 110))
    hpts = [proj(cam, x, y, 950) for (x, y) in HILLS] + [proj(cam, 3900, GY, 950), proj(cam, -400, GY, 950)]
    dr.polygon(hpts, fill=(64, 84, 92, 255))
    # parapet
    poly3(dr, cam, [(-300, GY, 330), (3650, GY, 330), (3650, 1245, 330), (-300, 1245, 330)],
          (128, 96, 84, 255), outline=(76, 56, 52, 255), width=3)
    poly3(dr, cam, [(-300, 1245, 330), (3650, 1245, 330), (3650, 1272, 330), (-300, 1272, 330)], (156, 120, 104, 255))
    # torn banners on poles (arena framing)
    for (px, pcol) in ((620, (150, 62, 66, 255)), (2750, (52, 92, 130, 255))):
        line3(dr, cam, [(px, GY, 120), (px, 830, 120)], (54, 48, 66, 255), width=6)
        wob = math.sin(f * 0.14 + px) * (10 + 26 * gust)
        banner = [(px, 850, 120), (px + 150, 858 + wob * 0.3, 120),
                  (px + 128 + wob, 1030, 120), (px + 60, 990 + wob * 0.5, 120), (px + 6, 1040, 120)]
        poly3(dr, cam, banner, pcol, outline=(40, 36, 52, 255), width=3)
    # ground (wet dark tiles, camera-near front clip)
    zf = -dist + 170
    poly3(dr, cam, [(-350, GY, 380), (3700, GY, 380), (3700, GY, zf), (-350, GY, zf)], (84, 72, 84, 255))
    bounds = [zf]; v = zf + 160
    while v < 380:
        bounds.append(v); v += 160
    bounds.append(380)
    for i in range(len(bounds) - 1):
        za, zb = bounds[i], bounds[i + 1]
        c = (74, 64, 76, 255) if i % 2 == 0 else (94, 82, 94, 255)
        poly3(dr, cam, [(-350, GY, zb), (3700, GY, zb), (3700, GY, za), (-350, GY, za)], c)
        line3(dr, cam, [(-350, GY, za), (3700, GY, za)], (56, 48, 60, 255), width=3)
    for gx in range(-180, 3601, 180):
        line3(dr, cam, [(gx, GY, 380), (gx, GY, zf)], (56, 48, 60, 255), width=3)
    # puddles with energy reflections
    for (px, pz, rx, rz) in PUDDLES:
        dr.polygon(ground_pts(cam, px, pz, rx, rz), fill=(104, 124, 140, 255), outline=(60, 58, 72, 255), width=2)
        dr.polygon(ground_pts(cam, px - rx * 0.15, pz, rx * 0.5, rz * 0.45), fill=(128, 152, 166, 255))
    # glowing cracks (warden landing + finale slide)
    draw_cracks(dr, cam, f, 1880, 101, 72, life=200)
    draw_cracks(dr, cam, f, 1820, 202, 512, life=90, color=(255, 214, 130))
    # contact shadows
    for st in (hero, ward):
        sc = st["props"]["scale"]
        rx = max(60.0, (185 - st["air"] * 0.4)) * sc
        od.polygon(ground_pts(cam, st["root_x"], 0, rx, 54 * sc),
                   fill=(20, 18, 34, int(max(30, 115 - st["air"] * 0.3))))
    draw_wave(dr, cam, f)
    # ghosts on fast dashes (sampled history sprites)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    for st, kind, fn in ((ward, "warden", bt.warden_state), (hero, "hero", bt.hero_state)):
        if bt.speed_of(fn, f) > 11:
            for k in (3, 6):
                past = fn(max(0, f - k))
                paste_fighter(img, st, kind, cam, ghost_of=past)
    # fighters (warden first, hero front)
    paste_fighter(img, ward, "warden", cam)
    paste_fighter(img, hero, "hero", cam)
    dr = ImageDraw.Draw(img)
    # star + orbs (front layer)
    draw_star(dr, cam, f, img)
    draw_orbs(dr, cam, f, img)
    dr = ImageDraw.Draw(img)
    img = draw_shield(img, cam, f, hero)
    dr = ImageDraw.Draw(img)
    # slash crescents + impact bursts
    slash_arc(dr, cam, f, 185, 1320, 900, -150, 190, (170, 230, 255))
    slash_arc(dr, cam, f, 405, 1610, 930, -205, 175, (170, 230, 255))
    clash = (1680, 790)
    burst(dr, cam, f, 248, 1470, 880, [(255, 220, 140, 255), (255, 255, 255, 255)], count=16, speed=4.4, life=15)
    burst(dr, cam, f, 268, 1485, 875, [(255, 220, 140, 255), (255, 255, 255, 255)], count=16, speed=4.4, life=15)
    burst(dr, cam, f, 288, 1520, 890, [(255, 200, 110, 255), (255, 255, 255, 255)], count=22, speed=5.2, life=18)
    burst(dr, cam, f, 318, 1460, 915, [(255, 230, 160, 255), (255, 255, 255, 255), (170, 230, 255, 255)], count=16, speed=4.6, life=14)
    burst(dr, cam, f, 330, 1360, 895, [(255, 230, 160, 255), (255, 255, 255, 255)], count=14, speed=4.2, life=14)
    burst(dr, cam, f, 438, 1345, 1030, [(170, 230, 255, 255), (255, 255, 255, 255)], count=20, speed=4.0, life=16)
    burst(dr, cam, f, 512, clash[0], clash[1], [(255, 240, 200, 255), (255, 255, 255, 255), (170, 230, 255, 255)],
          count=42, speed=7.5, life=22, size=6.5)
    # finale shockwave ring
    if 512 <= f <= 552:
        t = f - 512
        qx, qy = proj(cam, clash[0], clash[1], 0)
        rr = (20 + t * 16) * scale_at(cam, 0)
        alpha = max(0, int(230 - t * 5))
        dr.ellipse([qx - rr, qy - rr * 0.62, qx + rr, qy + rr * 0.62], outline=(255, 240, 200, alpha), width=max(3, int(9 * scale_at(cam, 0))))
        if t > 5:
            rr2 = (t - 5) * 13 * scale_at(cam, 0)
            dr.ellipse([qx - rr2, qy - rr2 * 0.62, qx + rr2, qy + rr2 * 0.62], outline=(170, 230, 255, max(0, alpha - 60)), width=5)
    # white flash at clash (intentional 3-frame accent)
    if 512 <= f <= 513:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rectangle([0, 0, W, H], fill=(255, 252, 240, 135))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        dr = ImageDraw.Draw(img)
    # speed lines during dashes
    for (w0, w1, direction) in ((165, 200, -1), (300, 330, 1), (468, 514, 1)):
        if w0 <= f <= w1:
            rr = random.Random(555 + w0)
            for i in range(22):
                y = rr.uniform(500, 1350)
                x = (rr.uniform(-200, W) - (f - w0) * 26 * (-direction)) % (W + 400) - 200
                ln = rr.uniform(60, 180)
                a = int(rr.uniform(60, 150))
                dr.line([(x, y), (x - direction * ln, y)], fill=(230, 245, 255, a), width=3)
    # lightning flash wash over the whole scene
    if flash > 0.02:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rectangle([0, 0, W, H], fill=(235, 242, 255, int(85 * flash)))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        dr = ImageDraw.Draw(img)
    # rain (screen-space streaks, count driven by intensity)
    n_rain = int(len(RAIN) * rain_i)
    for i in range(n_rain):
        x0, y0, spd, ln, al = RAIN[i]
        y = (y0 + f * spd) % (H + 120) - 60
        x = (x0 + y * 0.32 + f * 6.0) % (W + 240) - 120
        dr.line([(x, y), (x + ln * 0.32, y + ln)], fill=(205, 228, 245, int(al)), width=2)
    # wind-blown leaves
    for i, (lx0, ly0, ph) in enumerate(LEAVES):
        lx = (lx0 + f * (2.0 + gust * 3.0) + 50 * math.sin(f * 0.06 + ph)) % 3600 - 100
        ly = ly0 + 30 * math.sin(f * 0.08 + ph * 2)
        qx, qy = proj(cam, lx, ly, -60)
        s = scale_at(cam, -60) * (0.5 + gust * 0.6)
        dr.ellipse([qx - 9 * s, qy - 5 * s, qx + 9 * s, qy + 5 * s],
                   fill=(150, 110, 60, 180), outline=(90, 64, 36, 180), width=1)
    # dawn sun shaft breaking through at the end
    if f >= 540:
        a = min(1.0, (f - 540) / 45.0)
        gs = int(720 * scale_at(cam, 600))
        sun = GLOW.resize((gs, gs), Image.LANCZOS)
        arr = np.asarray(sun).astype(np.float32)
        arr[..., 3] *= 0.38 * a
        img.paste(Image.fromarray(arr.astype(np.uint8), "RGBA"),
                  (int(W * 0.70 - gs / 2), int(H * 0.04 - gs / 2)),
                  Image.fromarray(arr.astype(np.uint8), "RGBA"))
    return img
