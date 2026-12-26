"""Master timeline: evaluate(frame) -> pose, crane, camera (pure in frame).

Shots (600f @30fps):
  1 f0-119    close-up hook: crane wakes in her palm, flaps up
  2 f120-299  wide chase dolly through pot rows, duck under hanging planter
  3 f300-449  puddle slip -> leap -> catch before the end rail
  4 f450-599  payoff: laugh, sunflower turns, second crane wakes
Body acting on twos (quantised pose sampling in run), eyes on ones,
camera/particles every frame (SKILL §7 mixed exposure).
"""
import math
from engine3d import *
import character as char_mod

FPS = 30
NFRAMES = 600
BLINKS = [88, 176, 264, 338, 572]
CAPTIONS = [(36, 98, '[ wing flutter ]'), (351, 394, 'whoa—!'), (505, 538, '[ a happy chirp ]')]

def seg(frame, f0, f1):
    return clamp((frame - f0) / max(1, f1 - f0), 0.0, 1.0)

def pulse(frame, center, width=2.0):
    d = (frame - center) / width
    return math.exp(-d * d)

def blink_open(frame, base=1.0):
    o = base
    for b in BLINKS:
        o *= (1 - 0.92 * pulse(frame, b, 1.6))
    return clamp(o, 0.03, 1.0)

def damp_osc(frame, events, amp=1.0, decay=13.0, freq=0.85):
    v = 0.0
    for ev, a in events:
        if frame >= ev:
            v += a * amp * math.exp(-(frame - ev) / decay) * math.sin((frame - ev) * freq)
    return v

# ---------------------------------------------------------------- root paths
def root_x_shot2(frame):
    return track(frame, [(120, -1.55), (300, 4.35)], 'io')

def stride_phase_from_x(x):
    return (x + 1.55) / 0.95

# ---------------------------------------------------------------- pose builder
def default_pose(frame):
    return {
        'root': (-1.55, 0.905, 0.1), 'yaw': 32, 'body_pitch': 0, 'body_roll': 0,
        'torso_pitch': 5, 'torso_roll': 0,
        'head_yaw': 0, 'head_pitch': 0, 'head_roll': 0, 'head_fwd': 0.012,
        'arms': {'p': {'swing': -4, 'abd': 14, 'elbow': 18, 'wrist_bend': 0, 'curl': 0.25},
                 'm': {'swing': 24, 'abd': 20, 'elbow': 92, 'wrist_bend': -18, 'curl': 0.35}},
        'legs': {'p': {'swing': -3, 'abd': 4, 'knee': 6, 'foot_pitch': 0},
                 'm': {'swing': 4, 'abd': 4, 'knee': 8, 'foot_pitch': 0}},
        'eye_open': 1.0, 'gaze_x': 0, 'gaze_y': 0,
        'brow_lift': 0.2, 'brow_angle': 0,
        'smile': 0.3, 'mouth_open': 0.05, 'mouth_o': 0,
        'hair_lag': (0, 0), 'apron_sway': 0,
        '_palms': {},
    }

def pose_for_frame(frame):
    p = default_pose(frame)
    if frame < 120:
        _shot1(p, frame)
    elif frame < 300:
        _shot2(p, frame)
    elif frame < 450:
        _shot3(p, frame)
    else:
        _shot4(p, frame)
    # hair lag from head velocity + impact events (deterministic)
    f0 = max(0, frame - 5)
    p_prev = pose_for_frame_raw(f0) if f0 != frame else None
    if p_prev is not None:
        h1 = char_mod.approx_head_world(p)
        h0 = char_mod.approx_head_world(p_prev)
        vx = (h1[0]-h0[0]) * -1.4; vy = (h1[1]-h0[1]) * -1.1
        # world -> char local (yaw only)
        cy, sy = dcos(-p['yaw']), dsin(-p['yaw'])
        lx = vx*cy + (h1[2]-h0[2])*-0.0  # dominant x/y kept simple; z-velocity ignored for puffs
        ly = vy
        ev = damp_osc(frame, [(351, 0.030), (396, 0.020), (432, 0.026), (449, 0.022)], amp=1.0)
        p['hair_lag'] = (clamp(lx, -0.045, 0.045), clamp(ly + ev, -0.05, 0.05))
    return p

def pose_for_frame_raw(frame):
    """pose_for_frame without hair-lag recursion (head zeroed anyway)."""
    p = default_pose(frame)
    if frame < 120: _shot1(p, frame)
    elif frame < 300: _shot2(p, frame)
    elif frame < 450: _shot3(p, frame)
    else: _shot4(p, frame)
    return p

