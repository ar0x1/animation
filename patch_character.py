import pathlib
p = pathlib.Path('src/character.py'); s = p.read_text()

# ---------- 1. tube_local -> cel cylinder ----------
i0 = s.index("def tube_local(")
i1 = s.index("def shape2d(")
new_tube = '''def cel_shade(R, color, n_world):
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

'''
s = s[:i0] + new_tube + s[i1:]

# ---------- 2. neck bent + torso call + boot disc ----------
s = s.replace("tube_local(R, fr, (0, 0.40, 0), neck, 0.085, 0.075, C['skin'], joint=False)",
              "tube_local(R, fr, B((0, 0.40, 0)), neck, 0.082, 0.072, C['skin'], joint=False)")
s = s.replace("_draw_torso(R, pose, B, BP)", "_draw_torso(R, pose, B, BP, fr)")
s = s.replace("        R.disc(fr.pt(toe), fr.apply_dir((1, 0, 0)), fr.apply_dir((0, 1, 0)), 0.036, 0.040, C['boots'], seg=12, flat=True)\n", "")

# ---------- 3. hands: smooth palm, sturdier fingers ----------
s = s.replace("    pts_local = []\n    for (vx, uy) in raw:",
              "    pts_local = []\n    for (vx, uy) in catmull_closed(raw, 2):")
s = s.replace("flens = [0.042, 0.050, 0.047, 0.036]", "flens = [0.036, 0.043, 0.040, 0.031]")
s = s.replace("tube_local(R, fr, base, mid, 0.0175, 0.0155, C['skin'], outline_w=0.0020)",
              "tube_local(R, fr, base, mid, 0.0215, 0.019, C['skin'])")
s = s.replace("tube_local(R, fr, mid, tip, 0.0155, 0.0125, C['skin'], outline_w=0.0020)",
              "tube_local(R, fr, mid, tip, 0.019, 0.015, C['skin'])")
s = s.replace("tube_local(R, fr, tbase, ttip, 0.019, 0.013, C['skin'], outline_w=0.0020)",
              "tube_local(R, fr, tbase, ttip, 0.023, 0.016, C['skin'])")

# ---------- 4. torso volume mesh ----------
i0 = s.index("def _draw_torso(")
i1 = s.index("def _draw_head(")
new_torso = '''TORSO_RINGS = [(0.56, 0.068, 0.058), (0.535, 0.072, 0.062), (0.50, 0.105, 0.078),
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
        disc_surf(0.365, math.pi/2 + sgn * 0.42, 0.010, 0.0115, C['brass'])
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
            pts.append(BP((-0.168 - 0.03 * t - 0.05 * t * t * dsin(ang) * 0.4 - k * 0.02 * t,
                           0.06 - 0.16 * t, 0.02 - 0.05 * t - 0.04 * t * dsin(ang + 20))))
        R.line(pts, C['mustard_sh'], 0.019, depth_bias=-0.004)
    # side seams + collar groove + hem
    for a_side, col_up, col_lo in ((0.0, C['cream_sh'], C['overall_sh']), (math.pi, C['cream_sh'], C['overall_sh'])):
        R.line([surf(y, a_side, 0.003) for y in (0.46, 0.38, 0.31)], col_up, 0.0032, depth_bias=-0.006)
        R.line([surf(y, a_side, 0.003) for y in (0.29, 0.15, 0.0, -0.14)], col_lo, 0.0032, depth_bias=-0.006)
    R.line([surf(0.50, math.pi/2 + d, 0.003) for d in (-0.9, -0.45, 0, 0.45, 0.9)], C['cream_sh'], 0.0032, depth_bias=-0.006)
    R.line([surf(-0.165, a, 0.002) for a in [i * 0.35 for i in range(19)]], C['overall_sh'], 0.0034, depth_bias=-0.005)

'''
s = s[:i0] + new_torso + s[i1:]

# ---------- 5. head volume + hair volume + puffs + cheat features ----------
i0 = s.index("def _draw_head(")
i1 = s.index("def _draw_face_features(")
new_head = '''HEAD_RINGS = [(0.145, 0.018, 0.016), (0.125, 0.068, 0.060), (0.09, 0.095, 0.084),
              (0.045, 0.104, 0.092), (0.0, 0.106, 0.094), (-0.045, 0.100, 0.088),
              (-0.085, 0.084, 0.075), (-0.11, 0.058, 0.052), (-0.125, 0.020, 0.018)]
HAIR_RINGS = [(0.163, 0.004, 0.004), (0.16, 0.020, 0.018), (0.135, 0.082, 0.074),
              (0.095, 0.112, 0.100), (0.045, 0.122, 0.109), (-0.01, 0.122, 0.109),
              (-0.07, 0.116, 0.104), (-0.13, 0.104, 0.094), (-0.18, 0.082, 0.075), (-0.205, 0.045, 0.042)]

def _hair_bottom(a):
    aa = abs(_wrap(a))
    keys = [(0.0, 0.060), (0.85, 0.048), (1.35, -0.055), (1.95, -0.140), (2.6, -0.180), (3.15, -0.195)]
    v = keys[-1][1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= aa <= keys[i + 1][0]:
            t = (aa - keys[i][0]) / max(1e-6, keys[i + 1][0] - keys[i][0])
            v = lerp(keys[i][1], keys[i + 1][1], t)
            break
    if aa < 1.9:
        v += 0.013 * math.sin(a * 3) * (1 - aa / 1.9)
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
    na = 18
    for j in range(len(HEAD_RINGS) - 1):
        y0 = HEAD_RINGS[j][0]; y1 = HEAD_RINGS[j + 1][0]
        for i in range(na):
            a0 = 2 * math.pi * i / na; a1 = 2 * math.pi * (i + 1) / na
            pts = [hpt(y0, a0, HEAD_RINGS), hpt(y0, a1, HEAD_RINGS), hpt(y1, a1, HEAD_RINGS), hpt(y1, a0, HEAD_RINGS)]
            R.poly(pts, _cel_quad(R, pts, C['skin']), flat=True)
    # hair volume: per-azimuth strips down to a shaped hairline
    off = (hl[0] * 0.3, hl[1] * 0.2)
    cols = 22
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
        R.disc(hf.pt((sx * 0.102, -0.012, 0.002)), hf.az, hf.ay, 0.020, 0.031, C['skin'], seg=14, flat=True)
        R.disc(hf.pt((sx * 0.108, -0.012, 0.002)), hf.az, hf.ay, 0.011, 0.019, C['skin_sh'], seg=10, flat=True)
    # puffs: ellipsoid meshes + highlight arcs + scrunchie bands
    for sx in (-1, 1):
        pc = (sx * 0.122 + hl[0] * 0.8, 0.110 + hl[1] * 0.6, -0.010)
        rx_, ry_, rz_ = 0.090, 0.080, 0.074
        def spt(el, az):
            return hf.pt((pc[0] + rx_ * math.cos(el) * math.sin(az),
                          pc[1] + ry_ * math.sin(el),
                          pc[2] + rz_ * math.cos(el) * math.cos(az)))
        els = [math.radians(x) for x in (-72, -42, -12, 18, 48, 74)]
        for j in range(len(els) - 1):
            for i in range(12):
                a0 = 2 * math.pi * i / 12; a1 = 2 * math.pi * (i + 1) / 12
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

'''
s = s[:i0] + new_head + s[i1:]
p.write_text(s)
print('character rework patched')
