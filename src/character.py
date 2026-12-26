"""Nia — code-authored articulated rig (SKILL §6).

Layered Bézier planes in a 3D group at real depth offsets; named pivots
(hips/spine/neck/head/jaw-area, near/far arms with elbow/wrist/fingers,
near/far legs with knee/ankle, hair puffs, apron ties) evaluated by FK
from pose angles. One pure function of frame: compute_rig(pose) then
draw_character(R, pose, rig). Pose fields are documented in animation.py.
"""
import math
from engine3d import *

C = {
    'skin': hexrgb('#B97A56'), 'skin_sh': hexrgb('#96593C'), 'skin_hi': hexrgb('#D29A74'),
    'hair': hexrgb('#2E2233'), 'hair_sh': hexrgb('#1E1626'), 'hair_hi': hexrgb('#6B5178'),
    'eye': hexrgb('#D98A2B'), 'eye_sh': hexrgb('#8A5513'), 'eye_hi': hexrgb('#FFF4DE'),
    'overall': hexrgb('#7FA98C'), 'overall_sh': hexrgb('#5C8267'), 'overall_hi': hexrgb('#9AC2A4'),
    'cream': hexrgb('#F3E6CF'), 'cream_sh': hexrgb('#E2CFA9'),
    'mustard': hexrgb('#E3A93C'), 'mustard_sh': hexrgb('#C98A24'),
    'boots': hexrgb('#E4654F'), 'boots_sh': hexrgb('#C24E3B'),
    'mint': hexrgb('#8FD8C0'), 'outline': hexrgb('#2B2135'),
    'mouth': (110, 46, 48), 'tongue': (214, 120, 110), 'blush': (216, 116, 100),
    'brass': (212, 168, 84),
}