def _shot1(p, f):
    p['root'] = (-1.55, 0.905 + 0.004 * math.sin(f * 0.11), 0.10)
    p['yaw'] = track(f, [(0, 34), (60, 30), (119, 38)])
    p['torso_pitch'] = 5 + 1.1 * math.sin(f * 2 * math.pi / 102)
    p['head_roll'] = track(f, [(0, 2), (70, 9), (119, 5)])   # curious tilt as it lifts
    # near (m) arm holds crane up; far arm relaxes, then starts to rise at end (pre-run)
    p['arms']['m'] = {'swing': track(f, [(0, 24), (50, 30), (119, 42)], 'io'), 'abd': 20,
                      'elbow': track(f, [(0, 92), (119, 78)], 'io'), 'wrist_bend': -18, 'curl': 0.32}
    p['arms']['p'] = {'swing': track(f, [(0, -4), (119, 18)], 'io'), 'abd': 14,
                      'elbow': track(f, [(0, 18), (119, 45)], 'io'), 'wrist_bend': 0, 'curl': 0.3}
    p['brow_lift'] = track(f, [(0, 0.15), (35, 0.35), (58, 1.0), (119, 0.75)])
    p['brow_angle'] = track(f, [(0, 0), (40, -0.2), (119, 0.1)])
    p['mouth_o'] = track(f, [(0, 0), (38, 0), (54, 0.85), (82, 0.25), (119, 0.1)])
    p['smile'] = track(f, [(0, 0.3), (60, 0.45), (119, 0.65)])
    p['mouth_open'] = track(f, [(0, 0.05), (54, 0.15), (90, 0.32), (119, 0.18)])
    p['eye_open'] = blink_open(f, 1.0)
    p['apron_sway'] = 2 * math.sin(f * 0.2)

def _run_legs(p, f, phase):
    for sname, ph in (('p', phase), ('m', phase + 0.5)):
        s = math.sin(2 * math.pi * ph)
        p['legs'][sname]['swing'] = 40 * s
        p['legs'][sname]['knee'] = 10 + 52 * (max(0.0, math.sin(2 * math.pi * ph + 0.95)) ** 1.4)
        p['legs'][sname]['foot_pitch'] = -16 * max(0.0, math.sin(2 * math.pi * ph + 2.4))
        p['legs'][sname]['abd'] = 3
    sp = math.sin(2 * math.pi * phase)
    p['arms']['p'].update({'swing': -30 * sp, 'abd': 13, 'elbow': 62 + 16 * sp, 'curl': 0.35})
    p['arms']['m'].update({'swing': 30 * sp, 'abd': 13, 'elbow': 62 - 16 * sp, 'curl': 0.35})

def _shot2(p, f):
    fq = quantize(f, 2)                      # body acting on twos
    x = root_x_shot2(fq)
    z = track(fq, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)])
    phase = stride_phase_from_x(x)
    bob = 0.038 * (0.5 - 0.5 * math.cos(4 * math.pi * phase))
    p['root'] = (x, 0.905 + bob - 0.02, z)
    dz = track(fq + 2, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)]) - z
    p['yaw'] = 78 + clamp(dz * 260, -20, 20) * -1
    p['yaw'] = clamp(p['yaw'], 58, 98)
    duck = track(fq, [(0, 0), (224, 0), (233, 27), (242, 27), (252, 0), (299, 0)], 'io')
    p['torso_pitch'] = 15 + duck + 2.2 * math.sin(4 * math.pi * phase)
    p['torso_roll'] = 4.5 * math.sin(2 * math.pi * phase)
    p['root'] = (x, p['root'][1] - duck * 0.0028, z)
    _run_legs(p, fq, phase)
    if duck > 3:
        for sname in ('p', 'm'):
            p['arms'][sname]['abd'] = max(4, p['arms'][sname]['abd'] - duck * 0.3)
            p['arms'][sname]['elbow'] += duck * 0.35
    p['head_roll'] = 3 * math.sin(2 * math.pi * phase + 0.6)
    p['brow_lift'] = track(f, [(120, 0.4), (200, 0.15), (260, 0.35), (300, 0.55)])
    p['brow_angle'] = track(f, [(120, 0.1), (270, 0.35), (300, 0.5)])
    p['smile'] = track(f, [(120, 0.25), (220, -0.1), (300, 0.0)])
    p['mouth_open'] = track(f, [(120, 0.12), (240, 0.3), (300, 0.22)])
    p['eye_open'] = blink_open(f, 1.0)
    p['apron_sway'] = 9 * math.sin(4 * math.pi * phase + 1.2) + damp_osc(f, [(233, 6)], decay=10)

