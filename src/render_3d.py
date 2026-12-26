#!/usr/bin/env python3
"""Full-3D (smooth-shaded) version of ep-001 "The Paper Crane Runaway".

Same master timeline as the 2.5D and 2D cuts (animation.evaluate_frame drives
pose, cranes, sunflower, splash, ripples and cameras, so the procedural
soundtrack stays in sync), but rendered with a purpose-built smooth-shaded
software 3D rasterizer: high-segment smoothly-normalled meshes, per-pixel
Lambert + Blinn-Phong specular, hemisphere ambient, exponential fog, a
procedural sky/sun shader, world-space tile/window/seed materials, soft blob
shadows. (The sandbox has no Chromium/Blender for the skill's Remotion/Three
or Blender stacks; see audits/implementation-audit-ep001.md.)

Frames are 1080x1920 at 30 fps; --ss supersamples the 3D buffer.
"""
import argparse
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animation as AN
import character as CH
from engine3d import Frame3D, clamp

# ---------------------------------------------------------------- materials
def _lin(rgb):
    return tuple((c / 255.0) ** 2.2 for c in rgb)


MATS = {}
MAT_LIST = []


def mat(name, rgb, spec=0.05, shin=22.0, emissive=(0, 0, 0), side=0, kind='std'):
    m = dict(name=name, alb=_lin(rgb), spec=spec, shin=shin,
             emi=tuple(e * (1 / 2.2) ** 0 for e in emissive), side=side, kind=kind)
    MATS[name] = m
    m['id'] = len(MAT_LIST)
    MAT_LIST.append(m)
    return m


mat('skin', (185, 122, 86), spec=0.06, shin=24)
mat('skin_sh', (162, 100, 67), spec=0.06, shin=24)
mat('hair', (51, 38, 63), spec=0.14, shin=34)
mat('hair_sh', (37, 27, 47), spec=0.14, shin=34)
mat('cream', (243, 230, 207), spec=0.05, shin=18)
mat('cream_sh', (219, 195, 159), spec=0.05, shin=18)
mat('sage', (127, 169, 140), spec=0.05, shin=20)
mat('sage_sh', (99, 136, 112), spec=0.05, shin=20)
mat('must', (227, 169, 60), spec=0.08, shin=24)
mat('must_sh', (196, 138, 38), spec=0.08, shin=24)
mat('must_ds', (227, 169, 60), spec=0.08, shin=24, side=1)
mat('coral', (228, 101, 79), spec=0.20, shin=44)
mat('coral_sh', (190, 74, 58), spec=0.20, shin=44)
mat('mint', (143, 216, 192), spec=0.12, shin=30)
mat('paper', (250, 246, 236), spec=0.08, shin=26, side=1)
mat('paper_sh', (227, 225, 211), spec=0.08, shin=26, side=1)
mat('beak', (224, 138, 60), spec=0.15, shin=36)
mat('eye_white', (252, 250, 244), spec=0.55, shin=70)
mat('iris', (214, 138, 40), spec=0.45, shin=64)
mat('pupil', (40, 26, 18), spec=0.35, shin=50)
mat('ink', (43, 33, 40), spec=0.10, shin=30)
mat('mouth_line', (84, 48, 40), spec=0.05, shin=18)
mat('mouth_dark', (130, 62, 47), spec=0.10, shin=30)
mat('tongue', (222, 120, 110), spec=0.25, shin=40)
mat('teeth', (250, 248, 240), spec=0.20, shin=40)
mat('blush', (206, 126, 98), spec=0.02, shin=12)
mat('catch', (255, 255, 255), emissive=(1.6, 1.6, 1.6))
mat('wood', (138, 90, 51), spec=0.04, shin=14)
mat('wood_d', (105, 66, 36), spec=0.04, shin=14)
mat('terra', (201, 111, 74), spec=0.07, shin=20)
mat('terra_d', (170, 88, 56), spec=0.07, shin=20)
mat('soil', (74, 50, 38), spec=0.01, shin=8)
mat('leaf', (94, 158, 82), spec=0.10, shin=26, side=1)
mat('leaf_d', (63, 119, 55), spec=0.10, shin=26, side=1)
mat('leaf_l', (128, 190, 108), spec=0.12, shin=28, side=1)
mat('stem', (76, 134, 68), spec=0.08, shin=20)
mat('brick', (186, 143, 118), spec=0.04, shin=14)
mat('coping', (209, 178, 148), spec=0.06, shin=18)
mat('rail', (47, 79, 74), spec=0.35, shin=36)
mat('city_far', (176, 194, 214), spec=0.02, shin=10, kind='building')
mat('city_near', (144, 166, 190), spec=0.03, shin=12, kind='building')
mat('city_dark', (128, 148, 172), spec=0.02, shin=10, kind='building')
mat('cloud', (250, 247, 240), spec=0.0, shin=8, emissive=(0.10, 0.10, 0.09))
mat('glass', (186, 212, 226), spec=0.65, shin=90)
mat('metal', (104, 132, 132), spec=0.45, shin=48)
mat('book', (196, 84, 70), spec=0.08, shin=20)
mat('petal', (246, 162, 30), spec=0.10, shin=26, side=1)
mat('petal2', (249, 184, 59), spec=0.10, shin=26, side=1)
mat('seed_disc', (122, 82, 46), spec=0.06, shin=16, kind='disc')
mat('sepal', (66, 122, 58), spec=0.08, shin=20)
mat('puddle', (148, 184, 218), spec=1.0, shin=130)
mat('drop', (168, 205, 238), spec=0.7, shin=90)
mat('ripple0', (238, 247, 252), spec=0.3, shin=60)
mat('ripple1', (196, 220, 238), spec=0.3, shin=60)
mat('ripple2', (160, 198, 226), spec=0.3, shin=60)
mat('bulb', (150, 115, 55), spec=0.2, shin=30, emissive=(1.35, 1.02, 0.52))
mat('wire', (52, 44, 40), spec=0.05, shin=12)
mat('sole', (122, 72, 58), spec=0.05, shin=14)
mat('ground_far', (196, 186, 164), spec=0.02, shin=10)
mat('floor', (216, 195, 162), kind='floor')
mat('shadow', (0, 0, 0), kind='shadow')
mat('sparkle', (255, 240, 200), side=1, emissive=(1.5, 1.3, 0.85))

SUN_DIR = np.array([0.62, 0.78, 0.42], dtype=np.float64)
SUN_DIR /= np.linalg.norm(SUN_DIR)
SUN_COL = np.array([1.06, 1.0, 0.92])
HEMI_SKY = np.array([0.34, 0.42, 0.55])
HEMI_GND = np.array([0.30, 0.26, 0.20])
FOG_COL = np.array(_lin((196, 214, 230)))
FOG_DENSITY = 0.015


# ---------------------------------------------------------------- geometry
class G:
    def __init__(self):
        self.V = []
        self.N = []
        self.F = []
        self.M = []
        self.UV = []

    def add(self, V, N, F, matname, M3=None, t=None, uvs=None):
        V = np.asarray(V, dtype=np.float64)
        N = np.asarray(N, dtype=np.float64)
        if M3 is not None:
            M3 = np.asarray(M3, dtype=np.float64)
            V = V @ M3.T
            iT = np.linalg.inv(M3).T
            N = N @ iT.T
            nl = np.linalg.norm(N, axis=1)
            nl[nl < 1e-12] = 1.0
            N = N / nl[:, None]
        if t is not None:
            V = V + np.asarray(t, dtype=np.float64)
        base = sum(v.shape[0] for v in self.V)
        self.V.append(V)
        self.N.append(N)
        self.F.append(np.asarray(F, dtype=np.int64) + base)
        mid = MATS[matname]['id']
        self.M.append(np.full(len(F), mid, dtype=np.int64))
        if uvs is None:
            uvs = np.zeros((len(V), 2))
        self.UV.append(np.asarray(uvs, dtype=np.float64))

    def arrays(self):
        return dict(V=np.vstack(self.V), N=np.vstack(self.N), F=np.vstack(self.F),
                    M=np.concatenate(self.M), UV=np.vstack(self.UV))


def smooth_normals(V, F):
    N = np.zeros_like(V)
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    for c in range(3):
        np.add.at(N[:, c], F[:, 0], fn[:, c])
        np.add.at(N[:, c], F[:, 1], fn[:, c])
        np.add.at(N[:, c], F[:, 2], fn[:, c])
    nl = np.linalg.norm(N, axis=1)
    nl[nl < 1e-12] = 1.0
    return N / nl[:, None]


def grid_faces(nu, nv, wrap_u=False):
    F = []
    for j in range(nv - 1):
        for i in range(nu):
            i2 = (i + 1) % nu if wrap_u else i + 1
            if not wrap_u and i == nu - 1:
                continue
            a = j * nu + i
            b = j * nu + i2
            c = (j + 1) * nu + i2
            d = (j + 1) * nu + i
            F.append((a, b, c))
            F.append((a, c, d))
    return np.array(F, dtype=np.int64)


def patch(G_, fn, nu, nv, matname, wrap_u=False, uv_fn=None):
    """fn(u,v)->point on a grid; rows along v."""
    V = []
    UV = []
    for j in range(nv):
        v = j / (nv - 1) if nv > 1 else 0.0
        for i in range(nu):
            u = i / nu if wrap_u else (i / (nu - 1) if nu > 1 else 0.0)
            V.append(fn(u, v))
            UV.append(uv_fn(u, v) if uv_fn else (u, v))
    V = np.array(V, dtype=np.float64)
    F = grid_faces(nu, nv, wrap_u)
    N = smooth_normals(V, F)
    G_.add(V, N, F, matname, uvs=np.array(UV))


def ellipsoid(G_, center, axes, radii, matname, seg_u=20, seg_v=14, noise=0.0, seed=3, uv_radial=False):
    ax, ay, az = [np.asarray(a, dtype=np.float64) for a in axes]
    ax = ax / np.linalg.norm(ax); ay = ay / np.linalg.norm(ay); az = az / np.linalg.norm(az)
    M3 = np.column_stack([ax * radii[0], ay * radii[1], az * radii[2]])
    def fn(u, v):
        phi = math.pi * (0.015 + 0.97 * v)
        th = 2 * math.pi * u
        r = math.sin(phi)
        x, y, z = r * math.cos(th), math.cos(phi), r * math.sin(th)
        if noise > 0:
            s = 1.0 + noise * (0.55 * math.sin(5 * th + seed) * math.sin(4 * phi + seed * 1.7)
                               + 0.45 * math.sin(9 * th + 3 * phi + seed * 0.6))
            x, y, z = x * s, y * s, z * s
        return (x, y, z)
    patch(G_, fn, seg_u, seg_v + 1, matname, wrap_u=True,
          uv_fn=(lambda u, v: (math.sin(math.pi * v), u)) if uv_radial else None)
    # note: patch built unit sphere; apply transform by rebuilding through add is complex;
    # simpler: transform last-added mesh in place
    V = G_.V[-1]; N = G_.N[-1]
    iT = np.linalg.inv(M3).T
    V2 = V @ M3.T + np.asarray(center, dtype=np.float64)
    N2 = N @ iT.T
    nl = np.linalg.norm(N2, axis=1); nl[nl < 1e-12] = 1.0
    G_.V[-1] = V2; G_.N[-1] = N2 / nl[:, None]


def _rings_mesh(G_, rings, matname, wrap=True, uvs=None):
    """rings: list of (center(3), e1(3), e2(3), radius) -> tube surface."""
    seg = len(rings[0][3]) if False else None
    pts = []
    maxseg = 0
    for (_, _, _, rr) in rings:
        pts.append(np.array(rr))
        maxseg = max(maxseg, len(rr))
    V = []
    for (c, e1, e2, rr) in rings:
        rr = np.array(rr, dtype=np.float64)
        for a in range(maxseg):
            th = 2 * math.pi * a / maxseg
            V.append(np.asarray(c) + (e1 * math.cos(th) + e2 * math.sin(th)) * rr[a % len(rr)])
    V = np.array(V)
    F = grid_faces(maxseg, len(rings), wrap_u=wrap)
    N = smooth_normals(V, F)
    G_.add(V, N, F, matname, uvs=uvs)


