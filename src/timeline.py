"""Pure frame-indexed timeline for ep-001 "Star-Catcher".

Every animated value is a pure function of the integer frame number
(skill rule 10: one master clock, no timers / accumulation / unseeded
randomness).  Continuous paths use uniform Catmull-Rom splines (C1
continuous, no stop-at-every-key smoothstep -- motion skill s3).
Designed holds / impacts use explicit keyed tracks with clamping.

World convention (stage space, design pixels at 1080x1920):
  x: along the rooftop, growing to the right (direction of travel)
  y: DOWN from frame top.  Ground plane is y = GROUND_Y at z = 0.
  z: depth away from camera (camera sits at z = -dist looking +z).
Character-local space (sprite): origin at the ground point under the
root, x right (direction of travel), y UP.
"""
from __future__ import annotations
import math

FPS = 30
FRAMES = 600                      # 20.0 s exactly
W, H = 1080, 1920
GROUND_Y = 1400.0                 # stage y of the ground surface (z=0)
FOCAL = 1400.0                    # projector focal length, px

# character proportions (design units)
HIP_STAND = 332.0
THIGH, SHIN = 178.0, 172.0
UPPER_ARM, FORE_ARM = 148.0, 138.0
TORSO = 208.0
HEAD_RX, HEAD_RY, HEAD_RZ = 92.0, 112.0, 88.0
NECK = 26.0

CATCH_FRAME = 442
RELEASE_CAN = 118
LAND_FRAME = 466

# ---------------------------------------------------------------- splines
def catmull_scalar(keys, f, clamp=None):
    """Time-aware Catmull-Rom/Hermite through (frame,value) keys.

    Tangents are centred differences in value-per-frame, so the curve is
    C1 in *frame time* even when key spacing is uneven (the classic
    uniform-parameter form spikes velocity at tightly-spaced keys).
    """
    if f <= keys[0][0]:
        v = keys[0][1]
    elif f >= keys[-1][0]:
        v = keys[-1][1]
    else:
        i = 0
        while keys[i + 1][0] < f:
            i += 1
        (f0, v0), (f1, v1) = keys[i], keys[i + 1]
        dt = max(1.0, f1 - f0)
        def tangent(j):
            if j <= 0:
                return (keys[1][1] - keys[0][1]) / max(1.0, keys[1][0] - keys[0][0])
            if j >= len(keys) - 1:
                return (keys[-1][1] - keys[-2][1]) / max(1.0, keys[-1][0] - keys[-2][0])
            return (keys[j + 1][1] - keys[j - 1][1]) / max(1.0, keys[j + 1][0] - keys[j - 1][0])
        m0, m1 = tangent(i), tangent(i + 1)
        t = (f - f0) / dt
        t2, t3 = t * t, t * t * t
        v = ((2 * t3 - 3 * t2 + 1) * v0 + (t3 - 2 * t2 + t) * dt * m0
             + (-2 * t3 + 3 * t2) * v1 + (t3 - t2) * dt * m1)
    if clamp is not None:
        v = max(clamp[0], min(clamp[1], v))
    return v


def catmull2(keys, f):
    """Catmull-Rom through (frame,(x,y)) keys -> C1 planar path."""
    xs = [(k[0], k[1][0]) for k in keys]
    ys = [(k[0], k[1][1]) for k in keys]
    return (catmull_scalar(xs, f), catmull_scalar(ys, f))


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ramp(f, f0, f1):
    return smooth01((f - f0) / max(1.0, (f1 - f0)))


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- camera
# (frame, (cx, cy, dist)) per shot; perspective scale at z: FOCAL/(dist+z)
CAMERA_KEYS = {
    1: [(0, (640, 975, 1400)), (149, (768, 945, 1310))],
    2: [(150, (1210, 1005, 1560)), (210, (1560, 1000, 1470)),
        (270, (2070, 995, 1360)), (330, (2530, 1000, 1270)),
        (359, (2685, 1010, 1230))],
    3: [(360, (2640, 1025, 1160)), (410, (2705, 990, 1110)),
        (442, (2785, 960, 1070)), (485, (2835, 955, 1010)),
        (540, (2850, 950, 970)), (599, (2855, 948, 945))],
}