def _blend_legs(p, target, t):
    for sname in ('p', 'm'):
        for k in ('swing', 'knee', 'foot_pitch', 'abd'):
            p['legs'][sname][k] = lerp(p['legs'][sname].get(k, 0), target[sname][k], t)

def _shot3(p, f):
    fq = quantize(f, 2) if f < 396 else f    # fast slip/leap recovery on ones
    x = track(fq, [(300, 4.35), (335, 4.95), (351, 5.25), (368, 5.55), (395, 5.78),
                   (410, 6.15), (432, 6.85), (449, 6.95)], 'io')
    z = track(fq, [(300, -0.10), (351, 0.05), (395, -0.12), (432, -0.38), (449, -0.48)])
    phase = stride_phase_from_x(x)
    if f < 345:
        bob = 0.038 * (0.5 - 0.5 * math.cos(4 * math.pi * phase))
        p['root'] = (x, 0.885 + bob, z)
        _run_legs(p, fq, phase)
        p['torso_pitch'] = 16 - seg(f, 300, 345) * 6
    # slip pose (near foot m slides forward, far leg trails)
    slip = {'m': {'swing': 52, 'abd': 6, 'knee': 9, 'foot_pitch': -4},
            'p': {'swing': -26, 'abd': 4, 'knee': 34, 'foot_pitch': -18}}
    leap = {'m': {'swing': -18, 'abd': 7, 'knee': 58, 'foot_pitch': -38},
            'p': {'swing': -34, 'abd': 5, 'knee': 72, 'foot_pitch': -42}}
    kneel = {'m': {'swing': 6, 'abd': 8, 'knee': 96, 'foot_pitch': -55},
             'p': {'swing': 48, 'abd': 6, 'knee': 72, 'foot_pitch': 6}}
    if 345 <= f < 396:
        t = smooth(seg(f, 345, 360))
        _blend_legs(p, slip, t)
        p['root'] = (x, lerp(0.885, 0.825, t) - 0.03 * math.sin(seg(f, 351, 368) * math.pi), z)
    elif 396 <= f < 436:
        t = smooth(seg(f, 390, 406))
        _blend_legs(p, leap, t) if f >= 390 else None
        arc = math.sin(seg(f, 396, 436) * math.pi)
        p['root'] = (x, 0.84 + 0.34 * arc + 0.06, z)
        p['body_pitch'] = track(f, [(396, 6), (420, -10), (436, 2)], 'io')
    elif f >= 436:
        t = smooth(seg(f, 436, 449))
        _blend_legs(p, kneel, t)
        p['root'] = (x, lerp(0.90, 0.775, t), z)
        p['body_pitch'] = track(f, [(436, 2), (449, 0)], 'io')
    p['yaw'] = track(f, [(300, 76), (351, 82), (410, 70), (449, 62)], 'io')
    p['torso_pitch'] = track(f, [(300, 16), (351, 10), (368, -9), (395, 8), (420, 22), (449, 14)], 'io')
    p['torso_roll'] = track(f, [(300, 0), (351, 0), (362, -17), (382, 11), (400, -5), (449, 0)], 'io')
    # arms: m = reach arm; p = balance arm
    p['arms']['m'] = {
        'swing': track(f, [(300, 20), (351, 35), (368, 70), (396, 55), (415, 105), (432, 128), (449, 96)], 'io'),
        'abd': track(f, [(300, 13), (368, 30), (420, 10), (449, 16)], 'io'),
        'elbow': track(f, [(300, 60), (368, 25), (415, 30), (432, 10), (449, 55)], 'io'),
        'wrist_bend': -8, 'curl': track(f, [(300, 0.3), (415, 0.12), (430, 0.15), (438, 0.85), (449, 0.7)], 'io')}
    p['arms']['p'] = {
        'swing': track(f, [(300, -20), (351, -15), (362, 135), (378, 45), (392, 95), (415, -25), (449, 5)], 'io'),
        'abd': track(f, [(300, 13), (362, 38), (400, 22), (449, 15)], 'io'),
        'elbow': track(f, [(300, 55), (362, 15), (400, 35), (449, 60)], 'io'),
        'wrist_bend': 0, 'curl': 0.35}
    p['brow_lift'] = track(f, [(300, 0.55), (355, 1.0), (400, 0.6), (449, 0.5)])
    p['brow_angle'] = track(f, [(300, 0.5), (355, -0.3), (405, 0.65), (449, 0.3)])
    p['mouth_o'] = track(f, [(300, 0), (352, 0), (362, 0.95), (388, 0.4), (420, 0), (449, 0.1)])
    p['mouth_open'] = track(f, [(300, 0.22), (380, 0.25), (420, 0.35), (449, 0.3)])
    p['smile'] = track(f, [(300, 0.0), (380, -0.25), (420, 0.1), (449, 0.45)])
    p['eye_open'] = blink_open(f, 1.0)
    p['apron_sway'] = 12 * math.sin(seg(f, 351, 400) * math.pi) + damp_osc(f, [(351, 14), (432, 8)], decay=11)

