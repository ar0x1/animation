#!/usr/bin/env python3
"""Flat-2D version of ep-001 "The Paper Crane Runaway".

Same 600-frame master clock, shots and beats as the 2.5D version (so the
existing procedural soundtrack stays in sync), but drawn as a classic
side-view cel cartoon: flat outlined shapes, parallax layers, screen-space
posing. Pillow is the raster backend; all animation is authored code.

Design space is 540x960; frames are supersampled (ss) and downscaled.
"""
import argparse
import math
import os
import random
import time

from PIL import Image, ImageDraw, ImageFont

DW, DH = 540, 960

# ---------------------------------------------------------------- palette
INK = (59, 42, 51)
SKIN = (185, 122, 86); SKIN_SH = (164, 102, 69); BLUSH = (216, 134, 102)
HAIR = (51, 38, 63); HAIR_SH = (36, 26, 46); HAIR_HI = (84, 62, 102)
CREAM = (243, 230, 207); CREAM_SH = (220, 196, 160)
SAGE = (127, 169, 140); SAGE_SH = (100, 137, 113)
MUST = (227, 169, 60); MUST_SH = (196, 138, 38)
CORAL = (228, 101, 79); CORAL_SH = (190, 74, 58)
MINT = (143, 216, 192)
CRANE_W = (251, 247, 238); CRANE_SH = (226, 228, 218); CRANE_FAR = (203, 211, 199)
CRANE_LINE = (143, 168, 170); TEAL = (87, 184, 165); BEAK = (224, 138, 60)
WOOD = (138, 90, 51); WOOD_SH = (105, 66, 36)
TERRA = (201, 111, 74); TERRA_SH = (166, 84, 54); TERRA_RIM = (216, 131, 95); SOIL = (74, 50, 38)
LEAF = (94, 158, 82); LEAF_D = (66, 122, 58); LEAF_L = (128, 190, 108); STEM = (76, 134, 68)
PETAL1 = (246, 162, 30); PETAL2 = (249, 184, 59); SEED_C = (110, 69, 37); SEED_D = (80, 48, 24)
PUDDLE = (160, 192, 220); PUDDLE_L = (198, 222, 240); PUDDLE_ED = (128, 168, 202)
RAIL = (47, 79, 74)


# ---------------------------------------------------------------- math utils
def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def seg(f, a, b):
    return clamp((f - a) / float(b - a), 0.0, 1.0)


def ease_io(t):
    return smooth(t)


def track(f, keys, mode='io'):
    if f <= keys[0][0]:
        return keys[0][1]
    if f >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        f0, v0 = keys[i]
        f1, v1 = keys[i + 1]
        if f0 <= f <= f1:
            t = (f - f0) / float(f1 - f0) if f1 > f0 else 0.0
            if mode == 'io':
                t = smooth(t)
            return lerp(v0, v1, t)
    return keys[-1][1]


def pulse(f, c, w=5):
    v = clamp(1 - abs(f - c) / float(w), 0.0, 1.0)
    return smooth(v)


def dir_deg(a):
    r = math.radians(a)
    return (math.sin(r), math.cos(r))


def rot2(v, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def ik2(s, t, l1, l2, sign):
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = math.hypot(dx, dy)
    if d < 1e-6:
        dx, dy, d = 1.0, 0.0, 1.0
    d = clamp(d, 0.001, l1 + l2 - 0.001)
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    mx, my = s[0] + ux * a, s[1] + uy * a
    return (mx + sign * (-uy) * h, my + sign * ux * h)


def hash01(i, salt):
    x = math.sin(i * 127.1 + salt * 311.7) * 43758.5453
    return x - math.floor(x)


def mixc(c1, c2, t):
    return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(3))


_FONT_CACHE = {}


def get_font(kind, size):
    size = max(6, int(size))
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    cands = {
        'bold': ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                 '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'],
        'italic': ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',
                   '/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'],
        'reg': ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'],
    }[kind]
    fnt = None
    for p in cands:
        if os.path.exists(p):
            fnt = ImageFont.truetype(p, size)
            break
    if fnt is None:
        try:
            fnt = ImageFont.load_default(size=size)
        except TypeError:
            fnt = ImageFont.load_default()
    _FONT_CACHE[key] = fnt
    return fnt


# ---------------------------------------------------------------- draw ctx
class Ctx:
    def __init__(self, img, buf_w):
        self.img = img
        self.dr = ImageDraw.Draw(img)
        self.k = buf_w / DW
        self.s = 1.0
        self.fx, self.fy = DW / 2, DH / 2
        self.px, self.py = 0.0, 0.0

    def set_cam(self, s, fx, fy, px=0.0, py=0.0):
        self.s, self.fx, self.fy, self.px, self.py = s, fx, fy, px, py

    def P(self, x, y):
        X = (x - self.fx) * self.s + self.fx + self.px
        Y = (y - self.fy) * self.s + self.fy + self.py
        return (X * self.k, Y * self.k)

    def W(self, w):
        return max(1, int(round(w * self.k * self.s)))

    def poly(self, pts, fill=None, outline=None, ow=2.0):
        sp = [self.P(p[0], p[1]) for p in pts]
        self.dr.polygon(sp, fill=fill, outline=outline,
                        width=self.W(ow) if outline else 1)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, ow=2.0):
        a = self.P(cx - rx, cy - ry)
        b = self.P(cx + rx, cy + ry)
        self.dr.ellipse([a[0], a[1], b[0], b[1]], fill=fill, outline=outline,
                        width=self.W(ow) if outline else 1)

    def ellipse_rot(self, cx, cy, rx, ry, deg, fill=None, outline=None, ow=2.0, n=26):
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            p = (math.cos(t) * rx, math.sin(t) * ry)
            p = rot2(p, deg)
            pts.append((cx + p[0], cy + p[1]))
        self.poly(pts, fill, outline, ow)

    def circle(self, cx, cy, r, fill=None, outline=None, ow=2.0):
        self.ellipse(cx, cy, r, r, fill, outline, ow)

    def line(self, pts, fill, w=2.0, caps=True):
        sp = [self.P(p[0], p[1]) for p in pts]
        if len(sp) >= 2:
            self.dr.line(sp, fill=fill, width=self.W(w), joint='curve')
        if caps and sp:
            r = w / 2
            for p in (pts[0], pts[-1]):
                self.ellipse(p[0], p[1], r, r, fill=fill)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, ow=2.0):
        a = self.P(x0, y0)
        b = self.P(x1, y1)
        self.dr.rectangle([a[0], a[1], b[0], b[1]], fill=fill, outline=outline,
                          width=self.W(ow) if outline else 1)

    def limb(self, a, b, w0, w1, fill, outline=INK, ow=1.8, joint_caps=True):
        d = sub(b, a)
        L = math.hypot(*d) or 1e-6
        px, py = -d[1] / L, d[0] / L
        pts = [(a[0] + px * w0 / 2, a[1] + py * w0 / 2),
               (b[0] + px * w1 / 2, b[1] + py * w1 / 2),
               (b[0] - px * w1 / 2, b[1] - py * w1 / 2),
               (a[0] - px * w0 / 2, a[1] - py * w0 / 2)]
        self.poly(pts, fill, outline, ow)
        if joint_caps:
            self.circle(a[0], a[1], w0 / 2 * 0.98, fill=fill)
            self.circle(b[0], b[1], w1 / 2 * 0.98, fill=fill)

    def text_w(self, txt, fnt):
        return self.dr.textlength(txt, font=fnt) / (self.k * self.s)


def leaf_pts(cx, cy, length, wid, ang_deg):
    pts = []
    n = 12
    for i in range(n + 1):
        t = i / n
        w = math.sin(t * math.pi) * wid * (1 - 0.35 * t)
        pts.append((t * length, -w))
    for i in range(n, -1, -1):
        t = i / n
        w = math.sin(t * math.pi) * wid * (1 - 0.35 * t)
        pts.append((t * length, w))
    out = []
    for p in pts:
        q = rot2(p, ang_deg)
        out.append((cx + q[0], cy + q[1]))
    return out


def star4(ctx, cx, cy, r, rot=0.0, fill=(255, 244, 200)):
    pts = []
    for i in range(8):
        ang = rot + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.34
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    ctx.poly(pts, fill=fill)


# ---------------------------------------------------------------- sky / city
SKY_STOPS = [(-30, (250, 222, 178)), (60, (243, 205, 158)), (150, (214, 204, 172)),
             (260, (170, 198, 204)), (400, (128, 178, 212)), (560, (104, 162, 210)),
             (760, (88, 148, 204)), (1000, (76, 138, 200))]


def sky_color(y):
    for i in range(len(SKY_STOPS) - 1):
        y0, c0 = SKY_STOPS[i]
        y1, c1 = SKY_STOPS[i + 1]
        if y0 <= y <= y1:
            return mixc(c0, c1, (y - y0) / float(y1 - y0))
    return SKY_STOPS[-1][1]


def draw_sky(ctx, sun_xy=(452, 118)):
    for i in range(48):
        y0 = -40 + i * (DH + 120) / 48
        y1 = -40 + (i + 1) * (DH + 120) / 48
        ctx.rect(-260, y0, DW + 260, y1 + 1, fill=sky_color((y0 + y1) / 2))
    sx, sy = sun_xy
    for r, c in [(46, (255, 236, 176)), (30, (255, 240, 192))]:
        ctx.circle(sx, sy, r, fill=c)
    ctx.circle(sx, sy, 17, fill=(255, 246, 204))


def draw_clouds(ctx, scroll_px):
    clouds = [(60, 105, 1.0), (300, 66, 0.7), (470, 150, 0.85), (180, 210, 0.55), (540, 60, 0.65)]
    for (bx, by, sc) in clouds:
        x = ((bx - scroll_px * 0.6 * sc + 160) % (DW + 360)) - 180
        y = by
        for (dx, dy, r) in [(-34, 4, 17), (-8, -6, 24), (22, -2, 19), (40, 6, 13)]:
            ctx.ellipse(x + dx * sc, y + dy * sc, r * sc * 1.5, r * sc, fill=(248, 246, 240))
        ctx.ellipse(x - 4 * sc, y + 7 * sc, 42 * sc, 10 * sc, fill=(232, 236, 240))


