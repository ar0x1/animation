"""Pure frame-indexed choreography for ep-002 "Storm Warden" (battle short).

Same doctrine as ep-001: every value is a function of the integer frame.
Continuous paths (root, camera) use tl.catmull_scalar (time-aware Hermite,
C1).  Feet/hands are discrete contacts: piecewise step tracks with
smoothstep transitions and lift arcs between authored world targets --
during holds the world targets are constant, so planted feet/hands do
not drift.  All strikes/effects are driven from the EVENTS table shared
by the renderer (particles) and the audio synth (foley), so picture and
sound cannot drift apart.
"""
from __future__ import annotations
import math
import timeline as tl

GY = tl.GROUND_Y
CATCH = 512                      # finale clash frame
SHIELD_HIT = 438

PROPS = {
    "hero":   dict(hip=332.0, thigh=178.0, shin=172.0, upper=148.0, fore=138.0, torso=208.0, neck=26.0, scale=1.0),
    "warden": dict(hip=405.0, thigh=216.0, shin=210.0, upper=182.0, fore=170.0, torso=254.0, neck=30.0, scale=1.22),
}

# ---------------------------------------------------------------- generic
def step_track(keys, f):
    """Piecewise-smoothstep interpolation through (frame, v...) keys.
    Equal consecutive values = designed hold (exact contact)."""
    if f <= keys[0][0]:
        return tuple(keys[0][1:])
    if f >= keys[-1][0]:
        return tuple(keys[-1][1:])
    for i in range(len(keys) - 1):
        f0, f1 = keys[i][0], keys[i + 1][0]
        if f0 <= f <= f1:
            w = tl.smooth01((f - f0) / max(1.0, f1 - f0))
            return tuple(tl.lerp(keys[i][1 + k], keys[i + 1][1 + k], w)
                         for k in range(len(keys[i]) - 1))
    return tuple(keys[-1][1:])


def herm_keys(pairs):
    return pairs


def air_track(keys, f):
    return max(0.0, tl.catmull_scalar(keys, f, (0, 900)))


# ---------------------------------------------------------------- hero (Mira, facing +1)
HERO_ROOT = [(0, 1000), (60, 990), (100, 975), (140, 980), (165, 1010), (185, 1100),
             (210, 1130), (250, 1180), (290, 1210), (315, 1245), (335, 1180),
             (360, 1240), (400, 1215), (438, 1195), (460, 1215), (468, 1240),
             (490, 1380), (512, 1520), (528, 1430), (545, 1360), (575, 1340), (599, 1345)]
HERO_AIR = [(0, 0), (467, 0), (482, 130), (495, 232), (512, 120), (528, 0), (599, 0)]
HERO_HIP = [(0, 332), (170, 332), (185, 248), (205, 320), (300, 332), (318, 305),
            (335, 330), (348, 238), (368, 320), (405, 305), (465, 315), (495, 312),
            (528, 330), (542, 232), (562, 326), (599, 326)]
HERO_LEAN = [(0, 4), (100, 8), (150, 12), (185, 26), (210, 10), (290, 6), (318, 24),
             (335, -6), (360, 16), (405, 22), (465, 10), (495, -14), (512, 28),
             (545, 14), (599, 6)]
# feet world (x, up): near/front, far/back
HERO_FOOT_NEAR = [(0, 1060, 0), (140, 1060, 0), (165, 1090, 0), (185, 1150, 0),
                  (210, 1210, 0), (300, 1210, 0), (315, 1360, 0), (322, 1420, 0),
                  (350, 1330, 0), (400, 1310, 0), (467, 1310, 0), (482, 1320, 150),
                  (495, 1460, 240), (512, 1670, 120), (528, 1520, 0), (599, 1520, 0)]
HERO_FOOT_FAR = [(0, 920, 0), (100, 915, 0), (140, 915, 0), (165, 960, 0), (185, 1020, 0),
                 (210, 1080, 0), (300, 1080, 0), (318, 1150, 0), (350, 1190, 0),
                 (400, 1140, 0), (467, 1140, 0), (482, 1180, 110), (495, 1330, 190),
                 (512, 1480, 60), (528, 1310, 0), (599, 1310, 0)]