def _perp_frame(t):
    t = np.asarray(t, dtype=np.float64)
    t = t / (np.linalg.norm(t) + 1e-12)
    ref = np.array([0.0, 1.0, 0.0]) if abs(t[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(ref, t); e1 /= (np.linalg.norm(e1) + 1e-12)
    e2 = np.cross(t, e1)
    return e1, e2


def capsule(G_, a, b, r1, r2, matname, seg=14, cap=4):
    a = np.asarray(a, dtype=np.float64); b = np.asarray(b, dtype=np.float64)
    u = b - a
    L = np.linalg.norm(u) + 1e-12
    u /= L
    e1, e2 = _perp_frame(u)
    rings = []
    for j in range(cap + 1):
        th = -math.pi / 2 + (math.pi / 2) * j / cap
        s = -r1 * math.cos(th + math.pi / 2) * 0 + (-r1 * math.sin(th - 0) * 0)
        # hemisphere from pole (s=-r1) to equator (s=0): s=-r1*cos(phi), rad=r1*sin(phi), phi 0..pi/2
        phi = (math.pi / 2) * j / cap
        s = -r1 * math.cos(phi); rad = r1 * math.sin(phi)
        rings.append((a + u * s, e1, e2, [rad] * seg))
    rings.append((a, e1, e2, [r1] * seg))
    rings.append((b, e1, e2, [r2] * seg))
    for j in range(1, cap + 1):
        phi = (math.pi / 2) * j / cap
        s = L + r2 * math.sin(phi); rad = r2 * math.cos(phi)
        rings.append((a + u * s, e1, e2, [max(rad, 0.0008)] * seg))
    _rings_mesh(G_, rings, matname)


def tube_path(G_, pts, radii, matname, seg=10):
    pts = [np.asarray(p, dtype=np.float64) for p in pts]
    if np.isscalar(radii):
        radii = [radii] * len(pts)
    rings = []
    n_prev = None
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t / (np.linalg.norm(t) + 1e-12)
        if n_prev is None:
            e1, e2 = _perp_frame(t)
        else:
            e1 = n_prev - t * float(np.dot(n_prev, t))
            ln = np.linalg.norm(e1)
            if ln < 1e-9:
                e1, e2 = _perp_frame(t)
            else:
                e1 /= ln
                e2 = np.cross(t, e1)
        n_prev = e1
        rings.append((p, e1, e2, [radii[i]] * seg))
    _rings_mesh(G_, rings, matname)


def lathe(G_, profile, matname, seg=20, M3=None, t=None, cap_start=False, cap_end=False):
    """profile: list of (r, y) around local Y."""
    prof = list(profile)
    if cap_start:
        prof = [(0.0012, prof[0][1] - 0.0012)] + prof
    if cap_end:
        prof = prof + [(0.0012, prof[-1][1] + 0.0012)]
    def fn(u, v):
        fi = v * (len(prof) - 1)
        i0 = min(int(fi), len(prof) - 2)
        fr = fi - i0
        r = prof[i0][0] * (1 - fr) + prof[i0 + 1][0] * fr
        y = prof[i0][1] * (1 - fr) + prof[i0 + 1][1] * fr
        th = 2 * math.pi * u
        return (r * math.sin(th), y, r * math.cos(th))
    patch(G_, fn, seg, max(4, len(prof) * 2), matname, wrap_u=True)
    if M3 is not None or t is not None:
        V = G_.V[-1]; N = G_.N[-1]
        if M3 is not None:
            M3a = np.asarray(M3, dtype=np.float64)
            iT = np.linalg.inv(M3a).T
            V = V @ M3a.T
            N = N @ iT.T
            nl = np.linalg.norm(N, axis=1); nl[nl < 1e-12] = 1.0
            N = N / nl[:, None]
        if t is not None:
            V = V + np.asarray(t, dtype=np.float64)
        G_.V[-1] = V; G_.N[-1] = N


def box(G_, center, size, matname, axes=None, yaw_deg=0.0):
    if axes is None:
        a = math.radians(yaw_deg)
        ax = np.array([math.cos(a), 0, -math.sin(a)])
        ay = np.array([0.0, 1.0, 0.0])
        az = np.array([math.sin(a), 0, math.cos(a)])
    else:
        ax, ay, az = [np.asarray(x, dtype=np.float64) for x in axes]
    hs = np.array(size, dtype=np.float64) / 2
    verts = []
    norms = []
    faces = []
    # 6 faces, each quad with own 4 verts
    face_defs = [
        (az, [( -1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
        ((az * -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)]),
        (ax, [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]),
        ((ax * -1), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
        (ay, [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]),
        ((ay * -1), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ]
    c = np.asarray(center, dtype=np.float64)
    for (nrm, quad) in face_defs:
        base = len(verts)
        for (sx, sy, sz) in quad:
            local = np.array([sx * hs[0], sy * hs[1], sz * hs[2]])
            verts.append(c + ax * local[0] + ay * local[1] + az * local[2])
            norms.append(nrm)
        faces.append((base, base + 1, base + 2))
        faces.append((base, base + 2, base + 3))
    G_.add(np.array(verts), np.array(norms), np.array(faces), matname)


def disc_fan(G_, center, normal, radius, matname, seg=24, uv_radial=False):
    n = np.asarray(normal, dtype=np.float64); n /= (np.linalg.norm(n) + 1e-12)
    e1, e2 = _perp_frame(n)
    c = np.asarray(center, dtype=np.float64)
    V = [c]
    UV = [(0.0, 0.0)]
    for i in range(seg):
        th = 2 * math.pi * i / seg
        p = c + (e1 * math.cos(th) + e2 * math.sin(th)) * radius
        V.append(p)
        UV.append((1.0, i / seg) if uv_radial else (math.cos(th), math.sin(th)))
    F = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    N = np.tile(n, (len(V), 1))
    G_.add(np.array(V), N, np.array(F), matname, uvs=np.array(UV))


def annulus(G_, center, r_in, r_out, matname, seg=28):
    c = np.asarray(center, dtype=np.float64)
    V = []
    UV = []
    for ring, rr in ((0, r_in), (1, r_out)):
        for i in range(seg):
            th = 2 * math.pi * i / seg
            V.append(c + np.array([math.cos(th) * rr, 0, math.sin(th) * rr]))
            UV.append((ring, i / seg))
    F = []
    for i in range(seg):
        i2 = (i + 1) % seg
        F.append((i, seg + i2, seg + i))
        F.append((i, i2, seg + i2))
    N = np.tile(np.array([0.0, 1.0, 0.0]), (len(V), 1))
    G_.add(np.array(V), N, np.array(F), matname, uvs=np.array(UV))


def torus(G_, center, axis, R, r_tube, matname, arc_deg=360.0, seg=22, seg_t=10):
    ax = np.asarray(axis, dtype=np.float64); ax /= (np.linalg.norm(ax) + 1e-12)
    e1, e2 = _perp_frame(ax)
    c = np.asarray(center, dtype=np.float64)
    na = max(3, int(seg * arc_deg / 360.0))
    V = []
    for i in range(na + 1):
        a = math.radians(arc_deg) * i / na
        ring_c = c + (e1 * math.cos(a) + e2 * math.sin(a)) * R
        radial = e1 * math.cos(a) + e2 * math.sin(a)
        for j in range(seg_t):
            b = 2 * math.pi * j / seg_t
            V.append(ring_c + (radial * math.cos(b) + ax * math.sin(b)) * r_tube)
    F = []
    for i in range(na):
        for j in range(seg_t):
            j2 = (j + 1) % seg_t
            a0 = i * seg_t + j; b0 = i * seg_t + j2
            c0 = (i + 1) * seg_t + j2; d0 = (i + 1) * seg_t + j
            F.append((a0, d0, c0)); F.append((a0, c0, b0))
    V = np.array(V)
    N = smooth_normals(V, np.array(F))
    G_.add(V, N, np.array(F), matname)


def cone(G_, a, b, r_base, matname, seg=10):
    a = np.asarray(a, dtype=np.float64); b = np.asarray(b, dtype=np.float64)
    mid = a + (b - a) * 0.55
    tube_path(G_, [a, mid, b], [r_base, r_base * 0.45, 0.0012], matname, seg=seg)


def flat_tris(G_, tris, matname):
    """tris: list of (p0,p1,p2) world points; flat normals, duplicated verts."""
    V = []
    N = []
    F = []
    for (p0, p1, p2) in tris:
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); p2 = np.asarray(p2, float)
        n = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(n)
        n = n / ln if ln > 1e-12 else np.array([0.0, 1.0, 0.0])
        base = len(V)
        V += [p0, p1, p2]
        N += [n, n, n]
        F.append((base, base + 1, base + 2))
    if V:
        G_.add(np.array(V), np.array(N), np.array(F), matname)


# ---------------------------------------------------------------- rasterizer
def _sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _hash2(ix, iy):
    s = np.sin(ix * 127.1 + iy * 311.7) * 43758.5453
    return s - np.floor(s)


def sky_image(W, H, cam, rgt, up, fwd, fpx, sun):
    xs = np.arange(W, dtype=np.float64)
    ys = np.arange(H, dtype=np.float64)
    dx = (xs - W / 2) / fpx
    dy = (H / 2 - ys) / fpx
    # dir = fwd + dx*right + dy*up, per pixel (broadcast rows/cols)
    DX = dx[None, :, None] * rgt[None, None, :]
    DY = dy[:, None, None] * up[None, None, :]
    D = DX + DY + fwd[None, None, :]
    D /= (np.linalg.norm(D, axis=2, keepdims=True) + 1e-12)
    elev = D[:, :, 1]
    zen = np.array(_lin((88, 148, 204)))
    hor = np.array(_lin((246, 216, 176)))
    gnd = np.array(_lin((214, 196, 168)))
    t = _sstep(-0.06, 0.48, elev)
    col = hor[None, None, :] * (1 - t[..., None]) + zen[None, None, :] * t[..., None]
    below = _sstep(0.03, -0.25, elev)
    col = col * (1 - below[..., None]) + gnd[None, None, :] * below[..., None]
    s = np.clip(np.sum(D * sun[None, None, :], axis=2), 0, 1)
    suncol = np.array([1.0, 0.93, 0.78])
    col += suncol[None, None, :] * ((s ** 700) * 2.4 + (s ** 20) * 0.20 + (s ** 4) * 0.07)[..., None]
    return col.astype(np.float64)


def shade_pixels(matd, N, Wp, UV, Vd, z):
    """Returns (out_rgb, blend_mul_factor_or_None). Arrays over hit pixels."""
    kind = matd['kind']
    alb = np.array(matd['alb'])
    spec_k = matd['spec']; shin = matd['shin']
    if kind == 'floor':
        x = Wp[:, 0]; zc = Wp[:, 2]
        cell = 0.8
        ix = np.floor(x / cell); iz = np.floor(zc / cell)
        parity = (np.mod(ix + iz, 2.0))
        fx = x / cell - ix; fz = zc / cell - iz
        bd = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fz, 1 - fz)) * cell
        grout = _sstep(0.008, 0.034, bd)
        tileA = np.array(_lin((216, 195, 162)))
        tileB = np.array(_lin((188, 163, 128)))
        groutC = np.array(_lin((102, 84, 66)))
        var = 0.94 + 0.10 * _hash2(ix, iz)
        base = np.where(parity[:, None] > 0.5, tileB, tileA) * var[:, None]
        alb_arr = groutC[None, :] * (1 - grout[:, None]) + base * grout[:, None]
        # wet mask near hero puddle + small puddle
        wet = np.zeros(len(x))
        for (cx, cz, rx, rz) in ((4.85, 0.15, 1.25, 0.8), (-0.6, 1.15, 1.0, 0.65)):
            d = np.sqrt(((x - cx) / rx) ** 2 + ((zc - cz) / rz) ** 2)
            wet = np.maximum(wet, 1 - _sstep(0.55, 1.05, d))
        alb_arr = alb_arr * (1 - 0.18 * wet[:, None]) + np.array(_lin((150, 176, 204)))[None, :] * (0.35 * wet[:, None])
        spec_arr = 0.22 + 0.75 * wet
        shin_arr = 34.0 + 110.0 * wet
        alb = alb_arr
        spec_k = spec_arr; shin = shin_arr
    elif kind == 'building':
        dom_z = np.abs(N[:, 2]) >= np.abs(N[:, 0])
        dom_y = np.abs(N[:, 1]) > 0.7
        u = np.where(dom_z, Wp[:, 0], Wp[:, 2])
        v = Wp[:, 1]
        cw, ch = 1.15, 1.7
        iu = np.floor(u / cw); iv = np.floor(v / ch)
        fu = u / cw - iu; fv = v / ch - iv
        win = ((fu > 0.32) & (fu < 0.68) & (fv > 0.30) & (fv < 0.72)).astype(np.float64)
        h = _hash2(iu, iv * 1.37)
        lit = ((h > 0.80) & (win > 0)).astype(np.float64)
        glassc = np.array(_lin((96, 120, 146)))
        base = np.tile(np.array(matd['alb']), (len(u), 1))
        alb_arr = base * (1 - win[:, None] * 0.55) + glassc[None, :] * (win[:, None] * 0.55)
        alb_arr += np.array(_lin((255, 214, 140)))[None, :] * (lit[:, None] * 0.85)
        roof = dom_y.astype(np.float64)
        alb_arr = alb_arr * (1 - roof[:, None] * 0.35)
        alb = alb_arr
        spec_k = 0.05
    elif kind == 'disc':
        uvx = UV[:, 0]; uvy = UV[:, 1]
        r = np.sqrt(uvx ** 2 + uvy ** 2)
        gx = uvx * 8.0; gy = uvy * 8.0
        ix = np.floor(gx); iy = np.floor(gy)
        d = np.sqrt((gx - ix - 0.5) ** 2 + (gy - iy - 0.5) ** 2)
        seedm = (1 - _sstep(0.26, 0.44, d)) * (1 - _sstep(0.88, 1.0, r))
        seedm *= 0.55 + 0.45 * _hash2(ix * 3.1, iy * 1.7)
        base = np.tile(np.array(matd['alb']), (len(uvx), 1))
        dark = np.array(_lin((74, 46, 24)))
        alb = base * (1 - seedm[:, None]) + dark[None, :] * seedm[:, None]
        alb = alb * (1 - 0.25 * _sstep(0.6, 1.0, r)[:, None])
    else:
        alb = np.tile(np.array(matd['alb']), (len(N), 1)) if len(N) else np.zeros((0, 3))
    if kind == 'shadow':
        r_uv = UV[:, 0]
        f = 0.60 + 0.40 * _sstep(0.45, 1.0, r_uv)
        return None, f
    diff = np.clip(np.sum(N * SUN_DIR[None, :], axis=1), 0, 1)
    hemi = HEMI_GND[None, :] * (1 - (N[:, 1] * 0.5 + 0.5)[:, None]) + HEMI_SKY[None, :] * (N[:, 1] * 0.5 + 0.5)[:, None]
    hv = SUN_DIR[None, :] + Vd
    hv /= (np.linalg.norm(hv, axis=1, keepdims=True) + 1e-12)
    ndh = np.clip(np.sum(N * hv, axis=1), 0, 1)
    if np.isscalar(spec_k):
        sp = (ndh ** shin) * spec_k * (0.30 + 0.70 * diff)
    else:
        sp = (ndh ** shin) * spec_k * (0.30 + 0.70 * diff)
    emi = np.array(matd['emi'])
    col = alb * (hemi * 0.85 + SUN_COL[None, :] * diff[:, None]) + SUN_COL[None, :] * sp[:, None] + emi[None, :]
    # fog (exp2)
    if kind != 'disc':
        f = 1 - np.exp(-((z * FOG_DENSITY) ** 2))
        col = col * (1 - f[:, None]) + FOG_COL[None, :] * f[:, None]
    else:
        f = 1 - np.exp(-((z * FOG_DENSITY) ** 2))
        col = col * (1 - f[:, None]) + FOG_COL[None, :] * f[:, None]
    return col, None


def _clip_near(poly):
    """poly: list of (campos3, normal3, world3, uv2). Clip z>=0.35."""
    out = []
    n = len(poly)
    for i in range(n):
        cur = poly[i]; prv = poly[i - 1]
        cz, pz = cur[0][2], prv[0][2]
        cur_in = cz >= 0.35
        prv_in = pz >= 0.35
        if cur_in != prv_in:
            t = (0.35 - pz) / (cz - pz) if abs(cz - pz) > 1e-12 else 0.5
            t = min(1.0, max(0.0, t))
            cp = tuple(prv[0][k] + (cur[0][k] - prv[0][k]) * t for k in range(3))
            cn = tuple(prv[1][k] + (cur[1][k] - prv[1][k]) * t for k in range(3))
            cw = tuple(prv[2][k] + (cur[2][k] - prv[2][k]) * t for k in range(3))
            cu = tuple(prv[3][k] + (cur[3][k] - prv[3][k]) * t for k in range(2))
            out.append((cp, cn, cw, cu))
        if cur_in:
            out.append(cur)
    return out


# ---------------------------------------------------------------- numba rasterizer
try:
    from numba import njit as _njit
    _HAVE_NUMBA = True
except Exception:
    _HAVE_NUMBA = False

_MAT_ARRAYS = None


def _mat_arrays():
    global _MAT_ARRAYS
    if _MAT_ARRAYS is None:
        kind_id = {'std': 0, 'floor': 1, 'building': 2, 'disc': 3, 'shadow': 4}
        MA = np.array([m['alb'] for m in MAT_LIST], dtype=np.float64)
        MSP = np.array([m['spec'] for m in MAT_LIST], dtype=np.float64)
        MSH = np.array([m['shin'] for m in MAT_LIST], dtype=np.float64)
        MEM = np.array([m['emi'] for m in MAT_LIST], dtype=np.float64)
        MK = np.array([kind_id[m['kind']] for m in MAT_LIST], dtype=np.int64)
        MS = np.array([m['side'] for m in MAT_LIST], dtype=np.int64)
        _MAT_ARRAYS = (MA, MSP, MSH, MEM, MK, MS)
    return _MAT_ARRAYS


_SHADE_CONST = np.array([
    _lin((216, 195, 162)), _lin((188, 163, 128)), _lin((102, 84, 66)),
    _lin((150, 176, 204)), _lin((96, 120, 146)), _lin((255, 214, 140)),
    _lin((74, 46, 24))], dtype=np.float64)

if _HAVE_NUMBA:
    @_njit(cache=False, fastmath=True)
    def _sstep1(a, b, x):
        t = (x - a) / (b - a)
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
        return t * t * (3.0 - 2.0 * t)

    @_njit(cache=False, fastmath=True)
    def _hash21(ix, iy):
        s = math.sin(ix * 127.1 + iy * 311.7) * 43758.5453
        return s - math.floor(s)

    @_njit(cache=False, fastmath=True)
    def _rast_kernel(img, zbuf, CX, CY, CZ, WV, NV, UVa, F, MI,
                     MA, MSP, MSH, MEM, MKIND, MSIDE, CONST,
                     cam, sun, suncol, hemisky, hemignd, fogcol, fogd, W, H, fpx):
        ntri = F.shape[0]
        pc = np.zeros((8, 3), dtype=np.float64)
        pw = np.zeros((8, 3), dtype=np.float64)
        pn = np.zeros((8, 3), dtype=np.float64)
        pu = np.zeros((8, 2), dtype=np.float64)
        qc = np.zeros((8, 3), dtype=np.float64)
        qw = np.zeros((8, 3), dtype=np.float64)
        qn = np.zeros((8, 3), dtype=np.float64)
        qu = np.zeros((8, 2), dtype=np.float64)
        for pas in range(2):
            for fi in range(ntri):
                mi = MI[fi]
                kind = MKIND[mi]
                if pas == 0 and kind == 4:
                    continue
                if pas == 1 and kind != 4:
                    continue
                for a in range(3):
                    idx = F[fi, a]
                    pc[a, 0] = CX[idx]; pc[a, 1] = CY[idx]; pc[a, 2] = CZ[idx]
                    for c in range(3):
                        pw[a, c] = WV[idx, c]; pn[a, c] = NV[idx, c]
                    pu[a, 0] = UVa[idx, 0]; pu[a, 1] = UVa[idx, 1]
                npoly = 3
                need = False
                for a in range(3):
                    if pc[a, 2] < 0.35:
                        need = True
                if need:
                    nout = 0
                    for i in range(3):
                        ip = i - 1
                        if ip < 0:
                            ip = 2
                        cz = pc[i, 2]; pz = pc[ip, 2]
                        cur_in = cz >= 0.35; prv_in = pz >= 0.35
                        if cur_in != prv_in:
                            if abs(cz - pz) > 1e-12:
                                t = (0.35 - pz) / (cz - pz)
                            else:
                                t = 0.5
                            if t < 0.0:
                                t = 0.0
                            elif t > 1.0:
                                t = 1.0
                            for c in range(3):
                                qc[nout, c] = pc[ip, c] + (pc[i, c] - pc[ip, c]) * t
                                qw[nout, c] = pw[ip, c] + (pw[i, c] - pw[ip, c]) * t
                                qn[nout, c] = pn[ip, c] + (pn[i, c] - pn[ip, c]) * t
                            for c in range(2):
                                qu[nout, c] = pu[ip, c] + (pu[i, c] - pu[ip, c]) * t
                            nout += 1
                        if cur_in:
                            for c in range(3):
                                qc[nout, c] = pc[i, c]; qw[nout, c] = pw[i, c]; qn[nout, c] = pn[i, c]
                            for c in range(2):
                                qu[nout, c] = pu[i, c]
                            nout += 1
                    if nout < 3:
                        continue
                    for a in range(nout):
                        for c in range(3):
                            pc[a, c] = qc[a, c]; pw[a, c] = qw[a, c]; pn[a, c] = qn[a, c]
                        for c in range(2):
                            pu[a, c] = qu[a, c]
                    npoly = nout
                side = MSIDE[mi]
                for k in range(1, npoly - 1):
                    i1 = k; i2 = k + 1
                    e1x = pc[i1, 0] - pc[0, 0]; e1y = pc[i1, 1] - pc[0, 1]; e1z = pc[i1, 2] - pc[0, 2]
                    e2x = pc[i2, 0] - pc[0, 0]; e2y = pc[i2, 1] - pc[0, 1]; e2z = pc[i2, 2] - pc[0, 2]
                    fnx = e1y * e2z - e1z * e2y; fny = e1z * e2x - e1x * e2z; fnz = e1x * e2y - e1y * e2x
                    cenx = (pc[0, 0] + pc[i1, 0] + pc[i2, 0]) / 3.0
                    ceny = (pc[0, 1] + pc[i1, 1] + pc[i2, 1]) / 3.0
                    cenz = (pc[0, 2] + pc[i1, 2] + pc[i2, 2]) / 3.0
                    facing = fnx * (-cenx) + fny * (-ceny) + fnz * (-cenz)
                    if side == 0 and facing <= 0.0:
                        continue
                    z0 = pc[0, 2]; z1 = pc[i1, 2]; z2 = pc[i2, 2]
                    if z0 < 0.35 or z1 < 0.35 or z2 < 0.35:
                        continue
                    sx0 = W / 2.0 + fpx * pc[0, 0] / z0; sy0 = H / 2.0 - fpx * pc[0, 1] / z0
                    sx1 = W / 2.0 + fpx * pc[i1, 0] / z1; sy1 = H / 2.0 - fpx * pc[i1, 1] / z1
                    sx2 = W / 2.0 + fpx * pc[i2, 0] / z2; sy2 = H / 2.0 - fpx * pc[i2, 1] / z2
                    minx = int(math.floor(min(sx0, sx1, sx2))); maxx = int(math.ceil(max(sx0, sx1, sx2)))
                    miny = int(math.floor(min(sy0, sy1, sy2))); maxy = int(math.ceil(max(sy0, sy1, sy2)))
                    if minx < 0:
                        minx = 0
                    if maxx > W - 1:
                        maxx = W - 1
                    if miny < 0:
                        miny = 0
                    if maxy > H - 1:
                        maxy = H - 1
                    if maxx < minx or maxy < miny:
                        continue
                    den = (sy1 - sy2) * (sx0 - sx2) + (sx2 - sx1) * (sy0 - sy2)
                    if abs(den) < 1e-9:
                        continue
                    for yy in range(miny, maxy + 1):
                        for xx in range(minx, maxx + 1):
                            gx = float(xx); gy = float(yy)
                            w0 = ((sy1 - sy2) * (gx - sx2) + (sx2 - sx1) * (gy - sy2)) / den
                            w1 = ((sy2 - sy0) * (gx - sx2) + (sx0 - sx2) * (gy - sy2)) / den
                            w2 = 1.0 - w0 - w1
                            if w0 < -1e-4 or w1 < -1e-4 or w2 < -1e-4:
                                continue
                            invz = w0 / z0 + w1 / z1 + w2 / z2
                            if invz < 1e-9:
                                invz = 1e-9
                            z = 1.0 / invz
                            if z >= zbuf[yy, xx] or z <= 0.3:
                                continue
                            q0 = (w0 / z0) / invz; q1 = (w1 / z1) / invz; q2 = (w2 / z2) / invz
                            nx = q0 * pn[0, 0] + q1 * pn[i1, 0] + q2 * pn[i2, 0]
                            ny = q0 * pn[0, 1] + q1 * pn[i1, 1] + q2 * pn[i2, 1]
                            nz = q0 * pn[0, 2] + q1 * pn[i1, 2] + q2 * pn[i2, 2]
                            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                            if nl < 1e-12:
                                nl = 1.0
                            nx /= nl; ny /= nl; nz /= nl
                            wx = q0 * pw[0, 0] + q1 * pw[i1, 0] + q2 * pw[i2, 0]
                            wy = q0 * pw[0, 1] + q1 * pw[i1, 1] + q2 * pw[i2, 1]
                            wz = q0 * pw[0, 2] + q1 * pw[i1, 2] + q2 * pw[i2, 2]
                            ux = q0 * pu[0, 0] + q1 * pu[i1, 0] + q2 * pu[i2, 0]
                            uy = q0 * pu[0, 1] + q1 * pu[i1, 1] + q2 * pu[i2, 1]
                            vx = cam[0] - wx; vy = cam[1] - wy; vz = cam[2] - wz
                            vl = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-12
                            vx /= vl; vy /= vl; vz /= vl
                            if side == 1 and (nx * vx + ny * vy + nz * vz) < 0.0:
                                nx = -nx; ny = -ny; nz = -nz
                            zbuf[yy, xx] = z
                            if kind == 4:
                                f = 0.60 + 0.40 * _sstep1(0.45, 1.0, ux)
                                img[yy, xx, 0] *= f; img[yy, xx, 1] *= f; img[yy, xx, 2] *= f
                                continue
                            ar = MA[mi, 0]; ag = MA[mi, 1]; ab = MA[mi, 2]
                            spec_k = MSP[mi]; shin = MSH[mi]
                            if kind == 1:
                                cell = 0.8
                                ix = int(math.floor(wx / cell)); iz = int(math.floor(wz / cell))
                                par = float((ix + iz) & 1)
                                fx = wx / cell - ix; fz = wz / cell - iz
                                bd = fx
                                if 1.0 - fx < bd:
                                    bd = 1.0 - fx
                                if fz < bd:
                                    bd = fz
                                if 1.0 - fz < bd:
                                    bd = 1.0 - fz
                                bd *= cell
                                grout = _sstep1(0.008, 0.034, bd)
                                var = 0.94 + 0.10 * _hash21(float(ix), float(iz))
                                brow = 1
                                if par <= 0.5:
                                    brow = 0
                                br = CONST[brow, 0] * var; bg = CONST[brow, 1] * var; bb = CONST[brow, 2] * var
                                ar = CONST[2, 0] * (1.0 - grout) + br * grout
                                ag = CONST[2, 1] * (1.0 - grout) + bg * grout
                                ab = CONST[2, 2] * (1.0 - grout) + bb * grout
                                d1 = math.sqrt(((wx - 4.85) / 1.25) ** 2 + ((wz - 0.15) / 0.8) ** 2)
                                wv1 = 1.0 - _sstep1(0.55, 1.05, d1)
                                d2 = math.sqrt(((wx + 0.6) / 1.0) ** 2 + ((wz - 1.15) / 0.65) ** 2)
                                wv2 = 1.0 - _sstep1(0.55, 1.05, d2)
                                wet = wv1
                                if wv2 > wet:
                                    wet = wv2
                                ar = ar * (1.0 - 0.18 * wet) + CONST[3, 0] * (0.35 * wet)
                                ag = ag * (1.0 - 0.18 * wet) + CONST[3, 1] * (0.35 * wet)
                                ab = ab * (1.0 - 0.18 * wet) + CONST[3, 2] * (0.35 * wet)
                                spec_k = 0.22 + 0.75 * wet
                                shin = 34.0 + 110.0 * wet
                            elif kind == 2:
                                if abs(nz) >= abs(nx):
                                    uu = wx
                                else:
                                    uu = wz
                                vv = wy
                                roof = 0.0
                                if abs(ny) > 0.7:
                                    roof = 1.0
                                iu = int(math.floor(uu / 1.15)); iv = int(math.floor(vv / 1.7))
                                fu = uu / 1.15 - iu; fv = vv / 1.7 - iv
                                win = 0.0
                                if fu > 0.32 and fu < 0.68 and fv > 0.30 and fv < 0.72:
                                    win = 1.0
                                hh = _hash21(float(iu), float(iv) * 1.37)
                                lit = 0.0
                                if hh > 0.80 and win > 0.0:
                                    lit = 1.0
                                ar = MA[mi, 0] * (1.0 - win * 0.55) + CONST[4, 0] * (win * 0.55) + CONST[5, 0] * (lit * 0.85)
                                ag = MA[mi, 1] * (1.0 - win * 0.55) + CONST[4, 1] * (win * 0.55) + CONST[5, 1] * (lit * 0.85)
                                ab = MA[mi, 2] * (1.0 - win * 0.55) + CONST[4, 2] * (win * 0.55) + CONST[5, 2] * (lit * 0.85)
                                if roof > 0.5:
                                    ar *= 0.65; ag *= 0.65; ab *= 0.65
                                spec_k = 0.05
                            elif kind == 3:
                                rr = math.sqrt(ux * ux + uy * uy)
                                gx2 = ux * 8.0; gy2 = uy * 8.0
                                ix = int(math.floor(gx2)); iy = int(math.floor(gy2))
                                dd = math.sqrt((gx2 - ix - 0.5) ** 2 + (gy2 - iy - 0.5) ** 2)
                                seedm = (1.0 - _sstep1(0.26, 0.44, dd)) * (1.0 - _sstep1(0.88, 1.0, rr))
                                seedm *= 0.55 + 0.45 * _hash21(float(ix) * 3.1, float(iy) * 1.7)
                                ar = MA[mi, 0] * (1.0 - seedm) + CONST[6, 0] * seedm
                                ag = MA[mi, 1] * (1.0 - seedm) + CONST[6, 1] * seedm
                                ab = MA[mi, 2] * (1.0 - seedm) + CONST[6, 2] * seedm
                                edge = 1.0 - 0.25 * _sstep1(0.6, 1.0, rr)
                                ar *= edge; ag *= edge; ab *= edge
                            diff = nx * sun[0] + ny * sun[1] + nz * sun[2]
                            if diff < 0.0:
                                diff = 0.0
                            elif diff > 1.0:
                                diff = 1.0
                            tt = ny * 0.5 + 0.5
                            hr = hemignd[0] * (1.0 - tt) + hemisky[0] * tt
                            hg = hemignd[1] * (1.0 - tt) + hemisky[1] * tt
                            hb = hemignd[2] * (1.0 - tt) + hemisky[2] * tt
                            hx2 = sun[0] + vx; hy2 = sun[1] + vy; hz2 = sun[2] + vz
                            hl = math.sqrt(hx2 * hx2 + hy2 * hy2 + hz2 * hz2) + 1e-12
                            hx2 /= hl; hy2 /= hl; hz2 /= hl
                            ndh = nx * hx2 + ny * hy2 + nz * hz2
                            if ndh < 0.0:
                                ndh = 0.0
                            elif ndh > 1.0:
                                ndh = 1.0
                            sp = (ndh ** shin) * spec_k * (0.30 + 0.70 * diff)
                            cr_ = ar * (hr * 0.85 + suncol[0] * diff) + suncol[0] * sp + MEM[mi, 0]
                            cg_ = ag * (hg * 0.85 + suncol[1] * diff) + suncol[1] * sp + MEM[mi, 1]
                            cb_ = ab * (hb * 0.85 + suncol[2] * diff) + suncol[2] * sp + MEM[mi, 2]
                            ff = 1.0 - math.exp(-((z * fogd) ** 2))
                            img[yy, xx, 0] = cr_ * (1.0 - ff) + fogcol[0] * ff
                            img[yy, xx, 1] = cg_ * (1.0 - ff) + fogcol[1] * ff
                            img[yy, xx, 2] = cb_ * (1.0 - ff) + fogcol[2] * ff


def rasterize(W, H, cam, rgt, up, fwd, fpx, geom):
    if not _HAVE_NUMBA or os.environ.get('RASTER_PURE'):
        return rasterize_py(W, H, cam, rgt, up, fwd, fpx, geom)
    V, N, F, M, UV = geom['V'], geom['N'], geom['F'], geom['M'], geom['UV']
    img = sky_image(W, H, cam, rgt, up, fwd, fpx, SUN_DIR)
    zbuf = np.full((H, W), np.inf, dtype=np.float64)
    rel = V - cam
    CX = rel @ rgt; CY = rel @ up; CZ = rel @ fwd
    MA, MSP, MSH, MEM, MK, MS = _mat_arrays()
    _rast_kernel(
        img, zbuf,
        np.ascontiguousarray(CX, dtype=np.float64),
        np.ascontiguousarray(CY, dtype=np.float64),
        np.ascontiguousarray(CZ, dtype=np.float64),
        np.ascontiguousarray(V, dtype=np.float64),
        np.ascontiguousarray(N, dtype=np.float64),
        np.ascontiguousarray(UV, dtype=np.float64),
        np.ascontiguousarray(F, dtype=np.int64),
        np.ascontiguousarray(M, dtype=np.int64),
        MA, MSP, MSH, MEM, MK, MS, _SHADE_CONST,
        np.ascontiguousarray(cam, dtype=np.float64),
        SUN_DIR, SUN_COL, HEMI_SKY, HEMI_GND, FOG_COL, float(FOG_DENSITY),
        int(W), int(H), float(fpx))
    return img


def rasterize_py(W, H, cam, rgt, up, fwd, fpx, geom):
    V, N, F, M, UV = geom['V'], geom['N'], geom['F'], geom['M'], geom['UV']
    img = sky_image(W, H, cam, rgt, up, fwd, fpx, SUN_DIR)
    zbuf = np.full((H, W), np.inf, dtype=np.float64)
    rel = V - cam
    CX = rel @ rgt; CY = rel @ up; CZ = rel @ fwd
    is_shadow = np.array([MAT_LIST[m]['kind'] == 'shadow' for m in M])
    order = np.concatenate([np.nonzero(~is_shadow)[0], np.nonzero(is_shadow)[0]])
    for fi in order:
        i0, i1, i2 = F[fi]
        matd = MAT_LIST[M[fi]]
        poly = [(np.array([CX[i], CY[i], CZ[i]]), N[i], V[i], UV[i]) for i in (i0, i1, i2)]
        if not (poly[0][0][2] >= 0.35 and poly[1][0][2] >= 0.35 and poly[2][0][2] >= 0.35):
            poly = _clip_near(poly)
            if len(poly) < 3:
                continue
        # fan triangulation
        for k in range(1, len(poly) - 1):
            tri = (poly[0], poly[k], poly[k + 1])
            p = [np.asarray(t[0], dtype=np.float64) for t in tri]
            # facing test (cam space): geometric normal vs view
            fn = np.cross(np.array(p[1])-np.array(p[0]), np.array(p[2])-np.array(p[0]))
            cent = (p[0] + p[1] + p[2]) / 3.0
            facing = float(np.dot(fn, -cent))
            if matd['side'] == 0 and facing <= 0:
                continue
            zs = [pp[2] for pp in p]
            if min(zs) < 0.35:
                continue
            sxs = [W / 2 + fpx * pp[0] / pp[2] for pp in p]
            sys_ = [H / 2 - fpx * pp[1] / pp[2] for pp in p]
            minx = max(0, int(math.floor(min(sxs)))); maxx = min(W - 1, int(math.ceil(max(sxs))))
            miny = max(0, int(math.floor(min(sys_)))); maxy = min(H - 1, int(math.ceil(max(sys_))))
            if maxx < minx or maxy < miny:
                continue
            den = (sys_[1] - sys_[2]) * (sxs[0] - sxs[2]) + (sxs[2] - sxs[1]) * (sys_[0] - sys_[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(minx, maxx + 1, dtype=np.float64),
                                  np.arange(miny, maxy + 1, dtype=np.float64))
            w0 = ((sys_[1] - sys_[2]) * (gx - sxs[2]) + (sxs[2] - sxs[1]) * (gy - sys_[2])) / den
            w1 = ((sys_[2] - sys_[0]) * (gx - sxs[2]) + (sxs[0] - sxs[2]) * (gy - sys_[2])) / den
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not inside.any():
                continue
            invz = w0 / zs[0] + w1 / zs[1] + w2 / zs[2]
            invz = np.maximum(invz, 1e-9)
            z = 1.0 / invz
            subz = zbuf[miny:maxy + 1, minx:maxx + 1]
            hit = inside & (z < subz) & (z > 0.3)
            if not hit.any():
                continue
            a0 = (w0 / zs[0]) / invz; a1 = (w1 / zs[1]) / invz; a2 = (w2 / zs[2]) / invz
            Ns = [t[1] for t in tri]; Ws = [t[2] for t in tri]; Us = [t[3] for t in tri]
            Np = np.stack([(a0 * Ns[0][c] + a1 * Ns[1][c] + a2 * Ns[2][c]) for c in range(3)], axis=-1)
            Wp = np.stack([(a0 * Ws[0][c] + a1 * Ws[1][c] + a2 * Ws[2][c]) for c in range(3)], axis=-1)
            UVp = np.stack([(a0 * Us[0][c] + a1 * Us[1][c] + a2 * Us[2][c]) for c in range(2)], axis=-1)
            Nh = Np[hit]; Wh = Wp[hit]; Uh = UVp[hit]; zh = z[hit]
            nl = np.linalg.norm(Nh, axis=1); nl[nl < 1e-12] = 1.0
            Nh = Nh / nl[:, None]
            Vd = cam[None, :] - Wh
            Vd = Vd / (np.linalg.norm(Vd, axis=1, keepdims=True) + 1e-12)
            if matd['side'] == 1:
                flip = np.sum(Nh * Vd, axis=1) < 0
                Nh[flip] *= -1
            col, mulf = shade_pixels(matd, Nh, Wh, Uh, Vd, zh)
            region = img[miny:maxy + 1, minx:maxx + 1]
            if mulf is not None:
                region[hit] = region[hit] * mulf[:, None]
            else:
                region[hit] = col
            subz[hit] = zh
    return img


# ---------------------------------------------------------------- environment
def _pot_profile(scale=1.0):
    prof = [(0.02, 0.0), (0.62, 0.0), (0.72, 0.06), (0.80, 0.55), (0.88, 0.78),
            (0.94, 0.86), (0.95, 1.0), (0.88, 1.0), (0.84, 0.86)]
    return [(r * 0.30 * scale, y * 0.34 * scale) for (r, y) in prof]


def _plant_cluster(G_, cx, cy, cz, scale, seed, shrub=False):
    rng = np.random.default_rng(seed)
    if shrub:
        for k in range(3):
            ellipsoid(G_, (cx + rng.uniform(-0.08, 0.08) * scale, cy + (0.16 + 0.05 * k) * scale,
                           cz + rng.uniform(-0.08, 0.08) * scale),
                      ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.17 * scale, 0.15 * scale, 0.17 * scale),
                      'leaf_d' if k % 2 else 'leaf', seg_u=12, seg_v=9, noise=0.16, seed=seed + k)
    else:
        for k in range(7):
            ang = rng.uniform(0, 6.28)
            tilt = rng.uniform(0.35, 0.95)
            ln = rng.uniform(0.22, 0.38) * scale
            d = np.array([math.sin(ang) * math.sin(tilt), math.cos(tilt), math.cos(ang) * math.sin(tilt)])
            c = np.array([cx, cy, cz]) + d * ln * 0.45
            ax = d
            ay = np.cross(d, np.array([0.0, 1.0, 0.0]))
            if np.linalg.norm(ay) < 0.1:
                ay = np.cross(d, np.array([1.0, 0.0, 0.0]))
            ay /= (np.linalg.norm(ay) + 1e-12)
            az = np.cross(ax, ay)
            ellipsoid(G_, tuple(c), (tuple(ax), tuple(ay), tuple(az)),
                      (0.035 * scale, ln * 0.55, 0.075 * scale),
                      'leaf_l' if k % 3 == 0 else ('leaf' if k % 2 else 'leaf_d'),
                      seg_u=10, seg_v=7)


def build_static_env():
    G_ = G()
    # far ground + roof floor
    box(G_, (0, -0.06, -40), (190, 0.08, 90), 'ground_far')
    floor_verts = [(-26, -0.02, -40), (26, -0.02, -40), (26, -0.02, 9), (-26, -0.02, 9)]
    fn = np.array([0.0, 1.0, 0.0])
    G_.add(np.array(floor_verts, float), np.tile(fn, (4, 1)),
           np.array([(0, 2, 1), (0, 3, 2)]), 'floor')
    # puddle discs
    for (cx, cz, rx, rz) in ((4.85, 0.15, 0.95, 0.55), (-0.6, 1.15, 0.7, 0.42)):
        seg = 36
        V = [(cx, 0.006, cz)]
        for i in range(seg):
            th = 2 * math.pi * i / seg
            V.append((cx + math.cos(th) * rx, 0.006, cz + math.sin(th) * rz))
        F = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
        G_.add(np.array(V, float), np.tile(fn, (len(V), 1)), np.array(F), 'puddle')
    # far parapet + railing
    box(G_, (0.85, 0.275, -3.12), (16.6, 0.55, 0.24), 'brick')
    box(G_, (0.85, 0.60, -3.12), (16.7, 0.10, 0.34), 'coping')
    for x in np.arange(-7.2, 8.7, 0.95):
        capsule(G_, (x, 0.62, -3.08), (x, 1.16, -3.08), 0.022, 0.022, 'rail', seg=8, cap=2)
    tube_path(G_, [(-7.4, 1.18, -3.08), (8.8, 1.18, -3.08)], [0.032, 0.032], 'rail', seg=8)
    tube_path(G_, [(-7.4, 0.92, -3.08), (8.8, 0.92, -3.08)], [0.022, 0.022], 'rail', seg=8)
    # end wall + rail (x=8.55)
    box(G_, (8.55, 0.28, -1.6), (0.36, 0.56, 3.4), 'brick')
    box(G_, (8.55, 0.60, -1.6), (0.46, 0.09, 3.4), 'coping')
    for z in np.arange(-3.1, 0.15, 0.85):
        capsule(G_, (8.55, 0.62, z), (8.55, 1.16, z), 0.022, 0.022, 'rail', seg=8, cap=2)
    tube_path(G_, [(8.55, 1.18, -3.2), (8.55, 1.18, 0.15)], [0.032, 0.032], 'rail', seg=8)
    # left end low wall
    box(G_, (-7.3, 0.28, 0.1), (0.36, 0.56, 6.9), 'brick')
    box(G_, (-7.3, 0.60, 0.1), (0.46, 0.09, 7.0), 'coping')
    # greenhouse
    box(G_, (-3.8, 0.575, -2.07), (5.2, 1.15, 1.85), 'brick')
    box(G_, (-3.8, 1.63, -2.07), (5.14, 1.02, 1.79), 'glass')
    box(G_, (-3.8, 2.36, -2.07), (5.3, 0.10, 0.16), 'wood_d')
    for sgn in (1, -1):
        ang = math.radians(26 * sgn)
        ax = np.array([1.0, 0, 0]); ay = np.array([0, math.cos(ang), math.sin(ang)]); az = np.array([0, -math.sin(ang), math.cos(ang)])
        box(G_, (-3.8, 2.18, -2.07 + sgn * 0.47), (5.3, 0.05, 1.08), 'glass', axes=(ax, ay, az))
    for gx in (-6.35, -3.8, -1.25):
        box(G_, (gx, 1.63, -1.16), (0.07, 1.06, 0.07), 'wood_d')
        box(G_, (gx, 1.63, -2.98), (0.07, 1.06, 0.07), 'wood_d')
    # pergola
    for px in (1.15, 3.85):
        for pz in (-1.15, 2.05):
            box(G_, (px, 1.31, pz), (0.10, 2.62, 0.10), 'wood')
    for pz in (-1.15, 2.05):
        box(G_, (2.5, 2.66, pz), (3.35, 0.11, 0.10), 'wood')
    for px in (1.15, 3.85):
        box(G_, (px, 2.66, 0.45), (0.10, 0.11, 3.5), 'wood')
    for i in range(6):
        box(G_, (1.35 + i * 0.46, 2.76, 0.45), (0.055, 0.05, 3.62), 'wood_d')
    # bench + book + seed tray
    bx, bz = -2.55, -1.15
    box(G_, (bx, 0.45, bz), (1.7, 0.05, 0.55), 'wood')
    for dx in (-0.75, 0.75):
        for dz in (-0.22, 0.22):
            box(G_, (bx + dx, 0.225, bz + dz), (0.09, 0.45, 0.09), 'wood_d')
    for i, yy in enumerate((0.72, 0.88, 1.04)):
        box(G_, (bx, yy, bz - 0.30 - i * 0.012), (1.7, 0.10, 0.04), 'wood')
    box(G_, (bx - 0.3, 0.51, bz + 0.05), (0.26, 0.04, 0.19), 'book', yaw_deg=18)
    box(G_, (bx + 0.42, 0.52, bz - 0.05), (0.55, 0.09, 0.36), 'soil')
    for i in range(6):
        cone(G_, (bx + 0.24 + i * 0.07, 0.56, bz - 0.05 + (0.07 if i % 2 else -0.07)),
             (bx + 0.24 + i * 0.07, 0.66, bz - 0.05 + (0.07 if i % 2 else -0.07)), 0.022, 'leaf_l', seg=8)
    # watering can
    cx, cz = -3.35, -0.35
    lathe(G_, [(0.0012, 0.0), (0.13, 0.0), (0.155, 0.06), (0.155, 0.17), (0.12, 0.22), (0.095, 0.23)],
          'metal', seg=20, t=(cx, 0, cz), cap_start=True)
    disc_fan(G_, (cx, 0.232, cz), (0, 1, 0), 0.085, 'soil', seg=16)
    tube_path(G_, [(cx + 0.10, 0.05, cz + 0.05), (cx + 0.30, 0.17, cz + 0.15), (cx + 0.38, 0.23, cz + 0.19)],
              [0.028, 0.022, 0.02], 'metal', seg=8)
    cone(G_, (cx + 0.38, 0.23, cz + 0.19), (cx + 0.44, 0.26, cz + 0.22), 0.045, 'metal', seg=10)
    torus(G_, (cx - 0.13, 0.14, cz), (0, 0, 1), 0.11, 0.014, 'metal', arc_deg=200, seg=16, seg_t=8)
    # trellis
    tx, tz = 5.6, -2.78
    for dx in (-0.7, 0.7):
        box(G_, (tx + dx, 0.85, tz), (0.05, 1.7, 0.05), 'wood_d')
    box(G_, (tx, 1.70, tz), (1.45, 0.05, 0.05), 'wood_d')
    box(G_, (tx, 0.06, tz), (1.45, 0.05, 0.05), 'wood_d')
    for i in range(7):
        box(G_, (tx - 0.6 + i * 0.2, 0.88, tz), (0.028, 1.66, 0.028), 'wood')
    for i in range(6):
        box(G_, (tx, 0.24 + i * 0.27, tz), (1.4, 0.028, 0.028), 'wood')
    for k in range(6):
        ellipsoid(G_, (tx - 0.55 + k * 0.22, 0.5 + 0.18 * ((k * 7) % 5), tz + 0.05),
                  ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.10, 0.06, 0.05),
                  'leaf' if k % 2 else 'leaf_d', seg_u=10, seg_v=7, noise=0.12, seed=k + 2)
    # pots from layout spots
    spots = [(-3.4, 1.5, 1.15), (-1.9, 1.65, 0.9), (-0.4, 1.5, 1.25), (1.1, 1.65, 0.95),
             (3.9, -1.7, 1.15), (5.8, -1.8, 0.95), (7.6, -1.7, 1.1), (5.9, 0.38, 0.72), (-4.6, -0.6, 1.0)]
    for si, (px, pz, sc) in enumerate(spots):
        lathe(G_, _pot_profile(sc), 'terra', seg=22, t=(px, 0, pz), cap_start=True)
        disc_fan(G_, (px, 0.335 * sc, pz), (0, 1, 0), 0.26 * sc, 'soil', seg=20)
        _plant_cluster(G_, px, 0.34 * sc, pz, sc, seed=10 + si * 7, shrub=(si % 3 == 1))
    # sunflower pot + stem (head dynamic)
    sx, sz = 7.7, 0.35
    lathe(G_, [(0.02, 0), (0.20, 0), (0.24, 0.02), (0.27, 0.28), (0.305, 0.36), (0.32, 0.42), (0.30, 0.46), (0.265, 0.46)],
          'terra', seg=26, t=(sx, 0, sz), cap_start=True)
    disc_fan(G_, (sx, 0.44, sz), (0, 1, 0), 0.27, 'soil', seg=24)
    tube_path(G_, [(sx, 0.40, sz), (sx + 0.02, 0.95, sz - 0.01), (sx + 0.09, 1.45, sz - 0.005), (sx + 0.15, 1.94, sz)],
              [0.030, 0.026, 0.022, 0.019], 'stem', seg=10)
    for (tt, side, ln) in ((0.30, -1, 0.30), (0.55, 1, 0.36), (0.78, -1, 0.28)):
        base = np.array([sx + 0.02 + 0.13 * tt, 0.40 + 1.54 * tt, sz])
        d = np.array([side * 0.82, 0.58, 0.15 * side]); d /= np.linalg.norm(d)
        c = base + d * ln * 0.32
        ay = np.cross(d, np.array([0.0, 0.0, 1.0])); ay /= (np.linalg.norm(ay) + 1e-12)
        az = np.cross(d, ay)
        ellipsoid(G_, tuple(c), (tuple(d), tuple(ay), tuple(az)), (ln * 0.5, 0.014, ln * 0.13),
                  'leaf' if side > 0 else 'leaf_d', seg_u=12, seg_v=8)
    # string lights (two pergola spans + one to greenhouse)
    def _span(p0, p1, sag, seed):
        p0 = np.array(p0, float); p1 = np.array(p1, float)
        pts = []
        for i in range(17):
            t = i / 16
            pts.append(tuple(p0 * (1 - t) + p1 * t + np.array([0, -math.sin(t * math.pi) * sag, 0])))
        tube_path(G_, pts, 0.008, 'wire', seg=6)
        L = np.linalg.norm(p1 - p0)
        nb = max(3, int(L / 0.45))
        for k in range(nb):
            t = (k + 0.5) / nb
            p = p0 * (1 - t) + p1 * t + np.array([0, -math.sin(t * math.pi) * sag - 0.045, 0])
            ellipsoid(G_, tuple(p), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.030, 0.038, 0.030), 'bulb', seg_u=10, seg_v=8)
    _span((0.95, 2.56, 2.05), (4.05, 2.56, 2.05), 0.34, 1)
    _span((0.95, 2.56, -1.15), (4.05, 2.56, -1.15), 0.30, 2)
    _span((-1.2, 2.30, -1.15), (1.15, 2.56, -1.15), 0.22, 3)
    # city layers
    rng = np.random.default_rng(5)
    x = -78.0
    while x < 80:
        w = rng.uniform(7, 14); h = rng.uniform(6, 13); z = rng.uniform(-64, -52)
        box(G_, (x + w / 2, h / 2 - 0.5, z), (w, h, 6), 'city_far')
        x += w + rng.uniform(1.5, 5)
    rng = np.random.default_rng(11)
    x = -62.0
    while x < 64:
        w = rng.uniform(5, 9); h = rng.uniform(3.5, 8); z = rng.uniform(-47, -40)
        box(G_, (x + w / 2, h / 2 - 0.5, z), (w, h, 5), 'city_near')
        x += w + rng.uniform(1.0, 4)
    for (wx_, wz_) in ((20, -16), (26, -11), (-24, -13)):
        box(G_, (wx_, 2.2, wz_), (7, 5.4, 6), 'city_near')
    # water towers silhouettes
    for (wx_, wz_) in ((-19, -54), (25, -51)):
        for dx in (-1.4, 1.4):
            for dz in (-1.4, 1.4):
                box(G_, (wx_ + dx, 4.5, wz_ + dz), (0.35, 9, 0.35), 'city_dark')
        lathe(G_, [(0.01, 8.6), (2.3, 8.6), (2.5, 9.4), (2.5, 12.2), (2.2, 12.6)], 'city_dark', seg=14, t=(wx_, 0, wz_))
        cone(G_, (wx_, 12.5, wz_), (wx_, 14.6, wz_), 2.7, 'city_dark', seg=14)
    # clouds
    rng = np.random.default_rng(23)
    for ci in range(6):
        cx = rng.uniform(-55, 55); cy = rng.uniform(15, 25); cz = rng.uniform(-68, -48)
        s = rng.uniform(2.2, 4.2)
        for k in range(5):
            ellipsoid(G_, (cx + rng.uniform(-1, 1) * s * 1.5, cy + rng.uniform(-0.1, 0.45), cz + rng.uniform(-1, 1)),
                      ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (s * rng.uniform(0.8, 1.25), s * rng.uniform(0.42, 0.58), s * 0.55),
                      'cloud', seg_u=12, seg_v=8)
    return G_.arrays()


_STATIC = None


def static_env():
    global _STATIC
    if _STATIC is None:
        _STATIC = build_static_env()
    return _STATIC


# ---------------------------------------------------------------- character
def _head_surface(hf, theta, phi):
    """Point + normal + tangents on head ellipsoid (local angles)."""
    rx, ry, rz = 0.104, 0.135, 0.093
    ct, st = math.cos(theta), math.sin(theta)
    cp, sp = math.cos(phi), math.sin(phi)
    d = np.array([st * cp, sp, ct * cp])
    p_local = np.array([d[0] * rx, d[1] * ry + 0.010, d[2] * rz])
    n_local = np.array([d[0] / rx, d[1] / ry, d[2] / rz])
    n_local = n_local / (np.linalg.norm(n_local) + 1e-12)
    # world via hf axes
    def W(v):
        return hf.ax[0] * v[0] + hf.ay[0] * v[1] + hf.az[0] * v[2], \
               hf.ax[1] * v[0] + hf.ay[1] * v[1] + hf.az[1] * v[2], \
               hf.ax[2] * v[0] + hf.ay[2] * v[1] + hf.az[2] * v[2]
    # note: hf.pt uses o + ax*x+ay*y+az*z; W above mirrors with tuple unpack fix below
    def Wv(v):
        return np.array([hf.ax[i] * v[0] + hf.ay[i] * v[1] + hf.az[i] * v[2] for i in range(3)])
    P = np.array(hf.pt(tuple(p_local)))
    Nw = Wv(n_local)
    t_theta_local = np.array([ct * cp, 0.0, -st * cp])
    t_phi_local = np.array([-st * sp, cp, -ct * sp])
    return P, Nw, Wv(t_theta_local), Wv(t_phi_local)


def _sphere_cap(G_, center, axes, radii, matname, phi_max=2.2, seg_u=16, seg_v=7, rot=0.0):
    """Ellipsoid patch around +az(out) axis, optionally rotated about ax by rot (rad)."""
    ax, ay, az = [np.asarray(a, float) for a in axes]
    # rotate ay/az about ax by rot
    ay2 = ay * math.cos(rot) + az * math.sin(rot)
    az2 = -ay * math.sin(rot) + az * math.cos(rot)
    def fn(u, v):
        phi = phi_max * v
        th = -2 * math.pi * u
        p = (ax * (radii[0] * math.sin(phi) * math.cos(th)) +
             ay2 * (radii[1] * math.sin(phi) * math.sin(th)) +
             az2 * (radii[2] * math.cos(phi)))
        return tuple(np.asarray(center) + p)
    patch(G_, fn, seg_u, seg_v, matname, wrap_u=True)
    return ay2, az2


def build_character(G_, pose, rig):
    JW = rig['joints_world']
    Jl = rig['joints_local']
    fr = rig['frame']
    hf = rig['head_frame']
    tp = pose.get('torso_pitch', 0); tr = pose.get('torso_roll', 0)

    def BW(p_local):
        return np.array(fr.pt(CH.bend_torso(p_local, tp, tr)))

    def BP(p_local):
        return np.array(fr.pt(p_local))

    # ---- torso lathe (shirt) + overalls shell + bib
    def torso_grid(y0, y1, nrows, seg, matname, grow=0.0, a0=0.0, a1=2 * math.pi, wrap=True):
        def fn(u, v):
            y = y0 + (y1 - y0) * v
            rx, rz = CH._radius_at(CH.TORSO_RINGS, y)
            a = a0 + (a1 - a0) * u
            p = (math.sin(a) * (rx + grow), y, math.cos(a) * (rz + grow))
            return tuple(BW(p))
        patch(G_, fn, seg, nrows, matname, wrap_u=wrap)
    torso_grid(-0.09, 0.565, 16, 28, 'cream')
    torso_grid(-0.09, 0.30, 9, 28, 'sage', grow=0.007)
    torso_grid(0.16, 0.475, 8, 12, 'sage', grow=0.011, a0=-0.60, a1=0.60, wrap=False)
    # collar
    neck_top = BW((0, 0.545, 0.005))
    neck_bot = BW((0, 0.40, 0.005))
    axis = neck_top - neck_bot; axis /= (np.linalg.norm(axis) + 1e-12)
    torus(G_, tuple(BW((0, 0.525, 0.005))), tuple(axis), 0.060, 0.017, 'cream_sh', seg=20, seg_t=9)
    # neck
    capsule(G_, tuple(BW((0, 0.47, 0.0))), tuple(np.array(hf.o) - np.array(hf.ay) * 0.075), 0.037, 0.035, 'skin', seg=14, cap=3)
    # waistband + apron panel in world space
    for (yy0, yy1) in ((0.015, 0.080),):
        def wfn(u, v, yy0=yy0, yy1=yy1):
            y = yy0 + (yy1 - yy0) * v
            rx, rz = CH._radius_at(CH.TORSO_RINGS, y)
            a = 2 * math.pi * u
            return tuple(BW((math.sin(a) * (rx + 0.010), y, math.cos(a) * (rz + 0.010))))
        patch(G_, wfn, 28, 3, 'must', wrap_u=True)
    # apron panel: from waist front along avg thigh dir
    hip_l = np.array(JW['hip_p']); hip_r = np.array(JW['hip_m'])
    knee_l = np.array(JW['knee_p']); knee_r = np.array(JW['knee_m'])
    thigh_dir = (knee_l - hip_l) + (knee_r - hip_r)
    thigh_dir /= (np.linalg.norm(thigh_dir) + 1e-12)
    waist_f = BW((0, 0.055, 0.150))
    side_v = np.cross(np.array([0.0, 1.0, 0.0]), thigh_dir)
    if np.linalg.norm(side_v) < 0.05:
        side_v = np.array([1.0, 0, 0])
    side_v /= (np.linalg.norm(side_v) + 1e-12)
    billow = 0.5 + 0.5 * math.sin(pose.get('apron_sway', 0) * 22.0)
    down_bent = BW((0, -1, 0)) - BW((0, 0, 0))
    down_bent = down_bent / (np.linalg.norm(down_bent) + 1e-12)
    panel_dir = down_bent * 0.78 + thigh_dir * 0.42
    panel_dir = panel_dir / (np.linalg.norm(panel_dir) + 1e-12)
    def ap_fn(u, v):
        a = -0.52 + 1.04 * u
        rx, rz = CH._radius_at(CH.TORSO_RINGS, 0.055)
        top = BW((math.sin(a) * (rx + 0.012), 0.055, math.cos(a) * (rz + 0.012)))
        p = top + panel_dir * (v * 0.35) + np.array(fr.az) * (0.006 + 0.030 * v * v * billow + 0.018 * math.sin(v * math.pi))
        return tuple(p)
    patch(G_, ap_fn, 10, 8, 'must_ds', wrap_u=False)
    # pocket + packet
    pk_c = ap_fn(0.5, 0.55)
    pkb = (tuple(side_v), tuple(thigh_dir), tuple(np.cross(side_v, thigh_dir)))
    ellipsoid(G_, pk_c, pkb, (0.055, 0.060, 0.012), 'must_sh', seg_u=12, seg_v=9)
    pkt_c = np.array(ap_fn(0.72, 0.42))
    ellipsoid(G_, tuple(pkt_c), pkb, (0.026, 0.036, 0.008), 'cream', seg_u=10, seg_v=8)
    for sgn in (1, -1):
        sp = pkt_c + thigh_dir * (-0.035) + side_v * (0.012 * sgn)
        ellipsoid(G_, tuple(sp), pkb, (0.012, 0.010, 0.006), 'leaf_l', seg_u=8, seg_v=6)
    # ribbon knot + tails at back waist
    knot = BW((0, 0.05, -0.165))
    ellipsoid(G_, tuple(knot), (tuple(fr.ax), tuple(fr.ay), tuple(fr.az)), (0.026, 0.020, 0.016), 'must', seg_u=12, seg_v=9)
    sway = pose.get('apron_sway', 0)
    for ti, sgn in enumerate((1, -1)):
        off = 0.030 * math.sin(sway * 18 + ti * 1.7)
        pts = [tuple(BW((sgn * 0.018, 0.05, -0.170))),
               tuple(BW((sgn * 0.055 + off * 0.4, -0.045, -0.180))),
               tuple(BW((sgn * 0.078 + off, -0.105, -0.172)))]
        tube_path(G_, pts, [0.013, 0.011, 0.006], 'must', seg=8)

    # ---- legs + boots
    for side, sname, far in ((1, 'p', False), (-1, 'm', True)):
        hip = np.array(JW[f'hip_{sname}']); knee = np.array(JW[f'knee_{sname}']); ankle = np.array(JW[f'ankle_{sname}'])
        toe = np.array(JW.get(f'toe_{sname}', ankle + np.array(fr.az) * 0.1))
        pants = 'sage_sh' if far else 'sage'
        capsule(G_, tuple(hip), tuple(knee), 0.066, 0.054, pants, seg=16, cap=4)
        capsule(G_, tuple(knee), tuple(ankle), 0.050, 0.041, pants, seg=14, cap=4)
        bootm = 'coral_sh' if far else 'coral'
        shin_dir = (ankle - knee); shin_dir /= (np.linalg.norm(shin_dir) + 1e-12)
        shaft_top = ankle - shin_dir * 0.135
        capsule(G_, tuple(ankle - shin_dir * 0.015), tuple(shaft_top), 0.054, 0.058, bootm, seg=14, cap=3)
        torus(G_, tuple(shaft_top + shin_dir * 0.012), tuple(-shin_dir), 0.056, 0.015, 'cream_sh', seg=16, seg_t=8)
        td = toe - ankle
        td[1] = 0
        if np.linalg.norm(td) < 0.02:
            td = np.array(fr.az); td[1] = 0
        td = td / (np.linalg.norm(td) + 1e-12)
        rgt = np.cross(np.array([0.0, 1.0, 0.0]), td); rgt /= (np.linalg.norm(rgt) + 1e-12)
        up2 = np.cross(td, rgt)
        fc = ankle + td * 0.055 + np.array([0.0, -0.042, 0.0])
        ellipsoid(G_, tuple(fc), (tuple(rgt), tuple(up2), tuple(td)), (0.041, 0.035, 0.088), bootm, seg_u=14, seg_v=10)
        sole_c = ankle + td * 0.052 + np.array([0.0, -0.075, 0.0])
        yaw = math.degrees(math.atan2(td[0], td[2]))
        box(G_, tuple(sole_c), (0.084, 0.018, 0.185), 'sole', yaw_deg=yaw)

    # ---- arms + hands
    for side, sname, far in ((1, 'p', False), (-1, 'm', True)):
        sh = np.array(JW[f'shoulder_{sname}']); el = np.array(JW[f'elbow_{sname}']); wr = np.array(JW[f'wrist_{sname}'])
        sleeve_m = 'cream_sh' if far else 'cream'
        skin_m = 'skin_sh' if far else 'skin'
        mid1 = sh + (el - sh) * 0.54
        capsule(G_, tuple(sh), tuple(mid1), 0.058, 0.050, sleeve_m, seg=14, cap=4)
        arm_dir = el - sh; arm_dir /= (np.linalg.norm(arm_dir) + 1e-12)
        torus(G_, tuple(mid1), tuple(arm_dir), 0.050, 0.012, 'cream_sh' if not far else 'cream', seg=16, seg_t=8)
        capsule(G_, tuple(sh + (el - sh) * 0.44), tuple(wr), 0.042, 0.034, skin_m, seg=14, cap=4)
        # hand
        fore = wr - el
        fl = np.linalg.norm(fore)
        fwd = fore / fl if fl > 1e-9 else np.array(fr.az)
        up_ref = np.array(fr.ay)
        right = np.cross(up_ref, fwd)
        if np.linalg.norm(right) < 0.05:
            right = np.array(fr.ax)
        right = right / (np.linalg.norm(right) + 1e-12)
        up2 = np.cross(right, fwd)
        curl = pose['arms'][sname].get('curl', 0.3)
        palm_c = wr + fwd * 0.048
        ellipsoid(G_, tuple(palm_c), (tuple(right), tuple(up2), tuple(fwd)), (0.044, 0.021, 0.054), skin_m, seg_u=14, seg_v=10)
        for i, spread in enumerate((-0.031, -0.011, 0.010, 0.029)):
            base = palm_c + fwd * 0.040 + right * spread
            ln1 = 0.047 * (1 - 0.10 * abs(i - 1.5))
            d1 = fwd + right * spread * 2.0
            d1 /= (np.linalg.norm(d1) + 1e-12)
            midp = base + d1 * ln1
            d2 = fwd * math.cos(curl * 1.25) + up2 * math.sin(curl * 1.25) + right * spread * 1.1
            d2 /= (np.linalg.norm(d2) + 1e-12)
            tip = midp + d2 * ln1 * 0.78
            capsule(G_, tuple(base), tuple(midp), 0.0118, 0.0098, skin_m, seg=8, cap=3)
            capsule(G_, tuple(midp), tuple(tip), 0.0098, 0.0072, skin_m, seg=8, cap=3)
        # thumb
        tb = palm_c + fwd * 0.012 + up2 * 0.016 - right * (0.036 * side)
        td1 = fwd * 0.75 + up2 * 0.55 - right * (0.45 * side)
        td1 /= (np.linalg.norm(td1) + 1e-12)
        tm = tb + td1 * 0.038
        td2 = fwd * math.cos(curl * 0.9) + up2 * math.sin(curl * 0.9) - right * (0.3 * side)
        td2 /= (np.linalg.norm(td2) + 1e-12)
        tt = tm + td2 * 0.032
        capsule(G_, tuple(tb), tuple(tm), 0.013, 0.011, skin_m, seg=8, cap=3)
        capsule(G_, tuple(tm), tuple(tt), 0.011, 0.008, skin_m, seg=8, cap=3)

    # ---- head
    def head_pt(p):
        return np.array(hf.pt(p))
    # head ellipsoid lathe from HEAD_RINGS
    def hfn(u, v):
        y = -0.125 + (0.145 + 0.125) * v
        rx, rz = CH._radius_at(CH.HEAD_RINGS, y)
        a = 2 * math.pi * u
        return tuple(head_pt((math.sin(a) * rx, y, math.cos(a) * rz)))
    patch(G_, hfn, 30, 14, 'skin', wrap_u=True)
    # hair shell with scalloped hairline
    def hair_fn(u, v):
        a = 2 * math.pi * u
        yb = CH._hair_bottom(a)
        y = yb + (0.163 - yb) * v
        rx, rz = CH._radius_at(CH.HAIR_RINGS, clamp(y, -0.205, 0.163))
        back_boost = 1.0 + 0.05 * max(0.0, -math.cos(a))
        return tuple(head_pt((math.sin(a) * rx * back_boost, y, math.cos(a) * rz * back_boost)))
    patch(G_, hair_fn, 36, 9, 'hair', wrap_u=True)
    # puffs + scrunchies
    for sgn, hm in ((1, 'hair'), (-1, 'hair_sh')):
        c = head_pt((sgn * 0.118, 0.115, -0.015))
        ellipsoid(G_, tuple(c), (tuple(hf.ax), tuple(hf.ay), tuple(hf.az)), (0.084, 0.080, 0.082),
                  hm, seg_u=18, seg_v=13, noise=0.10, seed=3 + sgn)
        sc_axis = np.array(hf.ax) * (sgn * 0.60) + np.array(hf.ay) * 0.80
        sc_axis = sc_axis / (np.linalg.norm(sc_axis) + 1e-12)
        sc_c = head_pt((sgn * 0.075, 0.095, -0.008))
        torus(G_, tuple(sc_c), tuple(sc_axis), 0.048, 0.018, 'mint', seg=18, seg_t=9)
    # side locks + ears
    for sgn in (1, -1):
        c = head_pt((sgn * 0.096, -0.040, 0.040))
        ellipsoid(G_, tuple(c), (tuple(hf.ax), tuple(hf.ay), tuple(hf.az)), (0.031, 0.088, 0.020), 'hair', seg_u=12, seg_v=10)
        ec = head_pt((sgn * 0.104, 0.0, -0.005))
        ellipsoid(G_, tuple(ec), (tuple(hf.ax), tuple(hf.ay), tuple(hf.az)), (0.015, 0.029, 0.021), 'skin_sh', seg_u=12, seg_v=9)
    # nose
    np_pt, np_n, _, _ = _head_surface(hf, 0.04, -0.16)
    ellipsoid(G_, tuple(np_pt + np_n * 0.002), (tuple(hf.ax), tuple(hf.ay), tuple(hf.az)), (0.012, 0.016, 0.013), 'skin_sh', seg_u=10, seg_v=8)
    # eyes / lids / brows / mouth / blush
    eye_open = clamp(pose.get('eye_open', 1.0), 0.0, 1.05)
    gx = clamp(pose.get('gaze_x', 0), -1, 1); gy = clamp(pose.get('gaze_y', 0), -1, 1)
    brow_lift = pose.get('brow_lift', 0); brow_ang = pose.get('brow_angle', 0)
    smile = pose.get('smile', 0.3); mopen = pose.get('mouth_open', 0); moshape = pose.get('mouth_o', 0)
    for sgn in (1, -1):
        th_e = sgn * 0.43
        ec, en, et, eu = _head_surface(hf, th_e, 0.05)
        eye_c = ec - en * 0.004
        ellipsoid(G_, tuple(eye_c), (tuple(et), tuple(eu), tuple(en)), (0.027, 0.021, 0.013), 'eye_white', seg_u=16, seg_v=11)
        iris_c = eye_c + en * 0.0095 + et * (gx * 0.0065) + eu * (-gy * 0.0045)
        ellipsoid(G_, tuple(iris_c), (tuple(et), tuple(eu), tuple(en)), (0.0115, 0.0115, 0.008), 'iris', seg_u=14, seg_v=10)
        pup_c = iris_c + en * 0.0068
        ellipsoid(G_, tuple(pup_c), (tuple(et), tuple(eu), tuple(en)), (0.0058, 0.0058, 0.004), 'pupil', seg_u=10, seg_v=8)
        hl_c = iris_c + en * 0.011 + eu * 0.0042 - et * 0.0028
        ellipsoid(G_, tuple(hl_c), (tuple(et), tuple(eu), tuple(en)), (0.0030, 0.0030, 0.0022), 'catch', seg_u=8, seg_v=6)
        # lid shell (rotates down as eye closes) + lash rim
        rot = 0.38 - (1 - min(eye_open, 1.0)) * 1.25
        lid_axes = (et, eu, en)
        ay2, az2 = _sphere_cap(G_, tuple(eye_c - en * 0.001), lid_axes, (0.0305, 0.0245, 0.0165), 'skin',
                               phi_max=1.95, seg_u=16, seg_v=7, rot=rot)
        # lash line along lid rim
        rim_pts = []
        for k in range(9):
            a = -1.15 + 2.3 * k / 8
            phi = 1.95
            p = (eye_c - en * 0.001 +
                 et * (0.0305 * math.sin(phi) * math.cos(a)) +
                 ay2 * (0.0245 * math.sin(phi) * math.sin(a)) +
                 az2 * (0.0165 * math.cos(phi)))
            rim_pts.append(tuple(p))
        tube_path(G_, rim_pts, 0.0028, 'ink', seg=6)
        # brow
        bpts = []
        for (dth, dphi) in ((-0.20, -0.015 - brow_ang * 0.05 * sgn), (0.0, brow_lift * 0.055), (0.21, 0.015 + brow_ang * 0.05 * sgn)):
            bp, bn, _, _ = _head_surface(hf, th_e * 0.98 + dth * (1 if sgn > 0 else 1) * (1 if dth >= 0 else 1) * 1.0, 0.30 + dphi)
            bpts.append(tuple(bp + bn * 0.004))
        # brow points ordered inner->outer along theta sign of eye side
        tube_path(G_, bpts, [0.0028, 0.0044, 0.0024], 'hair', seg=8)
        # blush
        bc, bn, bt, bu = _head_surface(hf, sgn * 0.68, -0.20)
        disc_fan(G_, tuple(bc + bn * 0.0012), tuple(bn), 0.021, 'blush', seg=14)
    # mouth
    mc, mn, mt, mu = _head_surface(hf, 0.0, -0.44)
    if mopen > 0.4:
        s = 0.55 + 0.65 * mopen
        ellipsoid(G_, tuple(mc - mn * 0.002), (tuple(mt), tuple(mu), tuple(mn)), (0.021 * s, 0.016 * s, 0.009), 'mouth_dark', seg_u=14, seg_v=10)
        tc = mc + mn * 0.004 - mu * 0.007 * s
        ellipsoid(G_, tuple(tc), (tuple(mt), tuple(mu), tuple(mn)), (0.013 * s, 0.008 * s, 0.006), 'tongue', seg_u=12, seg_v=8)
        wc = mc + mn * 0.005 + mu * 0.008 * s
        ellipsoid(G_, tuple(wc), (tuple(mt), tuple(mu), tuple(mn)), (0.015 * s, 0.005 * s, 0.005), 'teeth', seg_u=12, seg_v=7)
    elif moshape >= smile:
        s = 0.5 + 0.7 * moshape
        ellipsoid(G_, tuple(mc - mn * 0.002), (tuple(mt), tuple(mu), tuple(mn)), (0.010 * s, 0.014 * s, 0.007), 'mouth_dark', seg_u=12, seg_v=9)
    else:
        pts = []
        wmax = 0.40 * (0.55 + 0.45 * smile)
        for k in range(9):
            tt = -1 + 2 * k / 8
            th = tt * wmax
            phi = -0.49 + 0.115 * tt * tt
            p, n2, _, _ = _head_surface(hf, th, phi)
            pts.append(tuple(p + n2 * 0.0022))
        tube_path(G_, pts, 0.0032, 'mouth_line', seg=7)


# ---------------------------------------------------------------- crane
def build_crane(G_, crane):
    if not crane:
        return
    pos = crane['pos']; S = crane.get('scale', 1.0)
    fr = Frame3D(pos, yaw=crane.get('yaw', 0), pitch=crane.get('pitch', 0), roll=crane.get('roll', 0))
    def L(p):
        return np.array(fr.pt((p[0] * S, p[1] * S, p[2] * S)))
    flap = math.radians(crane.get('flap', 0))
    # body bipyramid (flat facets, paper look)
    C = (0, 0.010, 0.170); TT = (0, 0.055, -0.110); TP = (0, 0.115, -0.235)
    B = (0, -0.065, 0.010); Lf = (-0.055, 0.005, -0.010); Rt = (0.055, 0.005, -0.010)
    TM = (0, 0.045, 0.020)
    def tri(a, b, c):
        return (L(a), L(b), L(c))
    tris = [tri(C, TM, Lf), tri(C, Rt, TM), tri(TM, TT, Lf), tri(TM, Rt, TT),
            tri(C, Lf, B), tri(C, B, Rt), tri(TT, B, Lf), tri(TT, Rt, B),
            tri(TT, Lf, TP), tri(TT, TP, Rt)]
    flat_tris(G_, tris, 'paper')
    # tail fin
    flat_tris(G_, [(L(TT), L(TP), L((0, 0.015, -0.045)))], 'paper_sh')
    # neck + head + beak
    tube_path(G_, [tuple(L((0, 0.030, 0.130))), tuple(L((0, 0.090, 0.170))), tuple(L((0, 0.145, 0.200)))],
              [0.018 * S, 0.014 * S, 0.011 * S], 'paper', seg=8)
    ellipsoid(G_, tuple(L((0, 0.165, 0.215))), (tuple(fr.ax), tuple(fr.ay), tuple(fr.az)),
              (0.016 * S, 0.018 * S, 0.024 * S), 'paper', seg_u=10, seg_v=8)
    tube_path(G_, [tuple(L((0, 0.160, 0.225))), tuple(L((0, 0.148, 0.270))), tuple(L((0, 0.142, 0.318)))],
              [0.0078 * S, 0.005 * S, 0.0012], 'beak', seg=8)
    for sgn in (1, -1):
        ellipsoid(G_, tuple(L((sgn * 0.0135, 0.172, 0.222))), (tuple(fr.ax), tuple(fr.ay), tuple(fr.az)),
                  (0.0035 * S, 0.0035 * S, 0.0035 * S), 'ink', seg_u=8, seg_v=6)
    # wings (flat prisms rotating about forward axis at roots)
    for sgn, mm in ((1, 'paper'), (-1, 'paper_sh')):
        piv = np.array([sgn * 0.015, 0.035, 0.0])
        def rotz(p, ang):
            q = np.array(p) - piv
            c_, s_ = math.cos(ang), math.sin(ang)
            q2 = np.array([q[0] * c_ - q[1] * s_, q[0] * s_ + q[1] * c_, q[2]])
            return tuple(piv + q2)
        ang = flap if sgn > 0 else -flap
        rl = rotz((sgn * 0.010, 0.045, 0.095), ang)
        rt = rotz((sgn * 0.010, 0.015, -0.135), ang)
        tip = rotz((sgn * 0.305, 0.055, -0.030), ang)
        mid = rotz((sgn * 0.165, 0.080, -0.005), ang)
        flat_tris(G_, [(L(rl), L(rt), L(mid)), (L(rl), L(mid), L(tip)), (L(rt), L(tip), L(mid))], mm)
        flat_tris(G_, [(L(rt), L(rl), L(mid)), (L(mid), L(rl), L(tip)), (L(mid), L(tip), L(rt))], mm)


# ---------------------------------------------------------------- dynamics
def _rot_x(v, deg):
    r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    return np.array([v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c])


def _rot_z(v, deg):
    r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])


