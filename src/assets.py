"""Code-authored environment & prop meshes (metre world coordinates).

+x along the roof (run direction), +y up, +z toward the main camera side.
Static layers are precomputed world geometry; per frame they are projected
by the perspective camera and depth-sorted (true 2.5D, SKILL §1.6/§4).
"""
import math, random
from engine3d import *

# ---------------------------------------------------------------- helpers
def rotY(p, deg):
    c, s = dcos(deg), dsin(deg)
    return (p[0]*c + p[2]*s, p[1], -p[0]*s + p[2]*c)

def rot_axis(p, axis, deg):
    """Rodrigues rotation of p about unit axis by deg (about origin)."""
    c, s = dcos(deg), dsin(deg)
    return vadd(vadd(vmul(p, c), vmul(vcross(axis, p), s)),
                vmul(axis, vdot(axis, p) * (1 - c)))

def box_faces(center, size, color, yaw=0.0):
    hx, hy, hz = size[0]/2, size[1]/2, size[2]/2
    corners = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners[(sx, sy, sz)] = vadd(center, rotY((sx*hx, sy*hy, sz*hz), yaw))
    quads = []
    faces = [((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1), 1.0),          # south +z
             ((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1), 0.72),      # north
             ((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1), 0.86),          # east
             ((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1), 0.8),       # west
             ((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1), 1.05),          # top
             ((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1), 0.6)]       # bottom
    for a, b, c, d, f in faces:
        col = tuple(int(clamp(v*f, 0, 255)) for v in color)
        quads.append(([corners[a], corners[b], corners[c], corners[d]], col))
    return quads

def oriented_box(center, au, av, aw, hu, hv, hw, color):
    def C(su, sv, sw):
        return vadd(vadd(vadd(center, vmul(au, su*hu)), vmul(av, sv*hv)), vmul(aw, sw*hw))
    faces = [([C(-1,-1,1),C(1,-1,1),C(1,1,1),C(-1,1,1)]),
             ([C(1,-1,-1),C(-1,-1,-1),C(-1,1,-1),C(1,1,-1)]),
             ([C(1,-1,1),C(1,-1,-1),C(1,1,-1),C(1,1,1)]),
             ([C(-1,-1,-1),C(-1,-1,1),C(-1,1,1),C(-1,1,-1)]),
             ([C(-1,1,1),C(1,1,1),C(1,1,-1),C(-1,1,-1)]),
             ([C(-1,-1,-1),C(1,-1,-1),C(1,-1,1),C(-1,-1,1)])]
    return [(f, color) for f in faces]

def lathe_faces(center, profile, color, seg=18, col_top=None):
    """profile: [(radius, y), ...] bottom->top. Frustum quads (smooth-ish)."""
    faces = []
    rings = []
    for r, y in profile:
        rings.append([vadd(center, (r*math.cos(2*math.pi*i/seg), y, r*math.sin(2*math.pi*i/seg))) for i in range(seg)])
    for j in range(len(profile)-1):
        f = 0.82 + 0.18 * (j / max(1, len(profile)-1))
        col = tuple(int(clamp(v*f, 0, 255)) for v in color)
        for i in range(seg):
            a = rings[j][i]; b = rings[j][(i+1) % seg]; c = rings[j+1][(i+1) % seg]; d = rings[j+1][i]
            faces.append(([a, b, c, d], col))
    return faces

def tube3d_faces(a, b, r1, r2, seg=8):
    axis = vnorm(vsub(b, a))
    helper = (0, 1, 0) if abs(axis[1]) < 0.9 else (1, 0, 0)
    u = vnorm(vcross(axis, helper)); v = vcross(axis, u)
    ring1 = [vadd(a, vadd(vmul(u, r1*math.cos(2*math.pi*i/seg)), vmul(v, r1*math.sin(2*math.pi*i/seg)))) for i in range(seg)]
    ring2 = [vadd(b, vadd(vmul(u, r2*math.cos(2*math.pi*i/seg)), vmul(v, r2*math.sin(2*math.pi*i/seg)))) for i in range(seg)]
    faces = []
    for i in range(seg):
        faces.append([ring1[i], ring1[(i+1) % seg], ring2[(i+1) % seg], ring2[i]])
    return faces