def _shot4(p, f):
    settle = 0.028 * math.exp(-(f - 450) / 16) * math.sin((f - 450) * 0.55)
    p['root'] = (6.95, 0.79 + settle, -0.48)
    p['yaw'] = track(f, [(450, 62), (520, 55), (599, 48)], 'io')
    laugh = track(f, [(450, 0), (468, 1), (498, 1), (512, 0), (599, 0)], 'io')
    p['torso_pitch'] = track(f, [(450, 14), (490, 9), (599, 7)], 'io') - laugh * 5
    p['torso_roll'] = track(f, [(450, 0), (599, -3)], 'io') + laugh * 2.2 * math.sin(f * 0.85)
    p['legs'] = {'m': {'swing': 6, 'abd': 8, 'knee': 96, 'foot_pitch': -55},
                 'p': {'swing': 48, 'abd': 7, 'knee': 72, 'foot_pitch': 6}}
    # both arms cradle the crane; m arm lowers as crane hops to sunflower
    p['arms']['m'] = {'swing': track(f, [(450, 92), (500, 78), (545, 52), (599, 38)], 'io'), 'abd': 17,
                      'elbow': track(f, [(450, 58), (545, 72), (599, 55)], 'io'), 'wrist_bend': -14,
                      'curl': track(f, [(450, 0.65), (520, 0.6), (545, 0.25), (599, 0.3)], 'io')}
    p['arms']['p'] = {'swing': track(f, [(450, 70), (545, 46), (599, 34)], 'io'), 'abd': 19,
                      'elbow': track(f, [(450, 66), (545, 78), (599, 58)], 'io'), 'wrist_bend': -14,
                      'curl': track(f, [(450, 0.65), (520, 0.6), (545, 0.25), (599, 0.3)], 'io')}
    p['eye_open'] = clamp(blink_open(f, 1.0) * (1 - 0.96 * laugh), 0.03, 1.0)
    p['smile'] = track(f, [(450, 0.5), (480, 1.0), (515, 0.75), (550, 0.55), (575, 0.95), (599, 1.0)])
    p['mouth_open'] = track(f, [(450, 0.3), (478, 0.88), (505, 0.7), (525, 0.12), (550, 0.2), (575, 0.45), (599, 0.4)])
    p['mouth_o'] = track(f, [(450, 0), (540, 0), (550, 0.8), (562, 0), (599, 0)])
    p['brow_lift'] = track(f, [(450, 0.5), (490, 0.75), (540, 0.4), (599, 0.55)])
    p['brow_angle'] = track(f, [(450, 0.3), (500, -0.15), (599, -0.1)])
    p['head_roll'] = track(f, [(450, 0), (500, 5), (545, 8), (599, 4)], 'io')
    p['apron_sway'] = damp_osc(f, [(449, 7)], decay=16) + laugh * 3 * math.sin(f * 0.85 + 1)

# ---------------------------------------------------------------- crane
def _palm_world(pose, sname):
    rig = char_mod.compute_rig(pose)
    J = rig['joints_local']
    side = 1 if sname == 'p' else -1
    u, vaxis, n = char_mod.hand_frame_local(J[f'wrist_{sname}'], J[f'farm_dir_{sname}'], pose['arms'][sname])
    fr = rig['frame']
    palm_c = fr.pt(vadd(J[f'wrist_{sname}'], vmul(u, 0.045)))
    return palm_c, fr.apply_dir(n), fr.apply_dir(u), rig