def shot_at(f):
    if f < 150:
        return 1
    if f < 360:
        return 2
    return 3


def camera_at(f):
    s = shot_at(f)
    return catmull2(CAMERA_KEYS[s], f), catmull_scalar(
        [(k[0], k[1][2]) for k in CAMERA_KEYS[s]], f)


def project(x, y, z, cam):
    (cx, cy, dist) = cam
    sc = FOCAL / (dist + z)
    return (W / 2 + (x - cx) * sc, H / 2 + (y - cy) * sc, sc)


# ---------------------------------------------------------------- root X
ROOT_KEYS = [(0, 760), (139, 760), (165, 862), (210, 1210), (260, 1720),
             (310, 2200), (345, 2440), (365, 2548), (399, 2590),
             (430, 2685), (466, 2818), (520, 2818), (599, 2818)]


def root_x(f):
    if f < 139:
        return 760.0
    if f >= 466:
        return 2818.0
    return catmull_scalar(ROOT_KEYS, f)


def root_v(f):
    return root_x(f + 1) - root_x(f - 1)


# ---------------------------------------------------------------- gait
STRIDE = 305.0
RUN_START, RUN_END = 140, 359


def gait_feet_world(f):
    """Distance-locked gait. During stance the world foot X is constant
    (dx_root cancels dx_rel exactly) -> zero foot skate by construction.
    Returns ((near_x, near_up), (far_x, far_up), phase_near). up>=0 above ground.
    """
    s = root_x(f)

    def foot(offset):
        u = ((s + offset) % STRIDE) / STRIDE
        if u < 0.5:      # stance: rel +S/4 -> -S/4 as root advances S/2
            rel = STRIDE * (0.25 - u)
            return (s + rel, 0.0, u, True)
        t = (u - 0.5) * 2.0                    # swing 0..1
        rel = STRIDE * (-0.25 + 0.5 * smooth01(t))
        up = 74.0 * (math.sin(math.pi * min(1.0, t * 1.12)) ** 0.9)
        return (s + rel, up, u, False)

    near = foot(0.0)
    far = foot(STRIDE / 2)
    return near, far


def stance_anchor(offset, f):
    """World X of the stance anchor the foot is planted on / will land on."""
    s = root_x(f)
    u = ((s + offset) % STRIDE) / STRIDE
    if u < 0.5:
        return s + STRIDE * (0.25 - u)
    return s + STRIDE * 0.25 + STRIDE * (0.5 - u) * 0  # next anchor ahead


# ---------------------------------------------------------------- star
STAR_KEYS = [(72, (1137, 745)), (92, (1360, 600)), (112, (1545, 512)),
             (132, (1635, 528)), (149, (1668, 565)), (185, (1795, 645)),
             (225, (1995, 705)), (265, (2255, 765)), (305, (2535, 825)),
             (340, (2795, 865)), (375, (2945, 892)), (410, (2978, 852)),
             (442, (2985, 798))]
HELD_STAR_KEYS = [(442, (2985, 798)), (460, (3002, 742)), (486, (3018, 838)),
                  (510, (3022, 802)), (540, (3020, 782)), (599, (3020, 792))]
CLOTHES_PIVOT = (1122.0, 598.0)
STAR_HANG_LEN = 148.0


def gust_envelope(f):
    """Authored wind: calm, one gust (48-125), breeze in run, burst at leap."""
    g = 0.12
    g += 0.88 * ramp(f, 48, 66) * (1 - ramp(f, 105, 150))
    g += 0.15 * ramp(f, 150, 200) * (1 - ramp(f, 340, 380))
    g += 0.45 * ramp(f, 395, 420) * (1 - ramp(f, 455, 500))
    return g


def star_hanging(f):
    """Pendulum on the clothesline before release (damped, gust-driven)."""
    th = 0.0
    if f > 52:
        t = f - 52
        th = 0.42 * math.exp(-t / 46.0) * math.sin(t * 0.30) + 0.18 * gust_envelope(f)
    x = CLOTHES_PIVOT[0] + STAR_HANG_LEN * math.sin(th)
    y = CLOTHES_PIVOT[1] + STAR_HANG_LEN * math.cos(th)
    return (x, y)


def star_free(f):
    return catmull2(STAR_KEYS, f)