# leaf geometry ------------------------------------------------------------
def leaf_geometry(origin, az_deg, el_deg, length, width, droop=0.22, fold=0.18):
    """Returns (polygon_pts3d, spine_pts3d). az from +z toward +x, el elevation."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    hdir = (math.sin(az), 0, math.cos(az))
    dirv = vnorm(vadd(vmul(hdir, math.cos(el)), (0, math.sin(el), 0)))
    side = vnorm(vcross((0, 1, 0), dirv)) if abs(dirv[1]) < 0.95 else (1, 0, 0)
    upv = vcross(side, dirv)
    spine = []
    for i in range(7):
        t = i / 6
        p = vadd(origin, vmul(dirv, length * t))
        p = (p[0], p[1] - droop * length * t * t + 0.10 * length * math.sin(math.pi * t), p[2])
        spine.append(p)
    left, right = [], []
    for i, c in enumerate(spine):
        t = i / 6
        w = width * math.sin(math.pi * (0.12 + 0.88 * t)) * (1 - 0.55 * t * t * t)
        edge_off = fold * width * math.sin(math.pi * t)
        left.append(vsub(vadd(c, vmul(side, -w/2)), vmul(upv, edge_off)))
        right.append(vsub(vadd(c, vmul(side, w/2)), vmul(upv, edge_off)))
    poly = left + right[::-1]
    return poly, spine

GREENS = [(74, 128, 74), (92, 148, 84), (58, 108, 66), (110, 162, 92), (66, 118, 86)]

def plant_faces(origin, rng, n=10, scale=1.0, flowers=False, flower_cols=((232,120,150), (242,182,60), (246,160,90))):
    faces, lines, discs = [], [], []
    for _ in range(n):
        az = rng.uniform(0, 360); el = rng.uniform(18, 62)
        L = rng.uniform(0.22, 0.42) * scale; W = L * rng.uniform(0.34, 0.5)
        poly, spine = leaf_geometry(origin, az, el, L, W, droop=rng.uniform(0.1, 0.35))
        faces.append((poly, rng.choice(GREENS)))
        lines.append((spine, (40, 76, 44), 0.0035 * scale))
        if flowers and rng.random() < 0.3:
            tip = spine[-2]
            discs.append((tip, (1, 0.3, 0.3), flower_cols, rng.uniform(0.02, 0.035) * scale))
    return faces, lines, discs

# ---------------------------------------------------------------- environment
class Environment:
    def __init__(self):
        self.opaque = []       # (pts3, color, flat)
        self.lines = []        # (pts3, color, width_world)
        self.transparent = []  # (pts3, color, alpha)
        self.discs = []        # (center, u, v, ru, rv, color, alpha or None)
        self.sway_plants = []  # (origin, seed, scale) drawn per-frame
        self.puddle_hero = ((4.85, 0.012, 0.15), 0.85, 0.5)
        self.sunflower_pot = (7.7, 0, 0.35)
        self._build()

    def P(self, pts, color, flat=False, depth_bias=0.0): self.opaque.append((pts, color, flat, depth_bias))
    def Q(self, pts, color, flat=False, depth_bias=0.0): self.P(pts, color, flat, depth_bias)
    def L(self, pts, color, w=0.004): self.lines.append((pts, color, w))
    def T(self, pts, color, alpha, depth_bias=0.0): self.transparent.append((pts, color, alpha, depth_bias))

    def _build(self):
        rng = random.Random(20261226)
        self._sky(rng); self._city(rng); self._floor(rng)
        self._parapets(rng); self._greenhouse(rng); self._props(rng)
        self._pots(rng)

    # sky / far city ------------------------------------------------------
    def _sky(self, rng):
        # gradient by absolute height; extends below horizon so no background gap
        stops = [(-30.0, (188, 178, 168)), (-2.0, (214, 196, 172)), (1.5, (247, 217, 168)),
                 (5.0, (246, 205, 168)), (11.0, (198, 214, 230)), (24.0, (142, 182, 218)), (48.0, (103, 162, 210))]
        def sky_col(y):
            for i in range(len(stops)-1):
                if stops[i][0] <= y <= stops[i+1][0]:
                    t = (y - stops[i][0]) / max(1e-6, stops[i+1][0]-stops[i][0])
                    return tuple(int(clamp(v,0,255)) for v in lerp3(stops[i][1], stops[i+1][1], t))
            return stops[-1][1]
        ys = [-30 + i * (78/52) for i in range(53)]
        for i in range(len(ys)-1):
            y0, y1 = ys[i], ys[i+1]
            self.Q([(-70, y0, -68), (70, y0, -68), (70, y1, -68), (-70, y1, -68)], sky_col((y0+y1)/2), flat=True)
        # sun glow (transparent discs on sky plane)
        self.discs.append(((34, 13.5, -67), (1, 0, 0), (0, 1, 0), 3.4, 3.4, (255, 214, 150), 55))
        self.discs.append(((34, 13.5, -67), (1, 0, 0), (0, 1, 0), 1.3, 1.3, (255, 232, 180), 120))
        self.clouds = []
        for i in range(7):
            cx = rng.uniform(-42, 42); cy = rng.uniform(10, 23); cz = rng.uniform(-62, -52)
            self.clouds.append((cx, cy, cz, rng.uniform(3.2, 5.5), rng.uniform(0.9, 1.5), rng.uniform(0, 6.28), rng.uniform(0.006, 0.016)))
        # neighbouring lower rooftops (mid-far layer)
        for i in range(9):
            x = -26 + i * 6.5 + rng.uniform(-1, 1); w = rng.uniform(4, 6); h = rng.uniform(1.4, 2.8)
            col = (158, 172, 190) if i % 2 else (170, 182, 198)
            for pts, c in box_faces((x, h/2 - 0.5, -20 - rng.uniform(0, 4)), (w, h, 4), col):
                self.P(pts, c)
        # water tower silhouette
        for pts, c in box_faces((13.5, 4.4, -24), (2.2, 2.6, 2.2), (105, 120, 140)):
            self.P(pts, c)
        for pts in tube3d_faces((12.8, 0, -24), (13.0, 3.2, -24), 0.09, 0.09, 6):
            self.P(pts, (95, 110, 130))
        for pts in tube3d_faces((14.2, 0, -24), (14.0, 3.2, -24), 0.09, 0.09, 6):
            self.P(pts, (95, 110, 130))

    def _city(self, rng):
        for i in range(15):
            x = -46 + i * 6.2 + rng.uniform(-1.4, 1.4)
            z = rng.uniform(-62, -48); w = rng.uniform(3.6, 6.5); h = rng.uniform(5, 12)
            base = rng.choice([(138, 158, 182), (128, 150, 176), (150, 166, 190), (118, 140, 168)])
            for pts, c in box_faces((x, h/2 - 1, z), (w, h, 4), base):
                self.P(pts, c)
            # windows on the south face only (sparse; few still lit at dawn)
            if i % 2 == 0 or z > -54:
                cols = max(2, int(w // 1.1)); rowsn = max(3, int(h // 1.6))
                for cx_i in range(cols):
                    for cy_i in range(rowsn):
                        if rng.random() < 0.42: continue
                        wx = x - w/2 + (cx_i + 0.5) * (w / cols)
                        wy = 0.6 + (cy_i + 0.5) * ((h - 1.2) / rowsn)
                        lit = rng.random() < 0.16
                        col = (255, 205, 130) if lit else (168, 192, 212)
                        self.Q([(wx-0.22, wy-0.3, z+2.03), (wx+0.22, wy-0.3, z+2.03),
                                (wx+0.22, wy+0.3, z+2.03), (wx-0.22, wy+0.3, z+2.03)], col, flat=True)

    # floor / puddles -----------------------------------------------------
    def _floor(self, rng):
        _bx = -7.02
        while _bx < 9.0:
            _bz = -3.22
            while _bz < 3.4:
                self.Q([(_bx, -0.015, _bz), (_bx+0.84, -0.015, _bz), (_bx+0.84, -0.015, _bz+0.84), (_bx, -0.015, _bz+0.84)], (82, 72, 64), flat=True, depth_bias=0.06)
                _bz += 0.8
            _bx += 0.8
        tile = 0.8
        xi = 0
        x = -7.0
        while x < 9.0:
            zi = 0; z = -3.2
            while z < 3.4:
                gap = 0.007
                base = (180, 161, 138) if (xi + zi) % 2 == 0 else (166, 148, 126)
                v = rng.uniform(-8, 10)
                wet = rng.uniform(0, 0.14)
                col = lerp3(base, (158, 176, 192), wet)
                col = tuple(int(clamp(c + v, 0, 255)) for c in col)
                self.Q([(x+gap, 0, z+gap), (x+tile-gap, 0, z+gap), (x+tile-gap, 0, z+tile-gap), (x+gap, 0, z+tile-gap)], col, flat=True)
                z += tile; zi += 1
            x += tile; xi += 1
        # puddles (irregular blobs slightly above tiles)
        puddle_specs = [((4.85, 0.15), 0.95, 0.55, True), ((-0.6, 1.15), 0.7, 0.42, False),
                        ((2.2, -1.5), 0.8, 0.45, False), ((6.9, 0.9), 0.65, 0.38, False),
                        ((-3.4, -0.7), 0.75, 0.45, False)]
        for (cx, cz), rx, rz, hero in puddle_specs:
            pts = []
            for i in range(26):
                a = 2 * math.pi * i / 26
                rr = 1 + 0.15 * math.sin(a * 3 + cx) + 0.09 * math.sin(a * 7 + cz * 3)
                pts.append((cx + rx * rr * math.cos(a), 0.014, cz + rz * rr * math.sin(a)))
            self.T(pts, (128, 162, 192), 168, depth_bias=-0.04)
            # sky streak highlight
            spts = [(cx - rx*0.55, 0.02, cz - rz*0.2), (cx + rx*0.1, 0.02, cz - rz*0.45),
                    (cx + rx*0.42, 0.02, cz + rz*0.08), (cx - rx*0.3, 0.02, cz + rz*0.2)]
            self.T(spts, (255, 250, 235), 85, depth_bias=-0.05)
            if hero:
                self.hero_puddle_pts = pts

    # parapets / rails ----------------------------------------------------
    def _parapets(self, rng):
        brick = (182, 140, 116)
        for pts, c in box_faces((0.6, 0.28, -3.12), (16.4, 0.56, 0.36), brick):
            self.P(pts, c)
        for i in range(16):
            x = -7 + i * 1.0 + 0.5
            for pts, c in box_faces((x, 0.60, -3.12), (0.92, 0.09, 0.46), (200, 166, 140)):
                self.P(pts, c)
        # end wall + railing at x=8.3 (the danger edge)
        for pts, c in box_faces((8.55, 0.28, -1.6), (0.36, 0.56, 3.4), brick):
            self.P(pts, c)
        for pts, c in box_faces((8.55, 0.60, -1.6), (0.46, 0.09, 3.4), (200, 166, 140)):
            self.P(pts, c)
        rail = (70, 92, 96)
        for i in range(4):
            z = -3.0 + i * 0.95
            for pts in tube3d_faces((8.55, 0.55, z), (8.55, 1.55, z), 0.035, 0.035, 8):
                self.P(pts, rail)
        for pts in tube3d_faces((8.55, 1.55, -3.2), (8.55, 1.55, 0.05), 0.045, 0.045, 8):
            self.P(pts, rail)
        for pts in tube3d_faces((8.55, 1.05, -3.2), (8.55, 1.05, 0.05), 0.03, 0.03, 8):
            self.P(pts, rail)
        # back railing above parapet (posts + top rail, right stretch visible in chase)
        for i in range(10):
            x = 0.5 + i * 0.85
            for pts in tube3d_faces((x, 0.62, -3.12), (x, 1.35, -3.12), 0.028, 0.028, 6):
                self.P(pts, rail)
        for pts in tube3d_faces((0.4, 1.35, -3.12), (8.3, 1.35, -3.12), 0.04, 0.04, 8):
            self.P(pts, rail)

    # greenhouse ----------------------------------------------------------
    def _greenhouse(self, rng):
        gx0, gx1, gz0, gz1, wall_h, peak_h = -6.4, -1.2, -3.0, -1.15, 1.15, 2.35
        frame_col = (52, 84, 86)
        # base wall
        for pts, c in box_faces(((gx0+gx1)/2, wall_h/2, gz0+0.02), (gx1-gx0, wall_h, 0.08), (140, 124, 104)):
            self.P(pts, c)
        # interior plant silhouettes (seen through glass)
        for i in range(7):
            x = gx0 + 0.5 + i * 0.72
            faces, lines, discs = plant_faces((x, 0.35, gz0 - 0.55), rng, n=7, scale=1.5)
            for pts, c in faces: self.P(pts, tuple(int(v*0.62) for v in c))
            for pts, c in box_faces((x, 0.18, gz0 - 0.55), (0.34, 0.36, 0.34), (96, 64, 50)):
                self.P(pts, c)
        # posts
        for x in [gx0, (gx0+gx1)/2, gx1]:
            for pts, c in box_faces((x, wall_h/2 + 0.55, gz1), (0.09, wall_h + 1.0, 0.09), frame_col):
                self.P(pts, c)
            for pts, c in box_faces((x, wall_h/2, gz0), (0.09, wall_h, 0.09), frame_col):
                self.P(pts, c)
        # peaked roof beams + ridge
        ridge_y = peak_h; eave_y = wall_h + 1.15
        for x in [gx0, (gx0+gx1)/2, gx1]:
            for pts in tube3d_faces((x, eave_y, gz1), (x, ridge_y, (gz0+gz1)/2), 0.045, 0.045, 6):
                self.P(pts, frame_col)
            for pts in tube3d_faces((x, eave_y, gz0), (x, ridge_y, (gz0+gz1)/2), 0.045, 0.045, 6):
                self.P(pts, frame_col)
        for pts in tube3d_faces((gx0, ridge_y, (gz0+gz1)/2), (gx1, ridge_y, (gz0+gz1)/2), 0.05, 0.05, 6):
            self.P(pts, frame_col)
        # horizontal rails front
        for y in (wall_h, eave_y):
            for pts in tube3d_faces((gx0, y, gz1), (gx1, y, gz1), 0.04, 0.04, 6):
                self.P(pts, frame_col)
        for x in [gx0 + 0.9, (gx0+gx1)/2 - 0.4, gx1 - 0.9]:
            for pts in tube3d_faces((x, wall_h, gz1), (x, eave_y, gz1), 0.035, 0.035, 6):
                self.P(pts, frame_col)
        # glass planes (transparent): front wall + both roof slopes
        gz_c = (gz0 + gz1) / 2
        self.T([(gx0, wall_h, gz1), (gx1, wall_h, gz1), (gx1, eave_y, gz1), (gx0, eave_y, gz1)], (168, 214, 226), 52)
        self.T([(gx0, eave_y, gz1), (gx1, eave_y, gz1), (gx1, ridge_y, gz_c), (gx0, ridge_y, gz_c)], (178, 222, 232), 58)
        self.T([(gx0, ridge_y, gz_c), (gx1, ridge_y, gz_c), (gx1, eave_y, gz0), (gx0, eave_y, gz0)], (188, 228, 238), 44)
        # dawn streaks on front glass
        for i, x in enumerate((gx0+0.7, gx0+2.2, gx0+3.8)):
            self.T([(x, wall_h+0.1, gz1+0.015), (x+0.5, wall_h+0.1, gz1+0.015),
                    (x+0.85, eave_y-0.1, gz1+0.015), (x+0.35, eave_y-0.1, gz1+0.015)], (255, 248, 225), 66)

    # bench / tools / trellis / pergola / string lights ------------------
    def _props(self, rng):
        wood = (146, 104, 68); wood_d = (116, 80, 52)
        # work bench (start of chase, back-left)
        bx, bz = -2.55, -1.15
        for i in range(5):
            for pts, c in box_faces((bx, 0.82, bz - 0.32 + i * 0.16), (1.7, 0.05, 0.13), wood):
                self.P(pts, c)
        for dx in (-0.75, 0.75):
            for dz in (-0.28, 0.28):
                for pts, c in box_faces((bx+dx, 0.4, bz+dz), (0.09, 0.8, 0.09), wood_d):
                    self.P(pts, c)
        for pts, c in box_faces((bx, 0.25, bz), (1.55, 0.04, 0.55), wood_d):
            self.P(pts, c)
        # seed tray + sprouts on bench
        for pts, c in box_faces((bx-0.4, 0.90, bz), (0.55, 0.1, 0.36), (92, 70, 56)):
            self.P(pts, c)
        for i in range(6):
            faces, lines, discs = plant_faces((bx-0.6 + i*0.09, 0.96, bz + (0.08 if i % 2 else -0.08)), rng, n=2, scale=0.32)
            for pts, c in faces: self.P(pts, c)
        # watering can beside bench
        can_col = (104, 132, 132)
        prof = [(0.001, 0.0), (0.13, 0.0), (0.155, 0.06), (0.155, 0.17), (0.12, 0.22), (0.095, 0.23)]
        cx, cz = -3.35, -0.35
        for pts, c in lathe_faces((cx, 0.0, cz), prof, can_col, seg=20):
            self.P(pts, c)
        self.discs.append(((cx, 0.232, cz), (1, 0, 0), (0, 0, 1), 0.085, 0.085, (30, 36, 38), None))
        for pts in tube3d_faces((cx+0.10, 0.05, cz+0.05), (cx+0.34, 0.20, cz+0.16), 0.028, 0.02, 8):
            self.P(pts, can_col)
        self.discs.append(((cx+0.36, 0.21, cz+0.17), (0.7, 0, 0.7), (0, 1, 0), 0.055, 0.055, (86, 112, 112), None))
        arc = []
        for i in range(13):
            a = math.pi * i / 12
            arc.append((cx + 0.16 * math.cos(a), 0.16 + 0.17 * math.sin(a), cz - 0.02))
        self.L(arc, (70, 94, 94), 0.016)
        # trowel on bench
        for pts in tube3d_faces((bx+0.45, 0.87, bz+0.1), (bx+0.62, 0.87, bz+0.16), 0.018, 0.016, 8):
            self.P(pts, (176, 66, 50))
        self.P([(bx+0.62, 0.865, bz+0.10), (bx+0.45, 0.865, bz+0.16), (bx+0.60, 0.865, bz+0.26)], (150, 158, 166))
        # trellis with vines (back-right)
        tx0, tx1, tz = 2.3, 5.9, -2.62
        for x in (tx0, (tx0+tx1)/2, tx1):
            for pts, c in box_faces((x, 1.1, tz), (0.08, 2.2, 0.08), wood_d):
                self.P(pts, c)
        for y in (0.5, 1.1, 1.7, 2.15):
            for pts, c in box_faces(((tx0+tx1)/2, y, tz), (tx1-tx0, 0.06, 0.06), wood):
                self.P(pts, c)
        self.sway_plants.append(((tx0+0.3, 0.0, tz), 7, 2.6))
        self.sway_plants.append(((tx1-0.4, 0.0, tz), 11, 2.4))
        for i in range(9):
            x = tx0 + 0.3 + i * 0.4; y = 0.35 + (i % 4) * 0.45
            self.discs.append(((x, y, tz+0.07), (1, 0, 0), (0, 1, 0), 0.045, 0.045, (214, 84, 60), None))
        # pergola over the run path + hanging planter anchor beam
        for (px, pz) in [(1.15, -1.15), (1.15, 2.05), (3.85, -1.15), (3.85, 2.05)]:
            for pts, c in box_faces((px, 1.3, pz), (0.095, 2.6, 0.095), wood_d):
                self.P(pts, c)
        for pts, c in box_faces((2.5, 2.66, 2.05), (3.0, 0.09, 0.11), wood):
            self.P(pts, c)
        for pts, c in box_faces((2.5, 2.66, -1.15), (3.0, 0.09, 0.11), wood):
            self.P(pts, c)
        for x in (1.3, 2.5, 3.7):
            for pts, c in box_faces((x, 2.62, 0.45), (0.08, 0.08, 3.4), wood):
                self.P(pts, c)
        self.hanging_anchor = (2.5, 2.58, 2.0)
        # string light poles + wires + bulbs (back row)
        poles = [-4.2, -0.6, 3.0, 6.6]
        for x in poles:
            for pts, c in box_faces((x, 1.3, -2.78), (0.07, 2.6, 0.07), (84, 70, 58)):
                self.P(pts, c)
        for s in range(len(poles)-1):
            x0, x1 = poles[s], poles[s+1]
            wire = []
            for i in range(17):
                t = i/16
                wire.append(((x0+(x1-x0)*t), 2.58 - 0.34*math.sin(math.pi*t), -2.78))
            self.L(wire, (40, 36, 34), 0.006)
            for i in range(1, 8):
                t = i/8
                bx2 = x0+(x1-x0)*t; by = 2.58 - 0.34*math.sin(math.pi*t) - 0.07
                self.discs.append(((bx2, by, -2.78), (1, 0, 0), (0, 1, 0), 0.085, 0.085, (255, 196, 110), 42))
                self.discs.append(((bx2, by, -2.78), (1, 0, 0), (0, 1, 0), 0.034, 0.034, (255, 222, 150), 215))

    # pots ----------------------------------------------------------------
    def _pots(self, rng):
        terra = (186, 104, 72)
        prof = [(0.001, 0.0), (0.16, 0.0), (0.19, 0.05), (0.22, 0.24), (0.26, 0.27), (0.26, 0.34), (0.21, 0.34)]
        spots = [(-3.4, 1.5, 1.15), (-1.9, 1.65, 0.9), (-0.4, 1.5, 1.25), (1.1, 1.65, 0.95),
                 (2.6, 1.5, 1.2), (4.1, 1.6, 0.9), (5.6, 1.55, 1.1), (7.3, 1.5, 1.0),
                 (-3.2, -1.7, 1.2), (-1.4, -1.8, 0.95), (0.4, -1.7, 1.25), (2.1, -1.85, 0.9),
                 (3.9, -1.7, 1.15), (5.8, -1.8, 0.95), (7.6, -1.7, 1.1),
                 (-4.6, 0.9, 1.3), (7.9, 0.7, 1.2)]
        for (x, z, s) in spots:
            pr = [(r*s, y*s) for r, y in prof]
            for pts, c in lathe_faces((x, 0, z), pr, terra, seg=16):
                self.P(pts, c)
            # soil + contact shadow (offset away from sun)
            self.discs.append(((x, 0.335*s, z), (1, 0, 0), (0, 0, 1), 0.20*s, 0.20*s, (66, 48, 38), None))
            self.T_disc_shadow(x - 0.14*s, z - 0.10*s, 0.30*s)
            top = (x, 0.34*s, z)
            if rng.random() < 0.55:
                self.sway_plants.append((top, int(x*10+z*7), 1.25*s))
            else:
                faces, lines, discs = plant_faces(top, rng, n=11, scale=1.2*s, flowers=(s > 1.0))
                for pts, c in faces: self.P(pts, c)
                for pts, c, w in lines: self.L(pts, c, w)
                for (cen, _u, cols, r) in discs:
                    self.discs.append((cen, (1, 0, 0), (0, 1, 0), r, r, rng.choice(cols), None))
        # hero sunflower pot (bigger) — stem/leaves static, head dynamic
        sx, _sy, sz = self.sunflower_pot
        pr = [(r*1.55, y*1.55) for r, y in prof]
        for pts, c in lathe_faces((sx, 0, sz), pr, (196, 112, 76), seg=20):
            self.P(pts, c)
        self.discs.append(((sx, 0.525, sz), (1, 0, 0), (0, 0, 1), 0.31, 0.31, (66, 48, 38), None))
        self.T_disc_shadow(sx - 0.2, sz - 0.14, 0.45)
        for pts in tube3d_faces((sx, 0.5, sz), (sx + 0.12, 1.95, sz + 0.05), 0.028, 0.02, 8):
            self.P(pts, (74, 124, 70))
        for (oy, az, L) in [(0.85, 40, 0.5), (1.15, 200, 0.55), (1.45, 120, 0.45)]:
            poly, spine = leaf_geometry((sx + 0.04*(oy), oy, sz), az, 32, L, 0.2)
            self.P(poly, (80, 136, 76)); self.L(spine, (44, 84, 44), 0.005)
        self.sunflower_top = (sx + 0.12, 1.95, sz + 0.05)

    def T_disc_shadow(self, x, z, r):
        pts = []
        for i in range(16):
            a = 2*math.pi*i/16
            pts.append((x + r*1.25*math.cos(a), 0.016, z + r*0.62*math.sin(a)))
        self.T(pts, (38, 40, 52), 62, depth_bias=-0.03)

    # per-frame draws -----------------------------------------------------
    def draw_static(self, R):
        for pts, col, flat, _bias in self.opaque:
            R.poly(pts, col, flat=flat, depth_bias=_bias)
        for pts, col, w in self.lines:
            R.line(pts, col, w)
        for (cen, u, v, ru, rv, col, alpha) in self.discs:
            R.disc(cen, u, v, ru, rv, col, seg=16, alpha=alpha, flat=True)
        for pts, col, alpha, _bias in self.transparent:
            R.poly(pts, col, alpha=alpha, flat=True, depth_bias=_bias)

    def draw_clouds(self, R, frame):
        for (cx, cy, cz, rx, ry, ph, drift) in self.clouds:
            ox = cx + frame * drift
            pts = []
            for i in range(22):
                a = 2 * math.pi * i / 22
                bump = 1 + 0.16 * math.sin(a * 3 + ph) + 0.08 * math.sin(a * 7 + ph * 2)
                flat_bottom = 0.72 if math.sin(a) < 0 else 1.0
                pts.append((ox + rx * bump * math.cos(a), cy + ry * bump * flat_bottom * math.sin(a), cz))
            R.poly(pts, (222, 233, 243), flat=True)

    def draw_sway_plants(self, R, frame):
        wind = lambda x: 0.5 + 0.5 * math.sin(frame * 0.045 + x * 1.7)
        for (origin, seed, scale) in self.sway_plants:
            rng = random.Random(seed * 7919 + 13)
            gust = 2.2 * wind(origin[0]) * scale
            n = 9 if scale < 3 else 16
            for k in range(n):
                az = rng.uniform(0, 360); el = rng.uniform(15, 58)
                L = rng.uniform(0.2, 0.4) * (scale if scale < 3 else 1.1); W = L * 0.42
                poly, spine = leaf_geometry(origin, az, el, L, W, droop=rng.uniform(0.12, 0.3))
                ang = gust * (0.4 + 0.6 * (k % 3) / 2)
                side_axis = vnorm(vcross((0, 1, 0), vnorm(vsub(poly[3], origin)))) if k % 2 else (1, 0, 0)
                poly2 = [vadd(origin, rot_axis(vsub(p, origin), side_axis, ang)) for p in poly]
                R.poly(poly2, rng.choice(GREENS))
                spine2 = [vadd(origin, rot_axis(vsub(p, origin), side_axis, ang)) for p in spine]
                R.line(spine2, (40, 76, 44), 0.0035 * min(scale, 1.4))

    def draw_hanging_planter(self, R, frame, angle_deg):
        ax, ay, az = self.hanging_anchor
        swing = math.radians(angle_deg)
        # pendulum about X axis at anchor: pot hangs L below, swings in Z
        L = 0.62
        pot_c = (ax, ay - L * math.cos(swing), az + L * math.sin(swing))
        chain_top = (ax, ay, az)
        R.line([chain_top, pot_c], (52, 48, 46), 0.012)
        R.line([(ax, ay, az), (pot_c[0], pot_c[1] + 0.10, pot_c[2])], (52, 48, 46), 0.008)
        prof = [(r*0.62, y*0.62) for r, y in [(0.001, 0), (0.16, 0), (0.19, 0.05), (0.22, 0.24), (0.26, 0.27), (0.26, 0.34), (0.21, 0.34)]]
        for pts, c in lathe_faces((pot_c[0], pot_c[1]-0.21, pot_c[2]), prof, (186, 104, 72), seg=14):
            R.poly(pts, c)
        rng = random.Random(4242)
        top = (pot_c[0], pot_c[1] + 0.005, pot_c[2])
        faces, lines, discs = plant_faces(top, rng, n=10, scale=0.72)
        for pts, c in faces:
            moved = [vadd(vsub(p, top), pot_c) if False else (p[0] + (pot_c[0]-top[0]), p[1] + (pot_c[1]-top[1]) + 0.0, p[2] + (pot_c[2]-top[2])) for p in pts]
            R.poly(moved, c)
        # trailing vines
        for dz, dx in [(0.10, 0.12), (-0.08, -0.13), (0.02, 0.16)]:
            base = (pot_c[0] + dx, pot_c[1], pot_c[2] + dz)
            pts = [base, (base[0] + dx*0.7, base[1] - 0.16, base[2] + dz*0.8),
                   (base[0] + dx*1.3, base[1] - 0.30, base[2] + dz*1.2)]
            R.line(pts, (58, 108, 62), 0.008)

    def draw_sunflower_head(self, R, center, yaw_deg, pitch_deg, bloom, head_r=0.21):
        fr = Frame3D(center, yaw=yaw_deg, pitch=pitch_deg)
        # back sepal
        R.disc(fr.pt((0, 0, -0.02)), fr.ax, fr.ay, head_r*0.82, head_r*0.82, (60, 104, 60), seg=20, flat=True)
        # petals: tapered polygons around rim, opening rotates them outward
        petal_col = (246, 178, 52); petal_col2 = (238, 154, 44)
        for i in range(14):
            a = 2 * math.pi * i / 14
            dir2 = (math.cos(a), math.sin(a)); side2 = (-dir2[1], dir2[0])
            cen_r = head_r * (0.80 + 0.16 * bloom)
            cen = fr.pt((dir2[0]*cen_r, dir2[1]*cen_r, -0.005 - 0.02 * (1-bloom)))
            u_ax = vadd(vmul(fr.ax, dir2[0]), vmul(fr.ay, dir2[1]))
            v_ax = vadd(vmul(fr.ax, side2[0]), vmul(fr.ay, side2[1]))
            R.disc(cen, u_ax, v_ax, head_r*0.42*(0.75+0.35*bloom), head_r*0.20, petal_col if i % 2 else petal_col2, seg=12, flat=True)
        # seed disc with spiral dots
        R.disc(fr.pt((0, 0, 0.012)), fr.ax, fr.ay, head_r*0.74, head_r*0.74, (96, 66, 38), seg=22, flat=True)
        for i in range(42):
            a = i * 2.39996; rr = head_r * 0.74 * math.sqrt((i + 0.5) / 42) * 0.92
            c2 = (rr * math.cos(a), rr * math.sin(a))
            R.disc(fr.pt((c2[0], c2[1], 0.02)), fr.ax, fr.ay, 0.010, 0.010, (70, 46, 26), seg=8, flat=True)

# ---------------------------------------------------------------- origami crane
def draw_crane(R, pos, yaw=0.0, pitch=0.0, roll=0.0, flap_deg=0.0, scale=1.0, pattern=True):
    fr = Frame3D(pos, yaw=yaw, pitch=pitch, roll=roll)
    def P(x, y, z): return fr.pt((x*scale, y*scale, z*scale))
    white = (251, 243, 226); shade1 = (236, 224, 200); shade2 = (222, 206, 178); teal = (62, 142, 135)
    # body diamond
    nose = (0, -0.012, 0.155); chest = (0, 0.034, 0.095); back = (0, 0.044, -0.055)
    tailb = (0, 0.026, -0.155); belly = (0, -0.042, -0.015)
    lm = (-0.046, 0.004, 0.0); rm = (0.046, 0.004, 0.0)
    body_faces = [
        ([nose, lm, chest], white), ([nose, chest, rm], white),
        ([nose, rm, belly], shade1), ([nose, belly, lm], shade1),
        ([chest, lm, back], shade1), ([chest, back, rm], white),
        ([back, lm, tailb], shade2), ([back, tailb, rm], shade2),
        ([belly, lm, back], shade2), ([belly, back, rm], shade2),
    ]
    for f, c in body_faces:
        R.poly([P(*p) for p in f], c)
    # wings (articulated flap about forward axis at pivot)
    for side in (1, -1):
        pivot = (side * 0.028, 0.036, 0.015)
        def wing_pt(s, cfrac):
            # s: 0..0.205 span, cfrac: 0 front edge -> 1 back edge
            front_z = 0.095 - 0.98 * s
            back_z = -0.075 - 0.14 * s
            x = side * (0.028 + s); z = lerp(front_z, back_z, cfrac)
            y = 0.036 + 0.012 * math.sin(cfrac * math.pi) - 0.02 * s
            # flap rotation about z-axis through pivot (in local x/y)
            dx, dy = x - pivot[0], y - pivot[1]
            ang = math.radians(side * flap_deg)
            ca, sa = math.cos(ang), math.sin(ang)
            x2 = pivot[0] + dx*ca - dy*sa; y2 = pivot[1] + dx*sa + dy*ca
            return (x2, y2, z)
        rows = 4; cols = 3
        grid = [[wing_pt(0.205 * i/(rows-1), j/(cols-1)) for j in range(cols)] for i in range(rows)]
        for i in range(rows-1):
            for j in range(cols-1):
                col = white if (i + j) % 2 == 0 else shade1
                if i == rows-2: col = shade2 if j == 0 else white
                R.poly([P(*grid[i][j]), P(*grid[i+1][j]), P(*grid[i+1][j+1]), P(*grid[i][j+1])], col)
        # leading edge line
        R.line([P(*grid[i][0]) for i in range(rows)], (46, 96, 94), 0.0038 * scale)
        if pattern:
            for (sf, cf) in [(0.52, 0.35), (0.78, 0.45), (0.52, 0.7), (0.82, 0.72)]:
                cpt = wing_pt(0.205 * sf, cf)
                # small diamond on wing surface
                d = 0.016
                dia = [wing_pt(0.205*sf - d, cf), wing_pt(0.205*sf, cf - d*4),
                       wing_pt(0.205*sf + d, cf), wing_pt(0.205*sf, cf + d*4)]
                # raise slightly along rotated up
                R.poly([P(*p) for p in dia], teal, flat=True, depth_bias=-0.01)
    # neck + head + beak
    neck_a = (0, 0.028, 0.095); neck_b = (0, 0.088, 0.145)
    for f in tube3d_faces(P(*neck_a), P(*neck_b), 0.020*scale, 0.013*scale, 6):
        R.poly(f, shade1)
    head_c = (0, 0.098, 0.158)
    hd = [(0, 0.012, 0.0), (0.112, 0.0, 0.0)]  # (y,z) offsets placeholder replaced below
    hv = [(0, 0.110, 0.150), (-0.016, 0.096, 0.156), (0.016, 0.096, 0.156),
          (0, 0.084, 0.148), (0, 0.096, 0.176)]
    hfaces = [([hv[0], hv[1], hv[4]], white), ([hv[0], hv[4], hv[2]], white),
              ([hv[1], hv[3], hv[4]], shade1), ([hv[2], hv[4], hv[3]], shade1),
              ([hv[0], hv[3], hv[1]], shade2), ([hv[0], hv[2], hv[3]], shade2)]
    for f, c in hfaces:
        R.poly([P(*p) for p in f], c)
    for f in tube3d_faces(P(0, 0.096, 0.172), P(0, 0.090, 0.228), 0.009*scale, 0.0015*scale, 6):
        R.poly(f, (232, 140, 84))
    # eye dot
    R.disc(P(0.0145, 0.100, 0.162), fr.ax, fr.ay, 0.0035*scale, 0.0035*scale, (30, 28, 34), seg=8, flat=True)
    # tail fan upswept
    tail_tip = (0, 0.095, -0.225)
    R.poly([P(0, 0.040, -0.10), P(-0.030, 0.030, -0.13), P(*tail_tip)], shade1)
    R.poly([P(0, 0.040, -0.10), P(*tail_tip), P(0.030, 0.030, -0.13)], white)
    R.line([P(0, 0.040, -0.10), P(*tail_tip)], (120, 110, 96), 0.0028 * scale)
    return fr
