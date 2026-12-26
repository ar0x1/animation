#!/usr/bin/env python3
"""Apply narrowly-scoped 2.5D source repairs to the ar0x1/animation project.

Run from the repository root:
    python anime-shorts-production-v3/scripts/apply_2_5d_source_repairs.py .

The script refuses to guess when source markers differ. Commit the working tree
before running so each change can be reviewed or reverted. It does not download
assets, run a render, or certify visual quality.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys


def replace_exact(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one source marker, found {count}; no guessing applied")
    return text.replace(old, new, 1)


def patch_engine(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "def track_spline(" in text:
        print("engine3d.py: track_spline already exists; leaving it unchanged")
        return False
    marker = "def quantize(frame, step):\n"
    spline = '''def _v_add(a, b):
    if isinstance(a, tuple):
        return tuple(x + y for x, y in zip(a, b))
    return a + b


def _v_sub(a, b):
    if isinstance(a, tuple):
        return tuple(x - y for x, y in zip(a, b))
    return a - b


def _v_mul(a, k):
    if isinstance(a, tuple):
        return tuple(x * k for x in a)
    return a * k


def _v_component(a, i):
    return a[i] if isinstance(a, tuple) else a


def _v_from_components(values, template):
    return tuple(values) if isinstance(template, tuple) else values[0]


def track_spline(frame, keys, prevent_overshoot=True):
    """C1-continuous cubic Hermite track evaluated from absolute frame time.

    Use for continuous camera/root/prop paths, not for designed pose holds.
    `prevent_overshoot` applies a component-wise monotone tangent limiter so a
    path cannot invent a spike beyond the segment's endpoints. The same frame
    always returns the same value, regardless of render order.
    """
    if not keys:
        raise ValueError("track_spline requires at least one key")
    if frame <= keys[0][0]:
        return keys[0][1]
    if frame >= keys[-1][0]:
        return keys[-1][1]

    i = next(i for i in range(len(keys) - 1) if keys[i][0] <= frame <= keys[i + 1][0])
    f0, v0 = keys[i]
    f1, v1 = keys[i + 1]
    dt = float(f1 - f0)
    if dt <= 0:
        raise ValueError("track_spline keys must have strictly increasing frame numbers")

    def derivative(index):
        if index == 0:
            fa, va = keys[0]; fb, vb = keys[1]
        elif index == len(keys) - 1:
            fa, va = keys[-2]; fb, vb = keys[-1]
        else:
            fa, va = keys[index - 1]; fb, vb = keys[index + 1]
        return _v_mul(_v_sub(vb, va), 1.0 / float(fb - fa))

    m0 = derivative(i)
    m1 = derivative(i + 1)

    if prevent_overshoot:
        dims = len(v0) if isinstance(v0, tuple) else 1
        m0_values, m1_values = [], []
        for dim in range(dims):
            a = _v_component(m0, dim)
            b = _v_component(m1, dim)
            d = (_v_component(v1, dim) - _v_component(v0, dim)) / dt
            if abs(d) < 1e-12:
                a = b = 0.0
            else:
                if a * d < 0: a = 0.0
                if b * d < 0: b = 0.0
                alpha, beta = a / d, b / d
                norm = alpha * alpha + beta * beta
                if norm > 9.0:
                    scale = 3.0 / (norm ** 0.5)
                    a = scale * alpha * d
                    b = scale * beta * d
            m0_values.append(a)
            m1_values.append(b)
        m0 = _v_from_components(m0_values, v0)
        m1 = _v_from_components(m1_values, v0)

    t = (frame - f0) / dt
    t2, t3 = t * t, t * t * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    result = _v_add(
        _v_add(_v_mul(v0, h00), _v_mul(m0, h10 * dt)),
        _v_add(_v_mul(v1, h01), _v_mul(m1, h11 * dt)),
    )
    return result


'''
    text = replace_exact(text, marker, spline + marker, "insert track_spline")
    path.write_text(text, encoding="utf-8")
    print("engine3d.py: added deterministic C1 Hermite path interpolation")
    return True


def patch_animation(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "track_spline(frame, [(120, -1.55)" in text:
        print("animation.py: path interpolation already patched; leaving it unchanged")
        return False
    changes = [
        ("return track(frame, [(120, -1.55), (300, 4.35)], 'io')",
         "return track_spline(frame, [(120, -1.55), (300, 4.35)], prevent_overshoot=True)", "root locomotion path"),
        ("return (track(f, xs, 'io'), track(f, ys, 'io'), track(f, zs, 'io'))",
         "return (track_spline(f, xs, prevent_overshoot=True), track_spline(f, ys, prevent_overshoot=True), track_spline(f, zs, prevent_overshoot=True))", "crane flight path"),
        ("x = root_x_shot2(fq)", "x = root_x_shot2(f)", "continuous run root path"),
        ("z = track(fq, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)])",
         "z = track_spline(f, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)], prevent_overshoot=True)", "continuous run depth path"),
        ("dz = track(fq + 2, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)]) - z",
         "dz = track_spline(f + 1, [(120, 0.15), (180, -0.28), (240, 0.12), (300, -0.10)], prevent_overshoot=True) - z", "continuous run direction derivative"),
        ("duck = track(fq, [(0, 0), (224, 0), (233, 27), (242, 27), (252, 0), (299, 0)], 'io')",
         "duck = track_spline(f, [(120, 0), (224, 0), (233, 27), (242, 27), (252, 0), (299, 0)], prevent_overshoot=True)", "smooth duck root shift"),
        ("x = track(fq, [(300, 4.35), (335, 4.95), (351, 5.25), (368, 5.55), (395, 5.78),\n                   (410, 6.15), (432, 6.85), (449, 6.95)], 'io')",
         "x = track_spline(f, [(300, 4.35), (335, 4.95), (351, 5.25), (368, 5.55), (395, 5.78),\n                          (410, 6.15), (432, 6.85), (449, 6.95)], prevent_overshoot=True)", "slip/leap root path"),
        ("z = track(fq, [(300, -0.10), (351, 0.05), (395, -0.12), (432, -0.38), (449, -0.48)])",
         "z = track_spline(f, [(300, -0.10), (351, 0.05), (395, -0.12), (432, -0.38), (449, -0.48)], prevent_overshoot=True)", "slip/leap depth path"),
    ]
    for old, new, label in changes:
        text = replace_exact(text, old, new, label)

    # Replace only camera-path position/target interpolations, not expression or focal timing.
    start = text.index("def camera_for_frame(f):")
    end = text.index("# ---------------------------------------------------------------- particles", start)
    camera = text[start:end]
    camera = camera.replace("track(f, [(", "track_spline(f, [(")
    camera = camera.replace("], 'io')", "], prevent_overshoot=True)")
    # focal is a scalar zoom track; spline interpolation is also appropriate.
    text = text[:start] + camera + text[end:]
    path.write_text(text, encoding="utf-8")
    print("animation.py: upgraded continuous root, crane and camera tracks")
    return True


def patch_character(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "class FaceSurfaceFrame:" in text:
        print("character.py: surface-attached face mapper already exists; leaving it unchanged")
        return False

    text = replace_exact(text, "    seg = 10\n    rings = []", "    seg = 18\n    rings = []", "limb tube tessellation")
    text = replace_exact(text, "patch(-0.17, 0.56, -math.pi, math.pi, 0.0, zone, ny=11, na=20)",
                         "patch(-0.17, 0.56, -math.pi, math.pi, 0.0, zone, ny=18, na=36)", "torso base tessellation")
    text = replace_exact(text, "    na = 26\n    for j in range(len(HEAD_RINGS) - 1):",
                         "    na = 56\n    for j in range(len(HEAD_RINGS) - 1):", "head azimuth tessellation")
    text = replace_exact(text, "    cols = 26\n    edge_pts_all = []", "    cols = 56\n    edge_pts_all = []", "hair azimuth tessellation")
    text = replace_exact(text, "        rows = 7\n        ys = [lerp(0.163, ybot, k / rows) for k in range(rows + 1)]",
                         "        rows = 14\n        ys = [lerp(0.163, ybot, k / rows) for k in range(rows + 1)]", "hair surface rows")
    puff_start = text.index("    # puffs: ellipsoid meshes + highlight arcs + scrunchie bands")
    puff_end = text.index("    # face features on a cheat plane", puff_start)
    puff = text[puff_start:puff_end]
    puff = replace_exact(puff, "els = [math.radians(x) for x in (-74, -52, -30, -8, 14, 36, 56, 74)]",
                         "els = [math.radians(x) for x in range(-78, 79, 12)]", "puff latitude samples")
    puff = puff.replace("for i in range(16):", "for i in range(32):")
    puff = puff.replace("a0 = 2 * math.pi * i / 16; a1 = 2 * math.pi * (i + 1) / 16",
                        "a0 = 2 * math.pi * i / 32; a1 = 2 * math.pi * (i + 1) / 32")
    text = text[:puff_start] + puff + text[puff_end:]

    old = """    # face features on a cheat plane rotated 52% toward camera (2.5D face rig)
    to_cam = vnorm(vsub(R.cam.pos, hf.o))
    rel = math.degrees(math.atan2(vdot(to_cam, hf.ax), vdot(to_cam, hf.az)))
    th = math.radians(clamp(rel, -82, 82) * 0.52)
    ff = Frame3D(hf.pt((0, 0, 0.078)))
    ff.ay = hf.ay
    ff.az = vadd(vmul(hf.az, math.cos(th)), vmul(hf.ax, math.sin(th)))
    ff.ax = vadd(vmul(hf.ax, math.cos(th)), vmul(hf.az, -math.sin(th)))
    _draw_face_features(R, pose, ff)