def hand_world_estimate(f):
    """Near-hand world position via the same FK used by the rig (after grip
    this is the anchor the star inherits)."""
    p = pose_at(f, _with_hands=False)
    return p["hand_near_world"]


def star_pos(f):
    """Star centre in stage coords (x, y-down). Pure function of frame."""
    if f < 66:
        return star_hanging(f)
    if f < 84:  # release blend: pendulum -> flight spline (C0/C1-ish handoff)
        w = ramp(f, 66, 84)
        h = star_hanging(f); fr = star_free(max(72, f))
        return (lerp(h[0], fr[0], w), lerp(h[1], fr[1], w))
    if f < CATCH_FRAME:
        return star_free(f)
    # gripped: authored held path (catch -> pull-in -> landing dip -> present)
    # plus analytic follow-through lag sampled from hip history (frame-pure).
    hx, hy = catmull2(HELD_STAR_KEYS, f)
    p0 = pose_at(f, _with_hands=False); p5 = pose_at(max(0, f - 5), _with_hands=False)
    vx = (p0["root_x"] - p5["root_x"])
    vy = ((GROUND_Y - p0["hip"][1]) - (GROUND_Y - p5["hip"][1]))
    sway = 14.0 * math.exp(-(f - CATCH_FRAME) / 30.0) * math.sin((f - CATCH_FRAME) * 0.22)
    blend = ramp(f, CATCH_FRAME, CATCH_FRAME + 4)
    free = star_free(CATCH_FRAME)
    return (lerp(free[0], hx - vx * 0.55 + sway, blend),
            lerp(free[1], hy - vy * 0.55, blend))


def ribbon_anchor(f):
    """Grip point on the star (top loop). Star centre hangs 92 below hand;
    the anchor sits ~34 above centre along the ribbon."""
    sx, sy = star_pos(f)
    return (sx, sy - 58.0)


# ---------------------------------------------------------------- tracks
def T(keys, f, clamp=None):
    return catmull_scalar(keys, f, clamp)


TRACKS = {
    "head_yaw":   ([(0, 26), (48, 26), (72, 52), (110, 60), (139, 56), (170, 48),
                    (300, 46), (359, 44), (399, 40), (442, 38), (466, 26),
                    (520, 20), (599, 12)], (0, 68)),
    "head_pitch": ([(0, 24), (48, 18), (72, -14), (110, -20), (139, -14),
                    (200, -6), (330, -10), (380, -26), (430, -30), (452, -12),
                    (475, 16), (520, 20), (560, 8), (599, 3)], (-34, 30)),
    "head_roll":  ([(0, 4), (72, -6), (200, 3), (442, 8), (520, -4), (599, 0)], (-10, 10)),
    "gaze_x":     ([(0, .2), (60, .8), (150, .7), (359, .9), (442, .8), (520, 0), (599, 0)], (-1, 1)),
    "gaze_y":     ([(0, -.4), (72, .8), (200, .3), (380, .9), (442, .8), (520, -.6), (599, -.1)], (-1, 1)),
    "eye_open":   ([(0, 1), (55, 1), (68, 1.3), (95, 1.25), (150, 1.05), (230, .92),
                    (300, .86), (360, 1.05), (405, 1.32), (445, 1.25), (470, .9),
                    (505, .55), (530, .12), (566, .12), (586, .85), (599, .85)], (0.05, 1.38)),
    "brow_raise": ([(0, .15), (62, .7), (110, .55), (170, .25), (359, .3),
                    (410, .75), (450, .6), (520, .35), (599, .3)], (0, 1)),
    "brow_tense": ([(0, 0), (150, .15), (200, .55), (330, .6), (370, .1),
                    (410, .2), (460, .1), (520, 0), (599, 0)], (0, 1)),
    "mouth_smile": ([(0, .15), (70, .45), (140, .35), (170, .1), (300, .05),
                     (360, .2), (405, .35), (442, .25), (470, .3), (510, .75), (599, .95)], (-0.2, 1.1)),
    "mouth_open": ([(0, .05), (140, .08), (200, .22), (300, .18), (360, .05),
                    (405, .7), (440, .75), (465, .25), (500, .45), (530, .3), (599, .18)], (0, 1)),
    "blush":      ([(0, 0), (490, 0), (520, .5), (599, .65)], (0, 1)),
    "lean":       ([(0, 3), (70, 8), (92, 58), (112, 64), (126, 28), (139, 8), (170, 15), (260, 17),
                    (330, 15), (359, 21), (385, 31), (405, -7), (442, -2),
                    (466, 9), (485, 19), (520, 9), (599, 5)], (-14, 72)),
    "coat_flare": ([(0, .1), (70, .55), (140, .15), (170, .5), (359, .5),
                    (399, .8), (430, 1.0), (466, .85), (500, .25), (599, .12)], (0, 1.15)),
    "sh_near":    ([(0, 30), (72, 34), (95, 14), (118, 18), (139, 30), (165, 12),
                    (330, 16), (355, 58), (380, -28), (405, 95), (430, 135),
                    (460, 120), (485, 82), (510, 60), (560, 76), (599, 74)], (-60, 170)),
    "sh_far":     ([(0, -10), (95, -6), (139, -4), (200, -12), (340, -16),
                    (380, -48), (410, -72), (442, -42), (480, -12), (510, 38),
                    (599, 56)], (-85, 90)),
    "el_near":    ([(0, 28), (95, 20), (118, 26), (139, 34), (200, 62), (340, 58),
                    (380, 22), (410, 30), (442, 24), (470, 42), (510, 60), (599, 56)], (4, 100)),
    "el_far":     ([(0, 20), (139, 22), (200, 58), (340, 54), (380, 16),
                    (430, 38), (480, 32), (520, 52), (599, 50)], (4, 100)),
}


