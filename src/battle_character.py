"""Battle rigs for ep-002: Mira (hero) and the Storm Warden.

Same construction doctrine as ep-001's character.py: sampled smooth-curve
polygons (no faceted hero silhouettes except deliberate energy/paper
edges), ellipsoid surface-attached faces via character.Head with
silhouette-clipped feature layer, 2-bone IK limbs from timeline.py,
analytic lag for hair/cape.  Fighters are drawn in canonical
facing-right local space; the renderer flips the warden's sprite.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw
import timeline as tl
import character as ch
from character import Drawer, C, sh, catmull_closed, limb_poly, rot

SS = 2
INK = ch.INK

HERO_PAL = dict(ch.PAL)
WARD = {
    "armor": (72, 82, 122), "armor_dk": (50, 58, 92), "armor_lt": (128, 142, 178),
    "cape": (38, 46, 88), "cape_dk": (28, 34, 68), "steel": (168, 178, 198),
    "skin": (196, 164, 148), "skin_sh": (164, 132, 122),
    "eye_glow": (120, 230, 255), "boot": (54, 60, 86), "trim": (210, 180, 96),
}


def WC(name, f=1.0, a=255):
    r, g, b = sh(WARD[name], f)
    return (r, g, b, a)


def head_pose(kind, f):
    if kind == "hero":
        yaw = tl.catmull_scalar([(0, 30), (95, 50), (185, 42), (318, 46), (405, 44), (512, 40), (599, 12)], f, (0, 65))
        pitch = tl.catmull_scalar([(0, 10), (95, -14), (185, 16), (348, 20), (405, -6), (512, -8), (560, 14), (599, 2)], f, (-30, 30))
        roll = tl.catmull_scalar([(0, 3), (318, -7), (340, 9), (512, -5), (599, 0)], f, (-12, 12))
    else:
        yaw = tl.catmull_scalar([(0, 26), (185, 34), (405, 30), (512, 28), (599, 24)], f, (0, 60))
        pitch = tl.catmull_scalar([(0, -4), (405, -8), (512, -2), (560, 26), (599, 32)], f, (-20, 38))
        roll = tl.catmull_scalar([(0, 0), (512, -4), (599, 6)], f, (-10, 10))
    return yaw, pitch, roll


def simple_hand(dr, wrist, fore_dir, mode, skin_fill, dark=1.0):
    d = fore_dir
    p = (-d[1], d[0])
    tip = (wrist[0] + d[0] * 30, wrist[1] + d[1] * 30)
    palm = [(wrist[0] + p[0] * 16, wrist[1] + p[1] * 16), (wrist[0] - p[0] * 16, wrist[1] - p[1] * 16),
            (tip[0] - p[0] * 19, tip[1] - p[1] * 19), (tip[0] + p[0] * 19, tip[1] + p[1] * 19)]
    dr.poly(palm, fill=skin_fill, smooth=3)
    if mode == "fist":
        c = (tip[0] + d[0] * 8, tip[1] + d[1] * 8)
        dr.ellipse(c, 20, 18, fill=skin_fill, outline=None)
        for s in (-12, 0, 12):
            dr.ellipse((tip[0] + p[0] * s + d[0] * 16, tip[1] + p[1] * s + d[1] * 16), 8.5, 10, fill=skin_fill, outline=None)
    elif mode == "open":
        for s in (-15, -5, 5, 15):
            base = (tip[0] + p[0] * s, tip[1] + p[1] * s)
            end = (base[0] + d[0] * 30 + p[0] * s * 0.22, base[1] + d[1] * 30 + p[1] * s * 0.22)
            w = perp2(base, end)
            dr.poly([(base[0] + w[0] * 5, base[1] + w[1] * 5), (base[0] - w[0] * 5, base[1] - w[1] * 5),
                     (end[0] - w[0] * 3.6, end[1] - w[1] * 3.6), (end[0] + w[0] * 3.6, end[1] + w[1] * 3.6)],
                    fill=skin_fill, outline=None, smooth=2)
    else:  # grip: curled bumps over the held prop
        for s in (-12, 0, 12):
            dr.ellipse((tip[0] + p[0] * s + d[0] * 4, tip[1] + p[1] * s + d[1] * 4), 10, 12, fill=skin_fill, outline=None)
        dr.ellipse((tip[0] + p[0] * 20, tip[1] + p[1] * 8), 9, 13, fill=skin_fill, outline=None)


def perp2(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1.0
    return (-dy / d, dx / d)


def hand_mode_hero(f, which):
    if which == "far":
        return "grip" if f >= 545 else "fist"
    if 302 <= f <= 338:
        return "fist"
    if 398 <= f <= 468:
        return "open"
    return "grip"


def draw_boot(dr, ankle, ang_deg, kind, dark=1.0):
    a = math.radians(ang_deg)
    d = (math.cos(a), math.sin(a))
    p = (-d[1], d[0])
    L = 62 if kind == "warden" else 56
    heel = (ankle[0] - d[0] * 12, ankle[1] - d[1] * 12)
    toe = (ankle[0] + d[0] * L, ankle[1] + d[1] * L - 4)
    body = [(heel[0] - p[0] * 5, heel[1] - p[1] * 5 + 30), (toe[0] + p[0] * 7, toe[1] + p[1] * 17),
            (toe[0] - p[0] * 14, toe[1] - p[1] * 15), (heel[0] - p[0] * 16, heel[1] - p[1] * 13)]
    if kind == "warden":
        dr.poly(body, fill=WC("boot", dark), smooth=3)
        sole = [(toe[0] + p[0] * 8, toe[1] + p[1] * 16), (toe[0] - p[0] * 15, toe[1] - p[1] * 16),
                (heel[0] - p[0] * 17, heel[1] - p[1] * 14 - 3), (heel[0] - p[0] * 6, heel[1] - p[1] * 5 - 4)]
        dr.poly(sole, fill=WC("armor_dk", dark), outline=None)
    else:
        dr.poly(body, fill=C("shoe", dark), smooth=3)
        sole = [(toe[0] + p[0] * 7, toe[1] + p[1] * 16), (toe[0] - p[0] * 14, toe[1] - p[1] * 15),
                (heel[0] - p[0] * 16, heel[1] - p[1] * 13 - 3), (heel[0] - p[0] * 5, heel[1] - p[1] * 4 - 4)]
        dr.poly(sole, fill=C("coral", dark), outline=None)


def shoe_angle(foot_up, shin_dir_up):
    """Toe-down in swing/air (foot raised), flat when planted."""
    base = -38.0 if foot_up > 70 else (-16.0 if foot_up > 12 else 0.0)
    return base


def draw_leg2(dr, st, which, kind, dark):
    P = st["props"]
    hip = st["hip"]
    fl = st["foot_local"][which]
    ankle = (fl[0], fl[1] + 28)
    knee = tl.ik2(hip[0], hip[1], ankle[0], ankle[1], P["thigh"], P["shin"], bend_sign=1)
    w1 = 58 * P["scale"]; w2 = 40 * P["scale"]
    if kind == "hero":
        dr.poly(limb_poly(hip, knee, w1, w2 * 0.85), fill=C("leg", dark), smooth=2)
        dr.poly(limb_poly(knee, ankle, w2 * 0.85, 26), fill=C("leg", dark * 0.98), smooth=2)
        dr.ellipse(knee, 20, 20, fill=C("leg", dark), outline=None)
    else:
        dr.poly(limb_poly(hip, knee, w1, w2), fill=WC("armor_dk", dark), smooth=2)
        dr.poly(limb_poly(knee, ankle, w2, 30), fill=WC("boot", dark), smooth=2)
        dr.ellipse(knee, 22, 22, fill=WC("armor_lt", dark * 0.9), outline=None)
        dr.ellipse(knee, 11, 11, fill=WC("trim", dark), outline=None)
    dr.ellipse(hip, 28 * P["scale"], 28 * P["scale"], fill=C("leg", dark) if kind == "hero" else WC("armor_dk", dark), outline=None)
    draw_boot(dr, ankle, shoe_angle(fl[1], 0), kind, dark)
    return knee


def draw_arm2(dr, st, which, kind, dark, mode, blade=False):
    P = st["props"]
    sh = st["shoulder_near" if which == "near" else "shoulder_far"]
    el = st["elbow_near" if which == "near" else "elbow_far"]
    wr = st["hand_near" if which == "near" else "hand_far"]
    dx, dy = wr[0] - el[0], wr[1] - el[1]
    dl = math.hypot(dx, dy) or 1.0
    fdir = (dx / dl, dy / dl)
    if kind == "hero":
        dr.poly(limb_poly(sh, el, 54, 43), fill=C("coat", dark), smooth=2)
        dr.poly(limb_poly(el, wr, 41, 31), fill=C("coat", dark * 0.97), smooth=2)
        dr.ellipse(el, 22, 22, fill=C("coat", dark), outline=None)
        dr.ellipse(sh, 28, 28, fill=C("coat", dark), outline=None)
        cuff = (el[0] + fdir[0] * (dl - 26), el[1] + fdir[1] * (dl - 26))
        dr.poly(limb_poly(cuff, wr, 30, 27), fill=C("cream", dark), outline=None)
        simple_hand(dr, wr, fdir, mode, C("skin", dark), dark)
    else:
        dr.poly(limb_poly(sh, el, 60, 48), fill=WC("armor", dark), smooth=2)
        dr.poly(limb_poly(el, wr, 46, 36), fill=WC("armor_dk", dark), smooth=2)
        dr.ellipse(el, 24, 24, fill=WC("armor_lt", dark * 0.85), outline=None)
        # gauntlet fist (grips the blade handle)
        simple_hand(dr, wr, fdir, "fist", WC("steel", dark), dark)
        if which == "near":
                # pauldron layered over shoulder
            for r, col in ((46, "armor_lt"), (36, "armor"), (25, "trim")):
                dr.ellipse(sh, r * (0.9 if col != "trim" else 0.55), r * 0.8, fill=WC(col, dark),
                           outline=INK if col == "armor_lt" else None)
    return wr, fdir


def draw_blade(dr, hand, angle_deg, length):
    if length < 8:
        return
    a = math.radians(angle_deg)
    d = (math.cos(a), math.sin(a))
    p = (-d[1], d[0])
    base = (hand[0] - d[0] * 26, hand[1] - d[1] * 26)
    tip = (hand[0] + d[0] * length, hand[1] + d[1] * length)
    # glow underlay
    glow = [(base[0] + p[0] * 15, base[1] + p[1] * 15), (base[0] - p[0] * 15, base[1] - p[1] * 15),
            (tip[0] - p[0] * 4, tip[1] - p[1] * 4), (tip[0] + p[0] * 4, tip[1] + p[1] * 4)]
    dr.d.polygon(dr.P(glow), fill=(110, 200, 255, 90))
    core = [(base[0] + p[0] * 8, base[1] + p[1] * 8), (base[0] - p[0] * 8, base[1] - p[1] * 8),
            (tip[0] - p[0] * 1.5, tip[1] - p[1] * 1.5), (tip[0] + p[0] * 1.5, tip[1] + p[1] * 1.5)]
    dr.d.polygon(dr.P(core), fill=(205, 242, 255, 255), outline=(52, 74, 110, 255), width=2)
    # guard + handle (under the gauntlet fist drawn earlier — redrawn grip band)
    dr.line(dr.P([(hand[0] - d[0] * 18, hand[1] - d[1] * 18), (hand[0] + d[0] * 8, hand[1] + d[1] * 8)]),
            (30, 26, 44, 255), width=int(13 * SS))


def _twin_tail(dr, head_c, side, yaw, sway, dark):
    cosf = math.cos(math.radians(yaw * 0.55))
    base = (head_c[0] + side * (100 * cosf + 4), head_c[1] + 34)
    tip = (base[0] + side * 66 + sway * 0.6, base[1] - 196 - abs(sway) * 0.2)
    mid = (base[0] + side * 58 + sway * 0.85, base[1] - 98)
    curve = []
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        curve.append(((1-t)*(1-t)*base[0] + 2*(1-t)*t*mid[0] + t*t*tip[0],
                      (1-t)*(1-t)*base[1] + 2*(1-t)*t*mid[1] + t*t*tip[1]))
    wdt = [20, 21, 17, 11, 3]
    dr.poly([(q[0]-w, q[1]) for q, w in zip(curve, wdt)] + [(q[0]+w, q[1]) for q, w in zip(curve, wdt)][::-1],
            fill=C("hair", dark), smooth=3)
    for sg in (-1, 1):
        dr.poly([(base[0], base[1] + 4), (base[0] + sg * 24, base[1] - 6), (base[0] + sg * 4, base[1] - 13)],
                fill=C("coral"))
    dr.ellipse(base, 9, 9, fill=C("coral_dk"))


def draw_figher(st, kind):
    P = st["props"]; S = P["scale"]
    f = st["frame"]
    hip, chest, neck = st["hip"], st["chest"], st["neck"]
    lean = st["lean"]; lag = st["lag"]
    yaw, pitch, roll = head_pose(kind, f)
    hrx, hry, hrz = (92, 112, 88) if kind == "hero" else (104, 126, 98)
    head_c = (neck[0] + 8, neck[1] + hry * 0.72)
    # bounds
    pts = [hip, chest, neck, st["hand_near"], st["hand_far"], st["elbow_near"], st["elbow_far"],
           (st["foot_local"]["near"][0], st["foot_local"]["near"][1] + 30),
           (st["foot_local"]["far"][0], st["foot_local"]["far"][1] + 30),
           (head_c[0] - 240, head_c[1] + 170), (head_c[0] + 240, head_c[1] - 150)]
    if kind == "warden":
        pts.append((head_c[0] - 330, head_c[1] - 240))  # cape sweep
        pts.append((head_c[0] - 120, neck[1] - 320))
    minx = min(p[0] for p in pts) - 130; maxx = max(p[0] for p in pts) + 130
    miny = min(p[1] for p in pts) - 110; maxy = max(p[1] for p in pts) + 110
    Wd, Hd = int(maxx - minx), int(maxy - miny)
    origin = (-minx, maxy)
    img = Image.new("RGBA", (Wd * SS, Hd * SS), (0, 0, 0, 0))
    dr = Drawer(img, origin)
    head = ch.Head(head_c, yaw, pitch, roll)
    head.rx, head.ry, head.rz = hrx, hry, hrz
    out = head.outline(40)
    sway = max(-50.0, min(50.0, lag[0] * 0.5 - lag[1] * 0.25 + st.get("root_lag_x", 0) * 1.2))

    if kind == "warden":
        # cape: torn storm-cloak streaming behind (-x local), lag + flare
        cf = st.get("cape_flare", 0.8)
        top = (chest[0] - 30, chest[1] + 30)
        hem_far = (top[0] - (300 + cf * 130) + sway * 0.7, top[1] - (150 + cf * 130) - abs(sway) * 0.3)
        hem_near = (top[0] - (240 + cf * 90) + sway * 0.5, hip[1] - 190 - cf * 60)
        cape_pts = [top, (hip[0] - 60, hip[1] + 40), hem_near,
                    (hem_near[0] - 46, hem_near[1] - 52), (hem_near[0] - 96, hem_near[1] + 6),
                    hem_far, (top[0] - 130, top[1] - 60)]
        dr.poly(cape_pts, fill=WC("cape"), smooth=3)
        dr.poly(cape_pts[:3] + [cape_pts[-1]], fill=WC("cape_dk"), outline=None, smooth=2)

    if kind == "hero":
        _twin_tail(dr, head_c, -1, yaw, sway * 0.8, 0.82)

    # far arm + legs
    draw_arm2(dr, st, "far", kind, 0.82, hand_mode_hero(f, "far") if kind == "hero" else "fist")
    draw_leg2(dr, st, "far", kind, 0.84)
    draw_leg2(dr, st, "near", kind, 1.0)

    # torso
    def side_pt(base, halfw):
        a = math.radians(lean)
        px, py = math.cos(a), -math.sin(a)
        return (base[0] + px * halfw, base[1] + py * halfw), (base[0] - px * halfw, base[1] - py * halfw)
    waist = (hip[0] + (chest[0] - hip[0]) * 0.3, hip[1] + (chest[1] - hip[1]) * 0.3)
    if kind == "hero":
        ch_r, ch_l = side_pt(chest, 66 * S); wa_r, wa_l = side_pt(waist, 57 * S); hi_r, hi_l = side_pt(hip, 61 * S)
        dr.poly([ch_l, ch_r, wa_r, hi_r, hi_l, wa_l], fill=C("coat"), smooth=4)
        flare = st.get("flare", 0.3)
        hem_y = hip[1] - 104 - flare * 26; hem_hw = 70 + flare * 52
        a = math.radians(lean); px, py = math.cos(a), -math.sin(a)
        hem_r = (hip[0] + px * hem_hw + 8 * flare, hem_y); hem_l = (hip[0] - px * hem_hw - 8 * flare, hem_y - 6)
        dr.poly([wa_l, wa_r, (hem_r[0], hem_r[1] + 76), hem_r, hem_l, (hem_l[0], hem_l[1] + 76)], fill=C("coat"), smooth=4)
        dr.poly([wa_l, waist, (hem_l[0] + 30, hem_l[1] + 52), hem_l], fill=C("coat_sh"), outline=None, smooth=3)
        dr.line([hem_l, ((hem_l[0] + hem_r[0]) / 2, hem_y - 8), hem_r], C("coat_dk"), width=7)
        dr.poly([(neck[0] - 27, neck[1] + 6), (neck[0] + 31, neck[1] + 10), (chest[0] + 6, chest[1] - 68)], fill=C("cream"), smooth=2)
        dr.line([(chest[0] + 8, chest[1] - 42), (waist[0] + 6, waist[1] - 20)], INK, width=4)
    else:
        ch_r, ch_l = side_pt(chest, 82 * S); wa_r, wa_l = side_pt(waist, 68 * S); hi_r, hi_l = side_pt(hip, 72 * S)
        dr.poly([ch_l, ch_r, wa_r, hi_r, hi_l, wa_l], fill=WC("armor"), smooth=4)
        # chest plate shading + centre ridge + segment lines
        dr.poly([wa_l, waist, (hip[0] - 10, hip[1] - 30), hi_l], fill=WC("armor_dk"), outline=None, smooth=3)
        dr.line([(chest[0] + 4, chest[1] - 30), (waist[0] + 2, waist[1] - 10)], WC("armor_lt"), width=6)
        for t in (0.35, 0.55, 0.75):
            y1 = chest[1] + (waist[1] - chest[1]) * t
            x1 = chest[0] + (waist[0] - chest[0]) * t
            l_, r_ = side_pt((x1, y1), 74 * S * (1 - t * 0.15))
            dr.line([l_, r_], WC("armor_dk"), width=4)
        # core gem at chest (glow pulses with warden glow)
        gl = st.get("glow", 1.0)
        gem_c = (chest[0] + 10, chest[1] - 36)
        dr.ellipse(gem_c, 17, 21, fill=(140, 225, 255, int(140 + 90 * min(1, gl / 2))), outline=WC("trim"))
        # tassets (armour skirt flaps)
        for sgn, base_pt in ((1, hi_r), (-1, hi_l)):
            dr.poly([base_pt, (base_pt[0] + sgn * 26, base_pt[1] - 96), (base_pt[0] + sgn * 58, base_pt[1] - 88),
                     (base_pt[0] + sgn * 40, base_pt[1] - 8)], fill=WC("armor_dk"), smooth=2)

    # neck
    nf = C("skin") if kind == "hero" else WC("skin")
    dr.poly([(neck[0] - 18, neck[1] - 8), (neck[0] + 18, neck[1] - 8),
             (head_c[0] + 15, head_c[1] - 70), (head_c[0] - 15, head_c[1] - 70)], fill=nf)

    if kind == "hero":
        _twin_tail(dr, head_c, 1, yaw, sway, 1.0)
        # back hair mass (yaw-shifted, strand-tipped)
        shift = -math.sin(math.radians(yaw)) * 34
        hc = (head_c[0] + shift, head_c[1])
        bh = [(hc[0] - 98, hc[1] + 84), (hc[0] - 106, hc[1] - 26), (hc[0] - 90, neck[1] - 24),
              (hc[0] - 60, neck[1] - 52), (hc[0] - 28, neck[1] - 32), (hc[0] + 4, neck[1] - 56),
              (hc[0] + 34, neck[1] - 32), (hc[0] + 64, neck[1] - 52), (hc[0] + 92, neck[1] - 24),
              (hc[0] + 106, hc[1] - 26), (hc[0] + 98, hc[1] + 84), (hc[0] + 52, hc[1] + 108), (hc[0] - 52, hc[1] + 108)]
        dr.poly(bh, fill=C("hair_sh"), smooth=3)
        for sx_ in (-56, -16, 26, 60):
            dr.line([(hc[0] + sx_, hc[1] + 58), (hc[0] + sx_ * 0.92, neck[1] - 16)], C("hair_hi", 0.55), width=3.5)
    else:
        # helm back mass / hood
        shift = -math.sin(math.radians(yaw)) * 26
        hc = (head_c[0] + shift, head_c[1])
        bh = [(hc[0] - 108, hc[1] + 66), (hc[0] - 118, hc[1] - 30), (hc[0] - 98, neck[1] - 34),
              (hc[0] + 98, neck[1] - 34), (hc[0] + 118, hc[1] - 30), (hc[0] + 108, hc[1] + 66),
              (hc[0] + 56, hc[1] + 104), (hc[0] - 56, hc[1] + 104)]
        dr.poly(bh, fill=WC("armor_dk"), smooth=3)

    # head base + ears (hero)
    skin_fill = C("skin") if kind == "hero" else WC("skin")
    dr.poly(out, fill=skin_fill, smooth=2)
    if kind == "hero":
        def ear(u):
            pts = head.patch(u, -4, [(12 * math.cos(t), 16 * math.sin(t)) for t in [i * math.pi / 5 for i in range(10)]])
            dr.disc_patch(pts, C("skin"))
            inner = head.patch(u, -4, [(6 * math.cos(t), 8 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]])
            dr.disc_patch(inner, C("skin_sh"), outline=None)
        if yaw < 22:
            ear(-84); ear(84)
        else:
            ear(-84)

    # ---- features on clipped layer
    feat = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fdr = Drawer(feat, origin)
    if kind == "hero":
        eye_o = st.get("eye_open", 1.0)
        for s in (-1, 1):
            eu, ev = s * 38, 4
            gu = eu + st.get("gaze_x", 0.6) * 5
            gv = ev + st.get("gaze_y", 0.3) * 4
            if eye_o > 0.22:
                ew, eh = 19.0, 21.5 * min(1.25, eye_o)
                white = [head.surf(eu + ew * math.cos(t), ev + eh * math.sin(t), 3.0) for t in [i * 2 * math.pi / 14 for i in range(14)]]
                fdr.disc_patch(white, (250, 246, 238, 255))
                iris = head.patch(gu, gv, [(12.5 * math.cos(t), 15.0 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]], off=4.2)
                fdr.disc_patch(iris, C("eye"))
                pup = head.patch(gu, gv, [(6 * math.cos(t), 7.5 * math.sin(t)) for t in [i * math.pi / 3 for i in range(6)]], off=5.0)
                fdr.disc_patch(pup, (26, 18, 14, 255), outline=None)
                hl = head.patch(gu + 3.5, gv + 5, [(3 * math.cos(t), 3 * math.sin(t)) for t in [i * math.pi / 3 for i in range(6)]], off=5.6)
                fdr.disc_patch(hl, (255, 250, 235, 255), outline=None)
                lid = [head.surf(eu + ew * math.cos(math.pi - t * math.pi), ev + eh * 0.92 * math.sin(t * math.pi) + 2, 4.4) for t in [i / 8 for i in range(9)]]
                fdr.line(lid, INK, width=5.5)
            else:
                lid = [head.surf(eu + 15 * math.cos(math.pi - t * math.pi), ev - 4 + 7 * math.sin(t * math.pi), 4.2) for t in [i / 8 for i in range(9)]]
                fdr.line(lid, INK, width=5)
            br = st.get("brow_raise", 0.3) * 11
            inner_v = ev + 42 + br - st.get("brow_tense", 0.3) * 9
            outer_v = ev + 37 + br + st.get("brow_tense", 0.3) * 5
            brow = []
            for t in (0, 0.33, 0.66, 1.0):
                uu = (eu - s * 17) * (1 - t) + (eu + s * 16) * t
                vv = inner_v * (1 - t) + outer_v * t + 4 * math.sin(t * math.pi)
                brow.append(head.surf(uu, vv, 4.4))
            fdr.line(brow, C("hair_sh"), width=6)
        fdr.line([head.surf(1, -15, 4.8), head.surf(5, -25, 5.0)], C("skin_sh"), width=3.5)
        smile, opn = st.get("mouth_smile", 0.3), st.get("mouth_open", 0.1)
        if opn > 0.12:
            up = [head.surf(2 - 15 + 30 * t, -50 - (1 - (2 * t - 1) ** 2) * (3 + smile * 4), 4.6) for t in [i / 8 for i in range(9)]]
            lo = [head.surf(2 - 13 + 26 * t, -52 - opn * 15 - (1 - (2 * t - 1) ** 2) * 3, 4.6) for t in [i / 8 for i in range(9)]]
            fdr.disc_patch(up + lo[::-1], C("mouth"), outline=INK, width=3.5)
        else:
            mpts = [head.surf(2 - 18 + 36 * t, -50 - (1 - (2 * t - 1) ** 2) * (2 + smile * 9), 4.6) for t in [i / 8 for i in range(9)]]
            fdr.line(mpts, C("mouth"), width=5)
        if f > 540:  # blush strokes in the calm ending
            b = min(1.0, (f - 540) / 30.0)
            mix = tuple(int(ch.PAL["skin"][k] * (1 - 0.7 * b) + ch.PAL["blush"][k] * 0.7 * b) for k in range(3)) + (255,)
            for s in (-1, 1):
                for k in (-1, 0, 1):
                    fdr.line([head.surf(s * 46 + k * 8, -21, 4.0), head.surf(s * 55 + k * 8, -31, 4.0)], mix, width=3.5)
    else:
        # warden: glowing slanted eyes under the helm (tangent patches)
        gl = st.get("glow", 1.0)
        for s in (-1, 1):
            eu, ev = s * 40, 10
            glow_patch = head.patch(eu, ev, [(21 * math.cos(t), 10 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]], off=3.4)
            fdr.disc_patch(glow_patch, (110, 210, 255, int(70 + 60 * min(1, gl))), outline=None)
            eye = head.patch(eu, ev + 2, [(15 * math.cos(t), 6.5 * math.sin(t) - abs(t - math.pi) * 0) for t in [i * math.pi / 4 for i in range(8)]], off=4.6)
            # slant: inner end lower (angry) via explicit patch points
            eye = [head.surf(eu - 15 + 30 * t, ev + 5 - 7 * t * (1 if s > 0 else -1) * -1, 4.6) for t in (0, .25, .5, .75, 1.0)]
            eye_lo = [head.surf(eu - 15 + 30 * t, ev - 4 - 7 * t * (1 if s > 0 else -1) * -1, 4.6) for t in (1.0, .75, .5, .25, 0)]
            fdr.disc_patch(eye + eye_lo, (190, 245, 255, 255), outline=None)
        # mouth: grim line, softens to a grin when bowed
        grin = tl.smooth01((f - 545) / 40.0)
        mpts = [head.surf(2 - 16 + 32 * t, -52 + (1 - (2 * t - 1) ** 2) * (-2 - grin * 7), 4.6) for t in [i / 8 for i in range(9)]]
        fdr.line(mpts, (52, 40, 48, 255), width=4)
    _mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(_mask).polygon(dr.P(out), fill=255)
    feat.putalpha(Image.composite(feat.split()[3], Image.new("L", img.size, 0), _mask))
    img.alpha_composite(feat)

    if kind == "hero":
        # bangs along the surface + crown from the true silhouette
        hairline = []
        for i in range(15):
            u = -88 + i * (176 / 14)
            notch = 13 * max(0.0, 1 - abs(u + 36) / 16) + 11 * max(0.0, 1 - abs(u - 32) / 15)
            hairline.append(head.surf(u, 70 - 9 * abs(u) / 88 - notch, 5.2))
        sil = head.outline(40)
        top_arc = [(head_c[0] + (q[0] - head_c[0]) * 1.05, head_c[1] + (q[1] - head_c[1]) * 1.05 + 5) for q in sil[:21]]
        dr.poly(hairline + top_arc, fill=C("hair"), smooth=1)
        for (u0, v0, u1, v1) in ((-52, 78, -18, 66), (14, 84, 46, 70)):
            strip = [head.surf(u0, v0, 6.2), head.surf(u1, v1, 6.2), head.surf(u1 + 7, v1 - 12, 6.2), head.surf(u0 + 7, v0 - 12, 6.2)]
            dr.disc_patch(strip, C("hair_hi"), outline=None)
        if yaw < 30:
            for s in (-1, 1):
                base = head.surf(s * 76, 34, 5.4)
                tip = (base[0] + s * 10 + sway * 0.35, base[1] - 106)
                mid = (base[0] + s * 16 + sway * 0.5, base[1] - 62)
                pts2 = []
                for t in (0, 0.3, 0.6, 0.85, 1.0):
                    pts2.append(((1-t)*(1-t)*base[0] + 2*(1-t)*t*mid[0] + t*t*tip[0],
                                 (1-t)*(1-t)*base[1] + 2*(1-t)*t*mid[1] + t*t*tip[1]))
                wdt = [13, 14, 11, 7, 2]
                dr.poly([(q[0]-w, q[1]) for q, w in zip(pts2, wdt)] + [(q[0]+w, q[1]) for q, w in zip(pts2, wdt)][::-1],
                        fill=C("hair", 0.9 if s < 0 else 1.0), smooth=2)
        # ahoge
        ah_base = head.surf(-6, 98, 5.0)
        ah_tip = (ah_base[0] + 30 + sway * 0.5, ah_base[1] + 44)
        ah_mid = (ah_base[0] + 6, ah_base[1] + 36)
        ac = [((1-t)*(1-t)*ah_base[0] + 2*(1-t)*t*ah_mid[0] + t*t*ah_tip[0],
               (1-t)*(1-t)*ah_base[1] + 2*(1-t)*t*ah_mid[1] + t*t*ah_tip[1]) for t in (0, 0.33, 0.66, 1.0)]
        aw = [6.5, 5.2, 3.6, 1.6]
        dr.poly([(q[0]-w, q[1]) for q, w in zip(ac, aw)] + [(q[0]+w, q[1]) for q, w in zip(ac, aw)][::-1],
                fill=C("hair"), outline=None, smooth=2)
    else:
        # helm front frame: brow band + cheek guards + crest + back-swept fins.
        # (drawn over the head edges, leaving the face oval open)
        brow_band = [head.surf(-74, 44, 7.0), head.surf(-30, 56, 7.0), head.surf(20, 56, 7.0), head.surf(72, 42, 7.0),
                     head.surf(62, 24, 7.0), head.surf(14, 36, 7.0), head.surf(-32, 36, 7.0), head.surf(-66, 24, 7.0)]
        dr.disc_patch(brow_band, WC("armor_lt"))
        dr.line([head.surf(-62, 40, 7.6), head.surf(0, 50, 7.6), head.surf(62, 40, 7.6)], WC("trim"), width=5)
        for s in (-1, 1):
            guard = [head.surf(s * 80, 26, 6.4), head.surf(s * 86, -30, 6.4), head.surf(s * 66, -66, 6.4),
                     head.surf(s * 48, -24, 6.4), head.surf(s * 56, 14, 6.4)]
            dr.disc_patch(guard, WC("armor"))
            # back-swept fin/horn from the helm side
            fb = head.surf(s * 66, 58, 6.0)
            dr.poly([(fb[0], fb[1]), (fb[0] - s * 74 - 30, fb[1] + 34), (fb[0] - s * 30, fb[1] - 16)],
                    fill=WC("armor_lt"), smooth=2)
        # centre crest spike
        crest_b = head.surf(0, 100, 6.0)
        dr.poly([(crest_b[0] - 14, crest_b[1] + 2), (crest_b[0] - 84, crest_b[1] + 66), (crest_b[0] - 30, crest_b[1] - 6),
                 (crest_b[0] + 16, crest_b[1] + 12)], fill=WC("trim"), smooth=2)

    # near arm (front) — blade drawn before the gauntlet grip closes over it
    if kind == "warden":
        wr, fdir = draw_arm2(dr, st, "near", kind, 1.0, "fist")
        draw_blade(dr, st["hand_near"], st.get("blade_angle", 0), st.get("blade_len", 0))
        # grip band over handle (fingers wrap)
        dr.ellipse(st["hand_near"], 17, 15, fill=WC("steel"), outline=None)
    else:
        draw_arm2(dr, st, "near", kind, 1.0, hand_mode_hero(f, "near"))

    anchor = (origin[0] * SS, origin[1] * SS)
    return img, anchor, Wd, Hd