# hands world (x, y-down): front (star/punch/shield), far (support/guard)
HERO_HAND_NEAR = [(0, 1075, 1005), (95, 1080, 1010), (140, 1055, 1030), (165, 1110, 1060),
                  (185, 1120, 1150), (210, 1225, 975), (250, 1245, 965), (290, 1240, 970),
                  (305, 1210, 1010), (318, 1470, 910), (335, 1330, 950), (350, 1250, 1180),
                  (400, 1330, 1050), (440, 1345, 1040), (465, 1330, 980), (490, 1410, 720),
                  (512, 1635, 770), (535, 1460, 920), (560, 1445, 930), (599, 1445, 925)]
HERO_HAND_FAR = [(0, 985, 1085), (140, 980, 1085), (165, 1165, 1050), (185, 1215, 1200),
                 (210, 1185, 1025), (290, 1195, 1030), (318, 1160, 1100), (350, 1210, 1250),
                 (400, 1285, 1090), (460, 1280, 1070), (490, 1355, 960), (512, 1500, 900),
                 (545, 1400, 990), (575, 1465, 985), (599, 1470, 975)]

# ---------------------------------------------------------------- warden (facing -1)
WARD_ROOT = [(0, 2010), (55, 1930), (72, 1880), (120, 1860), (150, 1960), (170, 1950),
             (185, 1480), (205, 1330), (230, 1340), (260, 1480), (300, 1520),
             (340, 1580), (360, 1620), (380, 1660), (410, 1680), (440, 1690),
             (470, 1710), (490, 1740), (512, 1765), (545, 1855), (575, 1865), (599, 1865)]
WARD_AIR = [(0, 560), (55, 190), (72, 0), (355, 0), (380, 185), (410, 0), (599, 0)]
WARD_HIP = [(0, 405), (72, 345), (95, 405), (185, 385), (230, 405), (345, 365),
            (380, 395), (410, 350), (435, 405), (512, 400), (545, 335), (575, 330), (599, 330)]
WARD_LEAN = [(0, 6), (72, 14), (150, 8), (175, -14), (185, 22), (230, 6), (260, 10),
             (318, 18), (345, 24), (380, -16), (405, 30), (470, 8), (512, 10),
             (545, 22), (599, 26)]
WARD_FOOT_FRONT = [(0, 1820, 520), (55, 1770, 180), (72, 1760, 0), (150, 1900, 0),
                   (170, 1880, 60), (185, 1520, 130), (205, 1260, 0), (230, 1330, 0),
                   (300, 1410, 0), (318, 1440, 0), (340, 1470, 0), (348, 1420, 480),
                   (362, 1480, 0), (380, 1620, 90), (410, 1580, 0), (470, 1620, 0),
                   (512, 1690, 0), (540, 1760, 0), (599, 1760, 0)]
WARD_FOOT_BACK = [(0, 2110, 560), (55, 2010, 200), (72, 1940, 0), (150, 2060, 0),
                  (170, 2040, 80), (185, 1680, 150), (205, 1430, 0), (230, 1510, 0),
                  (300, 1560, 0), (340, 1640, 0), (380, 1760, 110), (410, 1720, 0),
                  (470, 1740, 0), (512, 1850, 0), (540, 1930, 0), (599, 1930, 0)]
WARD_HAND_BLADE = [(0, 1860, 900), (95, 1690, 985), (140, 1675, 1000), (150, 1835, 1005),
                   (175, 1880, 800), (185, 1510, 860), (205, 1400, 950), (230, 1490, 910),
                   (248, 1470, 880), (268, 1485, 875), (290, 1510, 895), (318, 1450, 925),
                   (330, 1390, 905), (348, 1510, 960), (380, 1660, 640), (405, 1590, 985),
                   (440, 1610, 1010), (490, 1720, 800), (512, 1705, 825), (540, 1790, 1130),
                   (599, 1790, 1140)]