def ik2(ax, ay, bx, by, l1, l2, bend_sign=1):
    """2-bone IK (local up-positive coords). Returns elbow (ex,ey)."""
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy)
    d = max(8.0, min(l1 + l2 - 2.0, d))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    px, py = ax + ux * a, ay + uy * a
    # perpendicular, sign chooses elbow side (forward/down for running arms)
    ex = px + bend_sign * (-uy) * h
    ey = py + bend_sign * (ux) * h
    return (ex, ey)


def fk_hand(shoulder, sh_deg, el_deg):
    """Forward kinematics for an arm. sh 0 = hanging down, + toward front/up."""
    a = math.radians(sh_deg)
    # upper arm direction: rotate (0,-1) by a toward +x
    ux, uy = math.sin(a), -math.cos(a)
    ex, ey = shoulder[0] + ux * UPPER_ARM, shoulder[1] + uy * UPPER_ARM
    b = math.radians(sh_deg + el_deg)
    fx, fy = math.sin(b), -math.cos(b)
    hx, hy = ex + fx * FORE_ARM, ey + fy * FORE_ARM
    return (ex, ey), (hx, hy)


def torso_points(lean_deg, hip):
    """Local (up-positive) hip/chest/neck/shoulder points."""
    a = math.radians(lean_deg)
    chest = (hip[0] + TORSO * math.sin(a), hip[1] + TORSO * math.cos(a))
    neck = (chest[0] + NECK * math.sin(a), chest[1] + NECK * math.cos(a))
    # shoulders: near shoulder offset toward viewer-right/front in sprite
    sh_n = (chest[0] + 34.0, chest[1] + 14.0)
    sh_f = (chest[0] - 30.0, chest[1] + 22.0)
    return chest, neck, sh_n, sh_f


def air_height(f):
    """Ballistic leap: takeoff 400, apex 433 (+228), land 466. Pure parabola."""
    if f < 400 or f > 466:
        return 0.0
    t = (f - 400) / 66.0
    return 228.0 * (1 - (2 * t - 1) ** 2)


# crouch / landing planted feet (world X), chosen from gait anchors at blend
CROUCH_FEET = None   # filled lazily by pose_at to avoid import-order issues