def _crane_key_path(f, keys):
    xs = [(k[0], k[1][0]) for k in keys]; ys = [(k[0], k[1][1]) for k in keys]; zs = [(k[0], k[1][2]) for k in keys]
    return (track(f, xs, 'io'), track(f, ys, 'io'), track(f, zs, 'io'))

def crane_for_frame(f, pose):
    """Returns dict pos/yaw/pitch/roll/flap_deg/flap_phase(rendered). Pure in f given pose(f)."""
    if f < 120:
        palm, nrm, uw, _ = _palm_world(pose, 'm')
        off_keys = [(0, (0, 0.055, 0)), (18, (0, 0.055, 0)), (35, (0, 0.030, -0.05)),
                    (52, (0.24, 0.44, -0.15)), (78, (0.44, 0.62, -0.22)), (100, (0.60, 0.72, -0.26)), (119, (0.72, 0.80, -0.24))]
        off = _crane_key_path(f, off_keys)
        pos = vadd(palm, off)
        # sit on palm: align lift-off start exactly with palm normal offset
        rise = seg(f, 35, 52)
        pos = lerp3(pos, vadd(palm, vmul(nrm, 0.055)), 1 - seg(f, 0, 35))
        yaw = track(f, [(0, 30), (40, 68), (80, 87), (119, 92)])
        pitch = track(f, [(0, 6), (35, 10), (55, -22), (90, -8), (119, -4)])
        roll = track(f, [(0, 0), (60, 10), (119, -6)])
        phase = track(f, [(0, 0), (20, 0.25), (35, 0.5), (52, 2.2), (75, 4.6), (95, 5.4), (119, 6.1)])
        amp = track(f, [(0, 0.35), (35, 0.5), (52, 1.0), (80, 0.55), (119, 0.45)])
        flap = -12 + amp * 32 * math.sin(2 * math.pi * phase)
        if f < 18: flap = -8 + 3 * math.sin(f * 1.7)
        return {'pos': pos, 'yaw': yaw, 'pitch': pitch, 'roll': roll, 'flap': flap, 'scale': 0.92}
    elif f < 300:
        keys = [(120, (-1.02, 2.02, 0.48)), (160, (-0.05, 1.86, 1.05)), (190, (1.25, 2.04, 0.85)),
                (211, (2.48, 2.04, 1.90)), (235, (3.35, 1.88, 0.75)), (270, (4.05, 1.98, 0.20)), (300, (4.75, 1.80, -0.05))]
        pos = _crane_key_path(f, keys)
        pos2 = _crane_key_path(min(302, f + 2), keys); pos1 = _crane_key_path(max(120, f - 2), keys)
        v = vsub(pos2, pos1)
        yaw = math.degrees(math.atan2(v[0], v[2])) if vlen(v) > 1e-6 else 80
        pitch = clamp(-math.degrees(math.atan2(v[1], math.hypot(v[0], v[2]))) * 0.8, -35, 35)
        roll = clamp(14 * math.sin(f * 0.21), -20, 20)
        phase = track(f, [(120, 6.1), (180, 10.8), (211, 13.2), (235, 15.2), (300, 20.0)])
        amp = track(f, [(120, 0.7), (205, 0.85), (218, 0.35), (240, 0.9), (300, 0.8)])
        flap = -6 + amp * 36 * math.sin(2 * math.pi * phase)
        return {'pos': pos, 'yaw': yaw, 'pitch': pitch, 'roll': roll, 'flap': flap, 'scale': 1.18}
    elif f < 450:
        keys = [(300, (4.75, 1.80, -0.05)), (330, (5.45, 1.66, -0.28)), (351, (5.95, 1.52, -0.45)),
                (380, (6.55, 1.68, -0.60)), (410, (6.95, 1.88, -0.62)), (432, (7.30, 2.00, -0.55))]
        pos = _crane_key_path(f, keys)
        palm, nrm, uw, _ = _palm_world(pose, 'm')
        hand_pos = vadd(palm, vmul(nrm, 0.045))
        blend = smooth(seg(f, 402, 430))
        pos = lerp3(pos, hand_pos, blend)
        if f >= 432:
            pos = hand_pos
        pos2 = _crane_key_path(min(434, f + 2), keys)
        yaw = track(f, [(300, 80), (351, 85), (410, 78), (432, 65), (449, 20)])
        pitch = track(f, [(300, 8), (340, 18), (380, -6), (410, -14), (432, -4), (449, 4)])
        roll = clamp(16 * math.sin(f * 0.3), -22, 22) * (1 - seg(f, 425, 440))
        phase = track(f, [(300, 20.0), (340, 23.2), (380, 26.0), (410, 28.6), (432, 30.4), (449, 30.7)])
        amp = track(f, [(300, 0.8), (380, 0.9), (420, 0.7), (432, 0.25), (449, 0.12)])
        flap = -8 + amp * 38 * math.sin(2 * math.pi * phase) - seg(f, 432, 440) * 18
        return {'pos': pos, 'yaw': yaw, 'pitch': pitch, 'roll': roll, 'flap': flap, 'scale': 1.0}
    else:
        palm_m, nrm_m, _, _ = _palm_world(pose, 'm')
        palm_p, nrm_p, _, _ = _palm_world(pose, 'p')
        mid = vmul(vadd(palm_m, palm_p), 0.5)
        held = vadd(mid, (0, 0.055, 0))
        head_w = char_mod.approx_head_world(pose)
        to_head = vnorm(vsub(head_w, held))
        lean_pos = vadd(held, vadd(vmul(to_head, 0.36), (0, 0.13, 0)))
        lean = smooth(seg(f, 538, 548)) * (1 - smooth(seg(f, 558, 575)))
        pos = lerp3(held, lean_pos, lean)
        pat = pulse(f, 550, 5) + pulse(f, 560, 5)
        pos = (pos[0], pos[1] + pat * 0.02, pos[2])
        yaw_to_head = math.degrees(math.atan2(to_head[0], to_head[2]))
        yaw = lerp(track(f, [(450, 20), (599, 28)]), yaw_to_head, lean)
        pitch = lerp(track(f, [(450, 2), (599, 6)]), -24, lean) + pat * 10
        roll = 6 * math.sin(f * 0.4) * (1 - lean) + pat * 6
        phase = track(f, [(450, 30.7), (500, 31.4), (538, 32.0), (552, 34.6), (565, 36.2), (599, 37.0)])
        amp = track(f, [(450, 0.15), (505, 0.3), (538, 0.25), (550, 1.0), (562, 0.5), (599, 0.18)])
        flap = -10 + amp * 34 * math.sin(2 * math.pi * phase)
        return {'pos': pos, 'yaw': yaw, 'pitch': pitch, 'roll': roll, 'flap': flap, 'scale': 1.0}