WARD_HAND_FAR = [(0, 2260, 1080), (150, 2140, 1100), (185, 1720, 1020), (230, 1610, 1060),
                 (318, 1570, 1010), (380, 1760, 910), (440, 1750, 1050), (512, 1760, 910),
                 (560, 1870, 1120), (599, 1880, 1130)]
WARD_BLADE_ANG = [(0, 5), (95, 5), (140, 10), (175, 62), (185, -55), (205, 15),
                  (260, 30), (318, 35), (345, 20), (380, 125), (405, -72),
                  (440, 25), (490, 70), (512, 62), (545, -82), (599, -82)]

# ---------------------------------------------------------------- expressions
HERO_EXPR = {
    "eye_open":    ([(0, 1.0), (60, 1.05), (95, 1.3), (150, 1.0), (185, 0.55), (210, 1.05),
                     (290, 1.1), (318, 0.85), (348, 0.6), (400, 0.9), (440, 0.8),
                     (490, 1.3), (512, 1.25), (545, 0.7), (565, 0.12), (586, 0.9), (599, 0.9)], (0.05, 1.4)),
    "brow_raise":  ([(0, .2), (95, .65), (150, .3), (210, .35), (318, .2), (400, .3),
                     (490, .7), (545, .3), (599, .35)], (0, 1)),
    "brow_tense":  ([(0, .1), (150, .3), (210, .55), (300, .6), (360, .5), (440, .65),
                     (490, .15), (545, 0), (599, 0)], (0, 1)),
    "mouth_smile": ([(0, .3), (95, .2), (185, .1), (318, .1), (400, .15), (490, .3),
                     (545, .7), (599, .95)], (-0.2, 1.1)),
    "mouth_open":  ([(0, .1), (95, .5), (185, .25), (318, .3), (400, .35), (490, .6),
                     (512, .5), (545, .3), (599, .18)], (0, 1)),
}
WARD_GLOW = [(0, 0.0), (72, 0.7), (95, 1.2), (185, 1.5), (300, 1.3), (405, 1.6),
             (512, 2.2), (545, 0.9), (599, 0.55)]

# ---------------------------------------------------------------- events (shared: fx + audio)
LIGHTNING = [35, 98, 205, 330, 455]
EVENT_LIST = [
    # (frame, kind, x, y)
    (72,  "warden_land", 1880, GY),
    (175, "blade_raise", 1880, 800),
    (185, "slash_miss", 1510, 860),
    (188, "skid", 1280, GY),
    (228, "orb_launch", 0, 0), (248, "orb_hit", 1470, 880),
    (248, "orb_launch", 0, 0), (268, "orb_hit", 1485, 875),
    (268, "orb_launch", 0, 0), (288, "orb_hit", 1520, 890),
    (318, "hit_block", 1460, 915),
    (330, "hit_elbow", 1360, 895),
    (348, "kick_whiff", 1420, 920),
    (380, "wave_raise", 1660, 640),
    (405, "wave_slash", 1590, 985),
    (438, "shield_hit", 1345, 1030),
    (512, "clash", 1680, 790),
    (528, "hero_land", 1430, GY),
]
ORBS = [(228, 248, (1470, 880)), (248, 268, (1485, 875)), (268, 288, (1520, 890))]
RAIN_INTENSITY = [(0, 0.35), (70, 0.8), (150, 1.0), (440, 1.0), (520, 0.55), (599, 0.22)]
STAR_CHARGE = [(0, 0.6), (140, 0.85), (400, 0.75), (450, 1.3), (490, 2.1), (512, 3.0),
               (540, 1.3), (599, 1.05)]


