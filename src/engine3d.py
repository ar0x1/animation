"""Deterministic software 2.5D renderer (ep-001).

Scene graph nodes live in metre world coordinates. Every frame is a pure
function of the absolute integer frame number (master clock, SKILL §1.8):
camera, rig, particles and effects are all evaluated from `frame` alone.

Rendering model (honest scope, see audits/implementation-audit-ep001.md):
  * perspective camera (position/target/focal keyframed per shot)
  * spatially separated meshes & layered planes at real depths
  * depth-sorted projected faces (painter's algorithm over a true 3D
    projection; geometry is authored so opaque surfaces do not interpenetrate
    ambiguously), then a transparent pass (glass, puddles, glow)
  * per-face Lambert from one motivated sun + sky ambient + distance fog
  * Pillow is ONLY the polygon raster backend, never the scene representation.

No image/video generation models. All geometry is code-authored here.
"""
import math
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- vec math
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(max(1e-12, vdot(a, a)))
def vnorm(a):
    l = vlen(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 1.0, 0.0)

def hexrgb(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def clamp(v, lo, hi): return lo if v < lo else hi if v > hi else v
def dsin(d): return math.sin(math.radians(d))
def dcos(d): return math.cos(math.radians(d))

# ---------------------------------------------------------------- curves
def cubic2(p0, p1, p2, p3, n=14):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
                    u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]))
    return pts

def quad2(p0, p1, p2, n=10):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0],
                    u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1]))
    return pts

