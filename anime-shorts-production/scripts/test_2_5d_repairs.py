#!/usr/bin/env python3
"""Regression tests; run after applying the source repair script from repo root."""
from __future__ import annotations
import math
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import engine3d
import character


def test_spline_is_deterministic_and_bounded():
    keys = [(0, 0.0), (10, 5.0), (20, 7.0), (30, 9.0)]
    order = [17, 3, 24, 10, 5, 17, 29]
    values = [engine3d.track_spline(f, keys, prevent_overshoot=True) for f in order]
    assert values[0] == values[5], "same frame must return identical result"
    for f in range(31):
        value = engine3d.track_spline(f, keys, prevent_overshoot=True)
        assert -1e-9 <= value <= 10.0 + 1e-9, (f, value)


def test_spline_has_no_intermediate_stop_at_monotone_key():
    keys = [(0, 0.0), (10, 4.0), (20, 10.0), (30, 14.0)]
    eps = 0.5
    left = (engine3d.track_spline(10, keys) - engine3d.track_spline(10 - eps, keys)) / eps
    right = (engine3d.track_spline(10 + eps, keys) - engine3d.track_spline(10, keys)) / eps
    assert left > 0 and right > 0, (left, right)
    assert abs(left - right) < 1.5, (left, right)


def test_face_points_lie_on_head_surface():
    head = engine3d.Frame3D((0, 0, 0))
    for angle_deg in (-82, -60, -30, 0, 30, 60, 82):
        frame = character.FaceSurfaceFrame(head, math.radians(angle_deg))
        for x, y in [(-0.069, 0.042), (-0.046, 0.006), (0.0, -0.082),
                     (0.046, 0.006), (0.069, 0.042), (0.060, -0.028)]:
            (px, py, pz), normal = frame._surface_local(x, y)
            rx, rz = character._radius_at(character.HEAD_RINGS, y)
            shell_error = abs((px / rx) ** 2 + (pz / rz) ** 2 - 1.0)
            assert shell_error < 1e-6, (angle_deg, x, y, shell_error)
            assert abs(math.sqrt(sum(c*c for c in normal)) - 1.0) < 1e-6


def main():
    tests = [test_spline_is_deterministic_and_bounded,
             test_spline_has_no_intermediate_stop_at_monotone_key,
             test_face_points_lie_on_head_surface]
    for test in tests:
        test()
        print("PASS", test.__name__)
    print(f"PASS: {len(tests)} regression tests")

if __name__ == "__main__":
    main()