def _fighter(name, f, root_keys, air_keys, hip_keys, lean_keys, foot_n, foot_f, hand_n, hand_f):
    P = PROPS[name]
    facing = 1 if name == "hero" else -1
    rx = tl.catmull_scalar(root_keys, f)
    air = air_track(air_keys, f)
    hip_h = tl.catmull_scalar(hip_keys, f, (150, 430))
    lean = tl.catmull_scalar(lean_keys, f, (-30, 45))
    hip_local = (0.0, hip_h + air)
    # torso points with this fighter's proportions
    a = math.radians(lean)
    chest = (hip_local[0] + P["torso"] * math.sin(a), hip_local[1] + P["torso"] * math.cos(a))
    neck = (chest[0] + P["neck"] * math.sin(a), chest[1] + P["neck"] * math.cos(a))
    sh_n = (chest[0] + 36 * P["scale"], chest[1] + 16 * P["scale"])
    sh_f = (chest[0] - 32 * P["scale"], chest[1] + 24 * P["scale"])

    fn_w = step_track(foot_n, f)   # (worldX, up)
    ff_w = step_track(foot_f, f)
    hn_w = step_track(hand_n, f)   # (worldX, yDown)
    hf_w = step_track(hand_f, f)

    def to_local(w):
        return (facing * (w[0] - rx), GY - w[1])

    def to_local_foot(w):
        return (facing * (w[0] - rx), w[1])

    # IK arms in local (facing-right canonical) space
    tgt_n = to_local(hn_w); tgt_f = to_local(hf_w)
    el_n = tl.ik2(sh_n[0], sh_n[1], tgt_n[0], tgt_n[1], P["upper"], P["fore"], bend_sign=-1)
    el_f = tl.ik2(sh_f[0], sh_f[1], tgt_f[0], tgt_f[1], P["upper"], P["fore"], bend_sign=1)

    # hands after IK clamping (FK through solved elbow) — blade/star attach here
    def fk(sh, el, tgt, l2):
        dx, dy = tgt[0] - el[0], tgt[1] - el[1]
        d = math.hypot(dx, dy) or 1.0
        reach = min(d, l2)
        return (el[0] + dx / d * reach, el[1] + dy / d * reach)
    hand_n_local = fk(sh_n, el_n, tgt_n, P["fore"])
    hand_f_local = fk(sh_f, el_f, tgt_f, P["fore"])

    def to_world(local):
        return (rx + facing * local[0], GY - local[1])

    # analytic lag from sampled history (frame-pure secondary motion)
    if f >= 6:
        hp = _fighter_light(name, f - 6, root_keys, air_keys, hip_keys, lean_keys)
        lag = (hip_local[0] - hp[0], hip_local[1] - hp[1])
        root_lag_x = rx - hp[2]
    else:
        lag = (0.0, 0.0); root_lag_x = 0.0

    st = {
        "name": name, "frame": f, "facing": facing, "props": P,
        "root_x": rx, "air": air, "hip_h": hip_h, "lean": lean,
        "hip": hip_local, "chest": chest, "neck": neck,
        "shoulder_near": sh_n, "shoulder_far": sh_f,
        "elbow_near": el_n, "hand_near": hand_n_local,
        "elbow_far": el_f, "hand_far": hand_f_local,
        "hand_near_world": to_world(hand_n_local),
        "hand_far_world": to_world(hand_f_local),
        "foot_local": {"near": to_local_foot(fn_w), "far": to_local_foot(ff_w)},
        "foot_world": {"near": fn_w, "far": ff_w},
        "lag": lag, "root_lag_x": root_lag_x,
    }
    return st


def _fighter_light(name, f, root_keys, air_keys, hip_keys, lean_keys):
    rx = tl.catmull_scalar(root_keys, f)
    hip_h = tl.catmull_scalar(hip_keys, f, (150, 430))
    air = air_track(air_keys, f)
    return (0.0, hip_h + air, rx)


def hero_state(f):
    st = _fighter("hero", f, HERO_ROOT, HERO_AIR, HERO_HIP, HERO_LEAN,
                  HERO_FOOT_NEAR, HERO_FOOT_FAR, HERO_HAND_NEAR, HERO_HAND_FAR)
    for k, (keys, clamp) in HERO_EXPR.items():
        st[k] = tl.catmull_scalar(keys, f, clamp)
    st["flare"] = tl.catmull_scalar([(0, .2), (185, .9), (318, .6), (405, .5), (495, 1.1), (545, .4), (599, .15)], f, (0, 1.2))
    return st