def draw_city(ctx, scroll_px, base_y, hmax, color, seed, windows=False):
    pitch = 150.0
    i0 = int(math.floor((scroll_px - 340) / pitch))
    i1 = int(math.ceil((scroll_px + DW + 120) / pitch))
    for i in range(i0, i1 + 1):
        off = hash01(i, seed) * 46
        w = 104 + hash01(i, seed + 7) * 52
        h = hmax * (0.34 + 0.66 * hash01(i, seed + 13))
        x = i * pitch + off - scroll_px
        y0 = base_y - h
        ctx.rect(x, y0, x + w, base_y + 4, fill=color)
        ctx.rect(x + w * 0.06, y0, x + w * 0.14, base_y + 4, fill=mixc(color, (0, 0, 0), 0.10))
        if windows:
            cols = max(2, int(w // 22))
            rows = max(2, int(h // 30))
            for cx_i in range(cols):
                for ry_i in range(rows):
                    if hash01(i * 31 + cx_i * 7 + ry_i * 3, seed + 21) > 0.72:
                        wx = x + 9 + cx_i * (w - 18) / max(1, cols - 1)
                        wy = y0 + 10 + ry_i * (h - 18) / max(1, rows - 1)
                        ctx.rect(wx - 3, wy - 4, wx + 3, wy + 4, fill=(255, 226, 150))
        if i % 9 == 4 and h > hmax * 0.55:
            ctx.rect(x + w * 0.38, y0 - 26, x + w * 0.62, y0, fill=color)
            ctx.rect(x + w * 0.40, y0 - 34, x + w * 0.60, y0 - 26, fill=color)


def draw_parapet(ctx, y_top, y_bot, scroll_px, rail_h=52):
    wall = (198, 150, 112)
    ctx.rect(-80, y_top, DW + 80, y_bot, fill=wall, outline=INK, ow=1.6)
    ctx.rect(-80, y_top, DW + 80, y_top + 13, fill=(222, 184, 144))
    ctx.line([(-80, y_top + 2), (DW + 80, y_top + 2)], INK, 1.8, caps=False)
    for r_i, yy in enumerate(range(int(y_top + 36), int(y_bot) - 6, 30)):
        ctx.line([(-80, yy), (DW + 80, yy)], mixc(wall, (90, 60, 40), 0.35), 1.6, caps=False)
        off = (scroll_px + (r_i % 2) * 22) % 44
        x = -off - 44
        while x < DW + 60:
            ctx.line([(x, yy), (x, min(yy + 30, y_bot))], mixc(wall, (90, 60, 40), 0.35), 1.6, caps=False)
            x += 44
    # railing
    ry0 = y_top - rail_h
    ctx.rect(-80, ry0, DW + 80, ry0 + 10, fill=RAIL, outline=INK, ow=1.6)
    ctx.rect(-80, ry0 + rail_h - 6, DW + 80, ry0 + rail_h, fill=RAIL)
    off = scroll_px % 56
    x = 28 - off
    while x < DW + 60:
        ctx.rect(x - 4, ry0 + 8, x + 4, ry0 + rail_h - 4, fill=RAIL)
        x += 56


def draw_floor(ctx, horizon, scroll_px, row_shades=((216, 195, 162), (204, 182, 150))):
    vx = DW / 2
    ctx.rect(-80, horizon, DW + 80, DH + 60, fill=row_shades[0])
    rows = 7
    tile_b = 148.0
    off = scroll_px % tile_b
    ys = []
    for r in range(rows + 1):
        t = r / rows
        ys.append(horizon + (DH + 40 - horizon) * (t ** 1.45))
    for r in range(rows):
        y0, y1 = ys[r], ys[r + 1]
        t0 = (y0 - horizon) / (DH + 40 - horizon)
        shrink0 = 0.30 + 0.05 * t0
        shrink1 = 0.30 + 0.05 * ((y1 - horizon) / (DH + 40 - horizon))
        i = int(math.floor((scroll_px - 700) / tile_b))
        while i * tile_b - scroll_px < DW + 320:
            xb0 = i * tile_b - scroll_px + off * 0  # base offset folded below
            xb0 = i * tile_b - (scroll_px % tile_b)
            xb1 = xb0 + tile_b
            xt0 = vx + (xb0 - vx) * shrink0
            xt1 = vx + (xb1 - vx) * shrink0
            xb0b = vx + (xb0 - vx) * shrink1
            xb1b = vx + (xb1 - vx) * shrink1
            col = row_shades[(r + i) % 2]
            ctx.poly([(xt0, y0), (xt1, y0), (xb1b, y1), (xb0b, y1)], fill=col)
            i += 1
    # grout lines
    for r in range(rows + 1):
        ctx.line([(-80, ys[r]), (DW + 80, ys[r])], (138, 116, 96), 2.0, caps=False)
    i = int(math.floor((scroll_px - 700) / tile_b))
    while i * tile_b - scroll_px < DW + 320:
        xb = i * tile_b - (scroll_px % tile_b)
        xt = vx + (xb - vx) * 0.30
        ctx.line([(xt, horizon), (xb, DH + 40)], (138, 116, 96), 2.0, caps=False)
        i += 1


def draw_pot(ctx, x, ytop, w, h, plant=True, plant_scale=1.0, seed=3, shadow=True):
    if shadow:
        ctx.ellipse_rot(x, ytop + h + 6, w * 0.52, h * 0.16, 0, fill=(120, 92, 70))
    # body
    ctx.poly([(x - w * 0.36, ytop + 8), (x + w * 0.36, ytop + 8),
              (x + w * 0.30, ytop + h), (x - w * 0.30, ytop + h)],
             fill=TERRA, outline=INK, ow=1.6)
    ctx.poly([(x - w * 0.36, ytop + 8), (x - w * 0.30, ytop + h), (x - w * 0.10, ytop + h), (x - w * 0.14, ytop + 8)],
             fill=TERRA_SH)
    ctx.rect(x - w * 0.42, ytop - 2, x + w * 0.42, ytop + 12, fill=TERRA_RIM, outline=INK, ow=1.6)
    ctx.ellipse(x, ytop + 2, w * 0.36, h * 0.10, fill=SOIL)
    if plant:
        rng = random.Random(seed)
        for k in range(6):
            ang = -95 + k * 30 + rng.uniform(-8, 8)
            ln = (0.30 + rng.random() * 0.22) * w * plant_scale
            sway = math.sin(hash01(k, seed) * 6.28) * 4
            pts = leaf_pts(x, ytop, ln, ln * 0.22, ang + sway)
            ctx.poly(pts, fill=LEAF_L if k % 2 else LEAF, outline=INK, ow=1.2)
            tip = pts[6]
            ctx.line([(x, ytop - 2), tip], LEAF_D, 1.6, caps=False)


def draw_pergola_post(ctx, x, y0, y1, w=17):
    ctx.rect(x - w / 2, y0, x + w / 2, y1, fill=WOOD, outline=INK, ow=1.6)
    ctx.rect(x + w * 0.12, y0, x + w / 2, y1, fill=WOOD_SH)


def draw_string_lights(ctx, p0, p1, sag, n_bulbs=6, bulb_r=5.0, phase=0.0):
    pts = []
    for i in range(21):
        t = i / 20
        x = lerp(p0[0], p1[0], t)
        y = lerp(p0[1], p1[1], t) + math.sin(t * math.pi) * sag
        pts.append((x, y))
    ctx.line(pts, (52, 44, 40), 2.2, caps=False)
    for k in range(n_bulbs):
        t = (k + 0.5) / n_bulbs
        x = lerp(p0[0], p1[0], t)
        y = lerp(p0[1], p1[1], t) + math.sin(t * math.pi) * sag
        glow = 10 + 1.6 * math.sin(phase + k * 1.7)
        ctx.circle(x, y + 7, glow, fill=(247, 214, 128))
        ctx.circle(x, y + 7, bulb_r + 2.0, fill=(255, 242, 196))
        ctx.rect(x - 2, y, x + 2, y + 4, fill=(70, 56, 44))


# ---------------------------------------------------------------- character
def base_pose():
    return dict(
        x=270.0, y=700.0, U=212.0, lean=0.0,
        head_pitch=0.0, head_tilt=0.0, face=0.6,
        gaze_x=0.0, gaze_y=0.0, eye_open=1.0, happy=0.0,
        brow_lift=0.0, brow_ang=0.0,
        m_smile=0.7, m_o=0.0, m_open=0.0, blush=0.6,
        arm_n=(12.0, 18.0), arm_f=(-10.0, 18.0),
        ik_n=None, ik_f=None, elb_n=1, elb_f=-1,
        leg_n=(0.0, 6.0), leg_f=(0.0, 6.0),
        foot_n=0.0, foot_f=0.0, curl_n=0.3, curl_f=0.3,
        apron_sway=0.0, puff_bounce=0.0, hair_sway=0.0,
    )


def blend_pose(a, b, t):
    out = {}
    for k in a:
        va, vb = a[k], b.get(k, a[k])
        if isinstance(va, tuple):
            out[k] = tuple(lerp(va[i], vb[i], t) for i in range(len(va)))
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[k] = lerp(va, vb, t)
        elif va is None and isinstance(vb, tuple):
            out[k] = vb if t > 0.5 else va
        else:
            out[k] = vb if t > 0.5 else va
    return out


def skeleton(P):
    U = P['U']
    hr = 0.145 * U
    hip = (P['x'], P['y'])
    lean = P['lean']
    Uv = (math.sin(math.radians(lean)), -math.cos(math.radians(lean)))
    Vv = (math.cos(math.radians(lean)), math.sin(math.radians(lean)))
    Lt = 0.30 * U
    shoulder_c = add(hip, mul(Uv, Lt))
    neck = add(hip, mul(Uv, Lt + 0.035 * U))
    head_dir = rot2(Uv, P['head_pitch'])
    head_c = add(neck, mul(head_dir, 0.030 * U + hr * 0.84))
    sh_n = add(shoulder_c, mul(Vv, 0.105 * U))
    sh_f = add(shoulder_c, mul(Vv, -0.075 * U))
    hip_n = add(hip, mul(Vv, 0.075 * U))
    hip_f = add(hip, mul(Vv, -0.055 * U))
    L1a, L2a = 0.165 * U, 0.150 * U
    L1l, L2l = 0.255 * U, 0.250 * U

    def arm(sh, ang, bend, ik, sgn):
        if ik is not None:
            el = ik2(sh, ik, L1a, L2a, sgn)
            return el, ik
        d1 = dir_deg(ang + lean * 0.45)
        el = add(sh, mul(d1, L1a))
        d2 = dir_deg(ang + bend + lean * 0.45)
        return el, add(el, mul(d2, L2a))

    def leg(hp, thigh, knee, footp):
        d1 = dir_deg(thigh + lean * 0.30)
        kn = add(hp, mul(d1, L1l))
        d2 = dir_deg(thigh - knee + lean * 0.30)
        an = add(kn, mul(d2, L2l))
        return kn, an

    el_n, wr_n = arm(sh_n, P['arm_n'][0], P['arm_n'][1], P['ik_n'], P['elb_n'])
    el_f, wr_f = arm(sh_f, P['arm_f'][0], P['arm_f'][1], P['ik_f'], P['elb_f'])
    kn_n, an_n = leg(hip_n, P['leg_n'][0], P['leg_n'][1], P['foot_n'])
    kn_f, an_f = leg(hip_f, P['leg_f'][0], P['leg_f'][1], P['foot_f'])
    return dict(hip=hip, Uv=Uv, Vv=Vv, shoulder_c=shoulder_c, neck=neck, head=head_c,
                hr=hr, sh_n=sh_n, sh_f=sh_f, el_n=el_n, wr_n=wr_n,
                el_f=el_f, wr_f=wr_f, hip_n=hip_n, hip_f=hip_f,
                kn_n=kn_n, an_n=an_n, kn_f=kn_f, an_f=an_f, Lt=Lt)


def draw_hand(ctx, wrist, fore_pt, curl, U, shade=False):
    d = sub(fore_pt, wrist) if fore_pt else (0.0, 1.0)
    L = math.hypot(*d) or 1.0
    fd = (d[0] / L, d[1] / L)
    ang = math.degrees(math.atan2(fd[0], fd[1]))  # 0=down convention
    palm_c = add(wrist, mul(fd, 0.038 * U))
    skin = SKIN_SH if shade else SKIN
    fing_len = 0.058 * U * (1 - 0.22 * curl)
    perp = (-fd[1], fd[0])
    for i, sp in enumerate((-0.026, -0.009, 0.008, 0.023)):
        base = add(palm_c, mul(perp, sp * U))
        a1 = ang + sp * 320 + (i - 1.5) * 4
        d1 = dir_deg(a1)
        mid = add(base, mul(d1, fing_len * (0.9 - 0.08 * abs(i - 1.5))))
        d2 = dir_deg(a1 + curl * 52)
        tip = add(mid, mul(d2, fing_len * 0.72))
        ctx.limb(base, mid, 0.021 * U, 0.018 * U, skin, outline=INK, ow=1.1)
        ctx.limb(mid, tip, 0.018 * U, 0.013 * U, skin, outline=INK, ow=1.1)
    ctx.ellipse_rot(palm_c[0], palm_c[1], 0.040 * U, 0.052 * U, ang, fill=skin, outline=INK, ow=1.3)
    # thumb
    tb = add(palm_c, mul(perp, -0.034 * U))
    td = dir_deg(ang + 48 - curl * 18)
    tt = add(tb, mul(td, 0.042 * U))
    ctx.limb(tb, tt, 0.020 * U, 0.015 * U, skin, outline=INK, ow=1.1)


def draw_boot(ctx, ankle, shin_from, foot_pitch_deg, U, shade=False):
    a = math.radians(foot_pitch_deg)
    # cuff
    cuff = [(-0.048, 0.004), (0.050, 0.004), (0.056, 0.080), (-0.042, 0.074)]
    pts = []
    for (lx, ly) in cuff:
        p = (lx * U, ly * U)
        p = (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
        pts.append((ankle[0] + p[0], ankle[1] + p[1]))
    ctx.poly(pts, fill=CREAM_SH if shade else CREAM, outline=INK, ow=1.4)
    body = [(-0.046, 0.070), (0.056, 0.076), (0.088, 0.120), (0.122, 0.158),
            (0.120, 0.188), (0.020, 0.192), (-0.052, 0.186), (-0.058, 0.128)]
    pts = []
    for (lx, ly) in body:
        p = (lx * U, ly * U)
        p = (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
        pts.append((ankle[0] + p[0], ankle[1] + p[1]))
    ctx.poly(pts, fill=CORAL_SH if shade else CORAL, outline=INK, ow=1.4)
    ctx.line([pts[4], pts[5], pts[6]], (150, 62, 46), 0.016 * U, caps=False)


def head_local(P, hr, lx, ly):
    """head-local (x right, y down) -> design point, applied around head center."""
    rot = P['lean'] * 0.45 + P['head_pitch'] * 0.55 + P['head_tilt']
    q = rot2((lx, ly), rot)
    return q


def draw_head(ctx, P, sk):
    U = P['U']
    hr = sk['hr']
    hc = sk['head']
    front = P['face']
    shift = (1 - front) * hr * 0.17

    def HL(lx, ly):
        q = head_local(P, hr, lx + shift * clamp(lx / (hr + 1e-6), -1, 1) * 0.0 + (shift if lx > -hr * 0.4 else shift * 0.4), ly)
        return (hc[0] + q[0], hc[1] + q[1])

    def HR(lx, ly):
        q = head_local(P, hr, lx, ly)
        return (hc[0] + q[0], hc[1] + q[1])

    rot = P['lean'] * 0.45 + P['head_pitch'] * 0.55 + P['head_tilt']
    sway = P['hair_sway']

    # back hair lock
    lock_b = [HR(-0.98 * hr, -0.30 * hr), HR(-1.06 * hr, 0.30 * hr),
              HR(-0.98 * hr, 0.78 * hr + sway * 3), HR(-0.70 * hr, 0.62 * hr), HR(-0.74 * hr, 0.05 * hr)]
    ctx.poly(lock_b, fill=HAIR_SH, outline=INK, ow=1.6)

    def draw_puff(cx_l, cy_l, r, col):
        c = HR(cx_l, cy_l)
        for k in range(9):
            a = k / 9 * 2 * math.pi
            bx = c[0] + math.cos(a) * r * 0.82
            by = c[1] + math.sin(a) * r * 0.82
            ctx.circle(bx, by, r * 0.42, fill=col)
        ctx.circle(c[0], c[1], r * 0.86, fill=col, outline=INK, ow=1.5)
        for k in range(9):
            a = k / 9 * 2 * math.pi + 0.35
            bx = c[0] + math.cos(a) * r * 0.82
            by = c[1] + math.sin(a) * r * 0.82
            ctx.circle(bx, by, r * 0.40, fill=col)

    bounce = P['puff_bounce']
    _sb = HR(-0.66 * hr, -0.40 * hr + bounce)
    ctx.ellipse_rot(_sb[0], _sb[1], hr * 0.30, hr * 0.15, rot - 38, fill=MINT, outline=INK, ow=1.2)
    draw_puff(-0.84 * hr, -0.64 * hr + bounce, hr * 0.56, HAIR_SH)

    # head skin: parametric, narrowed chin
    pts = []
    n = 30
    for i in range(n):
        t = i / n * 2 * math.pi
        x = math.cos(t) * hr * 0.94
        y = math.sin(t) * hr * 1.07
        if y > 0:
            yn = y / (hr * 1.07)
            x *= (1 - 0.38 * (yn ** 2.2))
        pts.append(HR(x, y))
    ctx.poly(pts, fill=SKIN, outline=INK, ow=1.9)

    # ears
    ear_n = HL(0.92 * hr, 0.16 * hr)
    ctx.ellipse(ear_n[0], ear_n[1], hr * 0.14, hr * 0.20, fill=SKIN_SH, outline=INK, ow=1.2)

    eye_ex = hr * (0.27 + 0.13 * front)
    eye_y = 0.03 * hr
    # blush
    if P['blush'] > 0.05:
        for sx in (1, -1):
            bc = HL(sx * eye_ex * 1.15, 0.34 * hr)
            ctx.ellipse_rot(bc[0], bc[1], hr * 0.17, hr * 0.10, -8 * sx, fill=BLUSH)

    def draw_eye(cx_l, flip):
        ec = HL(cx_l, eye_y)
        ew = hr * 0.34
        eh = hr * 0.30 * max(0.12, P['eye_open'])
        if P['happy'] > 0.5:
            arc = []
            for k in range(9):
                t = k / 8
                lx = -ew/2 + ew * t
                ly = -math.sin(t * math.pi) * eh * 0.62
                q = rot2((lx, ly), rot)
                arc.append((ec[0] + q[0], ec[1] + q[1]))
            ctx.line(arc, INK, 0.085 * hr)
            return
        # almond white
        shape = []
        for k in range(9):
            t = k / 8
            lx = -ew/2 + ew * t
            ly = -math.sin(t * math.pi) * eh * 0.58
            q = rot2((lx, ly), rot)
            shape.append((ec[0] + q[0], ec[1] + q[1]))
        for k in range(8, -1, -1):
            t = k / 8
            lx = -ew/2 + ew * t
            ly = math.sin(t * math.pi) * eh * 0.48
            q = rot2((lx, ly), rot)
            shape.append((ec[0] + q[0], ec[1] + q[1]))
        ctx.poly(shape, fill=(255, 252, 246), outline=INK, ow=1.3)
        # iris
        gx = P['gaze_x'] * ew * 0.20
        gy = P['gaze_y'] * eh * 0.16
        ic = (ec[0] + gx, ec[1] + gy)
        ir = eh * 0.36
        ctx.circle(ic[0], ic[1], ir, fill=(214, 138, 40), outline=INK, ow=1.0)
        ctx.circle(ic[0], ic[1], ir * 0.52, fill=(52, 34, 22))
        ctx.circle(ic[0] - ir * 0.3, ic[1] - ir * 0.35, ir * 0.26, fill=(255, 255, 255))
        # lid (skin over top by aperture)
        if P['eye_open'] < 0.98:
            lid_top = []
            drop = eh * 0.58 * (1 - P['eye_open']) + eh * 0.10
            xy = []
            for k in range(7):
                t = k / 6
                lx = -ew/2 + ew * t
                ly = -math.sin(t * math.pi) * eh * 0.58 - eh * 0.35
                q = rot2((lx, ly), rot)
                xy.append((ec[0] + q[0], ec[1] + q[1]))
            for k in range(6, -1, -1):
                t = k / 6
                lx = -ew/2 + ew * t
                ly = -math.sin(t * math.pi) * eh * 0.58 + drop
                q = rot2((lx, ly), rot)
                xy.append((ec[0] + q[0], ec[1] + q[1]))
            ctx.poly(xy, fill=SKIN)
            edge = xy[6:13]
            ctx.line(edge, INK, 0.055 * hr, caps=False)
        # lashes along top arc, wing at outer corner
        lx0 = HL(cx_l + (ew * 0.52 if flip > 0 else -ew * 0.52), eye_y - eh * 0.16)
        lash = []
        for k in range(7):
            t = k / 6
            lx = (ew * 0.46 if flip > 0 else -ew * 0.46) - flip * ew * 0.92 * t
            ly = -math.sin(t * math.pi) * eh * 0.58 - eh * 0.06
            q = rot2((lx, ly), rot)
            lash.append((ec[0] + q[0], ec[1] + q[1]))
        ctx.line(lash, INK, 0.075 * hr)
        wing_base = lash[0]
        wdir = rot2((flip * ew * 0.20, -eh * 0.16), rot)
        ctx.line([wing_base, (wing_base[0] + wdir[0], wing_base[1] + wdir[1])], INK, 0.07 * hr)

    draw_eye(eye_ex, 1)
    draw_eye(-eye_ex * (0.92 if front > 0.35 else 0.72), -1)

    # nose
    nc = HL(hr * 0.10, hr * 0.20)
    nd = rot2((hr * 0.10, hr * 0.10), rot)
    nd2 = rot2((-hr * 0.03, hr * 0.07), rot)
    ctx.line([nc, (nc[0] + nd[0], nc[1] + nd[1]), (nc[0] + nd[0] + nd2[0], nc[1] + nd[1] + nd2[1])], SKIN_SH, 0.05 * hr)

    # mouth
    mc = HL(hr * 0.08, hr * 0.52)
    if P['m_open'] > 0.35:
        mw = hr * 0.34 * P['m_open'] + hr * 0.10
        mh = hr * 0.30 * P['m_open'] + hr * 0.05
        pts = []
        for k in range(11):
            t = k / 10
            lx = -mw/2 + mw * t
            ly = math.sin(t * math.pi) * mh * 0.5 - mh * 0.1
            q = rot2((lx, ly), rot)
            pts.append((mc[0] + q[0], mc[1] + q[1]))
        for k in range(10, -1, -1):
            t = k / 10
            lx = -mw/2 + mw * t
            ly = -abs(math.sin(t * math.pi)) * mh * 0.28 - mh * 0.1
            q = rot2((lx, ly), rot)
            pts.append((mc[0] + q[0], mc[1] + q[1]))
        ctx.poly(pts, fill=(138, 64, 52), outline=INK, ow=1.4)
        tc = (mc[0], mc[1] + mh * 0.16)
        ctx.ellipse(tc[0], tc[1], mw * 0.30, mh * 0.20, fill=(222, 120, 110))
    elif P['m_o'] >= P['m_smile']:
        ctx.ellipse_rot(mc[0], mc[1], hr * 0.085 * (0.5 + P['m_o'] * 0.7), hr * 0.13 * (0.5 + P['m_o'] * 0.7),
                        rot, fill=(122, 59, 46), outline=INK, ow=1.2)
    else:
        arc = []
        mw = hr * (0.30 + 0.10 * P['m_smile'])
        for k in range(9):
            t = k / 8
            lx = -mw/2 + mw * t
            ly = math.sin(t * math.pi) * hr * 0.14 * (0.4 + 0.6 * P['m_smile'])
            q = rot2((lx, ly), rot)
            arc.append((mc[0] + q[0], mc[1] + q[1]))
        ctx.line(arc, INK, 0.06 * hr)

    # hair mass with scalloped hairline
    hair_pts = []
    for k in range(15):
        t = k / 14
        a = math.pi * (1 - t)  # pi..0 over the top
        x = math.cos(a) * hr * 1.04
        y = -math.sin(a) * hr * 1.13 - hr * 0.06
        hair_pts.append(HR(x, y))
    hair_pts.append(HR(hr * 1.00, hr * 0.34))
    for k in range(13):
        t = k / 12
        x = hr * (0.96 - 1.92 * t)
        y = hr * (-0.52 + 0.28 * (x / (hr * 0.96)) ** 2 + 0.028 * math.sin(x / hr * 9.0))
        hair_pts.append(HR(x, y))
    hair_pts.append(HR(-hr * 1.00, hr * 0.34))
    ctx.poly(hair_pts, fill=HAIR, outline=INK, ow=1.8)
    # hair highlight arc
    hl = []
    for k in range(9):
        a = math.pi * (0.78 - 0.42 * k / 8)
        x = math.cos(a) * hr * 0.90
        y = -math.sin(a) * hr * 0.99 - hr * 0.10
        hl.append(HR(x, y))
    ctx.line(hl, HAIR_HI, 0.10 * hr, caps=False)
    # brows
    for sx, flip in ((1, 1), (-1, -1)):
        bc = HL(sx * eye_ex, eye_y - hr * 0.34 - P['brow_lift'] * hr * 0.10)
        bl = hr * 0.30
        ang = rot + (-P['brow_ang'] * flip) + (10 if flip > 0 else -10) * 0.4
        d = rot2((flip * bl / 2, 0), ang)
        p1 = (bc[0] - d[0], bc[1] - d[1] - (hr * 0.02 if flip < 0 else 0))
        p2 = (bc[0] + d[0], bc[1] + d[1])
        ctx.line([p1, p2], HAIR, 0.085 * hr)
        ctx.circle(p1[0], p1[1], hr * 0.042, fill=HAIR)
        ctx.circle(p2[0], p2[1], hr * 0.042, fill=HAIR)

    # front side lock
    lock_f = [HR(hr * 0.82, -hr * 0.28), HR(hr * 0.98, hr * 0.10), HR(hr * 0.90, hr * 0.58 + sway * 2),
              HR(hr * 0.72, hr * 0.50), HR(hr * 0.70, hr * 0.02)]
    ctx.poly(lock_f, fill=HAIR, outline=INK, ow=1.5)

    _sb = HR(0.66 * hr, -0.40 * hr - bounce)
    ctx.ellipse_rot(_sb[0], _sb[1], hr * 0.30, hr * 0.15, rot + 38, fill=MINT, outline=INK, ow=1.2)
    draw_puff(0.84 * hr, -0.64 * hr - bounce, hr * 0.56, HAIR)
    # puff shading arcs
    for sx, col in ((1, HAIR), (-1, HAIR_SH)):
        c = HR(sx * 0.84 * hr, -0.64 * hr + (bounce if sx < 0 else -bounce))
        sh = []
        for k in range(6):
            a = math.pi * (0.15 + 0.12 * k) * (1 if sx > 0 else -1) + (0.2 if sx > 0 else math.pi - 0.2)
            sh.append((c[0] + math.cos(a) * hr * 0.30, c[1] + math.sin(a) * hr * 0.30))
        ctx.line(sh, HAIR_HI if sx > 0 else HAIR_SH, 0.09 * hr, caps=False)
    return hc


def draw_nia(ctx, P):
    U = P['U']
    sk = skeleton(P)
    hip, Uv, Vv = sk['hip'], sk['Uv'], sk['Vv']
    Lt = sk['Lt']

    def TP(a, b):
        return add(add(hip, mul(Uv, a)), mul(Vv, b))

    shade_arm_col = CREAM_SH
    # far leg
    leg_col_f = SAGE_SH
    ctx.limb(sk['hip_f'], sk['kn_f'], 0.115 * U, 0.092 * U, leg_col_f)
    ctx.limb(sk['kn_f'], sk['an_f'], 0.088 * U, 0.070 * U, leg_col_f)
    draw_boot(ctx, sk['an_f'], sk['kn_f'], P['foot_f'], U, shade=True)
    # far arm (behind torso)
    ctx.limb(sk['sh_f'], sk['el_f'], 0.074 * U, 0.062 * U, shade_arm_col)
    ctx.limb(sk['el_f'], sk['wr_f'], 0.060 * U, 0.050 * U, SKIN_SH)
    draw_hand(ctx, sk['wr_f'], sk['el_f'], P['curl_f'], U, shade=True)

    # torso shirt
    shirt = [TP(0, -0.165 * U), TP(Lt * 0.55, -0.185 * U), TP(Lt, -0.150 * U),
             TP(Lt, 0.150 * U), TP(Lt * 0.55, 0.185 * U), TP(0, 0.165 * U)]
    ctx.poly(shirt, fill=CREAM, outline=INK, ow=1.8)
    # shirt shade strip (back side)
    ctx.poly([TP(0, -0.165 * U), TP(Lt * 0.55, -0.185 * U), TP(Lt, -0.150 * U), TP(Lt, -0.095 * U),
              TP(Lt * 0.55, -0.125 * U), TP(0, -0.105 * U)], fill=CREAM_SH)
    # overalls bib + straps
    bib = [TP(Lt * 0.30, -0.140 * U), TP(Lt * 0.30, 0.140 * U), TP(Lt * 0.86, 0.118 * U), TP(Lt * 0.86, -0.118 * U)]
    ctx.poly(bib, fill=SAGE, outline=INK, ow=1.6)
    for sx in (1, -1):
        st = [TP(Lt * 0.80, sx * 0.135 * U), TP(Lt * 1.04, sx * 0.115 * U),
              TP(Lt * 1.04, sx * 0.045 * U), TP(Lt * 0.80, sx * 0.065 * U)]
        ctx.poly(st, fill=SAGE, outline=INK, ow=1.4)
        bp = TP(Lt * 0.86, sx * 0.100 * U)
        ctx.circle(bp[0], bp[1], 0.018 * U, fill=MUST, outline=INK, ow=1.1)
    # collar
    ctx.line([TP(Lt * 0.99, -0.085 * U), TP(Lt * 1.03, 0), TP(Lt * 0.99, 0.085 * U)], CREAM_SH, 0.045 * U, caps=False)
    # neck
    ctx.limb(TP(Lt * 0.97, 0), sk['neck'], 0.055 * U, 0.052 * U, SKIN, outline=None)

    # near leg
    ctx.limb(sk['hip_n'], sk['kn_n'], 0.120 * U, 0.095 * U, SAGE)
    ctx.limb(sk['kn_n'], sk['an_n'], 0.090 * U, 0.072 * U, SAGE)
    # pants shade strip on near shin
    draw_boot(ctx, sk['an_n'], sk['kn_n'], P['foot_n'], U)

    # apron: skirt flap over near thigh + waistband + back ribbons
    Wf = TP(Lt * 0.06, 0.10 * U)
    thigh_dir = dir_deg(P['leg_n'][0] + P['lean'] * 0.3 + P['apron_sway'])
    flap_len = 0.225 * U
    tip_r = add(Wf, add(mul(Vv, 0.055 * U), mul(thigh_dir, flap_len)))
    tip_l = add(Wf, add(mul(Vv, -0.050 * U), mul(thigh_dir, flap_len * 0.94)))
    ctx.poly([Wf, add(Wf, mul(Vv, 0.10 * U)), tip_r, tip_l], fill=MUST, outline=INK, ow=1.6)
    ctx.poly([Wf, add(Wf, mul(Vv, 0.10 * U)), tip_r,
              add(Wf, add(mul(Vv, 0.03 * U), mul(thigh_dir, flap_len * 0.96)))],
             fill=MUST_SH)
    # pocket + seed packet on flap
    pk_c = add(Wf, add(mul(Vv, 0.005 * U), mul(thigh_dir, flap_len * 0.45)))
    pk_pts = []
    for (lx, ly) in [(-0.055, -0.045), (0.055, -0.045), (0.048, 0.050), (-0.048, 0.050)]:
        q = rot2((mul(Vv, lx * U)[0] + mul(thigh_dir, ly * U)[0], mul(Vv, lx * U)[1] + mul(thigh_dir, ly * U)[1]), 0)
        pk_pts.append(add(pk_c, q))
    ctx.poly(pk_pts, fill=MUST_SH, outline=INK, ow=1.2)
    sp_c = add(pk_c, mul(Vv, 0.058 * U))
    sp_pts = []
    for (lx, ly) in [(-0.028, -0.038), (0.028, -0.038), (0.024, 0.040), (-0.024, 0.040)]:
        q = (mul(Vv, lx * U)[0] + mul(thigh_dir, ly * U)[0], mul(Vv, lx * U)[1] + mul(thigh_dir, ly * U)[1])
        sp_pts.append(add(sp_c, q))
    ctx.poly(sp_pts, fill=CREAM, outline=INK, ow=1.1)
    sp_top = add(sp_c, mul(thigh_dir, -0.038 * U))
    sprout_tip = add(sp_top, mul(thigh_dir, -0.030 * U))
    ctx.line([sp_top, sprout_tip], LEAF_D, 0.014 * U)
    ctx.circle(sprout_tip[0] - 0.012 * U, sprout_tip[1] + 0.004 * U, 0.013 * U, fill=LEAF_L)
    ctx.circle(sprout_tip[0] + 0.012 * U, sprout_tip[1] + 0.002 * U, 0.011 * U, fill=LEAF)
    # waistband + knot + ribbon tails (back)
    ctx.line([TP(Lt * 0.05, -0.045 * U), TP(Lt * 0.09, 0.175 * U)], MUST_SH, 0.026 * U, caps=False)
    knot = TP(Lt * 0.05, -0.168 * U)
    ctx.circle(knot[0], knot[1], 0.020 * U, fill=MUST, outline=INK, ow=1.2)
    for sgn, ph in ((1, 0.0), (-1, 1.4)):
        pts = []
        for k in range(5):
            t = k / 4
            base = add(knot, mul(Vv, -0.02 * U))
            drift = add(mul(Vv, -0.058 * U * t), mul(thigh_dir, 0.058 * U * t))
            drift = add(drift, mul(Uv, -0.06 * U * t * (1 if sgn > 0 else 0.4)))
            wave = math.sin(P['apron_sway'] * 6 + ph + t * 5) * 0.02 * U * t
            pts.append(add(add(base, drift), mul(Vv, wave)))
        ctx.line(pts, MUST, 0.020 * U, caps=False)

    # near arm sleeve + arm
    ctx.circle(sk['sh_n'][0], sk['sh_n'][1], 0.056 * U, fill=CREAM, outline=INK, ow=1.5)
    ctx.limb(sk['sh_n'], sk['el_n'], 0.068 * U, 0.058 * U, CREAM)
    sleeve_end = add(sk['el_n'], mul(sub(sk['sh_n'], sk['el_n']), 0.0))
    ctx.limb(sk['el_n'], sk['wr_n'], 0.060 * U, 0.050 * U, SKIN)
    # sleeve cuff band
    cuff_p = add(sk['el_n'], mul(sub(sk['wr_n'], sk['el_n']), 0.06))
    ctx.limb(cuff_p, add(cuff_p, mul(sub(sk['wr_n'], sk['el_n']), 0.10)), 0.068 * U, 0.066 * U, CREAM_SH, outline=None, joint_caps=False)
    draw_hand(ctx, sk['wr_n'], sk['el_n'], P['curl_n'], U)

    head_c = draw_head(ctx, P, sk)
    sk['head_c'] = head_c
    return sk


# ---------------------------------------------------------------- crane
def draw_crane(ctx, pos, scale, facing=1, pitch_deg=0.0, flap_deg=-8.0, folded=0.0, tilt=0.0):
    """Origami crane, local units x44px at scale 1. pos = body center."""
    def T(lx, ly):
        p = (lx * facing, ly)
        p = rot2(p, pitch_deg + tilt)
        return (pos[0] + p[0] * scale, pos[1] + p[1] * scale)

    def Tp(pt, pivot, extra_deg):
        q = sub(pt, pivot)
        q = rot2(q, extra_deg)
        q = add(pivot, q)
        return T(q[0], q[1])

    pivot = (0.0, -0.02)
    far_wing = [(-0.10, 0.02), (-0.36, -0.55), (-0.56, -0.76), (-0.20, -0.10)]
    near_wing = [(-0.18, 0.05), (-0.34, -0.50), (-0.64, -0.86), (-0.28, -0.05), (0.14, -0.04)]
    fw = [Tp(p, pivot, -flap_deg * 0.85 - folded * 30) for p in far_wing]
    ctx.poly(fw, fill=CRANE_FAR, outline=INK, ow=1.3)
    tail = [T(-0.28, 0.06), T(-0.68, -0.24), T(-0.62, -0.02), T(-0.40, 0.08)]
    ctx.poly(tail, fill=CRANE_SH, outline=INK, ow=1.3)
    body = [T(-0.34, 0.02), T(0.02, -0.12), T(0.38, -0.04), T(0.34, 0.10),
            T(0.02, 0.20), T(-0.26, 0.12)]
    ctx.poly(body, fill=CRANE_W, outline=INK, ow=1.5)
    belly = [T(0.34, 0.10), T(0.02, 0.20), T(-0.26, 0.12), T(-0.10, 0.10), T(0.14, 0.06)]
    ctx.poly(belly, fill=CRANE_SH)
    ctx.line([T(-0.26, 0.12), T(0.02, 0.20), T(0.34, 0.10)], CRANE_LINE, 0.035 * scale, caps=False)
    # neck + head + beak
    neck = [T(0.29, -0.03), T(0.43, -0.31), T(0.58, -0.41), T(0.54, -0.27), T(0.41, 0.10)]
    ctx.poly(neck, fill=CRANE_W, outline=INK, ow=1.3)
    head = [T(0.48, -0.28), T(0.58, -0.51), T(0.75, -0.48), T(0.73, -0.30), T(0.59, -0.24)]
    ctx.poly(head, fill=CRANE_W, outline=INK, ow=1.3)
    beak = [T(0.71, -0.47), T(1.07, -0.39), T(0.72, -0.33)]
    ctx.poly(beak, fill=BEAK, outline=INK, ow=1.2)
    eye = T(0.66, -0.40)
    ctx.circle(eye[0], eye[1], 0.045 * scale, fill=INK)
    # near wing on top
    nw = [Tp(p, pivot, flap_deg + folded * 38) for p in near_wing]
    ctx.poly(nw, fill=CRANE_W, outline=INK, ow=1.8)
    crease = Tp((-0.24, -0.08), pivot, flap_deg + folded * 38)
    tip = Tp((-0.64, -0.86), pivot, flap_deg + folded * 38)
    ctx.line([crease, tip], CRANE_LINE, 0.03 * scale, caps=False)
    dot = Tp((-0.30, -0.34), pivot, flap_deg + folded * 38)
    ctx.circle(dot[0], dot[1], 0.05 * scale, fill=TEAL)
    dot2 = Tp((-0.42, -0.52), pivot, flap_deg + folded * 38)
    ctx.circle(dot2[0], dot2[1], 0.038 * scale, fill=TEAL)
    beak_tip = T(1.07, -0.39)
    return beak_tip


# ---------------------------------------------------------------- sunflower
def draw_sunflower(ctx, base, stem_h, head_r, turn_sx, bloom=1.0, tilt=0.0, sway=0.0):
    bx, by = base
    top = (bx + stem_h * 0.10 + sway, by - stem_h)
    # stem as tapered polyline (quadratic slack)
    pts = []
    for i in range(9):
        t = i / 8
        x = lerp(bx, top[0], t) + math.sin(t * math.pi) * stem_h * 0.05
        y = lerp(by, top[1], t)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        w_top = head_r * 0.16 * (1 - i / len(pts) * 0.5)
        ctx.limb(pts[i], pts[i + 1], w_top * 1.25, w_top, STEM, outline=None, joint_caps=True)
    # leaves
    for (tt, side, ln) in ((0.32, -1, 0.52), (0.55, 1, 0.62), (0.74, -1, 0.44)):
        idx = int(tt * 8)
        o = pts[idx]
        ang = (-38 if side > 0 else 180 + 38) + tilt
        lp = leaf_pts(o[0], o[1], ln * stem_h * 0.42, ln * stem_h * 0.10, ang)
        ctx.poly(lp, fill=LEAF if side > 0 else LEAF_D, outline=INK, ow=1.3)
        tip = lp[6]
        ctx.line([o, tip], LEAF_D, 1.8, caps=False)
    # head
    hc = (top[0], top[1] - head_r * 0.55)
    for i in range(14):
        ang = i / 14 * 2 * math.pi + tilt
        dx, dy = math.cos(ang), math.sin(ang)
        pc = (hc[0] + dx * head_r * 0.92 * turn_sx, hc[1] + dy * head_r * 0.92)
        prx = head_r * 0.55 * bloom * (0.45 + 0.55 * abs(turn_sx))
        ctx.ellipse_rot(pc[0], pc[1], prx, head_r * 0.24 * bloom, math.degrees(ang),
                        fill=PETAL1 if i % 2 else PETAL2, outline=(176, 102, 14), ow=1.2)
    # sepal + disc
    ctx.ellipse(hc[0], hc[1] + head_r * 0.30, head_r * 0.62 * abs(turn_sx) + 4, head_r * 0.30, fill=LEAF_D, outline=INK, ow=1.4)
    drx = head_r * 0.78 * abs(turn_sx) + 3
    ctx.ellipse(hc[0], hc[1], drx, head_r * 0.78, fill=SEED_C, outline=INK, ow=1.6)
    for i in range(26):
        a = i * 2.39996
        rr = 0.74 * math.sqrt((i + 0.5) / 26)
        sx = hc[0] + math.cos(a) * rr * drx * 0.92
        sy = hc[1] + math.sin(a) * rr * head_r * 0.78 * 0.92
        ctx.circle(sx, sy, max(1.6, head_r * 0.055), fill=SEED_D)
    return hc


# ---------------------------------------------------------------- captions
CAPTIONS = [(36, 98, '[ wing flutter ]'), (505, 538, '[ a happy chirp ]')]


def draw_caption(ctx, frame):
    dr = ctx.dr
    k = ctx.k
    for (f0, f1, txt) in CAPTIONS:
        if f0 <= frame < f1:
            fade = clamp(min((frame - f0) / 6, (f1 - frame) / 8, 1), 0, 1)
            fnt = get_font('italic', int(30 * k * ctx.s))
            tw = dr.textlength(txt, font=fnt)
            cx = ctx.img.size[0] / 2
            y = ctx.img.size[1] - 108 * k * ctx.s
            a = fade
            bg = mixc((34, 30, 42), (240, 232, 210), 1 - a * 0.85)
            dr.rounded_rectangle([cx - tw / 2 - 18 * k * ctx.s, y - 6 * k * ctx.s,
                                  cx + tw / 2 + 18 * k * ctx.s, y + 44 * k * ctx.s],
                                 radius=14 * k * ctx.s, fill=bg)
            dr.text((cx - tw / 2, y), txt, font=fnt, fill=(255, 250, 238))
    if frame >= 552:
        fade = clamp((frame - 552) / 14, 0, 1)
        W, H = ctx.img.size
        title = 'N I A   O F   T H E   R O O F T O P   G A R D E N'
        _tsz = int(34 * k * ctx.s)
        fnt = get_font('bold', _tsz)
        tw = dr.textlength(title, font=fnt)
        while tw > W * 0.94 and _tsz > 8:
            _tsz -= 2
            fnt = get_font('bold', _tsz)
            tw = dr.textlength(title, font=fnt)
        y = H - 178 * k * ctx.s
        dr.text(((W - tw) / 2, y), title, font=fnt, fill=(255, 252, 244),
                stroke_width=max(1, int(5 * k * ctx.s)), stroke_fill=(30, 26, 40))
        sub = 'the paper crane runaway'
        fnt2 = get_font('italic', int(30 * k * ctx.s))
        tw2 = dr.textlength(sub, font=fnt2)
        dr.text(((W - tw2) / 2, y + 56 * k * ctx.s), sub, font=fnt2, fill=(255, 240, 214),
                stroke_width=max(1, int(3 * k * ctx.s)), stroke_fill=(30, 26, 40))


def draw_whoa(ctx, frame, head_pt):
    if not (351 <= frame < 394):
        return
    pop = smooth(seg(frame, 351, 358)) * (1 + 0.10 * math.sin((frame - 351) * 0.5))
    fade = clamp(min((frame - 351) / 5, (394 - frame) / 8, 1), 0, 1)
    k = ctx.k * ctx.s
    fnt = get_font('bold', max(8, int(62 * k * max(0.2, pop))))
    tile = Image.new('RGBA', (440, 140), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    td.text((14, 22), 'whoa—!', font=get_font('bold', 62), fill=(255, 255, 255, int(255 * fade)),
            stroke_width=6, stroke_fill=(43, 33, 53, int(255 * fade)))
    tile = tile.rotate(-7, expand=True, resample=Image.BICUBIC)
    tw = max(1, int(tile.size[0] * k * pop))
    th = max(1, int(tile.size[1] * k * pop))
    tile = tile.resize((tw, th), Image.LANCZOS)
    hp = ctx.P(head_pt[0], head_pt[1])
    ctx.img.paste(tile, (int(hp[0] + 10 * k), int(hp[1] - 198 * k)), tile)


# ---------------------------------------------------------------- particles
_r = random.Random(90210)
SPLASH = []
for _i in range(30):
    SPLASH.append(dict(delay=_r.uniform(0, 5), vx=_r.uniform(-3.4, 3.9), vy=_r.uniform(-11.0, -3.8),
                       size=_r.uniform(3.2, 6.8), life=_r.uniform(15, 26)))


def draw_splash(ctx, frame, ox, oy):
    if frame < 351 or frame > 402:
        return
    for p in SPLASH:
        t = frame - 351 - p['delay']
        if t < 0 or t > p['life']:
            continue
        x = ox + p['vx'] * t
        y = oy + p['vy'] * t + 0.52 * t * t
        if y > oy + 26:
            continue
        ang = math.degrees(math.atan2(p['vy'] + 1.04 * t, p['vx'])) + 90
        ctx.ellipse_rot(x, y, p['size'] * 0.62, p['size'] * 1.12, ang, fill=(226, 242, 255), outline=(150, 185, 215), ow=0.9)
    # droplets spray dots
    for i in range(10):
        h1 = hash01(i, 77)
        t = frame - 351 - h1 * 6
        if t < 0 or t > 18:
            continue
        x = ox + (h1 - 0.45) * 130 * t / 18
        y = oy - 46 * math.sin(t / 18 * math.pi) - h1 * 20
        ctx.circle(x, y, 2.2 + h1 * 2.0, fill=(240, 248, 255))


def draw_ripples(ctx, frame, cx, cy, rx, ry):
    if frame < 351 or frame > 435:
        return
    for i in range(3):
        lt = ((frame - 351) / 30.0 - i * 0.33) % 1.0
        col = mixc((255, 255, 255), PUDDLE, lt * 0.8)
        ctx.ellipse(cx, cy, lerp(rx * 0.18, rx * 0.95, lt), lerp(ry * 0.18, ry * 0.95, lt),
                    outline=col, ow=2.4 * (1 - lt) + 0.8)


def draw_puddle(ctx, cx, cy, rx, ry):
    ctx.ellipse(cx, cy, rx, ry, fill=PUDDLE, outline=PUDDLE_ED, ow=2.0)
    ctx.ellipse(cx - rx * 0.18, cy - ry * 0.18, rx * 0.55, ry * 0.5, fill=PUDDLE_L)
    for (dx, dy, ln) in ((-0.4, -0.1, 26), (0.15, 0.25, 34), (0.45, -0.3, 20)):
        ctx.line([(cx + rx * dx, cy + ry * dy), (cx + rx * dx + ln, cy + ry * dy)], (255, 255, 255), 2.4, caps=False)


# ---------------------------------------------------------------- shot poses
def run_cycle_pose(ph, lean=13.0, amp=1.0):
    """Side-view run cycle pose add-ons (angles in dir_deg convention)."""
    sn = math.sin(ph)
    return dict(
        leg_n=(52 * sn, 14 + 52 * max(0.0, -math.cos(ph)) * amp),
        leg_f=(-52 * sn, 14 + 52 * max(0.0, math.cos(ph)) * amp),
        arm_n=(-44 * sn * amp, 80 - (-44 * sn * amp) * 0.7),
        arm_f=(44 * sn * amp, 80 - (44 * sn * amp) * 0.7),
        foot_n=18 * max(0.0, -math.cos(ph)) - 10,
        foot_f=18 * max(0.0, math.cos(ph)) - 10,
        puff_bounce=2.2 * math.sin(ph * 2 + 0.7),
        hair_sway=2.0 * math.sin(ph * 2),
        apron_sway=0.10 * math.sin(ph * 2 + 1.0),
    )


def gaze_at(head_pt, target, hr):
    dx = clamp((target[0] - head_pt[0]) / (3.2 * hr), -1, 1)
    dy = clamp((target[1] - head_pt[1]) / (3.2 * hr), -1, 1)
    return dx, dy


def pose_shot1(f):
    P = base_pose()
    P['U'] = 700.0
    P['x'], P['y'] = 238.0, 742.0
    P['lean'] = track(f, [(0, 4), (40, 1), (90, -3), (119, -5)])
    crane_pos_keys = [(0, (312, 612)), (36, (312, 606)), (52, (348, 520)), (78, (402, 410)), (100, (440, 325))]
    cpx = track(f, [(k[0], k[1][0]) for k in crane_pos_keys])
    cpy = track(f, [(k[0], k[1][1]) for k in crane_pos_keys])
    crane = (cpx, cpy)
    pre = smooth(seg(f, 10, 38))
    P['head_pitch'] = lerp(20, -10, smooth(seg(f, 36, 85)))
    P['head_tilt'] = lerp(3, -4, smooth(seg(f, 40, 90)))
    P['face'] = 0.82
    sk0 = skeleton(P)
    gx, gy = gaze_at(sk0['head'], crane, sk0['hr'])
    P['gaze_x'], P['gaze_y'] = gx, gy * 0.7
    P['eye_open'] = 1.0 - 0.25 * pulse(f, 88, 3)
    P['brow_lift'] = 0.5 * smooth(seg(f, 36, 55))
    P['m_o'] = 0.75 * smooth(seg(f, 38, 46)) * (1 - smooth(seg(f, 72, 86)))
    P['m_smile'] = 0.55 + 0.45 * smooth(seg(f, 78, 98))
    P['ik_n'] = (312, 622)
    P['ik_f'] = (158, 742)
    P['elb_n'], P['elb_f'] = -1, 1
    P['curl_n'] = lerp(0.30, 0.45, pre)
    P['curl_f'] = 0.25
    # legs mostly cropped; slight stance
    P['leg_n'] = (14, 8); P['leg_f'] = (-8, 10)
    phase = f * 0.36
    flap = -52 + (1 - (1 - pre) * 0.0) * 0  # placeholder overwritten below
    amp = track(f, [(0, 0.06), (16, 0.10), (30, 0.45), (40, 1.0), (119, 1.0)])
    folded = 1 - smooth(seg(f, 30, 42))
    flap_deg = lerp(-6, -12, smooth(seg(f, 100, 119))) + amp * 32 * math.sin(2 * math.pi * phase)
    crane_pitch = track(f, [(0, 6), (36, 4), (60, -12), (119, -15)])
    return P, dict(crane=crane, crane_scale=80.0, flap=flap_deg, folded=folded,
                   crane_pitch=crane_pitch, phase=phase)


def pose_shot2(f):
    P = base_pose()
    U = 205.0
    P['U'] = U
    tt = clamp((f - 120) / 179.0, 0, 1)
    x_m = -1.55 + 5.9 * (tt ** 1.04)
    camX = x_m - 0.55
    ppm = 150.0
    anchor = 184.0
    hy = 676.0
    ph = (x_m / 0.95) * 2 * math.pi
    duck = smooth(seg(f, 232, 240)) * (1 - smooth(seg(f, 246, 254)))
    rc = run_cycle_pose(ph, amp=1.0)
    P.update(rc)
    P['lean'] = 13 + 44 * duck + 2 * math.sin(ph * 2)
    P['y'] = hy - abs(math.cos(ph)) * 4 + 12 * duck
    P['x'] = anchor + (x_m - camX) * ppm
    P['head_pitch'] = 38 * duck - 3
    P['head_tilt'] = -4 + 3 * math.sin(ph * 2)
    P['face'] = 0.5
    sk0 = skeleton(P)
    P['gaze_x'], P['gaze_y'] = 0.8, 0.25
    P['m_smile'] = 0.65
    P['m_o'] = 0.5 * smooth(seg(f, 228, 236)) * (1 - smooth(seg(f, 252, 262)))
    P['eye_open'] = 1.0 - 0.3 * pulse(f, 176, 3) - 0.3 * pulse(f, 264, 3)
    P['brow_lift'] = 0.3
    P['curl_n'] = P['curl_f'] = 0.45
    # crane flies ahead (world-locked-ish, bobbing)
    wx = x_m + 1.18 + 0.10 * math.sin(f * 0.11)
    cx = anchor + (wx - camX) * ppm
    cy = 296 + 24 * math.sin(f * 0.21) + 16 * duck
    flap = -8 + 29 * math.sin(2 * math.pi * f * 0.42)
    return P, dict(crane=(cx, cy), crane_scale=47.0, flap=flap, folded=0.0,
                   crane_pitch=-6 + 5 * math.sin(f * 0.21), camX=camX, ppm=ppm, anchor=anchor, duck=duck)


def pose_shot3(f):
    U = 296.0
    # running pose
    pr = base_pose()
    pr['U'] = U
    ph = (f - 300) * 0.62 + 1.2
    pr.update(run_cycle_pose(ph))
    pr['x'] = lerp(168, 222, smooth(seg(f, 300, 350)))
    pr['y'] = 606 - abs(math.cos(ph)) * 5
    pr['lean'] = 14
    pr['head_pitch'] = -4
    pr['face'] = 0.5
    pr['m_smile'] = 0.6
    pr['curl_n'] = pr['curl_f'] = 0.4
    pr['gaze_x'] = 0.85
    # slip pose
    ps = base_pose()
    ps.update(pr)
    ps['lean'] = track(f, [(351, 10), (360, -24), (378, -8), (395, 8)])
    ps['leg_n'] = (56, 10)     # front leg drives down-forward into puddle
    ps['leg_f'] = (-56, 38)    # trailing leg
    ps['foot_n'] = -8
    ps['arm_n'] = (-30 - (min(f, 378) - 351) * 16, 14)   # windmill
    ps['arm_f'] = (150 + (min(f, 378) - 351) * 16, 20)
    ps['head_pitch'] = -16
    ps['head_tilt'] = -8
    ps['m_o'] = 1.0
    ps['m_smile'] = 0.0
    ps['brow_lift'] = 1.0
    ps['eye_open'] = 1.0
    ps['y'] = 606 + 26 * math.sin(clamp((f - 351) / 44, 0, 1) * math.pi)
    # reach / leap pose (IK arms to catch point)
    catch = (414, 328)
    pleap = base_pose()
    pleap.update(pr)
    pleap['ik_n'] = catch
    pleap['ik_f'] = catch
    pleap['elb_n'], pleap['elb_f'] = 1, -1
    pleap['leg_n'] = (-26, 64)
    pleap['leg_f'] = (-44, 48)
    pleap['lean'] = 22
    pleap['head_pitch'] = -14
    pleap['m_smile'] = 0.3
    pleap['m_o'] = 0.45
    pleap['curl_n'] = pleap['curl_f'] = 0.75
    # held pose (after catch)
    ph_h = base_pose()
    ph_h.update(pr)
    ph_h['ik_n'] = (318, 540)
    ph_h['ik_f'] = (296, 552)
    ph_h['elb_n'], ph_h['elb_f'] = 1, 1
    ph_h['leg_n'] = (34, 52)
    ph_h['leg_f'] = (-12, 30)
    ph_h['lean'] = 10
    ph_h['head_pitch'] = 8
    ph_h['m_smile'] = 1.0
    ph_h['m_o'] = 0.0
    ph_h['curl_n'] = ph_h['curl_f'] = 0.6

    if f < 348:
        P = pr
    elif f < 353:
        P = blend_pose(pr, ps, smooth(seg(f, 348, 353)))
    elif f < 378:
        P = ps
    elif f < 396:
        P = blend_pose(ps, pleap, smooth(seg(f, 378, 396)))
    elif f < 436:
        P = pleap
        # hop arc
        arc_t = clamp((f - 396) / 40.0, 0, 1)
        P['x'] = lerp(222, 322, arc_t)
        P['y'] = 606 - 172 * math.sin(arc_t * math.pi) + 10 * arc_t
        P['eye_open'] = 1.0 - 0.3 * pulse(f, 338, 3)
    else:
        P = blend_pose(pleap, ph_h, smooth(seg(f, 432, 444)))
        P['x'] = 322 - 26 * smooth(seg(f, 432, 449))
        P['y'] = 616 + 30 * (1 - smooth(seg(f, 436, 449))) - 8 * smooth(seg(f, 440, 449))
        P['eye_open'] = 1.0
    if f < 396:
        P['eye_open'] = clamp(P.get('eye_open', 1.0), 0, 1)
    # crane path
    if f < 351:
        cx = lerp(388, 428, smooth(seg(f, 300, 350))) + 6 * math.sin(f * 0.2)
        cy = 352 + 16 * math.sin(f * 0.23)
    elif f < 396:
        cx = 428 + 10 * math.sin(f * 0.3)
        cy = 300 + 14 * math.sin(f * 0.26)
    elif f < 432:
        t = smooth(seg(f, 402, 432))
        cx = lerp(428, 414, t)
        cy = lerp(300, 326, t)
    else:
        t = smooth(seg(f, 432, 449))
        cx = lerp(414, 332, t)
        cy = lerp(326, 512, t)
    amp = track(f, [(300, 1.0), (420, 1.0), (434, 0.25), (449, 0.12)])
    flap = -8 + amp * 34 * math.sin(2 * math.pi * f * 0.40)
    return P, dict(crane=(cx, cy), crane_scale=54.0, flap=flap, folded=1 - smooth(seg(f, 428, 438)),
                   crane_pitch=track(f, [(300, -4), (380, -14), (432, 4), (449, 0)]))


def pose_shot4(f):
    P = base_pose()
    P['U'] = 600.0
    P['x'], P['y'] = 232.0, 700.0
    laugh = smooth(seg(f, 464, 472)) * (1 - smooth(seg(f, 508, 520)))
    P['lean'] = -6 - 4 * laugh
    P['y'] = 700 + 4 * math.sin(f * 0.85) * laugh
    P['head_pitch'] = lerp(-8, 2, smooth(seg(f, 516, 540))) + (-10 * laugh)
    P['head_tilt'] = 5 * laugh + 4 * smooth(seg(f, 568, 592))
    P['face'] = lerp(0.42, 1.0, smooth(seg(f, 566, 594)))
    P['happy'] = laugh * (1 - smooth(seg(f, 512, 524)))
    P['eye_open'] = 1.0 - 0.25 * pulse(f, 572, 3)
    P['brow_lift'] = 0.4 * smooth(seg(f, 540, 556)) * (1 - smooth(seg(f, 570, 590)))
    P['m_open'] = laugh * 0.95
    P['m_smile'] = 0.75 * (1 - laugh) + 0.25 * smooth(seg(f, 566, 594))
    P['m_o'] = 0.9 * pulse(f, 550, 5) + 0.9 * pulse(f, 560, 5)
    P['ik_n'] = (318, 598)
    P['ik_f'] = (282, 612)
    P['elb_n'], P['elb_f'] = 1, -1
    P['curl_n'] = P['curl_f'] = 0.62
    P['leg_n'] = (76, 84)      # planted front leg
    P['leg_f'] = (-6, 112)     # folded kneeling leg
    P['foot_n'] = 4
    P['foot_f'] = 62
    P['apron_sway'] = 0.05 * math.sin(f * 0.3)
    # crane in hands, leans in for boop
    held = (322, 564)
    lean_amt = smooth(seg(f, 536, 548)) * (1 - smooth(seg(f, 558, 578)))
    lean_pos = (316, 442)
    cx = lerp(held[0], lean_pos[0], lean_amt)
    cy = lerp(held[1], lean_pos[1], lean_amt)
    pat = pulse(f, 550, 5) + pulse(f, 560, 5)
    cy += pat * 5
    flap = -10 + (0.22 + 0.5 * lean_amt) * 32 * math.sin(2 * math.pi * f * 0.30)
    # tiny second crane in sunflower pot
    wake = smooth(seg(f, 540, 556))
    c2y = 850 - 24 * wake
    c2flap = -6 + 40 * smooth(seg(f, 548, 556)) * (1 - smooth(seg(f, 566, 580))) * math.sin(2 * math.pi * f * 0.5)
    return P, dict(crane=(cx, cy), crane_scale=88.0, flap=flap, folded=0.35 * (1 - lean_amt),
                   crane_pitch=lerp(2, -18, lean_amt) + pat * 6, facing=-1,
                   crane2=(450, c2y), c2flap=c2flap, boop=pat, laugh=laugh,
                   sun_turn=smooth(seg(f, 505, 545)), wake=wake)


# ---------------------------------------------------------------- shot draws
def draw_shot1_bg(ctx, f):
    draw_sky(ctx, sun_xy=(478, 86))
    draw_clouds(ctx, f * 0.05)
    # pale city silhouettes
    for (x, w, h, c) in [(30, 120, 90, (196, 208, 220)), (170, 90, 64, (182, 198, 214)),
                         (300, 130, 52, (188, 202, 216)), (-40, 90, 120, (204, 214, 224))]:
        ctx.rect(x, 560 - h, x + w, 566, fill=c)
    # pergola post right
    draw_pergola_post(ctx, 486, 70, 980, 16)
    ctx.rect(486, 70, 560, 92, fill=WOOD, outline=INK, ow=1.6)
    draw_string_lights(ctx, (0, 205), (486, 150), 34, n_bulbs=4, bulb_r=4.5, phase=f * 0.05)
    # bench left sliver
    ctx.rect(-14, 672, 128, 692, fill=WOOD, outline=INK, ow=1.6)
    ctx.rect(6, 692, 22, 800, fill=WOOD_SH, outline=INK, ow=1.4)
    ctx.rect(96, 692, 112, 800, fill=WOOD_SH, outline=INK, ow=1.4)
    ctx.rect(-10, 736, 122, 752, fill=WOOD_SH, outline=INK, ow=1.4)
    ctx.rect(28, 652, 84, 674, fill=(196, 84, 70), outline=INK, ow=1.4)
    ctx.rect(28, 652, 40, 674, fill=(214, 104, 88))
    # parapet hint bottom
    ctx.rect(-20, 884, 560, 980, fill=(210, 172, 136))
    ctx.rect(-20, 884, 560, 900, fill=(226, 196, 158))


def draw_shot2_bg(ctx, f, st):
    camX, ppm, anchor = st['camX'], st['ppm'], st['anchor']
    draw_sky(ctx, sun_xy=(452, 108))
    draw_clouds(ctx, camX * ppm * 0.08)
    draw_city(ctx, camX * ppm * 0.20, 548, 150, (176, 194, 214), seed=5)
    draw_city(ctx, camX * ppm * 0.45, 566, 92, (146, 168, 192), seed=11, windows=True)
    draw_parapet(ctx, 566, 646, camX * ppm * 0.75)

    def SX(wx, par=1.0, scale_add=0.0):
        return anchor + (wx - camX * par) * ppm * (1 + scale_add)
    # pergola (par 1.0): posts at wx 1.15 / 3.85, beam top y~150
    for wx in (1.15, 3.85):
        x = SX(wx)
        if -60 < x < DW + 60:
            draw_pergola_post(ctx, x, 138, 646, 17)
    x0, x1 = SX(1.15), SX(3.85)
    ctx.rect(min(x0, x1) - 16, 118, max(x0, x1) + 16, 140, fill=WOOD, outline=INK, ow=1.6)
    ctx.rect(min(x0, x1) - 16, 118, max(x0, x1) + 16, 128, fill=WOOD_SH)
    ctx.line([(x0, 140), (x0 + 46, 196)], WOOD_SH, 9, caps=False)
    ctx.line([(x1, 140), (x1 - 46, 196)], WOOD_SH, 9, caps=False)
    # hanging planter at wx 2.5
    px = SX(2.5)
    swing = math.radians(5 * math.sin(f * 0.16))
    if f > 243:
        swing += math.radians(13 * math.exp(-(f - 243) / 20.0) * math.sin((f - 243) * 0.45))
    anchor_pt = (px, 132)
    rope_len = 252
    pot_c = (px + math.sin(swing) * rope_len, 132 + math.cos(swing) * rope_len)
    for sgn in (-1, 1):
        rim = (pot_c[0] + sgn * 34, pot_c[1] - 14)
        ctx.line([anchor_pt, rim], (90, 70, 50), 2.6, caps=False)
    draw_pot(ctx, pot_c[0], pot_c[1] - 16, 84, 52, plant=True, seed=8, shadow=False)
    # trellis at wx 3.4
    tx = SX(3.35)
    if -80 < tx < DW + 80:
        ctx.rect(tx - 34, 330, tx + 34, 560, fill=None, outline=WOOD, ow=3)
        for i in range(4):
            ctx.line([(tx - 34, 364 + i * 52), (tx + 34, 364 + i * 52)], WOOD, 4, caps=False)
        ctx.line([(tx - 34, 330), (tx + 34, 560)], WOOD_SH, 3, caps=False)
    # mid pots par 1.0
    for (wx, sc, sd) in ((-0.6, 1.0, 3), (1.75, 0.85, 5), (3.05, 0.9, 7), (5.15, 1.0, 9)):
        x = SX(wx)
        if -90 < x < DW + 90:
            draw_pot(ctx, x, 646 - 58 * sc, 76 * sc, 56 * sc, plant=True, seed=sd)
    # bench at wx -1.3
    bx = SX(-1.3)
    if -160 < bx < DW + 60:
        ctx.rect(bx - 70, 576, bx + 70, 594, fill=WOOD, outline=INK, ow=1.6)
        ctx.rect(bx - 56, 594, bx - 42, 646, fill=WOOD_SH, outline=INK, ow=1.3)
        ctx.rect(bx + 42, 594, bx + 56, 646, fill=WOOD_SH, outline=INK, ow=1.3)
    # string lights across pergola
    draw_string_lights(ctx, (SX(1.15) - 60, 168), (SX(3.85) + 60, 158), 26, n_bulbs=7, bulb_r=4.2, phase=f * 0.05)
    # floor
    draw_floor(ctx, 646, camX * ppm)
    # wet sheen streaks
    for wx in (-0.5, 1.2, 2.9, 4.5, 5.8):
        x = SX(wx)
        if -120 < x < DW + 120:
            ctx.ellipse_rot(x, 812 + 26 * math.sin(wx * 7), 40, 5, -4, fill=(233, 216, 186))
    # foreground pots par 1.3 (big, cropped)
    for (wx, sd) in ((0.35, 13), (2.15, 15), (4.55, 17)):
        x = anchor + (wx - camX * 1.3) * ppm * 1.12
        if -140 < x < DW + 140:
            draw_pot(ctx, x, 858, 150, 104, plant=True, plant_scale=1.25, seed=sd)
    return SX


def draw_shot3_bg(ctx, f):
    draw_sky(ctx, sun_xy=(452, 108))
    draw_clouds(ctx, f * 0.03)
    draw_city(ctx, 260, 478, 150, (176, 194, 214), seed=5)
    draw_city(ctx, 520, 492, 92, (146, 168, 192), seed=11, windows=True)
    draw_parapet(ctx, 486, 606, 300)
    draw_floor(ctx, 606, 700)
    # pergola post left edge + string light
    draw_pergola_post(ctx, 26, 120, 606, 16)
    draw_string_lights(ctx, (-10, 170), (300, 140), 24, n_bulbs=4, bulb_r=4.2, phase=f * 0.05)
    draw_pot(ctx, 492, 558, 74, 54, plant=True, seed=6)
    # hero puddle
    draw_puddle(ctx, 312, 800, 158, 34)
    draw_ripples(ctx, f, 312, 800, 158, 34)
    ctx.ellipse(312, 800, 158, 34, outline=PUDDLE_ED, ow=2.0)


def draw_shot4_bg(ctx, f, st):
    draw_sky(ctx, sun_xy=(452, 100))
    draw_clouds(ctx, f * 0.02)
    draw_city(ctx, 180, 500, 150, (176, 194, 214), seed=5)
    draw_city(ctx, 430, 516, 92, (146, 168, 192), seed=11, windows=True)
    draw_parapet(ctx, 512, 636, 220)
    draw_floor(ctx, 636, 520)
    draw_string_lights(ctx, (-10, 180), (330, 150), 26, n_bulbs=5, bulb_r=4.4, phase=f * 0.05)
    draw_pot(ctx, 58, 600, 84, 60, plant=True, seed=4)
    # sunflower in big pot, right foreground
    sway = 2.5 * math.sin(f * 0.045)
    draw_pot(ctx, 430, 838, 126, 92, plant=False, shadow=True)
    draw_sunflower(ctx, (430, 852), 408, 78, turn_sx=lerp(0.40, 1.0, st['sun_turn']),
                   bloom=lerp(0.82, 1.06, st['sun_turn']),
                   tilt=lerp(-14, 2, st['sun_turn']), sway=sway)


# ---------------------------------------------------------------- frame
def render_frame(f, out_w=1080, out_h=1920, ss=2):
    buf_w, buf_h = out_w * ss, out_h * ss
    img = Image.new('RGB', (buf_w, buf_h), (240, 222, 190))
    ctx = Ctx(img, buf_w)
    if f < 120:
        P, st = pose_shot1(f)
        s = track(f, [(0, 1.0), (119, 1.08)])
        ctx.set_cam(s, 270, 470, px=8 * smooth(seg(f, 36, 119)), py=-6 * smooth(seg(f, 36, 119)))
        draw_shot1_bg(ctx, f)
        sk = draw_nia(ctx, P)
        # crane above hand
        draw_crane(ctx, st['crane'], st['crane_scale'], facing=1, pitch_deg=st['crane_pitch'],
                   flap_deg=st['flap'], folded=st['folded'])
    elif f < 300:
        P, st = pose_shot2(f)
        ctx.set_cam(1.0, DW / 2, DH / 2)
        draw_shot2_bg(ctx, f, st)
        sk = draw_nia(ctx, P)
        draw_crane(ctx, st['crane'], st['crane_scale'], facing=1, pitch_deg=st['crane_pitch'],
                   flap_deg=st['flap'], folded=0.0)
    elif f < 450:
        P, st = pose_shot3(f)
        s = track(f, [(300, 1.0), (449, 1.10)])
        shake = 0.0
        if 351 <= f < 370:
            shake = 5 * math.exp(-(f - 351) / 7.0) * math.sin((f - 351) * 2.1)
        ctx.set_cam(s, 290, 580, px=shake, py=shake * 0.6)
        draw_shot3_bg(ctx, f)
        sk = draw_nia(ctx, P)
        if 431 <= f <= 444:
            hp = sk['wr_n']
            for (ox, oy, rr) in ((-26, -14, 13), (20, -22, 10), (4, 8, 8)):
                a = 1 - abs(f - 437) / 8
                star4(ctx, hp[0] + ox, hp[1] + oy - 18, rr * max(0.2, a), rot=f * 0.1)
        draw_splash(ctx, f, 352, 782)
        draw_crane(ctx, st['crane'], st['crane_scale'], facing=1, pitch_deg=st['crane_pitch'],
                   flap_deg=st['flap'], folded=st['folded'])
        draw_whoa(ctx, f, sk['head_c'])
    else:
        P, st = pose_shot4(f)
        s = track(f, [(450, 1.02), (545, 1.08), (599, 1.16)])
        ctx.set_cam(s, 292, 480)
        draw_shot4_bg(ctx, f, st)
        sk = draw_nia(ctx, P)
        # tiny second crane in sunflower pot
        if st['wake'] > 0.02:
            draw_crane(ctx, st['crane2'], 34.0, facing=-1, pitch_deg=6,
                       flap_deg=st['c2flap'], folded=1 - smooth(seg(f, 548, 560)))
            if pulse(f, 545, 6) > 0.3:
                star4(ctx, 424, st['crane2'][1] - 28, 13, rot=f * 0.15)
        draw_crane(ctx, st['crane'], st['crane_scale'], facing=st.get('facing', 1),
                   pitch_deg=st['crane_pitch'], flap_deg=st['flap'], folded=st['folded'])
        if st['boop'] > 0.3:
            star4(ctx, 238, 426, 17 * st['boop'] + 4, rot=f * 0.2)
            star4(ctx, 220, 448, 10 * st['boop'] + 3, rot=-f * 0.15)
    draw_caption(ctx, f)
    if ss == 1 and (out_w, out_h) == (DW, DH):
        return img
    return img.resize((out_w, out_h), Image.LANCZOS)


def _render_range(args):
    (frames, outdir, out_w, out_h, ss) = args
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    for fr in frames:
        path = os.path.join(outdir, f'frame_{fr:04d}.png')
        if os.path.exists(path):
            continue
        render_frame(fr, out_w, out_h, ss).save(path)
    return (frames[0], frames[-1], time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', help='comma list, e.g. 10,60,180')
    ap.add_argument('--range', nargs=2, type=int, help='start end (exclusive)')
    ap.add_argument('--out', default='renders/ep-001/frames2d')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--height', type=int, default=1920)
    ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--probe', help='comma frames: print skeleton landmarks, no render')
    a = ap.parse_args()
    if a.probe:
        for fr in [int(x) for x in a.probe.split(',')]:
            if fr < 120:
                P, st = pose_shot1(fr)
            elif fr < 300:
                P, st = pose_shot2(fr)
            elif fr < 450:
                P, st = pose_shot3(fr)
            else:
                P, st = pose_shot4(fr)
            sk = skeleton(P)
            print(fr, 'head', tuple(round(v) for v in sk['head']),
                  'wr_n', tuple(round(v) for v in sk['wr_n']),
                  'wr_f', tuple(round(v) for v in sk['wr_f']),
                  'an_n', tuple(round(v) for v in sk['an_n']),
                  'an_f', tuple(round(v) for v in sk['an_f']),
                  'crane', tuple(round(v) for v in st['crane']))
        return
    if a.frames:
        frames = [int(x) for x in a.frames.split(',')]
    elif a.range:
        frames = list(range(a.range[0], a.range[1]))
    else:
        frames = [10, 60, 180, 260, 340, 400, 480, 560]
    frames = sorted(set(frames))
    if a.workers > 1 and len(frames) > 4:
        import multiprocessing as mp
        n = a.workers
        per = math.ceil(len(frames) / n)
        chunks = [frames[i:i + per] for i in range(0, len(frames), per)]
        with mp.Pool(n) as pool:
            res = pool.map(_render_range, [(c, a.out, a.width, a.height, a.ss) for c in chunks])
        print('done', res)
    else:
        print(_render_range((frames, a.out, a.width, a.height, a.ss)))


if __name__ == '__main__':
    main()