def build_dynamic(Gd, f, ev):
    pose = ev['pose']; rig = ev['rig']; JW = rig['joints_world']
    # hanging planter (swing + impulse after duck pass ~f238)
    A = np.array([2.5, 2.58, 2.0])
    ax_ang = math.degrees(0.05 * math.sin(f * 0.13))
    if f > 238:
        ax_ang += math.degrees(0.20 * math.exp(-(f - 238) / 22.0) * math.sin((f - 238) * 0.45))
    az_ang = math.degrees(0.035 * math.sin(f * 0.09 + 1.0))
    off = _rot_z(_rot_x(np.array([0.0, -0.62, 0.0]), ax_ang), az_ang)
    pot_c = A + off
    for (dx, dz) in ((0.16, 0), (-0.16, 0), (0, 0.16), (0, -0.16)):
        tube_path(Gd, [tuple(A + np.array([dx * 0.6, 0.03, dz * 0.6])),
                       tuple(pot_c + np.array([dx, 0.10, dz]))], [0.008, 0.008], 'wood_d', seg=6)
    lathe(Gd, _pot_profile(0.62), 'terra', seg=18, t=tuple(pot_c - np.array([0, 0.06, 0])), cap_start=True)
    disc_fan(Gd, tuple(pot_c + np.array([0, 0.135, 0])), (0, 1, 0), 0.16, 'soil', seg=16)
    _plant_cluster(Gd, pot_c[0], pot_c[1] + 0.14, pot_c[2], 0.55, seed=31)
    disc_shadow(Gd, pot_c[0] - 0.30, pot_c[2] - 0.20, 0.30, 0.22, 0.0)
    # sunflower head
    yaw_s, pitch_s, bloom = AN.sunflower_state(f)
    hs = 0.72 + 0.38 * bloom
    HC = np.array([7.85, 1.98, 0.35])
    yr = math.radians(yaw_s); pr = math.radians(pitch_s)
    n = np.array([math.sin(yr) * math.cos(pr), math.sin(pr), math.cos(yr) * math.cos(pr)])
    n /= (np.linalg.norm(n) + 1e-12)
    u, v = _perp_frame(n)
    R = 0.205 * hs
    # sepal cone behind
    tube_path(Gd, [tuple(HC - n * 0.10), tuple(HC - n * 0.03), tuple(HC)], [0.02, 0.13 * hs, 0.16 * hs], 'sepal', seg=14)
    # disc with uv for seed shader
    seg = 26
    V = [tuple(HC + n * 0.018)]
    UV = [(0.0, 0.0)]
    rings = [(0.45, 0.008), (0.75, 0.016), (1.0, 0.004)]
    for (rr, zz) in rings:
        for i in range(seg):
            th = 2 * math.pi * i / seg
            off2 = (u * math.cos(th) + v * math.sin(th)) * (R * rr)
            V.append(tuple(HC + n * (0.018 + zz) + off2))
            UV.append((math.cos(th) * rr, math.sin(th) * rr))
    F = []
    for i in range(seg):
        F.append((0, 1 + i, 1 + (i + 1) % seg))
    base = 1
    for ri in range(len(rings) - 1):
        for i in range(seg):
            i2 = (i + 1) % seg
            a0 = base + ri * seg + i; b0 = base + ri * seg + i2
            c0 = base + (ri + 1) * seg + i2; d0 = base + (ri + 1) * seg + i
            F.append((a0, d0, c0)); F.append((a0, c0, b0))
    V = np.array(V)
    N = smooth_normals(V, np.array(F))
    Gd.add(V, N, np.array(F), 'seed_disc', uvs=np.array(UV))
    # petals
    for i in range(14):
        ang = i / 14 * 2 * math.pi + 0.2
        radial = u * math.cos(ang) + v * math.sin(ang)
        tang = np.cross(n, radial)
        c = HC + radial * (R * 0.98) - n * 0.012
        ellipsoid(Gd, tuple(c), (tuple(radial), tuple(tang), tuple(n)), (0.105 * hs, 0.042 * hs, 0.012),
                  'petal' if i % 2 else 'petal2', seg_u=12, seg_v=8)
    # cranes
    build_crane(Gd, ev['crane'])
    c2 = ev.get('crane2')
    if c2:
        build_crane(Gd, c2)
        disc_shadow(Gd, c2['pos'][0] - 0.06, c2['pos'][2] - 0.04, 0.10, 0.08, 0.0)
    # character shadows + crane shadow
    root = JW['hip_c']
    disc_shadow(Gd, root[0] - 0.16, root[2] - 0.10, 0.40, 0.28, pose.get('yaw', 0))
    cr = ev['crane']
    if cr:
        h = max(0.0, cr['pos'][1])
        disc_shadow(Gd, cr['pos'][0] - 0.79 * h * 0.7, cr['pos'][2] - 0.54 * h * 0.7,
                    0.15 + 0.05 * h, 0.11 + 0.04 * h, cr.get('yaw', 0))
    # splash droplets
    for (pos, r) in AN.splash_particles(f):
        ellipsoid(Gd, pos, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (r * 0.62, r * 0.95, r * 0.62), 'drop', seg_u=7, seg_v=6)
    # ripples
    for ri, (cx, cz, r, alpha) in enumerate(AN.ripple_rings(f)):
        annulus(Gd, (cx, 0.011 + ri * 0.0007, cz), max(0.012, r - 0.016), r + 0.004,
                f'ripple{min(2, ri)}', seg=30)
    # sparkles: catch burst + boops
    if 430 <= f <= 444:
        cpos = np.array(cr['pos']) + np.array([0, 0.05, 0])
        s = 0.10 * max(0.15, 1 - abs(f - 437) / 9)
        star_patch(Gd, cpos, s, f * 0.12)
    if 546 <= f <= 566:
        hf = rig['head_frame']
        bpos = np.array(hf.o) + np.array(hf.az) * 0.17 + np.array(hf.ay) * 0.005
        s = 0.075 * (math.exp(-((f - 550) ** 2) / 18.0) + math.exp(-((f - 560) ** 2) / 18.0)) + 0.012
        star_patch(Gd, bpos, s, -f * 0.15)