def warden_state(f):
    st = _fighter("warden", f, WARD_ROOT, WARD_AIR, WARD_HIP, WARD_LEAN,
                  WARD_FOOT_FRONT, WARD_FOOT_BACK, WARD_HAND_BLADE, WARD_HAND_FAR)
    st["blade_angle"] = tl.catmull_scalar(WARD_BLADE_ANG, f, (-90, 140))
    st["blade_len"] = 150.0 * tl.ramp(f, 92, 122) * (1 - tl.ramp(f, 545, 575) * 0.85)
    st["glow"] = tl.catmull_scalar(WARD_GLOW, f, (0, 2.6))
    st["cape_flare"] = tl.catmull_scalar([(0, .8), (72, 1.0), (185, 1.1), (405, .9), (512, 1.2), (599, .35)], f, (0, 1.3))
    return st


def star_pos(f):
    """Hero's star centre (world). Held in her front hand; charge drives glow."""
    hs = hero_state(f)
    hx, hy = hs["hand_near_world"]
    return (hx + 52, hy - 38)


def star_charge(f):
    return tl.catmull_scalar(STAR_CHARGE, f, (0.3, 3.4))


def rain_intensity(f):
    return tl.catmull_scalar(RAIN_INTENSITY, f, (0, 1))


def lightning_flash(f):
    """Envelope 0..1 (sky brightness) from authored flash frames."""
    v = 0.0
    for lf in LIGHTNING:
        if f >= lf:
            v += math.exp(-(f - lf) / 3.5) * (0.75 if (f - lf) % 7 < 6 else 0.25)
    return min(1.0, v)


def cam_jolt(f):
    """Authored impact impulses (damped oscillation) — intentional accents only."""
    jx = jy = 0.0
    for (ef, amp) in ((72, 7), (185, 5), (318, 5), (330, 4), (438, 7), (512, 10)):
        if f >= ef:
            t = f - ef
            jx += amp * math.exp(-t / 5.0) * math.sin(t * 0.85)
            jy += amp * 0.5 * math.exp(-t / 5.0) * math.cos(t * 0.85)
    return (jx, jy)


CAMERA_KEYS = {
    1: [(0, (1420, 975, 1680)), (72, (1445, 970, 1560)), (149, (1470, 965, 1420))],
    2: [(150, (1450, 992, 1500)), (170, (1500, 998, 1340)), (190, (1395, 1005, 1200)),
        (230, (1450, 1000, 1150)), (280, (1400, 995, 1100)), (340, (1460, 1002, 1060)),
        (400, (1540, 1012, 1090)), (449, (1520, 1012, 1110))],
    3: [(450, (1520, 1005, 1100)), (490, (1585, 965, 1020)), (512, (1640, 950, 980)),
        (545, (1610, 972, 960)), (599, (1580, 962, 935))],
}


def shot_at(f):
    if f < 150:
        return 1
    if f < 450:
        return 2
    return 3


def camera_at(f):
    s = shot_at(f)
    xy = tl.catmull2([(k[0], (k[1][0], k[1][1])) for k in CAMERA_KEYS[s]], f)
    d = tl.catmull_scalar([(k[0], k[1][2]) for k in CAMERA_KEYS[s]], f)
    jx, jy = cam_jolt(f)
    return (xy[0] + jx, xy[1] + jy), d


def speed_of(state_fn, f):
    return abs(state_fn(min(599, f + 2))["root_x"] - state_fn(max(0, f - 2))["root_x"]) / 4.0


def foot_contacts_battle():
    """Frames where either fighter's foot plants (for foley/splashes)."""
    events = []
    for fn, keys in ((hero_state, HERO_FOOT_NEAR), (hero_state, HERO_FOOT_FAR),
                     (warden_state, WARD_FOOT_FRONT), (warden_state, WARD_FOOT_BACK)):
        prev_up = None
        for f in range(600):
            up = step_track(keys, f)[1]
            if prev_up is not None and prev_up > 12 and up <= 12:
                events.append((f, fn.__name__))
            prev_up = up
    return sorted(events)
