"""Mira rig: code-authored 2.5D character sprite, drawn per frame.

Honours the skill's hard rules in miniature:
 * Face features live on an ellipsoid head surface (skill s3): every
   feature point is solved on the ellipsoid plus a small offset along
   the local surface normal, then rotated by head yaw/pitch and
   projected.  No camera-facing cheat plane.  Iris/blush are tangent
   patches so they foreshorten with the surface.
 * Silhouettes are sampled from smooth curves (no faceted hero shapes);
   the paper star (in renderer.py) deliberately keeps crisp origami
   facets, which the skill permits for paper.
 * Secondary motion (pigtails, ahoge, backpack) is analytic lag sampled
   from the pose history -- a pure function of frame, no accumulation.
Sprites are drawn supersampled (SS=2) and downscaled by the renderer.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw
import timeline as tl

SS = 2
INK = (34, 30, 52, 255)
PAL = {
    "skin": (240, 194, 152), "skin_sh": (214, 158, 118),
    "hair": (23, 94, 99), "hair_sh": (14, 62, 69), "hair_hi": (63, 167, 160),
    "coat": (242, 169, 59), "coat_sh": (210, 133, 34), "coat_dk": (176, 106, 28),
    "cream": (255, 243, 220), "leg": (46, 58, 92), "leg_sh": (34, 43, 70),
    "shoe": (255, 243, 220), "coral": (255, 107, 87), "coral_dk": (224, 84, 66),
    "pack": (42, 127, 127), "pack_dk": (31, 96, 102),
    "eye": (122, 74, 33), "mouth": (122, 59, 52), "tongue": (232, 122, 112),
    "blush": (244, 138, 107),
}


def sh(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def C(name, f=1.0, a=255):
    r, g, b = sh(PAL[name], f)
    return (r, g, b, a)


def catmull_closed(pts, samples=4):
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t +
                                    (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 +
                                    (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                             for k in (0, 1)))
    return out


def perp(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1.0
    return (-dy / d, dx / d)


def limb_poly(a, b, wa, wb):
    px, py = perp(a, b)
    return [(a[0] + px * wa / 2, a[1] + py * wa / 2), (a[0] - px * wa / 2, a[1] - py * wa / 2),
            (b[0] - px * wb / 2, b[1] - py * wb / 2), (b[0] + px * wb / 2, b[1] + py * wb / 2)]


def rot(p, deg, c=(0, 0)):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


# --------------------------------------------------------------- ellipsoid head
class Head:
    """Ellipsoidal head with surface-attached features."""

    def __init__(self, center, yaw_deg, pitch_deg, roll_deg):
        self.c = center
        self.yaw = math.radians(yaw_deg)
        self.pitch = math.radians(pitch_deg)   # + = look down
        self.roll = roll_deg
        self.rx, self.ry, self.rz = tl.HEAD_RX, tl.HEAD_RY, tl.HEAD_RZ

    def _rot(self, p):
        x, y, z = p
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        return (x1, y2, z2)

    def proj(self, p3):
        x, y, z = self._rot(p3)
        persp = 1.0 / (1.0 - z / 950.0)
        pt = (self.c[0] + x * persp, self.c[1] + y * persp)
        return rot(pt, self.roll, self.c)

    def surf(self, u, v, off=2.2):
        """Point on ellipsoid front surface (+normal offset), projected."""
        q = 1 - (u / self.rx) ** 2 - (v / self.ry) ** 2
        z = self.rz * math.sqrt(max(0.0, q))
        n = (u / self.rx ** 2, v / self.ry ** 2, z / self.rz ** 2)
        ln = math.sqrt(sum(v_ * v_ for v_ in n)) or 1.0
        n = tuple(v_ / ln for v_ in n)
        return self.proj((u + n[0] * off, v + n[1] * off, z + n[2] * off))

    def patch(self, u, v, offsets, off=2.6):
        """Tangent-plane patch (discs: iris, blush, ear) on the surface."""
        q = 1 - (u / self.rx) ** 2 - (v / self.ry) ** 2
        z = self.rz * math.sqrt(max(0.0, q))
        c = (u, v, z)
        n = (u / self.rx ** 2, v / self.ry ** 2, z / self.rz ** 2)
        ln = math.sqrt(sum(v_ * v_ for v_ in n)) or 1.0
        n = tuple(v_ / ln for v_ in n)
        up = (0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0)
        t1 = (n[1] * up[2] - n[2] * up[1], n[2] * up[0] - n[0] * up[2], n[0] * up[1] - n[1] * up[0])
        l1 = math.sqrt(sum(v_ * v_ for v_ in t1)) or 1.0
        t1 = tuple(v_ / l1 for v_ in t1)
        t2 = (n[1] * t1[2] - n[2] * t1[1], n[2] * t1[0] - n[0] * t1[2], n[0] * t1[1] - n[1] * t1[0])
        pts = []
        for (a, b) in offsets:
            p = tuple(c[k] + t1[k] * a + t2[k] * b + n[k] * off for k in range(3))
            pts.append(self.proj(p))
        return pts

    def _rot_inv(self, p):
        x, y, z = p
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y1 = y * cp + z * sp
        z1 = -y * sp + z * cp
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        return (x * cy - z1 * sy, y1, x * sy + z1 * cy)

    def jaw_taper(self, v):
        if v < -18:
            return 1.0 - 0.30 * tl.smooth01((-v - 18) / max(1.0, self.ry - 18))
        return 1.0

    def outline(self, n=40):
        """True projected silhouette: support points of the ellipsoid for
        view-plane directions, jaw-tapered in head frame.  Contains every
        surface feature at all yaw/pitch (the z=0 meridian does not)."""
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            w_h = self._rot_inv((math.cos(a), math.sin(a), 0.0))
            den = math.sqrt((self.rx * w_h[0]) ** 2 + (self.ry * w_h[1]) ** 2 + (self.rz * w_h[2]) ** 2) or 1.0
            P = (self.rx ** 2 * w_h[0] / den, self.ry ** 2 * w_h[1] / den, self.rz ** 2 * w_h[2] / den)
            P = (P[0] * self.jaw_taper(P[1]), P[1], P[2])
            pts.append(self.proj(P))
        return pts

    def outline_pt(self, phi):
        """Silhouette point: angle phi, z=0 meridian, jaw taper below centre."""
        v = self.ry * math.sin(phi)
        taper = 1.0
        if v < -18:  # chin/jaw narrows
            taper = 1.0 - 0.30 * tl.smooth01((-v - 18) / (self.ry - 18))
        u = self.rx * math.cos(phi) * taper
        # slight cheek fullness + forehead
        if -20 < v < 40:
            u *= 1.03
        return self.proj((u, v, 0.0))

    pass  # outline() defined above


# --------------------------------------------------------------- sprite drawer
class Drawer:
    def __init__(self, img, origin):
        self.d = ImageDraw.Draw(img)
        self.o = origin          # design px of local (0,0) in image (pre-SS handled outside)

    def P(self, pts):
        return [( (x + self.o[0]) * SS, (self.o[1] - y) * SS) for (x, y) in pts]

    def poly(self, pts, fill=None, outline=INK, width=4.5, smooth=0):
        if smooth and len(pts) >= 4:
            pts = catmull_closed(pts, smooth)
        self.d.polygon(self.P(pts), fill=fill, outline=outline,
                       width=max(1, int(width * SS)) if outline else 1)

    def line(self, pts, fill, width=4.5, smooth=0):
        if smooth and len(pts) >= 3:
            pts = catmull_closed(pts, smooth) if False else pts
        self.d.line(self.P(pts), fill=fill, width=max(1, int(width * SS)), joint="curve")

    def ellipse(self, c, rx, ry, fill, outline=INK, width=4.0):
        self.d.ellipse([ (c[0] + self.o[0] - rx) * SS, (self.o[1] - c[1] - ry) * SS,
                         (c[0] + self.o[0] + rx) * SS, (self.o[1] - c[1] + ry) * SS],
                       fill=fill, outline=outline, width=max(1, int(width * SS)) if outline else 1)

    def disc_patch(self, pts, fill, outline=None, width=3.0):
        self.d.polygon(self.P(pts), fill=fill, outline=outline,
                       width=max(1, int(width * SS)) if outline else 1)


def draw_hand(dr, wrist, fore_dir, mode, dark=1.0):
    """Palm + fingers. fore_dir: unit vector elbow->wrist (local up-coords)."""
    d = fore_dir
    p = (-d[1], d[0])
    skin = C("skin", dark)
    palm_c = (wrist[0] + d[0] * 22, wrist[1] + d[1] * 22)
    palm = [(wrist[0] + p[0] * 15, wrist[1] + p[1] * 15), (wrist[0] - p[0] * 15, wrist[1] - p[1] * 15)]
    tip = (palm_c[0] + d[0] * 22, palm_c[1] + d[1] * 22)
    palm += [(tip[0] - p[0] * 17, tip[1] - p[1] * 17), (tip[0] + p[0] * 17, tip[1] + p[1] * 17)]
    dr.poly(palm, fill=skin, smooth=3)
    if mode in ("grip_can", "grip_star"):
        # curled fingers: three bumps wrapping the grip point + thumb
        for i, s in enumerate((-11, 0, 11)):
            c = (tip[0] + p[0] * s + d[0] * 2, tip[1] + p[1] * s + d[1] * 2)
            dr.ellipse(c, 9.5, 11.5, fill=C("skin", dark * 0.96), outline=None)
        tc = (tip[0] + p[0] * 19, tip[1] + p[1] * 6)
        dr.ellipse(tc, 10, 14, fill=skin, outline=None)
    elif mode in ("reach", "cradle"):
        for i, s in enumerate((-13, -4.5, 4.5, 13)):
            ln = 34 - abs(s) * 0.5 if mode == "reach" else 26 - abs(s) * 0.3
            base = (tip[0] + p[0] * s, tip[1] + p[1] * s)
            end = (base[0] + d[0] * ln + p[0] * s * 0.18, base[1] + d[1] * ln + p[1] * s * 0.18)
            w = perp(base, end)
            dr.poly([(base[0] + w[0] * 4.6, base[1] + w[1] * 4.6),
                     (base[0] - w[0] * 4.6, base[1] - w[1] * 4.6),
                     (end[0] - w[0] * 3.4, end[1] - w[1] * 3.4),
                     (end[0] + w[0] * 3.4, end[1] + w[1] * 3.4)], fill=skin, outline=None, smooth=2)
        tc = (tip[0] + p[0] * 20 + d[0] * 8, tip[1] + p[1] * 20 + d[1] * 8)
        dr.ellipse(tc, 8.5, 13, fill=skin, outline=None)
    else:  # relaxed / run: loose curl
        for s in (-10, 0, 10):
            c = (tip[0] + p[0] * s + d[0] * 4, tip[1] + p[1] * s + d[1] * 4)
            dr.ellipse(c, 9, 10.5, fill=skin, outline=None)
        tc = (tip[0] + p[0] * 17, tip[1] + p[1] * 5 + d[1] * 3)
        dr.ellipse(tc, 9, 12, fill=skin, outline=None)


def draw_arm(dr, shoulder, elbow, wrist, dark, mode):
    fore = perp(elbow, wrist)  # not dir; recompute dir below
    dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    dl = math.hypot(dx, dy) or 1.0
    fdir = (dx / dl, dy / dl)
    dr.poly(limb_poly(shoulder, elbow, 54, 43), fill=C("coat", dark), smooth=2)
    dr.poly(limb_poly(elbow, wrist, 41, 31), fill=C("coat", dark * 0.97), smooth=2)
    # joint caps hide tube seams
    dr.ellipse(elbow, 22, 22, fill=C("coat", dark), outline=None)
    dr.ellipse(shoulder, 28, 28, fill=C("coat", dark), outline=None)
    # cuff
    cuff_top = (elbow[0] + fdir[0] * (dl - 26), elbow[1] + fdir[1] * (dl - 26))
    dr.poly(limb_poly(cuff_top, wrist, 30, 27), fill=C("cream", dark), outline=None)
    draw_hand(dr, wrist, fdir, mode, dark)


def draw_shoe(dr, ankle, ang_deg, dark=1.0):
    a = math.radians(ang_deg)
    d = (math.cos(a), math.sin(a))
    p = (-d[1], d[0])
    heel = (ankle[0] - d[0] * 10, ankle[1] - d[1] * 10)
    toe = (ankle[0] + d[0] * 58, ankle[1] + d[1] * 58 - 4)
    body = [(heel[0] - p[0] * 4, heel[1] - p[1] * 4 + 26),
            (toe[0] + p[0] * 6, toe[1] + p[1] * 16),
            (toe[0] - p[0] * 13, toe[1] - p[1] * 14),
            (heel[0] - p[0] * 15, heel[1] - p[1] * 12)]
    dr.poly(body, fill=C("shoe", dark), smooth=3)
    sole = [(toe[0] + p[0] * 7, toe[1] + p[1] * 15), (toe[0] - p[0] * 14, toe[1] - p[1] * 15),
            (heel[0] - p[0] * 16, heel[1] - p[1] * 13 - 3), (heel[0] - p[0] * 5, heel[1] - p[1] * 4 - 4)]
    dr.poly(sole, fill=C("coral", dark), outline=None)
    strap_c = (ankle[0] + d[0] * 18 + p[0] * 4, ankle[1] + d[1] * 18 + p[1] * 4 + 12)
    dr.ellipse(strap_c, 10, 6, fill=C("pack", dark), outline=None)


def draw_leg(dr, hip, foot_local, foot_up, shoe_ang, dark):
    ankle = (foot_local, foot_up + 26)
    knee = tl.ik2(hip[0], hip[1], ankle[0], ankle[1], tl.THIGH, tl.SHIN, bend_sign=1)
    # IK bend_sign=1 in up-coords: knee forward (+x side). Verify visually.
    dr.poly(limb_poly(hip, knee, 55, 39), fill=C("leg", dark), smooth=2)
    dr.poly(limb_poly(knee, ankle, 37, 27), fill=C("leg", dark * 0.98), smooth=2)
    dr.ellipse(knee, 20, 20, fill=C("leg", dark), outline=None)
    dr.ellipse(hip, 28, 28, fill=C("leg", dark), outline=None)
    draw_shoe(dr, ankle, shoe_ang, dark)
    return knee


def draw_character(pose):
    """Returns (RGBA image at SS supersample, anchor_px, design_w, design_h)."""
    # --- gather bounds in local design coords
    pts = [pose["hip"], pose["chest"], pose["neck"], pose["hand_near"], pose["hand_far"],
           pose["elbow_near"], pose["elbow_far"]]
    fl = pose["foot_local"]
    pts += [(fl["near"][0], fl["near"][1] + 20), (fl["far"][0], fl["far"][1] + 20)]
    neck = pose["neck"]
    head_c = (neck[0] + 8, neck[1] + tl.HEAD_RY * 0.72)
    pts += [(head_c[0] - 130, head_c[1] + 150), (head_c[0] + 130, head_c[1] - 150),
            (head_c[0] - 220, head_c[1] - 190), (head_c[0] + 220, head_c[1] - 190)]
    minx = min(p[0] for p in pts) - 120
    maxx = max(p[0] for p in pts) + 120
    miny = min(p[1] for p in pts) - 90
    maxy = max(p[1] for p in pts) + 90
    Wd, Hd = int(maxx - minx), int(maxy - miny)
    origin = (-minx, maxy)   # local (0,0) -> design px (origin[0], origin[1]-y)
    img = Image.new("RGBA", (Wd * SS, Hd * SS), (0, 0, 0, 0))
    dr = Drawer(img, origin)

    hip, chest = pose["hip"], pose["chest"]
    lean = pose["_lean"]
    lag = pose["lag"]
    gust = pose["gust"]
    head = Head(head_c, pose["head_yaw"], pose["head_pitch"], pose["head_roll"])

    # ---------- backpack (behind torso, analytic bounce lag)
    bounce = max(-16.0, min(20.0, -lag[1] * 0.35)) + max(-8.0, min(8.0, lag[0] * 0.1))
    bp_c = ((hip[0] + chest[0]) / 2 - 80, (hip[1] + chest[1]) / 2 - 6 - bounce)
    bp = [(bp_c[0] - 52, bp_c[1] - 78), (bp_c[0] + 52, bp_c[1] - 78),
          (bp_c[0] + 62, bp_c[1] + 30), (bp_c[0] + 40, bp_c[1] + 92),
          (bp_c[0] - 40, bp_c[1] + 92), (bp_c[0] - 62, bp_c[1] + 30)]
    dr.poly(bp, fill=C("pack_dk"), smooth=4)
    dr.poly([(bp_c[0] - 52, bp_c[1] - 78), (bp_c[0] + 52, bp_c[1] - 78),
             (bp_c[0] + 56, bp_c[1] - 18), (bp_c[0] - 56, bp_c[1] - 18)],
            fill=C("pack"), outline=None, smooth=3)

    # ---------- far pigtail (behind everything head-related)
    def pigtail(side, dark, sway):
        """Twin-tail as a single tapered lock; base rides yaw foreshortening."""
        cosf = math.cos(math.radians(pose["head_yaw"] * 0.55))
        base = (head_c[0] + side * (99 * cosf + 4), head_c[1] + 36)
        sway_x = sway * (1.0 if side > 0 else 0.8)
        tip = (base[0] + side * 64 + sway_x * 0.6, base[1] - 190 - abs(sway) * 0.2)
        mid = (base[0] + side * 56 + sway_x * 0.85, base[1] - 96)
        curve = []
        for t in (0, 0.25, 0.5, 0.75, 1.0):
            cx = (1 - t) * (1 - t) * base[0] + 2 * (1 - t) * t * mid[0] + t * t * tip[0]
            cy = (1 - t) * (1 - t) * base[1] + 2 * (1 - t) * t * mid[1] + t * t * tip[1]
            curve.append((cx, cy))
        wdt = [20, 21, 17, 11, 3]
        left = [(q[0] - w, q[1]) for q, w in zip(curve, wdt)]
        right = [(q[0] + w, q[1]) for q, w in zip(curve, wdt)]
        dr.poly(left + right[::-1], fill=C("hair", dark), smooth=3)
        for sg in (-1, 1):
            dr.poly([(base[0], base[1] + 4), (base[0] + sg * 24, base[1] - 6), (base[0] + sg * 4, base[1] - 13)],
                    fill=C("coral"))
        dr.ellipse(base, 9, 9, fill=C("coral_dk"))

    run_bob = -pose["head_lag"][1] * 0.22
    sway_pig = max(-46.0, min(46.0, pose["head_lag"][0] * 0.55 + run_bob + gust * 14 * (1 if pose["frame"] % 2 else -1)))

    # ---------- far arm + far leg (darker)
    draw_arm(dr, pose["shoulder_far"], pose["elbow_far"], pose["hand_far"], 0.82,
             "cradle" if pose["hand_mode"] == "cradle" else "relax")
    draw_leg(dr, hip, fl["far"][0], fl["far"][1], pose["foot_angle"]["far"], 0.84)
    # ---------- near leg
    draw_leg(dr, hip, fl["near"][0], fl["near"][1], pose["foot_angle"]["near"], 1.0)

    # ---------- torso: coat body + skirt + details
    def side_pt(base, halfw):
        a = math.radians(lean)
        px, py = math.cos(a), -math.sin(a)   # perpendicular to torso (up-coords)
        return (base[0] + px * halfw, base[1] + py * halfw), (base[0] - px * halfw, base[1] - py * halfw)
    waist = (hip[0] + (chest[0] - hip[0]) * 0.28, hip[1] + (chest[1] - hip[1]) * 0.28)
    ch_r, ch_l = side_pt(chest, 64)
    wa_r, wa_l = side_pt(waist, 56)
    hi_r, hi_l = side_pt(hip, 60)
    torso = [ch_l, ch_r, wa_r, hi_r, hi_l, wa_l]
    dr.poly(torso, fill=C("coat"), smooth=4)
    # coat skirt with flare (over thigh tops)
    flare = pose["coat_flare"]
    hem_y = hip[1] - 100 - flare * 26
    hem_hw = 68 + flare * 50
    a = math.radians(lean)
    px, py = math.cos(a), -math.sin(a)
    hem_r = (hip[0] + px * hem_hw + 8 * flare, hem_y)
    hem_l = (hip[0] - px * hem_hw - 8 * flare, hem_y - 6)
    skirt = [wa_l, wa_r, (hem_r[0], hem_r[1] + 74), hem_r, hem_l, (hem_l[0], hem_l[1] + 74)]
    dr.poly(skirt, fill=C("coat"), smooth=4)
    # skirt shadow plane + hem band
    dr.poly([wa_l, waist, (hem_l[0] + 30, hem_l[1] + 50), hem_l], fill=C("coat_sh"), outline=None, smooth=3)
    dr.line([hem_l, ((hem_l[0] + hem_r[0]) / 2, hem_y - 8), hem_r], C("coat_dk"), width=7)
    # torso shadow plane (back side)
    dr.poly([ch_l, waist, wa_l, hi_l, (hip[0] - px * 40, hem_y + 60)], fill=C("coat_sh"), outline=None, smooth=3)
    # cream shirt triangle + collar
    dr.poly([(neck[0] - 26, neck[1] + 6), (neck[0] + 30, neck[1] + 10), (chest[0] + 6, chest[1] - 66)],
            fill=C("cream"), smooth=2)
    collar_l = (chest[0] - px * 52, chest[1] + 26)
    collar_r = (chest[0] + px * 52, chest[1] + 26)
    dr.poly([collar_l, (neck[0] - 14, neck[1] + 24), (neck[0] + 16, neck[1] + 24), collar_r, (chest[0], chest[1] - 8)],
            fill=C("coat_dk"), smooth=3)
    # zipper + pocket + strap
    dr.line([(chest[0] + 8, chest[1] - 40), (waist[0] + 6, waist[1] - 20)], INK, width=4)
    dr.poly([(wa_r[0] - 34, wa_r[1] - 8), (wa_r[0] - 4, wa_r[1] - 12), (wa_r[0] - 8, wa_r[1] - 34), (wa_r[0] - 36, wa_r[1] - 30)],
            fill=C("coat_sh"))
    dr.line([(bp_c[0] + 58, bp_c[1] + 78), (chest[0] + 30, chest[1] - 10)], C("pack_dk"), width=13)
    # neck
    dr.poly([(neck[0] - 17, neck[1] - 6), (neck[0] + 17, neck[1] - 6), (head_c[0] + 14, head_c[1] - 66), (head_c[0] - 14, head_c[1] - 66)],
            fill=C("skin"))
    dr.poly([(neck[0] - 4, neck[1] - 6), (neck[0] + 17, neck[1] - 6), (head_c[0] + 14, head_c[1] - 66)],
            fill=C("skin_sh"), outline=None)

    # ---------- head group
    # back hair mass
    out = head.outline(36)
    top_pts = [head.outline_pt(math.pi * i / 12) for i in range(13)]  # top arc
    bh_l = (out[24][0] - 14, out[24][1] - 120)
    bh_r = (out[6][0] + 14, out[6][1] - 120)
    back_hair = [bh_l, (out[21][0] - 16, out[21][1] - 40)] + out[18:27] + [(out[30][0] + 16, out[30][1] - 40), bh_r]
    # simpler: big rounded mass behind head down to shoulders
    _shift = -math.sin(math.radians(pose["head_yaw"])) * 34
    _hc = (head_c[0] + _shift, head_c[1])
    pigtail(-1, 0.82, sway_pig * 0.8)
    bh = [(_hc[0] - 96, _hc[1] + 88), (_hc[0] - 104, _hc[1] - 24),
          (_hc[0] - 90, neck[1] - 26), (_hc[0] - 62, neck[1] - 54),
          (_hc[0] - 30, neck[1] - 34), (_hc[0] + 2, neck[1] - 58),
          (_hc[0] + 32, neck[1] - 34), (_hc[0] + 64, neck[1] - 54),
          (_hc[0] + 92, neck[1] - 26), (_hc[0] + 104, _hc[1] - 24),
          (_hc[0] + 96, _hc[1] + 88), (_hc[0] + 52, _hc[1] + 106), (_hc[0] - 52, _hc[1] + 106)]
    dr.poly(bh, fill=C("hair_sh"), smooth=3)
    for _sx in (-58, -18, 24, 62):
        dr.line([(_hc[0] + _sx, _hc[1] + 62), (_hc[0] + _sx * 0.92, neck[1] - 18)],
                C("hair_hi", 0.55), width=3.5)
    pigtail(1, 1.0, sway_pig)
    # head base first; ears sit ON the surface afterwards
    yaw = pose["head_yaw"]
    _pre_locks = []
    if yaw >= 30:
        # (drawn after head base below via _pre_locks flag: locks peek outside silhouette)
        _pre_locks = [1]
    dr.poly(out, fill=C("skin"), smooth=2)
    if yaw >= 30:
        # far-side lock peeking beyond the turned silhouette edge
        _b = head.surf(76, 34, 5.4)
        _t = (_b[0] + 6 + sway_pig * 0.3, _b[1] - 104)
        _m = (_b[0] + 14 + sway_pig * 0.4, _b[1] - 58)
        _pts = []
        for _t0 in (0, 0.35, 0.7, 1.0):
            _pts.append(((1-_t0)**2*_b[0] + 2*(1-_t0)*_t0*_m[0] + _t0**2*_t[0],
                         (1-_t0)**2*_b[1] + 2*(1-_t0)*_t0*_m[1] + _t0**2*_t[1]))
        _w = [12, 12, 8, 2]
        dr.poly([(q[0]-w, q[1]) for q, w in zip(_pts, _w)] + [(q[0]+w, q[1]) for q, w in zip(_pts, _w)][::-1],
                fill=C("hair"), smooth=2)
        # profile lock (u+) peeks beyond the silhouette edge: draw it behind
        # the head base would hide it, so it is drawn below in the lock pass.
        pass
    def ear(u):
        pts = head.patch(u, -4, [(12 * math.cos(t), 16 * math.sin(t)) for t in
                                 [i * math.pi / 5 for i in range(10)]])
        dr.disc_patch(pts, C("skin"))
        inner = head.patch(u, -4, [(6 * math.cos(t), 8 * math.sin(t)) for t in
                                   [i * math.pi / 4 for i in range(8)]])
        dr.disc_patch(inner, C("skin_sh"), outline=None)
    if yaw < 22:
        ear(-82); ear(82)
    elif yaw >= 22:
        ear(-82)
    # (flat skin under the bangs' cast shadow reads cleaner than a cel patch here)
    # facial features are drawn on their own layer, then clipped to the
    # head silhouette: grazing far-side features can never leave the face.
    feat = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fdr = Drawer(feat, origin)
    # blush: three short coral strokes per cheek (surface-mapped)
    if pose["blush"] > 0.02:
        _b = pose["blush"]
        _mix = tuple(int(PAL["skin"][k] * (1 - 0.75 * _b) + PAL["blush"][k] * 0.75 * _b) for k in range(3)) + (255,)
        for s in (-1, 1):
            for k in (-1, 0, 1):
                fdr.line([head.surf(s * 46 + k * 8, -21, 4.0), head.surf(s * 55 + k * 8, -31, 4.0)],
                        _mix, width=3.5)
    # eyes / brows / nose / mouth
    eye_o = pose["eye_open"]
    for s in (-1, 1):
        eu, ev = s * 38, 4
        gaze_u = eu + pose["gaze_x"] * 5 * (1 if s > 0 else 1)
        gaze_v = ev + pose["gaze_y"] * 4
        if eye_o > 0.22:
            ew, eh = 19.0, 21.5 * min(1.25, eye_o)
            white = [head.surf(eu + ew * math.cos(t), ev + eh * math.sin(t), 3.0)
                     for t in [i * 2 * math.pi / 14 for i in range(14)]]
            fdr.disc_patch(white, (250, 246, 238, 255))
            iris = head.patch(gaze_u, gaze_v, [(12.5 * math.cos(t), 15.0 * math.sin(t)) for t in
                                                [i * math.pi / 4 for i in range(8)]], off=4.2)
            fdr.disc_patch(iris, C("eye"))
            pup = head.patch(gaze_u, gaze_v, [(6 * math.cos(t), 7.5 * math.sin(t)) for t in
                                               [i * math.pi / 3 for i in range(6)]], off=5.0)
            fdr.disc_patch(pup, (26, 18, 14, 255), outline=None)
            hl = head.patch(gaze_u + 3.5, gaze_v + 5, [(3 * math.cos(t), 3 * math.sin(t)) for t in
                                                        [i * math.pi / 3 for i in range(6)]], off=5.6)
            fdr.disc_patch(hl, (255, 250, 235, 255), outline=None)
            # upper lid + lash
            lid = [head.surf(eu + ew * math.cos(math.pi - t * math.pi), ev + eh * 0.92 * math.sin(t * math.pi) + 2, 4.4)
                   for t in [i / 8 for i in range(9)]]
            fdr.line(lid, INK, width=5.5)
            fdr.line([head.surf(eu - ew - 2, ev + 4, 4.4), head.surf(eu - ew - 7, ev + 7, 4.4)], INK, width=4)
            fdr.line([head.surf(eu + ew, ev + eh * 0.35, 4.2), head.surf(eu + ew + 3, ev + eh * 0.35 - 2, 4.2)], C("skin_sh"), width=2.5)
        else:
            # happy closed eye arc
            lid = [head.surf(eu + 15 * math.cos(math.pi - t * math.pi), ev - 4 + 7 * math.sin(t * math.pi), 4.2)
                   for t in [i / 8 for i in range(9)]]
            fdr.line(lid, INK, width=5)
        # brow (lift + tension: inner end drops when tense)
        br = pose["brow_raise"] * 11
        inner_v = ev + 42 + br - pose["brow_tense"] * 9
        outer_v = ev + 37 + br + pose["brow_tense"] * 5
        brow_pts = []
        for t in (0, 0.33, 0.66, 1.0):
            u = eu + s * (-17) * (1 - t) + s * 15 * t if s > 0 else eu + 17 * (1 - t) - 15 * t
            # param from inner (near centre) to outer
            uu = (eu - s * 17) * (1 - t) + (eu + s * 16) * t
            vv = inner_v * (1 - t) + outer_v * t + 4 * math.sin(t * math.pi)
            brow_pts.append(head.surf(uu, vv, 4.4))
        fdr.line(brow_pts, C("hair_sh"), width=6)
    # nose
    fdr.line([head.surf(1, -15, 4.8), head.surf(5, -25, 5.0)], C("skin_sh"), width=3.5)
    fdr.line([head.surf(-1, -27, 4.8), head.surf(6, -28, 4.8)], C("skin_sh"), width=3)
    # mouth
    smile, opn = pose["mouth_smile"], pose["mouth_open"]
    mu = 2
    if opn > 0.12:
        up = [head.surf(mu - 15 + 30 * t, -50 - (1 - (2 * t - 1) ** 2) * (3 + smile * 4), 4.6) for t in [i / 8 for i in range(9)]]
        lo = [head.surf(mu - 13 + 26 * t, -52 - opn * 15 - (1 - (2 * t - 1) ** 2) * 3, 4.6) for t in [i / 8 for i in range(9)]]
        fdr.disc_patch(up + lo[::-1], C("mouth"), outline=INK, width=3.5)
        if opn > 0.35:
            teeth = [head.surf(mu - 12 + 24 * t, -52 - opn * 4, 5.2) for t in (0, 0.5, 1)]
            fdr.line(teeth, (255, 250, 240, 255), width=5)
            tong = [head.surf(mu - 8 + 16 * t, -54 - opn * 13, 5.2) for t in (0, 0.5, 1)]
            fdr.line(tong, C("tongue"), width=6)
    else:
        mpts = [head.surf(mu - 18 + 36 * t, -50 - (1 - (2 * t - 1) ** 2) * (2 + smile * 9), 4.6) for t in [i / 8 for i in range(9)]]
        fdr.line(mpts, C("mouth"), width=5)
    # composite clipped features onto the head
    _mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(_mask).polygon(dr.P(out), fill=255)
    _a = feat.split()[3]
    feat.putalpha(Image.composite(_a, Image.new("L", img.size, 0), _mask))
    img.alpha_composite(feat)
    # front hair: bangs following hairline on the surface + top mass
    hairline = []
    for i in range(15):
        u = -88 + i * (176 / 14)
        notch = 13 * max(0.0, 1 - abs(u + 36) / 16) + 11 * max(0.0, 1 - abs(u - 32) / 15)
        v = 70 - 9 * abs(u) / 88 - notch
        hairline.append(head.surf(u, v, 5.2))
    _sil = head.outline(40)
    top_arc = [(head.c[0] + (q[0] - head.c[0]) * 1.05, head.c[1] + (q[1] - head.c[1]) * 1.05 + 5)
               for q in _sil[:21]]
    dr.poly(hairline + top_arc, fill=C("hair"), smooth=1)
    # hair highlight ribbons (surface strips)
    for (u0, v0, u1, v1) in ((-52, 78, -18, 66), (14, 84, 46, 70)):
        strip = [head.surf(u0, v0, 6.2), head.surf(u1, v1, 6.2), head.surf(u1 + 7, v1 - 12, 6.2), head.surf(u0 + 7, v0 - 12, 6.2)]
        dr.disc_patch(strip, C("hair_hi"), outline=None)
    # side locks (lagged sway). At high yaw they belong behind the head
    # silhouette, not over the turned cheek (occlusion by yaw).
    def draw_lock(s, dark):
        base = head.surf(s * 76, 34, 5.4)
        tip = (base[0] + s * 10 + sway_pig * 0.35, base[1] - 106)
        mid = (base[0] + s * 16 + sway_pig * 0.5, base[1] - 62)
        pts = []
        for t in (0, 0.3, 0.6, 0.85, 1.0):
            cx = (1 - t) * (1 - t) * base[0] + 2 * (1 - t) * t * mid[0] + t * t * tip[0]
            cy = (1 - t) * (1 - t) * base[1] + 2 * (1 - t) * t * mid[1] + t * t * tip[1]
            pts.append((cx, cy))
        wdt = [13, 14, 11, 7, 2]
        left = [(q[0] - w, q[1]) for q, w in zip(pts, wdt)]
        right = [(q[0] + w, q[1]) for q, w in zip(pts, wdt)]
        dr.poly(left + right[::-1], fill=C("hair", dark), smooth=2)
    if pose["head_yaw"] < 30:
        draw_lock(-1, 0.9)
        draw_lock(1, 1.0)
    # ahoge cowlick (lagged)
    ah_base = head.surf(-6, 96, 5.0)
    ah_tip = (ah_base[0] + 30 + sway_pig * 0.5, ah_base[1] + 44)
    ah_mid = (ah_base[0] + 6, ah_base[1] + 36)
    _ac = []
    for _t in (0, 0.33, 0.66, 1.0):
        _ac.append(((1-_t)**2*ah_base[0] + 2*(1-_t)*_t*ah_mid[0] + _t**2*ah_tip[0],
                    (1-_t)**2*ah_base[1] + 2*(1-_t)*_t*ah_mid[1] + _t**2*ah_tip[1]))
    _aw = [6.5, 5.2, 3.6, 1.6]
    dr.poly([(q[0]-w, q[1]) for q, w in zip(_ac, _aw)] + [(q[0]+w, q[1]) for q, w in zip(_ac, _aw)][::-1],
            fill=C("hair"), outline=None, smooth=2)

    # (pigtails drawn with the hair mass, below)

    # ---------- near arm (front)
    mode = pose["hand_mode"]
    near_mode = {"grip_can": "grip_can", "grip_star": "grip_star", "reach": "reach",
                 "cradle": "cradle", "release": "relax"}.get(mode, "relax" if mode != "run" else "relax")
    if mode == "reach_prep":
        near_mode = "reach"
    draw_arm(dr, pose["shoulder_near"], pose["elbow_near"], pose["hand_near"], 1.0, near_mode)

    anchor = (origin[0] * SS, origin[1] * SS)
    return img, anchor, Wd, Hd