"""
    new = """    # Surface-conforming face frame: each facial point intersects the head shell.
    # This prevents the eyes/mouth from floating when the head turns toward profile.
    to_cam = vnorm(vsub(R.cam.pos, hf.o))
    rel = math.degrees(math.atan2(vdot(to_cam, hf.ax), vdot(to_cam, hf.az)))
    th = math.radians(clamp(rel, -82, 82))
    ff = FaceSurfaceFrame(hf, th)
    _draw_face_features(R, pose, ff)
"""
    text = replace_exact(text, old, new, "replace floating face cheat plane")

    marker = "def _draw_head(R, pose, fr, hf, J):\n"
    face_class = '''class FaceSurfaceFrame:
    """Maps face-rig coordinates to the front surface of the ellipsoidal head.

    The face local X axis is rotated around the head's vertical axis to follow
    the camera/head relation. Each feature point intersects a ray with the
    actual head profile, then receives a tiny normal offset for clean layering.
    """
    __slots__ = ("hf", "c", "s", "ax", "ay")

    def __init__(self, head_frame, angle):
        self.hf = head_frame
        self.c = math.cos(angle)
        self.s = math.sin(angle)
        self.ax = head_frame.apply_dir((self.c, 0.0, -self.s))
        self.ay = head_frame.ay

    def _surface_local(self, x, y):
        rx, rz = _radius_at(HEAD_RINGS, y)
        # Start on the rotated face plane and travel along its forward normal.
        x0, z0 = x * self.c, -x * self.s
        dx, dz = self.s, self.c
        aa = (dx * dx) / (rx * rx) + (dz * dz) / (rz * rz)
        bb = 2.0 * (x0 * dx / (rx * rx) + z0 * dz / (rz * rz))
        cc = (x0 * x0) / (rx * rx) + (z0 * z0) / (rz * rz) - 1.0
        disc = max(0.0, bb * bb - 4.0 * aa * cc)
        t = (-bb + math.sqrt(disc)) / max(1e-12, 2.0 * aa)
        px, pz = x0 + t * dx, z0 + t * dz
        normal = vnorm((px / (rx * rx), 0.0, pz / (rz * rz)))
        return (px, y, pz), normal

    def pt(self, point):
        x, y, layer = point
        surface, normal = self._surface_local(x, y)
        # Feature layers are measured in old local-z units; compress them to
        # a sub-millimetre shell offset so they stay attached, not billboarded.
        lift = 0.00035 + clamp(layer, 0.0, 0.05) * 0.012
        attached = vadd(surface, vmul(normal, lift))
        return self.hf.pt(attached)


'''
    text = replace_exact(text, marker, face_class + marker, "insert surface-conforming face mapper")
    path.write_text(text, encoding="utf-8")
    print("character.py: refined hero mesh tessellation and replaced face cheat-plane with surface attachment")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=Path.cwd(), help="repository root (default: current directory)")
    args = parser.parse_args()
    root = args.repo.resolve()
    targets = {
        "engine": root / "src" / "engine3d.py",
        "animation": root / "src" / "animation.py",
        "character": root / "src" / "character.py",
    }
    missing = [str(p) for p in targets.values() if not p.is_file()]
    if missing:
        print("ERROR: expected source files were not found:\n" + "\n".join(missing), file=sys.stderr)
        return 2
    try:
        patch_engine(targets["engine"])
        patch_animation(targets["animation"])
        patch_character(targets["character"])
    except Exception as exc:
        print(f"ERROR: patch aborted: {exc}", file=sys.stderr)
        return 1
    print("Source edits applied. Run syntax/tests, render face turnarounds, then a motion draft. This script does not mark QA as passed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