def second_crane(f):
    """Tiny crane waking in the sunflower pot, f540-599."""
    if f < 540:
        return None
    rise = smooth(seg(f, 540, 578))
    pos = (5.90, 0.62 + 0.22 * rise, 0.38)
    flap = lerp(-52, 6, rise) + (8 * math.sin(2 * math.pi * track(f, [(540, 0), (599, 3)])) * rise)
    return {'pos': pos, 'yaw': lerp(140, 165, rise), 'pitch': -8 * rise, 'roll': 0,
            'flap': flap, 'scale': lerp(0.42, 0.55, rise)}

# ---------------------------------------------------------------- head look
def _look_target(f):
    if f < 450:
        pf = pose_for_frame_raw(f)
        return crane_for_frame(f, pf)['pos']
    # shot 4: crane in hands / lean -> camera for final grin
    pf = pose_for_frame_raw(f)
    cr = crane_for_frame(f, pf)['pos']
    if f < 562:
        return cr
    cam = camera_for_frame(f)
    t = smooth(seg(f, 568, 592))
    return lerp3(cr, cam[0], t)

def _desired_angles(pose, target, head_w):
    d = vnorm(vsub(target, head_w))
    cy, sy = dcos(-pose['yaw']), dsin(-pose['yaw'])
    dl = (d[0]*cy + d[2]*sy, d[1], -d[0]*sy + d[2]*cy)
    yaw_des = clamp(math.degrees(math.atan2(dl[0], dl[2])), -58, 58)
    pitch_des = clamp(-math.degrees(math.asin(clamp(dl[1], -1, 1))), -38, 48)  # + = look down
    return yaw_des, pitch_des