def disc_shadow(G_, cx, cz, rx, rz, yaw_deg):
    a = math.radians(yaw_deg)
    e1 = np.array([math.cos(a), 0, -math.sin(a)])
    e2 = np.array([math.sin(a), 0, math.cos(a)])
    c = np.array([cx, 0.004, cz])
    seg = 20
    V = [tuple(c)]
    UV = [(0.0, 0.0)]
    for i in range(seg):
        th = 2 * math.pi * i / seg
        p = c + e1 * (math.cos(th) * rx) + e2 * (math.sin(th) * rz)
        V.append(tuple(p))
        UV.append((1.0, i / seg))
    # mid ring for smoother falloff
    V2 = [V[0]]
    for i in range(seg):
        th = 2 * math.pi * i / seg
        V2.append(tuple(c + (e1 * math.cos(th) * rx + e2 * math.sin(th) * rz) * 0.55))
        UV.append((0.55, i / seg))
    Vall = V2 + V[1:]
    F = []
    for i in range(seg):
        i2 = (i + 1) % seg
        F.append((0, 1 + i, 1 + i2))
        a0 = 1 + i; b0 = 1 + i2; c0 = 1 + seg + i2; d0 = 1 + seg + i
        F.append((a0, d0, c0)); F.append((a0, c0, b0))
    UVa = [UV[0]] + UV[seg + 1:] + UV[1:seg + 1] if False else None
    # rebuild uv aligned: center, ring(0.55), ring(1.0)
    UVall = [(0.0, 0.0)]
    for i in range(seg):
        UVall.append((0.55, i / seg))
    for i in range(seg):
        UVall.append((1.0, i / seg))
    N = np.tile(np.array([0.0, 1.0, 0.0]), (len(Vall), 1))
    # winding: viewed from above (+y), CCW seen from camera above; ensure upward facing:
    F2 = []
    for i in range(seg):
        i2 = (i + 1) % seg
        F2.append((0, 1 + i2, 1 + i))
        a0 = 1 + i; b0 = 1 + i2; c0 = 1 + seg + i2; d0 = 1 + seg + i
        F2.append((a0, c0, d0)); F2.append((a0, b0, c0))
    G_.add(np.array(Vall), N, np.array(F2), 'shadow', uvs=np.array(UVall))