def catmull_closed(pts2, subdiv=3):
    """Smooth closed outline through 2D points (avoids faceted polygons)."""
    n = len(pts2); out = []
    for i in range(n):
        p0 = pts2[(i-1) % n]; p1 = pts2[i]; p2 = pts2[(i+1) % n]; p3 = pts2[(i+2) % n]
        for j in range(subdiv):
            t = j / subdiv; t2, t3 = t*t, t*t*t
            out.append((0.5*((2*p1[0]) + (-p0[0]+p2[0])*t + (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2 + (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3),
                        0.5*((2*p1[1]) + (-p0[1]+p2[1])*t + (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2 + (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)))
    return out

def bend_torso(p, torso_pitch, torso_roll):
    """Rotate upper-body local point about waist (0,0.02,0): roll(fwd axis) then pitch(lat axis)."""
    x, y, z = p
    dy = y - 0.02
    if torso_roll:
        cr, sr = dcos(torso_roll), dsin(torso_roll)
        x, dy = x*cr - dy*sr, x*sr + dy*cr
    if torso_pitch:
        cp, sp = dcos(torso_pitch), dsin(torso_pitch)
        dy, z = dy*cp - z*sp, dy*sp + z*cp
    return (x, 0.02 + dy, z)

def rot_x_vec(v, deg):
    c, s = dcos(deg), dsin(deg)
    return (v[0], v[1]*c - v[2]*s, v[1]*s + v[2]*c)

def limb_dir(swing, abd, side, torso_pitch=0.0):
    """Segment direction from hanging-down: swing=fwd/up in sagittal, abd=outward."""
    d = (side * dsin(abd), -dcos(swing) * dcos(abd), dsin(swing) * dcos(abd))
    d = vnorm(d)
    if torso_pitch:
        d = rot_x_vec(d, torso_pitch)
    return d

# ---------------------------------------------------------------- rig FK
def compute_rig(pose):
    fr = Frame3D(pose['root'], yaw=pose.get('yaw', 0), pitch=pose.get('body_pitch', 0),
                 roll=pose.get('body_roll', 0))
    tp = pose.get('torso_pitch', 0); tr = pose.get('torso_roll', 0)
    def B(p): return bend_torso(p, tp, tr)
    J = {}
    J['hip_c'] = (0, 0, 0)
    J['chest'] = B((0, 0.34, 0))
    J['neck'] = B((0, 0.50, 0.005))
    # head frame (char-local, then lifted to world)
    hf_local = Frame3D((0, 0, 0), yaw=pose.get('head_yaw', 0), pitch=pose.get('head_pitch', 0),
                       roll=pose.get('head_roll', 0))
    # head up in char local accounting torso bend: bend a direction (no waist translation)
    up_bent = bend_torso((0, 0.52, 0), tp, tr)
    # head center: neck + bent-up*0.155 rotated by head yaw/pitch around neck
    head_dir_up = hf_local.ay
    # apply torso bend rotation to head_dir_up approx via bend of a small vector at waist
    tmp = bend_torso((head_dir_up[0], 0.02 + head_dir_up[1], head_dir_up[2]), tp, tr)
    up_w = vnorm((tmp[0], tmp[1] - 0.02 - 0.0, tmp[2])) if False else vnorm(vsub(tmp, (0, 0.02, 0)))
    # simpler robust: rotate head_dir_up by torso pitch about x and roll about z
    v = head_dir_up
    v = (v[0]*dcos(tr) - v[1]*dsin(tr), v[0]*dsin(tr) + v[1]*dcos(tr), v[2])
    v = rot_x_vec(v, tp)
    fwd_v = hf_local.az
    fwd_v = (fwd_v[0]*dcos(tr) - fwd_v[1]*dsin(tr), fwd_v[0]*dsin(tr) + fwd_v[1]*dcos(tr), fwd_v[2])
    fwd_v = rot_x_vec(fwd_v, tp)
    right_v = vnorm(vcross(v, fwd_v))
    fwd_v = vnorm(vcross(right_v, v))
    head_c_local = vadd(J['neck'], vmul(v, 0.155))
    head_c_local = vadd(head_c_local, vmul(fwd_v, pose.get('head_fwd', 0.012)))
    hf = Frame3D(fr.pt(head_c_local))
    hf.ax = fr.apply_dir(right_v); hf.ay = fr.apply_dir(v); hf.az = fr.apply_dir(fwd_v)
    J['head_c'] = head_c_local
    # arms / legs per side (+1 = local +x side, -1 = local -x side)
    for side, sname in ((1, 'p'), (-1, 'm')):
        sh = B((side * 0.185, 0.455, 0.0))
        a = pose['arms'][sname]
        d1 = limb_dir(a['swing'], a['abd'], side, tp)
        el = vadd(sh, vmul(d1, 0.27))
        d2 = limb_dir(a['swing'] + a['elbow'], a['abd'] * 0.55, side, tp)
        wr = vadd(el, vmul(d2, 0.25))
        J[f'shoulder_{sname}'] = sh; J[f'elbow_{sname}'] = el; J[f'wrist_{sname}'] = wr
        J[f'uarm_dir_{sname}'] = d1; J[f'farm_dir_{sname}'] = d2
        hip = (side * 0.088, -0.02, 0)
        leg = pose['legs'][sname]
        t1 = limb_dir(leg['swing'], leg.get('abd', 3), side, 0)
        knee = vadd(hip, vmul(t1, 0.42))
        # shin: knee bend rotates shin backward (negative swing direction)
        t2 = limb_dir(leg['swing'] - leg['knee'], leg.get('abd', 3) * 0.5, side, 0)
        ankle = vadd(knee, vmul(t2, 0.40))
        J[f'hip_{sname}'] = hip; J[f'knee_{sname}'] = knee; J[f'ankle_{sname}'] = ankle
        J[f'thigh_dir_{sname}'] = t1; J[f'shin_dir_{sname}'] = t2
    rig = {'frame': fr, 'head_frame': hf, 'joints_local': J}
    rig['joints_world'] = {k: fr.pt(v) for k, v in J.items() if isinstance(v, tuple) and len(v) == 3 and k[0] != 'u' and 'dir' not in k}
    return rig

def approx_head_world(pose):
    rig = compute_rig({**pose, 'head_yaw': 0, 'head_pitch': 0, 'head_roll': 0})
    return rig['joints_world']['head_c']

# ---------------------------------------------------------------- drawing helpers
def cel_shade(R, color, n_world):
    d = max(0.0, vdot(n_world, R.SUN))
    b = 0.68 + 0.48 * d
    b = round(b / 0.13) * 0.13
    b = clamp(b, 0.66, 1.14)
    return tuple(int(clamp(c * b, 0, 255)) for c in color)

def tube_local(R, fr, a, b, w1, w2, color, outline_w=0.0026, layer=0.0, joint=True):
    """Limb as a real cel-shaded cylinder between char-local joints (no flat ribbons)."""
    a0 = vadd(a, (0, 0, layer)); b0 = vadd(b, (0, 0, layer))
    d = vnorm(vsub(b0, a0))
    a1 = vsub(a0, vmul(d, w1 * 0.20)); b1 = vadd(b0, vmul(d, w2 * 0.20))
    u = vcross(d, (1, 0, 0))
    if vlen(u) < 1e-5:
        u = vcross(d, (0, 1, 0))
    u = vnorm(u); v = vcross(d, u)
    seg = 10
    rings = []
    for end, w in ((a1, w1), (b1, w2)):
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg
            ring.append(vadd(end, vadd(vmul(u, math.cos(th) * w/2), vmul(v, math.sin(th) * w/2))))
        rings.append(ring)
    for i in range(seg):
        th = 2 * math.pi * (i + 0.5) / seg
        nloc = vnorm(vadd(vmul(u, math.cos(th)), vmul(v, math.sin(th))))
        col = cel_shade(R, color, fr.apply_dir(nloc))
        R.poly([fr.pt(rings[0][i]), fr.pt(rings[0][(i+1) % seg]),
                fr.pt(rings[1][(i+1) % seg]), fr.pt(rings[1][i])], col, flat=True)
    return u

def shape2d(R, fr, pts2, z, color, outline_w=0.0032, depth_bias=0.0, alpha=None):
    R.poly([fr.pt((x, y, z)) for x, y in pts2], color, outline=C['outline'], outline_w=outline_w,
           alpha=alpha, depth_bias=depth_bias)

def line2d(R, fr, pts2, z, color, w, depth_bias=-0.006):
    R.line([fr.pt((x, y, z)) for x, y in pts2], color, w, depth_bias=depth_bias)

# ---------------------------------------------------------------- character
def draw_character(R, pose, rig):
    fr = rig['frame']; hf = rig['head_frame']; J = rig['joints_local']
    tp = pose.get('torso_pitch', 0); tr = pose.get('torso_roll', 0)
    def B(p): return bend_torso(p, tp, tr)
    def BP(p): return fr.pt(B(p))          # bent torso-local -> world
    def shapeB(pts2, z, color, ow=0.0032):
        R.poly([BP((x, y, z)) for x, y in pts2], color, outline=C['outline'], outline_w=ow)

    # ---- far leg (side p when facing east is far; depth sort handles most) order irrelevant
    for sname, side in (('p', 1), ('m', -1)):
        leg = pose['legs'][sname]
        hip, knee, ankle = J[f'hip_{sname}'], J[f'knee_{sname}'], J[f'ankle_{sname}']
        # trouser thigh + shin
        tube_local(R, fr, hip, knee, 0.150, 0.118, C['overall'])
        tube_local(R, fr, knee, ankle, 0.108, 0.092, C['overall'])
        # rolled cuff near ankle (cream band along shin dir)
        cuff_a = vadd(ankle, vmul(J[f'shin_dir_{sname}'], -0.085))
        tube_local(R, fr, cuff_a, vadd(ankle, vmul(J[f'shin_dir_{sname}'], 0.012)), 0.104, 0.100, C['cream'], joint=False)
        # boot: ankle -> toe
        fp = leg.get('foot_pitch', 0)
        toe_dir = vnorm((side * 0.05, -0.30 + math.radians(fp) * 0.4, 1.0))
        toe = vadd(ankle, vmul(toe_dir, 0.175))
        tube_local(R, fr, vadd(ankle, (0, 0.02, 0)), toe, 0.092, 0.070, C['boots'])
        sole_a = vadd(ankle, (0, -0.045, -0.01)); sole_b = vadd(toe, (0, -0.042, 0.005))
        R.line([fr.pt(sole_a), fr.pt(sole_b)], C['boots_sh'], 0.009)
        J[f'toe_{sname}'] = toe
    rig['joints_world'].update({f'toe_{s}': fr.pt(J[f'toe_{s}']) for s in ('p', 'm')})

    # ---- far arm behind torso (drawn first is fine; depth sort decides)
    _draw_arm(R, fr, pose, J, 'p', side=1, far=True)
    # ---- torso clothing
    _draw_torso(R, pose, B, BP, fr)
    # ---- near arm
    _draw_arm(R, fr, pose, J, 'm', side=-1, far=False)

    # ---- neck + head
    neck = J['neck']
    tube_local(R, fr, B((0, 0.40, 0)), neck, 0.082, 0.072, C['skin'], joint=False)
    _draw_head(R, pose, fr, hf, J)
    return rig

def _draw_arm(R, fr, pose, J, sname, side, far):
    a = pose['arms'][sname]
    sh, el, wr = J[f'shoulder_{sname}'], J[f'elbow_{sname}'], J[f'wrist_{sname}']
    d1, d2 = J[f'uarm_dir_{sname}'], J[f'farm_dir_{sname}']
    # sleeve (upper arm cream, rolled cuff at elbow)
    tube_local(R, fr, sh, el, 0.098, 0.084, C['cream'])
    cuff_b = vadd(el, vmul(d1, -0.055))
    tube_local(R, fr, cuff_b, vadd(el, vmul(d1, 0.010)), 0.090, 0.088, C['cream_sh'], joint=False)
    # forearm skin
    tube_local(R, fr, el, wr, 0.076, 0.058, C['skin'])
    # hand
    _draw_hand(R, fr, pose, sname, side, wr, d2, a)

def hand_frame_local(wrist, d2, a):
    wrist_bend = a.get('wrist_bend', 0)
    u = vnorm(vadd(d2, vmul((0, 0, 1), math.radians(wrist_bend) * 0.4)))
    vaxis = vcross(u, (0, 0, 1))
    if vlen(vaxis) < 1e-5:
        vaxis = (1, 0, 0)
    vaxis = vnorm(vaxis)
    n = vnorm(vcross(vaxis, u))
    return u, vaxis, n

def _draw_hand(R, fr, pose, sname, side, wrist, d2, a):
    curl = a.get('curl', 0.25)
    u, vaxis, n = hand_frame_local(wrist, d2, a)
    palm_c = vadd(wrist, vmul(u, 0.045))
    # palm outline in hand plane
    raw = [(-0.040, -0.014), (-0.047, 0.006), (-0.046, 0.030), (-0.040, 0.052), (-0.028, 0.068),
           (-0.010, 0.078), (0.010, 0.078), (0.028, 0.068), (0.040, 0.052), (0.046, 0.030), (0.045, 0.006), (0.038, -0.014)]
    pts_local = []
    for (vx, uy) in catmull_closed(raw, 3):
        p = vadd(vadd(wrist, vmul(vaxis, vx)), vmul(u, uy))
        pts_local.append(fr.pt(p))
    R.poly(pts_local, C['skin'], outline=C['outline'], outline_w=0.0026)
    # fingers: 4, curl rotates toward -n (into palm)
    flens = [0.036, 0.043, 0.040, 0.031]
    for i in range(4):
        off = -0.030 + i * 0.020
        base = vadd(vadd(wrist, vmul(vaxis, off)), vmul(u, 0.068))
        dseg1 = vnorm(vadd(u, vmul(n, -curl * 0.9)))
        mid = vadd(base, vmul(dseg1, flens[i]))
        dseg2 = vnorm(vadd(u, vmul(n, -curl * 1.7)))
        tip = vadd(mid, vmul(dseg2, flens[i] * 0.72))
        tube_local(R, fr, base, mid, 0.0185, 0.0165, C['skin'])
        tube_local(R, fr, mid, tip, 0.0165, 0.0135, C['skin'])
    # thumb on the side toward palm-front
    toff = -side * 0.042
    tbase = vadd(vadd(wrist, vmul(vaxis, toff)), vmul(u, 0.028))
    tdir = vnorm(vadd(vmul(u, 0.75), vadd(vmul(vaxis, -side * 0.45), vmul(n, -curl * 0.7))))
    ttip = vadd(tbase, vmul(tdir, 0.052))
    tube_local(R, fr, tbase, ttip, 0.021, 0.015, C['skin'])
    palm_world = fr.pt(palm_c)
    # stash for prop attachment (world + palm normal/up in world)
    pose.setdefault('_palms', {})[sname] = {
        'center': palm_world, 'normal_w': fr.apply_dir(n), 'u_w': fr.apply_dir(u),
        'wrist_w': fr.pt(wrist)}

TORSO_RINGS = [(0.56, 0.068, 0.058), (0.535, 0.072, 0.062), (0.50, 0.105, 0.078),
               (0.46, 0.185, 0.105), (0.40, 0.190, 0.112), (0.32, 0.170, 0.108),
               (0.22, 0.155, 0.102), (0.10, 0.152, 0.102), (0.0, 0.160, 0.105),
               (-0.10, 0.162, 0.105), (-0.17, 0.148, 0.098)]

def _radius_at(rings, y):
    if y >= rings[0][0]:
        return rings[0][1], rings[0][2]
    if y <= rings[-1][0]:
        return rings[-1][1], rings[-1][2]
    for i in range(len(rings) - 1):
        y0, r0x, r0z = rings[i]; y1, r1x, r1z = rings[i + 1]
        if y1 <= y <= y0:
            t = (y - y1) / max(1e-6, (y0 - y1))
            return (lerp(r1x, r0x, t), lerp(r1z, r0z, t))
    return rings[-1][1], rings[-1][2]

def _wrap(a):
    while a > math.pi: a -= 2 * math.pi
    while a < -math.pi: a += 2 * math.pi
    return a

def _draw_torso(R, pose, B, BP, fr):
    def surf(y, a, extra=0.0):
        rx, rz = _radius_at(TORSO_RINGS, y)
        return BP(((rx + extra) * math.cos(a), y, (rz + extra) * math.sin(a)))
    def quad_col(pts, color0):
        n = vcross(vsub(pts[1], pts[0]), vsub(pts[2], pts[1]))
        if vlen(n) < 1e-9:
            return color0
        n = vnorm(n)
        if vdot(n, vsub(R.cam.pos, pts[0])) < 0:
            n = vmul(n, -1)
        return cel_shade(R, color0, n)
    def patch(y0, y1, a0, a1, extra, color, ny=2, na=None):
        if na is None:
            na = max(2, int(abs(a1 - a0) / 0.32))
        fh = math.pi / 2
        for j in range(ny):
            ya = lerp(y0, y1, j / ny); yb = lerp(y0, y1, (j + 1) / ny)
            for i in range(na):
                aa = lerp(a0, a1, i / na); ab = lerp(a0, a1, (i + 1) / na)
                amid = (aa + ab) / 2; ymid = (ya + yb) / 2
                c0 = color(ymid, _wrap(amid - fh)) if callable(color) else color
                pts = [surf(ya, aa, extra), surf(ya, ab, extra), surf(yb, ab, extra), surf(yb, aa, extra)]
                R.poly(pts, quad_col(pts, c0), flat=True)
    def disc_surf(y, a, extra, r, color):
        c = surf(y, a, extra)
        u = vnorm(vsub(surf(y, a + 0.08, extra), surf(y, a - 0.08, extra)))
        v = vnorm(vsub(surf(y + 0.03, a, extra), surf(y - 0.03, a, extra)))
        R.disc(c, u, v, r, r, color, seg=12, flat=True)
    def zone(y, fd):
        if 0.03 < y < 0.105: return C['mustard_sh']
        if y > 0.50: return C['cream_sh']
        if y >= 0.30: return C['cream']
        return C['overall'] if abs(fd) < 1.25 else C['overall_sh']
    patch(-0.17, 0.56, -math.pi, math.pi, 0.0, zone, ny=11, na=20)
    # bib + highlight + straps + buttons
    patch(0.06, 0.40, math.pi/2 - 0.58, math.pi/2 + 0.58, 0.005, C['overall'], ny=3)
    patch(0.06, 0.40, math.pi/2 - 0.58, math.pi/2 - 0.18, 0.007, C['overall_hi'], ny=3)
    for sgn in (-1, 1):
        patch(0.375, 0.50, math.pi/2 + sgn * 0.42 - 0.17, math.pi/2 + sgn * 0.42 + 0.17, 0.006, C['overall'], ny=2)
        disc_surf(0.365, math.pi/2 + sgn * 0.42, 0.010, 0.0095, C['brass'])
    # apron shell + pocket + seed packet
    sway = pose.get('apron_sway', 0)
    patch(-0.24, 0.075, math.pi/2 - 0.72, math.pi/2 + 0.72, 0.014,
          lambda y, fd: C['mustard'] if abs(fd) < 0.45 else C['mustard_sh'], ny=4)
    patch(-0.20, -0.075, math.pi/2 - 0.38, math.pi/2 + 0.38, 0.018, C['mustard_sh'], ny=2)
    for i in range(7):
        a = math.pi/2 - 0.30 + i * 0.10
        R.line([surf(-0.095, a, 0.022), surf(-0.095, a + 0.045, 0.022)], C['cream'], 0.0032, depth_bias=-0.01)
    patch(-0.115, 0.005, math.pi/2 + 0.03, math.pi/2 + 0.40, 0.016, C['cream'], ny=2)
    patch(0.0, 0.008, math.pi/2 + 0.03, math.pi/2 + 0.40, 0.017, (62, 142, 135), ny=1)
    # waist ties at local -x side (a = pi)
    knot = surf(0.07, math.pi, 0.012)
    R.disc(knot, fr.apply_dir((0, 0, 1)), fr.apply_dir((0, 1, 0)), 0.026, 0.030, C['mustard_sh'], seg=12, flat=True)
    for k in range(2):
        ang = sway * (14 + k * 7) + k * 18
        pts = []
        for i in range(4):
            t = i / 3
            pts.append(B((-0.168 - 0.03 * t - 0.05 * t * t * dsin(ang) * 0.4 - k * 0.02 * t,
                           0.06 - 0.16 * t, 0.02 - 0.05 * t - 0.04 * t * dsin(ang + 20))))
        for _i in range(len(pts) - 1):
            _a = (pts[_i][0], pts[_i][1], pts[_i][2]); _b = (pts[_i+1][0], pts[_i+1][1], pts[_i+1][2])
            tube_local(R, fr, _a, _b, 0.027 - _i * 0.005, 0.022 - _i * 0.005, C['mustard_sh'])
    # side seams + collar groove + hem
    for a_side, col_up, col_lo in ((0.0, C['cream_sh'], C['overall_sh']), (math.pi, C['cream_sh'], C['overall_sh'])):
        R.line([surf(y, a_side, 0.003) for y in (0.46, 0.38, 0.31)], col_up, 0.0032, depth_bias=-0.006)
        R.line([surf(y, a_side, 0.003) for y in (0.29, 0.15, 0.0, -0.14)], col_lo, 0.0032, depth_bias=-0.006)
    R.line([surf(0.50, math.pi/2 + d, 0.003) for d in (-0.9, -0.45, 0, 0.45, 0.9)], C['cream_sh'], 0.0032, depth_bias=-0.006)
    R.line([surf(-0.165, a, 0.002) for a in [i * 0.35 for i in range(19)]], C['overall_sh'], 0.0034, depth_bias=-0.005)

HEAD_RINGS = [(0.145, 0.018, 0.016), (0.125, 0.068, 0.060), (0.09, 0.095, 0.084),
              (0.045, 0.104, 0.092), (0.0, 0.106, 0.094), (-0.045, 0.100, 0.088),
              (-0.085, 0.084, 0.075), (-0.11, 0.058, 0.052), (-0.125, 0.020, 0.018)]
HAIR_RINGS = [(0.163, 0.004, 0.004), (0.16, 0.020, 0.018), (0.135, 0.082, 0.074),
              (0.095, 0.112, 0.100), (0.045, 0.122, 0.109), (-0.01, 0.122, 0.109),
              (-0.07, 0.116, 0.104), (-0.13, 0.104, 0.094), (-0.18, 0.082, 0.075), (-0.205, 0.045, 0.042)]

def _hair_bottom(a):
    aa = abs(_wrap(a))
    keys = [(0.0, 0.068), (0.85, 0.056), (1.35, -0.055), (1.95, -0.140), (2.6, -0.180), (3.15, -0.195)]
    v = keys[-1][1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= aa <= keys[i + 1][0]:
            t = (aa - keys[i][0]) / max(1e-6, keys[i + 1][0] - keys[i][0])
            v = lerp(keys[i][1], keys[i + 1][1], t)
            break
    if aa < 1.9:
        v += 0.024 * math.sin(a * 4.0) * (1 - aa / 1.9)
    return v

def _cel_quad(R, pts, color0):
    n = vcross(vsub(pts[1], pts[0]), vsub(pts[2], pts[1]))
    if vlen(n) < 1e-9:
        return color0
    n = vnorm(n)
    if vdot(n, vsub(R.cam.pos, pts[0])) < 0:
        n = vmul(n, -1)
    return cel_shade(R, color0, n)

def _draw_head(R, pose, fr, hf, J):
    hl = pose.get('hair_lag', (0, 0))
    # head ellipsoid volume (azimuth from +zfwd)
    def hpt(y, a, rings, extra=0.0, off=(0, 0)):
        rx, rz = _radius_at(rings, y)
        return hf.pt(((rx+extra) * math.sin(a) + off[0], y + off[1], (rz+extra) * math.cos(a)))
    na = 26
    for j in range(len(HEAD_RINGS) - 1):
        y0 = HEAD_RINGS[j][0]; y1 = HEAD_RINGS[j + 1][0]
        for i in range(na):
            a0 = 2 * math.pi * i / na; a1 = 2 * math.pi * (i + 1) / na
            pts = [hpt(y0, a0, HEAD_RINGS), hpt(y0, a1, HEAD_RINGS), hpt(y1, a1, HEAD_RINGS), hpt(y1, a0, HEAD_RINGS)]
            R.poly(pts, _cel_quad(R, pts, C['skin']), flat=True)
    # hair volume: per-azimuth strips down to a shaped hairline
    off = (hl[0] * 0.3, hl[1] * 0.2)
    cols = 26
    edge_pts_all = []
    for i in range(cols):
        a0 = 2 * math.pi * i / cols; a1 = 2 * math.pi * (i + 1) / cols
        amid = _wrap((a0 + a1) / 2)
        ybot = _hair_bottom(amid)
        rows = 7
        ys = [lerp(0.163, ybot, k / rows) for k in range(rows + 1)]
        for k in range(rows):
            y_a, y_b = ys[k], ys[k + 1]
            pts = [hpt(y_a, a0, HAIR_RINGS, 0.001, off), hpt(y_a, a1, HAIR_RINGS, 0.001, off),
                   hpt(y_b, a1, HAIR_RINGS, 0.001, off), hpt(y_b, a0, HAIR_RINGS, 0.001, off)]
            col0 = C['hair']
            ymid = (y_a + y_b) / 2
            if ymid > 0.06 and -1.15 < amid < 0.25:
                col0 = lerp3(C['hair'], C['hair_hi'], 0.45)
            R.poly(pts, _cel_quad(R, pts, col0), flat=True)
        edge_pts_all.append(hpt(ybot, a0, HAIR_RINGS, 0.002, off))
    edge_pts_all.append(edge_pts_all[0])
    R.line(edge_pts_all, C['hair_sh'], 0.0038, depth_bias=-0.005)
    # ears (discs facing sideways)
    for sx in (-1, 1):
        R.disc(hf.pt((sx * 0.108, -0.085, 0.002)), hf.az, hf.ay, 0.019, 0.029, C['skin'], seg=14, flat=True)
        R.disc(hf.pt((sx * 0.114, -0.085, 0.002)), hf.az, hf.ay, 0.010, 0.018, C['skin_sh'], seg=10, flat=True)
    # puffs: ellipsoid meshes + highlight arcs + scrunchie bands
    for sx in (-1, 1):
        pc = (sx * 0.122 + hl[0] * 0.8, 0.110 + hl[1] * 0.6, -0.010)
        rx_, ry_, rz_ = 0.090, 0.080, 0.074
        def spt(el, az):
            return hf.pt((pc[0] + rx_ * math.cos(el) * math.sin(az),
                          pc[1] + ry_ * math.sin(el),
                          pc[2] + rz_ * math.cos(el) * math.cos(az)))
        els = [math.radians(x) for x in (-74, -52, -30, -8, 14, 36, 56, 74)]
        for j in range(len(els) - 1):
            for i in range(16):
                a0 = 2 * math.pi * i / 16; a1 = 2 * math.pi * (i + 1) / 16
                pts = [spt(els[j], a0), spt(els[j], a1), spt(els[j + 1], a1), spt(els[j + 1], a0)]
                col0 = C['hair']
                if els[j] > 0.2 and -0.6 < _wrap((a0 + a1) / 2) < 1.2:
                    col0 = lerp3(C['hair'], C['hair_hi'], 0.35)
                R.poly(pts, _cel_quad(R, pts, col0), flat=True)
        arcpts = [hf.pt((pc[0] + rx_ * 0.60 * math.cos(t), pc[1] + ry_ * 0.62 * math.sin(t), pc[2] + rz_ * 0.80))
                  for t in (0.5, 1.05, 1.6, 2.15, 2.7)]
        R.line(arcpts, C['hair_hi'], 0.0075, depth_bias=-0.006)
        arcpts2 = [hf.pt((pc[0] + rx_ * 0.45 * math.cos(t) - 0.012, pc[1] + ry_ * 0.42 * math.sin(t) - 0.015, pc[2] + rz_ * 0.84))
                   for t in (2.8, 3.4, 4.0, 4.6)]
        R.line(arcpts2, C['hair_sh'], 0.006, depth_bias=-0.006)
        # scrunchie band at puff base (disc in YZ plane at head side)
        sc = hf.pt((sx * 0.100, 0.066, 0.004))
        R.disc(sc, hf.az, hf.ay, 0.034, 0.047, C['mint'], seg=16, flat=True)
        for dz in (-0.017, 0.0, 0.017):
            R.line([hf.pt((sx * 0.100, 0.066 - 0.040, 0.004 + dz)), hf.pt((sx * 0.100, 0.066 + 0.040, 0.004 + dz))],
                   (104, 190, 168), 0.0045, depth_bias=-0.007)
    # face features on a cheat plane rotated 52% toward camera (2.5D face rig)
    to_cam = vnorm(vsub(R.cam.pos, hf.o))
    rel = math.degrees(math.atan2(vdot(to_cam, hf.ax), vdot(to_cam, hf.az)))
    th = math.radians(clamp(rel, -82, 82) * 0.52)
    ff = Frame3D(hf.pt((0, 0, 0.078)))
    ff.ay = hf.ay
    ff.az = vadd(vmul(hf.az, math.cos(th)), vmul(hf.ax, math.sin(th)))
    ff.ax = vadd(vmul(hf.ax, math.cos(th)), vmul(hf.az, -math.sin(th)))
    _draw_face_features(R, pose, ff)

def _draw_face_features(R, pose, hf):
    gaze_x = pose.get('gaze_x', 0); gaze_y = pose.get('gaze_y', 0)
    openness = pose.get('eye_open', 1.0)
    brow_lift = pose.get('brow_lift', 0); brow_ang = pose.get('brow_angle', 0)
    smile = pose.get('smile', 0.3); mopen = pose.get('mouth_open', 0); oshape = pose.get('mouth_o', 0)
    # blush + freckles (under bangs region, above skin)
    for sx in (-1, 1):
        R.disc(hf.pt((sx*0.060, -0.050, 0.012)), hf.ax, hf.ay, 0.018, 0.010, C['blush'], seg=14, alpha=100, flat=True)
    freck = [(-0.058, -0.020), (-0.050, -0.028), (-0.066, -0.028), (-0.042, -0.018),
             (0.058, -0.020), (0.050, -0.028), (0.066, -0.028), (0.042, -0.018), (-0.012, -0.052), (0.014, -0.054)]
    for (fx, fy) in freck:
        R.disc(hf.pt((fx, fy, 0.014)), hf.ax, hf.ay, 0.0023, 0.0023, (122, 68, 44), seg=6, alpha=190, flat=True)
    for sx in (-1, 1):
        ex, ey = sx * 0.046, 0.006
        gx = gaze_x * 0.009; gy = gaze_y * 0.007
        if openness < 0.18:
            # closed eye: downward curving line + outer flicks
            pts = arc2(ex, ey + 0.004, 0.017, 0.010, 15, 165, 10)
            R.line([hf.pt((x, y, 0.026)) for x, y in pts], C['outline'], 0.0068, depth_bias=-0.008)
            R.line([hf.pt((ex + sx*0.015, ey+0.002, 0.026)), hf.pt((ex + sx*0.024, ey+0.008, 0.026))], C['outline'], 0.0055, depth_bias=-0.008)
        else:
            hw = 0.0185; hh = 0.0115 * (0.35 + 0.65 * openness)
            # almond: top arc 0..180 (sin positive = up in head-local), bottom 180..360
            top = arc2(ex, ey, hw, hh, 0, 180, 12)
            bot = arc2(ex, ey, hw*0.92, hh*0.72, 180, 360, 12)
            almond = [(x, y) for x, y in top] + [(x, y) for x, y in bot]
            R.poly([hf.pt((x, y, 0.020)) for x, y in almond], (252, 248, 240), depth_bias=-0.005)
            # iris scaled to aperture (no overflow when half-closed)
            ic = (ex + gx, ey + gy * (hh / 0.0115) - 0.0008)
            R.disc(hf.pt((ic[0], ic[1], 0.024)), hf.ax, hf.ay, 0.0112, hh*0.94, C['eye'], seg=18, flat=True)
            R.disc(hf.pt((ic[0], ic[1], 0.027)), hf.ax, hf.ay, 0.0056, max(0.0028, hh*0.48), (24, 16, 20), seg=14, flat=True)
            R.disc(hf.pt((ic[0]-0.0035, ic[1]+hh*0.32, 0.030)), hf.ax, hf.ay, 0.0033, 0.0033, C['eye_hi'], seg=10, flat=True)
            R.disc(hf.pt((ic[0]+0.0038, ic[1]-hh*0.30, 0.030)), hf.ax, hf.ay, 0.0017, 0.0017, C['eye_hi'], seg=8, flat=True)
            # upper lid: skin shape above the almond top arc (clips nothing below it)
            lid_top = arc2(ex, ey + hh*0.55, hw*1.04, hh*1.05, 0, 180, 12)
            lid = [(x, y) for x, y in top] + [(x, y) for x, y in lid_top[::-1]]
            R.poly([hf.pt((x, y, 0.031)) for x, y in lid], C['skin'], depth_bias=-0.007)
            crease = arc2(ex, ey + hh*0.42, hw*0.94, hh*0.78, 8, 172, 10)
            R.line([hf.pt((x, y, 0.033)) for x, y in crease], C['skin_sh'], 0.0028, depth_bias=-0.008)
            R.line([hf.pt((x, y, 0.034)) for x, y in top], C['outline'], 0.0062, depth_bias=-0.009)
            for (dy_, ln) in [(0.004, 0.009), (0.008, 0.007)]:
                R.line([hf.pt((ex + sx*(hw-0.002), ey+hh*0.35+dy_*0.4, 0.034)),
                        hf.pt((ex + sx*(hw+ln), ey+hh*0.35+dy_, 0.034))], C['outline'], 0.0042, depth_bias=-0.009)
            R.line([hf.pt((x, y, 0.028)) for x, y in bot], C['skin_sh'], 0.0026, depth_bias=-0.007)
        # brows (tapered slab)
        by = 0.042 + brow_lift * 0.007
        inner_dy = brow_ang * 0.010 * (-sx)   # brow_angle>0: inner ends down (determined) — sign tuned in animation
        outer_dy = -brow_ang * 0.004 * sx + brow_lift * 0.002
        bx0, bx1, bx2 = sx*0.026, sx*0.047, sx*0.069
        slab = [(bx0, by+inner_dy+0.0038), (bx1, by+0.0050), (bx2, by+outer_dy+0.0030),
                (bx2, by+outer_dy-0.0030), (bx1, by-0.0044), (bx0, by+inner_dy-0.0038)]
        R.poly([hf.pt((x, y, 0.030)) for x, y in slab], C['hair'], depth_bias=-0.007)
    # nose
    R.line([hf.pt((0.003, -0.014, 0.030)), hf.pt((0.009, -0.036, 0.030))], C['skin_sh'], 0.0032, depth_bias=-0.007)
    nose_bot = quad2((-0.009, -0.042), (0.001, -0.048), (0.010, -0.040), 6)
    R.line([hf.pt((x, y, 0.030)) for x, y in nose_bot], C['skin_sh'], 0.0030, depth_bias=-0.007)
    # mouth
    mx, my = 0.0, -0.082
    corner_y = my + smile * 0.0075
    w = 0.025 + 0.005 * abs(smile) + mopen * 0.002
    if oshape > 0.08:
        R.disc(hf.pt((mx, my - 0.002, 0.028)), hf.ax, hf.ay,
               0.0088 * oshape + 0.002, 0.0155 * oshape + 0.002, C['mouth'], seg=16, flat=True)
        R.disc(hf.pt((mx, my - 0.0075 * oshape, 0.030)), hf.ax, hf.ay,
               0.0052 * oshape, 0.0032 * oshape, C['tongue'], seg=10, flat=True)
    if mopen > 0.04 and oshape < 0.5:
        h = 0.004 + mopen * 0.021
        topm = arc2(mx, corner_y + h*0.25, w, h*0.55, 180, 360, 10)
        botm = arc2(mx, corner_y + h*0.25, w*0.94, h*0.85, 0, 180, 10)
        interior = [(x, y) for x, y in topm] + [(x, y) for x, y in botm]
        R.poly([hf.pt((x, y, 0.026)) for x, y in interior], C['mouth'], depth_bias=-0.006)
        if mopen > 0.30:
            teeth = [(mx-w*0.78, corner_y + h*0.18), (mx+w*0.78, corner_y + h*0.18),
                     (mx+w*0.62, corner_y - h*0.16), (mx-w*0.62, corner_y - h*0.16)]
            R.poly([hf.pt((x, y, 0.029)) for x, y in teeth], (252, 248, 240), depth_bias=-0.007)
        if mopen > 0.5:
            R.disc(hf.pt((mx, corner_y - h*0.42, 0.029)), hf.ax, hf.ay, w*0.42, h*0.30, C['tongue'], seg=12, flat=True)
    # lip line
    lip_pts = []
    for i in range(11):
        t = i / 10
        x = -w + 2 * w * t
        # smile curve: centre dips by smile*(1-open)
        y = corner_y - smile * 0.006 * (1 - mopen) * (1 - (2*t-1)**2) - mopen * 0.002
        lip_pts.append((x, y))
    if mopen < 0.35 and oshape < 0.35:
        R.line([hf.pt((x, y, 0.032)) for x, y in lip_pts], C['mouth'], 0.0048, depth_bias=-0.008)
    if abs(smile) > 0.7 and mopen < 0.4:
        for sx in (-1, 1):
            R.line([hf.pt((sx*(w+0.001), corner_y, 0.030)), hf.pt((sx*(w+0.007), corner_y + smile*0.004, 0.030))],
                   C['skin_sh'], 0.0032, depth_bias=-0.007)