def pose_at(f, _with_hands=True):
    """Complete character pose state at frame f. Pure function."""
    rx = root_x(f)
    g = gust_envelope(f)
    near_g, far_g = gait_feet_world(f)

    # --- vertical root / hip height by segment
    if f < 140:
        dip = 74.0 * ramp(f, 78, 96) * (1 - ramp(f, 112, 138))
        hip_h, air = HIP_STAND - dip, 0.0
        feet = {"near": (700.0, 0.0), "far": (838.0, 0.0)}
        if f >= 128:  # weight shift into the first gait steps (no foot pop)
            w = ramp(f, 128, 152)
            feet = {"near": (lerp(700.0, near_g[0], w), lerp(0.0, near_g[1], w)),
                    "far": (lerp(838.0, far_g[0], w), lerp(0.0, far_g[1], w))}
    elif f < 340:
        if f < 152:
            w = ramp(f, 128, 152)
        # hip height drops at contacts, rises at passing (from gait phase)
        u = near_g[2]
        air = 0.0
        hip_h = HIP_STAND - 14 + 16 * abs(math.sin(math.pi * u))
        feet = {"near": (near_g[0], near_g[1]), "far": (far_g[0], far_g[1])}
        if f < 152:
            w = ramp(f, 128, 152)
            feet = {"near": (lerp(700.0, near_g[0], w), lerp(0.0, near_g[1], w)),
                    "far": (lerp(838.0, far_g[0], w), lerp(0.0, far_g[1], w))}
    elif f < 400:
        # decelerate + final adjustment step into a straddled crouch:
        # near foot steps forward (small lift arc), far foot plants behind.
        # Targets straddle the hips (root_x(399)=2590) so knees bend forward
        # instead of shins lying along the ground.
        w = ramp(f, 352, 392)
        cn, cf = 2668.0, 2506.0
        fn = (lerp(near_g[0], cn, w), lerp(near_g[1], 0.0, w) + math.sin(math.pi * w) * 34)
        ff = (lerp(far_g[0], cf, w), lerp(far_g[1], 0.0, w) + math.sin(math.pi * w) * 16)
        hip_h = lerp(HIP_STAND - 10, 210.0, ramp(f, 358, 395))
        air = 0.0
        feet = {"near": fn, "far": ff}
    elif f <= 466:
        air = air_height(f)
        t = (f - 400) / 66.0
        # legs: extended at takeoff, tucked mid-flight, reaching to land
        tuck = math.sin(math.pi * min(1.0, t * 1.05))
        hip_h = lerp(338.0, 268.0, tuck) if t < 0.62 else lerp(268.0, 334.0, (t - 0.62) / 0.38)
        # feet in local terms (world = root + offset); offsets authored
        if t < 0.5:
            fn_off = lerp(-95.0, 8.0, smooth01(t * 2))
            ff_off = lerp(-150.0, -105.0, smooth01(t * 2))
            fn_up = lerp(0.0, 300.0, smooth01(t * 2)) - 40
            ff_up = lerp(0.0, 260.0, smooth01(t * 2)) - 80
        else:
            s2 = smooth01((t - 0.5) * 2)
            fn_off = lerp(8.0, 132.0, s2)
            ff_off = lerp(-105.0, -108.0, s2)
            fn_up = lerp(260.0, 6.0, s2)
            ff_up = lerp(180.0, 0.0, s2)
        feet = {"near": (rx + fn_off, max(0.0, fn_up)),
                "far": (rx + ff_off, max(0.0, ff_up))}
    else:
        air = 0.0
        # landing absorb then rise; feet planted for the rest of the shot
        hip_h = (lerp(334.0, 228.0, ramp(f, 466, 486)) if f < 500
                 else lerp(228.0, HIP_STAND - 6, ramp(f, 500, 540)))
        feet = {"near": (2818.0 + 132.0, 0.0), "far": (2818.0 - 108.0, 0.0)}

    hip_local = (0.0, hip_h + air)
    lean = T(TRACKS["lean"][0], f, TRACKS["lean"][1])
    chest, neck, sh_n, sh_f = torso_points(lean, hip_local)

    # --- arms: tracks + gait-linked counter-swing during the run
    sh_n_a = T(TRACKS["sh_near"][0], f, TRACKS["sh_near"][1])
    sh_f_a = T(TRACKS["sh_far"][0], f, TRACKS["sh_far"][1])
    el_n_a = T(TRACKS["el_near"][0], f, TRACKS["el_near"][1])
    el_f_a = T(TRACKS["el_far"][0], f, TRACKS["el_far"][1])
    if 145 <= f <= 345:
        w = ramp(f, 145, 165) * (1 - ramp(f, 330, 348))
        swing = math.cos(2 * math.pi * near_g[2])   # arm opposite near leg
        sh_n_a += w * 34 * swing
        sh_f_a += w * -34 * swing
        el_n_a += w * 10 * abs(math.sin(2 * math.pi * near_g[2]))

    hand_mode = "relax"
    if f < 100:
        hand_mode = "grip_can"
    elif f < 140:
        hand_mode = "release"
    elif f < 355:
        hand_mode = "run"
    elif f < 410:
        hand_mode = "reach_prep"
    elif f < CATCH_FRAME:
        hand_mode = "reach"
    elif f < 500:
        hand_mode = "grip_star"
    else:
        hand_mode = "cradle"

    if _with_hands:
        if 84 <= f <= 126 and f < 408:
            # set-down: IK hand to authored watering-can handle path
            hw = catmull2([(84, (1048, 1246)), (100, (1012, 1276)), (118, (978, 1284)), (126, (978, 1284))], f)
            tgt = (hw[0] - rx, GROUND_Y - hw[1])
            elbow_ik = ik2(sh_n[0], sh_n[1], tgt[0], tgt[1], UPPER_ARM, FORE_ARM, bend_sign=-1)
            ang = math.degrees(math.atan2(elbow_ik[0] - sh_n[0], -(elbow_ik[1] - sh_n[1])))
            w_ik = ramp(f, 84, 94) * (1 - ramp(f, 118, 126))
            sh_n_a = lerp(sh_n_a, ang, w_ik)
            v1 = (elbow_ik[0] - sh_n[0], elbow_ik[1] - sh_n[1]); v2 = (tgt[0] - elbow_ik[0], tgt[1] - elbow_ik[1])
            a1 = math.atan2(v1[0], -v1[1]); a2 = math.atan2(v2[0], -v2[1])
            el_ik = math.degrees(a2 - a1)
            if el_ik < 0: el_ik += 360
            el_n_a = lerp(el_n_a, max(4.0, el_ik), w_ik)
        # Near-arm IK to the star from the reach, so the hand truly meets
        # the ribbon anchor; after catch the hands cradle the held star.
        if f >= 408:
            sx, sy = star_free(min(f, CATCH_FRAME)) if f < CATCH_FRAME else star_pos(f)
            # hand target in local coords (x right, y up from ground point)
            ra = (sx, sy - 58)
            if f < CATCH_FRAME:
                tx_w, ty_w = ra[0] - 10, ra[1] + 6
                w_ik = ramp(f, 408, 432)
            else:
                tx_w, ty_w = ra[0] - 8, ra[1] + 10   # fingers wrap the ribbon loop
                w_ik = 1.0
            tgt = (tx_w - rx, GROUND_Y - ty_w)
            elbow_ik = ik2(sh_n[0], sh_n[1], tgt[0], tgt[1], UPPER_ARM, FORE_ARM, bend_sign=-1)
            ang = math.degrees(math.atan2(elbow_ik[0] - sh_n[0], -(elbow_ik[1] - sh_n[1])))
            blend = w_ik
            sh_n_a = lerp(sh_n_a, ang, blend)
            # elbow from IK geometry
            v1 = (elbow_ik[0] - sh_n[0], elbow_ik[1] - sh_n[1])
            v2 = (tgt[0] - elbow_ik[0], tgt[1] - elbow_ik[1])
            a1 = math.atan2(v1[0], -v1[1]); a2 = math.atan2(v2[0], -v2[1])
            el_ik = math.degrees(a2 - a1)
            if el_ik < 0:
                el_ik += 360
            el_n_a = lerp(el_n_a, max(4.0, el_ik), blend)
        if f >= 515:
            # far hand joins under the star (two-hand cradle)
            sx, sy = star_pos(f)
            tgt = (sx + 34 - rx, GROUND_Y - (sy + 62))
            elbow_ik = ik2(sh_f[0], sh_f[1], tgt[0], tgt[1], UPPER_ARM, FORE_ARM, bend_sign=1)
            ang = math.degrees(math.atan2(elbow_ik[0] - sh_f[0], -(elbow_ik[1] - sh_f[1])))
            w_ik = ramp(f, 515, 532)
            sh_f_a = lerp(sh_f_a, ang, w_ik)
            v1 = (elbow_ik[0] - sh_f[0], elbow_ik[1] - sh_f[1])
            v2 = (tgt[0] - elbow_ik[0], tgt[1] - elbow_ik[1])
            a1 = math.atan2(v1[0], -v1[1]); a2 = math.atan2(v2[0], -v2[1])
            el_ik = math.degrees(a2 - a1)
            if el_ik < 0:
                el_ik += 360
            el_f_a = lerp(el_f_a, max(4.0, el_ik), w_ik)

    # shoe pitch: flat in stance, toe drops through swing (gait-coupled)
    def _shoe(u, stance):
        return 0.0 if stance else -42.0 * math.sin(math.pi * (u - 0.5) * 2)
    if 140 <= f < 360:
        foot_angle = {"near": _shoe(near_g[2], near_g[3]), "far": _shoe(far_g[2], far_g[3])}
    elif 400 <= f <= 466:
        tt = (f - 400) / 66.0
        foot_angle = {"near": lerp(-34.0, 6.0, tt), "far": lerp(-48.0, 0.0, tt)}
    else:
        foot_angle = {"near": 0.0, "far": 0.0}
    elbow_n, hand_n = fk_hand(sh_n, sh_n_a, el_n_a)
    elbow_f, hand_f = fk_hand(sh_f, sh_f_a, el_f_a)

    def to_world(local):
        return (rx + local[0], GROUND_Y - local[1])

    # secondary motion: analytic lag from sampled history (frame-pure)
    if f >= 6:
        hp = pose_at(f - 6, _with_hands=False)
        lag = (hip_local[0] - hp["_hip"][0], hip_local[1] - hp["_hip"][1])
        head_lag = (neck[0] - hp["_neck"][0], neck[1] - hp["_neck"][1])
    else:
        lag = (0.0, 0.0); head_lag = (0.0, 0.0)

    state = {
        "frame": f, "root_x": rx, "air": air, "hip_h": hip_h,
        "hip": hip_local, "chest": chest, "neck": neck,
        "shoulder_near": sh_n, "shoulder_far": sh_f,
        "elbow_near": elbow_n, "hand_near": hand_n,
        "elbow_far": elbow_f, "hand_far": hand_f,
        "hand_near_world": to_world(hand_n), "hand_far_world": to_world(hand_f),
        "feet_world": feet,
        "foot_local": {"near": (feet["near"][0] - rx, feet["near"][1]),
                       "far": (feet["far"][0] - rx, feet["far"][1])},
        "hand_mode": hand_mode, "foot_angle": foot_angle,
        "lag": lag, "head_lag": head_lag, "gust": g,
        "_hip": hip_local, "_neck": neck,
    }
    for k, (keys, clamp) in TRACKS.items():
        if k in ("lean", "sh_near", "sh_far", "el_near", "el_far"):
            continue
        state[k] = T(keys, f, clamp)
    state["_lean"] = lean
    return state