_CAMERA_HINT = {}


def star_patch(G_, center, size, rot):
    # billboard star oriented by current camera hint set in render_frame
    rgt = _CAMERA_HINT.get('right'); up = _CAMERA_HINT.get('up')
    if rgt is None:
        return
    c = np.array(center, float)
    V = [tuple(c)]
    for i in range(8):
        ang = rot + i * math.pi / 4
        rr = size if i % 2 == 0 else size * 0.36
        V.append(tuple(c + rgt * (math.cos(ang) * rr) + up * (math.sin(ang) * rr)))
    F = [(0, 1 + i, 1 + (i + 1) % 8) for i in range(8)]
    N = np.tile(-np.array(_CAMERA_HINT['fwd']), (len(V), 1))
    G_.add(np.array(V), N, np.array(F), 'sparkle')


# ---------------------------------------------------------------- overlay
_FONT_CACHE = {}


def get_font(kind, size):
    size = max(6, int(size))
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    cands = {
        'bold': ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'],
        'italic': ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'],
        'reg': ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'],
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


def draw_overlay(img, f, head_px, sc):
    dr = ImageDraw.Draw(img)
    W, H = img.size
    for (f0, f1, txt) in AN.CAPTIONS:
        if txt.startswith('whoa'):
            continue
        if f0 <= f < f1:
            fade = max(0.0, min((f - f0) / 6, (f1 - f) / 8, 1))
            fnt = get_font('italic', int(46 * sc))
            tw = dr.textlength(txt, font=fnt)
            x = (W - tw) / 2; y = H - 165 * sc
            a = int(225 * fade)
            dr.rounded_rectangle([x - 26 * sc, y - 8 * sc, x + tw + 26 * sc, y + 62 * sc],
                                 radius=20 * sc, fill=(24, 21, 32))
            dr.text((x, y), txt, font=fnt, fill=(255, 250, 238))
    if 351 <= f < 394 and head_px:
        pop = 1.0
        t01 = max(0.0, min(1.0, (f - 351) / 7))
        pop = (t01 * t01 * (3 - 2 * t01)) * (1 + 0.10 * math.sin((f - 351) * 0.5))
        fade = max(0.0, min((f - 351) / 5, (394 - f) / 8, 1))
        tile = Image.new('RGBA', (620, 210), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((18, 34), 'whoa—!', font=get_font('bold', 120), fill=(255, 255, 255, int(255 * fade)),
                stroke_width=10, stroke_fill=(43, 33, 53, int(255 * fade)))
        tile = tile.rotate(-7, expand=True, resample=Image.BICUBIC)
        tw = max(1, int(tile.size[0] * sc * pop)); th = max(1, int(tile.size[1] * sc * pop))
        tile = tile.resize((tw, th), Image.LANCZOS)
        hx, hy = head_px
        px_ = int(hx - tw // 2 + 90 * sc); py_ = int(hy - 330 * sc)
        px_ = max(6, min(px_, W - tw - 6)); py_ = max(6, min(py_, H - th - 6))
        img.paste(tile, (px_, py_), tile)
    if f >= 552:
        fade = max(0.0, min(1.0, (f - 552) / 14))
        title = 'N I A   O F   T H E   R O O F T O P   G A R D E N'
        tsz = int(52 * sc)
        fnt = get_font('bold', tsz)
        tw = dr.textlength(title, font=fnt)
        while tw > W * 0.94 and tsz > 10:
            tsz -= 2
            fnt = get_font('bold', tsz)
            tw = dr.textlength(title, font=fnt)
        y = H - 265 * sc
        dr.text(((W - tw) / 2, y), title, font=fnt, fill=(255, 252, 244),
                stroke_width=max(1, int(7 * sc)), stroke_fill=(30, 26, 40))
        sub = 'the paper crane runaway'
        fnt2 = get_font('italic', int(46 * sc))
        tw2 = dr.textlength(sub, font=fnt2)
        dr.text(((W - tw2) / 2, y + 84 * sc), sub, font=fnt2, fill=(255, 240, 214),
                stroke_width=max(1, int(5 * sc)), stroke_fill=(30, 26, 40))
    return img


# ---------------------------------------------------------------- frame
def render_frame(f, out_w=1080, out_h=1920, ss=1):
    W, H = out_w * ss, out_h * ss
    ev = AN.evaluate_frame(f)
    pos, tgt, focal = ev['camera']
    cam = np.array(pos, float)
    fwd = np.array(tgt, float) - cam
    fwd /= (np.linalg.norm(fwd) + 1e-12)
    rgt = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
    rgt /= (np.linalg.norm(rgt) + 1e-12)
    up = np.cross(rgt, fwd)
    vfov = 2 * math.atan(18.0 / focal)
    fpx = (H * 0.5) / math.tan(vfov / 2)
    _CAMERA_HINT.update(right=rgt, up=up, fwd=fwd)
    Gd = G()
    build_character(Gd, ev['pose'], ev['rig'])
    build_dynamic(Gd, f, ev)
    dyn = Gd.arrays()
    st = static_env()
    geom = dict(V=np.vstack([st['V'], dyn['V']]), N=np.vstack([st['N'], dyn['N']]),
                F=np.vstack([st['F'], dyn['F'] + len(st['V'])]),
                M=np.concatenate([st['M'], dyn['M']]), UV=np.vstack([st['UV'], dyn['UV']]))
    imgf = rasterize(W, H, cam, rgt, up, fwd, fpx, geom)
    out = np.clip(imgf, 0, 1.6)
    out = np.power(out, 1 / 2.2)
    out = np.clip(out, 0, 1)
    pil = Image.fromarray((out * 255).astype(np.uint8))
    # head px for whoa anchor
    head_px = None
    hc = ev['rig']['joints_world']['head_c']
    rel = np.array(hc) - cam
    zz = float(rel @ fwd)
    if zz > 0.3:
        head_px = (W / 2 + fpx * float(rel @ rgt) / zz, H / 2 - fpx * float(rel @ up) / zz)
    pil = draw_overlay(pil, f, head_px, W / 1080.0)
    if ss != 1:
        pil = pil.resize((out_w, out_h), Image.LANCZOS)
    return pil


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
    ap.add_argument('--out', default='renders/ep-001/frames3d')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--height', type=int, default=1920)
    ap.add_argument('--ss', type=int, default=1)
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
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