def head_look(f, pose):
    """Head lags target by 3f; eyes lead by 2f (on ones)."""
    shot_start = 0 if f < 120 else 120 if f < 300 else 300 if f < 450 else 450
    lag_f = max(shot_start, f - 3)
    pose_lag = pose_for_frame_raw(lag_f)
    tgt_lag = _look_target(lag_f)
    head_w = char_mod.approx_head_world(pose_lag)
    yaw_des, pitch_des = _desired_angles(pose_lag, tgt_lag, head_w)
    pose['head_yaw'] = yaw_des
    pose['head_pitch'] = pitch_des + track(f, [(450, 0), (599, 0)]) * 0  # base pitch from look only
    if 450 <= f <= 515:  # laugh: head tips back (offsets look-up further)
        pose['head_pitch'] -= track(f, [(465, 0), (485, 13), (510, 2)])
    lead_f = min(599, f + 2)
    if lead_f >= 450 and f < 450: lead_f = 449
    if f < 120: lead_f = min(119, f + 2)
    elif f < 300: lead_f = min(299, f + 2)
    elif f < 450: lead_f = min(449, f + 2)
    else: lead_f = min(599, f + 2)
    pose_lead = pose_for_frame_raw(lead_f)
    tgt_lead = _look_target(lead_f)
    head_w2 = char_mod.approx_head_world(pose)
    yaw2, pitch2 = _desired_angles(pose_lead, tgt_lead, head_w2)
    pose['gaze_x'] = clamp((yaw2 - pose['head_yaw']) / 26.0, -1, 1)
    pose['gaze_y'] = clamp(((-pitch2) - (-pose['head_pitch'])) / 18.0, -1, 1)
    return pose

# ---------------------------------------------------------------- camera
def camera_for_frame(f):
    if f < 120:
        pos = (track(f, [(0, -1.82), (119, -1.38)]), track(f, [(0, 1.70), (119, 1.62)]),
               track(f, [(0, 2.62), (119, 1.82)]))
        tgt = (track(f, [(0, -1.58), (119, -1.38)]), track(f, [(0, 1.40), (119, 1.46)]),
               track(f, [(0, 0.15), (119, 0.24)]))
        focal = track(f, [(0, 50), (119, 54)])
    elif f < 300:
        pos = (track(f, [(120, -2.75), (210, 0.45), (300, 3.15)], 'io'),
               track(f, [(120, 2.05), (300, 1.98)], 'io'),
               track(f, [(120, 4.75), (300, 4.25)], 'io'))
        tgt = (track(f, [(120, -1.35), (210, 1.45), (300, 4.55)], 'io'),
               track(f, [(120, 1.16), (300, 1.24)], 'io'),
               track(f, [(120, 0.0), (300, -0.2)], 'io'))
        focal = 35
    elif f < 450:
        pos = (track(f, [(300, 2.80), (351, 4.05), (410, 5.05), (449, 5.75)], 'io'),
               track(f, [(300, 1.38), (380, 1.28), (432, 1.34), (449, 1.42)], 'io'),
               track(f, [(300, 4.05), (449, 3.45)], 'io'))
        tgt = (track(f, [(300, 4.55), (380, 5.75), (432, 6.75), (449, 6.75)], 'io'),
               track(f, [(300, 1.30), (410, 1.52), (432, 1.72), (449, 1.38)], 'io'),
               track(f, [(300, 0.0), (432, -0.45), (449, -0.5)], 'io'))
        focal = 42
    else:
        pos = (track(f, [(450, 5.45), (545, 5.65), (599, 5.98)], 'io'),
               track(f, [(450, 1.62), (599, 1.58)], 'io'),
               track(f, [(450, 3.25), (545, 2.90), (599, 2.38)], 'io'))
        tgt = (track(f, [(450, 7.38), (545, 7.05), (599, 6.92)], 'io'),
               track(f, [(450, 1.45), (545, 1.45), (599, 1.42)], 'io'),
               track(f, [(450, 0.0), (545, -0.05), (599, -0.35)], 'io'))
        focal = track(f, [(450, 38), (545, 44), (599, 54)])
    return (pos, tgt, focal)

# ---------------------------------------------------------------- particles
def splash_particles(f):
    if f < 351 or f > 400:
        return []
    t = (f - 351) / 30.0
    out = []
    origin = (5.38, 0.05, 0.14)
    for i in range(42):
        seed = i * 2654435761 % 10007 / 10007.0
        seed2 = (i * 40503 + 12345) % 997 / 997.0
        ang = seed * 6.283; spd = 0.4 + seed2 * 1.7; up = 0.9 + ((i * 7919 + 999) % 997 / 997.0) * 1.9
        delay = ((i * 104729 + 77) % 1000 / 1000.0) * 0.07
        tt = max(0.0, t - delay)
        if tt * 30 > 15: continue
        x = origin[0] + math.cos(ang) * spd * tt * 0.55
        z = origin[2] + math.sin(ang) * spd * tt * 0.45
        y = origin[1] + up * tt - 4.9 * tt * tt
        if y < 0.02: continue
        r = 0.017 * (1 - tt * 0.7) + 0.005
        out.append(((x, y, z), max(0.004, r)))
    return out