def watering_can_pos(f, pose):
    """(x, y_down, tilt_deg, state). Held -> lowered -> resting on ground."""
    rest = (982.0, GROUND_Y)
    if f < RELEASE_CAN:
        hx, hy = pose["hand_near_world"]
        w = ramp(f, 100, RELEASE_CAN)
        return (hx + 4, hy + 54, lerp(6.0, 0.0, w), "held")
    # resting, tiny authored settle rock after release
    t = f - RELEASE_CAN
    tilt = 5.0 * math.exp(-t / 9.0) * math.cos(t * 0.7) if t < 40 else 0.0
    return (rest[0], rest[1] - 62, tilt, "resting")


def foot_contacts():
    """Frames where a foot plants (stance start), for audio + splashes."""
    events = []
    prev = {}
    for f in range(RUN_START, 467):
        near_g, far_g = gait_feet_world(f)
        for name, foot in (("near", near_g), ("far", far_g)):
            u, stance = foot[2], foot[3]
            key = (name, int(u // 0.5))
            if name in prev and stance and not prev[name][1] and f > RUN_START + 2:
                events.append((f, name, foot[0]))
            prev[name] = (u, stance)
    events.append((LAND_FRAME, "near", 2818.0 + 132.0))
    events.append((LAND_FRAME + 2, "far", 2818.0 - 108.0))
    return events