def arc2(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * t * (t * (t * 6 - 15) + 10)

def ease_out(t):
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * t

def ease_io(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)

EASES = {'smooth': smooth, 'out': ease_out, 'in': ease_in, 'io': ease_io, 'lin': lambda t: clamp(t, 0, 1)}

def track(frame, keys, ease='io'):
    """keys: [(frame, value), ...] sorted. Scalar or tuple values. Pure in frame."""
    if frame <= keys[0][0]:
        return keys[0][1]
    if frame >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        f0, v0 = keys[i]; f1, v1 = keys[i + 1]
        if f0 <= frame <= f1:
            t = (frame - f0) / max(1, (f1 - f0))
            e = EASES[ease](t)
            if isinstance(v0, tuple):
                return tuple(lerp(a, b, e) for a, b in zip(v0, v1))
            return lerp(v0, v1, e)
    return keys[-1][1]

def quantize(frame, step):
    """Anime exposure: hold pose value for `step` frames (eyes=1, body acting=2)."""
    return (frame // step) * step if step > 1 else frame

# ---------------------------------------------------------------- frames
class Frame3D:
    """Local (x=right-on-screen-facing-camera, y=up, z=forward) -> world."""
    __slots__ = ('o', 'ax', 'ay', 'az', 'yaw', 'pitch', 'roll')

    def __init__(self, origin=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0):
        self.o = origin; self.yaw, self.pitch, self.roll = yaw, pitch, roll
        self.ax = self.apply_dir((1, 0, 0))
        self.ay = self.apply_dir((0, 1, 0))
        self.az = self.apply_dir((0, 0, 1))

    def apply_dir(self, p):
        x, y, z = p
        cr, sr = dcos(self.roll), dsin(self.roll)      # roll about z (fwd)
        x, y = x * cr - y * sr, x * sr + y * cr
        cp, sp = dcos(self.pitch), dsin(self.pitch)    # pitch about x
        y, z = y * cp - z * sp, y * sp + z * cp
        cy, sy = dcos(self.yaw), dsin(self.yaw)        # yaw about y
        x, z = x * cy + z * sy, -x * sy + z * cy
        return (x, y, z)

    def pt(self, p):
        return (self.o[0] + self.ax[0]*p[0] + self.ay[0]*p[1] + self.az[0]*p[2],
                self.o[1] + self.ax[1]*p[0] + self.ay[1]*p[1] + self.az[1]*p[2],
                self.o[2] + self.ax[2]*p[0] + self.ay[2]*p[1] + self.az[2]*p[2])

    def pt2(self, p, z=0.0):
        return self.pt((p[0], p[1], z))

# ---------------------------------------------------------------- camera
class Camera:
    def __init__(self, pos, target, focal_mm=50.0, width=1080, height=1920, ss=2):
        self.pos = pos; self.target = target; self.focal_mm = focal_mm
        self.W, self.H, self.ss = width, height, ss
        self.fwd = vnorm(vsub(target, pos))
        self.right = vnorm(vcross(self.fwd, (0, 1, 0)))
        self.up = vcross(self.right, self.fwd)
        # portrait full-frame: vertical sensor dimension = 36mm
        self.vfov = 2 * math.atan(18.0 / focal_mm)
        self.fpx = (height * ss * 0.5) / math.tan(self.vfov / 2)

    def project(self, p):
        r = vsub(p, self.pos)
        z = vdot(r, self.fwd)
        if z < 0.22:
            return None
        x = vdot(r, self.right); y = vdot(r, self.up)
        return (self.W * self.ss * 0.5 + self.fpx * x / z,
                self.H * self.ss * 0.5 - self.fpx * y / z, z)

# ---------------------------------------------------------------- renderer
class Renderer:
    SUN = vnorm((0.62, 0.78, 0.42))          # motivated morning sun, camera-right & high
    AMBIENT = 0.52
    DIFFUSE = 0.62
    FOG_COLOR = (196, 214, 230)
    FOG_DENSITY = 0.021

    def __init__(self, camera):
        self.cam = camera
        self.items = []   # unified depth-sorted list (transparent interleaved correctly)
        self.seq = 0
        self.W = camera.W * camera.ss
        self.H = camera.H * camera.ss

    # -- shading ---------------------------------------------------------
    def shade(self, color, pts3, flat=False):
        if flat:
            return color
        # Newell normal
        nx = ny = nz = 0.0
        n = len(pts3)
        for i in range(n):
            a = pts3[i]; b = pts3[(i + 1) % n]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        nl = math.sqrt(nx*nx + ny*ny + nz*nz)
        if nl < 1e-9:
            return color
        nrm = (nx/nl, ny/nl, nz/nl)
        # ensure normal faces camera (single-sided authored planes)
        cen = vmul(vadd(vadd(pts3[0], pts3[n//2]), pts3[-1]), 1/3.0)
        if vdot(nrm, vsub(self.cam.pos, cen)) < 0:
            nrm = vmul(nrm, -1)
        d = max(0.0, vdot(nrm, self.SUN))
        f = self.AMBIENT + self.DIFFUSE * d
        # depth fog / atmosphere
        cz = vdot(vsub(cen, self.cam.pos), self.cam.fwd)
        fog = 1 - math.exp(-max(0.0, cz - 7.0) * self.FOG_DENSITY)
        out = []
        for i in range(3):
            c = clamp(color[i] * f, 0, 255)
            out.append(int(clamp(lerp(c, self.FOG_COLOR[i], fog), 0, 255)))
        return tuple(out)

    # -- items -----------------------------------------------------------
    def _emit(self, pts3, color, alpha, flat, depth_bias=0.0):
        # transform to camera space and clip against near plane (z >= 0.25)
        cam = self.cam
        cpts = []
        for p in pts3:
            r = vsub(p, cam.pos)
            cpts.append((vdot(r, cam.right), vdot(r, cam.up), vdot(r, cam.fwd)))
        clipped = []
        n = len(cpts)
        for i in range(n):
            cur = cpts[i]; prv = cpts[i - 1]
            cur_in = cur[2] >= 0.25; prv_in = prv[2] >= 0.25
            if cur_in != prv_in:
                _d = cur[2] - prv[2]
                t = 0.5 if abs(_d) < 1e-12 else clamp((0.25 - prv[2]) / _d, 0.0, 1.0)
                clipped.append((lerp(prv[0], cur[0], t), lerp(prv[1], cur[1], t), 0.25))
            if cur_in:
                clipped.append(cur)
        if len(clipped) < 3:
            return None
        cx = cam.W * cam.ss * 0.5; cy = cam.H * cam.ss * 0.5
        proj = [(cx + cam.fpx * q[0] / q[2], cy - cam.fpx * q[1] / q[2]) for q in clipped]
        # clip to (expanded) image bounds so extreme near-plane vertices stay sane
        bx0, by0, bx1, by1 = -0.25 * self.W, -0.25 * self.H, 1.25 * self.W, 1.25 * self.H
        for axis, bound, keep_le in ((0, bx0, False), (0, bx1, True), (1, by0, False), (1, by1, True)):
            if not proj:
                break
            out = []
            for i in range(len(proj)):
                cur = proj[i]; prv = proj[i - 1]
                def _in(q):
                    return q[axis] <= bound if keep_le else q[axis] >= bound
                if _in(cur) != _in(prv):
                    _d = cur[axis] - prv[axis]
                    if abs(_d) < 1e-12:
                        continue
                    t = clamp((bound - prv[axis]) / _d, 0.0, 1.0)
                    out.append((lerp(prv[0], cur[0], t), lerp(prv[1], cur[1], t)))
                if _in(cur):
                    out.append(cur)
            proj = out
        if len(proj) < 3:
            return None
        depth = sum(q[2] for q in clipped) / len(clipped) + depth_bias
        col = self.shade(color, pts3, flat)
        self.seq += 1
        self.items.append((depth, self.seq, 'poly', proj, col, 255 if alpha is None else alpha))
        return depth

    def poly(self, pts3, color, outline=None, outline_w=0.0035, alpha=None, flat=False, depth_bias=0.0):
        if len(pts3) < 3:
            return
        d = self._emit(pts3, color, alpha, flat, depth_bias)
        if d is not None and outline is not None:
            loop = list(pts3) + [pts3[0]]
            self.line(loop, outline, outline_w, alpha=alpha, depth_bias=depth_bias - 0.012)

    def quad(self, a, b, c, d, color, **kw):
        self.poly([a, b, c, d], color, **kw)

    def line(self, pts3, color, width_world=0.004, alpha=None, depth_bias=0.0):
        # split into visible runs (near-plane) instead of culling whole lines
        runs = []; run = []
        for p in pts3:
            q = self.cam.project(p)
            if q is None:
                if len(run) >= 2: runs.append(run)
                run = []
            else:
                run.append(q)
        if len(run) >= 2: runs.append(run)
        cx = self.cam.W * self.cam.ss * 0.5; cy = self.cam.H * self.cam.ss * 0.5
        for run in runs:
            proj = [(q[0], q[1]) for q in run]
            depth = sum(q[2] for q in run) / len(run) + depth_bias
            wpx = max(1, int(round(width_world * self.cam.fpx / max(0.3, depth))))
            self.seq += 1
            self.items.append((depth, self.seq, 'line', proj, color, 255 if alpha is None else alpha, wpx))

    def disc(self, center, ax_u, ax_v, ru, rv, color, seg=18, alpha=None, flat=False, outline=None):
        pts = [vadd(vadd(center, vmul(ax_u, ru * math.cos(2*math.pi*i/seg))),
                    vmul(ax_v, rv * math.sin(2*math.pi*i/seg))) for i in range(seg)]
        self.poly(pts, color, outline=outline, alpha=alpha, flat=flat)

    def finish(self, bg=(0, 0, 0)):
        """Draw all items far->near in one interleaved pass (correct occlusion
        between transparent and opaque geometry). Transparent items are
        composited tile-by-tile in depth order."""
        img = Image.new('RGBA', (self.W, self.H), bg + (255,))
        dr = ImageDraw.Draw(img)
        for item in sorted(self.items, key=lambda t: (-t[0], t[1])):
            depth, seq, kind, proj, col, alpha = item[:6]
            if alpha >= 255:
                if kind == 'line':
                    dr.line(proj, fill=col, width=item[6], joint='curve')
                else:
                    dr.polygon(proj, fill=col)
            else:
                xs = [q[0] for q in proj]; ys = [q[1] for q in proj]
                pad = (item[6] if kind == 'line' else 2) + 3
                x0 = max(0, int(min(xs) - pad)); x1 = min(self.W, int(max(xs) + pad) + 1)
                y0 = max(0, int(min(ys) - pad)); y1 = min(self.H, int(max(ys) + pad) + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                tile = Image.new('RGBA', (x1-x0, y1-y0), (0, 0, 0, 0))
                td = ImageDraw.Draw(tile)
                off = [(q[0]-x0, q[1]-y0) for q in proj]
                if kind == 'line':
                    td.line(off, fill=col + (alpha,), width=item[6], joint='curve')
                else:
                    td.polygon(off, fill=col + (alpha,))
                region = img.crop((x0, y0, x1, y1))
                region.alpha_composite(tile)
                img.paste(region, (x0, y0))
                dr = ImageDraw.Draw(img)
        return img.convert('RGB')