def ripple_rings(f):
    if f < 351 or f > 430:
        return []
    out = []
    cx, cz = 5.42, 0.12
    for k in range(3):
        start = 351 + k * 9
        if f < start: continue
        age = (f - start)
        r = 0.10 + age * 0.016
        alpha = int(clamp(190 - age * 2.4, 0, 190))
        if alpha <= 0: continue
        out.append((cx, cz, r, alpha))
    return out

POLLEN = []
for _i in range(26):
    _s1 = (_i * 2654435761 % 10007) / 10007.0
    _s2 = (_i * 40503 % 997) / 997.0
    POLLEN.append((-2 + _s1 * 9.5, 0.35 + _s2 * 2.1, -1.1 + ((_i * 97) % 31) / 31.0 * 3.0, _i))

def pollen_particles(f):
    out = []
    for (x0, y0, z0, i) in POLLEN:
        x = x0 + ((f * 0.0035 * (0.5 + (i % 5) * 0.2)) % 1.5)
        y = y0 + 0.06 * math.sin(f * 0.05 + i * 1.7)
        z = z0 + 0.05 * math.cos(f * 0.04 + i * 2.3)
        out.append(((x, y, z), 0.006 + 0.002 * math.sin(f * 0.2 + i)))
    return out

# ---------------------------------------------------------------- full eval
def evaluate_frame(f):
    pose = pose_for_frame_raw(f)
    # hair lag (needs only raw poses, no recursion into head look)
    pose = head_look(f, pose)
    rig = char_mod.compute_rig(pose)
    # apron sway / hair lag post-pass
    pose['hair_lag'] = _hair_lag(f, pose)
    rig = char_mod.compute_rig(pose)
    crane = crane_for_frame(f, pose_for_frame_raw(f))
    cam = camera_for_frame(f)
    return {'frame': f, 'pose': pose, 'rig': rig, 'crane': crane,
            'crane2': second_crane(f), 'camera': cam}

def _hair_lag(f, pose):
    f0 = max(0 if f < 120 else 120 if f < 300 else 300 if f < 450 else 450, f - 5)
    p0 = pose_for_frame_raw(f0)
    h1 = char_mod.approx_head_world(pose); h0 = char_mod.approx_head_world(p0)
    # world velocity -> char-local x/y (yaw rotation)
    cy, sy = dcos(-pose['yaw']), dsin(-pose['yaw'])
    vxw, vzw = h1[0]-h0[0], h1[2]-h0[2]
    lx = -(vxw*cy + vzw*sy) * 1.5
    ly = -(h1[1]-h0[1]) * 1.2
    ev = damp_osc(f, [(216, 0.028), (351, 0.034), (396, 0.020), (432, 0.028), (449, 0.024)])
    return (clamp(lx, -0.05, 0.05), clamp(ly + ev, -0.055, 0.055))

def hanging_planter_angle(f):
    if f < 211:
        return 1.2 * math.sin(f * 0.06)
    t = f - 211
    return 1.2 * math.sin(f * 0.06) + 9.0 * math.exp(-t / 34) * math.sin(t * 0.34)

def sunflower_state(f):
    yaw = track(f, [(0, 18), (495, 18), (535, -28), (599, -22)], 'io')
    pitch = track(f, [(0, 8), (520, 8), (560, 16), (599, 12)], 'io')
    bloom = track(f, [(0, 0.30), (505, 0.30), (545, 0.88), (599, 0.88)], 'io')
    return yaw, pitch, bloom

def footstep_frames():
    """Frames where a stride foot plants (phase crosses quarter points), f120-350."""
    frames = []
    prev = None
    for f in range(120, 352):
        ph = stride_phase_from_x(root_x_shot2(f)) if f < 300 else stride_phase_from_x(track(f, [(300, 4.35), (335, 4.95), (351, 5.25)]))
        for k in (0.25, 0.75):
            cyc = ph - k
            if prev is not None and int(prev) != int(cyc) and abs(cyc - round(cyc)) < 0.5:
                if not frames or f - frames[-1] > 4:
                    frames.append(f)
        prev = ph
    return frames
